"""The row the story script is given for a really delivered story (ORCH-61).

The shipped script must name the merge whenever the story is delivered,
whichever session delivered it. This row takes the story-ready sample to a
real local delivery through the tool's own commands, then reads — with the
real survey for a new run of the same story — the unit row the script starts
from, and the delivery command's re-attach answer the script reads the merge
from, holding both against the closure's delivery record.
"""

from __future__ import annotations

import json

from tests.unit import gate_project, story_ready
from tests.unit.e2e_scripted import STORY, build_scripted_run, run_vsdd
from vsdd.state.cycles import closure_find


def test_the_row_after_a_real_local_delivery_carries_the_closure(tmp_path):
    ns = build_scripted_run(tmp_path)

    # The first session's record: the closure holds the delivery, the merge included.
    delivery = (closure_find(ns.project, "story", STORY) or {}).get("delivery") or {}
    assert delivery.get("state") == "merged"
    assert delivery.get("merged_sha") == ns.merged_sha

    # The real survey for a new run of the same story: the row the script starts from.
    key = story_ready.write_caller(ns.project)
    code, out, err = run_vsdd(
        ns.project, "survey", "story", "--subject", STORY, "--json",
        environ={"HOME": str(ns.project.parent), "VSDD_CALLER": key},
    )
    assert code == 0, err
    answer = json.loads(out)
    run2 = answer.get("run_id", "")
    assert run2, out
    row = answer["units"][0]
    assert row["position"] == "delivered"

    # Measured shape of the row today: no merged_sha of its own, no link, and a head that is
    # the closure's merge only because the delivery cleans the worktree up — where the worktree
    # survives, the head is the branch tip. The script therefore reads the merge from the
    # tool's records, never from the row; when the survey's owner adds the fields to the row
    # (its named hunk), they must be the closure's. Either shape serves the script, so the
    # absence is not what this test pins (fix-story-resume-C1-2).
    if "merged_sha" in row:
        assert row["merged_sha"] == delivery["merged_sha"]
    if "open_pr" in row:
        assert row["open_pr"] == delivery["pr"]
    assert row["head"] == delivery["merged_sha"]

    # The delivery command's re-attach for the delivered story: the record stands (no second
    # delivery runs) and the answer is the closure's delivery record — the fields the script
    # reads back into its result.
    code, out, err = run_vsdd(
        ns.project, "story", "deliver", "--story", STORY, "--run", run2,
        "--wait", "540", "--json",
        environ=gate_project.env_with(ns.project, "vsdd-factory:clerk"),
    )
    assert code == 0, err
    attach = json.loads(out)
    assert attach["state"] == "merged"
    assert attach["merged_sha"] == delivery["merged_sha"]
    assert attach["pr"] == delivery["pr"]
