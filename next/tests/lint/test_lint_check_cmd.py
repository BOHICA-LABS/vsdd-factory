"""T1, T2, T3, T4, T6, T7, T8, T9, T28: the command, ruff, design_path, and
the checks of check.py this unit owns (lint.md sections 3.1, 3.3, 6 and 7).

The tier rows run with a stub ``tiers`` table; the refusals run as a child
process, because ``main`` must not raise on them. No test here starts Node.
"""

from __future__ import annotations

import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]

_spec = importlib.util.spec_from_file_location("vsdd_check_cmd", NEXT / "tools" / "check.py")
CK = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(CK)

_sl_spec = importlib.util.spec_from_file_location(
    "vsdd_shipped_lint_cmd", NEXT / "tests" / "lint" / "shipped_lint.py"
)
SL = importlib.util.module_from_spec(_sl_spec)
assert _sl_spec.loader is not None
_sl_spec.loader.exec_module(SL)


def _child(*words: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-B", str(NEXT / "tools" / "check.py"), *words],
        capture_output=True, text=True, timeout=120, cwd=str(NEXT),
        stdin=subprocess.DEVNULL,
    )


def _finding(path: str, code: str, row: int, message: str = "boom") -> dict:
    return {"filename": str(NEXT / path), "code": code, "location": {"row": row}, "message": message}


class TestCommandShape(unittest.TestCase):
    """T1: the refusals as a child process; the tier rows with a stub
    ``tiers``; all tiers run after a failure. The e2e-smoke
    refusals are the smoke branch's: its table is
    ``test_lint_close_cmd.py``'s, and an unknown word still prints
    ``usage: check.py [static | e2e-smoke]`` with exit 2."""

    def test_an_unknown_word_and_a_second_word_are_refused(self):
        for words in (["nope"], ["static", "unit"]):
            result = _child(*words)
            self.assertEqual(result.returncode, 2, words)
            self.assertIn("usage: check.py [static | e2e-smoke]", result.stdout, words)

    def test_the_tier_names_are_no_words_of_the_command(self):
        # WR-lint-4: the usage line names static and e2e-smoke; the `unit` and
        # `workflows` tiers run only in the no-word run (3.1, R1).
        for words in (["unit"], ["workflows"]):
            result = _child(*words)
            self.assertEqual(result.returncode, 2, words)
            self.assertIn("usage: check.py [static | e2e-smoke]", result.stdout, words)

    def test_a_step_that_cannot_measure_is_loud(self):
        # 5.1 row 1: node absent, or a pytest exit that measured nothing, is
        # `FAIL <step>: cannot measure: <why>`, not a bare failure (WR-lint-4).
        from io import StringIO

        def _fake(returncode=None, raise_exc=None):
            def run(*args, **kwargs):
                if raise_exc is not None:
                    raise raise_exc
                return subprocess.CompletedProcess(args, returncode, stdout="[]", stderr="")
            return run

        cases = (
            ("node", CK._run_node_suite, _fake(raise_exc=FileNotFoundError())),
            ("pytest", CK._run_pytest_suite, _fake(2)),
            ("pytest", CK._run_pytest_suite, _fake(5)),
        )
        for name, step, fake in cases:
            original_run = CK.subprocess.run
            CK.subprocess.run = fake
            buffer = StringIO()
            stdout = sys.stdout
            sys.stdout = buffer
            try:
                ok = step() if step is not CK._run_pytest_suite else step(lint=True)
            finally:
                sys.stdout = stdout
                CK.subprocess.run = original_run
            self.assertFalse(ok, name)
            self.assertIn(f"FAIL {name}: cannot measure", buffer.getvalue(), buffer.getvalue())

    def test_a_missing_pytest_module_cannot_measure(self):
        # WR-lint-4: a pytest run that could not start at all is mapped to
        # cannot measure, not to 'the test run failed'.
        from io import StringIO

        def fake_run(*args, **kwargs):
            return subprocess.CompletedProcess(
                args, 1, stdout="runpy: No module named pytest", stderr=""
            )

        original = CK.subprocess.run
        CK.subprocess.run = fake_run
        buffer = StringIO()
        stdout = sys.stdout
        sys.stdout = buffer
        try:
            ok = CK._run_pytest_suite(lint=True)
        finally:
            sys.stdout = stdout
            CK.subprocess.run = original
        self.assertFalse(ok)
        self.assertIn("FAIL pytest: cannot measure: pytest is not installed", buffer.getvalue())

    def test_an_empty_test_glob_cannot_measure(self):
        # WR-lint-4: the node suite's empty-glob guard holds, so an empty
        # test tree is measured as absent, not passed.
        holder = tempfile.TemporaryDirectory(prefix="vsdd-node-globs-")
        self.addCleanup(holder.cleanup)
        root = Path(holder.name)
        (root / "tests" / "workflows").mkdir(parents=True)
        (root / "tests" / "conformance").mkdir(parents=True)
        original = CK.NEXT
        CK.NEXT = root
        try:
            ok = CK._run_node_suite()
        finally:
            CK.NEXT = original
        self.assertFalse(ok)

    def test_git_absent_cannot_measure_for_both_readers(self):
        # WR-lint-4: a missing git is a cannot-measure CheckError in the
        # ignore-rule reader and in version_tagged, not a FileNotFoundError.
        def fake_run(*args, **kwargs):
            raise FileNotFoundError("git: command not found")

        original = CK.subprocess.run
        CK.subprocess.run = fake_run
        try:
            with self.assertRaises(CK.CheckError) as ctx:
                CK.ignored_shipped_files(CK.NEXT, CK.PLUGIN)
        finally:
            CK.subprocess.run = original
        self.assertIn("cannot measure: git is not installed", str(ctx.exception))

        original_run = SL.subprocess.run
        SL.subprocess.run = fake_run
        try:
            with self.assertRaises(SL._check.CheckError) as second:
                SL.version_tagged(CK.NEXT, "1.0.0")
        finally:
            SL.subprocess.run = original_run
        self.assertIn("cannot measure: git is not installed", str(second.exception))

    def test_git_absent_on_the_tag_listing_cannot_measure(self):
        # WR-lint-4: the tag listing of version_tagged carries its own
        # git-absent mapping. A stub that answers the rev-parse and fails the
        # listing reaches it, where the reader-wide stub above stops at the
        # first call; dropping the second mapping fails this test.
        def fake_run(command, **kwargs):
            if "rev-parse" in command:
                return subprocess.CompletedProcess(command, 0, stdout="true\n", stderr="")
            raise FileNotFoundError("git: command not found")

        original = SL.subprocess.run
        SL.subprocess.run = fake_run
        try:
            with self.assertRaises(SL._check.CheckError) as ctx:
                SL.version_tagged(CK.NEXT, "1.0.0")
        finally:
            SL.subprocess.run = original
        self.assertIn("cannot measure: git is not installed", str(ctx.exception))

    def test_children_carry_no_time_limit(self):
        # 3.1: the children have a closed standard input and no time limit
        # (WR-lint-4: the 3600-second pytest ceiling starved a loaded run).
        calls: list = []

        def fake_run(command, **kwargs):
            calls.append(kwargs)
            return subprocess.CompletedProcess(command, 0, stdout="[]", stderr="")

        original = CK.subprocess.run
        CK.subprocess.run = fake_run
        try:
            CK._run_pytest_suite(lint=True)
            CK._run_node_suite()
            CK.ruff_findings()
        finally:
            CK.subprocess.run = original
        self.assertEqual(len(calls), 3, calls)
        for kwargs in calls:
            self.assertNotIn("timeout", kwargs)
            self.assertEqual(kwargs.get("stdin"), subprocess.DEVNULL)

    def test_tier_rows_run_each_after_a_failure(self):
        calls = []

        def ok() -> bool:
            calls.append("ok")
            return True

        def bad() -> bool:
            calls.append("bad")
            return False

        tiers = {"static": bad, "unit": ok, "workflows": ok}
        self.assertEqual(CK.main([], tiers=tiers), 1)
        self.assertEqual(calls, ["bad", "ok", "ok"], "every tier runs, whatever the one before gave")
        self.assertEqual(CK.main(["static"], tiers={"static": ok}), 0)

    def test_stubbed_last_line_names_each_tier(self):
        from io import StringIO

        buffer = StringIO()
        stdout = sys.stdout
        sys.stdout = buffer
        try:
            code = CK.main([], tiers={"static": lambda: False, "unit": lambda: True, "workflows": lambda: True})
        finally:
            sys.stdout = stdout
        self.assertEqual(code, 1)
        self.assertIn("check: static failed, unit passed, workflows passed", buffer.getvalue())

    def test_gen_reference_absent_cannot_measure(self):
        # docs-user 3.4: with the generator missing the step cannot measure
        # and fails, loudly, rather than skipping. NEXT is monkeypatched to
        # an empty directory, so the real generator is not the one measured.
        from io import StringIO

        holder = tempfile.TemporaryDirectory(prefix="vsdd-gen-ref-absent-")
        self.addCleanup(holder.cleanup)
        original = CK.NEXT
        CK.NEXT = Path(holder.name)
        buffer = StringIO()
        stdout = sys.stdout
        sys.stdout = buffer
        try:
            ok = CK._run_gen_reference()
        finally:
            sys.stdout = stdout
            CK.NEXT = original
        self.assertFalse(ok, "a step that cannot measure is a failure")
        self.assertIn(
            "FAIL gen_reference: cannot measure: tools/gen_reference.py is missing",
            buffer.getvalue(),
        )


class TestRuffExamples(unittest.TestCase):
    """T2: D2 worked. The pair passes while its count is at most the table's."""

    def setUp(self):
        self.known = {"tools/build.py": {"F841": 1}}

    def test_clean(self):
        self.assertEqual(CK.ruff_problems([], self.known), [])

    def test_at_the_tables_count(self):
        problems = CK.ruff_problems([_finding("tools/build.py", "F841", 12)], self.known)
        self.assertEqual(problems, [])

    def test_one_more_is_a_problem_naming_the_remedy(self):
        problems = CK.ruff_problems([
            _finding("tools/build.py", "F841", 12),
            _finding("tools/build.py", "F841", 19),
        ], self.known)
        self.assertTrue(problems)
        self.assertTrue(any(p.startswith("ruff: 2 finding(s) outside RUFF_KNOWN") for p in problems))
        self.assertTrue(
            any("uv run --no-sync ruff check --no-cache" in p for p in problems),
            "the message says what to do",
        )
        self.assertTrue(any("tools/build.py:12: F841 boom" in p for p in problems))

    def test_only_the_failing_findings_are_counted_and_listed(self):
        # WR-lint-13: the findings of a pair within its allowance are no part
        # of the count nor of the detail lines; the paths are the root ruff
        # ran on.
        findings = [
            _finding("tools/build.py", "F841", 12),   # the two the table allows
            _finding("tools/build.py", "F841", 19),
            _finding("tools/build.py", "F401", 21),   # a pair the table lacks
        ]
        problems = CK.ruff_problems(findings, {"tools/build.py": {"F841": 2}})
        self.assertTrue(any(p.startswith("ruff: 1 finding(s) outside RUFF_KNOWN") for p in problems), problems)
        self.assertTrue(any("tools/build.py:21: F401 boom" in p for p in problems), problems)
        self.assertFalse(any(":12: F841" in p for p in problems), problems)
        self.assertFalse(any(":19: F841" in p for p in problems), problems)

    def test_the_remedy_run_on_a_scratch_tree(self):
        # T2's remedy, worked: ruff runs on a scratch root, the finding is
        # named by a path relative to that root, and removing the line the
        # message names makes the step pass (message (b)).
        holder = tempfile.TemporaryDirectory(prefix="vsdd-ruff-scratch-")
        self.addCleanup(holder.cleanup)
        root = Path(holder.name)
        for rel in ("plugins/vsdd-factory/py", "tools"):
            (root / rel).mkdir(parents=True)
        bad = root / "plugins" / "vsdd-factory" / "py" / "vsdd" / "spot.py"
        bad.parent.mkdir(parents=True)
        bad.write_text("import os\nx = 1\n", encoding="utf-8")
        (root / "tools" / "placeholder.py").write_text("", encoding="utf-8")
        findings = CK.ruff_findings(root)
        problems = CK.ruff_problems(findings, {}, root=root)
        self.assertTrue(problems, "the scratch finding is outside the empty table")
        self.assertTrue(any(p.startswith("plugins/vsdd-factory/py/vsdd/spot.py") for p in problems), problems)
        bad.write_text("x = 1\n", encoding="utf-8")
        self.assertEqual(CK.ruff_problems(CK.ruff_findings(root), {}, root=root), [])

    def test_fewer_than_the_table_passes(self):
        self.known["tools/build.py"] = {"F841": 3}
        problems = CK.ruff_problems([_finding("tools/build.py", "F841", 12)], self.known)
        self.assertEqual(problems, [])

    def test_a_new_file_is_a_problem(self):
        problems = CK.ruff_problems([_finding("plugins/vsdd-factory/py/vsdd/new.py", "E501", 3)], self.known)
        self.assertTrue(any("new.py: E501 is not in RUFF_KNOWN" in p for p in problems))

    def test_known_table_is_current(self):
        # D18: the table is held current both ways while it is not empty --
        # every finding is a row at its count, and every row is a finding ruff
        # reports at that count. A stale row fails, naming the row to remove.
        findings = CK.ruff_findings()
        counted: dict = {}
        for finding in findings:
            rel = Path(finding["filename"]).relative_to(NEXT).as_posix()
            code = finding["code"]
            counted.setdefault(rel, {})
            counted[rel][code] = counted[rel].get(code, 0) + 1
            self.assertIn(rel, CK.RUFF_KNOWN, f"{rel}: {code} arrived; RUFF_KNOWN must name it")
            self.assertIn(code, CK.RUFF_KNOWN[rel], f"{rel}: {code} arrived; RUFF_KNOWN must name it")
        for rel, codes in CK.RUFF_KNOWN.items():
            for code, count in codes.items():
                self.assertEqual(
                    counted.get(rel, {}).get(code, 0), count,
                    f"RUFF_KNOWN holds {rel}: {count} x {code}, but ruff reports "
                    f"{counted.get(rel, {}).get(code, 0)}: remove the row",
                )


class TestRuffCannotMeasure(unittest.TestCase):
    """T3: 5.1 row 1 -- ruff exiting other than 0 or 1, or printing no JSON
    list, cannot measure."""

    def test_an_exit_beyond_0_and_1(self):
        calls = []

        def fake_run(*args, **kwargs):
            calls.append(args)
            return subprocess.CompletedProcess(args, 2, stdout="", stderr="boom")

        original = CK.subprocess.run
        CK.subprocess.run = fake_run
        try:
            with self.assertRaises(CK.CheckError) as ctx:
                CK.ruff_findings()
        finally:
            CK.subprocess.run = original
        self.assertIn("cannot measure", str(ctx.exception))
        self.assertTrue(calls)

    def test_no_json_list(self):
        original = CK.subprocess.run

        def fake_run(*args, **kwargs):
            return subprocess.CompletedProcess(args, 0, stdout="not a json list", stderr="")

        CK.subprocess.run = fake_run
        try:
            with self.assertRaises(CK.CheckError) as ctx:
                CK.ruff_findings()
        finally:
            CK.subprocess.run = original
        self.assertIn("cannot measure", str(ctx.exception))


class TestDesignPath(unittest.TestCase):
    """T6: the first home that holds the file wins; neither home is loud."""

    def setUp(self):
        holder = tempfile.TemporaryDirectory(prefix="vsdd-design-path-")
        self.addCleanup(holder.cleanup)
        self.tmp = Path(holder.name)
        self.first = self.tmp / "design"
        self.second = self.tmp / "spec"
        self.first.mkdir()
        self.second.mkdir()

    def test_the_first_home_wins(self):
        (self.first / "tables").mkdir()
        (self.second / "tables").mkdir()
        (self.first / "tables" / "x.toml").write_text("a = 1\n")
        (self.second / "tables" / "x.toml").write_text("a = 2\n")
        found = CK.design_path("tables/x.toml", (self.first, self.second))
        self.assertEqual(found.read_text(), "a = 1\n")

    def test_the_second_home_when_the_first_is_silent(self):
        (self.second / "tables").mkdir()
        (self.second / "tables" / "x.toml").write_text("a = 2\n")
        found = CK.design_path("tables/x.toml", (self.first, self.second))
        self.assertEqual(found.read_text(), "a = 2\n")

    def test_neither_home_is_loud(self):
        with self.assertRaises(CK.CheckError) as ctx:
            CK.design_path("tables/none.toml", (self.first, self.second))
        self.assertIn("cannot measure: the design file tables/none.toml is in neither "
                      "next/tests/design nor rewrite/spec", str(ctx.exception))

    def test_the_default_homes_are_the_promised_pair(self):
        # WR-lint-9: the order is the design's -- next/tests/design first,
        # rewrite/spec second. WR-lint-C1-2: which spec home answers is the
        # layout's business, before and after cutover step X3.
        self.assertEqual(CK.DESIGN_DIRS, (CK.NEXT / "tests" / "design", CK.SPEC_DIR))
        self.assertIn(
            CK.SPEC_DIR,
            (CK.NEXT.parent / "rewrite" / "spec", CK.NEXT / "rewrite" / "spec"),
        )
        holding = [
            home / "tables" / "methods.toml"
            for home in CK.DESIGN_DIRS
            if (home / "tables" / "methods.toml").is_file()
        ]
        self.assertTrue(holding, "the design's methods table is in a home")
        self.assertEqual(CK.design_path("tables/methods.toml"), holding[0])

    def test_the_layout_after_step_x3(self):
        # After the promotion the repository root is next/'s parent gone: the
        # spec is a child of the root, and the default homes find it.
        self.assertTrue(CK.design_path("tables/methods.toml").is_file())

    def test_a_built_x3_layout_answers_the_spec_beside_it(self):
        # WR-lint-9, the X3 layout built: next/'s files at the top of a root,
        # rewrite/spec beside them, no next/ in sight. Loaded from there,
        # SPEC_DIR and design_path answer under <root>/rewrite/spec.
        import shutil as _shutil

        holder = tempfile.TemporaryDirectory(prefix="vsdd-x3-layout-")
        self.addCleanup(holder.cleanup)
        root = Path(holder.name) / "repo"
        (root / "tools").mkdir(parents=True)
        (root / "rewrite" / "spec" / "tables").mkdir(parents=True)
        _shutil.copy(NEXT / "tools" / "check.py", root / "tools" / "check.py")
        (root / "rewrite" / "spec" / "tables" / "methods.toml").write_text(
            "# the design's table\n", encoding="utf-8"
        )
        spec = importlib.util.spec_from_file_location("vsdd_check_x3", root / "tools" / "check.py")
        x3 = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(x3)
        # the module resolves its own root (macOS answers /var for
        # /private/var), so the comparison resolves the fixture's too
        self.assertEqual(x3.SPEC_DIR, root.resolve() / "rewrite" / "spec")
        self.assertEqual(
            x3.design_path("tables/methods.toml"),
            root.resolve() / "rewrite" / "spec" / "tables" / "methods.toml",
        )
        # the layout's premise: nothing was copied under next/
        self.assertFalse((root / "next").exists())


class TestRegisteredChecksReturnNone(unittest.TestCase):
    """T7, SL1-35: every registered check is a declaration."""

    def test_registered_checks_return_none(self):
        import typing

        for fn in CK.REGISTRY:
            with self.subTest(check=fn.__name__):
                hints = typing.get_type_hints(fn)
                self.assertIs(hints.get("return"), type(None),
                              f"{fn.__name__} must be annotated -> None")


class TestMcpValues(unittest.TestCase):
    """T8, D11: each env or headers string is a declared ${user_config...},
    exactly, alone or after 'Bearer '; the args flag and the Playwright env
    clause hold (WR-lint-6)."""

    def _servers(self, env=None, headers=None, args=None):
        return {"playwright": {"env": env or {}, "headers": headers or {}, "args": list(args or [])}}

    def test_alone_and_bearer_forms_pass(self):
        servers = {
            "a": {"headers": {"Authorization": "Bearer ${user_config.tavily_api_key}"}},
            "b": {"env": {"KEY": "${user_config.context7_api_key}"}},
        }
        self.assertEqual(CK.mcp_value_problems(servers, {"tavily_api_key", "context7_api_key"}), [])

    def test_an_undeclared_key_is_a_problem(self):
        problems = CK.mcp_value_problems(self._servers(env={"KEY": "${user_config.nope}"}), set())
        self.assertTrue(any("nope" in p for p in problems))

    def test_a_literal_value_is_a_problem(self):
        problems = CK.mcp_value_problems(self._servers(headers={"K": "hunter2"}), set())
        self.assertTrue(any("literal value" in p for p in problems))

    def test_values_that_only_look_like_substitutions_are_problems(self):
        # WR-lint-6: an upper-case key, a tail inside the value, an empty key
        # and a double space after Bearer are each refused.
        for value in ("${user_config.UNDECLARED}", "${user_config.a}hunter2}", "${user_config.}", "Bearer  ${user_config.a}"):
            with self.subTest(value=value):
                problems = CK.mcp_value_problems(self._servers(headers={"K": value}), {"a"})
                self.assertTrue(problems, value)

    def test_the_args_flag_clause_is_in_the_reading(self):
        problems = CK.mcp_value_problems(self._servers(args=["-y", "--allow-unrestricted-file-access"]), set())
        self.assertTrue(any("--allow-unrestricted-file-access" in p for p in problems), problems)
        clean = CK.mcp_value_problems(self._servers(args=["-y", "@playwright/mcp@1.0.0"]), set())
        self.assertEqual(clean, [])

    def test_the_playwright_env_clause_holds(self):
        problems = CK.mcp_value_problems(
            self._servers(env={"PLAYWRIGHT_MCP_ALLOW_UNRESTRICTED_FILE_ACCESS": "${user_config.a}"}),
            {"a"},
        )
        self.assertTrue(any("PLAYWRIGHT_MCP_ALLOW_UNRESTRICTED_FILE_ACCESS" in p for p in problems))


class TestPolicyReadsTheCode(unittest.TestCase):
    """T9, GG-3: the person-only and governed constants are read from the code
    that enforces them; a patched HUMAN_ONLY moves the check."""

    def test_constants_come_from_the_code(self):
        constants = CK.policy_constants()
        sys.path.insert(0, str(CK.PLUGIN / "py"))
        from vsdd.rules.gate_guard import HUMAN_ONLY
        from vsdd.rules.merge_guard import GOVERNED

        self.assertEqual(set(constants["HUMAN_ONLY"]), set(HUMAN_ONLY))
        self.assertEqual(set(constants["GOVERNED"]), set(GOVERNED))

    def test_status_in_a_patched_human_only_fails_the_check(self):
        sys.path.insert(0, str(CK.PLUGIN / "py"))
        from vsdd.rules import gate_guard

        original = gate_guard.HUMAN_ONLY
        # 'path' is a granted [callers] subcommand: making it person-only must
        # fail the shipped tables' consistency, whoever reads the code.
        gate_guard.HUMAN_ONLY = tuple(original) + ("path",)
        try:
            with self.assertRaises(CK.CheckError) as ctx:
                CK.policy_tables_are_consistent()
        finally:
            gate_guard.HUMAN_ONLY = original
        self.assertIn("person-only", str(ctx.exception))

    def test_policy_tests_read_the_code(self):
        # The GG-3 half of the replay's resolution of tests/unit/test_policy.py:
        # the policy test binds HUMAN_ONLY and GOVERNED through the rule
        # modules at import time (STACK-lint-2), so a constant patched in the
        # code reaches a fresh import of it. With the design's spec-table
        # binding put back, the fresh module lacks the patched entries.
        sys.path.insert(0, str(CK.PLUGIN / "py"))
        from vsdd.rules import gate_guard, merge_guard

        original = (gate_guard.HUMAN_ONLY, merge_guard.GOVERNED)
        gate_guard.HUMAN_ONLY = tuple(original[0]) + ("path",)
        merge_guard.GOVERNED = tuple(original[1]) + ("nope",)
        try:
            spec = importlib.util.spec_from_file_location(
                "policy_test_fresh", NEXT / "tests" / "unit" / "test_policy.py"
            )
            module = importlib.util.module_from_spec(spec)
            assert spec.loader is not None
            spec.loader.exec_module(module)
        finally:
            gate_guard.HUMAN_ONLY, merge_guard.GOVERNED = original
        self.assertIn("path", module.HUMAN_ONLY)
        self.assertIn("nope", module.GOVERNED)


class TestShellSources(unittest.TestCase):
    """T28, D13: every regular *.sh under the plugin and every regular file of
    bin/, sorted; none: cannot measure; odd names are listed whole."""

    def test_derived_sources(self):
        with tempfile.TemporaryDirectory(prefix="vsdd-shell-sources-") as td:
            plugin = Path(td) / "plugin"
            for rel, text in (
                ("py/a b/ö.sh", "#!/bin/sh\necho hi\n"),
                ("bin/vsdd", "#!/bin/sh\n"),
                ("bin/x", "text\n"),
                ("py/readme.txt", "not a shell source\n"),
            ):
                path = plugin / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
            sources = CK.shell_sources(plugin)
            names = [p.relative_to(plugin).as_posix() for p in sources]
            self.assertEqual(names, ["bin/vsdd", "bin/x", "py/a b/ö.sh"])

    def test_no_source_is_loud(self):
        with tempfile.TemporaryDirectory(prefix="vsdd-shell-sources-") as td:
            with self.assertRaises(CK.CheckError) as ctx:
                CK.shell_sources(Path(td))
        self.assertIn("cannot measure", str(ctx.exception))

    def test_the_real_tree(self):
        names = [p.relative_to(CK.PLUGIN).as_posix() for p in CK.shell_sources()]
        # py/vsdd/doctor/shim.sh is doctor's (T1, WR-doctor-C1-1)
        self.assertEqual(names, ["bin/vsdd", "py/find-root.sh", "py/launch.sh",
                                 "py/vsdd/doctor/shim.sh"])

    def test_a_bash_shebang_fails_shell_syntax(self):
        # WR-lint-9: the shebang clause is held through the check itself, with
        # the sources patched, not by reimplementing the clause in the test.
        with tempfile.TemporaryDirectory(prefix="vsdd-shell-shebang-") as td:
            root = Path(td) / "plugin"
            (root / "py").mkdir(parents=True)
            (root / "bin").mkdir()
            good = root / "py" / "good.sh"
            good.write_text("#!/bin/sh\necho hi\n", encoding="utf-8")
            bad = root / "bin" / "bad"
            bad.write_text("#!/bin/bash\necho hi\n", encoding="utf-8")
            original = CK.shell_sources
            CK.shell_sources = lambda *args, **kwargs: [good, bad]
            try:
                with self.assertRaises(CK.CheckError) as ctx:
                    CK.shell_syntax()
            finally:
                CK.shell_sources = original
            self.assertIn("must be POSIX sh", str(ctx.exception))

    def test_a_well_formed_source_passes_shell_syntax(self):
        with tempfile.TemporaryDirectory(prefix="vsdd-shell-shebang-ok-") as td:
            root = Path(td) / "plugin"
            root.mkdir()
            good = root / "good.sh"
            good.write_text("#!/bin/sh\necho hi\n", encoding="utf-8")
            original = CK.shell_sources
            CK.shell_sources = lambda *args, **kwargs: [good]
            try:
                CK.shell_syntax()
            finally:
                CK.shell_sources = original
