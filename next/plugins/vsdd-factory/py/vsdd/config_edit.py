"""One scalar key of ``factory.toml``, edited in its text (plan 3.3, 5.4).

Pure functions over the file's text: :func:`set_key_text` replaces one
statement, or appends the key, and refuses anything it cannot place without a
guess — a person edits such a file in an editor. Every edit is measured: the
result must parse, and parse to the old configuration with exactly the one
key changed. :func:`toml_value` renders one value as a TOML literal.

Standard library only (``tomllib`` is 3.11+, the floor). Facts F1 to F5 of
the plan are assumed here: a statement is the shortest run of lines that
parses, a header parses by itself, CRLF parses, and ``json.dumps`` with
``ensure_ascii=False`` is a TOML basic string for everything a person sets
but for U+007F, which TOML may not carry raw.
"""

from __future__ import annotations

import copy
import json as _json
import re
import tomllib

__all__ = ["EditRefused", "set_key_text", "toml_value"]


class EditRefused(ValueError):
    """The text cannot be edited in place; ``code`` says why.

    ``not_toml``: the file does not parse as TOML. ``bad_value``: the value
    is not one the editor can write as one TOML value. ``not_placed``: the
    grammar of plan 5.4 cannot place the key without risking a loss — a
    person edits the file in an editor instead."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


_BARE_KEY_RE = re.compile(r"[A-Za-z0-9_-]+\Z")


_INT_MIN = -(2**63)  # TOML's signed 64-bit integer (review WR-config-set-3)
_INT_MAX = 2**63 - 1


def toml_value(value: object) -> str:
    """One value as a TOML literal: a bool, an int, a float, a string or a
    list of those. Anything else — a date, a table — is refused, as is an
    integer beyond TOML's 64-bit range or a string that does not encode as
    UTF-8 (a lone surrogate)."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        if not (_INT_MIN <= value <= _INT_MAX):
            raise EditRefused(
                "bad_value", f"the integer {value} is beyond TOML's 64-bit range"
            )
        return str(value)
    if isinstance(value, float):
        return repr(value)
    if isinstance(value, str):
        # JSON's escaping is TOML's basic-string escaping for every character
        # a person sets, with one exception (fact F4): U+007F travels raw and
        # TOML refuses it in a string. A lone surrogate (input the operating
        # system decoded badly) does not encode as UTF-8 at all.
        if "\x7f" in value:
            raise EditRefused(
                "bad_value", "a value holding U+007F is not one writable TOML value"
            )
        try:
            value.encode("utf-8")
        except UnicodeEncodeError as exc:
            raise EditRefused(
                "bad_value", f"the value does not encode as UTF-8: {exc}"
            ) from None
        return _json.dumps(value, ensure_ascii=False)
    if isinstance(value, list):
        return "[" + ", ".join(toml_value(item) for item in value) + "]"
    raise EditRefused(
        "bad_value",
        f"a value of type {type(value).__name__} is not one writable TOML value",
    )


def _key_text(part: str) -> str:
    """One path part as a bare or quoted TOML key (plan 5.4, item 1)."""
    if _BARE_KEY_RE.fullmatch(part):
        return part
    return _json.dumps(part, ensure_ascii=False)


def _terminator(lines: list[str]) -> str:
    """The file's newline: the first line's (plan 5.4, item 1)."""
    for line in lines:
        if line.endswith("\r\n"):
            return "\r\n"
        if line.endswith("\n"):
            return "\n"
    return "\n"


def _header_path(line: str) -> tuple[tuple[str, ...], bool] | None:
    """A header line's key path, and whether it opens a list of tables.

    A header is a line that parses by itself and begins, after spaces, with
    ``[``; its path is the chain of keys of its parse. A parse holding a
    list only ends a region (``[[repo]]``).
    """
    stripped = line.strip()
    if not stripped.startswith("["):
        return None
    try:
        parsed = tomllib.loads(stripped)
    except tomllib.TOMLDecodeError:
        return None
    path: list[str] = []
    node: object = parsed
    while isinstance(node, dict) and len(node) == 1:
        key, value = next(iter(node.items()))
        path.append(key)
        node = value
    if isinstance(node, list):
        return tuple(path), True
    return tuple(path), False


def _region(lines: list[str], table: tuple[str, ...]) -> tuple[int, int]:
    """(header index, end index) of ``table``'s region: from its header to
    the next header or the end. ``(-1, -1)`` when no header names it."""
    found = -1
    end = len(lines)
    for index, line in enumerate(lines):
        header = _header_path(line)
        if header is None:
            continue
        path, is_list = header
        if found >= 0 and end == len(lines):
            end = index
        if not is_list and path == table:
            found = index
            end = len(lines)
    if found == -1:
        return -1, -1
    return found, end


def _blank_or_comment(line: str) -> bool:
    body = line.strip()
    return not body or body.startswith("#")


def _statement(
    lines: list[str], start: int, end: int
) -> tuple[int, int, dict] | None:
    """The next statement from ``start``: the shortest run of lines that
    parses (fact F1), skipping blank and ``#`` lines. Returns
    ``(first, after, parse)`` or ``None`` at the region's end."""
    index = start
    while index < end:
        if _blank_or_comment(lines[index]):
            index += 1
            continue
        for after in range(index + 1, end + 1):
            chunk = "".join(lines[index:after])
            try:
                parsed = tomllib.loads(chunk)
            except tomllib.TOMLDecodeError:
                continue
            return index, after, parsed
        return None
    return None


def _span(
    lines: list[str], start: int, end: int, name: str
) -> tuple[int, int, dict] | None:
    """The statement of the region whose parse has ``name`` as its only key."""
    scan = start + 1
    while scan < end:
        found = _statement(lines, scan, end)
        if found is None:
            return None
        first, after, parsed = found
        if set(parsed) == {name}:
            return first, after, parsed
        scan = after
    return None


def _comment(line: str, name: str, parsed: dict) -> str:
    """The one-line statement's comment: from the first ``#`` before which
    the line's text parses to the statement's own value."""
    body = line.rstrip("\r\n")
    for index, char in enumerate(body):
        if char != "#":
            continue
        try:
            head = tomllib.loads(body[:index])
        except tomllib.TOMLDecodeError:
            continue
        if set(head) == {name} and head[name] == parsed[name]:
            separator = re.search(r"\s*$", body[:index]).group()
            return separator + body[index:]
    return ""


def _expected(old: dict, table: tuple[str, ...], name: str, value: object) -> dict:
    """The old parse with the value set at ``table``, ``name`` (plan 5.4,
    item 2): built by dictionary operations, never from the editor."""
    expected = copy.deepcopy(old)
    node = expected
    for part in table:
        existing = node.get(part)
        if not isinstance(existing, dict):
            existing = {}
            node[part] = existing
        node = existing
    node[name] = copy.deepcopy(value)
    return expected


def set_key_text(text: str, table: tuple[str, ...], name: str, value: object) -> str:
    """Set one key of ``text`` at ``table``, ``name``, and return the new
    text (plan 3.3, 5.4).

    Pure. Raises :class:`EditRefused` — ``not_toml`` when the file does not
    parse, ``bad_value`` when the value is not writable, ``not_placed`` when
    the key cannot be placed without a guess (an inline table, dotted keys,
    a comment a one-line statement would lose, or an edit that does not
    measure to exactly the one key changed).
    """
    if not isinstance(text, str):
        raise EditRefused("not_toml", "the file's text is not text")
    try:
        old = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise EditRefused("not_toml", f"the file does not parse as TOML: {exc}") from exc
    rendered = toml_value(value)

    lines = text.splitlines(keepends=True)
    terminator = _terminator(lines)
    header_index, end = _region(lines, table)

    statement = _span(lines, header_index, end, name) if header_index >= 0 else None
    if statement is not None:
        first, after, parsed = statement
        chunk = lines[first:after]
        if len(chunk) > 1 and any("#" in line for line in chunk):
            raise EditRefused(
                "not_placed",
                "a value on several lines holds a #; its comment would be lost",
            )
        indent = re.match(r"\s*", lines[first]).group()
        comment = _comment(lines[first], name, parsed) if len(chunk) == 1 else ""
        # The replaced run keeps its own ends: a file without a final
        # newline stays without one (plan T12).
        line_end = terminator if lines[after - 1].endswith("\n") else ""
        lines[first:after] = [
            f"{indent}{_key_text(name)} = {rendered}{comment}{line_end}"
        ]
    elif header_index >= 0:
        last = end
        while last - 1 > header_index and _blank_or_comment(lines[last - 1]):
            last -= 1
        indent = re.match(r"\s*", lines[last - 1]).group() if last - 1 > header_index else ""
        if not lines[last - 1].endswith("\n"):
            lines[last - 1] += terminator
        lines.insert(last, f"{indent}{_key_text(name)} = {rendered}{terminator}")
    else:
        header = "[" + ".".join(_key_text(part) for part in table) + "]"
        if lines and not lines[-1].endswith("\n"):
            lines[-1] += terminator
        lines.extend(
            [terminator, f"{header}{terminator}", f"{_key_text(name)} = {rendered}{terminator}"]
        )

    new_text = "".join(lines)
    try:
        final = tomllib.loads(new_text)
    except tomllib.TOMLDecodeError as exc:
        raise EditRefused(
            "not_placed", f"the edit does not leave the file parsable: {exc}"
        ) from exc
    expected = _expected(old, table, name, value)
    if final != expected:
        raise EditRefused(
            "not_placed",
            "the edit did not place exactly that one key; edit the file in an editor",
        )
    return new_text
