"""The schema name sets of wave 2's seam 2 (wave-2 ORDER.md section 3, items 1
to 3): the build's two sets partition the check's one list, the list is the
design's schema table under rewrite/spec/schemas/, the mapping problems are
one-sided, and the relayed-output check skips a name no unit ships yet.
Holds DESIGN_SCHEMAS to the spec files, and the single-source check to a copy,
so the break item 2 names is caught (SEAM2-2, seam-2-C1-1).

On CI-F2's list of tests that read rewrite/spec: the spec read resolves
through ``_spec_dir``, which survives the promotion (X3 moves ``next/*`` to
the root) so that only this test, never the module import, touches the spec.
"""

from __future__ import annotations

import importlib.util
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
REPO = NEXT.parent
PLUGIN = NEXT / "plugins" / "vsdd-factory"


def _spec_dir() -> Path:
    """rewrite/spec's home (CI-F2): beside ``next/``'s children after the
    promotion X3, beside ``next/`` before it. release-tools' ``design_path``
    replaces this helper when it is built, its home under ``next/`` then
    looked for first."""
    for base in (NEXT, NEXT.parent):
        if (base / "rewrite" / "spec" / "schemas").is_dir():
            return base / "rewrite" / "spec"
    return NEXT.parent / "rewrite" / "spec"  # not found: the spec test fails loudly


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


build_mod = _load("vsdd_build_seam2", NEXT / "tools" / "build.py")
check_mod = _load("vsdd_check_seam2", NEXT / "tools" / "check.py")


class TestSeam2SchemaNames(unittest.TestCase):
    def test_the_two_sets_are_disjoint_and_cover_the_designs_list(self):
        literals = set(build_mod.LITERAL_NAMES)
        non_prelude = set(build_mod.NON_PRELUDE_SCHEMAS)
        self.assertEqual(literals & non_prelude, set(), "a name in both sets is a mapping problem")
        self.assertEqual(literals | non_prelude, set(check_mod.DESIGN_SCHEMAS))

    def test_design_schemas_is_the_spec_schema_table(self):
        spec_names = {p.name for p in _spec_dir().joinpath("schemas").glob("*.schema.json")}
        self.assertEqual(set(check_mod.DESIGN_SCHEMAS), spec_names)
        self.assertEqual(len(check_mod.DESIGN_SCHEMAS), 51)

    def test_the_real_tree_maps_cleanly(self):
        self.assertEqual(build_mod._mapping_problems(), [])

    def _mapping_problems_over(self, schemas_dir: Path) -> list:
        """The build module's mapping problems, with the plugin read from a copy."""
        original = build_mod.PLUGIN
        build_mod.PLUGIN = schemas_dir.parent
        try:
            return build_mod._mapping_problems()
        finally:
            build_mod.PLUGIN = original

    def test_a_stray_shipped_schema_is_named(self):
        with tempfile.TemporaryDirectory(prefix="vsdd-seam2-mapping-") as td:
            root = Path(td)
            shutil.copytree(PLUGIN / "schemas", root / "schemas")
            (root / "schemas" / "x.schema.json").write_text('{"type": "object"}', encoding="utf-8")
            problems = self._mapping_problems_over(root / "schemas")
            self.assertTrue(
                any("x.schema.json" in p and "no literal mapping covers" in p for p in problems),
                problems,
            )

    def test_only_the_shipped_files_give_no_problem(self):
        with tempfile.TemporaryDirectory(prefix="vsdd-seam2-mapping-") as td:
            root = Path(td)
            shutil.copytree(PLUGIN / "schemas", root / "schemas")
            self.assertEqual(self._mapping_problems_over(root / "schemas"), [])


class TestRelayedOutputsSkipUnshipped(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="vsdd-seam2-relay-")
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        shutil.copytree(PLUGIN / "schemas", self.root / "schemas")
        self._original = check_mod.PLUGIN
        check_mod.PLUGIN = self.root

    def tearDown(self) -> None:
        check_mod.PLUGIN = self._original

    def test_a_copy_without_the_new_files_passes(self):
        check_mod.relayed_outputs_require_every_property()

    def test_a_shipped_release_result_missing_a_required_fails(self):
        schema = {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "$id": "release-result.schema.json",
            "type": "object",
            "properties": {"ok": {"type": "boolean"}, "digest": {"type": "string"}},
            "required": ["ok"],
        }
        (self.root / "schemas" / "release-result.schema.json").write_text(
            json.dumps(schema), encoding="utf-8"
        )
        with self.assertRaises(check_mod.CheckError) as ctx:
            check_mod.relayed_outputs_require_every_property()
        self.assertIn("release-result", str(ctx.exception))


class TestSchemasAreTheSingleSource(unittest.TestCase):
    """``schemas_are_the_single_source`` over a copy of the plugin's schemas
    (SEAM2-2): a stray shipped schema fails it, naming the file and the
    remedy's spec directory (seam-2-C1-1), and the copy without it passes.
    Break: ``not extra`` becoming ``True`` leaves the stray copy unreported."""

    STRAY = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "x.schema.json",
        "type": "object",
        "properties": {},
    }

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="vsdd-seam2-single-")
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        shutil.copytree(PLUGIN / "schemas", self.root / "schemas")
        self._original = check_mod.PLUGIN
        check_mod.PLUGIN = self.root

    def tearDown(self) -> None:
        check_mod.PLUGIN = self._original

    def _write_stray(self) -> None:
        (self.root / "schemas" / "x.schema.json").write_text(json.dumps(self.STRAY), encoding="utf-8")

    def test_a_copy_without_the_stray_file_passes(self):
        check_mod.schemas_are_the_single_source()

    def test_a_stray_schema_fails_naming_the_file_and_the_spec_directory(self):
        self._write_stray()
        with self.assertRaises(check_mod.CheckError) as ctx:
            check_mod.schemas_are_the_single_source()
        message = str(ctx.exception)
        self.assertIn("x.schema.json", message, message)
        self.assertIn("rewrite/spec/schemas", message, message)


class TestAfterPromotionLayout(unittest.TestCase):
    """CI-F2's copy laid out as after X3 (seam-2-C1-3): the promotion moves
    ``next/*`` to the root, so the spec is read beside those children. Both
    seam-2 spec-reading test files work in that layout, and the agent-table
    module still collects once rewrite/ is gone (X8): only a test, never the
    import, reads the spec."""

    def _lay_out(self, td: Path) -> Path:
        repo = td / "repo"
        (repo / "tests" / "lint").mkdir(parents=True)
        (repo / "tools").mkdir()
        shutil.copytree(PLUGIN, repo / "plugins" / "vsdd-factory")
        shutil.copytree(REPO / "rewrite" / "spec", repo / "rewrite" / "spec")
        for name in ("build.py", "check.py"):
            shutil.copy2(NEXT / "tools" / name, repo / "tools" / name)
        shutil.copy2(NEXT / "tests" / "lint" / "roster.toml", repo / "tests" / "lint" / "roster.toml")
        for name in ("test_agent_files.py", "test_seam_2_schema_names.py"):
            shutil.copy2(NEXT / "tests" / "lint" / name, repo / "tests" / "lint" / name)
        return repo

    def _run_one(self, module, suite_class: str, case: str) -> None:
        loader = unittest.TestLoader()
        suite = loader.loadTestsFromName(case, getattr(module, suite_class))
        result = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
        problems = [str(e) for e in result.errors + result.failures]
        self.assertTrue(result.wasSuccessful(), problems)

    def test_both_spec_reading_files_work_as_after_x3(self):
        with tempfile.TemporaryDirectory(prefix="vsdd-seam2-x3-") as td:
            repo = self._lay_out(Path(td))
            agent_files = _load("vsdd_af_after_x3", repo / "tests" / "lint" / "test_agent_files.py")
            self._run_one(agent_files, "TestSeam2Tables", "test_agent_methods_is_the_spec_table_inverted")
            schema_names = _load("vsdd_sn_after_x3", repo / "tests" / "lint" / "test_seam_2_schema_names.py")
            self._run_one(
                schema_names, "TestSeam2SchemaNames", "test_design_schemas_is_the_spec_schema_table"
            )

    def test_the_agent_tables_collect_with_no_spec_at_all(self):
        with tempfile.TemporaryDirectory(prefix="vsdd-seam2-x8-") as td:
            repo = self._lay_out(Path(td))
            shutil.rmtree(repo / "rewrite")
            agent_files = _load("vsdd_af_after_x8", repo / "tests" / "lint" / "test_agent_files.py")
            self.assertEqual(len(agent_files.AGENT_METHODS), 20)
            self.assertEqual(agent_files.AGENT_METHODS["clerk"], [])


if __name__ == "__main__":
    unittest.main()
