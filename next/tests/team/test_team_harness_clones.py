"""The team the harness builds (plan team-harness 7, rows 1, 2 and 10; the
refusals of 3.1 and ``close`` of 5.2)."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from tests.team.harness import (
    ADDRESS,
    B_SKEW,
    ADA,
    GRACE,
    HarnessError,
    loopback_bindable,
    make_team,
)


def _branches_on_the_remote(team) -> bool:
    heads = (team.remote.head("develop"), team.remote.head("factory-artifacts"))
    return all(heads)


def test_tc_built(tmp_path: Path):
    """Row 1: A ``shared``, B ``upstream``, no ``origin``; two identities;
    both branches on the remote; B mounted by the real init; C without
    ``.factory``; team use off."""
    with make_team(tmp_path) as team:
        a, b, c = team.a, team.b, team.c
        assert a.git("config", "user.name").strip() == ADA.name
        assert b.git("config", "user.name").strip() == GRACE.name
        assert b.git("config", "remote.upstream.url").strip() == ADDRESS
        assert a.git("config", "remote.shared.url").strip() == ADDRESS
        for clone in (a, b):
            remotes = clone.git("remote").split()
            assert "origin" not in remotes
        assert _branches_on_the_remote(team)
        assert (b.root / ".factory" / "factory.toml").is_file()
        assert b.record() is None, "team use off: no clone record"
        # B mounts and is given the notice (PT 17): team use is off there
        b_reply = b.init_result.data
        assert b_reply["team"]["use"] == "off"
        assert b_reply["notice"], b_reply
        assert not (c.root / ".factory").exists()
        # the remotes of the clones resolve through the links to the bare
        # repository: a fetch works while every link is in place
        b.git("fetch", "upstream")
        # B's clock is B_SKEW behind in its children (row 4 measures it)
        assert b.skew == B_SKEW and a.skew == 0


def test_tc_joined(tmp_path: Path):
    """Row 2 and Q13's order: with ``team=True``, A commits a state file,
    ``flush`` does not answer ``failed``, and ``vsdd sync`` ended ``synced``
    (the build refused otherwise); both records; A's state branch tracks
    ``shared``. A team built with step 1 left out — ``team.enabled`` set and
    no record — flushes with M-NOREC."""
    from tests.unit._repo import set_keys
    from vsdd.state.commits import flush
    from vsdd.state.sync import M_NOREC

    from tests.team.harness import _environ

    team = make_team(tmp_path, team=True)
    try:
        team.require_records()
        a_record = team.a.record()
        b_record = team.b.record()
        assert a_record["how"] == "switched" and a_record["label"] == "clone-a"
        assert b_record["label"] == "clone-b"
        assert team.a.git(
            "config", "branch.factory-artifacts.remote"
        ).strip() == "shared"
        reply_team = team.b.init_result.data.get("team", {})
        assert reply_team.get("use") == "on" and reply_team.get("joined") is True
        assert reply_team.get("remote") == "upstream"
        # Q13: a state file committed on A, the flush does not fail. The
        # in-process calls run under A's closed environment, never the
        # runner's (WR-team-harness-5).
        note = team.a.root / ".factory" / "joined-note.txt"
        note.write_text("while joined\n", encoding="utf-8")
        team.a.git("-C", ".factory", "add", "joined-note.txt")
        team.a.git("-C", ".factory", "commit", "-qm", "a state file while joined")
        with _environ(team.a.env()):
            answer = flush(team.a.root, "team-harness: tc_joined")
        assert answer.get("ok"), answer
        # every commit the team holds is authored by the identities the
        # harness pinned, by the builder or by a clone (WR-team-harness-5)
        for repo in (team.a.root, team.b.root):
            names = set(
                team.a.git("-C", str(repo), "log", "--all", "--format=%an")
                .strip().splitlines()
            )
            assert names <= {"Factory Test", "Ada", "Grace", "Hand"}, names
    finally:
        team.close()

    # the inverted case: step 1 (the record) left out, the same flush fails
    # with M-NOREC (the break: team.enabled set before the record)
    team = make_team(tmp_path / "inverted")
    try:
        with _environ(team.a.env()):
            set_keys(team.a.root, "team", enabled=True)
            result = flush(team.a.root, "team-harness: tc_joined inverted")
        assert not result["ok"], result
        assert result.get("error") == M_NOREC, result
    finally:
        team.close()


def test_tc_refusals(tmp_path: Path, monkeypatch):
    """3.1's refusals leave nothing created (5.1, row 1)."""
    # a directory inside a work tree
    inner = tmp_path / "inside"
    inner.mkdir()
    subprocess.run(["git", "init", "-q", str(tmp_path / "wrappy")], check=True)
    (tmp_path / "wrappy" / "x").mkdir()
    with pytest.raises(HarnessError) as taken:
        make_team(tmp_path / "wrappy" / "x")
    assert taken.value.code == "inside_work_tree"
    assert not (tmp_path / "wrappy" / "x" / "remote").exists()

    # an existing path
    occupied = tmp_path / "occupied"
    (occupied / "remote").mkdir(parents=True)
    with pytest.raises(HarnessError) as taken:
        make_team(occupied)
    assert taken.value.code == "exists"

    # a project builder that brings its own remote
    from tests.unit import _repo

    def with_remote(directory):
        return _repo.make_project(directory, remote=True)

    spot = tmp_path / "remotey"
    with pytest.raises(HarnessError) as taken:
        make_team(spot, project=with_remote)
    assert taken.value.code == "has_remote"
    assert not (spot / "remote").exists(), "the team's own tree is not created"

    # no git
    import tests.team.harness as harness

    monkeypatch.setattr(harness.shutil, "which", lambda name, path=None: None)
    with pytest.raises(HarnessError) as taken:
        make_team(tmp_path / "nogit")
    assert taken.value.code == "no_git"
    monkeypatch.undo()

    # a skew above 0
    team = make_team(tmp_path / "plain")
    try:
        with pytest.raises(HarnessError) as taken:
            team.clone("late", "upstream", person=GRACE, skew=60)
        assert taken.value.code == "bad_skew"

        # a second clone of the same name: exists, whatever the name is
        # (WR-team-harness-11)
        team.clone("solo", "upstream", person=GRACE, init=False)
        with pytest.raises(HarnessError) as taken:
            team.clone("solo", "upstream", person=GRACE, init=False)
        assert taken.value.code == "exists"

        # a count that is no integer is bad_count, not a ValueError
        from tests.team.history import long_history

        with pytest.raises(HarnessError) as taken:
            long_history(team.bare, "gone", "many")
        assert taken.value.code == "bad_count"

        # a clone's closed environment without git is no_git, never a
        # TypeError of a missed finder (WR-team-harness-11)
        import tests.team.harness as harness

        monkeypatch.setattr(harness.shutil, "which", lambda name, path=None: None)
        with pytest.raises(HarnessError) as taken:
            team.a.env()
        assert taken.value.code == "no_git"
        monkeypatch.undo()
    finally:
        team.close()


def test_tc_close(tmp_path: Path):
    """5.2: ``close`` releases every hold — a held push and a held fetch
    still armed on the way in — puts every link back and stops the sshd;
    twice is harmless (WR-team-harness-2). The held fetch rides A, whose
    link is never taken: a freed wrapper execs through its link while the
    close is still restoring B's (the release precedes the online loop)."""
    team = make_team(tmp_path)
    link = team.directory / "remote" / "b.git"
    assert link.is_symlink()
    # a held fetch that stays armed across the close: the close releases it,
    # and the listing it held ends 0 (WR-team-harness-2)
    team.a.git("commit", "--allow-empty", "-qm", "for close")
    fetch_hold = team.a.hold_fetches()
    listing = team.a.start(["git", "ls-remote", "shared"], who="none", timeout=10)
    fetch_hold.wait_for(1, bound=10.0)
    # a held push, released by the close
    hold = team.remote.hold()
    push = team.a.start(["git", "push", "shared", "develop"], who="none", timeout=10)
    hold.wait_for(1, bound=10.0)
    # a link simply gone, and an sshd of the team's own
    link.unlink()
    with_sshd = loopback_bindable()
    if with_sshd:
        sshd = team.sshd()

    team.close()

    assert link.is_symlink(), "the links are put back"
    assert hold.waiting() == 0, "the holds are released"
    assert fetch_hold.waiting() == 0, "the fetch hold is released by the close"
    done = push.finish(timeout=30)
    assert done.code == 0 and not done.timed_out, done.err
    released = listing.finish(timeout=30)
    assert released.code == 0 and not released.timed_out, released.err
    if with_sshd:
        assert not sshd.alive, "the team's sshd is stopped"
    team.close()  # twice is harmless
    assert link.is_symlink(), "still harmless twice"


def test_tc_close_timeout(tmp_path: Path, monkeypatch):
    """``close`` whose ``clear`` times out still puts the links back and
    stops the sshd, and raises ``clear_timeout`` after all three
    (WR-team-harness-C1-1). The bound is a phase whose waiting marker
    belongs to a sleep of the test's own; a real held fetch on the side is
    released by the same close, so its listing ends 0. The held fetch rides
    B, so the link taken away is A's: a freed wrapper execs through its own
    link while the close is still restoring the other (the release precedes
    the online loop)."""
    import tests.team.remote as remote_module

    if not loopback_bindable():
        pytest.skip("a loopback listener is not available on this sandbox")
    team = make_team(tmp_path)
    sleeping = subprocess.Popen(["sleep", "3600"])
    sshd = None
    try:
        monkeypatch.setattr(remote_module, "CLEAR_BOUND", 1.0)
        # the frozen phase: an armed pre rule whose waiting marker belongs
        # to the test's own sleep, which never leaves
        team.remote.hold()
        waiting = team.ctl / "pre" / "waiting"
        waiting.mkdir(parents=True, exist_ok=True)
        (waiting / str(sleeping.pid)).touch()
        # a real held fetch, armed and waiting: the close releases it
        fetch_hold = team.b.hold_fetches()
        listing = team.b.start(
            ["git", "ls-remote", "upstream"], who="none", timeout=10
        )
        fetch_hold.wait_for(1, bound=10.0)
        # a link simply gone (A's) and an sshd of the team's own
        link = team.directory / "remote" / "a.git"
        link.unlink()
        sshd = team.sshd()

        with pytest.raises(HarnessError) as taken:
            team.close()
        assert taken.value.code == "clear_timeout", taken.value

        assert link.is_symlink(), "the link is put back despite the timeout"
        assert not sshd.alive, "the sshd is stopped despite the timeout"
        done = listing.finish(timeout=30)
        assert done.code == 0 and not done.timed_out, done.err
        # (widen-team-harness-r4-C1-1: the former read
        # `assert fetch_hold.waiting() == 0` stood here behind finish and
        # could no longer fail — Hold.waiting counts the markers of living
        # processes, and the wrapper has exited once the listing finished.
        # The release it named is held by the line above, within the
        # listing's own limit, and by the row TH-TC-CLOSE-RELEASE.)
        team.close()  # twice is harmless
        monkeypatch.undo()
    finally:
        sleeping.kill()
        sleeping.wait(timeout=10)
        if sshd is not None:
            try:
                sshd.stop()
            except HarnessError:
                pass
        team.close()


def test_tc_odd_names(tmp_path: Path):
    """Row 10: a team in a directory with a space, an umlaut and a bracket;
    a push held and released there, a fetch held there, a fetch over the
    rewritten address; teams in directories holding a quote and a dollar
    sign, where the hook's own paths are provably quoted (5.1)."""
    directory = tmp_path / "tëam dir [x]"
    team = make_team(directory)
    try:
        assert team.a.root.is_dir()
        team.a.git("commit", "--allow-empty", "-qm", "something to push")
        hold = team.remote.hold()
        push = team.a.start(["git", "push", "shared", "develop"], who="none", timeout=5)
        hold.wait_for(1, bound=10.0)
        assert hold.waiting() == 1
        hold.release()
        done = push.finish(timeout=10)
        assert done.code == 0 and not done.timed_out, done.err
        # a fetch hold holds the listing in the odd directory too
        fetch_hold = team.a.hold_fetches()
        listing = team.a.start(["git", "ls-remote", "shared"], who="none", timeout=5)
        fetch_hold.wait_for(1, bound=10.0)
        assert listing._proc.poll() is None, "the listing waits under the hold"
        fetch_hold.release()
        finished = listing.finish(timeout=15)
        assert finished.code == 0 and not finished.timed_out, finished.err
        # a fetch over the rewritten address reaches the link (T3)
        url = team.a.git("config", "remote.shared.url").strip()
        assert url == ADDRESS
        assert team.a.git("ls-remote", "shared")
    finally:
        team.close()

    # a quote and a dollar in the team's path: the stubs are written with
    # shlex.quote, and an armed rule still declines there (5.1, WR-6)
    for name in ('qu"ote', "doll$x"):
        place = tmp_path / name
        other = make_team(place)
        try:
            other.remote.decline(message="quoted Odd")
            other.a.git("commit", "--allow-empty", "-qm", "odd names")
            refused = other.a.run(
                ["git", "push", "shared", "develop"], who="none", timeout=10
            )
            assert refused.code == 1, (name, refused.out, refused.err)
            assert "team-harness:" in refused.err, refused.err
            assert "quoted Odd" in refused.err, refused.err
        finally:
            other.close()


def test_tc_variants(tmp_path: Path):
    """Row 10: another builder; another ``address``; a shallow clone; a
    remote named ``team/up`` (5.1's last row); the host grammar's verdict
    on both addresses."""
    from tests.unit import _repo
    from vsdd.delivery import host

    address = "https://gitlab.acme/two.git"
    team = make_team(
        tmp_path,
        project=_repo.make_project,
        address=address,
    )
    try:
        assert team.a.git("config", "remote.shared.url").strip() == address
        assert team.b.git("config", "remote.upstream.url").strip() == address
        # the host grammar serves the team's default address, not this one
        assert host.serves(ADDRESS) is not None
        assert host.serves(address) is None, address
        shallow = team.clone(
            "s", "upstream", person=GRACE, depth=1, init=False
        )
        assert shallow.root.is_dir()
        grafts = shallow.root / ".git" / "shallow"
        assert grafts.is_file(), "the clone is shallow"
        assert team.remote.head("develop")
        # a remote whose name carries a slash works (5.1's last row)
        up = team.clone("t_up", "team/up", person=GRACE, init=False)
        assert up.git("config", "remote.team/up.url").strip() == address
        up.git("fetch", "team/up")
    finally:
        team.close()
