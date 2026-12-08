"""The round fix-toolchain-method-sentences (ORCH-674, with
co-final-product-13-C2-1 riding): the walker of
tests/lint/test_agents_support_files.py reads the git sentence's own
teaching span -- read from the sentence's one home and compared whole --
so the builders' method toolchain.md can carry the two sentences every
other committing method carries, with the builders' bullet, and the owed
list's row retired.

The constants are imported, never retyped: COMMAND_SENTENCE, GIT_SENTENCE
and their kin from tests/lint/test_method_command_spelling.py (the one
source), BULLET from tests/lint/test_builder_sentence.py. The method's
text is those constants' values, byte for byte.
"""

from __future__ import annotations

import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.lint.test_method_command_spelling import (
    COMMAND_SENTENCE,
    GIT_MARKER,
    GIT_SENTENCE,
    MARKER,
    configured_commands,
    owed_rows,
    spelling_violations,
)

NEXT = Path(__file__).resolve().parents[2]
METHODS = NEXT / "plugins" / "vsdd-factory" / "methods"
WALKER_FILE = NEXT / "tests" / "lint" / "test_agents_support_files.py"
BREAKS_TABLE = NEXT / "tests" / "lint" / "fix_toolchain_method_sentences_breaks.json"

#: The splice anchor of methods/toolchain.md, before and after: the two
#: sentences stand between 'naming the Bash sandbox and git's line.' and
#'Use paths as given.' -- as repo-setup.md carries them.
BEFORE_ANCHOR = "naming the Bash sandbox and git's line."
AFTER_ANCHOR = "Use paths as given."
SENTENCES = COMMAND_SENTENCE + " " + GIT_SENTENCE

#: The git sentence's teaching span: the sentence's one span whose
#: subcommand slot holds a placeholder, byte for byte as the home spells it.
TEACHING_SPAN = "`git -C <worktree> <verb> ...`"

#: co-final-product-289 (ORCH-1457): the three sentences the bare leg's
#: scout stop bought, byte for byte as the method carries them. Each has
#: a row of its own in the breaks table.
FIRST_TEST_SENTENCE = (
    "The first test shows only that the runner runs and reports: it imports"
    " the package and asserts no value a function returns; what the product"
    " must answer is the test-writer's, from a contract."
)
RED_GATE_SENTENCE = (
    "A failed gate over the story's own file is the story's to cure: the"
    " builder lists the files its branch made (the names its branch changed"
    " against its base, by the git reads the Inputs grant) and rewrites its"
    " own failing test; product source is never changed to fit a test."
)
REPORT_SENTENCE = (
    "The report lists every test the command ran before the gate is run."
)


def _method_text(name: str = "toolchain") -> str:
    return (METHODS / f"{name}.md").read_text(encoding="utf-8")


def _built_method_text() -> str:
    """The method as the round leaves it: the shipped text, with the two
    sentences spliced at the ruled anchor when the splice has not landed
    yet -- so the walker cases below read one text on the base and after."""
    text = _method_text()
    if SENTENCES not in text:
        assert BEFORE_ANCHOR + " " + AFTER_ANCHOR in text, "the splice anchor moved"
        text = text.replace(
            BEFORE_ANCHOR + " " + AFTER_ANCHOR,
            BEFORE_ANCHOR + " " + SENTENCES + " " + AFTER_ANCHOR,
            1,
        )
    return text


def _walker():
    import tests.lint.test_agents_support_files as walker

    return walker


_CI_SPAN_RE = re.compile(r"`git\s+[^`\n]+`")


def _alone(span: str) -> list:
    """What the walker's function names for one span, held by a step of
    ci.md's with its own git spans taken out (the landed tests' way)."""
    walker = _walker()
    ci = (METHODS / "ci.md").read_text(encoding="utf-8")
    clean = _CI_SPAN_RE.sub("`x`", ci)
    assert "## Steps\n" in clean
    text = clean.replace("## Steps\n", f"## Steps\n0. Play: {span}.\n", 1)
    return walker._git_family_problems({"ci": text})


#: Placeholders that are not the teaching span, and real calls outside the
#: granted families: every one is still named.
NAMED_FIXTURES = (
    "`git -C <worktree> <subcommand> ...`",
    "`git <verb> ...`",
    "`git --no-pager <verb> ...`",
    "`git -c core.abbrev=short <verb> ...`",
    "`git -C <worktree> <verb> origin HEAD`",
    "`git -C <worktree> <verb>`",
    "`git -C <worktree> <VERB> ...`",
    "`git -C <dir> <verb> ...`",
    "`git -C <worktree> <push> ...`",
    "`git -C <worktree> push origin HEAD`",
    "`git push origin HEAD`",
    "`git reset --hard`",
    "`git -C <worktree> <verb> ... && git push`",
    "`git -C <worktree> <verb> ... --force`",
    "`git -C <worktree>  <verb> ...`",
    "`git -C <worktree> <verb> ... `",
    "`git -C <worktree> <verb> …`",
)

#: The teaching span's neighbours the sentence itself spells: granted real
#: calls, passed over as on the base.
QUIET_FIXTURES = (
    "`git -C <worktree> log -1 --format=%H`",
    "`git -C <worktree> status --short`",
)


class TestWalkerTeachingSpan(unittest.TestCase):
    """The walker spares exactly the git sentence's teaching span."""

    def test_the_walker_names_nothing_over_the_method_as_left(self):
        walker = _walker()
        self.assertTrue(hasattr(walker, "_teaching_git_spans"), "no teaching reader")
        problems = walker._git_family_problems({"toolchain": _built_method_text()})
        self.assertEqual(problems, [], problems)

    def test_the_teaching_reading_is_what_spares_the_span(self):
        walker = _walker()
        self.assertTrue(hasattr(walker, "_teaching_git_spans"), "no teaching reader")
        text = _built_method_text()
        problems = walker._git_family_problems({"toolchain": text})
        self.assertEqual(problems, [], problems)
        with mock.patch.object(walker, "_teaching_git_spans", return_value=set()):
            stripped = walker._git_family_problems({"toolchain": text})
        self.assertTrue(
            any(TEACHING_SPAN in p for p in stripped),
            f"with the reading taken out the span is still not named: {stripped}",
        )

    def test_the_walker_does_not_type_the_span_as_a_literal(self):
        source = WALKER_FILE.read_text(encoding="utf-8")
        self.assertNotIn("`git -C <worktree> <verb>", source)

    def test_the_teaching_span_is_read_from_the_home(self):
        walker = _walker()
        home_path = getattr(walker, "SPELLING_HOME", None)
        self.assertIsNotNone(home_path, "the walker names no home for the sentence")
        source = Path(home_path).read_text(encoding="utf-8")
        self.assertIn("GIT_SENTENCE", source)
        spans = walker._teaching_git_spans()
        self.assertEqual(spans, {TEACHING_SPAN}, spans)
        with tempfile.TemporaryDirectory(prefix="ftms-home.") as tmp:
            scratch = Path(tmp) / "home.py"
            scratch.write_text(
                source.replace("<worktree>", "<root>"), encoding="utf-8"
            )
            with mock.patch.object(walker, "SPELLING_HOME", scratch):
                moved = walker._teaching_git_spans()
        self.assertEqual(moved, {"`git -C <root> <verb> ...`"}, moved)
        self.assertNotIn(TEACHING_SPAN, moved)

    def test_placeholders_that_are_not_the_teaching_span_are_still_named(self):
        for span in NAMED_FIXTURES:
            with self.subTest(span=span):
                problems = _alone(span)
                self.assertTrue(problems, f"the span went unnamed: {span}")

    def test_the_sentence_s_own_real_calls_stay_passed_over(self):
        for span in QUIET_FIXTURES:
            with self.subTest(span=span):
                self.assertEqual(_alone(span), [], span)

    def test_the_teaching_span_is_passed_over_alone(self):
        self.assertEqual(_alone(TEACHING_SPAN), [], TEACHING_SPAN)


class TestMethodCarriesTheWords(unittest.TestCase):
    """The method's words: both sentences once, the builders' bullet last."""

    def test_the_method_carries_each_sentence_once_and_the_bullet_last(self):
        from tests.lint.test_builder_sentence import BULLET, do_not_bullets

        text = _method_text()
        self.assertIn(MARKER, text, "the carrier clause moved: this test anchors on it")
        self.assertIn(GIT_MARKER, text)
        self.assertEqual(text.count(COMMAND_SENTENCE), 1, text)
        self.assertEqual(text.count(GIT_SENTENCE), 1, text)
        bullets = do_not_bullets(text)
        self.assertTrue(bullets, "## Do not holds no bullet")
        self.assertEqual(bullets[-1], BULLET, bullets)
        lines = text.splitlines()
        self.assertTrue(lines[lines.index(BULLET) - 1].startswith("- "), lines)

    def test_the_method_joins_the_builders_and_stays_in_budget(self):
        from tests.lint.test_builder_sentence import (
            builders,
            shipped_methods,
        )

        builders_found = builders(shipped_methods())
        self.assertIn("toolchain.md", builders_found, sorted(builders_found))

    def test_the_method_stays_within_sixty_lines(self):
        self.assertLessEqual(len(_method_text().splitlines()), 60)


class TestOwedList(unittest.TestCase):
    """The owed list: toolchain.md's row retired; each of the four sibling
    rows held by name, whichever of its two states stands."""

    FOUR = ("ci.md", "observability.md", "claude-md.md", "release-notes.md")

    def test_the_owed_list_holds_no_toolchain_row(self):
        rows = [row for row in owed_rows() if row["method"] == "toolchain.md"]
        self.assertFalse(rows, rows)

    def test_the_four_sibling_rows_hold_whichever_state_stands(self):
        """The form of the cfp13 pin, one named row at a time: while a row
        stands its holder is lint-close and the method carries neither
        sentence; with no row the method carries both sentences once and
        the builders' bullet as the last bullet of `## Do not`. No
        assertion walks the whole listing (ORCH-69): a row a later unit
        adds or retires is that unit's own."""
        from tests.lint.test_builder_sentence import BULLET, do_not_bullets

        rows = {row["method"]: row for row in owed_rows()}
        for name in self.FOUR:
            with self.subTest(row=name):
                text = _method_text(name.removesuffix(".md"))
                row = rows.get(name)
                if row is not None:
                    self.assertEqual(row["holder"], "lint-close", row)
                    self.assertTrue(row["why"], row)
                    self.assertNotIn(COMMAND_SENTENCE, text, name)
                    self.assertNotIn(GIT_SENTENCE, text, name)
                    continue
                self.assertEqual(text.count(COMMAND_SENTENCE), 1, name)
                self.assertEqual(text.count(GIT_SENTENCE), 1, name)
                bullets = do_not_bullets(text)
                self.assertTrue(bullets and bullets[-1] == BULLET, (name, bullets))
                lines = text.splitlines()
                self.assertTrue(
                    lines[lines.index(BULLET) - 1].startswith("- "), name
                )


class TestLintsPass(unittest.TestCase):
    """The spelling lint and the builders' lint hold the shipped files."""

    def test_the_spelling_lint_passes_on_the_shipped_files(self):
        shipped = {
            path.name: path.read_text(encoding="utf-8")
            for path in sorted(METHODS.glob("*.md"))
        }
        self.assertEqual(
            spelling_violations(shipped, owed_rows(), configured_commands()), []
        )

    def test_the_builders_lint_passes_on_the_shipped_files(self):
        from tests.lint.test_builder_sentence import (
            BULLET,
            builders,
            do_not_bullets,
            shipped_methods,
        )

        for name, text in builders(shipped_methods()).items():
            with self.subTest(method=name):
                self.assertEqual(text.count(BULLET), 1, name)
                bullets = do_not_bullets(text)
                self.assertEqual(bullets[-1], BULLET, name)


class TestTheScoutsThreeSentences(unittest.TestCase):
    """co-final-product-289 (ORCH-1457): the method's three sentences. The
    first test shows only that the runner runs and reports -- a first test
    that pins what the code answers today freezes an inherited defect into
    the suite, and a later bug fix then meets a base test that asserts the
    opposite; a red gate over the story's own file is the story's to cure
    (the retried builder writes its own failing test again; the product's
    source is never changed to fit a test); the report lists every test the
    command ran, before the gate is run. Each sentence stands where the
    method speaks of its thing: the first test at step 3, the report at
    step 4, the red gate in `## Finish` beside the failed-gate bullet."""

    def test_step_3_the_first_test_pins_no_return_value(self):
        step3 = next(
            line
            for line in _method_text().splitlines()
            if line.startswith("3. ")
        )
        self.assertIn("create a first test", step3)
        self.assertIn(FIRST_TEST_SENTENCE, step3)

    def test_step_4_the_report_lists_every_test_before_the_gate(self):
        step4 = next(
            line
            for line in _method_text().splitlines()
            if line.startswith("4. ")
        )
        self.assertIn("`commands.test_report`", step4)
        self.assertIn(REPORT_SENTENCE, step4)

    def test_finish_the_red_gate_over_the_story_s_own_file(self):
        finish = _method_text().split("## Finish", 1)[1].split("## Result", 1)[0]
        seen_failed_gate = False
        for line in finish.splitlines():
            if "passed: false" in line:
                seen_failed_gate = True
            if RED_GATE_SENTENCE in line:
                self.assertTrue(
                    seen_failed_gate,
                    "the red-gate sentence stands before the failed-gate bullet",
                )
        self.assertIn(RED_GATE_SENTENCE, finish)
        self.assertTrue(seen_failed_gate)

    def test_each_sentence_stands_exactly_once(self):
        text = _method_text()
        for sentence in (FIRST_TEST_SENTENCE, RED_GATE_SENTENCE, REPORT_SENTENCE):
            with self.subTest(sentence=sentence[:40]):
                self.assertEqual(text.count(sentence), 1)


class TestTheRoundBreaksTable(unittest.TestCase):
    """The table of breaks is data: each row's ``old`` stands exactly once
    in its file, so the breaks tool can apply it, and each row names its
    proof."""

    def test_each_old_stands_exactly_once(self):
        rows = json.loads(BREAKS_TABLE.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(rows), 8)
        for row in rows:
            text = (NEXT / row["file"].removeprefix("next/")).read_text(
                encoding="utf-8"
            )
            self.assertEqual(text.count(row["old"]), 1, row["id"])

    def test_each_row_names_a_proof(self):
        rows = json.loads(BREAKS_TABLE.read_text(encoding="utf-8"))
        for row in rows:
            self.assertTrue(row["tests"], row["id"])
            self.assertTrue(row["why"], row["id"])


if __name__ == "__main__":
    unittest.main()
