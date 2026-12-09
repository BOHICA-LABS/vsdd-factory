"""The close-out's last round on the decide command (ORCH-561, ORCH-562).

ORCH-561 is words, no change of the loop: the effect line of ``direct``
under ``blocked`` is one sentence true of a frame and of a story, measured
on the base before it was written — a frame runs again from its first stage
(the runs started before the answer lend the next survey nothing: the done
stages of :mod:`vsdd.state.surveys.done` cut at the revise stamp), a story
keeps every stage it has delivered (the story closure's stages stand; the
run that follows begins where they leave it, and the note is the run's
``guidance``, which the story script hands every task), and the passes
already used still count toward the cap (ORCH-206). The packet test below
holds the sentence; the stage frames' other packet lines read as on the
base.

ORCH-562 is the settle's gate on a waiver's words: ``waive`` names keys of
the unit's blocking findings and ``waive-coverage`` its uncovered items, of
the verdict the tool computes at the settle, and a word that names nothing
open is refused with the open words named, the decision left open and
nothing written. Every test here plays the real ``bin/vsdd decide`` on a
pseudo-terminal, as a person's terminal does."""

from __future__ import annotations

import json

from . import story_progress
from .test_flags_approve_decide import _run_bin
from .test_verdicts import FINDING, SUBJECT, _ready, _review_data, _store, _work_commit

#: The measured sentence, as the choice table carries it (ORCH-561): true of
#: the frame and of the story, and more than the base said for neither. Its
#: length is what the blocked packet's budget bears at the store's caps
#: (ORCH-1818's room, measured by bisection on the landed tests of
#: test_fix_blocked_step_opens); what the frame's first stage, the story's
#: kept stages and the cap's counting of passes hold stands on
#: topics/decisions.md, where a sentence has room.
DIRECT_EFFECT = (
    "runs the unit once more with your note in "
    "every task of the run that follows"
)

_PLAIN_KEY = "test:mod:addopts"
_WALLED_KEY = "scenario:one"


def _decide(root, *args):
    """One real ``vsdd decide --json ...`` on a pty: ``(code, reply, stderr)``."""
    proc = _run_bin(root, "decide", "--json", *args)
    reply = json.loads(proc.stdout) if proc.stdout.strip() else {}
    return proc.returncode, reply, proc.stderr


def _stopped_plain(tmp_path, *, findings=None):
    """The finding's own world with nothing uncovered: one blocking finding
    (or the keys given) and every item the pass owes checked. The premise is
    measured, not assumed: the test answers red when the verdict the tool
    computes does not hold the words open."""
    root, tree, _base, run = _ready(tmp_path)
    (tree / "src" / "module.py").parent.mkdir(parents=True, exist_ok=True)
    (tree / "src" / "module.py").write_text("def a():\n    return 1\n", encoding="utf-8")
    head = _work_commit(tree, "work")
    words = list(findings or [_PLAIN_KEY])
    _store(root, run, head,
           data=_review_data(head, findings=[dict(FINDING, key=one) for one in words]))

    from vsdd.state import verdicts

    verdict = verdicts.public_verdict(root, SUBJECT)
    blocking = [f["key"] for f in verdict["blocking"]]
    for word in words:
        assert word in blocking, (word, blocking)
    assert verdict["coverage_missing"] == [], blocking

    story_progress.decision_open(root, "finding", cycle="c-1")
    return root


def _stopped(tmp_path, *, holdout=True):
    """A story stopped at its review: one counted pass with a plain blocking
    finding and — under the holdout wall — a walled one, and the open
    ``finding.<s>`` decision the packet asked the person about. The premise
    is measured, not assumed: the test answers red when the verdict the tool
    computes does not hold the two words open."""
    root, tree, _base, run = _ready(tmp_path)
    # A second acceptance criterion the pass does not check: the verdict the
    # tool computes then holds an uncovered item, and its coverage key blocks.
    story_md = root / ".factory" / "stories" / "E-9" / f"{SUBJECT}.md"
    story_md.write_text(
        story_md.read_text(encoding="utf-8")
        + "\n### AC-2 (BC-1.00.001)\n\nThe sample also holds the second behaviour.\n",
        encoding="utf-8",
    )
    (tree / "src" / "module.py").parent.mkdir(parents=True, exist_ok=True)
    (tree / "src" / "module.py").write_text("def a():\n    return 1\n", encoding="utf-8")
    head = _work_commit(tree, "work")
    findings = [dict(FINDING, key=_PLAIN_KEY)]
    if holdout:
        hold = root / ".factory" / "holdout" / "scenarios"
        hold.mkdir(parents=True, exist_ok=True)
        (hold / "one.py").write_text("case one\n", encoding="utf-8")
        findings.append(
            dict(
                FINDING,
                key=_WALLED_KEY,
                location={"path": ".factory/holdout/scenarios/one.py",
                          "line_start": 1, "line_end": 2},
            )
        )
    _store(root, run, head, data=_review_data(head, findings=findings))

    from vsdd.state import verdicts

    blocking = [f["key"] for f in verdicts.public_verdict(root, SUBJECT)["blocking"]]
    assert _PLAIN_KEY in blocking, blocking
    if holdout:
        assert verdicts.walled_key(_WALLED_KEY) in blocking, blocking

    story_progress.decision_open(root, "finding", cycle="c-1")
    return root


# ----------------------------------------------------------------- ORCH-561


def test_blocked_direct_line_holds_both_truths():
    """The packet's ``direct`` line of a ``blocked`` decision is the one
    measured sentence — true of the frame and of the story — and the other
    lines of the stage frames' packets read as on the base."""
    from vsdd.state.packets import choices

    lines = choices("blocked", "blocked.S-9.01", "reviewer")
    assert f"  - {DIRECT_EFFECT}" in lines, lines
    assert ("  - runs the blocked step once more with your note as guidance "
            "and keeps every stage that is done") in lines
    assert "  - takes the unit out of the cycle" in lines


def test_blocked_direct_line_reads_through_the_story_packet(tmp_path):
    """A story's blocked decision packet — built through the packet builder
    the survey writes — carries the measured sentence under the verb."""
    from vsdd.state.packets import render

    root = _stopped(tmp_path, holdout=False)
    _summary, packet = render(
        "blocked",
        SUBJECT,
        {"id": f"blocked.{SUBJECT}", "reason": "reviewer",
         "summary": "a reviewer returned blocked",
         "detail": "the review verdict is blocked: reviewer"},
        root=root,
    )
    assert DIRECT_EFFECT in packet, packet[-800:]


# ----------------------------------------------------------------- ORCH-562


def test_waive_refuses_a_key_that_names_nothing_open(tmp_path):
    """A key the verdict does not hold is refused with the open keys named —
    a walled finding by its ``walled:<12 hex>`` word alone, never its text —
    and the decision stays open with nothing written."""
    root = _stopped(tmp_path)
    from vsdd.state import verdicts
    from vsdd.state.decisions import decision_read

    code, reply, err = _decide(root, "finding." + SUBJECT, "waive",
                               "key=test:no-such-key", "--", "not the one")
    assert code != 0, reply
    assert "[origin/" not in err, err
    message = reply.get("message", "")
    assert "waive names test:no-such-key, which is not open" in message, message
    assert "the open keys are" in message, message
    assert _PLAIN_KEY in message, message
    walled_word = verdicts.walled_key(_WALLED_KEY)
    assert walled_word in message, message
    assert _WALLED_KEY not in message, message
    record = decision_read(root, "finding." + SUBJECT)
    assert record["status"] == "open", record
    assert record["choice"] == "" and record["values"] == {}, record


def test_waive_takes_the_open_key_as_on_the_base(tmp_path):
    """The right key is taken as on the base: approved, the key stored."""
    root = _stopped(tmp_path)
    from vsdd.state.decisions import decision_read

    code, reply, err = _decide(root, "finding." + SUBJECT, "waive",
                               f"key={_PLAIN_KEY}", "--", "kept by hand")
    assert code == 0, (reply, err)
    record = decision_read(root, "finding." + SUBJECT)
    assert record["status"] == "approved", record
    assert record["choice"] == "waive", record
    assert record["values"] == {"key": _PLAIN_KEY}, record


def test_waive_refused_whole_when_one_key_is_not_open(tmp_path):
    """Several keys of which one is not open: refused whole, nothing
    written."""
    root = _stopped(tmp_path)
    from vsdd.state.decisions import decision_read

    code, reply, err = _decide(root, "finding." + SUBJECT, "waive",
                               f"key={_PLAIN_KEY}", "key=test:no-such-key",
                               "--", "one of two")
    assert code != 0, reply
    message = reply.get("message", "")
    assert "waive names test:no-such-key, which is not open" in message, message
    record = decision_read(root, "finding." + SUBJECT)
    assert record["status"] == "open", record
    assert record["choice"] == "" and record["values"] == {}, record


def test_waive_takes_a_walled_key_by_its_word(tmp_path):
    """A walled finding is waived by its ``walled:<12 hex>`` word, and the
    settlement stores the word (the waiver rule reads the word back)."""
    root = _stopped(tmp_path)
    from vsdd.state import verdicts
    from vsdd.state.decisions import decision_read

    walled_word = verdicts.walled_key(_WALLED_KEY)
    code, reply, err = _decide(root, "finding." + SUBJECT, "waive",
                               f"key={walled_word}", "--", "inside the wall")
    assert code == 0, (reply, err)
    record = decision_read(root, "finding." + SUBJECT)
    assert record["status"] == "approved", record
    assert record["values"] == {"key": walled_word}, record


def test_waive_coverage_refused_where_the_item_is_not_uncovered(tmp_path):
    """A coverage waiver of an item the verdict does not miss is refused with
    the uncovered items named; the decision stays open."""
    root = _stopped(tmp_path)
    from vsdd.state.decisions import decision_read

    code, reply, err = _decide(root, "finding." + SUBJECT, "waive-coverage",
                               "item=AC-99", "--", "covered by hand")
    assert code != 0, reply
    message = reply.get("message", "")
    assert "waive-coverage names AC-99, which is not open" in message, message
    assert "the uncovered items are" in message, message
    assert "the uncovered items are AC-2" in message, message
    record = decision_read(root, "finding." + SUBJECT)
    assert record["status"] == "open", record
    assert record["choice"] == "" and record["values"] == {}, record


def test_waive_coverage_refused_when_nothing_is_uncovered(tmp_path):
    """The finding's own second play (ORCH-562): one blocking finding and
    nothing uncovered — a ``waive-coverage`` names nothing open and is
    refused with 'the uncovered items are none', the decision left open and
    nothing written."""
    root = _stopped_plain(tmp_path)
    from vsdd.state.decisions import decision_read

    code, reply, err = _decide(root, "finding." + SUBJECT, "waive-coverage",
                               "item=AC-1", "--", "covered by hand")
    assert code != 0, reply
    message = reply.get("message", "")
    assert "waive-coverage names AC-1, which is not open" in message, message
    assert "the uncovered items are none" in message, message
    record = decision_read(root, "finding." + SUBJECT)
    assert record["status"] == "open", record
    assert record["choice"] == "" and record["values"] == {}, record


def test_waive_takes_the_open_key_when_nothing_is_uncovered(tmp_path):
    """The bound, the taking side: in the same world the open key itself is
    still taken as on the base — only a word that names nothing open moves."""
    root = _stopped_plain(tmp_path)
    from vsdd.state.decisions import decision_read

    code, reply, err = _decide(root, "finding." + SUBJECT, "waive",
                               f"key={_PLAIN_KEY}", "--", "kept by hand")
    assert code == 0, (reply, err)
    record = decision_read(root, "finding." + SUBJECT)
    assert record["status"] == "approved", record
    assert record["values"] == {"key": _PLAIN_KEY}, record


def test_frame_finding_waive_is_judged_at_the_frame(tmp_path, monkeypatch):
    """A judged frame's finding decision is judged by the frame's own
    verdict: at the cap, a key the frame does not hold is refused naming the
    frame's open keys — the specification loop's own, the one loop whose
    waivers the decision's own are (co-final-product-161-C2-1) — and a key
    the frame holds is taken as on the base."""
    from .test_fix_spec_close_packet import (
        CLAIM, ITER, _capped, _finding, _spec_world, spp,
    )
    from vsdd.state import verdicts
    from vsdd.state.decisions import decision_open, decision_read

    scenario = "scenario:expires-early"

    def open_finding(root, _run_id):
        decision_open(root, cycle=spp.CYCLE, kind="finding", subject="spec",
                      packet="# the specification review's findings")

    root, _code, data = _spec_world(
        tmp_path, monkeypatch,
        _capped(_finding(ITER, "the iteration contradicts itself"),
                _finding(CLAIM, "the claim is not fixed")),
        scenarios=_capped(_finding(scenario, "the scenario expires early")),
        before_checkpoint=open_finding)
    assert data["ok"] is True, data
    walled_word = verdicts.walled_key(scenario)

    code, reply, err = _decide(root, "finding.spec", "waive",
                               "key=spec:no-such-key", "--", "not the one")
    assert code != 0, reply
    message = reply.get("message", "")
    assert "waive names spec:no-such-key, which is not open" in message, message
    assert "the open keys are" in message, message
    for open_key in (ITER, CLAIM):
        assert open_key in message, message
    assert scenario not in message, message
    assert walled_word not in message, message
    record = decision_read(root, "finding.spec")
    assert record["status"] == "open", record
    assert record["choice"] == "" and record["values"] == {}, record

    code, reply, err = _decide(root, "finding.spec", "waive",
                               f"key={ITER}", "--", "kept by hand")
    assert code == 0, (reply, err)
    record = decision_read(root, "finding.spec")
    assert record["status"] == "approved", record
    assert record["values"] == {"key": ITER}, record


def test_refusal_names_the_first_eight_and_counts_the_rest(tmp_path):
    """The bound of the open list: nine open keys, the refusal names the
    first eight and counts the rest — '— and 1 more' — and the ninth key
    stands nowhere in the message."""
    keys = [f"test:key-{one}" for one in range(1, 10)]
    root = _stopped_plain(tmp_path, findings=keys)
    from vsdd.state.decisions import decision_read

    code, reply, err = _decide(root, "finding." + SUBJECT, "waive",
                               "key=test:no-such-key", "--", "not the one")
    assert code != 0, reply
    message = reply.get("message", "")
    for shown in keys[:8]:
        assert shown in message, message
    assert "— and 1 more" in message, message
    assert keys[8] not in message, message
    record = decision_read(root, "finding." + SUBJECT)
    assert record["status"] == "open", record
    assert record["choice"] == "" and record["values"] == {}, record


# ------------------------------------------------- the second pass (r2)


_MEMBER_KEY = "test:member-blocks"
_ADVISORY_KEY = "adv:one"


def _reviewed(tmp_path, findings, *, passes=1, open_decision=True):
    """A story whose review stored ``findings`` over ``passes`` passes, with
    the open ``finding.<s>`` decision: ``(root, run id)``. The premise is
    measured, not assumed: the caller asserts the verdict it needs."""
    root, tree, _base, run = _ready(tmp_path)
    (tree / "src" / "module.py").parent.mkdir(parents=True, exist_ok=True)
    (tree / "src" / "module.py").write_text("def a():\n    return 1\n", encoding="utf-8")
    head = _work_commit(tree, "work")
    for number in range(1, passes + 1):
        _store(root, run, head, name=f"review-a-l1-p{number}", pass_=number,
               data=_review_data(head, findings=findings))
    if open_decision:
        story_progress.decision_open(root, "finding", cycle="c-1")
    return root, run


def test_frame_open_words_are_the_decision_s_own_loops(tmp_path, monkeypatch):
    """co-final-product-161-C2-1: a word is open for a decision only where a
    waiver settled on that decision acts on the loop that holds it. The
    fixed scenario loop is read with the waivers ``finding.scenarios``
    carries, so a waive of the scenario reviewer's walled word on
    ``finding.spec`` is refused with the decision open and nothing written,
    and on ``finding.scenarios`` — the decision whose waivers that loop
    reads — the word is open: a stray key is refused there with the walled
    word named (the raw key and its text stand nowhere in the answer, and
    the decision is left open with nothing written), and the walled word's
    waive is taken and acts — the frame's review state carries one blocking
    finding less."""
    from .test_fix_spec_close_packet import (
        CLAIM, ITER, _capped, _finding, _spec_world, spp,
    )
    from vsdd.state import verdicts
    from vsdd.state.decisions import (_cap_review_state, decision_open,
                                      decision_read)

    scenario = "scenario:expires-early"

    def open_finding(root, _run_id):
        decision_open(root, cycle=spp.CYCLE, kind="finding", subject="spec",
                      packet="# the specification review's findings")
        decision_open(root, cycle=spp.CYCLE, kind="finding", subject="scenarios",
                      packet="# the scenario review's findings")

    root, _code, data = _spec_world(
        tmp_path, monkeypatch,
        _capped(_finding(ITER, "the iteration contradicts itself"),
                _finding(CLAIM, "the claim is not fixed")),
        scenarios=_capped(_finding(scenario, "the scenario expires early")),
        before_checkpoint=open_finding)
    assert data["ok"] is True, data
    walled_word = verdicts.walled_key(scenario)

    code, reply, err = _decide(root, "finding.spec", "waive",
                               f"key={walled_word}", "--", "not my decision's")
    assert code != 0, reply
    message = reply.get("message", "")
    assert "the open keys are" in message, message
    listed = message.split("the open keys are ", 1)[1]
    for open_key in (ITER, CLAIM):
        assert open_key in listed, message
    assert scenario not in listed, message
    assert walled_word not in listed, message
    record = decision_read(root, "finding.spec")
    assert record["status"] == "open", record
    assert record["choice"] == "" and record["values"] == {}, record

    code, reply, err = _decide(root, "finding.scenarios", "waive",
                               "key=stray:word", "--", "not the scenario's")
    assert code != 0, reply
    message = reply.get("message", "")
    assert "the open keys are " + walled_word in message, message
    assert scenario not in message, message
    assert "the scenario expires early" not in message, message
    record = decision_read(root, "finding.scenarios")
    assert record["status"] == "open", record
    assert record["choice"] == "" and record["values"] == {}, record

    cap_before = _cap_review_state(root, "spec")
    assert cap_before == (True, 3, True), cap_before

    code, reply, err = _decide(root, "finding.scenarios", "waive",
                               f"key={walled_word}", "--", "the scenario's own")
    assert code == 0, (reply, err)
    record = decision_read(root, "finding.scenarios")
    assert record["status"] == "approved", record
    assert record["values"] == {"key": walled_word}, record
    assert _cap_review_state(root, "spec") == (True, cap_before[1] - 1, True)
    scenario_verdict = verdicts.verdict(root, "scenarios", workflow="spec",
                                        waivers_from="")
    blocking = [one.get("key", "")
                for one in scenario_verdict.get("blocking") or []]
    assert walled_word not in blocking, blocking


def test_a_member_s_finding_is_judged_by_the_member_s_own_run(tmp_path):
    """co-final-product-161-C2-2, the member's own run at a hub (ORCH-903):
    the member's blocking key arrives through the member's own-run loop and
    not through the story row, so a stray key is refused naming the member's
    open key, the open key is taken and the member's verdict converges —
    and a member with nothing open has a waive of any word taken."""
    from .test_co_final_product_209_round import _hub, _open_member, _store_record
    from tests.unit.hub_project import caller as hub_caller
    from vsdd.state import verdicts
    from vsdd.state.decisions import decision_open, decision_read

    hub = _hub(tmp_path, "hub")
    key = hub_caller(hub, session="cfp161-r2-member")
    run, head = _open_member(tmp_path, hub, key, "api")
    _store_record(hub, run, head, "review-adversary-l1-p1", "api",
                  "vsdd-factory:adversary", method="review-specs",
                  data={"reviewed_sha": head,
                        "findings": [dict(FINDING, key=_MEMBER_KEY)],
                        "claim_checks": [], "coverage": []},
                  extra={"loop": 1, "pass": 1})
    blocking = [one["key"]
                for one in verdicts.public_verdict(hub, "api", workflow="ingest")
                .get("blocking", [])]
    assert _MEMBER_KEY in blocking, blocking
    assert verdicts.public_verdict(hub, "api").get("blocking", []) == [], blocking
    decision_open(hub, cycle="_standing", kind="finding", subject="api",
                  packet="# the member's findings")

    code, reply, err = _decide(hub, "finding.api", "waive",
                               "key=stray:word", "--", "not the one")
    assert code != 0, reply
    message = reply.get("message", "")
    assert "waive names stray:word, which is not open" in message, message
    assert "the open keys are" in message, message
    assert _MEMBER_KEY in message, message

    code, reply, err = _decide(hub, "finding.api", "waive",
                               f"key={_MEMBER_KEY}", "--", "kept by hand")
    assert code == 0, (reply, err)
    record = decision_read(hub, "finding.api")
    assert record["status"] == "approved", record
    assert record["values"] == {"key": _MEMBER_KEY}, record
    after = [one["key"]
             for one in verdicts.public_verdict(hub, "api", workflow="ingest")
             .get("blocking", [])]
    assert after == [], after
    assert _MEMBER_KEY in verdicts.waivers(hub, "api"), verdicts.waivers(hub, "api")

    run_web, head_web = _open_member(tmp_path, hub, key, "web")
    assert run_web and head_web
    decision_open(hub, cycle="_standing", kind="finding", subject="web",
                  packet="# the other member's findings")
    code, reply, err = _decide(hub, "finding.web", "waive",
                               "key=free:word", "--", "nothing open there")
    assert code == 0, (reply, err)
    record = decision_read(hub, "finding.web")
    assert record["status"] == "approved", record
    assert record["values"] == {"key": "free:word"}, record


def test_waive_coverage_takes_an_uncovered_item(tmp_path):
    """co-final-product-161-C2-2: a ``waive-coverage`` of an item the verdict
    really misses is taken beside a blocking finding — the item leaves
    ``coverage_missing`` and its coverage key leaves the blocking list."""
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
    assert record["values"] == {"item": "AC-2"}, record
    after = verdicts.public_verdict(root, SUBJECT)
    assert "AC-2" not in after["coverage_missing"], after["coverage_missing"]
    keys = [one["key"] for one in after["blocking"]]
    assert "coverage:S-9.01:AC-2" not in keys, keys


def test_waive_refuses_a_key_in_another_case(tmp_path):
    """ORCH-1816, cell F:upper-case: the open keys are matched as they
    stand — a key that differs only in its case is refused, with the open
    keys named in their own spelling."""
    root = _stopped_plain(tmp_path)
    from vsdd.state.decisions import decision_read

    code, reply, err = _decide(root, "finding." + SUBJECT, "waive",
                               "key=TEST:MOD:ADDOPTS", "--", "wrong case")
    assert code != 0, reply
    message = reply.get("message", "")
    assert "waive names TEST:MOD:ADDOPTS, which is not open" in message, message
    assert "the open keys are test:mod:addopts" in message, message
    record = decision_read(root, "finding." + SUBJECT)
    assert record["status"] == "open", record
    assert record["choice"] == "" and record["values"] == {}, record


def test_waive_refuses_an_advisory_key_beside_a_blocking_finding(tmp_path):
    """ORCH-1816, cell F:advisory-key-beside-blocking: an advisory finding's
    key is not an open word while a blocking finding stands — its waive is
    refused with the open keys named."""
    from vsdd.state import verdicts
    from vsdd.state.decisions import decision_read

    root, _run = _reviewed(tmp_path, [dict(FINDING, key=_PLAIN_KEY),
                                      dict(FINDING, key=_ADVISORY_KEY,
                                           severity="low")])
    verdict = verdicts.public_verdict(root, SUBJECT)
    assert [one["key"] for one in verdict["blocking"]] == [_PLAIN_KEY], verdict
    assert [one["key"] for one in verdict["advisory"]] == [_ADVISORY_KEY], verdict

    code, reply, err = _decide(root, "finding." + SUBJECT, "waive",
                               f"key={_ADVISORY_KEY}", "--", "not blocking")
    assert code != 0, reply
    message = reply.get("message", "")
    assert f"waive names {_ADVISORY_KEY}, which is not open" in message, message
    assert "the open keys are test:mod:addopts" in message, message
    record = decision_read(root, "finding." + SUBJECT)
    assert record["status"] == "open", record
    assert record["choice"] == "" and record["values"] == {}, record


def test_waive_answer_while_the_review_record_does_not_parse(tmp_path):
    """ORCH-1814, as built: where a stored review record does not parse, a
    waive is refused with the store's ``corrupt`` sentence that names the
    record's file, the decision left open and its record byte for byte —
    while ``direct`` and ``descope`` on the same decision are taken."""
    import hashlib

    from vsdd.state.decisions import _decision_path, decision_read

    root, run = _reviewed(tmp_path, [dict(FINDING, key=_PLAIN_KEY)])
    record_file = (root / ".factory" / "local" / "runs" / run / "steps"
                   / "story" / SUBJECT / "review-a-l1-p1.1.json")
    record_file.write_text("this is no json {{{", encoding="utf-8")
    path = _decision_path(root, "c-1", "finding." + SUBJECT)
    before = hashlib.sha256(path.read_bytes()).hexdigest()

    code, reply, err = _decide(root, "finding." + SUBJECT, "waive",
                               f"key={_PLAIN_KEY}", "--", "kept by hand")
    assert code != 0, reply
    assert reply.get("error") == "corrupt", reply
    assert record_file.name in reply.get("message", ""), reply
    record = decision_read(root, "finding." + SUBJECT)
    assert record["status"] == "open", record
    assert record["choice"] == "" and record["values"] == {}, record
    assert hashlib.sha256(path.read_bytes()).hexdigest() == before

    code, reply, err = _decide(root, "finding." + SUBJECT, "direct",
                               "--", "redo it")
    assert code == 0, (reply, err)
    record = decision_read(root, "finding." + SUBJECT)
    assert record["status"] == "revise" and record["choice"] == "direct", record

    root, run = _reviewed(tmp_path / "descope", [dict(FINDING, key=_PLAIN_KEY)])
    record_file = (root / ".factory" / "local" / "runs" / run / "steps"
                   / "story" / SUBJECT / "review-a-l1-p1.1.json")
    record_file.write_text("this is no json {{{", encoding="utf-8")
    code, reply, err = _decide(root, "finding." + SUBJECT, "descope")
    assert code == 0, (reply, err)
    record = decision_read(root, "finding." + SUBJECT)
    assert record["status"] == "rejected" and record["choice"] == "descope", record


def test_waive_taken_where_nothing_is_open(tmp_path):
    """ORCH-1815, as built: where nothing stands open behind the decision —
    the review converged, an advisory finding alone, or no review record
    stored at all — a waive is taken as on the base and waives nothing."""
    from vsdd.state import steps, verdicts
    from vsdd.state.decisions import decision_read

    root, _run = _reviewed(tmp_path, [], passes=2)
    verdict = verdicts.public_verdict(root, SUBJECT)
    assert verdict["outcome"] == "converged", verdict
    assert verdict["blocking"] == [] and verdict["coverage_missing"] == [], verdict
    code, reply, err = _decide(root, "finding." + SUBJECT, "waive",
                               "key=free:word", "--", "nothing open")
    assert code == 0, (reply, err)
    record = decision_read(root, "finding." + SUBJECT)
    assert record["status"] == "approved", record
    assert record["values"] == {"key": "free:word"}, record
    assert "free:word" in verdicts.waivers(root, SUBJECT), verdicts.waivers(root, SUBJECT)

    root, _run = _reviewed(tmp_path / "coverage", [], passes=2)
    code, reply, err = _decide(root, "finding." + SUBJECT, "waive-coverage",
                               "item=AC-1", "--", "nothing uncovered")
    assert code == 0, (reply, err)
    record = decision_read(root, "finding." + SUBJECT)
    assert record["status"] == "approved", record
    assert record["values"] == {"item": "AC-1"}, record

    root, _run = _reviewed(tmp_path / "advisory",
                           [dict(FINDING, key=_ADVISORY_KEY, severity="low")])
    verdict = verdicts.public_verdict(root, SUBJECT)
    assert verdict["blocking"] == [], verdict
    assert [one["key"] for one in verdict["advisory"]] == [_ADVISORY_KEY], verdict
    code, reply, err = _decide(root, "finding." + SUBJECT, "waive",
                               f"key={_ADVISORY_KEY}", "--", "not blocking")
    assert code == 0, (reply, err)
    record = decision_read(root, "finding." + SUBJECT)
    assert record["status"] == "approved", record

    # No review record stored at all: the story's steps stand empty and the
    # verdict the tool computes has failed for want of a review. The premise
    # is measured, so the world is what its name says (ORCH-1815).
    root, _tree, _base, _run = _ready(tmp_path / "no-review")
    assert steps.steps_list(root, workflow="story", subject=SUBJECT) == []
    no_review = verdicts.public_verdict(root, SUBJECT)
    assert no_review["outcome"] == "failed", no_review
    story_progress.decision_open(root, "finding", cycle="c-1")
    code, reply, err = _decide(root, "finding." + SUBJECT, "waive",
                               "key=free:word", "--", "nothing stored")
    assert code == 0, (reply, err)
    record = decision_read(root, "finding." + SUBJECT)
    assert record["status"] == "approved" and record["choice"] == "waive", record
    assert "free:word" in verdicts.waivers(root, SUBJECT), verdicts.waivers(root, SUBJECT)

    root, _tree, _base, _run = _ready(tmp_path / "no-review-coverage")
    assert steps.steps_list(root, workflow="story", subject=SUBJECT) == []
    story_progress.decision_open(root, "finding", cycle="c-1")
    code, reply, err = _decide(root, "finding." + SUBJECT, "waive-coverage",
                               "item=AC-1", "--", "nothing stored")
    assert code == 0, (reply, err)
    record = decision_read(root, "finding." + SUBJECT)
    assert record["status"] == "approved", record
    assert record["choice"] == "waive-coverage", record
    assert record["values"] == {"item": "AC-1"}, record
