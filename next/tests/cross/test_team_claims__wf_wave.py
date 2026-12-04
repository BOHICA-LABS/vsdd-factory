"""The team-claims cross test (wave-4 ORDER.md 6.1 promise 3, RX P7).

The first ``runStories()`` call of ``wave.js`` gets ``s.units.filter(starts)`` in the survey's
order, with ``RUN.limits.stories_per_run`` as returned. The test skips, naming the unit and the
promise, until ``tests/unit/fixtures/team_claims/batch.json`` is on the tree; it then runs
``node tests/workflows/wave_scenario.mjs batch <that file>`` and holds each case's ``started``
to the first N units that ``starts``. Standard library only.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

NEXT = Path(__file__).resolve().parents[2]
SCENARIO = NEXT / "tests" / "workflows" / "wave_scenario.mjs"
BATCH = NEXT / "tests" / "unit" / "fixtures" / "team_claims" / "batch.json"

MISSING = (
    "team-claims is not on this tree: tests/unit/fixtures/team_claims/batch.json, the batch "
    "fixture of team-claims' 3.3, is absent, so the promise 'the first runStories() call of "
    "wave.js gets s.units.filter(starts) in the survey's order, with RUN.limits.stories_per_run "
    "as returned' (wave-4 ORDER.md 6.1 row 3) cannot be run"
)


def test_first_run_stories_gets_the_started_units_in_survey_order() -> None:
    if not BATCH.exists():
        pytest.skip(MISSING)
    node = shutil.which("node")
    if not node:
        raise AssertionError("node is not on PATH; the wave batch form cannot run")
    proc = subprocess.run(
        [node, str(SCENARIO), "batch", str(BATCH)],
        cwd=NEXT, capture_output=True, text=True, timeout=300, stdin=subprocess.DEVNULL,
    )
    assert proc.returncode == 0, f"batch failed:\n{proc.stdout}\n{proc.stderr}"
    cases = json.loads(proc.stdout)
    assert cases, "the batch fixture holds no case"
    table = json.loads(BATCH.read_text(encoding="utf-8")).get("unit_cases", [])
    by_name = {one["name"]: one for one in table}
    for got in cases:
        one = by_name[got["name"]]
        units = one["units"]
        starts = [u["id"] for u in units
                  if u.get("position", "ready") != "delivered"
                  and not (u.get("blocked") or {}).get("open")]
        per_run = (one.get("limits") or {}).get("stories_per_run")
        expected = starts[:per_run] if per_run else starts
        assert got["started"] == expected, (
            f"{got['name']}: the first runStories() started {got['started']}, not {expected}"
        )
