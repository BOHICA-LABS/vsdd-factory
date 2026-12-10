"""The paths one call reads (plan ``rewrite/plans/widen/wave-1/walls-read.md`` 3.2).

The one reader of what a command reads, the model of :mod:`vsdd.hooks.writes`
(the one reader of what a command writes). Everything here answers paths and
never raises, but :func:`file_address` raises :class:`AddressUnreadable`
(D9, as the plan's 3.2 promises), and :func:`recursive_roots` and
:func:`stream_redirect_targets` let every fault leave as a ``rule_error`` —
the recorded departure from 3.2 (finding WR-walls-read-C2-2).

By the same decision shape as ``writes`` (ORCH-8), the rule blocks only a
read whose path this reader returns: a word, an input redirect or a ``file:``
address that names a path, a ``vsdd`` read command, and — for a row that
denies a product class — a recursive search root. What reaches the path
another way passes — a name the command gives no literal, a substitution, a
script, ``git show``; the limit is written in the rule's spec file
([[rule:read-walls]]).

A ``$NAME``/``${NAME}`` to which the same command, earlier at the same shell
level, assigned a literal is read as that literal, on the names the parse
threads (:func:`vsdd.hooks.writes.thread_names`) exactly as the write reader
resolves its own words (ORCH-625, the read-side twin of ORCH-616; a
resolution adds read targets and adds roots, so no answer of any rule turns
from refused to passed — and no root the typed words give is dropped,
ORCH-1643). Words in which a reference stays unknown, a substitution, a
backtick — name no guessable file and are left out; glob words (`*`, ``?``,
``[``) are expanded with :mod:`glob`, 200 paths at most, sorted. Relative
paths resolve against the segment's ``where``; a segment with an unknown
``where`` contributes only absolute spellings.
"""

from __future__ import annotations

import dataclasses
import glob as _glob
import os
import re

from .shell import (
    HEREDOC_SHELL_READERS,
    Segment,
    parse,
    shell_command_string,
)
from .writes import _held, _readings, _scan_readings

__all__ = [
    "AddressUnreadable",
    "read_targets",
    "recursive_roots",
    "file_address",
    "glob_stem_path",
    "split_glob_field",
    "search_root",
    "denied",
    "contains",
    "prefixes",
    "denies_product",
    "stream_redirect_targets",
]

_GLOB_MARKS = ("*", "?", "[")
_MAX_EXPANDED = 200

#: The marks that end the literal prefix of a search pattern: the wildcard
#: characters, the brace that groups alternatives — and the backslash, whose
#: escape must never join the prefix as path text (finding
#: WR-walls-read-C1-3). One home for :func:`search_root`; the reader's own
#: glob-expansion test (:data:`_GLOB_MARKS`) and ``glob_stem`` keep theirs.
_SEARCH_SPLIT_MARKS = _GLOB_MARKS + ("{", "\\")

#: The programs whose `-c` string is code, never a path the call reads
#: (5.4 S1: the string is not a token that resolves into a path).
_CODE_INTERPRETERS = frozenset({"python", "python3", "pypy3", "node", "perl", "ruby"})

#: The programs whose recursive walk names every file below its root (D13),
#: with the flags that turn the ordinary readers into recursive ones.
_RECURSIVE_PROGRAMS = ("find", "du", "tree", "rg", "rgrep")
_RECURSIVE_LONG_FLAGS = ("--recursive", "--dereference-recursive")

class AddressUnreadable(ValueError):
    """A ``file:`` address the reader cannot resolve (D9): a host other than
    ``localhost``, a relative form, a bad escape."""


# --- the paths one segment reads (5.4 S1) -------------------------------------


def read_targets(seg: Segment, home: str = "", origins: dict | None = None) -> tuple[str, ...]:
    """The absolute paths ``seg`` reads, in word order, by 5.4 S1: the words
    of the arguments (R1) and of ``x=value`` values (R2), the target of an
    input redirect (R3), the ``file:`` addresses among them (R4) and the
    targets inside the command string of a shell the segment runs, one level
    (R5). The stream question over the whole command line is
    :func:`stream_redirect_targets`, the rule's own. ``()`` on any internal
    fault — a reader must never take the rule down. When ``origins`` is given,
    each answered path is set in it to the pair of the word as the command
    typed it and the segment's own text, for the rule's Why (ORCH-1645)."""
    try:
        return tuple(_segment_targets(seg, home, depth=0, origins=origins))
    except Exception:
        return ()


def _segment_targets(
    seg: Segment, home: str, depth: int, origins: dict | None = None,
    resolve: bool = True,
) -> list[str]:
    found: list[str] = []
    where = seg.where or ""
    producer = seg.text or ""
    readings = _word_readings(seg) if resolve else []
    # R3: input redirects
    for redirect in seg.redirects:
        base = redirect.op.lstrip("0123456789")
        if base in ("<", "<>"):
            for word in _variants(redirect.target, readings):
                _collect_text(
                    found, word, where, home, origins, (redirect.target, redirect.target))
    if not seg.program:
        return found
    args = list(seg.args)
    # The command string of a `-c`-carrying call (R5 for a shell): read there
    # when the program is a shell, skipped as a path when it is a code
    # interpreter, whose string is code and no path of its own
    string = ""
    if depth == 0 and os.path.basename(seg.program) in HEREDOC_SHELL_READERS:
        string = shell_command_string(args) or ""
    code_string = ""
    if not string and os.path.basename(seg.program) in _CODE_INTERPRETERS:
        code_string = shell_command_string(args) or ""
    for arg in args:
        if arg and arg == string:
            continue
        if arg and arg == code_string:
            continue
        for word in _variants(arg, readings):
            # R4: a file: address in the word, read beside the word itself — the
            # word's own path rides on no exemption of the address (R1)
            address = _address_or_none(word)
            if address:
                _collect_text(found, address, where, home, origins, (arg, producer))
            _collect_text(found, word, where, home, origins, (arg, producer))
            # R2: the value of an assignment or a long option, read both as its
            # address and as itself, as R4 reads a word
            if "=" in word and not word.startswith("-"):
                name, _sep, value = word.partition("=")
                if name and value:
                    _collect_both(found, value, where, home, origins, (arg, producer))
            elif word.startswith("--") and "=" in word:
                _sep, _eq, value = word.partition("=")
                if value:
                    _collect_both(found, value, where, home, origins, (arg, producer))
    # R2: the value of a leading assignment (the parse moves it out of args)
    for _name, value in seg.assignments:
        for word in _variants(value, readings):
            _collect_both(found, word, where, home, origins, (value, producer))
    inner_segments: tuple[Segment, ...] = ()
    if string:
        inner = parse(string, seg.where)
        if not inner.opaque:
            inner_segments = inner.segments
            for nested in inner_segments:
                found.extend(_segment_targets(nested, home, depth=1, origins=origins))
    return _dedupe(found)


def _collect_both(
    found: list[str], value: str, where: str, home: str,
    origins: dict | None = None, typed: tuple[str, str] | None = None,
) -> None:
    """One R2 value read both ways: as the ``file:`` address it names, and as
    itself — the address replaces no value's own reading (finding
    STACK-agents-reviewers-1)."""
    address = _address_or_none(value)
    if address:
        _collect_text(found, address, where, home, origins, typed)
    _collect_text(found, value, where, home, origins, typed)


def _word_readings(seg: Segment) -> list[dict]:
    """The readings of a segment's words through the names the command itself
    assigned literals to: the write reader's own readings, bounded as the
    write side bounds them (ORCH-616, ORCH-746) — one dict a reading, and
    none where the parse threaded no names, where the typed word stands
    alone as today (ORCH-625). The names of several literals are picked
    from the arguments, the redirect targets and the leading assignment
    values (finding co-final-product-304-C1-5): a value that goes through a
    name of several literals is read at every one of them, not at the first
    alone."""
    held = _held(seg)
    if not held:
        return []
    return _readings(dataclasses.replace(
        seg, args=(*seg.args, *(value for _name, value in seg.assignments))
    ), held)


def _variants(text: str, readings: list[dict]) -> list[str]:
    """One candidate text as typed, then as each reading resolves it: a
    reading resolves a word only where every ``$NAME``/``${NAME}`` in it is
    a name the reading carries (ORCH-625) — a word a reference stays
    unknown in, a substitution, a backtick, resolves to nothing new and is
    left out as today. A reference's name ends where a shell ends it, so a
    reading answers for the shorter spellings too, where one resolves
    (ORCH-2115). The typed text is read first and always, so the reader's
    paths only grow."""
    if not readings or "$" not in text:
        return [text]
    words = [text]
    for resolved in _each_reading(text, readings):
        if resolved is not None:
            words.append(resolved)
    return words


#: The eight device names the reader exempts, one home (findings
#: WR-agents-reviewers-1, STACK-agents-reviewers-1,
#: widen-agents-reviewers-r4-C2-1): a candidate text spelled exactly as one
#: of them is dropped where the word is read, before ``~``, the working
#: directory, a glob or :func:`os.path.abspath` is applied to it. Every
#: other spelling — a normalised, merged, expanded or climbed form — is read
#: and classed as any path is; a descriptor above 2 is no device name.
_DEVICES = (
    "/dev/null",
    "/dev/stdin",
    "/dev/stdout",
    "/dev/stderr",
    "/dev/tty",
    "/dev/fd/0",
    "/dev/fd/1",
    "/dev/fd/2",
)


def _collect_text(
    found: list[str], text: str, where: str, home: str,
    origins: dict | None = None, typed: tuple[str, str] | None = None,
) -> None:
    """One candidate text through S1's filters: dropped when empty, an option,
    an expansion or a backtick word; ``~`` takes ``home``; a relative word
    takes ``where``; a glob word expands, sorted, capped. An exemption is
    decided for one word, at its exact spelling: a text that is one of
    :data:`_DEVICES` exactly is dropped before anything normalises it
    (finding STACK-agents-reviewers-1). Every path answered is set in
    ``origins`` under the pair ``(typed word, segment text)`` it was produced
    from, first speller winning, for the rule's Why (ORCH-1645)."""
    if text in _DEVICES:
        return
    if not text or text.startswith("-"):
        return
    if "$" in text or "`" in text:
        return
    if text.startswith("~"):
        # "~" and "~/x" take home; "~user" is not read (5.1)
        if not home:
            return
        if text == "~":
            text = home
        elif text.startswith("~/"):
            text = os.path.join(home, text[2:])
        else:
            return
    absolute = text if text.startswith("/") else (
        os.path.join(where, text) if where else ""
    )
    if not absolute:
        return
    if any(mark in absolute for mark in _GLOB_MARKS):
        try:
            hits = _glob.glob(absolute)
        except Exception:
            return
        kept = sorted(hits)[:_MAX_EXPANDED]
        found.extend(kept)
        if origins is not None:
            for hit in kept:
                origins.setdefault(hit, typed or ("", ""))
        return
    path = os.path.abspath(absolute)
    found.append(path)
    if origins is not None:
        origins.setdefault(path, typed or ("", ""))


def _each_reading(text: str, readings: list[dict]):
    """Every reading of the text the call's readings hold, each taken once:
    the readings :func:`writes._scan_readings` gives a reading dict, chained
    over the call's own (ORCH-2115). A text the threading does not resolve
    in a reading yields nothing for that reading."""
    for reading in readings:
        yield from _scan_readings(text, reading)


#: The stream names the command's own redirects decide the reading of,
#: mapped to the descriptor each spells (finding widen-agents-reviewers-r5-C1-1,
#: the ruling of the sixth round): each is an alias of a descriptor, and a
#: descriptor is pointed at a file only by a redirect of the command itself.
#: Four rounds each read one more form of what sh then did and each
#: confirmation found a form read otherwise, so no model of sh's descriptor
#: table stands behind the answer: the rule over-approximates on the whole
#: command instead — a stream name anywhere in it makes every path any of its
#: redirects opens a read target. ``/dev/null`` and ``/dev/tty`` are no
#: stream of a descriptor and stay exempt as :data:`_DEVICES` exempt them.
_STREAM_DESCRIPTORS = {
    "/dev/stdin": 0,
    "/dev/fd/0": 0,
    "/dev/stdout": 1,
    "/dev/fd/1": 1,
    "/dev/stderr": 2,
    "/dev/fd/2": 2,
    # A descriptor the command opens by its own redirect is read back by its
    # /dev/fd/N name — `3>> x` beside a word /dev/fd/3 reads x (ORCH-878's
    # seventh form, the crafted spelling of a stream name read back after a
    # redirect; the single-digit spellings, as sh writes them)
    "/dev/fd/3": 3,
    "/dev/fd/4": 4,
    "/dev/fd/5": 5,
    "/dev/fd/6": 6,
    "/dev/fd/7": 7,
    "/dev/fd/8": 8,
    "/dev/fd/9": 9,
}


def _redirect_opens(op: str, target: str) -> bool:
    """Whether the redirect ``op`` with its ``target`` opens a path (finding
    widen-agents-reviewers-r5-C1-1, the ruling of the sixth round): the
    input forms ``<`` and ``<>``, the output forms ``>``, ``>>``, ``>|``,
    ``&>`` and ``&>>``, whatever descriptor each carries — and ``>&word``,
    whose ``word`` opens for writing when it is no number and no ``-``. A
    duplication (``n>&m``, ``n<&m``) has a descriptor for a target and opens
    no path; a here-document (``<<``, ``<<<``, ``<<-``) opens none either."""
    base = op.lstrip("0123456789")
    if base in ("<", "<>", ">", ">>", ">|", "&>", "&>>"):
        return True
    if base == ">&":
        return not (target.isdigit() or target == "-")
    return False


def _call_world(call: tuple[Segment, ...] | None) -> list[tuple[Segment, int]]:
    """The segments of one command line whose words and redirects the reader
    sees, each with its depth: the line's own — an ``exec`` segment's among
    them, a segment with no program of its own (a compound command's closer,
    which carries the redirects written after ``done``, ``fi``, ``esac`` or a
    subshell's ``)``) among them — and what each runs inside itself at every
    depth the parse read, the walk of ``rules/read_walls.py::_walked``: a
    shell string's segments, a subshell's interior and the body of a
    here-document fed to a shell, so a stream name reads the redirect of
    every segment a direct read of it is judged beside (finding
    widen-agents-reviewers-r5-C1-1, the close-out's rider). A segment the
    parse gave no interior to keeps its shell string entered one level, as
    the walk read it before the rider; a string the parse could not enter
    yields no segments and adds none."""
    world: list[tuple[Segment, int]] = []
    _enter_segments(tuple(call or ()), 0, world)
    return world


def _enter_segments(
    segments: tuple[Segment, ...], depth: int, world: list[tuple[Segment, int]]
) -> None:
    """One :func:`_call_world` walk, depth first along the parse's own tree:
    a segment, then what it runs inside itself, each inner level at the depth
    it sits at (finding widen-agents-reviewers-r5-C1-1). A segment the parse
    gave no interior to — a caller's own, built by hand, among them, and the
    level at the parse's own cutoff :data:`vsdd.hooks.shell.INNER_DEPTH` —
    has its shell string entered one level (finding co-final-product-30-C2-1):
    at the top the walk carries on recursively along what the string parses
    to; deeper in, one level only, exactly as the direct read's R5
    (:func:`_segment_targets`, which re-parses the shell string of every
    segment the wall's walk yields) reads the same string, so the stream
    question reads as deep as the direct read and no deeper."""
    for segment in segments:
        world.append((segment, depth))
        if segment.inner:
            _enter_segments(segment.inner, depth + 1, world)
        elif (
            segment.program
            and os.path.basename(segment.program) in HEREDOC_SHELL_READERS
        ):
            # a segment the parse gave no interior to — a caller's own, built
            # by hand, among them — has its shell string entered one level,
            # as the walk read it before the close-out's rider
            string = shell_command_string(segment.args)
            if not string:
                continue
            inner = parse(string, segment.where)
            if inner.opaque:
                continue
            if depth == 0:
                _enter_segments(inner.segments, depth + 1, world)
            else:
                world.extend((nested, depth + 1) for nested in inner.segments)


def stream_redirect_targets(
    call: tuple[Segment, ...] | None, home: str = "", origins: dict | None = None
) -> tuple[str, ...]:
    """The paths the command reads through its redirects when any segment of
    it names a stream (the ruling of the sixth round on finding
    widen-agents-reviewers-r5-C1-1): a stream name at any position the
    reader reads — a word, an input redirect's target, the value of an
    assignment, of ``x=value`` and of ``--name=value``, a ``file:`` address —
    in any segment of the call, with or without a program, at every depth
    the parse read, makes every path any redirect of the command opens a
    read target: the world of :func:`_call_world`, every operator that opens
    a path, whatever its descriptor. A duplication opens no path and adds
    nothing; with no path-opening redirect in the command the stream name
    stays exempt, as :func:`_collect_text` exempts it. Asked once for the
    whole command, not per segment: a stream name reads the redirects of
    every segment, whichever of them spells the name. A fault leaves as the
    exception it is, for the rule to answer ``rule_error`` — the recorded
    departure WR-walls-read-C2-2, as :func:`recursive_roots` answers: a
    wall's reader does not answer "no targets" when it faults, and the
    rule's page says any crash blocks (finding
    widen-agents-reviewers-r6-C2-2, the orchestrating session's ruling of
    2026-11-30)."""
    if origins is None:
        return tuple(_whole_call_stream_targets(call, home))
    return tuple(_whole_call_stream_targets(call, home, origins))


def _whole_call_stream_targets(
    call: tuple[Segment, ...] | None, home: str, origins: dict | None = None
) -> list[str]:
    world = _call_world(call)
    if not any(_segment_holds_stream(seg, depth) for seg, depth in world):
        return []
    found: list[str] = []
    for (segment, _depth), (candidates, unplaced) in zip(
        world, _candidate_placements(world)
    ):
        for redirect in segment.redirects:
            if not _redirect_opens(redirect.op, redirect.target):
                continue
            if unplaced:
                # ORCH-878, R1 of fix-walls-rule-C2-1: a segment the parse
                # gave no place to is judged at every candidate placement,
                # exactly as the wall judges that segment's own words — the
                # base answered the redirect at the payload's working
                # directory, a path no wall names.
                for where in candidates:
                    _collect_text(
                        found, redirect.target, where, home,
                        origins, (redirect.target, redirect.target),
                    )
            else:
                _collect_text(
                    found, redirect.target, segment.where, home,
                    origins, (redirect.target, redirect.target),
                )
    return found


#: The builtins whose move the reader's own tracking covers, as
#: rules/read_walls.py's walk tracks them (the one rule of
#: fix-walls-rule-C2-1).
_MOVE_TRACKING = ("cd", "pushd", "popd")


def _candidate_placements(
    world: list[tuple[Segment, int]],
) -> list[tuple[tuple[str, ...], bool]]:
    """The candidate placements of every segment of the world, in the walk's
    own order, as rules/read_walls.py::_walked computes them for the wall
    (the one rule of fix-walls-rule-C2-1, R1): a segment the parse placed is
    judged at its one placement; a segment it left with no ``where`` — after
    pushd, popd, ``cd -``, a bare cd or a cd the shell alone expands — is
    judged at every directory the command has been placed in or moved to,
    every ``where`` yielded so far and every literal target of a move since,
    each resolved at every one of them, the set only growing, for popd and
    ``cd -`` add nothing and take nothing away. The rule imports this module,
    so the bookkeeping is mirrored here, not imported; the seed the rule
    walks with is the payload's working directory, which the parse stamped on
    the segments' own ``where`` — save a compound's holder the parse stamped
    no ``where`` on (a subshell that holds a move), which the copy therefore
    leaves with no candidates where the walk starts from that seed; a holder
    carries no redirect of its own, its redirects riding on the closer, which
    is placed, so the stream question answers as the wall's. The world is a
    pre-order walk, so the state
    enters a deeper level along the segment that runs it and is restored when
    the walk rises above it, as the rule's own recursion copies it. A move
    whose target is not a literal leaves the candidates wanting; the
    wanting-candidates verdict is the rule's own, taken on the segment's
    direct reads beside these targets (R2)."""
    answers: list[tuple[tuple[str, ...], bool]] = []
    index = 0
    count = len(world)

    def walk(depth: int, placed: list[str], moves: list[str]) -> None:
        nonlocal index
        here = list(placed)
        ours = list(moves)
        while index < count:
            segment, level = world[index]
            if level < depth:
                return
            unplaced = not segment.where
            candidates: tuple[str, ...] = ()
            if unplaced:
                seen: dict[str, None] = {}
                for one in here + ours:
                    if one:
                        seen.setdefault(one, None)
                candidates = tuple(seen)
            answers.append((candidates, unplaced))
            if segment.where and segment.where not in here:
                here.append(segment.where)
            if segment.program in _MOVE_TRACKING:
                _move_candidates(segment.args, here, ours)
            index += 1
            if index < count and world[index][1] == level + 1:
                walk(level + 1, here, ours)

    walk(0, [], [])
    return answers


def _move_candidates(args: tuple[str, ...], placed: list[str], moves: list[str]) -> None:
    """The candidate placements a move adds, as the wall's walk adds them
    (fix-walls-rule-C2-1, R1): the literal directories the move's first word
    names, resolved at every candidate — the placed directories and each
    recorded target — every one that exists joining the set."""
    word = args[0] if args else ""
    if not word:
        return
    for base in list(placed) + list(moves):
        text = word if os.path.isabs(word) else os.path.join(base, word)
        if os.path.isdir(text):
            resolved = os.path.abspath(text)
            if resolved not in moves:
                moves.append(resolved)


def _segment_holds_stream(seg: Segment, depth: int) -> bool:
    """Whether the candidate texts of one segment — the positions
    :func:`_segment_targets` reads — spell a stream name of
    :data:`_STREAM_DESCRIPTORS` exactly."""
    for redirect in seg.redirects:
        base = redirect.op.lstrip("0123456789")
        if base in ("<", "<>") and redirect.target in _STREAM_DESCRIPTORS:
            return True
    if not seg.program:
        return False
    args = seg.args
    string = ""
    if depth == 0 and os.path.basename(seg.program) in HEREDOC_SHELL_READERS:
        string = shell_command_string(args) or ""
    code_string = ""
    if not string and os.path.basename(seg.program) in _CODE_INTERPRETERS:
        code_string = shell_command_string(args) or ""
    for arg in args:
        if arg and arg == string:
            continue
        if arg and arg == code_string:
            continue
        if arg in _STREAM_DESCRIPTORS:
            return True
        if _address_or_none(arg) in _STREAM_DESCRIPTORS:
            return True
        if "=" in arg and not arg.startswith("-"):
            name, _sep, value = arg.partition("=")
            if name and value and _value_holds_stream(value):
                return True
        elif arg.startswith("--") and "=" in arg:
            _sep, _eq, value = arg.partition("=")
            if value and _value_holds_stream(value):
                return True
    for _name, value in seg.assignments:
        if _value_holds_stream(value):
            return True
    return False


def _value_holds_stream(value: str) -> bool:
    """One ``x=value`` value, read both ways as :func:`_collect_both` reads
    it: the address it names and itself."""
    return value in _STREAM_DESCRIPTORS or (
        _address_or_none(value) in _STREAM_DESCRIPTORS
    )


def _dedupe(paths: list[str]) -> list[str]:
    kept: list[str] = []
    for path in paths:
        if path not in kept:
            kept.append(path)
    return kept


def _address_or_none(text: str) -> str | None:
    try:
        return file_address(text)
    except AddressUnreadable:
        return None


# --- recursive readers (D13) ----------------------------------------------------


def recursive_roots(seg: Segment, home: str = "") -> tuple[str, ...]:
    """The roots a recursive reader walks: ``()`` unless the segment's program
    is one (D13). The roots are the ones the typed words alone give — the
    existing directories among the targets read with no name resolved, or the
    segment's ``where`` when they hold none, the base's answer — and, beside
    them, the existing directories the names add: a resolution adds read
    targets and adds roots, and the roots the typed words give are never
    dropped (ORCH-1643). No fault is answered ``()``: every fault leaves as a
    ``rule_error`` (finding WR-walls-read-C2-2), which is what T29 holds."""
    if not _is_recursive(seg):
        return ()
    typed = _segment_targets(seg, home, depth=0, resolve=False)
    directories = [t for t in typed if os.path.isdir(t)]
    if directories:
        roots = _dedupe(directories)
    else:
        roots = [seg.where] if seg.where else []
    for target in _segment_targets(seg, home, depth=0):
        if os.path.isdir(target) and target not in roots:
            roots.append(target)
    return tuple(roots)


#: The long options of grep that neighbour the recursion flags an
#: abbreviated form may stand for (man grep): an abbreviation ambiguous
#: against one of these is refused by grep itself, so it names no recursion.
#: Bound to the letter neighbours of the targets ``--directories``,
#: ``--dereference-recursive`` and ``--recursive`` — the d and r words among
#: the man page's long options.
_GREP_LONG_NEIGHBOURS = (
    "--devices",
    "--directories",
    "--dereference-recursive",
    "--recursive",
    "--regexp",
)


def _unambiguous_long(head: str, long_flag: str) -> bool:
    """Whether ``head`` (``--x…``) is an unambiguous abbreviation of
    ``long_flag``, GNU getopt's rule: a prefix at least one letter past the
    dashes that prefixes no neighbouring long option of grep
    (:data:`_GREP_LONG_NEIGHBOURS`) — ``--dir`` abbreviates
    ``--directories``, ``--rec`` abbreviates ``--recursive``, and ``--d``
    and ``--r`` stand for two neighbours each and abbreviate none."""
    if not long_flag.startswith(head) or len(head) <= len("--"):
        return False
    return not any(
        other != long_flag and other.startswith(head)
        for other in _GREP_LONG_NEIGHBOURS
    )


def _greps_recursion_value(value: str) -> bool:
    """Whether the value of grep's ``-d`` / ``--directories`` names recursion
    (finding ORCH-945): ``recurse`` or an unambiguous prefix of it — ``rec``,
    ``recu``, ``recur``, ``recurs`` — which GNU grep takes for the value;
    ``r`` and ``re`` are ambiguous against ``read``, ``RECURSE`` is no
    spelling of it, and every other word answers as the base reads it. The
    whole word ``dereference-recurse`` recurses too — ugrep's value, the
    grep the session's Bash tool really runs, which abbreviates it not at
    all (finding co-final-product-107-C1-2)."""
    if value == "dereference-recurse":
        return True
    return value.startswith("rec") and "recurse".startswith(value)


#: The short options of grep that take a value which may stand joined in
#: the cluster: GNU's eight, which ugrep takes too, and ugrep's -J, measured
#: (`grep -J2 x <folder>` does not recurse): a digit behind one is that
#: value and no depth (finding ORCH-1023).
_GREP_SHORT_VALUE = "ABCDdefmJ"


def _greps_depth_cluster(arg: str) -> bool:
    """Whether a short option or cluster holds the depth of the session's own
    grep — ugrep 7.8.4, which the session's bare word `grep` runs (measured
    by the orchestrating session on 2026-12-06): ``-1`` to ``-9`` turn its
    recursion on, so a digit 1 to 9 anywhere in the cluster that is not the
    joined value of an option that takes one reads as a recursion. ``-0`` is
    no depth, and a digit behind any other letter is read as a depth too,
    the reader's conservative reading (ugrep's ``-K``, ``-O``, ``-g``,
    ``-t``, ``-M`` and ``-N`` take values by its manual; none was measured
    with a digit joined — finding ORCH-1023)."""
    for letter in arg[1:]:
        if letter in _GREP_SHORT_VALUE:
            return False
        if letter in "123456789":
            return True
    return False


def _is_recursive(seg: Segment) -> bool:
    program = os.path.basename(seg.program) if seg.program else ""
    if program in _RECURSIVE_PROGRAMS:
        return True
    if program in ("grep", "egrep", "fgrep"):
        # grep's recursion in every spelling the page's `grep -r` means
        # (finding fix-walls-rule-C1-3): `-d recurse` and a cluster ending
        # in d with the value in the next word, `--directories=recurse`,
        # `--directories recurse`, and the unambiguous abbreviations of
        # --directories and the recursive long flags. The value recurses
        # when it is `recurse` or an unambiguous prefix of it — `rec`
        # through `recurs`, which GNU grep takes for the value; `r` and
        # `re` are ambiguous with `read` and answer as read (finding
        # ORCH-945). ugrep's whole word `dereference-recurse` recurses too
        # (finding co-final-product-107-C1-2; :func:`_greps_recursion_value`).
        # The session's own grep — the bare word `grep`, which runs the
        # Claude Code binary as ugrep 7.8.4 — recurses by its depth besides:
        # `--depth` (the whole word; ugrep takes no abbreviation) with a
        # value behind `=` or as the next word, and a digit 1 to 9 in a
        # short option or cluster that is not the joined value of an option
        # that takes one, is read as the same call with -r in the depth's
        # place is read (measured by the orchestrating session in its own
        # Bash tool on 2026-12-06; finding ORCH-1023). A digit behind any
        # other letter is read as a depth too — the reader's conservative
        # reading, as the base reads the letter r in every word. The depth
        # is read for every program whose name is grep: the bare word, and
        # also a path to grep or `command grep`, which may be GNU grep,
        # where -NUM is context — the conservative reading again, for a
        # path does not say which program it names (finding
        # co-final-product-137-C1-2). egrep and fgrep are the system's GNU
        # programs by name, where -NUM is context and a depth is no option:
        # they keep the reading of the base. The two long options
        # `--max-depth=<value>` and `--min-depth=<value>` are read as -r is
        # read at the same place, whatever the value — a value the program
        # refuses reads no file — while their blank form the program refuses
        # ("missing argument") and it names no recursion (measured by the
        # orchestrating session in its own Bash tool on 2026-12-07; finding
        # ORCH-1079).
        depth_read = program == "grep"  # every program whose name is grep
        expect_depth = False  # the value of --depth is next
        expect_value = False  # the value of -d / --directories is next
        for arg in seg.args:
            if expect_depth:
                expect_depth = False
                if arg != "0":
                    return True
                continue
            if expect_value:
                expect_value = False
                if _greps_recursion_value(arg):
                    return True
                # any other word falls through to the readings below, where
                # the base answered (finding co-final-product-42-C1-1): a
                # -r, -R or --recursive standing where -d's value would be
                # is a flag of the call all the same — the base read -r in
                # every word, and the wall only narrows
            if arg in _RECURSIVE_LONG_FLAGS:
                return True
            if arg.startswith("--"):
                head, eq, value = arg.partition("=")
                if depth_read and head in ("--depth", "--max-depth", "--min-depth"):
                    if not eq:
                        # the blank form: only --depth takes the value as the
                        # next word; --max-depth and --min-depth without a
                        # value behind = are refused by the program ("missing
                        # argument") and name no recursion (finding ORCH-1079)
                        if head == "--depth":
                            expect_depth = True
                        continue
                    if head == "--depth" and value == "0":
                        # --depth=0 reads the folder's own files alone: no
                        # recursion (finding ORCH-1023)
                        continue
                    # --depth=<value> (any value but 0) and --max-depth=
                    # <value> / --min-depth=<value>, WHATEVER the value — a
                    # value the program refuses reads no file, the careful
                    # way — answer what -r answers at the same place
                    # (finding ORCH-1079, measured 2026-12-07)
                    return True
                if _unambiguous_long(head, "--directories"):
                    if eq:
                        if _greps_recursion_value(value):
                            return True
                    else:
                        expect_value = True
                elif not eq and (
                    _unambiguous_long(arg, "--recursive")
                    or _unambiguous_long(arg, "--dereference-recursive")
                ):
                    return True
                continue
            if arg.startswith("-") and len(arg) > 1:
                if any(c in "rR" for c in arg[1:]):
                    return True
                if depth_read and _greps_depth_cluster(arg):
                    return True
                if arg[-1] == "d":
                    expect_value = True
        return False
    if program in ("ls",):
        wanted = "R"
        for arg in seg.args:
            if arg in _RECURSIVE_LONG_FLAGS:
                return True
            if arg.startswith("--"):
                continue
            if arg.startswith("-") and len(arg) > 1 and any(
                c in wanted for c in arg[1:]
            ):
                return True
        return False
    return False


# --- file: addresses (D9) ---------------------------------------------------------


_SCHEME_RE = re.compile(r"file:", re.IGNORECASE)

#: The characters of a word, one home for the set (finding WR-walls-read-14):
#: the letters, digits, underscore, dot and hyphen — and no ``+``. The
#: ``file:`` scheme match treats a neighbour of the scheme inside this set as
#: part of a word (``profile:edit`` is no address, finding WR-walls-read-9),
#: and read_walls bounds a B2 mention with the same set.
WORD_CHARACTERS = frozenset(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    "abcdefghijklmnopqrstuvwxyz"
    "0123456789_.-"
)

#: A ``file:`` scheme stands where a word character may not stand before it:
#: at the string's start or after a character outside :data:`WORD_CHARACTERS`.
_SCHEME_NEIGHBOURS = WORD_CHARACTERS

#: The characters a relative ``file:`` form may follow and still be an
#: address of the text: the string's start, whitespace and the quote and
#: bracket openings. After any other character — ``=``, ``?``, ``&`` — the
#: match is a fragment of another token's value (``?q=file:x``), no address.
_SCHEME_STARTS = frozenset(" \t\r\n'\"([{")


def _scheme_match(text: str):
    """The first ``file:`` in ``text`` that is a scheme: at the start of the
    string or after a character outside :data:`WORD_CHARACTERS` — the letters,
    digits and ``_``, ``.``, ``-`` (finding WR-walls-read-9)."""
    for match in _SCHEME_RE.finditer(text):
        before = text[match.start() - 1] if match.start() else ""
        if not before or before not in _SCHEME_NEIGHBOURS:
            return match
    return None


def file_address(text: str) -> str | None:
    """The absolute path a ``file:`` address in ``text`` names: ``file:``,
    ``file:/``, ``file://`` and ``file://localhost/`` in any case, at the
    start of the text or after a character outside :data:`WORD_CHARACTERS`.
    Escapes are decoded by :func:`cli.dispatch.decode_text`, the query and
    fragment cut. ``None`` when the text holds no address. Raises
    :class:`AddressUnreadable`: a host other than ``localhost``, a relative
    form, a bad escape."""
    if not isinstance(text, str):
        return None
    match = _scheme_match(text)
    if match is None:
        return None
    start = match.start()
    rest = text[match.end():]
    # optional // and an optional localhost host part, in any case
    if rest.startswith("//"):
        rest = rest[2:]
        host, _slash, tail = rest.partition("/")
        if host and host.lower() not in ("localhost",):
            raise AddressUnreadable(f"the file: address names the host {host!r}")
        rest = "/" + tail if tail or _slash else "/"
    elif not rest.startswith("/"):
        # file:<relative>: a relative form, refused when the scheme stands
        # where an argument would; a fragment inside another token's value
        # (?q=file:x) is no address (finding WR-walls-read-9)
        if start == 0 or text[start - 1] in _SCHEME_STARTS:
            raise AddressUnreadable(f"the file: address {text!r} is relative")
        return None
    path_part = rest
    for mark in ("?", "#"):
        index = path_part.find(mark)
        if index >= 0:
            path_part = path_part[:index]
    if not path_part.startswith("/"):
        raise AddressUnreadable(f"the file: address {text!r} is relative")
    try:
        from ..cli.dispatch import decode_text
    except ImportError:  # pragma: no cover - the package ships as one wheel
        decoded = path_part
    else:
        try:
            decoded = decode_text(path_part)
        except Exception as exc:
            raise AddressUnreadable(f"the file: address {text!r} is not readable: {exc}") from exc
    if not decoded.startswith("/"):
        raise AddressUnreadable(f"the file: address {text!r} is relative")
    return decoded


# --- the search root of Grep and Glob (D5) ----------------------------------------


def _search_base(tool_input: dict, cwd: str) -> str:
    """The base of a search: ``path`` as typed when given, else ``cwd`` —
    a relative ``path`` joined to ``cwd`` (the one reading for
    :func:`search_root` and :func:`glob_stem_path`)."""
    base = tool_input.get("path") if isinstance(tool_input, dict) else None
    base = base if isinstance(base, str) and base else (cwd or "")
    if base and not os.path.isabs(base):
        base = os.path.join(cwd or "", base)
    return base


#: The split of a ``Grep`` ``glob`` field the way the Grep tool itself splits
#: it (a code reading of the installed tool, recorded in
#: [[topic:hook-platform-facts]]): at runs of whitespace, then — a piece
#: holding both ``{`` and ``}`` kept whole — every other piece at ``,`,
#: empty pieces dropped, each piece its own ``--glob``. One reader for every
#: user of the field (finding fix-walls-read-r2-C1-2). The whitespace is
#: the ECMAScript WhiteSpace and LineTerminator set of the tool's
#: ``/\s+/``, written out: Python's ``\s`` is another set — U+FEFF is
#: ECMAScript whitespace and no Python one, and Python adds U+001C to
#: U+001F and U+0085, which ECMAScript's does not hold (finding
#: fix-walls-glob-r2-C1-2).
_WHITESPACE_RUN = re.compile(
    "[\\t\\n\\v\\f\\r \\u00a0\\u1680\\u2000-\\u200a"
    "\\u2028\\u2029\\u202f\\u205f\\u3000\\ufeff]+"
)


def split_glob_field(field: str) -> list[str]:
    """The ``--glob`` patterns one ``Grep`` ``glob`` field becomes: split at
    runs of whitespace; a piece holding both ``{`` and ``}`` kept whole;
    every other piece split at ``,``; empty pieces dropped (finding
    fix-walls-read-r2-C1-2)."""
    pieces: list[str] = []
    for chunk in _WHITESPACE_RUN.split(field):
        if not chunk:
            continue
        alternatives = [chunk] if ("{" in chunk and "}" in chunk) else chunk.split(",")
        pieces.extend(piece for piece in alternatives if piece)
    return pieces


def glob_stem_path(tool: str, tool_input: dict, cwd: str) -> tuple[str, str]:
    """The literal stem of a ``Grep`` ``glob`` — its components before the
    first wildcard, brace or backslash component — joined to ``path`` or
    ``cwd`` as typed, its lexical and physical form. The path the glob's
    prefix spells, which the rule judges beside the search root, one
    reading among the spellings the two spawns of rg give it (finding
    fix-walls-read-r2-C1-2). ``("", "")`` for a ``Glob`` (the
    pattern's prefix is the search root's own) and when the glob has no
    literal components. A field the tool splits into more than one piece has
    no one stem: each piece is its own ``--glob``, judged by the rule's Grep
    branch, and no piece confines the search (finding
    fix-walls-read-r2-C1-2), so the stem is read from a one-piece field
    alone."""
    if tool != "Grep":
        return "", ""
    pattern = tool_input.get("glob") if isinstance(tool_input, dict) else None
    if isinstance(pattern, str):
        pieces = split_glob_field(pattern)
        pattern = pieces[0] if len(pieces) == 1 else ""
    else:
        pattern = ""
    base = _search_base(tool_input, cwd)
    components = [part for part in pattern.split("/") if part]
    split = len(components)
    for index, part in enumerate(components):
        if any(mark in part for mark in _SEARCH_SPLIT_MARKS):
            split = index
            break
    prefix = components[:split]
    if not prefix:
        return "", ""
    typed = os.path.join(base, *prefix)
    return os.path.abspath(typed), os.path.realpath(typed)


def search_root(tool: str, tool_input: dict, cwd: str) -> tuple[str, str, str]:
    """The two forms of the search root E and the unjoined rest of the
    pattern (D5). The pattern is split at its first component that holds a
    wildcard character (``*``, ``?``, ``[`` or ``{``) or a backslash escape
    (finding WR-walls-read-C1-3); for a ``Glob`` the literal prefix is
    joined to the ``path`` (or ``cwd``) as typed — its ``.`` and ``..``
    components kept, nothing normalised — and an absolute ``Glob`` pattern
    is judged at itself, its prefix joined under the root it starts with,
    since a join that keeps the text as typed names the same absolute path
    whichever base it starts from (finding fix-walls-read-C2-2; a leading
    ``~`` is no mark: it joins as the literal name it spells, for only the
    shell reader expands a home). A ``Grep`` ``glob`` is no search root but
    the gitignore-style filter of the files below ``path`` or ``cwd`` —
    ripgrep's ``--glob`` — so an absolute glob keeps ``path`` or ``cwd``
    for its base, its leading ``/`` is dropped (finding
    fix-walls-read-r2-C1-1), and its literal prefix joins nothing: a glob
    that holds ``/`` is matched by ripgrep at the walked path, spelled by
    the spawn — inside the search directory with target ``.``, or from the
    session's directory with the absolute path — and the rule reads the
    spelling of the state directory each spawn matches at, by ripgrep's own
    strip (finding fix-walls-glob-r2-C2-1) — so E for a ``Grep`` stays
    ``path``
    or ``cwd`` and the
    glob field is judged, split the way the tool splits it, by the rule's
    Grep branch (finding
    fix-walls-read-r2-C1-2) — and the joined text is resolved whole by the
    operating system (finding WR-walls-read-C1-3): the first form is
    ``os.path.abspath`` of that text, the lexical one, the second is
    ``os.path.realpath`` of it, the physical one, where a ``..`` after a
    symlinked component binds to the link's target, as the write rule's
    ``paths.forms_of`` judges a typed path. The rule judges every form; any
    block wins. Only the pattern's own last component is left off when the
    whole pattern is literal: a trailing literal component names a path
    beside the searched directory (finding WR-walls-read-1) — a trailing
    ``.`` or ``..`` instead joins the prefix, for it names the searched
    directory itself, and the rest is empty (finding fix-walls-read-C1-2).
    Everything from the first wildcard component on is the rest, and any
    component of the rest that holds ``..`` — a bare one after a wildcard,
    ``**`` included, which matches zero components too, or one inside a
    brace or bracket alternative — is a climb the split cannot resolve: it
    stays in the rest, which the rule refuses (findings WR-walls-read-C1-3
    and WR-walls-read-C2-1)."""
    field = "pattern" if tool == "Glob" else "glob"
    pattern = tool_input.get(field) if isinstance(tool_input, dict) else None
    pattern = pattern if isinstance(pattern, str) else ""
    base = _search_base(tool_input, cwd)
    if tool == "Glob" and os.path.isabs(pattern):
        # an absolute Glob pattern's literal prefix replaces path or cwd:
        # joined as typed, an absolute prefix names itself whichever base
        # the join starts from, so a path field beside it is judged at that
        # one reading, any block winning (finding fix-walls-read-C2-2). A
        # Grep glob is a filter, not a search root: it keeps path or cwd,
        # and the leading '/' of an absolute glob is dropped — the split
        # below keeps the text as typed (finding fix-walls-read-r2-C1-1)
        base = os.sep
    components = [part for part in pattern.split("/") if part]
    # the split at the first wildcard component: the literal prefix before
    # it is joined to the base as typed (finding WR-walls-read-C1-3)
    split = len(components)
    for index, part in enumerate(components):
        if any(mark in part for mark in _SEARCH_SPLIT_MARKS):
            split = index
            break
    if split == len(components):
        # no wildcard component: the pattern's own last component is the
        # rest, the trailing literal component of D5 (finding WR-walls-read-1);
        # a trailing '.' or '..' names the searched directory itself, so it
        # joins the prefix and the rest is empty (finding fix-walls-read-C1-2)
        prefix = components[:-1] if components else []
        rest = components[-1] if components else ""
        if rest in (".", ".."):
            prefix = components
            rest = ""
    else:
        prefix = components[:split]
        rest = "/".join(components[split:])
    if tool == "Grep":
        # a Grep glob's literal prefix joins no search root (finding
        # fix-walls-read-r2-C1-2): the root ripgrep searches is path or
        # cwd, and a '/'-holding glob is matched at the walked path of the
        # spawn — inside the search directory, or by name from the
        # session's directory — so joining the
        # prefix would move the judged root
        # below a directory the glob's own text names — the glob field is
        # judged, split the way the tool splits it, by the rule's Grep
        # branch instead
        typed = base
    else:
        typed = os.path.join(base, *prefix) if prefix else base
    lexical = os.path.abspath(typed) if typed else ""
    # the physical form through the one derivation (finding
    # fix-walls-read-C1-3): the joined text as typed, its '..' binding to a
    # symlinked component's target
    from . import paths as _paths

    physical = _paths.physical_form(typed, cwd) if typed else None
    if physical is not None:
        physical = str(physical)
    else:
        physical = os.path.realpath(typed) if typed else ""
    return lexical, physical, rest


# --- the wall arithmetic (D3, D4, D14) ---------------------------------------------


def contains(outer: str, inner: str, classes: dict) -> bool:
    """Whether ``inner`` is nested in ``outer``: every glob of ``inner``
    begins with ``X/`` for a glob ``X/**`` of ``outer``."""
    outer_globs = _globs_of(outer, classes)
    inner_globs = _globs_of(inner, classes)
    if not outer_globs or not inner_globs:
        return False
    stems = [
        glob[: -len("/**")]
        for glob in outer_globs
        if glob.endswith("/**")
    ]
    if not stems:
        return False
    return any(
        all(inner_glob.startswith(stem + "/") for inner_glob in inner_globs)
        for stem in stems
    )


def _globs_of(name: str, classes: dict) -> list[str]:
    spec = classes.get(name) if isinstance(classes, dict) else None
    globs = spec.get("globs") if isinstance(spec, dict) else None
    return [str(glob) for glob in globs] if isinstance(globs, list) else []


def denied(names, deny, allow, classes) -> tuple[str, ...]:
    """The members of ``names`` in ``deny`` that no member of ``names`` in
    ``allow`` lifts (D4): an allowed class lifts the denial of a class it is
    nested in, never ``outside``."""
    kept: list[str] = []
    for cls in deny:
        if cls not in names:
            continue
        lifted = any(
            allowed in names and contains(cls, allowed, classes)
            for allowed in allow
        )
        if not lifted:
            kept.append(cls)
    return tuple(kept)


def prefixes(name: str, classes: dict) -> tuple[str, ...]:
    """Each shipped glob of the class, cut before its first component holding
    ``*``, ``?``, ``[`` or ``{`` — the literal path a mention of the class
    starts with (one derivation with :func:`glob_stem`, finding
    WR-walls-read-14)."""
    out: list[str] = []
    for glob in _globs_of(name, classes):
        text = glob_stem(glob)
        if text and text not in out:
            out.append(text)
    return tuple(out)


def denies_product(row, classes: dict) -> bool:
    """Whether the row denies a product class: a name of
    ``[_product].precedence`` in its ``read_deny`` (one derivation with
    :func:`is_product`, finding WR-walls-read-14)."""
    deny = row.get("read_deny", ()) if hasattr(row, "get") else ()
    return any(is_product(name, classes) for name in deny)


def is_product(name: str, classes: dict) -> bool:
    """Whether the class is one of the seven product classes: a name of
    ``[_product].precedence`` (finding WR-walls-read-14: the one derivation)."""
    product = classes.get("_product") if isinstance(classes, dict) else None
    precedence = product.get("precedence") if isinstance(product, dict) else None
    if not isinstance(precedence, (list, tuple)):
        return False
    return name in precedence


def has_globs(name: str, classes: dict) -> bool:
    """Whether the class ships globs (one derivation with :func:`_globs_of`,
    finding WR-walls-read-14)."""
    return bool(_globs_of(name, classes))


def glob_stem(glob: str) -> str:
    """The literal stem of one glob: its components before the first holding
    ``*``, ``?``, ``[`` or ``{`` (finding WR-walls-read-14: the one
    derivation)."""
    parts: list[str] = []
    for part in glob.split("/"):
        if any(mark in part for mark in _GLOB_MARKS + ("{",)):
            break
        parts.append(part)
    return "/".join(parts)


def denies_state(row, classes: dict) -> bool:
    """Whether the row denies a class whose globs live under the state
    directory — the item-75 denominator (through :func:`_globs_of`, the one
    derivation of the shipped globs, finding WR-walls-read-C2-2)."""
    deny = row.get("read_deny", ()) if hasattr(row, "get") else ()
    for name in deny:
        globs = _globs_of(name, classes)
        if any(str(glob).startswith(".factory/") for glob in globs):
            return True
    return False
