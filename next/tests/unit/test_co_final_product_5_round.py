"""The last close-out product round's own tests (co-final-product-5).

Two entries ride here.

ORCH-451, the preview server's click test racing its own events file, was
landed on this round's base by the round fix-preview-race (commit 0471f4a1b,
2026-12-04): the three events-line reads of test_click_event wait for whole
lines through ``wait_for_event_lines``, whose stand-in writer opens the file
and writes its line half a second later -- the old wait-for-existence answers
IndexError there, the helper does not (the stand-ins stand beside the helper
in test_preview_server.py). The round makes it not twice; the row
cofp5-events-wait-back-at-existence of this round's table of breaks
(co_final_product_5_breaks.json) puts the raced wait back, and the stand-in
test fails under it.

co-last-product-C1-2 is this round's repair: three rows of
release_tools_breaks.json whose ``old`` stood 0 times in
next/tools/cutover.py on the base 69d0e573 -- the retire condition at
main(), which lost its second line when the backup test moved into
``_retire_finished``, and the document_box block of row(), which replaced
the two readers of the settings (widen-release-tools-r3-C1-1) -- stand
exactly once again. The test below holds every row of the round's two
tables to what the breaks tool applies, an ``old`` that stands exactly once
in its file: a landing that stales a row of either table goes red here.
"""

from __future__ import annotations

import json
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
_UNIT = NEXT / "tests" / "unit"
_ROUND_TABLES = (
    _UNIT / "co_final_product_5_breaks.json",
    _UNIT / "release_tools_breaks.json",
)


def test_every_row_of_the_rounds_tables_stands_exactly_once():
    """The class of co-last-product-C1-2, held: a row's ``old`` stands
    exactly once in the row's file, so the breaks tool can apply it, and
    each row names its proof. Measured on the base 69d0e573 before the
    repair: rt-cu-already-on-no-entry, rt-cu-retire-fallback-conditions and
    rt-cu-done-from-blank-agent stood 0 times in next/tools/cutover.py (the
    one table-local lint of the class,
    tests/lint/test_builder_sentence.py::TestTheBreaksTable, reads its
    table's file alone, which is why it passed the three)."""
    for table in _ROUND_TABLES:
        rows = json.loads(table.read_text(encoding="utf8"))
        assert rows, table
        for row in rows:
            text = (NEXT / row["file"].removeprefix("next/")).read_text(
                encoding="utf8"
            )
            assert text.count(row["old"]) == 1, (table.name, row["id"])
            assert row["tests"], row["id"]
            assert row["why"], row["id"]
