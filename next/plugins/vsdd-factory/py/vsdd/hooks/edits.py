"""The text a ``Write`` or ``Edit`` call leaves (plan artifacts-rule 3.1;
[[rule:artifacts]]). ``vsdd.hooks.model.Ctx.new_content`` delegates here.

One module, two tools. The platform has no ``MultiEdit`` tool (probe round 9,
finding PR9-tools-2), so no third row is modelled; a call naming another tool
is ``not_an_edit``. ``result`` raises only :class:`EditUnreadable` — a
:class:`~vsdd.hooks.model.ContextUnavailable` — so a fail-closed gate can
trust the answer or block ``edit_unmeasured``; nothing else leaves.

The model is exact replacement and nothing else (plan D2), with the two
normalising rows the probe measured:

- a target whose line ends are CRLF is matched with its line ends folded to
  LF, and the result is written back CRLF, ``new_string`` included;
- an ``old_string`` found only after curly/straight quote folding is applied
  is matched, and ``new_string`` takes the file's quote style.

Anything else about the call is unmeasured: the caller answers
``edit_unmeasured`` and the agent writes the whole file with ``Write``.
That includes the normalisations the probe did not measure: a file mixing
CRLF and lone LF line ends, whose write-back would be all-CRLF, and a
replaced span holding an opening quote — which form a straight quote
of that style in ``new_string`` takes, the opening or the closing member, is
unmeasured. A span holding both members of its style and a ``new_string``
without a quote of it is the one measured case.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

from .model import ContextUnavailable

__all__ = ["CODES", "EditUnreadable", "result"]


class EditUnreadable(ContextUnavailable):
    """Why ``result`` cannot compute the text. ``code`` is one of
    :data:`CODES`; ``message`` says what was attempted."""

    def __init__(self, code: str, message: str = ""):
        super().__init__(message or code)
        self.code = code
        self.message = message or code


#: Every reason a call cannot be measured, the table of plan 3.1: another
#: tool; a field missing or of another type; ``target`` ``None`` or no file;
#: not readable, a directory, not UTF-8; the three ``old_string`` faults; and
#: the normalisation the probe did not measure — a file whose line ends or
#: quote style the model would rewrite wholesale (WR-artifacts-rule-15).
CODES = (
    "not_an_edit",
    "bad_input",
    "no_file",
    "file_unreadable",
    "old_empty",
    "old_absent",
    "old_ambiguous",
    "unnormalized",
)

_CRLF = "\r\n"
# Curly to straight, one character each: folding keeps the offsets, so a
# match found in the folded text names the span to replace in the original.
_QUOTE_FOLD = str.maketrans("’‘“”", "''\"\"")


def result(tool: str, tool_input, target) -> str:
    """The text the call leaves on ``target``; raises
    :class:`EditUnreadable` when it cannot be computed. ``tool_input`` is the
    call's ``tool_input`` mapping and ``target`` the file the call lands on
    (``Ctx.target``), read only for ``Edit``, as UTF-8 with line ends
    untouched."""
    if not isinstance(tool_input, Mapping):
        raise EditUnreadable("bad_input", "the tool input is not a mapping")
    if tool == "Write":
        return _write(tool_input)
    if tool == "Edit":
        return _edit(tool_input, target)
    raise EditUnreadable("not_an_edit", f"{tool} is not a file write this module models")


def _write(tool_input) -> str:
    content = tool_input.get("content")
    if not isinstance(content, str):
        raise EditUnreadable("bad_input", "Write: content is missing or is not a string")
    return content


def _edit(tool_input, target) -> str:
    old = tool_input.get("old_string")
    new = tool_input.get("new_string")
    replace_all = tool_input.get("replace_all", False)
    if not isinstance(old, str) or not isinstance(new, str) or not isinstance(replace_all, bool):
        raise EditUnreadable(
            "bad_input", "Edit: old_string and new_string must be strings and replace_all a bool"
        )
    if old == "":
        raise EditUnreadable("old_empty", "Edit: old_string is empty")
    if target is None:
        raise EditUnreadable("no_file", "Edit: the call names no file")
    path = Path(target)
    if not path.exists():
        raise EditUnreadable("no_file", f"Edit: {path} does not exist")
    if not path.is_file():
        raise EditUnreadable("file_unreadable", f"Edit: {path} is not a file")
    try:
        text = path.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise EditUnreadable("file_unreadable", f"Edit: {path} cannot be read: {exc}") from exc
    return _replace(text, old, new, replace_all)


def _occurrences(text: str, old: str) -> list[int]:
    """The non-overlapping starts of ``old`` in ``text``."""
    found: list[int] = []
    start = 0
    while True:
        index = text.find(old, start)
        if index < 0:
            return found
        found.append(index)
        start = index + len(old)


def _replace(text: str, old: str, new: str, replace_all: bool) -> str:
    """Exact replacement in the LF world: matching, the two normalising rows,
    the ambiguity refusals and the composition."""
    crlf = _CRLF in text
    if crlf and text.count("\n") - text.count(_CRLF) > 0:
        # Mixed line ends: the write-back would be all-CRLF, a rewrite of
        # the whole file the model does not measure (WR-artifacts-rule-15).
        raise EditUnreadable(
            "unnormalized", "Edit: the file mixes CRLF and lone LF line ends"
        )
    work = text.replace(_CRLF, "\n") if crlf else text
    needle = old.replace(_CRLF, "\n") if crlf else old
    positions = _occurrences(work, needle)
    restyled = new
    if not positions:
        # The quote row: an old_string found only after curly/straight quote
        # folding is applied — folding is one character each, so the offsets
        # hold in the unfolded text — and new_string takes the file's style.
        positions = _occurrences(work.translate(_QUOTE_FOLD), needle.translate(_QUOTE_FOLD))
        if positions:
            span = work[positions[0] : positions[0] + len(needle)]
            if ("‘" in span and "'" in new) or ("“" in span and '"' in new):
                # A span holding an opening quote with a straight quote of
                # that style in new_string: which form each straight quote
                # takes, the opening or the closing member, is unmeasured —
                # the restyle would write the closing form everywhere
                # (WR-artifacts-rule-15).
                raise EditUnreadable(
                    "unnormalized",
                    "Edit: the replaced span holds an opening quote and "
                    "new_string a straight quote of that style, whose "
                    "placement is unmeasured",
                )
            if ("‘" in span and "’" not in span) or ("“" in span and "”" not in span):
                # A span holding only opening quotes: which form new's
                # straight quote takes is unmeasured (WR-artifacts-rule-15).
                raise EditUnreadable(
                    "unnormalized",
                    "Edit: the replaced span holds an opening quote of a style "
                    "the model cannot adopt",
                )
            restyled = _restyle(work, new, positions[0], needle)
    if not positions:
        raise EditUnreadable("old_absent", "Edit: old_string occurs nowhere in the file")
    if not replace_all and len(positions) > 1:
        raise EditUnreadable(
            "old_ambiguous",
            f"Edit: old_string occurs {len(positions)} times and replace_all is not set",
        )
    replacement = restyled.replace(_CRLF, "\n") if crlf else restyled
    parts: list[str] = []
    index = 0
    for start in positions:
        parts.append(work[index:start])
        parts.append(replacement)
        index = start + len(needle)
    parts.append(work[index:])
    joined = "".join(parts)
    return joined.replace("\n", _CRLF) if crlf else joined


def _restyle(work: str, new: str, start: int, needle: str) -> str:
    """``new`` in the file's quote style (the quote row): the replaced span
    holds the file's own style, and each straight or curly quote of ``new``
    takes it, the apostrophe and the closing double the forms prose uses."""
    span = work[start : start + len(needle)]
    mapping: dict[int, str] = {}
    if "’" in span and "'" not in span:
        mapping[ord("'")] = "’"
    elif "'" in span and "’" not in span:
        mapping[ord("’")] = "'"
    if "”" in span and '"' not in span:
        mapping[ord('"')] = "”"
    elif '"' in span and "”" not in span:
        mapping[ord("”")] = '"'
    if not mapping:
        return new
    return new.translate(mapping)
