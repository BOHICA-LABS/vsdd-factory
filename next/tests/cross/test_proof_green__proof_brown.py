"""The cross test with proof-green (wave-7/ORDER.md 6.1, promise 3; plan
proof-brown.md 4.2): RP 3.2's three shared checks stand in both files --
``GC.CHECKS`` a tuple of ``Check(name, fn)`` and ``BC.checks_for(run)`` the
same -- and on one run directory both files' three give equal
``(name, group, ok, counted)``. One made run directory a case: ``done``;
``stopped`` at ``until``; ``stopped`` at ``needs_person``; ``origin.state``
``failed``; a counted check of the record not ok; ``checks`` absent.

Since ORCH-556 the brownfield judge imports the greenfield judge's file
``tests/e2e/proofs/green_checks.py``, the one home of the hooks sparing, so a
tree without that file fails at collection; the skip mark, naming
``proof-green`` and RP 3.2, is the landed guard kept by rule.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.e2e import probe as PR
from tests.e2e.proofs import brown_checks as BC
from tests.unit.test_proof_green_checks import LOAD_DEADLINE

GREEN = Path(BC.PROOFS / "green_checks.py")

pytestmark = pytest.mark.skipif(not GREEN.is_file(),
                                reason="proof-green: tests/e2e/proofs/green_checks.py "
                                       "is no file (RP 3.2)")

SHARED = ("driver_ok", "hooks_healthy", "caps")


def _case(tmp_path: Path, name: str, *, pop_checks: bool = False, **record_kw):
    from tests.e2e.proofs import record as RC
    from tests.unit.test_proof_brown_checks import World

    w = World(tmp_path, dirname=f"run-{name}")
    w.session_turn()
    run_dir = w.finish(proof="brown-ingest", **record_kw)
    if pop_checks:
        record = RC.read(run_dir)
        record.pop("checks")
        RC.write_atomically(run_dir, record)
    return PR.collect(run_dir)


def test_the_three_checks_agree(tmp_path):
    """The six cases: one made run directory each, equal verdicts."""
    from tests.e2e.proofs import green_checks as GC

    counted_bad = [{"name": "fix_red_reads_junit", "group": "brown", "ok": False,
                    "text": "junit", "counted": True}]
    cases = [
        ("done", dict(state="done")),
        ("until", dict(state="stopped", stop_reason="until")),
        ("person", dict(state="stopped", stop_reason="needs_person")),
        ("origin", dict(origin="failed")),
        ("check", dict(checks=counted_bad)),
        ("nochecks", dict(state="done", pop_checks=True)),
    ]
    green = dict((one.name, one.fn) for one in GC.CHECKS)
    ours = dict((c.name, c.fn) for c in BC.checks_for(1))
    for name, kw in cases:
        evidence = _case(tmp_path, name, **kw)
        for shared in SHARED:
            theirs = green[shared](evidence)
            result = ours[shared](evidence)
            assert (theirs.name, theirs.group, theirs.ok, theirs.counted) \
                == (result.name, result.group, result.ok, result.counted), \
                f"{shared} disagrees on the case {name}: " \
                f"{theirs._asdict()} against {result._asdict()}"


#: The `rule.timeout` lines the greenfield judge's own test holds, word for
#: word: its constant ``LOAD_DEADLINE`` and the variants of its
#: ``test_hooks_deadline`` (ORCH-556). No line here is of this file's making.
_SECOND_LOAD = {**LOAD_DEADLINE, "rule": "session-guard", "event": "PreToolUse",
                "ms": 2101}
_THIRD_LOAD = {**LOAD_DEADLINE, "rule": "lifecycle-log", "event": "PostToolUse",
               "ms": 2400}
_NO_CAUSE = {key: value for key, value in LOAD_DEADLINE.items() if key != "cause"}
_RULE_ERROR = {"type": "rule.error", "rule": "session-guard", "event": "SessionStart",
               "error": "boom", "session_id": "s-hook-1"}

DEADLINE_CASES = [
    ("one-load-deadline", [LOAD_DEADLINE],
     True, ("lifecycle-log on SubagentStart (1793 ms)",)),
    ("two-load-deadlines", [LOAD_DEADLINE, _SECOND_LOAD],
     True, ("lifecycle-log on SubagentStart (1793 ms)",
            "session-guard on PreToolUse (2101 ms)")),
    ("three-load-deadlines", [LOAD_DEADLINE, _SECOND_LOAD, _THIRD_LOAD],
     False, ("3 event line(s) of rule.timeout",)),
    ("rule-caused-deadline", [{**LOAD_DEADLINE, "cause": "rule", "ms": 3000}],
     False, ("1 event line(s) of rule.timeout",)),
    ("deadline-with-no-cause", [_NO_CAUSE],
     False, ("1 event line(s) of rule.timeout",)),
    ("load-deadline-beside-rule-error", [LOAD_DEADLINE, _RULE_ERROR],
     False, ("2 event line(s) of rule.error,rule.timeout",)),
]


@pytest.mark.parametrize("name,lines,spared,sentences", DEADLINE_CASES,
                         ids=[name for name, _, _, _ in DEADLINE_CASES])
def test_the_checks_agree_with_a_deadline(tmp_path, name, lines, spared, sentences):
    """ORCH-556: the two judges answer alike on a run directory whose event
    log carries hook deadline lines, every line the greenfield judge's test's
    own constant or one of its variants. Where every bad line is a
    `rule.timeout` of cause `load` and their count is within the ruling's
    two, both judges spare it and name each one (rule, hook event,
    milliseconds); every other shape fails both, on the probe's sentence."""
    from tests.e2e.proofs import green_checks as GC
    from tests.unit.test_proof_brown_checks import World

    w = World(tmp_path, dirname=f"run-{name}")
    w.session_turn()
    log = Path(w.root) / ".factory" / "local" / "events" / "run.jsonl"
    with log.open("a", encoding="utf-8") as fh:
        for line in lines:
            fh.write(json.dumps(line) + "\n")
    evidence = PR.collect(w.finish(proof="brown-ingest"))
    green = dict((one.name, one.fn) for one in GC.CHECKS)
    ours = dict((c.name, c.fn) for c in BC.checks_for(1))
    for shared in SHARED:
        theirs = green[shared](evidence)
        result = ours[shared](evidence)
        assert (theirs.name, theirs.group, theirs.ok, theirs.counted) \
            == (result.name, result.group, result.ok, result.counted), \
            f"{shared} disagrees on the case {name}: " \
            f"{theirs._asdict()} against {result._asdict()}"
    theirs = green["hooks_healthy"](evidence)
    result = ours["hooks_healthy"](evidence)
    assert theirs.ok is spared and result.ok is spared, \
        f"hooks_healthy disagrees on the case {name}: " \
        f"{theirs._asdict()} against {result._asdict()}"
    for sentence in sentences:
        assert sentence in theirs.text, (name, theirs.text)
        assert sentence in result.text, (name, result.text)


def test_the_tuple_shape():
    """GC.CHECKS is a tuple of Check(name, fn) holding the three names."""
    from tests.e2e.proofs import green_checks as GC

    assert isinstance(GC.CHECKS, tuple)
    names = [one.name for one in GC.CHECKS]
    for shared in SHARED:
        assert shared in names


def test_not_shown_matches_green(tmp_path):
    """The two judges' ``not_shown`` agree, list for list (RP 3.2;
    widen-proof-brown-r2-C2-2): one project with nothing to start, one
    whose configuration holds a ``[commands] run``, and one whose
    configuration does not read at all (a file that is no UTF-8 text) --
    the brown judge's key beside ``green_checks._not_shown`` on each,
    the 'does not read' sentence among the held equal. Guards itself with
    ``hasattr``: it skips, naming proof-green's second round, where that
    function does not stand."""
    from tests.e2e.proofs import green_checks as GC
    from tests.unit.test_proof_brown_checks import World

    if not hasattr(GC, "_not_shown"):
        pytest.skip("proof-green's second round: green_checks._not_shown is "
                    "not on the tree yet (RP 3.2)")
    cases = (("nothing-to-start", False), ("run-set", True), ("unreadable", None))
    for name, with_run in cases:
        w = World(tmp_path, dirname=f"run-{name}")
        if with_run:
            from tests.unit import baseline_project

            baseline_project.set_keys(w.root, "commands", run="true")
        w.session_turn()
        run_dir = w.finish()
        if with_run is None:
            (Path(w.root) / ".factory" / "factory.toml").write_bytes(
                b"schema = 1\n# \xff\xfe\n")
        report = BC.judge(run_dir)
        assert report["run"] == 1 and report["proof"] == "brown-ingest", report
        if with_run is None:
            assert len(report["not_shown"]) == 1, report["not_shown"]
            assert report["not_shown"][0].startswith(
                "the project's configuration does not read:"), report["not_shown"]
        theirs = GC._not_shown(w.root)
        assert theirs == report["not_shown"], (name, theirs, report["not_shown"])
