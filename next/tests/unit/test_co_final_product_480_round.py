"""The round's own tests (the close-out round co-final-product-480,
ORCH-2406 / WR-proof-team-2-F2-9): every row of the round's own table of
breaks stands once by its id and anchors once where it breaks. The pass
edits no row of the judge's table
next/tests/unit/proof_team_2_breaks.json -- the record says the non-edit
by `git diff --stat` of the base against the pass's mark over that table,
which is empty."""

import json
from pathlib import Path

_TREE = Path(__file__).resolve().parents[2]
_ROUND_TABLE = _TREE / "tests" / "unit" / "co_final_product_480_breaks.json"


def test_the_rounds_row_stands_in_its_file():
    """Every row of the round's own table stands once by its id, names the
    tests that measure it, and its ``old`` stands exactly once in its
    ``file``."""
    rows = json.loads(_ROUND_TABLE.read_text(encoding="utf-8"))
    assert rows, "the round's table of breaks is not empty"
    seen = []
    for row in rows:
        identity = row.get("id")
        assert identity, row
        assert identity not in seen, identity
        seen.append(identity)
        assert row.get("tests"), identity
        # the rows name their files repository-relative ("next/..."); from
        # this directory (next/ itself) the first segment is the tree's own
        # name, so it is stripped (the first pass's own joins did the same)
        parts = Path(row["file"]).parts
        assert parts and parts[0] == "next", row["file"]
        anchored = _TREE.joinpath(*parts[1:])
        text = anchored.read_text(encoding="utf-8")
        assert text.count(row["old"]) == 1, (identity, row["old"][:80])
