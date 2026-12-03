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

The break table is next/tests/unit/route_blocked_breaks.json.
"""

from __future__ import annotations

import io
import json
from pathlib import Path

from . import survey_plan_project as spp
from .state_fixtures import CYCLE, caller_marker
from .story_ready import make_project as make_story_project
from .test_route_revise_std import (
    _greenfield,
    _open_spec,
    _settle,
    _state_revise,
)

from vsdd.state.cycles import STANDING, closure_update
from vsdd.state.decisions import decision_open, settle_decision
from vsdd.state.route import next_step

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


def _survey_refusal(tmp_path, build, workflow: str) -> tuple[int, dict]:
    """The survey's answer on the state, built twice (an ok survey holds
    the run lock); ``(0, {})`` when the route answers no workflow."""
    root = build(tmp_path / "route")
    answer = next_step(root)
    if answer.get("kind") != "workflow":
        return 0, {}
    twin = build(tmp_path / "survey")
    code, data, err = _cli(twin, "survey", workflow, "--json",
                           marker=caller_marker(twin, "sess-blocked"))
    return code, data


def test_g_no_named_survey_refuses_for_a_waiting_decision(tmp_path):
    """(g) The route and the survey read one predicate: no state where the
    route answers a workflow leaves its survey saying ``waits on
    decision``."""
    def greenfield_state1(tmp):
        root, _cid = _greenfield(tmp)
        return root

    def state3_plan(tmp):
        root, cid = _greenfield(tmp)
        closure_update(root, cid, "feature", "",
                       lambda rec: rec.update({"state": "closed",
                                               "closed": "2026-11-25T08:00:00Z"}))
        _open_spec(root, cid)
        _settle(root, cid, "approve")
        return root

    def fast_route_verify(tmp):
        root, cid = _greenfield(tmp)
        from vsdd.state.cycles import cycle_read, cycle_write

        record = dict(cycle_read(root, cid))
        record.update({"route": "bugfix"})
        cycle_write(root, record)
        closure_update(root, cid, "feature", "",
                       lambda rec: rec.update({"state": "closed",
                                               "closed": "2026-11-25T08:00:00Z"}))
        return root

    def story_ready_wave(tmp):
        return make_story_project(tmp)

    def revise_state1(tmp):
        root, _cid = _greenfield(tmp)
        return root

    def revise_state4(tmp):
        root, _cid = _state_revise(tmp)
        return root

    states = (
        ("revise state 1 answers feature", revise_state1, "feature"),
        ("revise state 4 answers feature", revise_state4, "feature"),
        ("state 3 answers plan", greenfield_state1, "plan"),
        ("the fast route's closed cycle answers verify", fast_route_verify,
         "verify"),
        ("the story-ready project answers wave", story_ready_wave, "wave"),
    )
    for index, (label, build, workflow) in enumerate(states):
        code, data = _survey_refusal(tmp_path / f"g-{index}-{workflow}",
                                     build, workflow)
        if code == 0 and not data:
            continue  # the route answered no workflow: nothing to survey
        assert WAITING not in json.dumps(data), (label, data.get("error"))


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
    """(g) The predicate waits on the unit: with ``blocked.plan`` open in
    the product cycle the route still answers ``spec`` — a decision of
    another unit holds that unit's survey, not this one."""
    root = spp.make(tmp_path / "other", brief=False)
    spp.approve_brief(root)
    _open(root, "plan", cycle=CYCLE)
    assert next_step(root) == SPEC, root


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
