"""The tool's own Markdown reader (D3): a closed grammar; raw HTML never
reaches the page.

The text is UTF-8 (the caller decoded it); CRLF becomes LF, a tab four
spaces, any other control character U+FFFD. The blocks are (B1) fenced code,
(B2) headings, (B3) rules, (B4) quotes, (B5) lists, (B6) tables and (B7)
paragraphs; the inline spans are (I1) code, (I2) strong, emphasis and strike,
(I3) links, (I4) images and (I5) backslash escapes.

**The open list** (plan 5.4, item 1): every form below renders as escaped
literal text, by design, until a grammar change says otherwise — and the
`export-pdf` skill (K3b) names the same forms as unsupported. The same list is
recorded with the findings (WR-export-16). Measured, each:

- HTML tags: ``<b>bold</b>``;
- underscore emphasis: ``a _b_ c`` — ``_`` never emphasizes;
- setext headings: ``Heading`` underlined with ``===`` or ``---``;
- closing heading hashes: ``# Title #`` — the ``#`` stays in the text;
- reference links: ``[text][1]`` and their definitions ``[1]: http://``;
- footnotes: ``text[^1]`` and ``[^1]: note``;
- autolinks: ``<https://example.test/>`` and bare ``www.example.test``;
- indented code: a line of four or more spaces outside a list;
- entity references: ``&copy;`` — the ampersand is escaped, the entity literal;
- a link or image title: ``![a](img.png "title")`` — the title is not parsed;
- triple emphasis: ``***bold italic***`` — a ``**`` run closes on the first;
- a starred pair with a ``*`` inside: ``a *b * c*`` stays literal;
- a thematic break spelled like a list: ``* * *`` — flanking denies it;
- list markers indented one to three spaces: an indented list is a paragraph;
- lazy continuation: ``> quoted`` / ``continued`` ends the quote, and
  ``- item`` / ``continued lazily`` ends the list — a follower must carry the
  content column's indentation;
- a deeper list spelled wider than its parent's content column
  (``10. ten`` / ``  - sub``) is the parent's text, not a nested item.

A ``*`` pair emphasizes only when the inner sides of both are non-space
(``2 * 3 * 4`` is literal).

Only the tags ``h1``-``h6 p br hr pre code blockquote ul ol li table thead
tbody tr th td strong em del a img`` are written, with only
``class="language-<word>"`` on ``code``, ``align`` on ``th`` and ``td``,
``start`` on ``ol``, ``href`` on ``a``, ``src`` and ``alt`` on ``img``. A
link target begins ``http://``, ``https://``, ``mailto:`` or ``#``; an image
source has no scheme or is a ``data:image/`` PNG, JPEG, GIF or SVG payload.
Front matter is cut by :func:`vsdd.frontmatter.split`; when that raises, the
whole text is rendered and a warning says so.
"""

from __future__ import annotations

import bisect
import re

from ..frontmatter import FrontmatterError, split as split_frontmatter

__all__ = ["to_html"]

_LANGUAGE_CHARS = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_+.-")
_ORDERED_MARKER = "0123456789"
_RECURSION_LIMIT = 32

# A B6 separator cell: colons at the ends, at least one dash between them.
_ALIGN_CELL = re.compile(r":?-+:?")

# U+FFFD REPLACEMENT CHARACTER: what a control character becomes.
_REPLACEMENT = "�"


def _normalize(text: str) -> str:
    """CRLF to LF, a tab to four spaces, any other control character U+FFFD."""
    out: list[str] = []
    length = len(text)
    index = 0
    while index < length:
        char = text[index]
        if char == "\r":
            if index + 1 < length and text[index + 1] == "\n":
                out.append("\n")
                index += 2
            else:
                out.append(_REPLACEMENT)
                index += 1
            continue
        if char == "\n":
            out.append("\n")
            index += 1
            continue
        if char == "\t":
            out.append("    ")
            index += 1
            continue
        code = ord(char)
        if code < 0x20 or code == 0x7F or 0x80 <= code <= 0x9F:
            out.append(_REPLACEMENT)
        else:
            out.append(char)
        index += 1
    return "".join(out)


def esc(text: str, *, quote: bool = False) -> str:
    """Escape the text for an HTML text node (or, with ``quote``, an attribute)."""
    out = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    if quote:
        out = out.replace('"', "&quot;")
    return out


def to_html(text: str) -> tuple[str, list[str]]:
    """Render Markdown ``text`` to ``(body, warnings)`` (D3).

    The body is an HTML fragment holding only the tags and attributes of the
    grammar; every other character of the input survives as literal text.
    Raises ``TypeError`` on anything that is not a ``str``.
    """
    if not isinstance(text, str):
        raise TypeError(f"to_html needs a str, got {type(text).__name__}")
    warnings: list[str] = []
    body = text
    try:
        _front, body = split_frontmatter(text)
    except FrontmatterError as exc:
        warnings.append(
            f"the front matter is outside the subset ({exc}); the whole file is rendered as text"
        )
    html = _blocks(_lines(_normalize(body)), warnings, depth=0)
    return html, warnings


def _lines(text: str) -> list[str]:
    return text.split("\n")


# ------------------------------------------------------------------ blocks ---


def _is_fence(line: str) -> tuple[bool, str, int]:
    """A B1 opening line: (is one, marker character, marker length)."""
    if not line or line[0] not in "`~":
        return False, "", 0
    char = line[0]
    run = 0
    while run < len(line) and line[run] == char:
        run += 1
    if run < 3:
        return False, "", 0
    rest = line[run:].strip()
    if rest and (set(rest) - _LANGUAGE_CHARS):
        return False, "", 0
    return True, char, run


def _fence_close(line: str, char: str, count: int) -> bool:
    return bool(line) and set(line) == {char} and len(line) >= count


def _is_heading(line: str) -> int:
    """The level of a B2 heading line, else 0."""
    run = 0
    while run < len(line) and line[run] == "#":
        run += 1
    if 1 <= run <= 6 and run < len(line) and line[run] == " ":
        return run
    return 0


def _is_rule(line: str) -> bool:
    """A B3 rule: three or more of one character only — ``-``, ``*`` or ``_``."""
    if len(line) < 3 or line[0] not in "-*_":
        return False
    return set(line) == {line[0]}


def _is_table_separator(line: str) -> bool:
    if "|" not in line:
        return False
    cells = _split_row(line)
    return bool(cells) and all(cell.strip(" ") and _is_align_cell(cell.strip()) for cell in cells)


def _is_align_cell(cell: str) -> bool:
    """One separator cell: a ``:``, dashes, and at most a ``:`` at each end.

    A lone ``:`` is not a cell: a separator holds at least one dash.
    """
    return _ALIGN_CELL.fullmatch(cell) is not None


def _split_row(line: str) -> list[str]:
    cells = line.split("|")
    if cells and cells[0].strip() == "":
        cells = cells[1:]
    if cells and cells[-1].strip() == "":
        cells = cells[:-1]
    return [cell.strip() for cell in cells]


def _is_list_item(line: str) -> tuple[bool, bool, int, str, int]:
    """A B5 item: (is one, ordered, number, content, marker width)."""
    for bullet in ("- ", "* ", "+ "):
        if line.startswith(bullet):
            return True, False, 0, line[2:], 2
    index = 0
    while index < len(line) and line[index] in _ORDERED_MARKER:
        index += 1
    if 0 < index < 8 and line[index : index + 2] == ". ":
        return True, True, int(line[:index]), line[index + 2 :], index + 2
    return False, False, 0, line, 0


def _blank(line: str) -> bool:
    return line.strip() == ""


def _indented_past(line: str, width: int) -> bool:
    return len(line) - len(line.lstrip(" ")) > width


def _blocks(lines: list[str], warnings: list[str], *, depth: int) -> str:
    out: list[str] = []
    index = 0
    count = len(lines)
    while index < count:
        line = lines[index]
        if _blank(line):
            index += 1
            continue
        fenced, char, width = _is_fence(line)
        if fenced:
            index, html = _consume_fence(lines, index, char, width)
            out.append(html)
            continue
        level = _is_heading(line)
        if level:
            out.append(f"<h{level}>{_inline(line[level + 1 :], warnings, depth)}</h{level}>")
            index += 1
            continue
        if _is_rule(line):
            out.append("<hr>")
            index += 1
            continue
        if line.startswith(">"):
            index, html = _consume_quote(lines, index, warnings, depth)
            out.append(html)
            continue
        is_item, *_ = _is_list_item(line)
        if is_item:
            index, html = _consume_list(lines, index, warnings, depth)
            out.append(html)
            continue
        if "|" in line and index + 1 < count and _is_table_separator(lines[index + 1]):
            index, html = _consume_table(lines, index, warnings, depth)
            out.append(html)
            continue
        index, html = _consume_paragraph(lines, index, warnings, depth)
        out.append(html)
    return "\n".join(out)


def _consume_fence(lines: list[str], start: int, char: str, width: int) -> tuple[int, str]:
    index = start + 1
    body: list[str] = []
    language = lines[start][width:].strip()
    while index < len(lines):
        if _fence_close(lines[index], char, width):
            index += 1
            break
        body.append(esc(lines[index]))
        index += 1
    class_attribute = f' class="language-{esc(language)}"' if language else ""
    return index, f"<pre><code{class_attribute}>\n" + "\n".join(body) + "\n</code></pre>"


def _consume_quote(
    lines: list[str], start: int, warnings: list[str], depth: int
) -> tuple[int, str]:
    index = start
    rest: list[str] = []
    while index < len(lines) and lines[index].startswith(">"):
        remainder = lines[index][1:]
        if remainder.startswith(" "):
            remainder = remainder[1:]
        rest.append(remainder)
        index += 1
    inner = _blocks(rest, warnings, depth=depth + 1) if depth < _RECURSION_LIMIT else esc(
        " ".join(piece for piece in rest if piece.strip())
    )
    return index, f"<blockquote>\n{inner}\n</blockquote>"


def _consume_list(
    lines: list[str], start: int, warnings: list[str], depth: int
) -> tuple[int, str]:
    index = start
    items: list[tuple[bool, int, list[str]]] = []
    width = 2
    while index < len(lines):
        line = lines[index]
        if _blank(line):
            index += 1
            continue
        is_item, ordered, number, content, marker_width = _is_list_item(line)
        if not is_item:
            break
        width = marker_width
        # An item's content is its first line's text followed by its
        # followers, each stripped of exactly the marker width, read by one
        # call: B7 joins the item's lines into one paragraph, so a wrap stays
        # where its author wrapped it.
        body: list[str] = [content]
        index += 1
        while index < len(lines):
            follower = lines[index]
            if _blank(follower):
                body.append("")
                index += 1
                continue
            # A follower belongs to the item from the content column on: at
            # least as far in as the marker is wide. Exactly the marker's
            # width is stripped; any further indentation stays, so a deeper
            # level and a fence inside the item keep their shape.
            if len(follower) - len(follower.lstrip(" ")) >= width:
                body.append(follower[width:])
                index += 1
                continue
            break
        # Trailing blanks belong to no item.
        while body and _blank(body[-1]):
            body.pop()
        items.append((ordered, number, body))
    ordered = bool(items) and items[0][0]
    rendered = []
    if ordered:
        first = items[0][1]
        start_attribute = f' start="{first}"' if first != 1 else ""
        rendered.append(f"<ol{start_attribute}>")
    else:
        rendered.append("<ul>")
    for _ordered, _number, body in items:
        # A tight item — no blank line among its lines — is written without
        # the <p> around its single paragraph, as CommonMark does.
        loose = any(_blank(piece) for piece in body)
        if depth < _RECURSION_LIMIT:
            inner_blocks = _blocks(body, warnings, depth=depth + 1)
        else:
            inner_blocks = esc("\n".join(piece for piece in body if piece.strip()))
        if not loose:
            inner_blocks = _unwrap_paragraph(inner_blocks)
        rendered.append(f"<li>{inner_blocks}</li>")
    rendered.append("</ol>" if ordered else "</ul>")
    return index, "\n".join(rendered)


def _unwrap_paragraph(block: str) -> str:
    """A tight item's leading paragraph, written without its ``<p>``: what
    ``_blocks`` read as one paragraph is the item's own text. The closing tag
    is found literally — everything the grammar escapes carries no raw
    ``</p>`` — and a block that holds more after the paragraph (a fence, a
    deeper list) keeps it."""
    if block.startswith("<p>"):
        end = block.find("</p>")
        if end != -1:
            inner = block[3:end]
            rest = block[end + 4 :]
            if rest.startswith("\n"):
                rest = rest[1:]
            return f"{inner}\n{rest}" if rest else inner
    return block


def _consume_table(
    lines: list[str], start: int, warnings: list[str], depth: int
) -> tuple[int, str]:
    header = _split_row(lines[start])
    alignments = [_alignment(cell) for cell in _split_row(lines[start + 1])]
    columns = len(header)
    index = start + 2
    rows: list[list[str]] = []
    while index < len(lines) and "|" in lines[index]:
        row = _split_row(lines[index])
        row = row[:columns] + [""] * (columns - len(row))
        rows.append(row)
        index += 1

    def cells(row: list[str], tag: str) -> str:
        pieces = []
        for position, cell in enumerate(row):
            attribute = ""
            if position < len(alignments) and alignments[position]:
                attribute = f' align="{alignments[position]}"'
            pieces.append(f"<{tag}{attribute}>{_inline(cell, warnings, depth)}</{tag}>")
        return "".join(pieces)

    out = ["<table>", "<thead>", f"<tr>{cells(header, 'th')}</tr>", "</thead>", "<tbody>"]
    for row in rows:
        out.append(f"<tr>{cells(row, 'td')}</tr>")
    out.extend(["</tbody>", "</table>"])
    return index, "\n".join(out)


def _alignment(cell: str) -> str:
    text = cell.strip()
    left = text.startswith(":")
    right = text.endswith(":")
    if left and right:
        return "center"
    if right:
        return "right"
    if left:
        return "left"
    return ""


def _consume_paragraph(
    lines: list[str], start: int, warnings: list[str], depth: int
) -> tuple[int, str]:
    index = start
    pieces: list[str] = []
    while index < len(lines):
        line = lines[index]
        if _blank(line):
            break
        if index > start and _starts_block(line, lines, index):
            break
        text = line
        hard = False
        if text.endswith("\\"):
            text = text[:-1]
            hard = True
        elif text.endswith("  "):
            text = text.rstrip(" ")
            hard = True
        pieces.append(_inline(text, warnings, depth))
        if hard:
            pieces.append("<br>")
        index += 1
    body = "\n".join(piece if piece == "<br>" else piece for piece in pieces)
    return index, f"<p>{body}</p>"


def _starts_block(line: str, lines: list[str], index: int) -> bool:
    """Whether ``lines[index]`` opens a block anew (the paragraph ends)."""
    if _is_fence(line)[0] or _is_heading(line) or _is_rule(line) or line.startswith(">"):
        return True
    is_item, *_ = _is_list_item(line)
    if is_item:
        return True
    if "|" in line and index + 1 < len(lines) and _is_table_separator(lines[index + 1]):
        return True
    return False


# ------------------------------------------------------------------ inline ---


_SCHEMES = ("http://", "https://", "mailto:")
_DATA_IMAGE = "data:image/"

# ASCII punctuation, for a backslash escape (I5).
_PUNCTUATION = set("!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~")


def _paired(text: str, open_char: str, close_char: str) -> dict[int, int]:
    """Every ``open_char`` mapped to the offset of the ``close_char`` that
    balances it, in one pass over ``text`` — so a line of thousands of
    unmatched openers costs one scan, not one scan apiece."""
    mapping: dict[int, int] = {}
    stack: list[int] = []
    for position, char in enumerate(text):
        if char == open_char:
            stack.append(position)
        elif char == close_char and stack:
            mapping[stack.pop()] = position
    return mapping


_RUN_MARK = re.compile(r"`+")


def _backtick_runs(text: str) -> dict[int, list[int]]:
    """Every maximal run of backticks indexed by its width — width to the
    sorted starts — so each code-span opener finds its closer with one
    bisect, never a walk of the line's remainder (as ``_paired`` does for
    brackets)."""
    runs: dict[int, list[int]] = {}
    for match in _RUN_MARK.finditer(text):
        runs.setdefault(len(match.group()), []).append(match.start())
    return runs


def _closing_run(runs: dict[int, list[int]], start: int, width: int) -> int:
    """The offset of a run of exactly ``width`` backticks at or after
    ``start``, else ``-1``. A longer or shorter run closes nothing: a double
    run does not match inside a triple."""
    candidates = runs.get(width)
    if not candidates:
        return -1
    position = bisect.bisect_left(candidates, start)
    if position < len(candidates):
        return candidates[position]
    return -1


def _inline(text: str, warnings: list[str], depth: int) -> str:
    if depth > _RECURSION_LIMIT:
        return esc(text)
    brackets = _paired(text, "[", "]")
    parens = _paired(text, "(", ")")
    runs: dict[int, list[int]] | None = None  # the line's backtick runs, once
    out: list[str] = []
    index = 0
    length = len(text)
    while index < length:
        char = text[index]
        if char == "\\":
            if index + 1 < length and text[index + 1] in _PUNCTUATION:
                out.append(esc(text[index + 1]))
                index += 2
            else:
                out.append("\\")
                index += 1
            continue
        if char == "`":
            run = 0
            while index + run < length and text[index + run] == "`":
                run += 1
            if runs is None:
                runs = _backtick_runs(text)
            close = _closing_run(runs, index + run, run)
            if close != -1 and "\n" not in text[index + run : close]:
                inner = text[index + run : close]
                out.append(f"<code>{esc(inner)}</code>")
                index = close + run
                continue
            out.append("`" * run)
            index += run
            continue
        if char == "~" and text[index : index + 2] == "~~":
            close = text.find("~~", index + 2)
            if close != -1:
                inner = _inline(text[index + 2 : close], warnings, depth + 1)
                out.append(f"<del>{inner}</del>")
                index = close + 2
                continue
            out.append("~~")
            index += 2
            continue
        if char == "*" and text[index : index + 2] == "**":
            close = text.find("**", index + 2)
            if close != -1:
                inner = _inline(text[index + 2 : close], warnings, depth + 1)
                out.append(f"<strong>{inner}</strong>")
                index = close + 2
                continue
            out.append("**")
            index += 2
            continue
        if char == "*":
            close = text.find("*", index + 1)
            # Flanking: both inner sides non-space, so arithmetic (“2 * 3”)
            # stays literal.
            if (
                close != -1
                and close > index + 1
                and not text[index + 1].isspace()
                and not text[close - 1].isspace()
            ):
                inner = _inline(text[index + 1 : close], warnings, depth + 1)
                out.append(f"<em>{inner}</em>")
                index = close + 1
                continue
            out.append("*")
            index += 1
            continue
        if char == "!" and text[index + 1 : index + 2] == "[":
            consumed = _markup(text, index + 1, brackets, parens, warnings, depth, image=True)
            if consumed is not None:
                markup, next_index = consumed
                out.append(markup)
                index = next_index
                continue
        if char == "[":
            consumed = _markup(text, index, brackets, parens, warnings, depth, image=False)
            if consumed is not None:
                markup, next_index = consumed
                out.append(markup)
                index = next_index
                continue
        out.append(esc(char))
        index += 1
    return "".join(out)


def _markup(
    text: str,
    index: int,
    brackets: dict[int, int],
    parens: dict[int, int],
    warnings: list[str],
    depth: int,
    *,
    image: bool,
) -> tuple[str, int] | None:
    """``[text](target)`` from ``index`` at the ``[``, or ``None`` to fall
    back. The closers come from the line's one-pass pairing, so no scan is
    repeated and no cap is needed."""
    close_bracket = brackets.get(index, -1)
    if close_bracket == -1 or text[close_bracket + 1 : close_bracket + 2] != "(":
        return None
    close_paren = parens.get(close_bracket + 1, -1)
    if close_paren == -1:
        return None
    label = text[index + 1 : close_bracket]
    target = text[close_bracket + 2 : close_paren]
    next_index = close_paren + 1
    if image:
        return _image(label, target, warnings, depth), next_index
    if target.startswith(_SCHEMES) or target.startswith("#"):
        inner = _inline(label, warnings, depth + 1)
        return f'<a href="{esc(target, quote=True)}">{inner}</a>', next_index
    # Not a link target: the text and the target in parentheses (D3, I3).
    inner = _inline(label, warnings, depth + 1)
    return f"{inner} ({esc(target)})", next_index


def _image(alt: str, src: str, warnings: list[str], depth: int) -> str:
    del depth
    embeddable = (":" not in src) or _is_data_image(src)
    if not embeddable:
        warnings.append(f"the image {src!r} is not embeddable; its alt text is shown")
        return esc(alt)
    return f'<img src="{esc(src, quote=True)}" alt="{esc(alt, quote=True)}">'


def _is_data_image(src: str) -> bool:
    if not src.startswith(_DATA_IMAGE):
        return False
    rest = src[len(_DATA_IMAGE):]
    for kind in ("png", "jpeg", "gif", "svg+xml"):
        if rest.startswith(f"{kind};base64,"):
            return True
    return False
