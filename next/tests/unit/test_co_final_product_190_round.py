"""ORCH-712 (the round co-final-product-190): on a specification — or a
plan — whose review stopped at its cap with findings open, the person's
approval is their acceptance of what stands open, and the record keeps both
the sentence and the count (the director's answer on USER row 71, on the
owner's behalf, way (b), with its three terms).

The gate is the settle-check row ``vsdd.state.decisions:_cap_note_settle_check``
(a decision's gate, next/plugins/vsdd-factory/py/vsdd/state/decisions.py::
settle_decision): a bare ``approve`` of a decision whose close's review
stopped at its cap with one or more findings open is refused
``note_required`` with the count and the command to type; the note kept in
the record is the person's sentence, and the settlement stores the count in
``open_findings``. A finding the person waived is not open: the verdict is
read with the decision unit's waivers, as the packet reads it, so a capped
review whose every open finding was waived approves bare. A fault of the
read is never a pass: the store's own error leaves as raised and anything
else the table answers ``settle_check_broken``.

The bound: a converged review's approval — and ``revise`` and ``drop`` in
every world — answers as without the rule; the record and the answer change
only where the close's verdict is the cap with one or more findings open.
The packet is not changed: the summary's words are the count's one source,
and the differential test holds the gate and the packet equal cell by cell
over the grid (the ruling's D1; making the two reads one function is a rider
for after fix-stuck-packet-wall is stacked).

How the check gets from a decision record to the subject its review is read
at, for each close that can cap: the decision kinds whose close can cap are
``spec`` and ``plan``. The close behind a decision is the run of the
decision's cycle that was live when the decision opened (ORCH-1153, ruling
way (a)): of the cycle's runs, those whose frame can open a bare decision of
the kind — for a ``spec`` decision the ``spec`` and ``feature`` frames, the
``ingest`` frame with no subject, and the ``multi`` where the run record
holds the amendment — the one whose ``start <= opened <= ended`` (the stamps
are whole seconds: both ends count). Exactly one, its own workflow's review
is read, and only the review records its own run stored: a candidate that
stored no step record of its frame's loop ran no review, and the gate holds
nothing — the settle step's reopen of a stale specification, whose packet
prints no verdict, is such a close, and its re-approval is not asked (the
packet's head sentence is read from its one name). A ``multi`` run answers
no review at all; where no such run or
more than one stands the approval is never silent: the review of every
workflow that could have closed there is read, and where one names the cap
with one or more open the gate asks, the refusal saying that the close
could not be told. The cycle's own record is read before the runs: a record
that cannot be read is the store's own error, one that is absent is refused
``unknown_cycle``, never read as the standing cycle. A read that cannot
measure — the empty verdict over review records that stand, a second open
cycle's pooled read — is the untold ask (co-final-product-190-r2-C2-1): a
bare approve is refused ``note_required`` with the sentence that the close
could not be told and no count, and an approve with a sentence settles
writing no count; never ``settle_check_broken`` there, which stays for a
fault of a read.
The subject is the one the judged frames' project runs
carry (the empty subject; a reference ingest opens no decision), read by
``packet.review_loops``: the unit's own loop at the records' subject with
the decision unit's waivers, the scenario loop at ``scenarios`` — exactly
the reads :func:`packet.close_review` makes for the packet's summary. The
importer's own settle (who settles: ``import``, ridden on the record the
rows are handed) is no person's approval of a review: the row holds nothing
against it, and the stored record's keys keep the order the base wrote.
A note is a sentence: one of
blanks, controls or invisible characters alone is refused (the class read
from its one home, ``vsdd.state.convergence.SENTENCE_CHARACTER``).

Measured red on the base 51ab7404 (2026-12-07), through the real ``vsdd
decide`` on the landed worlds: on a specification capped with two findings
open a bare ``vsdd decide spec approve`` settled approved with no note and
no count, exactly as a converged approval settles. The same base plays the
proofs' world: five scripts under tests/e2e/proofs/scripts answer
``spec = "approve"`` (READ, NOT CHANGED, per the director's term (ii)) — the
driver's row 4 types the bare answer, the refuse of the gate answers the
typed call in error, the same fingerprint answers again and
``_repeat_guard`` raises the ``needs_person`` stop: a proof whose
specification did not converge stops there and is not counted as passed.

Every case runs the real survey, checkpoint and decide in process through
the dispatcher with HOME outside the project; no case starts a session or
reaches a network, and none reads a design page by a built path.
"""

from __future__ import annotations

import json
from importlib import import_module

import pytest

from . import survey_plan_project as spp
from ._team_claims import person as team_person
from ._team_sync import hook
from .test_fix_spec_close_packet import (
    _capped,
    _finding,
    _ingest_world,
    _packet,
    _review,
    _spec_world,
    CLAIM,
    CLAIM_TITLE,
    ITER,
    ITER_TITLE,
)

SENTENCE = "sample size and the standing contract are accepted"

#: The refusal's own line: the count and what to type, no door named, the
#: id as the person typed it (ORCH-1155).
COMMAND_LINE = "spec approve -- <why the open findings are accepted>"


def _person(root, tmp_path, *tokens):
    """One in-process ``vsdd decide`` typed as a person: no caller marker,
    HOME outside the project."""
    return spp.vsdd(root, *tokens, key="", tmp=tmp_path)


def _person_json(root, tmp_path, *tokens):
    """The call with --json: it rides with the tokens before the first
    ``--`` (the note's separator), never inside the note."""
    tokens = list(tokens)
    at = tokens.index("--") if "--" in tokens else len(tokens)
    tokens.insert(at, "--json")
    code, out, err = _person(root, tmp_path, *tokens)
    data = json.loads(out) if out.strip() else {}
    return code, data, err


def _record(root, cycle=spp.CYCLE, ident: str = "spec") -> dict:
    from vsdd.state.decisions import decision_read

    return decision_read(root, f"{ident}@{cycle}") or {}


def _head_line(root, cycle=spp.CYCLE, ident: str = "spec") -> str:
    """The packet's summary: its head's third line, the close's own verdict
    of the review (ORCH-686)."""
    return _packet(root, cycle, ident).splitlines()[2]


# ------------------------------------------------------------- the gate ---


def test_a_capped_spec_approve_is_refused_without_a_note(tmp_path, monkeypatch):
    """The leg's world: two high findings open, the close at its cap. The
    bare approve is refused ``note_required`` with the count and the
    command, nothing is written and the decision stays open. RED ON THE
    BASE 51ab7404: the bare approve settled approved."""
    root, code, data = _spec_world(
        tmp_path, monkeypatch,
        _capped(_finding(ITER, ITER_TITLE), _finding(CLAIM, CLAIM_TITLE)))
    assert code == 0, data
    assert data["status"] == "needs_human", data
    path = (root / ".factory" / "cycles" / spp.CYCLE / "decisions" / "spec.json")
    before = path.read_bytes()
    code2, answer, _err = _person_json(
        root, tmp_path, "decide", "spec", "approve")
    assert code2 == 1, answer
    assert answer["error"] == "note_required", answer
    assert "2 findings open" in answer["message"], answer
    assert COMMAND_LINE in answer["message"], answer
    assert answer["decision"] is None, answer
    assert path.read_bytes() == before, "a refused settle wrote the record"
    assert _record(root)["status"] == "open", _record(root)
    assert _record(root)["choice"] == "", _record(root)


def test_a_capped_spec_approval_keeps_the_note_and_the_count(tmp_path, monkeypatch):
    """The approve with the person's sentence settles; the record holds the
    note and the count of the findings left open; the answer carries the
    count and says approved with 2 findings open. RED ON THE BASE: no
    refusal, no count, and the plain answer of the base."""
    root, code, data = _spec_world(
        tmp_path, monkeypatch,
        _capped(_finding(ITER, ITER_TITLE), _finding(CLAIM, CLAIM_TITLE)))
    assert code == 0, data
    code2, answer, _err = _person_json(
        root, tmp_path, "decide", "spec", "approve", "--", SENTENCE)
    assert code2 == 0, answer
    assert answer["error"] == "", answer
    assert answer["message"] == "approved with 2 findings open", answer
    assert answer["open_findings"] == 2, answer
    record = _record(root)
    assert record["status"] == "approved", record
    assert record["note"] == SENTENCE, record
    assert record["open_findings"] == 2, record
    assert record["choice"] == "approve", record


def test_the_plain_answer_names_the_count(tmp_path, monkeypatch):
    """The same rule in the plain answer: the refusal names the count and
    the command, the settlement answers approved with 2 findings open
    beside the note, without --json."""
    root, code, data = _spec_world(
        tmp_path, monkeypatch,
        _capped(_finding(ITER, ITER_TITLE), _finding(CLAIM, CLAIM_TITLE)))
    assert code == 0, data
    code2, out, _err = _person(root, tmp_path, "decide", "spec", "approve")
    assert code2 == 1, out
    assert "note_required" in out, out
    assert "2 findings open" in out, out
    assert COMMAND_LINE in out, out
    code3, out3, _err3 = _person(
        root, tmp_path, "decide", "spec", "approve", "--", SENTENCE)
    assert code3 == 0, out3
    assert "approved with 2 findings open" in out3, out3
    assert '"open_findings": 2' in out3, out3


def test_a_converged_spec_approves_bare_as_on_the_base(tmp_path, monkeypatch):
    """The bound, converged side: a converged review's bare approval
    settles as on the base — no refusal, no count on the record, no count
    in the answer."""
    root, code, data = _spec_world(tmp_path, monkeypatch, [(1, [])])
    assert code == 0, data
    code2, answer, _err = _person_json(root, tmp_path, "decide", "spec", "approve")
    assert code2 == 0, answer
    record = _record(root)
    assert record["status"] == "approved", record
    assert "open_findings" not in record, record
    assert "open_findings" not in answer, answer
    assert answer["message"] == "", answer


def test_a_capped_review_whose_findings_are_all_waived_approves_bare(
        tmp_path, monkeypatch):
    """The waivers hold (the ruling's bound): both findings waived on
    ``finding.spec``, the decision unit — the gate reads the verdict with
    them, and the waived verdict is converged: the packet's summary is
    'ready to approve', nothing stands open, and the bare approve settles
    as a converged one, no count on the record. Measured on the tree: the
    packet named the cap with 0 findings open on the gate-less base and
    'ready to approve' with the verdict read at the waivers; the gate and
    the packet agree by the same read. RED UNDER THE BREAK THAT READS
    WITHOUT THE WAIVERS: the bare approve is then refused on the two
    unwaived findings the packet does not print."""
    from vsdd.state.decisions import decision_open, settle_decision

    def waive(root, _run_id):
        decision_open(root, cycle=spp.CYCLE, kind="finding", subject="spec",
                      packet="# the specification review's findings")
        settle_decision(root, f"finding.spec@{spp.CYCLE}", "waive",
                        [("key", ITER), ("key", CLAIM)],
                        "the person waives both", spp.SESSION_ID)

    root, code, data = _spec_world(
        tmp_path, monkeypatch,
        _capped(_finding(ITER, ITER_TITLE), _finding(CLAIM, CLAIM_TITLE)),
        before_checkpoint=waive)
    assert code == 0, data
    assert _head_line(root) == "the specification is ready to approve", _packet(root)
    code2, answer, _err = _person_json(root, tmp_path, "decide", "spec", "approve")
    assert code2 == 0, answer
    record = _record(root)
    assert record["status"] == "approved", record
    assert "open_findings" not in record, record
    assert record["note"] == "", record
    assert "open_findings" not in answer, answer
    assert answer["message"] == "", answer


def test_a_scenario_loop_capped_beside_a_converged_review_asks(
        tmp_path, monkeypatch):
    """The specification loop converged in one clean pass, the scenario
    loop stopped at its cap with three findings open: the close opens, and
    the gate asks — the count is the scenario loop's three."""
    hidden = [
        _finding("scenarios:hs-001-two-readings",
                 "the clause of .factory/holdout/HS-001.md reads two ways",
                 path=".factory/holdout/HS-001.md"),
        _finding("scenarios:hs-002-missing-step",
                 "HS-002 names a step the product lacks",
                 path=".factory/holdout/HS-002.md"),
        _finding("scenarios:hs-003-long-form",
                 "HS-003 cannot be met", path=".factory/holdout/HS-003.md"),
    ]
    root, code, data = _spec_world(tmp_path, monkeypatch, [(1, [])],
                                   scenarios=_capped(*hidden))
    assert code == 0, data
    assert data["status"] == "needs_human", data
    assert _head_line(root).endswith("with 3 findings open"), _packet(root)
    code2, answer, _err = _person_json(root, tmp_path, "decide", "spec", "approve")
    assert code2 == 1, answer
    assert answer["error"] == "note_required", answer
    assert "3 findings open" in answer["message"], answer
    code3, answer3, _err3 = _person_json(
        root, tmp_path, "decide", "spec", "approve", "--", SENTENCE)
    assert code3 == 0, answer3
    assert _record(root)["open_findings"] == 3, _record(root)


def test_the_ingest_close_is_held_to_the_same_rule(tmp_path, monkeypatch):
    """The same rule at the ingest (the rider): the project ingest's close
    at its cap of 2 with one finding open refuses the bare approve, and the
    sentence settles with the count."""
    contract = "spec:contract-cap-190"
    title = "the recovered contract names no error path"
    root, code, data = _ingest_world(
        tmp_path, [(pass_, [_finding(contract, title,
                                     path=".factory/specs/architecture/x.md")])
                   for pass_ in (1, 2)])
    assert code == 0, data
    assert data["status"] == "needs_human", data
    assert _head_line(root, "_standing").endswith("with 1 finding open"), _packet(root, "_standing")
    code2, answer, _err = _person_json(root, tmp_path, "decide", "spec", "approve")
    assert code2 == 1, answer
    assert answer["error"] == "note_required", answer
    assert "1 finding open" in answer["message"], answer
    code3, answer3, _err3 = _person_json(
        root, tmp_path, "decide", "spec", "approve", "--", SENTENCE)
    assert code3 == 0, answer3
    assert answer3["message"] == "approved with 1 finding open", answer3
    record = _record(root, "_standing")
    assert record["open_findings"] == 1, record
    assert record["note"] == SENTENCE, record


def test_the_plan_converged_close_approves_bare(tmp_path, monkeypatch):
    """The plan's close can open only after its review converged — a plan
    review blocked at its cap holds the close and opens ``finding.plan``
    (unit_outcome.verdict_closes: the cap closes at the specification
    perimeter alone), so the plan decision that stands is a converged one
    and its bare approve is the base's. The plan close is measured here so
    the round says which closes can cap: the specification's (the ``spec``,
    ``feature`` and ``ingest`` frames) can, the plan's cannot."""
    from tests.unit import story_progress
    from tests.unit import survey_build_project as sbp
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import gate_evidence
    from vsdd.state import steps as steps_store
    from vsdd.state.runs import run_open

    from .test_fix_spec_close_packet import _review

    story, cycle = story_progress.STORY, story_progress.CYCLE
    monkeypatch.setitem(gate_evidence._REGISTERED, "plan",
                        lambda root, subject, run, wait=0, retry="":
                        {"ok": True, "state": "ok", "passed": True,
                         "metrics": {"estimate": {"agents": 601}}})
    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {"w1": [story]})
    run = run_open(root, workflow="plan", cycle=cycle, session="s-190",
                   subject="", request="")
    head = head_sha(root)
    for pass_ in (1, 2):
        steps_store.store_step(
            root, _review(run["id"], head, workflow="plan", pass_=pass_,
                          findings=[], method="review-stories",
                          coverage=[{"item": story, "state": "checked", "note": "ok"}]),
            "vsdd-factory:adversary", head)
    code, out, err = sbp.vsdd(root, "checkpoint", "plan", "--run", run["id"], "--json")
    assert code == 0, (out, err)
    data = json.loads(out)
    assert [row["id"] for row in data["decisions"]] == ["plan"], data
    code2, answer, _err = _person_json(root, tmp_path, "decide", "plan", "approve")
    assert code2 == 0, answer
    record = _record(root, cycle, "plan")
    assert record["status"] == "approved", record
    assert "open_findings" not in record, record
    assert "open_findings" not in answer, answer


def test_revise_and_drop_answer_as_on_the_base(tmp_path, monkeypatch):
    """The bound, the other choices: on the same capped world ``revise``
    and ``drop`` settle as on the base — the note the choices already
    carry, and no count on either record."""
    root, code, data = _spec_world(
        tmp_path, monkeypatch,
        _capped(_finding(ITER, ITER_TITLE), _finding(CLAIM, CLAIM_TITLE)))
    assert code == 0, data
    code2, answer, _err = _person_json(
        root, tmp_path, "decide", "spec", "revise", "--", "take the sizes again")
    assert code2 == 0, answer
    record = _record(root)
    assert record["status"] == "revise", record
    assert record["note"] == "take the sizes again", record
    assert "open_findings" not in record, record
    assert "open_findings" not in answer, answer

    root2, code3, _data2 = _spec_world(
        tmp_path / "drop", monkeypatch,
        _capped(_finding(ITER, ITER_TITLE), _finding(CLAIM, CLAIM_TITLE)))
    code4, answer4, _err4 = _person_json(root2, tmp_path, "decide", "spec", "drop")
    assert code4 == 0, answer4
    dropped = _record(root2)
    assert dropped["status"] == "rejected", dropped
    assert "open_findings" not in dropped, dropped


def test_a_verdict_blocked_for_another_reason_does_not_ask(
        tmp_path, monkeypatch):
    """The note is asked only where the verdict is the cap with one or more
    open: a scenario review blocked at ``spec_gap`` beside a converged
    specification review is not the cap, and the bare approve settles."""
    from vsdd.state import verdicts
    from vsdd.state.decisions import decision_open, settle_decision
    from vsdd.state.digests import spec_digest
    from vsdd.state.store import root_of

    def standing(project, subject, *, workflow="story", waivers_from=""):
        base = {"perimeter": "spec", "subject": subject, "head": "h0",
                "advisory": [], "deferred": [], "dismissed": [],
                "coverage_missing": []}
        if subject == "scenarios":
            return {**base, "passes": 2, "rounds_used": 2, "outcome": "blocked",
                    "reason": "spec_gap",
                    "blocking": [{"key": "scenarios:hs-009-x", "severity": "high",
                                  "title": "HS-009 cannot be met"}]}
        return {**base, "passes": 1, "rounds_used": 1, "outcome": "converged",
                "reason": "clean", "blocking": []}

    monkeypatch.setattr(verdicts, "verdict", standing)
    root = spp.make(tmp_path)
    digest, _files = spec_digest(root_of(root))
    decision_open(root, cycle=spp.CYCLE, kind="spec", packet="# spec",
                  digest=digest)
    assert _record(root)["status"] == "open", _record(root)
    settle_decision(root, f"spec@{spp.CYCLE}", "approve", [], "", spp.SESSION_ID)
    assert _record(root)["status"] == "approved", _record(root)
    assert "open_findings" not in _record(root), _record(root)


# ----------------------------------------------- the packet, cell by cell ---


def test_the_gate_matches_the_packet_cell_by_cell(tmp_path, monkeypatch):
    """The differential the ruling asks (D1): over the grid of closes, the
    note is asked exactly where the summary the packet prints names the cap
    with a count of one or more — cell by cell, the summary read from the
    packet on disk and the gate measured by the bare approve. Cells: a
    converged review; the cap with two open; the cap with all findings
    waived; the scenario loop capped beside a converged review."""
    hidden = [
        _finding("scenarios:hs-001-two-readings",
                 "the clause of .factory/holdout/HS-001.md reads two ways",
                 path=".factory/holdout/HS-001.md"),
        _finding("scenarios:hs-002-missing-step",
                 "HS-002 names a step the product lacks",
                 path=".factory/holdout/HS-002.md"),
    ]

    def waived(root, _run_id):
        from vsdd.state.decisions import decision_open, settle_decision

        decision_open(root, cycle=spp.CYCLE, kind="finding", subject="spec",
                      packet="# the specification review's findings")
        settle_decision(root, f"finding.spec@{spp.CYCLE}", "waive",
                        [("key", ITER), ("key", CLAIM)], "waived", spp.SESSION_ID)

    cells = []

    amendment_worlds = [
        ("amendment: original converged, amendment capped", "converged", "capped"),
        ("amendment: original capped, amendment converged", "capped", "converged"),
        ("amendment: both capped", "capped", "capped-three"),
    ]

    def amend_world(original, amended):
        root, code, data = _amend_world(
            tmp_path / f"amend-{original}-{amended}", monkeypatch,
            original=original, amended=amended)
        assert code == 0, data
        return root, code, data

    worlds = [
        ("converged",
         lambda: _spec_world(tmp_path / "converged", monkeypatch, [(1, [])])),
        ("capped two open",
         lambda: _spec_world(
             tmp_path / "capped", monkeypatch,
             _capped(_finding(ITER, ITER_TITLE), _finding(CLAIM, CLAIM_TITLE)))),
        ("capped all waived",
         lambda: _spec_world(
             tmp_path / "waived", monkeypatch,
             _capped(_finding(ITER, ITER_TITLE), _finding(CLAIM, CLAIM_TITLE)),
             before_checkpoint=waived)),
        ("scenario capped",
         lambda: _spec_world(tmp_path / "scenario", monkeypatch, [(1, [])],
                             scenarios=_capped(*hidden))),
    ]
    worlds += [
        (name, lambda o=o, a=a: amend_world(o, a))
        for name, o, a in amendment_worlds
    ]
    import re

    for name, world in worlds:
        root, code, data = world()
        assert code == 0, (name, data)
        summary = _head_line(root)
        counted = re.search(r"stopped at its cap with (\d+) findings? open", summary)
        asked_expected = bool(counted) and int(counted.group(1)) >= 1
        code2, answer, _err = _person_json(
            root, tmp_path, "decide", f"spec@{spp.CYCLE}", "approve")
        asked = code2 == 1 and answer.get("error") == "note_required"
        gate_count = None
        if asked:
            gate = re.search(r"with (\d+) findings? open", str(answer.get("message", "")))
            gate_count = int(gate.group(1)) if gate else None
        packet_count = int(counted.group(1)) if counted else None
        cells.append((name, summary, asked_expected, asked, packet_count, gate_count))
    for name, summary, asked_expected, asked, packet_count, gate_count in cells:
        assert asked == asked_expected, (name, summary, asked_expected, asked)
        assert gate_count == packet_count, (name, summary, packet_count, gate_count)
    assert [cell[0] for cell in cells] == [
        "converged", "capped two open", "capped all waived", "scenario capped",
        "amendment: original converged, amendment capped",
        "amendment: original capped, amendment converged",
        "amendment: both capped",
    ], cells
    assert cells[1][2] is True and cells[3][2] is True, cells
    assert cells[0][2] is False and cells[2][2] is False, cells
    assert cells[4][2] is True and cells[5][2] is False and cells[6][2] is True, cells


# --------------------------------------------------- faults of the read ---


def test_a_store_fault_of_the_verdict_read_leaves_as_itself(tmp_path, monkeypatch):
    """ORCH-712 (the confirmation's open part (1), the store half): the
    verdict read raising the store's own ``StoreCorrupt`` is refused
    ``corrupt`` with exit 1 — the table re-raises a :class:`StoreError` as
    itself — and nothing is written."""
    from vsdd.state import verdicts
    from vsdd.state.store import StoreCorrupt

    root, code, data = _spec_world(
        tmp_path, monkeypatch,
        _capped(_finding(ITER, ITER_TITLE), _finding(CLAIM, CLAIM_TITLE)))
    assert code == 0, data
    path = (root / ".factory" / "cycles" / spp.CYCLE / "decisions" / "spec.json")
    before = path.read_bytes()

    def broken(project, subject, *, workflow="story", waivers_from=""):
        raise StoreCorrupt("corrupt", "the verdict record cannot be read")

    monkeypatch.setattr(verdicts, "verdict", broken)
    code2, answer, _err = _person_json(root, tmp_path, "decide", "spec", "approve")
    assert code2 == 1, answer
    assert answer["error"] == "corrupt", answer
    assert path.read_bytes() == before, "a refused settle wrote the record"


def test_a_verdict_fault_other_than_the_store_s_is_settle_check_broken(
        tmp_path, monkeypatch):
    """ORCH-712 (the confirmation's open part (1)): a fault of the verdict
    read that is not the store's own error — a ``ValueError`` of the
    factory's code — is the table's ``settle_check_broken`` with exit 1,
    never the raw fault with exit 2, and nothing is written. RED ON THE
    TREE THE CHECK FOUND: the read stood outside the table (the settle
    counted the open findings before it) and the fault escaped raw."""
    from vsdd.state import verdicts

    root, code, data = _spec_world(
        tmp_path, monkeypatch,
        _capped(_finding(ITER, ITER_TITLE), _finding(CLAIM, CLAIM_TITLE)))
    assert code == 0, data
    path = (root / ".factory" / "cycles" / spp.CYCLE / "decisions" / "spec.json")
    before = path.read_bytes()

    def broken(project, subject, *, workflow="story", waivers_from=""):
        raise ValueError("the perimeter row is missing")

    monkeypatch.setattr(verdicts, "verdict", broken)
    code2, answer, _err = _person_json(root, tmp_path, "decide", "spec", "approve")
    assert code2 == 1, answer
    assert answer["error"] == "settle_check_broken", answer
    assert "_cap_note_settle_check" in answer["message"], answer
    assert path.read_bytes() == before, "a refused settle wrote the record"


def test_a_runs_read_fault_is_settle_check_broken(tmp_path, monkeypatch):
    """ORCH-712 (the confirmation's open part (1), the other read), turned to
    the ruled answer: since ORCH-1153's way (a) the gate's read behind the
    close is the RUNS read (the cycle record is read by nothing), and a read
    of it raising a ``TypeError`` is the table's ``settle_check_broken`` with
    exit 1 — the read runs inside the table — and nothing is written. Was
    ``test_a_cycle_read_fault_is_settle_check_broken``, whose read the gate
    no longer makes."""
    from vsdd.state import runs

    root, code, data = _spec_world(
        tmp_path, monkeypatch,
        _capped(_finding(ITER, ITER_TITLE), _finding(CLAIM, CLAIM_TITLE)))
    assert code == 0, data
    path = (root / ".factory" / "cycles" / spp.CYCLE / "decisions" / "spec.json")
    before = path.read_bytes()

    def broken(project, live=None, workflow=None, subject=None):
        raise TypeError("the run record is not a record")

    monkeypatch.setattr(runs, "runs_list", broken)
    code2, answer, _err = _person_json(root, tmp_path, "decide", "spec", "approve")
    assert code2 == 1, answer
    assert answer["error"] == "settle_check_broken", answer
    assert path.read_bytes() == before, "a refused settle wrote the record"


# ----------------------------------------------------- the feature close ---


def test_the_feature_close_is_held_to_the_same_rule(tmp_path, monkeypatch):
    """ORCH-712 (the confirmation's open part (2)): the feature frame's
    close can cap, and the decision it opens is held to the same rule
    through the real decide — the bare approve is refused ``note_required``
    with the count of two, the sentence settles with the count in the
    record. RED UNDER THE BREAK THAT MAPS THE FEATURE CYCLE TO THE SPEC
    FRAME: the gate then reads no verdict the feature world holds."""
    from .test_fix_feature_close_packet import (
        ARCH_KEY,
        ARCH_TITLE,
        PRODUCT_KEY,
        PRODUCT_TITLE,
        _feature_world,
        _finding as feature_finding,
    )

    root, code, data, cycle = _feature_world(
        tmp_path,
        own_product=[feature_finding(PRODUCT_KEY, PRODUCT_TITLE)],
        own_architecture=[feature_finding(ARCH_KEY, ARCH_TITLE)],
        own_passes=3)
    assert code == 0, data
    assert data["status"] == "needs_human", data
    code2, answer, _err = _person_json(root, tmp_path, "decide", "spec", "approve")
    assert code2 == 1, answer
    assert answer["error"] == "note_required", answer
    assert "2 findings open" in answer["message"], answer
    assert COMMAND_LINE in answer["message"], answer
    code3, answer3, _err3 = _person_json(
        root, tmp_path, "decide", "spec", "approve", "--", SENTENCE)
    assert code3 == 0, answer3
    assert answer3["message"] == "approved with 2 findings open", answer3
    record = _record(root, cycle)
    assert record["status"] == "approved", record
    assert record["open_findings"] == 2, record
    assert record["note"] == SENTENCE, record


# ------------------------------------------------ the multi amendment close ---


def test_the_multi_amendment_close_reads_no_ingest_cap(tmp_path, monkeypatch):
    """co-final-product-190-C1-1: the hub's ``multi`` close opens a bare
    ``spec`` decision in the standing cycle too — on an amendment, a packet
    that says the specification set is ready to approve, and no review loop
    of its own (packet.REVIEW_LOOPS has no ``multi`` row). The gate holds
    that close to no ingest cap: though the same cycle's project ingest
    stopped at its cap with a finding open, the amendment's bare approve
    settles and no count rides its record. RED WITHOUT THE GUARD: the gate
    read the review by the cycle's kind alone and held the ingest's cap
    against the amendment."""
    from vsdd.state.decisions import decision_open
    from vsdd.state.digests import spec_digest
    from vsdd.state.runs import run_end, run_open
    from vsdd.state.store import root_of

    contract = "spec:contract-cap-190-amend"
    title = "the recovered contract names no error path"
    root, code, data = _ingest_world(
        tmp_path, [(pass_, [_finding(contract, title,
                                    path=".factory/specs/architecture/x.md")])
                   for pass_ in (1, 2)])
    assert code == 0, data
    assert data["status"] == "needs_human", data
    code2, answer2, _err2 = _person_json(
        root, tmp_path, "decide", "spec", "approve", "--", SENTENCE)
    assert code2 == 0, answer2
    settled = _record(root, "_standing")
    assert settled["open_findings"] == 1, settled

    # The design: an amendment run runs inside the open cycle and ends at
    # decision spec — the decision opens while the run is live, the run ends
    # after it. The stamps are explicit: the whole-second stamps make the
    # liveness exact where the wall clock of a fast test would not.
    run = run_open(root, workflow="multi", cycle="_standing",
                   session=spp.SESSION_ID, amendment=True, now="2030-01-01T00:00:01Z")
    digest, _files = spec_digest(root_of(root))
    decision_open(root, cycle="_standing", kind="spec", packet="# spec",
                  digest=digest, now="2030-01-01T00:00:02Z")
    run_end(root, run["id"], now="2030-01-01T00:00:03Z")
    code3, answer3, _err3 = _person_json(
        root, tmp_path, "decide", "spec@_standing", "approve")
    assert code3 == 0, answer3
    amended = _record(root, "_standing")
    assert amended["status"] == "approved", amended
    assert "open_findings" not in amended, amended
    assert "open_findings" not in answer3, answer3


# --------------------------------------------------------- the empty cap ---


def test_a_cap_verdict_with_no_open_finding_does_not_ask(tmp_path, monkeypatch):
    """co-final-product-190-C1-2: the gate's second term — a verdict blocked
    at the cap with an EMPTY blocking list holds nothing against the bare
    approve. Modelled on
    :func:`test_a_verdict_blocked_for_another_reason_does_not_ask`, with the
    reason ``cap`` and no blocking finding: the bare approve settles, the
    record keeps the capped close's count of zero, and the answer carries
    no count. RED WITHOUT THE TERM: the bare approve is refused '0 findings
    open'."""
    from vsdd.state import verdicts
    from vsdd.state.decisions import decision_open
    from vsdd.state.digests import spec_digest
    from vsdd.state.store import root_of

    def empty_cap(project, subject, *, workflow="story", waivers_from=""):
        base = {"perimeter": "spec", "subject": subject, "head": "h0",
                "advisory": [], "deferred": [], "dismissed": [],
                "coverage_missing": []}
        return {**base, "passes": 3, "rounds_used": 3, "outcome": "blocked",
                "reason": "cap", "blocking": []}

    monkeypatch.setattr(verdicts, "verdict", empty_cap)
    root = spp.make(tmp_path)
    digest, _files = spec_digest(root_of(root))
    decision_open(root, cycle=spp.CYCLE, kind="spec", packet="# spec",
                  digest=digest)
    code2, answer, _err = _person_json(root, tmp_path, "decide", "spec", "approve")
    assert code2 == 0, answer
    record = _record(root)
    assert record["status"] == "approved", record
    assert record["open_findings"] == 0, record
    assert "open_findings" not in answer, answer
    assert answer["message"] == "", answer


# ------------------------------------------------------------ the team path ---


def _team_world(tmp_path):
    """The landed team pair (a real bare repository, the origin and one
    clone, joined as the claims unit joins them) with one open ``spec``
    decision in the standing cycle and the project ingest's review stopped
    at its cap of 2 with one finding open, read from the clone's own
    records. Answers the namespace of the pair."""
    from tests.unit.test_team_claims_take import _mounted
    from tests.unit.test_team_records_publish import _team_pair as _pair
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_store
    from vsdd.state.decisions import decision_open
    from vsdd.state.digests import spec_digest
    from vsdd.state.runs import run_end, run_open
    from vsdd.state.sync import sync as run_sync

    ns = _pair(tmp_path)
    _mounted(ns.clone)
    assert run_sync(ns.origin, "sync", budget=None)["ok"]
    run_sync(ns.clone, "join", budget=None)
    assert run_sync(ns.clone, "sync", budget=None)["ok"]
    digest, files = spec_digest(ns.origin)
    decision_open(ns.origin, cycle="_standing", kind="spec", packet="# Spec\n",
                  digest=digest, files=files)
    assert run_sync(ns.origin, "sync", budget=None)["ok"]
    assert run_sync(ns.clone, "sync", budget=None)["ok"]
    run = run_open(ns.clone, workflow="ingest", cycle="_standing",
                   session=spp.SESSION_ID)
    head = head_sha(ns.clone)
    for pass_ in (1, 2):
        steps_store.store_step(
            ns.clone,
            _review(run["id"], head, workflow="ingest", pass_=pass_,
                    findings=[_finding("spec:contract-cap-190-team",
                                       "the recovered contract names no error path",
                                       path=".factory/specs/architecture/x.md")],
                    coverage=[]),
            "vsdd-factory:adversary", head)
    run_end(ns.clone, run["id"])
    return ns


def test_the_team_unpublished_refusal_keeps_its_words(tmp_path):
    """co-final-product-190-C1-2: the ``unpublished`` refusal's words survive
    a record that carries the count. The closing sync leaves the capped
    approval listed: the answer is exit 1, error ``unpublished``, the
    message exactly UNPUBLISHED_MESSAGE, and no count beside it. RED
    WITHOUT THE GUARD: the count's sentence replaced the refusal's."""
    from vsdd.state.decisions import UNPUBLISHED_MESSAGE, decision_read
    from vsdd.state.store import read_record

    ns = _team_world(tmp_path / "unpublished")
    hook(ns.bare, "pre-receive", "exit 1")
    code, out = team_person(ns.clone, "decide", "spec", "approve", "--json",
                            "--", SENTENCE)
    data = json.loads(out)
    assert code == 1, data
    assert data["error"] == "unpublished", data
    assert data["message"] == UNPUBLISHED_MESSAGE.format(
        id="spec@_standing", state=data["sync"]), data
    assert "open_findings" not in data, data
    # The settlement stands on the clone (the doors read it open while the
    # remote does not hold it yet, as the landed team-records tests read
    # them): the raw record keeps the note and the count.
    stored = read_record(
        ns.clone / ".factory" / "cycles" / "_standing" / "decisions" / "spec.json",
        "decision-record",
    )
    assert stored["status"] == "approved", stored
    assert stored["open_findings"] == 1, stored
    assert stored["note"] == SENTENCE, stored
    assert decision_read(ns.clone, "spec@_standing")["status"] == "open"


def test_the_team_settlement_answers_the_count_when_published(tmp_path):
    """co-final-product-190-C1-2: the team path's successful capped approval
    answers the count as the solo one does — 'approved with 1 finding
    open' with ``open_findings`` beside the note."""
    from vsdd.state.decisions import decision_read

    ns = _team_world(tmp_path / "published")
    code, out = team_person(ns.clone, "decide", "spec", "approve", "--json",
                            "--", SENTENCE)
    data = json.loads(out)
    assert code == 0, data
    assert data["error"] == "", data
    assert data["message"] == "approved with 1 finding open", data
    assert data["open_findings"] == 1, data
    stored = decision_read(ns.clone, "spec@_standing")
    assert stored["status"] == "approved", stored
    assert stored["open_findings"] == 1, stored


# --------------------------------------- the close that opened the decision ---
#
# ORCH-1153 and co-final-product-190-C1-1, ruling way (a): the gate reads
# the review of THE CLOSE THAT OPENED THE DECISION — the run of the
# decision's cycle that was live when the decision opened — never a proxy
# of the cycle's kind. The amendment worlds (A), (B) and (C) are the
# report's arrangement, said so: the product cycle's specification closed
# through the real survey and checkpoint and settled through the real
# launcher; the feature run that holds the amendment, its review records
# stored through the real store; the decision opened with, as the packet's
# summary, what the real packet.close_review prints for that close. The
# stamps are explicit (the store's stamps are whole seconds), in the real
# close's order: the decision opens while the run is still live and the run
# ends after it, as the checkpoint's own order is.


def _amend_reviews(root, run_id, findings, passes):
    """Review records of the feature run ``run_id``: ``passes`` passes of
    the frame's own loop at the subject its project runs carry, each carrying
    the same ``findings`` — the cap's shape, as the landed feature world
    stores it."""
    from vsdd.gates import gate_spec
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_store

    head = head_sha(root)
    coverage = [{"item": one, "state": "checked", "note": "shown"}
                for one in (gate_spec.items(root, "spec", "") or [])
                if isinstance(one, str)]
    for pass_ in range(1, passes + 1):
        steps_store.store_step(
            root,
            _review(run_id, head, workflow="feature", pass_=pass_,
                    findings=list(findings), coverage=coverage),
            "vsdd-factory:adversary", head)


def _close_summary(root, workflow, cycle, run_id, noun="the specification"):
    """The summary the real ``packet.close_review`` prints for a close of
    ``workflow`` here — the packet's third line the hand-made close stores."""
    from types import SimpleNamespace

    from vsdd.state.surveys import packet as packet_mod

    module = import_module(f"vsdd.state.surveys.{workflow}")
    ctx = SimpleNamespace(frame=module.FRAME, module=module, subject="",
                          root=root, errors=[], cycle=cycle, run_id=run_id,
                          texts={}, args=SimpleNamespace(), opened=[], output={})
    summary, _lines = packet_mod.close_review(ctx, noun)
    return summary


def _digest(root):
    from vsdd.state.digests import spec_digest
    from vsdd.state.store import root_of

    return spec_digest(root_of(root))[0]


def _open_amended_spec(root, *, summary, opened):
    """Open the amended specification's decision with the close's summary as
    the packet's third line."""
    from vsdd.state.decisions import decision_open

    return decision_open(root, cycle=spp.CYCLE, kind="spec",
                         packet=f"# the amended specification\n\n{summary}\n",
                         digest=_digest(root), now=opened)


START1 = "2026-12-07T09:00:01Z"
OPEN1 = "2026-12-07T09:00:02Z"
END1 = "2026-12-07T09:00:03Z"

#: Stamps of the hand-made runs of the standing cycle, after every real
#: stamp of the worlds they stand in: the runs they name are the newest the
#: cycle holds, whatever the wall clock of the test run did.
LATE1 = "2030-01-01T00:00:01Z"
LATE2 = "2030-01-01T00:00:02Z"
LATE3 = "2030-01-01T00:00:03Z"
LATE4 = "2030-01-01T00:00:04Z"
LATE5 = "2030-01-01T00:00:05Z"

FEATURE_FINDING_A = ("spec:contract-amend-190-a", "the amended contract names no error path")
FEATURE_FINDING_B = ("spec:contract-amend-190-b", "the amended claim is not fixed")
FEATURE_FINDING_C = ("spec:contract-amend-190-c", "the amended property is unmeasurable")


def _amend_world(tmp_path, monkeypatch, *, original, amended, opened=OPEN1,
                 started=START1, ended=END1):
    """The amendment world: the product cycle's specification closed for real
    (``original``: ``converged`` or ``capped``), settled through the real
    launcher; a feature run holding the amendment, opened in the same cycle,
    its review stored (``amended``), the decision opened at ``opened`` while
    the run is live and the run ended at ``ended``. Answers the landed
    ``(root, code, data)`` of the first close."""
    from vsdd.state.runs import run_end, run_open

    passes = _capped(_finding(ITER, ITER_TITLE), _finding(CLAIM, CLAIM_TITLE)) \
        if original == "capped" else [(1, [])]
    root, code, data = _spec_world(tmp_path, monkeypatch, passes)
    tokens = ["decide", f"spec@{spp.CYCLE}", "approve"]
    if original == "capped":
        tokens += ["--", SENTENCE]
    code2, answer2, _err2 = _person_json(root, tmp_path, *tokens)
    assert code2 == 0, answer2
    run = run_open(root, workflow="feature", cycle=spp.CYCLE,
                   session=spp.SESSION_ID, amendment=True, now=started)
    if amended == "capped":
        amended_findings = [_finding(*FEATURE_FINDING_A), _finding(*FEATURE_FINDING_B)]
    elif amended == "capped-three":
        amended_findings = [_finding(*FEATURE_FINDING_A), _finding(*FEATURE_FINDING_B),
                            _finding(*FEATURE_FINDING_C)]
    else:
        amended_findings = []
    _amend_reviews(root, run["id"], amended_findings,
                   3 if amended.startswith("capped") else 1)
    summary = _close_summary(root, "feature", spp.CYCLE, run["id"])
    _open_amended_spec(root, summary=summary, opened=opened)
    run_end(root, run["id"], now=ended)
    return root, code, data


def test_an_amendments_close_at_its_cap_asks_with_its_count(tmp_path, monkeypatch):
    """World (A): the specification converged and was approved bare; the
    feature run holding the amendment stopped at its cap with two findings
    open. The bare approve is refused ``note_required`` with THE AMENDMENT'S
    count, the sentence settles with that count on the record. RED ON THE
    SEALED TREE: the gate read the first specification's verdict (converged)
    and the bare approve settled."""
    root, code, data = _amend_world(
        tmp_path, monkeypatch, original="converged", amended="capped")
    assert code == 0, data
    code2, answer, _err = _person_json(
        root, tmp_path, "decide", f"spec@{spp.CYCLE}", "approve")
    assert code2 == 1, answer
    assert answer["error"] == "note_required", answer
    assert "2 findings open" in answer["message"], answer
    code3, answer3, _err3 = _person_json(
        root, tmp_path, "decide", f"spec@{spp.CYCLE}", "approve", "--", SENTENCE)
    assert code3 == 0, answer3
    assert answer3["message"] == "approved with 2 findings open", answer3
    record = _record(root)
    assert record["open_findings"] == 2, record
    assert record["note"] == SENTENCE, record


def test_a_converged_amendments_approve_is_not_held_to_the_first_specs_cap(
        tmp_path, monkeypatch):
    """World (B): the specification stopped at its cap and was approved with
    a sentence; the amendment's review converged. The bare approve settles,
    no count on the record. RED ON THE SEALED TREE: the gate held the first
    specification's cap against the amendment's converged close and its
    record kept a count that was not that close's."""
    root, code, data = _amend_world(
        tmp_path, monkeypatch, original="capped", amended="converged")
    assert code == 0, data
    code2, answer, _err = _person_json(
        root, tmp_path, "decide", f"spec@{spp.CYCLE}", "approve")
    assert code2 == 0, answer
    record = _record(root)
    assert record["status"] == "approved", record
    assert "open_findings" not in record, record
    assert "open_findings" not in answer, answer


def test_both_at_their_caps_the_count_is_the_amendments(tmp_path, monkeypatch):
    """World (C): both closes stopped at their caps — the specification with
    two open, the amendment with three. The refusal and the record carry the
    AMENDMENT's count of three, not the first specification's two. RED ON THE
    SEALED TREE: the gate read the first specification's verdict and said
    two."""
    root, code, data = _amend_world(
        tmp_path, monkeypatch, original="capped", amended="capped-three")
    assert code == 0, data
    summary = _packet(root, spp.CYCLE).splitlines()[2]
    assert summary.endswith("with 3 findings open"), summary
    code2, answer, _err = _person_json(
        root, tmp_path, "decide", f"spec@{spp.CYCLE}", "approve")
    assert code2 == 1, answer
    assert "3 findings open" in answer["message"], answer
    code3, answer3, _err3 = _person_json(
        root, tmp_path, "decide", f"spec@{spp.CYCLE}", "approve", "--", SENTENCE)
    assert code3 == 0, answer3
    record = _record(root)
    assert record["open_findings"] == 3, record


def test_an_amendment_in_a_maintenance_cycle_asks_alike(tmp_path, monkeypatch):
    """World (D), measured: a wave can stand in a maintenance cycle — the
    cycle record is the hand the route writes it with, and the judged frames'
    project runs open their decision in whatever cycle they run in, the gate
    reading the run that was live at the opening, the cycle's kind read by
    nothing. A maintenance cycle whose feature amendment stopped at its cap
    with two open: the bare approve is refused with the count. RED ON THE
    SEALED TREE: the map named the maintenance cycle the ingest frame and the
    ingest's verdict here is no review at all."""
    from vsdd.state.cycles import cycle_read, cycle_write
    from vsdd.state.runs import run_end, run_open

    root, code, data = _spec_world(tmp_path, monkeypatch, [(1, [])])
    assert code == 0, data
    cycle_write(root, {"id": "maintenance-1", "kind": "maintenance",
                       "title": "A maintenance cycle", "route": "standard",
                       "opened": "2026-12-07T08:00:00Z", "baseline": "",
                       "request": "CR-001"})
    # The maintenance wave stands alone: the product cycle is closed, the
    # gate's live items read naming one open cycle (planlib.cycle_of).
    product = cycle_read(root, spp.CYCLE)
    product["closed"] = "2026-12-07T08:30:00Z"
    cycle_write(root, product)
    run = run_open(root, workflow="feature", cycle="maintenance-1",
                   session=spp.SESSION_ID, amendment=True, now=START1)
    _amend_reviews(root, run["id"],
                   [_finding(*FEATURE_FINDING_A), _finding(*FEATURE_FINDING_B)], 3)
    summary = _close_summary(root, "feature", "maintenance-1", run["id"])
    from vsdd.state.decisions import decision_open

    decision_open(root, cycle="maintenance-1", kind="spec",
                  packet=f"# the maintained specification\n\n{summary}\n",
                  digest=_digest(root), now=OPEN1)
    run_end(root, run["id"], now=END1)
    code2, answer, _err = _person_json(
        root, tmp_path, "decide", "spec@maintenance-1", "approve")
    assert code2 == 1, answer
    assert answer["error"] == "note_required", answer
    assert "2 findings open" in answer["message"], answer


def test_a_standing_decision_with_no_run_at_all_settles_as_the_base(tmp_path,
                                                                    monkeypatch):
    """The never-silent bound where nothing stands open: a decision of the
    standing cycle with no run of the cycle at all — the close cannot be
    told, no candidate review names the cap, and the bare approve is the
    base's."""
    from vsdd.state.decisions import decision_open

    root = spp.make(tmp_path)
    decision_open(root, cycle="_standing", kind="spec", packet="# spec\n",
                  digest=_digest(root))
    code2, answer, _err = _person_json(
        root, tmp_path, "decide", "spec@_standing", "approve")
    assert code2 == 0, answer
    record = _record(root, "_standing")
    assert record["status"] == "approved", record
    assert "open_findings" not in record, record


def test_a_plain_multi_run_behind_the_ingests_decision_does_not_silence_the_gate(
        tmp_path, monkeypatch):
    """The confirmation's (a): the project ingest's decision stands open at
    its cap; a plain ``multi`` run (no amendment, a close with no decision)
    is opened and ended after it. The bare approve is still refused
    ``note_required`` with the ingest's count. RED ON THE SEALED TREE: the
    gate took the newest closed run of the cycle — the multi run — answered
    no review, and the bare approve settled."""
    from vsdd.state.runs import run_end, run_open

    contract = "spec:contract-cap-190-plain-multi"
    title = "the recovered contract names no error path"
    root, code, data = _ingest_world(
        tmp_path, [(pass_, [_finding(contract, title,
                                     path=".factory/specs/architecture/x.md")])
                   for pass_ in (1, 2)])
    assert code == 0, data
    assert data["status"] == "needs_human", data
    run = run_open(root, workflow="multi", cycle="_standing",
                   session=spp.SESSION_ID, amendment=False, now=LATE1)
    run_end(root, run["id"], now=LATE2)
    code2, answer, _err = _person_json(
        root, tmp_path, "decide", "spec@_standing", "approve")
    assert code2 == 1, answer
    assert answer["error"] == "note_required", answer
    assert "1 finding open" in answer["message"], answer


def test_a_spike_run_behind_an_amendments_decision_does_not_ask(tmp_path,
                                                                monkeypatch):
    """The confirmation's (b): the ingest's capped close approved with a
    sentence; a multi amendment run ended; the amendment's decision opened;
    then a run of the spike frame ended behind it. The amendment's bare
    approve settles — the spike run is no close that opens a bare spec
    decision, and the ingest's cap is the former close's. RED ON THE SEALED
    TREE: the gate took the newest closed run — the spike run — fell to the
    ingest by the cycle's kind, and refused the amendment for the old
    ingest's finding."""
    from vsdd.state.decisions import decision_open
    from vsdd.state.runs import run_end, run_open

    contract = "spec:contract-cap-190-spike"
    title = "the recovered contract names no error path"
    root, code, data = _ingest_world(
        tmp_path, [(pass_, [_finding(contract, title,
                                     path=".factory/specs/architecture/x.md")])
                   for pass_ in (1, 2)])
    assert code == 0, data
    code2, answer2, _err2 = _person_json(
        root, tmp_path, "decide", "spec@_standing", "approve", "--", SENTENCE)
    assert code2 == 0, answer2
    multi = run_open(root, workflow="multi", cycle="_standing",
                     session=spp.SESSION_ID, amendment=True, now=LATE1)
    decision_open(root, cycle="_standing", kind="spec", packet="# the amendment\n",
                  digest=_digest(root), now=LATE2)
    run_end(root, multi["id"], now=LATE3)
    spike = run_open(root, workflow="spike", cycle="_standing",
                     session=spp.SESSION_ID, now=LATE4)
    run_end(root, spike["id"], now=LATE5)
    code3, answer3, _err3 = _person_json(
        root, tmp_path, "decide", "spec@_standing", "approve")
    assert code3 == 0, answer3
    record = _record(root, "_standing")
    assert record["status"] == "approved", record
    assert "open_findings" not in record, record


def test_the_amendment_and_the_decision_stamped_in_one_second(tmp_path,
                                                              monkeypatch):
    """The confirmation's (c), the stamps' edge: the amendment's decision and
    the run behind it stamped in one second — the run's start and the
    decision's opened equal, both ends counting. The same answer as with the
    seconds apart: the bare approve settles."""
    from vsdd.state.decisions import decision_open
    from vsdd.state.runs import run_end, run_open

    contract = "spec:contract-cap-190-second"
    title = "the recovered contract names no error path"
    root, code, data = _ingest_world(
        tmp_path, [(pass_, [_finding(contract, title,
                                     path=".factory/specs/architecture/x.md")])
                   for pass_ in (1, 2)])
    assert code == 0, data
    code2, answer2, _err2 = _person_json(
        root, tmp_path, "decide", "spec@_standing", "approve", "--", SENTENCE)
    assert code2 == 0, answer2
    same = LATE1
    multi = run_open(root, workflow="multi", cycle="_standing",
                     session=spp.SESSION_ID, amendment=True, now=same)
    decision_open(root, cycle="_standing", kind="spec", packet="# the amendment\n",
                  digest=_digest(root), now=same)
    run_end(root, multi["id"], now=same)
    code3, answer3, _err3 = _person_json(
        root, tmp_path, "decide", "spec@_standing", "approve")
    assert code3 == 0, answer3
    record = _record(root, "_standing")
    assert record["status"] == "approved", record
    assert "open_findings" not in record, record


def test_two_candidate_runs_in_one_second_ask_with_the_close_untold(
        tmp_path, monkeypatch):
    """The never-silent branch, asking: two runs whose frames can open a bare
    spec decision were live in the second the decision opened — the close
    cannot be told. The review of every candidate workflow is read, and the
    ingest's cap asks, the refusal saying that the close could not be told.
    RED ON THE SEALED TREE: the proxy answered one workflow and the refusal
    said nothing of the close."""
    from vsdd.state.decisions import decision_open
    from vsdd.state.runs import run_open

    contract = "spec:contract-cap-190-untold"
    title = "the recovered contract names no error path"
    root, code, data = _ingest_world(
        tmp_path, [(pass_, [_finding(contract, title,
                                     path=".factory/specs/architecture/x.md")])
                   for pass_ in (1, 2)])
    assert code == 0, data
    same = LATE1
    decision_open(root, cycle="_standing", kind="spec", packet="# spec\n",
                  digest=_digest(root), now=same)
    run_open(root, workflow="spec", cycle="_standing",
             session=spp.SESSION_ID, now=same)
    run_open(root, workflow="ingest", cycle="_standing",
             session=spp.SESSION_ID, now=same)
    code2, answer, _err = _person_json(
        root, tmp_path, "decide", "spec@_standing", "approve")
    assert code2 == 1, answer
    assert answer["error"] == "note_required", answer
    assert "1 finding open" in answer["message"], answer
    assert "the close that opened the decision could not be told" in answer["message"], answer


def test_a_gone_cycle_record_is_not_the_standing_cycle(tmp_path, monkeypatch):
    """A cycle record that is gone is told as the store tells it, never read
    as the standing cycle: the gate reads the cycle's record before the runs,
    and a record that is absent under a named cycle is refused
    ``unknown_cycle`` — the store's own answer, the bare approve never taken
    and the standing cycle's ingest cap never named. RED ON THE TREE THE
    CHECK FOUND: the gate read no cycle record, and the bare approve settled
    with no note and no count."""
    root, code, data = _spec_world(
        tmp_path, monkeypatch,
        _capped(_finding(ITER, ITER_TITLE), _finding(CLAIM, CLAIM_TITLE)))
    assert code == 0, data
    path = root / ".factory" / "cycles" / spp.CYCLE / "cycle.json"
    path.unlink()
    code2, answer, _err = _person_json(
        root, tmp_path, "decide", f"spec@{spp.CYCLE}", "approve")
    assert code2 == 1, answer
    assert answer["error"] == "unknown_cycle", answer
    assert f"no cycle {spp.CYCLE!r}" in answer["message"], answer
    assert not path.exists()
    code3, answer3, _err3 = _person_json(
        root, tmp_path, "decide", f"spec@{spp.CYCLE}", "approve", "--", SENTENCE)
    assert code3 == 1, answer3
    assert answer3["error"] == "unknown_cycle", answer3


_DAMAGED_CYCLES = (
    ("garbage", "{ not a record at all"),
    ("empty", ""),
    ("no kind", '{"id": "%s", "title": "t", "route": "standard", '
               '"opened": "2026-12-07T08:00:00Z", "baseline": "", "request": "c"}'),
    ("other kind", '{"id": "%s", "kind": "seismic", "title": "t", '
                   '"route": "standard", "opened": "2026-12-07T08:00:00Z", '
                   '"baseline": "", "request": "c"}'),
)


def test_a_cycle_record_that_cannot_be_read_is_the_store_s_error(
        tmp_path, monkeypatch):
    """A cycle record that cannot be read — bytes that are no record, a
    record without its kind, a kind no cycle carries, in a product cycle and
    in a feature cycle alike — is the store's own error: the gate's read of
    the cycle record before the runs leaves it as itself, and the approve is
    refused ``corrupt``, never settled bare (the read that cannot measure is
    never a pass). RED ON THE TREE THE CHECK FOUND: the gate read no cycle
    record and the bare approve settled."""
    for name, damaged in _DAMAGED_CYCLES:
        root, code, data = _spec_world(
            tmp_path / f"damaged-{name.replace(' ', '-')}", monkeypatch,
            _capped(_finding(ITER, ITER_TITLE), _finding(CLAIM, CLAIM_TITLE)))
        assert code == 0, (name, data)
        record_path = root / ".factory" / "cycles" / spp.CYCLE / "cycle.json"
        record_path.write_text(damaged.replace("%s", spp.CYCLE), encoding="utf-8")
        code2, answer, _err = _person_json(
            root, tmp_path, "decide", f"spec@{spp.CYCLE}", "approve")
        assert code2 == 1, (name, answer)
        assert answer["error"] == "corrupt", (name, answer)
        assert _record(root)["status"] == "open", (name, _record(root))
    # The same in a cycle of the feature kind: the damage is told whatever
    # the cycle's kind is.
    from vsdd.state.cycles import cycle_write
    from vsdd.state.decisions import decision_open

    root, code, data = _spec_world(
        tmp_path / "damaged-feature-cycle", monkeypatch,
        _capped(_finding(ITER, ITER_TITLE), _finding(CLAIM, CLAIM_TITLE)))
    assert code == 0, data
    cycle_write(root, {"id": "feature-1", "kind": "feature",
                       "title": "A feature cycle", "route": "standard",
                       "opened": "2026-12-07T08:00:00Z", "baseline": "",
                       "request": "CR-190"})
    decision_open(root, cycle="feature-1", kind="spec",
                  packet="# the feature's specification\n", digest=_digest(root))
    (root / ".factory" / "cycles" / "feature-1" / "cycle.json").write_text(
        "{ broken", encoding="utf-8")
    code2, answer, _err = _person_json(
        root, tmp_path, "decide", "spec@feature-1", "approve")
    assert code2 == 1, answer
    assert answer["error"] == "corrupt", answer


def _hotfix_open(root):
    """A second open cycle beside the main one — a hotfix, opened by the
    real requests and cycles, as the report's m-hot worlds open it."""
    from vsdd.state import cycles, requests

    request = requests.request_new(root, title="a critical fix",
                                   body="the release answers wrongly")
    return cycles.cycle_open(root, kind="hotfix", title="the hotfix",
                             request=request["id"])


@pytest.mark.parametrize("carry_the_sentence", [False, True])
@pytest.mark.parametrize("which", ["spec-converged", "spec-capped2",
                                   "plan-converged"])
def test_a_hotfix_beside_the_main_cycle_the_approve_is_the_untold_ask(
        tmp_path, monkeypatch, which, carry_the_sentence):
    """co-final-product-190-r2-C2-1, the ruled answer (the ruling's (K1),
    form (b)): while a hotfix stands open beside the main cycle, the read of
    the close's review cannot measure — the gate's items cannot pick a
    cycle, the verdict answers the empty read while review records stand —
    and the approve of the spec or plan decision is answered as the untold
    ask, never ``settle_check_broken``: bare it is refused
    ``note_required`` with the sentence that the close could not be told,
    naming no count (none being readable), the record open; with the
    person's sentence it settles, exit 0, and the record carries no
    ``open_findings``. The worlds are the report's m-hot cells, built and
    approved through the real survey, checkpoint and decide, the hotfix
    opened by the real requests and cycles. RED ON THE TREE THE CHECK
    FOUND: all six answers were the cannot-measure refusal
    ``settle_check_broken``."""
    from tests.unit import story_progress
    from tests.unit import survey_build_project as sbp
    from tests.unit.test_fix_spec_close_packet import _review
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import gate_evidence
    from vsdd.state import steps as steps_store
    from vsdd.state.runs import run_open

    if which.startswith("plan"):
        story, cycle = story_progress.STORY, story_progress.CYCLE
        monkeypatch.setitem(gate_evidence._REGISTERED, "plan",
                            lambda root, subject, run, wait=0, retry="":
                            {"ok": True, "state": "ok", "passed": True,
                             "metrics": {"estimate": {"agents": 601}}})
        root = sbp.make(tmp_path)
        sbp.plan_waves(root, {"w1": [story]})
        run = run_open(root, workflow="plan", cycle=cycle, session="s-190",
                       subject="", request="")
        head = head_sha(root)
        for pass_ in (1, 2):
            steps_store.store_step(
                root, _review(run["id"], head, workflow="plan", pass_=pass_,
                              findings=[], method="review-stories",
                              coverage=[{"item": story, "state": "checked",
                                         "note": "ok"}]),
                "vsdd-factory:adversary", head)
        code, out, err = sbp.vsdd(root, "checkpoint", "plan", "--run",
                                  run["id"], "--json")
        assert code == 0, (out, err)
        ident = "plan"
    else:
        passes = [(1, [])] if which == "spec-converged" else _capped(
            _finding(ITER, ITER_TITLE), _finding(CLAIM, CLAIM_TITLE))
        root, code, data = _spec_world(tmp_path, monkeypatch, passes)
        assert code == 0, data
        cycle, ident = spp.CYCLE, "spec"
    _hotfix_open(root)
    tokens = ["decide", f"{ident}@{cycle}", "approve"]
    if carry_the_sentence:
        tokens += ["--", SENTENCE]
    code2, answer2, _err2 = _person_json(root, tmp_path, *tokens)
    record = _record(root, cycle, ident)
    if carry_the_sentence:
        assert code2 == 0, answer2
        assert record["status"] == "approved", record
        assert "open_findings" not in record, record
    else:
        assert code2 == 1, answer2
        assert answer2["error"] == "note_required", answer2
        message = answer2["message"]
        assert "the close that opened the decision could not be told" \
            in message, message
        assert f"{ident}@{cycle} approve -- " \
            "<why the open findings are accepted>" in message, message
        assert "finding open" not in message, message
        assert record["status"] == "open", record


def test_an_unmeasured_approve_with_a_note_of_no_sentence_is_asked(
        tmp_path, monkeypatch):
    """co-final-product-190-r3-C1-1, the guard of the ruling's (K1)(i): in
    the hotfix world the unmeasured branch keeps the sentence rule of the
    measured one — a note of blanks, controls or invisible characters alone
    is no sentence (the one class of ``vsdd.state.convergence``), so the
    approve that carries one is refused ``note_required`` with the sentence
    that the close could not be told, naming no count, the record still
    open and holding no ``open_findings``; the person's own sentence
    settles. RED UNDER THE BREAK THAT REPLACES THE BRANCH'S CHECK WITH
    PLAIN TRUTHINESS (the row ``c190-cannot-measure-blank-note``): the
    blank note settles the unmeasured approve."""
    root, code, data = _spec_world(tmp_path, monkeypatch, [(1, [])])
    assert code == 0, data
    _hotfix_open(root)
    path = (root / ".factory" / "cycles" / spp.CYCLE / "decisions" / "spec.json")
    for note in ("​", " \t", "ㅤ"):
        before = path.read_bytes()
        code2, answer2, _err2 = _person_json(
            root, tmp_path, "decide", f"spec@{spp.CYCLE}", "approve", "--", note)
        assert code2 == 1, (note, answer2)
        assert answer2["error"] == "note_required", (note, answer2)
        message = answer2["message"]
        assert "the close that opened the decision could not be told" \
            in message, (note, message)
        assert "finding open" not in message, (note, message)
        record = _record(root)
        assert record["status"] == "open", (note, record)
        assert "open_findings" not in record, (note, record)
        assert path.read_bytes() == before, note
    code3, answer3, _err3 = _person_json(
        root, tmp_path, "decide", f"spec@{spp.CYCLE}", "approve", "--", SENTENCE)
    assert code3 == 0, answer3
    record = _record(root)
    assert record["status"] == "approved", record
    assert "open_findings" not in record, record


def test_a_second_open_cycle_bare_is_the_untold_ask_and_a_sentence_settles(
        tmp_path, monkeypatch):
    """A second open cycle beside the decision's: the pooled verdict of the
    close's workflow answers the empty read (``failed``/``no_result``) while
    the close's own review records stand — a read that cannot measure, and
    the untold ask of the ruling's (K1). The bare approve is refused
    ``note_required`` with the sentence that the close could not be told and
    no count (none being readable), the record open; the approve with the
    person's sentence settles and the record carries no count. Was named
    ``test_a_second_open_cycle_is_never_settled_bare`` and pinned the
    ``settle_check_broken`` refusal the ruling takes away."""
    from vsdd.state import verdicts as verdicts_mod
    from vsdd.state.cycles import cycle_write
    from vsdd.state.decisions import decision_open
    from vsdd.state.store import root_of

    root, code, data = _spec_world(
        tmp_path, monkeypatch,
        _capped(_finding(ITER, ITER_TITLE), _finding(CLAIM, CLAIM_TITLE)))
    assert code == 0, data
    code2, answer2, _err2 = _person_json(
        root, tmp_path, "decide", f"spec@{spp.CYCLE}", "approve", "--", SENTENCE)
    assert code2 == 0, answer2
    cycle_write(root, {"id": "product-2", "kind": "product",
                       "title": "The second open cycle", "route": "standard",
                       "opened": "2026-12-07T08:00:00Z", "baseline": "",
                       "request": "CR-002"})
    pooled = verdicts_mod.verdict(root_of(root), "", workflow="spec")
    assert pooled["outcome"] == "failed", pooled
    assert pooled["reason"] == "no_result", pooled
    decision_open(root, cycle=spp.CYCLE, kind="spec", packet="# spec again\n",
                  digest=_digest(root), now="2030-01-01T00:00:09Z")
    code3, answer3, _err3 = _person_json(
        root, tmp_path, "decide", f"spec@{spp.CYCLE}", "approve")
    assert code3 == 1, answer3
    assert answer3["error"] == "note_required", answer3
    message = answer3["message"]
    assert "the close that opened the decision could not be told" in message, message
    assert "finding open" not in message, message
    assert _record(root)["status"] == "open", _record(root)
    code4, answer4, _err4 = _person_json(
        root, tmp_path, "decide", f"spec@{spp.CYCLE}", "approve", "--", SENTENCE)
    assert code4 == 0, answer4
    record = _record(root)
    assert record["status"] == "approved", record
    assert "open_findings" not in record, record


def test_the_importers_settle_is_never_refused(tmp_path, monkeypatch):
    """The importer's own settle of ``spec@_standing`` (``settled_by``
    import, no note) is never refused by this row, though the standing
    cycle's ingest stopped at its cap: measured on the sealed tree, the row
    held the ingest's cap against the import and the import's settle was
    refused. The import's answer is the base's: approved, no note, no count
    on the record."""
    from vsdd.state.decisions import decision_open, settle_decision

    contract = "spec:contract-cap-190-import"
    title = "the recovered contract names no error path"
    root, code, data = _ingest_world(
        tmp_path, [(pass_, [_finding(contract, title,
                                     path=".factory/specs/architecture/x.md")])
                   for pass_ in (1, 2)])
    assert code == 0, data
    decision_open(root, cycle="_standing", kind="spec",
                  packet="# spec\n\nThe import of the pre-1.0 state.\n",
                  digest=_digest(root), now=LATE1)
    record = settle_decision(root, "spec@_standing", "approve", {}, "", "",
                             settled_by="import", now=LATE2)
    assert record["status"] == "approved", record
    assert record["note"] == "", record
    assert "open_findings" not in record, record
    assert record["settled_by"] == "import", record


def test_the_reapproval_after_specification_files_changed_is_not_asked(
        tmp_path, monkeypatch):
    """The ruling's letter: the re-approval of a specification whose files
    changed since the approval — the decision the survey's settle step opens
    while its run is live, a packet that prints no verdict — is not asked for
    a note. Through the real survey and decide, and with NO review stored
    after the reopen: the survey's run is the one candidate and it stored no
    review record of its frame, so the gate holds nothing, and the pooled
    verdict — still the first close's cap — is not the close's read. RED ON
    THE TREE THE CHECK FOUND: the pooled first close's cap was held against
    the re-approval and the bare approve was refused; the landed test passed
    only with a converged review stored by hand for the second run, which is
    not the ruled world."""
    from vsdd.state import gate_evidence
    from vsdd.state.decisions import decision_status
    from vsdd.state.digests import spec_digest
    from vsdd.state.store import root_of

    def passing(root, subject, run, wait=0, retry=""):
        return {"ok": True, "passed": True, "state": "ok", "error": ""}

    root, code, data = _spec_world(
        tmp_path, monkeypatch,
        _capped(_finding(ITER, ITER_TITLE), _finding(CLAIM, CLAIM_TITLE)))
    assert code == 0, data
    code2, answer2, _err2 = _person_json(
        root, tmp_path, "decide", f"spec@{spp.CYCLE}", "approve", "--", SENTENCE)
    assert code2 == 0, answer2
    _digest_value, files = spec_digest(root_of(root))
    assert files, "the specification set is empty"
    touched = root_of(root) / sorted(files)[0]
    touched.write_text(touched.read_text(encoding="utf-8") + "\n# changed\n",
                       encoding="utf-8")
    from vsdd.state.commits import flush

    flushed = flush(root_of(root), "the specification file changed")
    assert flushed.get("ok"), flushed
    # The first close's stamps are the wall clock's; the second survey's run
    # is a candidate only where the first's ended is before its start, so the
    # survey is begun a whole second later, past the stamps' edge.
    import time

    time.sleep(1.2)
    monkeypatch.setitem(gate_evidence._REGISTERED, "spec", passing)
    key = spp.caller_key(root)
    code3, out3, err3 = spp.vsdd(root, "survey", "spec", "--json", key=key,
                                 tmp=tmp_path)
    assert code3 == 0, (out3, err3)
    assert decision_status(root_of(root), f"spec@{spp.CYCLE}") == "open", out3
    # No review is stored after the reopen: the re-approval is the base's.
    code4, answer4, _err4 = _person_json(
        root, tmp_path, "decide", f"spec@{spp.CYCLE}", "approve")
    assert code4 == 0, answer4
    record = _record(root)
    assert record["status"] == "approved", record
    assert record["note"] == "", record
    assert "open_findings" not in record, record


def test_a_close_that_ran_no_review_holds_nothing(tmp_path, monkeypatch):
    """The told close counts only the review records its own run stored, the
    branch on its own: a run of the spec frame was live when the decision
    opened and stored no review record of its frame — a close that ran no
    review, its packet a close's own — and the bare approve settles, the
    first close's pooled cap held by nothing. RED UNDER THE BREAK that reads
    every candidate's pooled workflow again: the answer moved to the
    refusal."""
    from vsdd.state.decisions import decision_open
    from vsdd.state.runs import run_end, run_open

    root, code, data = _spec_world(
        tmp_path, monkeypatch,
        _capped(_finding(ITER, ITER_TITLE), _finding(CLAIM, CLAIM_TITLE)))
    assert code == 0, data
    code2, answer2, _err2 = _person_json(
        root, tmp_path, "decide", f"spec@{spp.CYCLE}", "approve", "--", SENTENCE)
    assert code2 == 0, answer2
    run = run_open(root, workflow="spec", cycle=spp.CYCLE,
                   session=spp.SESSION_ID, now=LATE1)
    decision_open(root, cycle=spp.CYCLE, kind="spec", packet="# spec again\n",
                  digest=_digest(root), now=LATE2)
    run_end(root, run["id"], now=LATE3)
    code3, answer3, _err3 = _person_json(
        root, tmp_path, "decide", f"spec@{spp.CYCLE}", "approve")
    assert code3 == 0, answer3
    record = _record(root)
    assert record["status"] == "approved", record
    assert "open_findings" not in record, record


def test_the_reopening_by_another_frame_is_not_asked(tmp_path, monkeypatch):
    """The other reopening of the ruling's letter: the stale specification's
    decision reopened by the settle step beside a run whose close opens no
    bare spec decision (the spike's run here, the reopen itself made by the
    settle step's own function and its real packet). No candidate run stands
    at the reopened decision, and the packet its own packet — it prints no
    verdict, so the bare approve settles. RED ON THE TREE THE CHECK FOUND:
    the never-silent branch read the first close's pooled cap and refused the
    re-approval, saying the close could not be told."""
    from types import SimpleNamespace

    from vsdd.state import gate_evidence
    from vsdd.state.decisions import decision_status
    from vsdd.state.digests import spec_digest
    from vsdd.state.runs import run_end, run_open
    from vsdd.state.store import root_of
    from vsdd.state.surveys.settle import reopen_stale_spec

    def passing(root, subject, run, wait=0, retry=""):
        return {"ok": True, "passed": True, "state": "ok", "error": ""}

    root, code, data = _spec_world(
        tmp_path, monkeypatch,
        _capped(_finding(ITER, ITER_TITLE), _finding(CLAIM, CLAIM_TITLE)))
    assert code == 0, data
    code2, answer2, _err2 = _person_json(
        root, tmp_path, "decide", f"spec@{spp.CYCLE}", "approve", "--", SENTENCE)
    assert code2 == 0, answer2
    _digest_value, files = spec_digest(root_of(root))
    touched = root_of(root) / sorted(files)[0]
    touched.write_text(touched.read_text(encoding="utf-8") + "\n# changed\n",
                       encoding="utf-8")
    from vsdd.state.commits import flush

    flushed = flush(root_of(root), "the specification file changed")
    assert flushed.get("ok"), flushed
    import time

    time.sleep(1.2)
    monkeypatch.setitem(gate_evidence._REGISTERED, "spec", passing)
    spike = run_open(root, workflow="spike", cycle=spp.CYCLE,
                     session=spp.SESSION_ID)
    reopen_stale_spec(SimpleNamespace(root=root_of(root), cycle=spp.CYCLE))
    assert decision_status(root_of(root), f"spec@{spp.CYCLE}") == "open"
    run_end(root, spike["id"])
    code3, answer3, _err3 = _person_json(
        root, tmp_path, "decide", f"spec@{spp.CYCLE}", "approve")
    assert code3 == 0, answer3
    record = _record(root)
    assert record["status"] == "approved", record
    assert "open_findings" not in record, record


def test_the_reopen_packet_s_head_is_the_builder_s_sentence(
        tmp_path, monkeypatch):
    """co-final-product-190-r2-C2-3, the ruling's (K2) way (i): the reopen
    packet's head sentence has one name, the builder's own
    (``vsdd.state.surveys.settle.REOPEN_PACKET_HEAD``), and the gate reads
    that name. The packet the real reopen builds carries the name's
    sentence at its head — the head byte for byte what the builder wrote
    before the name — and the gate holds nothing against the re-approval:
    the bare approve settles. Under the break that changes the builder's
    sentence the packet's head drifts from the name and this is red; each
    module also loads in a fresh interpreter, no cycle, a child under
    a time bound and — where the platform gives one — an address-space
    bound, named executables none (co-final-product-190-r3-C1-2: the
    loader is started from ``sys.executable`` alone, so the test reads
    green where ``prlimit`` and ``timeout`` do not exist)."""
    import os
    import subprocess
    import sys
    from pathlib import Path
    from types import SimpleNamespace

    from vsdd.state import gate_evidence
    from vsdd.state.decisions import decision_status
    from vsdd.state.digests import spec_digest
    from vsdd.state.runs import run_end, run_open
    from vsdd.state.store import root_of
    from vsdd.state.surveys.settle import REOPEN_PACKET_HEAD, reopen_stale_spec

    def passing(root, subject, run, wait=0, retry=""):
        return {"ok": True, "passed": True, "state": "ok", "error": ""}

    root, code, data = _spec_world(
        tmp_path, monkeypatch,
        _capped(_finding(ITER, ITER_TITLE), _finding(CLAIM, CLAIM_TITLE)))
    assert code == 0, data
    code2, answer2, _err2 = _person_json(
        root, tmp_path, "decide", f"spec@{spp.CYCLE}", "approve", "--", SENTENCE)
    assert code2 == 0, answer2
    _digest_value, files = spec_digest(root_of(root))
    touched = root_of(root) / sorted(files)[0]
    touched.write_text(touched.read_text(encoding="utf-8") + "\n# changed\n",
                       encoding="utf-8")
    from vsdd.state.commits import flush

    flushed = flush(root_of(root), "the specification file changed")
    assert flushed.get("ok"), flushed
    import time

    time.sleep(1.2)
    monkeypatch.setitem(gate_evidence._REGISTERED, "spec", passing)
    spike = run_open(root, workflow="spike", cycle=spp.CYCLE,
                     session=spp.SESSION_ID)
    reopen_stale_spec(SimpleNamespace(root=root_of(root), cycle=spp.CYCLE))
    assert decision_status(root_of(root), f"spec@{spp.CYCLE}") == "open"
    run_end(root, spike["id"])
    expected_head = (
        f"# spec\n\n{REOPEN_PACKET_HEAD}\n\n## What is decided\n\nApprove "
        "the specification again, or revise.\n\n")
    assert _packet(root).startswith(expected_head), _packet(root)[:300]
    code3, answer3, _err3 = _person_json(
        root, tmp_path, "decide", f"spec@{spp.CYCLE}", "approve")
    assert code3 == 0, answer3
    record = _record(root)
    assert record["status"] == "approved", record
    assert "open_findings" not in record, record
    py = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "py"
    child_kwargs: dict = {}
    if sys.platform.startswith("linux"):
        import resource

        def bound_address_space() -> None:
            resource.setrlimit(resource.RLIMIT_AS, (4 * 1024 ** 3, 4 * 1024 ** 3))

        child_kwargs["preexec_fn"] = bound_address_space
    for statement in ("import vsdd.state.decisions",
                      "import vsdd.state.surveys.settle"):
        proc = subprocess.run(
            [sys.executable, "-B", "-c", statement],
            capture_output=True, text=True, timeout=60,
            env={**os.environ, "PYTHONPATH": str(py),
                 "PYTHONDONTWRITEBYTECODE": "1"},
            **child_kwargs)
        assert proc.returncode == 0, (statement, proc.stderr)


def test_the_settled_records_keys_keep_the_base_s_order(tmp_path, monkeypatch):
    """The bound's byte-for-byte answer, the keys: a converged approve, a
    ``revise`` and a ``drop`` through the real decide store their records
    with the base's own key order — ``settled`` before ``settled_by`` before
    ``settled_by_session`` — and the answer carries the decision in that
    order; no transient of the gate's rows is left in either. RED ON THE
    TREE THE CHECK FOUND: who settles was assigned before the checks, and
    every settled record held ``settled_by`` before ``settled``."""

    def pairs_of(obj):
        return obj if not isinstance(obj, dict) else list(obj.items())

    def tail_keys(pairs):
        keys = [key for key, _value in pairs]
        return tuple(keys[keys.index("settled"):])

    def order_violated(stored_pairs):
        return tail_keys(stored_pairs) != ("settled", "settled_by",
                                           "settled_by_session")

    worlds = (
        ("approve", tmp_path / "keys-approve", [(1, [])], "approve", ()),
        ("revise", tmp_path / "keys-revise",
         _capped(_finding(ITER, ITER_TITLE), _finding(CLAIM, CLAIM_TITLE)),
         "revise", ("--", "take the sizes again")),
        ("drop", tmp_path / "keys-drop",
         _capped(_finding(ITER, ITER_TITLE), _finding(CLAIM, CLAIM_TITLE)),
         "drop", ()),
    )
    for name, world, passes, choice, extra in worlds:
        root, code, data = _spec_world(world, monkeypatch, passes)
        assert code == 0, (name, data)
        code2, out2, err2 = _person(
            root, tmp_path, "decide", f"spec@{spp.CYCLE}", choice, *extra)
        assert code2 == 0, (name, out2, err2)
        raw = (root / ".factory" / "cycles" / spp.CYCLE / "decisions"
               / "spec.json").read_text(encoding="utf-8")
        stored = json.loads(raw, object_pairs_hook=pairs_of)
        assert not order_violated(stored), (name, raw)
        keys = dict(stored)
        assert "_who_settles" not in keys and "_id_as_typed" not in keys, (name, raw)
        answered = json.loads(out2, object_pairs_hook=pairs_of)
        decision_pairs = dict(answered)["decision"]
        assert not order_violated(decision_pairs), (name, out2)


def test_a_reference_ingest_run_is_no_close_that_opens_the_decision(
        tmp_path, monkeypatch):
    """The told path's ingest subject guard: a reference ingest run (a
    subject set, a close that opens no decision) live across the opened
    moment of a hand-opened standing decision is no candidate, beside a
    capped project ingest's pooled records — the close cannot be told, and
    the ingest's cap asks with the untold clause. RED UNDER THE BREAK that
    turns the guard to ``True``: the reference run became the one candidate
    and the answer moved."""
    from vsdd.state.decisions import decision_open
    from vsdd.state.runs import run_end, run_open

    contract = "spec:contract-cap-190-reference"
    title = "the recovered contract names no error path"
    root, code, data = _ingest_world(
        tmp_path, [(pass_, [_finding(contract, title,
                                     path=".factory/specs/architecture/x.md")])
                   for pass_ in (1, 2)])
    assert code == 0, data
    code2, answer2, _err2 = _person_json(
        root, tmp_path, "decide", "spec@_standing", "approve", "--", SENTENCE)
    assert code2 == 0, answer2
    reference = run_open(root, workflow="ingest", cycle="_standing",
                         session=spp.SESSION_ID, now=LATE1,
                         subject="specs/architecture/toolchain.toml")
    decision_open(root, cycle="_standing", kind="spec", packet="# spec\n",
                  digest=_digest(root), now=LATE2)
    run_end(root, reference["id"], now=LATE3)
    code3, answer3, _err3 = _person_json(
        root, tmp_path, "decide", "spec@_standing", "approve")
    assert code3 == 1, answer3
    assert answer3["error"] == "note_required", answer3
    assert "1 finding open" in answer3["message"], answer3
    assert "the close that opened the decision could not be told" \
        in answer3["message"], answer3


def test_the_untold_branch_reads_the_feature_amendment(tmp_path, monkeypatch):
    """The never-silent branch reads the feature frame too: a feature
    amendment's review stopped at its cap with two open, ended before the
    hand-opened standing decision — no candidate run stands, and the
    feature's pooled cap asks with its count and the untold clause. RED UNDER
    THE BREAK that takes ``feature`` out of the untold set: nothing names the
    cap and the bare approve settles."""
    from vsdd.state.decisions import decision_open
    from vsdd.state.runs import run_end, run_open

    root = spp.make(tmp_path)
    run = run_open(root, workflow="feature", cycle="_standing",
                   session=spp.SESSION_ID, amendment=True, now=LATE1)
    _amend_reviews(root, run["id"],
                   [_finding(*FEATURE_FINDING_A), _finding(*FEATURE_FINDING_B)], 3)
    run_end(root, run["id"], now=LATE2)
    decision_open(root, cycle="_standing", kind="spec", packet="# spec\n",
                  digest=_digest(root), now=LATE3)
    code2, answer2, _err2 = _person_json(
        root, tmp_path, "decide", "spec@_standing", "approve")
    assert code2 == 1, answer2
    assert answer2["error"] == "note_required", answer2
    assert "2 findings open" in answer2["message"], answer2
    assert "the close that opened the decision could not be told" \
        in answer2["message"], answer2


def test_the_untold_count_is_the_sum_of_the_capped_reviews(
        tmp_path, monkeypatch):
    """Two candidate reviews cap where the close cannot be told — the first
    specification's with two open and the feature amendment's with two: the
    count is their sum, on the refusal and on the settled record alike. RED
    UNDER THE BREAK that assigns the last read's count alone: the answer said
    two."""
    from vsdd.state.decisions import decision_open
    from vsdd.state.runs import run_end, run_open

    root, code, data = _spec_world(
        tmp_path, monkeypatch,
        _capped(_finding(ITER, ITER_TITLE), _finding(CLAIM, CLAIM_TITLE)))
    assert code == 0, data
    code2, answer2, _err2 = _person_json(
        root, tmp_path, "decide", f"spec@{spp.CYCLE}", "approve", "--", SENTENCE)
    assert code2 == 0, answer2
    run = run_open(root, workflow="feature", cycle="_standing",
                   session=spp.SESSION_ID, amendment=True, now=LATE1)
    _amend_reviews(root, run["id"],
                   [_finding(*FEATURE_FINDING_A), _finding(*FEATURE_FINDING_B)], 3)
    run_end(root, run["id"], now=LATE2)
    decision_open(root, cycle="_standing", kind="spec", packet="# spec again\n",
                  digest=_digest(root), now=LATE3)
    code3, answer3, _err3 = _person_json(
        root, tmp_path, "decide", "spec@_standing", "approve")
    assert code3 == 1, answer3
    assert answer3["error"] == "note_required", answer3
    assert "4 findings open" in answer3["message"], answer3
    code4, answer4, _err4 = _person_json(
        root, tmp_path, "decide", "spec@_standing", "approve", "--", SENTENCE)
    assert code4 == 0, answer4
    record = _record(root, "_standing")
    assert record["open_findings"] == 4, record
    assert answer4["message"] == "approved with 4 findings open", answer4


def test_the_told_plan_close_asks_with_its_count(tmp_path, monkeypatch):
    """The told path's plan row: a plan run was live when the plan decision
    opened and its review stopped at its cap with two open — the bare approve
    is refused with the count, the close being told. RED UNDER THE BREAK that
    turns the plan row of the told path to ``False``: the close became
    untold, and the refusal said so."""
    from vsdd.gates import gate_plan
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_store
    from vsdd.state.decisions import decision_open
    from vsdd.state.runs import run_end, run_open

    root = spp.make(tmp_path)
    run = run_open(root, workflow="plan", cycle="_standing",
                   session=spp.SESSION_ID, now=LATE1)
    head = head_sha(root)
    coverage = [{"item": one, "state": "checked", "note": "shown"}
                for one in (gate_plan.items(root, "plan", "") or [])
                if isinstance(one, str)]
    findings = [_finding(*FEATURE_FINDING_A, path=".factory/plans/the-plan.md"),
                _finding(*FEATURE_FINDING_B, path=".factory/plans/the-plan.md")]
    for pass_ in (1, 2, 3):
        steps_store.store_step(
            root, _review(run["id"], head, workflow="plan", pass_=pass_,
                          findings=list(findings), method="review-stories",
                          coverage=coverage),
            "vsdd-factory:adversary", head)
    decision_open(root, cycle="_standing", kind="plan", packet="# the plan\n",
                  digest=_digest(root), now=LATE2)
    run_end(root, run["id"], now=LATE3)
    code2, answer2, _err2 = _person_json(
        root, tmp_path, "decide", "plan@_standing", "approve")
    assert code2 == 1, answer2
    assert answer2["error"] == "note_required", answer2
    assert "2 findings open" in answer2["message"], answer2
    assert "the close that opened the decision could not be told" \
        not in answer2["message"], answer2
    code3, answer3, _err3 = _person_json(
        root, tmp_path, "decide", "plan@_standing", "approve", "--", SENTENCE)
    assert code3 == 0, answer3
    record = _record(root, "_standing", "plan")
    assert record["open_findings"] == 2, record


# ---------------------------------------------------- the note is a sentence ---


def test_a_note_of_blanks_alone_is_no_sentence(tmp_path, monkeypatch):
    """ORCH-1154: a note of blanks, a tab, a zero-width space or the braille
    blank alone is no sentence — refused ``note_required`` with the same
    line, nothing written. RED ON THE SEALED TREE: the row asked only that
    the note was not empty and every one of them passed. The base's own
    ``revise`` rule is not this unit's and is not judged here."""
    root, code, data = _spec_world(
        tmp_path, monkeypatch,
        _capped(_finding(ITER, ITER_TITLE), _finding(CLAIM, CLAIM_TITLE)))
    assert code == 0, data
    path = (root / ".factory" / "cycles" / spp.CYCLE / "decisions" / "spec.json")
    for note in (" ", "\t", "\u200b", "\u2800"):
        before = path.read_bytes()
        code2, answer, _err = _person_json(
            root, tmp_path, "decide", f"spec@{spp.CYCLE}", "approve", "--", note)
        assert code2 == 1, (note, answer)
        assert answer["error"] == "note_required", (note, answer)
        assert "2 findings open" in answer["message"], (note, answer)
        assert f"spec@{spp.CYCLE} approve -- <why the open findings are accepted>" \
            in answer["message"], (note, answer)
        assert path.read_bytes() == before, note
    code3, answer3, _err3 = _person_json(
        root, tmp_path, "decide", f"spec@{spp.CYCLE}", "approve", "--", "words")
    assert code3 == 0, answer3
    assert answer3["message"] == "approved with 2 findings open", answer3


# --------------------------------------------------- the refusal's line ---


def test_the_refusals_line_names_no_door_and_the_id_as_typed(tmp_path, monkeypatch):
    """ORCH-1155: the refusal's line names no door — the base's own note
    refusal's shape, ``<id as typed> approve -- <why the open findings are
    accepted>`` with the id as the person typed it, qualified where they
    qualified it — and the line typed back settles. RED ON THE SEALED TREE:
    the line named the terminal's command."""
    root, code, data = _spec_world(
        tmp_path, monkeypatch,
        _capped(_finding(ITER, ITER_TITLE), _finding(CLAIM, CLAIM_TITLE)))
    assert code == 0, data
    code2, answer, _err = _person_json(
        root, tmp_path, "decide", f"spec@{spp.CYCLE}", "approve")
    assert code2 == 1, answer
    message = answer["message"]
    assert f"spec@{spp.CYCLE} approve -- <why the open findings are accepted>" in message, message
    assert "vsdd decide" not in message, message
    code3, answer3, _err3 = _person_json(
        root, tmp_path, "decide", f"spec@{spp.CYCLE}", "approve", "--", SENTENCE)
    assert code3 == 0, answer3


def test_the_typed_doors_block_carries_the_same_line(tmp_path, monkeypatch):
    """ORCH-1155, the session's door: the decisions rule's block on a typed
    ``spec approve`` prints the store's line — no door in it — as
    tests/hooks/test_flags_approve_typed.py plays a typed decide (READ, NOT
    CHANGED). RED ON THE SEALED TREE: the block named the terminal's
    command."""
    from pathlib import Path

    from tests.hooks.runner_helpers import run_hook
    from tests.hooks.test_runner import base_env
    from vsdd.hooks.model import RuleEntry

    row = RuleEntry(id="decisions", on=(("UserPromptExpansion", ()),),
                    kind="gate", fail="closed", locked=True,
                    summary="fixture row for the round's typed-door test")
    root, code, data = _spec_world(
        tmp_path, monkeypatch,
        _capped(_finding(ITER, ITER_TITLE), _finding(CLAIM, CLAIM_TITLE)))
    assert code == 0, data
    payload = {
        "hook_event_name": "UserPromptExpansion",
        "session_id": "sess-c190-typed",
        "agent_type": "",
        "agent_id": "",
        "cwd": str(root),
        "permission_mode": "default",
        "expansion_type": "slash_command",
        "command_name": "vsdd-factory:decide",
        "command_args": "spec approve",
        "prompt": "/vsdd-factory:decide spec approve",
    }
    _code, out, err = run_hook(payload, "gate", entries=(row,),
                               env=base_env(Path(root)))
    assert "note_required" in err, err
    assert "approve -- <why the open findings are accepted>" in err, err
    assert "vsdd decide" not in err, err


def test_the_printed_line_typed_back_into_two_open_decisions_is_taken(
        tmp_path, monkeypatch):
    """ORCH-1155, the ambiguity: two cycles each hold an open ``spec``
    decision — the person qualified their call, the printed line carries the
    qualification, and typed back as printed it is answered, not refused
    ``ambiguous``. With the second open cycle the pooled verdict of the
    close's workflow answers the empty read while its review records stand —
    the untold ask of co-final-product-190-r2-C2-1 (the ruling's (K1)): the
    approve that carries the person's sentence is taken — exit 0, approved,
    the record carrying no count — never refused and never answered
    ``ambiguous``. Was turned by the further pass to the cannot-measure
    refusal; its name says taken, and taken it is."""
    from vsdd.state.cycles import cycle_write
    from vsdd.state.decisions import decision_open, decision_read
    from vsdd.state.digests import spec_digest
    from vsdd.state.store import root_of

    root, code, data = _spec_world(
        tmp_path, monkeypatch,
        _capped(_finding(ITER, ITER_TITLE), _finding(CLAIM, CLAIM_TITLE)))
    assert code == 0, data
    code2, answer, _err = _person_json(
        root, tmp_path, "decide", f"spec@{spp.CYCLE}", "approve")
    assert code2 == 1, answer
    message = answer["message"]
    assert f"spec@{spp.CYCLE} approve -- <why the open findings are accepted>" in message, message
    cycle_write(root, {"id": "feature-1", "kind": "feature",
                       "title": "A feature cycle", "route": "standard",
                       "opened": "2026-12-07T08:00:00Z", "baseline": "",
                       "request": "CR-002"})
    digest, _files = spec_digest(root_of(root))
    decision_open(root, cycle="feature-1", kind="spec",
                  packet="# the feature's specification\n", digest=digest)
    code3, answer3, _err3 = _person_json(
        root, tmp_path, "decide", f"spec@{spp.CYCLE}", "approve", "--", SENTENCE)
    assert code3 == 0, answer3
    record = _record(root)
    assert record["status"] == "approved", record
    assert "open_findings" not in record, record
    code4, answer4, _err4 = _person_json(
        root, tmp_path, "decide", "spec@feature-1", "approve", "--", SENTENCE)
    assert code4 == 0, answer4
    other = decision_read(root_of(root), "spec@feature-1")
    assert other["status"] == "approved", other
    assert "open_findings" not in other, other
    assert "ambiguous" not in str(answer4.get("error")), answer4


# --------------------------------------------- the differential, extended ---
