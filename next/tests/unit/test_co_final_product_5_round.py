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

ORCH-603 brings the same test level with the cutover's promotion: three
rows of the round's tables name a file the promotion deletes -- the
deletions page's staging-only bullets -- and the promotion's proof B2 reads
the test red after step X3. A row whose file does not stand is therefore
passed over only where the staged-tree judgment of the staging-paths lint
(``tests/lint/test_staging_paths.py``, read through its one reader of the
deletions page's list) tolerates it: the tree promoted, and the file one of
the page's staging-only bullets. Every other missing file keeps yesterday's
red, and each table must still be met by a row whose file stands.
"""

from __future__ import annotations

import json
from pathlib import Path

from tests.lint.test_staging_paths import _page_staging_only
from tests.tree import staged

NEXT = Path(__file__).resolve().parents[2]
_UNIT = NEXT / "tests" / "unit"
_ROUND_TABLES = (
    _UNIT / "co_final_product_5_breaks.json",
    _UNIT / "release_tools_breaks.json",
)


def _judged_row(table, row, staging_only, staged_now) -> bool:
    """One row's judgment. A row whose file stands is held as before, byte
    for byte: an ``old`` that stands exactly once in it, a ``tests`` list
    and a ``why``. A row whose file does not stand is passed over only by
    the landed rule of the staging-paths lint (ORCH-603): the tree not
    staged, and the file one of the deletions page's staging-only bullets.
    Answers ``True`` when the row's file stood."""
    path = NEXT / row["file"].removeprefix("next/")
    if not path.is_file():
        listed = row["file"].removeprefix("next/") in staging_only
        words = (
            "the file is missing and is not one of the deletions page's "
            "staging-only files"
        )
        if staged_now and listed:
            words = (
                "the file is missing while the tree is staged, the "
                "deletions page lists it among the staging-only files, "
                "and such a file is passed over only once the tree is "
                "promoted"
            )
        passed_over = not staged_now and (
            row["file"].removeprefix("next/") in staging_only
        )
        assert passed_over, (
            table.name,
            row["id"],
            words,
        )
        return False
    text = path.read_text(encoding="utf8")
    assert text.count(row["old"]) == 1, (table.name, row["id"])
    assert row["tests"], row["id"]
    assert row["why"], row["id"]
    return True


def _judged_tables(tables, staging_only, staged_now) -> list[str]:
    """The faults of the tables under a layout: every row's ``old`` stands
    exactly once in the row's file, the rows passed over by the staged rule
    excepted, and each table is met by at least one row whose file stands.
    The layout is handed in, so a test can play the judgment without
    promoting a repository."""
    faults = []
    for table in tables:
        rows = json.loads(table.read_text(encoding="utf8"))
        assert rows, table
        stood = 0
        for row in rows:
            if _judged_row(table, row, staging_only, staged_now):
                stood += 1
        if not stood:
            faults.append(f"{table.name}: not one row's file stood")
    return faults


def test_every_row_of_the_rounds_tables_stands_exactly_once():
    """The class of co-last-product-C1-2, held: a row's ``old`` stands
    exactly once in the row's file, so the breaks tool can apply it, and
    each row names its proof. Measured on the base 69d0e573 before the
    repair: rt-cu-already-on-no-entry, rt-cu-retire-fallback-conditions and
    rt-cu-done-from-blank-agent stood 0 times in next/tools/cutover.py (the
    one table-local lint of the class,
    tests/lint/test_builder_sentence.py::TestTheBreaksTable, reads its
    table's file alone, which is why it passed the three).

    The rows whose file the promotion deletes -- the deletions page's
    staging-only bullets among the tables' files -- are passed over once
    the tree stands promoted (ORCH-603), and only there."""
    faults = _judged_tables(_ROUND_TABLES, _page_staging_only(), staged())
    assert not faults, "\n".join(faults)
