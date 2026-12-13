"""The merge-guard rule (rules/merge-guard.md; plan rules.md 3.3).

Delivery-order gate H5: no agent merges into, pushes to, commits on or moves
the integration or release branch except through the tool. The rule reads a
tool call's text and decides in two steps, never by enumerating spellings
(S4R-rules-C1-1, S4R-rules-C1-2, S4R-rules-C2-1, S4R-rules-C2-2):

1. A segment is *git-bearing* when one of its words — after quote removal —
   is ``git`` or ends in ``/git`` (for an opaque segment, when its text,
   which carries what the segment stands for, holds ``git`` as a word).
   Anything not git-bearing is not judged.
2. A git-bearing segment is *plain* when its program is git itself, reached
   directly or through a wrapper whose option grammar the parser knows; every
   global option before the verb is in the one table of git's separate-value
   globals kept in :mod:`~vsdd.hooks.shell`; the verb is a literal word of
   git's own command list; every option of a governed verb is one the verb's
   option table knows, spelled out in full; and no word of the command holds
   a dollar sign or a backtick, except inside the value of a free-text option
   (``-m``/``--message``, ``-F``/``--file``). A plain segment is judged at
   the place git would act: the git directory when ``--git-dir`` or GIT_DIR
   names one — the last one, threaded through every ``-C`` in order — else
   the segment's own directory, which the ``-C`` options and a wrapper's
   ``--chdir`` set. A substitution inside a free-text value runs as its own
   command and is judged the same way.
3. A git-bearing segment that is not plain is not read further: it blocks
   ``opaque_git``, unless its position alone — a known directory inside a
   factory project whose checked-out branch is not guarded, and a text that
   cannot reach one — shows it harmless.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

from ..hooks import gitcmd
from ..hooks import shell
from ..hooks.shell import (
    HEREDOC_SHELL_READERS, free_text_value_words, shell_command_string,
)
from .bash_destructive import _STDIN_DEVICES as _STDIN_SOURCE_NAMES
from .gate_guard import _SHELL_VALUE_OPTIONS as _STDIN_VALUE_OPTIONS

__all__: list[str] = []

#: The tool's governed commands, named by every fix line (H6 moves it when it
#: lands: decision D8).
GOVERNED = ("story deliver", "release")

#: A branch named ``hotfix/<anything>`` is guarded like the integration and
#: release branches in every project (decision D4): one predicate for every
#: name test below. One home in :mod:`vsdd.hooks.gitcmd`
#: (WR-rules-order-13); the name stays the rule's shared one (plan 3).
HOTFIX_PREFIX = gitcmd.HOTFIX_PREFIX

_INTEGRATORS = gitcmd.INTEGRATORS
_RESET_MODES = ("--soft", "--mixed", "--hard", "--merge", "--keep")
_BRANCH_MUTATORS = ("-f", "-m", "-M", "-c", "-C", "-d", "-D",
                    "--force", "--move", "--copy", "--delete")
_BRANCH_RENAMERS = ("-m", "-M", "-c", "-C", "--move", "--copy")
_VERBS = _INTEGRATORS + ("commit", "reset", "push", "update-ref", "symbolic-ref",
                         "branch", "switch", "checkout", "fetch", "pull",
                         "send-pack", "filter-branch")

#: The verbs that reach another branch from wherever they run, so an opaque
#: git-bearing segment that names one is never harmless (S4R-rules-C2-2).
_FAR_VERBS = gitcmd.FAR_VERBS

#: fast-import takes its ref writes from the standard input, where the parse
#: cannot follow: the verb is never plain (step4-rules-fix-3-C1-4).
_UNREADABLE_VERBS = gitcmd.UNREADABLE_VERBS

#: The control options of a rebase under way: a call carrying one is judged
#: on the branch the rebase state names, not on the checked-out branch (the
#: finding WR-rules-order-C2-2).
_REBASE_CONTROL_OPTIONS = ("--continue", "--abort", "--skip", "--quit",
                           "--edit-todo", "--show-current-patch")

#: git's option tables: one home, in :mod:`vsdd.hooks.gitcmd` (decision D1).
_GIT_COMMANDS = gitcmd.GIT_COMMANDS
_VERB_OPTIONS = gitcmd.VERB_OPTIONS
_GOVERNED_LETTERS = gitcmd.GOVERNED_LETTERS
_NO_ATTACHED_VALUE = gitcmd.NO_ATTACHED_VALUE

#: The words of a redirect that hides where git would run: an export or a
#: bare assignment of either in an earlier segment makes every later
#: git-bearing segment unresolvable (S4R-rules-C1-2).
_GIT_ENV_NAMES = ("GIT_DIR", "GIT_WORK_TREE")

#: A ``cd``, ``pushd`` or ``popd`` word in a not-plain segment's text means
#: the directory it runs in is not the directory the parse gives
#: (step4-rules-fix-3-C1-1).
_MOVE_WORDS = ("cd", "pushd", "popd")

#: Branch-name comparisons ignore case on macOS: its file system is
#: case-insensitive, and ``git branch -f Main HEAD`` moves ``main`` there
#: (step4-rules-fix-3-C1-7).
_CASE_FOLD = sys.platform == "darwin"

_MAIN_FIX = (
    "A change reaches a guarded branch through a story's delivery: "
    "/vsdd-factory:feature starts one. This session commits nothing for a "
    "story that is under way: tell the person what you wanted to commit."
)

#: The remedy of a verdict taken over a ``HEAD`` not in a form git writes:
#: the branch is set again by a person — ``git switch <branch>`` rewrites
#: ``HEAD`` — since an agent has no business in a repository whose ``HEAD``
#: was written by hand (the ruling on the finding widen-rules-order-r5-C1-1).
_PERSON_FIX = (
    "Set the branch again with `git switch <branch>`, which rewrites HEAD; "
    "that is a person's work, run in the person's own terminal: an agent has "
    "no business in a repository whose HEAD was written by hand."
)

#: The remedy of a verdict taken over a ``.git`` pointer not in a form git
#: writes: there git itself refuses the file outright ('invalid gitfile
#: format', measured at 2.50.1), so ``git switch`` cannot run and the repair
#: is the pointer's, from the main checkout (the finding fix-git-forms-C2-3).
_POINTER_FIX = (
    "Run `git worktree repair <worktree>` from the main checkout, which "
    "rewrites the .git pointer; that is a person's work: an agent has no "
    "business in a repository whose .git was written by hand."
)


class _PointerNote(str):
    """The pointer note: a note on the place whose remedy is the repair, not
    the person's ``git switch`` — the HEAD note's remedy cannot run where the
    ``.git`` pointer itself is not in the form git writes (the finding
    fix-git-forms-C2-3)."""

    def __new__(cls, sentence: str) -> "_PointerNote":
        return super().__new__(cls, sentence)


def _pointer_note(root: str) -> _PointerNote:
    """The sentence a verdict carries when the place's ``.git`` is a pointer
    file not in the form git writes, so the branch cannot be read and the
    guarded side takes it (the findings fix-git-forms-C1-2,
    fix-git-forms-C2-3)."""
    return _PointerNote(
        f" .git at {root} is not a pointer in the form git writes "
        "(gitdir: <path> and one newline), so the branch cannot be read."
    )


#: The remedy of the reasons of the closed grammar that stand behind an
#: opener: the end word quoted on a plain line, shown to pass as today
#: (r3 (T3), the way for the rest).
_HEREDOC_END_WORD_FIX = (
    "Type the end word as a name wholly inside one pair of quotes on a "
    "plain line and the end word alone on its line."
)

#: The remedy of the message form — a here-document inside a substitution
#: that is a commit's message or a pull request's body — and nothing else
#: is printed for that reason: the quoted text alone stands (r3 (T3), (N5);
#: the director's term (7); co-final-product-375-r2-C1-4 (3)).
_HEREDOC_MESSAGE_FIX = (
    "For a commit's message or a pull request's body, type the text itself "
    "inside one pair of quotes behind -m (or --body), over as many lines as "
    "it has."
)

#: The remedy when the reason itself stands before the `<<` on the opener's
#: own line — a backslash (a line continuation), a backquote, a `#` inside
#: a word: the command typed up to the opener on one line, with nothing the
#: reason names outside quotes (r3 (T3); co-final-product-375-r2-C1-4: the
#: sentence names no way the refused command already follows).
_HEREDOC_ONELINE_FIX = (
    "Type the command up to the opener on one line, with nothing the reason "
    "names outside quotes: join the line the backslash continues, and take "
    "a backquote or a # outside quotes away."
)

#: The remedy of the two characters that are no opener of the command's own
#: at all — in a quoted word, a comment or a here-document's body — and of
#: the spans the grammar reads nowhere that hide them: the file ways, the
#: command's own file option among them for a message or a body (r3 (T3),
#: (N5); co-final-product-375-r2-C1-4 (2), (3)).
_HEREDOC_FILE_FIX = (
    "Write the text the two characters stand in to a file with the Write "
    "tool and hand the file to the program by name; for a commit's message "
    "or a pull request's body, hand the message to the command from a file "
    "by the command's own file option (-F, --body-file); search by a "
    "pattern that does not hold them side by side."
)

#: The span's own way, printed beside the file ways for the arithmetic span
#: and the span marks alone (co-final-product-439-C2-1): the span typed in
#: a Bash call of its own — the span in one call and the here-document in
#: another — and, where the multiplication is not already named beside the
#: file ways, a shift retyped a multiplication in its own call.
_HEREDOC_SPAN_CALL_FIX = (
    " Or run the span a Bash call of its own: the span in one call and the "
    "here-document in another, and a shift a multiplication in its own call."
)

#: The span's own way where the arithmetic sentence already names the
#: multiplication (co-final-product-439-C2-1: the multiplication is named
#: once).
_HEREDOC_SPAN_CALL_PLAIN_FIX = (
    " Or run the span a Bash call of its own: the span in one call and the "
    "here-document in another."
)

#: The remedy of an arithmetic span that hides the shift's own two
#: characters (ORCH-2191): the span retyped, the shift a multiplication.
_HEREDOC_ARITHMETIC_FIX = (
    " Type an arithmetic shift as a multiplication."
)


#: The spans the grammar reads nowhere whose two characters the command
#: holds beside a real opener or none: the reason names the span, and the
#: way out retypes the span — the file ways (r3 (T3);
#: co-final-product-375-r2-C1-4 (2)).
_HEREDOC_SPAN_MARKS = (
    "a substitution that is not of plain characters",
    "a ${ that is not ${name}",
    "a $[",
    "a $'",
    "a ((",
    "a [[",
    "a <(",
    "a >(",
    "a carriage return",
)


def _message_option_word(word: str) -> bool:
    """Whether one word names a message option the way the parse reads its
    options: ``-m``, ``--message``, ``--body``, ``-b``, their attached
    ``=`` forms, and a short bundle that ends in the message letter
    (``-am``; co-final-product-375-r2-C1-4 (2), the reader's own
    readings)."""
    if word in ("-m", "--message", "--body", "-b"):
        return True
    if word.startswith("--message=") or word.startswith("--body="):
        return True
    return (len(word) > 2 and word.startswith("-")
            and not word.startswith("--") and word[1:-1].isalpha()
            and word.endswith("m"))


def _message_option_value_begins(value: str) -> bool:
    """Whether the value the option carries is the message form's
    substitution — the value as the parse keeps it, its opening quote
    kept."""
    return value.startswith("$(cat <<'") or value.startswith("\"$(cat <<'")


def _heredoc_message_option(command) -> bool:
    """Whether the command carries a message option the message form's way
    answers — the option the substitution is the value of: the word before
    it, or the word it is attached to (``--message=…``, ``-m…``), a short
    bundle that ends in the message letter among them. An attached value
    answers behind the two attached message options alone, ``--message=``
    and ``--body=`` (co-final-product-375-r2-C1-4 (3)). The kind of the
    reason ``an opener inside a substitution`` is the command's: behind
    such an option the substitution is the message, and the quoted text is
    its way; behind none (an assignment, the rest) the file ways cure (r3
    (N5); co-final-product-375-r2-C1-4 (2))."""
    for segment in command.segments:
        args = segment.args
        for index, arg in enumerate(args):
            name, _, attached = arg.partition("=")
            if (attached and name in ("--message", "--body")
                    and _message_option_value_begins(attached)):
                return True
            if _message_option_word(arg):
                if attached:
                    continue
                if index + 1 < len(args) and _message_option_value_begins(
                        args[index + 1]):
                    return True
            elif arg.startswith("-m") and _message_option_value_begins(
                    arg[2:]):
                return True
    return False


def _shift_is_the_only_left(text: str) -> bool:
    """Whether the typed text's only lone ``<<`` is the shift the arithmetic
    span hides (ORCH-2191): the multiplication's own call cures there, and
    nowhere wider — a here-document in the same command keeps the span's
    two characters standing when only the shift is retyped. The count is
    the reader's own, read by its public name (the finding
    co-final-product-439-C2-4)."""
    return shell.heredoc_lone_opens(text) == 1


def _heredoc_grammar_block(ctx):
    """The one block of the command whose typed text left the rule of the
    here-document reader (the parse's own ``left`` field), before any
    placement question: for every caller, whatever grant, mode, branch or
    key of this rule's own configuration stands — the arm reads none of
    them (the field the parse already computed; the rule reads no text
    again) (r2 (N3), (T2)). The block is answered beside this rule's own
    per-segment blocks, never in their place. The way it names is the
    reason's kind's own, one way each: the bare end word whose body leaves
    the grammar is cured by the quoted end word; the message form — the
    substitution behind a message option — by the quoted text alone; a
    backslash, a backquote or a ``#`` inside a word by the one-line way;
    the two characters no opener of the command's own, the substitution
    that hides an opener behind no message option, and the spans the
    grammar reads nowhere that hide them, by the file ways; the quoted end
    word for the rest (r3 (T3); co-final-product-375-r2-C1-4)."""
    left = ctx.command.left
    if not left:
        return None
    from ..hooks.model import Block

    if "a bare end word whose body holds" in left:
        fix = _HEREDOC_END_WORD_FIX
    elif ("an opener inside a substitution" in left
          and _heredoc_message_option(ctx.command)):
        fix = _HEREDOC_MESSAGE_FIX
    elif ("a backslash" in left or "a backquote" in left
          or "a # inside a word" in left):
        fix = _HEREDOC_ONELINE_FIX
    elif "an arithmetic span" in left:
        # the multiplication is named only where the shift's own two
        # characters are the ones the reason points at and the typed text
        # holds no other `<<` (ORCH-2191): a here-document in the same
        # command is cured by the span's own call, not by the retyped
        # shift, whose command would still hold the document beside it.
        # The span's call is named for the arithmetic span and the span
        # marks alone, and its multiplication half is left out where the
        # arithmetic sentence already names it, so the multiplication is
        # named once (co-final-product-439-C2-1)
        if _shift_is_the_only_left(ctx.command.text):
            fix = (_HEREDOC_FILE_FIX + _HEREDOC_ARITHMETIC_FIX
                   + _HEREDOC_SPAN_CALL_PLAIN_FIX)
        else:
            fix = _HEREDOC_FILE_FIX + _HEREDOC_SPAN_CALL_FIX
    elif ("inside a here-document's body" in left
          or "no here-document opener" in left
          or "an opener inside a substitution" in left
          or any(mark in left for mark in _HEREDOC_SPAN_MARKS)):
        fix = _HEREDOC_FILE_FIX
        if any(mark in left for mark in _HEREDOC_SPAN_MARKS):
            fix = fix + _HEREDOC_SPAN_CALL_FIX
    else:
        fix = _HEREDOC_END_WORD_FIX
    return Block(
        "opaque_heredoc",
        f"A here-document outside the closed grammar the reader reads "
        f"({left}): the command is refused whole before its parts are "
        f"judged.",
        fix,
    )


#: The remedy of the stdin-command refusal (term (2) of row 154): the ways
#: the rule already judges, named so that each typed back is answered as
#: today — the same commands behind ``-c``, typed plainly, or in a script
#: file the shell is given by name; a download first to a file; a start
#: file loaded from the commands themselves.
_STDIN_SHELL_FIX = (
    "Type the same commands behind -c, typed plainly, or in a script file "
    "the shell is given by name; for a download, write it to a file, read "
    "it, and run the file by name; behind an option that names a start "
    "file, load the file from the commands themselves "
    "(bash -c '. <file>; <commands>')."
)

#: The wrapper words the reader may still report in front of the shell it
#: does not resolve itself: the segment's own words are walked past them to
#: the shell they start (the measure's reading of kind (1) behind a
#: wrapper). The common table is the reader's own (hooks/shell.py); the
#: walk is tested past ``doas``, the one word the reader leaves
#: unresolved.
_STDIN_WRAPPERS = frozenset(shell._WRAPPER_PROGRAMS | {"doas"})

#: A shell's option that names a start file — the file is a script the
#: reader does not read (the named limit H82's kind (5)). The option
#: spellings whose value the scan skips are the one table of gate_guard
#: (``_SHELL_VALUE_OPTIONS``), imported above as ``_STDIN_VALUE_OPTIONS``.
_STDIN_START_OPTS = ("--rcfile", "--init-file")

#: The names of the standard input a `source`, a `.` or an `eval` of what
#: it reads may be handed — the reader's own device words, kept by
#: bash_destructive (``_STDIN_DEVICES``) and imported above as
#: ``_STDIN_SOURCE_NAMES`` (the measure's kind (3)).

_STDIN_ASSIGNMENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=.*")
_STDIN_DURATION = re.compile(r"[0-9.]+[smhd]?")
_STDIN_C_OPTION = re.compile(r"-[A-Za-z]*c[A-Za-z]*")
_STDIN_HEREDOC_OP = re.compile(r"\d*<<-?")
_STDIN_INFILE_OP = re.compile(r"\d*<")
_STDIN_NUMBERED_OP = re.compile(r"0(?:<<<|<<-?|<)")
#: The words a `cat` or a `$(<` read may carry inside an `eval` for the
#: substitution to read the standard input by its name: `-` and the names
#: of the one table the `source` arm reads (``_STDIN_SOURCE_NAMES``); no
#: second list of names is written.
_STDIN_INPUT_NAME = "|".join(re.escape(name)
                             for name in sorted(_STDIN_SOURCE_NAMES))

_STDIN_EVAL_OF_READ = re.compile(
    r"\$\(\s*cat(?:\s+(?:-|" + _STDIN_INPUT_NAME + r"))*\s*\)"
    r"|\$\(\s*<\s*(?:" + _STDIN_INPUT_NAME + r")\s*\)"
    r"|`\s*cat(?:\s+(?:-|" + _STDIN_INPUT_NAME + r"))*\s*`")


def _stdin_bare(word: str) -> str:
    """The word with one pair of quotes taken off and the directories before
    its last slash dropped: how a program word is read by name."""
    word = word.strip()
    if len(word) >= 2 and word[0] == word[-1] and word[0] in "'\"":
        word = word[1:-1]
    return word.rsplit("/", 1)[-1]


def _stdin_shell_of(seg):
    """The shell the segment's program, or the program its wrapper words
    start, names: ``(name, the shell's args)`` or ``None``. Only the
    reader's own words are read, never the raw text."""
    words = [seg.program or "", *seg.args]
    index = 0
    while index < len(words):
        word = words[index]
        bare = _stdin_bare(word) if word else ""
        if bare in HEREDOC_SHELL_READERS:
            return bare, words[index + 1:]
        if (bare in _STDIN_WRAPPERS
                or (word and _STDIN_ASSIGNMENT.fullmatch(word))
                or (index > 0 and word.startswith("-"))
                or (index > 0 and _STDIN_DURATION.fullmatch(word))):
            index += 1
            continue
        return None
    return None


def _stdin_reads_commands(shell_args) -> bool:
    """Whether the shell call reads its standard input, by the option words
    reported: no c-carrying option and no script operand, a ``-s`` and a
    standard-input name aside (the measure's reading; the same reading the
    reader's own ``shell_command_string`` gives, with a start-file option's
    value word not taken for the operand)."""
    args = list(shell_args)
    has_c = False
    skip = False
    for word in args:
        if skip:
            skip = False
            continue
        if word in _STDIN_VALUE_OPTIONS:
            skip = True
            continue
        if word == "--" or not (word.startswith("-") or word.startswith("+")):
            break
        if _STDIN_C_OPTION.fullmatch(word):
            has_c = True
            break
    operands = []
    skip = False
    for word in args:
        if skip:
            skip = False
            continue
        if word in _STDIN_VALUE_OPTIONS:
            skip = True
            continue
        if word == "--":
            continue
        if word.startswith("-") or word.startswith("+"):
            continue
        operands.append(word)
    script = (not has_c and bool(operands) and "-s" not in args
              and operands[0].strip("'\"") not in _STDIN_SOURCE_NAMES)
    return not has_c and not script


def _stdin_shell_kinds(seg, shell_args) -> bool:
    """Whether the reader's own fields show the shell taking its commands
    from its standard input: a here-string; a here-document or here-string
    with its descriptor written out; a pipe; a redirected file; two inputs
    at once; or an option that names a start file. A plain here-document is
    read and judged already; the standard input of a ``-c`` or script call
    is data: none of the three refuses."""
    ops = [redirect.op for redirect in seg.redirects]
    herestr = [op for op in ops if op.endswith("<<<")]
    heredoc = [op for op in ops if _STDIN_HEREDOC_OP.fullmatch(op)]
    infile = [op for op in ops if _STDIN_INFILE_OP.fullmatch(op)]
    numbered = [op for op in ops if _STDIN_NUMBERED_OP.fullmatch(op)]
    # The joiner is the reader's own word for the pipe stage the shell stands
    # in: the reader lays the bar-ampersand's joiner (ORCH-2285), and a shell
    # behind a background `&` keeps its own judgement, as on the base of
    # co-final-product-444.
    piped = seg.joiner == "|"
    reads = _stdin_reads_commands(shell_args)
    if reads and (herestr or numbered or infile or piped):
        return True
    inputs = len(herestr) + len(heredoc) + len(infile) + (1 if piped else 0)
    if reads and inputs >= 2:
        return True
    return any(word in _STDIN_START_OPTS or word.split("=", 1)[0] in _STDIN_START_OPTS
               for word in shell_args)


def _stdin_fed_shell_holds_bare_inner(seg, named) -> bool:
    """Whether the segment is a shell whose commands stand behind ``-c``
    (the reader's own ``shell_command_string`` gives its string, so the
    shell does not itself read its commands from its standard input), which
    carries a feed of its own — a here-string, a here-document, a
    redirected file or a pipe, by the same redirect operators and the same
    joiner :func:`_stdin_shell_kinds` reads — and whose inner level is ONE
    segment, that one a bare shell: a shell that reads its commands, with
    no redirect and no pipe joiner of its own. The inner shell reads what
    the outer shell is fed. The walk gives a segment no parent, so the arm
    asks from the outer segment down; a bare inner shell asked alone
    answers as today."""
    if named is None or not seg.inner or len(seg.inner) != 1:
        return False
    _name, shell_args = named
    if shell_command_string(shell_args) is None:
        return False
    ops = [redirect.op for redirect in seg.redirects]
    fed = (any(op.endswith("<<<") for op in ops)
           or any(_STDIN_HEREDOC_OP.fullmatch(op) for op in ops)
           or any(_STDIN_INFILE_OP.fullmatch(op) for op in ops)
           or seg.joiner == "|")
    if not fed:
        return False
    inner = seg.inner[0]
    inner_shell = _stdin_shell_of(inner)
    if inner_shell is None or not _stdin_reads_commands(inner_shell[1]):
        return False
    return not inner.redirects and inner.joiner != "|"


def _stdin_segment_refuses(seg) -> bool:
    """Whether the segment is a shell fed its commands, a ``source``, a
    ``.`` or an ``eval`` of the standard input's own read, or a fed shell
    behind ``-c`` whose one inner segment is a bare shell."""
    named = _stdin_shell_of(seg)
    if named is not None and _stdin_shell_kinds(seg, named[1]):
        return True
    if _stdin_fed_shell_holds_bare_inner(seg, named):
        return True
    program = _stdin_bare(seg.program) if seg.program else ""
    if program in ("source", "."):
        operands = seg.args[1:] if seg.args[:1] == ("--",) else seg.args
        return bool(operands) and operands[0].strip("'\"") in _STDIN_SOURCE_NAMES
    if program == "eval":
        return bool(_STDIN_EVAL_OF_READ.search(" ".join(seg.args)))
    return False


def _stdin_shell_block(ctx):
    """The command's own refusal when a shell in it takes its COMMANDS from
    its standard input, asked beside the grammar's refusal of a
    here-document and before the segments are judged: for every caller,
    whatever grant, mode, branch or key of this rule's own configuration
    stands. What the pipe, the here-string or the redirected file will
    carry, the reader cannot read, and a guard that refuses what it does
    not read is never weaker than its base. The reader's own redirects,
    joiner and option words decide, never the raw text — the three
    characters of a here-string inside a quoted search pattern name no
    shell's input — and the rule's word is a shell (``sh``, ``bash``,
    ``dash``, ``zsh``, ``ksh``), never another interpreter: a program
    handed its program as a block of lines is judged as any other call.
    One block answers for the command, whatever segment carries the
    form."""
    for seg in shell.walk(ctx.command.segments):
        if _stdin_segment_refuses(seg):
            from ..hooks.model import Block

            return Block(
                "opaque_stdin",
                "A shell in the command takes its commands from its "
                "standard input, which the reader cannot read: the "
                "command is refused whole before its parts are judged.",
                _STDIN_SHELL_FIX,
            )
    return None


#: The remedy of the ANSI-C refusal (the answer's term (2) on USER row
#: 167): each way the sentence names is typed as printed in the round's
#: tests, and judged as today.
_ANSI_C_FIX = (
    "Put the lines in a script file the shell is given by name; for a "
    "commit message that needs such characters, hand the message to the "
    "command from a file by the command's own file option; or, when the "
    "command string holds no here-document, type the command string in "
    "plain single or double quotes, its lines typed as lines or joined by "
    "semicolons."
)


def _ansi_c_block(ctx):
    """The command's own refusal when a shell in it is handed a COMMAND
    STRING typed as, or holding, an unquoted ANSI-C part (``$'...``),
    asked beside the grammar's refusal of a here-document and beside the
    fed-shell arm, never in their place: for every caller, whatever grant,
    mode, branch or key of this rule's own configuration stands. The mark
    is the reader's own (the branch that reads such a word never as plain
    text); nothing is decoded, and no reading of a word moves. The mark is
    asked of the reader's parse of the typed text: the threaded parse the
    rules read rebuilds every segment and carries no field of the word's
    own, so the arm walks the reader's segments, where ::_build_segment
    set the mark. One block answers for the command, whatever segment
    carries the mark."""
    for seg in shell.walk(shell.parse(ctx.command.text, "").segments):
        if seg.ansi_c:
            from ..hooks.model import Block

            return Block(
                "opaque_ansi_c",
                "A shell in the command is handed a command string typed "
                "as, or holding, an unquoted ANSI-C part, which the reader "
                "does not decode: the command is refused whole before its "
                "parts are judged.",
                _ANSI_C_FIX,
            )
    return None


def check(ctx, cfg):
    """Every shell segment held to the guarded branches of its project. The
    branch each segment acts on is threaded through the command per place
    (step4-rules-fix-3-C2-4): a checkout or switch in an earlier segment sets
    what the later ones are judged on at the same place, certainly across an
    unbroken run of ``&&``; a segment reached across a weaker joiner — a
    ``;``, a newline, ``||``, ``&``, a ``|`` — runs on either branch, so
    crossing one leaves every place uncertain until a new checkout there
    (step4-rules-fix-4-C1-1)."""
    if ctx.tool != "Bash":
        return None
    command = ctx.command
    if command is None:
        return None
    outside = _heredoc_grammar_block(ctx)
    blocks = []
    fed = _stdin_shell_block(ctx)
    ansi_c = _ansi_c_block(ctx)
    if ansi_c is not None:
        # The ANSI-C arm's whole-command refusal rides the rule's own
        # blocks: beside the per-segment answers, never in their place.
        blocks.append(ansi_c)
    poisoned = False
    heads: dict[str, tuple] = {}
    for segment in command.segments:
        if segment.joiner not in ("", "&&"):
            _weaken(heads)
        block = _segment(ctx, segment, poisoned, heads)
        if block is not None and not any(
            existing.code == block.code and existing.reason == block.reason
            for existing in blocks
        ):
            blocks.append(block)
        if _exports_git_environment(segment):
            # An earlier export or assignment of GIT_DIR/GIT_WORK_TREE hides
            # where every later git call would run (S4R-rules-C1-2).
            poisoned = True
    if fed is not None and outside is not None:
        # Both whole-command refusals stand: each prints beside the other.
        return [outside, fed, *blocks]
    if outside is not None:
        # The grammar's refusal stands, and this rule's own per-segment
        # answers are printed beside it, never in its place: a rule that
        # answers one block alone hides what the segments carry
        # (co-final-product-375-r2-C1-1).
        return [outside, *blocks]
    if fed is not None:
        return [fed, *blocks]
    return blocks or None


def _weaken(heads: dict) -> None:
    """A weaker joiner is crossed: every threaded place is uncertain, for any
    earlier segment of it may have failed without stopping the command
    (step4-rules-fix-4-C1-1)."""
    for key, (found, _certain, before) in list(heads.items()):
        heads[key] = (found, False, before)


# --- one segment ---------------------------------------------------------------


def _segment(ctx, seg, poisoned, heads):
    program = os.path.basename(seg.program) if seg.program else ""
    # The values of the command-running configuration keys and environment
    # names are commands of the call's own (the finding
    # WR-rules-order-C1-2): parsed at the segment's place and judged with
    # the interior.
    extras, values_unread = _command_value_segments(seg)
    # What the segment runs inside itself is judged first, each inner
    # segment at its own place, the thread and the poison carried in
    # (decision D2). Every inner is walked as on the base: the gate that
    # spared a single-quoted value's inner left whole (the ruling (H2) of
    # the round's second pass, on co-final-product-439-C1-1).
    if seg.inner is not None or extras:
        block = _walk_inner(ctx, seg, poisoned, heads, extras)
        if block is not None:
            return block
        # A subshell, and a shell interpreter running a command string,
        # are judged not at all beyond their interior (decision D2).
        if not program:
            return None
        if program in HEREDOC_SHELL_READERS and shell_command_string(list(seg.args)):
            return None
    if _is_host_program(seg, program):
        # The host tool's calls stop here: only its merge is the rule's
        # judgement (the finding D33-18; wave-3 ORDER.md 1.1).
        if _is_host_merge_call(seg, program):
            from ..delivery import host as _host

            merge_argv = _host.MERGE_ARGV[0]
            if not seg.where:
                return _block(ctx, "where_unknown", _unknown_where(merge_argv))
            if _guarded(ctx, seg) is None:
                return None  # a segment in no factory project is not judged
            return _block(
                ctx, "direct_merge",
                f"merges a pull request with {merge_argv[0]}",
            )
        return None
    if not _git_bearing(seg, program):
        return None
    if values_unread:
        # A command value that cannot be read is judged by position, like
        # any unread interior (the finding WR-rules-order-C1-2): the read
        # verb's shortcut must not drop the words that run unseen.
        return _not_plain(ctx, seg, heads)
    if program == "git":
        call = gitcmd.read(seg)
        if call is not None and call.why == "" and call.verb \
                and _literal(call.verb) and call.verb in gitcmd.READ_VERBS \
                and (seg.inner is not None or _unspanned(seg)):
            # A read verb moves no branch whatever its other words are and
            # wherever it runs: not judged; its substitutions were judged by
            # the inner walk and its command values above (decision D3).
            # Where a substitution was not read inside, the shortcut
            # would drop the very words that run (finding WR-rules-order-3):
            # it falls through to the judgement.
            return None
    if poisoned:
        return _block(
            ctx, "where_unknown",
            "an earlier export of GIT_DIR or GIT_WORK_TREE hides where git "
            "would run; the guarded branches are not put at risk.",
        )
    if seg.opaque:
        if program == "git" and gitcmd.not_plain_readable(seg):
            # The only hidden text rides a free-text value whose own spans
            # were read: the words git runs are all parsed, so the plain
            # judgement reads them (S4R-rules-C1-1).
            return _plain(ctx, seg, heads)
        return _not_plain(ctx, seg, heads)
    if program != "git":
        # Not read further (S4R-rules-C2-2): the wrapper's own grammar, an
        # unknown wrapper — position decides, not the text.
        return _not_plain(ctx, seg, heads)
    return _plain(ctx, seg, heads)


def _is_host_program(seg, program: str) -> bool:
    """Whether the segment's program is the host tool's own: the first word
    of the host module's merge row names it, so the rule spells the tool
    nowhere (the finding D33-18)."""
    from ..delivery import host as _host

    return bool(_host.MERGE_ARGV) and program == _host.MERGE_ARGV[0][0]


def _is_host_merge_call(seg, program: str) -> bool:
    """Whether the segment is the host tool's merge command, by the table of
    the host module: the row's first word names the program, the one matcher
    answers the argv (the finding D33-18)."""
    from ..delivery import host as _host
    from ..hooks.families import argv_match as _argv_match

    if not _host.MERGE_ARGV:
        return False
    if program != _host.MERGE_ARGV[0][0]:
        return False
    return _argv_match(_host.MERGE_ARGV, seg) is not None



def _command_value_segments(seg):
    """The segments of the command-running configuration keys' and
    environment names' values, each parsed at the segment's own place (the
    finding WR-rules-order-C1-2, decision D2); the flag says a value that
    cannot be read — an unassigned ``--config-env`` variable, an
    ``include.path`` file, a variable's value — which leaves the whole to
    the position judgement (the finding WR-rules-bash-5)."""
    commands, unreadable = gitcmd.config_value_commands(seg)
    if not commands:
        return (), unreadable
    collected = []
    for text in commands:
        parsed = shell.parse(text, seg.where)
        for sub in parsed.segments:
            if sub.opaque and sub.inner is None and not shell.data_heredoc_only(sub):
                return (), True
        collected.extend(parsed.segments)
    return tuple(collected), unreadable


#: The clause the walk's return lays behind a refused push's reason when the
#: frames read the push out of a ``git commit`` command that the guard's own
#: answer does not refuse (the narrow build pass of co-final-product-483,
#: ruling (P1)): one string, its first character the blank.
_PUSH_OUT_OF_A_COMMIT_WORD = ' This push was read out of a word of a git commit command: if it is text of the commit message and not meant to run, pass the message from a file (git commit -F <file>) or through a here-document whose delimiter is quoted.'


def _walk_inner(ctx, seg, poisoned, heads, extras=()):
    """The verdict of the segments ``seg`` runs inside itself, in order
    (decision D2): the thread and the poison the outer command carries stand
    for what an inner segment meets; what an inner segment leaves threaded
    stays threaded for the ones after it. The command values parsed from the
    call's own keys and environment names follow the interior (the finding
    WR-rules-order-C1-2). When an inner segment's block comes back a refused
    push (the code ``push_to_guarded``) and the outer frame's own call,
    ``gitcmd.read(seg)``, reads the verb ``commit``, the clause of the commit
    message's wordings is laid one blank behind the block's reason — unless
    the guard's own plain judgement of that same commit, asked there on a
    copy of the thread of heads, is a block whose code is
    ``commit_on_guarded``: the clause is not printed where the guard's own
    answer refuses the commit itself."""
    state = poisoned
    for sub in tuple(seg.inner or ()) + tuple(extras):
        if sub.joiner not in ("", "&&"):
            _weaken(heads)
        block = _segment(ctx, sub, state, heads)
        if block is not None:
            if (
                block.code == "push_to_guarded"
                and (outer := gitcmd.read(seg)) is not None
                and outer.verb == "commit"
                and getattr(_plain(ctx, seg, dict(heads)),
                            "code", None) != "commit_on_guarded"
            ):
                from dataclasses import replace

                block = replace(
                    block, reason=block.reason + _PUSH_OUT_OF_A_COMMIT_WORD)
            return block
        if _exports_git_environment(sub):
            state = True
    return None


def _unspanned(seg) -> bool:
    """Whether no word of the segment holds a command substitution — a
    ``$(…)`` or a backtick span — read or not (the free-text values excepted,
    whose substitutions ride the value they belong to)."""
    return not _spanned(seg)


def _spanned(seg) -> bool:
    if "$(" in (seg.program or "") or "`" in (seg.program or ""):
        return True
    values = free_text_value_words(list(seg.args))
    for index, word in enumerate(seg.args):
        if index in values:
            continue
        if "$(" in word or "`" in word:
            return True
    for _name, value in seg.assignments:
        if "$(" in value or "`" in value:
            return True
    for redirect in seg.redirects:
        if "$(" in redirect.target or "`" in redirect.target:
            return True
    return False



def _plain(ctx, seg, heads):
    """The plain path: git itself, literal words, judged at the place git
    would act (S4R-rules-C1-2). The one reader's ``why`` says what the call
    is not plain for; the judgement here is only the verb's, at the place
    (decision D1)."""
    call = gitcmd.read(seg)
    if call is None:
        return None
    verb, rest = call.verb, call.rest
    if _literal(verb) and verb in gitcmd.READ_VERBS and call.why == "":
        # A read verb moves no branch whatever its other words are and
        # wherever it runs: it is not judged; what its substitutions run was
        # judged by the inner walk (decision D3). Reached from the opaque
        # readable path, where the walk read every span. A call whose words
        # carried an unread span falls to the position judgement (the
        # finding WR-rules-order-3).
        if seg.inner is not None or _unspanned(seg):
            return None
        return _not_plain(ctx, seg, heads)
    if call.why:
        # Not plain, for the reason the reader gave — an expansion outside a
        # free-text value, a foreign or unreadable verb, an unknown option,
        # a redirected configuration key (S4R-rules-C1-1).
        if call.git_dir == "" or not seg.where:
            return _unresolved(ctx)
        return _not_plain(ctx, seg, heads)
    placement = _placement(ctx, seg)
    if placement is None:
        return None  # a segment in no factory project is not judged (D7)
    if verb not in _VERB_OPTIONS:
        # An ungoverned verb is not a judged call: no place is read for it,
        # and a hub or an invalid configuration is beside the point
        # (decision D6, RO-1).
        return None
    place_block = _unreadable_place(ctx, verb, placement)
    if place_block is not None:
        return place_block
    candidates, note = _candidates(ctx, seg, placement[1], placement[3], heads)
    block = _git(ctx, verb, rest, placement, candidates, call.operands,
                 call.values, named_git_dir=_git_dir_of(seg) is not None,
                 note=note)
    # This verb's own effect on its place's HEAD is threaded to the later
    # segments; an unresolved place carries no key, and _thread_heads
    # threads nothing there (step4-rules-fix-3-C2-4). The candidates stand
    # as they were before the verb: a checkout's ``before`` is the state it
    # replaced (step4-rules-fix-4-C1-1).
    _thread_heads(heads, placement[3], placement[1], verb, rest, call.operands,
                  call.values, candidates)
    return block


def _literal(verb: str) -> bool:
    """Whether the verb word is a literal one: no expansion sits in it."""
    return bool(verb) and not verb.startswith("-") \
        and "$" not in verb and "`" not in verb


def _unreadable_place(ctx, verb, placement):
    """The verdict a place the rule cannot read gives a judged call (decision
    D6): under an invalid ``factory.toml`` the names the fallback would give
    are not known. A hub's names are read as every entry's union
    (hub-state), so no hub branch stands here any more."""
    _names, _at, given, _key = placement
    if given:
        return None  # the unresolvable place blocks as where_unknown in _git
    project = ctx.project_at(placement[1])
    if project is None:
        return None
    error = getattr(project, "config_error", None)
    if error is not None:
        return _block(
            ctx, "config_invalid",
            f"git {verb} cannot be judged: .factory/factory.toml is invalid "
            f"({error}), so the guarded names are not known.",
            "Fix .factory/factory.toml; the rule blocks until the file parses.",
        )
    return None




def _git_bearing(seg, program) -> bool:
    """Whether the segment could be running git (decision D1: one reader,
    :mod:`vsdd.hooks.gitcmd`)."""
    return gitcmd.bearing(seg, program)


def _git_dir_of(seg):
    """The git directory the segment's git call reads HEAD from: ``None``
    when none is named, ``""`` when named but not resolvable."""
    call = gitcmd.read(seg)
    return call.git_dir if call is not None else None


def _names_path(word: str, where: str) -> bool:
    """Whether ``word`` names a file or directory on disk at ``where``
    (decision D1: one reader)."""
    return gitcmd.names_path(word, where)


def _unresolved(ctx):
    return _block(
        ctx, "where_unknown",
        "git runs where the parse cannot resolve the repository or the "
        "directory; the guarded branches are not put at risk.",
    )


# --- where git would act ---------------------------------------------------------


def _placement(ctx, seg):
    """The ``(names, at, git_directory, key)`` of one plain segment: the
    project's guarded names, the directory whose HEAD decides, and the place
    the threaded branch is keyed by — the git directory when one names the
    repository, else the directory's worktree root, so one worktree met
    through its root or through a subdirectory shares the branch
    (S4R-rules-C1-2, step4-rules-fix-3-C2-4). ``None`` when the segment is
    in no factory project and names none."""
    git_dir = _git_dir_of(seg)
    if git_dir == "":
        return ("", "", True, "")  # given, but not resolvable: fail closed
    if git_dir is not None:
        root = _project_root(ctx, git_dir)
        if root is None:
            return None  # the repository named is in no factory project
        return (_branch_names(ctx.project_at(root)), git_dir, False, git_dir)
    if not seg.where:
        return ("", "", True, "")  # the directory is unknowable: fail closed
    root = _project_root(ctx, seg.where)
    if root is None:
        return None
    return (_branch_names(ctx.project_at(root)), seg.where, False,
            _place_key(seg.where))


def _place_key(where: str) -> str:
    """The place a directory's HEAD belongs to: its worktree root, so the
    same worktree reached through a subdirectory shares the threaded branch
    (step4-rules-fix-3-C2-4)."""
    if not where:
        return where
    from ..hooks import gitfs

    root = gitfs.worktree_root(where)
    return str(root) if root else where


def _candidates(ctx, seg, at, key, heads):
    """The branches the segment may be acting on at its place: the disk
    branch with no thread; the threaded set when the place is certain, which
    an unbroken run of ``&&`` from the checkout that set it keeps; the set
    and its ``before`` when a weaker joiner was crossed after the checkout,
    for the segment may run on either branch
    (step4-rules-fix-3-C2-4, step4-rules-fix-4-C1-1). A ``None`` member is an
    unknown branch, judged as a guarded one (step4-rules-fix-3-C2-4). The
    second member is the note on the place's own ``HEAD``: the sentence that
    says the head is not in a form git writes, empty when the head was
    read."""
    disk, note = _disk_branch(ctx, seg, at)
    state = heads.get(key) if heads else None
    if state is None:
        return frozenset({disk}), note
    found, certain, before = state
    if certain:
        return found, note
    return found | before, note


def _disk_branch(ctx, seg, at):
    """The branch the place itself has checked out, read from disk
    (S4R-rules-C1-2) by the one reader of the name, which answers only the
    forms git itself writes (the ruling on the finding
    widen-rules-order-r5-C1-1). The pair of the branch's name; the empty
    name for a detached head, which is no guarded branch's name; and
    ``None`` — an unknown branch, judged as a guarded one by
    ``_on_guarded`` — for a ``HEAD`` not in a form git writes, which
    merge-guard never guesses at. The second member is the reason-sentence
    for such a ``HEAD``, naming the git directory it was read at, empty when
    the head was read; there is no repository at the place, git itself runs
    nowhere there, and the empty name stands. When the reader answered the
    place's ``.git`` file itself — the pointer is not in the form git
    writes — the sentence is the pointer's own, and its remedy is the
    repair (the finding fix-git-forms-C2-3)."""
    if _git_dir_of(seg) is not None:
        read = _head_of_git_dir(at)
        return read, _unreadable_note(read, at)
    from ..hooks import gitfs

    root = gitfs.worktree_root(at) if at else None
    directory = gitfs.git_dir(root) if root is not None else None
    if directory is None:
        return "", ""
    if root is not None and directory == root / ".git" and (root / ".git").is_file():
        # gitfs.git_dir answers the .git file itself when the pointer is not
        # in the form git writes: the pointer's own note, whose remedy is the
        # repair, for git refuses the file outright and git switch cannot
        # run there (the finding fix-git-forms-C2-3)
        return None, _pointer_note(str(root))
    answer = gitfs.head_name(directory)
    if answer is None:
        return None, _unreadable_note(None, str(directory))
    kind, value = answer
    return (value if kind == "branch" else ""), ""


def _on_guarded(candidates, names) -> bool:
    """Whether any branch the segment may be acting on is a guarded one —
    an unknown one counted as guarded (step4-rules-fix-3-C2-4), and a
    ``hotfix/<anything>`` branch guarded like them in every project
    (decision D4)."""
    return any(
        candidate is None
        or _is_hotfix(candidate)
        or any(_same_branch(candidate, name) for name in names)
        for candidate in candidates
    )


def _is_hotfix(name: str) -> bool:
    """Whether the branch name is a hotfix one: ``hotfix/<anything>`` (decision
    D4), bare or under ``refs/heads/`` — by letter-case too on macOS, whose
    file system answers ``Hotfix/1.2.1`` for ``hotfix/1.2.1``
    (WR-rules-order-18)."""
    name = _name(name)
    if _CASE_FOLD:
        name = name.casefold()
    return name.startswith(HOTFIX_PREFIX) and len(name) > len(HOTFIX_PREFIX)


def _label(candidates) -> str:
    """The branches a reason names: every candidate, the unknown one by its
    name (step4-rules-fix-3-C2-4)."""
    found = sorted({("an unknown branch" if c is None else c)
                    for c in candidates if c})
    return " or ".join(found) if found else "an unknown branch"


def _git(ctx, verb, rest, placement, candidates, operands, values,
         named_git_dir=False, note=""):
    names, at, given, key = placement
    if given:
        # Fail closed: the git directory or the working directory is named so
        # badly that no branch can be read for it (S4R-rules-C1-2).
        return _block(
            ctx, "where_unknown",
            f"git {verb} runs where the parse cannot resolve the repository; "
            "the guarded branches are not put at risk.",
        )
    # The branch is judged where git itself reads HEAD: the --git-dir option
    # or a GIT_DIR assignment, never --work-tree (S4R-rules-C1-2). Earlier
    # segments of the same command may have checked another branch out at
    # this place: the threaded candidates stand for what disk would say
    # (step4-rules-fix-3-C2-4, step4-rules-fix-4-C1-1). The operands are the
    # one reader's: an option of the verb that takes a separate value
    # consumes its word (WR-rules-order-1).
    label = _label(candidates)
    on_guarded = _on_guarded(candidates, names)

    if verb in _INTEGRATORS:
        if verb == "rebase" and any(
            option in rest for option in _REBASE_CONTROL_OPTIONS
        ):
            # A rebase under way is continued, aborted, skipped or quit on
            # the branch it rewrites, the one the rebase state of the git
            # directory the place belongs to names (the finding
            # WR-rules-order-C2-2) — the checked-out branch is detached while
            # a real rebase runs, so its HEAD reads as a commit. The
            # checked-out branch is judged first all the same: the commits a
            # continued rebase still has to pick land on whatever HEAD is
            # attached to, so a guarded branch checked out in the middle of a
            # rebase is moved by the continue (the finding
            # widen-rules-order-r3-C1-1). A head-name absent or unreadable is
            # judged as a guarded one. The place is read as a git directory
            # only where the command named it one — a working directory's own
            # rebase-merge is a working-tree file git never reads (the
            # finding widen-rules-order-r4-C1-1).
            if on_guarded:
                return _noted(ctx, note, "integrate_on_guarded",
                              _on(verb, label, names))
            being = _name(gitcmd.rebase_head_name(
                placement[1], named_git_dir=named_git_dir))
            if not being:
                return _block(
                    ctx, "integrate_on_guarded",
                    "git rebase under way rewrites a branch the place's "
                    f"rebase state does not name ({_of(names)}).",
                )
            if _is_ref(being, names):
                return _block(
                    ctx, "integrate_on_guarded",
                    f"git rebase under way rewrites {being}, a guarded "
                    f"branch ({_of(names)}).",
                )
            return None
        if on_guarded:
            return _noted(ctx, note, "integrate_on_guarded",
                          _on(verb, label, names))
        if verb == "rebase":
            # The last positional names the branch that gets rewritten; the
            # first is only the upstream (S4R-rules-5) — unless --root is
            # under way, whose only operand, when one stands, is the branch
            # rewritten: `git rebase [--onto <newbase>] --root [<branch>]`
            # (widen-rules-bash-r6-C1-2). The branch arguments are the
            # reader's operands, every option's value consumed where it
            # stands (step4-rules-fix-3-C2-6).
            branch_args = _rebase_branch_args(operands)
            judged = len(branch_args) >= 2 or (
                "--root" in rest and branch_args)
            if judged:
                if _expanded(branch_args[-1]):
                    return _ambiguous(ctx, "rebase", names)
                if any(_same_branch(branch_args[-1], name) for name in names):
                    return _block(
                        ctx, "integrate_on_guarded",
                        f"git rebase checks out and rewrites {branch_args[-1]}, a "
                        f"guarded branch ({_of(names)}).",
                    )
        return None
    if verb == "commit":
        if on_guarded:
            return _noted(ctx, note, "commit_on_guarded",
                          _on(verb, label, names))
        return None
    if verb == "reset":
        if not on_guarded:
            return None
        why = _reset_moves(rest)
        if why:
            return _noted(ctx, note, "commit_on_guarded", why)
        return None
    if verb == "push":
        return _push(ctx, names, candidates, operands, rest, note)
    if verb == "send-pack":
        # A packed push: the refspec writes what a push writes
        # (step4-rules-fix-3-C1-4).
        return _push(ctx, names, candidates, operands, rest, note)
    if verb == "filter-branch":
        # A rewrite in place of the branches its revision arguments name, and
        # of the checked-out branch first of all.
        if on_guarded:
            return _noted(ctx, note, "integrate_on_guarded",
                          _on(verb, label, names))
        for value in operands:
            if _expanded(value):
                return _ambiguous(ctx, verb, names)
            if _is_ref(value, names):
                return _block(
                    ctx, "moves_guarded_branch",
                    f"git {verb} rewrites {_name(value)}, a guarded branch "
                    f"({_of(names)}).",
                )
        return None
    if verb in ("update-ref", "symbolic-ref"):
        for value in operands:
            if _expanded(value):
                return _ambiguous(ctx, verb, names)
            if _is_ref(value, names):
                return _block(
                    ctx, "moves_guarded_branch",
                    f"git {verb} writes {_name(value)}, a guarded branch "
                    f"({_of(names)}).",
                )
        return None
    if verb == "branch":
        return _branch(ctx, names, on_guarded, label, operands, rest, note)
    if verb == "switch":
        return _switch(ctx, names, rest, operands, values)
    if verb == "checkout":
        return _checkout(ctx, names, rest, operands, values)
    if verb in ("fetch", "pull"):
        positionals = operands
        for value in positionals[1:]:
            if ":" not in value:
                # A colon-less fetch/pull refspec writes no local branch; it
                # fills FETCH_HEAD and the remote-tracking refs (S4R-rules-C1-7).
                continue
            destination = _refspec_destination(value)
            if not destination:
                continue
            if _expanded(destination):
                return _ambiguous(ctx, verb, names)
            if _is_ref(destination, names):
                return _block(
                    ctx, "moves_guarded_branch",
                    f"the refspec writes {destination}, a guarded branch "
                    f"({_of(names)}).",
                )
        if verb == "pull" and on_guarded and len(positionals) >= 2:
            # A pull with a refspec merges what it names into the checked-out
            # branch; a bare pull passes (decision D6, S4R-rules-6).
            return _noted(
                ctx, note, "integrate_on_guarded",
                f"git pull merges {positionals[1]} into {label}, a guarded "
                f"branch ({_of(names)}).",
            )
        return None
    return None


# --- the verbs, in detail --------------------------------------------------------


def _push(ctx, names, candidates, operands, rest, note=""):
    # The remote is the first operand; a separate-value option's word (`-o
    # ci.skip`) is no refspec: the one reader's operands carry the reading
    # (WR-rules-order-1).
    refspecs = operands[1:]
    for value in refspecs:
        destination = _refspec_destination(value)
        if not destination:
            continue
        if _expanded(destination):
            return _ambiguous(ctx, "push", names)
        if destination == "@" or destination.upper() == "HEAD":
            # @ is HEAD (step4-rules-fix-3-C1-3)
            if _on_guarded(candidates, names):
                return _noted(ctx, note, "push_to_guarded",
                              _pushed(_label(candidates), names))
            continue
        if _is_ref(destination, names):
            return _block(ctx, "push_to_guarded", _pushed(_name(destination), names))
    if not refspecs and _on_guarded(candidates, names):
        return _noted(ctx, note, "push_to_guarded",
                      _pushed(_label(candidates), names))
    if any(option in rest for option in ("--all", "--mirror")):
        return _block(
            ctx, "push_to_guarded",
            f"--all/--mirror pushes every branch, the guarded ones "
            f"({_of(names)}) included.",
        )
    return None


def _branch(ctx, names, on_guarded, label, operands, rest, note=""):
    if not any(flag in rest for flag in _BRANCH_MUTATORS):
        return None
    for value in operands:
        if _expanded(value):
            return _ambiguous(ctx, "branch", names)
        if _is_ref(value, names):
            return _block(
                ctx, "moves_guarded_branch",
                f"git branch changes {_name(value)}, a guarded branch "
                f"({_of(names)}).",
            )
    if any(flag in rest for flag in _BRANCH_RENAMERS) and on_guarded and len(operands) <= 1:
        return _noted(
            ctx, note, "moves_guarded_branch",
            f"git branch renames the current branch {label}, a guarded branch "
            f"({_of(names)}).",
        )
    return None


def _switch(ctx, names, rest, operands, values):
    if not any(flag in rest for flag in ("-C", "--force-create")):
        return None
    # The branch the verb resets is the first operand or, consumed by the
    # creator option, its value (WR-rules-order-1: the reader's operands).
    branch = _creator_operand(values, operands)
    if branch:
        if _expanded(branch):
            return _ambiguous(ctx, "switch", names)
        if any(_same_branch(branch, name) for name in names):
            return _block(
                ctx, "moves_guarded_branch",
                f"git switch -C resets {branch}, a guarded branch "
                f"({_of(names)}).",
            )
    return None


def _checkout(ctx, names, rest, operands, values):
    if "-B" not in rest:
        return None
    branch = _creator_operand(values, operands)
    if branch:
        if _expanded(branch):
            return _ambiguous(ctx, "checkout", names)
        if any(_same_branch(branch, name) for name in names):
            return _block(
                ctx, "moves_guarded_branch",
                f"git checkout -B resets {branch}, a guarded branch "
                f"({_of(names)}).",
            )
    return None


def _creator_operand(values, operands) -> str:
    """The branch a branch-creating option names: its own value when the
    reader consumed it, else the first operand."""
    for option, value in values:
        if option in ("-b", "-B", "-c", "-C", "--orphan", "--create",
                      "--force-create") and value:
            return value
    return operands[0] if operands else ""


def _reset_moves(rest):
    """Why a ``git reset`` on a guarded branch moves it: a mode flag, or a
    revision other than ``HEAD`` — the mode searched over every argument
    before any ``--``, so ``git reset HEAD --hard`` is caught too
    (S4R-rules-22)."""
    for arg in rest:
        if arg == "--":
            break
        if arg in _RESET_MODES:
            return f"git reset {arg} moves the branch a guarded branch is checked out on."
    for arg in rest:
        if arg == "--":
            return None
        if arg.startswith("-") and len(arg) > 1:
            continue
        if arg != "HEAD":
            return f"git reset to {arg} moves the branch a guarded branch is checked out on."
        return None
    return None


def _thread_heads(heads, key, at, verb, rest, operands, values, before=frozenset()):
    """The branches HEAD may name at ``key`` after this verb ran there
    (step4-rules-fix-3-C2-4): a checkout or switch that names a branch — an
    operand that is no path, or the value of the option that creates one —
    sets it certainly, and the candidates it replaced ride along as its
    ``before``; a name that is not literal — and a detached checkout
    (``--detach``, the ``-d`` of either verb), the previous-branch spellings
    ``-`` and ``@{-N}``, or a ``symbolic-ref`` of ``HEAD`` — leaves it
    unknown, and an unknown branch is judged as a guarded one. A checkout
    after ``--`` is a pathspec checkout: HEAD keeps its branch.
    (step4-rules-fix-4-C1-1, WR-rules-order-1, WR-rules-order-18)."""
    if key == "" or heads is None:
        return  # an unresolved place carries no key: nothing threads
    if verb == "checkout" and "--" in rest:
        return  # a pathspec checkout: HEAD keeps its branch
    if verb in ("checkout", "switch"):
        if "--detach" in rest or "-d" in rest:
            heads[key] = (frozenset({None}), True, before)
            return
        creators = (("-b", "-B", "--orphan") if verb == "checkout"
                    else ("-c", "-C", "--orphan", "--create", "--force-create"))
        named = next((value for option, value in values
                      if option in creators and value), None)
        unknown = False
        if named is None and operands:
            head = operands[0]
            if head == "-" or head.startswith("@{"):
                # the previous branch of either kind is not the parse's to
                # name: unknown (WR-rules-order-1)
                unknown = True
            elif not _names_path(head, at):
                # The operand is a literal branch name: a plain segment's
                # words carry no expansion, for an impure one is not plain.
                # A word whose substitution was read inside (an empty
                # leftover) names no branch the parse saw: unknown
                # (decision D2).
                named = head
        if unknown:
            heads[key] = (frozenset({None}), True, before)
        elif named:
            heads[key] = (frozenset({named}), True, before)
        elif operands and not operands[0]:
            heads[key] = (frozenset({None}), True, before)
        return
    if verb == "symbolic-ref" and operands and operands[0].upper() == "HEAD":
        heads[key] = (frozenset({None}), True, before)


def _rebase_branch_args(operands):
    """The positionals of a ``git rebase``, the reader's own operands: the
    last names the branch that gets rewritten, the first the upstream
    (S4R-rules-5). ``hooks/gitcmd.py`` consumed every option's value where
    it stands — ``--onto``'s and each of
    ``gitcmd.VALUE_OPTIONS['rebase']``'s — so a trailing option's value is
    never taken for the branch the rebase rewrites
    (step4-rules-fix-3-C2-6)."""
    return list(operands)




def _exports_git_environment(seg) -> bool:
    """Whether the segment puts GIT_DIR or GIT_WORK_TREE into the
    environment: a bare assignment before a program that is not the segment's
    own git call (``GIT_DIR=… :``, ``GIT_DIR=… sh -c …``), a spelling of
    ``export``, ``set``, ``readonly``, ``declare``, ``typeset`` or ``local``
    naming either, or an opaque segment whose text names either
    (step4-rules-fix-3-C1-6). A ``GIT_DIR=… git …`` in one segment is that
    call's own redirection, read by the gitcmd reader, not an export."""
    program = os.path.basename(seg.program) if seg.program else ""
    if _names_git_environment(seg.assignments):
        return program != "git"  # the assignment rides into this git call only
    if program in ("export", "set", "readonly", "declare", "typeset", "local"):
        if _names_git_environment([(arg, "") for arg in seg.args if "=" in arg]):
            return True
    if seg.opaque:
        chunks = gitcmd.chunks(seg.text)
        return any(
            chunk.split("=", 1)[0].upper() in _GIT_ENV_NAMES for chunk in chunks
        )
    return False


def _names_git_environment(assignments) -> bool:
    return any(
        name.split("=", 1)[0] in _GIT_ENV_NAMES for name, _value in assignments
    )


def _head_of_git_dir(git_dir: str) -> str | None:
    """The branch a git directory itself has checked out: its ``HEAD`` read
    by the one reader of the name (:func:`vsdd.hooks.gitfs.head_name`), for
    a ``--git-dir`` of the main checkout or of a linked worktree alike
    (S4R-rules-C1-2). The empty name for a detached head, which is no
    guarded branch's name, and ``None`` — an unknown branch, judged as a
    guarded one — for a ``HEAD`` not in a form git writes (the ruling on
    the finding widen-rules-order-r5-C1-1)."""
    from ..hooks import gitfs

    answer = gitfs.head_name(Path(git_dir))
    if answer is None:
        return None
    kind, value = answer
    return value if kind == "branch" else ""


def _unreadable_note(read: str | None, directory: str) -> str:
    """The sentence a verdict carries when the place's own ``HEAD`` is not in
    a form git writes, so the branch cannot be read and the guarded side
    takes it (the ruling on the finding widen-rules-order-r5-C1-1)."""
    if read is not None:
        return ""
    return (
        f" HEAD at {directory} is not in a form git writes, so the branch "
        "cannot be read."
    )


def _noted(ctx, note: str, code: str, reason: str):
    """The block of a verdict the place's own unreadable ``HEAD`` took part
    in: the reason says so, and the remedy is a person's (the ruling on the
    finding widen-rules-order-r5-C1-1) — the pointer repair when the note is
    the pointer's, for a ``.git`` pointer not in the form git writes is a
    file git itself refuses, where ``git switch`` cannot run (the finding
    fix-git-forms-C2-3)."""
    remedy = _POINTER_FIX if isinstance(note, _PointerNote) else _PERSON_FIX
    return _block(ctx, code, reason + note, remedy if note else None)


# --- not-plain segments -------------------------------------------------------------


def _segment_chunks(seg) -> list[str]:
    """The words a not-plain segment is scanned on. A segment whose program
    is git is scanned on its program and arguments, the free-text values
    left out — a heredoc message is message text, not command text
    (S4R-rules-C1-1) — a shell interpreter's command string is scanned on the
    segments of its own parse, when that parse is plain and readable, so the
    message of a commit inside it is text too (step4-rules-fix-4-C1-3);
    every other segment on its whole text; the assignment values join either
    way (step4-rules-fix-3-C1-8). One rule for every substitution span (the
    finding WR-rules-order-3): a span that was read ran as commands of its
    own and its word is scanned without it, while an unread span — ``inner``
    ``None`` — keeps its raw text in the scan, free-text values included,
    wherever the span rides. The words are the one reader's
    (:func:`vsdd.hooks.gitcmd.chunks`, WR-rules-order-13)."""
    if seg.program == "git":
        args = list(seg.args)
        values = free_text_value_words(args)
        words = ["git"]
        for index, word in enumerate(args):
            if seg.inner is None and _spanned_word(word):
                # an unread span: its raw text joins the scan, whatever word
                # carries it
                words.extend(gitcmd.chunks(word))
                continue
            if index not in values:
                # what the segment runs inside itself was judged as commands
                # of its own (decision D2): the words scanned here carry no
                # substitution span
                words.extend(gitcmd.chunks(shell.without_spans(word)))
        if seg.inner is None:
            for redirect in seg.redirects:
                for span in shell.spans(redirect.target):
                    words.extend(gitcmd.chunks(span))
    else:
        # a segment whose interior was read is scanned without its spans
        # (decision D2); an unread one keeps its whole text
        raw = seg.text or ""
        words = gitcmd.chunks(
            shell.without_spans(raw) if seg.inner is not None else raw)
    for _name, value in seg.assignments:
        words.extend(gitcmd.chunks(value))
    return words


def _spanned_word(word: str) -> bool:
    """Whether one argument word holds a ``$(...)`` or backtick span."""
    return "$(" in word or "`" in word


def _not_plain(ctx, seg, heads):
    """A git-bearing segment the rule cannot read further (S4R-rules-C2-2):
    it blocks ``opaque_git`` unless position alone shows it harmless
    (S4R-rules-C1-1). An unreadable place refuses the call first when the
    verb may be a judged one (decision D6, RO-1: an alias or a spanned verb
    may expand to one)."""
    chunks = _segment_chunks(seg)
    if _is_gh_pr_merge(chunks):
        # The command's words are the host module's table's (the finding
        # D33-18: the rule spells the tool nowhere).
        from ..delivery import host as _host

        merge_words = " ".join(_host.MERGE_ARGV[0])
        return _block(
            ctx, "opaque_git",
            "the command runs " + merge_words + " where the parse cannot see ("
            + _of(_guarded_known(ctx)) + ").",
        )
    placement = _placement(ctx, seg)
    if placement is not None:
        call = gitcmd.read(seg)
        verb = call.verb if call is not None else ""
        if not (_literal(verb) and verb in gitcmd.READ_VERBS):
            place_block = _unreadable_place(ctx, verb, placement)
            if place_block is not None:
                return place_block
    return _harmless_or_block(ctx, seg, chunks, heads, placement)


def _harmless_or_block(ctx, seg, chunks=None, heads=None, placement=None):
    """Position alone: a not-plain git call in a known directory inside a
    factory project, on a branch that is not guarded, whose text names no
    guarded branch, no redirection, no ``cd`` and no far-reaching verb, and
    whose substitutions run nothing that reaches one, cannot touch one
    (S4R-rules-C2-2). The branch is the threaded one, and the place's
    ``before`` with it where a weaker joiner was crossed
    (step4-rules-fix-3-C2-4, step4-rules-fix-4-C1-1). A segment in no
    factory project blocks when its text itself names a way to reach one: a
    ``-C``, a ``--git-dir``, a ``--work-tree``, a GIT_DIR/GIT_WORK_TREE
    spelling, a ``cd`` or a far verb (S4R-rules-C1-2). Every other not-plain
    git call blocks. A call one of whose words carries a substitution is
    never harmless: the scan reads the words without their spans, so a span
    may hold the verb or the reach (finding WR-rules-order-3)."""
    if not seg.where:
        return _block(ctx, "opaque_git", _unplacable())
    if chunks is None:
        chunks = _segment_chunks(seg)
    # The scan reads a git call's words without their spans, so the veto
    # holds only where a span can carry what the scan reads: the program
    # word, a global before the verb, or the verb word (the finding
    # WR-rules-order-C1-1). An operand span after a literal verb is data to
    # git: its commands were judged by the inner walk, or the scan reads its
    # raw text below when unread. A segment of another program met its spans
    # as commands of their own in the inner walk, and is scanned as its text
    # stands.
    veto = os.path.basename(seg.program or "") == "git" \
        and gitcmd.span_at_reading_position(seg)
    root = _project_root(ctx, seg.where)
    if root is None:
        # Not this project's business — unless the text itself carries the
        # reach into one (S4R-rules-C1-2).
        if veto or any(
            _redirects(chunk) or chunk in _MOVE_WORDS
            or chunk.lower() in _FAR_VERBS for chunk in chunks
        ):
            return _block(ctx, "opaque_git", _unplacable())
        return None  # a segment in no factory project is not judged (D7)
    names = _branch_names(ctx.project_at(root))
    if placement is None:
        placement = _placement(ctx, seg)
        if placement is None:
            return None
    if veto:
        return _block(ctx, "opaque_git", _unseen(names))
    key = _place_key(seg.where)
    candidates, note = _candidates(ctx, seg, seg.where, key, heads or {})
    if _on_guarded(candidates, names):
        # An unknown threaded branch is judged as a guarded one
        # (step4-rules-fix-3-C2-4); the place's own unreadable HEAD says so
        # in the reason (the ruling on widen-rules-order-r5-C1-1).
        return _noted(ctx, note, "opaque_git", _unseen(names))
    for chunk in chunks:
        if chunk.lower() in _FAR_VERBS:
            return _block(ctx, "opaque_git", _unseen(names))
        if chunk in _MOVE_WORDS:
            # A cd word in the segment's text: the directory it runs in is
            # not the directory the parse gives (step4-rules-fix-3-C1-1).
            return _block(ctx, "opaque_git", _unseen(names))
        if _redirects(chunk):
            return _block(ctx, "opaque_git", _unseen(names))
        for name in names:
            if _chunk_names(chunk, name):
                return _block(ctx, "opaque_git", _unseen(names))
    return None


def _chunk_names(chunk: str, name: str) -> bool:
    """Whether one scanned word names a guarded branch — by letter-case too
    on macOS, whose file system answers ``Main`` for ``main``
    (step4-rules-fix-3-C1-7); a ``hotfix/<anything>`` name matches in every
    project (decision D4); a ``src:dst`` refspec names it as its source or
    its destination — the destination after the last colon, a leading ``+``
    dropped (step4-rules-fix-3-C1-4, WR-rules-order-10)."""
    if _is_hotfix(chunk):
        return True
    if _same_branch(chunk, name):
        return True
    if chunk.endswith(f"/{name}"):
        return True
    if _colon_form_names(chunk, name):
        return True
    if _CASE_FOLD:
        lowered = chunk.lower()
        tail = f"/{name.lower()}"
        if lowered.endswith(tail):
            return True
        return _colon_form_names(lowered, name.lower())
    return False


def _colon_form_names(chunk: str, name: str) -> bool:
    if ":" not in chunk:
        return False
    source, _sep, destination = chunk.rpartition(":")
    destination = destination[1:] if destination.startswith("+") else destination
    if destination and (_same_branch(destination, name) or _is_hotfix(destination)):
        return True
    return bool(source) and (source == name or source.endswith(f"/{name}"))


def _redirects(chunk: str) -> bool:
    """Whether one word of an unreadable call redirects where git would run:
    a ``-C``, a ``--git-dir``/``--work-tree`` — separate or attached — or a
    GIT_DIR/GIT_WORK_TREE spelling (S4R-rules-C1-2)."""
    head = chunk.split("=", 1)[0].upper()
    if head in _GIT_ENV_NAMES:
        return True
    if chunk in ("-C", "--git-dir", "--work-tree"):
        return True
    return chunk.startswith(("-C/", "--git-dir=", "--work-tree=")) or (
        chunk.startswith("-C") and len(chunk) > 2
    )


def _expanded(value: str) -> bool:
    """Whether a verdict-bearing argument holds an expansion: its value at run
    time is not the parse's to know, so the verdict cannot be read from it
    (S4R-rules-C1-1)."""
    return "$" in value or "`" in value


def _ambiguous(ctx, verb, names):
    return _block(
        ctx, "opaque_git",
        f"git {verb} names an argument the parse cannot resolve, which may "
        f"be a guarded branch ({_of(names)}).",
    )


def _same_branch(left: str, right: str) -> bool:
    """Whether two branch names are the branch: literally everywhere, and
    letter-case aside on macOS, whose file system answers ``Main`` for
    ``main`` (step4-rules-fix-3-C1-7)."""
    if not left or not right:
        return False
    return left == right or (_CASE_FOLD and left.casefold() == right.casefold())


def _unseen(names) -> str:
    return (
        "the command runs git where the parse cannot see; the guarded "
        "branches are not put at risk (" + _of(names) + ")."
    )


def _unplacable() -> str:
    return (
        "the command runs git in a directory the parse cannot resolve; the "
        "guarded branches are not put at risk."
    )


def _is_gh_pr_merge(chunks):
    """Whether the scanned words hold the host tool's merge command, read by
    the table of the host module (the finding D33-18: the rule names the
    tool nowhere)."""
    from ..delivery import host

    for row in host.MERGE_ARGV:
        size = len(row)
        for index in range(max(0, len(chunks) - size + 1)):
            if tuple(chunks[index:index + size]) == tuple(row):
                return True
    return False


def _guarded_known(ctx):
    """The guarded branch names of the session's project, for a message."""
    if ctx.root:
        from ..project import find_project_root

        from ..config import load
        try:
            config = load(find_project_root(ctx.root, home=ctx.env.get("HOME"))
                          / ".factory" / "factory.toml")
            data = getattr(config, "data", config)
            branches = data.get("branches", {}) if isinstance(data, dict) else {}
            return (
                branches.get("integration", "develop"),
                branches.get("release", "main"),
            )
        except Exception:
            return ("develop", "main")
    return ("develop", "main")


# --- helpers -----------------------------------------------------------------------


def _project_root(ctx, where):
    """The project root ``where`` itself sits in, or ``None``: found from
    ``where`` alone, never falling back to the session's (S4R-rules-4)."""
    if not where:
        return None
    from ..project import find_project_root

    return find_project_root(where, home=ctx.env.get("HOME") or None)


def _guarded(ctx, seg):
    """The guarded branch names of the segment's own project — the project
    ``seg.where`` sits in, read with that project's configuration (decision
    D7, S4R-rules-4) — or ``None`` when the segment is in no factory
    project."""
    root = _project_root(ctx, seg.where)
    if root is None:
        return None
    return _branch_names(ctx.project_at(root))


def _branch_names(project):
    """The guarded branch names of one project, or ``None`` without one. At
    a hub the union of the top level's and every entry's (decision D6: a
    superset, never a miss)."""
    if project is None:
        return None
    data = getattr(project.config, "data", project.config)
    branches = data.get("branches", {}) if isinstance(data, dict) else {}
    integration = branches.get("integration", "develop")
    release = branches.get("release", "main")
    names = [integration, release]
    entries = data.get("repo", []) if isinstance(data, dict) else []
    for entry in entries if isinstance(entries, list) else []:
        if not isinstance(entry, dict):
            continue
        own = entry.get("branches", {})
        if not isinstance(own, dict):
            continue
        for value in (own.get("integration", ""), own.get("release", "")):
            if value and value not in names:
                names.append(str(value))
    return tuple(names)


def _refspec_destination(value: str) -> str | None:
    """The destination of one push/fetch refspec: ``b``, ``src:b``,
    ``+src:b``, ``:b``, ``refs/heads/b``, ``HEAD``."""
    text = value[1:] if value.startswith("+") else value
    if ":" in text:
        destination = text.rsplit(":", 1)[1]
    else:
        destination = text
    destination = destination.strip()
    if not destination or destination.startswith("^"):
        return None
    return destination


def _is_ref(value: str, names) -> bool:
    return _is_hotfix(value) or any(
        _same_branch(value, name) or value == f"refs/heads/{name}"
        or (_CASE_FOLD and value.casefold() == f"refs/heads/{name}".casefold())
        for name in names
    )


def guarded_branch(project, name: str) -> bool:
    """Whether the branch name is a guarded one in ``project`` — its
    integration or release name, or a ``hotfix/<anything>`` branch
    (decision D4) — by the rule's own names and name test (rules-order D4).
    The one shared name of the judgement; the destructive rule reads it. A
    project of ``None`` is judged by the defaults."""
    names = _branch_names(project)
    if names is None:
        names = ("develop", "main")
    return _is_ref(name, names)


def _name(value: str) -> str:
    suffix = "refs/heads/"
    return value[len(suffix):] if value.startswith(suffix) else value


def _on(verb: str, current, names) -> str:
    return (
        f"git {verb} on {current}, a guarded branch ({_of(names)}), changes it "
        "outside the tool."
    )


def _pushed(branch, names) -> str:
    return f"git push writes {branch}, a guarded branch ({_of(names)})."


def _unknown_where(merge_argv) -> str:
    """The reason for a merge the parse cannot place: the command's words are
    the host module's table's (the finding D33-18)."""
    return (
        f"git {' '.join(merge_argv)} runs in a directory the parse cannot "
        "resolve; the guarded branches are not put at risk."
    )


def _of(names) -> str:
    return "guarded: " + ", ".join(names)


def _block(ctx, code: str, reason: str, fix_override: str | None = None):
    from ..hooks.model import Block

    fix = (
        "Run the git command by itself, plainly, from the story worktree; or "
        f"run the tool instead: vsdd {GOVERNED[0]} or vsdd {GOVERNED[1]}."
    )
    try:
        if ctx.row.name == "main":
            fix = _MAIN_FIX
    except Exception:
        pass  # an unreadable wall row is not the fix line's business
    return Block(code, reason, fix_override or fix)
