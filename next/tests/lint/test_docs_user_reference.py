"""The gen_reference step of the static check, and the generated reference
pages against their sources (docs-user-1 plan 3.4, 7; W2 and dr's rows).

``check.py`` is loaded by path once, the way ``test_lint_homes.py`` loads
it; the tree that a copy of the step measures lives under this run's
temporary folder, never under the real ``next/``.
"""

from __future__ import annotations

import importlib.util
import io
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"

_spec = importlib.util.spec_from_file_location("vsdd_ck_docs_ref", NEXT / "tools" / "check.py")
CK = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(CK)

_gr_spec = importlib.util.spec_from_file_location(
    "vsdd_gen_ref_dr", NEXT / "tools" / "gen_reference.py")
GR = importlib.util.module_from_spec(_gr_spec)
assert _gr_spec.loader is not None
_gr_spec.loader.exec_module(GR)


def _load(name, relative):
    spec = importlib.util.spec_from_file_location(name, NEXT / relative)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class _CopyBase(unittest.TestCase):
    """A copy of the tree the step can measure without touching next/."""

    @classmethod
    def setUpClass(cls):
        import tempfile
        cls.base = Path(tempfile.mkdtemp(prefix="dr-base-"))
        plugin = cls.base / "next" / "plugins" / "vsdd-factory"
        shutil.copytree(PLUGIN, plugin,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        (cls.base / "next" / "tools").mkdir()
        shutil.copy2(NEXT / "tools" / "gen_reference.py",
                     cls.base / "next" / "tools" / "gen_reference.py")
        shutil.copy2(NEXT / "tools" / "check.py", cls.base / "next" / "tools" / "check.py")
        result = subprocess.run(
            [sys.executable, "-B", str(cls.base / "next/tools/gen_reference.py")],
            capture_output=True, text=True, check=False, cwd=str(cls.base / "next"),
            stdin=subprocess.DEVNULL,
        )
        assert result.returncode == 0, result.stdout + result.stderr

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.base, ignore_errors=True)

    def fresh(self):
        import tempfile
        holder = Path(tempfile.mkdtemp(prefix="dr-copy-"))
        self.addCleanup(shutil.rmtree, holder, ignore_errors=True)
        shutil.copytree(self.base / "next", holder / "next",
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        return holder


class TestTheStepCurrent(unittest.TestCase):
    """dr::current: the step passes on the real tree, through the child."""

    def test_current_on_the_real_tree(self):
        buffer = io.StringIO()
        stdout, sys.stdout = sys.stdout, buffer
        try:
            ok = CK._run_gen_reference()
        finally:
            sys.stdout = stdout
        self.assertTrue(ok, "the real tree's pages are current")
        self.assertNotIn("SKIP", buffer.getvalue())
        self.assertNotIn("FAIL", buffer.getvalue())


class TestTheStepDrift(_CopyBase):
    """dr::step: the drift is told, and the step fails, on a drifted tree."""

    def test_a_drifted_tree_fails_with_the_drift_line(self):
        tree = self.fresh()
        page = tree / "next/docs/reference/cli.md"
        page.write_text("vandalised\n", encoding="utf-8")
        original = CK.NEXT
        CK.NEXT = tree / "next"
        buffer = io.StringIO()
        stdout, sys.stdout = sys.stdout, buffer
        try:
            ok = CK._run_gen_reference()
        finally:
            sys.stdout = stdout
            CK.NEXT = original
        self.assertFalse(ok, "a drifted tree is a failure of the step")
        self.assertIn("drift: docs/reference/cli.md", buffer.getvalue())
        self.assertIn("FAIL gen_reference: the generated reference pages have drifted",
                      buffer.getvalue())

    def test_a_generator_that_goes_wrong_cannot_measure(self):
        # dr::exit_2: an exit beyond 0 and 1 is cannot measure, not drift.
        tree = self.fresh()
        stub = tree / "next" / "tools" / "gen_reference.py"
        stub.write_text("import sys\nsys.exit(2)\n", encoding="utf-8")
        original = CK.NEXT
        CK.NEXT = tree / "next"
        buffer = io.StringIO()
        stdout, sys.stdout = sys.stdout, buffer
        try:
            ok = CK._run_gen_reference()
        finally:
            sys.stdout = stdout
            CK.NEXT = original
        self.assertFalse(ok)
        self.assertIn("FAIL gen_reference: cannot measure: "
                      "tools/gen_reference.py exited 2", buffer.getvalue())

    def test_a_missing_generator_cannot_measure(self):
        tree = self.fresh()
        (tree / "next" / "tools" / "gen_reference.py").unlink()
        original = CK.NEXT
        CK.NEXT = tree / "next"
        buffer = io.StringIO()
        stdout, sys.stdout = sys.stdout, buffer
        try:
            ok = CK._run_gen_reference()
        finally:
            sys.stdout = stdout
            CK.NEXT = original
        self.assertFalse(ok)
        self.assertIn("FAIL gen_reference: cannot measure: "
                      "tools/gen_reference.py is missing", buffer.getvalue())


class TestListed(unittest.TestCase):
    """dr::listed: a ``##`` heading for every name the disk, the registry and
    the dispatcher hold, read from the generated pages. The test lists the
    disk itself (WR-docs-user-1-6): the names come from the files, never
    through the readers under test."""

    @staticmethod
    def _disk_names():
        sys.path.insert(0, str(PLUGIN / "py"))
        from vsdd.frontmatter import parse

        agents = {}
        for path in sorted((PLUGIN / "agents").glob("*.md")):
            meta = parse(path.read_text(encoding="utf-8"))
            agents[path.name] = meta["name"]
        skills = {}
        for path in sorted(PLUGIN.glob("skills/*/SKILL.md")):
            meta = parse(path.read_text(encoding="utf-8"))
            skills[path.parent.name] = meta["name"]
        workflows = {path.stem for path in sorted((PLUGIN / "workflows").glob("*.js"))}
        return agents, skills, workflows

    def test_a_heading_for_every_name(self):
        reference = NEXT / "docs" / "reference"
        pages = {path.stem: path.read_text(encoding="utf-8")
                 for path in reference.glob("*.md")}
        headings = {page: {line[3:].strip() for line in text.splitlines()
                           if line.startswith("## ")}
                    for page, text in pages.items()}
        agents, skills, workflows = self._disk_names()
        for name in agents.values():
            self.assertIn(name, headings["agents"], name)
        for name in skills.values():
            self.assertIn(f"/vsdd-factory:{name}", headings["skills"])
        for name in workflows:
            self.assertIn(f"/vsdd-factory:{name}", headings["workflows"])
        sys.path.insert(0, str(PLUGIN / "py"))
        from vsdd.cli.dispatch import commands
        from vsdd.hooks.registry import RULES
        for entry in RULES:
            self.assertIn(entry.id, headings["rules"], entry.id)
        for words in commands():
            self.assertIn(f"vsdd {' '.join(words)}", headings["cli"], str(words))


class TestTheOpenCell(unittest.TestCase):
    """dr: the [L-DOC] cell of the checks table holds no gen_reference clause
    any more (WR-docs-user-1-7 (a)): the step runs on every tree."""

    def test_no_gen_reference_clause_in_the_open_cell(self):
        import tomllib
        table = tomllib.loads(
            (NEXT / "tests" / "lint" / "checks.toml").read_text(encoding="utf-8"))
        self.assertIn("L-DOC", table, "the L-DOC row of the checks table")
        open_cell = table["L-DOC"].get("open", "")
        self.assertNotIn("gen_reference", open_cell, open_cell)


if __name__ == "__main__":
    unittest.main()
