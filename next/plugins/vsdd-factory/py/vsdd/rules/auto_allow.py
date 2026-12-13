"""The auto-allow rule ([[rule:auto-allow]]; plan widen wave 1 ``auto-allow.md``).

Approves the plugin's own routine tool calls so that unattended runs do not
stop on permission prompts, at the scope the project chose in
``[hooks.rules.auto-allow] scope``: ``off``, ``core`` or ``extended``. It is
the one mechanism for decision D4.

ORCH-3: every Bash decision is a match of the whole raw command text against
a positive grammar (:func:`read_command`), never a parse that found nothing
dangerous. :func:`shell.parse` is the second gate: a permit needs the parse
to agree call for call (D3). What the grammar does not read meets the
ordinary permission prompt — nothing is refused.

The rule returns :class:`~vsdd.hooks.model.Permit` only; the runner honours a
Permit when no rule returned ``Block`` or ``Advise`` (``emit.finish``, D2),
and a row that rests on another rule's judgement asks that rule through
``ctx.judges`` — so a call a wall or a gate would block is never approved.
"""

from __future__ import annotations

import importlib
import os
import re
from dataclasses import dataclass
from pathlib import Path

from ..hooks import caller as _caller
from ..hooks import registry as _registry
from ..hooks import webcalls as _webcalls
from ..hooks.model import Permit
from ..hooks.shell import first_reading

__all__ = [
    "SCOPES",
    "ARGUMENT_PATTERN",
    "Call",
    "Opt",
    "GIT",
    "FAMILY",
    "READ",
    "read_command",
    "check",
]

#: The scopes, weakest first; a row of scope ``s`` applies when the configured
#: scope's index is at least ``s``'s.
SCOPES = ("off", "core", "extended")

_CORE = SCOPES.index("core")
_EXTENDED = SCOPES.index("extended")

#: The MCP atoms the ``web`` and ``loopback-browser`` rows judge at
#: ``extended`` (3.5): taken from :data:`registry.TOOL_ATOMS`, the one home,
#: never spelled a second time (WR-rules-secrets-11).
_RESEARCH_ATOM = next(
    (atom for atom in _registry.TOOL_ATOMS if "perplexity" in atom), ""
)
_BROWSER_ATOM = next(
    (atom for atom in _registry.TOOL_ATOMS if "playwright" in atom), ""
)

#: The configured command keys approved at ``core`` (D5, decision D39
#: answer 11); the other string keys of ``[commands]`` at ``extended`` — never
#: ``test_report`` (finding P3SEAM-09).
_CORE_COMMAND_KEYS = ("build", "test")
_NEVER_COMMAND_KEYS = ("test_report",)

_MAX_TEXT = 8192


# ============================================================================
# 3.2 The token grammar
# ============================================================================

#: One argument of ORCH-2's grammar, the hook core's one spelling of it
#: (WB-auto-allow-4, finding STACK-hook-core-2): the same object
#: ``hooks/caller.py`` publishes, never a second literal. The lexer below
#: extends the pattern's grammar with the double-quoted literal, the
#: ``&&``/``|`` joiners and the ``2>&1`` dup, which the one-argument pattern
#: does not speak; :func:`_decode` accepts every other token exactly when
#: this pattern matches it and, where the token holds a single-quoted
#: literal, that literal is one run (fix-hook-caller-C1-1). The cross test
#: with hook-core ties the reader to the pattern's one-run subset
#: differentially, over random tokens.
ARGUMENT_PATTERN = _caller.ARGUMENT_PATTERN

#: The same pattern, compiled: the decoder's acceptance rule for a token
#: that is no double-quoted literal (STACK-hook-core-2); the one-run rule on
#: a single-quoted literal is the decoder's own, in :func:`_decode`.
_ARGUMENT_RE = re.compile(ARGUMENT_PATTERN)

#: The bare revision word of the git-read rows `log` and `diff` (ORCH-1579,
#: the ruling L-1): `HEAD` with its `~<n>` walks and its `^2` hops to the
#: ruled depth — `HEAD~<a>^2~<b>^2~<c>` is the deepest form — and a range
#: `<one>..<other>` of two of them; no other spelling of an operand either
#: row did not take already, and no other row (the wide reading of a word is
#: :func:`_assemble`'s, for those two subcommands alone).
_REV_WORD = r"HEAD(?:~\d+(?:\^2(?:~\d+(?:\^2(?:~\d+)?)?)?)?)?"
_REV_WORD_RE = re.compile(_REV_WORD + "(?:" + "\\." + "\\." + _REV_WORD + ")?")

#: The bare-word characters: the safe set of the core's one-argument pattern,
#: unchanged by the widening (ORCH-1579). ``~`` and ``^`` are no bare-word
#: characters — not for the program word, not for :func:`_quote_start`'s scan
#: and so not for the bare prefix of a double-quoted literal. They are taken
#: only inside a bare run with no quote, which :func:`_read_raw` binds to the
#: HEAD forms of :data:`_REV_WORD_RE` — the wide reading, given to the git
#: rows `log` and `diff` alone by :func:`_assemble` (the rows `status` and
#: `add`, `cat` and the rest answer as they answered on the base a5bc8c05).
_BARE = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_@%+=:,./-")
_BARE_FIRST = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_./")
_CONTROL = frozenset(chr(c) for c in range(0x00, 0x20)) | frozenset(chr(0x7F))
_DOUBLE_FORBIDDEN = frozenset('"$`\\!') | _CONTROL
_SINGLE_FORBIDDEN = frozenset("'") | _CONTROL


@dataclass(frozen=True)
class Call:
    """One call of a :func:`read_command` text. ``args`` holds the decoded
    arguments (quotes removed), ``raw`` the tokens as typed, ``joiner`` the
    operator before the call (``""``, ``"&&"``, ``"|"`` or ``";"``, the first
    call's is ``""``), ``dup`` whether the call's last token is ``2>&1``, and
    ``drop`` whether it is ``2>/dev/null`` — the null-device token of the
    round fix-wave-read-permits, only on a look call, only last."""

    program: str
    args: tuple[str, ...]
    raw: tuple[str, ...]
    joiner: str
    dup: bool
    drop: bool = False


def read_command(text: str) -> tuple[Call, ...] | None:
    """The calls of one Bash command text, or ``None``.

    The whole text must match the token grammar: tokens separated by spaces
    or tabs — ``&&``, ``|``, ``;``, ``2>&1``, ``2>/dev/null`` and words. A
    word is a bare word of the
    safe characters (not starting ``=``), or a bare prefix ending ``=``
    followed by one single- or double-quoted literal. A single-quoted literal
    holds no ``'`` and no character below U+0020 or U+007F (ORCH-2's); a
    double-quoted one none of ``" $ ` \\ !`` and no such control character.
    ``&&``, ``|`` and ``;`` separate calls and never stand first, last or
    together; ``2>&1`` and ``2>/dev/null`` are only the last token of a call.
    A call's first token is a bare
    word with no ``=``, beginning with a letter, a digit, ``_``, ``.`` or
    ``/``. A bare HEAD-form word (`HEAD`, its `~<n>` walks and `^2` hops to
    the ruled depth, a range of two of them — :data:`_REV_WORD_RE`) is a word
    of one `git` call whose subcommand is `log` or `diff`, standing as an
    operand of the subcommand before its `--` — never as the `-C` folder, the
    value of a valued option or a path after `--` — through the wide reading
    of :func:`_git_read_wide` (ORCH-1579); under any other program or
    subcommand the text stays outside the grammar, as it always was.
    ``None`` for a text outside the grammar or over 8192 characters;
    never an exception.
    """
    try:
        return _read_command(text)
    except Exception:
        return None


def _read_command(text) -> tuple[Call, ...] | None:
    if not isinstance(text, str):
        return None
    if len(text) > _MAX_TEXT:
        return None
    tokens = _tokenise(text)
    if not tokens:
        return None
    calls: list[Call] = []
    current: list[str] = []
    joiner = ""
    trailer = ""  # "", "2>&1" or "2>/dev/null": the call's last token
    for kind, value in tokens:
        if kind == "sep":
            if not current:
                return None  # first or together
            if not _assemble(current, joiner, calls, trailer):
                return None
            current, joiner, trailer = [], value, ""
            continue
        if kind in ("dup", "drop"):
            if trailer:
                # one of them a call, and only last — answer-blind either
                # way: ::_decode already refuses the stray token (measured
                # by the second confirmer of ORCH-731, 2026-12-07)
                return None
            trailer = value
            current.append(value)
            continue
        if trailer:
            # a trailer token is only the last token of a call — answer-blind
            # either way: ::_decode refuses the stray token (the second
            # confirmer of ORCH-731 measured the drop, 2026-12-07)
            return None
        current.append(value)
    if not current:
        return None  # the text ends with a separator
    if not _assemble(current, joiner, calls, trailer):
        return None
    return tuple(calls)


def _assemble(tokens: list[str], joiner: str, calls: list[Call],
              trailer: str = "") -> bool:
    """Decode one call's tokens onto ``calls``: the first token is a bare
    program word with no ``=``; a trailing ``2>&1`` token (always lexed as
    the dup, never as a bare word) makes ``dup``, a trailing ``2>/dev/null``
    (always lexed as the drop) makes ``drop``. False when the call's shape
    is outside the grammar."""
    tokens = list(tokens)
    dup = trailer == "2>&1"
    drop = trailer == "2>/dev/null"
    if trailer:
        tokens.pop()
    if not tokens:
        return False
    program = tokens[0]
    if "=" in program or program[0] not in _BARE_FIRST:
        return False
    if any(char not in _BARE for char in program):
        return False  # the program is a plain bare word, never a quoted literal
    args: list[str] | None = []
    for token in tokens[1:]:
        decoded = _decode(token)
        if decoded is None:
            # the one wide reading of the grammar: a bare HEAD-form word
            # under `git log` or `git diff` (ORCH-1579); no other program,
            # and no other subcommand, is decoded once more
            args = _git_read_wide(tokens[1:]) if program == "git" else None
            break
        args.append(decoded)
    if args is None:
        return False
    raw = tuple(tokens) + ((trailer,) if trailer else ())
    calls.append(Call(program=program, args=tuple(args), raw=raw, joiner=joiner,
                      dup=dup, drop=drop))
    return True


def _git_read_wide(tokens) -> list[str] | None:
    """The words of one ``git`` call decoded once more with the bare
    HEAD-form words admitted (ORCH-1579): the ruled widening serves the
    rows `log` and `diff` alone, so the call must name one of the two
    subcommands — after its ``-C`` folder, when it spells one — and a wide
    word stands only where an operand of the subcommand stands, before
    ``--``: never as the ``-C`` folder, never as the value of a valued
    option, and never after the ``--``. Any word still outside the grammar
    answers ``None``, the ask of the base.
    """
    args: list[str] = []
    wide: list[bool] = []
    for token in tokens:
        wide.append(_decode(token) is None)
        decoded = _decode(token, rev_words=True)
        if decoded is None:
            return None
        args.append(decoded)
    index = 0
    if args[:1] == ["-C"]:
        if len(args) < 2 or wide[1]:
            return None  # the -C folder is no wide word
        index = 2
    if len(args) <= index or args[index] not in ("log", "diff"):
        return None
    row = GIT.get(args[index])
    valued = row.valued if row is not None else ()
    after = False  # past the ``--``
    pending = False  # the word before took this one as its value
    for position in range(index + 1, len(args)):
        if wide[position] and (after or pending):
            return None  # an operand, not a folder, a value or a post-`--` path
        if not after and args[position] == "--":
            after = True
        pending = not after and args[position] in valued
    return args


def _decode(token: str, rev_words: bool = False) -> str | None:
    """The decoded value of one raw token: the quotes of one quoted literal
    removed, a bare ``=``-prefixed quote kept. A token that is no
    double-quoted literal is accepted exactly when the core's one-argument
    pattern matches it (STACK-hook-core-2) and, where the token holds a
    single-quoted literal, that literal is one run (fix-hook-caller-C1-1) —
    the pattern's bare-word, single-quoted-literal and ``=``-prefix rules are
    read from :data:`ARGUMENT_PATTERN`, never spelled a second time; the
    double-quoted literal is this rule's own extension and keeps its own
    rules. A single-quoted literal is one run (fix-hook-caller-C1-1):
    :func:`_read_raw` ends the token at its first closing quote (ORCH-2's
    one-quote rule), so the body between the first quote and the last
    character holds no ``'`` — a joined form is a token the lexer can never
    hand the decoder (tests/unit/test_co_final_product_518_round.py::
    test_the_decoder_takes_one_run_only holds the lexer's own refusal) and
    its decode is not the word the shell gives, so it answers ``None`` and
    the command is asked, never auto-allowed, except a plain ``vsdd`` call,
    which is permitted through :func:`_is_plain_vsdd`.
    With ``rev_words`` a bare HEAD-form word (:data:`_REV_WORD_RE`) is
    accepted beside the pattern — the caller is the wide reading of the git
    rows `log` and `diff` (ORCH-1579) and no other row."""
    start = _quote_start(token)
    if start is not None and start[1] == '"':
        prefix, _quote, body = start
        if any(char in _DOUBLE_FORBIDDEN for char in body):
            return None
        if prefix and (not prefix.endswith("=") or prefix.startswith("=")):
            return None
        return prefix + body
    if _ARGUMENT_RE.fullmatch(token) is None:
        # a bare HEAD-form word is a word only when the caller asks for the
        # wide reading — the git rows `log` and `diff`, never another row
        # (ORCH-1579)
        if not (rev_words and _REV_WORD_RE.fullmatch(token) is not None):
            return None
    if start is None:
        return token
    if start[1] == "'" and "'" in start[2]:
        # one run only (fix-hook-caller-C1-1): the body between the first
        # quote and the last character holds a second quote — the joined form
        # of the widened pattern, which :func:`_read_raw` never cuts (the
        # lexer's own refusal is held by tests/unit/
        # test_co_final_product_518_round.py::test_the_decoder_takes_one_run_only),
        # and whose outer-pair strip would not be the shell's word
        return None
    return start[0] + start[2]


def _quote_start(token: str) -> tuple[str, str, str] | None:
    """Split one token into (bare prefix, quote character, quoted body), or
    ``None`` when the token is a plain bare word. The token ends at its own
    closing quote — :func:`_read_raw` cut it there."""
    index, size = 0, len(token)
    while index < size:
        char = token[index]
        if char == "'" or char == '"':
            if size < 2 or token[-1] != char:
                return None
            return token[:index], char, token[index + 1 : size - 1]
        if char not in _BARE:
            return None
        index += 1
    return None


def _tokenise(text: str) -> list[tuple[str, str]]:
    """The tokens of ``text``: ``("sep", "&&"|"|"|";")``, ``("dup", "2>&1")``
    and ``("word", raw)``. Empty when a character or span is outside the
    grammar."""
    tokens: list[tuple[str, str]] = []
    index, size = 0, len(text)
    while index < size:
        char = text[index]
        if char in " \t":
            index += 1
            continue
        if char == "&":
            if not text.startswith("&&", index):
                return []
            tokens.append(("sep", "&&"))
            index += 2
            continue
        if char == "|":
            tokens.append(("sep", "|"))
            index += 1
            continue
        if char == ";":
            tokens.append(("sep", ";"))
            index += 1
            continue
        if text.startswith("2>&1", index):
            tokens.append(("dup", "2>&1"))
            index += 4
            continue
        if text.startswith("2>/dev/null", index):
            tokens.append(("drop", "2>/dev/null"))
            index += 11
            continue
        word, next_index = _read_raw(text, index)
        if word is None:
            return []
        tokens.append(("word", word))
        index = next_index
    return tokens


def _read_raw(text: str, index: int) -> tuple[str | None, int]:
    """One raw word from ``index``: a bare run, or a bare prefix followed by
    one quoted literal. A quoted body ends at its own quote, and one quote
    closes the token — a quote may not run into another quote or a bare word
    (ORCH-2's one-quote rule). ``~`` and ``^`` stand only inside a bare run
    with no quote, and such a run is a word exactly when it is a bare
    HEAD-form word (:data:`_REV_WORD_RE`, ORCH-1579): the bare prefix of a
    quoted literal and the program word are plain bare words, as they were on
    the base a5bc8c05. ``(None, index)`` when the span is outside the
    grammar."""
    buffer: list[str] = []
    wide = False  # the bare run holds ``~`` or ``^``
    size = len(text)
    while index < size:
        char = text[index]
        if char in " \t" or char == "|" or char == ";" or (
            char == "&" and text.startswith("&&", index)
        ):
            break
        # ``2>&1`` is recognised only at a token start, by the caller's check
        # above; glued to a word (``pytest -q2>&1``, ``x 12>&1``) the ``>`` is
        # no bare character and the text is outside the grammar (WR-3).
        if char in "'\"":
            if wide:
                # a quoted literal's bare prefix is a plain bare word: no
                # ``~`` and no ``^`` reaches it (ORCH-1579)
                return None, index
            quote = char
            body_start = index + 1
            body_end = text.find(quote, body_start)
            if body_end < 0:
                return None, index
            body = text[body_start:body_end]
            forbidden = _SINGLE_FORBIDDEN if quote == "'" else _DOUBLE_FORBIDDEN
            if any(element in forbidden for element in body):
                return None, index
            buffer.append(text[index : body_end + 1])
            index = body_end + 1
            # a quoted literal is followed only by a blank, a joiner or the end
            # (WR-3): the dup glued to the closing quote is, in every shell, the
            # word with the last bare character still attached and a plain
            # ``>&1`` redirect (``'x'2>&1`` runs ``x2``), never ``2>&1``
            if index < size and text[index] not in " \t" and not (
                text.startswith("&&", index) or text[index] in "|;"
            ):
                return None, index
            return "".join(buffer), index
        if char in "~^":
            wide = True
        elif char not in _BARE:
            return None, index
        buffer.append(char)
        index += 1
    word = "".join(buffer)
    if wide and _REV_WORD_RE.fullmatch(word) is None:
        return None, index  # a wide run is a HEAD form or nothing (ORCH-1579)
    return word, index


# ============================================================================
# 3.3 The option grammar
# ============================================================================

@dataclass(frozen=True)
class Opt:
    """The accepted words of one program's options: ``clusters`` are the
    letters a bundled short option may carry (``-rn``), ``valued`` short
    options that take the next word as their value, ``prefixes`` the long
    options that carry a value attached (``--lines=5``), ``numeric`` the
    whole-match patterns for options that carry a number (``-20``, ``-U3``),
    ``long_numeric`` the whole-match patterns for a long word whose value is
    spelled into it and may be no arbitrary text (``--skip=50``, but never
    ``--skip=x`` — ORCH-1579; a count's digits are ASCII digits), and
    ``flags`` the plain words."""

    clusters: str = ""
    valued: tuple[str, ...] = ()
    prefixes: tuple[str, ...] = ()
    numeric: tuple[str, ...] = ()
    long_numeric: tuple[str, ...] = ()
    flags: tuple[str, ...] = ()


def _words(words: tuple[str, ...], opt: Opt) -> tuple[tuple[str, ...], tuple[str, ...]] | None:
    """Split ``words`` into ``(operands, values)`` by ``opt``, or ``None``:
    left to right, after ``--`` all are operands; a word in ``valued`` takes
    the next as its value; a word in ``flags``, a ``--name=…`` whose prefix is
    in ``prefixes``, a short bundle whose letters are all in ``clusters``, and
    a whole match of a ``numeric`` pattern pass; any other word starting
    ``-`` gives ``None``; the rest are operands."""
    operands: list[str] = []
    values: list[str] = []
    end_of_options = False
    index, count = 0, len(words)
    while index < count:
        word = words[index]
        if end_of_options:
            operands.append(word)
            index += 1
            continue
        if word == "--":
            end_of_options = True
            index += 1
            continue
        if word in opt.valued:
            if index + 1 >= count:
                return None  # the value is missing
            values.append(words[index + 1])
            index += 2
            continue
        if word in opt.flags:
            index += 1
            continue
        if word.startswith("--") and any(word.startswith(prefix) for prefix in opt.prefixes):
            index += 1
            continue
        if word.startswith("--") and any(re.fullmatch(pattern, word)
                                         for pattern in opt.long_numeric):
            index += 1
            continue
        if word.startswith("--"):
            return None  # a long word is listed, never a cluster bundle (WR-12)
        if word.startswith("-") and len(word) > 1:
            if all(letter in opt.clusters for letter in word[1:]):
                index += 1
                continue
            if any(re.fullmatch(pattern, word) for pattern in opt.numeric):
                index += 1
                continue
            return None
        operands.append(word)
        index += 1
    return tuple(operands), tuple(values)


def _uses_letter(call: Call, letter: str) -> bool:
    """Whether any bare short option of ``call`` carries ``letter``."""
    return any(
        word.startswith("-") and not word.startswith("--") and letter in word[1:]
        for word in call.args
    )


# --- the git table -----------------------------------------------------------

#: The git subcommands auto-allow approves, with their options (plan 3.3).
#: ``add``, ``commit``, ``rm``, ``mv`` and ``restore`` are family
#: ``git-commit``; ``status``, ``diff`` and ``log`` are ``git-read``. The
#: table is an allow-list over this rule's own token grammar, not a reader of
#: what a git command means: ``merge-guard`` still judges every call.
GIT: dict[str, Opt] = {
    "add": Opt(clusters="Auvn", flags=("--all", "--update")),
    "commit": Opt(
        clusters="aqv",
        valued=("-m", "-am"),
        prefixes=("--message=",),
        flags=("--all", "--quiet", "--amend", "--no-edit", "--allow-empty"),
    ),
    "rm": Opt(flags=("-q", "-f", "--quiet", "--force", "--cached")),
    "mv": Opt(flags=("-f", "--force")),
    "restore": Opt(flags=("--staged", "-S", "--worktree", "-W")),
    "status": Opt(
        clusters="sbz",
        prefixes=("--porcelain=",),
        flags=("--short", "--branch", "--porcelain", "-uno", "-uall"),
    ),
    "diff": Opt(
        clusters="wbp",
        numeric=(r"-U\d+",),
        prefixes=("--unified=",),
        flags=("--stat", "--name-only", "--name-status", "--cached", "--staged"),
    ),
    "log": Opt(
        clusters="p",
        valued=("-n",),
        numeric=(r"-\d+",),
        # the count `--skip=<n>`, ASCII digits alone (ORCH-1579, the sentence
        # of 11:20; the r2 pass spelled the digits ASCII — a value of any
        # other shape, a digit that is not ASCII among them, stays no option
        # of the row)
        long_numeric=(r"--skip=[0-9]+",),
        prefixes=("--max-count=", "--format=", "--pretty=", "--since=",
                  "--author=", "--grep="),
        # `--decorate` and `--first-parent` joined the row for the
        # release-notes method's first-parent listing (ORCH-1579, ruling L-1)
        flags=("--oneline", "--stat", "--name-only", "--name-status", "--graph", "--all",
               "--decorate", "--first-parent"),
    ),
}

#: The command family of each git subcommand, as the wall rows' ``commands``
#: name them.
FAMILY: dict[str, str] = {
    "add": "git-commit",
    "commit": "git-commit",
    "rm": "git-commit",
    "mv": "git-commit",
    "restore": "git-commit",
    "status": "git-read",
    "diff": "git-read",
    "log": "git-read",
}

#: The write verbs whose operands are literal paths of a file of the worktree
#: (findings fix-git-write-rows-C1-1 and -C2-1): a pathspec magic word or a
#: glob reads more than the one path the row approves — git's glob spans
#: ``/``, so ``rm 'src/*'`` removes a tree — and a folder git removes or
#: renames whole, the recursive or folding form the rows do not carry. For
#: ``restore`` and for ``rm`` of a path absent from the disk, the index
#: overlaid with ``HEAD``'s tree, not the disk alone, answers what a file
#: is (findings fix-git-write-rows-r2-C1-1 and -C2-1). ORCH-3's positive
#: grammar: a row approves what it reads and nothing near it.
LITERAL_OPERANDS: frozenset[str] = frozenset({"rm", "mv", "restore"})


def _holds_dotgit(text) -> bool:
    """Whether a path text holds a part named ``.git``, compared without
    regard to case (ORCH-720): a worktree's own pointer and the git directory
    a write would reach through it are named ``.git``, and git carries a
    rename onto such a name out on the disk whatever the index then refuses
    (ORCH-704). ``.gitignore``, ``.gitattributes`` and ``.gitmodules`` — any
    name that merely begins with ``.git`` — are not that part."""
    return any(part.lower() == ".git"
               for part in str(text).replace(os.sep, "/").split("/") if part)


def _names_dotgit(operand, asked, resolved) -> bool:
    """Whether any reading of one operand holds a part named ``.git``
    (ORCH-720): the text as typed — an ``add`` or ``commit`` operand's text
    after its pathspec magic signature among them — the normalized path the
    reading asks and the resolved path."""
    texts = [str(operand)]
    if operand.startswith(":("):
        end = operand.find(")")
        if end >= 0:
            texts.append(operand[end + 1:])
    elif operand.startswith(":"):
        # git's short magic: a colon, any of `/`, `!` and `^`, then one
        # optional closing colon, the path after it
        # (fix-git-write-rows-r5-C1-3): `::.git`, `:/:.git` and `:!:.git`
        # all read `.git`
        index = 1
        while index < len(operand) and operand[index] in "/!^":
            index += 1
        if index < len(operand) and operand[index] == ":":
            index += 1
        texts.append(operand[index:])
    texts += [str(asked), str(resolved)]
    return any(_holds_dotgit(text) for text in texts)


def _literal_path(sub: str, operand: str, asked: str, pending: list,
                  dest: bool = False, staged: bool = False) -> bool:
    """Whether one operand of a :data:`LITERAL_OPERANDS` verb is a literal
    path of a file: no empty word, no pathspec magic (it starts with ``:``),
    no glob character of git's four (``*``, ``?``, ``[``, ``\\``), and no
    existing directory — git removes or renames a folder whole, ``rm`` of one
    takes ``-r``, a flag the row does not carry, and a ``mv`` destination
    that is a folder would fold the file into it. A path that does not exist
    still passes for ``rm`` and ``mv`` (a deleted file removed from the
    index, the new name of a rename); for ``restore``, and for ``rm`` of a
    path absent from the disk (fix-git-write-rows-r2-C1-1 part 3), the index
    overlaid with ``HEAD``'s tree answers as git itself reads it
    (fix-git-write-rows-r2-C2-1): the operand passes only when the reading
    (:func:`_one_index_entries`) holds exactly one entry whose path equals it
    — a folder deleted from the disk is still a folder in the index and
    restores or removes its every staged file whole, so it gets no permit.
    An operand of ``restore`` with ``--staged`` or ``-S``, which writes the
    index from ``HEAD``, is read like an absent one even when it stands on
    the disk (fix-git-write-rows-r4-C1-2): it is pended as ``staged`` then,
    so the reading's parent check runs for it too, where the operand's own
    entry is named by the disk.
    Every check reads ``asked``, the text git acts on: git matches a
    pathspec after its own normalization of the text, never through the
    filesystem's symbolic links, so an operand spelled into a linked folder
    and back out with ``..`` is judged by its normalized text and not by the
    realpath the disk's walk would take (fix-git-write-rows-r3-C2-1).
    Such an operand is appended to ``pending`` as ``asked``, the path the
    reading asks about — the operand's own path, never its realpath (git
    changes into the ``-C`` folder and matches a pathspec by its text, so a
    tracked symbolic link reads as itself; fix-git-write-rows-r3-C1-2) — and
    one command reads the batch together. ``pending`` is a required list:
    every caller gathers the operands of one command, so the reading costs the
    one git process the hooks' budget allows (ORCH-550), and a reading that
    cannot be made gives no permit. The verb ``sub`` names the row the
    operand belongs to; ``dest`` says the operand is the last of an ``mv``,
    whose reading the entry of ``free`` judges (ORCH-602)."""
    if not operand:
        return False
    if operand.startswith(":") or any(char in operand for char in "*?[\\"):
        return False
    if os.path.isdir(asked):
        return False
    if sub == "restore" and staged:
        pending.append((asked, "staged" if os.path.exists(asked) else "held"))
    elif sub in ("restore", "rm") and not os.path.exists(asked):
        pending.append((asked, "held"))
    elif sub == "mv" and dest and not os.path.exists(asked):
        pending.append((asked, "free"))
    return True


def _collect_literal(sub: str, resolved_operands: list, worktree: str,
                     staged: bool = False) -> list | None:
    """One call's operands through the gates, gathered: every operand's own
    gates (:func:`_literal_path`) and the folder walk before them, the
    operands' pending entries accumulated in order. The pending list, or
    ``None`` when an operand is no literal path of a file. The gathering is
    the unit of the booking below: the command's calls are gathered the same
    way its judging reads them."""
    pending: list = []
    last = len(resolved_operands) - 1
    for position, (operand, resolved, asked) in enumerate(resolved_operands):
        if _names_dotgit(operand, asked, resolved):
            return None
        if os.path.realpath(asked) != resolved:
            return None
        parent = os.path.dirname(asked)
        while parent.startswith(worktree + os.sep):
            if os.path.islink(parent):
                return None
            if sub in ("restore", "rm") and os.path.isfile(parent):
                return None
            parent = os.path.dirname(parent)
        if not _literal_path(sub, operand, asked, pending,
                             dest=position == last, staged=staged):
            return None
    return pending


def _literal_operands(sub: str, resolved_operands: list, worktree: str, ctx,
                      staged: bool = False) -> bool:
    """Whether every operand of one :data:`LITERAL_OPERANDS` call is a
    literal path of a file: :func:`_literal_path`'s own gates first, then
    the reading of the index for the operands it answers, ONE git subprocess
    for the whole command (ORCH-550: the hooks' budget is one git process a
    rule, so the pending operands of every write-verb call of the command
    share one reading, fix-git-write-rows-r4-C1-3). The reading asks the
    operand's own path and never its realpath — git matches a pathspec by
    its text, so a tracked symbolic link reads as itself
    (fix-git-write-rows-r3-C1-2) — and an operand whose parent folders
    descend through a symbolic link gets none: the index holds no path by
    that text, and git refuses such a pathspec outright. An operand whose
    realpath differs from the realpath of its own normalized text gets none
    too: a ``..`` after a linked part of the path makes git act on the
    normalized text while the disk's walk descends elsewhere
    (fix-git-write-rows-r3-C2-1); a parent of the operand that is a file on
    the disk — a file and a folder under one name — gets none before the
    reading is asked (ORCH-602)."""
    pending = _collect_literal(sub, resolved_operands, worktree, staged)
    if pending is None:
        return False
    if not pending:
        return True
    held = [os.path.relpath(requested, worktree)
            for requested, role in pending if role == "held"]
    staged_names = [os.path.relpath(requested, worktree)
                    for requested, role in pending if role == "staged"]
    free = [os.path.relpath(requested, worktree)
            for requested, role in pending if role == "free"]
    reading = _command_reading(ctx, worktree, held, staged_names, free)
    if reading is None:
        return False
    return _judge_index_entries(reading, held, free, staged_names)


def _command_reading(ctx, worktree: str, held: list, staged: list,
                     free: list) -> frozenset | None:
    """The one reading of the command (fix-git-write-rows-r4-C1-3): on its
    first use for a check the pending operands of every ``rm``, ``mv`` and
    ``restore`` call of the command are booked — each through
    :func:`_collect_literal`'s gates, per worktree — and the ONE
    ``ls-files`` answer is kept on the context for this rule's check, every
    call of the command judged against it, two renames in one command
    costing one git process. ``None`` when the reading cannot be made."""
    bookings = getattr(ctx, "auto_allow_reading", None)
    if bookings is None:
        bookings: dict = {}
        ctx.auto_allow_reading = bookings
        _book_literal_calls(ctx, bookings)
    book = bookings.setdefault(
        worktree, {"held": [], "staged": [], "free": [], "asked": (),
                   "entries": None})
    fresh: list = []
    for role, names in (("held", held), ("staged", staged), ("free", free)):
        for name in names:
            if name not in book[role]:
                book[role].append(name)
                fresh.append(name)
    if book["entries"] is None:
        asked: list = []
        for name in (*book["held"], *book["staged"], *book["free"]):
            if name not in asked:
                asked.append(name)
        parents: list = []
        for name in (*book["held"], *book["staged"], *book["free"]):
            parent = os.path.dirname(name)
            while parent and parent != ".":
                if parent not in parents:
                    parents.append(parent)
                parent = os.path.dirname(parent)
        book["asked"] = tuple(asked)
        book["entries"] = _index_entries(asked, parents, worktree, ctx)
        return book["entries"]
    # fail closed (fix-git-write-rows-r4-C2-2): a name the booking missed
    # while the reading stands is a name the reading never asked about — the
    # judgement against the kept answer would pass it unread
    if any(name not in book["asked"] for name in fresh):
        return None
    return book["entries"]


def _book_literal_calls(ctx, bookings: dict) -> None:
    """Book the pending operands of every ``rm``, ``mv`` and ``restore`` call
    of the command (fix-git-write-rows-r4-C1-3): the command's calls are
    walked as its judging walks them, each call's operands passed through
    :func:`_collect_literal`'s gates and their names booked per worktree,
    that one ``ls-files`` may answer for them all. A call whose gates refuse
    books nothing — its own judgement refuses it too."""
    text = ctx.tool_input.get("command")
    if not isinstance(text, str) or not text:
        return
    calls = read_command(text)
    command = ctx.command
    if calls is None or command is None or command.opaque:
        return
    if len(command.segments) != len(calls):
        return
    project = ctx.project
    for position, call in enumerate(calls):
        if call.program != "git":
            continue
        args = call.args
        minus_c = None
        if args and args[0] == "-C" and len(args) >= 3:
            minus_c = args[1]
            args = args[2:]
        if not args or args[0] not in LITERAL_OPERANDS:
            continue
        sub = args[0]
        opt = GIT.get(sub)
        if opt is None:
            continue
        split = _words(args[1:], opt)
        if split is None or not split[0]:
            continue
        segment = command.segments[position]
        if segment.opaque or segment.assignments:
            continue
        where = segment.where
        if not where:
            continue
        # the folder clause of the judging, mirrored: the booking books
        # nothing for a call the judging refuses on a part named `.git` in
        # the `-C` folder or in the folder the call runs in
        # (fix-git-write-rows-r5-C1-1), so the one reading is never asked
        # for a name of a refused call
        if ((minus_c is not None and _holds_dotgit(minus_c))
                or _holds_dotgit(where)):
            continue
        worktree = _worktree_holding(ctx, project, where)
        if worktree is None:
            continue
        resolved_operands: list = []
        inside = True
        for operand in split[0]:
            resolved = os.path.realpath(os.path.join(where, operand))
            if not _inside(worktree, Path(resolved)):
                inside = False
                break
            asked = os.path.normpath(os.path.join(os.path.realpath(where),
                                                  operand))
            if not _inside(worktree, Path(asked)):
                inside = False
                break
            resolved_operands.append((operand, resolved, asked))
        if not inside:
            continue
        pending = _collect_literal(
            sub, resolved_operands, str(worktree),
            sub == "restore" and _staged_restore(args[1:]),
        )
        if pending is None:
            continue
        book = bookings.setdefault(
            str(worktree),
            {"held": [], "staged": [], "free": [], "asked": (),
             "entries": None})
        for requested, role in pending:
            name = os.path.relpath(requested, str(worktree))
            if name not in book[role]:
                book[role].append(name)


def _staged_restore(words) -> bool:
    """Whether the words hold ``restore``'s ``--staged`` or ``-S`` before the
    first ``--``: the variant that writes the index from ``HEAD``
    (fix-git-write-rows-r4-C1-2). The row's option words are flags alone, so
    a bundled letter cannot carry either."""
    for word in words:
        if word == "--":
            return False
        if word in ("--staged", "-S"):
            return True
    return False


_NAME_ESCAPES = {"a": 7, "b": 8, "f": 12, "n": 10, "r": 13, "t": 9,
                 "v": 11, "\\": 92, '"': 34}


def _quoted_name(line: str) -> bytes:
    """The name of one ``ls-files`` line, git's C-style quoting read: a bare
    line is the name itself; a quoted line escapes the quote, the backslash,
    the control characters and, with ``core.quotePath`` forced on, every byte
    above 0x7f as three octal digits — the name's own bytes on the disk, so
    the answer stays ASCII whatever names the repository holds and the
    reading never trips over a name that is no UTF-8 (ORCH-602)."""
    if not line.startswith('"'):
        return os.fsencode(line)
    body = line[1:line.rindex('"')]
    out = bytearray()
    index = 0
    size = len(body)
    while index < size:
        char = body[index]
        if char != "\\":
            out += char.encode("ascii")
            index += 1
            continue
        index += 2
        if body[index - 1] in "01234567":
            out.append(int(body[index - 1:index + 2], 8))
            index += 2
            continue
        out.append(_NAME_ESCAPES[body[index - 1]])
    return bytes(out)


def _one_index_entries(relatives: list, worktree: str, ctx, free: list = ()) -> bool:
    """Whether every relative path reads as the one entry of the worktree's
    index overlaid with ``HEAD``'s tree that equals it
    (fix-git-write-rows-r2-C2-1): ``git ls-files --with-tree=HEAD`` answers a
    file HEAD holds and the index no longer holds as one entry, a folder as
    several or none, so the undo of the ``rm`` row's own form keeps its
    permit and a folder — a folder that lives only in the index among them —
    gets none. The operand's parent folders are asked in the same call, and
    the operand passes only when no parent's own name answers as an entry:
    the index or ``HEAD`` holding a file of the parent's name where the
    operand reads through the folder is a conflict git does not leave at the
    one file (ORCH-602). A relative path of ``free`` — the destination of an
    ``mv``, absent from the disk — passes only when no entry equals it and
    none lies under it, the rename then writing over nothing (ORCH-602,
    fix-git-write-rows-r4-C1-2). Names are read with ``core.quotePath``
    forced on, so a name of any bytes arrives escaped and the answer's
    comparison is one of bytes (:func:`_quoted_name`).
    ONE git subprocess for all the operands that need it, through
    hooks/gitfs.py::``git`` and nothing else (ORCH-550: the budget is one
    git process a rule, 1.5 s, counted on the context). A reading that
    cannot be made — the budget spent by an earlier git call of the command,
    the 1.5 s passed, git absent, no repository, a non-zero exit, an answer
    that cannot be read (fix-git-write-rows-r2-C2-2) — answers False: no
    permit is granted on a measurement that could not be made, by the rule's
    own line and never by an error the runner swallows."""
    asked: list = []
    for relative in (*relatives, *free):
        if relative not in asked:
            asked.append(relative)
    parents: list = []
    for relative in relatives:
        parent = os.path.dirname(relative)
        while parent and parent != ".":
            if parent not in parents:
                parents.append(parent)
            parent = os.path.dirname(parent)
    entries = _index_entries(asked, parents, worktree, ctx)
    if entries is None:
        return False
    return _judge_index_entries(entries, relatives, free)


def _index_entries(asked: list, parents: list, worktree: str, ctx) -> frozenset | None:
    """The entries of the worktree's index overlaid with ``HEAD``'s tree that
    one ``ls-files`` answers for the asked names and their parents, as a
    frozenset of names in bytes, or ``None`` when the reading cannot be
    made — the budget spent by an earlier git call of the command, the 1.5 s
    passed, git absent, no repository, a non-zero exit, an answer that
    cannot be read (fix-git-write-rows-r2-C2-2). ONE git subprocess through
    hooks/gitfs.py::``git`` and nothing else (ORCH-550); the reading forces
    ``core.quotePath`` on, so every name arrives ASCII-escaped whatever
    bytes the repository's names hold (ORCH-602)."""
    from ..hooks import gitfs

    try:
        done = gitfs.git(
            ctx,
            ("-c", "core.quotePath=true", "ls-files", "--full-name",
             "--with-tree=HEAD", "--", *asked, *parents),
            cwd=worktree,
        )
    except (RuntimeError, OSError, ValueError, gitfs.subprocess.TimeoutExpired):
        return None
    if done.returncode != 0:
        return None
    return frozenset(_quoted_name(line)
                     for line in done.stdout.replace("\0", "\n").split("\n")
                     if line)


def _parent_entry(entries, relative: str) -> bool:
    """Whether a parent folder of ``relative`` answers as an entry itself:
    the index or ``HEAD`` holding a file of the parent's name where the
    operand reads through the folder is a conflict git does not leave at the
    one file (ORCH-602)."""
    parent = os.path.dirname(relative)
    while parent and parent != ".":
        if os.fsencode(parent) in entries:
            return True
        parent = os.path.dirname(parent)
    return False


def _judge_index_entries(entries, relatives: list, free: list,
                         staged: list = ()) -> bool:
    """One judgement against one reading: a held relative passes only when
    exactly one entry equals it and no parent's own name answers as an entry
    (ORCH-602); a staged relative — an operand of ``restore --staged`` that
    stands on the disk, named by the disk — passes only when no parent's own
    name answers as an entry (fix-git-write-rows-r4-C1-2); a relative of
    ``free`` — the destination of an ``mv``, absent from the disk — passes
    only when no entry equals it, none lies under it and no parent of it
    answers as an entry (ORCH-602, fix-git-write-rows-r4-C1-2, ORCH-721) —
    a destination under a tracked link or a tracked file is a rename through
    what the reading holds, judged against the disk as it stood."""
    for relative in relatives:
        binary = os.fsencode(relative)
        matched = [name for name in entries
                   if name == binary or name.startswith(binary + b"/")]
        if matched != [binary]:
            return False
        parent = os.path.dirname(relative)
        while parent and parent != ".":
            if os.fsencode(parent) in entries:
                return False
            parent = os.path.dirname(parent)
    for relative in staged:
        if _parent_entry(entries, relative):
            return False
    for relative in free:
        binary = os.fsencode(relative)
        if any(name == binary or name.startswith(binary + b"/")
               for name in entries):
            return False
        if _parent_entry(entries, relative):
            return False
    return True

#: The read-only programs of the ``extended`` scope, with their options.
READ: dict[str, Opt] = {
    "ls": Opt(clusters="aAlhRtdFSr", flags=("-1", "--all")),
    "cat": Opt(clusters="nbsveEtTA"),
    "head": Opt(
        clusters="qv",
        valued=("-n", "-c"),
        numeric=(r"-\d+", r"-n[+-]?\d+"),
        prefixes=("--lines=", "--bytes="),
    ),
    "tail": Opt(
        clusters="qv",
        valued=("-n", "-c"),
        numeric=(r"-\d+", r"-n[+-]?\d+"),
        prefixes=("--lines=", "--bytes="),
    ),
    "wc": Opt(clusters="lwcm"),
    "grep": Opt(
        clusters="rnilLcvwxEFPohHsqI",
        valued=("-e", "-A", "-B", "-C", "-m"),
        numeric=(r"-[ABCm]?\d+",),
        prefixes=("--color=", "--include=", "--exclude=", "--exclude-dir="),
        flags=("--line-number", "--ignore-case"),
    ),
    "rg": Opt(
        clusters="nNilcvwxFoSsuHI",
        valued=("-e", "-A", "-B", "-C", "-m", "-g", "-t"),
        numeric=(r"-[ABC]\d+",),
        prefixes=("--color=", "--glob=", "--type="),
        flags=("--line-number", "--ignore-case", "--files-with-matches",
               "--files", "--hidden", "--no-ignore"),
    ),
    "find": Opt(
        valued=("-name", "-iname", "-path", "-type", "-maxdepth", "-mindepth",
                "-newer", "-mtime", "-size"),
        flags=("-print", "-print0", "-prune", "-empty", "-o", "-a", "-not"),
    ),
}

def _listing_opt(name: str) -> Opt:
    """The :class:`Opt` of a listing verb's options, from the family
    module's rows (3.6): the one table, :data:`families.LISTING_OPTIONS`,
    read and never retyped (the finding WR-rules-bash-19). A valued
    option's next word is its value — ``branch --contains HEAD`` lists —
    and rides the word attached (``--sort=...``)."""
    from ..hooks import families as FM

    rows = FM.LISTING_OPTIONS.get(name)
    if rows is None:
        return Opt()
    flags = tuple(sorted(rows["flags"]))
    valued = tuple(sorted(rows["valued"]))
    return Opt(
        numeric=(r"-n\d+",) if name == "tag" else (),
        flags=flags,
        valued=valued,
        prefixes=tuple(f"{option}=" for option in valued
                       if option.startswith("--")),
    )


#: The read verbs of the ``git`` form at ``extended`` (plan wave-3
#: rules-bash 3.6): the listing-form verbs the family table's ``git-read``
#: holds beyond :data:`GIT`, each with its options. ``branch`` and ``tag``
#'s options are the family module's :data:`~vsdd.hooks.families.LISTING`
#: rows; the verbs listed with none take no option word.
GIT_READ: dict[str, Opt] = {
    "show": Opt(clusters="s", numeric=(r"-\d+",),
                flags=("--stat", "--name-only", "--oneline")),
    "rev-parse": Opt(flags=("--short", "--abbrev-ref", "--verify")),
    "rev-list": Opt(valued=("-n",),
                    flags=("--count", "--all", "--first-parent")),
    "ls-files": Opt(clusters="mosdc", flags=("--exclude-standard",)),
    "ls-tree": Opt(clusters="rtl", flags=("--name-only",)),
    "blame": Opt(clusters="wsfn", valued=("-L",)),
    "grep": Opt(clusters="nilLcwEFI", valued=("-e",)),
    "shortlog": Opt(clusters="sne"),
    "branch": _listing_opt("branch"),
    "tag": _listing_opt("tag"),
    "remote": Opt(),
    "stash": Opt(),
    "worktree": Opt(),
    "cat-file": Opt(),
    "describe": Opt(),
    "merge-base": Opt(),
}

#: The options of a ``grep`` that follows a pipe: the letters of ``READ`` but
#: ``r``, one operand and no ``-e``.
_FILTER_GREP = Opt(
    clusters=READ["grep"].clusters.replace("r", ""),
    valued=READ["grep"].valued,
    numeric=READ["grep"].numeric,
    prefixes=READ["grep"].prefixes,
    flags=READ["grep"].flags,
)

_RECURSIVE = ("rg", "find")


# ============================================================================
# The rule
# ============================================================================

def _plugin():
    """The ``gate-guard`` module (its promise, plan 4): the plugin's root and
    name, and the reader of a ``vsdd`` call. ``None`` while the module is
    absent — the one handled exception."""
    try:
        return importlib.import_module("vsdd.rules.gate_guard")
    except ImportError:
        return None


def _scope_of(cfg) -> str | None:
    options = getattr(cfg, "options", None)
    scope = options.get("scope", "off") if isinstance(options, dict) else "off"
    if scope not in SCOPES:
        return None  # configuration validation logs this; the rule permits nothing
    return scope


def check(ctx, cfg):
    """The rule's one entry point (plan 3.1): ``Permit`` when a row of the
    configured scope approves the call, ``None`` when none does — and ``None``
    before the call is read when no row of the scope names the tool."""
    scope = _scope_of(cfg)
    if scope is None:
        return None
    level = SCOPES.index(scope)
    tool = ctx.tool
    rows: list[str] = []
    if tool == "Read":
        rows.append("plugin-read")
    elif tool in ("Grep", "Glob"):
        rows.append("plugin-search")
    elif tool == "Bash":
        rows.append("vsdd")
        if level >= _CORE:
            rows.extend(["filter", "command", "git"])
        if level >= _EXTENDED:
            rows.extend(["read", "loopback"])
    elif tool in ("Edit", "Write"):
        if level >= _CORE:
            rows.append("edit")
    elif tool == "Workflow":
        if level >= _CORE:
            rows.append("workflow")
    elif tool == "Skill":
        if level >= _CORE:
            rows.append("skill")
    elif tool in ("WebFetch", "WebSearch") or _registry.matches(_RESEARCH_ATOM, tool):
        if level >= _EXTENDED:
            rows.append("web")
    elif _registry.matches(_BROWSER_ATOM, tool):
        if level >= _EXTENDED:
            rows.append("loopback-browser")
    if not rows:
        return None

    try:
        if tool == "Read":
            if _plugin_read(ctx):
                return _permit(scope, ["plugin-read"])
            if level >= _CORE and _scratch_file(ctx):
                if _judges(ctx, "read-walls") and _judges(ctx, "secrets"):
                    return _permit(scope, ["tmp-read"])
            return None
        if tool in ("Grep", "Glob"):
            if _plugin_search(ctx):
                return _permit(scope, ["plugin-search"])
            return None
        if tool == "Bash":
            row = ctx.row  # a policy table that does not load leaves (rule.error)
            ids = _bash(ctx, scope, rows, row)
            if ids:
                return _permit(scope, ids)
            return None
        if tool in ("Edit", "Write"):
            if _edit(ctx, level):
                return _permit(scope, ["edit"])
            return None
        if tool == "Workflow" and _workflow(ctx):
            return _permit(scope, ["workflow"])
        if tool == "Skill" and _skill(ctx):
            return _permit(scope, ["skill"])
        if "web" in rows and _web(ctx):
            return _permit(scope, ["web"])
        if "loopback-browser" in rows and _loopback_browser(ctx):
            return _permit(scope, ["loopback-browser"])
        return None
    except (AttributeError, _policy_invalid()):
        raise
    except Exception:
        return None


def _policy_invalid():
    from ..hooks.policy import PolicyInvalid

    return PolicyInvalid


def _permit(scope: str, ids: list[str]) -> Permit:
    return Permit(f"auto-allow ({scope}): {', '.join(ids)}")


def _judges(ctx, rule_id: str) -> bool:
    """Whether the named rule judges this call at full strength (the hook
    core's promise, plan 4). On a core without ``judges`` the call is this
    rule's crash — never a silent no."""
    return ctx.judges(rule_id)


# --- the tool rows ----------------------------------------------------------

def _plugin_read(ctx) -> bool:
    plugin = _plugin()
    if plugin is None:
        return False
    root = Path(getattr(plugin, "PLUGIN_ROOT"))
    target = ctx.target
    if target is None:
        return False
    resolved = Path(os.path.realpath(target))
    for name in ("methods", "templates", "assets", "skills"):
        if _inside(Path(os.path.realpath(root / name)), resolved):
            return True
    return False


def _plugin_search(ctx) -> bool:
    """The search permit (row 67 (1) of the owner's list, answered on the
    owner's behalf on 2026-12-05; the topic page's "The new reads of a
    builder's row"): a ``Grep`` or ``Glob`` of the plugin's four folders,
    under the rule the Read permit reads — the typed and the resolved path
    both inside (a link that leads in from outside, or out from inside, gets
    no permit), the pattern never absolute and never climbing, and the root
    and its ``py``, ``policy``, ``hooks`` and ``bin`` none of the four. The
    root is the one :func:`_plugin_read` reads, never a folder that
    ``project.detect`` or a ``.git`` pointer names."""
    plugin = _plugin()
    if plugin is None:
        return False
    root = Path(getattr(plugin, "PLUGIN_ROOT"))
    tool_input = ctx.tool_input
    path = tool_input.get("path")
    if not isinstance(path, str) or not path or not os.path.isabs(path):
        return False
    typed = Path(os.path.abspath(path))
    resolved = Path(os.path.realpath(path))
    for name in ("methods", "templates", "assets", "skills"):
        if (_inside(Path(os.path.abspath(root / name)), typed)
                and _inside(Path(os.path.realpath(root / name)), resolved)):
            return _search_fields(ctx.tool, tool_input)
    return False


def _search_fields(tool: str, tool_input) -> bool:
    """The fields of a search call (row 69's condition (b)): a Glob
    ``pattern`` holds no part ``..`` and is never absolute, a Grep ``glob``
    filter the same, and a Glob call carries its pattern."""
    if tool == "Glob":
        pattern = tool_input.get("pattern")
        if not isinstance(pattern, str) or _climbing(pattern):
            return False
    glob = tool_input.get("glob")
    if glob is not None and (not isinstance(glob, str) or _climbing(glob)):
        return False
    return True


def _climbing(pattern: str) -> bool:
    """Whether a glob pattern may reach past the searched folder — read by
    the platform's own tools, never by the four folders' guarantee: a pattern
    whose first part begins with a tilde (the home reading), one that carries
    a brace alternate — a tilde may hide inside it (`{x,~}`, `{~,y}`) — an
    absolute one, or one with a part ``..``. Each keeps the search permit on
    the side that asks a person."""
    if pattern.startswith("~"):
        return True
    if "{" in pattern:
        return True
    return pattern.startswith("/") or ".." in pattern.split("/")


# --- the extended web rows (3.5) -----------------------------------------------

_ADDRESS_IN_TEXT_RE = re.compile(r"https?://\S+")


def _plugin_agent(ctx) -> bool:
    """A row of this plugin's own agents — never ``main`` (D12: the main
    session has no web or research tool)."""
    row = ctx.row  # PolicyInvalid leaves: the reading rule's crash
    name = str(row.name)
    if row.get("tool_only"):
        return False
    plugin = _plugin()
    if plugin is None:
        return False
    return name.startswith(f"{getattr(plugin, 'PLUGIN_NAME')}:")


def _own_ports(ctx):
    """The ports of the run's live products (D7), or ``None`` on a fault."""
    try:
        from ..gates.jobs import product_ports

        project = ctx.project
        if project is None:
            return None
        return product_ports(project.root)
    except Exception:
        return None


def _web(ctx) -> bool:
    """The ``web`` row: a plugin agent's WebFetch, WebSearch or research
    call, while ``secrets`` judges the call at full strength."""
    if not _plugin_agent(ctx):
        return False
    return _judges(ctx, "secrets")


def _loopback_browser(ctx) -> bool:
    """The ``loopback-browser`` row: a plugin agent's navigation whose
    ``url`` field, whole, is a loopback address on a port of the run's live
    products, with the row's ``vsdd`` holding ``env``, and ``read-walls`` and
    ``secrets`` judging. No string is searched for addresses inside
    (WR-rules-secrets-6): a ``file:`` url with a loopback address baked into
    its fragment opens a file, and is refused — as is any other string of
    the input that carries an address of its own."""
    if not ctx.tool.endswith("browser_navigate"):
        return False
    if not _plugin_agent(ctx):
        return False
    row = ctx.row
    if "env" not in (row.get("vsdd") or ()):
        return False
    if not (_judges(ctx, "read-walls") and _judges(ctx, "secrets")):
        return False
    ports = _own_ports(ctx)
    if ports is None:
        return False
    tool_input = ctx.tool_input
    url = tool_input.get("url") if isinstance(tool_input, dict) else None
    if not isinstance(url, str) or not url:
        return False
    port = _webcalls.loopback_port(url)  # the whole text, nothing inside it
    if port is None or port not in ports:
        return False
    for text in _input_strings(tool_input):
        if text == url:
            continue
        if _ADDRESS_IN_TEXT_RE.search(text):
            return False
    return True


def _input_strings(value) -> list[str]:
    """Every string of a tool input, at any depth (5.4 S4). The one walker
    lives in :func:`vsdd.hooks.webcalls.input_strings`, public, shared with
    the secrets rule (WR-rules-secrets-C1-3)."""
    return _webcalls.input_strings(value)


def _loopback_form(ctx, call: Call) -> bool:
    """The Bash ``loopback`` row: a curl whose every address is loopback on a
    port of the run's live products, by the closed grammar of
    :mod:`vsdd.hooks.webcalls`, with the row's ``vsdd`` holding ``env`` and
    the ``secrets`` rule judging the call at full strength
    (WR-rules-secrets-4)."""
    if call.dup:
        return False
    project = ctx.project
    if project is None:
        return False
    row = ctx.row  # PolicyInvalid leaves: the reading rule's crash
    if "env" not in (row.get("vsdd") or ()):
        return False
    if not _judges(ctx, "secrets"):
        return False
    ports = _own_ports(ctx)
    if ports is None:
        return False
    return _webcalls.loopback_call(call.program, list(call.args), ports)


def _edit(ctx, level: int) -> bool:
    plugin = _plugin()
    if plugin is None or level < _CORE:
        return False
    name = getattr(plugin, "PLUGIN_NAME")
    row = ctx.row  # PolicyInvalid leaves: the reading rule's crash
    if not str(row.name).startswith(str(name) + ":"):
        return False  # plugin agents only (D6)
    if not (_judges(ctx, "write-scopes") and _judges(ctx, "gate-guard")):
        return False
    literal = ctx.target_literal
    target = ctx.target
    if literal is None or target is None:
        return False
    # a `.git` is never an edit permit's target (ORCH-704): the literal, its
    # resolved form or the call's own spelling resolved (`..` taken against
    # a link) holding a part named `.git`, compared without regard to case,
    # answers no decision before any fact is read
    field = {"NotebookEdit": "notebook_path"}.get(ctx.tool, "file_path")
    typed = ctx.tool_input.get(field)
    spellings = [str(literal), str(target)]
    try:
        if isinstance(typed, str) and typed:
            spellings += [typed, os.path.realpath(os.path.join(ctx.cwd or "", typed))]
    except ValueError:
        return False
    if any(part.casefold() == ".git" for spelling in spellings for part in Path(spelling).parts):
        return False
    if _scratch_file(ctx):
        return True
    if _architect_delta_create(ctx):
        return True
    # the literal counts as typed in its last part (D4): a link outside the
    # worktree that points inside is refused on its own name, though the file
    # resolves in (WR-4, part 7). Of the literal's directories only the part
    # that names the project root is measured resolved (WR-C1-2), so a
    # project reached through a symlinked directory is contained; a link
    # below the root stays as typed and refuses (WR-C2-1)
    measured = _literal_as_measured(ctx, literal)
    return _contained_fact(ctx, measured, resolve=False) and _contained_fact(
        ctx, Path(target)
    )


def _scratch_file(ctx) -> bool:
    """The builder's scratch file (ORCH-468): a file-tool target whose
    every form lies in the temporary directory, read by the very forms
    write-scopes reads, in no factory project, by a plugin agent whose row
    grants ``git-commit`` — the callers whose methods carry the committing
    methods' bullet. A link whose destination is elsewhere, a device path
    and the platform's own paths keep a form of another region and stay
    out, as does a file of a second project that stands under the
    temporary directory. Positive grammar (ORCH-3): a form, project or row
    that cannot be read permits nothing."""
    row = ctx.row  # PolicyInvalid leaves: the reading rule's crash
    plugin = _plugin()
    if plugin is None:
        return False
    if not str(row.name).startswith(str(getattr(plugin, "PLUGIN_NAME")) + ":"):
        return False  # plugin agents only (D6)
    families = row.get("commands") or ()
    if "git-commit" not in families and "*" not in families:
        return False
    if not _tmp_forms(ctx):
        return False
    # a `.git` is never a builder's scratch file (ORCH-704): the literal, its
    # resolved form or any form `_tmp_forms` reads holding a part named
    # `.git`, compared without regard to case, permits nothing; the context
    # is read only as `_tmp_forms` reads it
    from ..hooks import paths

    field = {"NotebookEdit": "notebook_path"}.get(ctx.tool, "file_path")
    value = ctx.tool_input.get(field)
    raw = value if isinstance(value, str) and value else None
    try:
        forms = paths.forms_of(
            ctx.target_literal,
            ctx.project,
            where=ctx.cwd,
            plugin_root=ctx.env.get("CLAUDE_PLUGIN_ROOT", "") or "",
            raw=raw,
        )
        spellings = [str(ctx.target_literal), os.path.realpath(str(ctx.target_literal))]
    except (OSError, ValueError):
        return False
    spellings += [str(form.path) for form in forms] + ([raw] if raw else [])
    if any(part.casefold() == ".git" for spelling in spellings for part in Path(spelling).parts):
        return False
    return _in_no_project(ctx)


def _tmp_forms(ctx) -> bool:
    """The region fact (a1) of the scratch facts (ORCH-468), shared with
    the architect's create fact below: every form of the file-tool target,
    read by the very arguments write-scopes gives :func:`paths.forms_of`
    (rules/write_scopes.py::check), is of region ``tmp`` — and, ruled on
    2026-12-05 (fix-tmp-permits-C1-3), no permit of the scratch facts
    reaches the platform's own folder of the temporary directory, whose
    subfolders hold each session's task outputs and its bundled skills: a
    ``claude-<digits>`` folder directly inside it permits only under its
    ``scratchpad`` of the ruled shape (``-<project>/<session>/scratchpad/``
    — a project's folder there begins with ``-``, the platform's spelling
    of the session's working directory — and the parts under the
    ``scratchpad``), where the platform tells a session to keep its own
    temporary files. A link into that folder is
    that folder: the forms are the resolved ones the fact already reads. The
    forms are the very ones write-scopes reads — its public reader
    :func:`rules.write_scopes.file_forms`, never a second spelling of the
    arguments (the rider fix-tmp-permits-C1-4)."""
    target = ctx.target_literal
    if target is None:
        return False
    from .write_scopes import file_forms

    forms = file_forms(ctx)
    if not forms or any(form.region != "tmp" for form in forms):
        return False
    return _platform_folder_permits(form.path for form in forms)


#: The platform's own folder of the temporary directory (the ruling of
#: 2026-12-05, fix-tmp-permits-C1-3): one component, ``claude-`` and digits
#: — the user id the platform names it under. It is the folder the
#: temporary directory's own spelling holds as the FIRST part below it, not
#: a ``claude-<digits>`` part deeper down a world's own tree
#: (fix-tmp-permits-r2-C1-2).
_PLATFORM_FOLDER_RE = re.compile(r"claude-\d+")

#: The same match unfolded (fix-tmp-permits-r2-C2-3): where the file system
#: folds case at a spelling of the temporary directory, the folder's name
#: meets the call as typed — ``CLAUDE-501`` — and is the platform's own
#: folder still. Derived from :data:`_PLATFORM_FOLDER_RE`, never spelled a
#: second time; kept beside it, for the exact match stands wherever the
#: file system reads case.
_PLATFORM_FOLDER_FOLDED_RE = re.compile(_PLATFORM_FOLDER_RE.pattern, re.IGNORECASE)


def _tmp_folds(base) -> bool:
    """Whether the file system folds case at ``base``, measured at the
    spelling itself, reading only. :func:`paths._folds` does not serve: it
    probes a factory project's root — ``<root>/.FACTORY`` and
    ``<root>/.factory`` one file — and the temporary directory holds no
    ``.factory``, so it answered ``False`` at every spelling of the
    temporary directory and the folded match never ran (finding
    fix-tmp-permits-r2-C2-3). The predicate reads the nearest part of the
    base that has a cased letter and respells it with its case swapped
    under that part's own parent — the part's own, not the base's own,
    which equals it only when the part is the base's last (finding
    fix-tmp-permits-r3-C2-2): it answers ``True`` when the respelling
    exists (:func:`os.path.lexists`) and is the same file as the part
    (:func:`os.path.samefile`, which holds the device equality too — the
    third round's ``st_dev`` line was dead code beside it). What the
    predicate does not measure: a base with no cased part anywhere answers
    ``False`` — nothing can be measured — a mount point lying between
    that cased part and the base is not seen, and a temporary directory that
    folds case by its own attribute under a parent that reads case is not
    seen — the predicate reads the folder the temporary directory stands in,
    not the way the temporary directory reads the names inside it, so there
    the folded spelling would keep the permits (ORCH-656). A fault of the
    :func:`os.path.samefile` read other than absence raises — the caller's
    refusal; a fault met reading the respelling's own entry
    (:func:`os.path.lexists`) answers ``False``, as absence does."""
    path = Path(base)
    index = next(
        (i for i in range(len(path.parts) - 1, -1, -1)
         if path.parts[i] != path.parts[i].swapcase()),
        None,
    )
    if index is None:
        return False
    component = Path(*path.parts[:index + 1])
    respelt = component.parent / component.name.swapcase()
    if not os.path.lexists(respelt):
        return False
    try:
        same = os.path.samefile(component, respelt)
    except FileNotFoundError:
        return False
    return same


def _platform_folder_permits(form_paths) -> bool:
    """False when a resolved form of the target lies under the platform's
    own folder of the temporary directory — the ``claude-<digits>`` folder
    directly inside it, read against the two resolved spellings of the
    temporary directory (:func:`paths.tmp_root`, :func:`paths.slash_tmp`);
    a ``claude-<digits>`` part deeper than the first below a spelling is no
    such folder (fix-tmp-permits-r2-C1-2). A form of the folder permits
    only under its ``scratchpad`` of the ruled shape
    ``-<project>/<session>/scratchpad/<one or more parts>`` — the project's
    part begins ``-``, the platform's spelling of a session's working
    directory — the place the platform tells a session to keep its own
    temporary files: the scratch facts answer nothing for the sessions'
    task outputs and bundled skills the platform keeps in the rest of the
    folder. The folder's name is matched as the file system reads it: where
    case folds at the spelling (:func:`_tmp_folds`), ``CLAUDE-1234`` is
    the folder too (fix-tmp-permits-r2-C2-3)."""
    from ..hooks import paths

    bases: list[str] = []
    for root in (paths.tmp_root(), paths.slash_tmp()):
        base = str(root)
        if base not in bases:
            bases.append(base)
    for path in form_paths:
        form = Path(os.path.realpath(str(path)))
        for base in bases:
            try:
                below_root = form.relative_to(base)
            except ValueError:
                continue
            parts = below_root.parts
            if parts and (
                _PLATFORM_FOLDER_RE.fullmatch(parts[0])
                or (_tmp_folds(base)
                    and _PLATFORM_FOLDER_FOLDED_RE.fullmatch(parts[0]))
            ):
                if not _scratchpad_permits(parts[1:]):
                    return False
    return True


def _scratchpad_permits(below) -> bool:
    """The exception's own shape (the ruling of 2026-12-05): under the
    platform's folder, ``-<project>/<session>/scratchpad/`` with at least
    one part under the ``scratchpad`` — the ``scratchpad`` the third part
    below the folder and never the last of the form. The project's part
    begins ``-`` (fix-tmp-permits-r2-C1-2): the platform names a project's
    folder by the session's absolute working directory with its separators
    turned to ``-``, so ``bundled-skills``, ``tasks`` and every other top
    folder of the platform's own making stays out."""
    return len(below) >= 4 and below[0].startswith("-") and below[2] == "scratchpad"


def _in_no_project(ctx) -> bool:
    """The project fact (a2) of the scratch facts (ORCH-468), shared with
    the architect's create fact below: the target lies in no factory
    project — its nearest existing ancestor detects none, or the caller's
    own."""
    from .. import project as _project

    probe = Path(os.path.abspath(str(ctx.target_literal)))
    while not probe.exists() and probe.parent != probe:
        probe = probe.parent
    detected = _project.detect(probe)
    if detected is not None:
        project = ctx.project
        if project is None:
            return False
        if os.path.realpath(detected.root) != os.path.realpath(project.root):
            return False  # a file of another factory project: no permit
    return True


def _architect_delta_create(ctx) -> bool:
    """The architect's change analysis (ORCH-493, methods/delta-analysis.md
    step 3): a ``Write`` that CREATES a file under the temporary directory
    — the scratch facts (a1) and (a2) above, shared and not copied — by the
    row ``vsdd-factory:architect``, while the project's one live run is of
    the workflow ``feature``. Nothing wider: an ``Edit``, a ``Write`` over
    an existing file, another agent's row and another workflow get nothing
    here; and a live run that cannot be read, or of which more than one is
    live, permits nothing (ORCH-3, positive grammar)."""
    if ctx.tool != "Write":
        return False
    row = ctx.row  # PolicyInvalid leaves: the reading rule's crash
    plugin = _plugin()
    if plugin is None:
        return False
    if str(row.name) != f"{getattr(plugin, 'PLUGIN_NAME')}:architect":
        return False
    target = ctx.target
    if target is None or os.path.lexists(target):
        return False  # a CREATE: a Write over an existing file gets nothing
    if not _tmp_forms(ctx) or not _in_no_project(ctx):
        return False
    project = ctx.project
    if project is None:
        return False
    try:
        from ..state import runs as _runs

        live = _runs.runs_list(project, live=True)
    except Exception:
        return False
    if len(live) != 1:
        return False  # no live run, or more than one: no permit (ORCH-3)
    return live[0].get("workflow", "") == "feature"


def _literal_as_measured(ctx, literal: str) -> Path:
    """The literal as D4 measures it (WR-C2-1): the shortest ancestor of the
    literal whose realpath is the project root's stands for the root, and the
    rest of the literal joins the root's realpath as typed, symlinks
    unresolved — ``<root>/dirlink/lib.rs`` is measured beside ``dirlink``,
    not where ``dirlink`` resolves. A literal no ancestor anchors is measured
    wholly as typed."""
    path = Path(literal)
    project = ctx.project
    if project is None:
        return path
    real_root = os.path.realpath(project.root)
    anchor = None
    for ancestor in path.parents:  # deepest first; the shallowest match stands
        if os.path.realpath(ancestor) == real_root:
            anchor = ancestor
    if anchor is None:
        return path
    return Path(real_root) / path.relative_to(anchor)


def _contained_fact(ctx, path: Path, resolve: bool = True) -> bool:
    """The one fact of D4 for a file path: inside a story or spike worktree
    that holds the call, or under the state directory ``<root>/.factory``.
    ``resolve=False`` takes the path as typed, symlinks unresolved."""
    project = ctx.project
    if project is None:
        return False
    resolved = Path(os.path.realpath(path)) if resolve else Path(os.path.abspath(path))
    worktree = _worktree_holding(ctx, project)
    if worktree is not None and _inside(worktree, resolved):
        return True
    state = Path(os.path.realpath(Path(project.root) / ".factory"))
    return _inside(state, resolved)


def _worktree_holding(ctx, project, where=None) -> Path | None:
    """The story or spike worktree of ``project`` that holds ``where`` — the
    call's ``where``, or a segment's own (D4) — or ``None``. It is the
    worktree git itself would discover from the place (ORCH-704): the
    nearest ancestor of the resolved ``where`` that holds a ``.git`` entry,
    a file or a folder, is that worktree's root, so a ``.git`` between the
    place and the worktree's root — a nested repository, a forged pointer —
    answers ``None``. And the worktree is answered only where its OWN
    ``.git`` entry is the one of its place (ORCH-750): a worktree classed by
    its place whose entry names another git directory — another story's, a
    forger's own making, ``<root>/.git`` — gets no permit here; the place
    stays a story's for the write scopes and the tests-first rule, which ask
    :func:`_worktree_holding` for no permit of theirs."""
    from .. import project as _project

    where = where or ctx.where
    if not where:
        return None
    detected = _project.detect(where)
    if detected is None or detected.worktree is None:
        return None
    if detected.worktree.kind not in ("story", "spike"):
        return None
    if os.path.realpath(detected.root) != os.path.realpath(project.root):
        return None
    found = Path(os.path.realpath(detected.worktree.path))
    try:
        walked = Path(os.path.realpath(where))
    except (OSError, ValueError):
        return None
    while not os.path.lexists(walked / ".git"):
        if walked.parent == walked:
            return None
        walked = walked.parent
    if walked != found or not _project._real_linked_worktree(walked, project.root):
        return None
    return found


def _inside(root: Path, path: Path) -> bool:
    return path == root or str(path).startswith(str(root) + os.sep)


def _workflow(ctx) -> bool:
    if ctx.agent_type or ctx.agent_id:
        return False  # the main session only
    tool_input = ctx.tool_input
    if set(tool_input) - {"name", "args"}:
        return False
    name = tool_input.get("name")
    if not isinstance(name, str) or not name:
        return False
    plugin = _plugin()
    if plugin is None:
        return False
    prefix = f"{getattr(plugin, 'PLUGIN_NAME')}:"
    if not name.startswith(prefix):
        return False
    stem = name[len(prefix):]
    if not re.fullmatch(r"[a-z][a-z0-9-]*", stem):
        return False
    root = Path(getattr(plugin, "PLUGIN_ROOT"))
    return (root / "workflows" / f"{stem}.js").is_file()


def _skill(ctx) -> bool:
    """The ``skill`` row (``core``): a ``Skill`` call that names one thing
    this plugin ships and nothing else. The input holds ``skill`` and, at
    most, ``args``; the name is ``<plugin>:<stem>``; and the stem is a shipped
    skill (``skills/<stem>/SKILL.md``), for the main session and this
    plugin's own agents, or a shipped workflow (``workflows/<stem>.js``, whose
    command the platform runs through the same tool), for the main session
    only, as the ``workflow`` row. The shipped-file check is the row's guard:
    a name that is no file of this plugin gets no permit. The permit starts
    nothing: a workflow is still started by the tool ``Workflow``, which the
    ``workflow`` row approves and script-origin judges."""
    tool_input = ctx.tool_input
    if set(tool_input) - {"skill", "args"}:
        return False
    name = tool_input.get("skill")
    if not isinstance(name, str) or not name:
        return False
    # the key's presence, not the value's absence: a JSON null is a carried
    # `args` that is no string, not an absent one (fix-skill-row-C1-3)
    if "args" in tool_input and not isinstance(tool_input["args"], str):
        return False
    plugin = _plugin()
    if plugin is None:
        return False
    prefix = f"{getattr(plugin, 'PLUGIN_NAME')}:"
    if not name.startswith(prefix):
        return False
    stem = name[len(prefix):]
    if not re.fullmatch(r"[a-z][a-z0-9-]*", stem):
        return False
    root = Path(getattr(plugin, "PLUGIN_ROOT"))
    if (root / "skills" / stem / "SKILL.md").is_file():
        return _shell_caller(ctx)
    if (root / "workflows" / f"{stem}.js").is_file():
        return not (ctx.agent_type or ctx.agent_id)  # the main session only
    return False


# --- the Bash forms ---------------------------------------------------------

def _shell_caller(ctx) -> bool:
    """A shell caller: a row of this plugin's own agents, or the main
    session's row — never a ``tool_only`` row (the clerk and the planners run
    the tool alone), never an unlisted row (an agent typed ``other`` has no
    row of ours; WR-13)."""
    row = ctx.row  # PolicyInvalid leaves: the reading rule's crash
    if row.get("tool_only"):
        return False
    name = str(row.name)
    if name == "main":
        return True
    plugin = _plugin()
    if plugin is None:
        return False
    return name.startswith(f"{getattr(plugin, 'PLUGIN_NAME')}:")


def _bash(ctx, scope: str, rows: list[str], row) -> list[str]:
    """The Bash rows: the plain ``vsdd`` call belongs to the ``vsdd`` row;
    every other text is read by :func:`read_command` and each of its calls is
    approved by the first form that holds."""
    if ctx.project is None:
        return []
    text = ctx.tool_input.get("command")
    if not isinstance(text, str) or not text:
        return []
    ids: list[str] = []
    command = ctx.command
    if _is_plain_vsdd(command):
        if _vsdd(ctx, scope, command, row):
            ids.append("vsdd")
        return ids
    return _forms(ctx, scope, rows, command, text)


def _is_plain_vsdd(command) -> bool:
    # no handler: a reader that raises is this rule's crash, handled by check (5.1)
    return bool(command) and _caller.is_vsdd_call(command)


def _vsdd(ctx, scope: str, command, row) -> bool:
    plugin = _plugin()
    if plugin is None:
        return False
    if not _caller.is_vsdd_call(command):
        return False
    groups = _groups(ctx, plugin, command.segments[0])
    if not groups:
        return False
    if row.name == "main" and SCOPES.index(scope) < _CORE and "read" not in groups:
        return False  # below core the main session's read-only calls only
    return True


def _groups(ctx, plugin, segment) -> tuple[str, ...]:
    """The granting groups ``gate-guard`` gives one segment: its ``groups``
    when ``tool_call`` recognises the call and the verdict is ``granted``;
    ``()`` when the call is not recognised or not granted (plan 4)."""
    # no handler: P12 promises tool_call raises nothing; if it raises anyway,
    # check's own handling applies (5.1)
    call = plugin.tool_call(segment)
    if call is None:
        return ()
    walls = ctx.project.policy.walls  # PolicyInvalid leaves
    decision = plugin.decide_tool_call(call, ctx.row, walls)
    if getattr(decision, "verdict", "") != "granted":
        return ()
    return tuple(getattr(decision, "groups", ()) or ())


def _forms(ctx, scope: str, rows: list[str], command, text: str) -> list[str]:
    calls = read_command(text)
    if calls is None:
        return []
    if not _shell_caller(ctx):
        return []
    if command is None or command.opaque:
        return []
    if not _agree(command, calls):
        return []
    index = 0
    if (
        len(calls) >= 2
        and calls[0].program == "cd"
        and len(calls[0].args) == 1
        and _cd_target_fixed(calls[0].args[0])
        and calls[1].joiner == "&&"
    ):
        index = 1  # the leading cd approves nothing by itself
    # a text that holds a `;` or the null-device token is unparseable to the
    # base's own grammar — the base's answer for it is none — and only the
    # ruled conditions of the new forms (the topic page's "The new reads of a
    # builder's row") may permit it
    if (any(call.joiner == ";" for call in calls)
            or any(call.drop for call in calls)):
        new = _new_forms(ctx, scope, rows, command, calls)
        return new if new is not None else []
    approved: list[str] = []
    for position, call in enumerate(calls[index:], start=index):
        segment = command.segments[position]
        if segment.opaque or segment.assignments:
            return []
        form = _approve_one(ctx, scope, rows, call, segment, calls[index:], calls)
        if form is None:
            # a call the base's forms do not approve: a look call or a
            # tool-read text may yet hold, the ruled conditions whole
            new = _new_forms(ctx, scope, rows, command, calls)
            return new if new is not None else []
        if form not in approved:
            approved.append(form)
    return approved


def _cd_target_fixed(argument: str) -> bool:
    """A ``cd`` target no ``CDPATH`` can divert (WR-16): an absolute path, or
    a relative one that starts ``./`` or ``../``. A bare name is refused —
    sh, bash and dash consult ``CDPATH`` first, so the approved directory is
    not the one the call would run in."""
    return argument.startswith(("/", "./", "../"))


def _agree(command, calls: tuple[Call, ...]) -> bool:
    """The parse as second gate (D3): one segment a call, same program, args
    and joiner, no assignment, and no redirect but a dup's ``2>&1``."""
    if command.opaque or len(first_reading(command)) != len(calls):
        return False
    for segment, call in zip(command.segments, calls):
        if segment.opaque or segment.assignments:
            return False
        if segment.program != call.program or segment.args != call.args:
            return False
        if segment.joiner != call.joiner:
            return False
        if call.drop:
            expected = (("2>", "/dev/null"),)
        elif call.dup:
            expected = (("2>&", "1"),)
        else:
            expected = ()
        observed = tuple((redirect.op, redirect.target) for redirect in segment.redirects)
        if observed != expected:
            return False
    return True


def _approve_one(ctx, scope: str, rows: list[str], call: Call, segment,
                 rest: tuple[Call, ...], calls: tuple[Call, ...]) -> str | None:
    """The first form of the call that holds, or ``None``. ``rest`` is the
    call's tail: every call from the leading ``cd`` on, itself first;
    ``calls`` is the whole text's calls."""
    if "filter" in rows and call.joiner == "|" and _filter_form(call):
        return "filter"
    if "loopback" in rows and _loopback_form(ctx, call):
        return "loopback"
    if "command" in rows and _command_form(ctx, scope, call, segment, rest, calls):
        return "command"
    if "git" in rows and _git_form(ctx, scope, call, segment):
        return "git"
    if "read" in rows and _read_form(ctx, call, segment):
        return "read"
    return None


def _filter_form(call: Call) -> bool:
    """A call after a pipe: ``head``, ``tail`` or ``wc`` with options of
    ``READ`` and no operand; or ``grep`` with the options of ``READ`` but
    ``r``, one operand and no ``-e``. Option values are allowed (``tail -n
    20``, ``grep -A 5``); the operand rules stand (WR-1)."""
    if call.program in ("head", "tail", "wc"):
        split = _words(call.args, READ[call.program])
        return split is not None and not split[0]
    if call.program == "grep":
        split = _words(call.args, _FILTER_GREP)
        if split is None or "-e" in call.args:
            return False
        operands, _values = split
        return len(operands) == 1
    return False


def _command_form(ctx, scope: str, call: Call, segment, rest: tuple[Call, ...],
                  calls: tuple[Call, ...]) -> bool:
    """A configured command (D5). A string that reads as one call with no
    ``dup`` matches a call with the same program whose ``raw`` begins with
    its ``raw``; a string of several calls, or one that begins with its own
    ``cd``, matches the text call for call — program, raw, joiner and ``dup``
    (WR-2) — against the calls from the leading ``cd`` on, or against the
    whole text's calls when the string carries its own ``cd`` (the
    remainder's first joiner is the ``&&`` after the ``cd``, the string's is
    empty). Either way the call's ``where`` is the resolved root of the main
    checkout or of a worktree."""
    where_ok = _at_root_or_worktree(ctx, segment.where)
    if not where_ok:
        return False
    project = ctx.project
    for key, value in _configured_commands(project):
        wanted = _command_scope(key)
        if wanted is None or SCOPES.index(scope) < wanted:
            continue
        if not isinstance(value, str) or not value.strip():
            continue
        parsed = read_command(value)
        if parsed is not None and len(parsed) == 1 and not parsed[0].dup:
            want = parsed[0]
            if want.program == call.program and call.raw[: len(want.raw)] == want.raw:
                return True
            continue
        if _same_calls(rest, parsed) or _same_calls(calls, parsed):
            return True
    return False


def _same_calls(rest: tuple[Call, ...], parsed: tuple[Call, ...] | None) -> bool:
    """Whether the calls after a leading ``cd`` equal one configured string's
    calls, call for call (WR-2)."""
    if parsed is None or len(parsed) != len(rest):
        return False
    for position, (got, want) in enumerate(zip(rest, parsed)):
        if got.program != want.program or got.raw != want.raw or got.dup != want.dup:
            return False
        if position and got.joiner != want.joiner:
            return False
    return True


def _configured_commands(project) -> list[tuple[str, object]]:
    """The commands of ``[commands]``, of each ``[[component]]`` and — at a
    hub — of each ``[[repo]]`` entry's override (plan
    widen/wave-4/hub-state.md 3.9). No handler: a configuration reader that
    raises is check's own handling."""
    commands = project.config.get("commands")
    found: list[tuple[str, object]] = []
    if isinstance(commands, dict):
        found.extend(commands.items())
    components = project.config.get("component")
    if isinstance(components, list):
        for component in components:
            if isinstance(component, dict):
                own = component.get("commands")
                if isinstance(own, dict):
                    found.extend(own.items())
    entries = project.config.get("repo")
    if isinstance(entries, list):
        for entry in entries:
            if isinstance(entry, dict):
                own = entry.get("commands")
                if isinstance(own, dict):
                    found.extend(own.items())
    return found


def _command_scope(key: str) -> int | None:
    if key in _CORE_COMMAND_KEYS:
        return _CORE
    if key in _NEVER_COMMAND_KEYS:
        return None
    return _EXTENDED


def _at_root_or_worktree(ctx, where: str) -> bool:
    """``where`` is the resolved root of the main checkout or of a worktree."""
    project = ctx.project
    if project is None or not where:
        return False
    resolved = os.path.realpath(where)
    if resolved == os.path.realpath(project.root):
        return True
    worktree = _worktree_holding(ctx, project, where)
    return worktree is not None and resolved == str(worktree)


def _minus_c_agrees(minus_c: str, where: str) -> bool:
    """Whether git's ``chdir`` into the ``-C`` folder lands where the call's
    text resolves it (fix-git-write-rows-r4-C1-1). The shell reader normalizes
    the text logically — ``os.path.normpath``, which cancels a ``..`` against
    the part before it — while ``chdir`` resolves each part against the disk
    and follows a symbolic link before a later ``..`` climbs out of its
    target: the two part ways exactly when a linked part of the text precedes
    a ``..``, and then every operand of the call is judged against a folder
    git never runs in. An absolute text is compared by its realpath with the
    realpath of the reader's normalization; a relative text with a ``..`` in
    it names a folder the call's own working folder decides, which the reader
    holds only as text, so it agrees never."""
    if not minus_c.startswith("/"):
        return ".." not in minus_c.split(os.sep)
    return os.path.realpath(minus_c) == os.path.realpath(where)


def _git_form(ctx, scope: str, call: Call, segment) -> bool:
    if call.program != "git":
        return False
    args = call.args
    minus_c = None
    if args and args[0] == "-C":
        if len(args) < 3:
            return False
        minus_c = args[1]
        args = args[2:]
    # the fused ``-C<dir>`` is outside the grammar's forms (WR-12): the
    # subcommand slot then holds ``-C<dir>`` and no table has it
    if not args:
        return False
    sub = args[0]
    opt = GIT.get(sub)
    if opt is not None:
        return _git_table_form(ctx, call, segment, sub, opt, args[1:],
                               minus_c=minus_c)
    if SCOPES.index(scope) < _EXTENDED:
        return False
    read_opt = GIT_READ.get(sub)
    if read_opt is None:
        return False
    return _git_table_form(ctx, call, segment, sub, read_opt, args[1:],
                           read=True)


def _git_table_form(ctx, call: Call, segment, sub: str, opt: Opt,
                    words, read: bool = False, minus_c: str | None = None) -> bool:
    """The ``git`` form over one table: options of the table, operands inside
    the worktree, the row granting the subcommand's family (plan 3.3; the
    extended read form of 3.6, where the family is the family module's
    answer and no operand holds ``:`` — a ``<rev>:<path>`` reads another
    branch's file)."""
    resolved_operands: list = []
    split = _words(words, opt)
    if split is None:
        return False
    operands, _values = split
    where = segment.where
    worktree = _worktree_holding(ctx, ctx.project, where) if where else None
    if worktree is None:
        return False
    # the folder the call runs in — the ``-C`` folder's resolution over the
    # segment's own, the leading ``cd``'s target for a later call — must
    # stand on the disk as a real directory when the call is judged
    # (ORCH-721): a ``-C`` folder absent from the disk answers no decision
    # where it answered allow, the base's one narrowed cell (git fails there
    # today).
    if not os.path.isdir(where):
        return False
    write = not read and FAMILY.get(sub) == "git-commit"
    if write and ((minus_c is not None and _holds_dotgit(minus_c))
                  or _holds_dotgit(where)):
        return False
    if (sub in LITERAL_OPERANDS and minus_c is not None
            and not _minus_c_agrees(minus_c, where)):
        return False
    for operand in operands:
        if read and ":" in operand:
            return False  # D7: a <rev>:<path> gets no permit
        resolved = os.path.realpath(os.path.join(where, operand))
        if not _inside(worktree, Path(resolved)):
            return False
        # the path the index reading asks about: the operand's own path over
        # the resolved one — git changes into the ``-C`` folder and matches a
        # pathspec by its text (fix-git-write-rows-r3-C1-2); the realpath
        # stays with the fence above and the disk's checks
        asked = os.path.normpath(os.path.join(os.path.realpath(where), operand))
        if not _inside(worktree, Path(asked)):
            return False
        # a part named ``.git`` in any reading of ``add``'s or ``commit``'s
        # operand (ORCH-720); the operands of ``rm``, ``mv`` and ``restore``
        # are gathered through _collect_literal, whose own clause holds them
        if (write and sub not in LITERAL_OPERANDS
                and _names_dotgit(operand, asked, resolved)):
            return False
        resolved_operands.append((operand, resolved, asked))
    if sub in LITERAL_OPERANDS and not _literal_operands(
        sub, resolved_operands, str(worktree), ctx,
        staged=sub == "restore" and _staged_restore(words),
    ):
        return False
    row = ctx.row
    families = row.get("commands") or ()
    if read:
        from ..hooks import families as _families

        family_name = _families.family(segment)
        if family_name != "git-read":
            return False
        if not _families.granted(row, "git-read"):
            return False
    else:
        family = FAMILY[sub]
        if family not in families and "*" not in families:
            return False
    if FAMILY.get(sub) == "git-commit" and not _judges(ctx, "merge-guard"):
        return False
    return True


def _read_form(ctx, call: Call, segment) -> bool:
    opt = READ.get(call.program)
    if opt is None:
        return False
    split = _words(call.args, opt)
    if split is None:
        return False
    operands, values = split
    where = segment.where
    project = ctx.project
    worktree = _worktree_holding(ctx, project, where) if where else None
    if worktree is None:
        return False
    if not (_judges(ctx, "read-walls") and _judges(ctx, "secrets")):
        return False
    for word in tuple(operands) + tuple(values):
        resolved = os.path.realpath(os.path.join(where, word))
        if not _inside(worktree, Path(resolved)):
            return False
    if _is_recursive(call):
        row = ctx.row
        # The joined list of read-walls (the spike row's list with the
        # ledger entry's, the finding WR-spike-bounds-F2-2), never the row's
        # own alone.
        from .read_walls import deny_list

        denied = deny_list(ctx, row)
        product = _product_classes(project)
        if product is None or any(name in product for name in denied):
            return False
    return True


def _is_recursive(call: Call) -> bool:
    if call.program in _RECURSIVE:
        return True
    if call.program == "ls":
        return _uses_letter(call, "R")
    if call.program == "grep":
        return _uses_letter(call, "r")
    return False


def _product_classes(project) -> tuple[str, ...] | None:
    """The product classes of ``[_product].precedence``, or ``None`` when the
    precedence cannot be read (5.1): the recursive-reader limit then refuses,
    it never allows for want of a measurement (WR-10)."""
    try:
        classes = project.policy.classes
    except Exception:
        return None
    product = classes.get("_product") if isinstance(classes, dict) else None
    if isinstance(product, dict):
        precedence = product.get("precedence")
        if isinstance(precedence, (list, tuple)):
            return tuple(precedence)
    return None


# ============================================================================
# The new reads of a builder's row (the round fix-wave-read-permits; rows 65
# and 67 of the owner's list, answered on the owner's behalf on 2026-12-05,
# as narrowed by row 69 — the topic page tool-call-approval holds the text)
# ============================================================================

#: The three kinds that typed the fifteen calls (row 69's narrowing of
#: G-WHO): the row's name after the plugin's prefix names the kind.
_ELIGIBLE_KINDS = ("implementer", "test-writer", "devops")

#: The look call's programs (C3 of the ruling).
_WAVE_LOOK = ("ls", "cat")


def _wave_caller(ctx) -> bool:
    """G-WHO: a row of this plugin's own agents — not ``tool_only``, not the
    spike row — of the three kinds that typed the fifteen, whose
    ``commands`` list the word ``git-commit`` (a ``*`` does not count) and
    whose ``read_deny``, joined as read-walls joins it, names no product
    class."""
    row = ctx.row  # PolicyInvalid leaves: the reading rule's crash
    if row.get("tool_only") or row.get("spike"):
        return False
    plugin = _plugin()
    if plugin is None:
        return False
    name = str(row.name)
    prefix = f"{getattr(plugin, 'PLUGIN_NAME')}:"
    if not name.startswith(prefix) or name[len(prefix):] not in _ELIGIBLE_KINDS:
        return False
    if "git-commit" not in (row.get("commands") or ()):
        return False
    product = _product_classes(ctx.project)
    if product is None:
        return False
    from .read_walls import deny_list

    denied = deny_list(ctx, row)
    return not any(klass in product for klass in denied)


def _wave_worktree(project, path: str) -> str | None:
    """W: ``<the project's resolved root>/.worktrees/<id>``, the folder's
    name as stored, found by place with the root-anchored reader — story
    worktrees alone; a folder that only a ``.git`` pointer or a branch makes
    a worktree is none."""
    from .. import project as _project

    found = _project.containing_worktree(path, root=os.path.realpath(project.root))
    if found is None or found.kind != "story":
        return None
    return str(found.path)


def _wave_believed(ctx, project, word: str, worktree: str) -> bool:
    """(T1) W is believed only where the permit's own finder believes it:
    :func:`_worktree_holding`, asked for the same word of the call, answers
    that same folder — the worktree's own ``.git`` entry is the one of its
    place (ORCH-750), read once by the landed reader and never spelled a
    second time here. Where the finder does not believe the worktree, every
    new form answers what the base answers."""
    holding = _worktree_holding(ctx, project, word)
    return holding is not None and str(holding) == os.path.realpath(worktree)


def _bare_word(raw: str) -> bool:
    """Whether one raw token is a bare word: no quote character — the lexer
    guarantees the rest."""
    return "'" not in raw and '"' not in raw


def _absolute_parts(operand: str) -> list[str] | None:
    """The parts of an absolute operand below its leading ``/``, one trailing
    slash read away — ``None`` for a part ``..``, a part ``.`` or an empty
    part but that one."""
    body = operand.split("/")
    if not operand.startswith("/") or body[0] != "":
        return None
    body = body[1:]
    if body and body[-1] == "":
        body = body[:-1]
    if any(part in ("", ".", "..") for part in body):
        return None
    return body


def _filter_head(call: Call) -> bool:
    """F: directly after a pipe, ``head`` with the base's filter options and
    no operand."""
    if call.program != "head":
        return False
    split = _words(call.args, READ["head"])
    return split is not None and not split[0]


def _read_targets(segment) -> frozenset:
    """The read walls' own reading of the segment (5.4 S1), absolute: the
    permit takes only operands the reader names."""
    from ..hooks import reads

    return frozenset(
        os.path.abspath(target) for target in reads.read_targets(segment)
    )


def _look_call(ctx, call: Call, segment, worktrees: set) -> bool:
    """C3, the look call: bare ``ls`` or ``cat``, no ``-`` word, bare
    absolute operands that lie in ONE story worktree typed and resolved, no
    ``.factory`` of the worktree in the resolved form, no regular file of
    more than one link, and every operand among the paths the read walls'
    own reader names — so read-walls and secrets have judged what the permit
    takes. The null-device token may be its last token; a dup may not."""
    if call.program not in _WAVE_LOOK or call.dup:
        return False
    if any(word.startswith("-") for word in call.args) or not call.args:
        return False
    if not (_judges(ctx, "read-walls") and _judges(ctx, "secrets")):
        return False  # the walls judge what the permit takes, at full strength
    if any(not _bare_word(raw) for raw in call.raw[1:]):
        return False
    for operand in call.args:
        if _absolute_parts(operand) is None:
            return False
        typed = os.path.abspath(operand)
        resolved = os.path.realpath(operand)
        worktree = _wave_worktree(ctx.project, typed)
        if worktree is None:
            return False
        if not (_inside(Path(worktree), Path(typed))
                and _inside(Path(worktree), Path(resolved))):
            return False
        if not _wave_believed(ctx, ctx.project, operand, worktree):
            return False  # (T1) believed only where the own-pointer finder
            # answers the same folder — asked, never copied
        below = Path(os.path.relpath(resolved, worktree)).parts
        if any(part == ".factory" for part in below):
            return False
        try:
            status = os.stat(resolved)
        except OSError:
            pass  # a file that does not stand is judged by its place
        else:
            import stat as _stat

            if _stat.S_ISREG(status.st_mode) and status.st_nlink > 1:
                return False
        if typed not in _read_targets(segment):
            return False
        worktrees.add(worktree)
    return True


def _r1_call(ctx, call: Call, worktrees: set) -> bool:
    """R1: ``git -C <W itself>`` and then exactly ``status --short``, or
    ``log`` with only ``--oneline``, ``-<digits>`` and ``--format=%H`` and no
    operand, or ``show --stat HEAD`` — a positive list of three shapes, no
    revision but HEAD (row 69's second term). It reads neither the git table
    nor the families: the shapes are its own."""
    if call.program != "git" or call.dup or call.drop:
        return False
    args = call.args
    if len(args) < 3 or args[0] != "-C" or not _bare_word(call.raw[2]):
        return False
    where = args[1]
    if _absolute_parts(where) is None or where.endswith("/"):
        return False  # R1's letter: no empty part at all — the one trailing
        # slash is the look operand's allowance alone (C3)
    worktree = _wave_worktree(ctx.project, where)
    if worktree is None:
        return False
    # -C names W itself: no folder below it, never a link; the realpath half
    # guards a slot that links to another story's real worktree, inside the
    # project — the finder's ask below refuses only a place resolved outside
    # the project's own root, never that one
    if os.path.abspath(where) != worktree or os.path.realpath(where) != worktree:
        return False
    if not _wave_believed(ctx, ctx.project, where, worktree):
        return False  # (T1) believed only where the own-pointer finder
        # answers the same folder — asked, never copied
    worktrees.add(worktree)
    words = tuple(args[2:])
    if words == ("status", "--short"):
        return True
    if words and words[0] == "log":
        return all(
            re.fullmatch(r"-\d+", word) or word in ("--oneline", "--format=%H")
            for word in words[1:]
        )
    return words == ("show", "--stat", "HEAD")


def _tool_read_text(ctx, calls: tuple[Call, ...]) -> list[str] | None:
    """C4: the whole text one pipeline — bare ``vsdd``, ``-C``, one bare word
    whose realpath equals the hook's project's resolved root, ``config``,
    ``--json``, an optional ``2>&1`` as its last token — then F calls; no
    ``;``, no ``&&``, no other subcommand, no path to the tool. A call of one
    is the base's plain form's."""
    if len(calls) < 2 or calls[0].program != "vsdd" or calls[0].drop:
        return None
    if any(call.joiner == ";" for call in calls):
        return None
    first = calls[0]
    args = first.args
    if len(args) != 4 or args[0] != "-C" or args[2] != "config" or args[3] != "--json":
        return None
    if not _bare_word(first.raw[2]):
        return None
    try:
        if os.path.realpath(args[1]) != os.path.realpath(ctx.project.root):
            return None
    except OSError:
        return None
    for call in calls[1:]:
        if call.joiner != "|" or call.program != "head" or call.dup or call.drop:
            return None
        split = _words(call.args, READ["head"])
        if split is None or split[0]:
            return None
    return ["vsdd-read"]


def _new_forms(ctx, scope: str, rows: list[str], command,
               calls: tuple[Call, ...]) -> list[str] | None:
    """The new reads of a builder's row: the permit's ids when every
    condition (n1) to (n7) of the ruling holds, else ``None`` — the base's
    answer stands."""
    if SCOPES.index(scope) < _EXTENDED or not _wave_caller(ctx):
        return None                                   # (n1) G-WHO
    # (n2) G-CD, no call of the text a `cd`, is enforced by the positive list
    # below: a cd call is no look, filter or R1 call, so a text that holds one
    # answers none here whatever the caller (the round's confirm measured the
    # branch's removal answer-blind)
    tool_read = _tool_read_text(ctx, calls)
    if tool_read is not None:
        return tool_read                              # C4: the whole text
    worktrees: set = set()
    ids: list[str] = []
    for position, call in enumerate(calls):
        segment = command.segments[position]
        if segment.opaque or segment.assignments:
            return None
        if call.joiner == "|":                        # (n4) after a pipe
            if call.dup or call.drop or not _filter_head(call):
                return None
            ids.append("filter")
            continue
        if _look_call(ctx, call, segment, worktrees):
            # a look call is a call no base form approves — the base's forms
            # come first, so the read form's own call is not one, and it
            # carries no null-device token
            if _approve_one(ctx, scope, rows, call, segment, calls, calls) is not None:
                return None
            ids.append("look")
            continue
        # (n5): the null-device token rides a look call alone — a dropped git
        # call fails R1's own shape test below, so the token turns nothing else
        if _r1_call(ctx, call, worktrees):
            ids.append("git")
            continue
        return None
    if len(worktrees) > 1:
        return None                                   # (n7) one W a text
    return [form for form in dict.fromkeys(ids)]
