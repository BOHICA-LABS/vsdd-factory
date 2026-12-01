"""The readers of the pre-1.0 file formats (plan 5.4: text this unit reads
but does not control).

Two surfaces, both closed grammars; anything outside them is ``unread``,
never a value read differently from how it looks:

- the old frontmatter: a first ``---`` and a later ``---``; between them
  ``<key>:`` then a bare scalar up to a `` #``, a quoted scalar, a one-line
  ``[a, b]``, or nothing followed by ``- <item>`` lines;
- the technical-debt register: under ``## Debt Items`` one pipe table whose
  header's first cell is ``ID``, a row open when its ``TD-<n>`` is in no
  table under ``## Resolution History``.

Level-1 and level-2 ATX headings outside a fenced block are read for the
body rewrites and the title fallback (plan D5).
"""

from __future__ import annotations

import re

__all__ = ["Unread", "debt_items", "headings", "heading_walk", "read"]

_BOM = "﻿"
_KEY_RE = re.compile(r"[A-Za-z0-9_.-]+")
_DEBT_TABLE_ID = re.compile(r"TD-(\d+)")
_FENCE_RE = re.compile(r" {0,3}(`{3,}|~{3,})")     # a fence opens and closes at <= 3 spaces
_HEADING_RE = re.compile(r" {0,3}(#{1,2})\s+(.*)$")  # four spaces are indented code, not a heading


class Unread(Exception):
    """An old file is outside one of the closed grammars.

    ``code`` is one of the plan 5.1 reasons: ``unreadable`` (not text this
    reader can even frame), ``unread`` (a key outside the grammar, ``detail``
    carries ``<key>``) or ``register_unread`` (the register in another
    shape).
    """

    def __init__(self, code: str, detail: str = ""):
        super().__init__(f"{code}: {detail}" if detail else code)
        self.code = code
        self.detail = detail


def _cut_comment(raw: str) -> str:
    """The value with its comment off: a ``#`` at the start of the value, or
    after any whitespace, tab included, opens one -- 5.4's ``a bare scalar
    up to `` #``. Called on the text after the colon or the dash
    (:func:`read`), and by the one scalar and item grammars on what they are
    given, so a value that is only a comment reads empty
    (widen-importer-r3-C1-2)."""
    match = re.search(r"(^|\s)#", raw)
    if match:
        return raw[: match.start()]
    return raw


def _scalar(raw: str) -> str | list[str]:
    """One old value: bare up to a comment, quoted, or a one-line ``[a, b]``.

    ``null`` and ``~`` read as absent (the old templates write
    ``replacement: null``, ``supersedes: null``); a quoted scalar is
    recognised before the comment cut, so a ``#`` inside quotes is text and
    a comment may follow the closing quote; the one comment cut
    (:func:`_cut_comment`) opens a comment at a ``#`` that starts the value
    or follows whitespace; a one-line list is split at the commas outside
    quotes, each piece read by the one item grammar (:func:`_item`), a
    piece that is only a comment reading as no piece.
    """
    raw = raw.strip()
    if raw[:1] in ("'", '"'):
        quote = raw[0]
        end = raw.find(quote, 1)
        if end < 0:
            raise Unread("unread", "open quote")
        rest = raw[end + 1 :].strip()
        if rest and not rest.startswith("#"):
            raise Unread("unread", "text after the closing quote")
        return raw[1:end]
    raw = _cut_comment(raw).strip()
    if raw in ("null", "~"):
        return ""  # the old templates' absent value (WR-importer-2)
    if not raw:
        return ""
    if raw[0] == "[":
        if not raw.endswith("]"):
            raise Unread("unread", "open bracket")
        inner = raw[1:-1].strip()
        if not inner:
            return []
        # a piece that is only a comment reads as no piece, as an empty
        # piece already does (widen-importer-r3-C1-2)
        return [
            _item(piece)
            for piece in _split_inner(inner)
            if _cut_comment(piece).strip()
        ]
    if raw[0] in "|>%@`!&*{":
        raise Unread("unread", f"value starts with {raw[0]!r}")
    return raw


def _split_inner(inner: str) -> list[str]:
    """The pieces of a one-line list, split at the commas outside quotes
    (WR-importer-2: a quoted item's comma is text, not a separator)."""
    pieces: list[str] = []
    current: list[str] = []
    quote = ""
    for char in inner:
        if quote:
            if char == quote:
                quote = ""
            current.append(char)
        elif char in ("'", '"'):
            quote = char
            current.append(char)
        elif char == ",":
            pieces.append("".join(current))
            current = []
        else:
            current.append(char)
    pieces.append("".join(current))
    return [piece for piece in (each.strip() for each in pieces) if piece]


def _item(raw: str) -> str:
    """One list item, of either list form (WR-importer-2): the one scalar
    grammar a key's value follows. A quoted scalar is recognised before the
    comment cut, so a ``#`` inside quotes is text and a comment may follow
    the closing quote; on a bare item the one comment cut
    (:func:`_cut_comment`) opens a comment at a ``#`` that starts the item
    or follows whitespace, tab included, as :func:`_scalar` cuts a key's
    value; an item that is only a comment, like a bare ``-``, is unread
    (widen-importer-r3-C1-2). Anything else -- a one-line list, a mapping, a
    block scalar -- is ``unread``, never a value read as text."""
    raw = raw.strip()
    if raw[:1] in ("'", '"'):
        quote = raw[0]
        end = raw.find(quote, 1)
        if end < 0:
            raise Unread("unread", "open quote")
        rest = raw[end + 1 :].strip()
        if rest and not rest.startswith("#"):
            raise Unread("unread", "text after the closing quote")
        inner = raw[1:end]
        if "\\" in inner or quote in inner:
            raise Unread("unread", "a quoted item with escapes")
        return inner
    raw = _cut_comment(raw).strip()
    if not raw:
        raise Unread("unread", "an empty list item")
    if raw[:1] in "[{|>-%@`!&*":
        raise Unread("unread", f"a list item of another form: {raw[:12]!r}")
    if ": " in raw:
        raise Unread("unread", "a mapping item")
    return raw


def read(text: str) -> tuple[dict, str]:
    """The old frontmatter and the body behind its closing fence.

    Raises :class:`Unread` with ``unreadable`` when the fences are missing
    or a byte order mark leads, ``unread`` when a key line is outside the
    grammar. An empty value takes a block list of ``- item`` lines as its
    value; anything else nested under it (a mapping, a block scalar) is
    ``unread``.
    """
    if text.startswith(_BOM):
        raise Unread("unreadable", "byte order mark")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise Unread("unreadable", "no opening fence")
    close = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if close is None:
        raise Unread("unreadable", "no closing fence")
    meta: dict = {}
    index = 1
    while index < close:
        line = lines[index]
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            index += 1
            continue
        if line[:1] in (" ", "\t"):
            # A key line sits at column 0 (a tab in the indentation included);
            # an indented line here was meant as a child of the key above it
            # (WR-importer-8), whatever a blank or comment line put between.
            raise Unread("unread", "an indented key line")
        key, sep, rest = stripped.partition(":")
        key = key.strip()
        if not sep or not _KEY_RE.fullmatch(key):
            raise Unread("unread", f"the line {stripped!r} is not 'key: value'")
        if key in meta:
            raise Unread("unread", f"duplicate key {key!r}")
        if _cut_comment(rest).strip():
            meta[key] = _scalar(rest)
            index += 1
            continue
        # An empty value -- a comment is no value (widen-importer-r3-C1-2):
        # a block list of `- item` lines, or nothing.
        items: list[str] = []
        walk = index + 1
        while walk < close:
            follower = lines[walk]
            walked = follower.strip()
            if not walked or walked.startswith("#"):
                walk += 1
                continue
            if not (walked == "-" or walked.startswith("- ")):
                break
            if walked == "-":
                raise Unread("unread", "an empty list item")
            if follower[: follower.find("-")].find("\t") >= 0:
                raise Unread("unread", "tab in indentation")
            items.append(_item(walked[1:]))  # the one item grammar (WR-importer-2)
            walk += 1
        if items:
            meta[key] = items
        else:
            nxt = lines[index + 1].strip() if index + 1 < close else ""
            if nxt and not nxt.startswith("#") and ":" in nxt and not nxt.startswith("-"):
                raise Unread("unread", f"a nested mapping under {key!r}")
            meta[key] = ""
        index = walk if items else index + 1
    after = lines[close + 1 :]
    body = "\n".join(after)
    if after and text.endswith("\n"):
        body += "\n"
    return meta, body


def heading_walk(body: str):
    """Yield ``(index, level, text)`` for every level-1 or level-2 ATX
    heading outside a fenced block, ``index`` numbering the lines of
    ``body`` (WR-importer-9: the one fence-aware walk; the body rewrite in
    :mod:`.plan` reads the body through it, so a heading inside a fence is
    neither a drop, a rename nor a section boundary). A heading is taken
    only at up to three leading spaces -- an indented line is code, fence
    or not -- and a fence is closed by the same character at least as long
    with nothing after it, so a four-backtick fence holds an inner
    three-backtick line."""
    fence_char = ""
    fence_len = 0
    for index, line in enumerate(body.splitlines()):
        if fence_char:
            closing = _FENCE_RE.match(line)
            if (closing is not None and closing.group(1)[0] == fence_char
                    and len(closing.group(1)) >= fence_len):
                fence_char = ""
            continue
        opening = _FENCE_RE.match(line)
        if opening:
            fence_char = opening.group(1)[0]
            fence_len = len(opening.group(1))
            continue
        match = _HEADING_RE.match(line)
        if match:
            yield index, len(match.group(1)), match.group(2).strip()


def headings(body: str) -> list[tuple[int, str]]:
    """The level-1 and level-2 ATX headings outside a fenced block."""
    return [(level, text) for _index, level, text in heading_walk(body)]


def _pipe_table(lines: list[str], start: int) -> tuple[list[list[str]], int] | None:
    """The pipe table beginning at ``lines[start]``, or ``None`` when those
    lines open no table. Returns (rows, next index past the table)."""
    rows: list[list[str]] = []
    index = start
    while index < len(lines) and lines[index].strip().startswith("|"):
        cells = [cell.strip() for cell in lines[index].strip().strip("|").split("|")]
        if rows and all(set(cell) <= set("-: ") and cell for cell in cells):
            index += 1
            continue
        rows.append(cells)
        index += 1
    if len(rows) < 2:
        return None
    return rows, index


def _section_body(body: str, title: str) -> list[str] | None:
    """The lines of the level-2 section ``title``, or ``None`` when the
    section is absent. The comparison ignores a leading number."""
    lines = body.splitlines()
    start = None
    for index, line in enumerate(lines):
        if line.strip().startswith("## "):
            text = re.sub(r"^\d+[.\s]*", "", line.strip()[3:]).strip()
            if text == title:
                start = index + 1
                break
    if start is None:
        return None
    end = len(lines)
    for index in range(start, len(lines)):
        if lines[index].strip().startswith("## "):
            end = index
            break
    return lines[start:end]


def debt_items(body: str) -> list[dict]:
    """The open rows of the technical-debt register, as dicts with ``id``,
    ``title``, ``severity`` and ``source``.

    Raises :class:`Unread` with ``register_unread`` when the register is in
    another shape: no ``## Debt Items`` section, no single pipe table under
    it, a header whose first cell is not ``ID``, or a row whose ID is not a
    ``TD-<n>``. Resolved rows (their ID named in a table under
    ``## Resolution History``) come back as ``None`` entries, so a caller
    can tell an empty register from a fully resolved one.
    """
    section = _section_body(body, "Debt Items")
    if section is None:
        raise Unread("register_unread", "no '## Debt Items' section")
    lines = [line for line in section if line.strip()]
    first = next((i for i, line in enumerate(lines) if line.strip().startswith("|")), None)
    if first is None:
        raise Unread("register_unread", "no pipe table under '## Debt Items'")
    table = _pipe_table(lines, first)
    if table is None:
        raise Unread("register_unread", "no pipe table under '## Debt Items'")
    rows, _past = table
    header = rows[0]
    if not header or header[0] != "ID":
        raise Unread("register_unread", "the register's first column is not ID")
    resolved = _resolved_ids(body)
    out: list[dict | None] = []
    for row in rows[1:]:
        if not row or not row[0]:
            raise Unread("register_unread", "a row with no ID")
        match = _DEBT_TABLE_ID.fullmatch(row[0])
        if match is None:
            raise Unread("register_unread", f"the ID {row[0]!r} is not a TD-<n>")
        if row[0] in resolved:
            out.append(None)
            continue
        cells = {name.lower(): cell for name, cell in zip(header, row)}
        title = cells.get("title") or cells.get("description") or row[0]
        out.append(
            {
                "id": row[0].lower(),
                "title": title,
                "severity": cells.get("severity", ""),
                "source": cells.get("source", ""),
            }
        )
    return out


def _resolved_ids(body: str) -> set[str]:
    """Every ``TD-<n>`` named in a pipe table under ``## Resolution History``."""
    section = _section_body(body, "Resolution History")
    if not section:
        return set()
    ids: set[str] = set()
    index = 0
    while index < len(section):
        table = _pipe_table(section, index) if section[index].strip().startswith("|") else None
        if table is None:
            index += 1
            continue
        rows, index = table
        for row in rows[1:]:
            if row:
                ids.update(re.findall(r"TD-\d+", " ".join(row)))
    return ids
