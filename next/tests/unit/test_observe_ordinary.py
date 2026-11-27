"""Ordinary use, through ``bin/vsdd`` (plan 7.2, T17; rows 1.4 O1 to O10).

Every row is one command run of ``sh <plugin>/bin/vsdd -C <dir> ...`` with
the template environment: the child's PATH exactly the tool directory (the
docker double inside it for the ``obs`` rows), ``HOME`` under the test's
temporary directory, no ``VSDD_EVENTS_DIR``. No test starts Docker.
"""

from __future__ import annotations

import json
import subprocess
from datetime import date
from pathlib import Path

import pytest

from vsdd.observe import stack

from .test_observe_queries import build_corpus
from .test_observe_support import (
    double_log,
    make_environ,
    tool_dir,
    utc_today,
    write_event,
)

BIN_VSDD = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "bin" / "vsdd"
SCHEMA = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "schemas" / "event.schema.json"
DAY = date(2026, 11, 25)


@pytest.fixture
def world(tmp_path, monkeypatch):
    """Template environment for real child processes."""
    tool = tool_dir(tmp_path, docker=True)
    env = make_environ(tmp_path, tool=tool)
    env["DOUBLE_LOG"] = str(tmp_path / "double.log")
    env["DOUBLE_LS"] = str(tmp_path / "ls.json")
    env["DOUBLE_PS"] = str(tmp_path / "ps.txt")
    (tmp_path / "ls.json").write_text("[]", encoding="utf-8")
    return tmp_path, env


def run(env, *argv, cwd=None):
    completed = subprocess.run(
        ["sh", str(BIN_VSDD), *[str(a) for a in argv]],
        capture_output=True,
        text=True,
        env=env,
        cwd=str(cwd) if cwd else None,
        timeout=300,
    )
    return completed.returncode, completed.stdout, completed.stderr


def run_json(env, *argv, cwd=None):
    code, out, err = run(env, *argv, "--json", cwd=cwd)
    return code, (json.loads(out) if out.strip() else None), err


def project(tmp_path, name="proj"):
    root = tmp_path / name
    (root / ".factory").mkdir(parents=True, exist_ok=True)
    (root / ".factory" / "factory.toml").write_text('[branches]\nmain = "develop"\n', encoding="utf-8")
    return root


# ---------------------------------------------------------------- the rows ---

def test_row_O1(world):
    """Every `events` query of 3.1, plain, --json and --days 2, on 7.1's log."""
    tmp_path, env = world
    root = project(tmp_path)
    build_corpus(root / ".factory" / "local" / "events", day=utc_today())
    queries = [
        ["events", "top"],
        ["events", "recent"],
        ["events", "grep", "no_red_evidence"],
        ["events", "rules"],
        ["events", "stats"],
        ["events", "reasons"],
        ["events", "replay"],
        ["events", "replay", "s1"],
        ["events", "replay", "--list"],
        ["events", "durations"],
        ["events", "summary"],
        ["events", "open"],
    ]
    for query in queries:
        code, out, err = run(env, "-C", root, *query, cwd=tmp_path)
        assert code == 0, (query, err)
        code, payload, err = run_json(env, "-C", root, *query, "--json", cwd=tmp_path)
        assert code == 0 and payload["ok"] is True, (query, err)
        assert payload["present"] is True and payload["events"] == 10
        code, payload, err = run_json(env, "-C", root, *query, "--days", "2", "--json", cwd=tmp_path)
        assert code == 0 and payload["files"] <= 2, (query, err)
    # 7.1's answers, spot-checked over the whole corpus
    _, payload, _ = run_json(env, "-C", root, "events", "stats", "--json", cwd=tmp_path)
    assert payload["blocks"] == 4 and payload["would_blocks"] == 2
    assert payload["advice"] == 1 and payload["errors"] == 2
    assert payload["codes"] == 3 and payload["rules"] == 4 and payload["skipped"] == 1
    code, out, _ = run(env, "-C", root, "events", "grep", "no_red_evidence", cwd=tmp_path)
    assert code == 0 and "no_red_evidence" in out


def test_row_O2(world):
    """`events report daily`, `weekly`, `range` — Markdown."""
    tmp_path, env = world
    root = project(tmp_path)
    build_corpus(root / ".factory" / "local" / "events", day=utc_today())
    today = utc_today()
    code, out, err = run(env, "-C", root, "events", "report", "daily", cwd=tmp_path)
    assert code == 0 and out.startswith("# Factory event report")
    code, out, _ = run(env, "-C", root, "events", "report", "weekly", cwd=tmp_path)
    assert code == 0 and "Top block codes" in out
    code, out, _ = run(
        env, "-C", root, "events", "report", "range",
        "--from", str(DAY), "--to", str(DAY), cwd=tmp_path,
    )
    assert code == 0 and "# Factory event report" in out
    del today


def test_row_O3(world):
    """`events schema`: stdout parses to the shipped event.schema.json."""
    tmp_path, env = world
    root = project(tmp_path)
    code, out, err = run(env, "-C", root, "events", "schema", cwd=tmp_path)
    assert code == 0
    shipped = json.loads(SCHEMA.read_text(encoding="utf-8"))
    assert json.loads(out) == shipped
    code, payload, _ = run_json(env, "-C", root, "events", "schema", "--json", cwd=tmp_path)
    assert code == 0 and payload["schema"] == shipped


def test_row_O4(world):
    """O1 and O2 with no events directory: 0, present false, zeros."""
    tmp_path, env = world
    root = project(tmp_path)
    for query in (["events", "stats"], ["events", "top"], ["events", "replay", "--list"],
                  ["events", "durations"], ["events", "report", "daily"]):
        code, payload, err = run_json(env, "-C", root, *query, "--json", cwd=tmp_path)
        assert code == 0 and payload["ok"] is True, (query, err)
        assert payload["present"] is False
        assert payload["files"] == 0 and payload["events"] == 0 and payload["skipped"] == 0


def test_row_O5(world, tmp_path):
    """`events stats -C <root>/.worktrees/S-1.01`: the main checkout's log."""
    tmp, env = world
    root = project(tmp, "mainproj")
    directory = root / ".factory" / "local" / "events"
    write_event(directory, DAY, "rule.block", "block", session_id="s1",
                rule="tests-first", code="no_red_evidence")
    worktree = root / ".worktrees" / "S-1.01"
    worktree.mkdir(parents=True)
    (worktree / ".git").write_text(
        f"gitdir: {root}/.git/worktrees/S-1.01\n", encoding="utf-8"
    )
    code, payload, err = run_json(env, "-C", worktree, "events", "stats", "--json", cwd=tmp)
    assert code == 0 and payload["present"] is True and payload["events"] == 1
    assert payload["log"] == str(directory)


def test_row_O6(world):
    """In `pro j é`: every `obs` command of 3.3; up again before reset.
    Outside any project: register, up, unregister."""
    tmp_path, env = world
    root = tmp_path / "pro j é"
    (root / ".factory").mkdir(parents=True)
    (root / ".factory" / "factory.toml").write_text('[branches]\nmain = "main"\n', encoding="utf-8")
    code, payload, err = run_json(env, "-C", root, "obs", "up", "--json", cwd=tmp_path)
    assert code == 0 and payload["ok"] is True, err
    assert payload["projects"][0]["path"] == str(root)
    code, out, err = run(env, "obs", "dashboard", cwd=tmp_path)
    assert code == 0 and "http://localhost:3000" in out
    code, payload, err = run_json(env, "-C", root, "obs", "telemetry", "--json", cwd=tmp_path)
    assert code == 0 and len(payload["changed"]) == 5
    code, payload, err = run_json(env, "-C", root, "obs", "logs", "--json", cwd=tmp_path)
    assert code == 0
    code, payload, err = run_json(env, "-C", root, "obs", "register", "--json", cwd=tmp_path)
    assert code == 0 and payload["added"] is False  # up registered it already
    code, payload, err = run_json(env, "obs", "list", "--json", cwd=tmp_path)
    assert code == 0 and payload["projects"][0]["state"] == "mounted"
    code, payload, err = run_json(env, "obs", "down", "--json", cwd=tmp_path)
    assert code == 0 and payload["compose_exit"] == 0
    Path(env["DOUBLE_PS"]).unlink(missing_ok=True)  # nothing runs now
    code, payload, err = run_json(env, "obs", "status", "--json", cwd=tmp_path)
    assert code == 1 and payload["running"] == 0
    code, payload, err = run_json(env, "-C", root, "obs", "up", "--json", cwd=tmp_path)
    assert code == 0
    code, payload, err = run_json(env, "obs", "reset", "--json", cwd=tmp_path)
    assert code == 0 and payload["compose_exit"] == 0
    # outside any project: register <path>, up, unregister
    outside = tmp_path / "outside"
    outside.mkdir()
    code, payload, err = run_json(env, "obs", "register", str(root), "--json", cwd=outside)
    assert code == 0 and payload["added"] is False  # the project's up did it
    code, payload, err = run_json(env, "obs", "up", "--json", cwd=outside)
    assert code == 0 and payload["ok"] is True
    code, payload, err = run_json(env, "obs", "unregister", str(root), "--json", cwd=outside)
    assert code == 0 and payload["removed"] is True


def test_row_O7(world):
    """Refused: `events`, `events bogus`, `events report`, `events emit x`,
    `obs`, `obs regenerate`."""
    tmp_path, env = world
    for argv in (["events"], ["events", "bogus"], ["events", "report"],
                 ["events", "emit", "x"], ["obs"], ["obs", "regenerate"]):
        code, out, err = run(env, *argv, cwd=tmp_path)
        assert code == 2, (argv, out, err)
        code, payload, err = run_json(env, *argv, cwd=tmp_path)
        assert code == 2 and payload is not None, (argv, repr(out), err)


def test_row_O8(world):
    """Refused: any `events` command and `obs telemetry` outside an
    initialised project."""
    tmp_path, env = world
    outside = tmp_path / "plain"
    outside.mkdir()
    for argv in (["events", "stats"], ["events", "top"], ["events", "schema"],
                 ["events", "report", "daily"], ["obs", "telemetry"]):
        code, payload, err = run_json(env, *argv, "--json", cwd=outside)
        assert code == 2, (argv, err)


def test_row_O9(world):
    """Refused beside a stack started from other files (fact 2), then
    `--adopt` without a terminal (D13): the double saw version and ls only."""
    tmp_path, env = world
    root = project(tmp_path, "watched")
    (tmp_path / "ls.json").write_text(
        json.dumps([{"Name": "observability", "Status": "running",
                     "ConfigFiles": "/legacy/factory/docker-compose.yml"}]),
        encoding="utf-8",
    )
    log = double_log(tmp_path)
    m1 = stack.M1_FOREIGN.format(files="/legacy/factory/docker-compose.yml")
    for argv in (["obs", "up"], ["obs", "down"], ["obs", "reset"]):
        code, payload, err = run_json(env, "-C", root, *argv, "--json", cwd=tmp_path)
        assert code == 2 and payload["error"] == m1, (argv, err)
    saw = [line for line in log.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert any("version" in line for line in saw)
    assert any("ls" in line for line in saw)
    count_before = len(saw)
    # D13: --adopt needs a person; a child's stdin is no terminal
    code, payload, err = run_json(env, "-C", root, "obs", "up", "--adopt", "--json", cwd=tmp_path)
    assert code == 2 and "person" in payload["error"]
    saw_after = [line for line in log.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(saw_after) == count_before  # nothing ran on docker's behalf


def test_row_O10(world):
    """Refused: `obs reset` with no record; `obs up` with no docker; `obs
    telemetry` over a differing value — 2, 2, 1, and nothing written."""
    tmp_path, env = world
    root = project(tmp_path, "watched")
    # reset with no record: M2
    code, payload, err = run_json(env, "-C", root, "obs", "reset", "--json", cwd=tmp_path)
    assert code == 2 and payload["error"] == stack.M2_NO_RECORD
    # up with no docker: the tool directory of this environment has no double
    bare = dict(env)
    bare["PATH"] = str(tool_dir(tmp_path / "nodocker", docker=False))
    code, payload, err = run_json(bare, "-C", root, "obs", "up", "--json", cwd=tmp_path)
    assert code == 2 and "docker" in payload["error"]
    # telemetry over a differing value: exit 1, nothing written
    settings = root / ".claude" / "settings.local.json"
    settings.parent.mkdir(parents=True, exist_ok=True)
    original = json.dumps({"env": {"OTEL_METRICS_EXPORTER": "console"}}, indent=2)
    settings.write_text(original, encoding="utf-8")
    code, payload, err = run_json(env, "-C", root, "obs", "telemetry", "--json", cwd=tmp_path)
    assert code == 1 and payload["conflicts"][0]["key"] == "OTEL_METRICS_EXPORTER"
    assert settings.read_text(encoding="utf-8") == original
