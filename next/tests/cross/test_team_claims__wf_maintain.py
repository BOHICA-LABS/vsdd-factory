"""The cross test of `team-claims` (M2) and `wf-maintain` (W11): the first
`runStories()` call of the shipped maintain.js gets `s.units.filter(starts)`
in the survey's order, with `RUN.limits.stories_per_run` as returned
(wave-4/ORDER.md 6.1 promise 3, RESOLUTIONS-workflows.md P7).

The fixture `tests/unit/fixtures/team_claims/batch.json` is team-claims';
the test skips, naming the unit and the promise, until it is on the tree.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
FIXTURE = NEXT / "tests" / "unit" / "fixtures" / "team_claims" / "batch.json"
SCENARIO = NEXT / "tests" / "workflows" / "maintain_scenario.mjs"
PROMISE = (
    "team-claims (M2) is not on this tree yet: the promise is the batch "
    "fixture tests/unit/fixtures/team_claims/batch.json and ORDER.md 6.1 "
    "row 3 (P7: the first runStories() call starts s.units.filter(starts))")


def test_first_runstories_starts_the_units_that_start() -> None:
    if not FIXTURE.exists():
        import pytest

        pytest.skip(PROMISE)
    node = shutil.which("node")
    assert node, "node is not on PATH"
    done = subprocess.run(
        ["node", str(SCENARIO), "batch", str(FIXTURE)],
        cwd=NEXT, capture_output=True, text=True, timeout=600)
    assert done.returncode == 0, done.stdout + done.stderr
    cases = json.loads(done.stdout)
    assert cases, "the batch form ran no unit case of the fixture"
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    by_name = {one.get("name"): one for one in fixture.get("unit_cases", [])}
    for case in cases:
        source = by_name.get(case.get("name"), {})
        units = [one for one in source.get("units", [])]
        wanted = [
            one["id"] for one in units
            if one.get("position") != "delivered"
            and not (one.get("blocked") and one["blocked"].get("open"))
        ]
        limit = (source.get("limits") or {}).get("stories_per_run")
        if isinstance(limit, int):
            wanted = wanted[:limit]
        assert case["started"] == wanted, case
        assert case["error"] is None, case
