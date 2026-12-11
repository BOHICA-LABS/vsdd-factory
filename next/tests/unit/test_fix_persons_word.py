"""ORCH-634 and ORCH-636 (fix-persons-word): a person's ``not-a-gap`` reason
reaches the next run, and the spec-gap packet says what each choice does.

Two stops, both played through the real commands in worlds of the tests'
builders. The brownfield stop: a plan whose schedule sits at its gate's cap
with ``spec-gap.plan`` open, the checkpoint's own decision; the person
settles ``not-a-gap -- <reason>`` in a terminal, and the next plan survey
holds the reason as ``config.guidance`` — once, ended by a later stage entry
of the unit or a newer settlement, with the caller's own ``--guidance`` over
it. The greenfield stop: a feature cycle whose story draft returned blocked
with kind ``spec_gap``, the checkpoint opening ``spec-gap.feature``; the
settled reason rides the same way. The packet of a ``spec-gap`` decision
carries one line under each choice command, what the choice does to the run;
the blocked and finding packets read as they did before.

Standard library only, plus the shipped package.
"""

import io
import json
from pathlib import Path

from tests.design import design_path
from tests.unit import survey_plan_project as spp
from tests.unit.test_wf_plan_seam import dumped_plan_run

REASON = (
    "The story holds its criteria under a heading that is no criterion "
    "heading. Write each criterion under a heading like ### AC-1 "
    "(BC-1.01.006). No other change is asked."
)
OWN_GUIDANCE = "keep the drafted file and only re-heading the criteria"
RETRY_NOTE = "the retry's own note: run the schedule once more"
OTHER_NOTE = "another unit's reason must not arrive here"

#: The done list of the base at the brownfield stop, measured 2026-12-06 on
#: commit 71a383bc (the world ``capReportBlocked`` of the plan seam).
BASE_DONE = ["outline", "schedule", "schedule-scenarios-1",
             "schedule-scenarios-2", "write-1"]

#: The spec-gap choice lines, as packets.py prints them (the measured effect
#: of each choice; none is over 110 characters). The amend line is true for
#: both frames on the standard route and in a plan run: on a story's
#: spec-gap the story's next survey refuses and waits for the amendment run
#: (measured: exit 1, 'story S-9.01 waits on amendment CR-001', the status's
#: next = workflow feature {amend: true}); on a plan's or feature's own the
#: frame's next survey runs the frame — and, since ORCH-944, the line names
#: the fast route's refusal (1.0 keeps amendments out of a fast-route
#: cycle), the dead end every later run met at the route gate.
SPEC_GAP_LINES = {
    "amend": ("writes an amendment request; a story waits for the "
              "amendment run; refused on a fast route: descope, file again"),
    "not-a-gap": ("runs the frame's next step once more with your reason as "
                  "guidance and keeps every stage that is done"),
    # ORCH-2307: the descope line says the order that works — the bare
    # command at /vsdd-factory:feature closes the cycle with no release,
    # then the change filed again starts — and no longer says `at once`.
    "descope": ("takes the unit out; "
                "on a fast route the cycle closes with no release at "
                "/vsdd-factory:feature, then file again"),
}

#: The choice section of the blocked and finding packets, as the base printed
#: it (captured 2026-12-06 on commit 71a383bc); my change must not move a byte.
BLOCKED_TAIL = """
Settle with one of:
vsdd decide blocked.S-9.01 retry [-- note]
  - runs the blocked step once more with your note as guidance and keeps every stage that is done
vsdd decide blocked.S-9.01 direct -- <note>
  - runs the unit once more with your note in every task of the run that follows
vsdd decide blocked.S-9.01 descope [-- note]
  - takes the unit out of the cycle
A person settles this: type /vsdd-factory:decide blocked.S-9.01 <choice> in the session, or run vsdd decide blocked.S-9.01 <choice> in a terminal.
"""
FINDING_TAIL = """
Settle with one of:
vsdd decide finding.S-9.01 waive key=<value> [key=<value> ...] -- <note>
vsdd decide finding.S-9.01 waive-coverage item=<value> [item=<value> ...] -- <note>
vsdd decide finding.S-9.01 direct -- <note>
vsdd decide finding.S-9.01 descope [-- note]
A person settles this: type /vsdd-factory:decide finding.S-9.01 <choice> in the session, or run vsdd decide finding.S-9.01 <choice> in a terminal.
"""
SPEC_GAP_TAIL_ON_BASE = """
Settle with one of:
vsdd decide spec-gap.S-9.01 amend [-- note]
vsdd decide spec-gap.S-9.01 not-a-gap -- <note>
vsdd decide spec-gap.S-9.01 descope [-- note]
A person settles this: type /vsdd-factory:decide spec-gap.S-9.01 <choice> in the session, or run vsdd decide spec-gap.S-9.01 <choice> in a terminal.
"""


# ------------------------------------------------------------------ helpers ---


def _vsdd(root, *args, key="", tmp=None):
    """One in-process run of ``vsdd`` through the dispatcher."""
    from vsdd.cli import dispatch

    environ = {"HOME": str(tmp or root), "PYTHONDONTWRITEBYTECODE": "1"}
    if key:
        environ["VSDD_CALLER"] = key
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(root), *args], stdout=out, stderr=err,
                         stdin_tty=True, environ=environ)
    return code, out.getvalue(), err.getvalue()


def _world(tmp_path, name):
    """One fresh brownfield world: the plan at its gate's cap, the
    checkpoint's own ``spec-gap.plan`` open, its packet on disk."""
    home = Path(tmp_path) / name
    home.mkdir()
    pieces = dumped_plan_run(home, "capReportBlocked")
    root, cycle = pieces["root"], pieces["cycle"]
    packet = (root / ".factory" / "cycles" / cycle / "decisions"
              / "spec-gap.plan.md")
    assert packet.is_file(), "the checkpoint wrote no packet for spec-gap.plan"
    return root, cycle, home


def _decide_as_person(root, ident, choice, note, home=None):
    """The person's terminal settle: ``vsdd decide`` with no caller marker."""
    argv = ("decide", ident, choice)
    if note is not None:
        argv += ("--", note)
    return _vsdd(root, *argv, tmp=home)


def _clerk_survey(root, *extra, tmp=None):
    key = spp.caller_key(root, session="sess-clerk-fpw")
    code, out, err = _vsdd(root, "survey", *extra, "--json", key=key, tmp=tmp)
    data = json.loads(out) if out.strip() else {}
    return code, data, err


def _settle(root, ident, choice, note, *, values=(), now=None):
    """A settle through the record store, its stamp given where the order of
    two settlements in one world must be exact."""
    from vsdd.state.decisions import settle_decision

    settle_decision(root, ident, choice, list(values), note, "sess-fpw",
                    now=now)


def _open(root, cycle, kind, subject, *, reason=""):
    """One decision opened through the record store, as the checkpoint does."""
    from vsdd.state.decisions import decision_open

    decision_open(root, cycle=cycle, kind=kind, subject=subject,
                  packet=f"# {kind}.{subject}", reason=reason)


def _config(answer):
    return answer.get("config", {})


def _age_lock(root):
    """The live run's lock aged past its staleness, so the next survey takes
    a fresh one (the landed resurvey test's own arrangement)."""
    from vsdd.state.locks import lock_entries
    from vsdd.state.store import write_record

    entries = lock_entries(root)
    for entry in entries:
        entry["seen"] = "2026-11-01T00:00:00Z"
        entry["taken"] = "2026-11-01T00:00:00Z"
    write_record(root / ".factory" / "local" / "lock.json",
                 {"locks": entries}, cap=None, schema="lock")


# ---------------------------------------------------------------- the rides ---


def test_not_a_gap_reason_rides_once_then_ends(tmp_path):
    """The brownfield leg's shape (ORCH-634): the plan stopped at its gate's
    cap, ``spec-gap.plan`` open; the person settles ``not-a-gap`` with a
    reason of three sentences, and the next plan survey answers
    ``config.guidance`` equal to the reason, ``config.revise`` empty and the
    done list of the base. The caller's own ``--guidance`` wins where both
    stand. A survey after a stage entry of the unit holds no guidance."""
    root, cycle, home = _world(tmp_path, "ride")
    code, out, err = _decide_as_person(root, f"spec-gap.plan@{cycle}",
                                       "not-a-gap", REASON, home)
    assert code == 0, (out, err)
    code, answer, err = _clerk_survey(root, "plan", tmp=home)
    assert code == 0 and answer["ok"] is True, (answer, err)
    config = _config(answer)
    assert config["guidance"] == REASON, config
    assert config["revise"] == {}, config
    assert answer["done"] == BASE_DONE, answer["done"]

    _age_lock(root)
    own = spp.caller_key(root, session="sess-own-fpw")
    code, out, err = _vsdd(root, "survey", "plan",
                           "--guidance-uri", spp.encode(OWN_GUIDANCE),
                           "--json", key=own, tmp=home)
    answer = json.loads(out)
    assert answer["ok"] is True, answer
    assert _config(answer)["guidance"] == OWN_GUIDANCE, _config(answer)

    _age_lock(root)
    spp.stage_entry(root, cycle, "plan", "", "outline",
                    at="2026-12-31T00:00:00Z")
    code, answer, err = _clerk_survey(root, "plan", tmp=home)
    assert code == 0 and answer["ok"] is True, (answer, err)
    assert _config(answer)["guidance"] == "", _config(answer)


def test_newer_settlement_wins_or_ends(tmp_path):
    """A newer settlement of the unit's ends the ride (ORCH-634): a retry's
    note settled after the not-a-gap wins; a revise settled after it ends
    it (ORCH-206's rule, the second source under it). Turned round, the
    not-a-gap settled after a standing retry wins in its turn: the newest
    settlement of the two wins, whichever kind was settled first."""
    root, cycle, home = _world(tmp_path, "newer")
    _settle(root, f"spec-gap.plan@{cycle}", "not-a-gap", REASON,
            now="2026-12-30T00:00:00Z")
    _open(root, cycle, "blocked", "plan", reason="stuck")
    _settle(root, f"blocked.plan@{cycle}", "retry", RETRY_NOTE,
            now="2026-12-30T00:00:01Z")
    _code, answer, _err = _clerk_survey(root, "plan", tmp=home)
    assert _config(answer)["guidance"] == RETRY_NOTE, _config(answer)
    _age_lock(root)
    _open(root, cycle, "plan", "")
    _settle(root, f"plan@{cycle}", "revise", "take the wave apart",
            now="2026-12-30T00:00:02Z")
    _code, answer, _err = _clerk_survey(root, "plan", tmp=home)
    assert _config(answer)["guidance"] == "", _config(answer)

    root, cycle, home = _world(tmp_path, "newer-turned")
    _open(root, cycle, "blocked", "plan", reason="stuck")
    _settle(root, f"blocked.plan@{cycle}", "retry", RETRY_NOTE,
            now="2026-12-30T00:00:00Z")
    _settle(root, f"spec-gap.plan@{cycle}", "not-a-gap", REASON,
            now="2026-12-30T00:00:01Z")
    _code, answer, _err = _clerk_survey(root, "plan", tmp=home)
    assert _config(answer)["guidance"] == REASON, _config(answer)


def test_amend_and_descope_hand_nothing(tmp_path):
    """The other two choices do what they did (ORCH-634): ``amend`` writes
    its request and ``descope`` stores rejected, and neither hands a note to
    the next run — an amend's note, typed or not, is no direction."""
    root, cycle, home = _world(tmp_path, "amend")
    code, out, err = _decide_as_person(root, f"spec-gap.plan@{cycle}", "amend",
                                       "the contract gains the criterion", home)
    assert code == 0, (out, err)
    _code, answer, _err = _clerk_survey(root, "plan", tmp=home)
    assert _config(answer)["guidance"] == "", _config(answer)
    assert _config(answer)["revise"] == {}, _config(answer)

    root, cycle, home = _world(tmp_path, "descope")
    code, out, err = _decide_as_person(root, f"spec-gap.plan@{cycle}",
                                       "descope", None, home)
    assert code == 0, (out, err)
    _code, answer, _err = _clerk_survey(root, "plan", tmp=home)
    assert _config(answer)["guidance"] == "", _config(answer)
    assert _config(answer)["revise"] == {}, _config(answer)


def test_empty_note_settlement_hands_nothing(tmp_path):
    """The newest settlement governs whatever its note holds: a ``retry``
    settled after the not-a-gap with no note of its own — the front door
    refuses an empty not-a-gap reason, and a retry's note is optional —
    hands nothing, and no older note falls back to ride in its place."""
    root, cycle, home = _world(tmp_path, "empty")
    _settle(root, f"spec-gap.plan@{cycle}", "not-a-gap", REASON,
            now="2026-12-30T00:00:00Z")
    _open(root, cycle, "blocked", "plan", reason="stuck")
    _settle(root, f"blocked.plan@{cycle}", "retry", "",
            now="2026-12-30T00:00:01Z")
    _code, answer, _err = _clerk_survey(root, "plan", tmp=home)
    assert _config(answer)["guidance"] == "", _config(answer)


def test_blank_reason_hands_nothing(tmp_path):
    """A reason blank after ``strip()`` is no note (the round's bound: an
    empty reason hands nothing): the front door takes a whitespace-only
    ``not-a-gap`` reason, the newer settlement still governs — it ends an
    older note, and nothing falls back to ride in its place — and the
    survey hands nothing."""
    root, cycle, home = _world(tmp_path, "blank-door")
    code, out, err = _decide_as_person(root, f"spec-gap.plan@{cycle}",
                                       "not-a-gap", "   ", home)
    assert code == 0, (out, err)
    _code, answer, _err = _clerk_survey(root, "plan", tmp=home)
    assert answer["ok"] is True, answer
    assert _config(answer)["guidance"] == "", repr(_config(answer)["guidance"])

    root, cycle, home = _world(tmp_path, "blank-governs")
    _settle(root, f"spec-gap.plan@{cycle}", "not-a-gap", REASON,
            now="2026-12-30T00:00:00Z")
    _open(root, cycle, "spec-gap", "plan")
    _settle(root, f"spec-gap.plan@{cycle}", "not-a-gap", "   ",
            now="2026-12-30T00:00:01Z")
    _code, answer, _err = _clerk_survey(root, "plan", tmp=home)
    assert answer["ok"] is True, answer
    assert _config(answer)["guidance"] == "", repr(_config(answer)["guidance"])


def test_another_units_spec_gap_hands_nothing(tmp_path):
    """Another unit's spec-gap — here the story ``other``'s, read by no
    plan survey — hands nothing to this unit (ORCH-634, the ``owned``
    test). The frame's own decision is settled as ``descope`` — a choice
    that hands nothing — so the survey answers, and the foreign note is the
    only candidate a dropped ownership test would hand."""
    root, cycle, home = _world(tmp_path, "other")
    _open(root, cycle, "spec-gap", "other")
    _settle(root, f"spec-gap.other@{cycle}", "not-a-gap", OTHER_NOTE,
            now="2026-12-30T00:00:00Z")
    code, out, err = _decide_as_person(root, f"spec-gap.plan@{cycle}",
                                       "descope", None, home)
    assert code == 0, (out, err)
    _code, answer, _err = _clerk_survey(root, "plan", tmp=home)
    assert answer["ok"] is True, answer
    assert _config(answer)["guidance"] == "", _config(answer)


# ------------------------------------------------------------ the greenfield ---


def _green_world(tmp_path):
    """The greenfield leg's shape (ORCH-636): a feature cycle whose story
    draft returned blocked with kind ``spec_gap``; the step record is stored
    through the real store and the checkpoint run as the script runs it, so
    that ``spec-gap.feature`` is opened by the product."""
    from tests.unit import survey_build_project as sbp
    from tests.unit.state_fixtures import spec_file
    from vsdd.state import steps

    home = Path(tmp_path) / "green"
    home.mkdir()
    root = spp.make(home, brief=False, with_cycle=False)
    spec_file(root, ".factory/specs/product/contracts/1.01/BC-1.01.001.md",
              _CONTRACT)
    spec_file(root, ".factory/specs/product/subsystems/SS-01.md", _SUBSYSTEM)
    spec_file(root, ".factory/specs/product/capabilities/CAP-001.md",
              _CAPABILITY)
    sbp.tag_at_head(root)
    spp.release_baseline(root)
    key = spp.caller_key(root, session="sess-open-fpw")
    code, out, err = _vsdd(root, "survey", "feature", "--request-uri",
                           spp.encode("Add median to tally.stats"), "--json",
                           key=key, tmp=home)
    opened = json.loads(out)
    assert code == 0 and opened["ok"] is True, (out, err)
    record = {
        "step": {"run": opened["run_id"], "name": "story-draft",
                 "workflow": "feature", "subject": "", "attempt": 1,
                 "method": "story"},
        "status": "blocked",
        "summary": "the story draft stopped: the specification is silent",
        "head": sbp.head_of(root),
        "artifacts": [],
        "gates": [],
        "data": {},
        "blocked": {"kind": "spec_gap",
                    "reason": "no criterion heading on the stored criteria"},
    }
    steps.store_step(root, record, "vsdd-factory:story-writer", record["head"],
                     agent_id="ag-fpw")
    code, out, err = _vsdd(root, "checkpoint", "feature", "--run",
                           opened["run_id"], "--json",
                           key=spp.caller_key(root, session="sess-close-fpw"),
                           tmp=home)
    closed = json.loads(out)
    assert code == 0 and closed["ok"] is True, (out, err)
    assert [str(one["id"]).split("@", 1)[0]
            for one in closed["decisions"]] == ["spec-gap.feature"], closed
    return root, opened["cycle"], home


_CONTRACT = """\\
---
id: BC-1.01.001
title: The median of a list of numbers
status: draft
subsystem: SS-01
capability: CAP-001
origin: new
---

## Behavior

`tally.stats.median(values)` returns the median of the given values.

## Preconditions

`values` is any iterable of `int` or `float`, read once.

## Postconditions

A list passed in is unchanged.

## Invariants

Calling `median` has no effect outside its return value.

## Edge cases

One value returns that value.

## Test vectors

`[3, 1, 2]` gives `2`.
"""
_SUBSYSTEM = """\\
---
id: SS-01
title: Statistics
status: active
depends_on: ""
repo: ""
---

The statistics subsystem is the `tally` package.
"""
_CAPABILITY = """\\
---
title: Capabilities
---

# Domain: capabilities

## CAP-001: Order statistics

The package answers questions of order over any finite sequence.
"""


def test_greenfield_not_a_gap_rides_once_then_ends(tmp_path):
    """The story draft's blocked spec_gap, the checkpoint's own decision, the
    person's ``not-a-gap``: the next feature survey holds the reason as
    ``config.guidance`` with the done list of the base, and the survey after
    the step's stage entry holds none (ORCH-636)."""
    root, cycle, home = _green_world(tmp_path)
    code, out, err = _decide_as_person(root, f"spec-gap.feature@{cycle}",
                                       "not-a-gap", REASON, home)
    assert code == 0, (out, err)
    _code, answer, _err = _clerk_survey(root, "feature", tmp=home)
    assert answer["ok"] is True, answer
    config = _config(answer)
    assert config["guidance"] == REASON, config
    assert config["revise"] == {}, config
    assert answer["done"] == [], answer["done"]
    spp.stage_entry(root, cycle, "feature", "", "checks",
                    at="2026-12-31T00:00:00Z")
    _code, answer, _err = _clerk_survey(root, "feature", tmp=home)
    assert answer["ok"] is True, answer
    assert _config(answer)["guidance"] == "", _config(answer)


def _story_review_world(tmp_path):
    """The story world of the review loop (ORCH-636 part (c)): a story whose
    review verdict blocked with reason ``spec_gap``, the checkpoint's own
    ``spec-gap.<story>`` open — the world of
    ``test_review_loop_spec_gap_rides_too``."""
    from tests.unit import story_progress, story_ready
    from vsdd.state import story_unit

    home = Path(tmp_path) / "review"
    home.mkdir()
    root = story_ready.make_project(home)
    key = story_ready.write_caller(root)
    environ = {"HOME": str(home), "VSDD_CALLER": key}
    code, out, err = story_ready.run_vsdd(
        root, "survey", "story", "--subject", story_progress.STORY, "--json",
        environ=environ)
    assert code == 0, (out, err)
    run_id = json.loads(out)["run_id"]

    story_progress.step(root, run_id, "review-a", method="review-story-diff",
                        agent_type="vsdd-factory:adversary", loop_no=1,
                        pass_no=1, data={
                            "reviewed_sha": story_progress.head(root),
                            "findings": [], "claim_checks": [],
                            "coverage": []})
    original = story_unit.tool_verdict
    story_unit.tool_verdict = lambda project, story: {
        "outcome": "blocked", "reason": "spec_gap", "passes": 0,
        "rounds_used": 1}
    try:
        code, out, err = story_ready.run_vsdd(
            root, "checkpoint", "story", "--run", run_id, "--json",
            environ=environ)
    finally:
        story_unit.tool_verdict = original
    closed = json.loads(out)
    assert code == 0 and closed["ok"] is True, (out, err)
    assert [str(one["id"]).split("@", 1)[0]
            for one in closed["decisions"]] == [
                f"spec-gap.{story_progress.STORY}"], closed
    return root, story_progress.CYCLE, home, environ


def test_review_loop_spec_gap_rides_too(tmp_path):
    """A spec-gap a review loop raised — the story's verdict blocked with
    reason ``spec_gap`` — is the story's own decision (the bare id's suffix
    is the unit): its ``not-a-gap`` reason rides to the story's next run by
    the same ownership rule (ORCH-636 part (c)), measured and held. The
    survey answers it twice, and the two roads are not the same road:
    ``units[0].guidance`` is the one the story's task holds — story.js
    prints 'Direction from the person' from it, and did so on the base
    already — while ``config.guidance`` is the survey's own answer, read
    by no task of story.js."""
    from tests.unit import story_progress, story_ready

    root, cycle, home, environ = _story_review_world(tmp_path)
    _settle(root, f"spec-gap.{story_progress.STORY}@{cycle}",
            "not-a-gap", REASON, now="2026-12-30T00:00:00Z")
    code, out, err = story_ready.run_vsdd(
        root, "survey", "story", "--subject", story_progress.STORY, "--json",
        environ=environ)
    answer = json.loads(out)
    assert answer["ok"] is True, answer
    assert _config(answer)["guidance"] == REASON, _config(answer)
    assert answer["units"], answer
    assert answer["units"][0]["guidance"] == REASON, answer["units"][0]


# ------------------------------------------------------------------- packets ---


def test_packet_lines_under_each_spec_gap_choice(tmp_path):
    """The written packet of a spec-gap decision holds, under each of its
    three commands, one line of what the choice does to the run (ORCH-634);
    each line is within the 110 characters the round allows. The amend line
    is read against the play: amend on a story's spec-gap — the world of
    ``test_review_loop_spec_gap_rides_too``, settled by the person — and
    the story's next survey refuses, waiting for the amendment run, with
    the status naming the feature workflow's amend."""
    from vsdd.state.packets import render

    root = _packet_world(tmp_path)
    _summary, packet = render(
        "spec-gap", "S-9.01",
        {"kind": "spec-gap", "id": "spec-gap.S-9.01", "reason": "",
         "summary": "the review found a specification gap",
         "detail": "a step reported the gap", "open": True},
        root=root)
    for verb, line in SPEC_GAP_LINES.items():
        command = {"amend": "amend [-- note]",
                   "not-a-gap": "not-a-gap -- <note>",
                   "descope": "descope [-- note]"}[verb]
        needle = f"vsdd decide spec-gap.S-9.01 {command}\n  - {line}"
        assert needle in packet, packet
        assert len(line) <= 110, verb

    from tests.unit import story_progress, story_ready

    root, cycle, home, environ = _story_review_world(tmp_path)
    code, out, err = _decide_as_person(
        root, f"spec-gap.{story_progress.STORY}@{cycle}", "amend",
        "the contract gains the criterion", home)
    assert code == 0, (out, err)
    code, out, err = story_ready.run_vsdd(
        root, "survey", "story", "--subject", story_progress.STORY,
        "--json", environ=environ)
    held = json.loads(out)
    assert code != 0 and held["ok"] is False, held
    assert "waits on amendment" in held["error"], held
    assert held["next"] == {"kind": "workflow", "command": "feature",
                            "args": {"amend": True}}, held
    code, out, err = story_ready.run_vsdd(root, "status", "--json",
                                          environ=environ)
    assert code == 0, (out, err)
    assert json.loads(out)["next"] == {"kind": "workflow",
                                       "command": "feature",
                                       "args": {"amend": True}}
    # The line says what the play shows, and no other line does.
    assert "a story waits for the amendment run" in SPEC_GAP_LINES["amend"]


def test_blocked_and_finding_packets_read_as_on_the_base(tmp_path):
    """The blocked and finding packets are untouched, byte for byte on the
    choice section (ORCH-634: no choice added, dropped or renamed)."""
    from vsdd.state.packets import render

    root = _packet_world(tmp_path)
    _summary, blocked = render(
        "blocked", "S-9.01",
        {"kind": "blocked", "id": "blocked.S-9.01", "reason": "reviewer",
         "summary": "a reviewer returned blocked",
         "detail": "the review verdict is blocked: reviewer_blocked",
         "open": True},
        root=root)
    assert blocked.split("## How to decide", 1)[1] == BLOCKED_TAIL
    _summary, finding = render(
        "finding", "S-9.01",
        {"kind": "finding", "id": "finding.S-9.01", "reason": "",
         "summary": "the review loop ended blocked at the cap",
         "detail": "the review verdict is blocked: cap", "open": True},
        root=root)
    assert finding.split("## How to decide", 1)[1] == FINDING_TAIL


def _packet_world(tmp_path):
    """One story-ready project for the packet renders."""
    from tests.unit import story_ready
    from tests.unit.caller_markers import shipped
    from vsdd.state import steps

    # Outside pytest's session fixture nothing bends the store's verdict
    # default; render reads records only, so the bend is harmless here.
    steps.store_step.__kwdefaults__["origin"] = shipped()
    home = Path(tmp_path) / "packets"
    home.mkdir()
    return story_ready.make_project(home)


# ---------------------------------------------------------------------- page ---


def test_page_sentences_name_the_choice_word_and_guidance():
    """The human-stops page says, at the spec-gap stop, that the reason of
    ``not-a-gap`` is the next run's guidance, once, as a retry's note is
    (ORCH-634); and the page's promise about choice lines still stands."""
    page = design_path("topics/human-stops.md").read_text(encoding="utf-8")
    assert len(page.encode("utf-8")) < 16_384, len(page.encode("utf-8"))
    section = page.split("- `spec-gap`", 1)[1].split("- `blocked`", 1)[0]
    flat = " ".join(section.split())
    assert "`not-a-gap`" in flat, flat
    assert "guidance" in flat, flat
    assert "once" in flat, flat
    assert "retry" in flat, flat
    # The spec-gap packet's choices carry their line: the page's promise that
    # no choice command stands without its line reads on this kind too.
    whole = " ".join(page.split())
    assert "The packet holds no choice command without its line" in whole, whole
