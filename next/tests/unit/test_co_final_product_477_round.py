"""The round co-final-product-477's own file: the agent-budget
arithmetic the round's team tests stand on, read from the product's own
reader (row_team_claims.batch over config.prelude_limits).

This file holds the arithmetic that decides what "the agent budget set
so that one story fits" is on this tree, so the budget values of the
round's team file, next/tests/team/test_proof_team_delivery.py, are the
page's and no test's own guess. The product's batch is
``min(stories_per_run, (agents - step_attempts - CLOSE_RESERVE) //
agents_per_story)`` (row_team_claims.py, CLOSE_RESERVE = 30,
config.py):: with the build's defaults (step_attempts 2,
agents_per_story 40), one story fits at 72 agents and two at 112, and a
budget under the reserve fits none -- measured here, so the record of
WR-proof-team-2-F2-7 reads: the earlier play's budget (2) is one the
formula fits no story into. What the team file holds with these values:
at 72 A's run claims one story (test_the_agent_budget_claims_one); at
112 A's run claims two and, behind A's checkpoint, the next run claims
again (test_the_next_run_claims_again_after_the_release). NOT PROVED
there, in the page's words: `and starts that one`, and `B takes the
others` (measured: the next run claims the two stories the checkpoint
released).
"""

from __future__ import annotations

import shutil
from pathlib import Path

from vsdd.config import CLOSE_RESERVE, load
from vsdd.state.surveys import row_team_claims

_SAMPLE = (Path(__file__).resolve().parents[1] / "e2e" / "sample-project"
           / ".factory" / "factory.toml")


def _limits_of(root) -> dict:
    (root / ".factory").mkdir(parents=True, exist_ok=True)
    shutil.copy(_SAMPLE, root / ".factory" / "factory.toml")
    config = load(root / ".factory" / "factory.toml")
    return config.prelude_limits()


def test_the_agent_budget_fits_stories_by_the_formula(tmp_path):
    """The product's own batch read over the product's own limits: the
    build's defaults (attempts 2, story_agents 40) with a budget of 72
    fit one story, 112 fit two, and a budget under attempts plus the
    close reserve (2 agents, the earlier play's) fits none."""
    limits = _limits_of(tmp_path)
    assert limits["attempts"] == 2, limits
    assert limits["story_agents"] == 40, limits
    # one story fits: the budget the team test sets
    limits["agents"] = 2 + CLOSE_RESERVE + 40
    assert CLOSE_RESERVE == 30
    assert row_team_claims.batch(limits) == 1, limits
    # two fit: the budget
    # test_the_next_run_claims_again_after_the_release sets
    limits["agents"] = 2 + CLOSE_RESERVE + 80
    assert row_team_claims.batch(limits) == 2, limits
    # a budget the formula fits no story into: the take claims nothing
    limits["agents"] = 2
    assert row_team_claims.batch(limits) == 0, limits
    # the stories-per-run cap is the other bound of the same min()
    limits["agents"] = 2 + CLOSE_RESERVE + 80 * 24
    limits["stories_per_run"] = 1
    assert row_team_claims.batch(limits) == 1, limits
