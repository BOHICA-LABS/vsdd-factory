"""The record tests (plan 7, ``rc``): every key of 3.2 on every path of
3.1, the money of ORCH-189, and the origin fold of WG6-duties-6.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.e2e import run as RN
from tests.e2e.proofs import record as RC
from tests.e2e.proofs.record import Bookkeeper

# widen-proof-drivers-r2-C2-2: the PATH stand-ins around every test here
from tests.unit.proof_drivers_world import claude_stand_ins_on_path  # noqa: F401

KEYS = {"schema", "proof", "recipe", "script", "commit", "dirty", "project", "tier",
        "claude_version", "total_usd", "state", "stop", "phase", "turns", "snapshots",
        "origin", "checks", "totals", "kept", "watch_faults"}

#: Added at the fix round (WR-5): what the stale-lock wait read.
EXTRA_KEYS = {"lock_wait"}

TOTAL_KEYS = {"cost_usd", "booked_usd", "agent_starts", "seconds", "sessions",
              "denials", "refused_steps"}

TURN_KEYS = {"n", "phase", "row", "act", "prompt", "into", "session_id", "attempt",
             "tools", "workflow", "decision", "exit_code", "killed", "seconds",
             "cost_usd", "agent_starts", "denials", "refused_steps", "runs", "origin",
             "expect", "snapshot"}

STOP_KEYS = {"reason", "detail", "resume"}


def _turn(n, *, attempt=1, session="s-1", cost=0.5, origin="passed"):
    return {
        "n": n, "phase": "go", "row": "start", "act": "session", "prompt": "p",
        "into": "" if n == 1 else "s-1", "session_id": session, "attempt": attempt,
        "tools": "", "workflow": "spec", "decision": None, "exit_code": 0,
        "killed": False, "seconds": 1.0, "cost_usd": cost, "agent_starts": 0,
        "denials": 0, "refused_steps": 0, "runs": [],
        "origin": {"state": origin, "reason": "held"}, "expect": "", "snapshot": n,
    }


def _run_with_attempts(tmp_path: Path, attempts) -> Path:
    (tmp_path / "run.json").write_text(json.dumps({"attempts": attempts}),
                                       encoding="utf-8")
    return tmp_path


def test_read_and_its_errors(tmp_path):
    with pytest.raises(OSError):
        RC.read(tmp_path)
    (tmp_path / "proof.json").write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError):
        RC.read(tmp_path)
    (tmp_path / "proof.json").write_text(json.dumps({"schema": 1}), encoding="utf-8")
    assert RC.read(tmp_path) == {"schema": 1}


def test_build_carries_every_key(tmp_path):
    record = RC.build(
        proof="green", recipe="empty",
        script={"path": "x.toml", "sha256": "ab" * 32},
        project={}, tier="cheap", claude_version="2.1.332", total_usd=60.0,
        state="done", stop={"reason": "", "detail": "", "resume": ""},
        phase="build", turns=[_turn(1)], snapshots=2,
        origin={"state": "passed", "reason": "held"}, checks=[], totals={}, kept=3,
        watch_faults=[], commit="a" * 40, dirty=False,
    )
    assert KEYS | EXTRA_KEYS <= set(record)
    assert record["state"] == "done"
    assert STOP_KEYS <= set(record["stop"])
    assert TOTAL_KEYS <= set(record["totals"])
    assert TURN_KEYS <= set(record["turns"][0])
    assert len(record["commit"]) == 40
    RC.write_atomically(tmp_path, record)
    assert RC.read(tmp_path)["proof"] == "green"
    assert record["watch_faults"] == [] and record["kept"] == 3


def test_bookkeeper_running_totals_orch189():
    """Four attempts of one session id report running totals; one attempt of
    another session; the record's sum is the two largest figures (ORCH-189)."""
    book = Bookkeeper()
    figures = [("s-1", 0.0507), ("s-1", 0.5977), ("s-1", 1.1338), ("s-1", 1.6926)]
    spent = [round(book.spent(session, figure), 4) for session, figure in figures]
    spent.append(round(book.spent("s-2", 0.2), 4))
    assert spent == [0.0507, 0.547, 0.5361, 0.5588, 0.2]
    assert book.booked == pytest.approx(0.2 + 1.6926, abs=0.001)


def test_bookkeeper_never_below_zero_and_anonymous():
    book = Bookkeeper()
    assert book.spent("s", 1.0) == 1.0
    assert book.spent("s", 0.4) == 0.0  # a cheaper figure lowers nothing
    assert book.spent("", 0.7) == 0.7   # no session id counts by itself
    assert book.booked == pytest.approx(1.7)


def test_totals_from_turns():
    book = Bookkeeper()
    turns = []
    for n, (session, figure) in enumerate([("s-1", 0.4), ("s-1", 0.6)], 1):
        turns.append(_turn(n, attempt=n, session=session,
                           cost=round(book.spent(session, figure), 4)))
    totals = book.totals(turns)
    assert TOTAL_KEYS <= set(totals)
    assert totals["cost_usd"] == pytest.approx(0.6)
    assert totals["booked_usd"] == pytest.approx(0.6)
    assert totals["sessions"] == 2


def test_origin_of_folds_the_sessions(tmp_path):
    """``OD.judge`` over the session turns' verdicts, the ``not_applicable``
    ones left out (WG6-duties-6): a reply into a session that launched
    nothing, after a passed turn, is passed."""
    from tests.e2e.proofs.driver import is_session_turn

    turns = [
        _turn(1, attempt=1, session="s-1", origin="passed"),
        _turn(2, attempt=2, session="s-1", origin="not_applicable"),
    ]
    assert all(is_session_turn(turn) for turn in turns)
    folded = RC.origin_of(turns)
    assert folded["state"] == "passed"
    none_left = RC.origin_of([_turn(1, origin="not_applicable")])
    assert none_left == {"state": "not_applicable", "reason": "no_run"}
    failed = RC.origin_of([_turn(1, origin="failed")])
    assert failed["state"] == "failed"


def test_checks_of_ties_the_origin_check(tmp_path):
    """4.2's tie: ``origin_driver``'s ``ok`` and ``counted`` answer by
    ``OD.check_origin_driver``'s own rule, read from the real function's
    answers for each state."""
    run_dir = _run_with_attempts(tmp_path, [
        {"n": 1, "origin": {"state": "passed", "reason": "held", "records": []}},
        {"n": 2, "origin": {"state": "not_applicable", "reason": "no_run",
                            "records": []}},
    ])
    checks = RC.checks_of(run_dir, [_turn(1), _turn(2, attempt=2)], fix_red=False)
    assert [check["name"] for check in checks] == ["origin_driver"]
    assert checks[0]["ok"] is True
    assert checks[0]["group"] == "enforceable"
    both = RC.checks_of(run_dir, [_turn(1), _turn(2, attempt=2)], fix_red=True)
    assert [check["name"] for check in both] == ["origin_driver", "fix_red_reads_junit"]
    # The rule's shapes, from the real function: passed -> ok, counted;
    # not_applicable -> ok, not counted; failed -> not ok, counted.
    for state, ok, counted in (("passed", True, True), ("not_applicable", True, False),
                               ("failed", False, True)):
        witness_dir = tmp_path / f"witness-{state}"
        witness_dir.mkdir()
        (witness_dir / "run.json").write_text(json.dumps(
            {"attempts": [{"n": 1, "origin": {"state": state, "reason": "r",
                                              "records": []}}]}), encoding="utf-8")
        real = RC.origin_check_result(witness_dir)
        assert bool(real.ok) is ok and bool(real.counted) is counted
    # and the run's own check agrees with the rule over the folded origin
    folded = RC.origin_of([_turn(1), _turn(2, attempt=2)])
    assert folded["state"] == "passed" and checks[0]["ok"] is True


def test_ok_of_needs_passed_and_counted_checks():
    assert RC.ok_of({"state": "passed"}, [{"ok": True, "counted": True}])
    assert not RC.ok_of({"state": "not_applicable"}, [])
    assert not RC.ok_of({"state": "passed"}, [{"ok": False, "counted": True}])
    assert RC.ok_of({"state": "passed"}, [{"ok": False, "counted": False}])


def test_commit_of_the_tree():
    commit, dirty = RC.commit_of(RN.plugin_source())
    assert len(commit) == 40
    int(commit, 16)
    assert isinstance(dirty, bool)


def test_keep_patterns():
    assert RC.KEEP == ("evidence/**/*.json", "runs/**/*.json")


def test_a_refusal_in_a_session_resumed_twice_counts_once(tmp_path, monkeypatch):
    """``rc::keys``: a resumed session's folder repeats its earlier
    transcripts, so a turn's ``refused_steps`` is the count new in it -- the
    attempt's count less the newest earlier attempt's (e2e-smoke D6, the one
    definition of a prompt count)."""
    from tests.e2e.proofs.driver import Driver
    from tests.e2e.proofs.script import load as load_script

    script_path = tmp_path / "tiny.toml"
    script_path.write_text("""
proof = "tiny"
recipe = "empty"

[caps.w]
usd = { cheap = 1.0, "*" = 2.0 }
minutes = { cheap = 5, "*" = 5 }

[[phase]]
name = "go"
goal = ["next=done"]
caps = "w"
""", encoding="utf-8")
    counts = {1: 2, 2: 5}
    import tests.e2e.probe as pb

    monkeypatch.setattr(pb, "refused_step_calls",
                        lambda attempt: [("(stub)", "tool", "{}")] * counts.get(
                            attempt.n, 0))
    driver = Driver(script=load_script(script_path), run_dir=tmp_path,
                    claude_bin=tmp_path / "stub-claude", project=tmp_path,
                    plugin=tmp_path, double=tmp_path)
    (tmp_path / "run.json").write_text(json.dumps({"attempts": [
        {"n": 1, "session_id": "s-1", "cost_usd": 0.1, "agent_starts": 0},
        {"n": 2, "session_id": "s-1", "cost_usd": 0.5, "agent_starts": 0},
    ]}), encoding="utf-8")

    class _Attempt:
        def __init__(self, n):
            self.n = n
            self.session_id = "s-1"
            self.exit_code = 0
            self.killed = False
            self.seconds = 1.0
            self.result = {}

    first = driver._turn_from(row_id="start", act="session", prompt="p", into="",
                              workflow="", decision=None, attempt=_Attempt(1),
                              tools="")
    second = driver._turn_from(row_id="decide", act="reply", prompt="p",
                               into="s-1", workflow="", decision=None,
                               attempt=_Attempt(2), tools="")
    assert first["refused_steps"] == 2
    assert second["refused_steps"] == 3, "only the refusals new in the turn"
    totals = driver.book.totals(driver.turns)
    assert totals["refused_steps"] == 5


def test_script_ref_sha(tmp_path):
    script = tmp_path / "x.toml"
    script.write_text("proof = \"x\"\n", encoding="utf-8")
    import hashlib

    reference = RC.script_ref(script)
    assert reference["sha256"] == hashlib.sha256(script.read_bytes()).hexdigest()
    assert reference["path"] == str(script)


def test_commit_of_reads_next_and_a_changed_clone_is_dirty(tmp_path):
    """``commit_of`` measures in ``next/`` (WR-10): the pathspec names the
    tree the plugin was copied from, so a changed file under
    ``next/plugins/vsdd-factory`` reads dirty -- while the same change left
    unread from the repository root would read clean."""
    import subprocess

    root = tmp_path / "repo"
    (root / "next" / "plugins" / "vsdd-factory").mkdir(parents=True)
    (root / "plugins" / "vsdd-factory").mkdir(parents=True)
    for tree in (root / "next" / "plugins" / "vsdd-factory",
                 root / "plugins" / "vsdd-factory"):
        (tree / "marker.txt").write_text("committed", encoding="utf-8")
    for argv in (["init", "-q"], ["config", "user.name", "t"],
                 ["config", "user.email", "t@t"],
                 ["add", "-A"], ["commit", "-q", "-m", "base"]):
        subprocess.run(["git", *argv], cwd=root, check=True, capture_output=True)
    plugin_source = root / "next" / "plugins" / "vsdd-factory"
    commit, dirty = RC.commit_of(plugin_source)
    assert len(commit) == 40 and dirty is False
    # the change lands under next/plugins/vsdd-factory: the tree commit_of
    # measures is next/, and its pathspec covers the plugin there
    (root / "next" / "plugins" / "vsdd-factory" / "marker.txt").write_text(
        "changed", encoding="utf-8")
    _commit, dirty = RC.commit_of(plugin_source)
    assert dirty is True


def test_checks_of_passes_the_record_state_to_the_red_check(tmp_path):
    """ORCH-301's rider, through ``rc::keys``: ``checks_of`` hands the
    record's ``state`` to ``fix_red_reads_junit`` -- a stopped run that
    holds no red reads not counted with the not-reached text, a stopped run
    that holds a red stays counted and failed. Dropping the passthrough
    counts a check the run never reached."""
    from tests.unit.test_proof_drivers_junit import (
        _flush, _init, _red, _story, _world,
    )

    # stopped, evidence kept, no red anywhere: not counted, ok false
    (tmp_path / "no-red").mkdir(exist_ok=True)
    run_dir = _init(tmp_path / "no-red")
    checks = RC.checks_of(run_dir, [], fix_red=True, state="stopped")
    check = [one for one in checks if one["name"] == "fix_red_reads_junit"][0]
    assert check["counted"] is False, check
    assert check["ok"] is False, check
    assert check["text"].startswith("not reached: "), check
    # stopped, a red stands and no harness chore is delivered: counted, failed
    (tmp_path / "with-red").mkdir(exist_ok=True)
    run_dir = _init(tmp_path / "with-red")
    project = _world(run_dir)
    _flush(project, "the product")
    fix = _story(project, "S-9.03", kind="fix")
    red_at = _flush(project, f"add {fix}")
    _red(project, fix, red_at)
    checks = RC.checks_of(run_dir, [], fix_red=True, state="stopped")
    check = [one for one in checks if one["name"] == "fix_red_reads_junit"][0]
    assert check["counted"] is True, check
    assert check["ok"] is False, check
    assert "not measurable:" in check["text"], check
