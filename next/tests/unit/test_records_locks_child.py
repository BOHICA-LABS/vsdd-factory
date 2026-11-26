"""Child runs under their parent's lock entry (plan records-locks 3.3, 5.2,
5.3 and 7; decision D5, P3SEAM-24 parts 1 and 2).

A child run has no lock entry: it is live while its parent's entry stands
and ends with it. Its refusals raise ``parent_not_holder`` with nothing
written. The store refreshes by run, story and session: a subagent of
another session whose call names the child still refreshes the parent's
entry (part 1), and the runner passes the run of a ``--run`` call (part 2,
through the real hook runner)."""

from __future__ import annotations

import json
import subprocess
import sys

import pytest

import tests.unit.state_fixtures as fx
from tests.hooks import runner_helpers as helpers
from vsdd.state import locks, runs
from vsdd.state.store import StoreBusy, StoreRefused

SESSION = "sess_parent"
CHILD_SESSION = "sess_subagent"


def _begin(root, session=SESSION, *, scope=None, workflow="wave", subject="W-1",
           stories=("S-3.01",)):
    return locks.run_begin(
        root,
        scope=scope or locks.lock_scope(root),
        workflow=workflow,
        subject=subject,
        session=session,
        cycle=fx.CYCLE,
        stories=stories,
    )


def _child(root, parent_run_id, session=SESSION, *, scope=None, workflow="story",
           subject="S-3.01"):
    """A child begun by the holder's session — the survey's act; a subagent
    only refreshes (row 5)."""
    return locks.run_begin(
        root,
        scope=scope or locks.lock_scope(root),
        workflow=workflow,
        subject=subject,
        session=session,
        cycle=fx.CYCLE,
        parent=parent_run_id,
    )


def _lock_bytes(root):
    path = root / ".factory" / "local" / "lock.json"
    return path.read_bytes() if path.exists() else b""


def test_child_begin(tmp_path):
    root = fx.make_project(tmp_path)
    begun = _begin(root)
    parent_id = begun["run"]["id"]
    before = _lock_bytes(root)

    child = _child(root, parent_id)
    assert child["ok"] is True
    assert child["entered"] == "child"
    assert child["ended"] == ""
    # The run record carries its parent; no entry was written.
    assert child["run"]["parent"] == parent_id
    assert child["run"]["session"] == SESSION
    assert _lock_bytes(root) == before  # lock.json bytes unchanged
    # The child is live, and lock_holder answers with the parent's entry.
    assert runs.run_live(root, child["run"]["id"]) is True
    entry = locks.lock_holder(root, child["run"]["id"])
    assert entry is not None and entry["run"] == parent_id


def _age_entry(root, run_id, *, hours=1.0):
    """Rewrite ``lock.json`` with the entry naming ``run_id`` an hour in the
    past."""
    from datetime import datetime, timedelta, timezone

    stamp = (datetime.now(timezone.utc) - timedelta(hours=hours)).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )
    path = root / ".factory" / "local" / "lock.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    for item in record["locks"]:
        if item.get("run") == run_id:
            item["seen"] = stamp
    path.write_text(json.dumps(record, separators=(",", ":")), encoding="utf-8")


def test_child_refusals(tmp_path):
    """Parent unknown, ended, a child, of another session, its entry stale:
    ``parent_not_holder`` with nothing written — on the other-repo scope the
    same call is accepted first, so each refusal is the branch it names
    (plan 7: a refusal test first sees the call accepted; finding
    WR-records-locks-4)."""
    root = fx.make_project(tmp_path)
    begun = _begin(root)
    parent_id = begun["run"]["id"]

    # Parent unknown.
    with pytest.raises(StoreRefused) as exc:
        _child(root, "r-19700101-0000-xx")
    assert exc.value.code == "parent_not_holder"

    # Parent ended.
    runs.run_end(root, parent_id)
    with pytest.raises(StoreRefused) as exc:
        _child(root, parent_id)
    assert exc.value.code == "parent_not_holder"

    # On the other-repo scope the same call, by the entry's own session, is
    # accepted: the child hangs off that scope's entry.
    other_scope = locks.lock_scope(root, "other-repo")
    other = _begin(root, "sess_other", scope=other_scope)
    other_id = other["run"]["id"]
    accepted = _child(root, other_id, "sess_other", scope=other_scope)
    assert accepted["ok"] is True and accepted["entered"] == "child"

    # Another session's entry: refused for the session, though the entry
    # names the parent the child asks for.
    with pytest.raises(StoreRefused) as exc:
        _child(root, other_id, CHILD_SESSION, scope=other_scope)
    assert exc.value.code == "parent_not_holder"
    assert "another session" in str(exc.value)

    # A child of a child: the entry names the parent, never the child.
    with pytest.raises(StoreRefused) as exc:
        _child(root, accepted["run"]["id"], "sess_other", scope=other_scope)
    assert exc.value.code == "parent_not_holder"
    assert "names run" in str(exc.value)

    # The entry stale: refused though the session and the run both match.
    _age_entry(root, other_id)
    with pytest.raises(StoreRefused) as exc:
        _child(root, other_id, "sess_other", scope=other_scope)
    assert exc.value.code == "parent_not_holder"
    assert "went stale" in str(exc.value)

    # A child under the ended parent_id: refused again.
    with pytest.raises(StoreRefused):
        _child(root, parent_id)

    # Nothing was written by any refusal: only the two parents' and the one
    # accepted child's run directories exist.
    assert len(list((root / ".factory" / "local" / "runs").iterdir())) == 3
    # Both entries still stand (the other aged by the stale case), untouched.
    assert {entry["run"] for entry in locks.lock_entries(root)} == {parent_id, other_id}


def test_begin_shapes(tmp_path):
    """The key sets of every path of run_begin (plan 7, `begin_shapes`)."""
    root = fx.make_project(tmp_path)
    begun = _begin(root)
    child = _child(root, begun["run"]["id"])
    assert set(child.keys()) == {"ok", "run", "entered", "ended"}
    assert set(begun.keys()) == {"ok", "run", "entered", "ended"}
    refused = locks.run_begin(
        root,
        scope=locks.lock_scope(root),
        workflow="story",
        subject="S-x",
        session="another",
        cycle=fx.CYCLE,
    )
    assert set(refused.keys()) == {"ok", "holder", "stale_at"}


def test_child_liveness(tmp_path):
    """A child's run id refreshes its parent's entry and no other."""
    root = fx.make_project(tmp_path)
    begun = _begin(root)
    other = _begin(root, "sess_other", scope=locks.lock_scope(root, "other-repo"))
    child = _child(root, begun["run"]["id"])

    from datetime import datetime, timedelta, timezone

    stamp = (datetime.now(timezone.utc) - timedelta(minutes=10)).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )
    path = root / ".factory" / "local" / "lock.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    for item in record["locks"]:
        item["seen"] = stamp
    path.write_text(json.dumps(record, separators=(",", ":")), encoding="utf-8")

    now = (datetime.now(timezone.utc) + timedelta(seconds=1)).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )
    assert locks.lock_seen(root, session_id="unused", agent_id="agent-1",
                           run=child["run"]["id"], now=now) is True
    seen = {entry["run"]: entry["seen"] for entry in locks.lock_entries(root)}
    assert seen[begun["run"]["id"]] == now  # the parent's entry moved
    assert seen[other["run"]["id"]] == stamp  # and no other


def test_other_session(tmp_path):
    """P3SEAM-24 part 1: the store refreshes by run — a subagent of another
    session whose call names the child refreshes the parent's entry."""
    root = fx.make_project(tmp_path)
    begun = _begin(root)
    child = _child(root, begun["run"]["id"])
    assert locks.lock_seen(
        root, session_id="a-stranger", agent_id="agent-9", run=child["run"]["id"]
    ) is True
    # By story: a story in the parent's run, called by any session.
    assert locks.lock_seen(
        root, session_id="another-stranger", agent_id="agent-9", story="S-3.01"
    ) is True
    # By session: the holder's own session with no run named.
    assert locks.lock_seen(root, session_id=SESSION, agent_id="agent-9") is True
    # And by nothing: an unknown run refreshes nothing.
    assert locks.lock_seen(
        root, session_id="x", agent_id="agent-9", run="r-19700101-0000-yy"
    ) is False


def test_hook_refresh(tmp_path):
    """Row 5: a subagent's Bash call ``vsdd ... --run <child>`` through the
    real hook runner moves the parent entry's ``seen`` (P3SEAM-24 part 2;
    ``entries=()``: the refresh is the core's, no rule's)."""
    root = fx.make_project(tmp_path)
    begun = _begin(root)
    child = _child(root, begun["run"]["id"])

    from datetime import datetime, timedelta, timezone

    stamp = (datetime.now(timezone.utc) - timedelta(minutes=10)).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )
    path = root / ".factory" / "local" / "lock.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    for item in record["locks"]:
        item["seen"] = stamp
    path.write_text(json.dumps(record, separators=(",", ":")), encoding="utf-8")

    payload = helpers.payload("PreToolUse/bash-vsdd.json")
    payload["cwd"] = str(root)
    payload["tool_input"] = {"command": f"vsdd status --run {child['run']['id']}"}
    payload["session_id"] = CHILD_SESSION
    payload["agent_id"] = "wf-runner-1"
    payload["agent_type"] = "workflow-subagent"
    code, out, err = helpers.run_hook(
        payload,
        "gate",
        entries=(),
        env={"VSDD_FACTORY_ROOT": str(root), "VSDD_EVENTS_DIR": str(root / "events")},
    )
    assert code == 0, err

    seen = {entry["run"]: entry["seen"] for entry in locks.lock_entries(root)}
    assert seen[begun["run"]["id"]] != stamp  # the parent's entry moved


def test_ends_children(tmp_path):
    """A release and a stale takeover each end the entry's live children
    (decision D5; plan 7, `ends_children`)."""
    root = fx.make_project(tmp_path)
    begun = _begin(root)
    parent_id = begun["run"]["id"]
    child_one = _child(root, parent_id, subject="S-3.01")["run"]["id"]
    child_two = _child(root, parent_id, subject="S-3.02")["run"]["id"]

    # A release by the session ends the children first, then the run.
    released = locks.lock_release(root, session=SESSION)
    assert [entry["run"] for entry in released] == [parent_id]
    assert runs.run_read(root, child_one)["ended"] != ""
    assert runs.run_read(root, child_two)["ended"] != ""
    assert runs.run_read(root, parent_id)["ended"] != ""
    assert locks.lock_entries(root) == []

    # A stale takeover ends them too.
    again = _begin(root)
    other_parent = again["run"]["id"]
    child_three = _child(root, other_parent, subject="S-3.03")["run"]["id"]
    from datetime import datetime, timedelta, timezone

    stamp = (datetime.now(timezone.utc) - timedelta(hours=1)).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )
    path = root / ".factory" / "local" / "lock.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    for item in record["locks"]:
        item["seen"] = stamp
    path.write_text(json.dumps(record, separators=(",", ":")), encoding="utf-8")

    taken = locks.run_begin(
        root,
        scope=locks.lock_scope(root),
        workflow="wave",
        subject="W-9",
        session="sess_taker",
        cycle=fx.CYCLE,
    )
    assert taken["ok"] is True and taken["entered"] == "took_over"
    assert taken["ended"] == other_parent
    assert runs.run_read(root, child_three)["ended"] != ""


def test_others_stay_live(tmp_path):
    """Another parent's run stays live: a child is ended only when its
    record's ``parent`` is the entry's run, read under the lock (plan
    5.3)."""
    root = fx.make_project(tmp_path)
    begun = _begin(root)
    parent_id = begun["run"]["id"]
    child = _child(root, parent_id)["run"]["id"]

    outsider = runs.run_open(
        root, workflow="story", cycle=fx.CYCLE, session="elsewhere", parent="r-other"
    )
    locks.lock_release(root, session=SESSION)
    assert runs.run_read(root, child)["ended"] != ""
    assert runs.run_read(root, outsider["id"])["ended"] == ""  # stays live


def test_lock_holder(tmp_path):
    root = fx.make_project(tmp_path)
    begun = _begin(root)
    parent_id = begun["run"]["id"]
    child = _child(root, parent_id)["run"]["id"]

    assert locks.lock_holder(root, parent_id)["run"] == parent_id
    assert locks.lock_holder(root, child)["run"] == parent_id  # the parent's entry
    assert locks.lock_holder(root, "r-19700101-0000-zz") is None
    # A child of an unknown parent: no entry.
    stray = runs.run_open(
        root, workflow="story", cycle=fx.CYCLE, session="s", parent="r-19700101-0000-zz"
    )
    assert locks.lock_holder(root, stray["id"]) is None
    # An ended child is not live: no entry answers (the parent of a *live*
    # child is the answer, plan 3.3).
    ended = _child(root, parent_id, subject="S-9.9")["run"]["id"]
    runs.run_end(root, ended)
    assert locks.lock_holder(root, ended) is None
    # The live child still reads through.
    assert locks.lock_holder(root, child)["run"] == parent_id


def test_lock_release_child_is_no_match(tmp_path):
    """``lock_release(run=<child>)`` matches no entry and gives ``[]``
    (plan 3.3)."""
    root = fx.make_project(tmp_path)
    begun = _begin(root)
    child = _child(root, begun["run"]["id"])["run"]["id"]
    assert locks.lock_release(root, run=child) == []
    assert locks.lock_entries(root) != []  # the parent's entry stands


def test_release_busy(tmp_path):
    """With a flush running, the release cannot end the runs: ``StoreBusy``
    whose ``kept`` carries the entry, inside the wait it was given."""
    root = fx.make_project(tmp_path)
    begun = _begin(root)
    parent_id = begun["run"]["id"]
    _child(root, parent_id)
    lock_file = root / ".factory" / "local" / "flush.lock"
    holder = subprocess.Popen(
        [
            sys.executable,
            "-I",
            "-c",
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
        import time

        started = time.monotonic()
        with pytest.raises(StoreBusy) as busy:
            locks.lock_release(root, session=SESSION, wait=1.0)
        elapsed = time.monotonic() - started
        kept = getattr(busy.value, "kept", [])
        assert kept and kept[0]["run"] == parent_id
        # The call returned inside the wait it was given, not after the
        # holder's 10 s sleep: each end gets the budget left, read again
        # (finding WR-records-locks-11).
        assert elapsed < 5.0, f"the release took {elapsed:.1f} s inside a 1 s wait"
        # Nothing was released: the entry stands, the children are live.
        assert len(locks.lock_entries(root)) == 1
    finally:
        holder.kill()
        holder.wait()


def test_kill_between_ends(tmp_path):
    """A kill or a busy flush between the ends leaves them partly ended; the
    next release ends the rest (plan 5.2)."""
    root = fx.make_project(tmp_path)
    begun = _begin(root)
    parent_id = begun["run"]["id"]
    child_one = _child(root, parent_id, subject="S-3.01")["run"]["id"]
    child_two = _child(root, parent_id, subject="S-3.02")["run"]["id"]

    # The kill: one child's ended was written, nothing else.
    runs.run_end(root, child_one)
    assert runs.run_read(root, child_two)["ended"] == ""

    released = locks.lock_release(root, session=SESSION)
    assert [entry["run"] for entry in released] == [parent_id]
    assert runs.run_read(root, child_two)["ended"] != ""  # the rest is ended
    assert runs.run_read(root, parent_id)["ended"] != ""
    assert locks.lock_entries(root) == []


def test_corrupt_run_skipped(tmp_path):
    """A run record that does not parse is skipped — it cannot be ended; the
    release goes on (plan 5.1)."""
    root = fx.make_project(tmp_path)
    begun = _begin(root)
    parent_id = begun["run"]["id"]
    child = _child(root, parent_id)["run"]["id"]

    stray_dir = root / ".factory" / "local" / "runs" / "r-19700101-0000-q0"
    stray_dir.mkdir(parents=True, exist_ok=True)
    (stray_dir / "run.json").write_text("{ not json", encoding="utf-8")

    released = locks.lock_release(root, session=SESSION)
    assert [entry["run"] for entry in released] == [parent_id]
    assert runs.run_read(root, child)["ended"] != ""
    assert runs.run_read(root, parent_id)["ended"] != ""
    # The corrupt record still lies there, untouched.
    assert (stray_dir / "run.json").exists()
