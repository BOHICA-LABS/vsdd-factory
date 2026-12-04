"""The late close-out round ``co-tests-late-3`` (2026-12-04): the guard of
its own table of breaks.

Each entry of the round that owes a break names a row of
``co_tests_late_3_breaks.json``, the round's own table. The rule of the
round's guards (ci-tool-path-r2-C1-1) holds here too: a guard fails only
when the round's regression is back — a row's ``old`` put back, its text
drifting — and it passes when an owner reshapes or removes its own line.

One test walks that table and holds every row's shape, and that each row's
``old`` stands exactly once in its file — whichever unit holds the file, as
the round's ruling (6) gives. So a row whose ``old`` an owner has since
rewritten is no dead break that passes in silence: this guard goes red, and
the row is re-pointed or dropped. (The older table of the ci-tool-path round
keeps the milder at-most rule for other units' files, ORCH-69; this table is
the round's own, ruled to exactly-once.) No count of the table is asserted."""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]  # the repository root: the rows are repo-relative
TABLE = HERE / "co_tests_late_3_breaks.json"


def test_the_tables_rows_stand_in_their_files():
    """Every row of the round's table is shaped for run_breaks.py — ids once
    each, old and new differing, tests and why named — and its ``old`` stands
    exactly once in its file, whichever unit holds the file (the round's
    ruling (6)): a missing file or a count other than 1 is a stranger."""
    table = json.loads(TABLE.read_text(encoding="utf-8"))
    assert isinstance(table, list) and table  # the round's breaks, however many
    seen = set()
    strangers = []
    for row in table:
        if row["id"] in seen:
            strangers.append(f'{row["id"]}: two breaks are named {row["id"]}')
        seen.add(row["id"])
        if row["old"] == row["new"]:
            strangers.append(f'{row["id"]}: old and new are the same text')
        if not row["tests"] or not row["why"]:
            strangers.append(f'{row["id"]}: the row names no test or no why')
        path = REPO / row["file"]
        if not path.exists():
            strangers.append(f'{row["id"]}: {row["file"]} is gone')
            continue
        count = path.read_text(encoding="utf-8").count(row["old"])
        if count != 1:
            strangers.append(
                f'{row["id"]}: the old text stands {count} times '
                f'in {row["file"]}, not once'
            )
    assert not strangers, "the round's table of breaks drifted:\n" + "\n".join(strangers)
