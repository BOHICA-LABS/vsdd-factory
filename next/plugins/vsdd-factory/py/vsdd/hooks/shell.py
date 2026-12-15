"""The Bash command splitter (plan 3.6; [[topic:rule-model]] ``where``).

``parse(text, cwd) -> Command`` splits one POSIX sh command into segments at
its joiners (``;``, ``&&``, ``||``, ``|``, ``&``, newline), and each segment
into assignments, the program, the arguments and the redirects. ``where`` is
the directory a rule tests — the segment's own ``git -C``/``vsdd -C``, the
``cd`` before it, or ``cwd`` — and ``""`` when unknowable: a target spelled
with an expansion or a glob is not guessed. ``opaque`` marks the constructs
the parser does not enter: a substitution, a subshell, a here-document,
``eval``, a shell interpreter running a command string (``sh -c`` and its
family), and ``xargs``; a rule sees such a segment whole. An
arithmetic span (``$((...))``) is not one of them — it evaluates, it runs
nothing — while it is plain arithmetic: it closes with ``))``, its inner
parentheses balance, and it holds only arithmetic characters. ``$((cmd) )``
and ``$((a)&&(b))`` are command substitutions (sh and bash end the span at
the ``)`` that closes its second ``(`` and reparse the rest —
``$((echo PWNED)|(cat))`` runs code), and a span nesting a command
substitution or a backtick runs code: all are opaque. A ``$[`` is bash and
zsh arithmetic whose extent is not the word loop's, and a ``${...}`` span
whose inner text is not plainly a name, an operator or ``$name`` — a quote
inside can hide the span's real end (``${y:-'}'$(id)}``) — counts a
substitution too, inside double quotes as well, where ``$[`` counts one and
a ``$'`` (ANSI-C quoting in bash and zsh, POSIX text in dash) always does.


The dialect is what ``sh`` accepts, which is what the Bash tool runs the
commands through; a bash-only keyword is read as an ordinary program name,
which is enough for what a rule may judge about it. ``parse`` never raises: an
internal fault degrades to one opaque segment carrying the whole text, never
to a wrong fact.


At the top level (depth 0) the parse is the union of the two readings (row 77,
way (B) with (i), fix-shell-interior-quoting-r3): today's reading — the base's,
3e88d490, kept whole under the ``_base`` keyword that :func:`_parse` carries
into ``_lex``, ``_read_word`` and ``_inner_command`` — is made first and is
never altered afterwards; then, only when the text holds a ``(``, the reader's
own interior reading is made beside it. Where the two disagree, the rules get
today's segments, the same objects in the same order, followed by ONE carrier
segment shaped as the reader shapes a subshell, whose interior is the second
reading whole: to every rule the command reads as
``<today's commands> ; ( <the second reading's commands> )``. The carrier only
adds — today's segments and the command's opaque mark are today's — and
:func:`second_reading` is the one way a rule reads the second reading.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field, replace

__all__ = ["Redirect", "Segment", "Command", "parse", "second_reading",
           "first_reading",
           "GIT_GLOBAL_VALUE_OPTIONS",
           "GIT_FREE_TEXT_OPTIONS", "free_text_value_words", "HEREDOC_SHELL_READERS",
           "shell_command_string", "cut_heredocs", "INNER_DEPTH", "spans",
           "without_spans", "data_heredoc_only", "walk", "heredoc_lone_opens"]

# No "\r": a carriage return is an ordinary word character in sh, bash, dash
# and zsh, so it cannot end a word or start a comment
# (step3-hook-runner-fix-3-C1-2).
_WORD_END = set(" \t\n;&|()<>")

_REDIRECT_OPS = (
    "<<-",
    "<<<",
    "<<",
    ">>",
    ">&",
    "<&",
    "<>",
    "&>>",
    "&>",
    ">|",
    ">",
    "<",
)

_ASSIGNMENT_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=")

#: Programs whose interior the parser does not enter.
_OPAQUE_PROGRAMS = ("eval", "xargs")

#: Leading programs that change nothing about what the wrapped call is: the
#: real program follows them, so the segment's program is the wrapped one
#: (``env FOO=1 git commit`` is a git call; S4R-rules-7). ``env``'s operand
#: assignments still read as the assignments they are, because the scan
#: stays ``at_program`` past a wrapper. A wrapper that runs its operand as a
#: command is here with its option grammar, so the wrapped git call is read
#: and judged at the place git would act; the common ones sit in the table
#: and an unknown one stays for merge-guard's opaque ruling to cover
#: (S4R-rules-C2-2).
_WRAPPER_PROGRAMS = frozenset(
    {"command", "env", "exec", "nohup", "time", "nice",
     "timeout", "stdbuf", "setsid", "ionice", "sudo", "builtin",
     "caffeinate"}
)

#: The options of the wrappers that stand alone (S4R-rules-7). Another
#: option-shaped word after a wrapper cannot be parsed here, and the segment
#: counts opaque: the wrapped program is not guessed.
_WRAPPER_FLAGS = {
    "caffeinate": ("-i", "-d", "-s", "-u"),
    "env": ("-i", "--ignore-environment"),
    "nice": (),
    "command": ("-p",),
    "time": ("-p",),
    "timeout": ("--preserve-status", "--foreground", "-v", "--verbose"),
    "stdbuf": (),
    "setsid": ("-w", "--wait", "-c", "--ctty", "--fork"),
    "ionice": (),
    "sudo": ("-b", "-E", "-e", "-H", "-h", "-i", "-k", "-K", "-l", "-n", "-s", "-v",
             "--preserve-env", "--login", "--non-interactive", "--reset-timestamp"),
}

#: The wrapper options that take a separate value word (``env -u NAME``,
#: ``nice -n 5``, ``timeout -s TERM``, ``stdbuf -o 0``, ``sudo -u root``), and
#: the long spellings that carry theirs attached (``--unset=NAME``). One row
#: per wrapper: a shared table has sudo's ``-R`` (--chroot) and ``-D``
#: (--chdir) paired wrongly, and env's ``-C``/``--chdir`` lose their value
#: (S4R-rules-C2-2).
_WRAPPER_VALUE_FLAGS = {
    "caffeinate": ("-t", "-w"),
    "env": ("-u", "--unset", "-S", "--split-string", "-C", "--chdir"),
    "nice": ("-n", "--adjustment"),
    "timeout": ("-s", "--signal", "-k", "--kill-after"),
    "stdbuf": ("-i", "-o", "-e"),
    "ionice": ("-c", "--class", "-n", "--priority"),
    "sudo": ("-u", "--user", "-g", "--group", "-p", "--prompt", "-C", "--close-from",
             "-R", "--chroot", "-D", "--chdir", "-T", "--command-timeout"),
}
_WRAPPER_LONG_VALUE_PREFIXES = {
    "env": ("--unset=", "--split-string=", "--chdir="),
    "nice": ("--adjustment=",),
    "timeout": ("--signal=", "--kill-after="),
    "stdbuf": ("--input=", "--output=", "--error="),
    "ionice": ("--class=", "--priority="),
    "sudo": ("--user=", "--group=", "--prompt=", "--close-from=", "--chdir=",
             "--chroot=", "--command-timeout=", "--preserve-env="),
}

#: The wrapper options that change the directory the wrapped program runs in,
#: and the one that changes the root it sees. A ``--chdir`` value resolves like
#: a ``cd`` for the wrapped call; a ``--chroot`` moves the whole tree, so no
#: directory outside can be related to it (S4R-rules-C2-2).
_WRAPPER_CHDIR_OPTIONS = {"env": ("-C", "--chdir"), "sudo": ("-D", "--chdir")}
_WRAPPER_CHROOT_OPTIONS = ("sudo",)

#: The interpreters a here-document's reader names when its body is the
#: commands themselves: the body stays part of such a segment's text, where
#: the body of ``cat``, ``tee`` or ``git commit -F -`` is data and stays out
#: (step4-rules-fix-3-C1-2).
HEREDOC_SHELL_READERS = frozenset({"sh", "bash", "dash", "zsh", "ksh"})

#: The wrappers that take a plain operand of their own before the wrapped
#: program: ``timeout 10 git commit`` spends ``10`` on the duration
#: (S4R-rules-C2-2).
_WRAPPER_LEADING_OPERANDS = {"timeout": 1}

#: How deep what a segment runs inside itself is read (decision D2): the
#: command itself, then three levels of inner text. A segment nested deeper
#: carries ``inner = None``.
INNER_DEPTH = 3


def spans(word: str) -> tuple[str, ...]:
    """The inner texts of the ``$(...)`` and backtick spans of one word, the
    here-document bodies cut out first, so a message's own punctuation is
    never read as span syntax (step4-rules-fix-4-C1-3)."""
    return _spans_scanned(word, _span_substitution)


def _spans_scanned(word: str, scan) -> tuple[str, ...]:
    if "$" not in word and "`" not in word:
        return ()
    word, _bodies = _cut_heredocs(word)
    found: list[str] = []
    index = 0
    size = len(word)
    while index < size:
        if word.startswith("$(", index):
            end = scan(word, index)
            found.append(word[index + 2 : end - 1] if end > index + 2 else "")
            index = end
            continue
        if word[index] == "`":
            close = word.find("`", index + 1)
            if close < 0:
                found.append(word[index + 1:])
                break
            found.append(word[index + 1 : close])
            index = close + 1
            continue
        index += 1
    return tuple(found)


def _spans_case(word: str) -> tuple[str, ...]:
    """:func:`spans` with the case-aware scan (ORCH-772): the reader's own
    reading's extractor alone — the public :func:`spans` keeps the base's
    scan for every caller (co-final-product-535-r2-C1-2)."""
    return _spans_scanned(word, _span_substitution_case)


def without_spans(word: str) -> str:
    """The word with its ``$(...)`` and backtick spans removed: the words the
    segment's own program runs, its substitutions judged as commands of
    their own (decision D2)."""
    if "$" not in word and "`" not in word:
        return word
    cleaned, _bodies = _cut_heredocs(word)
    pieces: list[str] = []
    index = 0
    size = len(cleaned)
    while index < size:
        if cleaned.startswith("$(", index):
            end = _span_substitution(cleaned, index)
            index = end
            continue
        if cleaned[index] == "`":
            close = cleaned.find("`", index + 1)
            index = size if close < 0 else close + 1
            continue
        pieces.append(cleaned[index])
        index += 1
    return "".join(pieces)


@dataclass(frozen=True)
class Redirect:
    """One redirect: the operator and its target as typed."""

    op: str
    target: str


@dataclass(frozen=True)
class Segment:
    """One simple command of the parse; ``joiner`` is the operator before it
    (``""`` for the first, a newline for a newline-separated one).

    ``inner`` holds what the segment runs inside itself (decision D2): the
    segments of its subshell's interior, of every ``$(...)`` or backtick span
    of its words, assignment values and redirect targets, and of a shell
    interpreter's command string, each parsed at the segment's own ``where``,
    in order. ``None`` when it runs nothing inside itself, or when something
    inside was not read: an inner segment opaque with no ``inner`` of its own
    (its only opacity a here-document read by a program that is no shell —
    data — excepted), a depth over :data:`INNER_DEPTH`, or another opacity of
    its own (``eval``, ``xargs``, a here-document, a header, a function body,
    ``<(…)``, a pipe-fed shell, an unparsed wrapper option). Every other
    field keeps its value, ``opaque`` too."""

    text: str
    joiner: str
    assignments: tuple[tuple[str, str], ...]
    program: str
    args: tuple[str, ...]
    redirects: tuple[Redirect, ...]
    where: str
    opaque: bool
    inner: tuple["Segment", ...] | None = None
    compound: bool = False  # opaque only as a brace group's first command (ORCH-946)
    #: the word of the shell's command string is typed as, or holds, an
    #: unquoted ANSI-C part: the word's own mark (:func:`_read_word`),
    #: carried here where ::_build_segment knows the operand of a
    #: c-carrying option. The rule's whole-command refusal reads it.
    ansi_c: bool = False
    #: a wrapper's directory option of the reader's own table set this
    #: segment's place at a word the reader cannot read (ORCH-2759): the
    #: write walls raise their record of an unread move over the wrapped
    #: program's own writes and its commands. ``where`` keeps its value.
    chdir_unread: bool = False
    #: the subshell's interior as typed, between the delimiters, quotes and
    #: escapes kept (ORCH-2853): where the reader leaves the interior
    #: unread, the segment's text is the rejoined words, and this slice is
    #: what the same interior reads as typed. Outside the class's equality
    #: and its hash: two readings that differ in the slice alone are the
    #: same segment, and today's reading still wins the union.
    interior_as_typed: str | None = field(default=None, compare=False)


@dataclass(frozen=True)
class Command:
    """The whole parse of one command text.

    ``left`` is the reason the command's typed text alone leaves the rule
    of the here-document reader — the closed grammar at the top level, and
    the lone `<<` beside the openers it pairs (co-final-product-375-r2;
    r3 (T1), one function of the typed text); it is empty when nothing
    left it. The merge guard refuses on this field alone, and no rule
    reads the text again."""

    text: str
    segments: tuple[Segment, ...]
    opaque: bool
    left: str = ""


class _Word:
    """A lexical word: its value with the quotes removed, whether that value
    is a guessable literal or carries an expansion or a glob, and whether a
    command substitution (``$(..)``, a backtick span) sits inside it. An
    arithmetic span counts only when it is a plain one: ``$((1+2))``
    evaluates, it runs nothing, while ``$((cmd) )`` is a command
    substitution and a span that nests one runs code."""

    __slots__ = ("text", "expanded", "subst", "ansi_c")

    def __init__(self, text: str, expanded: bool = False, subst: bool = False,
                 ansi_c: bool = False):
        self.text = text
        self.expanded = expanded
        self.subst = subst
        self.ansi_c = ansi_c


# --- lexer -------------------------------------------------------------------


class _TrackedTokens(list):
    """The lexer's token list, with the offset each token began at: ``at`` is
    the index the lexer had reached when the last token was appended, so a
    token and its start land together (ORCH-541). The parser reads a
    top-level subshell's interior as typed from the offsets of its
    delimiting parentheses."""

    def __init__(self, starts: list[int] | None):
        super().__init__()
        self._starts = starts
        self.at = 0

    def append(self, token):
        super().append(token)
        if self._starts is not None:
            self._starts.append(self.at)


def _lex(text: str, starts: list[int] | None = None,
         declined: list[tuple[int, int]] | None = None,
         _base: bool = False,
         ) -> list[tuple[str, object]]:
    """Tokenise into ``("word", _Word)`` and ``("op", str)``; comments drop.
    ``starts``, when given, receives the offset each token begins at, tokens
    in order (ORCH-541). ``declined``, when given, receives an ``(at, end)``
    pair for every ``$( ... )`` span of a double-quoted word whose whole-span
    reading was declined: ``end`` the index past the span's ``)`` as the
    quote-aware scan reads it, so the parser knows a ``(`` that opens inside
    the span the base's reading takes apart
    (fix-shell-interior-quoting-r2-C1-1). Under ``_base`` — today's reading
    (fix-shell-interior-quoting-r3) — the whole-span branch of a
    double-quoted ``$(`` is never taken and no span is declined."""
    tokens: list[tuple[str, object]] = _TrackedTokens(starts)
    index, size = 0, len(text)
    while index < size:
        tokens.at = index
        char = text[index]
        if char in " \t":
            index += 1
            continue
        if char == "\\" and text[index + 1 : index + 2] == "\n":
            # A line continuation where no word has begun — between words, at
            # a command's start, behind an operator or behind a line feed:
            # the pair is skipped like a blank, and whatever blanks or tabs
            # follow it end no word, so no empty word stands before the
            # command behind it and the command is read exactly as its
            # one-line twin (co-final-product-108-r4-C1-3).
            index += 2
            continue
        if char == "\n":
            tokens.append(("op", "\n"))
            index += 1
            continue
        if char == "#":
            end = text.find("\n", index)
            index = size if end < 0 else end
            continue
        if char in ";&|":
            pair = text[index : index + 2]
            if pair in ("&&", "||"):
                tokens.append(("op", pair))
                index += 2
                continue
            if char == "&":
                # &> and &>> are redirects, not a background joiner followed
                # by a redirection of the next segment.
                op, width = _redirect_op(text, index)
                if op is not None:
                    tokens.append(("op", op))
                    index += width
                    continue
            tokens.append(("op", char))
            index += 1
            continue
        if char == "(" and text.startswith("((", index):
            # An arithmetic command is one word, not a subshell of parens: its
            # inner << shifts, and no later real here-document's body is
            # given to it (ORCH-10).
            end = _arithmetic_command_end(text, index)
            if end is not None:
                tokens.append(("word", _Word(text[index:end])))
                index = end
                continue
        if char in "()":
            tokens.append(("op", char))
            index += 1
            continue
        if char in "<>&" or (char.isdigit() and _fd_hugs_redirect(text, index)):
            op, width = _redirect_op(text, index)
            if op is not None:
                tokens.append(("op", op))
                index += width
                continue
            if char in "<>&":
                tokens.append(("op", char))
                index += 1
                continue
        word, index = _read_word(text, index, declined, _base)
        tokens.append(("word", word))
    return tokens


def _redirect_op(text: str, index: int) -> tuple[str | None, int]:
    """The redirect operator at ``index``: a long form, or an fd number — any
    run of digits, as POSIX io_number allows (``2>``, ``10>>``) — or ``&``
    hugging a form (``>&``, ``&>``). Longest wins."""
    for form in _REDIRECT_OPS:
        if text.startswith(form, index):
            return form, len(form)
    # An fd number hugging the operator: 2>, 10>>
    if text[index].isdigit():
        probe = index
        while probe < len(text) and text[probe].isdigit():
            probe += 1
        if probe < len(text):
            for form in _REDIRECT_OPS:
                if text.startswith(form, probe):
                    return f"{text[index:probe]}{form}", probe - index + len(form)
    return None, 0


def _fd_hugs_redirect(text: str, index: int) -> bool:
    """Whether the run of digits at ``index`` is hugged by a redirect
    operator (``2>log``, ``10>/dev/null``): the number is then that
    operator's fd, not a word (step3-hook-runner-fix-3-C1-3)."""
    probe, size = index, len(text)
    while probe < size and text[probe].isdigit():
        probe += 1
    return probe < size and text[probe] in "<>"


def _read_word(text: str, index: int,
               declined: list[tuple[int, int]] | None = None,
               _base: bool = False,
               ) -> tuple[_Word, int]:
    """One word from ``index``: quotes, escapes and substitution spans read as
    their as-typed content; the word ends at a boundary character. ``declined``
    receives an ``(at, end)`` pair for every ``$( ... )`` span of a
    double-quoted word whose whole-span reading was declined — see
    :func:`_lex` (fix-shell-interior-quoting-r2-C1-1). Under ``_base`` —
    today's reading (fix-shell-interior-quoting-r3) — the substitution rides
    the word character by character, as the base read it."""
    size = len(text)
    parts: list[str] = []
    expanded = False
    subst = False
    ansi_c = False
    while index < size:
        char = text[index]
        if char in _WORD_END:
            break
        if char == "'":
            end = text.find("'", index + 1)
            if end < 0:
                parts.append(text[index + 1 :])
                index = size
                break
            parts.append(text[index + 1 : end])
            index = end + 1
            continue
        if char == '"':
            index += 1
            while index < size and text[index] != '"':
                if text[index] == "\\" and index + 1 < size and text[index + 1] == "\n":
                    # A shell joins the line inside double quotes: the pair is
                    # removed before the word is read (ORCH-2116). Inside
                    # single quotes both characters stay.
                    index += 2
                    continue
                if text[index] == "\\" and index + 1 < size and text[index + 1] in '"\\$`':
                    parts.append(text[index + 1])
                    index += 2
                    continue
                if text[index] in "$`":
                    expanded = True
                    if text[index] == "`":
                        subst = True
                    elif _opens_arithmetic(text, index):
                        # OR-ed in, never assigned: an arithmetic span later
                        # in the word must not unsee an earlier substitution
                        # (S3R-hook-runner-C2-1).
                        if not _arithmetic_harmless(text, index):
                            subst = True
                    elif text.startswith("$(", index):
                        # A command substitution is its own quoting context,
                        # also inside double quotes (ORCH-541): the span
                        # rides into the word whole, quotes and all, exactly
                        # as the unquoted branch takes it — the word's own
                        # closing quote cannot then sit inside the span.
                        # Whole only where the reading is exact by
                        # construction (fix-shell-interior-quoting-C1-1):
                        # both scans close the span with ')' at the same
                        # index strictly before the end of the text — a scan
                        # that returns the text's end has not found the
                        # span's end, and past a stray apostrophe both scans
                        # agree on nothing but the text's end — and the span
                        # holds no here-document opener, no backtick, no
                        # ANSI-C quoting and no '#' that begins a word, whose
                        # bodies and spans neither scan reads: the exactness
                        # grammar of _span_reading_exact. Everywhere else the
                        # word is read character by character, as the text
                        # outside a double-quoted string's substitutions is:
                        # never looser than the base read it.
                        subst = True
                        if not _base:
                            end = _span_substitution_case(text, index)
                            quoted_end = _span_substitution_quoted_case(text, index)
                            if (
                                end < size
                                and quoted_end == end
                                and _span_reading_exact(text, index, end)
                            ):
                                parts.append(text[index:end])
                                index = end
                                continue
                            if declined is not None and quoted_end < size:
                                # The span's end as the quote-aware scan gives
                                # it: a '(' the lexer later opens at an offset
                                # inside it sat inside the substitution,
                                # whatever the base's reading of the word made
                                # of it (fix-shell-interior-quoting-r2-C1-1).
                                declined.append((index, quoted_end))
                    elif text.startswith("${", index):
                        # The plain-text rule holds inside quotes too: a quote
                        # nested in the span hides its real end from the first
                        # '}' while the shell reads past it, and an escaped
                        # '\$' plants code a plain-looking reader then runs
                        # (S3R-hook-runner-C2-1). Only a plain span stays a
                        # literal; an unclosed one is not read at all.
                        close = text.find("}", index)
                        inner = text[index + 2 :] if close < 0 else text[index + 2 : close]
                        if close < 0 or not _parameter_plain(inner):
                            subst = True
                    elif text.startswith("$[", index):
                        # bash and zsh arithmetic: its extent is not the word
                        # loop's, and the escaped '\$' inside hides nothing
                        # (step3-hook-runner-fix-3-C1-1).
                        subst = True
                parts.append(text[index])
                index += 1
            index += 1  # the closing quote
            continue
        if char == "\\":
            if index + 1 < size:
                following = text[index + 1]
                if following == "\n":  # line continuation joins the words
                    index += 2
                    continue
                parts.append(following)
                expanded = expanded or following in "$`"
                index += 2
                continue
            index += 1
            continue
        if char == "$":
            expanded = True
            if text.startswith("$(", index):
                if _opens_arithmetic(text, index):
                    # $((...)) evaluates; it runs nothing — but only when it
                    # is a plain arithmetic span: $((cmd) ) runs a command
                    # substitution in sh and bash, and a nested $( or backtick
                    # runs code. OR-ed in, never assigned: an arithmetic span
                    # later in the word must not unsee an earlier
                    # substitution (S3R-hook-runner-C2-1).
                    if not _arithmetic_harmless(text, index):
                        subst = True
                else:
                    subst = True
                # today's reading rides the base's scan byte for byte; the
                # case-aware scan is the reader's own reading's
                # (co-final-product-535-r2-C1-2)
                end = _span_substitution_case(text, index) if not _base \
                    else _span_substitution(text, index)
                parts.append(text[index:end])
                index = end
                continue
            if text.startswith("${", index):
                close = text.find("}", index)
                if close < 0:
                    inner, end = text[index + 2 :], size
                else:
                    inner, end = text[index + 2 : close], close + 1
                if not _parameter_plain(inner):
                    # A quote or a brace quoted inside the span can hide its
                    # real end from the first '}' while the shell reads past
                    # it (S3R-hook-runner-C2-1): only a plain span stays a
                    # literal.
                    subst = True
                parts.append(text[index:end])
                index = end
                continue
            if text.startswith("$[", index):
                # bash and zsh arithmetic ($[$(id)]): its extent is not the
                # word loop's, so any $[ counts a substitution
                # (step3-hook-runner-fix-3-C1-1).
                subst = True
            if text.startswith("$'", index):
                # bash and zsh read $'...' as ANSI-C quoting, where \' does
                # not end the string; dash reads the POSIX way. The shells
                # disagree on where it ends, so it is never read as plain
                # text (step3-hook-runner-fix-3-C2-1). The word's own mark
                # rides beside ``subst``: the word is typed as, or holds, an
                # unquoted ANSI-C part, and the rule refuses whole rather
                # than decode it.
                subst = True
                ansi_c = True
            parts.append(char)
            index += 1
            continue
        if char == "`":
            expanded = True
            subst = True
            end = text.find("`", index + 1)
            end = size if end < 0 else end + 1
            parts.append(text[index:end])
            index = end
            continue
        if char == "*":
            expanded = True
            parts.append(char)
            index += 1
            continue
        if char == "?":
            expanded = True
            parts.append(char)
            index += 1
            continue
        if char == "[":
            # A '[' is no construct of its own: a shell ends the word at a
            # metacharacter whatever brackets are open, so the loop reads on
            # and only the glob sense of the bracket remains — blanks,
            # joiners, '$(' and backticks after it are read as anywhere else
            # (step3-hook-runner-fix-3-C1-1).
            expanded = True
            parts.append(char)
            index += 1
            continue
        parts.append(char)
        index += 1
    return _Word("".join(parts), expanded, subst, ansi_c), index


def _opens_arithmetic(text: str, index: int) -> bool:
    """Whether the ``$((`` of an arithmetic span opens at ``index``."""
    return text.startswith("$((", index)


#: What a plain arithmetic span may hold: digits, names, ``$name``, operators,
#: blanks and grouping. A quote, a semicolon or a backtick does not parse as
#: arithmetic, and ``$(`` hides in a per-character check, so both spell
#: trouble out loud below.
_ARITHMETIC_CHARS = frozenset(
    "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
    "_+-*/%()<>=!&|^~:,.$ \t"
)


def _arithmetic_harmless(text: str, start: int) -> bool:
    """Whether the ``$((`` opening at ``start`` begins a span that is plain
    arithmetic: it closes with ``))``, its inner parentheses balance, and it
    holds only arithmetic characters, no ``$(`` and no backtick. Such a span
    evaluates, it runs nothing. Any other ``$((`` — ``$((cmd) )``, which sh
    and bash run as a command substitution, ``$((a)&&(b))``, whose span ends
    at the ``)`` that closes its second ``(``, an unclosed one, one nesting
    ``$(...)`` — can run code, so the caller counts it a substitution."""
    end = _span_substitution(text, start)
    if end - start < 5 or not text.startswith("))", end - 2):
        return False
    inner = text[start + 3 : end - 2]
    return (
        "$(" not in inner
        and "`" not in inner
        and _parentheses_balance(inner)
        and all(char in _ARITHMETIC_CHARS for char in inner)
    )


def _parentheses_balance(span: str) -> bool:
    """Whether every ``(`` in ``span`` closes with a ``)`` and none closes
    unopened: sh and bash end an arithmetic span at the ``)`` that closes its
    second ``(`` and reparse the rest as a command substitution, so however
    arithmetic-looking, ``$((a)&&(b))`` and ``$((echo PWNED)|(cat))`` run
    code (S3R-hook-runner-C2-1)."""
    depth = 0
    for char in span:
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth < 0:
                return False
    return depth == 0


#: What the inner text of a ``${...}`` span may hold for the word loop's
#: reading of it to be the shell's: a name, the usual operators and
#: separators, blanks, ``$name`` and plain arithmetic. Anything else — a
#: quote, a backslash, a nested ``${`` or a parenthesis — can
#: hide the span's real end from the first ``}``, so it counts a
#: substitution (S3R-hook-runner-C2-1). ``@`` and ``!`` are out: bash 4.4+'s
#: ``${name@P}`` expands the value as a prompt string, which runs any
#: ``$(...)`` in it, and ``${!x}`` is indirect expansion through array
#: subscripts (step3-hook-runner-fix-3-C2-2). ``${@}`` then reads opaque,
#: which is safe.
_PARAM_PLAIN_CHARS = frozenset(
    "0123456789abcdefghijklmnopqrstuvwxyz"
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    "_-.,/:=+%#~ \t"
)


def _parameter_plain(span: str) -> bool:
    """Whether the inner text of a ``${...}`` span is plain: a name, an
    operator, ``$name`` or a plain arithmetic span, and nothing else."""
    index, size = 0, len(span)
    while index < size:
        char = span[index]
        if char == "$":
            if span.startswith("$(", index):
                if _opens_arithmetic(span, index) and _arithmetic_harmless(span, index):
                    index = _span_substitution(span, index)
                    continue
                return False
            if span.startswith("${", index):
                return False  # a nested ${...} span is not re-read
            following = span[index + 1] if index + 1 < size else ""
            if not (following.isalnum() or following == "_"):
                return False
            index += 2
            while index < size and (span[index].isalnum() or span[index] == "_"):
                index += 1
            continue
        if char in _PARAM_PLAIN_CHARS:
            index += 1
            continue
        return False
    return True


def _substitution_span_end(text: str, start: int, quoted: bool) -> int:
    """The index past the ``$(...)`` that opens at ``start``, the span's end
    read with a ``case`` construct known (ORCH-772): from the word ``case``
    at a command's start to its ``esac``, a ``)`` that closes a pattern list
    closes no parenthesis — the arms' commands stand inside the span, and
    the span ends at its own closing parenthesis, past ``esac``. The header
    is taken only where the word ``in`` stood (POSIX's ``case word in``), so
    a text a case word only passes through scans as it did. Quote awareness
    rides the ``quoted`` flag: a single-quoted string always, a backslash
    and a double-quoted string only when asked. A span with no ``case`` at
    a command's start is read parenthesis by parenthesis, as before. The
    case-aware scan of the reader's own reading alone, reached through
    :func:`_span_substitution_case` and
    :func:`_span_substitution_quoted_case`: today's reading rides
    :func:`_span_substitution` alone, the base's scan byte for byte
    (co-final-product-535-r2-C1-2), and never called
    :func:`_span_substitution_quoted`, whose one caller on the base was
    the reader's own reading: that function is kept byte for byte and
    has no caller since this cure. The ``else`` under a ``)`` that closes
    no frame cannot be reached: the frames are emptied only where the
    span returns (co-final-product-535-r2-C1-1)."""
    frames = ["("]  # the span's own opener
    cases: list[dict] = []  # open case constructs, innermost last
    index, size = start + 2, len(text)
    command = True  # a word here may open a case construct
    while index < size:
        char = text[index]
        if char == "'":
            close = text.find("'", index + 1)
            index = size if close < 0 else close + 1
            command = False
            continue
        if quoted and char == "\\":
            index += 2
            command = False
            continue
        if quoted and char == '"':
            index += 1
            while index < size and text[index] != '"':
                step = 2 if text[index] == "\\" else 1
                index += step
            index += 1
            command = False
            continue
        if char in " \t":
            index += 1
            continue
        if char == "(":
            previous = text[index - 1] if index else ""
            # a pattern's paren, `case x in (a)`, opens no frame — but the
            # `(` of a substitution in the case's own word does
            # (`case $(...) in`, the finding WR-rules-bash-17's form), and
            # so does the `(` of a process substitution in its header
            if not (cases and cases[-1]["await"]) or previous in "$<>":
                frames.append("(")
            command = True
            index += 1
            continue
        if char == ")":
            if cases and cases[-1]["await"] and cases[-1]["armed"]:
                cases[-1]["await"] = False  # the arm's pattern list ends
                command = True  # a command position again: the arm's own
                # first word may open a case of its own (a nested case)
            elif frames:
                frames.pop()
                if not frames:
                    return index + 1
                command = False
            else:
                command = False
            index += 1
            continue
        if char in ";&|<>{}\n`":
            if char == ";" and text[index + 1 : index + 2] == ";" and cases:
                # `;;` ends an arm: the next `)` closes the new arm's pattern,
                # and no `in` stands in a later arm's head
                cases[-1]["await"] = True
                cases[-1]["armed"] = True
            command = char != "`"
            index += 1
            continue
        if char.isalnum() or char in "_$.-/":
            if char.isalpha():
                run = index
                while run < size and (text[run].isalnum() or text[run] == "_"):
                    run += 1
                word = text[index:run]
                if word == "case" and command:
                    cases.append({"await": True, "armed": False})
                elif word == "esac" and command and cases:
                    cases.pop()
                elif word == "in" and cases and cases[-1]["await"]:
                    cases[-1]["armed"] = True
                index = run
                # an introducer of a compound command keeps a command
                # position for the word behind it (`then case`, `do case`)
                command = command and word in ("then", "do", "else", "elif")
                continue
            else:
                index += 1
            command = False
            continue
        command = False
        index += 1
    return size


def _span_substitution(text: str, start: int) -> int:
    """The index past the ``$(...)`` that opens at ``start``."""
    depth = 0
    index, size = start, len(text)
    while index < size:
        char = text[index]
        if char == "'":
            close = text.find("'", index + 1)
            index = size if close < 0 else close + 1
            continue
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                return index + 1
        index += 1
    return size


def _span_substitution_quoted(text: str, start: int) -> int:
    """The index past the ``$(...)`` that opens at ``start``, scanned with
    quote awareness: a double-quoted string of the span — and a backslash,
    within it as without — hides its parentheses, as a single-quoted string
    already does. Where this disagrees with :func:`_span_substitution`, which
    reads no double quotes, the span's end as that function gives it is not
    the shell's (fix-shell-interior-quoting-C1-1)."""
    depth = 0
    index, size = start, len(text)
    while index < size:
        char = text[index]
        if char == "\\":
            index += 2
            continue
        if char == "'":
            close = text.find("'", index + 1)
            index = size if close < 0 else close + 1
            continue
        if char == '"':
            index += 1
            while index < size and text[index] != '"':
                index += 2 if text[index] == "\\" else 1
            index += 1
            continue
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                return index + 1
        index += 1
    return size


def _span_substitution_case(text: str, start: int) -> int:
    """The index past the ``$(...)`` that opens at ``start``, a ``case``'s
    pattern list closing no parenthesis there (ORCH-772): the case-aware
    scan of the reader's own reading alone — today's reading rides
    :func:`_span_substitution`, byte for byte as the base read it
    (co-final-product-535-r2-C1-2)."""
    return _substitution_span_end(text, start, False)


def _span_substitution_quoted_case(text: str, start: int) -> int:
    """The index past the ``$(...)`` that opens at ``start``, scanned with
    quote awareness and a ``case`` construct known (ORCH-772): the
    case-aware scan of the reader's own reading alone, called where the
    reader's own reading called :func:`_span_substitution_quoted` on the
    base. Today's reading calls neither: it rides
    :func:`_span_substitution`, byte for byte as the base read it
    (co-final-product-535-r2-C1-2); :func:`_span_substitution_quoted` is
    kept byte for byte and has no caller since this cure
    (co-final-product-535-r2-C1-1)."""
    return _substitution_span_end(text, start, True)


def _span_reading_exact(text: str, start: int, end: int) -> bool:
    """Whether the ``$( ... )`` span between ``start`` and ``end`` is plain
    enough for its whole-span reading to be the shell's — exact by
    construction, a grammar and not a list of cases: everything in it is
    plain characters, ``'...'`` strings, ``"..."`` strings with backslash
    escapes, a backslash pair outside quotes and balanced parentheses, with
    no here-document opener (``<<``), no backtick and no ANSI-C quoting
    (``$'...'``, where ``\\'`` is an apostrophe neither scan reads so), no
    ``#`` that begins a word, and no ``)`` at the substitution's own depth
    inside a quoted string — the telling mark of the quote that jumps across
    the span's own closer, which is where both scans agree on an end the
    shell does not mean. Neither span scan reads a here-document's body, a
    comment's body or a backtick span, where an apostrophe or a parenthesis
    is data the scans mistake for shell text
    (fix-shell-interior-quoting-C1-1); a span that fails the grammar is read
    character by character, as the base read it."""
    inner = text[start + 2 : end - 1]
    if "<<" in inner:
        return False
    if "`" in inner:
        return False
    if "$'" in inner:
        return False
    depth = 0
    quote = ""  # "" plain, then the quote character while inside a string
    prior = " "  # a '#' first past the '(' opens its comment
    index, size = 0, len(inner)
    while index < size:
        char = inner[index]
        if quote == "'":
            if char == ")" and depth == 0:
                return False
            if char == "'":
                quote = ""
            index += 1
            continue
        if quote == '"':
            if char == ")" and depth == 0:
                return False
            if char == "\\":
                index += 2
                continue
            if char == '"':
                quote = ""
            index += 1
            continue
        if char == "\\":
            index += 2
            continue
        if char == "'" or char == '"':
            quote = char
            index += 1
            continue
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
        elif char == "#" and prior in _WORD_END:
            return False
        prior = char
        index += 1
    # The depth's balance needs no test: both span scans close the span with
    # the ')' at the same index, so inside the slice the depth never falls
    # back to 0 — the slice ends outside quotes at the span's own closer
    # (fix-shell-interior-quoting-r2-C2-1).
    return quote == ""


# --- here-documents -----------------------------------------------------------


def _cut_heredocs(text: str) -> tuple[str, list[tuple[str, str]]]:
    """Replace here-document bodies with nothing, so their lines are never
    read as commands; return the cleaned text and the ``(delimiter, body)``
    pairs in order of appearance. The opener's own line keeps its text — a
    redirect, a pipe or a joiner after the delimiter word runs there, so it
    stays in the parse (step4-rules-fix-3-C2-1) — and the bodies begin after
    that line's newline, in opener order when one line has several openers.
    The caller hangs a body back on the segment whose reader runs it (a
    shell interpreter; step4-rules-fix-3-C1-2) — the body of ``cat``,
    ``tee`` or ``git commit -F -`` is data and stays out. A ``#`` only
    comments at the start of a word (step4-rules-fix-4-C2-1), a here-string
    (``<<<``) and an arithmetic span open no here-document (ORCH-10)."""
    if "<<" not in text:
        return text, []
    pieces: list[str] = []
    bodies: list[tuple[str, str]] = []
    index, size = 0, len(text)
    while index < size:
        char = text[index]
        if char == "\\":
            pieces.append(text[index : index + 2])
            index += 2
            continue
        if char in "'\"":
            close = _matching_quote(text, index, char)
            pieces.append(text[index:close])
            index = close
            continue
        if char == "#" and _starts_comment(text, index):
            # A comment runs to its newline, as the lexer reads it: an
            # apostrophe or a << inside it quotes and opens nothing
            # (step4-rules-fix-4-C1-3). Mid-word (a#b, x#1, ${#x}) the # is
            # an ordinary character of the word, and sh, bash and dash run
            # what follows it (step4-rules-fix-4-C2-1).
            end = text.find("\n", index)
            index = size if end < 0 else end
            continue
        if char == "$" and text.startswith("$((", index):
            # An arithmetic span evaluates, it opens nothing: the span's
            # characters pass through whole, its << shifting
            # (ORCH-10).
            end = _span_substitution(text, index)
            pieces.append(text[index:end])
            index = end
            continue
        if char == "(" and text.startswith("((", index):
            end = _arithmetic_command_end(text, index)
            if end is not None:
                pieces.append(text[index:end])
                index = end
                continue
        if char == "<" and text.startswith("<<<", index):
            # A here-string feeds one word: no < of it opens a
            # here-document (ORCH-10).
            pieces.append("<<<")
            index += 3
            continue
        if char == "<" and text.startswith("<<", index) and _heredoc_starts_op(text, index):
            openers = _line_openers(text, index)
            if openers:
                index = _carry_bodies(text, openers, pieces, bodies)
                continue
        pieces.append(char)
        index += 1
    return "".join(pieces), bodies


def cut_heredocs(text: str) -> str:
    """The text with its here-document bodies cut out — the reader the
    substitution-span matcher in rules/merge_guard.py shares, so a message's
    own punctuation is not read as span syntax
    (step4-rules-fix-4-C1-3)."""
    cleaned, _bodies = _cut_heredocs(text)
    return cleaned


# --- the closed grammar of the here-document reader -----------------------------

#: The end word of an opener: a name, bare, or wholly inside one pair of
#: single or double quotes; behind it a blank, a tab, one of
#: ``; | & ) < >`` or the line's end (co-final-product-375-r2).
_HEREDOC_GRAMMAR_OPENER = re.compile(
    r"<<(-?)[ \t]*(?:([A-Za-z_][A-Za-z0-9_]*)"
    r"|'([A-Za-z_][A-Za-z0-9_]*)'"
    r'|"([A-Za-z_][A-Za-z0-9_]*)")'
    r"(?=[ \t;|&)<>]|$)")

#: A lone ``<<``: two, not three or more — a here-string's arm opens no
#: here-document (ORCH-10).
_HEREDOC_GRAMMAR_LONE = re.compile(r"(?<!<)<<(?!<)")


def heredoc_lone_opens(text: str) -> int:
    """The count of lone ``<<`` spans the typed text holds — two, not three
    or more, a here-string's arm among them no opener (ORCH-10) — the
    grammar's own count. The merge guard's arithmetic remedy reads it by
    this public name, as it reads no other part of the reader (the finding
    co-final-product-439-C2-4)."""
    return len(_HEREDOC_GRAMMAR_LONE.findall(text))

#: A substitution of plain characters only: it runs nothing of its own.
_HEREDOC_GRAMMAR_PLAIN = re.compile(r"\$\([A-Za-z0-9 _./:=+%@,-]*\)")

#: A brace span of a plain name only: ``${name}``.
_HEREDOC_GRAMMAR_BRACE = re.compile(r"\$\{[A-Za-z_][A-Za-z0-9_]*\}")

#: What a bare end word's body may not hold: the characters a continuation
#: or a joiner could hide behind (the rounds' e01, x02, t01, t02 cells).
_HEREDOC_GRAMMAR_BARE_BODY = re.compile(
    r"[`\\]|\$\(|\$\[|\$\{(?![A-Za-z_][A-Za-z0-9_]*\})")

#: The spans the closed grammar reads nowhere (r2 (T1)).
_HEREDOC_GRAMMAR_BANNED = ("$[", "$'", "((", "[[", "<(", ">(")

#: The message form — a here-document inside a substitution that is the
#: value of a commit's message or of the host tool's body — is outside the
#: grammar in this pass (r2 (N2); the director's ruling: a round of its own
#: behind this unit's stacking, each form with its rows in the strict
#: differential).
_HEREDOC_GRAMMAR_MESSAGE = re.compile(
    r"""("?)\$\(cat <<(-?)'([A-Za-z_][A-Za-z0-9_]*)'$""")


def _heredoc_grammar_line(line: str, state, start: int = 0):
    """One line of :func:`_heredoc_grammar_outside`, character by character:
    the openers the line holds, the place the text leaves the grammar at —
    ``(index, reason)`` — and the quote that stands open at the line's end.
    A ``#`` at a line's start or behind a blank or tab comments to the
    line's end (r2 (T1))."""
    i, size, ops = start, len(line), []
    while i < size:
        ch = line[i]
        if state == "'":
            close = line.find("'", i)
            if close < 0:
                return ops, None, state
            i = close + 1
            state = None
            continue
        if ch == "\\":
            return ops, (i, "a backslash"), state
        if ch == "`":
            return ops, (i, "a backquote"), state
        if ch == "\r":
            return ops, (i, "a carriage return"), state
        if ch == "$":
            message = _HEREDOC_GRAMMAR_MESSAGE.match(line, i) \
                if state is None else None
            if message and message.end() == size:
                return ops, (i, "an opener inside a substitution"), state
            if line.startswith("$((", i):
                if _HEREDOC_GRAMMAR_LONE.search(line, i + 2):
                    return ops, (i, "an arithmetic span"), state
            if line.startswith("$(", i):
                plain = _HEREDOC_GRAMMAR_PLAIN.match(line, i)
                if not plain:
                    return ops, (i, "a substitution that is not of plain "
                                 "characters"), state
                i = plain.end()
                continue
            if line.startswith("${", i):
                brace = _HEREDOC_GRAMMAR_BRACE.match(line, i)
                if not brace:
                    return ops, (i, "a ${ that is not ${name}"), state
                i = brace.end()
                continue
            if line.startswith("$[", i):
                if _HEREDOC_GRAMMAR_LONE.search(line, i + 2):
                    return ops, (i, "an arithmetic span"), state
                return ops, (i, "a $["), state
            if state is None and line[i + 1:i + 2] in ("'", '"'):
                return ops, (i, "a $' or a $\""), state
            i += 1
            continue
        if state == '"':
            if ch == '"':
                state = None
            i += 1
            continue
        if ch == "'":
            state = "'"
            i += 1
            continue
        if ch == '"':
            message = _HEREDOC_GRAMMAR_MESSAGE.match(line, i)
            if message and message.end() == size:
                return ops, (i, "an opener inside a substitution"), state
            state = '"'
            i += 1
            continue
        if ch == "#":
            if i == 0 or line[i - 1] in " \t":
                return ops, None, state  # a comment to the line's end
            return ops, (i, "a # inside a word"), state
        for banned in _HEREDOC_GRAMMAR_BANNED:
            if line.startswith(banned, i):
                if banned in ("((", "$[") and _HEREDOC_GRAMMAR_LONE.search(
                        line, i + 2):
                    return ops, (i, "an arithmetic span"), state
                return ops, (i, "a " + banned), state
        if ch == "<" and line.startswith("<<", i):
            run = i
            while run < size and line[run] == "<":
                run += 1
            if run - i >= 3:
                i = run  # three or more: no opener of a here-document
                continue
            opener = _HEREDOC_GRAMMAR_OPENER.match(line, i)
            if not opener:
                return ops, (i, "an opener whose end word is not a bare or "
                             "wholly quoted name"), state
            ops.append((opener.group(1) == "-",
                        opener.group(2) or opener.group(3) or opener.group(4),
                        opener.group(2) is None))
            i = opener.end()
            continue
        i += 1
    return ops, None, state


def _heredoc_grammar_read(text: str) -> tuple[str, frozenset[int]]:
    """Why the text leaves the closed grammar of the here-document reader,
    with the line indexes of the bodies and end lines it pairs, or ``""``
    over an empty set when it does not leave it (r2 (T1), (T2)). The text
    is read from its start in one of three places — outside quotes, inside
    single quotes, inside double quotes. Outside quotes and inside double
    quotes it holds no backslash, no backquote, no carriage return, none of
    the spans :data:`_HEREDOC_GRAMMAR_BANNED` lists; a ``$(`` only as a
    substitution of plain characters, a ``${`` only as ``${name}``; a ``#``
    only at a line's start or behind a blank or tab. Anything else, and the
    text has left the grammar — refused when a lone ``<<`` (two, not three
    or more) stands anywhere behind that point; with none behind it, the
    text is read as today. AN OPENER is ``<<`` or ``<<-`` outside quotes and
    comments, then blanks or tabs or none, then the end word: a name, bare
    or wholly inside one pair of quotes, then a blank, a tab, one of
    ``; | & ) < >`` or the line's end. One or several openers on a line; no
    quote stands open at an opener's line's end; the bodies follow in
    order. A body ends at the first line that is the end word (the dash
    form: after its leading tabs alone are taken off). For a bare word the
    body holds no backslash, no backquote, no ``$(``, no ``$[``, and a
    ``${`` only as ``${name}``; for an opener without the dash the body
    holds no line that is the end word behind leading tabs. The end line
    stands in the text."""
    lines = text.split("\n")
    index, state = 0, None
    bodies: set[int] = set()

    def outside(line: int, reason: str) -> str:
        return f"at line {line + 1}: {reason}"

    while index < len(lines):
        ops, lost, state = _heredoc_grammar_line(lines[index], state)
        if lost:
            if ops:
                return outside(index, lost[1] + " on an opener's line"), \
                    frozenset(bodies)
            if _HEREDOC_GRAMMAR_LONE.search(
                    lines[index][lost[0]:] + "\n"
                    + "\n".join(lines[index + 1:])):
                return outside(index, lost[1] + " before a `<<`"), \
                    frozenset(bodies)
            return "", frozenset(bodies)
        if ops and state is not None:
            return outside(index, "a quote left open at the end of an "
                           "opener's line"), frozenset(bodies)
        opener_line = index
        index += 1
        for dash, word, quoted in ops:
            ended = False
            while index < len(lines):
                line = lines[index]
                if (line.lstrip("\t") if dash else line) == word:
                    bodies.add(index)
                    index += 1
                    ended = True
                    break
                if not dash and line.lstrip("\t") == word:
                    return outside(
                        opener_line,
                        "the end word behind leading tabs in the body of an "
                        "opener without the dash"), frozenset(bodies)
                if not quoted and _HEREDOC_GRAMMAR_BARE_BODY.search(line):
                    return outside(
                        opener_line,
                        "a bare end word whose body holds a backslash, a "
                        "backquote or a substitution"), frozenset(bodies)
                bodies.add(index)
                index += 1
            if not ended:
                return outside(opener_line, "no end line"), \
                    frozenset(bodies)
    return "", frozenset(bodies)


def _heredoc_grammar_outside(text: str) -> str:
    """Why the text leaves the closed grammar of the here-document reader,
    or ``""`` — the reason :data:`Command.left` carries."""
    return _heredoc_grammar_read(text)[0]


#: The head of the rule of the typed text alone's reason (r3 (T1)): the two
#: characters stand somewhere beside the openers the grammar's reader pairs
#: at the top level.
_HEREDOC_ALONE_HEAD = (
    "a `<<` that is no here-document opener of the command's own top "
    "level (")


#: The message form's ruled command of the reader's own (ORCH-2029; the
#: orchestrating session's ruling on the list): the substitution may be the
#: whole value of a message option of this command and of the host module's
#: five message-form commands, and of no others. The host commands are the
#: host module's own table
#: (:data:`vsdd.delivery.host.MESSAGE_FORM_COMMANDS`), read from there by a
#: public name as the merge guard reads
#: :data:`vsdd.delivery.host.MERGE_ARGV` (the finding ORCH-2257). A short
#: bundle (``-am``) and the plain ``-b`` answer the rule's sentence beside
#: them; the form itself is read only behind the ruled options.
_MESSAGE_FORM_PROGRAMS = (((("git", "commit"), ("-m", "--message")),))


def _message_form_programs():
    """The message form's ruled commands and their own option words: the
    commit with its two message options, each of the host module's five
    message-form commands with its body option, the attached form of each
    read behind the same names (ORCH-2029's ruling (T1): the option word is
    held against the matched command's own option words and no other; the
    finding ORCH-2257)."""
    from ..delivery import host

    return _MESSAGE_FORM_PROGRAMS + host.MESSAGE_FORM_COMMANDS


_MESSAGE_FORM_SUBSTITUTION = re.compile(
    r"\"\$\(cat <<'(?P<endword>[A-Za-z_][A-Za-z0-9_]*)'$")

#: One middle word of the opener's line (the ruling (G2) on the third pass
#: of ORCH-2029): exactly one of a plain word of the characters the first
#: round's middle pattern allowed, one double-quoted value that holds no
#: double quote, dollar sign, backquote or backslash, or one single-quoted
#: value that holds no single quote.
_MESSAGE_FORM_MIDDLE_WORD = (
    r"-?[A-Za-z0-9_./=@%,:+~-]+"
    r"|\"[^\"$`\\]*\""
    r"|'[^']*'")

_MESSAGE_FORM_MIDDLE = re.compile(_MESSAGE_FORM_MIDDLE_WORD)


def _message_form_patterns():
    """The opener line's patterns, one per ruled command and its own option
    word (the ruling (G2) on the third pass of ORCH-2029): each matched
    from the line's first character to its last — blanks or tabs or none,
    the ruled command's words with one run of blanks or tabs between them,
    then any count of middle words each behind a run of blanks or tabs,
    then a run of blanks or tabs and the command's own option word, then,
    for a long option, one ``=`` or another run of blanks or tabs, the
    value's opening double quote, the substitution's opener and the line's
    end. A separator, a second command, a quote that a word opens and does
    not close, a quoted piece glued to a word and a word of any other
    character stand nowhere in such a line."""
    patterns = []
    for ruled, options in _message_form_programs():
        program = r"[ \t]*" + r"[ \t]+".join(re.escape(w) for w in ruled)
        for option in options:
            attached = (r"(?:[ \t]+|=)" if option.startswith("--")
                        else r"[ \t]+")
            patterns.append(re.compile(
                r"(?P<head>[ \t]*" + program
                + r"(?P<middles>(?:[ \t]+(?:" + _MESSAGE_FORM_MIDDLE_WORD
                + r"))*)[ \t]+(?P<option>" + re.escape(option) + ")"
                + attached + r")" + _MESSAGE_FORM_SUBSTITUTION.pattern))
    return patterns


def _message_form_opener(line):
    """The opener line's own match (the ruling (G2) on the third pass of
    ORCH-2029): one anchored pattern per ruled command and its own option
    word, matched from the line's first character to its last, and nothing
    read off the line by a split into words. Answers the match, or
    ``None``."""
    for pattern in _message_form_patterns():
        matched = pattern.match(line)
        if matched:
            return matched
    return None


def _message_form_read(text):
    """The message form's lines, or ``None`` when the text is not exactly
    the list's form (ORCH-2029). The form: the substitution
    ``$(cat <<'WORD'`` ... ``WORD`` ... ``)`` as the whole value of a ruled
    command's message option, the value inside one pair of double quotes;
    ``cat`` alone as the command of the substitution, the end word quoted
    and alone, no dash; the body's lines between the opener's line and the
    end line, the line behind the end line beginning with ``)`` and the
    quote closed; every other line of the text free of the two characters,
    so no second here-document and no lone ``<<`` rides beside the form.
    The opener's line is read by a positive grammar of the whole line, and
    nothing else passes (the ruling (G2) on the third pass of ORCH-2029):
    one anchored pattern from the line's first character to its last, the
    ruled command's words at the line's start behind blanks or tabs or
    none, then middle words of the three kinds alone, each closed, then the
    command's own option word and the value's opening double quote, with
    nothing read off the line by a split into words. By that grammar and
    by the fold of the grammar's own line reader over the lines before the
    opener's line (the ruling (G1)), no quote stands open before the
    opener's line, across its head or behind its closer: where the fold
    names a place the text leaves the grammar on one of the lines before
    it, or a quote stands open behind the last of them, there is no form.
    The middle word directly before the option word is no message-capable
    word, as on the second pass's mark. Answers the body lines with the
    end line, as the grammar's reader holds them, the opener line's index,
    the index of the line that closes the substitution, whose two
    characters ``)"`` are the form's own — the tail behind them is no line
    the form excuses: the views of the typed text read it like any other
    line, with the ``)"`` taken off (the finding co-final-product-439-C1-2)
    — and the opener line's own text before the value's opening quote,
    which the views walk while the form excuses the substitution (the
    ruling (T3) on ORCH-2029)."""
    lines = text.split("\n")
    for index, line in enumerate(lines):
        found = _message_form_opener(line)
        if found is None:
            continue
        # (G1) the opener's line begins outside every quote: the grammar's
        # own line reader, called and unmoved, folds over the lines before
        # it from the text's first line on; where it names a place the text
        # leaves the grammar on one of them, or a quote stands open behind
        # the last of them, there is no form
        state = None
        lost = None
        for earlier in lines[:index]:
            _ops, lost, state = _heredoc_grammar_line(earlier, state)
            if lost:
                break
        if lost or state is not None:
            continue
        head = found.group("head")
        # the option word takes one value: a message-capable word directly
        # before it has taken the option word itself as its value, and the
        # quoted text is no message (the shell reads ``-m -m "x"`` so) — as
        # on the second pass's mark
        previous = None
        for middle in _MESSAGE_FORM_MIDDLE.finditer(found.group("middles")):
            previous = middle.group(0)
        if previous is not None and (
                previous in ("-m", "--message", "--body", "-b") or (
                    previous.startswith("-")
                    and not previous.startswith("--")
                    and len(previous) > 1 and previous[-1] in "mb")):
            continue
        word = found.group("endword")
        body_at = None
        for follow in range(index + 1, len(lines)):
            if lines[follow] == word:
                body_at = follow
                break
        if body_at is None or body_at + 1 >= len(lines):
            return None
        closer = lines[body_at + 1]
        if not closer.startswith(")\""):
            return None
        # the value's closing quote closes the word: a word character glued
        # behind it (``)"x"``) means the value was not the substitution
        # alone
        if len(closer) > 2 and closer[2] not in " \t;|&":
            return None
        remainder = "\n".join(
            lines[:index] + [closer[2:]] + lines[body_at + 2:])
        if "<<" in remainder:
            return None
        bodies = frozenset(range(index + 1, body_at + 1))
        return bodies, index, body_at + 1, head
    return None


def _heredoc_typed_alone(text: str) -> str:
    """Why the typed text is refused by the rule of the typed text alone
    (r3 (T1), ORCH-1883), or ``""``. The top level is read by the closed
    grammar's reader, and a text that leaves it is refused whole. Beside
    the openers the reader pairs, the typed text holds no lone ``<<`` —
    two, not three or more — anywhere: not on any line outside quotes, not
    in a quoted word, not in a comment, not in the body of a top-level
    here-document. The text is read in three forms: as typed; with every
    continued line joined and every quote character taken away; the same
    with every backslash taken away. One such `<<`, and the whole command
    is refused. One function of the typed text: no parse is asked, and
    nothing is carried up from an inner text. The message form (ORCH-2029)
    is the one exception: a here-document inside a substitution that is the
    whole value of a ruled command's message option is read as its own
    opener, body and end line, and nothing wider. The form is given back
    only where the reason is the opener-inside-a-substitution reason at the
    form's own opener line; a reason of any other kind, or on any other
    line, is returned as the base returns it (the finding
    co-final-product-439-C1-2). Of the form's own lines the opener's line
    is excused in its substitution alone: the text before the value's
    opening quote is walked through the three views like any other line —
    and by the form's grammar no quote stands open before the opener's
    line, across its head or behind its closer, so the walk carries no
    quote over it — and the line that closes the
    substitution gives the views its tail behind ``)``"`` and keeps its
    ``)"`` — the three views read that tail like any other line."""
    reason, bodies = (_heredoc_grammar_read(text)
                      if "<<" in text else ("", frozenset()))
    consumed: frozenset[int] = frozenset()
    closer_at: int = -1
    opener_head = ""
    if reason:
        healed = _message_form_read(text)
        if healed is None:
            return reason
        form_bodies, opener_at, closer_at, opener_head = healed
        # the form is given back only where both readings take exactly the
        # list's form and nothing wider (ORCH-2029; the finding
        # co-final-product-439-C1-2): the grammar's reason must be the
        # opener-inside-a-substitution reason at the form's own opener
        # line, and no other reason on any other line is healed away
        if reason != (f"at line {opener_at + 1}: an opener inside a "
                      "substitution before a `<<`"):
            return reason
        bodies, consumed = form_bodies, frozenset((opener_at,))
    lines = text.split("\n")
    if closer_at >= 0:
        # the line that closes the substitution: its `)"` are the form's
        # own, and its tail behind them is walked through the three views
        # like any other line (the finding co-final-product-439-C1-2)
        lines[closer_at] = lines[closer_at][2:]
    state = None
    walked = []
    for index, line in enumerate(lines):
        if index in consumed:
            # the form's own opener line: the substitution is excused, and
            # the text before the value's opening quote — the middle among
            # it — is walked through the three views like any other line;
            # by the form's grammar (G1) and (G2) no quote stands open
            # before the opener's line or across its head, so the walk
            # carries no quote over it (the ruling (T3) on ORCH-2029)
            walked.append(opener_head)
            continue
        if index in bodies:
            if _HEREDOC_GRAMMAR_LONE.search(line):
                return (f"at line {index + 1}: a `<<` inside a "
                        "here-document's body")
            walked.append(line)
            continue
        buf = []
        position = 0
        while position < len(line):
            char = line[position]
            if state is None:
                if char == "#" and (position == 0
                                    or line[position - 1] in " \t"):
                    buf.append(line[position:])
                    break
                if char in "'\"":
                    state = char
                    buf.append(char)
                    position += 1
                    continue
                if (line.startswith("<<", position)
                        and not line.startswith("<<<", position)
                        and (position == 0 or line[position - 1] != "<")):
                    buf.append("\x00")
                    position += 2
                    continue
                buf.append(char)
                position += 1
            else:
                if char == state:
                    state = None
                buf.append(char)
                position += 1
        walked.append("".join(buf))
    rest = "\n".join(walked)
    if _HEREDOC_GRAMMAR_LONE.search(rest):
        return _HEREDOC_ALONE_HEAD + "as typed)"
    joined = rest.replace("\\\n", "")
    bare = joined.replace("'", "").replace('"', "")
    if _HEREDOC_GRAMMAR_LONE.search(bare):
        return (_HEREDOC_ALONE_HEAD
                + "with the continued lines joined and the quote "
                "characters taken away)")
    if _HEREDOC_GRAMMAR_LONE.search(bare.replace("\\", "")):
        return (_HEREDOC_ALONE_HEAD
                + "the same with the backslashes taken away)")
    return ""


def _line_openers(text: str, index: int) -> list[tuple[int, str, int, bool]]:
    """The here-document openers of the line the one at ``index`` opens, in
    order: ``(start, delimiter, after, quoted)`` each. Quotes on the line are
    read as quoting, so a ``<<`` inside them is no opener. Empty when the
    opener at ``index`` itself has no delimiter word: the line is then read
    as the ordinary characters it is."""
    delimiter, after, quoted = _heredoc_delimiter(text, index)
    if delimiter is None:
        return []
    line_end = text.find("\n", index)
    if line_end < 0:
        line_end = len(text)
    found: list[tuple[int, str, int, bool]] = [(index, delimiter, after, quoted)]
    position = after
    while position < line_end:
        char = text[position]
        if char in "'\"":
            position = _matching_quote(text, position, char)
            continue
        if char == "#" and _starts_comment(text, position):
            break  # the rest of the line comments: no more openers
        if char == "$" and text.startswith("$((", position):
            position = _span_substitution(text, position)
            continue
        if char == "(" and text.startswith("((", position):
            end = _arithmetic_command_end(text, position)
            if end is not None:
                position = end
                continue
        if (char == "<" and text.startswith("<<", position)
                and _heredoc_starts_op(text, position)):
            more, past, quoted_more = _heredoc_delimiter(text, position)
            if more is not None:
                found.append((position, more, past, quoted_more))
            position = past if more is not None else position + 2
            continue
        position += 1
    return found


def _starts_comment(text: str, index: int) -> bool:
    """Whether the ``#`` at ``index`` starts a comment, as the lexer reads
    one: at the start of a word — the text's beginning, or after a blank, a
    newline or an operator. Mid-word (``a#b``, ``x#1``, ``${#x}``, an URL's
    anchor) it is an ordinary character of the word, and sh, bash and dash
    run what follows it (step4-rules-fix-4-C2-1)."""
    return index == 0 or text[index - 1] in _WORD_END


def _arithmetic_command_end(text: str, index: int) -> int | None:
    """The index past the ``))`` that closes the arithmetic command
    ``((...))`` opening at ``index``, or ``None``: the span must close with a
    balanced ``))`` on the same line, holding no quote, backslash or
    backslash escape whose extent could hide that closer. Whatever names,
    ``${...}`` spans, ``$#`` or ``[..]`` subscripts it holds is arithmetic
    still (``(( ${#a} << 1 ))``, ``(( a[0] << 1 ))``); its ``<<`` shifts and
    opens no here-document (ORCH-10). A ``$(`` or a backtick runs a
    substitution inside the span, so the span is read as the characters it
    is and a ``<<`` there is judged where it lies."""
    depth = 0
    position, size = index, len(text)
    while position < size:
        char = text[position]
        if char in "'\"`\\\n":
            return None
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                inner = text[index + 2 : position - 1]
                if "$(" in inner or not _parentheses_balance(inner):
                    return None
                return position + 1
        position += 1
    return None


def _carry_bodies(text: str, openers: list[tuple[int, str, int, bool]],
                  pieces: list[str], bodies: list[tuple[str, str, bool]]) -> int:
    """Keep the openers' whole line in the cleaned text and cut each body
    after the line's newline, in opener order; the index past the last body
    comes back. A line with no newline (the text's last) carries no body."""
    start = openers[0][0]
    line_end = text.find("\n", openers[-1][2])
    if line_end < 0:
        pieces.append(text[start:])
        bodies.extend((delimiter, "", quoted)
                      for _s, delimiter, _a, quoted in openers)
        return len(text)
    pieces.append(text[start : line_end + 1])
    cursor = line_end + 1
    for order, (_start, delimiter, after, quoted) in enumerate(openers):
        # The first body is searched from the opener itself; each later one
        # from the line the body before it ended on.
        search_from = after if order == 0 else cursor - 1
        end = _heredoc_end(text, search_from, delimiter)
        bodies.append((delimiter, text[cursor:end].rstrip("\n"), quoted))
        # the closing line itself is no body and no command of the cleaned
        # text: the walk steps past it (WB-rules-order-2)
        newline = text.find("\n", end)
        cursor = len(text) if newline < 0 else newline + 1
    return cursor


def _matching_quote(text: str, index: int, quote: str) -> int:
    """Past the closing quote of the one that opens at ``index``."""
    index += 1
    size = len(text)
    while index < size:
        char = text[index]
        if char == "\\":
            index += 2
            continue
        if char == quote:
            return index + 1
        index += 1
    return size


def _heredoc_starts_op(text: str, index: int) -> bool:
    """``<<`` introduces a here-document when nothing rides before it: a
    blank, an operator or the line start."""
    if index == 0:
        return True
    before = text[index - 1]
    return before in " \t\n;&|(<>" or before.isdigit() or before == "&"


def _heredoc_delimiter(text: str, index: int) -> tuple[str | None, int, bool]:
    """The delimiter word after the ``<<`` at ``index``; quotes stripped, and
    whether the word was quoted (a quoted body is data, an unquoted body's
    substitutions run — the finding WR-rules-bash-5)."""
    size = len(text)
    index += 2
    if index < size and text[index] == "-":
        index += 1
    while index < size and text[index] in " \t":
        index += 1
    if index >= size or text[index] == "\n":
        return None, index, False
    if text[index] in "'\"":
        quote = text[index]
        close = text.find(quote, index + 1)
        if close < 0:
            return None, index, False
        return text[index + 1 : close], close + 1, True
    start = index
    while index < size and text[index] not in " \t\n;&|<>()":
        index += 1
    return (text[start:index] or None), index, False


def _heredoc_end(text: str, after: int, delimiter: str) -> int:
    """The start of the line that closes the body: the first line equal to the
    delimiter (leading tabs allowed, for ``<<-``), searched after the opener.
    The body ends where that line begins — the delimiter's own line is no
    part of the body, and no phantom segment reads it (the finding
    WB-rules-order-2)."""
    newline = text.find("\n", after)
    while newline != -1 and newline + 1 < len(text):
        line_end = text.find("\n", newline + 1)
        line_end = len(text) if line_end < 0 else line_end
        if text[newline + 1 : line_end].strip("\t") == delimiter:
            return newline + 1
        newline = line_end
    return len(text)


# --- assembly ------------------------------------------------------------------


def parse(text: str, cwd: str, _depth: int = 0, _base: bool = False,
          _joined: bool = False) -> Command:
    """Split one command; never raises. An internal fault degrades to one
    opaque segment carrying the whole text.

    At depth 0 the parse is the union of the two readings (row 77, way (B)
    with (i)): today's reading — made under the ``_base`` keyword, whole and
    first — then, only when the text holds a ``(``, the reader's own reading
    beside it; where the two disagree, today's segments followed by ONE
    carrier whose interior is the second reading (:func:`_united`). A
    reading made for an interior (depth over 0, or the base keyword itself)
    stays in the mode of the reading that asked for it: the union is made
    here and nowhere else. ``_joined`` marks the text as an interior the
    reader handed on as rejoined words, the backslash-and-line-feed pairs
    gone from it: there a `&` before a spaced `>`-family redirect cannot be
    told apart from the joined spelling, and the ahead-token reading of the
    joined `&` counts (co-final-product-108-r4-C2-1).

    The rule of the here-document reader is one function of the typed text
    (r3 (T1), ORCH-1883): :func:`_heredoc_typed_alone` reads the text as
    typed and nothing else — no inner text is judged as commands for it, no
    reason is carried up from anywhere — and the depth-0 arm lays its
    answer on the union's result, whatever :func:`_united` returned."""
    if _depth == 0 and not _base:
        command = _united(text, cwd)
        reason = _heredoc_typed_alone(text)
        if reason:
            return replace(command, left=reason)
        return command
    try:
        if _joined:
            return _parse_read(text, cwd, _depth, _base, True)
        return _parse(text, cwd, _depth, _base)
    except Exception:
        return _fault(text, cwd)


def second_reading(command: "Command") -> tuple[Segment, ...] | None:
    """The second reading's segments of a command the union armed, or
    ``None``: the interior of the carrier that ends the command's segments.
    The reader owns the carrier's shape — a rule asks this and never looks
    for the carrier itself."""
    try:
        segments = command.segments
        if segments:
            last = segments[-1]
            if (last.text == "" and last.joiner == ";" and last.program == ""
                    and last.args == () and last.assignments == ()
                    and last.redirects == () and last.opaque
                    and last.inner is not None):
                return last.inner
    except Exception:
        return None
    return None


def first_reading(command: "Command") -> tuple[Segment, ...]:
    """The command's segments but the carrier — the reading the places that
    COUNT the commands a caller typed count (ORCH-871). When the union
    armed the carrier (:func:`second_reading` is not ``None``) the carrier
    is the reader's own reading, no command the caller typed: its segment
    answers no count, and the segments but it — today's segments, the same
    objects in the same order — are the first reading. A command that
    carries no carrier answers its segments as they stand. Never raises: a
    command it cannot read answers its segments as they stand."""
    try:
        if second_reading(command) is not None:
            return command.segments[:-1]
    except Exception:
        pass
    return command.segments


def _fault(text: str, cwd: str) -> Command:
    """The parse fault's reading: one opaque segment carrying the whole
    text — the shape rules read by itself."""
    inert = Segment(
        text=text, joiner="", assignments=(), program="", args=(),
        redirects=(), where=os.path.abspath(cwd) if cwd else "", opaque=True,
    )
    return Command(text=text, segments=(inert,), opaque=True)


def _reading(text: str, cwd: str, base: bool) -> Command:
    """One guarded reading of ``text``: a fault inside it is the parse
    fault's single opaque segment, never a raise."""
    try:
        return _parse(text, cwd, 0, base)
    except Exception:
        return _fault(text, cwd)


def _united(text: str, cwd: str) -> Command:
    """The union of the two readings (the first entry's clauses (a) to (f)).
    Today's reading is made first and is never altered afterwards; the
    reader's own is made when the text holds a ``(`` — a subshell, a
    process substitution and a double-quoted substitution each need one —
    or the word ``case``, whose construct the reader's own reading reads
    (ORCH-772), and an error in it never drops today's. The result is
    today's reading itself when the text holds neither, when either reading
    is the parse fault's single opaque segment, or when the two readings'
    segment tuples are equal (the dataclass's own equality over every
    field, the text included). Otherwise today's segments, the same objects
    in the same order, then ONE carrier shaped as the reader shapes a
    subshell, its interior the second reading whole: the command reads as
    ``<today's commands> ; ( <the second reading's commands> )``. The
    carrier's text is empty so no rule reads it again, its joiner ``;`` so
    no rule reads today's last segment as piped into it, and the command's
    opaque mark is today's, never raised. The grammar's field is laid on
    the result by the depth-0 arm of :func:`parse`, the carrier riding
    beside it (ORCH-1883)."""
    today = _reading(text, cwd, True)
    carrier_possible = "(" in text \
        or re.search(r"\bcase\b", text) is not None
    if not carrier_possible:
        return today
    try:
        ours = _parse(text, cwd, 0, False)
    except Exception:
        return today  # an error in the new reading never drops today's
    fault = _fault(text, cwd)
    if today.segments == fault.segments or ours.segments == fault.segments \
            or today.segments == ours.segments:
        return today
    carrier = Segment(
        text="", joiner=";", assignments=(), program="", args=(),
        redirects=(), where=os.path.abspath(cwd) if cwd else "",
        opaque=True, inner=ours.segments,
    )
    return Command(text=text, segments=today.segments + (carrier,),
                   opaque=today.opaque)


def walk(segments):
    """Yield each segment, then :func:`walk` of its ``inner`` when that is a
    tuple — what the segment runs inside itself, depth first, each inner
    segment at its own place (plan wave-3 rules-bash 3.4). The one walk the
    rules read a command's whole segment tree by: a rule that loops the
    top-level segments alone sees only the command's surface. Never
    raises."""
    try:
        for segment in tuple(segments):
            yield segment
            if segment.inner is not None:
                yield from walk(segment.inner)
    except Exception:
        return


def _parse(text: str, cwd: str, _depth: int = 0,
           _base: bool = False) -> Command:
    """The four-argument reading: the door :func:`_reading` and
    :func:`_united` call, and the shape a test's stand-in of the reader
    keeps (test_fix_shell_interior_quoting). The flag stays off — the text
    here is as typed, the backslash-and-line-feed pairs in it, so a `&`
    before a spaced `>`-family redirect is told apart from the joined
    spelling; only an interior handed on as rejoined words reads through
    :func:`_parse_read` (co-final-product-108-r4-C2-1). The read computes
    no grammar field of its own: the depth-0 arm of :func:`parse` lays the
    typed text's answer on the union's result, and no inner text's reason
    is carried anywhere (co-final-product-375-r2-C1-2)."""
    return _parse_read(text, cwd, _depth, _base, False)


def _case_head_starter(current: list[object]) -> bool:
    """Whether the tokens since the last separator stand for a command's
    start: a `case` behind reserved words or none at all opens its
    construct there (`{ case`, `then case`, `do case`), and the header
    keeps them at its head (ORCH-772). Judged by the tokens since the last
    `;`, `&&`, `||`, `|`, `&`, line feed or `(` at that depth — not by the
    whole `current` a subshell's interior gathers (a case that is not the
    first command of its subshell opens its construct all the same)."""
    start = 0
    for index in range(len(current) - 1, -1, -1):
        kind, value = current[index]
        if kind == "op" and value in (";", "&&", "||", "|", "&", "\n", "("):
            start = index + 1
            break
    return all(
        kind == "word" and getattr(value, "text", "") in _RESERVED_WORDS
        for kind, value in current[start:]
    )


def _parse_read(text: str, cwd: str, _depth: int, _base: bool,
                _joined: bool) -> Command:
    cleaned, bodies = _cut_heredocs(text)
    starts: list[int] = []
    declined: list[tuple[int, int]] = []
    tokens = _lex(cleaned, starts, declined, _base)
    pending = list(bodies)
    # Where each top-level subshell's interior begins, as typed (ORCH-541):
    # the offset a `(` opened at, so the text between the delimiters — quotes
    # and escapes kept, here-documents cut as everywhere — is what its
    # interior is parsed from.
    typed: dict[int, str] = {}
    opened_at = 0
    # A `(` that opens inside the "$( ... )" span of a double-quoted word the
    # base's reading takes apart (fix-shell-interior-quoting-r2-C1-1): the
    # base read that subshell's interior from its rejoined tokens, and the
    # round never reads a spelling more loosely than the base did — the
    # group's positions are kept in `joined`, its interior parsed from the
    # rejoined words as the base read it.
    joined: set[int] = set()
    opened_declined = False

    # Group the tokens into simple commands at the joiners. A top-level
    # subshell swallows its tokens: its `cd` moves nothing outside it.
    groups: list[tuple[str, list[object], bool]] = []  # (joiner, tokens, subshell)
    current: list[object] = []
    joiner = ""
    depth = 0
    # A `|` kept across a line feed feeds the group the line feed ends: its
    # index is remembered, so a cd, pushd or popd that is its pipeline's
    # last element takes its hop as a plain move's (ORCH-1225) instead of
    # D10's last-element reading, which leaves the place unknown.
    kept_pipe: set[int] = set()
    fed_across = False
    # A `&` that line continuations alone join to a neighbouring `&`, `>`
    # or `<` is no background operator (ORCH-1313): the index of the group
    # a joined `&` prefixes is remembered here, and the backgrounded-move
    # clause beside D10 does not apply to a move it follows.
    joined_amps: set[int] = set()
    amp_pending = False
    last_was_op = False
    prev_op = ""
    # A `case` construct open in the grouping (ORCH-772), innermost last:
    # from the word `case` at a command's start to the `)` that closes its
    # first pattern list, a `)` closes no subshell, the header's tokens stand
    # as a segment of their own (the reserved words before the case at its
    # head), and the arms' statements are read at the construct's own level.
    # Today's reading — `_base` — is never moved by this: the state is kept
    # and the routes fire only in the reader's own reading.
    case_open: list[dict] = []
    for number, (kind, value) in enumerate(tokens):
        if kind == "op" and value == "&" and depth == 0 \
                and number > 0 and tokens[number - 1] == ("op", "|"):
            # The lexer's own token pair decides: the token next before the
            # ampersand token in the lexer's list is the bar token, and the
            # command behind keeps the bar's joiner. The lexer lays no token
            # for a blank, a tab or a backslash and a line feed between two
            # operators, so the bar-ampersand pipe (`|&`) is this pair
            # whatever the text between the two holds: bash and zsh feed the
            # command that follows both of the pipe's streams, and no
            # background operator stands here (ORCH-716, ORCH-2285). A
            # line-feed token, a word, an empty quoted word or a closing
            # parenthesis between the two is not the pair: the ampersand
            # keeps its own branch and the command behind keeps the joiner
            # `&` (the way of co-final-product-108-r4-C2-1).
            last_was_op = True
            prev_op = value
            joiner = "|"
            fed_across = False
            continue
        if kind == "word" and not _base and value.text == "case" \
                and _case_head_starter(current):
            case_open.append({"base": depth, "await": True, "armed": False})
        elif kind == "word" and not _base and case_open \
                and case_open[-1]["await"] and value.text == "in":
            case_open[-1]["armed"] = True
        elif kind == "word" and not _base and case_open \
                and value.text == "esac":
            case_open.pop()
        if kind == "op" and value == "(" and not _base and case_open \
                and case_open[-1]["await"]:
            # a pattern's paren: `case x in (a)` — no subshell opens there
            current.append((kind, value))
            continue
        if kind == "op" and value == "(":
            depth += 1
            if depth == 1:
                if current:
                    groups.append((joiner, current, False))
                    current = []
                if joiner == "&" and amp_pending:
                    joined_amps.add(len(groups))
                groups.append((joiner, [], True))
                opened_at = starts[number] + 1
                opened_declined = any(
                    at <= starts[number] < stop for at, stop in declined)
                joiner = ""
                continue
        if kind == "op" and value == ")" and not _base and case_open \
                and depth == case_open[-1]["base"]:
            # A `)` of the construct at its own depth closes no subshell
            # (ORCH-772): while the header waits, an armed `)` ends it — the
            # header stands as a segment of its own at the top level, the
            # reserved words before the case at its head — and inside a
            # subshell the token only drops: the interior's own parse, from
            # the text as typed, reads the construct whole. Past the header,
            # a later arm's `)` drops too, and `esac` spends the frame.
            if case_open[-1]["await"] and case_open[-1]["armed"]:
                case_open[-1]["await"] = False
                if depth == 0:
                    if current:
                        if joiner == "&" and amp_pending:
                            joined_amps.add(len(groups))
                        groups.append((joiner, current, False))
                    current = []
                    joiner = ""
            continue
        if kind == "op" and value == ")" and depth == 0:
            # A close of no subshell — a case arm's ``x)``. The tokens before
            # it are a case header: they stay a segment of their own when
            # they carry a substitution, whose command the walk reads (the
            # finding WR-rules-bash-17), and are dropped, as the landing's
            # shape keeps, when they are plain words.
            if any(token[0] == "word" and token[1].subst for token in current):
                if current:
                    if joiner == "&" and amp_pending:
                        joined_amps.add(len(groups))
                    groups.append((joiner, current, False))
                current = []
                joiner = ""
                continue
            current = []
            joiner = ""
            continue
        if kind == "op" and value == ")" and depth > 0:
            depth -= 1
            if depth == 0:
                # The subshell keeps its own tokens as its segment's text, so
                # a rule reads what the subshell itself holds and never the
                # whole command's (S4R-rules-3).
                if groups and groups[-1][2] and not groups[-1][1]:
                    groups[-1] = (groups[-1][0], current, True)
                    if opened_declined:
                        joined.add(len(groups) - 1)
                    else:
                        typed[len(groups) - 1] = cleaned[opened_at:starts[number]]
                current = []
                joiner = ""
                continue
        if kind == "op" and value == "|" and not _base and case_open \
                and case_open[-1]["await"]:
            # an alternation of the header's patterns, no pipeline's joiner:
            # the header stays one segment (`case x in a|b)`)
            current.append((kind, value))
            continue
        if kind == "op" and value == ";" and not _base and case_open \
                and depth == 0 and case_open[-1]["base"] == 0 \
                and cleaned[starts[number] + 1 : starts[number] + 2] \
                in (";", "&"):
            # `;;` (and `;&`, and `;;&`) ends an arm: the frame waits for
            # a pattern list again, and no `in` stands in a later arm's
            # head — at the next armed `)` the later arm's pattern tokens
            # stand as the header did, never carried into the arm's own
            # first command (ORCH-772, the later arm)
            case_open[-1]["await"] = True
            case_open[-1]["armed"] = True
        if kind == "op" and value in (";", "&&", "||", "|", "&", "\n") and depth == 0:
            if current:
                if fed_across and joiner == "|":
                    kept_pipe.add(len(groups))
                if joiner == "&" and amp_pending:
                    joined_amps.add(len(groups))
                groups.append((joiner, current, False))
                current = []
            elif value == "\n" and joiner in ("&&", "||", "|", "&"):
                if joiner == "|":
                    fed_across = True
                # POSIX continues a pipeline and an and-or list across a line
                # feed: the operator the line feed follows stays the joiner,
                # so the shell after the newline is read as the same list's
                # next command (co-final-product-108-C1-1, -C2-1).
                continue
            amp_pending = False
            if value == "&":
                # The raw text holds what the tokens do not: the pairs a
                # continuation is spelled with. Joined is the `&` where the
                # pairs alone stand between it and a `&` or `>` behind it —
                # read off the raw text — and where the token stream shows a
                # redirect op or another `&` before it with no word of text
                # between (`hugged`: every `&` a paired neighbour precedes,
                # and every `&` of a rejoined interior the pairs are
                # already gone from). A `&` any of these describe is no
                # background operator: dash and bash take the pairs out and
                # read `&&`, `&>`, `>&`, `2>&1` or `<&-` there and run the
                # move in the shell itself. A `>`-family redirect op behind
                # a blank, a tab or an empty word is no joined spelling
                # there: with the pairs still in the text, the blank decides,
                # and dash and bash run the `&`'s move in a child
                # (co-final-product-108-r4-C2-1). Only where the text is an
                # interior the reader handed on as rejoined words are the
                # pairs gone from it and `& >` cannot be told apart from
                # `&>`: the ahead token decides, empty words included.
                ahead = starts[number] + 1
                while cleaned[ahead:ahead + 2] == "\\\n":
                    ahead += 2
                hugged = last_was_op and prev_op not in (
                    ";", "&&", "||", "|", "\n", "(", ")")
                followed = ""
                for later in tokens[number + 1:]:
                    if later[0] == "word":
                        break
                    followed = later[1]
                    break
                amp_pending = cleaned[ahead:ahead + 1] in ("&", ">") \
                    or hugged \
                    or (_joined and followed in (">", ">>", ">|"))
            last_was_op = True
            prev_op = value
            joiner = "\n" if value == "\n" else value
            fed_across = False
            continue
        current.append((kind, value))
        if kind == "word":
            if value.text != "":
                # a word with text hides the op before it; an emptied
                # redirect target's empty word hides no op
                last_was_op = False
                prev_op = ""
        else:
            # a redirect op that rides in its group's own token list
            # (`2>`, `>&`, ...) still sits between the `&` and nothing
            last_was_op = True
            prev_op = value
    if current:
        if joiner == "&" and amp_pending:
            joined_amps.add(len(groups))
        groups.append((joiner, current, False))

    # Build the segments and thread `where` through them: `cd` moves the
    # later segments; `git -C` and `vsdd -C` name their own segment's spot.
    where_now = os.path.abspath(cwd) if cwd else ""
    where_start = where_now
    segments: list[Segment] = []
    fed = ""
    # ORCH-1096, the other reach (USER row 265, way (a1), term (22)): a move
    # takes the list's place on trust — the cd may fail, or never run at all
    # behind a `||` or a negation. Every later command the joiners do not
    # prove is read once more at the folder the move came from, so it must
    # pass at both places. The proof rides the `&&` chain alone and the pipe
    # a proved command begins; a `;`, a newline, a `||` and a lone `&` end
    # it, and nothing behind them is proved again. A move whose own joiner
    # is the double bar, or whose leading words hold the word of negation
    # where the walk at a taken move finds it (below; it does not find it
    # behind a wrapper word, ORCH-2827, open), starts the chain unproved
    # (USER row 265, edges (E1) and (E2)). Each entry holds the folder
    # before its move and whether the chain from it still stands.
    moves_owed: list[list] = []
    for position, (joiner, group, subshell) in enumerate(groups):
        last = position == len(groups) - 1
        unproved: list[str] = []
        still_owed: list[list] = []
        for place, proved in moves_owed:
            if proved and joiner in ("&&", "|"):
                still_owed.append([place, True])
            else:
                unproved.append(place)
                still_owed.append([place, False])
        moves_owed = still_owed
        if subshell:
            # The segment carries the text the subshell stands for — its own
            # words and operators — so a rule judges what it holds and never
            # re-scans the whole command (S4B-rules-2). An empty subshell
            # stands for nothing: its text is "". A subshell whose text holds
            # a cd runs somewhere its own text does not resolve: its `where`
            # is "" rather than a wrong fact (S4B-rules-2).
            inner_text = " ".join(
                value.text if kind == "word" else value for kind, value in group
            )
            taken = _consume_bodies(group, pending)
            # A here-document a subshell's interior reads is shell text the
            # subshell runs: it rides the segment's text like the rest.
            held = " ".join(body for _name, body, _quoted in taken if body)
            if held:
                inner_text = f"{inner_text} {held}" if inner_text else held
            moves = any(
                kind == "word" and value.text in ("cd", "pushd", "popd")
                for kind, value in group
            )
            # What the subshell runs is read as commands of its own, threaded
            # from the directory before it (decision D2). The interior is
            # parsed from the text as typed between the delimiters, quotes
            # and escapes kept (ORCH-541): the rejoined words would flatten
            # quoted blanks back into splittable ones. Here-document bodies
            # ride the text as they always did. Where the as-typed text
            # cannot be had (an unterminated subshell), the interior is read
            # as today.
            if _base:
                # Today's reading: the interior from the rejoined words, as
                # the base read it — no as-typed slice, no declined spans
                # (fix-shell-interior-quoting-r3).
                as_typed = inner_text
                rejoined = True
            else:
                as_typed = typed.get(position, inner_text)
                if held:
                    as_typed = f"{as_typed} {held}" if as_typed else held
                rejoined = False
                if position in joined:
                    # The base's rejoined interior (inner_text carries the
                    # here-document bodies it consumed) — the as-typed slice
                    # would lose the commands of the word the base's reading
                    # took apart (fix-shell-interior-quoting-r2-C1-1).
                    as_typed = inner_text
                    rejoined = True
            segments.append(
                Segment(inner_text, joiner, (), "", (), (),
                        "" if moves else where_now, True,
                        _inner_command(as_typed, where_now, _depth, _base,
                                       _joined or rejoined))
            )
            if unproved:
                # A subshell behind a move the joiners do not prove is read
                # once more at each folder the move may have left (USER row
                # 265, term (34)): it hands its twin's text, joiner and
                # fields, its place the folder before the move — the twin's
                # empty place where the subshell holds a move of its own —
                # and its interior is read again at that folder from the
                # same as-typed text and the same here-document bodies. The
                # reading only adds.
                for place in unproved:
                    segments.append(
                        Segment(inner_text, joiner, (), "", (), (),
                                "" if moves else place, True,
                                _inner_command(as_typed, place, _depth, _base,
                                               _joined or rejoined))
                    )
            segments[len(segments) - len(unproved) - 1:] = [
                replace(one, interior_as_typed=(
                    (f"{typed.get(position, inner_text)} {held}"
                     if typed.get(position, inner_text) else held) if held
                    else typed.get(position, inner_text)))
                for one in segments[len(segments) - len(unproved) - 1:]
            ]
            fed = inner_text
            continue
        # A `{` group right behind an empty `()` is a function's body: its
        # first command runs at the call site, not where the definition stands
        # (the round's word on the function body, ORCH-946).
        function_body = bool(position >= 1 and groups[position - 1][2]
                             and not groups[position - 1][1])
        # Behind a move in the same list the list's place is no longer the
        # place the parse began at (ORCH-1097): the group's first command
        # keeps the unplaced reading. A move the list never applied — a cd
        # the `&` sent to the background — leaves the place standing.
        # The segment's own substitutions, assignment values and redirect
        # targets are typed text — the pairs and blanks stand in them — so
        # the flag stops here and they read with it off
        # (co-final-product-279-C1-2): only a subshell's own commands, the
        # ::_inner_command branch above, ride the rejoined reading.
        # A here-document body the primary reading consumes must be there
        # for the second readings again, and the pending list must come back
        # to the primary's state for the groups behind: saved and laid back
        # around the builds (ORCH-1096, the second readings below).
        documents = any(kind == "op" and value in ("<<", "<<-")
                        for kind, value in group)
        saved = list(pending) if documents and unproved else None
        segment, hop, held = _build_segment(joiner, group, where_now, pending, fed,
                                            _depth, _base, function_body,
                                            where_now != where_start,
                                            False)
        after = list(pending) if saved is not None else None
        # D10: a `cd` — and the directory-stack builtins with it — that is an
        # element of a pipeline moves no later segment when another element
        # follows it, and leaves the directory unknown when it is the last
        # (measured M5; the finding WR-rules-order-18).
        if hop is not None and segment.program in ("cd", "pushd", "popd") and not last:
            following = groups[position + 1][0]
            if following == "|":
                hop = None  # another pipeline element follows the cd
            elif joiner == "|" and position not in kept_pipe:
                hop = ""  # the pipeline's last element: the directory is unknown
            elif following == "&" and position + 1 not in joined_amps:
                # A cd that a real `&` backgrounds runs in a subshell of its
                # own and moves no later segment (ORCH-1095): the list's
                # place stands. The grouping loop records the joined `&` —
                # the pairs alone between it and a `&` or `>` behind it, a
                # redirect op or `&` before it with no word of text between,
                # and, in an interior read from rejoined words only, a
                # `>`-family op after it with no word of text between (there
                # the pairs are gone from the text and `& >` cannot be told
                # apart from `&>`; with a blank between, dash and bash run
                # the move in a child) — because dash and bash read `&&`,
                # `&>`, `>&`, `2>&1` or `<&-` there, run the move in the
                # shell itself, and the hop is taken as any move's
                # (ORCH-1313).
                hop = None
        # A configuration key's value is typed text too: the flag stops
        # here, as it stops at ::_build_segment (co-final-product-279-C1-2).
        segments.append(_with_config_values(segment, _depth, _base, False))
        # The second readings, one per move this group's joiners do not
        # prove (ORCH-1096): each is built by the same ::_build_segment the
        # primary came from, at the folder before its move, and rides right
        # behind its twin. A subshell behind an unproved move takes its own
        # second readings in the branch above, its interior read again at
        # the folder before the move. A move whose own joiner is the double
        # bar, or whose leading words hold the word of negation where the
        # walk at a taken move finds it (below), proves nothing, nor does the
        # chain behind it: what follows such a move is read once more here
        # also where a double ampersand joins it (USER row 265, edges (E1)
        # and (E2); the clause stands where a taken move is recorded, below).
        # The hop ::_build_segment hands back for a second reading's own move
        # is dropped, kept nowhere: it adds no folder to those later commands
        # are read at. Those stay the list's place, which follows the primary
        # reading's moves, and the folders before the moves the joiners do not
        # prove. So what follows a second move behind an unproved move is read
        # at the second move's folder as reached from the folder before the
        # first move only where that folder is one of those: a second move that
        # names its folder whole comes to the same place from either start, and
        # a relative name can lead back to one of them. Where it is none of
        # them, which a second move by a relative name can make it, that
        # reading is missing, though a shell stands there when the first move
        # fails and the second runs. Named open as ORCH-2828, a major (USER row
        # 265, term (35)), not built in this unit.
        if unproved and group:
            for place in unproved:
                if saved is not None:
                    pending[:] = saved
                second, _its_move, _its_held = _build_segment(
                    joiner, group, place, pending, fed, _depth, _base,
                    function_body, place != where_start, False)
                segments.append(_with_config_values(second, _depth, _base,
                                                    False))
            if saved is not None:
                pending[:] = after
        if hop is not None:
            # The move is taken: the commands behind it that the joiners do
            # not prove owe a reading at the folder it came from. A move
            # whose own joiner is the double bar, or whose leading words
            # hold the word of negation where the walk below finds it,
            # proves nothing (USER row 265, edges (E1) and (E2)): what
            # follows it is read once more at the folder before the move
            # also where a double ampersand joins it.
            proved = joiner != "||"
            # The walk over the move's leading words passes over every
            # operator (a redirect together with the word right behind it,
            # its target, and an operator that is no redirect) and, while no
            # other word has come, every leading assignment and every other
            # reserved word of ::_RESERVED_WORDS; the word of negation, one of
            # them, met there marks the move as proving nothing and ends the
            # walk. The first other word ends the walk's reading of the
            # leading words: it clears at_program, and the loop runs on to the
            # group's end with no later word able to mark the move.
            # ::_build_segment, where it can read a wrapper's options, passes
            # over a wrapper word of the reader's table (::_WRAPPER_PROGRAMS)
            # and those options and stays at the program's place; the walk
            # does not pass over a wrapper word (one is a first other word),
            # so a word of negation behind one marks nothing: a negated move
            # that stands behind the shell's timing word is recorded as proved
            # where its own joiner is no double bar: named open as ORCH-2827,
            # a major (USER row 265, term (35)), not built in this unit.
            # Three of the walk's skips mirror that builder and no test holds
            # them (co-final-product-541-r2-C1-1, a minor): a
            # redirect's target, a leading assignment and an operator that is
            # no redirect, each passed over before a word of negation. No
            # shell runs such a spelling as a negated move, and no kept,
            # landed or orchestrating-session text holds one; a text a shell
            # runs that reaches one comes back to the director (USER row 265,
            # term (40)).
            if proved:
                at_program = True
                walk = 0
                while walk < len(group):
                    kind, value = group[walk]
                    if kind == "op":
                        if _is_redirect(value):
                            if walk + 1 < len(group) \
                                    and group[walk + 1][0] == "word":
                                walk += 2
                            else:
                                walk += 1
                            continue
                        walk += 1
                        continue
                    if at_program and _ASSIGNMENT_RE.match(value.text):
                        walk += 1
                        continue
                    if at_program and value.text in _RESERVED_WORDS:
                        if value.text == "!":
                            proved = False
                            break
                        walk += 1
                        continue
                    at_program = False
                    walk += 1
            moves_owed.append([where_now, proved])
            where_now = hop
        fed = " ".join(segment.args)
        if held:
            fed = f"{fed} {held}".strip()
    opaque = any(segment.opaque for segment in segments)
    return Command(text=text, segments=tuple(segments), opaque=opaque)


def _inner_command(text: str, where: str, depth: int,
                   _base: bool = False,
                   _joined: bool = False) -> tuple[Segment, ...] | None:
    """The segments ``text`` runs, read as commands of their own at ``where``,
    or ``None`` when the depth is spent or something inside was not read
    (decision D2). An inner segment opaque with no ``inner`` of its own — its
    only opacity a here-document read by a program that is no shell
    excepted — leaves the whole unread. ``_joined`` rides beside ``text``
    when it is an interior read from rejoined words, the
    backslash-and-line-feed pairs gone from it
    (co-final-product-108-r4-C2-1)."""
    if depth + 1 > INNER_DEPTH:
        return None
    command = parse(text, where, depth + 1, _base, _joined)
    for sub in command.segments:
        # ORCH-978, the gift round 108 gave a shell's command string, made
        # for the subshell's interior: an opaque leaf that is only a plain
        # brace group's first command (its `compound` mark: no function
        # body, no for header, nothing opaque of its own, the place the
        # group stands at), with every move of the interior placeable, does
        # not leave the interior unread whole. The leaf's own interior
        # stays unread (decision D2).
        if sub.opaque and sub.inner is None and not _data_heredoc_only(sub) \
                and not (sub.compound and _moves_are_literal(command.segments)) \
                and depth + 1 < INNER_DEPTH:
            return None
    return command.segments


def _moves_are_literal(segments) -> bool:
    """Whether every move of ``segments``, at every depth, has a target the
    reader can place: only then is an interior whose unread part is a brace
    group's first command given to the segment that runs it. A cd whose
    operand is absent, is ``-`` or holds an expansion, a tilde or a glob,
    and every pushd and popd, keep the whole interior unread — a move inside
    a subshell's interior or a substitution's span of the interior counts
    like one at the top level (ORCH-946, part (b)). A cd's operand is read
    as `_cd_target` reads it: the options (``-L``, ``-P``, ``-e``, ``-@``)
    are skipped, ``--`` ends them, and no word left is an absent target."""
    for seg in segments:
        if seg.program in ("pushd", "popd"):
            return False
        if seg.program == "cd":
            # the operand, read as `_cd_target` reads it — the first word
            # past the options, `--` ending them
            end_of_options = False
            operand = ""
            for word in seg.args:
                if not end_of_options and word == "--":
                    end_of_options = True
                    continue
                if not end_of_options and word.startswith("-") and len(word) > 1:
                    continue  # an option; the operand comes later
                operand = word
                break
            if not operand or operand == "-" \
                    or any(mark in operand for mark in "$`~*?["):
                return False
        if seg.inner and not _moves_are_literal(seg.inner):
            return False
    return True


def _with_config_values(segment: "Segment", depth: int,
                        _base: bool = False,
                        _joined: bool = False) -> "Segment":
    """The segment with each command-running configuration key's value
    parsed into its ``inner`` (the finding WR-rules-bash-5): the value is
    what git runs on the call's behalf, so every rule's walk judges it, the
    destructive and secrets rules among them. A segment whose own interior
    was not read keeps ``inner`` ``None`` — there the unread-span signal
    must not be lost, and the values ride the readers that parse them
    (``gitcmd.config_value_commands``, the family module's and
    merge-guard's). Never raises."""
    try:
        if os.path.basename(segment.program or "") != "git":
            return segment
        if depth + 1 > INNER_DEPTH:
            return segment
        if segment.inner is None and (segment.opaque
                                      or _spans_present(segment)):
            return segment
        values, _unreadable = _config_value_commands(segment)
        if not values:
            return segment
        extras: list[Segment] = []
        for text in values:
            command = parse(text, segment.where, depth + 1, _base, _joined)
            extras.extend(command.segments)
        if not extras:
            return segment
        if segment.inner is None:
            return replace(segment, inner=tuple(extras))
        return replace(segment, inner=(*segment.inner, *extras))
    except Exception:
        return segment


def _spans_present(segment: "Segment") -> bool:
    """Whether any word of the segment holds a ``$(...)`` or backtick span —
    an ``inner`` of ``None`` may then mean ``unread``, and is kept."""
    words = [segment.program, *(word for word in segment.args)]
    if any(spans(word) for word in words if word):
        return True
    for _name, value in segment.assignments:
        if spans(value):
            return True
    for redirect in segment.redirects:
        if spans(redirect.target):
            return True
    return False


def _config_value_commands(segment: "Segment") -> tuple[tuple[str, ...], bool]:
    """The command values of a git segment, read through
    :mod:`vsdd.hooks.gitcmd` (the one home) on first use — a lazy import, for
    the module reads this one at its own import."""
    from . import gitcmd

    return gitcmd.config_value_commands(segment)


def _data_heredoc_only(seg: Segment) -> bool:
    """Whether the segment's only opacity is a here-document whose reader is
    no shell: the body is data, and an unread interior is no blind spot
    (decision D2)."""
    if not any(red.op.lstrip("0123456789").startswith("<<") for red in seg.redirects):
        return False
    reader = os.path.basename(seg.program) if seg.program else ""
    return reader not in HEREDOC_SHELL_READERS


#: The public name the rules read the predicate by (the finding
#: WR-rules-order-3's value walk).
data_heredoc_only = _data_heredoc_only


def _consume_bodies(group: list[object],
                    pending: list[tuple[str, str, bool]]) -> list[tuple[str, str, bool]]:
    """Take the here-document bodies this segment's ``<<`` openers read, in
    order, so the later segments keep their own."""
    taken: list[tuple[str, str, bool]] = []
    for index, (kind, value) in enumerate(group):
        if kind == "op" and value in ("<<", "<<-"):
            following = group[index + 1] if index + 1 < len(group) else None
            delimiter = (
                following[1].text if following and following[0] == "word" else ""
            )
            taken.append(_take_body(pending, delimiter))
    return taken


def _take_body(pending: list[tuple[str, str, bool]],
               delimiter: str) -> tuple[str, str, bool]:
    """The recorded body whose opener read ``delimiter`` — the first still
    pending whose name matches, else the first at all."""
    for position, (name, body, quoted) in enumerate(pending):
        if name == delimiter:
            return pending.pop(position)
    return pending.pop(0) if pending else ("", "", False)


#: The POSIX reserved words a leading word may carry before the program; and
#: the negation operator, which reads as a word.
_RESERVED_WORDS = frozenset(
    {"if", "then", "elif", "else", "fi", "while", "until", "for", "do", "done",
     "case", "esac", "!", "{"}
)


def _build_segment(joiner: str, tokens: list[object], where: str,
                   pending: list[tuple[str, str]], fed: str = "",
                   depth: int = 0, _base: bool = False,
                   function_body: bool = False,
                   group_after_move: bool = False,
                   _joined: bool = False,
                   ) -> tuple[Segment, str | None, str]:
    """Assignments, program, arguments and redirects of one simple command.
    Leading reserved words (``then``, ``!``) are stripped, so a compound
    command's parts are judged by their real program; a ``for`` or ``case``
    header is not a command at all and is marked opaque; a substitution in any
    word — the program, an assignment value, a redirect target — makes the
    segment opaque. Here-document opacity is the segment's own: the segment
    holding the ``<<`` reads its body from ``pending``, and a shell reader
    carries the body in its text (step4-rules-fix-3-C1-2). A shell that reads
    what the pipe before it fed — no ``-c``, no script operand — is opaque
    and carries the fed text as its own
    (step4-rules-fix-3-C2-2). A brace group whose first command it builds
    runs where it stands, unless it is a function body's — the body runs at
    its call site — or ``group_after_move`` holds: a move came earlier in
    the same list, and the first command keeps the unplaced reading
    (ORCH-1097). Returns the segment, the ``where`` a ``cd`` in
    it imposes on the later segments (``None``: the segment moves nothing),
    and the here-document body it consumed."""
    text_parts: list[str] = []
    assignments: list[tuple[str, str]] = []
    program = ""
    args: list[str] = []
    arg_words: list[_Word] = []
    redirects: list[Redirect] = []
    bodies: list[tuple[str, str, bool]] = []
    opaque = False
    at_program = True
    header = False  # a for/case header: not a command, judged by no program
    case_header = False  # a case's header segment: holds no commands at all
    body_group = False  # a { ... } group or function body: runs where it is called

    index = 0
    count = len(tokens)
    wrapper_unread = False
    chdir_unread = False
    while index < count:
        kind, value = tokens[index]
        if kind == "op" and _is_redirect(value):
            target = ""
            delimiter = ""
            if index + 1 < count and tokens[index + 1][0] == "word":
                target_word: _Word = tokens[index + 1][1]  # type: ignore[index]
                if target_word.subst:
                    opaque = True  # the redirection runs a substitution
                target = target_word.text
                delimiter = target_word.text if value in ("<<", "<<-") else ""
                index += 2
            else:
                index += 1
            if value in ("<<", "<<-"):
                # The body is unseen; the parser stays out. The segment takes
                # the body its opener read, for its text and its rules.
                opaque = True
                bodies.append(_take_body(pending, delimiter))
            redirects.append(Redirect(value, target))
            continue
        if kind == "op":
            opaque = True  # parentheses inside the segment: not entered
            index += 1
            continue
        word = value  # type: ignore[misc]
        text_parts.append(word.text)  # type: ignore[attr-defined]
        if word.subst:
            opaque = True  # a substitution in any word is not entered
        if at_program and _ASSIGNMENT_RE.match(word.text):  # type: ignore[attr-defined]
            name, _, assigned = word.text.partition("=")  # type: ignore[attr-defined]
            assignments.append((name, assigned))
            index += 1
            continue
        if at_program and word.text in _RESERVED_WORDS:
            if word.text in ("for", "case"):
                header = True  # the header of a compound command, no command
            if word.text == "case":
                case_header = True
            if word.text == "{":
                # A group or function body: its commands run wherever the
                # group is called, a place the definition's directory does
                # not give (step4-rules-fix-3-C1-5).
                body_group = True
            index += 1  # stripped: the program is the first non-reserved word
            continue
        if at_program:
            wrapper = _wrapper_name(word.text)  # type: ignore[attr-defined]
            if wrapper is None and word.text.startswith("(("):
                # An arithmetic command, not a subshell of parens: its extent
                # is its own, and what its shifts fold is no command of the
                # segment's (decision D5.2 b, ORCH-10).
                opaque = True
            if wrapper is not None:
                skip, hidden, pieces, chdir = _wrapper_options(wrapper, tokens, index + 1)
                text_parts.extend(pieces)
                wrapper_unread = skip is None
                if skip is None or hidden:
                    # A wrapper option that cannot be parsed, or one the
                    # parser does not enter (env's split string): the wrapped
                    # program is not guessed, and the segment counts opaque
                    # so a rule fails closed (S4R-rules-7).
                    opaque = True
                if skip is not None:
                    if chdir is not None:
                        # The wrapper moved the wrapped program's directory:
                        # --chdir resolves like a cd, --chroot like a leap
                        # into another tree (S4R-rules-C2-2).
                        where = _chdir_target(chdir, where) if chdir[0] else ""
                        # ONE MARK, KEPT WITHIN ITS SEGMENT (ORCH-2759): a
                        # directory option of the reader's own table applied
                        # at a word the reader cannot read -- a word the
                        # lexer flags ($, a backtick, a glob, a brace), a
                        # tilde spelling, a quoted name that holds one of
                        # them (the quotes are read off above), or a name the
                        # command itself gave a value -- sets the mark, and
                        # the segment keeps a mark it already carries: the
                        # place still hangs on the earlier unread word once
                        # ::_resolve joins a later literal relative
                        # directory, so the mark is taken away only where the
                        # option is a directory option of the table and its
                        # word is literal and begins with a slash, the one
                        # word that sets the place whole. Any other word of
                        # the pair -- a chroot option's among them, which is
                        # no directory option of the table -- neither sets
                        # the mark nor takes it away, and the write walls
                        # raise their record of an unread move over the
                        # wrapped program's own writes and its commands.
                        chdir_unread = (
                            (chdir_unread
                             or (chdir[0] in _WRAPPER_CHDIR_OPTIONS.get(wrapper, ())
                                 and (any(mark in chdir[1] for mark in "$`*?[{")
                                      or chdir[1].startswith("~"))))
                            and not (chdir[0] in _WRAPPER_CHDIR_OPTIONS.get(wrapper, ())
                                     and chdir[1].startswith("/")
                                     and not any(mark in chdir[1] for mark in "$`*?[{")
                                     and not chdir[1].startswith("~")))
                    index = skip
                    continue
            program = word.text  # type: ignore[attr-defined]
            at_program = False
            index += 1
            continue
        args.append(word.text)  # type: ignore[attr-defined]
        arg_words.append(word)
        index += 1

    if program in ("git", "vsdd"):
        hop = _minus_c(_global_args(arg_words), where)
        if hop is not None:
            where = hop
    # The segment's own opacity, before the compound-command folds below: a
    # brace group's first command that is opaque of its own (a substitution,
    # a for header, a shell's command string, an unparsed wrapper) keeps the
    # interior of the string that holds it unread (ORCH-946, part (a)).
    plain_opaque = opaque or _own_opacity(program, args)
    opaque = opaque or header or _own_opacity(program, args)
    held = " ".join(body for _name, body, _quoted in bodies if body)
    unquoted = " ".join(body for _name, body, quoted in bodies
                        if body and not quoted)
    reader = os.path.basename(program) in HEREDOC_SHELL_READERS
    # The command string's own mark, where the operand of a c-carrying
    # option of a shell is known: the mark travels to the segment for the
    # rule's arm, and no reading of a word moves.
    marked_string = False
    if reader and args:
        string = shell_command_string(args)
        if string is not None:
            marked_string = arg_words[args.index(string)].ansi_c
    if not opaque and joiner == "|" and reader and _reads_stdin(args):
        # A shell that reads the pipe before it, with no -c and no script
        # operand, runs the text fed to it: opaque, its text carrying that
        # text (step4-rules-fix-3-C2-2).
        opaque = True
        plain_opaque = True
        if fed:
            text_parts.append(fed)
    if opaque and held and reader:
        # The here-document feeds a shell interpreter: its body is the
        # commands the segment runs, so the text carries it
        # (step4-rules-fix-3-C1-2).
        text_parts.append(held)
    # A cd moves the later segments. A bare cd goes home, and a cd whose
    # target is an expansion, a tilde or `-` moves somewhere unknowable: both
    # leave "" rather than a wrong fact. The directory-stack builtins move
    # where their stack decides: also "".
    move: str | None = None
    if program == "cd":
        move = _cd_target(arg_words, where)
    elif program in ("pushd", "popd"):
        move = ""
    if body_group:
        opaque = True
        if function_body or group_after_move:
            where = ""  # the body runs at its call site, not here
        # A plain group runs where it stands: its first command keeps the
        # group's own place, so a writer resolves a relative target of it
        # (ORCH-971, part (c)). Behind a move in the same list — a cd,
        # pushd or popd the list has already run — the first command keeps
        # the unplaced reading instead: where the move left is no guarantee
        # (ORCH-1097).
    return (
        Segment(
            text=" ".join(text_parts),
            joiner=joiner,
            assignments=tuple(assignments),
            program=program,
            args=tuple(args),
            redirects=tuple(redirects),
            where=where,
            opaque=opaque,
            inner=_own_inner(program, args, assignments, redirects, held,
                             where, depth, joiner, header, body_group,
                             wrapper_unread, unquoted, _base, _joined,
                             function_body=function_body,
                             group_after_move=group_after_move,
                             case_header=case_header),
            # A brace group's first command alone (never a function body's,
            # never a for header's, never one opaque of its own) marks the
            # interior that holds it readable (ORCH-946, part (a)).
            compound=bool(body_group and not function_body
                          and not group_after_move and not header
                          and not plain_opaque and not (held and reader)),
            ansi_c=marked_string,
            chdir_unread=chdir_unread,
        ),
        move,
        held,
    )


def _own_inner(program, args, assignments, redirects, held, where, depth,
               joiner, header, body_group, wrapper_unread, unquoted_held="",
               _base: bool = False, _joined: bool = False,
               function_body=False, group_after_move=False,
               case_header=False):
    """What the segment runs inside itself (decision D2), or ``None``: the
    ``$(...)`` and backtick spans of its words, assignment values and
    redirect targets, and a shell interpreter's command string or
    here-document body, each parsed at the segment's own ``where``. An
    unquoted here-document body's substitutions run whoever reads the body
    — ``git commit -F - <<EOF`` among them — and are read as the segment's
    own (the finding WR-rules-bash-5). A ``for`` or ``case`` header is no
    command, but the substitutions in its words run as commands of the
    segment's own and are read (WR-rules-order-7). In the reader's own
    reading a ``case`` header with no substitution in its words holds no
    commands at all: its inner is the empty reading, not ``None`` — the
    header hides nothing behind it (ORCH-772); under the base keyword the
    inner is ``None`` as the base read it (co-final-product-535-r2-C1-2).
    The opacities the parse
    does not enter — ``eval``, ``xargs``, a function body, ``<(…)``, a
    pipe-fed shell, an unparsed wrapper option, the depth spent — leave it
    unread."""
    if depth + 1 > INNER_DEPTH or wrapper_unread:
        return None
    if body_group:
        # ORCH-978 (W6): a shell's command string that is itself a plain
        # brace group's first command is given its interior, the group's
        # own place standing: no function body, no header, and no move
        # before the group in the same list (`group_after_move` —
        # _build_segment then keeps the first command's string unread, the
        # unplaced reading of ORCH-1097), the string's parse held to the
        # same gift the walk below applies to every span. Every other
        # group first command reads no interior of its own (decision D2).
        if function_body or header or group_after_move \
                or os.path.basename(program) not in HEREDOC_SHELL_READERS \
                or shell_command_string(args) is None:
            return None
    if program in _OPAQUE_PROGRAMS or "<(" in program:
        return None
    reader = os.path.basename(program) in HEREDOC_SHELL_READERS
    if joiner == "|" and reader and _reads_stdin(args):
        return None  # a pipe-fed shell runs the text fed to it
    texts: list[str] = []
    # the reader's own reading extracts the spans of the words with the
    # case-aware scan; today's reading rides the base's
    # (co-final-product-535-r2-C1-2)
    scanned = _spans_case if not _base else spans
    if program:
        # a substitution in the program word itself — a case header's
        # ``case $(...) in`` among them — runs as a command of the
        # segment's own (the finding WR-rules-bash-17)
        texts.extend(span for span in scanned(program) if span.strip())
    for word in args:
        texts.extend(span for span in scanned(word) if span.strip())
    for _name, value in assignments:
        texts.extend(span for span in scanned(value) if span.strip())
    for redirect in redirects:
        texts.extend(span for span in scanned(redirect.target) if span.strip())
    string = shell_command_string(args) if reader else None
    if string:
        texts.append(string)
    elif reader and held:
        texts.append(held)
    elif unquoted_held:
        texts.extend(span for span in scanned(unquoted_held) if span.strip())
    if not texts:
        # the reader's own reading alone holds the empty reading; under the
        # base keyword the header's inner is None as the base read it
        # (co-final-product-535-r2-C1-2)
        return () if case_header and not _base else None
    collected: list[Segment] = []
    for at, text in enumerate(texts):
        command = parse(text, where, depth + 1, _base, _joined)
        for sub in command.segments:
            # ORCH-978: round 108's gift, widened from the shell's command
            # string (its `shell_at` text) to every span the segment runs,
            # a substitution's span above all. An opaque leaf that is only
            # a plain brace group's first command, every move of the
            # interior placeable, does not leave the span unread whole.
            if sub.opaque and sub.inner is None and not _data_heredoc_only(sub) \
                    and not (sub.compound
                             and _moves_are_literal(command.segments)) \
                    and depth + 1 < INNER_DEPTH:
                return None
        collected.extend(command.segments)
    if body_group and not _moves_are_literal(collected):
        # round 108's condition on the moves, read once more and not
        # changed: the interior is given only where every move of what the
        # branch collected can be placed; where one cannot, the group's
        # first command stays the unread leaf the base holds.
        return None
    return tuple(collected)


def _chdir_target(pair: tuple[str, str], where: str) -> str:
    """The directory a wrapper's ``--chdir <dir>`` names, resolved; ``""``
    when it is not guessable."""
    _flag, value = pair
    return _resolve(value, where)


def _wrapper_name(text: str) -> str | None:
    """The wrapper a leading word names — by its own basename, wherever it is
    mounted (``/usr/bin/env`` is env; S4R-rules-7) — or ``None``."""
    name = os.path.basename(text) if text else ""
    return name if name in _WRAPPER_PROGRAMS else None


def _wrapper_options(wrapper: str, tokens: list[object], index: int):
    """The passage past ``wrapper``'s own options, so the wrapped program
    follows (``env -i git commit`` is a git call; S4R-rules-7). Returns
    ``(skip, hidden, pieces, chdir)``: ``skip`` is the index of the first
    token past the wrapper's options and operands (``None`` when an option
    there cannot be parsed — the caller then marks the segment opaque instead
    of guessing the wrapped program); ``hidden`` says the parser does not
    enter what follows (``env -S``'s value is the command, and it is entered
    only as text; S4R-rules-7); ``pieces`` are the quote-removed texts
    consumed here, so the segment's text still says what was eaten; and
    ``chdir`` is the ``(flag, value)`` of the wrapper's directory option,
    when it named one (S4R-rules-C2-2)."""
    count = len(tokens)
    pieces: list[str] = []
    chdir: tuple[str, str] | None = None

    def hugged_value_flag(word: str) -> str | None:
        """The short value option of ``wrapper`` whose value a word hugs, or
        ``None``: the word begins with the option and is longer than it
        (``-uNAME`` for env, ``-n5`` for nice, ``-oL`` for stdbuf, ``-s9``
        for timeout, ``-c2`` for ionice, ``-uroot`` for sudo; the finding
        ORCH-97). A bundle whose opening letter is no value option is read
        letter by letter by the caller's cluster reading instead; a word
        that opens with no letter of the tables leaves the rest unread."""
        if not word.startswith("-") or word.startswith("--") or len(word) < 3:
            return None
        for flag in _WRAPPER_VALUE_FLAGS.get(wrapper, ()):
            if len(flag) == 2 and word.startswith(flag):
                return flag
        return None

    while index < count:
        kind, value = tokens[index]
        if kind != "word":
            if isinstance(value, str) and _is_redirect(value) and wrapper != "exec":
                # A redirect ends every wrapper's own options but exec's: the
                # passage past it is where the redirect stands, and the caller
                # reads it as any other redirect of the segment (the finding
                # WR-rules-bash-6: sh -c 'env > /tmp/e' is entered). `exec`
                # with redirects and no program repoints the child's own
                # descriptors, which the reader does not enter (the ruling of
                # widen-agents-reviewers-r6-C1-1, kept).
                return index, False, pieces, chdir
            return None, False, pieces, chdir  # a parenthesis amid the options
        word = value.text  # type: ignore[attr-defined]
        if word == "--":  # end of the wrapper's options
            index += 1
            break
        if not word.startswith("-") or len(word) == 1:
            break  # an assignment, a leading operand, or the program itself
        if word in ("-S", "--split-string"):
            # The split string IS the command env runs; the parser does not
            # enter its word splitting, and no program word follows it — the
            # scan ends here and the segment counts opaque, its text carrying
            # the split string verbatim (S4R-rules-7).
            if index + 1 < count and tokens[index + 1][0] == "word":
                pieces.extend([word, tokens[index + 1][1].text])  # type: ignore[attr-defined]
                return count, True, pieces, chdir
            return None, False, pieces, chdir  # the value is missing
        attached = _attached_split_string(word)
        if attached is not None:
            # env -S"cmd" spells option and value as one shell word; the
            # pieces restate them separately, so the text holds the command's
            # words (S4R-rules-7).
            pieces.extend(["-S", attached])
            return count, True, pieces, chdir
        if word in _WRAPPER_FLAGS.get(wrapper, ()):
            pieces.append(word)
            index += 1
            continue
        if any(word.startswith(prefix)
               for prefix in _WRAPPER_LONG_VALUE_PREFIXES.get(wrapper, ())):
            pieces.append(word)
            if word.startswith("--chdir="):
                chdir = ("--chdir", word[len("--chdir="):])
            elif word.startswith("--chroot="):
                chdir = ("--chroot", word[len("--chroot="):])
            index += 1
            continue
        bare = word.partition("=")[0]
        if "=" not in word and any(
                prefix.rstrip("=") == bare
                for prefix in _WRAPPER_LONG_VALUE_PREFIXES.get(wrapper, ())):
            # a long name takes its value from the next word, getopt's other
            # spelling of it (--user root beside --user=root; the finding
            # widen-rules-bash-r4-C1-2)
            if index + 1 < count and tokens[index + 1][0] == "word":
                taken = tokens[index + 1][1].text  # type: ignore[attr-defined]
                pieces.extend([word, taken])
                if bare in _WRAPPER_CHDIR_OPTIONS.get(wrapper, ()):
                    chdir = (bare, taken)
                elif wrapper in _WRAPPER_CHROOT_OPTIONS \
                        and bare in ("-R", "--chroot"):
                    chdir = ("", taken)  # no separate value rides with a chroot
                index += 2  # the option and its separate value
                continue
            return None, False, pieces, chdir  # the value is missing
        if word in _WRAPPER_VALUE_FLAGS.get(wrapper, ()):
            if index + 1 < count and tokens[index + 1][0] == "word":
                taken = tokens[index + 1][1].text  # type: ignore[attr-defined]
                pieces.extend([word, taken])
                if word in _WRAPPER_CHDIR_OPTIONS.get(wrapper, ()):
                    chdir = (word, taken)
                elif wrapper in _WRAPPER_CHROOT_OPTIONS and word in ("-R", "--chroot"):
                    chdir = ("", taken)  # no separate value rides with a chroot
                index += 2  # the option and its separate value
                continue
            return None, False, pieces, chdir  # the value is missing
        hugged = hugged_value_flag(word)
        if hugged is not None:
            # a short value option with its value attached: the ordinary
            # spelling of several wrappers and the only spelling of stdbuf's
            # (the finding ORCH-97: -uNAME, -n5, -oL, -s9, -c2, -C/dir)
            taken = word[len(hugged):]
            pieces.extend([hugged, taken])
            if hugged in _WRAPPER_CHDIR_OPTIONS.get(wrapper, ()):
                chdir = (hugged, taken)
            elif wrapper in _WRAPPER_CHROOT_OPTIONS and hugged in ("-R", "--chroot"):
                chdir = ("", taken)
            index += 1
            continue
        # getopt's cluster: a one-dash word is read letter by letter, a
        # valued letter taking the rest of the word, or else the next word,
        # and ending the cluster (the finding widen-rules-bash-r4-C1-2:
        # sudo -Eu root); nice's obsolete -N spelling of its adjustment is
        # its own (nice -10 rm -rf /)
        letters = word[1:]
        valued_short = None
        unread = False
        for position, letter in enumerate(letters):
            if "-" + letter in _WRAPPER_FLAGS.get(wrapper, ()):
                continue
            if "-" + letter in _WRAPPER_VALUE_FLAGS.get(wrapper, ()):
                valued_short = "-" + letter
                rest = letters[position + 1:]
                break
            unread = True
            break
        if unread and not (wrapper == "nice" and letters.isdigit()):
            return None, False, pieces, chdir  # a letter the tables lack
        if valued_short is None:
            pieces.append(word)
            index += 1
            continue
        if not rest:
            if index + 1 < count and tokens[index + 1][0] == "word":
                rest = tokens[index + 1][1].text  # type: ignore[attr-defined]
                pieces.extend([word, rest])
                index += 2  # the cluster and its separate value
            else:
                return None, False, pieces, chdir  # the value is missing
        else:
            pieces.append(word)
            index += 1
        if valued_short in _WRAPPER_CHDIR_OPTIONS.get(wrapper, ()):
            chdir = (valued_short, rest)
        elif wrapper in _WRAPPER_CHROOT_OPTIONS \
                and valued_short in ("-R", "--chroot"):
            chdir = ("", rest)
        continue
    for _ in range(_WRAPPER_LEADING_OPERANDS.get(wrapper, 0)):
        # timeout's duration precedes the program
        if index < count and tokens[index][0] == "word":
            pieces.append(tokens[index][1].text)  # type: ignore[attr-defined]
            index += 1
        else:
            return None, False, pieces, chdir
    return index, False, pieces, chdir


def _attached_split_string(word: str) -> str | None:
    """The value of an attached ``-S``/``--split-string=`` spelling, or
    ``None``: ``-S"git commit"`` holds it without a space."""
    if word.startswith("--split-string=") and len(word) > len("--split-string="):
        return word[len("--split-string="):]
    if word.startswith("-S") and len(word) > 2 and not word.startswith("--"):
        return word[2:]
    return None


def _is_redirect(op: str) -> bool:
    """Any redirect operator, fd-hug included: ``2>``, ``2>&``, ``&>``."""
    return op.lstrip("0123456789&") in ("<", ">", ">>", ">&", "<&", "<>", ">|", "<<", "<<-", "<<<")


def _own_opacity(program: str, args: tuple[str, ...] | list[str]) -> bool:
    """The constructs the parser does not enter (plan 3.6): ``eval``, and a
    shell interpreter running a command string — ``sh -c`` and every
    spelling of the family (``bash -c``, ``bash -lc``, ``sh -ec``, ...;
    step4-rules-fix-3-C2-2), whose segment carries the command string as its
    text. Globs, plain expansions and arithmetic (``$((...))``: it
    evaluates, it runs nothing — :class:`_Word`) are not opaque; they only
    make a ``where`` unknowable. A substitution is none of these: it rides
    each word's own ``subst`` flag (set in :func:`_read_word`, which knows
    the quoting, the ``${...}`` spans and the arithmetic spans), never a
    re-scan of the argument text — an arithmetic span sharing a word must
    not unsee a substitution in it (S3R-hook-runner-C2-1)."""
    if program in _OPAQUE_PROGRAMS:
        return True
    return (os.path.basename(program) in HEREDOC_SHELL_READERS
            and shell_command_string(args) is not None)


def shell_command_string(args: tuple[str, ...] | list[str]) -> str | None:
    """The command string of a shell call whose options carry ``c`` — the
    first operand, when an option before it is one of ``-c``, ``-ec``,
    ``-lc``, ``-xc`` (step4-rules-fix-3-C2-2); ``None`` when there is none:
    no c-carrying option. A ``--`` before the first operand ends the
    options; when a c-carrying option was given, the operand after it is
    still the command string, for sh, bash, dash and zsh all run it —
    without a c-carrying option the operand is a script's name
    (step4-rules-fix-4-C1-4)."""
    carries = False
    for word in args:
        if word == "--":
            if carries:
                continue
            return None
        if word.startswith("-") and len(word) > 1:
            if "c" in word[1:]:
                carries = True
            continue
        return word if carries else None
    return None


def _reads_stdin(args: tuple[str, ...] | list[str]) -> bool:
    """Whether the shell call reads its standard input: every word is an
    option — no ``-c``, and no script operand (step4-rules-fix-3-C2-2)."""
    return all(word.startswith("-") and len(word) > 1 for word in args)


#: Git's global options that take a separate value, for finding the
#: subcommand: they consume the word after them. The one table of its kind
#: (S4R-rules-C2-1): the rules import it, so no second list drifts.
#: ``--exec-path`` takes no separate value; an unlisted global is read as a
#: bare option, and git itself refuses what it does not know.
GIT_GLOBAL_VALUE_OPTIONS = ("-C", "-c", "--git-dir", "--work-tree", "--namespace",
                            "--super-prefix", "--config-env", "--attr-source")

#: The options of a git call whose value is free text — a message or a file
#: the user supplies. A dollar sign or a backtick inside such a value is the
#: value's own text, never a command the rule must chase (S4R-rules-C1-1);
#: the rules that read a git call import this, so no second list drifts.
GIT_FREE_TEXT_OPTIONS = ("-m", "--message", "-F", "--file", "--trailer")


def free_text_value_words(args) -> set[int]:
    """The indexes of ``args`` whose word is a free-text option's value:
    separate (``-m x``), attached (``-mx``, ``--message=x``), or the word
    after a short bundle whose first ``m`` or ``F`` letter takes it
    (``-am x``, ``-qam x``, ``-sm x``, ``-vF x``;
    S4R-rules-C1-1)."""
    values: set[int] = set()
    free_next = False
    for index, word in enumerate(args):
        if free_next:
            free_next = False
            values.add(index)
            continue
        if word in GIT_FREE_TEXT_OPTIONS:
            free_next = True
            continue
        position = _free_text_bundle(word)
        if position is None:
            continue
        if position < len(word):
            values.add(index)  # the value rides the word: -mx, -qamx
        else:
            free_next = True  # the value is the next word: -am, -sm, -qam
    return values


def _free_text_bundle(word: str) -> int | None:
    """Where the free-text value of ``word`` starts: inside the word
    (``-mx``, ``--message=x``), just past it (``-am``, ``-sm``, ``-vF``),
    or ``None`` when the word carries no free-text option. The first ``m``
    or ``F`` letter of a short bundle takes the rest of the word as its
    value, or else the next word; a separator ends the bundled letters."""
    if word.startswith("--message="):
        return len("--message=")
    if word.startswith("--file="):
        return len("--file=")
    if not word.startswith("-") or word.startswith("--"):
        return None
    for position in range(1, len(word)):
        letter = word[position]
        if letter in ("m", "F"):
            return position + 1
        if not letter.isalpha():
            return None
    return None


def _global_args(words: list[_Word]) -> list[_Word]:
    """The words before the subcommand: ``git``/``vsdd -C`` is a global
    option, so a ``-C`` after the verb belongs to that verb (``git switch -C
    develop``, S4R-rules-7) and moves no directory."""
    index = 0
    while index < len(words):
        word = words[index].text
        if word in GIT_GLOBAL_VALUE_OPTIONS:
            index += 2  # the option and its separate value
            continue
        if word.startswith("-") and len(word) > 1:
            index += 1
            continue
        break  # the subcommand itself
    return words[:index]


def _minus_c(words: list[_Word], current: str) -> str | None:
    """``git -C <dir>`` / ``vsdd -C <dir>``, including the fused ``-C<dir>``.
    Every ``-C`` is threaded in order — each resolved against the one before
    it, ``git -C . -C ../.. commit`` climbing as git climbs — and the last
    one stands; ``None`` when no ``-C`` is there, ``""`` when one does not
    resolve (step4-rules-fix-3-C1-5)."""
    at = current
    seen = False
    position = 0
    while position < len(words):
        word = words[position]
        if word.text == "-C" and position + 1 < len(words):
            resolved = _resolve(words[position + 1], at)
            position += 2
        elif word.text.startswith("-C") and len(word.text) > 2:
            resolved = _resolve(_Word(word.text[2:], word.expanded), at)
            position += 1
        else:
            position += 1
            continue
        seen = True
        if not resolved:
            return ""
        at = resolved
    return at if seen else None


def _cd_target(words: list[_Word], where: str) -> str:
    """The directory a ``cd`` imposes on the later segments: its first operand
    resolved against ``where``. Options (``-L``, ``-P``, ``-e``, ``-@``) are
    skipped, and ``--`` ends them; a bare ``cd`` or an option-only ``cd`` goes
    home, which is `""` here, as is any unknowable target. An absolute operand
    that does not exist at parse time names no place the parse can promise
    (step4-rules-fix-3-C1-5). A relative target resolves against ``where``,
    which keeps a git call behind it at the place the parse can see; the
    CDPATH spellings are package H5's."""
    end_of_options = False
    for word in words:
        if not end_of_options and word.text == "--":
            end_of_options = True
            continue
        if not end_of_options and word.text.startswith("-") and len(word.text) > 1:
            continue  # an option; the operand comes later
        resolved = _resolve(word, where)
        if (resolved and word.text.startswith("/")
                and not os.path.isdir(resolved)):
            # An absolute name that is not a directory now is not a place the
            # parse can promise — a worktree a former segment is about to
            # create included (step4-rules-fix-3-C1-5). A relative name with
            # no CDPATH can only land where it resolves or nowhere.
            return ""
        return resolved
    return ""  # no operand: the shell goes home


def _resolve(target: "_Word | str", current: str) -> str:
    """Absolute ``target`` resolved against ``current``; ``""`` unknowable. An
    expanded word, a tilde or ``-`` names no guessable directory."""
    if isinstance(target, _Word):
        text, expanded = target.text, target.expanded
    else:
        text, expanded = target, False
    if not text or expanded or text.startswith("~") or text == "-":
        return ""
    if not text.startswith("/"):
        if not current:
            return ""
        text = os.path.join(current, text)
    return os.path.normpath(text)
