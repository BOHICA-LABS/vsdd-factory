"""The batch arithmetic (D33-32, plan widen/wave-4/team-claims.md 3.3, 7):
``batch`` and ``starts`` over the fixture worked by hand, and the limit at
the first unheld unit. The node twin runs the harness's own filter; the
consumers' cross tests run their scenario modules over the same file.

The fixture's one shape (ORCH-264): the three keys ``reserve``,
``limit_cases`` and ``unit_cases``, and each unit case carries the
``limits`` its ``N`` was computed from — ``agents``, ``story_agents`` and
``stories_per_run``, the survey's answer as returned, with the row's ``N``
in ``stories_per_run``."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from vsdd.config import CLOSE_RESERVE
from vsdd.state.surveys.row_team_claims import batch, starts

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "team_claims" / "batch.json"


@pytest.fixture()
def table() -> dict:
    return json.loads(FIXTURE.read_text())


def test_batch_by_hand(table):
    # N by hand from D33-32's formula, reserve 30: (900, 2, 40, 24): 21;
    # stories 10: 10; agents 110: 1; 72: 1; 71: 0; 20: 0.
    for case in table["limit_cases"]:
        assert batch(case["limits"]) == case["N"], case["name"]


def test_starts_predicate(table):
    # starts(u): u.position != 'delivered' and !(u.blocked && u.blocked.open)
    case = next(c for c in table["unit_cases"] if c["name"] == "delivered-blocked-free")
    by_id = {unit["id"]: unit for unit in case["units"]}
    assert not starts(by_id["S-1.01"])
    assert not starts(by_id["S-1.02"])
    assert starts(by_id["S-1.03"])


def test_started_is_the_first_n_that_starts(table):
    for case in table["unit_cases"]:
        started = [unit["id"] for unit in case["units"] if starts(unit)]
        started = started[:case["N"]]
        assert started == case["started"], case["name"]


def test_the_fixture_file_is_the_consumers_too():
    # the promise to the Workflows group: the consumers' cross tests run
    # their scenario modules' batch over this one file
    assert FIXTURE.is_file()
    table = json.loads(FIXTURE.read_text())
    # the reserve is the one home's, not a pin of its own (finding
    # WR-team-claims-18): the formula reads config.CLOSE_RESERVE
    assert table["reserve"] == CLOSE_RESERVE
    assert table["limit_cases"] and table["unit_cases"]
