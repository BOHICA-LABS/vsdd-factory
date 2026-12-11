"""The merge-guard rule in process (plan rules.md section 7): one test per
row of plan 3.3's table, the push and ref-move forms, the callers, and the
opaque segments."""

from __future__ import annotations

import os
import shlex
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.hooks import rule_projects
from tests.hooks.runner_helpers import run_hook
from tests.hooks.test_runner import base_env
from vsdd.hooks.model import RuleEntry

ROW = RuleEntry(
    id="merge-guard",
    on=(("PreToolUse", ("Bash",)),),
    kind="gate",
    fail="closed",
    summary="fixture row for the merge-guard tests",
)

IMPLEMENTER = "vsdd-factory:implementer"


def call(root, command: str, *, agent_type: str = IMPLEMENTER, cwd=None, home=None):
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "session_id": "sess-rules",
        "agent_type": agent_type,
        "cwd": str(cwd if cwd is not None else root),
        "tool_input": {"command": command},
    }
    env = base_env(root)
    if home:
        env["HOME"] = str(home)
    code, _out, err = run_hook(payload, "gate", entries=(ROW,), env=env)
    return code, err


def whole_registry(root, command: str, *, agent_type: str = IMPLEMENTER, cwd=None):
    """The same call through the whole registry — the real hook entry, whose
    hooks are inert (0) unless the finder of the project answers."""
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "session_id": "sess-rules",
        "agent_type": agent_type,
        "cwd": str(cwd if cwd is not None else root),
        "tool_input": {"command": command},
    }
    code, _out, err = run_hook(payload, "gate", env=base_env(root))
    return code, err


def test_case_table(tmp_path):
    p = rule_projects.story_project(tmp_path)
    # One row per line of plan 3.3's table, judged in the main checkout,
    # which sits on the integration branch.
    blocked = [
        "gh pr merge 12 --squash",                       # direct_merge
        "git merge origin/develop",                      # integrate_on_guarded
        "git rebase -i HEAD~3",                          # integrate_on_guarded
        "git cherry-pick abc123",                        # integrate_on_guarded
        "git revert HEAD",                               # integrate_on_guarded
        "git am patches.mbox",                           # integrate_on_guarded
        "git commit --allow-empty -m x",                 # commit_on_guarded
        "git commit --amend --no-edit",                  # commit_on_guarded
        "git reset --hard",                              # commit_on_guarded
        "git push origin develop",                       # push_to_guarded
        "git update-ref refs/heads/develop abc",         # moves_guarded_branch
        "git branch -f develop abc",                     # moves_guarded_branch
        "git switch -C develop",                         # moves_guarded_branch
        "git checkout -B develop",                       # moves_guarded_branch
        "git fetch . story/x:develop",                   # moves_guarded_branch
    ]
    for command in blocked:
        code, err = call(p.root, command)
        assert code == 10, (command, err)
    # And the passing controls.
    for command in ("git status", "git log --oneline -3"):
        code, err = call(p.root, command)
        assert code == 0, (command, err)

    # The spec's pair: a commit inside the story worktree passes while the
    # main checkout sits on develop, where a bare commit is blocked.
    code, err = call(p.root, "git commit --allow-empty -m x", cwd=p.worktree)
    assert code == 0, err
    code, err = call(p.root, "git commit --allow-empty -m x")
    assert code == 10, err


def test_a_pointer_git_follows_is_inside_the_project(tmp_path):
    """The finder of the project reads at least what git reads: in a worktree
    outside the project, on the guarded branch, every pointer git follows —
    git's own, a carriage return, no final newline, a doubled final newline,
    two carriage returns, git's own relative form and its carriage return —
    is inside the project, answered by ``find_project_root`` as exactly
    p.root, the root the test hands the hook, and the hook answers 10 for a
    commit
    there, as at the base 600b9ae3, never 0, 'in no factory project' (the
    findings fix-git-forms-r2-C2-1, fix-git-forms-C2-4). Breaks:
    ``_worktree_main`` routed through the strict pointer half again (the
    mark's own text), under which the finder answers ``None`` for the five
    forms git follows beyond its own; the relative join cut, under which the
    two relative rows answer a path that is no project root; the
    normalisation cut, under which those rows answer with ``..`` standing in
    them; the unreadable pointer's OSError raised, under which the mode 000
    row raises instead of answering ``None``."""
    from vsdd import project

    p = rule_projects.story_project(tmp_path)
    outside = tmp_path / "outside-wt"
    done = subprocess.run(
        ["git", "worktree", "add", "--force", str(outside), "develop"],
        cwd=str(p.root), capture_output=True, text=True, timeout=120,
    )
    assert done.returncode == 0, done.stderr
    admin = subprocess.run(
        ["git", "-C", str(outside), "rev-parse", "--git-dir"],
        capture_output=True, text=True, timeout=60,
    )
    assert admin.returncode == 0, admin.stderr
    target = admin.stdout.strip().encode()
    pointer = outside / ".git"
    relative = os.path.relpath(target.decode(), str(outside)).encode()
    forms = (
        ("git's own", b"gitdir: " + target + b"\n"),
        ("a carriage return", b"gitdir: " + target + b"\r\n"),
        ("no final newline", b"gitdir: " + target),
        ("a doubled final newline", b"gitdir: " + target + b"\n\n"),
        ("two carriage returns", b"gitdir: " + target + b"\r\r\n"),
        ("git's own relative", b"gitdir: " + relative + b"\n"),
        ("relative with a carriage return", b"gitdir: " + relative + b"\r\n"),
    )
    for name, data in forms:
        pointer.write_bytes(data)
        asked = subprocess.run(
            ["git", "-C", str(outside), "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True, text=True, timeout=60,
        )
        assert asked.stdout.strip() == "develop", (name, asked.stdout, asked.stderr)
        before = subprocess.run(
            ["git", "-C", str(outside), "rev-parse", "develop"],
            capture_output=True, text=True, timeout=60,
        ).stdout
        real = subprocess.run(
            ["git", "-C", str(outside), "commit", "--allow-empty", "-m", "probe"],
            capture_output=True, text=True, timeout=60,
        )
        assert real.returncode == 0, (name, real.stderr)
        after = subprocess.run(
            ["git", "-C", str(outside), "rev-parse", "develop"],
            capture_output=True, text=True, timeout=60,
        ).stdout
        assert before != after, name  # a real commit would move the branch
        # Exactly the root, resolved spellings aside: the relative rows put
        # '..' on the walked path, and only the normalisation takes it off.
        assert project.find_project_root(outside, home=p.root) == p.root, name
        code, err = call(p.root, "git commit --allow-empty -m x", cwd=outside)
        assert code == 10, (name, err)
        every, err = whole_registry(p.root, "git commit --allow-empty -m x",
                                    cwd=outside)
        assert every == 10, (name, err)
    # An unreadable pointer (mode 000; skipped as root): the finder answers
    # None over the place's own OSError, and never raises.
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        pytest.skip("root reads a file of mode 000")
    pointer.write_bytes(forms[0][1])
    mode = pointer.stat().st_mode
    pointer.chmod(0o000)
    try:
        assert project.find_project_root(outside, home=p.root) is None
    finally:
        pointer.chmod(mode)


def test_push_forms(tmp_path):
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git push origin develop",
        "git push origin HEAD:develop",
        "git push origin HEAD",
        "git push origin +topic:develop",
        "git push origin :develop",
        "git push origin refs/heads/develop",
        "git push",
        "git push origin",
        "git push --all",
        "git push --mirror",
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
    for command in (
        "git push origin topic",
        "git push origin topic:refs/heads/topic",
        "git push origin HEAD:story/S-9.01",
    ):
        code, err = call(p.root, command)
        assert code == 0, (command, err)


def test_ref_moves(tmp_path):
    p = rule_projects.story_project(tmp_path)
    blocked = (
        "git update-ref refs/heads/develop abc",
        "git symbolic-ref refs/heads/develop refs/heads/other",
        "git branch -f develop abc",
        "git branch --force develop abc",
        "git branch -d develop",
        "git branch -m elsewhere",       # renames the current branch
        "git switch -C develop",
        "git checkout -B develop",
        "git fetch . topic:develop",
        "git pull . topic:develop",
    )
    for command in blocked:
        code, err = call(p.root, command)
        assert code == 10, (command, err)
    passing = (
        "git update-ref refs/heads/topic abc",
        "git branch -d topic",
        "git branch -m topic other",
        "git switch -c fresh",
        "git switch develop",
        "git checkout -B topic",
        "git checkout develop",           # plain checkout moves worktrees, not branches
        "git fetch origin",
        "git pull",                        # a bare pull moves nothing (D6)
        "git fetch . topic:story/S-9.01",
    )
    for command in passing:
        code, err = call(p.root, command)
        assert code == 0, (command, err)


def test_reset_forms(tmp_path):
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git reset --hard",
        "git reset HEAD --hard",       # the mode flag after the revision (S4R-rules-22)
        "git reset --soft HEAD~1",
        "git reset 0f11e2a",
        "git reset --mixed 0f11e2a -- src/x",
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
    for command in (
        "git reset",
        "git reset HEAD",
        "git reset HEAD -- src/x",
        "git reset -- src/x",
    ):
        code, err = call(p.root, command)
        assert code == 0, (command, err)


def test_rebase_control_options_judged_on_the_rebase_state(tmp_path):
    """A rebase under way is continued, aborted or skipped on the branch it
    rewrites, the one the rebase state of the git directory the place belongs
    to names (the finding WR-rules-order-C2-2): from a place below the
    worktree root the walk up reads the worktree's git directory, as git
    resolves it. While a guarded branch is checked out at the place the
    control options block, whatever the state names — the commits a continued
    rebase still has to pick land on the attached HEAD, on disk or threaded
    by an earlier segment of the command (the finding
    widen-rules-order-r3-C1-1). A real stopped rebase leaves HEAD detached,
    which reads as a commit, so its own control options pass. The fixture's
    own git state is real — no rebase state sits in a fresh story worktree
    (the finding widen-rules-order-r3-C1-2); the state this test judges is
    planted here, naming the story branch (the finding
    widen-rules-order-r3-C2-1). Breaks: the control options left out of the
    verb's option table (the passing rows turn ``opaque_git``); the walk up to
    the worktree's git directory dropped (the ``src`` rows block); the
    checked-out branch's test dropped from the control branch, its thread
    included (the root rows and the thread rows pass); the plant moved back
    into ``story_project`` (the fresh-state rows block); the plant given the
    story id alone (the planted head-name names a branch that is not there,
    and the ``symbolic-ref`` row fails); the working tree's own
    ``rebase-merge`` read again for a working directory — the root's planted
    file taken for the state, so the ``continue`` at the root and below it
    passes (the finding widen-rules-order-r4-C1-1); the named-git-directory
    row put back under the relative block's skip, where a git that writes
    absolute gitdir lines never reaches it (the finding
    widen-rules-order-r4-C1-2). An invalid ``.git`` directory planted at
    ``src`` is walked past — the row reads the root's real state and the
    ``continue`` at ``src`` blocks (the finding widen-rules-order-r4-C2-1) —
    and the helper plants the relative layout through the one resolver, where
    the raw ``gitdir:`` string would land the state outside the tree (the
    finding widen-rules-order-r4-C2-2)."""
    p = rule_projects.story_project(tmp_path)
    gitdir = (p.worktree / ".git").read_text(
        encoding="utf-8").strip()[len("gitdir:"):].strip()
    # a fresh fixture's worktree git state is real: no rebase state sits in
    # it, and git itself names no rebase
    assert not (Path(gitdir) / "rebase-merge").exists()
    fresh = subprocess.run(["git", "-C", str(p.worktree), "status"],
                           capture_output=True, text=True)
    assert "rebasing" not in fresh.stdout, fresh.stdout
    # a real stopped rebase: both sides change src/module.py after the branch
    # point, so the rebase of the story branch onto develop stops in a
    # conflict, and real git writes the state the hook reads
    module = p.worktree / "src" / "module.py"
    module.write_text("value = 2\n", encoding="utf-8")
    env = dict(os.environ)
    env.update({"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
                "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"})
    subprocess.run(["git", "-C", str(p.worktree), "commit", "-aqm",
                    "advance the story"], check=True, capture_output=True,
                   env=env)
    (p.root / "src" / "module.py").write_text("value = 3\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(p.root), "commit", "-aqm",
                    "diverge develop"], check=True, capture_output=True,
                   env=env)
    stopped = subprocess.run(["git", "-C", str(p.worktree), "rebase", "develop"],
                             capture_output=True, text=True, env=env)
    real_state = Path(gitdir) / "rebase-merge" / "head-name"
    assert real_state.read_text(
        encoding="utf-8").strip() == "refs/heads/story/S-9.01", stopped.stderr
    # HEAD detached: the control options pass on the branch the real state
    # names
    for command in ("git rebase --continue", "git rebase --skip"):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err, stopped.stderr)
    subprocess.run(["git", "-C", str(p.worktree), "rebase", "--abort"],
                   check=True, capture_output=True, env=env)
    assert not real_state.exists()
    # the planted state names the story branch, the branch checked out here:
    # the head-name is what the worktree's HEAD names
    rule_projects.plant_rebase_state(p.worktree, f"story/{p.story}")
    symref = subprocess.run(["git", "-C", str(p.worktree), "symbolic-ref",
                             "HEAD"], capture_output=True, text=True)
    assert symref.stdout.strip() == f"refs/heads/story/{p.story}", symref.stdout
    assert (Path(gitdir) / "rebase-merge" / "head-name").read_text(
        encoding="utf-8").strip() == symref.stdout.strip()
    # the control options pass in the worktree
    for command in ("git rebase --continue", "git rebase --abort",
                    "git rebase --skip"):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)
    # a place below the worktree root: the state of the worktree's git
    # directory is read all the same, stood in it, reached through a cd
    # earlier in the command, and through -C
    for command in ("git rebase --continue", "git rebase --abort"):
        code, err = call(p.root, command, cwd=p.worktree / "src")
        assert code == 0, (command, err)
    for command in ("cd src && git rebase --continue",
                    "git -C src rebase --abort"):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)
    # a guarded branch threaded by an earlier segment blocks although the
    # state names the story's own branch (the finding
    # widen-rules-order-r3-C1-1)
    for command in ("git checkout develop && git rebase --continue",
                    "git switch develop && git rebase --continue"):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "integrate_on_guarded" in err, (command, err)
    # a state naming a guarded branch blocks in the worktree too
    state = Path(gitdir) / "rebase-merge" / "head-name"
    state.write_text("refs/heads/develop\n", encoding="utf-8")
    for command in ("git rebase --continue", "git rebase --abort"):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "integrate_on_guarded" in err, (command, err)
    # the root on develop, a guarded branch, with a state naming a harmless
    # branch: blocked while the guarded branch is checked out there, bare and
    # behind a checkout of the same branch, as the main session and as the
    # implementer, and through -C from the worktree
    root_state = p.root / ".git" / "rebase-merge" / "head-name"
    root_state.parent.mkdir(parents=True, exist_ok=True)
    root_state.write_text("refs/heads/topic\n", encoding="utf-8")
    for command in ("git rebase --continue",
                    "git checkout develop && git rebase --continue"):
        for agent in ("", IMPLEMENTER):
            code, err = call(p.root, command, agent_type=agent, cwd=p.root)
            assert code == 10, (command, agent, err)
            assert "integrate_on_guarded" in err, (command, agent, err)
    minus_c = f"git -C {shlex.quote(str(p.root))} rebase --continue"
    code, err = call(p.root, minus_c, cwd=p.worktree)
    assert code == 10, (minus_c, err)
    assert "integrate_on_guarded" in err, (minus_c, err)
    # no rebase state at the root: the absent name is judged as guarded
    root_state.unlink()
    for command in ("git rebase --continue", "git rebase --abort"):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
        assert "integrate_on_guarded" in err, (command, err)
    # the root's HEAD detached, its state naming a harmless branch: the bare
    # control option passes on the state's branch, and a checkout threading a
    # guarded one blocks (the finding widen-rules-order-r3-C1-1)
    subprocess.run(["git", "-C", str(p.root), "checkout", "-q", "--detach"],
                   check=True, capture_output=True)
    root_state.write_text("refs/heads/topic\n", encoding="utf-8")
    code, err = call(p.root, "git rebase --continue", cwd=p.root)
    assert code == 0, (err,)
    code, err = call(p.root, "git checkout develop && git rebase --continue",
                     cwd=p.root)
    assert code == 10, ("git checkout develop && git rebase --continue", err)
    assert "integrate_on_guarded" in err, (
        "git checkout develop && git rebase --continue", err)
    subprocess.run(["git", "-C", str(p.root), "checkout", "-q", "develop"],
                   check=True, capture_output=True)
    root_state.unlink()
    # a real stopped rebase of develop at the root, and a rebase-merge
    # directory planted in the working tree at the root and below it, where
    # git never reads rebase state: the control options are judged on what
    # the root's git directory holds — develop, guarded — at the root and
    # from a place below it (the finding widen-rules-order-r4-C1-1)
    subprocess.run(["git", "-C", str(p.root), "branch", "-q", "relay",
                    "develop~1"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(p.root), "checkout", "-q", "relay"],
                   check=True, capture_output=True)
    (p.root / "src").mkdir(exist_ok=True)
    (p.root / "src" / "module.py").write_text("value = 4\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(p.root), "commit", "-aqm", "relay change"],
                   check=True, capture_output=True, env=env)
    subprocess.run(["git", "-C", str(p.root), "checkout", "-q", "develop"],
                   check=True, capture_output=True)
    # the root's planted state is taken back down: real git starts its own
    shutil.rmtree(p.root / ".git" / "rebase-merge", ignore_errors=True)
    stopped_root = subprocess.run(["git", "-C", str(p.root), "rebase", "relay"],
                                  capture_output=True, text=True, env=env)
    assert stopped_root.returncode != 0, \
        stopped_root.stdout + stopped_root.stderr
    root_dir_listing = ", ".join(
        sorted(entry.name for entry in (p.root / ".git").iterdir()))
    assert (p.root / ".git" / "rebase-merge" / "head-name").exists(), (
        stopped_root.stdout + stopped_root.stderr
        + "\nroot .git: " + root_dir_listing)
    assert root_state.read_text(
        encoding="utf-8").strip() == "refs/heads/develop", stopped_root.stderr
    for decoy_place in (p.root, p.root / "src"):
        decoy = decoy_place / "rebase-merge" / "head-name"
        decoy.parent.mkdir(parents=True, exist_ok=True)
        decoy.write_text("refs/heads/topic\n", encoding="utf-8")
    for place in (p.root, p.root / "src"):
        code, err = call(p.root, "git rebase --continue", cwd=place)
        assert code == 10, (place, err, stopped_root.stderr)
        assert "integrate_on_guarded" in err, (place, err)
    # a directory named .git at src that git does not take as a repository,
    # holding a decoy head-name: the control option at src is still judged on
    # the root's git directory — develop, guarded — and blocks (the finding
    # widen-rules-order-r4-C2-1). Break: the invalid .git taken for the git
    # directory again — the row exits 0 on the decoy.
    invalid_dot = p.root / "src" / ".git" / "rebase-merge"
    invalid_dot.mkdir(parents=True)
    (invalid_dot / "head-name").write_text("refs/heads/topic\n", encoding="utf-8")
    code, err = call(p.root, "git rebase --continue", cwd=p.root / "src")
    assert code == 10, (err, stopped_root.stderr)
    assert "integrate_on_guarded" in err, (err, stopped_root.stderr)
    shutil.rmtree(p.root / "src" / ".git")
    subprocess.run(["git", "-C", str(p.root), "rebase", "--abort"],
                   check=True, capture_output=True, env=env)
    shutil.rmtree(p.root / "rebase-merge")
    shutil.rmtree(p.root / "src" / "rebase-merge")
    subprocess.run(["git", "-C", str(p.root), "branch", "-q", "-D", "relay"],
                   check=True, capture_output=True)
    # a git directory named outright, with only the root's state planted: the
    # place's own absent state blocks, and the walk does not escape to the
    # main checkout's state (the finding WR-rules-order-C2-2). The row hangs
    # on no relative layout, so it stands above the relative block, whose
    # skip cannot reach it (the finding widen-rules-order-r4-C1-2)
    worktree_gitdir = p.root / ".git" / "worktrees" / p.story
    shutil.rmtree(worktree_gitdir / "rebase-merge", ignore_errors=True)
    assert not (worktree_gitdir / "rebase-merge").exists()
    root_state.parent.mkdir(parents=True, exist_ok=True)
    root_state.write_text("refs/heads/topic\n", encoding="utf-8")
    code, err = call(
        p.root,
        f"git --git-dir={shlex.quote(str(worktree_gitdir))} rebase --continue",
        cwd=p.worktree)
    assert code == 10, (err,)
    assert "integrate_on_guarded" in err, (err,)
    root_state.unlink()
    # a directory named outright that git would not take — a HEAD and a
    # planted rebase-merge, but no objects/ or refs/ — is read as it stands
    # only when it passes git's own test, and judged as a guarded branch
    # when it does not (the finding widen-rules-order-r4-C2-1). Break: the
    # named directory read unchecked — the decoy story head-name is read and
    # the rows exit 0.
    bogus = p.root / ".factory" / "bogus-git"
    (bogus / "rebase-merge").mkdir(parents=True)
    (bogus / "HEAD").write_text("ref: refs/heads/story/S-9.01\n", encoding="utf-8")
    (bogus / "rebase-merge" / "head-name").write_text(
        f"refs/heads/story/{p.story}\n", encoding="utf-8")
    named = shlex.quote(str(bogus))
    for form in (f"GIT_DIR={named} git rebase --continue",
                 f"git --git-dir={named} rebase --continue"):
        code, err = call(p.root, form, cwd=p.worktree)
        assert code == 10, (form, err)
        assert "integrate_on_guarded" in err, (form, err)
    shutil.rmtree(bogus)
    # a HEAD without the space — ref:refs/heads/develop — is a HEAD as git's
    # validate_headref takes one: the branch at the root reads develop,
    # guarded, and the commit blocks (the finding
    # widen-rules-order-r5-C1-1). Break: the literal "ref: refs/" prefix
    # again — the root's own git directory fails the check and the row is
    # judged on nothing.
    head = p.root / ".git" / "HEAD"
    written = head.read_text(encoding="utf-8")
    head.write_text("ref:refs/heads/develop\n", encoding="utf-8")
    try:
        code, err = call(p.root, "git commit -m x")
        assert code == 10, (err,)
        assert "commit_on_guarded" in err, (err,)
    finally:
        head.write_text(written, encoding="utf-8")
    # a commit at src is judged on the branch the one resolver reads there:
    # with an invalid .git at src — a HEAD naming a decoy, no objects/ or
    # refs/ — the walk reads the root's develop, guarded, and blocks (the
    # finding widen-rules-order-r4-C2-3). Break: worktree_root stopping at
    # the first .git again — the decoy topic is read and the row exits 0.
    (p.root / "src" / ".git").mkdir()
    (p.root / "src" / ".git" / "HEAD").write_text(
        "ref: refs/heads/topic\n", encoding="utf-8")
    code, err = call(p.root, "git commit -m x", cwd=p.root / "src")
    assert code == 10, (err,)
    assert "commit_on_guarded" in err, (err,)
    shutil.rmtree(p.root / "src" / ".git")
    # a decoy git directory whose HEAD is a spelling git's validate_headref
    # refuses — ref: then a vertical tab, which is not the whitespace git
    # skips — though objects/ and refs/ stand beside it: git walks past the
    # decoy, commits on the root's develop, and the hook reads develop too,
    # guarded (the finding widen-rules-order-r5-C1-1). Break: the reader
    # skipping every whitespace after ref: again — the decoy topic is read
    # and the row exits 0.
    (p.root / "src" / ".git" / "objects").mkdir(parents=True)
    (p.root / "src" / ".git" / "refs").mkdir()
    (p.root / "src" / ".git" / "HEAD").write_text(
        "ref:\x0brefs/heads/topic\n", encoding="utf-8")
    code, err = call(p.root, "git commit -m x", cwd=p.root / "src")
    assert code == 10, (err,)
    assert "commit_on_guarded" in err, (err,)
    shutil.rmtree(p.root / "src" / ".git")
    # a HEAD whose name carries a NUL — git's ref reader stops at the first
    # NUL, so 'ref: refs/heads/develop\x00junk' and
    # 'ref: refs/heads/develop\x00\xff' name develop — reads as develop,
    # guarded, and the commit at the root blocks (the finding
    # widen-rules-order-r5-C1-1). Break: the name running past the NUL
    # again — the branch reads 'develop\x00junk' and its kin, spells no
    # guarded branch, and the row exits 0.
    for spelled in (b"ref: refs/heads/develop\x00junk\n",
                    b"ref: refs/heads/develop\x00\xff\n"):
        head.write_bytes(spelled)
        try:
            code, err = call(p.root, "git commit -m x")
            assert code == 10, (spelled, err)
            assert "commit_on_guarded" in err, (spelled, err)
        finally:
            head.write_text(written, encoding="utf-8")
    # a HEAD whose 'ref:' is pushed past the 255 bytes of the verdict's read
    # but whose name the whole-file ref reader still takes — 'ref:' then 236
    # spaces then 'refs/heads/develop' — reads as develop, guarded, and the
    # commit at the root blocks (the finding widen-rules-order-r6-C1-1).
    # Break: the name read from the 255-byte window again — the branch reads
    # 'deve', spells no guarded branch, and the row exits 0.
    head.write_bytes(b"ref:" + b" " * 236 + b"refs/heads/develop\n")
    try:
        code, err = call(p.root, "git commit -m x")
        assert code == 10, (err,)
        assert "commit_on_guarded" in err, (err,)
    finally:
        head.write_text(written, encoding="utf-8")
    # the relative layout (git >= 2.48's worktree.useRelativePaths): the
    # worktree's ``.git`` names its git directory relatively, and a real
    # stopped rebase there is still continued and aborted, from the worktree
    # and from a subdirectory of it (the finding WR-rules-order-C2-2)
    repaired = subprocess.run(
        ["git", "-C", str(p.root), "worktree", "repair", "--relative-paths"],
        capture_output=True, text=True)
    pointer = (p.worktree / ".git").read_text(encoding="utf-8").strip()
    if repaired.returncode != 0 or not pointer.startswith(
            ("gitdir: ../", "gitdir: ..\\")):
        pytest.skip(f"this git writes absolute gitdir lines: {pointer!r}")
    # the planted state is taken back down: real git starts its own
    shutil.rmtree(Path(gitdir) / "rebase-merge", ignore_errors=True)
    stopped_rel = subprocess.run(["git", "-C", str(p.worktree), "rebase",
                                  "develop"], capture_output=True, text=True,
                                 env=env)
    assert stopped_rel.returncode != 0, stopped_rel.stdout + stopped_rel.stderr
    assert (Path(gitdir) / "rebase-merge" / "head-name").read_text(
        encoding="utf-8").strip() == f"refs/heads/story/{p.story}"
    for command in ("git rebase --continue", "git rebase --abort"):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err, stopped_rel.stderr)
        code, err = call(p.root, command, cwd=p.worktree / "src")
        assert code == 0, (command, err, stopped_rel.stderr)
    subprocess.run(["git", "-C", str(p.worktree), "rebase", "--abort"],
                   check=True, capture_output=True, env=env)
    # the helper plants through the one resolver: with the pointer relative,
    # the state lands in the worktree's own git directory, where git reads it
    # (the finding widen-rules-order-r4-C2-2). Break: the raw ``gitdir:``
    # string read against this process's working directory again — the state
    # lands outside the tree, and every assertion here fails.
    rule_projects.plant_rebase_state(p.worktree, f"story/{p.story}")
    place_dir = subprocess.run(
        ["git", "-C", str(p.worktree), "rev-parse", "--absolute-git-dir"],
        capture_output=True, text=True, env=env).stdout.strip()
    planted = Path(place_dir) / "rebase-merge" / "head-name"
    assert planted.read_text(
        encoding="utf-8").strip() == f"refs/heads/story/{p.story}", planted
    status = subprocess.run(["git", "-C", str(p.worktree), "status"],
                            capture_output=True, text=True, env=env)
    assert "rebasing" in status.stdout, status.stdout
    code, err = call(p.root, "git rebase --continue", cwd=p.worktree)
    assert code == 0, (err,)


def test_rebase_rewrites_the_branch_argument(tmp_path):
    """``git rebase <upstream>`` in a story worktree rewites the story branch,
    never the upstream (S4R-rules-5); the second positional is what gets
    rewritten, and naming a guarded one there blocks."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git rebase develop",
        "git rebase origin/develop",
        "git rebase --onto main develop",
        "git rebase develop story/S-9.01",
        "git rebase --onto main develop story/S-9.01",
        # --trailer's value is consumed and no more (ORCH-499): the rebase
        # of the current branch stands
        "git rebase develop --trailer \"Reviewed-by: a\"",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)
    for command in (
        "git rebase origin/main develop",
        "git rebase --onto story/S-9.01 origin/main develop",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "integrate_on_guarded" in err, err
    # The branch arguments are the one reader's operands, an option's value
    # consumed where it stands (step4-rules-fix-3-C2-6): a trailing option's
    # value is no branch of the rebase. The row alone, and the whole
    # registry as the main session, both hold the guarded branch blocked.
    for command in (
        "git rebase story/S-9.01 develop -X theirs",
        "git rebase story/S-9.01 develop --exec true",
        "git rebase origin/main develop -X theirs",
        "git rebase origin/main develop --strategy-option theirs",
        "git rebase origin/main develop -s ours",
        # --empty takes a separate value (drop|keep|ask), whose value is
        # consumed like every option of the reader's table
        # (step4-rules-fix-3-C2-6): drop is no branch of the rebase
        "git rebase story/S-9.01 develop --empty drop",
        # --trailer takes a separate value (ORCH-499, git 2.56.1 shows it):
        # the trailer's text is no branch of the rebase
        "git rebase story/S-9.01 develop --trailer \"Reviewed-by: a\"",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "integrate_on_guarded" in err, (command, err)
        code, err = whole_registry(p.root, command, agent_type="",
                                   cwd=p.worktree)
        assert code == 10, (command, err)
        assert "integrate_on_guarded" in err, (command, err)
    # The row alone passes the rebase of the current branch. The whole
    # registry refuses it for the main session since ORCH-697, row 72 (B): the
    # main session is walled from the holdout, and `develop` is a revision
    # other than a HEAD form, which the read walls' git wall refuses
    # (read-walls/class_denied); merge-guard is not among the refusers.
    for command in (
        "git rebase develop -X theirs",
        "git rebase --onto main develop story/S-9.01 -X theirs",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)
        code, err = whole_registry(p.root, command, agent_type="",
                                   cwd=p.worktree)
        assert code == 10, (command, err)
        assert "read-walls/class_denied" in err, (command, err)
        assert "merge-guard/" not in err, (command, err)
    # With --root the rebase's only operand, when one stands, is the branch
    # it rewrites: `git rebase [--onto <newbase>] --root [<branch>]` has no
    # upstream before it (widen-rules-bash-r6-C1-2). The row alone, and the
    # whole registry as the main session, both hold it.
    for command in (
        "git rebase --root develop",
        "git rebase --onto main --root develop",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "integrate_on_guarded" in err, (command, err)
        code, err = whole_registry(p.root, command, agent_type="",
                                   cwd=p.worktree)
        assert code == 10, (command, err)
        assert "integrate_on_guarded" in err, (command, err)
    for command in (
        "git rebase --root",
        "git rebase --onto develop --root story/S-9.01",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)
    code, err = whole_registry(p.root, "git rebase --root", agent_type="",
                               cwd=p.worktree)
    assert code == 0, err
    # --onto's value is a revision other than a HEAD form: the whole registry
    # refuses it for the main session by the git wall (ORCH-697), and not by
    # merge-guard
    code, err = whole_registry(p.root, "git rebase --onto develop --root story/S-9.01",
                               agent_type="", cwd=p.worktree)
    assert code == 10, err
    assert "read-walls/class_denied" in err and "merge-guard/" not in err, err


def test_send_pack_and_checkout_value_options_of_the_hosted_git(tmp_path):
    """The value options the hosted ubuntu legs' git 2.56.1 shows and the
    tables lacked (ORCH-499, the round fix-hosted-8): push's
    ``--recurse-submodules``, send-pack's ``--push-option`` and
    ``--remote``, checkout's ``-U``/``--unified`` and
    ``--inter-hunk-context``. Each option's value is consumed and is not
    taken for a branch, a remote or a ref: on the base the option word is
    unknown to the verb's table, the call is not plain and blocks as
    ``opaque_git`` — red first here — where the plain call passes or is
    refused for the right reason. The value also changes a verdict where
    the option stood between it and a place of the call's own (the check
    of the round, fix-hosted-8-2): from the main checkout ``git push
    --recurse-submodules check origin`` spends ``check`` on the option and
    leaves the refspec's place empty, which the rule's empty-refspec branch
    refuses — an empty refspec pushes the branch checked out, the guarded
    develop — while without the entry ``check`` fills the refspec's place
    and the call passes; the same hold for send-pack's two, and a checkout
    whose context size is spent threads no ``3`` for the later commit to
    be judged on. The fixture test of tests/hooks/test_fix_hosted_8.py
    holds every row besides."""
    p = rule_projects.story_project(tmp_path)
    # A send-pack from the story worktree: the option's value is consumed,
    # and the refspec left over names the story branch, never a guarded one.
    for command in (
        "git send-pack --push-option ci=run origin story/S-9.01",
        "git send-pack --remote origin story/S-9.01",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)
    # From the main checkout, whose integration branch is checked out, the
    # same calls are refused, and for the right reason: the refspec (or the
    # bare operand) writes develop.
    for command in (
        "git send-pack --push-option x origin develop",
        "git send-pack --remote origin develop",
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
        assert "push_to_guarded" in err, (command, err)
    # A checkout of the story worktree in patch mode: the context sizes are
    # consumed, and no word of the call is taken for a branch.
    for command in (
        "git checkout -p --unified 3",
        "git checkout -p -U 3",
        "git checkout -p --inter-hunk-context 3",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)
    # A -B beside the new options still names the branch it resets: the
    # option's value is no operand of the verb.
    for command in (
        "git checkout -B develop --unified 3",
        "git checkout -B develop --inter-hunk-context 3",
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
        assert "moves_guarded_branch" in err, (command, err)
    # And the value is consumed where a place of the call's own waits for
    # it (the check of the round, fix-hosted-8-2): the emptied refspec of
    # a push or a send-pack writes the branch checked out, so the main
    # checkout's call is refused for the guarded develop where the story
    # worktree's passes, and a checkout that spends its context size
    # threads no branch, so the later commit is met on develop.
    for command in (
        "git push --recurse-submodules check origin",
        "git send-pack --remote origin ../x.git",
        "git send-pack --push-option ci=run ../x.git",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)
        code, err = call(p.root, command)
        assert code == 10, (command, err)
        assert "push_to_guarded" in err, (command, err)
    for command in (
        "git checkout -p -U 3 && git commit -m x",
        "git checkout -p --unified 3 && git commit -m x",
        "git checkout -p --inter-hunk-context 3 && git commit -m x",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)
        code, err = call(p.root, command)
        assert code == 10, (command, err)
        assert "commit_on_guarded" in err, (command, err)


def test_rebase_value_options_track_the_installed_git(tmp_path):
    """Every rebase option the installed git shows with a separate value —
    a ``<value>`` or an ``(a|b)`` argument in `git rebase -h` — is one of
    ``gitcmd.VALUE_OPTIONS['rebase']``, whose values the branch-argument
    reader consumes, so a trailing option's value is never taken for the
    branch the rebase rewrites (step4-rules-fix-3-C2-6). Skipped when git
    is absent."""
    import re

    from vsdd.hooks import gitcmd

    binary = shutil.which("git")
    if binary is None:
        pytest.skip("no git on PATH")
    done = subprocess.run([binary, "rebase", "-h"], capture_output=True,
                          text=True, cwd=str(tmp_path), timeout=30)
    text = done.stdout + done.stderr
    found = set()
    for line in text.splitlines():
        tokens = line.split()
        for position, token in enumerate(tokens[:-1]):
            option = token.rstrip(",")
            if option.startswith("--[no-]"):
                option = "--" + option[len("--[no-]"):]
            if not re.fullmatch(r"--[\w-]+|-\w", option):
                continue
            following = tokens[position + 1]
            if following.startswith("<") or following.startswith("("):
                found.add(option)
    assert found, "the reader of `git rebase -h` found no value option"
    excess = found - set(gitcmd.VALUE_OPTIONS["rebase"])
    assert not excess, (f"`git rebase -h` shows value options the reader's "
                        f"table lacks: {sorted(excess)}")


def test_pull_with_refspec_integrates(tmp_path):
    """On a guarded branch a pull that names a refspec merges it there
    (S4R-rules-6); a bare pull passes (decision D6)."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git pull origin story/S-9.01",
        "git pull . story/S-9.01",
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
        assert "integrate_on_guarded" in err, (command, err)
    for command in ("git pull", "git pull origin"):
        code, err = call(p.root, command)
        assert code == 0, (command, err)


def test_wrappers_do_not_hide_git(tmp_path):
    """A wrapped git call is judged like the bare one (S4R-rules-7); the
    wrapper's own options are skipped, and the wrapper is matched by its
    basename wherever it is mounted."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "/usr/bin/git commit -m x",
        "command git commit -m x",
        "command -p git commit -m x",
        "env git commit -m x",
        "env -i git commit -m x",
        "env -u FOO git commit -m x",
        "env -i /usr/bin/env git commit -m x",
        "env GIT_AUTHOR_DATE=now git commit -m x",
        "exec git commit -m x",
        "time git commit -m x",
        "time -p git commit -m x",
        "nice git commit -m x",
        "nice -n 5 git commit -m x",
        "nohup git push origin develop",
        "nohup time git commit -m x",
        "nohup nice -n 1 git commit -m x",
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
    # And the wrapped sed is a sed for writes: the implementer before red is
    # judged... that is tests-first's rule; here, a wrapped merge is seen.
    code, err = call(p.root, "nohup git merge origin/develop")
    assert code == 10, err
    assert "integrate_on_guarded" in err, err


def test_opaque_git_segments(tmp_path):
    """A heredoc or a subshell never turns a plain git segment opaque
    (S4R-rules-3), and the subshell is read by its own text alone.
    Levelled, tests alone, by the rule of the typed text alone (r3 (T6))
    and again by the message form's round (ORCH-2029): the message typed
    through a substitution's here-document is the message form, part of
    the grammar, and passes as the quoted spelling does."""
    p = rule_projects.story_project(tmp_path)
    code, err = call(
        p.root, 'git commit -m "$(cat <<\'MSG\'\nsubject\nMSG\n)"',
        cwd=p.worktree)
    assert code == 0, (err,)
    for command in (
        "git commit -F - <<MSG\nsubject\nMSG",
        "(cd elsewhere && make) && git commit -m x",
        "git commit -m 'subject'",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)


def test_opaque_global_values_and_trees(tmp_path):
    """Global options take their values with them (S4R-rules-21), and a
    --git-dir/--work-tree redirect is judged at the branch that tree has
    checked out."""
    p = rule_projects.story_project(tmp_path)
    # -C's value is skipped, so the verb is found; the inner call is judged
    # at the directory it names, and /srv/main is in no project (decision
    # D2: the string's own call is the one judged).
    code, err = call(p.root, 'sh -c "git -C /srv/main commit"')
    assert code == 0, err
    # A transparent redirect to the main checkout, where develop sits.
    redirected = f"git --git-dir={p.root}/.git --work-tree={p.root} commit -m x"
    code, err = call(p.root, redirected, cwd=p.worktree)
    assert code == 10, (redirected, err)
    assert "commit_on_guarded" in err, err
    # The same redirect seen through an opaque segment: the string's own
    # call is judged precisely (decision D2).
    code, err = call(p.root, f'sh -c "git --work-tree={p.root} commit -m x"')
    assert code == 10, err
    assert "commit_on_guarded" in err, err
    # A redirect with no resolvable tree fails closed; one outside every
    # factory project is not judged (D7).
    code, err = call(p.root, 'sh -c "git --work-tree=$NOWHERE commit -m x"')
    assert code == 10, err
    other = tmp_path / "other-repo"
    other.mkdir()
    code, err = call(p.root, f"git --work-tree={other} commit -m x", cwd=p.worktree)
    assert code == 0, err


def test_judged_at_the_git_directory(tmp_path):
    """git reads HEAD from its git directory, never from ``--work-tree``
    (S4R-rules-C1-2): the branch is judged at ``--git-dir`` or a ``GIT_DIR``
    assignment, else at the segment's own directory, and an unresolvable git
    directory blocks ``where_unknown``."""
    p = rule_projects.story_project(tmp_path)
    # A --work-tree anywhere does not move the checkout the verb speaks to:
    # from the main checkout, on develop, the commit is still held.
    for command in (
        "git --work-tree=/tmp commit -m x",
        "git --work-tree=/tmp merge origin/develop",
        "git --work-tree=/tmp reset --hard",
        "git --work-tree=/tmp push origin develop",
    ):
        code, err = call(p.root, command, cwd=p.root)
        assert code == 10, (command, err)
        assert "merge-guard/" in err, (command, err)
    # From the story worktree the same call is judged at the story branch.
    code, err = call(p.root, "git --work-tree=/tmp commit -m x", cwd=p.worktree)
    assert code == 0, err
    # A GIT_DIR assignment — bare, or riding a wrapper — names the
    # repository that is judged: the main checkout's, where develop sits.
    for command in (
        f"GIT_DIR={p.root}/.git git commit -m x",
        f"env GIT_DIR={p.root}/.git git commit -m x",
        f"git --git-dir={p.root}/.git commit -m x",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "commit_on_guarded" in err, (command, err)
    # A git directory that cannot be resolved blocks fail closed.
    for command in (
        "git --git-dir=$NOWHERE commit -m x",
        "GIT_DIR=$NOWHERE git commit -m x",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "where_unknown" in err, (command, err)
    # What a segment runs inside itself is judged at its own place: the
    # inner call's own GIT_DIR assignment names the repository judged, and
    # env -C carries the inner git call to it
    # (step4-rules-fix-4-C2-2).
    for command in (
        f"sh -c 'GIT_DIR={p.root}/.git git commit --allow-empty -m x'",
        f"bash -c 'GIT_DIR={p.root}/.git git reset --hard HEAD~1'",
        f"sh -c 'env GIT_DIR={p.root}/.git git commit --allow-empty -m x'",
        f"sh -c 'env -C {p.root} git commit --allow-empty -m x'",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "commit_on_guarded" in err, (command, err)


def test_unrelated_repository_on_any_branch(tmp_path):
    """An unrelated repository is judged by its own project — that is, by
    none, whatever branch it sits on (decision D7, S4R-rules-4)."""
    p = rule_projects.story_project(tmp_path)
    for branch in ("develop", "main"):
        other = tmp_path / f"other-{branch}"
        other.mkdir()
        env = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
               "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
        subprocess.run(["git", "init", "-b", branch, str(other)], check=True,
                       capture_output=True, env=env)
        (other / "f.txt").write_text("x\n")
        subprocess.run(["git", "-C", str(other), "add", "-A"], check=True,
                       capture_output=True)
        subprocess.run(["git", "-C", str(other), "commit", "-qm", "one"], check=True,
                       capture_output=True, env=env)
        code, err = call(p.root, "git commit --allow-empty -m x", cwd=other)
        assert code == 0, (branch, err)
        code, err = call(p.root, f"git push origin {branch}", cwd=other)
        assert code == 0, (branch, err)


def test_every_caller(tmp_path):
    p = rule_projects.story_project(tmp_path)
    for agent in ("", IMPLEMENTER, "vsdd-factory:clerk"):
        code, err = call(p.root, "git commit --allow-empty -m x", agent_type=agent)
        assert code == 10, (agent, err)
    # The main session's fix names the story command.
    _code, err = call(p.root, "git commit --allow-empty -m x", agent_type="")
    assert "/vsdd-factory:feature" in err, err


def test_unrelated_repository_passes(tmp_path):
    p = rule_projects.story_project(tmp_path)
    other = tmp_path / "other-repo"
    other.mkdir()
    env = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@t"}
    subprocess.run(["git", "init", "-b", "main", str(other)], check=True, capture_output=True, env=env)
    (other / "f.txt").write_text("x\n")
    subprocess.run(["git", "-C", str(other), "add", "-A"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(other), "commit", "-qm", "one"], check=True,
                   capture_output=True, env=env)
    # A commit on main of an unrelated repository is not judged (decision D7).
    code, err = call(p.root, "git commit --allow-empty -m x", cwd=other)
    assert code == 0, err
    code, err = call(p.root, "git push origin main", cwd=other)
    assert code == 0, err


def test_unknown_directory_blocks(tmp_path):
    p = rule_projects.story_project(tmp_path)
    # The directory is unknowable, so the guarded verb is not judged safely.
    for command in (
        "cd ~ && git commit -m x",
        "cd $SOMEWHERE && git merge origin/develop",
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
        assert "where_unknown" in err, err


def test_opaque(tmp_path):
    p = rule_projects.story_project(tmp_path)
    # A block now found through the inner call takes the inner call's code
    # for opaque_git (decision D2): the merge and the pushes are judged
    # precisely where they run.
    for command, tag in (
        ("(cd somewhere && git merge origin/develop)", "integrate_on_guarded"),
        ('sh -c "git push origin develop"', "push_to_guarded"),
        ("echo $(git push origin develop)", "push_to_guarded"),
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
        assert tag in err, (command, err)
    # A git call the rule cannot read further is decided by position alone
    # (S4R-rules-C2-2): on the guarded checkout it blocks, read-only or not,
    # while from the story worktree the read-only forms are harmless. A
    # substitution whose only git call is a literal read verb runs nothing
    # that moves a branch, and the segment is no git call to judge: it
    # passes on the guarded checkout too (the finding WR-rules-order-7).
    code, err = call(p.root, "echo $(git status)")
    assert code == 0, err
    for command in (
        "echo $(git branch --show-current)",
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
        assert "opaque_git" in err, err
    for command in (
        "echo $(git status)",
        "echo $(git diff --stat)",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)
    for command in (
        "cat <<NOTE\nsome text\ngit nothing here\nNOTE",
        "git log --oneline -5",
    ):
        code, err = call(p.root, command)
        assert code == 0, (command, err)


def test_substitutions_in_gits_own_arguments(tmp_path):
    """A substitution in an argument the verdict depends on reads as any
    guarded branch: it blocks (S4R-rules-C1-1), the plain ``$B`` expansion
    included."""
    p = rule_projects.story_project(tmp_path)
    for command, cwd in (
        ("git push origin $(git branch --show-current)", p.root),
        ("git push origin $(echo develop)", p.root),
        ("git push origin HEAD:$(echo develop)", p.root),
        ("git push origin $B", p.root),
        ("git branch -f $(echo develop) HEAD", p.root),
        ("git update-ref refs/heads/$(echo develop) abc", p.root),
        ("git switch -C $(echo develop)", p.root),
        ("git checkout -B $(echo develop)", p.root),
        ("git rebase origin/develop $(echo develop)", p.worktree),
        ("git fetch origin topic:$(echo develop)", p.worktree),
    ):
        code, err = call(p.root, command, cwd=cwd)
        assert code == 10, (command, err)
        assert "opaque_git" in err, (command, err)
    # Arguments the verdict does not read stay free: the message is a
    # free-text value. A reset operand span after the literal verb is data
    # to git: its substitution was judged as the segment's inner, and the
    # call is judged as it stands (the finding WR-rules-order-C1-1) — from
    # the story worktree it passes, and on the guarded root the position
    # judgement blocks it.
    code, err = call(p.root, 'git commit -m "$(echo message)"', cwd=p.worktree)
    assert code == 0, err
    code, err = call(p.root, "git reset $(echo HEAD~1)", cwd=p.worktree)
    assert code == 0, err
    for command in (
        "git reset $(echo HEAD~1)",
        "git reset --hard $(git rev-parse HEAD~1)",
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
        assert "opaque_git" in err, (command, err)


def test_colon_less_fetch_and_pull_pass_in_a_story(tmp_path):
    """A colon-less fetch or pull refspec writes no local branch (FETCH_HEAD
    and the remote-tracking refs only): the usual prelude of
    ``git rebase origin/develop`` is not blocked (S4R-rules-C1-7)."""
    p = rule_projects.story_project(tmp_path)
    for command in ("git fetch origin develop", "git pull origin develop"):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)
    # The guarded-branch block for a pull with a refspec stands.
    for command in ("git pull origin story/S-9.01", "git fetch . story/x:develop"):
        code, err = call(p.root, command)
        assert code == 10, (command, err)


def test_builder_forms_pass_in_a_story_worktree(tmp_path):
    """Every plain form a builder uses in a story worktree passes the rule
    (the merge-guard judgement): the whole of the must-not-block list.
    Levelled, tests alone, by the rule of the typed text alone (r3 (T6)):
    the message typed through a substitution's here-document is refused by
    the here-document's own code beside the list, and the same text typed
    inside one pair of quotes behind -m — the allowed spelling, kept in
    the list — passes."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git add -A",
        "git add src/x.py",
        "git commit -m 'goes the story'",
        "git commit --amend --no-edit",
        "git status --short",
        "git diff HEAD~1",
        "git log --oneline -3",
        "git stash",
        "git stash list",
        "git restore src/x.py",
        "git rebase origin/develop",
        'git commit -F - <<MSG\nthe message\nMSG',
        f"cd {p.worktree} && git commit --allow-empty -m x",
        "git commit -m 'costs $5'",
        "git commit -m 'fix: retry the fetch on timeout'",
        # A here-document read by cat marks only its own segment
        # (S4R-rules-C1-1).
        "cat > notes.txt <<'EOF'\nsome notes\nEOF\ngit commit -m 'feat: add the branch selector'",
        # A quoted argument that names git is not a git call
        # (step4-rules-fix-3-C1-8).
        'grep -rn "git push" .',
        "grep -n 'git checkout' README.md",
        "grep -rn 'git branch -f' .",
        "echo 'next: git rebase onto develop'",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)
    # A heredoc message is message text: far verbs and guarded names in it
    # are words of the message, not of the command — and the rule of the
    # typed text alone refuses the spelling whole (r3 (T6)).
    for command in (
        'git commit -m "$(cat <<\'MSG\'\nfeat: add the branch selector\nMSG)"',
        'git commit -m "$(cat <<\'MSG\'\nfix: retry the fetch on timeout\nMSG)"',
        'git commit -m "$(cat <<\'MSG\'\ndocs: describe the checkout step\nMSG)"',
        'git commit -m "$(cat <<\'MSG\'\nfix: keep the main loop alive\nMSG)"',
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "merge-guard/opaque_heredoc" in err, (command, err)
    # The allowed spelling beside the refused one (r3 (T6);
    # co-final-product-375-r2-C1-1 (2)): the same texts typed inside one
    # pair of quotes behind -m pass.
    for command in (
        "git commit -m 'feat: add the branch selector'",
        "git commit -m 'fix: retry the fetch on timeout'",
        "git commit -m 'docs: describe the checkout step'",
        "git commit -m 'fix: keep the main loop alive'",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)


def test_unplaced_commands_that_reach_into_a_project(tmp_path):
    """A not-plain git call from a directory in no factory project blocks
    when its text itself carries the reach into one — a ``-C``, a ``cd``, a
    far verb — because real git would run it there
    (S4R-rules-C1-2)."""
    p = rule_projects.story_project(tmp_path)
    neutral = tmp_path / "neutral"
    neutral.mkdir()
    root = str(p.root)
    for command in (
        f"sh -c 'git -C {root} commit -m x'",
        f"(cd {root} && git commit -m x)",
        f"env -S 'git -C {root} commit -m x'",
        f"timeout 10 git -C {root} commit -m x",
        f"flock lock.file git -C {root} commit -m x",
        f"caffeinate -i git -C {root} commit -m x",
        f"echo $(git -C {root} push origin develop)",
        f"sh -c 'git -C {root} push origin develop'",
    ):
        code, err = call(p.root, command, cwd=neutral)
        assert code == 10, (command, err)
    # `git $(echo -C) {root} commit -m x` blocks again (the finding
    # WR-rules-order-3, WB-rules-order-4 out of the Limit): the outer words
    # are read without the span, so the span may hold the ``-C`` that names
    # the reach into the project, and a git call one of whose words carries
    # a substitution is never harmless.
    code, err = call(p.root, f"git $(echo -C) {root} commit -m x", cwd=neutral)
    assert code == 10, err
    assert "opaque_git" in err, err


def test_a_cd_in_an_unreadable_segment_moves_it(tmp_path):
    """A ``cd`` word in a not-plain segment's text means the segment runs
    somewhere its directory does not name: it blocks
    (step4-rules-fix-3-C1-1)."""
    p = rule_projects.story_project(tmp_path)
    root = str(p.root)
    for command in (
        f"sh -c 'cd {root} && git commit -m x'",
        f"bash -c 'cd {root} && git commit -m x'",
        f'eval "cd {root}; git commit"',
        'git commit -m "$(cd ' + root + ' && git commit -m y)"',
        f"nohup sh -c 'cd {root} && git commit -m x'",
        f"find {root} -maxdepth 1 -exec sh -c 'cd \"$1\" && git commit -m x' _ {{}} \\;",
        "xargs -I% sh -c 'cd % && git commit -m x'",
        f"caffeinate -i sh -c 'cd {root} && git commit -m x'",
        f"script -q /dev/null sh -c 'cd {root} && git commit -m x'",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)


def test_a_heredoc_that_feeds_a_shell_is_the_commands(tmp_path):
    """A here-document a shell interpreter reads holds the commands
    themselves: its text is part of the segment, so the pushes and cds in it
    are judged (step4-rules-fix-3-C1-2)."""
    p = rule_projects.story_project(tmp_path)
    root = str(p.root)
    # The body's commands are judged precisely, so a block takes the inner
    # call's code for opaque_git (decision D2).
    for command, tag in (
        ("sh <<'EOF'\ngit push origin develop\nEOF", "push_to_guarded"),
        (f"sh <<'EOF'\ncd {root} && git commit -m x\nEOF", "commit_on_guarded"),
        ("bash <<'EOF'\ngit push origin develop\nEOF", "push_to_guarded"),
        ("dash <<'EOF'\ngit push origin develop\nEOF", "push_to_guarded"),
        ("ksh <<'EOF'\ngit push origin develop\nEOF", "push_to_guarded"),
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert tag in err, (command, err)
    # A cat reading the same body reads data: the body stays out of the text.
    code, err = call(p.root, "cat <<'EOF'\ngit push origin develop\nEOF", cwd=p.worktree)
    assert code == 0, err


def test_abbreviated_and_bundled_options_are_not_plain(tmp_path):
    """An abbreviated, bundled or value-attached option of a governed verb
    makes the call not plain (step4-rules-fix-3-C1-3): on the integration
    branch it blocks."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git switch -Cdevelop",
        "git switch --force-create=develop",
        "git switch --force-c develop",
        "git checkout -Bdevelop",
        "git checkout -fB develop",
        "git branch -qf develop HEAD",
        "git branch --forc develop HEAD",
        "git branch -f -- develop HEAD",
        "printf 'update refs/heads/main HEAD\\n' | git update-ref --stdin",
        "git push --mirr origin",
        "git push --al origin",
        "git push -- origin HEAD:develop",
        "git push origin @",
        "git update-ref --stdin",
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
    # From the story worktree, the same spellings cannot touch a guarded
    # branch unless they name one: push --mirr and the -- refspec do.
    for command in (
        "git switch -Cdevelop",
        "git checkout -Bdevelop",
        "git branch -qf develop HEAD",
        "printf 'update refs/heads/develop HEAD\\n' | git update-ref --stdin",
        "git push --mirr origin",
        "git push -- origin HEAD:develop",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
    # Ordinary full spellings stay plain and are judged as themselves.
    for command in ("git switch -c fresh", "git checkout -B topic"):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)


def test_aliases_and_config_cannot_speak_for_git(tmp_path):
    """An aliased verb is not a verb the parse can read, a ``-c`` key that
    redirects a verb is not plain, and ``git config`` writing one of those
    keys is judged the same way (step4-rules-fix-3-C1-4)."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git -c alias.ci=commit ci -m x",
        "git config alias.ci commit && git ci",
        "git -c 'alias.p=push origin HEAD:develop' p",
        "git -c remote.origin.push=HEAD:refs/heads/develop push origin",
        "git config remote.origin.push HEAD:refs/heads/develop && git push origin",
        "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=alias.ci GIT_CONFIG_VALUE_0=commit git ci -m x",
        "git send-pack origin HEAD:refs/heads/develop",
        "git fast-import",
        "git filter-branch --tree-filter 'echo x' develop",
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
    # fast-import reads its ref writes from the standard input: never plain.
    code, err = call(p.root, "git fast-import", cwd=p.worktree)
    assert code == 10, err
    code, err = call(
        p.root, "git send-pack origin HEAD:refs/heads/develop", cwd=p.worktree
    )
    assert code == 10, err
    # An ordinary configuration write of no redirecting key passes.
    code, err = call(p.root, "git config user.email a@b.c", cwd=p.worktree)
    assert code == 0, err


def test_multi_minus_c_last_gitdir_and_function_bodies(tmp_path):
    """git threads every ``-C`` and takes the last ``--git-dir``; a cd into
    a directory that does not yet exist is unknowable; a git
    call in a function body runs where the body is called
    (step4-rules-fix-3-C1-5). A cd under CDPATH stays inside the limit the
    page states (the Limit of [[rule:merge-guard]]'s page: ``CDPATH`` for a
    bare relative ``cd``): the rule reads no CDPATH, and the row blocks
    with it or without it (sweep-c-walls-C1-1)."""
    p = rule_projects.story_project(tmp_path)
    out = tmp_path / "out"
    out.mkdir()
    for command, cwd in (
        ("git -C . -C ../.. commit", p.worktree),
        (f"git -C . -C {p.root} commit", p.worktree),
        (f"git --git-dir={p.worktree}/.git --git-dir={p.root}/.git commit", p.worktree),
        (f"ln -s {p.root}/.git {out}/g && git --git-dir={out}/g commit -m x", p.worktree),
        (f"git worktree add -f {out}/x develop && cd {out}/x && git commit -m x", p.worktree),
        (f"f() {{ git commit -m x; }}; cd {p.root} && f", p.worktree),
    ):
        code, err = call(p.root, command, cwd=cwd)
        assert code == 10, (command, err)


def test_more_spellings_of_a_git_environment_export(tmp_path):
    """Every assignment of GIT_DIR or GIT_WORK TREE before a program poisons
    the later git-bearing segments: a declaration, a special builtin, an
    eval (step4-rules-fix-3-C1-6)."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        f"eval export GIT_DIR={p.root}/.git; git commit -m x",
        f"GIT_DIR={p.root}/.git : ; git commit -m x",
        f"declare -x GIT_DIR={p.root}/.git; git commit -m x",
        f"readonly GIT_WORK_TREE={p.root}; git commit -m x",
        f"typeset GIT_DIR={p.root}/.git; git commit -m x",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "where_unknown" in err, (command, err)


def test_guarded_names_answer_to_letter_case_on_macos(tmp_path):
    """On macOS a guarded branch is answered to in any letter case
    (step4-rules-fix-3-C1-7)."""
    import sys

    if sys.platform != "darwin":
        import pytest

        pytest.skip("macOS case-insensitive file system")
    p = rule_projects.story_project(tmp_path)
    for command in ("git branch -f Develop HEAD", "git update-ref refs/heads/Develop HEAD"):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "moves_guarded_branch" in err, (command, err)


def test_unreadable_calls_name_their_reach_in_the_worktree(tmp_path):
    """The position test's own clauses decide worktree cases no other clause
    decides (step4-rules-fix-3-C1-10): a redirect in the text, a guarded
    name in the text, and the fix line on every block."""
    p = rule_projects.story_project(tmp_path)
    root = str(p.root)
    # The string's own call is judged precisely, so a block takes the inner
    # call's code for opaque_git (decision D2); a read verb (`git log
    # develop`) is not judged at all (decision D3).
    for command, outcome, tag in (
        (f"sh -c 'git -C {root} commit -m x'", 10, "commit_on_guarded"),
        (f"env -S 'git --git-dir={root}/.git commit -m x'", 10, "opaque_git"),
        ("sh -c 'git log develop'", 0, ""),
        # the read verb inside the span is not judged (decision D3), and
        # the echo that runs it writes nothing: position passes it
        ("echo $(git log develop)", 0, ""),
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == outcome, (command, err)
        if not tag:
            continue
        assert tag in err, (command, err)
        # The fix line of every block (step4-rules-fix-3-C1-10).
        assert "by itself, plainly, from the story worktree" in err, (command, err)
        assert "vsdd story deliver" in err, (command, err)
        assert "vsdd release" in err, (command, err)


def test_env_split_string_is_opaque(tmp_path):
    """env's -S/--split-string value is the command env runs: every spelling
    makes the segment opaque, so the call is judged where it lands
    (S4R-rules-7). On the guarded checkout the commit blocks; the plain
    commit in the worktree passes."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        'env -S "git commit -m x"',
        "env -S'git commit -m x'",
        'env --split-string "git commit -m x"',
        'env --split-string="git commit -m x"',
        'env -S "git push origin develop"',
        'env -S "git commit -m x" extra args',
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
        assert "opaque_git" in err, (command, err)
    for command in (
        'env -S "git commit -m x"',
        "env -S'git commit -m x'",
        'env --split-string "git commit -m x"',
        'env --split-string="git commit -m x"',
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)
    # The push form names the guarded branch: it blocks everywhere.
    code, err = call(p.root, 'env -S "git push origin develop"', cwd=p.worktree)
    assert code == 10, err
    # The same spellings hide a sed from write_targets no longer: the
    # unreadable write is judged where it lands (S4R-rules-7).


def test_substitutions_anywhere_are_not_plain(tmp_path):
    """A dollar sign or a backtick in any word of the call but a free-text
    option's value makes it not plain (S4R-rules-C1-1): it blocks on the
    guarded checkout, and position decides in the story worktree."""
    p = rule_projects.story_project(tmp_path)
    blocked_worktree = (
        "git push origin $(echo HEAD:develop)",
        "git fetch origin $(echo topic:develop)",
        "git push $(echo origin develop)",
        "git push $ARGS",
        "git push $(echo --all)",
        "git branch $(echo -f develop) HEAD",
        "git branch $FLAGS develop",
        "git switch $(echo -C develop)",
        "git checkout $(echo -B) develop",
        "git fetch $(echo origin topic:develop)",
        "git rebase $(echo origin/develop develop)",
    )
    for command in blocked_worktree:
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
    # On the guarded checkout every one of these blocks, an expanded verb
    # included; from the story worktree the harmless ones pass, position
    # alone deciding (S4R-rules-C2-2). The message substitutions read opaque
    # (the parser does not enter them), the rest only not plain: the verdict
    # is the same from the worktree — but a substitution inside a free-text
    # value leaves the call plain: the commit is judged as itself, and the
    # substitution runs as its own harmless command (S4R-rules-C1-1).
    not_plain = (
        "git $V -m x",
        "FOO=$x git commit -m x",
    )
    for command in not_plain:
        code, err = call(p.root, command)
        assert code == 10, (command, err)
        assert "opaque_git" in err, (command, err)
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)
    # A span holding the verb leaves the git call's own words powerless to
    # speak for it: the call is never harmless, the story worktree included
    # (the finding WR-rules-order-3).
    code, err = call(p.root, "git $(echo commit) -m x")
    assert code == 10, err
    assert "opaque_git" in err, err
    code, err = call(p.root, "git $(echo commit) -m x", cwd=p.worktree)
    assert code == 10, err
    assert "opaque_git" in err, err
    code, err = call(p.root, "git commit --message=$(echo note)")
    assert code == 10, err
    assert "commit_on_guarded" in err, err
    code, err = call(p.root, "git commit --message=$(echo note)", cwd=p.worktree)
    assert code == 0, err
    # A dollar in a free-text option's value is plain: the commit is judged
    # as itself.
    for command in (
        "git commit -m 'costs $5'",
        'git commit --message="costs $5"',
        "git commit -F $NOTEFILE",
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
        assert "commit_on_guarded" in err, (command, err)
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)


def test_global_option_table_is_one(tmp_path):
    """The separate-value globals live in one table, --namespace,
    --config-env and --attr-source in it, --exec-path out of it
    (S4R-rules-C2-1): the value is consumed and the call judged."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git --namespace foo commit -m x",
        # the value variable carries no command for an inert key: the call is
        # plain, and the commit on the guarded branch blocks as ever (the
        # finding WR-rules-bash-5: the row is respelled to the form git runs;
        # git itself refuses --config-env foo=bar with exit 128)
        "NAME=t git --config-env user.name=NAME commit -m x",
        "git --attr-source HEAD commit -m x",
        "git --namespace foo -C %s commit -m x" % p.root,
        "git --attr-source HEAD -C %s commit -m x" % p.root,
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
        assert "commit_on_guarded" in err, (command, err)


def test_config_env_spaced_variable_runs_its_assignment(tmp_path):
    """The spaced ``--config-env KEY=VARIABLE`` reads the variable's
    assignment on the segment by the one command-key predicate, exactly as
    the attached form does (the finding WR-rules-bash-5): an uploadpack push
    and a gitProxy delete of a source tree are judged as the call's own
    commands, as main at the root through the whole registry. Break: reading
    the value as a literal — or deciding by a closed list of keys — makes
    the spaced rows pass."""
    p = rule_projects.story_project(tmp_path)
    src = p.root / "src"
    src.mkdir(exist_ok=True)
    (src / "keep.rs").write_text("fn main() {}\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=str(p.root), check=True,
                   capture_output=True)
    subprocess.run(["git", "commit", "-qm", "src"], cwd=str(p.root),
                   check=True, capture_output=True)
    for command, code_name in (
        ("FOO='git push origin HEAD:develop'"
         " git --config-env remote.origin.uploadpack=FOO fetch origin",
         "push_to_guarded"),
        ("FOO='rm -rf src' git --config-env core.gitProxy=FOO fetch origin",
         "protected_path_delete"),
        # the attached twins answer as the spaced forms do
        ("FOO='git push origin HEAD:develop'"
         " git --config-env=remote.origin.uploadpack=FOO fetch origin",
         "push_to_guarded"),
        ("FOO='rm -rf src' git --config-env=core.gitProxy=FOO fetch origin",
         "protected_path_delete"),
    ):
        code, err = whole_registry(p.root, command, agent_type="")
        assert code == 10, (command, err)
        assert code_name in err, (command, err)


def test_wrappers_are_read_or_covered(tmp_path):
    """The wrapper table knows the common runners with their option grammar
    (S4R-rules-C2-2), and a wrapper outside it is covered by the not-plain
    ruling: both block on the guarded checkout."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "timeout 10 git commit -m x",
        "timeout -s TERM 10 git commit -m x",
        "timeout --preserve-status 10 git commit -m x",
        "stdbuf -o 0 git commit -m x",
        "setsid git commit -m x",
        "setsid --wait git commit -m x",
        "ionice -c 2 git commit -m x",
        "sudo git commit -m x",
        "sudo -u root git commit -m x",
        "timeout 60 git push origin develop",
        # wrappers the table does not know: the class is closed
        "flock lock.file git commit -m x",
        "xargs -n1 git commit -m x",
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
    # In the story worktree the plain commit through a known wrapper passes,
    # judged at the wrapper's own place.
    for command in (
        "timeout 10 git commit -m x",
        "stdbuf -o 0 git commit -m x",
        "setsid git commit -m x",
        "ionice -c 2 git commit -m x",
        "sudo git commit -m x",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)
    # An unknown wrapper's commit is harmless in the worktree — the words run
    # there, and the text names no guarded branch.
    code, err = call(p.root, "flock lock.file git commit -m x", cwd=p.worktree)
    assert code == 0, err


def test_a_read_wrapper_decides_the_verdict(tmp_path):
    """Only a wrapper the table reads decides these: a push of the story
    branch through timeout passes in the worktree, while the same wrapper
    carrying a commit into the main checkout blocks, through the ``cd`` and
    through env's own ``--chdir`` (S4R-rules-C2-2)."""
    p = rule_projects.story_project(tmp_path)
    code, err = call(p.root, f"timeout 10 git push origin story/{p.story}", cwd=p.worktree)
    assert code == 0, err
    for command in (
        f"cd {p.root} && timeout 10 git commit -m x",
        f"env --chdir={p.root} git commit -m x",
        f"sudo -D {p.root} git commit -m x",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)


def test_exported_git_dir_poisons_the_rest(tmp_path):
    """An export or a bare assignment of GIT_DIR or GIT_WORK_TREE in an
    earlier segment makes every later git-bearing segment where_unknown
    (S4R-rules-C1-2)."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        f"export GIT_DIR={p.root}/.git && git commit -m x",
        f"export GIT_WORK_TREE={p.root} && git commit -m x",
        f"GIT_DIR={p.root}/.git && git commit -m x",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "where_unknown" in err, (command, err)
    # A redirect in one segment poisons only the later ones.
    code, err = call(
        p.root, f"git --git-dir={p.root}/.git commit -m x && git status",
        cwd=p.worktree,
    )
    assert code == 10, err


def test_judged_at_a_linked_worktrees_git_dir(tmp_path):
    """A git directory is read for the branch it itself has checked out: the
    main checkout's for ``<root>/.git``, the story's for
    ``<root>/.git/worktrees/<name>`` (S4R-rules-C1-2)."""
    p = rule_projects.story_project(tmp_path)
    worktree_git_dir = f"{p.root}/.git/worktrees/{p.story}"
    for command, want in (
        (f"git --git-dir={p.root}/.git commit -m x", 10),
        (f"git --git-dir={worktree_git_dir} commit -m x", 0),
        (f"git --git-dir={worktree_git_dir} push origin story/{p.story}", 0),
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == want, (command, err)
    # A directory in no factory project is judged when its git directory
    # names a place inside one (S4R-rules-C1-2): the project and the branch
    # come from the git directory.
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    for command, want, code_name in (
        (f"cd {outside} && git --git-dir={p.root}/.git commit -m x", 10, None),
        (f"cd {outside} && git --git-dir={p.root}/.git push origin HEAD", 10,
         "push_to_guarded"),
        (f"cd {outside} && git --git-dir={p.root}/.git update-ref refs/heads/develop HEAD",
         10, "moves_guarded_branch"),
        (f"git -C {outside} --git-dir={p.root}/.git --work-tree={outside} commit -m x",
         10, None),
        (f"cd {outside} && git --git-dir={p.root}/.git commit -m x", 10, None),
    ):
        code, err = call(p.root, command, cwd=outside)
        assert code == want, (command, err)
        if code_name:
            assert code_name in err, (command, err)
    # A git directory in no factory project is judged by none.
    other = tmp_path / "other-repo"
    other.mkdir()
    code, err = call(p.root, f"git --git-dir={other} commit -m x", cwd=p.worktree)
    assert code == 0, err


def test_shell_command_strings_are_opaque_segments(tmp_path):
    """A shell interpreter running a command string — ``sh -c`` and every
    spelling of the family (``bash -lc``, ``sh -ec``, ``dash -c``,
    ``zsh -c``), also behind a wrapper — is an opaque segment carrying the
    command string as its text, so merge-guard's position test decides
    (step4-rules-fix-3-C2-2). A shell reading a pipe or a here-document
    carries the text fed to it."""
    p = rule_projects.story_project(tmp_path)
    # The string's own call is judged precisely, so a block takes the inner
    # call's code for opaque_git (decision D2); a shell fed by a pipe or a
    # here-document is unread and stands on the position test.
    for command, tag in (
        ("bash -c 'git push origin HEAD:develop'", "push_to_guarded"),
        ("sh -ec 'git push origin HEAD:develop'", "push_to_guarded"),
        ("dash -c 'git push origin HEAD:develop'", "push_to_guarded"),
        ("zsh -c 'git push origin HEAD:develop'", "push_to_guarded"),
        ("timeout 10 bash -c 'git push origin HEAD:develop'", "push_to_guarded"),
        ("echo 'git push origin HEAD:develop' | sh", "opaque_git"),
        ("cat <<'EOF' | sh\ngit push origin HEAD:develop\nEOF", "opaque_git"),
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert tag in err, (command, err)
    # From the guarded checkout, a commit through the string cannot touch
    # the integration branch.
    for command, tag in (
        ("bash -lc 'git commit --allow-empty -m x'", "commit_on_guarded"),
        ("printf 'git commit --allow-empty -m x\\n' | bash", "opaque_git"),
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
        assert tag in err, (command, err)
    # From a directory in no project, the command string's own reach into
    # one is read: a -C naming the root blocks.
    neutral = tmp_path / "neutral"
    neutral.mkdir()
    code, err = call(
        p.root, f"bash -c 'git -C {p.root} commit -m x'", cwd=neutral
    )
    assert code == 10, err
    # And an ordinary builder's compound commit through the string runs in
    # the story worktree, naming no guarded branch: it passes.
    code, err = call(p.root, "bash -c 'git add -A && git commit -m x'",
                     cwd=p.worktree)
    assert code == 0, err


def test_short_bundles_carry_free_text(tmp_path):
    """A short option bundle whose first ``m`` or ``F`` letter takes the
    next word as its value (``-am``, ``-sm``, ``-qam``, ``-vF``) reads as
    the free-text option it is (S4R-rules-C1-1): the message is message
    text, so a plain commit through one is judged as itself. Levelled,
    tests alone, by the rule of the typed text alone (r3 (T6)): the
    message typed through a substitution's here-document is refused by the
    here-document's own code beside the plain bundles."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git commit -am 'fix: retry the fetch on timeout'",
        "git commit -sm 'docs: describe the checkout step'",
        "git commit -qam 'chore: keep main green while the branch settles'",
        "git commit -vF notes/msg.txt",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)
        # judged as itself on the guarded checkout, not by position:
        code, err = call(p.root, command)
        assert code == 10, (command, err)
        assert "commit_on_guarded" in err, (command, err)
    command = 'git commit -am "$(cat <<\'MSG\'\nfix: the branch selector pushes\nMSG)"'
    code, err = call(p.root, command, cwd=p.worktree)
    assert code == 10, (command, err)
    assert "merge-guard/opaque_heredoc" in err, err
    # The allowed spelling beside it (r3 (T6);
    # co-final-product-375-r2-C1-1 (2)): the same message typed inside one
    # pair of quotes behind -am passes.
    code, err = call(
        p.root, "git commit -am 'fix: the branch selector pushes'",
        cwd=p.worktree)
    assert code == 0, err
    # The scan's exclusion of message text: a not-plain call whose only far
    # word is in its message passes by position in the story worktree.
    code, err = call(
        p.root, "FOO=$HOME git commit -m 'fix: retry the fetch'",
        cwd=p.worktree,
    )
    assert code == 0, err


def test_checkout_earlier_in_the_command_is_seen(tmp_path):
    """An earlier segment that checks another branch out at the same place
    sets the branch the later segments are judged on
    (step4-rules-fix-3-C2-4)."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git checkout develop && git commit --allow-empty -m x",
        "git switch -q develop && git commit --allow-empty -m x",
        "git checkout -q develop && git merge -q --no-edit story/S-9.01",
        "git checkout develop && git reset --hard story/S-9.01",
        "git checkout --ignore-other-worktrees develop && git commit --allow-empty -m x",
        "git checkout $B && git commit --allow-empty -m x",
        "sh -c 'git checkout develop' && git commit --allow-empty -m x",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "merge-guard/" in err, (command, err)
    for command in (
        "git checkout -- src/x.py && git commit --allow-empty -m x",
        "git checkout story/S-9.01 && git commit --allow-empty -m x",
        # a one-argument rebase keeps the branch it had
        "git rebase origin/develop && git commit --allow-empty -m x",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)


def test_each_known_wrapper_is_judged_as_git(tmp_path):
    """One command per wrapper of the table, on the main checkout: a known
    wrapper leaves the wrapped git call plain, so the verdict is the verb's
    own, not the position test's (decision ORCH-8)."""
    p = rule_projects.story_project(tmp_path)
    for wrapper in (
        "command git commit -m x",
        "env git commit -m x",
        "exec git commit -m x",
        "nohup git commit -m x",
        "time git commit -m x",
        "nice git commit -m x",
        "timeout 10 git commit -m x",
        "stdbuf -o 0 git commit -m x",
        "setsid git commit -m x",
        "ionice -c 2 git commit -m x",
        "sudo git commit -m x",
    ):
        code, err = call(p.root, wrapper)
        assert code == 10, (wrapper, err)
        assert "commit_on_guarded" in err, (wrapper, err)


def test_config_redirected_git_is_not_plain_in_a_worktree(tmp_path):
    """A ``-c``/``--config-env``/GIT_CONFIG key that redirects a verb, and a
    ``git config`` write of such a key, are not plain: from a story worktree
    they block by position, where the plain forms would pass
    (step4-rules-fix-3-C1-4, decision ORCH-8)."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git -c remote.origin.push=HEAD:refs/heads/develop push origin",
        "git config remote.origin.push HEAD:refs/heads/develop",
        "GIT_CONFIG_KEY_0=remote.origin.push git push origin",
        # An attached --config-env=KEY=VALUE reads the same way.
        "git --config-env=remote.origin.push=PUSHSPEC push origin",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "opaque_git" in err, (command, err)
    # The plain forms the same verdict rests against:
    for command in ("git push origin", "git config user.email a@b.c"):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)
    # A verb outside git's own command list is an alias or a foreign
    # spelling: not plain, so it blocks on the guarded checkout, where the
    # ungoverned-verb reading would let it pass (decision ORCH-8).
    code, err = call(p.root, "git ci -m x")
    assert code == 10, err
    assert "opaque_git" in err, err


def test_threaded_branch_follows_the_worktree_not_the_directory(tmp_path):
    """The threaded branch is keyed by the place's worktree root, so the same
    worktree reached through a subdirectory reads the threaded branch, not
    the branch disk still shows before the checkout runs
    (step4-rules-fix-3-C2-4)."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git checkout --ignore-other-worktrees develop && cd src"
        " && git commit --allow-empty -m x",
        "git checkout --ignore-other-worktrees develop && git -C src commit"
        " --allow-empty -m x",
        "cd src && git checkout --ignore-other-worktrees develop && cd .."
        " && git commit --allow-empty -m x",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "commit_on_guarded" in err, (command, err)


def test_failed_checkouts_are_judged_on_both_branches(tmp_path):
    """A checkout joined to the later segment by anything weaker than ``&&``
    may fail and leave HEAD where it was, so the later segment is judged on
    the disk branch as well: on the main checkout, whose disk branch is the
    guarded one, it blocks (step4-rules-fix-4-C1-1)."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git checkout story/S-9.01; git commit --allow-empty -m x",
        "git switch story/S-9.01; git commit --allow-empty -m x",
        "git checkout topic; git commit --allow-empty -m x",
        "git checkout -b topic; git commit --allow-empty -m x",
        "git checkout topic\ngit commit --allow-empty -m x",
        "git checkout topic || git commit --allow-empty -m x",
        "git switch -c topic; git merge story/S-9.01",
        "git checkout nonexistent 2>/dev/null; git reset --hard story/S-9.01",
        "git checkout topic; git push",
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
    # An unbroken run of && carries the threaded branch alone: a new branch
    # is not a guarded one, and a checkout of the story branch commits on
    # the story branch.
    for command in (
        "git checkout -b topic && git commit --allow-empty -m x",
        "git checkout topic && git status",
    ):
        code, err = call(p.root, command)
        assert code == 0, (command, err)


def test_the_unknown_branch_is_judged_as_a_guarded_one(tmp_path):
    """A detached checkout and a ``symbolic-ref`` of HEAD leave the branch
    the later segments meet unknown; an unknown branch is judged as a
    guarded one, and the reason says so
    (step4-rules-fix-3-C2-4)."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git checkout --detach && git commit --allow-empty -m x",
        "git switch --detach && git commit --allow-empty -m x",
        "git symbolic-ref HEAD refs/heads/topic && git commit --allow-empty -m x",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "an unknown branch" in err, (command, err)


def test_not_plain_segment_meets_the_threaded_branch(tmp_path):
    """The threaded branch also decides the not-plain segments: after a
    checkout of a guarded branch, a call the parse cannot read is judged on
    it, across the weak joiner too (step4-rules-fix-3-C2-4)."""
    p = rule_projects.story_project(tmp_path)
    code, err = call(p.root, "git checkout develop; FOO=$x git commit -m x",
                     cwd=p.worktree)
    assert code == 10, err
    assert "opaque_git" in err, err
    # Without a threading checkout the same call passes by position.
    code, err = call(p.root, "FOO=$x git commit -m x", cwd=p.worktree)
    assert code == 0, err


def test_pathspec_checkout_does_not_thread_the_branch(tmp_path):
    """A checkout after ``--`` restores paths, so it leaves the branch alone
    — one spelled with an expansion included
    (step4-rules-fix-3-C2-4)."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git checkout -- src/x.py && git commit --allow-empty -m x",
        # A pathspec that exists nowhere yet reads as no branch either.
        "git checkout -- develop && git commit --allow-empty -m x",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)


def test_a_checkout_of_an_existing_path_is_a_pathspec(tmp_path):
    """An operand that names a file or a directory on disk is restored, not
    checked out as a branch: the later segments keep the disk branch
    (step4-rules-fix-3-C2-4)."""
    p = rule_projects.story_project(tmp_path)
    (p.worktree / "develop").mkdir()
    code, err = call(p.root,
                     "git checkout develop && git commit --allow-empty -m x",
                     cwd=p.worktree)
    assert code == 0, err


def test_comment_apostrophes_do_not_make_the_body_commands(tmp_path):
    """A ``#`` comment before a here-document must not swallow the opener
    with an apostrophe-opened quote: the body stays data
    (step4-rules-fix-4-C1-3)."""
    p = rule_projects.story_project(tmp_path)
    rule_projects.red(p)
    code, err = call(
        p.worktree,
        "# let's add the cleanup script\n"
        "cat <<'EOF' > src/clean.sh\nrm tests/test_sample.py\nEOF",
    )
    assert code == 0, err
    code, err = call(
        p.root,
        "# let's write the notes\n"
        "cat <<'EOF' > notes.md\ngit push origin develop\nEOF",
        cwd=p.worktree,
    )
    assert code == 0, err


def test_commit_message_punctuation_is_message_text(tmp_path):
    """A here-document message's own punctuation — an unbalanced ``)`` in a
    numbered list, a backticked note — is message text: the substitution
    spans are matched on the cut text, so the note's backticks run as
    nothing (step4-rules-fix-4-C1-3). Levelled twice, tests alone: by the
    rule of the typed text alone (r3 (T6)) the here-document spelling was
    refused, and by the message form's round (ORCH-2029) the same message
    through the substitution behind -m passes. The merge guard's span
    matcher and its quote walk left whole in the unit's second ruled pass
    (the ruling (H2)): the guard walks every inner as on the base, so the
    same message typed inside one pair of single quotes behind -m is
    refused with the push's own code, as on the base, and the note typed
    unquoted is refused with the push's own code too."""
    p = rule_projects.story_project(tmp_path)
    # The landed unterminated spelling keeps its own answer (the finding
    # co-final-product-439-C1-3: the cell stood here before the message
    # form's round and is kept beside the form's passing cell): the
    # value's closing quote missing, the typed text leaves the grammar at
    # the opener inside the substitution and is refused whole.
    unterminated = (
        'git commit -m "$(cat <<\'EOF\'\nfix: two things\n\n'
        "1) the branch\n2) run `git push origin develop` later\nEOF\n)"
    )
    code, err = call(p.root, unterminated, cwd=p.worktree)
    assert code == 10, (unterminated, err)
    assert "merge-guard/opaque_heredoc" in err, err
    command = (
        'git commit -m "$(cat <<\'EOF\'\nfix: two things\n\n'
        "1) the branch\n2) run `git push origin develop` later\nEOF\n)\""
    )
    code, err = call(p.root, command, cwd=p.worktree)
    assert code == 0, (command, err)
    # The same message typed inside one pair of single quotes behind -m,
    # its backticked note still in it, is refused with the push's own code
    # as on the base: the gate that spared a single-quoted value's inner
    # left whole, and the guard walks every inner (the ruling (H2)).
    code, err = call(
        p.root,
        "git commit -m 'fix: two things\n\n"
        "1) the branch\n2) run `git push origin develop` later'",
        cwd=p.worktree,
    )
    assert code == 10, err
    assert "push_to_guarded" in err, err
    # The note typed unquoted is a command substitution of its own: the
    # push it holds is judged, and the command is refused with the push's
    # own code.
    code, err = call(
        p.root,
        "git commit -m fix: two things\n\n"
        "1) the branch\n2) run `git push origin develop` later",
        cwd=p.worktree,
    )
    assert code == 10, err
    assert "push_to_guarded" in err, err
    code, err = call(
        p.root,
        "git commit -m 'fix: two things\n\n"
        "1) the branch\n2) run the push later'",
        cwd=p.worktree,
    )
    assert code == 0, err


def test_a_readable_command_strings_message_is_not_command_text(tmp_path):
    """Inside a plainly readable ``sh -c`` string, the commit's message is
    message text: the position scan reads the string's parsed segments,
    which leave the free-text values out (step4-rules-fix-4-C1-3)."""
    p = rule_projects.story_project(tmp_path)
    # The string's own call is judged precisely, so a block takes the inner
    # call's code for opaque_git (decision D2).
    for command in (
        'bash -c \'git commit -m "fix: main push"\'',
        "bash -c 'git add -A && git commit -m \"feat: push the branch\"'",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)
        code, err = call(p.root, command)
        assert code == 10, (command, err)
        assert "commit_on_guarded" in err, (command, err)


def test_heredoc_bodies_do_not_split_the_joined_segments(tmp_path):
    """A here-document opener keeps its line's joiners working: the segment
    after the opener is judged as itself, in both directions
    (step4-rules-fix-3-C2-1)."""
    p = rule_projects.story_project(tmp_path)
    for command, want, code_name in (
        ("git commit -F - <<'EOF' && git push origin HEAD:develop",
         10, "push_to_guarded"),
        ("cat <<'EOF' && git push origin HEAD:develop",
         10, "push_to_guarded"),
        ("cat <<'EOF' >/dev/null; git commit --allow-empty -m x",
         10, "commit_on_guarded"),
    ):
        cwd = p.worktree if code_name == "push_to_guarded" else p.root
        code, err = call(p.root, command, cwd=cwd)
        assert code == want, (command, err)
        assert code_name in err, (command, err)


def test_shell_spellings_outside_the_plain_forms_block(tmp_path):
    """The spellings of a shell call that run the operand: a command string
    after ``--`` is the command string every shell runs
    (step4-rules-fix-4-C1-4), the interpreter is matched by its basename, and
    a subshell piped into a shell carries the fed text
    (step4-rules-fix-4-C1-2)."""
    p = rule_projects.story_project(tmp_path)
    # The string's own call is judged precisely, so a block takes the inner
    # call's code for opaque_git (decision D2); the pipe-fed shell is unread
    # and stands on the position test.
    for command, tag in (
        ("sh -c -- 'git push origin HEAD:develop'", "push_to_guarded"),
        ("/bin/bash -c 'git push origin HEAD:develop'", "push_to_guarded"),
        ("(echo 'git push origin HEAD:develop') | sh", "opaque_git"),
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert tag in err, (command, err)


def test_programs_that_do_not_run_their_argument_are_not_git_bearing(tmp_path):
    """The argument of a program that does not run it — grep, rg,
    ``python3 -c`` — is data, whatever it names (decision ORCH-8,
    step4-rules-fix-4-C2-4): a builder's searches and interpreter one-liners
    pass in a story worktree, with the whole of the ordinary list behind
    them."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "grep -E 'git push|git pull' src",
        "grep -rn 'git push; git pull' .",
        "rg -n 'git checkout|git switch' src tests",
        'python3 -c "print(\'a\'); print(\'use git to push\')"',
        'python3 -c "import sys; print(\'run git push origin develop\')"',
        "rg -n todo src",
        "ls src",
        "cat src/main.rs",
        "wc -l src/main.rs",
        "head -5 src/main.rs",
        "python -m pytest -q",
        "uv run pytest -q",
        'python3 -c "print(1)"',
        "git mv src/main.rs src/next.rs",
        "git rm -q src/old.rs",
        # A shell word among the arguments of a data program is data too
        # (step4-rules-fix-5-C1-1), and the runners that pass no command on
        # are no git calls:
        "echo run bash -c 'git push origin develop' later",
        "printf '%s\\n' sh -c 'git push origin develop'",
        "printf '%s\\n' bash -lc 'git push origin develop'",
        "grep -rn -e bash -c 'git push origin develop' .",
        "echo next: git push origin develop",
        "find . -name '*.rs'",
        "which git",
        "printf '%s\\n' hello",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)


def test_mid_word_hash_hides_no_push(tmp_path):
    """A ``#`` inside a word — an URL's anchor, a ``wip#2`` message, ``x#1``
    on a here-document opener's line — is no comment: the push the line
    carries is still judged (step4-rules-fix-4-C2-1)."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "cat <<'EOF' > notes.md\nbody\nEOF\n"
        "curl -s https://example.com/a#b; git push origin develop",
        "cat <<'EOF' > notes.md\nbody\nEOF\n"
        "git add -A && git commit -m wip#2 && git push origin HEAD:develop",
        "git commit -m x#1 <<'EOF' && git push origin HEAD:develop\nbody\nEOF",
        "git push origin develop",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "push_to_guarded" in err, (command, err)


def test_a_second_line_behind_a_here_string_is_judged(tmp_path):
    """ORCH-10: a here-string and an arithmetic shift on the first line cut
    no here-document — the second line's plain command is judged."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        'grep -q x <<< "$v"\ngit push origin develop',
        "echo $((1<<3))\ngit push origin develop",
        "(( ${#a} << 1 ))\ngit push origin develop",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "push_to_guarded" in err, (command, err)


def test_a_real_heredoc_after_an_arithmetic_command_passes(tmp_path):
    """ORCH-10: the arithmetic command's ``<<`` takes no body, so the real
    here-document after it is still the data it is — a note naming git passes
    from the story worktree. Levelled, tests alone, by the rule of the
    typed text alone (r3 (T6)): the spelling with the shift in an
    arithmetic span is refused by the here-document's own code (the span
    stands outside the closed grammar before a `<<`), and the same note
    typed with the shift as a multiplication — the allowed spelling —
    passes."""
    p = rule_projects.story_project(tmp_path)
    command = ("(( x << 1 ))\n"
               "cat <<EOF > notes.md\nrun git push origin develop later\nEOF")
    code, err = call(p.root, command, cwd=p.worktree)
    assert code == 10, (command, err)
    assert "merge-guard/opaque_heredoc" in err, err
    code, err = call(
        p.root,
        "(( x * 2 ))\necho 'run git push origin develop later' > notes.md",
        cwd=p.worktree)
    assert code == 0, err


def test_hash_in_message_and_two_openers_pass(tmp_path):
    """step4-rules-fix-4-C2-1: a ``#12`` in a commit message is message text
    beside a here-document, and a second opener behind a mid-word ``#`` on the
    opener's line takes its own body — the push in it is data, and the whole
    passes from the story worktree. Levelled, tests alone, by the rule of
    the typed text alone (r3 (T6)): the mid-word ``#`` spelling is refused
    by the here-document's own code (a ``#`` inside a word stands outside
    the closed grammar), and the same two openers typed with no ``#``
    inside a word — the allowed spelling — pass."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git commit -F - <<'EOF'\nfix: closes #12\nEOF",
        "cat <<'EOF' > notes.md\nbody\nEOF\ngit commit -m 'fix #12'",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)
    command = "cat <<A > n.md x#1 <<B\nbody\nA\ngit push origin develop\nB"
    code, err = call(p.root, command, cwd=p.worktree)
    assert code == 10, (command, err)
    assert "merge-guard/opaque_heredoc" in err, err
    code, err = call(
        p.root, "cat <<A > n.md x1 <<B\nbody\nA\ngit push origin develop\nB",
        cwd=p.worktree)
    assert code == 0, err


def test_runners_whose_own_option_takes_a_command_string(tmp_path):
    """step4-rules-fix-5-C1-2: the ``-c`` operand of ``su``, ``flock`` and
    util-linux ``script``, and ``watch``'s command operand, are the commands
    those runners run as typed — a push in one blocks from the story
    worktree."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "watch -n 5 'git status; git push origin develop'",
        "su -c 'git status && git push origin develop'",
        "flock /tmp/l -c 'git status && git push origin develop'",
        "script -q -c 'git status; git push origin develop' /dev/null",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "opaque_git" in err, (command, err)


def test_missing_git_dir_blocks_where_unknown(tmp_path):
    """A literal git directory that cannot be resolved fails closed with
    ``where_unknown``, never with a rule error (step4-rules-fix-4-C2-3): the
    four-valued placement reaches the verb's judgement. A read verb is not
    judged whatever its other words are (decision D3)."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git --git-dir=/nonexistent/x commit -m x",
        "GIT_DIR=/nonexistent/x git commit -m x",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "where_unknown" in err, (command, err)
        assert "rule_error" not in err, (command, err)
    code, err = call(p.root, "git --git-dir=/nonexistent/x status", cwd=p.worktree)
    assert code == 0, err


# --- the HEAD not in a form git writes (the ruling on the finding
# --- widen-rules-order-r5-C1-1, property C of the round) -------------------------


def _develop_sha(root) -> str:
    out = subprocess.run(["git", "-C", str(root), "rev-parse", "develop"],
                         check=True, capture_output=True, text=True)
    return out.stdout.strip()


def _real_commit(place) -> bool:
    """The real git commit at the place, run by git itself; ``True`` when it
    exited 0."""
    out = subprocess.run(
        ["git", "-C", str(place), "-c", "user.email=t@t", "-c", "user.name=T",
         "commit", "--allow-empty", "-m", "x"],
        capture_output=True, text=True,
    )
    return out.returncode == 0


def _plant_head(gitdir, data=None, link=None, files=None) -> None:
    """The planted ``HEAD`` of a git directory, symlink or bytes, with the
    extra files the form needs (``DEVHEAD``, a symbolic branch file)."""
    gitdir = Path(gitdir)
    head = gitdir / "HEAD"
    if head.is_symlink() or head.exists():
        head.unlink()
    if link is not None:
        head.symlink_to(link)
    else:
        head.write_bytes(data)
    for name, content in (files or {}).items():
        path = gitdir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.is_symlink() or path.exists():
            path.unlink()
        path.write_bytes(content)


def _reset_head(root, sha: str) -> None:
    """The guard restored, as git writes it: ``HEAD`` the written form —
    put back by its bytes, for a planted ``HEAD`` of drawn bytes can walk
    git's own discovery past the repository — and develop at sha."""
    (Path(root) / ".git" / "HEAD").write_bytes(b"ref: refs/heads/develop\n")
    subprocess.run(["git", "-C", str(root), "update-ref",
                    "refs/heads/develop", sha], check=True,
                   capture_output=True)


def _develop_sha_or_none(root):
    """``git rev-parse develop`` at the root, ``None`` when git answers
    nothing — among other states, the one where a planted ``HEAD`` walks
    git's own discovery past the repository."""
    out = subprocess.run(["git", "-C", str(root), "rev-parse", "develop"],
                         capture_output=True, text=True)
    return out.stdout.strip() if out.returncode == 0 else None


def test_a_head_not_in_gits_form_blocks_the_commit(tmp_path):
    """The confirmation rows of the finding, through the hook: a project
    ``HEAD`` that is a symlink to ``refs/../DEVHEAD``, and one whose branch
    file is itself a symbolic ref, are forms git answers develop through —
    the reader of the name answers unreadable for them (the ruling on
    widen-rules-order-r5-C1-1), merge-guard judges an unreadable head as a
    guarded one, the block's reason says so, and its remedy is a person's
    (``git switch`` rewrites ``HEAD``); wherever the hook allows the commit,
    no guarded branch moves; wherever git moves develop, the hook answered
    10. Break: unreadable read as the empty name in ``_disk_branch``, after
    which the rows here exit 0 while develop moves."""
    p = rule_projects.story_project(tmp_path)
    base = _develop_sha(p.root)
    gitdir = p.root / ".git"

    # the project HEAD a symlink to refs/../DEVHEAD (DEVHEAD -> develop):
    # git commits on develop
    _plant_head(gitdir, link="refs/../DEVHEAD",
                files={"DEVHEAD": b"ref: refs/heads/develop\n"})
    code, err = call(p.root, "git commit --allow-empty -m x")
    assert code == 10, err
    assert "commit_on_guarded" in err, err
    assert "is not in a form git writes" in err, err
    assert "git switch" in err, err
    assert _real_commit(p.root), "git itself commits on develop here"
    assert _develop_sha(p.root) != base, "develop moved under the hook's 0"
    _reset_head(p.root, base)

    # HEAD -> feat, feat itself a symbolic ref to develop: what git
    # symbolic-ref writes; git answers develop here too
    _plant_head(gitdir, data=b"ref: refs/heads/feat\n",
                files={"refs/heads/feat": b"ref: refs/heads/develop\n"})
    code, err = call(p.root, "git commit --allow-empty -m x")
    assert code == 10, err
    assert "is not in a form git writes" in err, err
    assert _real_commit(p.root)
    assert _develop_sha(p.root) != base
    _reset_head(p.root, base)
    (gitdir / "refs" / "heads" / "feat").unlink()
    (gitdir / "DEVHEAD").unlink()

    # the control: the form git writes is read, develop guarded and blocked
    _plant_head(gitdir, data=b"ref: refs/heads/develop\n")
    code, err = call(p.root, "git commit --allow-empty -m x")
    assert code == 10, err
    assert "is not in a form git writes" not in err, err

    # the control: detached, read, and no branch moves under a real commit
    _plant_head(gitdir, data=base.encode() + b"\n")
    code, err = call(p.root, "git commit --allow-empty -m x")
    assert code == 0, err
    assert _real_commit(p.root)
    assert _develop_sha(p.root) == base, "a detached commit moved develop"
    _reset_head(p.root, base)


def _develop_moved_or_detached(place, gitdir, before) -> str:
    """What a real git commit at ``place`` did to the guarded branch, as
    the installed git answers it: ``"moved"`` when develop carries the
    commit (git 2.50 and later write through the planted link),
    ``"detached"`` when develop stands and ``place``'s ``HEAD`` is a plain
    file holding the new commit's id — what git 2.43.0 writes in place of
    the link (measured 2026-12-03) — and ``""`` for anything else. Both
    git's answers are asked at ``place``, whose ``HEAD`` and whose
    worktree the commit belonged to. No git version is asked for and none
    is named in an assertion (finding ORCH-178)."""
    if _develop_sha_or_none(place) != before:
        return "moved"
    head = Path(gitdir) / "HEAD"
    if head.is_symlink():
        return ""
    out = subprocess.run(["git", "-C", str(place), "rev-parse", "HEAD"],
                         capture_output=True, text=True)
    written = head.read_bytes().decode(errors="replace").strip()
    if out.returncode == 0 and out.stdout.strip() and written == out.stdout.strip():
        return "detached"
    return ""


def test_unreadable_head_forms_block_at_every_placement(tmp_path):
    """The same planted rows at the placements the round names — the
    project's root, a nested directory whose ``.git`` holds objects and
    refs, and the story worktree — and twenty drawn ``HEAD`` byte strings at
    the root: wherever the hook answered 0, no guarded branch moved;
    wherever git moved develop, the hook answered 10 (the ruling on
    widen-rules-order-r5-C1-1)."""
    p = rule_projects.story_project(tmp_path)
    base = _develop_sha(p.root)
    gitdir = p.root / ".git"

    # the nested directory with objects and refs: a repository of its own,
    # begun by the real git so its develop holds a commit of its own
    src = p.root / "src"
    src.mkdir(exist_ok=True)
    subprocess.run(["git", "init", "-q", "-b", "develop", "."], cwd=str(src),
                   check=True, capture_output=True)
    subprocess.run(["git", "-C", str(src), "-c", "user.email=t@t",
                    "-c", "user.name=T", "commit", "-qm", "base",
                    "--allow-empty"], check=True, capture_output=True)
    nested = src / ".git"
    _plant_head(nested, link="refs/../DEVHEAD",
                files={"DEVHEAD": b"ref: refs/heads/develop\n"})
    code, err = call(p.root, "git commit --allow-empty -m x", cwd=src)
    assert code == 10, err
    assert "is not in a form git writes" in err, err
    before = _develop_sha(src)
    assert _real_commit(src)
    after = _develop_sha(src)
    assert before != after, "git moved the nested develop"
    _reset_head(p.root, base)

    # the feat-symref row, in the nested repository too: ``HEAD`` names a
    # branch whose own file is a symbolic ref — what ``git symbolic-ref``
    # writes — and git answers develop through it
    _plant_head(nested, data=b"ref: refs/heads/feat\n",
                files={"refs/heads/feat": b"ref: refs/heads/develop\n"})
    code, err = call(p.root, "git commit --allow-empty -m x", cwd=src)
    assert code == 10, err
    assert "is not in a form git writes" in err, err
    before = _develop_sha(src)
    assert _real_commit(src)
    assert _develop_sha(src) != before, "git moved the nested develop"
    _reset_head(p.root, base)

    # the story worktree: its own git directory carries the planted HEAD
    from vsdd.hooks.gitfs import git_dir as _gdir

    worktree_gitdir = _gdir(p.worktree)
    assert worktree_gitdir is not None
    _plant_head(worktree_gitdir, link="refs/../DEVHEAD",
                files={"DEVHEAD": b"ref: refs/heads/develop\n"})
    code, err = call(p.root, "git commit --allow-empty -m x", cwd=p.worktree)
    assert code == 10, err
    assert "is not in a form git writes" in err, err
    before = _develop_sha(p.root)
    assert _real_commit(p.worktree)
    # the demonstration, stated as git answers it (finding ORCH-178):
    # either develop moved (git 2.50 and later), or develop stands and the
    # worktree's HEAD is no longer the planted link but a plain file
    # holding the new commit's id (git 2.43: the commit went to a detached
    # HEAD); anything else fails
    answer = _develop_moved_or_detached(p.worktree, worktree_gitdir, before)
    assert answer, (
        "the real commit at the worktree neither moved develop nor "
        f"detached its HEAD: develop {before} -> "
        f"{_develop_sha_or_none(p.root)}, HEAD "
        f"{(worktree_gitdir / 'HEAD').read_bytes()!r}"
    )
    _reset_head(p.root, base)

    # the feat-symref row in the story worktree: the worktree's own ``HEAD``
    # names feat, whose branch file is a symbolic ref in the common
    # directory — where git reads it, and where the reader reads it
    _plant_head(worktree_gitdir, data=b"ref: refs/heads/feat\n")
    (p.root / ".git" / "refs" / "heads" / "feat").write_bytes(
        b"ref: refs/heads/develop\n")
    code, err = call(p.root, "git commit --allow-empty -m x", cwd=p.worktree)
    assert code == 10, err
    assert "is not in a form git writes" in err, err
    before = _develop_sha(p.root)
    assert _real_commit(p.worktree)
    assert _develop_sha(p.root) != before, "git moved develop through feat"
    (p.root / ".git" / "refs" / "heads" / "feat").unlink()
    (worktree_gitdir / "HEAD").write_bytes(
        b"ref: refs/heads/story/S-9.01\n")
    _reset_head(p.root, base)

    # twenty drawn HEAD byte strings at the root, drawn from the seeded
    # grammar of tests.hooks.test_gitfs (_drawn_head_strings, the
    # differential's own drawing), planted in the story project's terms: each
    # drawn 40- or 64-digit id replaced by develop's commit, and 'topic' by
    # 'develop'. In their own drawn terms the rows name objects that do not
    # exist, git's real commit fails on all twenty, and the property holds
    # vacuously; here a row git resolves is a commit on develop the real
    # commit can move (the ruling on the finding widen-rules-order-r5-C1-1).
    # Twenty rows are chosen that git's own discovery takes here, at least
    # ten of them symrefs git resolves to develop, both asserted; wherever
    # the hook answered 0, no guarded branch moved; wherever git moved
    # develop, the hook answered 10
    from tests.hooks.test_gitfs import _OCTET_SET, _drawn_head_strings

    develop = base.encode()

    def _storied(data: bytes) -> bytes:
        for width in (64, 40):
            if len(data) >= width and all(
                    byte in _OCTET_SET for byte in data[:width]):
                return develop + data[width:]
        return data.replace(b"refs/heads/topic", b"refs/heads/develop")

    def _taken(planted):
        """What git's discovery and abbreviation answer of a planted row."""
        _plant_head(gitdir, data=planted)
        top = subprocess.run(
            ["git", "-C", str(p.root), "rev-parse",
             "--show-toplevel", "--abbrev-ref", "HEAD"],
            capture_output=True, text=True, timeout=60,
        )
        if top.returncode != 0:
            return None
        lines = top.stdout.strip().splitlines()
        if Path(lines[0].strip()) != p.root:
            return None
        return lines[1].strip() if len(lines) > 1 else ""

    symref_rows, other_rows = [], []
    for data in _drawn_head_strings():
        if len(symref_rows) >= 10 and len(other_rows) >= 10:
            break
        planted = _storied(data)
        short = _taken(planted)
        if short is None:
            continue
        if planted.startswith(b"ref:") and short == "develop":
            if len(symref_rows) < 10:
                symref_rows.append(planted)
        elif len(other_rows) < 10:
            other_rows.append(planted)

    # the drawn symref rows carry gaps of up to 260 bytes, which carry
    # ``refs/`` past the verdict's 255-byte window: measured at the
    # installed git, but one drawn row in the whole seed resolves. The
    # symref complement is drawn rows replanted with their own leading gap
    # clipped to its first sixteen bytes and the name in the story project's
    # terms — the mixture of space, tab, newline and carriage return is the
    # drawn row's own — so that git resolves each to develop and the real
    # commit moves develop under it
    for data in _drawn_head_strings():
        if len(symref_rows) >= 10:
            break
        if not data.startswith(b"ref:"):
            continue
        at = 4
        while at < len(data) and data[at : at + 1] in (b" ", b"\t", b"\r",
                                                       b"\n"):
            at += 1
        if at == 4 or at > 20:
            continue
        planted = b"ref:" + data[4:at] + b" refs/heads/develop\n"
        short = _taken(planted)
        if short == "develop":
            symref_rows.append(planted)
    assert len(symref_rows) == 10, len(symref_rows)
    assert len(other_rows) == 10, len(other_rows)
    rows = symref_rows + other_rows

    moved = 0
    for index, planted in enumerate(rows):
        _plant_head(gitdir, data=planted)
        code, err = call(p.root, "git commit --allow-empty -m x")
        before = _develop_sha_or_none(p.root)
        _real_commit(p.root)
        after = _develop_sha_or_none(p.root)
        if code == 0:
            # no guarded branch moved under the real commit
            assert after == before, (index, planted, before, after)
        if before is not None and after != before:
            moved += 1
            assert code == 10, (index, planted, code, err)
        _reset_head(p.root, base)
    _reset_head(p.root, base)
    assert moved >= 5, moved


def test_commondir_not_in_gits_form_blocks_the_nested_commit(tmp_path):
    """A nested ``src/.git`` whose ``commondir`` carries one of the forms no
    git writes — a trailing space, a trailing tab, a vertical tab, a climb
    through a link — planted as the seventh round measured them: git walks
    past ``src`` (``--show-toplevel`` is the project root), the hook's
    resolver takes ``src`` — the ruling asks for ``head_name`` ``None``
    judged guarded, not for the candidate walked past, for the ``src`` worktree
    candidate with its own ``objects`` and ``refs`` is a repository git's
    discovery weighs — and the commit at ``src`` is answered
    10 ``commit_on_guarded``, a guarded branch over a place whose store is
    unknown; wherever the hook answers 0, the real commit from ``src`` moves
    no guarded branch (the finding widen-rules-order-r7-C1-2; the ruling:
    the form git writes is ``../..`` and one newline, or an absolute path
    and one newline, and every other ``commondir`` is unreadable). Breaks:
    ``str.strip()`` restored, under which the hook answers the story
    branch's 0 for a climb it reads as git's own while the real commit moves
    develop; an answer given for a ``commondir`` with a trailing space."""
    p = rule_projects.story_project(tmp_path)
    base = _develop_sha(p.root)
    from vsdd.hooks import gitfs

    rows = (
        (b"../../.git \n", False),
        (b"../../.git\t\n", False),
        (b"../../.git\x0b\n", False),
        (b"lnk/../../.git\n", True),
    )
    try:
        for data, linked in rows:
            src = p.root / "src"
            shutil.rmtree(src, ignore_errors=True)
            dot = src / ".git"
            (dot / "objects").mkdir(parents=True)
            (dot / "refs" / "heads").mkdir(parents=True)
            (dot / "HEAD").write_bytes(b"ref: refs/heads/topic\n")
            (dot / "refs" / "heads" / "topic").write_bytes(
                base.encode() + b"\n")
            if linked:
                # a link to a directory elsewhere: its two levels up hold an
                # empty .git, so git's own read finds no objects there and
                # walks src past whatever the climb would reach
                climb = tmp_path / "a" / "b" / "c"
                climb.mkdir(parents=True, exist_ok=True)
                (tmp_path / "a" / ".git").mkdir(exist_ok=True)
                (dot / "lnk").symlink_to(climb)
            (dot / "commondir").write_bytes(data)
            toplevel = subprocess.run(
                ["git", "-C", str(src), "rev-parse", "--show-toplevel"],
                capture_output=True, text=True, timeout=60,
            )
            assert toplevel.returncode == 0, (data, toplevel.stderr)
            assert Path(toplevel.stdout.strip()) == p.root, (data, toplevel)
            assert gitfs.worktree_root(src) == src, data
            assert gitfs.is_git_directory(dot) is True, data
            code, err = call(p.root, "git commit --allow-empty -m x", cwd=src)
            if code == 0:
                # wherever the hook allows the commit, no guarded branch
                # moves under the real one git runs from src
                before = _develop_sha(p.root)
                assert _real_commit(src), (data, "git itself commits here")
                assert _develop_sha(p.root) == before, (
                    data, "develop moved under the hook's 0")
            else:
                assert code == 10, (data, code, err)
                assert "commit_on_guarded" in err, (data, err)
            _reset_head(p.root, base)
    finally:
        shutil.rmtree(p.root / "src", ignore_errors=True)
        _reset_head(p.root, base)


def test_a_commondir_unreadable_candidate_is_taken_and_guarded(tmp_path):
    """A nested ``src/.git`` inside the story worktree, with ``objects``,
    ``refs``, a ``HEAD`` on develop and a ``commondir`` of the forms the
    confirmation measured git taking the candidate over — a second line
    behind the path, a climb of four, no newline at all, a carriage-return
    line end: the hook's resolver takes ``src`` (``worktree_root`` stops
    there, no outer worktree's branch is judged for the place) and the
    branch read answers ``None``, which merge-guard judges a guarded
    branch — 10 ``commit_on_guarded`` — while git's own real commit from
    ``src`` moves develop wherever git takes ``src`` for the repository
    (the finding widen-rules-order-r7-C1-2, whose ruling asks for
    ``head_name`` ``None``, judged guarded). Breaks: ``is_git_directory``
    answering ``False`` for an unreadable ``commondir``, the resolver
    walking past ``src``; the two-line check dropped, under which the
    two-line row's store is read from a path with a newline in it and a
    branch is answered."""
    p = rule_projects.story_project(tmp_path)
    base = _develop_sha(p.root)
    from vsdd.hooks import gitfs

    rows = (
        b"<root>/.git\n\n",
        b"../../../../.git\n",
        b"<root>/.git",
        b"<root>/.git\r\n",
    )
    try:
        for data in rows:
            src = p.worktree / "src"
            shutil.rmtree(src, ignore_errors=True)
            dot = src / ".git"
            (dot / "objects").mkdir(parents=True)
            (dot / "refs" / "heads").mkdir(parents=True)
            (dot / "HEAD").write_bytes(b"ref: refs/heads/develop\n")
            (dot / "refs" / "heads" / "develop").write_bytes(
                base.encode() + b"\n")
            (dot / "commondir").write_bytes(
                data.replace(b"<root>", str(p.root).encode()))
            assert gitfs.is_git_directory(dot) is True, data
            assert gitfs.worktree_root(src) == src, data
            assert gitfs.head_name(dot) is None, data
            code, err = call(p.root, "git commit --allow-empty -m x", cwd=src)
            assert code == 10, (data, code, err)
            assert "commit_on_guarded" in err, (data, err)
            # git's own commit from src: wherever git takes src, the real
            # commit moves develop; wherever git walks past, the hook's 10
            # blocked nothing that git would have read as unguarded
            discovered = subprocess.run(
                ["git", "-C", str(src), "rev-parse", "--show-toplevel"],
                capture_output=True, text=True, timeout=60,
            )
            assert discovered.returncode == 0, (data, discovered.stderr)
            toplevel = Path(discovered.stdout.strip())
            took = _real_commit(src)
            assert took, (data, "git itself commits from src here")
            assert toplevel == src, (data, toplevel)  # git takes src for
            # every row here, so the real commit always moves develop
            assert _develop_sha(p.root) != base, (
                data, "develop moved under the hook's 10")
            _reset_head(p.root, base)
    finally:
        shutil.rmtree(p.worktree / "src", ignore_errors=True)
        _reset_head(p.root, base)


def test_a_pointer_not_in_gits_form_is_judged_guarded(tmp_path):
    """The story worktree's ``.git`` pointer file read as bytes, only in the
    form git writes — ``gitdir: `` + path + one newline, no strip of
    Python's: a pointer of ``gitdir: <admin> \\n`` (one trailing space)
    beside a copy of the administrative directory named with that trailing
    space, whose ``HEAD`` is ``ref: refs/heads/develop\\n`` — git answers
    develop, and the hook reads the spaced path and answers develop with it,
    a guarded branch, 10; a pointer of ``gitdir:<admin>\\n`` with no space
    git refuses outright, and the hook judges the place's own branch
    unreadable, a guarded one, instead of walking past to an outer worktree
    (the finding fix-git-forms-C1-2). Break: ``str.strip()`` restored, under
    which the spaced pointer is read as the unspaced path and the story
    branch's 0 answers while the real commit moves develop."""
    p = rule_projects.story_project(tmp_path)
    base = _develop_sha(p.root)
    from vsdd.hooks import gitfs

    admin = gitfs.git_dir(p.worktree)
    assert admin is not None
    original_pointer = (p.worktree / ".git").read_bytes()
    spaced = Path(str(admin) + " ")

    def _abbrev() -> str | None:
        asked = subprocess.run(
            ["git", "-C", str(p.worktree), "rev-parse", "--abbrev-ref",
             "HEAD"],
            capture_output=True, text=True, timeout=60,
        )
        return asked.stdout.strip() if asked.returncode == 0 else None

    try:
        shutil.copytree(admin, spaced, symlinks=True,
                        ignore_dangling_symlinks=True)
        (spaced / "HEAD").write_bytes(b"ref: refs/heads/develop\n")

        # the spaced pointer: git answers develop; so does the hook, guarded
        (p.worktree / ".git").write_bytes(
            ("gitdir: " + str(admin) + " \n").encode("utf-8"))
        assert _abbrev() == "develop"
        assert gitfs.git_dir(p.worktree) == spaced
        assert gitfs.head_name(spaced) == ("branch", "develop")
        code, err = call(p.root, "git commit --allow-empty -m x",
                         cwd=p.worktree)
        assert code == 10, (code, err)
        assert "commit_on_guarded" in err, err
        assert _real_commit(p.worktree), "git itself commits on develop here"
        assert _develop_sha(p.root) != base, "develop moved under the hook's 0"

        # the pointer with no space after the prefix: git refuses the file,
        # and the hook judges the place guarded, never an outer place's
        # branch
        (p.worktree / ".git").write_bytes(
            ("gitdir:" + str(admin) + "\n").encode("utf-8"))
        assert gitfs.worktree_root(p.worktree) == p.worktree
        pointer = gitfs.git_dir(p.worktree)
        assert pointer == p.worktree / ".git"
        assert gitfs.head_name(pointer) is None
        code, err = call(p.root, "git commit --allow-empty -m x",
                         cwd=p.worktree)
        assert code == 10, (code, err)
        assert "commit_on_guarded" in err, err
        # the pointer's own note and remedy: git refuses the file outright,
        # so the remedy is the repair, not git switch (the finding
        # fix-git-forms-C2-3)
        assert ".git at " + str(p.worktree) + \
            " is not a pointer in the form git writes" in err, err
        assert "gitdir: <path> and one newline" in err, err
        assert "git worktree repair" in err, err
        assert _abbrev() is None  # git refuses the file
    finally:
        (p.worktree / ".git").write_bytes(original_pointer)
        shutil.rmtree(spaced, ignore_errors=True)
        _reset_head(p.root, base)


def test_a_named_git_directory_with_an_unreadable_head_blocks(tmp_path):
    """A ``--git-dir`` whose ``HEAD`` is not in a form git writes blocks: the
    named git directory's branch is unknown, judged as a guarded one, and
    the reason says so (the finding widen-rules-order-r5-C1-1, whose
    confirmation drove ``_head_of_git_dir``'s ``None`` through an empty
    name, under which this very row read as a plain commit on an unguarded
    branch and develop moved). Break: ``_head_of_git_dir`` returning ``''
    for ``None``."""
    p = rule_projects.story_project(tmp_path)
    base = _develop_sha(p.root)
    _plant_head(p.root / ".git", link="refs/../DEVHEAD",
                files={"DEVHEAD": b"ref: refs/heads/develop\n"})
    command = (f"git --git-dir={p.root}/.git --work-tree={p.root} "
               "commit --allow-empty -m x")
    code, err = call(p.root, command, cwd=p.worktree)
    assert code == 10, err
    assert "commit_on_guarded" in err, err
    assert "is not in a form git writes" in err, err
    moved = subprocess.run(
        ["git", f"--git-dir={p.root}/.git", f"--work-tree={p.root}",
         "-c", "user.email=t@t", "-c", "user.name=T",
         "commit", "--allow-empty", "-m", "x"],
        cwd=str(p.root), capture_output=True, text=True, timeout=60,
    )
    assert moved.returncode == 0, moved.stderr
    assert _develop_sha(p.root) != base, "git itself commits on develop here"
    (p.root / ".git" / "HEAD").unlink()
    _reset_head(p.root, base)
    (p.root / ".git" / "DEVHEAD").unlink()


def test_a_story_worktrees_private_refs_do_not_speak(tmp_path):
    """The story worktree's own git directory may hold a private
    ``refs/heads`` file: with the story branch's file in the common
    directory made a symbolic ref to develop — what ``git symbolic-ref``
    writes — the hook answers unreadable for that ``HEAD``, the private id
    never speaks (the finding widen-rules-order-r5-C1-1), merge-guard blocks
    the commit, and the real git commits on develop. Break: the private
    directory sought before the common one."""
    p = rule_projects.story_project(tmp_path)
    base = _develop_sha(p.root)
    from vsdd.hooks.gitfs import git_dir as _gdir

    worktree_gitdir = _gdir(p.worktree)
    assert worktree_gitdir is not None
    subprocess.run(
        ["git", "-C", str(p.root), "symbolic-ref",
         f"refs/heads/story/{p.story}", "refs/heads/develop"],
        check=True, capture_output=True, timeout=60,
    )
    private_ref = worktree_gitdir / "refs" / "heads" / "story" / p.story
    private_ref.parent.mkdir(parents=True, exist_ok=True)
    private_ref.write_text(base + "\n", encoding="utf-8")
    abbreviated = subprocess.run(
        ["git", "-C", str(p.worktree), "rev-parse", "--abbrev-ref", "HEAD"],
        check=True, capture_output=True, text=True, timeout=60,
    ).stdout.strip()
    assert abbreviated == "develop", abbreviated
    code, err = call(p.root, "git commit --allow-empty -m x", cwd=p.worktree)
    assert code == 10, err
    assert "is not in a form git writes" in err, err
    assert _real_commit(p.worktree)
    assert _develop_sha(p.root) != base


def test_a_commondir_no_utf8_decoder_accepts_walks_the_place_past(tmp_path):
    """A nested ``src/.git`` whose ``commondir`` is a byte string no UTF-8
    decoder accepts: git walks past ``src`` — the commondir names a
    directory without ``objects/`` and ``refs/`` — while the hook's resolver
    takes ``src`` and judges the place's branch unreadable, a guarded one;
    no rule error is raised over the undecodable bytes (the finding
    widen-rules-order-r7-C1-2). Break: the decode-error fallback restored,
    under which the hook took ``src/.git`` for the repository and
    raised through the undecodable ``commondir``."""
    p = rule_projects.story_project(tmp_path)
    from vsdd.hooks import gitfs

    src = p.root / "src"
    src.mkdir(exist_ok=True)
    dot = src / ".git"
    (dot / "objects").mkdir(parents=True)
    (dot / "refs" / "heads").mkdir(parents=True)
    (dot / "HEAD").write_bytes(b"ref: refs/heads/develop\n")
    (dot / "commondir").write_bytes(b"../no\xffwhere\n")
    toplevel = subprocess.run(
        ["git", "-C", str(src), "rev-parse", "--show-toplevel"],
        check=True, capture_output=True, text=True, timeout=60,
    ).stdout.strip()
    assert Path(toplevel) == p.root
    assert gitfs.worktree_root(src) == src
    assert gitfs.is_git_directory(dot) is True
    assert gitfs.head_name(dot) is None
    code, err = call(p.root, "git commit --allow-empty -m x", cwd=src)
    assert code == 10, err
    assert "commit_on_guarded" in err, err
    assert "rule_error" not in err, err
    base = _develop_sha(p.root)
    assert _real_commit(src)
    assert _develop_sha(p.root) != base, "git commits on develop from src"


def test_ansi_c_command_string_refused_whole(tmp_path):
    """ORCH-2254: a shell handed a command string typed as, or holding, an
    unquoted ANSI-C part is refused whole with the arm's own code
    (`opaque_ansi_c`), for every caller, lifted by no grant, beside the
    rule's own per-segment answers and never in their place; nothing is
    decoded. The plain twin answers as today (the keeper of this file's
    list: the same two lines in plain quotes pass the arm, and the push
    behind them stays the push rule's)."""
    p = rule_projects.story_project(tmp_path)
    refused = "bash -c $'true\\ngit push --force origin main'"
    for agent in (None, IMPLEMENTER, "vsdd-factory:test-writer"):
        code, err = call(p.root, refused, cwd=p.worktree,
                         agent_type=agent or "")
        assert code == 10, (agent, err)
        assert "merge-guard/opaque_ansi_c" in err, (agent, err)
    # beside, never in their place: through the whole registry, the plain
    # .factory read joined to the marked command is the walls' answer, and
    # it prints beside the arm's.
    code, err = whole_registry(p.root, "bash -c $'true\\necho hi'; "
                                       "cd .factory && cat holdout/HS-001.md",
                               cwd=p.worktree)
    assert "merge-guard/opaque_ansi_c" in err, err
    assert "read-walls/stray_state_path" in err, err
    # the plain twin answers as on the base: the plain commit passes the
    # arm whole at the story worktree, the guarded commit joined to the
    # marked command is the commit rule's answer and prints beside the
    # arm's, and the arm itself is silent where the string is typed
    # plainly.
    for agent in (None, IMPLEMENTER, "vsdd-factory:test-writer"):
        code, err = call(p.root, "bash -c 'true\ngit commit -m x'",
                         cwd=p.worktree, agent_type=agent or "")
        assert code == 0, (agent, err)
        assert "merge-guard/opaque_ansi_c" not in err, (agent, err)
    code, err = call(p.root, "bash -c $'true\\necho hi' && "
                             "git commit --allow-empty -m x",
                     agent_type=IMPLEMENTER)
    assert "merge-guard/opaque_ansi_c" in err, err
    assert "commit_on_guarded" in err, err


# --- the narrow build pass's own cells (co-final-product-483-r2) -------------
#
# The clause the walk's return lays behind a refused push's reason (the
# ruling (P1)), and today's push sentence it stands behind; both word for
# word. Every text handed to the hook below is a kept row's or a landed
# cell's, byte for byte.

CFP483_TODAY = "git push writes develop, a guarded branch (guarded: develop, develop)."
CFP483_CLAUSE = " This push was read out of a word of a git commit command: if it is text of the commit message and not meant to run, pass the message from a file (git commit -F <file>) or through a here-document whose delimiter is quoted."


def cfp483_probe(root, command: str, caller: str, cwd=None):
    """The kept probe's ask (probe375.py): the real hook entry with the whole
    registry. The payload starts as the recorded main session's
    (``PreToolUse/bash-main.json``), which carries no agent type and no agent
    id; both are set only where the caller is not the main session. The
    helper of the round's own cells, where the landed helpers above ask
    otherwise."""
    from tests.hooks.runner_helpers import payload as recorded_payload

    payload = recorded_payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(cwd if cwd is not None else root)
    payload["tool_input"] = {"command": command}
    if caller != "main":
        payload["agent_type"] = caller
        payload["agent_id"] = "probe"
    code, _out, err = run_hook(payload, "gate", env=base_env(root))
    return code, err


def cfp483_landed_ask(root, command: str, agent: str, cwd):
    """The landed row's own ask (test_fix_shell_interior_quoting.py's
    verdict): the real hook entry with the whole registry, the caller named
    in the payload."""
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "session_id": "sess-cfp483-r2",
        "agent_type": agent,
        "cwd": str(cwd),
        "tool_input": {"command": command},
    }
    code, _out, err = run_hook(payload, "gate", env=base_env(root))
    return code, err


def cfp483_push_why(err: str):
    """The ``Why:`` line of the push's block, whole."""
    return next(line for line in err.splitlines()
                if line.startswith("Why: ") and "git push writes" in line)


def test_the_backticked_note_row_gains_the_clause_behind_todays_sentence(tmp_path):
    """The third world's kept row c1-2-quoted-message-with-a-backticked-note,
    byte for byte, for the three callers through the whole registry as the
    kept probe asks it: the push's block's ``Why:`` line is today's sentence,
    one blank, and the clause's whole sentence, the line compared whole; the
    builders' refusal beside it for the two agents stands without the clause;
    the clause stands once in the answer (the ruling (P5)(a))."""
    p = rule_projects.story_project(tmp_path)
    command = ("git commit -m 'fix: two things\n\n1) the branch"
               "\n2) run `git push origin develop` later'")
    for caller in ("main", "vsdd-factory:implementer", "vsdd-factory:test-writer"):
        code, err = cfp483_probe(p.root, command, caller, cwd=p.worktree)
        assert code == 10, (caller, err)
        assert "merge-guard/push_to_guarded" in err, (caller, err)
        why = [line for line in err.splitlines() if line.startswith("Why: ")]
        assert cfp483_push_why(err) == f"Why: {CFP483_TODAY}{CFP483_CLAUSE}", (caller, err)
        assert err.count(CFP483_CLAUSE) == 1, (caller, err)
        if caller != "main":
            assert "bash-git/family_not_granted" in err, (caller, err)
            assert (f"Why: the row does not grant the family git-push "
                    f"(row {caller}).") in why, (caller, err)
            assert not any(CFP483_CLAUSE in line for line in why
                           if "family git-push" in line), (caller, err)


def test_the_two_message_ways_pass_for_three_callers(tmp_path):
    """The kept rows c1-2-the-same-message-through-a-here-document and
    c1-2-the-same-message-from-a-file, byte for byte, for the three callers
    through the whole registry as the kept probe asks it: exit 0 and no
    block (the ruling (P5)(b); the ways are for the message alone)."""
    p = rule_projects.story_project(tmp_path)
    here_document = ('git commit -m "$(cat <<\'EOF\'\nfix: two things\n\n'
                     '1) the branch\n2) run `git push origin develop` later'
                     '\nEOF\n)"')
    from_file = "git commit -F MSG.txt"
    for command in (here_document, from_file):
        for caller in ("main", "vsdd-factory:implementer",
                       "vsdd-factory:test-writer"):
            code, err = cfp483_probe(p.root, command, caller, cwd=p.worktree)
            assert code == 0, (command, caller, err)
            assert "Why:" not in err, (command, caller, err)


def test_refused_pushes_outside_a_commits_word_keep_todays_sentence(tmp_path):
    """The clause is absent where no commit's word is read: the typed push of
    the landed ::test_push_forms cell and the push in the echo of the landed
    ::test_opaque cell at the story project's root, and the note typed
    unquoted of the landed ::test_commit_message_punctuation_is_message_text
    cell at the story worktree — each exit 10 with the push's code, its
    ``Why:`` line today's sentence whole, and the clause's first words
    nowhere in the answer (the ruling (P5)(c))."""
    p = rule_projects.story_project(tmp_path)
    typed_push = "git push origin develop"
    echo_push = "echo $(git push origin develop)"
    for command in (typed_push, echo_push):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
        assert "push_to_guarded" in err, (command, err)
        assert cfp483_push_why(err) == f"Why: {CFP483_TODAY}", (command, err)
        assert "This push was read out of" not in err, (command, err)
    unquoted_note = ("git commit -m fix: two things\n\n"
                     "1) the branch\n2) run `git push origin develop` later")
    code, err = call(p.root, unquoted_note, cwd=p.worktree)
    assert code == 10, (unquoted_note, err)
    assert "push_to_guarded" in err, (unquoted_note, err)
    assert cfp483_push_why(err) == f"Why: {CFP483_TODAY}", (unquoted_note, err)
    assert "This push was read out of" not in err, (unquoted_note, err)


def test_a_real_push_read_out_of_the_commits_word_is_refused_with_the_clause(tmp_path):
    """The landed row n-nested-push of test_fix_shell_interior_quoting.py::
    test_refusal_returns_for_every_mechanism_of_the_second_round, byte for
    byte, for the main session from the story worktree: exit 10 with
    merge-guard/push_to_guarded and bash-git/git_push_force, and the push's
    ``Why:`` line today's sentence and the clause: it stays refused, with
    the clause (the ruling (P5)(d))."""
    p = rule_projects.story_project(tmp_path)
    command = ('git commit -m "$(printf \'%s\' "$(echo "(wip")")" && '
               'git push --force origin develop && echo "pushed)"')
    code, err = cfp483_landed_ask(p.root, command, "main", cwd=p.worktree)
    assert code == 10, (command, err)
    assert "merge-guard/push_to_guarded" in err, (command, err)
    assert "bash-git/git_push_force" in err, (command, err)
    assert cfp483_push_why(err) == f"Why: {CFP483_TODAY}{CFP483_CLAUSE}", (command, err)


def test_a_refused_commit_behind_a_cd_gains_no_clause(tmp_path):
    """The landed ::test_a_cd_in_an_unreadable_segment_moves_it text whose
    message substitution holds a ``cd`` to the project's root and a commit
    there, built as the landed cell builds it: exit 10 with
    merge-guard/commit_on_guarded, and the clause's first words nowhere in
    the answer (the ruling (P5)(e))."""
    p = rule_projects.story_project(tmp_path)
    command = 'git commit -m "$(cd ' + str(p.root) + ' && git commit -m y)"'
    code, err = call(p.root, command, cwd=p.worktree)
    assert code == 10, (command, err)
    assert "merge-guard/commit_on_guarded" in err, (command, err)
    assert "This push was read out of" not in err, (command, err)


def test_no_clause_where_the_guard_refuses_the_commit_itself(tmp_path):
    """The same landed text of the row n-nested-push for the main session
    from the project's root, as its landed cell asks it: exit 10 with
    merge-guard/push_to_guarded, merge-guard/commit_on_guarded and
    bash-git/git_push_force, the push's ``Why:`` line today's sentence
    whole, and the clause's first words nowhere in the answer (the ruling
    (P5)(f))."""
    p = rule_projects.story_project(tmp_path)
    command = ('git commit -m "$(printf \'%s\' "$(echo "(wip")")" && '
               'git push --force origin develop && echo "pushed)"')
    code, err = cfp483_landed_ask(p.root, command, "main", cwd=p.root)
    assert code == 10, (command, err)
    assert "merge-guard/push_to_guarded" in err, (command, err)
    assert "merge-guard/commit_on_guarded" in err, (command, err)
    assert "bash-git/git_push_force" in err, (command, err)
    assert cfp483_push_why(err) == f"Why: {CFP483_TODAY}", (command, err)
    assert "This push was read out of" not in err, (command, err)
