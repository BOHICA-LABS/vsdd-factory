"""Package D9 lint: the shipped agent files and the shipped method files.

Holds the files of the story path to the step 5 plan (rewrite/plans/step-5/
agents.md, as corrected by its ORDER.md section 3), with the seam-2 tables
(wave-2 ORDER.md section 3, item 5; RESOLUTIONS-agents.md SA):

- ``AGENT_METHODS`` is ``rewrite/spec/tables/methods.toml`` inverted (kept as
  a literal, held to the table by ``TestSeam2Tables`` -- CI-F2: the module
  collects with no spec on the tree), and the
  file checks are one-sided: every agent file on disk has a row, every method
  file on disk is in a row, a file's listed methods are a subset of its row,
  and a row -- or a method of a row -- with no file yet is no problem;
- ``AGENT_TOOL_SETS`` holds the twenty rows of topics/tool-sets.md ("Who gets
  what") by set name, ``VSDD`` expanding to ``Bash`` and ``DEEP`` to
  ``MCP_DEEP``;
- ``ID_FORM`` ties each agent's id form to the tool sets and ``walls.toml``,
  and a method carries the sentences of its owners' forms;
- every method an agent lists has a method file, within the line budget, with
  the seven headings in order;
- each shipped story-kind row's agents list the row's methods;
- at most eight Rules bullets; no L-DEAD word; no quoting of a hook's block;
- every ``vsdd`` subcommand the shipped files name is registered with the
  dispatcher;
- the background sentences of ORDER correction 3: the clerk's two, word for
  word, and the re-run sentence in every ``## Finish`` whose closing command is
  a job command -- and in no other.

The per-method tables ``METHOD_DATA``, ``METHOD_GATE``, ``BUILDER_METHODS``
and ``COMMITTING_METHODS`` hold every method's row, the agent units' rows
among them (lint-close D11): the six agent lints read them as views and patch
none of them. ``tools_expected`` writes a row of ``AGENT_TOOL_SETS`` out in
order, the one expansion of a set name.
"""

from __future__ import annotations

import importlib.util
import re
import sys
import tomllib
import unittest
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"
sys.path.insert(0, str(PLUGIN / "py"))

ROSTER_AGENTS: dict[str, str] = dict(
    tomllib.loads((NEXT / "tests" / "lint" / "roster.toml").read_text(encoding="utf-8"))["agents"]
)


def _load_local(name: str, relative: str):
    spec = importlib.util.spec_from_file_location(name, NEXT / relative)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


# E1 and E2 are thin over shipped_lint (the unit lint's module): the phrases
# are its table's, the span reading and the name set are its one copy.
_shipped_lint = _load_local("vsdd_shipped_lint_af", "tests/lint/shipped_lint.py")

# The build, for the one predicate it stamps the severity table by
# (``_has_severity_heading``): severity_problems asks it, never a copy
# (WR-lint-close-8).
_build = _load_local("vsdd_build_af", "tools/build.py")


#: The rows of ``rewrite/spec/tables/methods.toml`` inverted (SA-a): one row
#: per agent, the shared files listed under every owner, and the clerk -- whom
#: no method names -- with an empty row. A literal, so the module collects
#: with no spec on the tree (CI-F2); the inversion test holds it to the table.
AGENT_METHODS: dict[str, list[str]] = {
    "product-owner": ["domain-spec", "requirements", "holdout-scenarios", "spec-delta", "recover-contracts", "brief", "intake", "score-ideas"],
    "architect": ["intake", "score-ideas", "architecture", "decision-record", "verification-properties", "feasibility", "clone-assessment", "port-assessment", "verification-assessment", "conventions", "delta-analysis", "data-model", "multi-repo-synthesis", "diagram", "arbitrate"],
    "ux-designer": ["ux-spec", "design-system", "design-variants"],
    "story-writer": ["decompose", "story"],
    "codebase-analyzer": ["ingest-broad", "ingest-deepen", "ingest-synthesis", "port-analysis", "disposition"],
    "researcher": ["research", "market-intel", "discovery", "risk-sweep", "retrospective"],
    "spike-runner": ["spike"],
    "test-writer": ["failing-tests", "regression-test", "equivalence-tests", "test-fixes", "ui-tests", "e2e-tests"],
    "implementer": ["tdd", "fix-findings", "port-translation", "ui-implementation", "data-migration", "sdk-generation", "service-clone"],
    "verifier": ["fix-findings", "proofs", "fuzzing", "mutation", "security-scan", "performance", "clone-fidelity"],
    "demo-recorder": ["demo"],
    "technical-writer": ["fix-findings", "docs", "docs-drift", "claude-md", "release-notes"],
    "devops": ["fix-findings", "repo-setup", "ci", "toolchain", "observability"],
    "adversary": ["score-ideas", "review-specs", "review-stories", "review-story-diff", "review-wave", "review-system", "review-extraction"],
    "code-reviewer": ["review-diff", "pattern-sweep"],
    "security-reviewer": ["security-review"],
    "holdout-evaluator": ["holdout-eval"],
    "ui-reviewer": ["ui-review"],
    "scenario-reviewer": ["review-scenarios"],
    "clerk": [],
}

#: Each method's owning agents, the inversion read back the other way (SA-e:
#: a method carries the sentences of its owners' forms).
METHOD_OWNERS: dict[str, list[str]] = {}
for _agent, _owned in AGENT_METHODS.items():
    for _method in _owned:
        METHOD_OWNERS.setdefault(_method, []).append(_agent)

#: The methods whose every owner is of the reviewer tier (SA-f); the M4 stop
#: sentence they carry is the reviewer's.
REVIEWER_METHODS = frozenset(
    method
    for method, owners in METHOD_OWNERS.items()
    if owners and all(ROSTER_AGENTS.get(owner) == "reviewer" for owner in owners)
)

# The data schema(s) a step may give a method; every required name of each must
# appear in backticks in the method's ## Result. One table, every unit's rows
# (D11): the builders' ten, the support six, the architect's and the story
# writer's, the reviewers' twelve and the product's writing methods.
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
    # agents-builders (section 3.1): the implementer's and the verifier's
    # new methods return implement-data; the two tests methods return {}.
    "ui-implementation": ["implement-data"],
    "data-migration": ["implement-data"],
    "sdk-generation": ["implement-data"],
    "fuzzing": ["implement-data"],
    "mutation": ["implement-data"],
    "security-scan": ["implement-data"],
    "performance": ["implement-data"],
    "clone-fidelity": ["implement-data"],
    # agents-support (3.5).
    "ci": ["implement-data"],
    "toolchain": ["implement-data"],
    "observability": ["implement-data"],
    "claude-md": ["implement-data"],
    "release-notes": ["implement-data"],
    "docs-drift": ["sweep-data"],
    # agents-architect (L6/X1): fix-data extends a writer's own schema,
    # never replaces it.
    "delta-analysis": ["delta-data"],
    "decompose": ["outline-data", "fix-data"],
    "story": ["story-draft-data", "fix-data"],
    "architecture": ["fix-data"],
    "decision-record": ["fix-data"],
    "verification-properties": ["fix-data"],
    "clone-assessment": ["fix-data"],
    "port-assessment": ["fix-data"],
    "verification-assessment": ["fix-data"],
    "data-model": ["fix-data"],
    "conventions": ["fix-data"],
    "multi-repo-synthesis": ["fix-data"],
    # agents-reviewers (t5).
    "review-specs": ["review-data"],
    "review-stories": ["review-data"],
    "review-wave": ["review-data"],
    "review-system": ["review-data"],
    "review-extraction": ["review-data"],
    "review-diff": ["review-data"],
    "review-scenarios": ["review-data"],
    "ui-review": ["review-data"],
    "pattern-sweep": ["sweep-data"],
    "holdout-eval": ["holdout-data"],
    # agents-product (L4): the writing methods take fix-data, intake its own.
    "domain-spec": ["fix-data"],
    "requirements": ["fix-data"],
    "holdout-scenarios": ["fix-data"],
    "spec-delta": ["fix-data"],
    "recover-contracts": ["fix-data"],
    "intake": ["fix-data", "intake-data"],
    "ux-spec": ["fix-data"],
    "design-system": ["fix-data"],
    "design-variants": ["fix-data"],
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
    # agents-builders (3.1): the test-writer's two close red, the rest green.
    "ui-tests": "red",
    "e2e-tests": "red",
    "ui-implementation": "green",
    "data-migration": "green",
    "sdk-generation": "green",
    "fuzzing": "green",
    "mutation": "green",
    "security-scan": "green",
    "performance": "green",
    "clone-fidelity": "green",
    # agents-support (3.5): the five building methods close green; the sweep
    # docs-drift ends no gate.
    "ci": "green",
    "toolchain": "green",
    "observability": "green",
    "claude-md": "green",
    "release-notes": "green",
    "docs-drift": None,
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
# The DEEP set of topics/tool-sets.md (SA-c): its seven tools in both spellings.
MCP_DEEP = (
    BOTH("perplexity", "perplexity_research")
    + BOTH("perplexity", "perplexity_reason")
    + BOTH("tavily", "tavily_search")
    + BOTH("tavily", "tavily_extract")
    + BOTH("tavily", "tavily_crawl")
    + BOTH("tavily", "tavily_map")
    + BOTH("tavily", "tavily_research")
)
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
    "product-owner": ["READ", "EDIT", "VSDD", "SPAWN", "RESULT", "WEB", "LOOKUP"],
    "architect": ["READ", "EDIT", "VSDD", "SPAWN", "RESULT", "WEB", "LOOKUP", "DOCS"],
    "ux-designer": ["READ", "EDIT", "VSDD", "SPAWN", "RESULT", "WEB", "STORYBOOK"],
    "story-writer": ["READ", "EDIT", "VSDD", "SPAWN", "RESULT"],
    "codebase-analyzer": ["READ", "EDIT", "SHELL", "SPAWN", "RESULT", "DOCS"],
    "researcher": ["READ", "EDIT", "SPAWN", "RESULT", "WEB", "LOOKUP", "DEEP", "DOCS"],
    "spike-runner": ["READ", "EDIT", "SHELL", "RESULT", "WEB", "LOOKUP", "DOCS"],
    "test-writer": ["READ", "EDIT", "SHELL", "SPAWN", "RESULT", "DOCS", "STORYBOOK"],
    "implementer": ["READ", "EDIT", "SHELL", "SPAWN", "RESULT", "DOCS", "STORYBOOK"],
    "verifier": ["READ", "EDIT", "SHELL", "SPAWN", "RESULT", "DOCS"],
    "demo-recorder": ["READ", "EDIT", "SHELL", "SPAWN", "RESULT", "BROWSER"],
    "technical-writer": ["READ", "EDIT", "SHELL", "SPAWN", "RESULT"],
    "devops": ["READ", "EDIT", "SHELL", "SPAWN", "RESULT", "DOCS"],
    "adversary": ["READ", "REPORT", "SPAWN", "RESULT"],
    "code-reviewer": ["READ", "REPORT", "SPAWN", "RESULT"],
    "security-reviewer": ["READ", "REPORT", "SPAWN", "RESULT", "WEB", "LOOKUP", "DOCS"],
    "holdout-evaluator": ["Read", "SHELL", "SPAWN", "RESULT", "BROWSER"],
    "ui-reviewer": ["READ", "REPORT", "SHELL", "SPAWN", "RESULT", "BROWSER", "STORYBOOK"],
    "scenario-reviewer": ["READ", "SPAWN", "RESULT"],
    "clerk": ["SHELL", "RESULT"],
}

#: The one id form of each agent that has a method (SA-e): ``path`` -- an id
#: becomes a path with `vsdd path` -- for the agents whose sets hold SHELL or
#: VSDD and whose wall row holds the read group; ``glob`` for the no-Bash
#: reviewers that read the specs directory; ``none`` for the agents that are
#: given no ids at all. The researcher is the one row set by hand: its
#: derivation would answer ``glob``, but it is given paths and never ids.
ID_FORM: dict[str, str] = {
    "product-owner": "path",
    "architect": "path",
    "ux-designer": "path",
    "story-writer": "path",
    "codebase-analyzer": "path",
    "spike-runner": "path",
    "test-writer": "path",
    "implementer": "path",
    "verifier": "path",
    "demo-recorder": "path",
    "technical-writer": "path",
    "devops": "path",
    "ui-reviewer": "path",
    "adversary": "glob",
    "security-reviewer": "glob",
    "researcher": "none",
    "code-reviewer": "none",
    "scenario-reviewer": "none",
    "holdout-evaluator": "none",
}

# E1: the phrases are shipped_lint's table (tests/lint/dead-words.toml), not a
# second copy.
L_DEAD_WORDS = _shipped_lint.dead_words()["phrases"]

HOOK_BLOCK_STRINGS = ["vsdd-factory blocked", "hook error"]

CLERK_BACKGROUND_SENTENCES = (
    "If the call is moved to the background and your task says the command is a job, run the same "
    "command again: it re-attaches. Otherwise wait for it, as the notice says."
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
# M3). The M2 sentences, in the plan's words, are checked over them below. With the
# builders' ten (agents-builders 3.1) and the support's five building methods
# (agents-support 3.5), every one of which commits (D11).
BUILDER_METHODS = frozenset({
    "failing-tests", "regression-test", "equivalence-tests", "test-fixes",
    "tdd", "fix-findings", "port-translation", "service-clone", "proofs",
    "docs", "repo-setup", "demo",
    "ui-tests", "e2e-tests", "ui-implementation", "data-migration", "sdk-generation",
    "fuzzing", "mutation", "security-scan", "performance", "clone-fidelity",
    "ci", "toolchain", "observability", "claude-md", "release-notes",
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
# The spike method's stop (SA-g): a spike never returns needs_spike.
SPIKE_STOP_SENTENCE = (
    "A stop is a finding: `inconclusive` when the time box ended or nothing settled the question, "
    "`refused` when the tool refused; never `needs_spike`."
)
# A method names a plugin file with this phrase (SA-g, SC 2); the agent units'
# lints hold their files to it.
PLUGIN_DIR_PHRASE = "in the plugin directory (the parent of this file's `methods` folder)"


def tools_expected(sets: list) -> list[str]:
    """The tools a row of set names writes out, in order (SA-c; the one
    expansion, WR-agents-reviewers-C1-3): the sets in the row's order, each
    set's tools in its own order; a set name expands to its tools, and a name
    that is no set at all (the holdout-evaluator's ``Read``) stands as
    itself. A set check compares ``set()`` of this list."""
    tools: list[str] = []
    for name in sets:
        if name == "DOCS":
            tools.extend(MCP_DOCS)
        elif name == "LOOKUP":
            tools.extend(MCP_LOOKUP)
        elif name == "DEEP":
            tools.extend(MCP_DEEP)
        elif name == "BROWSER":
            tools.extend(MCP_BROWSER)
        elif name == "STORYBOOK":
            tools.extend(STORYBOOK)
        elif name == "VSDD":
            tools.append("Bash")
        elif name in TOOL_SETS:
            tools.extend(TOOL_SETS[name])
        else:
            tools.append(name)
    return tools


def _frontmatter_tools(text: str) -> list:
    for line in text.splitlines():
        if line.startswith("tools:"):
            value = line.split(":", 1)[1].strip().strip('"').strip("'")
            return [t.strip() for t in value.split(",") if t.strip()]
    return []


def section(text: str, heading: str) -> str:
    """The text of one ## section, to the next heading of the same or higher level."""
    part = text.split(heading, 1)
    if len(part) != 2:
        return ""
    return part[1].split("\n## ", 1)[0]


def listed_methods(text: str) -> list:
    """The method names the ## Method paragraph lists: `Your methods: `a`, `b`.`"""
    sentence = re.search(r"Your methods: (.*?)\.", section(text, "## Method"))
    return re.findall(r"`([a-z0-9-]+)`", sentence.group(1)) if sentence else []


def agent_file_problems(agents: dict, methods: dict, listed_by: dict | None = None) -> list:
    """The one-sided file checks (SA-b): every agent file on disk has a row; its
    listed methods are a subset of the row and each has a file; the clerk lists
    none. A row, or a method of a row, with no file on disk yet is no problem,
    and an agent with no row is a problem naming it, never a KeyError."""
    listed_by = listed_by or AGENT_METHODS
    problems = []
    for name, text in agents.items():
        parsed = listed_methods(text)
        row = listed_by.get(name)
        if row is None:
            problems.append(f"agents/{name}.md has no row in AGENT_METHODS")
            row = []
        if name == "clerk":
            if parsed:
                problems.append(f"agents/{name}.md lists methods, but the clerk runs no method")
        elif not set(parsed) <= set(row):
            problems.append(f"agents/{name}.md lists methods {sorted(parsed)} outside its row {sorted(row)}")
        for method in parsed:
            if method not in methods:
                problems.append(f"agents/{name}.md lists method {method}, which has no method file")
        tool_sets = AGENT_TOOL_SETS.get(name)
        if tool_sets is None:
            problems.append(f"agents/{name}.md has no tool-set row")
        else:
            tools = set(_frontmatter_tools(text))
            expected = set(tools_expected(tool_sets))
            if tools != expected:
                problems.append(f"agents/{name}.md tools {sorted(tools)} do not write out its sets {sorted(expected)}")
        inputs = section(text, "## Inputs").rstrip()
        if not inputs.endswith(BLOCKED_SENTENCE):
            problems.append(f"agents/{name}.md: ## Inputs must end with the blocked sentence (frame item 4)")
        if name in ("adversary", "security-reviewer"):
            # S5R-agents-12: every review step is given the story path, before the contract paths.
            story_at = inputs.find("the story path")
            contracts_at = inputs.find("the contract paths")
            if not (0 <= story_at < contracts_at):
                problems.append(f"agents/{name}.md: ## Inputs must name the story path before the contract paths")
        rules = section(text, "## Rules")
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
            inputs = section(text, "## Inputs")
            for sentence in (M2_CD_SENTENCE, M2_CONFIG_SENTENCE):
                if sentence not in inputs:
                    problems.append(f"methods/{name}.md: ## Inputs lacks the M2 sentence about {sentence!r}")
            if name in COMMITTING_METHODS:
                for sentence in (M2_ATTRIBUTION_SENTENCE, M2_SANDBOX_SENTENCE):
                    if sentence not in inputs:
                        problems.append(f"methods/{name}.md: ## Inputs lacks the M2 sentence about {sentence!r}")
        # M1 and M4 apply to every method (plan section 4), held to the owners'
        # forms (SA-e): the id sentence of each form an owner has, the blocked
        # sentence in ## Inputs when every owner is of the none form, and the
        # stop sentence of SA-f in ## Result.
        forms = {ID_FORM[owner] for owner in METHOD_OWNERS.get(name, []) if owner in ID_FORM}
        if "path" in forms and ID_PATH_SENTENCE not in text:
            problems.append(f"methods/{name}.md: lacks M1's id-to-path sentence ({ID_PATH_SENTENCE})")
        if "glob" in forms and GLOB_SENTENCE not in text:
            problems.append(f"methods/{name}.md: lacks the no-shell Glob sentence ({GLOB_SENTENCE})")
        # The id-to-path sentence is held to a method with a path-form owner
        # (seam-2-C1-2): a method none of whose owners takes an id by path --
        # and every owner is of the none form -- must not tell the agent to run
        # `vsdd path`. The Glob sentence stays allowed in a path-form method as
        # its no-shell fallback, as methods/failing-tests.md carries one.
        if forms and "path" not in forms and ID_PATH_SENTENCE in text:
            problems.append(
                f"methods/{name}.md: carries the id-to-path sentence, but no owner is of the path form"
            )
        if forms == {"none"} and BLOCKED_SENTENCE not in section(text, "## Inputs"):
            problems.append(
                f"methods/{name}.md: ## Inputs lacks the blocked sentence (every owner returns ids of no form)"
            )
        # Neither id sentence when every owner is of the none form (SA-e, "no
        # other"; WG2-agents-2). Held for the none form only: a method of the
        # path form may carry the Glob sentence as a no-shell fallback, as
        # methods/failing-tests.md does.
        if forms == {"none"} and (ID_PATH_SENTENCE in text or GLOB_SENTENCE in text):
            problems.append(f"methods/{name}.md: carries an id sentence, but every owner is of the none form")
        if name == "spike":
            stop = SPIKE_STOP_SENTENCE
        elif name in REVIEWER_METHODS:
            stop = M4_REVIEWER_STOP_SENTENCE
        else:
            stop = M4_STOP_SENTENCE
        if stop not in section(text, "## Result"):
            problems.append(f"methods/{name}.md: ## Result lacks the stop sentence ({stop})")
        gate = METHOD_GATE.get(name)
        if gate:
            finish = section(text, "## Finish")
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
            result = section(text, "## Result")
            for field in data_requirements:
                if f"`{field}`" not in result:
                    problems.append(f"methods/{name}.md: ## Result does not name `{field}` in backticks")
    return problems


def _load_schema(name: str) -> dict:
    import json

    return json.loads((PLUGIN / "schemas" / f"{name}.schema.json").read_text())


def findings_methods() -> set:
    """The methods that return findings (WB-prelude-4, lint-close D12): a
    data schema of the method's ``METHOD_DATA`` row has a ``findings``
    property. ``tables/methods.toml`` marks exactly these ``findings = true``."""
    return {
        name
        for name, schemas in METHOD_DATA.items()
        if any("findings" in (_load_schema(schema).get("properties") or {}) for schema in schemas)
    }


def severity_problems(agents: dict) -> list:
    """D12: an agent that owns a method returning findings carries the line
    that is exactly ``## Severity``, by which the build stamps the severity
    table and the finding-key rule (``tools/build.py``'s ``is_reviewer``),
    read by the build's own predicate. One-way: an agent may carry the
    heading and own no such method."""
    problems = []
    for method in sorted(findings_methods()):
        for owner in METHOD_OWNERS.get(method, []):
            text = agents.get(owner)
            if text is None:
                problems.append(f"agents/{owner}.md: owns {method}, which returns findings, and has no file")
            elif not _build._has_severity_heading(text):
                problems.append(
                    f"agents/{owner}.md: owns {method}, which returns findings, and carries no "
                    "line '## Severity': add the heading, under which the build stamps the severity table"
                )
    return problems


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
    """Every vsdd subcommand the files name is a command: the reading is
    shipped_lint's one copy (E2), the names the registered ones with the
    design's beside them while the build runs and the registered ones alone
    once ``COMPLETE`` (D5). A stem label is carried to the check as the method
    file it is, so the reading takes every entry."""
    labelled = {
        (key if key.endswith(".md") else f"methods/{key}.md"): text
        for key, text in paths.items()
    }
    return _shipped_lint.mention_problems(labelled, _shipped_lint.command_names(_shipped_lint.COMPLETE))


def _all_files() -> tuple:
    agents = {p.stem: p.read_text() for p in sorted((PLUGIN / "agents").glob("*.md"))}
    methods = {p.stem: p.read_text() for p in sorted((PLUGIN / "methods").glob("*.md"))}
    return agents, methods


class TestShippedAgentAndMethodFiles(unittest.TestCase):
    def setUp(self):
        self.agents, self.methods = _all_files()

    def test_files_on_disk_are_covered_by_the_tables(self):
        """Equality both ways (D2 of the lint's close): every file on disk has
        its row and is listed, and every listed method has its file -- the
        tables are no wider than the disk."""
        for name in self.agents:
            self.assertIn(name, AGENT_METHODS, f"agents/{name}.md has no row")
        listed = {m for ms in AGENT_METHODS.values() for m in ms}
        for name in self.methods:
            self.assertIn(name, listed, f"methods/{name}.md is listed by no agent")
        for name in listed:
            self.assertIn(name, self.methods, f"methods/{name}.md has no row's file on disk")

    def test_an_owner_of_a_findings_method_carries_the_severity_heading(self):
        """D12: the stamps follow the heading alone, so an agent that owns a
        method returning findings must carry it."""
        self.assertTrue(findings_methods(), "no method returns findings: the check is vacuous")
        self.assertEqual(severity_problems(self.agents), [])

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
            finish = section(text, "## Finish")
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
            self.assertNotIn(SPIKE_LIMIT_RULE, section(text, "## Inputs"))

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
        block = _shipped_lint._check.design_path("topics/agent-shared-block.md").read_text()
        block = block.split("```markdown", 1)[1].split("```", 1)[0]
        normalize = lambda s: " ".join(s.split())
        self.assertEqual(normalize(block), normalize((NEXT / "workflow-lib" / "agent-shared.md").read_text()))

    def test_the_spec_keeps_no_history_phrase_and_carries_the_lost_wave_sentence(self):
        # S5R-agents-2: the two AU-S2-10 locations the first fix round left. S5R-agents-3: the
        # AU-P2-21 sentence whose absence made the 'fixed' record false.
        self.assertNotIn(
            "as first designed",
            _shipped_lint._check.design_path("packaging/tests-conformance.md").read_text(),
        )
        self.assertNotIn(
            "provisional", _shipped_lint._check.design_path("tables/methods.toml").read_text()
        )
        wave = _shipped_lint._check.design_path("topics/wave-script.md").read_text()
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

    def test_the_id_path_sentence_needs_a_path_form_owner(self):
        # seam-2-C1-2: a method whose owners are all of the glob form -- and so
        # a fortiori the none form -- must not carry the id-to-path sentence;
        # the shipped glob methods carry none, so the clause is theirs alone.
        for name in ("review-story-diff", "security-review"):
            owners = METHOD_OWNERS.get(name, [])
            self.assertGreater(len(owners), 0, name)
            self.assertEqual([o for o in owners if ID_FORM.get(o) == "path"], [], name)
            shipped = (PLUGIN / "methods" / f"{name}.md").read_text(encoding="utf-8")
            self.assertNotIn(ID_PATH_SENTENCE, shipped, name)
            problems = method_file_problems({name: shipped + "\n\n" + ID_PATH_SENTENCE})
            self.assertTrue(
                any("no owner is of the path form" in p for p in problems), (name, problems)
            )

    def test_a_path_form_method_may_carry_the_id_path_sentence(self):
        # The no-shell fallback rides only on a path-form method (SA-e,
        # "no other"): failing-tests.md is one, and the clause stays quiet.
        shipped = (PLUGIN / "methods" / "failing-tests.md").read_text(encoding="utf-8")
        self.assertIn(ID_PATH_SENTENCE, shipped)
        self.assertIn("path", {ID_FORM.get(o) for o in METHOD_OWNERS.get("failing-tests", [])})
        problems = method_file_problems({"failing-tests": shipped})
        self.assertFalse(
            any("no owner is of the path form" in p for p in problems), problems
        )

    def test_the_shipped_failing_tests_carries_the_glob_fallback(self):
        # The shipped failing-tests.md is a path-form method carrying the
        # Glob sentence as its no-shell fallback: the shipped file is clean,
        # clause and fallback alike.
        shipped = (PLUGIN / "methods" / "failing-tests.md").read_text(encoding="utf-8")
        self.assertIn(ID_PATH_SENTENCE, shipped)
        problems = method_file_problems({"failing-tests": shipped})
        self.assertEqual(
            [p for p in problems if "no owner is of the path form" in p or "none form" in p],
            [],
            problems,
        )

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


class TestSeam2Tables(unittest.TestCase):
    """The seam-2 tables (wave-2 ORDER.md section 3, item 5): the spec
    inversion, the one-sided checks, the tool-set expansions, the id forms of
    SA-e and the stop sentences of SA-f, with the worked cases of SA-i."""

    def test_agent_methods_is_the_spec_table_inverted(self):
        table = tomllib.loads(_shipped_lint._check.design_path("tables/methods.toml").read_text(encoding="utf-8"))
        inverted: dict[str, set] = {name: set() for name in ROSTER_AGENTS}
        for row in table["method"]:
            for owner in row["owner"]:
                inverted.setdefault(owner, set()).add(row["name"])
        self.assertEqual(set(AGENT_METHODS), set(inverted))
        for agent, methods in AGENT_METHODS.items():
            self.assertEqual(set(methods), inverted.get(agent, set()), agent)
        self.assertEqual(len(AGENT_METHODS), 20)
        self.assertEqual(AGENT_METHODS["clerk"], [])
        self.assertEqual(len({m for ms in AGENT_METHODS.values() for m in ms}), 77)

    def test_tool_sets_hold_the_rosters_twenty_rows(self):
        self.assertEqual(set(AGENT_TOOL_SETS), set(ROSTER_AGENTS))

    def test_the_set_expansions_of_sa_c(self):
        self.assertEqual(tools_expected(["VSDD"]), ["Bash"])
        self.assertEqual(tools_expected(["DEEP"]), list(MCP_DEEP))
        self.assertEqual(len(MCP_DEEP), 14)  # seven tools in both spellings
        self.assertEqual(tools_expected(["Read"]), ["Read"])  # no set: the name stands as itself

    def test_listed_methods_keep_digits(self):
        # SA-d: today's pattern [a-z-]+ dropped e2e-tests.
        self.assertEqual(listed_methods("## Method\nYour methods: `e2e-tests`, `tdd`.\n"), ["e2e-tests", "tdd"])

    def test_id_form_ties_to_its_sources(self):
        walls = tomllib.loads((PLUGIN / "py" / "vsdd" / "policy" / "walls.toml").read_text(encoding="utf-8"))
        self.assertEqual(set(ID_FORM), set(AGENT_METHODS) - {"clerk"})
        for agent, form in ID_FORM.items():
            if agent == "researcher":
                continue  # the one row set by hand: it is given paths and never ids
            sets = AGENT_TOOL_SETS[agent]
            row = walls[f"vsdd-factory:{agent}"]
            has_shell = "SHELL" in sets or "VSDD" in sets
            vsdd_groups = row.get("vsdd")
            reads = vsdd_groups is None or "read" in vsdd_groups
            if has_shell and reads:
                derived = "path"
            elif not has_shell and not any(
                covers in row.get("read_deny", []) for covers in ("spec-product", "spec-arch", "spec-ux")
            ):
                derived = "glob"
            else:
                derived = "none"
            self.assertEqual(form, derived, f"{agent}: the table holds {form}, its sources derive {derived}")

    def test_the_researcher_is_the_row_set_by_hand(self):
        self.assertEqual(ID_FORM["researcher"], "none")
        sets = AGENT_TOOL_SETS["researcher"]
        self.assertNotIn("SHELL", sets)
        self.assertNotIn("VSDD", sets)

    def test_reviewer_methods_are_the_methods_of_the_reviewer_tier(self):
        for method in REVIEWER_METHODS:
            owners = METHOD_OWNERS[method]
            self.assertTrue(owners, method)
            for owner in owners:
                self.assertEqual(ROSTER_AGENTS[owner], "reviewer", f"{method}: owner {owner}")
        for method in ("review-story-diff", "security-review", "holdout-eval", "ui-review", "review-scenarios"):
            self.assertIn(method, REVIEWER_METHODS)
        for method in ("arbitrate", "score-ideas", "research", "spike", "tdd"):
            self.assertNotIn(method, REVIEWER_METHODS)

    def test_a_row_method_without_a_file_yet_is_no_problem(self):
        # SA-b: technical-writer's row lists docs-drift, whose file does not ship
        # yet; the absence is no problem, and listing a shipped method of the row
        # passes without any exact-set match.
        self.assertIn("docs-drift", AGENT_METHODS["technical-writer"])
        text = TestAgentFileFixtureLoudness.GOOD_AGENT.replace("Your methods: `demo`.", "Your methods: `docs`.")
        problems = agent_file_problems({"technical-writer": text}, {"docs": "# docs\n"}, listed_by=AGENT_METHODS)
        self.assertEqual(problems, [], problems)

    NO_ROW_AGENT = (
        "---\nname: nobody\ndescription: An agent of no row.\n"
        "tools: Read, Bash\ncolor: green\n---\n\n## Inputs\nx\n\n## Method\nYour methods: `demo`.\n"
    )

    def test_an_agent_with_no_row_is_reported_by_name(self):
        problems = agent_file_problems({"nobody": self.NO_ROW_AGENT}, {"demo": "# demo\n"})
        self.assertTrue(any("nobody" in p and "no row in AGENT_METHODS" in p for p in problems), problems)
        self.assertTrue(any("nobody" in p and "no tool-set row" in p for p in problems), problems)

    def _fixture(self, name: str, *, inputs: str, sentences: list) -> str:
        """A method file that meets every check but the seam-2 sentences given."""
        fields = []
        for schema_name in METHOD_DATA.get(name, []):
            fields.extend(f"`{field}`" for field in _load_schema(schema_name).get("required", []))
        data = " ".join(fields)
        result = " ".join(([data] if data else []) + list(sentences))
        return (
            f"# {name}\n\n## When\nThe step that needs it.\n\n## Inputs\n{inputs}\n\n"
            "## Steps\n1. Do it.\n\n## Do not\n- Fake it.\n\n"
            "## Finish\n- Run the closing command as given.\n\n"
            "## Result\n" + result + "\n"
        )

    BLOCKED_INPUTS = "The story path. " + BLOCKED_SENTENCE

    def test_review_story_diff_is_glob_with_the_reviewer_stop(self):
        text = self._fixture(
            "review-story-diff", inputs="The story path.",
            sentences=[GLOB_SENTENCE, M4_REVIEWER_STOP_SENTENCE],
        )
        self.assertEqual(method_file_problems({"review-story-diff": text}), [])
        problems = method_file_problems({"review-story-diff": text.replace(GLOB_SENTENCE, "")})
        self.assertTrue(any("Glob sentence" in p for p in problems), problems)
        problems = method_file_problems({"review-story-diff": text.replace(M4_REVIEWER_STOP_SENTENCE, "")})
        self.assertTrue(any("stop sentence" in p for p in problems), problems)

    def test_research_is_none_and_blocked(self):
        text = self._fixture("research", inputs=self.BLOCKED_INPUTS, sentences=[M4_STOP_SENTENCE])
        self.assertEqual(method_file_problems({"research": text}), [])
        problems = method_file_problems({"research": text.replace(" " + BLOCKED_SENTENCE, "")})
        self.assertTrue(any("blocked sentence" in p for p in problems), problems)

    def test_holdout_eval_is_none_with_the_reviewer_stop(self):
        text = self._fixture("holdout-eval", inputs=self.BLOCKED_INPUTS, sentences=[M4_REVIEWER_STOP_SENTENCE])
        self.assertEqual(method_file_problems({"holdout-eval": text}), [])
        problems = method_file_problems({"holdout-eval": text.replace(M4_REVIEWER_STOP_SENTENCE, "")})
        self.assertTrue(any("stop sentence" in p for p in problems), problems)

    def test_a_none_form_method_carries_no_id_sentence(self):
        # SA-e's "no other": the research and holdout-eval methods belong to
        # none-form owners only, so an id sentence in them is a problem.
        for name, stop in (("research", M4_STOP_SENTENCE), ("holdout-eval", M4_REVIEWER_STOP_SENTENCE)):
            text = self._fixture(name, inputs=self.BLOCKED_INPUTS, sentences=[stop])
            self.assertEqual(method_file_problems({name: text}), [])
            for sentence in (ID_PATH_SENTENCE, GLOB_SENTENCE):
                problems = method_file_problems({name: self._fixture(name, inputs=self.BLOCKED_INPUTS, sentences=[stop, sentence])})
                self.assertTrue(
                    any("carries an id sentence" in p and "none form" in p for p in problems),
                    (name, sentence, problems),
                )

    def test_arbitrate_is_path(self):
        text = self._fixture("arbitrate", inputs="The story path.", sentences=[ID_PATH_SENTENCE, M4_STOP_SENTENCE])
        self.assertEqual(method_file_problems({"arbitrate": text}), [])
        problems = method_file_problems({"arbitrate": text.replace(ID_PATH_SENTENCE, "")})
        self.assertTrue(any("id-to-path" in p for p in problems), problems)

    def test_score_ideas_carries_both_id_sentences(self):
        text = self._fixture(
            "score-ideas", inputs="The story path.",
            sentences=[ID_PATH_SENTENCE, GLOB_SENTENCE, M4_STOP_SENTENCE],
        )
        self.assertEqual(method_file_problems({"score-ideas": text}), [])
        for sentence, needle in (
            (ID_PATH_SENTENCE, "id-to-path"),
            (GLOB_SENTENCE, "Glob sentence"),
        ):
            problems = method_file_problems({"score-ideas": text.replace(sentence, "")})
            self.assertTrue(any(needle in p for p in problems), (needle, problems))

    def test_spike_carries_the_spike_stop(self):
        text = self._fixture("spike", inputs="The story path.", sentences=[ID_PATH_SENTENCE, SPIKE_STOP_SENTENCE])
        self.assertEqual(method_file_problems({"spike": text}), [])
        problems = method_file_problems({"spike": text.replace(SPIKE_STOP_SENTENCE, "")})
        self.assertTrue(any("stop sentence" in p for p in problems), problems)

    def test_the_template_phrase_is_pinned(self):
        self.assertEqual(PLUGIN_DIR_PHRASE, "in the plugin directory (the parent of this file's `methods` folder)")


if __name__ == "__main__":
    unittest.main()
