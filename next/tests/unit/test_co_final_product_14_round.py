"""Close-out round co-final-product-14: the entries as text and answer guards.

ORCH-466: step 1 of the architecture method sends the recommended topology
into the BODY of ``overview.md`` and holds the overview's frontmatter to
``title`` alone -- the former wording read as a frontmatter key, and a real
leg's first Write of the overview was refused for it
(rehearse-r-brown-bare-1, ``artifacts/frontmatter_invalid``).

ORCH-601: (1) the grounding check's reason names the line where a quote
stands outside the cited window -- a reviewer that cited the diff patch's
own line numbers was refused with a reason untrue to its reader, who had
copied the quote from the file -- while the finding stays ungrounded either
way; (2) the four review methods whose task hands a diff patch
(review-story-diff, review-diff, review-system, review-wave) close with the
line that says whose lines are meant: the file's own, never the patch's.

Every test names the sentence it holds and asserts no count (ORCH-69).
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tests.tree import tree_path
from vsdd.grounding import ground

# ORCH-466: the step-1 clause as co-final-product-14 wrote it, and the
# frontmatter-key form it replaces, word for word.
STEP1_TOPOLOGY_IN_BODY = (
    "the topology recommended — written in the body of overview.md, a line under a heading of its own, "
    "and returned as the one string `topology: single` or `topology: split` in `data.recommended`; "
    "the frontmatter holds `title` alone."
)
STEP1_FRONTMATTER_KEY_FORM = "the topology recommended — one string, `topology: single` or `topology: split`."

# ORCH-601 (2): the closing line of the four review methods whose task hands
# a diff patch, and the patch-ambiguous form it replaces. The reviewers
# handed no patch (review-specs, review-stories, review-extraction,
# review-scenarios, ui-review) keep the older line. Security-review is handed
# the diff patch too (methods/security-review.md, Inputs: 'the diff patch and
# the commit range'; the story workflow's 'Review the diff patch ${patch}'
# task) and is left off this round's lines by ruling (4), not handed none: it
# is owed the line by A6a (co-final-product-14-C1-4).
FILE_OWN_LINES = "a location with the file's own line numbers (never the patch's) and a quote copied from the file"
PATCH_LINES = "a location with lines and a quote copied from the file"
DIFF_PATCH_METHODS = ("review-story-diff", "review-diff", "review-system", "review-wave")

_DIFF_PATCH_FILES = {
    name: tree_path(f"next/plugins/vsdd-factory/methods/{name}.md") for name in DIFF_PATCH_METHODS
}


class TestArchitectureOverviewTopology(unittest.TestCase):
    """ORCH-466: step 1 says the topology goes in the body, title alone."""

    def test_step1_sends_the_topology_into_the_body(self):
        text = Path(tree_path("next/plugins/vsdd-factory/methods/architecture.md")).read_text(encoding="utf-8")
        self.assertIn(STEP1_TOPOLOGY_IN_BODY, text, "step 1 must hold the topology-in-the-body clause")
        self.assertNotIn(STEP1_FRONTMATTER_KEY_FORM, text, "the frontmatter-key form of step 1 is back")


class TestDiffPatchReviewerLocationLines(unittest.TestCase):
    """ORCH-601 (2): the four diff-patch methods say whose lines are meant."""

    def test_diff_patch_methods_say_whose_lines(self):
        for name, path in _DIFF_PATCH_FILES.items():
            with self.subTest(method=name):
                text = Path(path).read_text(encoding="utf-8")
                self.assertIn(FILE_OWN_LINES, text, f"{name}.md: the file's-own-lines closing line is missing")
                self.assertNotIn(PATCH_LINES, text, f"{name}.md: the patch-ambiguous closing line is back")


def _ci_yml_tree() -> tuple[Path, Path]:
    """A reviewed tree whose ``ci.yml`` holds its jobs at lines 14-22, the
    leg's file shaped after the one measured (rehearse-x-brown-bare-1)."""
    base = Path(tempfile.mkdtemp(prefix="co-final-product-14-grounding."))
    tree = base / "tree"
    f = tree / ".github" / "workflows" / "ci.yml"
    f.parent.mkdir(parents=True)
    lines = ["# filler %d" % i for i in range(1, 40)]
    lines[13] = "jobs:"  # file line 14
    lines[14] = "  build:"  # file line 15
    lines[21] = "  - run: make"  # file line 22
    f.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return tree, base


class TestGroundingReasonNamesTheQuoteLine(unittest.TestCase):
    """ORCH-601 (1): the reason names the line, the answer stays ungrounded.

    A patch-shifted citation (a new file's patch carries six header lines)
    made the check refuse ``quote not found in <path>`` although the quote
    stood in the cited file: measured on base b2e87baa on 2026-12-06 with
    the leg's own numbers before the change. The finding is ungrounded
    before and after: only the reason's words change.
    """

    def test_quote_found_outside_the_window_names_its_line(self):
        tree, base = _ci_yml_tree()
        try:
            # The leg's first finding: text at file line 22, cited lines 28-34.
            finding = {"category": "code", "location": {
                "path": ".github/workflows/ci.yml", "line_start": 28, "line_end": 34, "quote": "- run: make",
            }}
            self.assertEqual(
                ground(finding, tree=tree, project_root=tree),
                "the quote stands at line 22 of .github/workflows/ci.yml, not at the lines cited",
            )
            # The leg's second finding: text at file line 14, cited line 20.
            finding = {"category": "code", "location": {
                "path": ".github/workflows/ci.yml", "line_start": 20, "line_end": 20, "quote": "jobs:",
            }}
            self.assertEqual(
                ground(finding, tree=tree, project_root=tree),
                "the quote stands at line 14 of .github/workflows/ci.yml, not at the lines cited",
            )
        finally:
            _rm(base)

    def test_right_lines_still_ground_and_absent_keeps_the_plain_reason(self):
        tree, base = _ci_yml_tree()
        try:
            # The file's own lines: grounded, as before the change.
            finding = {"category": "code", "location": {
                "path": ".github/workflows/ci.yml", "line_start": 22, "line_end": 22, "quote": "- run: make",
            }}
            self.assertEqual(ground(finding, tree=tree, project_root=tree), "")
            # A quote that stands nowhere keeps the plain reason.
            finding = {"category": "code", "location": {
                "path": ".github/workflows/ci.yml", "line_start": 1, "line_end": 2, "quote": "no such text anywhere",
            }}
            self.assertEqual(
                ground(finding, tree=tree, project_root=tree),
                "quote not found in .github/workflows/ci.yml",
            )
        finally:
            _rm(base)


def _form_feed_tree() -> tuple[Path, Path]:
    """A reviewed tree whose ``ff.c`` carries nine lone form-feed lines
    among its first 29 (the check-found shape: every third line is one), so
    the quote's line by ``str.splitlines`` -- the window's own count --
    differs from its line by ``split("\\n")``."""
    base = Path(tempfile.mkdtemp(prefix="co-final-product-14-folded."))
    tree = base / "tree"
    f = tree / "ff.c"
    f.parent.mkdir(parents=True)
    lines = []
    for i in range(1, 30):
        lines.append("line %d" % i)
        if i % 3 == 0:
            lines.append("\x0c")  # a lone form feed, a line of its own
    lines.append("the quoted words stand here")
    f.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return tree, base


class TestFoldedLinesUseTheWindowsSplit(unittest.TestCase):
    """co-final-product-14-C1-1: the fold's line table counts lines the way
    the window does.

    ``_ground`` lays its window out with ``str.splitlines``, which breaks a
    line also at \\x0b, \\x0c, \\x1c-\\x1e, \\x85, \\u2028 and \\u2029;
    ``_folded_with_lines`` counted them with ``split("\\n")``, so on a file
    with lone form-feed lines the reason named a line the window did not
    hold and contradicted itself. Measured on base b2e87baa: nine lone form
    feeds among 29 lines put the quote at split line 30 but splitlines line
    39; the old code answered 'the quote stands at line 30', and the same
    finding cited at 30 answered the same reason again. The folded text is
    untouched by the change (every splitlines boundary is whitespace to
    ``str.split``), and no verdict changes.
    """

    def test_reason_names_the_windows_line_number(self):
        tree, base = _form_feed_tree()
        try:
            text = (tree / "ff.c").read_text(encoding="utf-8")
            n = text.splitlines().index("the quoted words stand here") + 1
            self.assertGreaterEqual(n, 30, "the form feeds must shift the quote's line")
            # The quote stands in the file but the cited lines (1) do not hold it:
            # the reason must name the window's own number for the quote's line.
            finding = {"category": "code", "location": {
                "path": "ff.c", "line_start": 1, "line_end": 1, "quote": "the quoted words stand here",
            }}
            self.assertEqual(
                ground(finding, tree=tree, project_root=tree),
                f"the quote stands at line {n} of ff.c, not at the lines cited",
            )
        finally:
            _rm(base)

    def test_the_named_line_cited_answers_grounded(self):
        tree, base = _form_feed_tree()
        try:
            text = (tree / "ff.c").read_text(encoding="utf-8")
            n = text.splitlines().index("the quoted words stand here") + 1
            # Following the reason and citing n grounds the finding: the
            # reason's number is the window's own.
            finding = {"category": "code", "location": {
                "path": "ff.c", "line_start": n, "line_end": n, "quote": "the quoted words stand here",
            }}
            self.assertEqual(ground(finding, tree=tree, project_root=tree), "")
        finally:
            _rm(base)


def _rm(path: Path) -> None:
    import shutil

    shutil.rmtree(path, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
