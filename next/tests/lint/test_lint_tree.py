"""T5, T22, T23: the git-ignored check (D3), L-SIZE and L-DOC's changelog
(lint.md 3.2, D8, D9). The git children get a HOME under the temporary folder
and 60 seconds; no test starts Node."""

from __future__ import annotations

import importlib.util
import os
import re
import subprocess
import tempfile
import tomllib
import unittest
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"

_spec = importlib.util.spec_from_file_location("vsdd_sl_tree", NEXT / "tests" / "lint" / "shipped_lint.py")
SL = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(SL)


def _git(args: list, cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args], cwd=str(cwd), capture_output=True, text=True, timeout=60,
        env={**os.environ, "HOME": str(cwd), "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
             "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"},
    )


class TestIgnoredShippedFiles(unittest.TestCase):
    """T5: D3, R3 and U4 over a work tree of the unit's own."""

    def setUp(self):
        holder = tempfile.TemporaryDirectory(prefix="vsdd-ignored-")
        self.addCleanup(holder.cleanup)
        self.repo = Path(holder.name) / "repo"
        self.plugin = self.repo / "plugins" / "vsdd-factory"
        (self.plugin / "py").mkdir(parents=True)
        (self.plugin / "py" / "keep.txt").write_text("x\n", encoding="utf-8")
        _git(["init", "-q"], self.repo)
        _git(["config", "user.email", "t@example.invalid"], self.repo)
        _git(["config", "user.name", "t"], self.repo)

    def test_outside_a_work_tree_cannot_measure(self):
        with tempfile.TemporaryDirectory(prefix="vsdd-noworktree-") as td:
            plugin = Path(td) / "plugins" / "vsdd-factory"
            (plugin / "py").mkdir(parents=True)
            (plugin / "py" / "keep.txt").write_text("x\n", encoding="utf-8")
            with self.assertRaises(SL._check.CheckError) as ctx:
                SL._check.ignored_shipped_files(Path(td), plugin)
        message = str(ctx.exception)
        self.assertIn("cannot measure:", message)
        self.assertIn("is not inside a git work tree, so no ignore rule can be read", message)
        self.assertIn("Run the checks in a clone or a worktree, not in a copy.", message)

    def test_a_git_initialised_tree_passes(self):
        SL._check.ignored_shipped_files(self.repo, self.plugin)
        SL._check.ignored_shipped_files(self.repo, self.plugin)  # idempotent

    def test_a_rule_over_a_spacey_non_ascii_name_is_reported_whole(self):
        spaced = self.plugin / "py" / "sp ace" / "ö.json"
        spaced.parent.mkdir()
        spaced.write_text("{}\n", encoding="utf-8")
        (self.repo / ".gitignore").write_text("**/py/sp ace/ö.json\n", encoding="utf-8")
        with self.assertRaises(SL._check.CheckError) as ctx:
            SL._check.ignored_shipped_files(self.repo, self.plugin)
        self.assertIn("sp ace/ö.json", str(ctx.exception), "the name is named whole")

    def test_a_force_added_file_is_not_reported(self):
        spaced = self.plugin / "py" / "sp ace" / "ö.json"
        spaced.parent.mkdir()
        spaced.write_text("{}\n", encoding="utf-8")
        (self.repo / ".gitignore").write_text("**/py/sp ace/ö.json\n", encoding="utf-8")
        self.assertEqual(_git(["add", "-f", "plugins/vsdd-factory/py/sp ace/ö.json"], self.repo).returncode, 0)
        SL._check.ignored_shipped_files(self.repo, self.plugin)


class TestSizeExamples(unittest.TestCase):
    """T22: the caps are st_size; the icon is exempt from the file cap only."""

    def _plugin_with(self, files):
        holder = tempfile.TemporaryDirectory(prefix="vsdd-size-")
        self.addCleanup(holder.cleanup)
        return SL.plugin_tree(Path(holder.name), files)

    def _sparse_plugin_with(self, sizes):
        """A tree of sparse files: ``sizes`` maps a relative name to the
        ``st_size`` the file is truncated to, so a many-megabyte total costs no
        megabytes of writes."""
        holder = tempfile.TemporaryDirectory(prefix="vsdd-size-sparse-")
        self.addCleanup(holder.cleanup)
        root = SL.plugin_tree(Path(holder.name), {name: b"" for name in sizes})
        for name, size in sizes.items():
            os.truncate(root / name, size)
        return root

    def _parts_totalling(self, total):
        """Relative names and sizes that sum to exactly ``total``, each file at
        most ``PLUGIN_FILE_MAX``: whole files of the file cap, then one file
        with the remainder."""
        whole, rest = divmod(total, SL.PLUGIN_FILE_MAX)
        parts = {f"part{i:03}.bin": SL.PLUGIN_FILE_MAX for i in range(whole)}
        if rest:
            parts["remainder.bin"] = rest
        return parts

    def test_the_total_at_the_default_cap_and_one_over(self):
        # The total at PLUGIN_TOTAL_MAX exactly: the tree passes. One byte
        # more: it reports.
        at_the_cap = self._sparse_plugin_with(self._parts_totalling(SL.PLUGIN_TOTAL_MAX))
        measured = sum(path.stat().st_size for path in at_the_cap.rglob("*") if path.is_file())
        self.assertEqual(measured, SL.PLUGIN_TOTAL_MAX)
        self.assertEqual(SL.size_problems(at_the_cap), [])
        one_over = self._parts_totalling(SL.PLUGIN_TOTAL_MAX)
        one_over["one-more.bin"] = 1
        problems = SL.size_problems(self._sparse_plugin_with(one_over))
        self.assertTrue(any("over the" in p for p in problems), problems)

    def test_a_total_over_the_old_figure_passes(self):
        # 3 x 1024 x 1024 plus one byte: over the figure the total cap carried
        # before the raise, under the raised one -- the proof the raise is
        # real. Its break: PLUGIN_TOTAL_MAX set back to 3 * 1024 * 1024 fails
        # here.
        parts = self._parts_totalling(3 * 1024 * 1024)
        parts["one-more.bin"] = 1
        self.assertEqual(SL.size_problems(self._sparse_plugin_with(parts)), [])

    def test_a_total_over_the_ten_mb_figure_passes(self):
        # 10 x 1024 x 1024 plus one byte: over the figure the total cap
        # carried before the raise of 2026-12-11 under decision D42, under the
        # raised one -- the proof that raise is real. Its break:
        # PLUGIN_TOTAL_MAX set back to 10 * 1024 * 1024 fails here.
        parts = self._parts_totalling(10 * 1024 * 1024)
        parts["one-more.bin"] = 1
        self.assertEqual(SL.size_problems(self._sparse_plugin_with(parts)), [])

    def test_the_spec_sentences_tie_to_the_constants(self):
        # Three statements of the cap, one number: the megabyte figure of the
        # L-SIZE row and of repo-layout's size bullet equals PLUGIN_TOTAL_MAX
        # divided by 1024 x 1024, and the kilobyte figure PLUGIN_FILE_MAX
        # divided by 1024. Its break: a sentence or the constant left at an
        # old figure fails here.
        #
        # On CI-F2's list of tests that read rewrite/spec: both files are read
        # through check.design_path (lint.md D5, 3.3), the one switch, so the
        # release-tools promotion (X8) holds here too -- its copy under
        # next/tests/design wins once it is made, and till then the spec home
        # is read. A design file in neither home is a CheckError, for a check
        # that cannot measure fails (lint.md 5.1): there is no skip.
        row_path = SL._check.design_path("tables/lint-checks.toml")
        bullet_path = SL._check.design_path("packaging/repo-layout.md")
        row = tomllib.loads(row_path.read_text(encoding="utf-8"))["L-SIZE"]["what"]
        bullet = bullet_path.read_text(encoding="utf-8")
        mega = 1024 * 1024
        common = (
            (r"at most (\d+) MB", mega, SL.PLUGIN_TOTAL_MAX),
            (r"(\d+) ?[×x] 1024 ?[×x] 1024", mega, SL.PLUGIN_TOTAL_MAX),
            (r"no (?:single )?file over (\d+) KB", 1024, SL.PLUGIN_FILE_MAX),
        )
        repo_layout_extra = (r"\((\d+) ?[×x] 1024 bytes\)", 1024, SL.PLUGIN_FILE_MAX)
        for where, text, patterns in (
            ("tables/lint-checks.toml [L-SIZE]", row, common),
            ("packaging/repo-layout.md size bullet", bullet, common + (repo_layout_extra,)),
        ):
            for pattern, unit, constant in patterns:
                found = re.findall(pattern, text)
                self.assertEqual(
                    [int(hit) * unit for hit in found], [constant],
                    f"{where}: the figure {found} does not tie to the constant {constant}",
                )

    def test_at_and_over_the_file_cap(self):
        icon = b"P NG" + b"0" * 256  # just bytes; the icon is special by name
        under = self._plugin_with({"a.bin": b"0" * 262_144, ".claude-plugin/icon.png": icon * 8})
        self.assertEqual(SL.size_problems(under), [])
        over = self._plugin_with({"a.bin": b"0" * 262_145, ".claude-plugin/icon.png": icon * 8})
        problems = SL.size_problems(over)
        self.assertTrue(any("262145" in p or "262,145" in p or "over the" in p for p in problems), problems)

    def test_the_icon_is_exempt_from_the_file_cap_but_not_the_total(self):
        files = {"a.bin": b"0", ".claude-plugin/icon.png": b"0" * 300}
        plugin = self._plugin_with(files)
        self.assertEqual(SL.size_problems(plugin, total_max=1_000_000), [])
        problems = SL.size_problems(plugin, total_max=100)
        self.assertTrue(any("cap" in p for p in problems), problems)

    def test_the_total_at_the_cap_and_one_over(self):
        files = {"a.bin": b"0" * 10, ".claude-plugin/icon.png": b"0" * 5}
        self.assertEqual(SL.size_problems(self._plugin_with(files), total_max=15, file_max=256 * 1024), [])
        problems = SL.size_problems(self._plugin_with(files), total_max=14, file_max=256 * 1024)
        self.assertTrue(problems)

    def test_no_file_is_a_problem(self):
        holder = tempfile.TemporaryDirectory(prefix="vsdd-size-empty-")
        self.addCleanup(holder.cleanup)
        problems = SL.size_problems(Path(holder.name))
        self.assertTrue(any("cannot measure" in p for p in problems))

    def test_the_real_tree(self):
        self.assertEqual(SL.size_problems(PLUGIN), [])


class TestChangelogExamples(unittest.TestCase):
    """T23, D9: the heading forms, descent, and clause (c) by its switch."""

    def test_descending_versions_pass(self):
        text = "## 1.2.0 — a\n\n## 1.1.0\n\n## 1.0.0 — start\n"
        self.assertEqual(SL.changelog_problems(text, "1.0.0", True, False), [])

    def test_reversed_and_equal_fail(self):
        text = "## 1.0.0\n\n## 1.1.0\n"
        problems = SL.changelog_problems(text, "1.0.0", True, False)
        self.assertTrue(any("does not strictly descend" in p for p in problems))
        equal = "## 1.1.0\n\n## 1.1.0\n"
        problems = SL.changelog_problems(equal, "1.0.0", True, False)
        self.assertTrue(any("does not strictly descend" in p for p in problems))

    def test_unreleased_first_only_and_other_headings(self):
        text = "## [Unreleased]\n\n## 1.0.0\n"
        self.assertEqual(SL.changelog_problems(text, "1.0.0", True, False), [])
        twice = "## [Unreleased]\n\n## [Unreleased]\n"
        problems = SL.changelog_problems(twice, "1.0.0", True, False)
        self.assertTrue(any("second" in p for p in problems))
        strange = "## hello\n"
        problems = SL.changelog_problems(strange, "1.0.0", True, False)
        self.assertTrue(any("neither" in p for p in problems))

    def test_an_unreleased_after_a_version_heading_is_a_problem(self):
        # WR-lint-6: [Unreleased] comes first, or not at all.
        late = "## 1.0.0\n\n## [Unreleased]\n"
        problems = SL.changelog_problems(late, "1.0.0", True, False)
        self.assertTrue(any("follows another heading" in p for p in problems), problems)

    def test_clause_c_by_its_switch(self):
        text = "## 1.0.0\n"
        self.assertEqual(SL.changelog_problems(text, "1.0.0", True, True), [])
        missing = "## 0.9.9\n"
        problems = SL.changelog_problems(missing, "1.0.0", False, True)
        self.assertTrue(any("has no ## 1.0.0 heading" in p for p in problems))
        # the switch off, or a tagged version: no clause (c)
        self.assertEqual(SL.changelog_problems(missing, "1.0.0", False, False), [])
        self.assertEqual(SL.changelog_problems(missing, "1.0.0", True, True), [])

    def test_clause_c_runs_with_no_version_headings(self):
        # WR-lint-6: clause (c) holds whatever the count of headings; a
        # changelog of [Unreleased] alone still owes the untagged version's.
        problems = SL.changelog_problems("## [Unreleased]\n", "1.0.0", False, True)
        self.assertTrue(any("has no ## 1.0.0 heading" in p for p in problems), problems)

    def test_the_live_changelog_holds_the_manifest_version(self):
        # WR-lint-3: L-DOC's changelog half reads next/CHANGELOG.md with the
        # manifest's version, the tag probe and the switch.
        import json

        manifest = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        version = manifest["version"]
        text = (NEXT / "CHANGELOG.md").read_text(encoding="utf-8")
        tagged = SL.version_tagged(NEXT, version)
        self.assertEqual(SL.changelog_problems(text, version, tagged, SL.COMPLETE), [])

    def test_version_tagged(self):
        self.assertIsInstance(SL.version_tagged(NEXT, "0.0.1"), bool)

    def test_version_tagged_outside_a_work_tree_is_loud(self):
        with tempfile.TemporaryDirectory(prefix="vsdd-nogit-") as td:
            with self.assertRaises(SL._check.CheckError) as ctx:
                SL.version_tagged(Path(td), "0.0.1")
        self.assertIn("cannot measure", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
