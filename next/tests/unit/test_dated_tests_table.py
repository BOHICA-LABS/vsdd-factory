"""The breaks table of the dated-tests round keeps its promises (ORCH-57).

Every entry of ``next/tests/unit/dated_tests_breaks.json`` names a file of
this repository, a text that stands in it exactly once, a different text
that replaces it, and pytest ids that must fail once the replacement is
made. This file checks the promises statically, entry by entry: it applies
nothing.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TABLE = Path(__file__).resolve().parent / "dated_tests_breaks.json"


def _load():
    entries = json.loads(TABLE.read_text(encoding="utf-8"))
    assert isinstance(entries, list), "the breaks table is a JSON array"
    return entries


def test_every_entry_has_its_fields():
    for entry in _load():
        for field in ("id", "file", "old", "new", "tests", "why"):
            assert field in entry, (entry.get("id"), field)


def test_every_id_is_unique_and_non_empty():
    ids = [entry["id"] for entry in _load()]
    assert ids and all(ids)
    assert len(set(ids)) == len(ids), "a break id repeats"


def test_every_named_file_exists():
    for entry in _load():
        path = ROOT / entry["file"]
        assert path.is_file(), entry["id"]


def test_old_stands_exactly_once_and_differs_from_new():
    for entry in _load():
        path = ROOT / entry["file"]
        text = path.read_text(encoding="utf-8")
        assert entry["old"] != entry["new"], entry["id"]
        assert text.count(entry["old"]) == 1, entry["id"]


def test_every_test_id_names_an_existing_test():
    for entry in _load():
        assert entry["tests"], entry["id"]
        for test_id in entry["tests"]:
            file_part, _, name = test_id.partition("::")
            path = ROOT / "next" / file_part
            assert path.is_file(), test_id
            assert name and "::" not in name, test_id
            assert f"def {name}" in path.read_text(encoding="utf-8"), test_id
