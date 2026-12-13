"""The lint checks over every shipped file, as pure functions (package B6).

Each function returns ``list[str]``, empty when the input is clean; an input
that cannot be read yields a problem beginning ``cannot measure:``. Nothing
here raises of its own: a table that does not parse errors the test that loads
it, and ``tools/check.py``'s ``CheckError`` travels from ``design_path``.

The switch ``COMPLETE`` turns the waiting halves on (decision D4), and it is
on (``lint-close``, B6): the mention and caller checks hold names to the
registered commands alone, for every design command is one; the reach check
demands every method file be tied to the workflows; the changelog's clause
(c) holds. With the switch off -- a call site's ``complete=False`` -- the
names were the registered ones with the design's beside them, and those
halves waited.

Plain data lives beside this module: ``dead-words.toml`` (L-DEAD's vocabulary)
and ``checks.toml`` (where each check lives, and what of it waits).
"""

from __future__ import annotations

import importlib.util
import re
import subprocess
import sys
import tomllib
from collections import deque
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"

_TRUTH = tomllib.loads((NEXT / "tests" / "lint" / "roster.toml").read_text(encoding="utf-8"))


def _load_check_module():
    """tools/check.py, loaded once: ``design_path`` and ``CheckError`` are its."""
    spec = importlib.util.spec_from_file_location("vsdd_check_shipped_lint", NEXT / "tools" / "check.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


_check = _load_check_module()

#: The one switch of the two-sided checks (D2 of the lint's close), on. It is
#: ``tools/check.py``'s object, re-exported (the same object); ``lint-close``
#: (B6) turned it on.
COMPLETE = _check.COMPLETE


# ---------------------------------------------------------------------------
# The trees and their texts


def plugin_tree(tmp_path, files) -> Path:
    """A plugin-shaped tree under ``tmp_path``: ``files`` maps a POSIX relative
    path to text or bytes; parents are made; the plugin root comes back. The
    tests' builder — no fixture file is shipped."""
    root = Path(tmp_path) / "plugin"
    for rel, content in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content, encoding="utf-8")
    return root


def shipped_files(plugin: Path) -> list[Path]:
    """Every regular file of the plugin, sorted; none with a ``__pycache__``
    part, which is a generated directory however deep it hides."""
    files = [
        path
        for path in sorted(plugin.rglob("*"))
        if path.is_file() and "__pycache__" not in path.parts
    ]
    files.sort(key=lambda p: p.relative_to(plugin).as_posix())
    return files


def shipped_texts(plugin: Path) -> tuple[dict, list]:
    """Text by POSIX path, and a problem for each file but the icon that is
    not UTF-8. The icon ships as bytes and is read as bytes by the checks that
    want it."""
    texts: dict[str, str] = {}
    problems: list[str] = []
    icon = ".claude-plugin/icon.png"
    for path in shipped_files(plugin):
        rel = path.relative_to(plugin).as_posix()
        if rel == icon:
            continue
        try:
            texts[rel] = path.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            problems.append(f"cannot measure: {rel} is not UTF-8: {exc}")
    return texts, problems


# ---------------------------------------------------------------------------
# L-SKILL


def _frontmatter(text: str):
    """The platform's frontmatter reader, or ``(None, error)`` for a block it
    refuses."""
    if sys.path[0] != str(PLUGIN / "py"):
        sys.path.insert(0, str(PLUGIN / "py"))
    from vsdd.frontmatter import FrontmatterError, parse

    try:
        return parse(text), None
    except FrontmatterError as exc:
        return None, str(exc)


SKILL_KEYS = {
    "name",
    "description",
    "argument-hint",
    "disable-model-invocation",
    "context",
    "agent",
    "when_to_use",
}


def skill_problems(plugin: Path, roster) -> list:
    """L-SKILL over each directory of ``skills/``: SKILL.md present, parsable,
    within the key set of topics/skill-file.md, named as its directory and no
    workflow, within the character and line budgets, its invocation mode the
    roster's, and its relative links resolvable."""
    problems: list[str] = []
    skills_dir = plugin / "skills"
    roster_skills = roster.get("skills") or {}
    workflows = set(roster.get("workflows") or {})
    budgets = roster.get("budgets") or {}
    line_cap = int(budgets.get("skill_file_lines", 150))
    if not skills_dir.is_dir():
        return ["cannot measure: no skills directory under the plugin"]
    for directory in sorted(p for p in skills_dir.iterdir() if p.is_dir()):
        skill_md = directory / "SKILL.md"
        label = f"skills/{directory.name}/SKILL.md"
        if not skill_md.is_file():
            problems.append(f"{label}: absent")
            continue
        try:
            text = skill_md.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            problems.append(f"cannot measure: {label} is not UTF-8: {exc}")
            continue
        meta, error = _frontmatter(text)
        if error is not None or meta is None:
            problems.append(f"cannot measure: {label} frontmatter does not parse: {error}")
            continue
        unknown = set(meta) - SKILL_KEYS
        if unknown:
            problems.append(
                f"{label}: frontmatter keys outside topics/skill-file.md: {sorted(unknown)}"
            )
        name = meta.get("name")
        if name != directory.name:
            problems.append(f"{label}: name {name!r} is not the directory's ({directory.name!r})")
        if name in workflows:
            problems.append(f"{label}: names the workflow {name!r}; a skill is no workflow")
        description = str(meta.get("description") or "")
        when = str(meta.get("when_to_use") or "")
        if len(description) + len(when) > 1536:
            problems.append(
                f"{label}: description plus when_to_use is {len(description) + len(when)} "
                "characters, over the platform's 1536"
            )
        mode = roster_skills.get(directory.name)
        if mode is None:
            problems.append(f"{label}: no roster row for the skill {directory.name!r}")
        elif mode == "person":
            if meta.get("disable-model-invocation") is not True:
                problems.append(
                    f"{label}: the roster's person skills carry disable-model-invocation: true"
                )
        elif mode == "both":
            if "disable-model-invocation" in meta:
                problems.append(
                    f"{label}: the roster's both skill carries no disable-model-invocation key"
                )
            if len(description) > 400:
                problems.append(
                    f"{label}: the model-visible description is {len(description)} "
                    "characters, over the roster's 400"
                )
        context = meta.get("context")
        agent = meta.get("agent")
        if (context == "fork") != (agent is not None):
            problems.append(
                f"{label}: context: fork and agent name one another; neither appears alone"
            )
        if context == "fork" and agent is not None:
            agent_text = str(agent)
            if not agent_text.startswith("vsdd-factory:"):
                problems.append(f"{label}: agent {agent!r} is named without the vsdd-factory: prefix")
            elif agent_text.removeprefix("vsdd-factory:") not in (roster.get("agents") or {}):
                problems.append(f"{label}: agent {agent!r} is no roster agent")
        lines = len(text.splitlines())
        if lines > line_cap:
            problems.append(f"{label}: {lines} lines, over the roster's {line_cap}")
        problems.extend(_relative_link_problems(skill_md, text, label))
    return problems


#: A URI scheme ('https:', 'mailto:'): the target is no relative path. A dot
#: is no scheme character of the lint's reading, so a link to
#: ``missing.md:12`` stays a relative path with a line suffix (WR-lint-15).
_URI_SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+-]*:")


def _relative_link_problems(skill_md: Path, text: str, label: str) -> list:
    """A relative Markdown link's target exists (CommonMark destinations, a
    title beside them, balanced parentheses and reference definitions; links
    inside code are literal and unread; anchors, absolute, templated and
    schemed targets are not the lint's reading)."""
    problems = []
    for target in link_targets(text):
        if target.startswith(("#", "/", "${")) or _URI_SCHEME_RE.match(target):
            continue
        clean = _unpunctuated(target).split("#", 1)[0]
        if not clean:
            continue
        if not (skill_md.parent / clean).exists():
            problems.append(f"{label}: the link {target!r} names nothing beside it")
    return problems


# ---------------------------------------------------------------------------
# L-BUDGET


def budget_problems(plugin: Path, roster) -> list:
    """L-BUDGET: at most ``model_visible_skills`` skills without
    ``disable-model-invocation: true``; the agent descriptions plus the visible
    skills' description and when_to_use within ``listed_description_chars``."""
    budgets = roster.get("budgets") or {}
    visible_max = int(budgets.get("model_visible_skills", 0))
    chars_max = int(budgets.get("listed_description_chars", 0))
    problems: list[str] = []
    agents_dir = plugin / "agents"
    agent_files = sorted(agents_dir.glob("*.md")) if agents_dir.is_dir() else []
    if not agent_files:
        return ["cannot measure: no agent files under the plugin, so no listed description is countable"]
    total = 0
    for path in agent_files:
        meta, error = _frontmatter(path.read_text(encoding="utf-8"))
        if meta is None:
            problems.append(f"cannot measure: agents/{path.name} frontmatter does not parse: {error}")
            continue
        total += len(str(meta.get("description") or ""))
    visible = 0
    skills_dir = plugin / "skills"
    if skills_dir.is_dir():
        for directory in sorted(p for p in skills_dir.iterdir() if p.is_dir()):
            skill_md = directory / "SKILL.md"
            if not skill_md.is_file():
                continue
            meta, error = _frontmatter(skill_md.read_text(encoding="utf-8"))
            if meta is None:
                problems.append(
                    f"cannot measure: skills/{directory.name}/SKILL.md frontmatter does not parse: {error}"
                )
                continue
            if meta.get("disable-model-invocation") is not True:
                visible += 1
                total += len(str(meta.get("description") or ""))
                total += len(str(meta.get("when_to_use") or ""))
    if visible > visible_max:
        problems.append(
            f"L-BUDGET: {visible} skills are model-visible, over the roster's budget of {visible_max}"
        )
    if total > chars_max:
        problems.append(
            f"L-BUDGET: the listed descriptions total {total} characters, "
            f"over the roster's budget of {chars_max}"
        )
    return problems


# ---------------------------------------------------------------------------
# L-XREF


def command_names(complete: bool) -> set:
    """The names a ``vsdd`` mention may have, as word tuples. While the build
    runs (``complete`` false) a real subcommand is a registered command or one
    of the design's, read only through ``design_path`` (D5); with ``complete``
    the registered ones alone, for by then every design command is one."""
    names = set(command_names_registered())
    if not complete:
        names |= set(command_names_design())
    return names


def command_names_registered() -> set:
    if sys.path[0] != str(PLUGIN / "py"):
        sys.path.insert(0, str(PLUGIN / "py"))
    from vsdd.cli.dispatch import commands

    return set(commands())


def command_names_design() -> set:
    """The words before the first flag in the first heading, ``# ``vsdd <words>` ```,
    of each ``commands/*.md`` (D5). A file without that heading: cannot measure."""
    commands_dir = _check.design_path("commands")
    names: set = set()
    for path in sorted(commands_dir.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        found = re.search(r"(?m)^# `vsdd ([^`]+)`", text)
        if found is None:
            raise _check.CheckError(
                f"cannot measure: commands/{path.name} has no '# `vsdd ...`' heading to read "
                "the command's words from"
            )
        words: list[str] = []
        for token in found.group(1).split():
            if token.startswith("-"):
                break
            words.append(token)
        if words:
            names.add(tuple(words))
    return names


_PLACEHOLDER_RE = re.compile(r"<[^`>\n]*>")
_WORD_RE = re.compile(r"[a-z][a-z-]*")


def _span_words(span: str) -> list:
    """The command's words of a backticked span (D6): flags and
    ``<placeholders>`` dropped, ``vsdd`` and ``-C`` with them."""
    without_flags = re.sub(r"(?<!\w)--?\S*", " ", span)
    without_flags = re.sub(r"(?<![\w-])-[A-Za-z]\b", " ", without_flags)
    without_placeholders = _PLACEHOLDER_RE.sub(" ", without_flags)
    return [w for w in _WORD_RE.findall(without_placeholders) if w not in ("vsdd", "C")]


def inline_spans(text: str):
    """The backticked spans of the prose blocks, read the way CommonMark reads
    them (D6, WR-lint-15): a block pass takes the fenced code (by character
    and run length), the indented code and the HTML comment blocks out, then
    the inline pass pairs equal-length backtick runs per paragraph, so a span
    never pairs across a paragraph break and an escaped backtick is literal.
    A span's one leading and trailing space is stripped."""
    for block in _blocks(text):
        body = _HTML_COMMENT_RE.sub("  ", block)
        for open_end, close_start in _code_spans(body):
            content = body[open_end:close_start]
            if (len(content) >= 2 and content[0] == " " and content[-1] == " "
                    and content.strip(" ") != ""):
                content = content[1:-1]
            yield content


#: ASCII punctuation: a backslash before one escapes it, so the character
#: that follows opens no span, link or bracket of the inline reading.
_ASCII_PUNCT = set("!\"#$%&'()*+,-./:;<=>?@[\\]^`{|}~")

_FENCE_RUN_RE = re.compile(r"(`{3,}|~{3,})")

_HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.S)


#: An ATX heading: one to six ``#`` followed by a space or the line's end.
_ATX_RE = re.compile(r"#{1,6}(?:\s|$)")

#: A list marker at the level's left margin: a bullet or a number with its
#: dot or parenthesis, followed by the content it introduces.
_LIST_MARKER_RE = re.compile(r"(?:[-*+]|\d{1,9}[.)])(?:\s+|$)")

#: A block quote's ``>`` and its one optional space: a line that opens with
#: it is quoted, and the quote markers are stripped by ``_QUOTE_ALL_RE``.
_QUOTE_RE = re.compile(r"^ {0,3}> ?")

#: Every leading block-quote level of a line, taken at once, so nesting k
#: deep costs one pass and not k: each ``>`` takes its one optional space,
#: and a line of markers alone reads as a blank line of the content, which
#: breaks the paragraph there as the levels' own blank lines would.
_QUOTE_ALL_RE = re.compile(r"^ {0,3}(?:> ?)+")


def _blocks(text: str) -> list[str]:
    """The prose blocks of ``text``, in the reading of decision D6 of the
    lint's close (WR-lint-15): tabs expand to 4-column stops; a block quote's
    ``>`` and a list item's content column are stripped and the content is
    read as blocks of its own, to any depth, by a loop and never by a
    recursion; an ATX heading is a block; a fence opens indented at most 3
    and closes on a run of its own character, at least as long, indented at
    most 3; indented code is 4 columns inside its container and never
    interrupts a paragraph; an HTML comment block is taken out. The rest is
    paragraphs, which end at a blank line; an inline reading never reaches
    across a paragraph break."""
    blocks: list[str] = []
    results: deque = deque(_read_level([line.expandtabs(4) for line in text.split("\n")]))
    while results:
        kind, payload = results.popleft()
        if kind == "block":
            blocks.append(payload)
        else:
            results.extendleft(reversed(_read_level(payload)))
    return blocks


def _read_level(lines: list[str]) -> list[tuple]:
    """One container level: the leaf blocks of ``lines`` and the container
    contents to read as levels of their own, in text order. A ``("block",
    text)`` result is a leaf block; a ``("group", lines)`` result is a
    container's content, read at the next turn of the loop in ``_blocks``."""
    results: list[tuple] = []
    para: list[str] = []

    def flush() -> None:
        if para:
            results.append(("block", "\n".join(para)))
            para.clear()

    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        stripped = line.lstrip(" ")
        indent = len(line) - len(stripped)
        if stripped == "":
            flush()
            i += 1
            continue
        started = bool(para)
        opening = _FENCE_RUN_RE.match(stripped) if indent <= 3 else None
        if opening is not None and not (
            opening.group(1)[0] == "`" and "`" in stripped[len(opening.group(1)):]
        ):
            flush()
            fence_run, char = opening.group(1), opening.group(1)[0]
            i += 1
            while i < n:
                closer = lines[i]
                closer_indent = len(closer) - len(closer.lstrip(" "))
                closing = _FENCE_RUN_RE.match(closer.lstrip(" ")) if closer_indent <= 3 else None
                if (closing is not None and closing.group(1)[0] == char
                        and len(closing.group(1)) >= len(fence_run)
                        and closer.lstrip(" ").rstrip() == closing.group(1)):
                    break
                i += 1
            i += 1
            continue
        if indent <= 3 and stripped.startswith("<!--"):
            flush()
            while i < n and "-->" not in lines[i]:
                i += 1
            i += 1
            continue
        if indent >= 4 and not started:
            i += 1
            while i < n:
                following = lines[i]
                follow_indent = len(following) - len(following.lstrip(" "))
                if following.strip() == "" or follow_indent >= 4:
                    i += 1
                else:
                    break
            continue
        quoted = _QUOTE_RE.match(line) if indent <= 3 else None
        if quoted is not None:
            flush()
            group: list[str] = []
            while i < n:
                found = _QUOTE_RE.match(lines[i])
                if found is not None:
                    group.append(_QUOTE_ALL_RE.sub("", lines[i]))
                    i += 1
                    continue
                break
            results.append(("group", group))
            continue
        marked = _LIST_MARKER_RE.match(stripped) if indent <= 3 else None
        if marked is not None:
            flush()
            column = indent + marked.end()
            group = [line[column:] if len(line) >= column else ""]
            i += 1
            blanks: list[str] = []
            while i < n:
                if lines[i].strip() == "":
                    blanks.append("")
                    i += 1
                    continue
                follow_indent = len(lines[i]) - len(lines[i].lstrip(" "))
                if follow_indent >= column:
                    group.extend(blanks)
                    blanks = []
                    group.append(lines[i][column:] if len(lines[i]) >= column else "")
                    i += 1
                    continue
                break
            results.append(("group", group))
            continue
        if indent <= 3 and _ATX_RE.match(stripped) is not None:
            flush()
            results.append(("block", line))
            i += 1
            continue
        para.append(line)
        i += 1
    flush()
    return results


def _code_spans(body: str) -> list[tuple[int, int]]:
    """The (open end, close start) offsets of ``body``'s code spans: a run of
    backticks pairs, in order, with the next run of its length; a backslash-
    escaped backtick belongs to no run."""
    spans: list[tuple[int, int]] = []
    open_runs: list[tuple[int, int]] = []  # (start, end) of unmatched opening runs
    i, n = 0, len(body)
    while i < n:
        char = body[i]
        if char == "\\" and i + 1 < n and body[i + 1] in _ASCII_PUNCT:
            i += 2
            continue
        if char != "`":
            i += 1
            continue
        j = i
        while j < n and body[j] == "`":
            j += 1
        length = j - i
        for k in range(len(open_runs) - 1, -1, -1):
            start, end = open_runs[k]
            if end - start == length:
                open_runs.pop(k)
                spans.append((end, i))
                break
        else:
            open_runs.append((i, j))
        i = j
    return spans


def _mask_code(body: str) -> str:
    """``body`` with its code spans' content blanked, so a link inside code is
    literal and unread; the offsets survive, the reading does not."""
    pieces: list[str] = []
    last = 0
    for open_end, close_start in _code_spans(body):
        pieces.append(body[last:open_end])
        pieces.append(" " * (close_start - open_end))
        last = close_start
    pieces.append(body[last:])
    return "".join(pieces)


def link_targets(text: str) -> list[str]:
    """The destinations of ``text``'s links, in CommonMark's reading: inline
    links (a bare destination carries balanced parentheses, a title may sit
    beside it), reference links through their definitions, and the shorthand
    ``[label]`` form; code is masked out first, so a link inside it is
    literal and unread (WR-lint-15)."""
    bodies = []
    for block in _blocks(text):
        body = _HTML_COMMENT_RE.sub("  ", block)
        bodies.append(_mask_code(body))
    definitions: dict[str, str] = {}
    for body in bodies:
        _scan_links(body, definitions, None)
    targets: list[str] = []
    for body in bodies:
        _scan_links(body, definitions, targets)
    return targets


def _scan_links(body: str, definitions: dict[str, str], targets: list[str] | None) -> None:
    """One link scan of ``body``. With ``targets`` None the reference
    definitions are collected -- read only at a paragraph's start (D6): a
    definition begins the block, or follows a run of definition lines. With
    ``targets``, the link destinations are appended to it and the
    definitions are read."""
    i, n = 0, len(body)
    last_definition_end = -1
    while i < n:
        char = body[i]
        if char == "\\" and i + 1 < n and body[i + 1] in _ASCII_PUNCT:
            i += 2
            continue
        if char != "[":
            i += 1
            continue
        close = _closing_bracket(body, i)
        if close < 0:
            i += 1
            continue
        label = body[i + 1:close]
        after = close + 1
        if after < n and body[after] == ":" and targets is None:
            at_paragraph_start = not body[:i].strip() or (
                last_definition_end >= 0 and not body[last_definition_end:i].strip()
            )
            if not at_paragraph_start:
                i = close + 1
                continue
            destination, end = _definition_target(body, after + 1)
            if destination is not None:
                definitions[label.strip().lower()] = destination
                last_definition_end = end
                i = end
                continue
        if after < n and body[after] == "(":
            parsed = _inline_destination(body, after)
            if parsed is not None:
                if targets is not None:
                    targets.append(parsed[0])
                i = parsed[1]
                continue
        if after < n and body[after] == "[":
            stop = _closing_bracket(body, after)
            if stop > after:
                if targets is not None:
                    key = (body[after + 1:stop] or label).strip().lower()
                    if key in definitions:
                        targets.append(definitions[key])
                i = stop + 1
                continue
        if targets is not None and body[after:after + 1] != ":":
            key = label.strip().lower()
            if key in definitions:
                targets.append(definitions[key])
        i = close + 1


def _closing_bracket(body: str, start: int) -> int:
    """The first unescaped ``]`` after ``start`` that the opening ``[`` at
    ``start`` pairs with: link text balances brackets (D6), so an unescaped
    ``[`` inside opens a level of its own. -1 when it never closes."""
    depth = 0
    i, n = start + 1, len(body)
    while i < n:
        char = body[i]
        if char == "\\" and i + 1 < n and body[i + 1] in _ASCII_PUNCT:
            i += 2
            continue
        if char == "[":
            depth += 1
        elif char == "]":
            if depth == 0:
                return i
            depth -= 1
        i += 1
    return -1


_TITLE_CLOSERS = {"\"": "\"", "'": "'", "(": ")"}


def _skip_title(body: str, i: int, n: int) -> int:
    """Past a title (double, single or parenthesized quotation) that begins
    at ``i``; the index of its end when there is one, else ``i``."""
    if i < n and body[i] in _TITLE_CLOSERS:
        end = body.find(_TITLE_CLOSERS[body[i]], i + 1)
        if end > 0:
            return end + 1
    return i


def _definition_target(body: str, i: int) -> tuple[str | None, int]:
    """A reference definition's destination after its colon: ``<target>`` or
    a bare run with no whitespace, a title optionally beside it."""
    n = len(body)
    j = i
    while j < n and body[j] in " \t":
        j += 1
    if j < n and body[j] == "<":
        end = body.find(">", j + 1)
        if end < 0:
            return None, j
        target = body[j + 1:end]
        j = end + 1
    else:
        start = j
        while j < n and not body[j].isspace():
            j += 1
        target = body[start:j]
    while j < n and body[j] in " \t":
        j += 1
    j = _skip_title(body, j, n)
    return target or None, j


def _inline_destination(body: str, i: int):
    """An inline link's destination and the index past the link: the angle
    form, or a bare destination with balanced parentheses, an optional title
    beside it (WR-lint-15 (9)). ``None`` when the link never closes."""
    n = len(body)
    j = i + 1
    while j < n and body[j] in " \t":
        j += 1
    if j < n and body[j] == "<":
        end = body.find(">", j + 1)
        if end < 0:
            return None
        target = body[j + 1:end]
        j = end + 1
    else:
        depth = 0
        start = j
        while j < n:
            char = body[j]
            if char == "\\" and j + 1 < n and body[j + 1] in _ASCII_PUNCT:
                j += 2
                continue
            if char.isspace():
                break
            if char == "(":
                depth += 1
            elif char == ")":
                if depth == 0:
                    break
                depth -= 1
            j += 1
        target = body[start:j]
    k = j
    while k < n and body[k] in " \t":
        k += 1
    after = _skip_title(body, k, n)
    if after != k and after < n and body[after] == ")":
        return target, after + 1
    if j < n and body[j] == ")":
        return target, j + 1
    return None


def mention_problems(texts, names) -> list:
    """L-XREF's mention half: every backticked span of a ``.md`` file whose
    first word is exactly ``vsdd`` or ``gate`` names a command — its first k
    words, k at least 1, are a name in ``names``, or no word is left (flags
    and placeholders alone). ``vsdd-factory:`` references and names spelled
    with a hyphen (``vsdd-factory``, ``gate-guard``) are no subcommand of
    theirs to read. What follows a command's words is not read. The keys of
    ``texts`` are labels (POSIX paths, or a file stem) echoed in the problems;
    only the ``.md`` files are read, the way the design words the check."""
    problems: list[str] = []
    for path, text in sorted(texts.items()):
        if not path.endswith(".md"):
            continue
        for span in inline_spans(text):
            if span.startswith("vsdd-factory:") or not re.match(r"(?:vsdd|gate)(?:\s|$)", span):
                continue
            words = _span_words(span)
            if not words:
                continue
            known = any(tuple(words[:k]) in names for k in range(1, len(words) + 1))
            if not known:
                problems.append(
                    f"{path}: names the vsdd subcommand {' '.join(words)!r}, which is not a command"
                )
    return problems


_ROOT_PATH_RE = re.compile(r"\$\{CLAUDE_PLUGIN_ROOT\}/([A-Za-z0-9._/-]*)")

#: Sentence punctuation a citation or path may end at in prose; the grammar
#: ends before it, for a full stop is not part of the path.
_TRAILING_PUNCTUATION = ".,:;!?"


def _unpunctuated(path: str) -> str:
    return path.rstrip(_TRAILING_PUNCTUATION)


def root_path_problems(texts, plugin: Path) -> list:
    """L-XREF's path half: every ``${CLAUDE_PLUGIN_ROOT}/<path>`` exists; the
    path ends before the sentence punctuation a citation may trail."""
    problems: list[str] = []
    for path, text in sorted(texts.items()):
        for rel in (_unpunctuated(hit) for hit in _ROOT_PATH_RE.findall(text)):
            if not rel:
                continue
            if not (plugin / rel).exists():
                problems.append(f"{path}: ${{CLAUDE_PLUGIN_ROOT}}/{rel} exists nowhere in the plugin")
    return problems


# ---------------------------------------------------------------------------
# L-DEAD


def dead_words() -> dict:
    """L-DEAD's vocabulary from ``dead-words.toml``: ``phrases``, ``agents``,
    ``skills``. A table that does not parse errors the caller."""
    return tomllib.loads((NEXT / "tests" / "lint" / "dead-words.toml").read_text(encoding="utf-8"))


_TOKEN_RE = re.compile(r"[A-Za-z0-9_-]+")


def dead_word_problems(texts, words) -> list:
    """L-DEAD: no phrase as a substring; no dropped name as a whole token. An
    empty word list cannot measure (5.1): the check would read nothing."""
    problems: list[str] = []
    phrases = words.get("phrases") or []
    dropped = list((words.get("agents") or [])) + list((words.get("skills") or []))
    if not phrases and not dropped:
        return ["cannot measure: the dead-word table holds no phrase and no dropped name"]
    for path, text in sorted(texts.items()):
        tokens = set(_TOKEN_RE.findall(text))
        for phrase in phrases:
            if phrase in text:
                problems.append(f"{path}: carries the old-system phrase {phrase!r}")
        for name in dropped:
            if name in tokens:
                problems.append(f"{path}: names the dropped {name!r}")
    return problems


# ---------------------------------------------------------------------------
# L-METHOD


def step_tie_problems(methods, steps) -> list:
    """L-METHOD's tie: each method of a row of ``step-methods.toml`` has, in
    ``methods.toml``, an owner among the row's agents; a row noted
    ``positional`` pairs ``agents[n]`` with ``methods[n]``."""
    problems: list[str] = []
    for row in steps:
        agents = list(row.get("agents") or [])
        row_methods = list(row.get("methods") or [])
        note = str(row.get("note") or "")
        where = f"{row.get('workflow', '?')}/{row.get('stage', '?')}"
        if "positional" in note:
            if len(agents) != len(row_methods):
                problems.append(
                    f"{where}: the positional row pairs {len(agents)} agents with "
                    f"{len(row_methods)} methods"
                )
                continue
            for agent, method in zip(agents, row_methods):  # agents[n] owns methods[n]
                owners = set((methods.get(method) or {}).get("owner") or [])
                if agent not in owners:
                    problems.append(
                        f"{where}: the method {method!r} is owned by {sorted(owners) or 'nobody'} "
                        f"in tables/methods.toml, not by the positional agent {agent!r}"
                    )
        else:
            for method in row_methods:
                owners = set((methods.get(method) or {}).get("owner") or [])
                if not owners & set(agents):
                    problems.append(
                        f"{where}: the method {method!r} is owned by {sorted(owners) or 'nobody'} "
                        f"in tables/methods.toml, by no agent of the row"
                    )
    return problems


def reach_problems(plugin: Path, methods, steps, kinds, complete: bool) -> list:
    """L-METHOD's reach, the half that waits for ``complete`` (D4): every
    method file is in a row of ``step-methods.toml``, or a story kind's stage
    agent (its ``tests_agent`` or ``implement_agent``) owns it, or a
    ``SKILL.md`` names ``methods/<name>.md``. With ``complete`` false there is
    no problem: the files are still arriving."""
    if not complete:
        return []
    in_a_row: set = set()
    for row in steps:
        in_a_row.update(row.get("methods") or [])
    stage_agents: set = set()
    for kind in kinds:
        for key in ("tests_agent", "implement_agent"):
            agent = kind.get(key)
            if isinstance(agent, str) and agent:
                stage_agents.add(agent)
    kind_owned: set = set()
    for name, spec in methods.items():
        if stage_agents & set((spec or {}).get("owner") or []):
            kind_owned.add(name)
    named_by_skill = set()
    skills_dir = plugin / "skills"
    if skills_dir.is_dir():
        for skill_md in skills_dir.glob("*/SKILL.md"):
            text = skill_md.read_text(encoding="utf-8")
            named_by_skill.update(re.findall(r"methods/([a-z0-9-]+)\.md", text))
    problems: list[str] = []
    methods_dir = plugin / "methods"
    if not methods_dir.is_dir():
        return [f"cannot measure: {methods_dir} holds no methods directory"]
    for path in sorted(methods_dir.glob("*.md")):
        name = path.stem
        if name in in_a_row or name in kind_owned or name in named_by_skill:
            continue
        problems.append(
            f"methods/{name}.md is reached by no step row, no story kind's stage and no skill"
        )
    return problems


# ---------------------------------------------------------------------------
# L-TEMPLATE


_ASSET_RE = re.compile(r"`?(assets/[A-Za-z0-9._/-]+)`?")
_TEMPLATE_RE = re.compile(r"`?(templates/[A-Za-z0-9._/-]+\.md)`?")
_SKILL_PATH_RE = re.compile(r"skills/[A-Za-z0-9-]+/")


def citation_problems(plugin: Path) -> list:
    """L-TEMPLATE's citation half over ``methods/*.md``: each ``assets/<path>``
    and ``templates/<file>.md`` cited exists; nothing is copied from a skill's
    folder."""
    problems: list[str] = []
    methods_dir = plugin / "methods"
    if not methods_dir.is_dir():
        return [f"cannot measure: {methods_dir} holds no methods directory"]
    for path in sorted(methods_dir.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        for rel in (_unpunctuated(hit) for hit in _ASSET_RE.findall(text) + _TEMPLATE_RE.findall(text)):
            if not (plugin / rel).exists():
                problems.append(f"methods/{path.stem}.md cites {rel}, which exists nowhere in the plugin")
        for hit in _SKILL_PATH_RE.findall(text):
            problems.append(
                f"methods/{path.stem}.md names a skill's folder ({hit}...): nothing is copied from one"
            )
    return problems


# ---------------------------------------------------------------------------
# L-POLICY


def callers_problems(walls, names) -> list:
    """L-POLICY's callers half: the words of each ``[callers]`` entry before
    its first ``-`` word are a command or the start of one; an entry with no
    words passes. Held to the design's commands beside the registered ones
    while the build runs; the registered ones alone once complete."""
    problems: list[str] = []
    for group, entries in sorted((walls.get("callers") or {}).items()):
        for entry in entries or []:
            words = []
            for token in str(entry).split():
                if token.startswith("-"):
                    break
                words.append(token)
            if not words:
                continue
            words = tuple(words)
            if not any(name[: len(words)] == words for name in names):
                problems.append(
                    f"[callers] {group!r} grants {entry!r}, which is no registered command "
                    "nor the start of one"
                )
    return problems


def gates_table_problems(plugin: Path) -> list:
    """L-POLICY's gates half: there is no ``gates.toml``."""
    path = plugin / "py" / "vsdd" / "policy" / "gates.toml"
    if path.exists():
        return [f"{path.relative_to(plugin)} exists; the governed callers live in tables/callers.toml"]
    return []


# ---------------------------------------------------------------------------
# L-SIZE


#: L-SIZE's two caps (D8): every file is measured by ``st_size``; each file but
#: the icon is at most ``PLUGIN_FILE_MAX`` bytes, and all of them, the icon
#: included, are at most ``PLUGIN_TOTAL_MAX`` in all. The L-SIZE row of
#: ``rewrite/spec/tables/lint-checks.toml`` and the size bullet of
#: ``rewrite/spec/packaging/repo-layout.md`` state the same figures; the tie
#: test of ``TestSizeExamples`` holds each sentence to its constant, so the
#: three statements of the cap carry one number.
PLUGIN_TOTAL_MAX = 12 * 1024 * 1024
PLUGIN_FILE_MAX = 256 * 1024


def size_problems(plugin: Path, total_max=PLUGIN_TOTAL_MAX, file_max=PLUGIN_FILE_MAX) -> list:
    """L-SIZE: each file at most ``file_max`` bytes but the icon; all files, the
    icon included, at most ``total_max`` (D8: the sizes are ``st_size``)."""
    files = shipped_files(plugin)
    if not files:
        return [f"cannot measure: {plugin} holds no file at all"]
    problems: list[str] = []
    total = 0
    icon = ".claude-plugin/icon.png"
    for path in files:
        size = path.stat().st_size
        total += size
        rel = path.relative_to(plugin).as_posix()
        if rel != icon and size > file_max:
            problems.append(f"{rel} is {size} bytes, over the {file_max}-byte file cap")
    if total > total_max:
        problems.append(f"the plugin is {total} bytes in all, over the {total_max}-byte cap (icon included)")
    return problems


# ---------------------------------------------------------------------------
# L-DOC


_CHANGELOG_HEADING_RE = re.compile(r"^## (\[Unreleased\]|(\d+)\.(\d+)\.(\d+))(?: — (.+))?$")


def changelog_problems(text: str, version: str, tagged: bool, complete: bool) -> list:
    """L-DOC's changelog half (D9): a ``## `` heading is ``## [Unreleased]``,
    first only, or ``## <x.y.z>`` with an optional `` — <text>``; versions
    strictly descend as integer triples. With ``complete``, clause (c): an
    untagged ``version`` has its heading, whatever the count of headings."""
    problems: list[str] = []
    released: list = []
    unreleased_seen = False
    heading_seen = False
    for line in text.splitlines():
        if not line.startswith("## "):
            continue
        found = _CHANGELOG_HEADING_RE.match(line)
        if found is None:
            problems.append(f"the heading {line!r} is neither '## [Unreleased]' nor '## <x.y.z>' with ' — <text>'")
            heading_seen = True
            continue
        if found.group(1) == "[Unreleased]":
            if unreleased_seen:
                problems.append("a second '## [Unreleased]' heading")
            elif heading_seen:
                problems.append("the '## [Unreleased]' heading follows another heading; it comes first")
            unreleased_seen = True
        else:
            triple = (int(found.group(2)), int(found.group(3)), int(found.group(4)))
            if released and triple >= released[0]:
                problems.append(
                    f"the version {triple[0]}.{triple[1]}.{triple[2]} does not strictly descend "
                    f"below {released[0][0]}.{released[0][1]}.{released[0][2]}"
                )
            released.insert(0, triple)
        heading_seen = True
    if complete and not tagged and not _has_version_heading(text, version):
        problems.append(f"the untagged version {version} has no ## {version} heading")
    return problems


def _has_version_heading(text: str, version: str) -> bool:
    for line in text.splitlines():
        if line.startswith("## ") and line[3:].split(" ")[0].split(" — ")[0] == version:
            return True
    return False


def _tag_name(version: str) -> str:
    """The tag a release of ``version`` makes: ``tools/release.py``'s
    ``tag_name``, read from its one home and never retyped (RT-F3)."""
    spec = importlib.util.spec_from_file_location("vsdd_release_shipped_lint", NEXT / "tools" / "release.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module.tag_name(version)


def version_tagged(next_dir: Path, version: str) -> bool:
    """Whether the tag the release of ``version`` makes exists: the form
    ``vsdd-factory--v<version>`` of ``tools/release.py``'s ``tag_name``
    (RT-F3); the old form ``v<version>`` is not read. Outside a git work
    tree, or without git at all: cannot measure (``CheckError``, message (a)
    of the plan's section 3)."""
    try:
        probe = subprocess.run(
            ["git", "-C", str(next_dir), "rev-parse", "--is-inside-work-tree"],
            capture_output=True, text=True, timeout=60, check=False,
        )
    except FileNotFoundError as exc:
        raise _check.CheckError(f"cannot measure: git is not installed: {exc}") from exc
    if probe.returncode != 0 or probe.stdout.strip() != "true":
        raise _check.CheckError(
            f"cannot measure: {next_dir} is not inside a git work tree, so no tag can be read. "
            "Run the checks in a clone or a worktree, not in a copy."
        )
    try:
        listing = subprocess.run(
            ["git", "-C", str(next_dir), "tag", "--list", _tag_name(version)],
            capture_output=True, text=True, timeout=60, check=False,
        )
    except FileNotFoundError as exc:
        raise _check.CheckError(f"cannot measure: git is not installed: {exc}") from exc
    if listing.returncode != 0:
        raise _check.CheckError(f"cannot measure: git tag --list failed: {listing.stderr.strip()}")
    return bool(listing.stdout.strip())


# ---------------------------------------------------------------------------
# Step names (S4B-verdicts-2)


#: The workflow's stamped-region markers, composed so this module's own text
#: carries none of them (tools/build.py refuses the literal marker outside its
#: stamping scope).
_STAMPED_OPEN = "// " + ">>> " + "stamped:prelude"
_STAMPED_CLOSE = "// " + "<<< " + "stamped:prelude"


def _region_without_stamped_prelude(text: str) -> str:
    start = text.find(_STAMPED_OPEN)
    end = text.find(_STAMPED_CLOSE)
    if start < 0 or end < 0:
        return text
    return text[:start] + text[end + len(_STAMPED_CLOSE):]


def _without_comments(code: str) -> str:
    code = re.sub(r"/\*.*?\*/", lambda m: " " * len(m.group(0)), code, flags=re.S)
    return re.sub(
        r"//[^\n]*",
        lambda m: " " * len(m.group(0)),
        code,
    )


def _matched_region(text: str, open_at: int) -> tuple:
    """The end offset of the parenthesis or brace opened at ``open_at`` (the
    character there), honouring nesting, quotes and template literals. -1 when
    it never closes."""
    depth = 0
    i = open_at
    in_single = in_double = in_template = False
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "\\" and (in_single or in_double or in_template):
            i += 2
            continue
        if in_single:
            if ch == "'":
                in_single = False
        elif in_double:
            if ch == '"':
                in_double = False
        elif in_template:
            if ch == "`":
                in_template = False
        else:
            if ch == "'":
                in_single = True
            elif ch == '"':
                in_double = True
            elif ch == "`":
                in_template = True
            elif ch in "([{":
                depth += 1
            elif ch in ")]}":
                depth -= 1
                if depth == 0:
                    return i
        i += 1
    return -1


_SLOT = r"([A-Za-z0-9_]+|\$\{[^}]*\})"
_INTERPOLATION = r"\$\{[^}]*\}"
_STEP_NAME_RES = (
    re.compile(rf"review-{_SLOT}-l{_SLOT}-p{_INTERPOLATION}"),
    re.compile(rf"fix-{_SLOT}-l{_SLOT}-p{_INTERPOLATION}"),
    re.compile(rf"arbitrate-l{_INTERPOLATION}"),
)


def _call_arguments(code: str, call_at: int):
    """The top-level argument strings of the call whose ``(`` sits at
    ``call_at``; ``None`` when the call never closes."""
    end = _matched_region(code, call_at)
    if end < 0:
        return None
    inner = code[call_at + 1:end]
    arguments = []
    depth = 0
    in_single = in_double = in_template = False
    current: list = []
    i = 0
    while i < len(inner):
        ch = inner[i]
        if ch == "\\" and (in_single or in_double or in_template):
            current.append(ch)
            if i + 1 < len(inner):
                current.append(inner[i + 1])
            i += 2
            continue
        if in_single:
            if ch == "'":
                in_single = False
        elif in_double:
            if ch == '"':
                in_double = False
        elif in_template:
            if ch == "`":
                in_template = False
        else:
            if ch == "'":
                in_single = True
            elif ch == '"':
                in_double = True
            elif ch == "`":
                in_template = True
            elif ch in "([{":
                depth += 1
            elif ch in ")]}":
                depth -= 1
            elif ch == "," and depth == 0:
                arguments.append("".join(current).strip())
                current = []
                i += 1
                continue
        current.append(ch)
        i += 1
    if "".join(current).strip():
        arguments.append("".join(current).strip())
    return arguments


def step_name_problems(js: str) -> list:
    """D10 (WV-6): inside the parentheses of each ``converge(``, the second
    argument of each ``step(`` and ``gated(`` call is one template literal
    ``review-<w>-l<x>-p${…}``, ``fix-<w>-l<x>-p${…}`` or ``arbitrate-l${…}``:
    the ``p`` slot and ``arbitrate``'s ``l`` slot are interpolations, so no
    name repeats on every pass, while ``<w>`` and, for review and fix, the
    ``l`` slot may be a word or an interpolation. Outside ``converge(`` the
    same holds for a name that is a template literal beginning with
    ``review-``, ``fix-`` or ``arbitrate-``; another name there is not read,
    nor is a name held in a variable. A ``converge(`` that never closes is
    not read."""
    problems: list[str] = []
    region = _without_comments(_region_without_stamped_prelude(js))
    outside = region
    for converge_at in (m.start() for m in re.finditer(r"\bconverge\(", region)):
        converge_end = _matched_region(region, converge_at + len("converge"))
        if converge_end < 0:
            continue  # a converge( that never closes: its body is not read
        body = region[converge_at:converge_end]
        outside = outside.replace(body, " " * len(body), 1)
        for kind in ("step", "gated"):
            for call_at in (m.start() for m in re.finditer(rf"\b{kind}\(", body)):
                arguments = _call_arguments(body, body.index("(", call_at))
                if arguments is None:
                    continue
                if len(arguments) < 2:
                    problems.append(f"a {kind}( call inside converge( carries no name argument")
                    continue
                problems.extend(_step_name_problems_of(kind, arguments[1], "inside converge("))
    for kind in ("step", "gated"):
        for call_at in (m.start() for m in re.finditer(rf"\b{kind}\(", outside)):
            arguments = _call_arguments(outside, outside.index("(", call_at))
            if arguments is None or len(arguments) < 2:
                continue  # outside converge, a call with no name argument is not read
            problems.extend(_step_name_problems_of(kind, arguments[1], "outside converge("))
    return problems


def _step_name_problems_of(kind: str, name: str, where: str) -> list:
    """The name clause of one ``step(``/``gated(`` call: a template literal
    beginning with one of the three prefixes must match its form whole; the
    outside reading reads nothing else."""
    if not (name.startswith("`") and name.endswith("`")):
        if where.startswith("inside"):
            return [
                f"the {kind}( name {name!r} is no template literal "
                "(review-<w>-l<x>-p${…}, fix-<w>-l<x>-p${…} or arbitrate-l${…})"
            ]
        return []
    inner = name[1:-1]
    if not where.startswith("inside") and not re.match(
        r"^(?:review-|fix-|arbitrate-)", inner
    ):
        return []
    if not any(pattern.fullmatch(inner) for pattern in _STEP_NAME_RES):
        return [
            f"the {kind}( name {inner!r} is not one of the three forms "
            "review-<w>-l<x>-p${…}, fix-<w>-l<x>-p${…} or arbitrate-l${…} "
            "(the p slot and arbitrate's l slot interpolate)"
        ]
    return []


# ---------------------------------------------------------------------------
# Unquoted placeholders in the hook case tables (WR-gate-guard-F2-1)

_CASE_COMMAND_KEYS = ("command",)
_PLACEHOLDER_IN_TEXT = re.compile(r"\{[a-z_]+\}")


def case_placeholder_problems(paths) -> list:
    """An unquoted ``{root}``, ``{wt}``, ``{worktree}`` or ``{tmp}`` in the
    shell text of a hook case file: the substitution is a path, and a path with
    a space splits under shell word-splitting."""
    problems: list[str] = []
    for path in sorted(paths):
        table = tomllib.loads(path.read_text(encoding="utf-8"))
        for row in table.get("case") or []:
            label = f"{path.name}:{row.get('name', '?')}"
            for key in _CASE_COMMAND_KEYS:
                if key in row:
                    problems.extend(_unquoted(row[key], f"{label} {key}"))
            for set_key, value in sorted((row.get("set") or {}).items()):
                if set_key.endswith("command"):
                    problems.extend(_unquoted(value, f"{label} set {set_key}"))
    return problems


def _unquoted(shell_text: str, label: str) -> list:
    problems = []
    in_single = in_double = False
    for i, ch in enumerate(shell_text):
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "{" and not (in_single or in_double):
            match = _PLACEHOLDER_IN_TEXT.match(shell_text, i)
            if match:
                problems.append(
                    f"{label}: the placeholder {match.group(0)} stands unquoted in shell text "
                    "(quote it: the substitution is a path, and a path with a space splits)"
                )
    return problems


# ---------------------------------------------------------------------------
# The lint's close (B6): the rule rows' order, the verdict's readers, the
# two-sided halves, the skill frame, the prefix and the event types.


def rule_order_problems(rows: list, order: list, complete: bool) -> list:
    """The rows of ``hooks/registry.py`` against the order of
    ``tables/rules.toml`` (3.1): every row is in ``order``, the rows are a
    subsequence of it -- while the build runs a registry holds any
    subsequence, so the rows are compared each with the nearest earlier row
    that stands, never with the table's head -- no id stands twice, and an
    out-of-place row is named with the remedy of its move: the nearest
    earlier table rule that has a row, or the table's first place. With
    ``complete``: every id of ``order`` has a row. No rows, or no table:
    cannot measure."""
    if not rows:
        return ["cannot measure: no rule rows were given"]
    if not order:
        return ["cannot measure: the rules table holds no rule"]
    problems: list[str] = []
    seen = set()
    for row in rows:
        if row in seen:
            problems.append(f"{row} stands twice in the registry; a rule is one row")
        seen.add(row)
    order_at = {name: index for index, name in enumerate(order)}
    for row in rows:
        if row not in order_at:
            problems.append(f"{row} is no rule of tables/rules.toml: add the row to the table, or drop it")
    known = [index for index, row in enumerate(rows) if row in order_at]
    for position, index in enumerate(known):
        row = rows[index]
        place = order_at[row]
        if position == 0:
            continue  # a subsequence may start anywhere in the table
        previous = rows[known[position - 1]]
        if order_at[previous] <= place:
            continue
        mover = next(
            (rows[j] for j in reversed(known[:position]) if order_at[rows[j]] < place),
            None,
        )
        where = "first" if mover is None else f"directly after {mover}"
        problems.append(
            f"{row} stands after {previous}; tables/rules.toml places it {where}: move the row there"
        )
    if complete:
        for name in order:
            if name not in seen:
                problems.append(f"{name} of tables/rules.toml has no row in the registry")
    return problems


#: A reader of the origin verdict, as the code writes it: the attribute, or
#: the ``getattr`` form ``origin-refusals`` gives the call of ``_store``.
VERDICT_READ = re.compile(r"\bctx\.origin\b|getattr\(\s*ctx\s*,\s*[\"']origin[\"']")


def verdict_reader_problems(rows: list, sources: dict) -> list:
    """The order the origin verdict is read under (OV-4, D5): ``script-origin``
    stands directly above ``step-results`` -- order carries meaning there
    alone -- and every other rule whose source reads the verdict
    (``SL.VERDICT_READ``) stands below ``script-origin``. A rule of ``rows``
    with no source, or a source that is absent or not UTF-8's reading (the
    reader of the sources hands a ``None`` over, WR-lint-first-5), is a
    problem naming it; none raises."""
    problems: list[str] = []
    if "script-origin" not in rows or "step-results" not in rows:
        return ["cannot measure: script-origin or step-results is no row of the registry"]
    for row in rows:
        if row not in sources:
            problems.append(f"cannot measure: no source was given for the rule {row}")
        elif sources[row] is None:
            problems.append(f"cannot measure: the source of {row} is not UTF-8")
    if problems:
        return problems
    gap = abs(rows.index("script-origin") - rows.index("step-results"))
    if gap != 1 or rows.index("script-origin") > rows.index("step-results"):
        problems.append(
            "script-origin stands no longer directly above step-results: PreToolUse rules run "
            "in table order, and step-results reads the verdict script-origin sets in the same call"
        )
    origin = rows.index("script-origin")
    for row in rows:
        if row == "script-origin":
            continue
        if VERDICT_READ.search(str(sources.get(row) or "")) and rows.index(row) < origin:
            problems.append(
                f"{row} reads the origin verdict and stands above script-origin: move the rule "
                "below script-origin, which sets the verdict in the same call"
            )
    return problems


def design_command_problems(design: set, registered: set, complete: bool) -> list:
    """The half of L-XREF that waits for the build to be whole (3.1): with
    ``complete``, for each design name ``d`` a registered ``r`` exists with
    ``r == d[:len(r)]`` (a registered command is the start of the design's)
    or ``d == r[:len(d)]`` (the design's is the start of a registered one).
    With ``complete`` false there is no problem: the commands are still
    arriving. Names are word tuples."""
    if not complete:
        return []
    if not design:
        return ["cannot measure: the design holds no command page to read"]
    problems: list[str] = []
    for name in sorted(design, key=lambda value: " ".join(value)):
        known = any(
            candidate == name[: len(candidate)] or name == candidate[: len(name)]
            for candidate in registered
        )
        if not known:
            problems.append(
                f"the design's command {' '.join(name)!r} is no registered command, nor the "
                "start of one: register it or rename the design's"
            )
    return problems


#: The one exemption of the skill frame (D10): ``preview`` stands as built,
#: K3a brings it to the frame or names it as the exception.
FRAME_EXEMPT = {"preview": "K3a"}

_FAIL_HEAD = "## If something fails"


def _design_quoted_sentence(paragraph_head: str) -> str:
    """The sentence ``topics/skill-file.md`` quotes after ``in these
    words:`` in the paragraph that begins with ``paragraph_head`` (one home:
    the design's page, read through ``design_path`` -- no typed copy stands
    beside it to drift, WR-lint-first-17). A page in neither home, a
    paragraph missing, or no quoted sentence: ``CheckError``, the cannot of
    the plan's 5.1."""
    page = _check.design_path("topics/skill-file.md")
    text = page.read_text(encoding="utf-8")
    at = text.find(paragraph_head)
    if at < 0:
        raise _check.CheckError(
            f"cannot measure: topics/skill-file.md holds no {paragraph_head} paragraph"
        )
    paragraph = text[at:]
    stop = paragraph.find("\n\n", 1)
    if stop >= 0:
        paragraph = paragraph[:stop]
    found = re.search(r"in these words:\s*\"([^\"]+)\"", paragraph, re.S)
    if found is None:
        raise _check.CheckError(
            "cannot measure: the {head} paragraph of topics/skill-file.md quotes no sentence "
            "after 'in these words:'".format(head=paragraph_head)
        )
    return " ".join(found.group(1).split())


def sh_frame_sentence() -> str:
    """F-c's once-a-file sentence, as the design's page quotes it."""
    return _design_quoted_sentence("**F-c.")


def fail_section_sentence() -> str:
    """F-f's failure-section sentence, as the design's page quotes it."""
    return _design_quoted_sentence("**F-f.")


def _folded(sentence: str) -> str:
    """The sentence with every run of white space folded to one space, so a
    file may wrap it (F-i)."""
    return " ".join(sentence.split())


def skill_frame_problems(plugin: Path, roster, exempt: dict = FRAME_EXEMPT) -> list:
    """The frame of ``topics/skill-file.md``, F-a to F-h, a clause a paragraph
    (D10, SC-6), over every skill directory of ``plugin``. The first checker
    of the three skills units stays; this is the second, and it holds every
    skill file to the frame but the exempted ones -- and an exempt skill that
    passes every clause fails, for its exemption is stale."""
    problems: list[str] = []
    skills_dir = Path(plugin) / "skills"
    if not skills_dir.is_dir():
        return ["cannot measure: no skills directory under the plugin"]
    try:
        directories = sorted(p for p in skills_dir.iterdir() if p.is_dir())
    except (OSError, UnicodeDecodeError) as exc:
        return [f"cannot measure: skills/ cannot be listed: {exc}"]
    if not directories:
        return ["cannot measure: no skill directory under the plugin's skills/"]
    line_cap = int((roster.get("budgets") or {}).get("skill_file_lines", 150))
    statuses = set(roster.get("skills") or {})
    for directory in directories:
        name = directory.name
        label = f"skills/{name}/SKILL.md"
        exempt_kind = exempt.get(name)
        clause = _frame_clause_problems(directory, name, label, line_cap, statuses)
        if exempt_kind is not None:
            if not clause:
                problems.append(
                    f"{label}: the frame exempts {name} ({exempt_kind}), but the file passes "
                    "every clause: name the exception in topics/skill-file.md or drop the exemption"
                )
            continue
        problems.extend(clause)
    for name in sorted(set(exempt) - {d.name for d in directories}):
        problems.append(
            f"the frame exempts {name} ({exempt[name]}), and no skill directory of the plugin "
            "carries the name: the exemption is stale (WR-lint-first-6)"
        )
    return problems


def _frame_clause_problems(directory: Path, name: str, label: str, line_cap: int, statuses: set) -> list:
    """F-a to F-h over one skill directory, a clause a paragraph. A folder
    that cannot be listed, or a file that cannot be read, is cannot measure,
    no raise (3.1, WR-lint-first-5)."""
    problems: list[str] = []
    try:
        entries = sorted(directory.iterdir())
    except (OSError, UnicodeDecodeError) as exc:
        return [f"cannot measure: {label.rsplit('/SKILL.md', 1)[0]}/ cannot be listed: {exc}"]
    files = [p for p in entries if p.is_file() and p.name != "SKILL.md"]
    subdirectories = [p for p in entries if p.is_dir()]
    skill_md = directory / "SKILL.md"
    if not skill_md.is_file():
        return [f"{label}: absent"]
    if files:
        problems.append(f"{label}: the folder holds {[p.name for p in files]}, and SKILL.md is the only file of it")
    if subdirectories:
        problems.append(
            f"{label}: the folder holds the subdirectory {[p.name for p in subdirectories][0]}/"
            ", and SKILL.md is the only file of it"
        )
    try:
        text = skill_md.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        return [f"cannot measure: {label} is not UTF-8: {exc}"]
    except OSError as exc:
        return [f"cannot measure: {label} cannot be read: {exc}"]
    lines = text.splitlines()
    if len(lines) > line_cap:
        problems.append(f"{label}: {len(lines)} lines, over the roster's {line_cap}")
    if not (lines and lines[0] == "---"):
        return problems + [f"{label}: no frontmatter block to read"]
    try:
        closing = lines.index("---", 1)
    except ValueError:
        return problems + [f"{label}: the frontmatter block never closes"]
    front = lines[1:closing]
    body = "\n".join(lines[closing + 1:])
    keys = [row.split(":", 1)[0].strip() for row in front if row.strip() and not row.startswith((" ", "-", "#"))]
    fork = "context" in keys
    problems.extend(_frame_frontmatter_problems(name, front, keys, label, statuses))
    problems.extend(_frame_arguments_problems(name, body, keys, label))
    problems.extend(_frame_blocks_problems(name, body, label))
    problems.extend(_frame_fail_problems(name, body, label, fork))
    problems.extend(_frame_root_problems(body, label))
    problems.extend(_frame_prompt_problems(name, body, label))
    problems.extend(_frame_commands_problems(name, body, label))
    return problems


def _frame_commands_problems(name: str, body: str, label: str) -> list:
    """F-d's last clause: every ``vsdd`` command the file names, in an ``sh``
    line or a backticked span, is registered. The one exception is ``repos
    scan`` in ``setup``, which the K1 lint lists as not built until W12
    registers it."""
    problems: list[str] = []
    known = command_names_registered()
    spans = list(inline_spans(body))
    for line, inside in _walk_fences(body):
        if inside == "sh":
            spans.append(line.strip())
    for span in spans:
        if not re.match(r"(?:vsdd|gate)(?:\s|$)", span):
            continue
        words = _span_words(span)
        if not words:
            continue
        if name == "setup" and tuple(words) == ("repos", "scan"):
            continue
        if not any(tuple(words[:k]) in known for k in range(1, len(words) + 1)):
            problems.append(
                f"{label}: names the vsdd subcommand {' '.join(words)!r}, which is not registered (F-d)"
            )
    return problems


def _frame_frontmatter_problems(name: str, front: list, keys: list, label: str, statuses: set) -> list:
    """F-a: the keys, in this order and no other; the description one line,
    double-quoted when it holds ': '."""
    order = ["name", "description"]
    if name != "drive":
        order.append("argument-hint")
    if name != "status":
        order.append("disable-model-invocation")
    fork = "context" in keys
    if fork:
        order.extend(["context", "agent"])
    problems: list[str] = []
    if keys != order:
        problems.append(f"{label}: frontmatter keys {keys} are not the frame's {order} in this order (F-a)")
    joined = "\n".join(front)
    for row in front:
        if row.strip().startswith("description:"):
            value = row.split(":", 1)[1].strip()
            if ": " in value.strip('"') and not value.startswith('"'):
                problems.append(f"{label}: the description holds ': ' and is not double-quoted (F-a)")
    if fork:
        for wanted in ("context: fork", "agent: vsdd-factory:researcher"):
            if wanted not in joined:
                problems.append(f"{label}: a fork carries {wanted!r} (F-a)")
    if statuses and name not in statuses:
        problems.append(f"{label}: no roster row for the skill {name!r} (F-a)")
    return problems


def _frame_arguments_problems(name: str, body: str, keys: list, label: str) -> list:
    """F-b: a main-session skill that reads arguments opens its body with
    ``Arguments: $ARGUMENTS``; a fork holds ``$ARGUMENTS`` once, on a labelled
    line; ``decide`` and ``drive`` hold none."""
    problems: list[str] = []
    body_lines = [row for row in body.splitlines() if row.strip()]
    if "context" in keys:
        holds = [row for row in body_lines if "$ARGUMENTS" in row]
        if len(holds) != 1:
            problems.append(f"{label}: a fork holds $ARGUMENTS once, on its labelled line (F-b)")
        elif not re.match(r"^[A-Z][A-Za-z ]*: \$ARGUMENTS$", holds[0].strip()):
            problems.append(f"{label}: the fork's $ARGUMENTS line is not labelled: {holds[0]!r} (F-b)")
        return problems
    if name in ("decide", "drive"):
        if "$ARGUMENTS" in body:
            problems.append(f"{label}: {name} holds no $ARGUMENTS (F-b)")
        return problems
    if "$ARGUMENTS" in body:
        first = next((row for row in body_lines if row.strip()), "")
        if first.strip() != "Arguments: $ARGUMENTS":
            problems.append(f"{label}: the body opens with {first.strip()!r}, not 'Arguments: $ARGUMENTS' (F-b)")
    return problems


_FENCE_INFO_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})([A-Za-z]*)\s*$")


def _walk_fences(body: str):
    """The lines of ``body`` paired with the named block they sit in
    (``None`` for prose, the fence's word inside one), by F-i's own reading:
    a block runs from a line that begins with three backticks or tildes to
    the next such line, and the word on the opening fence names it."""
    inside: str | None = None
    for line in body.split("\n"):
        info = _FENCE_INFO_RE.match(line)
        if info is None:
            yield line, inside
            continue
        if inside is None:
            inside = info.group(2)
            yield line, None  # the fence line itself is no prose and no block line
        else:
            inside = None
            yield line, None


def _frame_blocks_problems(name: str, body: str, label: str) -> list:
    """F-c and F-d over the fenced blocks: three kinds, ``sh``, ``text`` and
    ``prompt``, each named by the word on its opening fence; the once-a-file
    sentence beside the first ``sh`` block; an ``sh`` line is bare
    ``vsdd <words>``, no ``-C``, of safe characters and single-quoted strings;
    a fork holds no fence."""
    problems: list[str] = []
    seen_sh = False
    said = _folded(sh_frame_sentence()) in _folded(body)
    open_kind: str | None = None  # the word of the block the walk sits in
    for line, inside in _walk_fences(body):
        info = _FENCE_INFO_RE.match(line)
        if info is not None:
            # The walk yields None for a fence line whether it opens the
            # block or closes it, so the kind of a block that opens here is
            # read from the line's own word (WR-lint-first-6: the walk alone
            # never answers sh, and both F-c clauses stayed dead).
            open_kind = info.group(2) if open_kind is None else None
            if open_kind is not None and open_kind not in ("sh", "text", "prompt"):
                problems.append(f"{label}: the fence {line.strip()} is no sh, text or prompt block (F-c)")
            if open_kind == "sh":
                seen_sh = True
            continue
        if inside == "sh":
            problems.extend(_frame_sh_line_problems(line, label, name))
    if seen_sh and not said:
        problems.append(f"{label}: a file with an sh block says once: {sh_frame_sentence()!r} (F-c)")
    return problems


#: The grammar of an ``sh`` line's words (F-d, WR-lint-first-10): a whole
#: ``<placeholder>``, a bare word of the safe characters, or one single-quoted
#: string; anything else -- a double quote, a separator (``;``, ``|``, ``&``),
#: a command substitution, a redirect, a bare ``$`` -- is named. A
#: single-quoted string is a word of its own and its interior is not judged;
#: a placeholder is a standalone ``<…>`` run, whose interior words with
#: spaces it keeps whole.
_SAFE_WORD_RE = re.compile(r"[A-Za-z0-9_./=@,:+-]+")
_SH_PLACEHOLDER_RE = re.compile(r"(?<!\S)<[^<>\n]+>(?!\S)")
_QUOTED_SPAN_RE = re.compile(r"'[^']*'")


def _frame_sh_line_problems(line: str, label: str, name: str) -> list:
    """F-d and F-e over one ``sh`` line: bare ``vsdd <words>`` (with the one
    K1 exception, ``repos scan`` in ``setup``), no ``-C``, no percent escapes
    but ``defer add``'s, and -- the grammar of F-d (WR-lint-first-10) -- every
    word a whole ``<placeholder>``, a bare word of the safe characters, or one
    single-quoted string; anything else is named."""
    problems: list[str] = []
    text = line.strip()
    if not text:
        return problems
    if "%" in text and not text.startswith("vsdd defer add"):
        problems.append(f"{label}: the sh line holds a percent escape, and only defer add decodes one (F-e): {text!r}")
    unquoted = re.sub(r"'[^']*'", "", text)
    if "*" in unquoted or "[" in unquoted:
        problems.append(f"{label}: a bare word holds a * or [ outside the grammar (F-e): {text!r}")
    if any(ord(char) > 127 for char in unquoted):
        problems.append(f"{label}: a bare word holds a non-ASCII letter (F-e): {text!r}")
    spoken = _SH_PLACEHOLDER_RE.sub(" p ", _QUOTED_SPAN_RE.sub(" q ", text))
    if "'" in spoken:
        problems.append(f"{label}: the sh line holds an unclosed single quote (F-e): {text!r}")
        spoken = spoken.replace("'", " ")
    tokens = spoken.split()
    words = [token for token in tokens if token not in ("p", "q")]
    if words and words[0] == "vsdd":
        if "-C" in words:
            problems.append(f"{label}: the sh line carries -C, and the launcher finds the project (F-d): {text!r}")
        rest = words[1:]
        if rest == ["repos", "scan"] and name == "setup":
            return problems
        if rest and rest[0].startswith("-"):
            problems.append(f"{label}: the sh line begins no command's words (F-d): {text!r}")
    for token in tokens:
        if token in ("p", "q") or _SAFE_WORD_RE.fullmatch(token):
            continue
        problems.append(
            f"{label}: the word {token!r} of the sh line is outside the grammar (F-e): {text!r}"
        )
    return problems


def _frame_fail_problems(name: str, body: str, label: str, fork: bool) -> list:
    """F-f: every main-session file but ``decide`` ends with
    ``## If something fails``, begun with the quoted sentence. A fork holds
    no failure section."""
    if name == "decide" or fork:
        return []
    problems: list[str] = []
    if _FAIL_HEAD not in body:
        problems.append(f"{label}: no {_FAIL_HEAD} section (F-f)")
        return problems
    at = body.find(_FAIL_HEAD)
    after = body[at + len(_FAIL_HEAD):]
    if _folded(fail_section_sentence()) not in _folded(after):
        problems.append(f"{label}: the failure section does not open with the frame's sentence (F-f)")
    return problems


def _frame_root_problems(body: str, label: str) -> list:
    """F-g: ``${{CLAUDE_PLUGIN_ROOT}}`` stands only in a ``text`` line; no
    other plugin variable, no Markdown link, no Read of a file under
    ``skills/``."""
    problems: list[str] = []
    for line, inside in _walk_fences(body):
        if _FENCE_INFO_RE.match(line):
            continue
        if inside is not None and inside != "text" and "${CLAUDE_PLUGIN_ROOT}" in line:
            problems.append(f"{label}: ${{CLAUDE_PLUGIN_ROOT}} stands outside a text line (F-g)")
        if inside is None:
            if "${CLAUDE_PLUGIN_ROOT}" in line:
                problems.append(f"{label}: ${{CLAUDE_PLUGIN_ROOT}} stands outside a text block (F-g)")
            if re.search(r"\[[^\]]+\]\([^)]+\)", line):
                problems.append(f"{label}: a Markdown link stands in the skill (F-g)")
            if re.search(r"\bskills/[A-Za-z0-9-]+/", line):
                problems.append(f"{label}: the skill reads a file under skills/ (F-g)")
    return problems


def _frame_prompt_problems(name: str, body: str, label: str) -> list:
    """F-h: a ``prompt`` block is labelled lines, each ending in a full stop;
    its first two are ``Method: <name>.`` and ``Project directory: <project
    dir>.``; it names no file of the plugin."""
    problems: list[str] = []
    block: list[str] = []
    for line, inside in _walk_fences(body):
        if inside == "prompt":
            block.append(line)
        elif inside not in ("prompt", None) or (inside is None and block):
            problems.extend(_frame_prompt_block_problems(block, label))
            block = []
    problems.extend(_frame_prompt_block_problems(block, label))
    return problems



def _frame_prompt_block_problems(block: list, label: str) -> list:
    """One ``prompt`` block: labelled lines, each ending in a full stop, the
    two heads first, and no file of the plugin named. A line that is a whole
    angle-bracket placeholder is a template slot, no line of the run."""
    if not block:
        return []
    problems: list[str] = []
    lines = [row for row in block if row.strip()]
    for line in lines:
        if not line.strip().endswith(".") and not re.fullmatch(r"<[a-z ]+>", line.strip()):
            problems.append(f"{label}: the prompt line {line.strip()!r} does not end in a full stop (F-h)")
    if not lines or not lines[0].strip().startswith("Method: "):
        problems.append(f"{label}: the prompt block opens with 'Method: <name>.' (F-h)")
    if len(lines) < 2 or not lines[1].strip().startswith("Project directory: "):
        problems.append(f"{label}: the prompt block's second line is 'Project directory: <project dir>.' (F-h)")
    for line in lines:
        if re.search(r"\b(?:methods|skills|agents|workflows|templates)/", line):
            problems.append(f"{label}: the prompt block names a file of the plugin (F-h): {line.strip()!r}")
    return problems

_AGENT_TYPE_RE = re.compile(r"agentType:\s*['\"`]([^'\"`]+)['\"`]")
_SUBAGENT_TYPE_RE = re.compile(r"subagent_type['\"]?\s*[:=]\s*['\"]([^'\"]+)['\"]")
_AGENT_FIELD_RE = re.compile(r"\bagents?\s*\(([^)]+)\)|\bagent:\s*([A-Za-z0-9_:-]+)")
#: The workflow call's open form: the reference is the first string
#: argument, and further arguments may follow it (the tree's four sites are
#: ``workflow('vsdd-factory:story', {``) -- a closing parenthesis right
#: after the quote would read none of them.
_WORKFLOW_RE = re.compile(r"\bworkflow\(\s*['\"]([^'\">\s]+)['\"]")
#: The prefixed form built by concatenation: ``agentType: 'vsdd-factory:' +
#: type`` -- the quoted prefix before the ``+`` is judged against the
#: manifest's name, a site the quoted-span readers never see.
_AGENT_TYPE_CONCAT_RE = re.compile(r"agentType:\s*['\"]([A-Za-z0-9_-]+):['\"]\s*\+")


def prefix_problems(texts: dict, name: str, roster) -> list:
    """PR8-6: the plugin's own name, taken from the manifest, is the prefix of
    every self-reference, for a plugin addressed by ``<p>:<n>`` breaks when the
    manifest's name and the assumptions drift. In ``agentType: '<p>:<n>'``, a
    ``subagent_type`` value, ``agent: <p>:<n>`` and ``workflow('<p>:<n>'`` --
    the call's open form, further arguments permitted -- of each text,
    ``<p>`` is ``name``; the reference is read when ``<n>`` is a roster
    agent, skill or workflow. The ``'<p>:' +`` form of an ``agentType`` is
    judged by its quoted prefix alone. The keys of ``texts`` are labels,
    echoed in the problems."""
    problems: list[str] = []
    known = set((roster or {}).get("agents") or {}) | set((roster or {}).get("skills") or {}) \
        | set((roster or {}).get("workflows") or {})
    for label, text in sorted(texts.items()):
        for found in _AGENT_TYPE_RE.findall(text):
            problems.extend(_prefix_problem(label, found, name, known, "agent type"))
        for found in _SUBAGENT_TYPE_RE.findall(text):
            problems.extend(_prefix_problem(label, found, name, known, "subagent_type"))
        for found in _AGENT_FIELD_RE.findall(text):
            for alternative in found:
                if not alternative:
                    continue
                problems.extend(_prefix_problem(label, alternative.strip(), name, known, "agent"))
        for found in _WORKFLOW_RE.findall(text):
            problems.extend(_prefix_problem(label, found, name, known, "workflow"))
        for prefix in _AGENT_TYPE_CONCAT_RE.findall(text):
            if prefix != name:
                problems.append(
                    f"{label}: the agent-type prefix {prefix + ':'!r} is not the manifest's "
                    f"name {name + ':'!r} (PR8-6)"
                )
    return problems


def _prefix_problem(label: str, reference: str, name: str, known: set, kind: str) -> list:
    """One reference: with the form ``<p>:<n>`` and a ``<n>`` the roster knows,
    ``<p>`` is the manifest's name."""
    prefix, _, tail = reference.partition(":")
    if not tail:
        return []  # no <p>:<n> form; the bare name is not the lint's reading
    if prefix == name:
        return []
    if tail not in known:
        return []  # an unknown <n> is the roster's to refuse, not the prefix's
    return [
        f"{label}: the {kind} {reference!r} names the plugin {prefix!r}, and the manifest's "
        f"name is {name!r} (PR8-6)"
    ]


def never_emitted_problems(documented: set, emitted: set, exempt: dict) -> list:
    """The reader of the event types nothing emits, as a pure function (D13):
    ``documented - emitted`` is exactly ``exempt``'s keys. A documented type
    no site emits and no exemption names is a problem; a type an exemption
    covers that a site emits, or that is undocumented, makes the exemption
    stale. The exemptions are the caller's: this function ships none. No
    documented type, or no emit site to read: cannot measure (5.1)."""
    problems: list[str] = []
    if not documented:
        return ["cannot measure: no documented event type was given"]
    if not emitted:
        return ["cannot measure: no emit site was given"]
    silent = documented - emitted
    for name in sorted(silent - set(exempt)):
        problems.append(
            f"the event type {name} is documented and no site emits it: emit it where it happens, "
            "or strike its row from tables/event-types.toml"
        )
    for name in sorted(set(exempt) - silent):
        problems.append(
            f"the exemption of the event type {name} is stale: the type is emitted or undocumented"
        )
    return problems
