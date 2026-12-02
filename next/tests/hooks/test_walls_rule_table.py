"""The break table's own honesty (the round's notes): for every entry of
``walls_rule_breaks.json`` the file exists, the old text stands in it exactly
once, old and new differ, and every named test id names a test that exists —
collected, not run. The measured application of each break is the
orchestrator's ``run_breaks.py``."""

from __future__ import annotations

import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TABLE = Path(__file__).resolve().parent / "walls_rule_breaks.json"


def _load_table():
    table = json.loads(TABLE.read_text(encoding="utf-8"))
    assert isinstance(table, list), "the break table is a JSON array"
    assert table, "the break table holds at least one break"
    seen = set()
    for entry in table:
        for key in ("id", "file", "old", "new", "tests", "why"):
            assert key in entry, (key, entry)
        assert entry["id"] not in seen, entry["id"]
        seen.add(entry["id"])
    return table


def test_every_break_names_live_text_and_tests():
    """Every entry: the file exists, the old text stands in it exactly once,
    old and new differ, and every named test id names a test that exists."""
    table = _load_table()
    for entry in table:
        target = ROOT / entry["file"]
        assert target.exists(), (entry["id"], entry["file"])
        text = target.read_text(encoding="utf-8")
        assert entry["old"] != entry["new"], entry["id"]
        assert text.count(entry["old"]) == 1, (
            entry["id"], "the old text stands", text.count(entry["old"]))
        assert entry["tests"], (entry["id"], "names no test")
        for test_id in entry["tests"]:
            _assert_collectable(entry["id"], test_id)


def _assert_collectable(break_id: str, test_id: str) -> None:
    """The id ``tests/<file>::<name>`` names an existing test function of its
    module, so pytest collects it — the measure runs it, this test does
    not."""
    path, _, name = test_id.partition("::")
    module_path = ROOT / "next" / path
    assert module_path.exists(), (break_id, test_id, "no such test file")
    tree = ast.parse(module_path.read_text(encoding="utf-8"))
    names = {
        node.name
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    assert name in names, (break_id, test_id, "no such test")
