"""T15, T16 of ``gate plan --story`` (plan widen/wave-2/gate-plan.md 7):
judged on every route, admitted only on a fast route of a ``feature`` run
(D10), the same unit twice, ``missing`` for CL-R3, and the readiness order
(P-ORDER)."""


import pytest

from tests.unit import gate_plan_project as gp
from vsdd.gates import gate_plan
from vsdd.gates import planlib as PL
from vsdd.schema import validate
from vsdd.state.store import _registry, schema_of, root_of


def _story(root, story: str, run: str):
    return gate_plan.measure_story(root, story, run)


def test_t15_judged_not_admitted_on_plan_run(tmp_path):
    """1.4 row 5: the story-writer's fix round judges the story and admits
    nothing in a ``plan`` run (the break admits in a plan run)."""
    root = gp.project(tmp_path)
    from vsdd.state.cycles import cycle_read, cycle_write
    from vsdd.state.locks import run_begin

    # the cycle sits on a fast route, so only the run's workflow may hold
    # the admission back (D10; the break admits in a plan run)
    cycle = dict(cycle_read(root, "c-1"))
    cycle["route"] = "trivial"
    cycle_write(root, cycle)
    record = run_begin(root, scope="plan", workflow="plan", subject="",
                       session=gp.SESSION, cycle="c-1")
    assert record["ok"] is True, record
    begun_run = record["run"]
    run = str(begun_run["id"] if isinstance(begun_run, dict) else begun_run)
    result = _story(root, "S-1.01", run)
    assert result["ok"] is True
    assert result["passed"] is True
    assert "unit" not in result, result.get("unit")
    assert result["gate"] == "plan" and result["subject"] == "S-1.01"
    # nothing was admitted: no closure of the cycle carries the run
    from vsdd.state.cycles import closure_read

    closure = closure_read(root, "c-1", "story", "S-1.01") or {}
    assert not closure.get("admitted_by"), closure


def test_t15_fast_route_admits(tmp_path):
    """1.4 row 7: on a fast route of a feature run the story is admitted —
    the unit is one ``gate red`` accepts — and run again it is the same
    unit; a failing story is judged, then admitted once fixed."""
    root = gp.project(tmp_path)
    gp.write_story(root, "S-1.02", gp.story_md("S-1.02", cycle="c-feat-1",
                                               kind="fix", contracts=[gp.CONTRACT]))
    run = gp.feature_run(root, "bugfix")
    result = _story(root, "S-1.02", run)
    assert result["passed"] is True, result["failures"]
    assert "unit" in result
    unit = result["unit"]
    assert unit["id"] == "S-1.02"
    validate(unit, schema_of("story-unit"), _registry())
    # the unit is one ``gate red`` accepts: require_story verifies the
    # worktree and the recorded base
    from vsdd.state.admission import require_story

    spec = require_story(root_of(root), run, "S-1.02")
    assert spec["cycle"] == "c-feat-1"
    # run again: measures the gate again, admits nothing new, same unit
    again = _story(root, "S-1.02", run)
    assert again["unit"]["id"] == unit["id"]
    assert again["unit"]["worktree"] == unit["worktree"]
    # a raise after admit: the next call completes what the kill left (5.2)
    earlier = PL.stamp
    PL.stamp = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("killed"))
    try:
        with pytest.raises(RuntimeError):
            _story(root, "S-1.02", run)
    finally:
        PL.stamp = earlier
    completed = _story(root, "S-1.02", run)
    assert completed["passed"] and completed["unit"]["id"] == "S-1.02"
    # a failing story: judged, not admitted, named for the retry note. It is
    # written last: only the story's own checks judge it, so an unrelated
    # broken story fails no other story's measure (the story rows of T15).
    gp.write_story(root, "S-1.03", gp.story_md(
        "S-1.03", cycle="c-feat-1", kind="fix", points=99,
        contracts=[gp.CONTRACT]))
    blocked = _story(root, "S-1.03", run)
    assert blocked["passed"] is False
    assert "unit" not in blocked
    assert blocked["failures"], blocked


def test_t15_missing_needs(tmp_path):
    """CL-R3 part 3's ``missing``: the needs of the stored route that no
    admitted story answers; the answer changes once a chore is admitted."""
    root = gp.project(tmp_path)
    gp.write_story(root, "S-1.02", gp.story_md(
        "S-1.02", cycle="c-feat-1", kind="fix", contracts=[gp.CONTRACT]))
    run = gp.feature_run(root, "trivial")
    # the stored route carries no readiness: nothing missing
    result = _story(root, "S-1.02", run)
    assert result["passed"], result["failures"]
    _stored_route_with_need(root)
    result = _story(root, "S-1.02", run)
    assert result["metrics"]["missing"] == ["scaffold"], result["metrics"]
    # the admitted chore answers the need
    gp.write_story(root, "S-1.03", gp.story_md(
        "S-1.03", cycle="c-feat-1", kind="chore").replace(
        "kind: chore", "kind: chore\nimpl_method: repo-setup"))
    admitted = _story(root, "S-1.03", run)
    assert admitted["passed"], admitted["failures"]
    result = _story(root, "S-1.02", run)
    assert result["metrics"]["missing"] == [], result["metrics"]


def _stored_route_with_need(root):

    def need(record):
        delta = record.get("delta") or {}
        delta["readiness"] = [{"need": "scaffold", "kind": "chore",
                               "method": "repo-setup", "repo": "", "depends_on": []}]
        record["delta"] = delta

    closure_update = _updater()
    closure_update(root, "c-feat-1", "feature", "", need)
    return None


def _updater():
    from vsdd.state.cycles import closure_update

    return closure_update


def test_t16_readiness_order(tmp_path):
    """T16: P-ORDER — a change story is refused while the cycle's readiness
    chore is undelivered, and nothing is created; once delivered, it passes.
    A ci chore is no readiness chore: it is refused like any other change
    story while the repo-setup chore is undelivered (the exemption is the
    resolved method; the break tests the kind)."""
    root = gp.project(tmp_path)
    gp.write_story(root, "S-1.02", gp.story_md(
        "S-1.02", cycle="c-feat-1", kind="chore").replace(
        "kind: chore", "kind: chore\nimpl_method: repo-setup"))
    gp.write_story(root, "S-1.03", gp.story_md("S-1.03", cycle="c-feat-1",
                                               kind="fix", contracts=[gp.CONTRACT]))
    run = gp.feature_run(root, "trivial")
    refused = _story(root, "S-1.03", run)
    assert refused["passed"] is False
    assert any("P-ORDER" in one["key"] for one in refused["findings"]), refused["findings"]
    # an undelivered chore of another method does not stand in the way
    gp.write_story(root, "S-1.04", gp.story_md(
        "S-1.04", cycle="c-feat-1", kind="chore").replace(
        "kind: chore", "kind: chore\nimpl_method: ci"))
    tolerated = _story(root, "S-1.03", run)
    assert not [one for one in tolerated["findings"]
                if "P-ORDER" in one["key"] and "S-1.04" in one["title"]]
    # the ci chore itself is refused while the repo-setup chore is
    # undelivered: its method is not a readiness method (WR-gate-plan-14)
    ci_blocked = _story(root, "S-1.04", run)
    assert ci_blocked["passed"] is False, ci_blocked["failures"]
    assert any("P-ORDER" in one["key"] for one in ci_blocked["findings"])
    from vsdd.state.worktrees import story_path

    assert not story_path(root, "S-1.03").exists()
    gp.admit_story(root, run, "S-1.02", delivered=True)
    admitted = _story(root, "S-1.03", run)
    assert admitted["passed"] is True, admitted["failures"]
    # and once the readiness chore is delivered the ci chore is admitted too
    ci_admitted = _story(root, "S-1.04", run)
    assert ci_admitted["passed"] is True, ci_admitted["failures"]
    # P-ROUTE's kind test: a feature story on a bugfix route is refused
    # (WR-gate-plan-17; the break drops the kind test)
    from tests.unit.test_gate_plan_route import _end_live_runs

    _end_live_runs(root)
    bug_run = gp.feature_run(root, "bugfix", run_session="session-route-kind")
    gp.write_story(root, "S-1.05", gp.story_md(
        "S-1.05", cycle="c-feat-1", kind="feature", contracts=[gp.CONTRACT]))
    wrong_kind = _story(root, "S-1.05", bug_run)
    assert wrong_kind["passed"] is False, wrong_kind["failures"]
    assert any("P-ROUTE" in one["key"] for one in wrong_kind["findings"])


# --------------------------------------------------------------------------
# The story path carries no whole-plan noise (WR-gate-plan-2): the three
# rows below fail when evaluate's whole-plan findings and failures are
# joined onto the story path, and P-CITE's row refuses the unknown
# contract on the story path (WR-gate-plan-C1-1).


def _plan_run(root, cycle: str = "c-1") -> str:
    from vsdd.state.locks import run_begin

    record = run_begin(root, scope="plan", workflow="plan", subject="",
                       session=gp.SESSION, cycle=cycle)
    begun_run = record["run"]
    return str(begun_run["id"] if isinstance(begun_run, dict) else begun_run)


def _evaluate_findings(root, cycle: str) -> list[dict]:
    _passed, findings, _failures, _metrics = gate_plan.evaluate(root, cycle)
    return findings


def test_t15_plan_run_undelivered_chore_does_not_block(tmp_path):
    """Row 1: in a ``plan`` run, an undelivered readiness chore of the cycle
    stands in no other story's way — the story checks do not run off a fast
    route, and the story measure joins no whole-plan finding (the break
    joins evaluate's findings). The project's harness lack keeps the whole
    plan measurably dirty, so the joined finding would show."""
    from tests.unit._repo import set_keys

    root = gp.project(tmp_path)
    set_keys(root, "commands", test="", test_report="")
    gp.write_story(root, "S-0.01", gp.story_md(
        "S-0.01", kind="chore").replace(
        "kind: chore", "kind: chore\nimpl_method: repo-setup"))
    assert _evaluate_findings(root, "c-1"), "the fixture's whole plan is clean"
    result = _story(root, "S-1.01", _plan_run(root))
    assert result["ok"] is True
    assert result["passed"] is True, result["failures"]
    assert "unit" not in result


def test_t15_uncovered_contract_does_not_block_admission(tmp_path):
    """Row 2: a contract nothing covers sits in the project, and the fix
    story citing the covered one is admitted all the same — P-COVER is a
    plan-scope check, so the story measure joins no whole-plan finding."""
    from tests.unit.state_fixtures import approve_spec, spec_file

    root = gp.project(tmp_path)
    spec_file(root, gp.CONTRACT_REL.replace("1.01.001", "1.01.002"),
              gp.CONTRACT_MD.replace("BC-1.01.001", "BC-1.01.002"))
    approve_spec(root, "c-1")  # the added contract re-approves the set
    gp.write_story(root, "S-1.02", gp.story_md(
        "S-1.02", cycle="c-feat-1", kind="fix", contracts=[gp.CONTRACT]))
    run = gp.feature_run(root, "bugfix")
    assert any("P-COVER:uncovered" in one["key"]
               for one in _evaluate_findings(root, "c-feat-1"))
    result = _story(root, "S-1.02", run)
    assert result["passed"] is True, result["failures"]
    assert result["unit"]["id"] == "S-1.02"


def test_t15_unrelated_broken_story_does_not_block(tmp_path):
    """Row 3: an unrelated story over the points limit fails no other
    story's measure — the ``both`` checks run over the chosen story only."""
    root = gp.project(tmp_path)
    gp.write_story(root, "S-1.02", gp.story_md(
        "S-1.02", cycle="c-feat-1", kind="fix", contracts=[gp.CONTRACT]))
    gp.write_story(root, "S-1.03", gp.story_md(
        "S-1.03", cycle="c-feat-1", kind="fix", points=99,
        contracts=[gp.CONTRACT]))
    run = gp.feature_run(root, "bugfix")
    assert any("P-SIZE" in one["key"] for one in _evaluate_findings(root, "c-feat-1"))
    result = _story(root, "S-1.02", run)
    assert result["passed"] is True, result["failures"]
    assert result["unit"]["id"] == "S-1.02"


def test_t15_story_citing_an_unknown_contract_is_refused(tmp_path):
    """WR-gate-plan-C1-1: on a fast route the story measure refuses a story
    whose criteria cite a contract no contract artifact defines, and
    nothing is admitted (the break drops the P-CITE row)."""
    root = gp.project(tmp_path)
    gp.write_story(root, "S-1.02", gp.story_md(
        "S-1.02", cycle="c-feat-1", kind="fix", contracts=["BC-9.99.999"]))
    run = gp.feature_run(root, "bugfix")
    result = _story(root, "S-1.02", run)
    assert result["passed"] is False, result["failures"]
    assert any(one["key"].startswith("P-CITE") for one in result["findings"]), \
        result["findings"]
    assert "unit" not in result
    from vsdd.state.cycles import closure_read

    closure = closure_read(root, "c-feat-1", "story", "S-1.02") or {}
    assert not closure.get("admitted_by"), closure
