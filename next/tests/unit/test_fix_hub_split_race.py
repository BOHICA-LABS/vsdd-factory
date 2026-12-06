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
