"""Package A2b lint: the story-writer, the grown architect and their fourteen methods.

Holds the files this unit ships -- agents ``story-writer`` (new) and
``architect`` (grown by additions, plan D1) and the fourteen method files of
plan ``rewrite/plans/widen/wave-2/agents-architect.md`` section 3.3:

- L1 ``TestStoryWriterFrame``: the agent file's keys, tier values,
  description, sections, methods, the builders' closing line (D3), no
  ``vsdd`` subcommand in either agent file (D2), and tools that write out the
  frame's sets and fit the wall row;
- L2 ``TestArchitectGrowsAndKeeps``: the fifteen method names, each base
  sentence of D1 kept byte for byte;
- L3 ``TestFrame``: ``frame.method_file_problems`` empty for
  the fourteen, a missing heading named (plan 5.1 row 4);
- L4 ``TestCommonTexts``: the planner text P1 to P6 as
  ``test_agents_product_files.PLANNER_TEXT`` holds them (the one home,
  ``RA`` SC), word for word, and this unit's own PS, PE, PL and FLAG;
- L5 ``TestFinishNamesItsClosing``: ``gate spec --only <part>``,
  ``gate plan --story <id>`` and ``vsdd feature route`` in their
  ``## Finish``; the background re-run sentence in none (plan L5);
- L6 ``TestResultNamesEveryField``: the fields and lines of 3.3 in
  backticks in ``## Result``, each ``required`` of a shipped schema, and
  ``criticality`` in ``architecture.md``;
- L7 ``TestNamedSubcommandsAreRegistered``: ``frame.subcommand_problems``
  empty over the sixteen files;
- L8 ``TestCitedFilesAreTheirKinds``: every file pattern a method names is
  its kind by ``vsdd.state.artifacts.kind_of``, every kind but the raw
  ``asset`` has its skeleton, and the fixed names sit where the registry
  says;
- L9 ``TestFlagRoom``: FLAG and no ``Feature flags`` heading in the three
  flag-duty methods, 120 lines pass and 121 fail there, 150 and 151 for the
  rest;
- L10 ``TestSharedMethods``: ``intake.md`` and ``score-ideas.md`` exist,
  pass the frame, are listed by ``architect.md`` and hold the words of the
  plan's N3 (``RA`` WG2-agents-9);
- L11 ``TestStoryMethods``: every method ``story.md`` names for
  ``tests_method`` and ``impl_method`` is in the owning agent's listed
  methods.

The shared sentences are read from ``PLANNER_TEXT`` and the frame by path
and are retyped nowhere; the fixed places are derived from the registry
(``policy/artifacts.toml``), never typed here (the unit's launch note, line
2). ``reviewers`` and the follow-on units are not this file's business.
"""

from __future__ import annotations

import importlib.util
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"

AGENTS = ("architect", "story-writer")
ARCH_METHODS = (
    "architecture", "decision-record", "verification-properties", "feasibility",
    "clone-assessment", "port-assessment", "verification-assessment", "data-model",
    "conventions", "delta-analysis", "multi-repo-synthesis", "diagram",
)
SW_METHODS = ("decompose", "story")
METHODS = ARCH_METHODS + SW_METHODS
#: The methods that write artifacts: P2, P3, P5, PL, the architecture
#: directory as a required input, ``resolutions`` in the result (plan 3.3).
WRITERS = (
    "architecture", "decision-record", "verification-properties",
    "clone-assessment", "port-assessment", "verification-assessment", "data-model",
    "conventions", "multi-repo-synthesis",
)
#: The methods whose ``## Finish`` carries the closing-command sentences.
CLOSED = WRITERS + ("delta-analysis", "story")
#: Of them, those whose Finish carries P3_CLOSE (plan 3.3): delta-analysis's
#: closing is `vsdd feature route`, no gate, so its Finish words the
#: discipline without the shared sentence -- agents-support's whole-disk
#: rerun rule reports a Finish that says 'closing command' over no
#: backticked `gate <name>` span.
P3CLOSE = WRITERS + ("story",)
#: The methods given the architecture directory as a required input.
AD_METHODS = WRITERS
#: The methods that carry the flag duty of 1.3 (within 120 lines): plan L9.
FLAG_METHODS = ("architecture", "decompose", "story")
#: The labelled ``summary`` lines of the role (plan 3.1).
LABELS: dict[str, tuple[str, ...]] = {
    "architecture": ("Decisions:", "Requests:"),
    "decision-record": ("Decisions:",),
    "verification-properties": ("Properties:",),
    "feasibility": (),
    "clone-assessment": (),
    "port-assessment": (),
    "verification-assessment": (),
    "data-model": ("Requests:",),
    "conventions": (),
    "delta-analysis": (),
    "multi-repo-synthesis": ("Requests:",),
    "diagram": (),
    "decompose": (),
    "story": ("Oversized:", "Untraced:"),
}
#: The data schemas of plan L6/X1: each shipped schema's ``required`` names
#: must sit in the method's ``## Result`` in backticks.
DATA_SCHEMAS: dict[str, tuple[str, ...]] = {
    "delta-analysis": ("delta-data",),
    "decompose": ("outline-data",),
    "story": ("story-draft-data",),
}
for _name in WRITERS + ("decompose", "story"):
    #: Extend, never replace (WR-agents-architect-C1-1): decompose keeps
    #: ``outline-data`` and story keeps ``story-draft-data`` beside it.
    DATA_SCHEMAS[_name] = DATA_SCHEMAS.get(_name, ()) + ("fix-data",)
#: The citation table of plan 3.3, a typed view: (method, the cited pattern,
#: the kind id). Places come from the registry, never from here.
CITATIONS: tuple[tuple[str, str, str], ...] = (
    ("architecture", "overview.md", "architecture-overview"),
    ("architecture", "SS-<NN>.md", "subsystem"),
    ("architecture", "modules.toml", "module-map"),
    ("architecture", "dependencies.toml", "dependencies"),
    ("architecture", "toolchain.toml", "toolchain"),
    ("decision-record", "decisions/ADR-<NNN>.md", "adr"),
    ("verification-properties", "properties/VP-<NNN>.md", "verification-property"),
    ("clone-assessment", "assessments/service-clones.md", "assessment"),
    ("clone-assessment", "assessments/clone-<service>.md", "assessment"),
    ("port-assessment", "assessments/port-<name>.md", "assessment"),
    ("verification-assessment", "assessments/verification.md", "assessment"),
    ("data-model", "assessments/data-model.md", "assessment"),
    ("conventions", "conventions.md", "project-conventions"),
    ("conventions", "review-rules.md", "review-rules"),
    ("multi-repo-synthesis", "overview.md", "architecture-overview"),
    ("diagram", "assets/<name>.mmd", "asset"),
    ("decompose", "epic.md", "epic"),
)
#: This unit's own shared sentences (plan 3.1; the P texts are PLANNER_TEXT's).
PS = "Your shell runs one `vsdd` call at a time, as the whole command: no `cd`, pipe or redirect."
PE = ("A `vsdd` call that exits 2, or prints `ok: false` with an `error`, could not run: "
      "`blocked`, kind `environment`, with its output. It is never a pass.")
PL = ("Reach a refused write another way: a file the lock or its lifecycle freezes means "
      "`blocked`, kind `other`, with the hook's reason.")
FLAG = ("Name, propose or record a feature flag: this method does not carry that duty yet; "
        "a task that asks for it means `blocked`, kind `other`.")
#: The closing commands of plan L5, by method.
CLOSINGS: dict[str, str] = {
    "delta-analysis": "`vsdd feature route`",
    "story": "`gate plan --story <id>`",
}
for _name in WRITERS:
    CLOSINGS[_name] = "`gate spec --only <part>`"
#: The delta route instruction (plan 3.4, WR-agents-architect-1): the Finish
#: instructs the agent to add the delta file to the task's own
#: ``vsdd feature route`` command; it does not describe the command. The
#: wording avoids 'closing command', which the agents-support rerun rule
#: ties to a backticked ``gate <name>`` span.
DELTA_ROUTE_INSTRUCTION = ("The task's last command is `vsdd feature route`: add "
                           "`--delta-file <that file>`, the file of step 3, before `--wait`, "
                           "and run the rest exactly as written.")
#: The module map's criticality rule, worded as the spec page words it
#: (rewrite/spec/artifacts/module-map.md; the architect's half of
#: WB-agents-product-2, its D8).
CRITICALITY_RULE = ("the highest of the criticalities of the capabilities the module serves "
                    "in `prd.md`'s `## Criticality` section")
#: The story identifier's condition (WR-agents-architect-C1-2), worded as
#: the spec words it: the outline's mintage holds only in a `plan` run --
#: the method also serves the fast route, where there is no outline and
#: the story-writer mints by the rule of the step below.
STORY_ID_CONDITIONS: tuple[str, ...] = (
    "the outline gives every story its identifier, so the parallel write steps mint none",
    "on a fast route each story the route lists gets a new identifier by the rule below",
)
#: The D1 snapshot: every sentence of ``agents/architect.md`` before this
#: unit grew it, held byte for byte in the live file (WR-agents-architect-3).
#: Additions stand only at the growth points: the rules list, the Inputs,
#: the method list, and the Method and Result paragraphs; the additions
#: themselves are ``GROWN_SENTENCES``.
DESCRIPTION = ("Designs the architecture, records decisions, verification properties, "
               "assessments and data models, and arbitrates between a builder and a reviewer. "
               "Use for architecture work and arbitration.")
BASE_SENTENCES: tuple[str, ...] = (
    "You are the architect of a vsdd-factory project. You design the shape the builders "
    "work in and record the decisions behind it.",
    "As arbiter you are the neutral third: you read the finding, the clause and the code, "
    "and you rule.",
    "You write architecture files only (enforced).",
    "An experiment is a spike, not a shell command (enforced).",
    "When arbitrating you write nothing.",
    "Your summary names each decision a builder cannot verify from the contracts.",
    "A method name; the product spec paths; for arbitration, the open findings and the "
    "builder's dispute notes.",
    "A required input that is missing means `blocked`, not a substitute.",
    "Your task's first line names your method and its file: read that file first and follow it.",
    "A method not in this list, or a missing file, means blocked.",
    "Dispatched without that line, read `${CLAUDE_PLUGIN_ROOT}/methods/<name>.md`.",
    "`rulings` when arbitrating: one entry per finding key, with its ruling and a reason "
    "that cites the clause and the lines.",
    "Fill in the result schema you were given.",
    "If you were given none, end your reply with the same facts under the headings STATUS, "
    "SUMMARY and ARTIFACTS.",
)
GROWN_SENTENCES: tuple[str, ...] = (
    "- Your shell runs single `vsdd` calls only (enforced).",
    "- You cannot read holdout scenarios, and you start no agent but the spike runner (enforced).",
    "- A decision record that was accepted is never edited: a change is a new record that "
    "supersedes it.",
    "- You choose no route and no verdict: the tool derives the route from your delta data.",
    "For a method that writes, the architecture directory; for delta analysis, the change "
    "request path; for a fix, the findings inline.",
    "If your task ends with a command to finish with, run it exactly as written and put its "
    "final JSON in `gates` unchanged.",
    "For every other method, the fields its `## Result` names.",
)


def architect_growth_problems(architect: str) -> list:
    """L2 as one predicate: the frontmatter description, every base sentence
    of D1 and every growth sentence, in the live file."""
    problems = []
    if DESCRIPTION not in architect:
        problems.append("agents/architect.md: the description is reworded")
    for sentence in BASE_SENTENCES + GROWN_SENTENCES:
        if sentence not in architect:
            problems.append(
                f"agents/architect.md: a sentence is gone or reworded: {sentence[:48]!r}")
    return problems


def _load(name: str, relative: str):
    spec = importlib.util.spec_from_file_location(name, NEXT / relative)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


AF = _load("af_agents_architect", "tests/lint/test_agent_files.py")
PT_MOD = _load("pt_agents_architect", "tests/lint/test_agents_product_files.py")
PT = PT_MOD.PLANNER_TEXT

sys.path.insert(0, str(PLUGIN / "py"))


def _read(path: str) -> str:
    return (PLUGIN / path).read_text(encoding="utf-8")


def _texts() -> dict:
    return {name: _read(f"methods/{name}.md") for name in METHODS}


def _agent_texts() -> dict:
    return {name: _read(f"agents/{name}.md") for name in AGENTS}


def _norm(text: str) -> str:
    return " ".join(text.split())


def _required(schema_name: str) -> list:
    import json

    schema = json.loads((PLUGIN / "schemas" / f"{schema_name}.schema.json").read_text(encoding="utf-8"))
    return schema.get("required", [])


def _registry() -> dict:
    import tomllib

    return tomllib.loads(
        (PLUGIN / "py" / "vsdd" / "policy" / "artifacts.toml").read_text(encoding="utf-8")
    )


def sample(pattern: str) -> str:
    """One concrete file name for a cited pattern: the registry's mint widths
    and free names stand in, so no place and no width is typed here."""
    return (pattern
            .replace("<NNN>", "001")
            .replace("<NN>", "01")
            .replace("<N>", "1")
            .replace("<slug>", "sample")
            .replace("<service>", "ledger")
            .replace("<name>", "topology"))


def _alts(glob: str) -> list:
    """The alternative globs of one registry cell: split on the comma outside
    a parenthesised alternation (the ``asset`` row's extension list)."""
    return [alt.strip() for alt in re.findall(r"[^,()]+(?:\([^)]*\))?", glob)]


def registry_directory(kind: str) -> str:
    """The registry glob's directory below the stage segment (``decisions``
    for ``adr``), empty when the kind sits at the stage root."""
    alt = _alts(str(_registry()[kind]["glob"]))[0]
    return "/".join(alt.split("/")[3:-1])


def rel_for(kind: str, cited_sampled: str) -> str:
    """The project-relative path of a cited pattern: the directory comes from
    the kind's own registry glob, the file name from the cited text."""
    row = _registry()[kind]
    glob = _alts(str(row["glob"]))[0]
    directory, last = glob.rsplit("/", 1)
    directory = directory.replace("*", "architecture")
    return sample(f"{directory}/{cited_sampled.rsplit('/', 1)[-1]}")


def citation_problems(methods: dict) -> list:
    """L8 as one predicate: every cited pattern of the typed table sits at
    its kind's registry place, a directory the pattern carries is the
    registry glob's own below the stage (WR-agents-architect-4), its sampled
    form's id meets the row's id form, and every kind but the raw ``asset``
    has its skeleton on disk."""
    from vsdd.state.artifacts import kind_of

    registry = _registry()
    problems = []
    templates_cited: set[str] = set()
    for name in METHODS:
        templates_cited |= set(re.findall(r"`templates/([A-Za-z0-9._-]+)`", methods[name]))
    for method, cited, kind in CITATIONS:
        text = methods[method]
        if cited not in text:
            problems.append(f"methods/{method}.md does not cite `{cited}`")
            continue
        if "/" in cited:
            cited_dir = cited.rsplit("/", 1)[0]
            below = registry_directory(kind)
            if cited_dir != below:
                problems.append(
                    f"methods/{method}.md places `{cited}` outside {kind}'s registry "
                    f"directory (the registry puts it under {below or 'the stage root'})")
        rel = rel_for(kind, cited)
        got = kind_of(rel)
        if got != kind:
            problems.append(f"methods/{method}.md: `{cited}` is not the place of {kind} (got {got})")
            continue
        id_cell = registry[kind].get("id")
        if id_cell and "<" in cited.rsplit("/", 1)[-1]:
            stem = rel.rsplit("/", 1)[-1].rsplit(".", 1)[0]
            if not re.fullmatch(id_cell, stem):
                problems.append(f"methods/{method}.md: `{cited}` samples {stem}, outside {kind}'s id form")
        if kind != "asset":
            template = registry[kind].get("template")
            if not template:
                problems.append(f"{kind} has no skeleton to cite")
            elif not (PLUGIN / "templates" / template).is_file():
                problems.append(f"methods/{method}.md: {kind}'s skeleton templates/{template} is no file")
    for template in templates_cited:
        if template not in {row.get("template") for row in registry.values() if isinstance(row, dict)}:
            problems.append(f"a method cites templates/{template}: no registry template cell")
        elif not (PLUGIN / "templates" / template).is_file():
            problems.append(f"a method cites templates/{template}: no file")
    return problems


#: The fixed-place sentence a method may state: the cited name may carry a
#: directory below the stage and a slug pattern (WR-agents-architect-4).
SPAN_PLACE = re.compile(r"`([A-Za-z0-9._<>/-]+)` under the ([a-z-]+) directory")
#: The methods whose step states its place in prose: the six assessment and
#: asset steps each state ``<cited> under the architecture directory``.
STATED_BASES: tuple[tuple[str, str], ...] = (
    ("clone-assessment", "assessments/service-clones.md"),
    ("clone-assessment", "assessments/clone-<service>.md"),
    ("port-assessment", "assessments/port-<name>.md"),
    ("verification-assessment", "assessments/verification.md"),
    ("data-model", "assessments/data-model.md"),
    ("diagram", "assets/<name>.mmd"),
)


#: The kind of each cited fixed place, from the typed CITATIONS table
#: (WR-agents-architect-4). Every cited name maps to one kind; the check
#: below demands that kind at the stated place, so a wrong stage, a wrong
#: directory or a wrong pattern is named even where some *other* kind holds
#: the path -- ``kind_of`` answers ``"_unknown"``, never ``None``, under
#: ``.factory/specs``, and an ``is None`` judge there measures nothing.
KIND_BY_CITED: dict[str, str] = {}
for _method_name, _cited_name, _cited_kind in CITATIONS:
    _held = KIND_BY_CITED.setdefault(_cited_name, _cited_kind)
    if _held != _cited_kind:
        raise AssertionError(f"cite {_cited_name} names two kinds: {_held}, {_cited_kind}")
del _method_name, _cited_name, _cited_kind, _held


def fixed_place_problems(methods: dict) -> list:
    """The launch note's fixed-place half, widened (WR-agents-architect-4):
    every ``<file>` under the <stage> directory` a method states is judged
    by ``kind_of`` against the kind the CITATIONS table gives the cited
    name -- so a wrong stage, a wrong directory or a wrong pattern is
    named, and a stated place no kind holds at all is named too -- and the
    six assessment and asset steps state their base."""
    from vsdd.state.artifacts import kind_of

    problems = []
    for name in METHODS:
        for match in SPAN_PLACE.finditer(methods[name]):
            cited, stage = match.groups()
            rel = f".factory/specs/{stage}/{sample(cited)}"
            got = kind_of(rel)
            want = KIND_BY_CITED.get(cited)
            if want is not None:
                if got != want:
                    problems.append(
                        f"methods/{name}.md places `{cited}` under the {stage} directory: "
                        f"{want} does not hold that place (kind_of says {got!r})")
            elif got in (None, "_unknown"):
                problems.append(
                    f"methods/{name}.md places `{cited}` under the {stage} directory: "
                    "no registry kind holds that place")
    for name, cited in STATED_BASES:
        if f"`{cited}` under the architecture directory" not in methods[name]:
            problems.append(
                f"methods/{name}.md does not state `{cited}` under the architecture directory")
    return problems


#: The P entries and their sections, per set (plan 3.1 and 3.3).
def planner_problems(methods: dict, agents: dict | None = None) -> list:
    problems = []
    for name in METHODS:
        where = f"methods/{name}.md"
        text = methods[name]
        inputs = _norm(AF.section(text, "## Inputs"))
        steps = _norm(AF.section(text, "## Steps"))
        finish = _norm(AF.section(text, "## Finish"))
        result = _norm(AF.section(text, "## Result"))
        donot = _norm(AF.section(text, "## Do not"))
        # P1, in ## Inputs; the shell sentences ride between its halves.
        for key in ("P1a", "P1b"):
            if _norm(PT[key]) not in inputs:
                problems.append(f"{where}: ## Inputs lacks {key}")
        # PS and PE, every method.
        for sentence in (PS, PE):
            if _norm(sentence) not in inputs:
                problems.append(f"{where}: ## Inputs lacks the shell sentence {sentence[:20]!r}")
        # P2, in ## Steps of the methods that start a new file.
        if name in WRITERS + ("decompose", "story"):
            for key in ("P2a", "P2b"):
                if _norm(PT[key]) not in steps:
                    problems.append(f"{where}: ## Steps lacks {key}")
        # P3 where the Finish checks what was written; P3_CLOSE where a
        # closing command exists; P3_END in every Finish that carries either.
        if name in WRITERS + ("story",):
            if _norm(PT["P3"]) not in finish:
                problems.append(f"{where}: ## Finish lacks P3")
        if name in P3CLOSE:
            if _norm(PT["P3_CLOSE"]) not in finish:
                problems.append(f"{where}: ## Finish lacks P3_CLOSE")
        if name in WRITERS + ("delta-analysis", "story") and _norm(PT["P3_END"]) not in finish:
            problems.append(f"{where}: ## Finish lacks P3_END")
        # P5, in ## Steps of the writers.
        if name in WRITERS + ("decompose", "story"):
            if _norm(PT["P5"]) not in steps:
                problems.append(f"{where}: ## Steps lacks P5")
        # P4: the head of its set, the data sentences, the summary sentence.
        head = "P4a" if name in CLOSED else "P4_NOCLOSE"
        for key in ((head,) if head == "P4_NOCLOSE" else ("P4a",)):
            if _norm(PT[key]) not in result:
                problems.append(f"{where}: ## Result lacks {key}")
        for key in ("P4_DATA_OPEN", "P4_DATA_CLOSE", "P4_SUMMARY"):
            if _norm(PT[key]) not in result:
                problems.append(f"{where}: ## Result lacks {key}")
        # The method's own fields ride P4's colon, not a new sentence
        # (WR-agents-architect-8, part 7).
        if _norm(PT["P4_DATA_OPEN"]) + ":" not in result:
            problems.append(f"{where}: ## Result joins the fields without P4's colon")
        # The architecture directory once, not doubled (part 1).
        if inputs.count("the architecture directory") > 1:
            problems.append(f"{where}: ## Inputs states the architecture directory twice")
        # The architecture directory as a required input of a writer.
        if name in AD_METHODS and "the architecture directory" not in inputs:
            problems.append(f"{where}: ## Inputs lacks the architecture directory")
        # PL for the methods that write artifacts, FLAG for the flag-duty three.
        if name in WRITERS + ("decompose", "story", "diagram") and _norm(PL) not in donot:
            problems.append(f"{where}: ## Do not lacks the lock sentence")
        if name in FLAG_METHODS and _norm(FLAG) not in donot:
            problems.append(f"{where}: ## Do not lacks the flag sentence")
        # The labelled lines of 3.3.
        for label in LABELS[name]:
            if label not in result:
                problems.append(f"{where}: ## Result lacks the {label} line")
        # The story identifier's condition (WR-agents-architect-C1-2): the
        # no-minting sentence holds only in a `plan` run; the fast route
        # mints by the rule below.
        if name == "story":
            for fragment in STORY_ID_CONDITIONS:
                if _norm(fragment) not in steps:
                    problems.append(f"{where}: ## Steps lacks the identifier condition: {fragment}")
    return problems


def closing_problems(methods: dict) -> list:
    """L5 as one predicate: the closing command of each closing method, the
    delta route instruction (WR-agents-architect-1), and the background
    re-run sentence in none."""
    problems = []
    for name, command in CLOSINGS.items():
        finish = _norm(AF.section(methods[name], "## Finish"))
        if command not in finish:
            problems.append(f"methods/{name}.md: ## Finish lacks the closing command {command}")
    delta = _norm(AF.section(methods["delta-analysis"], "## Finish"))
    if _norm(DELTA_ROUTE_INSTRUCTION) not in delta:
        problems.append(
            "methods/delta-analysis.md: ## Finish lacks the instruction to add "
            "`--delta-file <that file>` to the task's `vsdd feature route` command")
    for name in METHODS:
        finish = AF.section(methods[name], "## Finish")
        if AF.FINISH_BACKGROUND_SENTENCE in finish:
            problems.append(f"methods/{name}.md: ## Finish carries the re-run sentence, "
                            "but no closing of this unit is a job command")
    return problems


def result_field_problems(methods: dict) -> list:
    """L6 as one predicate: every shipped schema's required names in
    backticks in the method's ``## Result``, ``criticality`` in the
    architecture method, and the module map's criticality rule worded as the
    spec page words it (WR-agents-architect-11)."""
    problems = []
    for name, schema_names in DATA_SCHEMAS.items():
        result = AF.section(methods[name], "## Result")
        for schema_name in schema_names:
            for field in _required(schema_name):
                if f"`{field}`" not in result:
                    problems.append(f"methods/{name}.md: ## Result does not name `{field}` in backticks")
    steps = _norm(AF.section(methods["architecture"], "## Steps"))
    if "`criticality`" not in steps:
        problems.append("methods/architecture.md: ## Steps does not carry `criticality` of the module map")
    if _norm(CRITICALITY_RULE) not in steps:
        problems.append(
            "methods/architecture.md: ## Steps does not state the module map's "
            f"criticality rule: {CRITICALITY_RULE}")
    return problems


def subcommand_span_problems(agent_texts: dict) -> list:
    """D2 as one predicate: an agent file names no ``vsdd`` subcommand."""
    problems = []
    for name, text in agent_texts.items():
        for span in re.findall(r"`([^`]+)`", text):
            if re.match(r"(?:vsdd|gate)\s+[a-z]", span) and not span.startswith("vsdd-factory:"):
                problems.append(f"agents/{name}.md names the span `{span}`: an agent file names no subcommand (D2)")
    return problems


def line_budget_problems(methods: dict) -> list:
    """L9's bounds as one predicate: 120 lines for the flag-duty three,
    150 for the rest."""
    problems = []
    for name, text in methods.items():
        bound = 120 if name in FLAG_METHODS else 150
        if len(text.splitlines()) > bound:
            problems.append(f"methods/{name}.md is over its {bound}-line budget")
    return problems


def flag_room_problems(methods: dict) -> list:
    """L9 as one predicate: the flag sentence in ``## Do not`` and no
    ``## Feature flags`` heading for the flag-duty three (the loudness tests
    pass broken texts through this, WR-agents-architect-7)."""
    problems = []
    for name in FLAG_METHODS:
        text = methods[name]
        if _norm(FLAG) not in _norm(AF.section(text, "## Do not")):
            problems.append(f"methods/{name}.md: ## Do not lacks the flag sentence")
        if "## Feature flags" in text:
            problems.append(f"methods/{name}.md carries a ## Feature flags heading")
    return problems


class TestFrame(unittest.TestCase):
    """L3: the frame's own checks over the shipped set, empty, and loud when
    a file is broken."""

    def test_frame(self):
        agents, methods = AF._all_files()
        self.assertEqual(AF.agent_file_problems(agents, methods), [])
        self.assertEqual(AF.method_file_problems(methods), [])

    def test_this_units_methods_alone(self):
        problems = [p for p in AF.method_file_problems(_texts()) if any(
            name in p for name in METHODS)]
        self.assertEqual(problems, [])

    def test_word_and_subcommand_problems(self):
        paths = {f"agents/{k}.md": v for k, v in _agent_texts().items()}
        paths.update({f"methods/{k}.md": v for k, v in _texts().items()})
        self.assertEqual(AF.word_problems(paths), [])
        self.assertEqual(AF.subcommand_problems(paths), [])

    def test_a_dropped_heading_is_named(self):
        """Loudness (plan 5.1 row 4): a missing `## Do not` is a named
        problem naming the file, never a skip."""
        broken = _texts()
        broken["conventions"] = broken["conventions"].replace("## Do not\n", "## Gone\n", 1)
        problems = AF.method_file_problems(broken)
        self.assertTrue(any("conventions" in p and "## Do not" in p for p in problems), problems)


class TestStoryWriterFrame(unittest.TestCase):
    """L1: keys, tier values, description, sections, methods, the closing
    line; no subcommand; the tools write out the sets and fit the wall row."""

    def test_frontmatter(self):
        text = _read("agents/story-writer.md")
        self.assertIn("name: story-writer", text)
        self.assertIn("model: fable", text)
        self.assertIn("effort: xhigh", text)
        self.assertIn("color: blue", text)
        self.assertIn("omitClaudeMd: true", text)
        self.assertIn(PT_MOD.CLOSING_LINE.split(":")[0], text)

    def test_description(self):
        text = _read("agents/story-writer.md")
        self.assertIn(
            "Splits specs into epics and stories with traced acceptance criteria and "
            "dependencies. Use for planning an approved specification and for writing or "
            "fixing a story.", text)

    def test_sections_and_methods(self):
        text = _read("agents/story-writer.md")
        for heading in ("## Rules", "## Inputs", "## Method", "## Result"):
            self.assertIn(heading, text, heading)
        self.assertEqual(AF.listed_methods(text), ["decompose", "story"])

    def test_the_builders_closing_line(self):
        text = _read("agents/story-writer.md")
        self.assertIn(PT_MOD.CLOSING_LINE, AF.section(text, "## Method"))

    def test_the_closing_line_is_the_second_physical_line(self):
        """The builders' closing line is the second physical line of
        ``## Method`` in both agent files (D3; WR-agents-architect-8,
        part 6): the sentence before it is one line, not wrapped."""
        for name in AGENTS:
            lines = AF.section(_read(f"agents/{name}.md"), "## Method").strip().splitlines()
            self.assertTrue(len(lines) >= 2, name)
            self.assertEqual(lines[1].strip(), PT_MOD.CLOSING_LINE, name)

    def test_no_subcommand_in_either_agent_file(self):
        problems = subcommand_span_problems(_agent_texts())
        self.assertEqual(problems, [])
        # Loudness: a subcommand named in a rule is named.
        broken = _agent_texts()
        broken["story-writer"] = broken["story-writer"].replace(
            "- Every criterion names one contract in its heading.",
            "- The waves come from `vsdd plan schedule`.")
        problems = subcommand_span_problems(broken)
        self.assertTrue(any("plan schedule" in p for p in problems), problems)

    def test_tools_fit_the_sets_and_the_wall_row(self):
        import tomllib

        for name in AGENTS:
            text = _read(f"agents/{name}.md")
            sets = AF.AGENT_TOOL_SETS[name]
            self.assertEqual(set(AF._frontmatter_tools(text)), AF._tools_expected(sets), name)
        walls = tomllib.loads(
            (PLUGIN / "py" / "vsdd" / "policy" / "walls.toml").read_text(encoding="utf-8"))
        row = walls["vsdd-factory:story-writer"]
        self.assertTrue(row.get("tool_only"))
        self.assertIn("stories", row.get("write", []))

    def test_a_web_tool_addition_is_named(self):
        """Loudness (the break of L1): a tools line that carries WebSearch
        does not write out the sets."""
        broken = _read("agents/story-writer.md").replace(
            "tools: \"Read, Grep, Glob, Write, Edit, Bash, Agent, StructuredOutput\"",
            "tools: \"Read, Grep, Glob, Write, Edit, Bash, Agent, StructuredOutput, WebSearch\"")
        parsed = AF._frontmatter_tools(broken)
        self.assertNotEqual(set(parsed), AF._tools_expected(AF.AGENT_TOOL_SETS["story-writer"]))


class TestArchitectGrowsAndKeeps(unittest.TestCase):
    """L2: the fifteen names, and every sentence the file carried before."""

    FIFTEEN = ["architecture", "decision-record", "verification-properties", "feasibility",
               "clone-assessment", "port-assessment", "verification-assessment", "conventions",
               "delta-analysis", "data-model", "multi-repo-synthesis", "diagram", "arbitrate",
               "intake", "score-ideas"]

    def test_the_fifteen_names(self):
        text = _read("agents/architect.md")
        self.assertEqual(AF.listed_methods(text), self.FIFTEEN)

    def test_base_sentences_stand(self):
        """Every sentence of the base file is in the live file byte for
        byte, and the growth points' additions stand (D1)."""
        self.assertEqual(architect_growth_problems(_read("agents/architect.md")), [])

    def test_a_reworded_opening_is_named(self):
        """Loudness (the break of L2): a reworded opening sentence is named
        by the D1 predicate."""
        text = _read("agents/architect.md").replace("and you rule.", "and you decide.")
        self.assertNotIn("and you rule.", text)
        problems = architect_growth_problems(text)
        self.assertTrue(any("gone or reworded" in p for p in problems), problems)

    def test_a_dropped_method_name_is_named(self):
        """Loudness (the break of L2): a name dropped from the list is named."""
        text = _read("agents/architect.md").replace(", `diagram`", "")
        self.assertNotEqual(AF.listed_methods(text), self.FIFTEEN)


class TestCommonTexts(unittest.TestCase):
    """L4: P1 to P6 as PLANNER_TEXT holds them, and PS, PE, PL, FLAG."""

    def test_common_texts(self):
        self.assertEqual(planner_problems(_texts()), [])

    def test_an_exists_cut_is_named(self):
        """Loudness (the break of L4): one changed word of the shared P2b is
        a named problem, as in the one home's own tests."""
        methods = _texts()
        self.assertIn("`exists` must be `false`", methods["architecture"])
        methods["architecture"] = methods["architecture"].replace(
            "`exists` must be `false`", "the answer reads as empty")
        problems = planner_problems(methods)
        self.assertTrue(any("architecture" in p and "P2b" in p for p in problems), problems)

    def test_the_unconditional_minting_sentence_is_named(self):
        """Loudness (WR-agents-architect-C1-2): the unconditional 'so the
        step mints none' back in `story.md` is named -- the outline's
        mintage holds only in a `plan` run."""
        methods = _texts()
        self.assertIn(STORY_ID_CONDITIONS[0], methods["story"])
        methods["story"] = methods["story"].replace(
            "the outline gives every story its identifier, "
            "so the parallel write steps mint none",
            "the outline gives every story its identifier, so the step mints none")
        problems = planner_problems(methods)
        self.assertTrue(
            any("story" in p and "identifier condition" in p for p in problems), problems)


class TestFinishNamesItsClosing(unittest.TestCase):
    """L5: the closing command of each, the re-run sentence in none."""

    def test_closings(self):
        self.assertEqual(closing_problems(_texts()), [])

    def test_the_gate_spec_part_is_being_checked(self):
        for name in WRITERS:
            finish = AF.section(_read(f"methods/{name}.md"), "## Finish")
            self.assertIn("`gate spec --only <part>`", finish, f"methods/{name}.md")

    def test_an_added_rerun_sentence_is_named(self):
        """Loudness (the break of L5): the re-run sentence in `story` is a
        named problem; none of this unit's closings is a job command."""
        methods = _texts()
        methods["story"] = methods["story"].replace(
            "\n## Result", f"\n- {AF.FINISH_BACKGROUND_SENTENCE}\n\n## Result", 1)
        problems = closing_problems(methods)
        self.assertTrue(any("story" in p for p in problems), problems)

    def test_the_descriptive_delta_route_finish_is_named(self):
        """Loudness (WR-agents-architect-1): the descriptive sentence about
        the `feature route` call, back in place of the instruction, is
        named."""
        methods = _texts()
        assert DELTA_ROUTE_INSTRUCTION in methods["delta-analysis"]
        methods["delta-analysis"] = methods["delta-analysis"].replace(
            DELTA_ROUTE_INSTRUCTION,
            "The task's last command is `vsdd feature route`, with `--run <run id>` "
            "and `--delta-file <that file>`.")
        problems = closing_problems(methods)
        self.assertTrue(
            any("delta-analysis" in p and "instruction" in p for p in problems), problems)


class TestResultNamesEveryField(unittest.TestCase):
    """L6: the fields and lines of 3.3, and the shipped schemas' required."""

    def test_fields_and_lines(self):
        self.assertEqual(result_field_problems(_texts()), [])

    def test_the_shipped_schemas_are_non_vacuous(self):
        for name, schema_names in DATA_SCHEMAS.items():
            for schema_name in schema_names:
                self.assertTrue(_required(schema_name), schema_name)

    def test_a_dropped_field_is_named(self):
        """Loudness (the break of L6): a dropped `cross_repo` is named, a
        dropped `resolutions` of the story method (WR-agents-architect-8,
        part 3), a dropped `units` of the story draft and a dropped `epics`
        of the outline (WR-agents-architect-C1-1: fix-data extends, never
        replaces, the schemas' own entries)."""
        methods = _texts()
        self.assertIn("`cross_repo`", methods["delta-analysis"])
        methods["delta-analysis"] = methods["delta-analysis"].replace("`cross_repo`, ", "")
        problems = result_field_problems(methods)
        self.assertTrue(any("cross_repo" in p for p in problems), problems)
        methods["story"] = methods["story"].replace("; `resolutions` when fixing", "")
        problems = result_field_problems(methods)
        self.assertTrue(any("story" in p and "resolutions" in p for p in problems), problems)
        methods = _texts()
        self.assertIn("`units`", methods["story"])
        methods["story"] = methods["story"].replace("`units`, ", "", 1)
        problems = result_field_problems(methods)
        self.assertTrue(any("story" in p and "units" in p for p in problems), problems)
        methods = _texts()
        self.assertIn("`epics`", methods["decompose"])
        methods["decompose"] = methods["decompose"].replace("`epics`, ", "", 1)
        problems = result_field_problems(methods)
        self.assertTrue(any("decompose" in p and "epics" in p for p in problems), problems)

    def test_the_criticality_rule_is_held(self):
        """Loudness (WR-agents-architect-11): the module map's criticality
        rule, worded as the spec page words it, stands in the architecture
        method; 'highest' changed to 'lowest' is named."""
        methods = _texts()
        self.assertEqual(result_field_problems(methods), [])
        methods["architecture"] = methods["architecture"].replace(
            "the highest of the criticalities", "the lowest of the criticalities")
        problems = result_field_problems(methods)
        self.assertTrue(any("criticality rule" in p for p in problems), problems)


class TestNamedSubcommandsAreRegistered(unittest.TestCase):
    """L7: every vsdd span of the sixteen files is a registered command."""

    def test_registered(self):
        paths = {f"agents/{k}.md": v for k, v in _agent_texts().items()}
        paths.update({f"methods/{k}.md": v for k, v in _texts().items()})
        self.assertEqual(AF.subcommand_problems(paths), [])

    def test_an_unknown_subcommand_is_named(self):
        """Loudness (the break of L7; a break names no real command, wave
        rule 7): `vsdd nosuch` is named."""
        methods = _texts()
        methods["diagram"] = methods["diagram"].replace("## Result", "## Result", 1) + \
            "\n\nSee `vsdd nosuch` for the rendering.\n"
        problems = AF.subcommand_problems({f"methods/{k}.md": v for k, v in methods.items()})
        self.assertTrue(any("nosuch" in p for p in problems), problems)


class TestCitedFilesAreTheirKinds(unittest.TestCase):
    """L8: each cited file pattern is its kind; skeletons exist; the fixed
    places are the registry's."""

    def test_citations(self):
        self.assertEqual(citation_problems(_texts()), [])

    def test_fixed_places(self):
        self.assertEqual(fixed_place_problems(_texts()), [])

    def test_an_off_registry_citation_is_named(self):
        """Loudness (the break of L8): `decisions/ADR-1.md` is not the
        registry's id form, and the checker names it."""
        methods = _texts()
        self.assertIn("`decisions/ADR-<NNN>.md`", methods["decision-record"])
        methods["decision-record"] = methods["decision-record"].replace(
            "`decisions/ADR-<NNN>.md`", "`decisions/ADR-1.md`")
        problems = citation_problems(methods)
        self.assertTrue(problems, "the break passed vacuously")
        self.assertTrue(any("decision-record" in p for p in problems), problems)

    def test_a_moved_registry_directory_is_named(self):
        """Loudness (WR-agents-architect-4, break 1): the registry's adr glob
        moved to `adrs/` while the method cites `decisions/`: the cited
        directory is compared with the registry's own, and named."""
        methods = _texts()

        def moved_registry(original=_registry):
            registry = original()
            registry["adr"]["glob"] = ".factory/specs/architecture/adrs/ADR-<NNN>.md"
            return registry

        with mock.patch(f"{__name__}._registry", moved_registry):
            problems = citation_problems(methods)
        self.assertTrue(any("registry directory" in p for p in problems), problems)

    def test_a_place_under_the_wrong_directory_is_named(self):
        """Loudness (WR-agents-architect-4, break 2): a stated base of
        'the project directory' is named; the registry holds no such
        place."""
        methods = _texts()
        methods["clone-assessment"] = methods["clone-assessment"].replace(
            "`assessments/service-clones.md` under the architecture directory",
            "`assessments/service-clones.md` under the project directory")
        problems = fixed_place_problems(methods)
        self.assertTrue(any("clone-assessment" in p for p in problems), problems)

    def test_a_place_under_the_wrong_stage_is_named(self):
        """Loudness (WR-agents-architect-4, break 3): `overview.md` stated
        under the product directory is named -- kind_of holds
        architecture-overview only at the architecture stage, so the
        kind-equality judge names it where an `is None` judge would not."""
        methods = _texts()
        self.assertIn("`overview.md` under the architecture directory", methods["architecture"])
        methods["architecture"] = methods["architecture"].replace(
            "`overview.md` under the architecture directory",
            "`overview.md` under the product directory")
        problems = fixed_place_problems(methods)
        self.assertTrue(
            any("architecture.md" in p and "product" in p for p in problems), problems)


class TestFlagRoom(unittest.TestCase):
    """L9: FLAG and no Feature flags heading in the three; the bounds."""

    def test_flag_sentence_and_no_heading(self):
        """L9's guard through the shared predicate (WR-agents-architect-7,
        part 2): FLAG in `## Do not` and no `## Feature flags` heading, for
        the flag-duty three -- the same predicate the loudness tests judge."""
        self.assertEqual(flag_room_problems(_texts()), [])

    def test_a_dropped_flag_sentence_is_named(self):
        """Loudness (WR-agents-architect-7, part 2): a flag-duty method
        whose `## Do not` lost the flag sentence is named by the
        predicate."""
        methods = _texts()
        self.assertIn(FLAG, methods["story"])
        methods["story"] = methods["story"].replace(FLAG, "Flags are another day's duty.")
        problems = flag_room_problems(methods)
        self.assertTrue(
            any("story" in p and "flag sentence" in p for p in problems), problems)

    def test_the_bounds_hold_over_the_live_files(self):
        self.assertEqual(line_budget_problems(_texts()), [])

    def test_the_bound_judges_120_and_121(self):
        """Loudness (the break of L9): the predicate passes a flag-duty
        method at 120 lines and fails it at 121."""
        lines = "\n".join(f"line {n}" for n in range(120)) + "\n"
        self.assertEqual(line_budget_problems({"architecture": lines}), [])
        self.assertTrue(line_budget_problems({"architecture": lines + "one more\n"}))

    def test_the_rest_at_the_150_bound(self):
        at_bound = "\n".join(f"line {n}" for n in range(150)) + "\n"
        self.assertEqual(line_budget_problems({"delta-analysis": at_bound}), [])
        self.assertTrue(line_budget_problems({"delta-analysis": at_bound + "one more\n"}))

    def test_an_added_flag_heading_is_named(self):
        """Loudness (the break of L9): a `## Feature flags` heading in a
        flag-duty method is named by the predicate."""
        methods = _texts()
        methods["decompose"] = methods["decompose"].replace(
            "## Do not", "## Feature flags\n\nNot yet.\n\n## Do not", 1)
        problems = flag_room_problems(methods)
        self.assertTrue(any("decompose" in p and "Feature flags" in p for p in problems), problems)


def shared_method_problems(intake: str, score: str) -> list:
    """L10 as one predicate: the two shared files pass the frame, are listed
    by the architect and hold the words of N3 (RA WG2-agents-9)."""
    problems = []
    problems.extend(AF.method_file_problems({"intake": intake, "score-ideas": score}))
    listed = AF.listed_methods(_read("agents/architect.md"))
    for name in ("intake", "score-ideas"):
        if name not in listed:
            problems.append(f"agents/architect.md does not list `{name}`")
    if "for the architect, the architecture directory" not in AF.section(intake, "## Inputs"):
        problems.append("methods/intake.md: the architect's directory line is gone")
    if "architect: `feasibility` and `effort`." not in AF.section(score, "## Steps"):
        problems.append("methods/score-ideas.md: the architect's methods line is gone")
    return problems


class TestSharedMethods(unittest.TestCase):
    """L10: `intake.md` and `score-ideas.md`, written for every owner."""

    def test_intake_and_score_ideas(self):
        self.assertEqual(
            shared_method_problems(_read("methods/intake.md"), _read("methods/score-ideas.md")),
            [])

    def test_a_dropped_architect_line_is_named(self):
        """Loudness (the break of L10): deleting the architect's line from
        `intake.md` is named by the predicate."""
        intake = _read("methods/intake.md").replace(
            "for the architect, the architecture directory", "for the architect, the brief")
        problems = shared_method_problems(intake, _read("methods/score-ideas.md"))
        self.assertTrue(any("intake" in p for p in problems), problems)


class TestStoryMethods(unittest.TestCase):
    """L11: the methods `story.md` names are the agents' own listed methods."""

    LINE = re.compile(
        r"(test-writer|implementer|verifier|devops|technical-writer)([^;.]*)[.;]")

    def _stage_methods(self, text: str) -> dict:
        named: dict[str, list] = {}
        steps = AF.section(text, "## Steps")
        for agent, cluster in self.LINE.findall(steps):
            named[agent] = re.findall(r"`([a-z0-9-]+)`", cluster)
        return named

    def story_method_problems(self, story_text: str) -> list:
        """L11 as one predicate: every method the steps name is listed by
        its stage agent's file."""
        problems = []
        named = self._stage_methods(story_text)
        if not named:
            return ["methods/story.md names no stage methods"]
        for agent, names in named.items():
            listed = AF.listed_methods(_read(f"agents/{agent}.md"))
            for name in names:
                if name not in listed:
                    problems.append(f"{agent}: {name} is not a listed method")
        return problems

    def test_each_named_method_is_listed_by_its_agent(self):
        self.assertEqual(self.story_method_problems(_read("methods/story.md")), [])

    def test_an_off_list_method_is_named(self):
        """Loudness (the break of L11): `fuzzing` under the implementer,
        read from a broken story.md, is named by the predicate -- it is the
        verifier's method."""
        text = _read("methods/story.md")
        self.assertIn("`ui-implementation`", text)
        implementer = AF.listed_methods(_read("agents/implementer.md"))
        self.assertNotIn("fuzzing", implementer)
        broken = text.replace("`ui-implementation`", "`fuzzing`")
        problems = self.story_method_problems(broken)
        self.assertTrue(any("implementer" in p and "fuzzing" in p for p in problems), problems)


if __name__ == "__main__":
    unittest.main()
