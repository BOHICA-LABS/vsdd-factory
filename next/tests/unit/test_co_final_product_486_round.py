"""The second pass of co-final-product-486 (ORCH-2444), the round's own cells:
the fetched target holds the story's head (T4); the forbidden direction in
the worlds that move (T5); the local target holding the head behind a commit
made upon the rebase (T6). Every cell stands on the landed builders of
tests/unit/test_team_delivery_branch.py, taken by name, and asserts its own
world by git before the answer. Nothing here is a landed builder's change.
The helpers this pass adds to that file (the two names, the probes, the
rebase record and the two worlds of the local target) are taken from it by
name as well: they have one definition."""

from __future__ import annotations

from pathlib import Path

from tests.unit.test_delivery_pr_update import _git
from tests.unit.test_team_delivery_branch import (  # noqa: F401 - the landed fixture
    STORY, _branch_head, _hand_commits, _own_rebase_world, _pushed_of,
    _remote_head, _teammate_commit, world,
    _REMOTE, _TARGET, _local_target_back, _local_target_gone, _probe,
    _record_rebase, _tip,
)
from vsdd.delivery import branch


def _repair(w) -> str:
    """A commit made upon the rebase: a file added on the rebased head."""
    tree = Path(w.tree)
    (tree / "src" / "repair.py").write_text("a repair made upon the rebase\n",
                                            encoding="utf-8")
    _git(w, "-C", str(tree), "add", "-A")
    _git(w, "-C", str(tree), "commit", "-qm", "a repair commit upon the rebase")
    return _git(w, "-C", str(tree), "rev-parse", "HEAD").strip()


def test_drop_when_the_fetched_target_holds_the_head(world):  # noqa: F811 - the landed fixture by name
    """ORCH-2444 (T4): the story's head stands on the remote's target (pushed
    there by hand, a fast-forward), nothing made upon the rebase: a merge
    base that is the head itself is no limit, the cherry runs without one,
    and the target's own commit is examined: drop."""
    base = world.head
    pushed, rebased, onto = _own_rebase_world(world, base)
    _record_rebase(world, pushed, rebased, base, onto)
    _teammate_commit(world, [pushed])
    _git(world, "push", "-q", _REMOTE, f"{rebased}:refs/heads/{_TARGET}")
    _git(world, "fetch", "-q", _REMOTE)
    assert _tip(world, f"refs/heads/{_TARGET}") == onto
    assert _tip(world, f"refs/remotes/{_REMOTE}/{_TARGET}") == rebased
    answer = branch.bring_in(world.root, world.cycle, world.story,
                             remote=_REMOTE, fetched=_remote_head(world),
                             target=_TARGET)
    assert answer.state == "drop", answer.detail
    assert _branch_head(world) == rebased


def test_drop_when_the_fetched_target_holds_the_head_behind_a_repair(world):  # noqa: F811 - the landed fixture by name
    """ORCH-2444 (T4): the fetched target holds the head and a commit was
    made upon the rebase: the proof examines that commit and refuses; the
    commit and its file stay on the branch."""
    base = world.head
    pushed, rebased, onto = _own_rebase_world(world, base)
    head = _repair(world)
    _record_rebase(world, pushed, rebased, base, onto)
    _teammate_commit(world, [pushed])
    _git(world, "push", "-q", _REMOTE, f"{head}:refs/heads/{_TARGET}")
    _git(world, "fetch", "-q", _REMOTE)
    assert _tip(world, f"refs/heads/{_TARGET}") == onto
    assert _tip(world, f"refs/remotes/{_REMOTE}/{_TARGET}") == head
    answer = branch.bring_in(world.root, world.cycle, world.story,
                             remote=_REMOTE, fetched=_remote_head(world),
                             target=_TARGET)
    assert answer.state == "drop", answer.detail
    assert _branch_head(world) == head
    assert (Path(world.tree) / "src" / "repair.py").is_file()


def test_drop_in_the_finding_world_behind_a_repair(world):  # noqa: F811 - the landed fixture by name
    """ORCH-2444 (T5): the finding's world with a commit made upon the
    rebase: the proof examines it and refuses, whatever the local target
    holds; the commit and its file stay on the branch and nothing is
    recorded."""
    base = world.head
    pushed, rebased, onto = _own_rebase_world(world, base)
    head = _repair(world)
    _record_rebase(world, pushed, rebased, base, onto)
    _teammate_commit(world, [pushed])
    _local_target_back(world, base)
    _git(world, "fetch", "-q", _REMOTE)
    assert _tip(world, f"refs/heads/{_TARGET}") == base
    assert _tip(world, f"refs/remotes/{_REMOTE}/{_TARGET}") == onto
    answer = branch.bring_in(world.root, world.cycle, world.story,
                             remote=_REMOTE, fetched=_remote_head(world),
                             target=_TARGET)
    assert answer.state == "drop", answer.detail
    assert _branch_head(world) == head
    assert (Path(world.tree) / "src" / "repair.py").is_file()
    assert _hand_commits(world) == []
    assert _pushed_of(world) == pushed


def test_drop_with_no_local_target_behind_a_repair(world):  # noqa: F811 - the landed fixture by name
    """ORCH-2444 (T5): no local branch of the target, with a commit made
    upon the rebase: the proof examines it and refuses; the commit and its
    file stay on the branch and nothing is recorded."""
    base = world.head
    pushed, rebased, onto = _own_rebase_world(world, base)
    head = _repair(world)
    _record_rebase(world, pushed, rebased, base, onto)
    _teammate_commit(world, [pushed])
    _local_target_gone(world)
    _git(world, "fetch", "-q", _REMOTE)
    assert _tip(world, f"refs/heads/{_TARGET}") == ""
    assert _tip(world, f"refs/remotes/{_REMOTE}/{_TARGET}") == onto
    answer = branch.bring_in(world.root, world.cycle, world.story,
                             remote=_REMOTE, fetched=_remote_head(world),
                             target=_TARGET)
    assert answer.state == "drop", answer.detail
    assert _branch_head(world) == head
    assert (Path(world.tree) / "src" / "repair.py").is_file()
    assert _hand_commits(world) == []
    assert _pushed_of(world) == pushed


def test_drop_when_the_local_target_holds_the_head_behind_a_repair(world):  # noqa: F811 - the landed fixture by name
    """ORCH-2444 (T6): the clone's local target holds the story's head (the
    branch merged into it by a fast-forward) and a commit was made upon the
    rebase: the base's own limit was the head, which examined nothing, and
    the put-back took that commit off the branch; the proof now examines it
    and refuses: drop, the commit and its file still on the branch."""
    base = world.head
    pushed, rebased, onto = _own_rebase_world(world, base)
    head = _repair(world)
    _record_rebase(world, pushed, rebased, base, onto)
    _teammate_commit(world, [pushed])
    code, on = _probe(world, "symbolic-ref", "-q", "HEAD")
    assert code == 0 and on == f"refs/heads/{_TARGET}"
    _git(world, "merge", "-q", "--ff-only", head)
    assert _tip(world, f"refs/heads/{_TARGET}") == head
    _git(world, "fetch", "-q", _REMOTE)
    assert _tip(world, f"refs/remotes/{_REMOTE}/{_TARGET}") == onto
    answer = branch.bring_in(world.root, world.cycle, world.story,
                             remote=_REMOTE, fetched=_remote_head(world),
                             target=_TARGET)
    assert answer.state == "drop", answer.detail
    assert _branch_head(world) == head
    assert (Path(world.tree) / "src" / "repair.py").is_file()
