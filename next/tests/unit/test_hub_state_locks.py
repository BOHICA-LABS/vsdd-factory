"""Locks at a hub (plan widen/wave-4/hub-state.md 3.5, D5; the ``l`` rows
of section 7): two members build at once, a hub-level run holds every
scope, ``lock_join``'s states, and a kill inside ``lock_join`` leaves one
scope held and the run released or joined on re-entry (5.2)."""

from __future__ import annotations

import pytest

from tests.unit.hub_project import make_hub


def _store(hub):
    from vsdd.state import locks

    return locks


def _begin(hub, scope, *, workflow="survey", subject="s"):
    from vsdd.state.locks import run_begin

    return run_begin(
        hub, scope=scope, workflow=workflow, subject=subject,
        session="sess-main", cycle="_standing",
    )


def _run(hub, scope):
    from vsdd.state.locks import lock_entries

    for entry in lock_entries(hub):
        if entry.get("scope") == scope:
            return entry
    raise AssertionError(f"no entry for {scope}")


def test_l_scopes(tmp_path):
    """Row 6: ``wave --repo api`` and ``wave --repo web`` at once; a hub-level
    ``plan`` beside them is refused with the holder."""
    hub = make_hub(tmp_path)
    from vsdd.state import hub as SH
    from vsdd.state.locks import run_begin

    api = SH.site(hub, "api")
    web = SH.site(hub, "web")
    top = SH.site(hub, "")
    api_scopes = SH.scopes(hub, api)
    web_scopes = SH.scopes(hub, web)
    assert len(api_scopes) == 1 and api_scopes != web_scopes
    first = run_begin(
        hub, scope=api_scopes[0], workflow="wave", subject="W-01",
        session="sess-a", cycle="c-1",
    )
    assert first["ok"] and first["entered"] == "new"
    second = run_begin(
        hub, scope=web_scopes[0], workflow="wave", subject="W-01",
        session="sess-b", cycle="c-1",
    )
    assert second["ok"]  # two members build at once
    # the hub level's scopes are the hub's own and every member's
    all_scopes = SH.scopes(hub, top)
    assert len(all_scopes) == 3
    blocked = run_begin(
        hub, scope=all_scopes[0], workflow="spec", subject="",
        session="sess-c", cycle="c-1",
    )
    assert blocked["ok"]  # the hub's own scope is free
    joined = run_begin(
        hub, scope=all_scopes[1], workflow="spec", subject="",
        session="sess-c", cycle="c-1",
    )
    assert not joined["ok"]  # api's scope is held
    holder = joined["holder"]
    assert holder.get("scope") == api_scopes[0]


def test_l_join(tmp_path):
    """3.5's states of ``lock_join``: free, ended-holder, this run's, stale,
    live-another's — all judged before one is written."""
    hub = make_hub(tmp_path)
    from vsdd.state import hub as SH
    from vsdd.state.locks import (
        StoreRefused,
        lock_entries,
        run_begin,
    )

    top = SH.site(hub, "")
    scopes = SH.scopes(hub, top)
    begun = run_begin(
        hub, scope=scopes[0], workflow="spec", subject="",
        session="sess-main", cycle="_standing",
    )
    assert begun["ok"]
    run_id = begun["run"]["id"]

    # the first scope was taken by run_begin; the rest join now
    joined = _join(hub, run_id, scopes[1:])
    assert joined["ok"] and sorted(joined["taken"]) == sorted(scopes[1:])
    # this run's again: kept, no second entry
    again = _join(hub, run_id, scopes[1:])
    assert again["ok"] and again["taken"] == []
    entries = [e for e in lock_entries(hub) if e["scope"] == scopes[1]]
    assert len(entries) == 1
    # a live holder of another run: refused with nothing written
    other = run_begin(
        hub, scope=scopes[1].split(":")[0] + ":other",
        workflow="wave", subject="w", session="sess-other", cycle="c",
    )
    assert other["ok"]
    live_scope = scopes[1].split(":")[0] + ":other"
    failed = _join(hub, run_id, [live_scope])
    assert not failed["ok"]
    assert failed["holder"]["run"] == other["run"]["id"]
    # a run that holds no entry at all is not_holder
    with pytest.raises(StoreRefused):
        _join(hub, "run-nope", [scopes[2]])


def _join(hub, run_id, scopes):
    from vsdd.state import locks

    return locks.lock_join(hub, run_id, scopes)


def test_l_join_judged_before_written(tmp_path):
    """WR-hub-state-8: every scope is judged before one is written, and a
    stale holder is taken over only after the judging refused nothing —
    ``[stale, live]`` leaves the stale run alive and writes nothing;
    ``[stale, free]`` takes both; an ended holder's lingering entry is
    taken. The breaks: write before judging; take over in the loop."""
    hub = make_hub(tmp_path)
    from vsdd.state.locks import lock_entries, run_begin
    from vsdd.state.runs import run_end, run_read

    a, b, c = ("hub:judge-a", "hub:judge-b", "hub:judge-c")
    begun = run_begin(hub, scope=a, workflow="spec", subject="",
                      session="sess-main", cycle="_standing")
    run_id = begun["run"]["id"]

    # judge-b: a stale holder; judge-c: a live holder of another run
    stale = run_begin(hub, scope=b, workflow="wave", subject="w",
                      session="sess-old", cycle="c")
    _age_seen(hub, b, minutes=120)
    live = run_begin(hub, scope=c, workflow="wave", subject="w",
                     session="sess-other", cycle="c")
    stale_run = stale["run"]["id"]

    # [stale, live]: refused, and the stale run is NOT taken over first
    failed = _join(hub, run_id, [b, c])
    assert not failed["ok"]
    assert failed["holder"]["scope"] == c
    assert run_read(hub, stale_run).get("ended", "") == ""
    # nothing was written: b still holds its own entry, untouched
    assert _run(hub, b)["run"] == stale_run
    assert _run(hub, c)["run"] == live["run"]["id"]
    assert [e["scope"] for e in lock_entries(hub)].count(a) == 1

    # [stale, free]: the take-over runs now, both scopes join
    run_end(hub, live["run"]["id"])
    joined = _join(hub, run_id, [b, c])
    assert joined["ok"]
    assert sorted(joined["taken"]) == [b, c]
    assert stale_run in joined["ended"]
    assert run_read(hub, stale_run).get("ended", "")

    # an ended holder's lingering entry is taken, the run id in `ended`
    gone = run_begin(hub, scope="hub:judge-d", workflow="wave", subject="w",
                     session="sess-gone", cycle="c")
    run_end(hub, gone["run"]["id"])
    once_more = _join(hub, run_id, ["hub:judge-d"])
    assert once_more["ok"] and once_more["taken"] == ["hub:judge-d"]
    assert gone["run"]["id"] in once_more["ended"]


def _age_seen(hub, scope: str, *, minutes: int) -> None:
    """Push the entry's ``seen`` stamp back: the holder turns stale."""
    import time

    from vsdd.state import locks
    from vsdd.state.locks import lock_entries, locked
    from vsdd.state.store import parse_time

    with locked(hub, "lock.flock", wait=3.0):
        entries = lock_entries(hub)
        for entry in entries:
            if entry.get("scope") == scope:
                stamp = parse_time(entry.get("seen", "")) - minutes * 60
                entry["seen"] = time.strftime(
                    "%Y-%m-%dT%H:%M:%SZ", time.gmtime(stamp)
                )
        locks._write_entries(hub, entries)


def test_l_kill(tmp_path):
    """5.2: a kill inside ``lock_join`` after the first scope's write leaves
    one scope held; the same survey re-enters and joins."""
    hub = make_hub(tmp_path)
    from vsdd.state import hub as SH
    from vsdd.state import locks
    from vsdd.state.locks import locked, lock_entries

    top = SH.site(hub, "")
    scopes = SH.scopes(hub, top)
    begun = locks.run_begin(
        hub, scope=scopes[0], workflow="spec", subject="",
        session="sess-main", cycle="_standing",
    )
    run_id = begun["run"]["id"]
    # simulate the kill: write only the first extra scope
    with locked(hub, "lock.flock", wait=3.0):
        entries = lock_entries(hub)
        entries.append(
            {"scope": scopes[1], "run": run_id, "workflow": "spec",
             "subject": "", "session": "sess-main",
             "taken": _stamp(), "seen": _stamp()}
        )
        locks._write_entries(hub, entries)
    held = [e["scope"] for e in lock_entries(hub)]
    assert scopes[1] in held and scopes[2] not in held
    # re-entry completes the join
    joined = _join(hub, run_id, scopes[1:])
    assert joined["ok"]
    assert scopes[2] in [e["scope"] for e in lock_entries(hub)]


def _stamp():
    from vsdd.state.store import now as now_stamp

    return now_stamp()


def test_l_pick_scopes_hotfix(tmp_path):
    """WR-hub-state-6: the scopes come from the cycle the run picked — a
    hotfix cycle's scope names the hotfix branch, at a member and in a
    single project. The break: the standing cycle's estimate instead."""
    hub = make_hub(tmp_path)
    from types import SimpleNamespace

    from vsdd.state import hub as SH
    from vsdd.state.cycles import cycle_write
    from vsdd.state.surveys import steps as steps_mod

    cycle_write(hub, {"id": "hotfix-1.2.1", "kind": "hotfix",
                      "title": "Hotfix 1.2.1", "request": "brief",
                      "route": "hotfix", "opened": "2026-12-03T00:00:00Z",
                      "baseline": ""})
    for name in ("", "api"):
        ctx = SimpleNamespace(root=hub, site=SH.site(hub, name),
                              cycle="hotfix-1.2.1",
                              frame=SimpleNamespace(lock=True))
        steps_mod._pick_scopes(ctx)
        assert ctx.scopes, ctx.scopes
        assert "hotfix/1.2.1" in ctx.scopes[0], ctx.scopes
        if name:
            assert ctx.scopes[0].startswith("api:")
