"""T24 of the survey-plan build: the approve, survey, plan fixture — after
the specification is approved the plan runs, the toolchain applies, the
checkpoint closes the plan unit, and `next` sends the project to wave."""

from __future__ import annotations

import json

from . import survey_plan_project as spp
from .state_fixtures import CYCLE

from tomllib import loads

from vsdd.state.cycles import closure_update

from vsdd.state.gate_evidence import _REGISTERED, register_gate


def test_t24_approve_survey_plan_checkpoint(tmp_path):
    root = spp.make(tmp_path)
    # The toolchain file is part of the specification set; [commands].test
    # is unset, so the approval's file fills it.
    (root / ".factory" / "specs" / "architecture").mkdir(parents=True, exist_ok=True)
    (root / ".factory" / "specs" / "architecture" / "toolchain.toml").write_text(
        '[commands]\ntest = "python -m pytest -q"\n'
        'test_report = "report.xml"\n',
        encoding="utf-8",
    )
    spp.approve_spec(root, CYCLE)
    from tests.unit._repo import set_keys

    set_keys(root, "commands", test="", test_report="")

    def plan_gate(root, subject, run, wait=0, retry=""):
        return {"ok": True, "passed": True, "state": "ok", "error": "",
                "metrics": {"estimate": {"stories": 4, "waves": 2, "agents": 30}}}

    register_gate("plan", plan_gate)
    try:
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
                                   "--json", tmp=tmp_path)
        data = json.loads(out)
        assert code == 0 and data["status"] == "done", data
        assert data["progress"] is True
        closure = closure_read(root, CYCLE, "plan", "")
        assert closure["state"] == "closed" and closure["closed"]
        closure = closure_read(root, CYCLE, "plan", "")
        # `next` sends the project to wave: the plan unit is closed.
        assert data["next"] == {"kind": "workflow", "command": "wave", "args": {}}
    finally:
        _REGISTERED.pop("plan", None)
        _REGISTERED.pop("spec", None)


from vsdd.state.cycles import closure_read  # noqa: E402
