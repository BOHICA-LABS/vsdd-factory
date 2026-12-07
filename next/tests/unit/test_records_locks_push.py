"""The state push at flush (plan records-locks 3.4, 5.2, 5.3, 7; decision D7,
tables/sync-checks T-SOLO, T-PUSH, T-REMOTE). Judged by comparing commits,
never by git's text; the mount is never written; nothing raises."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

import tests.unit.state_fixtures as fx
from tests.unit._repo import set_keys
from vsdd.state import commits, gitrun
from vsdd.state.gitrun import GitError
from vsdd.state import mount as mount_module

BRANCH = mount_module.STATE_BRANCH  # factory-artifacts
AUTHOR = ["-c", "user.name=José Ångström", "-c", "user.email=jose@example.test"]


def _push_on(root):
    set_keys(root, "state", push=True)


def _bare(tmp_path):
    bare = Path(tmp_path) / "remote.git"
    subprocess.run(
        ["git", "init", "-q", "--bare", "-b", "develop", str(bare)],
        check=True,
        capture_output=True,
        env=fx.git_env(),
    )
    return bare


def _advance_remote(bare, *, message="state from another machine"):
    """One more commit on the remote's state branch, pushed from a throwaway
    clone by Someone Else; returns the new head."""
    work = Path(bare).parent / "advance"
    subprocess.run(
        ["git", "clone", "-q", "--branch", BRANCH, str(bare), str(work)],
        check=True,
        capture_output=True,
        env=fx.git_env(),
    )
    notes = work / "notes.json"
    notes.write_text('{\n  "notes": [ "%s" ]\n}\n' % message, encoding="utf-8")
    subprocess.run(["git", *AUTHOR, "add", "-A"], cwd=work, check=True, capture_output=True)
    subprocess.run(
        ["git", *AUTHOR, "commit", "-qm", message],
        cwd=work,
        check=True,
        capture_output=True,
        env=fx.git_env(),
    )
    subprocess.run(
        ["git", "push", "-q", "origin", f"{BRANCH}:{BRANCH}"],
        cwd=work,
        check=True,
        capture_output=True,
        env=fx.git_env(),
    )
    return fx.git_out(work, "rev-parse", f"refs/heads/{BRANCH}").strip()


def _orphan_remote(bare):
    """Replace the remote's state branch with an unrelated one."""
    work = Path(bare).parent / "orphan"
    work.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(work)], check=True, capture_output=True)
    (work / "seed.txt").write_text("an unrelated history\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=work, check=True, capture_output=True)
    subprocess.run(
        ["git", "-c", "user.name=Orphan", "-c", "user.email=o@example.test",
         "commit", "-qm", "orphan root"],
        cwd=work,
        check=True,
        capture_output=True,
        env=fx.git_env(),
    )
    subprocess.run(
        ["git", "push", "-q", str(bare), f"HEAD:refs/heads/{BRANCH}"],
        cwd=work,
        check=True,
        capture_output=True,
        env=fx.git_env(),
    )
    return fx.git_out(work, "rev-parse", "HEAD").strip()


def _remote_head_of(bare):
    out = fx.git_out(
        bare, "rev-parse", "--verify", "--quiet", f"refs/heads/{BRANCH}", check=False
    )
    return out.strip()


def _mount_head(root):
    return fx.git_out(root / ".factory", "rev-parse", "HEAD").strip()


def test_push_paths(tmp_path):
    """The key set and types in every state of 3.4."""
    root = fx.make_project(tmp_path)  # push=false, no remote
    result = commits.push(root)  # off
    assert set(result) == {
        "ok", "pushed", "state", "remote", "branch", "head", "remote_head",
        "error", "authors",
    }
    assert result["ok"] is True and result["state"] == "off"
    assert isinstance(result["pushed"], bool)
    assert isinstance(result["authors"], list)

    _push_on(root)
    result = commits.push(root)
    assert result["state"] == "no_remote" and result["ok"] is True

    # A [team] section loads (D33-1, WR-records-locks-F1-5): the ordinary
    # answer follows, not `failed` with "factory.toml does not load".
    teamed = fx.make_project(tmp_path / "with-team")
    _push_on(teamed)
    set_keys(teamed, "team", enabled=False)
    result = commits.push(teamed)
    assert result["state"] == "no_remote" and result["ok"] is True

    rooted = fx.make_project(tmp_path / "with-remote", remote=True)
    _push_on(rooted)
    result = commits.push(rooted)  # synced, after the first push
    assert result["state"] == "synced" and result["pushed"] is True
    assert result["head"] == _mount_head(rooted)
    assert result["remote_head"] == result["head"]
    assert result["error"] == ""
    for key in ("remote", "branch", "remote_head", "error"):
        assert isinstance(result[key], str)

    # partial: the mount is not on the state branch.
    fx.git(rooted / ".factory", "symbolic-ref", "HEAD", "refs/heads/develop")
    result = commits.push(rooted)
    assert result["state"] == "partial" and result["ok"] is False
    fx.git(rooted / ".factory", "symbolic-ref", "HEAD", f"refs/heads/{BRANCH}")

    # failed: a surprise inside comes back as failed with its repr.
    original = commits.push_remote

    def broken(root):
        raise RuntimeError("the disk is lava")

    commits.push_remote = broken
    try:
        result = commits.push(rooted)
    finally:
        commits.push_remote = original
    assert result["state"] == "failed" and result["ok"] is False
    assert "RuntimeError" in result["error"] and "the disk is lava" in result["error"]

    # unreachable: the listing does not reach the remote.
    def ghost(*args, **kwargs):
        raise GitError("ls-remote: connection refused", 128, "")

    original_head = commits.remote_head
    commits.remote_head = ghost
    try:
        result = commits.push(rooted)
    finally:
        commits.remote_head = original_head
    assert result["state"] == "unreachable" and result["ok"] is False


def test_first_and_later(tmp_path):
    """Row 8: the first push creates the branch and is `synced`; a push with
    nothing new is `synced` and pushes nothing (topics/state-commits.md)."""
    tmp = tmp_path / "my proj é"  # the machine's own spellings survive
    root = fx.make_project(tmp, remote=True)
    _push_on(root)
    bare = root.parent / "remote.git"
    first = commits.push(root)
    assert first["state"] == "synced" and first["pushed"] is True
    assert _remote_head_of(bare) == _mount_head(root)

    later = commits.push(root)
    assert later["state"] == "synced" and later["pushed"] is False
    assert later["remote_head"] == later["head"]


def test_solo_refused(tmp_path):
    """Row 9: the remote holds commits this clone lacks — `refused` with the
    authors, the mount, the remote and HEAD unchanged; then the merge the
    message names makes the next push `synced` (T-SOLO)."""
    tmp = tmp_path / "my proj é"
    root = fx.make_project(tmp, remote=True)
    _push_on(root)
    bare = root.parent / "remote.git"
    assert commits.push(root)["state"] == "synced"

    before_head = _mount_head(root)
    new_head = _advance_remote(bare, message="moved between machines")

    result = commits.push(root)
    assert result["state"] == "refused" and result["ok"] is False
    assert "José Ångström" in result["authors"]
    assert "holds 1 commits this clone lacks" in result["error"]
    assert "nothing was pushed" in result["error"]
    assert "git -C .factory merge refs/remotes/origin/factory-artifacts" in result["error"]
    assert _mount_head(root) == before_head  # the mount is never written
    assert _remote_head_of(bare) == new_head  # the remote is unchanged

    # The clone only behind, with no local change of its own: refused all
    # the same (M1 does not depend on local work).
    result = commits.push(root)
    assert result["state"] == "refused"

    # The message's merge, run as written, brings the two together: the next
    # push is synced.
    fx.git(root / ".factory", "merge", "refs/remotes/origin/factory-artifacts")
    result = commits.push(root)
    assert result["state"] == "synced"


def test_rewound_remote(tmp_path):
    """The remote's branch lost commits this clone saw: `rewritten`, the
    remote still at the ancestor, nothing pushed (T-HISTORY, T-PUSH)."""
    root = fx.make_project(tmp_path, remote=True)
    _push_on(root)
    bare = root.parent / "remote.git"
    assert commits.push(root)["state"] == "synced"
    # A second state commit, pushed too: the remote's head is now a
    # descendant of its root.
    notes = root / ".factory" / "notes.json"
    notes.write_text('{\n  "notes": [ "second" ]\n}\n', encoding="utf-8")
    assert commits.flush(root, "a second state commit")["state"] == "committed"
    assert commits.push(root)["state"] == "synced"
    ancestor = fx.git_out(root / ".factory", "rev-parse", "HEAD~1").strip()
    # The rewind is made where a rewind happens — outside the clone. The
    # push judges by the witness the tool itself keeps (ORCH-101: the solo
    # witness `.factory/local/push.json` here, the clone record's
    # `sync.remote_head` where a record exists), so a rewind pushed from
    # this clone by the remote's path or name is `rewritten` on every git.
    # `update-ref` on the bare repository touches no ref of this clone.
    fx.git(bare, "update-ref", f"refs/heads/{BRANCH}", ancestor)
    result = commits.push(root)
    assert result["state"] == "rewritten"
    assert _remote_head_of(bare) == ancestor  # the remote stays where it was
    # Asked again, the answer holds: the witness is the clone record's
    # `sync.remote_head` (ORCH-101), which the push's own fetch does not
    # move — the second push is `rewritten` too, nothing pushed.
    again = commits.push(root)
    assert again["state"] == "rewritten"
    assert again["pushed"] is False
    assert _remote_head_of(bare) == ancestor  # still: the rewind stands


def _run_as_written(root, error: str, marker: str, **subs) -> None:
    """Run the command a message names, as written: the text after
    ``marker``, with the placeholders given, through the shell from the
    project root (plan records-locks 3.4: the message's command, run as
    written; finding WR-records-locks-5)."""
    _, _, tail = error.partition(marker)
    assert tail.strip(), error
    for placeholder, value in subs.items():
        tail = tail.replace(placeholder, value)
    subprocess.run(["sh", "-c", tail.strip()], cwd=str(root), check=True, capture_output=True)


def test_remote_branch_deleted(tmp_path):
    """The remote has no state branch, though this clone holds a tracking ref
    for it: `missing`, with the restoring push named (M3) — run as written,
    it puts the branch back, and the next push is `synced`."""
    root = fx.make_project(tmp_path, remote=True)
    _push_on(root)
    bare = root.parent / "remote.git"
    assert commits.push(root)["state"] == "synced"
    fx.git(bare, "update-ref", "-d", f"refs/heads/{BRANCH}")

    result = commits.push(root)
    assert result["state"] == "missing" and result["ok"] is False
    assert f"{('origin')} has no state branch" in result["error"]
    assert f"git -C .factory -c core.hooksPath=/dev/null push origin refs/heads/{BRANCH}" \
        in result["error"]
    assert _remote_head_of(bare) == ""  # still no branch: nothing recreated
    assert _mount_head(root) == result["head"]

    # M3, run as written: the branch is back at the mount's head.
    _run_as_written(root, result["error"], "put it back: ")
    assert _remote_head_of(bare) == _mount_head(root)
    assert commits.push(root)["state"] == "synced"


def test_remote_choice(tmp_path, monkeypatch):
    """Several remotes, none chosen: `refused` with the refusal's own
    message (WB-team-core-2, T-REMOTE) naming the count, the remotes and
    the config command with the `<name>` placeholder; the command, run as
    written with a choice, makes the push `synced`."""
    root = fx.make_project(tmp_path, remote=True)
    _push_on(root)
    second = _bare(tmp_path)
    fx.git(root, "remote", "add", "fork", str(second))

    result = commits.push(root)
    assert result["state"] == "refused"
    assert "has no upstream and 2 remotes" in result["error"]
    assert "fork, origin" in result["error"]  # the remotes, none proposed
    assert f"git -C .factory config branch.{BRANCH}.remote <name>" in result["error"]
    assert _remote_head_of(second) == ""  # nothing was pushed anywhere

    _run_as_written(root, result["error"], "run ", **{"<name>": "fork"})
    assert fx.git_out(root, "config", "--get", f"branch.{BRANCH}.remote").strip() == "fork"
    result = commits.push(root)
    assert result["state"] == "synced" and result["pushed"] is True
    assert result["remote"] == "fork"
    assert _remote_head_of(second) == _mount_head(root)


def test_listing_is_exact(tmp_path):
    """A branch whose name merely ends with the state branch's is not the
    state branch: the whole-line grammar answers, and the decoy is not
    mistaken for the branch even though it sorts first (plan 5.4)."""
    root = fx.make_project(tmp_path, remote=True)
    _push_on(root)
    assert commits.push(root)["state"] == "synced"

    # A decoy branch on the remote, its name ending in the state branch's,
    # sorting before it, at another commit.
    develop_tip = fx.git_out(root, "rev-parse", "develop").strip()
    fx.git(
        root / ".factory",
        "push",
        "-q",
        "origin",
        f"{develop_tip}:refs/heads/aa/refs/heads/{BRANCH}",
    )
    result = commits.push(root)
    assert result["state"] == "synced" and result["pushed"] is False
    assert result["remote_head"] == result["head"]  # the real branch's head


def test_budget(tmp_path, monkeypatch):
    """A budget of 0 starts no git at all (plan 7, `budget`)."""
    root = fx.make_project(tmp_path, remote=True)
    _push_on(root)
    calls = []
    original = gitrun.git

    def counting(*args, **kwargs):
        calls.append(args)
        return original(*args, **kwargs)

    monkeypatch.setattr(gitrun, "git", counting)
    result = commits.push(root, budget=0)
    assert calls == []
    assert result["state"] == "unreachable"


def test_never_raises(tmp_path, monkeypatch):
    """Any exception inside is `failed` with its repr — the push never
    raises (plan 3.4, 5.1)."""
    root = fx.make_project(tmp_path, remote=True)
    _push_on(root)

    def boom(*args, **kwargs):
        raise RuntimeError("surprise")

    monkeypatch.setattr(commits, "push_remote", boom)
    result = commits.push(root)
    assert result["state"] == "failed" and result["ok"] is False
    assert "RuntimeError" in result["error"]
    assert result["branch"] == BRANCH  # the one key a catch-all still knows


def test_no_lock_over_network(tmp_path):
    """A subprocess holds ``flush.lock`` during the push's network calls: the
    push is not blocked by it and does not block it (plan 7)."""
    root = fx.make_project(tmp_path, remote=True)
    _push_on(root)
    lock_file = root / ".factory" / "local" / "flush.lock"
    holder = subprocess.Popen(
        [
            sys.executable, "-I", "-c",
            "import fcntl, os, time\n"
            f"fd = os.open({str(lock_file)!r}, os.O_RDWR | os.O_CREAT)\n"
            "fcntl.flock(fd, fcntl.LOCK_EX)\n"
            "print('held', flush=True)\n"
            "time.sleep(10)\n",
        ],
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        assert holder.stdout.readline().strip() == "held"
        result = commits.push(root)
        assert result["state"] == "synced" and result["pushed"] is True
    finally:
        holder.kill()
        holder.wait()


def test_skips_product_hooks(tmp_path):
    """A failing product ``pre-push`` hook does not run: the push empties the
    hooks path for its one command (plan 7, `skips_product_hooks`)."""
    root = fx.make_project(tmp_path, remote=True)
    _push_on(root)
    hook = root / ".git" / "hooks" / "pre-push"
    hook.parent.mkdir(parents=True, exist_ok=True)
    hook.write_text("#!/bin/sh\necho 'the product hook ran' >&2\nexit 3\n", encoding="utf-8")
    os.chmod(hook, 0o755)
    result = commits.push(root)
    assert result["state"] == "synced" and result["pushed"] is True


def test_no_common_history(tmp_path, monkeypatch):
    """An orphan state branch on the remote, no shared history, a fresh
    clone that has pushed nothing: `refused` with M4 and the stood-in aside
    command, nothing changed; with shared history, M1 (plan 7)."""
    root = fx.make_project(tmp_path, remote=True)
    _push_on(root)
    bare = root.parent / "remote.git"

    # The stood-in of init-detect's promise P7, in the test only.
    def rc_push_command(remote: str) -> list[str]:
        return [
            "git", "-c", "core.hooksPath=/dev/null", "push", remote,
            f"refs/remotes/{remote}/{BRANCH}:refs/heads/{BRANCH}-rc",
            f":refs/heads/{BRANCH}",
        ]

    monkeypatch.setattr(mount_module, "rc_push_command", rc_push_command, raising=False)

    orphan_head = _orphan_remote(bare)
    result = commits.push(root)
    assert result["state"] == "refused"
    assert "shares no history with this clone's" in result["error"]
    assert "After vsdd init --fresh, run:" in result["error"]
    assert "refs/heads/factory-artifacts-rc" in result["error"]  # the stood-in command
    assert _remote_head_of(bare) == orphan_head  # nothing changed
    assert _mount_head(root) == result["head"]

    # With shared history — the remote holds a descendant of this clone's
    # head, and this clone has pushed and fetched nothing — M1 answers.
    root2 = fx.make_project(tmp_path / "second", remote=True)
    _push_on(root2)
    bare2 = root2.parent / "remote.git"
    work = tmp_path / "descend"
    work.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(work)], check=True,
                   capture_output=True, env=fx.git_env())
    subprocess.run(
        ["git", "fetch", str(root2), f"refs/heads/{BRANCH}"],
        cwd=work, check=True, capture_output=True, env=fx.git_env(),
    )
    subprocess.run(
        ["git", "checkout", "-q", "FETCH_HEAD"],
        cwd=work, check=True, capture_output=True, env=fx.git_env(),
    )
    (work / "notes.json").write_text('{\n  "notes": [ "ahead" ]\n}\n', encoding="utf-8")
    subprocess.run(["git", *AUTHOR, "add", "-A"], cwd=work, check=True, capture_output=True)
    subprocess.run(
        ["git", *AUTHOR, "commit", "-qm", "ahead of this clone"],
        cwd=work, check=True, capture_output=True, env=fx.git_env(),
    )
    subprocess.run(
        ["git", "push", "-q", str(bare2), f"HEAD:refs/heads/{BRANCH}"],
        cwd=work, check=True, capture_output=True, env=fx.git_env(),
    )
    result = commits.push(root2)
    assert result["state"] == "refused"
    assert "holds 1 commits this clone lacks" in result["error"]
    assert "José Ångström" in result["authors"]
    assert _mount_head(root2) == result["head"]  # nothing changed


def test_push_not_taken(tmp_path):
    """A push git does not take — a pre-receive hook declines it — is
    `refused` with git's line, the remote and the mount unchanged, and the
    listing is read again to judge it (promise 3.4;
    finding WR-records-locks-1: the catch was an unbound name, every
    rejected push came back `failed`)."""
    root = fx.make_project(tmp_path, remote=True)
    _push_on(root)
    bare = root.parent / "remote.git"
    assert commits.push(root)["state"] == "synced"

    hook = bare / "hooks" / "pre-receive"
    hook.write_text("#!/bin/sh\necho 'not on my watch' >&2\nexit 1\n", encoding="utf-8")
    os.chmod(hook, 0o755)

    (root / ".factory" / "notes.json").write_text(
        '{\n  "notes": [ "local work" ]\n}\n', encoding="utf-8"
    )
    assert commits.flush(root, "local work")["state"] == "committed"
    before_head = _mount_head(root)
    remote_before = _remote_head_of(bare)

    result = commits.push(root)
    assert result["state"] == "refused" and result["ok"] is False
    assert "not on my watch" in result["error"]  # git's line, not a NameError
    assert _remote_head_of(bare) == remote_before  # the remote is unchanged
    assert _mount_head(root) == before_head  # and so is the mount


def test_lease_race(tmp_path, monkeypatch):
    """The remote advances between the listing and the push: the lease is
    stale, the push is not taken, and the second round answers from the
    remote's new head (plan records-locks 5.2; finding
    WR-records-locks-1)."""
    root = fx.make_project(tmp_path, remote=True)
    _push_on(root)
    bare = root.parent / "remote.git"
    assert commits.push(root)["state"] == "synced"
    first_head = _remote_head_of(bare)
    moved = _advance_remote(bare, message="another machine moved first")

    # A local commit of this clone's own, so the first push has work to do.
    (root / ".factory" / "notes.json").write_text(
        '{\n  "notes": [ "local work" ]\n}\n', encoding="utf-8"
    )
    assert commits.flush(root, "local work")["state"] == "committed"

    real = commits.remote_head
    listings = []

    def listing(repo, remote, branch, *, timeout):
        head = real(repo, remote, branch, timeout=timeout)
        listings.append(head)
        return first_head if len(listings) == 1 else head  # the head before the move

    monkeypatch.setattr(commits, "remote_head", listing)
    result = commits.push(root)
    assert len(listings) >= 2  # the push was listed, judged and listed again
    assert result["state"] == "refused" and result["ok"] is False
    assert "holds 1 commits this clone lacks" in result["error"]
    assert "José Ångström" in result["authors"]
    assert result["remote_head"] == moved  # the second round saw the move
    assert _remote_head_of(bare) == moved  # the remote kept its head
    assert _mount_head(root) == result["head"]  # and the mount its own


def test_sandboxed(tmp_path, monkeypatch):
    """A fetch the Bash sandbox refused is `failed`, named as flush names it
    — not `unreachable` with git's raw text and no remedy (promise 3.4;
    platform item 41; finding WR-records-locks-2)."""
    root = fx.make_project(tmp_path, remote=True)
    _push_on(root)
    assert commits.push(root)["state"] == "synced"

    # A local commit puts the fetch between the listing and the judgment.
    (root / ".factory" / "notes.json").write_text(
        '{\n  "notes": [ "local work" ]\n}\n', encoding="utf-8"
    )
    assert commits.flush(root, "local work")["state"] == "committed"

    real = gitrun.git

    def sandboxed_fetch(cwd, *args, **kwargs):
        if args and args[0] == "fetch":
            raise GitError(
                "git fetch origin exited 1: fatal: cannot fork: Operation not permitted",
                1,
                "fatal: cannot fork: Operation not permitted",
            )
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git", sandboxed_fetch)
    result = commits.push(root)
    assert result["state"] == "failed" and result["ok"] is False
    assert "Operation not permitted" in result["error"]
    assert "the Bash sandbox refuses writes under .factory/.git" in result["error"]
    assert "run flush from a hook" in result["error"]  # the remedy, flush's wording


def test_merge_base_fault(tmp_path, monkeypatch):
    """A merge-base fault is not unrelated history: `failed`, with the
    remote and the mount's head named — never M4's set-aside advice (plan
    records-locks 5.1; findings WR-records-locks-6, WR-records-locks-7)."""
    root = fx.make_project(tmp_path, remote=True)
    _push_on(root)
    bare = root.parent / "remote.git"
    assert commits.push(root)["state"] == "synced"
    # The remote ahead of this clone: its head holds a commit this clone
    # lacks, so the judgment reads the shared history — where the fault
    # strikes — and the `--is-ancestor` checks before it answer plainly.
    _advance_remote(bare, message="ahead on the remote")

    real = gitrun.git

    def slow_merge_base(cwd, *args, **kwargs):
        if args and args[0] == "merge-base" and "--is-ancestor" not in args:
            raise GitError("git merge-base timed out after 1 s", 124, "")
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git", slow_merge_base)
    result = commits.push(root)
    assert result["state"] == "failed" and result["ok"] is False
    assert "shares no history" not in result["error"]  # not M4
    assert "holds 1 commits" not in result["error"]  # no M1 over an unread answer
    assert result["remote"] == "origin"  # the keys were known and are filled
    assert result["head"] == _mount_head(root)


def _fork_with_state_branch(root, bare, name):
    """Another machine: a clone of the project taken while the state branch
    held nothing of this clone's latest work, one state commit on it, pushed
    to the bare remote; returns that remote head."""
    work = Path(root).parent / name
    subprocess.run(
        ["git", "clone", "-q", "--no-local", "--branch", BRANCH, str(root), str(work)],
        check=True,
        capture_output=True,
        env=fx.git_env(),
    )
    (work / "notes.json").write_text(
        '{\n  "notes": [ "written on another machine" ]\n}\n', encoding="utf-8"
    )
    subprocess.run(["git", *AUTHOR, "add", "-A"], cwd=work, check=True, capture_output=True)
    subprocess.run(
        ["git", *AUTHOR, "commit", "-qm", "state from another machine"],
        cwd=work,
        check=True,
        capture_output=True,
        env=fx.git_env(),
    )
    subprocess.run(
        ["git", "push", "-q", str(bare), f"{BRANCH}:{BRANCH}"],
        cwd=work,
        check=True,
        capture_output=True,
        env=fx.git_env(),
    )
    return fx.git_out(work, "rev-parse", f"refs/heads/{BRANCH}").strip()


def test_absent_race(tmp_path, monkeypatch):
    """The state branch appears on the remote between the listing and the
    push: the absent-lease push is declined with git's stale-info line, the
    re-list sees the branch, and the second round answers M1 with the other
    clone's author (plan records-locks 5.2; finding WR-records-locks-1)."""
    root = fx.make_project(tmp_path, remote=True)
    _push_on(root)
    bare = root.parent / "remote.git"
    # The other machine forks the state branch at the base this clone still
    # shares, before this clone grows its own next commit on top.
    _fork_with_state_branch(root, bare, "race-machine")
    (root / ".factory" / "notes.json").write_text(
        '{\n  "notes": [ "local work" ]\n}\n', encoding="utf-8"
    )
    assert commits.flush(root, "local work")["state"] == "committed"
    their_head = _remote_head_of(bare)

    # The push starts from a listing made before the branch was there.
    real = commits.remote_head
    listings = []

    def listing(repo, remote, branch, *, timeout):
        head = real(repo, remote, branch, timeout=timeout)
        listings.append(head)
        return None if len(listings) == 1 else head

    monkeypatch.setattr(commits, "remote_head", listing)
    result = commits.push(root)
    assert len(listings) >= 2  # the failed push was judged by a re-list
    assert result["state"] == "refused" and result["ok"] is False
    assert "holds 1 commits this clone lacks" in result["error"]  # M1, not git's line
    assert "José Ångström" in result["authors"]
    assert result["remote_head"] == their_head
    assert _remote_head_of(bare) == their_head  # nothing was pushed over it
    assert _mount_head(root) == result["head"]


def test_absent_landed(tmp_path, monkeypatch):
    """The remote takes the first push and git still reports a failure (a
    timeout): the re-list sees this clone's head there — `synced`, pushed,
    whatever git said (plan records-locks 5.2; finding WR-records-locks-1)."""
    root = fx.make_project(tmp_path, remote=True)
    _push_on(root)
    bare = root.parent / "remote.git"
    (root / ".factory" / "notes.json").write_text(
        '{\n  "notes": [ "local work" ]\n}\n', encoding="utf-8"
    )
    assert commits.flush(root, "local work")["state"] == "committed"

    real = gitrun.git

    def landed_but_said_no(cwd, *args, **kwargs):
        out = real(cwd, *args, **kwargs)
        if args and "push" in args:
            raise GitError("git push timed out after 1 s", 124, "")
        return out

    monkeypatch.setattr(gitrun, "git", landed_but_said_no)
    result = commits.push(root)
    assert result["state"] == "synced" and result["pushed"] is True
    assert result["remote_head"] == result["head"]
    assert _remote_head_of(bare) == _mount_head(root)  # the push did land


def test_absent_unreachable(tmp_path, monkeypatch):
    """Neither the failed push nor the re-list reaches the remote:
    `unreachable` (promise 3.4; finding WR-records-locks-1)."""
    root = fx.make_project(tmp_path, remote=True)
    _push_on(root)
    (root / ".factory" / "notes.json").write_text(
        '{\n  "notes": [ "local work" ]\n}\n', encoding="utf-8"
    )
    assert commits.flush(root, "local work")["state"] == "committed"

    real = gitrun.git
    listings = []

    def broken_after_listing(cwd, *args, **kwargs):
        if args and args[0] == "ls-remote":
            listings.append(args)
            if len(listings) >= 2:
                raise GitError("git ls-remote timed out after 1 s", 124, "")
        if args and "push" in args:
            raise GitError("git push timed out after 1 s", 124, "")
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git", broken_after_listing)
    result = commits.push(root)
    assert len(listings) >= 2  # the failed push was judged by a re-list
    assert result["state"] == "unreachable" and result["ok"] is False
    assert "timed out" in result["error"]
    assert _mount_head(root) == result["head"]


def test_sandboxed_push(tmp_path, monkeypatch):
    """A push the Bash sandbox refused is `failed`, named as flush names it —
    on the first push and on a later one — and no second listing is started,
    for the sandbox's write ban will not heal by listing again (promise 3.4;
    finding WR-records-locks-2)."""
    root = fx.make_project(tmp_path, remote=True)
    _push_on(root)
    (root / ".factory" / "notes.json").write_text(
        '{\n  "notes": [ "local work" ]\n}\n', encoding="utf-8"
    )
    assert commits.flush(root, "local work")["state"] == "committed"

    real = gitrun.git
    listings = []

    def sandboxed_push(cwd, *args, **kwargs):
        if args and args[0] == "ls-remote":
            listings.append(args)
        if args and "push" in args:
            raise GitError(
                "git push origin exited 1: fatal: Operation not permitted",
                1,
                "fatal: Operation not permitted",
            )
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git", sandboxed_push)
    first = commits.push(root)
    assert first["state"] == "failed" and first["ok"] is False
    assert "Operation not permitted" in first["error"]
    assert "the Bash sandbox refuses writes under .factory/.git" in first["error"]
    assert "run flush from a hook" in first["error"]  # the remedy, flush's wording
    assert len(listings) == 1  # the push is not judged by a second listing

    # A later push, the remote's branch already holding this clone's last
    # pushed head: the same answer from the leased push.
    monkeypatch.setattr(gitrun, "git", real)
    assert commits.push(root)["state"] == "synced"
    (root / ".factory" / "notes.json").write_text(
        '{\n  "notes": [ "more work" ]\n}\n', encoding="utf-8"
    )
    assert commits.flush(root, "more work")["state"] == "committed"
    listings.clear()
    monkeypatch.setattr(gitrun, "git", sandboxed_push)
    later = commits.push(root)
    assert later["state"] == "failed" and later["ok"] is False
    assert "the Bash sandbox refuses writes under .factory/.git" in later["error"]
    assert len(listings) == 1


def test_authors_fault(tmp_path, monkeypatch):
    """A fault reading the remote's commits is `failed`, never the hollow M1
    that reads 'holds 0 commits this clone lacks, by ;' (finding
    WR-records-locks-6)."""
    root = fx.make_project(tmp_path, remote=True)
    _push_on(root)
    bare = root.parent / "remote.git"
    assert commits.push(root)["state"] == "synced"
    _advance_remote(bare, message="ahead on the remote")

    real = gitrun.git

    def slow_log(cwd, *args, **kwargs):
        if args and args[0] == "log":
            raise GitError("git log timed out after 1 s", 124, "")
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git", slow_log)
    result = commits.push(root)
    assert result["state"] == "failed" and result["ok"] is False
    assert "timed out" in result["error"]
    assert "holds 0 commits" not in result["error"]
    assert "shares no history" not in result["error"]


def test_worktree_config_fault(tmp_path):
    """A git fault reading the repository's configuration — a malformed
    ``config.worktree`` — is `failed`, not `no_remote` with `ok` true, and
    the measuring calls answer the fault, none of them the empty read
    (promise 3.4; finding WR-records-locks-6)."""
    root = fx.make_project(tmp_path, remote=True)
    _push_on(root)
    fx.git(root, "config", "extensions.worktreeConfig", "true")
    (root / ".git" / "config.worktree").write_text(
        "[core]\n\tthis line is not ini\n", encoding="utf-8"
    )
    result = commits.push(root)
    assert result["state"] == "failed" and result["ok"] is False
    assert "config.worktree" in result["error"]

    # The two readers answer the fault; none of them reads as `none`.
    with pytest.raises(GitError):
        commits.push_remote(root)
    with pytest.raises(GitError):
        commits._remotes(gitrun.git, root)
    # The third reader (fix-push-rewind-C2-4, the ruling W7): a git fault of
    # the tracking read rises to the push's handler as `failed`; only git's
    # quiet exit 1 for a ref that is not there reads as `never tracked`.
    with pytest.raises(GitError):
        commits._tracking_head(gitrun.git, root, "origin", BRANCH)


def test_no_rc_command(tmp_path, monkeypatch):
    """Without init-detect's `rc_push_command` — the trunk until that unit
    lands — M4 names the step in words and ends with it, instead of ending
    'run: ' with nothing after it (promise P7; finding WR-records-locks-7)."""
    monkeypatch.delattr(mount_module, "rc_push_command", raising=False)
    root = fx.make_project(tmp_path, remote=True)
    _push_on(root)
    bare = root.parent / "remote.git"
    _orphan_remote(bare)
    result = commits.push(root)
    assert result["state"] == "refused" and result["ok"] is False
    assert "shares no history with this clone's" in result["error"]
    assert result["error"].endswith("set the remote's old state branch aside")


def test_config_get_fault(tmp_path, monkeypatch):
    """`git config --get` dying (128, a malformed configuration) is `failed`
    with the mount's head, never a reading of `no_remote` and never the
    catch-all's repr (finding WR-records-locks-6)."""
    root = fx.make_project(tmp_path, remote=True)
    _push_on(root)
    real = gitrun.git

    def dying_config(cwd, *args, check=True, timeout=10, input=None):
        if check and args and args[0] == "config" and "--get" in args:
            raise GitError("git config died: 128", 128, "")
        return real(cwd, *args, check=check, timeout=timeout, input=input)

    monkeypatch.setattr(gitrun, "git", dying_config)
    result = commits.push(root)
    assert result["state"] == "failed" and result["ok"] is False
    assert result["head"] == _mount_head(root)
    assert result["branch"] == BRANCH
    assert not result["error"].startswith("push failed unexpectedly")


def test_tracking_fault(tmp_path, monkeypatch):
    """The witness read dying after a synced push is `failed` with the
    remote and the mount's head, not a silent recreation of the deleted
    remote branch (finding WR-records-locks-6, effect 3). The witness is the
    clone record's `sync.remote_head` since ORCH-101 — the push never judges
    blind, so a record that does not read is `failed`, not an empty answer."""
    import vsdd.state.clone as clone_module
    from vsdd.state.store import StoreCorrupt

    root = fx.make_project(tmp_path, remote=True)
    _push_on(root)
    assert commits.push(root)["state"] == "synced"

    def dying_read(project):
        raise StoreCorrupt("corrupt", "the clone record cannot be read: the disk is lava")

    (root / ".factory" / "notes.json").write_text(
        '{\n  "notes": [ "more work" ]\n}\n', encoding="utf-8"
    )
    subprocess.run(
        ["git", *AUTHOR, "add", "-A"], cwd=root / ".factory", check=True,
        capture_output=True, env=fx.git_env(),
    )
    subprocess.run(
        ["git", *AUTHOR, "commit", "-qm", "more work"], cwd=root / ".factory", check=True,
        capture_output=True, env=fx.git_env(),
    )
    monkeypatch.setattr(clone_module, "clone_read", dying_read)
    result = commits.push(root)
    assert result["state"] == "failed" and result["ok"] is False
    assert result["remote"] == "origin"
    assert result["head"] == _mount_head(root)
    assert not result["error"].startswith("push failed unexpectedly")


def test_rc_misshapen(tmp_path, monkeypatch):
    """A stand-in of ``rc_push_command`` that is not iterable degrades M4 to
    words; the answer is `refused` with the step named (finding
    WR-records-locks-C2-1)."""
    root = fx.make_project(tmp_path, remote=True)
    _push_on(root)
    bare = root.parent / "remote.git"
    monkeypatch.setattr(
        mount_module, "rc_push_command", lambda remote: None, raising=False
    )
    _orphan_remote(bare)
    result = commits.push(root)
    assert result["state"] == "refused"
    assert result["error"].endswith("set the remote's old state branch aside")
    assert "After vsdd init --fresh, run:" not in result["error"]


def test_relist_sandboxed(tmp_path, monkeypatch):
    """The push's write refused by the sandbox and the re-list's `ls-remote`
    refused too: `failed` with the sandbox's remedy, not `unreachable`
    (finding WR-records-locks-C2-1)."""
    root = fx.make_project(tmp_path, remote=True)
    _push_on(root)
    assert commits.push(root)["state"] == "synced"
    (root / ".factory" / "notes.json").write_text(
        '{\n  "notes": [ "sandbox work" ]\n}\n', encoding="utf-8"
    )
    assert commits.flush(root, "sandbox work")["state"] == "committed"

    real = gitrun.git
    calls: list[list[str]] = []

    def sandboxed(cwd, *args, check=True, timeout=10, input=None):
        calls.append(list(args))
        if "push" in args and "-c" in args:
            # the push fails plainly: no sandbox mark, so _push_not_done runs
            raise GitError(
                "fatal: unable to access the remote: gnutls handshake failed", 128,
                "fatal: unable to access the remote: gnutls handshake failed",
            )
        if args and args[0] == "ls-remote" and any("push" in c for c in calls):
            # the re-list is refused by the sandbox: failed, named like flush
            raise GitError(
                "fatal: cannot fork: Operation not permitted", 1,
                "fatal: cannot fork: Operation not permitted",
            )
        return real(cwd, *args, check=check, timeout=timeout, input=input)

    monkeypatch.setattr(gitrun, "git", sandboxed)
    result = commits.push(root)
    assert any("push" in call for call in calls)
    assert any(call and call[0] == "ls-remote" for call in calls)
    assert result["state"] == "failed" and result["ok"] is False
    assert "the Bash sandbox refuses writes under .factory/.git" in result["error"]
