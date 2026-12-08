"""Late close-out round co-late-plugin-texts: the six entries as text guards.

Every test reads the shipped file under ``plugins/vsdd-factory`` and holds the
sentence the entry's WHAT IS LEFT puts there, so a break of one sentence is
loud alone (ORCH-130, ORCH-190, WR-skills-control-F1-1, co-methods-C1-2,
fix-trunk-smalls-C1-1, wf-verify-r3-C1-3). Two lints walk wider and each holds
ONE list of methods still owed a sentence by another unit's round: a listed
method gaining the sentence fails the row, so whoever writes it empties
the list. The ORCH-130 walk reads every method file of the plugin, not a
hand-kept tuple: a Finish that gains a closing command anywhere is met by it,
whether or not the method was named by an entry. The last test reads the
round's break table and holds that every entry's ``old`` text stands exactly
once in its file -- the same precondition tools/run_breaks.py applies a break
under. Another holds that every test of this module is named by a row's
``tests`` (the differential guard of co-late-plugin-texts-C2-1: a test added
without a row fails). Counts are not pinned anywhere: each walk names the rows
it means, and a measured count stands in a docstring, with its commit and date.
"""

from __future__ import annotations

import json
import unittest
from collections import namedtuple
from pathlib import Path

from tests.tree import tree_path

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"
BREAKS_TABLE = NEXT / "tests" / "unit" / "co_late_plugin_texts_breaks.json"

# ORCH-130: the two rider sentences of fix-ingest-verify, word for word as
# verification-assessment.md and tests/unit/test_ingest_verify_place.py hold
# them, in the Finish of every method that names a closing command.
CLOSING_VALIDATE = (
    "The output of `validate` is a check's, not a gate result: it does not go into `gates`, "
    "which holds a closing command's output and is `[]` when the task names none."
)
CLOSING_ONLY_WHEN = "`gate spec --only <part>` is run only when the task ends with that command."
CLOSING_OPENERS = (
    "The closing command here is `gate spec --only <part>`, with the part the task names.",
    "A fix pass closes with `gate spec --only <part>`, with the part the task names.",
)
# A method the walk found whose Finish carries neither rider, with the round
# that owes the sentences and -- when the round's break table has one -- the
# break row that fires on the gain: the holder empties the row and drops the
# break row alongside it.
Owed = namedtuple("Owed", "holder break_row")

# The methods still owed the two rider sentences, each held by a round in
# flight: it writes them, empties the list. Emptied on base b2e87baa by
# co-final-product-14 (ORCH-324: the last owed method, architecture.md, took
# both riders on 2026-12-06, and the row orch130-architecture-owed-gained
# left the table of breaks with it); a method owing the sentences again
# takes a row here.
CLOSING_OWED = {}

# ORCH-190: step 7 of the brief skill holds the sentence on a dispatch whose
# outcome the session does not know.
BRIEF_RESUME = (
    "A dispatch that did not return (the session was resumed, or the platform says the call's "
    "outcome is unknown) is not a report: say so to the person in one line, dispatch the "
    "product-owner once more with the `Guidance:` line `continue from the draft as it stands`, "
    "and never run `checkpoint brief` on a draft whose product-owner pass did not report."
)

# co-methods-C1-2: the Results name the repair step beside the implement step.
FIX_FINDINGS_REPAIR = "an implement-stage step and a repair instead carry `test_defects`"
TEST_FIXES_RESULT = "on a `test-defects` or `test-defects-r<n>` step, `{}`"
TEST_FIXES_STEP6 = "Answering a `test-defects` or `test-defects-r<n>` report:"

# fix-trunk-smalls-C1-1: the body-line cap of the research report, the same
# sentence research.md and market-intel.md hold, in the write step of the
# other three writer methods.
CAP_SENTENCE = "A body line of the report holds at most 1,000 characters: break a long paragraph into several lines."
CAP_METHODS = ("discovery", "risk-sweep", "retrospective")

# wf-verify-r3-C1-3: a reviewer whose Inputs name a range states
# `reviewed_sha` as review-system.md does.
REVIEWED_SHA_NEW = "`reviewed_sha` is the commit the task names as reviewed, copied; of a range, its second commit."
REVIEWED_SHA_OLD = "`reviewed_sha` is the second commit of the range in the task."
REVIEWER_METHODS_WITH_A_RANGE = (
    "review-specs",
    "review-stories",
    "review-story-diff",
    "review-wave",
    "review-system",
    "review-extraction",
    "review-diff",
    "ui-review",
    "security-review",
    "review-scenarios",
)
# The reviewer methods still owed the sentence, each held by the unit that
# owns the reviewers' files (its methods ride with tests/lint/
# test_agents_reviewers_files.py): it writes it, empties this list. Emptied
# on base b2e87baa by co-final-product-14 (co-late-plugin-texts-C1-2: the
# last owed method, review-story-diff.md, took review-system's sentence, and
# the row wfverify-review-story-diff-owed-gained was replaced in the table
# of breaks); a method owing the sentence again takes a row here.
REVIEWED_SHA_OWED = {}


def _method(name: str) -> str:
    return (PLUGIN / "methods" / f"{name}.md").read_text(encoding="utf-8")


def _skill(name: str) -> str:
    return (PLUGIN / "skills" / name / "SKILL.md").read_text(encoding="utf-8")


def _finish_section(text: str) -> str:
    """The `## Finish` section of a method file, to the next heading or the end."""
    at = text.find("## Finish")
    if at == -1:
        return ""
    end = text.find("\n## ", at + len("## Finish"))
    return text[at:] if end == -1 else text[at:end]


def _closing_methods_found() -> list[str]:
    """Every method of the plugin whose `## Finish` holds a closing-command opener."""
    found = []
    for path in sorted((PLUGIN / "methods").glob("*.md")):
        if any(opener in _finish_section(path.read_text(encoding="utf-8")) for opener in CLOSING_OPENERS):
            found.append(path.stem)
    return found


class TestFinishClosingCommandRiders(unittest.TestCase):
    """ORCH-130: every Finish with a closing command carries both riders.

    The walk reads every method file of the plugin and takes each whose
    `## Finish` holds one of CLOSING_OPENERS, so a closing command gained in
    any method is met here. Measured on this tree at base 7adbeb59 on
    2026-12-04: eighteen methods carry a closing command -- seventeen carry
    both riders, one is still owed (CLOSING_OWED), and
    verification-assessment is held by tests/unit/test_ingest_verify_place.py.
    """

    def _riders_hold(self, name: str):
        text = _method(name)
        self.assertTrue(
            any(opener in text for opener in CLOSING_OPENERS),
            f"{name}.md names no closing command",
        )
        first = text.find(CLOSING_VALIDATE)
        second = text.find(CLOSING_ONLY_WHEN)
        self.assertGreater(first, -1, f"{name}.md: the validate-is-no-gate sentence is missing")
        self.assertGreater(second, -1, f"{name}.md: the run-only-when sentence is missing")
        for opener in CLOSING_OPENERS:
            at = text.find(opener)
            if at != -1:
                self.assertGreater(first, at, f"{name}.md: the riders follow the closing command")
        self.assertGreater(second, first, f"{name}.md: the run-only-when sentence follows")

    def test_the_walk_reads_every_method(self):
        """Every Finish with a closing command carries both riders, none missed.

        A method found is either held here (both riders), excused by an owed
        row in CLOSING_OWED, or verification-assessment, which
        tests/unit/test_ingest_verify_place.py holds; anything else fails.
        """
        found = _closing_methods_found()
        self.assertIn("recover-contracts", found, "the walk must find recover-contracts")
        self.assertIn("conventions", found, "the walk must find conventions")
        for name in found:
            if name == "verification-assessment":
                continue  # test_ingest_verify_place.py holds this one
            if name in CLOSING_OWED:
                continue  # TestFinishClosingCommandOwed holds these
            with self.subTest(method=name):
                self._riders_hold(name)

    def test_architecture_carries_both_riders(self):
        """The last method that was owed (ORCH-324): named, so that its opener
        reworded is met here and the walk cannot lose it in silence."""
        self._riders_hold("architecture")

    def test_recover_contracts_carries_both_riders(self):
        self._riders_hold("recover-contracts")

    def test_domain_spec_carries_both_riders(self):
        self._riders_hold("domain-spec")

    def test_requirements_carries_both_riders(self):
        self._riders_hold("requirements")

    def test_intake_carries_both_riders(self):
        self._riders_hold("intake")

    def test_ux_spec_carries_both_riders(self):
        self._riders_hold("ux-spec")

    def test_holdout_scenarios_carries_both_riders(self):
        self._riders_hold("holdout-scenarios")

    def test_design_variants_carries_both_riders(self):
        self._riders_hold("design-variants")

    def test_design_system_carries_both_riders(self):
        self._riders_hold("design-system")

    def test_spec_delta_carries_both_riders(self):
        self._riders_hold("spec-delta")

    def test_conventions_carries_both_riders(self):
        self._riders_hold("conventions")

    def test_data_model_carries_both_riders(self):
        self._riders_hold("data-model")

    def test_decision_record_carries_both_riders(self):
        self._riders_hold("decision-record")

    def test_multi_repo_synthesis_carries_both_riders(self):
        self._riders_hold("multi-repo-synthesis")


class TestFinishClosingCommandOwed(unittest.TestCase):
    """ORCH-130: the methods still owed the riders, each with its holder.

    A listed method that has gained the sentences fails its row: the holder's
    round landed them, the list is to be emptied, and the break row that fired
    on the gain is to be dropped from the table with it.
    """

    def test_owed_methods_still_owe(self):
        for name, owed in CLOSING_OWED.items():
            with self.subTest(method=name, holder=owed.holder):
                text = _method(name)
                gained = CLOSING_VALIDATE in text and CLOSING_ONLY_WHEN in text
                message = f"{name}.md has gained the riders: empty its owed row ({owed.holder})"
                if owed.break_row:
                    message += f" and drop its break row ({owed.break_row}) from co_late_plugin_texts_breaks.json"
                self.assertFalse(gained, message)

    def test_owed_rows_name_methods_with_a_closing_command(self):
        """An owed row names a method whose Finish still names a closing command.

        When the method gains the riders the row above fails and the holder
        empties it; when the method loses the closing command, or its opener is
        reworded, this row holds the stale row to be fixed or dropped.
        """
        for name, owed in CLOSING_OWED.items():
            with self.subTest(method=name, holder=owed.holder):
                finish = _finish_section(_method(name))
                self.assertTrue(
                    any(opener in finish for opener in CLOSING_OPENERS),
                    f"{name}.md's Finish names no closing command: fix or drop its owed row ({owed.holder})",
                )


class TestBriefResumeSentence(unittest.TestCase):
    """ORCH-190: the brief skill's step 7 says what a cut-off dispatch means."""

    def test_step7_holds_the_resume_sentence(self):
        text = _skill("brief")
        self.assertIn(BRIEF_RESUME, text, "step 7 must hold the dispatch-did-not-return sentence")

    def test_the_skill_names_checkpoint_brief_once_more_only(self):
        """The resume line dispatches the product-owner again and closes on no
        draft whose pass did not report."""
        text = _skill("brief")
        self.assertIn("dispatch the product-owner once more", text)
        self.assertIn("never run `checkpoint brief` on a draft whose product-owner pass did not report", text)


class TestCoMethodsResults(unittest.TestCase):
    """co-methods-C1-2: the two Results name the repair beside the implement step."""

    def test_fix_findings_result_names_the_repair(self):
        text = _method("fix-findings")
        self.assertIn(FIX_FINDINGS_REPAIR, text)
        self.assertNotIn("an implement-stage step instead carries `test_defects`", text)

    def test_test_fixes_result_names_the_repair_step(self):
        text = _method("test-fixes")
        self.assertIn(TEST_FIXES_RESULT, text)
        self.assertNotIn("on a `test-defects` step, `{}`", text)

    def test_test_fixes_step6_names_the_repair_step(self):
        text = _method("test-fixes")
        self.assertIn(TEST_FIXES_STEP6, text)
        self.assertNotIn("Answering a `test-defects` report:", text)


class TestResearchReportBodyLineCap(unittest.TestCase):
    """fix-trunk-smalls-C1-1: every writer method's write step holds the cap."""

    #: The write-step anchor each method's own cap follows: the retrospective
    #: names its report with the release's day the task hands (ORCH-1245,
    #: fix-release-retro-day-C1-1), discovery and risk-sweep with the writer's
    #: own date.
    _ANCHORS = {
        "discovery": "A report of today's date and your slug is your earlier attempt: finish it.",
        "risk-sweep": "A report of today's date and your slug is your earlier attempt: finish it.",
        "retrospective": "A report of that day and your slug is your earlier attempt: finish it.",
    }

    def _cap_holds(self, name: str):
        text = _method(name)
        at = text.find(CAP_SENTENCE)
        self.assertGreater(at, -1, f"{name}.md: the write step must hold the body-line cap")
        anchor = text.find(self._ANCHORS[name])
        self.assertGreater(anchor, -1, f"{name}.md: the write-step anchor is missing")
        self.assertGreater(at, anchor, f"{name}.md: the cap follows the write step's anchor")
        self.assertIn("`<project dir>/.factory/research/<yyyy-mm-dd>-<slug>.md`", text)

    def test_discovery_write_step_holds_the_cap(self):
        self._cap_holds("discovery")

    def test_risk_sweep_write_step_holds_the_cap(self):
        self._cap_holds("risk-sweep")

    def test_retrospective_write_step_holds_the_cap(self):
        self._cap_holds("retrospective")


class TestReviewerReviewedSha(unittest.TestCase):
    """wf-verify-r3-C1-3: a reviewer whose Inputs name a range states
    `reviewed_sha` as the commit the task names, review-system's sentence."""

    def test_range_naming_reviewers_state_the_task_named_commit(self):
        for name in REVIEWER_METHODS_WITH_A_RANGE:
            if name in REVIEWED_SHA_OWED:
                continue  # still owed; the row below holds it
            with self.subTest(method=name):
                text = _method(name)
                self.assertIn("range", text, f"{name}.md: named as a range-naming reviewer")
                self.assertNotIn(REVIEWED_SHA_OLD, text, f"{name}.md: the old range-only sentence is back")
                self.assertIn(REVIEWED_SHA_NEW, text)

    def test_range_owed_methods_still_owe(self):
        for name, owed in REVIEWED_SHA_OWED.items():
            with self.subTest(method=name, holder=owed.holder):
                text = _method(name)
                message = f"{name}.md has gained the sentence: empty its owed row ({owed.holder})"
                if owed.break_row:
                    message += f" and drop its break row ({owed.break_row}) from co_late_plugin_texts_breaks.json"
                self.assertNotIn(REVIEWED_SHA_NEW, text, message)


class TestBreaksTable(unittest.TestCase):
    """Every break's ``old`` stands exactly once in its file, the precondition
    tools/run_breaks.py applies a break under."""

    def test_table_parses_and_walk_is_not_empty(self):
        rows = json.loads(BREAKS_TABLE.read_text(encoding="utf-8"))
        self.assertIsInstance(rows, list)
        self.assertGreater(len(rows), 0)
        ids = [row["id"] for row in rows]
        self.assertEqual(len(ids), len(set(ids)), "break ids are unique")

    def test_each_old_stands_exactly_once(self):
        rows = json.loads(BREAKS_TABLE.read_text(encoding="utf-8"))
        for row in rows:
            with self.subTest(id=row["id"]):
                for key in ("id", "file", "old", "new", "tests", "why"):
                    self.assertIn(key, row)
                path = tree_path(row["file"])
                text = path.read_text(encoding="utf-8")
                self.assertEqual(text.count(row["old"]), 1, f"{row['id']}: old must stand once")

    def test_every_test_of_this_file_has_a_break(self):
        """Every test of this module is named by a row's ``tests`` of the table.

        The differential guard of co-late-plugin-texts-C2-1: a test added
        without a row fails here, naming the node ids no row holds, so the
        class "a test and no row" stays closed without a hand-kept list. It
        asserts no count. Its own node id is excluded -- the row
        orch130-breaks-table-test-id-replaced holds this test by name.
        """
        prefix = "tests/unit/test_co_late_plugin_texts_methods.py"
        own = f"{prefix}::{type(self).__name__}::{self._testMethodName}"
        loader = unittest.TestLoader()
        ids = []
        for name, obj in sorted(globals().items()):
            if not (isinstance(obj, type) and issubclass(obj, unittest.TestCase)):
                continue
            if obj.__module__ != __name__:
                continue
            ids.extend(f"{prefix}::{name}::{test}" for test in loader.getTestCaseNames(obj))
        named = set()
        for row in json.loads(BREAKS_TABLE.read_text(encoding="utf-8")):
            named.update(row["tests"])
        missing = [node for node in ids if node not in named and node != own]
        self.assertFalse(
            missing,
            f"a test of this file that no row of co_late_plugin_texts_breaks.json names: {missing}",
        )


if __name__ == "__main__":
    unittest.main()
