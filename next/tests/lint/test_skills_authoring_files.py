"""Package K2 lint: the four skill files of the `skills-authoring` unit
(plan ``rewrite/plans/widen/wave-3/skills-authoring.md`` sections 2, 7; frame
`wave-3/ORDER.md` section 10).

l1 holds the frame (frontmatter, arguments, blocks, the failure section, the
roster's person modes); l2 holds every `sh` line's grammar, registration,
grant to ``[main]`` and quoting, and every backticked `vsdd` span of the
prose; l3 holds the lens and type tables to the support constants and each
method cell to the agent's file and method list; l4 bars the dead words, the
hook block strings and the person-only forms; l5 holds the quoted sentences
of plan sections 3.2 to 3.5 and each `prompt` block word for word; l6 ties
every filled line to a corpus entry ``skills-authoring-<n>`` with caller
``""``; l7 holds the dispatched methods' on-demand sentences. The loudness
test applies each break in a scratch plugin tree -- a dropped sentence of
3.2 to 3.5, a dropped prompt line and a dropped block line among them, one
break per line, so a test of a skill's line fails when the line is dropped
from the file. The loudness rule is one generated loop: every non-blank
line of each shipped file dropped in turn, and every backticked span of
every table cell dropped in turn, and some check of l1 to l7 must name each.

l7 reads no prose (widen-skills-authoring-r4-C1-2, by the orchestrating
session's ruling): the on-demand sentence is data. For every method the two
tables dispatch the unit holds ONE ROW in ``ON_DEMAND_ROWS`` -- ordered
``(input head, carrier)`` entries, a carrier one of a closed set of kinds
with typed arguments, each kind with one typed rule -- and ONE renderer
writes the sentence from the row: the skill's opening, then one clause an
entry in the entry's order, one fixed separator, one full stop. l7's first
check is equality: the sentence in the method file IS the rendering of its
row, byte for byte. A method needs no sentence exactly when every entry of
its row is carried by the prompt block as the skill fills it, the row says
so. And each Rules section's approval clause names exactly the block
lines the full-registry gate answers ``ask`` for
(widen-skills-authoring-r4-C1-3). The expected failures the first two
rounds stood for defects in files this unit does not own -- the method
inputs (WR-skills-authoring-1), the subdirectory paths
(WR-skills-authoring-9) and the brief template (WR-skills-authoring-10) --
are fixed in the third round and hold unmarked.

Each check is a function of the plugin root returning ``list[str]``.
"""

from __future__ import annotations

import atexit
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import namedtuple
from dataclasses import dataclass
from pathlib import Path

from tests.hooks.test_ordinary_commands import corpus
from tests.lint import test_agent_files as AF
from tests.lint.test_roster_lint import load_roster
from tests.unit import test_skills_authoring_support as S

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"

sys.path.insert(0, str(PLUGIN / "py"))

HEADER = ("type", "agent", "method")
LENS_HEADER = ("lens", "agent", "method", "scope with no path", "items")
CONFORM_HEADER = ("path", "agent", "method")

#: Words no file of the unit holds (l4). Case-sensitive, as the plans give them.
#: `vsdd decide` stands in the list but for the one settle sentence the rules
#: hold (R5 of the plan's 1.4: outside the settle sentence): ``word_problems``
#: takes that held sentence, ``S.DECIDE``, out of each body before the scan,
#: so the person's line `vsdd decide <id> <choice>` is named once and any
#: other mention -- a skill running the decision itself -- is refused. l2 in
#: turn holds every backticked `vsdd` span of the prose to the dispatcher's
#: table.
FORBIDDEN = (
    "${CLAUDE_PLUGIN_",
    "Workflow",
    "survey",
    "--run",
    "gate ",
    "--replace",
    "--body",
    "vsdd decide",
)

#: The on-demand opening of the prompt block of each dispatching skill.
OPENINGS = {"author": "On an on-demand task", "review": "On an on-demand review"}


def _front(
    name: str, problems: list[str], plugin: Path = PLUGIN
) -> tuple[dict, str] | None:
    path = plugin / "skills" / name / "SKILL.md"
    if not path.is_file():
        problems.append(f"skills/{name}/SKILL.md: absent")
        return None
    text = path.read_text(encoding="utf-8")
    meta, body = S.frontmatter_of(text)
    if not meta:
        problems.append(f"skills/{name}/SKILL.md: the frontmatter block does not parse")
        return None
    return meta, body


# ---------------------------------------------------------------------------
# l1: the frame


def frame_problems(plugin: Path = PLUGIN) -> list[str]:
    """l1: F-a to F-c, F-f and F-g for the four files, through the unit's own
    check in the support module."""
    roster = load_roster(NEXT / "tests" / "lint" / "roster.toml")
    problems: list[str] = []
    for name in S.NAMES:
        path = plugin / "skills" / name / "SKILL.md"
        if not path.is_file():
            problems.append(f"skills/{name}/SKILL.md: absent")
            continue
        text = path.read_text(encoding="utf-8")
        problems.extend(S.frame_problems(name, text, roster))
        others = [p.name for p in (plugin / "skills" / name).iterdir() if p.name != "SKILL.md"]
        if others:
            problems.append(f"skills/{name}/SKILL.md: the folder holds other files: {sorted(others)}")
    return problems


# ---------------------------------------------------------------------------
# l2: the command lines


def _verdict(line: str, plugin: Path) -> str:
    """The gate-guard verdict for one line as the main session."""
    from vsdd.hooks import shell
    from vsdd.hooks.policy import tables
    from vsdd.rules import gate_guard

    policy = tables()
    row = policy.row("main")
    for segment in shell.parse(line, str(plugin)).segments:
        call = gate_guard.tool_call(segment)
        if call is None:
            continue
        return gate_guard.decide_tool_call(call, row, policy.walls).verdict
    return "none"


def command_problems(plugin: Path = PLUGIN) -> list[str]:
    """l2: each `sh` line, filled, is a bare registered granted call; the
    words are the constant's; quoting and escapes are F-e's; every `vsdd`
    span of the prose is registered."""
    from vsdd.hooks import caller, shell
    from vsdd.cli.dispatch import commands as registered_commands

    registered = registered_commands()
    problems: list[str] = []
    for name in S.NAMES:
        front = _front(name, problems, plugin)
        if front is None:
            continue
        body = front[1]
        block = [line for line in S.command_lines(name, body) if line.strip()]
        for line in block:
            if '"' in line:
                problems.append(f"skills/{name}/SKILL.md: the line quotes with double quotes: {line!r}")
            if not caller.is_vsdd_call(shell.parse(line, str(plugin))):
                problems.append(f"skills/{name}/SKILL.md: the line is not a bare vsdd call: {line!r}")
                continue
            key = _words_of(line, registered)
            if key not in registered:
                problems.append(f"skills/{name}/SKILL.md: the line names {key}, which is not a command")
            if _verdict(line, plugin) != "granted":
                problems.append(f"skills/{name}/SKILL.md: the line {key} is granted to no group of [main]")
            first = line[len("vsdd ") :] if line.startswith("vsdd ") else line
            if "-C" in first.split() or "--run" in first.split():
                problems.append(f"skills/{name}/SKILL.md: the line carries -C or --run: {line!r}")
            if "%" in line and name != "defer":
                problems.append(f"skills/{name}/SKILL.md: only the defer lines carry %: {line!r}")
        words = tuple(
            dict.fromkeys(_words_of(line, registered) for line in block if _words_of(line, registered))
        )
        if words != S.COMMAND_WORDS[name]:
            problems.append(f"skills/{name}/SKILL.md: the block's words {words} are not {S.COMMAND_WORDS[name]}")
        block_expected = tuple(line for line in S.BLOCK_LINES[name] if line.strip())
        if tuple(line for line in block) != block_expected:
            problems.append(
                f"skills/{name}/SKILL.md: the sh block's lines are not the unit's: "
                f"{[line for line in block]}"
            )
        for span in S.spans(body):
            span_words = _words_of(span)
            if span_words and span_words not in registered:
                problems.append(
                    f"skills/{name}/SKILL.md: names the vsdd subcommand {' '.join(span_words)!r}, "
                    "which is not a command"
                )
    return problems


def _words_of(line: str, registered: dict | None = None) -> tuple[str, ...]:
    """The command words of a line: `vsdd` then the bare lower-case words
    that form a registered command, longest first; with ``registered`` None
    the words before the first flag, quoted value or placeholder."""
    words = line.strip().split()
    if not words or words[0] != "vsdd":
        return ()
    key: list[str] = []
    for word in words[1:]:
        if word.startswith("-") or word.startswith("'") or word.startswith("<"):
            break
        if key and registered is not None and tuple([*key, word]) not in registered:
            break
        key.append(word)
    return tuple(key)


# ---------------------------------------------------------------------------
# l3: the tables


def _cells(cells: tuple[str, ...]) -> list[str]:
    spans: list[str] = []
    for cell in cells:
        spans.extend(re.findall(r"`([^`]+)`", cell))
    return spans


def _file_form_labelled(cell: str, problems: list[str], label: str) -> list[str]:
    """The methods of one Method cell, each in F-h's form: every backticked
    span of the cell is a method or its file, paired."""
    found = re.findall(r"`([a-z0-9-]+)`\s*\(`methods/([a-z0-9-]+)\.md`\)", cell)
    if len(found) * 4 != len(re.findall(r"`", cell)):
        problems.append(f"{label}: the Method cell names a method without its file: {cell!r}")
    for method, file_ in found:
        if method != file_:
            problems.append(f"{label}: methods/{file_}.md is named for the method {method!r}")
    return [method for method, _file in found]


def _file_form_cell(cell: str, problems: list[str]) -> list[str]:
    """The methods of one author Method cell, in F-h's form."""
    return _file_form_labelled(cell, problems, "skills/author/SKILL.md")


def table_problems(plugin: Path = PLUGIN) -> list[str]:
    """l3: the lens, type and conform tables equal the constants; each method
    is in F-h's form, listed by the agent's file and ``AF.AGENT_METHODS``,
    with its file on the tree; every table keeps its separator row."""
    problems: list[str] = []
    for name in S.NAMES:
        problems.extend(
            _table_shape_problems(f"skills/{name}/SKILL.md", _body_of(plugin, name, problems))
        )
    read = _spans_rows(plugin, "review", LENS_HEADER, problems, "skills/review/SKILL.md")
    for row in S.rows_of(_body_of(plugin, "review", problems), LENS_HEADER):
        _file_form_labelled(row[2], problems, "skills/review/SKILL.md")
    constant = [(lens, agent, method) for lens, agent, method in S.TABLE_REVIEW]
    if read != constant:
        problems.append(f"skills/review/SKILL.md: the lens table {read} is not the constant {constant}")
    cells_read = tuple(
        (S.folded(row[3].replace("`", " ")), S.folded(row[4].replace("`", " ")))
        for row in S.rows_of(_body_of(plugin, "review", problems), LENS_HEADER)
        if len(row) == 5
    )
    if cells_read != S.TABLE_REVIEW_CELLS:
        problems.append(
            f"skills/review/SKILL.md: the lens table's scope and items {cells_read} "
            f"are not the constant {S.TABLE_REVIEW_CELLS}"
        )
    author_body = _body_of(plugin, "author", problems)
    author_rows = S.rows_of(author_body, HEADER)
    types: list[tuple[tuple[str, ...], str, tuple[str, ...]]] = []
    for row in author_rows:
        cells = [_cells((cell,)) for cell in row]
        if len(cells) != 3:
            problems.append(f"skills/author/SKILL.md: a type row of {len(row)} cells: {row!r}")
            continue
        method_spans: list[str] = []
        method_spans.extend(_file_form_cell(row[2], problems))
        agent_spans = _cells((row[1],))
        types.append((
            tuple(cells[0]),
            agent_spans[0] if agent_spans else "",
            tuple(method_spans),
        ))
    if tuple(types) != S.AUTHOR_TYPES:
        problems.append(f"skills/author/SKILL.md: the type table {types} is not the constant {S.AUTHOR_TYPES}")
    for _types, agent, methods in S.AUTHOR_TYPES:
        _tie(plugin, "skills/author/SKILL.md", agent, methods, problems)
    for _lens, agent, method in S.TABLE_REVIEW:
        _tie(plugin, "skills/review/SKILL.md", agent, (method,), problems)
    _conform_problems(plugin, author_body, problems)
    return problems


_CONFORM_PATH = re.compile(r"^`([^`]+)`(?:\s+but\s+`([^`]+)`)?$")


def _conform_path(cell: str) -> tuple[str, str]:
    """A conform path cell as ``(prefix, exclusion)``, the exclusion empty
    when the cell names none: `` `holdout/` but `evaluations/` `` carries
    both, `` `stories/` `` the prefix alone."""
    found = _CONFORM_PATH.match(cell.strip())
    if not found:
        return "", ""
    return found.group(1), found.group(2) or ""


def _conform_problems(plugin: Path, author_body: str, problems: list[str]) -> None:
    """The conform table equals ``S.CONFORM_ROWS`` cell for cell -- the path
    cell parsed into its prefix and its ``but`` exclusion -- first match in
    order, and each owned row's method is the agent's, in F-h's form."""
    label = "skills/author/SKILL.md"
    read: list[tuple[str, str, str, str]] = []
    for row in S.rows_of(author_body, CONFORM_HEADER):
        if len(row) != 3:
            problems.append(f"{label}: a conform row of {len(row)} cells: {row!r}")
            continue
        prefix, exclusion = _conform_path(row[0])
        if not prefix:
            problems.append(
                f"{label}: the conform path cell is neither `path` nor `path` but "
                f"`exclusion`: {row[0]!r}"
            )
        agent_spans = _cells((row[1],))
        agent = agent_spans[0] if agent_spans else ""
        method_spans = _cells((row[2],))
        method = method_spans[0] if method_spans else ""
        read.append((prefix, exclusion, agent, method))
        if agent:
            _file_form_labelled(row[2], problems, label)
            _tie(plugin, label, agent, (method,), problems)
        else:
            if not method.startswith("/vsdd-factory:"):
                problems.append(f"{label}: the agentless conform row names no route: {row!r}")
    if tuple(read) != tuple(S.CONFORM_ROWS):
        problems.append(f"{label}: the conform table {read} is not the constant {S.CONFORM_ROWS}")


def _tie(plugin: Path, label: str, agent: str, methods: tuple[str, ...], problems: list[str]) -> None:
    agent_file = plugin / "agents" / f"{agent}.md"
    if not agent_file.is_file():
        problems.append(f"{label}: agents/{agent}.md is absent")
        return
    listed = AF.listed_methods(agent_file.read_text(encoding="utf-8"))
    for method in methods:
        if method not in AF.AGENT_METHODS.get(agent, []):
            problems.append(f"{label}: the method {method!r} is no {agent} method")
        if method not in listed:
            problems.append(f"{label}: agents/{agent}.md does not list {method!r}")
        if not (plugin / "methods" / f"{method}.md").is_file():
            problems.append(f"{label}: methods/{method}.md is absent")


def _spans_rows(plugin: Path, name: str, header, problems: list[str], label: str):
    out = []
    for row in S.rows_of(_body_of(plugin, name, problems), header):
        spans = _cells(row)
        if len(spans) >= 3:
            out.append((spans[0], spans[1], spans[2]))
    return out


def _body_of(plugin: Path, name: str, problems: list[str]) -> str:
    path = plugin / "skills" / name / "SKILL.md"
    if not path.is_file():
        problems.append(f"skills/{name}/SKILL.md: absent")
        return ""
    return S.frontmatter_of(path.read_text(encoding="utf-8"))[1]


def _separator_arity(line: str) -> int | None:
    """The cell count of a ``|---|---|`` row, or ``None`` when the line is
    no separator row."""
    cells = line.strip().strip("|").split("|")
    if cells and all(cell.strip() and set(cell.strip()) <= {"-"} for cell in cells):
        return len(cells)
    return None


def _table_shape_problems(label: str, body: str) -> list[str]:
    """Every Markdown table's header row is followed by a separator row of
    the same arity."""
    problems: list[str] = []
    lines = S.prose_of(body).split("\n")
    i = 0
    while i < len(lines):
        if not lines[i].lstrip().startswith("|"):
            i += 1
            continue
        arity = len(lines[i].strip().strip("|").split("|"))
        if i + 1 >= len(lines) or _separator_arity(lines[i + 1]) != arity:
            problems.append(
                f"{label}: the table whose header is {lines[i].strip()!r} has no "
                f"separator row of {arity} cells"
            )
            i += 1
            continue
        i += 2
        while i < len(lines) and lines[i].lstrip().startswith("|"):
            i += 1
    return problems


# ---------------------------------------------------------------------------
# l4: the words


#: The `/vsdd-factory:` names the four files hold that no directory of the
#: tree ships yet, each with the unit that ships it (ORCH-41): the check
#: reads the tree's skill, workflow and agent files, never a typed list.
PENDING_ROUTES: dict[str, str] = {"feature": "wf-feature (wave 4)"}


def _route_problems(plugin: Path) -> list[str]:
    """Every `/vsdd-factory:<name>` a skill file names is a skill folder, a
    workflow or an agent of the tree, or a pending name with its unit."""
    problems: list[str] = []
    for name in S.NAMES:
        body = _body_of(plugin, name, [])
        for named in sorted(
            {found.rstrip(".,;") for found in re.findall(r"/vsdd-factory:([A-Za-z0-9.-]+)", body)}
        ):
            shipped = (
                (plugin / "skills" / named).is_dir()
                or (plugin / "workflows" / named).is_dir()
                or (plugin / "workflows" / f"{named}.js").is_file()
                or (plugin / "agents" / f"{named}.md").is_file()
            )
            if not shipped and named not in PENDING_ROUTES:
                problems.append(
                    f"skills/{name}/SKILL.md: vsdd-factory:{named} is no skill, workflow "
                    "or agent of the tree and no pending name"
                )
    return problems


def word_problems(plugin: Path = PLUGIN) -> list[str]:
    """l4: no dead word or hook block string; every `vsdd-factory:<name>` a
    roster name and a route the tree or the pending table ships; none of the
    forbidden tokens."""
    problems: list[str] = []
    roster = load_roster(NEXT / "tests" / "lint" / "roster.toml")
    roster_names = set(roster.get("skills") or {}) | set(roster.get("agents") or {}) | set(
        roster.get("workflows") or {}
    )
    for name in S.NAMES:
        front = _front(name, problems, plugin)
        if front is None:
            continue
        body = front[1]
        label = f"skills/{name}/SKILL.md"
        # The one settle sentence the rules hold is no forbidden ground: take
        # it out before the scan (widen-skills-authoring-r4-C1-1), so `vsdd
        # decide` is refused everywhere outside it.
        text = S.folded(body).replace(S.folded(S.DECIDE), " ")
        for word in FORBIDDEN:
            if word in text:
                problems.append(f"{label}: holds the forbidden word {word!r}")
        for block_string in AF.HOOK_BLOCK_STRINGS:
            if S.folded(block_string) in text:
                problems.append(f"{label}: holds the hook block string {block_string!r}")
        for named in sorted(
            {found.rstrip(".,;") for found in re.findall(r"/?vsdd-factory:([A-Za-z0-9.-]+)", body)}
        ):
            if named not in roster_names:
                problems.append(f"{label}: vsdd-factory:{named} is no roster name")
    problems.extend(_route_problems(plugin))
    return problems


def _approval_clause_problems(plugin: Path = PLUGIN) -> list[str]:
    """The approval clause of each Rules section names exactly the command
    words whose gate answer is ``ask``: the full registry's own answer for
    each filled block line, as the main session at ``permission_mode
    default``, judged through the real hook entry, never typed
    (widen-skills-authoring-r4-C1-3)."""
    from tests.hooks import runner_helpers as rh
    from tests.hooks.test_runner import base_env

    root = _walls_project()
    problems: list[str] = []
    for name in S.ASKS_APPROVAL:
        body = _body_of(plugin, name, problems)
        clauses = [
            line.strip()
            for line in S.prose_of(body).split("\n")
            if "ask" in line and "approval" in line
        ]
        if len(clauses) != 1:
            problems.append(f"skills/{name}/SKILL.md: {len(clauses)} approval clauses, one")
            continue
        asked: set[tuple[str, ...]] = set()
        # The lines judged are the tree under check's own, not the shipped
        # file's (widen-skills-authoring-r4-C2-2).
        for line in S.filled_lines(name, body):
            entry = {
                "hook_event_name": "PreToolUse",
                "tool_name": "Bash",
                "session_id": "sess-skills-authoring-lint",
                "cwd": str(root),
                "permission_mode": "default",
                "tool_input": {"command": line},
            }
            code, out, _err = rh.run_hook(entry, "gate", env=base_env(root))
            decision = ""
            if code == 0 and out.strip():
                try:
                    decision = json.loads(out)["hookSpecificOutput"]["permissionDecision"]
                except (ValueError, KeyError):
                    decision = ""
            if decision == "ask":
                asked.add(_words_of(line))
        named = {_words_of("vsdd " + span) for span in re.findall(r"`([^`]+)`", clauses[0])}
        named.discard(())
        if named != asked:
            problems.append(
                f"skills/{name}/SKILL.md: the approval clause names "
                f"{', '.join(' '.join(words) for words in sorted(named))}, the gate asks "
                f"{', '.join(' '.join(words) for words in sorted(asked))}"
            )
    return problems


# ---------------------------------------------------------------------------
# l5: the sentences

#: ORCH-190, by the close-out round co-late-plugin-texts: step 7 of the brief
#: skill holds the sentence on a product-owner dispatch whose outcome is
#: unknown (a resumed session); it is l5's to name when the line is dropped.
BRIEF_RESUME_SENTENCE = (
    "A dispatch that did not return (the session was resumed, or the platform says the call's "
    "outcome is unknown) is not a report: say so to the person in one line, dispatch the "
    "product-owner once more with the `Guidance:` line `continue from the draft as it stands`, "
    "and never run `checkpoint brief` on a draft whose product-owner pass did not report."
)


def texts_problems(plugin: Path = PLUGIN) -> list[str]:
    """l5: the sentences of F-c, F-f, C1, C4, C5, M1 to M6 and plan sections
    3.2 to 3.5, and each `prompt` block line for line, word for word."""
    problems: list[str] = []
    for name in S.NAMES:
        front = _front(name, problems, plugin)
        if front is None:
            continue
        body = front[1]
        label = f"skills/{name}/SKILL.md"
        folded_body = S.folded(body)
        for sentence in S.SENTENCES[name]:
            if S.folded(sentence) not in folded_body:
                problems.append(f"{label}: the sentence is not word for word: {S.folded(sentence)!r}")
        if name == "defer":
            if S.folded(S.SH_SENTENCE) not in folded_body:
                problems.append(f"{label}: the sh sentence is missing")
        if name == "brief":
            for heading in S.BRIEF_HEADINGS:
                if heading not in body:
                    problems.append(f"{label}: the heading {heading!r} is missing")
            # co-late-plugin-texts (ORCH-190): step 7 tells the session what a
            # dispatch whose outcome is unknown means -- say so, dispatch once
            # more from the draft as it stands, and never close on it.
            if S.folded(BRIEF_RESUME_SENTENCE) not in folded_body:
                problems.append(f"{label}: the dispatch-did-not-return sentence is missing")
        for block in S.prompt_blocks(body):
            for line in block.split("\n"):
                if not line.strip() or S.folded(line) == "<directory line>":
                    continue
                if not line.rstrip().endswith("."):
                    problems.append(f"{label}: a prompt line does not end in a full stop: {line!r}")
        if name in S.PROMPT_BLOCKS:
            got = [
                S.folded(line)
                for block in S.prompt_blocks(body)
                for line in block.split("\n")
                if line.strip()
            ]
            want = [S.folded(line) for line in S.PROMPT_BLOCKS[name] if line.strip()]
            if got != want:
                problems.append(f"{label}: the prompt block {got} is not the constant {want}")
        if name == "review":
            block = S.prompt_blocks(body)
            if not block or "Report path:" not in block[0]:
                problems.append(f"{label}: the prompt block holds no report path")
    return problems


# ---------------------------------------------------------------------------
# l6: the corpus tie


def corpus_problems(plugin: Path = PLUGIN) -> list[str]:
    """l6: every filled line of the shipped files is a corpus entry with
    caller ``""``, and every `skills-authoring-` entry is one of them, beside
    the skill's directory line."""
    problems: list[str] = []
    entries = [entry for entry in corpus() if entry["name"].startswith("skills-authoring-")]
    if not entries:
        return ["the corpus holds no skills-authoring- entry"]
    expected = S.corpus_lines() + [S.corpus_mkdir_line()]
    commands = {entry["command"] for entry in entries}
    for line in expected:
        if line not in commands:
            problems.append(f"the filled line is no corpus entry's command: {line!r}")
    leftovers = [entry["command"] for entry in entries if entry["command"] not in expected]
    if leftovers:
        problems.append(f"corpus entries left over with no line of the unit: {leftovers}")
    for entry in entries:
        if entry["caller"] != "":
            problems.append(f"{entry['name']}: the caller is {entry['caller']!r}, not the main session")
        if entry["where"] != "root":
            problems.append(f"{entry['name']}: where is {entry['where']!r}, not root")
    return problems


# ---------------------------------------------------------------------------
# the tests


def test_frame():
    """l1."""
    assert frame_problems() == []


def test_commands():
    """l2."""
    assert command_problems() == []


def test_tables():
    """l3."""
    assert table_problems() == []


def test_words():
    """l4."""
    assert word_problems() == []


def test_texts():
    """l5."""
    assert texts_problems() == []


def test_corpus():
    """l6."""
    assert corpus_problems() == []


# ---------------------------------------------------------------------------
# the dispatch's own readers, the lens table's scope cells and the walls


def _dispatched_methods(plugin: Path) -> dict[str, str]:
    """The methods the two skill files' tables dispatch, keyed method, valued
    the dispatching skill: generated from the tables, never typed."""
    out: dict[str, str] = {}
    author_body = _body_of(plugin, "author", [])
    for row in S.rows_of(author_body, HEADER):
        for method in _file_form_cell(row[2], []):
            out[method] = "author"
    for row in S.rows_of(author_body, CONFORM_HEADER):
        agent = _cells((row[1],))
        if agent and agent[0]:
            for method in _file_form_labelled(row[2], [], "skills/author/SKILL.md conform row"):
                out[method] = "author"
    for row in S.rows_of(_body_of(plugin, "review", []), LENS_HEADER):
        for method in _file_form_labelled(row[2], [], "skills/review/SKILL.md"):
            out[method] = "review"
    return out


def _inputs_section(plugin: Path, method: str) -> str:
    """The text of the method's ``## Inputs`` section, heading dropped."""
    path = plugin / "methods" / f"{method}.md"
    if not path.is_file():
        return ""
    text = path.read_text(encoding="utf-8")
    for section in text.split("\n## "):
        if section.startswith("Inputs\n"):
            return section[len("Inputs\n") :]
    return ""


#: The lens table's scope cell, valued the (fragment, label) pairs the
#: method's on-demand sentence must name the carried inputs by, the table
#: generated from the cell and the prompt block's labels: what the cell
#: scopes the prompt's ``Scope`` line carries, and the source an analysis
#: cites the prompt's ``Tree root`` line
#: (WB-skills-authoring-4, widen-skills-authoring-r3-C1-2). A cell left out
#: constrains nothing; a pair applies to a method only when the method's own
#: ``## Inputs`` takes an input of that fragment, so the cells two methods
#: share weigh on each alone.
SCOPE_CELL_LABELS: dict[str, tuple[tuple[str, str], ...]] = {
    "<project dir>/.factory/specs": (("unit's files", "Scope"),),
    "<project dir>/.factory/stories": (("story and epic paths", "Scope"),),
    "the story file, by line 3": (("story path", "Scope"),),
    "<project dir>/.factory/analysis": (
        ("module's analysis file", "Scope"),
        ("source root", "Tree root"),
    ),
    "the whole tree": (("subsystem's paths", "Scope"),),
}

_DIR_LINE_SPAN = re.compile(r"`([A-Z][A-Za-z ]*?)(?: directory)?: <project dir>[^`]*`")

_DIRECTORY_HEAD = re.compile(r"the (.+?) directory")


def _scope_cells() -> dict[str, str]:
    """The lens table's scope cell by method, generated from the constant."""
    return {
        method: cells[0]
        for (_lens, _agent, method), cells in zip(S.TABLE_REVIEW, S.TABLE_REVIEW_CELLS)
        if len(cells) == 2
    }


# ---
# The walls judgment (widen-skills-authoring-r4-C1-2): a Glob rooted in the
# state directory is judged through the real hook entry -- the full
# registry's read-walls rule on a Glob of that directory -- once per (agent,
# directory), never by a typed answer.

_WALLS_PROJECT: Path | None = None
_WALL_VERDICTS: dict[tuple[str, str], bool] = {}


def _walls_cleanup(tmp: Path) -> None:
    """The mkdtemp directory removed when the process leaves
    (widen-skills-authoring-r4-C2-3): every run of l7 or the approval check
    makes one, and nothing else would."""
    atexit.register(shutil.rmtree, tmp, True)


def _walls_project() -> Path:
    """The minimal factory project the hook judgments run in."""
    global _WALLS_PROJECT
    if _WALLS_PROJECT is None:
        from tests.hooks import runner_helpers as rh

        tmp = Path(tempfile.mkdtemp(prefix="skills-authoring-walls-"))
        _walls_cleanup(tmp)
        _WALLS_PROJECT = rh.make_project(tmp)
    return _WALLS_PROJECT


def _walls_allow(agent: str, rel: str) -> bool:
    """Whether ``agent``'s walls row may read ``rel`` under the project: the
    hook entry's own answer on a Glob of the directory."""
    key = (agent, rel)
    if key not in _WALL_VERDICTS:
        from tests.hooks import runner_helpers as rh
        from tests.hooks.test_runner import base_env

        root = _walls_project()
        entry = {
            "hook_event_name": "PreToolUse",
            "tool_name": "Glob",
            "session_id": "sess-skills-authoring-lint",
            "cwd": str(root),
            "permission_mode": "default",
            "tool_input": {"pattern": "**/*.md", "path": str(root / rel)},
            "agent_id": "agent-skills-authoring-lint",
            "agent_type": f"vsdd-factory:{agent}",
        }
        code, _out, _err = rh.run_hook(entry, "gate", env=base_env(root))
        _WALL_VERDICTS[key] = code == 0
    return _WALL_VERDICTS[key]


def _directory_line_pairs(body: str) -> dict[tuple[str, str], frozenset[str]]:
    """The directory lines skills/author/SKILL.md's paragraph gives, keyed
    ``(agent, type word)``, valued the line's name -- the paragraph's own
    parse: the lead-in up to the first ``: `` is stripped (the paragraph
    opens ``The directory line ... full stop:``, and a ``;``-group's agent
    is read from its own opening ``the <agent>``, so the first group -- the
    architect's, whose text begins with the capital ``The`` -- is kept;
    widen-skills-authoring-r3-C2-1), each backticked ``<Name> directory:``
    span, the type words after it (or, after an ``and for``, before the next
    span), and the agent's type rows where none is spelled."""
    paragraph = next(
        (line for line in body.split("\n") if line.startswith("The directory line of the prompt block")),
        "",
    )
    _lead, sep, rest = paragraph.partition(": ")
    if not sep:
        rest = paragraph
    pairs: dict[tuple[str, str], set[str]] = {}
    for group in rest.split(";"):
        agent = re.match(r"\s*the ([a-z-]+)", group)
        if not agent:
            continue
        spans = list(_DIR_LINE_SPAN.finditer(group))
        if not spans:
            continue
        pieces = [
            (
                span.group(1),
                frozenset(re.findall(r"`([^`]+)`", group[span.end() : (spans[at + 1].start() if at + 1 < len(spans) else len(group))])),
            )
            for at, span in enumerate(spans)
        ]
        entries: list[tuple[str, frozenset[str] | None]] = []
        handoff: frozenset[str] | None = None
        for at, (name, found) in enumerate(pieces):
            end = spans[at + 1].start() if at + 1 < len(spans) else len(group)
            stretch = group[spans[at].end() : end]
            explicit = handoff
            handoff = None
            if re.match(r"\s*for ", stretch):
                entries.append((name, found))
            elif re.match(r"\s*and for ", stretch) and at + 1 < len(pieces):
                handoff = found
                entries.append((name, explicit))
            elif explicit is not None:
                entries.append((name, explicit))
            else:
                entries.append((name, None))
        who = agent.group(1)
        agent_types = {t for types, a, _ms in S.AUTHOR_TYPES if a == who for t in types}
        claimed = frozenset().union(*(e for _n, e in entries if e is not None)) if any(
            e is not None for _n, e in entries
        ) else frozenset()
        for name, explicit in entries:
            for t in (explicit if explicit is not None else agent_types - claimed):
                pairs.setdefault((who, t), set()).add(name)
    return {(a, t): frozenset(n) for (a, t), n in pairs.items()}


def _dispatch_pairs() -> dict[str, set[tuple[str, str]]]:
    """The ``(agent, type word)`` pairs that dispatch each author method,
    from the type table and the conform table; a conform row with no type
    row of its agent dispatches under the agent alone."""
    pairs: dict[str, set[tuple[str, str]]] = {}
    for types, agent, methods in S.AUTHOR_TYPES:
        for method in methods:
            pairs.setdefault(method, set()).update((agent, t) for t in types)
    for _prefix, _exclusion, agent, method in S.CONFORM_ROWS:
        if not agent:
            continue
        own = pairs.setdefault(method, set())
        same = {(a, t) for a, t in own if a == agent}
        if same:
            own |= same
        else:
            own.add((agent, ""))
    return pairs


def _method_lines(
    method: str, lines: dict[tuple[str, str], frozenset[str]]
) -> frozenset[str]:
    """The directory lines every type row and conform row that dispatches
    ``method`` carries: the intersection over the method's ``(agent, type
    word)`` pairs; empty when one row carries none."""
    common: set[str] | None = None
    for pair in sorted(_dispatch_pairs().get(method, set())):
        given = set(lines.get(pair, frozenset()))
        common = given if common is None else (common & given)
    return frozenset(common or set())


# ---------------------------------------------------------------------------
# l7: the on-demand sentences of the dispatched methods, as rows
#
# The sentence is data (widen-skills-authoring-r4-C1-2, by the orchestrating
# session's ruling). For every method the two skill files' tables dispatch,
# ONE ROW in ``ON_DEMAND_ROWS``: ordered ``(input head, carrier)`` entries, a
# carrier one of a CLOSED set of kinds with typed arguments, each kind with
# one typed rule. ONE renderer writes the sentence from the row: the skill's
# opening, then one clause an entry in the entry's order, one fixed
# separator, one full stop. l7's first check is equality -- the sentence in
# the method file IS the rendering of its row, byte for byte -- and no
# function of the check parses a sentence's clauses: every rule reads a row,
# the prompt block, the method's ``## Inputs`` or the hook, never the words.


@dataclass(frozen=True)
class Label:
    """A prompt label or directory line carries the head."""
    name: str


@dataclass(frozen=True)
class TaskWords:
    """The task's words carry the head. An author row only."""
    default: str = ""      # a word the head's ## Inputs names, as `full`
    noun: str = ""         # a word of _TASK_NOUNS the head's ## Inputs names
    else_none: bool = False  # the clause closes `, else none`


@dataclass(frozen=True)
class Glob:
    """What Glob finds under a root, else none."""
    root: str
    tail: str = ""


@dataclass(frozen=True)
class ContractGlob:
    """What the contract Glob above finds for the contracts an earlier head
    cites, that a cited contract which is not found stays blocked, and that
    there are none when none is cited -- ONE clause, so the three never
    part. A review row only, for a head that names contracts."""
    cites: str = ""


@dataclass(frozen=True)
class None_:
    """None, for an input no prompt label carries and that the lens table's
    scope cell pairs with no label."""


@dataclass(frozen=True)
class DeclaredNone:
    """None, as the prompt's last line declares."""


@dataclass(frozen=True)
class NoneUnless:
    """None unless the condition the head's own ## Inputs fragment states:
    the condition is copied by the rule and the renderer from the fragment,
    never typed here (widen-skills-authoring-r4-C1-2 part 1)."""


@dataclass(frozen=True)
class TaskWordsFound:
    """What the task's words name of a quoted kind, found by Glob under a
    root, else none (widen-skills-authoring-r5-C1-1): the quotation is the
    method's entry in ``_TASKFOUND_QUOTES``, and a content word of it stands
    in the ## Inputs fragment of the head it stands under
    (co-skills-lint-C1-1). An author row only."""
    root: str
    quote: str


@dataclass(frozen=True)
class TaskWordsNone:
    """None unless the task's words name them, lawful only where the head's
    own ## Inputs fragment is conditional (widen-skills-authoring-r5-C1-1).
    An author row only."""


@dataclass(frozen=True)
class FirstEmpty:
    """Empty on a first run, where ## Inputs says so."""


@dataclass(frozen=True)
class Relation:
    """A relation to an earlier head of the same row."""
    form: str      # "touches" or "cites"
    target: str    # a head the row carries earlier


@dataclass(frozen=True)
class Command:
    """What a registered vsdd command prints, else none."""
    text: str
    by_task: bool = False


@dataclass(frozen=True)
class Loop:
    """The scenario loop's own: the loop the method runs produces them."""


@dataclass(frozen=True)
class Owns:
    """The conformed file's own, when a file is named."""


@dataclass(frozen=True)
class TaskWordsGlob:
    """What the task's words name or Glob finds under a root, else none."""
    root: str
    quote: str = ""    # a copy of ## Inputs naming what is sought


#: The nouns TaskWords may take, a closed table: the head names the thing the
#: task's words choose among.
_TASK_NOUNS = frozenset({"code", "conformed file"})

#: The ruled kinds: a row entry of any other kind cannot be written.
_RULED_KINDS = (
    Label, TaskWords, Glob, ContractGlob, None_, DeclaredNone, NoneUnless,
    FirstEmpty, Relation, Command, Loop, Owns, TaskWordsGlob, TaskWordsFound,
    TaskWordsNone,
)

_SCOPE_AND_ROOT = ("Scope", "Tree root")


def _row(*entries: tuple[str, object]) -> tuple[tuple[str, object], ...]:
    """One row of ``ON_DEMAND_ROWS``: an entry of a kind the rules do not
    know cannot be written -- it fails here, at import."""
    for _subject, carrier in entries:
        if not isinstance(carrier, _RULED_KINDS):
            raise TypeError(f"the carrier {carrier!r} is of no ruled kind")
    return entries


#: THE ROWS. One per dispatched method, transcribed from the sentences as
#: they stood, meaning for meaning, security-review's story path corrected to
#: ``none`` (widen-skills-authoring-r4-C2-1: the security lens's Scope is the
#: whole tree, never a story). An empty row is a method that needs no
#: sentence: every entry is carried by the prompt block as the skill fills it.
ON_DEMAND_ROWS: dict[str, tuple[tuple[str, object], ...]] = {
    # -- the review skill's eight lenses -------------------------------------
    "review-specs": _row(
        ("the unit's files", Glob(root="the Scope")),
        ("the contracts of the unit", ContractGlob()),
        ("the brief", Glob(root="`<project dir>/.factory/specs`", tail="brief.md")),
        ("the claims to verify", DeclaredNone()),
    ),
    "review-stories": _row(
        ("the story and epic paths", Glob(root="the Scope")),
        ("the contracts they cite", ContractGlob(cites="the story and epic paths")),
        ("the module map", Glob(root="`<project dir>/.factory/specs`")),
        ("the claims to verify", DeclaredNone()),
    ),
    "review-story-diff": _row(
        ("the diff patch", Label(name="the Patch")),
        ("the changed files", Relation(form="touches", target="the diff patch")),
        ("the story path", Label(name="the Scope")),
        ("the contract paths", ContractGlob(cites="the story path")),
        ("the test output and the items not yet covered", FirstEmpty()),
        ("the claims to verify", DeclaredNone()),
    ),
    "review-system": _row(
        ("the subsystem's paths", Label(name="the Scope")),
        ("the subsystem's architecture and properties", Glob(root="`<project dir>/.factory/specs`")),
        ("the contracts", ContractGlob(cites="the subsystem's architecture and properties")),
        ("the claims to verify", DeclaredNone()),
    ),
    "review-extraction": _row(
        ("the source root", Label(name="the Tree root")),
        ("the module's analysis file", Glob(root="the Scope")),
        ("the source paths", Relation(form="cites", target="the module's analysis file")),
        ("the claims to verify", DeclaredNone()),
    ),
    "review-diff": _row(
        ("the claims to verify", DeclaredNone()),
    ),
    "security-review": _row(
        # The joined conditional is split (widen-skills-authoring-r4-C1-2
        # part 1): ## Inputs hangs "when a path is given" on the test output
        # alone; the scanner output paths are plain none, as the story path
        # is (widen-skills-authoring-r4-C2-1, the ruled correction).
        ("the scanner output paths", None_()),
        ("the test output", NoneUnless()),
        ("the story path", None_()),
        ("the contract paths", ContractGlob()),
        ("the claims to verify", DeclaredNone()),
    ),
    "ui-review": _row(
        ("the UX spec and design system paths", Glob(root="`<project dir>/.factory/specs/ux`")),
        ("the claims to verify", DeclaredNone()),
    ),
    # -- the author skill's methods ------------------------------------------
    "architecture": _row(
        ("the product spec paths", Glob(root="the project directory line's .factory/specs/product/")),
        ("the scope", TaskWords(default="`full`")),
        # The conditions are the method's own, copied from ## Inputs: the
        # prompt's last line declares the delta record alone, not the
        # analysis directory or the merge dependencies
        # (widen-skills-authoring-r5-C2-2, the ruling of 2026-11-30).
        ("the analysis directory and the delta record path", NoneUnless()),
        ("the dependencies of approved `merge` decisions", NoneUnless()),
    ),
    "data-model": _row(
        ("the domain spec and the contracts that name entities",
         Glob(root="the project directory line's .factory/specs/product/")),
    ),
    "requirements": _row(
        ("the brief path", Glob(root="the Product spec directory line", tail="brief.md")),
        ("the domain paths", Glob(root="the Product spec directory line's domain/")),
        # The source the base sentence stated, restored
        # (widen-skills-authoring-r5-C1-1): none unless the task's words name
        # them, the fragment's own condition ("on a feasibility round").
        ("the architect's issues", TaskWordsNone()),
    ),
    "spec-delta": _row(
        ("the change request path", None_()),
        ("the change request", TaskWords()),
        ("the delta it carries",
         TaskWordsFound(root="the Product spec directory line",
                        quote="contracts changed and added and the modules")),
    ),
    "domain-spec": _row(
        ("the brief path", Glob(root="the Product spec directory line", tail="brief.md")),
        ("the research paths", Glob(root="the project directory line's .factory/research/")),
        ("the analysis paths and the recovered contracts", TaskWordsNone()),
    ),
    "holdout-scenarios": _row(
        ("the contract paths", Glob(root="the project directory line's .factory/specs/product/")),
        ("the scenario loop's findings and claims", Loop()),
    ),
    "story": _row(
        ("the epic's outline entry",
         TaskWordsFound(root="the Stories directory line", quote="epic and the contracts")),
        (
            "the delta record path, the route's stories, the readiness chores and the findings",
            DeclaredNone(),
        ),
    ),
    "ux-spec": _row(
        ("the product spec paths", Glob(root="the project directory line's .factory/specs/product/")),
        ("the design system path", Glob(root="the UX directory line's design-system/")),
    ),
    "design-system": _row(
        ("the product spec paths", Glob(root="the project directory line's .factory/specs/product/")),
        # The head keeps its closing comma, as ## Inputs and the base
        # sentence give it (widen-skills-authoring-r5-C1-1).
        ("the design system path, under the project,",
         Glob(root="the UX directory line's design-system/")),
    ),
    "docs": _row(
        ("the story path", Command(text="vsdd -C <project dir> path <story id>", by_task=True)),
        ("the scope", TaskWords(noun="code")),
        ("the documentation paths of the story's unit and the conventions file",
         TaskWordsGlob(root="the project directory line")),
    ),
    "research": _row(
        ("the question or topic and the report kind", TaskWords()),
        ("the kind", Owns()),
        ("the paths of earlier research and of collected inputs",
         Glob(root="the project directory line's .factory/research/")),
    ),
    "ingest-deepen": _row(
        ("the codebase path", Label(name="the project directory line")),
        ("the scope", TaskWords(noun="conformed file")),
        ("the module or the targets", TaskWords()),
        ("the paths of the analysis files of the scope",
         Glob(root="the project directory line's .factory/analysis/")),
        ("a correction round's findings", TaskWords(else_none=True)),
    ),
    # -- the rows the prompt block fills alone: no sentence -------------------
    "decision-record": _row(
        ("the choice to record, with its context and the alternatives weighed", TaskWords()),
        ("the architecture directory", Label(name="the Architecture directory line")),
    ),
    "diagram": _row(
        ("what the diagram shows", TaskWords()),
        ("the architecture directory", Label(name="the Architecture directory line")),
    ),
    "conventions": _row(
        ("the build rules to record, each with its source and a retrospective's proposal",
         TaskWords()),
        ("a project's claude.md", Label(name="the project directory line")),
        ("the architecture directory", Label(name="the Architecture directory line")),
    ),
}


# --- the renderer -------------------------------------------------------------


def _norm(text: str) -> str:
    """Folded, lower-cased, backticks read as word bounds: the one form the
    row rules compare in."""
    return " ".join(text.lower().replace("`", " ").split())


def _has(text: str, needle: str) -> bool:
    """Whether ``needle`` stands in ``text`` as whole words."""
    if not needle:
        return False
    return re.search(rf"(?<![a-z0-9]){re.escape(needle)}(?![a-z0-9])", text) is not None


#: The heads the renderer renders in the plural; every other head takes ``is``.
_PLURAL_HEADS = frozenset({
    "the unit's files",
    "the contracts of the unit",
    "the story and epic paths",
    "the contracts they cite",
    "the changed files",
    "the test output and the items not yet covered",
    "the contract paths",
    "the claims to verify",
    "the subsystem's paths",
    "the subsystem's architecture and properties",
    "the contracts",
    "the source paths",
    "the scanner output paths",
    "the ux spec and design system paths",
    "the product spec paths",
    "the analysis directory and the delta record path",
    "the dependencies of approved merge decisions",
    "the domain spec and the contracts that name entities",
    "the domain paths",
    "the architect's issues",
    "the analysis paths and the recovered contracts",
    "the research paths",
    "the module or the targets",
    "the scenario loop's findings and claims",
    "the paths of the analysis files of the scope",
    "a correction round's findings",
    "the delta record path, the route's stories, the readiness chores and the findings",
    "the documentation paths of the story's unit and the conventions file",
    "the question or topic and the report kind",
    "the paths of earlier research and of collected inputs",
    "the choice to record, with its context and the alternatives weighed",
    "the build rules to record, each with its source and a retrospective's proposal",
})


def _copula(subject: str) -> str:
    return "are" if _norm(subject) in _PLURAL_HEADS else "is"


def _parts_of(subject: str) -> list[str]:
    """The heads one subject speaks of: split at ``and`` and at the comma;
    a part's trailing comma is no word of it."""
    return [
        part.strip().rstrip(",").strip()
        for part in re.split(r",\s+|\band\s+", subject)
        if part.strip()
    ]


def _condition_of(ctx: _Ctx, subject: str) -> str:
    """The condition the head's own ## Inputs fragment states: the words
    after when, unless, if, on or after, up to the comma -- copied whole,
    never typed twice (widen-skills-authoring-r4-C1-2 part 1)."""
    for part in _parts_of(subject):
        fragment = _frag_of(ctx, part)
        if not fragment:
            continue
        found = re.search(r"\b(?:when|unless|if|on|after)\s+([^;,()]+)", fragment)
        if found:
            return found.group(1).strip()
    return ""


def _render_clause(ctx: _Ctx, subject: str, carrier: object) -> str:
    """The one fixed wording of a kind, its arguments filled."""
    cop = _copula(subject)
    if isinstance(carrier, Label):
        return f"{subject} {cop} {carrier.name}"
    if isinstance(carrier, TaskWords):
        if carrier.default:
            return f"{subject} {cop} what the task's words name, {carrier.default} when they name none"
        if carrier.noun:
            return f"{subject} {cop} the {carrier.noun} the task's words name"
        if carrier.else_none:
            return f"{subject} {cop} the task's words, else none"
        return f"{subject} {cop} the task's words"
    if isinstance(carrier, Glob):
        if carrier.tail:
            return f"{subject} {cop} the {carrier.tail} Glob finds under {carrier.root}, else none"
        return f"{subject} {cop} what Glob finds under {carrier.root}, else none"
    if isinstance(carrier, ContractGlob):
        clause = f"{subject} {cop} what the contract Glob above finds"
        if carrier.cites:
            clause += f" for the contracts cited by {carrier.cites}"
        return (
            f"{clause}; a cited contract that is not found stays blocked, "
            "and they are none when no contract is cited"
        )
    if isinstance(carrier, None_):
        return f"{subject} {cop} none"
    if isinstance(carrier, DeclaredNone):
        return f"{subject} {cop} none, as the prompt's last line declares"
    if isinstance(carrier, NoneUnless):
        return f"{subject} {cop} none unless {_condition_of(ctx, subject) or 'a condition'}"
    if isinstance(carrier, FirstEmpty):
        return f"{subject} {cop} empty on a first run"
    if isinstance(carrier, Relation):
        if carrier.form == "touches":
            return f"{subject} {cop} those {carrier.target} touches"
        return f"{subject} {cop} what {carrier.target} cites"
    if isinstance(carrier, Command):
        if carrier.by_task:
            return (
                f"{subject} {cop} what `{carrier.text}` prints for the story id the task's "
                "words name, else none"
            )
        return f"{subject} {cop} what `{carrier.text}` prints, else none"
    if isinstance(carrier, Loop):
        return f"{subject} {cop} the loop's own"
    if isinstance(carrier, Owns):
        return f"{subject} {cop} the conformed file's own when a file is named"
    if isinstance(carrier, TaskWordsGlob):
        if carrier.quote:
            return (
                f"{subject} {cop} the {carrier.quote} the task's words name or Glob finds "
                f"under {carrier.root}, else none"
            )
        return (
            f"{subject} {cop} what the task's words name or Glob finds under {carrier.root}, "
            "else none"
        )
    if isinstance(carrier, TaskWordsFound):
        return (
            f"{subject} {cop} the {carrier.quote} the task's words name, found by Glob under "
            f"{carrier.root}, else none"
        )
    if isinstance(carrier, TaskWordsNone):
        return f"{subject} {cop} none unless the task's words name them"
    raise TypeError(f"the carrier {carrier!r} is of no kind")


def _render_sentence(ctx: _Ctx, entries: tuple[tuple[str, object], ...]) -> str:
    """The row's sentence: the skill's opening, one clause an entry in the
    entry's order, one fixed separator, one full stop."""
    if not entries:
        return ""
    clauses = [_render_clause(ctx, subject, carrier) for subject, carrier in entries]
    return f"{OPENINGS[ctx.skill]} {'; '.join(clauses)}."


# --- the typed rules ----------------------------------------------------------


def _inputs_paragraph(inputs: str) -> str:
    """The paragraph of ``## Inputs`` that lists the heads -- not the row's
    own sentence, which research's Inputs carries first."""
    for paragraph in re.split(r"\n\s*\n", inputs.strip()):
        if paragraph.strip() and not paragraph.strip().startswith("On an on-demand "):
            return paragraph
    return ""


def _declared_items(skill: str) -> list[str]:
    """The inputs the prompt block's last line declares, read from the
    block: ``no earlier review, no builder's summary and no claim is given``
    gives ``earlier review``, ``builder's summary`` and ``claim``."""
    tail = S.PROMPT_BLOCKS[skill][-1]
    _lead, sep, rest = tail.partition(": ")
    if not sep:
        return []
    rest = re.sub(r"\s+(?:is|are) given\.?$", "", rest.strip())
    rest = re.sub(r"^no\s+", "", rest.strip())
    return [
        piece.strip().removeprefix("no ").strip()
        for piece in re.split(r"\s+(?:and|or)\s+|,\s*", rest)
        if piece.strip()
    ]


def _stem(word: str) -> str:
    return word[:-1] if word.endswith("s") and word[:-1].isalpha() and len(word) > 3 else word


def _prompt_labels(skill: str) -> frozenset[str]:
    """The prompt labels of one skill's block: each line's words before the
    colon, plus the review block's `ui` lens line."""
    labels = [line.split(":", 1)[0].strip() for line in S.PROMPT_BLOCKS[skill]]
    found = re.search(r"`([^`]+):`", S.UI_LENS) if skill == "review" else None
    if found:
        labels.append(found.group(1))
    return frozenset(_norm(label) for label in labels if label)


def _dispatch_agents(method: str) -> set[str]:
    """The agents whose rows dispatch ``method``."""
    agents = {agent for _types, agent, methods in S.AUTHOR_TYPES if method in methods}
    agents |= {agent for _p, _e, agent, m in S.CONFORM_ROWS if m == method and agent}
    return agents


def _review_agents() -> dict[str, str]:
    return {method: agent for _lens, agent, method in S.TABLE_REVIEW}


_REVIEW_AGENTS = dict(_review_agents())


_Ctx = namedtuple("_Ctx", "skill normed fragments pairs labels lines registered")

_ROOT_FORM = re.compile(r"the ([a-z ]+) directory line(?:'s ([a-z0-9/._-]+))?$")

_TAIL_FORM = re.compile(r"[a-z0-9/._-]*$")


def _ctx_of(method: str, skill: str, inputs: str, lines: dict, registered: dict) -> _Ctx:
    """Everything the typed rules weigh, gathered once per method."""
    # The cut at "Use paths as given" with no full stop, so the fragments are
    # the head list proper for every wording of the marker -- the semicolon
    # variant of review-diff and ui-review left "build none" behind
    # (widen-skills-authoring-r4-C1-2, heads taken from the fragments).
    paragraph = _inputs_paragraph(inputs).split("Use paths as given", 1)[0]
    fragments = [
        _norm(head.split(". ", 1)[0].strip(" ."))
        for head in re.split(r";", paragraph)
        if head.strip()
    ]
    fragments = [fragment for fragment in fragments if fragment]
    cell = _scope_cells().get(method, "") if skill == "review" else ""
    pairs = [
        (fragment, label)
        for fragment, label in SCOPE_CELL_LABELS.get(cell, ())
        if any(_has(f, fragment) for f in fragments)
    ]
    return _Ctx(
        skill=skill,
        normed=_norm(inputs),
        fragments=fragments,
        pairs=pairs,
        labels=_prompt_labels(skill),
        lines=frozenset(name.lower() for name in _method_lines(method, lines)),
        registered=registered,
    )


def _frag_of(ctx: _Ctx, part: str) -> str:
    """The fragment of ``## Inputs`` that carries one part of a subject; a
    part's possessive form maps to the antecedent the fragment names."""
    bare = _norm(part).removeprefix("the ").strip()
    for fragment in ctx.fragments:
        if _has(fragment, bare):
            return fragment
    if "'" in bare:
        plain = bare.split("'s", 1)[0].strip()
        for fragment in ctx.fragments:
            if _has(fragment, plain):
                return fragment
    return ""


def _label_rule(method: str, ctx: _Ctx, subject: str, carrier: Label) -> list[str]:
    """A prompt label or directory line carries the head: the Scope and the
    Tree root only for a head the lens table's scope cell pairs with the
    label, every other label of the skill's prompt block for the input of
    its own name, a directory line only where every row that dispatches the
    method carries one."""
    base = _norm(carrier.name).removeprefix("the ").strip()
    for part in _parts_of(subject):
        if base in {label.lower() for label in _SCOPE_AND_ROOT}:
            paired = any(
                _norm(label) == base and _has(whole, fragment)
                for whole in [subject] + _parts_of(subject)
                for fragment, label in ctx.pairs
            )
            if not paired:
                return [
                    f"methods/{method}.md: the label {carrier.name!r} carries {part!r} "
                    "against the lens pairing"
                ]
        elif base.endswith("directory line"):
            if ctx.skill != "author":
                return [
                    f"methods/{method}.md: the directory line {carrier.name!r} is no carrier "
                    "of the review prompt block"
                ]
            name = base[: -len(" directory line")].removeprefix("the ").strip()
            if name != "project" and name not in ctx.lines:
                return [
                    f"methods/{method}.md: the directory line {carrier.name!r}, which the "
                    "skill gives no row that dispatches it"
                ]
            head_dir = _DIRECTORY_HEAD.fullmatch(part.strip())
            if name != "project" and head_dir and head_dir.group(1).lower() != name:
                return [
                    f"methods/{method}.md: the directory line {carrier.name!r} carries "
                    f"{part!r}, which names the {head_dir.group(1)} directory"
                ]
        elif not any(_has(part, base) for part in _parts_of(subject)):
            return [
                f"methods/{method}.md: the label {carrier.name!r} carries no input of its own name"
            ]
        elif base not in ctx.labels:
            return [
                f"methods/{method}.md: the label {carrier.name!r} is no label of the "
                f"{ctx.skill} prompt block"
            ]
    return []


def _roots_of(carrier: object) -> tuple[str, ...]:
    """The roots of every kind that has one (widen-skills-authoring-r5-C2-1),
    read by the root rule and the walls check alike, so a new kind with a
    root joins this table or is judged nowhere."""
    if isinstance(carrier, (Glob, TaskWordsGlob, TaskWordsFound)):
        return (carrier.root,)
    return ()


def _root_rule(method: str, ctx: _Ctx, subject: str, carrier: object, tail: str = "") -> list[str]:
    """The root a Glob clause globs: a label or directory line allowed as the
    label rule allows it, or a directory under ``<project dir>/.factory/``
    that the dispatched agent's walls row may read (judged through the real
    hook entry, ``_walls_problems`` below). The tail is no free prose,
    whichever root the Glob takes (widen-skills-authoring-r4-C1-2 part 4).
    The root is read through ``_roots_of``, of every kind that has one
    (widen-skills-authoring-r5-C2-1)."""
    problems: list[str] = []
    roots = _roots_of(carrier)
    if not roots:
        return problems
    root = roots[0]
    low = _norm(root)
    if not low.startswith("<project dir>/.factory/"):
        stripped = low.removeprefix("the ").strip()
        found = _ROOT_FORM.fullmatch(low)
        if found:
            name = found.group(1).strip()
            if ctx.skill != "author":
                problems.append(
                    f"methods/{method}.md: the Glob root {root!r} is no root the review "
                    "prompt block gives"
                )
            elif name != "project" and name not in ctx.lines:
                problems.append(
                    f"methods/{method}.md: the Glob root {root!r}, which the skill gives no "
                    "row that dispatches it"
                )
        elif stripped in {label.lower() for label in _SCOPE_AND_ROOT}:
            paired = any(
                _norm(label) == stripped and _has(part, fragment)
                for part in [subject] + _parts_of(subject)
                for fragment, label in ctx.pairs
            )
            if not paired:
                problems.append(
                    f"methods/{method}.md: the Glob root {root!r} takes {subject!r} against "
                    "the lens pairing"
                )
        else:
            problems.append(
                f"methods/{method}.md: the Glob root {root!r} is no label, directory line "
                "or state directory"
            )
    if tail and not _TAIL_FORM.fullmatch(tail):
        problems.append(f"methods/{method}.md: the Glob tail {tail!r} is no path tail")
    return problems


def _glob_rule(method: str, ctx: _Ctx, subject: str, carrier: Glob) -> list[str]:
    return _root_rule(method, ctx, subject, carrier, carrier.tail)


def _taskglob_rule(method: str, ctx: _Ctx, subject: str, carrier: TaskWordsGlob) -> list[str]:
    problems = _root_rule(method, ctx, subject, carrier)
    if ctx.skill != "author":
        problems.append(f"methods/{method}.md: the task's words stand in a review row")
    if carrier.quote and not any(_has(f, _norm(carrier.quote)) for f in ctx.fragments):
        problems.append(
            f"methods/{method}.md: the quotation {carrier.quote!r} is none of ## Inputs's"
        )
    return problems


#: The quotation a TaskWordsFound row may carry, keyed by method
#: (widen-skills-authoring-r5-C2-1): an argument is never free prose, so the
#: table is the closed set of quotations the shipped rows argue and any
#: other quote is refused.
_TASKFOUND_QUOTES: dict[str, str] = {
    "story": "epic and the contracts",
    "spec-delta": "contracts changed and added and the modules",
}


def _taskfound_rule(method: str, ctx: _Ctx, subject: str, carrier: TaskWordsFound) -> list[str]:
    """The task's words of a quoted kind, found by Glob: the root judged as
    every Glob root; the quotation is the method's own entry in
    ``_TASKFOUND_QUOTES`` and no other (widen-skills-authoring-r5-C2-1), and
    a content word of it -- four letters or more -- stands in the ## Inputs
    fragment of the head it stands under, the base's check kept beside the
    table (co-skills-lint-C1-1). An author row only."""
    problems = _root_rule(method, ctx, subject, carrier)
    if ctx.skill != "author":
        problems.append(f"methods/{method}.md: the task's words stand in a review row")
    if carrier.quote != _TASKFOUND_QUOTES.get(method):
        problems.append(
            f"methods/{method}.md: the quotation {carrier.quote!r} is not the one "
            f"_TASKFOUND_QUOTES gives methods/{method}.md"
        )
    fragment = _frag_of(ctx, subject)
    quoted = re.findall(r"[a-z][a-z'-]{3,}", carrier.quote.lower())
    if not fragment or not any(_has(fragment, word) for word in quoted):
        problems.append(
            f"methods/{method}.md: no word of the quotation {carrier.quote!r} stands in the "
            f"## Inputs fragment of {subject!r}"
        )
    return problems


def _taskwordsnone_rule(method: str, ctx: _Ctx, subject: str,
                        carrier: TaskWordsNone) -> list[str]:
    """None unless the task's words name them: lawful only where the head's
    own ## Inputs fragment is conditional
    (widen-skills-authoring-r5-C1-1)."""
    for part in _parts_of(subject):
        fragment = _frag_of(ctx, part)
        if not fragment or not re.search(r"\b(?:when|unless|if|on|after|for)\b", fragment):
            return [
                f"methods/{method}.md: {part!r} is none unless the task's words name them, "
                "and ## Inputs states no condition of it"
            ]
    return []


def _task_rule(method: str, ctx: _Ctx, subject: str, carrier: TaskWords) -> list[str]:
    if ctx.skill != "author":
        return [f"methods/{method}.md: the task's words stand in a review row"]
    if carrier.default:
        if not any(_has(f, _norm(carrier.default)) for f in ctx.fragments):
            return [
                f"methods/{method}.md: the default {carrier.default!r} is no word of ## Inputs"
            ]
    if carrier.noun and carrier.noun not in _TASK_NOUNS:
        return [f"methods/{method}.md: the noun {carrier.noun!r} is of no closed table"]
    return []


def _contract_rule(method: str, ctx: _Ctx, subject: str, carrier: ContractGlob) -> list[str]:
    if ctx.skill != "review":
        return [f"methods/{method}.md: the contract Glob stands in an author row"]
    if not re.search(r"\bcontracts?\b", _norm(subject)):
        return [
            f"methods/{method}.md: the contract Glob carries {subject!r}, which names no contract"
        ]
    return []


def _none_rule(method: str, ctx: _Ctx, subject: str, carrier: None_) -> list[str]:
    for part in _parts_of(subject):
        named = sorted(label for label in ctx.labels if _has(part, label))
        paired = any(_has(part, fragment) for fragment, _label in ctx.pairs)
        directory = ""
        if ctx.skill == "author" and not named and not paired:
            found = _DIRECTORY_HEAD.fullmatch(part.strip())
            if found and (found.group(1).lower() == "project" or found.group(1) in ctx.lines):
                directory = "a directory line"
        if named or paired or directory:
            giver = ", ".join(f"the {label}" for label in named)
            giver = giver or ("the lens pairing" if paired else directory)
            return [f"methods/{method}.md: none carries {part!r}, which {giver} gives"]
    return []


def _declared_rule(method: str, ctx: _Ctx, subject: str, carrier: DeclaredNone) -> list[str]:
    """Only the items the prompt's last line declares
    (widen-skills-authoring-r4-C1-2 part 1): no fragment wording, as
    ``when the task``, exempts a part on its own."""
    items = _declared_items(ctx.skill)
    for part in _parts_of(subject):
        fragment = _frag_of(ctx, part)
        if not fragment:
            return [f"methods/{method}.md: {part!r} is no head of ## Inputs"]
        declared = any(
            all(re.search(rf"\b{re.escape(_stem(word))}s?\b", fragment) for word in item.split())
            for item in items
        )
        if not declared:
            return [
                f"methods/{method}.md: {part!r} is not declared by the prompt's last line"
            ]
    return []


def _unless_rule(method: str, ctx: _Ctx, subject: str, carrier: NoneUnless) -> list[str]:
    """The condition is copied from the head's own ## Inputs fragment, and
    every part of a joined subject must be conditional
    (widen-skills-authoring-r4-C1-2 part 1)."""
    for part in _parts_of(subject):
        if not _condition_of(ctx, part):
            return [
                f"methods/{method}.md: {part.strip()} is none unless a condition, and its "
                "## Inputs states none"
            ]
    return []


def _first_empty_rule(method: str, ctx: _Ctx, subject: str, carrier: FirstEmpty) -> list[str]:
    """Empty on a first run where ## Inputs says so: the entry's first part is
    the head ## Inputs qualifies, and the entry's other parts ride on it --
    the one clause words it once (widen-skills-authoring-r4-C1-2 part 1)."""
    parts = _parts_of(subject)
    fragment = _frag_of(ctx, parts[0]) if parts else ""
    if not fragment or "empty on a first run" not in fragment:
        return [
            f"methods/{method}.md: {subject.strip()} is empty on a first run, and ## Inputs "
            "says it of no part of it"
        ]
    return []


def _command_rule(method: str, ctx: _Ctx, subject: str, carrier: Command) -> list[str]:
    """The command registered, and its placeholders of the closed set
    (widen-skills-authoring-r4-C1-2 part 4): no placeholder takes prose."""
    for holder in re.findall(r"<([^<>]+)>", carrier.text):
        if holder not in ("project dir", "story id", "id"):
            return [
                f"methods/{method}.md: the placeholder <{holder}> of {carrier.text!r} is of "
                "no closed set"
            ]
    words: list[str] = []
    inside = False
    for token in carrier.text.split()[1:]:
        if inside:
            inside = not token.endswith(">")
            continue
        if token.startswith("<"):
            inside = not token.endswith(">")
            continue
        if token.startswith("-"):
            continue
        words.append(token)
    if tuple(words) not in ctx.registered:
        return [
            f"methods/{method}.md: the command {carrier.text!r} is not a registered command"
        ]
    return []


def _loop_rule(method: str, ctx: _Ctx, subject: str, carrier: Loop) -> list[str]:
    for part in _parts_of(subject):
        fragment = _frag_of(ctx, part)
        if not fragment or "scenario loop" not in fragment:
            return [f"methods/{method}.md: {part.strip()} is the loop's own, and ## Inputs "
                    "names no scenario loop"]
    return []


def _owns_rule(method: str, ctx: _Ctx, subject: str, carrier: Owns) -> list[str]:
    for part in _parts_of(subject):
        fragment = _frag_of(ctx, part)
        if not fragment or "report kind" not in fragment:
            return [
                f"methods/{method}.md: {part.strip()} is the conformed file's own, and ## Inputs "
                "names no report kind to qualify it"
            ]
    return []


def _relation_form_rule(method: str, ctx: _Ctx, subject: str, carrier: Relation) -> list[str]:
    """The relation's one wording: the row's two forms, those it touches and
    what it cites."""
    if carrier.form not in ("touches", "cites"):
        return [f"methods/{method}.md: the relation {carrier.form!r} is of no fixed form"]
    return []


def _relation_rule(method: str, entries: tuple[tuple[str, object], ...]) -> list[str]:
    """A relation to an earlier head, and the contract Glob's citing head:
    the head they name must stand earlier in the same row. The row's shape
    besides: one head once, and the relation's target held to a typed table
    (widen-skills-authoring-r5-C1-2, cases 1 and 3) -- ``touches`` only a
    head the Patch carries, ``cites`` only a head a Glob found."""
    problems: list[str] = []
    earlier: list[str] = []
    seen_heads: set[str] = set()
    for subject, carrier in entries:
        target = ""
        if isinstance(carrier, Relation):
            target = carrier.target
        elif isinstance(carrier, ContractGlob):
            target = carrier.cites
        if target and not any(_has(seen, _norm(target)) for seen in earlier):
            problems.append(
                f"methods/{method}.md: the relation to {target!r} runs to a head that "
                "stands no earlier"
            )
        if _norm(subject) in seen_heads:
            problems.append(
                f"methods/{method}.md: the head {subject!r} stands twice in the row"
            )
        seen_heads.add(_norm(subject))
        earlier.append(_norm(subject))
    for subject, carrier in entries:
        if not isinstance(carrier, Relation):
            continue
        target_index = next(
            (at for at, (other, _c) in enumerate(entries)
             if _has(_norm(other), _norm(carrier.target))),
            None,
        )
        if target_index is None:
            continue
        target_carrier = entries[target_index][1]
        if carrier.form == "touches" and not (
            isinstance(target_carrier, Label)
            and _norm(target_carrier.name).removeprefix("the ").strip() == "patch"
        ):
            problems.append(
                f"methods/{method}.md: {subject.strip()} touches a head the Patch does not carry"
            )
        if carrier.form == "cites" and not isinstance(target_carrier, Glob):
            problems.append(
                f"methods/{method}.md: {subject.strip()} cites a head no Glob found"
            )
    return problems


def _head_known(ctx: _Ctx, subject: str) -> bool:
    """Every head of a row is a head of the method's ``## Inputs`` list,
    matched against the list's fragments alone, joined by ``" ; "`` -- the
    head paragraph cut at "Use paths as given" -- so neither the procedure's
    sentences nor the row's own rendering witness a head
    (widen-skills-authoring-r4-C1-2 parts 2 and (a)): the whole part, then
    the part without its leading ``the``, then every word of the part of
    four letters or more (possessives folded) stands in them. A part whose
    words stand in two fragments still passes here; for a ``DeclaredNone``
    entry ``_declared_rule``, which looks for the one fragment that carries
    the part, refuses it (the case declared-nohead)."""
    heads = " ; ".join(ctx.fragments)
    for part in _parts_of(subject):
        bare = _norm(part)
        if _has(heads, bare) or _has(heads, bare.removeprefix("the ").strip()):
            continue
        words = [word.removesuffix("'s") for word in re.findall(r"[a-z][a-z'-]{3,}", bare)]
        if words and all(re.search(rf"(?<![a-z0-9]){re.escape(word)}(?![a-z0-9])", heads)
                         for word in words):
            continue
        return False
    return True


def _scope_pair_rule(method: str, ctx: _Ctx, entries: tuple[tuple[str, object], ...]) -> list[str]:
    """A carried input named by its label: for each pair the lens table's
    scope cell gives that the method's ``## Inputs`` takes, the entry that
    carries the input names the prompt label that carries it."""
    problems: list[str] = []
    for fragment, label in ctx.pairs:
        carrier = next((c for subject, c in entries if _has(_norm(subject), fragment)), None)
        if carrier is None:
            problems.append(f"methods/{method}.md: the carried input {fragment!r} has no entry")
            continue
        named = isinstance(carrier, Label) and (
            _norm(carrier.name).removeprefix("the ").strip() == _norm(label).removeprefix("the ").strip()
        )
        named = named or (
            isinstance(carrier, (Glob, TaskWordsGlob))
            and carrier.root.lower() == f"the {label.lower()}"
        )
        if not named:
            problems.append(
                f"methods/{method}.md: the carried input {fragment!r} is not named by {label!r}"
            )
    return problems


def _block_delivers(ctx: _Ctx, carrier: object) -> bool:
    """Whether the prompt block, as the skill fills it, carries a carrier:
    the Task line the task's words, the block's labels theirs, a directory
    line where every dispatching row has one."""
    return isinstance(carrier, TaskWords) or (
        isinstance(carrier, Label)
        and (_norm(carrier.name) in ctx.labels
             or (_norm(carrier.name).endswith("directory line")
                 and (_norm(carrier.name).removeprefix("the ").strip()[: -len(" directory line")]
                      in {"project"} | ctx.lines)))
    )


def _delivery_rule(method: str, ctx: _Ctx, entries: tuple[tuple[str, object], ...],
                   sentence: str) -> list[str]:
    """The prompt block, as the skill fills it, carries every entry; a row
    the block does not carry whole owes its method a sentence, and the
    missing one is named here (widen-skills-authoring-r4-C1-2 part 6, the
    separate missing line folded in)."""
    problems: list[str] = []
    delivered = all(_block_delivers(ctx, carrier) for _subject, carrier in entries)
    if entries and not delivered and not sentence:
        problems.append(
            f"methods/{method}.md: the on-demand sentence the {ctx.skill} skill's "
            "dispatch is to read is missing"
        )
    for subject, carrier in entries:
        if not _block_delivers(ctx, carrier):
            problems.append(
                f"methods/{method}.md: the prompt block does not carry the entry "
                f"{subject!r}, whose carrier is {carrier!r}"
            )
    return problems


def _coverage_rule(method: str, ctx: _Ctx, entries: tuple[tuple[str, object], ...]) -> list[str]:
    """A row with no sentence speaks of every head: each fragment of the
    method's ``## Inputs`` is carried by the prompt block -- a label of its
    own name, a directory line every dispatching row gives -- or shares a
    word with an entry of the row."""
    parts = [part for subject, _carrier in entries for part in _parts_of(subject)]
    problems: list[str] = []
    for fragment in ctx.fragments:
        labelled = any(_has(fragment, label) for label in ctx.labels)
        directory = False
        if ctx.skill == "author":
            found = _DIRECTORY_HEAD.fullmatch(fragment.strip())
            if found and (found.group(1).lower() == "project"
                          or found.group(1).lower() in ctx.lines):
                directory = True
        shared = any(
            re.search(rf"(?<![a-z0-9]){word}(?![a-z0-9])", fragment)
            for part in parts
            for word in re.findall(r"[a-z][a-z'-]{3,}", _norm(part))
        )
        if not (labelled or directory or shared):
            problems.append(
                f"methods/{method}.md: the required input {fragment!r} is carried by neither "
                "the prompt block nor its row"
            )
    return problems


def _walls_problems(method: str, dispatcher: str, entries: tuple[tuple[str, object], ...],
                    ) -> list[str]:
    """A carrier rooted in a ``<project dir>/.factory/`` directory names a
    root the dispatched agent's walls row may read, judged through the real
    hook entry once per (agent, directory), never by a typed answer. The
    roots come from ``_roots_of``, so every kind that has a root is judged
    (widen-skills-authoring-r5-C2-1)."""
    problems: list[str] = []
    for _subject, carrier in entries:
        for root in _roots_of(carrier):
            clean = root.replace("`", "")
            if not clean.lower().startswith("<project dir>/.factory/"):
                continue
            rel = clean[len("<project dir>/"):]
            agent = _REVIEW_AGENTS.get(method) or min(_dispatch_agents(method) or {"adversary"})
            if not _walls_allow(agent, rel):
                problems.append(
                    f"methods/{method}.md: the Glob root {root}, which the {agent}'s "
                    "walls row may not read"
                )
    return problems


def _entry_rule(method: str, ctx: _Ctx, subject: str, carrier: object) -> list[str]:
    """The one typed rule of a kind, called through the module's names so the
    loudness test can silence each alone."""
    if isinstance(carrier, Label):
        return _label_rule(method, ctx, subject, carrier)
    if isinstance(carrier, Glob):
        return _glob_rule(method, ctx, subject, carrier)
    if isinstance(carrier, TaskWords):
        return _task_rule(method, ctx, subject, carrier)
    if isinstance(carrier, ContractGlob):
        return _contract_rule(method, ctx, subject, carrier)
    if isinstance(carrier, None_):
        return _none_rule(method, ctx, subject, carrier)
    if isinstance(carrier, DeclaredNone):
        return _declared_rule(method, ctx, subject, carrier)
    if isinstance(carrier, NoneUnless):
        return _unless_rule(method, ctx, subject, carrier)
    if isinstance(carrier, FirstEmpty):
        return _first_empty_rule(method, ctx, subject, carrier)
    if isinstance(carrier, Relation):
        return _relation_form_rule(method, ctx, subject, carrier)
    if isinstance(carrier, Command):
        return _command_rule(method, ctx, subject, carrier)
    if isinstance(carrier, Loop):
        return _loop_rule(method, ctx, subject, carrier)
    if isinstance(carrier, Owns):
        return _owns_rule(method, ctx, subject, carrier)
    if isinstance(carrier, TaskWordsGlob):
        return _taskglob_rule(method, ctx, subject, carrier)
    if isinstance(carrier, TaskWordsFound):
        return _taskfound_rule(method, ctx, subject, carrier)
    if isinstance(carrier, TaskWordsNone):
        return _taskwordsnone_rule(method, ctx, subject, carrier)
    return [f"methods/{method}.md: the carrier {carrier!r} is of no kind"]


def method_dispatch_problems(plugin: Path = PLUGIN) -> list[str]:
    """l7: for every method the two skill files' tables dispatch, one row in
    ``ON_DEMAND_ROWS``, whose rendering is the method's ``## Inputs``
    on-demand sentence byte for byte; a row with no sentence holds only
    entries the prompt block delivers, and speaks of every head. The kinds
    are a closed set, each with its typed rule; a review sentence's Glob
    clauses root where the dispatched agent's walls row may read."""
    from vsdd.cli.dispatch import commands as registered_commands

    problems: list[str] = []
    dispatched = _dispatched_methods(plugin)
    if not dispatched:
        return ["the skill tables dispatch no method"]
    registered = registered_commands()
    lines = _directory_line_pairs(_body_of(plugin, "author", []))
    for method, dispatcher in sorted(dispatched.items()):
        inputs = _inputs_section(plugin, method)
        if not inputs:
            problems.append(f"methods/{method}.md: no ## Inputs")
            continue
        entries = ON_DEMAND_ROWS.get(method)
        if entries is None:
            problems.append(f"methods/{method}.md: the dispatch holds no row")
            continue
        ctx = _ctx_of(method, dispatcher, inputs, lines, registered)
        sentences = [
            line.strip()
            for line in inputs.split("\n")
            if line.strip().startswith("On an on-demand ")
        ]
        if len(sentences) > 1:
            problems.append(
                f"methods/{method}.md: holds {len(sentences)} on-demand sentences"
            )
        sentence = sentences[0] if sentences else ""
        if not entries:
            if sentence:
                problems.append(
                    f"methods/{method}.md: holds an on-demand sentence, needs none"
                )
            else:
                problems += _delivery_rule(method, ctx, entries, sentence)
                problems += _coverage_rule(method, ctx, entries)
            continue
        if sentence:
            rendered = _render_sentence(ctx, entries)
            if sentence != rendered:
                problems.append(
                    f"methods/{method}.md: the on-demand sentence is not the row's rendering: "
                    f"the file holds {sentence!r}, the row renders {rendered!r}"
                )
        else:
            problems += _delivery_rule(method, ctx, entries, sentence)
            problems += _coverage_rule(method, ctx, entries)
        for subject, carrier in entries:
            if not _head_known(ctx, subject):
                problems.append(f"methods/{method}.md: the head {subject!r} is no head of ## Inputs")
            problems += _entry_rule(method, ctx, subject, carrier)
        problems += _relation_rule(method, entries)
        if dispatcher == "review":
            problems += _scope_pair_rule(method, ctx, entries)
        problems += _walls_problems(method, dispatcher, entries)
    return problems

# ---------------------------------------------------------------------------
# the brief skeleton


def test_directory_line_parse(tmp_path, monkeypatch):
    """The paragraph's own parse keeps its first group (widen-skills-authoring-
    r3-C2-1): every architect type carries the Architecture line, a row
    carrying an input by the Architecture directory line is lawful where the
    parse gives it, and the agents the paragraph gives none hold no key."""
    lines = _directory_line_pairs(_body_of(PLUGIN, "author", []))
    architect_types = [
        t for types, agent, _ms in S.AUTHOR_TYPES if agent == "architect" for t in types
    ]
    assert len(architect_types) == 6, architect_types
    for t in architect_types:
        assert lines.get(("architect", t)) == frozenset({"Architecture"}), (t, lines.get(("architect", t)))
    assert ("codebase-analyzer", "") not in lines
    assert ("researcher", "") not in lines
    # A row of architecture whose none-entries become the Architecture
    # directory line's: lawful, because the parse gives the architect the
    # line -- the rendering is written, so equality holds and the row rules
    # have their say.
    entries = (
        ("the product spec paths", Glob(root="the project directory line's .factory/specs/product/")),
        ("the scope", TaskWords(default="`full`")),
        ("the architecture directory", Label(name="the Architecture directory line")),
    )
    plugin = _scratch(tmp_path / "arch-line")
    path = plugin / "methods" / "architecture.md"
    shipped = path.read_text(encoding="utf-8")
    rendered = _render_sentence(_ctx_for(plugin, "architecture"), entries)
    assert shipped != rendered
    path.write_text(
        shipped.replace(
            _render_sentence(_ctx_for(plugin, "architecture"),
                             ON_DEMAND_ROWS["architecture"]), rendered, 1),
        encoding="utf-8",
    )
    with monkeypatch.context() as m:
        m.setitem(ON_DEMAND_ROWS, "architecture", entries)
        named = method_dispatch_problems(plugin)
    path.write_text(shipped, encoding="utf-8")
    assert not any("methods/architecture.md" in p for p in named), named
    # Where the parse gives no line -- the analysis directory, which the
    # architect's rows do not carry -- the same carrier is named.
    entries = (
        ("the product spec paths", Glob(root="the project directory line's .factory/specs/product/")),
        ("the scope", TaskWords(default="`full`")),
        ("the analysis directory", Label(name="the Architecture directory line")),
    )
    plugin = _scratch(tmp_path / "arch-line-refused")
    path = plugin / "methods" / "architecture.md"
    shipped = path.read_text(encoding="utf-8")
    path.write_text(
        shipped.replace(
            _render_sentence(_ctx_for(plugin, "architecture"),
                             ON_DEMAND_ROWS["architecture"]),
            _render_sentence(_ctx_for(plugin, "architecture"), entries), 1),
        encoding="utf-8",
    )
    with monkeypatch.context() as m:
        m.setitem(ON_DEMAND_ROWS, "architecture", entries)
        named = method_dispatch_problems(plugin)
    assert any("methods/architecture.md" in p and "which names the analysis directory" in p for p in named), named


def test_template_brief_headings():
    """The brief skeleton names every heading the skill's step 5 settles with
    the person, ``In:`` and ``Out:`` under Scope and ``## Notes``."""
    text = (PLUGIN / "templates" / "brief.md").read_text(encoding="utf-8")
    for heading in (*S.BRIEF_HEADINGS, "## Notes"):
        assert heading in text, heading
    assert "In:" in text and "Out:" in text


# ---------------------------------------------------------------------------
# every check is loud: each break applied in a scratch copy of the tree


def _scratch(tmp_path: Path) -> Path:
    """A scratch plugin tree: the unit's four skill folders, beside the
    agents and methods the tables' tie check reads."""
    plugin = tmp_path / "plugins" / "vsdd-factory"
    for name in S.NAMES:
        shutil.copytree(PLUGIN / "skills" / name, plugin / "skills" / name)
    shutil.copytree(PLUGIN / "agents", plugin / "agents")
    shutil.copytree(PLUGIN / "methods", plugin / "methods")
    return plugin


def _text_of(plugin: Path, name: str) -> str:
    return (plugin / "skills" / name / "SKILL.md").read_text(encoding="utf-8")


def _write(plugin: Path, name: str, text: str) -> None:
    (plugin / "skills" / name / "SKILL.md").write_text(text, encoding="utf-8")


def _named_by(plugin: Path) -> dict[str, list[str]]:
    """The seven checks' problems for one scratch tree, keyed ``l1`` to
    ``l7``, the silent ones left out: the map a generated break must land in."""
    named: dict[str, list[str]] = {}
    for tag, check in (
        ("l1", frame_problems),
        ("l2", command_problems),
        ("l3", table_problems),
        ("l4", word_problems),
        ("l5", texts_problems),
        ("l6", corpus_problems),
        ("l7", method_dispatch_problems),
    ):
        problems = check(plugin)
        if problems:
            named[tag] = problems
    return named


def _pad_to(text: str, lines: int) -> str:
    """``text`` padded with filler lines to exactly ``lines`` lines."""
    body = text.rstrip("\n").split("\n")
    filler = ["Pad line for the line-count case."] * (lines - len(body))
    return "\n".join(body + filler) + "\n"


def _ctx_for(plugin: Path, method: str) -> _Ctx:
    """The context the row rules weigh for one method of a plugin tree, the
    dispatcher's own registered commands included."""
    from vsdd.cli.dispatch import commands as registered_commands

    return _ctx_of(
        method, _dispatched_methods(plugin)[method], _inputs_section(plugin, method),
        _directory_line_pairs(_body_of(plugin, "author", [])),
        registered_commands(),
    )


def test_checks_are_loud(tmp_path, monkeypatch):
    """Every break is named on a scratch copy. Besides the targeted breaks
    below, each named by the check that owns it, the generated loop drops
    every non-blank line of each shipped file in turn and every backticked
    span of every table cell in turn, and some check of l1 to l7 must name
    each."""
    # The baseline (WR-skills-authoring-C2-1): an unbroken scratch tree is
    # silent, so no break rides on a fault the tree already had.
    baseline = _named_by(_scratch(tmp_path / "baseline"))
    assert baseline == {}, baseline

    # l1: an allowed-tools key, and an untagged block.
    plugin = _scratch(tmp_path / "allowed-tools")
    _write(plugin, "defer", _text_of(plugin, "defer").replace(
        "disable-model-invocation: true", "disable-model-invocation: true\nallowed-tools: Bash", 1))
    assert any("frontmatter keys" in p for p in frame_problems(plugin))
    plugin = _scratch(tmp_path / "untagged")
    _write(plugin, "review", _text_of(plugin, "review").replace("```sh\nvsdd review prepare", "```\nvsdd review prepare", 1))
    problems = frame_problems(plugin)
    assert any("0 sh blocks" in p or "sh blocks" in p for p in problems), problems

    # l1, F-g: a plugin variable in every spelling -- braced, defaulted, bare.
    for index, spelled in enumerate(
        ("${CLAUDE_PLUGIN_ROOT}", "${CLAUDE_PLUGIN_ROOT:-.}", "$CLAUDE_PLUGIN_ROOT")
    ):
        plugin = _scratch(tmp_path / f"var-{index}")
        _write(plugin, "defer", _text_of(plugin, "defer").replace(
            "Run one line of this block.", f"Read {spelled} first.\n\nRun one line of this block.", 1))
        problems = frame_problems(plugin)
        assert any("variable" in p for p in problems), (spelled, problems)

    # l3, the conform mapping's exclusions (WR-skills-authoring-4): an
    # exclusion dropped from a path cell is named by l3 -- the row without
    # its `but` exclusion is not the constant's row.
    plugin = _scratch(tmp_path / "conform-exclusion")
    _write(plugin, "author", _text_of(plugin, "author").replace(
        "| `holdout/` but `evaluations/` | `product-owner` |",
        "| `holdout/` | `product-owner` |", 1))
    problems = table_problems(plugin)
    assert any("conform table" in p for p in problems), problems
    plugin = _scratch(tmp_path / "conform-exclusion-2")
    _write(plugin, "author", _text_of(plugin, "author").replace(
        "| `research/` but `inputs/` | `researcher` |",
        "| `research/` | `researcher` |", 1))
    problems = table_problems(plugin)
    assert any("conform table" in p for p in problems), problems

    # l3, the conform row's shape (WR-skills-authoring-C1-2): a fourth cell,
    # a path cell with no backticked span and an agentless row whose route is
    # dropped are each named by their own message.
    plugin = _scratch(tmp_path / "conform-fourth")
    _write(plugin, "author", _text_of(plugin, "author").replace(
        "| `analysis/` | `codebase-analyzer` | `ingest-deepen` (`methods/ingest-deepen.md`) |",
        "| `analysis/` | `codebase-analyzer` | `ingest-deepen` (`methods/ingest-deepen.md`) | `extra` |",
        1))
    problems = table_problems(plugin)
    assert any("a conform row of 4 cells" in p for p in problems), problems
    plugin = _scratch(tmp_path / "conform-plain-path")
    _write(plugin, "author", _text_of(plugin, "author").replace(
        "| `stories/` | `story-writer` |", "| stories/ | `story-writer` |", 1))
    problems = table_problems(plugin)
    assert any("conform path cell" in p for p in problems), problems
    plugin = _scratch(tmp_path / "conform-route")
    _write(plugin, "author", _text_of(plugin, "author").replace(
        "| `specs/product/brief.md` | none | route `/vsdd-factory:brief` |",
        "| `specs/product/brief.md` | none | route |", 1))
    problems = table_problems(plugin)
    assert any("names no route" in p for p in problems), problems

    # l3: the conform table's rows are held to the constant: a prefix sent to
    # another row, and a dropped row, are each named.
    plugin = _scratch(tmp_path / "conform-prefix")
    _write(plugin, "author", _text_of(plugin, "author").replace(
        "| `specs/ux/design-system/` | `ux-designer` | `design-system` (`methods/design-system.md`) |",
        "| `specs/ux/design-system/` | `story-writer` | `story` (`methods/story.md`) |", 1))
    problems = table_problems(plugin)
    assert any("conform table" in p for p in problems), problems
    plugin = _scratch(tmp_path / "conform-row")
    _write(plugin, "author", _text_of(plugin, "author").replace(
        "| `analysis/` | `codebase-analyzer` | `ingest-deepen` (`methods/ingest-deepen.md`) |\n",
        "", 1))
    problems = table_problems(plugin)
    assert any("conform table" in p for p in problems), problems

    # l2: double quotes round a value, a -C line and an unknown span after
    # the block are each named.
    plugin = _scratch(tmp_path / "dq")
    _write(plugin, "defer", _text_of(plugin, "defer").replace(
        "vsdd defer list --json", 'vsdd defer add --title "x" --json', 1))
    assert any("double quotes" in p for p in command_problems(plugin))
    plugin = _scratch(tmp_path / "dashc")
    _write(plugin, "brief", _text_of(plugin, "brief").replace(
        "vsdd status --json", "vsdd -C '<project dir>' status --json", 1))
    problems = command_problems(plugin)
    assert any("-C" in p or "not a bare vsdd call" in p for p in problems), problems
    plugin = _scratch(tmp_path / "nosuch")
    _write(plugin, "defer", _text_of(plugin, "defer").replace(
        "1. `add`:", "Never run `vsdd defer nosuch` here.\n\n1. `add`:", 1))
    assert any("defer nosuch" in p for p in command_problems(plugin))

    # l3: a misspelt method and a cell without its file are named.
    plugin = _scratch(tmp_path / "method")
    _write(plugin, "review", _text_of(plugin, "review").replace(
        "`review-specs` (`methods/review-specs.md`)", "`review-specs` (`methods/review-spec.md`)", 1))
    problems = table_problems(plugin)
    assert any("review-spec" in p and ("named for" in p or "absent" in p) for p in problems), problems

    # l4: a dead word and an unregistered route are named.
    plugin = _scratch(tmp_path / "words")
    _write(plugin, "defer", _text_of(plugin, "defer").replace(
        "1. `add`:", "Or run `vsdd survey story` first.\n\n1. `add`:", 1))
    problems = word_problems(plugin)
    assert any("survey" in p for p in problems), problems
    plugin = _scratch(tmp_path / "route")
    _write(plugin, "author", _text_of(plugin, "author").replace(
        "/vsdd-factory:feature", "/vsdd-factory:featrure", 1))
    assert any("featrure" in p for p in word_problems(plugin))

    # l4, the route check's own breaks (ORCH-41): a route no directory of the
    # tree ships is named, and a pending name gone from the table is named for
    # every file that carries it. Unwire the route check and each needle
    # vanishes, so the tree's route names exist because the check holds them.
    plugin = _scratch(tmp_path / "routes-status")
    _write(plugin, "review", _text_of(plugin, "review").replace(
        "Run one line of this block.",
        "Run one line of this block. The overview lives at `/vsdd-factory:status`.", 1))
    problems = word_problems(plugin)
    assert any(
        "vsdd-factory:status is no skill, workflow or agent of the tree and no pending name" in p
        for p in problems
    ), problems
    with monkeypatch.context() as m:
        m.setattr(sys.modules[__name__], "_route_problems", lambda plugin: [])
        assert not any(
            "is no skill, workflow or agent of the tree" in p for p in word_problems(plugin)
        )
    with monkeypatch.context() as m:
        m.setattr(sys.modules[__name__], "PENDING_ROUTES", {})
        problems = word_problems(plugin)
    for name in ("brief", "author"):
        assert any(
            f"skills/{name}/SKILL.md: vsdd-factory:feature is no skill, workflow or agent of "
            "the tree and no pending name" in p
            for p in problems
        ), (name, problems)

    # l4, the settle sentence's exemption (widen-skills-authoring-r4-C1-1):
    # `vsdd decide` is refused outside the one held sentence -- a scratch
    # brief that runs the decision itself is named, and the exemption is the
    # sentence's, not the body's: any wider exemption leaves this needle
    # unfound and this test failing.
    plugin = _scratch(tmp_path / "decide")
    _write(plugin, "brief", _text_of(plugin, "brief").replace(
        "## If something fails",
        "When the person says yes, run `vsdd decide <id> <choice>` for them.\n\n"
        "## If something fails", 1))
    problems = word_problems(plugin)
    assert any("holds the forbidden word 'vsdd decide'" in p for p in problems), problems

    # l6: a block line added with no corpus entry is named.
    plugin = _scratch(tmp_path / "extra")
    _write(plugin, "defer", _text_of(plugin, "defer").replace(
        "vsdd defer list --json", "vsdd defer list --json\nvsdd defer list --wide --json", 1))
    problems = corpus_problems(plugin) + command_problems(plugin)
    assert any("--wide" in p or "left over" in p or "not the constant" in p for p in problems), problems

    # l7, the row world: the on-demand sentence of one dispatched method
    # dropped is named for that method; a method whose row holds entries --
    # only those -- keeps its sentence. One scratch tree reused, the shipped
    # text written back after each break.
    plugin = _scratch(tmp_path / "method-sentences")
    for method in sorted(_dispatched_methods(PLUGIN)):
        ctx = _ctx_for(PLUGIN, method)
        if all(_block_delivers(ctx, c) for _s, c in ON_DEMAND_ROWS[method]):
            continue  # the row the prompt block fills alone: no sentence to drop
        path = plugin / "methods" / f"{method}.md"
        shipped = path.read_text(encoding="utf-8")
        path.write_text(
            "\n".join(
                line for line in shipped.split("\n") if not line.startswith("On an on-demand ")
            ),
            encoding="utf-8",
        )
        named = method_dispatch_problems(plugin)
        path.write_text(shipped, encoding="utf-8")
        assert any(f"methods/{method}.md" in problem for problem in named), (method, named)

    # l7, equality (a): a character changed in one method's sentence is named
    # with both texts. The five clause texts of widen-skills-authoring-r4-C1-2
    # that the old grammar let through unjudged are named the same way: not
    # one of them is a rendering, and the test says so once, here.
    plugin = _scratch(tmp_path / "l7-equality")
    path = plugin / "methods" / "security-review.md"
    shipped = path.read_text(encoding="utf-8")
    rendered = _render_sentence(_ctx_for(PLUGIN, "security-review"),
                                ON_DEMAND_ROWS["security-review"])
    assert "the story path is none;" in shipped  # r4-C2-1: the corrected row
    path.write_text(
        shipped.replace("the story path is none;", "the story path iz none;", 1),
        encoding="utf-8",
    )
    named = method_dispatch_problems(plugin)
    path.write_text(shipped, encoding="utf-8")
    assert any(
        "security-review.md" in p and "not the row's rendering" in p for p in named
    ), named
    for text in (
        "and the contract paths the Task line's paths;",
        "the story path is the Task line unless it stays blocked,",
        "the story path is the Tree root,",
        "none unless a path,",
        "those the scope touches",
    ):
        assert S.folded(text) not in S.folded(rendered), text

    # l7, a second on-demand sentence after the rendering is named
    # (widen-skills-authoring-r4-C1-2 part 5): equality reads one line, the
    # check counts them. The twin line is written inside ## Inputs, beside
    # the sentence it doubles.
    plugin = _scratch(tmp_path / "l7-two-sentences")
    path = plugin / "methods" / "security-review.md"
    shipped = path.read_text(encoding="utf-8")
    marker = "the claims to verify are none, as the prompt's last line declares."
    assert marker in shipped
    path.write_text(
        shipped.replace(marker, marker + "\n\nOn an on-demand review the claims to verify "
                        "are none, as the prompt's last line declares.", 1),
        encoding="utf-8")
    named = method_dispatch_problems(plugin)
    path.write_text(shipped, encoding="utf-8")
    assert any("holds 2 on-demand sentences" in p for p in named), named

    # l7, the row breaks: each alters one row and writes its rendering into
    # the scratch method file, so equality holds and the typed rule under
    # break has its say. Each is named by its rule's own words; the needle
    # vanishes when that one rule alone is silenced, and the method's
    # problems are then EMPTY -- the case is refused by that rule alone, so
    # the rule is measured (widen-skills-authoring-r4-C1-2 part 6).
    def _row_plugin(name, method, entries):
        plugin = _scratch(tmp_path / name)
        path = plugin / "methods" / f"{method}.md"
        shipped = path.read_text(encoding="utf-8")
        old = _render_sentence(_ctx_for(plugin, method), ON_DEMAND_ROWS[method])
        if old:
            path.write_text(
                shipped.replace(old, _render_sentence(_ctx_for(plugin, method), entries), 1),
                encoding="utf-8")
        return plugin

    def _row_named(plugin, method, entries, rule, needle, **kw):
        with monkeypatch.context() as m:
            m.setitem(ON_DEMAND_ROWS, method, entries)
            named = method_dispatch_problems(plugin)
        assert any(f"methods/{method}.md" in p and needle in p for p in named), (
            method, rule, needle, named)
        with monkeypatch.context() as m:
            m.setitem(ON_DEMAND_ROWS, method, entries)
            m.setattr(sys.modules[__name__], rule, kw.get("stub", lambda *a, **k: []))
            silenced = method_dispatch_problems(plugin)
        assert silenced == [], (method, rule, needle, silenced)

    # (b) a row whose label carries a head it is not paired with: security's
    # story path by the Scope -- the security lens's Scope is the whole tree,
    # and its cell pairs no input, so the label rule alone refuses it
    # (widen-skills-authoring-r4-C2-1, r4-C1-2 part 6).
    row = ON_DEMAND_ROWS["security-review"]
    entries = row[:2] + (("the story path", Label(name="the Scope")),) + row[3:]
    plugin = _row_plugin("l7-pairing", "security-review", entries)
    _row_named(plugin, "security-review", entries, "_label_rule", "against the lens pairing")

    # (c) none for an input a label carries: security-review's story path by
    # none stays lawful -- the shipped sentence says it -- and the code lens's
    # diff patch, which the Patch line carries, by none is named. The
    # relation entry goes with it, its own rule's business at the l7-touches
    # break below.
    row = ON_DEMAND_ROWS["review-story-diff"]
    entries = (("the diff patch", None_()),) + row[2:]
    plugin = _row_plugin("l7-none", "review-story-diff", entries)
    _row_named(plugin, "review-story-diff", entries, "_none_rule", "none carries")

    # (d) the contract Glob in an author row, and for a head that names no
    # contract, are each named.
    entries = (("the contract paths", ContractGlob()),
               ON_DEMAND_ROWS["holdout-scenarios"][1])
    plugin = _row_plugin("l7-contract-author", "holdout-scenarios", entries)
    _row_named(plugin, "holdout-scenarios", entries, "_contract_rule", "stands in an author row")
    entries = ON_DEMAND_ROWS["review-specs"] + (
        ("the review rules", ContractGlob(cites="the unit's files")),
    )
    plugin = _row_plugin("l7-contract-head", "review-specs", entries)
    _row_named(plugin, "review-specs", entries, "_contract_rule", "names no contract")

    # (e) a Glob root the dispatched agent's walls row refuses.
    row = ON_DEMAND_ROWS["review-stories"]
    entries = row[:2] + (("the module map", Glob(root="<project dir>/.factory/reviews")),) + row[3:]
    plugin = _row_plugin("l7-walls", "review-stories", entries)
    _row_named(plugin, "review-stories", entries, "_walls_problems", "may not read")

    # (f) none unless a condition ## Inputs does not state: the brief path's
    # entry states no condition at all, and the rule copies none.
    row = ON_DEMAND_ROWS["requirements"]
    entries = ("the brief path", NoneUnless()), row[1], row[2]
    plugin = _row_plugin("l7-unless", "requirements", entries)
    _row_named(plugin, "requirements", entries, "_unless_rule", "## Inputs states none")

    # (g) a relation to a head that stands later.
    row = ON_DEMAND_ROWS["review-extraction"]
    entries = (row[0], row[2], row[1], row[3])
    plugin = _row_plugin("l7-relation", "review-extraction", entries)
    _row_named(plugin, "review-extraction", entries, "_relation_rule", "stands no earlier")

    # (h) a command the dispatcher does not register, and a placeholder that
    # takes prose, are each named.
    row = ON_DEMAND_ROWS["docs"]
    entries = (("the story path", Command(text="vsdd nosuch <story id>", by_task=True)),) + row[1:]
    plugin = _row_plugin("l7-command", "docs", entries)
    _row_named(plugin, "docs", entries, "_command_rule", "is not a registered")
    entries = (("the story path", Command(text="vsdd -C <project dir> path <what the prose says>")),
               ) + row[1:]
    plugin = _row_plugin("l7-placeholder", "docs", entries)
    _row_named(plugin, "docs", entries, "_command_rule", "is of no closed set")

    # (i) a row with no sentence that holds one entry the prompt block does
    # not carry, and a row with no sentence that leaves a head of ## Inputs
    # unspoken of, are each named.
    row = ON_DEMAND_ROWS["decision-record"]
    entries = (("the choice to record, with its context and the alternatives weighed",
                Glob(root="the project directory line")),) + row[1:]
    plugin = _scratch(tmp_path / "l7-delivery")
    _row_named(plugin, "decision-record", entries, "_delivery_rule",
               "the prompt block does not carry")
    entries = ON_DEMAND_ROWS["decision-record"][1:]
    _row_named(plugin, "decision-record", entries, "_coverage_rule", "carried by neither")

    # The two branches the shipped rows leave unreached: a dispatched method
    # with no row at all, and a row emptied under a method that keeps its
    # sentence, are each named.
    plugin = _scratch(tmp_path / "l7-no-row")
    with monkeypatch.context() as m:
        m.delitem(ON_DEMAND_ROWS, "story")
        named = method_dispatch_problems(plugin)
    assert any("the dispatch holds no row" in p for p in named), named
    plugin = _scratch(tmp_path / "l7-empty-row")
    with monkeypatch.context() as m:
        m.setitem(ON_DEMAND_ROWS, "story", _row())
        named = method_dispatch_problems(plugin)
    assert any("holds an on-demand sentence, needs none" in p for p in named), named

    # l7, a carrier no review prompt label gives -- the Brief line -- and a
    # review row reaching for an author directory line, are each named by
    # their rule, the needle vanishing when the rule alone is silenced.
    row = ON_DEMAND_ROWS["review-specs"]
    entries = row[:2] + (("the brief", Label(name="the Brief line")),) + row[3:]
    plugin = _row_plugin("l7-label", "review-specs", entries)
    _row_named(plugin, "review-specs", entries, "_label_rule", "carries no input of its own name")
    row = ON_DEMAND_ROWS["review-system"]
    entries = row[:1] + (("the subsystem's architecture and properties",
                          Label(name="the Architecture directory line")),) + row[2:]
    plugin = _row_plugin("l7-dirline", "review-system", entries)
    _row_named(plugin, "review-system", entries, "_label_rule",
               "is no carrier of the review prompt block")

    # l7, one break a rule, the ten the ruling's first fix left unmeasured
    # (widen-skills-authoring-r4-C1-2 part 6), each a case its rule alone
    # refuses.
    row = ON_DEMAND_ROWS["review-specs"]
    entries = row[:2] + (("the banana list", row[2][1]),) + row[3:]
    plugin = _row_plugin("l7-head", "review-specs", entries)
    _row_named(plugin, "review-specs", entries, "_head_known", "is no head of ## Inputs",
               stub=lambda *a, **k: True)  # a boolean rule: silencing knows every head

    # Heads are read from the fragments alone (widen-skills-authoring-r4-C1-2
    # part (a)): 'required' and 'substitute' stand in the procedure sentence
    # "A required input that is missing means blocked, not a substitute" and
    # in no head, so a head made of them is refused by _head_known alone.
    row = ON_DEMAND_ROWS["review-specs"]
    entries = row[:3] + (("the required substitute", None_()),) + row[3:]
    plugin = _row_plugin("l7-head-procedure", "review-specs", entries)
    _row_named(plugin, "review-specs", entries, "_head_known", "is no head of ## Inputs",
               stub=lambda *a, **k: True)

    # none for the author's own directory: architecture's directory line
    # gives the architecture directory, so none is refused by _none_rule's
    # directory-line giver alone (widen-skills-authoring-r4-C1-2 part (c)).
    row = ON_DEMAND_ROWS["architecture"]
    entries = row + (("the architecture directory", None_()),)
    plugin = _row_plugin("l7-none-dirline", "architecture", entries)
    _row_named(plugin, "architecture", entries, "_none_rule", "which a directory line gives")

    row = ON_DEMAND_ROWS["review-specs"]
    entries = row[:2] + (("the brief", Glob(root="the brief")),) + row[3:]
    plugin = _row_plugin("l7-glob", "review-specs", entries)
    _row_named(plugin, "review-specs", entries, "_glob_rule",
               "is no label, directory line or state directory")

    row = ON_DEMAND_ROWS["review-extraction"]
    entries = row[:1] + (("the module's analysis file",
                          Glob(root="`<project dir>/.factory/specs`")),) + row[2:]
    plugin = _row_plugin("l7-scope-pair", "review-extraction", entries)
    _row_named(plugin, "review-extraction", entries, "_scope_pair_rule", "is not named by")

    row = ON_DEMAND_ROWS["review-extraction"]
    entries = row[:2] + (("the source paths",
                          Relation(form="implies", target="the module's analysis file")),) + row[3:]
    plugin = _row_plugin("l7-relation-form", "review-extraction", entries)
    _row_named(plugin, "review-extraction", entries, "_relation_form_rule", "is of no fixed form")

    row = ON_DEMAND_ROWS["review-stories"]
    entries = row[:2] + (("the module map", DeclaredNone()),) + row[3:]
    plugin = _row_plugin("l7-declared", "review-stories", entries)
    _row_named(plugin, "review-stories", entries, "_declared_rule",
               "is not declared by the prompt's last line")

    row = ON_DEMAND_ROWS["security-review"]
    entries = row[:4] + (("the claims to verify", FirstEmpty()),)
    plugin = _row_plugin("l7-first-empty", "security-review", entries)
    _row_named(plugin, "security-review", entries, "_first_empty_rule",
               "empty on a first run, and ## Inputs says")

    row = ON_DEMAND_ROWS["architecture"]
    entries = row[:1] + (("the scope", TaskWords(default="`sparse`")),) + row[2:]
    plugin = _row_plugin("l7-task", "architecture", entries)
    _row_named(plugin, "architecture", entries, "_task_rule", "is no word of ## Inputs")

    row = ON_DEMAND_ROWS["docs"]
    entries = row[:2] + (("the documentation paths of the story's unit and the conventions file",
                          TaskWordsGlob(root="the project directory line", quote="widgets")),)
    plugin = _row_plugin("l7-taskglob", "docs", entries)
    _row_named(plugin, "docs", entries, "_taskglob_rule", "is none of ## Inputs's")

    row = ON_DEMAND_ROWS["holdout-scenarios"]
    entries = (("the contract paths", Loop()),
               ("the scenario loop's findings and claims",
                Glob(root="the project directory line")))
    plugin = _row_plugin("l7-loop", "holdout-scenarios", entries)
    _row_named(plugin, "holdout-scenarios", entries, "_loop_rule", "names no scenario loop")

    row = ON_DEMAND_ROWS["research"]
    entries = row[:2] + (("the paths of earlier research and of collected inputs", Owns()),)
    plugin = _row_plugin("l7-owns", "research", entries)
    _row_named(plugin, "research", entries, "_owns_rule", "names no report kind")

    # l7, the kinds the source-restoring transcriptions brought
    # (widen-skills-authoring-r5-C1-1), each with its break.
    row = ON_DEMAND_ROWS["spec-delta"]
    entries = row[:2] + (("the delta it carries",
                          TaskWordsFound(root="the Product spec directory line",
                                         quote="widgets")),)
    plugin = _row_plugin("l7-taskfound", "spec-delta", entries)
    _row_named(plugin, "spec-delta", entries, "_taskfound_rule",
               "is not the one _TASKFOUND_QUOTES gives")

    row = ON_DEMAND_ROWS["domain-spec"]
    entries = row[:1] + (("the research paths", TaskWordsNone()),) + row[2:]
    plugin = _row_plugin("l7-taskwordsnone", "domain-spec", entries)
    _row_named(plugin, "domain-spec", entries, "_taskwordsnone_rule",
               "## Inputs states no condition of it")

    # l7, the refusal branches the close-out measured silent under no rule
    # but their own (widen-skills-authoring-r4-C1-2, a break for each refusal
    # branch; r5-C2-1's three): each is a case its one rule refuses, the
    # problems empty when that rule alone is silenced.
    row = ON_DEMAND_ROWS["story"]
    entries = ((row[0][0], TaskWordsFound(root="`<project dir>/.factory/holdout`",
                                          quote="epic and the contracts")),) + row[1:]
    plugin = _row_plugin("l7-taskfound-walls", "story", entries)
    _row_named(plugin, "story", entries, "_walls_problems", "may not read")
    entries = ((row[0][0], TaskWordsFound(root="the Stories directory line",
                                          quote="epic, or every story file there is,")),) + row[1:]
    plugin = _row_plugin("l7-taskfound-prose", "story", entries)
    _row_named(plugin, "story", entries, "_taskfound_rule", "is not the one _TASKFOUND_QUOTES gives")
    row = ON_DEMAND_ROWS["review-stories"]
    entries = row[:2] + (("the module map",
                          TaskWordsFound(root="`<project dir>/.factory/specs`",
                                         quote="epic and the contracts")),) + row[3:]
    plugin = _row_plugin("l7-taskfound-review", "review-stories", entries)
    _row_named(plugin, "review-stories", entries, "_taskfound_rule", "stand in a review row")
    entries = row[:2] + (("the module map",
                          TaskWordsGlob(root="`<project dir>/.factory/specs`", quote="widgets")),)
    plugin = _row_plugin("l7-taskglob-review", "review-stories", entries)
    _row_named(plugin, "review-stories", entries, "_taskglob_rule", "stand in a review row")
    entries = row[:2] + (("the module map", TaskWords()),) + row[3:]
    plugin = _row_plugin("l7-task-review", "review-stories", entries)
    _row_named(plugin, "review-stories", entries, "_task_rule", "stand in a review row")
    row = ON_DEMAND_ROWS["review-specs"]
    entries = row[:2] + (("the brief", Label(name="the Brief")),) + row[3:]
    plugin = _row_plugin("l7-label-block", "review-specs", entries)
    _row_named(plugin, "review-specs", entries, "_label_rule",
               "is no label of the review prompt block")
    entries = row[:2] + (("the brief", Glob(root="`<project dir>/.factory/specs`",
                                            tail="Brief.md")),) + row[3:]
    plugin = _row_plugin("l7-tail", "review-specs", entries)
    _row_named(plugin, "review-specs", entries, "_root_rule", "is no path tail")
    entries = row[:1] + (("the contracts of the unit", Glob(root="the Scope")),) + row[2:]
    plugin = _row_plugin("l7-root-pairing", "review-specs", entries)
    _row_named(plugin, "review-specs", entries, "_root_rule", "against the lens pairing")
    entries = row[1:]
    plugin = _row_plugin("l7-pair-entry", "review-specs", entries)
    _row_named(plugin, "review-specs", entries, "_scope_pair_rule", "has no entry")
    row = ON_DEMAND_ROWS["review-system"]
    entries = row[:1] + (("the subsystem's architecture and properties",
                          Glob(root="the Architecture directory line")),) + row[2:]
    plugin = _row_plugin("l7-root-review-block", "review-system", entries)
    _row_named(plugin, "review-system", entries, "_root_rule",
               "is no root the review prompt block gives")
    row = ON_DEMAND_ROWS["review-story-diff"]
    entries = row[:1] + (("the changed files",
                          Relation(form="cites", target="the diff patch")),) + row[2:]
    plugin = _row_plugin("l7-cites-noglob", "review-story-diff", entries)
    _row_named(plugin, "review-story-diff", entries, "_relation_rule", "cites a head no Glob found")
    row = ON_DEMAND_ROWS["architecture"]
    entries = row[:1] + (("the scope", Glob(root="the Research directory line")),) + row[2:]
    plugin = _row_plugin("l7-root-author", "architecture", entries)
    _row_named(plugin, "architecture", entries, "_root_rule",
               "which the skill gives no row that dispatches it")
    entries = row[:1] + (("the scope", Label(name="the Analysis directory line")),) + row[2:]
    plugin = _row_plugin("l7-dirline-author", "architecture", entries)
    _row_named(plugin, "architecture", entries, "_label_rule",
               "which the skill gives no row that dispatches it")
    row = ON_DEMAND_ROWS["docs"]
    entries = row[:1] + (("the scope", TaskWords(noun="widget")),) + row[2:]
    plugin = _row_plugin("l7-noun", "docs", entries)
    _row_named(plugin, "docs", entries, "_task_rule", "is of no closed table")
    row = ON_DEMAND_ROWS["review-diff"]
    entries = (("the claims of the items", DeclaredNone()),)
    plugin = _row_plugin("l7-declared-nohead", "review-diff", entries)
    _row_named(plugin, "review-diff", entries, "_declared_rule", "is no head of ## Inputs")

    # l7, the row's shape (widen-skills-authoring-r5-C1-2, cases 1 and 3): a
    # head twice in one row, and a touches relation to a head no Patch
    # carries, are each named by the relation rule.
    row = ON_DEMAND_ROWS["review-specs"]
    entries = row[:3] + (("the brief", Glob(root="`<project dir>/.factory/specs`")),) + row[4:]
    plugin = _row_plugin("l7-twice", "review-specs", entries)
    _row_named(plugin, "review-specs", entries, "_relation_rule", "stands twice in the row")
    row = ON_DEMAND_ROWS["review-story-diff"]
    entries = row[:1] + (("the changed files",
                          Relation(form="touches", target="the story path")),) + row[2:]
    plugin = _row_plugin("l7-touches", "review-story-diff", entries)
    _row_named(plugin, "review-story-diff", entries, "_relation_rule",
               "touches a head the Patch does not carry")

    # l5, the rules the typed runs named (ORCH-42, ORCH-41): the refused-line
    # sentence dropped from one file, and the settle sentence replaced by its
    # old text, are each named.
    plugin = _scratch(tmp_path / "typed-rules")
    _write(plugin, "review", _text_of(plugin, "review").replace(
        S.BLOCKED_REPLY, "A refused line is tried again another way.", 1))
    problems = texts_problems(plugin)
    assert any("the sentence is not word for word" in p for p in problems), problems
    _write(plugin, "review", _text_of(plugin, "review").replace(
        S.DECIDE, "Settling a decision is the person's: give them the command, never run it.", 1))
    problems = texts_problems(plugin)
    assert any("the sentence is not word for word" in p for p in problems), problems

    # The generated loop, one rule under one check: every non-blank line of
    # each shipped file dropped in turn, and every backticked span of every
    # table cell dropped in turn, and some check of l1 to l7 must name each --
    # so a test of a skill's line fails when the line is dropped from the
    # file. Where a check of the older, narrower list owned a break by name,
    # it still does: a sentence line or a prompt line is l5's to name, a
    # block line l2's. One scratch tree serves the whole loop
    # (WR-skills-authoring-C2-2): the broken text is written, the checks read
    # it, the shipped text is written back.
    originals = {name: _text_of(PLUGIN, name) for name in S.NAMES}
    trees_before = sum(1 for p in tmp_path.iterdir() if (p / "plugins").is_dir())
    plugin = _scratch(tmp_path / "generated")
    for name in S.NAMES:
        lines = originals[name].split("\n")
        sentences = {S.folded(sentence) for sentence in S.SENTENCES[name]}
        block_lines = {S.folded(line) for line in S.BLOCK_LINES[name]}
        prompt_lines = {S.folded(line) for line in S.PROMPT_BLOCKS.get(name, ())}
        for index, line in enumerate(lines):
            if not line.strip():
                continue
            _write(plugin, name, "\n".join(lines[:index] + lines[index + 1:]))
            named = _named_by(plugin)
            _write(plugin, name, originals[name])
            assert named, (name, index, line)
            folded_line = S.folded(line)
            if folded_line in sentences or folded_line in prompt_lines:
                assert "l5" in named, (name, index, line)
            if folded_line in block_lines:
                assert "l2" in named, (name, index, line)
        for row_at, row_line in enumerate(lines):
            if not row_line.lstrip().startswith("|"):
                continue
            cells = row_line.strip().strip("|").split("|")
            for cell_at, cell in enumerate(cells):
                for span_at, span in enumerate(sorted(set(re.findall(r"`([^`]+)`", cell)))):
                    rebuilt = "|" + "|".join(
                        cells[:cell_at] + [cell.replace(f"`{span}`", "", 1)] + cells[cell_at + 1:]
                    ) + "|"
                    mod = list(lines)
                    mod[row_at] = rebuilt
                    _write(plugin, name, "\n".join(mod))
                    named = _named_by(plugin)
                    _write(plugin, name, originals[name])
                    assert named, (name, row_at, cell_at, span, row_line)
    trees_after = sum(1 for p in tmp_path.iterdir() if (p / "plugins").is_dir())
    assert trees_after - trees_before == 1, (trees_before, trees_after)


#: The sources the sentences at 73dd43a8 state, one kind an entry in the
#: row's order (widen-skills-authoring-r5-C1-1): the differential held below,
#: so no later fix may quietly move an input's source. The deviations from
#: the base kinds are this round's ruled and named ones, each commented at
#: its method.
_BASE_SOURCES: dict[str, tuple[type, ...]] = {
    "review-specs": (Glob, ContractGlob, Glob, DeclaredNone),
    "review-stories": (Glob, ContractGlob, Glob, DeclaredNone),
    # base: the diff patch unnamed (the Patch line carries it), the relation
    # aimed at the patch; the entry names that head in the row so the
    # relation targets a row head -- the source, the Patch line, is one.
    "review-story-diff": (Label, Relation, Label, ContractGlob, FirstEmpty, DeclaredNone),
    "review-system": (Label, Glob, ContractGlob, DeclaredNone),
    "review-extraction": (Label, Glob, Relation, DeclaredNone),
    "review-diff": (DeclaredNone,),
    # base: one joined conditional over scanner output and test output, and
    # the story path by the Scope; the ruled corrections (r4-C2-1; r4-C1-2
    # part 1, ## Inputs hanging "when a path is given" on the test output
    # alone) make it none, none unless, none.
    "security-review": (None_, NoneUnless, None_, ContractGlob, DeclaredNone),
    "ui-review": (Glob, DeclaredNone),
    # base: DeclaredNone over the joined trio; the ruling of 2026-11-30 on
    # widen-skills-authoring-r5-C2-2 accepts the conditional sources as
    # built: the prompt's last line declares the delta record alone, so
    # NoneUnless keeps the method's own conditions for all three heads.
    "architecture": (Glob, TaskWords, NoneUnless, NoneUnless),
    "data-model": (Glob,),
    "requirements": (Glob, Glob, TaskWordsNone),
    "spec-delta": (None_, TaskWords, TaskWordsFound),
    "domain-spec": (Glob, Glob, TaskWordsNone),
    "holdout-scenarios": (Glob, Loop),
    "story": (TaskWordsFound, DeclaredNone),
    "ux-spec": (Glob, Glob),
    "design-system": (Glob, Glob),
    "docs": (Command, TaskWords, TaskWordsGlob),
    "research": (TaskWords, Owns, Glob),
    "ingest-deepen": (Label, TaskWords, TaskWords, Glob, TaskWords),
}


def test_rows_hold_the_sources_the_base_sentences_state():
    """Every row keeps the sources the sentences at 73dd43a8 stated,
    entry for entry in the row's order (widen-skills-authoring-r5-C1-1),
    security-review's story path the one corrected source and the other
    deviations the comments name. The ruling of 2026-11-30 on
    widen-skills-authoring-r5-C2-2 accepts architecture's conditional
    sources as built -- the prompt's last line declares the delta record
    alone -- and security-review's scanner output paths as ``none`` with
    the test output ``none unless``, the method giving the scanner outputs
    no condition."""
    lines = _directory_line_pairs(_body_of(PLUGIN, "author", []))
    dispatched = _dispatched_methods(PLUGIN)
    sentenced = set()
    for method, entries in ON_DEMAND_ROWS.items():
        ctx = _ctx_of(method, dispatched[method], _inputs_section(PLUGIN, method), lines, {})
        if entries and not all(_block_delivers(ctx, c) for _s, c in entries):
            sentenced.add(method)
    assert set(_BASE_SOURCES) == sentenced, "the table holds one entry a sentenced row"
    for method, expected in _BASE_SOURCES.items():
        got = tuple(type(carrier).__name__ for _s, carrier in ON_DEMAND_ROWS[method])
        assert got == tuple(kind.__name__ for kind in expected), (method, got, expected)


def test_approval_clauses_match_the_gate(tmp_path):
    """The approval clause of each Rules section names exactly the command
    words the full-registry gate answers ``ask`` for, as the main session at
    ``permission_mode default`` (widen-skills-authoring-r4-C1-3); the breaks
    drop `checkpoint brief` from brief's clause and add a block line the
    gate answers ``ask`` for, and each is named (widen-skills-authoring-
    r4-C2-2 for the second)."""
    assert _approval_clause_problems() == []
    plugin = _scratch(tmp_path / "ask")
    _write(plugin, "brief", _text_of(plugin, "brief").replace(
        "Unless the scope allows the call, the `new brief` and `checkpoint brief` lines make the "
        "platform ask for the person's approval; run them without asking for that approval "
        "yourself.",
        "The `new brief` line asks for the person's approval.", 1))
    problems = _approval_clause_problems(plugin)
    assert any("approval clause" in p and "checkpoint brief" in p for p in problems), problems
    # A scratch brief whose block gains `vsdd defer list --json`: the gate
    # answers ``ask`` for it, the shipped clause does not name it, and the
    # check -- judging the tree under check's own lines, not the shipped
    # file's -- names it (widen-skills-authoring-r4-C2-2).
    plugin = _scratch(tmp_path / "ask-extra")
    _write(plugin, "brief", _text_of(plugin, "brief").replace(
        "vsdd checkpoint brief --json", "vsdd checkpoint brief --json\nvsdd defer list --json", 1))
    problems = _approval_clause_problems(plugin)
    assert any(
        "approval clause" in p and "the gate asks checkpoint brief, defer list, new brief" in p
        for p in problems
    ), problems


def test_walls_project_cleans_its_tmpdir(tmp_path, monkeypatch):
    """The project of ``_walls_project`` is made under a directory that is
    removed: a python -B subprocess with ``TMPDIR`` at a fresh tmp_path calls
    ``_walls_project()``, exits, and leaves the directory empty
    (widen-skills-authoring-r4-C2-3); with the cleanup dropped the directory
    stays and the test fails."""
    code = (
        "import sys;"
        f"sys.path.insert(0, {str(NEXT / 'plugins' / 'vsdd-factory' / 'py')!r});"
        f"sys.path.insert(0, {str(NEXT)!r});"
        "from tests.lint import test_skills_authoring_files as L;"
    )
    env = {**os.environ, "TMPDIR": str(tmp_path), "PYTHONDONTWRITEBYTECODE": "1"}

    def run(snippet):
        return subprocess.run(
            [sys.executable, "-B", "-c", code + snippet + "print(L._walls_project())"],
            cwd=NEXT, env=env, capture_output=True, text=True, timeout=600,
        )

    proc = run("")
    assert proc.returncode == 0, proc.stderr
    assert list(tmp_path.iterdir()) == [], list(tmp_path.iterdir())
    # The break: the cleanup line dropped, the directory stays and the test
    # fails. The stub replays the maker without its cleanup registration.
    dirty = tmp_path.parent / "walls-left-behind"
    dirty.mkdir()
    env_dirty = {**os.environ, "TMPDIR": str(dirty), "PYTHONDONTWRITEBYTECODE": "1"}
    proc = subprocess.run(
        [sys.executable, "-B", "-c", code + "L._walls_cleanup = lambda tmp: None;"
         "L._WALLS_PROJECT = None" + ";print(L._walls_project())" + ""],
        cwd=NEXT, env=env_dirty, capture_output=True, text=True, timeout=600,
    )
    assert proc.returncode == 0, proc.stderr
    assert list(dirty.iterdir()) != [], list(dirty.iterdir())
    shutil.rmtree(dirty)


def test_frame_is_loud(tmp_path):
    """l1's own guards, on synthetic files: the line cap, the folder's name,
    a Markdown link, a skills/ path and a second file in the folder are each
    named; 150 lines pass."""
    roster = load_roster(NEXT / "tests" / "lint" / "roster.toml")
    base = (PLUGIN / "skills" / "defer" / "SKILL.md").read_text(encoding="utf-8")

    # 150 lines pass the cap; 151 lines are named.
    assert not any(
        "over the roster" in p for p in S.frame_problems("defer", _pad_to(base, 150), roster)
    ), "the 150-line file must pass"
    problems = S.frame_problems("defer", _pad_to(base, 151), roster)
    assert any("151 lines, over the roster's 150" in p for p in problems), problems

    # A wrong frontmatter name is named.
    plugin = _scratch(tmp_path / "wrong-name")
    _write(plugin, "defer", _text_of(plugin, "defer").replace("name: defer", "name: notdefer", 1))
    assert any("not the folder's" in p for p in frame_problems(plugin))

    # A Markdown link and a skills/ path are each named.
    plugin = _scratch(tmp_path / "link")
    _write(plugin, "defer", _text_of(plugin, "defer").replace(
        "1. `add`:", "See [the guide](elsewhere.md) first.\n\n1. `add`:", 1))
    assert any("Markdown link" in p for p in frame_problems(plugin))
    plugin = _scratch(tmp_path / "skills-path")
    _write(plugin, "defer", _text_of(plugin, "defer").replace(
        "1. `add`:", "Read skills/defer/notes.md first.\n\n1. `add`:", 1))
    assert any("path into skills/" in p for p in frame_problems(plugin))

    # A second file in a skill folder is named.
    plugin = _scratch(tmp_path / "second-file")
    (plugin / "skills" / "defer" / "extra.md").write_text("extra\n", encoding="utf-8")
    assert any("holds other files" in p for p in frame_problems(plugin))
