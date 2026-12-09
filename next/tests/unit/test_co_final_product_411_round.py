"""The close-out's round on a judged frame's waive-coverage
(co-final-product-161-C2-3).

A judged frame's project-run decision — ``finding.plan`` at a hub-level or
single project's run — is read at the subject the run's records carry
(``''``, the one subject rule ``surveys.row_stages._judge_subject``) while
the person's waivers sit on ``finding.<workflow>``. The word of a settled
``waive-coverage`` is therefore formed at the subject the verdict is read
at — the one home of the key's form, ``verdicts._waivers_named`` — so the
person's settlement waives the item of the frame's own verdict and the
frame's next run does not open the decision again. A story's
``waive-coverage`` reads as it did (there the read subject and the decision
unit coincide) and a ``waive`` with a key answers as it did. Every test
here plays the real ``bin/vsdd decide`` on a pseudo-terminal, as a person's
terminal does.
"""

from __future__ import annotations

import json

from .test_flags_approve_decide import _run_bin
from .test_survey_build_frames import _checkpoint, _prepare
from .test_verdicts import SUBJECT

#: The cycle the plan run and its finding decision stand in (the survey
#: builders' own, re-exported by the landed frame tests).
from .test_survey_build_frames import CYCLE  # noqa: F401

#: The uncovered item of the plan world: the wave's story, which the
#: review passes never mark checked.
_PLAN_ITEM = SUBJECT
_COVERAGE_KEY = f"coverage::{SUBJECT}"


def _decide(root, *args):
    """One real ``vsdd decide --json ...`` on a pty: ``(code, reply, stderr)``."""
    proc = _run_bin(root, "decide", "--json", *args)
    reply = json.loads(proc.stdout) if proc.stdout.strip() else {}
    return proc.returncode, reply, proc.stderr


def _plan_run(tmp_path, monkeypatch):
    """The plan frame's project run with one item uncovered: the survey
    project's plan run over the wave's story, two counted review passes
    whose coverage marks nothing. The premise is measured, not assumed:
    the caller asserts the verdict it needs."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import gate_evidence
    from vsdd.state import steps as steps_mod
    from vsdd.state.runs import run_open

    monkeypatch.setitem(gate_evidence._REGISTERED, "plan",
                        lambda root, subject, run, wait=0, retry="":
                        {"ok": True, "state": "ok", "passed": True,
                         "metrics": {"estimate": {"agents": 1}}})
    root = _prepare(tmp_path, admit=False)
    run = run_open(root, workflow="plan", cycle=CYCLE, session="s-real",
                   subject="", request="")
    head = head_sha(root)
    for name, pass_ in (("review-adversary-l1-p1", 1),
                        ("review-adversary-l1-p2", 2)):
        result = {
            "step": {"run": run.get("id", ""), "workflow": "plan",
                     "name": name, "subject": "", "method": "review-stories",
                     "attempt": 1, "loop": 1, "pass": pass_},
            "agent_type": "vsdd-factory:adversary",
            "status": "done", "summary": "", "head": head, "artifacts": [],
            "gates": [],
            "data": {"reviewed_sha": head, "findings": [],
                     "claim_checks": [], "coverage": []},
        }
        steps_mod.store_step(root, result, "vsdd-factory:adversary", head)
    return root


def test_a_plan_frames_waive_coverage_waives_the_frames_verdict(
        tmp_path, monkeypatch):
    """The rider's play: in a plan world with an item uncovered, the
    ``waive-coverage`` the packet offers on ``finding.plan`` waives the item
    of the frame's own verdict — the coverage key leaves the blocking list
    and the item leaves ``coverage_missing``, in the plain read and in the
    judged cycle's read — and the run that follows closes on the settled
    waiver instead of opening the decision again."""
    from vsdd.state import verdicts
    from vsdd.state.cycles import closure_read
    from vsdd.state.decisions import decision_open, decision_read
    from vsdd.state.runs import run_open

    root = _plan_run(tmp_path, monkeypatch)
    before = verdicts.verdict(root, "", workflow="plan", waivers_from="plan")
    assert _PLAN_ITEM in before["coverage_missing"], before["coverage_missing"]
    assert _COVERAGE_KEY in [f["key"] for f in before["blocking"]], (
        before["blocking"])

    decision_open(root, cycle=CYCLE, kind="finding", subject="plan",
                  packet="# the plan review's uncovered item")
    code, reply, err = _decide(root, "finding.plan", "waive-coverage",
                               f"item={_PLAN_ITEM}", "--", "covered by hand")
    assert code == 0, (reply, err)
    record = decision_read(root, "finding.plan")
    assert record["status"] == "approved", record
    assert record["values"] == {"item": _PLAN_ITEM}, record

    after = verdicts.verdict(root, "", workflow="plan", waivers_from="plan")
    assert after["coverage_missing"] == [], after["coverage_missing"]
    keys = [f["key"] for f in after["blocking"]]
    assert _COVERAGE_KEY not in keys, keys
    cycled = verdicts.verdict(root, "", workflow="plan",
                              waivers_from="plan", cycle=CYCLE)
    assert cycled["coverage_missing"] == [], cycled["coverage_missing"]
    cycled_keys = [f["key"] for f in cycled["blocking"]]
    assert _COVERAGE_KEY not in cycled_keys, cycled_keys

    late = run_open(root, workflow="plan", cycle=CYCLE, session="s-real-2",
                    subject="", request="")
    code, data, err = _checkpoint(root, "plan", late.get("id", ""))
    closure = closure_read(root, CYCLE, "plan", "") or {}
    assert closure.get("state") == "closed", (closure, code, data, err)


def test_a_story_s_waive_coverage_reads_as_it_did(tmp_path):
    """The bound, the story's side: the item and its coverage key leave the
    story's verdict, and the word the settlement forms is the story's own —
    there the read subject and the decision unit coincide, as on the base."""
    from .test_co_final_product_161_round import _stopped
    from vsdd.state import verdicts
    from vsdd.state.decisions import decision_read

    root = _stopped(tmp_path)
    before = verdicts.public_verdict(root, SUBJECT)
    assert "AC-2" in before["coverage_missing"], before["coverage_missing"]

    code, reply, err = _decide(root, "finding." + SUBJECT, "waive-coverage",
                               "item=AC-2", "--", "covered by hand")
    assert code == 0, (reply, err)
    record = decision_read(root, "finding." + SUBJECT)
    assert record["status"] == "approved", record
    after = verdicts.public_verdict(root, SUBJECT)
    assert "AC-2" not in after["coverage_missing"], after["coverage_missing"]
    keys = [f["key"] for f in after["blocking"]]
    assert f"coverage:{SUBJECT}:AC-2" not in keys, keys
    assert verdicts.waivers(root, SUBJECT) == [f"coverage:{SUBJECT}:AC-2"]
