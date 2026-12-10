"""The round co-final-product-250: ORCH-660 part (4), the stuck packet of a
verify unit.

Played through the real ``vsdd survey verify`` and ``vsdd checkpoint
verify`` of the dispatcher (2026-12-08, on the base 33354c05): the
``blocked.verify`` packet is built by ``state/surveys/packet.py``
(``open_unit_decision`` → ``_blocked_lines`` → ``_stuck_lines``; measured
with an instrumented play — ``vsdd.state.packets.render`` never runs for
it), and on the base it names the cap and the last pass's keys alone: not
whether the unit is closed, not the cycle's release decision and how it
reads, an advisory finding among the "left open", and no hold line of the
close that held. ORCH-660 part (4) asks the packet to say those.

This round's product piece is the reader the packet's lines come from,
``vsdd.state.packets.verify_stuck_lines`` — the facts read in
``state/packets.py`` through the store's own readers, as the round's
ruling holds. The one wiring line that prints them in the frame packet's
body belongs to ``state/surveys/packet.py`` (co-final-product-326's file)
and is named in the round's return.

The bound, played and asserted: the packet's choice lines are the base's
(R2 — each names verify again or takes the unit out), the stuck packet of
a story keeps its base lines, and the played ``blocked.verify`` packet of
both worlds carries the base's own lines; the facts ride the holder's
wiring line, and no packet says less than the base's. No session is
started here.
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.unit import survey_build_project as sbp
from tests.unit import test_fix_release_decision_ref as ref_round
from tests.unit import verdicts_rest_fixtures as support
from tests.unit.test_co_final_product_105_round import (
    _packet,
    _stages_done,
    _stand_findings,
    _world,
)
from tests.unit.test_fix_release_decision_ref import (
    CYCLE,
    _checkpoint,
    _prepare,
)
from tests.unit.test_fix_stuck_packet_wall import KEY, walled_finding
from tests.unit.test_packet_sections_units import _finding as _ps_finding

STORY_105 = "S-1.01"
_AGENT = "vsdd-factory:adversary"
_STUCK_DETAIL = {"reason": "stuck", "detail": "no progress"}


class MP:
    """The three-argument setattr form of pytest's monkeypatch, by hand,
    for the plays that run outside one pytest test's monkeypatch argument."""

    def __init__(self):
        self._undo = []

    def setattr(self, *a, **k):
        target, name, value = a[0], a[1], a[2]
        self._undo.append((target, name, getattr(target, name, None)))
        setattr(target, name, value)

    def undo(self):
        for target, name, value in reversed(self._undo):
            if value is None:
                if hasattr(target, name):
                    delattr(target, name)
            else:
                setattr(target, name, value)
        self._undo = []


def _hand_commit(root, message: str) -> str:
    """One empty commit on the world's checked-out integration branch, the
    person's own hand in the play: the world's repo, no session."""
    done = subprocess.run(
        ["git", "-C", str(root), "-c", "user.email=t@example.invalid",
         "-c", "user.name=T", "commit", "--allow-empty", "-q", "-m", message],
        check=True, capture_output=True, text=True,
    )
    return done.stdout.strip()


def _hand_head(root) -> str:
    branch = ref_round._integration(root)
    return subprocess.run(
        ["git", "-C", str(root), "rev-parse", branch],
        check=True, capture_output=True, text=True,
    ).stdout.strip()


def _verify_run(root, session: str, stories=("S-1.01",)) -> str:
    """One verify run opened the way the landed 105 test opens it: the run
    record directly (the survey's front door is another round's refusal)."""
    from vsdd.state.runs import run_open

    return run_open(root, workflow="verify", cycle=CYCLE_OF_IN(root),
                    session=session, stories=list(stories))["id"]


def CYCLE_OF_IN(root) -> str:
    from vsdd.state.cycles import cycles_open

    return str(cycles_open(root)[0]["id"])


def _runless_rounds_until_packet(root, cid: str, count: int) -> str:
    """Play up to ``count`` verify survey/checkpoint rounds that add no
    stage and open no decision, and return the stuck packet's text once
    ``blocked.verify`` stands ("" while it does not)."""
    text = ""
    for n in range(count):
        run = _verify_run(root, f"sess-250-{cid}-{n}")
        code, closed, cerr = _checkpoint(root, run)
        assert code == 0, (closed, cerr)
        text = _packet(root, cid, "blocked.verify")
        if text:
            break
    return text


# ------------------------------------------------- the closed unit (stale) ---


def test_the_closed_verify_units_facts_are_readable_for_the_packet(tmp_path):
    """A verify close that succeeded, the integration branch advanced after
    it, and runless runs: the unit is closed with the release decision open
    at the older commit (stale, since the branch moved), the last close
    held nothing, and the reader answers the packet's facts. Red on the
    base: the reader did not exist."""
    root, cid = _world(tmp_path, "trivial", name="world-250-stale")
    mp = MP()
    try:
        sbp.gr_stand_in(mp)
        _stand_findings(mp, [])
        _stages_done(root, cid)
        head = _hand_head(root)
        run1 = _verify_run(root, "sess-250-a-0")
        code, closed1, cerr = _checkpoint(root, run1)
        assert code == 0, (closed1, cerr)
        # the close succeeded: the closure is closed and the decision opened
        from vsdd.state.decisions import decision_status

        from vsdd.state.cycles import closure_read

        closure = closure_read(root, cid, "verify", "") or {}
        assert closure.get("state", "") == "closed", closure
        assert decision_status(root, f"release@{cid}") == "open"
        # the branch moves after the close: the decision reads stale
        _hand_commit(root, "one more on the branch after the close")
        newer = _hand_head(root)
        assert decision_status(root, f"release@{cid}") == "stale"

        text = _runless_rounds_until_packet(root, cid, 3)
        assert text, "the stuck rule did not open blocked.verify"
        # the played packet's own base lines stand (the wiring adds behind
        # the cap line; nothing of the base is lost)
        assert "- the kind is stuck" in text, text
        # ORCH-660 part (4), the wiring: the packet a person reads carries
        # the reader's lines — closed with its stamp, the stale decision
        # with its three facts (the ref, the commit it names now, the
        # digest the decision is for)
        closed_at = (closure_read(root, cid, "verify", "") or {}).get("closed", "")
        assert f"The verify unit is closed ({closed_at})." in text, text
        assert (
            "The cycle's release decision release reads stale "
            f"(refs/heads/develop names {newer[:12]}, the decision is for "
            f"{head[:12]})."
        ) in text, text
        # each reader line is a line of the body's list, not a lazy
        # continuation of the bullet beside it (ORCH-660 part (4) (a)):
        # the packet's lines carry the "- " form
        packet_lines = text.splitlines()
        assert f"- The verify unit is closed ({closed_at})." in packet_lines, text
        assert (
            "- The cycle's release decision release reads stale "
            f"(refs/heads/develop names {newer[:12]}, the decision is for "
            f"{head[:12]})."
        ) in packet_lines, text

        from vsdd.state.packets import verify_stuck_lines

        lines = verify_stuck_lines(root, cid, "")
        assert f"The verify unit is closed ({closed_at})." in lines, lines
        assert [
            line for line in lines if line.startswith("The cycle's release decision")
        ] == [
            "The cycle's release decision release reads stale "
            f"(refs/heads/develop names {newer[:12]}, the decision is for "
            f"{head[:12]})."
        ], lines
        # the last close succeeded, so it held nothing
        assert not [
            line for line in lines
            if line.startswith("the release decision is not opened")
        ], lines
    finally:
        mp.undo()


def test_the_played_held_close_carries_its_lines_in_the_reader(tmp_path, monkeypatch):
    """Local delivery with the integration branch's name held by a tag at
    an older commit: the close holds with the binding line word for word,
    opens no decision, and the stuck rule opens ``blocked.verify`` after
    two such runs. The reader carries the hold line and the not-closed
    fact. Red on the base: the reader did not exist."""
    root = _prepare(tmp_path, monkeypatch)
    older = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "refs/heads/develop"],
        check=True, capture_output=True, text=True,
    ).stdout.strip()
    ref_round._git(root, "-c", "user.email=t@example.invalid",
                   "-c", "user.name=T",
                   "commit", "-q", "--allow-empty",
                   "-m", "one more on the branch")
    newer = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "refs/heads/develop"],
        check=True, capture_output=True, text=True,
    ).stdout.strip()
    ref_round._git(root, "tag", "develop", older)
    line = (f"the release decision is not opened: refs/heads/develop names "
            f"{newer[:12]}, the cycle was verified at {older[:12]}")
    from vsdd.state.runs import run_open

    text = ""
    for attempt in (1, 2, 3, 4):
        # Bare runless rounds — the close holds at the slip before its
        # standing is read, so no review pass is stored: a stored step
        # would be the progress the stuck rule counts away (measured on
        # this base: with a pass stored each attempt the streak never
        # grows and the packet never opens).
        run = str(run_open(root, workflow="verify", cycle=CYCLE,
                           session=f"sess-250-held-{attempt}",
                           stories=[])["id"])
        code, data, cerr = _checkpoint(root, run)
        if not _packet(root, CYCLE, "blocked.verify"):
            assert code == 1, (data, cerr)
            assert data["error"] == line, (data, line)
        text = _packet(root, CYCLE, "blocked.verify")
        if text:
            break
    assert text, "the stuck rule did not open blocked.verify after the held closes"
    assert "- the kind is stuck" in text, text
    # ORCH-660 part (4), the wiring: the packet a person reads says that the
    # unit is not closed and carries the close's binding line word for word
    assert "The verify unit is not closed." in text, text
    assert line in text, (text, line)
    # each reader line is a line of the body's list (ORCH-660 part (4) (a))
    assert "- The verify unit is not closed." in text.splitlines(), text
    assert f"- {line}" in text.splitlines(), (text, line)

    from vsdd.state.packets import verify_stuck_lines
    from vsdd.state.surveys import verify as verify_frame

    lines = verify_stuck_lines(root, CYCLE, "")
    assert "The verify unit is not closed." in lines, lines
    assert line in lines, (lines, line)
    assert any(
        line.startswith("The cycle's release decision release reads ")
        or line == "The cycle opens no release decision."
        for line in lines
    ), lines
    # the hold lines are the close's hold lines, exactly: the close returned
    # at the binding slip, and the checkpoint's error line above is the slip
    # alone — so the reader's hold lines equal it, no verdict line beside it
    # (co-final-product-250-C1-1: the close's own rule, asked once)
    assert verify_frame.hold_lines(root, CYCLE, "") == [line], (lines, line)


def test_the_trivial_routes_hold_names_the_gate_standing(tmp_path, monkeypatch):
    """On a route whose required steps are empty the close holds on the
    release gate's standing and never reads a verdict (verify.py's
    ``close_rule``, the ``not steps`` branch): the reader says the standing
    line — the close's words — and no verdict line. Red on the round's
    first pass: the reader read the verdict on every route."""
    root = _prepare(tmp_path, monkeypatch)
    from vsdd.state.packets import verify_stuck_lines
    from vsdd.state.surveys import verify as verify_frame

    monkeypatch.setattr(verify_frame, "_route_of",
                        lambda *a, **k: "trivial")
    monkeypatch.setattr(
        verify_frame, "_standing",
        lambda *a, **k: {"ok": False, "error": "the gate is not built"})
    lines = verify_stuck_lines(root, CYCLE, "")
    holds = [x for x in lines
             if x.startswith(("the release gate", "the review verdict"))]
    assert holds == [
        "the release gate does not stand: the gate is not built"], (lines, holds)


def test_a_target_fault_names_the_close_words(tmp_path, monkeypatch):
    """A target commit that cannot be read: the close holds ``the target
    commit cannot be read: <fault>`` and returns (verify.py's
    ``close_rule``) — the reader says the same line, where the first pass's
    bare handler answered nothing (co-final-product-250-C1-1 (3))."""
    root = _prepare(tmp_path, monkeypatch)
    from vsdd.state.packets import verify_stuck_lines
    from vsdd.state.surveys import verify as verify_frame

    def broken_target(the_root, cycle):
        raise OSError("the commit is gone")

    monkeypatch.setattr(verify_frame, "_target", broken_target)
    lines = verify_stuck_lines(root, CYCLE, "")
    assert ("the target commit cannot be read: the commit is gone") in lines, lines
    assert not any(
        line.startswith("the review verdict") for line in lines), lines


def _pass_world_lines(tmp_path, monkeypatch, findings, *, rounds):
    """A verify run on the prepared world, a pass of ``findings`` stored
    through the real ``store_step`` (the fixture's own data shape), the
    gate's round measured where ``rounds`` says so, the checkpoint run: the
    packet's own body lines for the stuck detail, as text. The builder
    behind blocked.verify.md is the packet's own (``_blocked_lines``), the
    text the stuck packet is built from."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state.runs import run_open
    from vsdd.state.surveys import packet as packet_module

    root = _prepare(tmp_path, monkeypatch)
    head = head_sha(root)
    run = str(run_open(root, workflow="verify", cycle=CYCLE, session="sess",
                       stories=[])["id"])
    if rounds:
        support.use_rounds(monkeypatch, [ref_round._round(run, head)],
                           workflow="release")
    support.store_pass(root, run, head, "", workflow="verify",
                       method="review-system", agent_type=_AGENT, pass_=1,
                       name="review-adversary-l1-p1", findings=findings)
    _checkpoint(root, run)
    text = "\n".join(packet_module._blocked_lines(root, run,
                                                  dict(_STUCK_DETAIL), CYCLE))
    return root, run, text


def test_an_advisory_finding_is_not_left_open_in_the_packets_line(
        tmp_path, monkeypatch):
    """ORCH-2004, world (i): one low finding, the gate's round measured —
    the packet's line answers none, the advisory key is not 'left open'."""
    _root, _run, text = _pass_world_lines(
        tmp_path, monkeypatch, [_ps_finding("adv:one")], rounds=True)
    assert "- the last review pass left open: none" in text, text


def test_ten_blocking_and_one_low_capped_like_the_packets_own_line(
        tmp_path, monkeypatch):
    """ORCH-2004, world (ii): ten high findings and one low, the round
    measured — the ten, the first eight and the count of the rest."""
    findings = [dict(_ps_finding(f"blk:{n:02d}"), severity="high")
                for n in range(10)]
    findings.append(_ps_finding("adv:one"))
    _root, _run, text = _pass_world_lines(tmp_path, monkeypatch, findings,
                                          rounds=True)
    wanted = ("- the last review pass left open: "
              + ", ".join(f"blk:{n:02d}" for n in range(8)) + " (2 more)")
    assert wanted in text, text
    assert "adv:one" not in text, text


def test_without_a_measured_round_the_line_keeps_every_key(tmp_path, monkeypatch):
    """ORCH-2005, world (iii): ten high findings and one low with no round
    measured — the verdict has no result, and the line stands as today,
    every key of the pass."""
    findings = [dict(_ps_finding(f"blk:{n:02d}"), severity="high")
                for n in range(10)]
    findings.append(_ps_finding("adv:one"))
    _root, _run, text = _pass_world_lines(tmp_path, monkeypatch, findings,
                                          rounds=False)
    wanted = ("- the last review pass left open: "
              + ", ".join(f"blk:{n:02d}" for n in range(8)) + " (3 more)")
    assert wanted in text, text


@pytest.mark.parametrize("same_pass", [False, True])
def test_the_walls_key_alone_in_the_packets_left_open_line(
        tmp_path, monkeypatch, same_pass):
    """ORCH-2004, world (iv), the wall: a walled occurrence of the key in a
    blocked record of an earlier pass and of the same pass, the done record
    plain, the round measured — the packet's line holds the walled key
    alone, and no line of the packet and no line the reader answers holds
    the key, its title or its path in clear."""
    from tests.unit.caller_markers import shipped
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_store
    from vsdd.state.runs import run_open
    from vsdd.state.surveys import packet as packet_module

    root = _prepare(tmp_path, monkeypatch)
    head = head_sha(root)
    run = str(run_open(root, workflow="verify", cycle=CYCLE, session="sess",
                       stories=[])["id"])
    support.use_rounds(monkeypatch, [ref_round._round(run, head)],
                       workflow="release")
    plain = dict(_ps_finding(KEY), severity="high")
    records = [
        {"name": "review-adversary-l1-p1", "status": "blocked",
         "findings": [walled_finding()], "pass": 1},
        {"name": "review-adversary-l1-p2", "status": "done",
         "findings": [plain], "pass": 2},
    ]
    if same_pass:
        records = [
            {"name": "review-adversary-l1-p1", "status": "done",
             "findings": [plain], "pass": 1},
            {"name": "review-prd-l1-p1", "status": "blocked",
             "findings": [walled_finding()], "pass": 1},
        ]
    for one in records:
        step = {
            "step": {"run": run, "name": one["name"], "workflow": "verify",
                     "subject": "", "method": "review-system", "loop": 1,
                     "pass": one["pass"], "attempt": 1},
            "status": one["status"], "summary": "", "head": head,
            "artifacts": [], "gates": [],
            "data": {"reviewed_sha": head, "findings": one["findings"],
                     "claim_checks": [], "coverage": []},
        }
        steps_store.store_step(root, step, _AGENT, head, origin=shipped())
    from vsdd.state import verdicts as verdicts_module
    from vsdd.state.packets import verify_stuck_lines

    text = "\n".join(packet_module._blocked_lines(root, run,
                                                  dict(_STUCK_DETAIL), CYCLE))
    reader = verify_stuck_lines(root, CYCLE, "")
    assert KEY not in text, text
    assert f"The {KEY}" not in text, text
    assert verdicts_module.walled_key(KEY) in text, text
    # the reader's answer holds the key in no form of its own: the line is
    # the packet's (the reader's left-open line left in this round)
    assert "\n".join(reader).find(KEY) == -1, reader


def test_blocked_lines_without_a_cycle_answers_as_today(tmp_path, monkeypatch):
    """(co-final-product-250-r2-C2-1 (1)): the packet's builder called with
    no cycle — the call shape the predicate's first guard exists for, and
    no product caller makes (open_unit_decision, the one caller, always
    passes its cycle) — answers as the base does: the pass's line keeps
    the advisory key and no reader line stands. Without the guard the
    pass's keys are cut to the blocking ones and the reader's lines appear
    (the break row co-final-product-250-r3-C2-1 is red)."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state.runs import run_open
    from vsdd.state.surveys import packet as packet_module

    root = _prepare(tmp_path, monkeypatch)
    head = head_sha(root)
    run = str(run_open(root, workflow="verify", cycle=CYCLE, session="sess",
                       stories=[])["id"])
    support.use_rounds(monkeypatch, [ref_round._round(run, head)],
                       workflow="release")
    support.store_pass(root, run, head, "", workflow="verify",
                       method="review-system", agent_type=_AGENT, pass_=1,
                       name="review-adversary-l1-p1",
                       findings=[_ps_finding("adv:one")])
    _checkpoint(root, run)
    lines = packet_module._blocked_lines(root, run, dict(_STUCK_DETAIL))
    assert "- the last review pass left open: adv:one" in lines, lines
    assert not any(line.startswith("- story ") for line in lines), lines
    assert not any("The verify unit is" in line for line in lines), lines


def test_the_predicate_answers_none_for_a_childs_detail(tmp_path, monkeypatch):
    """(co-final-product-250-r2-C2-1 (2)): the predicate, asked with a
    detail that carries the child mark, answers None — the condition no
    caller reaches from ::_blocked_lines (a child's detail sets
    ``reason_kind`` to '' before the stuck branch runs, ORCH-1017), tested
    on the predicate itself (r3 (H5): the condition stays). The break row
    co-final-product-250-r3-C2-2, which takes the mark's check out, is red
    here: the same predicate, on the same tree, answers the run's
    record."""
    from vsdd.state.runs import run_open
    from vsdd.state.surveys import packet as packet_module

    root = _prepare(tmp_path, monkeypatch)
    run = str(run_open(root, workflow="verify", cycle=CYCLE, session="sess",
                       stories=[])["id"])
    record = packet_module._own_verify_unit(root, run, CYCLE,
                                            dict(_STUCK_DETAIL))
    assert record is not None and record.get("workflow") == "verify", record
    assert packet_module._own_verify_unit(
        root, run, CYCLE, dict(_STUCK_DETAIL, child="the frame's stop")
    ) is None


def _story_world(tmp_path, monkeypatch, findings):
    """The top's own world (co-final-product-299): a fix story admitted and
    open, one verify pass of ``findings`` stored through the real
    ``store_step``, the gate's round measured — the real checkpoint's close
    opens the story's blocked decision, and no helper of the test opens
    anything first."""
    import tests.unit.test_co_final_product_299_round as r299

    root = r299._prepare(tmp_path, monkeypatch)
    r299._ended_verify_run(root)
    r299._write_fix_story(root)
    head = sbp.head_of(root)
    _code, survey, _err = r299._survey(root)
    run = survey["run_id"]
    support.store_pass(root, run, head, "", workflow="verify",
                       method="review-system", agent_type=_AGENT, pass_=1,
                       name="review-adversary-l1-p1", findings=findings)
    support.use_rounds(monkeypatch, [r299._round(run, head)],
                       workflow="release")
    code, _data, _err = r299._checkpoint(root, run)
    return root


def _story_packet(root, story: str) -> Path:
    return next((Path(root) / ".factory").rglob(f"blocked.{story}.md"))


@pytest.mark.parametrize("findings,wanted", [
    ([_ps_finding("adv:one")], "- the last review pass left open: adv:one"),
    ([dict(_ps_finding("blk:00"), severity="high"), _ps_finding("adv:one")],
     "- the last review pass left open: blk:00, adv:one"),
])
def test_the_storys_packet_keeps_its_pass_lines(tmp_path, monkeypatch,
                                                findings, wanted):
    """ORCH-2004: the blocking-only cut is the verify unit's own packet's.
    The story's stuck packet, which the verify close itself opens through
    the real checkpoint, keeps the pass's keys as they were stored — the
    advisory key among them, the line as on ``since`` — and carries none
    of the reader's lines."""
    root = _story_world(tmp_path, monkeypatch, findings)
    text = _story_packet(root, "S-9.02").read_text(encoding="utf-8")
    assert wanted in text, text
    assert "- The verify unit " not in text, text
    assert "The cycle's release decision" not in text, text


def test_another_workflows_stuck_packet_carries_no_reader_line(tmp_path,
                                                               monkeypatch):
    """ORCH-660 (b): a stuck packet of another workflow, the cycle in
    hand, carries none of the reader's lines — the run's workflow guard
    keeps the reader to the verify unit's own packet."""
    from vsdd.state.runs import run_open
    from vsdd.state.surveys import packet as packet_module

    root = _prepare(tmp_path, monkeypatch)
    run = str(run_open(root, workflow="feature", cycle=CYCLE,
                       session="sess-250-feature", stories=[])["id"])
    lines = packet_module._blocked_lines(root, run, dict(_STUCK_DETAIL), CYCLE)
    assert not [x for x in lines if "The verify unit" in x], lines
    assert not [x for x in lines
                if "The cycle's release decision" in x], lines


def test_a_verdict_that_cannot_be_read_keeps_every_key(tmp_path, monkeypatch):
    """ORCH-2004: the verdict read faulting in a counted world — the line
    keeps every key of the pass and nothing rises. The cut's fault arm is
    fail-soft, the ruled ``StoreError``, ``OSError`` and ``ValueError``."""
    from vsdd.state import verdicts as verdicts_module
    from vsdd.state.runs import run_open
    from vsdd.state.surveys import packet as packet_module
    from vsdd.state.store import StoreError

    def broken(*a, **k):
        raise StoreError("the verdict is gone")

    root = _prepare(tmp_path, monkeypatch)
    from vsdd.hooks.gitfs import head_sha

    head = head_sha(root)
    run = str(run_open(root, workflow="verify", cycle=CYCLE, session="sess",
                       stories=[])["id"])
    support.use_rounds(monkeypatch, [ref_round._round(run, head)],
                       workflow="release")
    support.store_pass(root, run, head, "", workflow="verify",
                       method="review-system", agent_type=_AGENT, pass_=1,
                       name="review-adversary-l1-p1",
                       findings=[_ps_finding("adv:one")])
    # the stand-in goes in after the world is built: the world's own
    # settling reads the verdict too, and the finding's fault arm is the
    # packet builder's, not the world's
    monkeypatch.setattr(verdicts_module, "verdict", broken)
    lines = packet_module._blocked_lines(root, run, dict(_STUCK_DETAIL), CYCLE)
    assert "- the last review pass left open: adv:one" in lines, lines


# --------------------------------------------------------------- the bound ---


def test_the_verify_packets_choices_are_the_bases(tmp_path):
    """Ruling (R2), measured: what a choice's line says for a verify unit
    is not this round's — the packet's choice lines are the base's, and
    each of them names verify again (retry and direct) or takes the unit
    out (descope). Held here so the later round's change is deliberate."""
    root, cid = _world(tmp_path, "trivial", name="world-250-choices")
    _stages_done(root, cid)
    mp = MP()
    try:
        sbp.gr_stand_in(mp)
        _stand_findings(mp, [])
        for n in (1, 2):
            run = _verify_run(root, f"sess-250-choices-{n}")
            code, closed, cerr = _checkpoint(root, run)
            assert code == 0, (closed, cerr)
        text = _packet(root, cid, "blocked.verify")
        assert "vsdd decide blocked.verify retry [-- note]" in text, text
        assert ("runs the frame's next step once more with your note as "
                "guidance and keeps every stage that is done") in text, text
        # ORCH-2007: the direct choice's effect is read from the product's
        # own table of choices (state/decisions.py, the blocked kind's
        # revise group) at test time, never pinned by hand — co-final-
        # product-373 changed the effect's words and the round's test stayed
        # green here only on its own base
        from vsdd.state.decisions import KINDS

        direct = next(choice for choice in KINDS["blocked"]["revise"]
                      if choice.verb == "direct")
        assert "vsdd decide blocked.verify direct -- <note>" in text, text
        assert direct.line in text, text
        assert "vsdd decide blocked.verify descope [-- note]" in text, text
        assert "takes the unit out of the cycle" in text, text
    finally:
        mp.undo()


def test_a_storys_stuck_packet_keeps_its_base_lines(tmp_path):
    """The forbidden direction, held: the stuck packet of a story is built
    by ``packets.render`` and keeps its base lines — none of the verify
    unit's facts enters it, and nothing of the base is lost."""
    from vsdd.state.packets import render

    detail = {
        "id": "blocked.S-9.01",
        "reason": "stuck",
        "summary": "2 runs without a stage entry and without a decision",
        "detail": "the story S-9.01 is at 2 runs without progress",
        "position": "ready",
    }
    _summary, packet = render("blocked", "S-9.01", detail, root=tmp_path)
    assert ("The story S-9.01 cannot continue (stuck): retry when the cause "
            "is gone, direct the next round, or descope.") in packet, packet
    assert "Position: ''." in packet, packet
    assert "The verify unit is closed" not in packet, packet
    assert "The last review pass left open (blocking only)" not in packet, packet


# --------------------------- the one home: the close's own rule (T3, T4) ---


def _close_hold(root, cycle, subject):
    """The close's own hold lines: ``close_rule`` on a context of the
    test's, the way the frame's checkpoint hands it one. ``opens_decisions``
    is ``False`` — the helper measures the hold, it opens no decision: a
    decision opened here with the empty ``run_id`` would stand when the
    real checkpoint later builds the packet, and its assertions would read
    a packet the helper, not the close, had opened."""
    from vsdd.state.surveys import verify as verify_frame

    ctx = SimpleNamespace(root=root, cycle=cycle, subject=subject, texts={},
                          measured={}, hold=[], errors=[], opened=[],
                          run_id="", opens_decisions=False)
    verify_frame.close_rule(ctx)
    return ctx.hold


def _store_walk(root, cycle):
    """Every file of the cycle's store folder, its path and its bytes: the
    asking writes nothing, so the walk before and after the ask is the
    same."""
    base = Path(root) / ".factory" / "cycles" / cycle
    return sorted((path.relative_to(base).as_posix(), path.read_bytes())
                  for path in base.rglob("*") if path.is_file())


def _ask_and_compare(root, cycle, subject):
    """The one home asked, equal to the close's own hold on the same state,
    no decision standing after the ask that did not stand before it."""
    from vsdd.state.surveys import verify as verify_frame

    before = _store_walk(root, cycle)
    lines = verify_frame.hold_lines(root, cycle, subject)
    after = _store_walk(root, cycle)
    assert lines == _close_hold(root, cycle, subject), (lines,)
    assert before == after, (before, after)
    return lines


def _open_run(root, session):
    from vsdd.state.runs import run_open

    return str(run_open(root, workflow="verify", cycle=CYCLE, session=session,
                        stories=[])["id"])


def _branch_target_fault(tmp_path, monkeypatch):
    root = _prepare(tmp_path, monkeypatch)
    from vsdd.state.surveys import verify as verify_frame

    def broken(the_root, cycle):
        raise OSError("the commit is gone")

    monkeypatch.setattr(verify_frame, "_target", broken)
    return root, CYCLE, ""


def _branch_ref_fault_real(tmp_path, monkeypatch):
    """The real two-remotes world: the branch named by two remotes, the
    ref the close binds decided as ``target_head`` decides it."""
    root = _prepare(tmp_path, monkeypatch)
    branch = ref_round._ambiguous_world(root)
    head = sbp.head_of(root)
    from vsdd.state.surveys import verify as verify_frame

    monkeypatch.setattr(verify_frame, "_target",
                        lambda the_root, cycle: (branch, head))
    return root, CYCLE, ""


def _branch_ref_fault_raised(tmp_path, monkeypatch):
    root = _prepare(tmp_path, monkeypatch)
    from vsdd.state.surveys import verify as verify_frame

    def broken(the_root, cycle, branch):
        raise OSError("no ref")

    monkeypatch.setattr(verify_frame, "_bound_ref", broken)
    return root, CYCLE, ""


def _branch_binding_slip(tmp_path, monkeypatch):
    root = _prepare(tmp_path, monkeypatch)
    older = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "refs/heads/develop"],
        check=True, capture_output=True, text=True).stdout.strip()
    ref_round._git(root, "-c", "user.email=t@example.invalid",
                   "-c", "user.name=T", "commit", "-q", "--allow-empty",
                   "-m", "one more on the branch")
    ref_round._git(root, "tag", "develop", older)
    return root, CYCLE, ""


_TRIVIAL_STANDINGS = {
    "gate-not-standing": {"ok": False, "error": "the gate is not built"},
    "failed-and-missing-with-two-out-of-date": {
        "ok": True, "complete": False,
        "checks": {"b-check": "failed", "a-check": "passed",
                   "c-check": "missing"},
        "out_of_date": ["proof p2", "proof p1"]},
    "out-of-date-alone": {"ok": True, "complete": True,
                          "checks": {"a-check": "passed"},
                          "out_of_date": ["proof p9"]},
    "gate-standing": {"ok": True, "complete": True,
                      "checks": {"a-check": "passed"}, "out_of_date": []},
}


def _branch_trivial(tmp_path, monkeypatch, standing):
    root = _prepare(tmp_path, monkeypatch)
    from vsdd.state.surveys import verify as verify_frame

    monkeypatch.setattr(verify_frame, "_route_of", lambda *a, **k: "trivial")
    monkeypatch.setattr(verify_frame, "_standing",
                        lambda *a, **k: dict(standing))
    return root, CYCLE, ""


def _branch_verdict_fault(tmp_path, monkeypatch):
    root = _prepare(tmp_path, monkeypatch)
    from vsdd.state import verdicts

    def broken(*a, **k):
        raise ValueError("bad record")

    monkeypatch.setattr(verdicts, "verdict", broken)
    return root, CYCLE, ""


def _store_empty_pass(root, monkeypatch):
    head = sbp.head_of(root)
    run = _open_run(root, "closes")
    support.use_rounds(monkeypatch, [ref_round._round(run, head)],
                       workflow="release")
    support.store_pass(root, run, head, "", workflow="verify",
                       method="review-system", agent_type=_AGENT, pass_=1,
                       name="review-adversary-l1-p1", findings=[])


def _branch_verdict_not_closing(tmp_path, monkeypatch):
    """A verdict with no result (no counted pass stored) never closes: the
    close holds ``the review verdict is failed (no_result): the cycle is
    not verified``."""
    root = _prepare(tmp_path, monkeypatch)
    return root, CYCLE, ""


def _branch_verdict_closes_at_the_commit(tmp_path, monkeypatch):
    root = _prepare(tmp_path, monkeypatch)
    _store_empty_pass(root, monkeypatch)
    return root, CYCLE, ""


def _branch_verdict_at_another_head(tmp_path, monkeypatch):
    root = _prepare(tmp_path, monkeypatch)
    _store_empty_pass(root, monkeypatch)
    _hand_commit(root, "the branch moves past the verdict")
    return root, CYCLE, ""


def _branch_hub(tmp_path, monkeypatch):
    from tests.unit._repo import set_keys
    from tests.unit.hub_project import SESSION, make_hub
    from tests.unit.story_ready import write_caller
    from tests.unit.test_fix_hub_head import _close_ctx, _verify_arrangement
    from tests.unit.test_hub_state_frames import _wave_closed_for_verify

    hub = make_hub(tmp_path)
    write_caller(hub, session_id=SESSION)
    _wave_closed_for_verify(hub, tmp_path)
    set_keys(hub, "delivery", mode="pr")
    _verify_arrangement(monkeypatch, hub, ref_round._members_string(hub))
    ctx = _close_ctx(hub)
    return hub, ctx.cycle, ctx.subject


def _branch_story_admitted_and_open(tmp_path, monkeypatch):
    """The top's own world (co-final-product-299) before its close ran: a
    story admitted and open, the cycle verified — the hold line the second
    home answered nothing with, and no blocked decision of the story
    standing yet (the close's own opener has not run). Returns the world
    and its survey run, whose close the test asks after."""
    import tests.unit.test_co_final_product_299_round as r299

    root = r299._prepare(tmp_path, monkeypatch)
    r299._ended_verify_run(root)
    r299._write_fix_story(root)
    head = sbp.head_of(root)
    _code, survey, _err = r299._survey(root)
    run = survey["run_id"]
    support.store_pass(root, run, head, "", workflow="verify",
                       method="review-system", agent_type=_AGENT, pass_=1,
                       name="review-adversary-l1-p1", findings=[])
    support.use_rounds(monkeypatch, [r299._round(run, head)],
                       workflow="release")
    return root, r299.CYCLE, "", run


_HOLD_BRANCH_EXPECTATIONS = {
    "gate-not-standing": ["the release gate does not stand: the gate is "
                          "not built"],
    "failed-and-missing-with-two-out-of-date": [
        "the b-check check is failed", "the c-check check is missing",
        "proof p2 is out of date", "proof p1 is out of date"],
    "out-of-date-alone": ["proof p9 is out of date"],
    "gate-standing": [],
}


@pytest.mark.parametrize("branch", [
    "target-fault", "ref-fault-real", "ref-fault-raised", "binding-slip",
    *_TRIVIAL_STANDINGS.keys(), "verdict-fault", "verdict-not-closing",
    "verdict-closes-at-the-commit", "verdict-at-another-head", "hub",
    "story-admitted-and-open",
])
def test_the_hold_lines_equal_the_closes_on_every_branch(tmp_path, monkeypatch,
                                                         branch):
    """(T3) The one home: on every hold branch, the function's answer equals
    the ``ctx.hold`` the close's own rule leaves on the same state, and no
    decision stands after the asking that did not stand before it. Where
    the close's words are stable they are expected here; the ref fault is
    pinned by the equality alone, never by the remedy's sentence
    (co-final-product-170: it is worded again beside this pass)."""
    if branch == "target-fault":
        root, cycle, subject = _branch_target_fault(tmp_path, monkeypatch)
    elif branch == "ref-fault-real":
        root, cycle, subject = _branch_ref_fault_real(tmp_path, monkeypatch)
    elif branch == "ref-fault-raised":
        root, cycle, subject = _branch_ref_fault_raised(tmp_path, monkeypatch)
    elif branch == "binding-slip":
        root, cycle, subject = _branch_binding_slip(tmp_path, monkeypatch)
    elif branch in _TRIVIAL_STANDINGS:
        root, cycle, subject = _branch_trivial(
            tmp_path, monkeypatch, _TRIVIAL_STANDINGS[branch])
    elif branch == "verdict-fault":
        root, cycle, subject = _branch_verdict_fault(tmp_path, monkeypatch)
    elif branch == "verdict-not-closing":
        root, cycle, subject = _branch_verdict_not_closing(tmp_path, monkeypatch)
    elif branch == "verdict-closes-at-the-commit":
        root, cycle, subject = _branch_verdict_closes_at_the_commit(
            tmp_path, monkeypatch)
    elif branch == "verdict-at-another-head":
        root, cycle, subject = _branch_verdict_at_another_head(
            tmp_path, monkeypatch)
    elif branch == "hub":
        root, cycle, subject = _branch_hub(tmp_path, monkeypatch)
    else:
        root, cycle, subject, story_run = _branch_story_admitted_and_open(
            tmp_path, monkeypatch)
    lines = _ask_and_compare(root, cycle, subject)
    if branch in _HOLD_BRANCH_EXPECTATIONS:
        assert lines == _HOLD_BRANCH_EXPECTATIONS[branch], (branch, lines)
    if branch in ("target-fault", "ref-fault-real", "ref-fault-raised",
                  "binding-slip", "verdict-fault", "verdict-not-closing",
                  "verdict-at-another-head", "story-admitted-and-open"):
        assert lines, (branch, lines)
    if branch == "verdict-fault":
        assert any(line.startswith("the verdict cannot be read:")
                   for line in lines), (branch, lines)
    if branch == "verdict-not-closing":
        assert any(line.startswith("the review verdict is ")
                   for line in lines), (branch, lines)
    if branch == "verdict-at-another-head":
        assert any(line.startswith("the verdict is at ")
                   for line in lines), (branch, lines)
    if branch == "story-admitted-and-open":
        # (r3 (T1), the state before any close, gained: the asking's story
        # line, typed as printed, names only commands that exit 0 — the
        # typing beneath holds it, and is red while the asking words the
        # line like the close, whose own opener entitles the command,
        # ORCH-2173)
        import tests.unit.test_co_final_product_299_round as r299

        for line in lines:
            r299._type_every_decide(root, line)
        # the close runs after the asking: its own opener is entitled to
        # open the story's decision, and the packet a person reads then
        # carries no reader line (never a story's)
        _code, data, _err = r299._checkpoint(root, story_run)
        packets = "\n".join(
            path.read_text(encoding="utf-8")
            for path in sorted((Path(root) / ".factory").rglob("*.md"))
            if "decisions" in path.parts)
        assert "The verify unit is" not in packets, packets
        assert "The cycle's release decision" not in packets, packets
        assert "blocked." in packets, packets
        # (r3 (T1)): on the state the close leaves — the story's decision
        # open — the asking's story line is held against the real close's
        # own hold line, read from the checkpoint's answer. The helper's
        # own equality cannot tell the two apart here: it asks the rule on
        # like contexts, opens_decisions False on both sides. The same
        # line is expected, and it names the story's descope command,
        # which stands because the close's opener opened the decision —
        # typed as printed, it exits 0.
        after = _ask_and_compare(root, cycle, subject)
        story_line = [line for line in after
                      if line.startswith(f"story {r299.FIX} ")]
        assert len(story_line) == 1, (after, story_line)
        close_line = story_line[0]
        assert close_line in data["error"], (close_line, data)
        assert f"vsdd decide blocked.{r299.FIX} descope" in close_line, (
            close_line,)
        r299._type_every_decide(root, close_line)


def test_the_stuck_packets_story_line_answers_where_no_close_ran(
        tmp_path, monkeypatch):
    """(T1) red first, through the real dispatcher: an ended verify run
    that entered no stage and a fix story admitted and open — one survey
    and one checkpoint that enters no stage open the verify unit's stuck
    decision alone, and the story's own decision does not stand (the close
    never ran). The blocked.verify packet's story line, built through the
    asking on that state, names the step that works and no command: typed
    as printed, every ``vsdd decide`` it names exits 0 (ORCH-2173)."""
    import tests.unit.test_co_final_product_299_round as r299

    root = r299._prepare(tmp_path, monkeypatch)
    r299._ended_verify_run(root)
    r299._write_fix_story(root)
    code, survey, err = r299._survey(root)
    assert code == 0, (err, survey)
    code, data, err = r299._checkpoint(root, survey["run_id"])
    assert data.get("status") == "blocked", data
    assert [d.get("id") for d in data.get("decisions") or []] == [
        "blocked.verify"], data
    story_decision = _packet(root, r299.CYCLE, f"blocked.{r299.FIX}")
    assert story_decision == "", story_decision
    text = _packet(root, r299.CYCLE, "blocked.verify")
    story_lines = [line for line in text.splitlines()
                   if line.startswith(f"- story {r299.FIX} ")]
    assert len(story_lines) == 1, text
    assert f"vsdd decide blocked.{r299.FIX} descope" not in story_lines[0], (
        story_lines[0],)
    r299._type_every_decide(root, story_lines[0])


def _closed_record(root) -> None:
    """The closure record of a close that succeeded, through the store's
    own write path."""
    from vsdd.state.cycles import closure_update

    def closed_stamp(record: dict) -> None:
        record["state"] = "closed"
        record["closed"] = "2026-01-01T00:00:00Z"

    closure_update(root, CYCLE, "verify", "", closed_stamp)


def _held_world(root) -> str:
    """The integration branch's name held by a tag at an older commit, one
    close attempt played through the real checkpoint: the close holds at
    the binding line, and the closure record stands open."""
    older = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "refs/heads/develop"],
        check=True, capture_output=True, text=True).stdout.strip()
    ref_round._git(root, "-c", "user.email=t@example.invalid",
                   "-c", "user.name=T", "commit", "-q", "--allow-empty",
                   "-m", "one more on the branch")
    newer = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "refs/heads/develop"],
        check=True, capture_output=True, text=True).stdout.strip()
    ref_round._git(root, "tag", "develop", older)
    from vsdd.state.runs import run_open

    line = (f"the release decision is not opened: refs/heads/develop names "
            f"{newer[:12]}, the cycle was verified at {older[:12]}")
    run = str(run_open(root, workflow="verify", cycle=CYCLE,
                       session="sess-250-unread", stories=[])["id"])
    code, data, _cerr = _checkpoint(root, run)
    assert code == 1 and data.get("error") == line, (code, data)
    return line


def _closed_holding_world(tmp_path, monkeypatch):
    """A closed verify unit whose close would hold now: the verdict stored
    at the commit and the branch moved after it — the close's hold is the
    verdict-at-another-head line — with the closure record closed."""
    root = _prepare(tmp_path, monkeypatch)
    _store_empty_pass(root, monkeypatch)
    _closed_record(root)
    _hand_commit(root, "the branch moves past the verdict")
    return root


@pytest.mark.parametrize("fault", ["baseline", "route"])
def test_the_closes_own_faults_take_the_hold_lines_out(tmp_path, monkeypatch,
                                                       fault):
    """(T3) A fault of the close's own reads — the frame's judged baseline
    ``Stop``, a route of no built name — takes the hold lines out of the
    packet and nothing rises; the closed line and the release decision's
    lines stand. The unit is not closed here, so the hold lines are
    asked."""
    root = _prepare(tmp_path, monkeypatch)
    from vsdd.state.packets import verify_stuck_lines
    from vsdd.state.surveys import Stop, verify as verify_frame

    if fault == "baseline":
        def broken(the_root, cycle):
            raise Stop("the baseline is gone")

        monkeypatch.setattr(verify_frame, "_cycle_baseline", broken)
    else:
        def broken(the_route, kind, first_release):
            raise ValueError("no such route")

        monkeypatch.setattr(verify_frame, "_route_of", broken)
    lines = verify_stuck_lines(root, CYCLE, "")
    assert [x for x in lines
            if x.startswith("The verify unit is not closed")], lines
    assert [x for x in lines if x.startswith("The cycle")], lines
    assert not [x for x in lines
                if x.startswith(("the ", "story "))], lines


def test_a_closed_unit_whose_close_would_hold_now_holds_no_line(tmp_path,
                                                                monkeypatch):
    """ORCH-660 (c): while the unit is not closed is part of the hold
    lines' condition — a closed unit's packet carries no hold line, even
    where the close, asked now, would hold the verdict-at-another-head
    line."""
    root = _closed_holding_world(tmp_path, monkeypatch)
    from vsdd.state.packets import verify_stuck_lines

    lines = verify_stuck_lines(root, CYCLE, "")
    assert [x for x in lines
            if x.startswith("The verify unit is closed")], lines
    assert not [x for x in lines if x.startswith("the verdict is at ")], lines


def test_the_hold_lines_leave_with_an_unread_closure(tmp_path, monkeypatch):
    """(T4) the hold lines leave with the closed line — a closure record
    that cannot be read takes both out of the packet, the release
    decision's lines standing, where the record read open a moment before
    and the close would hold now (the binding line)."""
    root = _prepare(tmp_path, monkeypatch)
    line = _held_world(root)
    from vsdd.state.cycles import closure_path
    from vsdd.state.packets import verify_stuck_lines

    lines = verify_stuck_lines(root, CYCLE, "")
    assert [x for x in lines
            if x.startswith("The verify unit is not closed")], lines
    assert [x for x in lines if x == line], lines
    path = closure_path(root, CYCLE, "verify", "")
    keep = path.read_bytes()
    path.write_text("{not json", encoding="utf-8")
    try:
        lines = verify_stuck_lines(root, CYCLE, "")
    finally:
        path.write_bytes(keep)
    assert not [x for x in lines
                if x.startswith("The verify unit ")], lines
    assert not [x for x in lines if x == line], lines
    assert [x for x in lines
            if x.startswith("The cycle's release decision")
            or x == "The cycle opens no release decision."], lines


def test_a_closure_that_cannot_be_read_is_not_not_closed(tmp_path):
    """(T4) The closure record spoiled: the closed line and the hold lines
    leave, the release decision's line stands — where the record read
    closed a moment before, the reader says not-closed no more."""
    root, cid = _world(tmp_path, "trivial", name="world-250-spoiled")
    mp = MP()
    try:
        sbp.gr_stand_in(mp)
        _stand_findings(mp, [])
        _stages_done(root, cid)
        run1 = _verify_run(root, "sess-250-spoiled-0")
        code, closed1, cerr = _checkpoint(root, run1)
        assert code == 0, (closed1, cerr)
        from vsdd.state.cycles import closure_path, closure_read
        from vsdd.state.packets import verify_stuck_lines

        closure = closure_read(root, cid, "verify", "") or {}
        assert closure.get("state", "") == "closed", closure
        lines = verify_stuck_lines(root, cid, "")
        assert any(line.startswith("The verify unit is closed")
                   for line in lines), lines
        path = closure_path(root, cid, "verify", "")
        keep = path.read_bytes()
        path.write_text("{not json", encoding="utf-8")
        try:
            lines = verify_stuck_lines(root, cid, "")
        finally:
            path.write_bytes(keep)
        assert not [line for line in lines
                    if line.startswith("The verify unit")], lines
        assert not [line for line in lines
                    if line.startswith("the release decision is not opened")], lines
        assert [line for line in lines
                if line.startswith("The cycle's release decision")], lines
    finally:
        mp.undo()
