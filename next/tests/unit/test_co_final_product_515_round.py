"""The round co-final-product-515-r2: ORCH-645 — a delivery conflict's
answer names what the merge brings in, and the loop behind the repair is
told that work is not the story's.

The conflict answer (local mode and pull-request mode alike) keeps every
key as the base holds it — ``state``, ``ok``, ``changed_files``,
``reviewed_sha``, ``diff_patch``, ``pr``, the exit — and moves the words of
its ``detail`` alone: behind the base sentence stands one clause, ``; the
merge brings in work that is not this story's change: ...``, naming the
files changed only on the branch merged in (never a file of the story's own
range) and the commits the merged-in head holds and the story's head does
not, newest first, each by twelve characters and its subject; at most 20
files and 10 commits are named, each list then ending `` and <n> more``.
The story script reads the clause out of the answer's detail by the opening
words the tool and the script hold in one constant each, and the loop behind
a repair whose state was ``conflict`` carries the ruling's sentence in its
review, fix and arbitration tasks — only there.

The worlds are the landed builders' worlds: ``delivery_fixtures`` for the
local mode, ``delivery_pr_fixtures`` and the pull-request doubles for the
``pr`` mode, the dispatcher for the command itself, and the tree's own
scenario harness for the script. The bound cell (21 files, 11 commits), the
local mode's concluded branch, the range of the commits git cannot read, the
longer ids and the merge base git cannot say are computed with the tree's own
functions, as no landed builder lays them; the test says so where it does.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from tests.doubles.gh import control
from tests.unit import delivery_fixtures as fx
from tests.unit import delivery_pr_fixtures as fp

STORY = fx.STORY
NEXT = Path(__file__).resolve().parents[2]
CONST = "the merge brings in work that is not this story's change"
SENTENCE_NEEDLE = "not under review here"
RESOLVE_PREFIX = ("the merge is in progress in .worktrees/" + STORY
                  + ": resolve these files, then run the story again: ")
CONCLUDED_PREFIX = ("the target's head was merged into the story branch and "
                    "committed in .worktrees/" + STORY
                    + "; the story's files in the merge: ")


# ------------------------------------------------------------ the worlds ---


def _git(root, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=str(root), capture_output=True,
                          text=True, check=True)
    return done.stdout


def _work(ns) -> dict:
    return fx.work(ns.root, story=ns.story, run=ns.run)


def _person_two_files(ns) -> str:
    """The person's commits the conflict is laid on: one on a file the story
    also changes (the conflict), one the target adds alone."""
    fx.commit_on_target(ns.root, "src/module.py", "value = 5\n",
                        "conflicting person commit")
    return fx.commit_on_target(ns.root, "src/targets_only.py", "targets only\n",
                               "the target alone adds")


def _named_commits(root, head: str, old: str) -> list[str]:
    """The commit names, as the clause words them, read from git alone."""
    log = _git(root, "log", "--format=%H%x1f%s", f"{head}..{old}")
    names = []
    for line in log.split("\n"):
        line = line.strip()
        if not line:
            continue
        ident, _, subject = line.partition("\x1f")
        names.append(f"{ident[:12]} ({subject})")
    return names


def _assert_brought_clause(detail: str, prefix: str, resolve_list: str,
                           brought_files: list[str], commits: list[str]) -> None:
    """The cured shape of a conflict answer's detail, as words: the base
    sentence's prefix, the reduced list to resolve, and the clause with the
    brought-in files and commits."""
    clause = ("; " + CONST
              + ": files changed only on the branch merged in, with nothing to "
                "resolve in them: " + ", ".join(brought_files)
              + "; commits merged in, newest first: " + ", ".join(commits))
    assert detail == prefix + resolve_list + clause, detail
    assert CONST in detail
    # the words of the landed pull-request assertion keep holding (WR-C1-4)
    assert "integration branch" not in detail


# ------------------------------------------------- T1: the local mode, four cells ---


def test_local_conflict_answer_names_what_the_merge_brought_in(tmp_path):
    """The conflict answer of the merge the tool makes and throws away: the
    file to resolve is the story's alone; the clause names the target's
    alone file and the merged-in commits. Red on ``since``: the list held
    the target's file too and no clause stood."""
    ns = fx.deliverable(tmp_path)
    old = _person_two_files(ns)
    commits = _named_commits(ns.root, ns.head, old)

    out = _work(ns)
    assert out["ok"] is True
    assert out["state"] == "conflict"
    assert out["reviewed_sha"] == ns.head
    # changed_files is the base's: the story's change joined with what the
    # target brings in (G3), read as it always read
    assert out["changed_files"] == ["src/module.py", "src/targets_only.py"]
    _assert_brought_clause(out["detail"], RESOLVE_PREFIX, "src/module.py",
                           ["src/targets_only.py"], commits)
    # no file of the story's own range is named as brought in
    assert "src/extra.py" not in out["detail"]
    clause = out["detail"][out["detail"].index(CONST):]
    assert "src/module.py" not in clause
    # the markers stand in the file both sides changed, never in the target's
    # alone file
    text = (ns.tree / "src" / "module.py").read_text(encoding="utf-8")
    assert "<<<<<<<" in text
    assert "<<<<<<<" not in (ns.tree / "src" / "targets_only.py").read_text(encoding="utf-8")


def test_local_conflict_answer_given_again_says_the_same(tmp_path):
    """D2: the answer given again while the merge waits names the same work
    against the same old, the head the delivery read."""
    ns = fx.deliverable(tmp_path)
    _person_two_files(ns)
    first = _work(ns)
    second = _work(ns)
    assert second["state"] == "conflict"
    assert second["detail"] == first["detail"]
    assert second["reviewed_sha"] == first["reviewed_sha"]
    assert second["changed_files"] == first["changed_files"]


def _repair(ns, cells: int) -> None:
    """The repair a builder makes as methods/fix-findings.md says: resolve,
    ``git add``, ``git commit``; ``cells`` is the report's cell number."""
    if cells == 1:  # the resolution commit alone
        (ns.tree / "src" / "module.py").write_text("value = 5\n# repaired\n",
                                                   encoding="utf-8")
    elif cells == 2:  # a second repair commit touches the target's-alone file
        (ns.tree / "src" / "module.py").write_text("value = 5\n# repaired\n",
                                                   encoding="utf-8")
        fx._git(ns.tree, "add", "-A")
        fx._git(ns.tree, "commit", "-qm", "repair: the target is merged in")
        (ns.tree / "src" / "targets_only.py").write_text("targets only\ntouched\n",
                                                         encoding="utf-8")
    elif cells == 3:  # the merge commit itself edits the target's-alone file
        (ns.tree / "src" / "module.py").write_text("value = 5\n# repaired\n",
                                                   encoding="utf-8")
        (ns.tree / "src" / "targets_only.py").write_text("targets only\ntouched\n",
                                                         encoding="utf-8")
    elif cells == 4:  # the resolution takes the target's side whole
        (ns.tree / "src" / "module.py").write_text("value = 5\n", encoding="utf-8")
    fx._git(ns.tree, "add", "-A")
    fx._git(ns.tree, "commit", "-qm", "repair: resolved")


def test_local_four_repair_cells_keep_the_base_answers(tmp_path):
    """Behind each cell's repair the delivery answers ``merged`` as on the
    base, and the closing gate's ``--since`` result names the same list in
    all four cells (the read of ORCH-645's limit, played, not built)."""
    from tests.unit import gate_project

    for cells in (1, 2, 3, 4):
        ns = fx.deliverable(tmp_path / f"cell{cells}", story=f"S-9.0{cells}")
        _person_two_files(ns)
        first = _work(ns)
        assert first["state"] == "conflict", first["error"]
        _repair(ns, cells)
        fx.refresh(ns.root, ns.story)
        # the closing gate of the repair answers as on the base: the same
        # list, the repair's change among what the range holds
        _code, gate, _err = gate_project.run_gate(
            ns.root, "gate", "green", "--story", ns.story, "--run", ns.run,
            "--since", first["reviewed_sha"] or ns.head)
        assert gate.get("changed_files") == ["src/module.py", "src/targets_only.py"], gate
        out = _work(ns)
        assert out["ok"] is True
        assert out["state"] == "merged", out["error"]


# ------------------------------------- T1 (pr): the pull-request mode, merge-in ---


def _pr_world(tmp_path, monkeypatch, *, target_only_rel: str = "src/targets_only.py"):
    """The merge-form world of the landed ``test_conflict``, with one target's
    alone file besides the file both sides change."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    fx.commit_on_target(world.root, "src/module.py", "\nchanged on the target\n",
                        "target side")
    fx.commit_on_target(world.root, target_only_rel, "the target alone\n",
                        "the target alone adds")
    _git(world.root, "push", "-q", "up", "develop")
    _git(world.root, "update-ref", "refs/heads/develop",
         fx.base_of(world.root, world.story))
    # the story branch holds a merge commit: the rebase form is not tried
    first = _git(world.root, "-C", str(world.tree), "rev-parse", "HEAD").strip()
    subprocess.run(["git", "checkout", "-q", "--detach", first], cwd=world.tree,
                   check=True)
    _git(world.root, "-C", str(world.tree), "merge", "--no-ff", "-q", "-m", "a merge",
         fx.base_of(world.root, world.story))
    subprocess.run(["git", "checkout", "-q", f"story/{world.story}"], cwd=world.tree,
                   check=True)
    subprocess.run(["git", "reset", "-q", "--hard", first], cwd=world.tree, check=True)
    from vsdd.state.cycles import closure_update

    closure_update(world.root, world.cycle, "story", world.story,
                   lambda record: record.setdefault("delivery", {})
                   .update({"hand_commits": [
                       {"commit": "a" * 40, "author": "Te Ammate <t@example.com>"}]}))
    fp.red_by_patch(monkeypatch)
    control.set_checks(world.state_dir, {"1": [fp.one_check("pass")]})
    fx.refresh(world.root, world.story)
    return world


def test_pr_conflict_answer_names_what_the_merge_brought_in(tmp_path, monkeypatch):
    """The pull-request mode's conflict answer names the same work: the file
    to resolve is the story's alone, the clause carries the target's alone
    file and the commits, and ``pr`` and ``reviewed_sha`` travel with it."""
    world = _pr_world(tmp_path, monkeypatch)
    reviewed = str((fx.closure_of(world.root, world.story).get("verdict") or {})
                   .get("head", ""))

    out = fp.work(world.root, run=world.run)
    assert out["state"] == "conflict", out["error"]
    assert out["pr"] == fp.pull_link(1)
    assert out["reviewed_sha"] == reviewed
    assert out["changed_files"] == ["src/module.py", "src/targets_only.py"]
    commits = _named_commits(world.root, world.head, _fetched_head(world.root))
    _assert_brought_clause(out["detail"], RESOLVE_PREFIX, "src/module.py",
                           ["src/targets_only.py"], commits)
    # S4 D2: before the repair a second call is answered conflict again, the
    # same names against the same old
    second = fp.work(world.root, run=world.run)
    assert second["state"] == "conflict"
    assert second["detail"] == out["detail"]


def _fetched_head(root) -> str:
    """The merged-in head ``old``: the remote's head the delivery read, never
    the local branch (the local target lags the remote, D1)."""
    return _git(root, "rev-parse", "refs/remotes/up/develop").strip()


def test_pr_concluded_merge_calls_the_target_s_file_brought_in(tmp_path, monkeypatch):
    """The merge the tool concludes itself (world C): no story file stands in
    the merge, the detail says ``none``, and the clause names the target's
    file. Red on ``since``: the target's file was called the story's."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    fx.commit_on_target(world.root, "docs/target-note.md", "the target moved\n",
                        "target side")
    _git(world.root, "push", "-q", "up", "develop")
    _git(world.root, "update-ref", "refs/heads/develop",
         fx.base_of(world.root, world.story))
    from vsdd.state.cycles import closure_update

    closure_update(world.root, world.cycle, "story", world.story,
                   lambda record: record.setdefault("delivery", {})
                   .update({"hand_commits": [
                       {"commit": "a" * 40, "author": "Te Ammate <t@example.com>"}]}))
    fp.red_by_patch(monkeypatch)
    control.set_checks(world.state_dir, {"1": [fp.one_check("pass")]})
    control.pin_next(world.state_dir, "conflicting")

    out = fp.work(world.root, run=world.run)
    assert out["state"] == "conflict", out["error"]
    assert out["changed_files"] == ["docs/target-note.md"]
    commits = _named_commits(world.root, world.head, _fetched_head(world.root))
    _assert_brought_clause(out["detail"], CONCLUDED_PREFIX, "none",
                           ["docs/target-note.md"], commits)
    # the landed assertion's words keep holding: pr mode names no integration
    # branch, and nothing asks a person to resolve a file that needs nothing
    assert "resolve these files" not in out["detail"]
    assert "integration branch" not in out["detail"]


def test_pr_without_the_local_target_branch_names_the_same_work(tmp_path, monkeypatch):
    """The pull-request mode with the local target branch taken away behind
    the push (D1): the first conflict answer and the answer given again while
    the merge waits name the same work as with the branch — the merge base
    the mode took by commit id travels with each call."""
    world = _pr_world(tmp_path, monkeypatch)
    _git(world.root, "update-ref", "-d", "refs/heads/develop")
    reviewed = str((fx.closure_of(world.root, world.story).get("verdict") or {})
                   .get("head", ""))

    out = fp.work(world.root, run=world.run)
    assert out["state"] == "conflict", out["error"]
    assert out["pr"] == fp.pull_link(1)
    assert out["reviewed_sha"] == reviewed
    assert out["changed_files"] == ["src/module.py", "src/targets_only.py"]
    commits = _named_commits(world.root, world.head, _fetched_head(world.root))
    _assert_brought_clause(out["detail"], RESOLVE_PREFIX, "src/module.py",
                           ["src/targets_only.py"], commits)
    # S4 D2: the answer given again while the merge waits says the same
    second = fp.work(world.root, run=world.run)
    assert second["state"] == "conflict"
    assert second["detail"] == out["detail"]


def test_pr_concluded_merge_without_the_local_target_branch_names_the_same_work(
        tmp_path, monkeypatch):
    """The merge the tool concludes itself (world C) with the local target
    branch taken away behind the push: the concluded answer names the same
    work as with the branch."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    fx.commit_on_target(world.root, "docs/target-note.md", "the target moved\n",
                        "target side")
    _git(world.root, "push", "-q", "up", "develop")
    _git(world.root, "update-ref", "refs/heads/develop",
         fx.base_of(world.root, world.story))
    from vsdd.state.cycles import closure_update

    closure_update(world.root, world.cycle, "story", world.story,
                   lambda record: record.setdefault("delivery", {})
                   .update({"hand_commits": [
                       {"commit": "a" * 40, "author": "Te Ammate <t@example.com>"}]}))
    fp.red_by_patch(monkeypatch)
    control.set_checks(world.state_dir, {"1": [fp.one_check("pass")]})
    control.pin_next(world.state_dir, "conflicting")
    _git(world.root, "update-ref", "-d", "refs/heads/develop")

    out = fp.work(world.root, run=world.run)
    assert out["state"] == "conflict", out["error"]
    assert out["changed_files"] == ["docs/target-note.md"]
    commits = _named_commits(world.root, world.head, _fetched_head(world.root))
    _assert_brought_clause(out["detail"], CONCLUDED_PREFIX, "none",
                           ["docs/target-note.md"], commits)
    assert "resolve these files" not in out["detail"]


# -------------------------------------------------------- T3: the dispatcher ---


def test_the_command_itself_answers_with_the_names(tmp_path):
    """The command the repair's builder runs, through the dispatcher: exit 0
    and the same answer the work function gave."""
    from tests.unit import gate_project

    ns = fx.deliverable(tmp_path)
    _person_two_files(ns)
    _code, out, _err = gate_project.run_gate(ns.root, "story", "deliver",
                                             "--story", STORY, "--run", ns.run)
    assert _code == 0, out
    assert out["state"] == "conflict"
    assert out["changed_files"] == ["src/module.py", "src/targets_only.py"]
    assert out["detail"].startswith(RESOLVE_PREFIX + "src/module.py;")
    assert CONST in out["detail"]


# --------------------------------------------------------- T4: the read head ---


def test_a_commit_behind_the_read_is_named_nowhere(tmp_path, monkeypatch):
    """The names are read against ``old``, the head the delivery read — a
    person's commit landing behind the read is named nowhere (green on both
    trees; the landed test holds its ``changed_files`` half)."""
    from vsdd.delivery import local

    ns = fx.deliverable(tmp_path)
    fx.commit_on_target(ns.root, "src/module.py", "value = 5\n",
                        "conflicting person commit")
    landed = {"done": False}
    real_merge_in = local.merge_in

    def sneaky(ctx, tree, old, story, title):
        if not landed["done"]:
            landed["done"] = True
            late = fx.commit_on_target(ns.root, "docs/late.md", "late\n",
                                       "a late person commit")
            landed["id"] = late[:12]
        return real_merge_in(ctx, tree, old, story, title)

    monkeypatch.setattr(local, "merge_in", sneaky)
    out = _work(ns)
    assert out["state"] == "conflict", out["error"]
    assert "docs/late.md" not in out["detail"]
    assert landed["id"] not in out["detail"]


# -------------------------------------------------- T5: the bound of the names ---


def test_the_lists_are_cut_at_twenty_files_and_ten_commits(tmp_path):
    """21 brought-in files name 20 and `` and 1 more``; 11 merged-in commits
    name 10 and `` and 1 more`` (the bound of W6, through the delivery's own
    work function in the landed local world)."""
    ns = fx.deliverable(tmp_path)
    # eleven commits on the target, twenty-one target's alone files in all;
    # the last commit carries the file both sides change, so the merge conflicts
    for ordinal in range(10):
        path = ns.root / f"src/only_{ordinal:02}.py"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("theirs\n", encoding="utf-8")
    fx.commit_on_target(ns.root, "src/only_10.py", "theirs\n", "target commit 1")
    for ordinal in range(11, 20):
        fx.commit_on_target(ns.root, f"src/only_{ordinal:02}.py", "theirs\n",
                            f"target commit {ordinal}")
    module = ns.root / "src" / "module.py"
    module.write_text(module.read_text(encoding="utf-8") + "value = 5\n", encoding="utf-8")
    fx.commit_on_target(ns.root, "src/only_20.py", "theirs\n", "target commit 20")

    out = _work(ns)
    assert out["state"] == "conflict", out["error"]
    commits = _named_commits(ns.root, ns.head, _target_head(ns.root))
    assert len(commits) == 11
    clause = out["detail"][out["detail"].index(CONST):]
    files_part = clause[:clause.index("; commits merged in")]
    commits_part = clause[clause.index("; commits merged in")
                          + len("; commits merged in, newest first: "):]
    # twenty-one brought-in files: twenty named and one more told by its count
    for ordinal in range(20):
        assert f"src/only_{ordinal:02}.py" in files_part, (ordinal, files_part)
    assert "src/only_20.py" not in files_part
    assert files_part.endswith(" and 1 more")
    # eleven merged-in commits: ten named and one more told by its count
    assert ", ".join(commits[:10]) in commits_part
    assert commits[10][:12] not in commits_part
    assert commits_part.endswith(" and 1 more")


def test_a_long_subject_is_cut_and_folded_in_the_clause(tmp_path):
    """The clause cuts a commit's subject at sixty characters and folds every
    unprintable character to a blank, through the delivery's own work
    function in the landed local world: the merged-in commit is named by
    twelve characters of its id and the first sixty characters of its subject
    with the tab folded to a blank — never the sixty-first character on, and
    no tab."""
    ns = fx.deliverable(tmp_path)
    fx.commit_on_target(ns.root, "src/module.py", "value = 5\n",
                        "conflicting person commit")
    long_subject = ("a subject longer than sixty characters\twith a tab among "
                    "its first sixty and a tail that lies beyond the cut")
    old = fx.commit_on_target(ns.root, "src/targets_only.py", "targets only\n",
                              long_subject)
    idents = _git(ns.root, "log", "--format=%H", f"{ns.head}..{old}").split()

    out = _work(ns)
    assert out["ok"] is True
    assert out["state"] == "conflict"
    assert out["reviewed_sha"] == ns.head
    assert out["changed_files"] == ["src/module.py", "src/targets_only.py"]
    folded = "a subject longer than sixty characters with a tab among its "
    _assert_brought_clause(
        out["detail"], RESOLVE_PREFIX, "src/module.py", ["src/targets_only.py"],
        [f"{idents[0][:12]} ({folded})",
         f"{idents[1][:12]} (conflicting person commit)"])
    # neither the tail behind the sixtieth character nor a tab stands in the answer
    assert "first sixty" not in out["detail"]
    assert "beyond the cut" not in out["detail"]
    assert "\t" not in out["detail"]


def _target_head(root) -> str:
    return _git(root, "rev-parse", "refs/heads/develop").strip()


def test_the_local_modes_concluded_merge_names_what_the_merge_brought_in(tmp_path):
    """The local mode's concluded branch — the merge-in is clean and the merge
    commit stands: computed with the tree's own functions, no landed builder
    lays it. In the landed world of
    tests/unit/test_delivery_local.py::test_refused_merge_in_commit_is_aborted
    without its hook, ``deliver._conflict_from_merge`` is called itself with
    what the work function hands it, each part made by the tree's own
    function (``fx.job_context``, ``checks.admission``,
    ``checks.review_state``, ``worktrees.set_integration``,
    ``deliver._title``)."""
    from vsdd.delivery import checks, deliver
    from vsdd.state import worktrees

    ns = fx.deliverable(tmp_path)
    old = fx.commit_on_target(ns.root, "person.md", "hello\n", "a person's commit")
    ctx = fx.job_context(ns.root, STORY, ns.run)
    spec, refusal = checks.admission(ns.root, ns.run, STORY)
    assert refusal is None
    review = checks.review_state(ns.root, STORY, spec)
    integration = worktrees.set_integration(ns.root, old)
    title = deliver._title(ns.root, STORY)

    out = deliver._conflict_from_merge(ctx, ns.root, STORY, spec, review,
                                       integration, old, title)
    assert out["ok"] is True
    assert out["state"] == "conflict"
    assert out["changed_files"] == ["person.md"]
    commits = _named_commits(ns.root, ns.head, old)
    assert out["detail"] == (
        "the integration branch's head was merged in and committed"
        "; the story's files in the merge: none"
        "; " + CONST + ": files changed only on the branch merged in, with nothing to "
        "resolve in them: person.md"
        "; commits merged in, newest first: " + commits[0])


def test_a_merge_base_git_cannot_say_names_nothing(tmp_path):
    """A merge base git cannot say, in the local mode's way (a ``target``
    that names a branch git does not hold) and in the pull-request mode's
    way (a ``merge_base`` handed in that git cannot read): nothing is named
    and the detail is the base's — computed with the tree's own functions,
    no landed builder lays this cell."""
    from vsdd.delivery import deliver

    ns = fx.deliverable(tmp_path)
    fx.commit_on_target(ns.root, "src/module.py", "value = 5\n",
                        "conflicting person commit")
    spec = {"head": ns.head, "target": "develop", "worktree": str(ns.tree)}
    old = fx.target_head(ns.root)
    files = ["src/module.py", "src/targets_only.py"]
    # the local mode's way: the target names a branch git does not hold
    local_way = dict(spec, target="no-such-branch")
    detail = deliver.bring_detail(ns.root, local_way, old, files, RESOLVE_PREFIX)
    assert detail == RESOLVE_PREFIX + ", ".join(files)
    assert CONST not in detail
    assert deliver.brought_names(ns.root, local_way, old) == ([], [])
    # the pull-request mode's way: a merge base handed in that git cannot read
    detail = deliver.bring_detail(ns.root, spec, old, files, RESOLVE_PREFIX,
                                  merge_base="f" * 40)
    assert detail == RESOLVE_PREFIX + ", ".join(files)
    assert CONST not in detail
    assert deliver.brought_names(ns.root, spec, old, merge_base="f" * 40) == ([], [])


def test_a_merged_in_head_git_cannot_read_names_nothing(tmp_path):
    """A merged-in head git cannot read (an ``old`` whose ranges and log
    fail): nothing is named and the detail is the base's — computed with the
    tree's own functions, no landed builder lays this cell."""
    from vsdd.delivery import deliver

    ns = fx.deliverable(tmp_path)
    fx.commit_on_target(ns.root, "src/module.py", "value = 5\n",
                        "conflicting person commit")
    spec = {"head": ns.head, "target": "develop", "worktree": str(ns.tree)}
    prefix = RESOLVE_PREFIX
    files = ["src/module.py", "src/targets_only.py"]
    # a head git cannot speak of: both ranges and the log fail, nothing is named
    unspeakable = "f" * 40
    detail = deliver.bring_detail(ns.root, spec, unspeakable, files, prefix)
    assert detail == prefix + ", ".join(files)
    assert CONST not in detail
    files_alone, commits_alone = deliver.brought_names(ns.root, spec, unspeakable)
    assert files_alone == [] and commits_alone == []


def test_where_the_read_of_the_commits_raises_nothing_is_named(tmp_path, monkeypatch):
    """Where git cannot read the range of the commits, nothing is named and
    the detail is the base's: computed with the tree's own functions, no
    landed builder lays this world; the one read stands in —
    ``state/gitrun.py::git`` raises its own GitError for ``log`` alone and
    hands every other call on to git (monkeypatch)."""
    from vsdd.delivery import deliver
    from vsdd.state import gitrun

    ns = fx.deliverable(tmp_path)
    fx.commit_on_target(ns.root, "src/module.py", "value = 5\n",
                        "conflicting person commit")
    old = fx.commit_on_target(ns.root, "src/targets_only.py", "targets only\n",
                              "the target alone adds")
    spec = {"head": ns.head, "target": "develop", "worktree": str(ns.tree)}
    real = gitrun.git

    def stand_in(cwd, *args, **kw):
        if args and args[0] == "log":
            raise gitrun.GitError("the read of the range stands in as raising",
                                  128, "fatal: stand-in")
        return real(cwd, *args, **kw)

    monkeypatch.setattr(gitrun, "git", stand_in)
    assert deliver.brought_names(ns.root, spec, old) == ([], [])
    detail = deliver.bring_detail(ns.root, spec, old,
                                  ["src/module.py", "src/targets_only.py"],
                                  RESOLVE_PREFIX)
    assert detail == RESOLVE_PREFIX + "src/module.py, src/targets_only.py"
    assert CONST not in detail


def test_a_repository_of_the_longer_ids_names_its_commits(tmp_path, monkeypatch):
    """A commit id of a repository of the longer ids is named: the id is
    taken by the tree's own pattern (:data:`state/digests.py::COMMIT_ID_RE`)
    and not by its length — computed with the tree's own functions; no landed
    builder lays a repository of the longer ids, the cell is computed, not
    laid; the same one read stands in, answering one line whose id holds 64
    characters (monkeypatch)."""
    from vsdd.delivery import deliver
    from vsdd.state import gitrun

    ns = fx.deliverable(tmp_path)
    fx.commit_on_target(ns.root, "src/module.py", "value = 5\n",
                        "conflicting person commit")
    old = fx.commit_on_target(ns.root, "src/targets_only.py", "targets only\n",
                              "the target alone adds")
    spec = {"head": ns.head, "target": "develop", "worktree": str(ns.tree)}
    real = gitrun.git

    def stand_in(cwd, *args, **kw):
        if args and args[0] == "log":
            return "ab" * 32 + "\x1fa commit of a repository of the longer ids"
        return real(cwd, *args, **kw)

    monkeypatch.setattr(gitrun, "git", stand_in)
    assert deliver.brought_names(ns.root, spec, old) == (
        ["src/targets_only.py"],
        ["abababababab (a commit of a repository of the longer ids)"])
    detail = deliver.bring_detail(ns.root, spec, old,
                                  ["src/module.py", "src/targets_only.py"],
                                  RESOLVE_PREFIX)
    _assert_brought_clause(
        detail, RESOLVE_PREFIX, "src/module.py", ["src/targets_only.py"],
        ["abababababab (a commit of a repository of the longer ids)"])


# --------------------------- T6 to T8: the script, through its own harness ---


DRIVER_MJS = """\
import { pathToFileURL } from 'node:url'
const NEXT = '__TREE__'
const spec = JSON.parse(process.argv[2])
const s = await import(pathToFileURL(NEXT + '/tests/workflows/story_scenario.mjs').href)
const scenario = { ...s.SCENARIOS[spec.name], deliveries: [...(s.SCENARIOS[spec.name].deliveries || [])] }
if (spec.detail !== undefined && spec.detail !== null) {
  scenario.deliveries[0] = { ...scenario.deliveries[0], detail: spec.detail }
}
if (spec.findings) scenario.findings = spec.findings
const run = await s.runStory(scenario)
const calls = (run.calls || []).map((c) => ({
  label: c.label,
  step: (c.label.split(' · ')[1] || c.label).trim(),
  agent: c.agentType, prompt: c.prompt || '',
}))
process.stdout.write(JSON.stringify({
  status: run.result.status,
  deferred: run.result.deferred || [],
  names: calls.map((c) => c.step),
  calls,
}) + '\\n')
"""


def _play(tmp_path, spec: dict) -> dict:
    node = shutil.which("node")
    if not node:
        raise AssertionError("node is not on PATH; the scenario harness cannot run")
    script = tmp_path / "orch645_play.mjs"
    script.write_text(DRIVER_MJS.replace("__TREE__", str(NEXT)), encoding="utf-8")
    proc = subprocess.run([node, str(script), json.dumps(spec)], cwd=NEXT,
                          capture_output=True, text=True, timeout=120,
                          stdin=subprocess.DEVNULL,
                          env={**os.environ, "HOME": str(tmp_path)})
    assert proc.returncode == 0, f"the node harness failed:\n{proc.stdout}\n{proc.stderr}"
    return json.loads(proc.stdout.strip().split("\n")[-1])


_SCENARIO_DETAIL = (
    "the merge is in progress in .worktrees/S-1.01: resolve these files, then run "
    "the story again: tally/merge.py"
    "; " + CONST + ": files changed only on the branch merged in, with nothing to "
    "resolve in them: tally/reached.py"
    "; commits merged in, newest first: abba1234ef01 (a target side change), "
    "cafe1234ef02 (the other story delivered)"
)
_SENTENCE_HEAD = (" The delivery's conflict answer said: " + _SCENARIO_DETAIL[
    _SCENARIO_DETAIL.index(CONST):] + ".")


def test_the_loop_behind_a_conflicts_repair_carries_the_sentence(tmp_path):
    """T6, T8: with the delivery command's own words in the double's detail,
    the loop-2 review task and fix task carry the ruling's sentence with the
    named file and commits, the base's range and items standing behind it; a
    canned loop-2 finding on the story's own file with scope ``unit`` runs
    the story's fixer. No first-loop task carries the sentence."""
    play = _play(tmp_path, {"name": "conflictRepaired", "detail": _SCENARIO_DETAIL})
    assert play["status"] == "done"
    reviews = [c for c in play["calls"] if c["step"].startswith("review-adversary-l2")]
    assert reviews, play["names"]
    for review in reviews:
        for bit in (_SENTENCE_HEAD,
                    " That work is other stories' delivered and reviewed work, brought in "
                    "from the integration branch, and it is not under review here: a defect "
                    "seen in it is a finding of scope \"integration\", never a blocking "
                    "finding of this story, and no fixer changes it. A change this story's "
                    "repair itself made in a file named there stays under review.",
                    "Tree root: /proj/.wt/S-1.01"):
            assert bit in review["prompt"], f"{review['label']}: {bit}"
    # the base's patch, range and items stand behind the sentence, pass 1
    first_review = [c for c in reviews if c["step"].startswith("review-adversary-l2-p1")]
    assert first_review, play["names"]
    for bit in ("Review the diff patch patch-h2-h3 (range h2...h3)",
                "Account for each of: tally/merge.py"):
        assert bit in first_review[0]["prompt"], bit
    fix = [c for c in play["calls"] if c["step"].startswith("fix-implementer-l2")]
    assert fix, play["names"]
    for one in fix:
        assert _SENTENCE_HEAD in one["prompt"], one["label"]
        assert 'Fix each blocking finding' in one["prompt"]
    # the sentence rides the loop behind the repair only
    for one in play["calls"]:
        if "-l1-" in one["step"]:
            assert SENTENCE_NEEDLE not in one["prompt"], one["label"]
    # the repair's own task carries the detail whole (the builder reads the clause there)
    repair = [c for c in play["calls"] if c["step"].startswith("repair-")]
    assert repair and _SCENARIO_DETAIL in repair[0]["prompt"]


def test_the_arbitration_task_carries_the_sentence(tmp_path):
    """T6's arbitration cell: a finding held to the cap lays the loop's
    dispute with the harness's own fields (the landed repairLoopAtCap shape);
    the arbiter is told the same sentence."""
    play = _play(tmp_path, {"name": "repairLoopAtCap", "detail": _SCENARIO_DETAIL})
    assert play["status"] == "blocked"
    arbitrate = [c for c in play["calls"] if c["step"].startswith("arbitrate-")]
    assert arbitrate, play["names"]
    for one in arbitrate:
        assert _SENTENCE_HEAD in one["prompt"], one["label"]
        assert "Rule on each finding" in one["prompt"]


def test_an_integration_scope_finding_of_the_named_work_is_deferred(tmp_path):
    """T8's other side: a canned loop-2 finding on a named file with scope
    ``integration`` does not run the story's fixer — the run defers it, as
    the base's arithmetic defers it (the script changes no finding)."""
    finding = {
        "key": "code:int1", "title": "in the named work", "severity": "high",
        "category": "code", "scope": "integration", "owner": "implementer",
        "location": {"path": "tally/reached.py", "line_start": 1, "line_end": 2},
        "spec_ref": "BC-1.01.001", "repro": "read it", "observed": "wrong",
        "expected": "right",
    }
    play = _play(tmp_path, {"name": "conflictRepaired", "detail": _SCENARIO_DETAIL,
                            "findings": {"review-adversary-l2-p1": [finding]}})
    assert play["status"] == "done"
    assert [c["label"] for c in play["calls"] if c["step"].startswith("fix-implementer-l2")] == []
    keys = [one.get("key") for one in play["deferred"]]
    assert "code:int1" in keys, play["deferred"]


def test_loops_other_than_a_conflicts_repair_carry_no_sentence(tmp_path):
    """T7, green on both trees: a ``ci_failed`` repair whose detail holds the
    same words is tasked as on the base; so are a ``review_stale`` round and
    the landed conflictRepaired, whose double names nothing."""
    ci_failed = _play(tmp_path, {"name": "laterLoopSince", "detail": _SCENARIO_DETAIL})
    assert ci_failed["status"] == "done"
    assert any(c["step"].startswith("review-adversary-l2") for c in ci_failed["calls"])
    for one in ci_failed["calls"]:
        assert SENTENCE_NEEDLE not in one["prompt"], one["label"]
    stale = _play(tmp_path, {"name": "staleReview"})
    for one in stale["calls"]:
        assert SENTENCE_NEEDLE not in one["prompt"], one["label"]
    landed = _play(tmp_path, {"name": "conflictRepaired"})
    for one in landed["calls"]:
        assert SENTENCE_NEEDLE not in one["prompt"], one["label"]


# ------------------------------------------------ T9 and T10: the words' homes ---


def test_the_constants_hold_the_same_words():
    """T9: the tool's constant and the script's constant hold the same words."""
    from vsdd.delivery import deliver

    story_js = (NEXT / "plugins" / "vsdd-factory" / "workflows" / "story.js").read_text(
        encoding="utf-8")
    found = re.search(r'const MERGE_BRINGS_IN = "([^"\n]+)"', story_js)
    assert found, "the script's constant is not there"
    assert deliver.MERGE_BRINGS_IN == found.group(1) == CONST


def test_each_method_holds_its_sentence():
    """T10: the two methods say it, one sentence each, in words of their own."""
    review_md = (NEXT / "plugins" / "vsdd-factory" / "methods" / "review-story-diff.md").read_text(
        encoding="utf-8")
    assert ("Where the task says the delivery's conflict answer named work the merge brought "
            "in, that work is not under review; an item to account for that is a file named "
            "there ends `not_checkable` with that reason unless the repair changed it; a "
            "defect seen in the named work is a finding of scope `integration`, never a "
            "blocking finding of this story; a change the repair itself made in a named file "
            "is reviewed as the story's own.") in review_md
    fix_md = (NEXT / "plugins" / "vsdd-factory" / "methods" / "fix-findings.md").read_text(
        encoding="utf-8")
    assert ("Where the task says the delivery's conflict answer named the work the merge "
            "brought in, the fixer changes none of it; a finding on it is `disputed` with "
            "that sentence in `note`; what the fixer's own repair changed in a named file "
            "stays its own to fix") in fix_md
