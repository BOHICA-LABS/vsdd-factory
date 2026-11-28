"""The importer <-> survey-plan cross test (ORDER.md 6.1, P6).

After ``vsdd import``: the standing import closure is closed with its
baseline and the standing ``spec`` decision is approved, so the feature
frame's ``baseline_of`` answers ``import`` and a queued request's route row
names ``feature`` with the request. First runs when the importer and
survey-plan are stacked; while the importer is absent the test skips,
loudly, instead of failing the tree survey-plan lands on.
"""

from __future__ import annotations

import importlib.util
import json

import pytest

from tests.unit import survey_plan_project as spp


def _importer_absent() -> bool:
    """The importer's layouts land with the importer unit: its absence here
    is a skip, not a failure (STACK-survey-plan-1)."""
    return importlib.util.find_spec("tests.unit.importer_layouts") is None


@pytest.mark.skipif(
    _importer_absent(),
    reason="the importer unit is not on this tree (P6: after an import "
    "baseline_of answers import and route row 4 names the request); "
    "tests.unit.importer_layouts is missing",
)
def test_after_import_baseline_of_says_import(tmp_path):
    from tests.unit.importer_layouts import legacy_project, run_import
    from vsdd.state.cycles import STANDING, closure_read
    from vsdd.state.surveys.feature import baseline_of

    root = legacy_project(tmp_path)
    run_import(root)
    closure = closure_read(root, STANDING, "import", "")
    assert closure is not None and closure["state"] == "closed"
    assert baseline_of(root) == "import"

    # A queued request on the imported project: the route row 4 fires.
    from tests.unit.story_ready import run_vsdd
    from vsdd.state.requests import request_new, requests_queued

    request_new(root, title="First change", body="the first change body")
    key = spp.caller_key(root)
    from vsdd.state.route import next_step

    answer = next_step(root)
    queued_id = str(requests_queued(root)[0]["id"])
    assert answer == {"kind": "workflow", "command": "feature",
                      "args": {"request": queued_id}}, answer
    code, out, _err = run_vsdd(
        root, "survey", "feature", "--request-uri", spp.encode("the first change body"),
        "--json",
        environ={"VSDD_CALLER": key, "HOME": str(tmp_path)},
    )
    data = json.loads(out)
    # The import leaves one request in flight: the survey runs it, with the
    # caller key the prelude sends.
    assert data["cycle"], data
    assert data["config"]["frame"]["request"].startswith("CR-")


def request_read_id(root, index: int) -> str:
    from vsdd.state.requests import requests_queued

    queued = requests_queued(root)
    return str(queued[index]["id"])
