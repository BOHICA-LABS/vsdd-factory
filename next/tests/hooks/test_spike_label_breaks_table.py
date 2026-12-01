"""The break table keeps itself honest (the round's one test over its own
breaks): for every entry of ``next/tests/hooks/spike_label_breaks.json`` the
file exists, the old text stands in it exactly once, old and new differ, and
every named test id names a test that exists."""

from __future__ import annotations

import json
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
TABLE = NEXT / "tests" / "hooks" / "spike_label_breaks.json"


def test_break_table_holds():
    table = json.loads(TABLE.read_text(encoding="utf-8"))
    assert isinstance(table, list) and table, "the break table is a non-empty array"
    ids = [entry["id"] for entry in table]
    assert len(ids) == len(set(ids)), "every break is named once"
    for entry in table:
        where = f"{entry['id']}"
        target = NEXT.parent / entry["file"]
        assert target.is_file(), f"{where}: {entry['file']} does not exist"
        text = target.read_text(encoding="utf-8")
        assert entry["old"] != entry["new"], f"{where}: old and new are the same"
        found = text.count(entry["old"])
        assert found == 1, f"{where}: the old text stands {found} times, not once"
        assert entry["tests"], f"{where}: names no test"
        runner = entry.get("runner", "pytest")
        for test_id in entry["tests"]:
            if runner == "node":
                assert (NEXT / test_id).is_file(), f"{where}: {test_id} does not exist"
                continue
            file_part, _, name = test_id.partition("::")
            source = NEXT / file_part
            assert source.is_file(), f"{where}: {file_part} does not exist"
            assert f"def {name}(" in source.read_text(encoding="utf-8"), (
                f"{where}: {name} is not a test of {file_part}"
            )


def test_the_required_breaks_are_there():
    """The round's minimum: the pattern back to the old form, the run not
    compared, the step not compared, and the tie test broken from each side
    (the writer's and the reader's)."""
    table = json.loads(TABLE.read_text(encoding="utf-8"))
    named = {entry["id"]: entry for entry in table}
    for required in (
        "B1-pattern-legacy",
        "B2-run-not-compared",
        "B3-step-not-compared",
        "B5-prelude-form-tie",
        "B6-reader-pattern-legacy-tie",
    ):
        assert required in named, f"the table lacks {required}"
    # the tie is broken from the writer's side and from the reader's
    writer = named["B5-prelude-form-tie"]
    reader = named["B6-reader-pattern-legacy-tie"]
    assert writer["file"].endswith("prelude.js")
    assert reader["file"].endswith("spike_bounds.py")
    tie = "tests/cross/test_prelude__spike_bounds_label.py"
    assert any(test_id.startswith(tie) for test_id in writer["tests"])
    assert any(test_id.startswith(tie) for test_id in reader["tests"])
