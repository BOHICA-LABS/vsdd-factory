"""The ``bash-destructive`` rule (plan wave-3 rules-bash 3.3;
[[rule:bash-destructive]]).

Carries over the old ``destructive-command-guard`` gate with its reason
codes, and measures a recursive delete's cost the way the design states it
(the finding P3OPS-25): build output is what git ignores, measured by one
``git ls-files`` child; the delete's own worktree is the one holding the
segment's place; only the tool removes a worktree directory. Each segment
of the walk of the command is judged; every distinct verdict is returned;
all else passes without a word (section 5.4).

The host-tool calls are read through the tables of
:mod:`vsdd.delivery.host` by :func:`vsdd.hooks.families.argv_match` — the
program is never named here (the finding D33-18).
"""

from __future__ import annotations

import os
from fnmatch import fnmatch
from pathlib import Path

from ..hooks import families as FM
from ..hooks import gitcmd
from ..hooks import shell
from ..hooks import writes as wr
from ..hooks.model import Block

__all__ = ["check", "SELFTEST_CASES"]

#: The exact fixes (3.3), one per family of codes.
FIX_RESTORE = "Restore named files: git restore <file>."
FIX_DELETE = "Delete named files: rm <file>. What git ignores may go whole."
FIX_WORKTREE = "Run it inside that worktree: cd <its directory> first."
FIX_TOOL = "Use the Edit or Write tool, or the vsdd command."
FIX_CHMOD = ("Change the mode of the named files; run a recursive chmod "
             "only after checking the tree.")
FIX_RCE = "Download to a file, read it, and only then run it."

_INTERPRETERS = frozenset({"python", "python3", "perl", "ruby", "node"})

#: One row per interpreter, what its own options read like (the ruling on
#: widen-rules-bash-r3-C2-6, held to each program's manual): its option
#: letters and its long names, each with one of six kinds of value —
#: ``none`` (no value), ``attached`` (the rest of its word, and never the
#: next word), ``required`` (the rest of its word, or else the next word),
#: ``digits`` (the digits of its own word, then the cluster goes on: perl's
#: ``-l`` and ``-0`` take octal digits and nothing else, ruby's ``-0``,
#: ``-W`` and ``-T`` their one level — perl's ``-d`` the same unless
#: ``t``, ``:`` or ``=`` opens its value, see :data:`_VALUE_TAILS`),
#: ``one`` (one character of its own word, and then the cluster goes on:
#: ruby's ``-K`` takes its version letter) or ``optional-program`` (node's
#: ``-p`` and ``--print``: the next word is their program only when it does
#: not begin with ``-``, and ``--print=X`` is print mode, the value
#: ignored) — and a ``program`` option
#: naming a program of its own, so the stage reads the pipe as data
#: wherever it stands: python from ``-c`` and ``-m``; perl from ``-e`` and
#: ``-E``; ruby from ``-e`` alone (its ``-E`` is a required option). AN
#: OPTION WORD THE TABLE DOES NOT HOLD BLOCKS: the stage is read as reading
#: its program from the pipe, whatever follows — an option an interpreter
#: gains, or one nobody listed, errs toward a refusal a person can read and
#: never toward a pass. node does not cluster its short options, and a
#: required value of node's never begins with ``-``; python, perl and ruby
#: read a one-dash word letter by letter, so ``-ne`` is ``-n`` and ``-e``
#: and ``-lane`` is four of them. ruby is not installed on this machine:
#: its rows rest on its manual.
_INTERPRETER_GRAMMAR = {
    "python": ({"W": "required", "X": "required",
                "B": "none", "u": "none", "E": "none", "I": "none",
                "s": "none", "S": "none", "O": "none", "q": "none",
                "b": "none", "P": "none", "R": "none", "v": "none",
                "d": "none", "x": "none",
                "c": "program", "m": "program"},
               {"--check-hash-based-pycs": "required"}, True),
    "python3": ({"W": "required", "X": "required",
                 "B": "none", "u": "none", "E": "none", "I": "none",
                 "s": "none", "S": "none", "O": "none", "q": "none",
                 "b": "none", "P": "none", "R": "none", "v": "none",
                 "d": "none", "x": "none",
                 "c": "program", "m": "program"},
                {"--check-hash-based-pycs": "required"}, True),
    "perl": ({"0": "digits", "l": "digits", "d": "digits",
              "i": "attached", "x": "attached", "C": "attached",
              "D": "attached", "M": "attached", "m": "attached",
              "F": "attached", "I": "required",
              "n": "none", "a": "none", "p": "none", "w": "none",
              "s": "none", "S": "none", "t": "none", "T": "none",
              "U": "none", "W": "none", "X": "none", "f": "none",
              "c": "none",
              "e": "program", "E": "program"},
             {}, True),
    "ruby": ({"0": "digits", "W": "digits", "T": "digits", "K": "one",
              "F": "attached", "x": "attached",
              "I": "required", "r": "required", "C": "required",
              "E": "required",
              "n": "none", "p": "none", "a": "none", "l": "none",
              "s": "none", "S": "none", "w": "none", "v": "none",
              "d": "none", "c": "none",
              "e": "program"},
             {"--encoding": "required"}, True),
    "node": ({"r": "required", "C": "required",
              "e": "optional-program", "p": "optional-program"},
             {"--require": "required", "--conditions": "required",
              "--import": "required", "--loader": "required",
              "--env-file": "required", "--env-file-if-exists": "required",
              "--input-type": "required", "--experimental-loader": "required",
              "--title": "required", "--redirect-warnings": "required",
              "--inspect-port": "required", "--unhandled-rejections": "required",
              "--disable-warning": "required", "--icu-data-dir": "required",
              "--config-file": "required", "--max-old-space-size": "required",
              "--stack-size": "required",
              "--eval": "optional-program", "--print": "optional-program",
              "--no-warnings": "none", "--enable-source-maps": "none",
              "--experimental-vm-modules": "none",
              "--trace-warnings": "none", "--no-deprecation": "none",
              "--expose-gc": "none", "--preserve-symlinks": "none",
              "--experimental-strip-types": "none"},
             False),
}

#: The letters of ``digits`` whose value does not open with a digit (the
#: manuals'): the rest of perl's ``-d`` word is its debugger module when
#: ``t``, ``:`` or ``=`` opens it, and the cluster goes on otherwise, and
#: the rest of ruby's ``-W`` word is its category when ``:`` opens it (its
#: level is a digit).
_VALUE_TAILS = {"perl": {"d": "t:="}, "ruby": {"W": ":"}}

#: The programs a download's output reaches when it is run as commands: the
#: shell readers, the interpreters, and the shell builtins that take a
#: script (the finding WR-rules-bash-17: ``python3 <(curl …)``, ``source
#: <(curl …)``, ``. <(curl …)``).
_SHELL_FEEDERS = shell.HEREDOC_SHELL_READERS | _INTERPRETERS \
    | frozenset({"source", "."})

_DOWNLOADERS = frozenset({"curl", "wget", "fetch"})

#: The programs that read a here-document body as commands whatever the
#: opener quoted — the shell readers and the shell builtins that take a
#: script from the standard input (the finding co-final-product-292-C1-2).
#: An interpreter with a quoted here-document holds data: no expansion runs
#: on its body.
_SHELL_PROGRAM_READERS = shell.HEREDOC_SHELL_READERS | frozenset({"source",
                                                                  "."})

_REDIRECT_CLOBBERS = frozenset({">", ">|", "&>"})

#: The ``rm`` operand spellings of the catastrophic forms (step 1).
_SPOT_SPELLINGS = frozenset({
    "/", "/*", "~", "~/", "$HOME", "$HOME/", "${HOME}", "*", ".*",
})

_CAP = 2000

_MEASURE_ARGS = ("-z", "--cached", "--others", "--exclude-standard")

SELFTEST_CASES = (
    {
        "code": "git_stash_discard",
        "payload": {
            "hook_event_name": "PreToolUse",
            "tool_name": "Bash",
            "tool_input": {"command": "git stash drop"},
        },
    },
)


def check(ctx, cfg):
    """Every segment of the walk held to the rule's checks; the list of
    distinct verdicts, or ``None``. Never raises on a segment: a segment the
    readers cannot read passes — the rule blocks what it reads."""
    if ctx.tool != "Bash":
        return None
    command = ctx.command
    if command is None:
        return None
    _held_bodies_start(command)
    try:
        environment_git = _environment_sets_git_dir(command)
        verdicts: list[Block] = []
        seen = set()
        for segment in shell.walk(command.segments):
            for verdict in _segment(ctx, cfg, segment, environment_git):
                key = (verdict.code, verdict.reason)
                if key in seen:
                    continue
                seen.add(key)
                verdicts.append(verdict)
        for verdict in _pipe_blocks(command):
            key = (verdict.code, verdict.reason)
            if key not in seen:
                seen.add(key)
                verdicts.append(verdict)
        if _WALK_SPENT:
            # the bound of the walk was met (the ruling (P3) of the pass
            # co-final-product-530-r2): the text is refused with the
            # bound's own sentence, which says why and what to type
            # instead, and the rule's plain sentence stands aside
            verdicts = [verdict for verdict in verdicts
                        if verdict.reason != _RCE_BLOCK_TEXT]
            verdicts.append(_walk_bound_block())
    finally:
        # no state outlives the call, a raised error among them (the ruling
        # (Z4) of the pass co-final-product-292-r2): the tables die with
        # :func:`check` whatever way it goes out
        _held_bodies_end()
    return verdicts or None


def _environment_sets_git_dir(command) -> bool:
    """Whether any segment of the command sets GIT_DIR or GIT_WORK_TREE —
    part of the spike exemption E (3.3)."""
    for segment in shell.walk(command.segments):
        for name, _value in segment.assignments:
            if name.upper() in ("GIT_DIR", "GIT_WORK_TREE"):
                return True
    return False


def _project_of(ctx, where: str):
    # No handler: a project that cannot be read raises, and the runner
    # fails closed with rule_error (the finding WR-rules-bash-22 — a check
    # that passes when it cannot measure is a silent hole).
    return ctx.project_at(where) if where else None


# --- one segment -------------------------------------------------------------------


def _segment(ctx, cfg, seg, environment_git: bool):
    call = gitcmd.read(seg)
    found: list[Block] = []
    if call is not None:
        found.extend(_discard_blocks(ctx, seg, call, environment_git))
        found.extend(_history_blocks(ctx, seg, call))
    found.extend(_host_blocks(ctx, seg, cfg))
    found.extend(_state_target_blocks(ctx, seg, call))
    found.extend(_recursive_blocks(ctx, seg, call))
    found.extend(_command_string_delete_blocks(ctx, seg))
    return found


# --- the git codes -----------------------------------------------------------------

_SPIKE_CODES = ("git_reset_hard", "git_clean_force", "git_checkout_dot",
                "git_restore_dot", "git_stash_discard")


def _discard_blocks(ctx, seg, call, environment_git: bool):
    """The discard codes (F1): ``reset --hard``, a forced ``clean``, a
    checkout or restore of the whole tree, a stash thrown away — never when
    the exemption E holds (3.3)."""
    code = _discard_code(call)
    if code is None:
        return []
    if _spike_exempt(ctx, seg, call, environment_git):
        return []
    return [_block(code, _DISCARD_REASONS[code])]


_DISCARD_REASONS = {
    "git_reset_hard": "git reset --hard throws away the worktree's changes.",
    "git_clean_force": "git clean -f deletes what git does not ignore.",
    "git_checkout_dot": "git checkout . throws away every change in the tree.",
    "git_restore_dot": "git restore . throws away every change in the tree.",
    "git_stash_discard": "git stash throws away the stashed work.",
}


def _discard_code(call):
    verb = call.verb
    rest = list(call.rest)
    if verb == "reset":
        return "git_reset_hard" if "--hard" in rest else None
    if verb == "clean":
        return "git_clean_force" if _forced(rest, allow_dry_run=True) else None
    if verb in ("checkout", "restore"):
        spot = _spot_word(call)
        if not spot:
            return None
        if verb == "restore" and _unstaging_only(rest):
            return None  # unstaging destroys nothing (decision D6)
        return "git_checkout_dot" if verb == "checkout" else "git_restore_dot"
    if verb == "stash":
        if call.operands and call.operands[0] in ("drop", "clear"):
            return "git_stash_discard"
    return None


def _spike_exempt(ctx, seg, call, environment_git: bool) -> bool:
    """The exemption E (3.3): the segment sits in a spike, no git directory
    or work tree is named, and no segment of the command sets GIT_DIR or
    GIT_WORK_TREE."""
    if not seg.where or not ctx.spike_at(seg.where):
        return False
    if call.git_dir is not None:
        return False
    words = list(call.rest) + list(call.globals)
    if any(word == "--work-tree" or word.startswith("--work-tree=")
           for word in words):
        return False
    return not environment_git


def _unstaging_only(rest) -> bool:
    """Whether a ``git restore`` of ``.`` unstages without restoring: a
    staged reading with no worktree one (decision D6). The worktree is
    restored when ``--worktree`` stands, or when ``-W`` does — apart, hugged
    or in a cluster (``-SW``, ``-WS``, the finding WR-rules-bash-C1-2: on
    git 2.50.1 ``git restore -SW .`` discards the worktree's changes too)."""
    staged = "--staged" in rest
    worktree = "--worktree" in rest
    for word in rest:
        if not word.startswith("-") or word.startswith("--") or len(word) == 1:
            continue
        letters = word[1:]
        if "S" in letters:
            staged = True
        if "W" in letters:
            worktree = True
    return staged and not worktree


def _forced(rest, allow_dry_run: bool) -> bool:
    """Whether the option words carry a forcing form; a dry run (``-n``,
    ``--dry-run``) leaves the pass (3.3)."""
    dry = "--dry-run" in rest
    forced = "--force" in rest
    for word in rest:
        if not word.startswith("-") or word.startswith("--") or len(word) == 1:
            continue
        letters = word[1:]
        if "f" in letters:
            forced = True
        if "n" in letters:
            dry = True
    return forced and not (allow_dry_run and dry)


def _spot_word(call) -> str:
    for operand in call.operands:
        if operand in (".", "./", "*", ":/"):
            return operand
    return ""


def _history_blocks(ctx, seg, call):
    """The history codes: a guarded branch deleted, a history rewritten, a
    reflog or its objects expired, a worktree forced away (3.3)."""
    verb = call.verb
    rest = list(call.rest)
    if verb == "branch" and _drops_branch(rest):
        for operand in call.operands:
            if _guarded(ctx, seg, operand):
                return [_block(
                    "git_branch_d_protected",
                    f"git branch deletes {operand}, a guarded branch.",
                )]
        return []
    if verb in ("filter-branch", "filter-repo"):
        return [_block("git_filter_history", f"git {verb} rewrites history in place.")]
    if verb == "reflog" and call.operands and call.operands[0] == "expire":
        if _expires(call):
            return [_block(
                "git_reflog_expire",
                "git reflog expire drops the record of the history's changes.",
            )]
        return []
    if verb == "gc" and _prunes(call):
        return [_block(
            "git_gc_prune_now",
            "git gc --prune drops unreachable objects at once.",
        )]
    if verb == "worktree" and call.operands and call.operands[0] == "remove" \
            and _forced(rest, allow_dry_run=False):
        return [_block(
            "git_worktree_force",
            "git worktree remove --force deletes a worktree's uncommitted "
            "work; only the tool removes a worktree.",
        )]
    return []


def _drops_branch(rest) -> bool:
    """A guarded branch is dropped when a cluster carries ``D``, or when a
    delete (``-d``, ``--delete``) meets a force (``-f``, ``--force``) — read
    by cluster, not by whole word (the finding WR-rules-bash-7: ``-df``,
    ``-d -f``; ``--delete`` alone is ``-d``, no ``-D``)."""
    strong = False
    soft = False
    forced = "--force" in rest
    for word in rest:
        if not word.startswith("-") or word.startswith("--") or len(word) == 1:
            continue
        letters = word[1:]
        strong = strong or "D" in letters
        soft = soft or "d" in letters
        forced = forced or "f" in letters
    soft = soft or "--delete" in rest
    return strong or (soft and forced)


def _expires(call) -> bool:
    words = list(call.rest)
    for index, word in enumerate(words):
        for option in ("--expire", "--expire-unreachable"):
            if word == option and index + 1 < len(words) \
                    and words[index + 1] in ("now", "all"):
                return True
            if word.startswith(f"{option}=") \
                    and word.partition("=")[2] in ("now", "all"):
                return True
    return False


def _prunes(call) -> bool:
    """``--prune=now`` and ``--prune=all`` drop unreachable objects at once;
    a bare ``--prune`` keeps the grace period and passes (the finding
    WR-rules-bash-17: no over-block)."""
    for word in call.rest:
        if word in ("--prune=now", "--prune=all"):
            return True
    return False


def _guarded(ctx, seg, name: str) -> bool:
    """Whether the branch name is one [[rule:merge-guard]] guards, by its
    own names and name test (rules-order D4): the one home."""
    from . import merge_guard as mg

    if not name or name.startswith("-"):
        return False
    project = _project_of(ctx, seg.where)
    return mg.guarded_branch(project, name)


# --- the host tool's codes -----------------------------------------------------------


def _host_blocks(ctx, seg, cfg):
    """The host-tool delete and close calls (3.3), by the host module's
    table: the row's value is the code; ``gh_pr_close`` passes when the
    project's ``allow_pr_close`` is true."""
    code = FM.argv_match(FM.host().DESTRUCTIVE_ARGV, seg)
    if code is None:
        return []
    if code == "gh_pr_close":
        options = getattr(cfg, "options", None)
        if isinstance(options, dict) and options.get("allow_pr_close") is True:
            return []
    return [_block(code, "the host tool's call deletes or closes "
                        "irreversibly.", None)]


# --- the pipe ------------------------------------------------------------------------


def _pipe_blocks(command):
    """``rce_pipe_to_shell``: in one run of ``|``-joined segments a
    downloader stands before a shell or an interpreter (3.3). Each walk
    level is judged with its own run of segments — a pipe inside
    ``sh -c '...'`` is the shell's own (the finding WR-rules-bash-17) — and
    a process substitution a shell reader takes its input from is the
    download run as a command. Plan 5.4's change of approach: the text of
    every command string a shell runs is scanned too, even where the inner
    reading is opaque. A stage whose program is itself a command
    substitution that runs a downloader blocks by its program word, at the
    top level and in an interior the walk reads (the finding ORCH-1749).
    The one home of what the top level asks of a command: a command string
    the parse reads is asked by this function itself, one level deeper —
    its commands' program word on the line the top level's is asked by, its
    pipes, and the command strings its commands run, an eval's joined words
    among them — and so is every command string inside it, down to the
    bound of the walk, past which the text is refused with the bound's own
    sentence, never passed (the ruling (P3) of the pass
    co-final-product-530-r2)."""
    found: list[Block] = []
    found.extend(_walk_pipe_levels(command.segments))
    found.extend(_program_blocks(command.segments))
    for segment in shell.walk(command.segments):
        for text in _command_strings(segment):
            block = _walked_block(text)
            if block is not None:
                found.append(block)
                break
    return found


def _walked_block(text: str) -> Block | None:
    """A command string of the walk asked what the top level asks of it,
    once a call at each depth it stands at — the walk's own table holds the
    answer and dies with the call (the ruling (P3) of the pass
    co-final-product-530-r2). A string
    over the bound is refused before the reader parses it, and the bound's
    own sentence joins the verdicts at :func:`check`; a string that runs a
    download answers the rule's plain block; a string that runs nothing
    answers ``None``."""
    if not _string_feeds(text):
        return None
    return _block("rce_pipe_to_shell", _RCE_BLOCK_TEXT)


def _command_strings(segment) -> list[str]:
    """The command strings a segment's program runs: the reader's own
    (:func:`vsdd.hooks.gitcmd.command_strings`) and, for an ``eval``, its
    words joined — the command string the shell evaluates there, whose
    substitutions the scanner reads as ``bash -c``'s are (the finding
    co-final-product-4-C2-2: ``eval "$(curl …)"`` as
    ``bash -c "$(curl …)"``)."""
    found = gitcmd.command_strings(segment)
    if os.path.basename(segment.program or "") == "eval" and segment.args:
        found.append(" ".join(segment.args))
    return found


def _unseen_blocks(segments) -> list[Block]:
    """What an interior the reader left unread answers as the same command
    typed alone (the finding ORCH-2853), beside its walk: the program word
    of every stage, and the command strings its commands run, each through
    :func:`_walked_block` -- the walk of its pipes is the walk's own next
    level, where the descent hands the interior's segments. The walk's own
    bound of eight depths and 100,000 characters holds as it stands."""
    found: list[Block] = []
    found.extend(_program_blocks(segments))
    for segment in shell.walk(segments):
        for text in _command_strings(segment):
            block = _walked_block(text)
            if block is not None:
                found.append(block)
                break
    return found


def _typed_blocks(command) -> list[Block]:
    """The battery of a command typed alone, asked of an interior the walk
    reads as typed (the finding ORCH-2853): the walk of its pipes with the
    program words and the command strings of :func:`_unseen_blocks`, and a
    shell's own here-document among what the reader's parse of the interior
    gives -- the rule pairs the interior's bodies from the text of the very
    command the function is handed, by the reader's own cut of that text
    alone (the pool of the whole command is neither read nor popped here),
    with the block and the sentence the rule gives today."""
    found: list[Block] = []
    found.extend(_unseen_blocks(command.segments))
    text = command.text or ""
    if "<<" not in text:
        return found
    # the interior's own pairing: the bodies are cut from the text of the
    # command the function is handed and from nothing else -- a
    # here-document is paired from that interior's own text alone
    pending = shell._cut_heredocs(text)[1]
    for segment in shell.walk(command.segments):
        if os.path.basename(segment.program or "") not in _SHELL_FEEDERS:
            continue
        for position, redirect in enumerate(segment.redirects):
            if redirect.op not in ("<<", "<<-"):
                continue
            _name, body, _quoted = shell._take_body(pending, redirect.target)
            # the ruling's own subject: a download piped into a shell, as
            # :func:`_text_feeds reads it from the body alone -- a body that
            # downloads to a file and pipes into no shell is data here, as
            # it is typed alone
            if body and _text_feeds(body):
                found.append(_block("rce_pipe_to_shell", _RCE_BLOCK_TEXT))
    return found


def _walk_pipe_levels(segments):
    """The blocks of every pipeline level the parser reads: each level's own
    run of segments, then what its segments run inside them. A parenthesised
    subshell's commands are among them: the parser reads them from the
    subshell segment's text, and hands them over as ``inner`` only when
    nothing inside was left unread — an opaque segment there (a bare
    ``sh``, a ``sh -c '...'``) leaves ``inner`` ``None``, so the descent
    parses the segment's text as one more level, exactly as a brace group's
    pipeline is judged (the finding ORCH-157). The one inert segment a
    parse fault leaves — opaque, no program, the whole command its text —
    is judged by :func:`_text_feeds`, which needs no parse (the finding
    widen-rules-bash-r3-C2-3)."""
    found: list[Block] = []
    level = list(segments)
    judged: set[str] = set()
    while level:
        found.extend(_pipe_level_blocks(level))
        following = []
        for segment in level:
            if segment.inner is not None:
                following.extend(segment.inner)
                continue
            # a substitution's commands ride ``inner`` when the parse read
            # them whole; an unread one (a pipe-fed shell among them) is
            # descended here, from the spans of the segment's own words and
            # assignment values, exactly as a subshell's text is (the
            # finding widen-rules-bash-r4-C1-2: echo $(curl -s URL | sh))
            for text in _substitution_texts(segment):
                if text in judged:
                    continue
                judged.add(text)
                deeper = shell.parse(text, segment.where or "")
                # a substitution's interior takes no here-document from this
                # rule: inside a substitution that judgement rests on the
                # merge guard alone, so the descent asks only the program
                # words and the command strings (the finding ORCH-2853)
                found.extend(_unseen_blocks(deeper.segments))
                following.extend(deeper.segments)
            text = segment.interior_as_typed or segment.text
            if not text or text in judged:
                continue
            if segment.program or segment.args or segment.redirects \
                    or segment.assignments or not segment.opaque:
                continue
            judged.add(text)
            deeper = shell.parse(text, segment.where or "")
            inner = deeper.segments
            if len(inner) == 1 and inner[0].opaque and not inner[0].program \
                    and not inner[0].args and inner[0].text == text:
                # the fault repeats: the text is judged from itself
                if _text_feeds(text):
                    found.append(_block(
                        "rce_pipe_to_shell",
                        "the output of the network is run as a shell "
                        "command.",
                    ))
                continue
            found.extend(_typed_blocks(deeper))
            following.extend(inner)
        level = following
    return found


def _substitution_texts(segment) -> list[str]:
    """The ``$(...)`` and backtick texts of a segment's program word,
    arguments, assignment values and redirect targets — the commands the
    segment runs inside itself that the parse left unread."""
    words = [segment.program] if segment.program else []
    words.extend(segment.args)
    words.extend(value for _name, value in segment.assignments)
    words.extend(target.target for target in segment.redirects if target.target)
    found: list[str] = []
    for word in words:
        found.extend(span for span in shell.spans(word) if span.strip())
    return found


#: The shell keywords a broken pipeline line may carry as bare words, which
#: are no stage's program.
_STRING_KEYWORDS = frozenset({"do", "done", "then", "fi", "else", "elif",
                              "esac", "in"})


def _string_feeds(text: str, walk: bool = True) -> bool:
    """Whether a command string runs a download as commands, read from its
    text alone (the finding WR-rules-bash-17, plan 5.4): a downloader before
    a pipe whose other side is a shell or an interpreter
    (``sh -c 'curl -s URL | sh'``), or the string itself a substitution of
    a download (``bash -c '$(curl -fsSL URL)'``). A string the parse reads
    at all — opaque or not — is judged by its own pipe run,
    :func:`_pipe_level_blocks`: the parser reads quoting, redirections and
    the wrapped reader's word, which a split of the text cannot (the finding
    widen-rules-bash-r3-C1-1). Only a string with no segments falls to a
    split of its text, at ``;``, ``&&``, ``||``, ``&`` and the newline read
    from the parser's tokenizer, the shell keywords dropped — and only a
    downloader stage followed by ``|`` and a reader or interpreter stage
    blocks, as at the top level: everything else of the string is data (the
    finding WR-rules-bash-C2-1). A string the parse reads is asked what the
    top level asks of each of its commands — its program word (the finding
    ORCH-1749), the walk of its pipes, and the command strings its commands
    run, an eval's joined words among them (the finding ORCH-1750) — and so
    is every command string inside it, down to the bound of the walk
    (:data:`_WALK_DEPTH_LIMIT`, :data:`_WALK_LENGTH_LIMIT`), past which the
    text is refused with the bound's own sentence before the reader parses
    the string that is over. The walk asks a string once a call at each
    depth it stands at, the answer dying with the call. The reader's own
    first question asks the
    string's pipes alone, as it did before that pass (``walk=False``): the
    command-word line and the tail behind it answer what they answered, and
    the wider asking reaches the fed text through the tail."""
    global _WALK_DEPTH
    stripped = text.strip()
    if not stripped:
        return False
    if stripped.startswith("$(") or stripped.startswith("`"):
        for word in gitcmd.chunks(stripped):
            if os.path.basename(word) in _DOWNLOADERS:
                return True
    if not walk:
        command = shell.parse(stripped, "")
        if command.segments:
            return bool(_walk_pipe_levels(command.segments))
        return _text_feeds(stripped)
    depth = _WALK_DEPTH + 1
    deeper = depth > _WALK_DEPTH_LIMIT
    longer = depth > 1 and len(stripped) > _WALK_LENGTH_LIMIT
    if deeper or longer:
        global _WALK_SPENT
        _WALK_ASKED[text, depth] = True
        _WALK_SPENT = True
        return True
    if (text, depth) in _WALK_ASKED:
        return _WALK_ASKED[text, depth]
    command = shell.parse(stripped, "")
    if command.segments:
        _WALK_DEPTH = depth
        try:
            answer = bool(_pipe_blocks(command))
        finally:
            _WALK_DEPTH -= 1
        _WALK_ASKED[text, depth] = answer
        return answer
    return _text_feeds(stripped)


def _text_feeds(text: str) -> bool:
    """The pipelines of a string the parse gives no segments for: tokenised
    by the parser's own lexer (the finding widen-rules-bash-r3-C1-1), so a
    quoted ``&`` and a redirected stream split no pipe, and only a
    downloader stage before ``|`` and a reader or interpreter stage after it
    blocks. A word's own text is spread into its words at ``|`` and the
    blanks, for a quoted command string whose pipeline the faulted parse
    left inside one word (the finding widen-rules-bash-r3-C2-3)."""
    pipelines: list[list[list[str]]] = []
    stage: list[str] = []
    pipeline: list[list[str]] = []
    for kind, value in shell._lex(text):
        if kind == "word":
            if value.text not in _STRING_KEYWORDS:
                parts = value.text.split("|")
                stage.extend(parts[0].split())
                for part in parts[1:]:
                    # a pipe a quoted word carries is a pipe of the command
                    # string when the shell runs it
                    pipeline.append(stage)
                    stage = part.split()
            continue
        if value == "|":
            pipeline.append(stage)
            stage = []
            continue
        if stage or pipeline:
            pipeline.append(stage)
            pipelines.append(pipeline)
            stage, pipeline = [], []
    if stage or pipeline:
        pipeline.append(stage)
        pipelines.append(pipeline)
    for stages in pipelines:
        for position in range(len(stages) - 1):
            before = [word for earlier in stages[:position + 1]
                      for word in earlier]
            after = stages[position + 1]
            if not before or not after:
                continue
            if any(os.path.basename(word) in _DOWNLOADERS for word in before) \
                    and os.path.basename(after[0]) in _SHELL_FEEDERS:
                return True
    return False


#: The shell strings a stage's own program is judged against below, said
#: once: the block the pipe walk answers wherever the download is run.
_RCE_BLOCK_TEXT = "the output of the network is run as a shell command."

#: The bound of the walk into command strings (the ruling (P3) of the pass
#: co-final-product-530-r2), one rule with two figures, each said once, by
#: name: a command string inside a command string is asked while it stands
#: at most eight deep and is at most 100,000 characters long. A text nested
#: deeper or longer is refused, before the reader parses the string that is
#: over, with the bound's own sentence (:func:`_walk_bound_block`), never
#: passed, and the walk reads no string it will not ask.
_WALK_DEPTH_LIMIT = 8
_WALK_LENGTH_LIMIT = 100000

#: The walk's own state for one call of :func:`check` (the ruling (P3) of
#: the pass co-final-product-530-r2), reset with the pairing's tables at
#: the call's start and at its end, a raised error among them: the depth
#: the walk stands at — how many command strings enclose the command being
#: judged — the strings asked and their answers, and the mark that the
#: bound was met. The resting values serve a reading made without
#: :func:`check`, as the pairing's own tables do.
_WALK_DEPTH = 0
_WALK_ASKED: dict = {}
_WALK_SPENT = False


def _walk_bound_block() -> Block:
    """The bound's own block: why, the two figures, and what to type
    instead (the ruling (P3) of the pass co-final-product-530-r2)."""
    return _block("rce_pipe_to_shell", (
        "command strings stand deeper inside each other, or one inside "
        "another is longer, than this rule reads (at most "
        f"{_WALK_DEPTH_LIMIT} deep, at most {_WALK_LENGTH_LIMIT:,} "
        "characters): what stands there was not judged. Write the "
        "commands into a script file and run that file, or type them "
        "with fewer levels."))


def _pipe_level_blocks(segments):
    """One level of the pipe walk, each run of ``|``-joined stages judged
    with the stage before it. A stage that is a group or a parenthesised
    subshell is read as a level by this same walk, a subshell's inner level
    as ever (the one loop of the ruling on widen-rules-bash-r5-C2-1): the
    members' blocks are the stage's, and the stage carries the members'
    level's own end state — so a ``tee`` keeps it and ``{ curl …;
    echo a; }`` is one stage, its members read within their runs — and it
    is a reader when any inner segment that reads the group's standard
    input runs the pipe as a program, the incoming carry given to those
    members alone (the ruling on widen-rules-bash-r4-C2-3). A group stage
    the reader cannot read passes, as every unread segment of this rule
    does. The parser flattens a brace group into its members and one
    closing ``}`` segment, so a flattened group is read as one stage, from
    the member whose text begins with ``{`` to its closing ``}``."""
    found: list[Block] = []
    _level_blocks(segments, found)
    return found


def _level_blocks(segments, found, incoming=False,
                  inherited=frozenset(), head=False) -> bool:
    """The one loop over a level's segments, its blocks appended to
    ``found``; the answer is the level's own carry at its end — whether a
    run of the level ended with a download still in play, which is what a
    group stage carries to the stage after it. ``carry`` is the pipe of the
    current run: a downloader sets it, a stage that runs the pipe as a
    program takes it and blocks, any other stage leaves it as it stands,
    and a run boundary folds it into the level's carry, for every run's
    output is the group's output. A run of a group's members starts with
    the incoming carry — the download the group's own standard input
    brings, standing before the group — when that run's first member reads
    the group's standard input (:func:`_stdin_elsewhere` says when it does
    not): a pass-through member then carries the download to the group's
    end carry, and a shell member blocks on the same line a top-level stage
    blocks, so the group's check is this loop's own, stated once (the
    ruling on widen-rules-bash-r5-C2-1). A stage that follows a reader
    whose redirect is the empty-target ``<`` of a process substitution is
    the download that reader takes through ``<(...)``: after a shell feeder
    it blocks, for the reader runs the download, and after a reader that is
    no shell feeder (``cat``, ``paste``) the carry is set only when the
    substitution's own level ends with the download in play — a reader of a
    substitution that holds no download carries nothing (the finding
    widen-rules-bash-r6-C1-3); both judgements read the substitution by its
    own level's end carry, so a download carried through a nested reader or
    a group holds at the shell feeder too (the finding
    widen-rules-bash-r6-C2-2). A compound command that stands as a pipe
    stage — ``if``, ``while``, ``until``, ``for`` or ``case``, bare or
    inside a group — is read as a flattened group is, by one call of this
    same walk: the carry standing before its head seeds every run inside
    it, and the compound's end carry is what the stage after its closer
    reads (the findings co-final-product-4-C1-1 and co-final-product-4-C2-1);
    where the flattening hides the head, a ``case`` body read as its own
    command is a reading the Limit names. ``eval`` standing as the stage is
    read as the command it evaluates: with a download in play its words'
    command substitution — any ``$(…)`` or backtick — or a parameter
    expansion runs the pipe (the finding widen-rules-bash-r6-C2-4, its eval
    half co-final-product-4-C1-3), and the command string the words spell is
    judged as one more level of this same walk (the finding
    co-final-product-4-C2-2).
    The group the substitution feeds
    itself —
    the empty-target ``<`` stands on the group's closing ``}``, or on the
    empty carrier segment after a subshell — is such a reader too: the
    group blocks when the substitution's level carries a download and a
    member of the group runs the group's pipe (the finding
    widen-rules-bash-r6-C1-1). The duplications an enclosing level holds
    ride ``inherited`` and are united with the level's own — the group's
    own closing ``}``, its subshell carrier and its stage segment among
    them (the same finding). ``head`` marks the call a compound stage's own
    members walk, whose first segment opens no compound again."""

    carry = False
    carried = False
    previous_reader = False
    last_group = None
    last_group_end = -1
    # a member's `<&n` is read against the level's own duplications and the
    # ones every enclosing level holds — the group's own closing `}`, its
    # subshell carrier and its stage segment among them (the finding
    # widen-rules-bash-r6-C1-1)
    duplicated = _duplicated_descriptors(segments) | inherited
    index = 0
    count = len(segments)
    while index < count:
        segment = segments[index]
        stepped = _brace_members(segments, index)
        compounded = False
        if stepped is None and (index > 0 or not head):
            # a compound's own members open no compound at their head again
            if not _is_subshell(segment):
                stepped = _compound_members(segments, index)
                compounded = stepped is not None
        if stepped is None:
            members = None if not _is_subshell(segment) else segment.inner
            after = index + 1
        else:
            members, after = stepped
        program = os.path.basename(segment.program) if segment.program else ""
        # whether the reseed guard kept the stage's carry here: the head it
        # keeps that carry at (a flattened ``case``'s unread head) carries
        # it into the compound it opens (the finding
        # co-final-product-10-C2-1)
        kept = False
        if index == 0:
            # the level's first member: its joiner may be the outer pipe's
            # own (a flattened brace member keeps the `|` it was read as a
            # stage of), so the run's seed does not wait for a boundary
            carry = incoming and not _stdin_elsewhere(segment, duplicated)
        elif segment.joiner != "|" and program != "}" \
                and not _redirect_carrier(segment):
            carried = carried or carry
            # the run starts with the incoming carry when its first member
            # reads the group's standard input (the ruling on
            # widen-rules-bash-r5-C2-1): the carry a run leaves never
            # outlives the run (the finding co-final-product-4-C1-1)
            reseed = True
            if segment.joiner == "" and index > 0:
                left = segments[index - 1]
                if left.opaque and not left.program \
                        and left.inner is None and left.joiner == "|":
                    # the flattening left the compound's head unread — a
                    # ``case`` it keeps as one opaque word joined by the
                    # pipe — and the member that follows it is the same
                    # stage: it keeps the stage's carry (the same finding;
                    # the flattening is hooks/shell.py's, outside the file)
                    reseed = False
                    kept = True
            if reseed:
                carry = incoming and not _stdin_elsewhere(segment, duplicated)
        if members is None:
            judged = None
            if program in _DOWNLOADERS:
                carry = True
            elif _reader_stdin_download(program, segment):
                # a reader that is no shell feeder — a cat — passes an
                # unquoted here-document of its own through, its
                # substitution's own output the stage after it reads (the
                # ruling (B1) of the close-out's round
                # co-final-product-292)
                carry = True
            elif carry and _runs_pipe_as_program(program, segment):
                found.append(_block("rce_pipe_to_shell", _RCE_BLOCK_TEXT))
                carry = False
            elif program == "eval" and segment.args:
                # eval's own words are the command string the shell
                # evaluates at this stage (the findings
                # co-final-product-4-C1-3 and co-final-product-4-C2-2): with
                # the download in play, a command substitution among them —
                # any $(…) or backtick — or a parameter expansion runs the
                # pipe; what the parse can read of the string is judged as
                # one more level, the stage's carry its incoming (eval's own
                # duplications ride the level's inherited ones — the finding
                # co-final-product-10-C1-3)
                if carry and _eval_substitution(segment):
                    found.append(_block("rce_pipe_to_shell", _RCE_BLOCK_TEXT))
                    carry = False
                else:
                    text = " ".join(segment.args)
                    deeper = shell.parse(text, segment.where or "")
                    if deeper.segments \
                            and not _reads_as_itself(deeper.segments, text):
                        members = list(deeper.segments)
                        carry = _level_blocks(members, found, incoming=carry,
                                              inherited=duplicated, head=True)
                        # every stage of the evaluated command that reads
                        # eval's own standard input is the reader a
                        # following ``<(...)`` names — a shell feeder among
                        # them runs the download; a stage that reads it as
                        # data (``jq``, ``paste``) runs nothing, and a
                        # stage whose own standard input comes from
                        # elsewhere does not read it at all — and eval's
                        # word is no reader at all (the finding
                        # co-final-product-10-C1-2, its repair
                        # co-final-product-10-C2-2)
                        judged = any(os.path.basename(member.program or "")
                                     in _SHELL_FEEDERS for member in members
                                     if not _stdin_elsewhere(member,
                                                             duplicated))
            elif program in _SHELL_FEEDERS and _substitution_download(segment):
                found.append(_block("rce_pipe_to_shell", _RCE_BLOCK_TEXT))
            elif not program and previous_reader and _inner_downloads(segment):
                found.append(_block("rce_pipe_to_shell", _RCE_BLOCK_TEXT))
            elif carry and not program and segment.inner is None \
                    and segment.opaque and segment.text:
                # A stage the reader cannot read past — the parser left a
                # subshell's interior unread (a duplication the inner reader
                # holds out, the finding widen-rules-bash-r6-C1-1). Its text
                # is one more level, the incoming carry given to it, and its
                # end carry is what the stage carries to the stage after it.
                # A text that reads as itself — the parse gives the same
                # single opaque segment back, the fault repeated (the lone
                # `{` opener a brace group whose first member is a subshell
                # stands before, the finding widen-rules-bash-r6-C2-1) — is
                # an unread segment and no stage: the carry stands.
                deeper = shell.parse(segment.text, segment.where or "")
                inner = deeper.segments
                if not _reads_as_itself(inner, segment.text):
                    carry = _level_blocks(inner, found, incoming=True,
                                          inherited=duplicated)
            previous_reader = judged if judged is not None \
                else program in _SHELL_FEEDERS
        else:
            if compounded:
                # A compound command that stands as a pipe stage is read as
                # a flattened group is: one call of this same walk. Its
                # runs are seeded from the carry standing before the head
                # when the head joins the stage before it by the pipe, and
                # at the one head the reseed guard keeps the stage's carry
                # at (a flattened ``case``'s unread head); every other head
                # — at the level's own head or met at a run boundary, under
                # any joiner and however bare its condition — carries no
                # download, and its own standard-input redirect belongs to
                # the condition command alone, so there the level's
                # incoming seeds the runs (the findings
                # co-final-product-10-C1-1 and co-final-product-10-C2-1, as
                # co-final-product-56-C1-1 reads them) — and the compound's
                # end carry — this call's own answer — is what the stage
                # after its closer reads (the finding
                # co-final-product-4-C2-1)
                # the compound's own standard-input redirect — the closer
                # its members end at — is the download a member runs (the
                # ruling (B1) of the close-out's round
                # co-final-product-292): the download stands before the
                # head, so every run inside it is seeded from it, however
                # the stage joins the level
                held_incoming = None
                if _group_stdin_download(segments, after) \
                        and _group_runs_pipe(members, duplicated):
                    held_incoming = incoming
                    incoming = True
                    carry = True
                carry = _level_blocks(
                    members, found,
                    incoming=carry
                    if kept or (index > 0 and segment.joiner == "|")
                    else incoming,
                    inherited=duplicated, head=True)
                if held_incoming is not None:
                    incoming = held_incoming
                previous_reader = False
                index = after
                continue
            # A group whose output the reader before it takes through
            # ``<(...)`` feeds that reader's own input, never the pipe: the
            # download is data to the reader, and the group is no stage of
            # the pipe (the finding WR-rules-bash-17). Any other group is
            # one stage: its members are read as a level by the same walk,
            # the incoming carry given to the runs whose first member reads
            # the group's standard input, and what the group carries to the
            # stage after it is that level's own end carry (the ruling on
            # widen-rules-bash-r5-C2-1).
            fed = index > 0 and any(
                red.op == "<" and not red.target
                for red in segments[index - 1].redirects)
            if fed:
                at = index - 1
                if _carrier_segment(segments[at]):
                    at -= 1
                reader_group = None
                reader_deeper = None
                if last_group is not None and at == last_group_end - 1:
                    reader_group = last_group
                elif segments[at].opaque and not segments[at].program \
                        and segments[at].inner is None and segments[at].text:
                    reader_deeper = segments[at].text
                if previous_reader and _inner_downloads(segment):
                    found.append(_block("rce_pipe_to_shell", _RCE_BLOCK_TEXT))
                elif not previous_reader:
                    # the reader here is the group itself where the
                    # substitution follows the group's own stdin redirect,
                    # a cat or a paste elsewhere: its output carries the
                    # substitution's own level end carry, no more (the
                    # findings widen-rules-bash-r6-C1-3 and -C1-1)
                    if _level_blocks(segment.inner or (), []):
                        carry = True
                    if reader_group is not None \
                            and _group_runs_pipe(reader_group, duplicated):
                        found.append(_block("rce_pipe_to_shell",
                                            _RCE_BLOCK_TEXT))
                    elif reader_deeper is not None:
                        # the reader is an interior the reader cannot read
                        # past: its text is one more level, the
                        # substitution given to it as its standard input
                        deeper = shell.parse(reader_deeper,
                                             segments[at].where or "")
                        _level_blocks(deeper.segments, found, incoming=True,
                                      inherited=duplicated)
            else:
                # the group's own standard-input redirect — the closing `}`,
                # the subshell's carrier — is the download a member runs
                # (the ruling (B1) of the close-out's round
                # co-final-product-292): the runs whose first member reads
                # the group's standard input are seeded from it
                if _group_stdin_download(segments, after) \
                        and _group_runs_pipe(members, duplicated):
                    carry = True
                carry = _level_blocks(members, found, incoming=carry,
                                      inherited=duplicated)
            last_group = members
            last_group_end = after
            previous_reader = False
        index = after
    return carried or carry


def _reads_as_itself(segments, text) -> bool:
    """Whether a re-read of ``text`` gives the same single opaque segment
    back — the one segment a parse fault leaves, no program, no arguments,
    the whole text its own (the guard :func:`_walk_pipe_levels` holds). The
    lone ``{`` opener a brace group whose first member is a subshell stands
    before is such a segment (the finding widen-rules-bash-r6-C2-1): an
    unread segment, and the re-read of its text judges nothing."""
    return (len(segments) == 1 and segments[0].opaque
            and not segments[0].program and not segments[0].args
            and segments[0].text == text)


def _carrier_segment(segment) -> bool:
    """The empty redirect carrier the parser puts a group's own stdin
    substitution after: no program, no interior, nothing but the empty
    targets of the reader ``<`` (the finding widen-rules-bash-r6-C1-1)."""
    return (not segment.program and segment.inner is None and not segment.args
            and any(red.op == "<" and not red.target
                    for red in segment.redirects))


def _redirect_carrier(segment) -> bool:
    """The empty segment the parser hangs a group's own redirects on after
    a subshell — ``curl … | (cat) 3<&0 | sh``: no program, no arguments, no
    interior, redirects alone. It is the tail of the group's own command,
    no run boundary: the pipe's carry rides through it (the finding
    widen-rules-bash-r6-C1-1, the differential's ``(body) 3<&0``)."""
    return (not segment.program and segment.inner is None
            and not segment.args and bool(segment.redirects))


def _duplicated_descriptors(segments) -> frozenset:
    """The descriptors a duplication ``n<&0`` — an ``exec n<&0`` or any
    other ``n<&0`` on a segment of the level — duplicates the level's
    standard input into: a member's ``<&n`` keeps the pipe only for these,
    and is counted elsewhere otherwise (the finding
    widen-rules-bash-r6-C1-1). The level's own segments alone; the group's
    own redirects (the closing ``}``, the subshell carrier, the stage
    segment) and every enclosing level are united in at the callers."""
    found = set()
    for segment in segments:
        for red in segment.redirects:
            if red.target == "0" and red.op.endswith("<&") \
                    and red.op[:-2].isdigit():
                found.add(red.op[:-2])
    return frozenset(found)


def _is_subshell(segment) -> bool:
    """Whether the segment runs a group by itself: no program of its own
    and the segments of its interior as ``inner``. A parenthesised subshell
    and the unnamed segment a reader's ``<(curl …)`` redirect feeds share
    the shape — the walk tells them apart by the reader's own redirect
    (the finding WR-rules-bash-17)."""
    return not segment.program and segment.inner is not None


def _brace_members(segments, index):
    """The members of the flattened brace group the segment at ``index``
    opens — a group member's text begins with ``{`` — as ``(members,
    after)``, the closing ``}`` spent with the group; ``None`` when the
    segment opens no group: no closing ``}`` follows (a ``{a,b}`` brace
    expansion is no group), or the member is one itself."""
    if not segments[index].text.startswith("{"):
        return None
    end = index
    while end < len(segments) and segments[end].program != "}":
        end += 1
    if end == index or end >= len(segments):
        return None
    return segments[index:end], end + 1


def _compound_members(segments, index):
    """The members of the compound command the segment at ``index`` opens —
    a segment whose first word is a head, ``if``, ``while``, ``until``,
    ``for`` or ``case`` — as ``(members, after)``, the matching closer
    spent with the compound; when no closer of its own follows, the
    members run to the level's end. ``None`` when the segment opens no
    compound. The flattening's unread leftover — a ``case`` head kept as
    one opaque word — opens none (the finding co-final-product-4-C1-1)."""
    segment = segments[index]
    if segment.opaque and not segment.program \
            and segment.inner is None:
        # the flattening's unread leftover — a `case` head it keeps as one
        # word — opens no compound of the walk's own (the finding
        # co-final-product-4-C1-1)
        return None
    if _leading_word(segment) not in _COMPOUND_HEADS:
        return None
    depth = 1
    end = index + 1
    count = len(segments)
    while end < count:
        member = segments[end]
        # a head behind a keyword that opens a body — `then`, `do`, `else`
        # or `{` — deepens the nest: `if true; then while true; do :; done;
        # fi` ends at its `fi`. A second word that merely spells a head
        # (`echo for`) deepens nothing, or the closer is never matched and
        # the stage after it is walked inside the compound and reseeded
        # (the finding co-final-product-4-C2-1)
        if _leading_word(member) in _COMPOUND_HEADS \
                or (_leading_word(member) in ("then", "do", "else", "{")
                    and _second_word(member) in _COMPOUND_HEADS):
            depth += 1
        elif _leading_word(member) in _COMPOUND_CLOSERS:
            depth -= 1
            if not depth:
                return segments[index:end + 1], end + 1
        end += 1
    return segments[index:count], count


def _leading_word(segment) -> str:
    """The segment text's first word: the head or closer a compound's
    keyword stands as."""
    return segment.text.split()[0] if segment.text else ""


def _second_word(segment) -> str:
    """The segment text's second word, where a ``then`` or a ``do`` hides
    the head of a nested compound from the first."""
    parts = segment.text.split()
    return parts[1] if len(parts) > 1 else ""


#: The keywords that open a compound command standing as a pipe stage, and
#: the words that close it (the finding widen-rules-bash-r6-C2-4).
_COMPOUND_HEADS = frozenset({"if", "while", "until", "for", "case"})
_COMPOUND_CLOSERS = frozenset({"fi", "done", "esac"})


def _eval_substitution(segment) -> bool:
    """Whether an eval stage's words hold a command substitution — any
    ``$(…)`` or backtick text counts, failing closed (the finding
    widen-rules-bash-r6-C2-4: ``curl … | eval "$(cat)"`` runs the pipe) —
    or a parameter expansion (the finding co-final-product-4-C2-2:
    ``eval "$l"`` after a ``read`` runs every line the pipe brought)."""
    words = list(segment.args)
    words.extend(target.target for target in segment.redirects
                 if target.target)
    return any(shell.spans(word) or _parameter_expansion(word)
               for word in words)


def _parameter_expansion(word) -> bool:
    """Whether a word holds a ``$`` the command-substitution spans leave
    over: ``$l``, ``${l}`` and their kin are command text the shell
    substitutes at the stage (the finding co-final-product-4-C2-2)."""
    return "$" in shell.without_spans(word)


#: The device words a `<` names the standard input itself by, no file of
#: another name: a member redirected to one keeps the group's pipe (the
#: ruling on widen-rules-bash-r5-C2-1).
_STDIN_DEVICES = frozenset({"/dev/stdin", "/dev/fd/0", "/proc/self/fd/0"})

#: The stdin operators whose word always names somewhere other than the
#: pipe: a here-document and its dash form, a here-string, and the
#: bidirectional form.
_STDIN_FILE_OPS = frozenset({"<<", "<<-", "<<<", "<>"})


def _stdin_elsewhere(member, duplicated=frozenset()) -> bool:
    """Whether a member's own standard input comes from somewhere other
    than the group's pipe (the ruling on widen-rules-bash-r5-C2-1): only a
    `<` from a named file other than a standard-input device, a
    here-document or here-string, a duplication from another descriptor
    (`<&n` with ``n`` not ``0``, save where a duplication ``n<&0`` of the
    level or of an enclosing one — the group's own redirects among them —
    duplicated the pipe into it, the finding widen-rules-bash-r6-C1-1) or
    the closed `<&-` take it from elsewhere; `<&0`, `</dev/stdin` and
    their kin keep the pipe. The empty-target `<` of a process
    substitution feeds the member from the substitution."""
    for red in member.redirects:
        if red.op == "<":
            if not red.target:
                return True  # the process substitution feeds the member
            if red.target in _STDIN_DEVICES:
                continue  # the device is the pipe
            return True  # a named file
        if red.op == "<&":
            if red.target in ("0", ""):
                continue  # the duplicated descriptor is the pipe's
            if red.target in duplicated:
                continue  # the level's own n<&0 duplicated the pipe into it
            return True  # another descriptor, or the closed <&-
        if red.op in _STDIN_FILE_OPS:
            return True
    return False


def _group_runs_pipe(members, inherited=frozenset()) -> bool:
    """Whether any member of a group stage runs the pipe as a program (the
    ruling on widen-rules-bash-r4-C2-3, any member, not only the first):
    the group's standard input is each member's own unless the member's
    stdin is redirected from elsewhere (:func:`_stdin_elsewhere`), with the
    duplications of an enclosing level counted too (the finding
    widen-rules-bash-r6-C1-1)."""
    duplicated = _duplicated_descriptors(members) | inherited
    for member in members:
        if _stdin_elsewhere(member, duplicated):
            continue
        program = os.path.basename(member.program) if member.program else ""
        if _runs_pipe_as_program(program, member, duplicated):
            return True
    return False


def _runs_pipe_as_program(program: str, segment,
                          inherited=frozenset()) -> bool:
    """Whether a stage of a downloader's pipe runs what the pipe brings it
    (the ruling on widen-rules-bash-r3-C2-6): a shell does, with or without
    options; an interpreter only when it reads its PROGRAM from the pipe —
    it names no program of its own (:func:`_interpreter_reads_pipe`) — and
    the shell builtins that take a script do, as ever. A group or a
    subshell stage is read by its inner level: any segment of it that
    reads the group's standard input and runs the pipe as a program decides
    (:func:`_group_runs_pipe`, the ruling on widen-rules-bash-r4-C2-3), the
    enclosing level's duplications carried in (the finding
    widen-rules-bash-r6-C1-1)."""
    if program in _INTERPRETERS:
        return _interpreter_reads_pipe(segment)
    if not program and segment.inner is not None and segment.inner:
        return _group_runs_pipe(segment.inner, inherited)
    return program in _SHELL_FEEDERS


def _interpreter_reads_pipe(segment) -> bool:
    """Whether an interpreter stage reads its program from the pipe: each
    word is read the way the interpreter reads it, by its grammar in
    :data:`_INTERPRETER_GRAMMAR` (the ruling on widen-rules-bash-r3-C2-6),
    and the reader fails closed: an option word the table does not hold
    blocks, whatever follows it. A one-dash word is read letter by letter
    for python, perl and ruby; node does not cluster. An option's kind
    reads its value: ``required`` takes the rest of the word, or else the
    next word (``-W ignore``, ``-X importtime``, ``perl -I lib``,
    ``ruby -E UTF-8``, ``node -r dotenv/config``; a required value of
    node's never begins with ``-``, so ``node -p --no-warnings`` is print
    mode and an option), ``attached`` takes the rest of its own word and
    never the next (perl's ``-i``, ``-C`` and their kin, so ``perl -CI lib``
    runs the pipe while ``perl -i parse.pl`` runs its script), ``digits``
    takes the digits of its own word and then lets the cluster go on
    (``perl -lI lib`` reads ``-l`` alone and ``-I lib`` with it, and
    ``perl -0777I lib`` spends the digits on ``-0``), ``one`` takes one
    character of its own word and lets the cluster go on (ruby's ``-K``:
    ``ruby -Ku parse.rb`` runs its script, ``ruby -Ke`` reads the pipe),
    ``none`` takes
    nothing, a ``program`` option takes its own program as its value
    (``-c``, ``-m json.tool``, ``-e``, alone or inside a cluster such as
    ``-ne``) and makes the pipe data, and an ``optional-program`` option of
    node's takes the next word as its program only when it does not begin
    with ``-`` (``-p``, ``--print``: ``node --print --no-warnings s.js``
    runs its script, ``node -p --title x`` is print mode); ``--eval=X`` is
    a program of its own, and ``--print=X`` is print mode whatever the
    value holds — node ignores it — its program coming from the next word
    or the pipe. The operand rule: after the options are read by their
    kinds, the stage reads the pipe as its program when no word is left,
    when the next word is ``-`` or names a standard-input device
    (``/dev/stdin``, ``/dev/fd/0``, ``/proc/self/fd/0`` — the interpreter
    runs the pipe as its program, the finding widen-rules-bash-r6-C2-3),
    or when ``--`` is followed by nothing, by ``-`` or by such a device;
    any other operand is a script and the pipe is data."""
    name = os.path.basename(segment.program)
    letters, longs, clustered = _INTERPRETER_GRAMMAR[name]
    tails = _VALUE_TAILS.get(name, {})
    args = segment.args
    count = len(args)
    index = 0
    while index < count:
        word = args[index]
        index += 1
        if word == "-":
            # the pipe is the program; the words after it are its argv
            return True
        if not word.startswith("-"):
            # a standard-input device is the pipe (the finding
            # widen-rules-bash-r6-C2-3: the interpreter reads the pipe as its
            # program); any other operand is a script the stage runs
            return word in _STDIN_DEVICES
        if word == "--":
            # '--' ends the options: the word after it is the operand, '-'
            # reads the pipe, a standard-input device reads the pipe, any
            # other word is the script
            if index >= count:
                return True  # nothing after it: the pipe is the program
            return args[index] == "-" or args[index] in _STDIN_DEVICES
        if word.startswith("--"):
            name, eq, _value = word.partition("=")
            kind = longs.get(name)
            if kind is None:
                return True  # an option the table does not hold: fails closed
            if kind == "optional-program":
                # node's -p and --print: the next word is their program only
                # when it does not begin with '-'. --eval=X is a program of
                # its own, and --print=X is print mode whatever X holds —
                # node ignores the value (the finding widen-rules-bash-r3-C2-6)
                if eq and name != "--print":
                    return False
                if index < count and not args[index].startswith("-"):
                    return False  # its own program: the pipe is data
                continue  # bare or --print=X: print mode, the pipe may be it
            if kind == "required" and not eq and index < count \
                    and (clustered or not args[index].startswith("-")):
                index += 1  # the option takes the next word as its value
            continue
        read = word[1:]
        if not read:
            continue
        if not clustered:
            kind = letters.get(read[:1])
            if kind is None:
                return True  # an option the table does not hold: fails closed
            if kind == "optional-program" and len(read) == 1:
                if index < count and not args[index].startswith("-"):
                    return False  # its own program: the pipe is data
                continue  # bare, print mode: the pipe may be the program
            if kind == "required" and len(read) == 1 and index < count \
                    and not args[index].startswith("-"):
                index += 1  # the option takes the next word as its value
            continue
        position = 0
        length = len(read)
        while position < length:
            letter = read[position]
            position += 1
            kind = letters.get(letter)
            if kind is None:
                return True  # an option the table does not hold: fails closed
            if kind == "none":
                continue
            if kind == "program":
                # a bare program letter of a clustering interpreter refuses
                # its own command line and runs nothing (python3 -c, perl
                # -ne), so the cluster passes; with its program, wherever
                # it stands, the pipe is data
                return False
            if kind == "digits":
                rest = read[position:]
                if rest and rest[0] in tails.get(letter, ""):
                    # perl's -d: t, : or = opens the debugger value; ruby's
                    # -W: its category
                    break
                digits = rest.lstrip("0123456789")
                if digits != rest:
                    # the digits are the value; the cluster goes on after them
                    position += len(rest) - len(digits)
                    if position >= length:
                        break
                    continue
                continue  # no digits of its own: the cluster goes on
            if kind == "one":
                # one character of the word is the value (ruby's -K); the
                # cluster goes on
                if read[position:]:
                    position += 1
                continue
            if read[position:]:
                break  # the rest of the word is the value (attached)
            if kind == "required" and index < count:
                index += 1  # the next word is the value
            break  # required takes its value apart; attached never takes the next word
    return True


def _inner_downloads(segment) -> bool:
    """Whether a substitution a shell reader takes its input from carries a
    download at its own level's end — the ``<(curl ...)`` the parse reads
    as an unnamed segment feeding a shell (the finding WR-rules-bash-17),
    judged by the substitution's own level's end carry, not by its top
    program alone: a download carried through a nested reader or a group
    holds (``bash <(cat <(curl …))``, ``bash <( (curl …) )``, the finding
    widen-rules-bash-r6-C2-2), as the reader-fed carry the no-feeder
    reader reads does (the finding widen-rules-bash-r6-C1-3). An unread
    interior is parsed as one more level, and a text that reads as itself
    is judged unread."""
    inner = segment.inner
    if inner is None:
        text = segment.text
        if not text or not segment.opaque:
            return False
        deeper = shell.parse(text, segment.where or "")
        if _reads_as_itself(deeper.segments, text):
            return False
        return bool(_level_blocks(deeper.segments, []))
    return bool(_level_blocks(inner, []))


def _substitution_download(segment) -> bool:
    """Whether a word of the segment runs a downloader inside a process
    substitution — ``bash <(curl -s x)`` (the finding WR-rules-bash-17) —
    or the segment's own standard input is a here-string, or a
    here-document with an unquoted delimiter, whose text holds a command
    substitution that runs a downloader (the finding ORCH-717, the ruling
    (B1) of the close-out's round co-final-product-292): the shell feeder
    runs what its standard input brings, as ``bash -c "$(curl …)"`` runs
    the substitution."""
    for word in segment.args:
        at = word.find("<(")
        while at != -1:
            inside = word[at + 2:]
            head = inside.strip().split(" ", 1)[0] if inside.strip() else ""
            if os.path.basename(head) in _DOWNLOADERS:
                return True
            at = word.find("<(", at + 2)
    return _stdin_here_download(segment)


#: The here-document bodies of the command this rule is judging, paired the
#: way the parse itself pairs them: one body per ``<<``/``<<-`` redirect of
#: every segment the command's walk holds, keyed ``(id(segment), the
#: redirect's place among the segment's redirects)``, each ``(body,
#: quoted)``. The parse drops the delimiter's quoting — a shell reader's
#: body is parsed as the segment's interior whatever the opener quoted —
#: so the quotedness is read here, once a call of :func:`check`, from the
#: command's own text (the finding ORCH-717; the pairing the finding
#: co-final-product-292-C1-1 ordered).
_HELD_BODIES: dict[tuple[int, int], tuple[str, bool]] = {}

#: The bodies the pairing has not dealt out yet, in the command's own
#: order — the pool :func:`shell._take_body` deals from.
_HELD_PENDING: list[tuple[str, str, bool]] = []

#: Whether the outer shell expands a substitution in each here-string's
#: word, keyed like :data:`_HELD_BODIES`: the word's own mark in the lexing
#: of the command's own text (``shell._lex``), read once a call of
#: :func:`check` (the ruling (Z1) of the pass co-final-product-292-r2: a
#: here-string's target reaches the rule with its quotes taken off, so the
#: quoting is read from the command's own text, as the here-document's
#: delimiter's is).
_HERE_STRINGS: dict[tuple[int, int], bool] = {}


def _held_bodies_start(command) -> None:
    """Pair the command's here-document bodies once for this call of
    :func:`check`, as the parse pairs them: the segments are walked in the
    order the command holds them, whatever their program, and every
    ``<<``/``<<-`` redirect of every segment takes the body shell.py's own
    consumption takes — the first pending body of the delimiter's name,
    else the first at all (:func:`shell._take_body`). :func:`_heredoc_body`
    then only looks the pairing up, so a reader the walk meets late cannot
    steal an earlier opener's body and no body outlives the command.

    A here-string's quoting is paired the same way, from the text the
    parser itself reads — the command's text with the here-document bodies
    cut out (:func:`shell._cut_heredocs`): the bodies are data whose words
    the raw text lexed too, an apostrophe in a body swallowed every later
    ``<<<``, and the walk's own here-strings went astray by them (the
    finding co-final-product-292-r2-C1-1). The word a here-string pairs
    with is read by its own typed text, which the reader's lexing keeps
    and the parse's target repeats — an interior the lexing hid in a
    substitution's word reads as the outer shell's, its output spliced
    into the program.

    The pairing over, the walk decides :data:`_PIPES_RUNNABLE` — once a
    call, the table dying with it (:func:`_walk_runs_pipes`, the finding
    ORCH-1936)."""
    global _PIPES_RUNNABLE, _WALK_DEPTH, _WALK_SPENT
    _HELD_BODIES.clear()
    _HELD_PENDING.clear()
    _HERE_STRINGS.clear()
    _WALK_DEPTH = 0
    _WALK_ASKED.clear()
    _WALK_SPENT = False
    text = command.text or ""
    if "<<" in text:
        cut, pending = shell._cut_heredocs(text)
        _HELD_PENDING.extend(pending)
        here_strings = _here_string_words(cut)
        for segment in shell.walk(command.segments):
            for position, redirect in enumerate(segment.redirects):
                if redirect.op in ("<<", "<<-"):
                    _name, body, quoted = shell._take_body(_HELD_PENDING,
                                                           redirect.target)
                    _HELD_BODIES[(id(segment), position)] = body, quoted
                elif redirect.op == "<<<":
                    _HERE_STRINGS[(id(segment), position)] = (
                        _take_here_string_mark(here_strings,
                                               redirect.target))
    _PIPES_RUNNABLE = _walk_runs_pipes(command)


def _held_bodies_end() -> None:
    """The command's bodies die with the command: :func:`check` calls this
    at its end, so a reading made without it — :func:`_level_blocks` called
    by another test or rule — holds no previous command's bodies. The
    walk's own state dies with the call too: the depth, the table of the
    strings asked and the mark that the bound was met (the ruling (P3)
    of the pass co-final-product-530-r2)."""
    global _PIPES_RUNNABLE, _WALK_DEPTH, _WALK_SPENT
    _HELD_BODIES.clear()
    _HELD_PENDING.clear()
    _HERE_STRINGS.clear()
    _WALK_DEPTH = 0
    _WALK_ASKED.clear()
    _WALK_SPENT = False
    _PIPES_RUNNABLE = True


#: Whether any segment of the command's walk can run a pipe as a program —
#: the table of the pass co-final-product-292-r3 (the finding ORCH-1936),
#: decided once a call in :func:`_held_bodies_start` by
#: :func:`_walk_runs_pipes` and dying with the call: when no stage of the
#: command takes what a pipe brings it as a program, a reader that is no
#: shell feeder and no downloader passes its here-document or here-string
#: on to nobody, and no reading of the body can move an answer of the
#: clause. The resting value is True, so a walk made without
#: :func:`check` — and a command the pairing has not seen — reads as it
#: did.
_PIPES_RUNNABLE = True

#: The programs whose stage takes what a pipe brings it as a program,
#: beside :data:`_SHELL_FEEDERS`: ``eval``'s own words are the command
#: string the shell evaluates at that stage (the findings
#: co-final-product-4-C1-3 and co-final-product-4-C2-2), and ``xargs``
#: builds its command line of what the pipe brings — the reader's own two
#: opaque programs. A wrapper needs no row of its own: the parse reads the
#: wrapped program as the stage's program, and one whose options it could
#: not take stands opaque, caught by the walk's unread-opaque clause.
_PIPE_RUNNER_PROGRAMS = frozenset({"eval", "xargs"})


def _walk_runs_pipes(command) -> bool:
    """Whether any segment of the command's walk can run a pipe as a
    program (the finding ORCH-1936): a stage whose program is a shell, an
    interpreter or a script-taking builtin (:data:`_SHELL_FEEDERS`), or
    eval or xargs (:data:`_PIPE_RUNNER_PROGRAMS`); a group's members are
    the walk's own in their turn. A segment the walk cannot read — opaque,
    no inner of its own, its opacity more than a here-document a
    non-shell reader holds as data (:func:`shell.data_heredoc_only`) —
    counts as a runner, and so does a substitution of an unquoted body,
    whose text one more level reads later: an unquoted body that holds
    one answers True. Answering False, the reader clause
    (:func:`_reader_stdin_download`) is spared every reading of a body:
    the carry it would set could reach no stage that runs it."""
    for segment in shell.walk(command.segments):
        program = os.path.basename(segment.program) \
            if segment.program else ""
        if program and (program in _SHELL_FEEDERS
                        or program in _PIPE_RUNNER_PROGRAMS):
            return True
        if segment.opaque and segment.inner is None \
                and not shell.data_heredoc_only(segment):
            return True
        for position, redirect in enumerate(segment.redirects):
            if redirect.op in ("<<", "<<-"):
                body, quoted = _heredoc_body(segment, position)
                if not quoted and ("$" in body or "`" in body):
                    return True
    return False


def _heredoc_body(segment, position) -> tuple[str, bool]:
    """The body of the here-document the segment's redirect at ``position``
    opens, as ``(body, quoted)``: the body the pairing
    (:func:`_held_bodies_start`) gave that redirect. A redirect the pairing
    does not hold — a walk that runs without :func:`check` — reads as no
    body."""
    return _HELD_BODIES.get((id(segment), position), ("", True))


def _stdin_here_download(segment) -> bool:
    """Whether the segment's own standard input is a here-string, or a
    here-document whose text holds a command substitution that runs a
    downloader: the substitution's own level ends with the download in
    play, the judgment :func:`_inner_downloads` makes of a process
    substitution's interior. The feeder must run its standard input as
    commands (:func:`_runs_pipe_as_program`): an interpreter with a program
    of its own (``python3 -c …``) takes the here-string as data and passes.
    The delimiter's quoting is read for an interpreter alone (the finding
    co-final-product-292-C1-2): a shell reader runs its here-document body
    as its program, quoted or not, while a quoted body is data to an
    interpreter. Nothing here runs a command: the hook runner judges the
    words."""
    program = os.path.basename(segment.program or "")
    if program not in _SHELL_FEEDERS:
        return False
    if not _runs_pipe_as_program(program, segment):
        return False
    for position, redirect in enumerate(segment.redirects):
        if _stdin_redirect_download(program, segment, position, redirect):
            return True
    return False


def _stdin_redirect_download(program, segment, position, redirect) -> bool:
    """Whether the one standard-input redirect brings a download the
    ``program`` runs, by the ruling (Z1) of the pass
    co-final-product-292-r2, by who parses the text: text the outer shell
    expands — an unquoted here-document's body, a here-string's word a
    substitution is expanded in — keeps the reading it had (a substitution
    that runs a downloader blocks wherever it stands: its output is spliced
    into the program); text the reader itself parses — a quoted delimiter's
    body for a shell reader, a single-quoted here-string, an escaped
    ``\\$( `` — is judged as the base judges the same text as the string of
    ``bash -c``, by that reading and no judgment of its own (the findings
    co-final-product-292-C2-1 and co-final-product-292-C1-2). A quoted body
    is still data to an interpreter."""
    shell_reader = program in _SHELL_PROGRAM_READERS
    if redirect.op == "<<<":
        if not shell_reader:
            return _spans_download(redirect.target, segment.where)
        return _stdin_text_download(
            redirect.target, segment.where,
            _HERE_STRINGS.get((id(segment), position), True))
    if redirect.op not in ("<<", "<<-"):
        return False
    body, quoted = _heredoc_body(segment, position)
    if quoted:
        if not shell_reader:
            return False  # a quoted body is data to an interpreter
        return _reader_text_download(body, segment.where)
    if not shell_reader:
        return _spans_download(body, segment.where)
    return _unquoted_body_download(body, segment.where)


#: The marks a reading of the clause can turn on: a substitution or a
#: parameter expansion (``$``, and the backtick beside it), a pipe, a
#: redirect or a process substitution (`<`, `>`), and the separators that
#: tie two commands of one line together (`;`, `&`). A text holding none
#: of them is words and newlines and no more — no substitution for a
#: command word to run, no pipe to split, no redirect, no stage tied to a
#: stage — so every reading the clause makes of a text that holds none of
#: them and names no downloader word as the parse spells it
#: (:data:`_RUNNABLE_WORDS`, the finding co-final-product-292-r3-C1-1)
#: answers False itself, however the newlines sequence and compound its
#: words, and the parse is spared (the finding ORCH-1936, the ruling (U2)
#: of the pass co-final-product-292-r3: a body that feeds no shell reader
#: and no pass-on reader is read no further than the base read it, and no
#: reading of a text is made again where one answers). Enlarging the set
#: sends a text to the full reading; it moves no answer.
_RUNNABLE_MARKS = "$`|<>;&"

#: The downloader words as the parse spells them: a text that names one
#: runs it, as the full reading answers (``curl -s URL | jq .`` for the
#: pipe, a ``curl`` stage alone for the carry at its level's end), so a
#: body that names one never takes the no-marks early answer. The parse
#: takes the quotes and the escape off a word before it reads it —
#: ``c'u'rl``, ``"cu"rl``, ``cu''rl``, ``c\\url`` are ``curl`` to it — so
#: the words are looked for in the text with the quotes and the escape
#: taken off, not in the text as typed (the finding
#: co-final-product-292-r3-C1-1).
_RUNNABLE_WORDS = ("curl", "wget", "fetch")

#: The characters the parse takes off a word before it reads it: the two
#: quotes and the escape, and the escape-with-newline pair a line
#: continuation spells. Taken off before the words of
#: :data:`_RUNNABLE_WORDS` are looked for.
_UNQUOTE_TABLE = str.maketrans("", "", "'\"\\")


def _runs_nothing(text: str) -> bool:
    """Whether the text holds no mark a download judgment can turn on —
    no substitution, no pipe, no redirect, no separator — and names no
    downloader word as the parse spells the text: first every
    backslash-newline pair dropped, then every ``'``, ``"`` and ``\\``
    character, so ``c'u'rl``, ``"cu"rl``, ``cu''rl``, ``c\\url`` and
    ``cu\\<newline>rl`` all read as curl. By linear scans; the answer the
    full reading would give, the words' spelling aside."""
    if any(mark in text for mark in _RUNNABLE_MARKS):
        return False
    flat = text.replace("\\\n", "").translate(_UNQUOTE_TABLE)
    return not any(word in flat for word in _RUNNABLE_WORDS)


def _outer_spans_download(text: str, where: str) -> bool:
    """Whether a substitution the OUTER shell expands — a ``$(`` or a
    backtick no backslash escapes — leaves the download standing at its own
    level's end. An escaped ``\\$(`` is text the reader itself parses and
    no span of the outer shell's (the ruling (Z1) of the pass
    co-final-product-292-r2; the finding co-final-product-292-C2-1, whose
    mixed body this span-by-span reading judges). The scan mirrors
    :func:`shell.spans`, the bodies cut out first, over the openers that
    stand unescaped. A text with no ``$`` and no backtick holds no span —
    the answer is no, and the scan is spared (the finding ORCH-1936)."""
    if "$" not in text and "`" not in text:
        return False
    cleaned, _bodies = shell._cut_heredocs(text)
    index = 0
    size = len(cleaned)
    while index < size:
        if cleaned.startswith("$(", index):
            escaped = index > 0 and cleaned[index - 1] == "\\"
            end = shell._span_substitution(cleaned, index)
            if not escaped and end > index + 2 \
                    and _text_runs_download(cleaned[index + 2: end - 1],
                                            where):
                return True
            index = end
            continue
        if cleaned[index] == "`":
            escaped = index > 0 and cleaned[index - 1] == "\\"
            close = cleaned.find("`", index + 1)
            if close < 0:
                if not escaped and _text_runs_download(cleaned[index + 1:],
                                                       where):
                    return True
                break
            if not escaped and close > index + 1 \
                    and _text_runs_download(cleaned[index + 1: close], where):
                return True
            index = close + 1
            continue
        index += 1
    return False


def _unquoted_body_download(body: str, where: str) -> bool:
    """The one reading of an unquoted body a shell reader takes on its
    standard input, judged span by span: the spans the outer shell expands
    keep the reading they had, and the text the reader itself parses — the
    body with the outer shell's escapes taken off — is judged as ``bash
    -c``'s string is. An unquoted body may hold both kinds at once (the
    finding co-final-product-292-C2-1: a benign ``$(date)`` beside an
    escaped ``\\$(curl …)``), so no whole-body decision stands."""
    return _outer_spans_download(body, where) \
        or _reader_text_download(body, where)


def _take_here_string_mark(here_strings: list[tuple[bool, str]],
                           target: str) -> bool:
    """The mark of the here-string word typed as ``target``: the first
    unconsumed word the reader lexed, whose text is the target — the parse
    keeps both as typed, quotes off. A here-string the walk holds that the
    lexing hid — a substitution's interior is one word of its own — reads
    as the outer shell's, its output spliced into the program (the ruling
    (Z1)(a) of the pass co-final-product-292-r2)."""
    for at, (mark, word) in enumerate(here_strings):
        if word == target:
            return here_strings.pop(at)[0]
    return True


def _here_string_words(text) -> list[tuple[bool, str]]:
    """Whether the outer shell expands a substitution in each here-string
    word of the command's body-free text, with the word as typed: the word
    after every ``<<<`` the lexer reads, with its own mark (`shell._lex`,
    the reading the base's :func:`_text_feeds` already calls — a private
    name of the reader this rule keeps). A word marked ``subst`` holds a
    substitution the outer shell expands; a single-quoted word, and a word
    whose ``\\$( `` a backslash saves, hold text the reader parses."""
    found: list[tuple[bool, str]] = []
    pending = False
    for kind, value in shell._lex(text):
        if kind == "op":
            pending = value == "<<<"
            continue
        if pending:
            found.append((bool(getattr(value, "subst", False)),
                          getattr(value, "text", "")))
            pending = False
    return found


def _outer_expands(text) -> bool:
    """Whether the text holds a substitution the outer shell expands: a
    ``$(`` or a backtick no backslash escapes — an escaped ``\\$( `` is
    text the reader itself parses (the ruling (Z1)(b))."""
    index = text.find("$(")
    while index != -1:
        if index == 0 or text[index - 1] != "\\":
            return True
        index = text.find("$(", index + 1)
    backtick = text.find("`")
    while backtick != -1:
        if backtick == 0 or text[backtick - 1] != "\\":
            return True
        backtick = text.find("`", backtick + 1)
    return False


def _stdin_text_download(text, where, expanded) -> bool:
    """The one reading of a text a shell reader takes on its standard
    input (the ruling (Z1) of the pass co-final-product-292-r2). Text the
    outer shell expands holds the download standing wherever a substitution
    runs one — its output is spliced into the program — and the text's own
    pipes are its reader's: ``curl … | sh`` as a line of it blocks as it
    does in ``bash -c``'s string (the finding ORCH-1736). Text the reader
    itself parses is judged as ``bash -c``'s string is
    (:func:`_reader_text_download`). A text with no mark of
    :data:`_RUNNABLE_MARKS` and no downloader word answers False by linear
    scans, both branches alike (the finding ORCH-1936)."""
    if _runs_nothing(text):
        return False
    if not expanded:
        return _reader_text_download(text, where)
    return _spans_download(text, where) or _string_feeds(text)


def _reader_text_download(text, where) -> bool:
    """The text a shell reader parses itself, judged as the base judges the
    same text as the string of ``bash -c '…'``, by that reading and no
    judgment of its own (the ruling (Z1)(b) of the pass
    co-final-product-292-r2): refused where the ``-c`` string is refused on
    the base, where the same text typed at the top level is refused on the
    base (``eval "$(curl …)"`` is; its ``-c`` twin passes), and where a
    command of the text, as the reader's own parse gives it and not the
    first alone, has as its program a command substitution that runs a
    downloader (``set -e`` and then ``$(curl …)`` on a line of its own;
    ``x=1; $(curl …)``; ``if true; then $(curl …); fi``;
    ``sudo $(curl …)``). An assignment's value, a test's operand, an
    argument and a single-quoted literal pass. A text with no mark of
    :data:`_RUNNABLE_MARKS` and no downloader word
    (:data:`_RUNNABLE_WORDS`) — as an ordinary message's body reads —
    answers False by linear scans, the
    reading every branch of this clause would spare itself
    (the finding ORCH-1936, the ruling (U2) of the pass
    co-final-product-292-r3)."""
    stripped = text.strip()
    if not stripped:
        return False
    if _runs_nothing(stripped):
        return False
    unescaped = text.replace("\\$", "$").replace("\\`", "`")
    if _string_feeds(unescaped, walk=False):
        return True
    if _command_word_download(unescaped):
        return True
    command = shell.parse(unescaped, where or "")
    if not command.segments:
        return False
    return bool(_pipe_blocks(command))


def _command_word_download(text) -> bool:
    """A command of the text whose program is a command substitution that
    runs a downloader — the first command and every other the parse gives,
    the judgment asked of the text's parse at its one home,
    :func:`_program_blocks` (the ruling (P1) of the pass
    co-final-product-530-r2). A wrapper's operand is the program it runs
    already: the parse unwraps
    ``sudo $(curl …)`` to the substitution itself, so no wrapper table of
    this rule's own stands here."""
    return bool(_program_blocks(shell.parse(text, "").segments))


def _word_runs_download(word) -> bool:
    """Whether the word is a ``$(…)`` or backtick span whose own level ends
    with the download in play."""
    if not word or not (word.startswith("$(") or word.startswith("`")):
        return False
    return _spans_download(word, "")


def _program_blocks(segments) -> list[Block]:
    """The program word the walk reads, held against the download (the
    finding ORCH-1749, with ORCH-1750 its string side): a stage whose
    program — the wrapper words the parse takes off itself, ``sudo`` and
    ``exec`` among them — is a command substitution that runs a downloader
    blocks. The shell runs the words the download prints as a command
    line: a line ``$(echo echo X)`` prints X. Asked of the top level's
    segments and of each command string that :func:`_string_feeds` hands
    it, in :func:`_pipe_blocks`, and of a command word's parse in
    :func:`_command_word_download`."""
    found: list[Block] = []
    for segment in shell.walk(segments):
        if _word_runs_download(segment.program):
            found.append(_block("rce_pipe_to_shell", _RCE_BLOCK_TEXT))
    return found


def _spans_download(text: str, where: str) -> bool:
    """Whether any command substitution a text holds leaves the download
    standing at its own level's end (:func:`_text_runs_download`)."""
    return any(_text_runs_download(span, where)
               for span in shell.spans(text))


def _group_stdin_download(segments, after) -> bool:
    """Whether the group's own standard-input redirect brings a download:
    the seat the parser parks a group's redirect on — the closing ``}`` a
    brace group's members stand before, the empty carrier after a subshell,
    or a compound's own closer — holds a here-string, or a here-document,
    whose text leaves the download standing (the ruling (B1) of the
    close-out's round co-final-product-292; the seats the finding
    widen-rules-bash-r6-C1-1 names). The redirect rides no member — the walk
    spends it with the group — so the members' run is seeded from the carry
    this answer sets; a shell reader's body is its program whatever the
    delimiter's quoting, and the text the reader parses is judged as
    ``bash -c``'s string is, by who parses it (the ruling (Z1) of the pass
    co-final-product-292-r2)."""
    count = len(segments)
    for seat in (after - 1, after):
        if seat < 0 or seat >= count:
            continue
        segment = segments[seat]
        if segment.program not in ("", "}"):
            continue
        for position, redirect in enumerate(segment.redirects):
            if redirect.op == "<<<":
                if _stdin_text_download(
                        redirect.target, segment.where,
                        _HERE_STRINGS.get((id(segment), position), True)):
                    return True
            elif redirect.op in ("<<", "<<-"):
                body, quoted = _heredoc_body(segment, position)
                if quoted:
                    # the quoted body is the shell member's own program: it
                    # is judged as `bash -c`'s string is (the ruling (Z1)(b)
                    # of the pass co-final-product-292-r2)
                    if _reader_text_download(body, segment.where):
                        return True
                elif _unquoted_body_download(body, segment.where):
                    return True
    return False


def _reader_stdin_download(program, segment) -> bool:
    """Whether a reader that is no shell feeder and no downloader — a cat,
    a paste, a ``jq`` — takes a here-document or a here-string of its own
    that leaves the download standing before the stage after it: the reader
    passes the text through, as ``cat <(curl …) | sh`` passes the
    substitution's stream (the ruling (B1) of the close-out's round
    co-final-product-292; the here-string the ruling (Z3) of the pass
    co-final-product-292-r2 adds, ``cat <<< … | sh``). Text the outer shell
    expanded streams its substitution's own output; text the reader passes
    as it stands, a shell after it parses itself — the pipes and the
    command words the text holds are judged
    (:func:`_stdin_text_download`). When no segment of the command's walk
    can run a pipe as a program (:data:`_PIPES_RUNNABLE`, decided once a
    call in :func:`_held_bodies_start`), the reader passes the body on to
    nobody: the answer is False and the body is read no further than the
    pairing read it (the finding ORCH-1936, the ruling (U2) of the pass
    co-final-product-292-r3)."""
    if not _PIPES_RUNNABLE:
        return False
    if program in _DOWNLOADERS or program in _SHELL_FEEDERS:
        return False
    for position, redirect in enumerate(segment.redirects):
        if redirect.op == "<<<":
            if _stdin_text_download(
                    redirect.target, segment.where,
                    _HERE_STRINGS.get((id(segment), position), True)):
                return True
        elif redirect.op in ("<<", "<<-"):
            body, quoted = _heredoc_body(segment, position)
            if quoted:
                # a quoted body is data the reader passes as it stands: the
                # shell after it parses it, as `bash -c`'s string is judged
                if _reader_text_download(body, segment.where):
                    return True
            elif _unquoted_body_download(body, segment.where):
                return True
    return False


def _text_runs_download(text: str, where: str) -> bool:
    """Whether one substitution's text leaves the download standing at its
    own level's end, as at ``bash -c``: a stage that runs nothing leaves
    the walk's carry standing, so ``$(curl …)`` and ``$(curl … | jq .)``
    hold alike, and ``$(cat f)`` and ``$(date)`` hold nothing."""
    deeper = shell.parse(text, where or "")
    return bool(_level_blocks(deeper.segments, []))


# --- the state targets (F4) -----------------------------------------------------------

_STATE_CODES = {
    "sot_delete": "rm deletes a file of the state directory.",
    "git_rm_protected": "git rm removes a tracked file of the state directory.",
    "sot_truncate_cmd": "truncate empties a file of the state directory.",
    "sot_clobber_cpnull": "cp /dev/null wipes a file of the state directory.",
    "sot_truncate_colon": "the redirect empties a file of the state directory.",
    "sot_clobber_redirect": "the redirect overwrites a file of the state "
                            "directory.",
}


def _state_target_blocks(ctx, seg, call):
    """A delete, truncate or clobbering redirect of a file whose region is
    ``state`` (3.3). An append, ``tee`` and ``sed -i`` are write-scopes'."""
    program = os.path.basename(seg.program) if seg.program else ""
    found: list[Block] = []
    for redirect in seg.redirects:
        if redirect.op not in _REDIRECT_CLOBBERS or not redirect.target:
            continue
        if _state_region(ctx, redirect.target, seg):
            # a bare redirect, like `:` with one, truncates (the finding
            # WR-rules-bash-20)
            code = "sot_truncate_colon" if program in ("", ":") \
                else "sot_clobber_redirect"
            found.append(_block(code, _STATE_CODES[code], FIX_TOOL))
    if program == "rm":
        if _any_state(ctx, seg, wr.write_targets(seg)):
            found.append(_block("sot_delete", _STATE_CODES["sot_delete"], FIX_TOOL))
    elif program == "git" and call is not None and call.verb == "rm":
        if _any_state(ctx, seg, _absolute(seg, _git_targets(call))):
            found.append(_block("git_rm_protected",
                                _STATE_CODES["git_rm_protected"], FIX_TOOL))
    elif program == "truncate":
        if _any_state(ctx, seg, wr.write_targets(seg)):
            found.append(_block("sot_truncate_cmd",
                                _STATE_CODES["sot_truncate_cmd"], FIX_TOOL))
    elif program == "cp":
        operands = [word for word in seg.args if not word.startswith("-")]
        if operands and operands[0] == "/dev/null" and len(operands) > 1:
            if _state_region(ctx, operands[1], seg):
                found.append(_block("sot_clobber_cpnull",
                                    _STATE_CODES["sot_clobber_cpnull"], FIX_TOOL))
    return found


def _git_targets(call):
    """The paths a ``git rm`` names: the one reader's operands."""
    return [operand for operand in call.operands if not operand.startswith("-")]


def _absolute(seg, targets):
    where = seg.where or ""
    return [target if os.path.isabs(target) else os.path.join(where, target)
            for target in targets]


def _any_state(ctx, seg, targets) -> bool:
    return any(_state_region(ctx, target, seg) for target in targets)


def _state_region(ctx, target, seg) -> bool:
    # Raises through: a directory the reader cannot list is refused loudly,
    # the runner's rule_error fails the call closed (the finding
    # WR-rules-bash-22), never judged as no state region.
    return any(form.region == "state" for form in _forms(ctx, target, seg))


def _forms(ctx, target, seg):
    from ..hooks.paths import forms_of

    where = seg.where or ""
    absolute = target if os.path.isabs(target) else os.path.join(where, target)
    project = _project_of(ctx, absolute)
    return forms_of(absolute, project, where=where or None)


# --- the recursive forms (steps 1 to 7) ------------------------------------------------


def _recursive_blocks(ctx, seg, call):
    """The recursive forms and their seven steps (3.3): ``rm`` recursive,
    ``git rm -r``, ``find`` deleting, a recursive permission change."""
    program = os.path.basename(seg.program) if seg.program else ""
    if program == "rm" and _recursive_cluster(seg.args):
        return _steps(ctx, seg, "rm", targets=_raw_operands(seg),
                      pattern=None)
    if program == "git" and call is not None and call.verb == "rm" \
            and _recursive_cluster(list(call.rest)) \
            and not _touches_no_worktree(list(call.rest)):
        return _steps(ctx, seg, "git rm", targets=_raw_operands(seg),
                      pattern=None)
    if program == "find":
        return _find_blocks(ctx, seg)
    if program in ("chmod", "chown", "chgrp"):
        # the mode programs recurse by capital ``-R`` alone (a lower-case
        # ``-r`` removes read permission: no recursion — the finding
        # WR-rules-bash-17)
        if _recursive_cluster(seg.args, letters="R") \
                or "--recursive" in seg.args:
            return _steps(ctx, seg, "chmod", targets=_raw_operands(seg),
                          pattern=None)
    return []


#: The programs that run their command string on this machine whose string
#: the destructive acts are read in (the director's answer for the owner on
#: USER row 163, way (b), the finding ORCH-2113): the reader's own strings
#: for ``su``, ``watch``, ``flock`` and util-linux ``script``, and — through
#: the shell word the argument list carries — ``strace`` and ``find
#: -exec``. A string handed to ``ssh`` or ``docker exec`` stays not read: a
#: path of this project means nothing on another machine, and refusing it
#: would stop ordinary work (the same answer).
_STRING_READERS_LOCAL = frozenset({"su", "watch", "flock", "script",
                                   "strace", "find"})

#: The remote runners whose command string the reader also gives and the
#: delete rule passes over: the part not read, the limit the rule's page
#: states and the topic keeps.
_STRING_READERS_REMOTE = frozenset({"ssh", "docker"})


def _command_string_delete_blocks(ctx, seg):
    """The destructive acts inside a command string handed to a program that
    runs it on this machine (the finding ORCH-2113): the recursive forms
    :func:`_recursive_blocks` refuses in a shell's ``-c`` string are refused
    in the command string the reader
    :func:`vsdd.hooks.gitcmd.command_strings` already gives — one list, not
    a second one typed here — parsed at the segment's own place and judged
    as the segment itself is. A string handed to ``ssh`` or ``docker exec``
    is passed over (the limit named above). Where the delete's target inside
    a ``find -exec`` is the placeholder, the form's own reading
    (:func:`_find_blocks`) judges the paths ``find`` starts at — a ``find``
    with no start path starts at the working directory — and a start path
    the rule cannot read off the command passes unread."""
    program = os.path.basename(seg.program) if seg.program else ""
    if program in _STRING_READERS_REMOTE:
        return []  # a string handed to ssh or docker exec stays not read
    if program not in _STRING_READERS_LOCAL:
        return []
    found: list[Block] = []
    for wrapped_text in gitcmd.command_strings(seg):
        deeper = shell.parse(wrapped_text, seg.where or "")
        for wrapped in shell.walk(deeper.segments):
            call = gitcmd.read(wrapped)
            found.extend(_recursive_blocks(ctx, wrapped, call))
    return found


def _raw_operands(seg) -> list[str]:
    """The operand words of the segment as typed: the raw spellings the
    steps judge."""
    return [word for word in seg.args if not word.startswith("-")]


def _recursive_cluster(words, letters: str = "rR") -> bool:
    for word in words:
        if word == "--":
            # what follows `--` is an operand, never an option: `git rm
            # -- -r` removes the one file named `-r` (the finding
            # fix-git-write-rows-C2-4)
            break
        if word == "--recursive":
            return True
        if word.startswith("-") and not word.startswith("--") \
                and len(word) > 1 \
                and any(letter in word[1:] for letter in letters):
            return True
    return False


def _touches_no_worktree(rest) -> bool:
    """Whether a recursive ``git rm`` destroys no worktree file (the finding
    widen-rules-bash-r3-C1-5): a call holding ``--cached``, or a dry run
    (``-n`` apart or in a cluster, or ``--dry-run``), removes from the index
    or measures alone. The page blocks a recursive delete that would destroy
    a worktree file; these forms destroy none. An option is read only
    before the first ``--``: what follows it is a pathspec, whatever it
    looks like (the finding widen-rules-bash-r3-C2-2 — ``git rm -r -- src
    -n`` removes ``src``)."""
    cached = False
    dry = False
    for word in rest:
        if word == "--":
            break
        if word == "--cached":
            cached = True
        elif word == "--dry-run":
            dry = True
        elif word.startswith("-") and not word.startswith("--") \
                and len(word) > 1 and "n" in word[1:]:
            dry = True
    return cached or dry


def _find_blocks(ctx, seg):
    """A ``find`` with ``-delete``, or ``-exec``/``-execdir``/``-ok`` of
    ``rm``, ``unlink`` or ``shred``; its targets are the words before the
    first option, ``(`` or ``!``, else ``.`` (3.3; the removers behind
    ``-exec`` read as ``rm`` does, the ruling (Z6) of the pass
    co-final-product-292-r2, the finding ORCH-1700)."""
    args = list(seg.args)
    deleting = "-delete" in args
    exec_rm = False
    for index, word in enumerate(args):
        if word in ("-exec", "-execdir", "-ok") and index + 1 < len(args) \
                and os.path.basename(args[index + 1]) in ("rm", "unlink",
                                                          "shred"):
            exec_rm = True
    if not deleting and not exec_rm:
        return []
    targets: list[str] = []
    for word in args:
        if word.startswith("-") or word in ("(", "!", ")"):
            break
        targets.append(word)
    if targets and targets[0] == "find":
        targets = targets[1:]
    if not targets:
        targets = ["."]
    pattern = _find_pattern(args)
    return _steps(ctx, seg, "find", targets=_absolute(seg, targets),
                  pattern=pattern)


def _find_pattern(args) -> tuple[str, bool] | None:
    """The one ``-name``/``-iname`` value, when the call has no ``-o``,
    ``-or``, ``!``, ``-not`` or ``(`` besides it (decision D4)."""
    if any(word in ("-o", "-or", "!", "-not", "(") for word in args):
        return None
    for index, word in enumerate(args):
        if word in ("-name", "-iname") and index + 1 < len(args):
            return (args[index + 1], word == "-iname")
    return None


def _steps(ctx, seg, program, targets, pattern):
    """Steps 1 to 7 per target, the first that holds (3.3). The measure is
    one child for all the targets left."""
    code = _CODE_OF[program]
    measured: list[str] = []
    for raw in targets:
        if program == "rm" and raw in _SPOT_SPELLINGS:
            return [_block("catastrophic_root",
                           f"rm of {raw} takes the whole tree.", FIX_DELETE)]
        if "$" in raw or "`" in raw:
            continue  # unread: the rule blocks what it reads
        if not os.path.isabs(raw) and not seg.where:
            continue  # a relative target where the place is unknown: unread
        target = raw if os.path.isabs(raw) else os.path.join(seg.where, raw)
        forms = _forms(ctx, target, seg)
        if any(form.region == "state" for form in forms):
            return [_block(code, f"{target} holds the state the tool reads.",
                           FIX_TOOL)]
        if program != "chmod" and not pattern:
            hit = _worktree_deleted(ctx, seg, target)
            if hit:
                # the fix is the table's: only the tool removes a worktree
                return [_block("worktree_delete",
                               f"{target} is a worktree's directory; only the "
                               "tool removes a worktree.")]
        if not any(form.region == "project" for form in forms):
            continue  # step 5: no form of it is project: passes
        if program != "chmod" and _other_worktree(ctx, seg, target):
            return [_block("sibling_worktree_delete",
                           f"{target} lies in another worktree than the one "
                           "the command runs in.", FIX_WORKTREE)]
        measured.append(target)
    if not measured:
        return []
    return _measure(ctx, seg, code, measured, pattern)


def _worktree_deleted(ctx, seg, target: str) -> bool:
    """Step 4: the target is at or above ``<root>/.worktrees`` or
    ``<root>/.claude/worktrees``, or is a worktree's own directory (the
    finding WG3-rules-5, measured M4)."""
    root = _project_root(ctx, seg)
    if root is None:
        return False
    resolved = os.path.realpath(target)
    root_resolved = os.path.realpath(str(root))
    for relative in (".worktrees", os.path.join(".claude", "worktrees")):
        directory = os.path.join(root_resolved, relative)
        if resolved == directory or directory.startswith(resolved + os.sep):
            return True
    linked = _linked_worktree(target, root)
    if linked is not None:
        linked_resolved = os.path.realpath(str(linked))
        return resolved == linked_resolved \
            or linked_resolved.startswith(resolved + os.sep)
    return False


def _other_worktree(ctx, seg, target: str) -> bool:
    """Step 6: the target lies in a worktree other than that of the
    segment's own place (3.3; decision D5)."""
    own = _containing_worktree(ctx, seg.where or "")
    other = _containing_worktree(ctx, target)
    if other is None:
        return False
    if own is None:
        return True  # the caller is outside any worktree (D5)
    # the worktree's own path, not its repr: _containing_worktree answers a
    # Path or a Worktree (the finding WR-rules-bash-19)
    own_path = getattr(own, "path", own)
    other_path = getattr(other, "path", other)
    return os.path.realpath(str(own_path)) != os.path.realpath(str(other_path))


def _containing_worktree(ctx, place: str):
    if not place:
        return None
    root = _project_root(ctx, _seg_at(place))
    if root is None:
        return None
    linked = _linked_worktree(place, root)
    if linked is not None:
        return linked
    from ..project import containing_worktree

    return containing_worktree(place, root)


def _seg_at(place: str):
    class _Seg:
        where = place

    return _Seg()


def _linked_worktree(target, root):
    from ..hooks.paths import linked_worktree_of

    try:
        return linked_worktree_of(target, root)
    except Exception:
        return None


def _project_root(ctx, seg):
    where = getattr(seg, "where", "") or ""
    project = _project_of(ctx, where)
    if project is None:
        return None
    return getattr(project, "root", None)


def _entry_classifier(ctx, cwd):
    """The one classifier of a listing's entries (the finding
    WR-rules-bash-C1-5): the product classes by the shipped precedence and
    the project's own ``[paths]`` configuration, the tables read once for
    the measure and each entry judged by its path below the listing's
    worktree root — the root every listed entry sits in by construction. The
    configuration is the project's state directory's own,
    ``ctx.project.root/.factory/factory.toml`` as :func:`vsdd.project.
    path_class` reads it — a story worktree holds no ``.factory`` of its own
    — while the entries stay matched relative to the listing's worktree root
    (the finding WR-rules-bash-C1-5). The class table's globbed classes are
    applied first, as ``paths._classify`` applies them: an entry a globbed
    class matches is neither source nor tests (the finding
    widen-rules-bash-r3-C1-3). No per-entry policy read and no per-entry
    spelling of the tree. ``None`` when the tables or the configuration
    cannot be read here, and the caller falls back to
    :meth:`ctx.classes_of`."""
    project = ctx.project
    if project is None or project.root is None:
        return None
    try:
        from ..config import ConfigError
        from ..config import load as load_config
        from ..globs import glob_regex
        from ..hooks import policy as policy_module
        from ..hooks.policy import PolicyInvalid

        classes_table = policy_module.tables().classes
        precedence = classes_table.get("_product", {}).get("precedence", ())
        # the configuration is the project root's own, never the listing's
        config = load_config(Path(project.root) / ".factory" / "factory.toml")
        data = getattr(config, "data", config)
        compiled: list[tuple[str, list]] = []
        for name in precedence:
            from_config = classes_table.get(name, {}).get("from_config", "")
            section, _, key = from_config.partition(".")
            globs = (data.get(section) or {}).get(key, []) \
                if isinstance(data, dict) else []
            compiled.append((
                name,
                [glob_regex(str(glob)) for glob in globs],
            ))
        globbed: list[tuple[str, list]] = []
        for name, spec in classes_table.items():
            if not isinstance(spec, dict):
                continue
            globs = spec.get("globs")
            if not isinstance(globs, list):
                continue
            globbed.append((name, [glob_regex(str(glob)) for glob in globs]))
        base = Path(os.path.realpath(str(project.root)))

        def classify(full: str) -> frozenset:
            relative = os.path.relpath(full, cwd).replace(os.sep, "/")
            if relative == "." or relative.startswith(".."):
                return frozenset()
            # the globbed classes match the entry as the project root holds
            # it, the spelling paths._classify matches against
            rooted = os.path.relpath(os.path.realpath(full), base)
            if not rooted.startswith(".."):
                rooted = rooted.replace(os.sep, "/")
                for name, matchers in globbed:
                    for match in matchers:
                        if match.fullmatch(rooted):
                            return frozenset((name,))
            for name, matchers in compiled:
                for match in matchers:
                    if match.fullmatch(relative):
                        return frozenset((name,))
            return frozenset()

        return classify
    except (ConfigError, PolicyInvalid):
        return None


def _measure(ctx, seg, code, measured, pattern):
    """Step 7, the measure (the finding P3OPS-25): one ``git ls-files``
    child lists what the delete would destroy that git does not ignore. A
    target blocks with its form's code when a listed file under it is
    ``source`` or ``tests``. Where the command carries the reader's second
    reading (the union of fix-shell-interior-quoting-r3), the one child of
    the call lists the second reading's recursive deletes after this
    measure's own pathspecs, and a delete of the second reading reads the
    kept listing in place of a child of its own — the union costs the rule
    no measure. Without a second reading the path is today's to the
    letter."""
    from ..hooks import gitfs

    kept = _kept_measure(ctx)
    if kept is not None and _delete_of_second(ctx, seg):
        return _measure_kept(ctx, seg, code, measured, pattern, kept)
    roots = []
    for target in measured:
        try:
            root = gitfs.worktree_root(target)
        except Exception:
            root = None
        if root is None:
            return [_unmeasured(code, target, "no worktree root")]
        roots.append(os.path.realpath(str(root)))
    if len(set(roots)) > 1:
        return [_unmeasured(code, measured[0], "the targets sit in two "
                                                  "worktrees")]
    block = _nested_target_block(seg, code, measured)
    if block is not None:
        return [block]
    cwd = roots[0]
    # one resolution of each target for the whole listing (the finding
    # WR-rules-bash-C1-5: the measure classifies the listing in one pass —
    # the class table is compiled once in the policy module and the targets
    # are resolved once, both in the shared tail below)
    specs: list[str] = []
    for target in measured:
        specs.extend(_specs_of(target, pattern))
    first = kept is None
    extras: list[str] = []
    if first:
        # the union's cure: this call's first measure hands the one git
        # child, after its own pathspecs, the pathspecs of the second
        # reading's recursive forms (empty when the command carries no
        # second reading: the arguments are today's)
        extras = _second_specs(ctx, roots[0])
        specs.extend(extras)
    try:
        run = gitfs.git(ctx, ["ls-files", "-z", *_MEASURE_ARGS, "--", *specs],
                        cwd=cwd)
    except Exception as error:  # git missing, the budget, the timeout
        return [_unmeasured(code, measured[0], f"git failed ({error})")]
    if run.returncode != 0:
        text = (run.stderr or "").strip()
        why = text.splitlines()[0] if text else f"exit {run.returncode}"
        return [_unmeasured(code, measured[0], why)]
    if first:
        _keep_measure(ctx, cwd, specs, run.stdout)
    entries = [entry for entry in run.stdout.split("\0") if entry]
    if first and extras:
        # the child was handed more than this delete's own pathspecs: the
        # delete judges its own entries, narrowed before the cap, the
        # nested-repository check and the classes — its measure is today's
        entries = _kept_entries_for(entries, cwd, measured, pattern)
    return _measure_judged(ctx, seg, code, measured, pattern, cwd, entries)


#: The glob characters a target's own spelling may carry
#: (:func:`_specs_of` takes a globbed target for the target itself).
_GLOB_CHARACTERS = ("*", "?", "[", "\\")


def _kept_measure(ctx):
    """The measure's listing kept on this hook call's context, or ``None``:
    the ``(cwd, pathspecs handed, entries)`` the call's first measure read.
    The listing rides the context object it was read for — never read for
    another context."""
    return getattr(ctx, "_bash_destructive_kept", None)


def _keep_measure(ctx, cwd, specs, stdout) -> None:
    """Keep this call's measure on the context for the deletes of the
    second reading: the one listing the one child read, its cwd and the
    pathspecs it was handed."""
    ctx._bash_destructive_kept = (
        cwd, tuple(specs),
        tuple(entry for entry in stdout.split("\0") if entry),
    )


def _delete_of_second(ctx, seg) -> bool:
    """Whether ``seg`` is a delete of the second reading: one of the very
    segments the union's carrier holds, its own interiors included — the
    walk yields the carrier's own objects, so a delete of today's reading
    is never mistaken for one of the second's, however alike the two
    readings spell it."""
    try:
        second = shell.second_reading(ctx.command)
    except Exception:
        return False
    if not second:
        return False
    return any(candidate is seg for candidate in shell.walk(second))


def _second_specs(ctx, root: str) -> list[str]:
    """The pathspecs of every recursive form of the second reading (``rm``
    recursive, ``git rm -r``, ``find`` deleting with its pattern, a
    recursive mode change), spelled as that form's own measure would spell
    them (:func:`_specs_of`), for targets that are read — no ``$``, no
    backtick, a known place — and lie in the same worktree as the listing's
    (the union's cure: the one git child of the call lists both readings'
    deletes). Empty when the command carries no second reading."""
    try:
        second = shell.second_reading(ctx.command)
    except Exception:
        return []
    if not second:
        return []
    from ..hooks import gitfs

    specs: list[str] = []
    for sub in shell.walk(second):
        targets, pattern = _second_form(sub)
        for raw in targets:
            if "$" in raw or "`" in raw:
                continue  # unread: the rule blocks what it reads
            if not os.path.isabs(raw) and not sub.where:
                continue  # a relative target where the place is unknown
            target = raw if os.path.isabs(raw) else os.path.join(sub.where, raw)
            try:
                seated = gitfs.worktree_root(target)
            except Exception:
                seated = None
            if seated is None \
                    or os.path.realpath(str(seated)) != os.path.realpath(root):
                continue  # another worktree: its delete is measured, or
                          # refused as unmeasured, of its own accord
            specs.extend(_specs_of(target, pattern))
    return specs


def _second_form(sub):
    """The recursive delete ``sub`` is, as its own measure reads it: the
    ``(raw targets, pattern)`` of ``rm`` recursive, ``git rm -r``,
    ``find`` deleting, a recursive mode change — or ``([], None)``."""
    program = os.path.basename(sub.program) if sub.program else ""
    if program == "rm" and _recursive_cluster(sub.args):
        return _raw_operands(sub), None
    if program == "git":
        call = gitcmd.read(sub)
        if call is not None and call.verb == "rm" \
                and _recursive_cluster(list(call.rest)) \
                and not _touches_no_worktree(list(call.rest)):
            return _raw_operands(sub), None
    if program == "find":
        args = list(sub.args)
        deleting = "-delete" in args
        exec_rm = any(
            word in ("-exec", "-execdir", "-ok")
            and position + 1 < len(args)
            and os.path.basename(args[position + 1]) in ("rm", "unlink",
                                                         "shred")
            for position, word in enumerate(args))
        if deleting or exec_rm:
            targets: list[str] = []
            for word in args:
                if word.startswith("-") or word in ("(", "!", ")"):
                    break
                targets.append(word)
            if targets and targets[0] == "find":
                targets = targets[1:]
            if not targets:
                targets = ["."]
            return _absolute(sub, targets), _find_pattern(args)
    if program in ("chmod", "chown", "chgrp") \
            and (_recursive_cluster(sub.args, letters="R")
                 or "--recursive" in sub.args):
        return _raw_operands(sub), None
    return [], None


def _specs_all_handed(measured, pattern, kept) -> bool:
    """Whether every pathspec this delete's own measure would spell was
    handed to the call's one child."""
    _cwd, handed, _entries = kept
    handed_set = set(handed)
    for target in measured:
        if not set(_specs_of(target, pattern)) <= handed_set:
            return False
    return True


def _measure_kept(ctx, seg, code, measured, pattern, kept):
    """The measure of a delete of the second reading from the listing the
    call's one child already read (the union's cure): the delete's own
    entries are narrowed off the kept listing, and the cap of 2,000, the
    nested-repository check and the classes are the shared tail's
    (:func:`_measure_judged`) — an entry stays when it lies
    under one of the delete's plain targets (with a find pattern, under a
    hit of it), or under the literal directory of one of its targets that
    holds a glob character, a superset of the glob's own listing, so the
    cap and the nested repository are judged on no less. ``None`` when the
    delete's own pathspecs were not all handed to the child (another
    worktree, an unread target): the budget is spent by then — a listing is
    kept only after the call's one child — and the delete is refused as
    unmeasured, as today."""
    cwd, _handed, entries = kept
    if not _specs_all_handed(measured, pattern, kept):
        return [_unmeasured(code, measured[0],
                            "the pathspecs were not handed to the "
                            "measure's child")]
    stayed = _kept_entries_for(entries, cwd, measured, pattern)
    return _measure_judged(ctx, seg, code, measured, pattern, cwd, stayed)


def _kept_entries_for(entries, cwd, measured, pattern) -> list[str]:
    """The entries of the kept listing this delete's own measure would have
    read: what lies under one of its plain targets — with a find pattern,
    under a hit of it — or under the literal directory of one of its
    targets that holds a glob character (git's pathspec matching is not
    emulated: the literal directory is a superset of the glob's own
    listing). Each target's span is resolved once, before the entries; an
    entry is tested by its literal path under the listing's resolved root
    — git prints an entry relative to that root and lists a link as a
    leaf, so a path below the root crosses no link — and is resolved only
    where the literal test cannot decide, a leaf that is a link; an entry
    that lies under no span pays one lstat, so the calls of the narrowing
    are the entries and a constant besides one resolution a target; and
    the narrowing stops as soon as the delete's own entries pass the cap,
    for the answer is then settled (ORCH-872)."""
    spans = []
    for target in measured:
        span = _literal_directory(target)
        spans.append((target, span, os.path.realpath(span)))
    stayed: list[str] = []
    for entry in entries:
        full = entry if os.path.isabs(entry) else os.path.join(cwd, entry)
        hit = None
        for index, (target, span, span_real) in enumerate(spans):
            if full == span_real or full.startswith(span_real + os.sep):
                # the literal path decides: git lists a link as a leaf, so
                # a path below the root crosses no link
                hit = index
                break
        if hit is None and os.path.islink(full):
            # the literal test cannot decide a leaf that is a link: it is
            # resolved, once, as the per-entry reading resolved it
            for index, (target, span, span_real) in enumerate(spans):
                if _under(full, span):
                    hit = index
                    break
        if hit is None:
            continue
        target = spans[hit][0]
        if pattern and not _pattern_hits(full, target, pattern):
            continue
        stayed.append(entry)
        if len(stayed) > _CAP:
            return stayed  # the delete's own entries are past the cap
    return stayed


def _literal_directory(target: str) -> str:
    """A plain target is its own span; the literal directory of a target
    that holds a glob character is the text before the first glob
    character, cut back to the last separator — a superset of the glob's
    own listing."""
    cut = len(target)
    for position, character in enumerate(target):
        if character in _GLOB_CHARACTERS:
            cut = position
            break
    if cut == len(target):
        return target  # a plain target: the span is the target itself
    head = target[:cut]
    separator = head.rfind(os.sep)
    if separator > 0:
        return head[:separator]
    return head or target


def _glob_target_holds(full: str, target: str) -> bool:
    """Whether an entry of the delete's own listing stays for a target that
    holds a glob character: it lies under the target's literal directory
    (:func:`_literal_directory`) and the path below that directory matches
    the rest of the glob, as git's own pathspec reads it, ``*`` crossing
    ``/`` (the ruling (B2) of the close-out's round co-final-product-292,
    the finding fix-shell-interior-quoting-r3-C1-1). A plain target holds
    nothing here: the resolved path decides as it always did."""
    if not any(character in target for character in _GLOB_CHARACTERS):
        return False
    literal = _literal_directory(target)
    literal_real = os.path.realpath(literal)
    if not (full == literal_real or full.startswith(literal_real + os.sep)):
        return False
    below = os.path.relpath(full, literal_real)
    rest = target[len(literal):].lstrip(os.sep)
    return fnmatch(below, rest)


def _nested_target_block(seg, code, measured):
    """The nested-repository check on the delete's own targets, one copy for
    both measure paths (the finding fix-shell-interior-quoting-r4-C1-1):
    :func:`_measure` calls it before the one git child, where the base had
    it, and the shared tail calls it for the kept path. Returns the block,
    or ``None`` when no target is a nested repository."""
    for target in measured:
        # a nested repository: a .git inside the target that is not the
        # worktree's own — the root itself carries one by nature — or a
        # target that is a worktree root the command does not run in (the
        # finding WR-rules-bash-9): the listing reads neither reliably
        if os.path.exists(os.path.join(target, ".git")):
            from ..hooks import gitfs as _gitfs

            own = _gitfs.worktree_root(target)
            if own is None or os.path.realpath(str(own)) != os.path.realpath(target):
                return _unmeasured(code, target, "a nested repository")
            seat = _gitfs.worktree_root(seg.where) if seg.where else None
            if seat is None or os.path.realpath(str(seat)) != os.path.realpath(target):
                return _unmeasured(code, target, "a nested repository")
    return None


def _measure_judged(ctx, seg, code, measured, pattern, cwd, entries):
    """The tail :func:`_measure` and :func:`_measure_kept` share — the cap
    of 2,000, the nested-repository check on the targets, and the entry
    loop with its trailing-slash, pattern and class checks (the finding
    fix-shell-interior-quoting-r3-C2-1: one copy, the two cannot drift).
    The cap is asked before the entries are resolved (ORCH-872): a listing
    past the cap answers here, and no file-system call resolves an entry."""
    if len(entries) > _CAP:
        return [_unmeasured(code, measured[0], "over 2,000 paths")]
    block = _nested_target_block(seg, code, measured)
    if block is not None:
        return [block]
    classify = _entry_classifier(ctx, cwd)
    measured_real = [(target, os.path.realpath(target)) for target in measured]
    for entry in entries:
        full = entry if os.path.isabs(entry) else os.path.join(cwd, entry)
        if entry.endswith("/"):
            # a nested repository's own entry — the read cannot see past it
            # (the finding WR-rules-bash-9: refused, never skipped)
            target = next((t for t in measured if _under(full, t)),
                          measured[0])
            return [_unmeasured(code, target, "a nested repository")]
        resolved = os.path.realpath(full)
        for target, target_real in measured_real:
            if not (resolved == target_real
                    or resolved.startswith(target_real + os.sep)):
                if not _glob_target_holds(full, target):
                    continue
            if pattern and not _pattern_hits(full, target, pattern):
                continue
            if classify is not None:
                classes = classify(full)
            else:
                classes = ctx.classes_of(full, where=seg.where or None)
            if "source" in classes or "tests" in classes:
                return [_block(
                    code,
                    f"{target} holds {entry}, which the delete would destroy "
                    "and git does not ignore.",
                    FIX_DELETE,
                )]
    return []


def _unmeasured(code, target, why) -> Block:
    return _block(code, f"what {target} holds could not be measured ({why}).",
                  FIX_DELETE)


def _under(entry: str, target: str) -> bool:
    entry_resolved = os.path.realpath(entry)
    target_resolved = os.path.realpath(target)
    return entry_resolved == target_resolved \
        or entry_resolved.startswith(target_resolved + os.sep)


def _pattern_hits(entry: str, target: str, pattern) -> bool:
    """Whether a listed file's name, or a directory component below the
    target, matches the pattern (3.3)."""
    pat, icase = pattern
    relative = os.path.relpath(entry, target)

    def hit(text: str) -> bool:
        return fnmatch(text.lower(), pat.lower()) if icase else fnmatch(text, pat)

    if hit(os.path.basename(relative)):
        return True
    return any(hit(component) for component in relative.split(os.sep)[:-1])


def _specs_of(target: str, pattern) -> list[str]:
    """The pathspecs of one target (3.3, WG3-rules-6): the target alone when
    it holds a glob character; for a pattern ``p`` the two
    ``:(glob)<t>/**/<p>`` and ``:(glob)<t>/**/<p>/**``, ``icase`` for
    ``-iname``."""
    if pattern:
        pat, icase = pattern
        if any(character in target for character in ("*", "?", "[", "\\")):
            return [target]
        prefix = ":(icase,glob)" if icase else ":(glob)"
        return [f"{prefix}{target}/**/{pat}", f"{prefix}{target}/**/{pat}/**"]
    return [target]


_CODE_OF = {
    "rm": "protected_path_delete",
    "find": "find_delete_protected",
    "git rm": "git_rm_protected",
    "chmod": "recursive_permission_change",
}

#: The one code-to-fix table (the finding WR-rules-bash-19): every code's
#: exact fix stated once.
_CODE_FIX = {
    "git_reset_hard": FIX_RESTORE,
    "git_clean_force": FIX_RESTORE,
    "git_checkout_dot": FIX_RESTORE,
    "git_restore_dot": FIX_RESTORE,
    "git_stash_discard": FIX_RESTORE,
    "protected_path_delete": FIX_DELETE,
    "find_delete_protected": FIX_DELETE,
    "git_rm_protected": FIX_DELETE,
    "recursive_permission_change": FIX_CHMOD,
    "catastrophic_root": FIX_DELETE,
    "worktree_delete": FIX_TOOL,
    "sibling_worktree_delete": FIX_WORKTREE,
    "git_worktree_force": FIX_TOOL,
    "rce_pipe_to_shell": FIX_RCE,
    "sot_delete": FIX_TOOL,
    "sot_truncate_cmd": FIX_TOOL,
    "sot_clobber_cpnull": FIX_TOOL,
    "sot_truncate_colon": FIX_TOOL,
    "sot_clobber_redirect": FIX_TOOL,
}


def _block(code: str, reason: str, fix: str | None = None) -> Block:
    if fix is None:
        fix = _CODE_FIX.get(code)
    return Block(code, reason, fix) if fix is not None else Block(code, reason)
