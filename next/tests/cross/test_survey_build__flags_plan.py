"""The survey-build <-> flags-plan cross test (ORDER.md 6.1, promise 1, RS
P1): the story frame runs the survey table, so the F-FILL row
``FR.Row("survey", "settle", "flags_fill", step)`` runs for ``vsdd survey
story`` (x1). Through both units' real entry points: the story survey
driven through ``bin/vsdd`` to its settle on survey-build's own project,
the memory the fill writes read back afterwards (finding WR-flags-plan-24).

Runs on a tree that holds both units: survey-build below flags-plan. While
survey-build is absent the test skips, naming the unit and the promise.
"""

from __future__ import annotations

import json

import pytest

from tests.unit import flags_plan_project as fp


def _story_frame_absent() -> bool:
    from vsdd.state.surveys import FRAMES

    return "story" not in FRAMES


@pytest.mark.skipif(
    _story_frame_absent(),
    reason="the survey-build unit is not on this tree (RS P1: the story is "
    "a frame like the others and runs the survey table, so the flags_fill "
    "row runs for it); the story frame is missing",
)
def test_x1_the_story_frame_runs_the_flags_fill_row(tmp_path):
    from tests.unit import survey_build_project as sbp
    from tests.unit.story_progress import STORY
    from tests.unit import story_ready
    from vsdd.state import surveys as SURVEYS
    from vsdd.state.surveys import SURVEY_STEPS

    root = sbp.make(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")
    # the table's rows stand where the frame reads them
    _frames, rows = SURVEYS.tables()
    assert "story" in _frames, "the story frame is missing"
    mine = [one for one in rows if getattr(one, "name", "") == "flags_fill"]
    assert mine, "the flags_fill row is not in the survey table"
    row = mine[0]
    assert row.table == "survey" and row.after == "settle"
    assert SURVEY_STEPS.index("settle") < SURVEY_STEPS.index("done")
    after = [name for name, _rows in SURVEYS.rows_after("survey", "settle")]
    assert "flags_fill" in after, after

    # the real run: the survey story drives the frame through settle and the
    # row, and the memory the fill writes is on the tree afterwards
    environ = {"HOME": str(tmp_path),
               "VSDD_CALLER": sbp.caller_key(root)}
    code, out, err = story_ready.run_vsdd(
        root, "survey", "story", "--subject", STORY, "--json",
        environ=environ)
    assert code == 0, (out, err)
    data = json.loads(out)
    assert data["ok"] is True, data
    from vsdd.flags.fill import memory

    mem = memory(root)
    assert mem.get("schema") == 1, mem
    announced = mem.get("announce") or {}
    assert "decision" in json.dumps(announced.get("approved") or []), mem
