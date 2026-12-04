"""The round co-tests-late-a (the late test repairs, 2026-12-04): the reader
of the five tables of breaks the round changed, held to the rows the round
added. Each row is named here, never counted (ORCH-69): the walk holds that
the row stands in its table and that its ``old`` text stands exactly once in
its file, the same precondition tools/run_breaks.py applies a break under."""

from __future__ import annotations

import json
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]

#: The rows this round added, by table: every one is asserted to stand, and
#: no count of any table is pinned.
NEW_ROWS = {
    "fix_method_paths_breaks.json": (
        "B7",   # ORCH-131: intake's sentence names `decisions/`, adr's home
        "B8",   # ORCH-131: intake's sentence names `properties/`
        "B9",   # ORCH-131: the sentence names `properties/VP-<NNN>.md`
        "B10",  # ORCH-200: verification-properties' clause in the fallback's shape
        "B11",  # ORCH-200: story's `priority` in the fallback's shape
        "B12",  # fix-method-paths-C1-4: the item answer's heading words swapped
        "B13",  # ORCH-200 r2: the cross-sentence choice back in the window
        "B14",  # co-tests-late-a-C1-1: the star directory word read literally
        "B15",  # co-tests-late-a-C2-1: the fallback's sentence half dropped
    ),
    "fix_validate_strict_breaks.json": (
        "FVS-WALK-MEMBERS",  # C2-1: the skip of the problem lists put back
    ),
    "co_methods_breaks.json": (
        "co1-tw-heading-a",  # the split of co1-tw-heading, per test
        "co1-tw-heading-b",
        "co1c-tw-order",     # the confirmer's break: the heading below the Result
        "co1c-tf-final",     # the confirmer's break: the word `final` dropped
    ),
    "ci2_tests_breaks.json": (
        "runner-never-reached",  # C1-2: hook.py answers before `runner.main`
    ),
    "co_load_tests_breaks.json": (
        "ORCH-89-repeat",    # re-pointed at the helper's rewired repeat
        "C1-2-return-true-first",   # the helper answers True before it reads
        "C1-2-rule-name-dropped",   # another rule's timeout passes for the load's
    ),
}


def test_the_rows_this_round_added_stand():
    """Every row this round added stands in its table, names a file and tests,
    and its ``old`` stands exactly once in its file."""
    for table_name, ids in NEW_ROWS.items():
        table_path = NEXT / "tests" / "unit" / table_name
        if not table_path.exists():  # the lint table lives beside its test
            table_path = NEXT / "tests" / "lint" / table_name
        table = json.loads(table_path.read_text(encoding="utf-8"))
        by_id = {entry["id"]: entry for entry in table}
        assert table, table_name
        for row_id in ids:
            assert row_id in by_id, f"{table_name}: no row {row_id}"
            entry = by_id[row_id]
            for key in ("file", "old", "new", "tests", "why"):
                assert entry.get(key), f"{row_id}: the row lacks {key}"
            assert entry["new"] != entry["old"], row_id
            text = (NEXT.parent / entry["file"]).read_text(encoding="utf-8")
            assert text.count(entry["old"]) == 1, (
                f"{row_id}: the old text stands {text.count(entry['old'])} times "
                f"in {entry['file']}, not once"
            )
