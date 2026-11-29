"""The paths one call reads (plan ``rewrite/plans/widen/wave-1/walls-read.md`` 3.2).

The one reader of what a command reads, the model of :mod:`vsdd.hooks.writes`
(the one reader of what a command writes). Everything here answers paths and
never raises, but :func:`file_address` raises :class:`AddressUnreadable`
(D9, as the plan's 3.2 promises), and :func:`recursive_roots` lets every
fault leave as a ``rule_error`` — the recorded departure from 3.2 (finding
WR-walls-read-C2-2).

By the same decision shape as ``writes`` (ORCH-8), the rule blocks only a
read whose path this reader returns: a word, an input redirect or a ``file:``
address that names a path, a ``vsdd`` read command, and — for a row that
denies a product class — a recursive search root. What reaches the path
another way (a variable, a substitution, a script, ``git show``) passes; the
limit is written in the rule's spec file ([[rule:read-walls]]).

Words that expand at run time — ``$``, a backtick — name no guessable file
and are left out; glob words (`*`, ``?``, ``[``) are expanded with
:mod:`glob`, 200 paths at most, sorted. Relative paths resolve against the
segment's ``where``; a segment with an unknown ``where`` contributes only
absolute spellings.
"""

from __future__ import annotations

import glob as _glob
import os
import re

from .shell import (
    HEREDOC_SHELL_READERS,
    Segment,
    parse,
    shell_command_string,
)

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
_RECURSIVE_PROGRAMS = ("find", "du", "tree", "rg")
_RECURSIVE_LONG_FLAGS = ("--recursive", "--dereference-recursive")

class AddressUnreadable(ValueError):
    """A ``file:`` address the reader cannot resolve (D9): a host other than
    ``localhost``, a relative form, a bad escape."""


# --- the paths one segment reads (5.4 S1) -------------------------------------


def read_targets(seg: Segment, home: str = "") -> tuple[str, ...]:
    """The absolute paths ``seg`` reads, in word order, by 5.4 S1: the words
    of the arguments (R1) and of ``x=value`` values (R2), the target of an
    input redirect (R3), the ``file:`` addresses among them (R4) and the
    targets inside the command string of a shell the segment runs, one level
    (R5). ``()`` on any internal fault — a reader must never take the rule
    down."""
    try:
        return tuple(_segment_targets(seg, home, depth=0))
    except Exception:
        return ()


def _segment_targets(seg: Segment, home: str, depth: int) -> list[str]:
    found: list[str] = []
    where = seg.where or ""
    # R3: input redirects
    for redirect in seg.redirects:
        base = redirect.op.lstrip("0123456789")
        if base in ("<", "<>"):
            _collect_text(found, redirect.target, where, home)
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
        # R4: a file: address in the word replaces the word's own reading
        address = _address_or_none(arg)
        if address:
            _collect_text(found, address, where, home)
        else:
            # R1: the word itself
            _collect_text(found, arg, where, home)
        # R2: the value of an assignment or a long option
        if "=" in arg and not arg.startswith("-"):
            name, _sep, value = arg.partition("=")
            if name and value:
                _collect_text(found, _address_or_word(value), where, home)
        elif arg.startswith("--") and "=" in arg:
            _sep, _eq, value = arg.partition("=")
            if value:
                _collect_text(found, _address_or_word(value), where, home)
    # R2: the value of a leading assignment (the parse moves it out of args)
    for _name, value in seg.assignments:
        _collect_text(found, _address_or_word(value), where, home)
    if string:
        inner = parse(string, seg.where)
        if not inner.opaque:
            for nested in inner.segments:
                found.extend(_segment_targets(nested, home, depth=1))
    return _dedupe(found)


def _address_or_word(value: str) -> str:
    """One candidate value for R2: its file: address when the value names
    one, else the value itself."""
    address = _address_or_none(value)
    return address if address else value


def _collect_text(found: list[str], text: str, where: str, home: str) -> None:
    """One candidate text through S1's filters: dropped when empty, an option,
    an expansion or a backtick word; ``~`` takes ``home``; a relative word
    takes ``where``; a glob word expands, sorted, capped."""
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
        found.extend(sorted(hits)[:_MAX_EXPANDED])
        return
    found.append(os.path.abspath(absolute))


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
    is one (D13); else the segment's read targets that are existing
    directories, or the segment's ``where`` when it has none. No fault is
    answered ``()``: every fault leaves as a ``rule_error`` (finding
    WR-walls-read-C2-2), which is what T29 holds."""
    if not _is_recursive(seg):
        return ()
    targets = _segment_targets(seg, home, depth=0)
    directories = [t for t in targets if os.path.isdir(t)]
    if directories:
        return tuple(_dedupe(directories))
    return (seg.where,) if seg.where else ()


def _is_recursive(seg: Segment) -> bool:
    program = os.path.basename(seg.program) if seg.program else ""
    if program in _RECURSIVE_PROGRAMS:
        return True
    if program in ("grep", "egrep", "fgrep", "ls"):
        wanted = "rR" if program != "ls" else "R"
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
