"""The git record (plan team-harness 7, ``tg`` rows): what the wrapper
writes, when it refuses, and the stand-in it execs."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from tests.team.gitlog import read_calls
from tests.team.harness import GRACE, HarnessError, make_team


def test_tg_records(tmp_path: Path):
    """K16: 0, 1 and 3 calls give 0, 1 and 3 records — a clone's own log is
    empty before its first wrapped call into it; the argv is exact with a
    line break, a quote, an ``ä`` and an empty argument."""
    team = make_team(tmp_path)
    try:
        # 0 records: a clone's own log, read through the wrapper's binding
        # before its first wrapped call lands in it (WR-team-harness-12)
        fresh = team.clone("fresh", "upstream", person=GRACE, init=False)
        fresh.logdir = fresh.home / "gitlog-relayed"
        fresh.logdir.mkdir(parents=True, exist_ok=True)
        assert fresh.git_calls() == [], "0 calls give 0 records in the clone's log"
        # 1 call of the test, 1 record in the same log the wrapper writes
        fresh.git("rev-parse", "HEAD")
        fresh_calls = fresh.git_calls()
        assert len(fresh_calls) == 1, "1 call of the test, 1 record"
        assert fresh_calls[-1].argv == ("rev-parse", "HEAD")

        baseline = len(team.a.git_calls())
        assert baseline > 0, "the build's own calls are recorded"
        team.a.git("rev-parse", "HEAD")
        calls = team.a.git_calls()
        assert len(calls) == baseline + 1
        assert calls[-1].argv == ("rev-parse", "HEAD")
        assert Path(calls[-1].cwd) == Path(team.a.root)

        b_baseline = len(team.b.git_calls())
        pattern = "ä 'qu'oted\nline"
        team.b.git("ls-remote", team.b.remote_name, pattern, "")
        calls = team.b.git_calls()
        assert len(calls) == b_baseline + 1
        assert calls[-1].argv == (
            "ls-remote", team.b.remote_name, pattern, ""
        ), calls[-1].argv
        # oldest first: the count orders the records, not their names
        for _ in range(2):
            team.a.git("rev-parse", "HEAD")
        ordered = team.a.git_calls()
        assert len(ordered) == baseline + 3
        assert ordered[-3].argv == ("rev-parse", "HEAD"), ordered
        assert ordered[-1].argv == ("rev-parse", "HEAD"), ordered
    finally:
        team.close()


def test_tg_cannot_record(tmp_path: Path):
    """5.1: an unwritable record (its directory's parent a regular file) and
    a ``TEAM_REAL_GIT`` unset exit 97, git not run; a damaged record is
    ``bad_call_record`` (Q14's rule 1: no file modes are provoked)."""
    team = make_team(tmp_path)
    try:
        blocker = tmp_path / "blocker"
        blocker.write_text("a regular file", encoding="utf-8")
        env = team.a.env()
        unwritable = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(team.a.root),
            env={**env, "TEAM_GIT_LOG": str(blocker / "logs")},
            capture_output=True, text=True, timeout=30,
        )
        assert unwritable.returncode == 97
        assert "team-harness:" in unwritable.stderr

        no_real = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(team.a.root),
            env={**env, "TEAM_REAL_GIT": ""},
            capture_output=True, text=True, timeout=30,
        )
        assert no_real.returncode == 97
        assert "team-harness:" in no_real.stderr

        damaged = team.a.logdir / "rec.damaged"
        damaged.write_bytes(b"not-a-count\0pwd")  # cut short: no trailing NUL
        with pytest.raises(HarnessError) as taken:
            read_calls(team.a.logdir)
        assert taken.value.code == "bad_call_record"
        damaged.unlink()
    finally:
        team.close()


def test_tg_stand_in(tmp_path: Path):
    """A stand-in ``TEAM_REAL_GIT`` answers ``git --version`` through the
    wrapper, and the program the wrapper execs is the one named."""
    team = make_team(tmp_path)
    try:
        stubs = tmp_path / "stubs"
        stubs.mkdir()
        stub = stubs / "stub-git"
        stub.write_text(
            "#!/bin/sh\necho \"stub-git was here: $*\"\n", encoding="utf-8"
        )
        stub.chmod(0o755)
        done = subprocess.run(
            ["git", "--version", "extra"],
            cwd=str(team.a.root),
            env=team.a.env(extra={"TEAM_REAL_GIT": str(stub)}),
            capture_output=True, text=True, timeout=30,
        )
        assert done.returncode == 0
        assert "stub-git was here: --version extra" in done.stdout
        # the stand-in's answer went through the record, as every call does
        calls = [
            call for call in team.a.git_calls() if any(
                "version" in word for word in call.argv
            )
        ]
        assert calls, "the stand-in call is recorded too"
    finally:
        team.close()
