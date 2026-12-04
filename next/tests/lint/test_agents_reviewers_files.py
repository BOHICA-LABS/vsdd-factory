"""Package A6a/A6b lint: the six reviewer agents and the twelve methods.

Held by the plan rewrite/plans/widen/wave-2/agents-reviewers.md (sections 3
and 7): the frame of the six agent files (t1), the exact method lists (t2),
the tools lines against the wall rows (t3), the method frame with the id
forms and the quoted sentences of the plan's 3.3 (t4), the result fields
against the data schemas (t5), the vsdd commands against the wall rows'
groups (t6), the report sentence against the artifact row (t7), the finding
shape against the schema enums (t8), the loudness of every check (t9), and
the adversary's line in the shipped ``score-ideas.md`` (t10).

The rows of the plan's section 3.1 stay here until ``lint-close`` takes them
into ``test_agent_files``; this module runs that checker under them (no
second frame check), with the roster and the stamping sources of
``test_roster_lint``. No test reads ``rewrite/spec``.
"""

from __future__ import annotations

import re
import sys
import tomllib
import unittest
from pathlib import Path

_LINT = Path(__file__).resolve().parent
if str(_LINT) not in sys.path:
    sys.path.insert(0, str(_LINT))
import test_agent_files as af  # noqa: E402

NEXT = af.NEXT
PLUGIN = af.PLUGIN
AGENTS = PLUGIN / "agents"
METHODS = PLUGIN / "methods"

#: The plan's section 3.1: the six agents' exact method lists, the shipped
#: two included, in the order the agent files list them.
SET: dict[str, list[str]] = {
    "adversary": ["review-specs", "review-stories", "review-story-diff", "review-wave", "review-system", "review-extraction", "score-ideas"],
    "security-reviewer": ["security-review"],
    "code-reviewer": ["review-diff", "pattern-sweep"],
    "holdout-evaluator": ["holdout-eval"],
    "scenario-reviewer": ["review-scenarios"],
    "ui-reviewer": ["ui-review"],
}
SIX = tuple(SET)
#: The unit's ten new methods, the two extended ones beside them: the twelve.
NEW = [
    "review-specs", "review-stories", "review-wave", "review-system",
    "review-extraction", "review-diff", "pattern-sweep", "holdout-eval",
    "review-scenarios", "ui-review",
]
TWELVE = tuple(NEW + ["review-story-diff", "security-review"])

#: The lines budget of a new method file (plan D9).
NEW_LINE_BUDGET = 100

#: R5, the report sentence of the plan's 3.2, word for word (t7). The eight
#: methods with a lens carry it; no other method does.
R5 = (
    "Only when the task gives a report path (an on-demand review): Write the report there, once, "
    "as a new file: frontmatter with the one key `commit`, the commit reviewed; then one section a "
    "finding, the most severe first; at most 16,000 bytes."
)
WITH_LENS = ("review-specs", "review-stories", "review-story-diff", "review-system", "review-extraction", "review-diff", "security-review", "ui-review")
#: The eight new review methods, the ten new less pattern-sweep and
#: holdout-eval: each applies R2, R3 and R6 to R8, and its ## Do not ends
#: with the two R6/R7 bullets (finding WR-agents-reviewers-6). The two
#: extended shipped files keep their own endings.
REVIEW_EIGHT = tuple(n for n in NEW if n not in ("pattern-sweep", "holdout-eval"))
DO_NOT_ENDING = ("- Fix anything.", "- Report what you did not read.")

#: R9, the sweep-data sentence of the plan's 3.2; the four methods that
#: return sweep data in a maintenance sweep carry it in ``## Result``.
R9 = (
    "When the step's schema is sweep data (a maintenance sweep): `data` holds `sweep`, the sweep's "
    "name from the task, `findings`, and `fixable`, the keys of the findings a mechanical change fixes."
)
SWEEP_METHODS = ("pattern-sweep", "review-scenarios", "ui-review", "security-review")

#: R10, the product-start sentence of the plan's 3.2 (P-READY), word for word,
#: as ORCH-50 ruled it: the start command carries `--head <commit>` as the
#: task dictates, and holds the words 'or the start command the task gives'.
R10 = (
    "Start the product: `vsdd -C <project dir> env start --subject <subject> --head <commit> --json`, "
    "or the start command the task gives, as the whole command of its own Bash call, gives the `url`; "
    "`ok` false, or `ready` false, means `blocked`, with its `error` or the `log` it names."
)
ENV_STOP = "Stop it the same way: `vsdd -C <project dir> env stop`."
STARTERS = ("holdout-eval", "ui-review")

#: The file sentence of holdout-eval (plan 3.3), and the glob it must agree with.
FILE_SENTENCE = (
    "The file of a scenario is the path given, or `<id>.md` in the scenario directory given; "
    "with neither, `blocked`."
)
SCREENSHOT_SENTENCE = "Screenshots stay in the temporary directory; the report names them."
DIFF_REPRO_SENTENCE = (
    "no `spec_ref`: a critical or high finding carries `repro`, a command or an input that shows the defect."
)

#: Sentences of the plan's 5.1 and of 3.3 pinned word for word (finding
#: WR-agents-reviewers-3): a method's text carries each row of its name,
#: checked in ``_method_problems`` with a problem naming the file and the
#: sentence, so a cut sentence fails t4 by name.
PINNED: dict[str, tuple[str, ...]] = {
    "holdout-eval": (
        "`ran` is false, with `satisfaction` 0, when you could not exercise it.",
        "no scenario text, no path, no contract id",
    ),
    "review-specs": (
        "Design the fix.",
    ),
    "review-scenarios": (
        "`summary`: counts only",
    ),
    "ui-review": (
        "an item that needs a browser is `not_checkable`, with that reason",
        "Open `http` addresses only.",
        "relative to the tree root, under `.factory/` relative to the project root",
    ),
    "review-diff": (
        "The lens `diff [base]` of an on-demand review.",
    ),
}

#: The agent-file rows of 3.1 and 5.1 pinned the same way, in
#: ``_agent_problems`` (finding WR-agents-reviewers-3), with the rows of
#: finding WR-agents-reviewers-7: ``(enforced)`` stands on what the rules
#: enforce, never on a discipline the rules only read beside the row.
AGENT_PINNED: dict[str, tuple[str, ...]] = {
    "holdout-evaluator": (
        "You assign no severity: the table is here because the findings built from your scores carry one.",
        "(enforced on your file reads and searches)",
        "git is refused only by the row's commands",
    ),
    "code-reviewer": (
        "Use for the lens `diff [base]` of an on-demand review",
    ),
    "scenario-reviewer": (
        "Review scenarios, never code (enforced); the walls row `vsdd-factory:scenario-reviewer` holds the rest of the wall.",
    ),
    "ui-reviewer": (
        "a `file:` address is judged as a read (enforced)",
    ),
}

#: The shape of 3.3 (t8): per method, the primary scope of its Shape step and
#: the categories and owners the finding schema must have room for, and the
#: method text must carry.
SCOPE_OF: dict[str, str] = {
    "review-specs": "spec", "review-stories": "spec", "review-wave": "integration",
    "review-system": "system", "review-extraction": "spec", "review-diff": "unit",
    "pattern-sweep": "unit", "review-scenarios": "spec", "ui-review": "spec",
}
#: Every scope, category and owner the nine shaping methods use together.
SCOPES_USED = ("unit", "integration", "system", "spec")
CATEGORY_OF: dict[str, list[str]] = {
    "review-specs": ["spec", "traceability"], "review-stories": ["spec", "traceability"],
    "review-wave": ["integration", "spec-fidelity", "code", "test"],
    "review-system": ["spec-fidelity", "integration", "code", "performance", "docs"],
    "review-extraction": ["spec-fidelity"],
    "review-diff": ["code", "test", "security", "performance", "docs"],
    "pattern-sweep": ["code"], "review-scenarios": ["spec", "traceability"],
    "ui-review": ["accessibility", "ux"],
}
OWNER_OF: dict[str, list[str]] = {
    "review-specs": ["product-owner", "architect", "ux-designer", "codebase-analyzer"],
    "review-stories": ["story-writer"], "review-wave": ["test-writer", "implementer"],
    "review-system": ["test-writer", "implementer"], "review-extraction": ["codebase-analyzer"],
    "review-diff": ["test-writer", "implementer"], "pattern-sweep": ["implementer"],
    "review-scenarios": ["product-owner"],
    "ui-review": ["ux-designer", "demo-recorder", "implementer"],
}


def _findings_enum(field: str) -> list:
    import json

    data = json.loads((PLUGIN / "schemas" / "finding.schema.json").read_text())
    return data["properties"][field]["enum"]


def _policy(name: str) -> dict:
    return tomllib.loads((PLUGIN / "py" / "vsdd" / "policy" / f"{name}.toml").read_text(encoding="utf-8"))


WALLS = _policy("walls")


def _wall_row(agent: str) -> dict:
    return WALLS[f"vsdd-factory:{agent}"]


def _agent_texts() -> dict:
    return {name: (AGENTS / f"{name}.md").read_text(encoding="utf-8") for name in SIX}


def _method_texts() -> dict:
    return {name: (METHODS / f"{name}.md").read_text(encoding="utf-8") for name in TWELVE}


def _tools_line(text: str) -> str:
    for line in text.splitlines():
        if line.startswith("tools:"):
            return line
    return ""


def _tools_in_order(sets: list) -> list[str]:
    """The tools of one row of ``af.AGENT_TOOL_SETS`` written out, in the
    order of the sets and of each set's own expansion: 3.1's "written out,
    in order", which a set comparison alone does not hold (finding
    WR-agents-reviewers-3). The expansion is ``af._tools_expected``'s, not a
    second copy of it (finding WR-agents-reviewers-C1-3): every name the
    chain does not order here -- a set of ``af`` added after this file was
    written included -- is expanded by ``af._tools_expected`` itself, so the
    two can never disagree on which tools a row spells. A set name that
    gains an ordered expansion of its own in ``af`` still needs a branch
    here, so the order of its tools is judged and not left to a set; until
    ``lint-close`` takes the 3.1 rows into ``test_agent_files``, where the
    finding's deletion of this helper lands."""
    out: list[str] = []
    for name in sets:
        if name == "DOCS":
            out.extend(af.MCP_DOCS)
        elif name == "LOOKUP":
            out.extend(af.MCP_LOOKUP)
        elif name == "DEEP":
            out.extend(af.MCP_DEEP)
        elif name == "BROWSER":
            out.extend(af.MCP_BROWSER)
        elif name == "STORYBOOK":
            out.extend(af.STORYBOOK)
        elif name == "VSDD":
            out.append("Bash")
        elif name in af.TOOL_SETS:
            out.extend(af.TOOL_SETS[name])
        else:
            out.extend(sorted(af._tools_expected([name])))
    return out


def _tools_order_problems(name: str, text: str) -> list[str]:
    """3.1: the agent's tools line is its sets written out in order, read
    as a list, not merely as a set."""
    expected = _tools_in_order(af.AGENT_TOOL_SETS[name])
    actual = af._frontmatter_tools(text)
    if actual != expected:
        return [f"agents/{name}.md: the tools line is not its sets written out in order: {expected}"]
    return []


def _vsdd_commands(text: str) -> list[str]:
    """The backticked ``vsdd`` command spans, with ``-C <project dir>`` stripped:
    ``vsdd env start --json`` from ```vsdd -C <project dir> env start --json```."""
    found = []
    for span in re.findall(r"`([^`]+)`", text):
        stripped = span.strip()
        if not stripped.startswith("vsdd "):
            continue
        stripped = stripped[5:].replace("-C <project dir> ", "").strip()
        if stripped:
            found.append(stripped)
    return found


def _command_group(command: str, agent: str) -> str | None:
    """The [callers] group whose entry prefixes the command, among the groups
    the agent's row holds; None when no held group covers it."""
    groups = _wall_row(agent).get("vsdd", [])
    callers = WALLS["callers"]
    for group in groups:
        for entry in callers.get(group, []):
            words = entry.split()
            if command.split()[: len(words)] == words:
                return group
    return None


def _agent_problems(agents: dict) -> list[str]:
    """t1 and t2's checks over the six agents, in one pass."""
    problems = []
    from tests.lint import test_roster_lint as rl

    roster = rl.load_roster()
    lib = rl.stamping_sources()
    for name in SIX:
        if name not in agents:
            problems.append(f"agents/{name}.md: the file is missing")
            continue
        text = agents[name]
        # t1: the frame's order — Rules, Severity, Inputs, Method, Result, shared last.
        marks = [text.find(h) for h in ("## Rules", "## Severity", "## Inputs", "## Method", "## Result")]
        if any(m < 0 for m in marks) or marks != sorted(marks):
            problems.append(f"agents/{name}.md: the frame sections are out of order or missing: {marks}")
        method_paragraph = af.section(text, "## Method")
        for sentence in (
            "Your task's first line names your method and its file: read that file first and follow it.",
            "A method not in this list, or a missing file, means blocked.",
        ):
            if sentence not in method_paragraph:
                problems.append(f"agents/{name}.md: ## Method lacks the frame sentence {sentence!r}")
        for sentence in (
            "Fill in the result schema you were given.",
            "If you were given none, end your reply with the same facts under the headings STATUS, SUMMARY and ARTIFACTS.",
        ):
            if sentence not in af.section(text, "## Result"):
                problems.append(f"agents/{name}.md: ## Result lacks the closing sentence {sentence!r}")
        if not text.rstrip().endswith("<!-- <<< stamped:shared -->"):
            problems.append(f"agents/{name}.md: the shared marker pair is not last")
        # t2: the exact method list, the files on disk beside them.
        listed = af.listed_methods(text)
        if listed != SET[name]:
            problems.append(f"agents/{name}.md lists {listed}, the plan's list is {SET[name]}")
        for method in listed:
            if not (METHODS / f"{method}.md").exists():
                problems.append(f"agents/{name}.md lists method {method}, which has no method file")
        path = AGENTS / f"{name}.md"
        problems.extend(f"agents/{name}.md: {p}" for p in rl.agent_problems(path, roster, lib))
        for sentence in AGENT_PINNED.get(name, ()):
            if sentence not in text:
                problems.append(f"agents/{name}.md: lacks the pinned sentence {sentence!r}")
        problems.extend(_tools_order_problems(name, text))
    return problems


def _method_problems(methods: dict, owners_map: dict | None = None) -> list[str]:
    """t4's frame and quoted sentences over the twelve, one pass.
    ``owners_map`` stands in ``af.METHOD_OWNERS`` for the loudness case."""
    problems = []
    for name in TWELVE:
        if name not in methods:
            problems.append(f"methods/{name}.md: the file is missing")
            continue
        text = methods[name]
        if not re.search(rf"(?m)^# {re.escape(name)}$", text):
            problems.append(f"methods/{name}.md: the title must be the line '# {name}'")
        at = -1
        for heading in af.METHOD_HEADINGS:
            at_next = text.find(heading, at + 1)
            if at_next < 0:
                problems.append(f"methods/{name}.md is missing the heading '{heading}'")
                break
            at = at_next
        stop = af.M4_REVIEWER_STOP_SENTENCE
        if stop not in af.section(text, "## Result"):
            problems.append(f"methods/{name}.md: ## Result lacks the stop sentence ({stop})")
        owners = (af.METHOD_OWNERS if owners_map is None else owners_map).get(name, [])
        if not owners:
            problems.append(
                f"methods/{name}.md: has no owner row in METHOD_OWNERS, so its id and blocked sentences go unchecked"
            )
        forms = {af.ID_FORM[o] for o in owners}
        if forms == {"none"}:
            if af.BLOCKED_SENTENCE not in af.section(text, "## Inputs"):
                problems.append(f"methods/{name}.md: ## Inputs lacks the blocked sentence (every owner is of the none form)")
        for sentence, wanted in ((af.ID_PATH_SENTENCE, "path" in forms), (af.GLOB_SENTENCE, "glob" in forms)):
            if wanted and sentence not in text:
                problems.append(f"methods/{name}.md: lacks its {list(forms)[0]}-form id sentence ({sentence})")
            if not wanted and sentence in text:
                problems.append(f"methods/{name}.md: carries an id sentence, but no owner is of that form")
        if name in NEW and len(text.splitlines()) > NEW_LINE_BUDGET:
            problems.append(f"methods/{name}.md is over the {NEW_LINE_BUDGET}-line budget")
        if (name in WITH_LENS) != (R5 in text):
            problems.append(f"methods/{name}.md: the report sentence is misplaced (lens carrier: {name in WITH_LENS})")
        if name in REVIEW_EIGHT:
            bullets = [ln.strip() for ln in af.section(text, "## Do not").splitlines() if ln.startswith("- ")]
            if tuple(bullets[-2:]) != DO_NOT_ENDING:
                problems.append(f"methods/{name}.md: ## Do not does not end with {' and '.join(DO_NOT_ENDING)}")
        for sentence in PINNED.get(name, ()):
            if sentence not in text:
                problems.append(f"methods/{name}.md: lacks the pinned sentence {sentence!r}")
        if name == "pattern-sweep":
            if "`fixable`" not in af.section(text, "## Result"):
                problems.append("methods/pattern-sweep.md: ## Result does not name the sweep data")
        elif (name in SWEEP_METHODS) != (R9 in af.section(text, "## Result")):
            problems.append(f"methods/{name}.md: the sweep-data sentence is misplaced (carrier: {name in SWEEP_METHODS})")
        if name in STARTERS:
            if R10 not in text:
                problems.append(f"methods/{name}.md: lacks the product-start sentence")
            if ENV_STOP not in af.section(text, "## Finish"):
                problems.append(f"methods/{name}.md: ## Finish lacks the env-stop sentence")
        if name == "holdout-eval":
            if FILE_SENTENCE not in text:
                problems.append("methods/holdout-eval.md: lacks the scenario-file sentence")
        if name == "ui-review" and SCREENSHOT_SENTENCE not in text:
            problems.append("methods/ui-review.md: lacks the screenshot sentence")
        if name == "review-diff" and DIFF_REPRO_SENTENCE not in text:
            problems.append("methods/review-diff.md: lacks the repro-anchors sentence")
    return problems


#: The three data schemas of t5, in the order their files are read.
DATA_SCHEMAS = ("review-data", "holdout-data", "sweep-data")


def _data_problems(methods: dict, schemas: dict | None = None) -> list[str]:
    """t5: every required name of the data schema a method returns is in
    backticks in its ## Result. A schema whose ``required`` key is absent
    or empty is reported by name, never passed in silence (finding
    WR-agents-reviewers-5); ``schemas`` stands in the parsed files."""
    problems = []
    wanted: dict[str, list[str]] = {}
    for schema in DATA_SCHEMAS:
        data = (schemas or {}).get(schema)
        if data is None:
            import json

            data = json.loads((PLUGIN / "schemas" / f"{schema}.schema.json").read_text())
        required = data.get("required")
        if not required:
            problems.append(f"schemas/{schema}.schema.json: names no required list, so no field of it is checked")
            required = []
        wanted[schema] = required
    holders: dict[str, list[str]] = {}
    for name in TWELVE:
        if name == "holdout-eval":
            holders.setdefault("holdout-data", []).append(name)
        elif name == "pattern-sweep":
            holders.setdefault("sweep-data", []).append(name)
        else:
            holders.setdefault("review-data", []).append(name)
    for schema, names in holders.items():
        for name in names:
            result = af.section(methods[name], "## Result")
            for field in wanted[schema]:
                if f"`{field}`" not in result:
                    problems.append(f"methods/{name}.md: ## Result does not name `{field}` in backticks")
    return problems


#: The agents that list each method, read back from SET (t2's own lists):
#: the (file, agent) pairs of t6 are built from it, so the cross test and
#: the lint judge the same pairs.
LISTERS: dict[str, list[str]] = {}
for _agent, _owned in SET.items():
    for _method in _owned:
        LISTERS.setdefault(_method, []).append(_agent)


def _command_pairs(agents: dict, methods: dict) -> list[tuple[str, str, str]]:
    """Every (label, text, agent) pair t6 judges (finding
    WR-agents-reviewers-4): each agent file with its own agent, each method
    with every agent that lists it -- a method of a Bash-less agent and the
    own file of a Bash agent are read too, which the owner-only loop missed."""
    pairs = [(f"agents/{name}.md", text, name) for name, text in agents.items()]
    pairs.extend(
        (f"methods/{name}.md", methods[name], agent)
        for name in TWELVE
        if name in methods
        for agent in LISTERS.get(name, [])
        if agent in agents
    )
    return pairs


def _command_problems(agents: dict, methods: dict) -> list[str]:
    """t6: over every (file, agent) pair, a backticked vsdd command of an
    agent whose row has no Bash is itself the problem; a Bash agent's
    command is judged registered and in a [callers] group its row holds."""
    problems = []
    from vsdd.cli.dispatch import commands

    registered = [" ".join(k) for k in commands()]
    for label, text, agent in _command_pairs(agents, methods):
        has_bash = "vsdd" in _wall_row(agent)
        for command in _vsdd_commands(text):
            if not has_bash:
                problems.append(f"{label} names `vsdd {command}`, but {agent} has no Bash tool")
                continue
            if not any(command.startswith(name) for name in registered):
                problems.append(f"{label} names the unregistered command `vsdd {command}`")
                continue
            if _command_group(command, agent) is None:
                problems.append(
                    f"{label} names `vsdd {command}`, no [callers] group of {agent} holds it"
                )
    return problems


def _report_problems(methods: dict, row: dict | None = None) -> list[str]:
    """t7: each file carrying the report step names each key of
    [review-report].frontmatter and the row's byte cap. A row whose
    frontmatter key is absent or empty is reported by name, never passed
    in silence (finding WR-agents-reviewers-5); ``row`` stands in the file."""
    problems = []
    if row is None:
        row = _policy("artifacts")["review-report"]
    keys = row.get("frontmatter")
    if not keys:
        problems.append("[review-report]: the row names no frontmatter keys, so no report key is checked")
        keys = {}
    for name, text in methods.items():
        if "Only when the task gives a report path (an on-demand review):" not in text:
            continue
        for key in keys:
            if f"`{key}`" not in text:
                problems.append(f"methods/{name}.md: the report sentence does not name the frontmatter key `{key}` in backticks")
        if "at most 16,000 bytes" not in text:
            problems.append(f"methods/{name}.md: the report sentence's byte cap disagrees with [review-report].max_bytes")
    if row.get("max_bytes") != 16000:
        problems.append("[review-report].max_bytes is not 16000")
    return problems


def _shape_problems(methods: dict) -> list[str]:
    """t8: the scopes, categories and owners of 3.3 are in the finding
    schema's enums, and each method's Shape step carries them."""
    problems = []
    scopes = _findings_enum("scope")
    categories = _findings_enum("category")
    owners = _findings_enum("owner")
    for name in SCOPE_OF:
        text = methods[name]
        shape = [ln for ln in text.splitlines() if "Shape each finding:" in ln]
        if not shape:
            problems.append(f"methods/{name}.md: no 'Shape each finding:' step")
            continue
        for scope in SCOPES_USED:
            if scope not in scopes:
                problems.append(f"{name}: scope {scope} is not in the schema's enum")
        primary = SCOPE_OF[name]
        if primary not in scopes:
            problems.append(f"methods/{name}.md: scope {primary} is not in the schema's enum")
        if f"`scope` `{primary}`" not in shape[0]:
            problems.append(f"methods/{name}.md: the Shape step does not set scope {primary}")
        for category in CATEGORY_OF[name]:
            if category not in categories:
                problems.append(f"methods/{name}.md: category {category} is not in the schema's enum")
            if f"`{category}`" not in shape[0]:
                problems.append(f"methods/{name}.md: the Shape step does not name the category `{category}`")
        for owner in OWNER_OF[name]:
            if owner not in owners:
                problems.append(f"methods/{name}.md: owner {owner} is not in the schema's enum")
            if f"`{owner}`" not in shape[0]:
                problems.append(f"methods/{name}.md: the Shape step does not name the owner `{owner}`")
    scenario = methods["review-scenarios"]
    shape_line = [ln for ln in scenario.splitlines() if "Shape each finding:" in ln][0]
    named = set(re.findall(r"`([a-z0-9-]+)`", shape_line))
    foreign = (named & set(af.AGENT_METHODS)) - {"product-owner"}
    if foreign:
        problems.append(f"methods/review-scenarios.md names an owner besides product-owner: {sorted(foreign)}")
    return problems


class TestReviewerAgentFiles(unittest.TestCase):
    def setUp(self):
        self.agents = _agent_texts()
        self.methods = _method_texts()

    def test_frame(self):
        """t1: the frame of 3.1 in order, word for word where shipped, at most
        eight Rules bullets; agent_problems gives []."""
        problems = _agent_problems(self.agents)
        self.assertEqual(problems, [], "\n".join(problems))

    def test_methods_listed(self):
        """t2: each of the six lists exactly its methods; each has a file."""
        for name, text in self.agents.items():
            self.assertEqual(af.listed_methods(text), SET[name], name)
        for method in SET["adversary"]:
            self.assertTrue((METHODS / f"{method}.md").exists(), method)

    def test_tools(self):
        """t3: each tools value is quoted and is its sets written out; by the
        wall row, Write only with a write grant, Bash only with a vsdd key,
        Agent only with the spike runner in dispatch, and each then present."""
        for name, text in self.agents.items():
            line = _tools_line(text)
            self.assertTrue(line.startswith('tools: "'), f"{name}: the tools line is not quoted")
            row = _wall_row(name)
            tools = set(af._frontmatter_tools(text))
            self.assertEqual(tools, set(af._tools_expected(af.AGENT_TOOL_SETS[name])), name)
            granted_write = bool(row.get("write"))
            self.assertEqual("Write" in tools, granted_write, f"{name}: Write versus the write grant")
            has_bash = "vsdd" in row
            self.assertEqual("Bash" in tools, has_bash, f"{name}: Bash versus the vsdd key")
            spikes = "vsdd-factory:spike-runner" in row.get("dispatch", [])
            self.assertEqual("Agent" in tools, spikes, f"{name}: Agent versus the spike dispatch")
            if granted_write:
                self.assertIn("Write", tools, name)

    def test_tools_order_expansion_agrees_with_the_frame(self):
        """t3's set check and t1's order check read one expansion (finding
        WR-agents-reviewers-C1-3): for every row of ``af.AGENT_TOOL_SETS``,
        and for a name no branch of ``_tools_in_order`` knows, the tools
        ``_tools_in_order`` spells are the tools ``af._tools_expected``
        computes, so a set added to ``af`` alone cannot split the two
        checks."""
        for name, sets in af.AGENT_TOOL_SETS.items():
            self.assertEqual(set(_tools_in_order(sets)), af._tools_expected(sets), name)
        self.assertEqual(set(_tools_in_order(["Read"])), af._tools_expected(["Read"]))
        strange = "SET_NEITHER_HELPER_KNOWS"
        self.assertEqual(af._tools_expected([strange]), {strange}, strange)
        self.assertEqual(set(_tools_in_order([strange])), {strange}, strange)

    def test_method_frame(self):
        """t4: title, headings in order, the reviewer stop sentence, R1 in the
        owner's id form, the line budget, and the quoted sentences of 3.3."""
        problems = _method_problems(self.methods)
        self.assertEqual(problems, [], "\n".join(problems))
        # <id>.md against [holdout-scenario].glob: the id fills the file name.
        glob = _policy("artifacts")["holdout-scenario"]["glob"]
        self.assertTrue(glob.endswith("<NNN>.md"), glob)
        self.assertIn("`<id>.md`", self.methods["holdout-eval"])

    def test_result_names_the_data(self):
        """t5: each required name of review-data, holdout-data or sweep-data
        is in backticks in the ## Result of each method returning it."""
        problems = _data_problems(self.methods)
        self.assertEqual(problems, [], "\n".join(problems))

    def test_commands_fit_the_row(self):
        """t6: each backticked vsdd command is registered and in a [callers]
        group its agent's row holds; an agent without Bash names none."""
        problems = _command_problems(self.agents, self.methods)
        self.assertEqual(problems, [], "\n".join(problems))
        for command in _vsdd_commands(self.agents["holdout-evaluator"]):
            self.assertIsNotNone(_command_group(command, "holdout-evaluator"), command)

    def test_report_sentence(self):
        """t7: R5 is in the eight methods with a lens and no other, with each
        key of [review-report].frontmatter and its max_bytes."""
        for name, text in self.methods.items():
            self.assertEqual(name in WITH_LENS, R5 in text, name)
        problems = _report_problems(self.methods)
        self.assertEqual(problems, [], "\n".join(problems))

    def test_finding_shape(self):
        """t8: the Shape step's scopes, categories and owners are in the
        schema's enums; review-scenarios names only product-owner."""
        problems = _shape_problems(self.methods)
        self.assertEqual(problems, [], "\n".join(problems))

    def test_score_ideas_serves_the_adversary(self):
        """t10 (N2, on the file agents-product built): the adversary's line."""
        self.assertIn("adversary: `novelty` and `challenge`.", (METHODS / "score-ideas.md").read_text(encoding="utf-8"))
        self.assertIn("score-ideas", SET["adversary"])

    def test_review_specs_reads_the_request_where_there_is_no_brief(self):
        """ORCH-236 clause 4: the brief is an input where the task names one;
        where the task says the project has none, step 3 reads the request;
        and an input the task named that is missing still means blocked."""
        text = self.methods["review-specs"]
        self.assertIn("the brief, where the task names one;", text)
        # fix-feature-brief-C1-1: where the project has no brief the change
        # request is the input, at the path the task gives — the reviewer has
        # no shell and reads paths as given.
        self.assertIn("where the task says the project has no brief, the change request at the path the task gives;", text)
        self.assertIn("behaviour the request asks for that no contract states", text)
        self.assertIn("A required input that is missing means `blocked`, not a substitute.", text)
        # The on-demand reading of the brief is asserted whole: a bare 'else
        # none' is satisfied by the Scope's reading on the same line and would
        # miss the brief's own going.
        self.assertIn(
            "the brief is the brief.md Glob finds under `<project dir>/.factory/specs`, else none;",
            text)


class TestBrokenFilesAreNamed(unittest.TestCase):
    """t9: each check names a missing file, row or section, and gives [] on
    the shipped files."""

    def setUp(self):
        self.agents = _agent_texts()
        self.methods = _method_texts()

    def test_a_missing_agent_file_is_named(self):
        agents = dict(self.agents)
        del agents["code-reviewer"]
        problems = _agent_problems(agents)
        self.assertTrue(any("code-reviewer" in p for p in problems), problems)

    def test_a_dropped_section_is_named(self):
        agents = dict(self.agents)
        agents["ui-reviewer"] = agents["ui-reviewer"].replace("## Severity", "## Caliber", 1)
        problems = _agent_problems(agents)
        self.assertTrue(any("Severity" in p or "out of order" in p for p in problems), problems)

    def test_a_missing_method_file_is_named(self):
        methods = dict(self.methods)
        del methods["review-wave"]
        problems = _method_problems(methods)
        self.assertTrue(any("review-wave" in p for p in problems), problems)

    def test_a_dropped_method_heading_is_named(self):
        methods = dict(self.methods)
        methods["review-diff"] = methods["review-diff"].replace("## Do not", "## Won't", 1)
        problems = _method_problems(methods)
        self.assertTrue(any("## Do not" in p for p in problems), problems)

    def test_an_id_sentence_in_a_none_form_method_is_named(self):
        methods = dict(self.methods)
        methods["holdout-eval"] = methods["holdout-eval"].replace(
            "Use paths as given; build none.", "Use paths as given; build none. " + af.ID_PATH_SENTENCE + ".", 1
        )
        problems = _method_problems(methods)
        self.assertTrue(any("id sentence" in p for p in problems), problems)

    def test_a_data_field_miss_is_named(self):
        methods = dict(self.methods)
        methods["ui-review"] = methods["ui-review"].replace("`claim_checks`", "`claims`", 1)
        problems = _data_problems(methods)
        self.assertTrue(any("`claim_checks`" in p for p in problems), problems)

    def test_an_unregistered_or_ungranted_command_is_named(self):
        methods = dict(self.methods)
        methods["holdout-eval"] = methods["holdout-eval"].replace(
            "`vsdd -C <project dir> env stop`", "`vsdd -C <project dir> path HS-001`", 1
        )
        problems = _command_problems(self.agents, methods)
        self.assertTrue(any("no [callers] group" in p for p in problems), problems)

    def test_a_report_key_drift_is_named(self):
        problems = _report_problems(dict(self.methods))
        self.assertEqual(problems, [])
        broken = dict(self.methods)
        broken["review-diff"] = broken["review-diff"].replace("`commit`", "`sha`", 1)
        problems = _report_problems(broken)
        self.assertTrue(any("commit" in p for p in problems), problems)

    def test_an_off_enum_owner_is_named(self):
        methods = dict(self.methods)
        methods["review-scenarios"] = methods["review-scenarios"].replace(
            "`owner` `product-owner`", "`owner` `scenario-reviewer`", 1
        )
        problems = _shape_problems(methods)
        self.assertTrue(any("scenario-reviewer" in p for p in problems), problems)

    # --- the pinned sentences (finding WR-agents-reviewers-3) --------------

    def test_a_cut_pinned_sentence_is_named(self):
        for name, sentences in PINNED.items():
            for sentence in sentences:
                methods = dict(self.methods)
                methods[name] = methods[name].replace(sentence, "", 1)
                problems = _method_problems(methods)
                self.assertTrue(
                    any(f"methods/{name}.md" in p and "pinned sentence" in p for p in problems),
                    (name, sentence, problems),
                )

    def test_a_cut_pinned_agent_sentence_is_named(self):
        for name, sentences in AGENT_PINNED.items():
            for sentence in sentences:
                agents = dict(self.agents)
                agents[name] = agents[name].replace(sentence, "", 1)
                problems = _agent_problems(agents)
                self.assertTrue(
                    any(f"agents/{name}.md" in p and "pinned sentence" in p for p in problems),
                    (name, sentence, problems),
                )

    def test_a_reversed_tools_line_is_named(self):
        agents = dict(self.agents)
        line = _tools_line(agents["code-reviewer"])
        tools = af._frontmatter_tools(agents["code-reviewer"])
        reversed_line = "tools: \"" + ", ".join(reversed(tools)) + "\""
        agents["code-reviewer"] = agents["code-reviewer"].replace(line, reversed_line, 1)
        problems = _agent_problems(agents)
        self.assertTrue(any("in order" in p for p in problems), problems)

    # --- the report sentence's carriers (finding WR-agents-reviewers-2) ----

    def test_a_report_sentence_on_a_lensless_method_is_named(self):
        methods = dict(self.methods)
        methods["review-scenarios"] = methods["review-scenarios"].rstrip() + "\n" + R5 + "\n"
        problems = _method_problems(methods)
        self.assertTrue(
            any("review-scenarios" in p and "report sentence" in p for p in problems), problems
        )

    def test_a_cut_do_not_ending_bullet_is_named(self):
        for name in REVIEW_EIGHT:
            methods = dict(self.methods)
            methods[name] = methods[name].replace("- Fix anything.\n", "", 1)
            problems = _method_problems(methods)
            self.assertTrue(
                any(f"methods/{name}.md" in p and "## Do not" in p for p in problems),
                (name, problems),
            )

    # --- the (file, agent) pairs of t6 (finding WR-agents-reviewers-4) -----

    def test_a_command_in_a_bashless_agents_method_is_named(self):
        methods = dict(self.methods)
        methods["review-specs"] = methods["review-specs"].replace(
            "## Do not", "`vsdd -C <project dir> env start --subject s --json`.\n\n## Do not", 1
        )
        problems = _command_problems(self.agents, methods)
        self.assertTrue(any("review-specs" in p and "no Bash tool" in p for p in problems), problems)

    def test_a_command_outside_the_agents_row_is_named(self):
        agents = dict(self.agents)
        agents["ui-reviewer"] = agents["ui-reviewer"].replace(
            "## Method", "The gate: `vsdd -C <project dir> gate wave`.\n\n## Method", 1
        )
        problems = _command_problems(agents, self.methods)
        self.assertTrue(any("ui-reviewer.md" in p and "no [callers] group" in p for p in problems), problems)

    # --- the loud keys (finding WR-agents-reviewers-5) ----------------------

    def test_a_schema_without_required_is_named(self):
        broken = {schema: {} for schema in DATA_SCHEMAS}
        problems = _data_problems(self.methods, schemas=broken)
        self.assertEqual(len(problems), len(DATA_SCHEMAS), problems)
        self.assertTrue(all("required" in p for p in problems), problems)

    def test_a_report_row_without_frontmatter_is_named(self):
        problems = _report_problems(self.methods, row={"max_bytes": 16000})
        self.assertTrue(any("frontmatter" in p for p in problems), problems)
        problems = _report_problems(self.methods, row={})
        self.assertTrue(any("frontmatter" in p for p in problems), problems)
        self.assertTrue(any("max_bytes" in p for p in problems), problems)

    def test_a_method_without_an_owner_row_is_named(self):
        owners_map = {name: rows for name, rows in af.METHOD_OWNERS.items() if name != "review-diff"}
        problems = _method_problems(self.methods, owners_map=owners_map)
        self.assertTrue(
            any("review-diff" in p and "METHOD_OWNERS" in p for p in problems), problems
        )

    def test_the_shipped_files_pass_every_check(self):
        self.assertEqual(_agent_problems(self.agents), [])
        self.assertEqual(_method_problems(self.methods), [])
        self.assertEqual(_data_problems(self.methods), [])
        self.assertEqual(_command_problems(self.agents, self.methods), [])
        self.assertEqual(_report_problems(self.methods), [])
        self.assertEqual(_shape_problems(self.methods), [])


if __name__ == "__main__":
    unittest.main()
