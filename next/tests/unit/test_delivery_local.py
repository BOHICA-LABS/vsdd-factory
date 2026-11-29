"""Local delivery: the merge away from every checkout, the branch move, the
conflict merge-in and the kills (plan delivery.md section 7, D2 to D12).

The first five are the cases ``commands/story-deliver.md`` lists. Each kill
point of D2, D5 and D10 raises once and the next call finishes: one merge
commit lands on the target, and the answer is ``merged``.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from tests.unit import delivery_fixtures as fx

STORY = fx.STORY
BRANCH = f"story/{STORY}"


def _work(ns, **kwargs):
    return fx.work(ns.root, run=ns.run, **kwargs)


def _rev_or_empty(root, *args: str) -> str:
    """Like ``_rev``, but a failing git call (a gone ref) is the empty string."""
    done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    return done.stdout.strip() if done.returncode == 0 else ""


def _branch_gone(root, branch: str) -> bool:
    return _rev_or_empty(root, "rev-parse", "--verify", "-q", f"refs/heads/{branch}") == ""


def _rev(root, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=root, capture_output=True, text=True, check=True
    ).stdout.strip()


def _merge_count(root, old: str) -> int:
    """Commits the target grew since ``old`` (one merge commit: D2's kills)."""
    out = _rev(root, "rev-list", f"{old}..refs/heads/develop")
    return len([one for one in out.splitlines() if one.strip()])


def _install_hook(root, where: str, name: str, body: str) -> None:
    """Install an executable hook for the checkout ``root`` (``where`` is
    documentation only; the git dir decides)."""
    git_dir = _rev(root, "rev-parse", "--git-dir")
    hooks = Path(git_dir if git_dir.startswith("/") else Path(root) / git_dir) / "hooks"
    hooks.mkdir(parents=True, exist_ok=True)
    path = hooks / name
    path.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
    path.chmod(0o755)


# ------------------------------------------------- the five listed cases ---


def test_checkout_on_target_clean_is_fast_forwarded(tmp_path):
    ns = fx.deliverable(tmp_path)
    old = fx.target_head(ns.root)

    out = _work(ns)
    assert out["state"] == "merged"
    assert out["merged_sha"] == fx.target_head(ns.root)
    assert out["reviewed_sha"] == ns.head
    assert _merge_count(ns.root, old) == 1
    # the main checkout moved with the branch: the ff is its work
    assert _rev(ns.root, "rev-parse", "HEAD") == out["merged_sha"]
    assert _rev(ns.root, "status", "--porcelain") == ""
    # the story worktree and branch are gone
    assert not ns.tree.exists()
    assert _branch_gone(ns.root, BRANCH)
    assert _state_merged(ns)


def test_overlapping_change_is_checkout_dirty(tmp_path):
    ns = fx.deliverable(tmp_path)
    old = fx.target_head(ns.root)
    # an uncommitted change to the file the story's diff touches
    (ns.root / "src" / "module.py").write_text("value = 999\n", encoding="utf-8")

    out = _work(ns)
    assert out["ok"] is False
    assert out["state"] == "checkout_dirty"
    assert out["error"] == (
        f"the merge of {STORY} would overwrite uncommitted changes in the main checkout: "
        "commit or stash them there, then run the story again"
    )
    # nothing has moved
    assert fx.target_head(ns.root) == old
    assert _merge_count(ns.root, old) == 0
    assert ns.tree.exists()

    # after a stash the next call merges
    subprocess.run(["git", "stash", "-q"], cwd=ns.root, check=True)
    out = _work(ns)
    assert out["state"] == "merged"
    assert _merge_count(ns.root, old) == 1


def test_untouched_change_survives_the_merge(tmp_path):
    ns = fx.deliverable(tmp_path)
    (ns.root / "README.md").write_text("# scratch, edited\n", encoding="utf-8")

    out = _work(ns)
    assert out["state"] == "merged"
    assert (ns.root / "README.md").read_text(encoding="utf-8").endswith("edited\n")


def test_branch_checked_out_nowhere_uses_update_ref(tmp_path):
    ns = fx.deliverable(tmp_path)
    old = fx.target_head(ns.root)
    subprocess.run(["git", "checkout", "-q", "-B", "elsewhere"], cwd=ns.root, check=True)

    out = _work(ns)
    assert out["state"] == "merged"
    assert _rev(ns.root, "rev-parse", "HEAD") != out["merged_sha"]  # the other branch
    assert fx.target_head(ns.root) == out["merged_sha"]
    assert _merge_count(ns.root, old) == 1


def test_branch_moved_between_read_and_move_merges_again(tmp_path):
    ns = fx.deliverable(tmp_path)
    old = fx.target_head(ns.root)
    from vsdd.delivery import local

    real = local.move_branch
    raced = {"n": 0}

    def person_commits(ctx, branch, old_read, new):
        # a person commits to the target between the read and the move, once
        if raced["n"] == 0:
            raced["n"] += 1
            fx.commit_on_target(ns.root, "person.md", "hi\n", "a person's commit")
        return real(ctx, branch, old_read, new)

    local.move_branch = person_commits
    try:
        out = _work(ns)
    finally:
        local.move_branch = real
    assert out["state"] == "merged"
    assert _merge_count(ns.root, old) == 2  # the person's commit and the story's merge
    assert _rev(ns.root, "rev-parse", "HEAD") == fx.target_head(ns.root)


def test_target_moved_while_checked_out_nowhere_merges_again(tmp_path):
    """The update-ref half races too: with the target checked out in no
    worktree a person's commit between the read and the move is answered
    stale, and the next attempt moves from the head that is (S4R-delivery-9)."""
    ns = fx.deliverable(tmp_path)
    old = fx.target_head(ns.root)
    subprocess.run(["git", "checkout", "-q", "-B", "elsewhere"], cwd=ns.root, check=True)
    from vsdd.delivery import local

    real = local.move_branch
    raced = {"n": 0, "sha": ""}

    def person_commits(ctx, branch, old_read, new):
        if raced["n"] == 0:
            raced["n"] += 1
            # the person commits on the target in the main checkout, which
            # then sits on the other branch again: at the move the target is
            # checked out in no worktree
            subprocess.run(["git", "checkout", "-q", "develop"], cwd=ns.root, check=True)
            raced["sha"] = fx.commit_on_target(ns.root, "person.md", "hi\n", "a person's commit")
            subprocess.run(["git", "checkout", "-q", "elsewhere"], cwd=ns.root, check=True)
        return real(ctx, branch, old_read, new)

    local.move_branch = person_commits
    try:
        out = _work(ns)
    finally:
        local.move_branch = real
    assert out["state"] == "merged"
    assert _merge_count(ns.root, old) == 2  # the person's commit and the story's merge
    # the update-ref moved nothing but a branch at the head that was read:
    # the person's commit is still on the target, under the merge
    assert out["merged_sha"] == fx.target_head(ns.root)
    assert _rev(ns.root, "rev-parse", "refs/heads/develop^") == raced["sha"]


def test_move_branch_wrong_old_is_stale(tmp_path):
    """A direct move_branch with a wrong old never moves the branch: the
    update-ref carries the read head as its verifier (S4R-delivery-9)."""
    ns = fx.deliverable(tmp_path)
    from vsdd.delivery import local

    ctx = fx.job_context(ns.root, STORY, ns.run)
    old = fx.target_head(ns.root)
    new = _merge_commit(ns, ctx, old)
    # a person's commit moved the branch; the target is checked out nowhere
    fx.commit_on_target(ns.root, "person.md", "hi\n", "a person's commit")
    now = fx.target_head(ns.root)
    subprocess.run(["git", "checkout", "-q", "-B", "elsewhere"], cwd=ns.root, check=True)
    status, value = local.move_branch(ctx, "develop", old, new)
    assert status == "stale"
    assert value == now
    assert fx.target_head(ns.root) == now  # nothing moved


# ------------------------------------------------------ VSA-10, the answers ---


def test_move_branch_three_answers(tmp_path):
    ns = fx.deliverable(tmp_path)
    from vsdd.delivery import local

    ctx = fx.job_context(ns.root, STORY, ns.run)
    old = fx.target_head(ns.root)
    new = _merge_commit(ns, ctx, old)

    # (1) a clean holder is fast-forwarded
    status, value = local.move_branch(ctx, "develop", old, new)
    assert status == "moved" and value == ""

    # (2) a refusal while the branch still sits at old: dirty, the checkout named
    ns2 = fx.deliverable(tmp_path / "second")
    ctx2 = fx.job_context(ns2.root, STORY, ns2.run)
    old2 = fx.target_head(ns2.root)
    new2 = _merge_commit(ns2, ctx2, old2)
    (ns2.root / "src" / "module.py").write_text("value = 777\n", encoding="utf-8")
    status, value = local.move_branch(ctx2, "develop", old2, new2)
    assert status == "dirty"
    assert value == (
        f"the merge of {STORY} would overwrite uncommitted changes in the main checkout: "
        "commit or stash them there, then run the story again"
    )

    # (3) the branch moved under us: stale with the head now
    fx.commit_on_target(ns2.root, "person.md", "x\n", "moved")
    now = fx.target_head(ns2.root)
    status, value = local.move_branch(ctx2, "develop", old2, new2)
    assert status == "stale" and value == now


def test_branch_that_keeps_moving_refuses(tmp_path, monkeypatch):
    ns = fx.deliverable(tmp_path)
    from vsdd.delivery import local

    moves = {"n": 0}

    def stale(ctx, branch, old, new):
        moves["n"] += 1
        return "stale", fx.target_head(ns.root)

    monkeypatch.setattr(local, "move_branch", stale)
    out = _work(ns)
    assert out["state"] == "refused"
    assert out["error"] == "develop moved 5 times during delivery: run the story again"
    assert moves["n"] == 5


def test_story_head_moved_during_merge_rechecks(tmp_path, monkeypatch):
    ns = fx.deliverable(tmp_path)
    old = fx.target_head(ns.root)
    from vsdd.delivery import local

    bumped = {"n": 0}

    def bump_once(name):
        if name == "merged" and bumped["n"] == 0:
            bumped["n"] += 1
            # an empty commit: the same tree, so the patch ids of the
            # evidence hold and the checks pass again from row 3
            subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "bump"],
                           cwd=ns.tree, check=True)

    monkeypatch.setattr(local, "_point", bump_once)
    out = _work(ns)
    assert out["state"] == "merged"
    assert _merge_count(ns.root, old) == 1


def test_story_head_moved_twice_refuses(tmp_path, monkeypatch):
    ns = fx.deliverable(tmp_path)
    from vsdd.delivery import local

    def bump_always(name):
        if name == "merged":
            subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "bump"],
                           cwd=ns.tree, check=True)

    monkeypatch.setattr(local, "_point", bump_always)
    out = _work(ns)
    assert out["state"] == "refused"
    assert out["error"] == f"{BRANCH} moved twice during delivery"


# ---------------------------------------------------------- hooks and env ---


def test_merge_message_is_title_and_trailer_only(tmp_path):
    ns = fx.deliverable(tmp_path)
    seen = ns.root / "commit-msg-saw.txt"
    _install_hook(ns.root, ".git", "commit-msg", f'cp "$1" {seen}')

    out = _work(ns)
    assert out["state"] == "merged"
    assert seen.read_text(encoding="utf-8") == (
        f"{STORY}: Sample story\n\nFactory-Story: {STORY}\n"
    )


def test_merge_hooks_run_in_the_product_environment(tmp_path):
    import sys

    ns = fx.deliverable(tmp_path)
    seen = ns.root / "env-saw.txt"
    _install_hook(ns.root, ".git", "pre-commit", f"env > {seen}")

    out = _work(ns)
    assert out["state"] == "merged"
    lines = seen.read_text(encoding="utf-8").splitlines()
    assert not [one for one in lines if one.startswith("VSDD_")]
    for one in (line for line in lines if line.startswith("VIRTUAL_ENV=")):
        assert one.split("=", 1)[1] != sys.prefix


def test_both_strategies_run_pre_commit_never_pre_merge_commit(tmp_path):
    for name, strategy in (("first", "squash"), ("second", "merge")):
        ns = fx.deliverable(tmp_path / name, strategy=strategy)
        fired = tmp_path / name
        _install_hook(ns.root, ".git", "pre-commit", f"touch {fired}.pre-commit")
        _install_hook(ns.root, ".git", "pre-merge-commit", f"touch {fired}.pre-merge-commit")

        out = _work(ns)
        assert out["state"] == "merged", out
        assert (fired.with_suffix(".pre-commit")).exists()
        assert not (fired.with_suffix(".pre-merge-commit")).exists()


def test_merge_strategy_merge_keeps_story_commits(tmp_path):
    ns = fx.deliverable(tmp_path, strategy="merge")
    old = fx.target_head(ns.root)

    out = _work(ns)
    assert out["state"] == "merged"
    story_commits = _rev(ns.root, "rev-list", f"{old}..refs/heads/develop")
    assert ns.head in story_commits.splitlines()  # the story's own commit kept
    assert _merge_count(ns.root, old) == 2  # the story commit and the merge commit


def test_hook_rejection_refuses_and_moves_nothing(tmp_path):
    ns = fx.deliverable(tmp_path)
    old = fx.target_head(ns.root)
    _install_hook(ns.root, ".git", "pre-commit", "exit 1")

    out = _work(ns)
    assert out["state"] == "refused"
    assert "git hook pre-commit refused the merge commit in .worktrees/_integration" in out["error"]
    assert fx.target_head(ns.root) == old
    assert _merge_count(ns.root, old) == 0

    # the next call merges
    (ns.root / ".git" / "hooks" / "pre-commit").unlink()
    out = _work(ns)
    assert out["state"] == "merged"


def test_merge_left_in_integration_worktree_is_cleared(tmp_path, monkeypatch):
    ns = fx.deliverable(tmp_path)
    from pathlib import Path

    from vsdd.state import gitrun, worktrees

    old = fx.target_head(ns.root)
    integration = worktrees.set_integration(ns.root, old)
    subprocess.run(["git", "merge", "--no-commit", "--no-ff", ns.head],
                   cwd=integration, check=True, capture_output=True)
    # D2's reset really runs: the integration worktree the tool finds is
    # reset --hard before set_integration builds on it (S4R-delivery-13b)
    resets = []
    real_git = gitrun.git

    def recording_git(cwd, *args, **kwargs):
        if Path(cwd).resolve() == integration.resolve() and args[:2] == ("reset", "--hard"):
            resets.append(args)
        return real_git(cwd, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git", recording_git)
    out = _work(ns)
    assert out["state"] == "merged"
    assert resets, "the integration worktree was not reset before the merge"


# --------------------------------------------------------- refusals, D5, D7 ---


def test_sandbox_refusal_names_the_sandbox(tmp_path, monkeypatch):
    ns = fx.deliverable(tmp_path)
    old = fx.target_head(ns.root)
    from vsdd.delivery import local

    real_hook_git = local.hook_git
    calls = {"n": 0}

    def refused_once(ctx, cwd, *args):
        calls["n"] += 1
        if calls["n"] == 1:
            return 128, (
                "error: unable to create '.worktrees/_integration/index.lock': "
                "Operation not permitted"
            )
        return real_hook_git(ctx, cwd, *args)

    monkeypatch.setattr(local, "hook_git", refused_once)
    out = _work(ns)
    assert out["state"] == "refused"
    assert "sandbox" in out["error"]
    assert "Operation not permitted" in out["error"]
    assert fx.target_head(ns.root) == old

    # the next call merges: nothing was undone
    out = _work(ns)
    assert out["state"] == "merged"


def test_sandbox_refusal_at_the_fast_forward_is_refused(tmp_path, monkeypatch):
    """D7: the fast-forward in the person's checkout is a git write of
    delivery; the sandbox there is answered refused, not checkout_dirty."""
    ns = fx.deliverable(tmp_path)
    old = fx.target_head(ns.root)
    from vsdd.delivery import local

    real_hook_git = local.hook_git
    fired = {"n": 0}

    def refuse_ff(ctx, cwd, *args):
        if "--ff-only" in args and fired["n"] == 0:
            fired["n"] += 1
            return 128, "error: unable to create 'index.lock': Operation not permitted"
        return real_hook_git(ctx, cwd, *args)

    monkeypatch.setattr(local, "hook_git", refuse_ff)
    out = _work(ns)
    assert out["state"] == "refused"
    assert "sandbox" in out["error"]
    assert fx.target_head(ns.root) == old

    # the next call merges: nothing was undone
    out = _work(ns)
    assert out["state"] == "merged"
    assert _merge_count(ns.root, old) == 1


def test_refused_merge_in_commit_is_aborted(tmp_path):
    """D10: a clean merge-in whose commit git refuses is aborted and refused
    (D7's wording), leaving the story worktree with no merge in progress."""
    ns = fx.deliverable(tmp_path)
    # a person's unrelated change on the target: the merge-in direction is clean
    old = fx.target_head(ns.root)
    fx.commit_on_target(ns.root, "person.md", "hello\n", "a person's commit")
    # a pre-commit hook that refuses only inside the story worktree, where
    # the tool commits the clean merge-in
    _install_hook(
        ns.root, ".git", "pre-commit",
        f'case "$PWD" in *.worktrees/{STORY}) exit 1;; *) exit 0;; esac',
    )
    from vsdd.delivery import local

    ctx = fx.job_context(ns.root, STORY, ns.run)
    in_progress, tail, error = local.merge_in(ctx, ns.tree, fx.target_head(ns.root),
                                              STORY, "Sample story")
    assert not in_progress
    assert "git hook pre-commit" in error
    # the merge-in was aborted: no merge in progress, no markers
    assert _rev_or_empty(ns.tree, "rev-parse", "-q", "--verify", "MERGE_HEAD") == ""
    assert _rev(ns.tree, "status", "--porcelain") == ""
    assert "not in progress" not in tail


# ------------------------------------------------------------- conflict, D10 ---


def test_conflict_leaves_merge_in_progress_in_story_worktree(tmp_path):
    ns = fx.deliverable(tmp_path)
    old = fx.target_head(ns.root)
    fx.commit_on_target(ns.root, "src/module.py", "value = 5\n", "conflicting person commit")
    persons = fx.target_head(ns.root)  # the person's commit, delivery moved nothing

    out = _work(ns)
    assert out["ok"] is True
    assert out["state"] == "conflict"
    assert out["reviewed_sha"] == ns.head
    assert "src/module.py" in out["changed_files"]
    # markers and the merge in progress in the story worktree
    text = (ns.tree / "src" / "module.py").read_text(encoding="utf-8")
    assert "<<<<<<<" in text
    assert _rev_or_empty(ns.tree, "rev-parse", "-q", "--verify", "MERGE_HEAD") != ""
    # the integration worktree is clean at the head the delivery read
    integration = ns.root / ".worktrees" / "_integration"
    assert _rev(integration, "rev-parse", "HEAD") == persons
    assert _rev(integration, "status", "--porcelain") == ""
    assert fx.target_head(ns.root) == persons
    assert "the merge is in progress in .worktrees/" + STORY in out["detail"]
    # the recorded base still holds, and so does the red record (VSA-18)
    assert fx.base_of(ns.root, STORY) == ns.base
    _ = old


def test_conflict_answered_again_while_merge_in_progress(tmp_path):
    ns = fx.deliverable(tmp_path)
    fx.commit_on_target(ns.root, "src/module.py", "value = 5\n", "conflicting person commit")
    first = _work(ns)
    assert first["state"] == "conflict"

    second = _work(ns)
    assert second["state"] == "conflict"  # not a dirty complaint about the markers
    assert second["reviewed_sha"] == first["reviewed_sha"]


def test_conflict_files_do_not_chase_the_target_now(tmp_path):
    """D10: the conflict's files are those of the merge the tool made and
    threw away — a person's later commit on the target is not listed, though
    the merge in progress waits and the target has moved (S4R-delivery-15)."""
    ns = fx.deliverable(tmp_path)
    fx.commit_on_target(ns.root, "src/module.py", "value = 5\n", "conflicting person commit")
    first = _work(ns)
    assert first["state"] == "conflict"

    # a person's new file lands on the target while the repair waits
    fx.commit_on_target(ns.root, "later.md", "hi\n", "a later person commit")

    second = _work(ns)  # MERGE_HEAD still set: answered conflict again
    assert second["state"] == "conflict"
    assert "later.md" not in second["changed_files"]
    assert second["changed_files"] == first["changed_files"]


def test_conflict_merge_in_keeps_base_and_red_record(tmp_path):
    ns = fx.deliverable(tmp_path)
    fx.commit_on_target(ns.root, "src/module.py", "value = 5\n", "conflicting person commit")
    assert _work(ns)["state"] == "conflict"
    # the merge-in keeps the recorded base and the red record (VSA-01, VSA-18)
    assert fx.base_of(ns.root, STORY) == ns.base
    from vsdd.state.gate_evidence import evidence

    assert evidence(ns.root, "red", STORY) is not None


def test_deliver_after_conflict_repair_merges(tmp_path):
    ns = fx.deliverable(tmp_path)
    old = fx.target_head(ns.root)
    fx.commit_on_target(ns.root, "src/module.py", "value = 5\n", "conflicting person commit")
    assert _work(ns)["state"] == "conflict"

    # the repair step: resolve, commit, and run the gates again (fix-findings 5)
    (ns.tree / "src" / "module.py").write_text("value = 5\n# repaired\n", encoding="utf-8")
    fx._git(ns.tree, "add", "-A")
    fx._git(ns.tree, "commit", "-qm", "repair: the target is merged in")
    fx.refresh(ns.root, STORY)

    out = _work(ns)
    assert out["state"] == "merged"
    assert _merge_count(ns.root, old) == 2  # the person's commit and the merge
    assert not ns.tree.exists()


# ------------------------------------------------------------- the kills ---


def test_kill_before_intent_merges_once(tmp_path, monkeypatch):
    ns = fx.deliverable(tmp_path)
    old = fx.target_head(ns.root)
    _kill(monkeypatch, "merged")

    with pytest.raises(RuntimeError):
        _work(ns)
    out = _work(ns)
    assert out["state"] == "merged"
    assert _merge_count(ns.root, old) == 1
    assert not ns.tree.exists()


def test_kill_after_intent_before_move_merges_once(tmp_path, monkeypatch):
    ns = fx.deliverable(tmp_path)
    old = fx.target_head(ns.root)
    _kill(monkeypatch, "intent")

    with pytest.raises(RuntimeError):
        _work(ns)
    assert fx.target_head(ns.root) == old  # the move never happened
    out = _work(ns)
    assert out["state"] == "merged"
    assert _merge_count(ns.root, old) == 1
    assert not fx.intent_left(ns.root)


def test_kill_after_move_adopts_the_recorded_merge(tmp_path, monkeypatch):
    ns = fx.deliverable(tmp_path)
    old = fx.target_head(ns.root)
    _kill(monkeypatch, "moved")

    with pytest.raises(RuntimeError):
        _work(ns)
    moved = fx.target_head(ns.root)
    assert moved != old  # the branch moved; the record did not happen

    out = _work(ns)
    assert out["state"] == "merged"
    assert out["merged_sha"] == moved  # adopted with no second merge
    assert _merge_count(ns.root, old) == 1
    assert not fx.intent_left(ns.root)


def test_kill_after_record_finishes_cleanup(tmp_path, monkeypatch):
    ns = fx.deliverable(tmp_path)
    old = fx.target_head(ns.root)
    _kill(monkeypatch, "recorded")

    with pytest.raises(RuntimeError):
        _work(ns)
    out = _work(ns)
    assert out["state"] == "merged"
    assert _merge_count(ns.root, old) == 1
    assert not ns.tree.exists()
    assert _branch_gone(ns.root, BRANCH)


def test_lost_intent_adopts_by_trailer(tmp_path, monkeypatch):
    ns = fx.deliverable(tmp_path)
    old = fx.target_head(ns.root)
    _kill(monkeypatch, "moved")
    with pytest.raises(RuntimeError):
        _work(ns)
    # the intent file is lost with .factory/local/
    assert fx.target_head(ns.root) != old
    fx.drop_intent(ns.root)

    out = _work(ns)
    assert out["state"] == "merged"
    assert _merge_count(ns.root, old) == 1  # adopted by the trailer, no second merge


def test_empty_merge_without_trailer_refuses(tmp_path):
    ns = fx.deliverable(tmp_path)
    # the target already holds the story's change, without the trailer
    module = ns.root / "src" / "module.py"
    module.write_text(module.read_text(encoding="utf-8") + fx.STORY_CHANGE, encoding="utf-8")
    (ns.root / "src" / "extra.py").write_text("value = 42\n", encoding="utf-8")
    fx._git(ns.root, "add", "-A")
    fx._git(ns.root, "commit", "-qm", "the same change, by hand")

    out = _work(ns)
    assert out["state"] == "refused"
    assert out["error"] == f"{STORY} has no changes against develop"


def test_lock_held_refuses_loudly(tmp_path):
    import fcntl

    ns = fx.deliverable(tmp_path)
    lock_path = ns.root / ".factory" / "local" / "deliver.lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path.touch()
    fd = lock_path.open("rb")
    fcntl.flock(fd, fcntl.LOCK_EX)
    try:
        from vsdd.delivery import deliver

        ctx = fx.job_context(ns.root, STORY, ns.run, seconds=30.0)
        out = deliver.work(ctx)
        assert out["state"] == "refused"
        assert ".factory/local/deliver.lock" in out["error"]
        assert "held" in out["error"]
        import re as _re
        assert _re.search(r"for \d+ s$", out["error"]), out["error"]
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        fd.close()


# ---------------------------------------------------------------- cleanup ---


def test_worktree_and_branch_removed_product_stopped(tmp_path, monkeypatch):
    ns = fx.deliverable(tmp_path)
    from vsdd.gates import jobs

    stopped = []
    real = jobs.stop_products

    def recorder(root, **kwargs):
        stopped.append(kwargs)
        return real(root, **kwargs)

    monkeypatch.setattr(jobs, "stop_products", recorder)

    out = _work(ns)
    assert out["state"] == "merged"
    assert not ns.tree.exists()
    assert _branch_gone(ns.root, BRANCH)
    assert any(kwargs.get("subject") == STORY for kwargs in stopped)


def test_moved_branch_is_kept(tmp_path, monkeypatch):
    ns = fx.deliverable(tmp_path)
    from vsdd.delivery import local

    def bump(name):
        if name == "recorded":
            # someone recommitted on the story branch after the record
            subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "kept"],
                           cwd=ns.tree, check=True)

    monkeypatch.setattr(local, "_point", bump)
    out = _work(ns)
    assert out["state"] == "merged"
    # the branch is not at the delivered commit any more: it is kept
    assert _rev(ns.root, "rev-parse", f"refs/heads/{BRANCH}") != ns.head


def test_flush_failure_leaves_merged(tmp_path, monkeypatch):
    ns = fx.deliverable(tmp_path)
    from vsdd.state import commits

    def failed(root, reason, *, run=""):
        return {"ok": False, "state": "failed", "error": "boom"}

    monkeypatch.setattr(commits, "flush", failed)
    out = _work(ns)
    assert out["state"] == "merged"
    assert out["merged_sha"] == fx.target_head(ns.root)
    assert _state_merged(ns)


# ----------------------------------------------------- the review's fixes ---


def test_trailer_adoption_never_moves_the_target(tmp_path, monkeypatch):
    """D5's second route: with the intent lost, a person's commit on the
    target and the target checked out nowhere, the merge that leaves nothing
    to commit adopts the trailer commit as it sits — the target branch never
    moves back (S4R-delivery-1)."""
    ns = fx.deliverable(tmp_path)
    old = fx.target_head(ns.root)
    _kill(monkeypatch, "moved")
    with pytest.raises(RuntimeError):
        _work(ns)
    first_merge = fx.target_head(ns.root)
    assert first_merge != old
    # the intent is lost with .factory/local/, a person commits on the
    # target, and the main checkout switches branch: the target is checked
    # out in no worktree
    fx.drop_intent(ns.root)
    person = fx.commit_on_target(ns.root, "person.md", "hi\n", "a person's commit")
    subprocess.run(["git", "checkout", "-q", "-B", "elsewhere"], cwd=ns.root, check=True)

    out = _work(ns)
    assert out["state"] == "merged"
    assert out["merged_sha"] == first_merge  # adopted, no second merge
    # the target still holds the person's commit: nothing moved back
    assert fx.target_head(ns.root) == person
    assert _merge_count(ns.root, old) == 2
    assert not fx.intent_left(ns.root)
    assert not ns.tree.exists()
    assert fx.closure_of(ns.root, STORY)["delivery"]["merged_sha"] == first_merge


def test_merged_record_failure_keeps_the_intent(tmp_path, monkeypatch):
    """A StoreBusy on the merged write is refused with its cause, keeps the
    intent, does no cleanup — and the next call adopts the intent
    (S4R-delivery-2)."""
    ns = fx.deliverable(tmp_path)
    from vsdd.state import cycles
    from vsdd.state.store import StoreBusy

    real = cycles.closure_update
    calls = {"n": 0}

    def busy_on_merge(project, cycle, workflow, subject, mutate):
        calls["n"] += 1
        if calls["n"] == 1:
            raise StoreBusy("busy", "flush.lock is held by another process")
        return real(project, cycle, workflow, subject, mutate)
    monkeypatch.setattr(cycles, "closure_update", busy_on_merge)

    old = fx.target_head(ns.root)
    out = _work(ns)
    assert out["state"] == "refused"
    assert "could not record it" in out["error"]
    assert "flush.lock is held by another process" in out["error"]
    # the branch moved, the intent stands, nothing was cleaned
    merged = fx.target_head(ns.root)
    assert merged != old
    assert fx.intent_left(ns.root)
    assert ns.tree.exists()
    log = (ns.root / ".factory" / "local" / "jobs" / "delivery-test.log").read_text("utf-8")
    assert "the merged record failed" in log

    # the next call adopts the intent and finishes
    out = _work(ns)
    assert out["state"] == "merged"
    assert out["merged_sha"] == merged
    assert not fx.intent_left(ns.root)
    assert not ns.tree.exists()


def test_set_integration_not_permitted_is_recorded(tmp_path, monkeypatch):
    """D7's main case, recorded: a set_integration the sandbox refused is
    answered refused AND written to the closure (S4R-delivery-8)."""
    ns = fx.deliverable(tmp_path)
    from vsdd.state import worktrees

    def refused_add(root, commit):
        raise worktrees.WorktreeError(
            "not_permitted",
            "sandbox: git worktree add (the Bash sandbox refuses writes under "
            ".git/worktrees; run the command outside the sandbox)")
    monkeypatch.setattr(worktrees, "set_integration", refused_add)

    old = fx.target_head(ns.root)
    out = _work(ns)
    assert out["state"] == "refused"
    assert "sandbox" in out["error"]
    assert fx.target_head(ns.root) == old
    delivery = fx.closure_of(ns.root, STORY)["delivery"]
    assert delivery["state"] == "refused"
    assert delivery["run"] == ns.run
    assert "sandbox" in (delivery.get("detail") or "")


def test_hook_output_is_in_the_named_log(tmp_path):
    """Row 13 names the job log; the hook's whole output is in it, not only
    the command line and the exit code (S4R-delivery-7)."""
    ns = fx.deliverable(tmp_path)
    _install_hook(ns.root, ".git", "pre-commit",
                  "echo hook-line-one\necho hook-line-two\nexit 1")
    out = _work(ns)
    assert out["state"] == "refused"
    assert "git hook pre-commit refused the merge commit" in out["error"]
    log = (ns.root / ".factory" / "local" / "jobs" / "delivery-test.log").read_text("utf-8")
    assert "hook-line-one" in log  # the first line — the error carries only the last
    assert "hook-line-two" in log


def test_merge_in_refused_without_merge_in_progress(tmp_path):
    """A merge-in git refuses for another reason — an untracked file in the
    way, no MERGE_HEAD, no unmerged entries — is a refusal naming its cause,
    never a phantom 'the merge is in progress' (S4R-delivery-10)."""
    ns = fx.deliverable(tmp_path)
    fx.commit_on_target(ns.root, "person.md", "hello\n", "a person's commit")
    from vsdd.delivery import local

    ctx = fx.job_context(ns.root, STORY, ns.run)
    old = fx.target_head(ns.root)
    (ns.tree / "person.md").write_text("local untracked\n", encoding="utf-8")
    in_progress, _tail, error = local.merge_in(ctx, ns.tree, old, STORY, "Sample story")
    assert not in_progress
    assert "refused the merge commit" in error
    assert _rev_or_empty(ns.tree, "rev-parse", "-q", "--verify", "MERGE_HEAD") == ""


def test_sandbox_seen_beyond_the_last_output_line(tmp_path, monkeypatch):
    """The sandbox is sought in the whole output of the call, not only its
    last line (S4R-delivery-10)."""
    ns = fx.deliverable(tmp_path)
    from vsdd.delivery import local
    from vsdd.gates.jobs import CommandResult

    ctx = fx.job_context(ns.root, STORY, ns.run)

    def two_line_run(command, *, cwd, env=None, output=None):
        Path(output).write_text(
            "warning: a prelude line\n"
            "error: unable to create 'index.lock': Operation not permitted\n"
            "fatal: cannot lock ref\n",
            encoding="utf-8",
        )
        return CommandResult(128, 0.1, output)

    monkeypatch.setattr(ctx, "run", two_line_run)
    in_progress, _tail, error = local.merge_in(ctx, ns.tree, ns.base, STORY, "Sample story")
    assert not in_progress
    assert "sandbox" in error  # seen in the whole output, last line included
    assert "cannot lock ref" in error  # the refusal still names git's last line


def test_stored_detail_carries_no_machine_path(tmp_path, monkeypatch):
    """git's own line is stored verbatim in the tracked detail: the project
    root, resolved and as given, is stripped from it (S4R-delivery-11)."""
    ns = fx.deliverable(tmp_path)
    from vsdd.delivery import local

    real_hook_git = local.hook_git
    fired = {"n": 0}

    def refused_once(ctx, cwd, *args):
        fired["n"] += 1
        if fired["n"] == 1:
            line = (f"error: unable to create '{Path(ns.root).resolve()}"
                    "/.git/worktrees/_integration/index.lock': Operation not permitted")
            return 128, line
        return real_hook_git(ctx, cwd, *args)

    monkeypatch.setattr(local, "hook_git", refused_once)
    out = _work(ns)
    assert out["state"] == "refused"
    delivery = fx.closure_of(ns.root, STORY)["delivery"]
    detail = delivery.get("detail") or ""
    assert str(ns.root) not in detail
    assert str(Path(ns.root).resolve()) not in detail
    assert "index.lock" in detail


def test_relative_names_the_main_checkout_through_a_symlink(tmp_path):
    """relative() compares resolved paths: a symlinked project root names the
    main checkout, never ``.`` (S4R-delivery-11)."""
    from vsdd.delivery import local

    real = tmp_path / "project"
    real.mkdir()
    link = tmp_path / "link"
    link.symlink_to(real, target_is_directory=True)
    assert local.relative(link, real) == "the main checkout"
    assert local.relative(link, link) == "the main checkout"
    assert local.relative(real, link) == "the main checkout"
    assert local.relative(link, real / "src" / "m.py") == "src/m.py"
    assert local.relative(real, link / "src" / "m.py") == "src/m.py"


def test_kill_between_record_and_event_still_emits(tmp_path, monkeypatch):
    """A kill after the merged record and before the event loses nothing:
    the resumption finds no pr.merged for the commit and emits it, with the
    branch the intent kept (S4R-delivery-15a)."""
    ns = fx.deliverable(tmp_path)
    from vsdd.delivery import deliver

    real = deliver._events_and_flush
    fired = {"n": 0}

    def die_before_the_event(ctx, root, story, branch, new, url=""):
        if fired["n"] == 0:
            fired["n"] += 1
            raise RuntimeError("killed before the event")
        return real(ctx, root, story, branch, new, url=url)

    monkeypatch.setattr(deliver, "_events_and_flush", die_before_the_event)
    with pytest.raises(RuntimeError):
        _work(ns)
    delivery = fx.closure_of(ns.root, STORY)["delivery"]
    assert delivery["state"] == "merged"  # the record stands
    assert fx.intent_left(ns.root)  # the intent survived with the branch
    assert _merged_events(ns.root) == []

    out = _work(ns)
    assert out["state"] == "merged"
    events = _merged_events(ns.root)
    assert [(one["story"], one["head"], one["branch"]) for one in events] == [
        (STORY, out["merged_sha"], "develop")
    ]


def test_two_kills_still_emit_the_branch(tmp_path, monkeypatch):
    """A kill before the event, then a kill in the resumption's cleanup: the
    third call still emits ``pr.merged`` with the target branch — the intent
    outlives the cleanup and is dropped only after the event, and without it
    the branch comes from the story's target (S4R-delivery-C1-2)."""
    ns = fx.deliverable(tmp_path)
    from vsdd.delivery import deliver

    real_events = deliver._events_and_flush
    real_cleanup = deliver._cleanup
    stage = {"n": 0}

    def die_first_event(ctx, root, story, branch, new, url=""):
        if stage["n"] == 0:
            stage["n"] += 1
            raise RuntimeError("killed before the event")
        return real_events(ctx, root, story, branch, new, url=url)

    def die_first_cleanup(ctx, root, story, head):
        if stage["n"] == 1:
            stage["n"] += 1
            raise RuntimeError("killed in the resumption's cleanup")
        return real_cleanup(ctx, root, story, head)

    monkeypatch.setattr(deliver, "_events_and_flush", die_first_event)
    with pytest.raises(RuntimeError):
        _work(ns)
    monkeypatch.setattr(deliver, "_cleanup", die_first_cleanup)
    with pytest.raises(RuntimeError):
        _work(ns)
    assert fx.intent_left(ns.root)  # the intent survives the resumption's kill

    out = _work(ns)
    assert out["state"] == "merged"
    assert not fx.intent_left(ns.root)
    events = _merged_events(ns.root)
    assert [(one["story"], one["head"], one["branch"]) for one in events] == [
        (STORY, out["merged_sha"], "develop")
    ]


def test_cleanup_note_is_stored_in_the_closure_detail(tmp_path, monkeypatch):
    """3.4: the merged closure's detail is the output's detail — the
    cleanup's note, a failed removal included (S4R-delivery-15c)."""
    ns = fx.deliverable(tmp_path)
    from vsdd.state import worktrees

    def refuses_removal(root, story, **kwargs):
        raise worktrees.WorktreeError("git", "remove refused by the test")

    monkeypatch.setattr(worktrees, "remove_story", refuses_removal)
    out = _work(ns)
    assert out["state"] == "merged"
    assert "the worktree could not be removed" in out["detail"]
    delivery = fx.closure_of(ns.root, STORY)["delivery"]
    assert delivery["state"] == "merged"
    assert "the worktree could not be removed" in (delivery.get("detail") or "")


def _merged_events(root) -> list[dict]:
    """The pr.merged events of the project's log, oldest first."""
    directory = Path(root) / ".factory" / "local" / "events"
    found: list[dict] = []
    if not directory.is_dir():
        return found
    for day in sorted(directory.glob("*.jsonl")):
        for line in day.read_text(encoding="utf-8").splitlines():
            if line.strip():
                event = json.loads(line)
                if event.get("type") == "pr.merged":
                    found.append(event)
    return found


# ---------------------------------------------------------------- helpers ---


def _state_merged(ns) -> dict:
    delivery = fx.closure_of(ns.root, STORY)["delivery"]
    assert delivery["state"] == "merged"
    assert delivery["merged_sha"] == fx.target_head(ns.root)
    assert delivery["pr"] == ""
    assert delivery["head"] == ns.head
    assert delivery["patch_id"]
    assert delivery["run"] == ns.run
    return delivery


def _kill(monkeypatch, at: str) -> None:
    """The next ``_point(<at>)`` raises once; the recovery call goes through."""
    from vsdd.delivery import local

    state = {"fired": False}

    def raise_at(name):
        if name == at and not state["fired"]:
            state["fired"] = True
            raise RuntimeError(f"killed at {name}")

    monkeypatch.setattr(local, "_point", raise_at)


def _merge_commit(ns, ctx, old: str) -> str:
    """A delivery-style merge commit in the integration worktree."""
    from vsdd.delivery import local
    from vsdd.state import worktrees

    integration = worktrees.set_integration(ns.root, old)
    code, line = local.merge_story(ctx, integration, "squash", ns.head)
    assert code == 0, line
    code, line = local.commit_staged(ctx, integration, STORY, "Sample story")
    assert code == 0, line
    return _rev(integration, "rev-parse", "HEAD")
