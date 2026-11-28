"""T5, T22, T23: the git-ignored check (D3), L-SIZE and L-DOC's changelog
(lint.md 3.2, D8, D9). The git children get a HOME under the temporary folder
and 60 seconds; no test starts Node."""

from __future__ import annotations

import importlib.util
import os
import subprocess
import tempfile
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
