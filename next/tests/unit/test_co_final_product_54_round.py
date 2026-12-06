"""The round of co-final-product-54: the story survey's row
``dependencies_delivered`` reads ``decisions.story_done``, the one home
(finding WB-catalogue-3).

Before the fix the row read the dependency's closure in the open cycle
alone, so a dependency a cycle closed earlier had delivered was named as
awaited on every run of the story's survey, although the plan gate
(P-GRAPH) and the schedule (D11, WR-gate-plan-4) accept such a
dependency. Three worlds are held here, with the two the row must keep
answering as the base: a dependency delivered in an earlier cycle is met,
one delivered in the open cycle is met, and one no cycle delivered is
awaited and named.
"""

from __future__ import annotations

from pathlib import Path

from tests.unit.story_ready import _story_file, make_project
from vsdd.state import preconditions
from vsdd.state.cycles import closure_update, cycle_write
from vsdd.state.decisions import story_done
from vsdd.state.store import now

STORY = "S-9.01"
DEPENDENCY = "S-9.02"
SHA = "b" * 40


def _project_with_dependency(tmp_path: Path) -> Path:
    """The story-ready sample whose only story depends on ``S-9.02``."""
    root = make_project(tmp_path)
    rel = _story_file(root, STORY, cycle="c-1")
    text = (root / rel).read_text(encoding="utf-8").replace(
        "contracts: [BC-1.00.001]", "contracts: [BC-1.00.001]\ndepends_on: [S-9.02]"
    )
    (root / rel).write_text(text, encoding="utf-8")
    return root


def _deliver(root: Path, cycle: str, story: str) -> None:
    closure_update(
        root,
        cycle,
        "story",
        story,
        lambda record: record.setdefault("delivery", {}).update({"merged_sha": SHA}),
    )


def _dependencies_row(root: Path) -> dict:
    rows = preconditions.check(
        root, "story", subject=STORY, cycle="c-1", hooks_alive=None
    )
    return next(row for row in rows if row["name"] == "dependencies_delivered")


def test_a_dependency_delivered_in_an_earlier_cycle_is_met(tmp_path):
    """A dependency closed with ``delivery.merged_sha`` in cycle ``c-0``
    meets the open cycle's story: the one home reads every cycle, as the
    plan gate and the schedule already hold (WB-catalogue-3)."""
    root = _project_with_dependency(tmp_path)
    cycle_write(
        root,
        {
            "id": "c-0",
            "kind": "product",
            "title": "The cycle before",
            "route": "standard",
            "opened": now(),
            "baseline": "",
            "request": "brief",
            "closed": now(),
            "version": "1.0.0",
        },
    )
    _deliver(root, "c-0", DEPENDENCY)
    assert story_done(root, DEPENDENCY) is True
    row = _dependencies_row(root)
    assert row["met"] is True and row["detail"] == ""


def test_a_dependency_delivered_in_the_open_cycle_is_met(tmp_path):
    """The base's answer kept: a dependency the open cycle delivers meets
    the story, with the row's words as they were."""
    root = _project_with_dependency(tmp_path)
    _deliver(root, "c-1", DEPENDENCY)
    row = _dependencies_row(root)
    assert row["met"] is True and row["detail"] == ""


def test_a_dependency_delivered_nowhere_is_awaited_and_named(tmp_path):
    """The base's answer kept: a dependency no cycle delivered leaves the
    row unmet, the story named in the detail."""
    root = _project_with_dependency(tmp_path)
    row = _dependencies_row(root)
    assert row["met"] is False and row["detail"] == "waiting on S-9.02"
