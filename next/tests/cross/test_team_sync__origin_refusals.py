"""The seam with ``team-sync`` (plan widen/wave-4/origin-refusals.md 4): a
refused survey under team use touches no remote — O-OPEN's row, "It opens no
run, takes no lock, flushes nothing, makes no worktree and starts no sync".
Skips, naming the unit and the promise, until the surveys package holds the
``team_sync`` row."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

WORKTREE = Path(__file__).resolve().parents[3]


def _team_sync_row():
    """The team_sync row of the surveys package, or the skip."""
    from vsdd.state.surveys import tables

    _frames, rows = tables()
    if not any(row.name == "team_sync" and row.table == "survey" for row in rows):
        pytest.skip(
            "team-sync's survey row is not on this tree yet (the unit "
            "team-sync, promise: 'a refused survey leaves the remote's refs "
            "and the state directory as they were')"
        )


def _git(root: Path, *args: str) -> str:
    return subprocess.check_output(["git", "-C", str(root), *args],
                                   text=True, timeout=120).strip()


def _frozen(root: Path) -> list[str]:
    return sorted(
        str(p.relative_to(root)) + ":" + str(p.stat().st_size)
        for p in (root / ".factory").rglob("*") if p.is_file()
        and "/events/" not in str(p) and "/hooks/calls/" not in str(p)
    )


@pytest.mark.origin_refused
def test_refused_survey_leaves_the_remote(tmp_path):
    """R1's surveys, with ``[team] enabled`` against a bare remote: the
    survey a shipped marker admits moves the remote's refs (its team row
    runs the opening sync, which publishes the team switch), and the
    refused survey on a fresh pair leaves the remote's refs and the state
    directory as they were."""
    _team_sync_row()
    from tests.unit._team_sync import pair

    from tests.unit.caller_markers import verdict, write
    from tests.unit.story_ready import run_vsdd

    # The admitted twin: a survey the shipped marker admits. Its team row
    # runs the opening sync and publishes the team switch, so the remote's
    # refs really move — the contrast the refused survey is read against.
    admitted = pair(tmp_path / "admitted")
    key = write(admitted.origin, session_id="sess-team-admitted")
    refs_before = _git(admitted.origin, "ls-remote", admitted.remote)
    run_vsdd(admitted.origin, "survey", "story", "--subject", "S-9.01", "--json",
             environ={"HOME": str(admitted.origin.parent), "VSDD_CALLER": key})
    assert _git(admitted.origin, "ls-remote", admitted.remote) != refs_before, \
        "the admitted survey's opening sync publishes to the remote"

    # The refused survey on a fresh pair: the origin's refs and state
    # directory stay as they were.
    refused = pair(tmp_path / "refused")
    root = refused.origin
    key = write(root, session_id="sess-team-refused",
                origin=verdict("not_shipped", keys=[]))
    refs_before = _git(root, "ls-remote", refused.remote)
    state_before = _frozen(root)

    code, out, err = run_vsdd(root, "survey", "story", "--subject", "S-9.01", "--json",
                              environ={"HOME": str(root.parent), "VSDD_CALLER": key})
    assert code == 1, (err, out)
    data = json.loads(out)
    assert data["ok"] is False

    assert _git(root, "ls-remote", refused.remote) == refs_before
    assert _frozen(root) == state_before
