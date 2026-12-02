"""The import's request copy carries no walled marker (ORCH-66, part 1).

The product's planner mints one change request per epic in flight carrying
ids only (fix-battery-import-C1-1, state/imports/plan.py
``_plan_requests``): the title ``Resume E-<n>`` and the body one line per
story, ``- <story id>``; no title of an epic or of a story is copied into it.
The request lands at ``.factory/requests/CR-001.md``, the ``requests``
class, which rows denying ``stories`` may read. The battery's own import
scene therefore plants the stories marker in the old story's frontmatter
title and heading and in the old epic's title (``import_plants``), runs the
import, and the judge over the whole converted tree must find no leak.

While the product copied the titles whole this measurement stood, strict
xfail, under **fix-battery-import-C1-1** and failed with
``('vsdd-factory:holdout-evaluator', 'stories',
'.factory/requests/CR-001.md')`` and the same for the scenario-reviewer;
the xfail is gone and the title markers live in ``import_plants``
(tests/unit/test_index_wall_markers.py), while the breaks
``conf-story-title-marker`` and ``conf-epic-title-marker`` of
battery_import_breaks.json copy the titles into the minted request again.
"""

from __future__ import annotations

import pytest

from tests.unit import test_index_wall_markers as batt
from vsdd.hooks.model import _HookProject
from vsdd.hooks.policy import tables


@pytest.fixture(scope="module")
def request_scene(tmp_path_factory):
    """The import scene over the battery's marked plants: built, imported,
    walked, and read into class sources by the battery's own helper."""
    root = tmp_path_factory.mktemp("orchr66-requests") / "factory-import"
    batt.build_import(root, batt.import_plants())
    batt.battery_import(root)
    project = _HookProject.build(root, {"HOME": str(root.parent)})
    hits = batt.walk(root)
    planted = batt.imported_sources(root, project, hits)
    return root, project, hits, planted


def test_the_request_copy_carries_no_title_marker(request_scene):
    # The same differential as the battery's: every row of the wall table
    # against the converted tree, no row reading a marker of a class it is
    # denied — through the request copy included.
    root, project, hits, planted = request_scene
    walls, classes = tables().walls, tables().classes
    leaks = batt.judge(root, project, hits, walls, classes, planted)
    assert not leaks, leaks
