"""The five conditions by file reads only, the mount and the git helper
(state-core.md 3.3; topics/state-directory.md)."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from vsdd.state import mount
from vsdd.state.gitrun import GitError, git

from ._repo import make_project


def _write_state_toml(root: Path) -> None:
    state = root / ".factory"
    state.mkdir(exist_ok=True)
    (state / "factory.toml").write_text("schema = 1\n", encoding="utf-8")


def test_detect_five_conditions(tmp_path):
    root = tmp_path / "p"
    root.mkdir()
    assert mount.detect(root) == "none"
    state = root / ".factory"
    state.mkdir()
    (state / "STATE.md").write_text("# old\n", encoding="utf-8")
    assert mount.detect(root) == "legacy"
    _write_state_toml(root)
    assert mount.detect(root) == "partial"  # factory.toml is there, the mount test fails
    # An invalid factory.toml is still ready once the mount test passes: the
    # mount test reads the worktree's HEAD file, not the configuration.
    git(root, "init", "-q", "-b", "develop")
    git(root, "config", "user.email", "t@e.st")
    git(root, "config", "user.name", "T")
    (root / "README.md").write_text("# p\n", encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "x")
    state.rename(root / "aside")  # the mount replaces the plain directory
    git(root, "worktree", "add", "-q", "--detach", str(state), "HEAD")
    (state / "factory.toml").write_text("schema = not-one\n", encoding="utf-8")
    # Point HEAD at the state branch name so the mount test sees it.
    pointer = (state / ".git").read_text(encoding="utf-8").strip()
    gitdir = Path(pointer.split("gitdir: ", 1)[1])
    if not gitdir.is_absolute():
        gitdir = state / gitdir
    (gitdir / "HEAD").write_text("ref: refs/heads/factory-artifacts\n", encoding="utf-8")
    assert (state / "factory.toml").is_file()  # the invalid file is on disk
    assert mount.detect(root) == "ready"
    assert mount.mounted(root) is True
    # State exists but is not mounted.
    plain = tmp_path / "q"
    plain.mkdir()
    git(plain, "init", "-q", "-b", "develop")
    (plain / ".git" / "refs" / "heads").mkdir(parents=True, exist_ok=True)
    (plain / ".git" / "refs" / "heads" / "factory-artifacts").write_text(
        "0123456789abcdef0123456789abcdef01234567\n", encoding="utf-8"
    )
    assert mount.detect(plain) == "unmounted"


def test_detect_reads_files_only(tmp_path, monkeypatch):
    """No git on PATH: detect runs on loose files and packed-refs alone."""
    root = tmp_path / "r"
    root.mkdir()
    git(root, "init", "-q", "-b", "develop")
    (root / ".git" / "packed-refs").write_text(
        "# pack-refs with: peeled fully-peeled sorted \n"
        "0123456789abcdef0123456789abcdef01234567 refs/heads/factory-artifacts\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("PATH", str(tmp_path / "no-bin"))
    monkeypatch.delenv("GITORIAL", raising=False)
    assert mount.detect(root) == "unmounted"
    assert mount.detect(tmp_path / "nothing") == "none"


def test_git_raises_with_stderr(tmp_path):
    root = tmp_path / "g"
    root.mkdir()
    git(root, "init", "-q")
    with pytest.raises(GitError) as raised:
        git(root, "rev-parse", "--verify", "definitely-not-a-ref^{commit}")
    assert raised.value.returncode != 0
    assert raised.value.stderr.strip()
    # Without check, a non-zero exit is not an error.
    out = git(root, "rev-parse", "--verify", "definitely-not-a-ref^{commit}", check=False)
    assert out == ""


def test_git_timeout(tmp_path):
    root = tmp_path / "h"
    root.mkdir()
    git(root, "init", "-q")
    with pytest.raises(GitError) as raised:
        git(root, "fsck", timeout=0)
    assert raised.value.returncode == 124


def test_ensure_excludes_is_idempotent(tmp_path):
    root = tmp_path / "e"
    root.mkdir()
    git(root, "init", "-q", "-b", "develop")
    mount.ensure_excludes(root)
    exclude = root / ".git" / "info" / "exclude"
    once = exclude.read_text(encoding="utf-8")
    assert ".factory/" in once and ".worktrees/" in once
    mount.ensure_excludes(root)
    assert exclude.read_text(encoding="utf-8") == once


def test_ensure_excludes_repairs_a_missing_trailing_newline(tmp_path):
    """An exclude file whose last line has no newline must not glue the
    appended pattern onto it ('*.log' becoming '*.log.factory/')."""
    root = tmp_path / "n"
    root.mkdir()
    git(root, "init", "-q", "-b", "develop")
    exclude = root / ".git" / "info" / "exclude"
    exclude.write_text("# one\n*.log", encoding="utf-8")
    mount.ensure_excludes(root)
    text = exclude.read_text(encoding="utf-8")
    assert "*.log\n" in text
    assert "*.log.factory/" not in text
    assert ".factory/\n" in text and ".worktrees/\n" in text
    # The write went through a temporary file: no leftover sits beside it.
    assert sorted(p.name for p in exclude.parent.iterdir()) == ["exclude"]


def test_ensure_excludes_keeps_bytes_that_are_not_utf8(tmp_path):
    """m:ensure_excludes (finding WR-init-detect-C2-1): a .git/info/exclude
    that is not UTF-8 keeps every byte the person wrote, and the two lines
    are appended once — the file is read and written as bytes, never read as
    empty because its decoding failed."""
    root = tmp_path / "u"
    root.mkdir()
    git(root, "init", "-q", "-b", "develop")
    exclude = root / ".git" / "info" / "exclude"
    own = b"# my own ignores\nsecret-caf\xe9.txt\n*.log\n"
    exclude.write_bytes(own)
    mount.ensure_excludes(root)
    after = exclude.read_bytes()
    assert after.startswith(own)
    assert after.count(b".factory/") == 1
    assert after.count(b".worktrees/") == 1
    # And again on the bytes file: appended once, never rewritten empty.
    mount.ensure_excludes(root)
    assert exclude.read_bytes() == after


def test_ensure_excludes_starts_where_there_is_no_exclude(tmp_path):
    """m:ensure_excludes (finding widen-init-detect-r3-C1-2): a repository
    with no .git/info/exclude at all — `git init --template=`, or the file
    deleted — still gets the three lines, and nothing is left of the
    temporary. The third line is the walled spike's (SW-6, finding
    WR-spike-walled-3)."""
    root = tmp_path / "g"
    root.mkdir()
    git(root, "init", "-q", "--template=", "-b", "develop")
    exclude = root / ".git" / "info" / "exclude"
    assert not exclude.exists()  # the case: no exclude came from a template
    mount.ensure_excludes(root)
    assert exclude.read_bytes() == b".factory/\n.worktrees/\n.claude/worktrees/\n"
    # The write went through a temporary file: no leftover sits beside it.
    assert sorted(p.name for p in exclude.parent.iterdir()) == ["exclude"]


def test_mount_state_raises_outside_a_repository(tmp_path):
    root = tmp_path / "m"
    root.mkdir()
    with pytest.raises(GitError):
        mount.mount_state(root)


def test_git_ignores_inherited_repository_variables(tmp_path):
    """GIT_DIR and friends from the environment must not redirect cwd
    (finding S3R-state-core-24)."""
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    git(elsewhere, "init", "-q", "-b", "main")
    root = tmp_path / "r"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    old_environ = dict(os.environ)
    try:
        os.environ["GIT_DIR"] = str(elsewhere / ".git")
        os.environ["GIT_WORK_TREE"] = str(elsewhere)
        located = git(root, "rev-parse", "--absolute-git-dir")
    finally:
        os.environ.clear()
        os.environ.update(old_environ)
    assert Path(located) == (root / ".git").resolve()


def test_git_maps_missing_binary_to_giterror(tmp_path, monkeypatch):
    """A missing git raises GitError, not FileNotFoundError."""
    root = tmp_path / "g"
    root.mkdir()
    monkeypatch.setenv("PATH", str(tmp_path / "empty-bin"))
    with pytest.raises(GitError) as raised:
        git(root, "status")
    assert raised.value.returncode == 127


def test_git_timeout_decodes_stderr(tmp_path):
    root = tmp_path / "t"
    root.mkdir()
    git(root, "init", "-q")
    with pytest.raises(GitError) as raised:
        git(root, "fsck", timeout=0)
    message = str(raised.value)
    assert "b'" not in message and 'b"' not in message
    assert raised.value.returncode == 124


def test_mount_state_survives_a_registered_but_missing_worktree(tmp_path):
    """A worktree add killed halfway leaves a registered worktree whose
    directory moved aside; the next mount prunes and retries."""
    root = make_project(tmp_path / "p")
    # The person moved the half-built .factory aside: registration dangles.
    subprocess.run(["rm", "-rf", str(root / ".factory")], check=True)
    mount.mount_state(root)  # would raise 'missing but already registered'
    assert mount.mounted(root) is True


def test_mount_state_finishes_an_interrupted_pointer(tmp_path):
    """A .factory holding only its own .git pointer is an interrupted mount:
    it is cleared and the worktree is added again."""
    root = make_project(tmp_path / "q")
    pointer = (root / ".factory" / ".git").read_text(encoding="utf-8")
    subprocess.run(["rm", "-rf", str(root / ".factory")], check=True)
    (root / ".factory").mkdir()
    (root / ".factory" / ".git").write_text(pointer, encoding="utf-8")
    mount.mount_state(root)
    assert mount.mounted(root) is True
    assert (root / ".factory" / "factory.toml").is_file()


def test_mount_state_never_removes_a_nested_repository(tmp_path):
    """A .factory whose only entry is a .git DIRECTORY is a repository of its
    own: not an interrupted mount, never removed (finding
    S3R-state-core-C1-1 — the rmtree ate a nested repository's history)."""
    root = make_project(tmp_path / "n")
    nested = root / ".factory"
    pointer = (nested / ".git").read_text(encoding="utf-8")
    subprocess.run(["rm", "-rf", str(nested)], check=True)
    nested.mkdir()
    subprocess.run(["git", "init", "-q", str(nested)], check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "factory@example.test"], cwd=nested, check=True)
    subprocess.run(["git", "config", "user.name", "Factory Test"], cwd=nested, check=True)
    (nested / "precious.md").write_text("# history\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=nested, check=True)
    subprocess.run(["git", "commit", "-qm", "precious"], cwd=nested, check=True)
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=nested, check=True, capture_output=True, text=True
    ).stdout.strip()
    (nested / "precious.md").unlink()  # only .git remains
    # mount_state refuses (GitError from worktree add) but never deletes.
    with pytest.raises(GitError):
        mount.mount_state(root)
    assert (nested / ".git").is_dir()
    assert head == subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=nested, check=True, capture_output=True, text=True
    ).stdout.strip()
    assert pointer  # sanity: the real pointer text is a file's content


# ---------------------------------------------------------------------------
# The widening's init-detect unit: state_remotes and is_state_mount (plan 3.3).


def test_state_remotes(tmp_path):
    """m:state_remotes: none, origin, two remotes, a slash name; a branch
    named x/factory-artifacts is no remote (the names come from git remote,
    never from ref names)."""
    F = mount.STATE_BRANCH
    from ._repo import make_project

    root = make_project(tmp_path / "r")
    assert mount.state_remotes(root) == []  # no remote at all
    bare = tmp_path / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True, capture_output=True)
    git(root, "remote", "add", "origin", str(bare))
    git(root, "push", "-q", "origin", "factory-artifacts")
    assert mount.state_remotes(root) == ["origin"]
    # A second remote holding the branch, with a slash in its name.
    other = tmp_path / "team.git"
    subprocess.run(["git", "init", "-q", "--bare", str(other)], check=True, capture_output=True)
    git(root, "remote", "add", "team/up", str(other))
    git(root, "push", "-q", "team/up", "factory-artifacts")
    assert mount.state_remotes(root) == ["origin", "team/up"]
    # A local branch named x/factory-artifacts is not a remote.
    git(root, "update-ref", "refs/heads/x/factory-artifacts",
        git(root, "rev-parse", "factory-artifacts"))
    assert mount.state_remotes(root) == ["origin", "team/up"]
    # A remote that exists but holds no state branch is not listed.
    third = tmp_path / "empty.git"
    subprocess.run(["git", "init", "-q", "--bare", str(third)], check=True, capture_output=True)
    git(root, "remote", "add", "empty", str(third))
    assert mount.state_remotes(root) == ["origin", "team/up"]
    # A remote `team` whose tracking ref is team/up/factory-artifacts holds
    # no state branch: only refs/remotes/<name>/factory-artifacts counts, so
    # a ref-name parse that reads the trailing branch would list `team`
    # wrongly (the finding on the careful-looking parse).
    fourth = tmp_path / "team2.git"
    subprocess.run(["git", "init", "-q", "--bare", str(fourth)], check=True, capture_output=True)
    # `git remote add team` is refused by git 2.56 — 'team' is a superset of
    # the existing remote 'team/up' — so the remote goes into the
    # configuration directly, which no git refuses (CI-7; the two lines are
    # what `git remote add` itself would write). `git remote` still lists
    # the pair, which is the listing the product's state_remotes reads.
    git(root, "config", "remote.team.url", str(fourth))
    git(root, "config", "remote.team.fetch", "+refs/heads/*:refs/remotes/team/*")
    git(root, "push", "-q", "team", f"{F}:refs/heads/up/{F}")
    git(root, "fetch", "-q", "team")
    assert git(root, "show-ref", "--verify", f"refs/remotes/team/up/{F}", check=False).strip()
    assert mount.state_remotes(root) == ["origin", "team/up"]
    assert "team" not in mount.state_remotes(root)
    # Tracking refs whose parsed names are not remotes (the finding on the
    # strip parse): origin's branch under a slash name gives
    # refs/remotes/origin/x/factory-artifacts, which a parse reading
    # <rest>/factory-artifacts would call the remote `origin/x`; and a stale
    # tracking ref names a remote that is gone. Neither is a name `git
    # remote` prints, so neither is listed.
    git(root, "push", "-q", "origin", f"{F}:refs/heads/x/{F}")
    git(root, "fetch", "-q", "origin")
    git(root, "update-ref", f"refs/remotes/gone/{F}",
        git(root, "rev-parse", f"refs/remotes/origin/{F}"))
    assert git(root, "show-ref", "--verify", f"refs/remotes/origin/x/{F}", check=False).strip()
    assert git(root, "show-ref", "--verify", f"refs/remotes/gone/{F}", check=False).strip()
    assert mount.state_remotes(root) == ["origin", "team/up"]


def test_is_state_mount(tmp_path):
    """m:is_state_mount: true for a mount; false for a plain directory, a
    nested repository and a foreign worktree; agreeing with
    _is_interrupted_mount on a pointer-only tree (the four facts restated)."""
    from ._repo import make_project

    root = make_project(tmp_path / "a")
    assert mount.is_state_mount(root) is True
    # A plain directory and a nested repository are not state mounts.
    plain = tmp_path / "plain"
    plain.mkdir()
    (plain / ".factory").mkdir()
    assert mount.is_state_mount(plain) is False
    nested = tmp_path / "nested"
    (nested / ".factory" / ".git").mkdir(parents=True)  # .git as a directory
    assert mount.is_state_mount(nested) is False
    # A foreign worktree: repo B's worktree sitting at repo A's .factory.
    foreign_root = tmp_path / "foreign"
    foreign_root.mkdir()
    git(foreign_root, "init", "-q", "-b", "main")
    other = tmp_path / "other"
    other.mkdir()
    git(other, "init", "-q", "-b", "main")
    (other / "f.txt").write_text("x\n", encoding="utf-8")
    git(other, "add", "-A")
    git(other, "commit", "-qm", "x")
    git(other, "worktree", "add", "--detach", str(foreign_root / ".factory"), "main")
    assert (foreign_root / ".factory" / ".git").is_file()
    assert mount.is_state_mount(foreign_root) is False
    assert mount.is_state_mount(root) is True  # unaffected
    # A pointer-only tree: is_state_mount agrees with _is_interrupted_mount.
    pointer = (root / ".factory" / ".git").read_text(encoding="utf-8")
    subprocess.run(["rm", "-rf", str(root / ".factory")], check=True)
    (root / ".factory").mkdir()
    (root / ".factory" / ".git").write_text(pointer, encoding="utf-8")
    assert mount.is_state_mount(root) is True
    assert mount.is_state_mount(root) == mount._is_interrupted_mount(root / ".factory")
    # A pointer no decoder calls text: still only a false answer, never a
    # UnicodeDecodeError out of is_state_mount (3.3: never raising; the
    # finding on the OSError-only guards). The same bytes reach init itself:
    # plain init refuses the not-a-mount directory and --fresh refuses with
    # R5 — neither crashes with an internal error (the finding on the
    # non-UTF-8 .factory/.git).
    (root / ".factory" / ".git").write_bytes(b"gitdir: \xff\xfe/broken\n")
    assert mount.is_state_mount(root) is False
    from ._fresh_repo import cli

    code, data, err = cli(root, "init")
    assert code == 2, err
    assert "exists and is not empty, but holds no state" in err
    code, data, err = cli(root, "init", "--fresh")
    assert code == 2, err
    assert "not this repository's state mount" in err
