"""The round co-final-product-48's own guard: its table of breaks applies.

Each row's ``old`` must stand exactly once in the file the row breaks, and
the tests the row names must stand in the tree — the two preconditions
rewrite/tools/run_breaks.py judges a table by, read here so a row that
drifts from the product line turns red beside the round's own tests
(ORCH-572, widen-team-handoff-r4-C1-2).
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_breaks_table_applies_to_the_product_line():
    """Every row of the round's table breaks text that stands exactly once
    in its file, and names tests the tree holds."""
    table = ROOT / "tests" / "unit" / "co_final_product_48_breaks.json"
    rows = json.loads(table.read_text(encoding="utf-8"))
    assert rows, "the table is empty: no break guards the round's line"
    assert [row["id"] for row in rows] == [
        "co48-refused-settle-keeps-the-id",
        "co48-delist-only-this-id",
        "co48-faulted-settle-takes-its-id-back-out",
        "co48-interrupted-settle-keeps-its-listing",
        "co48-unreadable-record-keeps-its-listing",
        "co48-absent-record-takes-its-id-back-out",
        "co48-any-read-failure-keeps-its-listing",
        "co48-stamp-mismatch-takes-its-id-back-out",
        "co48-status-mismatch-takes-its-id-back-out",
    ]
    for row in rows:
        rel = row["file"]
        # A row's `file` of the form next/<path> is read as <the tree's
        # root>/<path> (the lint's own rule; the tree is promoted to the
        # repository's root at the cutover).
        if rel.startswith("next/"):
            rel = rel[len("next/"):]
        target = ROOT / rel
        assert target.is_file(), row["id"]
        text = target.read_text(encoding="utf-8")
        assert text.count(row["old"]) == 1, (
            f"{row['id']}: the old text stands {text.count(row['old'])} times "
            f"in {row['file']}"
        )
        for test in row["tests"]:
            assert (ROOT / test.split("::")[0]).is_file(), (row["id"], test)
