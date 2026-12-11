"""The close-out round co-final-product-479's own tests (ORCH-2403, the
entry WR-proof-team-2-F2-10).

Tests alone, one round of the five the close-out ran beside each other: of
the clauses of the team proof's setups page that no test proved, the round
and its levelling prove in tests/team/test_proof_team_setups.py, each on
the landed builders, scenario 19's host clause, scenario 20's git below
the floor and, of scenario 20's schema clause, the sync and the survey;
the clauses that stay NOT PROVED (scenario 17's two, and `every command`
of scenario 20's schema clause) are told one by one in the round's
levelling record (co-final-product-479-levelling). Each new test carries
a row of this round's own table of breaks,
next/tests/unit/co_final_product_479_breaks.json (the shared
proof_team_2_breaks.json is no round's to change; the round's row for the
s21 identity clause supersedes PT2-s21-identity, which fails at the
opening sync's assert and not by the clause).

This file holds the round's one test of its own: every row of the table
applies -- the `old` text stands in its file exactly once, so the break the
row measures can be laid and taken back again (the breaks tool's
requirement; a row whose wording would leave it unable to apply is a stop
for that wording)."""

from __future__ import annotations

import json
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]

TABLE = NEXT / "tests" / "unit" / "co_final_product_479_breaks.json"


def test_every_row_of_the_rounds_table_applies():
    """Each row's `old` stands in its file exactly once, so the break is
    layable: the file named, the row's anchor found once, the row's new
    text different from the old one, and at least one test named."""
    rows = json.loads(TABLE.read_text(encoding="utf-8"))
    assert isinstance(rows, list) and rows, TABLE
    seen_ids = set()
    for row in rows:
        label = row.get("id", "?")
        assert label not in seen_ids, label
        seen_ids.add(label)
        # a row's `file` of the form next/<path> is read as the tree's
        # root/<path>: the tree is promoted to the repository's root at
        # the cutover, and this file builds no path above next/
        relative = row["file"]
        prefix = "next/"
        assert relative.startswith(prefix), (label, relative)
        row_file = NEXT / relative[len(prefix):]
        assert row_file.is_file(), row_file
        text = row_file.read_text(encoding="utf-8")
        old = row["old"]
        assert old != row["new"], label
        count = text.count(old)
        assert count == 1, (label, count)
        assert row["tests"], label
        for name in row["tests"]:
            node = name.split("::", 1)[0]
            assert (NEXT / node).is_file(), (label, name)
