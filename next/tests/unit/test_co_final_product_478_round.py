"""The round co-final-product-478's own file: the tests that have no home
in the landed file the round's rider names (``tests/team/
test_proof_team_claims.py`` holds the clauses' tests of ORCH-2402,
WR-proof-team-2-F2-5 and widen-proof-team-2-r3-C1-3's s14 side). This
file holds the round's own table hygiene: every row of the round's table
of breaks (``co_final_product_478_breaks.json``) names a file of the
tree, an anchor that stands in it exactly once, and at least one test to
turn red."""

import json

from pathlib import Path


def _table_rows() -> list:
    table = Path(__file__).resolve().parents[1] / "unit" / \
        "co_final_product_478_breaks.json"
    return json.loads(table.read_text(encoding="utf-8"))


def test_the_rounds_table_rows_anchor_once():
    """Every row of the round's own table: its `old` stands exactly once
    in the product file it names, and the row names a test to turn red
    (the breaks rule: a row's `old` stands exactly once in its file)."""
    rows = _table_rows()
    assert rows, "the round's table holds no row"
    tree = Path(__file__).resolve().parents[2]  # the tree's root: next/
    for row in rows:
        head, _, rest = row["file"].partition("/")
        assert head == "next", row["id"]
        path = tree / rest  # never above the tree
        text = path.read_text(encoding="utf-8")
        assert text.count(row["old"]) == 1, (row["id"], row["file"])
        assert row["tests"], row["id"]
        assert row["why"], row["id"]
