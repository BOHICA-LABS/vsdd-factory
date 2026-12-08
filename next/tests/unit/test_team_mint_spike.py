"""The spike site (plan widen/wave-5/team-mint.md 7, the ``k`` row): the
race, the same agent's second question, the lost answer, the refusals,
the limits counted on the fetched ledger, and the kill points."""

from __future__ import annotations

import pytest

from tests.unit.test_team_mint_sites import git, run_vsdd

pytest_plugins = ["tests.unit.team_mint_fixtures"]


def _open(root, question: str, agent: str, *, key="story/S-9.01/implement.1"):
    from tests.unit import test_registers_spikes_support as sup

    run_id, step = sup.prepare(root, question)
    env = sup.marker_for(root, agent, cwd=root)
    code, reply = sup.spike(root, "spike", "open", "--run", run_id,
                            "--step", step, "--json", environ=env)
    return code, reply


def _entries(root):
    from vsdd.state import spikes as spikes_lib

    return spikes_lib.spikes_list(root)


def _found_attach(ns, request: str) -> None:
    """A's named open of ``alpha``, pushed from A; B's mount left one sync
    behind, so B's open of the name is the found attach — the mint's own
    sync brings A's entry in, the render answers the open_named row, and
    ``_found_open`` takes the row's attach."""
    from tests.unit import test_registers_spikes_support as sup

    _adopt_worktree(ns.origin, "alpha")
    run_a = sup.open_run(ns.origin, request=request)
    code_a, reply_a = sup.spike(
        ns.origin, "spike", "open", "--run", run_a["id"], "--name", "alpha",
        "--json", environ=sup.marker_for(ns.origin, agent_id="a-name",
                                         cwd=ns.origin))
    assert code_a == 0, reply_a
    assert reply_a["ledger_id"] == "SP-001", reply_a


def _close_alpha(root, agent: str, question: str, scratch) -> None:
    """``spike close --name alpha`` on ``root``: the racing verdict the
    found attach's window records (co-final-product-155-C1-1)."""
    import json as _json

    from tests.unit import test_registers_spikes_support as sup

    finding_path = scratch / f"finding-{agent}.json"
    finding_path.write_text(_json.dumps(
        sup.finding(question, ledger_id="SP-001")), encoding="utf-8")
    code, closed = sup.spike(root, "spike", "close", "--name", "alpha",
                             "--json-file", str(finding_path), "--json",
                             environ=sup.marker_for(root, agent))
    assert code == 0, closed
    assert closed["state"] == "closed", closed


def _assert_verdict_race_minted(root, opener: str, asker: str) -> None:
    """The ledger of ``root`` after the race: the closed entry keeps the
    opener's session line alone, the second entry of the name is open and
    holds the asking agent's line."""
    named = [(one["id"], bool(one["verdict"]),
              [s["agent"] for s in one["sessions"]])
             for one in _entries(root) if one["name"] == "alpha"]
    assert named == [("SP-001", True, [opener]),
                     ("SP-002", False, [asker])], named


def test_k_race(mint_pair):
    """Ordinary use 5: ``vsdd spike open`` quick, on A and B: two ledger
    ids; both entries reach both clones."""
    ns = mint_pair
    code_a, reply_a = _open(ns.origin, "Question of clone A", "a-one")
    assert code_a == 0, reply_a
    assert reply_a["state"] == "opened" and reply_a["ledger_id"] == "SP-001", reply_a
    code_b, reply_b = _open(ns.clone, "Question of clone B", "b-one")
    assert code_b == 0, reply_b
    assert reply_b["ledger_id"] == "SP-002", reply_b
    assert reply_b["ledger_id"] != reply_a["ledger_id"]
    from vsdd.state.sync import sync as run_sync

    assert run_sync(ns.origin, "sync")["state"] == "synced"
    assert run_sync(ns.clone, "sync")["state"] == "synced"
    ids = sorted(one["id"] for one in _entries(ns.origin))
    assert ids == ["SP-001", "SP-002"], ids
    assert sorted(one["id"] for one in _entries(ns.clone)) == ids


def test_k_twice(mint_pair):
    """Ordinary use 5: the same agent's same question again is its own
    entry, and no second mint runs."""
    ns = mint_pair
    root = ns.origin
    code, reply = _open(root, "The same question twice?", "a-one")
    assert code == 0 and reply["ledger_id"] == "SP-001", reply
    code2, reply2 = _open(root, "The same question twice?", "a-one")
    assert code2 == 0 and reply2["ledger_id"] == "SP-001", reply2
    assert len(_entries(root)) == 1, "the second open is the agent's own entry"


def test_k_lost(mint_pair, monkeypatch):
    """Ordinary use 7: the push's answer is lost; the command again
    answers the same id."""
    from vsdd.state import sync_push

    ns = mint_pair
    real_push = sync_push.push_commit

    def pushing_then_unknown(inner_root, commit, *, built_on, remote, timeout):
        done = real_push(inner_root, commit, built_on=built_on, remote=remote,
                         timeout=timeout)
        if done["verdict"] == "accepted":
            return {"verdict": "unknown", "remote_head": done["remote_head"],
                    "error": "the answer was lost"}
        return done

    monkeypatch.setattr(sync_push, "push_commit", pushing_then_unknown)
    code, reply = _open(ns.origin, "A question lost in flight", "a-lost")
    assert code == 1 and reply["state"] == "refused", reply
    assert "no id was taken (unpushed)" in reply["error"], reply
    monkeypatch.undo()
    code, again = _open(ns.origin, "A question lost in flight", "a-lost")
    assert code == 0 and again["ledger_id"] == "SP-001", again
    assert (ns.origin / ".factory" / "spikes" / "SP-001.md").exists()


def test_k_refused(mint_pair):
    """Ordinary use R at the spike site: offline, ``not_minted`` with
    M-MINT and nothing in the mount; the remedy, then the command."""
    ns = mint_pair
    root = ns.origin
    instead_of = f"url.{ns.bare}.insteadOf"
    held = git(root / ".factory", "config", "--get", instead_of)
    git(root / ".factory", "config", "--unset", instead_of)
    try:
        code, reply = _open(root, "A question while offline", "a-off")
        assert code == 1 and reply["state"] == "refused", reply
        assert "no id was taken" in reply["error"], reply
        assert not (root / ".factory" / "spikes" / "SP-001.md").exists()
    finally:
        git(root / ".factory", "config", instead_of, held)
    code, _ = run_vsdd(root, "sync", "--json")
    assert code == 0
    code, reply = _open(root, "A question while offline", "a-off")
    assert code == 0 and reply["ledger_id"] == "SP-001", reply


def test_k_limits(mint_pair):
    """5.1 at the spike site: the limits are counted again on the fetched
    ledger — B's entry makes A's one too many: refused, nothing pushed."""
    from tests.unit._team_claims import catch_up
    from tests.unit._team_repo import set_keys
    from vsdd.state.sync import sync as run_sync

    ns = mint_pair
    # publish the tighter limit from A; B takes it in by catching up
    set_keys(ns.origin, "spikes", per_day=1)
    git(ns.origin / ".factory", "add", "factory.toml")
    git(ns.origin / ".factory", "-c", "user.name=A",
        "-c", "user.email=a@example.invalid", "commit", "-qm", "tighter")
    catch_up(ns.clone)
    assert run_sync(ns.origin, "sync")["state"] == "synced"
    catch_up(ns.clone)
    # B's entry takes the day's one spike
    code_b, reply_b = _open(ns.clone, "The one spike of the day", "b-lim")
    assert code_b == 0, reply_b
    # A does not sync B's entry first: only the mint's own fetch has it,
    # which is what the render's recount counts
    remote_head = git(ns.bare, "rev-parse", "HEAD")
    # A's is refused on the fetched ledger, and nothing is pushed
    code, reply = _open(ns.origin, "One too many today", "a-lim")
    assert code == 1, reply
    assert reply["state"] == "refused", reply
    assert "limit" in (reply.get("error") or ""), reply
    assert "spike_limit" in str(reply.get("finding") or {}), reply
    assert git(ns.bare, "rev-parse", "HEAD") == remote_head
    _ = run_sync


def test_k_kill(mint_pair):
    """5.2: a kill after the accepted push leaves the entry; the same
    agent's same open, before any sync of the mount, is its own entry — the
    render decides again on the fetched ledger, and no second entry opens
    beside the first (WR-team-mint-2); the next sync brings it in."""
    from vsdd.state import sync_push
    from vsdd.state.sync import sync as run_sync

    ns = mint_pair
    real_push = sync_push.push_commit

    def pushing_then_die(inner_root, commit, *, built_on, remote, timeout):
        done = real_push(inner_root, commit, built_on=built_on, remote=remote,
                         timeout=timeout)
        if done.get("verdict") == "accepted":
            # the mint's own push is the one that adds the ledger file; the
            # opening sync of the same mint pushes state without it
            names = git(inner_root, "diff-tree", "-r", "--no-commit-id",
                        "--name-only", "--diff-filter=A", commit)
            if "spikes/" in names:
                raise KeyboardInterrupt  # the kill, mid-mint
        return done

    from tests.unit import test_registers_spikes_support as sup

    run_id, step = sup.prepare(ns.origin, "A question killed mid-mint")
    env = sup.marker_for(ns.origin, "a-kill", cwd=ns.origin)
    sync_push.push_commit = pushing_then_die
    try:
        with pytest.raises(KeyboardInterrupt):
            sup.spike(ns.origin, "spike", "open", "--run", run_id,
                      "--step", step, "--json", environ=env)
    finally:
        sync_push.push_commit = real_push
    assert "SP-001.md" in git(ns.bare, "ls-tree", "-r", "--name-only",
                              "factory-artifacts"), "the remote took the push"
    # the same agent's same open again, the mount still one sync behind: the
    # mint's own sync brings the entry in, the render finds the mint
    # needless, and the answer is the agent's own entry
    code, reply = _open(ns.origin, "A question killed mid-mint", "a-kill")
    assert code == 0, reply
    assert reply["ledger_id"] == "SP-001", reply
    assert run_sync(ns.origin, "sync")["state"] == "synced"
    ids = [one["id"] for one in _entries(ns.origin)]
    assert ids == ["SP-001"], ids


def _adopt_worktree(root, name: str) -> None:
    """The person's worktree the named open adopts (``create_spike`` is the
    person's own ``git worktree add`` here): the branch from develop."""
    from tests.unit._repo import _git
    from vsdd.state import gitrun

    head = gitrun.git(root, "rev-parse", "develop").strip()
    _git(root, "worktree", "add", "-q", "-b", f"spike/{name}",
         str(root / ".worktrees" / f"spike-{name}"), head)


def test_k_named_pair(mint_pair, tmp_path):
    """Row 5, named, on the pair: A opens a named spike against its
    worktree; B, whose mount has not taken A's entry in, opens the same
    name against its own with another run question. The mint's own sync
    brings A's entry in, the render answers the open_named row — the
    attach — and B adopts A's entry: one ledger entry of the name, both
    agents' session lines, and the worktree B adopted keeps the two files
    with the entry's question (WR-team-mint-2; the differential of the
    open table's attach row — team use off answers the same ledger state,
    the same attach and the same files, measured on one tree beside it)."""
    from tests.unit import test_registers_spikes_support as sup
    from tests.unit._repo import make_project, set_keys
    from vsdd.state import spikes as spikes_lib
    from vsdd.state.sync import sync as run_sync

    ns = mint_pair
    _adopt_worktree(ns.origin, "alpha")
    _adopt_worktree(ns.clone, "alpha")
    run_a = sup.open_run(ns.origin, request="A named race of two clones")
    code_a, reply_a = sup.spike(
        ns.origin, "spike", "open", "--run", run_a["id"], "--name", "alpha",
        "--json", environ=sup.marker_for(ns.origin, agent_id="a-name",
                                         cwd=ns.origin))
    assert code_a == 0 and reply_a["ledger_id"] == "SP-001", reply_a
    run_b = sup.open_run(ns.clone, request="The same spike named from B")
    code_b, reply_b = sup.spike(
        ns.clone, "spike", "open", "--run", run_b["id"], "--name", "alpha",
        "--json", environ=sup.marker_for(ns.clone, agent_id="b-name",
                                         cwd=ns.clone))
    assert code_b == 0, reply_b
    assert reply_b["ledger_id"] == "SP-001", reply_b
    # the attach's own reply answers: the state word the shipped workflows
    # read, where an `opened` answer has a close session close the other
    # clone's open spike as refused (WR-team-mint-2)
    assert reply_b["state"] == "attached", reply_b
    # B's attach is B's own landed state: it reaches the remote with B's
    # sync, and A's mount takes it in with a sync of its own after that
    assert run_sync(ns.clone, "sync")["state"] == "synced"
    assert run_sync(ns.origin, "sync")["state"] == "synced"
    named = [one for one in _entries(ns.origin) if one["name"] == "alpha"]
    assert [one["id"] for one in named] == ["SP-001"], named
    sessions = sorted(one["agent"] for one in named[0]["sessions"])
    assert sessions == ["a-name", "b-name"], named[0]["sessions"]
    assert reply_b["entry"]["worktree"] == spikes_lib.worktree_rel("alpha"), \
        reply_b["entry"]
    b_state = (ns.clone / spikes_lib.worktree_rel("alpha") / ".spike" /
               "STATE.md").read_text(encoding="utf-8")
    assert b_state == "# Spike mission\n\nA named race of two clones\n", b_state

    # team use off, the same sequence on one tree: the same state word and
    # the same file text, the entry's question, whatever question the
    # second open came with
    solo = make_project(tmp_path / "solo")
    set_keys(solo, "team", enabled=False)
    _adopt_worktree(solo, "alpha")
    code_s, reply_s = sup.spike(
        solo, "spike", "open",
        "--run", sup.open_run(solo, request="A named race of two clones")["id"],
        "--name", "alpha", "--json",
        environ=sup.marker_for(solo, agent_id="s-a", cwd=solo))
    assert code_s == 0 and reply_s["state"] == "opened", reply_s
    code_t, reply_t = sup.spike(
        solo, "spike", "open",
        "--run", sup.open_run(solo, request="The same spike named from B")["id"],
        "--name", "alpha", "--json",
        environ=sup.marker_for(solo, agent_id="s-b", cwd=solo))
    assert code_t == 0, reply_t
    assert reply_t["state"] == reply_b["state"], (reply_t, reply_b)
    solo_state = (solo / spikes_lib.worktree_rel("alpha") / ".spike" /
                  "STATE.md").read_text(encoding="utf-8")
    assert solo_state == b_state, (solo_state, b_state)


def test_k_named_pair_walled(mint_pair, tmp_path):
    """Row 5, named, walled, on the pair: with ``[hooks]
    main_session_wall = false`` published from A and taken in by B, a
    run's asker (``main``) reads holdout, so the named spike's entry is
    walled and the attach's reply carries its sealed outside view, whose
    question is blanked. The files B's attach ensures still take the raw
    entry's question, what team use off seeds from its preview — the
    sequence run on one tree beside it (widen-team-mint-r2-C1-1)."""
    from tests.unit import test_registers_spikes_support as sup
    from tests.unit._repo import make_project, set_keys
    from tests.unit._team_claims import catch_up
    from vsdd.state import spikes as spikes_lib
    from vsdd.state.sync import sync as run_sync

    ns = mint_pair
    # publish the wall's off switch from A; B takes it in by catching up
    set_keys(ns.origin, "hooks", main_session_wall=False)
    git(ns.origin / ".factory", "add", "factory.toml")
    git(ns.origin / ".factory", "-c", "user.name=A",
        "-c", "user.email=a@example.invalid", "commit", "-qm", "wall off")
    assert run_sync(ns.origin, "sync")["state"] == "synced"
    catch_up(ns.clone)
    assert run_sync(ns.clone, "sync")["state"] == "synced"
    _adopt_worktree(ns.origin, "alpha")
    _adopt_worktree(ns.clone, "alpha")
    run_a = sup.open_run(ns.origin, request="Walled alpha asked by A")
    code_a, reply_a = sup.spike(
        ns.origin, "spike", "open", "--run", run_a["id"], "--name", "alpha",
        "--json", environ=sup.marker_for(ns.origin, agent_id="a-wall",
                                         cwd=ns.origin))
    assert code_a == 0 and reply_a["ledger_id"] == "SP-001", reply_a
    assert reply_a["entry"]["path"].startswith(
        ".factory/holdout/evaluations/_spikes/"), reply_a["entry"]
    # B's mount is one sync behind: the mint's own sync brings A's walled
    # entry in, the render answers the open_named row — the attach — and B
    # adopts A's entry
    run_b = sup.open_run(ns.clone, request="Walled alpha asked by B")
    code_b, reply_b = sup.spike(
        ns.clone, "spike", "open", "--run", run_b["id"], "--name", "alpha",
        "--json", environ=sup.marker_for(ns.clone, agent_id="b-wall",
                                         cwd=ns.clone))
    assert code_b == 0, reply_b
    assert reply_b["state"] == "attached", reply_b
    assert reply_b["ledger_id"] == "SP-001", reply_b
    assert reply_b["entry"]["path"].startswith(
        ".factory/holdout/evaluations/_spikes/"), reply_b["entry"]
    b_state = (ns.clone / spikes_lib.worktree_rel("alpha") / ".spike" /
               "STATE.md").read_text(encoding="utf-8")
    # the entry's question, not the sealed reply's empty one
    assert b_state == "# Spike mission\n\nWalled alpha asked by A\n", b_state

    # team use off, the same sequence on one tree with the wall off: the
    # same attach answer seeds the same files from the entry's question
    solo = make_project(tmp_path / "solo")
    set_keys(solo, "team", enabled=False)
    set_keys(solo, "hooks", main_session_wall=False)
    _adopt_worktree(solo, "alpha")
    code_s, reply_s = sup.spike(
        solo, "spike", "open",
        "--run", sup.open_run(solo, request="Walled alpha asked by A")["id"],
        "--name", "alpha", "--json",
        environ=sup.marker_for(solo, agent_id="s-a", cwd=solo))
    assert code_s == 0 and reply_s["state"] == "opened", reply_s
    assert reply_s["entry"]["path"].startswith(
        ".factory/holdout/evaluations/_spikes/"), reply_s["entry"]
    code_t, reply_t = sup.spike(
        solo, "spike", "open",
        "--run", sup.open_run(solo, request="Walled alpha asked by B")["id"],
        "--name", "alpha", "--json",
        environ=sup.marker_for(solo, agent_id="s-b", cwd=solo))
    assert code_t == 0 and reply_t["state"] == "attached", reply_t
    solo_state = (solo / spikes_lib.worktree_rel("alpha") / ".spike" /
                  "STATE.md").read_text(encoding="utf-8")
    assert solo_state == b_state, (solo_state, b_state)


def test_k_named_offline_leaves_no_entry(mint_pair):
    """A named open whose mint is refused writes no session line and no
    spike files: the worktree a person made beforehand is adopted only once
    the entry is in the mount (the plan's break "the worktree made before
    the entry"; WR-team-mint-3)."""
    from tests.unit import test_registers_spikes_support as sup
    from tests.unit.test_team_mint_sites import git as _git

    ns = mint_pair
    root = ns.origin
    _adopt_worktree(root, "omega")
    instead_of = f"url.{ns.bare}.insteadOf"
    held = _git(root / ".factory", "config", "--get", instead_of)
    _git(root / ".factory", "config", "--unset", instead_of)
    try:
        run = sup.open_run(root, request="A named spike while offline")
        code, reply = sup.spike(
            root, "spike", "open", "--run", run["id"], "--name", "omega",
            "--json", environ=sup.marker_for(root, agent_id="a-offline",
                                             cwd=root))
        assert code == 1 and reply["state"] == "refused", reply
        assert "no id was taken" in reply["error"], reply
        assert not (root / ".worktrees" / "spike-omega" / ".spike" /
                    "STATE.md").exists(), "no session before the entry"
    finally:
        _git(root / ".factory", "config", instead_of, held)


def test_k_lock_order(mint_pair, monkeypatch):
    """The spike site holds no ``flush.lock`` when it mints; with the real
    mint no ``refused`` under ``flush.lock`` is answered."""
    from vsdd.state import minting, store

    ns = mint_pair
    seen = []
    real_mint = minting.mint

    def spying_mint(*a, **k):
        seen.append(store.holds(a[0], "flush.lock"))
        return real_mint(*a, **k)

    monkeypatch.setattr(minting, "mint", spying_mint)
    code, reply = _open(ns.origin, "A question about the lock order", "a-lock")
    assert code == 0 and reply["ledger_id"] == "SP-001", reply
    assert seen == [False], seen


def test_k_named_recheck(mint_pair):
    """5.2, named: a named open killed right after the accepted push; the
    same named open again is the same entry — the render decides again on
    the fetched ledger with the row the locked block asked
    (:func:`_open_row`), the mint is needless, found answers the entry, and
    the attach it names adds the new agent's session line — one entry of
    the name, never a second beside it (WR-team-mint-2; the differential
    of the open table's attach row)."""
    from tests.unit import test_registers_spikes_support as sup
    from vsdd.state import sync_push
    from vsdd.state.sync import sync as run_sync

    ns = mint_pair
    _adopt_worktree(ns.origin, "gamma")
    run = sup.open_run(ns.origin, request="A named spike killed mid-mint")
    argv = ("spike", "open", "--run", run["id"], "--name", "gamma", "--json")
    real_push = sync_push.push_commit

    def pushing_then_die(inner_root, commit, *, built_on, remote, timeout):
        done = real_push(inner_root, commit, built_on=built_on, remote=remote,
                         timeout=timeout)
        if done.get("verdict") == "accepted":
            names = git(inner_root, "diff-tree", "-r", "--no-commit-id",
                        "--name-only", "--diff-filter=A", commit)
            if "spikes/" in names:
                raise KeyboardInterrupt  # the kill, mid-mint
        return done

    sync_push.push_commit = pushing_then_die
    try:
        with pytest.raises(KeyboardInterrupt):
            sup.spike(ns.origin, *argv,
                      environ=sup.marker_for(ns.origin, agent_id="a-gamma",
                                             cwd=ns.origin))
    finally:
        sync_push.push_commit = real_push
    assert "SP-001.md" in git(ns.bare, "ls-tree", "-r", "--name-only",
                              "factory-artifacts"), "the remote took the push"
    # the mount still one sync behind: the mint's own sync brings SP-001
    # in, the render finds the mint needless, and the found entry is
    # attached to — another agent's session line joins, no second entry
    code, reply = sup.spike(ns.origin, *argv,
                            environ=sup.marker_for(ns.origin,
                                                   agent_id="b-gamma",
                                                   cwd=ns.origin))
    assert code == 0, reply
    assert reply["ledger_id"] == "SP-001", reply
    # the attach's own reply answers, the word team use off answers on a
    # tree that holds the same ledger (WR-team-mint-2)
    assert reply["state"] == "attached", reply
    assert run_sync(ns.origin, "sync")["state"] == "synced"
    named = [one for one in _entries(ns.origin) if one["name"] == "gamma"]
    assert [one["id"] for one in named] == ["SP-001"], named
    sessions = [one["agent"] for one in named[0]["sessions"]]
    assert sessions == ["a-gamma", "b-gamma"], named[0]["sessions"]
    state = (ns.origin / ".worktrees" / "spike-gamma" / ".spike" /
             "STATE.md")
    assert state.exists(), "the two files follow the adopted entry"
    assert state.read_text(encoding="utf-8") == \
        "# Spike mission\n\nA named spike killed mid-mint\n", state


def test_k_quick_then_named(mint_pair):
    """The quick row is never asked for a named open (WR-team-mint-C1-1):
    the same agent's quick open, then a named open of one question — the
    named open mints its own named entry, exactly as team use off answers
    the sequence, and is never answered with the agent's quick entry."""
    from tests.unit import test_registers_spikes_support as sup
    from vsdd.state.sync import sync as run_sync

    ns = mint_pair
    code, reply = _open(ns.origin, "One question, two entrances", "a-two")
    assert code == 0 and reply["ledger_id"] == "SP-001", reply
    _adopt_worktree(ns.origin, "beta")
    run = sup.open_run(ns.origin, request="One question, two entrances")
    code, reply = sup.spike(
        ns.origin, "spike", "open", "--run", run["id"], "--name", "beta",
        "--json", environ=sup.marker_for(ns.origin, agent_id="a-two",
                                         cwd=ns.origin))
    assert code == 0, reply
    assert reply["ledger_id"] == "SP-002", reply
    assert reply["entry"]["name"] == "beta", reply
    assert run_sync(ns.origin, "sync")["state"] == "synced"
    ids = sorted((one["id"], one["name"]) for one in _entries(ns.origin))
    assert ids == [("SP-001", ""), ("SP-002", "beta")], ids


def test_k_recorded_row_cached(mint_pair, tmp_path):
    """The differential of the open table's recorded row: a covering
    verdict the clone's mount has not taken in answers exactly as team use
    off answers it — the cached finding under the recorded entry's id, and
    no second entry (WR-team-mint-2)."""
    import json as _json

    from tests.unit import test_registers_spikes_support as sup
    from tests.unit._repo import make_project, set_keys
    from vsdd.state.sync import sync as run_sync

    question = "Answered on the other clone?"
    ns = mint_pair
    # clone B asks, records the verdict, pushes; A's mount stays behind
    code_b, reply_b = _open(ns.clone, question, "b-record")
    assert code_b == 0 and reply_b["ledger_id"] == "SP-001", reply_b
    finding_path = tmp_path / "b.json"
    finding_path.write_text(_json.dumps(
        sup.finding(question, ledger_id="SP-001")), encoding="utf-8")
    code, recorded = sup.spike(ns.clone, "spike", "record", "--id", "SP-001",
                               "--json-file", str(finding_path), "--json",
                               environ=sup.marker_for(ns.clone, "b-record"))
    assert code == 0, recorded
    assert run_sync(ns.clone, "sync")["state"] == "synced"

    code, pair_reply = _open(ns.origin, question, "a-diff")
    assert code == 0, pair_reply
    assert pair_reply["state"] == "cached", pair_reply
    assert pair_reply["ledger_id"] == "SP-001", pair_reply
    assert pair_reply["finding"]["answer"] == "it holds", pair_reply
    assert run_sync(ns.origin, "sync")["state"] == "synced"
    # the cached answer mints no entry of its own: the ledger holds B's
    # entry alone, no second beside it
    assert len(_entries(ns.origin)) == 1, _entries(ns.origin)

    # team use off, the same ledger state answered on one tree
    solo = make_project(tmp_path / "solo")
    set_keys(solo, "team", enabled=False)
    code_s, solo_reply = _open(solo, question, "s-diff")
    assert code_s == 0 and solo_reply["ledger_id"] == "SP-001", solo_reply
    solo_finding = tmp_path / "s.json"
    solo_finding.write_text(_json.dumps(
        sup.finding(question, ledger_id="SP-001")), encoding="utf-8")
    code, _ = sup.spike(solo, "spike", "record", "--id", "SP-001",
                        "--json-file", str(solo_finding), "--json",
                        environ=sup.marker_for(solo, "s-diff"))
    assert code == 0
    code, solo_again = _open(solo, question, "s-diff")
    assert code == 0, solo_again
    assert solo_again["state"] == "cached", solo_again
    assert solo_again["ledger_id"] == "SP-001", solo_again
    assert solo_again["finding"]["answer"] == pair_reply["finding"]["answer"]


def test_k_recorded_named_creates(mint_pair, tmp_path):
    """The differential of the recorded named row: the newest entry of the
    name recorded and the mount behind — the next named open mints a
    second entry of the name, exactly as team use off answers it
    (WR-team-mint-2)."""
    import json as _json

    from tests.unit import test_registers_spikes_support as sup
    from tests.unit._repo import make_project, set_keys
    from vsdd.state.sync import sync as run_sync

    ns = mint_pair
    for clone in (ns.clone, ns.origin):
        _adopt_worktree(clone, "theta")
    code, first = sup.spike(
        ns.clone, "spike", "open",
        "--run", sup.open_run(ns.clone, request="Theta, once")["id"],
        "--name", "theta", "--json",
        environ=sup.marker_for(ns.clone, agent_id="b-theta", cwd=ns.clone))
    assert code == 0 and first["ledger_id"] == "SP-001", first
    scratch = tmp_path / "theta"
    scratch.mkdir()
    finding_path = scratch / "theta.json"
    finding_path.write_text(_json.dumps(
        sup.finding("Theta, once", ledger_id="SP-001")), encoding="utf-8")
    code, closed = sup.spike(ns.clone, "spike", "close", "--name", "theta",
                             "--json-file", str(finding_path), "--json",
                             environ=sup.marker_for(ns.clone, "b-theta"))
    assert code == 0, closed
    assert run_sync(ns.clone, "sync")["state"] == "synced"
    # A's mount is behind: the open's own sync brings the recorded SP-001
    # in, the row is a name_create either way, and the entry is minted
    code, second = sup.spike(
        ns.origin, "spike", "open",
        "--run", sup.open_run(ns.origin, request="Theta, twice")["id"],
        "--name", "theta", "--json",
        environ=sup.marker_for(ns.origin, agent_id="a-theta", cwd=ns.origin))
    assert code == 0, second
    assert second["ledger_id"] == "SP-002", second
    assert run_sync(ns.origin, "sync")["state"] == "synced"
    named = sorted((one["id"], one["name"], bool(one["verdict"]))
                   for one in _entries(ns.origin) if one["name"] == "theta")
    assert named == [("SP-001", "theta", True), ("SP-002", "theta", False)], \
        named

    # team use off, the same sequence on one tree: a second entry of the name
    solo = make_project(scratch / "solo")
    set_keys(solo, "team", enabled=False)
    _adopt_worktree(solo, "theta")
    code, one = sup.spike(
        solo, "spike", "open",
        "--run", sup.open_run(solo, request="Theta, once")["id"],
        "--name", "theta", "--json",
        environ=sup.marker_for(solo, agent_id="s-theta", cwd=solo))
    assert code == 0 and one["ledger_id"] == "SP-001", one
    solo_finding = scratch / "solo.json"
    solo_finding.write_text(_json.dumps(
        sup.finding("Theta, once", ledger_id="SP-001")), encoding="utf-8")
    code, _ = sup.spike(solo, "spike", "close", "--name", "theta",
                        "--json-file", str(solo_finding), "--json",
                        environ=sup.marker_for(solo, "s-theta"))
    assert code == 0
    code, two = sup.spike(
        solo, "spike", "open",
        "--run", sup.open_run(solo, request="Theta, twice")["id"],
        "--name", "theta", "--json",
        environ=sup.marker_for(solo, agent_id="s-theta", cwd=solo))
    assert code == 0 and two["ledger_id"] == "SP-002", two


def test_k_rival_inside_push(mint_pair, monkeypatch):
    """Row 5 raced: B's quick open lands while A's mint is between its sync
    and its push; the lost race repeats from the sync and A takes the next
    number on the fetched ledger (WR-team-mint-3)."""
    from tests.unit.test_team_mint_sites import _rival_inside_push

    ns = mint_pair

    def rival():
        code, reply = _open(ns.clone, "The rival's question", "b-rival")
        assert code == 0, reply
        assert reply["ledger_id"] == "SP-001", reply

    _rival_inside_push(monkeypatch, rival)
    code, reply = _open(ns.origin, "A's later question", "a-rival")
    assert code == 0, reply
    assert reply["ledger_id"] == "SP-002", reply


def test_k_found_attach_occupied_worktree(mint_pair, tmp_path, monkeypatch):
    """ORCH-439, the refusal of the worktree at the found attach: B, one
    sync behind, has a plain directory made at the worktree's place while
    the mint's fetch is in flight — the window between the locked pre-check
    and the found attach (a static plain directory is refused by the
    pre-check, as team use off refuses it, before any mint); B's open of
    the name answers ``occupied`` and the entry — on B, and on the remote
    after B's next sync — holds no session line of B's agent, the order of
    the path with team use off, run on one tree beside it."""
    import shutil

    from tests.unit import test_registers_spikes_support as sup
    from tests.unit._repo import make_project, set_keys
    from vsdd.state import mint_sites
    from vsdd.state.sync import sync as run_sync

    ns = mint_pair
    _found_attach(ns, "A named race of two clones")
    place = ns.clone / ".worktrees" / "spike-alpha"
    real_through = mint_sites.through

    def occupying(root, kind, group, values, render, *, found=None, run=""):
        place.mkdir(parents=True, exist_ok=True)
        (place / "kept.txt").write_text("not a worktree", encoding="utf-8")
        return real_through(root, kind, group, values, render,
                            found=found, run=run)

    monkeypatch.setattr(mint_sites, "through", occupying)
    run_b = sup.open_run(ns.clone, request="The same spike named from B")
    code_b, reply_b = sup.spike(
        ns.clone, "spike", "open", "--run", run_b["id"], "--name", "alpha",
        "--json", environ=sup.marker_for(ns.clone, agent_id="b-name",
                                         cwd=ns.clone))
    assert code_b == 1, reply_b
    assert reply_b["state"] == "refused", reply_b
    assert reply_b["reason"] == "occupied", reply_b
    # the entry holds no session line of the refused agent, on the clone
    named = [one for one in _entries(ns.clone) if one["name"] == "alpha"]
    assert [one["id"] for one in named] == ["SP-001"], named
    assert [one["agent"] for one in named[0]["sessions"]] == ["a-name"], \
        named[0]["sessions"]
    # and none on the remote after B's next sync
    assert run_sync(ns.clone, "sync")["state"] == "synced"
    assert run_sync(ns.origin, "sync")["state"] == "synced"
    remote = [one for one in _entries(ns.origin) if one["name"] == "alpha"]
    assert [one["agent"] for one in remote[0]["sessions"]] == ["a-name"], \
        remote[0]["sessions"]

    # team use off, the same sequence on one tree: the refusal comes before
    # any session line, the order the found attach answers with too
    solo = make_project(tmp_path / "solo")
    set_keys(solo, "team", enabled=False)
    _adopt_worktree(solo, "alpha")
    code_s, reply_s = sup.spike(
        solo, "spike", "open",
        "--run", sup.open_run(solo, request="A named race of two clones")["id"],
        "--name", "alpha", "--json",
        environ=sup.marker_for(solo, agent_id="s-a", cwd=solo))
    assert code_s == 0 and reply_s["state"] == "opened", reply_s
    solo_place = solo / ".worktrees" / "spike-alpha"
    shutil.rmtree(solo_place)
    solo_place.mkdir()
    (solo_place / "kept.txt").write_text("not a worktree", encoding="utf-8")
    code_t, reply_t = sup.spike(
        solo, "spike", "open",
        "--run", sup.open_run(solo, request="The same spike named from B")["id"],
        "--name", "alpha", "--json",
        environ=sup.marker_for(solo, agent_id="s-b", cwd=solo))
    assert code_t == 1, reply_t
    assert reply_t["state"] == "refused", reply_t
    assert reply_t["reason"] == "occupied", reply_t
    solo_named = [one for one in _entries(solo) if one["name"] == "alpha"]
    assert [one["agent"] for one in solo_named[0]["sessions"]] == ["s-a"], \
        solo_named[0]["sessions"]


def test_k_found_attach_branch_mismatch(mint_pair, tmp_path, monkeypatch):
    """ORCH-439, the second refusal at the found attach: a worktree of
    another branch is made at B's place of the worktree while the mint's
    fetch is in flight; B's open of the name answers ``branch_mismatch``
    and the entry — on B, and on the remote after B's next sync — holds no
    session line of B's agent, as team use off answers the same sequence on
    one tree beside it."""
    from tests.unit import test_registers_spikes_support as sup
    from tests.unit._repo import _git, make_project, set_keys
    from vsdd.state import gitrun, mint_sites
    from vsdd.state.sync import sync as run_sync

    ns = mint_pair
    _found_attach(ns, "A named race of two clones")
    head = gitrun.git(ns.clone, "rev-parse", "develop").strip()
    place = ns.clone / ".worktrees" / "spike-alpha"
    real_through = mint_sites.through

    def occupying(root, kind, group, values, render, *, found=None, run=""):
        _git(ns.clone, "worktree", "add", "-q", "-b", "story/not-the-spike",
             str(place), head)
        return real_through(root, kind, group, values, render,
                            found=found, run=run)

    monkeypatch.setattr(mint_sites, "through", occupying)
    run_b = sup.open_run(ns.clone, request="The same spike named from B")
    code_b, reply_b = sup.spike(
        ns.clone, "spike", "open", "--run", run_b["id"], "--name", "alpha",
        "--json", environ=sup.marker_for(ns.clone, agent_id="b-name",
                                         cwd=ns.clone))
    assert code_b == 1, reply_b
    assert reply_b["state"] == "refused", reply_b
    assert reply_b["reason"] == "branch_mismatch", reply_b
    # the entry holds no session line of the refused agent, on the clone
    named = [one for one in _entries(ns.clone) if one["name"] == "alpha"]
    assert [one["id"] for one in named] == ["SP-001"], named
    assert [one["agent"] for one in named[0]["sessions"]] == ["a-name"], \
        named[0]["sessions"]
    # and none on the remote after B's next sync
    assert run_sync(ns.clone, "sync")["state"] == "synced"
    assert run_sync(ns.origin, "sync")["state"] == "synced"
    remote = [one for one in _entries(ns.origin) if one["name"] == "alpha"]
    assert [one["agent"] for one in remote[0]["sessions"]] == ["a-name"], \
        remote[0]["sessions"]

    # team use off, the same sequence on one tree: the refusal comes before
    # any session line, the order the found attach answers with too
    solo = make_project(tmp_path / "solo")
    set_keys(solo, "team", enabled=False)
    _adopt_worktree(solo, "alpha")
    code_s, reply_s = sup.spike(
        solo, "spike", "open",
        "--run", sup.open_run(solo, request="A named race of two clones")["id"],
        "--name", "alpha", "--json",
        environ=sup.marker_for(solo, agent_id="s-a", cwd=solo))
    assert code_s == 0 and reply_s["state"] == "opened", reply_s
    solo_place = solo / ".worktrees" / "spike-alpha"
    _git(solo, "worktree", "remove", "--force", str(solo_place))
    solo_head = gitrun.git(solo, "rev-parse", "develop").strip()
    _git(solo, "worktree", "add", "-q", "-b", "story/not-the-spike",
         str(solo_place), solo_head)
    code_t, reply_t = sup.spike(
        solo, "spike", "open",
        "--run", sup.open_run(solo, request="The same spike named from B")["id"],
        "--name", "alpha", "--json",
        environ=sup.marker_for(solo, agent_id="s-b", cwd=solo))
    assert code_t == 1, reply_t
    assert reply_t["state"] == "refused", reply_t
    assert reply_t["reason"] == "branch_mismatch", reply_t
    solo_named = [one for one in _entries(solo) if one["name"] == "alpha"]
    assert [one["agent"] for one in solo_named[0]["sessions"]] == ["s-a"], \
        solo_named[0]["sessions"]


def test_k_found_attach_verdict_same_question(mint_pair, tmp_path,
                                              monkeypatch):
    """C1-1, the found attach's window, B's question equal to A's: A opens
    ``alpha``; B, one sync behind and with the worktree adopted, records a
    verdict on the entry from inside ``_ensure_spike_files`` — the window
    between the found answer and the attach lock. The row under the lock is
    ``name_create`` then, and B's open answers what team use off answers on
    that ledger: a second entry of the name that holds B's session line —
    never the closed entry, never its finding."""
    from pathlib import Path

    from tests.unit import test_registers_spikes_support as sup
    from tests.unit._repo import make_project, set_keys
    from vsdd.state import spikes as spikes_lib
    from vsdd.state.sync import sync as run_sync

    ns = mint_pair
    question = "A named race of two clones"
    _found_attach(ns, question)
    _adopt_worktree(ns.clone, "alpha")

    real = spikes_lib._ensure_spike_files
    fired = {"pair": False, "solo": False}
    solo = {"root": None, "place": None, "armed": False}

    def closing_after(worktree, inner_question):
        done = real(worktree, inner_question)
        if not fired["pair"] and Path(worktree) == (
                ns.clone / ".worktrees" / "spike-alpha"):
            fired["pair"] = True
            _close_alpha(ns.clone, "b-closer", question, tmp_path)
        if (solo["armed"] and not fired["solo"]
                and Path(worktree) == solo["place"]):
            fired["solo"] = True
            _close_alpha(solo["root"], "s-closer", question, tmp_path)
        return done

    monkeypatch.setattr(spikes_lib, "_ensure_spike_files", closing_after)

    run_b = sup.open_run(ns.clone, request=question)
    code_b, reply_b = sup.spike(
        ns.clone, "spike", "open", "--run", run_b["id"], "--name", "alpha",
        "--json", environ=sup.marker_for(ns.clone, agent_id="b-name",
                                         cwd=ns.clone))
    assert code_b == 0, reply_b
    assert reply_b["state"] == "opened", reply_b
    assert reply_b["ledger_id"] == "SP-002", reply_b
    assert fired["pair"] is True
    _assert_verdict_race_minted(ns.clone, "a-name", "b-name")
    assert run_sync(ns.clone, "sync")["state"] == "synced"
    assert run_sync(ns.origin, "sync")["state"] == "synced"
    _assert_verdict_race_minted(ns.origin, "a-name", "b-name")

    # team use off, the same race on one tree: the close runs between the
    # preview's ensure and the lock, and the answer is the same second
    # entry of the name, the asking agent's session line on it
    solo_root = make_project(tmp_path / "solo")
    set_keys(solo_root, "team", enabled=False)
    _adopt_worktree(solo_root, "alpha")
    solo["root"] = solo_root
    solo["place"] = solo_root / ".worktrees" / "spike-alpha"
    code_s, reply_s = sup.spike(
        solo_root, "spike", "open",
        "--run", sup.open_run(solo_root, request=question)["id"],
        "--name", "alpha", "--json",
        environ=sup.marker_for(solo_root, agent_id="s-a", cwd=solo_root))
    assert code_s == 0 and reply_s["state"] == "opened", reply_s
    assert reply_s["ledger_id"] == "SP-001", reply_s
    solo["armed"] = True
    code_t, reply_t = sup.spike(
        solo_root, "spike", "open",
        "--run", sup.open_run(solo_root, request=question)["id"],
        "--name", "alpha", "--json",
        environ=sup.marker_for(solo_root, agent_id="s-b", cwd=solo_root))
    assert code_t == 0, reply_t
    assert reply_t["state"] == "opened", reply_t
    assert reply_t["ledger_id"] == "SP-002", reply_t
    assert fired["solo"] is True
    _assert_verdict_race_minted(solo_root, "s-a", "s-b")
    # the two modes answer the same race alike: the state word, the new
    # ledger id, the asking agent's line on the new entry and none on the
    # closed one
    assert reply_b["state"] == reply_t["state"], (reply_b, reply_t)
    assert reply_b["ledger_id"] == reply_t["ledger_id"], (reply_b, reply_t)


def test_k_found_attach_verdict_other_question(mint_pair, tmp_path,
                                               monkeypatch):
    """C1-1, the found attach's window, B's question another one: the same
    race with a second question on B's side. The row under the lock is
    ``name_create`` all the same — a named attach is never answered from
    an earlier finding — and B's open mints a second entry of the name, as
    team use off answers the same ledger."""
    from pathlib import Path

    from tests.unit import test_registers_spikes_support as sup
    from tests.unit._repo import make_project, set_keys
    from vsdd.state import spikes as spikes_lib
    from vsdd.state.sync import sync as run_sync

    ns = mint_pair
    question = "A named race of two clones"
    other = "The same spike named from B"
    _found_attach(ns, question)
    _adopt_worktree(ns.clone, "alpha")

    real = spikes_lib._ensure_spike_files
    fired = {"pair": False, "solo": False}
    solo = {"root": None, "place": None, "armed": False}

    def closing_after(worktree, inner_question):
        done = real(worktree, inner_question)
        if not fired["pair"] and Path(worktree) == (
                ns.clone / ".worktrees" / "spike-alpha"):
            fired["pair"] = True
            _close_alpha(ns.clone, "b-closer", question, tmp_path)
        if (solo["armed"] and not fired["solo"]
                and Path(worktree) == solo["place"]):
            fired["solo"] = True
            _close_alpha(solo["root"], "s-closer", other, tmp_path)
        return done

    monkeypatch.setattr(spikes_lib, "_ensure_spike_files", closing_after)

    run_b = sup.open_run(ns.clone, request=other)
    code_b, reply_b = sup.spike(
        ns.clone, "spike", "open", "--run", run_b["id"], "--name", "alpha",
        "--json", environ=sup.marker_for(ns.clone, agent_id="b-name",
                                         cwd=ns.clone))
    assert code_b == 0, reply_b
    assert reply_b["state"] == "opened", reply_b
    assert reply_b["ledger_id"] == "SP-002", reply_b
    assert fired["pair"] is True
    _assert_verdict_race_minted(ns.clone, "a-name", "b-name")
    assert run_sync(ns.clone, "sync")["state"] == "synced"
    assert run_sync(ns.origin, "sync")["state"] == "synced"
    _assert_verdict_race_minted(ns.origin, "a-name", "b-name")

    # team use off, the same race on one tree, the same second question
    solo_root = make_project(tmp_path / "solo")
    set_keys(solo_root, "team", enabled=False)
    _adopt_worktree(solo_root, "alpha")
    solo["root"] = solo_root
    solo["place"] = solo_root / ".worktrees" / "spike-alpha"
    code_s, reply_s = sup.spike(
        solo_root, "spike", "open",
        "--run", sup.open_run(solo_root, request=question)["id"],
        "--name", "alpha", "--json",
        environ=sup.marker_for(solo_root, agent_id="s-a", cwd=solo_root))
    assert code_s == 0 and reply_s["state"] == "opened", reply_s
    assert reply_s["ledger_id"] == "SP-001", reply_s
    solo["armed"] = True
    code_t, reply_t = sup.spike(
        solo_root, "spike", "open",
        "--run", sup.open_run(solo_root, request=other)["id"],
        "--name", "alpha", "--json",
        environ=sup.marker_for(solo_root, agent_id="s-b", cwd=solo_root))
    assert code_t == 0, reply_t
    assert reply_t["state"] == "opened", reply_t
    assert reply_t["ledger_id"] == "SP-002", reply_t
    assert fired["solo"] is True
    _assert_verdict_race_minted(solo_root, "s-a", "s-b")
    assert reply_b["state"] == reply_t["state"], (reply_b, reply_t)
    assert reply_b["ledger_id"] == reply_t["ledger_id"], (reply_b, reply_t)


def test_k_found_open_window_zero_same_question(mint_pair, tmp_path,
                                                monkeypatch):
    """C2-1, window 0, B's question equal to A's: A opens ``alpha``; B, one
    sync behind and with the worktree adopted, closes ``alpha`` in the
    window between the mint's found answer and ``_found_open``'s own
    lock. The verdict under B's read is never the named open's answer —
    not its cached finding, D6's cached leg staying the quick path's own
    — and B's open answers what team use off answers on that ledger:
    ``opened`` SP-002, which holds B's session line, while SP-001 holds
    A's line alone — on the clone, and on the remote after the syncs."""
    from tests.unit import test_registers_spikes_support as sup
    from tests.unit._repo import make_project, set_keys
    from vsdd.state import spikes as spikes_lib
    from vsdd.state.sync import sync as run_sync

    ns = mint_pair
    question = "A named race of two clones"
    _found_attach(ns, question)
    _adopt_worktree(ns.clone, "alpha")

    real = spikes_lib._found_open
    fired = {"pair": False}

    def closing_before_found(*args, **kwargs):
        if not fired["pair"]:
            fired["pair"] = True
            _close_alpha(ns.clone, "b-closer", question, tmp_path)
        return real(*args, **kwargs)

    monkeypatch.setattr(spikes_lib, "_found_open", closing_before_found)

    run_b = sup.open_run(ns.clone, request=question)
    code_b, reply_b = sup.spike(
        ns.clone, "spike", "open", "--run", run_b["id"], "--name", "alpha",
        "--json", environ=sup.marker_for(ns.clone, agent_id="b-name",
                                         cwd=ns.clone))
    assert code_b == 0, reply_b
    assert reply_b["state"] == "opened", reply_b
    assert reply_b["ledger_id"] == "SP-002", reply_b
    assert fired["pair"] is True
    _assert_verdict_race_minted(ns.clone, "a-name", "b-name")
    assert run_sync(ns.clone, "sync")["state"] == "synced"
    assert run_sync(ns.origin, "sync")["state"] == "synced"
    _assert_verdict_race_minted(ns.origin, "a-name", "b-name")

    # team use off, the same race on one tree: the ledger state B's window
    # leaves — the name's newest entry recorded — answers a second entry of
    # the name with the asking agent's line, never the closed entry's
    # finding
    solo_root = make_project(tmp_path / "solo")
    set_keys(solo_root, "team", enabled=False)
    _adopt_worktree(solo_root, "alpha")
    code_s, reply_s = sup.spike(
        solo_root, "spike", "open",
        "--run", sup.open_run(solo_root, request=question)["id"],
        "--name", "alpha", "--json",
        environ=sup.marker_for(solo_root, agent_id="s-a", cwd=solo_root))
    assert code_s == 0 and reply_s["state"] == "opened", reply_s
    assert reply_s["ledger_id"] == "SP-001", reply_s
    _close_alpha(solo_root, "s-closer", question, tmp_path)
    code_t, reply_t = sup.spike(
        solo_root, "spike", "open",
        "--run", sup.open_run(solo_root, request=question)["id"],
        "--name", "alpha", "--json",
        environ=sup.marker_for(solo_root, agent_id="s-b", cwd=solo_root))
    assert code_t == 0, reply_t
    assert reply_t["state"] == "opened", reply_t
    assert reply_t["ledger_id"] == "SP-002", reply_t
    _assert_verdict_race_minted(solo_root, "s-a", "s-b")


def test_k_found_open_window_zero_other_question(mint_pair, tmp_path,
                                                 monkeypatch):
    """C2-1, window 0, B's question another one: the same race with a
    second question on B's side. A verdict recorded between the mint's
    found answer and ``_found_open``'s lock leaves the found entry closed,
    and the closed entry is never the reply: B's open mints a second entry
    of the name that holds B's session line, as team use off answers the
    same ledger."""
    from tests.unit import test_registers_spikes_support as sup
    from tests.unit._repo import make_project, set_keys
    from vsdd.state import spikes as spikes_lib
    from vsdd.state.sync import sync as run_sync

    ns = mint_pair
    question = "A named race of two clones"
    other = "The same spike named from B"
    _found_attach(ns, question)
    _adopt_worktree(ns.clone, "alpha")

    real = spikes_lib._found_open
    fired = {"pair": False}

    def closing_before_found(*args, **kwargs):
        if not fired["pair"]:
            fired["pair"] = True
            _close_alpha(ns.clone, "b-closer", question, tmp_path)
        return real(*args, **kwargs)

    monkeypatch.setattr(spikes_lib, "_found_open", closing_before_found)

    run_b = sup.open_run(ns.clone, request=other)
    code_b, reply_b = sup.spike(
        ns.clone, "spike", "open", "--run", run_b["id"], "--name", "alpha",
        "--json", environ=sup.marker_for(ns.clone, agent_id="b-name",
                                         cwd=ns.clone))
    assert code_b == 0, reply_b
    assert reply_b["state"] == "opened", reply_b
    assert reply_b["ledger_id"] == "SP-002", reply_b
    assert fired["pair"] is True
    _assert_verdict_race_minted(ns.clone, "a-name", "b-name")
    assert run_sync(ns.clone, "sync")["state"] == "synced"
    assert run_sync(ns.origin, "sync")["state"] == "synced"
    _assert_verdict_race_minted(ns.origin, "a-name", "b-name")

    # team use off, the same race on one tree, the same second question
    solo_root = make_project(tmp_path / "solo")
    set_keys(solo_root, "team", enabled=False)
    _adopt_worktree(solo_root, "alpha")
    code_s, reply_s = sup.spike(
        solo_root, "spike", "open",
        "--run", sup.open_run(solo_root, request=question)["id"],
        "--name", "alpha", "--json",
        environ=sup.marker_for(solo_root, agent_id="s-a", cwd=solo_root))
    assert code_s == 0 and reply_s["state"] == "opened", reply_s
    assert reply_s["ledger_id"] == "SP-001", reply_s
    _close_alpha(solo_root, "s-closer", question, tmp_path)
    code_t, reply_t = sup.spike(
        solo_root, "spike", "open",
        "--run", sup.open_run(solo_root, request=other)["id"],
        "--name", "alpha", "--json",
        environ=sup.marker_for(solo_root, agent_id="s-b", cwd=solo_root))
    assert code_t == 0, reply_t
    assert reply_t["state"] == "opened", reply_t
    assert reply_t["ledger_id"] == "SP-002", reply_t
    _assert_verdict_race_minted(solo_root, "s-a", "s-b")


def test_k_second_mint_found_attach(mint_pair, tmp_path, monkeypatch):
    """C2-1, the second mint's found attach: B closes ``alpha`` in window 1
    (from inside ``_ensure_spike_files``, as the C1-1 tests do); before
    B's second mint the staging syncs B, syncs A and opens ``alpha`` again
    on A — SP-002. B's row under the lock is ``name_create``, B's second
    mint finds SP-002 open of the name, and B attaches to it: the reply is
    ``attached`` SP-002, B's session line on it, and no answer from the
    closed SP-001."""
    from pathlib import Path

    from tests.unit import test_registers_spikes_support as sup
    from vsdd.state import spikes as spikes_lib
    from vsdd.state.sync import sync as run_sync

    ns = mint_pair
    question = "A named race of two clones"
    _found_attach(ns, question)
    _adopt_worktree(ns.clone, "alpha")

    real_ensure = spikes_lib._ensure_spike_files
    fired = {"pair": False}

    def ensure_then_stage(worktree, inner_question):
        done = real_ensure(worktree, inner_question)
        if not fired["pair"] and Path(worktree) == (
                ns.clone / ".worktrees" / "spike-alpha"):
            fired["pair"] = True
            _close_alpha(ns.clone, "b-closer", question, tmp_path)
            assert run_sync(ns.clone, "sync")["state"] == "synced"
            assert run_sync(ns.origin, "sync")["state"] == "synced"
            run_a2 = sup.open_run(ns.origin, request=question)
            code_a2, reply_a2 = sup.spike(
                ns.origin, "spike", "open", "--run", run_a2["id"],
                "--name", "alpha", "--json",
                environ=sup.marker_for(ns.origin, agent_id="a-again",
                                       cwd=ns.origin))
            assert code_a2 == 0, reply_a2
            assert reply_a2["ledger_id"] == "SP-002", reply_a2
        return done

    monkeypatch.setattr(spikes_lib, "_ensure_spike_files", ensure_then_stage)

    run_b = sup.open_run(ns.clone, request=question)
    code_b, reply_b = sup.spike(
        ns.clone, "spike", "open", "--run", run_b["id"], "--name", "alpha",
        "--json", environ=sup.marker_for(ns.clone, agent_id="b-name",
                                         cwd=ns.clone))
    assert code_b == 0, reply_b
    assert reply_b["state"] == "attached", reply_b
    assert reply_b["ledger_id"] == "SP-002", reply_b
    assert fired["pair"] is True
    named = [(one["id"], bool(one["verdict"]),
              sorted(s["agent"] for s in one["sessions"]))
             for one in _entries(ns.clone) if one["name"] == "alpha"]
    assert named == [("SP-001", True, ["a-name"]),
                     ("SP-002", False, ["a-again", "b-name"])], named
    assert run_sync(ns.clone, "sync")["state"] == "synced"
    assert run_sync(ns.origin, "sync")["state"] == "synced"
    remote = [(one["id"], bool(one["verdict"]),
               sorted(s["agent"] for s in one["sessions"]))
              for one in _entries(ns.origin) if one["name"] == "alpha"]
    assert remote == [("SP-001", True, ["a-name"]),
                      ("SP-002", False, ["a-again", "b-name"])], remote


def test_k_named_loop_bounded_busy(mint_pair, monkeypatch):
    """The bounded loop's refusal (the confirmation's C1-1): with
    ``_found_open`` answered by the not-attach signal ``detached`` —
    a window-0 close in every round, as the landed window-0 tests make
    real for one round — the named open takes the mint three times and
    then refuses ``busy`` with the same-command remedy, no session line of
    B written and no lock left held. With the stand-in gone the same open
    answers ``attached`` SP-001, B's session line on it."""
    from tests.unit import test_registers_spikes_support as sup
    from vsdd.state import spikes as spikes_lib
    from vsdd.state.store import locked as store_locked
    from vsdd.state.sync import sync as run_sync

    ns = mint_pair
    question = "A named race of two clones"
    _found_attach(ns, question)
    _adopt_worktree(ns.clone, "alpha")

    calls = {"n": 0}

    def detached_every_round(project, config, fields, ledger_id):
        calls["n"] += 1
        return {
            "state": "detached",
            "ledger_id": ledger_id,
            "entry": None,
            "finding": None,
            "reason": "",
            "error": "",
        }

    monkeypatch.setattr(spikes_lib, "_found_open", detached_every_round)

    run_b = sup.open_run(ns.clone, request=question)
    code_b, reply_b = sup.spike(
        ns.clone, "spike", "open", "--run", run_b["id"], "--name", "alpha",
        "--json", environ=sup.marker_for(ns.clone, agent_id="b-name",
                                         cwd=ns.clone))
    assert code_b == 1, reply_b
    assert reply_b["state"] == "refused", reply_b
    assert reply_b["reason"] == "busy", reply_b
    assert reply_b["error"].endswith("run the same command again"), reply_b
    assert calls["n"] == 3, calls
    named = [(one["id"], bool(one["verdict"]),
              [s["agent"] for s in one["sessions"]])
             for one in _entries(ns.clone) if one["name"] == "alpha"]
    assert named == [("SP-001", False, ["a-name"])], named
    # no lock left held: the flush lock is had at once (wait 0.2)
    with store_locked(ns.clone, "flush.lock", wait=0.2):
        pass

    monkeypatch.undo()
    run_b2 = sup.open_run(ns.clone, request=question)
    code_b2, reply_b2 = sup.spike(
        ns.clone, "spike", "open", "--run", run_b2["id"], "--name", "alpha",
        "--json", environ=sup.marker_for(ns.clone, agent_id="b-name",
                                         cwd=ns.clone))
    assert code_b2 == 0, reply_b2
    assert reply_b2["state"] == "attached", reply_b2
    assert reply_b2["ledger_id"] == "SP-001", reply_b2
    named_after = [(one["id"], bool(one["verdict"]),
                    [s["agent"] for s in one["sessions"]])
                   for one in _entries(ns.clone) if one["name"] == "alpha"]
    assert named_after == [("SP-001", False, ["a-name", "b-name"])], named_after
    assert run_sync(ns.clone, "sync")["state"] == "synced"
    assert run_sync(ns.origin, "sync")["state"] == "synced"
    remote_after = [(one["id"], bool(one["verdict"]),
                     [s["agent"] for s in one["sessions"]])
                    for one in _entries(ns.origin) if one["name"] == "alpha"]
    assert remote_after == [("SP-001", False, ["a-name", "b-name"])], remote_after
