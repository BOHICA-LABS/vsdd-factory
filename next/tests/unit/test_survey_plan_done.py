"""T5 and T7 of the survey-plan build: the done test over earlier runs
(P3OPS-08), the gates measured now (D2), and the revise clearance (D3)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import pytest


from . import survey_plan_project as spp
from .state_fixtures import CYCLE

from vsdd.state.cycles import closure_read
from vsdd.state.surveys import Frame
from vsdd.state.surveys.done import stages

SPEC_FRAME = Frame(
    workflow="spec", lock=True, options=("guidance",),
    preconditions=("cycle_open", "brief_approved"), gates=(("checks", "spec"),),
    decision="spec", module=None,
)

PLAIN_FRAME = Frame(
    workflow="spec", lock=True, options=(), preconditions=(), gates=(),
    decision="spec", module=None,
)


def _stamp(root, cycle, workflow, unit, stage):
    entry = (closure_read(root, cycle, workflow, unit) or {}).get("stages", {}).get(stage)
    return str(entry.get("at", "")) if entry else ""


def test_t5_records_of_a_dead_earlier_run_count(tmp_path):
    root = spp.make(tmp_path)
    from vsdd.state.runs import run_end, run_open

    # No records at all: nothing is done.
    empty = run_open(root, workflow="spec", cycle=CYCLE, session="s0", subject="")
    measured = stages(root, PLAIN_FRAME, CYCLE, "", run=empty["id"])
    assert measured["done"] == []

    dead = run_open(root, workflow="spec", cycle=CYCLE, session="s", subject="")
    spp.step_record(root, dead["id"], "review", workflow="spec", subject="")
    run_end(root, dead["id"])

    run = run_open(root, workflow="spec", cycle=CYCLE, session="s", subject="")
    measured = stages(root, PLAIN_FRAME, CYCLE, "", run=run["id"])
    assert measured["state"] == "ok"
    assert measured["done"] == ["review"], measured

    # Another subject's records do not count.
    stranger = run_open(root, workflow="spec", cycle=CYCLE, session="s2", subject="x")
    spp.step_record(root, stranger["id"], "plan", workflow="spec", subject="x")
    measured = stages(root, PLAIN_FRAME, CYCLE, "", run=run["id"])
    assert measured["done"] == ["review"]


def test_t5_break_reading_this_run_only(tmp_path):
    """The break 'read this run only': a mutant that reads the current
    run's records alone misses the dead earlier run's stage."""
    root = spp.make(tmp_path)
    from vsdd.state.runs import run_end, run_open

    dead = run_open(root, workflow="spec", cycle=CYCLE, session="s", subject="")
    spp.step_record(root, dead["id"], "review", workflow="spec", subject="")
    run_end(root, dead["id"])
    run = run_open(root, workflow="spec", cycle=CYCLE, session="s", subject="")
    spp.step_record(root, run["id"], "intake", workflow="spec", subject="",
                    data={"covers": ["contracts"]})

    measured = stages(root, PLAIN_FRAME, CYCLE, "", run=run["id"])
    assert measured["done"] == ["contracts", "intake", "review"]
    # A closure entry counts too.
    spp.stage_entry(root, CYCLE, "spec", "", "checks", at="2026-11-24T09:00:00Z")
    measured = stages(root, PLAIN_FRAME, CYCLE, "", run=run["id"])
    assert "checks" in measured["done"]


def test_t7_revise_clears_entries_and_older_runs(tmp_path):
    root = spp.make(tmp_path)
    from vsdd.state.runs import run_open

    spp.revise_spec(root, CYCLE, stage="delta")
    settled = _settled_at(root)
    before = "2026-11-24T08:00:00Z"
    # after T, measured from the clock in the record's format (ORCH-58: a
    # literal here is no longer after T from 2026-12-31T08:00Z)
    after = (datetime.now(timezone.utc) + timedelta(days=1)).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )
    spp.stage_entry(root, CYCLE, "spec", "", "intake", at=before)
    spp.stage_entry(root, CYCLE, "spec", "", "delta", at=before)
    spp.stage_entry(root, CYCLE, "spec", "", "review", at=after)
    spp.stage_entry(root, CYCLE, "spec", "", "synthesis", at=settled)

    run = run_open(root, workflow="spec", cycle=CYCLE, session="s", subject="")
    from types import SimpleNamespace

    from vsdd.state.surveys.settle import _clear_revised

    Ctx = SimpleNamespace(root=root, frame=PLAIN_FRAME, cycle=CYCLE, subject="", errors=[])

    _clear_revised(Ctx)
    stages_map = (closure_read(root, CYCLE, "spec", "") or {}).get("stages", {})
    assert "delta" not in stages_map  # named by the revise's stage value
    assert "review" in stages_map  # its at is after T
    assert "synthesis" not in stages_map  # at exactly T: cleared too
    assert "intake" in stages_map  # an earlier stage: kept

    # A record from a run started before T no longer counts.
    stale = run_open(root, workflow="spec", cycle=CYCLE, session="s", subject="")
    from vsdd.state.runs import run_path, run_read
    from vsdd.state.store import write_record

    record = run_read(root, stale["id"])
    record["start"] = before
    write_record(run_path(root, stale["id"]), record, cap=2_000, schema="run-record")
    spp.step_record(root, stale["id"], "balance", workflow="spec", subject="", data={})
    measured = stages(root, PLAIN_FRAME, CYCLE, "", run=run["id"])
    assert "balance" not in measured["done"], measured
    assert settled > before


def _settled_at(root):
    from vsdd.state.decisions import decision_read

    return str(decision_read(root, f"spec@{CYCLE}").get("settled", ""))


def test_t7_revise_clearance_through_the_real_run(tmp_path, monkeypatch):
    """D3 over the real survey and checkpoint: the named stage and the
    later entries at or before T go, an earlier stage is kept, the closed
    closure reopens, an entry stamped at T goes, and one after T stays."""
    import json as _json

    root = spp.make(tmp_path)
    key = spp.caller_key(root)
    # a moment after T, measured from the clock in the record's format
    # (ORCH-58: the literal 2026-12-31T08:00:00Z stopped being far on its day)
    far = (datetime.now(timezone.utc) + timedelta(days=1)).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )
    from vsdd.state import gate_evidence

    def passing_gate(root, subject, run, wait=0, retry=""):
        return {"ok": True, "passed": True, "state": "ok", "error": ""}

    monkeypatch.setitem(gate_evidence._REGISTERED, "spec", passing_gate)

    # Run A: intake and review done; the checkpoint writes the entries.
    code, out, _err = spp.vsdd(root, "survey", "spec", "--json", key=key, tmp=tmp_path)
    run_a = _json.loads(out)["run_id"]
    spp.step_record(root, run_a, "intake", workflow="spec", subject="")
    spp.step_record(root, run_a, "review", workflow="spec", subject="")
    spp.step_record(root, run_a, "checks", workflow="spec", subject="")
    code, out, _err = spp.vsdd(root, "checkpoint", "spec", "--run", run_a,
                               "--json", key=spp.caller_key(root), tmp=tmp_path)
    assert code == 0, _json.loads(out)
    closure = closure_read(root, CYCLE, "spec", "")
    assert closure["state"] == "closed"
    at1 = closure["stages"]["review"]["at"]
    assert at1

    # The revise settled at T (possibly the same second: the at == T leg).
    spp.revise_spec(root, CYCLE, stage="review")
    settled = _settled_at(root)
    assert settled >= at1

    # An entry stamped exactly at T clears by the at rule; one stamped
    # after T stays (D3's comparison, WR-survey-plan-18).
    spp.stage_entry(root, CYCLE, "spec", "", "touch", at=settled)
    spp.stage_entry(root, CYCLE, "spec", "", "balance", at=far)

    # Survey B: the named stage is cleared, the earlier stage is kept, the
    # closure is open again (5.2's (closed, revise) to open).
    code, out, _err = spp.vsdd(root, "survey", "spec", "--json", key=key, tmp=tmp_path)
    run_b = _json.loads(out)["run_id"]
    assert code == 0, _json.loads(out)
    closure = closure_read(root, CYCLE, "spec", "")
    assert "review" not in closure["stages"]
    assert closure["stages"]["intake"]["at"] == at1
    assert "touch" not in closure["stages"]  # at exactly T: cleared too
    assert closure["stages"]["balance"]["at"] == far  # after T: kept
    assert closure["state"] != "closed"

    # Run B redoes review; its checkpoint closes the unit again and the
    # close's own spec decision waits open (5.2's cycle works end to end).
    spp.step_record(root, run_b, "review", workflow="spec", subject="")
    spp.step_record(root, run_b, "checks", workflow="spec", subject="")
    code, out, _err = spp.vsdd(root, "checkpoint", "spec", "--run", run_b,
                               "--json", key=spp.caller_key(root), tmp=tmp_path)
    data = _json.loads(out)
    assert code == 0, data
    closure = closure_read(root, CYCLE, "spec", "")
    assert closure["state"] == "closed"
    assert closure["stages"]["review"]["at"]  # rewritten with a fresh at
    assert data["status"] == "needs_human"
    assert [row["id"] for row in data["decisions"]] == ["spec"]


def test_t5_records_of_another_cycle_do_not_count(tmp_path):
    """The done test and the runless streak read this cycle's runs only: a
    run of the frame's own workflow under another cycle id that is not
    closed counts neither (WR-survey-plan-6, parts 1 and 2). A spec run of
    product-9 with review done stands beside the fresh product-1 run."""
    from vsdd.state.runs import run_open

    root = spp.make(tmp_path)
    elder = run_open(root, workflow="spec", cycle="product-9", session="s9",
                     subject="")
    spp.step_record(root, elder["id"], "review", workflow="spec", subject="")

    fresh = run_open(root, workflow="spec", cycle=CYCLE, session="s", subject="")
    measured = stages(root, PLAIN_FRAME, CYCLE, "", run=fresh["id"])
    assert measured["done"] == [], measured  # not product-9's review

    # The runless streak over the frame's run set: this cycle's runs only.
    from vsdd.state.store import now as now_stamp

    from vsdd.state.surveys.outcome import failed_runs

    count = failed_runs(
        root, PLAIN_FRAME, CYCLE, "spec", fresh["id"], now_stamp()
    )
    assert count == 1, count  # this cycle's one runless run, product-9's excluded


def test_t7_checkpoint_writes_entries_in_work_order(tmp_path):
    """One checkpoint with intake, delta and review stores the entries in
    the order of the work; a revise with ``stage=intake`` then clears all
    three (D3; WR-survey-plan-C1-6). The step records' file times are set
    by hand, so the order does not rest on the clock's granularity
    (WR-survey-plan-C2-5)."""
    import json as _json
    import os
    import time

    from types import SimpleNamespace

    from vsdd.state.steps import steps_dir
    from vsdd.state.store import read_record
    from vsdd.state.surveys.settle import _clear_revised

    root = spp.make(tmp_path)
    key = spp.caller_key(root)
    code, out, _err = spp.vsdd(root, "survey", "spec", "--json", key=key, tmp=tmp_path)
    run_id = _json.loads(out)["run_id"]
    for name in ("intake", "delta", "review"):
        spp.step_record(root, run_id, name, workflow="spec", subject="")
    # Distinct file times, intake the earliest: the order does not rest on
    # the clock's granularity (WR-survey-plan-C2-5).
    order = {"intake": 0, "delta": 1, "review": 2}
    base = time.time() - 60
    for path in steps_dir(root, run_id).rglob("*.json"):
        record = read_record(path, "step-record") or {}
        name = str((record.get("step") or {}).get("name", ""))
        if name in order:
            stamp = int((base + order[name]) * 1_000_000_000)
            os.utime(path, ns=(stamp, stamp))
    code, out, _err = spp.vsdd(root, "checkpoint", "spec", "--run", run_id,
                               "--json", key=spp.caller_key(root), tmp=tmp_path)
    assert code == 0, _json.loads(out)
    closure = closure_read(root, CYCLE, "spec", "")
    assert list(closure["stages"]) == ["intake", "delta", "review"], closure

    spp.revise_spec(root, CYCLE, stage="intake")
    ctx = SimpleNamespace(root=root, frame=PLAIN_FRAME, cycle=CYCLE, subject="",
                          errors=[])
    _clear_revised(ctx)
    closure = closure_read(root, CYCLE, "spec", "")
    assert "intake" not in closure["stages"], closure
    assert "delta" not in closure["stages"], closure  # sorted() keeps delta
    assert "review" not in closure["stages"], closure


def test_t7_a_plan_revise_does_not_move_the_spec_unit(tmp_path):
    """A settled ``plan`` revise is the plan unit's own (D7, ``owned``):
    the spec unit's revise point stays where it was, and the dead run's
    records still count (WR-survey-plan-6, part 4). The revise settles in
    a later second than the dead run's start, so the at-rule could exclude
    the dead run were it owned."""
    import time

    from vsdd.state.decisions import decision_open, settle_decision
    from vsdd.state.runs import run_end, run_open

    root = spp.make(tmp_path)
    dead = run_open(root, workflow="spec", cycle=CYCLE, session="s", subject="")
    spp.step_record(root, dead["id"], "review", workflow="spec", subject="")
    run_end(root, dead["id"])
    time.sleep(1.1)  # the revise settles after the dead run's second
    decision_open(root, cycle=CYCLE, kind="plan", packet="# the plan")
    settle_decision(root, f"plan@{CYCLE}", "revise", [], "redo the plan", "s")
    from vsdd.state.decisions import decision_read
    from vsdd.state.runs import run_read

    started = str(run_read(root, dead["id"]).get("start", ""))
    settled = str(decision_read(root, f"plan@{CYCLE}").get("settled", ""))
    assert settled > started  # the at-rule could bite, were it owned
    run = run_open(root, workflow="spec", cycle=CYCLE, session="s2", subject="")
    measured = stages(root, PLAIN_FRAME, CYCLE, "", run=run["id"])
    assert measured["done"] == ["review"], measured


def test_t5_gate_measured_but_failed_leaves_the_stage(tmp_path, monkeypatch):
    """D2: a gate that answers ok true and passed false does not leave its
    stage done — the spec whose checks fail does not close."""
    from vsdd.state import gate_evidence
    from vsdd.state.runs import run_open

    root = spp.make(tmp_path)

    def failed_gate(root, subject, run, wait=0, retry=""):
        return {"ok": True, "passed": False, "state": "ok", "error": ""}

    monkeypatch.setitem(gate_evidence._REGISTERED, "spec", failed_gate)
    run = run_open(root, workflow="spec", cycle=CYCLE, session="s", subject="")
    spp.step_record(root, run["id"], "checks", workflow="spec", subject="")
    measured = stages(root, SPEC_FRAME, CYCLE, "", run=run["id"])
    assert measured["state"] == "ok"
    assert "checks" not in measured["done"], measured

    # The same gate passing: the stage is done and the close rule holds.
    def passed_gate(root, subject, run, wait=0, retry=""):
        return {"ok": True, "passed": True, "state": "ok", "error": ""}

    monkeypatch.setitem(gate_evidence._REGISTERED, "spec", passed_gate)
    run = run_open(root, workflow="spec", cycle=CYCLE, session="s", subject="")
    spp.step_record(root, run["id"], "checks", workflow="spec", subject="")
    measured = stages(root, SPEC_FRAME, CYCLE, "", run=run["id"])
    assert measured["done"] == ["checks"]


def test_t7_stage_absent_unknown_and_artifact_gone(tmp_path):
    root = spp.make(tmp_path)
    from vsdd.state.runs import run_open

    run = run_open(root, workflow="spec", cycle=CYCLE, session="s", subject="")
    spp.step_record(root, run["id"], "review-retry2", workflow="spec", subject="")
    spp.step_record(root, run["id"], "checks", workflow="spec", subject="",
                    data={"covers": ["a", "B跨境电商"]})
    measured = stages(root, PLAIN_FRAME, CYCLE, "", run=run["id"])
    # -retry2 is cut (D1); covers mark no stage from a step but intake (D1,
    # 5.4 item 2): the check step's covers list is inert.
    assert measured["done"] == ["checks", "review"]

    intake = run_open(root, workflow="spec", cycle=CYCLE, session="s3", subject="")
    spp.step_record(root, intake["id"], "intake", workflow="spec", subject="",
                    data={"covers": ["domain", "a"]})
    measured = stages(root, PLAIN_FRAME, CYCLE, "", run=intake["id"])
    # fix-review-data-r2-C1-3: a name is kept only within the step's scope (state/surveys/row_stages.py::INTAKE_SCOPE)
    assert measured["done"] == ["checks", "domain", "intake", "review"]

    # An artifact of an entry gone: the stage is not done (5.1).
    spp.stage_entry(root, CYCLE, "spec", "", "synthesis", at="2026-11-24T08:00:00Z",
                    artifacts=[".factory/missing/report.xml"])
    measured = stages(root, PLAIN_FRAME, CYCLE, "", run=run["id"])
    assert "synthesis" not in measured["done"]

    # An unknown revise stage: nothing crashes; the at rule still clears.
    spp.revise_spec(root, CYCLE, stage="nonsuch")
    from types import SimpleNamespace

    from vsdd.state.surveys.settle import _clear_revised

    Ctx = SimpleNamespace(root=root, frame=PLAIN_FRAME, cycle=CYCLE, subject="", errors=[])

    _clear_revised(Ctx)
    stages_map = (closure_read(root, CYCLE, "spec", "") or {}).get("stages", {})
    assert "synthesis" not in stages_map


def test_t5_d2_the_gate_is_measured_under_its_subject(tmp_path, monkeypatch):
    root = spp.make(tmp_path)
    from vsdd.state import gate_evidence
    from vsdd.state.runs import run_open

    seen: list = []

    def gate(root, subject, run, wait=0, retry=""):
        seen.append(subject)
        return {"ok": True, "passed": True, "state": "ok", "error": ""}

    monkeypatch.setitem(gate_evidence._REGISTERED, "spec", gate)
    run = run_open(root, workflow="spec", cycle=CYCLE, session="s", subject="")
    spp.step_record(root, run["id"], "checks", workflow="spec", subject="")
    measured = stages(root, SPEC_FRAME, CYCLE, "", run=run["id"])
    assert "checks" in measured["done"]
    assert "spec" in measured["gates"]
    assert seen == ["spec"]  # GATE_SUBJECTS: the gate's own name


def test_t5_pending_and_failed_gates(tmp_path, monkeypatch):
    root = spp.make(tmp_path)
    from vsdd.state import gate_evidence
    from vsdd.state.runs import run_open

    def pending(root, subject, run, wait=0, retry=""):
        return {"ok": True, "passed": False, "state": "pending", "error": ""}

    monkeypatch.setitem(gate_evidence._REGISTERED, "spec", pending)
    run = run_open(root, workflow="spec", cycle=CYCLE, session="s", subject="")
    spp.step_record(root, run["id"], "checks", workflow="spec", subject="")
    measured = stages(root, SPEC_FRAME, CYCLE, "", run=run["id"])
    assert measured["state"] == "pending"

    def failed_job(root, subject, run, wait=0, retry=""):
        return {"ok": False, "passed": False, "state": "failed", "error": "no job"}

    monkeypatch.setitem(gate_evidence._REGISTERED, "spec", failed_job)
    measured = stages(root, SPEC_FRAME, CYCLE, "", run=run["id"])
    assert measured["state"] == "failed"
    assert "the spec gate" in measured["error"] or "no job" in measured["error"]

    # A gate that is not registered: the stage is not done.
    monkeypatch.delitem(gate_evidence._REGISTERED, "spec")
    measured = stages(root, SPEC_FRAME, CYCLE, "", run=run["id"])
    assert measured["state"] == "ok"
    assert "checks" not in measured["done"]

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

