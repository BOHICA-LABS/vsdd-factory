"""The reader of the recorded git calls (plan proof-team-1 3.1, 5.4; spec
proof-team.md "The harness").

A scenario reads the calls a clone's wrapper recorded and asks what touched
the remote. The reader denies by default: the verb is located past every
global option git takes, and a call is offline only when that verb is a git
builtin outside :data:`REMOTE_COMMANDS` and no ``-c alias.*`` setting went
before it — an alias may resolve to anything, and a verb that cannot be
located, or that names no builtin, is unread. ``network`` parses the three
verbs of the product's :data:`vsdd.state.gitrun.NETWORK_COMMANDS` by the
grammar of the plan's section 5.4; ``unread`` names every call the scenario
must fail on. ``assert_read`` turns that into the one refusal every reading
scenario runs.

The reader reads, never retypes: the three network verbs are
:data:`gitrun.NETWORK_COMMANDS`, read here (one home, ``k:reader``); only
the further members of the set are named beside them.
"""

from __future__ import annotations

import re
from collections import namedtuple

from vsdd.state import gitrun

from .gitlog import Call
from .harness import HarnessError

__all__ = [
    "Net",
    "REMOTE_COMMANDS",
    "network",
    "unread",
    "into_heads",
    "bare_fetches",
    "unleased",
    "assert_read",
]

#: The three verbs the product names in :data:`gitrun.NETWORK_COMMANDS`.
#: They are the only calls the grammar reads; any other member of
#: ``REMOTE_COMMANDS`` is unread wherever it appears.
_THREE = tuple(gitrun.NETWORK_COMMANDS)

#: The git subcommands that may contact a remote (plan 3.1; RT row
#: WG7-teamproof-7): the product's three, and the design's wider set. It
#: is the one home :func:`unread` decides by -- a verb that is none of the
#: three network verbs, ``remote`` or ``archive`` is unread outright --
#: together with :data:`_OFFLINE_BUILTINS`, its complement, and no member
#: of this set stands in that one.
REMOTE_COMMANDS = _THREE + (
    "pull",
    "clone",
    "submodule",
    "fetch-pack",
    "send-pack",
    "archive",
    "remote",
)

#: The git builtins this reader takes as offline: verbs outside
#: ``REMOTE_COMMANDS`` whose call cannot reach a host. Anything else a call
#: names -- an alias, a word that is no builtin -- is unread (D4: the
#: reader fails what it cannot read).
_OFFLINE_BUILTINS = frozenset(
    (
        "add", "am", "annotate", "bisect", "blame", "branch", "bundle",
        "cat-file", "check-attr", "check-ignore", "check-mailmap", "checkout",
        "checkout-index", "cherry", "cherry-pick", "clean", "commit",
        "commit-tree", "config", "count-objects", "describe", "diff",
        "diff-files", "diff-index", "diff-tree", "fast-import",
        "fmt-merge-msg", "for-each-ref", "fsck", "gc", "grep", "hash-object",
        "init", "interpret-trailers", "log", "ls-files", "ls-tree",
        "mailinfo", "mailsplit", "merge", "merge-base",
        "merge-file", "merge-index", "mergetool", "mktag", "mktree", "mv",
        "notes", "pack-objects", "patch-id", "prune", "prune-packed",
        "range-diff", "read-tree", "reflog", "repack", "replace", "rerere",
        "reset", "restore", "rebase", "rev-list", "rev-parse", "revert", "rm",
        "show", "show-branch", "show-index", "show-ref", "sparse-checkout",
        "stage", "stash", "status", "stripspace", "switch", "symbolic-ref",
        "tag", "unpack-objects", "update-index", "update-ref", "var",
        "verify-commit", "verify-tag", "whatchanged", "worktree",
        "write-tree",
    )
)

#: The global options git takes before the subcommand, as git(1)'s Options
#: spell them: the ones that take a value as a separate word (``-C <d>``,
#: ``-c <k>=<v>``), the ones spelled ``--word=<value>``, and the flags.
_GLOBAL_PAIRS = ("-c", "-C", "--git-dir", "--work-tree", "--namespace",
                 "--super-prefix")
_GLOBAL_EQUALS = ("--git-dir", "--work-tree", "--namespace", "--super-prefix",
                  "--exec-path")
_GLOBAL_FLAGS = (
    "--version", "--help", "--html-path", "--man-path", "--info-path",
    "-p", "--paginate", "-P", "--no-pager", "--no-replace-objects", "--bare",
    "--no-optional-locks", "--literal-pathspecs", "--glob-pathspecs",
    "--noglob-pathspecs", "--icase-pathspecs",
)

#: One Net: a network call read from the record. ``lease`` is every
#: ``--force-with-lease=<ref>:<40 hex>`` of the call, in order (a push may
#: carry one lease per ref), each the ``<ref>:<hex>`` value; ``refspecs``
#: are the words after the remote, each ``[+]<src>:<dst>`` for fetch and
#: push; ``call`` is the recorded call.
Net = namedtuple("Net", "verb remote refspecs lease call")

_HEX40 = re.compile(r"[0-9a-f]{40}")

# The options the grammar reads, per verb, in the words of 5.4. Anything
# else is outside the grammar: an option the product passes and the list
# lacks is added at the build, with its row of k:reader.
_FETCH_OPTIONS = ("--no-tags", "--quiet", "--prune", "--unshallow")
_PUSH_OPTIONS = ("--quiet", "-u")
_LSREMOTE_OPTIONS = ("--exit-code", "--heads")
_DEPTH = re.compile(r"--depth=\d+$")

_LEASE_OPTION = "--force-with-lease="


def _lease_well_formed(value: str) -> bool:
    """``<ref>:<40 hex>`` — the only lease the grammar reads; a lease of 39
    hex, or one whose ref is no ref, is outside it."""
    ref, sep, hex40 = value.partition(":")
    return bool(sep) and ref.startswith("refs/heads/") and bool(_HEX40.fullmatch(hex40))


def _locate(argv) -> "tuple[str, list, bool] | None":
    """The verb of a git argv, the words after it, and whether an alias
    setting went before it — past every global option git takes. ``None``
    when the verb cannot be located: an unknown word or an unknown option
    where the verb would stand (D4). A call that spells no subcommand at
    all — known global options and flags, then nothing — answers ``("",,
    False)``: git runs no subcommand, so nothing can reach a host."""
    rest = list(str(word) for word in argv)
    aliased = False
    index = 0
    while index < len(rest):
        word = rest[index]
        if word in _GLOBAL_PAIRS:
            if index + 1 >= len(rest):
                return None
            if word == "-c":
                value = rest[index + 1]
                if "=" not in value:
                    return None  # -c <k>=<v>: 5.4's own shape for the pair
                if value.startswith("alias."):
                    aliased = True
            index += 2
            continue
        head, sep, _value = word.partition("=")
        if sep and head in _GLOBAL_EQUALS:
            index += 1
            continue
        if word in _GLOBAL_FLAGS:
            index += 1
            continue
        if word.startswith("-"):
            return None  # a global option the locator does not know
        return word, rest[index + 1:], aliased
    return "", [], aliased


#: The ``remote add`` options the grammar reads, spelled whole — git
#: matches a long option by its prefix and bundles its short ones, so
#: ``--fet`` and ``-ft`` name the ``--fetch`` that fetches; any other
#: dashed word of ``add`` is unread (D4: deny by default).
_REMOTE_ADD_OPTIONS = ("-t", "-m", "--tags", "--no-tags", "--no-fetch")
_REMOTE_ADD_MIRROR = "--mirror="


def _remote_offline(words: "list[str]") -> bool:
    """The closed grammar of ``git remote``'s offline forms: the plain
    listing (``-v``, ``--verbose``), ``get-url``, ``set-url``, ``rename``
    and ``remove`` with their remote names, and ``add`` by an allow-list —
    ``-t <branch>``, ``-m <master>``, ``--mirror=fetch|push``, ``--tags``,
    ``--no-tags`` and ``--no-fetch``, spelled whole. Any other dashed word
    is unread: an option git is free to match as the ``--fetch`` that
    fetches is no option to read as offline. Every other form contacts a
    host or is outside the grammar."""
    words = list(words)
    while words and words[0] in ("-v", "--verbose"):
        words.pop(0)
    if not words:
        return True
    verb = words[0]
    if verb in ("get-url", "set-url", "rename", "remove"):
        return not any(word.startswith("-") for word in words[1:])
    if verb == "add":
        return all(
            not word.startswith("-")
            or word in _REMOTE_ADD_OPTIONS
            or (
                word.startswith(_REMOTE_ADD_MIRROR)
                and word[len(_REMOTE_ADD_MIRROR):] in ("fetch", "push")
            )
            for word in words[1:]
        )
    return False


def network(calls) -> "list[Net]":
    """The calls of the product's three verbs, read by 5.4's grammar. A
    call outside the grammar is not answered here — :func:`unread` names
    it, and :func:`assert_read` is what a scenario runs."""
    parsed = []
    for call in calls:
        found = _locate(call.argv)
        if found is None:
            continue
        verb, rest, _aliased = found
        if not verb or verb not in _THREE:
            continue
        net = _read_call(verb, rest, call)
        if net is not None:
            parsed.append(net)
    return parsed


def unread(calls) -> "list[Call]":
    """Every call a scenario fails on (D4): a call of the three outside the
    grammar, a call of another member of ``REMOTE_COMMANDS``, a call whose
    verb cannot be located or names no builtin, and a call an ``-c alias.*``
    setting went before — an alias may run anything. A call that spells no
    subcommand at all, known flags only, runs nothing remote and is no
    call (``git --version``)."""
    bad = []
    for call in calls:
        found = _locate(call.argv)
        if found is None:
            bad.append(call)
            continue
        verb, rest, aliased = found
        if not verb:
            continue
        if verb in _THREE:
            if _read_call(verb, rest, call) is None:
                bad.append(call)
            continue
        if aliased:
            bad.append(call)
            continue
        if verb == "remote":
            if not _remote_offline(rest):
                bad.append(call)
            continue
        if verb == "archive":
            if any(word == "--remote" or word.startswith("--remote=") for word in rest):
                bad.append(call)
            continue
        if verb in REMOTE_COMMANDS or verb not in _OFFLINE_BUILTINS:
            bad.append(call)
            continue
    return bad


def into_heads(nets) -> "list[Net]":
    """A fetch whose destination begins ``refs/heads/``: a fetch that moves
    a local branch, which no fetch of the tool does."""
    hits = []
    for net in nets:
        if net.verb != "fetch":
            continue
        for refspec in net.refspecs:
            dst = refspec.split(":", 1)[1] if ":" in refspec else ""
            if dst.startswith("refs/heads/"):
                hits.append(net)
                break
    return hits


def bare_fetches(nets) -> "list[Net]":
    """A fetch with no refspec, which takes in whatever the remote holds."""
    return [net for net in nets if net.verb == "fetch" and not net.refspecs]


def unleased(nets, branch: str) -> "list[Net]":
    """A push to ``refs/heads/<branch>`` with no
    ``--force-with-lease=refs/heads/<branch>:<40 hex>``: the lease must name
    that ref, and its head in 40 hex, or the push is unleased. Every lease
    of the call is looked at, not only the last: a push that leases two
    refs holds this one by the one that names it."""
    wanted = f"refs/heads/{branch}"
    lease_wanted = re.compile(re.escape(wanted) + r":[0-9a-f]{40}$")
    hits = []
    for net in nets:
        if net.verb != "push":
            continue
        destinations = [
            refspec.split(":", 1)[1] for refspec in net.refspecs if ":" in refspec
        ]
        held = any(lease_wanted.fullmatch(one) for one in net.lease)
        if wanted in destinations and not held:
            hits.append(net)
    return hits


def assert_read(calls) -> None:
    """The one refusal every scenario that reads calls runs: an unread call
    fails the scenario, naming the call (5.4)."""
    bad = unread(calls)
    if bad:
        call = bad[0]
        raise HarnessError(
            "unread_call",
            f"git {' '.join(call.argv)} in {call.cwd} is not a call the reader can read",
        )


def _read_call(verb: str, rest: "list[str]", call) -> "Net | None":
    """One call of the three read by the grammar, or ``None`` outside it:
    every option before the remote — the lease on either side of it, for
    the lease is an option wherever it stands before the refspec — a
    remote required, and for push exactly one ``[+]<src>:<dst>``."""
    words = list(rest)
    if verb == "fetch":
        fixed_options, depths = _FETCH_OPTIONS, True
    elif verb == "push":
        fixed_options, depths = _PUSH_OPTIONS, False
    else:
        fixed_options, depths = _LSREMOTE_OPTIONS, False
    leases: list[str] = []
    refspecs: list[str] = []
    remote = ""
    seen_refspec = False
    while words:
        word = words.pop(0)
        if word.startswith(_LEASE_OPTION):
            if verb != "push" or not _lease_well_formed(word[len(_LEASE_OPTION):]):
                return None
            if seen_refspec:
                return None  # a lease stands before the refspec
            leases.append(word[len(_LEASE_OPTION):])
            continue
        if word in fixed_options or (depths and _DEPTH.fullmatch(word)):
            if remote:
                return None  # an option after the remote is outside 5.4
            continue
        if word.startswith("-"):
            return None  # an option the grammar lacks
        if not remote:
            remote = word
            continue
        refspecs.append(word)
        seen_refspec = True
    if not remote:
        return None
    if verb == "push" and (len(refspecs) != 1 or ":" not in refspecs[0]):
        return None
    if verb == "fetch" and any(":" not in refspec for refspec in refspecs):
        return None
    return Net(verb, remote, tuple(refspecs), tuple(leases), call)
