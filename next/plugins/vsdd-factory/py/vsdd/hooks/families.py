"""The one home of the command families (plan wave-3 rules-bash 3.1).

``family(seg) -> str | None`` classifies one shell segment into one of the
seven families of [[table:command-families]]: the wall rows' ``commands``
lists grant them. The classification is by :func:`vsdd.hooks.gitcmd.read`
for a git call — a read verb and the listing forms of the ref-matching verbs
are ``git-read``; the verbs that write a commit, a ref or a worktree are
their family; whatever git command is left is ``git-other`` — and by the
host module's :data:`vsdd.delivery.host.FAMILY_ARGV` for the host tool's
calls, which the module reads through :func:`argv_match` and never by its
name spelled here (the finding D33-18: no file but the host module names
the tool). ``family`` never raises; a segment it cannot read gives ``None``.
"""

from __future__ import annotations

import os

from . import gitcmd
from . import shell

__all__ = [
    "FAMILIES", "VERBS", "LISTING", "LISTING_OPTIONS", "family", "granted",
    "argv_match", "host", "value_segments",
    "READ_FORMS", "WHOLE_READ_VERBS", "WHOLE_READ_VERBS_ORDER",
]

#: The seven names of [[table:command-families]], kept as the spec table
#'s keys (decision D1: the table is code; the spec table keeps its keys for
#: ``tools/check.py``).
FAMILIES = (
    "git-commit",
    "git-read",
    "git-push",
    "git-integrate",
    "git-worktree",
    "gh-pr",
    "git-other",
)

#: The verbs of the families the spec table names as lists (D1). ``git-read``
#: is gitcmd's one list, read and not retyped; ``send-pack`` is a push (D3:
#: the spike runner holds ``git-other`` and must not push).
VERBS: dict[str, tuple[str, ...]] = {
    "git-commit": ("commit", "add", "rm", "mv", "restore"),
    "git-read": tuple(sorted(gitcmd.READ_VERBS)),
    "git-push": ("push", "send-pack"),
    "git-integrate": ("merge", "rebase", "cherry-pick"),
}

#: The ref-matching verbs whose listing form is ``git-read`` (the spec
#'s "no name to create, move or delete"): each row judges the call's words
#: after the verb, and answers whether the call is one of the listing forms.
LISTING: dict[str, object] = {}

#: The option words of the listing predicates, the one table the predicates
#: and the auto-allow rule read (the finding WR-rules-bash-19: no second
#: spelling). ``valued`` options take the next word, so it is never an
#: operand — ``branch --merged develop`` lists (the finding
#: WR-rules-bash-3: git takes a commit there).
LISTING_OPTIONS: dict[str, dict[str, frozenset]] = {
    "branch": {
        "flags": frozenset({
            "-a", "--all", "-r", "--remotes", "-l", "--list", "-v", "-vv",
            "--verbose", "--show-current",
        }),
        "valued": frozenset({
            "--sort", "--format", "--merged", "--no-merged", "--contains",
            "--no-contains", "--points-at",
        }),
    },
}
LISTING_OPTIONS["tag"] = LISTING_OPTIONS["branch"]


def _build_listing():
    """Fill :data:`LISTING` from the plan's rows (3.1). An unknown option
    word is judged at itself and passes; the operands are the
    discriminators: an operand where none is allowed makes the call a
    name-form, ``git-other``."""
    flags = LISTING_OPTIONS["branch"]["flags"]
    valued = LISTING_OPTIONS["branch"]["valued"]

    def operands_of(words):
        return [word for word in words if not (word.startswith("-") and len(word) > 1)]

    def branch(words) -> bool:
        operand_ok = False
        index, count = 0, len(words)
        while index < count:
            word = words[index]
            if word in valued:
                index += 2  # a value: the next word, never an operand
                continue
            index += 1
            if word in flags:
                if word in ("-l", "--list"):
                    operand_ok = True
                continue
            if word.split("=", 1)[0] in valued:
                continue
            if word.startswith("-") and len(word) > 1:
                continue  # an unknown option is judged at itself
            if operand_ok:
                continue
            return False
        return True

    def tag(words) -> bool:
        return branch([word for word in words if not _tag_depth(word)])

    def _tag_depth(word: str) -> bool:
        # -n<digits>: a listing depth, not a name
        body = word[1:] if word.startswith("-") else ""
        return body.startswith("n") and body[1:].isdigit()

    def remote(words) -> bool:
        found = operands_of(words)
        if not found:
            return True  # no word, or -v/--verbose: the listing
        return found[0] in ("show", "get-url")

    def stash(words) -> bool:
        # The word right after the verb is the subcommand (the finding
        # WR-rules-bash-3): ``git stash -m list`` stashes, it does not list.
        return bool(words) and not words[0].startswith("-") \
            and words[0] in ("list", "show")

    def worktree(words) -> bool:
        found = operands_of(words)
        return bool(found) and found[0] == "list"

    LISTING["branch"] = branch
    LISTING["tag"] = tag
    LISTING["remote"] = remote
    LISTING["stash"] = stash
    LISTING["worktree"] = worktree


_build_listing()

#: The verbs that match refs without listing: their bare form is judged by
#: :data:`LISTING`, a call with a name is ``git-other``.
_LISTING_VERBS = frozenset(LISTING)

#: The read verbs that are read only in some of their forms (the finding
#: WR-rules-bash-4: the design table's gap): each predicate answers whether
#: the call's words after the verb are one of the read forms. ``config``'s
#: form is the one reader of :mod:`vsdd.hooks.gitcmd` —
#: :func:`gitcmd.config_form`, shared with the redirect judgement — never a
#: second spelling (the findings WR-rules-bash-4 and WR-rules-bash-19).
READ_FORMS: dict[str, object] = {
    "config": lambda words: gitcmd.config_form(words)[0] == "read",
    # ``reflog`` with no subcommand, or the ``show`` subcommand.
    "reflog": lambda words: _bare_or_show(words, extra=frozenset()),
    # ``symbolic-ref`` with one operand reads (``--short HEAD``); two is a
    # set.
    "symbolic-ref": lambda words: len(_operands(words)) <= 1,
}

#: The verbs whose every form is a read (the finding WR-rules-bash-4, the
#: list the orchestrating session confirmed): git reports, computes, walks
#: the graph or the index. ``WHOLE_READ_VERBS_ORDER`` is the one fixed order
#: a reader of the family's remedy sentence sees them in, the same from
#: process to process: a frozenset's own order follows the process's hash
#: seed, so a sentence built from the set alone changed its words from run
#: to run (the finding ORCH-858).
WHOLE_READ_VERBS_ORDER = (
    "check-attr", "check-ignore", "cherry", "count-objects", "diff-files",
    "diff-index", "diff-tree", "for-each-ref", "help", "name-rev",
    "show-ref", "var", "whatchanged",
)
WHOLE_READ_VERBS = frozenset(WHOLE_READ_VERBS_ORDER)


def _operands(words):
    return [word for word in words
            if not (word.startswith("-") and len(word) > 1)]


def _bare_or_show(words, extra=frozenset()):
    operands = _operands(words)
    if not operands:
        return True  # bare, or options only: ``reflog -5`` reads
    return len(operands) == 1 and (operands[0] == "show" or operands[0] in extra)

_HOST = None


def host():
    """The host module (D33-18), imported on first use: the one home of the
    host tool's words."""
    global _HOST
    if _HOST is None:
        from ..delivery import host as module

        _HOST = module
    return _HOST


def family(seg) -> str | None:
    """The family of one shell segment, or ``None`` when the segment is in
    no family — the caller's row grants none of it. Never raises."""
    try:
        return _family(seg)
    except Exception:
        return None


def _family(seg) -> str | None:
    program = os.path.basename(seg.program) if seg.program else ""
    if program == "git":
        return _git_family(seg)
    rows = host().FAMILY_ARGV
    matched = argv_match(rows, seg)
    if matched is not None:
        return matched
    return None


def _git_family(seg) -> str | None:
    call = gitcmd.read(seg)
    if call is None:
        return None
    if call.why in ("hidden", "expansion", "no_verb"):
        return None  # unread: no family
    if call.why in ("foreign_verb", "unreadable_verb", "config_redirect"):
        # A configuration key that redirects the verb, a verb the reader
        # cannot read and fast-import's standard input are no family the
        # rows grant (the finding WR-rules-bash-16: never by the verb).
        return "git-other"
    _subs, poisoned = value_segments(seg)
    if poisoned:
        # a command-running key whose value cannot be read is judged at the
        # position test and granted no family (the finding WR-rules-bash-5)
        return "git-other"
    verb = call.verb
    if not verb:
        return None
    if verb == "worktree":
        # git-worktree is worktree with a first operand of add, remove,
        # prune; the bare verb and the listing are git-read (plan 3.1).
        if call.operands and call.operands[0] in ("add", "remove", "prune"):
            return "git-worktree"
        return "git-read" if LISTING["worktree"](call.rest) else "git-other"
    for name, verbs in VERBS.items():
        if verb in verbs:
            return name
    if verb in WHOLE_READ_VERBS:
        return "git-read"
    if verb in READ_FORMS:
        words = [word for word in call.rest if word != "--"]
        return "git-read" if READ_FORMS[verb](words) else "git-other"
    if verb in _LISTING_VERBS:
        words = [word for word in call.rest if word != "--"]
        # An option's value word stands for the option (branch --sort x):
        # only the listing predicates judge them, by the rows of 3.1.
        if LISTING[verb](words):
            return "git-read"
        return "git-other"
    return "git-other"


def granted(row, family_name: str) -> bool:
    """Whether one wall row's ``commands`` value grants ``family_name``: the
    key absent grants nothing; a list holding ``"*"`` or the family grants;
    another value raises :class:`vsdd.hooks.policy.PolicyInvalid`."""
    if row is None:
        return False
    commands = row.get("commands") if hasattr(row, "get") else None
    if commands is None:
        return False
    if isinstance(commands, (list, tuple)):
        return "*" in commands or family_name in commands
    from .policy import PolicyInvalid

    raise PolicyInvalid(
        f"commands is {commands!r}, a list of family names was expected"
    )


def value_segments(seg):
    """The segments of the command-running configuration keys' and
    environment names' values (:func:`gitcmd.config_value_commands`), each
    parsed at the segment's own place, and whether a value cannot be read —
    the flag that leaves the whole to the position judgement and to
    ``git-other`` (the finding WR-rules-bash-5). Never raises."""
    try:
        commands, unreadable = gitcmd.config_value_commands(seg)
        if not commands:
            return (), unreadable
        collected = []
        for text in commands:
            parsed = shell.parse(text, getattr(seg, "where", "") or "")
            for sub in parsed.segments:
                if sub.opaque and sub.inner is None \
                        and not shell.data_heredoc_only(sub):
                    return (), True
            collected.extend(parsed.segments)
        return tuple(collected), unreadable
    except Exception:
        return (), True


def argv_match(table, seg):
    """Of ``table``'s rows ``(words, value)``, the value of the longest whose
    words are the program's basename, then its leading arguments that do not
    begin ``-``; else ``None``. A row given as its words alone — no trailing
    value — matches with the value ``True``. No handler of its own: a fault
    rises to the caller's (the finding WR-rules-bash-22 — 5.1 allows the
    family module one, and :func:`family` holds it)."""
    program = os.path.basename(seg.program) if seg.program else ""
    leading = []
    for word in (seg.args or ()):
        if word.startswith("-"):
            break
        leading.append(word)
    argv = [program, *leading]
    best = None
    best_size = -1
    for row in table:
        if row[0] is None or isinstance(row[0], str):
            words, value = tuple(row), True
        else:
            words, value = tuple(row[0]), row[1]
        size = len(words)
        if size == 0 or size > len(argv):
            continue
        if tuple(argv[:size]) == tuple(words) and size > best_size:
            best, best_size = value, size
    return best
