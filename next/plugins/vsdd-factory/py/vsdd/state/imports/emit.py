"""The frontmatter writer of the import (plan 3.2, R5).

``render`` produces exactly the strict YAML subset the shared reader
(:mod:`vsdd.frontmatter`) accepts: strings double-quoted with only the two
escapes the reader knows (``\\"`` and ``\\\\``), integers and booleans bare,
lists on one line while the rendered line stays within 200 characters and
one item a line past that, and empty values left bare (read as ``None``).
"""

from __future__ import annotations

from datetime import date

__all__ = ["render"]

#: Past this many characters a rendered flow list breaks onto one item a
#: line (plan 3.2: "a list past 200 characters, an item a line").
LIST_LINE_CAP = 200


def _quote(text: str) -> str:
    """Double-quote one string, escaping the two escapes the reader has."""
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _scalar(value) -> str:
    """One scalar as the reader reads it back to the same value. Strings are
    always double-quoted: bare text risks the reader's YAML 1.1, number
    spelling and comment rules (``_standing``, ``2026-11-29``, ``no``). A
    date rides bare, the reader's one date form."""
    if value is None:
        return ""
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, int):
        return str(value)
    if isinstance(value, str):
        # Refused is any string the reader's own splitter -- str.splitlines,
        # the split of vsdd.frontmatter._split_index -- breaks into more than
        # one line. That splitter cuts at ten boundaries, not only at the
        # line feed and the carriage return (U+000B, U+000C, U+001C, U+001D,
        # U+001E, U+0085, U+2028 and U+2029 are the others), and a break
        # inside the quoted value ends the quote. The sentinel "x" pair
        # keeps a boundary at either end visible ("a\n".splitlines() is
        # one line; ("xa\nx").splitlines() is not).
        if len(("x" + value + "x").splitlines()) != 1:
            raise ValueError(f"emit cannot render a string value holding a line break: {value!r}")
        return _quote(value)
    raise ValueError(f"emit cannot render a {type(value).__name__} value: {value!r}")


def _list(items: list, key: str) -> str:
    """A flow list while the whole line stays within the cap, else a block
    list, one item a line, under the bare key (the reader's two list forms)."""
    rendered = [_scalar(item) for item in items]
    flow = "[" + ", ".join(rendered) + "]"
    if len(f"{key}: {flow}") <= LIST_LINE_CAP:
        return flow
    return "\n" + "\n".join(f"- {item}" for item in rendered)


def _check_key(key: str) -> None:
    if not key or not all(part.isalnum() or part in "_.-" for part in key):
        raise ValueError(f"emit cannot render the key {key!r}")


def render(frontmatter: dict, order) -> str:
    """The whole fenced block for ``frontmatter``, keys in ``order`` first.

    Keys of the mapping missing from ``order`` come after it, sorted, so a
    caller may pass the registry's key order and still have every key
    written. Round-trips through :func:`vsdd.frontmatter.split` (R5). A
    string that holds a line break of ``str.splitlines`` -- the reader's
    own splitter, which cuts at ten boundaries, not only at the line feed
    and the carriage return -- is refused with ``ValueError``: the reader
    would see the line break past the quote. A value of no other kind
    rendered here is refused as well.
    """
    lines: list[str] = ["---"]
    keys = [key for key in dict.fromkeys(order) if key in frontmatter]
    keys += sorted(set(frontmatter) - set(keys))
    for key in keys:
        _check_key(key)
        value = frontmatter[key]
        if isinstance(value, list):
            lines.append(f"{key}: {_list(value, key)}")
        else:
            lines.append(f"{key}: {_scalar(value)}")
    lines.append("---")
    return "\n".join(lines) + "\n"
