"""The team-claims seam (wave-4/ORDER.md 6.1 row 3, RX P7): the first
``runStories()`` call of verify.js gets ``s.units.filter(starts)`` in the
survey's order, and the batch the prelude starts is capped by the survey's
own answer: ``runStories`` starts ``units.slice(0, min(fit,
stories_per_run))``, so the test holds each case's ``started`` to the first
N units that start, with N the D33-32 arithmetic of the case's limits
(team-claims 3.3, ``batch(limits)``; WR-wf-verify-8). Skips, naming
team-claims and the promise, until the batch fixture
``tests/unit/fixtures/team_claims/batch.json`` is on the tree.

The fixture's contract, reported to team-claims (WR-wf-verify-8): each case
of ``cases`` carries ``units`` (the survey's answer, in its order) and
``limits``, whose keys name the prelude's limit keys ``agents``,
``story_agents`` and ``stories_per_run`` (and may carry any other limit key);
``cycle`` is optional. The limits are the survey's answer as returned --
``RUN.limits.stories_per_run`` included (RX P7), so team-claims' ``answer``
row may write N into it."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import pytest

NEXT = Path(__file__).resolve().parents[2]
SCENARIO = NEXT / "tests" / "workflows" / "verify_scenario.mjs"
FIXTURE = NEXT / "tests" / "unit" / "fixtures" / "team_claims" / "batch.json"

PROMISE = (
    "team-claims 3.3 (RX P7): the first runStories() call of verify.js gets "
    "s.units.filter(starts) in the survey's order; starts(u) is "
    "u.position !== 'delivered' && !(u.blocked && u.blocked.open); the batch "
    "the prelude starts is capped at min(fit, stories_per_run)"
)

# The harness's shape: the survey relay is the one agent charged before the
# first runStories() call, and the close reserve is the prelude's own.
_SURVEY_AGENTS = 1


def _close_reserve() -> int:
    """CLOSE_RESERVE, read from the prelude it comes from (never retyped)."""
    text = (NEXT / "workflow-lib" / "prelude.js").read_text(encoding="utf-8")
    return int(re.search(r"const CLOSE_RESERVE = (\d+)", text).group(1))


def _wanted(case) -> list:
    """The units the prelude's runStories() starts: the case's starters, cut
    at N = min(stories_per_run, fit), fit the D33-32 arithmetic
    ``(agents - attempts - CLOSE_RESERVE) // story_agents`` over the case's
    limits, where attempts here is the survey relay the harness charged."""
    limits = case.get("limits") or {}
    for key in ("agents", "story_agents", "stories_per_run"):
        assert key in limits, f"the fixture case's limits carry no {key}: {PROMISE}"
    agents = int(limits["agents"])
    per_story = int(limits["story_agents"])
    per_run = int(limits["stories_per_run"])
    fit = max(0, (agents - _SURVEY_AGENTS - _close_reserve()) // per_story)
    starters = [u["id"] for u in case["units"]
                if u.get("position") != "delivered" and not (u.get("blocked") or {}).get("open")]
    return starters[:min(per_run, fit)]


@pytest.mark.skipif(not FIXTURE.exists(), reason=f"skipped until team-claims lands (needs {FIXTURE}): {PROMISE}")
def test_first_run_stories_gets_the_started_units():
    """The promise is whole: the first ``runStories()`` call starts the first
    N of the units the filter keeps, in the survey's order, N the survey
    answer's own batch arithmetic."""
    cases = json.loads(FIXTURE.read_text(encoding="utf-8"))["unit_cases"]
    proc = subprocess.run(
        ["node", str(SCENARIO), "batch", str(FIXTURE)],
        cwd=NEXT,
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert proc.returncode == 0, proc.stderr
    started = json.loads(proc.stdout)
    assert len(started) == len(cases)
    for case, entry in zip(cases, started):
        want = _wanted(case)
        assert entry["started"] == want, f"{case}: {entry['started']} against {want}"
