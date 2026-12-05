"""The settlement that counts once the remote holds it, over a real pair of
clones of one bare repository (plan widen/wave-5/team-records.md 1.4, 3.1
to 3.3, 5.1; findings D33-28, D33-31; the row 1 to 6 tests and the second
checker). The terminal settles through the real ``bin/vsdd``; every other
store call is the store's own. The tests carry the plan's names: ``p:x`` is
``test_x`` (WR-team-records-7).
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
from tests.unit._team_claims import IDENTITY_NAME, pair, person
from tests.unit.state_fixtures import make_project
from tests.unit.test_team_claims_take import _mounted
from tests.unit._team_sync import hook
from vsdd.state import decisions, status_records
from vsdd.state.clone import clone_read
from vsdd.state.decisions import decision_read, unpublished_ids
from vsdd.state.digests import spec_digest
from vsdd.state.gitrun import git as run_git
from vsdd.state.store import StoreCorrupt, read_record
from vsdd.state.sync import sync as run_sync


def _cycle(root) -> str:
    """The standing cycle: it exists on every clone, listed without a
    cycle record of its own."""
    return "_standing"


def _open_spec(root, now=None) -> None:
    digest, files = spec_digest(root)
    from vsdd.state.decisions import decision_open

    decision_open(root, cycle=_cycle(root), kind="spec", packet="# Spec\n",
                  digest=digest, files=files, now=now)


def _bare_head(bare: Path) -> str:
    return run_git(bare, "rev-parse", "factory-artifacts").strip()


def _blob_of(bare: Path, rel: str) -> str:
    done = subprocess.run(
        ["git", "rev-parse", f"factory-artifacts:{rel}"],
        cwd=str(bare), capture_output=True, text=True, check=True,
    )
    return done.stdout.strip()


def _team_pair(tmp_path):
    """The pair with clone B joined by the real ``vsdd init`` while team use
    is still off on the remote (the claims unit's order, T-JOIN): A's first
    sync is the switch, B's first sync takes it in, and every later
    exchange is a fast-forward or the sync's own combine."""
    ns = pair(tmp_path)
    _mounted(ns.clone)
    assert run_sync(ns.origin, "sync", budget=None)["ok"]
    # B's join: the record is D1's, written by the join-reason sync; its
    # answer may be `blocked` (the mounted factory.toml is uncommitted),
    # the next sync combines it.
    run_sync(ns.clone, "join", budget=None)
    assert run_sync(ns.clone, "sync", budget=None)["ok"]
    return ns


def test_terminal(tmp_path):
    """Row 1: ``vsdd decide spec approve`` on clone B, in a terminal: the
    remote holds the settlement at the command's return, with the person
    and the clone in the record; A reads it approved after a sync."""
    ns = _team_pair(tmp_path)
    _open_spec(ns.origin)
    assert run_sync(ns.origin, "sync", budget=None)["ok"]
    assert run_sync(ns.clone, "sync", budget=None)["ok"]
    code, out = person(ns.clone, "decide", "spec", "approve")
    assert code == 0, out
    cycle = _cycle(ns.origin)
    rel = f"cycles/{cycle}/decisions/spec.json"
    # On the remote at its return: the blob the remote holds is the file
    # B's mount carries (fact F1's object equality).
    assert _blob_of(ns.bare, rel) == run_git(
        ns.clone / ".factory", "hash-object", "--",
        str(ns.clone / ".factory" / rel),
    ).strip()
    # Swept: the closing sync's finished row took the id out.
    assert not unpublished_ids(ns.clone)
    stored = read_record(ns.clone / ".factory" / rel, "decision-record")
    assert stored["status"] == "approved"
    assert stored["settled_by_person"].startswith(IDENTITY_NAME), stored
    assert stored["settled_on"] == str(clone_read(ns.clone)["id"])
    # A reads it approved after a sync: the doors, and nothing listed there.
    assert run_sync(ns.origin, "sync", budget=None)["ok"]
    assert not unpublished_ids(ns.origin)
    assert decision_read(ns.origin, "spec")["status"] == "approved"


def test_offline(tmp_path):
    """Row 3: offline the settle stands and every reader says open; ``vsdd
    sync`` when back publishes and the sweep counts it."""
    ns = _team_pair(tmp_path)
    _open_spec(ns.origin)
    assert run_sync(ns.origin, "sync", budget=None)["ok"]
    assert run_sync(ns.clone, "sync", budget=None)["ok"]
    hook(ns.bare, "pre-receive", "exit 1")
    code, out = person(ns.clone, "decide", "spec", "approve")
    assert code == 1, out
    # Settled here: the record, and the list.
    stored = read_record(
        ns.clone / ".factory" / "cycles" / _cycle(ns.origin) / "decisions" / "spec.json",
        "decision-record",
    )
    assert stored["status"] == "approved"
    assert sorted(unpublished_ids(ns.clone)) == [f"spec@{_cycle(ns.origin)}"]
    # Every reader says open, and status says so.
    assert decision_read(ns.clone, "spec")["status"] == "open"
    collected = status_records.collect(ns.clone, {})
    assert collected["settlements"]["unpublished"] == [f"spec@{_cycle(ns.origin)}"]
    problem = next(one for one in status_records.problems(ns.clone, {})
                   if one["code"] == "decision_unpublished")
    assert "vsdd sync" in problem["text"]
    # The remedy, run as the person runs it: the remote takes the settle.
    (ns.bare / "hooks" / "pre-receive").unlink()
    assert run_sync(ns.clone, "sync", budget=None)["ok"]
    assert not unpublished_ids(ns.clone)
    assert decision_read(ns.clone, "spec")["status"] == "approved"
    assert decision_read(ns.origin, "spec")["status"] == "open"  # A: not yet synced


def test_job(tmp_path):
    """Row 2: the typed settle starts the job and tells it; run as the job
    runs it, the sync ends and the settlement is counted."""
    from tests.hooks.test_team_records_callers import _job_specs, call

    ns = _team_pair(tmp_path)
    _open_spec(ns.origin)
    assert run_sync(ns.origin, "sync", budget=None)["ok"]
    assert run_sync(ns.clone, "sync", budget=None)["ok"]
    code, err, rendered = call(str(ns.clone), "spec approve -- ship it")
    assert code == 0, err
    text = json.dumps(rendered)
    # Started and told.
    assert "It is being published" in text, text
    assert _listed(ns.clone) == [f"spec@{_cycle(ns.origin)}"], text
    # The job's command is the sync keyed by the settlement.
    specs = _job_specs(ns.clone)
    settles = [one for one in specs
               if (one.get("args") or {}).get("settle") == f"spec@{_cycle(ns.origin)}"]
    assert settles, specs
    assert settles[0]["command"] == "sync"
    # Run as the job runs it, it ends: the id is counted and the remote
    # holds the settlement.
    assert run_sync(ns.clone, "sync", budget=None)["ok"]
    assert not _listed(ns.clone)
    stored = read_record(
        ns.clone / ".factory" / "cycles" / _cycle(ns.origin) / "decisions" / "spec.json",
        "decision-record",
    )
    assert stored["status"] == "approved"
    assert stored["settled_by_person"], stored


def test_two(tmp_path):
    """Row 4: A and B settle one decision; the first pushed stands, and the
    other is told who, where and both choices."""
    ns = _team_pair(tmp_path)
    _open_spec(ns.origin)
    assert run_sync(ns.origin, "sync", budget=None)["ok"]
    assert run_sync(ns.clone, "sync", budget=None)["ok"]
    cycle = _cycle(ns.origin)
    rel = f"cycles/{cycle}/decisions/spec.json"

    # A settles approve and publishes.
    decisions.settle_decision(ns.origin, "spec", "approve", {}, "", "a-session")
    assert run_sync(ns.origin, "sync", budget=None)["ok"]

    # B, without a sync, settles hold: its push meets A's record.
    decisions.settle_decision(ns.clone, "spec", "revise", {}, "later", "b-session")
    assert sorted(unpublished_ids(ns.clone)) == [f"spec@{cycle}"]
    answer = run_sync(ns.clone, "sync", budget=None)
    assert answer["ok"], answer
    # The remote's stands; B's version is set aside and the id swept.
    assert not unpublished_ids(ns.clone)
    standing = read_record(ns.clone / ".factory" / rel, "decision-record")
    assert standing["status"] == "approved" and standing["choice"] == "approve"
    asides = clone_read(ns.clone).get("aside", [])
    assert any(one.get("path") == rel for one in asides), asides
    # Told who, where, both choices.
    problems = status_records.problems(ns.clone, {})
    first = next(one for one in problems if one["code"] == "decision_settled_first")
    assert f"spec@{cycle}" in first["text"]
    assert "approve" in first["text"] and "revise" in first["text"]
    who = str(standing.get("settled_by_person", ""))
    assert who in first["text"], first
    assert str(standing.get("settled_on", "")) in first["text"], first
    # The sweep's proof is the object equality, never a field (5.3): A's
    # blob at the head equals the mount's file.
    assert _blob_of(ns.bare, rel) == run_git(
        ns.clone / ".factory", "hash-object", "--", str(ns.clone / ".factory" / rel),
    ).strip()
    # Row 6, second leg: a decision the remote holds settled refuses
    # ``not_open`` naming the choice, the person, the clone and the time.
    from vsdd.state.store import StoreRefused
    with pytest.raises(StoreRefused) as exc:
        decisions.settle_decision(ns.clone, "spec", "approve", {}, "", "b2")
    assert exc.value.code == "not_open"
    assert "approve" in str(exc.value) and IDENTITY_NAME in str(exc.value)


def test_two_openings_mark_no_settlement(tmp_path):
    """Two clones open one decision and nobody settles: the sync sets one
    version aside as a change on both sides, and no
    ``decision_settled_first`` problem is told (WR-team-records-C1-2)."""
    ns = _team_pair(tmp_path)
    _open_spec(ns.origin, now="2026-12-01T09:00:00Z")
    _open_spec(ns.clone, now="2026-12-01T09:05:00Z")
    assert run_sync(ns.origin, "sync", budget=None)["ok"]
    answer = run_sync(ns.clone, "sync", budget=None)
    assert answer["ok"], answer
    rel = f"cycles/{_cycle(ns.origin)}/decisions/spec.json"
    asides = clone_read(ns.clone).get("aside", [])
    kept = [one for one in asides if one.get("path") == rel]
    assert kept, asides
    # Nobody settled: the aside entry is a change on both sides, and the
    # records status section tells no settlement.
    assert all(one.get("reason") != "decision_settled_first" for one in kept), kept
    problems = status_records.problems(ns.clone, {})
    assert [one["code"] for one in problems
            if one["code"] == "decision_settled_first"] == [], problems


def test_refused(tmp_path):
    """Row 6: refused, first accepted — no git identity; a decision the
    remote holds settled; one listed as unpublished settled again."""
    ns = _team_pair(tmp_path)
    _open_spec(ns.origin)
    assert run_sync(ns.origin, "sync", budget=None)["ok"]
    assert run_sync(ns.clone, "sync", budget=None)["ok"]
    # No identity, in the terminal: refused before anything is written.
    # The local override empties the name whatever the global one is.
    run_git(ns.clone, "config", "user.name", "")
    run_git(ns.clone, "config", "user.email", "")
    code, out = person(ns.clone, "decide", "spec", "approve")
    assert code == 1, out
    assert "no_identity" in out or "git config user.name" in out, out[-300:]
    assert unpublished_ids(ns.clone) == frozenset()
    # Settled again while listed: the store refuses ``unpublished`` and the
    # message names the remedy.
    hook(ns.bare, "pre-receive", "exit 1")
    run_git(ns.clone, "config", "user.name", IDENTITY_NAME)
    run_git(ns.clone, "config", "user.email", "clone@example.test")
    code, out = person(ns.clone, "decide", "spec", "approve")
    assert code == 1, out
    assert sorted(unpublished_ids(ns.clone)) == [f"spec@{_cycle(ns.origin)}"]
    from vsdd.state.store import StoreRefused

    with pytest.raises(StoreRefused) as exc:
        decisions.settle_decision(ns.clone, "spec", "approve", {}, "", "s")
    assert exc.value.code == "unpublished"
    assert "vsdd sync" in str(exc.value)


def test_remedies(tmp_path):
    """M-WHO and M-UNPUB run as the refused caller runs them: M-WHO's two
    git config lines, then the command; M-UNPUB's settle stands listed and
    the ``vsdd sync`` its message names publishes it."""
    ns = _team_pair(tmp_path)
    _open_spec(ns.origin)
    assert run_sync(ns.origin, "sync", budget=None)["ok"]
    assert run_sync(ns.clone, "sync", budget=None)["ok"]
    # M-WHO: no identity — the refusal names the two lines. The local
    # override empties the name whatever the global one is.
    run_git(ns.clone, "config", "user.name", "")
    run_git(ns.clone, "config", "user.email", "")
    code, out = person(ns.clone, "decide", "spec", "approve")
    assert code == 1, out
    assert "git config user.name" in out and "git config user.email" in out, out[-400:]
    # The remedy: the two lines, then the command again — it settles.
    run_git(ns.clone, "config", "user.name", IDENTITY_NAME)
    run_git(ns.clone, "config", "user.email", "clone@example.test")
    code, out = person(ns.clone, "decide", "spec", "approve")
    assert code == 0, out[-300:]
    assert json.loads(out)["published"] is True, out
    # M-UNPUB on a second decision: a settlement typed with the remote
    # unreachable stands listed, the refusal names the sync, and the sync
    # publishes the settlement.
    from vsdd.state.decisions import decision_open

    digest, files = spec_digest(ns.origin)
    decision_open(ns.origin, cycle=_cycle(ns.origin), kind="spec", subject="later",
                  packet="# Spec later\n", digest=digest, files=files)
    assert run_sync(ns.origin, "sync", budget=None)["ok"]
    assert run_sync(ns.clone, "sync", budget=None)["ok"]
    hook(ns.bare, "pre-receive", "exit 1")
    code, out = person(ns.clone, "decide", "spec.later", "approve")
    assert code == 1, out
    assert "settled here and not yet published" in out, out[-400:]
    assert sorted(unpublished_ids(ns.clone)) == [f"spec.later@{_cycle(ns.origin)}"]
    (ns.bare / "hooks" / "pre-receive").unlink()
    assert run_sync(ns.clone, "sync", budget=None)["ok"]
    assert not unpublished_ids(ns.clone)


def test_off(tmp_path):
    """Row 5, the command leg: with team use off the settle answers
    ``published`` true and no sync state; the store keeps no person."""
    root = make_project(tmp_path / "solo")
    from .state_fixtures import open_release

    open_release(root, cycle="product-1")
    code, out = person(root, "decide", "release", "approve")
    assert code == 0, out
    reply = json.loads(out)
    assert reply["published"] is True, reply
    assert reply["sync"] == "", reply
    stored = read_record(
        root / ".factory" / "cycles" / "product-1" / "decisions" / "release.json",
        "decision-record",
    )
    assert stored["status"] == "approved"
    assert "settled_by_person" not in stored, stored
    assert "settled_on" not in stored, stored


def test_spec_reader(tmp_path):
    """5.4 (1): the settlement counts only once the remote holds it, read
    through ``decision_status`` over generated records, lists and heads."""
    ns = _team_pair(tmp_path)
    _open_spec(ns.origin)
    assert run_sync(ns.origin, "sync", budget=None)["ok"]
    assert run_sync(ns.clone, "sync", budget=None)["ok"]
    # Listed and unpushed: open.
    decisions.settle_decision(ns.clone, "spec", "approve", {}, "", "s")
    assert decision_read(ns.clone, "spec")["status"] == "open"
    assert decisions.decision_status(ns.clone, "spec") == "open"
    # The remote's head holds an older, open record: still open.
    hook(ns.bare, "pre-receive", "exit 1")
    assert decisions.decision_status(ns.clone, "spec") == "open"
    (ns.bare / "hooks" / "pre-receive").unlink()
    # Published: approved.
    assert run_sync(ns.clone, "sync", budget=None)["ok"]
    assert decisions.decision_status(ns.clone, "spec") == "approved"


def test_blind(tmp_path, monkeypatch):
    """5.1: the clone record corrupt at a decision read is ``StoreCorrupt``
    naming it; a sweep that cannot measure — git failing, the file gone —
    leaves the id listed."""
    ns = _team_pair(tmp_path)
    _open_spec(ns.origin)
    assert run_sync(ns.origin, "sync", budget=None)["ok"]
    assert run_sync(ns.clone, "sync", budget=None)["ok"]
    decisions.settle_decision(ns.clone, "spec", "approve", {}, "", "s")
    # The file gone from the mount: stays listed, no raise.
    rel = ns.clone / ".factory" / "cycles" / _cycle(ns.origin) / "decisions" / "spec.json"
    kept = rel.read_bytes()
    rel.unlink()
    assert decisions.published(ns.clone, head=_bare_head(ns.bare)) == []
    assert sorted(unpublished_ids(ns.clone)) == [f"spec@{_cycle(ns.origin)}"]
    rel.write_bytes(kept)
    # Git failing: stays listed, no raise.
    def broken_git(cwd, *args, **kwargs):
        raise RuntimeError("git is gone")

    monkeypatch.setattr("vsdd.state.gitrun.git", broken_git)
    assert decisions.published(ns.clone, head=_bare_head(ns.bare)) == []
    monkeypatch.undo()
    # The corrupt clone record at a decision read: StoreCorrupt naming it.
    path = ns.clone / ".factory" / "local" / "clone.json"
    corrupt = path.read_bytes()
    path.write_bytes(b"{ not json")
    with pytest.raises(StoreCorrupt):
        decision_read(ns.clone, "spec")
    path.write_bytes(corrupt)


def test_row(tmp_path, monkeypatch):
    """The sync's finished row: one that raises is the sync's ``failed`` —
    ``ok`` false, the row named, the remedy recomputed, the ids listed
    (WR-team-records-4)."""
    ns = _team_pair(tmp_path)
    _open_spec(ns.origin)
    assert run_sync(ns.origin, "sync", budget=None)["ok"]
    assert run_sync(ns.clone, "sync", budget=None)["ok"]
    decisions.settle_decision(ns.clone, "spec", "approve", {}, "", "s")

    def raising(root, *a, **k):
        raise RuntimeError("sweep down")

    monkeypatch.setattr(decisions, "published", raising)
    answer = run_sync(ns.clone, "sync", budget=None)
    assert answer["state"] == "failed", answer
    assert answer["ok"] is False, answer
    assert "published_row" in str(answer.get("error", "")), answer
    # The remedy answers the failure and names a way on.
    assert answer.get("remedy"), answer
    assert sorted(unpublished_ids(ns.clone)) == [f"spec@{_cycle(ns.origin)}"]


def test_r0_fallback(tmp_path):
    """R0, the fallback: a sweep called with no head proves against the
    clone record's ``sync.remote_head``; with neither, nothing leaves."""
    ns = _team_pair(tmp_path)
    _open_spec(ns.origin)
    assert run_sync(ns.origin, "sync", budget=None)["ok"]
    assert run_sync(ns.clone, "sync", budget=None)["ok"]
    decisions.settle_decision(ns.clone, "spec", "approve", {}, "", "s")
    # The record is unpushed: the R0 head holds the open record, so the
    # proof fails and the id stays listed.
    assert decisions.published(ns.clone) == []
    assert sorted(unpublished_ids(ns.clone)) == [f"spec@{_cycle(ns.origin)}"]
    # Pushed by the sync, the finished row swept the id already; listed
    # again by hand, the R0 head is the proof that takes it out.
    assert run_sync(ns.clone, "sync", budget=None)["ok"]
    assert not unpublished_ids(ns.clone)
    from vsdd.state.clone import clone_update

    def mutate(record):
        record["sync"].setdefault("unpublished", []).append(f"spec@{_cycle(ns.origin)}")

    clone_update(ns.clone, mutate)
    assert decisions.published(ns.clone) == [f"spec@{_cycle(ns.origin)}"]
    assert not unpublished_ids(ns.clone)


def test_unreachable_remote(tmp_path):
    """A remote that cannot be reached at all (WR-team-records-8): the
    terminal refuses at its opening sync and writes nothing; the typed
    settle still settles and lists; ``vsdd sync`` when the remote is back
    publishes."""
    from tests.hooks.test_team_records_callers import call

    ns = _team_pair(tmp_path)
    _open_spec(ns.origin)
    assert run_sync(ns.origin, "sync", budget=None)["ok"]
    assert run_sync(ns.clone, "sync", budget=None)["ok"]
    run_git(ns.clone, "remote", "set-url", "upstream", "/nonexistent pro j é.git")
    # The terminal: the opening sync refuses, nothing written.
    code, out = person(ns.clone, "decide", "spec", "approve")
    assert code == 1, out
    assert "sync_" in out, out[-300:]
    stored = read_record(
        ns.clone / ".factory" / "cycles" / _cycle(ns.origin) / "decisions" / "spec.json",
        "decision-record",
    )
    assert stored["status"] == "open", stored
    # The typed path: the settle stands and is listed.
    code, err, rendered = call(str(ns.clone), "spec approve -- now")
    assert code == 0, err
    stored = read_record(
        ns.clone / ".factory" / "cycles" / _cycle(ns.origin) / "decisions" / "spec.json",
        "decision-record",
    )
    assert stored["status"] == "approved"
    assert _listed(ns.clone), stored
    # Back on the air: ``vsdd sync`` publishes.
    run_git(ns.clone, "remote", "set-url", "upstream", str(ns.bare))
    assert run_sync(ns.clone, "sync", budget=None)["ok"]
    assert not _listed(ns.clone)


def test_live_run(tmp_path):
    """Row 5: a settlement typed while a live run holds this clone publishes
    its record alone — the pushed commit carries the record and nothing
    else of the mount."""
    ns = _team_pair(tmp_path)
    _open_spec(ns.origin)
    assert run_sync(ns.origin, "sync", budget=None)["ok"]
    assert run_sync(ns.clone, "sync", budget=None)["ok"]
    # A live run: a run record with no ``ended`` (T-SETTLE, plan 3.2).
    from vsdd.state import runs as runs_store
    from vsdd.state.store import write_record

    record = {
        "id": "r-live-1",
        "workflow": "story",
        "subject": "S-9.01",
        "repository": "",
        "cycle": _cycle(ns.origin),
        "session": "sess-live",
        "start": "2026-12-01T09:00:00Z",
        "agents": 1,
        "parent": "",
        "stories": [],
        "request": "",
        "amendment": False,
        "ended": "",
    }
    write_record(runs_store.run_path(ns.clone, "r-live-1"), record,
                 cap=runs_store.RUN_CAP, schema="run-record")
    assert runs_store.run_live(ns.clone, "r-live-1")
    # An uncommitted change of another kind, held in the mount.
    notes = ns.clone / ".factory" / "notes.json"
    notes.write_text('{\n  "entries": []\n}\n', encoding="utf-8")
    code, out = person(ns.clone, "decide", "spec", "approve")
    assert code == 0, out
    head = _bare_head(ns.bare)
    done = subprocess.run(
        ["git", "show", "--name-only", "--format=", head],
        cwd=str(ns.bare), capture_output=True, text=True, check=True,
    )
    changed = [one for one in done.stdout.splitlines() if one.strip()]
    assert changed == [f"cycles/{_cycle(ns.origin)}/decisions/spec.json"], changed
    # The run stayed live through it: the settlement moved no run.
    assert runs_store.run_live(ns.clone, "r-live-1")


def test_sweep_and_settle_in_two_processes(tmp_path):
    """A settle caught between its list write and its record write is never
    swept (WR-team-records-3): the sweep holds ``flush.lock`` across read,
    measure and write, as the settle does across both writes. A second
    process performs the two writes of a settle inside the lock while this
    one sweeps."""
    ns = _team_pair(tmp_path)
    _open_spec(ns.origin)
    assert run_sync(ns.origin, "sync", budget=None)["ok"]
    assert run_sync(ns.clone, "sync", budget=None)["ok"]
    cycle = _cycle(ns.origin)
    rel = f"cycles/{cycle}/decisions/spec.json"
    head = _bare_head(ns.bare)  # the remote holds the open record's blob
    # The settled record, prepared: what the child's settle writes second.
    mount = ns.clone / ".factory" / rel
    open_record = read_record(mount, "decision-record")
    settled = dict(open_record, status="approved", choice="approve", values={},
                   note="", settled="2026-12-01T12:00:00Z", settled_by="terminal",
                   settled_by_session="")
    prepared = tmp_path / "settled.json"
    prepared.write_text(json.dumps(settled), encoding="utf-8")
    import vsdd

    py = Path(vsdd.__file__).parents[1]
    script = (
        "import json, sys, time\n"
        "sys.path.insert(0, sys.argv[5])\n"
        "from vsdd.state import decisions\n"
        "from vsdd.state.clone import clone_update\n"
        "from vsdd.state.store import locked, write_record\n"
        "root, head, prepared, qualified = sys.argv[1:5]\n"
        "with locked(root, 'flush.lock'):\n"
        "    def mutate(record):\n"
        "        listed = record.setdefault('sync', {}).setdefault('unpublished', [])\n"
        "        if qualified not in listed:\n"
        "            listed.append(qualified)\n"
        "        record['sync']['state'] = 'synced'\n"
        "        record['sync']['remote_head'] = head\n"
        "    clone_update(root, mutate)\n"
        "    print('listed', flush=True)\n"
        "    time.sleep(1)\n"
        "    write_record(decisions._decision_path(root, '_standing', 'spec'),\n"
        "                 json.load(open(prepared)),\n"
        "                 cap=decisions.RECORD_CAP, schema='decision-record')\n"
        "print('written', flush=True)\n"
    )
    import os

    child = subprocess.Popen(
        [sys.executable, "-B", "-c", script, str(ns.clone), head, str(prepared),
         f"spec@{cycle}", str(py)],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )
    try:
        line = child.stdout.readline().decode()
        assert "listed" in line, (line, child.stderr.read().decode())
        # The sweep, against a settle that holds both writes inside the
        # lock: it waits for the lock, so it measures only after the record
        # write — against the settled bytes, which the remote does not hold
        # yet — and leaves the id listed.
        answer = decisions.published(ns.clone, head=head)
        assert answer == [], answer
    finally:
        child.wait(timeout=30)
    # The invariant: the record is settled here, and the id either stays
    # listed or the remote provably holds exactly these bytes.
    assert read_record(mount, "decision-record")["status"] == "approved"
    assert f"spec@{cycle}" in unpublished_ids(ns.clone) or (
        _blob_of(ns.bare, rel)
        == run_git(ns.clone / ".factory", "hash-object", "--", str(mount)).strip()
    )


def test_open_in_two_processes(tmp_path):
    """Two opens of one subject-less kind never share a place
    (WR-team-records-3): the child measures its place and writes inside
    ``flush.lock`` while the parent opens, and the places are distinct.
    Without the lock the parent reads the smaller state and both records
    take one place."""
    root = make_project(tmp_path)
    from .state_fixtures import open_release

    base = open_release(root, cycle="product-1")
    assert base["follows"] == 0, base
    import vsdd

    py = Path(vsdd.__file__).parents[1]
    script = (
        "import json, sys, time\n"
        "sys.path.insert(0, sys.argv[4])\n"
        "from vsdd.state import decisions\n"
        "from vsdd.state.store import locked, write_record\n"
        "root, prepared, cycle = sys.argv[1:4]\n"
        "record = json.load(open(prepared))\n"
        "with locked(root, 'flush.lock'):\n"
        "    print('holding', flush=True)\n"
        "    time.sleep(1)\n"
        "    greatest = -1\n"
        "    for _q, other in decisions.decisions_list(root, kind='release'):\n"
        "        place = other.get('follows')\n"
        "        if isinstance(place, int) and not isinstance(place, bool):\n"
        "            greatest = max(greatest, place)\n"
        "    record['follows'] = greatest + 1\n"
        "    write_record(decisions._decision_path(root, cycle, 'release.child'),\n"
        "                 record,\n"
        "                 cap=decisions.RECORD_CAP, schema='decision-record')\n"
        "print('placed', record['follows'], flush=True)\n"
    )
    import os

    child_record = dict(base, id="release.child", opened="2026-12-01T12:00:00Z")
    child_record.pop("spec", None)
    prepared = tmp_path / "child.json"
    prepared.write_text(json.dumps(child_record), encoding="utf-8")
    child = subprocess.Popen(
        [sys.executable, "-B", "-c", script, str(root), str(prepared), "product-1",
         str(py)],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )
    try:
        line = child.stdout.readline().decode()
        assert "holding" in line, (line, child.stderr.read().decode())
        # The parent's open: with the lock it waits for the child's write
        # and reads its place; without it the parent's read races the
        # child's write and both take one place.
        opened = open_release(root, cycle="product-1", packet="# Released again\n")
        child_lines = [child.stdout.readline().decode() for _ in range(1)]
    finally:
        child.wait(timeout=30)
    assert child.returncode == 0, child.stderr.read().decode()
    child_follows = int(child_lines[-1].split()[-1])
    assert child_follows == 1, child_lines
    assert opened["follows"] == 2, opened


def _listed(root) -> list:
    from vsdd.state.clone import clone_read

    record = clone_read(root)
    return list(((record or {}).get("sync") or {}).get("unpublished") or [])


def test_list_failure_settles_nothing(tmp_path):
    """5.1: a fault of the list write is the refusal, and nothing is
    settled — the list is written before the record (5.2)."""
    root = make_project(tmp_path)
    from .state_fixtures import open_release
    from ._repo import set_keys

    set_keys(root, "team", enabled=True)  # team use on, clone record absent
    open_release(root, cycle="product-1")
    from vsdd.state.store import StoreRefused

    with pytest.raises(StoreRefused) as exc:
        decisions.settle_decision(root, "release", "approve", {}, "", "s",
                                  person="A Person <a@example.test>",
                                  clone="0123456789abcdef")
    assert exc.value.code == "no_record", exc.value
    stored = read_record(
        root / ".factory" / "cycles" / "product-1" / "decisions" / "release.json",
        "decision-record",
    )
    assert stored["status"] == "open", stored
