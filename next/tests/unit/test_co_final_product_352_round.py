"""The round's own test: the world of T-NOTICE's ``runs`` cell for the
wave survey's listing of hand commits (ORCH-1763; finding of the team
proof's second pass, WR-proof-team-2-r2-C1-9's candidate).

Measured on the base commit ``cea7de868b1c1e516f5440175ddf6eda6705535b``
on 2026-12-08, twice, through the shipped launcher on a git-archive
export of that base (the plays kept under the round's scratch root as
``plays/world-3`` and ``plays/world-4``): the wave survey lists the plain
commit another clone pushed to the integration branch — ``hand_commits``
holds ``{"author": "Hand", "commit": <sha>, "subject": "a plain commit
by hand"}``, the record's state is ``listed``, count 1, and the range's
start is the head the first survey covered.

The first survey of the play answers ``hand_commits: []`` of its own
accord and that answer is the rule, not a defect: T-NOTICE's ``reads``
cell starts the range at the head the cycle's previous perimeter covered
— with no closed wave, no baseline and no delivered story the start is
the base of the cycle's stories, and the wave survey's own admission of
the wave's stories records that base at the head in hand (the answer of
the same fetch), so the first survey's range is empty. The positive
control therefore stands in the world the cell names with the perimeter
primed before the push: survey, then the plain push, then survey again.

The world is the team proof's own harness: bare remote, clones A and the
plain working copy C, team use on, delivery in ``pr`` mode; every command
of the product runs through the shipped ``bin/vsdd`` as a child process
in the clone's closed environment (no caller's PATH, no real ``claude``:
the environment the harness builds names none of the folders that hold
it). Nothing under ``rewrite/`` is read and no path above ``next/`` is
built.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from tests.team import walk as W
from tests.team.harness import make_team, marker

LAUNCHER = (Path(__file__).resolve().parents[2]
            / "plugins" / "vsdd-factory" / "bin" / "vsdd")

SESSION = "co-final-product-352-round"


def _survey(tree_bin: Path, team, out: Path, tag: str) -> dict:
    """One ``vsdd survey wave --json`` through the shipped launcher, in
    A's closed environment with a fresh caller marker of the run's one
    session; keeps the answer and the exit under ``out``."""
    env = team.a.env()
    env["PATH"] = str(tree_bin) + ":" + env["PATH"]
    env["VSDD_CALLER"] = marker(team.a, session=SESSION, agent_type="")
    done = subprocess.run(
        ["sh", str(LAUNCHER), "-C", str(team.a.root), "survey", "wave",
         "--json"],
        env=env, capture_output=True, text=True, timeout=600,
    )
    (out / ("survey-%s.json" % tag)).write_text(done.stdout, encoding="utf-8")
    (out / ("survey-%s.err" % tag)).write_text(done.stderr, encoding="utf-8")
    assert done.returncode == 0, (
        "survey %s: exit %s: %s" % (tag, done.returncode, done.stderr))
    return json.loads(done.stdout)


def test_the_wave_survey_lists_a_plain_push_after_its_perimeter(tmp_path):
    """A plain commit another clone pushed to the integration branch is
    the wave survey's hand commit (T-NOTICE, the positive control): the
    first survey's empty answer is the perimeter's own base, and the
    survey after the push lists the push — commit, author, subject."""
    tree_bin = tmp_path / "round-bin"
    tree_bin.mkdir()
    uv = shutil.which("uv")
    assert uv, "the shipped launcher needs uv on the machine"
    (tree_bin / "uv").symlink_to(uv)
    out = tmp_path / "answers"
    out.mkdir()
    team = make_team(tmp_path / "team", team=True)
    try:
        assert W.synced(team.a).get("state") == "synced"
        assert W.synced(team.b).get("state") == "synced"
        integration = team.a.git("symbolic-ref", "--short", "HEAD").strip()

        first = _survey(tree_bin, team, out, "1st")
        assert first["hand_commits"] == [], first["hand_commits"]

        hand = team.c.commit(
            integration, {"notes/hand.txt": "made by hand\n"},
            "a plain commit by hand",
        )
        pushed = team.c.push(integration)
        assert pushed.code == 0, pushed.err or pushed.out

        second = _survey(tree_bin, team, out, "2nd")
        listed = second["hand_commits"]
        assert listed == [{
            "commit": hand,
            "author": "Hand",
            "subject": "a plain commit by hand",
        }], listed
        record = json.loads((
            Path(team.a.root) / ".factory" / "local" / "evidence" / "_hand"
            / "noticed.json"
        ).read_text(encoding="utf-8"))
        assert record["state"] == "listed", record
        assert record["count"] == 1, record
        assert record["start"] != record["head"], record
        assert record["commits"] == [{
            "commit": hand,
            "author": "Hand",
            "subject": "a plain commit by hand",
        }], record
    finally:
        team.close()
