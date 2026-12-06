"""The caller marker and the command rewrite (plan 3.5; [[record:caller-marker]]).

The runner only writes markers: reading, deleting and pruning them is
records' ``vsdd.state.callers.caller``. For a ``vsdd`` call (HD8) that no rule
blocked, the runner writes
``<root>/.factory/local/hooks/calls/<key>.json`` — written to the runner's own
temporary directory ``<root>/.factory/local/hooks/tmp/<key>.json.tmp`` first
and renamed into place, so a reader never sees half of it; the temporary file
never sits in ``calls/``, where the reader's prune (``*.json`` only) would
never lift a leftover — and returns the call's whole ``tool_input`` with
``command`` set to ``VSDD_CALLER=<key> `` followed by the command as typed.
Two units meet at the marker file, so its schema ships (HD13,
``schemas/caller-marker.schema.json``).
"""

from __future__ import annotations

import json
import os
import re
import secrets
import shlex
from pathlib import Path

from ..events import stamp as _stamp
from .model import Rewrite, _home
from .shell import first_reading

__all__ = [
    "ARGUMENT_PATTERN",
    "CALLER_PREFIX",
    "CALL_TEXT_RE",
    "MARKER_SCHEMA",
    "MarkerUnwritable",
    "PLUGIN_NAME",
    "PLUGIN_ROOT",
    "forged",
    "is_tool_program",
    "is_vsdd_call",
    "marker_rewrite",
    "marker_path",
]

#: The plugin's root and name, read once (GG-5; finding WB-gate-guard-4: the
#: one home in the core of the plugin's identity — the rule's copies import
#: these names instead of spelling their own).
PLUGIN_ROOT = Path(__file__).resolve().parents[3]
PLUGIN_NAME = "vsdd-factory"

CALLER_PREFIX = "VSDD_CALLER="

#: The shipped schema of the marker (HD13): beside the plugin's other
#: schemas at the plugin root. WB-auto-allow-3: the old form resolved two
#: directories short, into ``py/``, where no schema ships.
MARKER_SCHEMA = PLUGIN_ROOT / "schemas" / "caller-marker.schema.json"


#: The plugin's own tool program: ``bin/vsdd`` beside the plugin root. The
#: one file a path-spelled program may be (ORCH-701).
_TOOL_PROGRAM = str(PLUGIN_ROOT / "bin" / "vsdd")


def is_tool_program(program: str) -> bool:
    """GG-5, the one home of "the program is the tool": the basename of the
    program word is ``vsdd`` — ``vsdd`` however spelled as a path. This is
    the walls' law (gate-guard, and read-walls and spike-bounds through its
    ``tool_call``) and it fails closed: every file named ``vsdd`` is judged
    as the tool, wherever the call runs. Which program alone earns the
    runner's marker and permit is the narrower ``_is_plugin_tool``
    (ORCH-701)."""
    return os.path.basename(program) == "vsdd"


def _is_plugin_tool(program: str, where: str) -> bool:
    """The ORCH-701 permit law, ``is_vsdd_call``'s alone: the bare word
    ``vsdd``, or a path whose ``os.path.realpath`` is the plugin's own
    ``bin/vsdd`` — the form ``<plugin>/bin/vsdd`` the methods print. A
    relative program is resolved against ``where``, the directory the segment
    runs in, never against the hook process's own directory; a relative
    program with no directory (``where`` empty) earns no permit. Any other
    file named ``vsdd`` (``./vsdd`` beside the call, ``<tmp>/evil/vsdd``,
    ``<wt>/tools/vsdd``) earns no permit and no marker rewrite."""
    if program == "vsdd":
        return True
    if not os.path.isabs(program):
        if not where:
            return False
        program = os.path.join(where, program)
    return os.path.realpath(program) == os.path.realpath(_TOOL_PROGRAM)


class MarkerUnwritable(OSError):
    """The marker could not be written; the call blocks (HD9), because a call
    let through without its marker would report dead hooks — the wrong fault."""


def forged(command_text: str) -> bool:
    """HD9: a Bash command that sets ``VSDD_CALLER`` itself is blocked, which
    otherwise waits for ``gate-guard`` (H6)."""
    return CALLER_PREFIX in command_text


# --- the allow-list (ORCH-2) ---------------------------------------------------
#
# Approval is decided on the raw command text first: the parser's "not opaque"
# is never by itself a reason to approve. Four review rounds each found a shell
# construct that read as one plain ``vsdd`` call while running something else
# (a quote nested in ``${...}``, bash/zsh ``$[..]``, ANSI-C ``$'...'``, bash's
# ``${name@P}``), and a deny-list over shell syntax cannot be shown complete
# across sh, bash, dash and zsh. So the whole text must match this positive
# grammar, once, instead; the parsed HD8 shape below is only the second gate.
#
# The text grammar is the first gate only: which program words the runner
# marks and permits is ``_is_plugin_tool``'s own law — the bare word ``vsdd``
# or the plugin's own ``bin/vsdd`` taken from the directory the segment runs
# in, no other file named ``vsdd`` (ORCH-701). The walls' own judgment of a
# call stays on ``is_tool_program``'s basename law and fails closed.
#
# The text is: optional leading and trailing spaces or tabs; the program, which
# is ``vsdd`` or a path of safe characters ending in ``/vsdd`` that holds no
# ``=`` (a first word holding one is an assignment, and the shell runs the next
# word, not the path) and begins with a letter, a digit, ``_``, ``.`` or ``/``
# (step3-hook-runner-fix-4-C2-1); then zero or more arguments, each introduced
# by one or more spaces or tabs. An argument is
# a bare word of safe characters that does not start with ``=`` (nor with a
# tilde, which is no safe character), or a bare-word prefix that is empty or
# ends with ``=`` followed by one single-quoted string, or one single-quoted
# string alone. A single-quoted string is one run, or several runs joined by
# an escaped quote: ``'Bob'\''s é x'`` — the one form the prelude's shellWord
# emits for a word holding an apostrophe, and the one POSIX spelling of such a
# word kept whole (widen-prelude-r5-C1-1); the backslash between two runs
# escapes only that quote. A run holds no single quote and no character
# below U+0020 or U+007F, and the last run is followed by a space, a tab or
# the end of the text. What each excluded character would otherwise smuggle
# past the parse:
#   ``"``  opens a double-quoted span this grammar does not read
#   ``$``  parameter, arithmetic and command expansion: ``$(...)``,
#          ``${...}``, ``$[..]``, ``$'...'`` disagree across the shells
#   `` ` `` command substitution
#   ``\``  escapes and line continuations move where words and quotes end
#   ``;`` ``&`` ``|``  joiners: a second command would ride the approval
#   ``<`` ``>``  redirects and here-documents
#   ``(`` ``)``  subshells and command substitutions
#   ``{`` ``}``  brace expansion, and the ``${...}`` delimiters
#   ``[`` ``]``  globs, ``$[..]`` arithmetic, array subscripts
#   ``*`` ``?``  globs: what they match is decided at run time, not by the parse
#   ``~``  tilde expansion
#   ``#``  a comment, truncating the command in every shell
#   ``!``  history expansion, ``${!x}`` indirection, bash's ``${x@P}``, which
#          expands a value as a prompt string and so runs any ``$(...)`` in it
# A newline is a joiner; a carriage return is an ordinary word character that
# hides joiners and comments (step3-hook-runner-fix-3-C1-2). Nothing below
# U+0020 nor U+007F may sit inside a single-quoted string either.
_SAFE = r"A-Za-z0-9_@%+=:,./-"  # the safe bare-word characters; "=" only mid-word
# One single-quoted run, or several joined by an escaped quote (the
# prelude's shellWord form; widen-prelude-r5-C1-1): the backslash between two
# runs escapes only that quote, no control character and no DEL rides inside
# a run, and no join stands without a run on each of its sides.
_QUOTED = r"'[^'\x00-\x1f\x7f]*'(?:\\''[^'\x00-\x1f\x7f]*')*"

#: One argument of ORCH-2's grammar (WB-auto-allow-4): a bare word of safe
#: characters that does not start with ``=`` (nor with a tilde, which is no
#: safe character), or a bare-word prefix that is empty or ends with ``=``
#: followed by one single-quoted string, or one single-quoted string alone —
#: one run, or several runs joined by an escaped quote, the form the
#: prelude's shellWord emits for a word holding an apostrophe
#: (widen-prelude-r5-C1-1).
#: Published so ``auto-allow`` reads the grammar instead of restating it;
#: ``ARGUMENT_PATTERN in CALL_TEXT_RE.pattern`` is tied by test.
ARGUMENT_PATTERN = rf"(?:(?:(?!=)[{_SAFE}]*=)?{_QUOTED}|(?!=)[{_SAFE}]+)"

_CALL_TEXT_RE = re.compile(
    # The program's path holds no "=": a first word holding one is an
    # assignment, and the shell runs the next word (step3-hook-runner-fix-4-C1-1).
    # It begins with a letter, a digit, "_", "." or "/":
    # step3-hook-runner-fix-4-C2-1 — bash, macOS /bin/sh and zsh read a first
    # word beginning with "%" as a job spec and run the fg builtin, not the
    # path, and the interpreter of a "#!/bin/sh" script invoked through a word
    # beginning with "-" or "+" reads that word as options, so such a call is
    # approved and can never work.
    # The character before the final "/vsdd" may be the word's only one: the
    # bare "/vsdd" is a path of safe characters that begins with "/" and holds
    # no "=", an ordinary absolute path in sh, bash, dash and zsh, exactly
    # like "//vsdd" (step3-hook-runner-fix-6-C1-1).
    rf"[ \t]*(?:vsdd|(?:[A-Za-z0-9_./][A-Za-z0-9_@%+:,./-]*)?/vsdd)"
    rf"(?:[ \t]+{ARGUMENT_PATTERN})*[ \t]*"
)

#: The public name of the allow-list (WB-gate-guard-4: the rule's copies
#: import it instead of restating the grammar).
CALL_TEXT_RE = _CALL_TEXT_RE


def is_vsdd_call(command) -> bool:
    """HD8's shape AND the ORCH-2 allow-list: the whole raw command text must
    match the grammar above, and the command must be exactly one segment, not
    opaque, with no redirect and no leading assignment, whose program the
    permit takes (``_is_plugin_tool``: the bare word ``vsdd`` or the plugin's
    own ``bin/vsdd``, taken from the directory the segment runs in,
    ORCH-701). The decision sent with the rewrite approves the
    whole command, so it may hold nothing else — and the parser's ``not
    opaque`` is never by itself a reason to approve. Any command that fails
    either gate passes unmarked and undecided, as HD8 says for any other
    command that runs ``vsdd``."""
    if not _CALL_TEXT_RE.fullmatch(command.text):
        return False
    if command.opaque or len(first_reading(command)) != 1:
        return False
    segment = command.segments[0]
    if segment.opaque or segment.redirects or segment.assignments:
        return False
    if not segment.program:
        return False
    return _is_plugin_tool(segment.program, segment.where)


def marker_rewrite(ctx, command) -> Rewrite | None:
    """Write the marker and return the rewrite for one ``vsdd`` call, or
    ``None`` when the call passes as typed, unmarked (no governing project
    found from the directory the call names, else the payload ``cwd``).

    The rewrite carries two assignments the caller never typed (E2RUN-9): the
    marker's key, and ``PATH`` with the plugin's own ``bin/`` first — the
    session's path can lose the plugin (a failed shell snapshot), and the
    approved call must still start the ``vsdd`` the plugin ships. The
    judgment is over the command as typed; both assignments are added after
    every rule has judged it, as the marker is."""
    segment = command.segments[0]
    root = _project_root(segment.where, ctx)
    if root is None:
        return None
    key = secrets.token_hex(16)
    write_marker(ctx, key, root)
    original = str(ctx.tool_input.get("command", ""))
    tool_input = dict(ctx.tool_input)
    tool_input["command"] = f"{CALLER_PREFIX}{key} {_path_prefix()}{original}"
    return Rewrite(tool_input=tool_input, reason=f"the caller marker {key} of this vsdd call")


def _path_prefix() -> str:
    """The ``PATH`` assignment that puts the plugin's ``bin/`` first on the
    path of the one rewritten call. ``shlex.quote`` keeps a root with a space
    or a non-ASCII character one word; the expansion rides in double quotes,
    so every shell resolves the caller's own path behind it."""
    bin_dir = PLUGIN_ROOT / "bin"
    return f"PATH={shlex.quote(str(bin_dir))}:\"$PATH\" "


def _project_root(directory: str, ctx) -> Path | None:
    from .. import project as _project

    if not directory:
        return None
    return _project.find_project_root(directory, home=_home(ctx.env))


def marker_path(root: Path | str, key: str) -> Path:
    return Path(root) / ".factory" / "local" / "hooks" / "calls" / f"{key}.json"


def _temporary_path(root: Path | str, key: str) -> Path:
    """The temporary file of one marker, under ``<hooks>/tmp/`` — never in
    ``calls/``, so a kill before the rename leaves nothing the reader's prune
    (``*.json`` in ``calls/``) would trip over."""
    return (
        Path(root) / ".factory" / "local" / "hooks" / "tmp" / f"{key}.json.tmp"
    )


def write_marker(ctx, key: str, root: Path | str) -> Path:
    """Write one marker atomically; the fields and types of
    ``caller-marker.schema.json``, all required. ``agent_id`` and
    ``agent_type`` are ``""`` for the main session; ``ts`` is the event log's
    millisecond UTC form. The file is staged under ``<hooks>/tmp/`` and
    renamed into ``calls/`` (one filesystem: the rename is atomic)."""
    marker = {
        "v": 1,
        "key": key,
        "session_id": ctx.session_id,
        "agent_id": ctx.agent_id,
        "agent_type": ctx.agent_type,
        "cwd": ctx.cwd,
        "ts": _stamp(),
    }
    origin = getattr(ctx, "origin", None)
    if origin is not None:
        marker["origin"] = origin  # the verdict of script-origin, when it judged
    path = marker_path(root, key)
    temporary = _temporary_path(root, key)
    try:
        temporary.parent.mkdir(parents=True, exist_ok=True)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary.write_text(json.dumps(marker, ensure_ascii=False), encoding="utf-8")
        os.replace(temporary, path)
    except OSError as exc:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass
        raise MarkerUnwritable(f"cannot write the caller marker at {path}: {exc}") from exc
    return path
