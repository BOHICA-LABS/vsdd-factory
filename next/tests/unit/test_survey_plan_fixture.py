"""T24 of the survey-plan build: the approve, survey, plan fixture — after
the specification is approved the plan runs, the toolchain applies, the
checkpoint closes the plan unit, and `next` sends the project to wave."""

from __future__ import annotations

import pytest

import json

from . import survey_plan_project as spp
from .state_fixtures import CYCLE

from tomllib import loads

from vsdd.state.cycles import closure_update

from vsdd.state import gate_evidence


def test_t24_approve_survey_plan_checkpoint(tmp_path, monkeypatch):
    root = spp.make(tmp_path)
    # The toolchain file is part of the specification set; [commands].test
    # is unset, so the approval's file fills it.
    (root / ".factory" / "specs" / "architecture").mkdir(parents=True, exist_ok=True)
    (root / ".factory" / "specs" / "architecture" / "toolchain.toml").write_text(
        '[commands]\ntest = "python -m pytest -q"\n'
        'test_report = "junit:report.xml"\n',
        encoding="utf-8",
    )
    spp.approve_spec(root, CYCLE)
    from tests.unit._repo import set_keys

    set_keys(root, "commands", test="", test_report="")

    def plan_gate(root, subject, run, wait=0, retry=""):
        return {"ok": True, "passed": True, "state": "ok", "error": "",
                "metrics": {"estimate": {"stories": 4, "waves": 2, "agents": 30}}}

    monkeypatch.setitem(gate_evidence._REGISTERED, "plan", plan_gate)
    key = spp.caller_key(root)
    code, out, _err = spp.vsdd(root, "survey", "plan", "--json", key=key,
                               tmp=tmp_path)
    data = json.loads(out)
    assert code == 0, data
    assert data["scope"] == "full"
    run_id = data["run_id"]
    config = loads((root / ".factory" / "factory.toml").read_text("utf-8"))
    assert config["commands"]["test"] == "python -m pytest -q"  # applied
    # The plan's steps: schedule and review done (the script names a
    # stage's closing step by its heading, D1).
    spp.step_record(root, run_id, "schedule", workflow="plan", subject="")
    spp.step_record(root, run_id, "review", workflow="plan", subject="")
    # The plan traces one wave; it is open until its closure closes.
    closure_update(root, CYCLE, "plan", "",
                   lambda record: record.update({"waves": {"w1": []}}))

    code, out, _err = spp.vsdd(root, "checkpoint", "plan", "--run", run_id,
                               "--json", key=spp.caller_key(root), tmp=tmp_path)
    data = json.loads(out)
    assert code == 0 and data["status"] == "done", data
    assert data["progress"] is True
    closure = closure_read(root, CYCLE, "plan", "")
    assert closure["state"] == "closed" and closure["closed"]
    closure = closure_read(root, CYCLE, "plan", "")
    # `next` sends the project to wave: the plan unit is closed.
    assert data["next"] == {"kind": "workflow", "command": "wave", "args": {}}


from vsdd.state.cycles import closure_read  # noqa: E402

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



def test_the_fixture_leaves_nothing_on_the_facade(tmp_path):
    """ORCH-263: while the fake stands the facade's flat name reads it — the
    read that used to leave the fake cached on the package — and at the
    teardown the flat name is dropped, so the next read of
    ``vsdd.state.verdict`` in the process resolves the real function again.
    The holding: in one process, this file before
    tests/unit/test_verdicts.py::test_flat_name_resolves."""
    import vsdd.state as state_pkg
    from vsdd.state import verdicts as verdicts_mod

    assert state_pkg.verdict is verdicts_mod.verdict
    stood = state_pkg.verdict(tmp_path, "S-1.1", workflow="spec")
    assert stood["outcome"] == "converged", stood
    assert state_pkg.verdict is verdicts_mod.verdict
