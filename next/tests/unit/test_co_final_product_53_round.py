"""Close-out round co-final-product-53: the architecture method names the two guidance files.

fix-method-paths-C1-2: the synthesize stage's architecture step is the one step
that writes the ingest's guidance files, but steps 7 and 8 of its method named
neither file: step 7 said only ``also the guidance files``, and step 8's
skeleton list and its placement sentence cited neither ``conventions.md`` nor
``review-rules.md`` nor their skeletons ``templates/project-conventions.md``
and ``templates/review-rules.md``. The ingest task asks the architect for
``conventions, review rules`` (workflows/ingest.js) and
rewrite/spec/workflows/ingest.md names both files among the step's products,
while ``vsdd path`` answers a non-identifier name with ``as its method says`` --
and the method said nothing. Twelve brownfield rehearsals whose architecture
step finished: both files in two, one of the two in four, neither in six; the
downstream readers take an absent review-rules.md as ``none``.

ORCH-820 (the orchestrating session's ruling of 05:33 on 2026-12-06): the step
that writes from the skeletons carries the clause ORCH-753 gave
methods/research.md, with the noun as this method speaks of what it writes
(``the file``).

Measured on the base 09d01ebe (2026-12-06): methods/architecture.md, 38 lines
and 11177 bytes before the fix; 38 lines and 11561 bytes after it. Every test
here names the sentence it holds and asserts no count of a registry or a table
(ORCH-69); the one inequality is the method file's own standing 150-line
budget.
"""

from __future__ import annotations

import unittest
from pathlib import Path

from tests.tree import tree_path

ARCHITECTURE = "next/plugins/vsdd-factory/methods/architecture.md"

# fix-method-paths-C1-2, step 7: the recovered scope names both guidance
# files, their kinds and their writer, where it said only ``also the
# guidance files``.
STEP7_GUIDANCE_FILES = (
    "On a recovered scope: also `conventions.md` (`project-conventions`) and "
    "`review-rules.md` (`review-rules`) under the architecture directory, as "
    "methods/conventions.md writes them, and every claim cites the analysis "
    "that grounds it."
)
# The vague clause the fix replaces, word for word as the base had it.
STEP7_VAGUE_FORM = "On a recovered scope: also the guidance files, and every claim cites the analysis that grounds it."

# fix-method-paths-C1-2, step 8: the skeleton list gains the two guidance
# skeletons, after the six the steps write one kind a step.
STEP8_GUIDANCE_SKELETONS = (
    "`templates/toolchain.toml`, `templates/project-conventions.md`, "
    "`templates/review-rules.md` — in the `templates` folder"
)

# fix-method-paths-C1-2, step 8: the placement sentence names both files
# beside the four it named, so the derivation that owes identifier-less kinds
# their file in the sentence owes them too (the lint
# tests/lint/test_fix_method_paths_sentences.py::
# test_every_method_places_a_kind_without_an_identifier_by_its_sentence).
STEP8_PLACEMENT_WITH_GUIDANCE = (
    "The overview, the module map, the dependency list, the toolchain file, the "
    "conventions and the review rules have no identifier: `overview.md`, "
    "`modules.toml`, `dependencies.toml`, `toolchain.toml`, `conventions.md` and "
    "`review-rules.md` go under the architecture directory the task gives, "
    "`vsdd path` is not asked for them and no identifier is made for them"
)

# ORCH-820: the clause ORCH-753 gave methods/research.md, with ``the file``
# for ``the report``, in the step that writes from the skeletons.
STEP8_HTML_COMMENT_CLAUSE = (
    "every line the skeleton carries as an HTML comment is a place to fill, "
    "and the file replaces each and keeps none"
)

LINE_BUDGET = 150


def method_text() -> str:
    return Path(tree_path(ARCHITECTURE)).read_text(encoding="utf-8")


class TestArchitectureMethodNamesTheGuidanceFiles(unittest.TestCase):
    """fix-method-paths-C1-2: steps 7 and 8 of the architecture method."""

    def test_step7_names_the_two_guidance_files(self):
        text = method_text()
        self.assertIn(
            STEP7_GUIDANCE_FILES, text,
            "step 7 must name conventions.md and review-rules.md, their kinds and "
            "methods/conventions.md, on a recovered scope")
        self.assertNotIn(
            STEP7_VAGUE_FORM, text,
            "the vague clause `also the guidance files` is back in step 7")

    def test_step8_cites_both_guidance_skeletons(self):
        text = method_text()
        self.assertIn(
            STEP8_GUIDANCE_SKELETONS, text,
            "step 8's skeleton list must cite templates/project-conventions.md and "
            "templates/review-rules.md beside the six skeletons of the earlier steps")

    def test_step8_placement_sentence_names_both_files(self):
        text = method_text()
        self.assertIn(
            STEP8_PLACEMENT_WITH_GUIDANCE, text,
            "step 8's placement sentence must name conventions.md and "
            "review-rules.md beside the four identifier-less files it named")

    def test_step8_skeleton_write_carries_the_html_comment_clause(self):
        text = method_text()
        self.assertIn(
            STEP8_HTML_COMMENT_CLAUSE, text,
            "the step that writes from the skeletons must carry the ORCH-753 "
            "clause: every HTML-comment line of a skeleton is a place to fill")

    def test_the_method_keeps_its_line_budget(self):
        lines = method_text().splitlines()
        self.assertLessEqual(
            len(lines), LINE_BUDGET,
            "methods/architecture.md went past its 150-line budget "
            f"({len(lines)} lines)")


if __name__ == "__main__":
    unittest.main()
