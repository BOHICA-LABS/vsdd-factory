"""Rows 1 to 4 of ordinary use (plan records-locks 1.4, 7): the dispatcher's
``lock release`` and ``decide`` over the unit's store paths."""

from __future__ import annotations

import io
import json

import tests.unit.state_fixtures as fx
from vsdd.cli import dispatch
from vsdd.state import locks, runs
from vsdd.state.callers import calls_dir

TERMINAL = {"HOME": "/nonexistent-vsdd-home"}
KEY = "abcd1234abcd1234abcd1234abcd1234"


def _run(root, *args, caller=KEY):
    out, err = io.StringIO(), io.StringIO()
    environ = dict(TERMINAL)
    if caller:
        environ["VSDD_CALLER"] = caller
    code = dispatch.main(
        ["-C", str(root), *args],
        stdout=out,
        stderr=err,
        stdin_tty=True,
        environ=environ,
    )
    return code, out.getvalue(), err.getvalue()


def _marker(root, session):
    directory = calls_dir(root)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / f"{KEY}.json").write_text(
        json.dumps(
            {
                "v": 1,
                "key": KEY,
                "session_id": session,
                "agent_id": "",
                "agent_type": "",
                "cwd": str(root),
                "ts": "2026-11-25T12:00:00.000Z",
            }
        ),
        encoding="utf-8",
    )
    return KEY


def _begin(root, session, scope, *, workflow="wave", subject="W-1", cycle=fx.CYCLE):
    return locks.run_begin(
        root, scope=scope, workflow=workflow, subject=subject,
        session=session, cycle=cycle,
    )


def test_release_two_scopes(tmp_path):
    """Row 1: the session holding the integration and a hotfix scope runs
    ``vsdd lock release`` — both released, both runs ended, exit 0."""
    root = fx.make_project(tmp_path)
    session = "sess_two_scopes"
    integration = _begin(root, session, locks.lock_scope(root))
    hotfix = _begin(root, session, locks.lock_scope(root, branch="hotfix/1.2.1"),
                    workflow="verify", cycle="hotfix-1.2.1")
    _marker(root, session)

    code, out, _err = _run(root, "lock", "release")
    assert code == 0, out
    payload = json.loads(out)
    assert payload["error"] == ""
    assert payload["holder"] is None
    assert locks.lock_entries(root) == []
    assert runs.run_read(root, integration["run"]["id"])["ended"] != ""
    assert runs.run_read(root, hotfix["run"]["id"])["ended"] != ""


def test_release_ends_child(tmp_path):
    """Row 2: the same with a live child run under the entry — the child is
    ended too (decision D5)."""
    root = fx.make_project(tmp_path)
    session = "sess_with_child"
    begun = _begin(root, session, locks.lock_scope(root))
    child = locks.run_begin(
        root,
        scope=locks.lock_scope(root),
        workflow="story",
        subject="S-3.01",
        session=session,
        cycle=fx.CYCLE,
        parent=begun["run"]["id"],
    )
    _marker(root, session)

    code, out, _err = _run(root, "lock", "release")
    assert code == 0, out
    assert locks.lock_entries(root) == []
    assert runs.run_read(root, begun["run"]["id"])["ended"] != ""
    assert runs.run_read(root, child["run"]["id"])["ended"] != ""


def test_release_keeps_other_scope(tmp_path):
    """Row 3: ``vsdd lock release`` while another session's live hotfix entry
    stands: exit 1; ``holder`` is that entry."""
    root = fx.make_project(tmp_path)
    mine = _begin(root, "sess_mine", locks.lock_scope(root))
    theirs = _begin(root, "sess_theirs", locks.lock_scope(root, branch="hotfix/2.0.1"),
                    workflow="verify", cycle="hotfix-2.0.1")
    _marker(root, "sess_mine")

    code, out, _err = _run(root, "lock", "release")
    assert code == 1
    payload = json.loads(out)
    holder = payload["holder"]
    assert holder is not None and holder["run"] == theirs["run"]["id"]
    # The caller's own entry is gone; the other session's run is live.
    remaining = locks.lock_entries(root)
    assert [entry["run"] for entry in remaining] == [theirs["run"]["id"]]
    assert runs.run_read(root, theirs["run"]["id"])["ended"] == ""
    assert runs.run_read(root, mine["run"]["id"])["ended"] != ""


def test_decide_release(tmp_path):
    """Row 4: ``vsdd decide release@<cycle> approve`` in a terminal — exit 0
    while the ref names the digest; exit 1 ``stale`` after a commit."""
    root = fx.make_project(tmp_path, remote=True)
    fx.open_release(root, fx.CYCLE)

    code, out, _err = _run(root, "decide", "release@product-1", "approve", caller=None)
    assert code == 0, out
    payload = json.loads(out)
    assert payload["decision"]["status"] == "approved"
    assert payload["decision"]["settled_by"] == "terminal"

    # A commit on the ref: the decision reads stale; the settle exits 1.
    fx.open_cycle(root, "product-2")
    fx.open_release(root, "product-2")
    fx.git(root, "commit", "--allow-empty", "-qm", "the release moves on")
    code, out, _err = _run(root, "decide", "release@product-2", "approve", caller=None)
    assert code == 1
    payload = json.loads(out)
    assert payload["error"] == "stale"
    assert payload["decision"] is None
    assert decisions_status(root, "release@product-2") == "stale"


def decisions_status(root, ident):
    from vsdd.state import decisions

    return decisions.decision_status(root, ident)
