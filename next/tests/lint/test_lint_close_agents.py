"""T19: the per-method rows in one table, and the reviewer decision by the
heading alone (lint-close D11, D12; lint-close.md section 7).

``agents::rows`` -- ``test_agent_files``' tables cover the methods on disk:
a method whose ``## Finish`` names ``gate red``, ``gate green`` or ``gate
demo`` has that row in ``METHOD_GATE`` and no other method has one; every
row's method, and every data schema a row names, has its file; every method
of the agent units' sets has its rows. ``agents::views`` -- the six agent
lints read those tables: their row constants equal their readings of
``AF``, no call under ``tests/lint`` borrows an ``AF`` table's rows (a
``patch`` in any spelling, a monkeypatch, read from the syntax tree),
``_under_rows`` and ``_tools_in_order`` are gone, and a method file with
``##`` sections between ``## Steps`` and ``## Do not`` reads.
``agents::tools_order`` -- ``AF.tools_expected`` is the one expansion, in
order. ``agents::quoted_kept`` -- ``TestQuotedToolsLines`` stays over every
agent file (L2-c2-b6-fix-1). ``agents::findings`` -- tables/methods.toml's
``findings = true`` marks exactly the methods whose data schema has a
``findings`` property, and their owners carry ``## Severity``.
``agents::severity`` -- the rostered reviewers carry the heading, and
``is_reviewer`` decides by it alone.
"""

from __future__ import annotations

import ast
import importlib.util
import inspect
import re
import tomllib
import unittest
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"
LINT = NEXT / "tests" / "lint"


def _load(name: str, relative: str):
    spec = importlib.util.spec_from_file_location(name, NEXT / relative)
    module = importlib.util.module_from_spec(spec)
    assert spec is not None and spec.loader is not None
    spec.loader.exec_module(module)
    return module


AF = _load("vsdd_af_close", "tests/lint/test_agent_files.py")
BD = _load("vsdd_build_close", "tools/build.py")
CK = _load("vsdd_check_agents_close", "tools/check.py")

#: The four per-method tables and the tables they are read with.
AF_TABLES = ("METHOD_GATE", "METHOD_DATA", "BUILDER_METHODS", "COMMITTING_METHODS",
             "AGENT_METHODS", "METHOD_OWNERS", "AGENT_TOOL_SETS")
UL_FILES = (
    "test_agents_analysis_files.py", "test_agents_architect_files.py", "test_agents_builders.py",
    "test_agents_product_files.py", "test_agents_reviewers_files.py", "test_agents_support_files.py",
)
GATE_NAMED = re.compile(r"\bgate (red|green|demo)\b")

#: The calls that borrow a table's rows for a while, by the last parts of
#: their dotted names: ``mock.patch`` and ``patch`` imported by name, with
#: ``.dict``, ``.object`` and ``.multiple``; and monkeypatch's (or the
#: built-in's) ``setattr``, ``setitem``, ``delattr`` and ``delitem``
#: (WR-lint-close-2).
PATCHING_TAILS = (
    ("patch",), ("patch", "dict"), ("patch", "object"), ("patch", "multiple"),
    ("setattr",), ("setitem",), ("delattr",), ("delitem",),
)


def _dotted(node: ast.AST) -> tuple[str, ...]:
    """The dotted name of a call's function, as its parts; ``()`` for any
    other expression (a call's result, a subscript)."""
    if isinstance(node, ast.Name):
        return (node.id,)
    if isinstance(node, ast.Attribute):
        inner = _dotted(node.value)
        return inner + (node.attr,) if inner else ()
    return ()


def _names_a_table(node: ast.AST) -> str | None:
    """The AF table an argument names: an attribute or a bare name of one, or
    a string naming one, whole or as its last dotted part."""
    if isinstance(node, ast.Attribute) and node.attr in AF_TABLES:
        return node.attr
    if isinstance(node, ast.Name) and node.id in AF_TABLES:
        return node.id
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        last = node.value.rsplit(".", 1)[-1]
        if last in AF_TABLES:
            return last
    return None


def af_patch_problems(texts: dict[str, str]) -> list[str]:
    """Every call in the given sources that borrows an AF table's rows (D11:
    every ``mock.patch`` of an ``AF`` table goes, and ``_under_rows`` with
    it): a call whose function's dotted name ends in one of
    ``PATCHING_TAILS`` and one of whose arguments, positional or keyword, or
    a keyword's own name, names a table of ``AF_TABLES``. Read from the
    syntax tree, so a call spread over lines, ``patch`` imported by name and
    a monkeypatch of a table are each named, with the file and the line
    (WR-lint-close-2). A helper that ran a lint under borrowed rows,
    ``_under_rows``, ``_tools_in_order`` or ``_tools_expected``, is named by
    its definition."""
    found: list[str] = []
    for name, text in sorted(texts.items()):
        tree = ast.parse(text, filename=name)
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in (
                "_under_rows", "_tools_in_order", "_tools_expected"
            ):
                found.append(f"{name}:{node.lineno}: defines {node.name}")
            if not isinstance(node, ast.Call):
                continue
            dotted = _dotted(node.func)
            if not any(dotted[-len(tail):] == tail for tail in PATCHING_TAILS):
                continue
            named = [_names_a_table(argument) for argument in node.args]
            named += [_names_a_table(keyword.value) for keyword in node.keywords]
            named += [keyword.arg for keyword in node.keywords if keyword.arg in AF_TABLES]
            tables = sorted({table for table in named if table})
            if tables:
                found.append(f"{name}:{node.lineno}: {'.'.join(dotted)} borrows the rows of {', '.join(tables)}")
    return found


def _methods() -> dict:
    return {path.stem: path.read_text(encoding="utf-8") for path in sorted((PLUGIN / "methods").glob("*.md"))}


def _agents() -> dict:
    return {path.stem: path.read_text(encoding="utf-8") for path in sorted((PLUGIN / "agents").glob("*.md"))}


def gate_row_problems(methods: dict, gates: dict) -> list[str]:
    """The closing gate of a method's ``## Finish`` and its ``METHOD_GATE``
    row agree both ways: a method that names a builder gate has that row,
    and a row with a gate is a method that names it."""
    problems: list[str] = []
    for name, text in sorted(methods.items()):
        named = set(GATE_NAMED.findall(AF.section(text, "## Finish")))
        row = gates.get(name)
        if row is None and named:
            problems.append(f"methods/{name}.md names gate {sorted(named)} and METHOD_GATE has no row for it")
        elif row is not None and named != {row}:
            problems.append(f"METHOD_GATE says {name} closes with gate {row}; its ## Finish names {sorted(named)}")
    return problems


class TestRows(unittest.TestCase):
    """T19 :: agents::rows (D11)."""

    def test_rows(self):
        methods = _methods()
        self.assertEqual(gate_row_problems(methods, AF.METHOD_GATE), [])
        rows = set(AF.METHOD_GATE) | set(AF.METHOD_DATA) | set(AF.BUILDER_METHODS) | set(AF.COMMITTING_METHODS)
        self.assertEqual(sorted(rows - set(methods)), [], "a row of a method with no file")
        for name, schemas in AF.METHOD_DATA.items():
            for schema in schemas:
                self.assertTrue((PLUGIN / "schemas" / f"{schema}.schema.json").is_file(), (name, schema))
        self.assertLessEqual(AF.COMMITTING_METHODS, AF.BUILDER_METHODS)
        # Every builder commits but demo, whose evidence the tool commits.
        self.assertEqual(AF.BUILDER_METHODS - AF.COMMITTING_METHODS, {"demo"})
        self.assertEqual(AF.method_file_problems(methods), [])

    def test_the_agent_units_sets_have_their_rows(self):
        builders = _load("vsdd_ul_builders_close", "tests/lint/test_agents_builders.py")
        support = _load("vsdd_ul_support_close", "tests/lint/test_agents_support_files.py")
        architect = _load("vsdd_ul_architect_close", "tests/lint/test_agents_architect_files.py")
        reviewers = _load("vsdd_ul_reviewers_close", "tests/lint/test_agents_reviewers_files.py")
        product = _load("vsdd_ul_product_close", "tests/lint/test_agents_product_files.py")
        for name in builders.TEN:
            self.assertIn(name, AF.METHOD_GATE, name)
            self.assertIn(name, AF.BUILDER_METHODS, name)
        for name in support.SUPPORT_NAMES:
            self.assertIn(name, AF.METHOD_GATE, name)
            self.assertIn(name, AF.METHOD_DATA, name)
        for name in architect.WRITERS + ("decompose", "story", "delta-analysis"):
            self.assertIn("fix-data" if name != "delta-analysis" else "delta-data", AF.METHOD_DATA[name], name)
        for name in reviewers.TWELVE:
            self.assertIn(name, AF.METHOD_DATA, name)
        for name in product.WRITING_METHODS:
            self.assertIn("fix-data", AF.METHOD_DATA[name], name)


class TestViews(unittest.TestCase):
    """T19 :: agents::views (D11)."""

    def test_views(self):
        builders = _load("vsdd_ul_builders_views", "tests/lint/test_agents_builders.py")
        support = _load("vsdd_ul_support_views", "tests/lint/test_agents_support_files.py")
        architect = _load("vsdd_ul_architect_views", "tests/lint/test_agents_architect_files.py")
        reviewers = _load("vsdd_ul_reviewers_views", "tests/lint/test_agents_reviewers_files.py")
        self.assertEqual(builders.GATES, {name: AF.METHOD_GATE[name] for name in builders.TEN})
        self.assertEqual(builders.DATAS, {n: AF.METHOD_DATA[n] for n in builders.TEN if n in AF.METHOD_DATA})
        for name, row in support.SUPPORT_METHODS.items():
            self.assertEqual(row["gate"], AF.METHOD_GATE[name], name)
            self.assertEqual(row["data"], AF.METHOD_DATA[name][0], name)
            self.assertEqual(row["commits"], name in AF.COMMITTING_METHODS, name)
            self.assertEqual([row["agent"]], AF.METHOD_OWNERS[name], name)
        for name, schemas in architect.DATA_SCHEMAS.items():
            self.assertEqual(list(schemas), AF.METHOD_DATA[name], name)
        self.assertEqual(
            set(reviewers.DATA_SCHEMAS), {s for name in reviewers.TWELVE for s in AF.METHOD_DATA[name]}
        )

    def test_no_lint_patches_an_af_table(self):
        """No call that borrows an ``AF`` table's rows, and neither helper
        that ran a lint under borrowed rows, stands in any file of
        ``tests/lint``."""
        texts = {
            path.name: path.read_text(encoding="utf-8")
            for path in sorted(LINT.glob("*.py"))
            if path.name != Path(__file__).name
        }
        self.assertTrue(texts)
        self.assertEqual(af_patch_problems(texts), [])

    #: One fixture a form the line regex of the first build missed, and the
    #: one it read (WR-lint-close-2); each under the name of its form.
    PATCH_FORMS = {
        "one-line.py": (
            "from unittest import mock\n"
            "def test_x():\n"
            "    with mock.patch.dict(af.METHOD_GATE, {'x': 'green'}):\n"
            "        pass\n"
        ),
        "multi-line.py": (
            "from unittest import mock\n"
            "def test_x():\n"
            "    with mock.patch.dict(\n"
            "        af.METHOD_GATE, {'x': 'green'}\n"
            "    ):\n"
            "        pass\n"
        ),
        "imported-patch.py": (
            "from unittest.mock import patch\n"
            "def test_x():\n"
            "    with patch.dict(af.METHOD_DATA, {'x': ['review-data']}):\n"
            "        pass\n"
        ),
        "monkeypatch-setitem.py": (
            "def test_x(monkeypatch):\n"
            "    monkeypatch.setitem(af.METHOD_GATE, 'x', 'green')\n"
        ),
        "monkeypatch-setattr.py": (
            "def test_x(monkeypatch):\n"
            "    monkeypatch.setattr(af, 'BUILDER_METHODS', frozenset())\n"
        ),
        "patch-by-string.py": (
            "from unittest import mock\n"
            "def test_x():\n"
            "    with mock.patch('vsdd_af.COMMITTING_METHODS', frozenset()):\n"
            "        pass\n"
        ),
    }

    def test_each_form_of_a_borrowed_table_is_named(self):
        for name, text in self.PATCH_FORMS.items():
            problems = af_patch_problems({name: text})
            self.assertEqual(len(problems), 1, (name, problems))
            self.assertTrue(problems[0].startswith(f"{name}:"), (name, problems))

    def test_a_patch_of_another_name_is_not_named(self):
        text = (
            "from unittest import mock\n"
            "def test_x(monkeypatch):\n"
            "    monkeypatch.setattr(mod, 'PLUGIN', None)\n"
            "    with mock.patch(f'{__name__}.METHODS', []):\n"
            "        pass\n"
            "    rows = af.METHOD_GATE.get('tdd')\n"
        )
        self.assertEqual(af_patch_problems({"other.py": text}), [])

    def test_a_method_file_with_sections_between_steps_and_do_not_reads(self):
        """The view reads a method file by its headings: the two sections
        this wave adds between ``## Steps`` and ``## Do not`` (``## Feature
        flags``, ``## Commits made by hand``) keep its frame clean."""
        methods = _methods()
        flagged = [name for name, text in methods.items() if "\n## Feature flags\n" in text]
        by_hand = [name for name, text in methods.items() if "\n## Commits made by hand\n" in text]
        self.assertTrue(flagged and by_hand, "no shipped method carries the two sections: the case is unread")
        self.assertEqual(AF.method_file_problems({name: methods[name] for name in flagged + by_hand}), [])
        name = flagged[0]
        both = methods[name].replace(
            "## Do not", "## Feature flags\nA flag line.\n\n## Commits made by hand\nA hand line.\n\n## Do not", 1
        )
        self.assertEqual(AF.method_file_problems({name: both}), [])
        broken = methods[name].replace("## Steps", "## Stepz", 1)
        self.assertTrue(any("## Steps" in p for p in AF.method_file_problems({name: broken})))


class TestToolsOrder(unittest.TestCase):
    """T19 :: agents::tools_order (WR-agents-reviewers-C1-3)."""

    def test_tools_order(self):
        for name, text in _agents().items():
            self.assertEqual(AF._frontmatter_tools(text), AF.tools_expected(AF.AGENT_TOOL_SETS[name]), name)
        self.assertEqual(AF.tools_expected(["SET_NO_BRANCH_KNOWS"]), ["SET_NO_BRANCH_KNOWS"])
        self.assertEqual(AF.tools_expected(["READ", "VSDD"]), ["Read", "Grep", "Glob", "Bash"])
        self.assertFalse(hasattr(AF, "_tools_expected"), "the set-returning copy is gone")


class TestQuotedKept(unittest.TestCase):
    """T19 :: agents::quoted_kept (L2-c2-b6-fix-1): the quoted-tools check
    stays over every agent file on disk."""

    def test_quoted_kept(self):
        support = _load("vsdd_ul_support_quoted", "tests/lint/test_agents_support_files.py")
        case = support.TestQuotedToolsLines
        source = inspect.getsource(case.test_every_agent_file_parses_and_quotes_an_mcp_name)
        self.assertIn('(PLUGIN / "agents").glob("*.md")', source, "the check reads every agent file")
        result = unittest.TestResult()
        case("test_every_agent_file_parses_and_quotes_an_mcp_name").run(result)
        self.assertTrue(result.wasSuccessful(), result.failures + result.errors)


class TestFindings(unittest.TestCase):
    """T19 :: agents::findings (D12, WB-prelude-4)."""

    def test_findings(self):
        table = tomllib.loads(CK.design_path("tables/methods.toml").read_text(encoding="utf-8"))
        marked = {row["name"] for row in table["method"] if row.get("findings") is True}
        stray = sorted(row["name"] for row in table["method"] if "findings" in row and row["findings"] is not True)
        self.assertEqual(stray, [], "the column is findings = true or absent")
        self.assertEqual(marked, AF.findings_methods(), "findings = true is the data schema's findings property")
        self.assertTrue(marked)
        self.assertEqual(AF.severity_problems(_agents()), [])

    def test_the_design_is_read_through_the_checker_itself(self):
        """WR-lint-close-8 (4): the methods table is read by ``tools/check.py``'s
        ``design_path``, the checker loaded here by path -- never reached
        through private names of another lint module."""
        source = inspect.getsource(TestFindings)
        self.assertNotIn("AF." + "_shipped_lint", source)
        self.assertIs(CK.design_path("tables/methods.toml").is_file(), True)

    def test_an_owner_without_the_heading_is_named(self):
        agents = _agents()
        owner = AF.METHOD_OWNERS[sorted(AF.findings_methods())[0]][0]
        agents[owner] = agents[owner].replace("\n## Severity\n", "\n## Severity levels\n", 1)
        problems = AF.severity_problems(agents)
        self.assertTrue(any(f"agents/{owner}.md" in p and "## Severity" in p for p in problems), problems)

    def test_the_heading_is_read_by_the_builds_predicate(self):
        """WR-lint-close-8 (3): the heading is the one the build stamps by,
        read by ``tools/build.py``'s own predicate, never a copy -- the
        decision of the build turned off, every owner is named."""
        from unittest import mock

        agents = _agents()
        self.assertEqual(AF.severity_problems(agents), [])
        with mock.patch.object(AF._build, "_has_severity_heading", lambda text: False):
            problems = AF.severity_problems(agents)
        owners = {owner for method in AF.findings_methods() for owner in AF.METHOD_OWNERS.get(method, [])}
        self.assertTrue(owners)
        self.assertEqual({p.split(".md:", 1)[0].removeprefix("agents/") for p in problems}, owners, problems)


class TestSeverity(unittest.TestCase):
    """T19 :: agents::severity (D12): no stamp changes when the tier clause
    goes, for every rostered reviewer carries the heading; the decision is
    the heading's alone."""

    ROSTER = {"tiers": {"reviewer": {"model": "opus"}}, "agents": {"adversary": "reviewer", "clerk": "clerk"}}

    def test_severity(self):
        roster = tomllib.loads((LINT / "roster.toml").read_text(encoding="utf-8"))
        reviewers = sorted(name for name, tier in roster["agents"].items() if tier == "reviewer")
        self.assertTrue(reviewers)
        agents = _agents()
        for name in reviewers:
            self.assertIn("## Severity", agents[name].splitlines(), f"agents/{name}.md")
            self.assertTrue(BD.is_reviewer(name, roster, agents[name]), name)

    def test_is_reviewer_by_the_heading_alone(self):
        self.assertFalse(BD.is_reviewer("adversary", self.ROSTER, "no heading here\n"))
        self.assertTrue(BD.is_reviewer("clerk", self.ROSTER, "## Severity\n"))
        self.assertTrue(BD.is_reviewer("someone", self.ROSTER, "---\nmodel: opus\n---\n"))
        self.assertFalse(BD.is_reviewer("someone", self.ROSTER, "---\nmodel: sonnet\n---\n"))


if __name__ == "__main__":
    unittest.main()
