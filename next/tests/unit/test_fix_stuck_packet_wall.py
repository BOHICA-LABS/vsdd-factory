"""ORCH-810: the stuck packet's line names a walled finding of the frame's
own last review pass by its walled key and nothing of its own
(topics/walled-findings.md) — the clear key, the title and the holdout path
stay behind the wall — while a finding that is not walled prints in clear,
in its place of the order, and the count, the cut at eight and the word
``none`` stand as they did. A key standing twice in the pass is walled when
any of its occurrences is (ORCH-906). A key walled in a review record of the
workflow's other subject — the frame's other review loop, another story of
it — prints by its walled key in the own loop's line too (ORCH-992), and a
step record of the workflow, of any subject, that does not parse takes the
left-open lines out of the packet, no error rising. Where
the store cannot say what is
walled (a ``StoreError``, an ``OSError`` or a ``ValueError``) every key of
the line is its walled key: the wall fails closed. Any other fault is not
caught. Nothing else of the packet, the record, the checkpoint's answer or
the status changes.

The spec and verify frames run through the real ``vsdd survey`` and
``vsdd checkpoint`` with the landed builders (test_packet_sections_units for
the spec frame, survey_build_project's arrangement for the verify frame);
the feature, plan and wave frames run through the packet's own line maker
(:func:`vsdd.state.surveys.packet._blocked_lines` over the real store —
their surveys' builders reach no stuck unit). No session is started."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from tests.unit import story_progress
from tests.unit import survey_build_project as sbp
from tests.unit import survey_plan_project as spp
from tests.unit import test_packet_sections_units as psu
from tests.unit import verdicts_rest_fixtures as support

KEY = "holdout:HS-005:quokka-of-a-generator"
TITLE = "the hidden scenario HS-005 fails: a quokka of a generator"
PATH = ".factory/holdout/HS-005.md"
AGENT = "vsdd-factory:adversary"
SCENARIO = "vsdd-factory:scenario-reviewer"


def walled_finding(severity: str = "high") -> dict:
    """One finding located under ``.factory/holdout/``: a walled finding by
    its location, whoever returned it (topics/walled-findings.md)."""
    return {
        "key": KEY, "title": TITLE, "severity": severity,
        "category": "holdout", "scope": "system", "owner": "implementer",
        "location": {"path": PATH, "line_start": 1, "line_end": 2},
        "spec_ref": "BC-1.01.003", "repro": "play HS-005",
        "observed": "a quokka", "expected": "no quokka",
    }


def _blocked_packet(root, cycle: str, name: str) -> str:
    return (Path(root) / ".factory" / "cycles" / cycle / "decisions"
            / name).read_text(encoding="utf-8")


def _assert_walled_only(text: str) -> None:
    """The walled key stands and nothing of its own does."""
    from vsdd.state import verdicts

    assert f"- the last review pass left open: {verdicts.walled_key(KEY)}" \
        in text, text
    assert KEY not in text, text
    assert "HS-005" not in text, text
    assert "quokka" not in text, text
    assert PATH not in text, text


# ------------------------------------------- the spec frame, the real CLI ---

def test_the_spec_frame_prints_the_walled_key_alone(tmp_path, monkeypatch):
    """The spec frame through the real survey and checkpoint (the landed
    builder): the packet file, the decision record, the checkpoint's answer
    and the status hold the walled key and neither the clear key, nor the
    title, nor the path."""
    root, data = psu._stuck_checkpoint(tmp_path, monkeypatch, [walled_finding()])
    packet = _blocked_packet(root, spp.CYCLE, "blocked.spec.md")
    _assert_walled_only(packet)
    record = _blocked_packet(root, spp.CYCLE, "blocked.spec.json")
    assert KEY not in record and "HS-005" not in record
    assert "quokka" not in record and PATH not in record, record
    answer = json.dumps(data, default=str)
    assert KEY not in answer and "HS-005" not in answer
    assert "quokka" not in answer and PATH not in answer, answer
    key = spp.caller_key(root)
    code, out, _err = spp.vsdd(root, "status", "--json", key=key, tmp=tmp_path)
    assert code == 0, out
    assert KEY not in out and "HS-005" not in out
    assert "quokka" not in out and PATH not in out, out


def test_an_unwalled_finding_beside_prints_in_clear_in_its_place(tmp_path,
                                                                 monkeypatch):
    """A finding that is not walled, beside a walled one, prints its own key
    in clear, in its place of the pass's order."""
    findings = [walled_finding(), psu._finding("code:b")]
    root, _data = psu._stuck_checkpoint(tmp_path, monkeypatch, findings)
    packet = _blocked_packet(root, spp.CYCLE, "blocked.spec.md")
    from vsdd.state import verdicts

    assert f"- the last review pass left open: {verdicts.walled_key(KEY)}, code:b" \
        in packet, packet
    _assert_walled_only(packet)


def test_nine_findings_the_ninth_walled_cut_as_the_base(tmp_path, monkeypatch):
    """Nine findings of which the ninth is walled read the first eight keys
    and '(1 more)': the count and the cut stand as they did."""
    findings = [psu._finding(f"code:{n}") for n in range(8)]
    findings.append(walled_finding())
    root, _data = psu._stuck_checkpoint(tmp_path, monkeypatch, findings)
    packet = _blocked_packet(root, spp.CYCLE, "blocked.spec.md")
    shown = ", ".join(f"code:{n}" for n in range(8))
    assert f"- the last review pass left open: {shown} (1 more)" in packet, packet
    assert "quokka" not in packet, packet


# --------------------- the agent rule, the line maker over the real store ---

def _line_maker_world(tmp_path, findings, agent: str, *, status: str = "done"):
    """One run of the feature frame with one review step holding
    ``findings``, through the real store; the packet's stuck lines back."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import runs, steps as steps_store
    from tests.unit.caller_markers import shipped

    root = spp.make(tmp_path)
    head = head_sha(root)
    record = runs.run_open(root, workflow="feature", cycle=spp.CYCLE,
                           session="play", subject="")
    run_id = record.get("id") or record.get("run") or record.get("run_id")
    step = {
        "step": {"run": run_id, "name": "review-scenario-l1-p1",
                 "workflow": "feature", "subject": "",
                 "method": "review-scenarios", "loop": 1, "pass": 1,
                 "attempt": 1},
        "status": status, "summary": "", "head": head, "artifacts": [],
        "gates": [],
        "data": {"reviewed_sha": head, "findings": findings,
                 "claim_checks": [], "coverage": []},
    }
    steps_store.store_step(root, step, agent, head, origin=shipped())
    from vsdd.state.surveys import packet

    return packet._blocked_lines(root, run_id, {"reason": "stuck",
                                                "detail": "no progress"})


def test_a_scenario_reviewers_finding_is_walled_by_its_agent(tmp_path,
                                                             monkeypatch):
    """A finding of the scenario reviewer, its location outside the holdout
    folder, is walled by the agent alone — here the verdict counts no pass,
    its walled set standing empty, so the agent's half is the one that says
    so (a pass the verdict does not count leaks nothing)."""
    lines = _line_maker_world(tmp_path, [psu._finding("code:agent")], SCENARIO,
                              status="blocked")
    text = "\n".join(lines)
    from vsdd.state import verdicts

    assert f"- the last review pass left open: {verdicts.walled_key('code:agent')}" \
        in text, text
    assert "code:agent" not in text, text


def test_the_verdicts_walled_set_walls_a_key_its_own_record_does_not(tmp_path):
    """The verdict's half of the wall rule, on its own: the last pass's
    record is a desk reviewer's finding at a location outside the holdout
    folder, so :func:`verdicts.is_walled` answers no for it where it stands,
    but the run's first pass held the same key under ``.factory/holdout/``
    and the verdict's walled set holds it — the line reads the walled key
    and not the clear one (:func:`_line_maker_world`'s arrangement, two
    passes; the break ``orch810-verdict-half-dropped`` drops the set's
    clause and this test goes red). A second world walls by the verdict's
    set alone: a done record whose name is no reviewer's feeds
    :func:`verdicts._walled_from` (it runs before every other filter) while
    the packet's walk gathers reviewer steps only — there the verdict's set
    is the one half that can say the key."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import runs, steps as steps_store
    from vsdd.state import verdicts
    from vsdd.state.surveys import packet
    from vsdd.state.store import root_of
    from tests.unit.caller_markers import shipped

    root = spp.make(tmp_path)
    head = head_sha(root)
    record = runs.run_open(root, workflow="feature", cycle=spp.CYCLE,
                           session="play", subject="")
    run_id = record.get("id") or record.get("run") or record.get("run_id")
    plain = {"path": ".factory/specs/product/prd.md",
             "line_start": 1, "line_end": 2}
    for pass_no, finding in ((1, walled_finding()),
                             (2, dict(walled_finding(), location=plain))):
        step = {
            "step": {"run": run_id, "name": f"review-adversary-l1-p{pass_no}",
                     "workflow": "feature", "subject": "",
                     "method": "review-specs", "loop": 1, "pass": pass_no,
                     "attempt": 1},
            "status": "done", "summary": "", "head": head, "artifacts": [],
            "gates": [],
            "data": {"reviewed_sha": head, "findings": [finding],
                     "claim_checks": [], "coverage": []},
        }
        steps_store.store_step(root, step, AGENT, head, origin=shipped())
    # the premise: the verdict's walled set holds the key (the first pass's
    # record does), the last pass's own record does not
    walled = set(verdicts.rebuilt(root_of(root), "", workflow="feature")
                 .get("walled") or [])
    assert KEY in walled, sorted(walled)
    assert not verdicts.is_walled(AGENT, dict(walled_finding(),
                                              location=plain))
    lines = packet._blocked_lines(root, run_id, {"reason": "stuck",
                                                 "detail": "x"})
    text = "\n".join(lines)
    assert f"- the last review pass left open: {verdicts.walled_key(KEY)}" \
        in text, text
    assert KEY not in text, text

    # the second world, a fresh store: a done record whose name is no
    # reviewer's is outside the packet's walk (it gathers reviewer steps),
    # and the verdict's set takes it — the gathered plain occurrence of the
    # key beside it prints walled, though no gathered occurrence walls
    second = tmp_path / "second"
    second.mkdir()
    root = spp.make(second)
    head = head_sha(root)
    record = runs.run_open(root, workflow="feature", cycle=spp.CYCLE,
                           session="play", subject="")
    run_id = record.get("id") or record.get("run") or record.get("run_id")
    for name, findings in (("review-adversary-l1-p1", [psu._finding(KEY)]),
                           ("audit-adversary-l1", [walled_finding()])):
        untold = {
            "step": {"run": run_id, "name": name,
                     "workflow": "feature", "subject": "",
                     "method": "review-specs", "loop": 1, "pass": 1,
                     "attempt": 1},
            "status": "done", "summary": "", "head": head,
            "artifacts": [], "gates": [],
            "data": {"reviewed_sha": head, "findings": findings,
                     "claim_checks": [], "coverage": []},
        }
        steps_store.store_step(root, untold, AGENT, head, origin=shipped())
    walled = set(verdicts.rebuilt(root_of(root), "", workflow="feature")
                 .get("walled") or [])
    assert KEY in walled, sorted(walled)
    lines = packet._blocked_lines(root, run_id, {"reason": "stuck",
                                                 "detail": "x"})
    text = "\n".join(lines)
    assert f"- the last review pass left open: {verdicts.walled_key(KEY)}" \
        in text, text
    assert KEY not in text, text


# ------------------- any occurrence walls the key (ORCH-906) ----------------

def _stored_world(tmp_path, records) -> list[str]:
    """Several review step records of one feature run — each a mapping with
    ``name``, ``status``, ``agent`` and ``findings``, all of pass 1 unless
    the record gives its own ``pass`` or ``attempt`` — stored in the order
    given; the packet's stuck lines back."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import runs, steps as steps_store
    from tests.unit.caller_markers import shipped

    root = spp.make(tmp_path)
    head = head_sha(root)
    record = runs.run_open(root, workflow="feature", cycle=spp.CYCLE,
                           session="play", subject="")
    run_id = record.get("id") or record.get("run") or record.get("run_id")
    for one in records:
        step = {
            "step": {"run": run_id, "name": one["name"],
                     "workflow": "feature", "subject": "",
                     "method": "review-specs", "loop": 1,
                     "pass": one.get("pass", 1),
                     "attempt": one.get("attempt", 1)},
            "status": one["status"], "summary": "", "head": head,
            "artifacts": [], "gates": [],
            "data": {"reviewed_sha": head, "findings": one["findings"],
                     "claim_checks": [], "coverage": []},
        }
        steps_store.store_step(root, step, one["agent"], head,
                               origin=shipped())
    from vsdd.state.surveys import packet

    return packet._blocked_lines(root, run_id, {"reason": "stuck",
                                                "detail": "no progress"})


def test_two_records_the_plain_place_first_read_walled(tmp_path):
    """ORCH-906 (L10a): the last pass holds two records — the adversary's,
    done, the key at a plain place first, then a blocked reviewer's with the
    same key under the holdout — and the line reads the walled key and no
    word of the scenario, though the verdict's walled set holds none (its
    set counts done records alone)."""
    lines = _stored_world(tmp_path, [
        {"name": "review-adversary-l1-p1", "status": "done", "agent": AGENT,
         "findings": [psu._finding(KEY)]},
        {"name": "review-prd-l1-p1", "status": "blocked", "agent": AGENT,
         "findings": [walled_finding()]},
    ])
    _assert_walled_only("\n".join(lines))


def test_one_record_the_key_twice_the_plain_place_first(tmp_path):
    """ORCH-906 (L11a): one record that is not done holds the key twice,
    the plain place first and the holdout second — the line reads the walled
    key, the first occurrence's clear print keeping nothing."""
    lines = _stored_world(tmp_path, [
        {"name": "review-prd-l1-p1", "status": "blocked", "agent": AGENT,
         "findings": [psu._finding(KEY), walled_finding()]},
    ])
    _assert_walled_only("\n".join(lines))


def test_two_records_the_walled_occurrence_first(tmp_path):
    """ORCH-906 (L10b): the same two records with the holdout's finding
    standing first — the walled key, as the first occurrence already gives;
    the rule leans on no place's order."""
    lines = _stored_world(tmp_path, [
        {"name": "review-adversary-l1-p1", "status": "blocked",
         "agent": AGENT, "findings": [walled_finding()]},
        {"name": "review-prd-l1-p1", "status": "done", "agent": AGENT,
         "findings": [psu._finding(KEY)]},
    ])
    _assert_walled_only("\n".join(lines))


def test_one_record_the_holdout_occurrence_first(tmp_path):
    """ORCH-906: one blocked record, the holdout's finding first and the
    plain place second — the walled key stands."""
    lines = _stored_world(tmp_path, [
        {"name": "review-prd-l1-p1", "status": "blocked", "agent": AGENT,
         "findings": [walled_finding(), psu._finding(KEY)]},
    ])
    _assert_walled_only("\n".join(lines))


def test_both_records_done_still_read_walled(tmp_path):
    """ORCH-906 (L10c): both records done — the line reads the walled key
    as it did before (the verdict's walled set holds the key there): the
    rule leans on no record's status."""
    lines = _stored_world(tmp_path, [
        {"name": "review-adversary-l1-p1", "status": "done", "agent": AGENT,
         "findings": [psu._finding(KEY)]},
        {"name": "review-prd-l1-p1", "status": "done", "agent": AGENT,
         "findings": [walled_finding()]},
    ])
    _assert_walled_only("\n".join(lines))


def test_one_done_record_the_key_twice(tmp_path):
    """ORCH-906 (L11b): one done record with the key twice, the plain place
    first — the walled key, as the verdict's walled set gave before."""
    lines = _stored_world(tmp_path, [
        {"name": "review-prd-l1-p1", "status": "done", "agent": AGENT,
         "findings": [psu._finding(KEY), walled_finding()]},
    ])
    _assert_walled_only("\n".join(lines))


def test_a_key_stands_at_its_first_place_when_it_stands_twice(tmp_path):
    """ORCH-906 (W1, the order): a key that stands twice keeps its first
    place of the line, whatever later occurrences it gains — the walled
    occurrence is read where the key first stood, and the plain keys keep
    theirs. One record that is not done holding the key at a plain place,
    a plain key, and the key under the holdout; then two records, a done
    one with the key at a plain place and a blocked one with the walled
    occurrence between two plain keys (the break
    ``orch906-first-place-moved`` moves the key to its last occurrence and
    this test fails)."""
    from vsdd.state import verdicts

    first_world = tmp_path / "first"
    first_world.mkdir()
    one_record = _stored_world(first_world, [
        {"name": "review-prd-l1-p1", "status": "blocked", "agent": AGENT,
         "findings": [psu._finding(KEY), psu._finding("code:b"),
                      walled_finding()]},
    ])
    line = next(one for one in one_record
                if one.startswith("- the last review pass left open: "))
    assert line == ("- the last review pass left open: "
                    f"{verdicts.walled_key(KEY)}, code:b"), one_record
    _assert_walled_only("\n".join(one_record))

    second_world = tmp_path / "second"
    second_world.mkdir()
    two_records = _stored_world(second_world, [
        {"name": "review-adversary-l1-p1", "status": "done", "agent": AGENT,
         "findings": [psu._finding("code:a"), psu._finding(KEY)]},
        {"name": "review-prd-l1-p1", "status": "blocked", "agent": AGENT,
         "findings": [psu._finding("code:b"), walled_finding(),
                      psu._finding("code:c")]},
    ])
    line = next(one for one in two_records
                if one.startswith("- the last review pass left open: "))
    assert line == ("- the last review pass left open: code:a, "
                    f"{verdicts.walled_key(KEY)}, code:b, code:c"), two_records
    text = "\n".join(two_records)
    assert KEY not in text and "HS-005" not in text, text
    assert "quokka" not in text and PATH not in text, text


def test_a_walled_occurrence_in_a_superseded_attempt_walls_the_key(tmp_path):
    """ORCH-906 (P4): the last pass's later attempt of a step name drops the
    walled finding — the attempt that held it is superseded and not done,
    the verdict's walled set counts done records alone and the done record
    holds the key at a plain place — and the key still prints as its walled
    key and no word of the scenario: any review record of the run that
    walls the key hides it (the break
    ``orch906-walked-keys-limited-to-gathered`` reads only the gathered
    records and this test fails)."""
    lines = _stored_world(tmp_path, [
        {"name": "review-adversary-l1-p1", "status": "done", "agent": AGENT,
         "findings": [psu._finding(KEY)]},
        {"name": "review-prd-l1-p1", "status": "blocked", "agent": AGENT,
         "findings": [walled_finding()], "attempt": 1},
        {"name": "review-prd-l1-p1", "status": "blocked", "agent": AGENT,
         "findings": [psu._finding("code:z")], "attempt": 2},
    ])
    _assert_walled_only("\n".join(lines))


def test_a_walled_occurrence_in_an_earlier_pass_walls_the_key(tmp_path):
    """ORCH-906 (P5): the walled occurrence stands in a blocked record of an
    earlier pass, the last pass holds the key at a plain place — the record
    is not of the last pass and the verdict's set does not hold the key
    (neither record is done), and the key still prints as its walled key
    (the break ``orch906-walked-keys-limited-to-gathered`` reads only the
    gathered records and this test fails)."""
    lines = _stored_world(tmp_path, [
        {"name": "review-prd-l1-p1", "status": "blocked", "agent": AGENT,
         "findings": [walled_finding()], "pass": 1},
        {"name": "review-prd-l1-p2", "status": "blocked", "agent": AGENT,
         "findings": [psu._finding(KEY)], "pass": 2},
    ])
    _assert_walled_only("\n".join(lines))


# ---------- the other loops' records feed the walled keys (ORCH-992) --------

def _subject_world(tmp_path, records, before_read=None) -> list[str]:
    """A twin of :func:`_stored_world` that stores each record under its own
    ``subject`` of the workflow — the run's own (``""``) unless the record
    gives one — through the same store calls ``_stored_world`` makes
    (:func:`spp.make`, :func:`runs.run_open`,
    :func:`steps_store.store_step`); ``before_read``, when given, is called
    as ``before_read(root, run_id)`` after the records are stored and
    before the packet is read; the packet's stuck lines back."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import runs, steps as steps_store
    from tests.unit.caller_markers import shipped

    root = spp.make(tmp_path)
    head = head_sha(root)
    record = runs.run_open(root, workflow="feature", cycle=spp.CYCLE,
                           session="play", subject="")
    run_id = record.get("id") or record.get("run") or record.get("run_id")
    for one in records:
        step = {
            "step": {"run": run_id, "name": one["name"],
                     "workflow": "feature", "subject": one.get("subject", ""),
                     "method": one.get("method", "review-specs"), "loop": 1,
                     "pass": one.get("pass", 1),
                     "attempt": one.get("attempt", 1)},
            "status": one["status"], "summary": "", "head": head,
            "artifacts": [], "gates": [],
            "data": {"reviewed_sha": head, "findings": one["findings"],
                     "claim_checks": [], "coverage": []},
        }
        steps_store.store_step(root, step, one["agent"], head,
                               origin=shipped())
    if before_read is not None:
        before_read(root, run_id)
    from vsdd.state.surveys import packet

    return packet._blocked_lines(root, run_id, {"reason": "stuck",
                                                "detail": "no progress"})


def test_a_key_walled_only_in_the_other_loops_record_prints_walled(tmp_path):
    """ORCH-992 (P7): the scenario loop's record holds the key under the
    holdout wall and the frame's own loop's record holds the same key at a
    plain place — the own loop's line reads the walled key and no word of
    the scenario, though the verdict's walled set holds none (it counts the
    own subject's done records and this one is plain) and the own occurrence
    is plain (the break ``orch992-subject-back-in-the-walk`` walks the run's
    subject alone and this test fails)."""
    lines = _subject_world(tmp_path, [
        {"name": "review-scenario-l1-p1", "status": "blocked",
         "agent": SCENARIO, "subject": "scenarios",
         "method": "review-scenarios", "findings": [walled_finding()]},
        {"name": "review-adversary-l1-p1", "status": "done", "agent": AGENT,
         "findings": [psu._finding(KEY)]},
    ])
    _assert_walled_only("\n".join(lines))


def test_a_key_walled_only_in_the_other_loops_done_record_prints_walled(tmp_path):
    """ORCH-992: the same world with the other loop's record done — the rule
    leans on no record's status; the walled key stands."""
    lines = _subject_world(tmp_path, [
        {"name": "review-scenario-l1-p1", "status": "done",
         "agent": SCENARIO, "subject": "scenarios",
         "method": "review-scenarios", "findings": [walled_finding()]},
        {"name": "review-adversary-l1-p1", "status": "done", "agent": AGENT,
         "findings": [psu._finding(KEY)]},
    ])
    _assert_walled_only("\n".join(lines))


def test_a_key_only_the_other_loop_carries_adds_nothing_to_the_own_line(tmp_path):
    """ORCH-992 (the control, green on ``since`` too: it pins what holds): a
    walled key the other loop's record carries and the own loop does not adds
    nothing to the own loop's line — a key hides where its own pass holds it
    — and the scenario loop's own line reads as before."""
    lines = _subject_world(tmp_path, [
        {"name": "review-scenario-l1-p1", "status": "done",
         "agent": SCENARIO, "subject": "scenarios",
         "method": "review-scenarios", "findings": [walled_finding()]},
    ])
    text = "\n".join(lines)
    assert "- the last review pass left open: none" in text, text
    from vsdd.state import verdicts

    assert ("- the scenario review's last pass left open: "
            f"{verdicts.walled_key(KEY)}") in text, text


def _two_subject_runs_world(tmp_path, *, other, own, other_subject="spec",
                            own_subject="spec-2") -> list[str]:
    """A sibling of :func:`_subject_world` that opens one run per subject —
    the stuck run's ``own_subject`` and a second run's ``other_subject`` —
    each with its own explicit ``now`` stamp, so the walk's order (run
    start, then path) is no coin toss (ORCH-993); ``other`` and ``own``
    are record mappings as :func:`_subject_world` takes them, each stored
    into its own run through the same store calls."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import runs, steps as steps_store
    from tests.unit.caller_markers import shipped

    root = spp.make(tmp_path)
    head = head_sha(root)
    run_ids = {}
    for which, subject, stamp in (("other", other_subject,
                                   "2026-12-06T00:00:01Z"),
                                  ("own", own_subject,
                                   "2026-12-06T00:00:02Z")):
        record = runs.run_open(root, workflow="feature", cycle=spp.CYCLE,
                               session="play", subject=subject, now=stamp)
        run_ids[which] = (record.get("id") or record.get("run")
                          or record.get("run_id"))
    for which, group in (("other", other), ("own", own)):
        for one in group:
            step = {
                "step": {"run": run_ids[which], "name": one["name"],
                         "workflow": "feature", "subject": one["subject"],
                         "method": one.get("method", "review-specs"),
                         "loop": 1, "pass": one.get("pass", 1),
                         "attempt": one.get("attempt", 1)},
                "status": one["status"], "summary": "", "head": head,
                "artifacts": [], "gates": [],
                "data": {"reviewed_sha": head, "findings": one["findings"],
                         "claim_checks": [], "coverage": []},
            }
            steps_store.store_step(root, step, one["agent"], head,
                                   origin=shipped())
    from vsdd.state.surveys import packet

    return packet._blocked_lines(root, run_ids["own"],
                                 {"reason": "stuck", "detail": "no progress"})


def test_another_subjects_higher_pass_does_not_count_for_the_own_line(tmp_path):
    """ORCH-992 (M1): a record of the frame's other review loop stands at a
    higher pass than the own loop's — it feeds the set of walled keys alone
    and is never counted for the highest pass, so the own line keeps its
    key (the break ``orch992-other-subject-counted-for-the-pass`` counts
    the other subject's record for the highest pass and this test fails:
    the line reads ``none``)."""
    lines = _subject_world(tmp_path, [
        {"name": "review-adversary-l1-p1", "status": "done", "agent": AGENT,
         "findings": [psu._finding("code:a")]},
        {"name": "review-scenario-l1-p2", "status": "blocked",
         "agent": SCENARIO, "subject": "scenarios", "pass": 2,
         "method": "review-scenarios", "findings": [walled_finding()]},
    ])
    text = "\n".join(lines)
    assert "- the last review pass left open: code:a" in text, text
    from vsdd.state import verdicts

    assert ("- the scenario review's last pass left open: "
            f"{verdicts.walled_key(KEY)}") in text, text


def test_another_subjects_record_is_asked_with_its_own_agent_type(tmp_path):
    """ORCH-992 (M2): the other loop's record is asked with its own agent
    type, so a scenario reviewer's finding at a plain place walls its key
    in the own loop's line too — the wall asks the record's own agent
    (the break ``orch992-other-subject-asked-with-another-agent`` asks the
    run's own reviewer in the record's place and this test fails: the key
    prints in clear)."""
    lines = _subject_world(tmp_path, [
        {"name": "review-scenario-l1-p1", "status": "blocked",
         "agent": SCENARIO, "subject": "scenarios",
         "method": "review-scenarios", "findings": [psu._finding(KEY)]},
        {"name": "review-adversary-l1-p1", "status": "done", "agent": AGENT,
         "findings": [psu._finding(KEY)]},
    ])
    _assert_walled_only("\n".join(lines))


def test_another_subjects_record_is_not_taken_by_a_prefix(tmp_path):
    """ORCH-992 (M3): the walk admits a record of another subject by the
    subject's equality, not by a prefix — a second run of the workflow
    whose subject is ``spec``, while the stuck run's subject is
    ``spec-2``, is read for the walled keys alone and its pass never
    counts, so the own line keeps the stuck run's own key (the break
    ``orch992-subject-by-prefix`` compares by a forward prefix of the
    record's subject and this test fails: the line reads the other run's
    ``code:b``)."""
    lines = _two_subject_runs_world(
        tmp_path,
        other=[{"name": "review-adversary-l1-p2", "status": "blocked",
                "agent": AGENT, "subject": "spec", "pass": 2,
                "findings": [psu._finding("code:b")]}],
        own=[{"name": "review-adversary-l1-p1", "status": "done",
              "agent": AGENT, "subject": "spec-2", "pass": 1,
              "findings": [psu._finding("code:a")]}],
    )
    text = "\n".join(lines)
    assert "- the last review pass left open: code:a" in text, text
    assert "code:b" not in text, text


def test_a_corrupt_record_of_any_subject_takes_the_left_open_lines_out(tmp_path):
    """A step record of the run's workflow, of any subject, that does not
    parse takes the left-open lines out of the packet and no error rises —
    the walk raises for the whole list and the line maker's catches hold:
    both walks read the workflow's whole list; before the unit's third
    round such a record took out only the line of the loop whose subject
    holds it (the break ``r3-c1-2-corrupt-record-catch-dropped`` takes the
    catch around the own line's walk out and this test fails under it)."""
    def corrupt(root, run_id):
        target = next((Path(root) / ".factory" / "local" / "runs"
                       / str(run_id) / "steps" / "feature" / "scenarios"
                       ).glob("*.json"))
        target.write_bytes(b"{ this is no json")

    lines = _subject_world(tmp_path, [
        {"name": "review-scenario-l1-p1", "status": "blocked",
         "agent": SCENARIO, "subject": "scenarios",
         "method": "review-scenarios", "findings": [walled_finding()]},
        {"name": "review-adversary-l1-p1", "status": "done", "agent": AGENT,
         "findings": [psu._finding("code:a")]},
    ], before_read=corrupt)
    text = "\n".join(lines)
    assert "- the last review pass left open:" not in text, text
    assert "left open" not in text, text
    assert "code:a" not in text, text


def _spoil(target: Path, how: str) -> None:
    """One of the five ways a stored step record stops parsing or stops
    fitting its schema (the third round's C1-2)."""
    if how == "no-json":
        target.write_bytes(b"{ this is no json")
        return
    data = json.loads(target.read_text(encoding="utf-8"))
    if how == "no-agent-type":
        data.pop("agent_type", None)
    elif how == "empty-agent-type":
        data["agent_type"] = ""
    elif how == "no-subject":
        data["step"].pop("subject", None)
    else:
        assert how == "null-subject", how
        data["step"]["subject"] = None
    target.write_text(json.dumps(data), encoding="utf-8")


@pytest.mark.parametrize("how", ("no-json", "no-agent-type",
                                 "empty-agent-type", "no-subject",
                                 "null-subject"))
@pytest.mark.parametrize("whose", ("own", "third"))
def test_a_corrupt_record_beside_an_intact_scenario_pass_takes_both_lines_out(
        tmp_path, whose, how):
    """The third round's C1-2, the class: the scenario loop holds a counted
    pass and its record is intact; a record of the run's own subject
    (``own``) or of a third subject of the workflow (``third``: another
    story's) stops parsing or stops fitting its schema in one of five ways.
    Both walks read the whole list, so both left-open lines leave the packet
    and no error rises — the own line by the catch around its walk, the
    scenario review's by the catch around its own (the break
    ``r3-c1-2-scenario-part-catch-narrowed`` narrows that second catch and
    every case fails under it: the store's fault rises out of the line
    maker). The scenario loop's counts line stands: its counts are read by
    subject."""
    folder, name = {"own": ("_", "review-prd-l1-p1"),
                    "third": ("story-9", "review-adversary-l1-p1")}[whose]

    def spoil(root, run_id):
        target = next((Path(root) / ".factory" / "local" / "runs"
                       / str(run_id) / "steps" / "feature" / folder
                       ).glob(f"{name}.*.json"))
        _spoil(target, how)

    lines = _subject_world(tmp_path, [
        {"name": "review-scenario-l1-p1", "status": "done", "agent": SCENARIO,
         "subject": "scenarios", "method": "review-scenarios",
         "findings": [walled_finding()]},
        {"name": "review-adversary-l1-p1", "status": "done", "agent": AGENT,
         "findings": [psu._finding("code:a")]},
        {"name": "review-prd-l1-p1", "status": "done", "agent": AGENT,
         "findings": [psu._finding("code:y")]},
        {"name": "review-adversary-l1-p1", "status": "done", "agent": AGENT,
         "subject": "story-9", "findings": [psu._finding("code:s9")]},
    ], before_read=spoil)
    text = "\n".join(lines)
    assert "left open" not in text, text
    for word in ("code:a", "code:y", "code:s9", "quokka", "HS-005"):
        assert word not in text, text
    assert ("- the scenario loop: rounds used 1 of 3, passes counted 1"
            in text), text


# --------------------------------------- the wall fails closed, the fault ---

@pytest.fixture(name="faulty_verdict")
def _faulty_verdict(monkeypatch):
    """``verdicts.rebuilt`` raising the fault the test asks for."""
    import vsdd.state.verdicts as module

    def install(fault):
        def raise_it(*args, **kwargs):
            raise fault

        monkeypatch.setattr(module, "rebuilt", raise_it)

    return install


def test_a_store_fault_walls_every_key(tmp_path, faulty_verdict):
    """The store's fault (a StoreCorrupt, a StoreError) walls every key of
    the line — the unwalled one too: the wall fails closed."""
    from vsdd.state.store import StoreCorrupt

    faulty_verdict(StoreCorrupt("the store is corrupt"))
    lines = _line_maker_world(tmp_path, [psu._finding("code:a"),
                                         walled_finding()], AGENT)
    text = "\n".join(lines)
    line = next(one for one in lines
                if one.startswith("- the last review pass left open: "))
    keys = line[len("- the last review pass left open: "):].split(", ")
    from vsdd.state import verdicts

    assert keys == [verdicts.walled_key("code:a"), verdicts.walled_key(KEY)], \
        text
    assert "code:a" not in text, text


def test_a_value_error_walls_every_key(tmp_path, faulty_verdict):
    """A ValueError from the verdict read walls every key as a store fault
    does."""
    faulty_verdict(ValueError("a rounded value"))
    lines = _line_maker_world(tmp_path, [psu._finding("code:a"),
                                         walled_finding()], AGENT)
    from vsdd.state import verdicts

    line = next(one for one in lines
                if one.startswith("- the last review pass left open: "))
    keys = line[len("- the last review pass left open: "):].split(", ")
    assert keys == [verdicts.walled_key("code:a"), verdicts.walled_key(KEY)], \
        lines
    assert "code:a" not in "\n".join(lines), lines


def test_a_type_error_is_not_caught(tmp_path, faulty_verdict):
    """Any other fault of the read rises: the wall never stands on a silent
    default (5.1)."""
    faulty_verdict(TypeError("a mistake of the caller"))
    with pytest.raises(TypeError):
        _line_maker_world(tmp_path, [psu._finding("code:a")], AGENT)


def test_an_os_error_walls_every_key(tmp_path, faulty_verdict):
    """A file-system fault of the walled set's read walls every key — the
    unwalled one too — and the line prints, where a rising OSError would end
    the checkpoint with no decision at all (ORCH-906, ruling W3)."""
    faulty_verdict(OSError("the cycles folder is not listable"))
    lines = _line_maker_world(tmp_path, [psu._finding("code:a"),
                                         walled_finding()], AGENT)
    from vsdd.state import verdicts

    line = next(one for one in lines
                if one.startswith("- the last review pass left open: "))
    keys = line[len("- the last review pass left open: "):].split(", ")
    assert keys == [verdicts.walled_key("code:a"), verdicts.walled_key(KEY)], \
        lines
    assert "code:a" not in "\n".join(lines), lines


def test_a_permission_error_walls_every_key(tmp_path, faulty_verdict):
    """A PermissionError of the read is a file-system fault: every key
    walls, the unwalled one too (ORCH-906, ruling W3)."""
    faulty_verdict(PermissionError(13, "permission denied"))
    lines = _line_maker_world(tmp_path, [psu._finding("code:a"),
                                         walled_finding()], AGENT)
    from vsdd.state import verdicts

    line = next(one for one in lines
                if one.startswith("- the last review pass left open: "))
    keys = line[len("- the last review pass left open: "):].split(", ")
    assert keys == [verdicts.walled_key("code:a"), verdicts.walled_key(KEY)], \
        lines
    assert "code:a" not in "\n".join(lines), lines


def test_a_key_error_is_not_caught(tmp_path, faulty_verdict):
    """A KeyError of the read rises beside the TypeError's: the widened
    catch takes no fault of the caller's (ORCH-906, ruling W3)."""
    faulty_verdict(KeyError("missing"))
    with pytest.raises(KeyError):
        _line_maker_world(tmp_path, [psu._finding("code:a")], AGENT)


# ----------------------------------------- the verify frame, the real CLI ---

def _git(root, *args: str) -> str:
    done = subprocess.run(["git", "-C", str(root), *args], check=True,
                          capture_output=True, text=True)
    return done.stdout.strip()


def _verify_close(root, monkeypatch, head: str):
    """One verify run at ``head``: the survey, a counted review pass with the
    walled finding, the checkpoint."""
    sbp.gr_stand_in(monkeypatch, standing={
        "ok": True, "error": "", "cycle": story_progress.CYCLE, "sha": head,
        "base": "", "route": "standard", "required": (), "checks": {},
        "out_of_date": [], "complete": True, "proven": ["prop-1"], "flaky": [],
    })
    code, out, _err = sbp.vsdd(root, "survey", "verify", "--json")
    survey = json.loads(out) if out.strip() else {}
    run = survey.get("run_id") or ""
    if not run:
        return "", {}
    support.store_pass(root, run, head, "", workflow="verify",
                       method="review-system", agent_type=AGENT, pass_=1,
                       name="review-adversary-l1-p1", findings=[walled_finding()])
    support.use_rounds(monkeypatch, [{
        "run": run, "round": 1, "sha": head, "passed": True, "findings": [],
        "needs": {"security": False, "ui": False}, "batches": 0,
        "holdout": {"seed": "", "contracts": {}}}],
        workflow="release")
    code, out, _err = sbp.vsdd(root, "checkpoint", "verify", "--run", run,
                               "--json")
    data = json.loads(out) if out.strip() else {}
    return run, data


def _end_run(root, run: str) -> None:
    from vsdd.state.locks import lock_release
    from vsdd.state.runs import run_end

    try:
        lock_release(root, run=run)
        run_end(root, run)
    except Exception:  # noqa: BLE001 — the run may stand already ended
        pass


#: The names under which a vsdd module keeps a module-level copy of the
#: store's ``now`` (co-final-product-280-C2-1).
CLOCK_NAMES = ("now", "now_stamp", "store_now")


def _clock_copies(names=CLOCK_NAMES, source=False) -> dict:
    """Each loaded vsdd module's own bindings under ``names``: as asked
    without arguments, its copies of the store's clock (the store itself,
    their source, left out unless ``source``)."""
    return {(name, attribute): vars(module)[attribute]
            for name, module in sorted(sys.modules.items())
            if name.startswith("vsdd.") and module is not None
            and (source or name != "vsdd.state.store")
            for attribute in names if attribute in vars(module)}


@pytest.fixture(autouse=True)
def _the_clock_stands_as_the_test_found_it():
    """co-final-product-280-C2-1, the second form: at the end of every test
    of this file, after its monkeypatch is undone, each clock binding of a
    vsdd module — a name of ``CLOCK_NAMES`` or its ``datetime``, the
    store's own among them — is the object it was before the test, and a
    binding of a module first imported meanwhile is the store's ``now``
    (and no ``datetime`` subclass). A world of this file that leaves a
    stepped clock behind, or does not put back a stand-in it found, fails
    at its own end, whatever ran before it and in whatever order."""
    names = CLOCK_NAMES + ("datetime",)
    before = _clock_copies(names, source=True)
    yield
    import vsdd.state.store as store_module
    from datetime import datetime

    def stands(key, value) -> bool:
        if key in before:
            return value is before[key]
        if key[1] == "datetime":
            return not (isinstance(value, type) and value is not datetime
                        and issubclass(value, datetime))
        return value is store_module.now

    moved = [".".join(key)
             for key, value in _clock_copies(names, source=True).items()
             if not stands(key, value)]
    assert moved == [], moved


def _verify_frame_world(tmp_path, monkeypatch):
    """The verify frame's world: the project set up, the tag named as the
    branch, and the loop of real survey runs until the stuck rule opens
    blocked.verify, at a count said from the rule's own constant. The
    world's clock is stepped — one whole second per ``now`` call, at its
    one source, the store's ``datetime`` global, which ``store.now`` reads
    at every call — so every copy of that clock steps while the patch
    stands and reads the real clock once it is undone, and no name of
    another module is given a stand-in of this world (ORCH-1438, C1-1).
    A module first imported while the patch stands binds the store's
    ``now`` as the patch leaves it, so the world imports one of its own —
    ``clock_copy`` — whose ``copied_now`` binding witnesses it."""
    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {"w1": [story_progress.STORY]})
    sbp.admit(root, story_progress.CYCLE, story_progress.STORY)
    sbp.wave_closed(root, "w1")
    older = _git(root, "rev-parse", "refs/heads/develop")
    _git(root, "-c", "user.email=t@example.invalid", "-c", "user.name=T",
         "commit", "-q", "--allow-empty", "-m", "one more on the branch")
    _git(root, "tag", "develop", older)
    # ORCH-1438: the world's clock stepped, one whole second per ``now``
    # call, so every stamp of a run — its start, its end, the stage entry
    # the review pass stores — falls inside that run's window and no
    # other's, and the walk's streak is no coin toss of the wall clock's
    # second (on the wall clock the whole loop could sit in one second,
    # every window holding the stage stamp, and blocked.verify never
    # opened; or open at 3 or at 4 as the seconds rolled). The base is the
    # real now, so the setup's own stamps stay before the loop's. One
    # binding feeds the stamps: the store's ``datetime`` global — the
    # module-level ``now`` and ``now_stamp`` of the runs, the locks, the
    # registers, the spikes are all the store's one ``now`` — so the name
    # of no other module holds this world's stand-in: one first imported in
    # the loop keeps the store's ``now`` itself and, with it, the wall
    # clock once the patch is undone (co-final-product-280-C1-1).
    import importlib.util
    import vsdd.state.store as store_module
    from datetime import datetime, timedelta, timezone
    from vsdd.state.unit_outcome import stuck_limit

    step = [datetime.now(timezone.utc)]

    class SteppedDatetime(datetime):
        """The real clock, one whole second on at every ``now`` call."""

        @classmethod
        def now(cls, tz=None):
            step[0] += timedelta(seconds=1)
            if tz is None:
                return step[0].replace(tzinfo=None)
            return step[0].astimezone(tz)

    monkeypatch.setattr(store_module, "datetime", SteppedDatetime)
    # co-final-product-280-C2-1: a copy that already holds another test's
    # stand-in (its module was first imported while that test's patch of
    # the store's ``now`` stood) would not step, and the streak came out
    # one run short: for the window such a copy holds the store's ``now``;
    # the undo puts back what stood there, that stand-in included.
    for (name, attribute), value in _clock_copies().items():
        if value is not store_module.now:
            monkeypatch.setattr(sys.modules[name], attribute,
                                store_module.now)
    helper = tmp_path / "walled_key_clock_copy.py"
    helper.write_text("from vsdd.state.store import now as copied_now\n",
                      encoding="utf-8")
    spec = importlib.util.spec_from_file_location(
        f"walled_key_clock_copy_{tmp_path.name}", helper)
    clock_copy = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(clock_copy)
    limit = stuck_limit(root)
    opened_at = limit + 1  # run 1 marks the stage; the next limit runs are the streak
    data: dict = {}
    for _n in range(1, opened_at + 1):
        run, data = _verify_close(root, monkeypatch, older)
        if run:
            _end_run(root, run)
        ids = [row.get("id") for row in data.get("decisions") or []]
        if any(str(one).startswith("blocked") for one in ids):
            break
    else:
        raise AssertionError(
            f"blocked.verify never opened in {opened_at} runs")
    assert _n == opened_at, (ids, limit)
    return {"root": root, "data": data, "clock_copy": clock_copy,
            "limit": limit, "opened_at": opened_at}


def test_the_verify_frame_prints_the_walled_key_alone(tmp_path, monkeypatch):
    """The verify frame through the real survey and checkpoint: the hold of a
    tag named as the branch, the walled finding in every run's review pass —
    when the stuck rule opens blocked.verify, its packet holds the walled key
    and neither the key, the title nor the path; the record and the
    checkpoint's answer hold neither."""
    world = _verify_frame_world(tmp_path, monkeypatch)
    root = world["root"]
    data = world["data"]
    packet = _blocked_packet(root, story_progress.CYCLE, "blocked.verify.md")
    _assert_walled_only(packet)
    record = _blocked_packet(root, story_progress.CYCLE, "blocked.verify.json")
    assert KEY not in record and "HS-005" not in record
    assert "quokka" not in record and PATH not in record, record
    answer = json.dumps(data, default=str)
    assert KEY not in answer and "HS-005" not in answer
    assert "quokka" not in answer and PATH not in answer, answer


def test_the_verify_world_leaves_the_wall_clock_standing(
        tmp_path, monkeypatch):
    """co-final-product-280-C1-1: the verify frame's stepped clock stands at
    its one source — the store's ``datetime`` global — and is undone there.
    The module the world imported while the patch stood (a first import
    inside the window, the shape that once bound the world's stand-in for
    good under the three-name patch) holds the store's ``now`` itself, and
    fifty stamps of it afterwards read the real wall clock; no ``now`` or
    ``now_stamp`` name of any vsdd module holds a stand-in of this file's
    worlds, and the module-level copies of the store's clock — the
    registers' ``now``, the spikes' ``now_stamp`` among them — are the
    store's ``now`` itself, or the stand-in another test had left there
    before this world, which stands as it stood (C2-1)."""
    before = _clock_copies()
    world = _verify_frame_world(tmp_path, monkeypatch)
    monkeypatch.undo()

    import sys
    import vsdd.state.registers as registers_module
    import vsdd.state.spikes as spikes_module
    import vsdd.state.store as store_module
    from datetime import datetime, timedelta, timezone

    copied = world["clock_copy"].copied_now
    assert copied is store_module.now, copied
    stamp = ""
    for _ in range(50):
        stamp = copied()
    seen = datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ").replace(
        tzinfo=timezone.utc)
    assert datetime.now(timezone.utc) - seen <= timedelta(seconds=2), stamp
    leaked = []
    for name, module in sorted(sys.modules.items()):
        if not name.startswith("vsdd.") or module is None:
            continue
        for attribute, value in vars(module).items():
            if (attribute in CLOCK_NAMES and callable(value)
                    and value is not before.get((name, attribute),
                                                store_module.now)):
                leaked.append(f"{name}.{attribute}")
            elif (attribute == "datetime" and isinstance(value, type)
                    and issubclass(value, datetime)
                    and value is not datetime):
                leaked.append(f"{name}.{attribute}")
    assert leaked == [], leaked
    assert registers_module.now is before.get(
        ("vsdd.state.registers", "now"), store_module.now), (
        registers_module.now)
    assert spikes_module.now_stamp is before.get(
        ("vsdd.state.spikes", "now_stamp"), store_module.now)
    # The second form: the list of names is the product's own. Every
    # module-level name of a loaded vsdd module that IS the store's
    # ``now`` goes by a name of CLOCK_NAMES (one module of each name is
    # loaded here: the registers, the spikes, the hooks' admissions).
    import vsdd.hooks.admissions  # noqa: F401
    named = {attribute for name, module in sorted(sys.modules.items())
             if name.startswith("vsdd.") and module is not None
             and name != store_module.__name__
             for attribute, value in list(vars(module).items())
             if value is store_module.now}
    assert named <= set(CLOCK_NAMES), (
        "a copy of the store's now under a name CLOCK_NAMES lacks", named)


def test_the_verify_world_steps_a_copy_that_holds_another_tests_stand_in(
        tmp_path, monkeypatch):
    """co-final-product-280-C2-1: a test that sets the store's ``now``
    leaves its stand-in for good in every module first imported while its
    patch stood (tests/unit/test_ci2_tests_round.py does). Behind such a
    test the verify world still opens blocked.verify at the rule's own
    count (the world asserts it), the test above finds nothing moved, and
    each copy holds that stand-in again: this file repairs nobody's leak
    and hides none. The stand-in is planted on EVERY copy the finder
    returns, the four that landed test leaves among them (the clone's and
    the sync's ``now``, the locks' and the runs' ``now_stamp``), so a walk
    that steps the first copy alone, or all but one, fails here."""
    import vsdd.state.clone  # noqa: F401
    import vsdd.state.locks  # noqa: F401
    import vsdd.state.runs  # noqa: F401
    import vsdd.state.sync  # noqa: F401

    def left_behind() -> str:
        return "2030-01-01T00:00:00Z"

    kept = _clock_copies()
    assert {("vsdd.state.clone", "now"), ("vsdd.state.sync", "now"),
            ("vsdd.state.locks", "now_stamp"),
            ("vsdd.state.runs", "now_stamp")} <= set(kept), sorted(kept)
    for name, attribute in kept:
        setattr(sys.modules[name], attribute, left_behind)
    try:
        test_the_verify_world_leaves_the_wall_clock_standing(
            tmp_path, monkeypatch)
        gone = [".".join(key) for key in kept
                if vars(sys.modules[key[0]])[key[1]] is not left_behind]
        assert gone == [], gone
    finally:
        monkeypatch.undo()  # first: an undo after this would plant again
        for (name, attribute), value in kept.items():
            setattr(sys.modules[name], attribute, value)


# ------------------------------- the feature, plan and wave frames' worlds ---

@pytest.mark.parametrize("workflow,subject,method", (
    ("feature", "", "review-specs"),
    ("plan", "", "review-stories"),
    ("wave", "w1", "review-wave"),
))
def test_feature_plan_wave_print_the_walled_key(tmp_path, workflow, subject,
                                                method):
    """The frames the builders reach no stuck unit of, through the packet's
    own line maker over the real store: a walled finding beside an unwalled
    one reads walled key first, the unwalled key in clear after it."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import runs, steps as steps_store
    from tests.unit.caller_markers import shipped

    root = spp.make(tmp_path)
    head = head_sha(root)
    record = runs.run_open(root, workflow=workflow, cycle=spp.CYCLE,
                           session="play", subject=subject)
    run_id = record.get("id") or record.get("run") or record.get("run_id")
    step = {
        "step": {"run": run_id, "name": "review-adversary-l1-p1",
                 "workflow": workflow, "subject": subject, "method": method,
                 "loop": 1, "pass": 1, "attempt": 1},
        "status": "done", "summary": "", "head": head, "artifacts": [],
        "gates": [],
        "data": {"reviewed_sha": head,
                 "findings": [walled_finding(), psu._finding("code:b")],
                 "claim_checks": [], "coverage": []},
    }
    steps_store.store_step(root, step, AGENT, head, origin=shipped())
    from vsdd.state import verdicts
    from vsdd.state.surveys import packet

    lines = packet._blocked_lines(root, run_id, {"reason": "stuck",
                                                 "detail": "no progress"})
    text = "\n".join(lines)
    assert f"- the last review pass left open: {verdicts.walled_key(KEY)}, code:b" \
        in text, text
    assert "quokka" not in text, text
