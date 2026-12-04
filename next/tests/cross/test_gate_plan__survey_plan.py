"""The gate-plan <-> survey-plan cross test (ORDER.md 6.1, P2 and P3).

Written against the promises: the survey and the checkpoint measure the
`spec` and `plan` gates through ``gate_evidence.registered_gate`` under
``GATE_SUBJECTS``; the plan gate's answer carries ``metrics.estimate``;
``plan scope`` is ``plan_scope``. First runs when gate-plan and
survey-plan are on one stack.
"""

from __future__ import annotations

import pytest

import json

from tests.unit import survey_plan_project as spp
from tests.unit.state_fixtures import CYCLE



def test_registered_gates_measure_the_frames(tmp_path, monkeypatch):
    from vsdd.state import gate_evidence

    calls: list[tuple[str, str]] = []

    def plan_gate(root, subject, run, wait=0, retry=""):
        calls.append(("plan", subject))
        return {"ok": True, "passed": True, "state": "ok", "error": "",
                "metrics": {"estimate": {"stories": 1, "waves": 1, "agents": 2}}}

    def spec_gate(root, subject, run, wait=0, retry=""):
        calls.append(("spec", subject))
        return {"ok": True, "passed": True, "state": "ok", "error": ""}

    monkeypatch.setitem(gate_evidence._REGISTERED, "plan", plan_gate)
    monkeypatch.setitem(gate_evidence._REGISTERED, "spec", spec_gate)
    root = spp.make(tmp_path)
    spp.approve_spec(root, CYCLE)
    key = spp.caller_key(root)
    code, out, _err = spp.vsdd(root, "survey", "plan", "--json", key=key,
                               tmp=tmp_path)
    assert code == 0, out
    data = json.loads(out)
    run_id = data["run_id"]
    # P2: the plan scope is full with no baseline on the cycle.
    assert data["scope"] == "full"
    from vsdd.state.cycles import cycle_read, cycle_write
    from vsdd.state.surveys.plan import plan_scope

    assert plan_scope(root, CYCLE) == "full"
    record = dict(cycle_read(root, CYCLE))
    record["baseline"] = "v1.2.0"
    cycle_write(root, record)
    assert plan_scope(root, CYCLE) == "delta"
    record["baseline"] = ""
    cycle_write(root, record)
    # The survey's gated row measures the schedule stage's gate now, too
    # (3.8, WR-survey-build-4: whatever the step records name) - the first
    # call -, and the checkpoint measures it again before the close.
    spp.step_record(root, run_id, "schedule", workflow="plan", subject="")
    spp.step_record(root, run_id, "review", workflow="plan", subject="")
    code, out, _err = spp.vsdd(root, "checkpoint", "plan", "--run", run_id,
                               "--json", tmp=tmp_path,
                               # A run command: a fresh shipped marker per
                               # call (the origin gate, ORDER 1.2's rule 2).
                               key=spp.caller_key(root))
    data = json.loads(out)
    assert code == 0, data
    assert data["status"] == "done", data
    assert calls == [("plan", "plan"), ("plan", "plan")]  # GATE_SUBJECTS["plan"] == "plan"


def test_intents_and_severities_are_the_delta_enums(tmp_path):
    """P3: delta-data's enums equal the one home's."""
    from vsdd.state.surveys.feature import INTENTS, SEVERITIES

    assert INTENTS == ("feature", "enhancement", "bug-fix", "deprecation", "port")
    assert SEVERITIES == ("critical", "high", "medium", "low")

@pytest.fixture(autouse=True)
def plan_review_ok_local(monkeypatch):
    """Module-local twin of survey_plan_project.plan_review_ok
    (WR-survey-build-4): the close is the verdict's; these tests stand the
    plan/spec/feature review verdict in converged so the close mechanics are
    what each test exercises. "scenarios" keeps the real verdict (RS P9 b)."""

    import vsdd.state as state_pkg
    from vsdd.state import verdicts as _verdicts

    real = _verdicts.verdict
    converged = {"outcome": "converged", "reason": "clean", "head": "h0",
                 "blocking": [], "advisory": [], "deferred": [],
                 "dismissed": [], "coverage_missing": []}

    def fake(project, subject, workflow="story", **_waivers):
        if workflow in ("plan", "spec", "ingest", "feature") and subject != "scenarios":
            return dict(converged, subject=subject)
        return real(project, subject, workflow=workflow)

    _verdicts.verdict = fake
    yield
    _verdicts.verdict = real
    # ORCH-263: a read of ``vsdd.state.verdict`` while the fake stood
    # materialized the flat name from the module; the fake is lifted here, so
    # the cached flat name goes with it and the next read in this process
    # resolves the real function again — nothing of the fake outlives the
    # test on the package.
    state_pkg.__dict__.pop("verdict", None)

