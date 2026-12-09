"""ORCH-611 and ORCH-620, the round co-final-product-105: a child story's
specification gap on a fast route names the child in the frame's own
``blocked.<frame>`` decision, and the decision opens at the first run.

Measured on the base 45abe91d5 (2026-12-06, the preparing fork's play
``test_zz_frsg_child.py`` replayed whole on this tree's base: all six worlds
open ``blocked.feature`` at run 2 by the stuck rule, packet blind): on a
fast route a child story whose review ends at a specification gap opens no
decision of its own (ORCH-600's row leaves every stop of a child to the
frame), the frame's ``blocked.feature`` opens only by the stuck rule, and
its packet names neither the child, nor the gap, nor the contract, while
``retry`` and ``direct`` end at the same stop and ``descope`` — the change
filed again after — is the one way that works, and nothing says so.

The rulings the round holds (USER rows 56 and 59): 1.0 keeps amendments out
of fast-route cycles; the frame's blocked decision names the child story,
its gap and the contract and says the way out — descope, then file the
change again with the request corrected; ``direct`` is not changed. The way
out is measured whole in both delivery modes: the descope, the cycle closed
with no release, the request filed again starting at once.

The bound: on the standard route and on the verify frame every answer is
byte for byte the base's, played twice in one process with the round's own
walker stood off; no decision of a child opens.
"""

from __future__ import annotations

import json

from . import story_progress
from .survey_plan_project import encode
from .test_fix_feature_dead_end import STORY, _cli, _person_cli, _survey, _world

WAY_OUT = ("On a fast route 1.0 writes no amendment. Descope this change "
           "(vsdd decide blocked.feature descope), then file it again with "
           "the request corrected, so that the analysis names the contract "
           "that changes; retry and direct end at this stop while the gap "
           "stands.")

GAP_FINDING = {
    "key": "gap-bc-1", "title": "spread of an empty column is unspecified",
    "severity": "high", "spec_ref": "BC-1.01.003",
}
WALLED_FINDING = {"key": "walled:abcd1234efgh", "severity": "medium",
                  "walled": True}

GAP_LINE = (f"the child story {STORY}: its own rule answers "
            f"spec-gap.{STORY} (the review verdict is blocked: spec_gap)")
STEP_GAP_LINE = (f"the child story {STORY}: its own rule answers "
                 f"spec-gap.{STORY} (step tests)")
STEP_REASON_ONCE = "the contract is silent on empty input"
# CO-FINAL-PRODUCT-241-C1-1: the blocked-step reasons of two children of
# one run, kept word for word in the packet exactly once each.
FIRST_STEP_REASON = "the first child's contract is silent on empty input"
SECOND_STEP_REASON = "the second child's contract is silent on empty input"
CAP_LINE = (f"the child story {STORY}: its own rule answers "
            f"finding.{STORY} (the review verdict is blocked: cap)")
FINDING_LINE = ("its last review left blocking: gap-bc-1 [high] on "
                "BC-1.01.003: spread of an empty column is unspecified")
WALLED_LINE = ("its last review left blocking: walled:abcd1234efgh [medium] "
               "(details are inside the holdout wall)")
COMMAND_LINE = f"a finding is read whole with vsdd review show {STORY}"


# ------------------------------------------------------------ the helpers ---


def _stand_gap(monkeypatch, reason="spec_gap"):
    """The child's review verdict, stood in where the landed tests stand
    theirs (``story_unit.tool_verdict`` — the reader the story's own rule
    reads): blocked with the reason."""
    from vsdd.state import story_unit

    monkeypatch.setattr(story_unit, "tool_verdict", lambda project, story: {
        "outcome": "blocked", "reason": reason, "passes": 3, "rounds_used": 3,
        "blocking": [], "summary": f"ended blocked ({reason}), 1 finding(s) block",
    })


def _stand_findings(monkeypatch, blocking):
    """The child's blocking findings in their public form, stood in where
    the packet's own reader stands theirs (``verdicts.public_verdict``: a
    walled finding enters it as its walled key alone)."""
    from vsdd.state import verdicts

    monkeypatch.setattr(verdicts, "public_verdict",
                        lambda project, subject, **kwargs: {
                            "blocking": list(blocking), "advisory": [],
                            "deferred": [], "dismissed": [],
                        }, raising=False)


def _stages_done(root, cid, story: str = STORY):
    """The child's tests and implement entries, stored as a run that moved
    leaves them — the play's own stand (the child was building, then its
    review ended at the gap)."""
    from vsdd.state.cycles import closure_update

    def mutate(record):
        stages = record.setdefault("stages", {})
        for name in ("tests", "implement"):
            stages[name] = {"state": "done", "at": "2026-01-01T00:00:00Z"}

    closure_update(root, cid, "story", story, mutate)


def _round(root, workflow="feature"):
    """One survey and its checkpoint; ``(run id, checkpoint answer)``."""
    code, data, err = _survey(root)
    assert code == 0 and data.get("run_id"), (data, err)
    code, closed, cerr = _cli(root, "checkpoint", workflow, "--run",
                              data["run_id"], "--json")
    assert code == 0, (closed, cerr)
    return data["run_id"], closed


def _decisions(closed):
    return [str(one.get("id", one)) for one in closed.get("decisions") or []]


def _packet(root, cid, ident):
    from pathlib import Path

    path = Path(root) / ".factory" / "cycles" / cid / "decisions" / f"{ident}.md"
    return path.read_text(encoding="utf-8") if path.is_file() else ""


# ------------------------------------- the gap: the moment and the packet ---


def test_the_gap_opens_the_frames_decision_at_the_first_run(tmp_path, monkeypatch):
    """A fast route whose child's review verdict stands blocked with the
    reason ``spec_gap``: the frame's ``blocked.feature`` opens at the FIRST
    run — no blind run, no second spend. Red on the base: run 1 answered
    ``partial`` and the frame's decision waited for the stuck count."""
    root, cid = _world(tmp_path, "trivial")
    _stages_done(root, cid)
    _stand_gap(monkeypatch)
    _stand_findings(monkeypatch, [])
    run, closed = _round(root)
    assert _decisions(closed) == ["blocked.feature"], closed

    from types import SimpleNamespace

    from vsdd.state.decisions import decisions_list
    from vsdd.state.surveys import outcome as frame_outcome

    assessed = frame_outcome.assess(
        root, SimpleNamespace(lock=True, workflow="feature"), cid, "feature",
        run=run, now="2026-12-06T00:00:00Z", subject="")
    row = assessed["decision"]
    assert row is not None and row["kind"] == "blocked", assessed
    assert row["unit"] == "feature" and row["detail"]["id"] == "blocked.feature", row
    assert row["detail"]["reason"] == "stuck", row
    assert row["detail"]["summary"] == f"story {STORY}: the review found a specification gap", row
    assert row["detail"]["detail"] == f"story {STORY}: the review verdict is blocked: spec_gap", row
    assert row["detail"]["review"][:1] == [GAP_LINE], row
    assert row["detail"]["review"][-1] == WAY_OUT, row
    # ORCH-1017 (1): no finding stood in the child's verdict, so no command
    # line names itself; and the detail is marked a child's stop (3)
    assert COMMAND_LINE not in row["detail"]["review"], row
    assert row["detail"]["child"] is True, row
    assert assessed["stuck"] == 0, assessed

    # one stop, one decision: the frame's own; no decision of the child
    opened = sorted(q for q, _r in decisions_list(root, cycle=cid))
    assert opened == ["blocked.feature@feature-1"], opened


def test_the_first_runs_packet_names_the_child_the_contract_and_the_way_out(
        tmp_path, monkeypatch):
    """The packet of the first run's ``blocked.feature``: the child, the
    decision its own rule answers with the verdict's reason, each blocking
    finding by key, title and spec reference — a walled finding by its
    walled key alone — the command that reads a finding whole, and the
    ruled way out, which says that retry and direct end at this stop. Red
    on the base: the packet's body was the blind stuck lines alone."""
    root, cid = _world(tmp_path, "bugfix")
    _stages_done(root, cid)
    _stand_gap(monkeypatch)
    _stand_findings(monkeypatch, [GAP_FINDING, WALLED_FINDING])
    _round(root)

    packet = _packet(root, cid, "blocked.feature")
    assert GAP_LINE in packet, packet
    assert FINDING_LINE in packet, packet
    assert WALLED_LINE in packet, packet
    assert COMMAND_LINE in packet, packet
    assert WAY_OUT in packet, packet
    # the frame's own shape stands beside the naming lines
    assert "- the kind is stuck" in packet, packet
    # ORCH-1017 (3): a child's stop names the child; the frame's own loop
    # lines print only for the frame's own stops
    assert "- the feature loop: " not in packet, packet
    assert "- the last review pass left open: " not in packet, packet


def test_a_blocked_spec_gap_step_opens_at_the_first_run_too(tmp_path, monkeypatch):
    """The child's stop stood as its stored records: a blocked step of kind
    ``spec_gap`` under the child's subject of the frame's run opens the
    frame's decision at the first run, naming the step's own reason. Red on
    the base: run 1 answered ``partial``."""
    root, cid = _world(tmp_path, "trivial")
    code, data, err = _survey(root)
    assert code == 0 and data.get("run_id"), (data, err)
    run = data["run_id"]
    story_progress.step(
        root, run, "tests", status="blocked", story=STORY, method="failing-tests",
        blocked={"kind": "spec_gap", "reason": "the contract is silent on empty input"},
        summary="tests blocked")
    code, closed, cerr = _cli(root, "checkpoint", "feature", "--run", run, "--json")
    assert code == 0, (closed, cerr)
    assert _decisions(closed) == ["blocked.feature"], closed
    packet = _packet(root, cid, "blocked.feature")
    assert STEP_GAP_LINE in packet, packet
    assert WAY_OUT in packet, packet
    # ORCH-1017 (2): the step's reason stands once, in the builder's own
    # line — the naming line's brackets carry the step's name alone
    assert packet.count(STEP_REASON_ONCE) == 1, packet
    # ORCH-1017 (3): no line of the frame's own loop at a run it never ran
    assert "- the feature loop: " not in packet, packet


def test_the_red_gates_stop_marks_the_child_and_hides_the_loop_lines(
        tmp_path, monkeypatch):
    """ORCH-1017 (3), the red-gate branch's mark: on a trivial route's first
    run the child's tests step stops behind a failed red entry ending in
    ``no red test`` — stored as test_fix_blocked_step_opens._feature_stop
    stores it — and the frame's ``blocked.feature`` opens with the detail
    marked a child's stop, so the packet holds the kind and no line of the
    frame's own loop. Red without the mark (measured on this tree's base,
    where the confirm dropped it: 79 tests stayed green): the packet printed
    the frame's loop lines at a run the frame's loop never ran."""
    from .test_fix_blocked_step_opens import _feature_stop

    root, cid = _world(tmp_path, "trivial")
    code, data, err = _survey(root)
    assert code == 0 and data.get("run_id"), (data, err)
    _feature_stop(root, data["run_id"])
    code, closed, cerr = _cli(root, "checkpoint", "feature", "--run",
                              data["run_id"], "--json")
    assert code == 0, (closed, cerr)
    assert _decisions(closed) == ["blocked.feature"], closed

    from types import SimpleNamespace

    from vsdd.state.surveys import outcome as frame_outcome

    assessed = frame_outcome.assess(
        root, SimpleNamespace(lock=True, workflow="feature"), cid, "feature",
        run=data["run_id"], now="2026-12-07T00:00:00Z", subject="")
    row = assessed["decision"]
    assert row is not None and row["detail"].get("child") is True, assessed

    packet = _packet(root, cid, "blocked.feature")
    assert "- the kind is stuck" in packet, packet
    assert "- the feature loop: " not in packet, packet
    assert "- the last review pass left open: " not in packet, packet


# ------------------------------------------------------------- the way out ---


def test_the_way_is_played_whole_descope_then_filed_again(tmp_path, monkeypatch):
    """The ruled way out, played whole in local delivery: the person's
    ``descope`` on the decision the first run opened takes the story out,
    the cycle closes with no release, and the change filed again starts at
    once on its own cycle. Red on the base: no decision stood to settle
    after the first run."""
    root, cid = _world(tmp_path, "bugfix")
    _stages_done(root, cid)
    _stand_gap(monkeypatch)
    _stand_findings(monkeypatch, [])
    _round(root)

    code, said, err = _person_cli(root, "decide", f"blocked.feature@{cid}",
                                  "descope", "--", "the contract changes")
    assert code == 0, (said, err)
    code, data, serr = _survey(root)
    assert "descoped" in str(data.get("error", "")), (data, serr)
    assert "no release" in str(data.get("error", "")), data

    code, again, aerr = _survey(root, "--request-uri",
                                encode("The change, the request corrected"))
    assert again.get("ok") is True, (again, aerr)
    new_cycle = str(again.get("cycle", ""))
    assert new_cycle and new_cycle != cid, again


def test_retry_and_direct_end_at_the_same_stop(tmp_path, monkeypatch):
    """The packet's sentence against the machine: after the person's
    ``retry`` and after their ``direct`` the next run answers ``partial``
    and the same decision opens again while the gap stands — neither choice
    reaches the analysis, and the packet says so."""
    for choice in ("retry", "direct"):
        root, cid = _world(tmp_path, "trivial", name=f"world-{choice}")
        _stages_done(root, cid)
        _stand_gap(monkeypatch)
        _stand_findings(monkeypatch, [])
        _round(root)
        extra = ["--", "the contract BC-1.01.003 changes"] if choice == "direct" else []
        code, said, err = _person_cli(root, "decide", f"blocked.feature@{cid}",
                                      choice, *extra)
        assert code == 0, (said, err)

        run, closed = _round(root)
        # the same stop at once: the next run finds the same gap, so the
        # frame's decision opens again and the way out stands in its packet
        assert _decisions(closed) == ["blocked.feature"], (choice, closed)
        packet = _packet(root, cid, "blocked.feature")
        assert WAY_OUT in packet, packet


def test_the_way_is_played_whole_in_pull_request_mode(tmp_path, monkeypatch):
    """The ruled way out in pull-request delivery (the landed pr world,
    imported, not edited): the frame's decision opens at the first run with
    the naming lines and the way out; the person's ``descope`` takes the
    story out and closes the cycle with no release; the change filed again
    starts at once. Red on the base: no decision stood to settle after the
    first run."""
    from .test_fix_frame_descope_pr import _pr_world

    root, cid, _state_dir = _pr_world(tmp_path, monkeypatch, route="bugfix",
                                      with_frame="none")
    _stages_done(root, cid)
    _stand_gap(monkeypatch)
    _stand_findings(monkeypatch, [GAP_FINDING])
    run, closed = _round(root)
    assert _decisions(closed) == ["blocked.feature"], closed
    packet = _packet(root, cid, "blocked.feature")
    assert GAP_LINE in packet and WAY_OUT in packet, packet
    assert FINDING_LINE in packet, packet

    code, said, err = _person_cli(root, "decide", f"blocked.feature@{cid}",
                                  "descope", "--", "the contract changes")
    assert code == 0, (said, err)
    code, data, serr = _survey(root)
    assert "descoped" in str(data.get("error", "")), (data, serr)
    assert "no release" in str(data.get("error", "")), data

    code, again, aerr = _survey(root, "--request-uri",
                                encode("The change, the request corrected"))
    assert again.get("ok") is True, (again, aerr)
    new_cycle = str(again.get("cycle", ""))
    assert new_cycle and new_cycle != cid, again


def test_a_child_at_its_cap_gets_the_naming_lines_and_no_way_out(
        tmp_path, monkeypatch):
    """A child whose review ends at the cap with an upheld finding: the
    stuck rule's moment stands (the second run), and its packet gains the
    naming lines — the child, its finding decision, the finding with its
    spec reference, the command — and carries no way-out sentence. Red on
    the base: the second run's packet was the blind stuck lines alone."""
    root, cid = _world(tmp_path, "trivial")
    _stages_done(root, cid)
    _stand_gap(monkeypatch, reason="cap")
    _stand_findings(monkeypatch, [GAP_FINDING])

    run, closed = _round(root)
    assert _decisions(closed) == [], closed  # the stuck rule's moment: run 2

    run2, closed2 = _round(root)
    assert _decisions(closed2) == ["blocked.feature"], closed2
    packet = _packet(root, cid, "blocked.feature")
    assert CAP_LINE in packet, packet
    assert FINDING_LINE in packet, packet
    assert COMMAND_LINE in packet, packet
    assert WAY_OUT not in packet, packet
    # ORCH-1017 (3): the stuck frame's stop that names a child carries no
    # line of the frame's own loop either
    assert "- the feature loop: " not in packet, packet


def test_two_stopped_children_are_named_and_the_gap_opens_at_the_first_run(
        tmp_path, monkeypatch):
    """One fast run, two children stopped by their review verdicts — the
    batch runs in parallel and its results are read together (C1-1) — played
    in both orders: the frame's ``blocked.feature`` opens at the FIRST run
    whatever kind the run's first stopped child answers, the packet gives
    one naming block per child and the way-out sentence once, and the
    decision's head names the child whose gap fired. Red on the mark's tree
    (measured 2026-12-06, order cap first): run 1 answered ``partial`` and
    run 2's packet named S-9.01 alone."""
    from tests.unit.test_fix_feature_dead_end import SECOND_STORY, _second_story

    for name, first, second in (("cap-first", "cap", "spec_gap"),
                                ("gap-first", "spec_gap", "cap")):
        reasons = {STORY: first, SECOND_STORY: second}
        from vsdd.state import story_unit

        def verdict(project, story, _reasons=reasons):
            reason = _reasons[story]
            return {"outcome": "blocked", "reason": reason, "passes": 3,
                    "rounds_used": 3, "blocking": [],
                    "summary": f"ended blocked ({reason}), 1 finding(s) block"}

        monkeypatch.setattr(story_unit, "tool_verdict", verdict)
        _stand_findings(monkeypatch, [])

        root, cid = _world(tmp_path, "trivial", name=f"world-two-{name}")
        _second_story(root, cid, SECOND_STORY)
        _stages_done(root, cid)
        _stages_done(root, cid, SECOND_STORY)
        run, closed = _round(root)
        assert _decisions(closed) == ["blocked.feature"], (name, closed)

        gap_story = STORY if first == "spec_gap" else SECOND_STORY
        cap_story = SECOND_STORY if first == "spec_gap" else STORY
        gap_line = (f"the child story {gap_story}: its own rule answers "
                    f"spec-gap.{gap_story} (the review verdict is blocked: "
                    "spec_gap)")
        cap_line = (f"the child story {cap_story}: its own rule answers "
                    f"finding.{cap_story} (the review verdict is blocked: "
                    "cap)")
        packet = _packet(root, cid, "blocked.feature")
        # one naming block per stopped child, the gap child in the head
        assert packet.startswith(
            "# blocked.feature\n\n"
            f"story {gap_story}: the review found a specification gap\n"), (
            name, packet[:200])
        assert cap_line in packet, (name, packet)
        assert gap_line in packet, (name, packet)
        # ORCH-1017 (1): no child's verdict holds a finding, so neither
        # command line names itself
        assert COMMAND_LINE not in packet, packet
        assert f"a finding is read whole with vsdd review show {SECOND_STORY}" not in packet, packet
        assert packet.count(WAY_OUT) == 1, (name, packet)


def test_two_children_blocked_at_steps_each_reason_stands_once(
        tmp_path):
    """CO-FINAL-PRODUCT-241-C1-1: two children of one run stopped at blocked
    steps — the packet builder's own line prints ONE record alone (the run's
    first blocked final record; one record per step name across subjects),
    so the other child's naming block carries that child's own reason, read
    from the child's own record of the step, and the child whose record the
    builder prints keeps the step's name alone. A child whose record is the
    scenario-reviewer's prints the wall's line and none of its reason.
    Red on the round-1 tree (played there): one reason stood twice or not
    at all — both at ``tests``: the first child's reason nowhere; at
    ``tests`` and ``implement``: the second child's nowhere."""
    from .test_fix_feature_dead_end import SECOND_STORY, _second_story

    WALL = "details are inside the holdout wall"
    worlds = (
        # (name, first child's step, second child's step, second agent)
        ("both-at-tests", "tests", "tests", "vsdd-factory:test-writer"),
        ("tests-and-implement", "tests", "implement", "vsdd-factory:test-writer"),
        ("second-at-the-wall", "tests", "tests", "vsdd-factory:scenario-reviewer"),
    )
    for name, first_step, second_step, agent in worlds:
        root, cid = _world(tmp_path, "trivial", name=f"world-steps-{name}")
        _second_story(root, cid, SECOND_STORY)
        code, data, err = _survey(root)
        assert code == 0 and data.get("run_id"), (data, err)
        run = data["run_id"]
        story_progress.step(
            root, run, first_step, status="blocked", story=STORY,
            method="failing-tests",
            blocked={"kind": "spec_gap", "reason": FIRST_STEP_REASON},
            summary="tests blocked")
        story_progress.step(
            root, run, second_step, status="blocked", story=SECOND_STORY,
            method="failing-tests", agent_type=agent,
            blocked={"kind": "spec_gap", "reason": SECOND_STEP_REASON},
            summary="tests blocked")
        code, closed, cerr = _cli(root, "checkpoint", "feature", "--run",
                                  run, "--json")
        assert code == 0, (closed, cerr)
        assert _decisions(closed) == ["blocked.feature"], (name, closed)
        packet = _packet(root, cid, "blocked.feature")

        # the head names the first stopped child, and each child's reason
        # stands exactly once in the packet
        assert packet.startswith("# blocked.feature\n\n"
                                 f"story {STORY}: "), (name, packet[:120])
        assert packet.count(FIRST_STEP_REASON) == 1, (name, packet)
        first_named = (f"the child story {STORY}: its own rule answers "
                       f"spec-gap.{STORY} (step {first_step}")
        second_named = (f"the child story {SECOND_STORY}: its own rule "
                        f"answers spec-gap.{SECOND_STORY} (step {second_step}")
        if name == "both-at-tests":
            # one record per step name across subjects: the builder prints
            # the second child's, so the first child's naming block carries
            # its own reason, and the second's carries the name alone
            assert f"{first_named}: {FIRST_STEP_REASON})" in packet, (name, packet)
            assert f"{second_named})" in packet, (name, packet)
            assert packet.count(SECOND_STEP_REASON) == 1, (name, packet)
        elif name == "tests-and-implement":
            # different step names: the builder's fallback prints the first
            # blocked record (tests, the first child's), the second child's
            # naming block carries its own
            assert f"{first_named})" in packet, (name, packet)
            assert f"{second_named}: {SECOND_STEP_REASON})" in packet, (name, packet)
            assert packet.count(SECOND_STEP_REASON) == 1, (name, packet)
        else:
            # at the wall: the scenario-reviewer's record is the one the
            # builder prints — its wall line stands there, its reason never
            # leaves the wall, and the first child's naming block carries
            # its own reason
            assert f"{first_named}: {FIRST_STEP_REASON})" in packet, (name, packet)
            assert f"{second_named})" in packet, (name, packet)
            assert WALL in packet, (name, packet)
            assert SECOND_STEP_REASON not in packet, (name, packet)


# ------------------------------------------- the bound: what does not move ---


def test_the_frames_own_stuck_stop_names_no_child_and_keeps_the_loop_lines(
        tmp_path, monkeypatch):
    """ORCH-1017 (3), the rider's bound: a feature frame's own stuck stop
    whose detail names no child — the walker stood off at the stuck rule's
    run — is byte for byte the base's: no ``child`` mark rides the detail,
    and the packet keeps the frame's own loop lines. Red where the mark is
    set before ``if stopped:`` (the confirm's part b: no landed test saw
    the move): the packet lost its loop lines."""
    root, cid = _world(tmp_path, "trivial")
    from vsdd.state.surveys import outcome as frame_outcome

    monkeypatch.setattr(frame_outcome, "_child_own_stop",
                        lambda *args, **kwargs: [], raising=False)
    _round(root)
    run2, closed2 = _round(root)
    assert _decisions(closed2) == ["blocked.feature"], closed2

    from types import SimpleNamespace

    assessed = frame_outcome.assess(
        root, SimpleNamespace(lock=True, workflow="feature"), cid, "feature",
        run=run2, now="2026-12-07T00:00:00Z", subject="")
    detail = assessed["decision"]["detail"]
    assert "child" not in detail, detail
    assert "review" not in detail, detail

    packet = _packet(root, cid, "blocked.feature")
    assert "- the kind is stuck" in packet, packet
    assert "- the feature loop: rounds used 0 of 3, passes counted 0" in packet, packet
    assert "- the last review pass left open: none" in packet, packet


def test_the_verify_frame_answers_as_the_base(tmp_path, monkeypatch):
    """The verify frame is not this round's: a verify run whose child holds
    the gap opens ``blocked.verify`` by the stuck rule with the blind
    packet, byte for byte the base's answer — played twice in one process,
    once with the round's walker stood off."""
    answers = {}
    from .survey_build_project import gr_stand_in

    for side in ("a", "b"):
        root, cid = _world(tmp_path, "trivial", name=f"world-verify-{side}")
        _stages_done(root, cid)
        _stand_gap(monkeypatch)
        _stand_findings(monkeypatch, [])
        if side == "b":
            from vsdd.state.surveys import outcome as frame_outcome

            monkeypatch.setattr(frame_outcome, "_child_own_stop",
                                lambda *args, **kwargs: [], raising=False)
        gr_stand_in(monkeypatch)
        from vsdd.state.runs import run_open

        first = run_open(root, workflow="verify", cycle=cid,
                         session=f"sess-105-{side}", stories=[STORY])
        code, closed, cerr = _cli(root, "checkpoint", "verify", "--run",
                                  first["id"], "--json")
        assert code == 0, (closed, cerr)
        second = run_open(root, workflow="verify", cycle=cid,
                          session=f"sess-105b-{side}", stories=[STORY])
        code, closed2, cerr2 = _cli(root, "checkpoint", "verify", "--run",
                                    second["id"], "--json")
        assert code == 0, (closed2, cerr2)
        text = _packet(root, cid, "blocked.verify")
        answers[side] = (json.dumps(closed2, sort_keys=True).replace(cid, "<c>"),
                         text)
    assert answers["a"][0] == answers["b"][0], answers
    # the measure, said: the verify frame's packet stays blind
    assert "the child story" not in answers["a"][1], answers["a"][1]
    assert WAY_OUT not in answers["a"][1], answers["a"][1]


def test_the_standard_route_answers_as_the_base(tmp_path, monkeypatch):
    """A standard-route feature cycle: the run lists no story, so the
    round's walker answers nothing and the frame's answers are byte for
    byte the base's — played twice in one process, once stood off. Every
    answer is recorded as it stands, refusals among them: the bound is the
    equality, and no line of this round stands on the standard route."""
    answers = {}
    for side in ("a", "b"):
        root, cid = _world(tmp_path, "standard", name=f"world-standard-{side}")
        _stages_done(root, cid)
        _stand_gap(monkeypatch)
        _stand_findings(monkeypatch, [])
        if side == "b":
            from vsdd.state.surveys import outcome as frame_outcome

            monkeypatch.setattr(frame_outcome, "_child_own_stop",
                                lambda *args, **kwargs: [], raising=False)
        seen = []
        run = ""
        for n in (1, 2, 3):
            code, data, err = _survey(root)
            seen.append({"part": "survey", "n": n, "code": code,
                         "ok": data.get("ok"), "error": str(data.get("error", ""))[:200]})
            run = str(data.get("run_id", "") or "")
            if not run:
                continue
            code, closed, cerr = _cli(root, "checkpoint", "feature", "--run",
                                      run, "--json")
            closed.pop("run", None)
            seen.append({"part": "checkpoint", "n": n, "answer": closed})
        answers[side] = json.dumps(seen, sort_keys=True).replace(
            cid, "<c>").replace(run, "<r>")
    assert answers["a"] == answers["b"], answers
    # the bound is the naming: whatever the frame's own stuck rule answers
    # on a standard route, no line of this round's rider stands there
    assert "the child story" not in answers["a"], answers["a"]
    assert WAY_OUT not in answers["a"], answers["a"]


# ----------------------------------------------------------------- the page ---


def test_the_page_says_the_fast_routes_limit():
    """The amendments page says the way out: no amendment inside a
    fast-route cycle in 1.0; a specification gap met there, the frame's own
    or a child's, is answered by descope and the change filed again with
    the request corrected. The child's-gap decision carries the reason
    ``stuck`` — and names the child's stop alone, the frame's own loop
    lines printing only where the frame's stop names no child
    (ORCH-1017: the fixer's limit sentence went with the limit)."""
    from tests.design import design_path

    page = " ".join(
        design_path("topics/amendments.md").read_text(encoding="utf-8").split())
    assert "no amendment" in page, page
    assert "fast-route cycle" in page, page
    assert "descope" in page, page
    assert "filed again" in page, page
    assert "blocked reasons have no child's own" in page, page
    assert "a limit of 1.0" not in page, page
    assert ("the frame's own loop lines print only where the frame's "
            "stop names no child") in page, page


def test_a_child_the_builder_does_not_print_reads_its_latest_record_behind_the_wall(tmp_path):
    """CO-FINAL-PRODUCT-241-C1-1, two parts no test held: a stopped child
    whose record is NOT the one the builder prints carries the reason of the
    LATEST attempt of its own blocked step, and the wall's line in its place
    where THAT record is the scenario-reviewer's, whatever the child's other
    records are: a done step before it, an earlier attempt of another agent
    (worlds made by the test: no walled loop's step stands under a child)."""
    from .test_fix_feature_dead_end import SECOND_STORY, _second_story
    wall, earlier = "details are inside the holdout wall", "an earlier attempt's reason"
    plain, walled = "vsdd-factory:implementer", "vsdd-factory:scenario-reviewer"
    worlds = (  # (name, a done tests record of the second child first, its implement attempts)
        ("latest", False, (plain, plain)), ("wall", False, (walled, walled)),
        ("wall-behind-a-done-step", True, (walled,)),
        ("wall-at-the-last-attempt", False, (plain, walled)),
        ("wall-twice-behind-a-done-step", True, (walled, walled)))
    for name, done_first, agents in worlds:
        root, cid = _world(tmp_path, "trivial", name=f"world-own-{name}")
        _second_story(root, cid, SECOND_STORY)
        code, data, err = _survey(root)
        assert code == 0 and data.get("run_id"), (data, err)
        run = data["run_id"]
        if done_first:  # the ordinary course of a child at implement: its tests step is done
            story_progress.step(root, run, "tests", story=SECOND_STORY, method="failing-tests",
                                agent_type="vsdd-factory:test-writer")
        story_progress.step(  # the record the builder prints: the first child's
            root, run, "tests", status="blocked", story=STORY, method="failing-tests",
            blocked={"kind": "spec_gap", "reason": FIRST_STEP_REASON}, summary="tests blocked")
        for attempt, agent in enumerate(agents, 1):
            reason = SECOND_STEP_REASON if attempt == len(agents) else earlier
            story_progress.step(
                root, run, "implement", status="blocked", story=SECOND_STORY, attempt=attempt,
                method="implement", agent_type=agent, summary="implement blocked",
                blocked={"kind": "spec_gap", "reason": reason})
        code, closed, cerr = _cli(root, "checkpoint", "feature", "--run", run, "--json")
        assert code == 0 and _decisions(closed) == ["blocked.feature"], (name, closed, cerr)
        packet = _packet(root, cid, "blocked.feature")
        named = f"answers spec-gap.{SECOND_STORY} (step implement: "
        assert earlier not in packet and packet.count(FIRST_STEP_REASON) == 1, (name, packet)
        if name == "latest":
            assert f"{named}{SECOND_STEP_REASON})" in packet, packet
        else:
            assert f"{named}{wall})" in packet and SECOND_STEP_REASON not in packet, (name, packet)


def test_a_childs_blocked_step_at_the_stuck_rules_run_says_its_reason_once(tmp_path):
    """CO-FINAL-PRODUCT-241-C1-1, the third part no test held: the stuck
    branch hands its run to the naming lines, so a child blocked at a step in
    both runs has its reason once and the step's name alone in its block —
    and a second child whose record the builder's line does not print keeps
    that child's own reason in its block (ORCH-1435: were the branch to hand
    no run, the block's own read would find no record and every block would
    carry the step's name alone, the second child's reason standing
    nowhere)."""
    from .test_fix_feature_dead_end import SECOND_STORY, _second_story

    root, cid = _world(tmp_path, "trivial", name="world-own-stuck")
    _second_story(root, cid, SECOND_STORY)
    for _run in (1, 2):
        code, data, err = _survey(root)
        assert code == 0 and data.get("run_id"), (data, err)
        run = data["run_id"]
        story_progress.step(
            root, run, "implement", status="blocked", story=STORY, method="implement",
            summary="it blocked", blocked={"kind": "environment", "reason": STEP_REASON_ONCE})
        story_progress.step(
            root, run, "tests", status="blocked", story=SECOND_STORY,
            method="failing-tests", summary="it blocked",
            blocked={"kind": "environment", "reason": SECOND_STEP_REASON})
        code, closed, cerr = _cli(root, "checkpoint", "feature", "--run", run, "--json")
        assert code == 0, (closed, cerr)
    assert _decisions(closed) == ["blocked.feature"], closed
    packet = _packet(root, cid, "blocked.feature")
    # the builder prints the first child's record (the first subject of the
    # run), so its block carries the step's name alone and its reason stands
    # once in the builder's own line; the second child's block carries that
    # child's own reason, read under its subject of this run
    assert f"its own rule answers blocked.{STORY} (step implement)" in packet, packet
    assert packet.count(STEP_REASON_ONCE) == 1, packet
    assert f"its own rule answers blocked.{SECOND_STORY} (step tests: " \
        f"{SECOND_STEP_REASON})" in packet, packet
    assert packet.count(SECOND_STEP_REASON) == 1, packet


# ------------------------------------ ORCH-1435: the wall branch fails closed ---


def test_the_naming_blocks_failed_read_keeps_the_step_name_alone(tmp_path, monkeypatch):
    """ORCH-1435 (W2), red on the round's own mark: the naming block's own
    read of the child's record failing inside ``_child_step_reason`` alone —
    once for each of the store's typed errors, ``StoreError``, ``OSError``
    and ``ValueError``, the report's world F1 played here through the real
    survey and checkpoint — the second child's naming block carries the
    step's name alone: neither its reason nor the row's own words (which
    hold a walled record's reason here) stands in the packet. The store's
    list of steps is stood in with a stack-guarded raise, as the report's
    play stands it: no such fault is reached by ordinary use. The worlds are
    the test's own making and hold what the docstring says, no more."""
    import inspect

    from vsdd.state import steps
    from vsdd.state.store import StoreError

    from .test_fix_feature_dead_end import SECOND_STORY, _second_story

    walled = "vsdd-factory:scenario-reviewer"
    real = steps.steps_list

    def flaky(*args, **kwargs):
        if any(frame.function == "_child_step_reason"
               for frame in inspect.stack()[:4]):
            raise error_of_the_store
        return real(*args, **kwargs)

    for error_of_the_store in (StoreError("the store refuses"),
                               OSError("the store is dark"),
                               ValueError("the record is off")):
        root, cid = _world(tmp_path, "trivial", name=f"world-f1-{error_of_the_store}")
        _second_story(root, cid, SECOND_STORY)
        code, data, err = _survey(root)
        assert code == 0 and data.get("run_id"), (data, err)
        run = data["run_id"]
        story_progress.step(
            root, run, "tests", status="blocked", story=STORY, method="failing-tests",
            blocked={"kind": "spec_gap", "reason": FIRST_STEP_REASON},
            summary="tests blocked")
        story_progress.step(
            root, run, "implement", status="blocked", story=SECOND_STORY,
            method="implement", agent_type=walled, summary="implement blocked",
            blocked={"kind": "spec_gap", "reason": SECOND_STEP_REASON})
        monkeypatch.setattr(steps, "steps_list", flaky)
        code, closed, cerr = _cli(root, "checkpoint", "feature", "--run", run,
                                  "--json")
        assert code == 0, (closed, cerr)
        assert _decisions(closed) == ["blocked.feature"], (error_of_the_store, closed)
        packet = _packet(root, cid, "blocked.feature")
        assert f"its own rule answers spec-gap.{SECOND_STORY} (step implement)" \
            in packet, (error_of_the_store, packet)
        assert "(step implement: " not in packet, (error_of_the_store, packet)
        assert SECOND_STEP_REASON not in packet, (error_of_the_store, packet)
        # the child whose record the builder prints keeps the step's name
        # alone in its block; its reason stands once, in the builder's line
        assert f"its own rule answers spec-gap.{STORY} (step tests)" in packet, packet
        assert packet.count(FIRST_STEP_REASON) == 1, packet


def test_a_step_that_needs_a_spike_keeps_the_rows_own_words(tmp_path):
    """ORCH-1435 (W2)'s other side, green on the round's mark and after: a
    child whose tests step NEEDS A SPIKE in both runs — its record was read
    and holds no reason — keeps the row's own words in its naming block,
    ``step tests: a spike is owed``. The worlds are the test's own making
    and hold what the docstring says, no more."""
    root, cid = _world(tmp_path, "trivial", name="world-needs-spike")
    for _round in (1, 2):
        code, data, err = _survey(root)
        assert code == 0 and data.get("run_id"), (data, err)
        run = data["run_id"]
        story_progress.step(
            root, run, "tests", status="needs_spike", story=STORY,
            method="failing-tests", summary="tests need a spike")
        code, closed, cerr = _cli(root, "checkpoint", "feature", "--run", run,
                                  "--json")
        assert code == 0, (closed, cerr)
    assert _decisions(closed) == ["blocked.feature"], closed
    packet = _packet(root, cid, "blocked.feature")
    assert f"its own rule answers blocked.{STORY} (step tests: a spike is owed)" \
        in packet, packet
    assert packet.count("a spike is owed") == 1, packet


def test_the_walled_records_method_leaves_the_wall_standing(tmp_path):
    """ORCH-1435 (W6)(i), X5: one run; the first child blocked at ``tests``;
    the second child with one blocked ``implement`` attempt by the
    scenario-reviewer whose record carries a method other than
    ``implement`` — the wall's line stands in its naming block whatever the
    record's method is, the read's filter asked of the record's name. The
    worlds are the test's own making and hold what the docstring says, no
    more."""
    from .test_fix_feature_dead_end import SECOND_STORY, _second_story

    wall = "details are inside the holdout wall"
    walled = "vsdd-factory:scenario-reviewer"
    for method in ("fix-findings", "failing-tests"):
        root, cid = _world(tmp_path, "trivial", name=f"world-x5-{method}")
        _second_story(root, cid, SECOND_STORY)
        code, data, err = _survey(root)
        assert code == 0 and data.get("run_id"), (data, err)
        run = data["run_id"]
        story_progress.step(
            root, run, "tests", status="blocked", story=STORY, method="failing-tests",
            blocked={"kind": "spec_gap", "reason": FIRST_STEP_REASON},
            summary="tests blocked")
        story_progress.step(
            root, run, "implement", status="blocked", story=SECOND_STORY,
            method=method, agent_type=walled, summary="implement blocked",
            blocked={"kind": "spec_gap", "reason": SECOND_STEP_REASON})
        code, closed, cerr = _cli(root, "checkpoint", "feature", "--run", run,
                                  "--json")
        assert code == 0, (closed, cerr)
        assert _decisions(closed) == ["blocked.feature"], (method, closed)
        packet = _packet(root, cid, "blocked.feature")
        assert f"its own rule answers spec-gap.{SECOND_STORY} (step implement: {wall})" \
            in packet, (method, packet)
        assert SECOND_STEP_REASON not in packet, (method, packet)


def test_the_own_read_without_its_run_lands_behind_the_wall(tmp_path):
    """ORCH-1435 (W6)(ii), X3b: two runs. In the first the second child's
    ``implement`` blocks once, the implementer's, and is done at attempt 2;
    in the second the first child blocks at ``tests`` and the second child's
    ``implement`` attempt 1 blocks, the scenario-reviewer's: the naming
    block's read, asked with the run, takes the second run's walled record
    and the packet prints the wall's line. The worlds are the test's own
    making and hold what the docstring says, no more."""
    from .test_fix_feature_dead_end import SECOND_STORY, _second_story

    wall = "details are inside the holdout wall"
    plain, walled = "vsdd-factory:implementer", "vsdd-factory:scenario-reviewer"
    root, cid = _world(tmp_path, "trivial", name="world-x3b")
    _second_story(root, cid, SECOND_STORY)
    code, data, err = _survey(root)
    assert code == 0 and data.get("run_id"), (data, err)
    run1 = data["run_id"]
    story_progress.step(
        root, run1, "implement", status="blocked", story=SECOND_STORY, attempt=1,
        method="implement", agent_type=plain, summary="implement blocked",
        blocked={"kind": "spec_gap", "reason": SECOND_STEP_REASON})
    story_progress.step(
        root, run1, "implement", status="done", story=SECOND_STORY, attempt=2,
        method="implement", agent_type=plain, summary="implement done")
    code, closed, cerr = _cli(root, "checkpoint", "feature", "--run", run1, "--json")
    assert code == 0 and _decisions(closed) == [], (closed, cerr)
    code, data, err = _survey(root)
    assert code == 0 and data.get("run_id"), (data, err)
    run2 = data["run_id"]
    story_progress.step(
        root, run2, "tests", status="blocked", story=STORY, method="failing-tests",
        blocked={"kind": "spec_gap", "reason": FIRST_STEP_REASON},
        summary="tests blocked")
    story_progress.step(
        root, run2, "implement", status="blocked", story=SECOND_STORY, attempt=1,
        method="implement", agent_type=walled, summary="implement blocked",
        blocked={"kind": "spec_gap", "reason": SECOND_STEP_REASON})
    code, closed, cerr = _cli(root, "checkpoint", "feature", "--run", run2, "--json")
    assert code == 0, (closed, cerr)
    assert _decisions(closed) == ["blocked.feature"], closed
    packet = _packet(root, cid, "blocked.feature")
    assert f"its own rule answers spec-gap.{SECOND_STORY} (step implement: {wall})" \
        in packet, packet
    assert SECOND_STEP_REASON not in packet, packet


def test_the_wall_asked_of_any_record_is_caught(tmp_path):
    """ORCH-1435 (W6)(iii), X1: the mirror of the world
    wall-at-the-last-attempt — attempt 1 the scenario-reviewer's, the final
    attempt the implementer's: the packet prints the implementer's plain
    reason and not the wall's line, the wall asked of the record whose
    reason the naming block prints and of no other. The worlds are the
    test's own making and hold what the docstring says, no more."""
    from .test_fix_feature_dead_end import SECOND_STORY, _second_story

    wall, earlier = "details are inside the holdout wall", "an earlier walled attempt"
    plain, walled = "vsdd-factory:implementer", "vsdd-factory:scenario-reviewer"
    root, cid = _world(tmp_path, "trivial", name="world-x1")
    _second_story(root, cid, SECOND_STORY)
    code, data, err = _survey(root)
    assert code == 0 and data.get("run_id"), (data, err)
    run = data["run_id"]
    story_progress.step(
        root, run, "tests", status="blocked", story=STORY, method="failing-tests",
        blocked={"kind": "spec_gap", "reason": FIRST_STEP_REASON}, summary="tests blocked")
    story_progress.step(
        root, run, "implement", status="blocked", story=SECOND_STORY, attempt=1,
        method="implement", agent_type=walled, summary="implement blocked",
        blocked={"kind": "spec_gap", "reason": earlier})
    story_progress.step(
        root, run, "implement", status="blocked", story=SECOND_STORY, attempt=2,
        method="implement", agent_type=plain, summary="implement blocked",
        blocked={"kind": "spec_gap", "reason": SECOND_STEP_REASON})
    code, closed, cerr = _cli(root, "checkpoint", "feature", "--run", run, "--json")
    assert code == 0, (closed, cerr)
    assert _decisions(closed) == ["blocked.feature"], closed
    packet = _packet(root, cid, "blocked.feature")
    assert f"its own rule answers spec-gap.{SECOND_STORY} (step implement: {SECOND_STEP_REASON})" \
        in packet, packet
    assert wall not in packet and earlier not in packet, packet


def test_a_read_that_finds_no_record_keeps_the_step_name_alone(tmp_path, monkeypatch):
    """ORCH-1435, sentence A's branch, the read that SUCCEEDS and finds no
    record of the step under the child's subject: the naming block's own
    read stood in inside ``_child_step_reason`` alone to answer ``[]`` with
    the stack guard of the failed-read test — the report's world F1 played
    here through the real survey and checkpoint — the second child's naming
    block carries the step's name alone: neither the walled record's reason
    nor the row's own words stands in the packet, for the wall cannot be
    asked and nothing was read to hold a reason. The worlds are the test's
    own making and hold what the docstring says, no more."""
    import inspect

    from vsdd.state import steps

    from .test_fix_feature_dead_end import SECOND_STORY, _second_story

    real = steps.steps_list

    def childless(*args, **kwargs):
        if any(frame.function == "_child_step_reason"
               for frame in inspect.stack()[:4]):
            return []
        return real(*args, **kwargs)

    root, cid = _world(tmp_path, "trivial", name="world-f1-no-record")
    _second_story(root, cid, SECOND_STORY)
    code, data, err = _survey(root)
    assert code == 0 and data.get("run_id"), (data, err)
    run = data["run_id"]
    story_progress.step(
        root, run, "tests", status="blocked", story=STORY, method="failing-tests",
        blocked={"kind": "spec_gap", "reason": FIRST_STEP_REASON},
        summary="tests blocked")
    story_progress.step(
        root, run, "implement", status="blocked", story=SECOND_STORY,
        method="implement", agent_type="vsdd-factory:scenario-reviewer",
        summary="implement blocked",
        blocked={"kind": "spec_gap", "reason": SECOND_STEP_REASON})
    monkeypatch.setattr(steps, "steps_list", childless)
    code, closed, cerr = _cli(root, "checkpoint", "feature", "--run", run,
                              "--json")
    assert code == 0, (closed, cerr)
    assert _decisions(closed) == ["blocked.feature"], closed
    packet = _packet(root, cid, "blocked.feature")
    assert f"its own rule answers spec-gap.{SECOND_STORY} (step implement)" \
        in packet, packet
    assert "(step implement: " not in packet, packet
    assert SECOND_STEP_REASON not in packet, packet
    # the child whose record the builder prints keeps the step's name
    # alone in its block; its reason stands once, in the builder's line
    assert f"its own rule answers spec-gap.{STORY} (step tests)" in packet, packet
    assert packet.count(FIRST_STEP_REASON) == 1, packet


def test_a_newer_attempt_between_the_reads_prints_the_own_read_alone(
        tmp_path, monkeypatch):
    """ORCH-1607, the third sister: the naming block's own read, later in one
    checkpoint than the read the row was built from, answering a NEWER
    attempt of the walled ``implement`` step — a plain agent's that holds no
    reason, added to the helper's read alone by the stand-in at
    ``steps.steps_list`` under the failed-read test's stack guard (the
    report of co-final-product-241-r2's world P07 through the real survey
    and checkpoint), once blocked with an empty reason and once needing a
    spike. The child's own block prints only what its own read gave it: the
    second child's line reads ``(step implement)`` where the read's record
    holds no reason and ``(step implement: a spike is owed)`` where it needs
    a spike, and no word of the walled record's reason stands in the packet
    on either tree. The worlds are the test's own making and hold what the
    docstring says, no more."""
    import copy
    import inspect

    from vsdd.state import steps

    from .test_fix_feature_dead_end import SECOND_STORY, _second_story

    walled = "vsdd-factory:scenario-reviewer"
    real = steps.steps_list

    for status, form_blocked in (("blocked", {"kind": "spec_gap", "reason": ""}),
                                 ("needs_spike", None)):
        def guarded(*args, **kwargs):
            if not any(frame.function == "_child_step_reason"
                       for frame in inspect.stack()[:4]):
                return real(*args, **kwargs)
            records = copy.deepcopy(real(*args, **kwargs))
            # One newer attempt, read once: the twins are gathered beside
            # the walk and joined once, after it — a twin answers the next
            # read as itself and feeds no twin of its own (the stand-in
            # answers a newer attempt a fixed number of times, never for
            # ever; appending inside the walk grew a twin of a twin at
            # every step and never ended).
            newer = []
            for record in records:
                if (record.get("step") or {}).get("name") != "implement":
                    continue
                twin = copy.deepcopy(record)
                walked = dict(twin.get("step") or {})
                walked["attempt"] = int(walked.get("attempt", 1) or 1) + 1
                twin["step"] = walked
                twin["agent_type"] = "vsdd-factory:implementer"
                twin["status"] = status
                if form_blocked is None:
                    twin.pop("blocked", None)
                else:
                    twin["blocked"] = dict(form_blocked)
                newer.append(twin)
            records.extend(newer)
            return records

        root, cid = _world(tmp_path, "trivial", name=f"world-1607-{status}")
        _second_story(root, cid, SECOND_STORY)
        code, data, err = _survey(root)
        assert code == 0 and data.get("run_id"), (data, err)
        run = data["run_id"]
        story_progress.step(
            root, run, "tests", status="blocked", story=STORY, method="failing-tests",
            blocked={"kind": "spec_gap", "reason": FIRST_STEP_REASON},
            summary="tests blocked")
        story_progress.step(
            root, run, "implement", status="blocked", story=SECOND_STORY,
            method="implement", agent_type=walled, summary="implement blocked",
            blocked={"kind": "spec_gap", "reason": SECOND_STEP_REASON})
        monkeypatch.setattr(steps, "steps_list", guarded)
        code, closed, cerr = _cli(root, "checkpoint", "feature", "--run", run,
                                  "--json")
        assert code == 0, (status, closed, cerr)
        assert _decisions(closed) == ["blocked.feature"], (status, closed)
        packet = _packet(root, cid, "blocked.feature")
        if status == "blocked":
            wanted = (f"its own rule answers spec-gap.{SECOND_STORY} "
                      f"(step implement)")
        else:
            wanted = (f"its own rule answers spec-gap.{SECOND_STORY} "
                      f"(step implement: a spike is owed)")
        assert wanted in packet, (status, packet)
        assert SECOND_STEP_REASON not in packet, (status, packet)


def test_a_walled_needs_spike_newer_attempt_answers_the_wall(
        tmp_path, monkeypatch):
    """ORCH-1795: the naming block's needs-spike answer is held for a plain
    record that needs a spike alone. A NEWER attempt of the walled
    ``implement`` step that is still the scenario reviewer's and needs a
    spike — with and without a blocked reason of its own, added to the
    helper's read alone by the failed-read test's stand-in at
    ``steps.steps_list`` under its stack guard (the twins gathered beside
    the walk and joined once) — answers the wall's line, never the row's
    words: the second child's line reads ``(step implement: details are
    inside the holdout wall)`` and no word of either reason — the walled
    record's or the newer attempt's own — stands in the packet. Measured on
    the base 2ccef32f through the real survey and checkpoint (the report of
    co-final-product-321's probe, plays/done-mark.json, the two
    ``needs_spike by scenario-reviewer`` forms). The worlds are the test's
    own making and hold what the docstring says, no more."""
    import copy
    import inspect

    from vsdd.state import steps

    from .test_fix_feature_dead_end import SECOND_STORY, _second_story

    walled = "vsdd-factory:scenario-reviewer"
    wall = "details are inside the holdout wall"
    newer_reason = "WALLED-NEWER the newer walled attempt's own reason"
    real = steps.steps_list

    for blocked_form, world in (({"kind": "spec_gap", "reason": newer_reason},
                                 "with-reason"), (None, "no-reason")):
        def guarded(*args, **kwargs):
            if not any(frame.function == "_child_step_reason"
                       for frame in inspect.stack()[:4]):
                return real(*args, **kwargs)
            records = copy.deepcopy(real(*args, **kwargs))
            # One newer attempt of the walled step, still the scenario
            # reviewer's, gathered beside the walk and joined once: it
            # answers the next read as itself and feeds no twin of its own.
            newer = []
            for record in records:
                if (record.get("step") or {}).get("name") != "implement":
                    continue
                twin = copy.deepcopy(record)
                walked = dict(twin.get("step") or {})
                walked["attempt"] = int(walked.get("attempt", 1) or 1) + 1
                twin["step"] = walked
                twin["agent_type"] = walled
                twin["status"] = "needs_spike"
                if blocked_form is None:
                    twin.pop("blocked", None)
                else:
                    twin["blocked"] = dict(blocked_form)
                newer.append(twin)
            records.extend(newer)
            return records

        root, cid = _world(tmp_path, "trivial", name=f"world-1795-{world}")
        _second_story(root, cid, SECOND_STORY)
        code, data, err = _survey(root)
        assert code == 0 and data.get("run_id"), (data, err)
        run = data["run_id"]
        story_progress.step(
            root, run, "tests", status="blocked", story=STORY, method="failing-tests",
            blocked={"kind": "spec_gap", "reason": FIRST_STEP_REASON},
            summary="tests blocked")
        story_progress.step(
            root, run, "implement", status="blocked", story=SECOND_STORY,
            method="implement", agent_type=walled, summary="implement blocked",
            blocked={"kind": "spec_gap", "reason": SECOND_STEP_REASON})
        monkeypatch.setattr(steps, "steps_list", guarded)
        code, closed, cerr = _cli(root, "checkpoint", "feature", "--run", run,
                                  "--json")
        assert code == 0, (world, closed, cerr)
        assert _decisions(closed) == ["blocked.feature"], (world, closed)
        packet = _packet(root, cid, "blocked.feature")
        wanted = (f"its own rule answers spec-gap.{SECOND_STORY} "
                  f"(step implement: {wall})")
        assert wanted in packet, (world, packet)
        assert "(step implement: a spike is owed)" not in packet, (world,
                                                                   packet)
        assert SECOND_STEP_REASON not in packet, (world, packet)
        if blocked_form is not None:
            assert newer_reason not in packet, (world, packet)


def test_a_plain_newer_attempt_done_failed_or_skipped_answers_no_words(
        tmp_path, monkeypatch):
    """ORCH-1795: the needs-spike answer is not asked of every status but
    ``blocked``. A NEWER attempt of the walled ``implement`` step that is a
    plain agent's and answers no question — ``done``, ``failed`` or
    ``skipped``, added to the helper's read alone by the failed-read test's
    stand-in at ``steps.steps_list`` under its stack guard (the twins
    gathered beside the walk and joined once) — leaves the brackets the
    step's name alone: ``(step implement)``, and the row's words ``a spike
    is owed`` stand nowhere in the packet, where the answer for every
    status would put an untrue sentence in a person's packet. Measured on
    the base 2ccef32f through the real survey and checkpoint (the report of
    co-final-product-321's probe, plays/done-mark.json, the ``done``,
    ``failed`` and ``skipped by implementer`` forms). The worlds are the
    test's own making and hold what the docstring says, no more."""
    import copy
    import inspect

    from vsdd.state import steps

    from .test_fix_feature_dead_end import SECOND_STORY, _second_story

    plain = "vsdd-factory:implementer"
    walled = "vsdd-factory:scenario-reviewer"
    real = steps.steps_list

    for status in ("done", "failed", "skipped"):
        def guarded(*args, **kwargs):
            if not any(frame.function == "_child_step_reason"
                       for frame in inspect.stack()[:4]):
                return real(*args, **kwargs)
            records = copy.deepcopy(real(*args, **kwargs))
            # One newer plain attempt that holds no question: gathered
            # beside the walk and joined once, it feeds no twin of its own.
            newer = []
            for record in records:
                if (record.get("step") or {}).get("name") != "implement":
                    continue
                twin = copy.deepcopy(record)
                walked = dict(twin.get("step") or {})
                walked["attempt"] = int(walked.get("attempt", 1) or 1) + 1
                twin["step"] = walked
                twin["agent_type"] = plain
                twin["status"] = status
                twin.pop("blocked", None)
                newer.append(twin)
            records.extend(newer)
            return records

        root, cid = _world(tmp_path, "trivial", name=f"world-1795-{status}")
        _second_story(root, cid, SECOND_STORY)
        code, data, err = _survey(root)
        assert code == 0 and data.get("run_id"), (data, err)
        run = data["run_id"]
        story_progress.step(
            root, run, "tests", status="blocked", story=STORY, method="failing-tests",
            blocked={"kind": "spec_gap", "reason": FIRST_STEP_REASON},
            summary="tests blocked")
        story_progress.step(
            root, run, "implement", status="blocked", story=SECOND_STORY,
            method="implement", agent_type=walled, summary="implement blocked",
            blocked={"kind": "spec_gap", "reason": SECOND_STEP_REASON})
        monkeypatch.setattr(steps, "steps_list", guarded)
        code, closed, cerr = _cli(root, "checkpoint", "feature", "--run", run,
                                  "--json")
        assert code == 0, (status, closed, cerr)
        assert _decisions(closed) == ["blocked.feature"], (status, closed)
        packet = _packet(root, cid, "blocked.feature")
        wanted = (f"its own rule answers spec-gap.{SECOND_STORY} "
                  f"(step implement)")
        assert wanted in packet, (status, packet)
        assert "a spike is owed" not in packet, (status, packet)
        assert SECOND_STEP_REASON not in packet, (status, packet)


def test_the_needs_spike_words_are_one_truth_in_row_and_own_read(
        tmp_path, monkeypatch):
    """CO-FINAL-PRODUCT-321-C1-2: the needs-spike words stand in two readers
    and this test ties them — ``unit_outcome._row_blocked_record`` composes
    the row's detail ``step <name>: a spike is owed`` from the record, and
    ``surveys.outcome._child_step_reason`` answers the record's own words
    for the same record (its ``steps_list`` read stood in to answer the
    record alone): the row's detail is the step's naming line over the own
    read's words, so a change of the words in one reader alone turns this
    test red. The record is the test's own making and holds what the
    docstring says, no more."""
    from vsdd.state import steps
    from vsdd.state import unit_outcome
    from vsdd.state.surveys import outcome

    record = {"step": {"name": "tests", "attempt": 1, "subject": STORY},
              "status": "needs_spike"}

    def one_record(*args, **kwargs):
        return [record]

    monkeypatch.setattr(steps, "steps_list", one_record)
    detail = unit_outcome._row_blocked_record([record])[3]
    own = outcome._child_step_reason(tmp_path, "run-tie", STORY, "tests")
    assert detail == f"step tests: {own}"


def test_the_builders_record_unreadable_answers_ok(tmp_path, monkeypatch):
    """CO-FINAL-PRODUCT-241-R2-C1-1: the builder's reader inside
    ``_printed_blocked`` failing — ``steps.final_records`` stood in with the
    failed-read test's stack guard, once for each of the store's typed
    errors, ``StoreError``, ``OSError`` and ``ValueError``, the report's
    world F1 played here through the real survey and checkpoint — the
    checkpoint answers ok with ``blocked.feature`` and the packet holds no
    walled reason, while the first child's plain reason stands twice: in
    the builder's line and in its own block, for the builder's record
    cannot be named. The worlds are the test's own making and hold what the
    docstring says, no more."""
    import inspect

    from vsdd.state import steps
    from vsdd.state.store import StoreError

    from .test_fix_feature_dead_end import SECOND_STORY, _second_story

    wall = "details are inside the holdout wall"
    real = steps.final_records

    def flaky(*args, **kwargs):
        if any(frame.function == "_printed_blocked"
               for frame in inspect.stack()[:4]):
            raise error_of_the_store
        return real(*args, **kwargs)

    for error_of_the_store in (StoreError("the store refuses"),
                               OSError("the store is dark"),
                               ValueError("the record is off")):
        root, cid = _world(tmp_path, "trivial",
                           name=f"world-printed-{error_of_the_store}")
        _second_story(root, cid, SECOND_STORY)
        code, data, err = _survey(root)
        assert code == 0 and data.get("run_id"), (data, err)
        run = data["run_id"]
        story_progress.step(
            root, run, "tests", status="blocked", story=STORY,
            method="failing-tests",
            blocked={"kind": "spec_gap", "reason": FIRST_STEP_REASON},
            summary="tests blocked")
        story_progress.step(
            root, run, "implement", status="blocked", story=SECOND_STORY,
            method="implement", agent_type="vsdd-factory:scenario-reviewer",
            summary="implement blocked",
            blocked={"kind": "spec_gap", "reason": SECOND_STEP_REASON})
        monkeypatch.setattr(steps, "final_records", flaky)
        code, closed, cerr = _cli(root, "checkpoint", "feature", "--run", run,
                                  "--json")
        assert code == 0, (error_of_the_store, closed, cerr)
        assert _decisions(closed) == ["blocked.feature"], (error_of_the_store,
                                                           closed)
        packet = _packet(root, cid, "blocked.feature")
        assert f"its own rule answers spec-gap.{SECOND_STORY} " \
            f"(step implement: {wall})" in packet, (error_of_the_store, packet)
        assert SECOND_STEP_REASON not in packet, (error_of_the_store, packet)
        # where the builder's record cannot be named, the first child's
        # plain reason stands twice: the builder's line and its own block
        assert packet.count(FIRST_STEP_REASON) == 2, (error_of_the_store,
                                                      packet)
