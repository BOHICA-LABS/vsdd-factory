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
  is matched, and the straight quotes of ``new_string`` are restyled by the
  placement rule: for a family the replaced span holds in curly form, a
  straight quote of ``new_string`` in a closing position — after a letter, a
  digit, or punctuation other than an opening bracket — takes the closing
  form; one in an opening position — the start of ``new_string``, after
  whitespace, or after an opening bracket — is refused, the probe not having
  measured which form it takes; and a ``new_string`` with no straight quote
  of the family is computed as written. A replaced span with no curly member
  of either family was matched by a curly ``old_string`` on a straight file,
  which the probe did not measure either, and which is refused. What may
  widen the rule is a probe of opening-versus-closing placement, recorded in
  platform-proven (WR-artifacts-rule-15).

Anything else about the call is unmeasured: the caller answers
``edit_unmeasured`` and the agent writes the whole file with ``Write``.
That includes the normalisation the probe did not measure: a file mixing
CRLF and lone LF line ends, whose write-back would be all-CRLF.
"""

from __future__ import annotations

import os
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
#: the normalisation the probe did not measure — a file mixing CRLF and lone
#: LF line ends, and the placement rule's two refusals: a straight quote of
#: ``new_string`` in an opening position, and a curly ``old_string`` matched
#: on a straight file (WR-artifacts-rule-15).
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
    """The text of an exact replacement on ``target``, or the refusal.

    The existence and kind questions are ``os.path`` ones, not pathlib
    predicates: the target may carry a word past the file-name limit, which
    pathlib's predicates raise on under Python 3.11 to 3.13 where
    ``os.path`` answers ``False`` (finding ci-longname-C1-2)."""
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
    if not os.path.exists(path):
        raise EditUnreadable("no_file", f"Edit: {path} does not exist")
    if not os.path.isfile(path):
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
        # hold in the unfolded text — and the placement rule rests on the
        # replaced span, the first occurrence's (WR-artifacts-rule-15).
        positions = _occurrences(work.translate(_QUOTE_FOLD), needle.translate(_QUOTE_FOLD))
        if positions:
            restyled = _adopt(work[positions[0] : positions[0] + len(needle)], new)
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


def _adopt(span: str, new: str) -> str:
    """The placement rule over ``new``'s quotes (the quote row): for a family
    the replaced span holds in curly form, a straight quote of ``new`` in a
    closing position takes the closing form, one in an opening position
    refuses the call, and a ``new_string`` with no straight quote of the
    family is computed as written; a span with no curly member of either
    family was matched by a curly ``old_string`` on a straight file, which
    refuses too (WR-artifacts-rule-15)."""
    if not any(member in span for member in "‘’“”"):
        raise EditUnreadable(
            "unnormalized",
            "Edit: a curly old_string matched a straight span, which the "
            "platform probe did not measure",
        )
    mapping: dict[int, str] = {}
    for straight, opener, closer in (("'", "‘", "’"), ('"', "“", "”")):
        if straight not in new or (opener not in span and closer not in span):
            continue  # no straight quote of the family: computed as written
        index = _opening_position(new, straight)
        if index >= 0:
            raise EditUnreadable(
                "unnormalized",
                f"Edit: the straight quote of new_string at {index} stands in an "
                "opening position, which the platform probe did not measure",
            )
        mapping[ord(straight)] = closer
    return new.translate(mapping) if mapping else new


def _opening_position(new: str, straight: str) -> int:
    """The first opening position of ``straight`` in ``new`` — its start,
    after whitespace, or after an opening bracket — or -1 when every one
    stands in a closing position."""
    for index, char in enumerate(new):
        if char != straight:
            continue
        if index == 0:
            return 0
        before = new[index - 1]
        if before.isspace() or before in "([{":
            return index
    return -1
