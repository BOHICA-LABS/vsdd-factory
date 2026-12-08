"""The paths one shell segment writes (plan rules.md 3.5).

:func:`write_targets` is the one reader the delivery-order rules share: the
paths a ``Bash`` segment would create, truncate or destroy, so ``tests-first``
judges ``sed -i`` like the edit it stands for. It returns absolute paths and
never raises; a target it cannot resolve is left out, because the gate behind
it (the green gate needs a red record and unchanged frozen files) still holds
for what was missed (decision D5). By decision ORCH-8 the rule blocks only
a write whose target it reads, in the plain forms an agent writes, and
passes what it cannot read: the green and red gates are the guarantee.

Words that expand at run time — a command substitution, a backtick, an
arithmetic, an operator form — name no guessable file and are left out; a
``$NAME``/``${NAME}`` to which the same command, earlier and at the same
shell level, assigned a literal is read as that literal, on the parse
:data:`thread_names` threads: each segment of ``ctx.command`` carries the
names in force on :class:`ThreadedSegment` (ORCH-616). Glob words (``*``,
``?`, ``[``) are expanded with :mod:`glob`, 200 paths at most. Relative paths
resolve against the segment's ``where``; a segment with an unknown ``where``
contributes only absolute spellings.
"""

from __future__ import annotations

import glob as _glob
import os
import re
from dataclasses import dataclass, replace

from . import gitcmd
from .shell import (
    HEREDOC_SHELL_READERS, Command, Segment, parse, shell_command_string,
)

__all__ = ["write_targets", "shell_command_targets", "inner_targets",
           "thread_names", "ThreadedSegment"]

_GLOB_MARKS = ("*", "?", "[")
_MAX_EXPANDED = 200

#: Programs whose non-option arguments the call writes into (or, for ``rm``,
#: destroys): the write-scope rule's check 4 list at slice depth (finding
#: WR-walls-write-F2-2 adds the installer and archiver forms). ``unlink``
#: deletes its operand and ``shred`` overwrites it in place — with ``-u`` it
#: removes it — so both are read wherever ``rm`` is (the finding ORCH-856).
_WHOLE_ARG_WRITERS = ("tee", "rm", "unlink", "shred", "touch", "truncate", "patch")

#: Options of the argument writers that take a separate value; the value is
#: never a path (``truncate -s 0``, ``sed -e 's,x,y,'``, ``touch -r ref``),
#: so it is dropped before the operands are read.
_VALUE_OPTIONS = {
    "truncate": ("-s", "--size"),
    "sed": ("-e", "--expression", "-f", "--file"),
    "perl": ("-e", "-E"),
    "touch": ("-r", "--reference", "-d", "--date", "-t"),
    "git": ("-s", "--source"),
    "shred": ("-n", "--iterations", "-s", "--size", "--random-source"),
}

#: Perl's short options that eat the rest of the word as their value
#: (``-Mmodule``, ``-Fpattern``, ``-Idir``), for the bundled-``-i`` reading.
_PERL_VALUE_LEADERS = frozenset("MFI")

#: The destination-directory options of ``cp`` and kin, long forms included:
#: ``-t <dir>``, ``--target-dir <dir>``, ``--target-dir=<dir>`` and
#: ``--target-directory`` in both spellings (S4R-rules-23).
_TARGET_DIR_OPTIONS = ("-t", "--target-dir", "--target-directory")


def write_targets(seg: Segment) -> tuple[str, ...]:
    """The absolute paths ``seg`` writes, in the order its words name them."""
    try:
        return tuple(_targets(seg))
    except Exception:  # a parse fault passes, never crashes the rule
        return ()


def shell_command_targets(seg: Segment) -> tuple[str, ...]:
    """The write targets of everything ``seg`` runs inside itself: the same
    reading :func:`inner_targets` gives, one object under two names (plan
    rules-order 3.3; the findings RO-6, WR-rules-order-5) — a subshell's, a
    substitution's and a command string's writes reach every rule that reads
    this. Never raises."""
    return inner_targets(seg)


def inner_targets(seg: Segment) -> tuple[str, ...]:
    """The write targets of every segment ``seg`` runs inside itself
    (plan rules-order 3.3; decision D2), depth first, ``()`` when it runs
    nothing inside or the interior was not read. Never raises."""
    try:
        return tuple(_inner_targets(seg))
    except Exception:
        return ()


# --- the names the command itself assigns (ORCH-616; ORCH-746) ------------------

#: The builtins whose ``NAME=<literal>`` word gives the name its value in the
#: shell that goes on: the value is in force behind the segment (ORCH-616).
#: A bare ``NAME`` after one of them changes no value.
_VALUE_SETTERS = ("export", "readonly", "declare", "typeset", "local")

#: The programs whose named operands take a value the reader cannot know:
#: the name holds no literal from there on (ORCH-616; ``readarray`` is
#: ``mapfile``'s other name).
_NAME_TAKERS = ("read", "unset", "mapfile", "getopts", "readarray")

#: The reserved words the parse keeps at the head of a segment's text: the
#: reader walks the constructs they open and close (ORCH-746).
_HEAD_WORDS = frozenset({"then", "else", "elif", "do", "if", "while", "until",
                         "{", "!", "time"})
_CLOSERS = frozenset({"fi", "done", "esac", "}"})

#: The option letters of a ``declare``-family call that only mark the name;
#: every other option changes how the value is read (a nameref, an integer,
#: an array).
_MARKER_OPTIONS = frozenset({"x", "r", "g"})

#: The bounds of the reading (ORCH-746): the readings of one segment's
#: words, the depth of calls followed, the made literals a name keeps
#: across its assignments (U2b) and the own growth of a name (U4): every
#: literal the command gives as typed text is kept, a made literal that is
#: not the name's own growth is kept like a typed one up to the readings'
#: count, and of the own growth a name keeps fifteen in the order the walk
#: meets them beside the newest one.
_MAX_VALUES = 16
_MAX_READINGS = 32
_MAX_CALLS = 4

#: The longest a path can be (U1): Linux's PATH_MAX, the larger of the
#: platforms'. A literal the reader MAKES that would be longer is not
#: built — the lengths are added before the texts are joined — because the
#: kernel refuses a path that long and no write reaches it; a literal the
#: command gives as typed text is kept whatever its length.
_PATH_MAX = 4096

#: The key under which a state carries the names the command made readonly:
#: an assignment to one of them fails and the value stands (ORCH-746).
_FROZEN = "\0readonly"

#: The key a state carries once an assignment to a readonly name was met:
#: bash drops the rest of the line there, so what follows may not run.
_DOUBT = "\0doubt"

#: The key under which a state carries the names a declare-family call made
#: namerefs: an ``unset -n`` takes one of them, and everywhere else the name
#: keeps what stood (S6).
_NAMREF = "\0nameref"

_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")
_ASSIGNMENT_WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=")
_APPENDING = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)\+=(.*)\Z", re.S)
_PLAIN_INTEGER = re.compile(r"-?[0-9]+\Z")
_EXPANSION_ASSIGNMENT = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*):?=([^}]*)\}")
_ARITHMETIC_TARGET = re.compile(
    r"(?:\+\+|--)\s*([A-Za-z_][A-Za-z0-9_]*)"
    r"|([A-Za-z_][A-Za-z0-9_]*)\s*(?:\+\+|--|(?:[-+*/%&|^]|<<|>>)?=(?!=))")

#: A plain reference the reader resolves: ``$NAME`` and ``${NAME}`` — the
#: words arrive with their quotes read off, bare and double-quoted alike.
#: Anything else a ``$`` can start (a substitution, an arithmetic, an
#: operator form, a special parameter) matches neither arm (ORCH-616).
_REFERENCE = re.compile(r"\$(?:\{([A-Za-z_][A-Za-z0-9_]*)\}|([A-Za-z_][A-Za-z0-9_]*))")


@dataclass(frozen=True)
class ThreadedSegment(Segment):
    """One segment of the threaded parse: the parse's own segment with, in
    ``names``, the name/value pairs the command itself gave as literals
    before it, for the names the segment's words mention — one pair for
    every literal a name may hold when the words are expanded, a name
    standing in as many pairs as it has literals (ORCH-616, ORCH-746). In
    ``placements``, the candidate directories an unplaced segment's targets
    are judged at beside the working directory (ORCH-879), empty for a
    segment with a place of its own; in ``links``, the ``(landing, target)``
    pairs of the links an earlier segment of the same command makes — the
    landing where the link will stand, the target where a write through it
    lands, both normalised (ORCH-954). Every rule that walks
    ``ctx.command`` reads the same objects as today with the fields more."""

    names: tuple[tuple[str, str], ...] = ()
    placements: tuple[str, ...] = ()
    links: tuple[tuple[str, str], ...] = ()


def thread_names(command):
    """The command with the names threaded over the finished parse
    (ORCH-616), each name with EVERY literal it may hold at the use, over
    every way the shell may take through the command (ORCH-746).

    A plain assignment that surely runs at the level replaces what the name
    held; one that may not run — behind ``&&`` or ``||``, in a branch of an
    ``if``, in a loop's body, in a ``case``, as the last element of a
    pipeline — adds its literal and keeps what stood; one that runs
    elsewhere — an earlier element of a pipeline, a command sent to the
    background, a subshell — reaches nothing behind it. A called function's
    body is walked from the state at each call, and its plain assignments
    replace. A literal the command gives as typed text is never dropped, and
    of the literals the reader makes none is longer than a path can be
    (U1); a value that names one name once keeps every literal of that
    name, unless the assigned name already holds the readings' count of
    made literals: then the copy reads the first literal of its one name
    (R4a to R4d, P4); a value of several names is read in the readings'
    shape, an
    own-growth value crosses every literal the name holds while the name
    holds fewer than sixteen own-growth ones, and past the sixteen extends
    every literal the name holds by the value's first reading — the step
    of the name alone is unfitted as the append spelling is, one literal
    a held literal, no lineage dropped by either, while a sure own-growth
    step that names a second name is fitted (A09b) (X1, r5-C1-1) — and
    where the literals are
    fitted a name keeps thirty-one made literals that are not its own
    growth beside the newest one of its kind, thirty-two in all (U2b,
    X3); where two value sets of one name unite, the older side's
    duplicates are dropped first and the rest is fitted as one set, a
    figure that does not grow with a form's steps (U2b, X3,
    r4-C2-1, r7). A value the
    reader cannot know (a
    substitution, an arithmetic, an
    operator form, a tilde, an array) and a name a builtin takes replace
    what stood where they surely run and keep it where they may not;
    ``eval`` and ``source`` keep what stood; a name the command made
    readonly keeps its value. Never raises: a fault returns the command as
    given, and every rule reads it as it does today."""
    try:
        return _thread_command(command)
    except Exception:  # a threading fault passes, never crashes the rule
        return command


def _thread_command(command, names=None):
    level = _Level(command.segments, {})
    _run(level, 0, len(command.segments), dict(names or {}), ())
    return Command(text=command.text,
                   segments=_built(level, _Walk()),
                   opaque=command.opaque)


class _Level:
    """One shell level while it is walked: its segments, what each segment's
    words may be read against (united over every visit: a function's body is
    visited at each call), its interiors, the functions defined so far."""

    __slots__ = ("segments", "seen", "inner", "defined", "esac", "ends")

    def __init__(self, segments, defined):
        self.segments = segments
        self.seen = [None] * len(segments)
        self.inner = {}
        self.defined = defined
        last = -1
        esac = [False] * len(segments)
        for index in range(len(segments) - 1, -1, -1):
            if _rest(segments[index]) == "esac":
                last = index
            esac[index] = last >= 0
        # the parse drops a case's header: a segment that is not the level's
        # first and has no joiner begins an arm — or is what is left of a
        # construct the parse cut: from there to the next esac, or to the
        # level's end where none follows, nothing surely runs
        arm = False
        for index, segment in enumerate(segments):
            if (index and not segment.joiner and segment.text and not segment.text.startswith("{")
                    and segments[index - 1].text):
                arm = True
            if arm:
                esac[index] = True
            if _rest(segment) == "esac":
                arm = False
        # with a case's header the parse drops the reserved words that stood
        # before it in the same segment (``{ case``): a closer that finds no
        # opener says a construct began unseen — nothing before it surely ran
        # at the level
        open_kinds = []
        for index, segment in enumerate(segments):
            words, rest = _heads(segment)
            for word in words:
                if word in ("if", "while", "until", "{"):
                    open_kinds.append("loop" if word in ("while", "until") else word)
            if _loop_header(segment, rest) is not None:
                open_kinds.append("loop")
            if segment.program == "function" and "{" in segment.args[1:2]:
                open_kinds.append("{")  # a `function NAME {` header carries its own brace
                for kind in _header_opens(segment.args):
                    open_kinds.append(kind)  # the folded first statement's construct
            closer = _closer(segment, rest)
            wanted = {"fi": "if", "done": "loop", "}": "{"}.get(closer)
            if wanted:
                if open_kinds and open_kinds[-1] == wanted:
                    open_kinds.pop()
                else:
                    for position in range(index + 1):
                        esac[position] = True
        self.esac = esac
        self.ends = {}


def _built(level, walk):
    """Build the threaded segments of one level, the annotation walk fused
    in: the names a segment sees exist only here (``level.seen``), so the
    candidate placements and the links are annotated as the build goes, the
    segment's own place, move and link applied before its interior is
    walked and behind its own answer."""
    built = []
    for index, segment in enumerate(level.segments):
        held = level.seen[index] or {}
        placements, links = walk.annotate(segment, _literals(held))
        inner = segment.inner
        if index in level.inner:
            inner = _built(level.inner[index], walk)
        built.append(ThreadedSegment(
            text=segment.text,
            joiner=segment.joiner,
            assignments=segment.assignments,
            program=segment.program,
            args=segment.args,
            redirects=segment.redirects,
            where=segment.where,
            opaque=segment.opaque,
            inner=inner,
            names=tuple((name, text) for name, values in held.items()
                        if name != _FROZEN
                        for text in dict.fromkeys(head for head, _made in values)),
            placements=placements,
            links=links,
        ))
    return tuple(built)


def _literals(held):
    """``{name: (literal, ...)}`` of the pairs a threading state holds, the
    made markers dropped: the shape ``_readings`` and ``_expand`` read."""
    return {name: [head for head, _made in values]
            for name, values in held.items() if name != _FROZEN}


#: The moves whose literal target the walk reads: ``popd`` and ``cd -`` name
#: no directory, and a bare ``cd`` names the home only the shell expands
#: (the read wall's reading, fix-walls-rule-r2-C1-1).
_MOVE_BUILTINS = ("cd", "pushd")


class _Walk:
    """The annotation state of one threading pass: the directories the
    command has been placed in, the ones its moves resolve to at those
    places, and the ``(landing, target)`` pairs of the links its earlier
    segments make. The walk mirrors the read wall's
    (rules/read_walls.py::_walked, the one rule of fix-walls-rule-C2-1, R1):
    the candidates are every directory the command has been placed in or
    moved to; ``popd`` and ``cd -`` add nothing and take nothing away."""

    __slots__ = ("placed", "moves", "links")

    def __init__(self):
        self.placed = []
        self.moves = []
        self.links = ()

    def annotate(self, segment, held):
        """The ``(placements, links)`` one segment's targets are read
        against, the state advanced past it: its own place joins the placed
        directories, its move the candidates, its link the overlay — each
        behind the answer, so a segment sees only what stands before it."""
        candidates: tuple = ()
        if not segment.where:
            seen: dict = {}
            for one in [*self.placed, *self.moves]:
                if one:
                    seen.setdefault(one, None)
            candidates = tuple(seen)
        annotated = self.links
        if segment.where and segment.where not in self.placed:
            self.placed.append(segment.where)
        if segment.program in _MOVE_BUILTINS:
            _grow_moves(segment, held, self.placed, self.moves)
        self.links = (*self.links, *_link_made(segment, held, candidates))
        return (candidates, annotated)


def _grow_moves(segment, held, placed, moves):
    """The candidate placements one move adds: the directory the move's
    first operand names — ``--`` and the option words of ``cd`` and
    ``pushd`` read past (ORCH-879) — expanded through the names the command
    gave, as the reader expands a write target, resolved at every candidate,
    each one that exists joining the set. ``cd -`` and a word the reader
    cannot read whole — a substitution, a tilde spelling, a stack rotation —
    names none, and ``pushd -n`` changes no directory (the read wall's
    R2 reading)."""
    word = _move_word(segment)
    if not word:
        return
    for reading in _readings(segment, held):
        name = _expand(word, reading)
        if not name or "$" in name or "`" in name:
            continue
        if name.startswith(("~", "-", "+")):
            continue
        for base in [*placed, *moves]:
            text = name if os.path.isabs(name) else os.path.join(base, name)
            if os.path.isdir(text):
                absolute = os.path.abspath(text)
                if absolute not in moves:
                    moves.append(absolute)


def _move_word(segment):
    """The move's first operand: ``--`` ends the options, the option words
    of ``cd`` and ``pushd`` (``-L``, ``-P``, ``-e``, ``-@``) are read past,
    and a lone ``-`` (``cd -``) is no directory. ``pushd -n`` pushes the
    name onto the stack alone: the shell keeps the directory it stands in
    (ORCH-879)."""
    if segment.program == "pushd" and any(arg == "-n" for arg in segment.args):
        return ""
    end = False
    for arg in segment.args:
        if not end:
            if arg == "--":
                end = True
                continue
            if arg.startswith("-") and len(arg) > 1:
                continue
            if arg == "-":
                continue
        return arg
    return ""


def _link_made(segment, held, candidates):
    """The ``(landing, target)`` pairs one segment makes links at
    (ORCH-954): ``ln`` — with ``-s`` a symbolic link, without it a hard one
    — ``link``, and ``cp`` with ``-l`` or ``-s``, in the one-link shapes:
    ``-t``'s directory with one source, or two operands, a destination that
    exists as a directory taking the source's base name beside it. The
    landing is read at the segment's place, or at every candidate placement
    of an unplaced segment; the target is where a write through the link
    lands: the source read at the segment's place for a hard link and for
    ``-r``, at the landing's directory otherwise. Every word is expanded
    through the names the command gave, as ``_read`` expands a target, and
    every pair is normalised with ``os.path.normpath``; a word in which one
    reference stays unknown — a glob among them — makes no entry, the
    doubtful case the write-scope page names beside its standing-link
    sentence."""
    program = os.path.basename(segment.program) if segment.program else ""
    if program not in ("ln", "link", "cp"):
        return ()
    args = list(segment.args)
    letters, longs = _option_letters(args)
    if program == "cp":
        if not ((letters & {"l", "s"}) or longs & {"link", "symbolic",
                                                   "symbolic-link"}):
            return ()
    symbolic = "s" in letters or bool(longs & {"symbolic", "symbolic-link"})
    relative = program != "cp" and ("r" in letters or "relative" in longs)
    to_dir = _option_value(args, _TARGET_DIR_OPTIONS)
    trimmed = _without_option_value(args, _TARGET_DIR_OPTIONS)
    places = tuple(candidates) or ((segment.where,) if segment.where else ())
    pairs: list[tuple[str, str]] = []
    for reading in _readings(segment, held):
        words = [_expand(word, reading) for word in trimmed]
        if any(not word or "$" in word or "`" in word for word in words):
            continue
        head = None
        if to_dir is not None:
            head = _expand(to_dir, reading)
            if not head or "$" in head or "`" in head:
                continue
        operands = _operands(words)
        if head is not None:
            if len(operands) != 1:
                continue  # a directory of several links: no one name is made
            shapes = [(operands[0],
                       os.path.join(head, os.path.basename(operands[0])))]
        elif len(operands) == 2:
            shapes = [(operands[0], operands[1])]
        else:
            continue
        for source, destination in shapes:
            if _unread_word(source) or _unread_word(destination):
                continue
            for place in places:
                landing = destination
                if to_dir is None and _is_dir(destination, place):
                    landing = os.path.join(destination, os.path.basename(source))
                landing = landing if os.path.isabs(landing) else (
                    os.path.join(place, landing) if place else "")
                if not landing:
                    continue
                base = place if (not symbolic or relative) else os.path.dirname(landing)
                target = source if os.path.isabs(source) else (
                    os.path.join(base, source) if base else "")
                if not target:
                    continue
                pair = (os.path.normpath(landing), os.path.normpath(target))
                if pair not in pairs:
                    pairs.append(pair)
    return tuple(pairs)


def _option_letters(args):
    """The short letters and the long names of a call's options: the flags a
    link maker reads its ``-s``, ``-r``, ``-l`` and their long spellings
    from."""
    letters: set = set()
    longs: set = set()
    for arg in args:
        if arg.startswith("--"):
            longs.add(arg[2:].split("=", 1)[0])
        elif arg.startswith("-") and len(arg) > 1:
            letters.update(arg[1:])
    return letters, longs


def _unread_word(word):
    """A word the reader cannot read whole: a substitution or a glob."""
    if "$" in word or "`" in word:
        return True
    return any(mark in word for mark in _GLOB_MARKS)


def _heads(segment):
    """The reserved words at the head of the segment's text, and what
    follows them. A subshell's segment carries its interior as its text: an
    opening word the interior closes itself (``( { a; } )``, ``( if a; then
    b; fi )``) is the interior's own; one it leaves open (``{ ( a ); ...``)
    is the level's, as ``then``, ``else``, ``elif`` and ``do`` are."""
    words = []
    rest = segment.text
    spare = None
    if segment.opaque and not segment.program and not segment.assignments and " " in rest:
        typed = rest.split()
        spare = {
            "{": typed.count("{") - typed.count("}"),
            "if": typed.count("if") - typed.count("fi"),
            "while": typed.count("while") + typed.count("until") - typed.count("done"),
        }
        spare["until"] = spare["while"]
    while rest:
        first, _, tail = rest.partition(" ")
        if first not in _HEAD_WORDS:
            break
        if spare is not None and first in spare:
            if spare[first] <= 0:
                break
            spare[first] -= 1
            if first in ("while", "until"):
                spare["while"] = spare["until"] = spare[first]
        words.append(first)
        rest = tail.lstrip()
    return words, rest


def _rest(segment):
    return _heads(segment)[1]


def _closer(segment, rest):
    if segment.program == "}" or rest == "}":
        return "}"
    return rest if rest in _CLOSERS and not segment.program else ""


def _join(*states):
    """The states united: a name holds every literal it holds in one of
    them, the own-growth ones bounded (S2, T2). Where the ways of a branch
    meet, the attributes are united as maybe, never carried last-wins (T3):
    a name made readonly on one way taken is maybe readonly behind the
    join, and a nameref holds only where every way taken made one — a way
    that made none counts as an empty set — so a maybe-nameref keeps what
    stood at ``unset -n``."""
    joined = {}
    for state in states:
        if not state:
            continue
        for name, values in state.items():
            if name == _NAMREF:
                continue  # the namerefs are intersected below (T3)
            if name.startswith("\0"):  # _FROZEN, _DOUBT: no literals
                # the union, the wall's side of the doubt
                joined[name] = tuple(dict.fromkeys(
                    (*joined.get(name, ()), *values)))
                continue
            before = joined.get(name)
            if before is None:
                joined[name] = values
            elif before != values:
                joined[name] = _unite(before, values)
    common = None
    for state in states:
        held = state.get(_NAMREF, ())
        common = tuple(held) if common is None else tuple(
            n for n in common if n in held)
    if common is not None:
        joined[_NAMREF] = common
    return joined


def _unite(values, more):
    """Two value sets of one name united, in the order the walk meets
    them: every literal once, the duplicates of the older side dropped
    first, the rest fitted by _fit as one set (U2b, U4, T2, X3). The fit
    is the flat one, so the newest made literal of the united set is the
    walk's last DISTINCT one: a walled literal the newer set holds is kept
    where the older set holds a duplicate of it, and the count a name
    holds never grows with a form's steps (r4-C2-1, ORCH-1039, r7).
    Named limits: the union fits an older copy past thirty-one made
    literals to its first thirty-one and its newest (B04, B09), and a
    union right after an unfitted step fits the own growth to fifteen
    beside the newest (A10, A13). A set united with nothing stays what it
    was, every literal of it (U3)."""
    if not values:
        return tuple(dict.fromkeys(more))
    if not more:
        return tuple(dict.fromkeys(values))
    return _fit((*values, *more))


def _fit(values):
    """The literals of one name, every literal once: a typed literal is
    never dropped — the united sides of a union hand their typed literals
    over, and they pass whole (r7); of the literals the reader makes, a
    name keeps thirty-one that are not its own growth and fifteen
    own-growth ones, each in the order the walk meets them, beside the
    newest one of its kind — thirty-two and sixteen in all (U2b, U4, X3)
    — the newest is the latest literal of that kind the walk met, so a
    walled literal past the count of one value survives the own growth
    that follows it. The kinds are strings: ``"t"`` typed, ``"m"`` made
    and not own growth, ``""`` own growth — every non-own kind truthy, as
    the pairs' readers assume."""
    out = []
    made = 0
    own = 0
    newest = {}
    for pair in dict.fromkeys(values):
        if pair[1] == "t":
            out.append(pair)
            continue
        if pair[1] == "m":
            if made < _MAX_READINGS - 1:
                out.append(pair)
                made += 1
                continue
        elif own < _MAX_VALUES - 1:
            out.append(pair)
            own += 1
            continue
        newest[pair[1]] = pair  # over the count: the newest of the kind is kept
    out.extend(newest.values())
    return tuple(dict.fromkeys(out))


def _typed(values):
    """The literals as ``(literal, kind)`` pairs, whatever came in: the
    pairs a segment carries keep their form (R11), and a literal the
    segment's own words stand for is typed (S2)."""
    if not values:
        return ()
    if isinstance(values[0], tuple):
        return tuple(values)
    return tuple((value, "t") for value in values)


def _header_opens(args):
    """The kinds a `function NAME {` header's folded first statement opens:
    the words after the ``{`` read by _heads' rule — a leading ``if``,
    ``while``, ``until`` or ``{`` opens its kind, a leading ``for`` or
    ``select`` opens a loop (S3). The folded statement's own words stay
    unread, as (R9) names."""
    opens = []
    for word in args[2:]:
        if word in ("if", "{"):
            opens.append(word)
        elif word in ("while", "until", "for", "select"):
            opens.append("loop")
        elif word in ("!", "time"):  # prefixes that open nothing
            continue
        else:
            break
    return opens


def _closing(segments, index, end):
    """The index of the ``}`` that closes the group the segment at ``index``
    opens, by depth; ``end`` when it is never closed."""
    depth = 0
    for position in range(index, end):
        segment = segments[position]
        words, rest = _heads(segment)
        depth += words.count("{")
        if position == index and segment.program == "function":
            depth += 1
            if "{" in segment.args[1:2]:
                depth += _header_opens(segment.args).count("{")  # a folded { opens its own }
        if _closer(segment, rest) == "}":
            depth -= 1
            if depth <= 0:
                return position
    return end


def _function_at(segments, index, end):
    """``(name, body start, body end)`` of a function definition opened at
    ``index`` — ``NAME`` ``()`` ``{ ... }`` or ``function NAME { ... }`` —
    the body's end past its matching ``}``; ``None`` when the shape is not
    one (ORCH-616, ORCH-746)."""
    head = segments[index]
    if head.program == "function" and head.args and _IDENTIFIER.fullmatch(head.args[0]):
        if "{" not in head.args[1:2]:
            return None
        return (head.args[0], index + 1, min(end, _closing(segments, index, end) + 1))
    if index + 2 >= end:
        return None
    parens = segments[index + 1]
    opener = segments[index + 2]
    if head.assignments or head.args or head.redirects:
        return None
    program = os.path.basename(head.program) if head.program else ""
    if not _IDENTIFIER.fullmatch(program):
        return None
    if (parens.text or parens.program or parens.assignments or parens.args
            or parens.redirects or not parens.opaque):
        return None
    if not opener.opaque or not opener.text.startswith("{"):
        return None
    return (program, index + 2, min(end, _closing(segments, index + 2, end) + 1))


def _run(level, start, end, state, calls, inherited=None, opens=()):
    """Walk ``segments[start:end]`` of the level in order from ``state``:
    every segment's words are noted with the literals in force before it,
    then its own effect is applied. Returns the state behind the range.
    ``inherited`` holds the names the enclosing calls declared local, each
    with the literals it stood for outside that declaration (C1-2).
    ``opens`` seeds the walk with the constructs the defining header's
    folded first statement opens, so a branch or body of it adds and keeps
    inside the called body (S3)."""
    segments = level.segments
    frames = []
    for kind in opens:
        frames.append({
            "kind": kind, "outer": dict(state), "left": [], "then": None,
            "else": False, "piped": False, "maybe": False, "name": None,
            "once": False,
        })
    returned = []
    shadowed = {} if calls else None
    index = start
    while index < end:
        segment = segments[index]
        words, rest = _heads(segment)
        following = segments[index + 1].joiner if index + 1 < end else ""
        for word in words:
            if word in ("if", "while", "until", "{"):
                frames.append({
                    "kind": "loop" if word in ("while", "until") else word,
                    "outer": dict(state), "left": [], "then": None, "else": False,
                    "piped": segment.joiner == "|",
                    "maybe": segment.joiner in ("&&", "||"),
                    "name": None, "once": False,
                })
            elif word == "then" and frames and frames[-1]["kind"] == "if":
                frames[-1]["then"] = dict(state)
            elif word in ("elif", "else") and frames and frames[-1]["kind"] == "if":
                frame = frames[-1]
                frame["left"].append(state)
                state = dict(frame["then"] if frame["then"] is not None else frame["outer"])
                frame["else"] = frame["else"] or word == "else"
            elif word == "do" and frames and frames[-1]["kind"] == "loop":
                frame = frames[-1]
                unrun = dict(state)  # the state where the body never runs
                if frame["name"]:
                    held = frame["outer"].get(frame["name"])
                    if held:
                        unrun[frame["name"]] = held  # the loop's name keeps what stood
                    else:
                        unrun.pop(frame["name"], None)
                    state[frame["name"]] = ()
                frame["then"] = unrun
        function = _function_at(segments, index, end)
        if function is not None:
            name, body, after = function
            level.defined[name] = (level, body, after)
            index = after
            continue
        header = _loop_header(segment, rest)
        if header is not None:
            name, once = header
            frames.append({
                "kind": "loop", "outer": dict(state), "left": [], "then": None,
                "else": False, "piped": segment.joiner == "|",
                "maybe": segment.joiner in ("&&", "||"), "name": name, "once": once,
            })
            if segment.program.startswith("(("):
                for match in _ARITHMETIC_TARGET.finditer(segment.program):
                    state[match.group(1) or match.group(2)] = ()
            _later_passes(level, index + 1, end, state)
            if name:
                state[name] = ()
        elif set(words) & {"while", "until"}:
            _later_passes(level, index + 1, end, state)
        _note(level, index, state)
        closer = _closer(segment, rest)
        if closer:
            frame = None
            wanted = {"fi": "if", "done": "loop", "}": "{"}.get(closer)
            if wanted and frames and frames[-1]["kind"] == wanted:
                frame = frames.pop()
            if frame is not None:
                if closer == "fi":
                    exits = [*frame["left"], state]
                    if not frame["else"]:
                        # the state behind the condition first: it is what the
                        # walk met before the branch, so _fit keeps the first
                        # sixteen own-growth literals in the walk's order (T2)
                        exits.insert(0, frame["then"] if frame["then"] is not None else frame["outer"])
                    state = _join(*exits)
                elif closer == "done":
                    exits = [*frame["left"], state]
                    if not frame["once"]:
                        exits.append(frame["then"] if frame["then"] is not None else frame["outer"])
                    state = _join(*exits)
                    if frame["name"] and frame["once"]:
                        state[frame["name"]] = ()
                if index + 1 < end or start == 0:
                    if following in ("|", "&"):
                        state = dict(frame["outer"])  # ran in a subshell: nothing reaches the level
                    elif frame["piped"] or frame["maybe"]:
                        state = _join(frame["outer"], state)
            index += 1
            continue
        if header is None:
            program = os.path.basename(segment.program) if segment.program else ""
            if program in ("break", "continue"):
                for frame in reversed(frames):
                    if frame["kind"] == "loop":
                        frame["left"].append(dict(state))
                        break
            elif program == "return" and calls:
                returned.append(dict(state))
            before = state
            elsewhere = following in ("|", "&")
            if not elsewhere:
                maybe = (segment.joiner in ("&&", "||", "|") or level.esac[index]
                         or _DOUBT in state)
                if maybe:
                    state = _join(before, _effect(level, segment, program, dict(state),
                                                  calls, shadowed, inherited))
                else:
                    state = _effect(level, segment, program, state, calls, shadowed, inherited)
        index += 1
    if returned:
        state = _join(state, *returned)
    if shadowed:
        # a name the body declared is the function's own from there: the caller
        # sees what the name held before the declaration (and, where the
        # declaration may not have run, what the body left)
        for name, outside in shadowed.items():
            state[name] = _unite(outside, state.get(name, ()))
    return state


def _note(level, index, state):
    """Note what the segment's words may be read against, and walk what it
    runs inside itself with the same: a shell interpreter's interior sees
    its own prefix assignments too — its command string and a here-document
    it reads as a script; a substitution in its words is expanded before the
    prefix takes effect (ORCH-616, ORCH-746)."""
    segment = level.segments[index]
    mentioned = {}
    for text in (segment.text, *segment.args, *(redirect.target for redirect in segment.redirects)):
        if "$" in text:
            for match in _REFERENCE.finditer(text):
                name = match.group(1) or match.group(2)
                values = state.get(name)
                if values:
                    mentioned[name] = values
    if mentioned:
        seen = level.seen[index]
        level.seen[index] = mentioned if seen is None else _join(seen, mentioned)
    if segment.inner is None:
        return
    inner = level.inner.get(index)
    if inner is None:
        inner = level.inner[index] = _Level(segment.inner, {})
    inner.defined = dict(level.defined)
    handed = dict(state)
    if os.path.basename(segment.program or "") in HEREDOC_SHELL_READERS:
        spans = any("$(" in word or "`" in word for word in segment.args)
        script = any(redirect.op.lstrip("0123456789").startswith("<<")
                     for redirect in segment.redirects)
        if script or not spans:
            handed = _hand_down(segment, state)
    _run(inner, 0, len(segment.inner), handed, ())


def _readonly_makers(level, start, end, depth=0, seen=None):
    """The names a body's own words make readonly (T4): a ``readonly`` call
    and a declare-family call given ``-r``, the options read up to the
    first name, and the names read as _applied marks them: every
    non-option word after the options, bare names among them (a bare
    ``declare -r X`` marks X as ``readonly X`` does). A call of a function
    the command defined is followed as _body_adds follows one (U8): the
    names its body makes readonly are the body's own, to the bound of the
    reading, each function once per depth."""
    made = []
    if seen is None:
        seen = set()
    for position in range(start, end):
        segment = level.segments[position]
        program = os.path.basename(segment.program) if segment.program else ""
        if program == "readonly":
            made.extend(word.partition("=")[0] for word in segment.args)
        elif program in ("declare", "typeset", "local"):
            minus, _plus = _sign_letters(segment.args)
            if "r" in minus:
                made.extend(word.partition("=")[0] for word in segment.args)
        elif program in level.defined and depth < _MAX_CALLS:
            marker = (program, _MAX_CALLS - depth)
            if marker not in seen:
                seen.add(marker)
                home, body, after = level.defined[program]
                made.extend(_readonly_makers(home, body, after, depth + 1, seen))
    return tuple(dict.fromkeys(name for name in made if _IDENTIFIER.fullmatch(name)))


def _later_passes(level, start, end, state):
    """A loop's body may run again: what it assigns behind a use is in force
    at that use on the next pass, so every literal the body gives a name is
    added before the body is walked (ORCH-746) — and what a function the
    body calls gives, calls followed to the bound of the reading, the walk
    ended by the depth bound and the memo of the calls it has taken
    (ORCH-819): added, never replacing. A readonly the body makes — in its
    own words or through a call (U8) — is in force on the next pass too
    (T4): the next pass's assignment to it adds and keeps what stood."""
    depth = 0
    for name in _readonly_makers(level, start, end):
        state[_FROZEN] = tuple(dict.fromkeys((*state.get(_FROZEN, ()), name)))
    for _round in (0, 1):
        for position in range(start, end):
            segment = level.segments[position]
            words, rest = _heads(segment)
            if set(words) & {"while", "until"} or _loop_header(segment, rest) is not None:
                depth += 1
            if _closer(segment, rest) == "done":
                if depth == 0:
                    break
                depth -= 1
                continue
            for name, values in (*_given(segment, state, level.defined, appends=False),
                                 *_body_adds(level, segment, state)):
                state[name] = _unite(state.get(name, ()), values)
        depth = 0


def _body_adds(level, segment, state, path=(), seen=None):
    """The literals a call of a function the command defined gives, walked
    as _called's bound branch walks a body past its bound: the body's own
    segments' gives, calls followed to the bound of the reading — the depth
    bound and the memo end every walk, so no path guard is needed beside
    them (r4-C1-4) — and past the bound the body's own literals still added
    (ORCH-819, (R10)). ``seen`` memoises the walk by the function and the
    depth left, so the walk stays linear in the calls."""
    program = os.path.basename(segment.program) if segment.program else ""
    if program not in level.defined:
        return
    if seen is None:
        seen = set()
    seen.add((program, _MAX_CALLS - len(path)))
    home, body, after = level.defined[program]
    beyond = len(path) >= _MAX_CALLS
    for position in range(body, after):
        inner = home.segments[position]
        for name, values in _given(inner, state, home.defined, appends=False):
            yield name, values
        inner_program = os.path.basename(inner.program) if inner.program else ""
        inner_key = (inner_program, _MAX_CALLS - len(path) - 1)
        if not beyond and inner_key not in seen:
            yield from _body_adds(home, inner, state, path + (program,), seen)


def _loop_header(segment, rest):
    """``(name, once)`` of a ``for``/``select`` header: the name the loop
    gives a value at every pass, and whether the body surely runs once — a
    list with a word that is no expansion. ``None`` when the segment is none."""
    args = segment.args
    if segment.program == "select" and rest.startswith("select"):
        return (args[0], False) if args and _IDENTIFIER.fullmatch(args[0]) else ("", False)
    if not rest.startswith("for ") or not segment.opaque:
        return None
    if segment.program.startswith("(("):
        return ("", False)
    if not _IDENTIFIER.fullmatch(segment.program or ""):
        return None
    words = args[1:] if args[:1] == ["in"] or args[:1] == ("in",) else ()
    once = any(word and "$" not in word and "`" not in word for word in words)
    return (segment.program, once)


def _effect(level, segment, program, state, calls, shadowed=None, inherited=None):
    """The state behind the segment when it runs at the level. A statement
    that assigns or takes a name the command made readonly fails: what stood
    stands, what the statement gives is added, and what follows it on its
    line may not run (ORCH-746)."""
    frozen = state.get(_FROZEN, ())
    if frozen and program not in level.defined:
        touched = {name for name, _value in _assigned_pairs(segment, level.defined)}
        touched.update(_taken_names(segment, program, state))
        touched.update(name for name, _default in _assigning_expansions(segment))
        appended = _APPENDING.fullmatch(segment.program or "") if not segment.args else None
        if appended:
            touched.add(appended.group(1))
        if touched & set(frozen):
            before = dict(state)
            state.pop(_FROZEN)  # the name may not be readonly on the way taken: the statement may run
            after = _applied(level, segment, program, state, calls, shadowed, inherited)
            joined = _join(before, after)
            joined[_DOUBT] = ("1",)
            return joined
    return _applied(level, segment, program, state, calls, shadowed, inherited)


def _applied(level, segment, program, state, calls, shadowed=None, inherited=None):
    """The state behind the segment when it runs at the level: the names it
    assigns hold what it gives them, the names a builtin takes hold no
    literal, a function the command defined is walked at its call."""
    frozen = state.get(_FROZEN, ())
    if program in level.defined:
        return _called(level, program, state, calls, shadowed, inherited)
    for name in _taken_names(segment, program, state):
        if name not in frozen:
            if program == "unset" and inherited and not (shadowed and name in shadowed):
                if name in inherited:
                    # `unset` of a name an enclosing call declared local: what
                    # the name held outside that declaration shows (C1-2)
                    state[name] = inherited[name]
                    continue
            state[name] = ()
    for name, default in _assigning_expansions(segment):
        if name not in frozen:  # it assigns only a name that is unset: what stood may stand, the default may too
            state[name] = _unite(state.get(name, ()), _values(default, state, name))
    appended = _APPENDING.fullmatch(segment.program or "") if not segment.args else None
    if appended and appended.group(1) not in frozen:
        state[appended.group(1)] = _appended(appended.group(1), appended.group(2), state)
        return state
    pairs = _assigned_pairs(segment, level.defined)
    if program in _VALUE_SETTERS:
        marked = {word.partition("=")[0] for word in segment.args
                  if not word.startswith("-") and not word.startswith("+")}
        # the options end at the call's first name (T4; bash 5.2.21 reads a
        # word after a name as another name, `-i' not a valid identifier')
        options, plus = _sign_letters(segment.args)
        if shadowed is not None and program in ("declare", "typeset", "local") and "g" not in options:
            for name in marked:
                if _IDENTIFIER.fullmatch(name) and name not in frozen:
                    shadowed[name] = tuple(dict.fromkeys(shadowed.get(name, ()) + state.get(name, ())))
                    if name not in {pair[0] for pair in pairs}:
                        state[name] = ()  # a bare local: unset in the body from here
        mutating = program in ("declare", "typeset", "local") and _mutating_options(segment.args)
        level_local = shadowed is None and program == "local"
        if program in ("declare", "typeset", "local") and marked:
            made = state.get(_NAMREF, ())
            if "n" in options:
                # only a call that gives the name a value makes a nameref the
                # reader may later take away: a bare `declare -n X` fails in
                # bash on a name that holds a value, and the name keeps it (T4)
                valued = {name for name, _value in pairs}
                made = tuple(dict.fromkeys(
                    (*made, *(name for name in marked
                              if _IDENTIFIER.fullmatch(name) and name in valued))))
            if "n" in plus:
                made = tuple(name for name in made if name not in marked)
            if made != state.get(_NAMREF, ()):
                state[_NAMREF] = made  # a name the command made (or cleared as) a nameref
        for name, value in pairs:
            if name in frozen:
                continue
            if level_local:
                # `local` fails outside a function: what stood stands, and the
                # literal the failed declaration gave is kept as maybe (C1-2, R7)
                state[name] = _unite(state.get(name, ()), _values(value, state, name))
            elif mutating:
                state[name] = ((value, "t"),) if _PLAIN_INTEGER.fullmatch(value) else ()
            else:
                state[name] = _values(value, state, name)
        if program == "readonly" or "r" in options:
            state[_FROZEN] = tuple(dict.fromkeys(frozen + tuple(
                name for name in marked if _IDENTIFIER.fullmatch(name))))
        return state
    if program:
        return state  # a prefix assignment: in force for its own command only
    for name, value in pairs:
        if name not in frozen:
            state[name] = _values(value, state, name)
    return state


def _called(level, name, state, calls, shadowed=None, inherited=None):
    """The state behind a call of a function the command defined: its body
    walked from the state at the call (ORCH-746). Past the bound of calls
    followed, the body's literals are added and what stood is kept. The
    chain of the enclosing calls' local declarations is handed down, so an
    ``unset`` in the callee reveals what the name held outside the
    declaration (C1-2)."""
    home, body, after = level.defined[name]
    if name in calls or len(calls) >= _MAX_CALLS:
        for position in range(body, after):
            for assigned, values in _given(home.segments[position], state, home.defined):
                state[assigned] = _unite(state.get(assigned, ()), values)
        return state
    handed_down = dict(inherited or {})
    if shadowed:
        for name, values in shadowed.items():
            # the chain of the enclosing declarations is united, never
            # replaced: under more than one enclosing `local` a name unset
            # may hold what any of the enclosing declarations or the global
            # gave it (C1-2, T4 fail-closed)
            handed_down[name] = _unite(handed_down.get(name, ()), values)
    opens = ()
    header = home.segments[body - 1] if body else None
    if header is not None and header.program == "function":
        opens = tuple(_header_opens(header.args))
    if "loop" in opens:
        # the folded first statement opens a loop: what the body assigns
        # behind a use is in force at that use on the next pass, as at a
        # walked loop header (r3-C1-2)
        _later_passes(home, body, after, state)
    return _run(home, body, after, state, calls + (name,), handed_down, opens)


def _given(segment, state, defined, appends=True):
    """``(name, literals)`` for every literal the segment may give a name,
    read against ``state``: a plain or a value-setting assignment, the
    default of an assigning expansion, an appending assignment (not for a
    loop's next pass: an append in a loop grows at every pass and is read
    for one — a named limit)."""
    given = []
    program = os.path.basename(segment.program) if segment.program else ""
    if not program or program in _VALUE_SETTERS:
        for name, value in _assigned_pairs(segment, defined):
            given.append((name, _values(value, state, name)))
    for name, default in _assigning_expansions(segment):
        given.append((name, _values(default, state, name)))
    appended = _APPENDING.fullmatch(segment.program or "") if appends and not segment.args else None
    if appended:
        given.append((appended.group(1),
                      _appended(appended.group(1), appended.group(2), state)))
    return [(name, values) for name, values in given if values]


def _appended(name, value, state):
    """The value an appending assignment gives: every literal the name
    holds with every reading of the value joined on, in the readings'
    shape; past the sixteen own-growth literals, every literal the name
    holds with the value's FIRST reading joined on — one literal a held
    literal, so nothing multiplies and no lineage is dropped by the step
    (U1, X1) — an appending assignment is the name's own growth, and no
    join is longer than a path can be."""
    heads = state.get(name, ())
    if not heads:
        return ()
    tails = _values(value, state)
    if not tails:
        return ()
    if sum(1 for _text, kind in heads if kind == "") >= _MAX_VALUES:
        joined = _cross([text for text, _kind in heads], [tails[0][0]])
    else:
        joined = _cross([text for text, _kind in heads],
                        [text for text, _kind in tails])
    return tuple((text, "") for text in dict.fromkeys(joined))


def _hand_down(segment, names):
    """The names what the segment runs inside itself sees: the names in
    force, with the segment's own assignments folded in. A ``\\0`` key
    carries the attribute it stands for as it stands — readonly, doubt,
    namerefs (fix-shell-variable-targets-r3-C1-3). A plain string table
    (``_held``'s, from the pairs a segment carries) is converted to
    ``(literal, kind)`` pairs here: the walk's values are always pairs
    (U5, r3-C2-2)."""
    handed = {name: values if name.startswith("\0") else _typed(values)
              for name, values in names.items()}
    for name, value in segment.assignments:
        handed[name] = _values(value, handed, name)
    return handed


def _taken_names(segment, program, state=None):
    """The names whose values the segment itself takes, so the reader cannot
    know them from the command text: ``read``/``readarray``/``mapfile``/
    ``getopts``/``unset`` (but an ``unset`` by sign and letter takes no
    variable for ``-f``, nothing with ``-f`` and ``-v`` together, and a name
    only it made a nameref for ``-n``, S6), ``let`` and
    an arithmetic command for the names they assign, ``printf -v``, and the
    bare names of a declare-family call given the nameref option (every
    other option keeps the value that stood — bash holds it, C1-2)."""
    taken = []
    args = segment.args
    if program in _NAME_TAKERS:
        namerefs = state.get(_NAMREF, ()) if state else ()
        names = _unset_variable_names(args, namerefs) if program == "unset" else args
        for word in names:
            name = word.partition("=")[0]
            if _IDENTIFIER.fullmatch(name):
                taken.append(name)
    elif program == "let" or program.startswith("(("):
        for word in (args if program == "let" else [segment.text]):
            for match in _ARITHMETIC_TARGET.finditer(word):
                taken.append(match.group(1) or match.group(2))
    elif program == "printf":
        following = False
        for word in args:
            if following:
                following = False
                if _IDENTIFIER.fullmatch(word):
                    taken.append(word)
            elif word == "-v":
                following = True
    elif program in ("declare", "typeset") and _nameref_options(args):
        for word in args:
            if word == "--" or word.startswith("-") or word.startswith("+"):
                continue
            if "=" in word:
                continue  # a NAME=<value> word: taken by the assignments
            if _IDENTIFIER.fullmatch(word):
                taken.append(word)
    return taken


def _sign_letters(args):
    """The minus and the plus option letters of a declare-family or
    ``unset`` call's words, by sign (S6): a minus letter sets an attribute
    and may change how a value is read, a plus letter clears one and the
    value is assigned as typed. Up to the first name or ``--`` — a
    declare-family call's options end at its first name (T4): bash reads a
    word after a name as another name, whatever letters it carries. A long
    option word is skipped."""
    minus, plus = set(), set()
    for word in args:
        if word == "--":
            break
        if word.startswith("--"):
            continue
        if word.startswith("-") and len(word) > 1:
            minus.update(word[1:])
        elif word.startswith("+") and len(word) > 1:
            plus.update(word[1:])
        else:
            break  # the first name ends the options (T4)
    return minus, plus


def _unset_variable_names(args, namerefs=()):
    """The words of an ``unset`` call that name what it takes, the options
    read by letter and sign (S6): ``-v`` and no option take the variables,
    ``-f`` takes a function and no variable, ``-f`` with ``-v`` together
    fails in bash and takes nothing, and ``-n`` takes only a name the
    command itself made a nameref — everywhere else the name keeps what
    stood (bash 5.2.21 on scratch names). Options are read up to the first
    name or ``--``."""
    minus = set()
    index = 0
    for word in args:
        if word == "--":
            index += 1
            break
        if word.startswith("-") and not word.startswith("--") and len(word) > 1:
            minus.update(word[1:])
            index += 1
        else:
            break
    if "f" in minus and "v" in minus:
        return []  # bash fails the call: nothing is taken
    if "f" in minus:
        return []  # -f: the names are function names, no variable is taken
    names = args[index:]
    if "n" in minus:
        # -n, with or without -v, in any order, joined or apart: a name that
        # is no nameref keeps what stood (bash 5.2.21 on scratch names, T4)
        return [name for name in names if name in namerefs]
    return names


def _mutating_options(args):
    """The option letters of a declare-family call beyond the ones that only
    mark the name: a nameref, an integer, an array, a field read. Read by
    sign (S6): a plus letter clears an attribute and the value is assigned
    as typed, so only a minus letter changes how the value is read."""
    minus, _plus = _sign_letters(args)
    return minus - _MARKER_OPTIONS


def _nameref_options(args):
    """Whether a ``declare``/``typeset`` call carries the nameref option
    ``-n``: a bare name it stands for points at another name, which the
    reader does not follow (C1-2). The option is read by letter and sign
    (S6): only a minus ``-n`` makes a nameref — ``declare +n X`` clears the
    attribute and keeps the value. An ``export -n`` un-exports and keeps
    the value, so it is no nameref either."""
    minus, _plus = _sign_letters(args)
    return "n" in minus


def _assigning_expansions(segment):
    """The ``(name, default)`` of every ``${N=...}``/``${N:=...}`` in the
    segment's own words: it assigns the default while it expands, when the
    name is unset."""
    if "${" not in segment.text:
        return ()
    return [(match.group(1), match.group(2)) for match in _EXPANSION_ASSIGNMENT.finditer(segment.text)]


def _assigned_pairs(segment, defined=()):
    """The ``(name, value)`` words the segment assigns: its own assignments
    first, then the ``NAME=<value>`` words of a value-setting builtin — when
    the command has not given that builtin's name to a function."""
    pairs = list(segment.assignments)
    program = os.path.basename(segment.program) if segment.program else ""
    if program in _VALUE_SETTERS and program not in defined:
        for word in segment.args:
            if word == "--" or word.startswith("-") or word.startswith("+"):
                continue
            if _ASSIGNMENT_WORD.match(word):
                name, _, value = word.partition("=")
                pairs.append((name, value))
    return pairs


def _joined(front, tail):
    """One literal the reader makes (U1): ``front`` and ``tail`` joined when
    the join is no longer than a path can be — the lengths are added before
    the texts are joined — and ``None`` when it would be longer: the kernel
    refuses a path that long, so no write reaches it. Every maker of a
    literal goes through this helper; a literal the command gave as typed
    text never does and is kept whatever its length."""
    if len(front) + len(tail) > _PATH_MAX:
        return None
    return front + tail


def _extended(outs, piece):
    """Every literal of ``outs`` with ``piece`` joined on, the too-long
    joins dropped where they are made (U1)."""
    out = []
    for front in outs:
        joined = _joined(front, piece)
        if joined is not None:
            out.append(joined)
    return out


def _values(value, names, name=None):
    """Every literal the value may be, as ``(literal, kind)`` pairs: the
    text the command gives as typed text is typed, a literal read out of
    names already known (``D=/d; F="$D/x"``) is made, and no made literal
    is longer than a path can be (U1). A made literal is the name's own
    growth only when the value's first reference is the name itself at the
    value's head (``X="$X..."``, ``X="${X}..."``) — an appending assignment
    is the other own growth — and, while the name holds fewer than sixteen
    own-growth literals, an own-growth value crosses every literal the name
    holds, the value's other names read in the readings' shape; past the
    sixteen it extends EVERY literal the name holds by the value's first
    reading — the step of the name alone is unfitted as the append spelling
    is, one literal a held literal, no lineage dropped by either, while a
    sure own-growth step that names a second name is fitted (A09b) — every
    other name it references at its first reading (U4, X1). A
    value that names one name once keeps every literal of that name until
    the assigned name already holds the readings' count of made literals,
    where the copy reads the first literal of its one name (U2b); a value
    that names
    several names, or one name more than once, is read in
    the readings' shape (every literal of each referenced name once, the
    others at their first), and only what passes the readings' count then
    is cut (U3) — the shape is a sum at the value, every referenced name
    giving its every literal whatever the assignment replaces, and what
    two value sets of one name unite is fitted as one set, the older
    side's duplicates dropped first (U2b, r7). ``()`` when
    the command gives the name a value the reader cannot know."""
    if not value or value.startswith("~"):
        return ()  # an empty or an array value; a tilde the shell would expand
    if "$" not in value and "`" not in value:
        return ((value, "t"),)
    if "`" in value:
        return ()
    own_head = False
    first_only = False
    if name is not None:
        head = _REFERENCE.match(value)
        own_head = head is not None and (head.group(1) or head.group(2)) == name
        # the counts across assignments (U2b, X1): past the sixteen own
        # growth of its own name, an own-growth step extends every literal
        # the name holds by the value's first reading, and past the
        # readings' count of made literals a value that is no own growth
        # reads the first literal of its one name — what an assignment
        # gives past the count is its first reading, nothing multiplies
        held_name = _typed(names.get(name) or ())
        if own_head:
            first_only = sum(1 for _text, kind in held_name if kind == "") >= _MAX_VALUES
        else:
            first_only = sum(1 for _text, kind in held_name if kind == "m") >= _MAX_READINGS
    outs = [""]
    cursor = 0
    size = len(value)
    copy = _single_reference(value)
    while cursor < size:
        dollar = value.find("$", cursor)
        if dollar < 0:
            outs = _extended(outs, value[cursor:])
            break
        if dollar > cursor:
            outs = _extended(outs, value[cursor:dollar])
        match = _REFERENCE.match(value, dollar)
        if match is None:
            return ()  # a substitution, an arithmetic, an operator, a special
        held = _typed(names.get(match.group(1) or match.group(2)) or ())
        if not held:
            return ()  # a name the reader cannot know: nothing resolves
        texts = [text for text, _kind in held]
        # every other name at its first reading; a copy's one name and the
        # name's own growth, every literal they hold — and past the readings'
        # count a copy's one name is cut to its first literal as well (X1)
        if first_only and not (
                own_head and (match.group(1) or match.group(2)) == name):
            texts = texts[:1]
        outs = _cross(outs, texts)
        cursor = match.end()
    kind = "" if own_head else "m"
    made = [(out, kind) for out in dict.fromkeys(outs)]
    if kind == "m" and copy and not first_only:
        # a copy cannot multiply: every literal of the one name named once.
        # The ``not first_only`` is redundant with the cut above — past the
        # count a copy's one reference is cut to its first literal, so both
        # branches return that one literal; kept for the tree's wording
        # (r7-C2-4)
        return tuple(made)
    if kind == "" and copy:
        # the name's own growth alone, ``$X`` or ``${X}`` the one name named
        # once: one literal a held literal, nothing to multiply — unfitted
        # as the append spelling is, so no lineage is dropped by the step
        # past the sixteen (X1, r5-C1-1)
        return tuple(made)
    return _fit(made)


def _single_reference(value):
    """Whether the value names one name, exactly once (a copy ``OUT="$A"``;
    U3): one reference in the whole value."""
    seen = 0
    cursor = 0
    while cursor < len(value):
        dollar = value.find("$", cursor)
        if dollar < 0:
            break
        match = _REFERENCE.match(value, dollar)
        if match is None:
            return False  # a substitution, an arithmetic, a special
        seen += 1
        cursor = match.end()
    return seen == 1


def _cross(outs, held):
    """``outs`` crossed with ``held``, bounded the way ``_readings`` bounds
    its readings: past the bound, every literal of each side is read once,
    the other side at its first (ORCH-746) — and no join is longer than a
    path can be (U1)."""
    if len(outs) * len(held) <= _MAX_VALUES:
        return [joined for out in outs for one in held
                for joined in (_joined(out, one),) if joined is not None]
    crossed = [joined for one in held
               for joined in (_joined(outs[0], one),) if joined is not None]
    crossed += [joined for out in outs[1:]
                for joined in (_joined(out, held[0]),) if joined is not None]
    return crossed


def _scan(text, names):
    """The text with every ``$NAME`` and ``${NAME}`` the table holds
    replaced by its value, or ``None`` when one reference stays unknown."""
    if "$" not in text and "`" not in text:
        return text
    out = []
    cursor = 0
    size = len(text)
    while cursor < size:
        char = text[cursor]
        if char == "`":
            return None
        if char != "$":
            out.append(char)
            cursor += 1
            continue
        match = _REFERENCE.match(text, cursor)
        if match is None:
            return None  # a substitution, an arithmetic, an operator, a special
        name = match.group(1) or match.group(2)
        value = names.get(name)
        if value is None:
            return None  # a name the reader cannot know: nothing resolves
        out.append(value)
        cursor = match.end()
    return "".join(out)


def _expand(word, names):
    """One word with its known names read in. A word in which one reference
    stays unknown is not resolved at all: the word stands as typed, and a
    remaining ``$`` leaves it out, as today (ORCH-616)."""
    resolved = _scan(word, names)
    return word if resolved is None else resolved


def _held(seg):
    """``{name: (literal, ...)}`` of the pairs the segment carries."""
    held = {}
    for name, value in getattr(seg, "names", ()) or ():
        held[name] = held.get(name, ()) + (value,)
    return held


def _readings(seg, held):
    """Every reading of the segment's words: one literal a name. Past the
    bound, every literal of every name is read once, the other names at
    their first."""
    several = [name for name, values in held.items() if len(values) > 1]
    reading = {name: values[0] for name, values in held.items()}
    if not several:
        return [reading]
    text = " ".join([*seg.args, *(redirect.target for redirect in seg.redirects)])
    several = [name for name in several if "$" + name in text or "${" + name + "}" in text]
    count = 1
    for name in several:
        count *= len(held[name])
    if count <= _MAX_READINGS:
        readings = [reading]
        for name in several:
            readings = [dict(one, **{name: value}) for one in readings for value in held[name]]
        return readings
    return [reading] + [dict(reading, **{name: value})
                        for name in several for value in held[name][1:]]


def _inner_targets(seg: Segment) -> list[str]:
    if seg.inner is None:
        return []
    found: list[str] = []
    for sub in seg.inner:
        found.extend(_targets(sub))
        found.extend(_inner_targets(sub))
        found.extend(_shell_command_targets(sub))
    return found


def _shell_command_targets(seg: Segment) -> list[str]:
    program = os.path.basename(seg.program) if seg.program else ""
    if program not in HEREDOC_SHELL_READERS:
        return []
    command_string = shell_command_string(list(seg.args))
    if not command_string:
        return []
    inner = parse(command_string, seg.where)
    if inner.opaque:
        return []  # the string is not a plain readable command: pass
    # The string is read with the names in force at the segment, its own
    # assignments among them: a prefix reaches the command string of its own
    # program (ORCH-616). A fault in the threading returns the unthreaded
    # parse, never an empty reading.
    try:
        threaded = _thread_command(inner, _hand_down(seg, _held(seg)))
    except Exception:
        threaded = inner
    found: list[str] = []
    for nested in threaded.segments:
        found.extend(write_targets(nested))
    return found

def _targets(seg: Segment) -> list[str]:
    """The segment's write targets: the reading as typed united with the
    reading through the names the command assigned, typed first — a
    resolution only adds targets, so no answer of any rule turns from
    refused to passed (ORCH-616, bound d). An unplaced segment's targets are
    read at every candidate placement (ORCH-879), and a write whose target
    is a name an earlier segment of the command makes a link at is read
    beside the name at the link's target (ORCH-954)."""
    held = _held(seg)
    readings = _readings(seg, held) if held else ()
    found: list[str] = []
    for at in _placements(seg):
        found.extend(_read(seg, {}, at))
        for reading in readings:
            found.extend(_read(seg, reading, at))
    found.extend(_linked(found, seg))
    return _clean(found)


def _placements(seg: Segment) -> tuple:
    """The places the segment's targets are read at: its own when the parse
    gave it one, else the candidate placements the threading gathered
    (ORCH-879), and the segment's own reading when no threading ran."""
    if seg.where:
        return (None,)
    threaded = getattr(seg, "placements", ())
    return tuple(threaded) if threaded else (None,)


def _linked(found: list[str], seg: Segment) -> list[str]:
    """The targets a write through a link the command itself makes reaches
    beside the name (ORCH-954): each later write target is resolved through
    the overlay by its longest landing prefix — a path at or beneath a
    landing, so every spelling of one place meets one entry — and the write
    is judged at the link's target as well, the path beneath the landing
    carried beneath the target. A call that acts on the link itself —
    ``rm``, ``unlink``, ``shred`` with ``-u``, ``git rm``, ``mv``'s source —
    meets an exact landing without the link's target; a path beneath a
    landing, a directory link, resolves for every call. A resolution only
    adds targets, so the wall only narrows."""
    links = getattr(seg, "links", ())
    if not links or not found:
        return []
    program = os.path.basename(seg.program) if seg.program else ""
    on_the_link_itself = (
        program in ("rm", "unlink", "mv", "git")
        or (program == "shred" and _shred_removes(seg.args))
    )
    out: list[str] = []
    for target in found:
        norm = os.path.normpath(target)
        best: tuple[str, str] | None = None
        for landing, pointed in links:
            if norm == landing or norm.startswith(landing + os.sep):
                if best is None or len(landing) > len(best[0]):
                    best = (landing, pointed)
        if best is None:
            continue
        beneath = norm[len(best[0]):].lstrip(os.sep)
        if not beneath and on_the_link_itself:
            continue
        out.append(os.path.normpath(os.path.join(best[1], beneath)) if beneath
                   else best[1])
    return out


def _shred_removes(args):
    """Whether a shred call carries the remove letter: ``-u``,
    ``--remove``, or a bundle that holds ``u`` (``-uzn3``)."""
    for arg in args:
        if arg == "-u" or arg.startswith("--remove"):
            return True
        if arg.startswith("-") and not arg.startswith("--") and "u" in arg[1:]:
            return True
    return False


def _read(seg: Segment, names, where=None) -> list[str]:
    """The write targets of ``seg``, its words read against ``names`` at
    ``where`` — the segment's own when no place is given."""
    found: list[str] = []
    where = where if where is not None else (seg.where or "")
    for redirect in seg.redirects:
        target = _redirect_target(redirect.op, _expand(redirect.target, names))
        if target:
            _add(found, target, where)
    args = [_expand(arg, names) for arg in seg.args]
    seg = replace(seg, args=tuple(args))
    # The program by its own name, wherever it is mounted: /usr/bin/git is
    # git for every rule that reads this (S4R-rules-7).
    program = os.path.basename(seg.program) if seg.program else ""
    if program == "dd":
        for arg in args:
            if arg.startswith("of="):
                _add(found, arg[3:], where)
        return _clean(found)
    if program == "curl":
        # ``-O``/``--remote-name`` are flags, not value-taking options: the
        # file they write is named after the URL and is no path the parse
        # guesses (the finding WR-rules-order-6).
        for name, value in _option_pairs(args, ("-o", "--output")):
            if value:
                _add(found, value, where)
        return _clean(found)
    if program == "wget":
        for name, value in _option_pairs(args, ("-O", "--output-document")):
            if value:
                _add(found, value, where)
        return _clean(found)
    if program == "tar":
        # Extraction writes into the ``-C`` directories; creation writes the
        # archive ``-f`` names; a listing writes nothing (the finding
        # WR-rules-order-6: tar -C counted in every mode at the base). The
        # long names compare without their dashes, and a dashless first
        # argument made of letters is an old-style bundle of the same
        # options, whose trailing ``f`` takes the next word (the finding
        # WR-rules-order-6).
        if args and args[0] and args[0].isalpha() and not args[0].startswith("-"):
            args = [f"-{args[0]}", *args[1:]]
        letters = set()
        longs = set()
        for arg in args:
            if arg.startswith("-") and not arg.startswith("--") and len(arg) > 1:
                letters.update(arg[1:])
            elif arg.startswith("--"):
                longs.add(arg.split("=", 1)[0].lstrip("-"))
        if letters & {"x", "X"} or "extract" in longs:
            for _name, value in _option_pairs(args, ("-C", "--directory")):
                if value:
                    _add(found, value, where)
        if letters & {"c", "r", "u", "A"} or longs & {"create", "append",
                                                      "update", "concatenate"}:
            _tar_archive(found, args, where)
        return _clean(found)
    if program == "git":
        _git_targets(found, gitcmd.read(seg), where)
        return _clean(found)
    if program in ("cp", "mv", "ln", "rsync", "install"):
        # rsync and install read like cp: the destination is ``-t``'s
        # directory or the last operand, the sources are read, not written
        # (the finding WR-rules-order-6); ``install -d`` creates every
        # operand as a directory.
        if program == "install" and "-d" in args:
            for operand in _operands(args):
                _add(found, operand, where)
            return _clean(found)
        _copy_like(found, program, args, where)
        return _clean(found)
    # The script test reads the original arguments: the ``-e <script>`` pairs
    # are removed below, and it must still see them, or sed's files are lost
    # to the script rule that never fires (S4R-rules-1).
    scripted = program == "sed" and _has_script_option(args)
    in_place = (
        program == "sed" and any(_sed_in_place(arg) for arg in args)
    ) or (
        program == "perl" and any(_perl_in_place(arg) for arg in args)
    )
    # An option value that is no path (truncate -s 0) drops before the
    # operands are read. Perl's bundled script option (``-pe``, ``-pE``) eats
    # the word after it, so it is read first: the separate ``-e``/``-E``
    # pairing would otherwise trim the wrong word (S4R-rules-23).
    if program == "perl":
        args = _without_bundled_value(args, "eE")
    args = _without_option_value(args, _VALUE_OPTIONS.get(program, ()))
    operands = _operands(args)
    if in_place or program in _WHOLE_ARG_WRITERS:
        if program == "sed" and not scripted and operands:
            # sed's first operand is the script, not a file (POSIX: the first
            # operand shall be treated as the script).
            operands = operands[1:]
        if program == "perl" and not _perl_scripted(seg.args) and operands:
            # Without -e/-E perl's first operand is the program file, which
            # the in-place edit does not touch (S4R-rules-23).
            operands = operands[1:]
        for operand in operands:
            _add(found, operand, where)
    return _clean(found)


def _git_targets(found: list[str], call, where: str) -> None:
    """The paths a git call writes: ``git rm`` and ``git mv`` by their
    operands, and a ``git checkout`` or ``git restore`` of a path
    (decision ORCH-8). A branch checkout, ``git add``, ``git commit`` and
    the free-text values of a message write nothing the rule reads. A
    ``-C <dir>`` global moves the place the paths resolve against: the parse
    threaded it into the segment's ``where`` already, once, so the words
    resolve at ``where`` as they stand (the finding WR-walls-write-F2-2, the
    double resolution gone with WR-rules-order-6's reading); the git words
    are the one reader's, :mod:`vsdd.hooks.gitcmd`."""
    if call is None:
        return
    at = where
    tail = list(call.rest)
    verb = call.verb
    if verb == "rm":
        for operand in _operands(_without_option_value(tail, _VALUE_OPTIONS["git"])):
            _add(found, operand, at)
        return
    if verb == "mv":
        _copy_like(found, "mv", _without_option_value(tail, ()), at)
        return
    if verb in ("checkout", "restore"):
        _checkout_targets(found, verb, tail, at)


def _tar_archive(found: list[str], args: list[str], where: str) -> None:
    """The archive a ``tar -c`` writes: the value of ``-f``/``--file``,
    separate, ``--file=`` attached, or bundled last (``-czf out.tar``);
    ``-`` — the standard stream — writes nothing."""
    index = 0
    while index < len(args):
        arg = args[index]
        if arg in ("-f", "--file"):
            if index + 1 < len(args) and args[index + 1] != "-":
                _add(found, args[index + 1], where)
            index += 2
            continue
        if arg.startswith("--file="):
            value = arg[len("--file="):]
            if value:
                _add(found, value, where)
            index += 1
            continue
        if (arg.startswith("-") and not arg.startswith("--") and len(arg) >= 3
                and arg.endswith("f") and index + 1 < len(args)
                and args[index + 1] != "-"):
            _add(found, args[index + 1], where)
            index += 2
            continue
        index += 1


def _option_pairs(args: list[str], names: tuple[str, ...]) -> list[tuple[str, str]]:
    """The ``(name, value)`` pairs of ``-o <file>``-style options: separate,
    attached (``-ofile``) and ``--long=file``. An attached hit is one word
    consumed, a separate one two; the index moves past what was read, or the
    same word pairs forever and the call hangs to the runner's deadline (the
    finding WR-rules-order-C2-1)."""
    found: list[tuple[str, str]] = []
    index = 0
    while index < len(args):
        arg = args[index]
        hit = False
        for name in names:
            if arg == name:
                if index + 1 < len(args):
                    found.append((name, args[index + 1]))
                    index += 2
                    hit = True
                break
            if name.startswith("--") and arg.startswith(name + "="):
                found.append((name, arg[len(name) + 1:]))
                index += 1  # the attached form is one word: read on (C2-1)
                hit = True
                break
            if not name.startswith("--") and arg.startswith(name) and len(arg) > len(name) \
                    and not arg.startswith("--"):
                found.append((name, arg[len(name):]))
                index += 1  # the attached form is one word: read on (C2-1)
                hit = True
                break
        if not hit:
            index += 1
    return found


def _checkout_targets(found: list[str], verb: str, tail: list[str], where: str) -> None:
    """The paths a ``git checkout`` or ``git restore`` writes. A ``--`` puts
    the pathspec after it; without one, an operand that names a file or a
    directory on disk now is the path it restores, and any other operand is
    read as the branch it checks out. ``restore``'s ``-s``/``--source``
    takes the tree the paths come from, never a path of its own."""
    trimmed = _without_option_value(tail, _VALUE_OPTIONS["git"])
    if "--" in trimmed:
        marker = trimmed.index("--")
        paths = trimmed[marker + 1:]
    elif verb == "restore":
        paths = trimmed
    else:
        paths = [word for word in trimmed if _names_path(word, where)]
    for operand in _operands(paths):
        _add(found, operand, where)


def _names_path(word: str, where: str) -> bool:
    """Whether ``word`` names a file or a directory at parse time, so a
    ``git checkout`` of it restores the file instead of checking out a
    branch by the same name."""
    if not word or word.startswith("-"):
        return False
    text = word if word.startswith("/") else (
        os.path.join(where, word) if where else ""
    )
    try:
        return bool(text) and os.path.exists(text)
    except OSError:
        return False


# --- one path word -------------------------------------------------------------


def _add(found: list[str], word: str, where: str) -> None:
    """Resolve one as-typed path against ``where`` and append it, glob words
    expanded. A word that expands at run time, or a relative one with an
    unknown ``where``, names no file and is left out (decision D5)."""
    if not word:
        return
    if "$" in word or "`" in word:
        return
    text = word
    if not text.startswith("/"):
        if not where:
            return
        text = os.path.join(where, text)
    if any(mark in text for mark in _GLOB_MARKS):
        try:
            hits = _glob.glob(text)
        except Exception:  # a pattern the globber refuses is no path
            hits = []
        found.extend(hits[:_MAX_EXPANDED])
        return
    found.append(text)


def _clean(found: list[str]) -> list[str]:
    kept: list[str] = []
    for path in found:
        if path not in kept:
            kept.append(path)
    return kept


# --- redirects -----------------------------------------------------------------


def _redirect_target(op: str, target: str) -> str | None:
    """The target of a redirect that writes to a file: ``>``, ``>>``, ``>|``,
    ``&>``, ``&>>``, ``<>`` and the fd-hugged forms (``2>``), with ``<``'s
    family, an fd duplication (``2>&1``), ``/dev/null`` and ``&N`` left out."""
    if not target:
        return None
    base = op.lstrip("0123456789")
    if base not in (">", ">>", ">|", "&>", "&>>", "<>") and not (
        base == ">&" and not target.isdigit()
    ):
        return None
    if target == "/dev/null" or target.startswith("&"):
        return None
    return target


# --- argument shaping ----------------------------------------------------------


def _operands(args: list[str]) -> list[str]:
    """The non-option arguments: options are dropped, ``--`` ends them, a lone
    ``-`` (stdin/stdout) is not a file."""
    operands: list[str] = []
    end_of_options = False
    for arg in args:
        if end_of_options:
            operands.append(arg)
            continue
        if arg == "--":
            end_of_options = True
            continue
        if arg.startswith("-") and len(arg) > 1:
            continue
        if arg == "-":
            continue
        operands.append(arg)
    return operands


def _option_value(args: list[str], names: tuple[str, ...]) -> str | None:
    """The value of the first ``-t <dir>``-style option: separate
    (``-t <dir>``), fused (``-tdir``) or long with ``=`` (``--target-dir=d``,
    ``--target-directory=d``, S4R-rules-23)."""
    index = 0
    while index < len(args):
        arg = args[index]
        for name in names:
            if arg == name:
                if index + 1 < len(args):
                    return args[index + 1]
                continue
            if name.startswith("--"):
                if arg.startswith(name + "="):
                    return arg[len(name) + 1 :]
            elif (
                not arg.startswith("--")
                and arg.startswith(name)
                and len(arg) > len(name)
            ):
                return arg[len(name) :]
        index += 1
    return None


def _copy_like(found: list[str], program: str, args: list[str], where: str) -> None:
    """``cp``, ``mv`` and ``ln``: the destination is ``-t``'s directory (the
    source's base name there) or the last operand — inside an existing
    directory, the base name of each source beside it. ``mv``'s sources go
    too: they stop being what they were."""
    to_dir = _option_value(args, _TARGET_DIR_OPTIONS)
    trimmed = _without_option_value(args, _TARGET_DIR_OPTIONS)
    operands = _operands(trimmed)
    if to_dir is not None:
        for source in operands:
            if program == "mv":
                _add(found, source, where)
            _add(found, os.path.join(to_dir, os.path.basename(source)), where)
        return
    if not operands:
        return
    destination = operands[-1]
    sources = operands[:-1]
    if program == "mv":
        for source in sources:
            _add(found, source, where)
    if sources and _is_dir(destination, where):
        for source in sources:
            _add(found, os.path.join(destination, os.path.basename(source)), where)
    else:
        _add(found, destination, where)


def _without_bundled_value(args: list[str], tails: str) -> list[str]:
    """``args`` without a short-option bundle that ends in one of ``tails``
    (perl's ``-pe``, ``-ine``): that trailing letter takes the next word as
    its value, as a separate ``-e <script>`` would."""
    out: list[str] = []
    index = 0
    while index < len(args):
        arg = args[index]
        if (
            arg.startswith("-")
            and not arg.startswith("--")
            and len(arg) >= 3
            and arg[-1] in tails
            and arg[1:].isalpha()
            and index + 1 < len(args)
        ):
            index += 2
            continue
        out.append(arg)
        index += 1
    return out


def _without_option_value(args: list[str], names: tuple[str, ...]) -> list[str]:
    """``args`` without every ``-t <dir>``-style pair (attached forms survive:
    they are one word)."""
    if not names:
        return args
    out: list[str] = []
    index = 0
    while index < len(args):
        if any(args[index] == name for name in names) and index + 1 < len(args):
            index += 2
            continue
        out.append(args[index])
        index += 1
    return out


def _has_script_option(args: list[str]) -> bool:
    """Whether sed's program came as an option (``-e``, ``-f``, ``-ne``,
    ``--expression=``): the operands are then all files."""
    for arg in args:
        if arg in ("-e", "-f", "--expression", "--file"):
            return True
        if arg.startswith("--expression=") or arg.startswith("--file="):
            return True
        if arg.startswith("-") and not arg.startswith("--") and len(arg) > 2:
            if "e" in arg or "f" in arg:
                return True
    return False


def _perl_scripted(args) -> bool:
    """Whether perl's program came as an option (``-e``, ``-E``, the bundled
    ``-ne``/``-pE``, ``--execute=``): the operands are then all files.
    Without it the first operand is the program file (S4R-rules-23).
    Perl's ``-f`` takes no value and scripts nothing (S4R-rules-C2-3).
    ``M``, ``F`` and ``I`` take the rest of their word as a value, so
    ``-MData::Dumper`` is a module name, never a script option."""
    for arg in args:
        if arg in ("-e", "-E"):
            return True
        if arg.startswith("--execute") or arg.startswith("--eval"):
            return True
        if not arg.startswith("-") or arg.startswith("--") or len(arg) < 2:
            continue
        for char in arg[1:]:
            if char in _PERL_VALUE_LEADERS:
                break  # the rest of the word is that option's value
            if char in "eE":
                return True
    return False


def _is_dir(destination: str, where: str) -> bool:
    try:
        text = destination
        if not text.startswith("/"):
            if not where:
                return False
            text = os.path.join(where, text)
        return os.path.isdir(text)
    except OSError:
        return False


def _sed_in_place(arg: str) -> bool:
    """``-i``, ``-ibak`` (an attached suffix), ``--in-place``, ``--in-place=bak``."""
    if arg == "-i" or arg == "--in-place" or arg.startswith("--in-place="):
        return True
    return arg.startswith("-i") and len(arg) > 2


def _perl_in_place(arg: str) -> bool:
    """``-i``, ``-i.bak``, or ``i`` bundled before a value-less option
    (``-pi``, ``-lpei``). The letters ``M``, ``F`` and ``I`` take the rest of
    the word as their value, so ``-Mail`` is a module named ``ail`` and never
    in place (S4R-rules-23)."""
    if arg == "-i" or arg.startswith("-i"):
        return True
    if not arg.startswith("-") or arg.startswith("--") or len(arg) < 3:
        return False
    for char in arg[1:]:
        if char == "i":
            return True
        if char in _PERL_VALUE_LEADERS:
            return False  # the rest of the word is that option's value
        if not char.isalpha():
            return False  # a separator ends the bundled letters
    return False
