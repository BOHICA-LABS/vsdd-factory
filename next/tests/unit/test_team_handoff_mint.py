"""The mint inside a sync (plan widen/wave-5/team-handoff.md 7, the ``m``
row): the race and the lost answer, the digest, the rules for a caller,
and the tie with ``_write_story``; D33-16's parts 1 to 4."""

from __future__ import annotations

import inspect

import pytest

from tests.unit.test_team_handoff_support import (  # noqa: F401
    CYCLE, STORY, git,
)
# team_pair is the fixture the tests are parametrized with, read from its
# one home (the shared conftest of tests/unit is gone,
# WR-team-handoff-C2-1: the re-import reads as a redefinition to ruff)
from tests.unit.test_team_handoff_support import team_pair  # noqa: F401, F811


def test_m_race_gives_two_ids_on_two_clones(team_pair):  # noqa: F811
    """Row 3 with two clones and no stub (WR-team-handoff-2): the second
    clone's sync has run when the first clone's push lands — the race a
    real window gives — and its push is answered a lost race, so it
    repeats from the sync with the number taken again: two ids, one file
    each on the remote, no clash."""
    from tests.unit._team_claims import catch_up
    from vsdd.state import minting
    from vsdd.state.sync import sync as run_sync

    ns = team_pair
    # B is synced at the head the race starts from
    catch_up(ns.clone)
    assert run_sync(ns.clone, "mint")["state"] == "synced"
    done = {}

    def render_second(ident: str):
        # the other clone's whole mint lands in the window between this
        # round's sync and this push: the remote moves under the lease
        if not done:
            done["other"] = minting.mint(ns.origin, "story", "0",
                                         {"title": "two"}, _render_ok,
                                         run="r-first")
            assert done["other"]["state"] == "minted", done["other"]
        return (f".factory/stories/E-0/{ident}.md",
                _story_text(ident).encode("utf-8"))

    second = minting.mint(ns.clone, "story", "0", {"title": "two"},
                          render_second, run="r-second")
    assert second["ok"] is True and second["state"] == "minted", second
    other = done["other"]
    assert other["id"] != second["id"], (other, second)
    # every file is on the remote: the loser's retry published its own
    from vsdd.state.mount import STATE_BRANCH

    files = git(ns.bare, "ls-tree", "-r", "--name-only",
                f"refs/heads/{STATE_BRANCH}", "--", "stories/E-0")
    names = sorted(line for line in files.splitlines() if line)
    assert len(names) == 2, names
    assert {other["id"], second["id"]} == {
        line.split("/")[-1][:-(len(".md"))] for line in names}, names


def _story_text(ident: str) -> str:
    return "\n".join([
        "---", f"id: {ident}", 'title: "Minted"', "status: draft",
        'cycle: "c-1"', "kind: fix", "priority: P1", "criticality: medium",
        "contracts: []", "---", "", "## Acceptance criteria", "",
        "### AC-1 (BC-1.00.001)", "", "Works.", "",
    ]) + "\n"


def test_m_lost_the_same_request_is_answered_once(team_pair):  # noqa: F811
    """A push whose answer is lost: ``{commit, request}`` joins
    ``sync.unknown``; the next command's sync settles it; the same request
    is given its id back, another request mints."""
    from vsdd.state import minting
    from vsdd.state.clone import clone_read
    from vsdd.state.sync_push import push_commit

    ns = team_pair
    real_push = push_commit

    def pushing_then_unknown(root, commit, *, built_on, remote, timeout):
        done = real_push(root, commit, built_on=built_on, remote=remote,
                         timeout=timeout)
        if done["verdict"] == "accepted":
            return {"verdict": "unknown", "remote_head": done["remote_head"],
                    "error": "the answer was lost"}
        return done

    def render_one(ident: str):
        return (f".factory/stories/E-0/{ident}.md",
                _story_text(ident).encode("utf-8"))

    from vsdd.state import sync_push

    ns.origin_patch = None
    saved = sync_push.push_commit
    sync_push.push_commit = pushing_then_unknown
    try:
        lost = minting.mint(ns.origin, "story", "0", {"title": "lost"},
                            render_one)
    finally:
        sync_push.push_commit = saved
    assert lost["ok"] is False and lost["state"] == "unpushed", lost
    assert lost["commit"] and not lost["id"]
    entry = _unknown_of(ns, lost["commit"])
    assert entry, "the commit and its request are listed"
    assert entry["request"] == minting.request_digest("story", {"title": "lost"})
    # the same request again: the opening sync settles the commit and the
    # answer is the lost one's id
    again = minting.mint(ns.origin, "story", "0", {"title": "lost"},
                         render_one)
    assert again["ok"] is True and again["state"] == "recovered", again
    assert again["id"] == _id_of_remote_file(ns, lost["commit"])
    settled = clone_read(ns.origin)["settled"]
    assert not [one for one in settled
                if one.get("request") == entry["request"]], "the entry is removed"
    # another request mints as usual and leaves the entries
    before = clone_read(ns.origin)["settled"]
    other = minting.mint(ns.origin, "story", "0", {"title": "other"},
                         render_one)
    assert other["ok"] is True and other["state"] == "minted", other
    assert other["id"] != again["id"]
    assert len(clone_read(ns.origin)["settled"]) >= len(before)
    _ = ns.origin_patch


def _unknown_of(ns, commit: str) -> dict:
    from vsdd.state.clone import clone_read

    for entry in ((clone_read(ns.origin).get("sync") or {}).get("unknown") or []):
        if isinstance(entry, dict) and entry.get("commit") == commit:
            return entry
    return {}


def _id_of_remote_file(ns, commit: str) -> str:
    text = git(ns.origin / ".factory", "show", f"{commit}:"
               + _file_of(ns, commit))
    return text.split("id: ", 1)[1].split("\n", 1)[0].strip()


def _file_of(ns, commit: str) -> str:
    return git(ns.origin / ".factory", "diff-tree", "-r", "--no-renames",
               "--no-commit-id", "--name-only", "--diff-filter=A", commit).strip()


def test_m_kill_after_the_accepted_push(team_pair):  # noqa: F811
    """5.2: a kill after an accepted push leaves a file the next sync
    brings in, and ``fix_units`` serves the group from it: the arrived id
    is served, no second story is written (WR-team-handoff-15)."""
    from vsdd.state import minting
    from vsdd.state.sync_push import push_commit

    ns = team_pair
    real_push = push_commit

    def pushing_then_die(root, commit, *, built_on, remote, timeout):
        done = real_push(root, commit, built_on=built_on, remote=remote,
                         timeout=timeout)
        if done["verdict"] == "accepted":
            raise KeyboardInterrupt  # the kill, mid-mint
        return done

    def render_source(ident: str):
        text = _story_text(ident).replace(
            "contracts: []\n---",
            "contracts: []\nsource: \"code:killed\"\n---")
        return (f".factory/stories/E-0/{ident}.md", text.encode("utf-8"))

    from vsdd.state import sync_push

    saved = sync_push.push_commit
    sync_push.push_commit = pushing_then_die
    try:
        with pytest.raises(KeyboardInterrupt):
            minting.mint(ns.origin, "story", "0", {"title": "killed"},
                         render_source)
    finally:
        sync_push.push_commit = saved
    # the next sync brings the file in
    from vsdd.state.sync import sync as run_sync

    answer = run_sync(ns.origin, "sync")
    assert answer["state"] == "synced", answer["error"]
    files = git(ns.origin / ".factory", "ls-tree", "-r", "--name-only", "HEAD",
                "--", "stories/E-0")
    assert files.strip(), "the minted file arrived"
    arrived = files.splitlines()[0].split("/")[-1][:-(len(".md"))]
    # fix_units serves the group from the arrived file: its id, one story
    findings = [{"key": "code:killed", "title": "t", "severity": "high",
                 "category": "code", "scope": "unit", "owner": "implementer",
                 "location": {"path": "p", "line_start": 1, "line_end": 2},
                 "spec_ref": "BC-1.00.001", "repro": "", "observed": "o",
                 "expected": "e", "_check": "gate red"}]
    from tests.unit._team_repo import set_keys
    from vsdd.state.locks import run_begin

    set_keys(ns.origin, "team", enabled=True)
    served_run = run_begin(ns.origin, scope=f"repo:{CYCLE}", workflow="story",
                           subject=STORY, session="s-kill", cycle=CYCLE,
                           stories=[STORY])
    from vsdd.gates import fixstories

    units, lines = fixstories.fix_units(
        ns.origin, cycle=CYCLE, run=served_run["run"]["id"], origin="killed",
        groups={"code:killed": findings}, criticality="high")
    assert not lines, lines
    assert [one["id"] for one in units] == [arrived], (units, arrived)
    again = git(ns.origin / ".factory", "ls-tree", "-r", "--name-only", "HEAD",
                "--", "stories/E-0")
    assert len(again.splitlines()) == 1, again


def test_m_digest_two_days_one_title_another_title_another():
    from vsdd.state import minting

    values = {"title": "One", "criticality": "critical"}
    first = minting.request_digest("story", values)
    assert first == minting.request_digest("story", dict(values))
    assert first != minting.request_digest("story", {"title": "Another",
                                                     "criticality": "critical"})
    assert first != minting.request_digest("idea", values)
    # nothing the tool adds is in it: a nested value digests stably
    # whatever order its own keys were written in
    listy = {"findings": [{"key": "b", "title": "t"}], "kind": "fix"}
    assert minting.request_digest("story", listy) == \
        minting.request_digest("story", {"findings": [{"title": "t",
                                                       "key": "b"}],
                                         "kind": "fix"})
    # the names' order is the caller's field order: another order, another
    # request
    assert minting.request_digest("story", {"title": "One", "kind": "fix"}) != \
        minting.request_digest("story", {"kind": "fix", "title": "One"})


def test_m_paths_the_refusals(team_pair):  # noqa: F811
    """The render raises; the minted path exists; `check_text` errors; a
    kind with no `mint` cell; a group the kind refuses: `refused`, nothing
    pushed."""
    from vsdd.state import minting

    ns = team_pair
    remote_head = git(ns.origin / ".factory", "rev-parse", "HEAD")

    def render_boom(ident: str):
        raise ValueError("boom")

    boom = minting.mint(ns.origin, "story", "0", {"title": "x"}, render_boom)
    assert boom["ok"] is False and boom["state"] == "refused", boom
    assert "boom" in boom["error"]
    # the minted path exists already: the first mint lands a file, the
    # second's render returns the same rel
    first_rel = {}

    def render_twice(ident: str):
        rel = first_rel.get("rel") or f".factory/stories/E-0/{ident}.md"
        first_rel["rel"] = rel
        return rel, _story_text(ident).encode("utf-8")

    one = minting.mint(ns.origin, "story", "0", {"title": "x"}, render_twice)
    assert one["ok"] is True and one["state"] == "minted", one
    existing = minting.mint(ns.origin, "story", "0", {"title": "x"}, render_twice)
    assert existing["state"] == "refused" and "exists" in existing["error"], existing
    # a kind with no mint cell; a group the kind refuses
    no_mint = minting.mint(ns.origin, "brief", "", {}, _render_ok)
    assert no_mint["state"] == "refused", no_mint
    bad_group = minting.mint(ns.origin, "story", "", {}, _render_ok)
    assert bad_group["state"] == "refused", bad_group
    # nothing was pushed by any of them: the head is where the one minted
    # file left it
    assert git(ns.origin / ".factory", "rev-parse", "HEAD") != remote_head
    settled_head = git(ns.origin / ".factory", "rev-parse", "HEAD")
    boom_again = minting.mint(ns.origin, "story", "0", {"title": "x"},
                              render_boom)
    assert boom_again["state"] == "refused", boom_again
    assert git(ns.origin / ".factory", "rev-parse", "HEAD") == settled_head


def _render_ok(ident: str):
    return (f".factory/stories/E-0/{ident}.md", _story_text(ident).encode("utf-8"))


def test_m_kinds_the_six_pairs(team_pair):  # noqa: F811
    """3.3: `kind` and `group` are any pair `next_id` takes; two of the
    kind give two numbers."""
    from vsdd.state import minting

    ns = team_pair
    pairs = (
        ("story", "0"),
        ("epic", ""),
        ("change-request", ""),
        ("idea", ""),
        ("spike-ledger-entry", ""),
        ("review-report", "2026-12-03-code"),
    )
    for kind, group in pairs:
        one = minting.mint(ns.origin, kind, group, {"title": "k"},
                           _render_kind)
        assert one["ok"] is True and one["state"] == "minted", (kind, one)
        two = minting.mint(ns.origin, kind, group, {"title": "k again"},
                           _render_kind)
        assert two["ok"] is True and two["state"] == "minted", (kind, two)
        assert two["id"] != one["id"]


_TEXTS = {
    "epic": "---\nid: {i}\ntitle: \"Epic\"\nstatus: open\ncycle: \"c-1\"\n---\n",
    "change-request": "---\nid: {i}\ntitle: \"CR\"\nstatus: queued\n---\n",
    "idea": "---\nid: {i}\ntitle: \"Idea\"\nstatus: proposed\n---\n",
    "spike-ledger-entry": "---\nid: {i}\nquestion: \"q\"\n---\n",
}


def _render_kind(ident: str):
    from vsdd.state.artifacts import path_for

    template = _TEXTS.get(_kind_name(ident))
    if template is not None:
        rel = _rel_of(ident)
        return rel, template.format(i=ident).encode("utf-8")
    if ident[0].isdigit():  # a review report: the raw kind's file
        return f".factory/reviews/{ident}.md", "content\n".encode("utf-8")
    _kind, rel = path_for(ident)
    return rel, _story_text(ident).encode("utf-8")


def _kind_name(ident: str) -> str:
    return {"CR": "change-request", "ID": "idea", "SP": "spike-ledger-entry",
            "E": "epic"}.get(ident.split("-", 1)[0], "")


def _rel_of(ident: str):
    from vsdd.state.artifacts import path_for

    hit = path_for(ident)
    return hit[1] if hit else f".factory/reviews/{ident}.md"


def test_m_render_refuses_and_lock_order(team_pair):  # noqa: F811
    """The render's exception is `refused` with its text, nothing pushed;
    a caller that holds `flush.lock` is refused and starts no sync."""
    from vsdd.state import minting
    from vsdd.state.store import holds, locked

    ns = team_pair
    head = git(ns.origin / ".factory", "rev-parse", "HEAD")
    refused = minting.mint(ns.origin, "story", "0", {"title": "x"},
                           _render_raises)
    assert refused["ok"] is False and refused["state"] == "refused", refused
    assert "the render refuses" in refused["error"]
    assert git(ns.origin / ".factory", "rev-parse", "HEAD") == head
    # the lock order: mint under flush.lock is refused, no sync started
    with locked(ns.origin, "flush.lock"):
        assert holds(ns.origin, "flush.lock") is True
        answer = minting.mint(ns.origin, "story", "0", {"title": "y"},
                              _render_ok)
        assert answer["state"] == "refused", answer
        assert "flush.lock" in answer["error"]
    assert git(ns.origin / ".factory", "rev-parse", "HEAD") == head


def _render_raises(ident: str):
    raise ValueError("the render refuses")


def test_m_same_text_the_tie_with_write_story(team_pair):  # noqa: F811
    """RR P4's tie (RESOLUTIONS-records.md P4, the unit synced second):
    `_minted` takes every parameter `_write_story` takes
    (`inspect.signature`), and one group served with team use off and on
    gives one id and the same bytes. The member's leg: one more group, of
    a key of its own, served with `repo="api"` the same way — one id, the
    same bytes, and the line `repo: api` directly after the line `kind:`
    in both files."""
    from vsdd.gates import fixstories

    parameters = set(inspect.signature(fixstories._write_story).parameters)
    minted = set(inspect.signature(fixstories._minted).parameters)
    assert parameters <= minted, parameters - minted
    # one group, team use off: the file through the locked block, served in
    # a solo project (no clone record there; WB-team-handoff-3, team-claims'
    # guard, refuses a minted story's write on a clone that carries one)
    ns = team_pair
    findings = [{"key": "code:a", "title": "t", "severity": "high",
                 "category": "code", "scope": "unit", "owner": "implementer",
                 "location": {"path": "p", "line_start": 1, "line_end": 2},
                 "spec_ref": "BC-1.00.001", "repro": "", "observed": "o",
                 "expected": "e", "_check": "gate red"}]
    groups = {"code:a": findings}
    from tests.unit import story_ready
    from tests.unit._team_repo import set_keys
    from vsdd.state.locks import run_begin

    solo = story_ready.make_project(ns.origin.parent / "solo")
    set_keys(solo, "team", enabled=False)
    offline_run = run_begin(solo, scope=f"repo:{CYCLE}", workflow="story",
                            subject=STORY, session="s-off", cycle=CYCLE,
                            stories=[STORY])
    offline_units, offline_lines = fixstories.fix_units(
        solo, cycle=CYCLE, run=offline_run["run"]["id"], origin="offline",
        groups=groups, criticality="high")
    assert not offline_lines, offline_lines
    # the same group, team use on: the mint inside a sync
    online_run = run_begin(ns.origin, scope=f"repo:{CYCLE}", workflow="story",
                           subject=STORY, session="s-on", cycle=CYCLE,
                           stories=[STORY])
    online_units, online_lines = fixstories.fix_units(
        ns.origin, cycle=CYCLE, run=online_run["run"]["id"], origin="offline", groups={
            "code:a": [dict(one) for one in findings]},
        criticality="high")
    assert not online_lines, online_lines
    assert len(offline_units) == 1 and len(online_units) == 1
    offline_id = offline_units[0]["id"]
    online_id = online_units[0]["id"]
    assert offline_id == online_id, "one id for the one group"
    offline_text = (solo / ".factory" / "stories" / "E-0"
                    / f"{offline_id}.md").read_text(encoding="utf-8")
    online_text = (ns.origin / ".factory" / "stories" / "E-0"
                   / f"{online_id}.md").read_text(encoding="utf-8")
    assert offline_text == online_text, "one id and the same bytes"
    # the member's leg (RESOLUTIONS-records.md P4): one more group, of a key
    # of its own (a group with the first leg's key is found by its source
    # and mints nothing), served with repo="api" in the same two projects
    member = [dict(one, key="code:member") for one in findings]
    member_offline_run = run_begin(solo, scope=f"repo:{CYCLE}", workflow="story",
                                   subject=STORY, session="s-off", cycle=CYCLE,
                                   stories=[STORY])
    member_offline_units, member_offline_lines = fixstories.fix_units(
        solo, cycle=CYCLE, run=member_offline_run["run"]["id"], origin="offline",
        groups={"code:member": [dict(one) for one in member]},
        criticality="high", repo="api")
    assert not member_offline_lines, member_offline_lines
    member_online_run = run_begin(ns.origin, scope=f"repo:{CYCLE}", workflow="story",
                                  subject=STORY, session="s-on", cycle=CYCLE,
                                  stories=[STORY])
    member_online_units, member_online_lines = fixstories.fix_units(
        ns.origin, cycle=CYCLE, run=member_online_run["run"]["id"], origin="offline",
        groups={"code:member": [dict(one) for one in member]},
        criticality="high", repo="api")
    assert not member_online_lines, member_online_lines
    assert len(member_offline_units) == 1 and len(member_online_units) == 1
    member_offline_id = member_offline_units[0]["id"]
    member_online_id = member_online_units[0]["id"]
    assert member_offline_id == member_online_id, "one id for the one group"
    member_offline_text = (solo / ".factory" / "stories" / "E-0"
                           / f"{member_offline_id}.md").read_text(encoding="utf-8")
    member_online_text = (ns.origin / ".factory" / "stories" / "E-0"
                          / f"{member_online_id}.md").read_text(encoding="utf-8")
    assert member_offline_text == member_online_text, "one id and the same bytes"
    # the repo line stands directly after the kind line (RESOLUTIONS-hub.md
    # P8), in both files: the two lines' order, not only the word
    for text in (member_offline_text, member_online_text):
        rows = text.splitlines()
        kind_at = rows.index("kind: fix")
        assert rows[kind_at + 1] == "repo: api", rows[:kind_at + 3]
    assert "repo" in minted


def test_m_bound_run_writes_a_different_story(team_pair):  # noqa: F811
    """The intent of the guard's case 2 (WB-team-handoff-3): a bound story
    run may write a minted story (S-0.01) it does not name — the bound
    check is the different story's."""
    from tests.unit._team_repo import set_keys
    from vsdd.state import claims
    from vsdd.state.cycles import closure_update
    from vsdd.state.locks import run_begin
    from vsdd.state.store import write_record

    ns = team_pair
    set_keys(ns.origin, "team", enabled=True)
    run_begin(ns.origin, scope=f"repo:{CYCLE}", workflow="story",
              subject=STORY, session="s-bind", cycle=CYCLE, stories=[STORY])
    claims.bind(ns.origin, ns.run_id)
    target = (ns.origin / ".factory" / "cycles" / CYCLE / "units"
              / "story.S-0.01.json")
    write_record(target, {
        "schema": 1, "workflow": "story", "subject": "S-0.01", "cycle": CYCLE,
        "state": "open", "stages": {},
    }, cap=16000, schema="closure-record")
    assert target.exists(), "the bound run wrote the other story's unit"
    _ = closure_update


def test_m_busy_when_a_child_holds_the_sync_lock(team_pair, monkeypatch):  # noqa: F811
    """Another process holds ``sync.lock`` through the wait: the mint
    answers ``busy`` and never raises, and nothing was pushed
    (WR-team-handoff-5, part 3 of WR-team-handoff-10)."""
    import subprocess
    import sys

    from vsdd.state import minting as minting_module

    ns = team_pair
    monkeypatch.setattr(minting_module, "MINT_WAIT", 1.0)
    head = git(ns.origin / ".factory", "rev-parse", "HEAD")
    lock_path = ns.origin / ".factory" / "local" / "sync.lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    child = subprocess.Popen(
        [sys.executable, "-B", "-c",
         "import fcntl, sys\n"
         "f = open(sys.argv[1], 'a+')\n"
         "fcntl.flock(f, fcntl.LOCK_EX)\n"
         "print('held', flush=True)\n"
         "sys.stdin.read()\n",
         str(lock_path)],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    try:
        line = child.stdout.readline()
        assert line.strip() == "held", line
        # the lock is another PROCESS's: this thread's read of the table
        # is empty, so the mint really waits
        assert minting_module.on(ns.origin) is True
        answer = minting_module.mint(ns.origin, "story", "0", {"title": "b"},
                                     _render_ok)
        assert answer["ok"] is False and answer["state"] == "busy", answer
        assert "sync.lock" in answer["error"], answer["error"]
        assert answer["remedy"], answer
        assert git(ns.origin / ".factory", "rev-parse", "HEAD") == head
    finally:
        # the child holds the lock until the parent closes its stdin
        # (WR-team-handoff-C2-5: no race against a fixed sleep)
        if child.stdin:
            child.stdin.close()
        child.wait(timeout=10)


def test_m_off_answers_off_and_does_nothing(team_pair):  # noqa: F811
    """Team use off on a clone that carries a clone record: `off`, and
    nothing is done (WR-team-handoff-10 part 2)."""
    from tests.unit._team_repo import set_keys
    from vsdd.state import minting

    ns = team_pair
    head = git(ns.origin / ".factory", "rev-parse", "HEAD")
    set_keys(ns.origin, "team", enabled=False)
    answer = minting.mint(ns.origin, "story", "0", {"title": "off"},
                          _render_ok)
    assert answer["ok"] is False and answer["state"] == "off", answer
    assert git(ns.origin / ".factory", "rev-parse", "HEAD") == head
    assert not (ns.origin / ".factory" / "stories" / "E-0").exists()


def test_m_verdict_states_are_mapped(team_pair, monkeypatch):  # noqa: F811
    """A push verdict that is no race and no loss names the mint's state:
    `missing` and `rewritten` by their names, every other `refused`
    (WR-team-handoff-10 part 4)."""
    from vsdd.state import minting
    from vsdd.state import sync_push

    ns = team_pair
    for verdict, state in (("missing", "missing"), ("rewritten", "rewritten"),
                           ("declined", "refused")):
        def fake_push(root, commit, *, built_on, remote, timeout,
                      _verdict=verdict):
            return {"verdict": _verdict, "remote_head": "", "error": "x"}

        monkeypatch.setattr(sync_push, "push_commit", fake_push)
        answer = minting.mint(ns.origin, "story", "0", {"title": f"v{verdict}"},
                              _render_ok, run="r-v")
        assert answer["state"] == state, (verdict, answer)


def test_m_take_in_check_names_a_mount_without_the_file(team_pair, monkeypatch):  # noqa: F811
    """The take-in check: a mount that does not hold the minted file after
    the taking-in sync is `failed`, named (WR-team-handoff-10 part 5)."""
    from pathlib import Path

    from vsdd.state import minting
    from vsdd.state import sync as sync_module

    ns = team_pair
    calls = {"n": 0}
    real_sync = sync_module.sync

    def staged_sync(root, reason, paths=(), **keywords):
        out = real_sync(root, reason, paths, **keywords)
        calls["n"] += 1
        if calls["n"] == 2 and out.get("state") == "synced":
            # between the taking-in sync and the read: the file is gone
            for path in (Path(root) / ".factory" / "stories" / "E-0").glob("*.md"):
                path.unlink()
        return out

    monkeypatch.setattr(sync_module, "sync", staged_sync)
    answer = minting.mint(ns.origin, "story", "0", {"title": "takein"},
                          _render_ok, run="r-takein")
    assert answer["ok"] is False and answer["state"] == "failed", answer
    assert "does not hold the minted file" in answer["error"], answer


def test_m_refuses_a_dangling_reference(team_pair):  # noqa: F811
    """The mint's check is the single-clone writer's: a contract reference
    nothing holds is refused, nothing pushed (WR-team-handoff-9, part 1 of
    WR-team-handoff-10)."""
    from vsdd.state import minting

    ns = team_pair
    head = git(ns.origin / ".factory", "rev-parse", "HEAD")

    def render_dangling(ident: str):
        text = _story_text(ident).replace("contracts: []",
                                          "contracts: [BC-9.99.999]")
        return (f".factory/stories/E-0/{ident}.md", text.encode("utf-8"))

    answer = minting.mint(ns.origin, "story", "0", {"title": "dangling"},
                          render_dangling)
    assert answer["ok"] is False and answer["state"] == "refused", answer
    assert "dangling_reference" in answer["error"], answer["error"]
    assert git(ns.origin / ".factory", "rev-parse", "HEAD") == head


def test_m_refused_when_the_configuration_does_not_load(team_pair, monkeypatch):  # noqa: F811
    """A configuration that does not load is `refused`, the check is never
    skipped (WR-team-handoff-9)."""
    from vsdd.state import minting

    def broken(root):
        from vsdd.config import ConfigError

        raise ConfigError("no factory.toml here")

    ns = team_pair
    monkeypatch.setattr(minting, "_config_of", broken)
    head = git(ns.origin / ".factory", "rev-parse", "HEAD")
    answer = minting.mint(ns.origin, "story", "0", {"title": "cfg"},
                          _render_ok)
    assert answer["ok"] is False and answer["state"] == "refused", answer
    assert "factory.toml does not load" in answer["error"], answer["error"]
    assert git(ns.origin / ".factory", "rev-parse", "HEAD") == head


def test_m_mint_commit_carries_the_trailers(team_pair):  # noqa: F811
    """The mint's commit message is the flush builder's, trailers and all:
    another clone's sync reads it as the store's own, no `outside_factory`
    hand edit (WR-team-handoff-7)."""
    from tests.unit._team_claims import catch_up
    from vsdd.state import minting
    from vsdd.state.sync import sync as run_sync

    ns = team_pair
    minted = minting.mint(ns.origin, "idea", "", {"title": "trailered"},
                          _render_kind, run="r-msg")
    assert minted["ok"] is True and minted["state"] == "minted", minted
    # the mint's commit names the run and the clone: the trailers
    message = git(ns.origin / ".factory", "log", "--format=%B", "-1",
                  minted["commit"])
    assert message.startswith("factory: mint"), message
    assert "Run: r-msg" in message, message
    assert "Clone:" in message, message
    # the receiver's side: B's sync answers no hand edit
    catch_up(ns.clone)
    answer = run_sync(ns.clone, "mint")
    assert answer["state"] == "synced", answer["error"]
    assert answer["hand_edits"] == [], answer["hand_edits"]


def test_m_unrecorded_lost_answer_is_failed(team_pair, monkeypatch):  # noqa: F811
    """When the record of a lost answer cannot be written, the mint
    answers `failed`, never `unpushed` (WR-team-handoff-6 part 4)."""
    from vsdd.state import minting
    from vsdd.state import sync_push

    ns = team_pair

    def pushing_then_unknown(root, commit, *, built_on, remote, timeout):
        return {"verdict": "unknown", "remote_head": "",
                "error": "the answer was lost"}

    monkeypatch.setattr(sync_push, "push_commit", pushing_then_unknown)
    monkeypatch.setattr(minting, "_record_unknown", lambda *a, **k: False)
    answer = minting.mint(ns.origin, "story", "0", {"title": "norecord"},
                          _render_ok)
    assert answer["ok"] is False and answer["state"] == "failed", answer
    assert "not written" in answer["error"], answer["error"]


def test_push_commit_answers_lost_race_when_the_head_moved_before_the_call(team_pair):  # noqa: F811
    """M2's test of the verdict rule (WR-team-handoff-2): a head that moved
    between the mint's sync and the push's first listing is a lost race,
    not a refusal — the refused verdict is the head standing at built_on."""
    from tests.unit._team_sync import hook
    from vsdd.state.sync_push import push_commit

    ns = team_pair

    def commit_on(head, rel, data):
        from vsdd.state.minting import _file_commit

        return _file_commit(ns.origin / ".factory", head, rel, data,
                            "factory: probe")

    mount_head = git(ns.origin / ".factory", "rev-parse", "HEAD")
    first = commit_on(mount_head, "cycles/probes/one.json", b"one\n")
    assert first, "the probe commit was built"
    taken = push_commit(ns.origin, first, built_on=mount_head,
                        remote="shared", timeout=30)
    assert taken["verdict"] == "accepted", taken
    second = commit_on(first, "cycles/probes/two.json", b"two\n")
    moved = push_commit(ns.origin, second, built_on=first, remote="shared",
                        timeout=30)
    assert moved["verdict"] == "accepted", moved
    # a third commit built on `first`, pushed while the remote sits at
    # `second`: the head moved and holds what it was built on
    third = commit_on(first, "cycles/probes/three.json", b"three\n")
    raced = push_commit(ns.origin, third, built_on=first, remote="shared",
                        timeout=30)
    assert raced["verdict"] == "lost_race", raced
    # and a push refused while the remote head stands at built_on is the
    # refusal: git's own line answers
    blocker = hook(ns.bare, "pre-receive", "exit 1")
    try:
        fourth = commit_on(second, "cycles/probes/four.json", b"four\n")
        refused = push_commit(ns.origin, fourth, built_on=second,
                              remote="shared", timeout=30)
        assert refused["verdict"] == "refused", refused
        assert refused["error"], refused
    finally:
        blocker.unlink()


def test_m_busy_after_five_lost_rounds(team_pair, monkeypatch):  # noqa: F811
    """Five rounds each lost the race: the mint answers `busy`, nothing in
    the mount (WR-team-handoff-10 part 3)."""
    from vsdd.state import minting
    from vsdd.state import sync_push

    ns = team_pair

    def losing_push(root, commit, *, built_on, remote, timeout):
        return {"verdict": "lost_race", "remote_head": "", "error": "raced"}

    monkeypatch.setattr(sync_push, "push_commit", losing_push)
    answer = minting.mint(ns.origin, "story", "0", {"title": "raced"},
                          _render_ok)
    assert answer["ok"] is False and answer["state"] == "busy", answer
    assert "five rounds" in answer["error"], answer["error"]
    assert not (ns.origin / ".factory" / "stories" / "E-0").exists()


def test_m_unrecorded_lost_answer_by_the_real_recorder(team_pair, monkeypatch):  # noqa: F811
    """The real `_record_unknown` cannot write the lost answer's entry: the
    mint answers `failed`, never `unpushed` — one request cannot mint two
    files (WR-team-handoff-6 part 4)."""
    from vsdd.state import clone, minting
    from vsdd.state import sync_push
    from vsdd.state.store import StoreRefused

    ns = team_pair

    def unknown_push(root, commit, *, built_on, remote, timeout):
        return {"verdict": "unknown", "remote_head": "",
                "error": "the answer was lost"}

    def refusing_update(project, mutate, **keywords):
        raise StoreRefused("over_cap", "the clone record is over its cap")

    monkeypatch.setattr(sync_push, "push_commit", unknown_push)
    monkeypatch.setattr(clone, "clone_update", refusing_update)
    answer = minting.mint(ns.origin, "story", "0", {"title": "norecord"},
                          _render_ok)
    assert answer["ok"] is False and answer["state"] == "failed", answer
    assert "not written" in answer["error"], answer["error"]
