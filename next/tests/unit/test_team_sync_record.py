"""The clone record's update and cap (plan team-sync 3.4 ``clone_update``;
``r`` tests)."""

from __future__ import annotations

import pytest

from vsdd.state.clone import CLONE_CAP, clone_read, clone_update
from vsdd.state.store import StoreRefused


def _record(cid: str = "5f0c2a9d81b3e746", how: str = "switched") -> dict:
    return {
        "schema": 1,
        "id": cid,
        "label": "lab",
        "created": "2026-11-29T08:00:00Z",
        "how": how,
        "sync": {
            "state": "synced", "at": "2026-11-29T08:00:00Z",
            "remote_head": "9c4888d0aa11bb22cc33dd44ee55ff6677889900",
            "ahead": 0, "unpublished": [], "unknown": [], "error": "",
        },
        "aside": [],
        "settled": [],
    }


def test_switch_record_round_trip(tmp_path):
    """r:switch — the record the sync's switch wrote updates through
    ``clone_update`` and reads back."""
    origin = tmp_path / "o"
    origin.mkdir()
    from vsdd.state.clone import clone_new

    record = clone_new(origin, how="switched", label="lab",
                       remote_head="9c4888d0aa11bb22cc33dd44ee55ff6677889900")
    assert record["how"] == "switched"
    updated = clone_update(origin, lambda rec: rec.update({"label": "renamed"}))
    assert updated["label"] == "renamed"
    assert clone_read(origin)["label"] == "renamed"


def test_update_refuses_without_record(tmp_path):
    project = tmp_path / "p"
    project.mkdir()
    with pytest.raises(StoreRefused) as excinfo:
        clone_update(project, lambda rec: None)
    assert excinfo.value.code == "no_record"


def test_over_cap_prunes_oldest_past_retention(tmp_path, monkeypatch):
    """r:cap — entries past ``state.retain_runs_days`` go first, oldest of
    the two lists together; 7,900 bytes stay, 8,100 refuse with the
    remedy."""
    origin = tmp_path / "o"
    origin.mkdir()
    from vsdd.state.clone import clone_new

    clone_new(origin, how="joined", label="lab",
              remote_head="9c4888d0aa11bb22cc33dd44ee55ff6677889900")
    fat = "x" * 900

    def grow(record):
        for index in range(9):
            record["aside"].append(
                {
                    "path": f"cycles/c/decisions/d{index}.md",
                    "kept": f"local/aside/{fat}{index}",
                    "reason": "record_changed_on_both",
                    "theirs_by": "The Remote",
                    "at": "2020-11-29T08:00:00Z",
                }
            )

    grown = clone_update(origin, grow)
    assert len(grown["aside"]) <= 9
    assert len(_bytes(origin)) <= CLONE_CAP

    def flood(record):
        # dated within retention, so none of them can prune away: the cap
        # refuses with the remedy, the pruning never rescues the write
        for index in range(30):
            record["settled"].append(
                {"commit": f"{index:040x}", "carried": [], "request": fat * 3,
                 "accepted": True, "at": "2100-11-29T08:00:00Z"}
            )

    # the flood of 30 fat entries is over the cap, always: the refusal is
    # exact, code and remedy (finding WR-team-sync-12: `if refused is not
    # None` accepted the happy path)
    with pytest.raises(StoreRefused) as excinfo:
        clone_update(origin, flood)
    assert excinfo.value.code == "over_cap"
    assert "delete what you have dealt with" in str(excinfo.value)
    assert ".factory/local/aside/" in str(excinfo.value)


def _bytes(origin) -> bytes:
    return (origin / ".factory" / "local" / "clone.json").read_bytes()


def test_over_cap_refuses_before_anything_moves(tmp_path):
    """r:cap through the sync (finding WR-team-sync-3): the record's new
    aside entry is judged with the cap before the fast-forward — over the
    cap the sync is refused with the remedy and neither the mount nor the
    remote moves."""
    import json as _json
    import subprocess as _subprocess

    from tests.unit._fresh_repo import F
    from tests.unit._team_sync import pair
    from vsdd.state.sync import sync

    def _git(root, *args):
        return _subprocess.run(["git", *args], cwd=root, check=True,
                               capture_output=True, text=True).stdout.strip()

    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    import io

    from vsdd.cli import dispatch

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(ns.clone), "init"], stdout=out, stderr=err,
        stdin_tty=True, environ={"HOME": str(ns.clone)},
    )
    assert code == 0, err.getvalue()
    joined = sync(ns.clone, "sync")
    assert joined["state"] == "synced", joined["error"]

    # both sides change one code-class record: the combine sets B's
    # version aside. The record carries the cycle schema's required fields,
    # so each side's own flush takes it.
    cycle = {"id": "c1", "kind": "feature", "title": "t", "route": "r",
             "opened": "2026-11-30T00:00:00Z", "baseline": "", "request": ""}
    for clone, own in ((ns.origin, "a"), (ns.clone, "b")):
        folder = clone / ".factory" / "cycles" / "c1"
        folder.mkdir(parents=True, exist_ok=True)
        body = dict(cycle, title=f"t-{own}")
        (folder / "cycle.json").write_text(_json.dumps(body), encoding="utf-8")
    assert sync(ns.origin, "sync")["state"] == "synced"

    # seed B's record with entries that cannot be pruned, just under the cap
    future = "2100-01-01T00:00:00Z"
    record_path = ns.clone / ".factory" / "local" / "clone.json"

    def grow_one(record):
        record.setdefault("settled", []).append(
            {"commit": f"{len(record['settled']):040x}", "carried": [],
             "request": "u" * 300, "accepted": True, "at": future}
        )

    from vsdd.state.clone import clone_update

    for _ in range(60):
        clone_update(ns.clone, grow_one)
        if record_path.stat().st_size >= 7900:
            break
    size = record_path.stat().st_size
    assert size < 8000, size  # still under the cap on the way in

    remote_before = _git(ns.bare, "rev-parse", F)
    answer = sync(ns.clone, "sync")
    assert answer["state"] == "refused", (answer["state"], answer["error"])
    assert "over its cap" in answer["error"], answer["error"]
    assert ".factory/local/aside/" in answer["error"]
    # nothing moved: the remote stands and the mount keeps B's own version
    assert _git(ns.bare, "rev-parse", F) == remote_before
    assert _json.loads(
        (ns.clone / ".factory" / "cycles" / "c1" / "cycle.json").read_text(encoding="utf-8")
    )["title"] == "t-b"


def test_record_entries_dedupe_by_kept_and_commit(tmp_path):
    """C2-1 — the sync's entry writes find an entry by its ``kept`` (and a
    settled entry by its ``commit``), never by the whole entry, whose
    ``at`` is new on every run (5.2)."""
    from vsdd.state.clone import clone_new, clone_read
    from vsdd.state.sync import _record_entries

    origin = tmp_path / "o"
    origin.mkdir()
    clone_new(origin, how="joined", label="lab",
              remote_head="9c4888d0aa11bb22cc33dd44ee55ff6677889900")
    entry = {
        "path": "cycles/c1/cycle.json", "commit": "1" * 40,
        "who": "the remote's", "kept": "local/aside/x-y/00-cycle.json",
        "reason": "record_changed_on_both", "theirs_by": "R",
        "at": "2026-11-30T00:00:00Z",
    }
    settled = [{"commit": "2" * 40, "carried": [], "request": "", "accepted": True,
                "at": "2026-11-30T00:00:00Z"}]
    state, error = _record_entries(origin, [dict(entry)], [dict(settled[0])], [])
    assert (state, error) == ("", ""), error
    # the same kept and commit arrive again, stamped anew: no doubling
    again = dict(entry, at="2026-11-30T01:00:00Z")
    settled_again = [dict(settled[0], at="2026-11-30T01:00:00Z")]
    state, error = _record_entries(origin, [again], settled_again, [])
    assert (state, error) == ("", ""), error
    record = clone_read(origin)
    assert len(record["aside"]) == 1, record["aside"]
    assert len(record["settled"]) == 1, record["settled"]


def test_record_entries_answer_by_the_refusal_code(tmp_path, monkeypatch):
    """C2-2 — the entry writes' refusal is the code's: over the cap the
    pruning remedy, a record that fails its schema is ``failed`` with the
    schema's detail, and a record that is gone is refused with M-NOREC —
    one message no longer serves every code."""
    import vsdd.state.clone as clone_module
    from vsdd.state.clone import clone_new
    from vsdd.state.store import StoreRefused

    origin = tmp_path / "o"
    origin.mkdir()
    clone_new(origin, how="joined", label="lab",
              remote_head="9c4888d0aa11bb22cc33dd44ee55ff6677889900")
    from vsdd.state.sync import M_NOREC, _record_entries

    def schema_invalid(project, mutate, **kwargs):
        raise StoreRefused(
            "schema_invalid", "clone.json: fails clone: additional property 'junk'"
        )

    monkeypatch.setattr(clone_module, "clone_update", schema_invalid)
    state, error = _record_entries(origin, [{"path": "p", "kept": "local/aside/a"}], [], [])
    assert state == "failed", (state, error)
    assert "fails clone" in error and "over its cap" not in error

    def no_record(project, mutate, **kwargs):
        raise StoreRefused("no_record", "clone.json is not there")

    monkeypatch.setattr(clone_module, "clone_update", no_record)
    state, error = _record_entries(origin, [{"path": "p", "kept": "local/aside/a"}], [], [])
    assert state == "refused" and error == M_NOREC, (state, error)
