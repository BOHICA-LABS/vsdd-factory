"""co-final-product-299: the verify seam's close-out round.

ORCH-1395: the verify survey's own admission — a fix story an ended verify
run admitted and did not deliver is handed by the next run's units, admitted
into the run it hands with, where on the base the survey answered no units
and no command of the script took the story up. ORCH-1545 (R1 to R4): the
verify's close, the release gate and the release frame's close refuse, with
the story's id and the person's way out named, while a story unit the cycle
admitted is open and not descoped; a descoped fix story is said in the
release decision's packet with the finding it was admitted for. The script's
half (the fix round's claims, the claim-check reading, the take-up route) is
measured by the node test beside this file
(tests/workflows/verify_open_fix_story.test.mjs), the reds of the product
lines by next/tests/unit/co_final_product_299_breaks.json.
"""

from __future__ import annotations

import json
import re
import subprocess
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.doubles.gh import control
from tests.unit import story_progress
from tests.unit import survey_build_project as sbp
from tests.unit import test_fix_frame_descope_pr as pr_world
from tests.unit import verdicts_rest_fixtures as support
from tests.unit.survey_plan_project import caller_key

STORY, CYCLE, WAVE = story_progress.STORY, story_progress.CYCLE, "w1"
#: The undelivered fix story of the ended verify run (the leg's S-0.03).
FIX = "S-9.02"

MAIN = ("Main Session", "main@example.test")
STAGE = ("Stage Agent", "stage@example.test")


def _prepare(tmp_path, monkeypatch, *, standing: dict | None = None) -> Path:
    """The verify-ready project of the landed frames tests: the plan closed,
    the wave closed, the wave story admitted and delivered (a closed wave's
    own premise), the release gate standing."""
    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {WAVE: [STORY]})
    sbp.admit(root, CYCLE, STORY)
    sbp.deliver(root, CYCLE, STORY)
    sbp.wave_closed(root, WAVE)
    sbp.gr_stand_in(monkeypatch, standing={
        "ok": True, "error": "", "cycle": CYCLE, "sha": sbp.head_of(root),
        "base": "", "route": "standard", "required": (), "checks": {},
        "out_of_date": [], "complete": True, "proven": [], "flaky": [],
    } if standing is None else standing)
    return root


def _write_fix_story(root, story: str = FIX, cycle: str = CYCLE,
                     source: str = "code:leg", repo: str = "") -> None:
    """A real fix-story artifact, frontmatter as ``gates/fixstories.py``
    writes it (the finding's key the ``source``), and its admitted closure
    with no merge — the state a fix round of an ended verify run leaves.
    With ``repo`` the story names its hub member in its frontmatter, as a
    member's story file does (the hub cell alone asks for it)."""
    rel = f".factory/stories/E-{story[2:].split('.', 1)[0]}/{story}.md"
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join([
        "---",
        f"id: {story}",
        'title: "Fix code:leg integration findings (test)"',
        "status: draft",
        f"cycle: {cycle}",
        "kind: fix",
        "priority: P0",
        "criticality: high",
        "contracts: []",
        f'source: "{source}"',
        *([f"repo: {repo}"] if repo else []),
        "---",
        "",
        "## Acceptance criteria",
        "",
        "### AC-1",
        "",
        "The defect the finding names is gone.",
        "",
    ]) + "\n", encoding="utf-8")

    from vsdd.state.cycles import closure_update

    def admit(record: dict) -> None:
        record["admitted_by"] = "r-old"
        record.setdefault("position", "ready")
        record.setdefault("delivery", {})["run"] = "r-old"

    closure_update(root, cycle, "story", story, admit)


def _ended_verify_run(root, *, now: str = "2026-01-01T00:00:01Z") -> str:
    """One ended verify run of the cycle, through the real store, its own
    opening stamp given (C2-1: the world's three runs may not share a whole
    second — runs with equal starts have no defined order, ORCH-993)."""
    from vsdd.state.runs import run_end, run_open

    record = run_open(root, workflow="verify", cycle=CYCLE, session="sess-299",
                      subject="", request="", now=now)
    run_end(root, record.get("id", ""))
    return str(record.get("id", ""))


def _survey(root):
    code, out, err = sbp.vsdd(root, "survey", "verify", "--json")
    return code, (json.loads(out) if out.strip() else {}), err


def _checkpoint(root, run_id: str):
    code, out, err = sbp.vsdd(root, "checkpoint", "verify", "--run", run_id,
                              "--json")
    return code, (json.loads(out) if out.strip() else {}), err


def _round(run: str, head: str) -> dict:
    """One passed measured round at ``head`` (the release row's shape)."""
    return {"run": run, "round": 1, "sha": head, "passed": True,
            "findings": [], "needs": {"security": False, "ui": False},
            "batches": 0, "holdout": {"seed": "", "contracts": {}}}


# ------------------------------------------------- ORCH-1395: the admission


def test_the_real_survey_hands_an_undelivered_fix_story(tmp_path, monkeypatch):
    """ORCH-1395: ``vsdd survey verify`` hands the fix story an ended verify
    run admitted and did not deliver, admitted into the run the survey
    opened — on the base the same survey answered no units, and with a
    clean verdict no later run took the story up."""
    root = _prepare(tmp_path, monkeypatch)
    _ended_verify_run(root)
    _write_fix_story(root)
    code, survey, err = _survey(root)
    assert code == 0, (err, survey)
    assert survey.get("ok") is True, survey
    assert [u.get("id") for u in survey.get("units") or []] == [FIX], survey
    # admitted into the run that hands it (the child's gates and story
    # deliver read the story in the live run given)
    from vsdd.state.admission import require_story

    spec = require_story(root, survey["run_id"], FIX)
    assert spec["cycle"] == CYCLE, spec
    from vsdd.state.cycles import closure_read

    closure = closure_read(root, CYCLE, "story", FIX) or {}
    assert closure.get("admitted_by") == "r-old", closure


def test_the_plan_admitted_wave_story_stays_the_waves(tmp_path, monkeypatch):
    """The survey hands the story a run admitted, not the plan's wave story
    (the wave survey's own rule, 3.3 row 3): the wave story's take-up is
    the wave's, and the verify survey answers none of it."""
    root = _prepare(tmp_path, monkeypatch)
    code, survey, err = _survey(root)
    assert code == 0, (err, survey)
    assert [u.get("id") for u in survey.get("units") or []] == [], survey


def test_story_deliver_reads_the_story_in_a_live_run(tmp_path, monkeypatch):
    """The measure under the admission (commands/story-deliver.md, first
    bullet): the delivery check reads the story in the live run given — the
    ended run that admitted the story refuses, so on the base, where the
    survey handed no units, no run took the story up again."""
    root = _prepare(tmp_path, monkeypatch)
    ended = _ended_verify_run(root)
    _write_fix_story(root)
    from vsdd.state.admission import AdmissionError, require_story
    from vsdd.state.runs import run_open

    with pytest.raises(AdmissionError):
        require_story(root, ended, FIX)
    # a live run that holds no story refuses too: the admission into the
    # run that hands it is the one way back
    live = run_open(root, workflow="verify", cycle=CYCLE, session="sess-299b",
                    subject="", request="").get("id", "")
    with pytest.raises(AdmissionError):
        require_story(root, live, FIX)


# --------------------------------------------------- ORCH-1545 R3: the close


def test_the_verify_close_refuses_while_a_story_is_open(tmp_path, monkeypatch):
    """R3 at the verification's close: a converged verdict and a standing
    gate, one counted review record stored through the real store — and a
    fix story the ended run admitted standing undelivered. The close holds
    with the story's id and the person's way out; the release decision is
    not opened; the closure stays open."""
    root = _prepare(tmp_path, monkeypatch)
    _ended_verify_run(root)
    _write_fix_story(root)
    head = sbp.head_of(root)
    code, survey, err = _survey(root)
    assert code == 0, (err, survey)
    run = survey["run_id"]
    support.store_pass(root, run, head, "", workflow="verify",
                       method="review-system",
                       agent_type="vsdd-factory:adversary", pass_=1,
                       name="review-adversary-l1-p1", findings=[])
    support.use_rounds(monkeypatch, [_round(run, head)], workflow="release")

    code, data, err = _checkpoint(root, run)
    assert data["ok"] is False, data
    # the close opened the story's own blocked decision, the way out it
    # names: the answer is a blocked one, the decision handed to the person
    assert data["status"] == "blocked", data
    assert any(d.get("id") == "blocked.S-9.02" for d in data["decisions"] or []), data
    line = data["error"]
    assert "story S-9.02 is admitted to the cycle and neither delivered nor descoped" in line, line
    assert "vsdd decide blocked.S-9.02 descope" in line, line
    _type_every_decide(root, line)
    from vsdd.state.cycles import closure_read
    from vsdd.state.decisions import decision_read
    from vsdd.state.store import StoreRefused

    closure = closure_read(root, CYCLE, "verify", "") or {}
    assert closure.get("state") != "closed", closure
    with pytest.raises(StoreRefused):
        decision_read(root, f"release@{CYCLE}")  # no decision: the close held


def test_the_packet_says_a_descoped_story_with_its_finding(tmp_path, monkeypatch):
    """R3's way out, played: the same world with the fix story descoped by
    a person — the close passes, the release decision opens and its packet
    says the descoped story with the finding it was admitted for. A plan
    story a person descoped is no finding's, and is said by no sentence
    here (the packet's line is the run-admitted cut's)."""
    root = _prepare(tmp_path, monkeypatch)
    _ended_verify_run(root)
    _write_fix_story(root)
    from vsdd.state.cycles import closure_update

    # a plan story's descoped closure with no finding of its own (C1-3)
    _write_fix_story(root, story="S-9.03", source="code:other")
    closure_update(root, CYCLE, "story", "S-9.03",
                   lambda record: record.update(
                       {"admitted_by": "plan", "descoped": "blocked.S-9.03@c-1"}))
    closure_update(root, CYCLE, "story", FIX,
                   lambda record: record.update({"descoped": "blocked.S-9.02@c-1"}))
    head = sbp.head_of(root)
    code, survey, err = _survey(root)
    assert code == 0, (err, survey)
    run = survey["run_id"]
    support.store_pass(root, run, head, "", workflow="verify",
                       method="review-system",
                       agent_type="vsdd-factory:adversary", pass_=1,
                       name="review-adversary-l1-p1", findings=[])
    support.use_rounds(monkeypatch, [_round(run, head)], workflow="release")

    code, data, err = _checkpoint(root, run)
    assert data["ok"] is True, data
    assert data["status"] == "needs_human", data
    packet = (root / ".factory" / "cycles" / CYCLE / "decisions"
              / "release.md")
    text = packet.read_text(encoding="utf-8")
    assert "descoped: S-9.02 (admitted for code:leg)" in text, text
    # the plan story is said by no sentence of the packet (C1-3)
    assert "S-9.03" not in text, text
    assert "unnamed finding" not in text, text


def test_the_way_out_descopes_through_the_persons_command(tmp_path, monkeypatch):
    """R3's way out, worked by the commands the refusal names: the close
    refuses and opens the story's ``blocked`` decision; a person who answers
    ``retry`` meets the same refusal once more and the close asks again (the
    settled decision is opened again, ORCH-1694 v16); the person's
    ``descope`` — the command the line holds, typed as printed, exit 0 —
    settles it; the next survey hands no unit and descopes the story; the
    next close passes and the packet says the story with its finding."""
    root = _prepare(tmp_path, monkeypatch)
    _ended_verify_run(root)
    _write_fix_story(root)
    head = sbp.head_of(root)
    code, survey, err = _survey(root)
    assert code == 0, (err, survey)
    run = survey["run_id"]
    support.store_pass(root, run, head, "", workflow="verify",
                       method="review-system",
                       agent_type="vsdd-factory:adversary", pass_=1,
                       name="review-adversary-l1-p1", findings=[])
    support.use_rounds(monkeypatch, [_round(run, head)], workflow="release")

    code, data, err = _checkpoint(root, run)
    assert data["ok"] is False, data
    assert any(d.get("id") == "blocked.S-9.02" for d in data["decisions"] or []), data

    # the person's first answer is `retry`: the story still stands open, so
    # the next close asks again — the decision is opened again, never left
    # settled behind the refusal's command (ORCH-1694 v16)
    from tests.unit.story_ready import run_vsdd

    code2, out2, err2 = run_vsdd(root, "decide", "blocked.S-9.02", "retry",
                                 "--json", environ={"HOME": str(root.parent)})
    assert code2 == 0, (out2, err2)
    from vsdd.state.decisions import decision_read

    settled = decision_read(root, f"blocked.{FIX}@{CYCLE}") or {}
    assert settled.get("status") == "approved", settled
    time.sleep(1.05)  # C2-1: the third run's start behind the second's
    code3, survey3, err3 = _survey(root)
    assert code3 == 0, (err3, survey3)
    assert [u.get("id") for u in survey3.get("units") or []] == [FIX], survey3
    code4, data4, err4 = _checkpoint(root, survey3["run_id"])
    assert data4["ok"] is False, data4
    assert "story S-9.02 is admitted to the cycle" in data4["error"], data4
    assert "vsdd decide blocked.S-9.02 descope" in data4["error"], data4
    assert any(d.get("id") == "blocked.S-9.02" for d in data4["decisions"] or []), data4
    reopened = decision_read(root, f"blocked.{FIX}@{CYCLE}") or {}
    assert reopened.get("status") == "open", reopened

    # the way out, typed as the line prints it: exit 0
    _type_every_decide(root, data4["error"])

    # the next survey hands no unit: the story is descoped, not admitted
    time.sleep(1.05)  # C2-1: the fourth run's start behind the third's
    code6, survey6, err6 = _survey(root)
    assert code6 == 0, (err6, survey6)
    assert [u.get("id") for u in survey6.get("units") or []] == [], survey6
    from vsdd.state.cycles import closure_read

    closure = closure_read(root, CYCLE, "story", FIX) or {}
    assert closure.get("descoped") == f"blocked.{FIX}@{CYCLE}", closure

    # and the close passes: the packet says the descoped story
    support.store_pass(root, survey6["run_id"], head, "", workflow="verify",
                       method="review-system",
                       agent_type="vsdd-factory:adversary", pass_=1,
                       name="review-adversary-l1-p1", findings=[])
    support.use_rounds(monkeypatch, [_round(survey6["run_id"], head)],
                       workflow="release")
    # the frame's own stage entry of the run that asked again stands: the
    # stuck count is the stuck rule's (co-final-product-286's), and this
    # world's three closes read as progress there, not as stuck
    from vsdd.state.cycles import closure_update
    from vsdd.state.store import now as now_stamp

    closure_update(root, CYCLE, "verify", "",
                   lambda record: record.setdefault("stages", {}).update(
                       {"verify": {"state": "done", "at": now_stamp()}}))
    code7, data7, err7 = _checkpoint(root, survey6["run_id"])
    assert data7["ok"] is True, data7
    packet = (root / ".factory" / "cycles" / CYCLE / "decisions"
              / "release.md")
    text = packet.read_text(encoding="utf-8")
    assert "descoped: S-9.02 (admitted for code:leg)" in text, text


def test_the_close_hands_the_standing_blocked_decision(tmp_path, monkeypatch):
    """(ORCH-1694 v15): a ``blocked`` decision that stood open before the
    close — opened by the close's own earlier run — is handed by the close's
    answer again, whoever opened it, and the refusal names the story."""
    root = _prepare(tmp_path, monkeypatch)
    _ended_verify_run(root)
    _write_fix_story(root)
    head = sbp.head_of(root)
    code, survey, err = _survey(root)
    assert code == 0, (err, survey)
    run = survey["run_id"]
    support.store_pass(root, run, head, "", workflow="verify",
                       method="review-system",
                       agent_type="vsdd-factory:adversary", pass_=1,
                       name="review-adversary-l1-p1", findings=[])
    support.use_rounds(monkeypatch, [_round(run, head)], workflow="release")

    code, data, err = _checkpoint(root, run)
    assert data["ok"] is False, data
    assert any(d.get("id") == "blocked.S-9.02" for d in data["decisions"] or []), data

    # the close is asked again, by the next verify run: the standing
    # decision is handed again, whoever opened it, and no second decision
    # for the story appears
    time.sleep(1.05)  # C2-1: the second run's start behind the first's
    code2, survey2, err2 = _survey(root)
    assert code2 == 0, (err2, survey2)
    assert [u.get("id") for u in survey2.get("units") or []] == [FIX], survey2
    support.store_pass(root, survey2["run_id"], head, "", workflow="verify",
                       method="review-system",
                       agent_type="vsdd-factory:adversary", pass_=1,
                       name="review-adversary-l1-p1", findings=[])
    support.use_rounds(monkeypatch, [_round(survey2["run_id"], head)],
                       workflow="release")
    code3, data3, err3 = _checkpoint(root, survey2["run_id"])
    assert data3["ok"] is False, data3
    ids = [d.get("id") for d in data3["decisions"] or []]
    assert ids == ["blocked.S-9.02"], data3
    assert "story S-9.02 is admitted to the cycle" in data3["error"], data3
    # a person answers `direct` on the standing decision (ORCH-1870): the
    # story stands open, so the next verify run hands it again, the close
    # opens the settled decision again, and the line is the descope command
    # — a settled `direct` takes no story out
    from tests.unit.story_ready import run_vsdd
    from vsdd.state.decisions import decision_read

    directed, out, err = run_vsdd(root, "decide", f"blocked.{FIX}", "direct",
                                  "--json", "--", "answer the story by hand",
                                  environ={"HOME": str(root.parent)})
    assert directed == 0, (out, err)
    settled_direct = decision_read(root, f"blocked.{FIX}@{CYCLE}") or {}
    assert (settled_direct.get("status"),
            settled_direct.get("choice")) == ("revise", "direct"), settled_direct
    time.sleep(1.05)  # C2-1: the third run's start behind the second's
    code4, survey4, err4 = _survey(root)
    assert code4 == 0, (err4, survey4)
    assert [u.get("id") for u in survey4.get("units") or []] == [FIX], survey4
    support.store_pass(root, survey4["run_id"], head, "", workflow="verify",
                       method="review-system",
                       agent_type="vsdd-factory:adversary", pass_=1,
                       name="review-adversary-l1-p1", findings=[])
    support.use_rounds(monkeypatch, [_round(survey4["run_id"], head)],
                       workflow="release")
    # the frame's own stage entry of the run that asked again stands: the
    # stuck count is the stuck rule's (co-final-product-286's), and this
    # world's three closes read as progress there, not as stuck
    from vsdd.state.cycles import closure_update
    from vsdd.state.store import now as now_stamp

    closure_update(root, CYCLE, "verify", "",
                   lambda record: record.setdefault("stages", {}).update(
                       {"verify": {"state": "done", "at": now_stamp()}}))
    code5, data5, err5 = _checkpoint(root, survey4["run_id"])
    assert data5["ok"] is False, data5
    ids = [d.get("id") for d in data5["decisions"] or []]
    assert ids == ["blocked.S-9.02"], data5
    assert "story S-9.02 is admitted to the cycle" in data5["error"], data5
    assert f"vsdd decide blocked.{FIX} descope" in data5["error"], data5
    reopened = decision_read(root, f"blocked.{FIX}@{CYCLE}") or {}
    assert reopened.get("status") == "open", reopened
    _type_every_decide(root, data3["error"])


def test_the_waiting_merges_own_way_out_is_named(tmp_path, monkeypatch):
    """(ORCH-1694 v11): the story's pull request awaits its merge — an open
    ``merge`` decision of the story stands. The close refuses with the merge
    decision's own two verbs, opens no ``blocked`` decision beside it, and
    the answer hands the one decision for the story. A merge decision
    settled ``approve`` takes no story out: the story stands undelivered,
    the next verify run hands it again, and its close refuses once more —
    with the story's ``blocked`` decision opened, the settled merge decision
    being no way out any more — and opens no release decision."""
    root = _prepare(tmp_path, monkeypatch)
    _ended_verify_run(root)
    _write_fix_story(root)
    from vsdd.state.surveys.packet import open_unit_decision

    open_unit_decision(
        root, cycle=CYCLE, kind="merge", unit=FIX,
        detail={"id": f"merge.{FIX}",
                "summary": f"story {FIX} awaits its merge",
                "detail": f"story {FIX}'s pull request awaits its merge"},
        run="",
    )
    head = sbp.head_of(root)
    code, survey, err = _survey(root)
    assert code == 0, (err, survey)
    run = survey["run_id"]
    support.store_pass(root, run, head, "", workflow="verify",
                       method="review-system",
                       agent_type="vsdd-factory:adversary", pass_=1,
                       name="review-adversary-l1-p1", findings=[])
    support.use_rounds(monkeypatch, [_round(run, head)], workflow="release")

    code, data, err = _checkpoint(root, run)
    assert data["ok"] is False, data
    ids = [d.get("id") for d in data["decisions"] or []]
    assert f"merge.{FIX}" in ids, data
    assert not any(str(i).startswith("blocked.") for i in ids), data
    line = data["error"]
    assert "story S-9.02 is admitted to the cycle" in line, line
    # each verb with its own sentence: `approve` is the answer under "merge
    # it", `reject` the one under "descope it" — with the two verbs swapped,
    # a person who types the "merge it" command answers `reject`
    assert f"merge it (vsdd decide merge.{FIX} approve)" in line, line
    assert f"descope it (vsdd decide merge.{FIX} reject)" in line, line
    assert f"vsdd decide blocked.{FIX}" not in line, line
    # the principle, by the one helper: the two commands the line names,
    # typed as printed, exit 0 — the second verb against a fresh merge
    # decision the helper opens through the store's own opener
    _type_every_decide(root, line)

    # the merge decision settled `approve`: the story still stands
    # undelivered, and the next run's close refuses again
    open_unit_decision(
        root, cycle=CYCLE, kind="merge", unit=FIX,
        detail={"id": f"merge.{FIX}",
                "summary": f"story {FIX} awaits its merge",
                "detail": f"story {FIX}'s pull request awaits its merge"},
        run="",
    )
    from tests.unit.story_ready import run_vsdd

    approved, out, err = run_vsdd(root, "decide", f"merge.{FIX}", "approve",
                                  "--json", environ={"HOME": str(root.parent)})
    assert approved == 0, (out, err)
    time.sleep(1.05)  # C2-1: the second run's start behind the first's
    code2, survey2, err2 = _survey(root)
    assert code2 == 0, (err2, survey2)
    assert [u.get("id") for u in survey2.get("units") or []] == [FIX], survey2
    support.store_pass(root, survey2["run_id"], head, "", workflow="verify",
                       method="review-system",
                       agent_type="vsdd-factory:adversary", pass_=1,
                       name="review-adversary-l1-p1", findings=[])
    support.use_rounds(monkeypatch, [_round(survey2["run_id"], head)],
                       workflow="release")
    code3, data3, err3 = _checkpoint(root, survey2["run_id"])
    assert data3["ok"] is False, data3
    assert [d.get("id") for d in data3["decisions"] or []] == [f"blocked.{FIX}"], data3
    assert "story S-9.02 is admitted to the cycle" in data3["error"], data3
    assert f"vsdd decide blocked.{FIX} descope" in data3["error"], data3


def test_the_release_close_refuses_while_a_story_is_open(tmp_path, monkeypatch):
    """R3 at the release frame's close: while a story unit the cycle
    admitted is open and not descoped the close holds with the story's id
    and the way out — over a release closure too, where the closure's own
    answer would otherwise close the cycle over the open story. Descoped,
    the closure's own answer stands; without a closure, M8's own hold
    answers. The close is played in these states of the story's decisions —
    none; an open blocked decision; one a person settled ``retry`` and one
    settled ``direct``; an open merge decision; a merge decision settled
    ``reject`` and one settled ``approve``; a blocked decision settled
    ``descope`` — each with what the
    close answers and the way out its line names: it refuses in every one
    of them, until the story's closure says descoped. A blocked decision
    settled ``skip`` or ``open-spike`` is NOT played here (the choices of a
    blocked decision of another reason; by their approved status they are
    held as one settled ``retry`` is)."""
    root = _prepare(tmp_path, monkeypatch)
    _ended_verify_run(root)
    _write_fix_story(root)
    from tests.unit.story_ready import run_vsdd
    from vsdd.state.cycles import closure_update
    from vsdd.state.decisions import decision_read
    from vsdd.state.surveys import release as release_frame
    from vsdd.state.surveys.packet import open_unit_decision

    closure_update(root, CYCLE, "release", "",
                   lambda record: record.update({"version": "0.1.0",
                                                 "tag": "v0.1.0"}))
    ctx = SimpleNamespace(root=root, cycle=CYCLE, errors=[], hold=[])
    assert release_frame.close_rule(ctx) is False
    assert any("story S-9.02 is admitted to the cycle and neither delivered"
               in line and "run /vsdd-factory:verify" in line
               and "vsdd decide" not in line
               for line in ctx.errors), ctx.errors
    _type_every_decide(root, "\n".join(ctx.errors))

    def refused() -> str:
        """The close asked again over the release closure that would close:
        it refuses, and the story's one line is handed back."""
        ctx = SimpleNamespace(root=root, cycle=CYCLE, errors=[], hold=[])
        assert release_frame.close_rule(ctx) is False, ctx.errors
        lines = [line for line in ctx.errors
                 if "story S-9.02 is admitted to the cycle and neither"
                    " delivered nor descoped" in line]
        assert len(lines) == 1, ctx.errors
        return lines[0]

    def open_blocked() -> None:
        open_unit_decision(
            root, cycle=CYCLE, kind="blocked", unit=FIX,
            detail={"id": f"blocked.{FIX}", "reason": "stuck",
                    "summary": f"story {FIX} stands undelivered",
                    "detail": f"story {FIX} is admitted to the cycle and"
                              " neither delivered nor descoped"},
            run="",
        )

    # the story's blocked decision reads open: the close refuses, and the
    # line is the descope command the decision can settle
    open_blocked()
    line = refused()
    assert f"descope it (vsdd decide blocked.{FIX} descope) or deliver it" in line, line

    # a person settled it `retry`: the story stands open, the close still
    # refuses, and the line names the verify step and no command
    settled, out, err = run_vsdd(root, "decide", f"blocked.{FIX}", "retry",
                                 "--json", environ={"HOME": str(root.parent)})
    assert settled == 0, (out, err)
    line = refused()
    assert "run /vsdd-factory:verify" in line, line
    assert "vsdd decide" not in line, line

    # a person settled it `direct` (ORCH-1870): the story stands open, the
    # close still refuses, and the line names the verify step and no
    # command — the answer runs the unit once more, it takes no story out
    open_blocked()
    directed, out, err = run_vsdd(root, "decide", f"blocked.{FIX}", "direct",
                                  "--json", "--", "answer the story by hand",
                                  environ={"HOME": str(root.parent)})
    assert directed == 0, (out, err)
    settled_direct = decision_read(root, f"blocked.{FIX}@{CYCLE}") or {}
    assert (settled_direct.get("status"),
            settled_direct.get("choice")) == ("revise", "direct"), settled_direct
    line = refused()
    assert "run /vsdd-factory:verify" in line, line
    assert "vsdd decide" not in line, line

    # the story's merge decision reads open (the settled blocked decision
    # beside it): the close refuses with the merge decision's own two verbs,
    # each with its own sentence, and no blocked command; typed as printed
    # they exit 0, the second against a fresh decision the helper opens
    open_unit_decision(
        root, cycle=CYCLE, kind="merge", unit=FIX,
        detail={"id": f"merge.{FIX}",
                "summary": f"story {FIX} awaits its merge",
                "detail": f"story {FIX}'s pull request awaits its merge"},
        run="",
    )
    line = refused()
    assert f"merge it (vsdd decide merge.{FIX} approve)" in line, line
    assert f"descope it (vsdd decide merge.{FIX} reject)" in line, line
    assert f"vsdd decide blocked.{FIX}" not in line, line
    _type_every_decide(root, line)

    # the merge decision settled, either way, takes no story out by itself:
    # after `reject` (the second verb the helper typed) and after `approve`
    # the story stands open, and the close refuses with the verify step and
    # no command
    line = refused()
    assert "run /vsdd-factory:verify" in line, line
    assert "vsdd decide" not in line, line
    open_unit_decision(
        root, cycle=CYCLE, kind="merge", unit=FIX,
        detail={"id": f"merge.{FIX}",
                "summary": f"story {FIX} awaits its merge",
                "detail": f"story {FIX}'s pull request awaits its merge"},
        run="",
    )
    approved, out, err = run_vsdd(root, "decide", f"merge.{FIX}", "approve",
                                  "--json", environ={"HOME": str(root.parent)})
    assert approved == 0, (out, err)
    line = refused()
    assert "run /vsdd-factory:verify" in line, line
    assert "vsdd decide" not in line, line

    # the blocked decision opened again and settled `descope`, the command
    # typed as the line prints it: the decision reads rejected, and the
    # close STILL refuses — the command alone takes no story out, the
    # verification's first step does — with the verify step and no command
    open_blocked()
    line = refused()
    assert f"vsdd decide blocked.{FIX} descope" in line, line
    _type_every_decide(root, line)
    answered = decision_read(root, f"blocked.{FIX}@{CYCLE}") or {}
    assert (answered.get("status"), answered.get("choice")) == ("rejected", "descope"), answered
    line = refused()
    assert "run /vsdd-factory:verify" in line, line
    assert "vsdd decide" not in line, line

    closure_update(root, CYCLE, "story", FIX,
                   lambda record: record.update({"descoped": "blocked.S-9.02@c-1"}))
    ctx = SimpleNamespace(root=root, cycle=CYCLE, errors=[], hold=[])
    # the story is descoped: the release closure's own answer closes
    assert release_frame.close_rule(ctx) is True

    # the release closure is absent: M8's own hold answers, not the story's
    ctx = SimpleNamespace(root=root, cycle=CYCLE, errors=[], hold=[])
    closure_update(root, CYCLE, "release", "",
                   lambda record: record.update({"version": "", "tag": ""}))
    assert release_frame.close_rule(ctx) is False
    assert not any("neither delivered" in line for line in ctx.errors), ctx.errors


# ---------------------------------------------------- ORCH-1545 R3: the gate


def _gate_answer(root, run_id: str, *, only: str = ""):
    from vsdd.gates import gate_release as GR

    return GR.measure(root, "", run_id, wait=120, retry="", only=only)


def test_the_release_gate_refuses_while_a_story_is_open(tmp_path):
    """R3 at the release gate: a cycle whose every story is delivered
    measures; the same cycle with an admitted, undelivered fix story is
    refused with the story's id. No decision of the story stands here, so
    the line names the step that works there — the verify close, which
    opens the story's decision — and no ``vsdd decide`` command the same
    tree would answer ``unknown`` (ORCH-1694 v07)."""
    from tests.unit import release_project

    ns = release_project.make(tmp_path, route="standard",
                              commands={"build": "true", "lint": "true"})
    release_project.deliver_story(ns, "S-9.91", {"src/a.py": "x = 1\n"})
    from vsdd.state import worktrees
    from vsdd.state.runs import run_open

    worktrees.set_integration(ns.root, ns.head)
    run_id = run_open(ns.root, workflow="verify", cycle=_cycle_of(ns.root),
                      session="sess-299c", subject="", request="").get("id", "")
    good = _gate_answer(ns.root, run_id)
    assert good.get("ok") is True, good
    assert good.get("passed") is True, good

    _write_fix_story(ns.root, story="S-9.92", cycle=_cycle_of(ns.root),
                     source="code:blocker")
    _admit_for_gate(ns.root, "S-9.92")
    blocked = _gate_answer(ns.root, run_id)
    assert blocked.get("ok") is False, blocked
    line = " ".join(blocked.get("failures") or [blocked.get("error", "")])
    assert "story S-9.92" in line, blocked
    assert "neither delivered nor descoped" in line, blocked
    # no decision of the story stands: the line names the step that works,
    # and no command the same tree answers unknown
    assert "vsdd decide" not in line, blocked
    assert "run /vsdd-factory:verify" in line, blocked
    _type_every_decide(ns.root, line)

    # the story's blocked decision, settled by a person's `retry`, is no
    # way out either: the story stands open and the gate still refuses with
    # the step that works (ORCH-1694, the gate's v16 cell)
    from vsdd.state.surveys.packet import open_unit_decision

    open_unit_decision(
        ns.root, cycle=_cycle_of(ns.root), kind="blocked", unit="S-9.92",
        detail={"id": "blocked.S-9.92", "reason": "stuck",
                "summary": "story S-9.92 stands undelivered",
                "detail": "story S-9.92 is admitted to the cycle and"
                          " neither delivered nor descoped"},
        run="",
    )
    from tests.unit.story_ready import run_vsdd

    settled, out, err = run_vsdd(ns.root, "decide", "blocked.S-9.92", "retry",
                                 "--json", environ={"HOME": str(ns.root.parent)})
    assert settled == 0, (out, err)
    again = _gate_answer(ns.root, run_id)
    assert again.get("ok") is False, again
    line = " ".join(again.get("failures") or [again.get("error", "")])
    assert "story S-9.92" in line, again
    assert "vsdd decide" not in line, again
    assert "run /vsdd-factory:verify" in line, again
    _type_every_decide(ns.root, line)

    # a person settled it `direct` (ORCH-1870): the story stands open, the
    # gate still refuses with the step that works and no command — the
    # answer runs the unit once more, it takes no story out
    open_unit_decision(
        ns.root, cycle=_cycle_of(ns.root), kind="blocked", unit="S-9.92",
        detail={"id": "blocked.S-9.92", "reason": "stuck",
                "summary": "story S-9.92 stands undelivered",
                "detail": "story S-9.92 is admitted to the cycle and"
                          " neither delivered nor descoped"},
        run="",
    )
    directed, out, err = run_vsdd(ns.root, "decide", "blocked.S-9.92", "direct",
                                  "--json", "--", "answer the story by hand",
                                  environ={"HOME": str(ns.root.parent)})
    assert directed == 0, (out, err)
    direct_answer = _gate_answer(ns.root, run_id)
    assert direct_answer.get("ok") is False, direct_answer
    line = " ".join(direct_answer.get("failures")
                    or [direct_answer.get("error", "")])
    assert "story S-9.92" in line, direct_answer
    assert "vsdd decide" not in line, direct_answer
    assert "run /vsdd-factory:verify" in line, direct_answer

    # the story's blocked decision reads open: the line is the descope
    # command it can settle — typed as printed, it exits 0
    open_unit_decision(
        ns.root, cycle=_cycle_of(ns.root), kind="blocked", unit="S-9.92",
        detail={"id": "blocked.S-9.92", "reason": "stuck",
                "summary": "story S-9.92 stands undelivered",
                "detail": "story S-9.92 is admitted to the cycle and"
                          " neither delivered nor descoped"},
        run="",
    )
    open_world = _gate_answer(ns.root, run_id)
    assert open_world.get("ok") is False, open_world
    line = " ".join(open_world.get("failures") or [open_world.get("error", "")])
    assert "vsdd decide blocked.S-9.92 descope" in line, line
    assert "or deliver it" in line, line
    _type_every_decide(ns.root, line)
    # the descope typed as printed settles the decision and takes no story
    # out by itself (the verification's first step does): the gate still
    # refuses, with the verify step and no command
    descoped = _gate_answer(ns.root, run_id)
    assert descoped.get("ok") is False, descoped
    line = " ".join(descoped.get("failures") or [descoped.get("error", "")])
    assert "story S-9.92" in line, descoped
    assert "run /vsdd-factory:verify" in line, descoped
    assert "vsdd decide" not in line, descoped
    # the descope typed above settled the decision and wrote nothing in the
    # story's closure (the ask just above shows the gate still refusing):
    # the story stands open for the merge cell as it stood

    # the story's merge decision reads open: the line names the merge
    # decision's own two verbs, typed as printed they exit 0, and no
    # blocked command rides the line (ORCH-1694, the gate's v11 cell)
    from vsdd.state.surveys.packet import open_unit_decision as _open

    merge = _open(
        ns.root, cycle=_cycle_of(ns.root), kind="merge", unit="S-9.92",
        detail={"id": "merge.S-9.92",
                "summary": "story S-9.92 awaits its merge",
                "detail": "story S-9.92's pull request awaits its merge"},
        run="",
    )
    assert merge.get("id") == "merge.S-9.92", merge
    waiting = _gate_answer(ns.root, run_id)
    assert waiting.get("ok") is False, waiting
    line = " ".join(waiting.get("failures") or [waiting.get("error", "")])
    assert "merge it (vsdd decide merge.S-9.92 approve)" in line, line
    assert "descope it (vsdd decide merge.S-9.92 reject)" in line, line
    assert "vsdd decide blocked.S-9.92" not in line, line
    # both verbs typed as the line prints them, each against a fresh
    # decision, as the helper's alternative-verb branch does
    _type_every_decide(ns.root, line)

    # the merge decision settled, either way, takes no story out by itself:
    # after `reject` (the second verb the helper typed) and after `approve`
    # the gate still refuses, with the verify step and no command
    rejected = _gate_answer(ns.root, run_id)
    assert rejected.get("ok") is False, rejected
    line = " ".join(rejected.get("failures") or [rejected.get("error", "")])
    assert "story S-9.92" in line, rejected
    assert "run /vsdd-factory:verify" in line, rejected
    assert "vsdd decide" not in line, rejected
    _open(
        ns.root, cycle=_cycle_of(ns.root), kind="merge", unit="S-9.92",
        detail={"id": "merge.S-9.92",
                "summary": "story S-9.92 awaits its merge",
                "detail": "story S-9.92's pull request awaits its merge"},
        run="",
    )
    answered, out, err = run_vsdd(ns.root, "decide", "merge.S-9.92", "approve",
                                  "--json", environ={"HOME": str(ns.root.parent)})
    assert answered == 0, (out, err)
    approved = _gate_answer(ns.root, run_id)
    assert approved.get("ok") is False, approved
    line = " ".join(approved.get("failures") or [approved.get("error", "")])
    assert "story S-9.92" in line, approved
    assert "run /vsdd-factory:verify" in line, approved
    assert "vsdd decide" not in line, approved


def test_the_gate_measures_the_live_runs_own_baseline(tmp_path):
    """(T2): the gate spares only a story the asking live run's own fix
    round admitted — the story closure's ``admitted_by`` is the asking run.
    A story the run's record lists while an earlier run admitted it, and
    one whose closure's delivery names the run, are refused with the
    story's id, ``--only baseline`` among the forms (g03, g13)."""
    from tests.unit import release_project

    ns = release_project.make(tmp_path, route="standard",
                              commands={"build": "true", "lint": "true"})
    release_project.deliver_story(ns, "S-9.91", {"src/a.py": "x = 1\n"})
    from vsdd.state import worktrees
    from vsdd.state.runs import run_admit, run_open

    worktrees.set_integration(ns.root, ns.head)
    cycle = _cycle_of(ns.root)
    _write_fix_story(ns.root, story="S-9.92", cycle=cycle,
                     source="code:blocker")
    _admit_for_gate(ns.root, "S-9.92")
    run_id = run_open(ns.root, workflow="verify", cycle=cycle,
                      session="sess-299d", subject="", request="").get("id", "")
    # the asking run's record lists the story (g03): refused, the closure
    # was admitted by an earlier run
    run_admit(ns.root, run_id, "S-9.92")
    refused = _gate_answer(ns.root, run_id)
    assert refused.get("ok") is False, refused
    line = " ".join(refused.get("failures") or [refused.get("error", "")])
    assert "story S-9.92" in line, line
    # the `only=` form is refused over the story (g13, ruled beside
    # (T2)(i))
    only = _gate_answer(ns.root, run_id, only="baseline")
    assert only.get("ok") is False, only
    only_line = " ".join(only.get("failures") or [only.get("error", "")])
    assert "story S-9.92" in only_line, only_line

    # the run's own new-fix story: admitted_by the asking run — measured
    from vsdd.state.cycles import closure_update

    def own(record: dict) -> None:
        record["admitted_by"] = run_id
        record.setdefault("delivery", {})["run"] = run_id

    closure_update(ns.root, cycle, "story", "S-9.92", own)
    good = _gate_answer(ns.root, run_id)
    assert good.get("ok") is True, good
    assert good.get("passed") is True, good

    # a live run the closure's delivery names while the closure was
    # admitted by another run: refused with the story's id — the asking run
    # is the one the delivery names, so the delivery's word alone would
    # excuse the story, and the refusal rests on `admitted_by` (C2-2 b)
    other = run_open(ns.root, workflow="verify", cycle=cycle,
                     session="sess-299f", subject="", request="").get("id", "")
    closure_update(ns.root, cycle, "story", "S-9.92",
                   lambda record: record.update({"admitted_by": "r-old",
                                                 "delivery": {"run": other}}))
    refused_other = _gate_answer(ns.root, other)
    assert refused_other.get("ok") is False, refused_other
    line = " ".join(refused_other.get("failures") or [refused_other.get("error", "")])
    assert "story S-9.92" in line, line


def test_the_gates_sentence_reaches_the_scripts_reading(tmp_path):
    """(T2)(iii), the gate's real sentence against the script's reading:
    two open run-admitted stories, the refusal as ``GR.measure`` raises it,
    and the reading of ``workflows/verify.js`` — its own regex, read from
    the shipped script — yielding BOTH ids, each ``story <id>;`` behind a
    separator. On the round's bare-space join the second ``story`` stood
    behind none and the reading saw the first id alone."""
    from tests.unit import release_project

    ns = release_project.make(tmp_path, route="standard",
                              commands={"build": "true", "lint": "true"})
    release_project.deliver_story(ns, "S-9.91", {"src/a.py": "x = 1\n"})
    from vsdd.cli.dispatch import _PLUGIN_ROOT
    from vsdd.gates import gate_release as GR
    from vsdd.state import worktrees
    from vsdd.state.runs import run_open

    worktrees.set_integration(ns.root, ns.head)
    cycle = _cycle_of(ns.root)
    for story in ("S-9.92", "S-9.93"):
        _write_fix_story(ns.root, story=story, cycle=cycle, source="code:blocker")
        _admit_for_gate(ns.root, story)
    run_id = run_open(ns.root, workflow="verify", cycle=cycle,
                      session="sess-299g", subject="", request="").get("id", "")
    refused = GR.measure(ns.root, "", run_id, wait=120, retry="", only="")
    assert refused.get("ok") is False, refused
    sentence = " ".join(refused.get("failures") or [refused.get("error", "")])
    assert "story S-9.92" in sentence and "story S-9.93" in sentence, sentence

    # the shipped script's own reading of that sentence
    script = _PLUGIN_ROOT / "workflows" / "verify.js"
    reading = next(line for line in script.read_text(encoding="utf-8").splitlines()
                   if "matchAll" in line and "story" in line)
    literal = re.search(r"matchAll\(/(.+)/g\)", reading).group(1)
    named = [m.group(1).strip() for m in re.finditer(literal, sentence)]
    assert named == ["S-9.92", "S-9.93"], (named, sentence)


def test_the_hub_gate_refuses_at_the_member_that_holds_the_open_story(tmp_path):
    """R3 at a hub, the gate's member filter: a fix story of member ``api``
    that a run admitted stands undelivered while every other story of the
    hub is delivered. ``--repo api`` is refused with the story's id — the
    named member does not pass over its own open story; ``--repo web``, whose
    own stories are all delivered, measures and passes, for the story is not
    web's; and the joined call is refused under ``api``'s name. The hub is
    the landed builders' (``hub_project.make_hub``, the hub gates' own
    admitted pair)."""
    from tests.unit.hub_project import make_hub
    from tests.unit.test_hub_gates import _admitted_pair, _deliver
    from vsdd.gates import gate_release as GR

    hub = make_hub(tmp_path)
    run = _admitted_pair(hub, tmp_path)
    _deliver(hub, "S-1.01", "api")
    _deliver(hub, "S-2.01", "web")
    _write_fix_story(hub, story="S-9.92", cycle="c-1", source="code:blocker",
                     repo="api")

    own = GR.measure(hub, "", run, repo="api", wait=180)
    assert own.get("ok") is False, own
    assert own.get("passed") is not True, own
    line = " ".join(own.get("failures") or [own.get("error", "")])
    assert "story S-9.92" in line, own
    assert "neither delivered nor descoped" in line, own
    assert "run /vsdd-factory:verify" in line, own
    assert "vsdd decide" not in line, own

    other = GR.measure(hub, "", run, repo="web", wait=180)
    assert other.get("ok") is True, other
    assert other.get("passed") is True, other
    assert "S-9.92" not in " ".join(other.get("failures") or []), other

    joined = GR.measure(hub, "", run, wait=180)
    assert joined.get("ok") is False, joined
    assert any(str(one).startswith("api: ") and "story S-9.92" in str(one)
               for one in joined.get("failures") or []), joined
    assert not any(str(one).startswith("web: ")
                   for one in joined.get("failures") or []), joined


def test_the_taken_up_story_notes_an_unrecorded_hand_commit(tmp_path, monkeypatch):
    """(T8, ORCH-1395's world played first): a fix story's branch that holds
    a commit no step of the story recorded — the stage's commit recorded, a
    session's commit after it — is noted for its reviewers when the verify
    survey takes the story up: the survey's ``units`` build passes the run's
    own id, the closure's hand commits gain the entry, and the handed unit's
    review items carry the hand item."""
    root = _prepare(tmp_path, monkeypatch)
    from vsdd.state import worktrees
    from vsdd.state.steps import store_step
    from vsdd.state.runs import run_end, run_open

    # the ended run that admitted the story: its live span holds the stage's
    # step record, its head the stage's own commit
    ended = run_open(root, workflow="verify", cycle=CYCLE, session="sess-299",
                     subject="", request="", now="2026-01-01T00:00:01Z")
    ended_id = str(ended.get("id", ""))
    _write_fix_story(root)
    branch = worktrees.branch_name(load_config(root), FIX)
    tree = root / ".worktrees" / FIX
    subprocess.run(["git", "-C", str(root), "worktree", "add", "-b", branch,
                    str(tree), sbp.head_of(root)],
                   check=True, capture_output=True)

    def git(args, author=MAIN):
        done = subprocess.run(
            ["git", "-C", str(tree), "-c", f"user.name={author[0]}",
             "-c", f"user.email={author[1]}", *args],
            capture_output=True, text=True, check=True)
        return done.stdout.strip()

    (tree / "stage.txt").write_text("the implement step's commit\n",
                                    encoding="utf-8")
    git(["add", "stage.txt"], author=STAGE)
    git(["commit", "-qm", "the implement step's commit"], author=STAGE)
    stage = git(["rev-parse", "HEAD"])
    time.sleep(0.02)
    store_step(root, {
        "step": {"run": ended_id, "workflow": "story", "name": "implement",
                 "subject": FIX, "attempt": 1, "method": "implement"},
        "status": "done", "summary": "s", "head": stage, "data": {},
    }, "vsdd-factory:implementer", stage)
    run_end(root, ended_id)

    # a commit by hand after the stage: no step of the story records it
    (tree / "by_hand.txt").write_text("written by hand\n", encoding="utf-8")
    git(["add", "by_hand.txt"])
    git(["commit", "-qm", "Remove the unused import os"])
    hand = git(["rev-parse", "HEAD"])

    # the next verify run takes the story up: the survey's units build with
    # the run's id, the hand commit is written into the closure
    code, survey, err = _survey(root)
    assert code == 0, (err, survey)
    assert [u.get("id") for u in survey.get("units") or []] == [FIX], survey
    from vsdd.state import handcommits as HC
    from vsdd.state.cycles import closure_read

    closure = closure_read(root, CYCLE, "story", FIX) or {}
    recorded = (closure.get("delivery") or {}).get("hand_commits")
    assert recorded == [{"commit": hand,
                         "author": f"{MAIN[0]} <{MAIN[1]}>"}], recorded
    unit = (survey.get("units") or [])[0]
    assert HC.item(hand) in unit.get("review_items") or [], unit


def load_config(root):
    from vsdd.config import load

    return load(root / ".factory" / "factory.toml")


def _admit_for_gate(root, story: str) -> None:
    from vsdd.state.cycles import closure_update

    def admit(record: dict) -> None:
        record["admitted_by"] = "r-old"
        record.setdefault("position", "ready")
        record.setdefault("delivery", {})["run"] = "r-old"

    closure_update(root, _cycle_of(root), "story", story, admit)


def _cycle_of(root) -> str:
    from vsdd.state.cycles import cycles_open

    return str(cycles_open(root)[0].get("id", ""))


def _type_every_decide(root, line: str) -> None:
    """(ORCH-1694's one test of the principle): every ``vsdd decide <id>
    <verb>`` a refusal line names is typed as printed, through the real
    dispatcher, and exits 0 — a line and its tree cannot part again. The
    command runs once per decision id; an alternative verb of one decision
    is typed against a fresh decision, opened again through the store's own
    opener, as the merge cell of the gate's test does."""
    from tests.unit.story_ready import run_vsdd
    from vsdd.state.surveys.packet import open_unit_decision

    named: list = []
    for pair in re.findall(r"vsdd decide (\S+) (\w+)", line):
        if pair not in named:
            named.append(pair)
    typed: set = set()
    for decision, verb in named:
        if decision in typed:
            kind, _, unit = decision.partition(".")
            detail = {"id": decision, "summary": f"decision for {unit}",
                      "detail": "the refusal's step, typed again"}
            if kind == "blocked":
                detail["reason"] = "stuck"
            open_unit_decision(root, cycle=_cycle_of(root), kind=kind,
                               unit=unit, detail=detail, run="")
        typed.add(decision)
        code, out, err = run_vsdd(root, "decide", decision, verb, "--json",
                                  environ={"HOME": str(root.parent)})
        assert code == 0, (decision, verb, out, err)


# --------------------------- r3: a descope that is kept, the close's cell,
# ------------------------------------------ the worktree's refusal, the note


def _settle_blocked_descope(root, story: str = FIX) -> None:
    """The fix story's blocked decision, opened through the store's own
    opener and settled ``descope`` by the person's own command — the
    decision the verify survey's admission reads and takes the story out
    by."""
    from tests.unit.story_ready import run_vsdd
    from vsdd.state.surveys.packet import open_unit_decision

    open_unit_decision(
        root, cycle=CYCLE, kind="blocked", unit=story,
        detail={"id": f"blocked.{story}", "reason": "stuck",
                "summary": f"story {story} stands undelivered",
                "detail": f"story {story} is admitted to the cycle and"
                          " neither delivered nor descoped"},
        run="",
    )
    code, out, err = run_vsdd(root, "decide", f"blocked.{story}", "descope",
                              "--json", environ={"HOME": str(root.parent)})
    assert code == 0, (out, err)


def _pr_fix_world(tmp_path, monkeypatch, *, settle_blocked: bool = True):
    """The look's cell (the join repair's play, its helpers read from the
    landed pin file, never copied): the verify-ready project under the
    pull-request overlay and gh double, the fix story's worktree, branch,
    pushed branch and open pull request, and the story's blocked decision
    settled ``descope`` by the person's own command."""
    root = _prepare(tmp_path, monkeypatch)
    state_dir = pr_world._overlay(root, tmp_path / "pr-overlay", monkeypatch)
    _ended_verify_run(root)
    _write_fix_story(root)
    develop = pr_world._git(root, "rev-parse", pr_world.TARGET).strip()
    pr_world._worktree(root, FIX)
    pr_world._stamp_target(root, CYCLE, FIX, develop)
    world = SimpleNamespace(root=root, story=FIX, cycle=CYCLE,
                            state_dir=state_dir)
    pr_world._push_story(world)
    pr_world._open_pull(world, with_trailer=True)
    if settle_blocked:
        _settle_blocked_descope(root)
    return root, state_dir


def _dirty_worktree(root, story: str = FIX) -> Path:
    """Uncommitted work in the story's worktree, as the look played it."""
    tree = root / ".worktrees" / story
    (tree / "by_hand.txt").write_text("written by hand\n", encoding="utf-8")
    return tree


def _notes_of(survey: dict) -> str:
    """The survey answer's notes, joined for an assertion."""
    return " ".join(str(one)
                    for one in (survey.get("config") or {}).get("notes") or [])


def _decision_standing(root, qualified: str):
    """The decision's record where one stands, ``None`` where none does —
    the store answers a missing record with a refusal, not a None."""
    from vsdd.state.decisions import decision_read
    from vsdd.state.store import StoreRefused

    try:
        return decision_read(root, qualified)
    except StoreRefused:
        return None


def test_a_descope_the_host_keeps_stops_the_survey(tmp_path, monkeypatch):
    """(co-final-product-299 r3, ORCH-1903) the look's cell, through the
    real ``vsdd survey verify``: the story's blocked decision is settled
    ``descope`` and the host refuses ``pr close`` — the survey stops with
    the kept answer's own sentence for its error, no run and no lock behind
    it, the decision reads ``rejected`` on, the pull request reads OPEN,
    the closure and the worktree are untouched; the host answering, the
    next survey closes the pull request once, writes the closure and hands
    no unit: one answer of the person. Red on `since`: the survey answered
    ok, its close re-opened the person's decision, and the next survey
    asked the host nothing."""
    root, state_dir = _pr_fix_world(tmp_path, monkeypatch)
    control.fail(state_dir, ["pr", "close"], 1, "the host refused the close")
    closes_before = pr_world._closes(state_dir)
    code, survey, err = _survey(root)
    assert code == 1, (code, survey, err)
    assert survey.get("ok") is False, survey
    assert survey.get("error") == ("closing pull request 1: the host refused"
                                   " the close"), survey
    assert survey.get("run_id", "") == "", survey
    from vsdd.state.cycles import closure_read
    from vsdd.state.decisions import decision_read
    from vsdd.state.locks import lock_entries
    from vsdd.state.runs import runs_list
    from vsdd.state.worktrees import story_path

    assert not runs_list(root, live=True), "no run stands open behind the stop"
    assert not lock_entries(root), "no lock stands held behind the stop"
    closure = closure_read(root, CYCLE, "story", FIX) or {}
    assert closure.get("state", "open") == "open", closure
    assert closure.get("descoped", "") == "", closure
    settled = decision_read(root, f"blocked.{FIX}@{CYCLE}") or {}
    assert settled.get("status") == "rejected", settled
    assert pr_world._pull_states(state_dir).get("1") == "OPEN", survey
    assert story_path(root, FIX).exists(), "the worktree stands"
    assert pr_world._closes(state_dir) - closes_before == 1, survey

    # the cause's end — the host answers: the next survey takes the story
    # out with no second answer of the person
    control.clear_fails(state_dir)
    time.sleep(1.05)  # C2-1: the second run's start behind the first's
    code2, survey2, err2 = _survey(root)
    assert code2 == 0, (code2, survey2, err2)
    assert [u.get("id") for u in survey2.get("units") or []] == [], survey2
    assert pr_world._closes(state_dir) - closes_before == 2, survey2
    closure = closure_read(root, CYCLE, "story", FIX) or {}
    assert closure.get("state") == "closed", closure
    assert closure.get("closed"), closure
    assert closure.get("descoped") == f"blocked.{FIX}@{CYCLE}", closure
    assert pr_world._pull_states(state_dir).get("1") == "CLOSED", survey2


def test_a_descope_the_claim_keeps_stops_the_survey(tmp_path, monkeypatch):
    """(co-final-product-299 r3, ORCH-1903) the claim's cell: the story's
    claim held by another clone — the survey stops with the claim's own
    refusal, the host is asked nothing, the closure and the claim's file
    are untouched and the decision reads ``rejected`` on; the claim taken
    by this clone, the next survey takes the story out and closes the pull
    request. Red on `since`: the survey answered ok and went on."""
    root, state_dir = _pr_fix_world(tmp_path, monkeypatch)
    pr_world._team(root, CYCLE, state_dir, {FIX: "elsewhere"})
    from vsdd.state import claims
    from vsdd.state.cycles import closure_read
    from vsdd.state.decisions import decision_read
    from vsdd.state.runs import runs_list

    claim_file = claims.claim_path(root, CYCLE, f"story.{FIX}")
    claim_bytes = claim_file.read_bytes()
    closure_file = (root / ".factory" / "cycles" / CYCLE / "units"
                    / f"story.{FIX}.json")
    closure_bytes = closure_file.read_bytes()
    calls_before = len(control.calls(state_dir))
    code, survey, err = _survey(root)
    assert code == 1, (code, survey, err)
    assert survey.get("error") == pr_world._held_answer(root, CYCLE, FIX), \
        survey
    assert survey.get("run_id", "") == "", survey
    assert not runs_list(root, live=True), "no run stands open behind the stop"
    assert len(control.calls(state_dir)) == calls_before, \
        control.calls(state_dir)[-3:]
    assert pr_world._pull_states(state_dir).get("1") == "OPEN", survey
    assert closure_file.read_bytes() == closure_bytes, "the closure moved"
    assert claim_file.read_bytes() == claim_bytes, "the claim moved"
    settled = decision_read(root, f"blocked.{FIX}@{CYCLE}") or {}
    assert settled.get("status") == "rejected", settled

    # the way on: this clone takes the claim, the next survey takes the
    # story out with no second answer of the person
    from tests.unit.story_ready import run_vsdd

    took, out, err3 = run_vsdd(root, "claim", "take", f"story.{FIX}",
                               "--cycle", CYCLE, "--json",
                               environ={"HOME": str(root.parent)})
    assert took == 0, (out, err3)
    time.sleep(1.05)  # C2-1: the second run's start behind the first's
    code2, survey2, err2 = _survey(root)
    assert code2 == 0, (code2, survey2, err2)
    assert [u.get("id") for u in survey2.get("units") or []] == [], survey2
    closure = closure_read(root, CYCLE, "story", FIX) or {}
    assert closure.get("descoped") == f"blocked.{FIX}@{CYCLE}", closure
    assert pr_world._pull_states(state_dir).get("1") == "CLOSED", survey2


def test_the_close_leaves_a_rejected_decision_behind(tmp_path, monkeypatch):
    """(co-final-product-299 r3, ORCH-1903) the close's cell: the person's
    ``descope`` typed before any survey ran, the verify close asked through
    the real ``vsdd checkpoint verify`` — it refuses with the story's id,
    hands no decision of the story, and the decision reads ``rejected``
    behind it; the refusal's line names no ``vsdd decide`` command, the
    person has answered. Red on `since`: the close re-opened the decision
    and named the descope command again."""
    root = _prepare(tmp_path, monkeypatch)
    _ended_verify_run(root)
    _write_fix_story(root)
    _settle_blocked_descope(root)
    from vsdd.state.decisions import decision_read
    from vsdd.state.runs import run_open

    record = run_open(root, workflow="verify", cycle=CYCLE,
                      session="sess-299r3", subject="", request="")
    run_id = str(record.get("id", ""))
    head = sbp.head_of(root)
    support.store_pass(root, run_id, head, "", workflow="verify",
                       method="review-system",
                       agent_type="vsdd-factory:adversary", pass_=1,
                       name="review-adversary-l1-p1", findings=[])
    support.use_rounds(monkeypatch, [_round(run_id, head)], workflow="release")

    code, data, err = _checkpoint(root, run_id)
    assert data["ok"] is False, data
    assert "story S-9.02 is admitted to the cycle and neither delivered" \
           " nor descoped" in data["error"], data
    assert "vsdd decide" not in data["error"], data
    ids = [d.get("id") for d in data.get("decisions") or []]
    assert ids == [], data
    settled = decision_read(root, f"blocked.{FIX}@{CYCLE}") or {}
    assert settled.get("status") == "rejected", settled


def test_a_worktree_the_removal_could_not_take_is_loud(tmp_path, monkeypatch):
    """(co-final-product-299 r3, ORCH-1905) uncommitted work in the fix
    story's worktree, as the look played it, in the pull-request world and
    in local mode: the story is descoped, the worktree and its file stand,
    and the survey's notes hold git's refusal. Red on `since`: no test
    held the notes' words."""
    # the pull-request world
    root, state_dir = _pr_fix_world(tmp_path, monkeypatch)
    _dirty_worktree(root)
    code, survey, err = _survey(root)
    assert code == 0, (code, survey, err)
    assert [u.get("id") for u in survey.get("units") or []] == [], survey
    assert "the worktree could not be removed" in _notes_of(survey), survey
    from vsdd.state.cycles import closure_read
    from vsdd.state.worktrees import story_path

    assert story_path(root, FIX).exists(), "the worktree stands"
    assert (root / ".worktrees" / FIX / "by_hand.txt").exists(), "the file"
    closure = closure_read(root, CYCLE, "story", FIX) or {}
    assert closure.get("descoped") == f"blocked.{FIX}@{CYCLE}", closure
    assert pr_world._pull_states(state_dir).get("1") == "CLOSED", survey

    # local mode
    local = _prepare(tmp_path / "local", monkeypatch)
    _ended_verify_run(local)
    _write_fix_story(local)
    pr_world._worktree(local, FIX)
    _dirty_worktree(local)
    _settle_blocked_descope(local)
    code2, survey2, err2 = _survey(local)
    assert code2 == 0, (code2, survey2, err2)
    assert [u.get("id") for u in survey2.get("units") or []] == [], survey2
    assert "the worktree could not be removed" in _notes_of(survey2), survey2
    assert story_path(local, FIX).exists(), "the worktree stands"
    closure2 = closure_read(local, CYCLE, "story", FIX) or {}
    assert closure2.get("descoped") == f"blocked.{FIX}@{CYCLE}", closure2


def test_the_verify_surveys_descope_names_the_dependents(tmp_path,
                                                         monkeypatch):
    """(co-final-product-299 r3, ORCH-1904) a story of the cycle names the
    fix story in ``depends_on``; the verify survey takes the fix story out
    and its notes hold the sentence ``units.dependents_sentence`` composes
    for the road ``survey`` — compared with the helper's own answer, never
    with a literal. Red on `since`: the answer named neither the dependent
    nor the dependency."""
    root = _prepare(tmp_path, monkeypatch)
    _ended_verify_run(root)
    _write_fix_story(root)
    _write_dependent_story(root)
    _settle_blocked_descope(root)
    code, survey, err = _survey(root)
    assert code == 0, (code, survey, err)
    assert [u.get("id") for u in survey.get("units") or []] == [], survey
    from vsdd.state.cycles import closure_read
    from vsdd.state.surveys.units import dependents_sentence

    want = dependents_sentence(root, CYCLE, FIX, road="survey")
    assert want, "the helper composes no sentence here"
    assert want in _notes_of(survey), survey
    closure = closure_read(root, CYCLE, "story", FIX) or {}
    assert closure.get("descoped") == f"blocked.{FIX}@{CYCLE}", closure


def _write_dependent_story(root, story: str = "S-9.03", cycle: str = CYCLE,
                           depends: str = FIX) -> None:
    """A story artifact of the cycle that names the fix story in its
    ``depends_on``, with no closure of its own — unsettled, so the
    dependents' sentence names it."""
    rel = f".factory/stories/E-{story[2:].split('.', 1)[0]}/{story}.md"
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join([
        "---",
        f"id: {story}",
        'title: "The dependent story (test)"',
        "status: draft",
        f"cycle: {cycle}",
        "kind: fix",
        "priority: P0",
        "criticality: high",
        "contracts: []",
        f"depends_on: [{depends}]",
        "---",
        "",
        "## Acceptance criteria",
        "",
        "### AC-1",
        "",
        "It waits on the fix story no longer.",
        "",
    ]) + "\n", encoding="utf-8")


def test_the_merge_reject_the_host_keeps_is_not_undone(tmp_path, monkeypatch):
    """(co-final-product-299 r3's second pass, ORCH-1903) the close's cell
    the first pass read through ``blocked.<story>`` alone: the run admitted
    the story, its pull request awaits its merge, and the person settled
    the merge decision ``reject`` — the close, the host refusing
    ``pr close``, hands no decision of the story, names no ``vsdd decide``
    and leaves no ``blocked`` decision standing behind it, and the next
    survey, the host answering, closes the pull request and writes the
    closure with the merge decision's own id: one answer of the person.
    Red on the first pass's tree: the close opened ``blocked.S-9.02`` and
    named the descope command again, and the next survey admitted the
    story once more."""
    root, state_dir = _pr_fix_world(tmp_path, monkeypatch,
                                    settle_blocked=False)
    # the delivery leg's own stamp: the pull request awaits its merge
    from vsdd.state.cycles import closure_update

    closure_update(root, CYCLE, "story", FIX,
                   lambda record: record.setdefault("delivery", {})
                                         .update({"state": "awaiting_merge"}))
    head = sbp.head_of(root)
    code, survey, err = _survey(root)
    assert code == 0, (err, survey)
    run_id = survey["run_id"]
    from vsdd.state.surveys.packet import open_unit_decision

    open_unit_decision(
        root, cycle=CYCLE, kind="merge", unit=FIX,
        detail={"id": f"merge.{FIX}",
                "summary": f"story {FIX} awaits its merge",
                "detail": f"story {FIX}'s pull request awaits its merge"},
        run=run_id,
    )
    from tests.unit.story_ready import run_vsdd

    answered, out, err = run_vsdd(root, "decide", f"merge.{FIX}", "reject",
                                  "--json", environ={"HOME": str(root.parent)})
    assert answered == 0, (out, err)

    # the close, the host refusing pr close
    control.fail(state_dir, ["pr", "close"], 1, "the host refused the close")
    support.store_pass(root, run_id, head, "", workflow="verify",
                       method="review-system",
                       agent_type="vsdd-factory:adversary", pass_=1,
                       name="review-adversary-l1-p1", findings=[])
    support.use_rounds(monkeypatch, [_round(run_id, head)], workflow="release")
    closes_before = pr_world._closes(state_dir)
    code, data, err = _checkpoint(root, run_id)
    assert data["ok"] is False, data
    assert data["status"] == "partial", data
    assert "closing pull request 1: the host refused the close" \
        in data["error"], data
    assert "story S-9.02 is admitted to the cycle and neither delivered" \
        in data["error"], data
    assert "vsdd decide" not in data["error"], data
    ids = [d.get("id") for d in data.get("decisions") or []]
    assert ids == [], data
    from vsdd.state.cycles import closure_read
    from vsdd.state.decisions import decision_read

    assert _decision_standing(root, f"blocked.{FIX}@{CYCLE}") is None, \
        "no blocked decision stands behind the close"
    settled = decision_read(root, f"merge.{FIX}@{CYCLE}") or {}
    assert settled.get("status") == "rejected", settled
    # the close's own road tried the close once (the row's taking-out)
    assert pr_world._closes(state_dir) - closes_before == 1, data

    # the cause's end — the host answers: the next survey takes the story
    # out with no second answer of the person
    control.clear_fails(state_dir)
    time.sleep(1.05)  # C2-1: the second run's start behind the first's
    code2, survey2, err2 = _survey(root)
    assert code2 == 0, (code2, survey2, err2)
    assert [u.get("id") for u in survey2.get("units") or []] == [], survey2
    closure = closure_read(root, CYCLE, "story", FIX) or {}
    assert closure.get("state") == "closed", closure
    assert closure.get("descoped") == f"merge.{FIX}@{CYCLE}", closure
    assert pr_world._pull_states(state_dir).get("1") == "CLOSED", survey2
    assert pr_world._closes(state_dir) - closes_before == 2, survey2


def test_the_finding_descope_the_close_leaves_settled(tmp_path, monkeypatch):
    """(co-final-product-299 r3's second pass, ORCH-1903) the close's cell
    where the story's ``finding`` decision is settled ``descope``, the
    closure's pointer naming it: the close hands no decision of the story
    and names no ``vsdd decide`` — the person has answered — and the next
    survey takes the story out with the finding decision's own id. Red on
    the first pass's tree: the close opened ``blocked.S-9.02`` beside the
    settled finding decision and named the descope command, and the new
    decision stood open behind the taking-out."""
    root = _prepare(tmp_path, monkeypatch)
    _ended_verify_run(root)
    _write_fix_story(root)
    from tests.unit.story_ready import run_vsdd
    from vsdd.state.cycles import closure_update
    from vsdd.state.surveys.packet import open_unit_decision

    open_unit_decision(
        root, cycle=CYCLE, kind="finding", unit=FIX,
        detail={"id": f"finding.{FIX}",
                "summary": f"story {FIX} answers its finding",
                "detail": f"story {FIX} was admitted for its finding"},
        run="",
    )
    settled, out, err = run_vsdd(root, "decide", f"finding.{FIX}", "descope",
                                 "--json", environ={"HOME": str(root.parent)})
    assert settled == 0, (out, err)
    closure_update(root, CYCLE, "story", FIX,
                   lambda record: record.update(
                       {"decision": f"finding.{FIX}"}))
    from vsdd.state.cycles import closure_read
    from vsdd.state.decisions import decision_read
    from vsdd.state.runs import run_open

    record = run_open(root, workflow="verify", cycle=CYCLE,
                      session="sess-299r3", subject="", request="")
    run_id = str(record.get("id", ""))
    head = sbp.head_of(root)
    support.store_pass(root, run_id, head, "", workflow="verify",
                       method="review-system",
                       agent_type="vsdd-factory:adversary", pass_=1,
                       name="review-adversary-l1-p1", findings=[])
    support.use_rounds(monkeypatch, [_round(run_id, head)], workflow="release")

    code, data, err = _checkpoint(root, run_id)
    assert data["ok"] is False, data
    assert "story S-9.02 is admitted to the cycle and neither delivered" \
        in data["error"], data
    assert "vsdd decide" not in data["error"], data
    ids = [d.get("id") for d in data.get("decisions") or []]
    assert ids == [], data
    answer = decision_read(root, f"finding.{FIX}@{CYCLE}") or {}
    assert (answer.get("status"), answer.get("choice")) == \
        ("rejected", "descope"), answer
    assert _decision_standing(root, f"blocked.{FIX}@{CYCLE}") is None, \
        "no blocked decision stands behind the close"

    time.sleep(1.05)  # C2-1: the second run's start behind the first's
    code2, survey2, err2 = _survey(root)
    assert code2 == 0, (code2, survey2, err2)
    assert [u.get("id") for u in survey2.get("units") or []] == [], survey2
    closure = closure_read(root, CYCLE, "story", FIX) or {}
    assert closure.get("descoped") == f"finding.{FIX}@{CYCLE}", closure


def test_the_kept_stop_carries_what_the_survey_gathered(tmp_path, monkeypatch):
    """(co-final-product-299 r3-C1-1) two fix stories in one survey, the
    first descoped, the second's taking-out kept — the stop's answer
    carries what the survey gathered with the first, the sentence the
    dependents' helper composes and, where the first story's worktree is
    dirty, git's refusal. Red on the first pass's tree: the stop rode no
    gathered errors, and no survey said them again."""
    root, state_dir = _pr_fix_world(tmp_path, monkeypatch)
    _write_fix_story(root, story="S-8.01")
    develop = pr_world._git(root, "rev-parse", pr_world.TARGET).strip()
    pr_world._stamp_target(root, CYCLE, "S-8.01", develop)
    _settle_blocked_descope(root, story="S-8.01")
    _write_dependent_story(root, story="S-8.03", depends="S-8.01")
    from vsdd.state.cycles import closure_read
    from vsdd.state.surveys.units import dependents_sentence

    want = dependents_sentence(root, CYCLE, "S-8.01", road="survey")
    assert want, "the helper composes no sentence here"
    control.fail(state_dir, ["pr", "close"], 1, "the host refused the close")
    code, survey, err = _survey(root)
    assert code == 1, (code, survey, err)
    assert survey.get("error") == ("closing pull request 1: the host refused"
                                   " the close"), survey
    gathered = list(survey.get("errors") or [])
    assert want in gathered, (gathered, want)
    closure = closure_read(root, CYCLE, "story", "S-8.01") or {}
    assert closure.get("descoped") == f"blocked.S-8.01@{CYCLE}", closure

    # the cause's end: no survey says the first story's taking-out again —
    # it is answered once, in the stopped survey's own answer
    control.clear_fails(state_dir)
    time.sleep(1.05)  # C2-1: the second run's start behind the first's
    code2, survey2, err2 = _survey(root)
    assert code2 == 0, (code2, survey2, err2)
    assert [u.get("id") for u in survey2.get("units") or []] == [], survey2
    assert want not in _notes_of(survey2), survey2
    closure = closure_read(root, CYCLE, "story", FIX) or {}
    assert closure.get("descoped") == f"blocked.{FIX}@{CYCLE}", closure

    # the same cell with the first story's worktree dirty: git's refusal
    # rides the answer too
    root2, state_dir2 = _pr_fix_world(tmp_path / "dirty", monkeypatch)
    _write_fix_story(root2, story="S-8.01")
    develop2 = pr_world._git(root2, "rev-parse", pr_world.TARGET).strip()
    pr_world._worktree(root2, "S-8.01")
    pr_world._stamp_target(root2, CYCLE, "S-8.01", develop2)
    _dirty_worktree(root2, story="S-8.01")
    _settle_blocked_descope(root2, story="S-8.01")
    _write_dependent_story(root2, story="S-8.03", depends="S-8.01")
    control.fail(state_dir2, ["pr", "close"], 1, "the host refused the close")
    code3, survey3, err3 = _survey(root2)
    assert code3 == 1, (code3, survey3, err3)
    gathered3 = list(survey3.get("errors") or [])
    assert any("the worktree could not be removed" in one
               for one in gathered3), gathered3
    want2 = dependents_sentence(root2, CYCLE, "S-8.01", road="survey")
    assert want2, "the helper composes no sentence here"
    assert want2 in gathered3, (gathered3, want2)
    closure2 = closure_read(root2, CYCLE, "story", "S-8.01") or {}
    assert closure2.get("descoped") == f"blocked.S-8.01@{CYCLE}", closure2


# ----------------------- r3-C2-1 at the close-out: one rule, one predicate
#
# (co-final-product-299-r3-C2-1, ridden by the round of
# co-final-product-418): the close decides from the predicate's blocking
# decision alone — state/story_unit.py::unit_decisions(...)["blocking"].


def _played_close(root, monkeypatch, head):
    """One verify run, its round passed, its close asked: the answer."""
    code, survey, err = _survey(root)
    assert code == 0, (err, survey)
    run = survey["run_id"]
    support.store_pass(root, run, head, "", workflow="verify",
                       method="review-system",
                       agent_type="vsdd-factory:adversary", pass_=1,
                       name="review-adversary-l1-p1", findings=[])
    support.use_rounds(monkeypatch, [_round(run, head)], workflow="release")
    code, data, err = _checkpoint(root, run)
    return data


def test_the_close_hands_an_open_decision_of_another_kind(tmp_path, monkeypatch):
    """(r3-C2-1, the pointer's cell) the story's ``finding`` decision stands
    open and the story closure's pointer names it: the close hands
    ``finding.S-9.02``, opens no ``blocked`` decision beside it, and the
    line names the finding decision's own descope; typed as printed it
    exits 0, and the next survey takes the story out with the finding
    decision's id. Red before the close-out's round: the close opened
    ``blocked.S-9.02`` beside the open finding decision and named the
    blocked command, which settles a decision no survey then reads."""
    root = _prepare(tmp_path, monkeypatch)
    _ended_verify_run(root)
    _write_fix_story(root)
    from tests.unit.story_ready import run_vsdd
    from vsdd.state.cycles import closure_read, closure_update
    from vsdd.state.surveys.packet import open_unit_decision

    open_unit_decision(
        root, cycle=CYCLE, kind="finding", unit=FIX,
        detail={"id": f"finding.{FIX}",
                "summary": f"story {FIX} answers its finding",
                "detail": f"story {FIX} was admitted for its finding"},
        run="",
    )
    closure_update(root, CYCLE, "story", FIX,
                   lambda record: record.update({"decision": f"finding.{FIX}"}))
    head = sbp.head_of(root)

    data = _played_close(root, monkeypatch, head)
    assert data["ok"] is False, data
    ids = [d.get("id") for d in data.get("decisions") or []]
    assert ids == [f"finding.{FIX}"], data
    line = data["error"]
    assert f"vsdd decide finding.{FIX} descope" in line, line
    assert f"vsdd decide blocked.{FIX}" not in line, line
    # typed as printed: exit 0
    code_typed, out, err_typed = run_vsdd(
        root, "decide", f"finding.{FIX}", "descope", "--json",
        environ={"HOME": str(root.parent)})
    assert code_typed == 0, (out, err_typed)

    # the next survey takes the story out with the finding decision's id
    time.sleep(1.05)  # the second run's start behind the first's
    code2, survey2, err2 = _survey(root)
    assert code2 == 0, (code2, survey2, err2)
    assert [u.get("id") for u in survey2.get("units") or []] == [], survey2
    closure = closure_read(root, CYCLE, "story", FIX) or {}
    assert closure.get("descoped") == f"finding.{FIX}@{CYCLE}", closure


def test_the_close_names_the_first_open_kinds_own_descope(tmp_path, monkeypatch):
    """(r3-C2-1, the order's cell) a ``spec-gap`` decision of the story
    stands open beside the person's settled ``descope`` of the ``blocked``
    one, no pointer: the admission reads the spec-gap first, so the close
    hands ``spec-gap.S-9.02`` and names its own descope — the person types
    it, and the next survey takes the story out with the spec-gap
    decision's id. Red before the close-out's round: the close read the
    settled ``blocked`` decision, handed nothing and named no command."""
    root = _prepare(tmp_path, monkeypatch)
    _ended_verify_run(root)
    _write_fix_story(root)
    _settle_blocked_descope(root)
    from tests.unit.story_ready import run_vsdd
    from vsdd.state.cycles import closure_read
    from vsdd.state.surveys.packet import open_unit_decision

    open_unit_decision(
        root, cycle=CYCLE, kind="spec-gap", unit=FIX,
        detail={"id": f"spec-gap.{FIX}",
                "summary": f"story {FIX} closes its specification gap",
                "detail": f"story {FIX} was admitted over a specification"
                          " gap"},
        run="",
    )
    head = sbp.head_of(root)

    data = _played_close(root, monkeypatch, head)
    assert data["ok"] is False, data
    ids = [d.get("id") for d in data.get("decisions") or []]
    assert ids == [f"spec-gap.{FIX}"], data
    line = data["error"]
    assert f"vsdd decide spec-gap.{FIX} descope" in line, line
    code_typed, out, err_typed = run_vsdd(
        root, "decide", f"spec-gap.{FIX}", "descope", "--json",
        environ={"HOME": str(root.parent)})
    assert code_typed == 0, (out, err_typed)

    time.sleep(1.05)  # the second run's start behind the first's
    code2, survey2, err2 = _survey(root)
    assert code2 == 0, (code2, survey2, err2)
    assert [u.get("id") for u in survey2.get("units") or []] == [], survey2
    closure = closure_read(root, CYCLE, "story", FIX) or {}
    assert closure.get("descoped") == f"spec-gap.{FIX}@{CYCLE}", closure


def test_the_limits_cell_leaves_the_persons_answer_settled(tmp_path, monkeypatch):
    """(r3-C2-1, the limit's cell) the story closure's pointer names a
    decision settled with another choice — a ``spec-gap`` answered
    ``amend`` — and the person's ``descope`` of the ``blocked`` decision
    stands behind it: the first close opens the ``blocked`` decision and
    asks, and the second, after the person's answer, hands nothing and
    names no command — no survey reads that descope, the round's limit said
    on rewrite/spec/workflows/verify.md. Red before the close-out's guards
    are kept: the second close opens the person's decision again, in a
    loop."""
    root = _prepare(tmp_path, monkeypatch)
    _ended_verify_run(root)
    _write_fix_story(root)
    from tests.unit.story_ready import run_vsdd
    from vsdd.state.cycles import closure_update
    from vsdd.state.decisions import decision_read
    from vsdd.state.surveys.packet import open_unit_decision

    open_unit_decision(
        root, cycle=CYCLE, kind="spec-gap", unit=FIX,
        detail={"id": f"spec-gap.{FIX}",
                "summary": f"story {FIX} closes its specification gap",
                "detail": f"story {FIX} was admitted over a specification"
                          " gap"},
        run="",
    )
    answered, out, err = run_vsdd(root, "decide", f"spec-gap.{FIX}", "amend",
                                  "--json", environ={"HOME": str(root.parent)})
    assert answered == 0, (out, err)
    closure_update(root, CYCLE, "story", FIX,
                   lambda record: record.update({"decision": f"spec-gap.{FIX}"}))
    head = sbp.head_of(root)

    data = _played_close(root, monkeypatch, head)
    assert data["ok"] is False, data
    assert [d.get("id") for d in data.get("decisions") or []] == \
        [f"blocked.{FIX}"], data
    assert f"vsdd decide blocked.{FIX} descope" in data["error"], data
    # the person's answer, typed as the line prints it
    _type_every_decide(root, data["error"])
    settled = decision_read(root, f"blocked.{FIX}@{CYCLE}") or {}
    assert (settled.get("status"), settled.get("choice")) == \
        ("rejected", "descope"), settled

    # the close is asked again: the person's answer stands, nothing is
    # opened or handed, and the line names no command
    time.sleep(1.05)  # the second run's start behind the first's
    data2 = _played_close(root, monkeypatch, head)
    assert data2["ok"] is False, data2
    assert [d.get("id") for d in data2.get("decisions") or []] == [], data2
    assert "vsdd decide" not in data2["error"], data2
    settled2 = decision_read(root, f"blocked.{FIX}@{CYCLE}") or {}
    assert settled2.get("status") == "rejected", settled2


# ------------------------------------------------------ the queue's key rule


def test_the_caller_key_is_carried(tmp_path, monkeypatch):
    """Sanity of the harness itself: the real survey runs under the
    project's own caller key, the queue's cover included."""
    root = _prepare(tmp_path, monkeypatch)
    code, survey, err = _survey(root)
    assert code == 0, (err, survey)
    assert survey.get("cycle") == CYCLE, survey
    assert caller_key(root), "no caller key: the survey answered [origin/unjudged]"


def test_the_second_close_hands_the_standing_open_decision(tmp_path,
                                                           monkeypatch):
    """(co-final-product-418-C1-2) the limit cell's second close before the
    person answers: the closure's pointer names the ``spec-gap`` decision
    settled ``amend``, the first close opened ``blocked.<story>`` and handed
    it, and the second close hands the same record as it stands — its
    ``opened`` stamp unchanged — where the store's opener would have
    replaced it. Red before the round: the branch was reached by no test,
    and taken out the opener replaced the record under the person's eye."""
    root = _prepare(tmp_path, monkeypatch)
    _ended_verify_run(root)
    _write_fix_story(root)
    from tests.unit.story_ready import run_vsdd
    from vsdd.state.cycles import closure_update
    from vsdd.state.decisions import decision_read
    from vsdd.state.surveys.packet import open_unit_decision

    open_unit_decision(
        root, cycle=CYCLE, kind="spec-gap", unit=FIX,
        detail={"id": f"spec-gap.{FIX}",
                "summary": f"story {FIX} closes its specification gap",
                "detail": f"story {FIX} was admitted over a specification"
                          " gap"},
        run="",
    )
    answered, out, err = run_vsdd(root, "decide", f"spec-gap.{FIX}", "amend",
                                  "--json", environ={"HOME": str(root.parent)})
    assert answered == 0, (out, err)
    closure_update(root, CYCLE, "story", FIX,
                   lambda record: record.update({"decision": f"spec-gap.{FIX}"}))
    head = sbp.head_of(root)

    data = _played_close(root, monkeypatch, head)
    assert data["ok"] is False, data
    assert [d.get("id") for d in data.get("decisions") or []] == \
        [f"blocked.{FIX}"], data
    first = decision_read(root, f"blocked.{FIX}@{CYCLE}") or {}

    # the close is asked again before the person answers: the standing
    # record is handed as it stands, its `opened` stamp unchanged
    time.sleep(1.05)  # the second run's start behind the first's
    data2 = _played_close(root, monkeypatch, head)
    assert data2["ok"] is False, data2
    assert [d.get("id") for d in data2.get("decisions") or []] == \
        [f"blocked.{FIX}"], data2
    second = decision_read(root, f"blocked.{FIX}@{CYCLE}") or {}
    assert second.get("opened") == first.get("opened"), (first, second)
    assert second.get("status") == "open", second
