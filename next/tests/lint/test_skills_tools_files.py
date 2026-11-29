"""Package K3b lint: the four skill files of the `skills-tools` unit
(plan ``rewrite/plans/widen/wave-3/skills-tools.md`` sections 2, 7).

The unit's own reader (frame F-i): each check takes the fenced blocks out
first -- a line beginning with an opening fence to the next such line -- and
collects the backticked spans from the prose that remains. s1 holds the frame
(frontmatter, arguments, blocks, the failure section, the roster's person
modes); s2 holds the bodies' quoted lines word for word; s3 ties the methods
a fork names to the researcher's row and files; s4 ties every named ``vsdd``
command to the dispatcher and every ``vsdd-factory:<name>`` in the prose,
backticked or not, to the roster; s5 ties the block lines, their composed
forms, the person's-path export form and the retire command derived from M1
to the corpus entries ``skills-tools-1`` to ``-19``; s6 bars the person-only
forms of ``gate_guard.HUMAN_ONLY``, judged by the gate's own reader, and the
``Workflow`` tool; s7 bars a fact place the
researcher's row may not read. s8 shows every check is loud on a bad text,
built in a scratch plugin tree.

Each check is a function of the plugin root returning ``list[str]``; the
pytest tests hold the shipped tree to them and s8 the broken copies.
"""

from __future__ import annotations

import re
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

from tests.hooks.test_ordinary_commands import corpus
from tests.lint import test_agent_files as AF
from tests.lint.test_roster_lint import load_roster

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"

sys.path.insert(0, str(PLUGIN / "py"))

NAMES = ("research", "retro", "observe", "export-pdf")
FORKS = ("research", "retro")
MAIN_SESSION = ("observe", "export-pdf")

#: The frontmatter keys in the frame's order (F-a), per shape.
FRONT_ORDER = {
    "research": ["name", "description", "argument-hint", "disable-model-invocation", "context", "agent"],
    "retro": ["name", "description", "argument-hint", "disable-model-invocation", "context", "agent"],
    "observe": ["name", "description", "argument-hint", "disable-model-invocation"],
    "export-pdf": ["name", "description", "argument-hint", "disable-model-invocation"],
}

DESCRIPTIONS = {
    "research": "Research a topic with cited sources and save a dated report.",
    "retro": "A retrospective of a run: cost, timing, gate outcomes, wall integrity, what was learned, improvement proposals.",
    "observe": "Starts, stops and checks the local observability stack, registers a project with it, and sets the telemetry environment.",
    "export-pdf": "Converts a Markdown report to PDF with a neutral stylesheet, or one the project supplies.",
}

HINTS = {
    "research": "<domain or general or market> <topic>",
    "retro": "[last run or wave N or release]",
    "observe": "<up or down or status or register or telemetry>",
    "export-pdf": "<file.md> [--css path]",
}

ARGUMENT_LINE = {
    "research": "Topic: $ARGUMENTS",
    "retro": "Scope: $ARGUMENTS",
    "observe": "Arguments: $ARGUMENTS",
    "export-pdf": "Arguments: $ARGUMENTS",
}

SH_SENTENCE = (
    "An `sh` line is run as one Bash call that holds that line, "
    "its placeholders filled, and nothing else."
)
FAILURES_HEADING = "## If something fails"
FAILURES_SENTENCE = (
    "A command that exits 127, exits with a code this page does not name, or prints no JSON object "
    "where `--json` was given, could not run: show what it printed and stop. Do not call `vsdd` "
    "another way, search for it, or do its work by hand. If a hook blocks a call, do what its "
    "`Instead:` line says."
)

M1 = (
    "If the `SUPERSEDED` list is not empty, make this the last line of your reply, word for word: "
    "To delete a report this one replaces, ask for it in this session or run in a terminal: "
    "vsdd retire '<path>'"
)

#: The report path M1's `<path>` stands for, as the plan spells the corpus's
#: entry 16 (WR-skills-tools-C1-1): a state path inside the project, which
#: read-walls judges as such -- not the ``{root}`` placeholder, whose filled
#: form retires the project root itself.
M1_REPORT = ".factory/research/2026-11-01-old-report.md"

#: The quoted lines of 3.2 to 3.5, per file, word for word (s2). Each is
#: looked for with every run of white space folded to one space (F-i).
SENTENCES = {
    "research": (
        "Method: `research` (`methods/research.md`), or `market-intel` (`methods/market-intel.md`) "
        "when the first word is `market`; your Method section gives the plugin directory.",
        "Topic: $ARGUMENTS",
        "Read `.factory/factory.toml` in your working directory first. If it is not there, write "
        "nothing and reply only:",
        "blocked: this is not the root of a factory project. Run /vsdd-factory:setup, or start "
        "Claude Code in the project's root.",
        "The first word of the topic line is the kind of report: `domain`, `general` (your method's "
        "`technical`) or `market`. Any other first word belongs to the topic, and the kind is "
        "`general`. No topic: write nothing and reply only:",
        "blocked: no topic. The command is /vsdd-factory:research <domain or general or market> <topic>.",
        "Read your method's file and follow it. You were given no result schema, no earlier "
        "report and no collected inputs: your method says what to do then. Write the report to "
        "the research directory, and end your reply as your Result section says when no schema "
        "was given, with a summary of at most five lines.",
        M1,
    ),
    "retro": (
        "Method: `retrospective` (`methods/retrospective.md`); your Method section gives the plugin "
        "directory.",
        "Scope: $ARGUMENTS",
        "The scope is `last run`, `wave <N>` or `release`; an empty scope line means the last run.",
        "No facts were collected for this task, and run records are closed to every agent. Take the "
        "facts from these places under `.factory/`, searching inside each and never above it:",
        "A missing or empty place is not a stop. What these do not show, the run's cost among it, "
        "goes under `Inconclusive:`.",
        "Read your method's file and follow it. You were given no result schema and no earlier "
        "report: your method says what to do then. The report's kind is `retrospective`. Write the "
        "report to the research directory, and end your reply as your Result section says when no "
        "schema was given, with a summary of at most five lines.",
        "List each proposal: its line, and under it the command that adopts it, "
        "`/vsdd-factory:author conventions <line>` or `/vsdd-factory:author review-rules <line>`.",
        M1,
    ),
    "observe": (
        "The first word chooses the command; no argument means `status`. Run one line of this "
        "block. " + SH_SENTENCE,
        "1. A first word that is none of the block's ten: run nothing; show the ten.",
        "2. `<path>` is the person's, or `.` when none was given, always in its single quotes. "
        "`--off`, `--replace` and `reset` run only when the person typed them.",
        "3. `up`: the Bash tool's `timeout` at 600000. On `ok` true show each of `projects` with "
        "its `state`, then run the `dashboard` line and give its `url`.",
        "4. Relay: `status`: `running`, `owner`; `logs`: `lines`; `list`: `projects`; "
        "`dashboard`: `url`; `register`, `unregister`: `path` with `added` or `removed`; "
        "`telemetry`: `file`, `changed`; `down`, `reset`: `compose_exit`.",
        "5. Exit 1 is an answer: nothing is running (`status`); a compose command failed "
        "(`compose_exit`); `telemetry` found another value: show each `key` and `found` of "
        "`conflicts`; the `--replace` line waits for the person's yes.",
        "6. Exit 2: show `error` and stop. Never reach Docker another way.",
        "7. `vsdd obs up --adopt` is the person's alone: relay a message that names it; never run it.",
    ),
    "export-pdf": (
        "Run one line of this block, with the Bash tool's `timeout` at 180000. " + SH_SENTENCE,
        "1. No file in the arguments: run nothing; say The command is /vsdd-factory:export-pdf "
        "<file.md> [--css path].",
        "2. Paths are the person's, in their single quotes. Each option the person typed is passed "
        "before `--json`, in this order: `--css`, then `--out`. `--replace` goes on the command "
        "only when the person typed it, or after step 4's yes. Nothing else is added, so an "
        "existing target is overwritten only by the person's word.",
        "3. Exit 0: give `output`, `bytes` and each line of `warnings`. Exit 1: nothing was "
        "written; show `reason` and `detail` and stop.",
        "4. Exit 2: show `error`. Two errors have a next step, each only after the person's yes. "
        "The engine `is not set up on this machine`: run exactly the set-up command the message "
        "ends with, `timeout` 600000, then the first command again. The target `exists; nothing "
        "was written`: run the command again with `--replace`.",
        "5. Never convert the file another way, and never write the PDF yourself.",
        "6. For an author: Write the file in plain Markdown. These are printed as typed, not "
        "formatted: inline HTML, underscore emphasis, setext headings, reference links, footnotes, "
        "autolinks, indented code, an asterisk with a space on each side, a quoted line without "
        "its `>`.",
    ),
}


# ---------------------------------------------------------------------------
# The reader: blocks out first (F-i), then backticked spans of the prose.


def _split_frontmatter(text: str) -> tuple[list[tuple[str, str]], str, list[str]]:
    """The raw frontmatter rows ``(key, value)``, the body, and the whole
    file's lines. A block that does not open with ``---`` comes back as no
    rows and the whole text as body."""
    lines = text.split("\n")
    if not lines or lines[0].rstrip() != "---":
        return [], text, lines
    end = None
    for i in range(1, len(lines)):
        if lines[i].rstrip() == "---":
            end = i
            break
    if end is None:
        return [], text, lines
    rows = []
    for line in lines[1:end]:
        key, _, value = line.partition(":")
        rows.append((key.strip(), value.strip()))
    return rows, "\n".join(lines[end + 1:]), lines


def blocks_of(text: str) -> list[tuple[str, str]]:
    """The fenced blocks of ``text`` as ``(tag, body)``, in order. A fence
    that never closes is reported as a body of ``None``."""
    found: list[tuple[str, str | None]] = []
    lines = text.split("\n")
    i = 0
    while i < len(lines):
        stripped = lines[i].lstrip()
        if stripped.startswith("```"):
            tag = stripped[3:].strip()
            body: list[str] = []
            closed = False
            i += 1
            while i < len(lines):
                if lines[i].lstrip().startswith("```"):
                    closed = True
                    break
                body.append(lines[i])
                i += 1
            if not closed:
                found.append((tag or "?", ""))  # unterminated: a body of one line, reported below
                found.append(("\x00unterminated", tag or ""))
                return found
            found.append((tag, "\n".join(body)))
        i += 1
    return found  # type: ignore[return-value]


def prose_of(text: str) -> str:
    """The text with its fenced blocks taken out (F-i)."""
    out: list[str] = []
    lines = text.split("\n")
    i = 0
    while i < len(lines):
        if lines[i].lstrip().startswith("```"):
            i += 1
            while i < len(lines) and not lines[i].lstrip().startswith("```"):
                i += 1
            i += 1
            continue
        out.append(lines[i])
        i += 1
    return "\n".join(out)


_SPANS = re.compile(r"`([^`]+)`")


def spans_of(text: str) -> list[str]:
    """The backticked spans of the prose blocks (the blocks taken out first)."""
    return _SPANS.findall(prose_of(text))


def folded(sentence: str) -> str:
    """Every run of white space folded to one space (F-i)."""
    return " ".join(sentence.split())


def _body(text: str) -> str:
    return _split_frontmatter(text)[1]


def skill_path(plugin: Path, name: str) -> Path:
    return plugin / "skills" / name / "SKILL.md"


def _read(plugin: Path, name: str, problems: list[str]) -> str | None:
    path = skill_path(plugin, name)
    if not path.is_file():
        problems.append(f"skills/{name}/SKILL.md: absent")
        return None
    return path.read_text(encoding="utf-8")


def _sh_block_lines(plugin: Path, name: str, problems: list[str]) -> list[str]:
    """The lines of the file's one ``sh`` block; a fault is named."""
    text = _read(plugin, name, problems)
    if text is None:
        return []
    found = blocks_of(_body(text))
    unterminated = [tag for tag, _body_ in found if tag == "\x00unterminated"]
    if unterminated:
        problems.append(f"skills/{name}/SKILL.md: a fenced block never closes")
        return []
    sh = [(tag, body) for tag, body in found if tag == "sh"]
    if name in FORKS and found:
        problems.append(f"skills/{name}/SKILL.md: a fork's body holds a fenced block")
        return []
    if name in MAIN_SESSION:
        if not sh:
            problems.append(f"skills/{name}/SKILL.md: the sh block is missing or untagged")
            return []
        if len(sh) != 1 or len(found) != 1:
            problems.append(
                f"skills/{name}/SKILL.md: {len(found)} fenced blocks, "
                f"{sum(1 for tag, _ in found if tag == 'sh')} of them sh"
            )
            return []
        return sh[0][1].split("\n")
    return []


def _front_rows(plugin: Path, name: str, problems: list[str]):
    text = _read(plugin, name, problems)
    if text is None:
        return None
    rows, _body_, lines = _split_frontmatter(text)
    if not rows:
        problems.append(f"skills/{name}/SKILL.md: the frontmatter block does not parse")
        return None
    from vsdd.frontmatter import FrontmatterError, split as fm_split

    try:
        fm_split(text)
    except FrontmatterError as error:
        problems.append(f"skills/{name}/SKILL.md: the frontmatter block does not parse: {error}")
        return None
    return rows, text, lines


# ---------------------------------------------------------------------------
# s1: the frame


def _framing_line_problems(label: str, text: str) -> list[str]:
    """F-g, every line of the file, a fenced block's lines included: no
    ``${CLAUDE_}`` variable expansion, braced, defaulted or bare
    (``\\$\\{?CLAUDE_[A-Z0-9_]``), no Markdown link, no path into
    ``skills/``. The one home of the variable would be a ``text`` line, and
    these four files hold no text block, so no line of them is excused."""
    found: list[str] = []
    for line in text.split("\n"):
        if re.search(r"\$\{?CLAUDE_[A-Z0-9_]", line):
            found.append(
                f"{label}: a ${{CLAUDE_}} variable stands in the file: {line.strip()!r}"
            )
        if re.search(r"\]\([^)]+\)", line):
            found.append(f"{label}: a Markdown link stands in the file: {line.strip()!r}")
        if re.search(r"skills/[A-Za-z0-9._-]", line):
            found.append(f"{label}: a path into skills/ stands in the file: {line.strip()!r}")
    return found


def frame_problems(plugin: Path) -> list[str]:
    """F-a to F-c, F-f and F-g for the four files: frontmatter keys and
    order, the description strings as literals, ``$ARGUMENTS`` once on its
    line, one ``sh`` block and the failure section in the main-session files,
    no fence in a fork, the roster's person mode, one file a folder, no dead
    word, no variable, link or ``skills/`` path outside a text line, the
    agent's file."""
    problems: list[str] = []
    roster = load_roster(NEXT / "tests" / "lint" / "roster.toml")
    line_cap = int(roster.get("budgets", {}).get("skill_file_lines", 150))
    for name in NAMES:
        label = f"skills/{name}/SKILL.md"
        rows = _front_rows(plugin, name, problems)
        if rows is None:
            continue
        parsed, text, _lines = rows
        directory = plugin / "skills" / name
        others = [p.name for p in directory.iterdir() if p.name != "SKILL.md"]
        if others:
            problems.append(f"{label}: the folder holds other files: {sorted(others)}")
        keys = [key for key, _value in parsed]
        if keys != FRONT_ORDER[name]:
            problems.append(f"{label}: the frontmatter keys {keys} are not {FRONT_ORDER[name]}")
        by_key = dict(parsed)
        if by_key.get("name") != name:
            problems.append(f"{label}: name {by_key.get('name')!r} is not the folder's")
        description_raw = dict(parsed).get("description", "")
        if name in FORKS:
            if not (description_raw.startswith('"') and description_raw.endswith('"')):
                problems.append(f"{label}: the description is no double-quoted literal")
            description = description_raw.strip('"')
        else:
            description = description_raw
        if description != DESCRIPTIONS[name]:
            problems.append(f"{label}: the description is not the spec's sentence")
        hint = by_key.get("argument-hint", "").strip('"')
        if not hint or hint != HINTS[name]:
            problems.append(f"{label}: the argument-hint is not the spec's")
        if by_key.get("disable-model-invocation") != "true":
            problems.append(f"{label}: disable-model-invocation is not true")
        if name in FORKS:
            if by_key.get("context") != "fork" or by_key.get("agent") != "vsdd-factory:researcher":
                problems.append(f"{label}: a fork names context: fork and the agent, together")
        elif "context" in by_key or "agent" in by_key:
            problems.append(f"{label}: a main-session skill holds no context and no agent")
        body = _body(text)
        if body.count("$ARGUMENTS") != 1:
            problems.append(f"{label}: $ARGUMENTS appears {body.count('$ARGUMENTS')} times, once")
        else:
            argument_lines = [ln for ln in body.split("\n") if "$ARGUMENTS" in ln]
            if argument_lines and argument_lines[0].strip() != ARGUMENT_LINE[name]:
                problems.append(
                    f"{label}: $ARGUMENTS does not stand on its labelled line "
                    f"({argument_lines[0]!r})"
                )
        line_count = len(text.splitlines())
        if line_count > line_cap:
            problems.append(f"{label}: {line_count} lines, over the roster's {line_cap}")
        if name in MAIN_SESSION:
            _sh_block_lines(plugin, name, problems)  # the one sh block, tagged
            if folded(FAILURES_HEADING) not in folded(body):
                problems.append(f"{label}: the section {FAILURES_HEADING} is missing")
            elif not folded(body).split(folded(FAILURES_HEADING), 1)[1].lstrip(" \n").startswith(
                folded(FAILURES_SENTENCE)
            ):
                problems.append(f"{label}: {FAILURES_HEADING} does not begin with the frame's sentence")
            if folded(body).count(folded(SH_SENTENCE)) != 1:
                problems.append(f"{label}: the sh sentence is not said exactly once")
        mode = (roster.get("skills") or {}).get(name)
        if mode != "person":
            problems.append(f"{label}: the roster row {mode!r} is not person")
        if not (plugin / "agents" / "researcher.md").is_file():
            problems.append(f"{label}: agents/researcher.md is absent")
        if AF.word_problems({label: text}):
            problems.append(f"{label}: carries a dead word: {AF.word_problems({label: text})}")
        problems.extend(_framing_line_problems(label, text))
    return problems


# ---------------------------------------------------------------------------
# s2: the texts


def texts_problems(plugin: Path) -> list[str]:
    """The quoted lines and numbered rules of 3.2 to 3.5, word for word; M1
    equal in both forks; M3 and M4 hold the file's own argument-hint."""
    problems: list[str] = []
    for name in NAMES:
        rows = _front_rows(plugin, name, problems)
        if rows is None:
            continue
        _parsed, text, _lines = rows
        folded_text = folded(text)
        for sentence in SENTENCES[name]:
            if folded(sentence) not in folded_text:
                problems.append(f"skills/{name}/SKILL.md: the sentence is not word for word: {folded(sentence)!r}")
        if name in MAIN_SESSION:
            body = _body(text)
            block_lines = _sh_block_lines(plugin, name, problems)
            if block_lines:
                for line in block_lines:
                    if line.strip() and folded(line) not in folded_text:
                        problems.append(f"skills/{name}/SKILL.md: the block line is not in the file: {line!r}")
            if name == "observe" and len([ln for ln in block_lines if ln.strip()]) != 12:
                problems.append(f"skills/{name}/SKILL.md: the sh block does not hold the ten commands' twelve lines")
            if name == "export-pdf" and len([ln for ln in block_lines if ln.strip()]) != 3:
                problems.append(f"skills/{name}/SKILL.md: the sh block does not hold the three lines")
            del body
    m1s = []
    for name in FORKS:
        rows = _front_rows(plugin, name, problems)
        if rows is None:
            continue
        body = _body(rows[1])
        m1_line = [ln for ln in body.split("\n") if ln.startswith("If the `SUPERSEDED` list")]
        if not m1_line:
            problems.append(f"skills/{name}/SKILL.md: the M1 line is missing")
        else:
            m1s.append((name, folded(m1_line[0])))
    if len(m1s) == 2 and m1s[0][1] != m1s[1][1]:
        problems.append(f"M1 differs between the forks: {m1s[0]} vs {m1s[1]}")
    research_hint = _hint_of(plugin, "research", problems)
    if research_hint and research_hint not in folded(SENTENCES["research"][5]):
        problems.append(f"M3 does not hold the file's own argument-hint {research_hint!r}")
    export_hint = _hint_of(plugin, "export-pdf", problems)
    if export_hint and export_hint not in folded(SENTENCES["export-pdf"][1]):
        problems.append(f"M4 does not hold the file's own argument-hint {export_hint!r}")
    return problems


def _hint_of(plugin: Path, name: str, problems: list[str]) -> str:
    rows = _front_rows(plugin, name, problems)
    if rows is None:
        return ""
    return dict(rows[0]).get("argument-hint", "").strip('"')


# ---------------------------------------------------------------------------
# s3: the methods the forks name


def _named_methods(text: str, problems: list[str], label: str) -> list[tuple[str, str]]:
    """The ``(method, file stem)`` pairs of the Method line, F-h's form; a
    pair whose file stem differs from the method is named."""
    line = [_l for _l in _body(text).split("\n") if _l.startswith("Method:")]
    if not line:
        return []
    pairs = re.findall(r"`([a-z0-9-]+)` \(`methods/([a-z0-9-]+)\.md`\)", line[0])
    for method, file_ in pairs:
        if method != file_:
            problems.append(
                f"{label}: the method file methods/{file_}.md is named for the method {method!r}"
            )
    return [(method, file_) for method, file_ in pairs if method == file_]


def method_tie_problems(plugin: Path) -> list[str]:
    """Each method a fork names is in ``AF.AGENT_METHODS['researcher']`` and
    in ``listed_methods`` of the built agent file, and has its file; the body
    names it in F-h's form; ``methods/research.md`` holds ``technical``."""
    problems: list[str] = []
    agent_path = plugin / "agents" / "researcher.md"
    agent_text = agent_path.read_text(encoding="utf-8") if agent_path.is_file() else ""
    listed = AF.listed_methods(agent_text)
    named_any = False
    for name in FORKS:
        rows = _front_rows(plugin, name, problems)
        if rows is None:
            continue
        named = _named_methods(rows[1], problems, f"skills/{name}/SKILL.md")
        if not named:
            problems.append(f"skills/{name}/SKILL.md: the Method line names no method with its file")
        for method, file_ in named:
            named_any = True
            if method not in AF.AGENT_METHODS.get("researcher", []):
                problems.append(
                    f"skills/{name}/SKILL.md: the method {method!r} is not a researcher method"
                )
            if method not in listed:
                problems.append(
                    f"skills/{name}/SKILL.md: the method {method!r} is not listed by agents/researcher.md"
                )
            if not (plugin / "methods" / f"{method}.md").is_file():
                problems.append(f"skills/{name}/SKILL.md: methods/{method}.md is absent")
    if not named_any:
        return problems
    research_method = plugin / "methods" / "research.md"
    if research_method.is_file() and "`technical`" not in research_method.read_text(encoding="utf-8"):
        problems.append("methods/research.md: does not hold the `technical` kind the body's `general` names")
    return problems


# ---------------------------------------------------------------------------
# s4: the commands the files name


def _command_key(line: str) -> tuple[str, ...] | None:
    """The command words of one ``sh`` line: ``vsdd`` then the bare
    lower-case words before the first flag, quoted value or placeholder."""
    words = line.strip().split()
    if not words or words[0] != "vsdd":
        return None
    key: list[str] = []
    for word in words[1:]:
        if word.startswith("-") or word.startswith("'") or word.startswith("<"):
            break
        key.append(word)
    return tuple(key)


def _registered() -> dict:
    from vsdd.cli.dispatch import commands

    return dict(commands())


def command_problems(plugin: Path) -> list[str]:
    """Each block line's words are a registered command; every ``vsdd``
    command a backticked span of the prose names is registered; every
    ``vsdd-factory:<name>`` of the prose, backticked or standing bare in a
    message, is a roster skill or agent; the observe block's words are
    exactly the registered ``obs`` commands; ``AF.subcommand_problems`` is
    empty for each body less its blocks."""
    problems: list[str] = []
    registered = _registered()
    roster = load_roster(NEXT / "tests" / "lint" / "roster.toml")
    obs_seen: set[tuple[str, ...]] = set()
    texts_less_blocks: dict[str, str] = {}
    for name in NAMES:
        rows = _front_rows(plugin, name, problems)
        if rows is None:
            continue
        body = _body(rows[1])
        prose = prose_of(body)
        texts_less_blocks[f"skills/{name}/SKILL.md"] = prose
        for line in _sh_block_lines(plugin, name, problems):
            if not line.strip():
                continue
            key = _command_key(line)
            if key is None:
                problems.append(f"skills/{name}/SKILL.md: the block line is not a bare vsdd call: {line!r}")
                continue
            if key not in registered:
                problems.append(f"skills/{name}/SKILL.md: the block line names {key}, which is not a command")
            if key[:1] == ("obs",):
                obs_seen.add(key)
        # every named typed skill or agent of the prose, not only the
        # backticked ones: M2, M3 and M4 name theirs without backticks
        # (WR-skills-tools-6)
        for named in sorted(
            {found.rstrip(".,") for found in re.findall(r"vsdd-factory:([A-Za-z0-9.-]+)", prose)}
        ):
            if named not in (roster.get("skills") or {}) and named not in (
                roster.get("agents") or {}
            ):
                problems.append(
                    f"skills/{name}/SKILL.md: vsdd-factory:{named} is no roster skill or agent"
                )
        for span in spans_of(body):
            key = _command_key(span)
            if key is None or not key:  # not a vsdd call, or ``vsdd`` alone
                continue
            if key not in registered:
                problems.append(
                    f"skills/{name}/SKILL.md: names the vsdd subcommand {' '.join(key)!r}, "
                    "which is not a command"
                )
    expected_obs = {key for key in registered if key[0] == "obs"}
    if obs_seen != expected_obs:
        problems.append(
            f"the observe block's obs words {sorted(obs_seen)} are not exactly the registered "
            f"obs commands {sorted(expected_obs)}"
        )
    af_problems = AF.subcommand_problems(texts_less_blocks)
    problems.extend(af_problems)
    return problems


# ---------------------------------------------------------------------------
# s5: the corpus tie


def _unit_entries() -> list[dict]:
    """The unit's corpus entries through the corpus's one loader, which
    leaves ``{root}`` as written when no root is given."""
    return [entry for entry in corpus() if entry["name"].startswith("skills-tools-")]


def _m1_command(plugin: Path, problems: list[str]) -> str:
    """M1's command as the research skill prints it, its ``<path>`` filled
    with the report path the plan's corpus entry runs on
    (``M1_REPORT``)."""
    text = _read(plugin, "research", problems) or ""
    line = [ln for ln in text.split("\n") if ln.startswith("If the `SUPERSEDED`")]
    found = re.search(r"vsdd retire '<path>'", line[0]) if line else None
    if not found:
        problems.append("skills/research/SKILL.md: the M1 line carries no vsdd retire '<path>'")
        return ""
    return found.group(0).replace("<path>", M1_REPORT)


def corpus_tie_problems(plugin: Path) -> list[str]:
    """Each block line, its placeholders as section 2 has them, the composed
    ``--css``+``--out`` form, the one person's-path export entry, and M1's
    retire command derived from the skill file are commands of
    ``skills-tools-`` entries; none but the engine's set-up command, taken
    from the engine and not spelled here, is left over."""
    problems: list[str] = []
    entries = _unit_entries()
    if not entries:
        return ["the corpus holds no skills-tools- entry"]
    commands = [entry["command"] for entry in entries]
    expected: list[str] = []
    observe_lines = _sh_block_lines(plugin, "observe", problems)
    if not observe_lines:
        return [*problems, "skills/observe/SKILL.md: no sh block to tie to the corpus"]
    for line in observe_lines:
        if line.strip():
            expected.append(line.replace("<path>", "{root}"))
    export_lines = [line for line in _sh_block_lines(plugin, "export-pdf", problems) if line.strip()]
    if not export_lines:
        return [*problems, "skills/export-pdf/SKILL.md: no sh block to tie to the corpus"]

    def filled(form: str) -> str:
        return (
            form.replace("<markdown file>", "docs/report.md")
            .replace("<css file>", "docs/house.css")
            .replace("<pdf file>", "build/r.pdf")
        )

    composed = export_lines[1].replace(" --json", " --out '<pdf file>' --json")
    derived = {filled(form) for form in (*export_lines, composed)}
    expected.extend(sorted(derived))
    persons = [
        command
        for command in commands
        if command.startswith("vsdd export pdf") and command not in derived
    ]
    if len(persons) != 1 or "--css" not in persons[0] or "--replace" not in persons[0]:
        problems.append(
            "the corpus holds no one person's-path export entry, a path with a space and é, "
            f"--css and the typed --replace: {persons}"
        )
    else:
        expected.append(persons[0])
    m1 = _m1_command(plugin, problems)
    retire = [command for command in commands if command.startswith("vsdd retire")]
    if not m1 or len(retire) != 1 or retire[0] != m1:
        problems.append(f"M1's command {m1!r} is not the one retire entry: {retire}")
    else:
        expected.append(retire[0])
    from vsdd.export.engine import SETUP_COMMANDS

    setUp = [entry for entry in entries if entry["command"] == SETUP_COMMANDS["pdf"]]
    if len(setUp) != 1:
        problems.append(
            "the corpus does not hold the export engine's set-up command exactly once: "
            f"{SETUP_COMMANDS['pdf']!r}"
        )
    else:
        expected.append(setUp[0]["command"])
    missing = [command for command in expected if command not in commands]
    if missing:
        problems.append(f"block lines that are no corpus entry's command: {missing}")
    leftover = [entry["command"] for entry in entries if entry["command"] not in expected]
    if leftover:
        problems.append(f"corpus entries left over with no line of the unit: {leftover}")
    return problems


# ---------------------------------------------------------------------------
# s6: no person-only form, no workflow


def no_person_only_no_workflow_problems(plugin: Path) -> list[str]:
    """No block line is a person-only form, judged with the gate's own
    reader -- ``gate_guard.tool_call`` on the parsed line, then
    ``gate_guard.longest_entry`` over ``HUMAN_ONLY``, the one home of the
    person-only forms, so an entry's flag anywhere in the call matches as
    the gate matches it; no file names the ``Workflow`` tool or a roster
    workflow."""
    from vsdd.hooks import shell
    from vsdd.rules import gate_guard

    problems: list[str] = []
    roster = load_roster(NEXT / "tests" / "lint" / "roster.toml")
    for name in NAMES:
        rows = _front_rows(plugin, name, problems)
        if rows is None:
            continue
        text = rows[1]
        for line in _sh_block_lines(plugin, name, problems):
            if not line.strip():
                continue
            for segment in shell.parse(line, str(plugin)).segments:
                call = gate_guard.tool_call(segment)
                if call is None:
                    continue
                entry = gate_guard.longest_entry(call, gate_guard.HUMAN_ONLY)
                if entry:
                    problems.append(
                        f"skills/{name}/SKILL.md: the block line matches the HUMAN_ONLY "
                        f"entry {entry!r}"
                    )
        if re.search(r"\bWorkflow\b", text):
            problems.append(f"skills/{name}/SKILL.md: names the Workflow tool")
        for reference in re.findall(r"/?vsdd-factory:([a-z-]+)", text):
            if reference in (roster.get("workflows") or {}):
                problems.append(f"skills/{name}/SKILL.md: names the roster workflow {reference!r}")
    return problems


# ---------------------------------------------------------------------------
# s7: the fact places of retro


def fact_place_problems(plugin: Path) -> list[str]:
    """3.3 lists exactly the four places; a file in each shares no class
    with the researcher's ``read_deny``; a run record does."""
    from vsdd.hooks.paths import classes_of
    from vsdd.hooks.policy import tables
    from vsdd import project as vsdd_project

    problems: list[str] = []
    rows = _front_rows(plugin, "retro", problems)
    if rows is None:
        return problems
    body = _body(rows[1])
    places = re.findall(r"(?m)^- `([a-z/]+)/` \((.+)\)$", body)
    if [place for place, _text in places] != ["cycles", "spikes", "local/events", "research"]:
        problems.append(
            "skills/retro/SKILL.md: the fact places "
            f"{[place for place, _ in places]} are not exactly cycles, spikes, local/events, research"
        )
    deny = tables().row("vsdd-factory:researcher").get("read_deny") or []
    with tempfile.TemporaryDirectory() as hold:
        tmp = Path(hold) / "probe-project"
        (tmp / ".factory").mkdir(parents=True, exist_ok=True)
        (tmp / ".factory" / "factory.toml").write_text("schema = 1\n", encoding="utf-8")
        project = vsdd_project.detect(tmp)
        samples = {
            "cycles": ".factory/cycles/c-1/cycle.json",
            "spikes": ".factory/spikes/SP-001.md",
            "local/events": ".factory/local/events/2026-11-28.jsonl",
            "research": ".factory/research/2026-11-01-old.md",
        }
        for place, _text in places:
            sample = samples.get(place, f".factory/{place}/probe.md")
            classes = classes_of(tmp / sample, project)
            shared = sorted(set(classes) & set(deny))
            if shared:
                problems.append(
                    f"skills/retro/SKILL.md: the place {place!r} is read only through the denied "
                    f"classes {shared} for the researcher"
                )
        runs_classes = classes_of(tmp / ".factory/local/runs/r1/run.json", project)
        if not (set(runs_classes) & set(deny)):
            problems.append(
                "the probe .factory/local/runs/r1/run.json shares no denied class with the "
                f"researcher: {sorted(runs_classes)}"
            )
    return problems


# ---------------------------------------------------------------------------
# The tests


def test_frame():
    """s1."""
    assert frame_problems(PLUGIN) == []


def test_texts():
    """s2."""
    assert texts_problems(PLUGIN) == []


def test_method_ties():
    """s3."""
    assert method_tie_problems(PLUGIN) == []


def test_commands_registered():
    """s4."""
    assert command_problems(PLUGIN) == []


def test_corpus_tie():
    """s5."""
    assert corpus_tie_problems(PLUGIN) == []


def test_no_person_only_no_workflow():
    """s6."""
    assert no_person_only_no_workflow_problems(PLUGIN) == []


def test_fact_places():
    """s7."""
    assert fact_place_problems(PLUGIN) == []


# ---------------------------------------------------------------------------
# s8: every check is loud on a bad text


def _scratch(tmp_path: Path) -> Path:
    """A plugin-shaped scratch tree: the unit's four skill files, the
    researcher agent and the three method files."""
    plugin = tmp_path / "plugins" / "vsdd-factory"
    for name in NAMES:
        shutil.copytree(PLUGIN / "skills" / name, plugin / "skills" / name)
    (plugin / "agents").mkdir(parents=True, exist_ok=True)
    shutil.copy(PLUGIN / "agents" / "researcher.md", plugin / "agents" / "researcher.md")
    (plugin / "methods").mkdir(parents=True, exist_ok=True)
    for method in ("research", "market-intel", "retrospective"):
        shutil.copy(PLUGIN / "methods" / f"{method}.md", plugin / "methods" / f"{method}.md")
    return plugin


def _text_of(plugin: Path, name: str) -> str:
    return skill_path(plugin, name).read_text(encoding="utf-8")


def _write(plugin: Path, name: str, text: str) -> None:
    skill_path(plugin, name).write_text(text, encoding="utf-8")


def test_checks_are_loud(tmp_path):
    """s8: a missing file, an unparsable block, a file a line over the cap
    and each check's bad text are named; 150 lines pass."""
    # A missing file is named, never [].
    plugin = _scratch(tmp_path / "missing")
    skill_path(plugin, "observe").unlink()
    problems = frame_problems(plugin)
    assert problems and any("absent" in problem for problem in problems), problems
    assert command_problems(plugin) and any("absent" in p for p in command_problems(plugin))
    assert texts_problems(plugin) and any("absent" in p for p in texts_problems(plugin))
    assert no_person_only_no_workflow_problems(plugin) and any(
        "absent" in p for p in no_person_only_no_workflow_problems(plugin)
    )

    # An unparsable frontmatter block is named -- unparsable by the plugin's
    # own reader, not only by this file's: the value of `shape` starts with a
    # backtick, an indicator character, so vsdd.frontmatter refuses it, and
    # the check says so (WR-skills-tools-8, part 4).
    from vsdd.frontmatter import FrontmatterError, split as fm_split

    plugin = _scratch(tmp_path / "frontmatter")
    bad = _text_of(plugin, "research").replace("name: research\n", 'name: research\nshape: `x`\n', 1)
    _write(plugin, "research", bad)
    with pytest.raises(FrontmatterError):
        fm_split(bad)
    problems = frame_problems(plugin)
    assert problems and any("does not parse" in problem for problem in problems), problems

    # ... and an unterminated quote, which only the plugin's reader refuses:
    # this file's own splitter would accept the row (WR-skills-tools-8, part 4).
    plugin = _scratch(tmp_path / "frontmatter-quote")
    bad = _text_of(plugin, "research").replace(
        'argument-hint: "<domain or general or market> <topic>"',
        'argument-hint: "<domain or general or market> <topic',
        1,
    )
    _write(plugin, "research", bad)
    with pytest.raises(FrontmatterError):
        fm_split(bad)
    problems = frame_problems(plugin)
    assert problems and any("does not parse" in problem for problem in problems), problems

    # An unterminated fenced block is named.
    plugin = _scratch(tmp_path / "fence")
    _write(plugin, "observe", _text_of(plugin, "observe").replace("vsdd obs status --json\n", "vsdd obs status --json", 1).replace("\n1. A first word", "\n```\n\n1. A first word", 1))
    problems = command_problems(plugin)
    assert problems and any("never closes" in problem for problem in problems), problems

    # Exactly 150 lines pass the cap; 151 fail (the count is splitlines', so
    # a newline-terminated file is counted by its lines, not one over).
    plugin = _scratch(tmp_path / "cap")
    base = _text_of(plugin, "observe").rstrip("\n").split("\n")
    lines_150 = base + ["# a filler line for the cap" for _ in range(150 - len(base))]
    _write(plugin, "observe", "\n".join(lines_150) + "\n")
    assert len(_text_of(plugin, "observe").splitlines()) == 150
    assert not any("lines, over" in problem for problem in frame_problems(plugin))
    _write(plugin, "observe", "\n".join([*lines_150, "# one line over the cap"]) + "\n")
    problems = frame_problems(plugin)
    assert problems and any("lines, over" in problem for problem in problems), problems

    # s2: M1 reworded in retro is named.
    plugin = _scratch(tmp_path / "m1")
    _write(plugin, "retro", _text_of(plugin, "retro").replace(M1, M1.replace("run in a terminal", "run it in a terminal")))
    problems = texts_problems(plugin)
    assert problems and any("M1 differs" in problem or "word for word" in problem for problem in problems), problems

    # s3: a misspelt method is named.
    plugin = _scratch(tmp_path / "method")
    _write(plugin, "research", _text_of(plugin, "research").replace("market-intel` (`methods/market-intel.md`)", "market-intel` (`methods/marketintel.md`)"))
    problems = method_tie_problems(plugin)
    assert problems and any("market-intel" in problem or "Method line" in problem for problem in problems), problems

    # s4: an unregistered block line and a misspelt span after the block.
    plugin = _scratch(tmp_path / "block")
    _write(plugin, "observe", _text_of(plugin, "observe").replace("vsdd obs status --json", "vsdd obs start --json"))
    problems = command_problems(plugin)
    assert problems and any("not a command" in problem or "exactly" in problem for problem in problems), problems
    plugin = _scratch(tmp_path / "span")
    _write(plugin, "observe", _text_of(plugin, "observe").replace(
        "1. A first word", "Never run `vsdd obs nosuch` here.\n\n1. A first word", 1))
    problems = command_problems(plugin)
    assert problems and any("obs nosuch" in problem for problem in problems), problems

    # s4: a vsdd-factory: span naming no roster skill or agent is named, with
    # or without the command's slash.
    plugin = _scratch(tmp_path / "names")
    _write(plugin, "retro", _text_of(plugin, "retro").replace("/vsdd-factory:author", "/vsdd-factory:authr", 1))
    problems = command_problems(plugin)
    assert problems and any("authr" in problem for problem in problems), problems

    # s4: a vsdd-factory: name standing bare in the prose, outside backticks
    # (M2's typed skill), is held to the roster too (WR-skills-tools-6).
    plugin = _scratch(tmp_path / "setpu")
    _write(plugin, "research", _text_of(plugin, "research").replace(
        "Run /vsdd-factory:setup,", "Run /vsdd-factory:setpu,", 1))
    problems = command_problems(plugin)
    assert problems and any("setpu" in problem for problem in problems), problems

    # s1, F-g: a ${CLAUDE_} variable, a Markdown link and a skills/ path
    # outside a text line are each named.
    plugin = _scratch(tmp_path / "f-g-variable")
    _write(plugin, "observe", _text_of(plugin, "observe").replace(
        "6. Exit 2: show", "Read ${CLAUDE_PLUGIN_DATA} first.\n\n6. Exit 2: show", 1))
    problems = frame_problems(plugin)
    assert problems and any("${CLAUDE_" in problem for problem in problems), problems
    plugin = _scratch(tmp_path / "f-g-link")
    _write(plugin, "observe", _text_of(plugin, "observe").replace(
        "6. Exit 2: show", "See [the guide](https://example.com).\n\n6. Exit 2: show", 1))
    problems = frame_problems(plugin)
    assert problems and any("Markdown link" in problem for problem in problems), problems
    plugin = _scratch(tmp_path / "f-g-path")
    _write(plugin, "observe", _text_of(plugin, "observe").replace(
        "6. Exit 2: show", "Read skills/observe/SKILL.md first.\n\n6. Exit 2: show", 1))
    problems = frame_problems(plugin)
    assert problems and any("skills/" in problem for problem in problems), problems

    # F-g holds inside a fence too: the four files hold no text block, so a
    # ${CLAUDE_} variable on a block line is a fault as well
    # (WR-skills-tools-8, part 3).
    plugin = _scratch(tmp_path / "f-g-fence")
    _write(plugin, "observe", _text_of(plugin, "observe").replace(
        "vsdd obs status --json", "sh ${CLAUDE_PLUGIN_ROOT}/bin/vsdd obs status --json", 1))
    problems = frame_problems(plugin)
    assert problems and any("${CLAUDE_" in problem for problem in problems), problems

    # F-g, the defaulted form on its own: a prose line of research holding
    # only the defaulted expansion is named (WR-skills-tools-C2-1). With a
    # pattern that lets the defaulted form through -- the bare-plus-closed
    # \$CLAUDE_[A-Z0-9_]|\$\{CLAUDE_[A-Z0-9_]+\}, and the old brace-closed
    # one, which cannot read the :-., the line goes unnamed and the case
    # fails: the break for the defaulted form.
    plugin = _scratch(tmp_path / "f-g-defaulted")
    _write(plugin, "research", _text_of(plugin, "research").replace(
        "Run /vsdd-factory:setup,",
        "The plugin's files are under ${CLAUDE_PLUGIN_ROOT:-.}.\n\nRun /vsdd-factory:setup,",
        1,
    ))
    problems = frame_problems(plugin)
    assert problems and any("${CLAUDE_PLUGIN_ROOT:-.}" in problem for problem in problems), problems

    # F-g, the bare form on its own, in its own tree so the defaulted
    # spelling of a shared line cannot name it for it
    # (WR-skills-tools-C2-1). With a pattern that lets the bare form through
    # -- the brace-requiring \$\{CLAUDE_[A-Z0-9_], and the old brace-closed
    # one -- the line goes unnamed and the case fails: the break for the
    # bare form.
    plugin = _scratch(tmp_path / "f-g-bare")
    _write(plugin, "research", _text_of(plugin, "research").replace(
        "Run /vsdd-factory:setup,",
        "The plugin's files are under $CLAUDE_PLUGIN_ROOT.\n\nRun /vsdd-factory:setup,",
        1,
    ))
    problems = frame_problems(plugin)
    assert problems and any("$CLAUDE_PLUGIN_ROOT" in problem for problem in problems), problems

    # s5: a block line added with no corpus entry is named.
    plugin = _scratch(tmp_path / "corpus")
    _write(plugin, "observe", _text_of(plugin, "observe").replace("vsdd obs status --json", "vsdd obs status --json\nvsdd obs status --wide --json"))
    problems = corpus_tie_problems(plugin)
    assert problems and any("--wide" in problem or "no corpus entry" in problem for problem in problems), problems

    # s5: M1 naming another command is named -- the tie is derived from the
    # file, so a drifted M1 stops matching the corpus's one retire entry
    # (WR-skills-tools-C1-1).
    plugin = _scratch(tmp_path / "retire")
    _write(plugin, "research", _text_of(plugin, "research").replace("vsdd retire '<path>'", "vsdd remove '<path>'"))
    problems = corpus_tie_problems(plugin)
    assert problems and any("retire" in problem for problem in problems), problems

    # s6: the person-only form in the block is named.
    plugin = _scratch(tmp_path / "person")
    _write(plugin, "observe", _text_of(plugin, "observe").replace("vsdd obs up --json", "vsdd obs up --adopt --json"))
    problems = no_person_only_no_workflow_problems(plugin)
    assert problems and any("--adopt" in problem for problem in problems), problems

    # s6: the person-only flag late in the call is named -- the gate's own
    # matcher reads an entry's flag anywhere in the call
    # (WR-skills-tools-9).
    plugin = _scratch(tmp_path / "person-flag")
    _write(plugin, "observe", _text_of(plugin, "observe").replace(
        "vsdd obs up --json", "vsdd obs up --json --adopt", 1))
    problems = no_person_only_no_workflow_problems(plugin)
    assert problems and any("--adopt" in problem for problem in problems), problems

    # s7: a denied fact place is named.
    plugin = _scratch(tmp_path / "runs")
    _write(plugin, "retro", _text_of(plugin, "retro").replace(
        "- `research/` (earlier retrospectives)",
        "- `research/` (earlier retrospectives)\n- `local/runs/` (the run records)",
    ))
    problems = fact_place_problems(plugin)
    assert problems and any("local/runs" in problem and "denied" in problem for problem in problems), problems
