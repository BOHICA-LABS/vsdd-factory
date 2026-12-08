"""The ``repos split`` races at a hub (ORCH-767, round fix-hub-split-race):
two ``vsdd repos split`` processes started together — one of them answered
exit 2, ``internal error: TypeError: NoneType object is not subscriptable``,
because the head of a member was read with nothing that holds git to the
member's own folder, so a half-made ``.git`` directory let the hub's own
repository answer, two reads disagreed, and the commit's call subscripted an
identity that was never asked. The same unheld question, with no race at
all, appends a folder that is no repository as a member and, where the
hub's branch has no commit yet, makes the split's first commit in the hub's
repository.

The other process here is a stand-in on the product's one git helper
(:mod:`vsdd.state.gitrun`) that acts directly after a named call of the
product — no test sleeps and none reads the wall clock. The real race is
played by the landed test
``tests/unit/test_hub_run_repos.py::test_split_two_processes_racing_leave_one_entry_a_member``,
which stands unedited."""

from __future__ import annotations

import json
import os
import pytest
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from tests.unit.hub_run_project import (
    SESSION,
    git_identity,  # noqa: F401  (autouse: the identity of every commit below)
    make_with_split,
    vsdd,
)


def _half_made(hub: Path, name: str) -> Path:
    """The state another ``vsdd repos split`` leaves for a moment: ``git
    init`` has made the member's ``.git`` folder and has not yet written
    ``HEAD`` into it."""
    path = hub / "repos" / name
    (path / ".git").mkdir(parents=True)
    return path


def _finish_init_after_first_head(monkeypatch, hub: Path, member: Path) -> dict:
    """The stand-in: the product's first read of the member's head answers
    as git answers it, and directly after it the other process's ``git
    init`` ends (its ``HEAD`` is written). Nothing sleeps."""
    from vsdd.state import gitrun, hub as SH

    real = gitrun.git
    branch = SH.site(hub, "").branch
    seen = {"heads": 0}

    def git(cwd, *args, **kwargs):
        is_head = Path(cwd) == member and args[:1] == ("rev-parse",) and "HEAD" in args
        try:
            return real(cwd, *args, **kwargs)
        finally:
            if is_head:
                seen["heads"] += 1
                if seen["heads"] == 1:
                    subprocess.run(["git", "init", "-q", "-b", branch, str(member)],
                                   check=True, capture_output=True)

    monkeypatch.setattr(gitrun, "git", git)
    return seen


def _repository_without_commit(hub: Path, name: str, branch: str) -> Path:
    """A member whose ``git init`` has ended and whose first commit never
    came: a repository of its own, an unborn head."""
    path = hub / "repos" / name
    subprocess.run(["git", "init", "-q", "-b", branch, str(path)],
                   check=True, capture_output=True)
    return path


def _repository_with_commit(hub: Path, name: str, branch: str) -> Path:
    """A member repository that stood before the split and holds a commit
    (an adopted member, 5.3)."""
    path = _repository_without_commit(hub, name, branch)
    subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "seed"],
                   cwd=str(path), check=True, capture_output=True)
    return path


def _git(root: Path, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=str(root), check=True,
                          capture_output=True, text=True)
    return done.stdout.strip()


def _head(root: Path) -> str:
    done = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(root),
                          capture_output=True, text=True)
    return done.stdout.strip() or done.stderr.strip().splitlines()[0]


def _sentence(path: Path) -> str:
    """The refusal's stable fragments: the folder named, both remedies."""
    return f"{path}/.git"


# ------------------------------------------------------- world a: the race ---


def test_world_a_the_other_init_ends_midway(tmp_path, monkeypatch):
    """Another process's ``git init`` has made ``repos/app/.git`` and ends
    directly after this process's first read of the member's head: the
    split refuses (exit 1's answer, nothing made for the member) and no
    exception leaves the command. On the base the two reads disagreed —
    the first was answered by the hub's own repository — and the commit's
    call raised the TypeError."""
    hub = make_with_split(tmp_path, third=True)
    member = _half_made(hub, "app")
    _finish_init_after_first_head(monkeypatch, hub, member)
    from vsdd.gates import repos

    try:
        answer = repos.split(hub)
    except TypeError as exc:  # the base's fault, named where it is caught
        raise AssertionError(f"the split raised, not refused: {exc!r}") from exc
    assert answer["ok"] is False, answer
    assert "is not a git repository" in answer["error"], answer
    assert "another vsdd repos split" in answer["error"], answer
    assert "app" not in [row["name"] for row in answer["repos"]], answer


def test_world_b_the_command_answers_exit_1(tmp_path, monkeypatch):
    """The same world through the command: exit 1 with the refusal's
    sentence, never the internal error's exit 2."""
    hub = make_with_split(tmp_path, third=True)
    member = _half_made(hub, "app")
    _finish_init_after_first_head(monkeypatch, hub, member)
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code != 2, (out, err)
    assert "internal error" not in out + err, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    assert "is not a git repository" in data["error"], data
    assert _sentence(member) in data["error"], data
    assert "app" not in [row["name"] for row in data["repos"]], data


# ---------------------------------------- the window's other half: a guard ---


def test_window_other_half_a_finished_init_with_no_commit(tmp_path):
    """The other process's init has ENDED and it has not committed yet (a
    repository with no commit): the split makes the first commit and
    appends — the page's 'commits if it holds no commit'. Green on the
    base too; the guard of the window's other half."""
    hub = make_with_split(tmp_path, third=True)
    member = _repository_without_commit(hub, "app", _branch(hub))
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 0, (out, err)
    data = json.loads(out)
    assert data["ok"] is True and data["error"] == "", data
    assert _git(member, "rev-parse", "HEAD"), "no first commit was made"
    assert "app" in [row["name"] for row in data["repos"]], data


def _branch(hub: Path) -> str:
    from vsdd.state import hub as SH

    return SH.site(hub, "").branch


# ------------------------------------------------ world c: no race at all ---


def test_world_c_a_folder_that_never_becomes_a_repository(tmp_path):
    """A ``.git`` folder that stays empty (an interrupted ``git init``, or a
    stray folder) is refused, untouched: exit 1, the one sentence with both
    remedies, no exclude line for it, ``factory.toml`` byte-equal. On the
    base the folder was appended as a member: exit 0."""
    hub = make_with_split(tmp_path, third=True)
    member = _half_made(hub, "app")
    exclude = hub / ".git" / "info" / "exclude"
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 1, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    assert _sentence(member) in data["error"], data
    assert "another vsdd repos split" in data["error"], data
    assert "git init -b" in data["error"], data
    assert sorted(p.name for p in (member / ".git").iterdir()) == [], \
        "something was written into the folder"
    assert config.read_bytes() == config_before, "the configuration moved"
    lines = exclude.read_bytes().splitlines() if exclude.exists() else []
    assert b"repos/app/" not in lines, "an exclude line was written for it"


# ------------------------------------------ world d: the hub's head unborn ---


def test_world_d_an_unborn_hub_keeps_its_repository(tmp_path):
    """The hub stands on a branch with no commit yet: the split's first
    commit must never land in the hub's repository. The hub's HEAD, its
    refs and the tree of its index are equal before and after. On the base
    the commit was made in the hub, carrying the hub's index."""
    hub = make_with_split(tmp_path, third=True)
    subprocess.run(["git", "checkout", "-q", "--orphan", "lone"], cwd=str(hub),
                   check=True, capture_output=True)
    _half_made(hub, "app")

    def state() -> tuple[list[str], str, str]:
        refs = _git(hub, "for-each-ref", "--format=%(refname)")
        head = _git(hub, "symbolic-ref", "HEAD")
        index = _git(hub, "write-tree")
        return sorted(refs.splitlines()), head, index

    before = state()
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    after = state()
    assert code == 1, (out, err)
    data = json.loads(out)
    assert "is not a git repository" in data["error"], data
    assert before == after, f"the hub's repository moved: {before} -> {after}"


# ------------------------------------- the ceiling on every member call -----


def test_the_ceiling_on_every_member_call(tmp_path, monkeypatch):
    """Every git call of the split whose working directory is a member's
    folder carries ``GIT_CEILING_DIRECTORIES`` naming the hub's root
    resolved: git's search never climbs out of the member into the hub."""
    from vsdd.state import gitrun

    hub = make_with_split(tmp_path, third=True)
    member = hub / "repos" / "app"
    real = gitrun.git
    seen: list[tuple[str, tuple, dict | None]] = []

    def git(cwd, *args, **kwargs):
        try:
            return real(cwd, *args, **kwargs)
        finally:
            seen.append((str(cwd), args, kwargs.get("env")))

    monkeypatch.setattr(gitrun, "git", git)
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 0, (out, err)
    ceiling = str(hub.resolve())
    member_calls = [(cwd, args, env) for cwd, args, env in seen
                    if Path(cwd).resolve() == member.resolve()]
    assert member_calls, "no git call was made in the member's folder"
    for cwd, args, env in member_calls:
        assert isinstance(env, dict) and env.get("GIT_CEILING_DIRECTORIES") == ceiling, \
            f"no ceiling on the call in {cwd}: {args}, env={env}"


# ------------------------------- one read, and never a None subscripted -----


def test_one_read_never_a_none_subscripted(tmp_path, monkeypatch):
    """The read of the member's head made from the making — inside the
    stand-in, the read whose caller's caller is ``_make_member`` — answers
    a commit id, and every other read, the validation's probe included,
    git's own; the member a repository with no commit. No exception leaves
    the command: the making's deciding read found a commit, so no commit
    was owed and no identity was asked. On the base the making read the
    head twice (a ``needs_commit`` read, then the commit branch's own):
    the first was answered by the stand-in and the second by git — None —
    so the identity was never asked where the commit ran, and its call
    subscripted ``identity[0]`` with ``None``: exit 2."""
    from vsdd.state import gitrun

    hub = make_with_split(tmp_path, third=True)
    branch = _branch(hub)
    member = _repository_without_commit(hub, "app", branch)
    real = gitrun.git
    seen = {"heads": 0}
    faked = {"done": False}

    def git(cwd, *args, **kwargs):
        is_head = Path(cwd) == member and args[:1] == ("rev-parse",) and "HEAD" in args
        if is_head:
            seen["heads"] += 1
        if (is_head and not faked["done"]
                and sys._getframe(2).f_code.co_name == "_make_member"):
            faked["done"] = True
            # the making's read answers a commit id, as the hub's own
            # repository wrongly answered the base's first read; every
            # other read — the validation's probe, a second read of the
            # making — reaches git
            return "0" * 40
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git", git)
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert seen["heads"] >= 2, "the member's head was read once"
    assert code != 2, (out, err)
    assert "internal error" not in out + err, (out, err)
    assert code == 0 and json.loads(out)["ok"] is True, (out, err)


def test_the_read_after_init_decides_the_commit(tmp_path, monkeypatch):
    """After the init the head is read once and that read decides the
    commit: another process may have committed into the member in the
    window between the product's ``git init`` and the read — then none is
    made. The stand-in commits in the member directly after the product's
    init call returns, so the member ends with exactly one commit, the
    other process's; with the deciding read dropped the split committed
    again and the member ended with two."""
    from vsdd.state import gitrun

    hub = make_with_split(tmp_path, third=True)
    member = hub / "repos" / "app"
    real = gitrun.git

    def git(cwd, *args, **kwargs):
        done = real(cwd, *args, **kwargs)
        if args[:1] == ("init",) and str(member) in args:
            # the other process commits the moment the product's init has
            # ended, before the deciding read
            subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "other"],
                           cwd=str(member), check=True, capture_output=True)
        return done

    monkeypatch.setattr(gitrun, "git", git)
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 0, (out, err)
    data = json.loads(out)
    assert data["ok"] is True, data
    assert _git(member, "rev-list", "--count", "HEAD") == "1", \
        "the split committed although the member already held a commit"


def test_a_failed_read_is_no_no_commit(tmp_path, monkeypatch):
    """A member that holds a commit whose head cannot be read (git times
    out): the command answers exit 1 with the read's sentence, and the
    member's head is unchanged — a failed read is never taken for 'no
    commit'. On the base the read was swallowed, the split committed again
    into an adopted repository and answered exit 0."""
    from vsdd.state import gitrun

    hub = make_with_split(tmp_path, third=True)
    member = _repository_with_commit(hub, "app", _branch(hub))
    before = _git(member, "rev-parse", "HEAD")
    real = gitrun.git

    def git(cwd, *args, **kwargs):
        is_head = Path(cwd) == member and args[:1] == ("rev-parse",) and "HEAD" in args
        if is_head:
            raise gitrun.GitError(
                "git rev-parse --verify --quiet HEAD timed out after 60 s: boomed",
                124, "boomed")
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git", git)
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 1, (out, err)
    data = json.loads(out)
    assert "git could not read the member app" in data["error"], data
    assert "run the same command again" in data["error"], data
    assert _git(member, "rev-parse", "HEAD") == before, "a commit was added"


def test_a_failed_locate_is_no_no_commit(tmp_path, monkeypatch):
    """A member that holds a commit whose repository cannot be located (git
    times out on the question that names the member's own ``.git``, asked
    before the head is read): the command answers exit 1 with the read's
    sentence, the member is not appended and its head is unchanged — a
    failed read of either question is never taken for 'no commit'
    (fix-hub-split-race-C2-1: the stand-in of the test above fails only the
    calls that name HEAD, so this refusal had no test that fails without
    it). ORCH-814 adds the three assertions the landed test lacked: the
    configuration byte-equal, no exclude line, the member's folder (head
    and refs) as it was."""
    from vsdd.state import gitrun

    hub = make_with_split(tmp_path, third=True)
    member = _repository_with_commit(hub, "app", _branch(hub))
    before = _git(member, "rev-parse", "HEAD")
    standing = _member_state(member)
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    real = gitrun.git
    failed = []

    def git(cwd, *args, **kwargs):
        if Path(cwd) == member and "--absolute-git-dir" in args:
            failed.append(args)
            raise gitrun.GitError(
                "git rev-parse --absolute-git-dir timed out after 60 s: boomed",
                124, "boomed")
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git", git)
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert failed, "the stand-in never met the locating call"
    assert code == 1, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    assert "git could not read the member app" in data["error"], data
    assert "run the same command again" in data["error"], data
    assert "app" not in [row["name"] for row in data["repos"]], data
    assert _git(member, "rev-parse", "HEAD") == before, "a commit was added"
    assert _git(member, "rev-list", "--count", "HEAD") == "1", "a commit was added"
    # the five-fold check of the round's rider (ORCH-814): factory.toml
    # byte-equal, no exclude line, the member's folder as it was
    assert config.read_bytes() == config_before, "the configuration moved"
    assert b"repos/app/" not in _exclude_lines(hub), "an exclude line was written"
    assert _member_state(member) == standing, "the member's folder changed"


# -------------------------------------- the linked shape on every machine ---


def test_the_linked_shape(tmp_path):
    """A hub whose root is reached through a link the test makes (a macOS
    temp folder's shape): a free member is made, and an empty ``.git``
    folder is refused — the ceiling holds through the link."""
    (tmp_path / "one").mkdir()
    hub = make_with_split(tmp_path / "one", third=True)
    link = tmp_path / "hub-link"
    os.symlink(hub, link)
    code, out, err = vsdd(link, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 0, (out, err)
    data = json.loads(out)
    assert data["ok"] is True, data
    member = hub / "repos" / "app"
    assert _git(member, "rev-parse", "HEAD"), "the member was not committed"
    top = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=str(member),
                         capture_output=True, text=True)
    assert top.stdout.strip().endswith("repos/app"), top.stdout

    (tmp_path / "two").mkdir()
    hub2 = make_with_split(tmp_path / "two", third=True)
    member2 = _half_made(hub2, "app")
    link2 = tmp_path / "hub2-link"
    os.symlink(hub2, link2)
    code2, out2, err2 = vsdd(link2, "repos", "split", "--json", key=SESSION,
                             tmp=tmp_path)
    assert code2 == 1, (out2, err2)
    data2 = json.loads(out2)
    # the sentence spells the path as the command was given the hub: through
    # the link, as _validate_free's own refusal spells it
    assert _sentence(link2 / "repos" / "app") in data2["error"], data2
    assert sorted(p.name for p in (member2 / ".git").iterdir()) == [], \
        "something was written into the folder"


def test_a_hub_under_an_unresolved_root():
    """The linked-temp leg of the report: a hub that stands under
    ``tempfile.mkdtemp()``, not the runner's ``tmp_path``, so the root's
    spelling reaches the command unresolved: the empty ``.git`` folder is
    refused there too."""
    root = Path(tempfile.mkdtemp(prefix="fhsr-unresolved-"))
    try:
        hub = make_with_split(root, third=True)
        member = _half_made(hub, "app")
        code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                              tmp=root)
        assert code == 1, (out, err)
        data = json.loads(out)
        assert _sentence(member) in data["error"], data
        assert sorted(p.name for p in (member / ".git").iterdir()) == []
    finally:
        import shutil

        shutil.rmtree(root, ignore_errors=True)


# -------------------- a hub root that holds ':' (the ceiling is a list) ----


def test_a_colon_root_world_c(tmp_path):
    """``GIT_CEILING_DIRECTORIES`` is a colon-separated list in which a
    colon cannot be escaped: for a hub whose root holds one, the single
    entry splits into pieces that are not the hub's root, and git's search
    would climb from the member's folder into the hub's repository again.
    The read is held by identity as well as by the ceiling: the
    not-a-repository refusal is answered unless git names the member's own
    ``.git`` — the empty folder is refused, untouched (world c on such a
    root). On an unchecked ceiling the folder was appended: exit 0."""
    hub = make_with_split(tmp_path / "co:lon", third=True)
    member = _half_made(hub, "app")
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 1, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    assert _sentence(member) in data["error"], data
    assert "another vsdd repos split" in data["error"], data
    assert sorted(p.name for p in (member / ".git").iterdir()) == [], \
        "something was written into the folder"
    assert config.read_bytes() == config_before, "the configuration moved"


def test_a_colon_root_world_d(tmp_path):
    """World d on a hub root that holds ':': the hub stands on a branch
    with no commit yet and the member's ``.git`` folder is empty. Without
    the identity check git's search climbs into the hub's repository and
    the split's first commit is written into the hub's unborn branch; held
    by identity, the hub's refs, its HEAD and the tree of its index are
    equal before and after."""
    hub = make_with_split(tmp_path / "co:lon", third=True)
    subprocess.run(["git", "checkout", "-q", "--orphan", "lone"], cwd=str(hub),
                   check=True, capture_output=True)
    member = _half_made(hub, "app")

    def state() -> tuple[list[str], str, str]:
        refs = _git(hub, "for-each-ref", "--format=%(refname)")
        head = _git(hub, "symbolic-ref", "HEAD")
        index = _git(hub, "write-tree")
        return sorted(refs.splitlines()), head, index

    before = state()
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 1, (out, err)
    data = json.loads(out)
    assert _sentence(member) in data["error"], data
    assert sorted(p.name for p in (member / ".git").iterdir()) == []
    assert before == state(), "the hub's repository moved"


# ------------------------- validated before anything is made (5.1, M4) -----


def test_validated_before_anything_is_made(tmp_path):
    """Two new members, the second holding a ``.git`` folder that is no
    repository: the refusal comes from the validation, before anything is
    made — the first member's folder does not exist (5.1)."""
    hub = make_with_split(tmp_path, third=True)
    architecture = hub / ".factory" / "specs" / "architecture"
    (architecture / "SS-04.md").write_text(
        "---\nid: SS-04\ntitle: \"The beta subsystem\"\nstatus: active\n"
        "repo: beta\n---\n\n## Behavior\n\nThe beta subsystem holds.\n",
        encoding="utf-8")
    _half_made(hub, "beta")
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 1, (out, err)
    data = json.loads(out)
    assert "is not a git repository" in data["error"], data
    assert not (hub / "repos" / "app").exists(), "the first member was made"


def test_the_folder_may_arrive_after_the_validation(tmp_path, monkeypatch):
    """The making's own refusal: the member's ``.git`` folder is read as a
    repository by the validation, and git does not read it any more when
    the making reads the head (another process's interference in the
    window between the two): exit 1 with the sentence, nothing made. On
    the base the read was swallowed and the split committed again."""
    from vsdd.state import gitrun

    hub = make_with_split(tmp_path, third=True)
    member = _repository_with_commit(hub, "app", _branch(hub))
    before = _git(member, "rev-parse", "HEAD")
    exclude = hub / ".git" / "info" / "exclude"
    real = gitrun.git
    seen = {"heads": 0}

    def git(cwd, *args, **kwargs):
        is_head = Path(cwd) == member and args[:1] == ("rev-parse",) and "HEAD" in args
        if is_head:
            seen["heads"] += 1
            if seen["heads"] > 1:
                # the folder arrived after the validation: no repository
                raise gitrun.GitError(
                    "git rev-parse --verify --quiet HEAD exited 128: "
                    "fatal: not a git repository (or any of the parent "
                    "directories): .git", 128,
                    "fatal: not a git repository (or any of the parent "
                    "directories): .git")
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git", git)
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 1, (out, err)
    data = json.loads(out)
    assert _sentence(member) in data["error"], data
    assert _git(member, "rev-parse", "HEAD") == before, "a commit was added"
    lines = exclude.read_bytes().splitlines() if exclude.exists() else []
    assert b"repos/app/" not in lines, "an exclude line was written for it"
    assert "app" not in [row["name"] for row in data["repos"]], data


# ------------- ORCH-814: the five untested arms of the split's refusals -----


def _exclude_lines(hub: Path) -> list[bytes]:
    """The hub's ``.git/info/exclude`` split to lines, empty when the file
    does not stand: the check of 'no exclude line was written'."""
    exclude = hub / ".git" / "info" / "exclude"
    return exclude.read_bytes().splitlines() if exclude.exists() else []


def _member_state(member: Path) -> str:
    """What 'the member's folder as it was' reads for a repository the
    split must not touch: its head and every ref with its object, so a
    second commit shows either way."""
    return _git(member, "rev-parse", "HEAD") + "\n" + _git(
        member, "for-each-ref", "--format=%(refname) %(objectname)")


def test_a_timed_out_head_read_with_empty_stderr_is_refused(tmp_path, monkeypatch):
    """The head's read answers the timeout code with nothing on standard
    error (a hung git writes none): exit 1 with the read's sentence, the
    configuration byte-equal, no exclude line, the member's folder as it
    was. The condition of the head's read asks for exit 1 AND an empty
    stderr; with the exit code dropped from it, the timed-out read is
    taken for 'no commit', the split commits into the adopted member
    again and answers exit 0 — both landed tests of a failed read name a
    stderr ('boomed'), so neither reaches the arm (ORCH-767's fault on
    the head's read, held by no test)."""
    from vsdd.state import gitrun

    hub = make_with_split(tmp_path, third=True)
    member = _repository_with_commit(hub, "app", _branch(hub))
    before = _git(member, "rev-parse", "HEAD")
    standing = _member_state(member)
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    real = gitrun.git

    def git(cwd, *args, **kwargs):
        is_head = Path(cwd) == member and args[:1] == ("rev-parse",) and "HEAD" in args
        if is_head:
            raise gitrun.GitError(
                "git rev-parse --verify --quiet HEAD timed out after 60 s",
                124, "")
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git", git)
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 1, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    assert "git could not read the member app" in data["error"], data
    assert "run the same command again" in data["error"], data
    assert config.read_bytes() == config_before, "the configuration moved"
    assert b"repos/app/" not in _exclude_lines(hub), "an exclude line was written"
    assert _git(member, "rev-parse", "HEAD") == before, "a commit was added"
    assert _member_state(member) == standing, "the member's folder changed"


def test_an_exit_1_head_read_with_a_warning_is_refused(tmp_path, monkeypatch):
    """The head's read answers exit 1 with a warning on standard error (no
    repository of ours writes that on this question): exit 1 with the
    read's sentence, the configuration byte-equal, no exclude line, the
    member's folder as it was. With the stderr half dropped from the
    condition of the head's read, the warned read is taken for 'no
    commit' and the split commits into the adopted member again."""
    from vsdd.state import gitrun

    hub = make_with_split(tmp_path, third=True)
    member = _repository_with_commit(hub, "app", _branch(hub))
    before = _git(member, "rev-parse", "HEAD")
    standing = _member_state(member)
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    real = gitrun.git

    def git(cwd, *args, **kwargs):
        is_head = Path(cwd) == member and args[:1] == ("rev-parse",) and "HEAD" in args
        if is_head:
            raise gitrun.GitError(
                "git rev-parse --verify --quiet HEAD exited 1: "
                "warning: the HEAD reflog is missing", 1,
                "warning: the HEAD reflog is missing")
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git", git)
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 1, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    assert "git could not read the member app" in data["error"], data
    assert "run the same command again" in data["error"], data
    assert config.read_bytes() == config_before, "the configuration moved"
    assert b"repos/app/" not in _exclude_lines(hub), "an exclude line was written"
    assert _git(member, "rev-parse", "HEAD") == before, "a commit was added"
    assert _member_state(member) == standing, "the member's folder changed"


def test_the_not_a_repository_sentence_names_both_remedies(tmp_path):
    """The not-a-repository refusal is the person's only guide in the
    window where another ``vsdd repos split`` may be making the member:
    the sentence carries both remedies — run the same command again, or
    complete the member by hand (``git init -b``). With 'run the same
    command again' dropped from the sentence nothing else fails, so the
    wording is held here."""
    hub = make_with_split(tmp_path, third=True)
    member = _half_made(hub, "app")
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 1, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    assert _sentence(member) in data["error"], data
    assert "another vsdd repos split may be making the member" in data["error"], data
    assert "run the same command again" in data["error"], data
    assert "complete it yourself" in data["error"], data
    assert "git init -b" in data["error"], data


def test_a_failed_first_commit_refuses_and_appends_nothing(tmp_path, monkeypatch):
    """The member's first commit is refused by git (exit 128): exit 1 with
    the commit's sentence — ``git refused the first commit of app`` — the
    configuration byte-equal, no exclude line, no commit in the member.
    With the refusal after the failed first commit replaced by ``pass``,
    the split answers exit 0 with the member appended to factory.toml and
    no commit in it (an arm there before the unit)."""
    from vsdd.state import gitrun

    hub = make_with_split(tmp_path, third=True)
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    real = gitrun.git
    seen = []

    def git(cwd, *args, **kwargs):
        if Path(cwd) == hub / "repos" / "app" and "commit" in args:
            seen.append(args)
            raise gitrun.GitError(
                "git commit --allow-empty exited 128: "
                "fatal: unable to write ref", 128,
                "fatal: unable to write ref")
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git", git)
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert seen, "the stand-in never met the first commit"
    assert code == 1, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    assert "git refused the first commit of app" in data["error"], data
    assert config.read_bytes() == config_before, "the configuration moved"
    assert b"repos/app/" not in _exclude_lines(hub), "an exclude line was written"
    done = subprocess.run(["git", "rev-parse", "HEAD"],
                          cwd=str(hub / "repos" / "app"),
                          capture_output=True, text=True)
    assert done.returncode != 0, "a commit stands in the member"


def test_a_refused_init_names_the_init(tmp_path, monkeypatch):
    """The member's ``git init`` is refused by git (exit 128): exit 1
    naming the init — ``git refused the member app`` — and not the
    not-a-repository sentence, which blames a concurrent split. With the
    init's refusal replaced by ``pass``, the read that follows answers
    the not-a-repository refusal (nothing holds git to the member's
    folder): the split still refuses, with a misleading sentence (an arm
    there before the unit)."""
    from vsdd.state import gitrun

    hub = make_with_split(tmp_path, third=True)
    member = hub / "repos" / "app"
    member.mkdir(parents=True)  # an empty member folder is free (5.3)
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    real = gitrun.git
    seen = []

    def git(cwd, *args, **kwargs):
        if args[:1] == ("init",):
            seen.append(args)
            raise gitrun.GitError(
                "git init exited 128: fatal: boom", 128, "fatal: boom")
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git", git)
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert seen, "the stand-in never met the init"
    assert code == 1, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    assert "git refused the member app" in data["error"], data
    assert "is not a git repository" not in data["error"], data
    assert config.read_bytes() == config_before, "the configuration moved"
    assert b"repos/app/" not in _exclude_lines(hub), "an exclude line was written"
    assert sorted(p.name for p in member.iterdir()) == [], \
        "something was written into the folder"


# ------- the identity check compares folders, not spellings (C2-2) ---------


def test_another_spelling_of_the_same_git_dir(tmp_path, monkeypatch):
    """Git answers ``--absolute-git-dir`` from its own ``getcwd`` and its
    own realpath, while the identity check built the other side from the
    root's spelling: where the two spell one folder differently, an
    ordinary member was refused 'is not a git repository' on every run,
    and the remedy the sentence names does not help. Here a stand-in
    answers the real ``--absolute-git-dir`` of every read with the hub's
    path spelled through a link to the hub: the folders are compared, and
    the split makes the member — exit 0, app appended and committed. On
    the base the string comparison refused it (exit 1). Where a spelling
    difference could happen for real — a case-insensitive macOS volume
    with the root given in another case than the stored one — is the
    hosted run's to show: this worker is Linux and case-sensitive."""
    from vsdd.state import gitrun

    hub = make_with_split(tmp_path, third=True)
    other = tmp_path / "other-spelling"
    os.symlink(hub, other)
    real = gitrun.git

    def git(cwd, *args, **kwargs):
        answer = real(cwd, *args, **kwargs)
        if "--absolute-git-dir" in args:
            answer = answer.replace(str(hub.resolve()), str(other))
        return answer

    monkeypatch.setattr(gitrun, "git", git)
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 0, (out, err)
    data = json.loads(out)
    assert data["ok"] is True and data["error"] == "", data
    assert "app" in [row["name"] for row in data["repos"]], data
    member = hub / "repos" / "app"
    assert _git(member, "rev-parse", "HEAD"), "the member was not committed"


def test_another_spelling_case_variant(tmp_path):
    """The spelling world's case variant: the hub's root given with its
    last component upper-cased — the same folder on a case-insensitive
    volume, spelled differently than the stored one (where a spelling
    difference happens for real; fix-hub-split-race-C2-2, the rider's
    macOS leg). The folders are compared: the split makes the member —
    exit 0, ok true, app appended and committed. The hosted macOS leg
    shows it red on the string comparison of the break row
    fhsr-folders-not-spellings, whose tests name this test. SKIPPED ON
    LINUX: this worker's disk is case-sensitive, so the variant cannot
    be measured here; the probe below decides."""
    (tmp_path / "CaseProbe").touch()
    if not (tmp_path / "caseprobe").exists():
        pytest.skip("the volume is case-sensitive: the case variant is the "
                    "hosted macOS run's to show")
    hub = make_with_split(tmp_path, third=True)
    other = hub.with_name(hub.name.upper())
    assert other != hub, "the volume upper-cased nothing: no case variant"
    code, out, err = vsdd(other, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 0, (out, err)
    data = json.loads(out)
    assert data["ok"] is True and data["error"] == "", data
    assert "app" in [row["name"] for row in data["repos"]], data
    member = hub / "repos" / "app"
    assert _git(member, "rev-parse", "HEAD"), "the member was not committed"


# --- a member whose .git is the hub's own repository (ORCH-802) ------------


def _member_dotgit_linked(hub: Path, name: str, target: Path) -> Path:
    """The finding's shape, made by hand: ``repos/<name>`` holds nothing
    but ``.git``, a symbolic link to ``target``."""
    path = hub / "repos" / name
    path.mkdir(parents=True)
    os.symlink(target, path / ".git")
    return path


def test_the_member_linked_to_the_hubs_git_is_refused(tmp_path):
    """A member whose ``.git`` is a link to the hub's own ``.git``, the
    hub's head born: the split refuses the link, untouched — it never
    adopts the hub's repository as the member. On the base it was adopted:
    exit 0, app appended, an exclude line written, the hub's head read for
    the member."""
    hub = make_with_split(tmp_path, third=True)
    member = _member_dotgit_linked(hub, "app", hub / ".git")
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()

    def state() -> tuple[str, list[str], str]:
        head = _git(hub, "symbolic-ref", "HEAD")
        refs = _git(hub, "for-each-ref", "--format=%(refname)")
        return head, sorted(refs.splitlines()), _git(hub, "write-tree")

    before = state()
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 1, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    assert _sentence(member) in data["error"], data
    assert "is the hub's own repository" in data["error"], data
    # turned from the fragment 'name another member' to the whole amended
    # sentence, which gains 'or the folder' (co-final-product-77-r2-C2-1's
    # world r06: a .git directory moved in by hand is no link): the old
    # assertion was `assert "name another member" in data["error"]`
    assert data["error"] == (
        f"repos split: {member / '.git'} is the hub's own repository: "
        "a member holds a repository of its own — remove the link or the "
        "folder, give the member a repository of its own, or name another "
        "member"
    ), data
    assert "app" not in [row["name"] for row in data["repos"]], data
    assert b"repos/app/" not in _exclude_lines(hub), "an exclude line was written"
    assert config.read_bytes() == config_before, "the configuration moved"
    assert state() == before, "the hub's repository moved"
    assert (member / ".git").is_symlink(), "the link was touched"
    assert (member / ".git").resolve() == (hub / ".git").resolve()


def test_the_member_linked_to_the_hubs_git_is_refused_head_unborn(tmp_path):
    """The same link with the hub on a branch that has no commit yet: the
    split's first commit must never be written into the hub's repository —
    the split refuses the linked member, and the hub's HEAD, its refs and
    the tree of its index are equal before and after. On the base the
    commit 'member repository: made by vsdd repos split' stood on the
    hub's branch."""
    hub = make_with_split(tmp_path, third=True)
    subprocess.run(["git", "checkout", "-q", "--orphan", "lone"], cwd=str(hub),
                   check=True, capture_output=True)
    member = _member_dotgit_linked(hub, "app", hub / ".git")
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()

    def state() -> tuple[str, list[str], str]:
        head = _git(hub, "symbolic-ref", "HEAD")
        refs = _git(hub, "for-each-ref", "--format=%(refname)")
        return head, sorted(refs.splitlines()), _git(hub, "write-tree")

    before = state()
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 1, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    assert _sentence(member) in data["error"], data
    assert "is the hub's own repository" in data["error"], data
    assert "app" not in [row["name"] for row in data["repos"]], data
    assert b"repos/app/" not in _exclude_lines(hub), "an exclude line was written"
    assert config.read_bytes() == config_before, "the configuration moved"
    assert state() == before, "the hub's repository moved"
    assert (member / ".git").is_symlink(), "the link was touched"


# ---- the guard's three narrow answers, fail closed (C1-1) ------------------


def test_a_member_answer_of_a_missing_folder_is_refused(tmp_path, monkeypatch):
    """The member's ``--absolute-git-dir`` answers a folder that cannot be
    stated (the member's ``.git`` moved between git's answer and the
    comparison): exit 1 with the not-a-repository sentence, nothing made,
    no exclude line. The comparison stands in a try whose OSError the
    not-a-repository refusal answers (co-final-product-77-C1-1 (1)); with
    the try removed the command answers exit 2, ``internal error:
    FileNotFoundError``."""
    from vsdd.state import gitrun

    hub = make_with_split(tmp_path, third=True)
    member = _repository_with_commit(hub, "app", _branch(hub))
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    real = gitrun.git

    def git(cwd, *args, **kwargs):
        answer = real(cwd, *args, **kwargs)
        if Path(cwd) == member and "--absolute-git-dir" in args:
            return answer + "-gone"
        return answer

    monkeypatch.setattr(gitrun, "git", git)
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 1, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    assert _sentence(member) in data["error"], data
    assert "app" not in [row["name"] for row in data["repos"]], data
    assert b"repos/app/" not in _exclude_lines(hub), "an exclude line was written"
    assert config.read_bytes() == config_before, "the configuration moved"


def test_the_hubs_unreadable_repository_is_refused(tmp_path, monkeypatch):
    """The hub's own common directory cannot be answered (git fails at the
    hub's root, on the read that asks ``git rev-parse --git-common-dir``
    there): exit 1 with 'the hub's own repository could not be read',
    nothing made, no exclude line. The hub read's GitError is
    answered by that refusal (co-final-product-77-C1-1 (2)); with the
    clause removed the command answers exit 2, ``internal error:
    GitError``."""
    from vsdd.state import gitrun

    hub = make_with_split(tmp_path, third=True)
    _repository_with_commit(hub, "app", _branch(hub))
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    real = gitrun.git

    def git(cwd, *args, **kwargs):
        if Path(cwd) == hub and "--git-common-dir" in args:
            raise gitrun.GitError(
                "git rev-parse --git-common-dir timed out after 60 s: boomed",
                124, "boomed")
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git", git)
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 1, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    assert "the hub's own repository could not be read" in data["error"], data
    assert "run the same command again" in data["error"], data
    assert "app" not in [row["name"] for row in data["repos"]], data
    assert b"repos/app/" not in _exclude_lines(hub), "an exclude line was written"
    assert config.read_bytes() == config_before, "the configuration moved"


def test_the_hubs_unstatable_git_dir_refuses_the_link(tmp_path, monkeypatch):
    """R11's world, the hub's answer a folder that cannot be stated: the
    member's ``.git`` is a link to the hub's own ``.git`` and the hub's
    common-directory read answers ``<answer>-gone``. The guard on the
    hub's own repository must refuse, never pass where it cannot measure:
    exit 1 with the could-not-be-read sentence, the hub's HEAD, refs,
    index tree and factory.toml equal before and after, the link
    untouched. On the mark the guard's OSError answered 'no' — the hub's
    repository was adopted as the member, exit 0 — so this test is red on
    the mark (co-final-product-77-C1-1 (3))."""
    from vsdd.state import gitrun

    hub = make_with_split(tmp_path, third=True)
    member = _member_dotgit_linked(hub, "app", hub / ".git")
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()

    def state() -> tuple[str, list[str], str]:
        head = _git(hub, "symbolic-ref", "HEAD")
        refs = _git(hub, "for-each-ref", "--format=%(refname)")
        return head, sorted(refs.splitlines()), _git(hub, "write-tree")

    before = state()
    real = gitrun.git

    def git(cwd, *args, **kwargs):
        answer = real(cwd, *args, **kwargs)
        if Path(cwd) == hub and "--git-common-dir" in args:
            return answer + "-gone"
        return answer

    monkeypatch.setattr(gitrun, "git", git)
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 1, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    assert "the hub's own repository could not be read" in data["error"], data
    assert "app" not in [row["name"] for row in data["repos"]], data
    assert b"repos/app/" not in _exclude_lines(hub), "an exclude line was written"
    assert config.read_bytes() == config_before, "the configuration moved"
    assert state() == before, "the hub's repository moved"
    assert (member / ".git").is_symlink(), "the link was touched"
    assert (member / ".git").resolve() == (hub / ".git").resolve()


def test_the_members_git_gone_before_the_hub_read_is_refused(tmp_path, monkeypatch):
    """The member's ``.git`` is gone when the guard on the hub's own
    repository states it — another process moved it between the identity
    check and the hub's common-directory read: exit 1 with the
    not-a-repository sentence, nothing made, no exclude line, the
    configuration untouched. The stat of the member's side stands in a try
    whose OSError the not-a-repository refusal answers
    (co-final-product-77-C2-1, the fourth failure point of the guard); with
    the try removed the command answers exit 2, ``internal error:
    FileNotFoundError``."""
    from vsdd.state import gitrun

    hub = make_with_split(tmp_path, third=True)
    member = _repository_with_commit(hub, "app", _branch(hub))
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    real = gitrun.git
    moved = {"times": 0}

    def git(cwd, *args, **kwargs):
        if Path(cwd) == hub and "--git-common-dir" in args and not moved["times"]:
            # the other process, directly before the hub's own read answers
            (member / ".git").rename(member / "moved-git")
            moved["times"] += 1
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git", git)
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert moved["times"] == 1, "the hub's own read was never asked: the world was not reached"
    assert code == 1, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    assert _sentence(member) in data["error"], data
    assert "is not a git repository" in data["error"], data
    assert "app" not in [row["name"] for row in data["repos"]], data
    assert b"repos/app/" not in _exclude_lines(hub), "an exclude line was written"
    assert config.read_bytes() == config_before, "the configuration moved"
    assert (member / "moved-git").is_dir(), "the moved folder was touched"


def test_a_failed_common_dir_read_of_the_member_is_refused(tmp_path, monkeypatch):
    """The guard's own question to the member — ``git rev-parse
    --git-common-dir``, asked in the member's folder under the member's
    ceiling — cannot be answered (git times out): exit 1 with the read's
    sentence, the configuration byte-equal, no exclude line, nothing made.
    A failed read is never taken for 'no': the read stands in a try whose
    GitError the not-a-repository refusal (where git names no repository)
    or the member read's refusal answers (the guard's fifth failure
    point, ORCH-947); with the try removed the command answers exit 2,
    ``internal error: GitError``."""
    from vsdd.state import gitrun

    hub = make_with_split(tmp_path, third=True)
    member = _repository_with_commit(hub, "app", _branch(hub))
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    real = gitrun.git
    asked = []

    def git(cwd, *args, **kwargs):
        if Path(cwd) == member and "--git-common-dir" in args:
            asked.append(args)
            raise gitrun.GitError(
                "git rev-parse --git-common-dir timed out after 60 s: boomed",
                124, "boomed")
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git", git)
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert asked, "the guard's question to the member was never asked"
    assert code == 1, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    assert "git could not read the member app" in data["error"], data
    assert "run the same command again" in data["error"], data
    assert "app" not in [row["name"] for row in data["repos"]], data
    assert b"repos/app/" not in _exclude_lines(hub), "an exclude line was written"
    assert config.read_bytes() == config_before, "the configuration moved"


# ---- the guard's failure points, one table: each exit 1, never 0 or 2 ------
#
# co-final-product-77-r2-C1-2: a clause of the guard on the hub's own
# repository that no test reaches is closed by a row here — each row one
# stand-in on the product's one git helper, failing exactly one read of the
# guard, and the refusal sentence that read owes, through the command as the
# file's other tests go. A new clause becomes a new row, with a break row.

_NOT_A_REPOSITORY_ROW = (
    "is not a git repository",
    "another vsdd repos split may be making the member",
    "run the same command again",
    "git init -b",
)
_MEMBER_READ_ROW = ("git could not read the member app",
                    "run the same command again")
_HUB_READ_ROW = ("the hub's own repository could not be read",
                 "run the same command again")

_FAILURE_POINT_ROWS = [
    ("locate-read-boomed", _MEMBER_READ_ROW),
    ("locate-answer-unstatable", _NOT_A_REPOSITORY_ROW),
    ("common-dir-read-not-a-repository", _NOT_A_REPOSITORY_ROW),
    ("common-dir-read-boomed", _MEMBER_READ_ROW),
    ("member-side-unstatable", _NOT_A_REPOSITORY_ROW),
    ("hub-read-boomed", _HUB_READ_ROW),
    ("hub-answer-unstatable", _HUB_READ_ROW),
]


@pytest.mark.parametrize(
    "row,owed", _FAILURE_POINT_ROWS,
    ids=[name for name, _ in _FAILURE_POINT_ROWS])
def test_the_guards_failure_point_is_refused(tmp_path, monkeypatch, row, owed):
    """One row of the failure-point table: the guard's read named by the row
    fails, and the split answers exit 1 — never 0, never exit 2's internal
    error — with the sentence the read owes, nothing made, no exclude line,
    the configuration byte-equal and the hub's HEAD, refs and index tree
    unchanged. The row common-dir-read-not-a-repository reaches the branch
    the prose tests miss: a member's ``--git-common-dir`` read whose
    standard error names no repository of ours answers the not-a-repository
    refusal, not the could-not-read one (r2-C1-2 (1))."""
    from vsdd.state import gitrun

    hub = make_with_split(tmp_path, third=True)
    member = _repository_with_commit(hub, "app", _branch(hub))
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()

    def state():
        return (_git(hub, "symbolic-ref", "HEAD"),
                sorted(_git(hub, "for-each-ref", "--format=%(refname)").splitlines()),
                _git(hub, "write-tree"))

    before = state()
    real = gitrun.git
    acted = {"n": 0}

    def git(cwd, *args, **kwargs):
        where = Path(cwd)
        if where == member and "--absolute-git-dir" in args:
            if row == "locate-read-boomed":
                acted["n"] += 1
                raise gitrun.GitError(
                    "git rev-parse --absolute-git-dir timed out after 60 s: "
                    "boomed", 124, "boomed")
            if row == "locate-answer-unstatable":
                acted["n"] += 1
                return real(cwd, *args, **kwargs) + "-gone"
        if where == member and "--git-common-dir" in args:
            if row == "common-dir-read-not-a-repository":
                acted["n"] += 1
                raise gitrun.GitError(
                    "git rev-parse --git-common-dir exited 128: fatal: "
                    "not a git repository (or any of the parent "
                    "directories): .git", 128,
                    "fatal: not a git repository (or any of the parent "
                    "directories): .git")
            if row == "common-dir-read-boomed":
                acted["n"] += 1
                raise gitrun.GitError(
                    "git rev-parse --git-common-dir timed out after 60 s: "
                    "boomed", 124, "boomed")
        if where == hub and "--git-common-dir" in args:
            if row == "hub-read-boomed":
                acted["n"] += 1
                raise gitrun.GitError(
                    "git rev-parse --git-common-dir timed out after 60 s: "
                    "boomed", 124, "boomed")
            if row == "hub-answer-unstatable":
                acted["n"] += 1
                return real(cwd, *args, **kwargs) + "-gone"
            if row == "member-side-unstatable" and not acted["n"]:
                # the member's .git is gone when the guard states it
                acted["n"] += 1
                (member / ".git").rename(member / "moved-git")
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git", git)
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert acted["n"] >= 1, "the stand-in never met its call: the row's failure point was not reached"
    assert code == 1, (out, err)
    assert "internal error" not in out + err, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    for fragment in owed:
        assert fragment in data["error"], (row, data)
    assert "app" not in [r["name"] for r in data["repos"]], data
    assert b"repos/app/" not in _exclude_lines(hub), "an exclude line was written"
    assert config.read_bytes() == config_before, "the configuration moved"
    assert state() == before, "the hub's repository moved"


def test_the_double_race_is_refused_at_the_members_stat(tmp_path, monkeypatch):
    """The fourth failure point's clause, distinguished from the head read's
    own refusal (r2-C1-2 (2)): the member's ``.git`` is renamed away when
    the hub's common directory is asked, and a link to the hub's own
    ``.git`` is laid in its place before the head read. The guard refuses at
    the member's stat — exit 1 with the not-a-repository sentence, the
    hub's HEAD, refs and index tree unchanged, the head read never reached.
    With the clause answering ``False`` instead, the guard passes, the head
    read answers the HUB's head through the laid link — the hub's
    repository is read for the member — and the split is refused only
    later, by ORCH-802's sentence at the making's own guard."""
    from vsdd.state import gitrun

    hub = make_with_split(tmp_path, third=True)
    member = _repository_with_commit(hub, "app", _branch(hub))
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()

    def state():
        return (_git(hub, "symbolic-ref", "HEAD"),
                sorted(_git(hub, "for-each-ref", "--format=%(refname)").splitlines()),
                _git(hub, "write-tree"))

    before = state()
    real = gitrun.git
    acted = {"renamed": 0, "linked": 0}

    def git(cwd, *args, **kwargs):
        where = Path(cwd)
        if where == hub and "--git-common-dir" in args and not acted["renamed"]:
            acted["renamed"] += 1
            (member / ".git").rename(member / "moved-git")
        elif (where == member and "HEAD" in args and "--verify" in args
              and not (member / ".git").exists()):
            acted["linked"] += 1
            os.symlink(hub / ".git", member / ".git")
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git", git)
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert acted["renamed"] == 1, "the member's .git never vanished: the world was not reached"
    assert acted["linked"] == 0, "the head read ran although the member's side could not be stated"
    assert code == 1, (out, err)
    assert "internal error" not in out + err, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    assert _sentence(member) in data["error"], data
    assert "is not a git repository" in data["error"], data
    assert "app" not in [row["name"] for row in data["repos"]], data
    assert b"repos/app/" not in _exclude_lines(hub), "an exclude line was written"
    assert config.read_bytes() == config_before, "the configuration moved"
    assert state() == before, "the hub's repository moved"
    assert (member / "moved-git").is_dir(), "the moved folder was touched"


# ---- a git directory inside the hub whose COMMON directory is outside ------
# (r2-C1-3): the first commit writes its objects and its branch ref into the
# COMMON directory, so the way (A) question alone does not hold the bound.


def test_a_common_directory_outside_the_hub_is_refused(tmp_path):
    """A member whose ``.git`` is a real directory inside the hub but whose
    COMMON directory lies outside it — the admin folder of a worktree of an
    outer repository moved in by hand, its ``commondir`` written absolute to
    the outer ``.git``. The split's first commit writes into the common
    directory: refused before anything is made, the head unborn here, and
    the repository outside keeps its tree. On the base the split answered
    exit 0, app appended, and four entries changed outside the hub
    (co-final-product-77-r2-C1-3)."""
    hub = make_with_split(tmp_path / "hub", third=True)
    outer = tmp_path / "outer"
    outer.mkdir()
    subprocess.run(["git", "init", "-q", "-b", _branch(hub), str(outer)],
                   check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "seed"],
                   cwd=str(outer), check=True, capture_output=True)
    tree = tmp_path / "wt-tree"
    subprocess.run(["git", "worktree", "add", "--detach", str(tree)],
                   cwd=str(outer), check=True, capture_output=True)
    subprocess.run(["git", "checkout", "-q", "--orphan", "wt-app"],
                   cwd=str(tree), check=True, capture_output=True)
    admin = outer / ".git" / "worktrees" / tree.name
    member = hub / "repos" / "app"
    member.mkdir(parents=True)
    shutil.copytree(admin, member / ".git")
    (member / ".git" / "commondir").write_text(f"{outer / '.git'}\n",
                                               encoding="utf-8")
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    outer_before = _tree_listing(outer / ".git")
    member_before = _tree_listing(member / ".git")
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 1, (out, err)
    assert "internal error" not in out + err, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    assert _sentence(member) in data["error"], data
    assert "common directory" in data["error"], data
    assert "lies outside the hub" in data["error"], data
    assert "move the repository under repos/app" in data["error"], data
    assert "name another member" in data["error"], data
    assert "app" not in [row["name"] for row in data["repos"]], data
    assert _tree_listing(outer / ".git") == outer_before, \
        "the repository outside changed"
    assert _tree_listing(member / ".git") == member_before, \
        "the moved admin folder changed"
    assert config.read_bytes() == config_before, "the configuration moved"
    assert b"repos/app/" not in _exclude_lines(hub), "an exclude line was written"


# --- a member folder that links outside the hub (ORCH-804) -----------------


def test_a_member_folder_linked_outside_the_hub_is_refused(tmp_path):
    """A member folder that is a link to a repository with a commit that
    stands beside the hub (a person keeps the member's checkout elsewhere
    and links it in): the split refuses the folder, untouched, before
    anything is made, with one sentence that names the folder and the
    remedy. On the base the command answered exit 2, ``internal error:
    ValueError: ... is not in the subpath of ...``, from the relative path
    of the making's answer."""
    hub = make_with_split(tmp_path / "hub", third=True)
    outer = tmp_path / "elsewhere-app"
    outer.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(outer)],
                   check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "seed"],
                   cwd=str(outer), check=True, capture_output=True)
    (hub / "repos").mkdir(parents=True, exist_ok=True)
    member = hub / "repos" / "app"
    os.symlink(outer, member)
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    before = _git(outer, "rev-parse", "HEAD")
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 1, (out, err)
    assert "internal error" not in out + err, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    # ORCH-804's whole sentence: the git-directory sentence behind it
    # ('the git directory <member>/.git lies outside the hub') meets every
    # fragment of the old assert, so only the whole sentence holds the two
    # guards apart (co-final-product-77-r2-C1-1)
    assert data["error"] == (
        f"repos split: {member} lies outside the hub: move the repository"
        f" under repos/app, or name another member"
    ), data
    assert member.is_symlink() and member.resolve() == outer.resolve(), \
        "the link was touched"
    assert _git(outer, "rev-parse", "HEAD") == before, "the repository moved"
    assert config.read_bytes() == config_before, "the configuration moved"
    assert b"repos/app/" not in _exclude_lines(hub), "an exclude line was written"


def test_the_repos_link_leaves_the_hub_and_the_member_is_absent(tmp_path):
    """ORCH-804's other world (the report's w20), held by its guard alone:
    ``repos`` itself is a link to a folder outside the hub and the member
    is absent. Refused with ORCH-804's whole sentence before anything is
    made, nothing written in the folder outside, no exclude line,
    ``factory.toml`` byte-equal. With the guard dropped the validation
    passes — the member has no folder yet — the making inits the member
    through the link and writes a repository outside the hub, and the
    common directory's guard refuses, exit 1 with its own sentence, so
    this test's whole-sentence equality fails (co-final-product-77-r2-C1-1;
    the words measured by co-final-product-77-r2-C2-1)."""
    hub = make_with_split(tmp_path / "hub", third=True)
    outside = tmp_path / "elsewhere-repos"
    outside.mkdir()
    # the fixture's cloned members stand under repos/: the world puts the
    # link in its place, and the member is absent beyond it
    shutil.rmtree(hub / "repos")
    os.symlink(outside, hub / "repos")
    member = hub / "repos" / "app"
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    before = _tree_listing(outside)
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 1, (out, err)
    assert "internal error" not in out + err, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    assert data["error"] == (
        f"repos split: {member} lies outside the hub: move the repository"
        f" under repos/app, or name another member"
    ), data
    assert _tree_listing(outside) == before, "the folder outside changed"
    assert config.read_bytes() == config_before, "the configuration moved"
    assert b"repos/app/" not in _exclude_lines(hub), "an exclude line was written"
    assert (hub / "repos").is_symlink(), "the link was touched"
    assert (hub / "repos").resolve() == outside.resolve(), "the link was touched"


# ---- a member whose .git links to the admin folder of a worktree of the
# hub (ORCH-947): the guard compares COMMON directories ----------------------


def _tree_listing(root: Path) -> list[str]:
    """Every path under ``root``, sorted: the tree of a ``.git`` folder
    listed before and after, so a new object or a new ref shows."""
    return sorted(str(p.relative_to(root)) for p in root.rglob("*"))


def _member_dotgit_linked_to_hub_worktree(hub: Path, tmp_path: Path,
                                          born: bool) -> tuple[Path, Path]:
    """The finding's world made by hand: a worktree of the hub (its admin
    folder stands in the hub's ``.git/worktrees``), ``repos/app`` holding
    nothing but ``.git``, a symbolic link to that admin folder. Unborn,
    the worktree stands on a branch with no commit yet."""
    tree = tmp_path / "wt-tree"
    subprocess.run(["git", "worktree", "add", "--detach", str(tree)],
                   cwd=str(hub), check=True, capture_output=True)
    if not born:
        subprocess.run(["git", "checkout", "-q", "--orphan", "wt-app"],
                       cwd=str(tree), check=True, capture_output=True)
    admin = hub / ".git" / "worktrees" / tree.name
    member = _member_dotgit_linked(hub, "app", admin)
    return member, admin


def _assert_the_link_is_refused_untouched(code, out, err, hub, member,
                                          admin, config, config_before,
                                          before_listing, error_fragment):
    assert code == 1, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    assert _sentence(member) in data["error"], data
    assert error_fragment in data["error"], data
    assert "app" not in [row["name"] for row in data["repos"]], data
    assert b"repos/app/" not in _exclude_lines(hub), "an exclude line was written"
    assert config.read_bytes() == config_before, "the configuration moved"
    assert _tree_listing(hub / ".git") == before_listing, \
        "the hub's .git changed beyond its info/exclude"
    assert (member / ".git").is_symlink(), "the link was touched"
    assert (member / ".git").resolve() == admin.resolve(), "the link was touched"


def test_the_member_linked_to_a_hub_worktrees_admin_folder_is_refused(tmp_path):
    """A member whose ``.git`` is a link a person made to the admin folder
    of a worktree of the hub, the worktree's head born: the guard on the
    hub's own repository compares the COMMON directories — the admin
    folder's common directory is the hub's ``.git`` — and refuses. On the
    base the hub's worktree was adopted as the member, the hub's
    repository read for it: exit 0, app appended (ORCH-947)."""
    hub = make_with_split(tmp_path / "hub", third=True)
    member, admin = _member_dotgit_linked_to_hub_worktree(hub, tmp_path, born=True)
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    before = _tree_listing(hub / ".git")
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    _assert_the_link_is_refused_untouched(code, out, err, hub, member, admin,
                                          config, config_before, before,
                                          "is the hub's own repository")


def test_the_member_linked_to_a_hub_worktrees_admin_folder_head_unborn(tmp_path):
    """The same link with the worktree's head unborn: the split's first
    commit must never be written into the hub's repository — a new object
    and a new branch ref stood there on the base. The split refuses the
    linked member and the hub's ``.git`` keeps its tree (ORCH-947)."""
    hub = make_with_split(tmp_path / "hub", third=True)
    member, admin = _member_dotgit_linked_to_hub_worktree(hub, tmp_path,
                                                          born=False)
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    before = _tree_listing(hub / ".git")
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    _assert_the_link_is_refused_untouched(code, out, err, hub, member, admin,
                                          config, config_before, before,
                                          "is the hub's own repository")


# ---- a member whose .git links to a git directory outside the hub
# (ORCH-948, way A) -----------------------------------------------------------

def test_the_members_git_directory_outside_the_hub_is_refused(tmp_path):
    """A member folder inside the hub whose ``.git`` is a link to the git
    directory of a repository kept outside (``elsewhere-gitdir/.git``, the
    w07 controls' shape), the head born: the real path of the member's git
    directory lies outside the hub — refused before anything is made, with
    one sentence that names the git directory and carries ORCH-804's
    remedies, and nothing changes in the git directory outside. On the
    base the member was adopted: exit 0, app appended (ORCH-948)."""
    hub = make_with_split(tmp_path / "hub", third=True)
    outside = tmp_path / "elsewhere-gitdir"
    outside.mkdir()
    subprocess.run(["git", "init", "-q", "-b", _branch(hub), str(outside)],
                   check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "seed"],
                   cwd=str(outside), check=True, capture_output=True)
    member = _member_dotgit_linked(hub, "app", outside / ".git")
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    before = _tree_listing(outside / ".git")
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 1, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    # way (A)'s whole sentence: the common-directory guard behind it (the
    # twin of this pass, r2-C1-3) refuses the same world with another
    # subject, and only the whole sentence holds the two refusals apart
    assert data["error"] == (
        f"repos split: the git directory {member / '.git'} lies outside"
        f" the hub: move the repository under repos/app, or name another"
        f" member"
    ), data
    assert "app" not in [row["name"] for row in data["repos"]], data
    assert _tree_listing(outside / ".git") == before, "the directory outside changed"
    assert config.read_bytes() == config_before, "the configuration moved"
    assert b"repos/app/" not in _exclude_lines(hub), "an exclude line was written"
    assert (member / ".git").is_symlink(), "the link was touched"
    assert (member / ".git").resolve() == (outside / ".git").resolve(), \
        "the link was touched"


def test_the_members_git_directory_outside_the_hub_head_unborn_is_refused(tmp_path):
    """The same link — ``.git`` to the git directory kept outside — with no
    commit yet in it: on the base the split's first commit was written
    there, twelve entries changed in the git directory outside the hub.
    The real path of the member's git directory lies outside the hub:
    refused before anything is made, and the directory outside keeps its
    tree."""
    hub = make_with_split(tmp_path / "hub", third=True)
    outside = tmp_path / "elsewhere-gitdir"
    outside.mkdir()
    subprocess.run(["git", "init", "-q", "-b", _branch(hub), str(outside)],
                   check=True, capture_output=True)
    member = _member_dotgit_linked(hub, "app", outside / ".git")
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    before = _tree_listing(outside / ".git")
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 1, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    # way (A)'s whole sentence, as in the born test
    assert data["error"] == (
        f"repos split: the git directory {member / '.git'} lies outside"
        f" the hub: move the repository under repos/app, or name another"
        f" member"
    ), data
    assert "app" not in [row["name"] for row in data["repos"]], data
    assert _tree_listing(outside / ".git") == before, "the directory outside changed"
    assert config.read_bytes() == config_before, "the configuration moved"
    assert b"repos/app/" not in _exclude_lines(hub), "an exclude line was written"
    assert (member / ".git").is_symlink(), "the link was touched"
    assert (member / ".git").resolve() == (outside / ".git").resolve(), \
        "the link was touched"


# ---- controls: a git directory of its own inside the hub stays adopted -----


def test_a_git_directory_of_its_own_inside_the_hub_is_adopted(tmp_path):
    """Control for the two guards (the report's worlds w07, born): the
    member's ``.git`` links to a git directory of its own INSIDE the hub —
    not the hub's own, its real path inside — and the split adopts the
    member as today: exit 0, app appended, the seed commit kept."""
    hub = make_with_split(tmp_path / "hub", third=True)
    store = hub / "stores" / "app"
    store.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "-b", _branch(hub), str(store)],
                   check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "seed"],
                   cwd=str(store), check=True, capture_output=True)
    seed = _git(store, "rev-parse", "HEAD")
    member = _member_dotgit_linked(hub, "app", store / ".git")
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 0, (out, err)
    data = json.loads(out)
    assert data["ok"] is True and data["error"] == "", data
    assert "app" in [row["name"] for row in data["repos"]], data
    assert _git(member, "rev-parse", "HEAD") == seed, "the member moved"
    assert b"repos/app/" in _exclude_lines(hub), "no exclude line was written"


def test_a_git_directory_of_its_own_inside_the_hub_unborn_is_adopted(tmp_path):
    """Control (the report's worlds w07, unborn): the linked git directory
    of its own inside the hub holds no commit — the split makes the first
    commit IN it (inside the hub, but never in the hub's own repository)
    and appends: exit 0."""
    hub = make_with_split(tmp_path / "hub", third=True)
    store = hub / "stores" / "app"
    store.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "-b", _branch(hub), str(store)],
                   check=True, capture_output=True)
    member = _member_dotgit_linked(hub, "app", store / ".git")
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 0, (out, err)
    data = json.loads(out)
    assert data["ok"] is True and data["error"] == "", data
    assert "app" in [row["name"] for row in data["repos"]], data
    assert _git(member, "rev-parse", "HEAD"), "no first commit was made"
    assert b"repos/app/" in _exclude_lines(hub), "no exclude line was written"


# ---- a link that cannot be read: the path guards' third answer -------------
# (co-final-product-77-r2-C2-2): _within_the_hub and
# _git_directory_within_the_hub answer inside, outside, and — an OSError of
# the resolve — the could-not-be-read refusal, exit 1, before anything is
# made; the caller's answer never the outside-the-hub sentence, which would
# be untrue of a link inside the hub, and never the internal error.


def _store_and_member(hub: Path, which: str) -> tuple[Path, Path]:
    """The world of the third answer: the member's own repository a real
    git directory of its own inside the hub, and — ``which == "folder"`` —
    the member folder itself, else the member's ``.git``, a link to it.
    Both links are readable in reality; the stand-in below makes the
    resolve fail once."""
    store = hub / "stores" / "plain"
    subprocess.run(["git", "init", "-q", "-b", _branch(hub), str(store)],
                   check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "seed"],
                   cwd=str(store), check=True, capture_output=True)
    member = hub / "repos" / "app"
    if which == "folder":
        os.symlink(store, member)
    else:
        member.mkdir(parents=True)
        os.symlink(store / ".git", member / ".git")
    return member, store


def test_an_unreadable_link_is_refused(tmp_path, monkeypatch):
    """A path of the member that cannot be read at the resolve — the
    stand-in raises ``OSError`` for that one path, once — is answered by
    the could-not-be-read refusal: exit 1, the path named, the same
    command again, the member's own repository, the hub's ``.git`` and
    ``factory.toml`` equal before and after, no member made; and the
    remedy carried out — the command asked again, the stand-in spent —
    ends in a split made. With the catch out of a helper the command ends
    at exit 2, ``internal error: OSError``."""
    for which in ("folder", "git-directory"):
        hub = make_with_split(tmp_path / f"hub-{which}", third=True)
        member, store = _store_and_member(hub, which)
        target = member if which == "folder" else member / ".git"
        config = hub / ".factory" / "factory.toml"
        config_before = config.read_bytes()
        store_before = _tree_listing(store)
        hub_before = _tree_listing(hub / ".git")
        real = Path.resolve
        spent = {"n": 0}

        def broken(self, strict=False, _real=real, _target=target,
                   _spent=spent):
            if Path(self) == _target and _spent["n"] == 0:
                _spent["n"] += 1
                raise OSError("the link cannot be read: boomed")
            return _real(self, strict=strict)

        monkeypatch.setattr(Path, "resolve", broken)
        code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                              tmp=tmp_path)
        assert spent["n"] == 1, "the stand-in never met its path"
        assert code == 1, (out, err)
        assert "internal error" not in out + err, (out, err)
        data = json.loads(out)
        assert data["ok"] is False, data
        assert data["error"] == (
            f"repos split: the path {target} could not be read: give it "
            "read and search permission or repair the link, then run the "
            "same command again"
        ), data
        assert "app" not in [row["name"] for row in data["repos"]], data
        assert config.read_bytes() == config_before, "the configuration moved"
        assert _tree_listing(store) == store_before, "the store moved"
        assert _tree_listing(hub / ".git") == hub_before, "the hub's .git moved"
        assert b"repos/app/" not in _exclude_lines(hub)
        # the remedy: the same command again, the stand-in spent once
        code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                              tmp=tmp_path)
        assert code == 0, (out, err)
        data = json.loads(out)
        assert data["ok"] is True and data["error"] == "", data
        assert "app" in [row["name"] for row in data["repos"]], data


def test_the_unreadable_git_link_through_os_readlink(tmp_path, monkeypatch):
    """The mechanism the ruling names, measured where it lives: under
    Python 3.11 and 3.12 ``Path.resolve`` in its non-strict form
    re-raises the ``OSError`` of ``os.readlink`` (posixpath's readlink
    stands outside the try), so a ``.git`` link that cannot be read at
    that moment is refused by the typed sentence, exit 1, nothing made;
    under Python 3.13 and later the resolve swallows the failed read and
    this world is adopted. This test measures the floor interpreters
    3.11 and 3.12, which the hosted shape runs it under."""
    if sys.version_info >= (3, 13):
        pytest.skip("the non-strict resolve swallows the failed readlink "
                    "from 3.13 on: the floor interpreters 3.11 and 3.12 "
                    "are the hosted shape's to measure")
    hub = make_with_split(tmp_path / "hub", third=True)
    member, store = _store_and_member(hub, "git-directory")
    store_before = _tree_listing(store)
    real = os.readlink
    spent = {"n": 0}

    def broken_readlink(path, *args, **kwargs):
        if Path(path) == member / ".git" and spent["n"] == 0:
            spent["n"] += 1
            raise OSError("the link cannot be read: boomed")
        return real(path, *args, **kwargs)

    monkeypatch.setattr(os, "readlink", broken_readlink)
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert spent["n"] == 1, "the stand-in never met the member's .git"
    assert code == 1, (out, err)
    assert "internal error" not in out + err, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    assert data["error"] == (
        f"repos split: the path {member / '.git'} could not be read: give "
        "it read and search permission or repair the link, then run the "
        "same command again"
    ), data
    assert "app" not in [row["name"] for row in data["repos"]], data
    assert b"repos/app/" not in _exclude_lines(hub)
    assert _tree_listing(store) == store_before, "the store moved"
