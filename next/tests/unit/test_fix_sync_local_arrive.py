"""T-LOCAL at the arrival (round fix-sync-local-arrive, finding
WR-proof-team-1-F1-1): a path under ``local/`` in an arriving commit is
refused (rewrite/spec/tables/sync-checks.toml, T-INCOMING; PT 22 of
rewrite/spec/packaging/proof-team.md).

Every project is built under the test's own temporary directory and its only
remote is a bare repository there. The commit that carries the path is made
by hand in a third clone of the state branch, as a person or another tool
would make it: the product's own flush and push refuse such a path.
"""

from __future__ import annotations

import io
import json
import os
import subprocess
from pathlib import Path

from tests.unit._fresh_repo import F
from tests.unit._team_sync import pair
from vsdd.state.clone import clone_read
from vsdd.state.sync import sync


def _git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()


def _hand(ns, tmp_path: Path) -> Path:
    """A third clone of the state branch, with an identity of its own."""
    hand = tmp_path / "hand"
    if not hand.exists():
        _git(tmp_path, "clone", "-q", "--branch", F, ns.remote, str(hand))
        _git(hand, "config", "user.name", "A Third Person")
        _git(hand, "config", "user.email", "third@example.invalid")
    else:
        _git(hand, "pull", "-q", "--ff-only", "origin", F)
    return hand


def _push_local_path(ns, tmp_path: Path, rel: str, text: str) -> str:
    """The hand commit tracks ``rel`` at the state branch's root (``local/x``
    there is ``.factory/local/x`` on a clone that mounts it)."""
    hand = _hand(ns, tmp_path)
    target = hand / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    _git(hand, "add", "-f", rel)
    _git(hand, "commit", "-q", "-m", "hand: a local path leaves the clone")
    _git(hand, "push", "-q", "origin", f"HEAD:refs/heads/{F}")
    return _git(hand, "rev-parse", "HEAD")


def _repair(ns, tmp_path: Path, rel: str) -> str:
    hand = _hand(ns, tmp_path)
    _git(hand, "rm", "-q", rel)
    _git(hand, "commit", "-q", "-m", "hand: the local path is removed again")
    _git(hand, "push", "-q", "origin", f"HEAD:refs/heads/{F}")
    return _git(hand, "rev-parse", "HEAD")


def _team_of_one(tmp_path: Path):
    ns = pair(tmp_path)
    first = sync(ns.origin, "sync")
    assert first["state"] == "synced", first
    return ns


def test_an_arriving_local_path_is_refused_and_nothing_is_taken(tmp_path):
    """The sync answers ``refused``, names the rule and the path, takes
    nothing of what arrived, leaves the record's ``sync.remote_head`` where
    it was, and answers the same a second time."""
    ns = _team_of_one(tmp_path)
    mount = ns.origin / ".factory"
    head_before = _git(mount, "rev-parse", "HEAD")
    seen_before = clone_read(ns.origin)["sync"]["remote_head"]
    pushed = _push_local_path(ns, tmp_path, "local/x", "one machine's")

    answer = sync(ns.origin, "sync")
    body = json.dumps(answer)
    assert answer["state"] == "refused", answer
    assert "T-LOCAL" in answer["error"], answer
    assert "local/x" in answer["error"], answer
    # the refusal tells the person how to recover (ruling 3 (a))
    assert "Remove the path there with a commit" in answer["error"], body
    # T-INCOMING refuses a record "with the path, the last commit that
    # changed it and that commit's author" — the same way (finding C1-3)
    assert "(last changed in " in answer["error"], body
    assert pushed[:7] in answer["error"], body
    assert "A Third Person" in answer["error"], body
    assert not (mount / "local" / "x").exists(), body
    assert _git(mount, "rev-parse", "HEAD") == head_before, body
    # the remote is as the hand left it
    assert _git(Path(ns.bare), "rev-parse", F) == pushed, body
    record = clone_read(ns.origin)["sync"]
    assert record["state"] == "refused", record
    # the head this clone last took is unmoved: the next sync checks all
    # that arrived
    assert record["remote_head"] == seen_before != pushed, record

    again = sync(ns.origin, "sync")
    assert again["state"] == "refused", again
    assert "local/x" in again["error"], again
    assert not (mount / "local" / "x").exists()


def _push_dated_local_path(ns, tmp_path: Path, rel: str, text: str, when: str, author: str) -> str:
    """The hand commit tracks ``rel``, made by ``author`` at the committer
    date ``when``: two paths pushed seconds apart keep their order whatever
    the machine's clock does between them."""
    hand = _hand(ns, tmp_path)
    _git(hand, "config", "user.name", author)
    _git(hand, "config", "user.email", f"{author.lower().replace(' ', '.')}@example.invalid")
    target = hand / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    _git(hand, "add", "-f", rel)
    env = dict(os.environ)
    env["GIT_AUTHOR_DATE"] = when
    env["GIT_COMMITTER_DATE"] = when
    subprocess.run(
        ["git", "commit", "-q", "-m", f"hand: {rel}"],
        cwd=hand, check=True, capture_output=True, text=True, env=env,
    )
    _git(hand, "push", "-q", "origin", f"HEAD:refs/heads/{F}")
    return _git(hand, "rev-parse", "HEAD")


def test_the_arrival_refusal_names_the_paths_own_last_commit(tmp_path):
    """T-INCOMING refuses a record with 'the path, the last commit that
    changed it and that commit's author', and a path under ``local/``
    arrives 'the same way' — with two ``local/`` paths in the arriving
    tree, the refusal of the first names that path's own last commit and
    its author, never another path's (finding fix-sync-local-arrive-C2-1:
    the whole folder's pathspec named the newest commit under local/)."""
    ns = _team_of_one(tmp_path)
    first = _push_dated_local_path(
        ns, tmp_path, "local/a/b", "one machine's",
        "2020-01-01T00:00:00+00:00", "A Third Person",
    )
    second = _push_dated_local_path(
        ns, tmp_path, "local/clone.json", '{"id": "another-clone"}\n',
        "2020-01-02T00:00:00+00:00", "A Fourth Person",
    )
    assert _git(ns.bare, "log", "-1", "--format=%h %an", F, "--", "local") \
        .partition(" ")[0] != first[:7], "the two hand commits lost their order"

    answer = sync(ns.origin, "sync")
    assert answer["state"] == "refused", answer
    assert "local/a/b" in answer["error"], answer["error"]
    assert first[:7] in answer["error"], answer["error"]
    assert "A Third Person" in answer["error"], answer["error"]
    # the other path's commit and its author stay out of the refusal
    assert second[:7] not in answer["error"], answer["error"]
    assert "A Fourth Person" not in answer["error"], answer["error"]


def test_a_later_commit_that_removes_the_path_lets_the_sync_through(tmp_path):
    """The remedy the refusal names: once a commit on the remote removes the
    path, the tree that arrived is clean and the sync is ``synced`` again."""
    ns = _team_of_one(tmp_path)
    mount = ns.origin / ".factory"
    _push_local_path(ns, tmp_path, "local/x", "one machine's")
    assert sync(ns.origin, "sync")["state"] == "refused"

    repaired = _repair(ns, tmp_path, "local/x")
    answer = sync(ns.origin, "sync")
    assert answer["state"] == "synced", answer
    assert not (mount / "local" / "x").exists()
    assert _git(mount, "merge-base", "--is-ancestor", repaired, "HEAD") == ""


def test_a_diverged_arrival_is_refused_with_nothing_taken(tmp_path):
    """This clone holds a state commit of its own that the remote lacks,
    while the remote got ``local/x`` by hand: the arrival guard judges the
    tree that arrived on a diverged fetch too, and the mount takes nothing
    of it (finding C1-2)."""
    ns = _team_of_one(tmp_path)
    mount = ns.origin / ".factory"
    seen = clone_read(ns.origin)["sync"]["remote_head"]
    own = mount / "notes" / "a.md"
    own.parent.mkdir(parents=True, exist_ok=True)
    own.write_text("this clone's own note\n", encoding="utf-8")
    _git(mount, "add", "notes/a.md")
    _git(mount, "commit", "-q", "-m", "a: this clone's own state commit")
    own_head = _git(mount, "rev-parse", "HEAD")

    _push_local_path(ns, tmp_path, "local/x", "one machine's")

    answer = sync(ns.origin, "sync")
    assert answer["state"] == "refused", answer
    assert "T-LOCAL" in answer["error"], answer
    assert "local/x" in answer["error"], answer
    assert _git(mount, "rev-parse", "HEAD") == own_head, answer
    assert not (mount / "local" / "x").exists(), answer
    tracked = _git(mount, "ls-files")
    assert not [
        name for name in tracked.splitlines() if name == "local" or name.startswith("local/")
    ], tracked
    record = clone_read(ns.origin)["sync"]
    assert record["remote_head"] == seen, record


def test_a_removal_made_in_the_mount_publishes_through_the_sync(tmp_path):
    """A hand commit of ``local/x`` pushed from this very mount is refused
    at the push (T-LOCAL); once a commit in the mount removes the path
    again, the sync publishes the removal itself — ``synced``, ``pushed``
    1 — and the remote's head tracks no ``local/`` path. The fetched head
    is then this mount's own history already (its merge base with the
    mount's head is itself), so the arrival guard does not reject the
    clone's own repair (finding C1-1, cases (i), (ii) and (iii))."""
    ns = _team_of_one(tmp_path)
    mount = ns.origin / ".factory"
    local_file = mount / "local" / "x"
    local_file.parent.mkdir(parents=True, exist_ok=True)
    local_file.write_text("this clone's own data\n", encoding="utf-8")
    _git(mount, "add", "-f", "local/x")
    _git(mount, "commit", "-q", "-m", "hand: this clone's own local path")
    _git(mount, "push", "-q", "shared", f"HEAD:refs/heads/{F}")

    refused = sync(ns.origin, "sync")
    assert refused["state"] == "refused", refused
    assert "T-LOCAL" in refused["error"], refused
    assert "local/x" in refused["error"], refused

    _git(mount, "rm", "-q", "--cached", "local/x")
    _git(mount, "commit", "-q", "-m", "hand: the local path stays in the clone")
    removal = _git(mount, "rev-parse", "HEAD")

    answer = sync(ns.origin, "sync")
    assert answer["state"] == "synced", answer
    assert answer["pushed"] == 1, answer
    tree = _git(Path(ns.bare), "ls-tree", "-r", "--name-only", F)
    assert not [
        name for name in tree.splitlines() if name == "local" or name.startswith("local/")
    ], tree
    assert _git(mount, "rev-parse", "HEAD") == removal, answer


def test_the_join_of_a_new_clone_refuses_until_the_remote_is_clean(tmp_path):
    """Ruling 3 (d), measured: the same statement covers the join. A new
    clone's ``vsdd init`` takes nothing; the join's sync is refused with
    the rule and the path; a repaired remote lets it join."""
    import io

    from vsdd.cli import dispatch

    ns = _team_of_one(tmp_path)
    _push_local_path(ns, tmp_path, "local/x", "one machine's")
    home = tmp_path / "home"
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(ns.clone), "init", "--auto-allow", "off"],
        stdout=out, stderr=err, stdin_tty=True, environ={"HOME": str(home)},
    )
    assert code == 0, err.getvalue()
    assert not (ns.clone / ".factory" / "local" / "x").exists()

    joined = sync(ns.clone, "join")
    assert joined["state"] == "refused", joined
    assert "T-LOCAL" in joined["error"], joined
    assert "local/x" in joined["error"], joined
    assert not (ns.clone / ".factory" / "local" / "x").exists()

    _repair(ns, tmp_path, "local/x")
    answer = sync(ns.clone, "join")
    assert answer["state"] == "synced", answer
    assert not (ns.clone / ".factory" / "local" / "x").exists()


def test_this_clones_own_record_is_not_replaced_by_an_arriving_one(tmp_path):
    """The path that matters most: a ``local/clone.json`` that arrives never
    reaches the mount, and this clone's record stays its own."""
    ns = _team_of_one(tmp_path)
    record = ns.origin / ".factory" / "local" / "clone.json"
    before = record.read_bytes()
    _push_local_path(ns, tmp_path, "local/clone.json", '{"id": "another-clone"}\n')

    answer = sync(ns.origin, "sync")
    assert answer["state"] == "refused", answer
    assert "local/clone.json" in answer["error"], answer
    # the outcome of a refused sync is written to the record by the sync
    # itself; what arrived is not in it
    assert b"another-clone" not in record.read_bytes()
    assert json.loads(record.read_text(encoding="utf-8"))["id"] == json.loads(before)["id"]


def test_the_command_exits_nonzero_and_prints_the_rule(tmp_path):
    """Through ``vsdd sync --json``: ``ok`` false, the state and the error."""
    from vsdd.cli import dispatch

    ns = _team_of_one(tmp_path)
    _push_local_path(ns, tmp_path, "local/x", "one machine's")
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(ns.origin), "sync", "--json"], stdout=out, stderr=err,
        stdin_tty=True, environ={"HOME": str(tmp_path / "scratch-home")},
    )
    data = json.loads(out.getvalue())
    assert code != 0, data
    assert data["ok"] is False and data["state"] == "refused", data
    assert "T-LOCAL" in data["error"] and "local/x" in data["error"], data


def test_a_path_that_only_look_like_one_is_taken(tmp_path):
    """``locality/x`` and ``notes/local/x`` are not under ``local/``: the
    sync takes them, answers ``synced``, and reports no local path."""
    ns = _team_of_one(tmp_path)
    _push_local_path(ns, tmp_path, "locality/x", "another machine's")
    _push_local_path(ns, tmp_path, "notes/local/x", "another machine's")

    answer = sync(ns.origin, "sync")
    assert answer["state"] == "synced", answer
    assert not (ns.origin / ".factory" / "local" / "x").exists()
    assert (ns.origin / ".factory" / "locality" / "x").exists()
    assert (ns.origin / ".factory" / "notes" / "local" / "x").exists()
    kinds = {entry["kind"] for entry in answer["hand_edits"]}
    assert "local_path" not in kinds, answer
