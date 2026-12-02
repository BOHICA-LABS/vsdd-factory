"""The breaks table of the import battery is honest (finding ORCH-66).

Every entry of ``battery_import_breaks.json`` names a file that exists, an
old text that stands in it exactly once and differs from the break's new
text, and pytest ids that name collected tests — so a later change of the
battery that moves a guarded line fails here until the break is written
again. The breaks themselves are measured by the orchestrating session's
tool (``run_breaks.py``), never by this test.

The second half guards the lines the round's finding names: the import's
entry in the generated coverage, the argument that runs ``sync``, the
planting the marker-through break cuts, the copy-path plantings the
title-marker breaks cut (``conf-story-title-marker``,
``conf-epic-title-marker``), and the wiring that runs the import
beside the scratch project and judges its conversion with the same
differential. A change of any of them fails here until the table is written
again.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
NEXT = ROOT / "next"
TABLE = Path(__file__).resolve().parent / "battery_import_breaks.json"
BATTERY = Path(__file__).resolve().parent / "test_index_wall_markers.py"

#: Lines of the battery file the finding names, per fragment: each stands in
#: the file and is part of some entry's ``old``.
GUARDED: tuple[str, ...] = (
    # the coverage's one exclusion: the import runs beside, neither ruled
    # nor named
    'if words not in ruled and words != ("import",)',
    # the planting the marker-through break cuts
    "%s body of the old story.",
    # the argument that runs the whole-named sync command
    '("sync",): (),',
    # the copy-path plantings the title-marker breaks cut (ORCH-66 part 1):
    # the old story's heading, whose text the conversion reads as its
    # title, and the old epic's heading, whose title the minted request
    # carries
    "# Story S-2.01: fast login",
    "# Epic E-2: the restored profile",
)

#: The wiring of the import scene: without it the battery runs no import and
#: the differential judges nothing of what it printed and stored.
WIRED: tuple[str, ...] = (
    "def build_import(",
    "def battery_import(",
    "def imported_sources(",
    "build_import(import_root)",
    "battery_import(import_root)",
    "judge(import_root, import_project, import_hits, walls, classes,"
)


def test_every_entry_names_its_line_and_its_test():
    entries = json.loads(TABLE.read_text(encoding="utf-8"))
    assert isinstance(entries, list) and len(entries) >= 1
    wanted: dict[str, list[str]] = {}
    for entry in entries:
        file = ROOT / entry["file"]
        assert file.exists(), (entry["id"], entry["file"])
        text = file.read_text(encoding="utf-8")
        assert text.count(entry["old"]) == 1, (
            entry["id"], f'{entry["old"]!r} stands {text.count(entry["old"])}x in {entry["file"]}'
        )
        assert entry["old"] != entry["new"], entry["id"]
        assert entry["tests"], entry["id"]
        for test in entry["tests"]:
            assert test.startswith("tests/"), (entry["id"], test)
            wanted.setdefault(test, []).append(entry["id"])
    # every named test id names a test that exists (collected, not run)
    collected = _collected(sorted(wanted), sys.executable, os.environ.copy())
    for test, ids in sorted(wanted.items()):
        assert test in collected, (ids, test, "did not collect")


def _collected(test_ids: list[str], python: str, environment: dict[str, str]) -> set[str]:
    """The node ids pytest collects of ``test_ids``, run by ``python`` —
    the interpreter running this test, never whatever ``python`` PATH
    finds."""
    out = subprocess.run(
        [python, "-B", "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider",
         *test_ids],
        cwd=NEXT, capture_output=True, text=True, env=environment,
    )
    assert out.returncode == 0, out.stdout + out.stderr
    return {line for line in out.stdout.splitlines() if line.startswith("tests/")}


def test_every_guarded_line_is_named_by_an_entry():
    """Every line the finding names stands in the battery and some entry's
    ``old`` carries it, so breaking it is measured, and the wires that run
    the import and judge its conversion stand behind the fixture."""
    text = BATTERY.read_text(encoding="utf-8")
    entries = json.loads(TABLE.read_text(encoding="utf-8"))
    for fragment in GUARDED:
        assert fragment in text, (fragment, "stands in no file")
        assert any(fragment in entry["old"] for entry in entries), (
            fragment, "no entry of the table guards it"
        )
    for fragment in WIRED:
        assert fragment in text, (fragment, "the import scene is unwired")


def test_the_battery_runs_the_whole_word_register():
    """The finding's own shape, read aloud: every registered command the
    battery does not run is named in SKIPPED, the sync command is run by its
    whole name, and the import's word is in the battery's table — the three
    sentences the seven tests error on when the coverage closes again."""
    text = BATTERY.read_text(encoding="utf-8")
    assert '("sync",): (),\n' in text
    assert 'words != ("import",)' in text
    assert "def battery_import(" in text
    # the SKIPPED table stays the named-commands table: the import sits in no
    # entry of it, for the command runs beside
    assert '"import"' not in text[text.index("SKIPPED = {"):text.index("EXIT_ONE =")]
