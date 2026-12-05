"""L-FLAG: the feature-flag duty of the 24 method files (package F4).

Holds the one check of ``rewrite/spec/tables/flag-duties.toml`` (``DT``) over
the shipped method and agent files: every method a duty names carries its
``## Feature flags`` section, directly before ``## Do not``; every section
keeps the rules of the unit's plan section 3.1 -- S1 the opener, S2 the duty's
spans, S3 the spans the flag-story table and the flag-system-choice topic
name, S5 name-no-flag while the project's flags are off, the line bound (12,
8 under the builders' and the support lint) -- and every agent of a row lists
the row's methods.

``flag_duty_problems(table, methods, agents, design) -> list[str]`` is the one
predicate, pure, one fault line a clause, ``<file>: <clause>: <what>``:

- (a) a method of a row with no section, or no file;
- (b) a section in a method no row names; a heading that folds to
  ``feature flag(s)`` and is not that line; two in a file; one outside
  ``## Steps`` to ``## Do not``, or not directly before ``## Do not``
  (``## Commits made by hand`` is the follower in ``review-story-diff``
  alone); and, in a method the duty names, the refused constructs of the
  closed surface (5.4 amended): a line that opens a code fence, a line
  that holds an HTML comment, a ``## `` heading indented one to three
  spaces;
- (c) an agent of a row that has no file or does not list a method of its row
  (``AF.listed_methods``);
- (d) no row; a row without ``agent``, ``methods``, ``duty`` or
  ``checked_by``; an agent off the roster; a method named more than once; a
  malformed shape (a ``duty`` that is not an array of rows, a row that is not
  a table, a ``duty`` that is not text) -- named, and never raised;
- (e) S1, the opener, read as the first sentence across wrapped lines, and
  in the six executed methods naming the story's ``flag`` key or a flag item;
- (f) S2, the duty's spans, plus the method's carry from the plan's 3.1
  table (``CARRIES``);
- (g) S3, the flag-story tokens and item names, the topic's bold leads read
  in ``architecture``'s section, the checked/not_checkable rule in both item
  homes -- and a fault when a design read yields nothing to check;
- (h) S5, name no flag while off, and the blocked kind for a task that asks;
- (i) a section over its lines, its lines of text counted -- blanks aside,
  without the heading.

It raises nothing: a design file in neither home is ``CheckError``, in the
test. ``fact_way_problems`` holds S4, one way to each fact, outside the
clause list: each fact's span stands only in its homes, and a fact's named
way (``flags.state`` and friends) stands nowhere else.

The plan's 5.4, as amended by WR-flags-duties-a-5, closes the surface the
checkers read instead of interpreting more Markdown. No shipped method of
the duty holds a code fence or an HTML comment, and every heading stands at
column zero (spike.md alone, outside the 24, holds a fence). The readers
read raw lines: a section is the whole line ``## Feature flags`` and runs
to the next ``## `` line at column zero, no fence and no comment is read,
and inside a method the duty names each line that opens a code fence
(``` or ~~~ with up to three spaces of indent), each line that holds an
HTML comment (``<!--``) and each ``## `` heading indented one to three
spaces is itself a fault of clause (b). ``walk_problems`` is the second
checker of 5.4: its own walk of the structural clauses (a), (b) and (i),
equal over 300 generated files that carry fences, indented headings, fenced
``## `` lines and spans -- written against no helper of the first checker,
so a break in either reader is a disagreement the differential names.
"""

from __future__ import annotations

import functools
import importlib.util
import re
import sys
import unittest
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"

HEADING = "## Feature flags"
DO_NOT = "## Do not"
LINE_CAP = 12
#: The bound the builders' and the support lints hold their methods to.
EIGHT_CAP = 8
#: The six methods a story run executes: their opener names the story's
#: ``flag`` key, or an item to account for named ``flag-...`` or
#: ``not-a-flag`` (S1).
EXECUTED = (
    "failing-tests", "tdd", "test-fixes", "fix-findings",
    "review-story-diff", "security-review",
)
ITEM_HOMES = ("review-story-diff", "security-review")
OPENER_RE = re.compile(r"^(Only when|Only while|Only for|In every)\b")
DUTY_KEYS = ("agent", "methods", "duty", "checked_by")


def _load(name: str, relative: str):
    spec = importlib.util.spec_from_file_location(name, NEXT / relative)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


AF = _load("afd_agent_files", "tests/lint/test_agent_files.py")
CK = _load("afd_check", "tools/check.py")

sys.path.insert(0, str(PLUGIN / "py"))
if str(NEXT) not in sys.path:
    sys.path.insert(0, str(NEXT))

#: A section's backticked spans: a non-greedy run between backticks on one
#: line (the plan's 5.4: ``[^`\\n]+``).
SPAN_RE = re.compile(r"`([^`\n]+)`")
#: S3: the item names of the flag-story table's F-ITEMS row.
_ITEM_NAME = re.compile(r"^(flag-|not-a-flag)")


def fold_heading(heading: str) -> str:
    """The heading's text folded: lower case, white space folded."""
    return " ".join(heading.strip().lower().split())


# --- the closed surface (5.4, amended) -----------------------------------------
#
# The readers read raw lines and interpret no fence and no comment. What the
# surface gives up is refused outright, in a method the duty names, as a
# fault of clause (b): a line opening a code fence (``` or ~~~ with up to
# three spaces of indent), a line holding an HTML comment (<!--), and a
# ## heading indented one to three spaces.


def _is_heading(line: str) -> bool:
    """A ``## `` heading line at column zero: the only heading the readers
    read."""
    return line.startswith("## ")


#: A line that opens a code fence: ``` or ~~~, three of a char or more, with
#: up to three spaces of indent.
_FENCE_LINE = re.compile(r" {0,3}(`{3,}|~{3,})")

#: A ``## `` heading pushed off column zero, which CommonMark still reads as
#: a heading and the readers do not.
_INDENTED_HEAD = re.compile(r" {1,3}## ")


def _surface_problems(name: str, lines: list[str]) -> list[str]:
    """The refused constructs of one duty method, one message a construct:
    the surface is closed, so a construct the readers do not interpret is
    named rather than interpreted."""
    problems = []
    if any(_FENCE_LINE.match(line) for line in lines):
        problems.append(
            f"methods/{name}.md: (b): the file opens a code fence; a method "
            "of the duty holds no fence")
    if any("<!--" in line for line in lines):
        problems.append(
            f"methods/{name}.md: (b): the file holds an HTML comment; a "
            "method of the duty holds none")
    if any(_INDENTED_HEAD.match(line) for line in lines):
        problems.append(
            f"methods/{name}.md: (b): a ## heading is indented; a duty's "
            "headings stand at column zero")
    return problems


def sections_of(text: str) -> list[tuple[int, int, str, str]]:
    """Every ``## Feature flags`` section of one method file as
    ``(start, after, line, body)``: start and after are line indexes around
    the body, the heading line, and the body text. Raw lines, the closed
    surface of 5.4 amended: a section is the whole line ``## Feature flags``
    at column zero and runs to the next ``## `` line at column zero; no
    fence and no comment is read, and a method of the duty that holds one
    is refused by ``_surface_problems``."""
    lines = text.split("\n")
    found: list[tuple[int, int, str, str]] = []
    at = 0
    while at < len(lines):
        if lines[at] == HEADING:
            walk = at + 1
            while walk < len(lines) and not _is_heading(lines[walk]):
                walk += 1
            found.append((at, walk, lines[at], "\n".join(lines[at + 1: walk])))
            at = walk
            continue
        at += 1
    return found


def _folded_problems(name: str, lines: list[str]) -> list[str]:
    """Clause (b)'s fold: a ``## `` heading line at column zero that folds
    to ``feature flag(s)`` and is not the line ``## Feature flags``."""
    problems = []
    for line in lines:
        if _is_heading(line):
            norm = fold_heading(line[3:])
            if norm in ("feature flag", "feature flags") and line != HEADING:
                problems.append(
                    f"methods/{name}.md: (b): the heading {line!r} folds to "
                    "feature flag(s) and is not the line")
    return problems


# --- the computed rules (3.2) -------------------------------------------------


@functools.lru_cache(maxsize=1)
def _tight_bounds() -> frozenset:
    """The methods the builders' and the support lints bound at 8 lines,
    read from those modules (the plan's 3.1: 12 lines, 8 under them)."""
    builders = _load("afd_builders", "tests/lint/test_agents_builders.py")
    support = _load("afd_support_files", "tests/lint/test_agents_support_files.py")
    return frozenset(builders.TEN) | frozenset(support.SUPPORT_METHODS)


def _cap(name: str) -> int:
    return 8 if name in _tight_bounds() else LINE_CAP


def _first_sentence(body: str) -> str:
    """The body's first sentence, across wrapped lines: the text up to the
    first period the rest of the sentence follows."""
    lines = [line.strip() for line in body.split("\n") if line.strip()]
    text = " ".join(lines)
    end = text.find(". ")
    return text[: end + 1] if end != -1 else text


def _trimmed(body: str) -> list[str]:
    lines = body.split("\n")
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    return lines


def _wellformed_rows(table) -> list:
    """The duty rows that are tables, of a table whose duty is an array."""
    if not isinstance(table, dict):
        return []
    duty = table.get("duty")
    if not isinstance(duty, list):
        return []
    return [row for row in duty if isinstance(row, dict)]


def _duty_rows(table) -> list:
    return _wellformed_rows(table)


def _row_methods(row) -> list:
    methods = row.get("methods", [])
    return [m for m in methods if isinstance(m, str)] if isinstance(methods, list) else []


def _row_duty(row) -> str:
    duty = row.get("duty", "")
    return duty if isinstance(duty, str) else ""


def _test_writer_methods(table) -> tuple:
    """The methods of the rows whose agent is the test-writer, read from the
    table (D1: no second copy of the duty row)."""
    return tuple(sorted({
        name for row in _wellformed_rows(table)
        if row.get("agent") == "test-writer" for name in _row_methods(row)}))


def _no_section_clause(table, methods) -> list[str]:
    problems = []
    for row in _duty_rows(table):
        for name in _row_methods(row):
            text = methods.get(name)
            if text is None:
                problems.append(f"methods/{name}.md: (a): the duty's method has no file")
            elif not sections_of(text):
                problems.append(f"methods/{name}.md: (a): no {HEADING} section")
    return problems


def _placement_clause(table, methods) -> list[str]:
    problems = []
    named = {name for row in _duty_rows(table) for name in _row_methods(row)}
    for name, text in sorted(methods.items()):
        mine = sections_of(text)
        if mine and name not in named:
            problems.append(
                f"methods/{name}.md: (b): the file carries a section and no duty names it")
        if len(mine) > 1:
            problems.append(f"methods/{name}.md: (b): two {HEADING} sections in one file")
        problems += _folded_problems(name, text.split("\n"))
        lines = text.split("\n")
        if name in named:
            problems += _surface_problems(name, lines)
        steps = next((i for i, line in enumerate(lines) if line == "## Steps"), -1)
        do_not = next((i for i, line in enumerate(lines) if line == DO_NOT), -1)
        for start, after, _line, _body in mine:
            if steps < 0 or do_not < 0 or not (steps < start < do_not):
                problems.append(
                    f"methods/{name}.md: (b): the section stands outside ## Steps to ## Do not")
                continue
            follower = lines[after].strip()[3:] if after < len(lines) else ""
            allowed = ("Do not", "Commits made by hand") if name == "review-story-diff" else ("Do not",)
            if follower not in allowed:
                problems.append(
                    f"methods/{name}.md: (b): the section is not directly before ## Do not")
    return problems


def _agent_clause(table, agents) -> list[str]:
    problems = []
    for row in _duty_rows(table):
        agent = row.get("agent", "")
        agent = agent if isinstance(agent, str) else ""
        text = agents.get(agent)
        if text is None:
            problems.append(f"agents/{agent}.md: (c): the duty's agent has no file")
            continue
        listed = AF.listed_methods(text)
        for name in _row_methods(row):
            if name not in listed:
                problems.append(
                    f"agents/{agent}.md: (c): the agent does not list `{name}`, "
                    "which its duty names")
    return problems


def _table_clause(table) -> list[str]:
    problems = []
    duty = table.get("duty") if isinstance(table, dict) else None
    if not duty:
        problems.append("flag-duties.toml: (d): the table holds no row")
    elif not isinstance(duty, list):
        problems.append("flag-duties.toml: (d): the table's duty is not an array of rows")
    else:
        for row in duty:
            if not isinstance(row, dict):
                problems.append("flag-duties.toml: (d): a duty row is not a table")
                break
    seen: dict[str, str] = {}
    for row in _wellformed_rows(table):
        for key in DUTY_KEYS:
            if not row.get(key):
                problems.append(f"flag-duties.toml: (d): a duty row lacks {key}")
        if not isinstance(row.get("duty", ""), str):
            problems.append("flag-duties.toml: (d): a duty row's duty is not text")
        agent = row.get("agent", "")
        agent = agent if isinstance(agent, str) else ""
        if agent and agent not in AF.ROSTER_AGENTS:
            problems.append(f"flag-duties.toml: (d): the agent {agent} is off the roster")
        for name in _row_methods(row):
            if name in seen:
                problems.append(f"flag-duties.toml: (d): the method {name} is in two rows")
            seen[name] = agent
    return problems


def _opener_clause(table, methods) -> list[str]:
    problems = []
    executed = set(EXECUTED)
    for row in _duty_rows(table):
        for name in _row_methods(row):
            mine = sections_of(methods.get(name, ""))
            if not mine:
                continue
            first = _first_sentence(mine[0][3])
            if not OPENER_RE.match(first):
                problems.append(
                    f"methods/{name}.md: (e): the first sentence opens with "
                    f"{first[:24]!r}, not an opener")
                continue
            if name in executed:
                if not any(span in first for span in ("`flag`", "`flag-", "`not-a-flag`")):
                    problems.append(
                        f"methods/{name}.md: (e): the opener names neither the story's "
                        "`flag` key nor a flag item")
    return problems


def _span_clause(table, methods) -> list[str]:
    problems = []
    for row in _duty_rows(table):
        row_methods = _row_methods(row)
        whole = "\n".join(
            part for name in row_methods for _s, _a, _l, part in sections_of(methods.get(name, "")))
        for span in SPAN_RE.findall(_row_duty(row)):
            if span in row_methods:
                continue
            if f"`{span}`" not in whole:
                first = row_methods[0] if row_methods else "?"
                problems.append(
                    f"methods/{first}.md: (f): the duty's span `{span}` "
                    "stands in no section of the row")
    return problems


#: 3.1's carry table, per method: the spans and sentences of what the method
#: alone, or with its row, carries. Held under (f).
_CARRIED_TOKENS = ("`flag_on_<k>`", "`flag_off_<k>`", "`flag_default_<k>`", "`<k>`")
_CONTRACTS = ("`fallback`", "`startup`", "`kill_switch`", "`offline`")
_RUNBOOK = ("`flags.runbook`", "`Kill switch`", "`Verify a rollback`")
_DECISION_RECORD = "the test double is the one the decision record names"

CARRIES: dict[str, tuple[str, ...]] = {
    "architecture": (
        "`flags.detected`", "`[flags]`", "`dependencies.toml`", "`Source of the choice`",
        "`Existing flag reads`", "`Interface`", "`Where flags are evaluated`",
        "`Defaults and failure`", "`Tests and local runs`", "`Kill switch`",
        "`Definitions and keys`", "`Why the interface is not OpenFeature`",
        "`Why no established system fits`"),
    "ci": (),
    "decompose": (
        "`flags.require`", "`flags.state`", "`vsdd -C <project dir> status --json`",
        "`flag_exempt`", "`flag_change`", "Existing flag reads"),
    "docs": _RUNBOOK,
    "e2e-tests": _CARRIED_TOKENS,
    "equivalence-tests": _CARRIED_TOKENS,
    "failing-tests": (
        "`flag_on_<k>`", "`flag_off_<k>`", "`flag_default_<k>`", "`__flag_old_<k>`",
        "`__flag_pending_<k>`", "`<k>`", "`startup`",
        "leave its assertions as they are and set no flag in it"),
    "fix-findings": (
        "`VSDD-NOT-A-FLAG:`", "Put every new behaviour of a story behind a flag behind the read",
        _DECISION_RECORD),
    "ingest-deepen": ("`none found`",),
    "port-translation": (
        "`VSDD-NOT-A-FLAG:`", "Put every new behaviour of a story behind a flag behind the read",
        _DECISION_RECORD),
    "recover-contracts": _CONTRACTS,
    "regression-test": (
        "`flag_change: remove`", "`flag_change: withdraw`", "`off`", "`default`",
        "`old`", "`on`"),
    "release-notes": _RUNBOOK,
    "requirements": _CONTRACTS,
    "review-extraction": ("`none found`",),
    "review-specs": ("Existing flag reads",),
    "review-stories": ("`flag_irreversible`", "`flag_change`", "Existing flag reads"),
    "review-story-diff": (
        "`flag-off:<key>`", "`flag-removed:<key>`", "`not-a-flag`",
        "`checked` accounts for one", "`not_checkable`"),
    "security-review": ("`flag-system`", "`checked` accounts for one", "`not_checkable`"),
    "spec-delta": _CONTRACTS,
    "story": (
        "`flag`", "`flag_exempt`", "`flag_change`", "`flag_irreversible`",
        "`templates/flag.md`", "`<key>`", "`flag off`", "`title`", "`type`", "`default`",
        "`lifetime`", "`remove_when`", "`permanent_because`", "`default_because`",
        "`vsdd -C <project dir> list flag --json`"),
    "tdd": (
        "`VSDD-NOT-A-FLAG:`", "`flag_change: enable`", "`test_defects`",
        "Put every new behaviour of a story behind a flag behind the read",
        _DECISION_RECORD),
    "test-fixes": ("`test_defects`", "`F-ON:`"),
    "ui-tests": _CARRIED_TOKENS,
}


def _carry_clause(methods) -> list[str]:
    problems = []
    for name, spans in CARRIES.items():
        whole = "\n".join(
            part for _s, _a, _l, part in sections_of(methods.get(name, "")))
        for span in spans:
            if span not in whole:
                problems.append(f"methods/{name}.md: (f): the method's carry lacks {span}")
    return problems


def _s3_clause(design, methods, writers) -> list[str]:
    problems = []
    story_checks = design.get("flag-story-checks") if isinstance(design, dict) else None
    story_checks = story_checks if isinstance(story_checks, dict) else {}
    topic = design.get("flag-system-choice") if isinstance(design, dict) else ""
    topic = topic if isinstance(topic, str) else ""

    states = story_checks.get("F-STATES")
    states = states if isinstance(states, dict) else {}
    reads = states.get("reads", "")
    tokens = [
        span for span in (SPAN_RE.findall(reads) if isinstance(reads, str) else [])
        if "<k>" in span]
    if not tokens:
        problems.append(
            "(g): the flag-story table's F-STATES.reads yields no state token")
    else:
        writer_text = "\n".join(
            part for name in writers for _s, _a, _l, part in sections_of(methods.get(name, "")))
        for span in tokens:
            if f"`{span}`" not in writer_text:
                first = writers[0] if writers else "failing-tests"
                problems.append(
                    f"methods/{first}.md: (g): the state span `{span}` stands in no "
                    f"test-writer section of {sorted(writers)}")

    items = story_checks.get("F-ITEMS")
    items = items if isinstance(items, dict) else {}
    refuses = items.get("refuses", "")
    item_names = [
        span for span in (SPAN_RE.findall(refuses) if isinstance(refuses, str) else [])
        if _ITEM_NAME.match(span)]
    if not item_names:
        problems.append(
            "(g): the flag-story table's F-ITEMS.refuses yields no item name")
    else:
        item_text = "\n".join(
            part for name in ITEM_HOMES for _s, _a, _l, part in sections_of(methods.get(name, "")))
        for span in item_names:
            if f"`{span}`" not in item_text:
                problems.append(
                    "methods/review-story-diff.md: (g): the item name "
                    f"`{span}` stands neither in review-story-diff nor in security-review")

    leads = re.findall(r"(?m)^\s*-\s*\*\*(.+?)\*\*", topic)
    if not leads:
        problems.append(
            "(g): the topic flag-system-choice yields no bold lead of the record")
    else:
        architect_text = "\n".join(
            part for _s, _a, _l, part in sections_of(methods.get("architecture", "")))
        for lead in leads:
            if lead not in architect_text:
                problems.append(
                    f"methods/architecture.md: (g): the bold lead {lead!r} of the record's "
                    "headings stands not in architecture")

    for home in ITEM_HOMES:
        body = "\n".join(part for _s, _a, _l, part in sections_of(methods.get(home, "")))
        if "`checked` accounts for one" not in body or "`not_checkable`" not in body:
            problems.append(
                f"methods/{home}.md: (g): only `checked` accounts for one, and "
                "`not_checkable` leaves it open, is missing")
    return problems


def _not_on_clause(methods) -> list[str]:
    problems = []
    for name in ("decompose", "story"):
        body = "\n".join(part for _s, _a, _l, part in sections_of(methods.get(name, "")))
        if "name no flag" not in body:
            problems.append(f"methods/{name}.md: (h): the section does not hold name no flag")
        if "`blocked`, kind `other`" not in body:
            problems.append(
                f"methods/{name}.md: (h): a task that asks for a flag is not named "
                "`blocked`, kind `other`")
    return problems


def _length_clause(methods) -> list[str]:
    problems = []
    for name, text in sorted(methods.items()):
        for start, after, _line, body in sections_of(text):
            length = len(_trimmed(body))
            if length > _cap(name):
                problems.append(
                    f"methods/{name}.md: (i): the section runs {length} lines, "
                    f"over {_cap(name)}")
    return problems


def flag_duty_problems(table, methods, agents, design) -> list[str]:
    """The one predicate of L-FLAG, pure: ``[]`` on a tree that holds.

    ``table`` is the parsed ``flag-duties.toml``; ``methods`` and ``agents``
    are the method and agent texts by name; ``design`` holds the texts S3
    reads, keyed ``flag-story-checks`` (parsed) and ``flag-system-choice``
    (text). One fault line a clause, ``<file>: <clause>: <what>``. A
    malformed shape is named under (d), never raised.
    """
    problems: list[str] = []
    problems += _no_section_clause(table, methods)          # (a)
    problems += _placement_clause(table, methods)           # (b)
    problems += _agent_clause(table, agents)                # (c)
    problems += _table_clause(table)                        # (d)
    problems += _opener_clause(table, methods)              # (e)
    problems += _span_clause(table, methods)                # (f)
    problems += _carry_clause(methods)                      # (f)
    problems += _s3_clause(design, methods, _test_writer_methods(table))  # (g)
    problems += _not_on_clause(methods)                     # (h)
    problems += _length_clause(methods)                     # (i)
    return problems


#: S4, one way to each fact: the span, and the methods that may carry it.
FACT_HOMES: dict[str, tuple[str, ...]] = {
    "vsdd -C <project dir> status --json": ("story", "decompose"),
    "vsdd -C <project dir> list flag --json": ("story",),
    "vsdd -C <project dir> config --json": (
        "tdd", "port-translation", "fix-findings", "docs", "release-notes"),
    "F-ON:": (
        "failing-tests", "tdd", "port-translation", "test-fixes", "fix-findings"),
    "a-z0-9": ("failing-tests", "equivalence-tests", "ui-tests", "e2e-tests"),
}

#: S4's forbidden ways: the named way of a fact stands in no section outside
#: the fact's homes, so a second way to the state or to the interface is
#: named, not only a displaced canonical span.
_CONFIG_HOMES = FACT_HOMES["vsdd -C <project dir> config --json"]
_STATE_HOMES = FACT_HOMES["vsdd -C <project dir> status --json"]
NAME_HOMES: dict[str, tuple[str, ...]] = {
    "`flags.state`": _STATE_HOMES,
    "`flags.require`": _STATE_HOMES,
    "`flags.interface`": _CONFIG_HOMES,
    "`flags.override_env`": _CONFIG_HOMES,
    "`flags.definitions`": _CONFIG_HOMES,
    "`flags.runbook`": ("docs", "release-notes"),
    "`flags.kill_switch_seconds`": ("requirements", "spec-delta", "recover-contracts"),
    "`flags.contracts`": ("security-review",),
    "`flags.detected`": ("architecture",),
}


def fact_way_problems(methods) -> list[str]:
    """S4 as one predicate, outside the clause list: each fact's span stands
    only where the fact is at home, at least one section holds it, and no
    section reads a fact by a name that is not its own way."""
    problems = []
    for span, homes in FACT_HOMES.items():
        carriers = [
            name for name, text in sorted(methods.items())
            if any(f"`{span}`" in part for _s, _a, _l, part in sections_of(text))]
        if not carriers:
            problems.append(f"S4: no section reads {span}")
        for name in carriers:
            if name not in homes:
                problems.append(
                    f"methods/{name}.md: S4: the fact {span} is read another way here; "
                    f"its home is {sorted(homes)}")
    for named_span, homes in NAME_HOMES.items():
        for name, text in sorted(methods.items()):
            if name in homes:
                continue
            if any(named_span in part for _s, _a, _l, part in sections_of(text)):
                problems.append(
                    f"methods/{name}.md: S4: the way {named_span} stands outside the "
                    f"fact's home {sorted(homes)}")
    return problems


#: The structural clauses the second checker reads, and the pairs it returns.
STRUCTURAL = ("(a)", "(b)", "(i)")

# Below, the second reader's own grammar, written against no helper of the
# first checker (WR-flags-duties-a-5): its heading pattern, its fold, its
# trim, its cap, its reading of the duty rows and its own patterns for the
# refused constructs. A break in one reader then leaves the other standing,
# and the differential names the disagreement.

_WALK_HEAD = re.compile(r"^## ")
_WALK_FENCE = re.compile(r"^ {0,3}(```|~~~)")
_WALK_INDENT = re.compile(r"^ {1,3}## ")
_WALK_FOLDS = ("feature flag", "feature flags")


def _walk_named(table) -> set:
    """The methods the duty's rows name, read again by the second reader."""
    duty = table.get("duty") if isinstance(table, dict) else None
    named = set()
    for row in duty if isinstance(duty, list) else []:
        if not isinstance(row, dict):
            continue
        methods = row.get("methods")
        if isinstance(methods, list):
            named.update(one for one in methods if isinstance(one, str))
    return named


def _walk_surface(lines: list[str]) -> set:
    """The refused constructs of the closed surface, found again by the
    second reader's own patterns: a fence opener, an HTML comment, an
    indented ``## `` heading."""
    refused = set()
    for line in lines:
        if _WALK_FENCE.match(line):
            refused.add("fence")
        if "<!--" in line:
            refused.add("comment")
        if _WALK_INDENT.match(line):
            refused.add("indented heading")
    return refused


@functools.lru_cache(maxsize=1)
def _walk_tight_bounds() -> frozenset:
    """The methods the builders' and support lints bound at 8, loaded again
    for the second reader."""
    builders = _load("afd_builders_walk", "tests/lint/test_agents_builders.py")
    support = _load("afd_support_walk", "tests/lint/test_agents_support_files.py")
    return frozenset(builders.TEN) | frozenset(support.SUPPORT_METHODS)


def _walk_cap(name: str) -> int:
    return EIGHT_CAP if name in _walk_tight_bounds() else LINE_CAP


def _walk_trim(lines: list[str]) -> list[str]:
    body = list(lines)
    while body and not body[0].strip():
        body.pop(0)
    while body and not body[-1].strip():
        body.pop()
    return body


def walk_problems(table, methods) -> list[tuple[str, str]]:
    """The second checker of 5.4: its own walk of the structural sentences of
    3.2 over raw lines -- no fence and no comment read, the refusals of the
    closed surface named, no helper of the first checker called. Returns
    ``(clause, file)`` pairs; a disagreement of the two readers of a method
    file is what the differential names."""
    problems: list[tuple[str, str]] = []
    named = _walk_named(table)
    for name in sorted(methods):
        lines = methods[name].split("\n")
        trouble: list[tuple[str, str]] = []
        if name in named:
            for _construct in sorted(_walk_surface(lines)):
                trouble.append(("(b)", f"methods/{name}.md"))
        heads = [
            (index, line) for index, line in enumerate(lines)
            if _WALK_HEAD.match(line)]
        mine = [(start, line) for start, line in heads if line == HEADING]
        if not mine and name in named:
            trouble.append(("(a)", f"methods/{name}.md"))
        folds = [
            " ".join(line[3:].lower().split())
            for _start, line in heads if line != HEADING]
        if any(text in _WALK_FOLDS for text in folds):
            trouble.append(("(b)", f"methods/{name}.md"))
        if len(mine) > 1:
            trouble.append(("(b)", f"methods/{name}.md"))
        if mine and name not in named:
            trouble.append(("(b)", f"methods/{name}.md"))
        steps = next((i for i, line in heads if line == "## Steps"), -1)
        do_not = next((i for i, line in heads if line == DO_NOT), -1)
        for start, _line in mine:
            stop = next((i for i, _s in heads if i > start), len(lines))
            if steps < 0 or do_not < 0 or not (steps < start < do_not):
                trouble.append(("(b)", f"methods/{name}.md"))
                continue
            tail = lines[stop][3:].strip() if stop < len(lines) else ""
            ok_places = ("Do not", "Commits made by hand") \
                if name == "review-story-diff" else ("Do not",)
            if tail not in ok_places:
                trouble.append(("(b)", f"methods/{name}.md"))
            held_over = len(_walk_trim(lines[start + 1: stop]))
            if held_over > _walk_cap(name):
                trouble.append(("(i)", f"methods/{name}.md"))
        problems += trouble
    return problems


def _pairs(problems: list[str]) -> set:
    """The ``(clause, file)`` pairs of fault lines, the two checkers' common
    coin."""
    found = set()
    for line in problems:
        match = re.search(r"^(methods/\S+?\.md): \((.)\)", line)
        if match:
            found.add((f"({match.group(2)})", match.group(1)))
    return found


# --- the tests ---------------------------------------------------------------


def _design_files():
    """``(table, methods, agents, design)`` of the live tree, the design read
    through ``design_path`` (E6), never by a path built from the spec."""
    table = _toml(CK.design_path("tables/flag-duties.toml"))
    story_checks = _toml(CK.design_path("tables/flag-story-checks.toml"))
    topic = CK.design_path("topics/flag-system-choice.md").read_text(encoding="utf-8")
    design = {"flag-story-checks": story_checks, "flag-system-choice": topic}
    return table, _read_dir("methods"), _read_dir("agents"), design


def _toml(path: Path) -> dict:
    import tomllib

    return tomllib.loads(path.read_text(encoding="utf-8"))


def _read_dir(folder: str) -> dict:
    return {
        path.stem: path.read_text(encoding="utf-8")
        for path in sorted((PLUGIN / folder).glob("*.md"))
    }


def _live_table() -> dict:
    return _design_files()[0]


def _synthetic(name: str, body: str) -> str:
    """One method file's text: the section's body, line for line, in the
    window (no blank lines around it, so the count is the lines passed)."""
    return f"# m\n\n## Steps\n\n{HEADING}\n{body}\n\n## Do not\n"


class TestFlagDutiesLive(unittest.TestCase):
    """L-FLAG over the shipped tree, and the homes of the check."""

    def test_live(self):
        table, methods, agents, design = _design_files()
        self.assertEqual(flag_duty_problems(table, methods, agents, design), [])

    def test_fact_ways(self):
        _t, methods, _a, _d = _design_files()
        self.assertEqual(fact_way_problems(methods), [])

    def test_walk_agrees_on_the_tree(self):
        table, methods, _a, _d = _design_files()
        live = _pairs([
            p for p in flag_duty_problems(table, methods, {}, {})
            if any(clause in p for clause in STRUCTURAL)])
        walked = set(walk_problems(table, methods))
        self.assertEqual(walked, live)

    def test_homes(self):
        homes = _toml(NEXT / "tests/lint/checks.toml")
        design = _toml(CK.design_path("tables/lint-checks.toml"))
        self.assertEqual(sorted(homes), sorted(design))
        self.assertEqual(homes["L-FLAG"]["home"], "tests/lint/test_flag_duties.py")
        self.assertEqual(homes["L-FLAG"]["open"], "")
        self.assertIn("## Do not", design["L-FLAG"]["what"])

    def test_author_row(self):
        ss = _load("afd_ss", "tests/unit/test_skills_authoring_support.py")
        text = (PLUGIN / "skills/author/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("4. " + ss.M3, text)
        self.assertIn(ss.M3, ss.SENTENCES["author"])
        rows = [line.strip() for line in text.split("\n") if line.strip().startswith("| `")]
        story_at = next(i for i, row in enumerate(rows) if row.startswith("| `story`"))
        self.assertEqual(
            rows[story_at + 1], "| `flag` | `story-writer` | `story` (`methods/story.md`) |")
        types = [entry for entry in ss.AUTHOR_TYPES if "flag" in entry[0]]
        self.assertEqual(types, [(("flag",), "story-writer", ("story",))])


class TestCarry(unittest.TestCase):
    """3.1's carry table, per method: what each section must hold."""

    def test_live_carries(self):
        _t, methods, _a, _d = _design_files()
        self.assertEqual(_carry_clause(methods), [])

    def test_missing_carry_is_named(self):
        _t, methods, _a, _d = _design_files()
        broken = dict(methods)
        broken["ui-tests"] = methods["ui-tests"].replace(
            "`flag_on_<k>`, `flag_off_<k>` or `flag_default_<k>`",
            "the token of the state", 1)
        problems = _carry_clause(broken)
        self.assertTrue(any("(f)" in p and "ui-tests" in p for p in problems), problems)

    def test_tdds_decision_record_phrase_is_named(self):
        """ORCH-153: the corrected clause's phrase is carried under (f)."""
        _t, methods, _a, _d = _design_files()
        broken = dict(methods)
        assert _DECISION_RECORD in methods["tdd"]
        broken["tdd"] = methods["tdd"].replace(" " + _DECISION_RECORD + ",", "", 1)
        problems = _carry_clause(broken)
        self.assertTrue(any("(f)" in p and "tdd" in p for p in problems), problems)

    def test_templates_out_of_story_is_named(self):
        _t, methods, _a, _d = _design_files()
        broken = dict(methods)
        assert "writes its record from `templates/flag.md`" in methods["story"]
        broken["story"] = methods["story"].replace(
            "writes its record from `templates/flag.md`, "
            "at the project's `.factory/stories/flags/<key>.md`",
            "writes its record, at the project's `.factory/stories/flags/<key>.md`", 1)
        problems = _carry_clause(broken)
        self.assertTrue(any("templates/flag.md" in p for p in problems), problems)


class TestComputedRules(unittest.TestCase):
    """The computed rules, worked by hand (WR-flags-duties-a-2): the body is
    counted without the heading; the builders' and support methods are bound
    at 8; a repeat is named whatever the agent; the first sentence, not the
    first line; the checked rule in both homes; the leads in architecture's
    section; a second way to a fact; malformed shapes named, never raised;
    the Commits follower only in review-story-diff."""

    def test_i_counts_the_body_lines(self):
        twelve = _synthetic("m", "\n".join(f"line {i}" for i in range(12)))
        thirteen = _synthetic("m", "\n".join(f"line {i}" for i in range(13)))
        self.assertEqual(_length_clause({"m": twelve}), [])
        problems = _length_clause({"m": thirteen})
        self.assertEqual(problems, ["methods/m.md: (i): the section runs 13 lines, over 12"])

    def test_the_eight_line_bound(self):
        nine = _synthetic("m", "\n".join(f"word {i}" for i in range(9)))
        problems = _length_clause({"ui-tests": nine})
        self.assertEqual(problems, ["methods/ui-tests.md: (i): the section runs 9 lines, over 8"])
        twelve = _synthetic("m", "\n".join(f"word {i}" for i in range(12)))
        problems = _length_clause({"ci": twelve})
        self.assertTrue(any("over 8" in p for p in problems), problems)
        self.assertEqual(_length_clause({"failing-tests": twelve}), [])

    def test_d_names_a_repeat_same_agent(self):
        row = {"agent": "devops", "methods": ["ci"], "checked_by": "x", "duty": "d"}
        two_rows = {"duty": [row, dict(row)]}
        problems = _table_clause(two_rows)
        self.assertTrue(any("(d)" in p and "ci" in p for p in problems), problems)
        in_row = {"duty": [dict(row, methods=["ci", "ci"])]}
        problems = _table_clause(in_row)
        self.assertTrue(any("(d)" in p and "ci" in p for p in problems), problems)

    def test_e_reads_the_first_sentence(self):
        text = (
            "# m\n\n## Steps\n\n" + HEADING + "\n\nOnly when the story needs the key,\n"
            "the section applies to `flag` and to no other story.\n\n## Do not\n")
        self.assertEqual(_opener_clause({"duty": [{"methods": ["tdd"]}]}, {"tdd": text}), [])

    def test_g_checked_rule_both_homes(self):
        _t, methods, _a, design = _design_files()
        broken = dict(methods)
        broken["security-review"] = methods["security-review"].replace(
            "`not_checkable` leaves it open", "leaves it open", 1)
        problems = _s3_clause(design, broken, _test_writer_methods(_t))
        self.assertTrue(any("(g)" in p and "security-review" in p for p in problems), problems)

    def test_g_leads_in_architectures_section(self):
        _t, methods, _a, design = _design_files()
        broken = dict(methods)
        anchor = "`Tests and local runs`, `Kill switch`, `Definitions and keys`"
        assert anchor in methods["architecture"]
        without = methods["architecture"].replace(anchor, anchor.replace("`Kill switch`, ", ""))
        broken["architecture"] = without + "\nKill switch, later in the file.\n"
        problems = _s3_clause(design, broken, _test_writer_methods(_t))
        self.assertTrue(any("Kill switch" in p and "(g)" in p for p in problems), problems)

    def test_s4_names_a_second_way(self):
        _t, methods, _a, _d = _design_files()
        broken = dict(methods)
        broken["ci"] = methods["ci"].replace(
            "Only when the decision record", "Only when `flags.state` and the decision record", 1)
        problems = fact_way_problems(broken)
        self.assertTrue(any("`flags.state`" in p and "ci" in p for p in problems), problems)

    def test_malformed_shapes_are_named_not_raised(self):
        _table, methods, _a, design = _design_files()
        shapes = (
            {},
            {"duty": {"agent": "devops"}},
            {"duty": ["a", "b"]},
            {"duty": [{"agent": "devops", "methods": ["ci"], "checked_by": "x",
                       "duty": ["span"]}]},
        )
        for shape in shapes:
            problems = flag_duty_problems(shape, methods, {}, design)
            self.assertTrue(
                any("(d)" in p for p in problems), (shape, problems))

    def test_the_commits_follower_only_in_review_story_diff(self):
        text = (
            "# m\n\n## Steps\n\n" + HEADING + "\n\nOnly when.\n\n"
            "## Commits made by hand\n\nx\n\n## Do not\n")
        table = {"duty": [{"agent": "devops", "methods": ["story"], "checked_by": "x",
                           "duty": "d"}]}
        problems = _placement_clause(table, {"story": text})
        self.assertTrue(any("not directly before" in p for p in problems), problems)
        other = {"duty": [{"agent": "adversary", "methods": ["review-story-diff"],
                           "checked_by": "x", "duty": "d"}]}
        for name in ("review-story-diff",):
            problems = _placement_clause(other, {name: text})
            self.assertFalse(any("not directly before" in p for p in problems), problems)


class TestLoudness(unittest.TestCase):
    """A fault the tree can take is named: the guard never passes in silence,
    and each sub-clause's own message is measured."""

    def setUp(self):
        self.table, self.methods, self.agents, self.design = _design_files()
        self.assertEqual(
            flag_duty_problems(self.table, self.methods, self.agents, self.design), [])

    def _broken(self, name: str, old: str, new: str) -> dict:
        methods = dict(self.methods)
        assert old in methods[name], name
        methods[name] = methods[name].replace(old, new, 1)
        return methods

    def _clause(self, needle: str, problems: list[str]):
        self.assertTrue(any(needle in p for p in problems), problems)

    def test_a_missing_section_is_named(self):
        broken = self._broken("ci", HEADING + "\n", "## Gone\n")
        problems = flag_duty_problems(self.table, broken, self.agents, self.design)
        self._clause("(a)", problems)
        self.assertTrue(any("ci" in p for p in problems), problems)

    def test_a_no_file_is_named(self):
        methods = dict(self.methods)
        del methods["ci"]
        problems = flag_duty_problems(self.table, methods, self.agents, self.design)
        self._clause("(a)", problems)

    def test_b_a_section_on_demo_is_named(self):
        methods = dict(self.methods)
        methods["demo"] = methods["demo"] + "\n" + HEADING + "\n\nOnly when.\n\n"
        problems = flag_duty_problems(self.table, methods, self.agents, self.design)
        self.assertTrue(any("no duty names it" in p for p in problems), problems)

    def test_b_folded_heading_is_named(self):
        broken = self._broken("tdd", HEADING, "## Feature Flag")
        problems = flag_duty_problems(self.table, broken, self.agents, self.design)
        self._clause("(b)", problems)
        self.assertTrue(any("folds to" in p for p in problems), problems)

    def test_b_two_sections_are_named(self):
        broken = self._broken(
            "tdd", DO_NOT, HEADING + "\n\nOnly while flags are on.\n\n" + DO_NOT)
        problems = flag_duty_problems(self.table, broken, self.agents, self.design)
        self.assertTrue(any("two ## Feature flags sections" in p for p in problems), problems)

    def test_b_outside_the_window_is_named(self):
        broken = self._broken(
            "tdd", "## Finish",
            "## Finish\n\n" + HEADING + "\n\nOnly while flags are on.\n\n")
        problems = flag_duty_problems(self.table, broken, self.agents, self.design)
        self.assertTrue(any("outside ## Steps to ## Do not" in p for p in problems), problems)

    def test_b_not_directly_before_is_named(self):
        broken = self._broken(
            "tdd", "never write a key.\n\n## Do not",
            "never write a key.\n\n## Finish\n\n## Do not")
        problems = flag_duty_problems(self.table, broken, self.agents, self.design)
        self.assertTrue(any("not directly before" in p for p in problems), problems)

    def test_b_a_fence_is_named(self):
        """The closed surface's own loudness (WR-flags-duties-a-5): a code
        fence in a duty's method is the fault its message names."""
        broken = self._broken("tdd", HEADING, "```flags\n" + HEADING + "\n```")
        problems = flag_duty_problems(self.table, broken, self.agents, self.design)
        self.assertTrue(
            any("code fence" in p and "tdd" in p for p in problems), problems)

    def test_b_an_html_comment_is_named(self):
        broken = self._broken(
            "tdd", "## Finish", "<!-- drafted elsewhere -->\n\n## Finish")
        problems = flag_duty_problems(self.table, broken, self.agents, self.design)
        self.assertTrue(
            any("HTML comment" in p and "tdd" in p for p in problems), problems)

    def test_b_an_indented_heading_is_named(self):
        broken = self._broken("tdd", "## Finish", "  ## Finish")
        problems = flag_duty_problems(self.table, broken, self.agents, self.design)
        self.assertTrue(
            any("indented" in p and "tdd" in p for p in problems), problems)

    def test_c_agent_does_not_list_is_named(self):
        agents = dict(self.agents)
        agents["devops"] = self.agents["devops"].replace("`ci`", "`toolchain`", 1)
        self._clause(
            "(c)", flag_duty_problems(self.table, self.methods, agents, self.design))

    def test_d_method_in_two_rows_is_named(self):
        import copy

        table = copy.deepcopy(self.table)
        table["duty"][0]["methods"] = list(table["duty"][0]["methods"]) + ["ci"]
        self._clause("(d)", flag_duty_problems(table, self.methods, self.agents, self.design))

    def test_d_row_lacking_a_key_is_named(self):
        import copy

        table = copy.deepcopy(self.table)
        del table["duty"][0]["checked_by"]
        self._clause("(d)", flag_duty_problems(table, self.methods, self.agents, self.design))

    def test_d_empty_table_is_named(self):
        self._clause("(d)", flag_duty_problems({}, self.methods, self.agents, self.design))

    def test_d_agent_off_the_roster_is_named(self):
        import copy

        table = copy.deepcopy(self.table)
        table["duty"][0]["agent"] = "marketing"
        self._clause("(d)", flag_duty_problems(table, self.methods, self.agents, self.design))

    def test_e_opener_is_named(self):
        broken = self._broken("tdd", "Only when the story names `flag`", "When the story")
        self._clause(
            "(e)", flag_duty_problems(self.table, broken, self.agents, self.design))

    def test_e_executed_opener_lacks_the_key_is_named(self):
        broken = self._broken(
            "tdd",
            "Only when the story names `flag`, or an item to account for named "
            "`flag-off` or `not-a-flag`: read a flag only",
            "Only when the story proceeds, or an item the gate names: read a flag only")
        problems = flag_duty_problems(self.table, broken, self.agents, self.design)
        self.assertTrue(any("names neither" in p and "(e)" in p for p in problems), problems)

    def test_f_dropped_span_is_named(self):
        broken = self._broken("ingest-deepen", "`none found`", "none at all")
        problems = flag_duty_problems(self.table, broken, self.agents, self.design)
        self.assertTrue(
            any("(f)" in p and "the duty's span `none found`" in p for p in problems),
            problems)

    def test_g_moved_topic_lead_is_named(self):
        design = dict(self.design)
        design["flag-system-choice"] = self.design["flag-system-choice"].replace(
            "**Kill switch**", "**The kill switch**", 1)
        self._clause(
            "(g)", flag_duty_problems(self.table, self.methods, self.agents, design))

    def test_g_dropped_item_name_is_named(self):
        broken = self._broken("security-review", "`flag-system`", "the system item")
        self._clause(
            "(g)", flag_duty_problems(self.table, broken, self.agents, self.design))

    def test_h_dropped_not_on_is_named(self):
        broken = self._broken("story", "name no flag", "write no flag")
        problems = flag_duty_problems(self.table, broken, self.agents, self.design)
        self.assertTrue(any("does not hold name no flag" in p for p in problems), problems)

    def test_h_blocked_kind_is_named(self):
        broken = dict(self.methods)
        broken["story"] = self.methods["story"].replace(
            "`blocked`, kind `other`", "blocked, kind other")
        problems = flag_duty_problems(self.table, broken, self.agents, self.design)
        self.assertTrue(
            any("not named `blocked`, kind `other`" in p for p in problems), problems)

    def test_i_overlong_section_is_named(self):
        broken = self._broken(
            "ci", "Only when the decision record",
            "Only when the decision record\n\n" + "pad\n" * (LINE_CAP + 1))
        self._clause(
            "(i)", flag_duty_problems(self.table, broken, self.agents, self.design))


class TestFactWays(unittest.TestCase):
    """S4's loudness: a fact with no carrier, a span outside its homes and a
    named way outside its homes are each named."""

    def setUp(self):
        _t, methods, _a, _d = _design_files()
        self.methods = methods
        self.assertEqual(fact_way_problems(methods), [])

    def test_a_fact_without_a_carrier_is_named(self):
        span = "`vsdd -C <project dir> config --json`"
        broken = {name: text.replace(span, "the configuration")
                  for name, text in self.methods.items()}
        problems = fact_way_problems(broken)
        self.assertTrue(
            any(f"S4: no section reads {span.strip(chr(96))}" in p for p in problems),
            problems)

    def test_a_span_outside_its_homes_is_named(self):
        broken = dict(self.methods)
        broken["ci"] = self.methods["ci"].replace(
            "Only when the decision record", "Only when `F-ON:` and the decision record", 1)
        problems = fact_way_problems(broken)
        self.assertTrue(any("F-ON:" in p and "ci" in p for p in problems), problems)

    def test_a_fact_name_outside_its_homes_is_named(self):
        broken = dict(self.methods)
        broken["ci"] = self.methods["ci"].replace(
            "Only when the decision record",
            "Only when `flags.state` and the decision record", 1)
        problems = fact_way_problems(broken)
        self.assertTrue(any("`flags.state`" in p and "ci" in p for p in problems), problems)


class TestGuardReads(unittest.TestCase):
    """S3's guards never pass on silence: a design read that yields nothing
    to check is itself the fault (WR-flags-duties-a-4)."""

    def test_states_read_emptied_is_named(self):
        table, methods, _a, _d = _design_files()
        problems = _s3_clause(
            {"flag-story-checks": {}, "flag-system-choice": ""},
            methods, _test_writer_methods(table))
        self.assertTrue(
            any("F-STATES.reads yields no state token" in p for p in problems), problems)

    def test_items_refuses_emptied_is_named(self):
        table, methods, _a, design = _design_files()
        story_checks = dict(design["flag-story-checks"])
        story_checks.pop("F-ITEMS")
        problems = _s3_clause(
            {"flag-story-checks": story_checks,
             "flag-system-choice": design["flag-system-choice"]},
            methods, _test_writer_methods(table))
        self.assertTrue(
            any("F-ITEMS.refuses yields no item name" in p for p in problems), problems)

    def test_topic_lead_emptied_is_named(self):
        table, methods, _a, design = _design_files()
        problems = _s3_clause(
            {"flag-story-checks": design["flag-story-checks"], "flag-system-choice": ""},
            methods, _test_writer_methods(table))
        self.assertTrue(
            any("yields no bold lead of the record" in p for p in problems), problems)

    def test_empty_design_names_all_three(self):
        table, methods, _a, _d = _design_files()
        problems = _s3_clause({}, methods, _test_writer_methods(table))
        self.assertGreaterEqual(len(problems), 3)


class TestInputForms(unittest.TestCase):
    """The plan's 5.1: the inputs the predicate does not expect."""

    def test_design_file_in_neither_home(self):
        with self.assertRaises(CK.CheckError):
            CK.design_path("tables/flag-duties.toml", dirs=(NEXT / "no", NEXT / "also"))

    def test_not_toml_raises_tomldecode(self):
        import tempfile
        import tomllib

        handle = tempfile.NamedTemporaryFile("w", suffix=".toml", delete=False)
        handle.write("[[duty]]\nagent = no quotes\n")
        handle.close()
        try:
            with self.assertRaises(tomllib.TOMLDecodeError):
                _toml(Path(handle.name))
        finally:
            Path(handle.name).unlink()

    def test_span_with_specials_compared_as_text(self):
        """5.1: a span holding ``<``, ``:`` or a glob character is no fault of
        its own; it is compared as text."""
        _table, methods, _agents, _design = _design_files()
        self.assertEqual(_span_clause(_live_table(), methods), [])
        table = {"duty": [{
            "agent": "devops", "methods": ["ci"], "checked_by": "x",
            "duty": "Say `flag-?<key>*` and stop.",
        }]}
        problems = _span_clause(table, methods)
        self.assertTrue(any("(f)" in p and "flag-?<key>*" in p for p in problems), problems)

    def test_a_fenced_heading_is_refused_not_hidden(self):
        """5.4 amended: a fence around the section hides nothing -- the
        heading is still read as the section, and the fence itself is the
        fault clause (b) names."""
        _t, methods, _a, _d = _design_files()
        broken = dict(methods)
        broken["ci"] = methods["ci"].replace(
            "\n" + HEADING + "\n", "\n```flags\n" + HEADING + "\n```\n", 1)
        self.assertEqual(len(sections_of(broken["ci"])), 1)
        problems = _placement_clause(_live_table(), broken)
        fence_faults = [p for p in problems if "code fence" in p]
        self.assertEqual(len(fence_faults), 1, problems)
        self.assertIn("methods/ci.md", fence_faults[0])


class TestExamples(unittest.TestCase):
    """S2 by hand: one of two methods is enough; none, or another row's only,
    is named; a method's own name is exempt; no span passes."""

    ROW = {"agent": "story-writer", "methods": ["decompose", "story"], "checked_by": "x",
           "duty": "Carry the `outline` and name `decompose`."}

    @staticmethod
    def _methods(*bodies: str) -> dict:
        template = "# m\n\n## Steps\n\n## Do not\n\n" + HEADING + "\n\n{}\n\n## Do not\n"
        return {
            "decompose": template.format(bodies[0]),
            "story": template.format(bodies[1] if len(bodies) > 1 else ""),
        }

    def test_span_in_one_of_two_passes(self):
        methods = self._methods("the `outline` is read", "nothing")
        self.assertEqual(_span_clause({"duty": [self.ROW]}, methods), [])

    def test_span_in_none_is_named(self):
        methods = self._methods("nothing", "nothing")
        problems = _span_clause({"duty": [self.ROW]}, methods)
        self.assertTrue(any("(f)" in p and "outline" in p for p in problems), problems)

    def test_span_in_another_rows_method_only_is_named(self):
        methods = self._methods("nothing", "nothing")
        methods["ci"] = self._methods("the `outline` is read")["decompose"]
        problems = _span_clause({"duty": [self.ROW]}, methods)
        self.assertTrue(any("outline" in p for p in problems), problems)

    def test_own_method_name_exempt(self):
        row = dict(self.ROW, duty="Carry the `decompose` name.")
        self.assertEqual(_span_clause({"duty": [row]}, self._methods("", "")), [])

    def test_no_span_passes(self):
        row = dict(self.ROW, duty="Carry it.")
        self.assertEqual(_span_clause({"duty": [row]}, self._methods("", "")), [])


class TestOpeners(unittest.TestCase):
    """S1 in the six; S5; D4's sentence."""

    def test_s5_and_kind_stop(self):
        _t, methods, _a, _d = _design_files()
        story = "\n".join(p for _s, _a, _l, p in sections_of(methods["story"]))
        decompose = "\n".join(p for _s, _a, _l, p in sections_of(methods["decompose"]))
        self.assertIn("name no flag", story)
        self.assertIn("name no flag", decompose)
        self.assertIn("`blocked`, kind `other`", story)
        self.assertIn("file the request again with intent=enhancement", story)
        self.assertIn("file the request again with intent=bug-fix", story)

    def test_the_opener_out_of_tdd_is_named(self):
        _t, methods, _a, _d = _design_files()
        broken = dict(methods)
        broken["tdd"] = methods["tdd"].replace(
            "Only when the story names `flag`", "When the story names `flag`", 1)
        problems = _opener_clause({"duty": [{"methods": ["tdd"]}]}, broken)
        self.assertTrue(any("tdd" in p and "(e)" in p for p in problems), problems)


class TestItems(unittest.TestCase):
    """S3 and D31-8: the reviewers' texts of the items."""

    def test_items_accounted_and_open(self):
        _t, methods, _a, _d = _design_files()
        review = "\n".join(
            p for _s, _a, _l, p in sections_of(methods["review-story-diff"]))
        self.assertIn("`checked`", review)
        self.assertIn("`not_checkable`", review)

    def test_not_checkable_out_of_review_story_diff_is_named(self):
        """D31-8's text stands, and the break that takes `not_checkable` out
        of the section is named by the S3 guard itself."""
        _t, methods, _a, design = _design_files()
        review = "\n".join(p for _s, _a2, _l, p in sections_of(methods["review-story-diff"]))
        self.assertIn("`not_checkable`", review)
        broken = dict(methods)
        anchor = "only `checked` accounts for one; `not_checkable` leaves it open"
        assert anchor in methods["review-story-diff"]
        broken["review-story-diff"] = methods["review-story-diff"].replace(
            anchor, "only `checked` accounts for one; not checkable leaves it open", 1)
        gone = "\n".join(p for _s, _a2, _l, p in sections_of(broken["review-story-diff"]))
        self.assertNotIn("`not_checkable`", gone)
        problems = _s3_clause(design, broken, _test_writer_methods(_t))
        self.assertTrue(
            any("(g)" in p and "review-story-diff" in p for p in problems), problems)

    def test_a_state_token_out_of_the_test_writers_is_named(self):
        _t, methods, _a, design = _design_files()
        broken = {name: text.replace("`flag_on_<k>`", "on-token")
                  for name, text in methods.items()}
        problems = _s3_clause(design, broken, _test_writer_methods(_t))
        self.assertTrue(any("flag_on_<k>" in p for p in problems), problems)

    def test_a_method_gaining_the_test_writer_row_is_named(self):
        """WR-flags-duties-a-8: the test writers are read from the table, so
        a method the row gains is one of the writers the S3 guard reads."""
        import copy

        table = copy.deepcopy(_live_table())
        row = next(r for r in table["duty"] if r.get("agent") == "test-writer")
        row["methods"] = list(row["methods"]) + ["ci"]
        _t, methods, _a, design = _design_files()
        broken = {name: text.replace("`flag_on_<k>`", "on-token")
                  for name, text in methods.items() if name != "ci"}
        problems = _s3_clause(design, broken, _test_writer_methods(table))
        self.assertTrue(
            any("(g)" in p and "flag_on_<k>" in p and "ci" in p for p in problems), problems)


class TestDifferential(unittest.TestCase):
    """The plan's 5.4: a line walk from the clause sentences over 300
    generated files, agreeing with the section reader. The cases carry
    fences, indented headings, fenced ``## `` lines and spans; both readers
    read raw lines over the closed surface, so a fence is refused by both,
    never interpreted."""

    TEMPLATE = (
        "# m\n\n## When\nwhen\n\n## Inputs\ninputs\n\n## Steps\nsteps\n\n"
        "{section}## Do not\ndo not\n\n## Finish\nfinish\n\n## Result\nresult\n"
    )

    def _cases(self):
        import random

        rng = random.Random(20261202)
        good = HEADING + "\n\nOnly while flags are on: carry the `outline`.\n\n"
        yield "good", self.TEMPLATE.format(section=good)
        forms = [
            "",                                     # no section
            "## Flags\n\nOnly when.\n\n",           # a heading that is not the line
            "## Feature Flag\n\nOnly when.\n\n",    # folds
            "## feature flags\n\nOnly when.\n\n",   # folds
            HEADING + "\n\nOnly when.\n\n## Commits made by hand\n\nx\n\n",
            HEADING + "\n\n" + "\n".join(
                f"line {i}" for i in range(LINE_CAP + 2)) + "\n\n",   # over the cap
            "```md\n" + HEADING + "\n```\n\nOnly when.\n\n",      # fenced, info string
            "~~~\n" + HEADING + "\n~~~\n\nOnly when.\n\n",        # fenced, tildes
            "    " + HEADING + "\n\nOnly when.\n\n",              # four spaces: code
            "   " + HEADING + "\n\nOnly when.\n\n",               # three spaces: refused
            HEADING + "\n\nOnly when.\n\n```\n## Do not\n```\n\nthe `outline` "
            "stays inside\n\n",                                   # a fenced ## line
            good + "the `outline` is read in a span.\n\n",        # spans
        ]
        for i, form in enumerate(forms):
            yield f"form{i}", self.TEMPLATE.format(section=form)
        for i in range(287):
            choice = rng.randrange(8)
            if choice == 0:
                yield f"r{i}", self.TEMPLATE.format(section=good)
            elif choice == 1:
                yield f"r{i}", self.TEMPLATE.format(section="")
            elif choice == 2:
                yield f"r{i}", self.TEMPLATE.format(section=(
                    f"## Feature Fla{'g' * (1 + rng.randrange(2))}\n\nOnly when.\n\n"))
            elif choice == 3:
                yield f"r{i}", self.TEMPLATE.format(section=(
                    HEADING + "\n\n" + "\n".join(
                        f"word {j}" for j in range(rng.randrange(LINE_CAP + 4))) + "\n\n"))
            elif choice == 4:
                yield f"r{i}", self.TEMPLATE.format(section="") + "\n" + HEADING + "\n"
            elif choice == 5:
                yield f"r{i}", self.TEMPLATE.format(section=(
                    "```\n" + HEADING + "\n```\n\nOnly when.\n\n"))
            elif choice == 6:
                yield f"r{i}", self.TEMPLATE.format(section=(
                    "~~~\n" + HEADING + "\n~~~\n\nOnly when.\n\n"))
            else:
                yield f"r{i}", self.TEMPLATE.format(section=(
                    HEADING + "\n\nOnly when.\n\n```\n## Do not\n```\n\ntail\n\n"))

    def test_three_hundred_files_agree(self):
        table = {"duty": [{"agent": "devops", "methods": ["m"], "checked_by": "x",
                           "duty": "d"}]}
        counted = 0
        for name, text in self._cases():
            methods = {"m": text}
            live = _pairs([
                p for p in flag_duty_problems(table, methods, {}, {})
                if any(clause in p for clause in STRUCTURAL)])
            walked = set(walk_problems(table, methods))
            self.assertEqual(walked, live, name)
            counted += 1
        self.assertGreaterEqual(counted, 300)


class TestDefinitionParity(unittest.TestCase):
    """fix-flag-contracts-C2-3: the four flag-contract definitions are said
    three times -- in ``requirements.md``, ``spec-delta.md`` and
    ``recover-contracts.md`` -- and no reader held the three equal: the
    lints read only the carry (the four names in backticks) and the homes
    of ``flags.kill_switch_seconds``. Measured on the base: in
    ``recover-contracts.md`` alone, ``within
    `flags.kill_switch_seconds`, without a restart`` replaced by ``within
    a minute, without a restart``, the round's whole line passed."""

    DEFINITIONS_FROM = "They are `fallback`:"

    def _definitions(self, text: str) -> str:
        sections = sections_of(text)
        assert len(sections) == 1, "exactly one Feature flags section"
        body = sections[0][3]
        at = body.find(self.DEFINITIONS_FROM)
        assert at >= 0, "the section holds no `They are `fallback`:`"
        return " ".join(body[at:].split())

    def test_the_three_definitions_are_equal(self):
        methods = _read_dir("methods")
        names = ("requirements", "spec-delta", "recover-contracts")
        said = {name: self._definitions(methods[name]) for name in names}
        first = said["requirements"]
        for name in names[1:]:
            self.assertEqual(
                said[name], first,
                f"the four definitions of {name}.md drift from "
                "requirements.md",
            )
        for definition in ("fallback", "startup", "kill_switch", "offline"):
            self.assertIn(f"`{definition}`", first, definition)


if __name__ == "__main__":
    unittest.main()
