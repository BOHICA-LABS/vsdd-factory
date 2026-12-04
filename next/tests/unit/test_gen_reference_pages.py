"""Unit tests for tools/gen_reference.py: the readers of the six sources,
the page text, and everything the generator refuses (docs-user-1 plan 5.1,
5.4; every case named in the plan's section 7 lives here).

The module loads the generator by path once (it is a tool, not a package);
its `render` keyword form is what most cases reach the code through.
"""

from __future__ import annotations

import importlib.util
import json
import unittest
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"

_spec = importlib.util.spec_from_file_location("vsdd_gen_reference", NEXT / "tools" / "gen_reference.py")
GR = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(GR)


def _meta_script(body_lines: list[str]) -> str:
    return "\n".join(body_lines) + "\n"


class TestMetaCases(unittest.TestCase):
    """gp::meta_cases: the layout grammar of a workflow script's meta (5.4),
    worked from build.py's layout rule."""

    def test_one_line_and_several_and_double_quotes(self):
        one = _meta_script([
            "export const meta = {",
            "  name: \"x\",",
            "  description: 'a job',",
            "  phases: [],",
            "}",
        ])
        meta = GR.read_meta(one, "one.js")
        self.assertEqual(meta["name"], "x")
        self.assertEqual(meta["description"], "a job")
        self.assertEqual(meta["whenToUse"], "")
        self.assertEqual(meta["phases"], [])

        several = _meta_script([
            "export const meta = {",
            "  name: 'x',",
            "  description: 'a job',",
            "  whenToUse: 'when needed.',",
            "  phases: [",
            "    { title: 'A' }, { title: 'B' },",
            "    { title: 'C' },",
            "  ],",
            "}",
        ])
        meta = GR.read_meta(several, "many.js")
        self.assertEqual(meta["phases"], ["A", "B", "C"])
        self.assertEqual(meta["whenToUse"], "when needed.")

    def test_phases_on_one_line(self):
        text = _meta_script([
            "export const meta = {",
            "  name: 'x',",
            "  description: 'a job',",
            "  phases: [{ title: 'A' }, { title: 'B' }],",
            "}",
        ])
        self.assertEqual(GR.read_meta(text, "one.js")["phases"], ["A", "B"])

    def test_an_escaped_quote_and_blank_lines(self):
        text = _meta_script([
            "export const meta = {",
            "",
            "  name: 'a\\\\b',",
            "  description: 'it\\'s fine',",
            "",
            "  phases: [",
            "    { title: 'A' }",
            "  ],",
            "}",
        ])
        meta = GR.read_meta(text, "esc.js")
        self.assertEqual(meta["name"], "a\\b")
        self.assertEqual(meta["description"], "it's fine")

    def test_other_forms_are_refused_with_their_line(self):
        cases = [
            ("export const meta = {\n  name: 'x',\n  description: 'd',\n  phases: [],\n",
             "never closes"),
            ("export const meta = {}\n", "line 1"),
            ("const meta = {\n}\n", "line 1"),
            ("export const meta = {\n  name: 'x',\n  description: 'd', // joined\n}\n", "line 3"),
            ("export const meta = {\n  description: 'd',\n  phases: [],\n}\n", "no name"),
            ("export const meta = {\n  version: '9',\n  name: 'x',\n  description: 'd'\n}\n",
             "line 2"),
            ("export const meta = {\n  name: 'x',\n  description: 'd',\n  phases: [\n"
             "    { title: 'A', note: 'x' },\n  ],\n}\n", "line 5"),
            ("export const meta = {\n  name: `template`,\n  description: 'd',\n}\n", "line 2"),
        ]
        for text, expected in cases:
            with self.subTest(text=text[:40]):
                with self.assertRaises(GR.SourceError) as ctx:
                    GR.read_meta(text, "bad.js")
                self.assertIn(expected, str(ctx.exception))

    def test_a_meta_without_a_phases_key(self):
        # gp::meta_cases works the form with no phases line: it reads, the
        # phases empty (the grammar's fields beside phases are optional).
        text = _meta_script([
            "export const meta = {",
            "  name: 'bare',",
            "  description: 'no phases',",
            "}",
        ])
        meta = GR.read_meta(text, "bare.js")
        self.assertEqual(meta["name"], "bare")
        self.assertEqual(meta["phases"], [])
        self.assertEqual(meta["whenToUse"], "")

    def test_a_real_script_reads(self):
        meta = GR.read_meta((PLUGIN / "workflows" / "spec.js").read_text(encoding="utf-8"),
                            "spec.js")
        self.assertEqual(meta["name"], "spec")
        self.assertTrue(meta["phases"])


class TestSchemaWalk(unittest.TestCase):
    """gp::schema_cases, ::keywords_tie, ::defaults."""

    def setUp(self):
        self.real = (PLUGIN / "schemas" / "config.schema.json").read_text(encoding="utf-8")
        import json
        self.schema = json.loads(self.real)

    def test_each_keywords_type_text(self):
        text = GR._leaf_type({"type": "string", "minLength": 1})
        self.assertIn("string", text)
        self.assertIn("shortest 1", text)
        self.assertIn("at least 0", GR._leaf_type({"type": "integer", "minimum": 0}))
        self.assertIn("at most 9", GR._leaf_type({"type": "number", "maximum": 9}))
        self.assertIn("from 0 through 1",
                      GR._leaf_type({"type": "number", "minimum": 0, "maximum": 1}))
        self.assertIn("one of: a, b", GR._leaf_type({"type": "string", "enum": ["a", "b"]}))
        self.assertIn("array of strings", GR._leaf_type({"type": "array",
                                                         "items": {"type": "string"}}))
        table = GR._leaf_type({"additionalProperties": {"type": "object"}})
        self.assertIn("keys are free", table)

    def test_the_real_schema_walks_within_the_two_tuples(self):
        # every key below the root's properties uses the nine keywords only,
        # and the root adds the three annotations plus the walk's own keys
        root_keys = set(self.schema)
        self.assertLessEqual(set(GR.ROOT_ANNOTATIONS), root_keys)
        for key, sub in self.schema["properties"].items():
            self.assertNotIn(key, GR.ROOT_ANNOTATIONS)
            if sub.get("type") == "object" and "properties" in sub:
                for _dotted, _text in GR._node_rows(sub, key):
                    self.assertIsInstance(_dotted, str)

    def test_a_root_key_outside_both_tuples_is_refused(self):
        # 5.1: a root key outside both tuples is a read failure; the walker
        # starts at the root's properties, never at the root itself.
        import copy
        schema = dict(self.schema)
        schema["surprise"] = {"type": "string"}
        with self.assertRaises(GR.SourceError) as ctx:
            GR.render(plugin=PLUGIN, schema=copy.deepcopy(schema), defaults={})
        self.assertIn("outside both tuples", str(ctx.exception))

    def test_schema_leaf_under_top_level(self):
        render = GR.render(plugin=PLUGIN, schema=self.schema, defaults={})
        page = render["configuration-keys"]
        top = page.split("## [")[0]
        self.assertIn("## Top level", top)
        self.assertIn("`schema`", top)

    def test_defaults_come_from_the_loader_data(self):
        from vsdd import config as config_module
        data = config_module.loads("schema = 1\n").data
        render = GR.render(plugin=PLUGIN, schema=self.schema, defaults=data)
        page = render["configuration-keys"]
        self.assertIn("(default: `\"develop\"`)", page)
        self.assertIn("(default: `1`)", page)

    def test_a_default_nobody_carries_is_a_dash(self):
        render = GR.render(plugin=PLUGIN, schema=self.schema, defaults={})
        page = render["configuration-keys"]
        self.assertIn("(default: `-`)", page)


class TestOptionRows(unittest.TestCase):
    """gp::option_cases: the rows come from the actions' fields (D1), never
    from formatted help."""

    def _rows(self, configure_fn):
        class Command:
            words = ("toy",)
            configure = staticmethod(configure_fn)

        return GR.options(Command())

    def test_a_positional_a_flag_a_value_choices_required_nargs_append_no_help(self):
        rows = self._rows(lambda parser: (
            parser.add_argument("target", help="what to name"),
            parser.add_argument("--flag", action="store_true"),
            parser.add_argument("--level", required=True, help="how much"),
            parser.add_argument("--color", choices=["red", "blue"]),
            parser.add_argument("--pair", nargs=2),
            parser.add_argument("--star", nargs="*"),
            parser.add_argument("--tag", action="append"),
            parser.add_argument("--quiet", action="store_true", help=""),
        ))
        by_dest = {row["dest"]: row for row in rows}
        self.assertEqual(by_dest["target"]["flags"], [])
        self.assertTrue(by_dest["level"]["required"])
        self.assertEqual(by_dest["color"]["choices"], ["blue", "red"])
        self.assertEqual(by_dest["pair"]["nargs"], 2)
        self.assertEqual(by_dest["star"]["nargs"], "*")
        self.assertTrue(by_dest["tag"]["flags"] == ["--tag"])
        self.assertEqual(by_dest["flag"]["help"], "")

    def test_a_star_positional_is_never_required(self):
        # WR-docs-user-1-1: argparse marks a nargs='*' positional required on
        # 3.11 and not on 3.12 and later; the row reads requiredness from the
        # fields that do not change with the version, so the row is not
        # required and renders without '(required)' on any Python. The
        # attribute is set by hand, as 3.11 sets it inside add_argument.
        def build(parser):
            action = parser.add_argument("paths", nargs="*",
                                         help="state files to check")
            action.required = True

        class Command:
            words = ("toy",)
            configure = staticmethod(build)

        rows = GR.options(Command())
        self.assertEqual([row["required"] for row in rows], [False])
        rendered = GR._option_line(rows[0])
        self.assertNotIn("(required)", rendered, rendered)
        self.assertEqual(rendered,
                         "- `paths` (zero or more values): state files to check")

    def test_a_raw_command_and_the_dispatch_switches(self):
        # --json and --wait stand in the usage line only: a command's own
        # parser holds neither, whatever the tree's commands configure.
        from vsdd.cli.dispatch import commands
        table = commands()
        raw = [command for command in table.values() if command.raw]
        self.assertTrue(raw, "the base has raw commands")
        for command in table.values():
            for row in GR.options(command):
                self.assertNotIn("--json", row["flags"])
                self.assertNotIn("--wait", row["flags"])

    def test_a_help_with_format_specifiers_is_refused(self):
        # WR-docs-user-1-4 (1): '%(' in a help text is refused, not carried
        # into the page where formatted help would expand it.
        def build(parser):
            parser.add_argument("--mode", default="x",
                                help="the mode; default %(default)s")

        class Command:
            words = ("toy",)
            configure = staticmethod(build)

        with self.assertRaises(GR.SourceError) as ctx:
            GR.options(Command())
        self.assertIn("%(", str(ctx.exception))

    def test_an_action_outside_the_three_kinds_is_refused(self):
        def subparsers(parser):
            parser.add_subparsers(dest="sub")

        class Command:
            words = ("toy",)
            configure = staticmethod(subparsers)

        with self.assertRaises(GR.SourceError) as ctx:
            GR.options(Command())
        self.assertIn("outside the three kinds", str(ctx.exception))


class TestRenderedRows(unittest.TestCase):
    """gp::option_cases, rendered: every row of cli.md by its kind and nargs,
    and no rendered line ends in a space (WR-docs-user-1-8)."""

    @staticmethod
    def _line(build, dest):
        class Command:
            words = ("toy",)
            configure = staticmethod(build)

        rows = {row["dest"]: row for row in GR.options(Command())}
        return GR._option_line(rows[dest])

    def test_a_value_option_without_a_metavar_shows_its_destination(self):
        line = self._line(lambda p: p.add_argument("--cycle", help="the cycle to close"),
                          "cycle")
        # the head and its placeholder stand in one code span, so `<CYCLE>`
        # is never a raw HTML tag (WR-docs-user-1-8)
        self.assertEqual(line, "- `--cycle <CYCLE>`: the cycle to close")

    def test_a_metavar_stands_and_choices_always_show(self):
        line = self._line(lambda p: p.add_argument("--tone", metavar="TONE",
                                                   choices=["red", "blue"]), "tone")
        self.assertEqual(line, "- `--tone <TONE>` (one of: blue, red)")

    def test_each_nargs_spelling(self):
        cases = {
            "star": ("*", "(zero or more values)"),
            "plus": ("+", "(one or more values)"),
            "question": ("?", "(an optional value)"),
            "pair": (2, "(2 values)"),
        }
        for label, (nargs, expected) in cases.items():
            with self.subTest(nargs=nargs):
                line = self._line(lambda p, n=nargs: p.add_argument("--multi", nargs=n),
                                  "multi")
                self.assertIn(expected, line, line)

    def test_a_flag_is_a_flag(self):
        # store_true carries nargs=0 on some Pythons; a flag takes no value
        # and no parenthetical says it does.
        line = self._line(lambda p: p.add_argument("--verbose", action="store_true"),
                          "verbose")
        self.assertEqual(line, "- `--verbose`")
        self.assertNotIn("(0 values)", line)

    def test_an_append_is_a_value(self):
        line = self._line(lambda p: p.add_argument("--tag", action="append"), "tag")
        self.assertEqual(line, "- `--tag <TAG>`")

    def test_no_line_ends_in_a_space(self):
        # an empty model or effort, or free text ending in a space, once
        # left a trailing space on the line
        render = GR.render(plugin=PLUGIN)
        for page, text in render.items():
            for line in text.splitlines():
                self.assertEqual(line, line.rstrip(), f"{page}: {line!r}")

    def test_a_made_tree_with_free_text_ending_in_a_space(self):
        # WR-docs-user-1-8 (4): free text ending in a space left a trailing
        # space on its line, because only _option_line stripped; page_text
        # now strips every line of every page.
        import tempfile
        holder = tempfile.TemporaryDirectory(prefix="gp-space-")
        self.addCleanup(holder.cleanup)
        plugin = Path(holder.name)
        (plugin / "agents").mkdir()
        (plugin / "agents" / "a.md").write_text(
            "---\nname: a\ndescription: 'ends in a space '\n---\n", encoding="utf-8")
        skill = plugin / "skills" / "one"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text(
            "---\nname: one\ndescription: 'also ends '\n---\n", encoding="utf-8")
        (plugin / "workflows").mkdir()
        (plugin / "workflows" / "w.js").write_text(
            "export const meta = {\n  name: 'w',\n  description: 'd ',\n"
            "  whenToUse: 'w ',\n  phases: [],\n}\n", encoding="utf-8")
        pages = GR.render(plugin, schema={}, defaults={})
        for page in ("agents", "skills", "workflows"):
            for line in pages[page].splitlines():
                self.assertEqual(line, line.rstrip(), f"{page}: {line!r}")
        self.assertIn("ends in a space", pages["agents"])
        self.assertIn("also ends", pages["skills"])
        self.assertIn("- when to use: w", pages["workflows"])

    def test_the_escaper_holds_for_the_code_span_fields(self):
        # WR-docs-user-1-8 (5): a field carried in a code span holds its text
        # literally -- no `&lt;` inside the span, and a longer fence when the
        # text itself holds a backtick.
        import tempfile
        holder = tempfile.TemporaryDirectory(prefix="gp-span-")
        self.addCleanup(holder.cleanup)
        plugin = Path(holder.name)
        for name, hint in (("one", "<cycle> | <key>"), ("two", "has a `backtick`")):
            skill = plugin / "skills" / name
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text(
                f"---\nname: {name}\ndescription: d\nargument-hint: '{hint}'\n---\n",
                encoding="utf-8")
        rendered = GR._render_skills(GR.skills(plugin))
        self.assertIn("- argument hint: `<cycle> | <key>`", rendered, rendered)
        self.assertIn("- argument hint: ``has a `backtick```", rendered, rendered)
        self.assertNotIn("&lt;", rendered, rendered)


class TestSchemaRefusals(unittest.TestCase):
    """gp::schema_cases, ::keywords_tie, ::bad_table: the schema and table
    inputs the generator refuses (WR-docs-user-1-4)."""

    def _plugin_tree(self, schema_text: str | None) -> Path:
        import tempfile
        holder = tempfile.TemporaryDirectory(prefix="gp-tree-")
        self.addCleanup(holder.cleanup)
        plugin = Path(holder.name)
        (plugin / "agents").mkdir()
        (plugin / "agents" / "a.md").write_text(
            "---\nname: a\ndescription: d\n---\n", encoding="utf-8")
        (plugin / "skills" / "one").mkdir(parents=True)
        (plugin / "skills" / "one" / "SKILL.md").write_text(
            "---\nname: one\ndescription: d\n---\n", encoding="utf-8")
        (plugin / "workflows").mkdir()
        (plugin / "workflows" / "x.js").write_text(
            "export const meta = {\n  name: 'x',\n  description: 'd',\n  phases: [],\n}\n",
            encoding="utf-8")
        if schema_text is not None:
            (plugin / "schemas").mkdir()
            (plugin / "schemas" / "config.schema.json").write_text(schema_text,
                                                                   encoding="utf-8")
        return plugin

    def test_a_keyword_outside_the_nine_below_the_root_is_refused(self):
        schema = {"$schema": "x", "properties": {"a": {"type": "string", "pattern": "x"}}}
        with self.assertRaises(GR.SourceError) as ctx:
            GR.render(plugin=PLUGIN, schema=schema, defaults={})
        self.assertIn("outside the schema keywords", str(ctx.exception))

    def test_a_schema_that_is_not_json(self):
        plugin = self._plugin_tree("not json at all {")
        with self.assertRaises(GR.SourceError) as ctx:
            GR.render(plugin=plugin, defaults={})
        self.assertIn("not JSON", str(ctx.exception))

    def test_a_missing_schema(self):
        plugin = self._plugin_tree(None)
        with self.assertRaises(GR.SourceError) as ctx:
            GR.render(plugin=plugin, defaults={})
        self.assertIn("config.schema.json", str(ctx.exception))
        self.assertIn("cannot read", str(ctx.exception))

    def test_a_registry_that_does_not_import(self):
        # WR-docs-user-1-C1-1: the name is taken out of the registry module,
        # so the from-import in render() raises ImportError -- no whole module
        # is ever replaced in sys.modules.
        from vsdd.hooks import registry as registry_module
        saved = registry_module.RULES
        delattr(registry_module, "RULES")
        try:
            with self.assertRaises(GR.SourceError) as ctx:
                GR.render(plugin=PLUGIN, schema={}, defaults={})
        finally:
            setattr(registry_module, "RULES", saved)
        self.assertIn("cannot read the rule registry", str(ctx.exception))

    def test_a_dispatcher_that_does_not_import(self):
        from vsdd.cli import dispatch as dispatch_module
        from vsdd.hooks import registry as registry_module
        saved = dispatch_module.commands
        delattr(dispatch_module, "commands")
        try:
            with self.assertRaises(GR.SourceError) as ctx:
                GR.render(plugin=PLUGIN, rules=list(registry_module.RULES),
                          schema={}, defaults={})
        finally:
            setattr(dispatch_module, "commands", saved)
        self.assertIn("cannot read the command table", str(ctx.exception))


class TestConfigurationKeysCompleteness(unittest.TestCase):
    """gp::schema_cases, the walk: the test's own walk of the real schema
    finds a row on the page for every leaf, free-key map and array of objects
    (WR-docs-user-1-5)."""

    def test_a_row_for_every_leaf(self):
        schema = json.loads((PLUGIN / "schemas" / "config.schema.json")
                            .read_text(encoding="utf-8"))

        def walk(sub, dotted):
            named = bool(sub.get("properties"))
            free = isinstance(sub.get("additionalProperties"), dict)
            array = sub.get("type") == "array" and isinstance(sub.get("items"), dict) and (
                sub["items"].get("properties")
                or isinstance(sub["items"].get("additionalProperties"), dict))
            if named:
                for key, child in sub["properties"].items():
                    yield from walk(child, f"{dotted}.{key}" if dotted else key)
            if free:
                free_dotted = f"{dotted}.<id>"
                yield free_dotted
                for key, child in sub["additionalProperties"].get("properties", {}).items():
                    yield from walk(child, f"{free_dotted}.{key}")
            if array:
                # the marker row names the array itself before its members
                # (WR-docs-user-1-C1-2)
                yield dotted
                yield from walk(sub["items"], dotted)
            if not (named or free or array):
                yield dotted

        page = GR.render(plugin=PLUGIN, schema=schema, defaults={})["configuration-keys"]
        rows = {line[len("- `"):].split("`")[0]
                for line in page.splitlines() if line.startswith("- `")}
        wanted = set()
        for key, sub in schema["properties"].items():
            if key in GR.WITHHELD:
                continue
            wanted |= set(walk(sub, key))
        self.assertEqual(rows, wanted,
                         "the page's rows and the walk's leaves agree exactly")

    def test_an_array_of_objects_gains_a_marker_row(self):
        # WR-docs-user-1-C1-2: the members of an array of objects stand at
        # the array's prefix, so one row names the array itself before them;
        # `release.version_files.path: string` alone read as a key of
        # [release], where the file wants [[release.version_files]] tables.
        schema = json.loads(
            '{"$schema": "x", "properties": {"release": {"type": "array", '
            '"items": {"type": "object", "properties": '
            '{"path": {"type": "string"}, "key": {"type": "string"}}}}}}')
        page = GR.render(plugin=PLUGIN, schema=schema, defaults={})["configuration-keys"]
        self.assertIn("## [[release]]", page)
        marker = page.index("- `release`: array of objects")
        member = page.index("- `release.path`")
        self.assertLess(marker, member, page)
        self.assertLess(member, page.index("- `release.key`"), page)


class TestRefusals(unittest.TestCase):
    """gp::bad_frontmatter, ::bad_table, ::empty, ::odd_text, ::withheld."""

    def test_bad_frontmatter(self):
        import tempfile
        holder = tempfile.TemporaryDirectory(prefix="gp-frontmatter-")
        self.addCleanup(holder.cleanup)
        plugin = Path(holder.name)
        (plugin / "agents").mkdir()
        cases = (
            "no frontmatter at all\n",
            "---\ndescription: no name\n---\n",
            "---\nname: ghost\n---\n",
        )
        for text in cases:
            (plugin / "agents" / "ghost.md").write_text(text, encoding="utf-8")
            with self.assertRaises(GR.SourceError) as ctx:
                GR.agents(plugin)
            self.assertIn("ghost.md", str(ctx.exception))

    def test_bad_table(self):
        # a command table whose reading raises RegistrationError (two commands
        # claiming one word) reaches the page as a read failure, exit 2.
        from vsdd.cli.dispatch import RegistrationError

        def bad_pairs():
            raise RegistrationError("status is registered by more than one module")
            yield ()

        with self.assertRaises(GR.SourceError) as ctx:
            GR.render(plugin=PLUGIN, commands=bad_pairs(), defaults={},
                      schema={"$schema": "x"})
        self.assertIn("command table", str(ctx.exception))

    def test_empty(self):
        import tempfile
        holder = tempfile.TemporaryDirectory(prefix="gp-empty-")
        self.addCleanup(holder.cleanup)
        plugin = Path(holder.name)
        (plugin / "agents").mkdir()
        (plugin / "skills" / "one").mkdir(parents=True)
        (plugin / "workflows").mkdir()
        with self.assertRaises(GR.SourceError):
            GR.agents(plugin)
        with self.assertRaises(GR.SourceError):
            GR.skills(plugin)
        with self.assertRaises(GR.SourceError):
            GR.workflows(plugin)
        # an empty registry and an empty command table are refused too
        with self.assertRaises(GR.SourceError) as ctx:
            GR.render(plugin=PLUGIN, rules=(), schema={}, defaults={})
        self.assertIn("no rule row", str(ctx.exception))
        with self.assertRaises(GR.SourceError) as ctx:
            GR.render(plugin=PLUGIN, commands={}, schema={}, defaults={})
        self.assertIn("no registered command", str(ctx.exception))

    def test_odd_text(self):
        import tempfile
        holder = tempfile.TemporaryDirectory(prefix="gp-odd-")
        self.addCleanup(holder.cleanup)
        plugin = Path(holder.name)
        skill = plugin / "skills" / "a b"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text(
            "---\nname: oddone\ndescription: 'a <b> & c | d'\n---\nbody\n",
            encoding="utf-8")
        (plugin / "agents").mkdir()
        (plugin / "agents" / "café.md").write_text(
            "---\nname: café\ndescription: 'röle & rôle <x>'\nmodel: sonnet\n"
            "effort: xhigh\ntools: Read, Grep\n---\n",
            encoding="utf-8")
        (plugin / "workflows").mkdir()
        (plugin / "workflows" / "x.js").write_text(
            "export const meta = {\n  name: 'x',\n  description: 'a <y> & z | b',\n"
            "  phases: [],\n}\n", encoding="utf-8")
        pages = GR.render(plugin, schema={}, defaults={})
        self.assertIn("a &lt;b> &amp; c \\| d", pages["skills"])
        self.assertIn("## café", pages["agents"])
        self.assertIn("röle &amp; rôle &lt;x>", pages["agents"])
        self.assertIn("a &lt;y> &amp; z \\| b", pages["workflows"])

    def test_a_scripts_name_is_its_stem(self):
        import tempfile
        holder = tempfile.TemporaryDirectory(prefix="gp-stem-")
        self.addCleanup(holder.cleanup)
        plugin = Path(holder.name)
        (plugin / "workflows").mkdir()
        (plugin / "workflows" / "x.js").write_text(
            "export const meta = {\n  name: 'y',\n  description: 'd',\n  phases: [],\n}\n",
            encoding="utf-8")
        with self.assertRaises(GR.SourceError) as ctx:
            GR.workflows(plugin)
        self.assertIn("is not the file's stem", str(ctx.exception))
        # the escaper itself: backtick, pipe, angle, ampersand, newline
        self.assertEqual(GR.md("a `b` | <x> & y\nz"), "a `b` \\| &lt;x> &amp; y z")

    def test_withheld(self):
        import copy
        import json
        schema = json.loads(self.real_schema())
        render = GR.render(plugin=PLUGIN, schema=copy.deepcopy(schema), defaults={})
        self.assertNotIn("## [team]", render["configuration-keys"])
        held = GR.WITHHELD
        try:
            GR.WITHHELD = ()
            render = GR.render(plugin=PLUGIN, schema=copy.deepcopy(schema), defaults={})
            self.assertIn("## [team]", render["configuration-keys"])
        finally:
            GR.WITHHELD = held

    @staticmethod
    def real_schema():
        return (PLUGIN / "schemas" / "config.schema.json").read_text(encoding="utf-8")


if __name__ == "__main__":
    unittest.main()
