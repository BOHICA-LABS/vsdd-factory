"""The team-claims seam (RX P7; plan wf-feature.md 4, N2): the first
``runStories()`` call of ``feature.js`` gets ``s.units.filter(starts)`` in
the survey's order, with ``RUN.limits.stories_per_run`` as returned, and
``s.elsewhere`` holds ``[{story, holder, at}]``, absent with team use off.

The cases run through ``node feature_scenario.mjs batch`` against the
fixture ``tests/unit/fixtures/team_claims/batch.json`` that team-claims
builds. Skips, naming the unit and the promise, until that fixture is on
the tree.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

NEXT = Path(__file__).resolve().parents[2]
SCENARIO = NEXT / "tests" / "workflows" / "feature_scenario.mjs"
FIXTURE = NEXT / "tests" / "unit" / "fixtures" / "team_claims" / "batch.json"


def _starts(unit: dict) -> bool:
    return unit.get("position") != "delivered" and not (unit.get("blocked") or {}).get("open")


def _first_batch(case: dict) -> list:
    """The first batch's ids: the live units in order, cut by the run's own
    budget arithmetic (one relay before the call, the close reserve held)."""
    live = [one["id"] for one in (case.get("units") or []) if _starts(one)]
    limits = case.get("limits") or {}
    per = limits.get("story_agents", 40)
    room = limits.get("agents", 900) - 1 - 30
    fit = max(0, room // per) if per else 0
    return live[:min(fit, limits.get("stories_per_run", 24))]


def test_batch_starts_the_first_units_that_start() -> None:
    if not FIXTURE.is_file():
        pytest.skip(
            "team-claims is not on this tree yet: the promise (ORDER.md 6.1 row 3, "
            "RX P7) is that feature.js's first runStories() call takes "
            "s.units.filter(starts) in the survey's order, and team-claims builds "
            "tests/unit/fixtures/team_claims/batch.json"
        )
    cases = json.loads(FIXTURE.read_text(encoding="utf-8")).get("unit_cases", [])
    assert isinstance(cases, list) and cases, "the fixture is a non-empty array of unit cases"
    proc = subprocess.run(
        ["node", str(SCENARIO), "batch", str(FIXTURE)],
        capture_output=True, text=True, timeout=300, cwd=NEXT,
    )
    assert proc.returncode == 0, f"the batch run failed:\n{proc.stdout[-800:]}\n{proc.stderr[-800:]}"
    started_by_case = json.loads(proc.stdout)
    assert len(started_by_case) == len(cases)
    for case, started in zip(cases, started_by_case):
        want = _first_batch(case)
        got = started.get("started") or []
        assert got == want, f"case {case}: started {got}, the first units that start are {want}"
        # a held story (elsewhere) and an open blocked unit are never started
        held = {one.get("story") for one in (case.get("elsewhere") or [])}
        for one in case.get("units") or []:
            if one.get("position") == "delivered" or (one.get("blocked") or {}).get("open"):
                held.add(one.get("id"))
        assert not held.intersection(got), f"case {case}: a held unit started: {got}"
