"""The round's own guard (close-out leftover round co-last-tests-b,
2026-12-04): every row of its table of breaks names a line that stands
exactly once in its file, so the breaks tool measures what it says. A
row's ``file`` is named from the repository and is read here from the
tree's own root, so the guard holds wherever the tree stands."""

from __future__ import annotations

import json
from pathlib import Path

TABLE = Path(__file__).resolve().parent / "co_last_tests_b_breaks.json"
# The tree's own root, the folder that holds tests/, plugins/ and tools/:
# next/ while the tree is staged, the repository's root once it is promoted.
NEXT = Path(__file__).resolve().parents[2]


def test_every_breaks_old_stands_exactly_once():
    table = json.loads(TABLE.read_text(encoding="utf-8"))
    assert isinstance(table, list) and table, "the table of breaks is a non-empty array"
    for row in table:
        assert row["file"].startswith("next/"), f"{row['id']}: its file is not under next/: {row['file']}"
        text = (NEXT / row["file"][len("next/"):]).read_text(encoding="utf-8")
        count = text.count(row["old"])
        assert count == 1, f"{row['id']}: its old text stands {count} times in {row['file']}"
