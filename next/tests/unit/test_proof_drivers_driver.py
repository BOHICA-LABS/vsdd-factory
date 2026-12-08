"""The driver tests (plan 7, ``dr``): the loop of 5.2 row by row on
injected snapshots, the watch of D4, the stops of 5.1, and -- through the
command and the stand-in world -- a typed answer the real ``decisions``
rule settles and the reply that resumes.

The loop tests stub the acts on the Driver instance: the row order, the
fingerprints and the guards are the code under test, not the sessions.
"""

from __future__ import annotations

import json
import os
import shlex
from pathlib import Path

import pytest

from tests.e2e.proofs import record as RC
from tests.e2e.proofs.driver import Driver, Stop
from tests.e2e.proofs.script import load as load_script

# widen-proof-drivers-r2-C2-2: the PATH stand-ins around every test here
from tests.unit.proof_drivers_world import claude_stand_ins_on_path  # noqa: F401

SCRIPT = """
proof = "tiny"
recipe = "empty"

[caps.w]
usd = { cheap = 1.0, "*" = 2.0 }
minutes = { cheap = 5, "*" = 5 }
tools = "story"

[answers]
brief = "approve"
spec = "approve"

[[phase]]
name = "go"
goal = ["next=done"]
caps = "w"

  [[phase.open]]
  id = "start"
  act = "session"
  text = "begin"
  caps = "w"
"""


def _script(tmp_path: Path, text: str = SCRIPT) -> object:
    path = tmp_path / "tiny.toml"
    path.write_text(text, encoding="utf-8")
    return load_script(path)


def _snap(n, *, next_=("human", "", None), decisions=None, condition="none",
          cycle=None, heads=None):
    kind, command, args = next_
    return {
        "n": n, "at": "t", "exit": 0,
        "status": {"condition": condition,
                   "next": {"kind": kind, "command": command, "args": args or {}},
                   "decisions": decisions or [], "cycle": cycle},
        "heads": heads or {},
        "fault": "",
    }


DECIDED = {"id": "brief", "kind": "brief", "question": "q", "packet": "p.md",
           "blocked": False}


class Recorder:
    """The acts, stubbed: each records the snapshot it acted on and moves
    the world the way the real act would, so the loop converges."""

    def __init__(self, driver: Driver, holder: dict, clears: bool = True):
        self.driver = driver
        self.snaps = holder["snaps"]
        self.clears = clears
        self.calls: list[tuple[str, str]] = []
        driver.play_row = self._row
        driver.play_decide = self._decide
        driver.play_drive = self._drive
        driver._before_session = lambda *a, **k: None

    def _row(self, row) -> None:
        self.calls.append(("row", row.id))
        self.driver.turns.append({"row": row.id, "attempt": None})

    def _decide(self, decision, phase) -> None:
        self.calls.append(("decide", decision["id"]))
        if not self.clears:
            return
        for snap in self.snaps:
            snap["status"]["decisions"] = [
                row for row in snap["status"]["decisions"]
                if row.get("id") != decision["id"]]

    def _drive(self, phase, command: str) -> None:
        self.calls.append(("drive", command))


def _machine(tmp_path, snaps, script_text=SCRIPT):
    script = _script(tmp_path, script_text)
    driver = Driver(script=script, run_dir=tmp_path / "run",
                    project=tmp_path, plugin=tmp_path, double=tmp_path)
    state = {"n": 0, "snaps": snaps}

    def snapshot():
        state["n"] += 1
        return snaps[min(state["n"] - 1, len(snaps) - 1)]

    driver.snapshot = snapshot
    recorder = Recorder(driver, state)
    return driver, recorder


def test_row_2_plays_undone_opening_rows_first(tmp_path):
    snaps = [_snap(1), _snap(2)]
    driver, recorder = _machine(tmp_path, snaps)
    from tests.e2e.proofs.driver import play

    state, stop = play(driver)
    assert ("row", "start") in recorder.calls
    # the row played once, then the goal (next=done never held) leaves the
    # run to a person
    assert recorder.calls.count(("row", "start")) == 1
    assert state == "stopped" and stop.reason == "needs_person"


def test_loop_answers_decisions_before_driving(tmp_path):
    """Row 4 before row 5; two decisions in status order; a workflow beside
    a decision waits for the decisions."""
    snaps = [
        _snap(1, decisions=[DECIDED]),
        _snap(2, decisions=[DECIDED]),
        _snap(3, next_=("workflow", "spec", {}), decisions=[
            {"id": "spec", "kind": "spec", "question": "q", "packet": "p",
             "blocked": False}]),
        _snap(4, next_=("workflow", "spec", {})),
        _snap(5, next_=("done", "", {})),
    ]
    driver, recorder = _machine(tmp_path, snaps)
    from tests.e2e.proofs.driver import play

    state, stop = play(driver)
    assert recorder.calls == [
        ("row", "start"), ("decide", "brief"), ("decide", "spec"),
        ("drive", "spec")], recorder.calls
    # row 4 answered both decisions before row 5 drove once
    assert (state, stop) == ("done", None)


def test_phase_goal_advances_and_last_goal_ends_done(tmp_path):
    script_text = SCRIPT + '''

[[phase]]
name = "second"
goal = ["next=done"]
caps = "w"

  [[phase.open]]
  id = "finale"
  act = "session"
  text = "again"
  caps = "w"
'''
    snaps = [_snap(1), _snap(2, next_=("done", "", {})),
             _snap(3, next_=("done", "", {}))]
    driver, recorder = _machine(tmp_path, snaps, script_text)
    from tests.e2e.proofs.driver import play

    state, stop = play(driver)
    assert ("row", "start") in recorder.calls and ("row", "finale") in recorder.calls
    assert state == "done"


def test_no_progress_after_row_5_fingerprint(tmp_path):
    """A `queued` story: a workflow next with the heads moved types `drive`
    again; the fingerprint unchanged answers `no_progress`."""
    snaps = [
        _snap(1, next_=("workflow", "wave", {}), heads={"main": "a"}),
        _snap(2, next_=("workflow", "wave", {}), heads={"main": "b"}),
        _snap(3, next_=("workflow", "wave", {}), heads={"main": "b"}),
    ]
    driver, recorder = _machine(tmp_path, snaps)
    driver.script.phases[0].open = []
    from tests.e2e.proofs.driver import play

    state, stop = play(driver)
    assert recorder.calls == [("drive", "wave"), ("drive", "wave")]
    assert state == "stopped" and stop.reason == "no_progress"


def test_needs_person_when_the_fingerpring_repeats_after_a_reply(tmp_path):
    snaps = [
        _snap(1, decisions=[DECIDED]),
        _snap(2, decisions=[DECIDED]),
    ]
    driver, recorder = _machine(tmp_path, snaps)
    recorder.clears = False  # the answer was refused: nothing moved
    from tests.e2e.proofs.driver import play

    state, stop = play(driver)
    assert state == "stopped" and stop.reason == "needs_person"
    assert "brief" in stop.detail and "was refused" in stop.detail
    assert stop.answer == "/vsdd-factory:decide brief approve"


def test_until_is_not_judged_on_the_build_snapshot(tmp_path):
    """The build's snapshot holds the condition already; ``--until`` must
    still let the first act play, and stop on the acted one."""
    snaps = [
        _snap(1, condition="ready"),
        _snap(2, condition="ready"),
    ]
    driver, recorder = _machine(tmp_path, snaps)
    driver.until = "condition=ready"
    from tests.e2e.proofs.driver import play

    state, stop = play(driver)
    assert ("row", "start") in recorder.calls  # the act played
    assert state == "stopped" and stop.reason == "until"


def test_fault_stops_status(tmp_path):
    snaps = [_snap(1, decisions=[DECIDED]),
             {"n": 2, "at": "t", "exit": 2, "status": None,
              "heads": {}, "fault": "status exited 2"}]
    driver, recorder = _machine(tmp_path, snaps)
    from tests.e2e.proofs.driver import play

    state, stop = play(driver)
    assert state == "stopped" and stop.reason == "status"
    assert "status exited 2" in stop.detail


def test_an_opening_rows_failed_expect_stops_expect(tmp_path):
    script_text = SCRIPT.replace('  caps = "w"\n', '  caps = "w"\n  expect = ["condition=ready"]\n', 1)
    snaps = [_snap(1), _snap(2, condition="none")]
    driver, recorder = _machine(tmp_path, snaps, script_text)
    driver.script.phases[0].open[0].expect = _conditions("condition=ready")
    from tests.e2e.proofs.driver import play

    state, stop = play(driver)
    assert state == "stopped" and stop.reason == "expect"
    assert "start" in stop.detail


def _conditions(*words):
    from tests.e2e.proofs.script import parse_conditions

    return parse_conditions(list(words), "test")


def test_needs_person_when_no_row_applies(tmp_path):
    snaps = [_snap(1, next_=("human", "", {"reason": "your move"}))]
    driver, recorder = _machine(tmp_path, snaps)
    driver.script.phases[0].open = []
    from tests.e2e.proofs.driver import play

    state, stop = play(driver)
    assert state == "stopped" and stop.reason == "needs_person"
    assert "your move" in stop.detail


def test_guards_before_a_session(tmp_path):
    script = _script(tmp_path)
    driver = Driver(script=script, run_dir=tmp_path, project=tmp_path, plugin=tmp_path,
                    double=tmp_path, total_usd=2.5, claude_bin=tmp_path / "stub-claude")
    driver._before_session("w")  # booked 0 + cap 1 <= 2.5
    driver.book.spent("s-1", 2.0)
    driver.book.spent("s-1", 2.4)
    driver.turns = [_turn_stub(driver) for _ in range(script.max_turns)]
    with pytest.raises(Stop) as raised:
        driver._before_session("w")
    assert raised.value.reason == "turns"


def _turn_stub(driver):
    return {"n": len(driver.turns) + 1, "attempt": 1, "row": "start"}


def test_total_guard(tmp_path):
    script = _script(tmp_path)
    driver = Driver(script=script, run_dir=tmp_path, project=tmp_path, plugin=tmp_path,
                    double=tmp_path, total_usd=1.5, claude_bin=tmp_path / "stub-claude")
    driver.book.spent("s-1", 1.2)
    with pytest.raises(Stop) as raised:
        driver._before_session("w")
    assert raised.value.reason == "total"
    assert "1.2 booked" in raised.value.detail


def test_a_failed_verdict_stops_origin(tmp_path):
    """``dr::origin``: after a session whose origin verdict is ``failed``
    the driver stops ``origin`` and names the reason."""
    driver = Driver(script=_script(tmp_path), run_dir=tmp_path, project=tmp_path,
                    plugin=tmp_path, double=tmp_path, claude_bin=tmp_path / "stub-claude")

    class _A:
        killed = False
        n = 1
        seconds = 1.0
        exit_code = 0
        result = {"subtype": "success", "is_error": False}

    with pytest.raises(Stop) as raised:
        driver._after_session({"origin": {"state": "failed", "reason": "digest"}},
                              _A())
    assert raised.value.reason == "origin" and "digest" in raised.value.detail
    # a passed verdict stops nothing
    driver._after_session({"origin": {"state": "passed", "reason": "held"}}, _A())


def test_done_rows_judges_the_rows_own_newest_turn(tmp_path):
    """widen-proof-drivers-r2-C1-1: the ruling is applied to the row whose
    newest attempt-turn is read, not to the loop's leftover row -- the row
    of the LAST turn in the record. An api_error first session of
    ``start`` followed by a turn of ANOTHER row (a recovered turn), or by
    a turn with no attempt, still leaves ``start`` undone; the command's
    own shape -- the api_error turn followed by a held turn of the same
    row -- reads ``start`` done."""
    driver = Driver(script=_script(tmp_path), run_dir=tmp_path / "run",
                    project=tmp_path, plugin=tmp_path, double=tmp_path,
                    claude_bin=tmp_path / "stub-claude")
    run_dir = tmp_path / "run"
    (run_dir / "attempt-1").mkdir(parents=True)
    (run_dir / "attempt-1" / "result.json").write_text(json.dumps(
        {"subtype": "success", "is_error": False, "num_turns": 0,
         "total_cost_usd": 0.0, "session_id": "s-dead",
         "terminal_reason": "api_error"}), encoding="utf-8")
    (run_dir / "attempt-2").mkdir(parents=True)
    (run_dir / "attempt-2" / "result.json").write_text(json.dumps(
        {"subtype": "success", "is_error": False, "num_turns": 1,
         "total_cost_usd": 0.1}), encoding="utf-8")
    dead = {"row": "start", "attempt": 1}
    recovered = {"row": "recovered", "attempt": 2}
    mark = {"row": "mark", "attempt": None}
    # a recovered turn of another row follows the dead session ...
    driver.turns = [dead, recovered]
    done = driver.done_rows()
    assert "start" not in done, done
    # ... a turn with no attempt follows it ...
    driver.turns = [dead, mark]
    done = driver.done_rows()
    assert "start" not in done, done
    # ... and the command's own shape: the held turn of the same row ends it
    driver.turns = [dead, {"row": "start", "attempt": 2}]
    done = driver.done_rows()
    assert "start" in done, done


def test_a_turn_that_answers_in_error_stops_session(tmp_path):
    """WR-4: a turn that ends with no result, an ``is_error`` result, a
    subtype other than ``success``, or a non-zero exit stops ``session`` --
    the next row is never typed over a failed answer. Exit 97 of the
    real-run guard is a stop like any other, never tried again; the exit
    code and the guard's last stderr line reach the detail whatever the
    result (WR-4)."""
    driver = Driver(script=_script(tmp_path), run_dir=tmp_path, project=tmp_path,
                    plugin=tmp_path, double=tmp_path, claude_bin=tmp_path / "stub-claude")

    class _A:
        killed = False
        n = 1
        seconds = 1.0
        exit_code = 0
        result = {}

    with pytest.raises(Stop) as raised:
        driver._after_session({"origin": {"state": "passed"}}, _A())
    assert raised.value.reason == "session" and "no result" in raised.value.detail
    _A.result = {"subtype": "error_max_budget_usd", "is_error": True}
    with pytest.raises(Stop) as raised:
        driver._after_session({"origin": {"state": "passed"}}, _A())
    assert raised.value.reason == "session"
    assert "error_max_budget_usd" in raised.value.detail
    _A.result = {"subtype": "success", "is_error": False}
    _A.exit_code = 97
    (tmp_path / "attempt-1").mkdir(parents=True, exist_ok=True)
    (tmp_path / "attempt-1" / "stderr.txt").write_text("a protected path\n",
                                                       encoding="utf-8")
    with pytest.raises(Stop) as raised:
        driver._after_session({"origin": {"state": "passed"}}, _A())
    assert raised.value.reason == "session"
    assert "97" in raised.value.detail and "a protected path" in raised.value.detail
    # WR-4: an attempt that exits 97 AND leaves no result -- the guard's
    # kill -- reads the exit code and the stderr line, not 'left no result'
    _A.result = {}
    with pytest.raises(Stop) as raised:
        driver._after_session({"origin": {"state": "passed"}}, _A())
    assert raised.value.reason == "session"
    assert "97" in raised.value.detail and "a protected path" in raised.value.detail
    assert "left no result" not in raised.value.detail
    _A.exit_code = 0
    _A.result = {"subtype": "success", "is_error": False}
    driver._after_session({"origin": {"state": "passed"}}, _A())  # well: no stop


def test_a_timed_out_attempt_stops_timeout(tmp_path):
    """5.2: an attempt the watch's cap ended stops ``timeout``."""
    driver = Driver(script=_script(tmp_path), run_dir=tmp_path, project=tmp_path,
                    plugin=tmp_path, double=tmp_path, claude_bin=tmp_path / "stub-claude")
    (tmp_path / "run.json").write_text(
        json.dumps({"attempts": [{"n": 1, "timed_out": True}]}), encoding="utf-8")

    class _A:
        killed = False
        n = 1
        seconds = 1.0
        exit_code = None
        result = {"subtype": "success", "is_error": False}

    with pytest.raises(Stop) as raised:
        driver._after_session({"origin": {"state": "passed"}}, _A())
    assert raised.value.reason == "timeout"
    (tmp_path / "run.json").write_text(
        json.dumps({"attempts": [{"n": 1, "timed_out": False}]}), encoding="utf-8")
    driver._after_session({"origin": {"state": "passed"}}, _A())


def test_a_killed_session_is_never_resumed(tmp_path):
    script = _script(tmp_path)
    driver = Driver(script=script, run_dir=tmp_path, project=tmp_path, plugin=tmp_path,
                    double=tmp_path, claude_bin=tmp_path / "stub-claude")

    class _A:
        killed = True
        session_id = "s-k"
        result = {"subtype": "success", "is_error": False}
        n = 1
        seconds = 1.0
        exit_code = 0

    driver._remember(_A())
    assert driver.newest_self_ended == ""
    _A.killed = False
    driver._remember(_A())
    assert driver.newest_self_ended == "s-k"


# --------------------------------------------------------------------------
# The watch (D4), directly


def test_watch_copies_kept_files_and_answers_passes(tmp_path):
    script = _script(tmp_path)
    run_dir = tmp_path / "run"
    project = run_dir / "project"
    local = project / ".factory" / "local"
    (local / "evidence" / "S-9.01").mkdir(parents=True)
    (local / "runs" / "wf").mkdir(parents=True)
    (local / "evidence" / "S-9.01" / "red.abc123.json").write_text("{}", encoding="utf-8")
    (local / "runs" / "wf" / "story.json").write_text("{}", encoding="utf-8")
    (local / "notes.json").write_text("{}", encoding="utf-8")  # not KEEP
    driver = Driver(script=script, run_dir=run_dir, project=project, plugin=run_dir / "p",
                    double=run_dir / "gh-double", claude_bin=tmp_path / "stub-claude")
    from tests.doubles.gh import control

    control.seed(run_dir / "gh-double", "")
    from tests.doubles.gh import gh_double

    gh_double.update_state(run_dir / "gh-double", lambda s: s | {"pulls": [
        {"number": 1, "state": "OPEN", "title": "x"},
        {"number": 2, "state": "CLOSED", "title": "y"}]})
    answer = driver.watch(run_dir, run_dir / "attempt-1")
    assert answer == ""
    kept = run_dir / "kept"
    assert (kept / "evidence" / "S-9.01" / "red.abc123.json").is_file()
    assert (kept / "runs" / "wf" / "story.json").is_file()
    assert not (kept / "notes.json").exists()
    state = control.read(run_dir / "gh-double")
    assert state.get("checks", {}).get("1"), "the OPEN pull got its pass"
    assert state["checks"]["1"][0]["bucket"] == "pass", (
        "the watch's answer is a pass, the bucket a proof can build on")
    assert not state.get("checks", {}).get("2"), (
        "a CLOSED pull gets no checks: the watch filters by the state")
    assert RC.kept_count(run_dir) == 2, "the kept count reads kept/'s files"
    # a fault of the watch is a named line, never a swallowed error (WR-9):
    # the double's state unreadable is 5.1's fault, recorded verbatim
    def broken():
        raise RuntimeError("injected fault")

    driver._watch_pulls = broken
    driver.watch(run_dir, run_dir / "attempt-1")  # copies or faults, never raises
    assert driver.watch_faults, "the fault is recorded"
    assert "injected fault" in driver.watch_faults[-1]
    assert all(isinstance(f, str) for f in driver.watch_faults)


def test_a_dropped_evidence_file_survives_under_kept(tmp_path):
    """An evidence record the session wrote and dropped is under ``kept/``:
    the watch copied it while the session ran."""
    script = _script(tmp_path)
    run_dir = tmp_path / "run"
    project = run_dir / "project"
    local = project / ".factory" / "local"
    evidence = local / "evidence" / "S-9.01"
    evidence.mkdir(parents=True)
    record = evidence / "red.abc123.json"
    record.write_text("{}", encoding="utf-8")
    driver = Driver(script=script, run_dir=run_dir, project=project, plugin=run_dir / "p",
                    double=run_dir / "gh-double", claude_bin=tmp_path / "stub-claude")
    driver.watch(run_dir, run_dir / "attempt-1")
    record.unlink()
    assert (run_dir / "kept" / "evidence" / "S-9.01" / "red.abc123.json").is_file()
    # a changed file is copied again
    record.write_text("{\"seq\": 2}", encoding="utf-8")
    driver.watch(run_dir, run_dir / "attempt-1")
    assert json.loads((run_dir / "kept" / "evidence" / "S-9.01" /
                       "red.abc123.json").read_text()) == {"seq": 2}


def test_a_killed_attempt_stops_session(tmp_path):
    """5.2: a session the driver ended mid-flight stops ``session`` -- its
    answer's end was not its own, so nothing after it is typed."""
    driver = Driver(script=_script(tmp_path), run_dir=tmp_path, project=tmp_path,
                    plugin=tmp_path, double=tmp_path, claude_bin=tmp_path / "stub-claude")

    class _A:
        killed = True
        kill = "the time limit"
        n = 1
        seconds = 1.0
        exit_code = None
        result = {"subtype": "success", "is_error": False}

    with pytest.raises(Stop) as raised:
        driver._after_session({"origin": {"state": "passed"}}, _A())
    assert raised.value.reason == "session"
    assert "the time limit" in raised.value.detail


def test_a_status_without_next_or_decisions_is_a_fault(tmp_path):
    """5.1: a status object without ``next`` and ``decisions`` is a fault,
    read from the snapshot; a project of no factory state yet is bare, its
    reply kept, never a made-up object (WR-19)."""
    plugin = tmp_path / "plugin"
    (plugin / "bin").mkdir(parents=True)
    (plugin / "bin" / "vsdd").write_text(
        "#!/bin/sh\necho '{}'\n", encoding="utf-8")
    (plugin / "bin" / "vsdd").chmod(0o755)
    driver = Driver(script=_script(tmp_path), run_dir=tmp_path,
                    project=tmp_path / "project", plugin=plugin, double=tmp_path, claude_bin=tmp_path / "stub-claude")
    exit_code, status_obj, fault, bare, _reply = driver._status()
    assert fault and "no object with next and decisions" in fault
    assert status_obj is None and bare is False
    # the bare world: status refuses an uninitialised project, the reply
    # travels, and no status object is invented
    (plugin / "bin" / "vsdd").write_text(
        "#!/bin/sh\necho 'not an initialised vsdd-factory project' >&2\nexit 2\n",
        encoding="utf-8")
    (tmp_path / "project").mkdir()
    exit_code, status_obj, fault, bare, reply = driver._status()
    assert bare is True and status_obj is None and fault == ""
    assert "not an initialised" in reply
    taken = driver.snapshot()
    assert taken["bare"] is True and taken["fault"] == ""
    assert taken["status"] is None and "not an initialised" in taken["reply"]


# --------------------------------------------------------------------------
# The fixes of the second round: the caps a loop turn carries (WR-3), the
# stale-lock wait (WR-5 part 6), a --say with a quote (WR-7), the terminal
# command's cap (WR-18), row 6's named decisions (WR-20) and the commit
# act's clean git steps (WR-22).


def test_a_loop_turns_session_carries_the_caps(tmp_path, monkeypatch):
    """WR-3: the decide turn's session carries the phase's cap -- the
    figure as the session's ``--max-budget-usd``, the tools, and the
    minutes as the session's time limit."""
    import tests.e2e.proofs.driver as DR

    captured = {}

    class _A:
        n = 1
        session_id = "s-x"
        exit_code = 0
        killed = False
        seconds = 1.0
        transcripts = {}
        records = []
        result = {"subtype": "success", "is_error": False,
                  "permission_denials": []}

    def fake_run_attempt(probe, run_dir, options):
        captured["probe"], captured["options"] = probe, dict(options)
        return _A()

    monkeypatch.setattr(DR, "run_attempt", fake_run_attempt)
    driver = Driver(script=_script(tmp_path), run_dir=tmp_path / "run",
                    project=tmp_path, plugin=tmp_path, double=tmp_path, claude_bin=tmp_path / "stub-claude")
    monkeypatch.setattr(driver, "watch", lambda *a, **k: "")
    driver.play_decide({"id": "brief", "kind": "brief", "words": "approve"},
                       driver.phase())
    options = captured["options"]
    assert options["timeout_seconds"] == 300.0, "the cap's five minutes"
    from tests.e2e.probes.story import ALLOWED_TOOLS

    assert options["allowed_tools"] == ALLOWED_TOOLS
    assert captured["probe"].budget_usd == {"cheap": 1.0, "*": 1.0}


def test_the_stale_lock_wait_ends_when_the_lock_reads_stale(tmp_path, monkeypatch):
    """WR-5 part 6: the wait ends when the lock reads stale, and the note
    names the stale lock -- a live lock is what waits."""
    import tests.e2e.proofs.driver as DR

    plugin = tmp_path / "plugin" / "bin"
    plugin.mkdir(parents=True)
    count = tmp_path / "calls"
    vsdd = plugin / "vsdd"
    vsdd.write_text(
        "#!/bin/sh\n"
        "n=$(cat \"$CALLS\" 2>/dev/null || echo 0)\n"
        "n=$((n+1))\n"
        "echo $n > \"$CALLS\"\n"
        "if [ \"$n\" = 1 ]; then\n"
        "  printf '%s' '{\"next\":{\"kind\":\"human\",\"command\":\"\","
        "\"args\":{\"reason\":\"a run lock is held by a live run\"}},"
        "\"decisions\":[]}'\n"
        "else\n"
        "  printf '%s' '{\"next\":{\"kind\":\"workflow\",\"command\":\"spec\","
        "\"args\":{\"problem\":\"lock_stale\"}},\"decisions\":[]}'\n"
        "fi\n",
        encoding="utf-8")
    vsdd.chmod(0o755)
    monkeypatch.setenv("CALLS", str(count))
    driver = Driver(script=_script(tmp_path), run_dir=tmp_path / "run",
                    project=tmp_path / "project", plugin=plugin.parent,
                    double=tmp_path, claude_bin=tmp_path / "stub-claude")
    monkeypatch.setattr(DR.Driver, "LOCK_POLL_SECONDS", 0.0)
    # the wait's ceiling is patched too, so a break that never reads the
    # stale lock fails fast instead of standing the 25 minutes out
    monkeypatch.setattr(DR.Driver, "LOCK_WAIT_SECONDS", 2.0)
    note = driver.wait_for_stale_lock()
    assert note.startswith("the lock reads stale"), note
    assert "lock_stale" in note


def test_a_say_with_a_quote_is_refused(tmp_path):
    """5.1: a ``--say`` text with a quote is refused -- one argv word, no
    shell -- before anything is typed."""
    snaps = [_snap(1)]
    driver, _recorder = _machine(tmp_path, snaps)
    calls = []
    driver.play_say = lambda text, phase: calls.append(text)
    driver.say = "extend the brief, o'clock"
    from tests.e2e.proofs.driver import play

    state, stop = play(driver)
    assert calls == [], "the quote is judged before the say is typed"
    assert state == "stopped" and stop.reason == "needs_person"
    assert "no quote in the text" in stop.detail
    # the remedy: the text without the quote is typed
    driver.say = "extend the brief"
    state, stop = play(driver)
    assert calls == ["extend the brief"]


def test_needs_person_names_the_open_decisions(tmp_path):
    """Row 6 (WR-20): the stop's detail names every open decision by its id
    and kind -- a stop at an unanswered assessment is told as what it is."""
    snaps = [_snap(1, decisions=[{"id": "port", "kind": "assessment",
                                  "question": "q", "packet": "p",
                                  "blocked": True}])]
    driver, _recorder = _machine(tmp_path, snaps)
    driver.script.phases[0].open = []
    from tests.e2e.proofs.driver import play

    state, stop = play(driver)
    assert state == "stopped" and stop.reason == "needs_person"
    assert "port" in stop.detail and "assessment" in stop.detail


def test_a_terminal_command_past_its_cap_stops_terminal(tmp_path, monkeypatch):
    """WR-18: a terminal command past the cap is a stop ``terminal``, never
    an exception past the loop."""
    import tests.e2e.proofs.driver as DR

    plugin = tmp_path / "slow" / "bin"
    plugin.mkdir(parents=True)
    vsdd = plugin / "vsdd"
    vsdd.write_text("#!/bin/sh\nsleep 2\n", encoding="utf-8")
    vsdd.chmod(0o755)
    driver = Driver(script=_script(tmp_path), run_dir=tmp_path, project=tmp_path,
                    plugin=plugin.parent, double=tmp_path, claude_bin=tmp_path / "stub-claude")
    monkeypatch.setattr(DR, "STATUS_SECONDS", 0.5)
    with pytest.raises(Stop) as raised:
        driver._terminal_turn("vsdd status", row_id="t")
    assert raised.value.reason == "terminal"
    assert "cap" in raised.value.detail


def test_an_api_error_session_stops_api_error(tmp_path, monkeypatch):
    """ORCH-370: a session the platform ended on a server error before its
    first model answer stops ``api_error`` -- both shapes of the mark
    (``terminal_reason``, and an error result with an ``api_error_status``),
    and never when ``modelUsage`` stands: a session that ended on a server
    error after its records are written is judged by them, as today."""
    driver = Driver(script=_script(tmp_path), run_dir=tmp_path, project=tmp_path,
                    plugin=tmp_path, double=tmp_path, claude_bin=tmp_path / "stub-claude")
    (tmp_path / "run.json").write_text(json.dumps({"attempts": []}), encoding="utf-8")

    class _A:
        killed = False
        n = 1
        seconds = 1.0
        exit_code = 0

    turn = {"origin": {"state": "passed", "reason": "held"}}
    _A.result = {"subtype": "success", "terminal_reason": "api_error"}
    with pytest.raises(Stop) as raised:
        driver._after_session(dict(turn), _A())
    assert raised.value.reason == "api_error"
    assert "api_error" in raised.value.detail and "attempt-1" in raised.value.detail
    _A.result = {"subtype": "error", "is_error": True, "api_error_status": "529"}
    with pytest.raises(Stop) as raised:
        driver._after_session(dict(turn), _A())
    assert raised.value.reason == "api_error"
    assert "529" in raised.value.detail
    # the records stand: the session is judged by them, never api_error
    _A.result = {"subtype": "success", "is_error": True, "api_error_status": "529",
                 "modelUsage": {"input_tokens": 3}}
    with pytest.raises(Stop) as raised:
        driver._after_session(dict(turn), _A())
    assert raised.value.reason == "session"
    # a well-answered session stops nothing
    _A.result = {"subtype": "success", "is_error": False,
                 "modelUsage": {"input_tokens": 3}}
    driver._after_session(dict(turn), _A())


def test_the_commit_act_runs_its_git_steps_clean(tmp_path, monkeypatch):
    """WR-22: the commit act's git steps run with a closed standard input
    and no ``VSDD_*`` or ``CLAUDE*`` variable -- a hook in the project sees
    none of them, though the caller's environment holds both."""
    import os
    import subprocess

    project = tmp_path / "proj"
    project.mkdir()

    def git(*args):
        subprocess.run(["git", *args], cwd=project, check=True,
                       capture_output=True)

    git("init", "-q", "-b", "main")
    git("config", "user.name", "t")
    git("config", "user.email", "t@example.invalid")
    git("config", "commit.gpgsign", "false")
    hook = project / ".git" / "hooks" / "pre-commit"
    hook.write_text(f"#!/bin/sh\nenv > {shlex.quote(str(tmp_path / 'hook.env'))}\n"
                    "exit 0\n",
                    encoding="utf-8")
    hook.chmod(0o755)
    monkeypatch.setenv("VSDD_PROBE", "1")
    monkeypatch.setenv("CLAUDE_CODE_PROBE", "1")
    assert os.environ.get("VSDD_PROBE") == "1"
    script = _script(tmp_path)
    script.recipe = "brownfield"
    driver = Driver(script=script, run_dir=tmp_path, project=project,
                    plugin=tmp_path, double=tmp_path, claude_bin=tmp_path / "stub-claude")
    driver._commit_turn("tally/audit.py=audit", row_id="mark")
    seen = (tmp_path / "hook.env").read_text(encoding="utf-8")
    assert "VSDD_PROBE" not in seen, seen
    assert "CLAUDE_CODE_PROBE" not in seen, seen
    assert (project / "tally" / "audit.py").is_file()


def test_the_default_claude_is_refused_in_a_session(tmp_path, monkeypatch):
    """WR-C1-1, the driver's half: ``_session_turn`` -- the one place a
    session starts -- refuses the default binary under a test with the
    sentence, before ``run_attempt`` is reached. The refusing stand-in
    first on the PATH and the replaced ``run_attempt`` stand guard also
    when a break row drops the refusal: the test then fails on
    ``run_attempt``, never on a real program."""
    from tests.e2e.proofs import driver as driver_module

    (tmp_path / "run").mkdir()
    folder, (log, log_code) = _refusing_path(tmp_path)
    monkeypatch.setenv("PATH", f"{folder}{os.pathsep}{os.environ['PATH']}")

    def never(*args, **kwargs):
        raise AssertionError("run_attempt was reached under a test: the "
                             "default claude refusal did not stand")

    monkeypatch.setattr(driver_module, "run_attempt", never)
    driver = Driver(script=_script(tmp_path), run_dir=tmp_path / "run",
                    claude_bin=driver_module.DEFAULT_CLAUDE, project=tmp_path,
                    plugin=tmp_path, double=tmp_path)
    with pytest.raises(Stop) as raised:
        driver._session_turn("begin", row_id="start", caps="w", workflow="")
    assert raised.value.reason == "terminal", raised.value
    assert "the default claude is not played under a test" in raised.value.detail
    assert "--claude" in raised.value.detail
    # nothing was made: no run record, no attempt folder, no call recorded
    assert not (tmp_path / "run" / "run.json").is_file()
    assert not list((tmp_path / "run").glob("attempt-*"))
    assert _log_lines(log) == [], _log_lines(log)
    assert _log_lines(log_code) == [], _log_lines(log_code)


def test_a_drifted_default_literal_is_refused_in_a_session(tmp_path, monkeypatch):
    """widen-proof-drivers-r2-C2-1: the refusal judges what the call was
    given -- any bare program name, whatever the default's value reads. A
    ``claude_bin`` of ``claude-code`` (the drifted literal the break row
    ``run-claude-default-literal`` types) stops ``terminal`` before
    ``run_attempt`` is reached, where the old comparison with
    ``DEFAULT_CLAUDE`` let the PATH answer for the program."""
    import os

    from tests.e2e.proofs import driver as driver_module

    (tmp_path / "run").mkdir()
    folder, (log, log_code) = _refusing_path(tmp_path)
    monkeypatch.setenv("PATH", f"{folder}{os.pathsep}{os.environ['PATH']}")

    def never(*args, **kwargs):
        raise AssertionError("run_attempt was reached under a test: the "
                             "bare-program refusal did not stand")

    monkeypatch.setattr(driver_module, "run_attempt", never)
    driver = Driver(script=_script(tmp_path), run_dir=tmp_path / "run",
                    claude_bin="claude-code", project=tmp_path,
                    plugin=tmp_path, double=tmp_path)
    with pytest.raises(Stop) as raised:
        driver._session_turn("begin", row_id="start", caps="w", workflow="")
    assert raised.value.reason == "terminal", raised.value
    assert "the default claude is not played under a test" in raised.value.detail
    assert "--claude" in raised.value.detail
    # nothing was made and no program on the PATH was asked for anything
    assert not (tmp_path / "run" / "run.json").is_file()
    assert not list((tmp_path / "run").glob("attempt-*"))
    assert _log_lines(log) == [], _log_lines(log)
    assert _log_lines(log_code) == [], _log_lines(log_code)


def test_a_guard_kill_reads_its_exit_before_the_origin(tmp_path):
    """WR-proof-drivers-4: a session the guard ends at exit 97 before any
    run record reads origin ``failed``/``no_record`` -- the stop is
    ``session`` with the code and the guard's last stderr line, judged
    before the origin verdict, and the turn's stored origin stands
    unchanged."""
    driver = Driver(script=_script(tmp_path), run_dir=tmp_path, project=tmp_path,
                    claude_bin=tmp_path / "stub-claude", plugin=tmp_path,
                    double=tmp_path)
    (tmp_path / "attempt-1").mkdir(parents=True, exist_ok=True)
    (tmp_path / "attempt-1" / "stderr.txt").write_text(
        "the guard: launch refused\n", encoding="utf-8")

    class _A:
        killed = False
        n = 1
        seconds = 1.0
        exit_code = 97
        result = {}

    turn = {"prompt": "drive the workflow", "decision": None,
            "origin": {"state": "failed", "reason": "no_record"}}
    with pytest.raises(Stop) as raised:
        driver._after_session(turn, _A())
    assert raised.value.reason == "session", raised.value
    assert "97" in raised.value.detail and "the guard: launch refused" \
        in raised.value.detail, raised.value.detail
    # the turn's stored origin is not rewritten by the stop
    assert turn["origin"] == {"state": "failed", "reason": "no_record"}
    # a clean exit of the same shape keeps the origin's verdict in charge
    _A.exit_code = 0
    with pytest.raises(Stop) as raised:
        driver._after_session(dict(turn), _A())
    assert raised.value.reason == "origin" and "no_record" in raised.value.detail


def test_a_refused_decides_detail_names_the_stderr(tmp_path):
    """WR-C2-4: the refused decide's ``needs_person`` detail comes from
    ``_refusal_text`` -- the result's own answer, else the last line of the
    attempt's standard error -- its one home, never the result's subtype."""
    driver = Driver(script=_script(tmp_path), run_dir=tmp_path, project=tmp_path,
                    claude_bin=tmp_path / "stub-claude", plugin=tmp_path,
                    double=tmp_path)
    (tmp_path / "run.json").write_text(
        json.dumps({"attempts": [{"n": 1, "result": {"subtype": "refused",
                                                     "is_error": True}}]}),
        encoding="utf-8")
    (tmp_path / "attempt-1").mkdir(parents=True, exist_ok=True)
    (tmp_path / "attempt-1" / "stderr.txt").write_text(
        "the digest is stale: type again\n", encoding="utf-8")

    class _A:
        killed = False
        n = 1
        seconds = 1.0
        exit_code = 0
        result = {"subtype": "refused", "is_error": True}

    turn = {"prompt": "/vsdd-factory:decide brief approve",
            "decision": {"id": "brief", "kind": "brief", "choice": "approve"},
            "origin": {"state": "passed", "reason": "held"}}
    with pytest.raises(Stop) as raised:
        driver._after_session(turn, _A())
    assert raised.value.reason == "needs_person", raised.value
    assert "the answer to brief was refused" in raised.value.detail
    assert "the digest is stale: type again" in raised.value.detail, (
        raised.value.detail)
    assert raised.value.answer == "/vsdd-factory:decide brief approve"


def _refusing_path(tmp_path):
    """The refusing stand-ins of WR-C1-1's part 4, under two names --
    ``claude`` and ``claude-code`` (widen-proof-drivers-r2-C2-1: a drifted
    default spells the second, and the PATH would answer it): each records
    the calls it is asked for and refuses; a test of the refusal holds the
    empty logs against a dropped refusal. The log's path stands quoted
    in the script (co-final-product-160-C2-1): a folder whose name holds
    a blank gathers its own calls."""
    folder = tmp_path / "refusing-path"
    folder.mkdir(exist_ok=True)
    logs = []
    for name in ("claude", "claude-code"):
        log = tmp_path / f"refusing-path-{name}.log"
        binary = folder / name
        binary.write_text(
            "#!/bin/sh\n"
            f"printf '%s\\n' \"$*\" >> {shlex.quote(str(log))}\n"
            "echo 'stand-in: refusing to start claude'\n"
            "exit 1\n",
            encoding="utf-8",
        )
        binary.chmod(0o755)
        logs.append(log)
    return folder, (logs[0], logs[1])


def _log_lines(log):
    if not log.is_file():
        return []
    return [line for line in log.read_text(encoding="utf-8").splitlines()
            if line.strip()]


def test_the_refusing_path_logs_where_it_says(tmp_path):
    """co-final-product-160-C2-1, the driver file's half: the refusing
    stand-ins of ``_refusing_path`` write their log's path quoted whole,
    so a folder whose name holds every character a shell reads in a
    word (a blank, a tab, a newline, both quotes, a dollar sign, a
    backquote, a backslash before a dollar sign, and ; & | < > ( ) * ?
    [ ] # ~ ! { } ^) gathers its own calls, and nothing spills beside
    the folder. The table's three rows of this test (the path bare;
    the path in double quotes with each dollar sign escaped; an escaper
    that knows six characters and leaves the rest bare) each leave
    these logs empty: under each, a temp folder named with a character
    that quoting leaves to the shell makes the empty logs the tests of
    the refusal hold against a dropped refusal no measure. The name
    ends with a euro sign and the character 0x7f, and its braces read
    {x,y} (co-final-product-160-IC-1: a quoting that folds the name
    to ASCII or drops its unprintable characters drops the stand-ins'
    calls; brace expansion under bash as /bin/sh is not measured --
    macOS was not played)."""
    import subprocess

    odd = ("a b'c$d\"e`f\\$g\nh\ti;j&k|l<m>n(o)p*q?r[s]t#u~v!w{x,y}y^z"
           "\u20ac\x7f")
    root = tmp_path / odd
    root.mkdir()
    folder, logs = _refusing_path(root)
    for name in ("claude", "claude-code"):
        subprocess.run([str(folder / name), "--version"], capture_output=True,
                       text=True, timeout=60, cwd=tmp_path)
    for log in logs:
        assert log.parent == root, f"the log left its folder: {log}"
        assert _log_lines(log) == ["--version"], (str(log), _log_lines(log))
    assert sorted(p.name for p in root.iterdir()) == [
        "refusing-path", "refusing-path-claude-code.log",
        "refusing-path-claude.log"], sorted(p.name for p in root.iterdir())
    known = {odd, "stand-in-path"}
    strangers = [p.name for p in tmp_path.iterdir() if p.name not in known]
    assert strangers == [], (
        f"the stand-ins wrote beside their folder: {strangers}")
