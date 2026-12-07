"""The riders of fix-method-riders: the sentences the five findings put on the
landed test methods, held as text (no gate, no wall, no spec page changes).

Five real legs showed the same hole from five sides: the words a test-writer
or an implementer reads did not stop it from

- taking delivered behaviour and a delivered test out of the tree to make its
  red (ORCH-538: the step-3 stub clause and the delivered-on-base bullet),
- skipping a test whose tool the configured test command does not bring, so
  the story stopped one step later, after the code (ORCH-528: the stop line
  under the steps, kind `environment` at the tests step),
- building a facade story's product behaviour from the contracts alone
  because the stop stood as an Inputs clause only (ORCH-532: the stop moves
  into step 1 and Do not, kind `spec_gap`, nothing built),
- writing a red of a name and a behaviour no criterion and no interface gives,
  which the architecture forbids and eight reviews let ship (ORCH-637: the
  red-asserts bullet beside ORCH-538's), and
- reading the method's `ac<N>` sentence as a rule for the FILE's name, so the
  runner collected nothing and the repair was a plain mv (ORCH-668: the step
  says which thing carries the name, in all five test methods).

The second round of the unit (2026-12-05, ORCH-748 and ORCH-749) weighs the
delivered stop with the red gate that proves it: the writer whose every new
test passes on the base runs the closing command (`gate red`) once, its `no
red test` is the record, and the blocked result carries that output in
`gates`; the stop stands once in each method, in the gate's own words.

The reader this round read before writing (ORCH-668's premise check): the red
gate counts a criterion's tests by `ac<N>` in a TEST's name —
vsdd.gates.junit.criteria_of searches the JUnit testcase's name, and
rewrite/spec/commands/gate-red.md says "when its name contains `ac<N>`" —
never by the file's name. The premise stands.

Red on the base the round's tree stood on when it began (577d3369, the unit
as sealed, 2026-12-05): the sentence cases — the gate-run clause is not on
the methods yet, the delivered stop stands twice in failing-tests.md, and the
red bullet still carries the second wording — and
``TestTheBreaksTable``::``test_each_old_stands_exactly_once``, whose ``old``
texts are the round's new sentences. Passing on that same base:
``TestTheBreaksTable``::``test_each_row_names_a_proof`` and
``test_the_rows_target_this_files_cases``, which check only the table's own
shape. The table ``fix_method_riders_breaks.json`` beside this file is the
rounds' breaks: one row or more per finding per method, each a break the
matching case must notice.
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
METHODS = NEXT / "plugins" / "vsdd-factory" / "methods"
BREAKS = Path(__file__).resolve().parent / "fix_method_riders_breaks.json"

# --- ORCH-538: a stub adds; all green on the base is delivered behaviour ----
STUB_ADDS = (
    "A stub adds what is missing and never takes out or changes what the "
    "story's base holds (a symbol, an export, a test)."
)
DELIVERED_ON_BASE = (
    "A story whose new tests all pass on its base is delivered already: "
    "change no source and no existing test to make a test fail. Commit, run "
    "the closing command (`gate red`) once to its answer (a state `pending` "
    "is the same run); its `no red test` is the record: do not act on that "
    "failure and do not run the command a second time. Return `blocked`, "
    "kind `conflict`, and say which behaviour stands on the base (the "
    "function, the file, what the new tests assert); do not search the "
    "history for the story that delivered it and name no story from a "
    "guess; where the step took lines out of the base the gate's own "
    "removal line names the commit that wrote them and its story; `gates` "
    "holds that output."
)
# The stop's elements, each in its own words so that a break row can take it
# out alone (ORCH-748).
DELIVERED_CHANGES_NOTHING = "change no source and no existing test to make a test fail"
DELIVERED_GATE_RUN_ONCE = "Commit, run the closing command (`gate red`) once to its answer"
DELIVERED_SECOND_RUN_FORBIDDEN = "do not run the command a second time"
DELIVERED_GATES_HOLD_OUTPUT = "`gates` holds that output"
# ORCH-749: the stop stands once, in the gate's own words, and in no second
# wording beside it.
DELIVERED_ONCE = "is delivered already"
DELIVERED_OLD_TRIGGER = "the behaviour is delivered"
DELIVERED_OLD_PLURAL = "naming the stories that delivered it"
# ORCH-740, clause (4): the stop asks the writer which behaviour stands on
# the base, never for the name of the story that delivered it -- the writer
# cannot search the history for it (the walls refuse the reads, and four of
# four writers guessed wrong on a real leg) -- and the red gate's own line
# (gatelib._red, as fix-red-gate-packet-words landed it) says the same. No
# wording of the old clause may come back in either method.
NO_STORY_NAME = "naming the stor"

# --- ORCH-676: a probe file is a scratch file --------------------------------
# The bullet of its own, beside the builders' bullet (which the builder-
# sentence lint pins byte for byte in every committing method, so the clause
# does not enter it): a test file written only to try the runner is left no
# more in the story than any other scratch file. The test-writer of
# rehearse-x-green-2 committed `tests/test_zz_probe.py` into its story.
PROBE_FILE_CLAUSE = (
    "- Leave a file you wrote only to try the runner: remove it before the "
    "step's commit."
)

# --- ORCH-528: a tool the configured test command does not bring ------------
TOOL_SKIP_STOP = (
    "A test that needs a tool the configured test command does not bring is "
    "not written with a skip: return `blocked`, kind `environment`, naming "
    "the tool, at the tests step."
)

# --- ORCH-532: the facade stop in Steps and Do not, one home ----------------
FACADE_STOP = (
    "A story that names no external service, or gives no recording, is not a "
    "facade: return `blocked`, kind `spec_gap`"
)
FACADE_KIND_WRONG = (
    "the story's kind is wrong (a story of the product's own behaviour is "
    "feature, fix or port), and nothing was built"
)
CONTRACTS_ALONE = "- Build behaviour from the contracts alone."
INPUTS_POINTER = "(none given: `blocked`, kind `spec_gap`, as step 1 says)"

# --- ORCH-637: what a red may assert ----------------------------------------
RED_ASSERTS = (
    "A red test asserts what a criterion of the story and the contract it "
    "cites state, on the public names that `supplements/interfaces.md` under "
    "the product directory and the architecture's decision records give"
)
RED_BEYOND = (
    "a name, a path or a behaviour beyond them is not written to get a red"
)
RED_BULLET_END = RED_BEYOND + "."

# --- ORCH-668: the test and the file are named apart ------------------------
TEST_NOT_FILE = "the function or case, not the file"
FILE_NAMED_AS = "FILE is named as the existing test files"
RUNNER_COLLECTS = "the way the runner collects"
AC_NAME = "`ac<N>`"
# The naming clause, inside the numbered step line that holds `ac<N>`, in
# each method's own form: the TEST (each or the) is what carries `ac<N>`,
# never the FILE.
TEST_IS_NAMED_WITH_AC = re.compile(
    "(?:each |the )" + re.escape(f"TEST ({TEST_NOT_FILE}) is named with {AC_NAME}")
)
# The misreading ORCH-668 is about: the `ac<N>` naming hung on a FILE. The
# unit's sealed lint (577d3369) held this scan over every line; the second
# round took it out for the count, and a FILE that shares the one `ac<N>`
# with the TEST clause then passed (fix-method-riders-r2-C1-2). It stands
# again BESIDE the count: what the sealed lint refused is refused.
AC_ON_A_FILE = re.compile("FILE\\b.*?is named with " + re.escape(AC_NAME))
# The four spellings the second confirmation measured (the sealed lint
# refused each, the count alone passed each): a FILE put before the TEST
# clause of the naming step line, so that the one `ac<N>` names both. The
# fifth (co-final-product-131-C1-1) leaves the naming sentence of
# NAMING_CLAUSE whole and puts an upper-case FILE before it on the naming
# step line, before the clause: only AC_ON_A_FILE refuses it, so the row of
# the table that takes the scan out is heard by this case through it.
_EACH_TEST = "; each TEST (the function or case, not the file) is named with"
_THE_TEST = "; the TEST (the function or case, not the file) is named with"
FILE_SHARES_THE_TESTS_AC = (
    ("failing-tests.md", _EACH_TEST,
     "; each FILE and each TEST (the function or case, not the file) is named with"),
    ("failing-tests.md", _EACH_TEST,
     "; each FILE, like each TEST (the function or case, not the file) is named with"),
    ("regression-test.md", _THE_TEST,
     "; the FILE and the TEST (the function or case, not the file) is named with"),
    ("ui-tests.md", _EACH_TEST,
     "; each FILE and each TEST (the function or case, not the file) is named with"),
    ("failing-tests.md", "in files matching `paths.tests`; each TEST",
     "in each FILE matching `paths.tests`; each TEST"),
)
# The naming clause of each of the five methods, held by its exact sentence
# (fix-method-riders-r2-T1): from the `; ` before TEST through `the way the
# runner collects` and its `;` or `.`, each string read from the method on
# the round's base (2026-12-06). The two spellings the finding measures --
# (5) a FILE hung on the `ac<N>` naming by `as is`, with no second `ac<N>`
# and no `FILE ... is named with \`ac<N>\`` for the scan, and (6) a
# lower-case file put before the TEST clause, which a case-less scan cannot
# hold without matching the right sentence's own `(the function or case,
# not the file) is named with \`ac<N>\`` -- both pass the parts above and
# the scan, and fail only this sentence.
NAMING_CLAUSE = {
    "failing-tests.md":
        "; each TEST (the function or case, not the file) is named with `ac<N>` "
        "followed by a non-digit, and each FILE is named as the existing test "
        "files under `paths.tests` are named, the way the runner collects;",
    "regression-test.md":
        "; the TEST (the function or case, not the file) is named with `ac<N>` for "
        "the criterion it carries, and the FILE is named as the existing test "
        "files under `paths.tests` are named, the way the runner collects.",
    "equivalence-tests.md":
        "; the TEST (the function or case, not the file) is named with `ac<N>` "
        "followed by a non-digit, and the FILE is named as the existing test "
        "files under `paths.tests` are named, the way the runner collects.",
    "e2e-tests.md":
        "; each TEST (the function or case, not the file) is named with `ac<N>` "
        "then a non-digit, and each FILE is named as the existing test files the "
        "tests glob holds are named, the way the runner collects;",
    "ui-tests.md":
        "; each TEST (the function or case, not the file) is named with `ac<N>` "
        "then a non-digit, and each FILE is named as the existing test files the "
        "tests glob holds are named, the way the runner collects;",
}


def method(name: str) -> str:
    return (METHODS / name).read_text(encoding="utf-8")


class TestOrch538StubAddsAndDeliveryIsReported(unittest.TestCase):
    """The stub clause in each method's steps and the delivered-on-base
    bullet in each Do not, once and in no second wording."""

    def test_failing_tests_stub_clause(self):
        text = method("failing-tests.md")
        self.assertIn(STUB_ADDS, text)
        self.assertIn("Existing behaviour does not change.", text)

    def test_failing_tests_delivered_on_base(self):
        text = method("failing-tests.md")
        self.assertIn(DELIVERED_ON_BASE, text)
        self.assertIn("- Implement behaviour.", text)  # the head stands whole
        self.assertEqual(text.count(DELIVERED_ONCE), 1, "the stop stands once")
        self.assertNotIn(DELIVERED_OLD_TRIGGER, text, "no second wording")
        self.assertNotIn(DELIVERED_OLD_PLURAL, text, "no second wording")
        self.assertNotIn(NO_STORY_NAME, text, "no story's name asked (ORCH-740)")

    def test_regression_test_stub_clause(self):
        self.assertIn(STUB_ADDS, method("regression-test.md"))

    def test_regression_test_delivered_on_base(self):
        text = method("regression-test.md")
        self.assertIn(DELIVERED_ON_BASE, text)
        self.assertEqual(text.count(DELIVERED_ONCE), 1, "the stop stands once")
        self.assertNotIn(DELIVERED_OLD_TRIGGER, text, "no second wording")
        self.assertNotIn(DELIVERED_OLD_PLURAL, text, "no second wording")
        self.assertNotIn(NO_STORY_NAME, text, "no story's name asked (ORCH-740)")

    def test_failing_tests_delivered_stop_carries_the_gate_record(self):
        text = method("failing-tests.md")
        self.assertIn(DELIVERED_GATE_RUN_ONCE, text)
        self.assertIn(DELIVERED_SECOND_RUN_FORBIDDEN, text)
        self.assertIn(DELIVERED_GATES_HOLD_OUTPUT, text)
        self.assertIn(DELIVERED_CHANGES_NOTHING, text)

    def test_regression_test_delivered_stop_carries_the_gate_record(self):
        text = method("regression-test.md")
        self.assertIn(DELIVERED_GATE_RUN_ONCE, text)
        self.assertIn(DELIVERED_SECOND_RUN_FORBIDDEN, text)
        self.assertIn(DELIVERED_GATES_HOLD_OUTPUT, text)
        self.assertIn(DELIVERED_CHANGES_NOTHING, text)


class TestOrch528ToolGapStopsAtTheTestsStep(unittest.TestCase):
    """A test that needs a tool the configured test command does not bring is
    a stop of kind `environment` at the tests step, never a skip."""

    def test_failing_tests_tool_skip(self):
        self.assertIn(TOOL_SKIP_STOP, method("failing-tests.md"))

    def test_regression_test_tool_skip(self):
        self.assertIn(TOOL_SKIP_STOP, method("regression-test.md"))


class TestOrch532FacadeStopInStepsAndDoNot(unittest.TestCase):
    """The stop lives in step 1 and the Do not of service-clone.md, in the
    method's own form; the Inputs clause follows, and is not the one home."""

    def test_the_facade_stop_is_in_steps_and_do_not(self):
        text = method("service-clone.md")
        self.assertIn(FACADE_STOP, text)
        self.assertEqual(text.count(FACADE_STOP), 1, "one home for the sentence")
        self.assertIn(FACADE_KIND_WRONG, text)
        self.assertIn(CONTRACTS_ALONE, text)
        self.assertIn(INPUTS_POINTER, text)
        self.assertNotIn("(none given: `blocked`, kind `environment`)", text)


class TestOrch637ARedAssertsTheCriterionOnThePublicNames(unittest.TestCase):
    """A red test asserts what the criterion and its contract state, on the
    public names the design gives; nothing beyond them, to get a red. The
    bullet's line ends at that bound, at no delivered stop."""

    def test_a_red_asserts_the_criterion_on_the_public_names(self):
        text = method("failing-tests.md")
        self.assertIn(RED_ASSERTS, text)
        lines = [ln for ln in text.splitlines() if ln.startswith("- A red test asserts")]
        self.assertEqual(len(lines), 1, "the red-asserts bullet stands once")
        self.assertTrue(lines[0].endswith(RED_BULLET_END), "no second sentence: "
                        "the delivered stop stands in its own bullet")


class TestOrch676AProbeTestFileIsRemovedBeforeTheCommit(unittest.TestCase):
    """The Do not of the test method carries the probe bullet: a file written
    only to try the runner is removed before the step's commit, and the
    Finish's `Commit everything` makes it no part of the story."""

    def test_the_probe_bullet_stands_above_the_builders_bullet(self):
        text = method("failing-tests.md")
        self.assertIn(PROBE_FILE_CLAUSE, text)
        # The probe bullet stands beside the builders' bullet, not in its
        # place: that bullet is pinned byte for byte as the last of the list
        # by tests/lint/test_builder_sentence.py, and it still stands last.
        builders_bullet = (
            "- Make a folder with `mkdir`, check something with an "
            "interpreter one-liner (`python -c`, `node -e`), or leave a "
            "scratch file in the worktree"
        )
        self.assertLess(text.index(PROBE_FILE_CLAUSE),
                        text.index(builders_bullet),
                        "the probe bullet stands above the builders' bullet")


class TestOrch668TheTestAndTheFileAreNamedApart(unittest.TestCase):
    """In each of the five test methods the one numbered step line that holds
    ``ac<N>`` names the test and the file apart inside that line: TEST (the
    function or case, not the file) is named with ``ac<N>``, and FILE is
    named as the existing test files are, the way the runner collects; and
    ``ac<N>`` stands once in the method — one mention, in the TEST clause of
    that line — so any second mention, in any wording, numbered or not, on
    the naming line or beside it, is a break; and on no line of the method
    is the ``ac<N>`` naming hung on a FILE (the sealed lint's scan, held
    beside the count), so a FILE that shares the one ``ac<N>`` with the TEST
    clause is a break too."""

    def _naming_line(self, name, text=None):
        text = method(name) if text is None else text
        lines = [
            ln
            for ln in text.splitlines()
            if re.match(r"\d+\. ", ln) and AC_NAME in ln
        ]
        self.assertEqual(
            len(lines), 1, f"{name}: one numbered step line carries `ac<N>`"
        )
        return lines[0]

    def _check_test_and_file_named_apart(self, name, text=None):
        text = method(name) if text is None else text
        line = self._naming_line(name, text)
        self.assertRegex(line, TEST_IS_NAMED_WITH_AC)
        self.assertIn(FILE_NAMED_AS, line)
        self.assertIn(RUNNER_COLLECTS, line)
        self.assertIn(NAMING_CLAUSE[name], line)
        holders = [ln for ln in text.splitlines() if AC_NAME in ln]
        self.assertEqual(
            holders,
            [line],
            f"{name}: the naming step line is the one line that holds `ac<N>`",
        )
        self.assertEqual(
            text.count(AC_NAME),
            1,
            f"{name}: `ac<N>` stands once, in the TEST clause",
        )
        for ln in text.splitlines():
            self.assertIsNone(
                AC_ON_A_FILE.search(ln),
                f"{name}: the `ac<N>` naming hung on a FILE: {ln}",
            )

    def test_a_file_that_shares_the_tests_ac_is_refused(self):
        for name, old, new in FILE_SHARES_THE_TESTS_AC:
            with self.subTest(method=name, spelling=new):
                text = method(name)
                self.assertEqual(text.count(old), 1, f"{name}: the TEST clause stands once")
                with self.assertRaises(AssertionError):
                    self._check_test_and_file_named_apart(name, text.replace(old, new))

    def test_failing_tests(self):
        self._check_test_and_file_named_apart("failing-tests.md")

    def test_regression_test(self):
        self._check_test_and_file_named_apart("regression-test.md")

    def test_equivalence_tests(self):
        self._check_test_and_file_named_apart("equivalence-tests.md")

    def test_e2e_tests(self):
        self._check_test_and_file_named_apart("e2e-tests.md")

    def test_ui_tests(self):
        self._check_test_and_file_named_apart("ui-tests.md")
        # The coverage list stands before the naming clause in the step line,
        # so nothing reads the coverage list as hanging on the runner's
        # collecting.
        line = self._naming_line("ui-tests.md")
        coverage = line.find("each state the criterion or its screen names")
        naming = line.find("each TEST (the function or case, not the file)")
        self.assertGreaterEqual(coverage, 0, "the coverage list is on the line")
        self.assertGreaterEqual(naming, 0, "the naming clause is on the line")
        self.assertLess(
            coverage, naming, "the coverage list comes before the naming clause"
        )


# Every row id the table holds as the second round leaves it: the thirteen of
# the first round, the ten the second adds and the two of its report's
# repair; the close-out round of 2026-12-06 adds the four at the end (the two
# spellings of fix-method-riders-r2-T1, ORCH-740's clause and ORCH-676's).
# A row dropped, renamed or rewritten out of this set is a guard
# lost, and this case turns red.
EXPECTED_IDS = frozenset(
    {
        "fmr-668-failing-tests-file-name-back",
        "fmr-668-regression-test-file-name-back",
        "fmr-668-equivalence-tests-file-name-back",
        "fmr-668-e2e-tests-file-name-back",
        "fmr-668-ui-tests-file-name-back",
        "fmr-668-failing-tests-test-and-file-swapped",
        "fmr-668-e2e-tests-naming-clause-moved",
        "fmr-538-failing-tests-stub-clause-gone",
        "fmr-538-regression-delivered-bullet-gone",
        "fmr-528-failing-tests-tool-skip-gone",
        "fmr-528-regression-tool-skip-gone",
        "fmr-532-facade-stop-gone",
        "fmr-637-red-bound-gone",
        "fmr2-748-failing-tests-gate-run-gone",
        "fmr2-748-regression-gate-run-gone",
        "fmr2-748-failing-tests-second-run-allowed",
        "fmr2-748-regression-gates-output-gone",
        "fmr2-538-failing-tests-delivered-bullet-gone",
        "fmr2-749-failing-tests-second-wording-back",
        "fmr2-c12-failing-tests-file-form-as-an-unnumbered-line",
        "fmr2-c12-ui-tests-file-form-in-do-not",
        "fmr2-c12-second-ac-clause-in-the-naming-line",
        "fmr2-c12-file-before-the-test-clause",
        "fmr2-c12-the-scan-for-a-file-taken-out",
        "fmr2-c21-a-row-of-the-table-renamed",
        "cor131-t1-failing-tests-as-is-each-file",
        "cor131-t1-e2e-tests-lower-case-file-first",
        "cor131-740-naming-the-story-back",
        "cor131-676-probe-clause-gone",
    }
)


class TestTheBreaksTable(unittest.TestCase):
    """The table of breaks is data: each row's ``old`` stands exactly once in
    its file, so the breaks tool can apply it, and each row names its proof."""

    def test_each_old_stands_exactly_once(self):
        rows = json.loads(BREAKS.read_text(encoding="utf-8"))
        # Every row id the table holds as the round leaves it must still
        # stand: a row dropped or renamed is a guard lost unheard of. The
        # set is held, not a count, for a later unit may grow the table,
        # never shrink it. Measured 25 after the repair of
        # fix-method-riders-r2-C1-2 (2026-12-06).
        self.assertLessEqual(
            EXPECTED_IDS,
            {row["id"] for row in rows},
            "a row of the table dropped or renamed: a guard lost unheard of",
        )
        for row in rows:
            self.assertTrue(row["file"].startswith("next/"), row["id"])
            text = (NEXT / row["file"].removeprefix("next/")).read_text(encoding="utf-8")
            self.assertEqual(text.count(row["old"]), 1, row["id"])

    def test_each_row_names_a_proof(self):
        rows = json.loads(BREAKS.read_text(encoding="utf-8"))
        for row in rows:
            self.assertTrue(row["tests"], row["id"])
            self.assertTrue(row["why"], row["id"])

    def test_the_rows_target_this_files_cases(self):
        rows = json.loads(BREAKS.read_text(encoding="utf-8"))
        for row in rows:
            for test in row["tests"]:
                self.assertTrue(test.startswith("tests/lint/test_fix_method_riders.py"),
                                row["id"])


if __name__ == "__main__":
    unittest.main()
