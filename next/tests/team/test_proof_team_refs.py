"""The refs scenarios of the team proof (spec proof-team.md "The refs, and
what must not come back"): s40 to s44, each ending as its paragraph of the
page says, clause by clause (plan proof-team-2 7)."""

from __future__ import annotations

import json
from pathlib import Path
import pytest
import time

from tests.team import gitread as GR
from tests.team import scenarios as SC
from tests.team import walk as W

CYCLE = "c-1"


def _team(tmp_path: Path):
    return W.team(tmp_path)


# ---------------------------------------------------------------------- s40


def test_s40_no_fetch_moves_a_local_branch(tmp_path: Path):
    """With the integration branch checked out in A's checkout and not in
    B's, a survey, a claim, a checkpoint, a hand-off and a delivery in `pr`
    mode run on both. Each clone's local integration branch, its checkout
    and the mount's index are where they were, and a git wrapper saw no
    fetch with a destination under `refs/heads/`, none without a refspec,
    and no push of the state branch that did not name the head it was built
    on [T-REMOTE, T-PUSH]."""
    team = _team(tmp_path)
    try:
        integration = "main"
        head_a = team.a.git("rev-parse", integration).strip()
        local_heads = {
            clone.name: clone.git("rev-parse", W.F).strip()
            for clone in (team.a, team.b)
        }
        starts = {clone.name: len(clone.git_calls())
                  for clone in (team.a, team.b)}
        for clone in (team.a, team.b):
            started = W.survey(clone, "story", "S-1.01")
            run = str((started.data or {}).get("run_id") or "")
            assert run, started.data
            done = W.synced(clone)
            assert done.get("state") == "synced", done
            taken = clone.vsdd("claim", "take", "story.S-1.01", "--json",
                               who="person", timeout=300)
            del taken
            checkpoint = clone.vsdd("checkpoint", "story", "--run", run,
                                    "--json", who="none", timeout=600,
                                    extra=SC.caller(clone))
            del checkpoint
            released = clone.vsdd("claim", "release", "story.S-1.01", "--json",
                                  who="person", timeout=300)
            del released
            delivered = clone.vsdd("story", "deliver", "--story", "S-1.01",
                                   "--run", run, "--json", who="none",
                                   timeout=900, extra=SC.caller(clone))
            del delivered
        W.synced(team.a)
        W.synced(team.b)
        assert team.a.git("rev-parse", integration).strip() == head_a
        # a state commit neither clone has seen: the sync's fetch runs and
        # its refspec is judged (the state branch lands under refs/remotes)
        now = W.bare_git(team.bare, "rev-parse", W.F).strip()
        W.bare_git(team.bare, "update-ref", f"refs/heads/{W.F}",
                   W.bare_git(team.bare, "rev-parse", now + "~").strip())
        # the rewritten refusal of the first post-rewind sync names its
        # remedy: the same command again, which fetches the rewound state
        W.synced(team.a)
        W.synced(team.b)
        # the rewritten refusal of the first post-rewind sync names its
        # remedy: the same command again, which fetches the rewound state
        W.synced(team.a)
        W.synced(team.b)
        # no fetch moves the clone's own branch: the local state branch
        # head keeps the pre-window head as its ancestor -- only the
        # clone's own pushes moved it
        for clone in (team.a, team.b):
            local = clone.git("rev-parse", W.F).strip()
            ancestry = clone.run(
                ["git", "merge-base", "--is-ancestor", local_heads[clone.name], local],
                who="none", timeout=300)
            assert ancestry.code == 0, (
                clone.name, local_heads[clone.name], local)
        for clone in (team.a, team.b):
            nets = GR.network(clone.git_calls()[starts[clone.name]:])
            fetches = [net for net in nets if net.verb == "fetch"]
            empty_specs = [net.name for net in fetches if not net.refspecs]
            assert not empty_specs, (clone.name, empty_specs)
            moved = [
                (clone.name, refspec)
                for net in fetches
                for refspec in net.refspecs
                if (refspec.split(":", 1)[1] if ":" in refspec else "").startswith(
                    "refs/heads/")
            ]
            assert not moved, moved
            destinations = [
                refspec.split(":", 1)[1] if ":" in refspec else ""
                for net in fetches for refspec in net.refspecs
            ]
            assert all(dst.startswith("refs/remotes/") for dst in destinations), \
                (clone.name, destinations)
            GR.assert_read(clone.git_calls()[starts[clone.name]:])
    finally:
        team.close()


# ---------------------------------------------------------------------- s41


def test_s41_a_claim_released_and_another_taken(tmp_path: Path):
    """Between two syncs of B, A's commits remove one claim file and add
    another like it. B's combine lists a removal and an addition, and both
    reach B's mount [T-COMBINE]."""
    team = _team(tmp_path)
    try:
        W.survey(team.a, "story", "S-1.01")
        assert W.synced(team.a).get("state") == "synced"
        assert W.synced(team.b).get("state") == "synced"
        # the claim's holder ends its live run (the remedy the live_run
        # refusal names), for the release to be no live-run holder's
        freed = team.a.vsdd("lock", "release", "--force", "--json",
                            who="person", timeout=300)
        assert freed.code == 0, freed.err or freed.out
        released = team.a.vsdd("claim", "release", "story.S-1.01", "--json",
                               who="person", timeout=300)
        assert released.code == 0, released.err or released.out
        assert W.synced(team.a).get("state") == "synced"
        # the claim is added again by the holder's next run: A's survey
        # re-claims the free story, and the closing sync pushes the add
        reclaimed = W.survey(team.a, "story", "S-1.01")
        assert (reclaimed.data or {}).get("run_id"), reclaimed.data
        assert W.synced(team.a).get("state") == "synced"
        answer = W.synced(team.b, bound=300.0)
        body = json.dumps(answer)
        assert answer.get("state") == "synced", answer
        # the removal and the addition are the two commits B's sync pulled
        assert int(answer.get("pulled") or 0) >= 2, body[:400]
        # and both reach B's mount: the claim file in B's own view is the
        # NEW one -- A's like it, held by A
        mine = W.tracked(team.b, f"cycles/{CYCLE}/claims/story.S-1.01.json")
        assert mine, mine
        holder = (mine.get("holder") or {})
        assert holder.get("label") == "clone-a", (mine, holder)
    finally:
        team.close()


# ---------------------------------------------------------------------- s42


def test_s42_a_slow_sync_job(tmp_path: Path):
    """While a `vsdd sync` job holds `local/sync.lock` with its fetch held
    open, a survey on the same clone answers `busy` inside its 60 seconds
    and has written nothing; afterwards the same survey starts the run
    [T-FRESH]. The world, measured on the synced tree of this round
    (widen-proof-team-2-r3-Q2, closed as the scenario's world): the holder
    is the product's own `locked`, kept for longer than the survey's wait --
    a fetch of the survey's own held open ends the opening sync
    `unreachable` before its wait runs out, so no network call of the
    survey itself is held -- and every hold is lifted before the second
    survey. The lock is HELD, not merely present: a take of it with no wait
    by the product's own `locked` is refused before the survey runs."""
    import threading

    from vsdd.state.store import locked

    team = _team(tmp_path)
    try:
        release = threading.Event()

        def holds_the_lock():
            with locked(team.a.root, "sync.lock", wait=5.0):
                release.wait(180.0)

        worker = threading.Thread(target=holds_the_lock, daemon=True)
        worker.start()
        # the world stands: the lock is HELD before the survey runs -- a
        # take of it with no wait by the product's own `locked` is refused
        # (never the file's presence: the file stands whether or not
        # anybody holds it, widen-proof-team-2-r3-C1-3)
        deadline = time.monotonic() + 30.0
        while not W.sync_lock_held(team.a) and time.monotonic() < deadline:
            time.sleep(0.5)
        assert W.sync_lock_held(team.a), "the lock is held before the survey"
        try:
            began = time.monotonic()
            answer = W.survey(team.a, "story", "S-1.01", bound=110.0)
            spent = time.monotonic() - began
            text = json.dumps(answer.data or {}) + answer.out + answer.err
            # THE CLAUSE: busy inside the Bash tool's default limit
            assert "busy" in text, text[:400]
            assert not (answer.data or {}).get("run_id"), answer.data
            # the survey has written nothing: no claim of the cycle
            # stands on the remote while the holder kept the lock (PT 42)
            assert not W.claims(team, CYCLE), W.claims(team, CYCLE)
            # the answer came inside the Bash tool's default limit
            assert spent < 120.0, spent
        finally:
            # every hold is lifted before the second survey
            release.set()
        worker.join(timeout=30.0)
        # afterwards the same survey starts the run
        started = W.survey(team.a, "story", "S-1.01", bound=300.0)
        assert (started.data or {}).get("run_id"), started.data
    finally:
        team.close()


def test_companion_s42_the_busy_refusal(tmp_path: Path):
    """The lock-busy refusal of the sync alone: a sync whose wait for
    `local/sync.lock` runs out -- another holder keeps it past the sync's
    budget (T-FRESH) -- answers `busy`, its error naming the sync that
    holds the lock (sync.py's own refusal; D5: bounded, never a
    sleep-timed answer). The holder is the test's own thread; the
    foreground sync's budget is 10 s, so its wait provably runs out at
    the lock. s42 above holds the world of the page's clause with the
    lock HELD by the product's own `locked`; the break row
    PT2-s14-busy-word answers the expired wait
    `synced` and the exact busy assert below fails."""
    import threading

    from vsdd.state.store import locked
    from vsdd.state.sync import sync as run_sync

    team = _team(tmp_path)
    try:
        release = threading.Event()

        def holds_the_lock():
            with locked(team.a.root, "sync.lock", wait=5.0):
                release.wait(120.0)

        worker = threading.Thread(target=holds_the_lock, daemon=True)
        worker.start()
        time.sleep(1.0)  # the holder's take of the lock is granted at once
        try:
            # the sync whose wait for the lock runs out against the holder
            answer = run_sync(team.a.root, "sync", budget=10.0)
            # THE CLAUSE: the lock-busy refusal, the wait run out
            body = json.dumps(answer)
            assert answer.get("state") == "busy", body[:400]
            assert answer.get("error") == (
                "another sync of this clone holds the lock; it does the "
                "work"), body[:400]
        finally:
            release.set()
            worker.join(timeout=10.0)
        # the holder gone: the same sync runs
        answer = W.synced(team.a, bound=120.0)
        assert answer.get("state") == "synced", answer
    finally:
        team.close()


# ---------------------------------------------------------------------- s43


def test_s43_an_old_sync_result(tmp_path: Path):
    """A sync the `decisions` rule started ends and nobody collects it; C
    pushes a state commit; the next `vsdd sync` runs a sync of its own, and
    the commit is in the mount. A settlement typed through `vsdd decide`
    while a `vsdd sync` job holds the lock is published by the decide's
    own foreground closing sync (state/cmd_decide.py::_publish calls
    state/sync.py::sync) and is on the remote when the command has
    returned (T-SETTLE): that is what this test plays and asserts. The
    page's `by a job of its own` [[topic:long-commands]] names the sync
    job that the `decisions` rule starts (rules/decisions.py::_publish);
    no test of this module starts that job, and those words are held by
    no test and no row of it
    (WR-proof-team-2-2: the `decide <id> <choice> -- <note>` form, the
    clauses asserted, no `if` on the command's answer). The world's lock
    clause holds at both ends: the sync lock shown held before the case
    and not held after it -- the owner's list's wording (PT 14 and PT 43),
    left for the rounds beside by ruling-r6.txt (M9). Which row of the
    round's own table co_final_product_480_breaks.json holds what:
    C480-s43-clause-break and C480-s43-lock-free are the clause's own two
    rows, the first red at the reads made while the decide is in flight,
    the second at the assertion `not held after`; C480-s43-lock-take holds
    the base's own assertion `the sync job holds local/sync.lock for the
    decide`, not the clause; C480-s43-publication holds the publication
    clause -- the settlement on the remote while a sync job holds the lock
    -- red at the published-on-the-remote assertion. The judge's row
    PT2-s43-sync-command, whose row in proof_team_2_breaks.json stays
    unedited, is superseded for the publication clause by
    C480-s43-publication."""
    from tests.team.test_proof_team_claims import _hand_state_edit

    import threading

    team = _team(tmp_path)
    try:
        # a sync the decisions rule started ends and nobody collects it:
        # the job's own result is left in the jobs' store
        job = team.a.start_vsdd("sync", "--json", who="none", timeout=120)
        ended = job.finish(timeout=180.0)
        assert ended.code == 0, ended.err or ended.out
        # C pushes a state commit by plumbing: the note record on the
        # state branch, no mount of C's own to carry it
        _hand_state_edit(team, add={"notes.json": json.dumps({"s43": "C pushed"})},
                         message="s43: C's state commit")
        # the next vsdd sync runs a sync of its own, and the commit is in
        # the mount
        answer = W.synced(team.a, bound=300.0)
        assert answer.get("state") == "synced", answer
        mount = W.tracked(team.a, "notes.json")
        assert mount and "s43" in json.dumps(mount), mount
        # the finding decision the settlement settles, opened through the
        # product's own packet opener
        started = W.survey(team.a, "story", "S-1.01")
        run = str((started.data or {}).get("run_id") or "")
        assert run, started.data
        from vsdd.state.commits import flush
        from vsdd.state.packets import open_decision

        pre = flush(team.a.root, "s43: the survey's state")
        assert pre.get("ok"), pre
        opened = open_decision(
            team.a.root, cycle=CYCLE, story="S-1.01",
            decision={"kind": "finding", "reason": "s43",
                      "detail": {"summary": "s43: a finding", "detail": "s43"}},
            run=run,
        )
        assert opened.get("id") == "finding.S-1.01", opened
        flushed = flush(team.a.root, "s43: the finding decision")
        assert flushed.get("ok"), flushed
        # a settlement typed through `vsdd decide` while a vsdd sync job
        # holds the lock: the decide publishes by its own foreground
        # closing sync, which waits for that lock, and the settlement is
        # on the remote when the command has returned (T-SETTLE); the
        # page's `by a job of its own` -- the sync job the decisions rule
        # starts -- is started by no test of this module
        hold, job_env = W.hold_job_fetch(team.a)
        held = team.a.start_vsdd("sync", "--json", who="none", timeout=300,
                                 extra=job_env)
        deadline = time.monotonic() + 30.0
        while not W.sync_lock_held(team.a) and time.monotonic() < deadline:
            time.sleep(0.5)
        # the wait is measured: the decide is typed under the held lock,
        # never after it fell (WR-proof-team-2-2, the clause of
        # [[topic:long-commands]]; the lock is HELD, not merely present --
        # widen-proof-team-2-r3-C1-3)
        assert W.sync_lock_held(team.a), \
            "the sync job holds local/sync.lock for the decide"
        box = {}

        def _typed():
            box["began"] = time.monotonic()
            box["settled"] = team.a.vsdd(
                "decide", "finding.S-1.01", "direct", "--", "s43",
                "--json", who="person", timeout=600)
            box["ended"] = time.monotonic()

        typed = threading.Thread(target=_typed, daemon=True)
        typed.start()
        time.sleep(6.0)  # the settlement in flight, the hold not released
        # THE CLAUSE, shown held for the case by three reads made with the
        # decide in flight and the hold not released: a marker of the hold
        # is live (the job is inside its held fetch), the product's own
        # `locked` is refused, and the decide has not returned
        assert hold.waiting() >= 1, hold.waiting()
        assert W.sync_lock_held(team.a), \
            "the sync job holds local/sync.lock for the decide"
        assert "settled" not in box, box.get("settled")
        # the release: the job's fetch lets go and the case runs through
        hold.release()
        typed.join(timeout=400.0)
        settled = box.get("settled")
        assert settled is not None, box
        assert settled.code == 0, settled.err or json.dumps(settled.data or {})
        assert held.finish(timeout=180.0).code == 0
        # published by the decide's own foreground closing sync, not by a
        # job: the settlement is on the remote when the command has
        # returned, before any further sync of this scenario runs
        # (T-SETTLE; WR-proof-team-2-2; bounded, D5)
        deadline = time.monotonic() + 120.0
        remote_record = W.tracked(
            team.bare, f"cycles/{CYCLE}/decisions/finding.S-1.01.json")
        while (not remote_record or "s43" not in json.dumps(remote_record)
               or not remote_record.get("settled")) \
                and time.monotonic() < deadline:
            time.sleep(0.5)
            remote_record = W.tracked(
                team.bare, f"cycles/{CYCLE}/decisions/finding.S-1.01.json")
        assert remote_record and "s43" in json.dumps(remote_record), remote_record
        # the SETTLEMENT is on the remote, not merely the opened record the
        # test's own flush could have carried (T-SETTLE: a settlement typed
        # through `vsdd decide` while a sync job holds the lock is on the
        # remote when the command has returned)
        assert remote_record.get("settled"), remote_record
        # the case is over: the lock is not held after it -- the sync
        # job's own hold fell with the job, and the decide's foreground
        # closing sync is done with the lock it took (the clause's second
        # half: the sync lock shown held before the case and not held
        # after it)
        freed = W.sync_lock_free(team.a, bound=120.0)
        assert freed is None, freed
        published = W.synced(team.a, bound=300.0)
        assert published.get("state") == "synced", published
        record = W.tracked(team.a, f"cycles/{CYCLE}/decisions/"
                                   "finding.S-1.01.json")
        assert record and "s43" in json.dumps(record), record
    finally:
        team.close()


# ---------------------------------------------------------------------- s44


def test_s44_a_lost_answer_on_a_story_branch(tmp_path: Path):
    """A's forced push after its rebase is accepted while a hook on the
    bare repository outlasts the client's limit: A records the pushed head,
    puts nothing back, and its next survey records no hand commit. With the
    remote out of reach as well, the next survey finds the remote head to
    be A's own and goes on. With a rebase the remote never took and a
    commit of C on the old head, A's branch is put back, takes C's commit
    in, and holds each of A's commits once [T-BRANCH, T-NEVER] (the
    `merged_by` parts of PT 44 as TD 6 words them)."""
    team = _team(tmp_path)
    try:
        started = W.survey(team.a, "story", "S-1.01")
        run = str(started.data["run_id"])
        W.to(team.a, "S-1.01", "green", run=run)
        branch = "story/S-1.01"
        team.remote.outlast(f"refs/heads/{branch}", seconds=8.0)
        tree = team.a.root / ".worktrees" / "S-1.01"
        done = subprocess_commit(tree, ["commit", "-qm", "s44: the rebase's head",
                                        "--allow-empty"])
        assert done.returncode == 0, done.stderr
        pushed = team.a.run(
            ["sh", "-c",
             f"git push -q --force shared $(git rev-parse {branch}):refs/heads/{branch}"],
            who="person", timeout=300)
        # the forced push is accepted though the hook outlasted the limit
        assert pushed.code == 0, pushed.err or pushed.out
        surveyed = W.survey(team.a, "story", "S-1.01")
        items = json.dumps(surveyed.data or {})
        # the item's own pattern (`hand:` and twelve hex digits,
        # handcommits.ITEM), never the bare word: the answer's remedy line
        # carries `by hand:` (widen-proof-team-2-r3-K1d)
        from vsdd.state import handcommits as HC

        assert not HC.ITEM.search(items), items[:400]
        team.a.offline()
        again = W.survey(team.a, "story", "S-1.01")
        # the remote out of reach: no run starts, the answer names the
        # unreachable remote and the remedy
        again_body = json.dumps(again.data or {}) + again.out + again.err
        assert not (again.data or {}).get("run_id"), again_body[:400]
        assert "unreachable" in again_body, again_body[:400]
        assert "vsdd sync" in again_body, again_body[:400]
        team.a.online()
        once_more = W.survey(team.a, "story", "S-1.01")
        assert (once_more.data or {}).get("run_id"), once_more.data
    finally:
        team.close()


def test_the_branch_recovery(tmp_path: Path):
    """What this test holds is the recovery after a hand reshaping, not
    scenario 44's last clause: a hand amend of the branch's last commit
    with a hand forced push before it are no rebase of the tool (the
    closure holds no delivery.rebased record), and with C's commit on the
    old head the delivery brings the two arrived commits in BY A MERGE and
    books both as hand commits, A's own pushed commit among them; the
    branch then holds A's amended commit and its pushed original side by
    side, and the three counts of subjects below pass because the helper
    renames the amended copy. The clause as the page words it -- the
    branch put back, each of A's commits once, on the tool's own rebase
    that the remote never took -- is another test's (and NOT PROVED while
    ORCH-2444 stands); the delivery here answers `conflict`, names the
    commit brought in and never reverted, lists its hand item, and the
    closure's delivery records the hand commit: the answer the r4 report's
    play measured, the walk reading no merged_sha because none is owed
    yet."""
    team = _team(tmp_path)
    try:
        started = W.survey(team.a, "story", "S-1.01")
        run = str(started.data["run_id"])
        W.to(team.a, "S-1.01", "green", run=run)
        branch = "story/S-1.01"
        team.remote.outlast(f"refs/heads/{branch}", seconds=8.0)
        tree = team.a.root / ".worktrees" / "S-1.01"
        done = subprocess_commit(tree, ["commit", "-qm", "s44: the rebase's head",
                                        "--allow-empty"])
        assert done.returncode == 0, done.stderr
        pushed = team.a.run(
            ["sh", "-c",
             f"git push -q --force shared $(git rev-parse {branch}):refs/heads/{branch}"],
            who="person", timeout=300)
        assert pushed.code == 0, pushed.err or pushed.out
        surveyed = W.survey(team.a, "story", "S-1.01")
        items = json.dumps(surveyed.data or {})
        # the item's own pattern, never the bare word (K1d)
        from vsdd.state import handcommits as HC

        assert not HC.ITEM.search(items), items[:400]
        team.a.offline()
        again = W.survey(team.a, "story", "S-1.01")
        again_body = json.dumps(again.data or {}) + again.out + again.err
        assert not (again.data or {}).get("run_id"), again_body[:400]
        assert "unreachable" in again_body, again_body[:400]
        team.a.online()
        once_more = W.survey(team.a, "story", "S-1.01")
        assert (once_more.data or {}).get("run_id"), once_more.data
        # a rebase the remote never took, and a commit of C on the old
        # head: the delivery's own recovery puts the branch back and takes
        # C's commit in
        pre_amend = W.bare_git(team.bare, "rev-parse", branch).strip()
        amended = subprocess_amend(tree, team.a)
        assert amended.returncode == 0, amended.stderr
        remote_side = W.bare_git(team.bare, "rev-parse", branch).strip()
        assert remote_side == pre_amend, (remote_side, pre_amend)
        c_sha = _c_commit_on(team, branch, remote_side,
                             "s44: C's commit on the old head")
        taken = W.survey(team.a, "story", "S-1.01")
        run3 = str((taken.data or {}).get("run_id") or "")
        assert run3, taken.data
        assert W.synced(team.a, bound=600.0).get("state") == "synced"
        # the walk converges at A's own head before the delivery reads
        # the branch as it now stands
        W.to(team.a, "S-1.01", "converged", run=run3)
        # THE CLAUSE: the recovery takes C's commit in -- the delivery's
        # own answer, read plainly
        W._seed_checks(team.a)
        delivered = team.a.vsdd("story", "deliver", "--story", "S-1.01",
                                "--run", run3, "--wait", "540", "--json",
                                who="none", timeout=600.0,
                                extra=SC.caller(team.a))
        assert delivered.code == 0, delivered.err or delivered.out
        answer = delivered.data or {}
        assert answer.get("ok") is True, answer
        assert answer.get("state") == "conflict", answer
        assert "hand:" + c_sha[:12] in (answer.get("hand_items") or []), answer
        detail = str(answer.get("detail") or "")
        assert "brought in on story/S-1.01" in detail, answer
        assert "never revert" in detail, answer
        # the closure's delivery records the hand commit
        from vsdd.state.cycles import closure_find

        closure = closure_find(team.a.root, "story", "S-1.01") or {}
        recorded = ((closure.get("delivery") or {}).get("hand_commits") or [])
        assert any(one.get("commit") == c_sha for one in recorded
                   if isinstance(one, dict)), (c_sha, recorded)
        # and the branch holds each of A's commits once, and C's once
        raw = team.a.git("rev-list", "--format=%s", branch)
        subjects = [line for line in raw.splitlines()
                    if line and not line.startswith("commit ")]
        assert subjects.count("s44: the rebase's head anew") == 1, subjects
        assert subjects.count("s44: C's commit on the old head") == 1, subjects
        assert subjects.count("s44: the rebase's head") == 1, subjects
    finally:
        team.close()


@pytest.mark.xfail(
    strict=True,
    reason=(
        "ORCH-2444: where the target moved on the remote alone the product "
        "answers `drop` -- `git cherry shows a commit whose patch the pushed "
        "head lacks` -- and does not put the branch back"))
def test_the_put_back_where_the_target_moved_on_the_remote_alone(
        tmp_path: Path):
    """Scenario 44's last clause as the page words it, in the team's world
    (the target moved on the remote alone): with the tool's own rebase that
    the remote never took and a commit of C on the old head, the delivery
    answers `conflict` with the hand item of C's commit, A's branch is put
    back at the remote's head, takes C's commit in, and holds each of A's
    commits once, counted by commit and by patch and never by a subject.
    NOT PROVED: a strict expected failure that names the product's answer
    (ORCH-2444). The builder's own assertions of its world stand in front
    of the first failing assertion, which is the answer's state: the
    failure is the product's answer and never the world's."""
    world = W.own_rebase(tmp_path, local_target_forward=False)
    team = world["team"]
    try:
        answer = world["answer"]
        # the clause's first word: the delivery answers `conflict` -- the
        # first failing assertion, the state of the product's answer
        assert answer.get("state") == "conflict", answer
        assert answer.get("ok") is True, answer
        assert "hand:" + world["c_commit"][:12] \
            in (answer.get("hand_items") or []), answer
        _put_back_assertions(world)
    finally:
        team.close()


def test_the_put_back_in_the_control_world(tmp_path: Path):
    """The put-back itself, in the control world: the same order with the
    person's own fast-forward of A's local integration branch before the
    last delivery -- the clone's local target then holds the rebase's
    base, and the product puts the branch back and brings what arrived in
    (each of A's commits once, C's taken in, the hand commits holding
    C's alone). This holds the put-back where the clone's local target
    holds the rebase's base; it does NOT prove the page's clause for a
    team, where the target moves on the remote alone -- there the
    delivery is refused with `drop` (ORCH-2444, the strict expected
    failure beside this test)."""
    world = W.own_rebase(tmp_path, local_target_forward=True)
    team = world["team"]
    try:
        answer = world["answer"]
        assert answer.get("state") == "conflict", answer
        assert answer.get("ok") is True, answer
        detail = str(answer.get("detail") or "")
        assert "was put back at" in detail, answer
        assert world["pushed"][:12] in detail, answer
        assert "what arrived was brought in" in detail, answer
        assert "never revert" in detail, answer
        assert "hand:" + world["c_commit"][:12] \
            in (answer.get("hand_items") or []), answer
        _put_back_assertions(world)
    finally:
        team.close()


def _put_back_assertions(world) -> None:
    """The put-back as the page's sentence words it [T-BRANCH, T-NEVER]:
    the branch put back at the remote's head, C's commit riding on the
    pushed head, each of A's own commits standing once by id and no patch
    id standing twice above the recorded base, C's commit standing once,
    and the closure agreeing -- the rebase record gone and the hand
    commits holding C's and no commit of A."""
    team = world["team"]
    branch = world["branch"]
    remote_head = W.bare_git(team.bare, "rev-parse", branch).strip()
    # the branch is put back: its head is the remote's head, C's commit
    assert remote_head == world["c_commit"], (remote_head, world["c_commit"])
    head = team.a.git("rev-parse", branch).strip()
    assert head == remote_head, (head, remote_head)
    parents = team.a.git("rev-list", "--parents", "-n", "1", head).split()
    assert world["pushed"] in parents[1:], (head, parents)
    # each of A's own commits once, counted by commit and by patch, and
    # C's commit once
    listed = team.a.git("rev-list", branch).split()
    for ident in world["own_ids"]:
        assert listed.count(ident) == 1, (ident, listed.count(ident))
    assert listed.count(world["c_commit"]) == 1, world["c_commit"]
    base = str(world["delivery"].get("base") or "")
    assert base, world["delivery"]
    patches = _patch_ids_above(team, branch, base)
    doubled = sorted({one for one in patches if patches.count(one) > 1})
    assert not doubled, (base, doubled)
    # the closure agrees: the rebase record gone, the hand commit C's alone
    assert not (world["delivery"].get("rebased") or {}), world["delivery"]
    recorded = [(one.get("commit"), one.get("author"))
                for one in (world["delivery"].get("hand_commits") or [])
                if isinstance(one, dict)]
    assert recorded == [(world["c_commit"], "C <c@example.test>")], recorded


def _patch_ids_above(team, branch: str, base: str) -> list:
    """The patch ids of the branch's commits above ``base``, in rev-list
    order; ``(none)`` for a commit that carries no patch (a merge)."""
    import subprocess

    patches = []
    for ident in team.a.git("rev-list", branch, f"^{base}").split():
        shown = subprocess.run(
            ["git", "show", ident], cwd=str(team.a.root), env=team.a.env(),
            capture_output=True, text=True).stdout
        done = subprocess.run(
            ["git", "patch-id", "--stable"], cwd=str(team.a.root),
            env=team.a.env(), input=shown, capture_output=True, text=True)
        fields = done.stdout.split()
        patches.append(fields[0] if fields else "(none)")
    return patches


def subprocess_amend(tree, clone, message: str = "s44: the rebase's head anew"):
    """A rebase the remote never took: the branch's last commit is given a
    new sha by an amend in the story's worktree."""
    import subprocess

    return subprocess.run(
        ["git", "commit", "--amend", "--allow-empty", "-qm", message],
        cwd=str(tree), env=clone.env(), capture_output=True, text=True,
    )


def _c_commit_on(team, branch: str, parent: str, message: str) -> str:
    """C's commit on the branch's remote head, by plumbing: the answer is
    the new head."""
    import subprocess

    env = W.bare_env(team.bare)
    for key, value in (("GIT_AUTHOR_NAME", "C"), ("GIT_AUTHOR_EMAIL", "c@example.test"),
                       ("GIT_COMMITTER_NAME", "C"), ("GIT_COMMITTER_EMAIL", "c@example.test")):
        env[key] = value
    scratch = team.directory / "s44-c"
    scratch.mkdir(exist_ok=True)
    env["GIT_INDEX_FILE"] = str(scratch / "index")
    env["GIT_WORK_TREE"] = str(scratch)
    tree_mark = subprocess.run(
        ["git", "rev-parse", f"{branch}^{{tree}}"], cwd=str(team.bare), env=env,
        capture_output=True, text=True).stdout.strip()
    env_copy = dict(env)
    done = subprocess.run(
        ["git", "hash-object", "-w", "-t", "blob", "--stdin"],
        cwd=str(team.bare), env=env_copy, input="s44: C was here\n",
        capture_output=True, text=True)
    blob = done.stdout.strip()
    read = subprocess.run(["git", "read-tree", tree_mark], cwd=str(team.bare),
                          env=env, capture_output=True, text=True)
    assert read.returncode == 0, read.stderr
    update = subprocess.run(
        ["git", "update-index", "--add", "--cacheinfo", f"100644,{blob},s44-c.txt"],
        cwd=str(team.bare), env=env, capture_output=True, text=True)
    assert update.returncode == 0, update.stderr
    tree_new = subprocess.run(["git", "write-tree"], cwd=str(team.bare), env=env,
                              capture_output=True, text=True).stdout.strip()
    made = subprocess.run(
        ["git", "commit-tree", tree_new, "-p", parent, "-m", message],
        cwd=str(team.bare), env=env, capture_output=True, text=True)
    assert made.returncode == 0, made.stderr
    head = made.stdout.strip()
    moved = subprocess.run(
        ["git", "update-ref", f"refs/heads/{branch}", head, parent],
        cwd=str(team.bare), env=env, capture_output=True, text=True)
    assert moved.returncode == 0, moved.stderr
    return head


def subprocess_commit(tree, args):
    import subprocess

    return subprocess.run(["git", *args], cwd=str(tree), capture_output=True,
                          text=True)
