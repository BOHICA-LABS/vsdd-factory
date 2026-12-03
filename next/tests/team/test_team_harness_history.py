"""The long-history builder (plan team-harness 7, ``th``; fact T6)."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from tests.team.history import long_history
from tests.team.harness import HAND, HarnessError, make_team


def _count(repo: Path, ref: str) -> int:
    done = subprocess.run(
        ["git", "rev-list", "--count", f"refs/heads/{ref}"],
        cwd=str(repo), capture_output=True, text=True, check=True,
    )
    return int(done.stdout.strip())


def test_th_build_single(tmp_path: Path):
    """One commit alone: the count, no parent, the file the callback gives."""
    team = make_team(tmp_path)
    try:
        head = long_history(
            team.bare, "history", 1,
            file=lambda i: ("one.txt", "the one\n"),
        )
        assert team.remote.head("history") == head
        assert _count(team.bare, "history") == 1
        done = subprocess.run(
            ["git", "show", "--format=%an <%ae>", "--name-only", head],
            cwd=str(team.bare), capture_output=True, text=True,
        )
        assert HAND.name in done.stdout
        assert "one.txt" in done.stdout
    finally:
        team.close()


def test_th_build_chain(tmp_path: Path):
    """2,000 commits: the count, one parent each, on a base."""
    team = make_team(tmp_path)
    try:
        base = long_history(team.bare, "long", 1)
        head = long_history(
            team.bare, "long", 2000, base="long",
            file=lambda i: (f"long/file-{i}.txt", f"line {i}\n"),
        )
        assert head != base
        assert _count(team.bare, "long") == 2001
        done = subprocess.run(
            ["git", "rev-list", "--parents", "long"],
            cwd=str(team.bare), capture_output=True, text=True, check=True,
        )
        rows = done.stdout.strip().splitlines()
        # 2,000 built commits over the one-commit base: a parent for each of
        # the built, and the base's own root closes the list
        assert len(rows) == 2001, len(rows)
        for row in rows[:-1]:
            assert len(row.split()) == 2, "one parent each"
        assert rows[-1].split() == [base], "the chain ends at the base's root"
    finally:
        team.close()


def test_th_bad_count(tmp_path: Path):
    """A count below 1 — and one that is no integer at all — is
    ``bad_count``, never a ValueError (WR-team-harness-11)."""
    team = make_team(tmp_path)
    try:
        with pytest.raises(HarnessError) as taken:
            long_history(team.bare, "none", 0)
        assert taken.value.code == "bad_count"
        with pytest.raises(HarnessError) as taken:
            long_history(team.bare, "none", "many")
        assert taken.value.code == "bad_count"
    finally:
        team.close()
