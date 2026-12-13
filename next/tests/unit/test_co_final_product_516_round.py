"""The round co-final-product-516 (fix-measured-verdicts-C2-1): a later call
of the release gate with ``--only`` at the same head and run keeps the
findings of the failed checks it did not measure — the round entry is merged
check by check, never replaced whole — and the cells of the round that must
not move hold.

The red cells are the sweep's own (the fifty-third free sweep, part E, played
2026-12-13 on the stack's top), through the real command: the dispatcher, as
tests/unit/gate_project.py::run_gate types it, in the world the landed gate
tests lay (release_project.make with commands test ``false``, the module core
of tally/** at criticality high)."""

from __future__ import annotations

import pytest

from tests.unit import release_project as rp
from tests.unit import wave_project
from tests.unit.gate_project import run_gate
from vsdd.delivery import newfix
from vsdd.gates import gate_release as gr
from vsdd.state import runs, verdicts
from vsdd.state.cycles import closure_read

SUITE_KEY = "integration:.factory/factory.toml:c-1/suite"
FORMAL_KEY = ("formal:.factory/specs/architecture/properties/VP-001.md"
              ":c-1/harness.harness:VP-001")

KEYS = {"test": "false", "build": "true", "lint": "true",
        "proofs": "true", "fuzz": "true {seconds}"}
MODULES = [{"name": "core", "paths": ["tally/**"], "criticality": "high"}]

# A test command the world can retake between calls: the shape argument says
# whether the suite's JUnit report passes.
FAKE_TEST = (
    "import sys\n"
    "from pathlib import Path\n"
    "report = Path('build/junit.xml')\n"
    "report.parent.mkdir(parents=True, exist_ok=True)\n"
    "if sys.argv[1] == 'pass':\n"
    "    report.write_text(\"<testsuite tests='1'>\"\n"
    "                      \"<testcase classname='s' name='ok'/></testsuite>\")\n"
    "else:\n"
    "    report.write_text(\"<testsuite tests='1'>\"\n"
    "                      \"<testcase classname='s' name='ok'><failure>boom\"\n"
    "                      \"</failure></testcase></testsuite>\")\n"
    "    sys.exit(1)\n"
)


def _world(where, *, stamp=False, keys=None):
    ns = rp.make(where, stories=None, commands=dict(keys or KEYS),
                 modules=MODULES,
                 changes={"S-9.01": {"tally/blade.py": "x = 1\n"}})
    if stamp:
        rp.stamp_property(ns.root, {"method": "proof", "module": "core"})
    return ns


def _gate(ns, only):
    code, result, err = run_gate(ns.root, "gate", "release", "--run", ns.run,
                                 "--only", only)
    assert "_check_of" not in result, "a private key reached the command's answer"
    return code, result


def _whole(ns):
    """The whole call, no ``--only``: the answer, with the private key's
    absence asserted."""
    code, result, err = run_gate(ns.root, "gate", "release", "--run", ns.run)
    assert "_check_of" not in result, "a private key reached the command's answer"
    return code, result


def _entry(ns, sha=None):
    """The round entry of the run, at the sha when named (the entry's state
    and ``failed`` list: review_rounds does not carry them)."""
    stages = (closure_read(ns.root, ns.cycle, "verify", "") or {}).get("stages") or {}
    found = [e for e in stages.values() if isinstance(e, dict)
             and e.get("run") == ns.run and (sha is None or e.get("sha") == sha)]
    return found[-1] if found else None


def _findings(ns, sha=None):
    entry = _entry(ns, sha)
    return [f.get("key") for f in (entry or {}).get("findings") or []]


def _look(ns):
    """The sweep's look: the rounds, the verdict and what new-fix is served."""
    rebuilt = verdicts.rebuilt(ns.root, "", workflow="verify")
    v = rebuilt.get("verdict") or {}
    served, lines = newfix._sources(ns.root, {"subject": ""}, "verify")
    return {
        "rounds": [{"passed": o.get("passed"), "round": o.get("round"),
                    "findings": [f.get("key") for f in o.get("findings") or []]}
                   for o in gr.review_rounds(ns.root, "")],
        "verdict": {k: v.get(k) for k in ("outcome", "reason")},
        "blocking": [f.get("key") for f in v.get("blocking") or []],
        "newfix": [f.get("key") for f in served] if isinstance(served, list) else served,
        "problems": rebuilt.get("problems"),
        "lines": lines,
    }


def _fat(key):
    """A finding of the shape the writer cuts and stores."""
    return {"key": key, "title": "t" * 90, "severity": "high",
            "category": "c", "scope": "s", "owner": "o",
            "location": {"path": "p"}}


def _prop_key(n):
    """The key of the finding a verification property without a harness
    raises."""
    return (f"formal:.factory/specs/architecture/properties/VP-{n:03d}.md"
            f":c-1/harness.harness:VP-{n:03d}")


def _unstamp(ns):
    for path in (ns.root / ".factory" / "specs" / "architecture"
                 / "properties").glob("VP-*.md"):
        path.unlink()


def _record(ns, *, failed, findings, measured=None, check_of=None):
    gr.record_round(ns.root, ns.cycle, ns.run, ns.head,
                    state="failed", failed=failed,
                    needs={"security": False, "ui": False}, batches=0,
                    holdout={"seed": "", "contracts": {}}, findings=findings,
                    proven=[], check_of=check_of, measured=measured)


@pytest.mark.parametrize("check", ["formal", "perf", "ui"])
def test_a_later_only_call_keeps_the_failed_check_s_findings(
        tmp_path, tmp_path_factory, check):
    """The three cells of the sweep: ``--only baseline`` fails, then a passing
    ``--only formal``, ``--only perf`` and ``--only ui`` at the same head and
    run — the round keeps the suite's finding, the verdict is not converged
    and blocks on the key, and the fix loop is served the key."""
    ns = _world(tmp_path_factory.mktemp(f"rounds-then-{check}"))
    code, result = _gate(ns, "baseline")
    assert code == 1 and result["passed"] is False
    first = _look(ns)
    assert first["rounds"] == [{"passed": False, "round": 1,
                                "findings": [SUITE_KEY]}]
    assert first["verdict"] == {"outcome": "failed", "reason": "no_result"}
    assert first["blocking"] == [SUITE_KEY]
    assert first["newfix"] == [SUITE_KEY]
    entry = _entry(ns)
    assert entry["state"] == "failed" and entry["failed"] == ["baseline"]

    code, result = _gate(ns, check)
    assert code == 0 and result["passed"] is True

    after = _look(ns)
    assert after["rounds"] == [{"passed": False, "round": 1,
                                "findings": [SUITE_KEY]}]
    assert after["verdict"]["outcome"] == "failed"
    assert after["blocking"] == [SUITE_KEY]
    assert after["newfix"] == [SUITE_KEY]
    entry = _entry(ns)
    assert entry["state"] == "failed" and entry["failed"] == ["baseline"]

    code, result = _gate(ns, check)  # the served repeat of the second call
    assert code == 0 and result["passed"] is True
    served = _look(ns)
    assert served["rounds"][0]["findings"] == [SUITE_KEY]
    assert served["verdict"]["outcome"] == "failed"
    assert served["newfix"] == [SUITE_KEY]


def test_a_failing_second_call_keeps_both_checks_findings(tmp_path, tmp_path_factory):
    """The sweep's sibling: the second ``--only`` call fails too (a property
    with no harness) — the entry holds the suite's finding AND the formal
    finding, state failed with failed ``['baseline', 'formal']``."""
    ns = _world(tmp_path_factory.mktemp("rounds-then-formal-failing"), stamp=True)
    code, _ = _gate(ns, "baseline")
    assert code == 1
    code, result = _gate(ns, "formal")
    assert code == 1 and result["passed"] is False

    entry = _entry(ns)
    assert entry["state"] == "failed"
    assert entry["failed"] == ["baseline", "formal"]
    # merged, this call's findings first (the rider's V2): formal's own, then
    # the kept finding of the failed check this call did not measure
    assert _findings(ns) == [FORMAL_KEY, SUITE_KEY]


def test_a_merged_round_stands_under_the_cut_of_eight(tmp_path, tmp_path_factory):
    """Nine findings merged into one failed round: this call's own stand
    first, cut to the places the held kept findings leave, and the kept
    finding of the failed check this call did not measure keeps its held
    place within the eight — the stored cut stands through the merge
    (co-final-product-516-r2)."""
    ns = _world(tmp_path_factory.mktemp("rounds-merge-cut"))
    code, _ = _gate(ns, "baseline")
    assert code == 1
    fat = [{"key": f"m{n}", "title": "t" * 90, "severity": "high",
            "category": "c", "scope": "s", "owner": "o",
            "location": {"path": "p"}} for n in range(9)]
    gr.record_round(ns.root, ns.cycle, ns.run, ns.head,
                    state="failed", failed=["baseline"],
                    needs={"security": False, "ui": False}, batches=0,
                    holdout={"seed": "", "contracts": {}}, findings=fat,
                    proven=[])
    kept = _entry(ns)["findings"]
    # the merge at the writer: seven of this call's nine, each cut, and the
    # suite's kept finding in the held place — eight at most
    assert [f["key"] for f in kept] == [f"m{n}" for n in range(7)] + [SUITE_KEY]
    for one in kept:
        assert len(one["title"]) <= 80  # each cut
        if one["key"] != SUITE_KEY:
            assert one["title"] == "t" * 80

    code, result = _gate(ns, "formal")
    assert code == 0 and result["passed"] is True
    kept = _entry(ns)["findings"]
    # the kept findings stand in their stored order: m0 to m6 as the first
    # stage stored them, then the finding that carries no check — eight at
    # most
    assert [f["key"] for f in kept] == [f"m{n}" for n in range(7)] + [SUITE_KEY]
    for one in kept:
        assert len(one["title"]) <= 80  # each cut
        if one["key"] != SUITE_KEY:
            assert one["title"] == "t" * 80


def test_the_kept_findings_stand_in_their_stored_order(tmp_path, tmp_path_factory):
    """The cell of the order (co-final-product-516-r2-C1-2): two failed
    checks stored with three and with two findings, then a call that
    measures a third check alone with one — behind this call's finding the
    kept findings stand as the round stored them, so a stored round is not
    reordered where nothing is cut. Computed with the product's own writer:
    ``record_round`` called as this file's ``_record`` calls it, with
    findings of ``_fat``."""
    ns = _world(tmp_path_factory.mktemp("kept-order"))
    _record(ns, failed=["formal"], findings=[_fat(k) for k in ("f1", "f2", "f3")],
            measured=["formal"], check_of={k: "formal" for k in ("f1", "f2", "f3")})
    _record(ns, failed=["formal", "perf"], findings=[_fat(k) for k in ("p1", "p2")],
            measured=["perf"], check_of={k: "perf" for k in ("p1", "p2")})
    _record(ns, failed=["formal", "perf", "ui"], findings=[_fat("u1")],
            measured=["ui"], check_of={"u1": "ui"})
    # the call's finding first, then the kept findings in the order the
    # round stored them — p1, p2, f1, f2, f3: six of eight, nothing cut
    assert _findings(ns) == ["u1", "p1", "p2", "f1", "f2", "f3"]


def test_the_whole_call_after_a_failed_only_round(tmp_path, tmp_path_factory):
    """A cell that must not move: the whole call after a failed ``--only
    baseline`` measures the failure again — the round as the base stores it."""
    ns = _world(tmp_path_factory.mktemp("rounds-whole-call"))
    code, _ = _gate(ns, "baseline")
    assert code == 1
    code, result = _whole(ns)
    assert code == 1
    entry = _entry(ns)
    assert entry["state"] == "failed" and entry["failed"] == ["baseline"]
    assert _findings(ns) == [SUITE_KEY]


def test_a_second_run_at_the_same_head_writes_its_own_entry(tmp_path, tmp_path_factory):
    """A cell that must not move: a second run at the same head takes its own
    entry, the first run's entry untouched."""
    ns = _world(tmp_path_factory.mktemp("rounds-second-run"))
    code, _ = _gate(ns, "baseline")
    assert code == 1
    first_run, first_entry = ns.run, _entry(ns)
    second = runs.run_open(ns.root, workflow="verify", cycle=ns.cycle,
                           session="sess-516")
    ns.run = second["id"]
    code, result = _gate(ns, "formal")
    assert code == 0 and result["passed"] is True
    stages = (closure_read(ns.root, ns.cycle, "verify", "") or {}).get("stages") or {}
    mine = [e for e in stages.values() if isinstance(e, dict)
            and e.get("run") == second["id"]]
    assert len(mine) == 1 and mine[0]["sha"] == ns.head
    assert mine[0]["failed"] == ["baseline"] and mine[0]["findings"] == []
    first_after = [e for e in stages.values() if isinstance(e, dict)
                   and e.get("run") == first_run]
    assert first_after == [first_entry]
    # the backstop (co-final-product-516-r2, way (b)): the second run's round
    # stands failed with no stored finding — the verdict is never converged
    # over it; the gate is run whole again, which measures the failed check
    look = _look(ns)
    assert look["verdict"] == {"outcome": "failed", "reason": "no_result"}
    assert look["blocking"] == [] and look["newfix"] == []


def test_a_moved_head_writes_a_new_entry(tmp_path, tmp_path_factory):
    """A cell that must not move: a moved head takes a new entry, the old
    head's entry never rewritten."""
    ns = _world(tmp_path_factory.mktemp("rounds-moved-head"))
    code, _ = _gate(ns, "baseline")
    assert code == 1
    old_head, old_findings = ns.head, _findings(ns)
    assert old_findings == [SUITE_KEY]
    ns.head = wave_project.deliver(ns, "S-9.01", {"tally/foil.py": "y = 2\n"})
    assert ns.head != old_head
    code, result = _whole(ns)
    assert code == 1  # the suite fails at the new head: its own entry
    assert _findings(ns, old_head) == [SUITE_KEY]  # the old entry untouched
    assert _findings(ns, ns.head) == [SUITE_KEY]   # the new entry's own


def test_a_served_call_moves_nothing(tmp_path, tmp_path_factory):
    """A cell that must not move: a served call answers as the base does and
    moves no round's state."""
    ns = _world(tmp_path_factory.mktemp("rounds-served"))
    code, _ = _gate(ns, "baseline")
    assert code == 1
    code, result = _gate(ns, "formal")
    assert code == 0 and result["passed"] is True
    entry = _entry(ns)
    code, result = _gate(ns, "formal")  # served: the stands hold
    assert code == 0 and result["passed"] is True and result["ok"] is True
    after = _entry(ns)
    assert after["state"] == entry["state"] == "failed"
    assert after["failed"] == entry["failed"] == ["baseline"]


def test_a_rerun_that_passes_leaves_the_others_findings(tmp_path, tmp_path_factory):
    """A cell that must not move: a failed check measured again and passing
    — its findings leave, the findings of the check that still fails stay."""
    fake = tmp_path / "fake_suite.py"
    fake.write_text(FAKE_TEST)
    passing = {"test": f"{sys_python()} -B {fake} pass",
               "test_report": "junit:build/junit.xml",
               "build": "true", "lint": "true", "proofs": "true",
               "fuzz": "true {seconds}"}
    failing = dict(passing, test=f"{sys_python()} -B {fake} fail")
    ns = _world(tmp_path_factory.mktemp("rounds-reremedied"), stamp=True,
                keys=failing)
    code, _ = _gate(ns, "baseline")
    assert code == 1
    code, _ = _gate(ns, "formal")
    assert code == 1
    wave_project.set_keys(ns.root, "commands", **{
        key: value for key, value in passing.items()})
    code, result = _whole(ns)
    assert code == 1 and result["passed"] is False
    entry = _entry(ns)
    assert entry["state"] == "failed" and entry["failed"] == ["formal"]
    assert _findings(ns) == [FORMAL_KEY]


def test_a_passed_round_stores_no_findings(tmp_path, tmp_path_factory):
    """A cell that must not move: a passed round stores what the base
    stores."""
    fake = tmp_path / "fake_suite.py"
    fake.write_text(FAKE_TEST)
    passing = {"test": f"{sys_python()} -B {fake} pass",
               "test_report": "junit:build/junit.xml",
               "build": "true", "lint": "true", "proofs": "true",
               "fuzz": "true {seconds}"}
    ns = _world(tmp_path_factory.mktemp("rounds-passed"), keys=passing)
    code, result = _whole(ns)
    assert code == 0 and result["passed"] is True
    entry = _entry(ns)
    assert entry["state"] == "done" and entry["findings"] == []


def test_nine_findings_are_cut_to_eight(tmp_path, tmp_path_factory):
    """A cell that must not move: nine findings, eight kept, each cut —
    the writer's own cut stands beside the merge."""
    ns = _world(tmp_path_factory.mktemp("rounds-nine"))
    fat = [{"key": f"k{n}", "title": "t" * 90, "severity": "high",
            "category": "c", "scope": "s", "owner": "o",
            "location": {"path": "p"}} for n in range(9)]
    gr.record_round(ns.root, ns.cycle, ns.run, ns.head,
                    state="failed", failed=["baseline"],
                    needs={"security": False, "ui": False}, batches=0,
                    holdout={"seed": "", "contracts": {}}, findings=fat,
                    proven=[])
    kept = _entry(ns)["findings"]
    assert len(kept) == 8
    assert [f["key"] for f in kept] == [f"k{n}" for n in range(8)]
    for one in kept:
        assert one["title"] == "t" * 80


def test_the_stop_s_cell_keeps_the_failed_check_s_finding(
        tmp_path, tmp_path_factory):
    """The stop's own cell through the real command
    (co-final-product-516-r2): nine properties without a harness; ``--only
    baseline`` fails alone; ``--only formal`` fails alone; the properties are
    removed; ``--only formal`` passes alone — the suite's key stays in the
    round, the verdict is not converged and blocks on the key, and the
    new-fix flow is served the key."""
    ns = _world(tmp_path_factory.mktemp("rounds-stop-cell"))
    for _ in range(9):
        rp.stamp_property(ns.root, {"method": "proof", "module": "core"})
    code, result = _gate(ns, "baseline")
    assert code == 1 and result["passed"] is False
    code, result = _gate(ns, "formal")
    assert code == 1 and result["passed"] is False
    entry = _entry(ns)
    assert entry["state"] == "failed"
    assert entry["failed"] == ["baseline", "formal"]
    # eight findings: seven of this call's nine, then the suite's kept
    # finding in the held place
    assert _findings(ns) == [_prop_key(n) for n in range(1, 8)] + [SUITE_KEY]

    _unstamp(ns)
    code, result = _gate(ns, "formal")
    assert code == 0 and result["passed"] is True
    entry = _entry(ns)
    assert entry["state"] == "failed" and entry["failed"] == ["baseline"]
    look = _look(ns)
    assert look["rounds"] == [{"passed": False, "round": 1,
                               "findings": [SUITE_KEY]}]
    assert look["verdict"] == {"outcome": "failed", "reason": "no_result"}
    assert look["blocking"] == [SUITE_KEY]
    assert look["newfix"] == [SUITE_KEY]


def test_a_whole_call_s_cut_away_check_reads_failed_not_converged(
        tmp_path, tmp_path_factory):
    """The cut within one whole call (co-final-product-516-r2, way (b)): one
    whole call measures two failed checks and its own eight findings hold the
    first alone; a later passing call of the first alone leaves the second
    with no stored finding — the verdict reads failed, no_result, with
    nothing blocking, never converged and clean."""
    fake = tmp_path / "fake_suite.py"
    fake.write_text(FAKE_TEST)
    passing = {"test": f"{sys_python()} -B {fake} pass",
               "test_report": "junit:build/junit.xml",
               "build": "true", "lint": "true", "proofs": "true",
               "fuzz": "true {seconds}"}
    ns = _world(tmp_path_factory.mktemp("rounds-one-call-cut"), keys=passing)
    wave_project.set_keys(ns.root, "commands", bench="run-bench")
    for _ in range(9):
        rp.stamp_property(ns.root, {"method": "proof", "module": "core"})
    code, result = _whole(ns)
    assert code == 1 and result["passed"] is False
    entry = _entry(ns)
    assert entry["state"] == "failed"
    assert sorted(entry["failed"]) == ["formal", "perf"]
    # the whole call's stored round: eight of formal and none of perf — the
    # call's own findings are cut among themselves as the cut always cut
    assert _findings(ns) == [_prop_key(n) for n in range(1, 9)]

    _unstamp(ns)
    code, result = _gate(ns, "formal")
    assert code == 0 and result["passed"] is True
    entry = _entry(ns)
    assert entry["state"] == "failed" and entry["failed"] == ["perf"]
    assert _findings(ns) == []
    # the backstop: a failed round that stores no finding is never read as
    # converged — the gate is run whole again
    look = _look(ns)
    assert look["verdict"] == {"outcome": "failed", "reason": "no_result"}
    assert look["blocking"] == [] and look["newfix"] == []


def test_a_failed_check_measured_again_and_passing_leaves_no_stale_key(
        tmp_path, tmp_path_factory):
    """The rider's cell at the merge (co-final-product-516-r2): a failed
    check measured again and passing — the round's merge keeps a stored
    finding by the check it carries, so the entry reads failed formal and
    holds the formal finding alone, the verdict blocks on that key alone and
    new-fix is served it alone."""
    fake = tmp_path / "fake_suite.py"
    fake.write_text(FAKE_TEST)
    passing = {"test": f"{sys_python()} -B {fake} pass",
               "test_report": "junit:build/junit.xml",
               "build": "true", "lint": "true", "proofs": "true",
               "fuzz": "true {seconds}"}
    failing = dict(passing, test=f"{sys_python()} -B {fake} fail")
    ns = _world(tmp_path_factory.mktemp("rounds-guard-retaken"), keys=failing,
                stamp=True)
    code, _ = _gate(ns, "baseline")
    assert code == 1
    code, _ = _gate(ns, "formal")
    assert code == 1
    wave_project.set_keys(ns.root, "commands", **passing)
    code, result = _gate(ns, "baseline")
    assert code == 0 and result["passed"] is True
    entry = _entry(ns)
    assert entry["state"] == "failed" and entry["failed"] == ["formal"]
    assert _findings(ns) == [FORMAL_KEY]
    look = _look(ns)
    assert look["blocking"] == [FORMAL_KEY]
    assert look["newfix"] == [FORMAL_KEY]


def test_two_records_at_one_head_keep_only_the_measured_check_s_new_key(
        tmp_path, tmp_path_factory):
    """Computed at the writer (co-final-product-516-r2): the same failed
    check recorded twice at one run and head, both keys carrying the check —
    the key it raised again stands, the stale key leaves, though the check
    still stands failed."""
    ns = _world(tmp_path_factory.mktemp("rounds-guard-two-records"))
    _record(ns, failed=["baseline"], findings=[_fat("old-1")],
            measured=["baseline"], check_of={"old-1": "baseline"})
    _record(ns, failed=["baseline"], findings=[_fat("new-1")],
            measured=["baseline"], check_of={"new-1": "baseline"})
    assert _findings(ns) == ["new-1"]


def test_a_legacy_entry_s_findings_leave_when_every_failed_check_is_measured(
        tmp_path, tmp_path_factory):
    """Computed at the writer (co-final-product-516-r2): an entry stored
    before the round carries no check; a call that measures every failed
    check leaves no stored finding standing."""
    ns = _world(tmp_path_factory.mktemp("rounds-guard-legacy"))
    _record(ns, failed=["baseline"], findings=[_fat("legacy-1"), _fat("legacy-2")])
    _record(ns, failed=["baseline"], findings=[_fat("fresh-1")],
            measured=["baseline"], check_of={"fresh-1": "baseline"})
    assert _findings(ns) == ["fresh-1"]


def test_four_failed_checks_keep_a_place_beside_nine_of_this_call(
        tmp_path, tmp_path_factory):
    """Computed at the writer (co-final-product-516-r2): four checks failed
    with kept findings, then nine findings of the fifth measured alone — one
    place of the eight is held for each failed, unmeasured check, this call's
    findings stand first and are cut to the places that are left."""
    ns = _world(tmp_path_factory.mktemp("rounds-guard-four-kept"))
    prior = [_fat(key) for key in ("b1", "b2", "p1", "u1", "g1")]
    _record(ns, failed=["baseline", "formal", "perf", "ui", "flags"],
            findings=prior,
            check_of={"b1": "baseline", "b2": "baseline", "p1": "perf",
                      "u1": "ui", "g1": "flags"})
    _record(ns, failed=["baseline", "formal", "perf", "ui", "flags"],
            findings=[_fat(f"f{n}") for n in range(9)],
            measured=["formal"],
            check_of={f"f{n}": "formal" for n in range(9)})
    assert _findings(ns) == ["f0", "f1", "f2", "f3", "b1", "p1", "u1", "g1"]

    _record(ns, failed=["baseline", "perf", "ui", "flags"], findings=[],
            measured=["formal"])
    assert _findings(ns) == ["b1", "p1", "u1", "g1"]

    _record(ns, failed=["perf", "ui", "flags"], findings=[],
            measured=["baseline"])
    assert _findings(ns) == ["p1", "u1", "g1"]


def test_an_entry_stored_before_the_round_keeps_its_finding(
        tmp_path, tmp_path_factory):
    """Computed at the writer (co-final-product-516-r2): an entry stored
    before the round carries no check — one place of the eight is held for
    the kept findings that carry no check, taken together: nine findings of
    one call cannot cut the earlier finding away, and when the call's check
    passes the earlier finding stands alone."""
    ns = _world(tmp_path_factory.mktemp("rounds-guard-legacy-entry"))
    for _ in range(9):
        rp.stamp_property(ns.root, {"method": "proof", "module": "core"})
    code, _ = _gate(ns, "baseline")
    assert code == 1
    # the suite's finding handed back to the writer with no check: the entry
    # a tree stored before the round
    handed = [{key: value for key, value in one.items() if key != "check"}
              for one in _entry(ns)["findings"]]
    second = runs.run_open(ns.root, workflow="verify", cycle=ns.cycle,
                           session="sess-516-legacy")
    ns.run = second["id"]
    _record(ns, failed=["baseline"], findings=handed)
    assert _findings(ns) == [SUITE_KEY]

    code, result = _gate(ns, "formal")
    assert code == 1 and result["passed"] is False
    assert _findings(ns) == [_prop_key(n) for n in range(1, 8)] + [SUITE_KEY]

    _unstamp(ns)
    code, result = _gate(ns, "formal")
    assert code == 0 and result["passed"] is True
    assert _findings(ns) == [SUITE_KEY]
    look = _look(ns)
    assert look["verdict"] == {"outcome": "failed", "reason": "no_result"}
    assert look["blocking"] == [SUITE_KEY]
    assert look["newfix"] == [SUITE_KEY]


def sys_python():
    import sys

    return sys.executable
