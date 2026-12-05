"""The unit's breaks table is honest (round widen-e2e-story-r3): every
break's `old` stands in its file exactly once, old and new differ, and
every test a break names exists. The measure
(``rewrite/tools/run_breaks.py``) refuses what it cannot apply; this test
says which entry rots before the measure is run over it."""

from __future__ import annotations

import json
from pathlib import Path

from tests.tree import tree_path

NEXT = Path(__file__).resolve().parents[2]
TABLE = NEXT / "tests" / "unit" / "e2e_story_breaks.json"

REQUIRED_KEYS = ("id", "file", "old", "new", "tests", "why")


def _assert_test_exists(test: str, break_id: str) -> None:
    """One pytest id ``tests/unit/<file>::<name>`` names an existing test
    function of an existing file (paths relative to ``next/``)."""
    assert "::" in test, (break_id, test)
    file_part, _, name = test.partition("::")
    path = NEXT / file_part
    assert path.is_file(), (break_id, test)
    text = path.read_text(encoding="utf-8")
    assert f"def {name}(" in text, (break_id, test)


def test_the_breaks_table_is_honest():
    table = json.loads(TABLE.read_text(encoding="utf-8"))
    assert isinstance(table, list) and table, "the table is a non-empty array"
    ids = [entry.get("id") for entry in table]
    assert len(ids) == len(set(ids)), f"a break is named twice: {ids}"
    for entry in table:
        for key in REQUIRED_KEYS:
            assert entry.get(key) or entry.get(key) == "", (entry["id"], key)
        assert entry["old"] != entry["new"], entry["id"]
        target = tree_path(entry["file"])
        assert target.is_file(), (entry["id"], entry["file"])
        text = target.read_text(encoding="utf-8")
        found = text.count(entry["old"])
        assert found == 1, (entry["id"], f"the old text stands {found} times")
        for test in entry["tests"]:
            _assert_test_exists(test, entry["id"])
