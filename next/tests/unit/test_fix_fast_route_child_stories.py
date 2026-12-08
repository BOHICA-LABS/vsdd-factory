"""ORCH-600 and ORCH-594: the fast-route feature run's children and the
verify frame's fix stories are assessed by the ``child_stories`` row.

Red first on the base c669c294 (2026-12-05, played through the landed
builders of the dead-end test, in process, no real claude): a fast-route
feature run whose child's delivery awaits a merge opens no ``merge.<story>``,
the second run opens ``blocked.feature`` by the frame's stuck rule, and a
delivered child's closure stays open with no stage (ORCH-594). The bound:
one stop opens one decision — a child whose own assessment would stop is
left to the frame's ``blocked.<frame>``.

The second round holds the ruling of way (b) and ORCH-665: the answer row
and the survey's stop serve the feature frame of a fast route and the
verify frame alone, so a wave and a maintain run answer as on the base
(the landed tests hold unedited); and a run in whose window a child of the
frame gained a stage entry breaks the frame's runless streak, so the run
that merges a child after the person's approval is not counted when the
wait ends. The tests control the clock: the store's ``now`` stands in for
by a counter of whole seconds (one tick per call), never a sleep.
"""

from __future__ import annotations

import itertools
import json
from datetime import datetime, timezone

import pytest

from . import survey_build_project as sbp
from .test_fix_feature_dead_end import (
    SECOND_STORY,
    STORY,
    _cli,
    _person_cli,
    _survey,
    _world,
)

from vsdd.state.cycles import closure_read, closure_update
from vsdd.state.decisions import decision_read, decisions_list, settle_decision
from vsdd.state.store import StoreRefused


@pytest.fixture
def clock_whole_seconds(monkeypatch):
    """The store's clock stood in for by a counter of whole seconds: one
    tick per ``now()`` call from a fixed epoch, so a run's start and a
    stage entry's ``at`` never share a second across rounds and the windows
    of ``outcome._child_streak`` are exact. The store's ``datetime`` is
    replaced, so every module's bound ``now`` — ``runs``, ``locks``,
    ``cycles``, the surveys' — ticks the same counter; the store's stamps
    are whole seconds (``state/store.py::now``), the same format."""
    import vsdd.state.store as store_mod

    counter = itertools.count()

    class _FrozenDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls.fromtimestamp(1_733_700_000 + next(counter),
                                     tz=tz or timezone.utc)

    monkeypatch.setattr(store_mod, "datetime", _FrozenDatetime)
    return _FrozenDatetime


def _status_of(root, ident: str) -> str:
    from vsdd.state.decisions import decision_status

    try:
        return decision_status(root, ident)
    except StoreRefused:
        return "ABSENT"


def _round(root, cid, workflow: str = "feature"):
    """One survey (whose run id the answer carries) and its checkpoint; the
    checkpoint's parsed answer comes back."""
    code, data, err = _survey(root) if workflow == "feature" else _verify_survey(root)
    run = str(data.get("run_id", "") or "")
    if workflow != "feature":
        code2, out, err2 = _cli(root, "checkpoint", workflow, "--run", run, "--json")
        return run, code2, out, err2
    assert code == 0, f"the feature survey refused: {code} {data} {err}"
    code2, out, err2 = _cli(root, "checkpoint", "feature", "--run", run, "--json")
    return run, code2, out, err2


def _verify_survey(root):
    """A verify survey does not run in this world; the run is opened as the
    fix-story relay leaves it (the fix story was admitted by the run)."""
    from vsdd.state.runs import run_open

    record = run_open(root, workflow="verify", cycle=_VERIFY_CYCLE[0],
                      session="sess-ffrcs", stories=[STORY])
    return 0, {"run_id": str(record["id"])}, ""


_VERIFY_CYCLE = [""]


# ------------------------------------------------------------- the cases ---


def test_a_childs_wait_opens_its_merge_decision(tmp_path):
    """The entry's (g), first case: a fast-route feature run whose child's
    delivery awaits a merge opens ``merge.<story>`` with the delivery's
    patch id as its digest, its dependencies and its pull request, and the
    checkpoint answers ``needs_human``."""
    root, cid = _world(tmp_path, "bugfix")
    sbp.await_merge(root, cid, STORY, detail="waits for a person's merge decision: "
                                            "protected path .github/workflows/ci.yml",
                    patch_id="patch-7", dependencies=["S-9.00"], pr="prs/7")
    _VERIFY_CYCLE[0] = cid
    _run, code, out, err = _round(root, cid)
    assert code == 0, f"the checkpoint refused: {out} {err}"
    assert out["status"] == "needs_human", out
    named = [row["id"] for row in out.get("decisions", [])]
    assert f"merge.{STORY}" in named, (named, out)

    record = decision_read(root, f"merge.{STORY}@{cid}")
    assert record["status"] == "open", record
    assert record["digest"] == "patch-7", record
    assert list(record.get("dependencies") or []) == ["S-9.00"], record
    assert record.get("ref") == "prs/7", record
    assert _status_of(root, f"blocked.feature@{cid}") == "ABSENT", record


def test_the_second_run_opens_no_blocked_frame(tmp_path):
    """The entry's (g), second case: with the child's merge decision open the
    frame's stuck rule counts nothing — a second run's checkpoint answers
    ``needs_human`` again and opens no ``blocked.<frame>``."""
    from vsdd.state.runs import run_open

    root, cid = _world(tmp_path, "bugfix")
    sbp.await_merge(root, cid, STORY)
    _run, code, out, err = _round(root, cid)
    assert code == 0, (out, err)
    assert out["status"] == "needs_human", out
    assert _status_of(root, f"blocked.feature@{cid}") == "ABSENT", out
    # A second run of the frame — the next survey's, or this one retaken —
    # answers as the first: the child's wait is the stop, nothing else.
    second = run_open(root, workflow="feature", cycle=cid, session="sess-ffrcs",
                      stories=[STORY])
    code2, out2, err2 = _cli(root, "checkpoint", "feature", "--run", second["id"],
                             "--json")
    assert code2 == 0, (out2, err2)
    assert out2["status"] == "needs_human", out2
    named = [row["id"] for row in out2.get("decisions", [])]
    assert f"merge.{STORY}" in named, (named, out2)
    assert _status_of(root, f"blocked.feature@{cid}") == "ABSENT", out2


def test_the_persons_approval_and_a_later_run_deliver_the_child(tmp_path):
    """The entry's (g), third case: the person's
    ``vsdd decide merge.<story> approve`` is taken, and the later run — the
    delivery merged — closes the child at its delivery."""
    root, cid = _world(tmp_path, "bugfix")
    sbp.await_merge(root, cid, STORY, patch_id="patch-1")
    _round(root, cid)
    settle_decision(root, f"merge.{STORY}@{cid}", "approve", [], "", "person-ffrcs")
    # the person's merge: the delivery's records as a real merge leaves them
    sbp.deliver(root, cid, STORY)
    _run, code, out, err = _round(root, cid)
    closure = closure_read(root, cid, "story", STORY) or {}
    assert closure.get("state") == "closed", (closure, out)
    assert closure.get("position") == "delivered", closure
    assert "deliver" in (closure.get("stages") or {}), closure
    assert (closure.get("stages") or {})["deliver"].get("sha") == "merged-1", closure


def test_a_rejected_merge_descopes_the_child(tmp_path):
    """The entry's (g), fourth case: a rejected ``merge`` decision descopes
    the child, as the wave's are."""
    root, cid = _world(tmp_path, "bugfix")
    sbp.await_merge(root, cid, STORY)
    _round(root, cid)
    settle_decision(root, f"merge.{STORY}@{cid}", "reject", [], "", "person-ffrcs")
    _run, code, out, err = _round(root, cid)
    closure = closure_read(root, cid, "story", STORY) or {}
    assert closure.get("descoped") == f"merge.{STORY}@{cid}", (closure, out)
    assert _status_of(root, f"merge.{STORY}@{cid}") == "rejected"


def test_a_delivered_child_closes_under_its_own_closure(tmp_path):
    """ORCH-594: a delivered child's closure reads closed, delivered, with
    its stages, and the feature closure keeps the frame's stages alone — the
    child's deliver entry is not filed under the frame's closure."""
    root, cid = _world(tmp_path, "bugfix", merged=True)
    _VERIFY_CYCLE[0] = cid
    _run, code, out, err = _round(root, cid)
    assert code == 0, (out, err)
    closure = closure_read(root, cid, "story", STORY) or {}
    assert closure.get("state") == "closed", (closure, out)
    assert closure.get("position") == "delivered", closure
    stages = closure.get("stages") or {}
    assert stages.get("deliver", {}).get("sha") == "merged-1", stages
    frame = closure_read(root, cid, "feature", "") or {}
    assert (frame.get("stages") or {}).get("deliver", {}).get("sha") != "merged-1", frame


def test_a_childs_blocked_step_opens_the_frames_one_decision(tmp_path):
    """The bound, measured on the base too: a child's stop on a fast route
    opens the frame's ``blocked.<frame>`` and no second decision of the
    child's."""
    root, cid = _world(tmp_path, "bugfix")
    for _ in (1, 2):
        _round(root, cid)
    pairs = decisions_list(root, cycle=cid)
    ids = sorted(q.split("@", 1)[0] for q, _r in pairs)
    assert ids == ["blocked.feature"], ids
    child = closure_read(root, cid, "story", STORY) or {}
    assert not child.get("decision"), child


def test_a_standard_route_feature_run_answers_as_on_the_base(tmp_path):
    """The bound: a standard-route feature run admits no stories, and the
    row is a no-op there — no decision of the child's opens and the child's
    closure stays as the base keeps it (the frame's own review-verdict note
    is the machine's, on the base too)."""
    root, cid = _world(tmp_path, "standard")
    _VERIFY_CYCLE[0] = cid
    _run, code, out, err = _round(root, cid)
    assert out["status"] == "partial", (out, err)
    assert out.get("decisions") == [], out
    assert "no_result" in str(out.get("error", "")), out
    closure = closure_read(root, cid, "story", STORY) or {}
    assert closure.get("state") == "open", closure
    assert _status_of(root, f"merge.{STORY}@{cid}") == "ABSENT"


def test_the_verify_frames_fix_story_closes(tmp_path):
    """ORCH-594's second sighting: the verify run's record holds its fix
    stories, and the frame's checkpoint closes a delivered fix story under
    the story's own closure, with its stages."""
    root, cid = _world(tmp_path, "bugfix", merged=True)
    _VERIFY_CYCLE[0] = cid
    sbp.admit(root, cid, STORY, admitted_by="plan")
    _run, code, out, err = _round(root, cid, workflow="verify")
    closure = closure_read(root, cid, "story", STORY) or {}
    assert closure.get("state") == "closed", (closure, out, err)
    assert closure.get("position") == "delivered", closure
    assert (closure.get("stages") or {}).get("deliver", {}).get("sha") == "merged-1", closure


def test_the_surveys_stops_for_the_open_merge(tmp_path):
    """The entry's (e): while a child's merge decision is open the next
    feature survey stops for it, and ``vsdd status --json`` names
    ``merge.<story>`` as what waits."""
    root, cid = _world(tmp_path, "bugfix")
    sbp.await_merge(root, cid, STORY)
    _round(root, cid)
    code, data, err = _survey(root)
    assert code == 1, f"the second survey did not stop: {code} {data} {err}"
    assert f"merge.{STORY}" in str(data.get("error", "")), (data, err)

    _code, status, s_err = _cli(root, "status", "--json")
    next_step = status.get("next") or {}
    assert next_step.get("kind") == "human", (status, s_err)
    decisions = list((next_step.get("args") or {}).get("decisions") or [])
    assert f"merge.{STORY}" in decisions, (status, s_err)


# ------------------------------------------- the confirm's round-two cases ---


def test_a_rejected_child_leaves_the_frame_free_to_stop(tmp_path):
    """C1-1: after the person rejects the child's merge the frame's stuck
    rule counts again — a descoped child, and a closed one, are no live
    waiters, so ``blocked.feature`` opens, the next survey stops for it and
    ``vsdd status`` names it."""
    root, cid = _world(tmp_path, "bugfix")
    sbp.await_merge(root, cid, STORY)
    _round(root, cid)
    code, data, err = _person_cli(root, "decide", f"merge.{STORY}", "reject")
    assert code == 0, (data, err)
    assert _status_of(root, f"merge.{STORY}@{cid}") == "rejected", (data, err)
    # the descope round: the row takes the story out on the rejected merge,
    # and the freed stuck rule opens blocked.<frame> in that very checkpoint
    _round(root, cid)
    closure = closure_read(root, cid, "story", STORY) or {}
    assert closure.get("descoped") == f"merge.{STORY}@{cid}", closure
    assert _status_of(root, f"blocked.feature@{cid}") == "open", closure
    code, data, err = _survey(root)
    assert code == 1, f"the survey did not stop for blocked.feature: {data} {err}"
    assert "blocked.feature" in str(data.get("error", "")), (data, err)
    _code, status, s_err = _cli(root, "status", "--json")
    next_step = status.get("next") or {}
    assert next_step.get("kind") == "human", (status, s_err)
    decisions = list((next_step.get("args") or {}).get("decisions") or [])
    assert "blocked.feature" in decisions, (status, s_err)


def test_the_persons_approval_is_taken_through_the_command(tmp_path):
    """C1-3 (1): the person's ``vsdd decide merge.<story> approve`` — typed
    through the command line, not the store — is taken."""
    root, cid = _world(tmp_path, "bugfix")
    sbp.await_merge(root, cid, STORY)
    _round(root, cid)
    code, data, err = _person_cli(root, "decide", f"merge.{STORY}", "approve")
    assert code == 0, (data, err)
    assert _status_of(root, f"merge.{STORY}@{cid}") == "approved", (data, err)


def test_a_commit_after_the_approval_reopens_the_merge(tmp_path):
    """C1-3 (1): ``merge.<story>`` approved, and one more commit awaiting a
    merge again, opens the decision once more with the new patch's digest."""
    root, cid = _world(tmp_path, "bugfix")
    sbp.await_merge(root, cid, STORY, patch_id="patch-1")
    _round(root, cid)
    code, data, err = _person_cli(root, "decide", f"merge.{STORY}", "approve")
    assert code == 0, (data, err)
    # a checkpoint with no new commit: approved for this patch, the
    # decision stands approved, reopened by nothing
    _run_mid, cp_mid, out_mid, err_mid = _round(root, cid)
    record = decision_read(root, f"merge.{STORY}@{cid}")
    assert record["status"] == "approved", (record, out_mid, err_mid)
    assert record["digest"] == "patch-1", record
    from vsdd.state.store import now as now_stamp

    sbp.await_merge(root, cid, STORY, patch_id="patch-2", at=now_stamp())
    _run, cp_code, out, cp_err = _round(root, cid)
    record = decision_read(root, f"merge.{STORY}@{cid}")
    assert record["status"] == "open", (record, out, cp_err)
    assert record["digest"] == "patch-2", record


def test_a_wave_answers_as_on_the_base(tmp_path):
    """The ruling of way (b) over C1-2: the spare and the two rows serve
    the feature frame of a fast route and the verify frame alone, so a
    wave answers as on the base c669c294 — a wave of two stories whose
    first waits still admits both in its next survey, a closed wave's
    waiting merge holds no later wave, and a wave of one whose story waits
    is counted by its own stuck rule at the second run. Red first on the
    sealed commit: the wave surveys exited 1 for the waiting merge and no
    ``blocked.<wave>`` opened."""
    from vsdd.state.runs import run_open, run_read
    from tests.unit.survey_plan_project import caller_key

    # (1) a wave of two stories whose first waits: the first survey admits
    # both, the checkpoint opens the waiting merge and lists it, and the
    # second wave survey exits 0 and its units hold both stories.
    from .story_ready import _story_file

    root = sbp.make(tmp_path / "two-stories")
    sbp.plan_waves(root, {"w1": [STORY, SECOND_STORY]})
    _story_file(root, SECOND_STORY, cycle=sbp.CYCLE)
    sbp.admit(root, sbp.CYCLE, STORY)
    sbp.admit(root, sbp.CYCLE, SECOND_STORY)
    sbp.await_merge(root, sbp.CYCLE, STORY, detail="waits for a person",
                    patch_id="patch-7")
    code, out, err = sbp.vsdd(root, "survey", "wave", "--subject", "w1",
                              "--json", key=caller_key(root))
    assert code == 0, err
    first = json.loads(out) if out.strip() else {}
    admitted = run_read(root, first["run_id"]) or {}
    assert sorted(admitted.get("stories", [])) == sorted([STORY, SECOND_STORY]), admitted
    cp_code, cp_out, cp_err = _cli(root, "checkpoint", "wave", "--run",
                                   first["run_id"], "--json")
    named = [row["id"] for row in cp_out.get("decisions", [])]
    assert f"merge.{STORY}" in named, (named, cp_out, cp_err)
    assert _status_of(root, f"merge.{STORY}@{sbp.CYCLE}") == "open", cp_out

    code, out, err = sbp.vsdd(root, "survey", "wave", "--subject", "w1",
                              "--json", key=caller_key(root))
    assert code == 0, f"the second wave survey stopped: {out} {err}"
    second = json.loads(out) if out.strip() else {}
    taken = run_read(root, second["run_id"]) or {}
    assert sorted(taken.get("stories", [])) == sorted([STORY, SECOND_STORY]), taken

    # (2) the first wave closed while its story's merge is still open: a
    # second wave of one other story surveys on, its run holds that story.
    root2 = sbp.make(tmp_path / "next-wave")
    sbp.plan_waves(root2, {"w1": [STORY], "w2": [SECOND_STORY]})
    _story_file(root2, SECOND_STORY, cycle=sbp.CYCLE)
    sbp.admit(root2, sbp.CYCLE, STORY)
    sbp.admit(root2, sbp.CYCLE, SECOND_STORY)
    sbp.await_merge(root2, sbp.CYCLE, STORY, patch_id="patch-7")
    code, out, err = sbp.vsdd(root2, "survey", "wave", "--subject", "w1",
                              "--json", key=caller_key(root2))
    assert code == 0, err
    w1 = json.loads(out) if out.strip() else {}
    cp_code, cp_out, cp_err = _cli(root2, "checkpoint", "wave", "--run",
                                   w1["run_id"], "--json")
    assert _status_of(root2, f"merge.{STORY}@{sbp.CYCLE}") == "open", (cp_out, cp_err)
    sbp.wave_closed(root2, "w1")
    code, out, err = sbp.vsdd(root2, "survey", "wave", "--subject", "w2",
                              "--json", key=caller_key(root2))
    assert code == 0, f"the w2 survey stopped for w1's merge: {out} {err}"
    w2 = json.loads(out) if out.strip() else {}
    taken = run_read(root2, w2["run_id"]) or {}
    assert taken.get("stories", []) == [SECOND_STORY], taken

    # (3) a wave of one whose story waits, a second run of it opened by
    # hand: the stuck rule counts a wave's run again, and
    # ``blocked.<wave>`` opens beside the open merge as on the base. The
    # answer lists the decisions this checkpoint opened and nothing more.
    root3 = sbp.make(tmp_path / "one-story")
    sbp.plan_waves(root3, {"w1": [STORY]})
    sbp.admit(root3, sbp.CYCLE, STORY)
    sbp.await_merge(root3, sbp.CYCLE, STORY, patch_id="patch-7")
    code, out, err = sbp.vsdd(root3, "survey", "wave", "--subject", "w1",
                              "--json", key=caller_key(root3))
    assert code == 0, err
    lonely = json.loads(out) if out.strip() else {}
    cp_code, cp_out, cp_err = _cli(root3, "checkpoint", "wave", "--run",
                                   lonely["run_id"], "--json")
    assert _status_of(root3, f"merge.{STORY}@{sbp.CYCLE}") == "open", (cp_out, cp_err)
    second = run_open(root3, workflow="wave", cycle=sbp.CYCLE, subject="w1",
                      session="sess-ffrcs", stories=[STORY])
    cp2_code, cp2_out, cp2_err = _cli(root3, "checkpoint", "wave", "--run",
                                      second["id"], "--json")
    assert _status_of(root3, f"blocked.w1@{sbp.CYCLE}") == "open", (cp2_out, cp2_err)
    assert _status_of(root3, f"merge.{STORY}@{sbp.CYCLE}") == "open", cp2_out
    named = [row["id"] for row in cp2_out.get("decisions", [])]
    assert named == ["blocked.w1"], (named, cp2_out)

    # (4) a wave whose story merges in the second run: the child's own
    # entry is no progress of the wave's stuck rule — blocked.<wave> opens
    # at that very round, as on the base, where the wave's rule reads the
    # wave's own closures alone.
    root4 = sbp.make(tmp_path / "wave-child-entry")
    sbp.plan_waves(root4, {"w1": [STORY]})
    sbp.admit(root4, sbp.CYCLE, STORY)
    sbp.await_merge(root4, sbp.CYCLE, STORY, patch_id="patch-7")
    code, out, err = sbp.vsdd(root4, "survey", "wave", "--subject", "w1",
                              "--json", key=caller_key(root4))
    assert code == 0, err
    lone = json.loads(out) if out.strip() else {}
    _cp_code, _cp_out, cp_err = _cli(root4, "checkpoint", "wave", "--run",
                                     lone["run_id"], "--json")
    code, data, d_err = _person_cli(root4, "decide", f"merge.{STORY}", "approve")
    assert code == 0, (data, d_err)
    sbp.deliver(root4, sbp.CYCLE, STORY, patch_id="patch-7")
    again = run_open(root4, workflow="wave", cycle=sbp.CYCLE, subject="w1",
                     session="sess-ffrcs", stories=[STORY])
    _cli(root4, "checkpoint", "wave", "--run", again["id"], "--json")
    assert _status_of(root4, f"blocked.w1@{sbp.CYCLE}") == "open"


def test_the_verify_frames_open_merge_and_its_ready_stop(tmp_path):
    """C1-3 (2): the verify checkpoint answers ``needs_human`` for a fix
    story's open merge, the route's child-wait reading names it, and — a fix
    story admitted but neither delivered nor descoped — the verify survey
    stops at ``verify_ready`` before the hold row answers."""
    from vsdd.state.route import _held_by_decision
    from vsdd.state.runs import run_open

    root, cid = _world(tmp_path, "bugfix")
    sbp.await_merge(root, cid, STORY)
    record = run_open(root, workflow="verify", cycle=cid, session="sess-ffrcs",
                      stories=[STORY])
    _code, out, err = _cli(root, "checkpoint", "verify", "--run", record["id"],
                           "--json")
    assert out["status"] == "needs_human", (out, err)
    named = [row["id"] for row in out.get("decisions", [])]
    assert f"merge.{STORY}" in named, (named, out)
    held = _held_by_decision(root, {"kind": "workflow", "command": "verify",
                                    "args": {}})
    assert held["kind"] == "human", held
    assert f"merge.{STORY}" in held["args"]["reason"], held

    root2, cid2 = _world(tmp_path, "bugfix", name="verify-ready")
    sbp.admit(root2, cid2, STORY)
    code, data, err = _cli(root2, "survey", "verify", "--json")
    assert code == 1, (data, err)
    assert "neither delivered nor descoped" in str(data.get("error", "")), data


def test_the_frame_spares_a_run_while_the_childs_pointer_holds(tmp_path):
    """C1-3 (3): ``_child_waits``'s closure-pointer clause — a child whose
    closure names an open decision of its own spares the frame's stuck rule
    (the child's decision is the one stop)."""
    from vsdd.state.cycles import closure_update
    from vsdd.state.surveys.packet import open_unit_decision

    root, cid = _world(tmp_path, "bugfix")
    open_unit_decision(
        root, cycle=cid, kind="blocked", unit=STORY,
        detail={"reason": "stuck", "summary": "the child's own stop",
                "detail": "blocked.S-9.01"},
    )
    closure_update(root, cid, "story", STORY,
                   lambda record: record.update({"decision": f"blocked.{STORY}"}))
    for _ in (1, 2):
        _round(root, cid)
    assert _status_of(root, f"blocked.{STORY}@{cid}") == "open"
    assert _status_of(root, f"blocked.feature@{cid}") == "ABSENT"


def test_a_vanished_decision_record_is_opened_afresh(tmp_path):
    """C1-3 (3): the child-stories row's refused read — no record of the
    child's merge decision at all — names no fault and opens the decision
    afresh, and the answer still tells the person the wait is theirs."""
    from vsdd.state.cycles import cycle_dir

    root, cid = _world(tmp_path, "bugfix")
    sbp.await_merge(root, cid, STORY, patch_id="patch-9")
    _round(root, cid)
    (cycle_dir(root, cid) / "decisions" / f"merge.{STORY}.json").unlink()
    _run, code, out, err = _round(root, cid)
    assert _status_of(root, f"merge.{STORY}@{cid}") == "open", (out, err)
    record = decision_read(root, f"merge.{STORY}@{cid}")
    assert record["digest"] == "patch-9", record
    assert out["status"] == "needs_human", (out, err)
    named = [row["id"] for row in out.get("decisions", [])]
    assert f"merge.{STORY}" in named, (named, out)


def test_the_features_waiting_child_answers_and_the_refused_read_passes(
        tmp_path, monkeypatch):
    """C2-2 and C1-3 (3): the answer row serves the feature frame — the
    run's waiting fix turns the answer ``needs_human`` with the decision
    listed; a refused read passes over the story silently (no status
    keyed, no error — ``not ctx2.errors``); and ``child_merges_hold``'s
    failed read of the waiting children is named in the answer's errors."""
    import vsdd.state.decisions as decisions_mod
    from vsdd.state.surveys import Ctx, tables
    from vsdd.state.surveys.row_units import child_merges_wait
    from vsdd.state.store import StoreError

    root, cid = _world(tmp_path, "bugfix")
    sbp.await_merge(root, cid, STORY)
    from vsdd.state.decisions import decision_open

    decision_open(root, cycle=cid, kind="merge", subject=STORY,
                  packet="# the fix waits to merge")
    frame = tables()[0]["feature"]
    ctx = Ctx(root=root, frame=frame, cycle=cid, subject="", run_id="r-ffrcs")
    ctx.run = {"stories": [STORY]}
    child_merges_wait(ctx)
    assert ctx.output.get("status") == "needs_human", ctx.output
    named = [row["id"] for row in ctx.output.get("decisions", [])]
    assert f"merge.{STORY}" in named, (named, ctx.output)

    def _refused(project, ident):
        raise StoreRefused("unknown", f"no decision {ident!r}")

    monkeypatch.setattr(decisions_mod, "decision_status", _refused)
    ctx2 = Ctx(root=root, frame=frame, cycle=cid, subject="", run_id="r-ffrcs")
    ctx2.run = {"stories": [STORY]}
    child_merges_wait(ctx2)
    assert "status" not in ctx2.output, ctx2.output
    assert not ctx2.errors, ctx2.errors

    import vsdd.state.surveys.row_units as row_units_mod
    from vsdd.state.surveys.row_units import child_merges_hold

    def _broken(root_, cycle_, workflow_):
        raise StoreError("corrupt", "the run record does not parse")

    monkeypatch.setattr(row_units_mod, "waiting_child", _broken)
    ctx3 = Ctx(root=root, frame=tables()[0]["feature"], cycle=cid, subject="",
               run_id="r-ffrcs")
    child_merges_hold(ctx3)
    assert any("the waiting children cannot be read" in str(e)
               for e in ctx3.errors), ctx3.errors


def test_the_maintains_waiting_fix_answers_the_batch_alone(tmp_path):
    """C2-2: the maintain run whose fix waits answers with its batch
    ``merge.maintain`` listed ALONE (D3 of plan widen/wave-4/wf-maintain.md
    3.6: the answer and the notification name one decision) — the story's
    own waiting ``merge.<story>`` is named beside it no more, for the
    answer row serves the feature and the verify frames. Red first on the
    sealed commit: the answer listed ``['merge.maintain',
    'merge.<story>']`` there, which broke the landed
    ``test_wf_maintain_batch.test_mb_states_none_and_open``."""
    from vsdd.state.decisions import decision_open
    from vsdd.state.surveys import Ctx, tables
    from vsdd.state.surveys.row_units import child_merges_wait, story_less_merges

    root, cid = _world(tmp_path, "bugfix")
    sbp.await_merge(root, cid, STORY)
    decision_open(root, cycle=cid, kind="merge", subject=STORY,
                  packet="# the fix waits to merge")
    decision_open(root, cycle=cid, kind="merge", subject="maintain",
                  packet="# the maintain batch waits to merge")
    frame = tables()[0]["maintain"]
    ctx = Ctx(root=root, frame=frame, cycle=cid, subject="", run_id="r-ffrcs")
    ctx.run = {"stories": [STORY]}
    story_less_merges(ctx)
    child_merges_wait(ctx)
    assert ctx.output.get("status") == "needs_human", ctx.output
    named = [row["id"] for row in ctx.output.get("decisions", [])]
    assert named == ["merge.maintain"], (named, ctx.output)


# ----------------------------------------------------- ORCH-665's six cases ---
# Each test controls the clock with the ``clock_whole_seconds`` fixture: the
# store's ``now`` is a counter of whole seconds, one tick per call, so no two
# rounds share a second and the windows of ``_child_streak`` are exact.


def test_the_run_after_the_approval_answers_done(tmp_path, clock_whole_seconds):
    """ORCH-665 (1): a fast-route child waits in a run that adds no stage of
    the frame's; the person's approve, the delivery merged: the next round
    answers ``done`` with ``verify`` next and opens no ``blocked.feature`` —
    the run that was spared while the child waited is not counted when the
    wait ends by a merge. Red first on the sealed commit: it answered
    ``blocked`` with ``blocked.feature``."""
    root, cid = _world(tmp_path, "bugfix")
    sbp.await_merge(root, cid, STORY, patch_id="patch-1")
    _round(root, cid)
    code, data, err = _person_cli(root, "decide", f"merge.{STORY}", "approve")
    assert code == 0, (data, err)
    sbp.deliver(root, cid, STORY, patch_id="patch-1")
    _run, cp_code, out, cp_err = _round(root, cid)
    assert _status_of(root, f"blocked.feature@{cid}") == "ABSENT", (out, cp_err)
    assert out["status"] == "done", (out, cp_err)
    assert "verify" in json.dumps(out.get("next", {})), out.get("next")


def test_each_childs_merge_after_its_own_approval_is_progress(tmp_path,
                                                              clock_whole_seconds):
    """ORCH-665 (2): two children, each waiting in a run of its own, each
    approved and merged: the third round answers ``done`` and opens no
    ``blocked.feature`` — the second story's merge is progress to the frame
    as the first's was. Red first on the sealed commit."""
    root, cid = _world(tmp_path, "bugfix")
    from .test_fix_feature_dead_end import _second_story

    _second_story(root, cid, SECOND_STORY)
    sbp.await_merge(root, cid, STORY, patch_id="patch-1")
    sbp.await_merge(root, cid, SECOND_STORY, patch_id="patch-2")
    _round(root, cid)
    code, data, err = _person_cli(root, "decide", f"merge.{STORY}", "approve")
    assert code == 0, (data, err)
    sbp.deliver(root, cid, STORY, patch_id="patch-1")
    # the second run: the second child's merge is still open, so the survey
    # stops for it (the ruling keeps that) and the run is opened by hand
    from vsdd.state.runs import run_open

    second = run_open(root, workflow="feature", cycle=cid, session="sess-ffrcs",
                      stories=[STORY, SECOND_STORY])
    _code, out, err = _cli(root, "checkpoint", "feature", "--run",
                           second["id"], "--json")
    code, data, err = _person_cli(root, "decide", f"merge.{SECOND_STORY}",
                                  "approve")
    assert code == 0, (data, err)
    sbp.deliver(root, cid, SECOND_STORY, patch_id="patch-2")
    _run, cp_code, out, cp_err = _round(root, cid)
    assert _status_of(root, f"blocked.feature@{cid}") == "ABSENT", (out, cp_err)
    assert out["status"] == "done", (out, cp_err)


def test_a_reopened_merge_is_progress_at_its_second_approval(tmp_path,
                                                             clock_whole_seconds):
    """ORCH-665 (3): a commit after the approval reopens the merge, the
    second approval and the merge: the next round opens no
    ``blocked.feature`` — the reopened wait spares its run and its merge
    breaks the streak as a first merge would. Red first on the sealed
    commit."""
    from vsdd.state.store import now as now_stamp

    root, cid = _world(tmp_path, "bugfix")
    sbp.await_merge(root, cid, STORY, patch_id="patch-1")
    _round(root, cid)
    code, data, err = _person_cli(root, "decide", f"merge.{STORY}", "approve")
    assert code == 0, (data, err)
    sbp.await_merge(root, cid, STORY, patch_id="patch-2", at=now_stamp())
    _run, cp_code, out, cp_err = _round(root, cid)
    record = decision_read(root, f"merge.{STORY}@{cid}")
    assert record["status"] == "open", (record, out, cp_err)
    assert record["digest"] == "patch-2", record
    code, data, err = _person_cli(root, "decide", f"merge.{STORY}", "approve")
    assert code == 0, (data, err)
    sbp.deliver(root, cid, STORY, patch_id="patch-2")
    _run, cp_code, out, cp_err = _round(root, cid)
    assert _status_of(root, f"blocked.feature@{cid}") == "ABSENT", (out, cp_err)
    assert out["status"] == "done", (out, cp_err)


def test_the_streak_counts_from_the_run_after_the_childs_entry(
        tmp_path, clock_whole_seconds):
    """ORCH-665 (4), the bound: the first child waits, is approved and
    merged; the second child never gains anything. The round that closes
    the first opens no ``blocked.feature``, the next round none, and the
    round after that opens ``blocked.feature`` with '2 runs without a stage
    entry and without a decision' — the streak counts from the run after
    the child's entry. Red first on the sealed commit: ``blocked.feature``
    opened in the round that closes the first already."""
    root, cid = _world(tmp_path, "bugfix")
    from .test_fix_feature_dead_end import _second_story

    _second_story(root, cid, SECOND_STORY)
    sbp.await_merge(root, cid, STORY, patch_id="patch-1")
    _round(root, cid)
    code, data, err = _person_cli(root, "decide", f"merge.{STORY}", "approve")
    assert code == 0, (data, err)
    sbp.deliver(root, cid, STORY, patch_id="patch-1")
    _round(root, cid)
    assert _status_of(root, f"blocked.feature@{cid}") == "ABSENT"
    _round(root, cid)
    assert _status_of(root, f"blocked.feature@{cid}") == "ABSENT"
    _round(root, cid)
    assert _status_of(root, f"blocked.feature@{cid}") == "open"
    from vsdd.state.cycles import cycle_dir

    packet = (cycle_dir(root, cid) / "decisions" / "blocked.feature.md")
    assert "2 runs without a stage entry and without a decision" in \
        packet.read_text(encoding="utf-8"), packet.read_text(encoding="utf-8")


def test_the_verify_frames_merged_fix_story_does_not_block(tmp_path,
                                                           clock_whole_seconds):
    """ORCH-665 (6): the verify frame's fix story waits, is approved and
    merged: the next verify checkpoint opens no ``blocked.verify``. Red
    first on the sealed commit: it opened ``blocked.verify`` in the very
    next round."""
    from vsdd.state.runs import run_open

    root, cid = _world(tmp_path, "bugfix")
    sbp.await_merge(root, cid, STORY, patch_id="patch-1")
    _VERIFY_CYCLE[0] = cid
    record = run_open(root, workflow="verify", cycle=cid, session="sess-ffrcs",
                      stories=[STORY])
    _code, out, err = _cli(root, "checkpoint", "verify", "--run", record["id"],
                           "--json")
    assert out["status"] == "needs_human", (out, err)
    code, data, err = _person_cli(root, "decide", f"merge.{STORY}", "approve")
    assert code == 0, (data, err)
    sbp.deliver(root, cid, STORY, patch_id="patch-1")
    after = run_open(root, workflow="verify", cycle=cid, session="sess-ffrcs",
                     stories=[STORY])
    _code, out2, err2 = _cli(root, "checkpoint", "verify", "--run",
                             after["id"], "--json")
    assert _status_of(root, f"blocked.verify@{cid}") == "ABSENT", (out2, err2)


# -------------------------------------- C1-3's and C2-3's remaining coverage ---


def test_a_verify_run_that_gains_nothing_opens_blocked_verify_alone(tmp_path):
    """C1-3 (2): a verify run whose fix story's own assessment would stop —
    two runless rounds, no wait — opens the frame's ``blocked.verify``
    alone, and the child's closure names no decision of its own: the
    verify frame is in ``_LEAVES_STOP_TO_FRAME``, one stop one decision."""
    from vsdd.state.runs import run_open

    root, cid = _world(tmp_path, "bugfix")
    sbp.admit(root, cid, STORY)
    _VERIFY_CYCLE[0] = cid
    for _ in (1, 2):
        record = run_open(root, workflow="verify", cycle=cid,
                          session="sess-ffrcs", stories=[STORY])
        _code, out, err = _cli(root, "checkpoint", "verify", "--run",
                               record["id"], "--json")
    pairs = decisions_list(root, cycle=cid)
    ids = sorted(q.split("@", 1)[0] for q, _r in pairs)
    assert ids == ["blocked.verify"], ids
    child = closure_read(root, cid, "story", STORY) or {}
    assert not child.get("decision"), child


def test_a_vanished_record_in_the_stops_walk_is_passed_over(tmp_path):
    """C1-3 (3): ``waiting_child``'s refused read — a story whose merge
    decision record is gone is passed over and the walk goes on, so the
    survey's answer carries no error note; nothing stops, the decision is
    not open, and the next checkpoint opens the record afresh."""
    from vsdd.state.cycles import cycle_dir

    root, cid = _world(tmp_path, "bugfix")
    sbp.await_merge(root, cid, STORY, patch_id="patch-9")
    _round(root, cid)
    (cycle_dir(root, cid) / "decisions" / f"merge.{STORY}.json").unlink()
    code, data, err = _survey(root)
    assert code == 0, (data, err)
    assert "cannot be read" not in json.dumps(data), data


def _real_legs_closure(root, cid: str, story: str) -> None:
    """The closure a real delivery leg leaves: state open, position ready,
    no stage, beside the delivery's own facts and the passing gate records
    a real delivery writes, as ``test_wf_feature_import._deliver`` writes
    them."""
    from vsdd.state import story_unit
    from vsdd.state.gate_evidence import evidence_write

    sha = "1" * 40
    if story_unit.kind_has_red_gate(story_unit.story_kind(root, story)):
        evidence_write(root, {"gate": "red", "subject": story, "sha": sha,
                              "passed": True, "frozen": [], "tests": [],
                              "criteria": {}})
    evidence_write(root, {"gate": "green", "subject": story, "sha": sha,
                          "passed": True})

    def mutate(record: dict) -> None:
        record["delivery"] = {"state": "merged", "merged_sha": sha,
                              "head": sha, "patch_id": "patch-1"}

    closure_update(root, cid, "story", story, mutate)


def test_a_real_legs_closure_closes_and_reaches_the_changelog(tmp_path):
    """C1-3 (5): a child whose closure reads as the real legs left it —
    state open, position ready, no stage, beside a delivery whose state is
    ``merged`` with its ``merged_sha`` and the passing gate records.
    Already before the frame's checkpoint the change log's sections hold
    the story's line: the reader reads the delivery record (ORCH-771's
    ruling), so an open, ready story whose delivery says merged is listed;
    after a verify checkpoint — and after a fast-route feature checkpoint
    in the second case — the closure reads closed, delivered, with its
    stages, and the sections hold the same one line.
    ``gates/release_files.py`` is read, not changed."""
    from vsdd.gates.release_files import section_lines
    from vsdd.state.runs import run_open

    root, cid = _world(tmp_path, "bugfix")
    _real_legs_closure(root, cid, STORY)
    named = [line for line in section_lines(root, cid) if STORY in line]
    assert named == ["- Sample story (S-9.01)"], named

    _VERIFY_CYCLE[0] = cid
    record = run_open(root, workflow="verify", cycle=cid, session="sess-ffrcs",
                      stories=[STORY])
    _code, out, err = _cli(root, "checkpoint", "verify", "--run", record["id"],
                           "--json")
    closure = closure_read(root, cid, "story", STORY) or {}
    assert closure.get("state") == "closed", (closure, out, err)
    assert closure.get("position") == "delivered", closure
    assert "deliver" in (closure.get("stages") or {}), closure
    named = [line for line in section_lines(root, cid) if STORY in line]
    assert named == ["- Sample story (S-9.01)"], (named, closure)

    root2, cid2 = _world(tmp_path, "bugfix", name="feature-leg")
    _real_legs_closure(root2, cid2, STORY)
    named = [line for line in section_lines(root2, cid2) if STORY in line]
    assert named == ["- Sample story (S-9.01)"], named
    _VERIFY_CYCLE[0] = cid2
    _run, cp_code, cp_out, cp_err = _round(root2, cid2)
    closure2 = closure_read(root2, cid2, "story", STORY) or {}
    assert closure2.get("state") == "closed", (closure2, cp_out, cp_err)
    assert closure2.get("position") == "delivered", closure2
    assert "deliver" in (closure2.get("stages") or {}), closure2
    named = [line for line in section_lines(root2, cid2) if STORY in line]
    assert named == ["- Sample story (S-9.01)"], (named, closure2)


def test_a_closed_child_that_is_not_descoped_is_no_waiter(tmp_path):
    """C2-3: the spare's second half — a child whose closure reads
    ``state: closed`` without a descope, its delivery still
    ``awaiting_merge`` — is no live waiter either: two runless rounds open
    ``blocked.feature`` at the second run, though the row opened the
    story's merge at the first. Red under the round's break that cuts the
    clause to its descoped half alone."""
    root, cid = _world(tmp_path, "bugfix")
    closure_update(root, cid, "story", STORY,
                   lambda record: record.update({"state": "closed"}))
    sbp.await_merge(root, cid, STORY)
    _round(root, cid)
    assert _status_of(root, f"blocked.feature@{cid}") == "ABSENT"
    # the story's merge decision stands open, so the next survey stops for
    # it and the second run is opened by hand
    from vsdd.state.runs import run_open

    second = run_open(root, workflow="feature", cycle=cid, session="sess-ffrcs",
                      stories=[STORY])
    _code, out, err = _cli(root, "checkpoint", "feature", "--run",
                           second["id"], "--json")
    assert _status_of(root, f"blocked.feature@{cid}") == "open", (out, err)


# ------------------------------- r2-C1-1's conditions of the changed lines ---
# Each test is red under its own break row of the table, not on the sealed
# product: the product answers correctly on the mark in every world; the
# tests pin the three conditions the changes ride on.


def test_the_min_counts_the_runs_after_the_persons_retry(tmp_path,
                                                         clock_whole_seconds):
    """r2-C1-1 (1): the ``min`` of the children's clause keeps the frame's
    own bounds, failed_runs' among them. A fast-route frame whose child
    gains nothing opens ``blocked.feature`` at the second round; the
    person's ``vsdd decide blocked.feature retry`` is taken (exit 0), and
    the streak counts the frame's runs after that settlement — the next
    round answers ``partial`` and opens no new ``blocked.feature``, and
    the round after it opens ``blocked.feature`` again. Red under the
    round's break that drops the ``min``: the children's walk knows no
    settlement, so the runs before the retry are counted again and
    ``blocked.feature`` reopens at the very next round."""
    root, cid = _world(tmp_path, "bugfix")
    _run, code, out, err = _round(root, cid)
    assert out["status"] == "partial", (out, err)
    _run, code, out, err = _round(root, cid)
    assert _status_of(root, f"blocked.feature@{cid}") == "open", (out, err)
    code, data, err = _person_cli(root, "decide", "blocked.feature", "retry")
    assert code == 0, (data, err)
    assert _status_of(root, f"blocked.feature@{cid}") == "approved", (data, err)
    _run, code, out, err = _round(root, cid)
    assert out["status"] == "partial", (out, err)
    assert _status_of(root, f"blocked.feature@{cid}") == "approved", (out, err)
    _run, code, out, err = _round(root, cid)
    assert _status_of(root, f"blocked.feature@{cid}") == "open", (out, err)


def test_the_verify_frames_waiting_fix_is_spared(tmp_path, clock_whole_seconds):
    """r2-C1-1 (2): the spare's frame condition holds the verify frame too.
    A verify run whose fix story's delivery awaits its merge answers
    ``needs_human`` listing ``merge.<story>`` alone, three checkpoints
    over, and opens no ``blocked.verify`` beside the open merge. Red under
    the round's break that drops ``verify`` from the spare's frame
    condition alone: the second and the third checkpoint count the run and
    open ``blocked.verify`` beside the open merge."""
    from vsdd.state.runs import run_open

    root, cid = _world(tmp_path, "bugfix")
    sbp.await_merge(root, cid, STORY, patch_id="patch-1")
    _VERIFY_CYCLE[0] = cid
    for round_index in (1, 2, 3):
        record = run_open(root, workflow="verify", cycle=cid,
                          session="sess-ffrcs", stories=[STORY])
        _code, out, err = _cli(root, "checkpoint", "verify", "--run",
                               record["id"], "--json")
        assert out["status"] == "needs_human", (round_index, out, err)
        named = [row["id"] for row in out.get("decisions", [])]
        assert named == [f"merge.{STORY}"], (round_index, named, out)
        assert _status_of(root, f"blocked.verify@{cid}") == "ABSENT", \
            (round_index, out, err)


def test_a_childs_entry_in_an_older_run_breaks_the_streak(tmp_path,
                                                          clock_whole_seconds):
    """r2-C1-1 (3): the children's walk reads the stories of ANY of the
    frame's runs of the cycle. A fix story waits in verify run 1, is
    approved and merged in run 2; runs 3 and 4 are opened with only a
    second, idle fix story: run 3 answers ``partial`` and opens no
    ``blocked.verify``, and run 4 opens ``blocked.verify``. Red under the
    round's break that reads the newest run's stories alone: the walk
    misses the first story's entry, which an older run's record holds, and
    ``blocked.verify`` opens one run early, at run 3."""
    from vsdd.state.runs import run_open

    root, cid = _world(tmp_path, "bugfix")
    from .test_fix_feature_dead_end import _second_story

    sbp.await_merge(root, cid, STORY, patch_id="patch-1")
    _VERIFY_CYCLE[0] = cid
    first = run_open(root, workflow="verify", cycle=cid, session="sess-ffrcs",
                     stories=[STORY])
    _code, out, err = _cli(root, "checkpoint", "verify", "--run",
                           first["id"], "--json")
    assert _status_of(root, f"merge.{STORY}@{cid}") == "open", (out, err)
    code, data, err = _person_cli(root, "decide", f"merge.{STORY}", "approve")
    assert code == 0, (data, err)
    sbp.deliver(root, cid, STORY, patch_id="patch-1")
    second = run_open(root, workflow="verify", cycle=cid, session="sess-ffrcs",
                      stories=[STORY])
    _code, out, err = _cli(root, "checkpoint", "verify", "--run",
                           second["id"], "--json")
    closure = closure_read(root, cid, "story", STORY) or {}
    assert closure.get("state") == "closed", (closure, out, err)
    assert "deliver" in (closure.get("stages") or {}), closure
    assert _status_of(root, f"blocked.verify@{cid}") == "ABSENT", (out, err)

    _second_story(root, cid, SECOND_STORY)
    for round_index, opens in ((3, "ABSENT"), (4, "open")):
        record = run_open(root, workflow="verify", cycle=cid,
                          session="sess-ffrcs", stories=[SECOND_STORY])
        _code, out, err = _cli(root, "checkpoint", "verify", "--run",
                               record["id"], "--json")
        assert _status_of(root, f"blocked.verify@{cid}") == opens, \
            (round_index, out, err)
        if round_index == 3:
            assert out["status"] == "partial", (out, err)
