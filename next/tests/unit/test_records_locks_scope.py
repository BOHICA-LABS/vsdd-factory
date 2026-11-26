"""The lock scope of a hotfix branch, and the ``Run:`` trailer with two live
runs (plan records-locks 3.3, 7; topics/hotfix-cycle.md, decision D6)."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import pytest

import tests.unit.state_fixtures as fx
from vsdd.state import commits, locks, runs
from vsdd.state.store import StoreRefused


def test_lock_scope_branch(tmp_path):
    """``lock_scope(root, repository, *, branch)``: the hotfix branch names
    the scope; ``bad_scope`` for a space, a colon, ``..``."""
    root = fx.make_project(tmp_path)
    assert locks.lock_scope(root) == "proj:develop"
    assert locks.lock_scope(root, "acme") == "acme:develop"
    assert locks.lock_scope(root, "acme", branch="hotfix/1.2.1") == "acme:hotfix/1.2.1"
    assert locks.lock_scope(root, branch="hotfix/1.2.1") == "proj:hotfix/1.2.1"

    for bad in ("hotfix/1.2.1 x", "a:b", "hotfix/../etc", "trailing/"):
        with pytest.raises(StoreRefused) as exc:
            locks.lock_scope(root, "acme", branch=bad)
        assert exc.value.code == "bad_scope"


def test_hotfix_beside(tmp_path):
    """Row 6: ``run_begin(scope=lock_scope(root, branch="hotfix/1.2.1"))``
    beside a live integration run — both live (topics/hotfix-cycle.md)."""
    root = fx.make_project(tmp_path)
    integration = locks.run_begin(
        root,
        scope=locks.lock_scope(root),
        workflow="wave",
        subject="W-1",
        session="sess_main",
        cycle=fx.CYCLE,
    )
    assert integration["ok"] is True

    hotfix_scope = locks.lock_scope(root, branch="hotfix/1.2.1")
    hotfix = locks.run_begin(
        root,
        scope=hotfix_scope,
        workflow="verify",
        subject="",
        session="sess_main",
        cycle="hotfix-1.2.1",
    )
    assert hotfix["ok"] is True
    assert hotfix["entered"] == "new"
    assert runs.run_live(root, integration["run"]["id"]) is True
    assert runs.run_live(root, hotfix["run"]["id"]) is True

    scopes = sorted(entry["scope"] for entry in locks.lock_entries(root))
    assert scopes == ["proj:develop", "proj:hotfix/1.2.1"]

    # A hotfix child hangs off the hotfix entry by its scope.
    child = locks.run_begin(
        root,
        scope=hotfix_scope,
        workflow="story",
        subject="S-1.01",
        session="sess_main",
        cycle="hotfix-1.2.1",
        parent=hotfix["run"]["id"],
    )
    assert child["entered"] == "child"
    assert locks.lock_holder(root, child["run"]["id"])["run"] == hotfix["run"]["id"]


def _age_entry(root, scope, *, hours=1.0):
    path = root / ".factory" / "local" / "lock.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    stamp = (
        datetime.now(timezone.utc) - timedelta(hours=hours)
    ).strftime("%Y-%m-%dT%H:%M:%SZ")
    for item in record["locks"]:
        if item.get("scope") == scope:
            item["seen"] = stamp
    path.write_text(json.dumps(record, separators=(",", ":")), encoding="utf-8")


def test_trailer_two_live_runs(tmp_path):
    """With two live runs and no ``run=`` given, the ``Run:`` trailer is
    ``-``: no single run is named; with one, it names it (plan 3.3,
    "Changed promises")."""
    root = fx.make_project(tmp_path)
    integration = locks.run_begin(
        root,
        scope=locks.lock_scope(root),
        workflow="wave",
        subject="W-1",
        session="sess_main",
        cycle=fx.CYCLE,
    )
    hotfix = locks.run_begin(
        root,
        scope=locks.lock_scope(root, branch="hotfix/1.2.1"),
        workflow="verify",
        subject="",
        session="sess_main",
        cycle="hotfix-1.2.1",
    )
    assert len(runs.runs_list(root, live=True)) == 2

    notes = root / ".factory" / "notes.json"
    notes.write_text('{\n  "notes": []\n}\n', encoding="utf-8")
    result = commits.flush(root, "a note changes")
    assert result["state"] == "committed", result
    message = fx.git_out(root / ".factory", "log", "-1", "--format=%B")
    assert "Run: -" in message
    assert "Code-Head:" in message

    # One live run: the hotfix entry goes stale and its run is ended, the
    # integration run alone remains.
    _age_entry(root, "proj:hotfix/1.2.1")
    locks.lock_release(root, run=hotfix["run"]["id"])
    assert [r["id"] for r in runs.runs_list(root, live=True)] == [integration["run"]["id"]]
    notes.write_text('{\n  "notes": [ "one" ]\n}\n', encoding="utf-8")
    result = commits.flush(root, "another change")
    assert result["state"] == "committed", result
    message = fx.git_out(root / ".factory", "log", "-1", "--format=%B")
    assert f"Run: {integration['run']['id']}" in message
