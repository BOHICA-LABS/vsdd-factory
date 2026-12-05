"""The table of this round's breaks keeps itself honest (the launch notes):
every entry's file exists, its ``old`` stands in it exactly once, ``old`` and
``new`` differ, and every named test names a test of this tree. The breaks
themselves are measured by the round's tool (rewrite/tools/run_breaks.py)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.tree import tree_path

HERE = Path(__file__).resolve().parent
NEXT = HERE.parents[1]
TABLE = HERE / "story_resume_breaks.json"

ENTRIES = json.loads(TABLE.read_text(encoding="utf-8"))


def test_the_table_parses_as_a_list_of_well_shaped_entries():
    assert isinstance(ENTRIES, list) and ENTRIES
    for entry in ENTRIES:
        assert set(entry) == {"id", "file", "old", "new", "tests", "why", "runner"}, entry
        assert entry["id"] and entry["why"]
        assert isinstance(entry["tests"], list) and entry["tests"]


@pytest.mark.parametrize("entry", ENTRIES, ids=[one["id"] for one in ENTRIES])
def test_every_break_is_guarded(entry):
    file = tree_path(entry["file"])
    assert file.is_file(), entry["file"]
    text = file.read_text(encoding="utf-8")
    assert entry["old"] != entry["new"], entry["id"]
    assert text.count(entry["old"]) == 1, (
        f"{entry['id']}: the old text stands {text.count(entry['old'])} times")
    assert entry["runner"] in ("node", "pytest"), entry["id"]
    for node in entry["tests"]:
        _assert_collected(node, entry["runner"])


def _assert_collected(node: str, runner: str) -> None:
    """An entry names a test file (or, for pytest, a test in one) of the
    suites here: the file is here and it collects (it declares at least
    one test)."""
    path = NEXT / node.split("::")[0]
    assert path.is_file(), node
    text = path.read_text(encoding="utf-8")
    if runner == "node":
        assert "test(" in text, node
    else:
        assert "def test_" in text, node
