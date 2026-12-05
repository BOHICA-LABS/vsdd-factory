"""The one reader of a git command (plan wave-2 rules-order 3.1; D1).

``read(seg) -> GitCall | None`` moves out of ``rules/merge_guard.py`` the
reading half — the words, the verb and its arguments, the option tables, the
git directory — and keeps the judgement in the rule. Every caller (the rule,
and ``hooks/writes.py`` for the git words that write paths) reads the call
through this module, so no second table drifts. ``read`` never raises; a
segment whose program is not git, by basename, gives ``None``.

A call is *plain* — ``why == ""`` — when every word it runs is literal: the
options of a governed verb are one its table knows spelled out in full, no
word holds an expansion outside a free-text value, and no configuration key
redirects what the verb means. One exception, by decision D3: a call whose
verb, a literal word, is one of :data:`READ_VERBS` moves no branch whatever
its other words are and wherever it runs, so it is plain whatever ``rest``
holds; only what its substitutions run is judged, and that is the inner
walk's (:class:`~vsdd.hooks.shell.Segment` ``inner``).
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

from .shell import (
    GIT_GLOBAL_VALUE_OPTIONS,
    GIT_FREE_TEXT_OPTIONS,
    HEREDOC_SHELL_READERS,
    Segment,
    free_text_value_words,
    shell_command_string,
    without_spans,
)

__all__ = [
    "GitCall", "read", "GIT_COMMANDS", "VERB_OPTIONS", "VALUE_OPTIONS",
    "READ_VERBS", "UNREADABLE_VERBS", "GOVERNED_LETTERS", "NO_ATTACHED_VALUE",
    "DATA_PROGRAMS", "COMMAND_OPTION_RUNNERS", "FAR_VERBS", "INTEGRATORS",
    "NOT_PLAIN", "HOTFIX_PREFIX",
    "bearing", "command_strings", "words", "positionals", "names_path",
    "chunks", "not_plain_readable", "options_plain", "config_directed",
    "config_write_redirects", "command_values", "span_at_reading_position",
    "config_form", "config_value_commands", "rebase_head_name",
]

#: The branch prefix a hotfix is named by (decision D4): one predicate for
#: every name test; the rule re-exports it (one home).
HOTFIX_PREFIX = "hotfix/"

#: The reasons a call is not plain, in the order :func:`read` answers them
#: (plan 3.1).
NOT_PLAIN = ("hidden", "expansion", "no_verb", "foreign_verb",
             "unreadable_verb", "options", "config_redirect")

#: The closed list of inert configuration keys (the finding WR-rules-bash-5,
#: in place of the old deny list of command-running keys): their values are
#: names, colours and booleans git never runs, so a key of theirs leaves the
#: call plain. Every other key's value is read as a command of the call's own
#: (:func:`command_values`, the finding WR-rules-order-C1-2), parsed at the
#: segment's place, and a value that is no git-bearing command — a pager
#: boolean, ``cat``, ``less -R``, ``true`` — leaves the call plain.
_INERT_KEYS = frozenset({"core.quotepath"})

#: The key namespaces that are inert whole: ``user.name``, ``color.ui``,
#: ``advice.detachedHead`` and their kin.
_INERT_KEY_PREFIXES = ("user.", "color.", "advice.")

_ENV_RUNNERS = frozenset({
    "GIT_EXTERNAL_DIFF", "GIT_PAGER", "GIT_EDITOR", "GIT_SEQUENCE_EDITOR",
    "GIT_SSH", "GIT_SSH_COMMAND", "GIT_ASKPASS",
})

#: The verbs that move no branch at all: a plain call of one is not judged
#: (decision D3).
READ_VERBS = frozenset({
    "status", "diff", "log", "show", "rev-parse", "rev-list", "ls-files",
    "ls-tree", "cat-file", "blame", "grep", "describe", "merge-base",
    "shortlog",
})

#: The options each governed verb takes, spelled out in full: an option not
#: in the table — abbreviated (``--forc``), bundled with a governed letter
#: (``-qf``), or carrying a value attached to a branch-resetting letter
#: (``-Cmain``, ``-Bmain``, ``--force-create=main``) — makes the call not
#: plain, and the verdict goes to position. ``update-ref --stdin`` is out on
#: purpose: the ref writes ride the standard input, where the parse cannot
#: follow (step4-rules-fix-3-C1-3).
VERB_OPTIONS = {
    "merge": frozenset({
        "-m", "--message", "-F", "--file", "--log", "--no-log", "--stat",
        "--no-stat", "-n", "--no-commit", "--commit", "-e", "--no-edit",
        "--edit", "--ff", "--no-ff", "--ff-only", "--squash", "--no-squash",
        "--abort", "--continue", "--quit", "-q", "--quiet", "-v", "--verbose",
        "--progress", "--no-progress", "-S", "--gpg-sign", "--no-gpg-sign",
        "--allow-unrelated-histories", "--autostash", "--no-autostash",
        "-X", "--strategy-option", "-s", "--strategy", "--into-name",
        "--overwrite-ignore", "--no-overwrite-ignore", "--verify",
        "--no-verify", "--cleanup", "--rerere-autoupdate",
        "--no-rerere-autoupdate", "--signoff", "--no-signoff",
    }),
    "rebase": frozenset({
        "-i", "--interactive", "-m", "--merge", "-s", "--strategy",
        "-X", "--strategy-option", "-q", "--quiet", "-v", "--verbose",
        "--stat", "--no-stat", "--autosquash", "--no-autosquash", "--onto",
        "--keep-base", "--fork-point", "--no-fork-point", "--exec", "-x",
        "--root", "--rebase-merges", "--no-rebase-merges", "--no-verify",
        "--verify", "-f", "--force", "--no-force", "-C", "--committer-date-is-author-date",
        "--ignore-date", "--ignore-whitespace", "--whitespace", "--signoff",
        "--autostash", "--no-autostash", "--empty", "--keep-empty",
        "--no-keep-empty", "--reapply-cherry-picks", "--no-reapply-cherry-picks",
        "--update-refs", "--no-update-refs", "--no-gpg-sign", "--edit-todo",
        "--show-current-patch", "-n", "--no-stat", "--no-ff", "--trailer",
        # the control options of a rebase under way (the finding
        # WR-rules-order-C2-2): judged on the branch the rebase state names
        "--continue", "--abort", "--skip", "--quit",
    }),
    "cherry-pick": frozenset({
        "-e", "--edit", "--no-edit", "-x", "-m", "--mainline", "-n",
        "--no-commit", "-s", "--signoff", "-S", "--gpg-sign", "--no-gpg-sign",
        "--ff", "--allow-empty", "--allow-empty-message", "--keep-redundant-commits",
        "--strategy", "--strategy-option", "-q", "--quiet", "--cleanup",
        "--continue", "--skip", "--quit", "--abort", "--empty",
    }),
    "revert": frozenset({
        "-e", "--edit", "--no-edit", "-n", "--no-commit", "-x", "-m",
        "--mainline", "-s", "--signoff", "-S", "--gpg-sign", "--no-gpg-sign",
        "--strategy", "--strategy-option", "-q", "--quiet", "--continue",
        "--skip", "--quit", "--abort", "--cleanup", "--empty", "--ff",
    }),
    "am": frozenset({
        "-s", "--signoff", "-k", "-3", "--3way", "--no-3way", "-q", "--quiet",
        "-m", "--message-id", "-u", "--utf8", "--no-utf8", "-i",
        "--interactive", "--keep", "--keep-cr", "--no-keep-cr", "--scissors",
        "--no-scissors", "--whitespace", "--directory", "--exclude",
        "--patch-format", "--continue", "--quit", "--abort", "--retry",
        "--show-current-patch", "--empty",
    }),
    "commit": frozenset({
        "-m", "--message", "-F", "--file", "-a", "--all", "-p", "--patch",
        "-C", "--reuse-message", "-c", "--reedit-message", "--amend",
        "--no-edit", "--allow-empty", "--allow-empty-message", "--dry-run",
        "-q", "--quiet", "-v", "--verbose", "-s", "--signoff", "-e", "--edit",
        "-o", "--only", "--include", "-i", "--interactive", "-S", "--gpg-sign",
        "--no-gpg-sign", "--date", "--author", "--cleanup", "-t", "--template",
        "--status", "--no-status", "--no-post-rewrite", "-n", "--no-verify",
        "--verify", "--fixup", "--squash", "-u", "--untracked-files",
        "--pathspec-from-file", "--pathspec-file-nul", "-z", "--null",
        "--short", "--porcelain", "--long", "--ahead-behind",
        "--no-ahead-behind", "-r",
    }),
    "reset": frozenset({
        "--soft", "--mixed", "--hard", "--merge", "--keep", "-q", "--quiet",
        "-p", "--patch", "--recurse-submodules", "--no-recurse-submodules",
        "-N", "--intent-to-add", "--pathspec-from-file", "--pathspec-file-nul",
        "--refresh", "--no-refresh",
    }),
    "push": frozenset({
        "-f", "--force", "-u", "--set-upstream", "-q", "--quiet", "-v",
        "--verbose", "--all", "--mirror", "--tags", "--follow-tags", "-d",
        "--delete", "--prune", "--atomic", "--signed", "--no-signed",
        "--dry-run", "-n", "--receive-pack", "--repo", "--force-with-lease",
        "--force-if-includes", "--no-force-if-includes",
        "--recurse-submodules", "--thin", "--no-thin", "-o", "--push-option",
        "--progress", "--no-progress", "--verify", "--no-verify", "-4",
        "--ipv4", "-6", "--ipv6", "--exec", "--porcelain",
    }),
    "update-ref": frozenset({
        "-d", "--delete", "-n", "--no-deref", "-z", "--create-reflog",
        "--no-create-reflog", "-q", "--quiet",
        # --stdin is out on purpose: the ref writes ride the standard input.
    }),
    "symbolic-ref": frozenset({
        "-d", "--delete", "-q", "--quiet", "--short", "-m", "--reason",
        "--no-reason",
    }),
    "branch": frozenset({
        "-f", "--force", "-m", "--move", "-M", "-c", "--copy", "-C", "-d",
        "--delete", "-D", "--list", "-v", "--verbose", "-q", "--quiet", "-a",
        "--all", "-r", "--remotes", "-t", "--track", "--no-track",
        "--set-upstream-to", "-u", "--set-upstream", "--edit-description",
        "--contains", "--no-contains", "--merged", "--no-merged", "--sort",
        "--format", "--color", "--no-color", "-i", "--ignore-case", "--column",
        "--no-column", "--recurse-submodules", "--show-current",
        "--create-reflog", "-l", "--omit-empty", "--points-at",
    }),
    "switch": frozenset({
        "-c", "--create", "-C", "--force-create", "-d", "--detach", "--guess",
        "--no-guess", "-f", "--force", "--discard-changes", "-m", "--merge",
        "--orphan", "--overwrite-ignore", "--no-overwrite-ignore", "-t",
        "--track", "--no-track", "-q", "--quiet", "--progress",
        "--no-progress",
    }),
    "checkout": frozenset({
        "-q", "--quiet", "-f", "--force", "-m", "--merge", "--ours",
        "--theirs", "-p", "--patch", "--ignore-other-worktrees",
        "--ignore-skip-worktree-bits", "--overlay", "--no-overlay", "-b", "-B",
        "-t", "--track", "--no-track", "--orphan", "-2", "-3", "--detach",
        "--guess", "--no-guess", "-l", "--recurse-submodules",
        "--no-recurse-submodules", "--pathspec-from-file", "--pathspec-file-nul",
        "--conflict", "-d", "-U", "--unified", "--inter-hunk-context",
    }),
    "fetch": frozenset({
        "--all", "--append", "--atomic", "-f", "--force", "--multiple",
        "--dry-run", "--write-commit-graph", "-v", "--verbose", "-q", "--quiet",
        "--tags", "-t", "-p", "--prune", "-P", "--prune-tags", "-n", "--no-tags",
        "--depth", "--deepen", "--shallow-since", "--shallow-exclude",
        "--unshallow", "--update-shallow", "--refmap", "-j", "--jobs", "-u",
        "--update-head-ok", "--set-upstream", "--recurse-submodules",
        "--negotiation-tip", "--negotiate-only", "-4", "--ipv4", "-6", "--ipv6",
        "--porcelain", "--stdin", "-m",
    }),
    "pull": frozenset({
        "-v", "--verbose", "-q", "--quiet", "--ff", "--no-ff", "--ff-only",
        "-r", "--rebase", "--no-rebase", "--autostash", "--no-autostash",
        "-n", "--no-stat", "--stat", "--no-commit", "--commit", "-e", "--edit",
        "--no-edit", "--squash", "--allow-unrelated-histories", "-s",
        "--strategy", "-X", "--strategy-option", "--verify-signatures",
        "--no-verify-signatures", "-S", "--gpg-sign", "--no-gpg-sign",
        "--log", "--no-log", "--all", "--tags", "--prune", "--no-tags",
        "--dry-run", "--unshallow", "--set-upstream",
    }),
    "send-pack": frozenset({
        "--all", "--force", "-f", "--dry-run", "-n", "-q", "--quiet", "-v",
        "--verbose", "--receive-pack", "--exec", "--ipv4", "--ipv6",
        "--stateless-rpc", "--helper-status", "--thin", "--atomic",
        "--push-option", "--remote",
    }),
    "filter-branch": frozenset({
        "--env-filter", "--tree-filter", "--index-filter", "--parent-filter",
        "--msg-filter", "--commit-filter", "--tag-name-filter",
        "--subdirectory-filter", "--original", "-d", "--prune-empty", "-f",
        "--force", "--use-current-ref",
    }),
}

#: The options whose value is a word of its own — an option of a governed
#: verb that takes a separate value consumes the next word (M3, git 2.50.1):
#: ``push -o ci.skip`` names a server option, ``checkout -b`` the branch it
#: creates, ``rebase --onto`` the new base. An attached ``=value`` rides the
#: option word. ``send-pack`` is read as ``push``. The rows hold git 2.56.1's
#: options too (ORCH-499): push ``--recurse-submodules``, send-pack
#: ``--push-option`` and ``--remote``, checkout ``-U``/``--unified`` and
#: ``--inter-hunk-context``, rebase ``--trailer``.
VALUE_OPTIONS = {
    "push": ("-o", "--push-option", "--repo", "--receive-pack", "--exec",
             "--recurse-submodules"),
    "send-pack": ("--receive-pack", "--exec", "--push-option", "--remote"),
    "checkout": ("-b", "-B", "--orphan", "--conflict", "--pathspec-from-file",
                 "-U", "--unified", "--inter-hunk-context"),
    "switch": ("-c", "--create", "-C", "--force-create", "--orphan", "--conflict"),
    "rebase": ("--onto", "-C", "-x", "--exec", "-X", "--strategy-option",
               "-s", "--strategy", "--whitespace", "--empty", "--trailer"),
}

#: The short letters of a governed verb that change, create, reset or delete
#: a branch: a bundle holding one — ``-qf`` for branch — is not read
#: letter by letter, and the call is not plain (step4-rules-fix-3-C1-3).
GOVERNED_LETTERS = {
    "branch": frozenset("fmMcCdD"),
    "checkout": frozenset("B"),
    "switch": frozenset("C"),
    "filter-branch": frozenset("f"),
}

#: The options a value may not ride attached: ``-Cmain`` for switch,
#: ``-Bmain`` for checkout and ``--force-create=main`` reset the named branch
#: without a plain operand for the rule to read (step4-rules-fix-3-C1-3).
NO_ATTACHED_VALUE = {
    "switch": frozenset({"-C", "--force-create"}),
    "checkout": frozenset({"-B"}),
}

#: fast-import takes its ref writes from the standard input, where the parse
#: cannot follow: the verb is never plain (step4-rules-fix-3-C1-4).
UNREADABLE_VERBS = ("fast-import",)

#: git's own commands (step4-rules-fix-3-C1-4). A verb outside the list is an
#: alias or a spelling the parse cannot read — ``ci`` for ``commit`` — and
#: what the alias expands to is not the parse's to see, so the segment is not
#: plain.
GIT_COMMANDS = frozenset({
    "add", "am", "annotate", "apply", "archive", "bisect", "blame", "branch",
    "bugreport", "bundle", "cat-file", "check-attr", "check-ignore",
    "check-mailmap", "check-ref-format", "checkout", "checkout-index",
    "cherry", "cherry-pick", "citool", "clean", "clone", "column", "commit",
    "commit-graph", "commit-tree", "config", "count-objects", "credential",
    "credential-cache", "credential-store", "cvsexportcommit", "daemon",
    "describe", "diff", "difftool", "diff-files", "diff-index", "diff-tree",
    "fast-export", "fast-import",
    "fetch", "fetch-pack", "filter-branch", "fmt-merge-msg", "for-each-ref",
    "for-each-repo", "format-patch", "fsck", "fsmonitor--daemon", "gc",
    "get-tar-commit-id", "grep", "gui", "hash-object", "http-backend",
    "http-fetch", "http-push", "imap-send", "index-pack", "init",
    "help", "init-db", "interpret-trailers", "log", "ls-files", "ls-remote",
    "ls-tree", "mailinfo", "mailsplit", "maintenance", "merge",
    "merge-base", "merge-file", "merge-index", "merge-one-file", "merge-tree",
    "mergetool", "mktag", "mktree", "multi-pack-index", "mv", "name-rev",
    "notes", "pack-objects", "pack-redundant", "pack-refs", "patch-id",
    "prune", "prune-packed", "pull", "push", "quiltimport", "range-diff",
    "read-tree", "rebase", "receive-pack", "reflog", "remote", "repack",
    "replace", "request-pull", "rerere", "reset", "restore", "rev-list",
    "rev-parse", "revert", "rm", "send-email", "send-pack",
    "sh-i18n", "sh-setup", "shell", "shortlog", "show", "show-branch",
    "show-index", "show-ref", "sparse-checkout", "stash", "status",
    "stripspace", "submodule", "subtree", "switch", "symbolic-ref", "tag",
    "unpack-file", "unpack-objects", "update-alternatives", "update-index",
    "update-ref", "update-server-info", "upload-archive", "upload-pack",
    "var", "verify-commit", "verify-pack", "verify-tag", "whatchanged",
    "worktree", "write-tree",
})

#: The verbs that reach another branch from wherever they run, so an opaque
#: git-bearing segment that names one is never harmless (S4R-rules-C2-2).
FAR_VERBS = ("push", "fetch", "pull", "update-ref", "symbolic-ref", "branch",
             "switch", "checkout", "rebase", "worktree", "send-pack",
             "fast-import", "filter-branch")

#: The integrators, the rule's own judgement over them kept in the rule
#: (decision D1).
INTEGRATORS = ("merge", "rebase", "cherry-pick", "revert", "am")

#: The data programs: their arguments are output and operands, never commands
#: run (decision ORCH-8).
DATA_PROGRAMS = frozenset(
    {"echo", "printf", "grep", "egrep", "fgrep", "rg", "cat", "ls", "wc",
     "head", "tail", "which"}
)

#: The runners whose own option takes the command string: ``su``, ``flock``
#: and util-linux ``script`` each read one behind ``-c``, and ``watch`` runs
#: its first non-option operand (step4-rules-fix-5-C1-2).
COMMAND_OPTION_RUNNERS = frozenset({"su", "flock", "script"})

_NOT_PLAIN = NOT_PLAIN


@dataclass(frozen=True)
class GitCall:
    """One git call read from a segment: the verb, the global options before
    it, the arguments after it, the operands, the option values, the
    free-text values, the configuration keys set by ``-c``, the git directory
    (``None`` when none is named, ``""`` when named but not resolvable), and
    ``why`` — ``""`` when the call is plain, else the first reason it is
    not."""

    verb: str
    globals: tuple[str, ...]
    rest: tuple[str, ...]
    operands: tuple[str, ...]
    values: tuple[tuple[str, str], ...]
    free_text: tuple[tuple[str, str], ...]
    config_keys: tuple[str, ...]
    git_dir: str | None
    why: str


def read(seg: Segment) -> GitCall | None:
    """The git call of one segment, or ``None`` when the program, by its own
    basename, is not git. Never raises. An internal fault answers a call of
    ``why "hidden"`` — an unreadable git call fails closed, never as if git
    were not there at all (the open list of H5)."""
    try:
        return _read(seg)
    except Exception:
        return GitCall(
            verb="", globals=(), rest=(), operands=(), values=(),
            free_text=(), config_keys=(), git_dir="", why="hidden",
        )


def _read(seg: Segment) -> GitCall | None:
    program = os.path.basename(seg.program) if seg.program else ""
    if program != "git":
        return None
    args = [without_spans(word) for word in seg.args]
    globals_found, rest = _split_globals(args)
    verb = rest[0] if rest else ""
    tail = rest[1:] if rest else ()
    literal = bool(verb) and not verb.startswith("-") \
        and "$" not in verb and "`" not in verb
    why = ""
    if literal and verb in READ_VERBS:
        # A read verb moves no branch whatever its other words are and
        # wherever it runs (decision D3) — the exception being a
        # configuration key or an environment name whose value is a command
        # git runs: the value is read as a command of the call's own
        # (command_values; the finding WR-rules-order-C1-2), and only a key
        # that redirects what the verb means — an alias, a push refspec —
        # makes the call itself not plain.
        if _config_directed(args, seg.assignments) or (
                verb == "config" and _config_write_redirects(tail)):
            return _build(seg, verb, tuple(globals_found), tail, args,
                          "config_redirect")
        return _build(seg, verb, tuple(globals_found), tail, args, "")
    for candidate in _NOT_PLAIN:
        why = _why(seg, candidate, verb, literal, tail)
        if why:
            break
    return _build(seg, verb, tuple(globals_found), tail, args, why)


def _why(seg, name, verb, literal, tail) -> str:
    if name == "hidden":
        opaque_only = seg.opaque and seg.inner is None
        if opaque_only and not not_plain_readable(seg):
            return "hidden"
        return ""
    if name == "expansion":
        program = seg.program or ""
        if "$" in program or "`" in program:
            return "expansion"
        free = free_text_value_words(list(seg.args))
        for index, word in enumerate(seg.args):
            if index in free:
                continue
            if "$" in word or "`" in word:
                return "expansion"
        if seg.inner is None:
            for _key, value in seg.assignments:
                if "$" in value or "`" in value:
                    return "expansion"
        return ""
    if name == "no_verb":
        return "" if literal else "no_verb"
    if name == "foreign_verb":
        return "" if verb in GIT_COMMANDS else "foreign_verb"
    if name == "unreadable_verb":
        return "unreadable_verb" if verb in UNREADABLE_VERBS else ""
    if name == "options":
        return "" if _options_plain(verb, tail) else "options"
    if name == "config_redirect":
        if _config_directed(seg.args, seg.assignments):
            return "config_redirect"
        if verb == "config" and _config_write_redirects(tail):
            return "config_redirect"
        return ""
    return ""


def _build(seg, verb, globals_found, tail, args, why) -> GitCall:
    return GitCall(
        verb=verb,
        globals=globals_found,
        rest=tuple(tail),
        operands=_operands(verb, tail),
        values=_values(verb, tail),
        free_text=_free_text(args),
        config_keys=_config_keys(args),
        git_dir=_git_dir_of(seg),
        why=why,
    )


def _operands(verb, tail):
    """The words of ``rest`` that are no option — the word after an option of
    ``VALUE_OPTIONS[verb]`` goes to the values instead (plan 3.1: ``push -o
    ci.skip origin`` gives ``[origin]``)."""
    table = VALUE_OPTIONS.get(verb, ())
    found: list[str] = []
    end_of_options = False
    index = 0
    while index < len(tail):
        word = tail[index]
        if not end_of_options and word == "--":
            end_of_options = True
        elif not end_of_options and word in table and index + 1 < len(tail):
            index += 1  # the option and its separate value
        elif (not end_of_options and word.startswith("--") and "=" in word
              and word.split("=", 1)[0] in table):
            pass  # the value rides the word
        elif not end_of_options and word.startswith("-") and len(word) > 1:
            pass  # an option
        else:
            found.append(word)
        index += 1
    return tuple(found)


def _split_globals(args):
    """The global options before the verb — those that take a separate value
    consume it — and the words from the verb on."""
    found = []
    index = 0
    count = len(args)
    while index < count:
        arg = args[index]
        if arg in GIT_GLOBAL_VALUE_OPTIONS and index + 1 < count:
            found.extend((arg, args[index + 1]))
            index += 2
            continue
        if arg.startswith("-") and len(arg) > 1:
            found.append(arg)
            index += 1
            continue
        break
    return found, args[index:]


def _values(verb, tail):
    """The ``(option, value)`` pairs of the verb's separate-value options:
    separate (``-o ci.skip``), attached with ``=`` (``--repo=x``) or hugging
    a one-letter option (``-ox``)."""
    table = VALUE_OPTIONS.get(verb)
    if not table:
        return ()
    found = []
    end_of_options = False
    index = 0
    while index < len(tail):
        word = tail[index]
        if not end_of_options and word == "--":
            end_of_options = True
            index += 1
            continue
        if not end_of_options:
            if word in table and index + 1 < len(tail):
                found.append((word, tail[index + 1]))
                index += 2
                continue
            if word.startswith("--") and "=" in word:
                name = word.split("=", 1)[0]
                if name in table:
                    found.append((name, word.split("=", 1)[1]))
                    index += 1
                    continue
            if (len(word) > 2 and not word.startswith("--") and word.startswith("-")
                    and word[:2] in table):
                found.append((word[:2], word[2:]))
                index += 1
                continue
        index += 1
    return tuple(found)


def _free_text(args):
    """The ``(option, value)`` pairs of the free-text options (``-m``,
    ``--message``, ``-F``, ``--file``): the one table in
    :mod:`~vsdd.hooks.shell`. A short bundle is read by git's parse-options
    rule: the first value-taking letter (``m``, ``F``) takes the rest of the
    word, or the next word when the word ends there (the finding
    WR-rules-bash-1: ``-am``, ``-qm``, ``-aF``)."""
    found = []
    words = list(args)
    index = 0
    count = len(words)
    while index < count:
        word = words[index]
        index += 1
        if word in GIT_FREE_TEXT_OPTIONS:
            if index < count:
                found.append((word, words[index]))
                index += 1
            continue
        if word.startswith("--") or not word.startswith("-") or word == "-":
            bundle = _free_bundle_attached(word)
            if bundle is not None:
                found.append(bundle)
            continue
        matched = False
        for position in range(1, len(word)):
            letter = word[position]
            if not letter.isalpha():
                break
            if letter in ("m", "F"):
                value = word[position + 1:]
                if value:
                    found.append((f"-{letter}", value))
                elif index < count:
                    found.append((f"-{letter}", words[index]))
                    index += 1
                matched = True
                break
        if not matched:
            bundle = _free_bundle_attached(word)
            if bundle is not None:
                found.append(bundle)
    return tuple(found)


def _free_bundle_attached(word):
    """The ``(option, value)`` of a free-text value riding its option word
    (``-mx``, ``--message=x``, and every long free-text option's attached
    form — ``--trailer=x``, the finding WR-rules-bash-17), or ``None``."""
    for long_form in ("--message=", "--file=", "--trailer="):
        if word.startswith(long_form) and len(word) > len(long_form):
            return ("-" * 0 + long_form.rstrip("="), word[len(long_form):])
    if not word.startswith("-") or word.startswith("--"):
        return None
    for position in range(1, len(word)):
        letter = word[position]
        if letter in ("m", "F"):
            if position + 1 < len(word):
                return (f"-{letter}", word[position + 1:])
            return None
        if not letter.isalpha():
            return None
    return None


def _config_keys(args):
    """The keys a ``-c key=value`` or ``--config-env=key`` sets, in order."""
    keys = []
    previous = ""
    for word in args:
        if previous in ("-c", "--config-env"):
            keys.append(word.partition("=")[0])
            previous = ""
            continue
        if word.startswith("--config-env="):
            keys.append(word[len("--config-env="):].partition("=")[0])
            previous = ""
            continue
        previous = word
    return tuple(keys)


def words(args):
    """The verb and its arguments, git's global options skipped: those that
    take a separate value consume it (the one table, S4R-rules-C2-1)."""
    index = 0
    count = len(args)
    while index < count:
        arg = args[index]
        if arg in GIT_GLOBAL_VALUE_OPTIONS and index + 1 < count:
            index += 2  # the option and its separate value
            continue
        if arg.startswith("-") and len(arg) > 1:
            index += 1  # a bare global, or one with its value attached
            continue
        return args[index:]
    return []


def positionals(rest):
    """The non-option arguments; operands after a ``--`` are operands still,
    for ``git branch -f -- main HEAD`` moves ``main`` as surely
    (step4-rules-fix-3-C1-3)."""
    found = []
    end_of_options = False
    for arg in rest:
        if not end_of_options and arg == "--":
            end_of_options = True
            continue
        if not end_of_options and arg.startswith("-") and len(arg) > 1:
            continue
        if not end_of_options and arg == "-":
            continue
        found.append(arg)
    return tuple(found)


def _options_plain(verb, rest) -> bool:
    """Whether every option word of a governed verb's call is one the verb's
    table knows, spelled out in full (step4-rules-fix-3-C1-3)."""
    table = VERB_OPTIONS.get(verb)
    if table is None:
        return True  # an ungoverned verb: its options move no branch
    governed = GOVERNED_LETTERS.get(verb, ())
    forbidden = NO_ATTACHED_VALUE.get(verb, ())
    for word in rest:
        if word == "--":
            break  # operands follow; the options are done
        if not word.startswith("-") or len(word) == 1:
            continue  # an operand
        if word.startswith("--"):
            name = word.split("=", 1)[0]
            if name not in table:
                return False  # abbreviated, or unknown outright
            if "=" in word and name in forbidden:
                return False  # --force-create=main
            continue
        if len(word) > 2 and word[1] in governed:
            return False  # a value attached to -C/-B: -Cmain
        if word[1] in governed:
            continue  # the plain -C, -B letter
        for letter in word[1:]:
            if not letter.isalpha():
                return False
            if letter in governed:
                return False  # a bundle holding a governed letter: -qf
            if f"-{letter}" not in table:
                return False
    return True


def _config_directed(args, assignments) -> bool:
    """Whether a ``-c``/``--config-env`` pair or a ``GIT_CONFIG_KEY_*``
    assignment sets a key that redirects what a verb does: ``alias.*``,
    ``push.*`` or ``remote.<name>.push`` (step4-rules-fix-3-C1-4)."""
    previous = ""
    for word in args:
        if previous in ("-c", "--config-env"):
            if _redirecting_key(word.partition("=")[0]):
                return True
            previous = ""
            continue
        if word.startswith("--config-env="):
            if _redirecting_key(word[len("--config-env="):].partition("=")[0]):
                return True
        previous = word
    for name, value in assignments:
        if name.startswith("GIT_CONFIG_KEY") and _redirecting_key(value.partition("=")[0]):
            return True
    return False


def _redirecting_key(key: str) -> bool:
    if not key:
        return False
    lowered = key.lower()
    return lowered.startswith("alias.") or lowered.startswith("push.") or (
        lowered.endswith(".push") or lowered.endswith(".pushdefault")
    )


def _command_key(key: str) -> bool:
    """Whether a configuration key's value is a command git runs: the value
    is read as a command of the call's own. The closed list of inert keys
    — namespaces of keys whose values are names, colours and booleans
    (``user.*``, ``color.*``, ``advice.*``, ``core.quotepath``), and the
    keys the corpus of ordinary commands and the shipped methods set —
    leaves the call plain; every other key's value is read as a command
    (the change of approach of the finding WR-rules-bash-5, in place of the
    open deny list of H5). A key ending in ``.program`` names a command —
    git's ``gpg.<format>.program`` family (the finding WR-rules-order-18,
    the rule fix-1 held and the second pass dropped, put back here)."""
    lowered = key.lower()
    # The inversion is total: any key the inert list does not hold —
    # ``core.fsmonitor``, ``diff.external``, a filter's or pager's command,
    # ``gpg.<format>.program``, ``credential.helper`` and their kin — has a
    # value git may run.
    return not (lowered.startswith(_INERT_KEY_PREFIXES)
                or lowered in _INERT_KEYS)


#: The options of ``git config`` that consume the word after them, read or
#: write — so a later ``--get*`` is not hidden behind a ``--file`` value
#: (the finding WR-rules-bash-4: ``git config --file .gitmodules
#: --get-regexp path`` reads). An attached ``=value`` rides the option word.
CONFIG_VALUE_OPTIONS = frozenset({
    "--file", "-f", "--blob", "--type", "--default", "--comment",
})

#: The write options of ``git config``: with one present the call writes.
CONFIG_WRITE_OPTIONS = frozenset({
    "--add", "--unset", "--unset-all", "--replace-all",
    "--rename-section", "--remove-section", "--edit", "-e",
})

#: The subcommands of git config's own form (git >= 2.46): the writes and
#: the reads.
CONFIG_WRITE_SUBCOMMANDS = frozenset({
    "set", "unset", "rename-section", "remove-section", "edit",
})
CONFIG_READ_SUBCOMMANDS = frozenset({"get", "list"})


def _config_read_option(word: str) -> bool:
    """Whether the option word is one of ``git config``'s read actions —
    every ``--get*`` spelling and ``--list``/``-l``. A read action makes the
    call a read whatever operand count follows it (the findings
    WR-rules-bash-4 and WR-rules-bash-C1-1: ``--get-color``'s and
    ``--get-urlmatch``'s second operand is a value of the read, never a key
    written). A display option (``--show-*``, ``--name-only``, ``-z``)
    decides nothing (the finding widen-rules-bash-r3-C1-2)."""
    return word in ("--list", "-l") or word.startswith("--get")


#: The display options of ``git config``: they change how a value is shown,
#: never whether the call reads or writes (the finding
#: widen-rules-bash-r3-C1-2: the six display-and-trailing spellings git
#: 2.50.1 writes with are writes).
CONFIG_DISPLAY_OPTIONS = frozenset({
    "--show-origin", "--show-scope", "--show-names", "--name-only", "-z",
})


def config_form(words) -> tuple[str, str]:
    """The form of the words after ``git config``: ``("write", key)`` when
    the call writes ``key`` — a value operand following the key, a write
    option (``--add``, ``--unset*``, ``--replace-all``, ``--rename-section``,
    ``--remove-section``, ``-e``/``--edit``) or a write subcommand (``set``,
    ``unset``, ``rename-section``, ``remove-section``, ``edit``) — and
    ``("read", "")`` when it reads: every ``--get*`` form, ``--list``/
    ``-l``, the ``get`` and ``list`` subcommands, and a lone key, which
    names no value to write (the finding WR-rules-bash-4). In the legacy
    form the options are read up to the first operand: an action option
    (``--get*``, ``--list``/``-l``) decides a read and a write option a
    write there, a display option (``--show-*``, ``--name-only``, ``-z``)
    decides nothing, and after the first operand the legacy form parses no
    option, so an option word there is no read's answer (the finding
    widen-rules-bash-r3-C1-2). After a subcommand word git's own reading
    holds: options are read wherever they stand, a value option takes its
    value, and the key is the first operand after the subcommand (the
    finding widen-rules-bash-r3-C2-1 — ``git config set --comment user.name
    core.hooksPath /tmp/hkd`` writes ``core.hooksPath``). The
    one reader of the form: :func:`_config_write_redirects` and the family
    table's read forms share it. A key is a word with a dot in it; a first
    operand without one is read as the subcommand word."""
    operands: list[str] = []
    write_option = False
    seen_operand = False
    subcommand = False
    index = 0
    count = len(words)
    while index < count:
        word = words[index]
        index += 1
        if word == "--":
            operands.extend(words[index:])
            break
        if word.startswith("-") and len(word) > 1:
            if seen_operand and not subcommand:
                # the legacy form parses no option after its first operand:
                # an option word there decides nothing and is no operand
                continue
            name = word.partition("=")[0]
            if _config_read_option(word):
                # a read action answers before the operands are counted:
                # every --get* form is a read whatever follows it (the
                # findings WR-rules-bash-4 and WR-rules-bash-C1-1)
                return ("read", "")
            if name in CONFIG_DISPLAY_OPTIONS or name in CONFIG_VALUE_OPTIONS:
                pass
            elif name in CONFIG_WRITE_OPTIONS:
                write_option = True
            if "=" not in word and name in CONFIG_VALUE_OPTIONS \
                    and index < count:
                index += 1  # the option's value, never an operand
            continue
        operands.append(word)
        if not seen_operand:
            seen_operand = True
            subcommand = "." not in word and (
                word in CONFIG_WRITE_SUBCOMMANDS
                or word in CONFIG_READ_SUBCOMMANDS)
    if operands and "." not in operands[0] and (
            operands[0] in CONFIG_WRITE_SUBCOMMANDS
            or operands[0] in CONFIG_READ_SUBCOMMANDS):
        # the subcommand form: the key, where the verb takes one, follows
        key = operands[1] if len(operands) > 1 else ""
        if operands[0] in CONFIG_WRITE_SUBCOMMANDS:
            return ("write", key)
        return ("read", "")
    if write_option or len(operands) >= 2:
        return ("write", operands[0] if operands else "")
    return ("read", "")


def _config_write_redirects(rest) -> bool:
    """Whether ``git config`` writes a key of the same family — a redirecting
    key, or one whose value is a command git runs: the write plants a
    spelling a later call would run unseen (step4-rules-fix-3-C1-4). A read
    form — every ``--get*``, ``--list``/``-l``, the ``get`` and ``list``
    subcommands, and a lone key — writes nothing; a display option
    (``--show-*``, ``--name-only``, ``-z``) decides nothing of it (the
    findings WR-rules-bash-4 and WR-rules-bash-C1-1: the main session's
    ``git config remote.origin.url`` is a read, never a redirect)."""
    form, key = config_form(rest)
    if form != "write" or not key:
        return False
    return _redirecting_key(key) or _command_key(key)


def _git_dir_of(seg):
    """The git directory this segment's git call reads HEAD from: the last
    ``--git-dir`` option before any ``--`` — git takes the last one — or a
    ``GIT_DIR`` assignment — bare, or riding a wrapper's assignments. ``None``
    when none is given; ``""`` when one is given but cannot be resolved."""
    value = _git_dir_option(seg.args)
    if value is None:
        for name, assigned in seg.assignments:
            if name == "GIT_DIR":
                value = assigned
                break
    if value is None:
        return None
    return _resolve_dir(value, seg.where) or ""


def _git_dir_option(args):
    """The value of git's ``--git-dir`` option — separate or attached — or
    ``None`` when the arguments name none before any ``--``. The last one
    wins, as git's own (step4-rules-fix-3-C1-5)."""
    found = None
    previous = ""
    for arg in args:
        if previous == "--git-dir":
            found = arg
        if arg == "--":
            return found
        if arg.startswith("--git-dir="):
            found = arg[len("--git-dir="):]
        previous = arg
    return found


def _resolve_dir(value: str, where: str) -> str | None:
    """``value`` resolved against ``where``, symlinks followed; ``None`` when
    it names no guessable directory, and ``None`` again when the name exists
    nowhere yet (step4-rules-fix-3-C1-5)."""
    if not value or value.startswith("~") or value == "-" or "$" in value or "`" in value:
        return None
    if not value.startswith("/"):
        if not where:
            return None
        value = os.path.join(where, value)
    resolved = os.path.realpath(os.path.normpath(value))
    if not os.path.exists(resolved):
        return None
    return resolved


def not_plain_readable(seg) -> bool:
    """Whether an opaque git segment's hiding places all sit in free-text
    values: no substitution, no expansion outside one — in the arguments, a
    redirect target or an assignment — and the plain judgement can read the
    words git runs (S4R-rules-C1-1). One rule for every substitution span
    (the finding WR-rules-order-3): a span was either read into
    :class:`~vsdd.hooks.shell.Segment` ``inner`` and judged as commands of
    its own, or the segment was unread — ``inner`` ``None`` while a word
    holds a span — and the call is not plain, its span's raw text scanned by
    the position test, free-text values included."""
    if seg.inner is None and _word_spanned_text(seg.text):
        return False
    args = list(seg.args)
    values = free_text_value_words(args)
    for index, word in enumerate(args):
        if index in values:
            continue
        if "$" in word or "`" in word:
            return False
    if seg.inner is None:
        # an unread span of a redirect target or an assignment value; where
        # the interior was read, the plain judgement answers the fact
        # itself — a GIT_DIR whose value is a resolution failure fails
        # closed there
        for redirect in seg.redirects:
            if "$" in redirect.target or "`" in redirect.target:
                return False
        for _name, value in seg.assignments:
            if "$" in value or "`" in value:
                return False
    return True


def _word_spanned_text(word: str) -> bool:
    """Whether a word holds a ``$(...)`` or backtick span."""
    return "$(" in word or "`" in word


def command_values(seg) -> tuple[str, ...]:
    """The values git runs as commands on this call's behalf: the value of a
    command-running configuration key set by ``-c``/``--config-env`` or a
    ``GIT_CONFIG_KEY_N``/``GIT_CONFIG_VALUE_N`` pair, and of a command-running
    environment name (the finding WR-rules-order-C1-2, the open list of H5).
    The values are as typed, the parse's quote removal applied."""
    return config_value_commands(seg)[0]


def config_value_commands(seg) -> tuple[tuple[str, ...], bool]:
    """The command strings git runs on the call's behalf, and whether one of
    them cannot be read (the finding WR-rules-bash-5). Read are the value of
    a command-running key set by ``-c``/``--config-env``, of a
    ``GIT_CONFIG_KEY_N``/``..._VALUE_N`` pair and of ``GIT_CONFIG_PARAMETERS``,
    and of a command-running environment name. Unreadable — the flag that
    sends the call to the family ``git-other`` and to the position test —
    are: a ``--config-env=key=VARIABLE`` whose variable the segment does not
    assign (the value is in the environment); every ``include.path`` and
    ``includeIf.*.path`` key, whose value names a configuration file this
    reader does not parse; and a value that is itself a variable."""
    found: list[str] = []
    unreadable = False
    assigned = dict(seg.assignments)
    previous = ""

    def _key_value(key: str, value: str) -> None:
        nonlocal unreadable
        lowered = key.lower()
        if lowered == "include.path" or (
                lowered.startswith("includeif.") and lowered.endswith(".path")):
            # the value names a configuration file whose keys are not
            # parsed here: what git runs from it is not known
            unreadable = True
            return
        if not value:
            return
        if "$" in value or "`" in value:
            unreadable = True
            return
        if _command_key(key):
            found.append(value)

    for word in seg.args:
        if previous in ("-c", "--config-env"):
            key, _sep, value = word.partition("=")
            if previous == "--config-env":
                # the spaced form of --config-env names a variable exactly
                # as its attached form does, and the same predicate decides:
                # for a command key the value is the variable's assignment
                # on the segment, and an unassigned variable's value is in
                # the environment, unreadable here (the finding
                # WR-rules-bash-5). An inert key's value is a name, colour
                # or boolean git never runs, and stays plain either way —
                # the value's readability changes nothing it does (the
                # meeting with test_global_option_table_is_one:
                # commit_on_guarded keeps firing under it).
                if _command_key(key):
                    if "$" in value or "`" in value:
                        unreadable = True
                    elif value in assigned:
                        _key_value(key, assigned[value])
                    else:
                        unreadable = True
                else:
                    _key_value(key, value)
            else:
                _key_value(key, value)
            previous = ""
            continue
        if word.startswith("--config-env="):
            key, _sep, name = word[len("--config-env="):].partition("=")
            if "$" in name or "`" in name:
                unreadable = True
            elif name in assigned:
                _key_value(key, assigned[name])
            else:
                unreadable = True
            previous = ""
            continue
        previous = word
    paired: dict[str, str] = {}
    for name, value in seg.assignments:
        upper = name.upper()
        if upper.startswith("GIT_CONFIG_VALUE"):
            paired[upper[len("GIT_CONFIG_VALUE"):]] = value
    for name, value in seg.assignments:
        upper = name.upper()
        if upper in _ENV_RUNNERS:
            if value:
                found.append(value)
        elif upper.startswith("GIT_CONFIG_KEY"):
            key = value
            mate = paired.get(upper[len("GIT_CONFIG_KEY"):])
            if mate and _command_key(key):
                found.append(mate)
        elif upper == "GIT_CONFIG_PARAMETERS" and value:
            found.extend(_parameter_pair_values(value))
    return tuple(found), unreadable


#: One quoted chunk of a ``GIT_CONFIG_PARAMETERS`` value (git's own grammar:
#: `'key' 'value'` pairs).
_PARAMETER_CHUNK = re.compile(r"'([^']*)'|\"([^\"]*)\"")


def _parameter_pair_values(text: str) -> tuple[str, ...]:
    """The values of a ``GIT_CONFIG_PARAMETERS`` assignment: its quoted
    chunks in key, value pairs, each command-valued key's value read as the
    call's own (the finding WR-rules-bash-5)."""
    chunks = [first if first is not None else second
              for first, second in _PARAMETER_CHUNK.findall(text)]
    values: list[str] = []
    for position in range(0, len(chunks) - 1, 2):
        value = chunks[position + 1]
        if value and _command_key(chunks[position]):
            values.append(value)
    return tuple(values)


def span_at_reading_position(seg) -> bool:
    """Whether a substitution span of the git segment's words rides a word
    the position scan cannot spare: the program word, a global option before
    the verb (its value included), or the verb word — there the span may
    carry the very verb or the reach the scan reads (the finding
    WR-rules-order-C1-1). An operand span after a literal verb is data to
    git: its commands were judged as the segment's inner, or its raw text is
    scanned by the position test when unread."""
    if _word_spanned_text(seg.program or ""):
        return True
    args = list(seg.args)
    index, count = 0, len(args)
    while index < count:
        word = args[index]
        if word in GIT_GLOBAL_VALUE_OPTIONS and index + 1 < count:
            index += 2
            continue
        if word.startswith("-") and len(word) > 1:
            index += 1
            continue
        break
    verb_at = index
    for position in range(min(verb_at + 1, count)):
        if _word_spanned_text(args[position]):
            return True
    return False


# --- words, bearing, command strings ------------------------------------------------


def bearing(seg, program: str) -> bool:
    """Whether the segment could be running git: one of its words — after
    quote removal — is ``git`` or ends in ``/git`` (S4R-rules-C1-1). A parsed
    segment is tested on its program and its arguments as whole words —
    ``grep -rn "git push" .`` is no git call — and on the words of a command
    string its program runs, which are the words run as typed
    (step4-rules-fix-3-C1-8, step4-rules-fix-4-C2-4). The arguments of a data
    program are read for neither (step4-rules-fix-5-C1-1). An opaque segment
    is tested on its text, for it is all the parse has — unless the text's
    git words ride substitution spans that were read as commands of the
    segment's own and every git call they run is a read verb, which moves no
    branch wherever it runs: the segment is then no git call to judge at all
    (the finding WR-rules-order-7)."""
    if program == "git":
        return True
    if seg.opaque:
        if seg.inner is not None \
                and not any(word == "git" or word.endswith("/git")
                            for word in chunks(without_spans(seg.text))) \
                and _inner_reads_only(seg):
            return False
        return any(word == "git" or word.endswith("/git") for word in chunks(seg.text))
    if program in DATA_PROGRAMS:
        return False
    for word in (seg.program, *seg.args):
        if word == "git" or word.endswith("/git") or os.path.basename(word) == "git":
            return True
    for string in command_strings(seg):
        if any(part == "git" or part.endswith("/git") for part in string.split()):
            return True
    return False


def _inner_reads_only(seg) -> bool:
    """Whether every git call the segment's read interior runs is a read
    verb, literal, whose verb the reader answers plain (decision D3)."""
    for sub in seg.inner or ():
        if os.path.basename(sub.program or "") == "git":
            call = read(sub)
            if call is None or call.why != "" or call.verb not in READ_VERBS:
                return False
        if sub.opaque and sub.inner is None:
            return False  # an unread interior is nothing to promise
        if sub.inner is not None and not _inner_reads_only(sub):
            return False
    return True


def command_strings(seg) -> list[str]:
    """The command strings the segment's program runs, when it runs one: the
    ``-c`` operand of a runner that takes one there (``su``, ``flock``,
    util-linux ``script``), ``watch``'s command operand, and the operand of a
    shell word — ``sh``, ``bash``, ``dash``, ``zsh``, ``ksh`` — followed by a
    c-carrying option among the arguments. A data program's arguments are
    read for no string at all (decision ORCH-8,
    step4-rules-fix-4-C2-4, step4-rules-fix-5-C1-1)."""
    program = os.path.basename(seg.program) if seg.program else ""
    if program in DATA_PROGRAMS:
        return []
    found: list[str] = []
    runner = _runner_command_string(program, seg.args)
    if runner:
        found.append(runner)
    words_list = [seg.program, *seg.args] if seg.program else list(seg.args)
    for index, word in enumerate(words_list):
        if not word or os.path.basename(word) not in HEREDOC_SHELL_READERS:
            continue
        string = shell_command_string(words_list[index + 1:])
        if string:
            found.append(string)
    return found


def _runner_command_string(program: str, args) -> str | None:
    """The command string a runner runs by its own option (step4-rules-fix-5-C1-2)."""
    if program in COMMAND_OPTION_RUNNERS:
        for index, word in enumerate(args):
            if word == "-c" and index + 1 < len(args):
                return args[index + 1]
        return None
    if program == "watch":
        value_pending = False
        for word in args:
            if value_pending:
                value_pending = False
                continue
            if word in ("-n", "--interval"):
                value_pending = True
                continue
            if word.startswith("-") and len(word) > 1:
                continue
            return word
    return None


def names_path(word: str, where: str) -> bool:
    """Whether ``word`` names a file or directory on disk at ``where``, so a
    ``git checkout`` of it is a pathspec checkout, not a branch's
    (step4-rules-fix-3-C2-4)."""
    if not word or word.startswith("-"):
        return False
    text = word if word.startswith("/") else (
        os.path.join(where, word) if where else ""
    )
    try:
        return bool(text) and os.path.exists(text)
    except OSError:
        return False


def chunks(text: str) -> list[str]:
    """The words of one segment's text, quote and wrapper punctuation
    stripped, for the scans that read a segment whole."""
    return [word.strip("\"'`$(){};,") for word in text.split()]


# --- the plainness predicates, public (one home: finding WR-rules-order-13) ----------


def options_plain(verb, rest) -> bool:
    """Whether every option word of a governed verb's call is one the verb's
    table knows, spelled out in full (step4-rules-fix-3-C1-3)."""
    return _options_plain(verb, rest)


def config_directed(args, assignments) -> bool:
    """Whether a ``-c``/``--config-env`` pair or a ``GIT_CONFIG_KEY_*``
    assignment sets a key that redirects what a verb does: an ``alias.*``, a
    ``push.*``, a remote's push refspec — or a key whose value is a command
    git runs."""
    return _config_directed(args, assignments)


def config_write_redirects(rest) -> bool:
    """Whether ``git config`` writes a key of that family: the write plants a
    spelling a later call would run unseen."""
    return _config_write_redirects(rest)


def resolved_dir(value: str, where: str) -> str | None:
    """``value`` resolved against ``where``, symlinks followed; ``None`` when
    it names no guessable or existing directory. The one directory resolver
    (the finding WR-rules-order-13)."""
    return _resolve_dir(value, where)


def _git_dirs_of(root) -> list[str]:
    """The git directory a directory's ``.git`` names, resolved by the one
    reader of the pointer, ``gitfs.git_dir`` — whose pointer half
    ``gitfs.pointer_dir`` ``project.read_branch`` and
    ``project.main_checkout`` resolve through as well; readers beside
    these two and this one (``hooks.paths.linked_worktree_of``,
    ``state.mount``) still read the file with ``str.strip`` and are no part
    of the claim: the file's ``gitdir:`` target joined to the
    directory that holds the file when it is relative — git >= 2.48's
    ``worktree.useRelativePaths`` writes ``gitdir: ../<main>/.git/worktrees/n``,
    and the raw string would be opened against the hook process's working
    directory, not the place's (the finding WR-rules-order-C2-2) — normalized,
    or the ``.git`` directory itself; ``[]`` when there is none."""
    from . import gitfs

    directory = gitfs.git_dir(Path(str(root)))
    if directory is None:
        return []
    return [os.path.normpath(str(directory))]


def rebase_head_name(place: str, *, named_git_dir: bool = False) -> str:
    """The branch a rebase under way at ``place`` is rewriting, read from the
    rebase state of the git directory the place belongs to, as
    ``rebase-merge/head-name`` then ``rebase-apply/head-name`` (the finding
    WR-rules-order-C2-2). A working directory — the caller's own place — is
    resolved through its ``.git`` file or directory, and, when it holds none,
    through the worktree's, the nearest directory upwards that holds a
    ``.git``, as git resolves the worktree a place below the root belongs to;
    the working directory itself is never read, since git never takes rebase
    state from the working tree (the finding widen-rules-order-r4-C1-1). A
    git directory the command named outright — ``--git-dir``, ``GIT_DIR``,
    ``named_git_dir`` — stays as it is, and is not walked out of, and every
    candidate is accepted only as git's own discovery accepts one, through
    the one resolver in ``hooks.gitfs`` (the finding
    widen-rules-order-r4-C2-1). ``""`` when no rebase state sits there or the
    name cannot be read."""
    if not place:
        return ""
    if named_git_dir:
        # A directory the command named outright is read as it stands, only
        # when it passes git's own test of a git directory, and an absent or
        # unreadable name is judged as a guarded one (the finding
        # widen-rules-order-r4-C2-1).
        from . import gitfs

        bases = [place] if gitfs.is_git_directory(Path(place)) else []
    else:
        bases = _git_dirs_of(place)
        if not bases:
            # No ``.git`` at the place: it lies below the worktree root, as
            # ``<wt>/src`` does. The walk up finds the worktree the place
            # belongs to — the resolution merge_guard._place_key gives the
            # place too — and that worktree's ``.git`` file or directory
            # carries the rebase state (the finding WR-rules-order-C2-2).
            from . import gitfs

            root = gitfs.worktree_root(place)
            if root is not None:
                bases = _git_dirs_of(str(root))
    for base in bases:
        for stem in ("rebase-merge", "rebase-apply"):
            path = os.path.join(base, stem, "head-name")
            try:
                text = open(path, encoding="utf-8").read().strip()
            except OSError:
                continue
            if text:
                return text
    return ""
