"""The verdict's overlay of the review stage and the person's revise (the
rider of co-final-product-285-r3-C2-4, and the unit's ruled second pass,
measured under the real verdict before a line moved: the worlds of this
file were played through the real ``vsdd survey`` / ``vsdd checkpoint``
with the verdict computed from the records, never stood in).

A settled ``revise`` or ``hold`` of the unit clears the run's measurement
(D3) — ``done.stages`` answers it — and the ``stages`` row's overlay undid
the person's word by adding ``review`` from the verdict of the loop's
records alone. Since the round: for the ``spec`` and ``feature`` frames the
verdict's ``review`` stands, past a settled ``revise``, ``hold`` or
``direct`` of the unit, whatever stage it names, only where a record of the
frame's own review loop of a run begun at or after ``done.revise_point``
stands; where none stands the row takes a ``review`` ``done.stages``
counted from the closure's kept entry out of the done set as well
(ORCH-1967), and in the ``spec`` frame the scenario verdict's
``scenarios`` stands past a settlement that names it — or a stage the
written workflow lists before it — only where a run begun at or after the
settlement holds the scenario loop's step record again. The scenario
loop's records are the scenario loop's, not the frame's review's
(ORCH-1968); where the frame's own loop stands at its cap with the
person's granted pass spent, a scenario-loop record of a later run stands
for the review too — the cap's road to the person stays open. A settlement
that owes the scenario loop its end holds the close past the loop's
replay: ``the scenario review has no pass on record since the person's
revise`` (co-final-product-374-r2-C1-2). The forbidden directions hold
here as tests: a cycle with no settled revise or hold moves no answer, a
revise that names no stage clears the review, and a review replayed after
the revise opens the ``spec`` decision as it should. Every ``vsdd`` call
runs in-process through the dispatcher with HOME outside the project; the
``spec`` gate is stood in passing as the frames' tests stand it, and the
verdict is never stood in.
"""

from __future__ import annotations

import json
import time

import pytest

from tests.unit import survey_plan_project as spp
from tests.unit import test_fix_feature_baseline_resurvey as fbr
from tests.unit import test_fix_spec_closes_on_failed_scenarios as fsc

REVIEW_RECORDS = (("review-architecture-l1-p1", 1),
                  ("review-architecture-l1-p2", 2))


def _passing_gate(monkeypatch) -> None:
    """The registered gate ``spec`` (the feature frame's one gate) measures
    passing now, as the frames' tests stand it."""
    from vsdd.state import gate_evidence

    monkeypatch.setitem(gate_evidence._REGISTERED, "spec",
                        lambda root, subject, run, wait=0, retry="":
                        {"ok": True, "state": "ok", "passed": True})


def _store_review_records(root, run_id, head) -> None:
    """The review loop's records, the shape the real verdict converges on
    (tests/unit/test_survey_build_frames.py::
    test_the_feature_close_consumes_the_real_verdict): the loop's items
    accounted, no findings."""
    from vsdd.gates.gate_spec import items as gate_items
    from vsdd.state import steps as steps_mod

    coverage = [{"item": item, "state": "checked",
                 "note": "read whole; stands as seeded"}
                for item in (gate_items(root, "feature", "") or [])]
    for name, pass_ in REVIEW_RECORDS:
        result = {
            "step": {"run": run_id, "workflow": "feature",
                     "name": name, "subject": "", "method": "review-specs",
                     "attempt": 1, "loop": 1, "pass": pass_},
            "agent_type": "vsdd-factory:adversary",
            "status": "done", "summary": "", "head": head, "artifacts": [],
            "gates": [],
            "data": {"reviewed_sha": head, "findings": [],
                     "claim_checks": [], "coverage": coverage},
        }
        steps_mod.store_step(root, result, "vsdd-factory:adversary", head)


def _vsdd(root, *args, key):
    code, out, err = spp.vsdd(root, *args, key=key, tmp=root.parent)
    return code, (json.loads(out) if out.strip() else {}), err


def _refusal(data, err) -> str:
    return f"error={data.get('error', '')!r} decisions={data.get('decisions', [])!r} stderr={err.strip()[:200]!r}"


def _world(tmp_path, monkeypatch, *, stage: str | None,
           settle: str = "revise"):
    """The feature cycle of the rider's worlds: the first survey opens the
    cycle, the run records its evolve stages and the review loop's records,
    its checkpoint opens the ``spec`` decision, the person settles ``spec
    revise [stage=<stage>]`` — or, with ``settle='approve'``, approves it,
    no revise or hold standing — and the next survey answers. The verdict is
    the real one throughout."""
    root = fbr._project(tmp_path / "proj")
    _passing_gate(monkeypatch)
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state.decisions import decision_status, settle_decision

    key_a = spp.caller_key(root, session="sess-a-374")
    code, first, err = _vsdd(root, "survey", "feature", "--request-uri",
                             spp.encode(fbr.REQUEST_TEXT), key=key_a)
    assert code == 0, _refusal(first, err)
    cyc, run_a = first["cycle"], first["run_id"]
    head = head_sha(root)
    for name in fbr.EVOLVE_STAGES:
        spp.step_record(root, run_a, name, workflow="feature", subject="")
    _store_review_records(root, run_a, head)
    code, checked, err = _vsdd(root, "checkpoint", "feature", "--run", run_a,
                               key=key_a)
    assert code == 0, _refusal(checked, err)
    assert decision_status(root, f"spec@{cyc}") == "open", checked
    time.sleep(1.1)  # the stamps are whole seconds: the settlement is past
    if settle == "revise":
        values = [("stage", stage)] if stage else []
        settle_decision(root, f"spec@{cyc}", "revise", values,
                        "redo the work", "sess-reviser-374")
        time.sleep(1.1)  # the next run begins after the settlement
    else:
        settle_decision(root, f"spec@{cyc}", "approve", [], "",
                        "sess-approver-374")
    key_b = spp.caller_key(root, session="sess-b-374")
    code, second, err = _vsdd(root, "survey", "feature", key=key_b)
    assert code == 0, _refusal(second, err)
    return {"root": root, "cycle": cyc, "key_a": key_a, "key_b": key_b,
            "run_a": run_a, "survey": second}


def test_a_settled_revise_of_the_review_takes_the_review_out_of_the_answer(
        tmp_path, monkeypatch):
    """World (1): the person settles ``spec revise stage=review``; the next
    survey's answer holds no ``review`` — the verdict of the loop's old
    records no longer overrules the revise — and a run that plays nothing
    is granted no ``spec``: the checkpoint answers ``partial`` and the
    ``spec`` decision stays at the person's revise."""
    world = _world(tmp_path, monkeypatch, stage="review")
    root, cyc, run_b = world["root"], world["cycle"], world["survey"]["run_id"]

    assert "review" not in (world["survey"].get("done") or []), world["survey"]
    from vsdd.state.cycles import closure_read
    from vsdd.state.decisions import decision_status
    from vsdd.state.surveys import tables as _tables
    from vsdd.state.surveys.done import stages as done_stages

    answer = done_stages(root, _tables()[0]["feature"], cyc, "", run=run_b)
    assert "review" not in answer["done"], answer

    code, data, err = _vsdd(root, "checkpoint", "feature", "--run", run_b,
                            key=world["key_b"])
    assert code == 0, (data, err)
    assert data.get("status") == "partial", data
    assert decision_status(root, f"spec@{cyc}") == "revise", data
    closure = closure_read(root, cyc, "feature", "") or {}
    assert closure.get("state") != "closed", closure


def test_a_settled_revise_of_a_stage_before_the_review_owes_it_again(
        tmp_path, monkeypatch):
    """World (2): ``spec revise stage=evolve`` — a stage before the review.
    The answer owes what it does not name done and owes no ``review``; a
    run that plays exactly what the answer owes, the review none of it, is
    granted no ``spec``: the cycle does not close."""
    world = _world(tmp_path, monkeypatch, stage="evolve")
    root, cyc, run_b = world["root"], world["cycle"], world["survey"]["run_id"]

    from vsdd.state.decisions import decision_status

    done = world["survey"].get("done") or []
    assert "review" not in done, world["survey"]
    owed = [name for name in fbr.EVOLVE_STAGES if name not in done]
    for name in owed:  # the run plays exactly what the answer owes
        spp.step_record(root, run_b, name, workflow="feature", subject="")
    code, data, err = _vsdd(root, "checkpoint", "feature", "--run", run_b,
                            key=world["key_b"])
    assert code == 0, (data, err)
    assert decision_status(root, f"spec@{cyc}") != "approved", data
    from vsdd.state.cycles import closure_read

    closure = closure_read(root, cyc, "feature", "") or {}
    assert closure.get("state") != "closed", closure


def test_a_review_replayed_after_the_revise_opens_the_spec_decision(
        tmp_path, monkeypatch):
    """World (3): the revise stands, and a run begun after it plays the
    review loop: its records stand, the verdict's ``review`` is owed again
    and the checkpoint opens the ``spec`` decision as it should — the
    review is judged once, not twice."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state.decisions import decision_status

    world = _world(tmp_path, monkeypatch, stage="review")
    root, cyc, run_b = world["root"], world["cycle"], world["survey"]["run_id"]

    _store_review_records(root, run_b, head_sha(root))
    code, data, err = _vsdd(root, "checkpoint", "feature", "--run", run_b,
                            key=world["key_b"])
    assert code == 0, (data, err)
    assert decision_status(root, f"spec@{cyc}") == "open", data


def test_a_cycle_with_no_settled_revise_keeps_the_verdicts_review(
        tmp_path, monkeypatch):
    """The forbidden direction: a cycle with no settled revise or hold —
    the person's ``spec`` decision approved, a first survey and a second
    one beside it — moves no answer: the verdict of the loop's records
    stands ``review`` in the done set as before."""
    world = _world(tmp_path, monkeypatch, stage=None, settle="approve")
    assert "review" in (world["survey"].get("done") or []), world["survey"]


def test_a_revise_that_names_no_stage_clears_the_review(
        tmp_path, monkeypatch):
    """The default revise: the product reads a settlement that names no
    stage as ``stage=review`` (``settle._revise_stages``,
    ``steps._revise``: ``... or "review"``) — the survey's answer after
    ``spec revise -- redo the work`` holds no ``review``, done.stages
    agrees, and a run that plays nothing is granted no ``spec``: the
    checkpoint answers ``partial``, the ``spec`` decision stays at the
    person's revise and the closure is not closed. Red on the mark the
    round was cut from (366fdb4e): the answer held the verdict's
    ``review`` there, and a run that played nothing was granted ``spec``
    with the closure closed."""
    world = _world(tmp_path, monkeypatch, stage=None)
    root, cyc, run_b = world["root"], world["cycle"], world["survey"]["run_id"]

    assert "review" not in (world["survey"].get("done") or []), world["survey"]
    from vsdd.state.cycles import closure_read
    from vsdd.state.decisions import decision_status
    from vsdd.state.surveys import tables as _tables
    from vsdd.state.surveys.done import stages as done_stages

    answer = done_stages(root, _tables()[0]["feature"], cyc, "", run=run_b)
    assert "review" not in answer["done"], answer

    code, data, err = _vsdd(root, "checkpoint", "feature", "--run", run_b,
                            key=world["key_b"])
    assert code == 0, (data, err)
    assert data.get("status") == "partial", data
    assert decision_status(root, f"spec@{cyc}") == "revise", data
    closure = closure_read(root, cyc, "feature", "") or {}
    assert closure.get("state") != "closed", closure


def test_the_spec_frames_default_revise_clears_the_review_too(
        tmp_path, monkeypatch):
    """World (1) for the ``spec`` frame, through the real commands and the
    real verdict: the spec cycle's run records the review loop's records
    (``review-adversary-l1-p1``/``-p2``, method ``review-specs``), its
    checkpoint opens the ``spec`` decision, the person settles ``spec
    revise`` naming no stage — the default the product reads as the review
    — and the next survey's answer holds no ``review``; a run that plays
    nothing is granted no ``spec``: the checkpoint answers ``partial``,
    the decision stays the person's revise and the closure is not closed.
    Red with the frames tuple narrowed to ``("feature",)``."""
    from tests.unit import survey_build_project as sbp
    from tests.unit.story_progress import CYCLE
    from vsdd.gates.gate_spec import items as gate_items
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_mod
    from vsdd.state.cycles import closure_read
    from vsdd.state.decisions import decision_status, settle_decision

    root = sbp.make(tmp_path / "spec")
    _passing_gate(monkeypatch)
    key_a = spp.caller_key(root, session="sess-a-374")
    code, first, err = _vsdd(root, "survey", "spec", key=key_a)
    assert code == 0, _refusal(first, err)
    run_a = first["run_id"]
    head = head_sha(root)
    coverage = [{"item": item, "state": "checked",
                 "note": "read whole; stands as seeded"}
                for item in (gate_items(root, "spec", "") or [])]
    for name, pass_ in (("review-adversary-l1-p1", 1),
                        ("review-adversary-l1-p2", 2)):
        result = {
            "step": {"run": run_a, "workflow": "spec", "name": name,
                     "subject": "", "method": "review-specs",
                     "attempt": 1, "loop": 1, "pass": pass_},
            "agent_type": "vsdd-factory:adversary",
            "status": "done", "summary": "", "head": head, "artifacts": [],
            "gates": [],
            "data": {"reviewed_sha": head, "findings": [],
                     "claim_checks": [], "coverage": coverage},
        }
        steps_mod.store_step(root, result, "vsdd-factory:adversary", head)
    code, checked, err = _vsdd(root, "checkpoint", "spec", "--run", run_a,
                               key=key_a)
    assert code == 0, _refusal(checked, err)
    assert decision_status(root, f"spec@{CYCLE}") == "open", checked
    time.sleep(1.1)  # the stamps are whole seconds: the settlement is past
    settle_decision(root, f"spec@{CYCLE}", "revise", [], "redo the work",
                    "sess-reviser-374")
    time.sleep(1.1)  # the next run begins after the settlement
    key_b = spp.caller_key(root, session="sess-b-374")
    code, second, err = _vsdd(root, "survey", "spec", key=key_b)
    assert code == 0, _refusal(second, err)
    assert "review" not in (second.get("done") or []), second
    run_b = second["run_id"]
    code, data, err = _vsdd(root, "checkpoint", "spec", "--run", run_b,
                            key=key_b)
    assert code == 0, (data, err)
    assert data.get("status") == "partial", data
    assert decision_status(root, f"spec@{CYCLE}") == "revise", data
    closure = closure_read(root, CYCLE, "spec", "") or {}
    assert closure.get("state") != "closed", closure


def _store_scenario_record(root, run_id, head, *, workflow: str) -> None:
    """One scenario-loop record of the run, the shape the scenario reviewer
    stores (step subject ``scenarios``, name ``review-scenarios-l1-p1``,
    method ``review-scenarios``) — the words play's own storage."""
    from vsdd.state import steps as steps_mod

    coverage = [{"item": item, "state": "checked",
                 "note": "read whole; stands as seeded"}
                for item in (gate_items_of(root, workflow) or [])]
    result = {
        "step": {"run": run_id, "workflow": workflow, "name":
                 "review-scenarios-l1-p1", "subject": "scenarios",
                 "method": "review-scenarios", "attempt": 1, "loop": 1,
                 "pass": 1},
        "agent_type": "vsdd-factory:scenario-reviewer",
        "status": "done", "summary": "", "head": head, "artifacts": [],
        "gates": [],
        "data": {"reviewed_sha": head, "findings": [],
                 "claim_checks": [], "coverage": coverage},
    }
    steps_mod.store_step(root, result, "vsdd-factory:scenario-reviewer", head)


def gate_items_of(root, workflow: str) -> list:
    from vsdd.gates.gate_spec import items as gate_items

    return gate_items(root, workflow, "")


def test_a_settled_revise_of_scenarios_keeps_the_review_and_the_scenarios(
        tmp_path, monkeypatch):
    """World (ORCH-1967): the ``spec`` frame with both loops converged (the
    adversary's and the scenario reviewer's, stored as the landed module
    test_fix_spec_closes_on_failed_scenarios stores them), the person
    settles ``spec revise stage=scenarios``: the next survey's answer holds
    neither ``review`` nor ``scenarios`` — the review's closure entry stood
    (D3 clears the named entry and each later one in the closure's stored
    order) and the scenario verdict still closes, and both stand past a
    record of a run begun after the settlement or not at all; a run that
    plays nothing is granted no ``spec``: the checkpoint answers
    ``partial`` — the close holds with ``the scenario review has no pass
    on record since the person's revise``
    (co-final-product-374-r2-C1-2) — the ``spec`` decision stays the
    person's revise and the closure is not closed. Red on the round's
    mark (12831dd2): the survey handed both and the nothing-playing run
    was granted ``spec`` with the closure closed."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state.cycles import closure_read
    from vsdd.state.decisions import decision_status, settle_decision

    home = tmp_path
    root = fsc._spec_root(tmp_path)
    answer = fsc._survey(root, home)
    run_a = answer["run_id"]
    fsc._stored(root, tmp_path, run_a, passes=[(1, [])], scenarios=[(1, [])])
    code, data, err = fsc._checkpoint(root, home, run_a)
    assert code == 0, (data, err)
    assert decision_status(root, f"spec@{fsc.CYCLE}") == "open", data
    time.sleep(1.1)  # the stamps are whole seconds: the settlement is past
    settle_decision(root, f"spec@{fsc.CYCLE}", "revise",
                    [("stage", "scenarios")], "redo the work",
                    "sess-settler-374")
    time.sleep(1.1)  # the next run begins after the settlement
    key_b = spp.caller_key(root, session="sess-b-374")
    code, out, err = fsc.real(root, home, "survey", "spec", "--json",
                              key=key_b)
    assert code == 0, (out, err)
    second = fsc._answer(out)
    done = second.get("done") or []
    assert "review" not in done, second
    assert "scenarios" not in done, second
    run_b = second["run_id"]
    code, data, err = fsc._checkpoint(root, home, run_b)
    assert code == 1, (data, err)  # the close holds past the loop's replay
    assert data.get("status") == "partial", data
    assert ("the scenario review has no pass on record since the "
            "person's revise") in data.get("error", ""), data
    assert decision_status(root, f"spec@{fsc.CYCLE}") == "revise", data
    closure = closure_read(root, fsc.CYCLE, "spec", "") or {}
    assert closure.get("state") != "closed", closure

    # The removal is the done set's only guard where the scenario loop has
    # been replayed: a run that replays the scenario loop alone leaves the
    # owed-rule inert (`_scenario_record_stands` answers True), and the
    # kept `review` entry must leave by the removal alone — the survey's
    # answer holds no `review` (break row r2-review-leaves-done).
    root2, home2, run_a2, _checked2 = _settled_spec_world(
        tmp_path / "replayed", stage="scenarios")
    key_b2 = spp.caller_key(root2, session="sess-b2-374")
    code, out, err = fsc.real(root2, home2, "survey", "spec", "--json",
                              key=key_b2)
    assert code == 0, (out, err)
    run_b2 = fsc._answer(out)["run_id"]
    _store_scenario_record(root2, run_b2, head_sha(root2), workflow="spec")
    code, data, err = fsc._checkpoint(root2, home2, run_b2)
    assert code == 0, (data, err)
    key_c2 = spp.caller_key(root2, session="sess-c2-374")
    code, out, err = fsc.real(root2, home2, "survey", "spec", "--json",
                              key=key_c2)
    assert code == 0, (out, err)
    third = fsc._answer(out)
    assert "review" not in (third.get("done") or []), third
    assert "scenarios" in (third.get("done") or []), third


def test_a_settled_revise_of_a_stage_before_the_scenarios_keeps_them(
        tmp_path, monkeypatch):
    """World (ORCH-1967, the ruled sentence's): ``spec revise
    stage=contracts`` — a stage the written workflow lists before
    ``scenarios`` (workflows/spec.js's ``STAGES``) — with both loops
    converged: the next survey's answer holds no ``scenarios`` from the old
    scenario verdict, which done.stages itself does not count, and no
    ``review`` either; a run that plays nothing is granted no ``spec`` —
    the checkpoint's decision rows hold no bare ``spec`` row (the frame's
    runless-streak rule answers ``blocked`` there, the answer the same
    world gives with the settlement carried), the ``spec`` decision stays
    the person's revise and the closure is not closed. Red on the round's
    mark (12831dd2): the survey handed ``scenarios``."""
    from vsdd.state.decisions import decision_status, settle_decision

    home = tmp_path
    root = fsc._spec_root(tmp_path)
    answer = fsc._survey(root, home)
    run_a = answer["run_id"]
    fsc._stored(root, tmp_path, run_a, passes=[(1, [])], scenarios=[(1, [])])
    code, data, err = fsc._checkpoint(root, home, run_a)
    assert code == 0, (data, err)
    time.sleep(1.1)
    settle_decision(root, f"spec@{fsc.CYCLE}", "revise",
                    [("stage", "contracts")], "redo the work",
                    "sess-settler-374")
    time.sleep(1.1)
    key_b = spp.caller_key(root, session="sess-b-374")
    code, out, err = fsc.real(root, home, "survey", "spec", "--json",
                              key=key_b)
    assert code == 0, (out, err)
    second = fsc._answer(out)
    done = second.get("done") or []
    assert "scenarios" not in done, second
    assert "review" not in done, second
    run_b = second["run_id"]
    code, data, err = fsc._checkpoint(root, home, run_b)
    assert code == 0, (data, err)
    assert data.get("status") == "blocked", data
    assert "spec" not in [row["id"] for row in data.get("decisions", [])], data
    assert decision_status(root, f"spec@{fsc.CYCLE}") == "revise", data
    from vsdd.state.cycles import closure_read

    closure = closure_read(root, fsc.CYCLE, "spec", "") or {}
    assert closure.get("state") != "closed", closure


def test_a_scenario_loop_record_alone_does_not_open_the_spec_decision(
        tmp_path, monkeypatch):
    """World (ORCH-1968), the ``spec`` frame: a default revise, and a next
    run that stores one scenario-loop record alone (the step's subject
    ``scenarios``) and no record of the frame's own loop — the survey's
    answer holds no ``review`` and the run is granted no ``spec``: the
    checkpoint answers ``partial``, the decision stays the person's revise
    and the closure is not closed. Red on the round's mark (12831dd2): the
    scenario record counted as the frame's review's, the answer held
    ``review`` and the run was granted ``spec`` with the closure closed."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state.cycles import closure_read
    from vsdd.state.decisions import decision_status, settle_decision

    home = tmp_path
    root = fsc._spec_root(tmp_path)
    answer = fsc._survey(root, home)
    run_a = answer["run_id"]
    fsc._stored(root, tmp_path, run_a, passes=[(1, [])], scenarios=[(1, [])])
    code, data, err = fsc._checkpoint(root, home, run_a)
    assert code == 0, (data, err)
    time.sleep(1.1)
    settle_decision(root, f"spec@{fsc.CYCLE}", "revise", [], "redo the work",
                    "sess-settler-374")
    time.sleep(1.1)
    key_b = spp.caller_key(root, session="sess-b-374")
    code, out, err = fsc.real(root, home, "survey", "spec", "--json",
                              key=key_b)
    assert code == 0, (out, err)
    second = fsc._answer(out)
    assert "review" not in (second.get("done") or []), second
    run_b = second["run_id"]
    _store_scenario_record(root, run_b, head_sha(root), workflow="spec")
    code, data, err = fsc._checkpoint(root, home, run_b)
    assert code == 0, (data, err)
    assert data.get("status") == "partial", data
    assert decision_status(root, f"spec@{fsc.CYCLE}") == "revise", data
    closure = closure_read(root, fsc.CYCLE, "spec", "") or {}
    assert closure.get("state") != "closed", closure


def test_a_scenario_loop_record_alone_grants_no_spec_in_the_feature_frame(
        tmp_path, monkeypatch):
    """World (ORCH-1968), the ``feature`` frame: the same world the spec
    test plays, through the feature harness — a default revise, a next run
    that stores one scenario-loop record alone and no record of the frame's
    own loop — and the run is granted no ``spec``: the checkpoint answers
    ``partial``, the decision stays the person's revise and the closure is
    not closed. Red on the round's mark (12831dd2): the answer held
    ``review`` and the run was granted ``spec`` with the closure closed."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state.decisions import decision_status, settle_decision

    root = fbr._project(tmp_path / "proj")
    _passing_gate(monkeypatch)
    key_a = spp.caller_key(root, session="sess-a-374")
    code, first, err = _vsdd(root, "survey", "feature", "--request-uri",
                             spp.encode(fbr.REQUEST_TEXT), key=key_a)
    assert code == 0, _refusal(first, err)
    cyc, run_a = first["cycle"], first["run_id"]
    head = head_sha(root)
    for name in fbr.EVOLVE_STAGES:
        spp.step_record(root, run_a, name, workflow="feature", subject="")
    _store_review_records(root, run_a, head)
    code, checked, err = _vsdd(root, "checkpoint", "feature", "--run", run_a,
                               key=key_a)
    assert code == 0, _refusal(checked, err)
    time.sleep(1.1)
    settle_decision(root, f"spec@{cyc}", "revise", [], "redo the work",
                    "sess-settler-374")
    time.sleep(1.1)
    key_b = spp.caller_key(root, session="sess-b-374")
    code, second, err = _vsdd(root, "survey", "feature", key=key_b)
    assert code == 0, _refusal(second, err)
    run_b = second["run_id"]
    _store_scenario_record(root, run_b, head_sha(root), workflow="feature")
    code, data, err = _vsdd(root, "checkpoint", "feature", "--run", run_b,
                            key=key_b)
    assert code == 0, (data, err)
    assert data.get("status") == "partial", data
    assert decision_status(root, f"spec@{cyc}") == "revise", data
    from vsdd.state.cycles import closure_read

    closure = closure_read(root, cyc, "feature", "") or {}
    assert closure.get("state") != "closed", closure


def _settled_spec_world(tmp_path, *, stage, passes=((1, []),),
                        scenarios=((1, []),), before_settle=None):
    """The spec world of the pass's tests through the real ``bin/vsdd``
    (the submodule's project and records): the first survey, the two
    loops' records stored as the landed module stores them, the first
    checkpoint (its close and its packet), an optional record stored
    before the person's word, the settlement. Answers
    ``(root, home, run_a, checked)``."""
    from vsdd.state.decisions import settle_decision

    home = tmp_path
    root = fsc._spec_root(tmp_path)
    answer = fsc._survey(root, home)
    run_a = answer["run_id"]
    fsc._stored(root, tmp_path, run_a, passes=list(passes),
                scenarios=list(scenarios))
    if before_settle is not None:
        before_settle(root, run_a)
    checked = fsc._checkpoint(root, home, run_a)
    assert checked[0] == 0, (checked[1], checked[2])
    time.sleep(1.1)  # the stamps are whole seconds: the settlement is past
    values = [("stage", stage)] if stage else []
    settle_decision(root, f"spec@{fsc.CYCLE}", "revise", values,
                    "redo the work", "sess-settler-374")
    time.sleep(1.1)  # the next run begins after the settlement
    return root, home, run_a, checked


def _store_own_pass(root, run_id, head) -> None:
    """One pass of the frame's own review loop (step subject ``''``, name
    ``review-adversary-l1-p1``, method ``review-specs``), the shape the
    adversary's review stores."""
    from vsdd.state import steps as steps_store

    coverage = [{"item": item, "state": "checked",
                 "note": "read whole; stands as seeded"}
                for item in (gate_items_of(root, "spec") or [])]
    steps_store.store_step(root, fsc._review(run_id, head, workflow="spec",
                                             pass_=1, findings=[],
                                             coverage=coverage),
                           "vsdd-factory:adversary", head)


def _store_scenario_fix_record(root, run_id, head) -> None:
    """The scenario rewrite the product-owner stores (step subject
    ``scenarios``, name ``fix-scenarios-l1-p1`` — no ``review-`` prefix):
    a record of the scenario loop's work that is no review pass."""
    from vsdd.state import steps as steps_store

    result = {
        "step": {"run": run_id, "workflow": "spec", "name":
                 "fix-scenarios-l1-p1", "subject": "scenarios",
                 "method": "fix-scenarios", "attempt": 1, "loop": 1,
                 "pass": 1},
        "agent_type": "vsdd-factory:product-owner",
        "status": "done", "summary": "", "head": head, "artifacts": [],
        "gates": [], "data": {},
    }
    steps_store.store_step(root, result, "vsdd-factory:product-owner", head)


def test_the_bound_hands_scenarios_past_settlements_that_do_not_name_them(
        tmp_path, monkeypatch):
    """C1-1 (1), the bound's cells: after a default ``spec revise`` (read
    as ``stage=review``) and after ``stage=review`` the survey still hands
    ``scenarios`` — the writing of the hidden scenarios is a stage before
    the review and is not owed again — and with two settlements on the one
    decision (older ``scenarios``, newer review) the second settle replaces
    the first record, so the older ``scenarios`` settlement no longer
    stands and ``scenarios`` stands from the verdict alone. Guards the
    guard ``if stage not in SCENARIOS_REDO`` and the table's membership of
    ``_scenario_stamp`` (break rows r2-scenario-stamp-guard,
    r2-scenarios-redo-widened)."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state.decisions import settle_decision

    for name, stage in (("default", None), ("review", "review")):
        root, home, run_a, _checked = _settled_spec_world(
            tmp_path / name, stage=stage)
        key_b = spp.caller_key(root, session=f"sess-b-{name}")
        code, out, err = fsc.real(root, home, "survey", "spec", "--json",
                                  key=key_b)
        assert code == 0, (out, err)
        second = fsc._answer(out)
        done = second.get("done") or []
        assert "scenarios" in done, (name, second)

    # Two settlements: the older names `scenarios`, the newer the review.
    # Run B replays both loops' reviews and no `scenarios` step of its own,
    # so the survey's `scenarios` can come only from the verdict's overlay.
    root, home, run_a, _checked = _settled_spec_world(
        tmp_path / "two", stage="scenarios")
    key_b = spp.caller_key(root, session="sess-b-two")
    code, out, err = fsc.real(root, home, "survey", "spec", "--json",
                              key=key_b)
    assert code == 0, (out, err)
    run_b = fsc._answer(out)["run_id"]
    _store_own_pass(root, run_b, head_sha(root))
    _store_scenario_record(root, run_b, head_sha(root), workflow="spec")
    code, data, err = fsc._checkpoint(root, home, run_b)
    assert code == 0, (data, err)  # the replay's close reopens the decision
    time.sleep(1.1)  # the second settlement is past
    settle_decision(root, f"spec@{fsc.CYCLE}", "revise", [("stage", "review")],
                    "again", "sess-settler-374")
    time.sleep(1.1)  # the next run begins after the second settlement
    key_c = spp.caller_key(root, session="sess-c-two")
    code, out, err = fsc.real(root, home, "survey", "spec", "--json",
                              key=key_c)
    assert code == 0, (out, err)
    third = fsc._answer(out)
    done = third.get("done") or []
    assert "scenarios" in done, third
    assert "review" not in done, third


def test_scenarios_redo_ties_the_workflow_stages():
    """C1-1 (2), the comment's claim as a test: ``SCENARIOS_REDO`` is the
    written workflow's stages at or before ``scenarios``
    (workflows/spec.js's ``STAGES``); the table is a second home of that
    order and the tie fails when one of the two changes alone (break row
    r2-scenarios-redo-tie)."""
    import re

    from vsdd.state.surveys.row_stages import SCENARIOS_REDO

    text = (fsc.NEXT / "plugins" / "vsdd-factory" / "workflows" /
            "spec.js").read_text(encoding="utf-8")
    match = re.search(r"const STAGES = \[(.*?)\]", text, re.S)
    assert match, "spec.js's STAGES list is gone"
    stages = re.findall(r"'([^']+)'", match.group(1))
    assert "scenarios" in stages, stages
    assert SCENARIOS_REDO == set(stages[:stages.index("scenarios") + 1]), \
        sorted(SCENARIOS_REDO)


def test_an_own_loop_record_alone_keeps_no_scenarios_past_a_scenarios_revise(
        tmp_path, monkeypatch):
    """C1-1 (3), the subject test of ``_scenario_record_stands``: past
    ``spec revise stage=scenarios`` a run that stores a record of the
    frame's own loop alone (step subject ``''``) has not replayed the
    scenario loop — the close holds with the scenario review named and the
    closure open (break row r2-scenario-record-subject)."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state.cycles import closure_read
    from vsdd.state.decisions import decision_status

    root, home, run_a, _checked = _settled_spec_world(tmp_path,
                                                      stage="scenarios")
    key_b = spp.caller_key(root, session="sess-b-374")
    code, out, err = fsc.real(root, home, "survey", "spec", "--json",
                              key=key_b)
    assert code == 0, (out, err)
    run_b = fsc._answer(out)["run_id"]
    _store_own_pass(root, run_b, head_sha(root))
    code, data, err = fsc._checkpoint(root, home, run_b)
    assert code == 1, (data, err)
    assert data.get("status") == "partial", data
    assert [row["id"] for row in data.get("decisions", [])] == [], data
    assert ("the scenario review has no pass on record since the "
            "person's revise") in data.get("error", ""), data
    closure = closure_read(root, fsc.CYCLE, "spec", "") or {}
    assert closure.get("state") != "closed", closure
    assert decision_status(root, f"spec@{fsc.CYCLE}") == "revise", data


def test_a_non_review_named_scenario_record_keeps_no_scenarios(
        tmp_path, monkeypatch):
    """C1-1 (3), the name test of ``_scenario_record_stands``: the
    scenario rewrite's record (step subject ``scenarios``, name
    ``fix-scenarios-l1-p1``, no ``review-`` prefix) is no review pass —
    beside the frame's own loop's pass it leaves the scenario loop
    unreplayed and the close holds with the scenario review named (break
    row r2-scenario-record-name)."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state.cycles import closure_read

    root, home, run_a, _checked = _settled_spec_world(tmp_path,
                                                      stage="scenarios")
    key_b = spp.caller_key(root, session="sess-b-374")
    code, out, err = fsc.real(root, home, "survey", "spec", "--json",
                              key=key_b)
    assert code == 0, (out, err)
    run_b = fsc._answer(out)["run_id"]
    _store_own_pass(root, run_b, head_sha(root))
    _store_scenario_fix_record(root, run_b, head_sha(root))
    code, data, err = fsc._checkpoint(root, home, run_b)
    assert code == 1, (data, err)
    assert data.get("status") == "partial", data
    assert [row["id"] for row in data.get("decisions", [])] == [], data
    assert ("the scenario review has no pass on record since the "
            "person's revise") in data.get("error", ""), data
    closure = closure_read(root, fsc.CYCLE, "spec", "") or {}
    assert closure.get("state") != "closed", closure


def test_a_review_record_of_a_run_before_the_settlement_earns_nothing(
        tmp_path, monkeypatch):
    """C1-1 (4), the start filter of ``_review_stage_played``: a final done
    ``review`` stage record of run A — a run begun before the person's
    settlement — earns the ``review`` nothing; the survey's answer holds
    none (break row r2-review-stage-start)."""
    root, home, run_a, _checked = _settled_spec_world(
        tmp_path, stage="scenarios",
        before_settle=lambda root, run:
        spp.step_record(root, run, "review", workflow="spec", subject=""))
    key_b = spp.caller_key(root, session="sess-b-374")
    code, out, err = fsc.real(root, home, "survey", "spec", "--json",
                              key=key_b)
    assert code == 0, (out, err)
    second = fsc._answer(out)
    assert "review" not in (second.get("done") or []), second
    # The start filter is the keeper's own guard at the function: for a run
    # begun after the settlement the function answers False although a
    # final done `review` stage record of a run begun before the settlement
    # stands (break row r2-review-stage-start).
    from types import SimpleNamespace

    from vsdd.state.surveys import row_stages, tables as _tables

    ctx = SimpleNamespace(root=root, cycle=fsc.CYCLE, subject="",
                          run_id=second.get("run_id", ""),
                          frame=_tables()[0]["spec"])
    assert row_stages._review_stage_played(ctx) is False


def test_a_review_record_of_another_cycle_earns_nothing(
        tmp_path, monkeypatch):
    """C1-1 (4), the cycle filter of ``_review_stage_played``: a final done
    ``review`` stage record of a run of another cycle earns the ``review``
    nothing — the row reads this cycle's runs only (break row
    r2-review-stage-cycle)."""
    from vsdd.state.runs import run_open

    root, home, run_a, _checked = _settled_spec_world(tmp_path,
                                                      stage="scenarios")
    elder = run_open(root, workflow="spec", cycle="spec-elder-9",
                     session="s9", subject="")
    spp.step_record(root, elder["id"], "review", workflow="spec", subject="")
    key_b = spp.caller_key(root, session="sess-b-374")
    code, out, err = fsc.real(root, home, "survey", "spec", "--json",
                              key=key_b)
    assert code == 0, (out, err)
    second = fsc._answer(out)
    assert "review" not in (second.get("done") or []), second
    # The cycle filter is the keeper's own guard at the function: for a run
    # of this cycle begun after the settlement the function answers False
    # although a final done `review` stage record of another cycle's run
    # stands (break row r2-review-stage-cycle).
    from types import SimpleNamespace

    from vsdd.state.surveys import row_stages, tables as _tables

    ctx = SimpleNamespace(root=root, cycle=fsc.CYCLE, subject="",
                          run_id=second.get("run_id", ""),
                          frame=_tables()[0]["spec"])
    assert row_stages._review_stage_played(ctx) is False


def test_the_rows_own_runs_review_record_is_kept(tmp_path):
    """C1-1 (4), the own-run read of ``_review_stage_played``: the row's
    own run — one whose start the start filter skips, a run resumed past
    the person's settlement — keeps the ``review`` its own walk earned:
    the function reads the row's run before the run walk (break row
    r2-review-stage-own-run)."""
    from types import SimpleNamespace

    from vsdd.state.surveys import row_stages, tables as _tables

    root, home, run_a, _checked = _settled_spec_world(
        tmp_path, stage="scenarios",
        before_settle=lambda root, run:
        spp.step_record(root, run, "review", workflow="spec", subject=""))
    ctx = SimpleNamespace(root=root, cycle=fsc.CYCLE, subject="",
                          run_id=run_a, frame=_tables()[0]["spec"])
    assert row_stages._review_stage_played(ctx) is True


def test_review_stage_played_without_a_cycle_answers_true(tmp_path):
    """C1-1 (4): the row asks ``_review_stage_played`` only where a cycle
    and a settlement stand; without a cycle the function answers True —
    the row removes nothing (break row r2-review-stage-no-cycle)."""
    from types import SimpleNamespace

    from vsdd.state.surveys import row_stages, tables as _tables

    ctx = SimpleNamespace(root=tmp_path, cycle="", subject="",
                          run_id="", frame=_tables()[0]["spec"])
    assert row_stages._review_stage_played(ctx) is True


def test_a_scenarios_revise_makes_the_next_run_run_the_scenario_review(
        tmp_path, monkeypatch):
    """C1-2, world (1): both loops converged, ``spec revise
    stage=scenarios``, and a run that plays the frame's own review loop
    alone — the scenario loop's old verdict no longer answers for the
    close: the checkpoint holds (``partial``, no ``spec`` decision, the
    closure open) with ``the scenario review has no pass on record since
    the person's revise`` (break row r2-scenario-close-hold). The bound's
    replay: a later run that replays the scenarios step and both loops
    opens the ``spec`` decision once."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state.cycles import closure_read
    from vsdd.state.decisions import decision_status

    root, home, run_a, _checked = _settled_spec_world(tmp_path,
                                                      stage="scenarios")
    key_b = spp.caller_key(root, session="sess-b-374")
    code, out, err = fsc.real(root, home, "survey", "spec", "--json",
                              key=key_b)
    assert code == 0, (out, err)
    run_b = fsc._answer(out)["run_id"]
    _store_own_pass(root, run_b, head_sha(root))
    code, data, err = fsc._checkpoint(root, home, run_b)
    assert code == 1, (data, err)
    assert data.get("status") == "partial", data
    assert [row["id"] for row in data.get("decisions", [])] == [], data
    assert ("the scenario review has no pass on record since the "
            "person's revise") in data.get("error", ""), data
    closure = closure_read(root, fsc.CYCLE, "spec", "") or {}
    assert closure.get("state") != "closed", closure
    assert decision_status(root, f"spec@{fsc.CYCLE}") == "revise", data

    key_c = spp.caller_key(root, session="sess-c-374")
    code, out, err = fsc.real(root, home, "survey", "spec", "--json",
                              key=key_c)
    assert code == 0, (out, err)
    run_c = fsc._answer(out)["run_id"]
    _store_own_pass(root, run_c, head_sha(root))
    _store_scenario_record(root, run_c, head_sha(root), workflow="spec")
    spp.step_record(root, run_c, "scenarios", workflow="spec", subject="")
    code, data, err = fsc._checkpoint(root, home, run_c)
    assert code == 0, (data, err)
    assert [row["id"] for row in data.get("decisions", [])] == ["spec"], data


def test_a_failed_scenario_review_since_the_revise_holds_the_close(
        tmp_path, monkeypatch):
    """C1-2, world (2): the run replays the scenarios step and the frame's
    own review loop, and its scenario reviewer stores nothing, under
    ``--outcome failed`` — the close holds (status ``failed``, no ``spec``
    decision, the closure open) with the scenario review named (break row
    r2-scenario-close-hold)."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state.cycles import closure_read

    root, home, run_a, _checked = _settled_spec_world(tmp_path,
                                                      stage="scenarios")
    key_b = spp.caller_key(root, session="sess-b-374")
    code, out, err = fsc.real(root, home, "survey", "spec", "--json",
                              key=key_b)
    assert code == 0, (out, err)
    run_b = fsc._answer(out)["run_id"]
    _store_own_pass(root, run_b, head_sha(root))
    spp.step_record(root, run_b, "scenarios", workflow="spec", subject="")
    code, data, err = fsc._checkpoint(root, home, run_b, "--outcome", "failed")
    assert code == 1, (data, err)
    assert data.get("status") == "failed", data
    assert [row["id"] for row in data.get("decisions", [])] == [], data
    assert ("the scenario review has no pass on record since the "
            "person's revise") in data.get("error", ""), data
    closure = closure_read(root, fsc.CYCLE, "spec", "") or {}
    assert closure.get("state") != "closed", closure


def test_the_cap_road_stays_open_past_a_default_revise(tmp_path, monkeypatch):
    """ORCH-1968's cap world, the stop's answer: the frame's own loop at
    its cap (three passes, one finding open), the scenario loop converged,
    the person settles a default revise. Run B spends the granted pass at
    the checks (its survey answers ``rounds_used`` 2) and is checkpointed
    partial; run C's survey answers 3 — the script plays no pass of a loop
    at its cap and goes on to the scenario loop, whose record is the
    standing the review rests on (``_own_loop_at_cap``, break row
    r2-cap-road): the checkpoint answers ``needs_human``, the ``spec``
    decision opens, the closure closes and the packet names the cap, as it
    does with no settlement standing. Red on the round's mark (5a2c11b0):
    the nothing-playing run was answered ``partial`` with the decision
    left at the revise, and the cycle never reached the person."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state.cycles import closure_read
    from vsdd.state.decisions import decision_status

    finding = fsc._finding(fsc.ITER, fsc.ITER_TITLE)
    root, home, run_a, checked = _settled_spec_world(
        tmp_path, stage=None,
        passes=((1, [finding]), (2, [finding]), (3, [finding])),
        scenarios=((1, []),))
    assert checked[1].get("status") == "needs_human", checked[1]
    packet = (root / ".factory" / "cycles" / fsc.CYCLE / "decisions"
              / "spec.md").read_text(encoding="utf-8")
    assert packet.splitlines()[2] == ("the specification's review stopped at "
                                      "its cap with 1 finding open"), packet

    key_b = spp.caller_key(root, session="sess-b-374")
    code, out, err = fsc.real(root, home, "survey", "spec", "--json",
                              key=key_b)
    assert code == 0, (out, err)
    second = fsc._answer(out)
    assert second.get("rounds_used") == 2, second
    run_b = second["run_id"]
    spp.step_record(root, run_b, "checks", workflow="spec", subject="")
    code, data, err = fsc._checkpoint(root, home, run_b)
    assert code == 0, (data, err)  # a partial with no hold answers ok, exit 0
    assert data.get("status") == "partial", data
    assert decision_status(root, f"spec@{fsc.CYCLE}") == "revise", data
    from vsdd.state.cycles import closure_read as _closure_read

    closure = _closure_read(root, fsc.CYCLE, "spec", "") or {}
    assert closure.get("state") != "closed", closure

    key_c = spp.caller_key(root, session="sess-c-374")
    code, out, err = fsc.real(root, home, "survey", "spec", "--json",
                              key=key_c)
    assert code == 0, (out, err)
    third = fsc._answer(out)
    assert third.get("rounds_used") == 3, third
    run_c = third["run_id"]
    _store_scenario_record(root, run_c, head_sha(root), workflow="spec")
    code, data, err = fsc._checkpoint(root, home, run_c)
    assert code == 0, (data, err)
    assert data.get("status") == "needs_human", data
    assert [row["id"] for row in data.get("decisions", [])] == ["spec"], data
    closure = closure_read(root, fsc.CYCLE, "spec", "") or {}
    assert closure.get("state") == "closed", closure
    packet = (root / ".factory" / "cycles" / fsc.CYCLE / "decisions"
              / "spec.md").read_text(encoding="utf-8")
    assert "stopped at its cap with 1 finding open" in packet, packet


def _script_what(root, survey) -> list:
    """What a survey's answer leaves the written spec workflow to play, in
    its order: a stage's step record where the stage is not done, the
    checks, and inside the review block the frame's own pass (where the
    loop is under its cap) and then the scenario loop's pass."""
    from vsdd.state import verdicts

    done = survey.get("done") or []
    what = [name for name in ("contracts", "architecture", "scenarios")
            if name not in done]
    if "checks" not in done or "review" not in done:
        what.append("checks")
    if "review" not in done:
        used = survey.get("rounds_used")
        cap = verdicts.cap_of(root, "spec")
        if not isinstance(used, int) or used < cap:
            what.append("own")
        what.append("scen")
    return what


def _store_plan(root, run_id, what) -> None:
    """Store the named records for the run; `own` is a pass of the frame's
    own review loop, `scen` the scenario loop's pass, the rest step
    records of the named stage."""
    from vsdd.hooks.gitfs import head_sha

    head = head_sha(root)
    for one in what:
        if one == "own":
            _store_own_pass(root, run_id, head)
        elif one == "scen":
            _store_scenario_record(root, run_id, head, workflow="spec")
        else:
            spp.step_record(root, run_id, one, workflow="spec", subject="")


def _survey_run(root, home, session) -> tuple:
    """One survey of the spec frame through the real ``bin/vsdd``; answers
    ``(code, run_id, answer, out, err)``."""
    key = spp.caller_key(root, session=session)
    code, out, err = fsc.real(root, home, "survey", "spec", "--json", key=key)
    assert code == 0, (out, err)
    answer = fsc._answer(out)
    return code, answer.get("run_id", ""), answer, out, err


def test_the_surveys_done_set_follows_the_close_past_a_scenarios_revise(
        tmp_path, monkeypatch):
    """C1-2's survey half, the ruled third pass's (T1)(ii): past ``spec
    revise stage=scenarios`` and a run that plays the frame's own pass
    alone, the next survey's answer holds neither ``review`` nor
    ``scenarios`` — the done set follows the close, so the hold's remedy
    happens: a script-like run enters the review block, replays the
    scenario loop, and its checkpoint opens the ``spec`` decision once
    with ``blocked.spec`` never opened (break row r2-review-follows-close;
    red on `since`: the survey handed ``review`` and the script-like run
    played no review block)."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state.cycles import closure_read
    from vsdd.state.decisions import decision_status

    root, home, run_a, _checked = _settled_spec_world(tmp_path,
                                                      stage="scenarios")
    _code, run_b, _answer, _out, _err = _survey_run(root, home, "sess-b-374")
    _store_own_pass(root, run_b, head_sha(root))
    code, data, err = fsc._checkpoint(root, home, run_b)
    assert code == 1, (data, err)
    assert data.get("status") == "partial", data
    assert [row["id"] for row in data.get("decisions", [])] == [], data
    assert ("the scenario review has no pass on record since the "
            "person's revise") in data.get("error", ""), data

    _code, _run_c, answer_c, _out, _err = _survey_run(root, home,
                                                      "sess-c-374")
    done = answer_c.get("done") or []
    assert "review" not in done, answer_c
    assert "scenarios" not in done, answer_c
    _store_plan(root, _run_c, _script_what(root, answer_c))
    code, data, err = fsc._checkpoint(root, home, _run_c)
    assert code == 0, (data, err)
    assert [row["id"] for row in data.get("decisions", [])] == ["spec"], data
    closure = closure_read(root, fsc.CYCLE, "spec", "") or {}
    assert decision_status(root, f"spec@{fsc.CYCLE}") == "open", data
    # No blocked decision was opened at all: the road is cured. Asserted
    # over the decisions the store holds — the former try/except could
    # never fail (AssertionError is an Exception, and decision_status
    # raises StoreRefused where none opened).
    assert "blocked.spec.md" not in fsc._decision_files(root), \
        fsc._decision_files(root)
    assert closure.get("state") == "closed", closure


@pytest.mark.parametrize("outcome", ["failed", "default"])
def test_a_direct_behind_the_hold_keeps_the_scenario_loop_owed(
        tmp_path, outcome):
    """ORCH-2104, the ruled third pass's (T1)(i): past ``spec revise
    stage=scenarios`` and a run that leaves the scenario loop unplayed,
    the stuck rule opens ``blocked.spec``; the person settles it
    ``direct`` with no values — and the run behind the direct, the checks
    and the frame's own pass alone, is still held with the scenario
    review named: no ``spec`` decision, the closure open, for a run
    checkpointed ``failed`` and for one that is not (break row
    r2-scenario-stamp-newest-naming; red on `since`: the direct lifted the
    owing and the run was answered ``needs_human`` with ``spec`` open over
    scenarios no review read). A script-like run behind it opens the
    ``spec`` decision once."""
    import time

    from vsdd.hooks.gitfs import head_sha
    from vsdd.state.cycles import closure_read
    from vsdd.state.decisions import (decision_status, settle_decision)

    root, home, run_a, _checked = _settled_spec_world(tmp_path,
                                                      stage="scenarios")
    _code, run_b, _answer, _out, _err = _survey_run(root, home, "sess-b-374")
    spp.step_record(root, run_b, "scenarios", workflow="spec", subject="")
    _store_own_pass(root, run_b, head_sha(root))
    code, data, err = fsc._checkpoint(root, home, run_b, "--outcome", "failed")
    assert code == 1, (data, err)
    assert data.get("status") == "failed", data
    assert [row["id"] for row in data.get("decisions", [])] == [], data

    # script-less runs until the stuck rule opens blocked.spec:
    opened = []
    for index in range(4):
        _code, run_x, _answer, _out, _err = _survey_run(
            root, home, f"sess-x{index}-374")
        code, data, err = fsc._checkpoint(root, home, run_x)
        opened = [row["id"] for row in data.get("decisions", [])]
        if opened == ["blocked.spec"]:
            break
        assert opened == [], (data, err)
        time.sleep(1.1)
    assert opened == ["blocked.spec"], opened
    time.sleep(1.1)
    settle_decision(root, f"blocked.spec@{fsc.CYCLE}", "direct", [], "go on",
                    "sess-settler-374")
    time.sleep(1.1)

    _code, run_e, _answer, _out, _err = _survey_run(root, home, "sess-e-374")
    spp.step_record(root, run_e, "checks", workflow="spec", subject="")
    _store_own_pass(root, run_e, head_sha(root))
    extra = ("--outcome", "failed") if outcome == "failed" else ()
    code, data, err = fsc._checkpoint(root, home, run_e, *extra)
    assert code == 1, (data, err)
    assert data.get("status") == ("failed" if outcome == "failed"
                                  else "partial"), data
    assert [row["id"] for row in data.get("decisions", [])] == [], data
    assert ("the scenario review has no pass on record since the "
            "person's revise") in data.get("error", ""), data
    closure = closure_read(root, fsc.CYCLE, "spec", "") or {}
    assert closure.get("state") != "closed", closure
    assert decision_status(root, f"spec@{fsc.CYCLE}") == "revise", data

    _code, run_f, answer_f, _out, _err = _survey_run(root, home,
                                                     "sess-f-374")
    _store_plan(root, run_f, _script_what(root, answer_f))
    code, data, err = fsc._checkpoint(root, home, run_f)
    assert code == 0, (data, err)
    assert [row["id"] for row in data.get("decisions", [])] == ["spec"], data


def test_the_capped_exception_needs_a_scenario_record(tmp_path):
    """C2-1 (1), the cap exception's record condition: the frame's own loop
    at its cap (three passes, one finding open), a default revise, run B
    the checks alone and run C that stores nothing — run C's survey hands
    no ``review`` and its checkpoint answers ``partial`` with no ``spec``
    decision and the closure open (break row r2-cap-needs-scenario-record;
    under the break the survey hands ``review`` and the run that played
    nothing is granted ``spec``)."""
    from vsdd.state.cycles import closure_read
    from vsdd.state.decisions import decision_status

    finding = fsc._finding(fsc.ITER, fsc.ITER_TITLE)
    root, home, run_a, _checked = _settled_spec_world(
        tmp_path, stage=None,
        passes=((1, [finding]), (2, [finding]), (3, [finding])),
        scenarios=((1, []),))
    _code, run_b, answer_b, _out, _err = _survey_run(root, home, "sess-b-374")
    assert answer_b.get("rounds_used") == 2, answer_b
    spp.step_record(root, run_b, "checks", workflow="spec", subject="")
    code, data, err = fsc._checkpoint(root, home, run_b)
    assert code == 0, (data, err)
    assert data.get("status") == "partial", data

    _code, run_c, answer_c, _out, _err = _survey_run(root, home, "sess-c-374")
    assert answer_c.get("rounds_used") == 3, answer_c
    assert "review" not in (answer_c.get("done") or []), answer_c
    code, data, err = fsc._checkpoint(root, home, run_c)
    assert data.get("status") == "partial", data
    assert [row["id"] for row in data.get("decisions", [])] == [], data
    assert decision_status(root, f"spec@{fsc.CYCLE}") == "revise", data
    closure = closure_read(root, fsc.CYCLE, "spec", "") or {}
    assert closure.get("state") != "closed", closure


def test_the_capped_exception_waits_for_the_grant_to_be_spent(tmp_path):
    """C2-1 (2), the cap exception's grant condition: the frame's own loop
    at its cap (three passes, one finding open), a default revise, and the
    grant's first run B holding one scenario-loop record alone — the
    checkpoint answers ``partial`` with no ``spec`` decision and the
    closure open (break row r2-cap-grant-spent; under the break the run is
    granted ``spec``)."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state.cycles import closure_read
    from vsdd.state.decisions import decision_status

    finding = fsc._finding(fsc.ITER, fsc.ITER_TITLE)
    root, home, run_a, _checked = _settled_spec_world(
        tmp_path, stage=None,
        passes=((1, [finding]), (2, [finding]), (3, [finding])),
        scenarios=((1, []),))
    _code, run_b, _answer, _out, _err = _survey_run(root, home, "sess-b-374")
    _store_scenario_record(root, run_b, head_sha(root), workflow="spec")
    code, data, err = fsc._checkpoint(root, home, run_b)
    assert code == 0, (data, err)  # a partial with no hold answers ok, exit 0
    assert data.get("status") == "partial", data
    assert [row["id"] for row in data.get("decisions", [])] == [], data
    assert decision_status(root, f"spec@{fsc.CYCLE}") == "revise", data
    closure = closure_read(root, fsc.CYCLE, "spec", "") or {}
    assert closure.get("state") != "closed", closure


def test_the_capped_exception_counts_the_cap(tmp_path):
    """C2-1 (3), the cap exception's count: the frame's own loop converged
    at one pass, a default revise, run B the checks alone (spending the
    grant) and run C holding one scenario-loop record alone — the
    checkpoint answers ``partial`` with no ``spec`` decision and the
    closure open (break row r2-cap-count; under the break run C is granted
    ``spec``)."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state.cycles import closure_read
    from vsdd.state.decisions import decision_status

    root, home, run_a, _checked = _settled_spec_world(
        tmp_path, stage=None, passes=((1, []),), scenarios=((1, []),))
    _code, run_b, _answer, _out, _err = _survey_run(root, home, "sess-b-374")
    spp.step_record(root, run_b, "checks", workflow="spec", subject="")
    code, data, err = fsc._checkpoint(root, home, run_b)
    assert code == 0, (data, err)
    assert data.get("status") == "partial", data

    _code, run_c, _answer, _out, _err = _survey_run(root, home, "sess-c-374")
    _store_scenario_record(root, run_c, head_sha(root), workflow="spec")
    code, data, err = fsc._checkpoint(root, home, run_c)
    assert data.get("status") == "partial", data
    assert [row["id"] for row in data.get("decisions", [])] == [], data
    assert decision_status(root, f"spec@{fsc.CYCLE}") == "revise", data
    closure = closure_read(root, fsc.CYCLE, "spec", "") or {}
    assert closure.get("state") != "closed", closure


def test_the_survey_keeps_the_close_half_where_the_loop_is_not_owed(
        tmp_path, monkeypatch):
    """r3-C1-2 (1), the ``_loop_owed`` condition of ``_scenario_close_owed``:
    past ``spec revise stage=scenarios`` and a run that stores the frame's
    own pass alone, in the world of
    test_no_scenario_pass_and_no_hidden_scenario_closes_as_today — the own
    loop converged, no scenario pass and no hidden scenario — the next
    survey keeps ``review`` in the done set, because the close is as
    ``_other_loop_holds`` answers it and no loop is owed its end. The
    survey's half equals the close's half (break row r3-close-owed-loop-
    owed: with the condition gone the survey strips the ``review`` the
    close does not owe)."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state.locks import lock_release

    root, home, run_a, _checked = _settled_spec_world(
        tmp_path, stage="scenarios", scenarios=())
    _code, run_b, _answer, _out, _err = _survey_run(root, home, "sess-b-374")
    _store_own_pass(root, run_b, head_sha(root))
    # The run ends without a checkpoint — the session's own lock release
    # (topics/run-lock.md) — so its records lend (WR-wf-maintain-C2-1) and
    # the next survey answers in the cycle.
    lock_release(root, session="sess-b-374")

    _code, _run_c, answer_c, _out, _err = _survey_run(root, home, "sess-c-374")
    assert answer_c.get("ok") is True, answer_c
    assert answer_c.get("cycle") == fsc.CYCLE, answer_c
    done = answer_c.get("done") or []
    assert "review" in done, answer_c
    assert "scenarios" not in done, answer_c


def test_two_settlements_name_through_the_units_own_decision(tmp_path):
    """r3-C1-2 (2): a second settlement that names the scenarios loop can
    ride the unit's own ``spec`` decision alone — ``settle_decision`` gives
    no other decision of the unit a naming ``stage`` key (the blocked
    decision's ``direct`` refuses one) and that decision's second settle
    replaces its record — and past it a scenario-loop record of a run
    between the two settlements stands for the older word alone: the
    survey hands no ``scenarios``, and a run that plays the checks and the
    frame's own pass is held with the scenario review named."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state.cycles import closure_read
    from vsdd.state.decisions import decision_status, settle_decision
    from vsdd.state.store import StoreRefused
    from vsdd.state.surveys.packet import open_unit_decision

    root, home, run_a, _checked = _settled_spec_world(
        tmp_path, stage="scenarios", scenarios=((1, []),))
    _code, run_b, _answer, _out, _err = _survey_run(root, home, "sess-b-374")
    _store_scenario_record(root, run_b, head_sha(root), workflow="spec")
    _store_own_pass(root, run_b, head_sha(root))
    # the replay's close reopens the decision: the second settle can stand
    code, data, err = fsc._checkpoint(root, home, run_b)
    assert code == 0, (data, err)
    assert [row["id"] for row in data.get("decisions", [])] == ["spec"], data

    # the blocked decision, opened as the reviewer's road, carries no
    # naming key: settle_decision refuses the stage on its direct
    open_unit_decision(root, cycle=fsc.CYCLE, kind="blocked", unit="spec",
                       detail={"summary": "the scenario reviewer could not "
                                          "read the holdout",
                               "reason": "reviewer"},
                       run=run_b)
    try:
        settle_decision(root, f"blocked.spec@{fsc.CYCLE}", "direct",
                        [("stage", "contracts")], "contracts",
                        "sess-settler-374")
        refused = False
    except StoreRefused as exc:
        refused = True
        assert "'stage' is not a key of direct" in str(exc), exc
    assert refused, "the blocked direct carried a naming stage after all"
    settle_decision(root, f"blocked.spec@{fsc.CYCLE}", "direct", [], "go on",
                    "sess-settler-374")

    # the second naming settlement, the one road the store gives
    import time

    time.sleep(1.1)  # the stamps are whole seconds
    settle_decision(root, f"spec@{fsc.CYCLE}", "revise", [("stage", "contracts")],
                    "contracts next", "sess-settler-374")
    time.sleep(1.1)  # the next run begins after the second settlement

    _code, _run_c, answer_c, _out, _err = _survey_run(root, home, "sess-c-374")
    done = answer_c.get("done") or []
    assert answer_c.get("ok") is True, answer_c
    assert "scenarios" not in done, answer_c
    # the run's own checkpoint ends it, so the next survey takes the lock
    code, data, err = fsc._checkpoint(root, home, _run_c)
    assert data.get("status") == "partial", data

    _code, run_d, _answer, _out, _err = _survey_run(root, home, "sess-d-374")
    spp.step_record(root, run_d, "checks", workflow="spec", subject="")
    _store_own_pass(root, run_d, head_sha(root))
    code, data, err = fsc._checkpoint(root, home, run_d)
    assert code == 1, (data, err)
    assert data.get("status") == "partial", data
    assert [row["id"] for row in data.get("decisions", [])] == [], data
    assert ("the scenario review has no pass on record since the "
            "person's revise") in data.get("error", ""), data
    assert decision_status(root, f"spec@{fsc.CYCLE}") == "revise", data
    closure = closure_read(root, fsc.CYCLE, "spec", "") or {}
    assert closure.get("state") != "closed", closure


def test_the_stamp_among_naming_settlements_reads_the_newest(tmp_path):
    """r3-C1-2 (2), the stamp's own order over the records it reads: two
    naming settlements of the unit on two of its decisions — the second
    stood through the store's own record writer, the only home a naming
    settlement on another decision has (``settle_decision`` refuses it,
    test_two_settlements_name_through_the_units_own_decision) — and the
    stamp answers the NEWER one, so a scenario-loop record of a run
    between the two settlements stands for the older word alone and the
    survey's done set holds no ``scenarios`` (break row r3-stamp-newest:
    with the oldest naming settlement chosen, the run between stands for
    the newer word and ``scenarios`` is handed)."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state.decisions import RECORD_CAP, decision_read, settle_decision
    from vsdd.state.store import write_record
    from vsdd.state.surveys import Ctx, tables
    from vsdd.state.surveys.packet import open_unit_decision
    from vsdd.state.surveys.row_stages import _scenario_stamp, _stages_row

    root, home, run_a, _checked = _settled_spec_world(
        tmp_path, stage="scenarios", scenarios=((1, []),))
    _code, run_b, _answer, _out, _err = _survey_run(root, home, "sess-b-374")
    _store_scenario_record(root, run_b, head_sha(root), workflow="spec")

    # The stamps are whole seconds: the blocked decision is settled in a
    # later second than run B began, so that run B stands between the two
    # settlements and never at the second one, where its record would
    # stand for the newer word too (co-final-product-374-r3-C1-2, part 2).
    time.sleep(1.1)
    open_unit_decision(root, cycle=fsc.CYCLE, kind="blocked", unit="spec",
                       detail={"summary": "the scenario reviewer could not "
                                          "read the holdout",
                               "reason": "reviewer"},
                       run=run_b)
    settle_decision(root, f"blocked.spec@{fsc.CYCLE}", "direct", [], "go on",
                    "sess-settler-374")
    # The naming settlement the store refuses the blocked decision's kind,
    # stood through the same record writer settle_decision writes with.
    record = decision_read(root, f"blocked.spec@{fsc.CYCLE}")
    assert record.get("choice") == "direct", record
    settled = str(record.get("settled", "") or "")
    record["values"] = {"stage": "contracts"}
    write_record(root / ".factory" / "cycles" / fsc.CYCLE / "decisions"
                 / "blocked.spec.json", record, cap=RECORD_CAP,
                 schema="decision-record")

    ctx = Ctx(root=root, frame=tables()[0]["spec"], cycle=fsc.CYCLE,
              subject="", run_id=run_b)
    ctx.measured = {"done": []}
    _stages_row(ctx)
    assert _scenario_stamp(ctx) == settled, (ctx.measured, settled)
    assert "scenarios" not in ctx.measured["done"], ctx.measured


def test_the_close_owed_fault_is_named_once(tmp_path, monkeypatch):
    """r3-C1-3 (2): the asks ``_scenario_close_owed`` makes beside the
    closes loop name a fault of the item read once — where the loop's
    items cannot be read, the row's errors hold the fault line once, not
    the closes loop's and the helper's twice."""
    from vsdd.gates import gate_spec
    from vsdd.state.surveys import Ctx, tables
    from vsdd.state.surveys.row_stages import _stages_row

    root, home, run_a, _checked = _settled_spec_world(
        tmp_path, stage="scenarios", scenarios=())
    monkeypatch.setattr(gate_spec, "items", lambda *a, **k: None)
    ctx = Ctx(root=root, frame=tables()[0]["spec"], cycle=fsc.CYCLE,
              subject="", run_id=run_a)
    ctx.measured = {"done": []}
    _stages_row(ctx)
    line = ("the scenarios items cannot be read: the scenarios review is "
            "owed its end")
    assert ctx.errors.count(line) == 1, ctx.errors
