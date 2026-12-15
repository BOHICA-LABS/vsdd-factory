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
           "thread_names", "ThreadedSegment", "relative_write_targets"]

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


#: The place that cannot exist, at which a segment is read once more to
#: mark the targets it writes by a relative path (the clause of user row
#: 126, ORCH-2030): the reader resolves a relative word against the place
#: it is handed, so every target the reading returns beneath the sentinel
#: is one the reader took for a relative word.
_RELATIVE_SENTINEL = "/.vsdd-unread-move-sentinel"


def relative_write_targets(seg: Segment) -> tuple[str, ...]:
    """The segment's write targets that name a relative path, the write
    reader's own reading asked once more at a place that cannot exist — the
    targets beneath the sentinel there are the relative ones, so the clause
    of user row 126 judges exactly what the walls judge (ORCH-2030). Never
    raises."""
    try:
        if getattr(seg, "unread_move_by_mark", False):
            # the record stands by the mark alone: the calling shell opens
            # the segment's own redirects before the wrapper moves (ORCH-2759)
            relocated = replace(seg, where=_RELATIVE_SENTINEL, redirects=())
        else:
            relocated = replace(seg, where=_RELATIVE_SENTINEL)
        mark = _RELATIVE_SENTINEL + os.sep
        return tuple(path[len(mark):] for path in write_targets(relocated)
                     if path.startswith(mark))
    except Exception:  # a marking fault keeps the clause silent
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
    lands, both normalised (ORCH-954); in ``folders``, the folders an
    earlier segment of the same command makes by ``mkdir`` (ORCH-1697); in
    ``unread_links``, the readable landings of the link makers an earlier
    segment leaves unread — the one word of whose words stayed unexpanded
    (ORCH-1792); in ``unread_move``, whether a move to a directory the
    command's own text does not name stands over the segment (the clause of
    user row 126, ORCH-2030). Every rule that walks
    ``ctx.command`` reads the same objects as today with the fields more."""

    names: tuple[tuple[str, str], ...] = ()
    placements: tuple[str, ...] = ()
    links: tuple[tuple[str, str], ...] = ()
    folders: tuple[str, ...] = ()
    unread_links: tuple[str, ...] = ()
    unread_move: bool = False
    #: the record stands over the segment by the wrapped place's mark alone
    #: (ORCH-2759): the calling shell opens the segment's own redirects
    #: before the wrapper moves, so the relative reading of the wrapped
    #: program's own writes leaves them out.
    unread_move_by_mark: bool = False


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
                   opaque=command.opaque,
                   left=command.left)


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
        (placements, links, folders, unread, move_record) = walk.annotate(
            segment, _literals(held))
        inner = segment.inner
        marked = getattr(segment, "chdir_unread", False)
        if index in level.inner:
            # the record the segment leaves is what its interior opens with,
            # and the record is the enclosing level's own again once the
            # interior closed: the record ends with its subshell (the clause
            # of user row 126, ORCH-2030)
            _record_outside = walk.record
            _record_ever_outside = walk.record_ever
            if marked:
                # the mark raises the record over the wrapped program's own
                # commands (ORCH-2759); behind the segment the level's record
                # is what the walk left
                walk.record = True
                walk.record_ever = True
            inner = _built(level.inner[index], walk)
            walk.record = _record_outside
            walk.record_ever = _record_ever_outside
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
            interior_as_typed=getattr(segment, "interior_as_typed", None),
            names=tuple((name, text) for name, values in held.items()
                        if name != _FROZEN
                        for text in dict.fromkeys(head for head, _made in values)),
            placements=placements,
            links=links,
            folders=folders,
            unread_links=unread,
            unread_move=move_record or marked,
            chdir_unread=marked,
            unread_move_by_mark=marked and not move_record,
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
    moved to; ``popd`` and ``cd -`` add nothing and take nothing away.
    ``record`` is the record of an unread move the clause of user row 126
    asks beside the placements (ORCH-2030): it ends at a later move by a
    literal absolute directory only where the move's own joiner is none,
    ``;``, a newline or ``&&``, every segment between that move and the
    judged one is joined by ``&&``, and every reading of the move's word is
    an absolute directory that exists — a segment joined by anything
    else may run wherever the chain before it stopped, and the record the
    move ended stands again. ``assigned`` holds the names the command sets
    as it goes, the CDPATH of them the clause reads (ORCH-2030); ``loops``
    is the stack of the loop headers it walks under, every opener the level
    counts as a loop, the name it binds, the words its ``in`` list names
    and the names its body assigns (co-final-product-424-C1-1,
    co-final-product-424-C2-1)."""

    __slots__ = ("placed", "moves", "links", "folders", "unread", "record",
                 "record_ever", "assigned", "loops")

    def __init__(self):
        self.placed = []
        self.moves = []
        self.links = ()
        self.folders = ()
        self.unread = ()
        self.record = False
        self.record_ever = False
        self.assigned = set()
        self.loops: list[tuple[str, tuple[str, ...], set]] = []

    def annotate(self, segment, held):
        """The ``(placements, links, folders, unread_links, unread_move)``
        one segment's targets are read against, the state advanced past it:
        its own place joins the placed directories, its move the candidates,
        its link the overlay, its ``mkdir`` the made folders, its unread
        link maker the gaps, its unread move the record — each behind the
        answer, so a segment sees only what stands before it."""
        candidates: tuple = ()
        if not segment.where:
            seen: dict = {}
            for one in [*self.placed, *self.moves]:
                if one:
                    seen.setdefault(one, None)
            candidates = tuple(seen)
        annotated = self.links
        folders = self.folders
        unread = self.unread
        # the && rule of the clause of user row 126 (ORCH-2030): a literal
        # absolute move ends the record only for the segments an unbroken
        # && chain reaches; any other joiner brings what it ended back
        if segment.joiner and segment.joiner != "&&":
            self.record = self.record_ever
        move_record = self.record
        if segment.where and segment.where not in self.placed:
            self.placed.append(segment.where)
        cdpath = "CDPATH" in self.assigned
        assigned = _assigned_names(segment)
        self.assigned.update(assigned)
        words, rest = _heads(segment)
        if _closer(segment, rest) == "done" and self.loops:
            self.loops.pop()
        # the walk pushes one entry for every loop opener the level counts
        # as a loop (co-final-product-424-C1-1): a loop that binds no name
        # carries an empty name, and each `done` closes its own loop
        for name, listed in _opened_loops(segment, words, rest):
            self.loops.append((name, listed, set()))
        if assigned and self.loops:
            # the names a loop's body assigns stand beside the loop's entry
            # (co-final-product-424-C2-1): a value the body gives the name
            # that the reader cannot read is one unread reading of its move
            for entry in self.loops:
                entry[2].update(assigned)
        if segment.program in _MOVE_BUILTINS:
            _grow_moves(segment, held, self.placed, self.moves,
                        self.links, self.folders)
        self.record, self.record_ever = _unread_record(
            segment, held, self.record, self.record_ever, cdpath,
            self.loops or None)
        gaps: list[str] = []
        self.links = (*self.links,
                      *_link_made(segment, held, candidates,
                                  self.links, self.folders, gaps))
        self.folders = (*self.folders, *_folders_made(segment, held))
        self.unread = (*self.unread, *gaps)
        return (candidates, annotated, folders, unread, move_record)


def _grow_moves(segment, held, placed, moves, links=(), folders=()):
    """The candidate placements one move adds: the directory the move's
    first operand names — ``--`` and the option words of ``cd`` and
    ``pushd`` read past (ORCH-879) — expanded through the names the command
    gave, as the reader expands a write target, resolved at every candidate,
    each one that exists joining the set — or that an earlier segment of the
    same command makes: a folder a ``mkdir`` of the command names, a landing
    of the links overlay, the move then resolved through the link to its
    target (ORCH-1697). ``cd -`` and a word the reader cannot read whole — a
    substitution, a tilde spelling, a stack rotation — names none, and
    ``pushd -n`` changes no directory (the read wall's R2 reading)."""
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
                continue
            for absolute in _made_places(text, base, links, folders):
                _keep_move(moves, absolute)


def _keep_move(moves, absolute):
    """One candidate placement joined, the set kept as it grows."""
    if absolute not in moves:
        moves.append(absolute)


def _unread_record(segment, held, record, ever, cdpath=False, loops=None):
    """The record of an unread move carried behind one segment (the clause
    of user row 126, ORCH-2030): a move to a directory the command's own
    text does not name — a substitution, a backtick, a name the command gave
    no literal value, a tilde spelling, a glob, a brace, an arithmetic word,
    a default expansion, or a CDPATH the command itself sets — raises it; a
    later move by a literal absolute directory ends it only where its own
    joiner is none, ``;``, a newline or ``&&`` (never ``||``, ``|`` or
    ``&``), where every segment between it and the judged one is joined by
    ``&&`` (the joiner's restore is the walk's own, in ``_Walk.annotate``),
    and where EVERY reading of its word is an absolute directory that exists
    — a relative or unread reading keeps the record; and ``cd -``, ``popd``
    and a bare ``cd`` make it stand again once an unread move stood earlier
    in the command, for a move of theirs is tied to a place the reader does
    not hold. ``ever`` is the fact that one does. A relative word beside a
    CDPATH the command sets — a prefix on the move itself, a plain
    assignment of an earlier segment, a prefix assignment on an earlier
    command, or a word of ``export``, ``declare``, ``typeset``, ``readonly``
    or ``local`` that holds ``=``; ``printf -v``, ``read`` and a
    ``${CDPATH:=...}`` default are not read — is unread, for where the shell
    looks the place up is the command's own doing. A ``for`` loop's variable
    whose header names literal words reads the header's words beside the
    readings the threading gives the name, never in their place
    (co-final-product-424-C2-1): where every reading is a literal and the
    loop's body assigns the name nothing, the record is not raised; it is
    raised where one reading is unread — a glob, a substitution, a header
    without its ``in`` list — and where the body assigns the name and no
    literal of that assignment reaches the move: a value the reader cannot
    read, and also a prefix assignment on a command or an assignment inside
    a subshell, which the clause refuses though the shell's name keeps the
    header's word there (a value the body gives the name by ``read``,
    ``printf -v``, ``mapfile``, ``getopts``, a default expansion or
    arithmetic is not read); an existing absolute literal ends the record
    under the ruled conditions, a relative literal leaves it as it stands."""
    program = os.path.basename(segment.program) if segment.program else ""
    if program not in _MOVE_BUILTINS and program != "popd":
        return record, ever
    if program == "popd":
        return ((True, True) if ever else (record, ever))
    word = _move_word(segment)
    if not word:
        return ((True, True) if ever else (record, ever))
    if any(name == "CDPATH" for name, _value in segment.assignments):
        cdpath = True
    readings = _readings(segment, held)
    unread = False
    if loops:
        given = _loop_move_values(word, loops)
        if given is not None:
            loop_name, words = given
            if not words:
                unread = True  # the loop has no 'in' list: no place is named
            else:
                mine = [one for one in readings if loop_name in one]
                readings = [*mine, *({loop_name: one} for one in words)]
                if not mine and _loop_body_assigned(word, loops):
                    unread = True  # the body gave the name a value none reads
    absolute = False
    kept = False
    for reading in readings:
        name = _expand(word, reading)
        readable = bool(name) and "$" not in name and "`" not in name \
            and "{" not in name
        if readable:
            readable = not any(mark in name for mark in _GLOB_MARKS)
        if not readable:
            unread = True
            continue
        if name.startswith(("~", "-", "+")):
            unread = True
            continue
        if os.path.isabs(name):
            if os.path.isdir(name):
                absolute = True
            else:
                kept = True  # not every reading names an existing place
            continue
        kept = True  # a relative literal keeps the record as it stands
        if cdpath:
            unread = True
            continue
    if unread:
        return True, True
    if absolute and not kept and segment.joiner in _RECORD_ENDERS:
        return False, ever
    return record, ever


#: The builtins whose words that hold ``=`` assign the names they carry
#: (ORCH-2030, co-final-product-424-C2-2): the CDPATH kind of an unread
#: move reads a CDPATH any of them set earlier in the command — a word with
#: no value assigns nothing — beside the move's own prefix assignment.
_CDPATH_MAKERS = ("export", "declare", "typeset", "readonly", "local")

#: The joiners a later literal move may carry for the record of an unread
#: move to end (the clause of user row 126, ORCH-2030): a move behind ``||``,
#: ``|`` or ``&`` may not run where the chain before it stopped, and the
#: record stands.
_RECORD_ENDERS = (None, "", ";", "\n", "&&")


def _assigned_names(segment):
    """The names one segment assigns: the prefix assignments it carries and,
    for a builtin that assigns, the words of its own that hold ``=`` — a
    word with no value names without assigning, and ``export CDPATH`` thus
    assigns nothing (ORCH-2030, co-final-product-424-C2-2)."""
    names = [name for name, _value in segment.assignments]
    program = os.path.basename(segment.program) if segment.program else ""
    if program in _CDPATH_MAKERS:
        names.extend(word.partition("=")[0] for word in segment.args
                     if word and not word.startswith("-") and "=" in word)
    return tuple(name for name in names if name)


def _loop_list_words(segment):
    """The words a ``for`` header's ``in`` list names
    (co-final-product-424-C1-1): the loop's variable takes each in turn, so
    the reader reads every one. Empty when the header has no ``in`` list."""
    return tuple(segment.args[1:]) if tuple(segment.args[:1]) == ("in",) else ()


def _loop_move_values(word, loops):
    """The ``(name, words)`` of the ``for`` header the move word reads, the
    innermost loop of that name winning, or ``None`` when the word is no
    whole reference to a loop's variable (co-final-product-424-C1-1)."""
    bare = _loop_reference(word)
    if bare is None:
        return None
    for entry in reversed(loops):
        if entry[0] == bare:
            return (entry[0], entry[1])
    return None


def _loop_body_assigned(word, loops):
    """Whether the body of the loop the move word reads assigned the name
    while the loop stood open, read off the same entry ``_loop_move_values``
    returns (co-final-product-424-C2-1). What counts is what
    ``_assigned_names`` gives a segment walked under the loop: a plain
    assignment, a prefix assignment on a command, and a word of ``export``,
    ``declare``, ``typeset``, ``readonly`` or ``local`` that holds ``=`` — a
    prefix assignment and an assignment inside a subshell among them, though
    the shell's name keeps the header's word there. A value given by
    ``read``, ``printf -v``, ``mapfile``, ``getopts``, a default expansion
    or arithmetic is not counted."""
    bare = _loop_reference(word)
    if bare is None:
        return False
    for entry in reversed(loops):
        if entry[0] == bare:
            return bare in entry[2]
    return False


def _loop_reference(word):
    """The name a whole reference to a loop's variable names — ``$d``,
    ``${d}``, quoted or bare — or ``None`` when the word is no such
    reference."""
    bare = word[1:-1] if len(word) > 1 and word[0] == '"' and word[-1] == '"' \
        else word
    if bare.startswith("${") and bare.endswith("}") and len(bare) > 3:
        bare = bare[2:-1]
    elif bare.startswith("$"):
        bare = bare[1:]
    else:
        return None
    return bare if _IDENTIFIER.fullmatch(bare) else None


def _opened_loops(segment, words, rest):
    """The ``(name, in-list words)`` entries one segment opens for the walk's
    loop stack, after the count ``_Level.__init__`` keeps for the same
    segment (co-final-product-424-C1-1): a ``for`` or ``select`` header
    binds its name and its ``in`` list, a ``while``, an ``until``, an
    arithmetic ``for`` and every loop a ``function NAME {`` header folds
    bind nothing. The two counts differ in two places: the level counts
    every ``while`` and ``until`` head word of a segment and a header
    beside them, the walk pushes one entry for a segment's ``while`` and
    ``until`` head words however many it holds, and none for them beside a
    ``for`` or ``select`` header."""
    opens = []
    header = _loop_header(segment, rest)
    if header is not None:
        opens.append((header[0], _loop_list_words(segment)))
    elif any(word in ("while", "until") for word in words):
        opens.append(("", ()))
    if segment.program == "function" and "{" in segment.args[1:2]:
        opens.extend(("", ()) for kind in _header_opens(segment.args)
                     if kind == "loop")
    return opens


def _made_places(text, base, links, folders):
    """The candidates a directory the command itself makes adds (ORCH-1697):
    the directory stands at a landing of the links an earlier segment makes —
    the move then resolved through the link to its target, and the target
    joins the candidates beside the landing — or is a folder an earlier
    segment makes by ``mkdir``. Nothing when nothing of the command makes
    the directory."""
    norm = os.path.normpath(text)
    found: list[str] = []
    for landing, pointed in links:
        if norm == landing or norm.startswith(landing + os.sep):
            beneath = norm[len(landing):].lstrip(os.sep)
            through = (os.path.normpath(os.path.join(pointed, beneath))
                       if beneath else pointed)
            for one in (norm, through):
                absolute = os.path.abspath(one)
                if absolute not in found:
                    found.append(absolute)
    for made in folders:
        if norm == os.path.normpath(made) or (
                base and norm == os.path.normpath(os.path.join(base, made))):
            absolute = os.path.abspath(norm)
            if absolute not in found:
                found.append(absolute)
    return found


def _folders_made(segment, held):
    """The folders one segment's ``mkdir`` makes, its operands read as the
    link maker reads its words (ORCH-1697): every reading, every readable
    operand."""
    program = os.path.basename(segment.program) if segment.program else ""
    if program != "mkdir":
        return ()
    args = _without_option_value(list(segment.args), ("-m", "--mode"))
    made: list[str] = []
    for reading in _readings(segment, held):
        for word in (_expand(word, reading) for word in _operands(args)):
            if not word or "$" in word or "`" in word or _unread_word(word):
                continue
            if word.startswith(("~", "-", "+")):
                continue
            if word not in made:
                made.append(word)
    return tuple(made)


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


# The spellings of ``cp`` that keep the links they read (the round of
# ORCH-2092, co-final-product-425-C2-1): the rule is the docstring's, and
# its words stand there.


def _cp_keepers(args) -> bool:
    """Whether a call of ``cp`` keeps the links it reads: its link setting
    read in the order written (ORCH-2092's (B),
    co-final-product-425-C2-1), a short word letter by letter and a long
    name by its name before ``=`` — ``-L``/``--dereference`` set follow,
    ``-P``/``-d``/``-a``/``--no-dereference``/``--archive`` set keep, and
    the last one written wins; where none is written the call keeps links
    exactly when it is recursive (``-r``, ``-R``, ``--recursive``); ``-H``
    is no setting of this reading and no ``--preserve`` word is read. The
    base's four letters are the floor: wherever one of ``P``, ``a``, ``d``
    or ``R`` is written in a short word the call keeps links, whatever
    stands behind it (in ``-PL``, ``-aL``, ``-dL`` and ``-RL`` the reading
    answers keep where ``cp`` follows: the wall refuses more than ``cp``
    keeps there and never less), so the reading never answers follow where
    the base answered keep."""
    setting = ""          # the last link-setting word written, "" when none
    recursive = False
    floor = False         # one of the base's four letters P, a, d, R written
    for word in args:
        if word.startswith("--"):
            name = word[2:].split("=", 1)[0]
            if name == "dereference":
                setting = "follow"
            elif name in ("no-dereference", "archive"):
                setting = "keep"
            elif name == "recursive":
                recursive = True
        elif word.startswith("-") and len(word) > 1:
            for letter in word[1:]:
                if letter == "L":
                    setting = "follow"
                elif letter in ("P", "a", "d"):
                    setting = "keep"
                    floor = True
                elif letter == "R":
                    floor = True
                    recursive = True
                elif letter == "r":
                    recursive = True
    if floor:
        return True
    if setting:
        return setting == "keep"
    return recursive


def _link_made(segment, held, candidates, links=(), folders=(), gaps=None):
    """The ``(landing, target)`` pairs one segment makes links at
    (ORCH-954): ``ln`` — with ``-s`` a symbolic link, without it a hard one
    — ``link``, and ``cp`` with ``-l`` or ``-s``, in the one-link shapes:
    ``-t``'s directory with one source, or two operands, a destination that
    exists as a directory taking the source's base name beside it. A
    destination is asked by one resolver (ORCH-1698, the class of ORCH-954):
    a landing of the command's own links whose target is a folder, and a
    folder an earlier segment makes by ``mkdir``, answer as a folder answers,
    the write landing beneath the link's target; several sources linked into
    a folder make a pair each; a link carried by ``mv`` or by a
    link-keeping copy registers the new name with the old link's target,
    the relative text a plain symbolic link carries read again from the
    place the move lands it (ORCH-2204); the
    overlay is resolved through itself when the write is judged
    (co-final-product-357-r2-C1-3); ``busybox`` names
    the real program its first argument. The landing is read at the segment's
    place, or at every candidate placement of an unplaced segment; the target
    is where a write through the link lands: the source read at the segment's
    place for a hard link and for ``-r``, at the landing's directory
    otherwise. Every word is expanded through the names the command gave, as
    ``_read`` expands a target, and every pair is normalised with
    ``os.path.normpath``; a word in which one reference stays unknown — a glob
    among them — makes no entry, and its readable landing enters ``gaps``
    when one is asked for: the doubtful case the write-scope page names
    beside its standing-link sentence."""
    program, args = _busybox_call(segment.program, segment.args)
    if program not in ("ln", "link", "cp", "mv", "rsync"):
        return ()
    letters, longs = _option_letters(args)
    keeper = False
    link_shape = False
    if program == "cp":
        link_shape = bool((letters & {"l", "s"})
                          or longs & {"link", "symbolic", "symbolic-link"})
        keeper = _cp_keepers(args)
        if not (link_shape or keeper):
            return ()
    elif program == "rsync":
        # ``-a`` implies ``-l``: a copy that keeps the links it reads
        # (ORCH-1698's (d)); the long spellings of the same options are
        # read from the one table (ORCH-1698's (3), the ruling (T3))
        if not letters & {"l", "a"} and not longs & {"links", "archive"}:
            return ()
        keeper = True
    symbolic = "s" in letters or bool(longs & {"symbolic", "symbolic-link"})
    relative = program != "cp" and ("r" in letters or "relative" in longs)
    to_dir, trimmed = _target_dir_reading(program, args)
    places = tuple(candidates) or ((segment.where,) if segment.where else ())
    carrier = program == "mv" or keeper
    pairs: list[tuple[str, str]] = []
    for reading in _readings(segment, held):
        words = [_expand(word, reading) for word in trimmed]
        dropped = any(not word or "$" in word or "`" in word for word in words)
        head = None
        if to_dir is not None:
            head = _expand(to_dir, reading)
            if not head or "$" in head or "`" in head:
                dropped = True
        if dropped:
            _link_gaps(gaps, words, head, places)
            continue
        operands = _operands(words)
        shapes: list[tuple[str, str]] = []
        if head is not None:
            if operands:
                shapes = [(source,
                           os.path.join(head, os.path.basename(source)))
                          for source in operands]
        elif len(operands) == 2:
            shapes = [(operands[0], operands[1])]
        elif len(operands) > 2:
            answer = _folder_answer(operands[-1], places, links, folders)
            if answer is not None:
                base = answer[1] if answer[0] == "landing" else operands[-1]
                shapes = [(source, os.path.join(base, os.path.basename(source)))
                          for source in operands[:-1]]
        if not shapes:
            continue
        for source, destination in shapes:
            if carrier:
                pointed = _carried_target(source, places, links)
                if pointed is None:
                    if program != "cp" or not link_shape:
                        continue
                    # a cp whose keeper letters carried no link still makes
                    # its own: ``-l`` and ``-s`` keep the link shape the
                    # pair makes beside them (co-final-product-357-C1-3)
                else:
                    # the text a relative link carries is read again from
                    # the place it lands (ORCH-2204): the write behind the
                    # moved link is judged at what the text names there
                    raw = getattr(pointed, "raw", "")
                    for place in places:
                        landing = destination if os.path.isabs(destination) else (
                            os.path.join(place, destination) if place else "")
                        if not landing:
                            continue
                        if raw:
                            settled = _carried_text(landing, raw, links)
                        else:
                            settled = os.path.normpath(pointed)
                        pair = (os.path.normpath(landing), settled)
                        if pair not in pairs:
                            pairs.append(pair)
                    continue
            if (_unread_word(source) or _unread_word(destination)
                    or "{" in destination):
                _link_gaps(gaps, [source, destination], head, places)
                continue
            for place in places:
                landing = destination
                answer = _folder_answer(destination, (place,) if place else (), links, folders)
                if to_dir is None and (answer is not None
                                       or _is_dir(destination, place)):
                    folder = (answer[1] if answer is not None
                              and answer[0] == "landing" else destination)
                    landing = os.path.join(folder, os.path.basename(source))
                landing = landing if os.path.isabs(landing) else (
                    os.path.join(place, landing) if place else "")
                if not landing:
                    continue
                base = place if (not symbolic or relative) else os.path.dirname(landing)
                target = source if os.path.isabs(source) else (
                    os.path.join(base, source) if base else "")
                if not target:
                    continue
                settled = os.path.normpath(target)
                if symbolic and not relative and not os.path.isabs(source):
                    # the text a plain symbolic link carries is read again
                    # from the place the link stands (ORCH-2204): the pair
                    # carries the word, a carrier re-reads it where it lands
                    marked = _Carried(settled)
                    marked.raw = source
                    settled = marked
                pair = (os.path.normpath(landing), settled)
                if pair not in pairs:
                    pairs.append(pair)
    return tuple(pairs)


def _busybox_call(program, args):
    """The real program and arguments of a call made through ``busybox``:
    the program is the call's first argument (ORCH-1698's (g)). ``xargs``
    stays the reader's limit — no wrapper beyond ``busybox`` is read."""
    if os.path.basename(program or "") == "busybox" and args:
        return os.path.basename(args[0]), list(args[1:])
    return os.path.basename(program or ""), list(args)


def _resolve_through(norm_target, links):
    """A target resolved through the overlay itself (ORCH-1698's (b)): each
    landing the target passes through replaces its prefix with the link's
    target, the resolution bounded by the count of the links the command
    makes. A resolution only ever rewrites the target the pair carries."""
    if not links:
        return norm_target
    for _ in range(len(links) + 1):
        best: tuple[str, str] | None = None
        for landing, pointed in links:
            if norm_target == landing or norm_target.startswith(landing + os.sep):
                if best is None or len(landing) > len(best[0]):
                    best = (landing, pointed)
        if best is None:
            break
        beneath = norm_target[len(best[0]):].lstrip(os.sep)
        norm_target = (os.path.normpath(os.path.join(best[1], beneath))
                       if beneath else best[1])
    return norm_target


def _folder_answer(destination, places, links, folders):
    """The destination-folder question one resolver answers (ORCH-1698, the
    class of ORCH-954): a folder at the judging answers as it always has
    (``("disk", destination)``); a landing of the command's own links whose
    target is a folder answers ``("landing", target)``, the write landing
    beneath the link's target; a folder an earlier segment makes by
    ``mkdir`` answers ``("made", destination)``. ``None`` when nothing of
    the command's own doing makes the destination a folder."""
    for place in places or ("",):
        if _is_dir(destination, place):
            return ("disk", destination)
        norm = (destination if os.path.isabs(destination)
                else os.path.join(place, destination) if place else "")
        if not norm:
            continue
        norm = os.path.normpath(norm)
        for landing, pointed in links:
            if norm == landing:
                through = _resolve_through(pointed, links)
                if os.path.isdir(through):
                    return ("landing", through)
        for made in folders:
            if norm == os.path.normpath(made) or norm == os.path.normpath(
                    os.path.join(place, made)):
                return ("made", destination)
    return None


def _carried_target(source, places, links):
    """The target a link-keeping move or copy carries (ORCH-1698's (d)): a
    source that is a landing of the command's own links resolves to its
    target, its relative text carried with it (ORCH-2204), a standing link
    to the reading of its own name. ``None`` when the source names no
    link."""
    for place in places or ("",):
        norm = (source if os.path.isabs(source)
                else os.path.join(place, source) if place else "")
        if not norm:
            continue
        norm = os.path.normpath(norm)
        for landing, pointed in links:
            if norm == landing:
                settled = _resolve_through(pointed, links)
                raw = getattr(pointed, "raw", "")
                if not raw:
                    return settled
                carried = _Carried(settled)
                carried.raw = raw
                return carried
        try:
            if os.path.islink(norm):
                pointed = os.readlink(norm)
                pointed = pointed if os.path.isabs(pointed) else os.path.join(
                    os.path.dirname(norm), pointed)
                return os.path.normpath(pointed)
        except OSError:
            continue
    return None


class _Carried(str):
    """The target a made pair carries (ORCH-2204): the string is the path
    the pair always was; ``raw`` is the relative source word the link was
    made with, which a carrier reads again from the place the link lands."""

    raw = ""


def _carried_text(landing, raw, links):
    """The target a carried link's own text names where the link lands
    (ORCH-2204): the relative word joined at the landing's directory,
    resolved through the overlay as the pair it replaces was, and carried
    with its text for the next hop."""
    through = _resolve_through(os.path.normpath(os.path.join(
        os.path.dirname(os.path.normpath(landing)), raw)), links)
    carried = _Carried(through)
    carried.raw = raw
    return carried


def _link_gaps(gaps, words, head, places):
    """The readable landings of a link maker whose reading is dropped
    (ORCH-1792; ORCH-1698's (f)): the destination word itself readable — the
    place a later write passes through — enters the record of the gaps; a
    word left unread elsewhere does not blind the landing. A destination the
    reader cannot read whole — a name the command never set, a loop
    variable's or a brace's landing — stands for its own spelling, which the
    write behind it repeats, and for the readable directory it is written
    in."""
    if gaps is None:
        return
    operands = [word for word in _operands(words)
                if word and "$" not in word and "`" not in word
                and not _unread_word(word)]
    for place in places or ("",):
        if head is not None:
            for word in operands:
                _keep_gap(gaps, os.path.join(head, os.path.basename(word)),
                          place)
        elif len(operands) == 2:
            _keep_gap(gaps, operands[1], place)
        elif len(operands) == 1:
            # the source the reader cannot read, the destination it can
            _keep_gap(gaps, operands[0], place)
        elif len(operands) > 2:
            for word in operands[:-1]:
                _keep_gap(gaps,
                          os.path.join(operands[-1], os.path.basename(word)),
                          place)
        for word in _operands(words):
            if not word or ("$" not in word and "`" not in word
                            and "{" not in word and not _unread_word(word)):
                continue
            landed = (os.path.join(head, os.path.basename(word))
                      if head is not None else word)
            _keep_gap(gaps, landed, place)
            folder = os.path.dirname(word)
            if folder and "$" not in folder and "`" not in folder \
                    and not _unread_word(folder):
                _keep_gap(gaps, folder, place)


def _keep_gap(gaps, guess, place):
    """One guessed landing joined at its place and kept, normalised, the
    record free of duplicates."""
    guess = guess if os.path.isabs(guess) else (
        os.path.join(place, guess) if place else "")
    if not guess:
        return
    norm = os.path.normpath(guess)
    if norm not in gaps:
        gaps.append(norm)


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
                if match.group(1):
                    continue  # a braced reference ends at its brace
                # a bare reference's name may end short of its spelling, at
                # the closing quote the word's reading took off (ORCH-2115):
                # every shorter spelling the command gave a literal is a
                # mention of its own
                for end in range(len(name) - 1, 0, -1):
                    shorter = state.get(name[:end])
                    if shorter:
                        mentioned[name[:end]] = shorter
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


def _scan_readings(text, names):
    """Every reading of the text with its ``$NAME``/``${NAME}`` references
    the table holds replaced by their values. A reference's name ends where
    a shell ends it: at a closing quote or before a backslash — the quotes
    and backslashes are read off the word before it reaches the reader, so a
    name spelled on through letters, digits and underscores behind the place
    the quote stood is a longer name no shell reads (ORCH-2115). The whole
    spelling is read first, as ``_scan`` has always answered; a braced
    reference ends at its brace and takes no shorter reading. ``[]`` when
    one reference stays unknown in every spelling — as today the word is
    left out, never guessed (ORCH-616)."""
    if "$" not in text and "`" not in text:
        return [text]
    outs = [""]
    whole = True  # every reference's whole spelling had a value
    cursor = 0
    size = len(text)
    while cursor < size:
        char = text[cursor]
        if char == "`":
            return []
        if char != "$":
            outs = [out + char for out in outs]
            cursor += 1
            continue
        match = _REFERENCE.match(text, cursor)
        if match is None:
            return []  # a substitution, an arithmetic, an operator, a special
        spelled = match.group(1) or match.group(2)
        if names.get(spelled) is None:
            whole = False  # the first reading is a shorter spelling's: bounded with the rest
        # the spellings a shell may read: the whole name, then — a bare name
        # only — the shorter ones the quote's end may have left
        if match.group(1):
            spellings = (spelled,)
        else:
            spellings = tuple(
                spelled[:end] for end in range(len(spelled), 0, -1)
                if spelled[:end] in names)
        values = []
        for spelling in spellings:
            value = names.get(spelling)
            if value is None:
                continue  # a name the reader cannot know: this spelling is out
            remainder = spelled[len(spelling):]
            values.append(value + remainder if remainder else value)
        if not values:
            return []  # a name the reader cannot know: nothing resolves
        if len(outs) * len(values) <= _MAX_VALUES:
            outs = [out + value for out in outs for value in values]
        else:
            # past the bound, the whole spelling's reading and the first
            # literal's, as _cross reads its sides (ORCH-746)
            outs = ([out + values[0] for out in outs]
                    + [outs[0] + value for value in values[1:]])
        outs = list(dict.fromkeys(outs))
        cursor = match.end()
    # the whole spelling's reading stands first and is never dropped: only a
    # reading a shorter spelling made is bounded (ORCH-2282). Where a whole
    # spelling had no value the first reading is a shorter spelling's, and it
    # is bounded like the rest (co-final-product-440-r3-C1-3).
    if whole:
        return [outs[0]] + [out for out in outs[1:] if len(out) <= _PATH_MAX]
    return [out for out in outs if len(out) <= _PATH_MAX]


# The programs whose arguments ::_read reads a write target of, read off
# ::_read's own comparisons — every text it compares the name ``program``
# with, and the table _WHOLE_ARG_WRITERS — and held to them by the test
# test_the_readable_programs_are_those__read_reads of
# tests/hooks/test_fix_shell_variable_targets.py; the name is the program's
# alone, never an argument's, and a call made through ``busybox`` names the
# real program its first argument (co-final-product-440-r3-C1-1).
_PROGRAMS_WITH_READ_ARGS = frozenset((
    "busybox", "cp", "curl", "dd", "find", "git", "install", "ln", "mv",
    "patch", "perl", "rm", "rsync", "sed", "shred", "tar", "tee", "touch",
    "truncate", "unlink", "wget", "xargs",
))


def _shorter_tables(seg, readings):
    """The tables that judge a write spelled through a shorter spelling of a
    name (ORCH-2281): for every bare ``$NAME`` among the words from which the
    reader can read a write target of the segment — the arguments of a
    program whose own name is one :func:`_read` reads arguments of, by the
    program's name alone and never by an argument, and the targets of the
    redirects :func:`_redirect_target` counts as writes — whose shorter
    spelling has a value in the reading,
    the whole name read as that spelling's value and the letters behind it —
    every shorter spelling the reading holds, the longest first, the
    crossings bounded the way ``_scan_readings`` bounds its readings; a
    braced name takes none. The tables start from the reading itself, so a
    word that holds a glued name beside any other reference still resolves,
    and a whole name that has a value of its own takes the shorter spellings'
    tables too (co-final-product-440-C1-4). A shorter spelling only ever adds
    a judged target: the word itself is read by its whole spelling in
    :func:`_scan`."""
    # the words the reader can read a write target of: the arguments of a
    # program whose own name ::_read reads arguments of — by the name alone,
    # never by an argument — and the targets of the redirects
    # ::_redirect_target counts as writes; a segment whose words are left out
    # answers no write target under any table, so none is dropped
    # (co-final-product-440-r3-C1-1)
    program = os.path.basename(seg.program or "")
    words = ([*seg.args] if program in _PROGRAMS_WITH_READ_ARGS else [])
    words += [redirect.target for redirect in seg.redirects
              if _redirect_target(redirect.op, redirect.target)]
    tables: list[dict] = []
    if not words or not any("$" in word for word in words):
        return tables
    # every bare $-reference of every word, read once — the spellings are the
    # same for every reading, and the widening of the words (the entries
    # co-final-product-440-C1-4 and -r3-C1-1) is not to cost a reading's
    # worth of matching per reading
    scanned: list[str] = []
    for word in words:
        cursor = word.find("$")
        while cursor >= 0:
            match = _REFERENCE.match(word, cursor)
            if match is None:
                cursor = word.find("$", cursor + 1)
                continue
            cursor = match.end()
            name = match.group(2)  # a braced ${NAME} ends at its brace
            if name and name not in scanned:
                scanned.append(name)
    for reading in readings:
        glued: dict[str, list[str]] = {}
        order: list[str] = []
        for name in scanned:
            if name in glued:
                continue
            endings = []
            for end in range(len(name) - 1, 0, -1):
                value = reading.get(name[:end])
                if value is None:
                    continue
                remainder = name[end:]
                endings.append(value + remainder)
            endings = list(dict.fromkeys(endings))
            if endings:
                glued[name] = endings
                order.append(name)
        if not order:
            continue
        grown: list[dict] = [dict(reading)]
        for name in order:
            mine = glued[name]
            if len(grown) * len(mine) <= _MAX_VALUES:
                grown = [dict(one, **{name: value}) for one in grown for value in mine]
            else:
                # past the bound, the longest spelling's reading and the first
                # table's, as _scan_readings reads its sides (ORCH-746)
                grown = ([dict(one, **{name: mine[0]}) for one in grown]
                         + [dict(grown[0], **{name: value}) for value in mine[1:]])
        tables.extend(grown)
    return tables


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
    glued = _shorter_tables(seg, readings)
    found: list[str] = []
    plain: list[str] = []
    empty: list[str] = []
    for at in _placements(seg):
        found.extend(_read(seg, {}, at, plain, empty))
        for reading in readings:
            found.extend(_read(seg, reading, at, plain, empty))
        for table in glued:
            found.extend(_read(seg, table, at, plain, empty))
    found.extend(_linked(found, seg, plain, empty))
    return _clean(found)


def _placements(seg: Segment) -> tuple:
    """The places the segment's targets are read at: its own when the parse
    gave it one, else the candidate placements the threading gathered
    (ORCH-879), and the segment's own reading when no threading ran."""
    if seg.where:
        return (None,)
    threaded = getattr(seg, "placements", ())
    return tuple(threaded) if threaded else (None,)


def _linked(found: list[str], seg: Segment, plain=None, empty=None) -> list[str]:
    """The targets a write through a link the command itself makes reaches
    beside the name (ORCH-954): each later write target is resolved through
    the overlay by its longest landing prefix — a path at or beneath a
    landing, so every spelling of one place meets one entry — and the write
    is judged at the link's target as well, the path beneath the landing
    carried beneath the target. Every pair's target is resolved through the
    whole overlay when the write is judged, to a fixpoint bounded by the
    links' count, so a chain made in any order resolves to the base's file
    (co-final-product-357-r2-C1-3). Every pair of the longest landing that
    fits is judged (ORCH-1771): a resolution only adds targets. A call that
    acts on the link itself — ``rm``, ``unlink``, ``git rm``, ``mv``'s
    source — meets an exact landing without the link's target, a pass-over
    that holds for the call's own operands alone, never for a target the
    segment's redirects give (ORCH-1770); ``shred`` writes the file through
    the link whatever its remove letter (the residual C2-1), so it is no
    such call. A word that names a folder by its closing separator —
    ``rm -r link/`` — is read beneath the link's target as a folder is, the
    remover judged at the entries the target holds beside the folder itself
    (the remainder of ORCH-1698's (1), the round of ORCH-2092); a glob word
    the disk cannot expand at the landing is read at the link's target
    first, and expanded there. A path beneath a landing, a directory link,
    resolves for every call. A resolution only adds targets, so the wall
    only narrows."""
    links = getattr(seg, "links", ())
    if not links:
        return []
    program, args = _busybox_call(seg.program, seg.args)
    on_the_link_itself = program in ("rm", "unlink", "mv", "git")
    out: list[str] = []
    for target in found:
        norm = os.path.normpath(target)
        fits: list[tuple[str, str]] = []
        reach = -1
        for landing, pointed in links:
            if norm == landing or norm.startswith(landing + os.sep):
                if reach < 0 or len(landing) > reach:
                    reach = len(landing)
                    fits = [(landing, pointed)]
                elif len(landing) == reach:
                    fits.append((landing, pointed))
        if not fits:
            continue
        beneath = norm[len(fits[0][0]):].lstrip(os.sep)
        folder_question = target.endswith(os.sep) or target.endswith("/")
        if not beneath and on_the_link_itself and not folder_question \
                and (plain is None or target in plain):
            continue
        if not beneath and not folder_question:
            for landing, pointed in fits:
                out.append(_resolve_through(pointed, links))
            continue
        for landing, pointed in fits:
            under = norm[len(landing):].lstrip(os.sep)
            through = _resolve_through(pointed, links)
            out.append(os.path.normpath(os.path.join(through, under)) if under
                       else through)
            if not under and folder_question and _empties_folder(program, args):
                # a remover's operand that names the folder by its closing
                # separator empties the folder: the entries the target holds
                # are the write's targets beside the folder itself (the
                # remainder of ORCH-1698's (1), the round of ORCH-2092)
                out.extend(_folder_children(through))
    out.extend(_globbed_through(seg, links, empty))
    return out


#: The programs a closing separator empties a folder for: the removers whose
#: operand spelled with the separator destroys the entries beneath it
#: (ORCH-2092's (A)), and ``find`` when it removes what it names.
_FOLDER_EMPTYING = ("rm", "unlink", "shred")


def _empties_folder(program, args) -> bool:
    """Whether the call destroys what the folder it names holds: a remover's
    operand, and ``find`` with ``-delete`` (ORCH-2092's (A))."""
    return program in _FOLDER_EMPTYING or (program == "find"
                                           and "-delete" in args)


def _folder_children(folder):
    """The entries of the folder a remover's closing-separator operand
    empties, names read from the disk the judge reads, bounded by the
    readings' cap (ORCH-2092's (A)). A folder the reader cannot list adds
    nothing: the doubtful case stays the disk's answer."""
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return ()
    return [os.path.join(folder, name) for name in names[:_MAX_EXPANDED]]


def _globbed_through(seg: Segment, links, empty=None) -> list[str]:
    """A glob beneath a made link resolved through the overlay (the remainder
    of ORCH-1698's (1), the round of ORCH-2092): the disk the glob expands
    against holds no entry at the link's landing the command makes, so the
    word is read at the link's target first and expanded there. Only the
    words the write reader takes as targets are read — the operand and
    redirect words :func:`_read` judges, recorded in ``empty`` when their
    glob expands to nothing on disk — so a read-only call through a made
    link keeps the answer the base holds it to
    (co-final-product-425-C1-2). A word no landing covers, and a pattern
    that expands to nothing, adds nothing."""
    where = seg.where or ""
    out: list[str] = []
    for raw in (empty if empty is not None
                else (*seg.args, *(redirect.target for redirect in seg.redirects))):
        if not raw or not any(mark in raw for mark in _GLOB_MARKS):
            continue
        text = raw if os.path.isabs(raw) else os.path.join(where, raw)
        norm = os.path.normpath(text)
        chosen: list[tuple[str, str]] = []
        span = -1
        for landing, pointed in links:
            at_or_beneath = norm == landing or norm.startswith(
                landing + os.sep)
            if not at_or_beneath:
                continue
            if span < 0 or len(landing) > span:
                span = len(landing)
                chosen = [(landing, pointed)]
            elif len(landing) == span:
                chosen.append((landing, pointed))
        if not chosen:
            continue
        beneath = norm[len(chosen[0][0]):].lstrip(os.sep)
        through = _resolve_through(chosen[0][1], links)
        resolved = os.path.join(through, beneath) if beneath else through
        try:
            hits = _glob.glob(resolved)
        except Exception:  # a pattern the globber refuses is no path
            hits = []
        out.extend(hits[:_MAX_EXPANDED])
    return out



def _is_leading_option(word: str) -> bool:
    """Whether ``word`` is one of ``find``'s leading options, which GNU reads
    before the start points: ``-H``, ``-L``, ``-P``, and ``-O`` with its
    optimisation level and ``-D`` with its debug classes, attached
    (``-O3``, ``-Dhelp``) or in the word after
    (co-final-product-425-C1-5)."""
    if word in ("-H", "-L", "-P", "-O", "-D"):
        return True
    return len(word) > 2 and word.startswith("-") and word[1] in "OD"


def _find_leading(args) -> tuple[list[str], bool]:
    """``find``'s start points and whether its leading options follow links:
    GNU reads ``-H``, ``-L``, ``-P``, ``-O`` and ``-D`` before the start
    points, so a word behind them is still a path, and with ``-L`` or
    ``-H`` a start point that is a made link is followed into its target
    (co-final-product-425-C1-5)."""
    out: list[str] = []
    follows = False
    index = 0
    while index < len(args):
        word = args[index]
        if _is_leading_option(word):
            follows = follows or word in ("-H", "-L")
            index += 2 if word in ("-O", "-D") else 1
            continue
        if word.startswith("-") or word in ("!", "(", ")"):
            break
        out.append(word)
        index += 1
    return out, follows


def _followed_link(operand: str, where: str, links) -> list[str]:
    """The targets a link-following ``find`` (``-L``, ``-H``) reaches at a
    start point that names one of the command's own made links: the link's
    target judged as a folder is, its entries beside it, as the overlay's
    closing-separator reading judges a remover's operand
    (co-final-product-425-C1-5)."""
    if not links or not operand or "$" in operand or "`" in operand:
        return []
    text = operand if os.path.isabs(operand) else os.path.join(where, operand)
    norm = os.path.normpath(text)
    for landing, pointed in links:
        if norm == landing:
            through = _resolve_through(pointed, links)
            return [through, *_folder_children(through)]
    return []


def carried_unread(segment, landings) -> tuple[str, ...]:
    """The landings a carrier sets down at its destination (ORCH-2092's (C)):
    a ``mv``, and a ``cp`` that keeps the links it reads, take a link whose
    landing the unread-link clause holds and move it — the destination joins
    the record of landings the write behind the link is read against, one
    hop, the shapes the overlay's own carrier reads. The words are expanded
    through the names the command gave, as the reader expands a target; a
    word in which one reference stays unknown carries nothing. Never
    raises."""
    try:
        program, args = _busybox_call(segment.program, list(segment.args))
        if program not in ("mv", "cp") or (program == "cp"
                                           and not _cp_keepers(args)):
            return ()
        to_dir, trimmed = _target_dir_reading(program, args)
        held = _held(segment)
        places = ((segment.where,) if segment.where
                  else tuple(getattr(segment, "placements", ()) or ("",)))
        carriers: list[tuple[str, str]] = []
        for reading in _readings(segment, held):
            read_words = [_expand(word, reading) for word in trimmed]
            operands = _operands(read_words)
            if to_dir is not None:
                shapes = [(source,
                           os.path.join(to_dir, os.path.basename(source)))
                          for source in operands]
            elif len(operands) == 2:
                shapes = [(operands[0], operands[1])]
            else:
                shapes = []
            carriers.extend(shapes)
        moved: list[str] = []
        for source, destination in carriers:
            if _unread_word(destination):
                continue
            for place in places or ("",):
                srctext = source if os.path.isabs(source) else (
                    os.path.join(place, source) if place else "")
                if not srctext:
                    continue
                srcnorm = os.path.normpath(srctext)
                hit = None
                under = ""
                for landing in landings:
                    if srcnorm == landing:
                        hit, under = landing, ""
                        break
                    if srcnorm.startswith(landing + os.sep):
                        if hit is None or len(landing) > len(hit):
                            hit = landing
                            under = srcnorm[len(landing):].lstrip(os.sep)
                if hit is None:
                    continue
                dsttext = destination if os.path.isabs(destination) else (
                    os.path.join(place, destination) if place else "")
                if not dsttext:
                    continue
                dstnorm = os.path.normpath(dsttext)
                carried = os.path.join(dstnorm, under) if under else dstnorm
                if carried not in moved:
                    moved.append(carried)
        return tuple(moved)
    except Exception:  # a reading fault carries nothing
        return ()


def _read(seg: Segment, names, where=None, plain=None, empty=None) -> list[str]:
    """The write targets of ``seg``, its words read against ``names`` at
    ``where`` — the segment's own when no place is given. The targets the
    call's own operands name enter ``plain`` beside the answer when it is
    asked for: the targets its redirects give never do (ORCH-1770, the
    pass-over of a call that acts on the link itself). The operand and
    redirect words taken as targets whose glob expands to nothing on disk
    enter ``empty`` when it is asked for, the overlay's reading of the glob
    beneath a made link (co-final-product-425-C1-2)."""
    found: list[str] = []
    where = where if where is not None else (seg.where or "")

    def add(word: str) -> None:
        _add(found, word, where, empty)

    for redirect in seg.redirects:
        target = _redirect_target(redirect.op, _expand(redirect.target, names))
        if target:
            add(target)
    mark = len(found)  # the redirects' targets: everything after is the call's own

    def _finish():
        if plain is not None:
            plain.extend(found[mark:])
        return _clean(found)

    args = [_expand(arg, names) for arg in seg.args]
    seg = replace(seg, args=tuple(args))
    # The program by its own name, wherever it is mounted: /usr/bin/git is
    # git for every rule that reads this (S4R-rules-7); busybox names the
    # real program its first argument (ORCH-1698's (g)).
    program, args = _busybox_call(seg.program, args)
    if program == "xargs" and args:
        # A remover behind ``xargs`` is read as the plain one (ORCH-1700's
        # write-reader half): the call xargs runs is the call typed beside
        # it, the options that take a value read past the word that holds
        # it; an option word the tables do not know is read both ways, as a
        # flag and with the word after it for its value, and the targets of
        # both readings are judged (the ruling (T4)); an operand the
        # wrapper takes from its standard input is not read (the limit the
        # page names). The segment's own redirect targets are judged beside
        # the wrapped call's targets (co-final-product-357-C1-2).
        wrapped_found: list[str] = []
        for rest in _xargs_calls(list(args)):
            if not rest:
                continue
            wrapped = replace(seg, program=rest[0], args=tuple(rest[1:]),
                              redirects=())
            wrapped_found.extend(_read(wrapped, names, where, plain, empty))
        return _clean(found[:mark] + wrapped_found)
    if program == "dd":
        for arg in args:
            if arg.startswith("of="):
                add(arg[3:])
        return _finish()
    if program == "curl":
        # ``-O``/``--remote-name`` are flags, not value-taking options: the
        # file they write is named after the URL and is no path the parse
        # guesses (the finding WR-rules-order-6).
        for name, value in _option_pairs(args, ("-o", "--output")):
            if value:
                add(value)
        return _finish()
    if program == "wget":
        for name, value in _option_pairs(args, ("-O", "--output-document")):
            if value:
                add(value)
        return _finish()
    if program == "patch":
        # The output the call names is a write target beside the operands
        # the call keeps (ORCH-1793): ``-o <file>``, ``-o<file>``,
        # ``--output <file>`` and ``--output=<file>`` alike, as curl's
        # ``-o`` and wget's ``-O`` are read.
        for _name, value in _option_pairs(args, ("-o", "--output")):
            if value:
                add(value)
    if program == "find" and "-delete" in args:
        # ``find`` removes what it names when ``-delete`` stands: the start
        # points are removal targets, read as ``rm``'s operands are, the
        # expression's words no paths (ORCH-2092's (A)). GNU ``find`` reads
        # its leading options first, and with ``-L`` or ``-H`` follows a
        # start point that is a made link into its target, whose entries the
        # deletion empties (co-final-product-425-C1-5).
        starts, follows = _find_leading(args)
        links = getattr(seg, "links", ())
        for operand in starts:
            add(operand)
            if follows:
                for path in _followed_link(operand, where, links):
                    add(path)
        return _finish()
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
                    add(value)
        if letters & {"c", "r", "u", "A"} or longs & {"create", "append",
                                                      "update", "concatenate"}:
            _tar_archive(found, args, where, empty)
        return _finish()
    if program == "git":
        _git_targets(found, gitcmd.read(seg), where, empty)
        return _finish()
    if program in ("cp", "mv", "ln", "rsync", "install"):
        # rsync and install read like cp: the destination is ``-t``'s
        # directory or the last operand, the sources are read, not written
        # (the finding WR-rules-order-6); ``install -d`` creates every
        # operand as a directory.
        if program == "install" and "-d" in args:
            for operand in _operands(args):
                add(operand)
            return _finish()
        _copy_like(found, program, args, where,
                   getattr(seg, "links", ()), getattr(seg, "folders", ()),
                   empty)
        return _finish()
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
            add(operand)
    return _finish()


#: The ``xargs`` options whose value is the word after them (ORCH-1700).
_XARGS_VALUE_SHORTS = frozenset("nLPsdEaI")
_XARGS_VALUE_LONGS = frozenset((
    "--max-args", "--max-procs", "--max-chars",
    "--delimiter", "--arg-file",
))

#: The ``xargs`` option words known as plain flags, which never take a
#: separate word: the true flags, and the options whose value is optional
#: and bound when joined (``-e``, ``-i``, ``-l``, ``--eof``, ``--replace``,
#: ``--max-lines``: GNU's ``-l[max-lines]``,
#: ``--max-lines[=max-lines]``) — the word after them is the program, so
#: ``xargs -i echo rm f`` runs ``echo`` and writes nothing (ORCH-1981, the
#: ruling (T4)).
_XARGS_PLAIN_FLAGS = frozenset((
    "-0", "-r", "-t", "-x", "-p", "-o",
    "--null", "--no-run-if-empty", "--verbose", "--exit", "--interactive",
    "--open-tty", "--show-limits",
    "-e", "-i", "-l", "--eof", "--replace", "--max-lines",
))

#: The readings' cap of the both-ways rule: an unknown option doubles the
#: readings, and no command of the cells holds more than four.
_XARGS_READINGS_CAP = 16

#: The letters of ``xargs``' plain flags that stand alone in a cluster, and
#: the letters whose option takes a value written fused into its own word:
#: the required values (``-n1``) and the optional ones GNU binds only when
#: joined (``-i{}``, ``-l1``, ``-e_``) — the ruling (Q4).
_XARGS_FLAG_LETTERS = frozenset("0rtxpo")
_XARGS_JOINED_LETTERS = frozenset("eil")


def _xargs_short_word(word: str) -> str | None:
    """The reading of one short option word longer than two characters (the
    ruling (Q4)): ``"flags"`` when every letter is a plain flag's
    (``-0r``, ``-r0t``), ``"fused"`` when a cluster of plain flags ends in a
    value-taking letter whose value is written fused (``-0n1``, ``-tn1``) or
    the first letter itself is one (``-n1``, ``-i{}``) — both are one word,
    the word after them the program. A cluster that ends in a required-value
    letter with nothing written after it (``-0n``, ``-tn``) takes that
    option's value from the word after it, the one beside the program: the
    answer ``"split"`` reads the next word as the value and the word after
    it as the program, as GNU getopt does (``xargs -0n 1 rm f`` runs
    ``rm f``) — one word is only a cluster whose value is written fused.
    ``None`` for a word no table knows, which is read both ways as
    before."""
    body = word[1:]
    index = 0
    while index < len(body) and body[index] in _XARGS_FLAG_LETTERS:
        index += 1
    if index == len(body):
        return "flags"
    if body[index] in _XARGS_VALUE_SHORTS:
        return "fused" if index + 1 < len(body) else "split"
    if body[index] in _XARGS_JOINED_LETTERS:
        return "fused"
    return None


def _xargs_calls(args: list[str]) -> list[list[str]]:
    """The calls ``xargs`` may run, the closed rule of the wrapper's option
    words (ORCH-1700's ruling, (T4), and the round of
    co-final-product-357-r2-C1-1): an option word the tables do not know is
    read both ways, as a flag and as an option with a separate value, and
    the targets of both readings are judged. A word of the plain-flag table
    (``-0``, ``-r``, ``-e``, ``-i``, ``--eof``, ``--replace``,
    ``--max-lines`` and their kin) is read as a flag alone, for the word
    after it is the program (ORCH-1981). An option the tables know as
    value-taking takes the word after it (``-n 1``, ``--max-args 1``); a
    long option written with ``=`` (``--max-args=1``) is one word. A short
    word of more than two characters is one word of its own: a word whose
    every letter is a plain flag's is a plain flag (``-0r``, ``-r0t``), and
    a cluster that ends in a value-taking letter with its value written
    fused — the first letter a value letter among them (``-n1``, ``-P4``,
    ``-i{}``, ``-0n1``) — is that option with the rest of its word for the
    fused value; the word after either is the program. A cluster that ends
    in a required-value letter with nothing written after it (``-0n``,
    ``-tn``) takes the word after it for that option's value and the word
    beside the program: ``xargs -0n 1 rm f`` runs ``rm f`` (the ruling
    (Q4), co-final-product-425-C1-1)."""
    out: list[list[str]] = []
    _walk_xargs(args, out, 0)
    return out or [list(args)]


def _walk_xargs(rest: list[str], out: list[list[str]], doubled: int) -> None:
    """One reading of the option words walked, its completions gathered: a
    value-taking option reads the word after it, a plain flag takes none,
    and an unknown option is read both ways — the plain-flag reading always,
    the separate-value reading beside it, until the readings' cap."""
    if not rest or not rest[0].startswith("-") or len(rest[0]) <= 1 \
            or doubled > 4 or len(out) >= _XARGS_READINGS_CAP:
        out.append(list(rest))
        return
    word = rest[0]
    tail = rest[1:]
    if word.startswith("--"):
        name = word.split("=", 1)[0]
        if "=" not in word and name in _XARGS_VALUE_LONGS and tail:
            _walk_xargs(tail[1:], out, doubled)          # the word after it
            return
        if "=" not in word and name in _XARGS_PLAIN_FLAGS:
            _walk_xargs(tail, out, doubled)              # a plain flag takes no word
            return
        if "=" in word:
            _walk_xargs(tail, out, doubled)              # the fused spelling
            return
    elif len(word) == 2 and word[1] in _XARGS_VALUE_SHORTS:
        if tail:
            _walk_xargs(tail[1:], out, doubled)
        else:
            out.append([])
        return
    elif word in _XARGS_PLAIN_FLAGS:
        _walk_xargs(tail, out, doubled)                  # a plain flag takes no word
        return
    elif len(word) > 2 and _xargs_short_word(word) == "split":
        if tail:
            _walk_xargs(tail[1:], out, doubled)          # the value, then the program
        else:
            out.append([])
        return
    elif len(word) > 2 and _xargs_short_word(word) is not None:
        _walk_xargs(tail, out, doubled)                  # one word: the word after it is the program
        return
    _walk_xargs(tail, out, doubled)                  # the plain flag reading
    if tail:
        _walk_xargs(tail[1:], out, doubled + 1)      # the separate-value reading


def write_words(seg: Segment) -> tuple[str, ...]:
    """The words ``seg`` writes by, as the call spells them: the target of
    every file-writing redirect (:func:`_redirect_target`'s answer) and the
    operands the write reader takes as targets, the segment's interior
    included — the unread-word write of the unread-link clause reads them
    (ORCH-1698's (f), the cure the ruling (T2) keeps; they are left in
    place although the clause of user row 126 that shared them is out).
    Never raises."""
    try:
        return tuple(_write_words(seg))
    except Exception:  # a reading fault keeps the unread word silent
        return ()


def _write_words(seg: Segment) -> list[str]:
    """One segment's write words, the interior's walked depth first."""
    words = [redirect.target for redirect in seg.redirects
             if _redirect_target(redirect.op, redirect.target)]
    program, args = _busybox_call(seg.program, list(seg.args))
    in_place = (
        program == "sed" and any(_sed_in_place(arg) for arg in args)
    ) or (
        program == "perl" and any(_perl_in_place(arg) for arg in args)
    )
    if program in ("cp", "mv", "ln", "rsync", "install"):
        if program == "install" and "-d" in args:
            words.extend(_operands(args))
        else:
            to_dir, _rest = _target_dir_reading(program, args)
            if to_dir is not None:
                words.append(to_dir)
            else:
                operands = _operands(args)
                if operands:
                    words.append(operands[-1])
    elif program == "dd":
        words.extend(arg[3:] for arg in args if arg.startswith("of="))
    elif program in ("curl", "wget", "patch"):
        marks = {"curl": ("-o", "--output"),
                 "wget": ("-O", "--output-document"),
                 "patch": ("-o", "--output")}[program]
        for _name, value in _option_pairs(args, marks):
            if value:
                words.append(value)
    elif in_place or program in _WHOLE_ARG_WRITERS:
        trimmed = _without_option_value(list(args),
                                        _VALUE_OPTIONS.get(program, ()))
        operands = _operands(trimmed)
        if program == "sed" and not _has_script_option(args) and operands:
            operands = operands[1:]
        if program == "perl" and not _perl_scripted(list(seg.args)) \
                and operands:
            operands = operands[1:]
        words.extend(operands)
    for inner in seg.inner or ():
        words.extend(_write_words(inner))
    return words


def _git_targets(found: list[str], call, where: str, empty=None) -> None:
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
            _add(found, operand, at, empty)
        return
    if verb == "mv":
        _copy_like(found, "mv", _without_option_value(tail, ()), at,
                   empty=empty)
        return
    if verb in ("checkout", "restore"):
        _checkout_targets(found, verb, tail, at, empty)


def _tar_archive(found: list[str], args: list[str], where: str,
                 empty=None) -> None:
    """The archive a ``tar -c`` writes: the value of ``-f``/``--file``,
    separate, ``--file=`` attached, or bundled last (``-czf out.tar``);
    ``-`` — the standard stream — writes nothing."""
    index = 0
    while index < len(args):
        arg = args[index]
        if arg in ("-f", "--file"):
            if index + 1 < len(args) and args[index + 1] != "-":
                _add(found, args[index + 1], where, empty)
            index += 2
            continue
        if arg.startswith("--file="):
            value = arg[len("--file="):]
            if value:
                _add(found, value, where, empty)
            index += 1
            continue
        if (arg.startswith("-") and not arg.startswith("--") and len(arg) >= 3
                and arg.endswith("f") and index + 1 < len(args)
                and args[index + 1] != "-"):
            _add(found, args[index + 1], where, empty)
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


def _checkout_targets(found: list[str], verb: str, tail: list[str],
                      where: str, empty=None) -> None:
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
        _add(found, operand, where, empty)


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


def _add(found: list[str], word: str, where: str, empty=None) -> None:
    """Resolve one as-typed path against ``where`` and append it, glob words
    expanded. A word that expands at run time, or a relative one with an
    unknown ``where``, names no file and is left out (decision D5). A glob
    word that expands to nothing is recorded in ``empty`` when one is given:
    the disk holds no entry at a landing the command itself makes, and the
    overlay's reading expands the word at the link's target there
    (co-final-product-425-C1-2)."""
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
        if empty is not None and not hits:
            empty.append(word)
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


#: The programs whose ``-t`` takes a directory: a short bundle whose last
#: letter is ``t`` reads as the directory option with the next word for its
#: value (co-final-product-303-C2-3). ``rsync``'s ``-t`` is ``--times`` and
#: takes no value, so its reading stays the plain one.
_BUNDLE_T_PROGRAMS = ("cp", "mv", "ln", "install")


def _target_dir_reading(program, args):
    """``(value, args_without_it)`` for the destination-directory option of
    the copy-like readers: ``-t <dir>``, ``-tdir``, ``--target-dir=d`` and
    ``--target-directory`` as they always read, and — for the programs whose
    ``-t`` takes a directory, when those plain spellings name no value — a
    short bundle whose last letter is ``t`` with the next word for its value
    (``cp -ft d s``, ``install -Dt d s``, ``ln -st d s``), a bundle that
    holds ``t`` before its end taking the rest of its own word (``-ftd``).
    For a program whose ``-t`` is no directory option the plain reading
    stands."""
    to_dir = _option_value(args, _TARGET_DIR_OPTIONS)
    trimmed = _without_option_value(args, _TARGET_DIR_OPTIONS)
    if program not in _BUNDLE_T_PROGRAMS or to_dir is not None:
        return to_dir, trimmed
    index = 0
    while index < len(args):
        arg = args[index]
        if (arg.startswith("-") and not arg.startswith("--") and len(arg) > 2
                and "t" in arg[1:] and arg[1:arg.find("t") + 1].isalpha()):
            stop = arg.find("t")
            if stop == len(arg) - 1 and index + 1 < len(args):
                return args[index + 1], [*args[:index], *args[index + 2:]]
            if stop < len(arg) - 1:
                return arg[stop + 1:], [*args[:index], *args[index + 1:]]
        index += 1
    return to_dir, trimmed


def _copy_like(found: list[str], program: str, args: list[str], where: str,
               links=(), folders=(), empty=None) -> None:
    """``cp``, ``mv`` and ``ln``: the destination is ``-t``'s directory (the
    source's base name there) or the last operand — inside an existing
    directory, the base name of each source beside it, the destination
    question answered by one resolver: a landing of the command's own links
    whose target is a folder, and a folder an earlier segment makes by
    ``mkdir``, answer as a folder answers, the write landing beneath the
    link's target (ORCH-1698). ``mv``'s sources go too: they stop being what
    they were. A destination glob that expands to nothing is recorded in
    ``empty`` when it is asked for, the overlay's reading beneath a made
    link (co-final-product-425-C1-2)."""
    to_dir, trimmed = _target_dir_reading(program, args)
    operands = _operands(trimmed)
    if to_dir is not None:
        for source in operands:
            if program == "mv":
                _add(found, source, where, empty)
            _add(found, os.path.join(to_dir, os.path.basename(source)),
                 where, empty)
        return
    if not operands:
        return
    destination = operands[-1]
    sources = operands[:-1]
    if program == "mv":
        for source in sources:
            _add(found, source, where, empty)
    answer = None
    if sources:
        answer = _folder_answer(destination, (where,) if where else (),
                                links, folders)
    if sources and (answer is not None or _is_dir(destination, where)):
        folder = (answer[1] if answer is not None and answer[0] == "landing"
                  else destination)
        for source in sources:
            _add(found, os.path.join(folder, os.path.basename(source)),
                 where, empty)
    else:
        _add(found, destination, where, empty)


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


def whole_directory_targets(seg: Segment) -> tuple[str, ...]:
    """The targets of ``seg`` whose whole directory the call takes (finding
    ORCH-591, the narrowed directory clause): the source operands of ``mv``
    and of ``git mv`` — a move takes its source whole; the operands of
    ``rm`` with a recursive option and of ``git rm`` with ``-r``; and the
    destination entry of ``cp``, ``rsync`` or ``install`` where that entry
    stands as a directory — a copy over a standing directory takes every
    file it holds. Read by the reader's own readings: a busybox spelling
    names the real program, a call behind ``xargs`` is read as the plain
    one, and what the segment runs inside itself — a subshell, a
    substitution, a shell interpreter's command string — is read beside it,
    as :func:`inner_targets` reads it. Every other program the reader names
    a target for — a ``find``, ``touch``, a restore, a redirect, an
    archiver — is answered by no word here: its targets are judged as the
    single targets they are. A word is expanded with no names and read at
    the segment's own place, absolute in the answer; a glob is expanded; a
    name the command itself assigned, and the candidate placements of a
    segment the reader cannot place, are not read — the limit the round's
    record names, the clause not widened for 1.0. Never raises: a parse
    fault answers nothing, as the other readers answer."""
    try:
        found: list[str] = []

        def mv_sources(add, args) -> None:
            """The operands ``mv`` takes whole: every operand but the last,
            or every operand where ``-t`` names the destination directory."""
            to_dir, trimmed = _target_dir_reading("mv", args)
            operands = _operands(trimmed)
            if to_dir is not None:
                for source in operands:
                    add(source)
            elif operands:
                for source in operands[:-1]:
                    add(source)

        def walk(segment: Segment) -> None:
            for inner in segment.inner or ():
                walk(inner)
            program, args = _busybox_call(
                segment.program, [_expand(arg, {}) for arg in segment.args]
            )
            where = segment.where or ""

            def add(word: str) -> None:
                _add(found, word, where, None)

            if args and program == "xargs":
                for rest in _xargs_calls(list(args)):
                    if rest:
                        walk(replace(segment, program=rest[0],
                                     args=tuple(rest[1:]), redirects=(),
                                     inner=()))
                return
            shorts = "".join(
                arg[1:] for arg in args
                if arg.startswith("-") and not arg.startswith("--")
            )
            longs = {
                arg.split("=", 1)[0] for arg in args if arg.startswith("--")
            }
            if program == "mv":
                mv_sources(add, args)
            elif program == "rm" and (
                "r" in shorts or "R" in shorts or "--recursive" in longs
            ):
                for operand in _operands(args):
                    add(operand)
            elif program in ("cp", "rsync", "install"):
                if program == "install" and "-d" in args:
                    return
                to_dir, trimmed = _target_dir_reading(program, args)
                if to_dir is not None:
                    if _is_dir(to_dir, where):
                        add(to_dir)
                else:
                    operands = _operands(trimmed)
                    if operands and _is_dir(operands[-1], where):
                        add(operands[-1])
            elif program == "git":
                call = gitcmd.read(segment)
                if call is None:
                    return
                tail = list(call.rest)
                gshorts = "".join(
                    word[1:] for word in tail
                    if word.startswith("-") and not word.startswith("--")
                )
                if call.verb == "mv":
                    mv_sources(add, _without_option_value(tail, ()))
                elif call.verb == "rm" and (
                    "r" in gshorts or "--recursive" in tail
                ):
                    for operand in _operands(
                        _without_option_value(tail, _VALUE_OPTIONS["git"])
                    ):
                        add(operand)

        walk(seg)
        return tuple(_clean(found))
    except Exception:  # a parse fault passes, never crashes the rule
        return ()
