"""ORCH-156: a change-request cycle of kind feature on the standard route is
never sent to the workflow ``spec``. The cycle's kind decides: its
specification is written and revised by ``feature`` — the workflow whose
checkpoint opened the cycle's own spec decision — while ``spec`` is for a
cycle that began with a brief, whose survey rightly demands that brief.
Row 12 (ORCH-140) read the project's latest brief and the cycle's own spec
decision, and answered ``spec`` for the feature cycle too: with the
decision asked for revision the driver was told to run a survey that
refuses the state ("brief_approved: no brief decision is open for the
cycle") and is told to run it again.

Measured on the sealed base cecacd5f2, 2026-12-02: state 4 answers
``spec``, whose survey exits 1 with the brief_approved sentence, while the
feature survey answers ready and hands the revise (config.revise with the
stage and the note); the brownfield project ends at the guard.

The product cycle's revision leg is not moved: it answers ``spec`` and is
held by tests/unit/test_route.py::test_row_spec (named, not copied).
"""

from __future__ import annotations

import io
import json
from pathlib import Path

from . import survey_build_project as sbp
from . import survey_plan_project as spp
from .state_fixtures import caller_marker
from .story_ready import make_project as make_story_project

from vsdd.state.cycles import (
    cycle_close,
    cycle_open,
    cycle_read,
    cycle_write,
    closure_update,
)
from vsdd.state.decisions import decision_open, settle_decision
from vsdd.state.requests import request_new
from vsdd.state.route import next_step

CLOSED = "2026-11-25T08:00:00Z"
NOTE = "tighten the latency contracts"
STAGE = "evolve"
FEATURE = {"kind": "workflow", "command": "feature", "args": {}}
SPEC = {"kind": "workflow", "command": "spec", "args": {}}
PLAN = {"kind": "workflow", "command": "plan", "args": {}}
BRIEF_REFUSAL = "brief_approved: no brief decision is open for the cycle"


def _cr_cycle(root) -> str:
    """The change request's cycle, opened after the product cycle closed at
    1.0.0, its route written standard."""
    cycle_close(root, "c-1", version="1.0.0")
    req = request_new(root, title="The change", body="A change request\n")
    record = cycle_open(root, kind="feature", title="The change",
                        request=str(req["id"]))
    cid = str(record["id"])
    written = dict(cycle_read(root, cid))
    written["route"] = "standard"
    cycle_write(root, written)
    return cid


def _deliver(root, cid: str) -> None:
    """The feature unit's story admitted, its delivery's merged_sha
    written."""
    sbp.admit(root, cid, "S-9.01")
    closure_update(root, cid, "story", "S-9.01",
                   lambda rec: rec.update(
                       {"delivery": {"merged_sha": "a" * 40}}))


def _close_feature(root, cid: str) -> None:
    closure_update(root, cid, "feature", "",
                   lambda rec: rec.update({"state": "closed",
                                           "closed": CLOSED}))


def _open_spec(root, cid: str) -> None:
    decision_open(root, cycle=cid, kind="spec",
                  packet="# Delta specification\n")


def _settle(root, cid: str, choice: str, values=(), note: str = "") -> None:
    settle_decision(root, f"spec@{cid}", choice, values, note, "sess-revise")


def _greenfield(tmp_path):
    root = make_story_project(tmp_path)
    cid = _cr_cycle(root)
    _deliver(root, cid)
    return root, cid


def _state_revise(tmp_path, *, unit_open: bool = False):
    """State 4: the spec decision settled revise; the feature unit closed
    (the measured defect), or open for comparison."""
    root, cid = _greenfield(tmp_path)
    if not unit_open:
        _close_feature(root, cid)
    _open_spec(root, cid)
    _settle(root, cid, "revise", [("stage", STAGE)], NOTE)
    return root, cid


def _brownfield_revise(tmp_path):
    """The brownfield project (no brief was ever approved), its standing
    specification approved, the baseline released, the change-request cycle
    on the standard route, its story delivered, its feature unit closed and
    its spec decision settled revise."""
    root = spp.make(tmp_path, brief=False, with_cycle=False)
    spp.approve_spec(root, standing=True)
    spp.release_baseline(root)
    req = request_new(root, title="The change", body="A change request\n")
    record = cycle_open(root, kind="feature", title="The change",
                        request=str(req["id"]))
    cid = str(record["id"])
    written = dict(cycle_read(root, cid))
    written["route"] = "standard"
    cycle_write(root, written)
    _deliver(root, cid)
    _close_feature(root, cid)
    _open_spec(root, cid)
    _settle(root, cid, "revise", [("stage", STAGE)], NOTE)
    return root, cid


def test_state4_revise_answers_feature(tmp_path):
    """State 4 — the decision asked for revision, the unit closed — answers
    feature (red on the base: spec, whose own survey refuses the state)."""
    root, cid = _state_revise(tmp_path / "state4")
    assert next_step(root) == FEATURE, cid


def test_state4_through_the_real_commands(tmp_path):
    """Through the real commands on state 4: status names feature, and the
    command the route names is not one whose own survey refuses the state
    with the brief_approved sentence — the feature survey answers ok true
    and hands the revise (red on the base: status names spec, whose survey
    exits 1 with exactly that sentence)."""
    root, cid = _state_revise(tmp_path / "status")
    answer = next_step(root)
    assert answer == FEATURE, answer
    code, data, err = _cli(root, "status", "--json")
    assert code == 0, err
    assert data["next"] == FEATURE, data.get("next")
    twin, _twin_cid = _state_revise(tmp_path / "survey")
    code, data, err = _cli(twin, "survey", "feature", "--json")
    assert code == 0, (data, err)
    assert BRIEF_REFUSAL not in json.dumps(data), data
    assert data["ok"] is True, data
    assert data["config"]["revise"] == {"stage": STAGE, "note": NOTE}, data


def test_state4_brownfield_names_feature(tmp_path):
    """The brownfield project's state 4 answers feature (red on the base:
    no brief was ever approved there, and no row answered for it)."""
    root, cid = _brownfield_revise(tmp_path / "brownfield")
    assert next_step(root) == FEATURE, cid


def test_states_that_hold_their_answers(tmp_path):
    """The states that are right today hold, one assertion each, in the
    notes' numbering — 1, 2, 3, 5 and the product cycle P, and 1b, which
    the row moves to feature (red on the base: spec)."""
    root, cid = _greenfield(tmp_path / "s1")
    assert next_step(root) == FEATURE, "state 1"
    _close_feature(root, cid)
    _open_spec(root, cid)
    answer = next_step(root)  # state 2: the decision open, the unit closed
    assert answer["args"]["reason"] == "the decisions: spec", answer
    assert answer["args"]["decisions"] == ["spec"], answer
    approve_root, approve_cid = _greenfield(tmp_path / "s3")
    _close_feature(approve_root, approve_cid)
    _open_spec(approve_root, approve_cid)
    _settle(approve_root, approve_cid, "approve")
    assert next_step(approve_root) == PLAN, "state 3"
    open_root, open_cid = _state_revise(tmp_path / "s5-unit-open",
                                        unit_open=True)
    assert next_step(open_root) == FEATURE, "state 5"
    fresh, _fresh_cid = _greenfield(tmp_path / "s1b")
    _close_feature(fresh, _cycle_id(fresh))
    assert next_step(fresh) == FEATURE, "state 1b"
    product = make_story_project(tmp_path / "P")
    _open_spec(product, "c-1")
    _settle(product, "c-1", "revise", [("stage", "review")], "redo")
    assert next_step(product) == SPEC, "state P"


def _cycle_id(root) -> str:
    from vsdd.state.cycles import cycles_open

    return str(cycles_open(root)[0]["id"])


def _cli(root, *args: str) -> tuple[int, dict, str]:
    """One in-process run of ``vsdd`` through S1's dispatcher, HOME in the
    project's neighbourhood, never a person's."""
    from vsdd.cli.dispatch import main as dispatch_main

    out, err = io.StringIO(), io.StringIO()
    marker = caller_marker(root, "sess-revise")
    environ = {"HOME": str(Path(root).parent), "VSDD_CALLER": marker}
    code = dispatch_main(["-C", str(root), *args], stdout=out, stderr=err,
                         stdin_tty=True, environ=environ)
    data = json.loads(out.getvalue()) if out.getvalue().strip() else {}
    return code, data, err.getvalue()
