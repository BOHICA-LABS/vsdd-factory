"""The round co-final-product-196: ORCH-790 — the note a person types with
`retry` at a story's blocked decision reaches the story's task through the
unit's ``guidance`` (topics/story-script.md; plan survey.md 3.5).

Measured on the base e4198ce0 through the real ``vsdd survey``,
``vsdd checkpoint`` and ``vsdd decide`` (2026-12-07): in a wave run the
survey answered ``config.guidance`` ``''`` and the unit's guidance ``''``;
in a story run of its own it answered ``config.guidance`` with the note
while the unit's guidance stayed ``''`` — and the story script reads no
``config.guidance`` at all, so the note reached no task in either world.
The fix calls :func:`vsdd.state.surveys.done.retry_guidance` — the reader
ORCH-206 gave the frame — where ``state/story_unit.py::unit_decisions``
builds the unit's guidance, guarded off while a ``finding`` decision
blocks: the script reads the pair ``(guidance, blocked.kind 'finding')``
as a person's direct, and a retry is no direct. A revise's note wins
where both stand: the blocking decision's own answer is the newer word.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from tests.unit import story_progress, story_ready
from tests.unit import survey_build_project as sbp
from tests.unit.story_ready import make_project as make_story_project

STORY = story_progress.STORY  # S-9.01
CYCLE = story_progress.CYCLE  # c-1
NOTE = "THE NOTE OF THE RETRY"
DIRECT = "THE PERSON'S DIRECT"
_LATER = "2040-01-01T00:00:00Z"

NO_RED = ["fewer than half of the non-exempt new tests are red (0 of 7)", "no red test"]

NEXT = Path(__file__).resolve().parents[2]
SCENARIO_MJS = NEXT / "tests" / "workflows" / "story_scenario.mjs"

# The one-driver script the sentence test runs: it hands the scenario
# harness's ``runStory`` the unit the real survey answered and counts, per
# call, how often the shipped script wrote the person's sentence into the
# prompt. Nothing of story.js or of its test files is changed by it.
_DRIVER_MJS = """\
import fs from 'node:fs'
import { pathToFileURL } from 'node:url'

const [scenarioPath, unitPath] = process.argv.slice(2)
const { runStory } = await import(pathToFileURL(scenarioPath).href)
const raw = JSON.parse(fs.readFileSync(unitPath, 'utf8'))
// The sentence story.js builds from the unit's own key — the one place the
// person's word enters a builder's and reviewer's task — counted where the
// shipped script wrote it.
const needle = `Direction from the person: ${raw.guidance}.`
const run = await runStory({ unit: raw })
const calls = (run.calls || []).map((c) => ({
  label: c.label,
  agent_type: c.agentType,
  count: c.prompt ? c.prompt.split(needle).length - 1 : -1,
}))
process.stdout.write(JSON.stringify({
  guidance: raw.guidance,
  error: run.error ? String(run.error.message || run.error) : null,
  calls,
}) + '\\n')
"""


# --------------------------------------------------------------- the worlds ---


def _caller(root) -> dict:
    key = story_ready.write_caller(root)
    return {"HOME": str(Path(root).parent), "VSDD_CALLER": key}


def _survey(root, frame: str, subject: bool = True) -> tuple[int, dict, str]:
    args = ["survey", frame]
    if subject:
        args += ["--subject", STORY]
    code, out, err = story_ready.run_vsdd(
        root, *args, "--json", environ=_caller(root))
    data = json.loads(out) if out.strip() else {}
    return code, data, err


def _checkpoint(root, frame: str, run: str) -> tuple[int, dict, str]:
    code, out, err = story_ready.run_vsdd(
        root, "checkpoint", frame, "--run", run, "--json",
        # A run command: a fresh shipped marker per call (ORDER 1.2, rule 2).
        environ={"HOME": str(Path(root).parent),
                 "VSDD_CALLER": story_ready.write_caller(root)})
    data = json.loads(out) if out.strip() else {}
    return code, data, err


def _decide_person(root, *args: str) -> tuple[int, dict, str]:
    """The person's own terminal shape: no caller marker."""
    from tests.unit.test_fix_feature_dead_end import _person_cli

    return _person_cli(root, *args)


def _blocked_tests_step(root, run: str) -> None:
    """The tests step stored blocked, kind conflict, behind a failed red
    entry — the cell the finding measured."""
    story_progress.step(
        root, run, "tests", status="blocked", method="failing-tests",
        gates=[story_progress.gate_entry("red", sbp.head_of(root),
                                         passed=False, failures=NO_RED)],
        blocked={"kind": "conflict", "reason": "the story is already delivered",
                 "question": "Close the story as already delivered?"},
        summary="tests blocked", agent_type="vsdd-factory:test-writer",
        head_sha=sbp.head_of(root))


def _story_world(tmp_path) -> Path:
    """A story run of its own that stops blocked: the checkpoint has
    opened ``blocked.<story>``."""
    root = make_story_project(tmp_path / "story-run")
    code, data, err = _survey(root, "story")
    assert code == 0, (code, data, err)
    _blocked_tests_step(root, data["run_id"])
    code, closed, err = _checkpoint(root, "story", data["run_id"])
    assert code == 0, (code, closed, err)
    return root


def _wave_world(tmp_path) -> Path:
    """A wave run of one story that stops blocked: the checkpoint has
    opened ``blocked.<story>``."""
    root = sbp.make(tmp_path / "wave-run")
    sbp.plan_waves(root, {"W-01": [STORY]})
    sbp.admit(root)
    code, data, err = _survey(root, "wave", subject=False)
    assert code == 0, (code, data, err)
    _blocked_tests_step(root, data["run_id"])
    code, closed, err = _checkpoint(root, "wave", data["run_id"])
    assert code == 0, (code, closed, err)
    return root


def _unit_of(data: dict) -> dict:
    units = [u for u in (data.get("units") or []) if u.get("id") == STORY]
    assert units, data
    return units[0]


# ---------------------------------------------------------------- the tests ---


def test_the_note_of_a_retry_stands_in_a_story_run_unit(tmp_path):
    """A story run of its own, after a real `vsdd decide blocked.<story>
    retry -- <note>`: the note stands in the unit's guidance, once."""
    root = _story_world(tmp_path)
    code, said, err = _decide_person(root, "decide", f"blocked.{STORY}",
                                     "retry", "--", NOTE)
    assert code == 0, (code, said, err)
    code, data, err = _survey(root, "story")
    assert code == 0, (code, data, err)
    unit = _unit_of(data)
    assert unit["guidance"] == NOTE, unit  # stands, and stands once


def test_the_note_of_a_retry_stands_in_a_wave_run_unit(tmp_path):
    """A wave run of one story, after the same real decide: the note
    stands in the unit's guidance — where a wave usually runs."""
    root = _wave_world(tmp_path)
    code, said, err = _decide_person(root, "decide", f"blocked.{STORY}",
                                     "retry", "--", NOTE)
    assert code == 0, (code, said, err)
    code, data, err = _survey(root, "wave", subject=False)
    assert code == 0, (code, data, err)
    unit = _unit_of(data)
    assert unit["guidance"] == NOTE, unit  # stands, and stands once


def _run_story_scenario(tmp_path, unit: dict) -> dict:
    """The shipped story script driven once by the scenario harness
    (tests/workflows/story_scenario.mjs, read only) on ``unit`` — the unit
    the real survey answered. Answers the parsed run: ``error`` and the
    calls, each with how often the person's sentence stands in its
    prompt."""
    driver = tmp_path / "story_sentence_driver.mjs"
    driver.write_text(_DRIVER_MJS, encoding="utf-8")
    unit_file = tmp_path / "surveyed_unit.json"
    unit_file.write_text(json.dumps(unit), encoding="utf-8")
    done = subprocess.run(
        ["node", str(driver), str(SCENARIO_MJS), str(unit_file)],
        capture_output=True, text=True, timeout=120)
    assert done.returncode == 0, (done.returncode, done.stdout, done.stderr)
    return json.loads(done.stdout)


def test_the_task_sentence_holds_the_note_once(tmp_path):
    """The shipped story script, driven by the scenario harness on the unit
    the real survey answered, holds 'Direction from the person: <note>.'
    exactly once in every builder's and reviewer's prompt (story.js and its
    test files are read to the round: no line of them changes)."""
    root = _story_world(tmp_path)
    code, said, err = _decide_person(root, "decide", f"blocked.{STORY}",
                                     "retry", "--", NOTE)
    assert code == 0, (code, said, err)
    code, data, err = _survey(root, "story")
    assert code == 0, (code, data, err)
    unit = _unit_of(data)
    assert unit["guidance"] == NOTE, unit
    answer = _run_story_scenario(tmp_path, unit)
    assert answer["error"] is None, answer
    steps = [c for c in answer["calls"]
             if c["agent_type"] != "vsdd-factory:clerk"]
    assert steps, answer  # the run dispatched the story's steps
    assert any("review-" in c["label"] for c in steps), answer
    for call in steps:
        assert call["count"] == 1, call


def test_the_note_ends_at_the_story_next_stage_entry(tmp_path):
    """Once per settled decision: a stage entry of the story's closure
    stamped after the settlement ends the note (the reader's own rule)."""
    root = _story_world(tmp_path)
    code, said, err = _decide_person(root, "decide", f"blocked.{STORY}",
                                     "retry", "--", NOTE)
    assert code == 0, (code, said, err)
    from vsdd.state.cycles import closure_update
    from vsdd.state.story_unit import unit_decisions

    def later_stage_entry(record: dict) -> None:
        stages = record.get("stages") or {}
        entry = stages.get("tests") or {}
        entry["at"] = _LATER  # the entry a later stage's close writes
        stages["tests"] = entry
        record["stages"] = stages

    closure_update(root, CYCLE, "story", STORY, later_stage_entry)
    assert unit_decisions(root, CYCLE, STORY)["guidance"] == ""
    code, data, err = _survey(root, "story")
    assert code == 0, (code, data, err)
    assert _unit_of(data)["guidance"] == "", _unit_of(data)


def test_a_newer_settlement_ends_the_note_and_a_revise_note_wins(tmp_path):
    """A settle of the story's newer than the retry's ends the retry note
    (the reader's own rule), and the revise's note wins where both stand:
    the person's direct is the word the unit carries."""
    root = _story_world(tmp_path)
    code, said, err = _decide_person(root, "decide", f"blocked.{STORY}",
                                     "retry", "--", NOTE)
    assert code == 0, (code, said, err)
    from vsdd.state.decisions import decision_open, settle_decision

    decision_open(root, cycle=CYCLE, kind="finding", packet="# finding\n",
                  subject=STORY, reason="the review names one")
    settled = settle_decision(root, f"finding.{STORY}", "direct", [],
                              DIRECT, story_ready.SESSION, now=_LATER)
    assert settled.get("status") == "revise", settled
    from vsdd.state.cycles import closure_update

    closure_update(root, CYCLE, "story", STORY,
                   lambda record: record.update({"decision": f"finding.{STORY}"}))
    code, data, err = _survey(root, "story")
    assert code == 0, (code, data, err)
    unit = _unit_of(data)
    assert unit["guidance"] == DIRECT, unit  # the newer word, not the retry's
    assert NOTE not in str(unit["guidance"]), unit


def test_a_blank_note_hands_nothing(tmp_path):
    """A note blank after strip() is no note: the settlement governs and
    hands nothing (the reader's own rule, through the real decide)."""
    root = _story_world(tmp_path)
    code, said, err = _decide_person(root, "decide", f"blocked.{STORY}",
                                     "retry", "--", "   ")
    assert code == 0, (code, said, err)
    code, data, err = _survey(root, "story")
    assert code == 0, (code, data, err)
    assert _unit_of(data)["guidance"] == "", _unit_of(data)


def test_a_settled_retry_hands_nothing_while_a_finding_blocks(tmp_path):
    """A settled retry with a finding decision named by the closure hands
    nothing: the script reads the pair (guidance, blocked.kind 'finding')
    as a person's direct, and a retry is no direct. The wave's survey is
    where a member with an open decision still gets its unit built."""
    root = _wave_world(tmp_path)
    code, said, err = _decide_person(root, "decide", f"blocked.{STORY}",
                                     "retry", "--", NOTE)
    assert code == 0, (code, said, err)
    from vsdd.state.cycles import closure_update
    from vsdd.state.decisions import decision_open

    decision_open(root, cycle=CYCLE, kind="finding", packet="# finding\n",
                  subject=STORY, reason="the review names one")
    closure_update(root, CYCLE, "story", STORY,
                   lambda record: record.update({"decision": f"finding.{STORY}"}))
    code, data, err = _survey(root, "wave", subject=False)
    assert code == 0, (code, data, err)
    unit = _unit_of(data)
    assert unit["blocked"]["kind"] == "finding", unit
    assert unit["guidance"] == "", unit


def test_a_direct_answers_as_today(tmp_path):
    """The revise family answers as on the base: the unit carries the
    direct's note, once the person has answered and the survey runs on."""
    root = _story_world(tmp_path)
    code, said, err = _decide_person(root, "decide", f"blocked.{STORY}",
                                     "direct", "--", DIRECT)
    assert code == 0, (code, said, err)
    code, data, err = _survey(root, "story")
    assert code == 0, (code, data, err)
    assert _unit_of(data)["guidance"] == DIRECT, _unit_of(data)


def test_the_note_of_a_retry_stands_in_a_feature_run_unit(tmp_path):
    """One test through each survey that hands a story after a settled
    retry — the fast-route feature survey: after the person's real
    `vsdd decide blocked.<story>@<cycle> retry -- <note>` the story unit's
    guidance is the note (measured '' on the base e4198ce0, the note at the
    fix, 2026-12-08)."""
    from tests.unit.test_fix_feature_dead_end import (
        _survey as feature_survey,
        _world,
    )
    from vsdd.state.cycles import closure_update
    from vsdd.state.decisions import decision_open

    root, cid = _world(tmp_path, name="feature-retry")
    decision_open(root, cycle=cid, kind="blocked", packet="# blocked\n",
                  subject=STORY, reason="stuck")
    closure_update(root, cid, "story", STORY,
                   lambda record: record.update({"decision": f"blocked.{STORY}"}))
    code, said, err = _decide_person(root, "decide", f"blocked.{STORY}@{cid}",
                                     "retry", "--", NOTE)
    assert code == 0, (code, said, err)
    code, data, err = feature_survey(root)
    assert code == 0, (code, data, err)
    assert _unit_of(data)["guidance"] == NOTE, _unit_of(data)


def test_the_note_of_a_retry_stands_in_a_maintain_run_unit(tmp_path):
    """One test through each survey that hands a story after a settled
    retry — the maintain survey, over a story unit of the maintenance
    cycle: after the person's real decide the story unit's guidance is the
    note (measured at the fix, 2026-12-08)."""
    from tests.unit import wf_maintain_project as wmp
    from vsdd.state.cycles import closure_update
    from vsdd.state.decisions import decision_open

    root = wmp.make(tmp_path / "maintain-run", product_cycle=False)
    cid = wmp.maintenance_cycle(root)
    sbp.admit(root, cid, STORY, admitted_by="r-old")
    decision_open(root, cycle=cid, kind="blocked", packet="# blocked\n",
                  subject=STORY, reason="stuck")
    closure_update(root, cid, "story", STORY,
                   lambda record: record.update({"decision": f"blocked.{STORY}"}))
    code, said, err = _decide_person(root, "decide", f"blocked.{STORY}@{cid}",
                                     "retry", "--", NOTE)
    assert code == 0, (code, said, err)
    code, data, err = wmp.survey(root)
    assert code == 0, (code, data, err)
    assert _unit_of(data)["guidance"] == NOTE, _unit_of(data)


def test_a_newer_settlement_the_closure_does_not_name_ends_the_note(tmp_path):
    """'Not after a newer settlement', measured through the unit: a
    revise-family settlement newer than the retry ends the note even while
    the closure still names the blocked decision — the survey's unit
    answers '' (the reader's own newer-settlement end; the row
    B3-the-newer-settlement-end-dropped holds this test red)."""
    root = _story_world(tmp_path)
    code, said, err = _decide_person(root, "decide", f"blocked.{STORY}",
                                     "retry", "--", NOTE)
    assert code == 0, (code, said, err)
    from vsdd.state.decisions import decision_open, settle_decision

    decision_open(root, cycle=CYCLE, kind="finding", packet="# finding\n",
                  subject=STORY, reason="the review names one")
    settle_decision(root, f"finding.{STORY}", "direct", [],
                    DIRECT, story_ready.SESSION, now=_LATER)
    code, data, err = _survey(root, "story")
    assert code == 0, (code, data, err)
    assert _unit_of(data)["guidance"] == "", _unit_of(data)


def test_a_settled_retry_hands_nothing_beside_a_waived_finding_the_closure_names(tmp_path):
    """The guard reads the block's kind, not whether it is open: a finding
    settled ``waive`` by key, which the story's closure still names, blocks
    as the kind ``finding`` with ``open`` false, and a settled retry's note
    is not handed beside it — the script would read the pair (guidance,
    blocked.kind 'finding') as a person's direct. The waive is written here
    through the store's own ``settle_decision`` under the test's session id
    (the record reads settled by a session); the person's real ``vsdd decide
    finding.<story> waive key=F-1 -- <reason>`` at a terminal gives the same
    unit (measured by the repair's reviewer and by the repairer). A waive is
    no revise-family settlement, so the reader's own newer-settlement end
    does not take the note away here: the guard alone does (the row
    B4-the-finding-guard-narrowed-to-an-open-finding holds this test red;
    with that break every other test of this file passes)."""
    root = _wave_world(tmp_path)
    code, said, err = _decide_person(root, "decide", f"blocked.{STORY}",
                                     "retry", "--", NOTE)
    assert code == 0, (code, said, err)
    from vsdd.state.cycles import closure_update
    from vsdd.state.decisions import decision_open, settle_decision

    decision_open(root, cycle=CYCLE, kind="finding", packet="# finding\n",
                  subject=STORY, reason="the review names one")
    settled = settle_decision(root, f"finding.{STORY}", "waive", [("key", "F-1")],
                              "the reason", story_ready.SESSION, now=_LATER)
    assert settled.get("status") == "approved", settled
    closure_update(root, CYCLE, "story", STORY,
                   lambda record: record.update({"decision": f"finding.{STORY}"}))
    code, data, err = _survey(root, "wave", subject=False)
    assert code == 0, (code, data, err)
    unit = _unit_of(data)
    assert unit["blocked"] == {"kind": "finding", "decision": f"finding.{STORY}",
                               "open": False}, unit
    assert unit["guidance"] == "", unit


def test_a_settled_retry_hands_nothing_beside_an_open_finding_the_closure_does_not_name(tmp_path):
    """The guard asks the block's kind, not the closure's pointer: with a
    settled retry's note, an open finding and a closure that names no
    decision, the first open decision blocks — the finding, ``open`` true —
    and the note is not handed beside it: the script would read the pair
    (guidance, blocked.kind 'finding') as a person's direct. The closure's
    pointer is taken away here by the test's own hand (the story checkpoint
    writes it when it opens a decision). The row
    B5-the-finding-guard-only-where-the-closure-names-the-finding holds this
    test red; with that break every other test of this file passes."""
    root = _wave_world(tmp_path)
    code, said, err = _decide_person(root, "decide", f"blocked.{STORY}",
                                     "retry", "--", NOTE)
    assert code == 0, (code, said, err)
    from vsdd.state.cycles import closure_update
    from vsdd.state.decisions import decision_open

    decision_open(root, cycle=CYCLE, kind="finding", packet="# finding\n",
                  subject=STORY, reason="the review names one")
    closure_update(root, CYCLE, "story", STORY,
                   lambda record: record.update({"decision": ""}))
    code, data, err = _survey(root, "wave", subject=False)
    assert code == 0, (code, data, err)
    unit = _unit_of(data)
    assert unit["blocked"] == {"kind": "finding", "decision": f"finding.{STORY}",
                               "open": True}, unit
    assert unit["guidance"] == "", unit


def test_a_settled_retry_hands_nothing_beside_a_finding_opened_the_products_way(tmp_path):
    """The guard holds in the world the product itself makes: the finding is
    opened through ``packets.open_decision`` with the story checkpoint's own
    row for a review loop that ended blocked at its cap
    (``unit_outcome.VERDICT_ROWS["cap"]``), settled by the person's real
    ``vsdd decide finding.<story> <choice> <value> -- <reason>`` at a
    terminal, and named by the story's closure as the checkpoint writes it.
    Why the reason matters: that row's reason is the empty text, so the
    record the product writes holds none, while the three tests above open
    their finding with a reason no path of the product writes — a guard that
    asked for a reason fired in each of them and in no world of the product
    (the row B6-the-finding-guard-only-where-the-record-holds-a-reason holds
    this test red; with that break every other test of this file passes).
    Both approved choices of a finding are played, ``waive`` and
    ``waive-coverage``: each record reads approved, settled by a terminal;
    the unit reads blocked of the kind ``finding`` with ``open`` false, and
    a settled retry's note is not handed beside it."""
    from vsdd.state import packets, unit_outcome
    from vsdd.state.cycles import closure_update
    from vsdd.state.decisions import decision_read

    kind, reason, summary = unit_outcome.VERDICT_ROWS["cap"]
    assert (kind, reason) == ("finding", ""), unit_outcome.VERDICT_ROWS["cap"]
    for choice, value in (("waive", "key=F-1"), ("waive-coverage", "item=AC-1")):
        world = tmp_path / choice
        world.mkdir()
        root = _wave_world(world)
        code, said, err = _decide_person(root, "decide", f"blocked.{STORY}",
                                         "retry", "--", NOTE)
        assert code == 0, (choice, code, said, err)
        code, data, err = _survey(root, "wave", subject=False)
        assert code == 0, (choice, code, data, err)
        row = unit_outcome._decision_row(
            kind, f"{kind}.{STORY}", reason, summary,
            "the review verdict is blocked: cap")
        packets.open_decision(root, cycle=CYCLE, story=STORY, decision=row,
                              run=data["run_id"])
        code, said, err = _decide_person(root, "decide", f"finding.{STORY}",
                                         choice, value, "--", "the reason")
        assert code == 0, (choice, code, said, err)
        stored = decision_read(root, f"finding.{STORY}@{CYCLE}")
        assert (stored.get("reason", ""), stored["status"], stored["choice"],
                stored["settled_by"]) == ("", "approved", choice, "terminal"), stored
        closure_update(root, CYCLE, "story", STORY,
                       lambda closure: closure.update({"decision": f"finding.{STORY}"}))
        code, data, err = _survey(root, "wave", subject=False)
        assert code == 0, (choice, code, data, err)
        unit = _unit_of(data)
        assert unit["blocked"] == {"kind": "finding", "decision": f"finding.{STORY}",
                                   "open": False}, (choice, unit)
        assert unit["guidance"] == "", (choice, unit)
