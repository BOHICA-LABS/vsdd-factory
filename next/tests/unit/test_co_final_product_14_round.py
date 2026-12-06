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
way; (2) the five review methods whose task hands a diff patch
(review-story-diff, review-diff, review-system, review-wave,
security-review) close with the line that says whose lines are meant: the
file's own, never the patch's.

ORCH-833: the reason names the quote's first AND last line -- for a quote
that runs more than the window's three lines past the cited end, the first
line alone, cited, was refused again with the same sentence -- while a
quote of one line keeps the one-line sentence.

ORCH-834: the whole-file search is made at most once a file a grounding
pass (its fold is kept for the next finding that cites the same file, so
thirty refused findings of one result on one file no longer fold it thirty
times), and above a megabyte of the cited file the search is not made at
all -- the reason is the base's ``quote not found in <path>``.

Every test names the sentence it holds and asserts no count (ORCH-69).
"""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.tree import tree_path
from vsdd import grounding
from vsdd.grounding import ground

# ORCH-466: the step-1 clause as co-final-product-14 wrote it, and the
# frontmatter-key form it replaces, word for word.
STEP1_TOPOLOGY_IN_BODY = (
    "the topology recommended — written in the body of overview.md, a line under a heading of its own, "
    "and returned as the one string `topology: single` or `topology: split` in `data.recommended`; "
    "the frontmatter holds `title` alone."
)
STEP1_FRONTMATTER_KEY_FORM = "the topology recommended — one string, `topology: single` or `topology: split`."

# ORCH-601 (2): the closing line of the five review methods whose task hands
# a diff patch, and the patch-ambiguous form it replaces. The reviewers
# handed no patch (review-specs, review-stories, review-extraction,
# review-scenarios, ui-review) keep the older line. Security-review is handed
# the diff patch too (methods/security-review.md, Inputs: 'the diff patch and
# the commit range'; the story workflow's 'Review the diff patch ${patch}'
# task) and takes the same closing line as the four
# (co-final-product-14-C1-4).
FILE_OWN_LINES = "a location with the file's own line numbers (never the patch's) and a quote copied from the file"
PATCH_LINES = "a location with lines and a quote copied from the file"
DIFF_PATCH_METHODS = ("review-story-diff", "review-diff", "review-system", "review-wave", "security-review")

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
    """ORCH-601 (2): the diff-patch methods of DIFF_PATCH_METHODS say whose lines are meant."""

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
    """A reviewed tree whose ``ff.c`` carries 29 text lines with a lone
    form-feed line after every third (nine in all), so the quote stands at
    ``split("\\n")`` line 39 and at ``str.splitlines`` line 48, the
    window's own count."""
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
    hold and contradicted itself. Measured on the round's first pass (mark
    co-final-product-14-1; base b2e87baa itself answered 'quote not found
    in ff.c'): nine lone form feeds among 29 lines put the quote at split
    line 30 but splitlines line 39; the old code answered 'the quote stands
    at line 30', and the same finding cited at 30 answered the same reason
    again. The folded text is untouched by the change (every splitlines
    boundary is whitespace to ``str.split``), and no verdict changes.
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


def _span_tree() -> tuple[Path, Path]:
    """A reviewed tree holding the two shapes the finding was measured on:
    ``seven.txt`` with a seven-line block at lines 10-16 (cases-mark.json:
    a seven-line quote cited at its own first line 10), and ``legs.cfg``
    with a six-line block at lines 6-11 (the legs' shape: cited 2-7,
    rehearse-z-green-1's shape of a quote running past the cited end)."""
    base = Path(tempfile.mkdtemp(prefix="co-final-product-68-span."))
    tree = base / "tree"
    tree.mkdir(parents=True)
    seven = [f"# filler {i}" for i in range(1, 10)]
    seven += ["alpha", "beta words", "gamma", "delta", "epsilon", "zeta", "eta"]  # lines 10-16
    seven += [f"# tail {i}" for i in range(17, 40)]
    (tree / "seven.txt").write_text("\n".join(seven) + "\n", encoding="utf-8")
    legs = [f"# head {i}" for i in range(1, 6)]  # lines 1-5
    legs += ["jobs:", "  build:", "  steps:", "    - run: make", "    - run: test", "  needs: build"]  # 6-11
    legs += [f"# tail {i}" for i in range(12, 40)]
    (tree / "legs.cfg").write_text("\n".join(legs) + "\n", encoding="utf-8")
    return tree, base


SEVEN = "alpha beta words gamma delta epsilon zeta eta"
SIX = "jobs: build: steps: - run: make - run: test needs: build"


class TestTheReasonNamesTheFirstAndLastLine(unittest.TestCase):
    """ORCH-833: the reason names the quote's first and last line.

    A quote that runs more than three lines past the cited end is not in
    the widened window even when the cited line is its first, so the first
    line alone, cited, was refused again with the same sentence and spent
    the rule's one retry. Measured on base 92fe6a4b on 2026-12-06: a
    seven-line quote cited at its own first line answered the one-line
    reason, and citing the named line answered the same sentence again.
    """

    def test_seven_line_quote_cited_at_its_first_line_names_both(self):
        tree, base = _span_tree()
        try:
            finding = {"category": "code", "location": {
                "path": "seven.txt", "line_start": 10, "line_end": 10, "quote": SEVEN,
            }}
            # The reason names the quote's first AND last line.
            self.assertEqual(
                ground(finding, tree=tree, project_root=tree),
                "the quote stands at lines 10-16 of seven.txt, not at the lines cited",
            )
            # Following the reason and citing those lines grounds the
            # finding: the retry is not spent on the same sentence.
            finding = {"category": "code", "location": {
                "path": "seven.txt", "line_start": 10, "line_end": 16, "quote": SEVEN,
            }}
            self.assertEqual(ground(finding, tree=tree, project_root=tree), "")
        finally:
            _rm(base)

    def test_the_legs_shape_cited_past_the_quoted_end(self):
        tree, base = _span_tree()
        try:
            # Cited 2-7, the quote stands at 6-11: the named lines ground it.
            finding = {"category": "code", "location": {
                "path": "legs.cfg", "line_start": 2, "line_end": 7, "quote": SIX,
            }}
            self.assertEqual(
                ground(finding, tree=tree, project_root=tree),
                "the quote stands at lines 6-11 of legs.cfg, not at the lines cited",
            )
            finding = {"category": "code", "location": {
                "path": "legs.cfg", "line_start": 6, "line_end": 11, "quote": SIX,
            }}
            self.assertEqual(ground(finding, tree=tree, project_root=tree), "")
        finally:
            _rm(base)


def _fold_cache_tree() -> tuple[Path, Path]:
    """A reviewed tree of two files whose ``needle here`` stands at the last
    line, far from any line a finding cites."""
    base = Path(tempfile.mkdtemp(prefix="co-final-product-68-fold."))
    tree = base / "tree"
    tree.mkdir(parents=True)
    for name in ("one.txt", "two.txt"):
        (tree / name).write_text("".join(f"filler line {i}\n" for i in range(1, 200)) + "needle here\n", encoding="utf-8")
    return tree, base


def _five_file_tree() -> tuple[Path, Path]:
    """A reviewed tree of five distinct files (one more than the fold
    cache's bound holds: :data:`vsdd.grounding._FOLD_CACHE_LIMIT`), each
    with its ``needle here`` at the last line."""
    base = Path(tempfile.mkdtemp(prefix="co-final-product-68-five."))
    tree = base / "tree"
    tree.mkdir(parents=True)
    for name in ("one.txt", "two.txt", "three.txt", "four.txt", "five.txt"):
        (tree / name).write_text("".join(f"filler line {i}\n" for i in range(1, 200)) + "needle here\n", encoding="utf-8")
    return tree, base


class TestOneFoldPerFilePerPass(unittest.TestCase):
    """ORCH-834: the fold is made once a file a grounding pass.

    A pass is one process (the hook runs once a call and asks ``ground()``
    for each finding of one result), so the fold of a cited file is kept
    for the next finding that cites it, keyed by the resolved path with
    its size and its mtime in nanoseconds and bounded to the last few
    files cited. Counted reads, not clocks, so the test cannot fail under
    the machine's load; the timings themselves are time_fold.py's.
    """

    def test_thirty_findings_on_one_file_fold_it_once(self):
        tree, base = _fold_cache_tree()
        try:
            first = {"category": "code", "location": {
                "path": "one.txt", "line_start": 3, "line_end": 3, "quote": "needle here",
            }}
            second = {"category": "code", "location": {
                "path": "two.txt", "line_start": 3, "line_end": 3, "quote": "needle here",
            }}
            with mock.patch.object(grounding, "_folded_with_lines", wraps=grounding._folded_with_lines) as folds:
                grounding._FOLD_CACHE.clear()
                for _ in range(30):
                    self.assertNotEqual(ground(first, tree=tree, project_root=tree), "")
                self.assertEqual(folds.call_count, 1, "thirty refused findings on one file fold it once")
                # A second file is folded on its own.
                self.assertNotEqual(ground(second, tree=tree, project_root=tree), "")
                self.assertEqual(folds.call_count, 2, "a second file is folded on its own")
                # A file changed between two asks is folded again: the fold
                # is keyed by the file's size and its mtime in nanoseconds.
                # The rewrite changes the size, and os.utime puts the old
                # mtime back, so the key moves because of the size alone --
                # on a host whose clock keeps the mtime over an immediate
                # rewrite too (the round's confirm: 134 of 200 immediate
                # rewrites kept st_mtime_ns on this worker).
                stamp = (tree / "one.txt").stat()
                (tree / "one.txt").write_text(
                    "now smaller\n" + "".join(f"filler {i}\n" for i in range(1, 100)) + "needle here\n",
                    encoding="utf-8",
                )
                os.utime(tree / "one.txt", ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
                self.assertNotEqual(ground(first, tree=tree, project_root=tree), "")
                self.assertEqual(folds.call_count, 3, "a file changed between two asks is folded again")
                # The stale fold would name the old file's line 200; the new
                # fold names the rewritten file's line.
                self.assertEqual(
                    ground(first, tree=tree, project_root=tree),
                    "the quote stands at line 101 of one.txt, not at the lines cited",
                )
        finally:
            _rm(base)

    def test_the_cache_stays_bounded_and_the_evicted_file_is_folded_again(self):
        tree, base = _five_file_tree()
        try:
            with mock.patch.object(grounding, "_folded_with_lines", wraps=grounding._folded_with_lines) as folds:
                grounding._FOLD_CACHE.clear()
                for name in ("one.txt", "two.txt", "three.txt", "four.txt", "five.txt"):
                    finding = {"category": "code", "location": {
                        "path": name, "line_start": 3, "line_end": 3, "quote": "needle here",
                    }}
                    self.assertNotEqual(ground(finding, tree=tree, project_root=tree), "")
                self.assertEqual(folds.call_count, 5, "five distinct files are folded five times")
                # The cache holds no more than the bound's files' folds.
                self.assertLessEqual(len(grounding._FOLD_CACHE), grounding._FOLD_CACHE_LIMIT)
                # The first file's fold was evicted: asking for it again
                # folds it again.
                first = {"category": "code", "location": {
                    "path": "one.txt", "line_start": 3, "line_end": 3, "quote": "needle here",
                }}
                before = folds.call_count
                self.assertNotEqual(ground(first, tree=tree, project_root=tree), "")
                self.assertEqual(folds.call_count, before + 1, "the evicted first file is folded again")
        finally:
            _rm(base)

    def test_a_rewrite_of_the_same_size_at_a_later_mtime_is_folded_again(self):
        """co-final-product-68-C2-1 (1): the key carries the mtime."""
        tree, base = _fold_cache_tree()
        try:
            one = tree / "one.txt"
            finding = {"category": "code", "location": {
                "path": "one.txt", "line_start": 3, "line_end": 3, "quote": "needle here",
            }}
            grounding._FOLD_CACHE.clear()
            self.assertEqual(
                ground(finding, tree=tree, project_root=tree),
                "the quote stands at line 200 of one.txt, not at the lines cited",
            )
            stamp = one.stat()
            lines = one.read_text(encoding="utf-8").splitlines(keepends=True)
            lines[149], lines[199] = lines[199], lines[149]  # the needle to line 150: the same bytes
            one.write_text("".join(lines), encoding="utf-8")
            os.utime(one, ns=(stamp.st_atime_ns, stamp.st_mtime_ns + 1_000_000_000))
            self.assertEqual(one.stat().st_size, stamp.st_size)
            self.assertEqual(
                ground(finding, tree=tree, project_root=tree),
                "the quote stands at line 150 of one.txt, not at the lines cited",
            )
        finally:
            _rm(base)

    def test_a_file_cited_again_stays_among_the_last_few(self):
        """co-final-product-68-C2-1 (2): a hit refreshes the file's place."""
        tree, base = _five_file_tree()
        try:
            with mock.patch.object(grounding, "_folded_with_lines", wraps=grounding._folded_with_lines) as folds:
                grounding._FOLD_CACHE.clear()
                for name in ("one.txt", "two.txt", "three.txt", "four.txt", "one.txt", "five.txt", "one.txt"):
                    finding = {"category": "code", "location": {
                        "path": name, "line_start": 3, "line_end": 3, "quote": "needle here",
                    }}
                    self.assertNotEqual(ground(finding, tree=tree, project_root=tree), "")
                self.assertEqual(folds.call_count, 5, "one.txt, cited again before five.txt, kept its fold")
                finding["location"]["path"] = "two.txt"
                self.assertNotEqual(ground(finding, tree=tree, project_root=tree), "")
                self.assertEqual(folds.call_count, 6, "two.txt, the least lately cited, lost its fold")
        finally:
            _rm(base)


class TestAFaultOfTheStampIsNamed(unittest.TestCase):
    """ORCH-834: the cited file's size and mtime are read after its text; a
    fault of that read is named and never answers ``""``, which would
    ground the finding by accident. A finding grounded at its lines never
    asks for them."""

    def test_a_fault_of_the_stamp_refuses_and_is_named(self):
        tree, base = _fold_cache_tree()
        try:
            finding = {"category": "code", "location": {
                "path": "one.txt", "line_start": 3, "line_end": 3, "quote": "needle here",
            }}
            grounding._FOLD_CACHE.clear()
            with mock.patch.object(grounding, "_stat_stamp", side_effect=PermissionError("denied")) as stamp:
                self.assertEqual(
                    ground(finding, tree=tree, project_root=tree),
                    "location cannot be checked: PermissionError",
                )
                finding["location"].update(line_start=200, line_end=200)
                self.assertEqual(ground(finding, tree=tree, project_root=tree), "")
                self.assertEqual(stamp.call_count, 1, "the grounded finding never asks for the stamp")
        finally:
            _rm(base)

    def test_a_file_gone_at_the_read_or_the_stat_refuses_with_the_fault(self):
        """ORCH-920 (2): a cited file gone at the read, and gone between the
        read and the stat, refuses the finding with the fault's own reason --
        never the empty text that grounds it by accident."""
        tree, base = _fold_cache_tree()
        try:
            finding = {"category": "code", "location": {
                "path": "one.txt", "line_start": 3, "line_end": 3, "quote": "needle here",
            }}
            grounding._FOLD_CACHE.clear()
            # Gone at the read: the file stands at the is-file test and is
            # gone when the read opens it.
            with mock.patch.object(Path, "read_text", side_effect=FileNotFoundError("vanished")):
                self.assertEqual(
                    ground(finding, tree=tree, project_root=tree),
                    "file cannot be read: one.txt",
                )
            # Gone at the stat: the file vanishes between the read and the
            # stamp, and the fault reaches ground's catch-all.
            real_read = Path.read_text

            def read_then_vanish(self, *a, **kw):
                text = real_read(self, *a, **kw)
                self.unlink()
                return text

            grounding._FOLD_CACHE.clear()
            with mock.patch.object(Path, "read_text", read_then_vanish):
                self.assertEqual(
                    ground(finding, tree=tree, project_root=tree),
                    "location cannot be checked: FileNotFoundError",
                )
        finally:
            _rm(base)

    def test_a_fault_raised_inside_the_stamp_itself_reaches_the_refusal(self):
        """ORCH-920 (3): a fault of the cited file's stat, raised inside
        ``_stat_stamp`` itself and not through a mock of it, reaches the
        refusal."""
        tree, base = _fold_cache_tree()
        try:
            real_read = Path.read_text
            read = {"done": False}

            def read_once(self, *a, **kw):
                text = real_read(self, *a, **kw)
                read["done"] = True
                return text

            real_stat = Path.stat

            def stat_fails_after_the_read(self, *a, **kw):
                if read["done"]:
                    raise OSError("stamp fault")
                return real_stat(self, *a, **kw)

            finding = {"category": "code", "location": {
                "path": "one.txt", "line_start": 3, "line_end": 3, "quote": "needle here",
            }}
            grounding._FOLD_CACHE.clear()
            with mock.patch.object(Path, "read_text", read_once), \
                    mock.patch.object(Path, "stat", stat_fails_after_the_read):
                self.assertEqual(
                    ground(finding, tree=tree, project_root=tree),
                    "location cannot be checked: OSError",
                )
        finally:
            _rm(base)


def _exact_sized_tree() -> tuple[Path, Path]:
    """A reviewed tree holding ``under.txt`` (one byte under the whole-file
    search's ceiling), ``exact.txt`` (exactly the ceiling) and ``over.txt``
    (one byte over it), twin files whose ``needle here`` stands at the last
    line."""
    base = Path(tempfile.mkdtemp(prefix="co-final-product-68-cap."))
    tree = base / "tree"
    tree.mkdir(parents=True)
    cap = 1_048_576  # the ruling's figure, not the module's constant: a moved ceiling fails the test
    needle = "needle here\n"
    unit = "filler line with words\n"
    for name, size in (("under.txt", cap - 1), ("exact.txt", cap), ("over.txt", cap + 1)):
        count, rest = divmod(size - len(needle), len(unit))
        (tree / name).write_text("z" * rest + unit * count + needle, encoding="utf-8")
    return tree, base


def _bytes_vs_chars_tree() -> tuple[Path, Path]:
    """A reviewed tree holding ``wide.txt`` and ``tight.txt``, twins of 199
    filler lines of 3,000 letters each with their ``needle here`` at the
    last line (200). ``wide.txt``'s letters are two bytes apiece in UTF-8:
    over a megabyte of bytes and under a megabyte of characters.
    ``tight.txt``'s are one byte apiece: under the ceiling in bytes."""
    base = Path(tempfile.mkdtemp(prefix="co-final-product-91-bytes."))
    tree = base / "tree"
    tree.mkdir(parents=True)
    wide = ["ф" * 3000 for _ in range(199)] + ["needle here"]
    tight = ["z" * 3000 for _ in range(199)] + ["needle here"]
    (tree / "wide.txt").write_text("\n".join(wide) + "\n", encoding="utf-8")
    (tree / "tight.txt").write_text("\n".join(tight) + "\n", encoding="utf-8")
    return tree, base


class TestTheWholeFileSearchStopsAtAMegabyte(unittest.TestCase):
    """ORCH-834: above a megabyte of the cited file -- 1,048,576 bytes --
    the whole-file search is not made and the reason is the base's; a file
    one byte under it, and a file of exactly that size, still name the line
    the quote stands on."""

    def test_one_byte_each_way_of_the_ceiling(self):
        tree, base = _exact_sized_tree()
        try:
            # One byte under the ceiling: the search is made and names the
            # line (the needle is a one-line quote -- the one-line words).
            under = {"category": "code", "location": {
                "path": "under.txt", "line_start": 5, "line_end": 5, "quote": "needle here",
            }}
            n = len((tree / "under.txt").read_text(encoding="utf-8").splitlines())
            self.assertEqual(
                ground(under, tree=tree, project_root=tree),
                f"the quote stands at line {n} of under.txt, not at the lines cited",
            )
            # Exactly the ceiling (1,048,576 bytes): the ruling reads
            # ``above 1,048,576 bytes``, so the search is made here too.
            exact = {"category": "code", "location": {
                "path": "exact.txt", "line_start": 5, "line_end": 5, "quote": "needle here",
            }}
            n = len((tree / "exact.txt").read_text(encoding="utf-8").splitlines())
            self.assertEqual(
                ground(exact, tree=tree, project_root=tree),
                f"the quote stands at line {n} of exact.txt, not at the lines cited",
            )
            # One byte over the ceiling: the search is not made and the
            # reason is the base's.
            over = {"category": "code", "location": {
                "path": "over.txt", "line_start": 5, "line_end": 5, "quote": "needle here",
            }}
            self.assertEqual(
                ground(over, tree=tree, project_root=tree),
                "quote not found in over.txt",
            )
        finally:
            _rm(base)

    def test_the_ceiling_counts_bytes_not_characters(self):
        """ORCH-920 (1): the ceiling is the cited file's size in bytes.

        ``wide.txt`` is over 1,048,576 bytes and under 1,048,576 characters
        (measured on the tree this test builds: 1,194,211 bytes, 597,211
        characters, on 2026-12-06), so the whole-file search is not made
        and the reason is the base's; its one-byte twin ``tight.txt`` is
        under the ceiling in bytes and the search names the line."""
        tree, base = _bytes_vs_chars_tree()
        try:
            self.assertGreater((tree / "wide.txt").stat().st_size, 1_048_576, "wide.txt is over the ceiling in bytes")
            self.assertLessEqual(len((tree / "wide.txt").read_text(encoding="utf-8")), 1_048_576, "wide.txt is under the ceiling in characters")
            finding = {"category": "code", "location": {
                "path": "wide.txt", "line_start": 3, "line_end": 3, "quote": "needle here",
            }}
            self.assertEqual(
                ground(finding, tree=tree, project_root=tree),
                "quote not found in wide.txt",
            )
            # The twin under the ceiling in bytes is searched whole, and the
            # reason names the line the quote stands on.
            finding["location"]["path"] = "tight.txt"
            n = len((tree / "tight.txt").read_text(encoding="utf-8").splitlines())
            self.assertLessEqual((tree / "tight.txt").stat().st_size, 1_048_576, "tight.txt is under the ceiling in bytes")
            self.assertEqual(
                ground(finding, tree=tree, project_root=tree),
                f"the quote stands at line {n} of tight.txt, not at the lines cited",
            )
        finally:
            _rm(base)


if __name__ == "__main__":
    unittest.main()
