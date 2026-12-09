"""The close-out's product pass on the guard of ``vsdd repos split``
(round co-final-product-140): the places a first commit is written to,
asked of git before anything is made (ORCH-1026); a member that shares
another repository of the hub (ORCH-1027, way (a)); a member folder that
is a link inside the hub, adopted with the link's own exclude line
(ORCH-950, way (b)); a member whose ``.git`` is a file, told what it is
(ORCH-949). The worlds follow the preparation's measure
(U/.check/repos-split-round-prep/out/table.txt) and the kept plays of
co-final-product-77's reports; every world runs the real command in
process on a scratch hub under the test's own temporary root."""

from __future__ import annotations

import errno
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests.unit.hub_run_project import (
    SESSION,
    git_identity,  # noqa: F401  (autouse: the identity of every commit below)
    make_with_split,
    vsdd,
)
from tests.unit.test_fix_hub_split_race import (
    _branch,
    _exclude_lines,
    _tree_listing,
)

_TEST_GIT_IDENTITY = ["-c", "user.name=Factory Test",
                      "-c", "user.email=factory@example.test"]


def _git(root, *args, check=True):
    done = subprocess.run(
        ["git", *_TEST_GIT_IDENTITY, *args], cwd=str(root), check=check,
        capture_output=True, text=True)
    return done.stdout.strip()


def _born(path, branch):
    subprocess.run(["git", "init", "-q", "-b", branch, str(path)],
                   check=True, capture_output=True)
    subprocess.run(["git", *_TEST_GIT_IDENTITY, "commit", "-q",
                    "--allow-empty", "-m", "seed"], cwd=str(path),
                   check=True, capture_output=True)
    return path


def _unborn(path, branch):
    subprocess.run(["git", "init", "-q", "-b", branch, str(path)],
                   check=True, capture_output=True)
    return path


def _lines_outside(hub, texts) -> int:
    """The count of the hub's ``git status --short`` lines that name one of
    the texts — the check that the hub names no member link."""
    done = subprocess.run(["git", "status", "--short"], cwd=str(hub),
                          capture_output=True, text=True, check=True)
    return sum(1 for line in done.stdout.splitlines()
               if any(text in line for text in texts))


def _split(hub, tmp_path):
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    return code, out, err


# ---- ORCH-1026: the places of the first commit, asked of git ---------------

def _new_workdir_member(hub, tmp_path, born, objects, refs, into_hub=False):
    """The git-new-workdir shape, made by hand: the member's ``.git`` a real
    directory whose ``objects`` and ``refs`` are links into another git
    directory (outside the hub, or the hub's own)."""
    branch = _branch(hub)
    if into_hub:
        outer_git = hub / ".git"
    else:
        outer = _born(tmp_path / "new repo", branch) if born else \
            _unborn(tmp_path / "new repo", branch)
        outer_git = outer / ".git"
    member = hub / "repos" / "app"
    gitdir = member / ".git"
    gitdir.mkdir(parents=True)
    (gitdir / "HEAD").write_text(f"ref: refs/heads/{branch}\n", encoding="utf-8")
    (gitdir / "config").write_text(
        "[core]\n\trepositoryformatversion = 0\n", encoding="utf-8")
    if objects:
        os.symlink(outer_git / "objects", gitdir / "objects")
    else:
        # the entries not linked are real directories, as git-new-workdir
        # leaves them: git reads a git directory only with HEAD, objects
        # and refs standing
        (gitdir / "objects").mkdir()
    if refs:
        os.symlink(outer_git / "refs", gitdir / "refs")
    else:
        (gitdir / "refs").mkdir()
        (gitdir / "refs" / "heads").mkdir()
    return member, outer_git


@pytest.mark.parametrize("born,into_hub,linked", [
    (False, False, "objects+refs"),
    (True, False, "objects+refs"),
    (False, False, "objects"),
    (False, False, "refs"),
    (False, True, "objects+refs"),
    (True, True, "objects+refs"),
])
def test_linked_places_are_refused(tmp_path, born, into_hub, linked):
    """A member whose git directory's places lead through links to another
    repository — outside the hub (o12), or into the hub's own repository
    (o14) — is refused before anything is made: the repository at the other
    end keeps its tree, the hub's ``.git`` keeps its tree, and the
    configuration and exclude lines are untouched. With the places guard
    out of the question the split answered exit 0 and, the head unborn,
    wrote the first commit through the links."""
    hub = make_with_split(tmp_path / "hub", third=True)
    member, outer_git = _new_workdir_member(
        hub, tmp_path, born=born,
        objects="objects" in linked, refs="refs" in linked, into_hub=into_hub)
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    outside_before = _tree_listing(outer_git)
    hub_before = _tree_listing(hub / ".git")
    code, out, err = _split(hub, tmp_path)
    assert code == 1, (out, err)
    assert "internal error" not in out + err, (out, err)
    data = __import__("json").loads(out)
    assert data["ok"] is False, data
    assert "first commit's place" in data["error"], data
    assert "app" not in [row["name"] for row in data["repos"]], data
    assert _tree_listing(outer_git) == outside_before, "the other end moved"
    assert _tree_listing(hub / ".git") == hub_before, "the hub's .git moved"
    assert config.read_bytes() == config_before, "the configuration moved"
    assert b"repos/app/" not in _exclude_lines(hub), "an exclude line was written"


def test_the_linked_places_sentences(tmp_path):
    """The two sentences the places guard refuses with, whole: outside the
    hub with ORCH-804's remedies and the place named, and the hub's own
    repository with ORCH-802's remedy, 'remove the link or the folder'
    among them."""
    hub = make_with_split(tmp_path / "one", third=True)
    member, outer_git = _new_workdir_member(hub, tmp_path / "one", born=False,
                                            objects=True, refs=True)
    _, out, err = _split(hub, tmp_path)
    import json
    data = json.loads(out)
    place = (outer_git / "objects").resolve()
    assert data["error"] == (
        f"repos split: the first commit's place {place} lies outside the"
        " hub: move the repository under repos/app, or name another member"
    ), data

    hub2 = make_with_split(tmp_path / "two", third=True)
    member2, _ = _new_workdir_member(hub2, tmp_path / "two", born=False,
                                     objects=True, refs=True, into_hub=True)
    code2, out2, err2 = _split(hub2, tmp_path)
    assert code2 == 1, (out2, err2)
    data2 = json.loads(out2)
    place2 = (hub2 / ".git" / "objects").resolve()
    assert data2["error"] == (
        "repos split: the first commit's place"
        f" {place2} lies in the hub's own repository: a member holds"
        " a repository of its own — remove the link or the folder, give"
        " the member a repository of its own, or name another member"
    ), data2


def _own_member_with_one_link(hub, outside, name):
    """The p02 world: the member a real repository of its own, head unborn,
    ONE entry of its git directory a link that leads outside the hub. The
    entry is moved aside and a link laid in its place; the answer is the
    real path of the link's target."""
    branch = _branch(hub)
    member = _unborn(hub / "repos" / "app", branch)
    target = outside / f"kept-{name}"
    target.mkdir()
    gitdir = member / ".git"
    if name == "logs":
        # a fresh init makes no logs until the first ref update
        (gitdir / "logs").mkdir()
        (gitdir / "logs").rename(target / "logs")
        os.symlink(target / "logs", gitdir / "logs")
        place = target / "logs"
    elif name == "logs-refs":
        (gitdir / "logs").mkdir()
        os.symlink(target / "refs", gitdir / "logs" / "refs")
        # git names the place logs/refs/heads; through the link it is the
        # target's refs/heads
        place = target / "refs" / "heads"
    elif name == "refs-heads":
        (gitdir / "refs" / "heads").rename(target / "heads")
        os.symlink(target / "heads", gitdir / "refs" / "heads")
        place = target / "heads"
    elif name == "objects-4b":
        os.symlink(target / "4b", gitdir / "objects" / "4b")
        place = target / "4b"
    elif name == "index":
        os.symlink(target / "index", gitdir / "index")
        place = target / "index"
    else:
        os.symlink(target / "COMMIT_EDITMSG", gitdir / "COMMIT_EDITMSG")
        place = target / "COMMIT_EDITMSG"
    return member, place


@pytest.mark.parametrize("name", ["logs", "logs-refs", "refs-heads",
                                  "objects-4b", "index", "COMMIT_EDITMSG"])
def test_a_single_link_leading_outside_is_a_place(tmp_path, name):
    """The preparation's p02 cells: an own unborn repository whose ONE
    linked git-directory entry leads outside the hub — the logs, the logs'
    refs, the branch refs, a fan-out folder of the object directory, the
    index, the commit message file — is refused before anything is made,
    and nothing is written in the folder outside. A ``hooks`` link writes
    nothing at a first commit and is no place: the control keeps its
    adoption."""
    hub = make_with_split(tmp_path / "hub", third=True)
    member, place = _own_member_with_one_link(hub, tmp_path, name)
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    kept_before = _tree_listing(place.parent)
    code, out, err = _split(hub, tmp_path)
    assert code == 1, (out, err)
    import json
    data = json.loads(out)
    assert data["ok"] is False, data
    assert data["error"] == (
        f"repos split: the first commit's place {place.resolve()} lies"
        " outside the hub: move the repository under repos/app, or name"
        " another member"
    ), data
    assert _tree_listing(place.parent) == kept_before, \
        "the folder outside changed"
    assert config.read_bytes() == config_before, "the configuration moved"


def test_a_hooks_link_is_no_place_and_the_controls_stand(tmp_path):
    """The controls, green on the base and on the tree: a ``hooks`` link
    leading outside (a first commit writes nothing there), an own
    repository born and unborn, a ``.git`` link to a git directory inside
    the hub, an alternates file, and a ``core.worktree`` leading outside —
    each is adopted, exit 0, with the member's exclude line written."""
    hub = make_with_split(tmp_path / "hub", third=True)
    branch = _branch(hub)

    # the hooks link (no place: a first commit writes nothing there)
    member = _unborn(hub / "repos" / "app", branch)
    kept = tmp_path / "kept-hooks"
    kept.mkdir()
    (member / ".git" / "hooks").rename(kept / "hooks")
    os.symlink(kept / "hooks", member / ".git" / "hooks")
    code, out, err = _split(hub, tmp_path)
    assert code == 0, (out, err)
    import json
    assert json.loads(out)["ok"] is True, out
    assert b"repos/app/" in _exclude_lines(hub)


def test_the_other_controls_stand(tmp_path):
    """An own repository born and unborn, a ``.git`` link to a git
    directory inside the hub, an alternates file and a ``core.worktree``
    leading outside: every place is the member's own, nothing is written
    elsewhere — exit 0 each."""
    import json
    hub = make_with_split(tmp_path / "hub", third=True)
    branch = _branch(hub)
    second = make_with_split(tmp_path / "second", third=True)

    _born(second / "repos" / "app", branch)  # an own repository, born
    code, out, err = _split(second, tmp_path)
    assert code == 0, (out, err)
    assert json.loads(out)["ok"] is True, out

    # a .git link to a git directory of its own inside the hub (w07)
    store = _born(hub / "stores" / "app", branch)
    seed = _git(store, "rev-parse", "HEAD")
    member = hub / "repos" / "app"
    member.mkdir(parents=True)
    os.symlink(store / ".git", member / ".git")
    code, out, err = _split(hub, tmp_path)
    assert code == 0, (out, err)
    assert _git(member, "rev-parse", "HEAD") == seed

    # an alternates file naming a repository kept outside
    third = make_with_split(tmp_path / "third", third=True)
    outer = _born(tmp_path / "outer-store", branch)
    alt_member = _unborn(third / "repos" / "app", branch)
    info = alt_member / ".git" / "objects" / "info"
    info.mkdir(parents=True, exist_ok=True)
    (info / "alternates").write_text(f"{outer / '.git' / 'objects'}\n",
                                     encoding="utf-8")
    code, out, err = _split(third, tmp_path)
    assert code == 0, (out, err)

    # a core.worktree leading outside
    fourth = make_with_split(tmp_path / "fourth", third=True)
    wt_member = _unborn(fourth / "repos" / "app", branch)
    away = tmp_path / "away"
    away.mkdir()
    _git(wt_member, "config", "core.worktree", str(away))
    code, out, err = _split(fourth, tmp_path)
    assert code == 0, (out, err)


# ---- ORCH-1027, way (a): a member holds a repository of its own ------------


def _moved_admin_member(hub, tmp_path, orphan):
    """The p04 world: the admin folder of a worktree of ANOTHER repository
    inside the hub, moved in by hand as the member's ``.git``, its
    ``commondir`` rewritten absolute to that other repository."""
    other = _born(hub / "stash" / "other", _branch(hub))
    tree = tmp_path / "wt-tree"
    subprocess.run(["git", "worktree", "add", "--detach", str(tree)],
                   cwd=str(other), check=True, capture_output=True)
    if orphan:
        subprocess.run(["git", "checkout", "-q", "--orphan", "wt-app"],
                       cwd=str(tree), check=True, capture_output=True)
    admin = other / ".git" / "worktrees" / tree.name
    member = hub / "repos" / "app"
    member.mkdir(parents=True)
    shutil.copytree(admin, member / ".git")
    (member / ".git" / "commondir").write_text(f"{other / '.git'}\n",
                                               encoding="utf-8")
    return member, other


@pytest.mark.parametrize("orphan", [False, True])
def test_a_member_sharing_another_repository_is_refused(tmp_path, orphan):
    """A member whose common directory is not its own git directory — the
    admin folder of a worktree of another repository inside the hub, moved
    in by hand — is refused before anything is made with the sentence that
    names that repository, and the other repository keeps its tree: the
    orphan head, on the base, wrote four entries into it."""
    hub = make_with_split(tmp_path / "hub", third=True)
    member, other = _moved_admin_member(hub, tmp_path, orphan=orphan)
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    other_before = _tree_listing(other / ".git")
    code, out, err = _split(hub, tmp_path)
    assert code == 1, (out, err)
    import json
    data = json.loads(out)
    assert data["ok"] is False, data
    assert data["error"] == (
        "repos split: the first commit's place"
        f" {(other / '.git').resolve()} lies in the repository"
        f" {other} — a member holds a repository of its own: give the"
        " member a repository of its own, or name another member"
    ), data
    assert _tree_listing(other / ".git") == other_before, "the other moved"
    assert config.read_bytes() == config_before, "the configuration moved"


@pytest.mark.parametrize("born", [False, True])
def test_places_linked_into_another_repository_inside(tmp_path, born):
    """The twin the preparation played (p01): the member's own git directory
    whose ``objects`` and ``refs`` are links into ANOTHER repository inside
    the hub — refused with the same sentence, the other repository keeping
    its tree."""
    hub = make_with_split(tmp_path / "hub", third=True)
    other = _born(hub / "new other", _branch(hub)) if born else \
        _unborn(hub / "new other", _branch(hub))
    member = _unborn(hub / "repos" / "app", _branch(hub))
    gitdir = member / ".git"
    (gitdir / "objects").rename(hub / "spare-objects")
    (gitdir / "refs").rename(hub / "spare-refs")
    os.symlink(other / ".git" / "objects", gitdir / "objects")
    os.symlink(other / ".git" / "refs", gitdir / "refs")
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    other_before = _tree_listing(other / ".git")
    code, out, err = _split(hub, tmp_path)
    assert code == 1, (out, err)
    import json
    data = json.loads(out)
    assert data["error"] == (
        "repos split: the first commit's place"
        f" {(other / '.git' / 'objects').resolve()} lies in the repository"
        f" {other} — a member holds a repository of its own: give the"
        " member a repository of its own, or name another member"
    ), data
    assert _tree_listing(other / ".git") == other_before
    assert config.read_bytes() == config_before


def test_the_sharing_refusals_remedy_ends_in_a_split(tmp_path):
    """The remedy the sharing sentence names, carried out: the member given
    a repository of its own, the command asked again ends in a split made
    — exit 0, app appended, its exclude line written."""
    hub = make_with_split(tmp_path / "hub", third=True)
    member, other = _moved_admin_member(hub, tmp_path, orphan=True)
    code, out, err = _split(hub, tmp_path)
    assert code == 1, (out, err)
    shutil.rmtree(member / ".git")
    subprocess.run(["git", "init", "-q", "-b", _branch(hub), str(member)],
                   check=True, capture_output=True)
    code, out, err = _split(hub, tmp_path)
    assert code == 0, (out, err)
    import json
    data = json.loads(out)
    assert data["ok"] is True, data
    assert "app" in [row["name"] for row in data["repos"]], data
    assert b"repos/app/" in _exclude_lines(hub)
    del other


# ---- ORCH-950, way (b): a member folder linked inside the hub --------------


@pytest.mark.parametrize("shape", ["app-link-born", "app-link-unborn",
                                   "repos-link"])
def test_a_member_link_inside_the_hub_is_adopted_and_covered(tmp_path, shape):
    """A member folder that is a link to a repository elsewhere INSIDE the
    hub is adopted as it stands: the entry's path and the first exclude
    line name the folder the link answers, one more line names the link's
    own path anchored at the hub's root and without a slash at its end
    (turned, co-final-product-140-C1-1: old ``repos``, ``repos/app`` —
    unanchored, matched at any depth and hid the person's untracked
    ``src/repos/`` file; new ``/repos``, ``/repos/app``), and the hub's
    ``git status --short`` names no path under ``repos/`` and not
    ``repos`` itself, while the person's untracked file stays listed."""
    hub = make_with_split(tmp_path / "hub", third=True)
    branch = _branch(hub)
    if shape == "repos-link":
        _unborn(hub / "real-root", branch)
        shutil.rmtree(hub / "repos")
        os.symlink(hub / "real-root", hub / "repos")
        member = hub / "repos" / "app"
        target_line = b"real-root/app/"
        link_line = b"/repos"  # old b"repos"
        (hub / "src" / "repos").mkdir(parents=True)
        (hub / "src" / "repos" / "person.txt").write_text(
            "a person's file\n", encoding="utf-8")
    else:
        target = _born(hub / "elsewhere-app", branch) \
            if shape == "app-link-born" else \
            _unborn(hub / "elsewhere-app", branch)
        (hub / "repos").mkdir(parents=True, exist_ok=True)
        member = hub / "repos" / "app"
        os.symlink(target, member)
        target_line = b"elsewhere-app/"
        link_line = b"/repos/app"  # old b"repos/app"
    code, out, err = _split(hub, tmp_path)
    assert code == 0, (out, err)
    import json
    data = json.loads(out)
    assert data["ok"] is True and data["error"] == "", data
    assert "app" in [row["name"] for row in data["repos"]], data
    lines = _exclude_lines(hub)
    assert target_line in lines, (lines, data)
    assert link_line in lines, "the link's own line is missing"
    assert member.exists(), "the member was not made through the link"
    _git(member, "rev-parse", "HEAD")  # the member holds a commit
    # the link itself, and every exposed path of the member's tree,
    # covered by the two lines together (git collapses untracked folders,
    # so the lines are matched by their own shapes)
    assert _lines_outside(hub, ["?? repos", "?? elsewhere-app",
                                "?? real-root/app"]) == 0, \
        "a covered path shows in the status"
    if shape == "repos-link":
        # the person's untracked file is not covered by the link's line
        assert _lines_outside(hub, ["?? src/"]) == 1, \
            "the person's untracked file left the status"


def test_the_repos_link_remedy_covers_the_target_too(tmp_path):
    """The target the link answers is covered by the first line: removing
    neither line leaves the hub's status clean of both the link and the
    folder it answers (the plain-git fact of ORCH-950, through the
    command)."""
    hub = make_with_split(tmp_path / "hub", third=True)
    target = _born(hub / "elsewhere-app", _branch(hub))
    (hub / "repos").mkdir(parents=True, exist_ok=True)
    os.symlink(target, hub / "repos" / "app")
    code, out, err = _split(hub, tmp_path)
    assert code == 0, (out, err)
    lines = _exclude_lines(hub)
    # the link's line anchored (co-final-product-140-C1-1: old b"repos/app")
    assert b"elsewhere-app/" in lines and b"/repos/app" in lines, lines
    assert _lines_outside(hub, ["repos", "elsewhere-app"]) == 0
    del target


# ---- ORCH-949: a repository whose .git is a file is told what it is --------

def _K5_SENTENCE(member) -> str:
    """The sentence ORCH-949's ruling gives the ``.git``-file world."""
    return (
        f"repos split: the member's .git {member}/.git is a file (a"
        " worktree, a submodule, or a repository whose git directory is"
        " kept elsewhere): a member holds a .git directory of its own —"
        " give the member a repository with a .git directory of its own,"
        " or name another member"
    )


def _member_dotgit_file(hub, tmp_path, world):
    """The four worlds of the rider: a repository made with ``git init
    --separate-git-dir``; a worktree of the hub made by ``git worktree
    add`` (born, and orphan, the same file shape a submodule is given by
    git); a hand-written ``gitdir:`` file. Each member's ``.git`` is a
    FILE."""
    branch = _branch(hub)
    member = hub / "repos" / "app"
    if world == "separate-git-dir":
        subprocess.run(["git", "init", "-q", "--separate-git-dir",
                        str(tmp_path / "store"), str(member)],
                       check=True, capture_output=True)
    elif world == "worktree-born":
        subprocess.run(["git", "worktree", "add", "-b", "wt-app", str(member)],
                       cwd=str(hub), check=True, capture_output=True)
    elif world == "worktree-orphan":
        subprocess.run(["git", "worktree", "add", str(member)],
                       cwd=str(hub), check=True, capture_output=True)
        subprocess.run(["git", "checkout", "-q", "--orphan", "wt-o"],
                       cwd=str(member), check=True, capture_output=True)
    else:
        member.mkdir(parents=True)
        (member / "kept").write_text("a person's file\n", encoding="utf-8")
        (member / ".git").write_text(
            f"gitdir: {tmp_path / 'kept-elsewhere' / '.git'}\n",
            encoding="utf-8")
    del branch
    return member


@pytest.mark.parametrize("world", ["separate-git-dir", "worktree-born",
                                   "worktree-orphan", "gitdir-file"])
def test_a_git_file_is_refused_with_its_own_sentence(tmp_path, world):
    """A member that IS a repository whose ``.git`` is a file — a worktree,
    a submodule's shape, or a repository whose git directory is kept
    elsewhere — is refused, untouched, before anything is made, with the
    sentence that says what it is and the remedy that fits; a folder that
    holds files and NO ``.git`` at all answers the old sentence. Nothing
    is written in either world."""
    hub = make_with_split(tmp_path / "hub", third=True)
    member = _member_dotgit_file(hub, tmp_path, world)
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    member_before = _tree_listing(member)
    code, out, err = _split(hub, tmp_path)
    assert code == 1, (out, err)
    import json
    data = json.loads(out)
    assert data["ok"] is False, data
    assert data["error"] == _K5_SENTENCE(member), data
    assert "app" not in [row["name"] for row in data["repos"]], data
    assert b"repos/app/" not in _exclude_lines(hub)
    assert config.read_bytes() == config_before
    assert _tree_listing(member) == member_before, "the member was touched"


def test_a_folder_with_no_git_at_all_answers_the_old_sentence(tmp_path):
    """The old sentence keeps the world it always held: a directory with
    files and no ``.git`` at all."""
    hub = make_with_split(tmp_path / "hub", third=True)
    member = hub / "repos" / "app"
    member.mkdir(parents=True)
    (member / "leftover").write_text("a person's file\n", encoding="utf-8")
    code, out, err = _split(hub, tmp_path)
    assert code == 1, (out, err)
    import json
    data = json.loads(out)
    assert data["error"] == (
        f"repos split: {member} holds files and is no git repository:"
        " move them or name another member"
    ), data


def test_the_git_file_remedy_ends_in_a_split(tmp_path):
    """The remedy the new sentence names, carried out on the
    ``--separate-git-dir`` world: the member given a repository with a
    ``.git`` directory of its own, the command asked again ends in a split
    made."""
    hub = make_with_split(tmp_path / "hub", third=True)
    member = _member_dotgit_file(hub, tmp_path, "separate-git-dir")
    code, out, err = _split(hub, tmp_path)
    assert code == 1, (out, err)
    os.remove(member / ".git")
    subprocess.run(["git", "init", "-q", "-b", _branch(hub), str(member)],
                   check=True, capture_output=True)
    code, out, err = _split(hub, tmp_path)
    assert code == 0, (out, err)
    import json
    data = json.loads(out)
    assert data["ok"] is True, data
    assert b"repos/app/" in _exclude_lines(hub)


# ---- co-final-product-140-C1-4: the ruled order of the refusals -------------

def test_the_moved_admin_with_an_outside_place_refuses_outside_first(tmp_path):
    """A moved worktree admin folder (ORCH-1027's first arm) whose index
    links OUTSIDE the hub is refused with the outside sentence, not the
    arm's: the places are judged before the arm is raised (the ruled
    order — the hub's own first, outside next, the arm, another
    repository last, co-final-product-140-C1-4). Before the reorder the
    arm raised first and the place outside was never named."""
    hub = make_with_split(tmp_path / "hub", third=True)
    member, other = _moved_admin_member(hub, tmp_path, orphan=True)
    kept = tmp_path / "kept-index"
    kept.mkdir()
    (member / ".git" / "index").rename(kept / "index")
    os.symlink(kept / "index", member / ".git" / "index")
    other_before = _tree_listing(other / ".git")
    code, out, err = _split(hub, tmp_path)
    assert code == 1, (out, err)
    import json
    data = json.loads(out)
    assert data["error"] == (
        f"repos split: the first commit's place {(kept / 'index').resolve()}"
        " lies outside the hub: move the repository under repos/app, or"
        " name another member"
    ), data
    assert _tree_listing(other / ".git") == other_before, "the other moved"


def test_the_moved_admin_with_a_hubs_own_place_refuses_hubs_own_first(tmp_path):
    """A moved worktree admin folder whose other repository's LOGS link
    into the HUB'S OWN ``.git`` is refused with the hub's-own sentence,
    not the arm's: the places are judged before the arm is raised
    (co-final-product-140-C1-4). Before the reorder the arm raised first
    and the hub's own repository was never named. (Git answers the logs
    place from the common directory — the admin copy's own logs are
    never consulted — so the link stands on the other repository's
    logs.)"""
    hub = make_with_split(tmp_path / "hub", third=True)
    member, other = _moved_admin_member(hub, tmp_path, orphan=True)
    (other / ".git" / "logs").rename(tmp_path / "kept-other-logs")
    os.symlink(hub / ".git" / "logs", other / ".git" / "logs")
    other_before = _tree_listing(other / ".git")
    hub_before = _tree_listing(hub / ".git")
    code, out, err = _split(hub, tmp_path)
    assert code == 1, (out, err)
    import json
    data = json.loads(out)
    place = (hub / ".git" / "logs").resolve()
    assert data["error"] == (
        "repos split: the first commit's place"
        f" {place} lies in the hub's own repository: a member holds"
        " a repository of its own — remove the link or the folder, give"
        " the member a repository of its own, or name another member"
    ), data
    assert _tree_listing(other / ".git") == other_before, "the other moved"
    assert _tree_listing(hub / ".git") == hub_before, "the hub's .git moved"


# ---- co-final-product-140-C1-3: a place in no repository --------------------

def test_a_place_in_no_repository_has_its_own_sentence(tmp_path):
    """An own unborn member whose ``objects/4b`` links into a PLAIN folder
    of the hub — no ``.git`` on the way, no bare repository — is refused
    with a sentence of its own that says the place lies in the hub
    outside the member's git directory, never that a folder is a
    repository (co-final-product-140-C1-3: the base named the plain
    folder as the repository, the place itself)."""
    hub = make_with_split(tmp_path / "hub", third=True)
    member = _unborn(hub / "repos" / "app", _branch(hub))
    plain = hub / "plain" / "4b"
    plain.mkdir(parents=True)
    os.symlink(plain, member / ".git" / "objects" / "4b")
    code, out, err = _split(hub, tmp_path)
    assert code == 1, (out, err)
    import json
    data = json.loads(out)
    assert data["error"] == (
        "repos split: the first commit's place"
        f" {plain.resolve()} lies in the hub outside the member's git"
        " directory: give the member a repository of its own, or"
        " name another member"
    ), data
    assert b"repos/app/" not in _exclude_lines(hub)


def test_a_bare_repository_is_named_by_its_folder(tmp_path):
    """An own unborn member whose ``objects/4b`` links into a BARE
    repository inside the hub is refused with the place's repository
    named by the nearest ancestor that holds ``HEAD``, ``objects`` and
    ``refs`` — the bare repository's own folder
    (co-final-product-140-C1-3)."""
    hub = make_with_split(tmp_path / "hub", third=True)
    member = _unborn(hub / "repos" / "app", _branch(hub))
    bare = hub / "bare.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)],
                   check=True, capture_output=True)
    fanout = bare / "objects" / "4b"
    fanout.mkdir(parents=True)
    os.symlink(fanout, member / ".git" / "objects" / "4b")
    code, out, err = _split(hub, tmp_path)
    assert code == 1, (out, err)
    import json
    data = json.loads(out)
    assert data["error"] == (
        "repos split: the first commit's place"
        f" {fanout.resolve()} lies in the repository {bare} — a member"
        " holds a repository of its own: give the member a repository of"
        " its own, or name another member"
    ), data
    assert b"repos/app/" not in _exclude_lines(hub)


# ---- co-final-product-140-C1-2: every fail-closed clause measured ----------

def test_the_places_resolve_failure_is_refused(tmp_path, monkeypatch):
    """Clause (1): a place's real path that cannot be read — ``Path.resolve``
    raising ``OSError`` for the object directory — is the
    could-not-be-read refusal, exit 1, the path named, nothing made; with
    the clause out, the command ends at exit 2, internal error
    (co-final-product-140-C1-2)."""
    hub = make_with_split(tmp_path / "hub", third=True)
    member = _born(hub / "repos" / "app", _branch(hub))
    target = member / ".git" / "objects"
    real = Path.resolve
    spent = {"n": 0}

    def broken(self, strict=False, _real=real, _target=target, _spent=spent):
        if Path(self) == _target:
            _spent["n"] += 1
            raise OSError("the place cannot be read: boomed")
        return _real(self, strict=strict)

    monkeypatch.setattr(Path, "resolve", broken)
    code, out, err = _split(hub, tmp_path)
    assert spent["n"] == 1, "the stand-in never met its path"
    assert code == 1, (out, err)
    assert "internal error" not in out + err, (out, err)
    data = json.loads(out)
    assert data["error"] == (
        f"repos split: the path {target} could not be read: give it read"
        " and search permission or repair the link, then run the same"
        " command again"
    ), data
    assert b"repos/app/" not in _exclude_lines(hub)


def test_a_truncated_places_answer_is_refused(tmp_path, monkeypatch):
    """Clause (2): a ``--git-path`` answer of fewer than the six places the
    measure counts is a member git cannot read — the member read's
    refusal, exit 1, nothing made; with the count check out, the split
    carries on and adopts the member (co-final-product-140-C1-2)."""
    from vsdd.state import gitrun

    hub = make_with_split(tmp_path / "hub", third=True)
    member = _born(hub / "repos" / "app", _branch(hub))
    real = gitrun.git

    def git(cwd, *args, **kwargs):
        if Path(cwd) == member and args[:2] == ("rev-parse", "--git-path"):
            return ".git/objects\n.git/refs/heads\n.git/logs"
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git", git)
    code, out, err = _split(hub, tmp_path)
    assert code == 1, (out, err)
    assert "internal error" not in out + err, (out, err)
    data = json.loads(out)
    assert data["error"] == (
        "repos split: git could not read the member app: the"
        " places of the first commit — run the same command again"
    ), data
    assert b"repos/app/" not in _exclude_lines(hub)


def test_an_unreadable_object_directory_is_refused(tmp_path, monkeypatch):
    """Clause (3): the object directory that cannot be listed —
    ``os.scandir`` raising ``PermissionError``, no race needed — is the
    could-not-be-read refusal, exit 1, nothing made; with the clause out,
    the entries are taken for none and the split adopts the member
    (co-final-product-140-C1-2)."""
    hub = make_with_split(tmp_path / "hub", third=True)
    member = _born(hub / "repos" / "app", _branch(hub))
    real = os.scandir

    def scandir(path, *args, **kwargs):
        if Path(path) == member / ".git" / "objects":
            raise PermissionError("the object directory is barred: boomed")
        return real(path, *args, **kwargs)

    monkeypatch.setattr(os, "scandir", scandir)
    code, out, err = _split(hub, tmp_path)
    assert code == 1, (out, err)
    assert "internal error" not in out + err, (out, err)
    data = json.loads(out)
    assert data["error"] == (
        f"repos split: the path {member / '.git' / 'objects'} could not be"
        " read: give it read and search permission or repair the link,"
        " then run the same command again"
    ), data
    assert b"repos/app/" not in _exclude_lines(hub)


def test_a_failed_places_read_is_refused(tmp_path, monkeypatch):
    """Clause (4): the ``--git-path`` read whose git cannot answer is the
    member read's refusal, exit 1, nothing made; with the clause
    answering ``return``, the guard passes where it cannot measure and
    the split adopts the member (co-final-product-140-C1-2)."""
    from vsdd.state import gitrun

    hub = make_with_split(tmp_path / "hub", third=True)
    member = _born(hub / "repos" / "app", _branch(hub))
    real = gitrun.git
    spent = {"n": 0}

    def git(cwd, *args, **kwargs):
        if Path(cwd) == member and "--git-path" in args:
            spent["n"] += 1
            raise gitrun.GitError("the places read boomed", 1, "")
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git", git)
    code, out, err = _split(hub, tmp_path)
    assert spent["n"] == 1, "the stand-in never met its read"
    assert code == 1, (out, err)
    assert "internal error" not in out + err, (out, err)
    data = json.loads(out)
    assert data["error"] == (
        "repos split: git could not read the member app: the places read"
        " boomed — run the same command again"
    ), data
    assert b"repos/app/" not in _exclude_lines(hub)


def test_the_guards_second_hub_read_is_refused(tmp_path, monkeypatch):
    """Clause (5): the places guard's own read of the hub's common
    directory — the SECOND ``--git-common-dir`` at the hub, the first the
    hub's-own check's — whose git cannot answer, is the hub
    could-not-be-read refusal, exit 1, nothing made; with the clause
    answering ``return``, the guard passes where it cannot measure and
    the split adopts the member (co-final-product-140-C1-2)."""
    from vsdd.state import gitrun

    hub = make_with_split(tmp_path / "hub", third=True)
    _born(hub / "repos" / "app", _branch(hub))
    real = gitrun.git
    seen = {"n": 0}

    def git(cwd, *args, **kwargs):
        if Path(cwd) == hub and "--git-common-dir" in args:
            seen["n"] += 1
            if seen["n"] == 2:
                raise gitrun.GitError("the hub read boomed", 1, "")
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git", git)
    code, out, err = _split(hub, tmp_path)
    assert seen["n"] == 2, "the stand-in never met the guard's hub read"
    assert code == 1, (out, err)
    assert "internal error" not in out + err, (out, err)
    data = json.loads(out)
    assert data["error"] == (
        "repos split: the hub's own repository could not be read: the hub"
        " read boomed — run the same command again"
    ), data
    assert b"repos/app/" not in _exclude_lines(hub)


# ---- co-final-product-140-C1-5: a .git LINK to another worktree's admin ----

@pytest.mark.parametrize("orphan", [False, True])
def test_a_member_git_link_to_another_worktree_is_refused(tmp_path, orphan):
    """``repos/app/.git`` a LINK to the admin folder of a worktree of
    another repository inside the hub: the first arm of ORCH-1027 refuses
    it — turned from made to refused under (K3) as written
    (co-final-product-140-C1-5: born, the base adopted the member and
    wrote the exclude line alone; orphan, the base wrote five entries
    into the other repository). Both answer exit 1 with the whole
    sentence, and the other repository keeps its tree."""
    hub = make_with_split(tmp_path / "hub", third=True)
    other = _born(hub / "stash" / "other", _branch(hub))
    tree = tmp_path / "wt-tree"
    subprocess.run(["git", "worktree", "add", "--detach", str(tree)],
                   cwd=str(other), check=True, capture_output=True)
    if orphan:
        subprocess.run(["git", "checkout", "-q", "--orphan", "wt-app"],
                       cwd=str(tree), check=True, capture_output=True)
    admin = other / ".git" / "worktrees" / tree.name
    member = hub / "repos" / "app"
    member.mkdir(parents=True)
    os.symlink(admin, member / ".git")
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    other_before = _tree_listing(other / ".git")
    code, out, err = _split(hub, tmp_path)
    assert code == 1, (out, err)
    import json
    data = json.loads(out)
    assert data["error"] == (
        "repos split: the first commit's place"
        f" {(other / '.git').resolve()} lies in the repository"
        f" {other} — a member holds a repository of its own: give the"
        " member a repository of its own, or name another member"
    ), data
    assert _tree_listing(other / ".git") == other_before, "the other moved"
    assert config.read_bytes() == config_before, "the configuration moved"
    assert b"repos/app/" not in _exclude_lines(hub)


# ---- co-final-product-140-r2: one rule for every path the guards resolve ---
#
# A link that leads back to itself at a path the guards resolve answers the
# could-not-be-read refusal under every interpreter the product runs on: the
# resolve takes RuntimeError beside OSError (its own raise on 3.11 and 3.12),
# and where the non-strict resolve raises nothing (3.13 and later) the path is
# asked once more by a stat, whose ELOOP answers the refusal. Measured on the
# round's mark, in process (Python 3.14): the logs-loop born world was adopted,
# exit 0, and the unborn one ended at git's own refusal of the first commit,
# "git refused the first commit of app: ... Too many levels of symbolic links";
# the member folder that names itself ended at the making, "git refused the
# member app: ... cannot mkdir ...: File exists"; the git directory helper,
# asked directly, answered True. Each world below answers exit 1 with the
# could-not-be-read sentence, nothing made.

_UNREADABLE_TAIL = ("give it read and search permission or repair the"
                    " link, then run the same command again")


@pytest.mark.parametrize("born", [False, True])
def test_a_link_loop_at_a_place_of_the_first_commit_is_refused(tmp_path, born):
    """The member's own repository whose ``.git/logs`` is a link that names
    itself: the logs are a place of the first commit, the guard resolves
    each place, and the loop answers the could-not-be-read refusal — exit
    1, the path named, nothing made (ORCH-1168; a world the base adopted
    when born and refused in git's own words when unborn, and the round's
    mark met with an internal error)."""
    hub = make_with_split(tmp_path / f"hub-{born}", third=True)
    member = (_born if born else _unborn)(hub / "repos" / "app",
                                          _branch(hub))
    logs = member / ".git" / "logs"
    if logs.exists():
        shutil.rmtree(logs)
    os.symlink(logs, logs)  # a link that names itself: a loop
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    hub_before = _tree_listing(hub / ".git")
    code, out, err = _split(hub, tmp_path)
    assert code == 1, (out, err)
    assert "internal error" not in out + err, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    assert data["error"] == (
        f"repos split: the path {member / '.git' / 'logs'} could not be"
        f" read: {_UNREADABLE_TAIL}"
    ), data
    assert "app" not in [row["name"] for row in data["repos"]], data
    assert b"repos/app/" not in _exclude_lines(hub), "an exclude line was written"
    assert config.read_bytes() == config_before, "the configuration moved"
    assert _tree_listing(hub / ".git") == hub_before, "the hub's .git moved"

    # the remedy the sentence names for the cause that lasts, carried out:
    # the link repaired, the same command again ends in a split made
    if logs.is_symlink():
        os.unlink(logs)
    else:
        shutil.rmtree(logs)
    (member / ".git" / "logs").mkdir()
    code, out, err = _split(hub, tmp_path)
    assert code == 0, (out, err)
    data = json.loads(out)
    assert data["ok"] is True and data["error"] == "", data
    assert "app" in [row["name"] for row in data["repos"]], data
    assert b"repos/app/" in _exclude_lines(hub)


def test_the_unreadable_remedy_ends_in_a_split(tmp_path):
    """The remedy the could-not-be-read sentence names, carried out where
    the cause lasts (ORCH-1169): the member's object directory without
    read permission is refused with the sentence; the permission given
    back, the same command again ends in a split made."""
    hub = make_with_split(tmp_path / "hub", third=True)
    member = _unborn(hub / "repos" / "app", _branch(hub))
    objects = member / ".git" / "objects"
    mode_before = objects.stat().st_mode & 0o777
    try:
        objects.chmod(0o300)
        code, out, err = _split(hub, tmp_path)
        assert code == 1, (out, err)
        assert "internal error" not in out + err, (out, err)
        data = json.loads(out)
        assert data["ok"] is False, data
        assert data["error"] == (
            f"repos split: the path {objects} could not be read:"
            f" {_UNREADABLE_TAIL}"
        ), data
        assert b"repos/app/" not in _exclude_lines(hub)
        # the remedy: the permission given back, the same command again
        objects.chmod(mode_before)
        code, out, err = _split(hub, tmp_path)
        assert code == 0, (out, err)
        data = json.loads(out)
        assert data["ok"] is True and data["error"] == "", data
        assert "app" in [row["name"] for row in data["repos"]], data
        assert b"repos/app/" in _exclude_lines(hub)
    finally:
        objects.chmod(mode_before)


def test_a_member_folder_that_names_itself_is_refused(tmp_path):
    """A member folder that is a link that names itself: the folder's real
    path cannot be read, and the validation's own read of the member
    folder answers the could-not-be-read refusal — exit 1, the path
    named, nothing made, where the round's mark carried the world to the
    making and git's own ``cannot mkdir``. The helper
    :func:`_within_the_hub` is asked directly for the same world in
    :func:`test_the_folder_helper_refuses_a_link_that_names_itself`,
    which the row r2-folder-loop-unreadable-narrowed measures."""
    hub = make_with_split(tmp_path / "hub", third=True)
    member = hub / "repos" / "app"
    member.parent.mkdir(parents=True, exist_ok=True)
    os.symlink(member, member)  # the member folder names itself
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    code, out, err = _split(hub, tmp_path)
    assert code == 1, (out, err)
    assert "internal error" not in out + err, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    assert data["error"] == (
        f"repos split: the path {member} could not be read:"
        f" {_UNREADABLE_TAIL}"
    ), data
    assert "app" not in [row["name"] for row in data["repos"]], data
    assert b"repos/app/" not in _exclude_lines(hub), "an exclude line was written"
    assert config.read_bytes() == config_before, "the configuration moved"


def test_the_git_directory_helper_refuses_a_link_that_names_itself(tmp_path):
    """A member's ``.git`` that is a link that names itself:
    :func:`_git_directory_within_the_hub` answers the could-not-be-read
    refusal for it — under this interpreter by the stat's ``ELOOP``, the
    non-strict resolve raising nothing on 3.13 and later. The command
    itself is answered before the helper, at the validation's own read of
    the loop with the could-not-be-read sentence naming the member's
    ``.git`` (co-final-product-140-r2-C2-3), so the helper is asked here
    as the guard asks it. A readable ``.git`` link inside the hub answers
    True, the control."""
    from vsdd.gates.repos import _Refused, _git_directory_within_the_hub

    hub = make_with_split(tmp_path / "hub", third=True)
    member = _unborn(hub / "repos" / "app", _branch(hub))
    dotgit = member / ".git"
    dotgit.rename(member / "spare-git")
    os.symlink(dotgit, dotgit)  # a link that names itself
    with pytest.raises(_Refused) as refused:
        _git_directory_within_the_hub(hub, member)
    assert refused.value.message == (
        f"repos split: the path {dotgit} could not be read:"
        f" {_UNREADABLE_TAIL}"
    ), refused.value.message

    # the control: a readable .git link to a git directory inside the hub
    store = _born(hub / "stores" / "app", _branch(hub))
    control = hub / "repos" / "ctl"
    control.mkdir(parents=True)
    os.symlink(store / ".git", control / ".git")
    assert _git_directory_within_the_hub(hub, control) is True


def test_the_folder_helper_refuses_a_link_that_names_itself(tmp_path):
    """A member folder that is a link that names itself, asked of
    :func:`_within_the_hub` directly, as the guard asks it: the helper
    answers the could-not-be-read refusal — under this interpreter by the
    stat's ``ELOOP``, the non-strict resolve raising nothing on 3.13 and
    later. The command itself is answered before the helper, at the
    validation's own read of the member folder, so the helper is asked
    here for the row r2-folder-loop-unreadable-narrowed
    (co-final-product-140-r2-C1-2 moved that first read into the
    validation). A readable member link inside the hub answers True, the
    control."""
    from vsdd.gates.repos import _Refused, _within_the_hub

    hub = make_with_split(tmp_path / "hub", third=True)
    member = hub / "repos" / "app"
    member.parent.mkdir(parents=True, exist_ok=True)
    os.symlink(member, member)  # a link that names itself
    with pytest.raises(_Refused) as refused:
        _within_the_hub(hub, member)
    assert refused.value.message == (
        f"repos split: the path {member} could not be read:"
        f" {_UNREADABLE_TAIL}"
    ), refused.value.message

    # the control: a readable member link to a folder inside the hub
    store = hub / "stores" / "app"
    store.mkdir(parents=True)
    linked = hub / "repos" / "ctl"
    linked.parent.mkdir(parents=True, exist_ok=True)
    os.symlink(store, linked)
    assert _within_the_hub(hub, linked) is True


def test_a_first_stat_of_the_members_common_dir_is_refused(tmp_path,
                                                           monkeypatch):
    """The member-side clause of the hub's-own check (the landed row
    c1r2-member-stat-oserror-false, back in its base form): the FIRST stat
    of the member's common directory, whose ``OSError`` the check answers
    with the not-a-repository refusal — the stand-in fails once, at that
    stat and no other (the caller named by its frame), and the command
    answers exit 1 with the whole sentence, nothing made. With the clause
    answered ``False`` the split is made, exit 0
    (co-final-product-140-C1-2)."""
    hub = make_with_split(tmp_path / "hub", third=True)
    member = _unborn(hub / "repos" / "app", _branch(hub))
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    real = os.stat
    spent = {"n": 0}

    def stat(path, *args, **kwargs):
        if (Path(path) == member / ".git" and spent["n"] == 0
                and sys._getframe(1).f_code.co_name == "_is_the_hubs_repository"):
            spent["n"] += 1
            raise OSError("the member's stat boomed")
        return real(path, *args, **kwargs)

    monkeypatch.setattr(os, "stat", stat)
    code, out, err = _split(hub, tmp_path)
    assert spent["n"] == 1, "the stand-in never met its stat"
    assert code == 1, (out, err)
    assert "internal error" not in out + err, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    assert data["error"] == (
        f"repos split: {member / '.git'} is not a git repository: another"
        " vsdd repos split may be making the member — run the same command"
        f" again; if the folder stays so, complete it yourself: git init -b"
        f" {_branch(hub)} {member}"
    ), data
    assert "app" not in [row["name"] for row in data["repos"]], data
    assert b"repos/app/" not in _exclude_lines(hub), "an exclude line was written"
    assert config.read_bytes() == config_before, "the configuration moved"


def test_the_guards_own_member_read_is_refused(tmp_path, monkeypatch):
    """The places guard's own read of the member's common directory — the
    SECOND ``--git-common-dir`` asked in the member's folder, the first
    the hub's-own check's — whose git cannot answer, is the member read's
    refusal, exit 1, nothing made; with the clause answering ``return``,
    the guard passes where it cannot measure and the split is made
    (co-final-product-140-C1-2)."""
    from vsdd.state import gitrun

    hub = make_with_split(tmp_path / "hub", third=True)
    member = _unborn(hub / "repos" / "app", _branch(hub))
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    real = gitrun.git
    seen = {"n": 0}

    def git(cwd, *args, **kwargs):
        if (Path(cwd) == member
                and args[:2] == ("rev-parse", "--git-common-dir")):
            seen["n"] += 1
            if seen["n"] == 2:
                raise gitrun.GitError("the member read boomed", 1, "")
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git", git)
    code, out, err = _split(hub, tmp_path)
    assert seen["n"] == 2, "the stand-in never met the guard's own read"
    assert code == 1, (out, err)
    assert "internal error" not in out + err, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    assert data["error"] == (
        "repos split: git could not read the member app: the member read"
        " boomed — run the same command again"
    ), data
    assert "app" not in [row["name"] for row in data["repos"]], data
    assert b"repos/app/" not in _exclude_lines(hub), "an exclude line was written"
    assert config.read_bytes() == config_before, "the configuration moved"


def test_the_guards_own_stat_of_the_members_common_dir_is_refused(tmp_path,
                                                                  monkeypatch):
    """The places guard's own stat of the member's common directory (the
    second of the two the guard pairs, the hub's-own check's the first):
    its ``OSError`` is answered with the not-a-repository refusal, exit 1,
    nothing made; with the clause answering ``return``, the guard passes
    where it cannot measure and the split is made
    (co-final-product-140-C1-2)."""
    hub = make_with_split(tmp_path / "hub", third=True)
    member = _unborn(hub / "repos" / "app", _branch(hub))
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    real = os.stat
    spent = {"n": 0}

    def stat(path, *args, **kwargs):
        if (Path(path) == member / ".git" and spent["n"] == 0
                and sys._getframe(1).f_code.co_name
                == "_first_commit_places_guard"):
            spent["n"] += 1
            raise OSError("the guard's stat boomed")
        return real(path, *args, **kwargs)

    monkeypatch.setattr(os, "stat", stat)
    code, out, err = _split(hub, tmp_path)
    assert spent["n"] == 1, "the stand-in never met its stat"
    assert code == 1, (out, err)
    assert "internal error" not in out + err, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    assert data["error"] == (
        f"repos split: {member / '.git'} is not a git repository: another"
        " vsdd repos split may be making the member — run the same command"
        f" again; if the folder stays so, complete it yourself: git init -b"
        f" {_branch(hub)} {member}"
    ), data
    assert "app" not in [row["name"] for row in data["repos"]], data
    assert b"repos/app/" not in _exclude_lines(hub), "an exclude line was written"
    assert config.read_bytes() == config_before, "the configuration moved"


# ---- co-final-product-140-r2: the stat's no-error branch, held -------------

def test_a_logs_regular_file_is_judged_as_today(tmp_path):
    """A born member whose ``.git/logs`` is a regular file: the place
    ``logs/refs/heads`` answers ``ENOTDIR``, the stat's no-error branch
    judges it as today, and the member is adopted, exit 0, as on the base
    (co-final-product-140-r2-C1-1 (1); the world measured adopted on the
    first round's mark 7d08bf18). With ``NotADirectoryError`` refused by
    the stat the world answers the could-not-be-read refusal instead —
    the break row r2c11-logs-file-nad-refused."""
    hub = make_with_split(tmp_path / "hub", third=True)
    member = _born(hub / "repos" / "app", _branch(hub))
    logs = member / ".git" / "logs"
    shutil.rmtree(logs)
    logs.write_text("not a folder", encoding="utf-8")
    code, out, err = _split(hub, tmp_path)
    assert code == 0, (out, err)
    data = json.loads(out)
    assert data["ok"] is True and data["error"] == "", data
    assert "app" in [row["name"] for row in data["repos"]], data
    assert b"repos/app/" in _exclude_lines(hub)


@pytest.mark.parametrize("born", [False, True])
def test_a_member_folder_without_search_permission_is_refused(tmp_path, born):
    """A member folder without search permission (mode 0600, an own
    repository, born and unborn): the validation's read of its ``.git``
    answers ``EACCES``, and the could-not-be-read refusal names the
    member folder, whose search permission the read wanted, not the
    member's ``.git`` — a .git named there could not be given it while
    the folder lacks its search, so the remedy as written would not end
    in a split (co-final-product-140-r2-C2-3, the second round's way (1))
    — exit 1, nothing made, under every interpreter, where
    ``Path.is_file`` made the answer depend on it
    (co-final-product-140-r2-C1-2). The remedy carried out: the read and
    search permission given to the folder the sentence names, the same
    command again ends in a split made."""
    hub = make_with_split(tmp_path / f"hub-{born}", third=True)
    member = (_born if born else _unborn)(hub / "repos" / "app",
                                          _branch(hub))
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    hub_before = _tree_listing(hub / ".git")
    mode_before = member.stat().st_mode & 0o777
    try:
        member.chmod(0o600)
        code, out, err = _split(hub, tmp_path)
        assert code == 1, (out, err)
        assert "internal error" not in out + err, (out, err)
        data = json.loads(out)
        assert data["ok"] is False, data
        assert data["error"] == (
            f"repos split: the path {member} could not be read:"
            f" {_UNREADABLE_TAIL}"
        ), data
        assert "app" not in [row["name"] for row in data["repos"]], data
        assert b"repos/app/" not in _exclude_lines(hub), "an exclude line"
        assert config.read_bytes() == config_before, "the configuration moved"
        assert _tree_listing(hub / ".git") == hub_before, "the hub's .git moved"

        # the remedy the sentence names, carried out: the permission
        # given back, the same command again ends in a split made
        member.chmod(mode_before)
        code, out, err = _split(hub, tmp_path)
        assert code == 0, (out, err)
        data = json.loads(out)
        assert data["ok"] is True and data["error"] == "", data
        assert "app" in [row["name"] for row in data["repos"]], data
        assert b"repos/app/" in _exclude_lines(hub)
    finally:
        member.chmod(mode_before)


def test_a_logs_folder_without_search_permission_is_judged_as_today(tmp_path):
    """A born member whose ``.git/logs`` has no search permission: the
    stat of the place ``logs/refs/heads`` answers ``EACCES``, which is
    no ``ELOOP``, so it is judged as today and the member is adopted,
    exit 0, as on the base (co-final-product-140-r2-C2-1: the guard is
    never wider than its ruling). With the stat's catch widened back to
    every error the world is refused — the break row
    r2c21-logs-perm-widened."""
    hub = make_with_split(tmp_path / "hub", third=True)
    member = _born(hub / "repos" / "app", _branch(hub))
    logs = member / ".git" / "logs"
    mode_before = logs.stat().st_mode & 0o777
    try:
        logs.chmod(0o600)
        code, out, err = _split(hub, tmp_path)
        assert code == 0, (out, err)
        data = json.loads(out)
        assert data["ok"] is True and data["error"] == "", data
        assert "app" in [row["name"] for row in data["repos"]], data
        assert b"repos/app/" in _exclude_lines(hub)
    finally:
        logs.chmod(mode_before)


def test_the_folders_helper_judges_a_path_under_a_file_as_today(tmp_path):
    """:func:`_within_the_hub` asked of a member path under a regular
    file: the stat answers ``ENOTDIR``, the no-error branch judges it as
    today, and the helper answers True, inside
    (co-final-product-140-r2-C1-1 (2), asked directly as the guard asks
    it). With ``NotADirectoryError`` refused by the stat the helper
    raises the could-not-be-read refusal — the break row
    r2c11-folder-nad-refused."""
    from vsdd.gates.repos import _within_the_hub

    hub = make_with_split(tmp_path / "hub", third=True)
    door = hub / "door"
    door.write_text("a plain file", encoding="utf-8")
    under = door / "member"
    assert _within_the_hub(hub, under) is True


def test_the_git_directory_helper_judges_a_link_under_a_file_as_today(
        tmp_path):
    """:func:`_git_directory_within_the_hub` asked of a member whose
    ``.git`` links under a regular file: the stat answers ``ENOTDIR``,
    the no-error branch judges it as today, and the helper answers True,
    inside (co-final-product-140-r2-C1-1 (3)). With
    ``NotADirectoryError`` refused by the stat the helper raises the
    could-not-be-read refusal — the break row
    r2c11-gitdir-nad-refused."""
    from vsdd.gates.repos import _git_directory_within_the_hub

    hub = make_with_split(tmp_path / "hub", third=True)
    member = hub / "repos" / "app"
    member.mkdir(parents=True)
    door = hub / "door"
    door.write_text("a plain file", encoding="utf-8")
    os.symlink(door / "child", member / ".git")
    assert _git_directory_within_the_hub(hub, member) is True


def test_the_git_directory_helper_judges_a_dangling_link_as_today(tmp_path):
    """:func:`_git_directory_within_the_hub` asked of a member whose
    ``.git`` is a link to a folder that is not there: the stat answers
    ``ENOTDIR``'s neighbour ``FileNotFoundError``, the no-error branch
    judges it as today, and the helper answers True, inside
    (co-final-product-140-r2-C1-1 (4)). With ``FileNotFoundError``
    refused by the stat the helper raises the could-not-be-read refusal
    — the break row r2c11-gitdir-fn-refused."""
    from vsdd.gates.repos import _git_directory_within_the_hub

    hub = make_with_split(tmp_path / "hub", third=True)
    member = hub / "repos" / "app"
    member.mkdir(parents=True)
    os.symlink(hub / "nowhere", member / ".git")  # dangling, inside the hub
    assert _git_directory_within_the_hub(hub, member) is True


# ---- co-final-product-140-r2-C2-2: the validation's listing, held by tests --


def test_a_member_folder_that_cannot_be_listed_is_refused(tmp_path):
    """A member folder without read permission (mode 0300) that holds a
    person's file and no ``.git``: the validation's listing answers
    ``EACCES`` and the could-not-be-read refusal names the folder — exit
    1, nothing made — where a listing that fails open runs ``git init``
    in the person's folder (co-final-product-140-r2-C2-2, part 1)."""
    hub = make_with_split(tmp_path / "hub", third=True)
    member = hub / "repos" / "app"
    member.mkdir(parents=True)
    (member / "notes.txt").write_text("a person's file\n")
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()

    def git_file_bytes(root: Path) -> dict:
        return {str(p.relative_to(root)): p.read_bytes()
                for p in sorted(root.rglob("*")) if p.is_file()}

    hub_before = git_file_bytes(hub / ".git")
    mode_before = member.stat().st_mode & 0o777
    try:
        member.chmod(0o300)
        code, out, err = _split(hub, tmp_path)
        assert code == 1, (out, err)
        assert "internal error" not in out + err, (out, err)
        data = json.loads(out)
        assert data["ok"] is False, data
        assert data["error"] == (
            f"repos split: the path {member} could not be read:"
            f" {_UNREADABLE_TAIL}"
        ), data
        assert "app" not in [row["name"] for row in data["repos"]], data
        assert b"repos/app/" not in _exclude_lines(hub), "an exclude line"
        assert config.read_bytes() == config_before, "the configuration moved"
        # the hub's .git compared by its bytes, not its names: the
        # exclude line of a made member lands in the standing
        # info/exclude and the listing alone would stay equal
        assert git_file_bytes(hub / ".git") == hub_before, \
            "the hub's .git moved"
    finally:
        member.chmod(mode_before)
    assert sorted(entry.name for entry in member.iterdir()) == ["notes.txt"], (
        "something was made in the person's folder")


def test_a_member_path_that_is_a_file_is_left_to_gits_own_refusal(tmp_path):
    """A member path that is a regular file: the validation's reads answer
    ``ENOTDIR`` and judge it as not there, as today, and the making then
    meets git's own refusal — exit 1, no internal error, the file
    untouched, nothing made (co-final-product-140-r2-C2-2, part 3)."""
    hub = make_with_split(tmp_path / "hub", third=True)
    member = hub / "repos" / "app"
    member.parent.mkdir(parents=True, exist_ok=True)
    member.write_text("a regular file\n")
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    code, out, err = _split(hub, tmp_path)
    assert code == 1, (out, err)
    assert "internal error" not in out + err, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    assert data["error"].startswith(
        "repos split: git refused the member app:"), data
    # the prefix alone also passes on 'git is not available' (127) and on
    # a timeout (124): name git's own exit and its own words beside it
    assert "exited 128" in data["error"] or "cannot mkdir" in data["error"], \
        data
    assert "could not be read" not in data["error"], data
    assert member.read_text() == "a regular file\n", "the file moved"
    assert b"repos/app/" not in _exclude_lines(hub), "an exclude line"
    assert config.read_bytes() == config_before, "the configuration moved"


# ---- ORCH-1267: a first-commit place linked to an unsearchable folder ------

@pytest.mark.parametrize("born", [False, True])
@pytest.mark.parametrize("place", ["logs", "refs-heads"])
def test_a_first_commit_place_linked_to_an_unsearchable_folder_is_refused(
        tmp_path, place, born):
    """The member's own ``.git/logs`` or ``.git/refs/heads`` a link to a
    folder of the hub at mode zero, born and unborn: the places guard's
    repository read — ``(ancestor / "HEAD").exists()`` and its two
    ``is_dir()`` — re-raised the permission error on Python 3.11 and 3.12
    (internal error, exit 2) and answered ``False`` from 3.13 on (a
    refusal in other words); one hub answers in one voice (ORCH-1267,
    the rule of Z1 at the guard's fourth read): exit 1, the
    could-not-be-read sentence with the place named, nothing made, under
    every interpreter. Measured on the base e8c5f5a8 through the real
    launcher and under 3.11 (exit 2, internal error) and 3.14, 3.15
    (exit 1, the outside-any-git-directory sentence)."""
    hub = make_with_split(tmp_path / f"hub-{place}-{born}", third=True)
    member = (_born if born else _unborn)(
        hub / "repos" / "app", _branch(hub))
    zero = hub / "zero"
    zero.mkdir()
    (zero / "inside").write_text("a file of the hub's\n", encoding="utf-8")
    mode_before = zero.stat().st_mode & 0o777
    target = member / ".git" / {"logs": "logs",
                                "refs-heads": "refs/heads"}[place]
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    hub_before = _tree_listing(hub / ".git")
    try:
        if target.exists():
            shutil.rmtree(target)
        zero.chmod(0)
        os.symlink(zero, target)
        code, out, err = _split(hub, tmp_path)
        assert code == 1, (out, err)
        assert "internal error" not in out + err, (out, err)
        data = json.loads(out)
        assert data["ok"] is False, data
        assert data["error"] == (
            f"repos split: the path {zero} could not be read:"
            f" {_UNREADABLE_TAIL}"
        ), data
        assert "app" not in [row["name"] for row in data["repos"]], data
        assert b"repos/app/" not in _exclude_lines(hub), "an exclude line"
        assert config.read_bytes() == config_before, "the configuration moved"
        assert _tree_listing(hub / ".git") == hub_before, "the hub's .git moved"
    finally:
        zero.chmod(mode_before)


# ---- co-final-product-140-r2-C2-2: the validation's reads, crossed ---------

_GRID_ERRNOS = ("ENOENT", "ENOTDIR", "ELOOP", "EACCES")

#: The reads of :func:`vsdd.gates.repos._validate_free` and of its helpers
#: that one world of the command reaches — the member stat, the ``.git``
#: stat, the listing, :func:`_within_the_hub`'s resolve and stat — crossed
#: with the four errnos, a stand-in failing once at the site.
_GRID_REFUSED = {
    ("member-stat", "ELOOP"), ("member-stat", "EACCES"),
    ("dotgit-stat", "ELOOP"), ("dotgit-stat", "EACCES"),
    ("listing", "ELOOP"), ("listing", "EACCES"),
    ("helper-resolve", "ENOENT"), ("helper-resolve", "ENOTDIR"),
    ("helper-resolve", "ELOOP"), ("helper-resolve", "EACCES"),
    ("helper-stat", "ELOOP"),
}


def _break_read(monkeypatch, site: str, member: Path, errno_name: str) -> dict:
    """A stand-in that fails ONCE, at the read ``site`` of the grid: the
    watched path, the caller whose read it is and the raising form follow
    the site; every other read of the command is answered as today. The
    sites of the places guard (``places-resolve``, ``places-stat``,
    ``gitdir-resolve``, ``gitdir-stat``, ``objects-listing``,
    ``bare-marker``) read a world whose member is an own repository whose
    ``.git/index`` and ``.git/COMMIT_EDITMSG`` link into a plain folder
    ``<hub>/plain`` of the hub — ``member`` is the member's path, the
    plain folder derived from it (co-final-product-227-C1-1)."""
    number = getattr(errno, errno_name)
    form = {errno.ENOENT: FileNotFoundError,
            errno.ENOTDIR: NotADirectoryError,
            errno.EACCES: PermissionError}.get(number, OSError)
    hub = member.parent.parent
    watched, caller, kind = {
        "member-stat": (member, "_validate_free", "stat"),
        "dotgit-stat": (member / ".git", "_validate_free", "stat"),
        "listing": (member, None, "scandir"),
        "helper-resolve": (member, "_within_the_hub", "resolve"),
        "helper-stat": (member, "_within_the_hub", "stat"),
        "places-resolve": (member / ".git" / "index", "real", "resolve"),
        "places-stat": (member / ".git" / "index", "real", "stat"),
        "gitdir-resolve": (member / ".git", "_git_directory_within_the_hub",
                           "resolve"),
        "gitdir-stat": (member / ".git", "_git_directory_within_the_hub",
                        "stat"),
        "objects-listing": (member / ".git" / "objects",
                            "_first_commit_places_guard", "scandir"),
        "bare-marker": (hub / "plain" / "HEAD", "_bare_marker", "stat"),
    }[site]
    spent = {"n": 0}

    def boom():
        spent["n"] += 1
        raise form(number, "the stand-in's error: boomed")

    real_stat = os.stat

    def stat_replacement(path, *args, **kwargs):
        if (Path(path) == watched and spent["n"] == 0
                and (caller is None
                     or sys._getframe(1).f_code.co_name == caller)):
            boom()
        return real_stat(path, *args, **kwargs)

    real_scandir = os.scandir

    def scandir_replacement(path, *args, **kwargs):
        if (Path(path) == watched and spent["n"] == 0
                and (caller is None
                     or sys._getframe(1).f_code.co_name == caller)):
            boom()
        return real_scandir(path, *args, **kwargs)

    real_resolve = Path.resolve

    def resolve_replacement(self, strict=False, _real=real_resolve):
        if (Path(self) == watched and spent["n"] == 0
                and (caller is None
                     or sys._getframe(1).f_code.co_name == caller)):
            boom()
        return _real(self, strict=strict)

    if kind == "stat":
        monkeypatch.setattr(os, "stat", stat_replacement)
    elif kind == "scandir":
        monkeypatch.setattr(os, "scandir", scandir_replacement)
    else:
        monkeypatch.setattr(Path, "resolve", resolve_replacement)
    return spent


@pytest.mark.parametrize("errno_name", _GRID_ERRNOS)
@pytest.mark.parametrize("site", ("member-stat", "dotgit-stat", "listing",
                                  "helper-resolve", "helper-stat"))
def test_the_validation_reads_crossed_answer_the_ruled_verdict(
        tmp_path, monkeypatch, site, errno_name):
    """One table in place of chosen cases (co-final-product-140-r2-C2-2,
    the last confirmer's change of approach; the grid small): every read
    of :func:`vsdd.gates.repos._validate_free` and of its folder helper
    that one world of the command reaches, crossed with ``ENOENT``,
    ``ENOTDIR``, ``ELOOP`` and ``EACCES`` raised once at the site. Each
    cell asserts the verdict the ruling gives — refused with the
    could-not-be-read sentence and the path named, or judged as today —
    and that a refused cell makes nothing. The listing's ``ELOOP`` cell
    holds the break that narrows the listing's catch to
    ``PermissionError``, its ``ENOTDIR`` cell the break that keeps
    ``NotADirectoryError`` while dropping ``FileNotFoundError`` — the two
    breaks that leave the landed rows green."""
    hub = make_with_split(tmp_path / f"hub-{site}-{errno_name}", third=True)
    member = hub / "repos" / "app"
    member.mkdir(parents=True)  # an empty member folder, no .git
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    spent = _break_read(monkeypatch, site, member, errno_name)
    code, out, err = _split(hub, tmp_path)
    data = json.loads(out)
    if (site, errno_name) in _GRID_REFUSED:
        assert code == 1, (out, err)
        assert "internal error" not in out + err, (out, err)
        # the .git stat's refusal names the first folder on the way to
        # the .git whose lookup errs — the .git itself in this world (the
        # stand-in spent, the helper's ask of the .git errs as the read
        # did), the link to repair for ELOOP and every other error alike
        # (co-final-product-140-r2-C2-3, co-final-product-227-C2-1)
        if site == "dotgit-stat":
            named = member / ".git"
        else:
            named = member
        assert data["error"] == (
            f"repos split: the path {named} could not be read:"
            f" {_UNREADABLE_TAIL}"
        ), data
        assert data["ok"] is False, data
        assert b"repos/app/" not in _exclude_lines(hub), "an exclude line"
        assert config.read_bytes() == config_before, "the configuration moved"
        assert not (member / ".git").is_dir(), "something was made"
    else:
        assert code == 0, (out, err)
        assert data["ok"] is True and data["error"] == "", data
        assert "app" in [row["name"] for row in data["repos"]], data
        assert b"repos/app/" in _exclude_lines(hub)
    assert spent["n"] == 1, "the stand-in never met its read"


def test_the_members_first_stat_failing_once_is_refused(tmp_path, monkeypatch):
    """The first stat's other-error clause, held (co-final-product-140-r2-C2-2,
    part 2): a stand-in on ``os.stat`` that raises ``PermissionError``
    once, at the member folder's first stat only — the ``.git`` stat
    behind it meets the same error in every world a person can build, so
    only a stand-in tells the two apart — answers exit 1 with the
    could-not-be-read sentence naming the folder, nothing made; with the
    clause answered ``member = None`` the person's folder is made a
    member (the break row c2r2-member-stat-fails-open)."""
    hub = make_with_split(tmp_path / "hub", third=True)
    member = hub / "repos" / "app"
    member.mkdir(parents=True)
    (member / "notes.txt").write_text("a person's file\n", encoding="utf-8")
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    real = os.stat
    spent = {"n": 0}

    def stat(path, *args, **kwargs):
        if (Path(path) == member and spent["n"] == 0
                and sys._getframe(1).f_code.co_name == "_validate_free"):
            spent["n"] += 1
            raise PermissionError(errno.EACCES, "the member's stat boomed")
        return real(path, *args, **kwargs)

    monkeypatch.setattr(os, "stat", stat)
    code, out, err = _split(hub, tmp_path)
    assert spent["n"] == 1, "the stand-in never met its stat"
    assert code == 1, (out, err)
    assert "internal error" not in out + err, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    assert data["error"] == (
        f"repos split: the path {member} could not be read:"
        f" {_UNREADABLE_TAIL}"
    ), data
    assert "app" not in [row["name"] for row in data["repos"]], data
    assert b"repos/app/" not in _exclude_lines(hub), "an exclude line"
    assert config.read_bytes() == config_before, "the configuration moved"


# ---- co-final-product-140-r2-C2-3: the remedy's words, carried out ---------

@pytest.mark.parametrize("world", ["mode0600-own-repository",
                                   "repos-no-search",
                                   "git-names-itself",
                                   "zero-link-born",
                                   "zero-link-unborn"])
def test_the_unreadable_remedy_as_written_ends_in_a_split(tmp_path, world):
    """The remedy the could-not-be-read sentence names, carried out AS
    WRITTEN (co-final-product-140-r2-C2-3, the ruling's words; the second
    round's way (1)): read and search permission given to the path the
    sentence names, in all five worlds — a member folder at mode 0600
    with an own repository, whose read permission alone was there already
    and the command refused again; ``repos/`` itself without search
    permission, whose own stat errs through the folder on the way, named
    by the shallowest folder whose lookup errs; the named link
    repaired where the member's ``.git`` names itself; and the member's
    own repository — born and unborn — whose ``.git`` is a link that
    leads through a folder without search permission, named the ``.git``
    and ended in a split once the link is repaired
    (co-final-product-227-C2-1); the same command
    again ends in a split made."""
    hub = make_with_split(tmp_path / f"hub-{world}", third=True)
    member = hub / "repos" / "app"
    zero = None  # world (d)'s closed folder on the .git link's way
    if world == "mode0600-own-repository":
        member = _born(member, _branch(hub))
        watched = member  # the .git stat's EACCES: the folder named
        mode_before = member.stat().st_mode & 0o777
    elif world == "repos-no-search":
        watched = hub / "repos"
        watched.mkdir(exist_ok=True)  # the member itself is not there yet
        mode_before = watched.stat().st_mode & 0o777
    elif world == "git-names-itself":
        member.mkdir(parents=True, exist_ok=True)
        watched = member / ".git"
        os.symlink(watched, watched)  # a link that names itself
    else:
        # world (d), born and unborn: the member's own repository whose
        # .git is a link to its git directory <hub>/zero/gd, the folder
        # zero without search permission
        # (co-final-product-227-C2-1)
        member = (_born if world == "zero-link-born" else _unborn)(
            member, _branch(hub))
        zero = hub / "zero"
        zero.mkdir()
        os.rename(member / ".git", zero / "gd")
        os.symlink(zero / "gd", member / ".git")
        watched = member / ".git"  # the link, named: its way errs on it
        mode_before = zero.stat().st_mode & 0o777
    try:
        if world == "mode0600-own-repository":
            member.chmod(0o600)  # read, no search
        elif world == "repos-no-search":
            watched.chmod(0o600)  # read, no search
        elif zero is not None:
            zero.chmod(0o600)  # no search on the link's way
        code, out, err = _split(hub, tmp_path)
        assert code == 1, (out, err)
        assert "internal error" not in out + err, (out, err)
        data = json.loads(out)
        assert data["ok"] is False, data
        assert data["error"] == (
            f"repos split: the path {watched} could not be read:"
            f" {_UNREADABLE_TAIL}"
        ), data
        # the remedy, carried out as written: the permission the sentence
        # names (read and search) given to the path it names, the named
        # link repaired
        if world == "mode0600-own-repository":
            member.chmod(0o700)
        elif world == "repos-no-search":
            watched.chmod(0o700)
        elif world == "git-names-itself":
            os.unlink(member / ".git")
        else:
            # the link repaired: the folder's search given back, the git
            # directory moved into the member, the link gone
            zero.chmod(0o700)
            os.unlink(member / ".git")
            os.rename(zero / "gd", member / ".git")
        code, out, err = _split(hub, tmp_path)
        assert code == 0, (out, err)
        data = json.loads(out)
        assert data["ok"] is True and data["error"] == "", data
        assert "app" in [row["name"] for row in data["repos"]], data
        assert b"repos/app/" in _exclude_lines(hub)
    finally:
        if world == "mode0600-own-repository":
            member.chmod(mode_before)
        elif world == "repos-no-search":
            watched.chmod(mode_before)
        elif zero is not None:
            zero.chmod(mode_before)


def test_the_remedy_ends_in_a_split_or_in_another_true_refusal(tmp_path):
    """The comment's whole claim, held by the worlds where the remedy is
    carried out as written on the path named and the same command again
    answers a DIFFERENT, true refusal — never the same sentence again
    (co-final-product-401-C1-2, ORCH-1955's rule for a comment that says
    what always happens): (a) a member folder at mode 0600 holding one
    file and no ``.git``, named by the ``.git`` stat's error and, its
    search given back, refused with the holds-files sentence; (b) a born
    member whose ``.git`` links to a git directory outside the hub
    through a folder without search permission, named the link and, the
    folder's search given back, refused with the git-directory-outside
    sentence."""
    hub = make_with_split(tmp_path / "hub-holds-files", third=True)
    member = hub / "repos" / "app"
    member.mkdir(parents=True)
    (member / "notes.txt").write_text("a person's file\n", encoding="utf-8")
    watched = member
    mode_before = member.stat().st_mode & 0o777
    try:
        member.chmod(0o600)  # read, no search: the .git stat's EACCES
        code, out, err = _split(hub, tmp_path)
        assert code == 1, (out, err)
        data = json.loads(out)
        assert data["error"] == (
            f"repos split: the path {watched} could not be read:"
            f" {_UNREADABLE_TAIL}"
        ), data
        member.chmod(0o700)  # the remedy, carried out as written
        code, out, err = _split(hub, tmp_path)
        assert code == 1, (out, err)
        assert "internal error" not in out + err, (out, err)
        data = json.loads(out)
        assert data["ok"] is False, data
        # another, true refusal — the same sentence never again
        assert data["error"] == (
            f"repos split: {member} holds files and is no git repository:"
            " move them or name another member"
        ), data
        assert "could not be read" not in data["error"], data
    finally:
        member.chmod(mode_before)

    hub = make_with_split(tmp_path / "hub-zero-outside", third=True)
    member = _born(hub / "repos" / "app", _branch(hub))
    zero = tmp_path / "outside" / "zero"
    zero.mkdir(parents=True)
    os.rename(member / ".git", zero / "gd")  # the git directory, outside
    os.symlink(zero / "gd", member / ".git")  # the member's .git, a link
    watched = member / ".git"
    mode_before = zero.stat().st_mode & 0o777
    try:
        zero.chmod(0o600)  # no search on the link's own way
        code, out, err = _split(hub, tmp_path)
        assert code == 1, (out, err)
        assert "internal error" not in out + err, (out, err)
        data = json.loads(out)
        assert data["error"] == (
            f"repos split: the path {watched} could not be read:"
            f" {_UNREADABLE_TAIL}"
        ), data
        zero.chmod(0o700)  # the search given back, the remedy carried out
        code, out, err = _split(hub, tmp_path)
        assert code == 1, (out, err)
        assert "internal error" not in out + err, (out, err)
        data = json.loads(out)
        assert data["ok"] is False, data
        # another, true refusal — the same sentence never again
        assert data["error"] == (
            f"repos split: the git directory {watched} lies outside"
            f" the hub: move the repository under repos/app, or name"
            " another member"
        ), data
        assert "could not be read" not in data["error"], data
    finally:
        zero.chmod(mode_before)

# ---- co-final-product-227-C1-1: the places guard's reads, crossed ----------

#: The places-guard cells the could-not-be-read refusal answers; every
#: other cell of the grid is judged as today and answers the place
#: sentence. The reads: :func:`_first_commit_places_guard.real`'s resolve
#: and stat, the git-directory helper's resolve and stat, the object
#: directory's listing and :func:`_bare_marker`'s stat, each crossed with
#: the four errnos by a stand-in that fails once at the site
#: (co-final-product-227-C1-1).
_PLACES_REFUSED = {
    ("places-resolve", "ENOENT"), ("places-resolve", "ENOTDIR"),
    ("places-resolve", "ELOOP"), ("places-resolve", "EACCES"),
    ("places-stat", "ELOOP"),
    ("gitdir-resolve", "ENOENT"), ("gitdir-resolve", "ENOTDIR"),
    ("gitdir-resolve", "ELOOP"), ("gitdir-resolve", "EACCES"),
    ("gitdir-stat", "ELOOP"),
    ("objects-listing", "ENOENT"), ("objects-listing", "ENOTDIR"),
    ("objects-listing", "ELOOP"), ("objects-listing", "EACCES"),
    ("bare-marker", "ELOOP"), ("bare-marker", "EACCES"),
}

#: The path each refused cell names, by its site: the read's own argument
#: spelled (the place's spelling, the member's git directory, the object
#: directory) and, for :func:`_bare_marker`, the PLACE the guard asks
#: about — never the marker's target.
_PLACES_NAMED = {
    "places-resolve": "{member}/.git/index",
    "places-stat": "{member}/.git/index",
    "gitdir-resolve": "{member}/.git",
    "gitdir-stat": "{member}/.git",
    "objects-listing": "{member}/.git/objects",
    "bare-marker": "{plain}/index",
}


def _own_member_with_linked_places(hub, born):
    """An own repository of the member whose ``.git/index`` and
    ``.git/COMMIT_EDITMSG`` link to regular files in a plain folder
    ``<hub>/plain`` of the hub — a world that reaches every read of the
    places guard (co-final-product-227-C1-1)."""
    plain = hub / "plain"
    plain.mkdir(exist_ok=True)
    (plain / "index").write_text("an index's bytes\n", encoding="utf-8")
    (plain / "COMMIT_EDITMSG").write_text("a message\n", encoding="utf-8")
    member = (_born if born else _unborn)(hub / "repos" / "app",
                                          _branch(hub))
    for name in ("index", "COMMIT_EDITMSG"):
        target = member / ".git" / name
        if target.exists() or target.is_symlink():
            target.unlink()
        os.symlink(plain / name, target)
    return plain


def _places_expected(site, errno_name, member, plain):
    """The ruled verdict of one grid cell, as its whole sentence: the
    could-not-be-read refusal with the path the site names, or — judged
    as today — the place sentence with the place named."""
    if (site, errno_name) in _PLACES_REFUSED:
        return (f"repos split: the path "
                f"{_PLACES_NAMED[site].format(member=member, plain=plain)}"
                f" could not be read: {_UNREADABLE_TAIL}")
    return (f"repos split: the first commit's place {plain / 'index'} lies"
            " in the hub outside the member's git directory: give the"
            " member a repository of its own, or name another member")


@pytest.mark.parametrize("errno_name", _GRID_ERRNOS)
@pytest.mark.parametrize("site", ("places-resolve", "places-stat",
                                  "gitdir-resolve", "gitdir-stat",
                                  "objects-listing", "bare-marker"))
def test_the_places_guard_reads_crossed_answer_the_ruled_verdict(
        tmp_path, monkeypatch, site, errno_name):
    """The crossed grid of the places guard's reads
    (co-final-product-227-C1-1, the change of approach co-final-product-
    140-r2-C2-2 took): every read one world of the command reaches — an
    own member whose first commit's places lie in a plain folder of the
    hub — crossed with ``ENOENT``, ``ENOTDIR``, ``ELOOP`` and ``EACCES``
    raised once at the site. Each cell asserts the ruled verdict — the
    could-not-be-read refusal with the path named, or judged as today
    (the place sentence, the place named) — and that nothing is made and
    no internal error answers, under the round's one rule for the
    guard's reads."""
    hub = make_with_split(tmp_path / f"hub-{site}-{errno_name}", third=True)
    member = hub / "repos" / "app"
    plain = _own_member_with_linked_places(hub, born=True)
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    spent = _break_read(monkeypatch, site, member, errno_name)
    code, out, err = _split(hub, tmp_path)
    data = json.loads(out)
    assert code == 1, (out, err)
    assert "internal error" not in out + err, (out, err)
    assert data["ok"] is False, data
    assert data["error"] == _places_expected(site, errno_name, member,
                                             plain), data
    assert spent["n"] == 1, "the stand-in never met its read"
    assert b"repos/app/" not in _exclude_lines(hub), "an exclude line"
    assert config.read_bytes() == config_before, "the configuration moved"
    assert "app" not in [row["name"] for row in data["repos"]], data


@pytest.mark.parametrize("born", [True, False])
def test_the_linked_index_places_get_the_shares_refusal(tmp_path, born):
    """An own member, born and unborn, whose ``.git/index`` and
    ``.git/COMMIT_EDITMSG`` link to regular files in a plain folder of
    the hub: the places guard's repository read —
    :func:`vsdd.gates.repos._bare_marker`'s stat of
    ``<hub>/plain/index/HEAD`` — answers ``ENOTDIR`` (the place's first
    ancestor is a file), the not-there clause takes it, and the place is
    judged by its path: exit 1, the place sentence with the place named,
    nothing made — where a not-there clause that dropped
    ``NotADirectoryError`` answered the could-not-be-read refusal, a
    remedy untrue of a file (the break row
    c1-1-bare-marker-nad-dropped, co-final-product-227-C1-1)."""
    hub = make_with_split(tmp_path / f"hub-{born}", third=True)
    plain = _own_member_with_linked_places(hub, born=born)
    config = hub / ".factory" / "factory.toml"
    config_before = config.read_bytes()
    code, out, err = _split(hub, tmp_path)
    assert code == 1, (out, err)
    assert "internal error" not in out + err, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    assert data["error"] == (
        f"repos split: the first commit's place {plain / 'index'} lies in"
        " the hub outside the member's git directory: give the member a"
        " repository of its own, or name another member"
    ), data
    assert b"repos/app/" not in _exclude_lines(hub), "an exclude line"
    assert config.read_bytes() == config_before, "the configuration moved"


def test_an_objects_file_names_no_repository(tmp_path):
    """A plain folder of the hub that holds ``HEAD``, ``refs`` and an
    ``objects`` FILE: the place linked into it is judged by
    :func:`vsdd.gates.repos._the_other_repository`, whose folder test —
    a marker that is no folder is no repository — leaves the ancestor
    unnamed: the place sentence, never that the place lies in the
    repository ``<hub>/plain`` (the break row
    c1-1-bare-marker-folder-test-passes, co-final-product-227-C1-1)."""
    hub = make_with_split(tmp_path / "hub", third=True)
    plain = hub / "plain"
    plain.mkdir()
    for name in ("HEAD", "refs", "objects"):
        (plain / name).write_text(f"no folder: {name}\n", encoding="utf-8")
    (plain / "index").write_text("an index's bytes\n", encoding="utf-8")
    member = _born(hub / "repos" / "app", _branch(hub))
    target = member / ".git" / "index"
    target.unlink()
    os.symlink(plain / "index", target)
    code, out, err = _split(hub, tmp_path)
    assert code == 1, (out, err)
    assert "internal error" not in out + err, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    assert "lies in the repository" not in data["error"], data
    assert data["error"] == (
        f"repos split: the first commit's place {plain / 'index'} lies in"
        " the hub outside the member's git directory: give the member a"
        " repository of its own, or name another member"
    ), data
    assert b"repos/app/" not in _exclude_lines(hub), "an exclude line"
