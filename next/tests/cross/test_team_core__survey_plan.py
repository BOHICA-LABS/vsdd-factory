"""The team-core <-> survey-plan cross test (ORDER.md 6.1, P7).

With team use on, ``commits.push`` makes no git call and answers ``ok``
with ``state`` ``team``; the frame checkpoint answers ok and exits 0. First
runs when team-core and survey-plan are stacked; while team-core is absent
the test skips, loudly, instead of failing the tree survey-plan lands on.
"""

from __future__ import annotations

import json

import pytest

from tests.unit import survey_plan_project as spp


def _team_row_absent() -> bool:
    """The ``[team]`` loader row lands with the team-core unit: its absence
    here is a skip, not a failure (STACK-survey-plan-1)."""
    from vsdd import config

    return "team" not in config.SPECS


@pytest.mark.skipif(
    _team_row_absent(),
    reason="the team-core unit is not on this tree (P7: with team use on "
    "push answers ok with state team and the frame checkpoint exits 0); "
    "the loader's [team] row is missing",
)
def test_team_push_answers_team_and_the_checkpoint_exits_zero(tmp_path):
    from tests.unit._repo import set_keys
    from vsdd.state.commits import push

    root = spp.make(tmp_path)
    set_keys(root, "team", enabled=True)
    answer = push(root)
    assert answer["ok"] is True
    assert answer["state"] == "team"
    assert answer["pushed"] is False

    key = spp.caller_key(root)
    code, out, _err = spp.vsdd(root, "survey", "spec", "--json", key=key,
                               tmp=tmp_path)
    run_id = json.loads(out)["run_id"]
    code, out, _err = spp.vsdd(root, "checkpoint", "spec", "--run", run_id,
                               "--json", tmp=tmp_path)
    data = json.loads(out)
    assert code == 0, data
    assert data["ok"] is True
