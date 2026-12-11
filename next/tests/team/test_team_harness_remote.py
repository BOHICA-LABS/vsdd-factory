"""The remote's faults (plan team-harness 7, rows 6 and the ``tm`` rows of
sections 5.1 to 5.3): declines, holds, barriers, outlasting posts, refusals
of arming, and the cut-off clone."""

from __future__ import annotations

import os
import signal
import threading
from pathlib import Path

import subprocess
import time

import pytest

from tests.team.harness import HarnessError, make_team
from tests.team.remote import Hold


def _state_commit(team, clone_name: str, message: str):
    clone = getattr(team, clone_name)
    clone.git("-C", ".factory", "commit", "--allow-empty", "-qm", message)


def _state_push(team, clone_name: str, branch: str = "factory-artifacts",
                extra=None):
    clone = getattr(team, clone_name)
    return clone.run(
        ["git", "push", clone.remote_name, branch], who="none", timeout=10,
        extra=extra,
    )


def test_tm_decline(tmp_path: Path):
    """Accepted first; then exit 1, the head unmoved; another ref passes."""
    team = make_team(tmp_path)
    try:
        assert _state_push(team, "a").code == 0
        before = team.remote.head("factory-artifacts")
        decline = team.remote.decline(message="kept back")
        assert isinstance(decline, Hold)
        _state_commit(team, "a", "declined work")
        done = _state_push(team, "a")
        assert done.code == 1
        assert "kept back" in done.err
        assert "team-harness:" in done.err
        assert team.remote.head("factory-artifacts") == before
        # another ref passes: the decline names one ref
        other = team.a.run(
            ["git", "push", "shared", "develop"], who="none", timeout=10
        )
        assert other.code == 0
    finally:
        team.close()


def test_tm_plain_remote(tmp_path: Path):
    """5.2's start row: with no rule every update of a real remote passes —
    a ``--force-with-lease`` rewrite of the state branch (the form of
    ``commits``' and ``sync_push``'s push) and the ``mount.rc_push_command``
    remedy of the product's own refusal both exit 0 (WR-team-harness-3)."""
    from vsdd.state.mount import RC_BRANCH, STATE_BRANCH, rc_push_command

    team = make_team(tmp_path)
    try:
        _state_commit(team, "a", "plain one")
        assert _state_push(team, "a").code == 0
        tip = team.remote.head(STATE_BRANCH)
        # a lease rewrite: rewind the mount branch and push it back by lease
        team.a.git("-C", ".factory", "reset", "--hard", "HEAD~1")
        _state_commit(team, "a", "rewritten under lease")
        leased = team.a.run(
            ["git", "push", "--force-with-lease="
             + f"refs/heads/{STATE_BRANCH}:{tip}", "shared", STATE_BRANCH],
            who="none", timeout=10,
        )
        assert leased.code == 0, leased.err
        rewritten = team.remote.head(STATE_BRANCH)
        # the product's remedy: move the remote's state branch aside — the
        # rc branch created from the remote's own state, the state branch
        # deleted there — both one deletion-carrying push
        remedy = rc_push_command("shared")
        done = team.a.run(["git", *remedy[1:]], who="none", timeout=10)
        assert done.code == 0, done.err
        assert team.remote.head(STATE_BRANCH) is None
        assert team.remote.head(RC_BRANCH) == rewritten
    finally:
        team.close()


def _timed_hold_entered(hold: Hold, *, bound: float) -> "tuple[bool, int]":
    """Whether a hook has entered the armed hold within ``bound`` seconds,
    and the live markers the answering poll saw. A timed hold's marker lives
    only as long as the hold, and the hook counts whole seconds of the wall
    clock, so the marker can be gone before a test first looks (ORCH-2389:
    ``not_reached`` on a hosted macOS leg, the push itself accepted). What a
    passed hold leaves behind is the ``waiting`` directory, which the hook's
    wait loop alone makes: it stands as evidence beside a live marker."""
    waiting = hold.directory / "waiting"
    end = time.monotonic() + bound
    while time.monotonic() < end:
        live = hold.waiting()
        if live or waiting.is_dir():
            return True, live
        time.sleep(0.05)
    return False, 0


def _delayed_push(tmp_path: Path, *, poll_behind_the_push: bool):
    """One push through a hold of two seconds on a fresh team, and what stays
    true behind a hold that has passed by its seconds."""
    team = make_team(tmp_path)
    try:
        _state_commit(team, "a", "delayed")
        seconds = 2
        hold = team.remote.hold(seconds=seconds)
        waiting = hold.directory / "waiting"
        assert not waiting.exists(), "no hook has entered the fresh hold yet"
        started = time.monotonic()
        push = team.a.start(
            ["git", "push", "shared", "factory-artifacts"], who="none", timeout=10
        )
        if poll_behind_the_push:
            # the race itself, without chance: the first look comes only
            # when the push has ended and no marker of the hold can live
            done = push.finish(timeout=15)
            entered, live = _timed_hold_entered(hold, bound=2.0)
            assert live == 0, "no marker outlives its push"
        else:
            entered, live = _timed_hold_entered(hold, bound=10.0)
            done = push.finish(timeout=15)
        elapsed = time.monotonic() - started
        assert entered, "the push never entered the timed hold"
        assert done.code == 0 and not done.timed_out, done.err
        assert not hold.tripped(), "a timed hold is no barrier"
        assert not (hold.directory / "release").exists(), "nobody released it"
        assert not hold.overran(), "it passed by its seconds, not by the bound"
        # the hook counts whole seconds of the wall clock from the second it
        # began in, so a hold of n seconds lasts more than n - 1 of them: the
        # push cannot have ended sooner
        assert elapsed > seconds - 1, elapsed
    finally:
        team.close()


def test_tm_delay(tmp_path: Path):
    """A hold with ``seconds`` passes unreleased; the push is accepted."""
    _delayed_push(tmp_path, poll_behind_the_push=False)


def test_tm_delay_first_look_behind_the_push(tmp_path: Path):
    """The same where the test first looks only when the push has ended and
    the hold's marker is gone (ORCH-2389): the passed hold is still read."""
    _delayed_push(tmp_path, poll_behind_the_push=True)


def test_tm_barrier(tmp_path: Path):
    """F2: twenty rounds of two connected pushes; exactly one push wins a
    round and ``tripped()`` stands in each."""
    team = make_team(tmp_path)
    try:
        def sync(clone):
            clone.git("-C", ".factory", "fetch", clone.remote_name)
            clone.git(
                "-C", ".factory", "reset", "--hard",
                f"{clone.remote_name}/factory-artifacts",
            )

        accepted = 0
        for round_no in range(20):
            sync(team.a)
            sync(team.b)
            _state_commit(team, "a", f"round {round_no} on A")
            _state_commit(team, "b", f"round {round_no} on B")
            hold = team.remote.hold(barrier=2)
            first = team.a.start(
                ["git", "push", "shared", "factory-artifacts"], who="none", timeout=30
            )
            second = team.b.start(
                ["git", "push", "upstream", "factory-artifacts"], who="none", timeout=30
            )
            hold.wait_for(2, bound=60.0)
            one, two = first.finish(timeout=30), second.finish(timeout=30)
            codes = (one.code, two.code)
            assert 0 in codes, (one.err, two.err)
            assert not (one.code == 0 and two.code == 0), "one winner a round"
            accepted += sum(1 for code in codes if code == 0)
            assert hold.tripped(), f"round {round_no} tripped the barrier"
            assert hold.tripped_held() == 2, (
                f"round {round_no}: the barrier tripped at "
                f"{hold.tripped_held()} live pushers, not 2"
            )
            team.remote.clear()
        assert accepted == 20, "each round has exactly one winner"
    finally:
        team.close()


def test_tm_hold_release_and_lost_answer(tmp_path: Path):
    """B's push waits, C's lands, release: B's refused; F3: a push killed at
    its limit leaves the pushed commit on the remote."""
    team = make_team(tmp_path)
    try:
        _state_commit(team, "b", "B's claim")
        hold = team.remote.hold()
        push = team.b.start(
            ["git", "push", "upstream", "factory-artifacts"], who="none", timeout=8
        )
        hold.wait_for(1, bound=10.0)
        # C pushes while the hook holds B: TEAM_BYPASS stands the hook down.
        # C builds its own commit on the remote's head, so B's held push is
        # refused on the release (the plan's tm:hold_release).
        team.c.git("fetch", "origin", "factory-artifacts")
        c_head = team.c.git("rev-parse", "FETCH_HEAD").strip()
        c_new = team.c.commit_on(c_head, "C's hand commit while B waits")
        landed = team.c.push("factory-artifacts", c_new)
        assert landed.code == 0, landed.err
        hold.release()
        done = push.finish(timeout=10)
        assert done.code == 1, "the released push is refused: C's commit is on"
        assert team.remote.head("factory-artifacts") == c_new

        # F3, the lost answer: the client dies at its limit, the remote
        # accepts, and the head on the remote is that commit
        team.b.git("fetch", "upstream")
        team.b.git("-C", ".factory", "reset", "--hard", "upstream/factory-artifacts")
        _state_commit(team, "b", "the lost answer")
        new_head = team.b.git("-C", ".factory", "rev-parse", "HEAD").strip()
        outliving = team.remote.outlast()
        lost = team.b.start(
            ["git", "push", "upstream", "factory-artifacts"], who="none", timeout=2
        )
        answer = lost.finish(timeout=6)
        assert answer.timed_out, "the client died at its limit"
        # the detached outlast hook outlives the killed client (F3,
        # WR-team-harness-12): its waiter is still alive once the killed
        # group is reaped — settled past the corpse window, measured by the
        # process state, never a single instant's read
        waiting_dir = outliving.directory / "waiting"
        end = time.monotonic() + 5.0
        markers = []
        while not markers and time.monotonic() < end:
            if waiting_dir.is_dir():
                markers = sorted(
                    int(one.name) for one in waiting_dir.iterdir()
                    if one.name.isdigit()
                )
            if not markers:
                time.sleep(0.05)
        assert markers, "the outlast hook wrote no waiting marker"
        waiter = markers[0]
        end = time.monotonic() + 5.0
        alive = False
        while time.monotonic() < end:
            state = subprocess.run(
                ["ps", "-o", "stat=", "-p", str(waiter)],
                capture_output=True, text=True,
            ).stdout.strip()
            if state and not state.startswith("Z"):
                alive = True
                break
            time.sleep(0.05)
        assert alive, "the outlast hook died with the client"
        # the update lands on the remote while the answer is lost; under this
        # machine's load it is read once it is there, within the bound
        end = time.monotonic() + 30
        while team.remote.head("factory-artifacts") != new_head \
                and time.monotonic() < end:
            time.sleep(0.1)
        assert team.remote.head("factory-artifacts") == new_head, (
            "the remote accepted while its answer was lost"
        )
        outliving.release()
        end = time.monotonic() + 10
        while outliving.waiting() > 0 and time.monotonic() < end:
            time.sleep(0.05)
        assert outliving.waiting() == 0, "the released hook did not leave"
        assert not outliving.overran()
    finally:
        team.close()


def test_tm_bound(tmp_path: Path, monkeypatch):
    """5.1's bound row: a hold nobody releases fails its scenario by name;
    a held post exits 0 when it overran (5.2's last row)."""
    team = make_team(tmp_path / "bound")
    try:
        _state_commit(team, "a", "overruns")
        hold = team.remote.hold()
        done = _state_push(team, "a", extra={"TEAM_HOLD_BOUND": "2"})
        assert done.code == 1
        assert "team-harness: hold not released in 2 s" in done.err
        assert hold.overran()
        # and close says so, loudly (5.2): a hold nobody released overran
        with pytest.raises(HarnessError) as taken:
            team.close()
        assert taken.value.code == "hold_overran"
    finally:
        team.close()
        monkeypatch.undo()

    team = make_team(tmp_path / "bound-post")
    try:
        hold = team.remote.outlast()
        _state_commit(team, "a", "outlasting")
        done = _state_push(team, "a", extra={"TEAM_HOLD_BOUND": "2"})
        assert done.code == 0, f"a post that overruns still answers 0: {done.err}"
        assert hold.overran()
        with pytest.raises(HarnessError) as taken:
            team.close()
        assert taken.value.code == "hold_overran"
    finally:
        team.close()


def test_tm_wait_for(tmp_path: Path):
    """``wait_for`` that is not reached fails ``not_reached``, naming the
    bound (5.1)."""
    team = make_team(tmp_path)
    try:
        hold = team.remote.hold()
        with pytest.raises(HarnessError) as taken:
            hold.wait_for(3, bound=1.0)
        assert taken.value.code == "not_reached"
    finally:
        team.close()


def test_tm_unreadable(tmp_path: Path):
    """A rule file missing and a hook line not ``<old> <new> refs/...``: the
    push is refused with ``team-harness: unreadable ...`` (5.1)."""
    team = make_team(tmp_path)
    try:
        _state_commit(team, "a", "the unreadable round")
        pre = team.ctl / "pre"
        pre.mkdir()
        done = _state_push(team, "a")
        assert done.code == 1
        assert "team-harness: unreadable" in done.err
        pre.rmdir()

        # the hook's own reading of its stdin: three fields, the third refs/...
        import tests.team.harness as harness

        hook = harness.TESTS / "bin" / "receive-hook"
        line = subprocess.run(
            ["/bin/sh", str(hook), "pre", str(team.ctl)],
            input="dead beef not-a-ref\n",
            capture_output=True, text=True, timeout=30,
        )
        assert line.returncode == 1
        assert "team-harness: unreadable line" in line.stderr
    finally:
        team.close()


def test_tm_rearm(tmp_path: Path):
    """5.3: arming removes the old rule only with the token and no live
    marker; a rule armed while a push waits is ``hold_in_use`` (1.4's refused
    row)."""
    team = make_team(tmp_path)
    try:
        _state_commit(team, "a", "rearm")
        hold = team.remote.hold()
        push = team.a.start(
            ["git", "push", "shared", "factory-artifacts"], who="none", timeout=8
        )
        hold.wait_for(1, bound=10.0)
        with pytest.raises(HarnessError) as taken:
            team.remote.hold(barrier=1)
        assert taken.value.code == "hold_in_use"
        assert (team.ctl / "pre" / "rule").is_file(), "nothing was removed"
        assert hold.waiting() == 1
        hold.release()
        assert push.finish(timeout=10).code == 0
        # released: arming again works
        again = team.remote.hold(barrier=1)
        again.release()
    finally:
        team.close()


def test_tm_offline_proof(tmp_path: Path):
    """5.3: ``offline`` unlinks only a symbolic link to the team's bare
    repository; a regular file is refused, and the link comes back."""
    team = make_team(tmp_path)
    try:
        link = team.directory / "remote" / "b.git"
        assert link.is_symlink()
        assert link.resolve() == team.bare.resolve()
        team.b.offline()
        assert not link.exists()
        team.b.online()
        assert link.is_symlink() and link.resolve() == team.bare.resolve()
        link.unlink()
        link.write_text("not a link", encoding="utf-8")
        with pytest.raises(HarnessError) as taken:
            team.b.offline()
        assert taken.value.code == "not_link"
        link.unlink()
        team.b.online()
    finally:
        team.close()


def test_tm_offline(tmp_path: Path):
    """B cut off: B's ``ls-remote`` is 128 while A's is 0, then B's is 0."""
    team = make_team(tmp_path)
    try:
        team.b.offline()
        cut = team.b.run(["git", "ls-remote", "upstream"], who="none", timeout=10)
        assert cut.code == 128
        alive = team.a.run(["git", "ls-remote", "shared"], who="none", timeout=10)
        assert alive.code == 0
        team.b.online()
        back = team.b.run(["git", "ls-remote", "upstream"], who="none", timeout=10)
        assert back.code == 0
    finally:
        team.close()


def test_tm_fetch_hold(tmp_path: Path):
    """B's fetch and listing wait, A's not (3.2's fetch phase, T3): the
    hold's waiting marker is seen, the held listing is alive, and the
    release lets it through."""
    team = make_team(tmp_path)
    try:
        hold = team.b.hold_fetches()
        listing = team.b.start(["git", "ls-remote", "upstream"], who="none", timeout=3)
        hold.wait_for(1, bound=10.0)
        assert listing._proc.poll() is None, "the listing waits under the hold"
        others = team.a.run(["git", "ls-remote", "shared"], who="none", timeout=10)
        assert others.code == 0, "A's listing does not wait"
        hold.release()
        released = listing.finish(timeout=15)
        assert released.code == 0 and not released.timed_out, released.err
        assert team.remote.take_overran() is None
    finally:
        team.close()


def test_tm_clear(tmp_path: Path):
    """``clear`` waits bounded for the held hook to go: with the waiting
    hook frozen until the release ``clear`` itself wrote is observed, the
    held push lands, the phase directory is gone whole, and a push after
    the clear passes with no rule at all (WR-team-harness-2)."""
    team = make_team(tmp_path)
    frozen = None
    box = []
    try:
        _state_commit(team, "a", "before the clear")
        hold = team.remote.hold()
        push = team.a.start(
            ["git", "push", "shared", "factory-artifacts"],
            who="none",
            timeout=60,
            extra={"TEAM_HOLD_BOUND": "20"},
        )
        hold.wait_for(1, bound=10.0)
        # the waiting hook is frozen with its marker on the disk: only its
        # SIGCONT, after clear's release is seen, lets the marker go
        waiting = team.ctl / "pre" / "waiting"
        frozen = int(sorted(one.name for one in waiting.iterdir())[0])
        os.kill(frozen, signal.SIGSTOP)
        thread = threading.Thread(
            target=lambda: box.append(_cleared(team)), daemon=True
        )
        thread.start()
        end = time.monotonic() + 10.0
        while not (team.ctl / "pre" / "release").exists() \
                and time.monotonic() < end:
            time.sleep(0.05)
        # a clear that does not wait for the marker is done by now; the real
        # clear cannot end but through the continued hook
        thread.join(timeout=1.0)
        os.kill(frozen, signal.SIGCONT)
        thread.join(timeout=30.0)
        assert not thread.is_alive(), "clear did not end after the continue"
        assert box and box[0] is None, box
        assert not (team.ctl / "pre").exists(), "the phase directory is gone whole"
        done = push.finish(timeout=30)
        assert done.code == 0 and not done.timed_out, done.err
        # a push after the clear passes with no rule at all
        _state_commit(team, "a", "after the clear")
        plain = _state_push(team, "a")
        assert plain.code == 0, plain.err
    finally:
        if frozen is not None:
            try:
                os.kill(frozen, signal.SIGCONT)
            except OSError:
                pass
        team.close()


def _cleared(team):
    """``Remote.clear`` run off the test's thread, its failure boxed."""
    try:
        team.remote.clear()
    except HarnessError as taken:
        return taken
    return None


def test_tm_no_ctl(tmp_path: Path):
    """The hook's own guard: a control directory without its token file
    refuses the push loudly, with ``team-harness: no control directory``
    (WR-team-harness-6)."""
    team = make_team(tmp_path)
    try:
        team.remote.decline(message="beside the point")
        _state_commit(team, "a", "the no-ctl round")
        token = team.ctl / ".team-harness"
        away = team.ctl / ".team-harness.away"
        token.rename(away)
        try:
            done = _state_push(team, "a")
            assert done.code == 1, (done.out, done.err)
            assert "team-harness: no control directory" in done.err, done.err
        finally:
            away.rename(token)
        # with the token back, the armed rule governs again, not the guard
        _state_commit(team, "a", "the token is back")
        back = _state_push(team, "a")
        assert back.code == 1
        assert "beside the point" in back.err, back.err
    finally:
        team.close()


def test_tm_bad_ref(tmp_path: Path):
    """A ref that is neither ``*`` nor ``refs/heads/...`` is ``bad_ref`` for
    every arming call, before any rule is written (WR-team-harness-12)."""
    team = make_team(tmp_path)
    try:
        for arming in (
            lambda: team.remote.decline("refs/tags/v1"),
            lambda: team.remote.hold("refs/tags/v1"),
            lambda: team.remote.outlast("refs/tags/v1"),
        ):
            with pytest.raises(HarnessError) as taken:
                arming()
            assert taken.value.code == "bad_ref"
        assert not (team.ctl / "pre").exists()
        assert not (team.ctl / "post").exists()
    finally:
        team.close()


def test_tm_fetch_rearm(tmp_path: Path):
    """Re-arming the clone's fetch rule goes through the one ``_arm``: the
    old rule's signals — its release among them — do not govern the new
    hold (WR-team-harness-2)."""
    team = make_team(tmp_path)
    try:
        first = team.b.hold_fetches()
        listing = team.b.start(["git", "ls-remote", "upstream"], who="none", timeout=5)
        first.wait_for(1, bound=10.0)
        first.release()
        done = listing.finish(timeout=15)
        assert done.code == 0 and not done.timed_out, done.err
        # re-armed: the first hold's release is gone with the old rule, so
        # it cannot stand the second hold down
        second = team.b.hold_fetches()
        assert not (team.ctl / "fetch-b" / "release").exists(), \
            "the old release file survived the re-arm"
        again = team.b.start(["git", "ls-remote", "upstream"], who="none", timeout=5)
        second.wait_for(1, bound=10.0)
        assert again._proc.poll() is None, "the new hold is held"
        second.release()
        finished = again.finish(timeout=15)
        assert finished.code == 0 and not finished.timed_out, finished.err
        assert team.remote.take_overran() is None
    finally:
        team.close()
