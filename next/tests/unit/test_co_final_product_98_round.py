"""ORCH-777's round (co-final-product-98): a member folder whose ``.git``
directory is not a repository is read as a member repository, and git —
asked with that folder as its working directory and nothing that holds it
there — answers for the repository around it: at a hub, the hub's own.
Measured on the base: ``vsdd init --hub --member`` wrote a ``[[repo]]``
entry whose url was the hub's remote, ``repos scan`` listed the folder
with that url, the members' list called it ``present``, ``site`` answered
a Site for it, and ``hub_heads`` read the hub's own head for the member.

The fix holds the door's test, the url's reads and the hub's readers to
the member's own folder (``GIT_CEILING_DIRECTORIES`` naming the root, the
one helper gates/repos.py's ORCH-767 round uses, through ``gitrun.git``'s
``env``),
and 'a checkout' is what git so held reads as a repository: the door of
``init --hub`` refuses the folder, the scan does not list it, and the
hub's site and members' list answer ``not_a_repository``. The bound: for
every member that is a repository, every answer stands leaf for leaf — and
a member whose ``.git`` is a file, a linked worktree or a
``--separate-git-dir`` clone, is a checkout too: the hold reads the work
tree git names, not the git dir (co-final-product-98-C1-1)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.unit.hub_project import IDENTITY, make_hub
from tests.unit.hub_run_project import (  # noqa: F401  (git_identity: autouse)
    git_identity,
    vsdd,
)


def _git(root: Path, *args: str) -> str:
    done = subprocess.run(
        [IDENTITY[0], *IDENTITY[1], *args],
        cwd=str(root), check=True, capture_output=True, text=True,
    )
    return done.stdout.strip()


def _hub_with_remote(tmp_path: Path) -> tuple[Path, str]:
    """The hub project: a repository whose ``origin`` is a bare seed — the
    repository around the member, whose url must never answer for it."""
    seed = tmp_path / "outer.git"
    seed.mkdir()
    _git(seed, "init", "-q", "--bare", "-b", "main")
    hub = tmp_path / "hub"
    hub.mkdir()
    _git(hub, "init", "-q", "-b", "main")
    _git(hub, "remote", "add", "origin", str(seed))
    (hub / "README.md").write_text("# hub\n", encoding="utf-8")
    _git(hub, "add", "-A")
    _git(hub, "commit", "-qm", "hub")
    return hub, str(seed)


def _real_member(tmp_path: Path, hub: Path, name: str = "member") -> tuple[Path, str]:
    """One real member repository of its own, with its own remote."""
    seed = tmp_path / f"seed-{name}.git"
    seed.mkdir()
    _git(seed, "init", "-q", "--bare", "-b", "main")
    member = hub / name
    _git(hub, "clone", "-q", str(seed), name)
    _git(member, "commit", "-q", "--allow-empty", "-m", "seed")
    return member, str(seed)


def _empty_git(hub: Path, name: str = "member") -> Path:
    """The folder the finding is about: a ``.git`` directory that is no
    repository — an empty one (an init killed between its folder and its
    HEAD leaves exactly this)."""
    member = hub / name
    member.mkdir(parents=True, exist_ok=True)
    (member / ".git").mkdir()
    return member


# ------------------------------------------------- the door of init --hub ---


def test_init_refuses_a_member_git_folder_that_is_no_repository(tmp_path):
    """``vsdd init --hub --member`` for a folder with an empty ``.git``
    inside a repository that has a remote: refused, the refusal naming what
    a person does, and no ``[[repo]]`` entry is written whose url is the
    outer repository's."""
    hub, seed_url = _hub_with_remote(tmp_path)
    _empty_git(hub)
    code, out, err = vsdd(hub, "init", "--hub", "--member=member", tmp=tmp_path)
    assert code != 0, out
    answer = out + err
    assert "is not a git repository" in answer
    assert "git init" in answer  # the line names what a person does
    assert seed_url not in answer  # the outer repository's url is not written
    assert not (hub / ".factory" / "factory.toml").exists()  # nothing mounted


def test_the_member_url_reads_are_held_when_the_git_folder_stops_reading(
    tmp_path, monkeypatch
):
    """A member that reads as a repository at the door and stops reading as
    one before the url's reads: every read of ``_member_url`` is held to
    the member's own folder, so git answers nothing and the command refuses
    — the repository around the folder (the hub's own) never answers, and
    its url is never written (ORCH-777). The stand-in acts directly after
    the named call, as ORCH-767's landed test does; nothing sleeps."""
    from vsdd.state import gitrun

    hub, hub_url = _hub_with_remote(tmp_path)
    member, _seed = _real_member(tmp_path, hub)
    real = gitrun.git

    def git(cwd, *args, **kwargs):
        try:
            return real(cwd, *args, **kwargs)
        finally:
            if str(Path(cwd)) == str(member) and args[:2] == (
                "rev-parse",
                "--show-cdup",
            ):
                # the door's held read done: the folder's repository is gone
                shutil.rmtree(member / ".git")
                (member / ".git").mkdir()

    monkeypatch.setattr(gitrun, "git", git)
    code, out, err = vsdd(hub, "init", "--hub", "--member=member", tmp=tmp_path)
    assert code != 0, out
    answer = out + err
    assert "has no remote" in answer  # held, git answers nothing to read
    assert hub_url not in answer  # the hub's own url never answers for it
    assert not (hub / ".factory" / "factory.toml").exists()


# ------------------------------------------------------------- repos scan ---


def test_scan_lists_only_the_folders_git_reads_as_repositories(tmp_path):
    """``vsdd repos scan``: a folder whose ``.git`` directory is no
    repository is not listed, though it stands in the walk — and a real
    repository beside it is listed with its own url (the bound)."""
    hub, hub_url = _hub_with_remote(tmp_path)
    _empty_git(hub)
    real, real_seed = _real_member(tmp_path, hub, name="realstuff")
    code, out, err = vsdd(hub, "repos", "scan", tmp=tmp_path)
    assert code == 0, (out, err)
    reply = json.loads(out)
    listed = {row["name"]: row for row in reply["repos"]}
    assert "member" not in listed  # the empty .git folder is not listed
    assert "realstuff" in listed  # the bound: a real repository stands
    assert listed["realstuff"]["url"] == real_seed
    assert hub_url not in json.dumps(reply)  # the outer url answers nowhere


# -------------------------------------------- the hub's site and members' ---


def test_the_hubs_answers_for_a_member_that_lost_its_repository(tmp_path):
    """At a mounted hub, a member entry whose folder holds an empty ``.git``
    is ``not_a_repository`` in the members' list, the site refuses it — no
    later git call is made at that folder, so none is answered by — or made
    in — the hub's own repository — and a member that still is a repository
    answers as before (the bound, leaf for leaf)."""
    import vsdd.state.hub as SH
    from vsdd.hub import HubError

    hub = make_hub(tmp_path)
    head_before = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=str(hub), capture_output=True, text=True
    ).stdout.strip()
    member = hub / "repos" / "api"
    shutil.rmtree(member / ".git")
    (member / ".git").mkdir()  # the empty .git folder

    config = _config_of(hub)
    rows = {row["name"]: row["state"] for row in SH.members(hub, config)}
    assert rows["api"] == "not_a_repository"
    assert rows["web"] == "present"  # the bound: the real member stands
    with pytest.raises(HubError) as raised:
        SH.site(hub, "api")
    assert raised.value.code == "not_a_repository"
    site = SH.site(hub, "web")  # the bound: the real member's site stands
    assert Path(site.git) == hub / "repos" / "web é"
    with pytest.raises(HubError) as heads:
        SH.hub_heads(hub, config)  # no head read in the hub's own repository
    assert "api" in str(heads.value)
    head_after = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=str(hub), capture_output=True, text=True
    ).stdout.strip()
    assert head_after == head_before  # nothing written into the hub's repository


def test_the_bound_a_git_file_is_a_checkout(tmp_path):
    """The bound, extended to a ``.git`` that is a file: a member that is a
    linked worktree and a member that is a ``--separate-git-dir`` clone are
    checkouts — the members' list answers ``present`` for both and the site
    answers each member's own folder (co-final-product-98-C1-1). The work
    tree git names is the folder; the git dir is not ``<folder>/.git``."""
    import vsdd.state.hub as SH

    hub = make_hub(tmp_path)
    # api: the clone moves aside and the member becomes one of its
    # worktrees — its ``.git`` is a file naming the holder's worktree dir
    api = hub / "repos" / "api"
    holder = tmp_path / "elsewhere" / "api-holder"
    holder.parent.mkdir(parents=True, exist_ok=True)
    api.rename(holder)
    _git(holder, "worktree", "add", "-q", "-b", "side", str(api))
    # web: re-cloned with its git dir held elsewhere — again a ``.git`` file
    web = hub / "repos" / "web é"
    url = _git(web, "remote", "get-url", "origin")
    shutil.rmtree(web)
    subprocess.run(
        ["git", *IDENTITY[1], "clone", "-q", "--separate-git-dir",
         str(tmp_path / "elsewhere" / "web-git"), url, str(web)],
        check=True, capture_output=True, text=True,
    )

    config = _config_of(hub)
    rows = {row["name"]: row["state"] for row in SH.members(hub, config)}
    assert rows["api"] == "present"
    assert rows["web"] == "present"
    site = SH.site(hub, "api")
    assert Path(site.git) == api
    site = SH.site(hub, "web")
    assert Path(site.git) == web


def test_a_root_whose_path_holds_a_colon(tmp_path):
    """At a root whose path holds ``:`` the ceiling's list is in pieces and
    git's search climbs — a member ``.git`` that is no repository is then
    answered by the hub's own repository. Held by the comparison, it is
    refused all the same (co-final-product-98-C1-1): ``member_is_repository``
    answers False, ``vsdd init --hub --member`` refuses and writes no entry,
    and the members' list answers ``not_a_repository``."""
    import vsdd.state.hub as SH

    # the mounted world: every member a real repository, so the mount stands
    # where the plain member's answers are the bound's
    hub = make_hub(tmp_path / "x:y")
    config = _config_of(hub)
    member = hub / "repos" / "api"
    shutil.rmtree(member / ".git")
    (member / ".git").mkdir()
    assert not SH.member_is_repository(hub, member)
    rows = {row["name"]: row["state"] for row in SH.members(hub, config)}
    assert rows["api"] == "not_a_repository"
    assert rows["web"] == "present"

    # the unmounted door: a hub with a remote, a member that holds only an
    # empty ``.git`` — the hub's remote's url must never be written for it
    seed = tmp_path / "p:q" / "seed.git"
    seed.mkdir(parents=True)
    _git(seed, "init", "-q", "--bare", "-b", "main")
    other = tmp_path / "p:q" / "hub"
    other.mkdir(parents=True)
    _git(other, "init", "-q", "-b", "main")
    _git(other, "remote", "add", "origin", str(seed))
    (other / "README.md").write_text("# hub\n", encoding="utf-8")
    _git(other, "add", "-A")
    _git(other, "commit", "-qm", "hub")
    (other / "member" / ".git").mkdir(parents=True)
    assert not SH.member_is_repository(other, other / "member")
    code, out, err = vsdd(other, "init", "--hub", "--member=member", tmp=tmp_path)
    assert code != 0, out
    answer = out + err
    assert "is not a git repository" in answer
    assert "git init" in answer  # the line names what a person does
    assert str(seed) not in answer  # the hub's own remote answers nowhere
    assert not (other / ".factory" / "factory.toml").exists()  # no entry


def _config_of(hub: Path):
    import vsdd.config as config_mod

    return config_mod.load(Path(hub) / ".factory" / "factory.toml")


# ------------------------------------- the reader's second pass (r2) ---------


@pytest.mark.parametrize("suffix", [" ", "\t", "\n"])
def test_a_member_folder_named_with_a_trailing_blank_tab_or_line_feed(
    tmp_path, suffix
):
    """A member whose folder name ends in a blank, a tab or a line feed is
    the base's member, leaf for leaf (co-final-product-98-C2-1): the reader
    compares git's answer as git gives it — ``gitrun.git`` already takes the
    one trailing newline — so the folder's own name survives the comparison.
    The members' list answers ``present``, the site answers the member's own
    folder, and ``hub_heads`` reads the member's own head. Measured on the
    mark (90a441e4) before the fix: the ``.strip()`` after the git call cut
    the folder's name out of git's answer and the members' list answered
    ``not_a_repository``; ``vsdd status`` then sent the person to move a
    working checkout aside."""
    import vsdd.state.hub as SH

    hub = make_hub(tmp_path)
    config = _config_of(hub)
    heads_before = SH.hub_heads(hub, config)

    renamed = hub / "repos" / f"api{suffix}"
    (hub / "repos" / "api").rename(renamed)
    path = hub / ".factory" / "factory.toml"
    text = path.read_text(encoding="utf-8")
    escaped = {" ": " ", "\t": "\\t", "\n": "\\n"}[suffix]
    needle = 'path = "repos/api"'
    assert needle in text
    path.write_text(
        text.replace(needle, f'path = "repos/api{escaped}"'), encoding="utf-8"
    )
    config = _config_of(hub)  # the entry reads the renamed folder now

    rows = {row["name"]: row["state"] for row in SH.members(hub, config)}
    assert rows["api"] == "present"
    assert rows["web"] == "present"  # the bound: the real member stands
    site = SH.site(hub, "api")
    assert Path(site.git) == renamed
    assert SH.hub_heads(hub, config) == heads_before  # the member's own head


def test_scan_lists_a_clone_whose_name_ends_in_a_blank(tmp_path):
    """``vsdd repos scan`` from a folder that holds a clone at ``'svc '`` —
    the folder's name ending in a blank — lists it (co-final-product-98-C2-1):
    git's ``--show-toplevel`` answer ends in the folder's own name, and read
    as given it is the folder. Measured on the mark before the fix: the scan
    listed nothing for the clone."""
    place = tmp_path / "walk"
    place.mkdir()
    seed = tmp_path / "seed-svc.git"
    seed.mkdir()
    _git(seed, "init", "-q", "--bare", "-b", "main")
    _git(place, "clone", "-q", str(seed), "svc ")
    code, out, err = vsdd(place, "repos", "scan", tmp=tmp_path)
    assert code == 0, (out, err)
    listed = {row["path"]: row for row in json.loads(out)["repos"]}
    assert "svc " in listed  # the folder's own name, read as given
    # the name is no member name (a blank ends it), so the row carries the
    # empty name and, the url read through the name, the empty url — the
    # base's leaves for a folder of its own
    assert listed["svc "]["name"] == ""
    assert listed["svc "]["url"] == ""


def test_a_git_directory_that_is_its_own_work_tree_is_no_checkout(tmp_path):
    """A member's folder replaced by a git directory that is its own work
    tree — ``HEAD``, ``config``, ``objects`` and ``refs`` stand in the
    member's folder and no ``.git`` entry does; ``core.bare`` false and
    ``core.worktree`` naming the folder — is no checkout (ORCH-989): the
    members' list answers ``not_a_repository`` and the site refuses it, as
    the base answered for want of the entry. Measured on the mark before the
    fix: git, held to the folder, named the folder the top of its own work
    tree and the members' list answered ``present``."""
    import vsdd.state.hub as SH
    from vsdd.hub import HubError

    hub = make_hub(tmp_path)
    api = hub / "repos" / "api"
    url = _git(api, "remote", "get-url", "origin")
    shutil.rmtree(api)
    subprocess.run(
        ["git", "clone", "-q", "--bare", url, str(api)],
        check=True, capture_output=True, text=True,
    )
    _git(api, "config", "core.bare", "false")
    _git(api, "config", "core.worktree", str(api))
    assert not (api / ".git").exists()

    config = _config_of(hub)
    rows = {row["name"]: row["state"] for row in SH.members(hub, config)}
    assert rows["api"] == "not_a_repository"
    assert rows["web"] == "present"  # the bound: the real member stands
    with pytest.raises(HubError) as raised:
        SH.site(hub, "api")
    assert raised.value.code == "not_a_repository"


# ------------------------------------------- the reader's second pass (r2-2) --


def _character_class_cases():
    """Every member-folder name of the differential: each ASCII control
    character but NUL (0x01–0x1f and DEL), a blank, a no-break space, U+0085
    and U+2028 — each placed at the name's end, at its start and inside it
    (co-final-product-98-r2-C1-1)."""
    chars = [chr(n) for n in range(1, 32)] + [chr(0x7F), " ", "\u00a0", "\u0085", "\u2028"]


    for char in chars:
        for position, spell in (
            ("end", f"api{char}"),
            ("start", f"{char}api"),
            ("inside", f"a{char}b"),
        ):
            yield char, position, spell


def _raw_toplevel(directory: Path) -> bytes:
    """What git answers for the folder's work tree as raw bytes: the
    differential's oracle, read of the test's own — ``text=False``, so no
    new-line translation touches what git printed."""
    done = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        cwd=str(directory), capture_output=True,
    )
    raw = done.stdout
    return raw[:-1] if raw.endswith(b"\n") else raw


def test_a_differential_over_member_folder_names_of_every_character_class(tmp_path):
    """A differential over member folder names made from each character
    class — every ASCII control character but NUL, a blank, a no-break
    space, U+0085 and U+2028, each at the name's end, at its start and
    inside it, the ``[[repo]]`` path written with TOML escapes
    (co-final-product-98-r2-C1-1). The members' list answers ``present``,
    and the site answers the member's own folder, exactly when git's raw
    ``rev-parse --show-toplevel`` bytes less one line feed equal the
    folder's bytes; the scan lists a clone of that name. Measured on the
    round's mark before the fix: gitrun.git's ``text=True`` turned every
    carriage return of git's answer into a line feed, so a name holding one
    was compared with a path that has none and answered
    ``not_a_repository`` — a working checkout the base read as present."""
    import vsdd.state.hub as SH

    for index, (char, position, spell) in enumerate(_character_class_cases()):
        root = tmp_path / f"case-{index:03d}-{position}"
        hub = make_hub(root)
        renamed = hub / "repos" / spell
        (hub / "repos" / "api").rename(renamed)
        config_path = hub / ".factory" / "factory.toml"
        text = config_path.read_text(encoding="utf-8")
        needle = 'path = "repos/api"'
        assert needle in text
        escaped = spell.replace(char, f"\\u{ord(char):04x}")
        config_path.write_text(
            text.replace(needle, f'path = "repos/{escaped}"'), encoding="utf-8"
        )
        config = _config_of(hub)  # the entry reads the renamed folder now

        # the oracle: the folder is a member checkout exactly when git's raw
        # answer, its one trailing line feed taken off, is the folder itself
        expected = _raw_toplevel(renamed) == os.fsencode(renamed)
        rows = {row["name"]: row["state"] for row in SH.members(hub, config)}
        assert (rows["api"] == "present") == expected, (
            position, hex(ord(char)), rows["api"]
        )
        assert rows["web"] == "present"  # the bound: the real member stands
        if expected:
            site = SH.site(hub, "api")
            assert Path(site.git) == renamed.resolve()

        # the scan, from a folder that holds a clone of that name, lists it
        place = root / "walk"
        place.mkdir()
        seed = root / "seed-svc.git"
        seed.mkdir()
        _git(seed, "init", "-q", "--bare", "-b", "main")
        _git(place, "clone", "-q", str(seed), spell)
        code, out, err = vsdd(place, "repos", "scan", tmp=root)
        assert code == 0, (out, err)
        listed = {row["path"] for row in json.loads(out)["repos"]}
        assert spell in listed, (position, hex(ord(char)), sorted(listed))


def test_the_reader_answers_a_member_reached_through_links(tmp_path):
    """The reader's public contract, asked directly through links: a hub
    reached through a link beside it, its member reached through a link
    inside the hub, both answer True (co-final-product-98-r2-C1-2). Every
    caller but the reader itself hands a resolved folder —
    ``vsdd/hub.py``'s ``member_dir`` resolves, and the scan never follows a
    link — so only this direct call reaches the contract; git names its
    work tree by the physical path, and the reader answers the folder the
    caller names, not the folder a resolve would name."""
    import vsdd.state.hub as SH

    hub = make_hub(tmp_path)
    link_to_hub = tmp_path / "hub-link"
    link_to_hub.symlink_to(hub, target_is_directory=True)
    link_to_member = hub / "api-link"
    link_to_member.symlink_to(hub / "repos" / "api", target_is_directory=True)
    assert SH.member_is_repository(link_to_hub, link_to_hub / "repos" / "api")
    assert SH.member_is_repository(hub, link_to_member)


# ---------------------------------------------------------------- the bound ---


def test_the_bound_a_real_members_answers_stand(tmp_path):
    """The bound of the round: for every hub world in which each member is
    a repository, every answer is the base's — init mounts, the members'
    list answers ``present`` with the members' own urls, the scan lists
    each member with its own remote's url, and the site answers."""
    import vsdd.state.hub as SH

    hub = make_hub(tmp_path)
    config = _config_of(hub)
    rows = {row["name"]: row for row in SH.members(hub, config)}
    assert rows["api"]["state"] == "present"
    assert rows["web"]["state"] == "present"
    assert rows["api"]["url"].endswith("seed-api.git")
    assert rows["web"]["url"].endswith("seed-web.git")
    site = SH.site(hub, "api")
    assert Path(site.git) == hub / "repos" / "api"
    code, out, err = vsdd(hub, "repos", "scan", tmp=tmp_path)
    assert code == 0, (out, err)
    # the second member's directory is ``repos/web é``, whose basename is
    # no member name: its row carries the empty name and, the reader read
    # through the name, the empty url — the base's leaf, kept
    listed = {row["path"]: row["url"] for row in json.loads(out)["repos"]}
    assert listed["repos/api"].endswith("seed-api.git")
    assert listed["repos/web é"] == ""