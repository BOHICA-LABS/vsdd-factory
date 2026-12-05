"""ORCH-359 through the real commands, on a switched pair made by the unit
helpers (plan widen/wave-5/team-records.md; the probes probe_lost_push.py
and probe_stuck.py beside the round's launch file): a mount that sits
strictly behind the fetched head fast-forwards and builds no commit, and a
clone whose push was refused once — its own head carrying a commit no path
of its own moves — recovers on the next sync instead of failing the
fast-forward for good."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

from tests.unit._team_sync import hook, pair
from tests.unit.test_team_claims_take import _mounted
from vsdd.state.mount import STATE_BRANCH
from vsdd.state.sync import sync as run_sync

BIN = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "bin" / "vsdd"


def _g(root, *words: str) -> str:
    return subprocess.run(
        ["git", "-C", str(root), *words], check=True, capture_output=True, text=True
    ).stdout.strip()


def _pair(tmp_path):
    """The switched pair: team use on, both records written, and a last
    sync on each so both records hold the same remote head."""
    ns = pair(tmp_path)
    _mounted(ns.clone)
    assert run_sync(ns.origin, "sync", budget=None)["ok"]
    run_sync(ns.clone, "join", budget=None)
    assert run_sync(ns.clone, "sync", budget=None)["ok"]
    assert run_sync(ns.origin, "sync", budget=None)["state"] == "synced"
    assert run_sync(ns.clone, "sync", budget=None)["state"] == "synced"
    return ns


def _remote_head(ns) -> str:
    return _g(ns.origin / ".factory", "ls-remote", "shared",
              f"refs/heads/{STATE_BRANCH}").split()[0]


def _tree_of(clone) -> str:
    return _g(clone / ".factory", "rev-parse", "HEAD^{tree}")


def _vsdd(clone, *words: str, home) -> dict:
    """One real ``bin/vsdd`` process, one call, its JSON reply."""
    env = dict(os.environ, HOME=str(home), PYTHONDONTWRITEBYTECODE="1")
    proc = subprocess.run(["sh", str(BIN), "-C", str(clone), *words, "--json"],
                          env=env, capture_output=True, text=True, timeout=300)
    data = json.loads(proc.stdout) if proc.stdout.strip() else {}
    assert proc.returncode == 0, (proc.stdout[-300:], proc.stderr[-300:])
    return data


def test_a_push_refused_once_recovers_on_the_next_sync(tmp_path):
    """The scenario of the entry's measurement: A's push is refused once by
    the bare repository's hook while A's head holds a commit that changes
    no path; B alone moves a path; A's next sync answers synced, its head
    holds the remote's head, both mounts' trees are equal, and
    ``vsdd new epic`` works on it again."""
    ns = _pair(tmp_path)
    # The residue a push whose answer was lost leaves: a commit of A's own
    # at its head that no path of its own moves.
    _g(ns.origin / ".factory", "commit", "--allow-empty", "-m",
       "factory: a push lost its answer")
    hook(ns.bare, "pre-receive", "exit 1")
    refused = run_sync(ns.origin, "sync", budget=None)
    assert refused["state"] == "refused", refused
    assert refused["head"] == _g(ns.origin / ".factory", "rev-parse", "HEAD"), refused
    # The hook's one refusal is spent.
    (ns.bare / "hooks" / "pre-receive").unlink()
    # B alone mints, and the path it moves is on the remote.
    minted = _vsdd(ns.clone, "new", "epic", "title=Only B", "cycle=c-1",
                   home=tmp_path / "home-b")
    assert minted["ok"] is True, minted
    assert run_sync(ns.clone, "sync", budget=None)["state"] == "synced"
    # A's head is no ancestor of the fetched head, so the sync combines
    # instead of the refused fast-forward, and the recovery is pushed.
    back = run_sync(ns.origin, "sync", budget=None)
    assert back["state"] == "synced", back
    listed = _remote_head(ns)
    assert _g(ns.origin / ".factory", "rev-parse", "HEAD") == listed
    assert _tree_of(ns.origin) == _tree_of(ns.clone), back
    # And a mint works on A again.
    again = _vsdd(ns.origin, "new", "epic", "title=A again", "cycle=c-1",
                  home=tmp_path / "home-a")
    assert again["ok"] is True, again


def test_a_pair_that_only_syncs_adds_no_commit(tmp_path):
    """The ladder: a clone that is only behind, with equal trees,
    fast-forwards and builds no commit, so two rounds of ``vsdd sync`` on
    the pair leave the remote's head where it was."""
    ns = _pair(tmp_path)
    # B publishes one quiet commit; A is strictly behind with equal trees.
    _g(ns.clone / ".factory", "commit", "--allow-empty", "-m",
       "factory: a quiet commit")
    assert run_sync(ns.clone, "sync", budget=None)["state"] == "synced"
    before = _remote_head(ns)
    pulled = run_sync(ns.origin, "sync", budget=None)
    assert pulled["state"] == "synced", pulled
    assert pulled["pulled"] == 1, pulled
    for _ in range(2):
        assert run_sync(ns.origin, "sync", budget=None)["state"] == "synced"
        assert run_sync(ns.clone, "sync", budget=None)["state"] == "synced"
    assert _remote_head(ns) == before
    assert _tree_of(ns.origin) == _tree_of(ns.clone)
