"""Package A3 lint: the analysis-and-research agent files and their methods.

Holds the files this unit ships -- agents ``codebase-analyzer``,
``researcher`` and ``spike-runner`` and their eleven method files -- to
plan ``rewrite/plans/widen/wave-2/agents-analysis.md`` section 7:

- f1 the frame, section for section as ``agents/architect.md`` holds it;
- f2 the runner's isolation, tool list and one-method sentence;
- f3 the researcher has no shell and no id sentence anywhere;
- f4 the spike method's two examples validate, its Result names every
  required field, the five verdicts, the schema's caps and the stop
  sentence, and its steps name ``cached``, ``refused``, ``busy``,
  ``--increment`` and ``spike close``;
- f5 paths, caps, kinds and passes against the two rows of
  ``policy/artifacts.toml``, and both skeletons on disk;
- f6 every command and option of ``runSpike()``'s prompt is in
  ``methods/spike.md``;
- f7 the local-server sentences (``LOCAL_SHELL``, ``LOCAL_NONE``) and the
  C5 fallback and zero-source sentences;
- f8 each method's ``## Result`` names its ``data`` fields of the plan's
  3.4 table, its ``summary`` labels and ``ON_STOP``;
- f9 every check passes a good text and names a missing file or heading;
  none skips.

The sentences this unit introduces live here (the plan's section 4) until
``lint-close`` moves them: ``ON_STOP``, ``RESEARCH_NO_SHELL``,
``LOCAL_SHELL``, ``LOCAL_NONE``, ``CITATION_FORM``.
"""

from __future__ import annotations

import importlib.util
import json
import re
import tomllib
import unittest
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"

AGENTS = ("codebase-analyzer", "researcher", "spike-runner")
ANALYZER_METHODS = ("ingest-broad", "ingest-deepen", "ingest-synthesis", "port-analysis", "disposition")
RESEARCH_METHODS = ("research", "market-intel", "discovery", "risk-sweep", "retrospective")
SEARCH_METHODS = ("research", "market-intel", "discovery", "risk-sweep")
METHODS = ANALYZER_METHODS + RESEARCH_METHODS + ("spike",)

_FRAME_KEYS = ["name", "description", "model", "effort", "tools", "color", "omitClaudeMd"]

ON_STOP = "On a stop every `data` field is present and empty."
NEVER_BLOCKED = "This method never stops `blocked`."
# WR-agents-analysis-2: the map gate needs at least one module, and the Do
# not bullets say so positively -- the double negative ("Return no module...")
# states neither the bound nor the one-module floor.
BOUNDED_BULLET = "- Return a module you have not bounded."
NO_MODULE_BULLET = "- Return with no module: a codebase with no source file is `blocked`, `environment`."
# WR-agents-analysis-2, the left-over contradiction: the sentence in the
# retrospective's Inputs that says what replaces each `blocked` case, since
# RESEARCH_NO_SHELL alone would map an id-only input to `blocked`.
RETRO_INPUTS_NEVER_BLOCKED = (
    "The facts are not a required input: a missing fact goes under `Inconclusive:`, and an earlier "
    "retrospective named only by an id is skipped and named under `Inconclusive:` — this method never "
    "returns `blocked`."
)
# WR-agents-analysis-C1-1: the count command counts files, in the codebase --
# never the project, and never a line total.
FILE_COUNT_COMMAND = "`git -C <codebase path> ls-files | wc -l`"

# The Stops column of the plan's 3.4, in each method's own words (f8). The
# retrospective's row is empty: it never stops blocked.
STOP_SENTENCES: dict[str, tuple[str, ...]] = {
    "ingest-broad": ("`blocked`, `environment`: no codebase path or no source file",),
    "ingest-deepen": ("`blocked`, `environment`: no codebase path or no source file",),
    "ingest-synthesis": ("`blocked`, `environment`: no codebase path or no source file",),
    "port-analysis": ("`blocked`, `environment`: no codebase path or no source file",),
    "disposition": ("`blocked`, `environment`: no codebase path or no source file",),
    # WR-skills-tools-F1-1: research and market-intel word the stop so a
    # typed run (no result schema, no earlier report, no input path and no
    # collected inputs given) does not read itself blocked; discovery and
    # risk-sweep keep the older wording until their owner rewords them.
    "research": ("`blocked`, `environment`: no topic, no input named, and no collected inputs",),
    "market-intel": ("`blocked`, `environment`: no topic, no input named, and no collected inputs",),
    "discovery": ("`blocked`, `environment`: no topic or no input path",),
    "risk-sweep": ("`blocked`, `environment`: no topic or no input path",),
    "retrospective": (),
}
RESEARCH_NO_SHELL = (
    "You have no shell and resolve no id: an input named only by an id, with no path, "
    "means `blocked`, kind `environment`."
)
LOCAL_SHELL = (
    "Reach a local server (`localhost`, `127.0.0.1`) with `curl` through Bash, never with "
    "`WebFetch`: it refuses a host without a dot and turns `http://127.0.0.1` into HTTPS."
)
LOCAL_NONE = (
    "A source on `localhost`, a host without a dot or a loopback address is out of your "
    "reach (`WebFetch` refuses it and you have no shell): name it under `Inconclusive:`."
)
CITATION_FORM = (
    "`<path>:<line>` or `<path>:<first>-<last>` in one pair of backticks, the path "
    "relative to the codebase root exactly as `git ls-files -z` gives it, never in git's "
    "quoted form"
)
# C3's common sentences, in the same words in all five analyzer methods.
READ_ONLY_SENTENCE = "The shell is for read-only commands."
ANALYSIS_DIR = ".factory/analysis/"
# C5's not-a-query line, in the same words in all five researcher methods.
C5_NOT_QUERY = "Query project code, a secret or file content in a query."
RESEARCH_DIR = ".factory/research/"
CLOSE_ONE = "Fill in the result schema you were given."
CLOSE_TWO = (
    "If you were given none, end your reply with the same facts under the headings "
    "STATUS, SUMMARY and ARTIFACTS."
)
ONE_METHOD_SENTENCE = "You have one method: dispatched with no method line, it is `spike`."

# The data fields of 3.4 and the summary labels of each method (f8). The
# spike method is the table's exception: its whole result is the finding.
DATA_FIELDS: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "ingest-broad": (("modules",), ("Covered: <n> of <m> files", "Low confidence:")),
    "ingest-deepen": (("resolutions",), ("Covered: <n> of <m> files", "Low confidence:")),
    "ingest-synthesis": ((), ("Covered: <n> of <m> files", "Low confidence:")),
    "port-analysis": ((), ("Covered: <n> of <m> files", "Low confidence:")),
    "disposition": ((), ("Covered: <n> of <m> files", "Low confidence:")),
    "research": (("superseded",), ("Sources: <n>", "Tools: <name> <count>, ...", "Inconclusive:")),
    "market-intel": (("superseded",), ("Sources: <n>", "Tools: <name> <count>, ...", "Inconclusive:")),
    "discovery": (("superseded",), ("Sources: <n>", "Tools: <name> <count>, ...", "Inconclusive:")),
    "risk-sweep": (("superseded",), ("Sources: <n>", "Tools: <name> <count>, ...", "Inconclusive:")),
    "retrospective": (("superseded",), ("Sources: <n>", "Tools: <name> <count>, ...", "Inconclusive:")),
}

PASS_WORD = {
    "ingest-broad": "broad",
    "ingest-deepen": "deepen",
    "ingest-synthesis": "synthesis",
    "port-analysis": "port",
    "disposition": "disposition",
}

KINDS = {
    "research": ("domain", "technical"),
    "market-intel": ("market", "competitive"),
    "discovery": ("competitive", "feedback", "opportunity"),
    "risk-sweep": ("domain",),
    "retrospective": ("retrospective",),
}


def _load_af():
    spec = importlib.util.spec_from_file_location("test_agent_files_a3", Path(__file__).with_name("test_agent_files.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


AF = _load_af()

#: The checker (its one design reader), the module's own handle under T/lint
#: (CI-F2, RP 6.1): the spec's step-methods table is read through it.
_ck_spec = importlib.util.spec_from_file_location(
    "vsdd_check_a3", Path(__file__).resolve().parents[2] / "tools" / "check.py"
)
_check = importlib.util.module_from_spec(_ck_spec)
assert _ck_spec.loader is not None
_ck_spec.loader.exec_module(_check)

METHOD_HEADINGS = AF.METHOD_HEADINGS

# The frame's Method sentences, read from their home in agents/architect.md:
# frame_problems holds each agent file to them, and the architect to itself.
_ARCHITECT_METHOD = AF.section(
    (PLUGIN / "agents" / "architect.md").read_text(encoding="utf-8"), "## Method"
)
FRAME_SENTENCES = (
    "Your task's first line names your method and its file: read that file first and follow it.",
    "A method not in this list, or a missing file, means blocked.",
    "Dispatched without that line, read `${CLAUDE_PLUGIN_ROOT}/methods/<name>.md`.",
)

SHARED_MARKERS = ("<!-- >>> stamped:shared -->", "<!-- <<< stamped:shared -->")

FENCING_RE = re.compile(r"```json\s*\n(.*?)```", re.DOTALL)


def _frontmatter_keys(text: str) -> list[str]:
    keys = []
    inside = False
    for line in text.splitlines():
        if line.strip() == "---":
            if inside:
                break
            inside = True
            continue
        if inside and ":" in line:
            keys.append(line.split(":", 1)[0].strip())
    return keys


def frame_problems(agents: dict) -> list[str]:
    """f1 and f2: the frame of each of the three agent files."""
    problems: list[str] = []
    for name in AGENTS:
        text = agents.get(name)
        if text is None:
            problems.append(f"agents/{name}.md is missing")
            continue
        keys = _frontmatter_keys(text)
        wanted = _FRAME_KEYS + (["isolation"] if name == "spike-runner" else [])
        if keys != wanted:
            problems.append(f"agents/{name}.md: frontmatter keys {keys} are not {wanted}")
        tools_line = next((ln for ln in text.splitlines() if ln.startswith("tools:")), "")
        if not tools_line.startswith('tools: "'):
            problems.append(f"agents/{name}.md: the whole tools value must be written in double quotes")
        parsed = AF._frontmatter_tools(text)
        expected = set(AF.tools_expected(AF.AGENT_TOOL_SETS[name]))
        if set(parsed) != expected:
            problems.append(f"agents/{name}.md: tools {sorted(parsed)} do not write out its sets {sorted(expected)}")
        if name == "spike-runner" and "Agent" in parsed:
            problems.append("agents/spike-runner.md: lists Agent, and a spike cannot start a spike")
        method = AF.section(text, "## Method")
        for sentence in FRAME_SENTENCES:
            if sentence not in _ARCHITECT_METHOD:
                problems.append(f"agents/architect.md: ## Method lacks the frame sentence {sentence!r}")
            if sentence not in method:
                problems.append(f"agents/{name}.md: ## Method lacks the frame sentence {sentence!r}")
        if name == "spike-runner" and ONE_METHOD_SENTENCE not in method:
            problems.append(f"agents/spike-runner.md: ## Method lacks the one-method sentence ({ONE_METHOD_SENTENCE})")
        inputs = AF.section(text, "## Inputs").rstrip()
        if not inputs.endswith(AF.BLOCKED_SENTENCE):
            problems.append(f"agents/{name}.md: ## Inputs must end with the blocked sentence (frame item 4)")
        result = AF.section(text, "## Result")
        for sentence in (CLOSE_ONE, CLOSE_TWO):
            if sentence not in result:
                problems.append(f"agents/{name}.md: ## Result lacks the closing sentence {sentence!r}")
        rules = AF.section(text, "## Rules")
        bullets = [ln for ln in rules.splitlines() if ln.startswith("- ")]
        if len(bullets) > 8:
            problems.append(f"agents/{name}.md carries {len(bullets)} Rules bullets, at most eight")
        unstamped = text.split(SHARED_MARKERS[0])[0].rstrip("\n") if SHARED_MARKERS[0] in text else text
        body = unstamped.split("---\n", 2)[-1]
        if len(body.splitlines()) > 60:
            problems.append(f"agents/{name}.md: over the plan's 60-line body budget ({len(body.splitlines())} lines)")
        if name == "spike-runner":
            problems.extend(_spike_stamp_problems(text))
        if name == "researcher" and LOCAL_NONE not in text:
            problems.append(f"agents/researcher.md: lacks the local-server sentence ({LOCAL_NONE})")
    return problems


def _spike_stamp_problems(text: str) -> list[str]:
    """f2: the runner's stamped block drops the dispatch bullet."""
    problems = []
    if "isolation: worktree" not in text:
        problems.append("agents/spike-runner.md: frontmatter must set isolation: worktree")
    stamped = text.split("## Ground rules", 1)[-1]
    if "dispatch `vsdd-factory:spike-runner`" in stamped:
        problems.append(
            "agents/spike-runner.md: the stamped block keeps the dispatch bullet, "
            "which a spike cannot follow"
        )
    return problems


def method_problems(methods: dict) -> list[str]:
    """f3, f4, f5, f8 over the eleven method files."""
    problems: list[str] = []
    for name in METHODS:
        text = methods.get(name)
        if text is None:
            problems.append(f"methods/{name}.md is missing")
            continue
        for heading in METHOD_HEADINGS:
            needle = f"# {name}" if heading == "# " else heading
            if needle not in text:
                problems.append(f"methods/{name}.md: missing the heading '{heading}'")
        if len(text.splitlines()) > 120:
            problems.append(f"methods/{name}.md is over the 120-line budget")
        inputs = AF.section(text, "## Inputs").rstrip()
        if not inputs.endswith(AF.BLOCKED_SENTENCE):
            problems.append(f"methods/{name}.md: ## Inputs must end with the blocked sentence")
        if name in ANALYZER_METHODS or name == "spike":
            if AF.ID_PATH_SENTENCE not in text:
                problems.append(f"methods/{name}.md: lacks M1's id-to-path sentence ({AF.ID_PATH_SENTENCE})")
        if name in RESEARCH_METHODS:
            if RESEARCH_NO_SHELL not in AF.section(text, "## Inputs"):
                problems.append(f"methods/{name}.md: ## Inputs lacks RESEARCH_NO_SHELL")
            for sentence in (AF.ID_PATH_SENTENCE, AF.GLOB_SENTENCE):
                if sentence in text:
                    problems.append(f"methods/{name}.md: carries an id sentence, but its owner is of the none form")
            for span in re.findall(r"`([^`]+)`", text):
                if re.match(r"(?:vsdd|gate)\b", span):
                    problems.append(f"methods/{name}.md: names the command {span!r}, and the researcher has no shell")
            kinds = ", ".join(KINDS[name])
            if KINDS[name] and not any(f"`{k}`" in text for k in KINDS[name]):
                problems.append(f"methods/{name}.md: names none of its kinds ({kinds})")
            if "32,000" not in text:
                problems.append(f"methods/{name}.md: does not name the 32,000-byte cap")
            if "templates/research-report.md" not in text:
                problems.append(f"methods/{name}.md: does not name the research-report skeleton")
            if name in SEARCH_METHODS:
                for sentence in (
                    "Prefer the Perplexity, Context7 and Tavily tools",
                    "with a server missing use `WebSearch` and `WebFetch`",
                    "No source found is `done`, with `Sources: 0`",
                ):
                    if sentence not in text:
                        problems.append(f"methods/{name}.md: lacks the C5 sentence {sentence!r}")
            if name in RESEARCH_METHODS and C5_NOT_QUERY not in text:
                problems.append(f"methods/{name}.md: lacks the C5 not-a-query line ({C5_NOT_QUERY})")
            if name in RESEARCH_METHODS and RESEARCH_DIR not in text:
                problems.append(f"methods/{name}.md: does not name the research directory ({RESEARCH_DIR})")
        if name in ANALYZER_METHODS:
            if f"`pass: {PASS_WORD[name]}`" not in text:
                problems.append(f"methods/{name}.md: does not name its pass `{PASS_WORD[name]}`")
            if "24,000" not in text or "40 files" not in text:
                problems.append(f"methods/{name}.md: does not name the caps (24,000 bytes a file, 40 files a scope)")
            if "templates/analysis.md" not in text:
                problems.append(f"methods/{name}.md: does not name the analysis skeleton")
            if AF.PLUGIN_DIR_PHRASE not in text:
                problems.append(f"methods/{name}.md: does not name the plugin directory ({AF.PLUGIN_DIR_PHRASE})")
            if ANALYSIS_DIR not in text:
                problems.append(f"methods/{name}.md: does not name the analysis directory ({ANALYSIS_DIR}<scope>/)")
            if "`title`" not in text:
                problems.append(f"methods/{name}.md: does not name the frontmatter key `title`")
            if READ_ONLY_SENTENCE not in text:
                problems.append(f"methods/{name}.md: lacks the read-only sentence ({READ_ONLY_SENTENCE})")
        if name == "ingest-broad":
            donot = AF.section(text, "## Do not")
            for bullet in (BOUNDED_BULLET, NO_MODULE_BULLET):
                if bullet not in donot:
                    problems.append(f"methods/ingest-broad.md: ## Do not lacks the bullet ({bullet})")
            if "git -C <project dir>" in text:
                problems.append(
                    "methods/ingest-broad.md: counts in the project, not the codebase (git -C <project dir>)"
                )
            if FILE_COUNT_COMMAND not in text:
                problems.append(f"methods/ingest-broad.md: ## Steps lacks the file count ({FILE_COUNT_COMMAND})")
            if "xargs" in text:
                problems.append("methods/ingest-broad.md: counts lines (xargs), not files")
        if name == "retrospective" and RETRO_INPUTS_NEVER_BLOCKED not in AF.section(text, "## Inputs"):
            problems.append(
                f"methods/retrospective.md: ## Inputs lacks the never-blocked sentence ({RETRO_INPUTS_NEVER_BLOCKED})"
            )
        if name in DATA_FIELDS:
            fields, labels = DATA_FIELDS[name]
            result = AF.section(text, "## Result")
            for field in fields:
                if f"`{field}`" not in result:
                    problems.append(f"methods/{name}.md: ## Result does not name `{field}` in backticks")
            for label in labels:
                if label not in result:
                    problems.append(f"methods/{name}.md: ## Result lacks the summary label {label!r}")
            if ON_STOP not in result:
                problems.append(f"methods/{name}.md: ## Result lacks ON_STOP ({ON_STOP})")
            if AF.M4_STOP_SENTENCE not in result:
                problems.append(f"methods/{name}.md: ## Result lacks the stop sentence")
            for stop in STOP_SENTENCES.get(name, ()):
                if stop not in result:
                    problems.append(f"methods/{name}.md: ## Result lacks the 3.4 stop ({stop})")
            if name == "retrospective" and NEVER_BLOCKED not in result:
                problems.append(f"methods/retrospective.md: ## Result lacks the never-blocked sentence ({NEVER_BLOCKED})")
        if name == "ingest-deepen" and " ".join(CITATION_FORM.split()) not in " ".join(text.split()):
            problems.append(f"methods/ingest-deepen.md: lacks the citation form ({CITATION_FORM})")
        if name == "spike":
            problems.extend(_spike_method_problems(text))
    return problems


# The workflows whose step-methods rows give each of this unit's methods, as
# a literal of rewrite/spec/tables/step-methods.toml (WR-agents-analysis-
# C1-2): read through AF._spec_dir() by the comparison test only, so the
# module collects with no spec on the tree (CI-F2).
STEP_WORKFLOWS: dict[str, tuple[str, ...]] = {
    "ingest-broad": ("ingest",),
    "ingest-deepen": ("ingest",),
    "ingest-synthesis": ("ingest",),
    "port-analysis": ("ingest",),
    "disposition": ("ingest",),
    "research": (),
    "market-intel": ("discover",),
    "discovery": ("discover", "maintain"),
    "risk-sweep": ("maintain",),
    "retrospective": ("release",),
    "spike": ("spike",),
}
# Every workflow the table's rows name.
STEP_WORKFLOW_NAMES: tuple[str, ...] = (
    "story", "wave", "spec", "feature", "plan", "verify", "release", "ingest", "discover", "maintain", "multi", "spike",
)


def owner_problems(methods: dict) -> list[str]:
    """WR-8: each method's ## When names the workflows whose step-methods
    rows give it, and no workflow whose rows give it nothing. Held to the
    spec's table by the comparison test, from a literal (WR-agents-analysis-
    C1-2): the module collects with no spec on the tree (CI-F2)."""
    problems: list[str] = []
    for name in METHODS:
        text = methods.get(name)
        if text is None:
            continue
        when = AF.section(text, "## When")
        mine = STEP_WORKFLOWS.get(name, ())
        for workflow in sorted(mine):
            if f"`{workflow}`" not in when:
                problems.append(f"methods/{name}.md: ## When does not name its owning workflow `{workflow}`")
        if not mine:
            # A method no step names yet (AA-1, D9) claims its workflow in
            # its own words; the check bites once an owner exists.
            continue
        for workflow in sorted(set(STEP_WORKFLOW_NAMES) - set(mine)):
            if re.search(rf"`{workflow}`", when):
                problems.append(
                    f"methods/{name}.md: ## When names `{workflow}`, whose step-methods rows give it nothing"
                )
    return problems


def _spike_method_problems(text: str) -> list[str]:
    """f4: the examples, the Result's fields, verdicts, caps and stop."""
    problems: list[str] = []
    result = AF.section(text, "## Result")
    for field in ("ledger_id", "question", "verdict", "answer", "method", "evidence", "confidence", "cached"):
        if f"`{field}`" not in result:
            problems.append(f"methods/spike.md: ## Result does not name `{field}` in backticks")
    for verdict in ("confirmed", "refuted", "answered", "inconclusive", "refused"):
        if f"`{verdict}`" not in result:
            problems.append(f"methods/spike.md: ## Result does not name the verdict `{verdict}`")
    for cap in ("1,200", "800", "10 evidence lines", "0 to 1", "400"):
        if cap not in result:
            problems.append(f"methods/spike.md: ## Result does not name the schema's cap ({cap})")
    if AF.SPIKE_STOP_SENTENCE not in result:
        problems.append("methods/spike.md: ## Result lacks AF.SPIKE_STOP_SENTENCE")
    steps = AF.section(text, "## Steps")
    for word in ("cached", "refused", "busy", "--increment", "spike close"):
        if word not in steps:
            problems.append(f"methods/spike.md: ## Steps does not name {word}")
    if "instead of steps 3 and 4" not in steps:
        problems.append("methods/spike.md: ## Steps does not mark the named spike as replacing steps 3 and 4")
    if "as in step 4" in steps:
        problems.append(
            "methods/spike.md: ## Steps routes a named spike's close through step 4's record command, "
            "which refuses a plain record on an open named spike (named_needs_close)"
        )
    if steps.count("three times") < 2:
        problems.append("methods/spike.md: ## Steps holds the three-times busy bound to fewer than both commands")
    if steps.count("with the Write tool") < 2:
        problems.append("methods/spike.md: ## Steps does not write both files with the Write tool")
    finish = AF.section(text, "## Finish")
    if "`closed`" not in finish:
        problems.append("methods/spike.md: ## Finish does not name `closed` for a close")
    if "`verdict` `refused` and the reason in `answer`" not in AF.section(text, "## Inputs"):
        problems.append("methods/spike.md: ## Inputs does not map a blocked stop to a refused finding")
    if LOCAL_SHELL not in text:
        problems.append("methods/spike.md: lacks the local-server sentence (LOCAL_SHELL)")
    if "/tmp/vsdd-spike-question-" not in text or "/tmp/vsdd-spike-finding-" not in text:
        problems.append("methods/spike.md: does not name the two /tmp file names")
    examples = FENCING_RE.findall(text)
    if len(examples) != 2:
        problems.append(f"methods/spike.md: expected a fenced example of a question file and of a finding, has {len(examples)}")
        return problems
    from vsdd.schema import validate

    request = json.loads(examples[0])
    finding = json.loads(examples[1])
    for schema_name, value in (("spike-request", request), ("spike-finding", finding)):
        schema = json.loads((PLUGIN / "schemas" / f"{schema_name}.schema.json").read_text())
        faults = validate(value, schema)
        for fault in faults:
            problems.append(f"methods/spike.md: the {schema_name} example fails its schema: {fault}")
    return problems


def prelude_problems(prelude: str) -> list[str]:
    """f6: every command and option of runSpike()'s prompt is in M/spike.md."""
    problems: list[str] = []
    at = prelude.find("async function runSpike")
    if at < 0:
        return ["methods/spike.md: runSpike() was not found in workflow-lib/prelude.js, so the tie cannot be read"]
    body = prelude[at : prelude.find("\nasync function step", at)]
    spike_text = (PLUGIN / "methods" / "spike.md").read_text(encoding="utf-8")
    for option in ("--run", "--step", "--ref", "--json"):
        if not re.search(rf"open [^\n]*{option}", body):
            return [f"workflow-lib/prelude.js: runSpike()'s opening no longer passes {option}"]
        if option not in spike_text:
            problems.append(f"methods/spike.md: does not name the opening's option {option}")
    if "--json-file" not in body:
        return ["workflow-lib/prelude.js: runSpike()'s record command no longer carries --json-file"]
    for fragment in ("record --id", "--json-file"):
        if fragment not in spike_text:
            problems.append(f"methods/spike.md: does not name the record command's {fragment}")
    return problems


def _read_all(plugin: Path) -> tuple[dict, dict, list[str]]:
    agents, methods, problems = {}, {}, []
    for name in AGENTS:
        path = plugin / "agents" / f"{name}.md"
        if path.is_file():
            agents[name] = path.read_text(encoding="utf-8")
        else:
            problems.append(f"agents/{name}.md is missing")
    for name in METHODS:
        path = plugin / "methods" / f"{name}.md"
        if path.is_file():
            methods[name] = path.read_text(encoding="utf-8")
        else:
            problems.append(f"methods/{name}.md is missing")
    return agents, methods, problems


def problems() -> list[str]:
    """Every check of this unit over the shipped files; f9 asserts it empty."""
    agents, methods, found = _read_all(PLUGIN)
    return found + frame_problems(agents) + method_problems(methods) + owner_problems(methods)


class TestAgentFiles(unittest.TestCase):
    def setUp(self):
        self.agents, self.methods = {}, {}
        for name in AGENTS:
            self.agents[name] = (PLUGIN / "agents" / f"{name}.md").read_text(encoding="utf-8")
        for name in METHODS:
            self.methods[name] = (PLUGIN / "methods" / f"{name}.md").read_text(encoding="utf-8")

    def test_frame(self):
        """f1."""
        self.assertEqual(frame_problems(self.agents), [])

    def test_spike_runner(self):
        """f2."""
        spike = self.agents["spike-runner"]
        self.assertIn("isolation: worktree", spike)
        self.assertNotIn("Agent", AF._frontmatter_tools(spike))
        self.assertIn(ONE_METHOD_SENTENCE, AF.section(spike, "## Method"))

    def test_researcher_has_no_shell(self):
        """f3."""
        self.assertNotIn("Bash", AF._frontmatter_tools(self.agents["researcher"]))
        self.assertEqual([], [p for p in method_problems(self.methods) if "RESEARCH_NO_SHELL" in p])
        broken = dict(self.methods)
        broken["research"] = broken["research"].replace(RESEARCH_NO_SHELL, "")
        self.assertTrue(
            any("RESEARCH_NO_SHELL" in p and "research" in p for p in method_problems(broken)),
            "dropping RESEARCH_NO_SHELL must fail f3's own check",
        )

    def test_spike_schemas(self):
        """f4."""
        self.assertEqual(_spike_method_problems(self.methods["spike"]), [])

    def test_registry_ties(self):
        """f5: paths, caps, kinds and passes against the two policy rows --
        each method's directory, frontmatter keys and kind enum derived from
        its row, not restated here."""
        row = tomllib.loads((PLUGIN / "py" / "vsdd" / "policy" / "artifacts.toml").read_text(encoding="utf-8"))
        analysis, report = row["analysis"], row["research-report"]
        self.assertEqual(analysis["max_bytes"], 24000)
        self.assertEqual(analysis["max_files"], 40)
        self.assertEqual(analysis["template"], "analysis.md")
        self.assertEqual(report["max_bytes"], 32000)
        self.assertEqual(report["template"], "research-report.md")
        self.assertTrue((PLUGIN / "templates" / "analysis.md").is_file())
        self.assertTrue((PLUGIN / "templates" / "research-report.md").is_file())
        analysis_dir = analysis["glob"].rsplit("/", 1)[0]
        research_dir = report["glob"].rsplit("/", 1)[0]
        analysis_keys = tuple(analysis["frontmatter"])
        report_keys = tuple(key for key in report["frontmatter"] if key != "kind")
        kinds_enum = tuple(report["frontmatter"]["kind"])
        for name in ANALYZER_METHODS:
            text = self.methods[name]
            self.assertIn(analysis_dir, text, f"{name}: not the row's directory {analysis_dir}")
            for key in analysis_keys:
                self.assertIn(f"`{key}`", text, f"{name}: not the row's key `{key}`")
        for name in RESEARCH_METHODS:
            text = self.methods[name]
            self.assertIn(research_dir, text, f"{name}: not the row's directory {research_dir}")
            for key in report_keys:
                self.assertIn(f"`{key}`", text, f"{name}: not the row's key `{key}`")
            for value in KINDS[name]:
                self.assertIn(value, kinds_enum, f"{name}: kind `{value}` is not in the row's enum")
        self.assertEqual(
            [],
            [p for p in method_problems(self.methods) if "cap" in p or "skeleton" in p or "directory" in p],
        )

    def test_when_names_its_owner(self):
        """WR-8: the When of each method names the workflows that own it."""
        self.assertEqual(owner_problems(self.methods), [])
        broken = dict(self.methods)
        broken["market-intel"] = broken["market-intel"].replace(
            "and the same workflow's `research and synthesis (assess)` step",
            "and the `assess` stage of `maintain`",
        )
        faults = owner_problems(broken)
        self.assertTrue(
            any("`maintain`" in p and "market-intel" in p for p in faults),
            f"writing maintain back must fail the owner check: {faults}",
        )

    def test_owner_table_matches_spec(self):
        """WR-agents-analysis-C1-2: the literal step-workflow tables are the
        spec's step-methods table (the one read of rewrite/spec, CI-F2)."""
        table = tomllib.loads(
            _check.design_path("tables/step-methods.toml").read_text(encoding="utf-8")
        )
        owners: dict[str, set[str]] = {}
        names: set[str] = set()
        for row in table.get("step", []):
            names.add(row["workflow"])
            for method in row.get("methods", []):
                owners.setdefault(method, set()).add(row["workflow"])
        self.assertEqual(sorted(STEP_WORKFLOW_NAMES), sorted(names))
        for name in METHODS:
            self.assertEqual(
                sorted(STEP_WORKFLOWS.get(name, ())),
                sorted(owners.get(name, set())),
                f"methods/{name}.md: the literal step-workflow row is not the spec table's",
            )

    def test_prelude_tie(self):
        """f6."""
        self.assertEqual(prelude_problems((NEXT / "workflow-lib" / "prelude.js").read_text(encoding="utf-8")), [])

    def test_local_and_sources(self):
        """f7."""
        self.assertIn(LOCAL_SHELL, self.methods["spike"])
        self.assertIn(LOCAL_NONE, self.agents["researcher"])
        zero_source = "No source found is `done`, with `Sources: 0`"
        self.assertEqual([], [p for p in method_problems(self.methods) if "C5 sentence" in p])
        broken = dict(self.methods)
        broken["market-intel"] = broken["market-intel"].replace(zero_source, "")
        self.assertTrue(
            any("C5 sentence" in p for p in method_problems(broken)),
            "dropping the zero-source sentence must fail f7's own check",
        )

    def test_data_fields(self):
        """f8."""
        self.assertEqual([], [p for p in method_problems(self.methods) if "Result" in p])

    def test_checks_are_loud(self):
        """f9: a good text passes; a missing file or heading is named, never skipped."""
        self.assertEqual(frame_problems(self.agents), [])
        self.assertEqual(method_problems(self.methods), [])
        self.assertEqual(problems(), [])
        _, methods, found = _read_all(PLUGIN)
        del methods["research"]
        found_problems = found + method_problems(methods)
        self.assertTrue(any("methods/research.md is missing" in p for p in found_problems), found_problems)
        broken = dict(self.methods)
        broken["disposition"] = broken["disposition"].replace("## Result", "## Outcome")
        found_problems = method_problems(broken)
        self.assertTrue(
            any("## Result" in p and "disposition" in p for p in found_problems), found_problems
        )


if __name__ == "__main__":
    unittest.main()
