"""The import's request copy carries no walled marker (ORCH-66, part 1).

The product's planner mints one change request per epic in flight and copies
the epic's title and each in-flight story's title whole into it
(state/imports/plan.py ``_plan_requests``); the request lands at
``.factory/requests/CR-001.md``, the ``requests`` class, which rows denying
``stories`` may read. The battery's own import scene therefore plants no
marker in an old title yet — measured, with the marker in the old story's
frontmatter title, in its heading, or in an old epic's title, the judge
gives ``('vsdd-factory:holdout-evaluator', 'stories',
'.factory/requests/CR-001.md')`` and the same for the scenario-reviewer.

This file is that measurement, held as a strict xfail against the product
fix **fix-battery-import-C1-1** (S5's ``_plan_requests``): it reruns the
import scene with the title markers planted the way ``plants()`` marks them
and asserts that the judge finds no leaks. While the product copies the
titles whole the assertion fails, as expected; when S5 stops the copy the
test xpasses — strict, so it errors — and the title markers then move into
``import_plants`` (tests/unit/test_index_wall_markers.py), while the breaks
``conf-story-title-marker`` and ``conf-epic-title-marker`` of
battery_import_breaks.json are written back to unmarked titles.
"""

from __future__ import annotations

import pytest

from tests.unit import test_index_wall_markers as batt
from vsdd.hooks.model import _HookProject
from vsdd.hooks.policy import tables

PRODUCT_BUG = "fix-battery-import-C1-1"


def title_marked_plants() -> dict[str, str]:
    """``import_plants`` with the old story's frontmatter title and heading
    and the old epic's title marked: the titles whose copy into the minted
    request the product does not strip yet."""
    m = batt.MARKERS
    plants = batt.import_plants()
    plants["stories/E-2/S-2.01.md"] = batt.fm_text(
        "document_type: story\nstory_id: S-2.01\ntitle: %s fast login\n"
        "status: in-progress\nbehavioral_contracts: [BC-1.02.003]\n" % m["stories"],
        "\n# Story S-2.01: %s fast login\n\n%s body of the old story.\n\n"
        "## Acceptance criteria\n\n- works\n" % (m["stories"], m["stories"]),
    )
    plants["stories/E-2/epic.md"] = batt.fm_text(
        "document_type: epic\nepic_id: E-2\n",
        "\n# Epic E-2: %s the restored profile\n\n%s body of the old epic.\n"
        % (m["stories"], m["stories"]),
    )
    return plants


@pytest.fixture(scope="module")
def request_scene(tmp_path_factory):
    """The import scene over the title-marked plants: built, imported,
    walked, and read into class sources by the battery's own helper."""
    root = tmp_path_factory.mktemp("orchr66-requests") / "factory-import"
    batt.build_import(root, title_marked_plants())
    batt.battery_import(root)
    project = _HookProject.build(root, {"HOME": str(root.parent)})
    hits = batt.walk(root)
    planted = batt.imported_sources(root, project, hits)
    return root, project, hits, planted


@pytest.mark.xfail(
    strict=True,
    reason="%s: the request copy (_plan_requests) carries the epic title "
    "and the in-flight story titles whole into .factory/requests/"
    "CR-001.md, the requests class" % PRODUCT_BUG,
)
def test_the_request_copy_carries_no_title_marker(request_scene):
    # The same differential as the battery's: every row of the wall table
    # against the converted tree, no row reading a marker of a class it is
    # denied — through the request copy included.
    root, project, hits, planted = request_scene
    walls, classes = tables().walls, tables().classes
    leaks = batt.judge(root, project, hits, walls, classes, planted)
    assert not leaks, leaks
