"""The close-out round co-skills-control-tests: the breaks table's shape.

WR-skills-control-6 part (c) and WR-skills-control-C2-1 are held in
``test_skills_control_commands.py`` (the entries' file); this module holds
the round's table: every break's ``old`` must stand exactly once in the file
it breaks, so the table stays applicable line by line.
"""

from __future__ import annotations

import json
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
ROOT = Path(__file__).resolve().parents[3]
TABLE = NEXT / "tests" / "unit" / "co_skills_control_tests_breaks.json"


def test_every_break_old_stands_exactly_once_in_its_file():
    breaks = json.loads(TABLE.read_text(encoding="utf-8"))
    assert isinstance(breaks, list) and breaks, TABLE
    for one in breaks:
        assert one["file"] and one["old"] and one["new"] and one["tests"], one.get("id")
        assert one["new"] != one["old"], one["id"]
        path = ROOT / one["file"]
        text = path.read_text(encoding="utf-8")
        assert text.count(one["old"]) == 1, (one["id"], one["file"], text.count(one["old"]))
        for test in one["tests"]:
            assert test.startswith("tests/"), (one["id"], test)
