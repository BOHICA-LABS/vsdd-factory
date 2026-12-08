"""The round co-final-product-331 (a last round of the close-out): the
no-cycle bring-in's two sentences (co-final-product-172-C2-1), measured
where no cycle is open any more (the remedy of the orchestrating session's
word (S-1)), and the printed line of the checked-out branch's block, which
names whose step the git command is (ORCH-1664).

The red-first test of (S-1): the cycle's own record gone, a teammate's
commit forward on the remote, bring-in with no cycle — the detail names
`vsdd status` and `No cycle is open` and does not hold `admit the story`,
because the step it names must work both where a cycle is open with the
record missing and where no cycle is open.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.unit import delivery_pr_fixtures as fp
from tests.unit.test_delivery_pr_update import _git
from tests.unit.test_team_delivery_branch import (
    STORY,
    _set_pushed,
    _teammate_commit,
)
from vsdd.delivery import branch


@pytest.fixture()
def world(tmp_path, monkeypatch):
    """The world of the team delivery's branch tests (the same build the
    landed file's fixture makes, by its own steps)."""
    built = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    _git(built, "push", "-q", "up", f"story/{STORY}")
    return built


def test_the_no_cycle_remedy_names_status_where_no_cycle_is_open(world):
    """co-final-product-172-C2-1 under the word (S-1), RED FIRST: the world
    (ii) of the rider's measure — the cycle's own record gone, so no cycle
    is open any more (`vsdd status` reads 'No cycle is open.') — a
    teammate's commit forward on the remote, bring-in with no cycle. The
    fault row answers `unmeasured` and its remedy names the step that works
    in both worlds, the `vsdd status` read that says whether a cycle is
    open; it does not send a person to admit the story where no cycle
    admits one."""
    cycle_record = Path(world.root) / ".factory" / "cycles" / world.cycle / "cycle.json"
    cycle_record.unlink()
    theirs = _teammate_commit(world, [world.head])
    # the caller fetched first (T-BRANCH's runs cell): the objects the fetch
    # brought are what the table reads
    _git(world, "fetch", "-q", "up")
    arrival = branch.bring_in(world.root, "", world.story, remote="up",
                              fetched=theirs, target="develop")
    assert arrival.state == "unmeasured", arrival.detail
    assert "no open cycle holds" in arrival.detail, arrival.detail
    assert "vsdd status" in arrival.detail, arrival.detail
    assert "No cycle is open" in arrival.detail, arrival.detail
    assert "admit the story" not in arrival.detail, arrival.detail


def test_the_occupied_remedy_names_whose_step_it_is(world):
    """ORCH-1664 (rule Y3 of the sweep): the printed line of the
    checked-out branch's block names a git command the product then refuses
    for the caller it is printed to — the line says that it is run in the
    person's own terminal. The remedy itself stays one line a person runs
    as typed: the words stand beside it, never inside the typed command."""
    base = world.head
    forward = _teammate_commit(world, [base])
    _set_pushed(world, base)
    # the story worktree is gone, and the person's own checkout holds the
    # story branch (the shape of test_checked_out_branch_blocks_the_ref_move)
    _git(world, "worktree", "remove", "--force", str(world.tree))
    _git(world, "worktree", "prune")
    _git(world, "checkout", "-q", f"story/{STORY}")
    # the caller fetched first (T-BRANCH's runs cell): the objects the fetch
    # brought are what the table reads
    _git(world, "fetch", "-q", "up")
    try:
        arrival = branch.bring_in(world.root, world.cycle, world.story,
                                  remote="up", fetched=forward, target="develop")
        assert arrival.state == "unmeasured", arrival.detail
        assert "checked out at" in arrival.detail, arrival.detail
        assert "in your own terminal" in arrival.detail, arrival.detail
    finally:
        _git(world, "checkout", "-q", "develop")
