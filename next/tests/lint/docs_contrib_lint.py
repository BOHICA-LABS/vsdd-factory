"""The lint that holds the five root documents to the tree (package D3).

The five documents are the repository root ``CHANGELOG.md``, ``CLAUDE.md``,
``CONTRIBUTING.md``, ``README.md`` and ``RELEASING.md``: pure checks, one per
kind of drift, so that a later change of the tree fails the static tier until
the document follows. One of them, :func:`duration_problems`, joined for
ORCH-139 with a measurement behind it: no line that names ``check.py``, with
or without ``tools/``, states how long the command takes -- the lines are
measured against a closed table of time words, and what was measured has its
one home on the design's page of the check command. Each ``*_problems``
returns ``list[str]`` and never raises on a document's text: ``[]`` when the
document is clean, a string beginning ``<document>: `` for each defect, or
one beginning ``cannot measure: `` when the input cannot be measured. Nothing
here raises of its own: the readers catch ``UnicodeDecodeError`` and
``OSError`` alone, each giving its ``cannot measure``.

The grammars read raw text, not Markdown (D6): a ``## `` line inside a fenced
block reads as a heading, and a path is read wherever the regular expression
matches, a fence among the places it matches in. What the readers cannot
measure is held by review; the docstring of :func:`path_problems` says which
paths those are. The forms the grammars cannot read (DC-OPEN-1, held by
review; every case the round's entries name re-measured through its
grammar's own function on 2026-12-04 over the base af44047d, each one still
passed in silence): a root-level file name (``LICENSE``), a path outside the
anchors of :data:`ANCHORS` (``rewrite/STATE.md``), a count written in words
above twenty-nine (``thirty agents``), a count of ``one`` a noun in the
singular beside (``one agents``), the staging tree named without a slash
(``the `next` tree``, ``next``), a secret read by ``secrets: inherit`` or
``secrets[...]`` of a workflow call, a ``## `` line inside a fenced block,
which reads as a heading, a duration of the check stated on a line that does
not name the command, and a duration of the check written across two lines.

A path is resolved against ``SL.NEXT``, the root after cutover step X3 --
this module sits in the same tree, so the root is the parent of ``tests/``.
What a later unit builds is named now and waived while it is absent (D4):
:data:`WAITS` holds the two rows, each waived only while its marker path is
absent, the first row never waiving once ``COMPLETE`` stands.
"""

from __future__ import annotations

import re
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]

#: The five documents, by name at the root they serve.
DOCUMENTS = ("CHANGELOG.md", "CLAUDE.md", "CONTRIBUTING.md", "README.md", "RELEASING.md")

#: Each document's ``##`` headings in order; a fact not listed here is not
#: written. Other headings may stand between them.
HEADINGS = {
    "CHANGELOG.md": ("1.0.0",),
    "CLAUDE.md": (
        "Check your work",
        "Where things are",
        "Rules the checks enforce",
        "Git",
        "Releasing",
        "What this repository is not",
    ),
    "CONTRIBUTING.md": (
        "Set up",
        "Layout",
        "The check command",
        "The four test layers",
        "Adding an agent",
        "Adding a skill",
        "Adding a workflow",
        "Adding a rule",
        "Adding a subcommand",
        "Changelog",
        "Git and pull requests",
    ),
    "README.md": (
        "What it does",
        "Requirements",
        "Install",
        "First steps",
        "Documentation",
        "Contributing",
        "License",
    ),
    "RELEASING.md": (
        "The procedure",
        "What holds",
        "Secrets",
        "Why the marketplace is a separate repository",
        "Versions",
    ),
}

#: Lines-then-bytes maxima (D5). ``None``: no cap of that kind.
CAPS = {
    "CLAUDE.md": (60, 4096),
    "README.md": (149, None),
    "RELEASING.md": (80, None),
}

#: The eight job ids of ``release.yml`` in order (release-tools 3.3).
RELEASE_JOBS = ("check", "verify", "e2e", "tested", "untested", "tag", "release", "marketplace")

#: What a later unit builds, named now (D4). Each row is
#: ``(marker, unit, paths)``: the paths pass while the marker is absent, and
#: the waiver ends when the unit lands -- nobody edits a document or a test
#: for it. Row 1 is release-tools' (wave 5), row 2 docs-user's (7); the
#: marker is the row's first path, the map's ``docs/`` pages the rest. With
#: ``complete`` the first row waives nothing.
WAITS = (
    (
        "tools/release.py",
        "release-tools",
        (
            "tools/release.py",
            ".github/workflows/release.yml",
            "docs/migrating-from-rc.md",
            "tests/design/",
        ),
    ),
    (
        "tools/gen_reference.py",
        "docs-user",
        (
            "tools/gen_reference.py",
            "docs/",
            "docs/reference/",
            "docs/getting-started.md",
            "docs/concepts.md",
            "docs/running-the-pipeline.md",
            "docs/configuration.md",
            "docs/observability.md",
            "docs/troubleshooting.md",
            "docs/architecture.md",
        ),
    ),
)

#: The first path segments a document's path may begin with: the first
#: segments of ``tools/check.py``'s ``SKELETON_DIRS``, held equal to them by
#: ``test_docs_contrib_files.py``'s anchor tie (one home: ``SKELETON_DIRS``).
ANCHORS = ("plugins", "tools", "docs", "tests", "workflow-lib", ".github")

#: Characters a pattern environment opens after a path; the token is cut to
#: its last ``/`` before one.
_PATH_OPENERS = "<*{$["

#: G-ROW: a table row's other cells resolve these whole backticked spans
#: under the row's directory.
_ROW_NAME = re.compile(r"`([A-Za-z0-9_.-]+/?)`")

#: G-COUNT: a count of shipped parts in digits or a number word from two to
#: twenty, hyphenated ones to nine allowed on, emphasis or backticks around
#: the number allowed, up to three content words between the number and the
#: noun, none a function word of :data:`_FUNCTION_WORDS`, the noun plural.
#: ``one`` and counts above twenty-nine read as nothing (DC-OPEN-1).
_NUMBERS = (
    "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
    "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen",
    "seventeen", "eighteen", "nineteen", "twenty",
)
_ONES = ("one", "two", "three", "four", "five", "six", "seven", "eight", "nine")
_PART_NOUNS = (
    "agents", "skills", "workflows", "hooks", "rules", "methods", "schemas",
    "templates", "commands", "subcommands", "gates", "checks", "scripts",
)
_EMPHASIS = r"(?:\*\*|`)?"
#: Words that mark prose rather than a count: a sentence like ``Node 24 runs
#: the workflows`` states no count, so none of these may stand between the
#: number and the noun (WR-docs-contrib-C1-2). A hyphenated word counts as a
#: function word only when its first part is one: the lookahead ends in
#: whitespace, not a word boundary, so the whole hyphenated token is compared
#: and ``20 in-process hooks`` is refused (WR-docs-contrib-C2-1).
_FUNCTION_WORDS = (
    "the", "a", "an", "of", "and", "or", "to", "in", "on", "at", "by",
    "for", "from", "with", "when", "if", "than", "run", "runs", "is", "are",
)
_COUNT_GAP = r"(?:(?!(?:%s)\s)[a-z-]+\s+){0,3}" % "|".join(_FUNCTION_WORDS)
_COUNT_RE = re.compile(
    r"(?<![\w.])%s(\d+|(?:%s)(?:-(?:%s))?)%s\s+%s(%s)\b"
    % (_EMPHASIS, "|".join(_NUMBERS), "|".join(_ONES), _EMPHASIS, _COUNT_GAP, "|".join(_PART_NOUNS)),
    re.IGNORECASE,
)

#: G-STAGE: no document names the staging tree, with or without a leading
#: ``./``.
_STAGING_RE = re.compile(r"(?<![A-Za-z0-9_./-])(?:\./)?(?:rewrite|next)/")

_HEADING_RE = re.compile(r"(?m)^## (.+)$")

#: L-DOC's heading form: ``## <title>`` or ``## <title> — <text>`` (a dated
#: release heading, ``## 1.0.1 — 2027-01-05``); the tail is no part of the
#: title a check names.
_TITLE_RE = re.compile(r"^(.+?)(?:\s+—\s+.*)?$")


def _title(heading: str) -> str:
    """The title of a ``##`` line: the text before its `` — <text>`` tail."""
    found = _TITLE_RE.match(heading.strip())
    return found.group(1) if found else heading.strip()

#: G-USAGE: the command's usage line, and a word a document writes after it.
_USAGE_LINE_RE = re.compile(r"^usage: check\.py \[(.+)\]$", re.MULTILINE)
_DOCUMENT_WORD_RE = re.compile(r"tools/check\.py[ \t]+([a-z][a-z0-9-]*)")

#: G-SECRET: a secret a workflow file reads, but the runner's own token.
_WORKFLOW_SECRET_RE = re.compile(r"\bsecrets\.([A-Z][A-Z0-9_]*)")

#: The install lines a document carries from the plugin's own README: a line
#: indented with blanks, on a line of its own. ``[ `` + ``\t]``, not ``\s+``:
#: ``\s+`` would read the newline that precedes an unindented line as the
#: indentation (WR-docs-contrib-11).
_INSTALL_LINE_RE = re.compile(r"(?m)^[ \t]+(/plugin .+)$")

#: The map: one list line a page, ``- [<title>](<path>): <for whom>``.
_MAP_LINE_RE = re.compile(r"(?m)^\s*-+\s+\[[^]]+\]\(([^)]+)\)\s*:")

_ITEM_RE = re.compile(r"(?m)^\s*[-*+]\s+(.*)$")


# ---------------------------------------------------------------------------
# The readers


def read_documents(root) -> tuple:
    """The five documents' texts by name, and a ``cannot measure`` problem for
    each that is absent, not UTF-8 or empty (5.1)."""
    texts: dict = {}
    problems: list = []
    for name in DOCUMENTS:
        path = Path(root) / name
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            problems.append(f"cannot measure: {name}: not UTF-8: {exc}")
            continue
        except OSError as exc:
            problems.append(f"cannot measure: {name}: unreadable: {exc}")
            continue
        if not text.strip():
            problems.append(f"cannot measure: {name}: empty")
            continue
        texts[name] = text
    return texts, problems


def section(text: str, heading: str) -> str:
    """The text under ``## <heading>`` to the next ``## `` line, both edges
    blank-stripped; ``""`` when the heading is absent. The heading line may
    carry a `` — <text>`` tail: ``section(text, "1.0.1")`` reads a
    ``## 1.0.1 — 2027-01-05`` line. Raw text (D6): a ``## `` line inside a
    fenced block reads as a heading."""
    lines: list = []
    active = False
    for line in text.splitlines():
        if line.startswith("## "):
            if active:
                break
            active = _title(line[3:]) == heading
            continue
        if active:
            lines.append(line)
    return "\n".join(lines).strip("\n")


# ---------------------------------------------------------------------------
# The paths


def _trim(token: str, follower: str) -> str:
    """The path as the grammar reads it: cut back to its last ``/`` before a
    pattern character, its trailing dots gone otherwise."""
    if follower and follower in _PATH_OPENERS:
        cut = token.rfind("/")
        return token[: cut + 1] if cut >= 0 else ""
    return token.rstrip(".")


def named_paths(text: str, anchors) -> list:
    """The path tokens of ``text`` under G-PATH, and, from a table row whose
    first cell is one backticked directory, each whole backticked
    ``[A-Za-z0-9_.-]+/?`` span of its other cells under that directory
    (G-ROW). First occurrences in order, none twice. A token may carry a
    leading ``./``. A token with a space, a
    non-ASCII letter or a glob character is read up to that character (5.1)."""
    found: list = []
    anchor_group = "|".join(re.escape(a) for a in sorted(set(anchors), key=len, reverse=True))
    # A token may carry a leading "./" (G-PATH): "./tools/check.py" is read.
    token_re = re.compile(rf"(?<![A-Za-z0-9_./<>-])(?:\./)?(?:{anchor_group})/[A-Za-z0-9_./-]*")
    directory_re = re.compile(r"`((?:%s)(?:/[A-Za-z0-9_.-]+)*/)`" % anchor_group)
    for line in text.splitlines():
        row_directory = ""
        stripped = line.strip()
        if stripped.startswith("|"):
            cells = stripped.strip("|").split("|")
            first = cells[0].strip() if cells else ""
            found_directory = directory_re.fullmatch(first)
            if found_directory:
                row_directory = found_directory.group(1)
                for cell in cells[1:]:
                    for name in _ROW_NAME.findall(cell):
                        token = row_directory + name
                        if token not in found:
                            found.append(token)
        for match in token_re.finditer(line):
            follower = line[match.end() : match.end() + 1]
            token = _trim(match.group(0), follower)
            if token and token not in found:
                found.append(token)
    return found


def waived_paths(root, waits=WAITS, complete=False) -> set:
    """The paths of ``waits`` waived under ``root`` (D4): each row's paths
    while that row's marker is absent, the first row never waiving with
    ``complete``. The one home of the waiver rule; ``path_problems`` and the
    tests read it."""
    root = Path(root)
    waived: set = set()
    for index, row in enumerate(waits):
        marker, _unit, paths = row
        if complete and index == 0:
            continue
        if not (root / marker).exists():
            waived.update(paths)
    return waived


def path_problems(texts, root, waits=WAITS, complete=False) -> list:
    """R1: every path a document names, resolved against ``root``, exists --
    a token ending ``/`` as a directory, any other as a path of either kind.
    A path a row of
    ``waits`` covers passes while that row's marker is absent (D4); with
    ``complete`` the first row waives nothing. What the grammar cannot read --
    a root-level file name, a path outside the anchors, a web address -- is
    held by review."""
    root = Path(root)
    waived = waived_paths(root, waits=waits, complete=complete)
    problems: list = []
    for name in sorted(texts):
        for token in named_paths(texts[name], ANCHORS):
            if token in waived:
                continue
            target = root / token
            if token.endswith("/"):
                if not target.is_dir():
                    problems.append(f"{name}: the directory {token} exists nowhere")
            elif not target.exists():
                problems.append(f"{name}: the path {token} exists nowhere")
    return problems


# ---------------------------------------------------------------------------
# The counts, the staging and the caps


def count_problems(texts) -> list:
    """R3: no document counts the shipped parts; everything that lists them
    is generated. Worked cases: ``20 agents``, ``twelve workflows``,
    ``13 model-visible skills``, ``2 rules``, ``20 shipped Python rules``,
    ``12 model-visible user skills``, ``20 in-process hooks``,
    ``12 on-demand skills``, a number in emphasis or in backticks
    over ``agents``, and ``twenty-one agents`` are refused; ``1 agent``,
    ``Python 3.11`` and prose that states no count -- ``Node 24 runs the
    workflows``, ``step 2 runs the hooks``, ``exit 2 when the hooks``,
    ``line 12 of the checks``, ``Python 3 and the rules``, ``the 2 tiers and
    the checks`` -- pass: no function word of ``_FUNCTION_WORDS`` may stand
    between the number and the noun, a hyphenated word being one only by its
    first part (WR-docs-contrib-C2-1)."""
    problems: list = []
    for name in sorted(texts):
        for match in _COUNT_RE.finditer(texts[name]):
            problems.append(f"{name}: counts the shipped parts ({match.group(0)!r}); the listings are generated")
    return problems


def staging_problems(texts) -> list:
    """R5: no document names ``rewrite/`` or ``next/``; every path is
    relative to the repository root as it stands after the cutover."""
    problems: list = []
    for name in sorted(texts):
        for match in _STAGING_RE.finditer(texts[name]):
            problems.append(f"{name}: names the staging tree ({match.group(0)!r}); paths are relative to the root")
    return problems


def cap_problems(texts, caps) -> list:
    """R6: a document over its cap of lines or bytes."""
    problems: list = []
    for name in sorted(texts):
        line_cap, byte_cap = caps.get(name, (None, None))
        text = texts[name]
        if line_cap is not None and len(text.splitlines()) > line_cap:
            problems.append(f"{name}: {len(text.splitlines())} lines is over the cap of {line_cap}")
        if byte_cap is not None and len(text.encode("utf-8")) > byte_cap:
            problems.append(f"{name}: {len(text.encode('utf-8'))} bytes is over the cap of {byte_cap}")
    return problems


def heading_problems(texts, headings) -> list:
    """R7's other half and the shape: each document's headings stand in the
    given order; others may stand between. A ``## `` line inside a fenced
    block reads as a heading (D6)."""
    problems: list = []
    for name in sorted(headings):
        text = texts.get(name, "")
        present = [_title(match.group(1)) for match in _HEADING_RE.finditer(text)]
        remaining = iter(present)
        for want in headings[name]:
            for got in remaining:
                if got == want:
                    break
            else:
                problems.append(f"{name}: the heading {want!r} is missing or out of order")
    return problems


# ---------------------------------------------------------------------------
# The check command's words and exits


def check_words(texts) -> set:
    """The words the documents write after ``tools/check.py`` (G-USAGE's
    document half)."""
    words: set = set()
    for text in texts.values():
        words.update(_DOCUMENT_WORD_RE.findall(text))
    return words


#: G-DURATION's closed table of time words (docs-contrib-r3-C1-3): the words
#: and their plurals. The table is closed: a spelling outside it is held by
#: review, not measured here.
_TIME_WORDS = (
    "second", "seconds", "sec", "secs",
    "minute", "minutes", "min", "mins",
    "hour", "hours", "hr", "hrs", "ms",
)
_TIME_WORD_RE = re.compile(
    r"(?<![A-Za-z])(?:%s)(?![A-Za-z])" % "|".join(sorted(_TIME_WORDS, key=len, reverse=True)),
    re.IGNORECASE,
)
#: The table's glued short forms: a word only two letters long that rides on
#: a digit (``45min``, ``1h``, ``~45m``); the hour's ``h`` is also read where
#: it stands spaced from its number (``1 h``, ``about 2 h``).
_GLUED_TIME_RE = re.compile(r"(?<=\d)(?:ms|m|h)(?![A-Za-z])|(?<=\d)[ \t]+h(?![A-Za-z])")
#: The table's one exception, split by the determiner (co-last-docs-lint-C2-1):
#: after ``the``, ``every`` or ``each`` the ordinal ``second`` states no
#: duration of the check (``the second step``, ``every second check``) and is
#: open -- no noun table follows it; after ``a`` or ``an`` it is open only
#: before one of the table's own nouns (``time``, ``run``, ``pass``,
#: ``tier``, ``look``, ``round``, ``try``, ``copy`` -- ``run it a second
#: time``, ``a second pass of the tier``); ``a second`` before any other
#: word is the unit (``a second at most``, ``a second timeout``).
#: ``Second`` at the start of a sentence (``Second time``) is still the unit,
#: held by review.
_SECOND_ORDINAL_RE = re.compile(
    r"\b(?:the|every|each)\s+second\b|\ban?\s+second(?=[ \t]+(?:time|run|pass|tier|look|round|try|copy)\b)",
    re.IGNORECASE,
)
#: The lines measured: every line that names the command, with or without
#: ``tools/``; the name has a left edge, so ``test_check.py`` is not the
#: command.
_CHECK_COMMAND_RE = re.compile(r"(?<![A-Za-z0-9_.-])check\.py")


def duration_problems(texts) -> list:
    """G-DURATION: no line of a document that names ``check.py`` -- with or
    without ``tools/`` -- states a duration of the command (ORCH-139): the
    number goes stale with every unit that adds tests, and the one home of
    what was measured is the design's page of the check command. The line is
    measured against the closed table :data:`_TIME_WORDS`: it is a problem
    when it holds a table word alone, joined to a number (``45min``) or
    after a hyphen (``three-minute``), or a glued short form on a digit
    (``1h``, ``~45m``); a number word of any size, or ``few``/``several``,
    before a table word is the same refusal, the table word alone already
    refusing it. The table's one exception is the ordinal, split by the
    determiner (co-last-docs-lint-C2-1): after ``the``, ``every`` or
    ``each`` (``the second step``, ``every second check``) it states no
    duration; after ``a`` or ``an`` only before one of its own nouns
    (``run it a second time``, ``a second pass of the tier``); ``a second``
    before any other word is still the unit (``a second at most``). What the
    grammar cannot read is DC-OPEN-1's: a duration on a line that does not
    name the command, and one written across two lines."""
    problems: list = []
    for name in sorted(texts):
        for number, line in enumerate(texts[name].splitlines(), start=1):
            if not _CHECK_COMMAND_RE.search(line):
                continue
            masked = _SECOND_ORDINAL_RE.sub("", line)
            if _TIME_WORD_RE.search(masked) or _GLUED_TIME_RE.search(masked):
                problems.append(
                    f"{name}: line {number} states a duration of the check; "
                    "its home is the design's page of the check command"
                )
    return problems


def usage_words(output: str) -> set:
    """The words of a ``usage: check.py [a | b]`` line (G-USAGE's command
    half); ``set()`` when the output holds no usage line."""
    found = _USAGE_LINE_RE.search(output)
    if found is None:
        return set()
    return {word.strip() for word in found.group(1).split(" | ")}


def exit_codes(text: str) -> set:
    """The whole backticked ``\\d+`` spans of ``## The check command``
    (G-EXIT), as ints."""
    return {int(number) for number in re.findall(r"`(\d+)`", section(text, "The check command"))}


# ---------------------------------------------------------------------------
# The secrets and the jobs


def _items(text: str, heading: str, problems=None) -> list:
    body = section(text, heading)
    if not body:
        if problems is not None:
            problems.append(f"cannot measure: the ## {heading} section is absent")
        return []
    return [match.group(1).strip() for match in _ITEM_RE.finditer(body)]


def _workflow_files(directory) -> list:
    """The sorted ``*.yml`` and ``*.yaml`` paths under ``directory``: the one
    home of the suffix rule, shared by :func:`_workflow_texts` and
    :func:`secret_problems` (WR-docs-contrib-C2-2)."""
    return [
        path
        for path in sorted(Path(directory).glob("*"))
        if path.suffix in (".yml", ".yaml")
    ]


def _workflow_texts(directory, problems) -> list:
    """``(path, text)`` pairs for every ``*.yml`` and ``*.yaml`` under
    ``directory``. The one reader of the workflow files, and it never skips
    a file in silence: a file that is not UTF-8 or cannot be read becomes one
    ``cannot measure`` problem, worded by the exception kind (5.1)."""
    items: list = []
    for path in _workflow_files(directory):
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            problems.append(f"cannot measure: {path.name}: not UTF-8: {exc}")
        except OSError as exc:
            problems.append(f"cannot measure: {path.name}: unreadable: {exc}")
        else:
            items.append((path, text))
    return items


def _secrets_read(items) -> set:
    """The secrets the ``(path, text)`` pairs of :func:`_workflow_texts` read,
    but the runner's own token. The one home of the read-exclusion
    (WR-docs-contrib-C1-3): ``secret_names`` and ``secret_problems`` share it."""
    read: set = set()
    for _path, text in items:
        read.update(name for name in _WORKFLOW_SECRET_RE.findall(text) if name != "GITHUB_TOKEN")
    return read


def secret_names(workflows_dir, problems=None) -> set:
    """The secrets the workflow files under ``workflows_dir`` read, but the
    runner's own token (G-SECRET's workflow half). A file that cannot be read
    is never skipped in silence: the reader's ``cannot measure`` lands in
    ``problems`` when one is given; ``secret_problems`` is the measuring
    entry."""
    holder = [] if problems is None else problems
    return _secrets_read(_workflow_texts(workflows_dir, holder))


def listed_secrets(text: str) -> list:
    """RELEASING.md's ``## Secrets`` items that open with a whole backticked
    ``[A-Z][A-Z0-9_]*`` span, in order."""
    listed: list = []
    for item in _items(text, "Secrets"):
        found = re.match(r"`([A-Z][A-Z0-9_]*)`", item)
        if found:
            listed.append(found.group(1))
    return listed


def job_names(text: str, problems=None) -> list:
    """RELEASING.md's ``## The procedure`` items that open with a whole
    backticked ``[a-z][a-z0-9-]*`` span, in order; an item that opens with a
    backticked command gives no id, for the span holds more than the id. With
    ``problems``, one ``cannot measure`` lands there when the section is
    absent (5.1)."""
    names: list = []
    for item in _items(text, "The procedure", problems):
        found = re.match(r"`([a-z][a-z0-9-]*)`", item)
        if found:
            names.append(found.group(1))
    return names


def secret_problems(text: str, workflows_dir, both=False) -> list:
    """R9 and U8: every secret a workflow reads is listed under ``## Secrets``
    with its ``gh secret set`` line, the value going nowhere; with ``both``,
    every listed secret is one a workflow reads, which holds once
    ``release.yml`` stands. A ``## Secrets`` that is absent, a workflow
    directory that is absent, a workflow file that is not UTF-8 and one that
    cannot be read cannot be measured (5.1); the message names the kind."""
    problems: list = []
    if not section(text, "Secrets"):
        return ["cannot measure: RELEASING.md: the ## Secrets section is absent"]
    directory = Path(workflows_dir)
    if not directory.is_dir():
        return ["cannot measure: .github/workflows: no workflow directory stands"]
    workflow_files = _workflow_files(directory)
    if not workflow_files:
        return ["cannot measure: .github/workflows: no workflow file stands"]
    unread: list = []
    items = _workflow_texts(directory, unread)
    if unread:
        return unread
    read = _secrets_read(items)
    listed = listed_secrets(text)
    for name in sorted(read - set(listed)):
        problems.append(f"RELEASING.md: the workflow secret {name} is not listed under ## Secrets")
    for name in listed:
        if f"gh secret set {name}" not in text:
            problems.append(f"RELEASING.md: the secret {name} has no `gh secret set {name}` line to run by hand")
    if both:
        for name in sorted(set(listed) - read):
            problems.append(f"RELEASING.md: the secret {name} is listed but no workflow reads it")
    return problems


# ---------------------------------------------------------------------------
# The documentation map and the ties


def map_problems(text: str, root) -> list:
    """R10: every ``docs/*.md`` under ``root`` is a line of README's map
    under ``## Documentation``. The map's pages pass while the pages are
    waived (D4); a page that lands unmapped fails here."""
    problems: list = []
    body = section(text, "Documentation")
    if not body:
        return ["cannot measure: README.md: the ## Documentation section is absent"]
    mapped = {
        path[len("docs/") :]
        for path in _MAP_LINE_RE.findall(body)
        if path.startswith("docs/") and not path.endswith("/")
    }
    docs = Path(root) / "docs"
    if not docs.is_dir():
        return problems
    for path in sorted(docs.glob("*.md")):
        if path.name not in mapped:
            problems.append(f"README.md: docs/{path.name} is not in the map under ## Documentation")
    return problems


def _fold(text: str) -> str:
    return " ".join(text.split())


def tie_problems(texts, plugin_readme, roster, description, ci_doc) -> list:
    """U5 and U6: README carries the manifest's description word for word
    (white space folded), both floors of the roster's ``[platform]``, and
    install lines that stand in the plugin's own README -- measured in both
    directions, so an extra line of README's own fails too. CONTRIBUTING
    carries the ``node --test`` line of ``ci.yml``'s job ``workflows``. An
    absent input -- no description, a floor key absent from the roster, no
    indented install line in the plugin's README, no job ``workflows`` or no
    ``node --test`` line in it -- gives one ``cannot measure`` and never a
    pass (5.1)."""
    problems: list = []
    readme = texts.get("README.md", "") if texts else ""
    contributing = texts.get("CONTRIBUTING.md", "") if texts else ""
    if not readme:
        return ["cannot measure: README.md: absent or empty"]
    if not description:
        problems.append("cannot measure: the manifest's description: absent")
    elif _fold(description) not in _fold(readme):
        problems.append("README.md: does not carry the manifest's description word for word")
    platform = (roster or {}).get("platform", {})
    floors = (
        ("Claude Code", "min_claude_code", platform.get("min_claude_code")),
        ("Python", "python_floor", platform.get("python_floor")),
    )
    for label, key, floor in floors:
        if not floor:
            problems.append(f"cannot measure: tests/lint/roster.toml [platform]: {key} absent")
        elif str(floor) not in readme:
            problems.append(f"README.md: does not name the {label} floor {floor}")
    plugin_lines = _INSTALL_LINE_RE.findall(plugin_readme or "")
    if not plugin_lines:
        problems.append("cannot measure: plugins/vsdd-factory/README.md: no indented `/plugin` install line stands")
    for line in plugin_lines:
        if line not in readme:
            problems.append(f"README.md: the install line `{line}` is missing; plugins/vsdd-factory/README.md carries it")
    for line in _INSTALL_LINE_RE.findall(readme):
        if line not in (plugin_readme or ""):
            problems.append(f"README.md: the install line `{line}` stands in no other document; plugins/vsdd-factory/README.md carries the install lines")
    if not contributing:
        problems.append("cannot measure: CONTRIBUTING.md: absent or empty")
        return problems
    job = ((ci_doc or {}).get("jobs") or {}).get("workflows") or {}
    if not job:
        problems.append("cannot measure: .github/workflows/ci.yml: the job workflows is absent")
        return problems
    node_lines: list = []
    for step in job.get("steps") or []:
        run = step.get("run") if isinstance(step, dict) else None
        if run and "node --test" in run:
            node_lines.append(next(each.strip() for each in run.splitlines() if "node --test" in each))
    if not node_lines:
        problems.append("cannot measure: .github/workflows/ci.yml's job workflows: no node --test line stands")
    for line in node_lines:
        if line not in contributing:
            problems.append(f"CONTRIBUTING.md: the workflow tier's line `{line}` is not the line ci.yml runs")
    return problems


# ---------------------------------------------------------------------------
# R4: no token-shaped value

_TOKEN_FORMAT = None


def _token_format():
    """``vsdd.rules.secrets.token_format``, the one home of the token shapes,
    imported through the plugin's ``py/`` and taken off ``sys.path`` again."""
    global _TOKEN_FORMAT
    if _TOKEN_FORMAT is None:
        import sys

        plugin_py = str(NEXT / "plugins" / "vsdd-factory" / "py")
        added = plugin_py not in sys.path
        if added:
            sys.path.insert(0, plugin_py)
        try:
            from vsdd.rules.secrets import token_format as found
        finally:
            if added:
                sys.path.remove(plugin_py)
        _TOKEN_FORMAT = found
    return _TOKEN_FORMAT


def token_problems(texts) -> list:
    """R4: no document carries a token-shaped value; a secret is named, a
    value goes into no file. Each line is measured by
    ``vsdd.rules.secrets.token_format`` itself -- its ``Bearer ...`` shape
    spans a space, so no pre-split of the text can stand in for it."""
    token_format = _token_format()
    problems: list = []
    for name in sorted(texts):
        for number, line in enumerate(texts[name].splitlines(), start=1):
            if token_format(line):
                problems.append(
                    f"{name}: holds a token-shaped value on line {number} ({line.strip()!r}); "
                    "name the secret, not its value"
                )
    return problems
