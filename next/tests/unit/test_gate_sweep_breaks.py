"""The breaks table's keeper (round fix-gate-sweep, plan gate-sweep.md 6):
every entry of ``gate_sweep_breaks.json`` names a file that is, an ``old``
that stands in it exactly once, a ``new`` that differs from it, and test ids
that collect. The tests are collected here, never run: the measuring is
``rewrite/tools/run_breaks.py``'s."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
NEXT = REPO / "next"
TABLE = NEXT / "tests" / "unit" / "gate_sweep_breaks.json"

_collected: dict = {}


def entries() -> list:
    table = json.loads(TABLE.read_text(encoding="utf-8"))
    assert isinstance(table, list) and table, "the table is a non-empty JSON array"
    return table


def collected(test_file: str) -> set:
    """The ids ``pytest --collect-only`` finds in one test file (cached: the
    tests are collected, not run)."""
    if test_file not in _collected:
        done = subprocess.run(
            [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
             "--collect-only", test_file],
            cwd=NEXT, capture_output=True, text=True,
            env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        assert done.returncode == 0, (test_file, done.stdout, done.stderr)
        _collected[test_file] = {line.strip() for line in done.stdout.splitlines()
                                 if "::" in line}
    return _collected[test_file]


def test_every_entry_names_a_break_that_can_be_applied():
    seen = set()
    for entry in entries():
        assert set(entry) == {"id", "file", "old", "new", "tests", "why"}, entry.get("id")
        assert entry["id"] and entry["id"] not in seen, entry["id"]
        seen.add(entry["id"])
        assert entry["old"] != entry["new"], entry["id"]
        assert entry["tests"], entry["id"]
        assert entry["why"], entry["id"]


def test_every_old_text_stands_once():
    for entry in entries():
        target = REPO / entry["file"]
        assert target.is_file(), (entry["id"], entry["file"])
        text = target.read_text(encoding="utf-8")
        assert text.count(entry["old"]) == 1, (entry["id"], entry["file"])


def test_every_named_test_id_collects():
    for entry in entries():
        for test_id in entry["tests"]:
            test_file = test_id.split("::")[0]
            assert (NEXT / test_file).is_file(), (entry["id"], test_id)
            assert test_id in collected(test_file), (entry["id"], test_id)
