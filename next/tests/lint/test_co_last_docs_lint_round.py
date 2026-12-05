"""The round co-last-docs-lint's own cases (close-out leftovers, 2026-12-04).

Each case here was measured on the round's base (af44047d) before the fix it
guards, through the grammar's own function, and once more after: the
hyphenated counts the function-word guard passed in silence
(WR-docs-contrib-C2-1), the workflow-suffix rule's one home
(WR-docs-contrib-C2-2), the closed table of time words behind
``duration_problems`` (docs-contrib-r3-C1-3), the one column of the
``## Check your work`` comments (docs-contrib-r3-C1-1), and the live
documents, which give ``[]`` before and after. The second round's cases --
the closed ordinal table and the command line's left edge
(co-last-docs-lint-C1-1), the thirteen words and the spaced hour
(co-last-docs-lint-C1-2) -- were measured the same way on the mark 75cde864,
before the fix, and once more after. A child here is
``sys.executable -B`` over a temporary directory of the test's own; nothing
under ``rewrite/`` is read and nothing above this tree is climbed to.
"""

from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]

_LINT = NEXT / "tests" / "lint"
if str(_LINT) not in sys.path:
    sys.path.insert(0, str(_LINT))


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


DL = _load("vsdd_docs_contrib_lint_round", _LINT / "docs_contrib_lint.py")


def _documents() -> dict:
    texts, problems = DL.read_documents(NEXT)
    assert problems == [], problems
    return texts


class TestCountGapHyphenated(unittest.TestCase):
    """WR-docs-contrib-C2-1: the guard of G-COUNT ends in whitespace, so a
    hyphenated word is a function word only by its first part."""

    REFUSED = (
        "20 in-process hooks",
        "12 on-demand skills",
        "3 run-time checks",
        "3 for-each scripts",
        "20 to-do checks",
        "4 at-risk hooks",
        "2 if-then rules",
    )
    PROSE = (
        "Node 24 runs the workflows.",
        "step 2 runs the hooks.",
        "exit 2 when the hooks.",
        "line 12 of the checks.",
        "Python 3 and the rules.",
        "the 2 tiers and the checks.",
    )

    def test_hyphenated_counts_are_refused_and_prose_passes(self):
        for bad in self.REFUSED:
            problems = DL.count_problems({"README.md": f"It ships {bad}.\n"})
            self.assertNotEqual(problems, [], bad)
            self.assertIn("counts the shipped parts", problems[0], bad)
        for good in self.PROSE:
            self.assertEqual(DL.count_problems({"README.md": good}), [], good)


class TestWorkflowSuffixOneHome(unittest.TestCase):
    """WR-docs-contrib-C2-2: one home of the ``*.yml``/``*.yaml`` rule."""

    def test_a_lone_yaml_workflow_is_measured(self):
        with tempfile.TemporaryDirectory(prefix="vsdd-round-yaml-") as holder:
            workflows = Path(holder)
            (workflows / "ci.yaml").write_text(
                "env:\n  KEY: ${{ secrets.SECOND_NAME }}\n", encoding="utf-8"
            )
            helper = DL._workflow_files(workflows)
            self.assertEqual([path.name for path in helper], ["ci.yaml"])
            text = (
                "## Secrets\n\n- `FIRST_NAME` from the workflow\n\n"
                "```\ngh secret set FIRST_NAME --repo o/r\n```\n"
            )
            problems = DL.secret_problems(text, workflows)
            self.assertEqual(
                problems,
                ["RELEASING.md: the workflow secret SECOND_NAME is not listed under ## Secrets"],
            )


class TestDurationClosedTable(unittest.TestCase):
    """docs-contrib-r3-C1-3: the duration grammar reads every line that
    names ``check.py`` against the closed table of time words."""

    COMMAND = "    uv run --no-sync python tools/check.py  # {0}\n"

    def test_refused_cases(self):
        refused_groups = (
            # (1) hyphenated
            ("a three-minute run", "a 3-minute run"),
            # (2) a unit written onto its number
            ("45min", "~1h", "~45m"),
            # (3) units outside the old number-unit form
            ("1 hr", "2 hrs", "500 ms"),
            # (4) tens outside the number tables
            ("forty minutes", "thirty seconds", "ninety seconds"),
            # (5) no number at all
            ("a few minutes", "several minutes", "minutes, not seconds"),
            # (6) the command named without its folder
            ("uv run --no-sync python check.py static # about three minutes",
             "Run `check.py` (about three minutes)."),
            # the ruling's own refused cases
            ("about three minutes", "3 minutes", "an hour", "~45 min", "5 seconds"),
        )
        for group in refused_groups:
            for case in group:
                line = case if "check.py" in case else self.COMMAND.format(case)
                problems = DL.duration_problems({"CLAUDE.md": line})
                self.assertNotEqual(problems, [], case)
                self.assertTrue(
                    problems[0].startswith("CLAUDE.md: line "),
                    (case, problems),
                )

    def test_the_ordinal_exception_passes(self):
        self.assertEqual(
            DL.duration_problems({"CLAUDE.md": self.COMMAND.format("run it a second time")}),
            [],
        )

    def test_the_ordinal_table_is_closed(self):
        """co-last-docs-lint-C1-1: the ordinal exception is a closed table --
        a determiner of the closed set before ``second`` and one of the
        ordinal's own nouns. A ``second`` before any other word is the unit
        and is refused, and an ordinal that states no duration passes."""
        refused = (
            "takes a second or two",
            "a second at most",
            "about a second per test",
            "under a second each",
            "a second and a half",
            # co-last-docs-lint-C2-1: the open half is the determiner's alone
            # -- 'a second check' names none of the ordinal's own nouns, and
            # the plural 'the seconds' the first alternative's edge refuses
            "the seconds",
            "a second check",
        )
        for case in refused:
            problems = DL.duration_problems({"CLAUDE.md": self.COMMAND.format(case)})
            self.assertNotEqual(problems, [], case)
        for case in (
            "run it a second time",
            "a second pass of the tier",
            "the second tier",
            "every second run",
            # co-last-docs-lint-C2-1: after the, every or each the ordinal
            # states no duration -- the open half of the split exception
            "the second step",
            "the second runs",
            "every second check",
            "each second",
        ):
            self.assertEqual(
                DL.duration_problems({"CLAUDE.md": self.COMMAND.format(case)}),
                [],
                case,
            )

    def test_the_grammar_edges_are_held(self):
        """co-last-docs-lint-C2-2: one case at the edge of each of the three
        patterns the closed-table round brought in -- the ``\\b`` after the
        ordinal's noun table (``a second timeout`` is the unit: ``timeout``
        is none of its nouns), the left edge of the command's name
        (``mycheck.py``, ``9check.py``, ``x.check.py`` and
        ``pre-check.py`` are no line that names the command), and the
        spaced hour's two edges (a letter after the ``h``, no digit before
        it). Each edge was measured on the mark 6527be0a as given, and each
        flips when its edge is broken."""
        problems = DL.duration_problems({"CLAUDE.md": self.COMMAND.format("a second timeout")})
        self.assertNotEqual(problems, [], "a second timeout")
        for case in (
            "mycheck.py 3 minutes",
            "9check.py 3 minutes",
            "x.check.py 3 minutes",
            "pre-check.py 3 minutes",
        ):
            self.assertEqual(DL.duration_problems({"CLAUDE.md": case}), [], case)
        for case in ("Python 3 handles it", "press h to stop"):
            self.assertEqual(
                DL.duration_problems({"CLAUDE.md": self.COMMAND.format(case)}),
                [],
                case,
            )

    def test_the_command_line_has_a_left_edge(self):
        """co-last-docs-lint-C1-1: a line that names another file ending in
        ``check.py`` (``tests/lint/test_check.py``) is not a line that names
        the command; the command with its folder or in backticks still is."""
        self.assertEqual(
            DL.duration_problems(
                {"CLAUDE.md": "The bound of tests/lint/test_check.py is 500 ms.\n"}
            ),
            [],
        )
        problems = DL.duration_problems(
            {"CLAUDE.md": "Run `check.py` (about three minutes).\n"}
        )
        self.assertNotEqual(problems, [], "Run `check.py` (about three minutes).")

    def test_every_ruled_time_word_is_refused(self):
        """co-last-docs-lint-C1-2: the table is closed over the ruling's
        thirteen words, each one held by a case of its own (measured on the
        mark 75cde864 on 2026-12-04: dropping ``sec`` left the round's tests
        at 9 passed)."""
        for word in (
            "second", "seconds", "sec", "secs",
            "minute", "minutes", "min", "mins",
            "hour", "hours", "hr", "hrs", "ms",
        ):
            problems = DL.duration_problems({"CLAUDE.md": self.COMMAND.format(f"2 {word}")})
            self.assertNotEqual(problems, [], word)

    def test_the_spaced_hour_is_measured(self):
        """co-last-docs-lint-C1-2: the hour's ``h`` stands also spaced from its
        number (``1 h``), while a flag of the command (``-h``) is no
        duration."""
        for case in ("1 h", "about 2 h"):
            problems = DL.duration_problems({"CLAUDE.md": self.COMMAND.format(case)})
            self.assertNotEqual(problems, [], case)
        self.assertEqual(
            DL.duration_problems({"CLAUDE.md": "tools/check.py -h\n"}),
            [],
        )

    def test_every_number_word_before_minutes(self):
        words = tuple(DL._NUMBERS) + tuple(DL._ONES) + ("few", "several")
        for word in words:
            problems = DL.duration_problems({"CLAUDE.md": self.COMMAND.format(f"{word} minutes")})
            self.assertNotEqual(problems, [], word)

    def test_live_documents_state_no_duration(self):
        self.assertEqual(DL.duration_problems(_documents()), [])


class TestClaudeCommentColumn(unittest.TestCase):
    """docs-contrib-r3-C1-1: the ``#`` of every indented command line of
    CLAUDE.md's ``## Check your work`` stands in one column."""

    def test_the_command_comments_stand_in_one_column(self):
        text = (NEXT / "CLAUDE.md").read_text(encoding="utf-8")
        body = DL.section(text, "Check your work")
        columns = [
            line.index("#")
            for line in body.splitlines()
            if line.startswith("    ") and "#" in line
        ]
        self.assertGreaterEqual(len(columns), 2, columns)
        self.assertEqual(len(set(columns)), 1, columns)


if __name__ == "__main__":
    unittest.main()
