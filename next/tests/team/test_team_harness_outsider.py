"""C, the outsider (plan team-harness 7, row 5; 5.3's force proof): hand
commits, rewinds, deletions, and the bypass that stands an armed rule down."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from tests.team.harness import HAND, HarnessError, closed_git_env, make_team


def test_to_commit_push(tmp_path: Path):
    """Row 5: C commits and pushes on the state branch, the integration and
    a story branch, on a file ``tëst ä.txt``; A's fetch shows HAND; C is in
    no clone's log."""
    team = make_team(tmp_path)
    try:
        head = team.c.commit(
            "develop",
            {"tëst ä.txt": "hand written\n", "docs/note.md": None},
            "a hand commit",
        )
        assert team.c.push("develop").code == 0
        assert team.remote.head("develop") == head
        story = team.c.commit(
            "story/x.01", {"tëst ä.txt": "on the story\n"}, "hand story"
        )
        assert team.c.push("story/x.01").code == 0
        assert team.remote.head("story/x.01") == story

        # A's fetch shows HAND's commit as the remote's
        team.a.git("fetch", "shared")
        author = team.a.git("log", "-1", "--format=%an <%ae>", "shared/develop")
        assert HAND.name in author and HAND.email in author

        # C is in no clone's log: its git runs without the wrappers
        for clone in (team.a, team.b):
            for call in clone.git_calls():
                assert "tëst ä.txt" not in " ".join(call.argv)
        before = len(team.a.git_calls())
        team.c.commit("develop", {"again.txt": "x"}, "another hand commit")
        assert len(team.a.git_calls()) == before
    finally:
        team.close()


def test_to_rewind_delete(tmp_path: Path):
    """Row 5: C rewinds the state branch and deletes it; both by force and
    both accepted (5.3: only while C's origin is the team's bare path)."""
    team = make_team(tmp_path)
    try:
        team.c.git("fetch", "origin")
        tip = team.c.git("rev-parse", "origin/factory-artifacts").strip()
        base = team.c.git("rev-parse", f"{tip}~1").strip()
        done = team.c.push("factory-artifacts", base, force=True)
        assert done.code == 0, done.err
        assert team.remote.head("factory-artifacts") == base

        done = team.c.push("factory-artifacts", delete=True)
        assert done.code == 0, done.err
        assert team.remote.head("factory-artifacts") is None
        origin = team.c.git("remote", "get-url", "origin").strip()
        assert origin == str(team.bare), "C's origin is the team's bare path"
    finally:
        team.close()


def test_to_force_proof(tmp_path: Path):
    """5.3: C forces or deletes only while its ``origin`` is the team's bare
    repository; pointed elsewhere, the push is refused with
    ``not_team_origin`` and no head moves (WR-team-harness-9)."""
    team = make_team(tmp_path)
    try:
        elsewhere = tmp_path / "elsewhere"
        elsewhere.mkdir()
        second = elsewhere / "other.git"
        subprocess.run(
            ["git", "init", "-q", "--bare", "-b", "develop", str(second)],
            check=True, capture_output=True,
            env=closed_git_env(tmp_path / "home"),
        )
        tip = team.remote.head("factory-artifacts")
        team.c.git("remote", "set-url", "origin", str(second))

        with pytest.raises(HarnessError) as taken:
            team.c.push("factory-artifacts", force=True)
        assert taken.value.code == "not_team_origin"
        with pytest.raises(HarnessError) as taken:
            team.c.push("factory-artifacts", delete=True)
        assert taken.value.code == "not_team_origin"
        assert team.remote.head("factory-artifacts") == tip, "no head moved"
    finally:
        team.close()


def test_to_bypass(tmp_path: Path):
    """The pusher's bypass stands an armed rule down: C's push is declined
    with ``bypass=False`` and lands with ``bypass=True`` (5.2)."""
    team = make_team(tmp_path)
    try:
        head = team.c.commit("develop", {"note.txt": "hand\n"}, "a hand commit")
        team.remote.decline(message="not by hand")
        declined = team.c.push("develop", head, bypass=False)
        assert declined.code == 1, declined.err
        assert "team-harness:" in declined.err
        assert team.remote.head("develop") != head, "the decline held"

        allowed = team.c.push("develop", head, bypass=True)
        assert allowed.code == 0, allowed.err
        assert team.remote.head("develop") == head
    finally:
        team.close()
