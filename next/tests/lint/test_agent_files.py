"""Package D9 lint: the ten shipped agent files and the fifteen method files.

Holds the files of the story path to the step 5 plan (rewrite/plans/step-5/
agents.md, as corrected by its ORDER.md section 3):

- every method an agent lists has a method file, within the line budget, with
  the seven headings in order; every method file is listed by at least one
  agent;
- each agent's tools line writes out the sets of topics/tool-sets.md;
- each shipped story-kind row's agents list the row's methods;
- at most eight Rules bullets; no L-DEAD word; no quoting of a hook's block;
- every ``vsdd`` subcommand the 25 files name is registered with the
  dispatcher;
- the background sentences of ORDER correction 3: the clerk's two, word for
  word, and the re-run sentence in every ``## Finish`` whose closing command is
  a job command -- and in no other.
"""

from __future__ import annotations

import importlib.util
import re
import sys
import unittest
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
REPO = NEXT.parent
PLUGIN = NEXT / "plugins" / "vsdd-factory"
sys.path.insert(0, str(PLUGIN / "py"))

AGENT_METHODS = {
    "clerk": [],
    "test-writer": ["failing-tests", "regression-test", "equivalence-tests", "test-fixes"],
    "implementer": ["tdd", "fix-findings", "port-translation", "service-clone"],
    "verifier": ["proofs", "fix-findings"],
    "demo-recorder": ["demo"],
    "technical-writer": ["docs", "fix-findings"],
    "devops": ["repo-setup", "fix-findings"],
    "adversary": ["review-story-diff"],
    "security-reviewer": ["security-review"],
    "architect": ["arbitrate"],
}

# The data schema(s) a step may give a method; every required name of each must
# appear in backticks in the method's ## Result.
METHOD_DATA = {
    "tdd": ["implement-data"],
    "port-translation": ["implement-data"],
    "service-clone": ["implement-data"],
    "proofs": ["implement-data"],
    "docs": ["implement-data"],
    "repo-setup": ["implement-data"],
    "fix-findings": ["fix-data", "implement-data"],
    "test-fixes": ["fix-data"],
    "review-story-diff": ["review-data"],
    "security-review": ["review-data"],
    "arbitrate": ["ruling-data"],
}

# The closing gate of each method; None when the task carries no closing command.
METHOD_GATE = {
    "failing-tests": "red",
    "regression-test": "red",
    "equivalence-tests": "red",
    "test-fixes": "red",
    "tdd": "green",
    "fix-findings": "green",
    "port-translation": "green",
    "service-clone": "green",
    "proofs": "green",
    "docs": "green",
    "repo-setup": "green",
    "demo": "demo",
}

# Job commands re-attach after a move to the background (topics/long-commands.md);
# the gates that return directly do not.
JOB_GATE_NAMES = {"red", "green"}

METHOD_HEADINGS = ["# ", "## When", "## Inputs", "## Steps", "## Do not", "## Finish", "## Result"]

TOOL_SETS = {
    "READ": ["Read", "Grep", "Glob"],
    "EDIT": ["Write", "Edit"],
    "REPORT": ["Write"],
    "SHELL": ["Bash"],
    "SPAWN": ["Agent"],
    "RESULT": ["StructuredOutput"],
    "WEB": ["WebSearch", "WebFetch"],
}

BOTH = lambda server, tool: [f"mcp__plugin_vsdd-factory_{server}__{tool}", f"mcp__{server}__{tool}"]
MCP_DOCS = BOTH("context7", "resolve-library-id") + BOTH("context7", "query-docs")
MCP_LOOKUP = BOTH("perplexity", "perplexity_ask") + BOTH("perplexity", "perplexity_search")
MCP_BROWSER = sum(
    (
        BOTH("playwright", t)
        for t in (
            "browser_navigate", "browser_navigate_back", "browser_snapshot", "browser_take_screenshot",
            "browser_click", "browser_type", "browser_fill_form", "browser_select_option",
            "browser_hover", "browser_press_key", "browser_wait_for", "browser_resize",
            "browser_console_messages", "browser_close",
        )
    ),
    [],
)
STORYBOOK = [f"mcp__storybook__{t}" for t in (
    "list-all-documentation", "get-documentation", "get-documentation-for-story",
    "get-storybook-story-instructions", "preview-stories",
)]

AGENT_TOOL_SETS = {
    "clerk": ["SHELL", "RESULT"],
    "test-writer": ["READ", "EDIT", "SHELL", "SPAWN", "RESULT", "DOCS", "STORYBOOK"],
    "implementer": ["READ", "EDIT", "SHELL", "SPAWN", "RESULT", "DOCS", "STORYBOOK"],
    "verifier": ["READ", "EDIT", "SHELL", "SPAWN", "RESULT", "DOCS"],
    "demo-recorder": ["READ", "EDIT", "SHELL", "SPAWN", "RESULT", "BROWSER"],
    "technical-writer": ["READ", "EDIT", "SHELL", "SPAWN", "RESULT"],
    "devops": ["READ", "EDIT", "SHELL", "SPAWN", "RESULT", "DOCS"],
    "adversary": ["READ", "REPORT", "SPAWN", "RESULT"],
    "security-reviewer": ["READ", "REPORT", "SPAWN", "RESULT", "WEB", "LOOKUP", "DOCS"],
    "architect": ["READ", "EDIT", "SHELL", "SPAWN", "RESULT", "WEB", "LOOKUP", "DOCS"],
}

L_DEAD_WORDS = [
    ".lobster", "state-manager", "factory-dispatcher", "hooks-registry", "openclaw",
    "LiteLLM", "GPT-5", "Gemini", "Corverax", "dark-factory", "/vsdd-factory:activate",
]

HOOK_BLOCK_STRINGS = ["vsdd-factory blocked", "hook error"]

CLERK_BACKGROUND_SENTENCES = (
    "If a `vsdd story deliver` call is moved to the background, run the same command again: "
    "it re-attaches to its job. A moved call of any other command: wait for it, as the notice says."
)
FINISH_BACKGROUND_SENTENCE = (
    "If the call is moved to the background, run the same command again: it re-attaches to the job "
    "already running and is not a second copy; do not wait for or read the background task."
)
# The spike_limit rule is stamped from agent-shared.md's first 'When you cannot proceed'
# bullet (S5R-agents-11): never copied into an Inputs section, which frame item 4 ends
# with the blocked sentence.
SPIKE_LIMIT_RULE = (
    "A spike request refused with `spike_limit` is not a stop: carry on without the spike, "
    "and say in your result what you could not settle."
)
BLOCKED_SENTENCE = "A required input that is missing means `blocked`, not a substitute."
# E2RUN-3: the one rule a missing tool gets, stamped into every agent file from
# agent-shared.md (the clerk's from its own block) and carried by the prelude's relay text.
VSDD_NOT_ON_PATH_RULE = "`vsdd` is called by its bare name. When a call ends 127 (the program is not found),"

# The builder methods (plan section 4: each applies M1 and M4; builder methods also M2 and
# M3). The M2 sentences, in the plan's words, are checked over them below.
BUILDER_METHODS = frozenset({
    "failing-tests", "regression-test", "equivalence-tests", "test-fixes",
    "tdd", "fix-findings", "port-translation", "service-clone", "proofs",
    "docs", "repo-setup", "demo",
})
# demo commits nothing: evidence is state the tool commits, so the git sentences of M2
# do not apply to it.
COMMITTING_METHODS = BUILDER_METHODS - {"demo"}
M2_CD_SENTENCE = "Project commands run as `cd <worktree> && ...`"
M2_CONFIG_SENTENCE = "vsdd -C <project dir> config --json"
M2_ATTRIBUTION_SENTENCE = "no attribution line in a commit message"
# The whole M2 clause (S5R-agents-8): a bare "Operation not permitted" match once let
# fix-findings.md stop at kind `environment` and drop "naming the Bash sandbox and git's line".
M2_SANDBOX_SENTENCE = (
    "a write refused with `Operation not permitted` means `blocked`, kind `environment`, "
    "naming the Bash sandbox and git's line"
)
# M1, in the form that matches the agent's shell: a method of an agent with a shell sends an
# id to `vsdd path`; a no-shell reviewer globs the specs directory instead (S5R-agents-8).
ID_PATH_SENTENCE = "An id becomes a path with `vsdd -C <project dir> path <id>`"
GLOB_SENTENCE = "Glob `**/<id>.md` under `<project dir>/.factory/specs`"
# M4's stop sentence: the full form, or the reviewer's, whose only stop is reviewer_blocked.
M4_STOP_SENTENCE = "A stop is `needs_spike` with `spike_request`, or `blocked` with a reason and a kind:"
M4_STOP_FULL = (
    "A stop is `needs_spike` with `spike_request`, or `blocked` with a reason and a kind: "
    "`spec_gap` (the spec is wrong or silent), `environment` (a person must supply an input or a tool), "
    "`conflict`, `reviewer_blocked` (any stop of a reviewer), else `other`."
)
M4_REVIEWER_STOP_SENTENCE = "A stop is `blocked`, kind `reviewer_blocked`, with the reason."
REVIEWER_METHODS = frozenset({"review-story-diff", "security-review"})


def _tools_expected(sets: list) -> set:
    tools: set = set()
    for name in sets:
        if name == "DOCS":
            tools |= set(MCP_DOCS)
        elif name == "LOOKUP":
            tools |= set(MCP_LOOKUP)
        elif name == "BROWSER":
            tools |= set(MCP_BROWSER)
        elif name == "STORYBOOK":
            tools |= set(STORYBOOK)
        else:
            tools |= set(TOOL_SETS[name])
    return tools


def _frontmatter_tools(text: str) -> list:
    for line in text.splitlines():
        if line.startswith("tools:"):
            value = line.split(":", 1)[1].strip().strip('"').strip("'")
            return [t.strip() for t in value.split(",") if t.strip()]
    return []


def _section(text: str, heading: str) -> str:
    """The text of one ## section, to the next heading of the same or higher level."""
    part = text.split(heading, 1)
    if len(part) != 2:
        return ""
    return part[1].split("\n## ", 1)[0]


def listed_methods(text: str) -> list:
    """The method names the ## Method paragraph lists: `Your methods: `a`, `b`.`"""
    sentence = re.search(r"Your methods: (.*?)\.", _section(text, "## Method"))
    return re.findall(r"`([a-z-]+)`", sentence.group(1)) if sentence else []


def agent_file_problems(agents: dict, methods: dict, listed_by: dict | None = None) -> list:
    listed_by = listed_by or AGENT_METHODS
    problems = []
    for name, text in agents.items():
        parsed = listed_methods(text)
        if name == "clerk":
            if parsed:
                problems.append(f"agents/{name}.md lists methods, but the clerk runs no method")
        elif sorted(parsed) != sorted(listed_by[name]):
            problems.append(f"agents/{name}.md lists methods {sorted(parsed)}, expected {sorted(listed_by[name])}")
        for method in listed_by[name]:
            if method not in methods:
                problems.append(f"agents/{name}.md lists method {method}, which has no method file")
        tools = set(_frontmatter_tools(text))
        expected = _tools_expected(AGENT_TOOL_SETS[name])
        if tools != expected:
            problems.append(f"agents/{name}.md tools {sorted(tools)} do not write out its sets {sorted(expected)}")
        inputs = _section(text, "## Inputs").rstrip()
        if not inputs.endswith(BLOCKED_SENTENCE):
            problems.append(f"agents/{name}.md: ## Inputs must end with the blocked sentence (frame item 4)")
        if name in ("adversary", "security-reviewer"):
            # S5R-agents-12: every review step is given the story path, before the contract paths.
            story_at = inputs.find("the story path")
            contracts_at = inputs.find("the contract paths")
            if not (0 <= story_at < contracts_at):
                problems.append(f"agents/{name}.md: ## Inputs must name the story path before the contract paths")
        rules = _section(text, "## Rules")
        bullets = [ln for ln in rules.splitlines() if ln.startswith("- ")]
        if len(bullets) > 8:
            problems.append(f"agents/{name}.md carries {len(bullets)} Rules bullets, at most eight")
    return problems


def method_file_problems(methods: dict) -> list:
    problems = []
    for name, text in methods.items():
        if len(text.splitlines()) > 150:
            problems.append(f"methods/{name}.md is over the 150-line budget")
        at = -1
        for heading in METHOD_HEADINGS:
            if heading == "# ":
                # The title is the whole line `# <name>`: a plain find('# ') matches
                # inside '## When', so a missing or wrong method title passed.
                m = re.search(rf"(?m)^# {re.escape(name)}$", text)
                if m is None:
                    problems.append(f"methods/{name}.md: the title must be the line '# {name}'")
                    break
                at = m.start()
                continue
            at_next = text.find(heading)
            if at_next < 0:
                problems.append(f"methods/{name}.md is missing the heading '{heading}'")
                break
            if at_next < at:
                problems.append(f"methods/{name}.md: heading '{heading}' is out of order")
                break
            at = at_next
        if name in BUILDER_METHODS:
            inputs = _section(text, "## Inputs")
            for sentence in (M2_CD_SENTENCE, M2_CONFIG_SENTENCE):
                if sentence not in inputs:
                    problems.append(f"methods/{name}.md: ## Inputs lacks the M2 sentence about {sentence!r}")
            if name in COMMITTING_METHODS:
                for sentence in (M2_ATTRIBUTION_SENTENCE, M2_SANDBOX_SENTENCE):
                    if sentence not in inputs:
                        problems.append(f"methods/{name}.md: ## Inputs lacks the M2 sentence about {sentence!r}")
        # M1 and M4 apply to every method (plan section 4): the id-to-path sentence in the form
        # that matches the agent's shell, and a stop sentence in ## Result.
        if name in REVIEWER_METHODS:
            if GLOB_SENTENCE not in text:
                problems.append(f"methods/{name}.md: lacks the no-shell Glob sentence ({GLOB_SENTENCE})")
        elif ID_PATH_SENTENCE not in text:
            problems.append(f"methods/{name}.md: lacks M1's id-to-path sentence ({ID_PATH_SENTENCE})")
        stop = M4_REVIEWER_STOP_SENTENCE if name in REVIEWER_METHODS else M4_STOP_SENTENCE
        if stop not in _section(text, "## Result"):
            problems.append(f"methods/{name}.md: ## Result lacks M4's stop sentence ({stop})")
        gate = METHOD_GATE.get(name)
        if gate:
            finish = _section(text, "## Finish")
            if f"gate {gate}" not in finish:
                problems.append(f"methods/{name}.md: ## Finish does not name gate {gate}")
            has_sentence = FINISH_BACKGROUND_SENTENCE in finish
            if gate in JOB_GATE_NAMES and not has_sentence:
                problems.append(f"methods/{name}.md: ## Finish lacks the background re-run sentence")
            if gate not in JOB_GATE_NAMES and has_sentence:
                problems.append(f"methods/{name}.md: ## Finish carries the re-run sentence, but gate {gate} returns directly")
        data_requirements = []
        for schema_name in METHOD_DATA.get(name, []):
            schema = _load_schema(schema_name)
            data_requirements.extend(schema.get("required", []))
        if data_requirements:
            result = _section(text, "## Result")
            for field in data_requirements:
                if f"`{field}`" not in result:
                    problems.append(f"methods/{name}.md: ## Result does not name `{field}` in backticks")
    return problems


def _load_schema(name: str) -> dict:
    import json

    return json.loads((PLUGIN / "schemas" / f"{name}.schema.json").read_text())


def word_problems(paths: dict) -> list:
    problems = []
    for path, text in paths.items():
        for word in L_DEAD_WORDS:
            if word in text:
                problems.append(f"{path}: carries the old-system word {word!r}")
        for block in HOOK_BLOCK_STRINGS:
            if block in text:
                problems.append(f"{path}: quotes the hook block string {block!r}")
    return problems


def subcommand_problems(paths: dict) -> list:
    """Every vsdd subcommand the 25 files name must be registered.

    Commands are read from backticked spans, the way the files write them:
    `vsdd ...`, with the subcommand's words before the first flag.
    """
    from vsdd.cli.dispatch import commands

    registered = set(commands())
    problems = []
    for path, text in paths.items():
        named = set()
        for span in re.findall(r"`([^`]+)`", text):
            if span.startswith("vsdd-factory:") or not re.match(r"(?:vsdd|gate)\b", span):
                continue
            without_flags = re.sub(r"--\S*", " ", span)
            without_placeholders = re.sub(r"<[^`>\n]*>", " ", without_flags)
            span_words = [w for w in re.findall(r"[a-z][a-z-]*", without_placeholders) if w not in ("vsdd", "C")]
            if not span_words:
                continue
            first = span_words[0]
            second = span_words[1] if len(span_words) > 1 else None
            if first == "gate":
                named.add(("gate", second) if second else ("gate",))
            elif second:
                named.add((first, second))
            else:
                named.add((first,))
        for words in named:
            if words not in registered:
                problems.append(f"{path}: names the vsdd subcommand {' '.join(words)!r}, which is not registered")
    return problems


def _all_files() -> tuple:
    agents = {p.stem: p.read_text() for p in sorted((PLUGIN / "agents").glob("*.md"))}
    methods = {p.stem: p.read_text() for p in sorted((PLUGIN / "methods").glob("*.md"))}
    return agents, methods


class TestShippedAgentAndMethodFiles(unittest.TestCase):
    def setUp(self):
        self.agents, self.methods = _all_files()

    def test_ten_agent_files_and_fifteen_methods_exist(self):
        self.assertEqual(set(self.agents), set(AGENT_METHODS))
        listed = {m for ms in AGENT_METHODS.values() for m in ms}
        self.assertEqual(set(self.methods), listed)

    def test_every_listed_method_has_a_file_within_budget_with_the_headings_in_order(self):
        problems = []
        for name, text in self.methods.items():
            if len(text.splitlines()) > 150:
                problems.append(f"methods/{name}.md is over the 150-line budget")
        problems += method_file_problems(self.methods)
        problems += agent_file_problems(self.agents, self.methods)
        self.assertEqual(problems, [], "\n".join(problems))

    def test_every_method_file_is_listed_by_at_least_one_agent(self):
        listed = {m for ms in AGENT_METHODS.values() for m in ms}
        for name in self.methods:
            self.assertIn(name, listed, f"methods/{name}.md is listed by no agent")

    def test_story_kind_rows_agents_list_their_methods(self):
        import tomllib

        kinds = tomllib.loads((PLUGIN / "py" / "vsdd" / "policy" / "artifacts.toml").read_text())["story-kind"]
        for kind in kinds:
            tests_agent, tests_method = kind.get("tests_agent", ""), kind.get("tests_method", "")
            impl_agent, impl_method = kind.get("implement_agent", ""), kind.get("implement_method", "")
            if tests_agent:
                self.assertIn(tests_method, AGENT_METHODS[tests_agent], f"kind {kind['id']}: tests method")
                self.assertIn("test-fixes", AGENT_METHODS[tests_agent], f"kind {kind['id']}: the fix step's method")
            if impl_agent:
                self.assertIn(impl_method, AGENT_METHODS[impl_agent], f"kind {kind['id']}: implement method")
                self.assertIn("fix-findings", AGENT_METHODS[impl_agent], f"kind {kind['id']}: the fix step's method")

    def test_every_vsdd_subcommand_the_files_name_is_registered(self):
        paths = {f"agents/{k}.md": v for k, v in self.agents.items()}
        paths.update({f"methods/{k}.md": v for k, v in self.methods.items()})
        self.assertEqual(subcommand_problems(paths), [], "an unregistered subcommand (vsdd story deliver arrives with the delivery unit)")

    def test_no_dead_word_and_no_hook_block_quote(self):
        paths = {f"agents/{k}.md": v for k, v in self.agents.items()}
        paths.update({f"methods/{k}.md": v for k, v in self.methods.items()})
        self.assertEqual(word_problems(paths), [])

    def test_the_clerk_carries_the_two_background_sentences_word_for_word(self):
        text = self.agents["clerk"]
        for sentence in (CLERK_BACKGROUND_SENTENCES,):
            self.assertIn(sentence, text, "clerk.md must hold the two sentences of ORDER correction 3")

    def test_a_finish_that_names_a_job_gate_holds_the_rerun_sentence_and_demo_does_not(self):
        for name, text in self.methods.items():
            gate = METHOD_GATE.get(name)
            if not gate:
                continue
            finish = _section(text, "## Finish")
            if gate in JOB_GATE_NAMES:
                self.assertIn(FINISH_BACKGROUND_SENTENCE, finish, f"methods/{name}.md")
            else:
                self.assertNotIn(FINISH_BACKGROUND_SENTENCE, finish, f"methods/{name}.md")

    def test_the_shared_block_carries_the_spike_limit_rule(self):
        # S5R-agents-11: the rule is stamped from agent-shared.md's first 'When you
        # cannot proceed' bullet; no agent file copies it into its Inputs. The
        # stamping drift check (test_roster_lint) ties every stamped file to the source.
        shared = (NEXT / "workflow-lib" / "agent-shared.md").read_text()
        assertInNormalized = " ".join(shared.split())
        self.assertIn(SPIKE_LIMIT_RULE, assertInNormalized)
        for name, text in self.agents.items():
            if name == "clerk":
                continue
            self.assertNotIn(SPIKE_LIMIT_RULE, _section(text, "## Inputs"))

    def test_every_agent_file_carries_the_vsdd_not_on_path_rule(self):
        # E2RUN-3: the rule is stamped from agent-shared.md into every agent file (the clerk's
        # from agent-shared-clerk.md), and the relay text of the prelude carries its clerk-side
        # form. Without the rule, every agent met exit 127 its own way in the first real run.
        normalize = lambda s: " ".join(s.split())
        for source in ("agent-shared.md", "agent-shared-clerk.md"):
            text = normalize((NEXT / "workflow-lib" / source).read_text())
            self.assertIn(VSDD_NOT_ON_PATH_RULE, text, f"workflow-lib/{source} lacks the vsdd_not_on_path rule")
        for name, text in self.agents.items():
            norm = normalize(text)
            self.assertIn(VSDD_NOT_ON_PATH_RULE, norm, f"agents/{name}.md lacks the vsdd_not_on_path rule")
            self.assertIn("vsdd_not_on_path", norm, f"agents/{name}.md does not name the vsdd_not_on_path error")
        prelude = (NEXT / "workflow-lib" / "prelude.js").read_text()
        self.assertIn("vsdd_not_on_path", prelude, "the relay text of the prelude lacks the missing-tool rule")

    def test_the_security_reviewers_pipeline_writes_rule_is_pinned(self):
        text = self.agents["security-reviewer"]
        self.assertIn(
            "In the pipeline you write nothing, except `analysis/<scope>/security.md` once during an ingest",
            text,
            "security-reviewer.md must carry the pipeline-versus-on-demand writes bullet (AU-P2-21)",
        )
        self.assertIn("Unable or unwilling to review means `blocked`", text)

    def test_the_spec_block_matches_the_stamping_source(self):
        # S5R-agents-11: the verbatim block in the design is the text the build stamps, so a
        # sentence kept in workflow-lib/agent-shared.md is added to the spec block too; with no
        # check, the two drifted apart after the first fix round.
        block = (REPO / "rewrite" / "spec" / "topics" / "agent-shared-block.md").read_text()
        block = block.split("```markdown", 1)[1].split("```", 1)[0]
        normalize = lambda s: " ".join(s.split())
        self.assertEqual(normalize(block), normalize((NEXT / "workflow-lib" / "agent-shared.md").read_text()))

    def test_the_spec_keeps_no_history_phrase_and_carries_the_lost_wave_sentence(self):
        # S5R-agents-2: the two AU-S2-10 locations the first fix round left. S5R-agents-3: the
        # AU-P2-21 sentence whose absence made the 'fixed' record false.
        spec = REPO / "rewrite" / "spec"
        self.assertNotIn("as first designed", (spec / "packaging" / "tests-conformance.md").read_text())
        self.assertNotIn("provisional", (spec / "tables" / "methods.toml").read_text())
        wave = (spec / "topics" / "wave-script.md").read_text()
        self.assertIn("call the same runStories() and treat its skipped list the same way", wave)


class TestAgentFileFixtureLoudness(unittest.TestCase):
    """A broken method or agent file is named loudly, never skipped."""

    GOOD_METHOD = (
        "# demo\n\n## When\nThe evidence step.\n\n## Inputs\nThe story path; the commands, from `"
        + M2_CONFIG_SENTENCE + "`. " + M2_CD_SENTENCE + ". " + ID_PATH_SENTENCE + ".\n\n"
        "## Steps\n1. Record it.\n\n## Do not\n- Fake it.\n\n"
        "## Finish\n- Run the closing command as given (`gate demo`).\n\n"
        "## Result\n`step` unchanged. `gates` holds the demo output. " + M4_STOP_FULL + "\n"
    )

    FIXTURE_AGENT = "technical-writer"
    LISTED_BY = {"technical-writer": ["demo"]}
    GOOD_AGENT = (
        "---\nname: technical-writer\ndescription: Documents current behaviour. Use for a docs story.\n"
        "model: sonnet\neffort: xhigh\ntools: Read, Grep, Glob, Write, Edit, Bash, Agent, StructuredOutput\ncolor: green\n"
        "omitClaudeMd: true\n---\n\nYou are the technical-writer.\n\n## Rules\n- Report it, never fake it.\n\n"
        "## Inputs\nThe story path. " + BLOCKED_SENTENCE + "\n\n"
        "## Method\nYour methods: `demo`.\n\n## Result\nThe docs result.\n"
    )

    def test_a_missing_heading_is_reported(self):
        broken = self.GOOD_METHOD.replace("## Do not\n- Fake it.\n\n", "")
        problems = method_file_problems({"demo": broken})
        self.assertTrue(any("## Do not" in p for p in problems), problems)

    def test_an_overlong_method_file_is_reported(self):
        problems = method_file_problems({"demo": self.GOOD_METHOD + "\n".join("- filler" for _ in range(200))})
        self.assertTrue(any("150-line budget" in p for p in problems), problems)

    def test_a_result_miss_of_a_required_data_field_is_reported(self):
        problems = method_file_problems({"demo": self.GOOD_METHOD})
        self.assertEqual([p for p in problems if "demo" in p], [], problems)
        problems = method_file_problems({"tdd": self.GOOD_METHOD.replace("# demo", "# tdd")})
        self.assertTrue(any("`test_defects`" in p for p in problems), problems)

    def test_an_agent_listing_an_unknown_method_is_reported(self):
        broken = self.GOOD_AGENT.replace("Your methods: `demo`.", "Your methods: `demo`, `vanish`.")
        problems = agent_file_problems({self.FIXTURE_AGENT: broken}, {"demo": self.GOOD_METHOD}, listed_by=self.LISTED_BY)
        self.assertTrue(any("vanish" in p for p in problems), problems)
        self.assertEqual(agent_file_problems({self.FIXTURE_AGENT: self.GOOD_AGENT}, {"demo": self.GOOD_METHOD}, listed_by=self.LISTED_BY), [])

    def test_inputs_not_ending_with_the_blocked_sentence_are_reported(self):
        broken = self.GOOD_AGENT.replace(" " + BLOCKED_SENTENCE, " " + SPIKE_LIMIT_RULE)
        problems = agent_file_problems({self.FIXTURE_AGENT: broken}, {"demo": self.GOOD_METHOD}, listed_by=self.LISTED_BY)
        self.assertTrue(any("blocked sentence" in p for p in problems), problems)

    def test_a_tools_line_short_of_its_sets_is_reported(self):
        broken = self.GOOD_AGENT.replace("Bash, Agent, StructuredOutput", "Bash, Agent")
        problems = agent_file_problems({self.FIXTURE_AGENT: broken}, {"demo": self.GOOD_METHOD}, listed_by=self.LISTED_BY)
        self.assertTrue(any("do not write out its sets" in p for p in problems), problems)

    def test_more_than_eight_rules_bullets_are_reported(self):
        broken = self.GOOD_AGENT.replace("## Rules\n- Report it, never fake it.\n", "## Rules\n" + "".join(f"- rule {n}.\n" for n in range(9)))
        problems = agent_file_problems({self.FIXTURE_AGENT: broken}, {"demo": self.GOOD_METHOD}, listed_by=self.LISTED_BY)
        self.assertTrue(any("at most eight" in p for p in problems), problems)

    def test_a_wrong_method_title_is_reported(self):
        broken = self.GOOD_METHOD.replace("# demo", "# report")
        problems = method_file_problems({"demo": broken})
        self.assertTrue(any("the title must be the line '# demo'" in p for p in problems), problems)

    def test_an_unregistered_subcommand_is_reported(self):
        broken = self.GOOD_METHOD.replace("(`gate demo`)", "(`gate seance`)")
        problems = subcommand_problems({"methods/demo.md": broken})
        self.assertTrue(any("gate seance" in p for p in problems), problems)

    def test_a_dead_word_is_reported(self):
        problems = word_problems({"methods/demo.md": self.GOOD_METHOD.replace("Record it.", "Ask Gemini.")})
        self.assertTrue(any("Gemini" in p for p in problems), problems)

    M2_INPUTS = (
        "The story path; the commands, from `vsdd -C <project dir> config --json`. "
        "Project commands run as `cd <worktree> && ...`. Git writes: `add`, `commit`, `rm`, `mv`, "
        "`restore` and read commands only; no attribution line in a commit message; a write refused "
        "with `Operation not permitted` means `blocked`, kind `environment`, naming the Bash sandbox and git's line. "
        "An id becomes a path with `vsdd -C <project dir> path <id>`, which prints the path alone. "
        "A required input that is missing means `blocked`, not a substitute."
    )
    GOOD_BUILDER = (
        "# tdd\n\n## When\nThe implement step of a feature story.\n\n## Inputs\n" + M2_INPUTS + "\n\n"
        "## Steps\n1. Do it.\n\n## Do not\n- Skip it.\n\n"
        "## Finish\n- Run the closing command as given (`gate green`).\n"
        "- If the call is moved to the background, run the same command again: it re-attaches to the job "
        "already running and is not a second copy; do not wait for or read the background task.\n\n"
        "## Result\n`step` unchanged. `data` holds `test_defects`, `[]`. " + M4_STOP_FULL + "\n"
    )

    def test_a_builder_method_without_the_m2_sentences_is_reported(self):
        self.assertEqual(method_file_problems({"tdd": self.GOOD_BUILDER}), [])
        for drop, needle in (
            (M2_CD_SENTENCE + ". ", "Project commands run as"),
            ("from `" + M2_CONFIG_SENTENCE + "`", M2_CONFIG_SENTENCE),
            ("no attribution line in a commit message; ", "no attribution line"),
            (M2_SANDBOX_SENTENCE + ". ", "naming the Bash sandbox"),
            ("An id becomes a path with `vsdd -C <project dir> path <id>`, which prints the path alone. ", "id-to-path"),
        ):
            problems = method_file_problems({"tdd": self.GOOD_BUILDER.replace(drop, "")})
            self.assertTrue(any(needle in p for p in problems), (needle, problems))

    def test_a_method_without_m4s_stop_sentence_is_reported(self):
        problems = method_file_problems({"tdd": self.GOOD_BUILDER.replace(" " + M4_STOP_FULL, "")})
        self.assertTrue(any("stop sentence" in p for p in problems), problems)
        problems = method_file_problems({"demo": self.GOOD_METHOD.replace(" " + M4_STOP_FULL, "")})
        self.assertTrue(any("stop sentence" in p for p in problems), problems)


if __name__ == "__main__":
    unittest.main()
