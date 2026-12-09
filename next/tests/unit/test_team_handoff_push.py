"""The hand-off of a story in flight (plan widen/wave-5/team-handoff.md 7,
the ``h`` row): the red copy, the push of the story branch under its own
name, ``delivery.pushed``, the checkpoint's ``handoff`` row and the
fallback reader; T1's hand-off with no worktree; 5.1's blind cases and
5.2's kill."""

from __future__ import annotations

import json

import pytest

from tests.unit.test_team_handoff_support import (  # noqa: F401
    BRANCH, CYCLE, STORY, bare_head, clone_story_worktree, copy_path, git,
    scaffold,
)
# team_pair is the fixture the tests are parametrized with, read from its
# one home (the shared conftest of tests/unit is gone,
# WR-team-handoff-C2-1: the re-import reads as a redefinition to ruff)
from tests.unit.test_team_handoff_support import team_pair  # noqa: F401, F811
from vsdd.state import gate_evidence
from vsdd.state.store import StoreCorrupt


def _reread_red(root):
    from vsdd.state.gate_evidence import _evidence_records

    return _evidence_records(root, STORY, "red")[-1]


def test_h_checkpoint_hands_the_story_on(team_pair):  # noqa: F811
    """Ordinary use row 1: the red copy, the branch on the remote under its
    own name, ``delivery.pushed``, the row's two keys; the target unmoved."""
    from vsdd.state import cycles
    from vsdd.state.surveys import row_team_records

    ns = team_pair
    target_before = git(ns.origin, "rev-parse", "develop")
    ctx = scaffold(ns)
    row_team_records.checkpoint_handoff(ctx)
    # the red copy stands, and it is the red record's
    held = json.loads(copy_path(ns.origin).read_text(encoding="utf-8"))
    assert held["sha"] == ns.head and held["passed"] is True
    # the branch is on the remote and delivery.pushed names its head
    assert bare_head(ns, BRANCH) == ns.head
    closure = cycles.closure_read(ns.origin, CYCLE, "story", STORY)
    assert closure["delivery"]["pushed"] == ns.head
    # the row's keys: nothing failed, nothing was uncommitted
    assert ctx.output["not_pushed"] == []
    assert ctx.output["uncommitted"] == []
    # the sync row stores the frame push step's answer (TS-3)
    push_ctx = scaffold(ns)
    push_ctx.push = {"state": "synced", "remote": "shared", "head": "a" * 40,
                     "remote_head": "a" * 40, "pushed": True, "error": ""}
    row_team_records.checkpoint_sync(push_ctx)
    assert push_ctx.output["sync"]["state"] == "synced"
    assert push_ctx.output["sync"]["pushed"] == 1
    # the remote's integration branch is where it was
    assert git(ns.origin, "rev-parse", "develop") == target_before


def test_h_order_handoff_before_release(team_pair):  # noqa: F811
    """T-HANDOFF before T-RELEASE (D33-6): the ``handoff`` row runs after
    the checkpoint's ``closure`` step, the claims' release row after
    ``notify`` — and closure comes first."""
    from vsdd.state.surveys import CHECKPOINT_STEPS, row_team_records

    assert CHECKPOINT_STEPS.index("closure") < CHECKPOINT_STEPS.index("notify")
    tables = {row.name: row for row in row_team_records.ROWS}
    assert tables["handoff"].after == "closure"
    assert tables["sync"].after == "push"
    release_row = [row for row in
                   __import__("vsdd.state.surveys", fromlist=["rows_after"])
                   .rows_after("checkpoint", "notify")
                   if row[0] == "team_claims_release"]
    assert release_row, "the claims unit's release row is registered"


def test_h_reader_reads_the_copy_without_local_records(team_pair):  # noqa: F811
    """A clone with no local red record reads the tracked copy, under the
    rule a local record is read under (D33-11)."""
    from vsdd.state import gate_evidence
    from vsdd.state.sync import sync as run_sync

    ns = team_pair
    ctx = scaffold(ns)
    from vsdd.state.commits import flush, push
    from vsdd.state.surveys import row_team_records

    row_team_records.checkpoint_handoff(ctx)
    assert ctx.output["not_pushed"] == []
    # the checkpoint's own push step publishes the mount: the red copy with
    # it. The row itself only writes the tracked file.
    flushed = flush(ns.origin, "the red copy",
                    paths=(f"cycles/{CYCLE}/red/{STORY}.json",))
    assert flushed["ok"], flushed
    assert push(ns.origin)["ok"] is True
    # B takes the pushed branch as the next holder and syncs the state
    clone_story_worktree(ns)
    answer = run_sync(ns.clone, "sync")
    assert answer["state"] == "synced", answer["error"]
    assert not (ns.clone / ".factory" / "local" / "evidence" / STORY).exists()
    record = gate_evidence.evidence(ns.clone, "red", STORY)
    assert record is not None
    assert record["sha"] == ns.head and record["passed"] is True


def test_h_target_pushes_the_story_branch_alone(team_pair):  # noqa: F811
    """The push is plain, to the branch's own name; a hand-off repeated
    after a kill between the push and the write repeats a push git answers
    as done (5.2)."""
    from vsdd.state import cycles, handoff

    ns = team_pair
    first = handoff.hand_off(ns.origin, CYCLE, STORY)
    assert first["ok"] is True and first["state"] == "handed", first
    assert first["branch"] == BRANCH and first["pushed"] == ns.head
    assert first["red"] == "written"
    # nothing new: the branch sits at the pushed head, nothing is pushed
    again = handoff.hand_off(ns.origin, CYCLE, STORY)
    assert again["ok"] is True and again["state"] == "nothing", again
    assert again["pushed"] == ns.head
    # the kill simulated: the branch is on the remote, the closure write
    # never happened. The repeated hand-off's push is answered as done.
    cycles.closure_update(ns.origin, CYCLE, "story", STORY,
                          lambda record: record["delivery"].pop("pushed", None))
    after_kill = handoff.hand_off(ns.origin, CYCLE, STORY)
    assert after_kill["ok"] is True and after_kill["state"] == "handed", after_kill
    assert after_kill["red"] == "same"
    assert bare_head(ns, BRANCH) == ns.head


def test_h_not_taken_names_gits_line(team_pair):  # noqa: F811
    """A push the remote did not take is ``not_pushed`` with git's line."""
    from tests.unit._team_sync import hook

    from vsdd.state import handoff

    ns = team_pair
    # a first hand-off, then more work: the branch is ahead of the copy
    first = handoff.hand_off(ns.origin, CYCLE, STORY)
    assert first["ok"] is True, first
    (ns.tree / "more.txt").write_text("more\n", encoding="utf-8")
    git(ns.tree, "add", "-A")
    git(ns.tree, "-c", "user.name=A", "-c", "user.email=a@example.invalid",
        "commit", "-qm", "more")
    ahead = git(ns.tree, "rev-parse", "HEAD")
    blocker = hook(ns.bare, "pre-receive", "exit 1")
    try:
        answer = handoff.hand_off(ns.origin, CYCLE, STORY)
        assert answer["ok"] is False and answer["state"] == "not_pushed", answer
        assert answer["error"], "git's line is named"
        closure = _closure(ns)
        assert closure["delivery"]["pushed"] == ns.head, "the refused push moved nothing"
    finally:
        blocker.unlink()
    # with the hook gone the same call hands the branch over
    answer = handoff.hand_off(ns.origin, CYCLE, STORY)
    assert answer["ok"] is True and answer["pushed"] == ahead, answer


def test_h_not_pushed_remedy_names_the_configured_branch(team_pair):  # noqa: F811
    """The push remedy names the branch the configuration gives
    (WR-team-handoff-C2-2): with ``[branches].story = 'feat/{id}'`` the
    hand-off pushes ``feat/S-9.01`` and the remedy names it, and the
    remedy's push runs as typed."""
    import io

    from tests.unit._repo import set_keys
    from tests.unit._team_sync import hook

    from vsdd.cli import dispatch
    from vsdd.state import handoff

    ns = team_pair
    set_keys(ns.origin, "branches", story="feat/{id}")
    git(ns.tree, "branch", "-m", BRANCH, f"feat/{STORY}")
    feature = f"feat/{STORY}"
    first = handoff.hand_off(ns.origin, CYCLE, STORY)
    assert first["ok"] is True and first["state"] == "handed", first
    assert first["branch"] == feature, first
    assert bare_head(ns, feature) == first["pushed"]
    # more work, the remote refuses: the remedy names the configured branch
    (ns.tree / "more.txt").write_text("more\n", encoding="utf-8")
    git(ns.tree, "add", "-A")
    git(ns.tree, "-c", "user.name=A", "-c", "user.email=a@example.invalid",
        "commit", "-qm", "more")
    blocker = hook(ns.bare, "pre-receive", "exit 1")
    remedy = ""
    try:
        answer = handoff.hand_off(ns.origin, CYCLE, STORY)
        assert answer["ok"] is False and answer["state"] == "not_pushed", answer
        assert answer["branch"] == feature, answer
        remedy = answer["remedy"]
        assert remedy == (f"git push shared {feature}, then "
                          f"vsdd claim release story.{STORY} --cycle {CYCLE}"), \
            remedy
    finally:
        blocker.unlink()
    # the remedy runs as typed: the push publishes the branch, the release
    # hands the story over
    push_words = remedy.split(", then ")[0].split()
    git(ns.tree, *push_words[1:])
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(ns.origin), "claim", "release",
                          f"story.{STORY}", "--cycle", CYCLE],
                         stdout=out, stderr=err, stdin_tty=True,
                         environ={"HOME": str(ns.origin.parent)})
    assert code == 0, (code, err.getvalue() + out.getvalue())
    assert bare_head(ns, feature) == git(ns.tree, "rev-parse", "HEAD")


def _closure(ns):
    from vsdd.state import cycles

    return cycles.closure_read(ns.origin, CYCLE, "story", STORY)


def test_h_paths_the_t1_case_and_typed_scopes(team_pair):  # noqa: F811
    """T1: the worktree removed, the branch one commit ahead of
    ``delivery.pushed``: handed. Typed story ids the command refuses are
    the command test's; here the grammar refusal of a non-story id."""
    from vsdd.state import handoff

    ns = team_pair
    first = handoff.hand_off(ns.origin, CYCLE, STORY)
    assert first["ok"] is True, first
    (ns.tree / "later.txt").write_text("later\n", encoding="utf-8")
    git(ns.tree, "add", "-A")
    git(ns.tree, "-c", "user.name=A", "-c", "user.email=a@example.invalid",
        "commit", "-qm", "later")
    ahead = git(ns.tree, "rev-parse", "HEAD")
    git(ns.origin, "worktree", "remove", "--force", str(ns.tree))
    answer = handoff.hand_off(ns.origin, CYCLE, STORY)
    assert answer["ok"] is True and answer["state"] == "handed", answer
    assert answer["pushed"] == ahead
    assert bare_head(ns, BRANCH) == ahead
    # the branch absent with the worktree gone: nothing, ok
    git(ns.origin, "branch", "-D", BRANCH)
    gone = handoff.hand_off(ns.origin, CYCLE, STORY)
    assert gone["ok"] is True and gone["state"] == "nothing", gone
    # a non-story id is a failed answer, named
    bad = handoff.hand_off(ns.origin, CYCLE, "not a story")
    assert bad["ok"] is False and bad["state"] == "failed", bad


def test_h_blind_the_unexpected(team_pair, monkeypatch):  # noqa: F811
    """The red copy corrupt raises ``StoreCorrupt``; the copy over its cap
    and the missing closure are ``failed``; each cause first absent."""
    from vsdd.state import handoff

    ns = team_pair
    assert handoff.hand_off(ns.origin, CYCLE, STORY)["ok"] is True
    # more work: the branch is ahead, so the next hand-off reads the copy
    (ns.tree / "again.txt").write_text("again\n", encoding="utf-8")
    git(ns.tree, "add", "-A")
    git(ns.tree, "-c", "user.name=A", "-c", "user.email=a@example.invalid",
        "commit", "-qm", "again")
    # a corrupt copy: the hand-off that reads it raises StoreCorrupt, named
    copy_path(ns.origin).write_text("{oops", encoding="utf-8")
    with pytest.raises(StoreCorrupt):
        handoff.hand_off(ns.origin, CYCLE, STORY)
    # a copy over its cap: failed, named (the record itself is under the
    # cap; the copy's write is capped like it)
    copy_path(ns.origin).unlink()
    monkeypatch.setattr(gate_evidence, "EVIDENCE_CAP", 100)
    capped = handoff.hand_off(ns.origin, CYCLE, STORY)
    assert capped["ok"] is False and capped["state"] == "failed", capped
    assert "cap" in capped["error"]
    monkeypatch.undo()
    # the cap back, the copy writes and the branch is handed over
    fine = handoff.hand_off(ns.origin, CYCLE, STORY)
    assert fine["ok"] is True and fine["red"] == "written", fine
    # no closure: failed
    none = handoff.hand_off(ns.origin, "c-absent", STORY)
    assert none["ok"] is False and none["state"] == "failed", none


def test_h_red_after_the_push_still_travels(team_pair):  # noqa: F811
    """A red record made after the push travels: the hand-off answers
    `nothing` (nothing to push) and the copy is written all the same
    (D33-11, WR-team-handoff-3)."""
    from vsdd.state import handoff

    ns = team_pair
    first = handoff.hand_off(ns.origin, CYCLE, STORY)
    assert first["ok"] is True and first["red"] == "written", first
    # a fresh red record at the same head, after the push
    from vsdd.state import gate_evidence

    record = gate_evidence.evidence_write(ns.origin, {
        "gate": "red", "subject": STORY, "sha": ns.head, "passed": True,
        "frozen": [{"file": "work.txt", "sha": "a" * 64}],
        "tests": ["tests/test_two.py::test_two"],
        "criteria": {"AC-1": ["tests/test_two.py::test_two"]},
    })
    again = handoff.hand_off(ns.origin, CYCLE, STORY, strict=True)
    assert again["ok"] is True and again["state"] == "nothing", again
    assert again["red"] == "written", again
    import json

    held = json.loads(copy_path(ns.origin).read_text(encoding="utf-8"))
    assert held == record, "the copy is the record made after the push"


def test_h_reader_prefers_the_local_record(team_pair):  # noqa: F811
    """The tracked copy answers only when no local record exists: a local
    red record that qualifies is the answer, the copy is not read first
    (the plan's break; WR-team-handoff-10 part 11)."""
    from vsdd.state import gate_evidence
    from vsdd.state.commits import flush, push
    from vsdd.state.surveys import row_team_records

    ns = team_pair
    ctx = scaffold(ns)
    row_team_records.checkpoint_handoff(ctx)
    assert ctx.output["not_pushed"] == []
    flushed = flush(ns.origin, "the red copy",
                    paths=(f"cycles/{CYCLE}/red/{STORY}.json",))
    assert flushed["ok"], flushed
    assert push(ns.origin)["ok"] is True
    clone_story_worktree(ns)
    from vsdd.state.sync import sync as run_sync

    answer = run_sync(ns.clone, "sync")
    assert answer["state"] == "synced", answer["error"]
    # B's own red record at the head it took over: the local store answers
    local = gate_evidence.evidence_write(ns.clone, {
        "gate": "red", "subject": STORY, "sha": ns.head, "passed": True,
        "frozen": [{"file": "work.txt", "sha": "a" * 64}],
        "tests": ["tests/local_marker.py::test_local"],
        "criteria": {"AC-1": ["tests/local_marker.py::test_local"]},
    })
    record = gate_evidence.evidence(ns.clone, "red", STORY)
    assert record is not None
    assert record["tests"] == local["tests"], "the local record answered"
    assert record["seq"] == local["seq"]


def test_h_row_lists_not_pushed_and_uncommitted(team_pair):  # noqa: F811
    """D33-5's listings: the checkpoint's `handoff` row lists the story
    whose hand-off the remote did not take, and the story whose worktree
    holds uncommitted files (WR-team-handoff-10 part 10)."""
    from tests.unit._team_sync import hook

    from vsdd.state.surveys import row_team_records

    ns = team_pair
    (ns.tree / "loose.txt").write_text("not committed\n", encoding="utf-8")
    blocker = hook(ns.bare, "pre-receive", "exit 1")
    try:
        ctx = scaffold(ns)
        row_team_records.checkpoint_handoff(ctx)
        listed = [one for one in ctx.output["not_pushed"]
                  if one["story"] == STORY]
        assert listed, ctx.output["not_pushed"]
        assert listed[0]["state"] == "not_pushed" and listed[0]["error"]
        dirty = [one for one in ctx.output["uncommitted"]
                 if one["story"] == STORY]
        assert dirty, ctx.output["uncommitted"]
        assert any("loose.txt" in one for one in dirty[0]["paths"])
    finally:
        blocker.unlink()


def test_h_not_pushed_when_the_upstream_is_refused(team_pair):  # noqa: F811
    """A story branch whose upstream is refused is `not_pushed`, and the
    remedy names the push and the release (WR-team-handoff-10 part 9,
    WR-team-handoff-12; RR T1's refusing remote without a worktree)."""
    from vsdd.state import handoff

    ns = team_pair
    git(ns.origin, "config", f"branch.{BRANCH}.remote", ".")
    answer = handoff.hand_off(ns.origin, CYCLE, STORY)
    assert answer["ok"] is False and answer["state"] == "not_pushed", answer
    # the refusal is branch_remote's own, answered before any push: the
    # naming fault is named (WR-team-handoff-10 part 9)
    assert "no remote of this repository lists" in answer["error"], answer["error"]
    assert answer["remedy"].startswith("git push <remote> "), answer["remedy"]
    assert "vsdd claim release" in answer["remedy"], answer["remedy"]
    # the same refusal with the worktree gone (T1's reading)
    git(ns.origin, "worktree", "remove", "--force", str(ns.tree))
    answer = handoff.hand_off(ns.origin, CYCLE, STORY)
    assert answer["ok"] is False and answer["state"] == "not_pushed", answer
    assert "no remote of this repository lists" in answer["error"], answer["error"]


def test_h_off_the_rows_are_absent_and_the_mint_says_off(team_pair):  # noqa: F811
    """Team use off: the checkpoint's three keys stay absent (the rows are
    no-ops) and the release answers the state ``off`` (RR T2)."""
    from tests.unit._team_repo import set_keys
    from vsdd.state import handoff
    from vsdd.state.surveys import row_team_records

    ns = team_pair
    set_keys(ns.origin, "team", enabled=False)
    ctx = scaffold(ns)
    row_team_records.checkpoint_handoff(ctx)
    row_team_records.checkpoint_sync(ctx)
    assert ctx.output["not_pushed"] == []
    assert ctx.output["uncommitted"] == []
    assert ctx.output.get("sync") is None
    answer = handoff.release(ns.origin, f"story.{STORY}", CYCLE)
    assert answer["state"] == "off" and answer["ok"] is False


def test_h_nothing_after_loose_edits_names_the_paths(team_pair):  # noqa: F811
    """The checkpoint's `uncommitted` row is the story worktrees holding
    uncommitted changes, with their paths: a story handed once, a loose
    file written in its worktree, the second hand-off answers `nothing`
    (no commit beyond the pushed head) and still names the paths —
    through the row, the story stands under `uncommitted` and nothing
    under `not_pushed` (finding co-final-spec-28-C2-1)."""
    from vsdd.state import handoff
    from vsdd.state.surveys import row_team_records

    ns = team_pair
    first = handoff.hand_off(ns.origin, CYCLE, STORY)
    assert first["ok"] is True and first["state"] == "handed", first
    # edits in the worktree, no commit beyond the pushed head
    (ns.tree / "loose.txt").write_text("loose\n", encoding="utf-8")
    # the direct answer: `nothing`, and the paths stand in it
    again = handoff.hand_off(ns.origin, CYCLE, STORY)
    assert again["ok"] is True and again["state"] == "nothing", again
    assert again["pushed"] == ns.head
    assert "loose.txt" in again["uncommitted"], again
    # through the real checkpoint row: listed with its path, not refused
    ctx = scaffold(ns)
    row_team_records.checkpoint_handoff(ctx)
    assert ctx.output["not_pushed"] == []
    dirty = [one for one in ctx.output["uncommitted"] if one["story"] == STORY]
    assert dirty and dirty[0]["paths"], ctx.output["uncommitted"]
    assert any("loose.txt" in path for path in dirty[0]["paths"])


def test_h_failed_answers_after_the_read_carry_the_paths(team_pair):  # noqa: F811
    """Every answer of a worktree that holds uncommitted files names
    them: the `failed` answers returned after the worktree's paths were
    read — the red read, the copy write, the upstream choice, the push
    and the closure write — carry them too; an answer returned before the
    paths are read carries none, as before (finding
    co-final-spec-28-C2-1)."""
    from vsdd.delivery import remote as delivery_remote
    from vsdd.state import cycles, handoff, remotes

    ns = team_pair
    assert handoff.hand_off(ns.origin, CYCLE, STORY)["ok"] is True
    # a commit beyond the pushed head (the branch is ahead), a loose file
    # beside it: the worktree holds uncommitted paths from here on
    (ns.tree / "more.txt").write_text("more\n", encoding="utf-8")
    git(ns.tree, "add", "more.txt")
    git(ns.tree, "-c", "user.name=A", "-c", "user.email=a@example.invalid",
        "commit", "-qm", "more")
    (ns.tree / "loose.txt").write_text("loose\n", encoding="utf-8")

    def raise_read(*_a, **_k):
        raise RuntimeError("boom read")

    def raise_copy(*_a, **_k):
        raise RuntimeError("boom copy")

    def raise_choice(*_a, **_k):
        raise RuntimeError("boom choice")

    def raise_push(*_a, **_k):
        raise RuntimeError("boom push")

    def raise_closure(*_a, **_k):
        raise RuntimeError("boom closure")

    # the red read fails (hand_off reads it before anything moves)
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(gate_evidence, "evidence_records", raise_read)
        answer = handoff.hand_off(ns.origin, CYCLE, STORY)
    assert answer["ok"] is False and answer["state"] == "failed", answer
    assert "boom read" in answer["error"], answer
    assert "loose.txt" in answer["uncommitted"], answer
    # the copy's write fails (the red record exists; the write refuses)
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(handoff, "_copy_red", raise_copy)
        answer = handoff.hand_off(ns.origin, CYCLE, STORY)
    assert answer["ok"] is False and answer["state"] == "failed", answer
    assert "boom copy" in answer["error"], answer
    assert "loose.txt" in answer["uncommitted"], answer
    # the upstream choice fails (the branch is ahead, so the row runs)
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(remotes, "branch_remote", raise_choice)
        answer = handoff.hand_off(ns.origin, CYCLE, STORY)
    assert answer["ok"] is False and answer["state"] == "failed", answer
    assert "boom choice" in answer["error"], answer
    assert "loose.txt" in answer["uncommitted"], answer
    # the push raises (the upstream judged fine, the push faults)
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(delivery_remote, "push", raise_push)
        answer = handoff.hand_off(ns.origin, CYCLE, STORY)
    assert answer["ok"] is False and answer["state"] == "failed", answer
    assert "boom push" in answer["error"], answer
    assert "loose.txt" in answer["uncommitted"], answer
    # the closure's write fails (the push was taken, the record write not)
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(cycles, "closure_update", raise_closure)
        answer = handoff.hand_off(ns.origin, CYCLE, STORY)
    assert answer["ok"] is False and answer["state"] == "failed", answer
    assert "boom closure" in answer["error"], answer
    assert "loose.txt" in answer["uncommitted"], answer
    # an answer returned before the paths are read carries none, as before
    none = handoff.hand_off(ns.origin, "c-absent", STORY)
    assert none["ok"] is False and none["state"] == "failed", none
    assert none["uncommitted"] == []

