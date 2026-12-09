"""The git words a caller walled from the holdout may not type (ORCH-697, row 72 (B);
[[topic:git-wall]], the wall's own page).

The state branch tracks the holdout in the project's own repository, git prints any commit a word of
a call names, and the read walls judge paths. So for a caller whose joined ``read_deny`` holds
``holdout``, ``rules/read_walls.py`` refuses a git call when :func:`refusal` answers a reason: a word
in a revision's place that is no HEAD form (W1), a call the wall cannot read or that redirects what
git reads (W2), an option that widens the call to every branch (W3), an operand of a verb that reads
only revisions (W4), a word of a verb that reads a revision or a path that is neither a HEAD form nor
a path that stands (W5), a revision-valued option's value (W6), the few words of the verbs it does
not judge that move a revision or a stash, give the state branch's history another name or place
(a branch's start point, a tag's object, ``worktree add`` of a state branch or of one at its commit,
``-f``, ``worktree move``) or print what a ref's object holds (a ``--format`` of ``%(raw)`` and
``%(*raw)``) (W7), and every other verb (W8). A long option word is read by every prefix git takes,
as each of the names it can mean, the strictest reading holding. The call's place is judged
too: the state directory, the project's git directory, a worktree whose HEAD is the state branch,
and a place whose HEAD is the state branch's commit while the state directory is a worktree of its
own.

Every function here reads the git call ``hooks/gitcmd.read`` gives and the segment the shell reader
gives, and the files git itself would read to find its directory; it asks git nothing, starts no
process and never raises: a fault of its own is a refusal, for the call could not be read. ``None``:
the wall has nothing to say, and every other rule judges the call as before.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

__all__ = [
    "HINT", "HINT_OPTION", "HINT_PLACE", "HINT_OTHER", "STATE_BRANCHES", "WIDENING", "NOT_JUDGED",
    "REVISIONS", "REVISION_OR_PATH", "PLAIN_ENV", "head_form", "verb_class", "exported_names",
    "call_places", "refusal", "verdict", "fix_for",
]

#: The branches whose HEAD is the state (``state/mount.py``'s ``STATE_BRANCH`` and ``RC_BRANCH``;
#: a test ties the two).
STATE_BRANCHES = ("factory-artifacts", "factory-artifacts-rc")

#: The fix line of a refusal whose reason is a word in a revision's place: the HEAD forms the
#: wall passes, and, for a comparison with the trunk, the ways that see what a story changed.
HINT = ("Name no revision but HEAD, HEAD~<n> or HEAD^ (`git show --stat HEAD`, `git log --stat -<n>`, "
        "`git diff HEAD~<n>..HEAD`), and put `--` before a path.")

_STEPS = r"(?:[~^][0-9]*)*"
_HEAD = re.compile("HEAD" + _STEPS)

#: (W3) The options that widen a call to every branch or read object names from elsewhere, refused
#: on every verb of (W4) and (W5); a long option word that is a prefix of one is refused too, for
#: git takes a unique prefix of a long option (``--batch-che``), but for the real options below,
#: which git reads as themselves.
WIDENING = frozenset({
    "--all", "--branches", "--remotes", "--tags", "--glob", "--reflog", "-g", "--walk-reflogs",
    "--stdin", "--alternate-refs", "--indexed-objects", "--not", "--bisect", "--exclude-hidden",
    "--batch", "--batch-check", "--batch-command", "--batch-all-objects",
})
_PREFIX_KEPT = frozenset({"--exclude", "--batch"})

#: (W7) The verbs whose words git never reads as a revision to print or to bring in: not judged,
#: but for the words :func:`_not_judged` names, read after ``--`` as before it.
NOT_JUDGED = frozenset({
    "status", "add", "mv", "rm", "ls-files", "clean", "check-ignore", "check-attr", "commit",
    "restore", "branch", "tag", "for-each-ref", "show-ref", "ls-remote", "remote", "config", "push",
    "fetch", "init", "version", "help", "gc", "fsck", "count-objects", "hash-object", "write-tree",
    "update-index", "checkout-index", "apply", "am", "rerere", "prune", "repack", "pack-refs",
    "maintenance", "stash", "worktree",
})

#: (W4) The verbs every operand of which stands in a revision's place, and the verbs that bring
#: another history in.
REVISIONS = frozenset({
    "rev-parse", "rev-list", "merge-base", "describe", "name-rev", "cat-file", "show-branch",
    "cherry", "range-diff", "verify-commit", "verify-tag", "diff-tree", "diff-index", "merge-tree",
    "whatchanged", "format-patch", "fast-export", "archive", "reflog", "bisect", "checkout", "switch",
    "reset", "merge", "cherry-pick", "rebase", "revert", "read-tree", "pull", "symbolic-ref",
})

#: Of them, the verbs that take no path: an operand after ``--`` is a revision too.
_NO_PATHS = frozenset({
    "rev-parse", "merge-base", "describe", "name-rev", "cat-file", "show-branch", "cherry",
    "range-diff", "verify-commit", "verify-tag", "merge", "cherry-pick", "rebase", "revert", "switch",
    "pull", "bisect", "read-tree", "merge-tree", "fast-export", "symbolic-ref", "reflog",
})

#: (W5) The verbs that read a revision or a path: where no ``--`` stands, a word that stands as a
#: path at the call's place is a path (git itself refuses a word that is both).
REVISION_OR_PATH = frozenset({"log", "show", "diff", "grep", "blame", "annotate", "shortlog", "ls-tree"})

#: The verbs that, with no operand, take the branch's upstream, which the wall cannot read; a
#: control option names none.
_UPSTREAM = frozenset({"merge", "rebase", "pull", "cherry"})
#: The control options of each verb of :data:`_UPSTREAM`, the verb's own options only
#: (fix-holdout-git-wall-r3-C1-1): ``merge`` holds ``--edit`` itself, so ``--edit-todo`` is not
#: its option, and a word is read as a control option only for the verb whose option it is.
_CONTROL = {
    "merge": frozenset({"--abort", "--continue", "--quit"}),
    "rebase": frozenset({"--abort", "--continue", "--skip", "--quit", "--edit-todo",
                         "--show-current-patch", "--root"}),
    "pull": frozenset(),
    "cherry": frozenset(),
}

#: The option words that take the NEXT word as their value, by verb (each measured at git 2.43 to
#: consume the word; an option not named here leaves the word an operand, which only refuses more).
_WALK = frozenset({"-n", "--max-count", "--skip", "--since", "--after", "--until", "--before",
                   "--max-age", "--min-age", "--author", "--committer", "--grep", "--exclude",
                   "--encoding", "--decorate-refs"})
_DIFF = frozenset({"-S", "-G", "-O", "-I", "--output", "--skip-to", "--rotate-to", "--find-object"})
_VALUED = {
    "log": _WALK | _DIFF | {"-L"},
    "show": _WALK | _DIFF | {"-L"},
    "shortlog": (_WALK - {"-n", "--committer", "--exclude", "--decorate-refs"}) | _DIFF,
    "rev-list": _WALK - {"--encoding", "--decorate-refs"},
    "diff": _DIFF, "diff-tree": _DIFF, "diff-index": _DIFF,
    "grep": frozenset({"-e", "-f", "-A", "-B", "-C", "-m", "--max-count", "--max-depth", "--threads",
                       "--context", "--after-context", "--before-context"}),
    "blame": frozenset({"-L", "--contents", "--ignore-revs-file", "--date", "--encoding"}),
    "annotate": frozenset({"-L", "--contents", "--ignore-revs-file", "--date", "--encoding"}),
    "rev-parse": frozenset({"--prefix", "--git-path", "--resolve-git-dir"}),
    "describe": frozenset({"--match", "--exclude", "--candidates"}),
    "name-rev": frozenset({"--refs", "--exclude"}),
    "checkout": frozenset({"-b", "-B", "--orphan"}),
    "switch": frozenset({"-c", "-C", "--orphan", "--create", "--force-create"}),
    "merge": frozenset({"-m", "--message", "-F", "--file", "-s", "--strategy", "-X",
                        "--strategy-option", "--into-name"}),
    "cherry-pick": frozenset({"-m", "--mainline", "-X", "--strategy", "--strategy-option"}),
    "revert": frozenset({"-m", "--mainline", "-X", "--strategy", "--strategy-option"}),
    "rebase": frozenset({"-s", "--strategy", "-X", "--strategy-option"}),
    "archive": frozenset({"-o", "--output", "--prefix", "--format", "--add-file"}),
    "format-patch": frozenset({"-o", "--output-directory", "-v", "--reroll-count", "--start-number",
                               "--subject-prefix"}),
    "range-diff": frozenset({"--creation-factor"}),
    "commit": frozenset({"-m", "--message", "-F", "--file", "--author", "--date", "-t", "--template",
                         "--trailer"}),
    "stash": frozenset({"-m", "--message", "--pathspec-from-file"}),
    "worktree": frozenset({"-b", "-B", "--reason"}),
    "branch": frozenset({"--contains", "--no-contains", "--merged", "--no-merged", "--points-at", "--sort",
                         "--format"}),
    "tag": frozenset({"-m", "--message", "-F", "--file", "-u", "--local-user", "--contains", "--no-contains",
                      "--merged", "--no-merged", "--points-at", "--sort", "--format", "--cleanup"}),
    "for-each-ref": frozenset({"--format", "--sort", "--count", "--points-at", "--contains", "--no-contains",
                               "--merged", "--no-merged", "--exclude"}),
    "push": frozenset({"-o", "--push-option", "--repo"}),
    "fetch": frozenset({"--depth", "--deepen", "--shallow-since", "--shallow-exclude", "-j", "--jobs",
                        "--negotiation-tip", "--server-option", "-o"}),
    "remote": frozenset({"-t", "-m"}),
}

#: (W6) The option words whose value IS a revision, by verb: the next word, the part after ``=``,
#: or, for a short option, the rest of its word.
_REVISION_VALUED = {
    "log": frozenset({"--default", "--ancestry-path"}),
    "show": frozenset({"--default", "--ancestry-path"}),
    "shortlog": frozenset({"--default", "--ancestry-path"}),
    "rev-list": frozenset({"--default", "--ancestry-path"}),
    "whatchanged": frozenset({"--default", "--ancestry-path"}),
    "rev-parse": frozenset({"--default"}),
    "blame": frozenset({"--ignore-rev"}),
    "annotate": frozenset({"--ignore-rev"}),
    "rebase": frozenset({"--onto"}),
    "format-patch": frozenset({"--base", "--interdiff", "--range-diff"}),
    "restore": frozenset({"-s", "--source"}),
    "commit": frozenset({"-C", "-c", "--reuse-message", "--reedit-message", "--fixup", "--squash"}),
    "check-attr": frozenset({"--source"}),
    "ls-files": frozenset({"--with-tree"}),
    "branch": frozenset({"-u", "--set-upstream-to"}),
}
#: Of them, the ones whose flag form (no ``=``) takes no value: only ``--x=<rev>`` carries one.
_ATTACHED_ONLY = frozenset({"--ancestry-path"})

#: (W7) The verbs whose operands :func:`_not_judged` reads by their place (a branch's start point, a
#: tag's object, a worktree's revision): a short bundle whose last letter takes a value consumes the
#: next word, as git reads it, so that the operands stand where git sees them.
_BUNDLED_VALUES = frozenset({"branch", "tag", "worktree", "for-each-ref"})
#: (W7) The format atoms that print what an object holds, and a ``*`` that reads the object a tag
#: names (``%(raw)``, ``%(*raw)``): refused in a ``--format`` of these verbs. The atoms that print
#: a commit's or a tag's message (``%(subject)``, ``%(contents)``, ``%(body)`` and their ``*``
#: forms) pass, as ``branch -v`` prints a message already — the hole the page names.
_FORMATTED = frozenset({"for-each-ref", "branch", "tag"})
_CONTENT_ATOMS = re.compile(r"%\(\s*\*?\s*raw(?::|\s*\))", re.IGNORECASE)
#: The letters of ``branch`` and ``tag`` that take a value, and of ``worktree add`` (``-b <new>``);
#: ``tag -n`` takes the rest of its word, if any.
_VALUE_LETTERS = {"branch": "u", "tag": "mFun", "worktree": "bB"}

#: The judged long option names of the verbs of (W7), beside the tables above: the names whose
#: answer the readers of those verbs judge (a listing, a delete, a force, the patch options of a
#: stash). A prefix git takes is read as the name (one resolver, ``(R1)``).
_BRANCH_LONGS = frozenset({"--delete", "--list", "--move", "--copy"})
_TAG_LISTING = frozenset({"--list", "--delete", "--verify", "--contains", "--no-contains", "--merged",
                          "--no-merged", "--points-at"})
_TAG_LONGS = _TAG_LISTING
_WORKTREE_LONGS = frozenset({"--force", "--detach", "--orphan"})
_STASH_LONGS = frozenset({"--patch", "--patch-with-stat", "--patch-with-raw", "--stat", "--numstat",
                          "--shortstat", "--name-only", "--name-status", "--raw", "--summary",
                          "--unified", "--dirstat", "--compact-summary", "--function-context",
                          "--word-diff", "--ext-diff", "--textconv"})

#: (ORCH-1843) git's own exact option words that are proper prefixes of a judged name of the
#: verb, measured at git 2.43.0 to leave the word behind them an operand (``--decorate``
#: before ``--decorate-refs`` of ``log`` and ``show``; ``--force`` before ``--force-create``
#: of ``switch``): git reads such a word as itself, so an exact name wins over the prefix it
#: is, and the word behind it is judged instead of eaten as the judged name's value. The
#: other pairs the tables held were measured to agree already (``--ignore-rev`` of ``blame``
#: and ``annotate``, ``--strategy`` of ``cherry-pick`` and ``revert``, ``--patch`` of
#: ``stash``: git consumes the next word where the wall does too).
_OWN_OPTIONS = {
    "log": frozenset({"--decorate"}),
    "show": frozenset({"--decorate"}),
    "switch": frozenset({"--force"}),
}


def _judged_tables(verb: str) -> tuple[frozenset, ...]:
    """The option-name tables of the wall for ``verb``: the names a long option word may stand
    for, whole or by a prefix git takes. One of git's own options whole (:data:`_OWN_OPTIONS`)
    stands for itself alone."""
    tables = [_VALUED.get(verb, frozenset()), _REVISION_VALUED.get(verb, frozenset()),
              _REFUSED_OPTIONS.get(verb, frozenset())]
    if verb in _FORMATTED:
        tables.append(frozenset({"--format"}))
    # diff's former {--no-index} table is gone (fix-holdout-git-wall-r3-C2-3): no reader took a
    # name from it -- the prefix refusal of `--no-ind` is `_split`'s own, and `--no-index` as a
    # whole word is `_operands`' pass.
    if verb in _UPSTREAM:
        tables.append(_CONTROL.get(verb, frozenset()))
    if verb == "stash":
        tables.append(_STASH_LONGS)
    if verb == "worktree":
        tables.append(_WORKTREE_LONGS)
    if verb == "branch":
        tables.append(_BRANCH_LONGS)
    elif verb == "tag":
        tables.append(_TAG_LONGS)
    if verb in _OWN_OPTIONS:
        # an exact name wins over the prefix it is (ORCH-1843): `--decorate` is git's own
        # option, and the word behind it is an operand git judges, not a value
        tables.append(_OWN_OPTIONS[verb])
    return tuple(tables)


def _meanings(verb: str, name: str) -> tuple[str, ...]:
    """The judged names a long option word stands for: the name itself when a table holds it, or
    every judged name it is a prefix of, three characters or more (git takes a long option by
    any prefix that names one option; ORCH-859, fix-holdout-git-wall-C1-1). An option word that
    is one of git's own options whole (:data:`_OWN_OPTIONS`, ``--decorate``, ``--force``) is
    that option and never a prefix of another name, so the word behind it is judged (ORCH-1843).
    An abbreviation of an option the wall does not judge (``--sta`` for ``log``'s ``--stat``)
    means nothing here."""
    if not name.startswith("--") or len(name) < 3:
        return ()
    tables = _judged_tables(verb)
    if any(name in table for table in tables):
        return (name,)
    return tuple(sorted({other for table in tables for other in table if other.startswith(name)}))


def _means(verb: str, word: str, names: frozenset[str]) -> bool:
    """Whether the option ``word`` stands for one of ``names`` for the verb, whole or by a prefix
    git takes. A fault of the reading is never a ``False`` answer (fix-holdout-git-wall-r3-C1-5):
    it raises, and the callers refuse the call a fault leaves unread."""
    return any(meaning in names for meaning in _meanings(verb, word.split("=", 1)[0]))


#: Options a walled caller may not give a verb at all: a program git runs that the wall cannot
#: read, a revision read from a file, another repository read in place of this one.
_REFUSED_OPTIONS = {
    "archive": ("--remote", "--exec"),
    "rebase": ("-x", "--exec"),
    "grep": ("-O", "--open-files-in-pager"),
    "blame": ("-S",),
    "annotate": ("-S",),
    "push": ("--all", "--branches", "--mirror", "--receive-pack", "--exec", "--repo"),
    "fetch": ("--update-head-ok", "-u", "--refmap", "--upload-pack"),
    "update-index": ("--cacheinfo", "--index-info"),
}

#: (W2) The GIT_ names that redirect nothing git reads: who commits, and the programs git shows or
#: edits with (a program that runs git itself is what the wall cannot see).
PLAIN_ENV = frozenset({
    "GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_AUTHOR_DATE", "GIT_COMMITTER_NAME",
    "GIT_COMMITTER_EMAIL", "GIT_COMMITTER_DATE", "GIT_TERMINAL_PROMPT", "GIT_OPTIONAL_LOCKS",
    "GIT_PAGER", "GIT_EDITOR", "GIT_SEQUENCE_EDITOR",
})
#: ``(R3)`` The names that redirect the configuration git reads: git reads its global
#: configuration at ``$HOME/.gitconfig`` and ``$XDG_CONFIG_HOME/git/config``, so an assignment or
#: an export of either points the call at a configuration the caller brought (ORCH-861).
_CONFIG_HOME = frozenset({"HOME", "XDG_CONFIG_HOME"})
_EXPORTERS = frozenset({"export", "declare", "typeset", "local", "readonly"})

#: (W2) The global options that redirect what git reads.
_REDIRECTING_GLOBALS = ("--git-dir", "--work-tree", "--namespace", "--super-prefix", "--config-env",
                        "--bare")

#: (W2) The reasons the git reader gives for a call it could not read that the wall refuses.
_UNREAD = frozenset({"hidden", "no_verb", "foreign_verb", "unreadable_verb", "config_redirect"})

#: The keys a push or a fetch, and a ``git config`` or ``git remote`` write, may not set: they
#: send the call's refs to a repository on disk, or mirror every branch.
_TRANSPORT_KEY = re.compile(r"(remote\..*\.(url|pushurl|mirror|fetch|push)|url\..*\.(insteadof|pushinsteadof)"
                            r"|receive\..*)", re.IGNORECASE)
_CONFIG_READS = frozenset({"--get", "--get-all", "--get-regexp", "--get-urlmatch", "-l", "--list",
                           "get", "list"})

#: A word that is one whole substitution of a plain git call that prints an id of HEAD's own history
#: when the wall passes that call (it is a segment of its own and judged as one), alone or as the
#: left side of a range to a HEAD form: no pipe, list, redirect or nested expansion inside.
_ID_OF_HEAD = re.compile(r"\$\(git(?: -C (?:'[^'$`()|;&<>]*'|[^\s'$`()|;&<>]+))? (?:rev-parse|merge-base)"
                         r"[^$`()|;&<>\n]*\)(?:\.\.\.?(?:HEAD" + _STEPS + r")?)?")

_STASH_PLAIN = frozenset({"push", "save", "pop", "apply", "drop", "list", "clear", "create"})
_STASH_PATCH = re.compile(r"-p|--patch|-u|--stat.*|--numstat|--shortstat|--name-only|--name-status|--raw"
                          r"|--summary|-U.*|--unified.*|--cc|-c|--dirstat.*|--compact-summary"
                          r"|--patch-with-.*|-W|--function-context|--word-diff.*|--ext-diff|--textconv")
_REFLOG_SUBCOMMANDS = frozenset({"show", "exists", "list", "expire", "delete"})


def head_form(word: str) -> bool:
    """(W1) HEAD with ``~`` and ``^`` steps only, their chains; two of them as a range (an empty side
    is HEAD); ``^`` before one; ``:<path>`` after one."""
    if word.startswith("^"):
        word = word[1:]
    left, colon, _path = word.partition(":")
    if colon:
        return bool(_HEAD.fullmatch(left))
    for separator in ("...", ".."):
        a, found, b = word.partition(separator)
        if found:
            return (a == "" or bool(_HEAD.fullmatch(a))) and (b == "" or bool(_HEAD.fullmatch(b)))
    return bool(_HEAD.fullmatch(word))


def verb_class(verb: str) -> str:
    """The class of a verb: ``not-judged`` (W7), ``revisions`` (W4), ``revision-or-path`` (W5) or
    ``refused`` (W8)."""
    if verb in NOT_JUDGED:
        return "not-judged"
    if verb in REVISIONS:
        return "revisions"
    if verb in REVISION_OR_PATH:
        return "revision-or-path"
    return "refused"


def _expanded(word: str) -> bool:
    return "$" in word or "`" in word


def exported_names(segments) -> tuple[str, ...]:
    """The names that redirect what git reads, which the command sets for the calls after it, at
    every depth: a program-less assignment, and a word of ``export``, ``declare``, ``typeset``,
    ``local`` and ``readonly`` — the GIT_ names outside :data:`PLAIN_ENV`, and the configuration
    homes of ``(R3)``. Never raises: a fault answers ``("?",)``, a name that refuses."""
    found: list[str] = []
    try:
        stack = list(segments or ())
        while stack:
            segment = stack.pop(0)
            if not segment.program:
                found.extend(name for name, _value in segment.assignments)
            elif os.path.basename(segment.program) in _EXPORTERS:
                found.extend(word.split("=", 1)[0] for word in segment.args)
            if segment.inner:
                stack.extend(segment.inner)
    except Exception:
        return ("?",)
    return tuple(name for name in found if name == "?" or name in _CONFIG_HOME
                 or (name.startswith("GIT_") and name not in PLAIN_ENV))


def enclosed_names(segments, target) -> tuple[str, ...]:
    """(``(W2)``, fix-holdout-git-wall-r3-C2-1) The redirecting names the programs between the
    command and ``target`` carry: a GIT_ name outside :data:`PLAIN_ENV`, ``HOME`` or
    ``XDG_CONFIG_HOME`` assigned on a segment whose interior the walk reaches ``target``
    through refuses every git call of that interior, at every depth below it; the names are
    carried to the interior's calls alone, never to a call beside the program, and a name of
    :data:`PLAIN_ENV` is no redirect. A function's body no walk reaches: the command that
    defines one whose words hold git is judged whole by :func:`function_rule` (the fifth
    round's (G2), which takes the place of the fourth round's reading of function bodies).
    The call's own assignments the segment carries are the callers' (:func:`refusal` reads
    them there). Never raises: a fault answers ``("?",)``, a name that refuses."""
    try:
        effect: dict[int, list[str]] = {}

        def carry(assignments) -> tuple[str, ...]:
            return tuple(name for name, _value in assignments
                         if name in _CONFIG_HOME
                         or (name.startswith("GIT_") and name not in PLAIN_ENV))

        def grow(names, got: tuple[str, ...]) -> list[str]:
            kept = list(names)
            for name in got:
                if name not in kept:
                    kept.append(name)
            return kept

        def emit(nodes, inherited) -> None:
            """The names ``inherited`` reach ``nodes`` with: each segment's own, through the
            interior nesting."""
            for segment in nodes:
                mine = grow(inherited, carry(segment.assignments))
                # a segment's own assignments are the callers': the names carried are the
                # programs ABOVE it only (the docstring's promise), so a break of the call's
                # own reading turns the cells that pin it — the rows fhgw-w2-git-assignment
                # and fhgw3-home-config, lost while this entry folded the own assignments in
                effect[id(segment)] = grow(effect.get(id(segment), []), tuple(inherited))
                if segment.inner:
                    emit(segment.inner, mine)

        emit(list(segments or ()), ())
        return tuple(effect.get(id(target), ()))
    except Exception:
        return ("?",)


def unread_interior(segment) -> str | None:
    """(``(W2)``, fix-holdout-git-wall-r4-C1-1 and r4-C1-2; the fifth round's (G1)) The unread
    words of a git call the shell reader never reads as segments, or ``None``: an interior
    neither reading enters — a segment that is opaque, has no inner and carries text, the
    predicate the read walls' own unread-string judgment uses — whose text holds ``git`` as
    a word anywhere. A word counts wherever it stands in the text: behind a reserved word, a
    wrapper, an assignment, a separator, inside a nested shell string. A top-level
    ``command``, ``xargs`` or ``eval`` segment with no command substitution in its text is
    judged by the command the wrapper runs instead (:func:`_wrapper_runs_git`,
    fix-holdout-git-wall-r5-C1-2): a ``git`` that is only the wrapped command's argument is
    no git call. A function definition's body the reader reads as the words of the keyword
    ``function``: the command that defines one is judged whole by :func:`function_rule` (the
    fifth round's (G2)), whose keyword wording stands for the definition's segment too. The
    words are the wall's own unread words, and the fix line they carry is
    :data:`HINT_OTHER`."""
    try:
        text = str(getattr(segment, "text", "") or "")
        if not (getattr(segment, "opaque", False)
                and getattr(segment, "inner", True) is None
                and text):
            return None
        program = str(getattr(segment, "program", "") or "")
        if program in _WRAPPER_JUDGED and not _substitution_in(text):
            if _wrapper_runs_git(program, getattr(segment, "args", ()),
                                 str(getattr(segment, "where", "") or "")):
                return ("this git call cannot be read (the shell reader cannot read the interior "
                        "it stands in), so the revisions it names cannot be judged")
            return None
        if _holds_git_word(text):
            return ("this git call cannot be read (the shell reader cannot read the interior "
                    "it stands in), so the revisions it names cannot be judged")
        return None
    except Exception:
        return None


#: (G1) A word of an unread text is ``git`` or ends in ``/git``, cut at blanks, line feeds and
#: the shell's separators and openers (``; & | ( ) { }``, the backquote, and behind ``$(``),
#: which the ``(`` cuts), and at a redirection's arrow (``<``, ``>``, the fifth round's
#: fix-holdout-git-wall-r4-C1-1: ``git</dev/null`` and ``git>/dev/stdout``), with quotes and
#: backslashes taken out: ``(git log)``, ``$(git log)``, ``;git``, ``if true; then git``,
#: ``sh -c "git log"`` and ``/usr/bin/git`` hold such a word; ``X=git``, ``legit``,
#: ``.git/config`` and the brace expansion ``{git,log}`` do not.
_GIT_WORD = re.compile(r"(?:^|[\s;&|(){}`$<>])(?:[^\s;&|(){}`$]*/)?git(?=$|[\s;&|(){}`<>])")
_QUOTED = re.compile(r"[\"'\\]")


def _holds_git_word(text: str) -> bool:
    """Whether ``text`` holds ``git`` as a word ANYWHERE — the test of (G1), the cut
    cost_y1_y2.py measures with."""
    return bool(text and _GIT_WORD.search(_QUOTED.sub("", text)))


#: (fix-holdout-git-wall-r5-C1-2) The wrappers whose opaque top segment the wall judges by
#: the command the wrapper runs: a command substitution in the segment's text is judged
#: whole still (``echo "$(command -v git)"`` is refused as the price, the page says so), a
#: plain wrapper is not. The reader marks a top-level ``command``, ``xargs`` or ``eval``
#: segment opaque with no inner, and a ``git`` that is only an argument of the command the
#: wrapper runs is no git call.
_WRAPPER_JUDGED = frozenset({"command", "xargs", "eval"})


def _substitution_in(text: str) -> bool:
    """Whether the text holds a command substitution: its words are judged whole."""
    return "$(" in text or "`" in text or "<(" in text


def _wrapper_runs_git(program: str, args, where: str, depth: int = 2) -> bool:
    """Whether the wrapper runs a git call of its own: ``git`` as its first word after the
    wrapper's own options and assignments. ``command -v`` and ``command -V`` run nothing;
    for ``xargs`` the first non-option word is the command it runs; ``eval``'s string is
    read as an interior, its segments judged the same way, the nesting bounded. A fault of
    the reading runs git, for the call could not be read."""
    try:
        words = [str(one) for one in (args or ())]
        rest = [one for one in words if not one.startswith("-")]
        if program == "command":
            if any(one in ("-v", "-V") for one in words):
                return False  # command -v and -V locate the command, they run nothing
            return bool(rest) and os.path.basename(rest[0]) == "git"
        if program == "xargs":
            return bool(rest) and os.path.basename(rest[0]) == "git"
        if depth <= 0:
            return False
        from . import shell

        parsed = shell.parse(" ".join(words), where or "/")
        for segment in shell.walk(parsed.segments):
            inner = str(getattr(segment, "program", "") or "")
            if not inner:
                if _holds_git_word(str(getattr(segment, "text", "") or "")):
                    return True
            elif os.path.basename(inner) == "git":
                return True
            elif inner in _WRAPPER_JUDGED and getattr(segment, "opaque", False):
                if _wrapper_runs_git(inner, getattr(segment, "args", ()), where, depth - 1):
                    return True
        return False
    except Exception:
        return True


#: (G2) A function definition's head, in the reader's own segments: a segment whose program
#: is ``function`` (the keyword form), or a ``name()`` head -- a segment with a program, no
#: arguments and no assignments, followed by the reader's empty ``()`` opener segment. The
#: reader folds the keyword body's words into the keyword segment and flattens a ``{...}``
#: body's segments after the opener, so a definition is read where the reader read it: no
#: regex over the raw text, and no here-document body or quoted string reads as command text.
_FUNCTION_DONE = ("fi", "done", "esac")
_FUNCTION_RESERVED = ("if", "then", "else", "elif", "while", "until", "for", "do", "case")


def _walked_depths(segments) -> list:
    """The segments of :func:`shell.walk`, each with the nesting depth of its own: the same
    walk, so a definition's body is read at the head's depth and an inner piece of a body
    segment is skipped (the wall judges it as a call of its own)."""
    out: list = []

    def emit(nodes, depth) -> None:
        for segment in tuple(nodes or ()):
            out.append((depth, segment))
            inner = getattr(segment, "inner", None)
            if inner:
                emit(inner, depth + 1)

    try:
        emit(segments, 0)
    except Exception:
        pass
    return out


def _empty_opener(segment) -> bool:
    """The reader's empty ``()`` opener segment: the parenthesis pair of a ``name()`` head,
    which the reader holds as a segment of its own (program and text empty, opaque, inner
    empty)."""
    return (str(getattr(segment, "program", "") or "") == ""
            and str(getattr(segment, "text", "") or "") == ""
            and bool(getattr(segment, "opaque", False))
            and not getattr(segment, "inner", None))


def _name_head(walked, at: int) -> bool:
    """A ``name()`` head: a segment with a program, no arguments and no assignments,
    followed by the reader's empty ``()`` opener segment. Whatever stands before the name
    (``then f``) and whatever characters the name has (``f.x``, ``f:x``) are the reader's
    own."""
    segment = walked[at][1]
    program = str(getattr(segment, "program", "") or "")
    if not program or program == "function":
        return False
    if getattr(segment, "args", None) or getattr(segment, "assignments", None):
        return False
    return at + 1 < len(walked) and _empty_opener(walked[at + 1][1])


def _leading_braces(text: str) -> int:
    """How many ``{`` the text opens at its head (``{ { true``, the reader's piece of a body
    with a nested group, opens two): a quoted brace rides a word's value and never the
    head."""
    count = 0
    for character in text:
        if character == "{":
            count += 1
        elif character in " \t":
            continue
        else:
            break
    return count


def _definition_words(walked, at: int) -> str:
    """The words of the definition whose head stands at ``walked[at]``, in the reader's own
    segments: the keyword's segment (its body's words ride in it), and past the head -- over
    the empty ``()`` opener of a ``name()`` head -- the segments to the body's close. The
    close is the brace depth the reader's segments speak (a leading ``{`` run opens, a lone
    ``}`` segment closes), a reserved word's terminator (``fi``, ``done``, ``esac``), the one
    segment of a ``(...)`` body, or a simple command's single segment; an unclosed body runs
    to the command's end. A segment's inner pieces are no body words: the wall judges them
    as calls of their own."""
    head = walked[at][1]
    keyword = str(getattr(head, "program", "") or "") == "function"
    level = walked[at][0]
    pieces = [str(getattr(head, "text", "") or "")]
    index = at + 1 if keyword else at + 2
    if index < len(walked) and getattr(walked[index][1], "inner", None) \
            and walked[index][0] > level:
        # a (...) body: the reader holds the subshell as one segment, its inner read as calls
        pieces.append(str(getattr(walked[index][1], "text", "") or ""))
        return " ".join(piece for piece in pieces if piece)
    depth = 0
    compound = None
    while index < len(walked):
        piece_level, segment = walked[index]
        if piece_level > level:
            index += 1
            continue
        text = str(getattr(segment, "text", "") or "")
        program = str(getattr(segment, "program", "") or "")
        opens = _leading_braces(text)
        close = program == "}"
        done = program == "" and text.strip() in _FUNCTION_DONE
        depth += opens - (1 if close else 0)
        pieces.append(text)
        if depth > 0:
            index += 1
            continue
        if opens or close:
            break  # the braced body's close, or an early one: the words read stand
        if compound is None:
            compound = (text.split(maxsplit=1)[:1] or [""])[0] in _FUNCTION_RESERVED
            if not compound:
                break  # a simple command's body: one segment
        if done:
            break
        index += 1
    return " ".join(piece for piece in pieces if piece)


def _redirecting_assignment(segments) -> bool:
    """(``(G2)``, clause (ii)) Whether any segment of the command, at any depth, assigns or
    exports a redirecting name: a ``GIT_`` name outside :data:`PLAIN_ENV`, ``HOME``,
    ``XDG_CONFIG_HOME``. A fault refuses."""
    try:
        stack = list(segments or ())
        while stack:
            segment = stack.pop(0)
            names = [name for name, _value in getattr(segment, "assignments", ()) or ()]
            if getattr(segment, "program", "") in _EXPORTERS:
                names.extend(word.split("=", 1)[0] for word in getattr(segment, "args", ()) or ())
            if any(name in _CONFIG_HOME
                   or (name.startswith("GIT_") and name not in PLAIN_ENV) for name in names):
                return True
            inner = getattr(segment, "inner", None)
            if inner:
                stack.extend(inner)
    except Exception:
        return True
    return False


def function_rule(command) -> str | None:
    """(``(W2)``, the fifth round's (G2), fix-holdout-git-wall-r4-C1-2; the heads read from
    the reader's own segments, fix-holdout-git-wall-r4-C1-2 and r5-C1-3 of the second pass)
    The closed function judgment over the whole command: when the command defines a
    function — the keyword ``function`` (any segment whose program is ``function``, at every
    depth) or a ``name()`` head (a segment with a program, no arguments and no assignments,
    followed by the reader's empty ``()`` opener) — whose definition's words up to its close
    (:func:`_definition_words`) hold ``git`` as a word of :func:`_holds_git_word`, every git
    call of the command is refused as unread where the keyword form is used, or where any
    segment of the command, at any depth, assigns or exports a redirecting name. The unread
    words stand for the body, whose placements no reading follows; the keyword's own wording
    stands for the keyword form. The reader segments no here-document body and no quoted
    string, so a keyword typed inside one is no definition. ``None`` when the command
    defines no such function. Never raises: a fault is the unread refusal."""
    try:
        walked = _walked_depths(getattr(command, "segments", ()))
        keyword = False
        named = False
        for at, _piece in enumerate(walked):
            if str(getattr(walked[at][1], "program", "") or "") == "function":
                keyword = True
            if _name_head(walked, at):
                named = True
        if not keyword and not named:
            return None
        if not keyword and not _redirecting_assignment(getattr(command, "segments", ())):
            return None
        for at, _piece in enumerate(walked):
            if str(getattr(walked[at][1], "program", "") or "") == "function" \
                    or _name_head(walked, at):
                if _holds_git_word(_definition_words(walked, at)):
                    if keyword:
                        return ("this git call cannot be read (the reader reads the keyword "
                                "`function` as the program and the body as its words), so the "
                                "revisions it names cannot be judged")
                    return ("this git call cannot be read (the shell reader cannot read the "
                            "interior it stands in), so the revisions it names cannot be judged")
        return None
    except Exception:
        return ("this git call cannot be read (the shell reader cannot read the interior "
                "it stands in), so the revisions it names cannot be judged")


def _chdir_words(globals_: tuple[str, ...]) -> list[str] | None:
    """The words of every ``-C`` of the call, in order (``-C <dir>`` and ``-C<dir>``)."""
    words: list[str] = []
    index = 0
    while index < len(globals_):
        word = globals_[index]
        if word == "-C" and index + 1 < len(globals_):
            words.append(globals_[index + 1])
            index += 2
            continue
        if word.startswith("-C") and len(word) > 2:
            words.append(word[2:])
        elif word in ("-c", "--git-dir", "--work-tree", "--namespace", "--super-prefix",
                      "--config-env", "--attr-source") and index + 1 < len(globals_):
            index += 1
        index += 1
    return words


def _unreadable_chdir(call) -> bool:
    """Whether a ``-C`` of the call is a word only the shell can read: an expansion, a tilde, ``-``."""
    return any(not word or _expanded(word) or word.startswith("~") or word == "-"
               for word in _chdir_words(call.globals))


def _glob_chdir(call, segment) -> bool:
    """Whether a ``-C`` of the call holds a glob character the shell expands (``(R2)``, ORCH-860):
    the reader could promise no place for the call, for it resolves an unquoted glob to nothing;
    a quoted one is a plain word, and the reader resolves it."""
    words = _chdir_words(call.globals)
    if not any(character in word for word in words for character in "*?["):
        return False
    where = getattr(segment, "where", "")
    return not where


def call_places(segment, call, candidates=(), unplaced=False, whole=True) -> tuple[str, ...]:
    """The directories the call stands at: the shell reader's place of a placed segment (every
    ``-C`` already joined, lexically), or each candidate placement of an unplaced one joined with
    the call's ``-C`` words; beside each, where a ``-C`` word holds ``..``, the physical place git
    changes to from the last absolute ``-C``. A segment placed by a move or a ``-C`` the shell
    expands is judged at the candidates the reader has, whole or not, the read walls' own limit for
    a variable and a substitution (``whole`` is the reader's word for it). ``()``: no place at all."""
    try:
        words = _chdir_words(call.globals)
        readable = not _unreadable_chdir(call)
        if not unplaced:
            places = [segment.where] if segment.where else []
        elif readable:
            places = [os.path.normpath(os.path.join(base, *words)) for base in candidates if base]
        else:
            places = [base for base in candidates if base]
        if readable and any(".." in Path(word).parts for word in words):
            absolute = [index for index, word in enumerate(words) if os.path.isabs(word)]
            if absolute:
                physical = os.path.realpath(words[absolute[-1]])
                for word in words[absolute[-1] + 1:]:
                    physical = os.path.realpath(os.path.join(physical, word))
                places.append(physical)
        return tuple(place for place in places if os.path.isabs(place))
    except Exception:
        return ()


def _within(path: str, outer: str) -> bool:
    """Whether ``path`` (resolved) is ``outer`` (resolved) or below it, by text or by identity."""
    real = os.path.realpath(path)
    top = os.path.realpath(outer)
    if real == top or real.startswith(top.rstrip(os.sep) + os.sep):
        return True
    if not os.path.exists(top):
        return False
    current = real
    while True:
        try:
            if os.path.exists(current) and os.path.samefile(current, top):
                return True
        except OSError:
            pass
        parent = os.path.dirname(current)
        if parent == current:
            return False
        current = parent


def _common_dir(git_dir: Path) -> str | None:
    """The common directory a git directory's refs and objects live in, resolved, or ``None``."""
    try:
        text = (git_dir / "commondir").read_text(encoding="utf-8").rstrip("\n").rstrip("\r")
    except FileNotFoundError:
        return os.path.realpath(git_dir)
    except (OSError, UnicodeDecodeError):
        return None
    if not text:
        return None
    return os.path.realpath(os.path.join(git_dir, text))


def _repository(place: str):
    """``(the git directory, its worktree or None)`` git finds for ``place`` — at each directory
    upward a ``.git`` naming a git directory, else the directory itself when it is one — or
    ``None`` when it finds none (the place is in no repository the files show)."""
    from . import gitfs

    current = Path(os.path.realpath(place))
    while True:
        if os.path.lexists(current / ".git"):
            found = gitfs.git_dir(current)
            if found is not None:
                return Path(found), current
        if gitfs.is_git_directory(current):
            return current, None
        if current.parent == current:
            return None
        current = current.parent


def _place_refusal(place: str, state_dir, project_root, judged: bool, hub: bool) -> str | None:
    """Why the place itself is refused: the state directory, the project's git directory, a
    worktree whose HEAD is the state branch, and a worktree whose HEAD is the state branch's
    commit under another name — the last only where the state directory is a worktree of its own
    (``(R15)``, ORCH-870); where it is a plain folder there is no state commit to compare. The
    history of another repository is the caller's own (``(R8)``, ORCH-866); what the wall cannot
    vouch for is a repository whose HEAD is an earlier state commit, the hole the page names."""
    from . import gitfs

    if state_dir and _within(place, str(state_dir)):
        return "the call stands in the state directory, whose HEAD is the state branch"
    if project_root and os.path.isdir(os.path.join(project_root, ".git")) and _within(
            place, os.path.join(project_root, ".git")):
        return "the call stands in the project's git directory, where HEAD may be the state branch's"
    found = _repository(place)
    if found is None:
        return None
    git_dir, _worktree = found
    head = gitfs.head_name(git_dir)
    if head is None:
        return "the HEAD of the call's repository cannot be read, so it may be the state branch"
    if head[0] == "branch" and head[1] in STATE_BRANCHES:
        return f"the call stands in a worktree whose HEAD is the state branch {head[1]}"
    if judged and state_dir and _is_own_worktree(state_dir):
        # a branch or a detached worktree made at the state branch's tip (fix-holdout-git-wall-C1-1):
        # the commit HEAD names, read from the files git reads, is the state directory's own
        tip = gitfs.head_sha(state_dir)
        if tip and gitfs.head_sha(place) == tip:
            return "the call stands in a worktree whose HEAD is the state branch's commit"
    return None


def _is_own_worktree(state_dir) -> bool:
    """Whether the state directory is a worktree of its own: its own ``.git`` stands and the
    worktree root gitfs finds for it is the state directory itself (``(R15)``). A fault of the
    reading is never a ``False`` answer (fix-holdout-git-wall-r3-C1-5): the state's-commit rule
    then treats the state directory as its own worktree, and refuses."""
    try:
        from . import gitfs

        if not os.path.lexists(Path(state_dir) / ".git"):
            return False
        root = gitfs.worktree_root(state_dir)
        try:
            return root is not None and os.path.samefile(root, state_dir)
        except OSError:
            return False  # a root that is not there is not the state directory's own
    except Exception:
        return True


def _split(verb: str, rest):
    """``(options, operands before --, operands after --, revision-valued values, refused options,
    whether a -- stands)`` of the words after the verb. A long option word is read as every judged
    name it stands for, whole or by a prefix git takes, and the strictest reading holds
    (``(R1)``: refused when one refuses, its value judged when one takes a revision)."""
    valued = _VALUED.get(verb, frozenset())
    revision_valued = _REVISION_VALUED.get(verb, frozenset())
    refused_options = _REFUSED_OPTIONS.get(verb, ())
    bundled = verb in _BUNDLED_VALUES
    options, before, after, values, refused = [], [], [], [], []
    ended = literal = False
    index = 0
    while index < len(rest):
        word = rest[index]
        following = rest[index + 1] if index + 1 < len(rest) else None
        if ended:
            after.append(word)
        elif word == "--":
            ended = True
        elif literal or not word.startswith("-") or word == "-":
            before.append(word)
        elif word == "--end-of-options":
            literal = True  # every later word before `--` is an operand, a dash first or not
        else:
            options.append(word)
            name, equal, value = word.partition("=")
            if name.startswith("--"):
                meanings = _meanings(verb, name)
                if verb == "diff" and 2 < len(name) < len("--no-index") \
                        and "--no-index".startswith(name):
                    # git reads `--no-index` only as the whole word and takes a prefix for
                    # another option of the diff, so whether the operands stand in the
                    # no-index mode is not the wall's to tell: the strictest reading holds
                    # (fix-holdout-git-wall-r3-C1-1)
                    refused.append(name)
                if any(one in refused_options for one in meanings):
                    refused.append(name)
                if equal:
                    if any(one in revision_valued for one in meanings):
                        values.append(value)
                elif any(one in revision_valued and one not in _ATTACHED_ONLY for one in meanings):
                    if following is not None:
                        values.append(following)
                        index += 1
                elif any(one in valued for one in meanings) and following is not None:
                    index += 1
            else:
                index += _short(word, following, valued, revision_valued, refused_options, values, refused,
                                bundled)
        index += 1
    return options, before, after, values, refused, ended


def _short(word, following, valued, revision_valued, refused_options, values, refused, bundled=False) -> int:
    """One short option word: its letters are flags up to the first that takes a value, which
    takes the rest of the word (``-sfactory-artifacts``), or the next word when the rest is
    empty. A refused letter refuses; a revision-valued letter's value is judged; the next word is
    consumed only for a word that is exactly a value-taking option (a bundle consumes nothing,
    which only leaves more operands to judge) but, for a verb of (W7) whose operands are judged by
    their place (``bundled``), a bundle whose last letter takes the next word (``tag -am <msg>``,
    ``worktree add -fb <new>``), as git reads it. Answers how many words more it consumed."""
    consuming = {one[1] for one in valued if len(one) == 2}
    revision = {one[1] for one in revision_valued if len(one) == 2}
    refusing = {one[1] for one in refused_options if len(one) == 2}
    for at in range(1, len(word)):
        letter = word[at]
        if letter in refusing:
            refused.append("-" + letter)
            return 0
        if letter in revision:
            if word[at + 1:]:
                values.append(word[at + 1:])
                return 0
            if following is not None:
                values.append(following)
                return 1
            return 0
        if letter in consuming:
            last = word == "-" + letter or (bundled and at == len(word) - 1)
            return 1 if last and following is not None else 0
    return 0


def _widening(options) -> str | None:
    for word in options:
        name = word.split("=", 1)[0]
        if name in WIDENING:
            return name
        if name.startswith("--") and len(name) > 2 and name not in _PREFIX_KEPT and any(
                one.startswith(name) for one in WIDENING):
            return name
    return None


def _stands(word: str, places) -> bool:
    """Whether ``word`` stands as a path at every place of the call."""
    return bool(places) and all(os.path.lexists(os.path.join(place, word)) for place in places)


def _local_repository(word: str, places) -> bool:
    """Whether a push's repository word names a repository on disk: ``.``, a path, a ``file:``
    address, or a directory that stands at the call's place."""
    if word in (".", "..") or word.startswith(("/", "./", "../", "~", "file:")):
        return True
    if "://" in word:
        return False
    if re.match(r"^[^/]*:", word):
        return False  # host:path, the scp form
    return "/" in word or _stands(word, places)


def _letters(options, verb) -> tuple[set, list]:
    """The short letters of the option words (each bundle's up to the first that takes a value,
    that one included) and the judged long option names each word stands for, of a verb of (W7)."""
    takes = _VALUE_LETTERS.get(verb, "")
    letters, longs = set(), []
    for word in options:
        if word.startswith("--"):
            longs.extend(_meanings(verb, word.split("=", 1)[0]))
            continue
        for letter in word[1:]:
            letters.add(letter)
            if letter in takes:
                break
    return letters, longs


def _formats(rest) -> list[str]:
    """The values of every ``--format`` (or every prefix git takes for it, ``--f``, ``--fo``,
    ``--form``) before ``--``: attached or the next word."""
    found, index = [], 0
    while index < len(rest):
        word = rest[index]
        if word == "--":
            break
        name, equal, value = word.partition("=")
        if len(name) >= 3 and "--format".startswith(name):
            if equal:
                found.append(value)
            elif index + 1 < len(rest):
                found.append(rest[index + 1])
                index += 1
        index += 1
    return found


def _raw_rest(call, segment) -> tuple[str, ...]:
    """The words after the verb as the segment holds them, a ``$(...)`` kept (the git reader's
    ``rest`` drops it): the words of (W7) the wall reads are judged as typed. When the segment
    and the read call disagree on the words — the call could not be read after all — the fault
    raises, and the callers' refuse answers the unread refusal
    (fix-holdout-git-wall-C2-1: a silent fallback flattered the reading)."""
    words = tuple(segment.args)
    start = len(call.globals) + 1
    if len(words) != start + len(call.rest):
        raise ValueError("this git call could not be read: the words after the verb disagree")
    return words[start:]


def _head_or_id(word: str) -> bool:
    """A HEAD form, or one whole ``$(git rev-parse|merge-base ...)`` whose call is judged as a
    segment of its own (W2)."""
    return head_form(word) or bool(_ID_OF_HEAD.fullmatch(word))


def _expansion_in(words) -> str | None:
    """The first word that holds an expansion: a word of a verb of (W7) the wall reads after all
    is one it cannot read, so it may name the state branch (but an id of HEAD, as in (W2))."""
    for word in words:
        if _expanded(word) and not _ID_OF_HEAD.fullmatch(word):
            return f"`{word[:40]}` is an expansion, so the revision or the repository it may name cannot be judged"
    return None


def _splittable(word: str) -> bool:
    """Whether a lone operand's expansion may split into two words as the shell reads it: a word
    that is one expansion whole (a dollar or a backtick word), whose parts the shell would count
    (``(R6)``)."""
    return word[:1] in ("$", "`")


def _branch(letters, longs, operands) -> str | None:
    """(W7) A branch made, copied or renamed from a revision other than HEAD gives the state
    branch's history a name a worktree checks out; a delete and a listing (``--list``) keep their
    answer. An expansion in an operand from the second on is refused: it may hold the start
    point, or two words (``(R6)``); a copy or a rename is refused only when an operand names a
    state branch or holds an expansion the shell can split; a lone operand that is one
    expansion whole is refused whatever its quoting (``(F1b)``, fix-holdout-git-wall-r3-C2-2:
    the reader holds no word's quoting, and the shell would count the expansion's parts)."""
    if letters & set("dD") or "--delete" in longs:
        return None
    if "l" in letters or "--list" in longs:
        return None
    if letters & set("mMcC") or "--move" in longs or "--copy" in longs:
        for word in operands:
            if _expanded(word) and _splittable(word):
                return _expansion_in((word,))
        for word in operands:
            name = word[5:] if word.startswith("refs/heads/") else word
            if name in STATE_BRANCHES:
                return (f"`{name}` is a state branch, which the copy or the rename names anew")
        return None
    why = _expansion_in(operands[1:])
    if why is not None:
        return why
    if len(operands) == 1 and _expanded(operands[0]) and _splittable(operands[0]):
        return _expansion_in((operands[0],))
    for word in operands[1:]:
        if not _head_or_id(word):
            return f"`{word}` names a revision other than HEAD, from which the branch would start"
    return None


def _tag(letters, longs, operands) -> str | None:
    """(W7) A tag made on an object other than HEAD's names it for every reader of a ref (a
    format of its contents, ``tag -l --format=%(raw)``); a listing, a delete and a verify keep
    their answer. An expansion in an operand from the second on is refused: it may hold the
    object, or two words (``(R6)``); a lone operand that is one expansion whole is refused
    whatever its quoting (``(F1b)``, fix-holdout-git-wall-r3-C2-2), for it may split into
    two; one holding more than the expansion (``git tag "v$V"``) answers as the base gives."""
    if letters & set("ldvn") or any(name in _TAG_LONGS for name in longs):
        return None
    why = _expansion_in(operands[1:])
    if why is not None:
        return why
    if len(operands) == 1 and _expanded(operands[0]) and _splittable(operands[0]):
        return _expansion_in((operands[0],))
    for word in operands[1:]:
        if not _head_or_id(word):
            return f"`{word}` names an object other than HEAD's, which the tag would name"
    return None


def _worktree(letters, longs, operands, rest, places=(), state_dir=None, unreadable=False) -> str | None:
    """(W7) ``worktree add`` checks out a revision: one other than HEAD, and a branch already
    checked out (``-f``) are refused. With no revision and none of ``-b``, ``-B``, ``--detach``,
    ``--orphan``, the branch the path's last part names is judged from the files: refused when it
    is a state branch or stands at the state branch's commit (``(R7)``); where the call's place
    cannot be read — a ``-C`` the shell expands, an unquoted glob or an expansion — it is
    refused (``(F8)``, fix-holdout-git-wall-r3-C1-6: the rule reads the branch from the files
    of a place, and where no place can be read it has nothing to read). ``worktree move`` can
    carry the state worktree out of the state directory."""
    sub = operands[0] if operands else ""
    if sub == "move":
        return "`git worktree move` can carry the state worktree out of the state directory"
    if sub != "add":
        return None
    if unreadable:
        return "the place of the call cannot be read (a -C the shell expands), so it may be the state directory"
    why = _expansion_in(list(rest))
    if why is not None:
        return why
    if "f" in letters or "--force" in longs:
        return "`git worktree add --force` checks out a branch another worktree holds, the state branch among them"
    words = operands[1:]
    for word in words[1:]:
        if not _head_or_id(word):
            return f"`{word}` names a revision other than HEAD"
    plain = letters & set("bBd") or "--detach" in longs or "--orphan" in longs
    if len(words) < 2 and not plain:
        name = words[0].rstrip("/").rsplit("/", 1)[-1] if words else ""
        return _worktree_of_branch(name, places, state_dir)
    return None


def _branch_commit(git_dir: Path, name: str) -> str | None:
    """The commit the branch ``name`` stands at, from the files git reads: the loose ref under
    the ref store (the common directory), then a packed ref. ``None`` when the files do not
    resolve the name (git refuses it; the call passes)."""
    if not re.fullmatch(r"[A-Za-z0-9._\-]+(/[A-Za-z0-9._\-]+)*", name) or ".." in name:
        return None
    store = _common_dir(git_dir)
    if store is None:
        return None
    try:
        text = (Path(store) / "refs" / "heads" / name).read_text(encoding="utf-8").strip()
    except (OSError, UnicodeDecodeError):
        text = ""
    if re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", text):
        return text
    try:
        lines = (Path(store) / "packed-refs").read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return None
    for line in lines:
        sha, _, target = line.partition(" ")
        if target == "refs/heads/" + name and re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", sha):
            return sha
    return None


def _worktree_of_branch(name, places, state_dir) -> str | None:
    """(W7, ``(R7)``) ``worktree add <path>`` with no revision checks out the branch the path's
    last part names: refused when it is a state branch's name or names a branch whose commit is
    the state branch's, read from the files. A name the files do not resolve git refuses
    itself, and where the state directory is no worktree of its own there is no commit to
    compare: the call passes."""
    if not name or not state_dir or not places:
        return None
    found = _repository(places[0])
    if found is None:
        return None
    sha = _branch_commit(found[0], name)
    if sha is None:
        return None
    if name in STATE_BRANCHES:
        return ("`git worktree add <path>` with no revision checks out the branch the path's last part "
                f"names ({name}, a state branch)")
    from . import gitfs

    tip = gitfs.head_sha(state_dir)
    if tip and sha == tip:
        return ("`git worktree add <path>` with no revision checks out the branch the path's last part "
                "names, and it stands at the state branch's commit")
    return None


def _not_judged(verb, rest, places, call, state_dir=None, segment=None) -> str | None:
    """(W7) The words of a verb it does not judge that move a revision or a stash, give the state
    branch's history another name or place, send the call's refs to a repository on disk, or
    print what an object holds. Every check reads the words after ``--`` with those before it."""
    options, before, after, values, refused, _ended = _split(verb, rest)
    operands = before + after
    if refused:
        return f"`{refused[0]}` of `git {verb}` reads or moves objects the wall cannot judge"
    for value in values:
        if not head_form(value):
            return f"`{value}` names a revision other than HEAD"
    letters, longs = _letters(options, verb)
    if verb in _FORMATTED:
        for value in _formats(rest):
            if _expanded(value) or _CONTENT_ATOMS.search(value):
                return f"`--format={value[:40]}` prints what the objects the refs name hold"
    if verb in ("branch", "tag"):
        return _branch(letters, longs, operands) if verb == "branch" else _tag(letters, longs, operands)
    if verb == "stash":
        sub = before[0] if before else ""
        if sub and sub not in _STASH_PLAIN:
            return f"`git stash {sub}` reads or stores a stash by its name"
        names = before[1:] if sub in ("", "push", "save") else operands[1:]
        why = None if sub in ("", "push", "save") else _expansion_in(names)
        if why is not None:
            return why
        if sub in ("pop", "apply", "drop") and names:
            return f"`{names[0][:40]}` names a stash, which may be another's"
        if any(word.startswith("stash@") or word.isdigit() or word.startswith("refs/") for word in names):
            return "the call names a stash"
        if sub == "list" and any(_STASH_PATCH.fullmatch(word.split("=", 1)[0]) or _means(verb, word, _STASH_LONGS)
                                 for word in options):
            return "`git stash list` with a patch prints the stashes' contents"
        return None
    if verb == "worktree":
        return _worktree(letters, longs, operands, rest, places, state_dir,
                         _unreadable_chdir(call) or _glob_chdir(call, segment))
    if verb == "push":
        keys = [key for key in call.config_keys if _TRANSPORT_KEY.fullmatch(key)]
        if keys:
            return f"-c {keys[0]} sends the push where the wall cannot see"
        why = _expansion_in(operands)
        if why is not None:
            return why
        if operands and _local_repository(operands[0], places):
            return f"`{operands[0]}` is a repository on disk, which the push would give the call's refs"
        return None
    if verb == "fetch":
        keys = [key for key in call.config_keys if _TRANSPORT_KEY.fullmatch(key)]
        if keys:
            return f"-c {keys[0]} redirects the fetch"
        why = _expansion_in(operands)
        if why is not None:
            return why
        for word in operands[1:]:
            if ":" in word:
                return f"`{word}` writes a fetched revision under a name"
        return None
    if verb == "remote":
        if operands[:1] in (["add"], ["set-url"]):
            if any(word.startswith("--mirror") for word in options):
                return "`git remote add --mirror` mirrors every branch"
            why = _expansion_in(operands)
            if why is not None:
                return why
            if _local_repository(operands[-1], places):
                return f"`{operands[-1]}` is a repository on disk"
        return None
    if verb == "config":
        if not any(word in _CONFIG_READS for word in options + operands[:1]):
            why = _expansion_in(operands[:1])  # the key, or words the shell splits into a key and a value
            if why is not None:
                return why
            for word in operands:
                if _TRANSPORT_KEY.fullmatch(word):
                    return f"`{word}` sends a push or a fetch where the wall cannot see"
        return None
    return None


def refusal(call, segment, places, *, state_dir=None, project_root=None, exported=(), hub=False,
            enclosed=()) -> str | None:
    """Why the wall refuses this git call for a caller walled from the holdout, or ``None``.
    ``places``: the directories the call stands at (:func:`call_places`; empty when they cannot be
    read). ``exported``: the names the command sets for the calls after it
    (:func:`exported_names`). ``enclosed``: the redirecting names the programs between the command
    and this call carry to the call's interior (:func:`enclosed_names`, ``(W2)``). Never raises:
    a fault of its own answers a refusal."""
    try:
        return _refusal(call, segment, tuple(places), state_dir, project_root, tuple(exported), hub,
                        tuple(enclosed))
    except Exception:
        return "this git call could not be read, so the revisions it names cannot be judged"


def verdict(call, segment, places, *, state_dir=None, project_root=None, exported=(), hub=False,
            enclosed=()) -> tuple:
    """Why the wall refuses this git call, with the fix line its kind asks (``(R9)``, ORCH-867):
    a word in a revision's place, a place, an option or a name that redirects or runs a program,
    a verb or a form the wall does not read. See :func:`refusal` for the arguments. Never raises:
    a fault of its own answers a refusal."""
    try:
        why = _refusal(call, segment, tuple(places), state_dir, project_root, tuple(exported), hub,
                       tuple(enclosed))
        return why, fix_for(why)
    except Exception:
        why = "this git call could not be read, so the revisions it names cannot be judged"
        return why, HINT_OTHER


#: The fix line of a refusal, by its kind (``(R9)``): the words of the reason decide which of
#: the four the caller is told, and a word in a revision's place is the default.
HINT_OPTION = "Drop the option or the name that redirects what git reads, or runs a program."
HINT_PLACE = "Run the call in the story's or the project's own tree."
HINT_OTHER = "The wall does not read this verb or form; run it in your own terminal."
#: The kinds of the exact reasons, given where each reason is made (ORCH-867): a ``worktree add``
#: of a state branch's name (``_worktree_of_branch``) and a ``worktree move`` (``_worktree``) are
#: forms the wall does not read, though the call stands in the project's own tree already; a
#: ``stash list`` with a patch (``_not_judged``) is answered by dropping the patch; a named stash
#: is a form the wall does not read.
_KINDS_EXACT = {
    "`git worktree move` can carry the state worktree out of the state directory": HINT_OTHER,
    "`git worktree add <path>` with no revision checks out the branch the path's last part "
    "names (factory-artifacts, a state branch)": HINT_OTHER,
    "`git worktree add <path>` with no revision checks out the branch the path's last part "
    "names, and it stands at the state branch's commit": HINT_OTHER,
    "`git stash list` with a patch prints the stashes' contents": HINT_OPTION,
    "the call names a stash": HINT_OTHER,
}
_MARKS_OPTION = ("redirects what git reads", "redirects the configuration git reads",
                 "is set for the calls", "widens the call", "reads or moves objects the wall cannot judge",
                 "reads what the wall cannot judge", "prints what the objects", "sends the push",
                 "sends a push or a fetch", "redirects the fetch", "sets the branch's upstream",
                 "prints the stashes' contents")
_MARKS_PLACE = ("the call stands in", "place of the call", "may be the state branch")
_MARKS_OTHER = ("cannot be read (", "could not be read", "brings another history in",
                "takes the branch's upstream", "reads objects by their ids", "repository on disk",
                "names a stash")


def fix_for(why: str) -> str:
    """The fix line the reason's kind asks for (``(R9)``): an option or a name that redirects or
    runs a program is dropped, a place is answered by running in the tree of the work, a verb or
    form the wall does not read is for the person's own terminal, and a word in a revision's
    place gets the HEAD forms. The exact reasons carry their kind from where they are made."""
    if why is None:
        return HINT
    kind = _KINDS_EXACT.get(why)
    if kind is not None:
        return kind
    for mark in _MARKS_OPTION:
        if mark in why:
            return HINT_OPTION
    for mark in _MARKS_PLACE:
        if mark in why:
            return HINT_PLACE
    for mark in _MARKS_OTHER:
        if mark in why:
            return HINT_OTHER
    return HINT


def _attached_config_keys(globals_) -> tuple[str, ...]:
    """The keys of an attached ``-c<key>=<value>`` of the call (fix-holdout-git-wall-r3-C2-3):
    the git reader reads the separated form's keys alone, and git reads the attached form as the
    key it is, so the upstream reader judges it too."""
    try:
        return tuple(word[2:].split("=", 1)[0] for word in tuple(globals_)
                     if word.startswith("-c") and len(word) > 2)
    except Exception:
        return ()


def _upstream_refusal(verb, places, config_keys=()) -> str | None:
    """(``(R7)``, ORCH-865) A bare ``merge``, ``rebase``, ``pull`` or ``cherry`` takes the current
    branch's upstream: the branch from HEAD's file, its ``remote`` and ``merge`` from the
    repository's config file — one small function over one file, no process, no include followed.
    Refused when the call carries a ``-c`` key under ``branch.`` or ``remote.`` (git takes the
    upstream from it too, fix-holdout-git-wall-r3-C1-2), when the merge ref names a state branch
    or HEAD by any spelling git reads, when the remote is not a plain remote name, when the
    branch's section holds more than one ``merge`` (git takes every value) and when either cannot
    be read; passed otherwise. The base's merge guard still answers at the root."""
    from . import gitfs

    why = f"`git {verb}` with no revision takes the branch's upstream, which the wall cannot read"
    for key in config_keys:
        low = key.lower()
        if low.startswith("branch.") or low.startswith("remote."):
            return f"-c {key} sets the branch's upstream, which the wall cannot read"
    if not places:
        return why
    found = _repository(places[0])
    if found is None:
        return why
    git_dir, _worktree = found
    head = gitfs.head_name(git_dir)
    if head is None or head[0] != "branch":
        return why
    text = _config_text(git_dir)
    if text is None:
        return why
    read = _branch_config(text, head[1])
    if read is None:
        return why
    remote, merge, multi = read
    name = merge.rsplit("/", 1)[-1]
    if name in STATE_BRANCHES:
        return f"`git {verb}` takes the branch's upstream, and it is the state branch {name}"
    if remote == "." and merge != "refs/heads/" + head[1]:
        return (f"`git {verb}` takes the branch's upstream from the repository itself, which the "
                "wall cannot read")
    if remote != "." and ("/" in remote or ":" in remote or "\\" in remote
                          or remote.startswith("~") or remote == ".."):
        return (f"`git {verb}` takes the branch's upstream from {remote}, which the "
                "wall cannot read")
    if multi:
        return f"`git {verb}` takes the branch's upstream from more than one merge ref, which the wall cannot read"
    if merge == "HEAD":
        return f"`git {verb}` takes the branch's upstream HEAD, which the wall cannot read"
    return None


def _config_text(git_dir) -> str | None:
    """The repository's configuration file, one file: at the common directory, where git keeps it."""
    try:
        return (Path(_common_dir(git_dir)) / "config").read_text(encoding="utf-8")
    except Exception:
        return None


_HEADER = re.compile(r'\[\s*([A-Za-z0-9.-]+)(?:\s+"((?:[^"\\]|\\.)*)")?\s*\]')


def _branch_config(text: str, branch: str):
    """The ``(remote, merge, multi)`` of the branch's own section of one config file, the last key
    winning as git reads, ``multi`` telling whether the section holds more than one distinct
    ``merge`` (the key is multi-valued and git takes every value, so one value would flatter the
    reading; fix-holdout-git-wall-r3-C1-2), or ``None`` when the file holds an ``include`` (not
    followed, so the reading would miss what git reads) or a section in no form git writes. The
    dotted header ``[branch.<name>]`` is the section of ``<name>`` as git reads it."""
    remote = merge = None
    merges: list[str] = []
    ours = False
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith(("#", ";")):
            continue
        if stripped.startswith("["):
            found = _HEADER.fullmatch(stripped)
            if found is None:
                return None
            name, subsection = found.group(1), found.group(2)
            if name.lower().startswith("include"):
                return None
            low = name.lower()
            ours = ((low == "branch" and subsection == branch)
                    or (low.startswith("branch.") and name[len("branch."):] == branch))
            continue
        if not ours or "=" not in stripped:
            continue
        key, _, value = stripped.partition("=")
        value = value.split("#", 1)[0].split(";", 1)[0].strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        low = key.strip().lower()
        if low == "remote":
            remote = value
        elif low == "merge":
            merge = value
            if value not in merges:
                merges.append(value)
    if not remote or not merge:
        return None
    return remote, merge, len(merges) > 1


def _refusal(call, segment, places, state_dir, project_root, exported, hub, enclosed=()) -> str | None:
    if call.why in _UNREAD:
        return f"this git call cannot be read ({call.why}), so the revisions it names cannot be judged"
    verb = call.verb
    judged = verb not in NOT_JUDGED
    for word in segment.args:
        if judged and _expanded(word) and not _ID_OF_HEAD.fullmatch(word):
            # an expansion in a word of a verb that reads no revision (`git add $(git ls-files -m)`)
            # hides nothing the wall judges; in a judged verb it hides a word, but for one whole
            # `$(git rev-parse|merge-base ...)`: that call is a segment of its own, judged as one
            return f"`{word[:40]}` is an expansion, so the revision it may name cannot be judged"
    for name, _value in segment.assignments:
        # HOME and XDG_CONFIG_HOME redirect the configuration git reads, as the GIT_ names do
        # (ORCH-861, ``(R3)``)
        if name in _CONFIG_HOME:
            return f"{name} redirects the configuration git reads"
        if name.startswith("GIT_") and name not in PLAIN_ENV:
            return f"{name} redirects what git reads"
    for name in enclosed:
        # a redirecting name assigned on a program whose interior holds the call is the plain
        # twin's refusal, word for word (``(W2)``, fix-holdout-git-wall-r3-C2-1)
        if name in _CONFIG_HOME:
            return f"{name} redirects the configuration git reads"
        return f"{name} redirects what git reads"
    if exported:
        home = exported[0] in _CONFIG_HOME
        return (f"{exported[0]} is set for the calls of this command, and redirects "
                + ("the configuration git reads" if home else "what git reads"))
    index = 0  # the global options: --git-dir and GIT_DIR (above) name a git directory of the call's own
    while index < len(call.globals):
        word = call.globals[index]
        name = word.split("=", 1)[0]
        if name in _REDIRECTING_GLOBALS or word.startswith("--exec-path="):
            return f"{name} redirects what git reads"
        if name == "--attr-source":
            value = word.partition("=")[2] if "=" in word else (
                call.globals[index + 1] if index + 1 < len(call.globals) else "")
            if not head_form(value):
                return f"`{value}` names a revision other than HEAD"
        index += 1
    for key in call.config_keys:
        low = key.lower()
        if low.startswith(("alias.", "include")) or low == "core.worktree" or _expanded(key):
            return f"-c {key} redirects what git reads"
    kind = verb_class(verb)
    if kind != "not-judged" and (_unreadable_chdir(call) or _glob_chdir(call, segment)):
        return "the place of the call cannot be read (a -C the shell expands), so it may be the state directory"
    for place in places:
        why = _place_refusal(place, state_dir, project_root, kind in ("revisions", "revision-or-path"), hub)
        if why is not None:
            return why
    if kind == "not-judged":
        return _not_judged(verb, _raw_rest(call, segment), places, call, state_dir, segment)
    if kind == "refused":
        return f"`git {verb}` reads objects by their ids or brings another history in, and the wall cannot read it"
    options, before, after, values, refused, ended = _split(verb, call.rest)
    if refused:
        return f"`{refused[0]}` of `git {verb}` reads what the wall cannot judge"
    widening = _widening(options)
    if widening is not None:
        return f"{widening} widens the call to every branch"
    for value in values:
        if not head_form(value):
            return f"`{value}` names a revision other than HEAD"
    return _operands(verb, options, before, after, ended, places,
                     call.config_keys + _attached_config_keys(call.globals))


def _blamed(verb, before) -> str | None:
    """(W5) ``blame`` and ``annotate`` with no ``--``: git ends the revisions with a ``--`` of its
    own and never refuses a word that is both a path and a revision (builtin/blame.c), so no word
    is a path because it stands. One operand is the path. Of two, git takes the second for the
    revision when it is one and the first otherwise: one of them is a HEAD form. Of more, every
    word but the last, the path, is a revision. ``""`` is what an id-of-HEAD substitution left."""
    def fine(word):
        return head_form(word) or word == ""

    if len(before) <= 1:
        return None
    if len(before) == 2:
        if fine(before[0]) or fine(before[1]):
            return None
        return (f"`{before[0]}` or `{before[1]}` names a revision other than HEAD: `git {verb}` reads one of "
                "two words as the revision, a path that stands or not")
    for word in before[:-1]:
        if not fine(word):
            return f"`{word}` names a revision other than HEAD"
    return None


def _operands(verb, options, before, after, ended, places, config_keys=()) -> str | None:
    if verb in _UPSTREAM and not before and not after and not any(
            _means(verb, word, _CONTROL.get(verb, frozenset())) for word in options):
        return _upstream_refusal(verb, places, config_keys)
    if verb == "show-branch" and not before:
        return "`git show-branch` with no revision shows every branch"
    if verb == "symbolic-ref":
        return None if before in ([], ["HEAD"]) else "the call re-points a name"
    if verb == "reflog":
        words = [word for word in before if word not in _REFLOG_SUBCOMMANDS]
        bad = [word for word in words if not head_form(word)]
        return f"`{bad[0]}` names a revision other than HEAD" if bad else None
    if verb == "cat-file" and before[:1] and before[0] in ("blob", "tree", "commit", "tag"):
        before = before[1:]
    if verb == "bisect":
        before = before[1:]
    if verb == "pull" and (before or after):
        return "the call brings another history in"
    if verb == "diff" and "--no-index" in options:
        # the whole word only (fix-holdout-git-wall-r3-C2-3): an attached `--no-index=<x>` is no
        # pass -- git 2.43 exits 129 on it, so its words stand in the ordinary judgment; and a
        # prefix of it is another option of the diff, whose operands the wall judges as they are
        return None
    if verb == "grep" and before and not any(
            word.split("=", 1)[0] in ("--regexp", "--file", "--and", "--or") or (
                not word.startswith("--") and ("e" in word[1:] or "f" in word[1:])) for word in options):
        before = before[1:]  # the pattern; with -e or -f anywhere in a word, every operand is a revision
    if verb == "ls-tree":
        both = before + after
        if both and not head_form(both[0]):
            return f"`{both[0]}` names a revision other than HEAD"
        return None
    if verb in ("blame", "annotate") and len(after) > 1:
        before = before + after[1:]  # `blame -- <path> <rev>`: git reads the word after the path as a revision
    if verb in ("blame", "annotate") and not ended:
        return _blamed(verb, before)
    if verb == "archive":
        before = before[:1]
    if verb in _NO_PATHS:
        before = before + after
    for word in before:
        if head_form(word) or word == "":
            continue  # a HEAD form; or what an id-of-HEAD substitution left (judged as its own call)
        if verb in REVISION_OR_PATH and not ended and _stands(word, places):
            continue  # a path that stands: git itself refuses a word that is both a path and a revision
        return f"`{word}` names a revision other than HEAD, or a path the wall cannot tell from one"
    return None
