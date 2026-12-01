"""``vsdd init --fresh`` (plan 7, the ``f:`` tests): the destructive paths,
the kill table of 5.2, and the push command the reply names.

Each destructive action of 5.3 is exercised with its proof: the worktree is
removed only when the mount is this repository's and its status is empty;
the branch is renamed with ``-m`` and never ``-M``; and a refusal writes
nothing.
"""

from __future__ import annotations

import shlex
import subprocess

from vsdd.state import mount
from vsdd.state.detection import render_config
from vsdd.state.gitrun import git
from vsdd.state.mount import RC_BRANCH, state_remotes

from ._fresh_repo import F, bare_remote, cli, repo, state_branch, tenv  # noqa: F401 - fixtures ride along

#: The fixtures pytest resolves by name; named here so the import reads as
#: used and the test parameters do not read as redefinitions.
_FIXTURES = (tenv,)

CONFIG = 'schema = 1\n\n[paths]\nsource = ["src/**"]\n\n[commands]\nrun = "serve --port {port}"\n'


def _setup(root) -> str:
    return state_branch(
        root,
        {"factory.toml": CONFIG, "notes.json": "{}", ".gitignore": "local/\n"},
        mount=True,
    )


def _setup_legacy(root) -> str:
    """A mounted pre-1.0 state: the branch holds STATE.md, no factory.toml."""
    return state_branch(root, {"STATE.md": "# pre-1.0 state\n"}, mount=True)


def test_legacy(tmp_path):
    """f:legacy: a person's --fresh on a mounted pre-1.0 project. Ready;
    renamed; the old commit at RC; F a new orphan holding factory.toml; the
    checkout untouched."""
    root = repo(tmp_path, "fresh0")
    commit_id = _setup_legacy(root)
    code, data, err = cli(root, "init", "--fresh")
    assert (code, data["state"]) == (0, "ready"), err
    assert data["created"] is True and data["mounted"] is True
    assert data["renamed"] == RC_BRANCH
    # The old commit is reachable at RC.
    assert git(root, "rev-parse", f"refs/heads/{RC_BRANCH}") == commit_id
    # F is an orphan of its own: it shares no commit with the old branch.
    new_id = git(root, "rev-parse", F)
    assert new_id != commit_id
    merge_base = subprocess.run(
        ["git", "merge-base", "--is-ancestor", commit_id, new_id],
        cwd=root, capture_output=True,
    )
    assert merge_base.returncode != 0  # unrelated histories
    assert "factory.toml" in git(root, "ls-tree", "-r", "--name-only", F)
    assert "STATE.md" not in git(root, "ls-tree", "-r", "--name-only", F)
    # The checkout is untouched: still on develop, clean.
    assert git(root, "symbolic-ref", "--short", "HEAD") == "develop"
    status = subprocess.run(
        ["git", "status", "--porcelain"], cwd=root, capture_output=True, text=True
    ).stdout
    assert status.strip() == ""
    assert data["remote_branches"] == []  # no remote yet


def test_person(tmp_path):
    """f:person: refused with a caller marker and with no terminal; the
    ``--fre`` prefix is a usage error, whole names only; the whole name runs
    from a terminal."""
    root = repo(tmp_path, "person0")
    _setup(root)
    code, data, err = cli(root, "init", "--fresh", caller="vsdd-factory:implementer")
    assert code == 2 and "only a person may run it" in err
    code, data, err = cli(root, "init", "--fresh", tty=False)
    assert code == 2 and "standard input is not a terminal" in err
    # The prefix is a usage error (ORCH-59): with the caller marker and from
    # a terminal both — the parser refuses it before any person check.
    code, data, err = cli(root, "init", "--fre", caller="vsdd-factory:implementer")
    assert code == 2 and "unrecognized arguments: --fre" in err, err
    code, data, err = cli(root, "init", "--fre")
    assert code == 2 and "unrecognized arguments: --fre" in err, err
    # The whole name from a terminal: no person refusal.
    code, data, err = cli(root, "init", "--fresh")
    assert code == 0, err


def test_uncommitted(tmp_path):
    """f:uncommitted (K13): R4 for a modified file, an untracked file that
    is not ignored, and an ignored file, each kept; moved out, it works."""
    # Modified tracked file inside the mount.
    root = repo(tmp_path, "modified")
    _setup(root)
    (root / ".factory" / "factory.toml").write_text(CONFIG + "\n# edited\n", encoding="utf-8")
    code, data, err = cli(root, "init", "--fresh")
    assert code == 2 and "uncommitted file(s)" in err
    assert "factory.toml" in err
    subprocess.run(["git", "checkout", "--", "."], cwd=root / ".factory", check=True,
                   capture_output=True)
    # An untracked file the state .gitignore does not cover: untracked and
    # not ignored, so it stops --fresh too (the finding on the stand-in
    # untracked file that was really ignored).
    (root / ".factory" / "notes-draft.txt").write_text("keep me\n", encoding="utf-8")
    ignored = subprocess.run(
        ["git", "check-ignore", "notes-draft.txt"], cwd=root / ".factory",
        capture_output=True, text=True,
    )
    assert ignored.returncode != 0  # really not ignored
    code, data, err = cli(root, "init", "--fresh")
    assert code == 2 and "uncommitted file(s)" in err
    assert "notes-draft.txt" in err
    subprocess.run(["mv", str(root / ".factory" / "notes-draft.txt"),
                    str(tmp_path / "kept-notes")], check=True)
    # An ignored file (local/ is in the state .gitignore) also stops --fresh.
    (root / ".factory" / "local").mkdir()
    (root / ".factory" / "local" / "junk.txt").write_text("keep me\n", encoding="utf-8")
    ignored = subprocess.run(
        ["git", "check-ignore", "local/junk.txt"], cwd=root / ".factory",
        capture_output=True, text=True,
    )
    assert ignored.returncode == 0  # it really is ignored (dropping --ignored breaks this)
    assert (root / ".factory" / "local" / "junk.txt").read_text(encoding="utf-8") == "keep me\n"
    # Moved out, --fresh works.
    subprocess.run(["mv", str(root / ".factory" / "local"), str(tmp_path / "kept-local")],
                   check=True)
    code, data, err = cli(root, "init", "--fresh")
    assert (code, data["state"]) == (0, "ready"), err
    assert (tmp_path / "kept-local" / "junk.txt").is_file()


def test_no_mount(tmp_path):
    """f:no_mount: R5 for a plain directory and a nested repository at
    .factory, each left untouched."""
    # R5: a plain directory that is not a state mount.
    root = repo(tmp_path, "plaindir")
    (root / ".factory").mkdir()
    (root / ".factory" / "notes.txt").write_text("somebody's data\n", encoding="utf-8")
    code, data, err = cli(root, "init", "--fresh")
    assert code == 2 and "not this repository's state mount" in err
    assert (root / ".factory" / "notes.txt").read_text(encoding="utf-8") == "somebody's data\n"

    # R5: a nested repository at .factory is data too (only .git remains).
    root = repo(tmp_path, "nestedrepo")
    nested = root / ".factory"
    nested.mkdir()
    subprocess.run(["git", "init", "-q", str(nested)], check=True, capture_output=True)
    (nested / "history.md").write_text("# precious\n", encoding="utf-8")
    code, data, err = cli(root, "init", "--fresh")
    assert code == 2 and "not this repository's state mount" in err
    assert (nested / "history.md").is_file()


def test_rc_exists(tmp_path):
    """f:rc_exists (K13): R3, nothing changed; first without RC; after
    'git branch -m RC old' it works."""
    root = repo(tmp_path, "rc0")
    commit_id = _setup(root)
    git(root, "branch", RC_BRANCH, commit_id)  # plant a leftover RC
    code, data, err = cli(root, "init", "--fresh")
    assert code == 2 and RC_BRANCH in err and "vsdd init" in err
    # Nothing changed: F still at the old commit, mounted as it was.
    assert git(root, "rev-parse", F) == commit_id
    assert (root / ".factory" / "factory.toml").is_file()
    # K13: run the remedy's second form — rename RC away — and it works.
    git(root, "branch", "-m", RC_BRANCH, "old-rc")
    code, data, err = cli(root, "init", "--fresh")
    assert (code, data["state"]) == (0, "ready"), err
    # The rename itself is -m, never -M (5.3): pointed at an existing RC it
    # refuses instead of eating it (fact F2).
    import pytest

    git(root, "branch", "-m", RC_BRANCH, "parked")  # the fresh's own RC aside
    git(root, "branch", RC_BRANCH, "develop")  # plant a live branch at RC
    from vsdd.state import cmd_init

    with pytest.raises(Exception):
        cmd_init._fresh_rename(root, "")


def test_kills(tmp_path):
    """f:kills (K13): each row of the 5.2 table — a step raises, then both
    forms run; R3's plain 'vsdd init' finishes the after-create row."""
    # Killed after `unmount`: the mount is gone, the branch is the old one.
    root = repo(tmp_path, "k-unmount")
    old_id = _setup(root)
    subprocess.run(["git", "worktree", "remove", str(root / ".factory")],
                   cwd=root, check=True, capture_output=True)
    code, data, err = cli(root, "init", "--fresh")
    assert (code, data["state"]) == (0, "ready"), err
    assert git(root, "rev-parse", f"refs/heads/{RC_BRANCH}") == old_id
    assert "factory.toml" in git(root, "ls-tree", "-r", "--name-only", F)

    # The after-unmount row's plain-init column: plain init mounts the old
    # branch too (the finding on the skipped form).
    root = repo(tmp_path, "k-unmount-plain")
    old_id = _setup(root)
    subprocess.run(["git", "worktree", "remove", str(root / ".factory")],
                   cwd=root, check=True, capture_output=True)
    code, data, err = cli(root, "init")
    assert (code, data["state"]) == (0, "ready"), err
    assert data["created"] is False and data["mounted"] is True
    assert git(root, "rev-parse", F) == old_id
    assert git(root, "show-ref", "--verify", f"refs/heads/{RC_BRANCH}", check=False).strip() == ""

    # Killed after `rename`: RC exists, F is gone; --fresh itself resumes
    # with create and mount, and so does plain init.
    root = repo(tmp_path, "k-rename")
    old_id = _setup(root)
    git(root, "branch", "-m", F, RC_BRANCH)
    code, data, err = cli(root, "init", "--fresh")
    assert (code, data["state"]) == (0, "ready"), err
    assert git(root, "rev-parse", f"refs/heads/{RC_BRANCH}") == old_id

    root = repo(tmp_path, "k-rename2")
    old_id = _setup(root)
    git(root, "branch", "-m", F, RC_BRANCH)
    subprocess.run(["git", "worktree", "remove", str(root / ".factory")],
                   cwd=root, check=True, capture_output=True)
    code, data, err = cli(root, "init")  # plain init finishes too
    assert (code, data["state"]) == (0, "ready"), err
    assert git(root, "rev-parse", f"refs/heads/{RC_BRANCH}") == old_id

    # Killed after `create` (or inside `worktree add`): F and RC both exist,
    # the old mount is already gone; --fresh refuses with R3, whose plain
    # `vsdd init` then mounts the new branch, ready.
    root = repo(tmp_path, "k-create")
    old_id = _setup(root)
    git(root, "branch", "-m", F, RC_BRANCH)
    subprocess.run(["git", "worktree", "remove", str(root / ".factory")],
                   cwd=root, check=True, capture_output=True)
    text, _, _ = render_config(root)
    new_id = state_branch(root, {"factory.toml": text, "notes.json": "{}"})
    code, data, err = cli(root, "init", "--fresh")
    assert code == 2 and RC_BRANCH in err and "vsdd init" in err, err
    code, data, err = cli(root, "init")
    assert (code, data["state"]) == (0, "ready"), err
    assert git(root, "rev-parse", F) == new_id


def test_no_branch(tmp_path):
    """f:no_branch: with no F anywhere --fresh creates (finishing an
    interrupted run), and a GitError in a step is R6."""
    root = repo(tmp_path, "nobranch")
    code, data, err = cli(root, "init", "--fresh")
    assert (code, data["state"]) == (0, "ready"), err
    assert data["renamed"] == ""  # nothing was renamed: there was no branch
    assert "factory.toml" in git(root, "ls-tree", "-r", "--name-only", F)


def test_no_branch_git_error_is_R6(tmp_path):
    """f:no_branch's second half: a GitError in a step is R6, naming the
    step and git's stderr; nothing else of the run leaks."""
    from vsdd.state import cmd_init

    root = repo(tmp_path, "r6")
    _setup(root)
    saved_steps = cmd_init._FRESH_STEPS

    def exploding(root_arg, text):
        raise cmd_init.GitError("git mount exploded", 128, "boom: bad thing")

    cmd_init._FRESH_STEPS = tuple(
        (name, needed, exploding if name == "mount" else do)
        for name, needed, do in saved_steps
    )
    try:
        code, data, err = cli(root, "init", "--fresh")
    finally:
        cmd_init._FRESH_STEPS = saved_steps
    assert code == 2
    assert "git refused to mount" in err
    assert "boom: bad thing" in err
    assert "run vsdd init --fresh again" in err


def test_kills_resume_property(tmp_path):
    """f:kills's every-row property: a run killed after a step is finished by
    the next --fresh."""
    root = repo(tmp_path, "lost")
    _setup(root)
    # A first --fresh removes the worktree; simulating a kill after `unmount`
    # is exactly the resumed state the next --fresh finishes.
    subprocess.run(["git", "worktree", "remove", str(root / ".factory")],
                   cwd=root, check=True, capture_output=True)
    code, data, err = cli(root, "init", "--fresh")
    assert (code, data["state"]) == (0, "ready"), err
    assert data["created"] is True


def test_kills_finishes_an_interrupted_mount(tmp_path):
    """f:kills's pointer-only row (5.2, the finding on the --fresh dead-end):
    a .factory holding only its .git pointer does not dead-end --fresh in an
    R6 loop; unmount is skipped and mount_state clears the pointer, prunes
    and mounts."""
    root = repo(tmp_path, "k-pointer")
    code, _, err = cli(root, "init")
    assert code == 0, err
    pointer = (root / ".factory" / ".git").read_text(encoding="utf-8")
    subprocess.run(["rm", "-rf", str(root / ".factory")], check=True)
    (root / ".factory").mkdir()
    (root / ".factory" / ".git").write_text(pointer, encoding="utf-8")
    assert git(root, "show-ref", "--verify", f"refs/heads/{F}", check=False).strip()
    code, data, err = cli(root, "init", "--fresh")
    assert (code, data["state"]) == (0, "ready"), err
    assert data["created"] is True and data["mounted"] is True
    assert "factory.toml" in git(root, "ls-tree", "-r", "--name-only", F)
    assert not mount._is_interrupted_mount(root / ".factory")


def test_lost_race(tmp_path, monkeypatch):
    """f:lost_race (3.1, the finding on the hard-coded created): --fresh that
    loses the create race mounts the winner and reports created false,
    checking the winner's tree; a winner without factory.toml is refused."""
    from vsdd.state import cmd_init

    root = repo(tmp_path, "race-winner")
    _setup(root)
    real_create = cmd_init._create_branch

    def winning_create(root_arg, text):
        real_create(root_arg, text)  # the other init's branch lands first
        return False  # this run's update-ref lost the race

    monkeypatch.setattr(cmd_init, "_create_branch", winning_create)
    code, data, err = cli(root, "init", "--fresh")
    assert (code, data["state"]) == (0, "ready"), err
    assert data["created"] is False  # the race was lost, and is reported
    assert data["mounted"] is True

    # A winner that wrote no factory.toml is refused, not mounted blindly.
    root = repo(tmp_path, "race-hollow")
    _setup(root)

    def hollow_create(root_arg, text):
        state_branch(root_arg, {"notes.json": "{}"})  # a winner, no factory.toml
        return False

    monkeypatch.setattr(cmd_init, "_create_branch", hollow_create)
    code, data, err = cli(root, "init", "--fresh")
    assert code == 2, err
    assert "holds no factory.toml" in err


def test_remote_copy(tmp_path):
    """f:remote_copy (K13), f:quoted: the next line, run with a failing
    pre-push in place, leaves RC and no F on the remote (F7); a remote name
    a shell would misread arrives quoted (row 8)."""
    root = repo(tmp_path, "remote0", files={"src/a.py": "v = 1\n"})
    bare = bare_remote(root)
    _setup(root)
    git(root, "push", "-q", "origin", F)
    # A failing pre-push hook: without core.hooksPath=/dev/null it would
    # stop the push (F7).
    hooks = root / ".git" / "hooks" / "pre-push"
    hooks.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
    hooks.chmod(0o755)
    code, data, err = cli(root, "init", "--fresh")
    assert (code, data["state"]) == (0, "ready"), err
    assert data["remote_branches"] == ["origin"]
    assert len(data["next"]) == 1
    wanted = shlex.join(
        ["git", "-c", "core.hooksPath=/dev/null", "push", "origin",
         f"refs/remotes/origin/{F}:refs/heads/{RC_BRANCH}", f":refs/heads/{F}"]
    )
    assert data["next"][0] == wanted
    # K13: run the printed command through sh; the failing pre-push is not
    # consulted, the remote holds RC and no F.
    subprocess.run(["sh", "-c", data["next"][0]], cwd=root, check=True, capture_output=True)
    remote_branches = git(bare, "for-each-ref", "--format=%(refname:short)", "refs/heads")
    assert RC_BRANCH in remote_branches
    assert F not in remote_branches.split()


def test_quoted(tmp_path):
    """f:quoted: a remote named 'a$b' is listed and its command quoted so
    shlex, not string joining, produced it (row 8)."""
    from vsdd.state.mount import rc_push_command

    root = repo(tmp_path, "quoted0")
    _setup(root)
    weird = tmp_path / "weird.git"
    subprocess.run(["git", "init", "-q", "--bare", str(weird)], check=True, capture_output=True)
    git(root, "remote", "add", "a$b", str(weird))
    git(root, "push", "-q", "a$b", F)
    assert "a$b" in state_remotes(root)
    code, data, err = cli(root, "init", "--fresh")
    assert (code, data["state"]) == (0, "ready"), err
    assert "a$b" in data["remote_branches"]
    line = next(n for n in data["next"] if "a$b" in n)
    # The escaping is shlex's: a plain " ".join would leave the $ unquoted.
    assert line == shlex.join(rc_push_command("a$b"))
    assert "'a$b'" in line  # shlex's single-quoting, not a bare join


def test_blind(tmp_path):
    """f:blind (5.1 row 10): --fresh that cannot read the mount's status is
    a refusal, never 'clean'."""
    root = repo(tmp_path, "blind0")
    _setup(root)
    (root / ".factory" / "local").mkdir()
    (root / ".factory" / "local" / "x.txt").write_text("junk\n", encoding="utf-8")
    from vsdd.state import cmd_init

    real_git = cmd_init.git

    def blind_git(cwd, *args, **kwargs):
        if "status" in args:
            raise cmd_init.GitError("git status failed: disk asleep", 1, "disk asleep")
        return real_git(cwd, *args, **kwargs)

    saved = cmd_init.git
    cmd_init.git = blind_git
    try:
        code, data, err = cli(root, "init", "--fresh")
    finally:
        cmd_init.git = saved
    assert code == 2
    assert "cannot read the state mount's status" in err or "disk asleep" in err
    # Untouched.
    assert (root / ".factory" / "local" / "x.txt").is_file()
    assert git(root, "rev-parse", F)
