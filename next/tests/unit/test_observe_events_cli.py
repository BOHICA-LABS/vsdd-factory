"""The ``vsdd events`` command module (plan 7.2, T4 and T5).

T4 ``events_cli::test_refusals``: 5.1 b, d and e, each beside its valid
twin. T5 ``events_cli::test_paths``: 3.1's path table for every command —
keys, types, exit, text — and 5.1 f's equality cases.
"""

from __future__ import annotations

import io
import json
from datetime import date, timedelta

import pytest

from vsdd.cli import dispatch

from .test_observe_support import (
    apply_environ,
    make_environ,
    tool_dir,
    utc_today,
    write_event,
)

DAY = date(2026, 11, 25)


@pytest.fixture
def project(tmp_path, monkeypatch):
    """An initialised project with a populated log, and the template
    environment in the child's mapping and the test process alike."""
    root = tmp_path / "proj"
    (root / ".factory").mkdir(parents=True)
    (root / ".factory" / "factory.toml").write_text(
        '[branches]\nmain = "develop"\n', encoding="utf-8"
    )
    env = make_environ(tmp_path, tool=tool_dir(tmp_path, docker=False))
    apply_environ(monkeypatch, env)
    directory = root / ".factory" / "local" / "events"
    for offset in range(3):
        write_event(directory, DAY - timedelta(days=offset), "rule.block", "block",
                    session_id="s1", rule="tests-first", code="no_red_evidence")
    return root, env


def run(root, env, *argv):
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(list(argv), cwd=str(root), environ=env, stdout=out, stderr=err,
                         stdin_tty=True)
    return code, out.getvalue(), err.getvalue()


def run_json(root, env, *argv):
    code, out, err = run(root, env, *argv, "--json")
    payload = json.loads(out) if out else None
    return code, payload, err


def test_refusals(project):
    """T4: 5.1 b, d, e — every refusal beside its valid twin."""
    root, env = project

    # e: argument grammar, each with its valid twin
    twins = [
        (["events", "stats", "--days", "0"], ["events", "stats", "--days", "1"]),
        (["events", "top", "--limit", "0"], ["events", "top", "--limit", "1"]),
        (["events", "report", "daily", "--date", "2026-13-01"],
         ["events", "report", "daily", "--date", "2026-01-13"]),
        (["events", "report", "range", "--from", "2026-11-25", "--to", "2026-11-20"],
         ["events", "report", "range", "--from", "2026-11-20", "--to", "2026-11-25"]),
        (["events", "replay", "s1", "--list"], ["events", "replay", "--list"]),
        (["events", "recent", "--severity", "fatal"], ["events", "recent", "--severity", "error"]),
        (["events", "recent", "--type", "nondotted"], ["events", "recent", "--type", "rule.block"]),
    ]
    for bad, good in twins:
        code_bad, _, err_bad = run(root, env, *bad)
        code_good, _, _ = run(root, env, *good)
        assert code_bad == 2, (bad, err_bad)
        assert code_good == 0, (good, err_bad)
        code_bad_json, payload, err = run_json(root, env, *bad)
        assert code_bad_json == 2 and payload["ok"] is False and payload["error"], (bad, err)

    # b: an unreadable daily file names the file, exit 2 — the bad file's
    # day is measured from the clock, seven days inside the thirty-day
    # window (ORCH-58: a literal here fell outside the window on
    # 2026-12-24; the same form test_days_window_walks_back_from_today uses)
    directory = root / ".factory" / "local" / "events"
    bad_name = f"{(utc_today() - timedelta(days=7)).isoformat()}.jsonl"
    bad_file = directory / bad_name
    bad_file.write_bytes(b"\xff\xfe\n")
    code, payload, err = run_json(root, env, "events", "stats", "--days", "30")
    assert code == 2 and "cannot read" in payload["error"] and bad_name in payload["error"]
    code, _, err = run(root, env, "events", "stats", "--days", "30")
    assert code == 2 and "cannot read" in err
    bad_file.unlink()
    code, payload, _ = run_json(root, env, "events", "stats", "--days", "30")
    assert code == 0

    # d: an invalid factory.toml is never loaded; the query answers
    (root / ".factory" / "factory.toml").write_text("= not toml [[[\n", encoding="utf-8")
    code, payload, _ = run_json(root, env, "events", "stats")
    assert code == 0 and payload["ok"] is True


def test_paths(project):
    """T5: 3.1's path table, a command a kind."""
    root, env = project
    code, payload, err = run_json(root, env, "events", "top")
    assert code == 0 and payload["ok"] is True
    for key, kind in [("log", str), ("present", bool), ("files", int), ("events", int),
                      ("skipped", int), ("codes", list), ("rules", list)]:
        assert key in payload and isinstance(payload[key], kind), key

    # no directory: present false and zeros, still ok
    empty_root = root.parent / "empty"
    (empty_root / ".factory").mkdir(parents=True)
    (empty_root / ".factory" / "factory.toml").write_text("x = 1\n", encoding="utf-8")
    for argv in (["events", "top"], ["events", "stats"], ["events", "recent"],
                 ["events", "grep", "x"], ["events", "rules"], ["events", "reasons"],
                 ["events", "replay"], ["events", "durations"], ["events", "summary"],
                 ["events", "open"], ["events", "report", "daily"]):
        code, payload, err = run_json(empty_root, env, *argv)
        assert code == 0 and payload["ok"] is True, (argv, err)
        assert payload["present"] is False
        assert payload["files"] == 0 and payload["events"] == 0 and payload["skipped"] == 0

    # replay of a session that is not in the log: ok false, exit 1, rows []
    code, payload, _ = run_json(root, env, "events", "replay", "nope")
    assert code == 1 and payload["ok"] is False and payload["rows"] == []

    # without --json: a header and a line a row
    code, out, _ = run(root, env, "events", "recent")
    lines = out.strip().splitlines()
    assert code == 0 and len(lines) >= 2
    code, out, _ = run(empty_root, env, "events", "recent")
    assert "No events in " in out
    # report prints its markdown
    code, out, _ = run(root, env, "events", "report", "daily")
    assert out.startswith("# Factory event report")
    # schema parses to the shipped schema document, with --json and without
    code, payload, _ = run_json(root, env, "events", "schema")
    assert code == 0 and payload["schema"]["properties"]["type"]
    code, out, _ = run(root, env, "events", "schema")
    assert json.loads(out)["properties"]["type"]


def test_days_window_walks_back_from_today(project):
    """WR-observe-9 (T2's window): ``--days N`` reads the N UTC dates ending
    today — one day short of the window or one too many fails, so the
    ``today - days`` arithmetic cannot drift."""
    root, env = project
    directory = root / ".factory" / "local" / "events"
    today = utc_today()
    for offset in range(3):  # today, today-1, today-2
        write_event(directory, today - timedelta(days=offset), "rule.block", "block",
                    session_id="s1", rule="tests-first", code="no_red_evidence")
    for span, files in (("1", 1), ("2", 2), ("3", 3)):
        code, payload, err = run_json(root, env, "events", "stats", "--days", span, "--json")
        assert code == 0 and payload["files"] == files, (span, payload, err)


def test_replay_of_an_absent_session_names_it(project):
    """WR-observe-14: the negative replay answers ``No session <S> in
    <log>`` — not the empty-log line."""
    root, env = project
    code, out, err = run(root, env, "events", "replay", "nope")
    assert code == 1
    assert out.startswith("No session nope in "), out


def test_equality_odd_arguments(project):
    """5.1 f: a CODE or SESSION with a space, ``*``, é; one pairing value."""
    root, env = project
    directory = root / ".factory" / "local" / "events"
    write_event(directory, DAY, "rule.block", "block", session_id="s1",
                rule="r", code="a b*é")
    code, payload, err = run_json(root, env, "events", "grep", "a b*é")
    assert code == 0 and len(payload["rows"]) == 1
    code, payload, _ = run_json(root, env, "events", "grep", "a")
    assert code == 0 and payload["rows"] == []  # equality, not substring
    # durations with exactly one pair: every statistic is that value
    write_event(directory, DAY, "agent.start", "info", session_id="s1",
                agent_type="vsdd-factory:devops", agent_id="z")
    write_event(directory, DAY, "agent.stop", "info", session_id="s1",
                agent_type="vsdd-factory:devops", agent_id="z")
    code, payload, _ = run_json(root, env, "events", "durations")
    assert code == 0 and len(payload["rows"]) == 1
    code, payload, _ = run_json(root, env, "events", "summary")
    row = payload["rows"][0]
    assert row["min"] == row["p50"] == row["p90"] == row["p99"] == row["max"] == row["mean"]
