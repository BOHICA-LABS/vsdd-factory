"""The round co-final-product-2's own cases (the last close-out's product
and tests round, 2026-12-05).

Each case here holds a clause or a row the round's findings name and no
landed test carried:

- the flag-record placement of ``methods/story.md``
  (fix-method-paths-C1-1): the record's path is said by the method, and
  ``vsdd path`` is not asked for a flag's key -- measured on this base
  through the tree's own ``bin/vsdd`` in a scratch project with flags on:
  ``path new-checkout --json`` answers ``kind '', path '', exists false``
  with exit 1, and ``list flag --json`` names
  ``.factory/stories/flags/new-checkout.md`` as the record's path;
- the maintain survey's scenario-freshness sweep reading the one
  ``nothing to start`` predicate before the catalogue's active scenarios
  (fix-demo-story-C1-7), measured through the real builder;
- the wait of ``test_record`` reading what it checks
  (fix-preview-race-C1-3), held by the form of its source.

Nothing under ``rewrite/`` is read and nothing above this tree is climbed
to.
"""

from __future__ import annotations

import unittest
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]

STORY_MD = NEXT / "plugins" / "vsdd-factory" / "methods" / "story.md"
PREVIEW_CLI = NEXT / "tests" / "unit" / "test_preview_cli.py"

#: The placement clause of the Feature flags paragraph, word for word: the
#: path under the project that ``vsdd list flag --json`` shows for a flag,
#: and no question to ``vsdd path``.
PLACEMENT = (
    "writes its record from `templates/flag.md`, "
    "at the project's `.factory/stories/flags/<key>.md`"
)
NOT_ASKED = "`vsdd path` is not asked for it"


class TestStoryMethodPlacesTheFlagRecord(unittest.TestCase):
    """fix-method-paths-C1-1: the Feature flags paragraph places the
    record itself; the writer is never sent to ``vsdd path`` for a flag
    key, which ``artifacts.path_for`` never answers (a stem kind)."""

    def test_the_flag_record_is_placed_by_the_method(self):
        text = STORY_MD.read_text(encoding="utf-8")
        self.assertIn(PLACEMENT, text, text)
        self.assertIn(NOT_ASKED, text, text)


class TestFreshnessSweepNothingToStart(unittest.TestCase):
    """fix-demo-story-C1-7: ``_due_scenario_freshness`` answers the reason
    ``nothing to start`` when ``vsdd.gates.schedule.nothing_to_start``
    holds -- the one predicate, read before the catalogue's active
    scenarios -- and gives the batches as before when a run command
    stands. Measured on this base through the real builder: the row
    answers ``nothing to start`` with ``commands.run`` empty, and
    ``{'batches': [['HS-001']], ...}`` with one set."""

    def test_an_active_scenario_with_no_run_command(self):
        from tests.unit import wf_maintain_project as wfmp
        from vsdd.config import load
        from vsdd.state.surveys import row_maintain

        root = wfmp.make(self._tmp(), product_cycle=False, scenarios="one-active")
        config = load(root / ".factory" / "factory.toml")
        self.assertEqual(config.command("run"), "", "the builder sets no run")
        row = row_maintain._due_scenario_freshness(root, config)
        self.assertEqual(row, "nothing to start", row)

    def test_an_active_scenario_with_a_run_command_gives_the_batches(self):
        from tests.unit import wf_maintain_project as wfmp
        from tests.unit._repo import set_keys
        from vsdd.config import load
        from vsdd.state.surveys import row_maintain

        root = wfmp.make(self._tmp(), product_cycle=False, scenarios="one-active")
        set_keys(root, "commands", run="true")
        config = load(root / ".factory" / "factory.toml")
        row = row_maintain._due_scenario_freshness(root, config)
        self.assertIsInstance(row, dict, row)
        self.assertEqual(row["batches"], [["HS-001"]], row)
        self.assertEqual(len(row["scenarios"]), 1, row)

    def _tmp(self) -> Path:
        """A fresh tree that removes itself (co-final-product-2-C1-3): the
        case registers the removal, so a run of the file leaves no
        ``co-final-product-2-fresh-*`` folder behind in its TMPDIR."""
        import shutil
        import tempfile

        path = Path(tempfile.mkdtemp(prefix="co-final-product-2-fresh-"))
        self.addCleanup(shutil.rmtree, path, True)
        return path


class TestTheRecordWaitReadsWhatItChecks(unittest.TestCase):
    """fix-preview-race-C1-3: the wait of ``test_record`` holds the file's
    own content -- the line that names the click and the line break the
    later read walks -- not the file's bare existence, which the server's
    ``openat`` and its ``write`` are two calls of. The test reads the
    source of ``test_record`` and holds the wait's three conjuncts."""

    def test_the_wait_condition_carries_the_line_and_the_break(self):
        source = PREVIEW_CLI.read_text(encoding="utf-8")
        at = source.find("def test_record(")
        self.assertGreaterEqual(at, 0, "no test_record in test_preview_cli.py")
        end = source.find("\ndef ", at + 1)
        body = source[at:end if end > 0 else len(source)]
        wait = [
            line for line in body.split("\n")
            if "wait_until(lambda" in line and "w2-click" in line
        ]
        self.assertEqual(len(wait), 1, wait)
        condition = wait[0].strip()
        self.assertEqual(
            condition,
            "assert wait_until(lambda: events_path.exists() and "
            "'\"w2-click\"' in events_path.read_text(encoding='utf8') and "
            "events_path.read_text(encoding='utf8').endswith('\\n'), 5)",
            condition,
        )


if __name__ == "__main__":
    unittest.main()
