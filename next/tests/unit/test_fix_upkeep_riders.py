"""The upkeep riders of hub-state's second round (ORCH-305, ORCH-197):
the maintain survey's report-only rule over ``[commands]``, and the dated
wait for a held run lock. Every ``vsdd`` call runs in this process with
HOME outside the project; every answer is the parsed JSON object.
"""

from __future__ import annotations

from tests.unit import wf_maintain_project as wfmp
from tests.unit._repo import make_project as _make_project
from tests.unit._repo import set_keys

LINES_START = "the lines to add to factory.toml: [commands] "


# --------------------------------------------------------------- ORCH-305 ---


def test_report_only_when_no_test_command(tmp_path):
    """`vsdd survey maintain` on a project whose [commands] is empty
    answers a report-only frame that names the lines in the route row's
    words, and takes no lock (ORCH-305)."""
    root = wfmp.make(tmp_path, product_cycle=False)
    set_keys(root, "commands", test="", test_report="")
    code, data, err = wfmp.survey(root)
    assert code == 0, err
    frame = data["config"]["frame"]
    assert frame["report_only"] is True
    assert "no test" in frame["report_only_reason"]
    lines = frame["report_only_lines"]
    assert lines.startswith(LINES_START), lines
    assert "test = <the project's test command>" in lines
    assert "test_report = <the project's test_report command>" in lines
    from vsdd.state.locks import lock_entries

    assert lock_entries(root) == []


def test_not_report_only_with_both_commands(tmp_path):
    """With `test` and `test_report` set, and no cycle of another kind
    open, the run is not report-only and names no lines (ORCH-305)."""
    root = wfmp.make(tmp_path, product_cycle=False)
    code, data, err = wfmp.survey(root)
    assert code == 0, err
    frame = data["config"]["frame"]
    assert frame["report_only"] is False
    assert frame["report_only_lines"] == ""


def test_report_only_when_test_report_missing(tmp_path):
    """With `test` set and `test_report` empty the run is report-only and
    the lines name only test_report (ORCH-305)."""
    root = wfmp.make(tmp_path, product_cycle=False)
    set_keys(root, "commands", test_report="")
    code, data, err = wfmp.survey(root)
    assert code == 0, err
    frame = data["config"]["frame"]
    assert frame["report_only"] is True
    lines = frame["report_only_lines"]
    assert "test_report = <the project's test_report command>" in lines
    assert "test = <the project's test command>" not in lines


def test_explicit_report_only_keeps_its_reason(tmp_path):
    """An explicit ``--report-only`` keeps its own reason (ORCH-305)."""
    root = wfmp.make(tmp_path, product_cycle=False)
    code, data, err = wfmp.survey(root, "--report-only")
    assert code == 0, err
    frame = data["config"]["frame"]
    assert frame["report_only"] is True
    assert frame["report_only_reason"] == "the run was asked with --report-only"
    assert frame["report_only_lines"] == ""


def test_other_kind_cycle_keeps_its_reason(tmp_path):
    """The open cycle of another kind keeps its own reason (ORCH-305)."""
    root = wfmp.make(tmp_path)
    code, data, err = wfmp.survey(root)
    assert code == 0, err
    frame = data["config"]["frame"]
    assert frame["report_only"] is True
    reason = frame["report_only_reason"]
    assert "another kind" in reason, reason
    assert LINES_START not in frame["report_only_lines"]


# --------------------------------------------------------------- ORCH-197 ---


def test_held_lock_wait_is_dated_and_names_the_force_release(tmp_path):
    """A live lock of another session: the route's reason and the status
    report's lock row hold the same ``stale_at``, and the reason names the
    person's ``--force`` release and the held workflow's command
    (ORCH-197)."""
    from vsdd.state.locks import (
        _stale_at,
        lock_entries,
        lock_scope,
        run_begin,
    )
    from vsdd.state.route import next_step
    from vsdd.state.status_report import status

    root = _make_project(tmp_path, remote=False)
    begun = run_begin(
        root, scope=lock_scope(root), workflow="spec", subject="",
        session="the-dead-session", cycle="",
    )
    assert begun["ok"] is True, begun
    answer = next_step(root)
    assert answer["kind"] == "human", answer
    reason = answer["args"]["reason"]
    row = status(root)["locks"][0]
    assert row["stale"] is False
    assert row["stale_at"], row
    assert row["stale_at"] == _stale_at(root, lock_entries(root)[0])
    assert row["stale_at"] in reason, reason
    assert "vsdd lock release --force" in reason
    assert "/vsdd-factory:spec" in reason
    assert reason.startswith("a run lock is held by a live run: ")
    assert f"wait until {row['stale_at']}" in reason


CONTINUATION = ("a run that stopped in this session continues when its "
                "command is typed again")


def test_same_session_clause_and_first_live_entry_pair(tmp_path):
    """Two live entries of different scopes: the reason carries the
    same-session continuation, and its stale_at and workflow are the FIRST
    live entry's — the entry the status report's ``running`` names — not
    the earliest stamp over all entries (fix-upkeep-riders-C1-2)."""
    from datetime import datetime, timedelta, timezone

    from vsdd.state.locks import (
        _stale_at,
        lock_entries,
        lock_scope,
        run_begin,
    )
    from vsdd.state.route import next_step
    from vsdd.state.status_report import status

    def stamp(moment):
        return moment.strftime("%Y-%m-%dT%H:%M:%SZ")

    now = datetime.now(timezone.utc)
    root = _make_project(tmp_path, remote=False)
    begun = run_begin(
        root, scope=lock_scope(root), workflow="spec", subject="",
        session="the-dead-session", cycle="", now=stamp(now),
    )
    assert begun["ok"] is True, begun
    # the second entry's holder was seen a minute earlier — the earliest
    # stamp of the two, still live (well inside the 20 stale minutes)
    alt = run_begin(
        root, scope=lock_scope(root, branch="hotfix-a"), workflow="feature",
        subject="", session="s-other", cycle="",
        now=stamp(now - timedelta(minutes=1)),
    )
    assert alt["ok"] is True, alt
    entries = lock_entries(root)
    assert len(entries) == 2, entries
    at_first = _stale_at(root, entries[0])
    at_second = _stale_at(root, entries[1])
    assert at_second < at_first, (at_first, at_second)
    answer = next_step(root)
    assert answer["kind"] == "human", answer
    reason = answer["args"]["reason"]
    assert CONTINUATION in reason, reason
    assert at_first in reason, reason
    assert at_second not in reason, reason
    running = status(root)["running"]
    assert running["workflow"] == "spec", running
    assert "/vsdd-factory:spec" in reason, reason
    assert "vsdd lock release --force" in reason, reason


def test_wait_without_a_stamp_names_no_until(tmp_path):
    """A holder whose entry carries no stamp (``seen`` and ``taken``
    empty): the wait says no until, and keeps the continuation and the
    concrete remedies (fix-upkeep-riders-C1-2, the ``wait`` fallback)."""
    from vsdd.state.locks import _write_entries, lock_scope
    from vsdd.state.route import next_step

    root = _make_project(tmp_path, remote=False)
    _write_entries(root, [{
        "scope": lock_scope(root), "run": "R-1", "workflow": "spec",
        "subject": "", "session": "the-dead-session", "taken": "", "seen": "",
    }])
    answer = next_step(root)
    assert answer["kind"] == "human", answer
    reason = answer["args"]["reason"]
    assert reason.startswith("a run lock is held by a live run: wait; "), reason
    assert "wait until" not in reason, reason
    assert CONTINUATION in reason, reason
    assert "/vsdd-factory:spec" in reason, reason


def test_configuration_that_does_not_load_is_a_clean_refusal(tmp_path):
    """A factory.toml that does not load: the real command refuses cleanly
    — no report-only frame, no traceback — and the survey's own rule
    answers not report-only (rider ORCH-366: the handler names the loader's
    typed errors, it is never a broad except)."""
    from types import SimpleNamespace

    from vsdd.state.surveys import maintain

    root = wfmp.make(tmp_path, product_cycle=False)
    config_path = root / ".factory" / "factory.toml"
    config_path.write_text("this is [[[ not toml\n", encoding="utf-8")
    code, data, err = wfmp.survey(root)
    assert code == 1, (code, err)
    assert data["ok"] is False, data
    assert "does not load" in data["error"], data
    assert data["config"]["frame"] == {}, data
    assert "Traceback" not in err, err

    ctx = SimpleNamespace(args=SimpleNamespace(report_only=False), root=root)
    assert maintain._report_only_state(ctx) == (False, "", "")

    config_path.write_bytes(b"\xff\xff not utf-8 \xfe\n")
    assert maintain._report_only_state(ctx) == (False, "", "")
