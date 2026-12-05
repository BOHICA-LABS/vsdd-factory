"""Tests for the close-out round co-check-bound (WR-team-core-C1-2).

The inert launcher check in tools/check.py judges the inert path by what it
does — it starts no interpreter and touches nothing, the words of spec topic
hooks-inert — in place of the old 500 ms wall-clock bound, which failed only
under this machine's load and passed alone. This module also holds the
round's table of breaks beside it: co_check_bound_breaks.json.
"""

from __future__ import annotations

import importlib.util
import inspect
import json
import unittest
from pathlib import Path

from tests.tree import tree_path

# NEXT is the tree's own root, the folder that holds tests/, plugins/ and
# tools/: next/ while the tree is staged, the repository's root once it is
# promoted.
NEXT = Path(__file__).resolve().parents[2]
TABLE = Path(__file__).resolve().parent / "co_check_bound_breaks.json"

_spec = importlib.util.spec_from_file_location("vsdd_check", NEXT / "tools" / "check.py")
_check = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(_check)


def _fake_launch(recording_leg: int = 0, touch_leg: int = 0):
    """A launch() stand-in for launcher_inert_outside_factory_projects.

    recording_leg N makes the Nth launch record a call into that leg's probe
    log, exactly as a stand-in interpreter would; touch_leg N makes the Nth
    launch drop a file into the project it launches in. The check makes two
    launches: leg 1 is the plain non-factory project, leg 2 the linked
    worktree of a non-factory repository."""

    from subprocess import CompletedProcess

    calls = {"n": 0}

    # the stand-in's launch() answers the shape check.py's launch() calls
    def launch(process_args, base, stdin_text="", **env_overrides):
        calls["n"] += 1
        if recording_leg and calls["n"] == recording_leg:
            log = env_overrides.get("VSDD_LAUNCHER_PROBE_LOG")
            if log:
                Path(log).write_text("uv run --quiet --no-config hook.py gate\n", encoding="utf-8")
        if touch_leg and calls["n"] == touch_leg:
            (Path(base) / "stray.bin").write_bytes(b"touched by a broken inert path")
        return CompletedProcess(process_args, 0, stdout="", stderr="")

    return launch


class TestCoCheckBound(unittest.TestCase):
    def test_inert_check_raises_when_the_gate_leg_starts_an_interpreter(self) -> None:
        saved = _check.launch
        try:
            _check.launch = _fake_launch(recording_leg=1)
            with self.assertRaises(_check.CheckError):
                _check.launcher_inert_outside_factory_projects()
        finally:
            _check.launch = saved

    def test_inert_check_raises_when_the_worktree_leg_starts_an_interpreter(self) -> None:
        saved = _check.launch
        try:
            _check.launch = _fake_launch(recording_leg=2)
            with self.assertRaises(_check.CheckError):
                _check.launcher_inert_outside_factory_projects()
        finally:
            _check.launch = saved

    def test_inert_check_raises_when_the_gate_leg_touches_something(self) -> None:
        saved = _check.launch
        try:
            _check.launch = _fake_launch(touch_leg=1)
            with self.assertRaises(_check.CheckError):
                _check.launcher_inert_outside_factory_projects()
        finally:
            _check.launch = saved

    def test_inert_check_raises_when_the_worktree_leg_touches_something(self) -> None:
        saved = _check.launch
        try:
            _check.launch = _fake_launch(touch_leg=2)
            with self.assertRaises(_check.CheckError):
                _check.launcher_inert_outside_factory_projects()
        finally:
            _check.launch = saved

    def test_inert_check_passes_when_the_fake_launch_is_quiet(self) -> None:
        """The behavioural assertions do not fire on a well-behaved inert path."""
        saved = _check.launch
        try:
            _check.launch = _fake_launch()
            _check.launcher_inert_outside_factory_projects()
        finally:
            _check.launch = saved

    def test_inert_check_carries_no_wall_clock_bound(self) -> None:
        """WR-team-core-C1-2: the check judges behaviour, not the clock; the
        500 ms bound it replaced fails only under this machine's load."""
        source = inspect.getsource(_check.launcher_inert_outside_factory_projects)
        self.assertNotIn("perf_counter", source)
        self.assertNotIn("elapsed", source)
        self.assertNotIn("< 500", source)

    def test_breaks_table_old_texts_stand_exactly_once(self) -> None:
        """Each break's `old` stands exactly once in the file it names, so the
        breaks tool can apply it; every entry carries the fields it needs."""
        table = json.loads(TABLE.read_text(encoding="utf-8"))
        self.assertTrue(isinstance(table, list) and table, "the break table is a non-empty array")
        for entry in table:
            with self.subTest(break_id=entry.get("id")):
                for key in ("id", "file", "old", "new", "tests", "why"):
                    self.assertIn(key, entry)
                self.assertNotEqual(entry["old"], entry["new"])
                self.assertTrue(entry["tests"], "a break names the tests that guard its line")
                text = tree_path(entry["file"]).read_text(encoding="utf-8")
                self.assertEqual(text.count(entry["old"]), 1,
                                 f"{entry['id']}: old stands in {entry['file']} exactly once")


if __name__ == "__main__":
    unittest.main()
