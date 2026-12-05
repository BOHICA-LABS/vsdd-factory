"""ORCH-597 part (1), the route: the open wave's rows read the wave's own
survey units — the plan's members and, beside them, every fix story a run
of the wave admitted — so that a wave whose every open unit waits on an
open decision answers the person's line (the route table's row ``A cycle
is open: every unit that could run waits on an open decision``) instead of
``workflow wave``. On the leg rehearse-w-green-1 this answer is what kept
thirty-two gate runs spinning.

Red first on c669c2943b2c927aebaf2655ae4e79d1dcf617e4 (measured
2026-12-05 with the landed builders): the five tests whose docstring says
NEW TRUTH are red on that base — there the route answers ``workflow wave``
in state A and names the wave's decision alone in state B. Every other
test is a bound: it asserts, word for word, the answer the base gives
today, and must stay green under the change."""

from __future__ import annotations

import json
from pathlib import Path

from . import story_ready
from . import survey_build_project as sbp

CYCLE = sbp.CYCLE
MEMBER = sbp.STORY            # the plan's one member
WAVE = "W-01"
FIX = "S-0.03"                # the fix story the wave's round admitted
SECOND_FIX = "S-0.04"
RUN = "r-20261205-1411-80"

FIX_DECISION = f"blocked.{FIX}@{CYCLE}"
WAVE_DECISION = f"blocked.{WAVE}@{CYCLE}"
MEMBER_DECISION = f"blocked.{MEMBER}@{CYCLE}"

WAVE_ANSWER = {"kind": "workflow", "command": "wave", "args": {}}


def _blocked(root, story: str) -> None:
    from vsdd.state.decisions import decision_open

    decision_open(root, cycle=CYCLE, kind="blocked", subject=story,
                  reason="environment", packet="# the packet\n")


def _admitted_fix(root, story: str) -> None:
    """A fix story the wave run admitted: the closure's side of the
    admission, ``admitted_by`` the run's id, position red."""
    from tests.unit.story_ready import _story_file
    from vsdd.state.cycles import closure_update

    sbp.admit(root, story=story, admitted_by=RUN)
    closure_update(root, CYCLE, "story", story,
                   lambda record: record.update({"position": "red"}))
    _story_file(root, story, cycle=CYCLE)


def _leg(tmp_path, *, wave_decision: bool = False):
    """The state the leg stood in: the plan's one member delivered; the
    wave run admitted the fix story; the fix story's blocked decision
    open; the wave's own blocked decision only when ``wave_decision``
    (the leg's end)."""
    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {WAVE: [MEMBER]})
    sbp.admit(root)
    sbp.deliver(root)
    _admitted_fix(root, FIX)
    _blocked(root, FIX)
    if wave_decision:
        _blocked(root, WAVE)
    return root


# ------- the new truth (red on the base c669c2943b2c927aebaf2655ae4e79d1dcf617e4)


def test_state_a_the_route_names_the_fix_storys_decision(tmp_path):
    """NEW TRUTH: state A — the leg stood here — answers the person's line
    with the fix story's decision, not ``workflow wave``."""
    from vsdd.state.route import next_step

    root = _leg(tmp_path)
    answer = next_step(root)
    assert answer["kind"] == "human", answer
    assert answer["args"]["reason"] == f"the decisions: {FIX_DECISION}"
    assert answer["args"]["decisions"] == [FIX_DECISION]


def test_state_b_the_storys_decision_then_the_waves(tmp_path):
    """NEW TRUTH: state B — the leg's end — names the story's decision
    first and the wave's own after it, so a person who settles one is not
    sent round for the other."""
    from vsdd.state.route import next_step

    root = _leg(tmp_path, wave_decision=True)
    answer = next_step(root)
    assert answer["kind"] == "human", answer
    assert answer["args"]["reason"] == (
        f"the decisions: {FIX_DECISION}, {WAVE_DECISION}")
    assert answer["args"]["decisions"] == [FIX_DECISION, WAVE_DECISION]


def test_status_json_carries_the_same_next_in_state_a(tmp_path):
    """NEW TRUTH: ``vsdd status --json`` through the dispatcher carries the
    same ``next`` in state A — a person reads the decision there."""
    root = _leg(tmp_path)
    code, out, err = sbp.vsdd(root, "status", "--json", key=sbp.caller_key(root))
    assert code == 0, (out, err)
    data = json.loads(out)
    nxt = data["next"]
    assert nxt["kind"] == "human", nxt
    assert nxt["args"]["reason"] == f"the decisions: {FIX_DECISION}"
    assert nxt["args"]["decisions"] == [FIX_DECISION]


def test_a_member_that_waits_beside_a_waiting_fix_story_lists_both(tmp_path):
    """NEW TRUTH: a plan member that waits beside a fix story that waits
    lists both, the member's first."""
    from vsdd.state.route import next_step

    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {WAVE: [MEMBER]})
    sbp.admit(root)
    _blocked(root, MEMBER)
    _admitted_fix(root, FIX)
    _blocked(root, FIX)
    answer = next_step(root)
    assert answer["kind"] == "human", answer
    assert answer["args"]["reason"] == (
        f"the decisions: {MEMBER_DECISION}, {FIX_DECISION}")
    assert answer["args"]["decisions"] == [MEMBER_DECISION, FIX_DECISION]


def test_a_member_that_waits_and_the_waves_decision_lists_both(tmp_path):
    """NEW TRUTH: a plan member that waits while the wave's own decision
    stands: row 15 lists both, the member's first."""
    from vsdd.state.route import next_step

    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {WAVE: [MEMBER]})
    sbp.admit(root)
    _blocked(root, MEMBER)
    _blocked(root, WAVE)
    answer = next_step(root)
    assert answer["kind"] == "human", answer
    assert answer["args"]["reason"] == (
        f"the decisions: {MEMBER_DECISION}, {WAVE_DECISION}")
    assert answer["args"]["decisions"] == [MEMBER_DECISION, WAVE_DECISION]


# ------- the bound: today's answers, held (green on the base and under the change)


def test_a_member_that_waits_alone_row_15_as_today(tmp_path):
    """A wave whose plan member waits, no admissions: row 15 as today, the
    same id, word for word."""
    from vsdd.state.route import next_step

    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {WAVE: [MEMBER]})
    sbp.admit(root)
    _blocked(root, MEMBER)
    answer = next_step(root)
    assert answer == {"kind": "human", "command": "", "args": {
        "reason": f"the decisions: {MEMBER_DECISION}",
        "decisions": [MEMBER_DECISION],
    }}, answer


def test_the_waves_own_decision_alone_keeps_its_line(tmp_path):
    """The wave's own decision with no story waiting: today's line, word
    for word."""
    from vsdd.state.route import next_step

    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {WAVE: [MEMBER]})
    sbp.admit(root)
    sbp.deliver(root)
    _blocked(root, WAVE)
    answer = next_step(root)
    assert answer == {"kind": "human", "command": "", "args": {
        "reason": f"the wave's decision: {WAVE_DECISION}",
        "decisions": [WAVE_DECISION],
    }}, answer


def test_a_delivered_fix_storys_open_decision_is_not_read(tmp_path):
    """A delivered admission is passed over even while its decision lingers
    open: the wave's own decision is named alone, not the story's."""
    from vsdd.state.route import next_step

    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {WAVE: [MEMBER]})
    sbp.admit(root)
    sbp.deliver(root)
    _admitted_fix(root, FIX)
    sbp.deliver(root, story=FIX)
    _blocked(root, FIX)
    _blocked(root, WAVE)
    answer = next_step(root)
    assert answer == {"kind": "human", "command": "", "args": {
        "reason": f"the wave's decision: {WAVE_DECISION}",
        "decisions": [WAVE_DECISION],
    }}, answer


def test_a_delivered_members_lingering_decision_is_not_read(tmp_path):
    """A delivered story of the wave — member or admission — is passed over
    even while its decision lingers open: the wave's own decision is named
    alone, not the story's."""
    from vsdd.state.route import next_step

    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {WAVE: [MEMBER]})
    sbp.admit(root)
    sbp.deliver(root)
    _blocked(root, MEMBER)
    _blocked(root, WAVE)
    answer = next_step(root)
    assert answer == {"kind": "human", "command": "", "args": {
        "reason": f"the wave's decision: {WAVE_DECISION}",
        "decisions": [WAVE_DECISION],
    }}, answer


def test_a_fix_story_that_could_run_keeps_the_wave_answer(tmp_path):
    """A fix story admitted that could run: row 16 answers ``wave``."""
    from vsdd.state.route import next_step

    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {WAVE: [MEMBER]})
    sbp.admit(root)
    sbp.deliver(root)
    _admitted_fix(root, FIX)
    assert next_step(root) == WAVE_ANSWER


def test_a_delivered_fix_story_owes_the_gates_run(tmp_path):
    """Delivered member, delivered admission, no decision anywhere: the
    gate's run is owed — ``wave``."""
    from vsdd.state.route import next_step

    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {WAVE: [MEMBER]})
    sbp.admit(root)
    sbp.deliver(root)
    _admitted_fix(root, FIX)
    sbp.deliver(root, story=FIX)
    assert next_step(root) == WAVE_ANSWER


def test_a_descoped_fix_story_is_not_read(tmp_path):
    """An admission closed by its descope stands in no unit list: the
    answer stays ``wave`` (the gate's run is owed)."""
    from vsdd.state.cycles import closure_update
    from vsdd.state.route import next_step

    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {WAVE: [MEMBER]})
    sbp.admit(root)
    sbp.deliver(root)
    _admitted_fix(root, FIX)
    _blocked(root, FIX)

    def descope(record):
        record["state"] = "closed"
        record["closed"] = "2026-12-05T18:00:00Z"
        record["descoped"] = FIX_DECISION

    closure_update(root, CYCLE, "story", FIX, descope)
    assert next_step(root) == WAVE_ANSWER


def test_two_fix_stories_one_waiting_one_could_run_answer_wave(tmp_path):
    """Two admitted fix stories, one blocked and one free: a story could
    run — row 16 answers ``wave``."""
    from vsdd.state.route import next_step

    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {WAVE: [MEMBER]})
    sbp.admit(root)
    sbp.deliver(root)
    _admitted_fix(root, FIX)
    _blocked(root, FIX)
    _admitted_fix(root, SECOND_FIX)
    assert next_step(root) == WAVE_ANSWER


def test_the_plan_row_still_answers(tmp_path):
    """The bound upstream of the wave rows: the plan unit open, the wave
    open — the plan row answers before the wave rows, as today. (The
    story-ready project closes its plan; the test reopens it.)"""
    from vsdd.state.cycles import closure_update
    from vsdd.state.route import next_step

    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {WAVE: [MEMBER]}, closed=False)
    closure_update(root, CYCLE, "plan", "",
                   lambda record: record.update({"state": "open", "closed": ""}))
    answer = next_step(root)
    assert answer == {"kind": "workflow", "command": "plan", "args": {}}, answer


def test_a_cycle_with_no_waves_still_answers_the_plan_row(tmp_path):
    """The bound upstream of the wave rows: the plan unit open and no wave
    listed — the plan row answers as today, the wave rows never serve it."""
    from vsdd.state.cycles import closure_update
    from vsdd.state.route import next_step

    root = sbp.make(tmp_path)
    closure_update(root, CYCLE, "plan", "",
                   lambda record: record.update({"state": "open", "closed": ""}))
    answer = next_step(root)
    assert answer == {"kind": "workflow", "command": "plan", "args": {}}, answer


# ------- the follow-up (C1-1): three departures the bound does not hold.
# Measured on the base c669c2943b2c927aebaf2655ae4e79d1dcf617e4 against the
# round's mark with the landed builders: each answer here differs from the
# base's because the admitted fix story joins the wave's runnable stories,
# and each is right by the route table — once a story could run, the words
# "nothing else in the open wave can run" (rows 10, the spike line and
# row 15's condition) no longer hold, and row 16 answers.


def _survey_run(root) -> str:
    """One story survey run, ended through its checkpoint. Copied from
    tests/unit/test_survey_story_routes.py (a landed test file is not
    imported from), with that file's STORY as this file's MEMBER."""
    key = story_ready.write_caller(root, session_id=story_ready.SESSION)
    code, out, err = story_ready.run_vsdd(
        root, "survey", "story", "--subject", MEMBER, "--json",
        environ={"HOME": str(Path(root).parent), "VSDD_CALLER": key},
    )
    assert code == 0, err
    run_id = json.loads(out)["run_id"]
    code, out, err = story_ready.run_vsdd(
        root, "checkpoint", "story", "--run", run_id, "--json",
        environ={"HOME": str(Path(root).parent), "VSDD_CALLER": key},
    )
    assert code == 0, err
    return run_id


def _settle_amend(root, cycle: str, *, now: str | None = None) -> None:
    """A spec-gap decision settled amend — the amendment request in flight
    that row 10 reads. Copied from tests/unit/test_survey_story_routes.py
    (a landed test file is not imported from)."""
    from vsdd.state.decisions import decision_open, settle_decision

    decision_open(root, cycle=cycle, kind="spec-gap", subject=MEMBER,
                  packet="Gap: the spec is silent on X.\n")
    settle_decision(
        root, f"spec-gap.{MEMBER}", "amend", [], "fix the gap",
        story_ready.SESSION, now=now,
    )


def _settle_spike(root, cycle: str, name: str, *, now: str | None = None) -> None:
    """A blocked decision settled open-spike — the spike request the spike
    line reads. Copied from tests/unit/test_survey_story_routes.py (a
    landed test file is not imported from)."""
    from vsdd.state.decisions import decision_open, settle_decision

    decision_open(root, cycle=cycle, kind="blocked", subject=MEMBER,
                  packet="# blocked: the spike limit\n", reason="spike_limit")
    settle_decision(
        root, f"blocked.{MEMBER}", "open-spike", [("name", name)],
        "one more spike", story_ready.SESSION, now=now,
    )


def test_w1_member_blocked_beside_a_runnable_admission_answers_wave(tmp_path):
    """Departure (1): a plan member that waits on its blocked decision
    beside an admitted fix story that could run. On the base
    c669c2943b2c927aebaf2655ae4e79d1dcf617e4 this answered row 15's human
    line, 'the decisions: blocked.S-9.01@c-1' — the admission invisible to
    the route's walk. With the admission read, 'every unit that could run
    waits on an open decision' no longer holds, and row 16 ('A cycle is
    open: a wave is open, or a later wave has runnable stories') answers
    wave."""
    from vsdd.state.route import next_step

    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {WAVE: [MEMBER]})
    sbp.admit(root)
    _blocked(root, MEMBER)
    _admitted_fix(root, FIX)
    assert next_step(root) == WAVE_ANSWER


def test_w7_amend_holds_the_member_beside_a_runnable_admission(tmp_path):
    """Departure (2): a spec-gap amend request holds the plan member beside
    an admitted fix story that could run. On the base this answered row
    10's {kind workflow, command feature, args {amend: true}}; with the
    admission read, row 10's 'nothing else in the open wave can run' no
    longer holds and row 16 answers wave."""
    from vsdd.state.route import next_step

    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {WAVE: [MEMBER]})
    sbp.admit(root)
    _survey_run(root)
    _settle_amend(root, CYCLE)
    _admitted_fix(root, FIX)
    assert next_step(root) == WAVE_ANSWER


def test_w8_spike_request_holds_the_member_beside_a_runnable_admission(tmp_path):
    """Departure (3): an open-spike request holds the plan member beside an
    admitted fix story that could run. On the base this answered the spike
    line, 'the stories wait on their settlement requests: S-9.01 on spike
    cache-infra'; with the admission read, the spike line's 'nothing else
    can run' no longer holds and row 16 answers wave."""
    from vsdd.state.route import next_step

    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {WAVE: [MEMBER]})
    sbp.admit(root)
    _survey_run(root)
    _settle_spike(root, CYCLE, "cache-infra")
    _admitted_fix(root, FIX)
    assert next_step(root) == WAVE_ANSWER
