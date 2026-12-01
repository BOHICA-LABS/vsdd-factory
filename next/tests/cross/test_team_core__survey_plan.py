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
    # team-sync's hunk H, resolved: the team answer became the sync's
    # outcome in _push_result's keys, ok for `synced` only. No remote here:
    # the preflight's non-remote lines are graded first (WR-team-sync-6),
    # and with no remote at all the upstream-target line refuses, so the
    # sync answers `refused` and nothing is pushed.
    assert answer["ok"] is False
    assert answer["state"] == "refused"
    assert answer["pushed"] is False

    key = spp.caller_key(root)
    code, out, _err = spp.vsdd(root, "survey", "spec", "--json", key=key,
                               tmp=tmp_path)
    data = json.loads(out)
    # T-FRESH: with team use on, no run starts unless the opening sync ended
    # `synced` — here the fixture has no remote, so the survey refuses with
    # the sync's outcome instead of starting on a stale copy
    assert data["ok"] is False
    assert "no run starts" in data["error"]
