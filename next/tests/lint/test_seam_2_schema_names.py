"""The schema name sets of wave 2's seam 2 (wave-2 ORDER.md section 3, items 1
to 3): the build's two sets partition the check's one list, the list is the
design's schema table under rewrite/spec/schemas/, the mapping problems are
one-sided, and the relayed-output check skips a name no unit ships yet.
Holds DESIGN_SCHEMAS to the spec files, and the single-source check to a copy,
so the break item 2 names is caught (SEAM2-2, seam-2-C1-1).

On CI-F2's list of tests that read rewrite/spec: the spec read resolves
through ``check.design_path`` (seam-2-C1-3), which survives the promotion (X3
moves ``next/*`` to the root) so that only this test, never the module import,
touches the spec.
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
PLUGIN = NEXT / "plugins" / "vsdd-factory"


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
        # No literal count (seam-2-C1-1): the set equality holds the list to the
        # design's table, and spec_lint's registry counts the spec's schemas.
        # A schema added by the remedy of schemas_are_the_single_source's
        # message passes here without an edit.
        spec_names = {p.name for p in check_mod.design_path("schemas").glob("*.schema.json")}
        self.assertEqual(set(check_mod.DESIGN_SCHEMAS), spec_names)

    def test_the_real_tree_maps_cleanly(self):
        self.assertEqual(build_mod._mapping_problems(), [])

    def test_the_survey_config_requires_every_member_it_names(self):
        """The relay rule one level down (ORCH-205): the survey's ``config``
        carries members the scripts read through the relayed answer, so
        ``required`` equals ``properties`` there as the relayed-output rule
        holds at the root."""
        schema = json.loads((PLUGIN / "schemas" / "survey.schema.json").read_text(encoding="utf-8"))
        config = schema["properties"]["config"]
        assert sorted(config["required"]) == sorted(config["properties"]), (
            "survey.schema.json: the config's members are required whole "
            f"(missing from required: {sorted(set(config['properties']) - set(config['required']))})"
        )

    def test_the_clone_schema_copies_agree_in_content(self):
        """The design copy and the shipped copy of the clone schema are equal
        in content (sorted-JSON compare): a key the shipped aside item gains
        stands in the spec copy in the same round, the practice of the earlier
        key additions (c6d322858, 112cc6687). Red on the mark c22a2c17
        (2026-12-06), where the shipped `removed` was present and the spec copy
        lacked it; green on the base 4b3f6845, where both copies lacked it
        (co-final-product-112-C1-1): the record page names the field through
        [[schema:clone]], whose copy did not list it."""
        shipped = json.loads((PLUGIN / "schemas" / "clone.schema.json").read_text(encoding="utf-8"))
        design = json.loads(
            check_mod.design_path("schemas/clone.schema.json").read_text(encoding="utf-8")
        )
        self.assertEqual(
            json.dumps(design, sort_keys=True),
            json.dumps(shipped, sort_keys=True),
            "rewrite/spec/schemas/clone.schema.json and the shipped "
            "next/plugins/vsdd-factory/schemas/clone.schema.json drifted",
        )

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
        # CI-F2: the spec's own children, read through the checker's
        # design_path -- the whole-spec copytree is gone with the promotion.
        for name in ("tables", "schemas"):
            shutil.copytree(check_mod.design_path(name), repo / "rewrite" / "spec" / name)
        for name in ("build.py", "check.py"):
            shutil.copy2(NEXT / "tools" / name, repo / "tools" / name)
        shutil.copy2(NEXT / "tests" / "lint" / "roster.toml", repo / "tests" / "lint" / "roster.toml")
        for name in ("test_agent_files.py", "test_seam_2_schema_names.py"):
            shutil.copy2(NEXT / "tests" / "lint" / name, repo / "tests" / "lint" / name)
        # The agent-files module reads shipped_lint (E1 and E2), whose module
        # reads the dead-words table at import (seam-2-C1-3).
        shutil.copy2(NEXT / "tests" / "lint" / "shipped_lint.py", repo / "tests" / "lint" / "shipped_lint.py")
        shutil.copy2(NEXT / "tests" / "lint" / "dead-words.toml", repo / "tests" / "lint" / "dead-words.toml")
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
