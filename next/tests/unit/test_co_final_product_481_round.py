"""Round co-final-product-481's own tests (ORCH-2404, tests alone).

The clause tests of this round stand in the landed hand-off module the
rider names (``tests/team/test_proof_team_handoff.py``); this file holds
what has no home there: the round's own table of breaks, read as data, and
the record-builder surface of the s28 clause's ``taken_from``."""

from __future__ import annotations

import json
from pathlib import Path

TABLE = Path(__file__).resolve().parent / "co_final_product_481_breaks.json"


def test_the_rounds_rows_anchor_once():
    """Every row of the round's own table parses and its ``old`` stands
    exactly once in the product file it anchors, so the breaks tool's
    splice is the row's alone; ``new`` differs from ``old``."""
    rows = json.loads(TABLE.read_text(encoding="utf-8"))
    assert isinstance(rows, list) and rows, TABLE
    seen = set()
    for row in rows:
        assert row["id"] and row["id"] not in seen, row["id"]
        seen.add(row["id"])
        assert row["old"] != row["new"], row["id"]
        # a row's `file` of the form next/<path> anchors the tree's own
        # file beside the tree's own directories: this test reads the
        # tree's root from this file's own address (next/tests/unit/
        # -> parents[2] is next/) and strips the leading `next/`, so no
        # path is built above the tree
        assert row["file"].startswith("next/"), row["id"]
        tree = Path(__file__).resolve().parents[2]
        target = tree / row["file"][len("next/"):]
        text = target.read_text(encoding="utf-8")
        assert text.count(row["old"]) == 1, (
            row["id"], target, text.count(row["old"]))
        assert row["tests"], row["id"]


def test_taken_from_is_the_takeover_records_field(tmp_path):
    """The s28 clause's field at its own writer (claims.build_record, the
    public name the sync's rows build a claim record by): a record built
    with ``taken_from`` carries it, one built without does not -- the field
    the page's "with its ``taken_from``" names is the takeover's own
    bookkeeping, written when the person takes the claim."""
    from vsdd.state.claims import build_record

    older = {"name": "c", "email": "d", "clone": "clone-a", "label": "l"}
    carried = build_record(
        tmp_path, scope="story.S-1.01", cycle="c-1", run="",
        workflow="story", subject="S-1.01", taken_from=older)
    assert carried.get("taken_from") == older, carried
    assert isinstance(carried.get("holder"), dict), carried
    plain = build_record(
        tmp_path, scope="story.S-1.01", cycle="c-1", run="r-1",
        workflow="story", subject="S-1.01")
    assert "taken_from" not in plain, plain
    # these assertions hold the builder alone: it writes the field where
    # it is given one and not otherwise. What a survey's entry writes is
    # the ruled reading of scenario 28 (commands/claim-take.md: the
    # takeover's mark keeps a claim that names no run from every sync
    # until a survey of the taker enters it; the entry's record is an
    # ordinary claim record under the run's own id), held on the team's
    # clones by tests/team/test_proof_team_handoff.py::
    # test_pt28_taken_claim_survives_fix_and_opening_sync
    assert plain["run"] == "r-1" and plain["scope"] == "story.S-1.01", plain
