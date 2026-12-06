"""Unit agents-support lint: the six support methods, the two agent files and
the shipped methods they extend (wave-2 plan rewrite/plans/widen/wave-2/
agents-support.md sections 3, 5.4 and 7).

Held here, because ``AF``'s per-method tables (``METHOD_GATE``, ``METHOD_DATA``,
``BUILDER_METHODS``, ``COMMITTING_METHODS``) carry no rows for the six until
``lint-close`` takes them (RESOLUTIONS-agents.md SA-h, the plan's 3.5): the
shared name ``L.SUPPORT_METHODS`` below holds, per method, its agent, closing
gate, data schema and whether it commits.

- the five building methods carry the frame sentences of ``AF`` (M2, M1, the
  blocked sentence, the re-run bullet, the M4 stop) and commit with ``gate
  green``; the commit sentence carries "with no attribution line" (RB-5), the
  one held form of the clause for every committing method of A5;
- ``docs-drift`` writes nothing, ends no gate, and its finding key is
  ``finding-key.md``'s form with ``<category>`` replaced by ``docs`` (D6), and
  its step 3 names every required field of ``finding.schema.json``;
- each agent lists exactly its five methods and agrees with ``AF
  .AGENT_METHODS``; every ``## Finish`` on disk obeys the job-gate rule (5.4),
  read over every spelling a job closing command can take (WR-agents-support-2);
- every agent file's tools line parses with the shipped reader and quotes an
  MCP name (L2-c2-b6-fix-1); every ``paths.<class>`` the nine name is an
  unsuffixed write class of its agent's wall row; every ``assets/`` path the
  nine cite exists, and the demo CI job keeps its five steps with the
  vhs-action pin (WB-export-4); the pinned sentences p1 to p15, c1 to c4; the
  three commands of row 9 -- registered, wall-allowed, each ``vsdd`` call the
  whole command of its own Bash call, every ``git `` span inside a command
  family of ``vsdd.rules.auto_allow.FAMILY`` that its agent's wall row grants
  (WR-agents-support-3);
- each row's ``data`` names the schema whose required fields the method's
  ``## Result`` spells in backticks, as ``AF`` checks ``METHOD_DATA``; a data
  name with neither a shipped schema nor a fallback entry is reported, never
  read as no required fields (WR-agents-support-C1-3).

Each check runs over the shipped files and, in a break test, over a scratch
copy with one defect introduced, so a miss is loud, never skipped -- and every
break test runs the same function its live test runs, never a private replica
of it (WR-agents-support-C1-2, held by an ast-based structural test).
"""

from __future__ import annotations

import ast
import importlib.util
import json
import re
import sys
import tomllib
import unittest
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"
sys.path.insert(0, str(PLUGIN / "py"))


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


#: The frame's sentences and tables, loaded by path (plan section 4).
AF = _load_module("test_agent_files_support", NEXT / "tests" / "lint" / "test_agent_files.py")

#: 3.5: per support method its agent, closing gate, data schema and whether it
#: commits. This unit's rows of the tables ``AF`` lacks; ``lint-close`` takes
#: them from here.
SUPPORT_METHODS: dict[str, dict] = {
    "ci": {"agent": "devops", "gate": "green", "data": "implement-data", "commits": True},
    "toolchain": {"agent": "devops", "gate": "green", "data": "implement-data", "commits": True},
    "observability": {"agent": "devops", "gate": "green", "data": "implement-data", "commits": True},
    "claude-md": {"agent": "technical-writer", "gate": "green", "data": "implement-data", "commits": True},
    "release-notes": {"agent": "technical-writer", "gate": "green", "data": "implement-data", "commits": True},
    "docs-drift": {"agent": "technical-writer", "gate": None, "data": "sweep-data", "commits": False},
}
#: The nine methods of package A5 the unit's files and lints are about (plan 1.1/1.2).
THE_NINE = ("ci", "toolchain", "observability", "docs-drift", "claude-md", "release-notes",
            "docs", "repo-setup", "demo")
#: The six this unit ships, read from the table (plan 1.1).
THE_SIX = tuple(SUPPORT_METHODS)
#: The five building methods; the sixth, docs-drift, is the sweep (plan 3.1).
BUILDING = tuple(name for name, row in SUPPORT_METHODS.items() if row["gate"] is not None)
OWNER_OF = {name: AF.METHOD_OWNERS[name] for name in THE_NINE}

WALLS = tomllib.loads((PLUGIN / "py" / "vsdd" / "policy" / "walls.toml").read_text(encoding="utf-8"))
CALLERS = WALLS["callers"]


def _method(name: str) -> str:
    return (PLUGIN / "methods" / f"{name}.md").read_text(encoding="utf-8")


def _methods() -> dict:
    return {p.stem: p.read_text(encoding="utf-8") for p in sorted((PLUGIN / "methods").glob("*.md"))}


def _agent(name: str) -> str:
    return (PLUGIN / "agents" / f"{name}.md").read_text(encoding="utf-8")


#: The data schemas not shipped yet (plan 3.1 spells their fields): a row is
#: held to these names until the schema lands (WR-agents-support-C1-3).
DATA_FIELD_FALLBACK = {"sweep-data": ("sweep", "findings", "fixable")}

#: The form of a git command auto-allow approves (rules/auto-allow.md):
#: exactly ``-C`` and its one value may stand between ``git`` and the
#: subcommand, as the shipped ``auto_allow._git_form`` reads it
#: (WR-agents-support-3). No second list of git's options lives here.
GIT_FORM = "a git form auto-allow does not approve (git [-C <dir>] <sub>)"

#: The git sentence's one home (tests/lint/test_method_command_spelling.py,
#: whose ``GIT_SENTENCE`` the reader below reads): the teaching span comes
#: from there, compared whole, and is typed nowhere in this file.
SPELLING_HOME = NEXT / "tests" / "lint" / "test_method_command_spelling.py"


def _git_subcommand(span_body: str) -> tuple[list, str | None]:
    """The words standing before the subcommand, and the subcommand, of a git
    command body -- the text after ``git `` -- read as rules/auto-allow.md
    gives the form: skip exactly ``-C`` and its one value, and take the next
    word that is no option as the subcommand. Every dashed word before it is
    returned for reporting; the subcommand is None when no word remains."""
    words = span_body.split()
    index = 2 if words[:1] == ["-C"] else 0
    before: list = []
    while index < len(words) and words[index].startswith("-"):
        before.append(words[index])
        index += 1
    return before, (words[index] if index < len(words) else None)


def _teaching_git_spans() -> set:
    """The git sentence's own teaching span(s), read from the sentence's one
    home: the sentence's spans whose subcommand slot holds a placeholder --
    today exactly one, the span of ``git -C <worktree>`` whose verb slot
    holds the placeholder. A method's git span is spared only when it IS
    that span, compared whole: the placeholder verb is the spelling the
    sentence teaches, not a call to name (ORCH-674)."""
    home = _load_module("spelling_home_of_the_agents_walker", SPELLING_HOME)
    spans: set = set()
    for match in TestCommands.GIT_SPAN_RE.finditer(home.GIT_SENTENCE):
        _, sub = _git_subcommand(match.group(1))
        if sub is not None and sub.startswith("<"):
            spans.add(match.group(0))
    return spans


def _git_family_problems(texts: dict) -> list:
    """WR-agents-support-3 (b): each ``git `` span is read the form
    rules/auto-allow.md gives, and the subcommand is mapped through
    ``vsdd.rules.auto_allow.FAMILY`` -- imported, never copied. Words other
    than ``-C <dir>`` before the subcommand, and any subcommand outside
    FAMILY, are reported as a form auto-allow does not approve; a family the
    agent's wall row does not grant, as before. A dashed word in the
    subcommand's slot is named as the one in the slot, and no option value
    is called a subcommand (widen-agents-support-r3-C1-1)."""
    from vsdd.rules.auto_allow import FAMILY

    teaching = _teaching_git_spans()
    problems = []
    for name, text in texts.items():
        agent = name if name in AF.AGENT_METHODS else OWNER_OF[name][0]
        granted = set(WALLS[f"vsdd-factory:{agent}"].get("commands", []))
        for match in TestCommands.GIT_SPAN_RE.finditer(text):
            if match.group(0) in teaching:
                continue
            before, sub = _git_subcommand(match.group(1))
            if before or sub is None or sub not in FAMILY:
                if before:
                    detail = f": {before[0]!r} stands where the form puts the subcommand"
                elif sub is None:
                    detail = ": no subcommand follows"
                else:
                    detail = f": the subcommand {sub!r} is no key of vsdd.rules.auto_allow.FAMILY"
                problems.append(f"{name}: names {match.group(0)}, which is {GIT_FORM}{detail}")
                continue
            family = FAMILY[sub]
            if family not in granted:
                problems.append(
                    f"{name}: names {match.group(0)}, and the family {family} is not in the {agent} "
                    f"row's commands {sorted(granted)}"
                )
    return problems


def _support_problems(rows: dict, methods: dict) -> list:
    """3.5: each row held to ``AF.METHOD_OWNERS`` and to the method text: the
    literal ``gate <gate>`` in ## Finish, or no ``gate `` at all when the gate
    is None, the M2 git clauses exactly when the method commits, and the data
    column held to the method's ## Result as ``AF`` holds ``METHOD_DATA``: every
    required name of ``schemas/<data>.schema.json`` spelled there in backticks
    (WR-agents-support-C1-3)."""
    problems = []
    for name, row in rows.items():
        owners = AF.METHOD_OWNERS.get(name)
        if owners != [row["agent"]]:
            problems.append(f"methods/{name}.md: SUPPORT_METHODS says agent {row['agent']!r}, the owner table says {owners!r}")
        finish = AF.section(methods[name], "## Finish")
        if row["gate"] is None:
            if "gate " in finish:
                problems.append(f"methods/{name}.md: SUPPORT_METHODS says no gate, and ## Finish names one")
        elif f"gate {row['gate']}" not in finish:
            problems.append(f"methods/{name}.md: ## Finish does not name gate {row['gate']}")
        inputs = AF.section(methods[name], "## Inputs")
        for clause in (AF.M2_ATTRIBUTION_SENTENCE, AF.M2_SANDBOX_SENTENCE):
            if (clause in inputs) != row["commits"]:
                problems.append(
                    f"methods/{name}.md: the M2 git clause held={clause in inputs}, commits={row['commits']!r}"
                )
        schema_path = PLUGIN / "schemas" / f"{row['data']}.schema.json"
        if schema_path.is_file():
            required = sorted(json.loads(schema_path.read_text(encoding="utf-8"))["required"])
        elif row["data"] in DATA_FIELD_FALLBACK:
            required = list(DATA_FIELD_FALLBACK[row["data"]])
        else:
            # WR-agents-support-C1-3: a name the lint cannot measure is
            # reported, never read as no required fields.
            problems.append(
                f"methods/{name}.md: the row's data {row['data']} names no shipped schema "
                "and no fallback: cannot measure"
            )
            continue
        result = AF.section(methods[name], "## Result")
        for field in required:
            if f"`{field}`" not in result:
                problems.append(
                    f"methods/{name}.md: the row's data {row['data']} needs `{field}` named in ## Result"
                )
    return problems


def _parse_after_demo_problems(text: str) -> list:
    """WR-agents-support-5: ci writes the demo job (c3) before it parses, so a
    demo job written from the asset is parsed too."""
    steps = AF.section(text, "## Steps")
    c3_at = steps.find("Where the story asks for the demo job")
    parse_at = steps.find("Parse each file written.")
    if c3_at < 0 or parse_at < 0:
        return ["methods/ci.md: the demo-job step or the parse step is missing"]
    if parse_at > c3_at:
        return []
    return ["methods/ci.md: the parse step runs before the demo-job step"]


class TestBuildingMethods(unittest.TestCase):
    """L::methods: the five building methods carry the frame sentences."""

    #: RB-5 (WR-agents-support-7): the one held spelling of the commit clause,
    #: read off ``AF.M2_ATTRIBUTION_SENTENCE``.
    COMMIT_FORM = "read commands only, with " + AF.M2_ATTRIBUTION_SENTENCE

    def test_building_methods_carry_the_frame_sentences(self):
        for name in BUILDING:
            with self.subTest(method=name):
                text = _method(name)
                self.assertRegex(text, rf"(?m)^# {re.escape(name)}$")
                inputs = AF.section(text, "## Inputs")
                for sentence in (
                    AF.M2_CD_SENTENCE,
                    AF.M2_CONFIG_SENTENCE,
                    AF.M2_ATTRIBUTION_SENTENCE,
                    AF.M2_SANDBOX_SENTENCE,
                    AF.ID_PATH_SENTENCE,
                ):
                    self.assertIn(sentence, inputs, f"methods/{name}.md: ## Inputs lacks {sentence!r}")
                self.assertIn("with no attribution line", inputs, f"methods/{name}.md: RB-5 wording")
                finish = AF.section(text, "## Finish")
                self.assertIn("gate green", finish, f"methods/{name}.md: ## Finish lacks gate green")
                self.assertIn(AF.FINISH_BACKGROUND_SENTENCE, finish, f"methods/{name}.md: ## Finish lacks the re-run sentence")
                result = AF.section(text, "## Result")
                self.assertIn("`test_defects`", result, f"methods/{name}.md: ## Result lacks `test_defects`")
                self.assertIn(AF.M4_STOP_SENTENCE, result, f"methods/{name}.md: ## Result lacks the stop sentence")

    def _commit_form_problems(self, name: str, text: str) -> list:
        # WR-agents-support-7: docs and repo-setup spell the RB-5 clause as the
        # six do, so A5 carries one form, not two.
        inputs = AF.section(text, "## Inputs")
        if self.COMMIT_FORM not in inputs:
            return [f"methods/{name}.md: the held commit form"]
        return []

    def test_the_other_committing_methods_hold_the_same_commit_form(self):
        for name in ("docs", "repo-setup"):
            with self.subTest(method=name):
                self.assertEqual(self._commit_form_problems(name, _method(name)), [])

    def test_break_restoring_the_old_commit_spelling_is_reported(self):
        broken = _method("docs").replace(
            self.COMMIT_FORM, "read commands only; no attribution line in a commit message"
        )
        problems = self._commit_form_problems("docs", broken)
        self.assertTrue(any("held commit form" in p for p in problems), problems)

    def test_the_six_stay_within_sixty_lines(self):
        for name in THE_SIX:
            text = _method(name)
            self.assertLessEqual(
                len(text.splitlines()), 60, f"methods/{name}.md is over the 60-line budget"
            )


class TestSupportMethodsTable(unittest.TestCase):
    """3.5: ``L.SUPPORT_METHODS``, the shared name lint-close takes over."""

    def test_each_row_holds_to_the_owner_table_and_the_text(self):
        methods = {name: _method(name) for name in SUPPORT_METHODS}
        self.assertEqual(_support_problems(SUPPORT_METHODS, methods), [])

    def test_break_setting_cis_gate_to_red_is_reported(self):
        broken_rows = {name: dict(row) for name, row in SUPPORT_METHODS.items()}
        broken_rows["ci"]["gate"] = "red"
        methods = {name: _method(name) for name in SUPPORT_METHODS}
        problems = _support_problems(broken_rows, methods)
        self.assertTrue(any("ci" in p and "gate red" in p for p in problems), problems)

    def test_break_pointing_cis_data_at_the_unshipped_sweep_schema_is_reported(self):
        # WR-agents-support-C1-3: the data column is read. sweep-data is not
        # shipped, so the row is held to plan 3.1's names -- `sweep`,
        # `findings`, `fixable` -- and ci's ## Result names none of them.
        broken_rows = {name: dict(row) for name, row in SUPPORT_METHODS.items()}
        broken_rows["ci"]["data"] = "sweep-data"
        methods = {name: _method(name) for name in SUPPORT_METHODS}
        problems = _support_problems(broken_rows, methods)
        self.assertTrue(any("ci" in p and "`sweep`" in p for p in problems), problems)

    def test_break_typing_a_data_name_with_no_schema_or_fallback_is_reported(self):
        # WR-agents-support-C1-3: a data name with neither a shipped
        # schemas/<data>.schema.json nor a DATA_FIELD_FALLBACK entry cannot be
        # measured, and is reported -- never read as no required fields. With
        # the fallback default read as no fields, this test passes again,
        # which is the break.
        broken_rows = {name: dict(row) for name, row in SUPPORT_METHODS.items()}
        broken_rows["ci"]["data"] = "implemnt-data"
        methods = {name: _method(name) for name in SUPPORT_METHODS}
        problems = _support_problems(broken_rows, methods)
        self.assertTrue(
            any("ci" in p and "implemnt-data" in p and "cannot measure" in p for p in problems),
            problems,
        )


class TestDocsDrift(unittest.TestCase):
    """L::drift: the sweep writes nothing, names no gate, and keys like the source."""

    TEXT = None

    @classmethod
    def setUpClass(cls):
        cls.TEXT = _method("docs-drift")
        cls.finish = AF.section(cls.TEXT, "## Finish")
        cls.result = AF.section(cls.TEXT, "## Result")

    @staticmethod
    def _step3_problems(step3: str, required: list) -> list:
        return [name for name in required if f"`{name}`" not in step3]

    def test_no_gate_and_no_rerun_sentence_in_finish(self):
        self.assertNotIn("gate ", self.finish, "docs-drift has no closing command")
        self.assertNotIn(AF.FINISH_BACKGROUND_SENTENCE, self.finish)

    def test_the_three_field_names_in_backticks_in_the_result(self):
        # The names live once, in DATA_FIELD_FALLBACK, while the sweep schema
        # is unshipped (WR-agents-support-C1-3).
        for field in DATA_FIELD_FALLBACK["sweep-data"]:
            self.assertIn(f"`{field}`", self.result, f"## Result lacks `{field}`")

    def test_step_3_names_every_required_finding_field(self):
        # WR-agents-support-10: step 3 constructs a finding, so it names every
        # required field of the shipped finding schema.
        schema = json.loads((PLUGIN / "schemas" / "finding.schema.json").read_text(encoding="utf-8"))
        step3 = re.search(r"(?m)^3\. (.+)$", AF.section(self.TEXT, "## Steps")).group(1)
        self.assertEqual(self._step3_problems(step3, sorted(schema["required"])), [])

    def test_break_dropping_title_from_step_3_is_reported(self):
        # WR-agents-support-10: `title` is required, and it is the one the
        # built step 3 missed.
        broken = self.TEXT.replace("`title` one line naming the statement; ", "", 1)
        step3 = re.search(r"(?m)^3\. (.+)$", AF.section(broken, "## Steps")).group(1)
        problems = self._step3_problems(step3, ["title"])
        self.assertTrue(any("title" in p for p in problems), problems)

    def test_the_key_form_is_the_sources_with_docs_in_place_of_the_category(self):
        rule = (NEXT / "workflow-lib" / "finding-key.md").read_text(encoding="utf-8")
        self.assertIn("`<category>:<path>:<symbol or clause>`", rule, "finding-key.md changed its form")
        self.assertIn("`docs:<path>:<symbol or clause>`", self.TEXT, "the sweep's key departs from the source's form")


class TestAgentLists(unittest.TestCase):
    """L::lists: the two agent files list exactly the five methods of 3.3."""

    EXPECTED = {
        "devops": ["repo-setup", "ci", "toolchain", "observability", "fix-findings"],
        "technical-writer": ["docs", "docs-drift", "claude-md", "release-notes", "fix-findings"],
    }

    def test_each_agent_lists_its_five_methods_in_agreement_with_af(self):
        for name, expected in self.EXPECTED.items():
            with self.subTest(agent=name):
                text = _agent(name)
                self.assertEqual(sorted(AF.listed_methods(text)), sorted(expected))
                self.assertEqual(set(AF.listed_methods(text)), set(AF.AGENT_METHODS[name]))

    def test_fix_findings_stays_listed_by_both(self):
        # Row 10: a fix pass of a chore or docs story reaches the same agent.
        for name in self.EXPECTED:
            self.assertIn("fix-findings", AF.listed_methods(_agent(name)))


class TestFinishRerunRule(unittest.TestCase):
    """L::rerun: 5.4 over every method on disk, with the row 15 fixtures.

    WR-agents-support-2: the grammar is total, it consults no list of
    spellings, and it reads the Finish by block, never by sentence. The
    check removes every literal backticked ``gate <name>`` span -- the names
    taken from ``AF.JOB_GATE_NAMES`` -- and then holds three clauses to what
    remains: a whole block that still holds both the whole word ``gate``
    (any case) and a whole-word job-gate name is reported as a closing
    command the lint cannot read; a Finish that says ``closing command``,
    not preceded by ``No ``, over no backticked ``gate <name>`` span of any
    name, is reported as unreadable; and the re-run sentence is required
    exactly when a literal job-gate span stands.
    """

    #: The literal backticked closing command: the span starts `gate red` or
    #: `gate green` (flags may follow, as `gate red --refreeze`).
    LITERAL_RE = re.compile(r"`gate (?:%s)(?:\s[^`]*)?`" % "|".join(sorted(AF.JOB_GATE_NAMES)))
    #: A backticked `gate <name>` span of any name, job gate or not, with any
    #: flags the span may carry.
    ANY_GATE_SPAN_RE = re.compile(r"`gate [a-z][a-z-]*(?:\s[^`]*)?`")

    GATE_WORD_RE = re.compile(r"\bgate\b", re.IGNORECASE)
    NAME_RE = re.compile(r"\b(?:%s)\b" % "|".join(sorted(AF.JOB_GATE_NAMES)), re.IGNORECASE)

    #: Fifteen spellings of a job closing command the previous grammars -- the
    #: mention list of the first round, a bare backticked ``gate <name>`` --
    #: read as no job. One fixture per spelling; none carries the re-run
    #: sentence, and every one must be named.
    SPELLINGS = (
        "Close the run (`vsdd gate green`).",
        "Close the run (gate green).",
        "Close the run (`gate  green`).",
        "Close the run (`gate Green`).",
        "Run the green gate as given.",
        "Run the `green` gate.",
        "Run gate `green` as given.",
        "Run the gate named green.",
        "Run the closing command (`vsdd gate` with `green`).",
        "Run `gate-green` as given.",
        "Close with the green-gate command.",
        "Run the gate (green) as given.",
        "Run the closing command as given: `gate`, `green`.",
        "Run the closing gate, `green`, as given.",
        "Run the gate: green.",
    )

    #: A line that opens a list item: a dash, a star, or an ordinal with a
    #: ``.`` or a ``)`` -- each such line starts a new block of the Finish.
    LIST_ITEM_RE = re.compile(r"(?:[-*]|\d+[.)])\s+")

    def _finish_blocks(self, section: str) -> list:
        """The section read by block, never by sentence (WR-agents-support-2):
        a cut falls at every blank line and at every line that opens a list
        item, whose marker is dropped; a block's remaining lines, indented or
        not, join with one space. Clause (i) holds to each whole block, so a
        name and ``gate`` parted by a wrap, by a sentence end, or across the
        neighbouring lines of one paragraph are still read together."""
        blocks: list = []
        lines: list = []
        for raw in section.splitlines():
            line = raw.strip()
            opener = self.LIST_ITEM_RE.match(line)
            if opener:
                if lines:
                    blocks.append(" ".join(lines))
                    lines = []
                text = line[opener.end():].strip()
                if text:
                    lines = [text]
            elif not line:
                if lines:
                    blocks.append(" ".join(lines))
                    lines = []
            else:
                lines.append(line)
        if lines:
            blocks.append(" ".join(lines))
        return blocks

    def _rule_problems(self, methods: dict) -> list:
        problems = []
        for name, text in methods.items():
            finish = AF.section(text, "## Finish")
            literal = bool(self.LITERAL_RE.search(finish))
            has_sentence = AF.FINISH_BACKGROUND_SENTENCE in finish
            stripped = self.LITERAL_RE.sub("", finish)
            for block in self._finish_blocks(stripped):
                if self.GATE_WORD_RE.search(block) and self.NAME_RE.search(block):
                    problems.append(
                        f"methods/{name}.md: ## Finish closes with a job command spelled {block!r}, "
                        "which this lint cannot read as the literal `gate red` or `gate green`"
                    )
            # clause (ii) reads the Finish with its whitespace flattened, so a
            # mention wrapped over a line break is still found, and the `No `
            # test runs on the flattened text.
            flat = re.sub(r"\s+", " ", finish)
            if not literal and not self.ANY_GATE_SPAN_RE.search(finish):
                plain_occurrences = [
                    match
                    for match in re.finditer(r"closing command", flat)
                    if flat[max(0, match.start() - 3):match.start()] != "No "
                ]
                if plain_occurrences:
                    problems.append(
                        f"methods/{name}.md: ## Finish says 'closing command' over no backticked "
                        "`gate <name>` span of any name, which this lint cannot read"
                    )
            if literal and not has_sentence:
                problems.append(f"methods/{name}.md: ## Finish closes with a job command and lacks the re-run sentence")
            if has_sentence and not literal:
                problems.append(f"methods/{name}.md: ## Finish carries the re-run sentence, but no closing command is a job")
        return problems

    def _fixture(self, finish_line: str) -> str:
        return (
            "# fixture\n\n## Finish\n- " + finish_line + "\n- " + AF.FINISH_BACKGROUND_SENTENCE
            + "\n\n## Result\nx\n"
        )

    def test_every_method_on_disk_follows_the_job_gate_rule(self):
        self.assertEqual(self._rule_problems(_methods()), [])

    def test_a_literal_job_gate_with_the_sentence_passes(self):
        good = self._fixture("Run the closing command as given (`gate green`).")
        self.assertEqual(self._rule_problems({"fixture": good}), [])

    def test_a_job_gate_without_the_sentence_fails(self):
        bad = "# fixture\n\n## Finish\n- Run the closing command as given (`gate green`).\n\n## Result\nx\n"
        problems = self._rule_problems({"fixture": bad})
        self.assertTrue(
            any("lacks the re-run sentence" in p for p in problems),
            "row 15: the missing sentence must be named",
        )

    def test_the_sentence_without_a_job_gate_fails(self):
        bad = self._fixture("Run the closing command as given (`gate demo`).")
        problems = self._rule_problems({"fixture": bad})
        self.assertTrue(any("no closing command is a job" in p for p in problems), "row 15: the stray sentence must be named")

    def test_each_unreadable_spelling_is_caught(self):
        # WR-agents-support-2, one fixture per spelling: with no re-run
        # sentence, each spelling is still named as one the lint cannot read.
        for line in self.SPELLINGS:
            with self.subTest(spelling=line):
                problems = self._rule_problems({"fixture": self._fixture(line)})
                joined = "\n".join(problems)
                self.assertTrue(
                    "cannot read" in joined or "unreadable" in joined,
                    f"the spelling went unnoticed: {joined}",
                )


    def test_a_block_cut_at_a_blank_line_keeps_lines_apart(self):
        # widen-agents-support-r3-C2-1 (a): the cut at a blank line is held
        # by a test of its own -- two neighbouring lines of content are two
        # blocks, so a job-gate spelling does not reach across the blank.
        finish = (
            "# fixture\n\n## Finish\n"
            + "- Run the closing command as given (`gate green`).\n\n"
            + "Run the gate named green.\n"
            + "- " + AF.FINISH_BACKGROUND_SENTENCE + "\n\n## Result\nx\n"
        )
        problems = self._rule_problems({"fixture": finish})
        joined = "\n".join(problems)
        self.assertTrue("cannot read" in joined or "no closing command is a job" in joined,
                        f"the blank-line cut is lost: {joined}")
        # and the mechanism: the two lines are separate blocks
        blocks = self._finish_blocks("first line\n\nsecond line")
        self.assertEqual(blocks, ["first line", "second line"])

    def test_a_block_cut_at_a_numbered_or_star_opener_keeps_lines_apart(self):
        # widen-agents-support-r3-C2-1 (b): the numbered and star list
        # openers cut a block as the dash does. With LIST_ITEM_RE reduced to
        # the dash alone, a numbered opener would join the previous line.
        blocks = self._finish_blocks("first line\n2. second line\n* third line")
        self.assertEqual(blocks, ["first line", "second line", "third line"], blocks)
        finish = (
            "# fixture\n\n## Finish\n"
            + "- Run the closing command as given (`gate green`).\n"
            + "2. Run the gate named green.\n"
            + "- " + AF.FINISH_BACKGROUND_SENTENCE + "\n\n## Result\nx\n"
        )
        problems = self._rule_problems({"fixture": finish})
        joined = "\n".join(problems)
        self.assertTrue("cannot read" in joined or "no closing command is a job" in joined,
                        f"the numbered-opener cut is lost: {joined}")

    def test_a_no_closing_command_finish_is_no_job_and_the_plain_shape_is_reported(self):
        # WR-agents-support-2 (ii): "No closing command" reads as no job --
        # the arbitrate and reviewer shapes. But a Finish that says "the
        # closing command" and names no gate over no `gate <name>` span of any
        # name is a job the lint cannot read, and is reported; with the
        # job-gate-name condition restored it passes again, which is the break.
        plain = "# fixture\n\n## Finish\n- Run the closing command as given.\n\n## Result\nx\n"
        none = "# fixture\n\n## Finish\n- No closing command: return when every open finding has its ruling.\n\n## Result\nx\n"
        self.assertEqual(self._rule_problems({"none": none}), [])
        problems = self._rule_problems({"plain": plain})
        self.assertTrue(any("cannot read" in p for p in problems), problems)

    def test_a_flagged_non_job_gate_span_is_no_job(self):
        # WR-agents-support-2: a backticked `gate <name>` span of any name,
        # flags carried (`gate demo --x`), closes the job, so the plain-shape
        # complaint stays silent. With ANY_GATE_SPAN_RE blind to flags, the
        # span reads as no span and this fixture is reported again, which is
        # the break.
        fixture = self._finish("- Run the closing command as given (`gate demo --x`).")
        self.assertEqual(self._rule_problems({"fixture": fixture}), [])

    def test_a_wrapped_bullet_hiding_the_gate_name_is_reported(self):
        # WR-agents-support-2 (i), the comment brought to what the check
        # reads (widen-agents-support-r3-C2-1, part 3): clause (i) reads the
        # block, the unit the grammar reads -- the bullets and the sentences
        # of one block, not physical lines -- so the wrap between the name
        # and `gate` hides nothing. Read by line, the bullet passes again,
        # which is the break.
        wrapped = (
            "# fixture\n\n## Finish\n- Close the run with the green\n"
            "  gate as given; again while it prints state `pending`.\n\n## Result\nx\n"
        )
        problems = self._rule_problems({"fixture": wrapped})
        self.assertTrue(any("cannot read" in p for p in problems), problems)

    @staticmethod
    def _finish(body: str) -> str:
        return f"# fixture\n\n## Finish\n{body}\n\n## Result\nx\n"

    def test_a_bullet_split_by_a_sentence_end_is_one_block(self):
        # WR-agents-support-2 (a): the block, never the sentence, is the unit
        # clause (i) reads -- a name and `gate` in neighbouring sentences of
        # one bullet are still read together. With the blocks split at the
        # period, each sentence stands alone and these fixtures pass again,
        # which is the break.
        for line in (
            "Close the run with the green. The gate runs as given; again while it prints state `pending`.",
            "Run green. Gate as given.",
        ):
            with self.subTest(line=line):
                problems = self._rule_problems({"fixture": self._finish("- " + line)})
                self.assertTrue(any("cannot read" in p for p in problems), problems)

    def test_wrapped_prose_outside_a_bullet_is_one_block(self):
        # WR-agents-support-2 (b): the lines of one paragraph join -- a prose
        # Finish (the shape arbitrate, review-story-diff and security-review
        # read) hides the name behind its wrap no more than a bullet does.
        # Read line by line, the fixture passes again, which is the break.
        problems = self._rule_problems(
            {"fixture": self._finish("Close the run with the green\ngate as given; again while it prints state `pending`.")}
        )
        self.assertTrue(any("cannot read" in p for p in problems), problems)

    def test_a_bullet_continuation_need_not_be_indented(self):
        # WR-agents-support-2 (c): every line up to the next blank line or
        # list item joins the block, indented or not. Joining only indented
        # continuation lines, the unindented line stands alone and the
        # fixture passes again, which is the break.
        problems = self._rule_problems(
            {"fixture": self._finish("- Close the run with the green\ngate as given; again while it prints state `pending`.")}
        )
        self.assertTrue(any("cannot read" in p for p in problems), problems)

    def test_a_wrapped_numbered_item_is_one_block(self):
        # WR-agents-support-2 (d): a numbered item opens a block as a dash
        # does, its marker dropped. Reading only dash bullets, the item's
        # lines stand alone and the fixture passes again, which is the break.
        problems = self._rule_problems(
            {"fixture": self._finish("1. Close the run with the green\n   gate as given; again while it prints state `pending`.")}
        )
        self.assertTrue(any("cannot read" in p for p in problems), problems)

    def test_a_wrapped_closing_command_mention_is_still_found(self):
        # WR-agents-support-2 (e): clause (ii) reads the flattened Finish, so
        # a mention wrapped as `closing
        # command`, in a bullet or in prose, is still found. Matching over
        # the raw text, the wrap hides the mention and the fixtures pass
        # again, which is the break.
        for body in ("- Run the closing\n  command as given.", "Run the closing\ncommand as given."):
            with self.subTest(body=body):
                problems = self._rule_problems({"fixture": self._finish(body)})
                self.assertTrue(any("cannot read" in p for p in problems), problems)

    def test_break_the_arbitrate_green_gate_spelling_is_reported(self):
        # WR-agents-support-2 break: arbitrate's closing command spelled the
        # `green` gate way. The previous grammar, JOB_MENTION_RE restored,
        # reads no mention here and returns [] -- the miss this check repairs;
        # this fixture passes again under it.
        broken = "# fixture\n\n## Finish\n- Run the `green` gate as given; again while it prints state `pending`.\n\n## Result\nx\n"
        problems = self._rule_problems({"arbitrate": broken})
        self.assertTrue(any("arbitrate" in p and "cannot read" in p for p in problems), problems)

    def test_break_adding_the_sentence_to_demo_is_named(self):
        # Break (plan section 7): add the sentence to M/demo.md -- gate demo is
        # not a job, so the rule must fail loudly on the scratch copy.
        broken = _method("demo").replace(
            "## Finish\n", "## Finish\n- " + AF.FINISH_BACKGROUND_SENTENCE + "\n", 1
        )
        self.assertTrue(any("demo" in p for p in self._rule_problems({"demo": broken})))


class TestQuotedToolsLines(unittest.TestCase):
    """L::quoted: row 14, the shipped reader over every agent file on disk."""

    QUOTED = 'tools: "Read, mcp__context7__query-docs"'
    BARE = "tools: Read, mcp__context7__query-docs"

    def _fixture(self, tools_line: str) -> str:
        return (
            "---\nname: probe\ndescription: A probe agent.\nmodel: sonnet\neffort: xhigh\n"
            + tools_line
            + "\ncolor: green\nomitClaudeMd: true\n---\n\nBody.\n"
        )

    def test_a_quoted_fixture_parses_and_a_bare_one_raises(self):
        import vsdd.frontmatter as fm

        parsed = fm.parse(self._fixture(self.QUOTED))
        self.assertEqual(parsed["tools"], "Read, mcp__context7__query-docs")
        with self.assertRaises(fm.FrontmatterError):
            fm.parse(self._fixture(self.BARE))

    def test_every_agent_file_parses_and_quotes_an_mcp_name(self):
        import vsdd.frontmatter as fm

        for path in sorted((PLUGIN / "agents").glob("*.md")):
            with self.subTest(agent=path.stem):
                text = path.read_text(encoding="utf-8")
                fm.parse(text)  # the reader the platform ships: a refusal here is loud
                for line in text.splitlines():
                    if line.startswith("tools:") and "mcp__" in line:
                        self.assertTrue(
                            line.startswith('tools: "'),
                            f"agents/{path.stem}.md: the tools line names an MCP tool and is not quoted",
                        )

    def test_break_unquoting_demo_recorder_is_raised(self):
        # Break (plan section 7): unquote A/demo-recorder.md's tools line.
        import vsdd.frontmatter as fm

        text = _agent("demo-recorder")
        match = re.search(r"(?m)^tools: (.+)$", text)
        broken = text.replace(match.group(0), "tools: " + match.group(1).strip('"'))
        self.assertNotIn('tools: "', broken)
        with self.assertRaises(fm.FrontmatterError, msg="the unquoted line must be refused by the shipped reader"):
            fm.parse(broken)


class TestPathsClasses(unittest.TestCase):
    """L::paths: every paths.<class> the nine name is an unsuffixed write class
    of its agent's wall row (`_` in the config key is `-` in the class)."""

    @staticmethod
    def _unsuffixed_classes(agent: str) -> set:
        row = WALLS[f"vsdd-factory:{agent}"]
        return {entry for entry in row.get("write", []) if ":" not in entry and "@" not in entry}

    def _path_problems(self, methods: dict) -> list:
        problems = []
        for name, text in methods.items():
            for agent in OWNER_OF[name]:
                grants = self._unsuffixed_classes(agent)
                for key in re.findall(r"paths\.([a-z_]+)", text):
                    cls = key.replace("_", "-")
                    if cls not in grants:
                        problems.append(
                            f"methods/{name}.md: names paths.{key}, and {cls} is not an unsuffixed write class of {agent}"
                        )
        return problems

    def test_every_path_class_the_nine_name_is_granted(self):
        methods = {name: _method(name) for name in THE_NINE}
        self.assertEqual(self._path_problems(methods), [])

    def test_the_paths_keys_are_real_configuration_keys(self):
        schema = (PLUGIN / "schemas" / "config.schema.json").read_text(encoding="utf-8")
        path_keys = json.loads(schema)["properties"]["paths"]["properties"]
        named = set()
        for name in THE_NINE:
            named |= set(re.findall(r"paths\.([a-z_]+)", _method(name)))
        self.assertTrue(named, "the nine name no paths key at all")
        for key in sorted(named):
            self.assertIn(key, path_keys, f"paths.{key} is named by a method and missing from the configuration schema")

    def test_break_naming_paths_source_in_ci_is_reported(self):
        # Row 16 and the break: devops may create source only in a repo-setup
        # story, so paths.source in M/ci.md is out of scope.
        broken = _method("ci").replace("paths.ci", "paths.source")
        self.assertTrue(any("paths.source" in p for p in self._path_problems({"ci": broken})))


class TestAssets(unittest.TestCase):
    """L::assets: every assets/ path the nine cite exists; the demo CI job keeps
    its five steps and the vhs-action pin (WB-export-4)."""

    def _citations(self) -> dict:
        found = {}
        for name in THE_NINE:
            for path in re.findall(r"`(assets/[A-Za-z0-9._/-]+)`", _method(name)):
                found.setdefault(path, []).append(name)
        return found

    @staticmethod
    def _citation_problems(texts: dict) -> list:
        """The cited assets of each given text that are not shipped."""
        problems = []
        for name, text in texts.items():
            for path in re.findall(r"`(assets/[A-Za-z0-9._/-]+)`", text):
                if not (PLUGIN / path).is_file():
                    problems.append(f"methods/{name}.md: cites {path}, which is not shipped")
        return problems

    def test_every_cited_asset_exists(self):
        self.assertEqual(self._citation_problems({name: _method(name) for name in THE_NINE}), [])

    def test_c1_to_c3_name_the_four_files(self):
        self.assertIn("assets/demo/AC.tape", self._citations())
        self.assertIn("assets/demo/AC.spec.ts", self._citations())
        self.assertIn("assets/scaffold/justfile", self._citations())
        self.assertIn("assets/demo/demo-ci.yml", self._citations())

    def test_the_demo_ci_job_keeps_its_five_steps_and_the_vhs_action_pin(self):
        # WB-export-4 (XF4): the file is cited first by ci.md; the five steps
        # and the pin of 2026-11-25 are confirmed here by parsing it.
        text = (PLUGIN / "assets" / "demo" / "demo-ci.yml").read_text(encoding="utf-8")
        under_steps = text.split("steps:", 1)[1]
        step_lines = [ln for ln in under_steps.splitlines() if re.match(r"\s+- name: ", ln)]
        self.assertEqual(len(step_lines), 5, f"demo-ci.yml: expected five steps, found {len(step_lines)}")
        pin = re.search(r"charmbracelet/vhs-action@([0-9a-f]+)", text)
        self.assertIsNotNone(pin, "demo-ci.yml: the vhs-action use is not pinned")
        self.assertEqual(len(pin.group(1)), 40, "demo-ci.yml: the vhs-action pin is not a full commit id")

    def test_break_citing_a_missing_asset_is_reported(self):
        broken = _method("demo").replace("assets/demo/AC.tape", "assets/demo/AC.tap")
        self.assertNotIn("assets/demo/AC.tape`", broken)
        problems = self._citation_problems({"demo": broken})
        self.assertTrue(any("assets/demo/AC.tap" in p for p in problems), problems)


class TestPinnedSentences(unittest.TestCase):
    """L::pinned: p1 to p15 and c1 to c4, in the file and section 3.2 gives.
    PD is read from AF, so a rewording of the phrase fails here, not on a run.
    The method's own standing orders (p4, p5, p8, p13, p14) close ## Steps
    (WR-agents-support-6), so their section cells say ## Steps."""

    PD = AF.PLUGIN_DIR_PHRASE

    PINNED = {
        "ci": [
            ("## Steps", "Where the story asks for the demo job, start from `assets/demo/demo-ci.yml` " + PD + "."),
            ("## Steps", "A first run of the pipeline on its host is named in `summary` as not run."),
            ("## Steps", '`summary` also names the line `ci = "required"` of `[delivery]`, for a person to set once the pipeline has run.'),
            ("## Steps", "A command or glob missing from `factory.toml`: `blocked`, kind `environment`, naming the line to add."),
            ("## Steps", "A file the story asks for outside your write scope: `blocked`, kind `spec_gap`, naming the file. Do not write it another way."),
            ("## Steps", "No secret value in any file: name the host's secret by reference."),
            ("## Steps", "Change no setting of the repository on its host."),
        ],
        "toolchain": [
            ("## Steps", "A command or glob missing from `factory.toml`: `blocked`, kind `environment`, naming the line to add."),
            ("## Steps", "A file the story asks for outside your write scope: `blocked`, kind `spec_gap`, naming the file. Do not write it another way."),
            ("## Steps", "Never make a command pass by weakening it, unless the story says so."),
        ],
        "observability": [
            ("## Steps", "A name the code does not have is named in `summary` as unverified, never invented."),
            ("## Steps", "A command or glob missing from `factory.toml`: `blocked`, kind `environment`, naming the line to add."),
            ("## Steps", "A file the story asks for outside your write scope: `blocked`, kind `spec_gap`, naming the file. Do not write it another way."),
            ("## Steps", "No secret value in any file: name the host's secret by reference."),
            ("## Do not", "Start, stop or reset the plugin's own observability stack: a person does."),
        ],
        "docs-drift": [
            ("## Steps", "`fixable` holds only keys of `findings`."),
            ("## Steps", "Write nothing: no file, no commit."),
            ("## Finish", "A path that is missing or unreadable, or a comparison that did not run, means `blocked`, never `done` with an empty `findings` list."),
            ("## Finish", "No drift is `done` with both lists empty; `summary` says how many statements you checked."),
        ],
        "claude-md": [
            ("## Steps", "Keep what a person wrote that is still true; name each removal in `summary`."),
            ("## Do not", "A build convention belongs in the conventions file, which is not yours: name it in `summary`."),
            ("## Do not", "Describe the factory's process, gates or agents."),
        ],
        "release-notes": [
            ("## Steps", "A story that names no release and no commit range: `blocked`, kind `spec_gap`."),
            ("## Steps", "Never edit the change log the tool renders (`release.changelog` of the configuration)."),
            ("## Do not", "Copy commit subjects as notes."),
        ],
        "demo": [
            ("## Steps", "`ok` false, or `ready` false, means `blocked`, with its `error` or the `log` it names."),
            (
                "## Steps",
                "A terminal script may start from `assets/demo/AC.tape` and a browser script from `assets/demo/AC.spec.ts`, "
                + PD + ": Read it, fill every placeholder, and Write your copy into the evidence directory.",
            ),
        ],
        "repo-setup": [
            ("## Steps", "Where the story lists a task runner, start from `assets/scaffold/justfile` " + PD + "."),
        ],
    }

    def _pinned_problems(self, name: str, text: str) -> list:
        return [
            f"methods/{name}.md {section_heading}: lacks {sentence!r}"
            for section_heading, sentence in self.PINNED[name]
            if sentence not in AF.section(text, section_heading)
        ]

    def test_each_pinned_sentence_is_in_its_file_and_section(self):
        for name in self.PINNED:
            with self.subTest(method=name):
                self.assertEqual(self._pinned_problems(name, _method(name)), [])

    #: The negation words of D15 (WR-agents-product-F1-4): a Do-not bullet
    #: whose first or second word is one of these states what not to do in
    #: the negative twice over.
    NEGATIONS = frozenset({"no", "not", "never", "nothing", "none"})

    @classmethod
    def _do_not_problems(cls, name: str, text: str) -> list:
        # WR-agents-support-6, widened to D15 (WR-agents-product-F1-4): a
        # ## Do not bullet whose first or second word is no, not, never,
        # nothing or none states what not to do as a double negative; the
        # pinned sentences that read that way close ## Steps instead. The
        # first word is the bullet's first word after the dash, the second
        # the next, so '- Write no file: ...' is caught by its second.
        problems = []
        for line in AF.section(text, "## Do not").splitlines():
            if not line.startswith("- "):
                continue
            leading = line[2:].split()[:2]
            if any(word.lower().strip(":,.") in cls.NEGATIONS for word in leading):
                problems.append(
                    f"methods/{name}.md: the Do-not bullet reads as a double negative: {line!r}"
                )
        return problems

    def test_no_do_not_bullet_is_a_negated_sentence(self):
        # Held over every method on disk.
        for name, text in _methods().items():
            with self.subTest(method=name):
                self.assertEqual(self._do_not_problems(name, text), [])

    def test_d15_negations_in_each_spelling_are_named(self):
        # D15 (WR-agents-product-F1-4): a negation as the first or the
        # second word of a Do-not bullet is named, in each of the five
        # spellings. The narrow spellings this check began with (- No ,
        # - Never , - Write nothing) are cases of the clause, not the clause.
        spellings = (
            "- No secret value in a file: name the host's secret by reference.",
            "- Not the runner's task: the story's own lanes run it.",
            "- Never call vsdd another way: the launcher finds it.",
            "- Write nothing under the walls: the gate refuses the rest.",
            "- Ship none of the drafts: the record carries one.",
            "- Touch nothing outside the lane: the walls refuse it.",
        )
        for bullet in spellings:
            with self.subTest(bullet=bullet):
                broken = _method("ci").replace("## Do not\n", f"## Do not\n{bullet}\n", 1)
                problems = self._do_not_problems("ci", broken)
                self.assertTrue(any("double negative" in p for p in problems), problems)

    def test_break_moving_a_secret_sentence_back_into_do_not_is_reported(self):
        # WR-agents-support-6 break: the sentence back in ## Do not.
        broken = _method("ci").replace(
            "## Do not\n", "## Do not\n- No secret value in any file: name the host's secret by reference.\n", 1
        )
        problems = self._do_not_problems("ci", broken)
        self.assertTrue(any("secret" in p for p in problems), problems)

    def test_ci_writes_the_demo_job_before_it_parses(self):
        # WR-agents-support-5: write, c3, parse -- the demo asset precedes the
        # parse step, so a demo job written from the asset goes parsed.
        self.assertEqual(_parse_after_demo_problems(_method("ci")), [])

    def test_break_swapping_the_parse_step_ahead_is_reported(self):
        text = _method("ci")
        c3_line = (
            "3. Where the story asks for the demo job, start from `assets/demo/demo-ci.yml` "
            "in the plugin directory (the parent of this file's `methods` folder).\n"
        )
        parse_line = "4. Parse each file written.\n"
        swapped = text.replace(c3_line, parse_line.replace("4.", "3."), 1).replace(
            parse_line, c3_line.replace("3.", "4."), 1
        )
        self.assertEqual(swapped.count("Parse each file written."), 1, "the swap lost a step")
        self.assertTrue(_parse_after_demo_problems(swapped), "the swapped order went unnoticed")

    def test_break_deleting_p7_is_reported(self):
        broken = _method("docs-drift").replace(
            "A path that is missing or unreadable, or a comparison that did not run, means `blocked`, "
            "never `done` with an empty `findings` list.\n",
            "",
        )
        problems = self._pinned_problems("docs-drift", broken)
        self.assertTrue(any("never `done`" in p for p in problems), problems)


class TestCommands(unittest.TestCase):
    """L::commands: row 9 over the six and the two agent files -- the three
    commands named, registered, every call inside the agent's wall row, each
    `vsdd` call the whole command of its own Bash call, and each `git ` span
    inside a command family of the agent's wall row (WR-agents-support-3)."""

    DEVOPS_FILES = ("ci", "toolchain", "observability", "devops")
    TW_FILES = ("docs-drift", "claude-md", "release-notes", "technical-writer")

    #: The two `vsdd` calls row 9 names, whose sentence must carry the clause.
    VSDD_SPAN_RE = re.compile(r"`vsdd -C <project dir> (?:config --json|path <id>)`")
    WHOLE_COMMAND_CLAUSE = "the whole command of its own Bash call"
    #: Backticked spans that begin a git command, read as the form
    #: git [-C <dir>] <sub>: `git log ...`, `git -C <worktree> status --short`.
    GIT_SPAN_RE = re.compile(r"`git\s+([^`\n]+)`")

    def _texts(self) -> dict:
        texts = {name: _method(name) for name in THE_SIX}
        texts["devops"] = _agent("devops")
        texts["technical-writer"] = _agent("technical-writer")
        return texts

    @staticmethod
    def _allowed(agent: str) -> set:
        row = WALLS[f"vsdd-factory:{agent}"]
        allowed = set()
        for group in row.get("vsdd", []):
            for entry in CALLERS.get(group, []):
                allowed.add(tuple(entry.split()))
        return allowed

    def _wall_problems(self, texts: dict) -> list:
        problems = []
        for name, text in texts.items():
            agent = name if name in AF.AGENT_METHODS else OWNER_OF[name][0]
            row = WALLS[f"vsdd-factory:{agent}"]
            allowed = self._allowed(agent)
            for span in re.findall(r"`([^`]+)`", text):
                if span.startswith("vsdd-factory:") or not re.match(r"(?:vsdd|gate)\b", span):
                    continue
                without = re.sub(r"--\S*", " ", span)
                without = re.sub(r"<[^`>\n]*>", " ", without)
                words = tuple(w for w in re.findall(r"[a-z][a-z-]*", without) if w not in ("vsdd", "C"))
                if not words:
                    continue
                covered = any(
                    words[: len(entry)] == entry or entry[: len(words)] == words for entry in allowed
                )
                if covered:
                    continue
                problems.append(f"{name}: names {span!r}, outside the {agent} row's vsdd groups {sorted(row.get('vsdd', []))}")
        return problems

    def _whole_command_problems(self, texts: dict) -> list:
        # WR-agents-support-3 (a): every sentence that names the config or the
        # path call holds 'the whole command of its own Bash call'.
        problems = []
        for name, text in texts.items():
            for match in self.VSDD_SPAN_RE.finditer(text):
                before = text.rfind(". ", 0, match.start())
                after = text.find(". ", match.end())
                window = text[before + 2 if before >= 0 else 0:after + 1 if after >= 0 else len(text)]
                if self.WHOLE_COMMAND_CLAUSE not in window:
                    problems.append(
                        f"{name}: names {match.group(0)} with no {self.WHOLE_COMMAND_CLAUSE!r} beside it"
                    )
        return problems

    def test_the_three_commands_are_named_where_row_9_says(self):
        texts = self._texts()
        for name in THE_SIX:
            self.assertIn("`vsdd -C <project dir> config --json`", texts[name], name)
        for name in BUILDING:
            self.assertIn("`vsdd -C <project dir> path <id>`", texts[name], name)
            self.assertIn("gate green", AF.section(texts[name], "## Finish"), name)
        self.assertIn("`vsdd -C <project dir> config --json`", texts["devops"])

    def test_every_named_command_is_registered(self):
        texts = self._texts()
        paths = {f"methods/{k}.md" if k in THE_SIX else f"agents/{k}.md": v for k, v in texts.items()}
        self.assertEqual(AF.subcommand_problems(paths), [])

    def test_every_command_sits_inside_the_agents_wall_row(self):
        self.assertEqual(self._wall_problems(self._texts()), [])

    def test_every_vsdd_call_runs_as_the_whole_of_its_bash_call(self):
        self.assertEqual(self._whole_command_problems(self._texts()), [])

    def test_break_cutting_the_whole_command_clause_from_ci_is_reported(self):
        # WR-agents-support-3 break (a).
        broken = _method("ci").replace("; run that command as " + self.WHOLE_COMMAND_CLAUSE, "", 1)
        problems = self._whole_command_problems({"ci": broken})
        self.assertTrue(any("ci" in p for p in problems), problems)

    def test_every_git_span_maps_to_a_granted_family(self):
        self.assertEqual(_git_family_problems(self._texts()), [])

    def test_git_log_add_and_status_spans_are_granted(self):
        # WR-agents-support-3: git-read and git-commit are granted, and the
        # FAMILY mapping reads their spans. The one option the form allows
        # before the subcommand is ``-C`` with its value.
        added = _method("ci").replace(
            "## Steps\n",
            "## Steps\n0. Read with `git log --oneline <range>` and `git -C <worktree> status --short`; "
            "stage with `git add -A`.\n",
            1,
        )
        self.assertEqual(_git_family_problems({"ci": added}), [])

    def test_a_span_with_other_options_before_the_subcommand_is_reported(self):
        # WR-agents-support-3: the form is `git [-C <dir>] <sub>`; every other
        # word before the subcommand -- --no-pager, -c with its value -- meets
        # the permission prompt, and the lint says so.
        for line in ("Sync with `git --no-pager log`.", "Sync with `git -c core.abbrev=short commit -m x`."):
            broken = _method("ci").replace("## Steps\n", f"## Steps\n0. {line}\n", 1)
            problems = _git_family_problems({"ci": broken})
            with self.subTest(span=line):
                self.assertTrue(any(GIT_FORM in p for p in problems), problems)

    def test_break_adding_a_git_push_span_to_ci_is_reported(self):
        # WR-agents-support-3 break (b): `push` is in no family of
        # vsdd.rules.auto_allow.FAMILY, and the devops row grants git-commit
        # and git-read besides. The message names it a form auto-allow does
        # not approve, with `push` as the subcommand.
        broken = _method("ci").replace("## Steps\n", "## Steps\n0. Sync with `git push origin HEAD`.\n", 1)
        problems = _git_family_problems({"ci": broken})
        self.assertTrue(any("push" in p and "does not approve" in p for p in problems), problems)

    def test_break_git_global_options_still_reach_the_subcommand(self):
        # WR-agents-support-3 break (b): the words before the subcommand hide
        # no family -- each spelling is reported. widen-agents-support-r3-C1-1:
        # a dashed word in the subcommand's slot is named as the one in the
        # slot, and no option value is called "the subcommand" -- naming the
        # first undashed word again puts the '-c' fixture's message back to
        # "the subcommand 'core.abbrev=short'" and this test fails. The one
        # form the grammar allows, -C with its value, still names its
        # subcommand 'push' in the message.
        for line in (
            "Sync with `git -c core.abbrev=short push`.",
            "Sync with `git --no-pager push`.",
            "Sync with `git --git-dir=<d> push`.",
            "Sync with `git --work-tree=<dir> push`.",
        ):
            broken = _method("ci").replace("## Steps\n", f"## Steps\n0. {line}\n", 1)
            problems = _git_family_problems({"ci": broken})
            with self.subTest(span=line):
                self.assertTrue(any(GIT_FORM in p for p in problems), problems)
                span = re.search(r"`git[^`]*`", line).group(0)
                message = "\n".join(problems).replace(span, "")
                self.assertIn("stands where the form puts the subcommand", message, problems)
                first = re.search(r"`git\s+(\S+)", line).group(1)
                self.assertIn(repr(first), message, problems)
                self.assertNotIn("the subcommand '", message, problems)
        broken = _method("ci").replace(
            "## Steps\n", "## Steps\n0. Sync with `git -C <worktree> push origin HEAD`.\n", 1
        )
        problems = _git_family_problems({"ci": broken})
        message = "\n".join(problems).replace("`git -C <worktree> push origin HEAD`", "")
        self.assertIn("the subcommand 'push'", message, problems)

    def test_break_naming_vsdd_obs_up_in_observability_is_reported(self):
        # Break (plan section 7): `vsdd obs` is the operator group's, and the
        # devops row holds read and story-gate only (D1) -- the wall leg must
        # fail loudly on the scratch copy.
        broken = _method("observability").replace(
            "## Do not\n", "## Do not\n- Never run `vsdd obs up`.\n", 1
        )
        problems = self._wall_problems({"observability": broken})
        self.assertTrue(any("obs" in p for p in problems), problems)


def _structural_problems(source: str) -> list:
    """WR-agents-support-C1-2: every ``test_break_*`` runs the same function a
    live test runs -- a ``_*_problems`` check or ``vsdd.frontmatter.parse`` --
    so a weakened live check cannot leave its break test green."""
    live: dict[str, set] = {}
    breaks: dict[str, set] = {}
    for node in ast.walk(ast.parse(source)):
        if not (isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_")):
            continue
        callees = set()
        for sub in ast.walk(node):
            if isinstance(sub, ast.Call):
                fn = sub.func
                if isinstance(fn, ast.Attribute) and fn.attr.endswith("problems"):
                    callees.add(fn.attr)
                elif isinstance(fn, ast.Name) and fn.id.endswith("problems"):
                    callees.add(fn.id)
                elif (
                    isinstance(fn, ast.Attribute)
                    and fn.attr == "parse"
                    and isinstance(fn.value, ast.Name)
                ):
                    callees.add(f"{fn.value.id}.{fn.attr}")
        (breaks if node.name.startswith("test_break_") else live)[node.name] = callees
    problems = []
    for name, callees in sorted(breaks.items()):
        if not callees:
            problems.append(f"{name} calls no _*_problems function and no vsdd.frontmatter.parse")
            continue
        if not any(check in others for check in callees for others in live.values()):
            problems.append(f"{name} shares none of its checks ({sorted(callees)}) with a live test")
    return problems


class TestBreakTestsRunTheLiveCheck(unittest.TestCase):
    """WR-agents-support-C1-2: a break test must exercise the check it stands
    for, on the broken text -- never a private replica of it."""

    def test_every_break_test_shares_its_check_with_a_live_test(self):
        self.assertEqual(_structural_problems(Path(__file__).read_text(encoding="utf-8")), [])

    def test_break_an_inlined_predicate_is_named(self):
        synth = (
            "def _rule_problems(methods):\n"
            "    return []\n"
            "class T:\n"
            "    def test_live_rule(self):\n"
            "        problems = _rule_problems({})\n"
            "    def test_break_inline(self):\n"
            "        seen = [ln for ln in [] if ln.startswith('- No ')]\n"
        )
        problems = _structural_problems(synth)
        self.assertTrue(any("test_break_inline" in p for p in problems), problems)


if __name__ == "__main__":
    unittest.main()
