"""Close-out round co-methods-1: the four entries as text guards.

Each test reads the shipped file and names the clause the entry's WHAT IS LEFT
puts there, so a break of one clause is loud alone (WR-skills-control-17,
WB-prelude-3, WB-story-rest-1, WR-story-rest-C2-1). The last test reads the
round's break table and holds that every entry's ``old`` text stands exactly
once in its file -- the same precondition tools/run_breaks.py applies a break
under. Counts are not pinned anywhere: each walk names the rows it means.
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"

CONVENTIONS = PLUGIN / "methods" / "conventions.md"
TECHNICAL_WRITER = PLUGIN / "agents" / "technical-writer.md"
FIX_FINDINGS = PLUGIN / "methods" / "fix-findings.md"
TEST_FIXES = PLUGIN / "methods" / "test-fixes.md"
STORY_JS = PLUGIN / "workflows" / "story.js"
BREAKS_TABLE = NEXT / "tests" / "unit" / "co_methods_breaks.json"


class TestConventionsInputsQualifier(unittest.TestCase):
    """WR-skills-control-17: the Inputs clause is qualified, so an architect
    reading it alone beside setup's P1 does not stop blocked on a typed
    setup 11(c) -- the rules may come from the CLAUDE.md the task names."""

    def test_the_build_rules_clause_is_qualified(self):
        text = CONVENTIONS.read_text(encoding="utf-8")
        self.assertIn(
            "The build rules to record, each with its source, "
            "as the task gives them or read from the `CLAUDE.md` it names;",
            text,
            "conventions.md's first Inputs clause must carry the P1 qualifier",
        )


class TestTechnicalWriterSeverity(unittest.TestCase):
    """WB-prelude-3: the agent returns findings in its docs-drift sweep, so its
    file carries the `## Severity` heading and the build stamps the severity
    table and the finding-key rule beneath it, laid out as adversary.md's."""

    def test_severity_heading_and_stamped_regions(self):
        text = TECHNICAL_WRITER.read_text(encoding="utf-8")
        lines = text.splitlines()
        self.assertIn("## Severity", lines, "the agent file must carry a line exactly `## Severity`")
        heading = lines.index("## Severity")
        first_sev = text.find("<!-- >>> stamped:severity -->")
        self.assertNotEqual(first_sev, -1, "the severity table must be stamped into the file")
        self.assertGreater(first_sev, text.find("## Severity"), "the stamps follow the heading")
        # the layout adversary.md carries: the stamp opens the very line after
        # the heading, so the heading is used and not only located (co-methods-C1-1)
        self.assertEqual(lines[heading + 1], "<!-- >>> stamped:severity -->",
                         "the severity stamp must open the line after the heading")
        self.assertIn("<!-- >>> stamped:keyrule -->", text, "the finding-key rule must be stamped too")

    def test_severity_heading_precedes_result(self):
        text = TECHNICAL_WRITER.read_text(encoding="utf-8")
        lines = text.splitlines()
        # an absent heading must fail here too, where find answers -1 and
        # the comparison below would pass (co-methods-C1-1)
        self.assertIn("## Severity", lines, "the agent file must carry a line exactly `## Severity`")
        self.assertLess(
            lines.index("## Severity"),
            lines.index("## Result"),
            "the severity section sits with the other sections, before the Result",
        )


class TestFixFindingsRepair(unittest.TestCase):
    """WB-story-rest-1: the widened repair reports frozen tests through
    test_defects, so the method says it -- in the Do-not bullet and in step 5."""

    def test_do_not_bullet_covers_a_repair(self):
        text = FIX_FINDINGS.read_text(encoding="utf-8")
        self.assertIn(
            "- Edit a test; a wrong one is `disputed`, or `test_defects` "
            "in the implement stage and in a repair.",
            text,
            "the Do-not bullet must cover the repair, not only the implement stage",
        )

    def test_step5_lists_the_frozen_test_that_must_change(self):
        text = FIX_FINDINGS.read_text(encoding="utf-8")
        self.assertIn(
            "A frozen test that must change: resolve and stage what is yours, "
            "then `blocked`, listing it in `test_defects`.",
            text,
            "step 5 must say what a repair does with a frozen test it must change",
        )


class TestTestFixesPendingGreen(unittest.TestCase):
    """WR-story-rest-C2-1: the task's also-run sentence and the method's step 4
    give one rule for a green that prints state `pending` -- run it again and
    return the final output. Plus WB-story-rest-1's When row (WB names both
    files; test-fixes.md is this entry's file)."""

    def test_step4_reruns_a_pending_green(self):
        lines = TEST_FIXES.read_text(encoding="utf-8").splitlines()
        step4 = next(
            (line for line in lines if line.startswith("4. A green gate command in the task:")),
            "",
        )
        self.assertTrue(step4, "step 4 of test-fixes.md must name the green gate command")
        self.assertIn("again while it prints state `pending`", step4, "step 4 must re-run a pending green")
        self.assertIn("return its final output as it is", step4, "step 4 must return the final output")

    def test_when_row_names_the_delivery_round_step(self):
        """ORCH-338: the When row's opening paragraph alone names the
        delivery round's `test-defects-r<n>` step -- the paragraph that
        begins `The fix-test-writer-l<n>-p<k> step` and ends at its blank
        line, before the first numbered step -- so the clause's removal
        fails here whatever other lines name the step (a whole-file
        assertion stayed green once co-late-plugin-texts named the step in
        step 6 and the Result). The old assertion this replaces read the
        whole file: `self.assertIn("`test-defects-r<n>`", text)`; the new
        one fails wherever it failed, and beside it."""
        text = TEST_FIXES.read_text(encoding="utf-8")
        at = text.find("The `fix-test-writer-l<n>-p<k>` step")
        self.assertNotEqual(at, -1, "the When row's opening paragraph is missing")
        opening = text[at:text.find("\n\n", at)]
        self.assertTrue(opening.strip(), "the opening paragraph is empty")
        self.assertIn("`test-defects-r<n>`", opening, "the When row's opening paragraph names the delivery round's step")

    def test_the_step_and_result_lines_name_the_delivery_round_step(self):
        """ORCH-338, the two later mentions co-late-plugin-texts added: step
        6's answering line and the Result's data sentence name the
        delivery round's `test-defects-r<n>` step, each by its own line, so
        one break row takes the name out of that line alone."""
        text = TEST_FIXES.read_text(encoding="utf-8")
        self.assertIn(
            "Answering a `test-defects` or `test-defects-r<n>` report:",
            text,
            "step 6 names the delivery round's test-defects-r<n> report",
        )
        self.assertIn(
            "on a `test-defects` or `test-defects-r<n>` step",
            text,
            "the Result's data sentence names the delivery round's step",
        )


class TestStoryAlsoRunSentence(unittest.TestCase):
    """The method's step 4 holds beside the script's also-run sentence: the
    review fixer's task to the test-writer (the tw branch) re-runs a pending
    green, so the two texts give one rule."""

    def test_also_run_sentence_reruns_a_pending_green(self):
        text = STORY_JS.read_text(encoding="utf-8")
        self.assertIn("After the re-freeze below, also run:", text, "the also-run sentence is present")
        self.assertIn(
            'If it prints state "pending", run the same command again. '
            "And add its output to gates.",
            text,
            "the also-run sentence must re-run a pending green",
        )


class TestBreaksTable(unittest.TestCase):
    """The round's break table is appliable: every entry's ``old`` stands
    exactly once in its file, as run_breaks.py requires before it measures."""

    def test_every_break_old_stands_once(self):
        table = json.loads(BREAKS_TABLE.read_text(encoding="utf-8"))
        self.assertIsInstance(table, list)
        self.assertTrue(table, "the break table must not be empty")
        walked = 0
        for entry in table:
            walked += 1
            with self.subTest(id=entry["id"]):
                target = NEXT.parent / entry["file"]
                self.assertEqual(
                    target.read_text(encoding="utf-8").count(entry["old"]),
                    1,
                    f"{entry['id']}: old must stand exactly once in {entry['file']}",
                )
        self.assertGreater(walked, 0, "the walk over the table must not be empty")
