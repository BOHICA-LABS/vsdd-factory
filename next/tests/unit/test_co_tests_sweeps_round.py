"""The round's own guard (late round co-tests-sweeps, 2026-12-04): every
break of the table names a line that stands exactly once in its file, so
the breaks tool measures what it says, and every finding of the round has
its row."""

from __future__ import annotations

import json
from pathlib import Path

TABLE = Path(__file__).resolve().parent / "co_tests_sweeps_breaks.json"
REPO = Path(__file__).resolve().parents[3]

ROUND_IDS = {"widen-survey-build-r5-C2-1", "sweep-b-spec-C1-1", "WB-status-1"}


def test_every_breaks_old_stands_exactly_once():
    table = json.loads(TABLE.read_text(encoding="utf-8"))
    assert isinstance(table, list) and table, "the table of breaks is a non-empty array"
    named = {row["id"] for row in table}
    assert ROUND_IDS <= named, f"the table misses a row of the round: {sorted(ROUND_IDS - named)}"
    for row in table:
        text = (REPO / row["file"]).read_text(encoding="utf-8")
        count = text.count(row["old"])
        assert count == 1, f"{row['id']}: its old text stands {count} times in {row['file']}"
