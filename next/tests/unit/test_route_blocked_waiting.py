"""ORCH-165: the route never names a workflow whose survey refuses the
state for a waiting decision. Before any row answers a workflow, a decision
that makes that workflow's survey wait — the shared search
``surveys.steps.waiting_decision`` (the frame's own decision kind, then
``spec-gap``, ``blocked`` and ``finding`` on the unit), in the standing
cycle as in an open one — answers kind ``human`` with the reason ``the
decisions: <ids>`` and the ids in ``args.decisions``, as the standing
``spec`` row does; and the survey's refusal for a waiting decision lists
the decision in the answer's ``decisions``.

Measured on the base 90e5d148, 2026-12-03 (the fork, in process): with
``blocked.ingest`` open in the standing cycle the route answered
``ingest``, whose survey exited 1 with the waits sentence and an empty
``decisions`` list, so everything that follows ``next`` went round.

fix-route-blocked-C1-1 adds the maintain resolution (an open maintenance
cycle where one is open, else the standing cycle — the maintain survey's
request step's own) and the two-sided walk over the states of the four
sources ruling (g) names. Measured on the base d1413e4a, 2026-12-06: with
``blocked.maintain`` open in the maintenance cycle the route answered
``{kind: workflow, command: maintain}`` while ``vsdd survey maintain
--json`` exited 1 with ``maintain waits on decision blocked.maintain``.

The break table is next/tests/unit/route_blocked_breaks.json.
"""

from __future__ import annotations

import io
import json
from pathlib import Path

from . import survey_build_project as sbp
from . import survey_plan_project as spp
from . import story_progress
from . import wf_maintain_project as wmp
from .state_fixtures import CYCLE, caller_marker
from .story_ready import make_project as make_story_project
from .test_route_revise_std import (
    _brownfield_revise,
    _close_feature,
    _greenfield,
    _open_spec,
    _settle,
    _state_revise,
)
from .test_route_row12_fast import _closed_state, _feature_cycle

from vsdd.state.cycles import STANDING, closure_update, cycle_read, cycle_write
from vsdd.state.decisions import decision_open, settle_decision
from vsdd.state.route import next_step
from vsdd.state.runs import runs_list

WAITING = ("waits on decision")
INGEST = {"kind": "workflow", "command": "ingest", "args": {}}
SPEC = {"kind": "workflow", "command": "spec", "args": {}}
FEATURE = {"kind": "workflow", "command": "feature", "args": {}}
VERBATIM = ("ingest waits on decision blocked.ingest: `vsdd decide "
            "blocked.ingest <choice> [key=value ...] [-- note]`; the "
            "packet is ")


def _open(root, ident: str, *, cycle: str = STANDING, kind: str = "blocked"):
    """One open decision whose id is ``<kind>.<ident>``: the packet and the
    reason the decide command demands (a blocked decision carries one of
    the four)."""
    decision_open(root, cycle=cycle, kind=kind, subject=ident,
                  reason="environment", packet="# the packet\n")


# ----------------------------------------------------------------- states ---
# The states the entry measured, one project of its own each.


def state_a(tmp_path):
    """A: a project with code, no baseline and no brief: the route answers
    ingest and the survey is ok (measured: base and tree agree)."""
    return spp.make(tmp_path, brief=False, with_cycle=False)


def state_b(tmp_path):
    """B: the same with blocked.ingest open in the standing cycle."""
    root = state_a(tmp_path)
    _open(root, "ingest")
    return root


def state_c(tmp_path):
    """C: the decision settled: the route answers ingest and the survey is
    ok true, with the settled decision listed."""
    root = state_a(tmp_path)
    _open(root, "ingest")
    settle_decision(root, "blocked.ingest@_standing", "retry", [],
                    "the environment is supplied", "sess-blocked")
    return root


# ------------------------------------------------------------ (a) and (d) ---


def test_a_blocked_ingest_holds_the_route(tmp_path):
    """(a) With blocked.ingest open in the standing cycle the route answers
    human with the id, not the workflow ingest (red on the base: ingest,
    whose survey refuses the state)."""
    root = state_b(tmp_path / "b")
    answer = next_step(root)
    assert answer == {"kind": "human", "command": "",
                      "args": {"reason": "the decisions: blocked.ingest",
                               "decisions": ["blocked.ingest"]}}, answer


def test_d_spec_gap_ingest_holds_the_route(tmp_path):
    """(d) The same hold for spec-gap.ingest in the standing cycle."""
    root = state_a(tmp_path / "d")
    _open(root, "ingest", kind="spec-gap")
    answer = next_step(root)
    assert answer == {"kind": "human", "command": "",
                      "args": {"reason": "the decisions: spec-gap.ingest",
                               "decisions": ["spec-gap.ingest"]}}, answer


def test_f_finding_ingest_holds_the_route(tmp_path):
    """(f) The survey's whole list waits the route: a ``finding.ingest``
    decision in the standing cycle holds it too (the rule is the survey's
    whole search, the frame's own kind and spec-gap, blocked and finding)."""
    root = state_a(tmp_path / "f")
    _open(root, "ingest", kind="finding")
    answer = next_step(root)
    assert answer == {"kind": "human", "command": "",
                      "args": {"reason": "the decisions: finding.ingest",
                               "decisions": ["finding.ingest"]}}, answer


# ------------------------------------------------------------------- (b) ---


def test_b_through_the_real_commands(tmp_path):
    """(b) On state B through the real commands: ``vsdd status --json``
    names the human answer, and ``vsdd survey ingest --json`` exits 1 with
    its sentence unchanged, the decision now in ``decisions``, and the same
    human answer as its ``next`` (red on the base twice: ``decisions`` was
    empty and ``next`` named the workflow)."""
    root = state_b(tmp_path / "status")
    marker = caller_marker(root, "sess-blocked")
    code, data, err = _cli(root, "status", "--json", marker=marker)
    assert code == 0, err
    held = {"kind": "human", "command": "",
            "args": {"reason": "the decisions: blocked.ingest",
                     "decisions": ["blocked.ingest"]}}
    assert data["next"] == held, data.get("next")
    twin = state_b(tmp_path / "survey")
    code, data, err = _cli(twin, "survey", "ingest", "--json",
                           marker=caller_marker(twin, "sess-blocked"))
    assert code == 1, (data, err)
    assert data["ok"] is False, data
    error = data["error"] or ""
    assert error.startswith(VERBATIM), error
    assert data["decisions"] == ["blocked.ingest"], data
    assert data["next"] == held, data.get("next")


# ------------------------------------------------------------------- (c) ---


def test_c_settled_retry_answers_ingest(tmp_path):
    """(c) Settled, the hold lifts: the route answers ingest again and the
    survey is ok true with the settled decision listed (green on the base:
    the state was right there)."""
    root = state_c(tmp_path / "c")
    assert next_step(root) == INGEST, root
    twin = state_c(tmp_path / "c-survey")
    code, data, err = _cli(twin, "survey", "ingest", "--json",
                           marker=caller_marker(twin, "sess-blocked"))
    assert code == 0, (data, err)
    assert data["ok"] is True, data
    assert data["decisions"] == ["blocked.ingest"], data


# ------------------------------------------------------------------- (e) ---


def test_e_open_cycle_blocked_spec(tmp_path):
    """(e) The same defect in an open cycle: the brief approved, the
    product cycle open, blocked.spec open in it — the route answers human
    with the id, and the survey's refusal lists it (red on the base: the
    workflow spec and an empty list)."""
    def build(tmp):
        root = spp.make(tmp, brief=False)
        spp.approve_brief(root)
        _open(root, "spec", cycle=CYCLE)
        return root

    root = build(tmp_path / "e")
    held = {"kind": "human", "command": "",
            "args": {"reason": "the decisions: blocked.spec",
                     "decisions": ["blocked.spec"]}}
    assert next_step(root) == held, root
    twin = build(tmp_path / "e-survey")
    code, data, err = _cli(twin, "survey", "spec", "--json",
                           marker=caller_marker(twin, "sess-blocked"))
    assert code == 1, (data, err)
    error = data["error"] or ""
    assert error.startswith("spec waits on decision blocked.spec: "), error
    assert data["decisions"] == ["blocked.spec"], data
    assert data["next"] == held, data.get("next")


# ------------------------------------------------------------------- (g) ---
# The differential: over the states the family's builders make, each in a
# project of its own, where the route answers a workflow the survey it
# names does not answer "waits on decision". A state whose survey refuses
# for another reason is not repaired here; what is found is named in the
# round's return for the orchestrating session.


def _survey_refusal(tmp_path, build, workflow: str) -> tuple:
    """The survey's answer on the state, built twice (an ok survey holds
    the run lock), the cycle the survey's own resolution reads and the
    ``--cycle`` arguments the answer carries. fix-route-blocked-C1-1 (a):
    the survey is of the command the route ANSWERED — asserted against the
    workflow the row names, no longer the label's word — with ``--cycle``
    when the answer carries one. ``(0, {}, "", ())`` when the route answers
    no workflow."""
    root = build(tmp_path / "route")
    answer = next_step(root)
    if answer.get("kind") != "workflow":
        return 0, {}, "", ()
    command = str(answer["command"])
    assert command == workflow, (command, workflow)
    cycle_arg = str((answer.get("args") or {}).get("cycle", "") or "")
    extra = ("--cycle", cycle_arg) if cycle_arg else ()
    twin = build(tmp_path / "survey")
    code, data, err = _cli(twin, "survey", command, *extra, "--json",
                           marker=caller_marker(twin, "sess-blocked"))
    cycle_seen = cycle_arg
    if not cycle_seen:
        rows = [row for row in runs_list(twin)
                if row.get("workflow") == command]
        assert rows, (command, data)
        cycle_seen = str(rows[-1].get("cycle", ""))
    return code, data, cycle_seen, extra


def _deliver_story(root, cid: str) -> None:
    """The story admitted, its delivery's merged_sha written."""
    sbp.admit(root, cid, "S-9.01")
    closure_update(root, cid, "story", "S-9.01",
                   lambda rec: rec.update({"delivery": {"merged_sha": "a" * 40}}))


def _world_revise_state3_plan(tmp):
    """State 3 of the revise table: the feature unit closed, the cycle's
    own specification approved — the route answers plan."""
    root, cid = _greenfield(tmp)
    _close_feature(root, cid)
    _open_spec(root, cid)
    _settle(root, cid, "approve")
    return root


def _world_product_revise_spec(tmp):
    """State P of the revise table: the product cycle's own spec decision
    settled revise — the route answers spec."""
    root = make_story_project(tmp)
    _open_spec(root, "c-1")
    _settle(root, "c-1", "revise", [("stage", "review")], "redo")
    return root


def _world_revise_state1b(tmp):
    root, cid = _greenfield(tmp)
    _close_feature(root, cid)
    return root


def _world_fast_route_open(tmp):
    root = make_story_project(tmp)
    _feature_cycle(root, "bugfix")
    return root


def _world_fast_route_closed_own_cycle(tmp):
    """The landed world fast_route_verify, restored (co-final-product-29-C1-2):
    the greenfield project's own product cycle with the bugfix route written
    and its feature unit closed — the fast route's closed own cycle answers
    verify. Measured on the base d1413e4a, 2026-12-06: the base answered
    {kind: workflow, command: verify, args: {}}."""
    root, cid = _greenfield(tmp)
    record = dict(cycle_read(root, cid))
    record.update({"route": "bugfix"})
    cycle_write(root, record)
    closure_update(root, cid, "feature", "",
                   lambda rec: rec.update({"state": "closed",
                                           "closed": "2026-11-25T08:00:00Z"}))
    return root


def _world_hotfix_kind(tmp):
    root = make_story_project(tmp)
    hotfix = sbp.open_hotfix(root)
    _deliver_story(root, hotfix)
    return root


def _world_tail_between(tmp):
    root = spp.make(tmp, brief=False)
    spp.approve_brief(root)
    return root


def _world_tail_fast_verify(tmp):
    root = make_story_project(tmp)
    record = dict(cycle_read(root, "c-1"))
    record.update({"kind": "feature", "route": "bugfix", "request": "CR-001"})
    cycle_write(root, record)
    _deliver_story(root, "c-1")
    decision_open(root, cycle="c-1", kind="spec", packet="# the specification")
    return root


def _world_tail_hotfix_verify(tmp):
    root = make_story_project(tmp)
    hotfix = sbp.open_hotfix(root)
    _deliver_story(root, hotfix)
    decision_open(root, cycle="c-1", kind="spec", packet="# the specification")
    return root


def _world_maintain(tmp):
    """The maintenance world of fix-route-blocked-C1-1 (the rider, from the
    skeptic's measure): a project with no product cycle, an open
    maintenance cycle and an admitted, undelivered story — the route
    answers maintain."""
    root = wmp.make(tmp, product_cycle=False)
    cid = wmp.maintenance_cycle(root)
    sbp.admit(root, cid, "S-9.01", admitted_by="r-old")
    return root


#: The two-sided walk's worlds: every builder state of the four sources
#: ruling (g) names — the revise table's states, the fast-route routes'
#: states, the tail's states, this file's states A and C — plus the
#: maintenance world the rider adds. Each row: name, builder, the workflow
#: the walk answers, the unit a held decision stands on.
WORLDS = (
    ("revise-state-1", lambda tmp: _greenfield(tmp)[0], "feature", "feature"),
    ("revise-state-4", lambda tmp: _state_revise(tmp)[0], "feature", "feature"),
    ("revise-state-5-unit-open",
     lambda tmp: _state_revise(tmp, unit_open=True)[0], "feature", "feature"),
    ("revise-brownfield", lambda tmp: _brownfield_revise(tmp)[0], "feature",
     "feature"),
    ("revise-state-3-plan", _world_revise_state3_plan, "plan", "plan"),
    ("product-cycle-revise-spec", _world_product_revise_spec, "spec", "spec"),
    ("revise-state-1b", _world_revise_state1b, "feature", "feature"),
    ("row12-bugfix-closed", lambda tmp: _closed_state("bugfix", tmp)[0],
     "verify", "verify"),
    ("row12-hotfix-route-closed", lambda tmp: _closed_state("hotfix", tmp)[0],
     "verify", "verify"),
    ("row12-trivial-closed", lambda tmp: _closed_state("trivial", tmp)[0],
     "verify", "verify"),
    ("row12-fast-route-open", _world_fast_route_open, "feature", "feature"),
    ("row12-hotfix-kind", _world_hotfix_kind, "verify", "verify"),
    ("fast-route-closed-own-cycle", _world_fast_route_closed_own_cycle,
     "verify", "verify"),
    ("tail-approved-wave", make_story_project, "wave", "w1"),
    ("tail-between-brief-and-spec", _world_tail_between, "spec", "spec"),
    ("tail-fast-route-verify", _world_tail_fast_verify, "verify", "verify"),
    ("tail-hotfix-verify", _world_tail_hotfix_verify, "verify", "verify"),
    ("blocked-A-ingest", state_a, "ingest", "ingest"),
    ("blocked-C-settled", state_c, "ingest", "ingest"),
    ("maintain-world", _world_maintain, "maintain", "maintain"),
)


def test_g_no_named_survey_refuses_for_a_waiting_decision(tmp_path):
    """(g) The differential, two-sided, over every builder state of the
    four sources the ruling names (fix-route-blocked-C1-1 (b)): as built,
    the route answers the workflow and the survey it names holds no wait;
    with ``blocked.<unit>`` opened in the cycle the survey reads, the route
    answers human with the id and the survey's refusal names the same id.
    The walk over the states is held not empty by name."""
    walked = []
    for index, (name, build, command, unit) in enumerate(WORLDS):
        base = tmp_path / f"walk-{index}-{name}"
        code, data, cycle_seen, extra = _survey_refusal(base, build, command)
        walked.append(name)
        assert WAITING not in json.dumps(data), (name, data.get("error"))
        assert cycle_seen, (name, command, data)

        # The hold: the same world with blocked.<unit> open in the cycle
        # the survey reads. Both readers must name the same first id.
        def held(tmp, build=build, cycle_seen=cycle_seen, unit=unit):
            project = build(tmp)
            decision_open(project, cycle=cycle_seen, kind="blocked",
                          subject=unit, reason="environment",
                          packet="# the packet\n")
            return project

        held_root = held(base / "held-route")
        held_answer = next_step(held_root)
        assert held_answer.get("kind") == "human", (name, held_answer)
        listed = held_answer.get("args", {}).get("decisions") or []
        assert listed, (name, held_answer)
        first = str(listed[0]).split("@", 1)[0]
        held_twin = held(base / "held-survey")
        code, data, err = _cli(held_twin, "survey", command, *extra, "--json",
                               marker=caller_marker(held_twin, "sess-blocked"))
        assert code == 1, (name, command, data)
        error = data.get("error") or ""
        assert f"waits on decision {first}" in error, (name, first, error)
    for name in ("revise-state-1", "revise-state-3-plan",
                 "row12-bugfix-closed", "row12-hotfix-kind",
                 "fast-route-closed-own-cycle", "tail-approved-wave",
                 "blocked-A-ingest", "maintain-world"):
        assert name in walked, (name, walked)
    assert walked, "the walk over the states is empty"


def test_g_the_route_answers_where_the_base_answered(tmp_path):
    """(g) The states that are right today hold: the differential's route
    answers, asserted plainly, each on the state it belongs to."""
    root, _cid = _greenfield(tmp_path / "state1")
    assert next_step(root) == FEATURE
    root, _cid = _state_revise(tmp_path / "state4")
    assert next_step(root) == FEATURE
    root = make_story_project(tmp_path / "wave")
    assert next_step(root) == {"kind": "workflow", "command": "wave",
                               "args": {}}


def test_g_a_decision_of_another_unit_does_not_hold(tmp_path):
    """(g) ORCH-1516: the route names an open blocked decision of any frame
    of the cycle, so with ``blocked.plan`` open in the product cycle it
    answers the person's line naming it. The base pinned ``spec`` here;
    the ruling calls that pinned answer the defect the rule repairs. (The
    shared predicate's own unit match is held by the break
    any-unit-held, whose red answer names ``blocked.spec``.)"""
    root = spp.make(tmp_path / "other", brief=False)
    spp.approve_brief(root)
    _open(root, "plan", cycle=CYCLE)
    answer = {"kind": "human", "command": "",
              "args": {"reason": "the decisions: blocked.plan",
                       "decisions": ["blocked.plan"]}}
    assert next_step(root) == answer, root


# ------------------------------------------------------------------- (h) ---


def test_h_amendment_state_answers_feature_without_amend(tmp_path):
    """(h) The state the confirmer of fix-route-revise read in the code: a
    change-request feature cycle on the standard route, its story
    delivered, an active amendment request (the story's spec-gap settled
    amend) and the cycle's own spec decision settled revise. The row of
    ORCH-156 answers feature here ahead of the amendment row, with no
    ``amend`` in its arguments; the feature survey answers ok true and
    picks the amendment itself. Measured on this tree, 2026-12-03: the
    survey exits 0, ok true, its decisions list the spec-gap and the spec,
    and it hands the revise on (config.revise, stage evolve)."""

    def build(tmp):
        root, cid = _greenfield(tmp)
        decision_open(root, cycle=cid, kind="spec-gap", subject="S-9.01",
                      packet="Gap: the spec is silent on X.\n")
        settle_decision(root, "spec-gap.S-9.01", "amend", [], "fix the gap",
                        "sess-blocked")
        _open_spec(root, cid)
        _settle(root, cid, "revise", [("stage", "evolve")], "tighten")
        return root

    root = build(tmp_path / "h")
    answer = next_step(root)
    assert answer == FEATURE, answer
    twin = build(tmp_path / "h-survey")
    code, data, err = _cli(twin, "survey", "feature", "--json",
                           marker=caller_marker(twin, "sess-blocked"))
    assert code == 0, (data, err)
    assert data["ok"] is True, data
    assert WAITING not in (data.get("error") or ""), data
    assert data["decisions"] == ["spec-gap.S-9.01", "spec"], data


def test_blocked_verify_in_a_closed_bugfix_cycle_holds(tmp_path):
    """(c) The finding's own measure: ``blocked.verify`` open in the closed
    bugfix cycle answers human with the id, and the verify survey lists it
    (red under the cycle-resolution break: the workflow verify, whose
    survey refuses the state)."""
    def build(tmp):
        root, cid = _closed_state("bugfix", tmp)
        return root, cid

    root, cid = build(tmp_path / "route")
    _open(root, "verify", cycle=cid)
    held = {"kind": "human", "command": "",
            "args": {"reason": "the decisions: blocked.verify",
                     "decisions": ["blocked.verify"]}}
    assert next_step(root) == held, root
    twin, twin_cid = build(tmp_path / "survey")
    _open(twin, "verify", cycle=twin_cid)
    code, data, err = _cli(twin, "survey", "verify", "--json",
                           marker=caller_marker(twin, "sess-blocked"))
    assert code == 1, (data, err)
    error = data.get("error") or ""
    assert error.startswith("verify waits on decision blocked.verify"), error
    assert data.get("decisions") == ["blocked.verify"], data


def test_blocked_plan_on_state3_holds(tmp_path):
    """(c) ``blocked.plan`` on state 3: the plan row's hold names the id, in
    the cycle the plan survey reads (the single open cycle)."""
    def build(tmp):
        root, cid = _greenfield(tmp)
        _close_feature(root, cid)
        _open_spec(root, cid)
        _settle(root, cid, "approve")
        return root, cid

    root, cid = build(tmp_path / "route")
    _open(root, "plan", cycle=cid)
    held = {"kind": "human", "command": "",
            "args": {"reason": "the decisions: blocked.plan",
                     "decisions": ["blocked.plan"]}}
    assert next_step(root) == held, root


def test_story_refusal_lists_its_decision(tmp_path):
    """(c) The story frame's own refusal lists the decision: a ``finding``
    on S-9.01 waits the survey, and the survey's ``decisions`` carries it
    (red under the break story-refusal-without-ids, the fields line of
    surveys/story.py::_story_waits dropped)."""
    root = make_story_project(tmp_path / "story")
    story_progress.decision_open(root, "finding")
    code, data, err = _cli(root, "survey", "story", "--subject", "S-9.01",
                           "--json",
                           marker=caller_marker(root, "sess-blocked"))
    assert code == 1, (data, err)
    error = data.get("error") or ""
    assert error.startswith(
        "story S-9.01 waits on decision finding.S-9.01"), error
    assert data.get("decisions") == ["finding.S-9.01"], data


def test_blocked_wave_still_answers_the_wave_workflow(tmp_path):
    """(c) The wave's unit is the open wave, not the command: a decision
    ``blocked.wave`` on the story-ready project (the story_ready cycle,
    ``c-1`` — the wrap reads its decisions, a cycle a ``product-1``
    decision would miss) holds nothing, and the route still answers the
    workflow wave, because the wave survey's unit is the open wave ``w1``
    (red under the break wave-unit-is-command, where the wrap reads the
    unit ``wave`` and holds). The contrast: a decision on the open wave
    itself, ``blocked.w1``, is named by the wave row outright."""
    root = make_story_project(tmp_path / "wave")
    _open(root, "wave", cycle="c-1")
    assert next_step(root) == {"kind": "workflow", "command": "wave",
                               "args": {}}, root
    twin = make_story_project(tmp_path / "wave-holder")
    _open(twin, "w1", cycle="c-1")
    answer = next_step(twin)
    assert answer["kind"] == "human", answer
    assert answer["args"]["reason"] == "the wave's decision: blocked.w1@c-1", \
        answer


def test_store_fault_answers_the_human_line(tmp_path, monkeypatch):
    """(c) The wrap's own fault line: a store the predicate cannot read
    answers the human line naming the fault (5.1), never a silent pass.
    No readable store state reaches the handler (measured on the base
    d1413e4a: every walk of the differential reads), so the handler is
    reached through the predicate raised."""
    from vsdd.state.store import StoreError
    from vsdd.state.surveys import steps as survey_steps

    def broken(*args, **kwargs):
        raise StoreError("the decision file cannot be read")

    monkeypatch.setattr(survey_steps, "waiting_decision", broken)
    root = state_a(tmp_path / "fault")
    answer = next_step(root)
    assert answer == {"kind": "human", "command": "",
                      "args": {"reason": "the route cannot read the store: "
                                         "the decision file cannot be read"}}


def test_blocked_maintain_in_the_maintenance_cycle_holds(tmp_path):
    """(the rider's case, named) An open maintenance cycle with a decision
    on the maintain unit — the maintain close opens ``finding.maintain``
    itself for a critical finding no fixable list holds — holds the route
    with the id, and the maintain survey lists it. Measured on the base
    d1413e4a, 2026-12-06: the route answered
    ``{kind: workflow, command: maintain}`` while the survey exited 1 with
    ``maintain waits on decision blocked.maintain: ...`` and decisions
    ``['blocked.maintain']``."""
    def build(tmp, kind: str = "blocked"):
        root = wmp.make(tmp, product_cycle=False)
        cid = wmp.maintenance_cycle(root)
        sbp.admit(root, cid, "S-9.01", admitted_by="r-old")
        decision_open(root, cycle=cid, kind=kind, subject="maintain",
                      reason="environment", packet="# the packet\n")
        return root

    root = build(tmp_path / "route")
    held = {"kind": "human", "command": "",
            "args": {"reason": "the decisions: blocked.maintain",
                     "decisions": ["blocked.maintain"]}}
    assert next_step(root) == held, root
    twin = build(tmp_path / "survey")
    code, data, err = _cli(twin, "survey", "maintain", "--json",
                           marker=caller_marker(twin, "sess-blocked"))
    assert code == 1, (data, err)
    error = data.get("error") or ""
    assert error.startswith("maintain waits on decision blocked.maintain"), \
        error
    assert data.get("decisions") == ["blocked.maintain"], data
    # finding.maintain — the kind the maintain close itself opens — holds
    # the route the same way.
    finding_root = build(tmp_path / "finding", kind="finding")
    answer = next_step(finding_root)
    assert answer.get("args", {}).get("decisions") == ["finding.maintain"], \
        answer


def _cli(root, *args: str, marker: str = "") -> tuple[int, dict, str]:
    """One in-process run of ``vsdd`` through S1's dispatcher, HOME in the
    project's neighbourhood, never a person's."""
    from vsdd.cli.dispatch import main as dispatch_main

    out, err = io.StringIO(), io.StringIO()
    environ = {"HOME": str(Path(root).parent)}
    if marker:
        environ["VSDD_CALLER"] = marker
    code = dispatch_main(["-C", str(root), *args], stdout=out, stderr=err,
                         stdin_tty=True, environ=environ)
    data = json.loads(out.getvalue()) if out.getvalue().strip() else {}
    return code, data, err.getvalue()
