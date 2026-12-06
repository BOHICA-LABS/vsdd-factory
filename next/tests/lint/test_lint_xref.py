"""T13, T14, T15, T16, T17, T24: L-XREF and L-DEAD as pure functions, the
mention grammar over the live tree, and L-POLICY's callers (lint.md 3.2)."""

from __future__ import annotations

import importlib.util
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"

_spec = importlib.util.spec_from_file_location("vsdd_sl_xref", NEXT / "tests" / "lint" / "shipped_lint.py")
SL = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(SL)

def _load(name, relative):
    spec = importlib.util.spec_from_file_location(name, NEXT / relative)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class TestReferenceCases(unittest.TestCase):
    """T13: vsdd-factory:<name> resolves, through RL's one reader; JSON, TOML
    and Python files are read alike; the name is named whole."""

    def setUp(self):
        if str(PLUGIN / "py") not in sys.path:
            sys.path.insert(0, str(PLUGIN / "py"))
        self.rl = _load("vsdd_rl_xref", "tests/lint/test_roster_lint.py")
        self.roster = SL._TRUTH

    def _problem(self, text, suffix=".md"):
        with tempfile.TemporaryDirectory(prefix="vsdd-ref-") as td:
            path = Path(td) / f"file{suffix}"
            path.write_text(text, encoding="utf-8")
            return self.rl.reference_problems([path], self.roster)

    def test_a_resolving_reference_passes(self):
        self.assertEqual(self._problem("Ask `vsdd-factory:architect`.\n"), [])

    def test_a_trailing_dot_or_dash_is_stripped(self):
        self.assertEqual(self._problem("Ask vsdd-factory:clerk.\n"), [])
        self.assertEqual(self._problem("Ask vsdd-factory:clerk-\n"), [])

    def test_an_unknown_name_is_a_problem(self):
        problems = self._problem("Ask vsdd-factory:nobody.\n")
        self.assertTrue(any("nobody" in p for p in problems))

    def test_json_toml_and_python_are_read_alike(self):
        for suffix in (".json", ".toml", ".py"):
            problems = self._problem('{"a": "vsdd-factory:nobody"}' if suffix == ".json" else "x = vsdd-factory:nobody", suffix)
            self.assertTrue(any("nobody" in p for p in problems), suffix)


class TestRootPathCases(unittest.TestCase):
    """T14: ${CLAUDE_PLUGIN_ROOT}/<path> exists."""

    def test_exists_and_missing(self):
        texts = {"a.md": "Run ${CLAUDE_PLUGIN_ROOT}/bin/vsdd and ${CLAUDE_PLUGIN_ROOT}/no/where\n"}
        problems = SL.root_path_problems(texts, PLUGIN)
        self.assertEqual(problems, ["a.md: ${CLAUDE_PLUGIN_ROOT}/no/where exists nowhere in the plugin"])

    def test_a_placeholder_after_the_directory_ends_the_path(self):
        # The grammar stops the path at '$': what follows is another hole.
        texts = {"a.md": "${CLAUDE_PLUGIN_ROOT}/bin/${WHO}\n"}
        self.assertEqual(SL.root_path_problems(texts, PLUGIN), [])

    def test_the_empty_placeholder_is_no_path(self):
        self.assertEqual(SL.root_path_problems({"a.md": "${CLAUDE_PLUGIN_ROOT}\n"}, PLUGIN), [])


class TestMentionExamples(unittest.TestCase):
    """T15: D5 and D6 worked. `command_names` reads the registered commands
    with the design's beside them while the build runs (False); once complete,
    the registered ones alone, for by then every design command is one."""

    def setUp(self):
        self.building = SL.command_names(False)
        self.complete = SL.command_names(True)

    def _problems(self, text, names):
        return SL.mention_problems({"skills/x/SKILL.md": text}, names)

    def test_the_passing_forms(self):
        text = (
            "Run `vsdd gate red --story X`, `vsdd survey story`, `vsdd -C <dir> path <id>`, "
            "`vsdd --version`, `vsdd list contract`.\n"
        )
        self.assertEqual(self._problems(text, self.building), [])
        self.assertEqual(self._problems(text, self.complete), [])

    def test_a_design_command_passes_while_the_build_runs_alone(self):
        # D5, WR-lint-1: while the build runs a design command is a real
        # subcommand; sealed, only the registered ones are, so the same
        # mention is a problem -- an unregistered design promise, to build.
        # The example is made up on purpose: a two-word name no unit
        # registers, so it reads as a design command on every tree ('claim
        # release' stood here until wave 5's team-handoff registered
        # `vsdd claim release`, and the mention was a registered command's
        # then; repos scan went the same way before it).
        name = ("ghost", "command")
        self.assertFalse(
            name in SL.command_names_registered(),
            "the example %s is a registered command now: the example must "
            "take another made-up name that no page of "
            "rewrite/spec/commands/ heads" % (name,))
        mention = f"Try `vsdd {name[0]} {name[1]}`.\n"
        original = SL.command_names_design
        SL.command_names_design = lambda: {name}
        try:
            self.assertEqual(self._problems(mention, SL.command_names(False)), [])
            self.assertTrue(self._problems(mention, SL.command_names(True)))
        finally:
            SL.command_names_design = original

    def test_gate_wave_in_both_writings(self):
        # 'both switches': bare `gate` and the `vsdd gate` form are read alike.
        self.assertEqual(self._problems("`gate wave` and `vsdd gate wave`.\n", self.building), [])

    def test_the_failing_forms(self):
        problems = self._problems("`vsdd story new fix` and `vsdd version`.\n", self.building)
        self.assertEqual(len(problems), 2, problems)
        self.assertTrue(any("'story new fix'" in p for p in problems))
        self.assertTrue(any("'version'" in p for p in problems))

    def test_an_unknown_command_for_a_break(self):
        problems = self._problems("Run `vsdd nosuch`.\n", self.building)
        self.assertTrue(any("nosuch" in p for p in problems))

    def test_a_span_after_a_fenced_block_is_found(self):
        # ST-4: the span collector takes the fenced blocks out and reads the
        # rest by its lines, so a misspelt command after a block is found.
        text = "```\ncode `vsdd gate red`\n```\nThen `vsdd nosuch`.\n"
        problems = self._problems(text, self.building)
        self.assertTrue(any("nosuch" in p for p in problems), problems)

    def test_a_span_inside_a_fenced_block_is_code(self):
        text = "```\n`vsdd nosuch`\n```\n"
        self.assertEqual(self._problems(text, self.building), [])


class TestDeadWordCases(unittest.TestCase):
    """T16, D7: phrases as substrings; dropped names as whole tokens; the
    counts are the table's."""

    def test_the_counts(self):
        words = SL.dead_words()
        self.assertEqual(len(words["phrases"]), 11)
        self.assertEqual(len(words["agents"]), 22)
        self.assertEqual(len(words["skills"]), 117)

    def test_a_phrase_and_an_agent_name(self):
        words = SL.dead_words()
        problems = SL.dead_word_problems({"a.md": "the pr-manager says .lobster\n"}, words)
        self.assertEqual(len(problems), 2, problems)
        self.assertTrue(any("pr-manager" in p for p in problems))

    def test_shipped_vocabulary_passes(self):
        words = SL.dead_words()
        text = "the wave-gate-data schema and adversarial-review keyword\n"
        self.assertEqual(SL.dead_word_problems({"a.md": text}, words), [])

    def test_an_empty_word_list_cannot_measure(self):
        # WR-lint-8: an empty vocabulary reads nothing, so it is not a pass
        # but a cannot-measure problem (5.1).
        problems = SL.dead_word_problems({"a.md": "anything .lobster\n"}, {})
        self.assertTrue(any("cannot measure" in p for p in problems), problems)

    def test_names_match_whole_tokens_only(self):
        words = SL.dead_words()
        self.assertEqual(SL.dead_word_problems({"a.md": "the pr-managers hang\n"}, words), [])


#: Five hits, file (by its label under the plugin) and word: the shipped
#: non-Markdown files that legitimately carry a dropped name as a whole
#: token. Four are WB-lint-1's; the fifth is the docstring of the wave gate
#: (STACK-lint-3, gate-wave's 'A wave-gate answer'). A hit outside this list
#: fails the live scan; a listed hit that is gone fails too, for the entry
#: then matches nothing.
KNOWN_DEAD = (
    ("assets/design-system/tokens/accessibility.json", "accessibility-auditor"),
    ("assets/design-system/tokens/motion.json", "e2e-tester"),
    ("observability/otel-collector-config.yaml", "claude-telemetry"),
    ("py/vsdd/cli/cmd_obs.py", "factory-obs"),
    ("py/vsdd/gates/gate_wave.py", "wave-gate"),
)


class TestLiveXrefAndDead(unittest.TestCase):
    """T17, WR-lint-3: the real tree's every shipped text is clean -- the
    reference half over every shipped file, L-DEAD over every shipped text,
    and the paths and mentions beside them."""

    def test_the_real_tree_is_clean(self):
        texts, problems = SL.shipped_texts(PLUGIN)
        self.assertEqual(problems, [])
        names = SL.command_names(SL.COMPLETE)
        self.assertEqual(SL.mention_problems(texts, names), [])
        self.assertEqual(SL.root_path_problems(texts, PLUGIN), [])
        dead = SL.dead_word_problems(texts, SL.dead_words())
        known = [
            problem for problem in dead
            if any(label in problem and name in problem for label, name in KNOWN_DEAD)
        ]
        self.assertEqual(dead, known, "a dead-word hit outside KNOWN_DEAD")
        self.assertEqual(
            len(known), len(KNOWN_DEAD),
            "a KNOWN_DEAD entry matched nothing; shorten the list",
        )
        rl = _load("vsdd_rl_live_xref", "tests/lint/test_roster_lint.py")
        paths = [PLUGIN / label for label in texts]
        self.assertEqual(rl.reference_problems(paths, SL._TRUTH), [])


class TestScanCoversEveryShippedFile(unittest.TestCase):
    """WR-lint-3, the planted cases: a reference or a dropped name outside the
    agents, workflows and .md files is found -- a skill's guide.md and a
    shipped module included."""

    def _scan(self, files):
        holder = tempfile.TemporaryDirectory(prefix="vsdd-scan-")
        self.addCleanup(holder.cleanup)
        plugin = SL.plugin_tree(holder.name, files)
        texts, problems = SL.shipped_texts(plugin)
        assert problems == [], problems
        rl = _load("vsdd_rl_scan", "tests/lint/test_roster_lint.py")
        found = list(rl.reference_problems([plugin / label for label in texts], SL._TRUTH))
        found.extend(SL.dead_word_problems(texts, SL.dead_words()))
        return found

    def test_a_reference_in_a_skill_file_is_found(self):
        problems = self._scan({"skills/preview/guide.md": "Ask vsdd-factory:nobody for help.\n"})
        self.assertTrue(any("nobody" in p for p in problems), problems)

    def test_a_clean_skill_file_passes_the_scan(self):
        self.assertEqual(self._scan({"skills/preview/guide.md": "Ask `vsdd-factory:architect`.\n"}), [])

    def test_a_dead_word_in_a_python_file_is_found(self):
        problems = self._scan({"py/vsdd/rules/merge_guard.py": "# spec-steward\n"})
        self.assertTrue(any("spec-steward" in p for p in problems), problems)


class TestCallersExamples(unittest.TestCase):
    """T24, L-POLICY: the words before the first - word are a command or the
    start of one; no gates.toml."""

    WALLS = {"callers": {"read": ["status --fix", "--version"], "measure": ["gate"]}}
    NAMES = {("gate", "red"), ("status",), ("cycle", "close"), ("list",)}

    def test_the_working_forms(self):
        self.assertEqual(SL.callers_problems(self.WALLS, self.NAMES), [])

    def test_an_unknown_word_fails(self):
        walls = {"callers": {"read": ["nope"]}}
        problems = SL.callers_problems(walls, self.NAMES)
        self.assertTrue(any("'nope'" in p for p in problems))

    def test_no_words_pass(self):
        self.assertEqual(SL.callers_problems({"callers": {"read": ["--version"]}}, self.NAMES), [])

    def test_no_gates_toml_and_one_gates_toml(self):
        self.assertEqual(SL.gates_table_problems(PLUGIN), [])
        with tempfile.TemporaryDirectory(prefix="vsdd-gates-") as td:
            plugin = SL.plugin_tree(td, {"py/vsdd/policy/gates.toml": "[gates]\n"})
            problems = SL.gates_table_problems(plugin)
            self.assertTrue(any("gates.toml" in p for p in problems))

    def test_the_real_callers_against_the_designs_names(self):
        # L-POLICY reads the one switch with the tree (WR-lint-1): the names
        # are the registered ones with the design's beside them while the
        # build runs, and COMPLETE narrows them to the registered ones.
        walls = tomllib.loads((PLUGIN / "py" / "vsdd" / "policy" / "walls.toml").read_text())
        self.assertEqual(SL.callers_problems(walls, SL.command_names(SL.COMPLETE)), [])


class TestDesignCommands(unittest.TestCase):
    """D5: the design's commands are read from the ``# `vsdd ...` `` headings
    of commands/*.md; a file without one cannot measure (WR-lint-9)."""

    def test_a_command_file_without_a_heading_cannot_be_measured(self):
        holder = tempfile.TemporaryDirectory(prefix="vsdd-commands-")
        self.addCleanup(holder.cleanup)
        commands = Path(holder.name) / "commands"
        commands.mkdir()
        (commands / "story.md").write_text("# `vsdd story new-fix`\n", encoding="utf-8")
        (commands / "odd.md").write_text("# no heading of the form\n", encoding="utf-8")
        original = SL._check.design_path
        SL._check.design_path = lambda rel, dirs=None: commands
        try:
            with self.assertRaises(SL._check.CheckError) as ctx:
                SL.command_names(False)
        finally:
            SL._check.design_path = original
        self.assertIn("odd.md", str(ctx.exception))

    def test_the_headings_are_read(self):
        names = SL.command_names_design()
        self.assertIn(("story", "new-fix"), names, sorted(names))


class TestSpanReading(unittest.TestCase):
    """WR-lint-15, the open list of the Markdown readers: one CommonMark span
    reader (``` and ~~~ fences, multi-line code spans, a mention whose first
    word is exactly vsdd or gate), path grammars that end before trailing
    punctuation, and CommonMark link destinations that skip URI schemes."""

    def test_a_tilde_fence_is_taken_out(self):
        spans = list(SL.inline_spans("~~~\n`vsdd nope`\n~~~\nThen `vsdd gate red`.\n"))
        self.assertEqual(spans, ["vsdd gate red"])

    def test_a_code_span_across_lines_is_one_span(self):
        self.assertEqual(list(SL.inline_spans("begin `vsdd\ngate red` end\n")), ["vsdd\ngate red"])
        problems = SL.mention_problems({"a.md": "begin `vsdd\nnope` end\n"}, SL.command_names(True))
        self.assertTrue(any("nope" in p for p in problems), problems)

    def test_a_hyphenated_name_is_no_mention(self):
        # `vsdd-factory` and `gate-guard` are references and module names, not
        # subcommands: a mention's first word is exactly vsdd or gate.
        text = "`vsdd-factory` and `gate-guard` name things; so does `vsdd-factory:architect`.\n"
        self.assertEqual(SL.mention_problems({"a.md": text}, SL.command_names(True)), [])

    def test_a_root_path_and_a_citation_end_before_punctuation(self):
        holder = tempfile.TemporaryDirectory(prefix="vsdd-punct-")
        self.addCleanup(holder.cleanup)
        plugin = SL.plugin_tree(holder.name, {
            "bin/vsdd": "#!/bin/sh\n",
            "assets/design-system/tokens.css": "b{}\n",
            "methods/a.md": "cite assets/design-system/tokens.css. Run ${CLAUDE_PLUGIN_ROOT}/bin/vsdd.\n",
        })
        texts = {
            "methods/a.md": "Run ${CLAUDE_PLUGIN_ROOT}/bin/vsdd. See assets/design-system/tokens.css.\n",
        }
        self.assertEqual(SL.root_path_problems(texts, plugin), [])
        self.assertEqual(SL.citation_problems(plugin), [])
        missing = {"methods/a.md": "Run ${CLAUDE_PLUGIN_ROOT}/no/where. Now assets/gone.css.\n"}
        self.assertEqual(len(SL.root_path_problems(missing, plugin)), 1)
        # the citation reader reads the methods on disk; a missing one is
        # named (the tree two, below).
        self.assertEqual(len(SL.citation_problems(plugin)), 0)

    def test_citation_problems_on_a_tree_with_methods(self):
        holder = tempfile.TemporaryDirectory(prefix="vsdd-cite-punct-")
        self.addCleanup(holder.cleanup)
        plugin = SL.plugin_tree(holder.name, {
            "assets/design-system/tokens.css": "b{}\n",
            "methods/a.md": "cite assets/design-system/tokens.css. full stop held.\n",
        })
        self.assertEqual(SL.citation_problems(plugin), [])
        plugin_two = SL.plugin_tree(Path(holder.name) / "two", {
            "methods/b.md": "cite assets/gone.css. full stop held.\n",
        })
        self.assertTrue(any("gone.css" in p for p in SL.citation_problems(plugin_two)))

    def test_links_with_titles_angle_brackets_and_schemes(self):
        skill_md = PLUGIN / "skills" / "preview" / "SKILL.md"
        text = (
            "Read [the guide](guide.md \"the guide\") and [the other](<guide.md>) and "
            "[titled](guide.md 'notes') beside [them](guide.md).\n"
            "Write [us](mailto:ops@example.com) or [go](https://example.com/doc#x) far;\n"
            "an anchor [here](#frame) and a rooted [there](/etc/frame) stay.\n"
        )
        problems = SL._relative_link_problems(skill_md, text, "a.md")
        self.assertEqual(problems, [])
        broken = SL._relative_link_problems(skill_md, "See [it](no/where.md).\n", "a.md")
        self.assertEqual(len(broken), 1, broken)


class TestCommonMarkReading(unittest.TestCase):
    """WR-lint-15, the open list measured on the mark, as cases: what the
    readers find and what they leave for the code to hold."""

    def _mentions(self, text):
        return SL.mention_problems({"a.md": text}, SL.command_names(True))

    def _links(self, text):
        return SL._relative_link_problems(PLUGIN / "skills" / "preview" / "SKILL.md", text, "a.md")

    def test_a_long_fence_holds_an_inner_short_one(self):
        # Cases 1 and 2: a ```` fence closes at a run of its own character at
        # least its length; the inner ``` lines are code, and what they hide
        # is not read.
        text = "````\nok\n```\nnow `vsdd nosuch` visible\n````\n"
        self.assertEqual(self._mentions(text), [])

    def test_an_indented_code_block_is_code(self):
        # Case 3: a span in an indented block is not a mention.
        text = "Prose.\n\n    `vsdd nosuch`\n\nMore prose.\n"
        self.assertEqual(self._mentions(text), [])

    def test_an_escaped_backtick_is_literal(self):
        # Case 4: \` opens no code span, so no mention is read from it.
        self.assertEqual(self._mentions("look \\`vsdd nosuch\\` now\n"), [])

    def test_a_stray_backtick_does_not_pair_across_a_paragraph(self):
        # Case 5: the stray tick of one paragraph and the opener of the next
        # make no span; the mention in the later paragraph is read.
        problems = self._mentions("a stray `\n\n`vsdd nosuch` here\n")
        self.assertEqual(len(problems), 1, problems)

    def test_a_surrounded_span_loses_one_space_each_side(self):
        # Case 6: ` vsdd nosuch ` is a span with its padding stripped.
        problems = self._mentions("` vsdd nosuch `\n")
        self.assertEqual(len(problems), 1, problems)

    def test_an_indented_fence_line_opens_code_not_a_fence(self):
        # Case 7: '    ```' at a block start is indented code; what follows
        # it is read.
        text = "    ```\nAfter the code line: `vsdd nosuch`.\n"
        problems = self._mentions(text)
        self.assertEqual(len(problems), 1, problems)

    def test_a_span_inside_an_html_comment_is_not_read(self):
        # Case 8: the comment's content is literal, on one line or several.
        self.assertEqual(self._mentions("<!-- `vsdd nosuch` -->\n"), [])
        self.assertEqual(self._mentions("<!--\n`vsdd nosuch`\n-->\n"), [])

    def test_a_destination_with_parentheses_is_read_whole(self):
        # Case 9: the bare destination's parentheses balance.
        problems = self._links("[x](guide(1).md)\n")
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("guide(1).md", problems[0])

    def test_a_reference_link_to_a_missing_file_is_read(self):
        # Case 10: the definition's destination is the link's, full, collapsed
        # and shorthand alike.
        text = ("See [the guide][g1], [g2][] and [g3].\n"
                "\n"
                "[g1]: no/where.md\n"
                "[g2]: also/missing.md\n"
                "[g3]: gone.md\n")
        problems = self._links(text)
        self.assertEqual(len(problems), 3, problems)

    def test_a_link_inside_code_is_not_checked(self):
        # Case 11: code is literal, in a code span and in an indented block.
        self.assertEqual(self._links("Text `before [it](no/where.md) after`.\n"), [])
        self.assertEqual(self._links("    [it](no/where.md)\n"), [])

    def test_a_uri_scheme_with_a_dot_is_no_scheme(self):
        # Case 12: missing.md:12 is a relative target with a line suffix, not
        # a URI, so the missing file is named.
        problems = self._links("[x](missing.md:12)\n")
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("missing.md", problems[0])


class TestCasePlaceholderFixture(unittest.TestCase):
    """WR-gate-guard-F2-1 on a fixture (WR-lint-9): the quoted row passes and
    the bare row is named, so a lint that returns nothing fails no test."""

    def test_quoted_and_bare_rows(self):
        with tempfile.TemporaryDirectory(prefix="vsdd-case-") as td:
            path = Path(td) / "cases.toml"
            path.write_text(
                '[[case]]\nname = "quoted"\ncommand = "\'{root}/bin/vsdd status\'"\n'
                '[[case]]\nname = "bare"\ncommand = "{root}/bin/vsdd status"\n',
                encoding="utf-8",
            )
            problems = SL.case_placeholder_problems([path])
            self.assertEqual(len(problems), 1, problems)
            self.assertIn("bare", problems[0])


def test_the_case_tables_quote_their_placeholders():
    """WR-gate-guard-F2-1, live: an unquoted {root}/{wt}/{worktree}/{tmp} in the
    shell text of a hook case file is refused, and so — with the corpus's own
    [[entry]] commands joined in (WR-rules-order-12) — is an unquoted
    placeholder in the corpus of ordinary commands. Every bare placeholder is
    single-quoted in place (D14, WR-spike-bounds-C1-6); a bare one that
    arrives fails here with the remedy printed."""
    cases = sorted((NEXT / "tests" / "hooks" / "cases").glob("*.toml"))
    problems = SL.case_placeholder_problems(cases)
    corpus = NEXT / "tests" / "hooks" / "cases" / "ordinary-commands.toml"
    for entry in tomllib.loads(corpus.read_text(encoding="utf-8")).get("entry", []):
        problems.extend(SL._unquoted(
            entry["command"], f"ordinary-commands.toml:{entry.get('name', '?')} command"))
    assert not problems, (
        f"{len(problems)} unquoted placeholder(s), first: {problems[0]} — single-quote the "
        "placeholder's whole word ('{root}/x.json'), the substitution is a path and a path "
        "with a space splits"
    )


class TestPrefixCases(unittest.TestCase):
    """PR8-6: the manifest's name is the prefix of every self-reference,
    in each written form. `vsdd:adversary` -- the probe's misspelling -- is
    named in every one of them."""

    ROSTER = {"agents": {"adversary"}, "skills": set(), "workflows": set()}

    def test_agent_type(self):
        problems = SL.prefix_problems({"a.js": "agentType: 'vsdd:adversary'"}, "vsdd-factory", self.ROSTER)
        assert any("vsdd:adversary" in p and "PR8-6" in p for p in problems), problems

    def test_subagent_type(self):
        problems = SL.prefix_problems({"a.js": "subagent_type: 'vsdd:adversary'"}, "vsdd-factory", self.ROSTER)
        assert any("vsdd:adversary" in p for p in problems), problems

    def test_agent_field(self):
        problems = SL.prefix_problems({"a.js": "agent: vsdd:adversary"}, "vsdd-factory", self.ROSTER)
        assert any("vsdd:adversary" in p for p in problems), problems

    def test_workflow_call(self):
        problems = SL.prefix_problems({"a.js": "await workflow('vsdd:story')"}, "vsdd-factory",
                                      {"agents": set(), "skills": set(), "workflows": {"story"}})
        assert any("vsdd:story" in p for p in problems), problems

    def test_workflow_call_open_form(self):
        # The call's open form: the reference is the first string argument
        # and further arguments follow it, as the tree's four sites are
        # written (WR-lint-first-7). The closed form -- a `')` right after
        # the quote -- reads none of them.
        problems = SL.prefix_problems(
            {"a.js": "return await workflow('vsdd:story', {\n  step: 'one',\n})"},
            "vsdd-factory", {"agents": set(), "skills": set(), "workflows": {"story"}},
        )
        assert any("vsdd:story" in p for p in problems), problems

    def test_the_agent_type_prefix_built_by_concatenation(self):
        # `agentType: '<p>:' + type`: the quoted prefix before the + is
        # judged against the manifest's name (WR-lint-first-7).
        problems = SL.prefix_problems({"a.js": "agentType: 'vsdd:' + type"}, "vsdd-factory", self.ROSTER)
        assert any("vsdd:" in p and "PR8-6" in p for p in problems), problems
        good = SL.prefix_problems({"a.js": "agentType: 'vsdd-factory:' + type"}, "vsdd-factory", self.ROSTER)
        assert good == [], good

    def test_the_right_prefix_passes_and_an_unknown_name_is_not_read(self):
        good = "agentType: 'vsdd-factory:adversary'"
        assert SL.prefix_problems({"a.js": good}, "vsdd-factory", self.ROSTER) == []
        # A name the roster does not know is the roster readers' to refuse.
        unknown = "agentType: 'vsdd:nobody'"
        assert SL.prefix_problems({"a.js": unknown}, "vsdd-factory", self.ROSTER) == []


class TestPrefixOverTheShippedTree(unittest.TestCase):
    """WR-lint-first-7: the prefix check runs over the shipped files, the
    manifest's name and the roster against every shipped text."""

    def _texts(self) -> dict:
        texts = {}
        for path in SL.shipped_files(PLUGIN):
            rel = path.relative_to(PLUGIN).as_posix()
            try:
                texts[rel] = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                pass
        return texts

    def _roster(self) -> dict:
        return tomllib.loads((NEXT / "tests" / "lint" / "roster.toml").read_text(encoding="utf-8"))

    def _manifest_name(self) -> str:
        import json

        manifest = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        return manifest["name"]

    def test_the_live_references_carry_the_manifests_name(self):
        problems = SL.prefix_problems(self._texts(), self._manifest_name(), self._roster())
        assert problems == [], problems

    def test_a_drifted_site_in_a_copy_is_named(self):
        # A shipped site drifted in a copy: one workflow reference's prefix
        # dropped on a copy of the tree's texts is named against the roster.
        texts = self._texts()
        label = next(k for k, t in sorted(texts.items()) if "workflow('vsdd-factory:" in t)
        drifted = dict(texts)
        drifted[label] = texts[label].replace("workflow('vsdd-factory:", "workflow('vsdd:", 1)
        problems = SL.prefix_problems(drifted, self._manifest_name(), self._roster())
        assert any(label in p and "'vsdd:" in p for p in problems), problems


if __name__ == "__main__":
    unittest.main()
