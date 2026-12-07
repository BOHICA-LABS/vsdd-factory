"""The sync and a symbolic link standing in a state file's place (ORCH-936),
through the real sync on a real pair of clones of one bare repository.

The way out: a changed state file that is a symbolic link is refused before
anything of it is staged — the road of a record that does not parse, so its
committable neighbours are committed and the link is not — and the refusal
names the file and a remedy that fits the status's 200-character line. The
push judge holds back a link an earlier whole flush committed
(``vsdd status --fix``, the compaction flush, the survey's flushes): the
span ``built_on..head`` may introduce no entry whose new mode is ``120000``,
so no machine's absolute path ever reaches the remote. The way in: an
arriving entry whose mode is ``120000`` is not taken into the state
directory, however this clone's own file at that path stands, and the judge
of the arriving tree fails closed. Every world of a regular record answers
as the base's: the landed sync files re-run beside these.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from tests.unit._team_sync import IDENTITY_EMAIL, IDENTITY_NAME, pair
from tests.unit.test_team_claims_take import _mounted
from vsdd.state import status_team
from vsdd.state.commits import flush as commits_flush
from vsdd.state.decisions import decision_open
from vsdd.state.digests import spec_digest
from vsdd.state.gitrun import GitError
from vsdd.state.store import read_record
from vsdd.state.sync import sync as run_sync

REL = "cycles/_standing/decisions/spec.json"
BRIEF = "cycles/_standing/decisions/brief.json"
BRANCH = "factory-artifacts"

#: A decision path of at least seventy characters (finding
#: co-final-product-118-C2-1): long enough that the status's 200-character
#: cut would eat a remedy that stood after the path.
LONG_CYCLE = "auth-sso-login-rework-phase-two-long-cycles-five"
LONG_REL = f"cycles/{LONG_CYCLE}/decisions/spec.json"


def _boot(tmp_path: Path):
    """The pair with clone B joined, and the standing decision `spec`
    published by A and taken by B as a regular file (100644 on the remote)."""
    ns = pair(tmp_path)
    _mounted(ns.clone)
    assert run_sync(ns.origin, "sync", budget=None)["ok"]
    run_sync(ns.clone, "join", budget=None)
    assert run_sync(ns.clone, "sync", budget=None)["ok"]
    digest, files = spec_digest(ns.origin)
    decision_open(ns.origin, cycle="_standing", kind="spec", packet="# Spec\n",
                  digest=digest, files=files)
    assert run_sync(ns.origin, "sync", budget=None)["ok"]
    assert run_sync(ns.clone, "sync", budget=None)["ok"]
    return ns


def _remote_entry(bare: Path, rel: str = REL) -> list[str]:
    out = subprocess.run(
        ["git", "ls-tree", BRANCH, "--", rel],
        cwd=str(bare), capture_output=True, text=True, check=True,
    ).stdout.split()
    return out[:2]


def _head_entry_mode(work: Path, rel: str = REL) -> str:
    """The mode ``HEAD`` of the state mount ``work`` holds for ``rel``."""
    out = subprocess.run(
        ["git", "ls-tree", "HEAD", "--", rel],
        cwd=str(work), capture_output=True, text=True, check=True,
    ).stdout.split()
    return out[0] if out else ""


def _blob(bare: Path, rel: str = REL) -> str:
    return subprocess.run(
        ["git", "show", f"{BRANCH}:{rel}"],
        cwd=str(bare), capture_output=True, text=True, check=True,
    ).stdout


def _in_place_of(root, rel: str, target: str) -> None:
    path = Path(root) / ".factory" / rel
    path.unlink()
    os.symlink(target, str(path))


def _git(work: Path, *args: str) -> None:
    done = subprocess.run(["git", "-C", str(work), *args],
                          capture_output=True, text=True)
    if done.returncode != 0:
        raise RuntimeError(
            f"git -C {work} {' '.join(args)} failed: "
            f"{done.stderr.strip()} / {done.stdout.strip()}"
        )


def _push_remote_link(tmp_path: Path, bare: Path, rel: str, target: str) -> None:
    """The link put on the remote without a sync: a scratch clone of the
    bare holds the state branch, the record's place taken by a link, pushed
    back — the publishing clone's own answer is out of this world's. The
    state branch's tree root holds ``.factory/``."""
    work = Path(tmp_path) / "publisher"
    done = subprocess.run(
        ["git", "clone", "--no-hardlinks", "--branch", BRANCH, str(bare), str(work)],
        capture_output=True, text=True,
    )
    if done.returncode != 0:
        raise RuntimeError(f"clone failed: {done.stderr.strip()}")
    _git(work, "config", "user.name", IDENTITY_NAME)
    _git(work, "config", "user.email", IDENTITY_EMAIL)
    # the clone's tree root is the state directory's content, so `rel`
    # names it straight; the link replaces the record in the tree.
    place = work / rel
    place.unlink()
    os.symlink(target, str(place))
    _git(work, "add", rel)
    _git(work, "commit", "-m", "a link in the record's place")
    _git(work, "push", "origin", f"HEAD:{BRANCH}")


def test_out_link_loop_is_refused_and_named(tmp_path):
    """The record's place holds a link to itself: the publishing sync is
    refused naming the file, nothing is committed, the remote keeps the
    regular blob, and the remedy's restore-then-sync returns the pair to
    `synced`. The refusal and its remedy survive the status's 200-character
    cut, because they were written inside it."""
    ns = _boot(tmp_path)
    _in_place_of(ns.origin, REL, str(Path(ns.origin) / ".factory" / REL))
    answer = run_sync(ns.origin, "sync", budget=None)
    assert answer["ok"] is False
    assert answer["state"] == "refused"
    assert len(answer["error"]) <= 200
    assert REL in answer["error"]
    assert "symbolic link" in answer["error"]
    assert "Remove it; if a record stood there, restore it from git" in answer["error"]
    assert _remote_entry(ns.bare) == ["100644", "blob"]
    # the machine's absolute path never reached the remote: the blob is JSON
    import json

    assert json.loads(_blob(ns.bare))["id"] == "spec"
    # the status reads the same refusal off the clone record, uncut: the
    # problem and the fix keep the remedy words both (part 3 of the check)
    section = status_team.collect(Path(ns.origin), {})["sync"]
    assert section["error"] == answer["error"]
    assert "Remove it; if a record stood there, restore it from git" in section["error"]
    # the remedy: remove the link, restore the record from git, sync again
    restored = subprocess.run(
        ["git", "-C", str(Path(ns.origin) / ".factory"), "show", f"HEAD:{REL}"],
        capture_output=True, text=True, check=True,
    ).stdout
    place = Path(ns.origin) / ".factory" / REL
    assert place.is_symlink() is True
    place.unlink()
    place.write_text(restored, encoding="utf-8")
    again = run_sync(ns.origin, "sync", budget=None)
    assert again["ok"] is True and again["state"] == "synced"
    assert _remote_entry(ns.bare) == ["100644", "blob"]
    assert run_sync(ns.clone, "sync", budget=None)["ok"] is True
    record = read_record(Path(ns.clone) / ".factory" / REL)
    assert isinstance(record, dict) and record.get("id") == "spec"


def test_out_dangling_link_is_refused(tmp_path):
    """A link to nothing standing in the record's place is refused the same
    way; on the base it was published as mode 120000."""
    ns = _boot(tmp_path)
    _in_place_of(ns.origin, REL, "gone.json")
    answer = run_sync(ns.origin, "sync", budget=None)
    assert answer["state"] == "refused" and answer["ok"] is False
    assert len(answer["error"]) <= 200
    assert REL in answer["error"] and "symbolic link" in answer["error"]
    assert _remote_entry(ns.bare) == ["100644", "blob"]


def test_out_link_whose_target_parses_is_refused(tmp_path):
    """A link to a readable record reads through on the base and is
    published with the other record's id; under the rule the link is
    refused like any link, on the entry itself."""
    ns = _boot(tmp_path)
    other = "cycles/_standing/decisions/alpha.json"
    (Path(ns.origin) / ".factory" / other).write_text(
        (Path(ns.origin) / ".factory" / REL).read_text(encoding="utf-8").replace(
            '"id": "spec"', '"id": "alpha"'),
        encoding="utf-8",
    )
    _in_place_of(ns.origin, REL, "alpha.json")
    answer = run_sync(ns.origin, "sync", budget=None)
    assert answer["state"] == "refused" and answer["ok"] is False
    assert REL in answer["error"]
    assert _remote_entry(ns.bare) == ["100644", "blob"]


def test_out_neighbours_are_committed_beside_a_link(tmp_path):
    """The road of a record that does not parse: a new regular decision
    beside the link is committed by the same sync, locally, and the sync is
    then refused over the link. On the base the brief stayed uncommitted
    for as long as the link stood."""
    ns = _boot(tmp_path)
    digest, files = spec_digest(ns.origin)
    decision_open(ns.origin, cycle="_standing", kind="brief",
                  packet="# Brief\n", digest=digest, files=files)
    _in_place_of(ns.origin, REL, str(Path(ns.origin) / ".factory" / REL))
    answer = run_sync(ns.origin, "sync", budget=None)
    assert answer["ok"] is False and answer["state"] == "refused"
    assert REL in answer["error"]
    # the neighbour was committed locally; the link was not
    assert _head_entry_mode(ns.origin / ".factory", BRIEF) == "100644"
    assert _head_entry_mode(ns.origin / ".factory", REL) == "100644"
    record = read_record(Path(ns.origin) / ".factory" / BRIEF)
    assert isinstance(record, dict) and record.get("id") == "brief"
    assert _remote_entry(ns.bare) == ["100644", "blob"]
    # the remedy frees both: the pair returns to synced, brief included
    restored = subprocess.run(
        ["git", "-C", str(Path(ns.origin) / ".factory"), "show", f"HEAD:{REL}"],
        capture_output=True, text=True, check=True,
    ).stdout
    place = Path(ns.origin) / ".factory" / REL
    place.unlink()
    place.write_text(restored, encoding="utf-8")
    assert run_sync(ns.origin, "sync", budget=None)["state"] == "synced"
    assert _remote_entry(ns.bare) == ["100644", "blob"]
    assert _remote_entry(ns.bare, BRIEF) == ["100644", "blob"]
    assert run_sync(ns.clone, "sync", budget=None)["ok"] is True


def test_push_refuses_a_link_an_earlier_flush_committed(tmp_path):
    """Part 1 of the check, the world through the real pair: an absolute
    link to a sibling record that parses stands in the record's place, and
    `status --fix`'s whole flush commits it (the flush judges only a
    present file's text, and the link's target parses). The next sync
    refuses the push — the span `built_on..head` introduces mode 120000 —
    so the remote never sees the machine's absolute path; the remedy of the
    answer, played, returns the pair to synced."""
    ns = _boot(tmp_path)
    digest, files = spec_digest(ns.origin)
    decision_open(ns.origin, cycle="_standing", kind="brief",
                  packet="# Brief\n", digest=digest, files=files)
    assert run_sync(ns.origin, "sync", budget=None)["ok"] is True
    _in_place_of(
        ns.origin, REL,
        str(Path(ns.origin) / ".factory" / BRIEF),
    )
    done = commits_flush(ns.origin, "status --fix")
    assert done["state"] == "committed"
    assert _head_entry_mode(ns.origin / ".factory", REL) == "120000"
    answer = run_sync(ns.origin, "sync", budget=None)
    assert answer["ok"] is False and answer["state"] == "refused"
    # the whole text fits the status's 200-character cut at the ordinary
    # 36-character decision path: 162 fixed characters + 36 = 198
    # (findings co-final-product-118-C2-1 and co-final-product-118-r2-C1-1)
    assert len(answer["error"]) <= 200
    assert REL in answer["error"]
    assert "push refused" in answer["error"]
    assert "reset --soft" in answer["error"]
    assert _remote_entry(ns.bare) == ["100644", "blob"]
    import json

    assert json.loads(_blob(ns.bare))["id"] == "spec"
    # the answer's remedy, played: restore the record from the remote's
    # copy (HEAD holds the link), take the unpushed commits back, sync
    restored = subprocess.run(
        ["git", "-C", str(Path(ns.origin) / ".factory"),
         "show", f"refs/remotes/shared/{BRANCH}:{REL}"],
        capture_output=True, text=True, check=True,
    ).stdout
    place = Path(ns.origin) / ".factory" / REL
    place.unlink()
    place.write_text(restored, encoding="utf-8")
    _git(ns.origin / ".factory", "reset", "--soft", answer["remote_head"])
    again = run_sync(ns.origin, "sync", budget=None)
    assert again["ok"] is True and again["state"] == "synced"
    assert _remote_entry(ns.bare) == ["100644", "blob"]
    assert json.loads(_blob(ns.bare))["id"] == "spec"
    assert run_sync(ns.clone, "sync", budget=None)["ok"] is True


def test_push_refuses_a_dangling_link_an_earlier_flush_committed(tmp_path):
    """The dangling variant of the same world: `status --fix` commits the
    link to nothing (its absence reads as a deletion's peace), and the push
    judge holds it back the same way."""
    ns = _boot(tmp_path)
    _in_place_of(ns.origin, REL, "gone.json")
    done = commits_flush(ns.origin, "status --fix")
    assert done["state"] == "committed"
    assert _head_entry_mode(ns.origin / ".factory", REL) == "120000"
    answer = run_sync(ns.origin, "sync", budget=None)
    assert answer["ok"] is False and answer["state"] == "refused"
    assert REL in answer["error"] and "reset --soft" in answer["error"]
    assert _remote_entry(ns.bare) == ["100644", "blob"]
    import json

    assert json.loads(_blob(ns.bare))["id"] == "spec"


def test_in_link_for_a_held_record_is_not_taken(tmp_path):
    """The remote's entry for a record this clone holds as a regular file
    becomes a link: the sync is refused naming the path, the clone's file
    stands as it is, and the store's reader keeps answering the record. The
    refusal and its remedy fit the status's line."""
    ns = _boot(tmp_path)
    _push_remote_link(tmp_path, ns.bare, REL, "theirs.json")
    assert _remote_entry(ns.bare) == ["120000", "blob"]
    answer = run_sync(ns.clone, "sync", budget=None)
    assert answer["ok"] is False and answer["state"] == "refused"
    assert len(answer["error"]) <= 200
    assert REL in answer["error"] and "symbolic link" in answer["error"]
    assert "nothing taken" in answer["error"]
    place = Path(ns.clone) / ".factory" / REL
    assert place.is_symlink() is False and place.is_file() is True
    record = read_record(place)
    assert isinstance(record, dict) and record.get("id") == "spec"
    section = status_team.collect(ns.clone, {})["sync"]
    assert section["error"] == answer["error"]
    assert "Put the record back in its place on the state branch" in section["error"]


def test_in_link_for_a_record_this_clone_does_not_hold(tmp_path):
    """An arriving link where the clone holds no file is not taken either:
    nothing of the arriving link is written into the state directory. The
    record travels to the remote while B sits still, then the remote's copy
    becomes a link before B ever took the record."""
    ns = _boot(tmp_path)
    other = "cycles/_standing/decisions/brief.json"
    digest, files = spec_digest(ns.origin)
    decision_open(ns.origin, cycle="_standing", kind="brief",
                  packet="# Brief\n", digest=digest, files=files)
    assert run_sync(ns.origin, "sync", budget=None)["ok"] is True
    _push_remote_link(tmp_path, ns.bare, other, "ghost.json")
    answer = run_sync(ns.clone, "sync", budget=None)
    assert answer["ok"] is False and answer["state"] == "refused"
    assert len(answer["error"]) <= 200
    assert other in answer["error"] and "symbolic link" in answer["error"]
    assert (Path(ns.clone) / ".factory" / other).exists() is False


def test_in_link_where_this_clones_head_holds_one(tmp_path):
    """Finding co-final-product-118-C1-1: an arriving link is not taken
    even where this clone's head already holds a link at that path — the
    exclusion of a held link would let a second link ride in over the
    first. The clone's own file stands as it is."""
    ns = _boot(tmp_path)
    _in_place_of(ns.clone, REL, "kept-local.json")
    done = commits_flush(ns.clone, "status --fix")
    assert done["state"] == "committed"
    assert _head_entry_mode(ns.clone / ".factory", REL) == "120000"
    _push_remote_link(tmp_path, ns.bare, REL, "theirs.json")
    answer = run_sync(ns.clone, "sync", budget=None)
    assert answer["ok"] is False and answer["state"] == "refused"
    assert REL in answer["error"] and "nothing taken" in answer["error"]
    place = Path(ns.clone) / ".factory" / REL
    assert place.is_symlink() is True
    assert _remote_entry(ns.bare) == ["120000", "blob"]


def test_arriving_judge_fails_closed_when_git_fails(tmp_path):
    """Finding co-final-product-118-C1-1: when the one git call that reads
    the arriving tree fails, the arrival is refused with the git error and
    nothing of it is taken — the judge no longer answers an empty reading
    and waves the arrival through."""
    ns = _boot(tmp_path)
    _push_remote_link(tmp_path, ns.bare, REL, "theirs.json")
    assert _remote_entry(ns.bare) == ["120000", "blob"]

    import vsdd.state.sync as sync_module

    real_git = sync_module.git

    def flaky(root, *args, **kwargs):
        if args[:4] == ("diff-tree", "-r", "--no-renames", "-z"):
            raise GitError("diff-tree broke", 128, "boom")
        return real_git(root, *args, **kwargs)

    monkeypatch = pytest.MonkeyPatch()
    try:
        monkeypatch.setattr(sync_module, "git", flaky)
        answer = run_sync(ns.clone, "sync", budget=None)
    finally:
        monkeypatch.undo()
    assert answer["ok"] is False and answer["state"] == "refused"
    assert "diff-tree broke" in answer["error"]
    assert "nothing of the arrival was taken" in answer["error"]
    place = Path(ns.clone) / ".factory" / REL
    record = read_record(place)
    assert isinstance(record, dict) and record.get("id") == "spec"


def test_regular_record_still_publishes(tmp_path):
    """The bound: a regular record — sound or damaged — answers as the
    base's; here a second decision travels the whole pair unchanged."""
    ns = _boot(tmp_path)
    digest, files = spec_digest(ns.origin)
    decision_open(ns.origin, cycle="_standing", kind="brief",
                  packet="# Brief\n", digest=digest, files=files)
    assert run_sync(ns.origin, "sync", budget=None)["state"] == "synced"
    assert run_sync(ns.clone, "sync", budget=None)["state"] == "synced"
    assert _remote_entry(ns.bare, BRIEF) == [
        "100644", "blob",
    ]
    record = read_record(Path(ns.clone) / ".factory" / BRIEF)
    assert isinstance(record, dict) and record.get("id") == "brief"


def _publish_long_decision(ns) -> None:
    """A sound decision record at the long path, published to the pair."""
    digest, files = spec_digest(ns.origin)
    decision_open(ns.origin, cycle=LONG_CYCLE, kind="spec",
                  packet="# Spec\n", digest=digest, files=files)
    assert run_sync(ns.origin, "sync", budget=None)["ok"] is True


def _refused_problem(root, answer):
    """The status's one `sync_refused` problem for a refused answer. At a
    long path the record's 200-character cut has bitten into the path, so
    the section's error is the answer's error truncated."""
    section = status_team.collect(Path(root), {})["sync"]
    assert section["error"] == answer["error"][:200]
    problems = status_team.problems(Path(root), {"sync": section})
    problem = next(p for p in problems if p["code"] == "sync_refused")
    return section, problem


def test_out_refusal_keeps_remedy_at_long_path(tmp_path):
    """Finding co-final-product-118-C2-1, way (a): at a path of at least
    seventy characters the out-refusal's reason and whole remedy stand
    inside the status's 200-character cut — the cut shortens only the
    path, which the sync itself printed whole."""
    assert len(LONG_REL) >= 70
    ns = _boot(tmp_path)
    _publish_long_decision(ns)
    _in_place_of(ns.origin, LONG_REL, str(Path(ns.origin) / ".factory" / LONG_REL))
    answer = run_sync(ns.origin, "sync", budget=None)
    assert answer["ok"] is False and answer["state"] == "refused"
    assert LONG_REL in answer["error"]
    assert "a symbolic link" in answer["error"]
    section, problem = _refused_problem(ns.origin, answer)
    assert len(section["error"]) <= 200
    assert problem["fix"].startswith("a symbolic link")
    assert "if a record stood there, restore it from git" in problem["fix"]
    assert "vsdd sync" in problem["fix"]


def test_push_refusal_keeps_remedy_at_long_path(tmp_path):
    """Finding co-final-product-118-C2-1, way (a): the push refusal keeps
    the head to reset to, the removal, the restore and `vsdd sync` inside
    the status's 200-character cut at a path of at least seventy. Finding
    co-final-product-118-r2-C1-2: the twelve characters name the answer's
    built-on head, and the fix, played as worded, returns the pair to
    synced with the record a regular blob on the remote."""
    assert len(LONG_REL) >= 70
    ns = _boot(tmp_path)
    _publish_long_decision(ns)
    _in_place_of(ns.origin, LONG_REL, str(Path(ns.origin) / ".factory" / LONG_REL))
    done = commits_flush(ns.origin, "status --fix")
    assert done["state"] == "committed"
    assert _head_entry_mode(ns.origin / ".factory", LONG_REL) == "120000"
    answer = run_sync(ns.origin, "sync", budget=None)
    assert answer["ok"] is False and answer["state"] == "refused"
    assert LONG_REL in answer["error"]
    assert "push refused" in answer["error"]
    section, problem = _refused_problem(ns.origin, answer)
    assert len(section["error"]) <= 200
    fix = problem["fix"]
    named = re.search(r"reset --soft ([0-9a-f]{12})", fix)
    assert named, fix
    # the twelve characters name the answer's built-on head, not the head
    # the clone sits on: the undo takes the unpushed commits back
    # (finding co-final-product-118-r2-C1-2)
    assert named.group(1) == answer["built_on"][:12]
    assert "remove the link" in fix
    assert "restore the record from git" in fix
    assert "vsdd sync" in fix
    assert _remote_entry(ns.bare, LONG_REL) == ["100644", "blob"]
    # the fix, played as worded: reset --soft to the named head, remove the
    # link, restore the record from git — after the reset HEAD holds it
    # again — then vsdd sync. The pair returns to synced and the remote
    # keeps the record as a regular blob.
    _git(ns.origin / ".factory", "reset", "--soft", named.group(1))
    place = Path(ns.origin) / ".factory" / LONG_REL
    place.unlink()
    restored = subprocess.run(
        ["git", "-C", str(Path(ns.origin) / ".factory"),
         "show", f"HEAD:{LONG_REL}"],
        capture_output=True, text=True, check=True,
    ).stdout
    place.write_text(restored, encoding="utf-8")
    again = run_sync(ns.origin, "sync", budget=None)
    assert again["ok"] is True and again["state"] == "synced"
    assert _remote_entry(ns.bare, LONG_REL) == ["100644", "blob"]
    import json

    assert json.loads(_blob(ns.bare, LONG_REL))["id"] == "spec"
    assert run_sync(ns.clone, "sync", budget=None)["ok"] is True


def test_in_refusal_keeps_remedy_at_long_path(tmp_path):
    """Finding co-final-product-118-C2-1, way (a): the in-refusal's reason
    and whole remedy survive the status's 200-character cut at a path of
    at least seventy; the repair is the state branch's, named in the
    refusal's own words."""
    assert len(LONG_REL) >= 70
    ns = _boot(tmp_path)
    _publish_long_decision(ns)
    _push_remote_link(tmp_path, ns.bare, LONG_REL, "theirs.json")
    assert _remote_entry(ns.bare, LONG_REL) == ["120000", "blob"]
    answer = run_sync(ns.clone, "sync", budget=None)
    assert answer["ok"] is False and answer["state"] == "refused"
    assert LONG_REL in answer["error"]
    section, problem = _refused_problem(ns.clone, answer)
    assert len(section["error"]) <= 200
    assert "nothing taken" in problem["fix"]
    assert "Put the record back in its place on the state branch" in problem["fix"]
    assert "vsdd sync" in problem["fix"]
    place = Path(ns.clone) / ".factory" / LONG_REL
    assert place.exists() is False


def test_push_judge_fails_closed_when_git_fails(tmp_path):
    """Finding co-final-product-118-C2-2: when the push judge's own git
    call fails, the sync answers refused with the judge's words and
    nothing was pushed — the remote's head is unmoved and its entry stays
    a regular blob."""
    ns = _boot(tmp_path)
    _in_place_of(ns.origin, REL, str(Path(ns.origin) / ".factory" / REL))
    done = commits_flush(ns.origin, "status --fix")
    assert done["state"] == "committed"
    assert _head_entry_mode(ns.origin / ".factory", REL) == "120000"
    remote_before = subprocess.run(
        ["git", "rev-parse", BRANCH],
        cwd=str(ns.bare), capture_output=True, text=True, check=True,
    ).stdout.strip()

    import vsdd.state.sync as sync_module

    real_git = sync_module.git

    def failing_span(cwd, *args, **kwargs):
        if args[:2] == ("log", "--raw"):
            raise GitError("log --raw broke", 128, "boom")
        return real_git(cwd, *args, **kwargs)

    patch = pytest.MonkeyPatch()
    try:
        patch.setattr(sync_module, "git", failing_span)
        answer = run_sync(ns.origin, "sync", budget=None)
    finally:
        patch.undo()
    assert answer["ok"] is False and answer["state"] == "refused"
    assert "the commits to push could not be judged" in answer["error"]
    assert "nothing was pushed" in answer["error"]
    remote_after = subprocess.run(
        ["git", "rev-parse", BRANCH],
        cwd=str(ns.bare), capture_output=True, text=True, check=True,
    ).stdout.strip()
    assert remote_after == remote_before
    assert _remote_entry(ns.bare) == ["100644", "blob"]


def test_neighbours_listing_failure_keeps_the_refusal(tmp_path):
    """Finding co-final-product-118-C2-2: the neighbours' listing failing
    after the pre-judge measured its links — the set is answered empty,
    the link refusal stands alone, and nothing of the link (nor of the
    record beside it) is committed."""
    ns = _boot(tmp_path)
    digest, files = spec_digest(ns.origin)
    decision_open(ns.origin, cycle="_standing", kind="brief",
                  packet="# Brief\n", digest=digest, files=files)
    _in_place_of(ns.origin, REL, str(Path(ns.origin) / ".factory" / REL))

    from vsdd.state import artifacts

    real_changed = artifacts.changed_paths

    def failing_neighbours(project, **kwargs):
        caller = sys._getframe(1)
        if caller.f_code.co_name == "_neighbour_paths":
            raise GitError("git status failed", 1, "the stderr")
        return real_changed(project, **kwargs)

    patch = pytest.MonkeyPatch()
    try:
        patch.setattr(artifacts, "changed_paths", failing_neighbours)
        answer = run_sync(ns.origin, "sync", budget=None)
    finally:
        patch.undo()
    assert answer["ok"] is False and answer["state"] == "refused"
    assert REL in answer["error"] and "symbolic link" in answer["error"]
    # nothing of the link was committed: HEAD keeps the regular record's
    # entry, and the brief beside it was not committed either
    assert _head_entry_mode(ns.origin / ".factory", REL) == "100644"
    assert _head_entry_mode(ns.origin / ".factory", BRIEF) == ""
    assert _remote_entry(ns.bare) == ["100644", "blob"]
