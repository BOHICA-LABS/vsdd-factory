"""T10: the frame of ``topics/skill-file.md`` as a clause of L-SKILL
(D10, SC-6): a fixture skill broken a clause at a time is named, the live
tree passes every clause, and the one exemption fails when it stops being
one (lint-close.md section 7). Every clause is held by a fixture of its
own, so removing the clause fails a test (WR-lint-first-6), and the frame's
two sentences have one home, the design's page, read through
``design_path`` (WR-lint-first-17)."""

from __future__ import annotations

import ast
import importlib.util
import json
import tempfile
import tomllib
import unittest
from pathlib import Path

from tests.design import design_path

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"

_sl_spec = importlib.util.spec_from_file_location(
    "vsdd_sl_frame", NEXT / "tests" / "lint" / "shipped_lint.py"
)
assert _sl_spec is not None
SL = importlib.util.module_from_spec(_sl_spec)
_sl_spec.loader.exec_module(SL)

ROSTER = tomllib.loads((NEXT / "tests" / "lint" / "roster.toml").read_text(encoding="utf-8"))

#: A roster for the planted skill, so the fixture's own F-a clause holds.
FIXTURE_ROSTER = {"skills": {"probe": "person"}, "agents": {}, "workflows": {},
                  "budgets": {"skill_file_lines": 150}}

#: A fixture skill that passes every clause of F-a to F-h.
CLEAN = """---
name: probe
description: A probe skill of the frame's own shape.
argument-hint: "<path>"
disable-model-invocation: true
---

Run line 1 of the block.

An `sh` line is run as one Bash call that holds that line, its placeholders filled, and nothing else.

```sh
vsdd status --json
```

## If something fails

A command that exits 127, exits with a code this page does not name, or prints no JSON object where `--json` was given, could not run: show what it printed and stop. Do not call `vsdd` another way, search for it, or do its work by hand. If a hook blocks a call, do what its `Instead:` line says.
"""

#: A fork fixture that passes every clause: the six frontmatter keys in the
#: frame's order, one labelled $ARGUMENTS line, no fence, no failure section.
FORK = """---
name: probe
description: A probe fork of the frame's own shape.
argument-hint: "<path>"
disable-model-invocation: true
context: fork
agent: vsdd-factory:researcher
---

Topic: $ARGUMENTS
"""


#: The fixture's own preview, as the live tree holds one: present, exempt
#: (K3a), and failing a clause -- so the default exemption of the checker
#: excuses it, the way the live tree's does, and no fixture is haunted by
#: the absent-exemption report.
PREVIEW_FIXTURE = """---
name: preview
description: A preview skill of the frame's own shape.
argument-hint: "<path>"
disable-model-invocation: true
---

Run line 1 of the block.
"""


def _plant(skills: dict[str, str], holder: str) -> Path:
    """A plugin tree under the holder (the caller's TemporaryDirectory:
    nothing is planted outside a directory a test cleans up,
    WR-lint-first-15) whose ``skills/`` holds the named SKILL.md texts and,
    beside them, the exempt preview fixture."""
    files = {f"skills/{name}/SKILL.md": text for name, text in skills.items()}
    files.setdefault("skills/preview/SKILL.md", PREVIEW_FIXTURE)
    return SL.plugin_tree(holder, files)


def _broken(clause: str) -> str:
    """The clean fixture with one clause broken."""
    text = CLEAN
    if clause == "frontmatter-order":
        return text.replace(
            'name: probe\ndescription:',
            'description:\nname:',
        )
    if clause == "fence-kind":
        # The block's kind drifts to one the frame does not name (F-c).
        return text.replace("```sh", "```cfg").replace("```cfg\nvsdd status --json\n```cfg", "```")
    if clause == "sh-sentence":
        return text.replace(
            "An `sh` line is run as one Bash call that holds that line, "
            "its placeholders filled, and nothing else.\n\n",
            "",
        )
    if clause == "no-fail-section":
        return text.split("## If something fails")[0]
    if clause == "fail-sentence":
        return text.replace("show what it printed and stop.", "show the person and stop.")
    if clause == "plugin-variable":
        return text.replace("```sh\nvsdd status --json\n```", "```text\n${CLAUDE_PLUGIN_ROOT}/bin/vsdd\n```")
    if clause == "unregistered-command":
        return text.replace("vsdd status --json", "vsdd nonsense --json")
    if clause == "prompt-block-opens":
        return text.replace(
            "```sh\nvsdd status --json\n```",
            "```prompt\nTopic: <the topic>.\n```",
        )
    if clause == "prompt-line-full-stop":
        return text.replace(
            "```sh\nvsdd status --json\n```",
            "```prompt\nMethod: <method>.\nProject directory: <project dir>.\nTask: <what>\n```",
        )
    if clause == "prompt-names-plugin-file":
        return text.replace(
            "```sh\nvsdd status --json\n```",
            "```prompt\nMethod: <method>.\nProject directory: <project dir>.\nRead methods/research.md.\n```",
        )
    if clause == "hyphen-argument":
        return text.replace("vsdd status --json", "vsdd -C . status --json")
    if clause == "percent-escape":
        return text.replace("vsdd status --json", "vsdd note 'a%20b'")
    if clause == "glob-word":
        return text.replace("vsdd status --json", "vsdd list *.md")
    if clause == "non-ascii":
        return text.replace("vsdd status --json", "vsdd statüs --json")
    if clause == "md-link":
        return CLEAN + "\nSee [the docs](other-page.md) beside it.\n"
    if clause == "skills-read":
        return CLEAN + "\nRead skills/other/file.md when stuck.\n"
    if clause == "desc-quote":
        return text.replace(
            "description: A probe skill of the frame's own shape.",
            'description: Probe: the frame shape.',
        )
    if clause == "fork-keys":
        return FORK.replace("agent: vsdd-factory:researcher", "agent: vsdd-factory:nobody")
    if clause == "fork-arguments":
        return FORK.replace("\nTopic: $ARGUMENTS\n", "\n")
    if clause == "single-extra-file":
        return text  # replaced by the caller
    raise AssertionError(f"unknown clause {clause}")


class TestFixtureAClause(unittest.TestCase):
    """T10 :: clauses: a fixture a clause, passing then broken."""

    def test_the_clean_fixture_passes(self):
        with tempfile.TemporaryDirectory(prefix="vsdd-frame-") as td:
            assert SL.skill_frame_problems(_plant({"probe": CLEAN}, td), FIXTURE_ROSTER) == []

    def test_each_broken_clause_is_named(self):
        cases = {
            "frontmatter-order": "order",
            "fence-kind": "no sh, text or prompt",
            "no-fail-section": "If something fails",
            "fail-sentence": "the frame's sentence",
            "unregistered-command": "not registered",
            "prompt-block-opens": "'Method: <name>.'",
            "prompt-line-full-stop": "full stop",
            "prompt-names-plugin-file": "file of the plugin",
        }
        for clause, needle in cases.items():
            with self.subTest(clause=clause):
                with tempfile.TemporaryDirectory(prefix="vsdd-frame-") as td:
                    plugin = _plant({"probe": _broken(clause)}, td)
                    problems = SL.skill_frame_problems(plugin, FIXTURE_ROSTER)
                assert problems, f"the break {clause} passed"
                assert any(needle in p for p in problems), (clause, problems)

    def test_a_percent_escape_outside_defer_add_is_named(self):
        with tempfile.TemporaryDirectory(prefix="vsdd-frame-") as td:
            plugin = _plant({"probe": _broken("percent-escape")}, td)
            problems = SL.skill_frame_problems(plugin, FIXTURE_ROSTER)
        assert any("percent escape" in p for p in problems), problems

    def test_the_plugin_variable_outside_a_text_block_is_named(self):
        # F-g: ${CLAUDE_PLUGIN_ROOT} stands only in a text line; in prose it
        # is named.
        with tempfile.TemporaryDirectory(prefix="vsdd-frame-") as td:
            plugin = _plant({"probe": CLEAN + "\nSee ${CLAUDE_PLUGIN_ROOT}/bin/vsdd in prose.\n"}, td)
            problems = SL.skill_frame_problems(plugin, FIXTURE_ROSTER)
        assert any("outside a text" in p for p in problems), problems

    def test_a_second_file_in_the_folder_is_named(self):
        with tempfile.TemporaryDirectory(prefix="vsdd-frame-") as td:
            root = _plant({"probe": CLEAN}, td)
            (root / "skills" / "probe" / "helper.md").write_text("x\n", encoding="utf-8")
            problems = SL.skill_frame_problems(root, FIXTURE_ROSTER)
        assert any("only file" in p for p in problems), problems

    def test_a_prompt_block_opens_with_its_two_heads(self):
        with tempfile.TemporaryDirectory(prefix="vsdd-frame-") as td:
            plugin = _plant({"probe": _broken("prompt-block-opens")}, td)
            problems = SL.skill_frame_problems(plugin, FIXTURE_ROSTER)
        assert any("'Method: <name>.'" in p for p in problems), problems

    def test_a_hyphen_argument_in_an_sh_line_is_named(self):
        with tempfile.TemporaryDirectory(prefix="vsdd-frame-") as td:
            plugin = _plant({"probe": _broken("hyphen-argument")}, td)
            problems = SL.skill_frame_problems(plugin, FIXTURE_ROSTER)
        assert any("-C" in p for p in problems), problems


class TestClauseByClause(unittest.TestCase):
    """WR-lint-first-6: the clause checks that had no fixture of their own,
    a case each -- the file holds a skill only when every clause holds."""

    def _problems(self, text: str, skills_roster=None, budgets=None) -> list:
        roster = dict(FIXTURE_ROSTER)
        if skills_roster is not None:
            roster["skills"] = skills_roster
        if budgets is not None:
            roster["budgets"] = budgets
        with tempfile.TemporaryDirectory(prefix="vsdd-frame-clause-") as td:
            plugin = _plant({"probe": text}, td)
            return SL.skill_frame_problems(plugin, roster)

    def test_a_file_over_the_rosters_line_cap_is_named(self):
        problems = self._problems(CLEAN, budgets={"skill_file_lines": 5})
        assert any("lines, over the roster's 5" in p for p in problems), problems

    def test_an_unquoted_description_colon_is_named(self):
        problems = self._problems(_broken("desc-quote"))
        assert any("not double-quoted" in p for p in problems), problems

    def test_a_skill_without_a_roster_row_is_named(self):
        # The roster non-empty and the skill's name absent from it is the
        # named case; an empty roster cannot measure the clause away.
        problems = self._problems(CLEAN, skills_roster={"other-skill": "person"})
        assert any("no roster row for the skill" in p for p in problems), problems

    def test_fork_keys_are_the_frames(self):
        with tempfile.TemporaryDirectory(prefix="vsdd-frame-clause-") as td:
            plugin = _plant({"probe": FORK}, td)
            assert SL.skill_frame_problems(plugin, FIXTURE_ROSTER) == []
        problems = self._problems(_broken("fork-keys"))
        assert any("a fork carries 'agent: vsdd-factory:researcher'" in p for p in problems), problems

    def test_a_fork_holds_arguments_once_on_its_labelled_line(self):
        problems = self._problems(_broken("fork-arguments"))
        assert any("$ARGUMENTS once, on its labelled line" in p for p in problems), problems

    def test_an_sh_block_says_the_frames_sentence_once(self):
        problems = self._problems(_broken("sh-sentence"))
        assert any("says once" in p for p in problems), problems

    def test_a_glob_word_outside_the_grammar_is_named(self):
        problems = self._problems(_broken("glob-word"))
        assert any("holds a * or [" in p for p in problems), problems

    def test_a_non_ascii_letter_in_a_bare_word_is_named(self):
        problems = self._problems(_broken("non-ascii"))
        assert any("non-ASCII" in p for p in problems), problems

    def test_a_markdown_link_in_the_skill_is_named(self):
        problems = self._problems(_broken("md-link"))
        assert any("a Markdown link stands in the skill" in p for p in problems), problems

    def test_a_read_under_skills_is_named(self):
        problems = self._problems(_broken("skills-read"))
        assert any("reads a file under skills/" in p for p in problems), problems

    def test_a_skill_file_that_is_not_utf8_cannot_measure(self):
        with tempfile.TemporaryDirectory(prefix="vsdd-frame-clause-") as td:
            plugin = _plant({}, td)
            skill_md = plugin / "skills" / "probe" / "SKILL.md"
            skill_md.parent.mkdir(parents=True, exist_ok=True)
            skill_md.write_bytes(b"---\nname: probe\xff\n---\n")
            problems = SL.skill_frame_problems(plugin, FIXTURE_ROSTER)
        assert len(problems) == 1, problems
        assert problems[0].startswith("cannot measure: skills/probe/SKILL.md is not UTF-8"), problems

    def test_an_exemption_of_an_absent_skill_is_named(self):
        # An exemption whose skill directory is not on the tree is stale:
        # nothing stands for the exemption to excuse.
        with tempfile.TemporaryDirectory(prefix="vsdd-frame-clause-") as td:
            plugin = _plant({"probe": CLEAN}, td)
            problems = SL.skill_frame_problems(plugin, FIXTURE_ROSTER, exempt={"ghost": "K3a"})
        assert any("ghost" in p and "no skill directory" in p for p in problems), problems


class TestDesignHome(unittest.TestCase):
    """WR-lint-first-17: the frame's two sentences have one home, the
    design's page -- the checker demands what the page says, not a typed
    copy of it."""

    PAGE = design_path("topics/skill-file.md")

    def test_the_sentences_are_the_pages(self):
        # The readers answer with the page's quoted sentences, not with a
        # copy typed into the checker.
        assert SL.sh_frame_sentence().startswith("An `sh` line is run as one Bash call")
        assert SL.fail_section_sentence().startswith("A command that exits 127")

    def test_a_changed_page_is_what_the_checker_demands(self):
        original = SL._check.design_path
        changed_text = self.PAGE.read_text(encoding="utf-8").replace(
            "its placeholders filled", "its slots filled"
        )
        assert changed_text != self.PAGE.read_text(encoding="utf-8")
        try:
            with tempfile.TemporaryDirectory(prefix="vsdd-frame-page-") as td:
                page_copy = Path(td) / "skill-file.md"
                page_copy.write_text(changed_text, encoding="utf-8")
                SL._check.design_path = lambda rel, dirs=None: page_copy
                plugin = _plant({"probe": CLEAN}, td)
                problems = SL.skill_frame_problems(plugin, FIXTURE_ROSTER)
                assert any("(F-c)" in p and "its slots filled" in p for p in problems), problems
                willing = _plant({"probe": CLEAN.replace("placeholders", "slots")}, td)
                assert SL.skill_frame_problems(willing, FIXTURE_ROSTER) == []
        finally:
            SL._check.design_path = original

    def test_a_changed_failure_sentence_is_what_the_checker_demands(self):
        # WR-lint-first-17, the F-f half: the failure-section sentence is the
        # page's, too. A copy of the page with 'show what it printed and
        # stop' reworded names the unchanged fixture (F-f), and a fixture
        # reworded alike passes.
        original = SL._check.design_path
        changed_text = self.PAGE.read_text(encoding="utf-8").replace(
            "show what it printed and stop", "show the person what it printed and stop"
        )
        assert changed_text != self.PAGE.read_text(encoding="utf-8")
        try:
            with tempfile.TemporaryDirectory(prefix="vsdd-frame-page-") as td:
                page_copy = Path(td) / "skill-file.md"
                page_copy.write_text(changed_text, encoding="utf-8")
                SL._check.design_path = lambda rel, dirs=None: page_copy
                plugin = _plant({"probe": CLEAN}, td)
                problems = SL.skill_frame_problems(plugin, FIXTURE_ROSTER)
                assert any("(F-f)" in p for p in problems), problems
                willing = _plant(
                    {"probe": CLEAN.replace(
                        "show what it printed and stop", "show the person what it printed and stop"
                    )}, td)
                assert SL.skill_frame_problems(willing, FIXTURE_ROSTER) == []
        finally:
            SL._check.design_path = original


class TestLiveSkills(unittest.TestCase):
    """T10 :: live: the twelve hold; the frames's clauses hold over each."""

    def test_the_live_tree_passes(self):
        assert SL.skill_frame_problems(PLUGIN, ROSTER) == []


class TestExemption(unittest.TestCase):
    """T10 :: exempt: an exempt skill that passes every clause fails."""

    def test_a_stale_exemption_is_named(self):
        with tempfile.TemporaryDirectory(prefix="vsdd-frame-") as td:
            plugin = _plant({"probe": CLEAN}, td)
            problems = SL.skill_frame_problems(plugin, FIXTURE_ROSTER, exempt={"probe": "K3a"})
        assert any("stale" in p or "passes every clause" in p for p in problems), problems

    def test_an_exempt_skill_broken_still_passes_the_frame_call(self):
        # The exemption keeps the broken file out of the frame's judgement.
        with tempfile.TemporaryDirectory(prefix="vsdd-frame-") as td:
            plugin = _plant({"probe": _broken("no-fail-section")}, td)
            exempt = {"probe": "K3a", "preview": "K3a"}
            assert SL.skill_frame_problems(plugin, FIXTURE_ROSTER, exempt=exempt) == []


# ---------------------------------------------------------------------------
# WR-lint-first-6, the class and not the examples: one table with one row per
# message site of the frame checker -- every ``problems.append`` and every
# message ``return`` of ``skill_frame_problems`` and the ``_frame_*``
# functions -- one loop that runs every row, and an AST count that holds the
# table against the checker's own source. The breaks table carries a row per
# site: the site's own statement disabled, each failing the loop test; the
# sites an earlier break row already disables (the rows of T10 and fix6) are
# named in TestSiteTable's mapping test, and the generated rows cover the
# rest.


def _replace_sh_line(line: str):
    """A transform that swaps the CLEAN fixture's one ``sh`` line."""
    return lambda text: text.replace("vsdd status --json", line)


def _with_prompt_block(block_body: str):
    return lambda text: text.replace(
        "```sh\nvsdd status --json\n```", "```prompt\n" + block_body + "\n```"
    )


def _no_skills(root):
    import shutil

    shutil.rmtree(root / "skills")


def _empty_skills(root):
    import shutil

    shutil.rmtree(root / "skills")
    (root / "skills").mkdir()


def _hide_skills(root):
    (root / "skills").chmod(0o000)


def _unhide_skills(root):
    (root / "skills").chmod(0o700)


def _unlink_skill_md(root):
    (root / "skills" / "probe" / "SKILL.md").unlink()


def _add_helper_file(root):
    (root / "skills" / "probe" / "helper.md").write_text("x\n", encoding="utf-8")


def _add_subdirectory(root):
    (root / "skills" / "probe" / "extra").mkdir()


def _write_non_utf8_skill(root):
    (root / "skills" / "probe" / "SKILL.md").write_bytes(b"---\nname: probe\xff\n---\n")


def _hide_skill_dir(root):
    (root / "skills" / "probe").chmod(0o000)


def _unhide_skill_dir(root):
    (root / "skills" / "probe").chmod(0o700)


def _hide_skill_md(root):
    (root / "skills" / "probe" / "SKILL.md").chmod(0o000)


def _unhide_skill_md(root):
    (root / "skills" / "probe" / "SKILL.md").chmod(0o600)


def _drop_first_line(text):
    return text.split("\n", 1)[1]


def _drop_closing_fence(text):
    return text.replace("---\n\nRun line", "\n\nRun line")


def _frontmatter_order_first(text):
    return text.replace("name: probe\ndescription:", "description:\nname:")


def _unquoted_desc(text):
    return text.replace(
        "description: A probe skill of the frame's own shape.",
        "description: Probe: the frame shape.",
    )


def _fork_bad_agent(text):
    return text.replace("agent: vsdd-factory:researcher", "agent: vsdd-factory:nobody")


def _fork_drop_topic(text):
    return text.replace("\nTopic: $ARGUMENTS\n", "\n")


def _fork_unlabelled(text):
    return text.replace("Topic: $ARGUMENTS", "$ARGUMENTS")


def _add_arguments_line(text):
    return text + "\nUse $ARGUMENTS here.\n"


def _drop_sh_sentence(text):
    return text.replace(
        "An `sh` line is run as one Bash call that holds that line, "
        "its placeholders filled, and nothing else.\n\n",
        "",
    )


def _fence_kind_cfg(text):
    return text.replace("```sh", "```cfg")


def _without_failure_section(text):
    return text.split("## If something fails")[0]


def _reworded_fail_sentence(text):
    return text.replace("show what it printed and stop.", "show the person and stop.")


def _prose_plugin_root(text):
    return text + "\nSee ${CLAUDE_PLUGIN_ROOT}/bin/vsdd in prose.\n"


def _md_link(text):
    return text + "\nSee [the docs](other-page.md) beside it.\n"


def _skills_read(text):
    return text + "\nRead skills/other/file.md when stuck.\n"


#: One row per message site: the site's id (function#ordinal, in the order
#: ``ast.walk`` of the checker's own source names them), a clause name, the
#: trigger as a transform of CLEAN or FORK (with, where the call or the tree
#: must change beside the text, the skill's name, the exemptions, the roster
#: budgets, or a change of the planted folder), and the needle the site's
#: message carries.
SITE_ROWS = [
    {"id": "skill_frame_problems#0", "clause": "no skills directory",
     "after": _no_skills, "needle": "no skills directory under the plugin"},
    {"id": "skill_frame_problems#1", "clause": "no skill directory",
     "after": _empty_skills, "needle": "no skill directory under the plugin's skills/"},
    {"id": "skill_frame_problems#2", "clause": "stale exemption",
     "exempt": {"ghost": "K3a"}, "needle": "the exemption is stale"},
    {"id": "skill_frame_problems#3", "clause": "skills/ cannot be listed",
     "after": _hide_skills, "undo": _unhide_skills, "root_skip": True,
     "needle": "skills/ cannot be listed"},
    {"id": "skill_frame_problems#4", "clause": "an exempt skill that passes every clause",
     "exempt": {"probe": "K3a", "preview": "K3a"}, "needle": "passes every clause"},
    {"id": "_frame_clause_problems#0", "clause": "SKILL.md absent",
     "after": _unlink_skill_md, "needle": ": absent"},
    {"id": "_frame_clause_problems#1", "clause": "a second file in the folder",
     "after": _add_helper_file, "needle": "only file"},
    {"id": "_frame_clause_problems#2", "clause": "a subdirectory in the folder",
     "after": _add_subdirectory, "needle": "subdirectory"},
    {"id": "_frame_clause_problems#3", "clause": "the line cap",
     "budgets": {"skill_file_lines": 5}, "needle": "lines, over the roster's 5"},
    {"id": "_frame_clause_problems#4", "clause": "no frontmatter block",
     "change": _drop_first_line, "needle": "no frontmatter block"},
    {"id": "_frame_clause_problems#5", "clause": "the folder cannot be listed",
     "after": _hide_skill_dir, "undo": _unhide_skill_dir, "root_skip": True,
     "needle": "skills/probe/ cannot be listed"},
    {"id": "_frame_clause_problems#6", "clause": "not UTF-8",
     "after": _write_non_utf8_skill, "needle": "is not UTF-8"},
    {"id": "_frame_clause_problems#7", "clause": "SKILL.md cannot be read",
     "after": _hide_skill_md, "undo": _unhide_skill_md, "root_skip": True,
     "needle": "cannot be read"},
    {"id": "_frame_clause_problems#8", "clause": "the frontmatter never closes",
     "change": _drop_closing_fence, "needle": "never closes"},
    {"id": "_frame_commands_problems#0", "clause": "an unregistered command",
     "change": _replace_sh_line("vsdd nonsense --json"), "needle": "not registered"},
    {"id": "_frame_frontmatter_problems#0", "clause": "frontmatter order",
     "change": _frontmatter_order_first, "needle": "are not the frame's"},
    {"id": "_frame_frontmatter_problems#1", "clause": "no roster row",
     "skills": {"other-skill": "person"}, "needle": "no roster row for the skill"},
    {"id": "_frame_frontmatter_problems#2", "clause": "an unquoted description colon",
     "change": _unquoted_desc, "needle": "not double-quoted"},
    {"id": "_frame_frontmatter_problems#3", "clause": "the fork's keys",
     "base": "FORK", "change": _fork_bad_agent, "needle": "a fork carries"},
    {"id": "_frame_arguments_problems#0", "clause": "the fork's $ARGUMENTS once",
     "base": "FORK", "change": _fork_drop_topic, "needle": "$ARGUMENTS once"},
    {"id": "_frame_arguments_problems#1", "clause": "decide holds no $ARGUMENTS",
     "name": "decide", "change": _add_arguments_line, "needle": "holds no $ARGUMENTS"},
    {"id": "_frame_arguments_problems#2", "clause": "the main body opens with Arguments",
     "change": _add_arguments_line, "needle": "not 'Arguments: $ARGUMENTS'"},
    {"id": "_frame_arguments_problems#3", "clause": "the fork's unlabelled $ARGUMENTS",
     "base": "FORK", "change": _fork_unlabelled, "needle": "not labelled"},
    {"id": "_frame_blocks_problems#0", "clause": "the once-a-file sh sentence",
     "change": _drop_sh_sentence, "needle": "says once"},
    {"id": "_frame_blocks_problems#1", "clause": "the fence kind",
     "change": _fence_kind_cfg, "needle": "no sh, text or prompt"},
    {"id": "_frame_sh_line_problems#0", "clause": "a percent escape",
     "change": _replace_sh_line("vsdd note 'a%20b'"), "needle": "percent escape"},
    {"id": "_frame_sh_line_problems#1", "clause": "a glob word",
     "change": _replace_sh_line("vsdd list *.md"), "needle": "holds a * or ["},
    {"id": "_frame_sh_line_problems#2", "clause": "a non-ASCII letter",
     "change": _replace_sh_line("vsdd statüs --json"), "needle": "non-ASCII"},
    {"id": "_frame_sh_line_problems#3", "clause": "an unclosed single quote",
     "change": _replace_sh_line("vsdd status 'unfinished"),
     "needle": "unclosed single quote"},
    {"id": "_frame_sh_line_problems#4", "clause": "a word outside the grammar",
     "change": _replace_sh_line("vsdd status; rm -rf x"),
     "needle": "is outside the grammar"},
    {"id": "_frame_sh_line_problems#5", "clause": "the launcher flag",
     "change": _replace_sh_line("vsdd -C . status --json"),
     "needle": "the sh line carries -C"},
    {"id": "_frame_sh_line_problems#6", "clause": "a leading option",
     "change": _replace_sh_line("vsdd --help status"),
     "needle": "begins no command's words"},
    {"id": "_frame_fail_problems#0", "clause": "no failure section",
     "change": _without_failure_section, "needle": "no ## If something fails section"},
    {"id": "_frame_fail_problems#1", "clause": "a reworded failure sentence",
     "change": _reworded_fail_sentence,
     "needle": "does not open with the frame's sentence"},
    {"id": "_frame_root_problems#0", "clause": "the plugin variable in a non-text fence",
     "change": _replace_sh_line("vsdd ${CLAUDE_PLUGIN_ROOT}/bin/status --json"),
     "needle": "outside a text line"},
    {"id": "_frame_root_problems#1", "clause": "the plugin variable in prose",
     "change": _prose_plugin_root, "needle": "outside a text block"},
    {"id": "_frame_root_problems#2", "clause": "a Markdown link",
     "change": _md_link, "needle": "a Markdown link"},
    {"id": "_frame_root_problems#3", "clause": "a read under skills/",
     "change": _skills_read, "needle": "reads a file under skills/"},
    {"id": "_frame_prompt_block_problems#0", "clause": "the prompt's Method head",
     "change": _with_prompt_block("Topic: <the topic>."), "needle": "'Method: <name>.'"},
    {"id": "_frame_prompt_block_problems#1", "clause": "the prompt's Project-directory head",
     "change": _with_prompt_block("Method: <method>."), "needle": "second line"},
    {"id": "_frame_prompt_block_problems#2", "clause": "a prompt line without its full stop",
     "change": _with_prompt_block("Method: <method>.\nProject directory: <project dir>.\nTask: <what>"),
     "needle": "does not end in a full stop"},
    {"id": "_frame_prompt_block_problems#3", "clause": "a prompt naming a file of the plugin",
     "change": _with_prompt_block(
         "Method: <method>.\nProject directory: <project dir>.\nRead methods/research.md."
     ), "needle": "names a file of the plugin"},
]


def _frame_message_sites(source: str) -> list:
    """Every message site of the frame checker, as ``function#ordinal`` in the
    order ``ast.walk`` names them: a ``problems.append`` call, or a ``return``
    of a list that carries a message."""
    wanted = {
        "skill_frame_problems", "_frame_clause_problems", "_frame_frontmatter_problems",
        "_frame_arguments_problems", "_frame_blocks_problems", "_frame_sh_line_problems",
        "_frame_commands_problems", "_frame_fail_problems", "_frame_root_problems",
        "_frame_prompt_problems", "_frame_prompt_block_problems",
    }

    def is_message_list(node):
        if isinstance(node, ast.List):
            return bool(node.elts)
        if isinstance(node, ast.BinOp):
            return is_message_list(node.left) or is_message_list(node.right)
        return False

    sites = []
    for node in ast.parse(source).body:
        if not (isinstance(node, ast.FunctionDef) and node.name in wanted):
            continue
        ordinal = 0
        for stmt in ast.walk(node):
            if (isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call)
                    and isinstance(stmt.value.func, ast.Attribute)
                    and stmt.value.func.attr == "append"
                    and isinstance(stmt.value.func.value, ast.Name)
                    and stmt.value.func.value.id == "problems"):
                sites.append(f"{node.name}#{ordinal}")
                ordinal += 1
            elif isinstance(stmt, ast.Return) and is_message_list(stmt.value):
                sites.append(f"{node.name}#{ordinal}")
                ordinal += 1
    return sites


def _run_site(row):
    """One site row, run: the transform of its base fixture planted as its
    skill (beside the exempt preview), the folder changed, the checker over
    the planted tree."""
    import os

    if row.get("root_skip") and hasattr(os, "geteuid") and os.geteuid() == 0:
        raise unittest.SkipTest("the run is root: a mode-0 folder does not refuse")
    base = FORK if row.get("base") == "FORK" else CLEAN
    change = row.get("change")
    text = change(base) if change else base
    name = row.get("name", "probe")
    roster = dict(FIXTURE_ROSTER)
    if row.get("skills"):
        roster["skills"] = dict(row["skills"])
    if row.get("budgets"):
        roster["budgets"] = dict(FIXTURE_ROSTER.get("budgets") or {}, **row["budgets"])
    with tempfile.TemporaryDirectory(prefix="vsdd-frame-site-") as td:
        plugin = _plant({name: text}, td)
        if row.get("after"):
            row["after"](plugin)
        try:
            return SL.skill_frame_problems(plugin, roster, row.get("exempt", SL.FRAME_EXEMPT))
        finally:
            if row.get("undo"):
                row["undo"](plugin)


class TestSiteTable(unittest.TestCase):
    """WR-lint-first-6's change of approach: one loop under one rule, and the
    table held to the checker's source by count."""

    def test_the_table_holds_every_site(self):
        # One test runs every row: each site, triggered alone, names its
        # message.
        for row in SITE_ROWS:
            with self.subTest(site=row["id"]):
                problems = _run_site(row)
                assert problems, f"the site {row['id']} ({row['clause']}) named nothing"
                assert any(row["needle"] in p for p in problems), (row["id"], problems)

    def test_the_sites_table_holds_every_message_site(self):
        # The checker's own source, read by AST: every problems.append and
        # every message return has a row, and every row is one of them.
        source = (NEXT / "tests" / "lint" / "shipped_lint.py").read_text(encoding="utf-8")
        sites = set(_frame_message_sites(source))
        rows = {row["id"] for row in SITE_ROWS}
        assert rows == sites, (sorted(rows - sites), sorted(sites - rows))

    def test_the_breaks_table_names_every_site(self):
        # The breaks table holds a row per site: the generated "site-<id>"
        # rows disable their site's own statement, and the sites an earlier
        # break row of this unit already disables are named here, by that
        # row's id.
        earlier_rows = {
            "skill_frame_problems#2": "fix6-exempt-absent",
            "_frame_clause_problems#3": "fix6-line-cap",
            "_frame_clause_problems#6": "fix5-frame-utf8-guard",
            "_frame_commands_problems#0": "T10-frame-registered",
            "_frame_frontmatter_problems#0": "T10-frontmatter-order",
            "_frame_frontmatter_problems#1": "fix6-roster-row",
            "_frame_frontmatter_problems#2": "fix6-desc-quote",
            "_frame_frontmatter_problems#3": "fix6-fork-keys",
            "_frame_arguments_problems#0": "fix6-fork-arguments",
            "_frame_blocks_problems#0": "fix6-sh-sentence",
            "_frame_blocks_problems#1": "fix6-fence-kind",
            "_frame_sh_line_problems#1": "fix6-glob-word",
            "_frame_sh_line_problems#2": "fix6-non-ascii",
            "_frame_fail_problems#1": "T10-fail-sentence",
            "_frame_root_problems#2": "fix6-md-link",
            "_frame_root_problems#3": "fix6-skills-read",
            "_frame_prompt_block_problems#0": "T10-prompt-head",
        }
        table = json.loads((NEXT / "tests" / "lint" / "lint_close_breaks.json").read_text(encoding="utf-8"))
        by_id = {entry["id"]: entry for entry in table}
        site_ids = {row["id"] for row in SITE_ROWS}
        covered = set(earlier_rows) | {
            entry["id"].replace("site-", "").replace("-", "#", 1)
            for entry in table if entry["id"].startswith("site-")
        }
        for site, row_id in earlier_rows.items():
            assert row_id in by_id, f"the break row {row_id} is gone from the table"
            assert any(
                test.startswith("tests/lint/test_lint_close_frame.py")
                for test in by_id[row_id]["tests"]
            ), (row_id, "names no test of the frame")
        self.assertEqual(site_ids, covered, "sites whose break row is missing or extra")


class TestCannotMeasureInput(unittest.TestCase):
    """3.1: an input the frame checker cannot read is a cannot-measure
    problem, no raise (WR-lint-first-5): an unreadable folder and an
    unreadable SKILL.md, each measured as a user who owns nothing by mode."""


    def setUp(self):
        import os

        if hasattr(os, "geteuid") and os.geteuid() == 0:
            self.skipTest("the run is root: mode 0 does not refuse")

    def test_an_unreadable_skills_directory_cannot_measure(self):
        import os

        with tempfile.TemporaryDirectory(prefix="vsdd-frame-io-") as td:
            plugin = _plant({"probe": CLEAN}, td)
            os.chmod(plugin / "skills", 0o000)
            try:
                problems = SL.skill_frame_problems(plugin, FIXTURE_ROSTER)
            finally:
                os.chmod(plugin / "skills", 0o700)
        assert len(problems) == 1, problems
        assert problems[0].startswith("cannot measure: skills/ cannot be listed"), problems

    def test_an_unreadable_skill_directory_cannot_measure(self):
        import os

        with tempfile.TemporaryDirectory(prefix="vsdd-frame-io-") as td:
            plugin = _plant({"probe": CLEAN}, td)
            os.chmod(plugin / "skills" / "probe", 0o000)
            try:
                problems = SL.skill_frame_problems(plugin, FIXTURE_ROSTER)
            finally:
                os.chmod(plugin / "skills" / "probe", 0o700)
        assert len(problems) == 1, problems
        assert problems[0].startswith("cannot measure: skills/probe/ cannot be listed"), problems

    def test_an_unreadable_skill_file_cannot_measure(self):
        import os

        with tempfile.TemporaryDirectory(prefix="vsdd-frame-io-") as td:
            plugin = _plant({"probe": CLEAN}, td)
            os.chmod(plugin / "skills" / "probe" / "SKILL.md", 0o000)
            try:
                problems = SL.skill_frame_problems(plugin, FIXTURE_ROSTER)
            finally:
                os.chmod(plugin / "skills" / "probe" / "SKILL.md", 0o600)
        assert len(problems) == 1, problems
        assert problems[0].startswith("cannot measure: skills/probe/SKILL.md cannot be read"), problems


class TestShLineGrammar(unittest.TestCase):
    """F-d's grammar, built (WR-lint-first-10): every word of an ``sh`` line
    a whole ``<placeholder>``, a bare word of the safe characters, or one
    single-quoted string. Each form outside the grammar is named; the live
    lines of the shipped tree pass."""

    FORMS = {
        "double quote": 'vsdd status "a b"',
        "separator": "vsdd status; rm -rf x",
        "pipe": "vsdd status | tee out",
        "ampersand": "vsdd status && echo hi",
        "dollar": "vsdd note $HOME",
        "backtick": "vsdd status `id`",
        "redirect": "vsdd status > out.txt",
    }

    def test_each_form_outside_the_grammar_is_named(self):
        for name, line in self.FORMS.items():
            with self.subTest(form=name):
                problems = SL._frame_sh_line_problems(line, "skills/probe/SKILL.md", "probe")
                assert problems, f"the form {name} passed"
                assert any("is outside the grammar" in p for p in problems), (name, problems)

    def test_an_unclosed_quote_is_named(self):
        problems = SL._frame_sh_line_problems("vsdd status 'unfinished", "skills/probe/SKILL.md", "probe")
        assert any("unclosed single quote" in p for p in problems), problems

    def test_the_forms_of_the_grammar_pass(self):
        label, name = "skills/probe/SKILL.md", "probe"
        assert SL._frame_sh_line_problems("vsdd status --json", label, name) == []
        assert SL._frame_sh_line_problems("vsdd obs logs --tail 50 --json", label, name) == []
        assert SL._frame_sh_line_problems("vsdd defer add --title '<title>' --json", label, name) == []
        assert SL._frame_sh_line_problems("vsdd init --auto-allow <scope>", label, name) == []
        assert SL._frame_sh_line_problems("vsdd driver pause <decision id>", label, name) == []


if __name__ == "__main__":
    unittest.main()
