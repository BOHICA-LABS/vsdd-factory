"""The judgement of a story branch at a push (plan widen/wave-6/
team-delivery-a.md 3.3, T-BRANCH in [[table:team-branch-checks]]).

:func:`bring_in` reads the story branch of a clone against the remote's head
and, first match, one table:

=============  ===========================================  ==================
when           state                                        does
=============  ===========================================  ==================
no ``R``       ``nothing`` (``P`` empty or held),           --
               ``unheld`` blocked otherwise
row 3          no local branch, or ``P`` holds ``L``        branch made at ``P``
               and is not ``L``                             or moved forward
nothing        ``R`` is ``P``                               ``same``
arrived        ``R`` is ``L``, or ``R`` holds ``P`` and     ``recorded``
               ``L`` holds ``R``                            (``pushed`` = ``R``)
nothing, else  ``replaced`` blocked
arrived        ``R`` holds ``L``                            ``brought_in``
arrived        ``R`` and ``L`` hold ``P``                   ``brought_in`` by a
                                                            ``--no-ff`` merge
arrived        ``R`` holds ``P``, ``L`` does not            ``put_back``, or
                                                            ``drop`` blocked
arrived, else  ``replaced`` blocked
fault          ``unmeasured`` blocked
=============  ===========================================  ==================

"Arrived" is ``git rev-list R --not P L``: the commits on the remote branch
that neither ``delivery.pushed`` nor the local head holds. "X holds Y" is
:func:`vsdd.state.commits.contains`. Nothing is ever reverted (T-NEVER): the
commits that arrive are brought in under their own ids and recorded in
``delivery.hand_commits``, each id once, never cut.

Two wrappers answer the push table's rows for ``pr`` mode: :func:`unmoved`
(the tool believes the remote already holds the head) and :func:`arrived` (a
push that did not report success but moved the remote). One
:func:`vsdd.delivery.remote.fetch` each; the answers are recorded through
:func:`vsdd.delivery.deliver.record` and take the shapes of 3.1.

The remote budget (``RT`` P4): :data:`REMOTE_BUDGET`, :func:`left`, read by
the survey's calls of the remote. The deadline is the attribute
``remote_deadline`` of the ``Ctx`` instance — never a key of
``ctx.measured``, which ``survey_done`` replaces between the rows.
"""

from __future__ import annotations

from pathlib import Path
from time import monotonic
from typing import NamedTuple

from . import checks, remote

__all__ = ["REMOTE_BUDGET", "Arrival", "asked", "arrived", "bring_in", "left"]

#: The survey's one remote budget in seconds (``RT`` P4): what the listing,
#: the fetch of the story branches and, in ``pr`` mode, the fetch of the
#: target share.
REMOTE_BUDGET = 20.0

_NOTHING = "nothing"
_UNHELD = "unheld"
_SAME = "same"
_RECORDED = "recorded"
_REPLACED = "replaced"
_BROUGHT_IN = "brought_in"
_PUT_BACK = "put_back"
_DROP = "drop"
_DIVERGED = "diverged"
_UNMEASURED = "unmeasured"

#: The states that block the story: the survey writes a ``conflict`` block
#: for them, and the delivery refuses with the message the answer carries.
BLOCKED = frozenset({_UNHELD, _REPLACED, _DROP, _DIVERGED, _UNMEASURED})

#: The last sentence of a bring-in's detail (``RT`` T2): the arrived commits
#: are part of the story's head now, and the repair works from there.
NEVER_REVERT = "Make the story pass on this head; never revert them."


class _NoClosure(Exception):
    """A write with no cycle named and no closure record anywhere open
    (co-final-product-172-C2-1): the store would refuse the empty segment
    and the fault would read as a record to repair, which does not exist.
    The message is the cause the fault row answers."""

    def __init__(self, story: str):
        self.message = f"story.{story} has no closure record in any open cycle"
        super().__init__(self.message)


class Arrival(NamedTuple):
    """What the table answered (3.3): ``state`` one of the table's; the
    arrived commits as ``(id, author)`` in the order listed; ``detail``, the
    human line; ``head``, the branch's head as the answer leaves it."""

    state: str
    commits: list
    detail: str
    head: str


def left(ctx) -> float:
    """What is left of the one remote budget (``RT`` P4): the deadline is
    set once, on the first call of a survey, and kept in the attribute
    ``remote_deadline`` of the ``Ctx`` instance — never in ``ctx.measured``,
    which ``survey_done`` replaces between the rows."""
    deadline = getattr(ctx, "remote_deadline", None)
    if deadline is None:
        deadline = monotonic() + REMOTE_BUDGET
        setattr(ctx, "remote_deadline", deadline)
    return max(0.0, deadline - monotonic())


def asked(root, closure, branch: str, *, home=None) -> bool:
    """T-BRANCH's ``runs`` cell, read without the network: the closure
    records ``delivery.pushed``, or the local branch has an upstream. Both
    reads are tracked state and git's own configuration (fact 21). ``home``
    is the checkout whose git configuration is read (``None`` is the project
    root: at a hub the member's, never the hub root's)."""
    pushed = str(((closure or {}).get("delivery") or closure or {}).get("pushed", "") or "")
    if pushed:
        return True
    return bool(remote.upstream_of(root, branch, home=home))


def _git_ok(git_at, *args: str) -> bool:
    from ..state import gitrun

    try:
        gitrun.git(git_at, *args)
        return True
    except gitrun.GitError:
        return False


def _branch_of(root, story: str, home=None) -> str:
    """The story branch of ``story``, from the configuration the site runs
    under — the site admission names (:func:`vsdd.state.hub.unit_site`: the
    hub's view of the story's member at a hub, the project's own elsewhere),
    read as admission reads it; the design default when it cannot be read.
    ``home`` is accepted for the callers' sake and names no configuration:
    at a hub the member's own ``factory.toml`` is not the configuration the
    story's admission ran under (WR-team-delivery-a-1)."""
    from ..hub import HubError
    from ..state.artifacts import ArtifactError
    from ..state.worktrees import branch_name
    from ..state import hub as hub_mod

    del home
    try:
        site = hub_mod.unit_site(root, "story", story)
        return branch_name(site.config, story)
    except (HubError, ArtifactError, OSError, ValueError, TypeError,
            AttributeError, KeyError):
        return f"story/{story}"


def _authors(git_at, ids: list) -> list:
    """The ``(id, author)`` pairs of ``ids``, read with ``-z`` so an author
    with a tab or a non-ASCII name survives (5.1, ``br:names``)."""
    from ..state import gitrun

    if not ids:
        return []
    try:
        raw = gitrun.git(git_at, "log", "-z", "--no-walk", "--format=%H%x1f%an <%ae>",
                         *ids)
    except gitrun.GitError:  # a name that cannot be read stays blank
        return [(one, "") for one in ids]
    by_id = {}
    for entry in raw.split("\0"):
        entry = entry.strip()
        if not entry:
            continue
        identifier, _, author = entry.partition("\x1f")
        by_id[identifier.strip()] = author.strip()
    return [(one, by_id.get(one, "")) for one in ids]


def _closure_write(root, cycle, story, mutate) -> None:
    from ..state.cycles import closure_update

    # one door for the write with no cycle (co-final-product-172-C2-1):
    # where the caller names no cycle the story holds no closure record in
    # any open cycle (the caller's own read fell back to the find), so the
    # store would refuse the empty segment — never written, the fault row
    # answers the no-cycle cause instead
    if not cycle:
        raise _NoClosure(story)
    closure_update(root, cycle, "story", story, mutate)


def _record_hand_commits(root, cycle, story, arrived_pairs: list) -> None:
    """The hand commits, recorded in the order brought in, each id once,
    never cut (3.2). The one writer is ``closure_update`` (5.2)."""

    def mutate(record: dict) -> None:
        delivery = record.setdefault("delivery", {})
        hand = list(delivery.get("hand_commits") or [])
        known = {str(one.get("commit", "")) for one in hand}
        for identifier, author in arrived_pairs:
            if identifier in known:
                continue
            hand.append({"commit": identifier, "author": author})
            known.add(identifier)
        delivery["hand_commits"] = hand

    _closure_write(root, cycle, story, mutate)


def _record_pushed(root, cycle, story, head: str) -> None:
    def mutate(record: dict) -> None:
        delivery = record.setdefault("delivery", {})
        delivery["pushed"] = head

    _closure_write(root, cycle, story, mutate)


def _head_of(git_at, ref: str) -> str:
    from ..state import gitrun

    try:
        return gitrun.git(git_at, "rev-parse", ref).strip()
    except gitrun.GitError:  # a ref that does not resolve is empty
        return ""


def bring_in(root, cycle, story, *, remote: str, fetched: str, target: str,
             home=None) -> Arrival:
    """The one table, first match (3.3). ``fetched`` is ``R`` — the remote
    branch's head, ``""`` when the branch is not on the remote; ``remote``
    and ``target`` name the remote and the target branch. Never raises: a
    fault anywhere is ``unmeasured``, the fault in the detail (5.1). The
    story worktree is the project's or hub's own (``root``/``.worktrees``,
    the worktree the delivery's admission verified); ``home`` is the
    checkout the git calls read through — never a checkout the table writes
    into (WR-team-delivery-a-1)."""
    git_at = Path(home) if home is not None else Path(root)
    branch_name = _branch_of(root, story, home=home)
    try:
        return _bring_in(git_at, root, cycle, story, remote_name=remote, fetched=fetched,
                         target=target, home=home)
    except Exception as exc:  # noqa: BLE001 - the table's own fault row
        cause = str(getattr(exc, "message", "") or exc)
        remedy = _fault_remedy(exc, story, remote, branch_name)
        detail = _blocked(branch_name, _UNMEASURED, [], remedy)
        return Arrival(_UNMEASURED, [], f"{detail}; {cause}", "")


def _fault_remedy(exc: Exception, story: str, remote_name: str, branch: str) -> str:
    """The remedy of the fault row (5.1): a store fault carries the store's
    own line and the store's remedy — never the unshallow fetch, which
    repairs a shallow clone's ancestry read alone (row 11, a fault of
    ``contains``) — and every other fault carries the unmeasured remedy."""
    from ..state.store import StoreBusy, StoreCorrupt, StoreRefused

    if isinstance(exc, _NoClosure):
        # the write needs a cycle and none is named: the record the store's
        # refusal names does not exist; the remedy names a step that works
        # where a cycle is open with the record missing and where no cycle
        # is open, and no rerun — M-BLOCKED's frame carries it
        # (co-final-product-172-C2-1)
        return ("no open cycle holds the story's closure record: see with "
                "vsdd status that the story's cycle is open (where it reads "
                '"No cycle is open", no story is admitted)')
    if isinstance(exc, StoreBusy):
        # no remedy here names the rerun either: M-BLOCKED's frame carries
        # `then run the story again` once
        # (widen-team-delivery-r2-C2-3, co-final-product-172-C1-2)
        return "the store's line names the lock: wait for its holder; when it is free"
    if isinstance(exc, (StoreCorrupt, StoreRefused)):
        # the frame of _blocked's join carries `then run the story again`;
        # saying it here too read the line twice
        # (widen-team-delivery-r2-C2-3)
        return "the store's line names the record: repair it"
    return checks.bringin_remedy(_UNMEASURED, story, remote_name, branch, "")


def _bring_in(git_at, root, cycle, story, *, remote_name: str, fetched: str,
              target: str, home=None) -> Arrival:
    from ..state import gitrun, worktrees
    from ..state.cycles import closure_find, closure_read

    # the record of the cycle the caller names (3.3: the cycle is a
    # parameter) where it stands; where that cycle holds none of the story,
    # or no cycle is named, the base's read across the open cycles and
    # _standing, whose ambiguity refusal is met only where the named cycle
    # holds no record and two other cycles do (widen-team-delivery-r2-C2-3;
    # the fallback, co-final-product-172-r2). A read that raises is the
    # fault row's, and the fallback raises the base's faults. A caller that
    # carries no cycle reads the base's read and never the record of the
    # empty segment, which the store refuses (co-final-product-172-C1-3)
    found = closure_read(root, cycle, "story", story) if cycle else None
    if found is None:
        found = closure_find(root, "story", story)
    closure = found or {}
    delivery = closure.get("delivery") or {}
    pushed = str(delivery.get("pushed", "") or "")
    branch = _branch_of(root, story, home=home)
    # the story worktree stands under the project's or hub's own root
    # (``root``/``.worktrees``, admission's worktree); ``git_at`` is for
    # object and ref reads alone (3.5: ``home``, the hub member's checkout)
    tree = worktrees.story_path(root, story)
    has_tree = (tree / ".git").exists()
    # With no story worktree the table can move the branch ref only when no
    # checkout of the repository sits on it — the person's own checkout
    # included (WR-team-delivery-a-C1-1): a ref moved under a checkout
    # leaves its index and its files against a head they never measured.
    # The checkouts are asked right before each ref move, and a listing
    # that fails is the fault row's (WR-team-delivery-a-C2-1).
    occupied = _Checkout(git_at, branch, has_tree, remote_name, pushed)

    def held(identifier: str) -> bool:
        if not identifier:
            return True
        return _git_ok(git_at, "cat-file", "-e", f"{identifier}^{{commit}}")

    # L is the live head: the story worktree's, when it stands — the branch
    # ref of a detached worktree can lag it (the pushed bring-in moves the
    # worktree alone) — else the branch's.
    head = _head_of(tree, "HEAD") if has_tree else _head_of(git_at, f"refs/heads/{branch}")

    if not fetched:
        # Rows 1 and 2: no R. P empty or held: nothing; else the pushed head
        # cannot be read: unheld, blocked. (First match: row 3, the branch's
        # own state, is reached only when the remote's head was fetched.)
        if not pushed or held(pushed):
            return Arrival(_NOTHING, [], f"{branch} is not on {remote_name}", head)
        cause, remedy = _UNHELD, checks.bringin_remedy(
            _UNHELD, story, remote_name, branch, pushed)
        return Arrival(_UNHELD, [], _blocked(branch, cause, [], remedy), head)

    # Row 3: no local branch, or P holds L and is not L: the branch is made
    # at P, or moved forward to it, and the rows below read again.
    if not head:
        if not pushed:
            return Arrival(_NOTHING, [], f"{branch} has no head on either side", head)
        if occupied:
            return _occupied(branch, occupied, head)
        if has_tree:
            gitrun.git(tree, "branch", branch, pushed)
        else:
            gitrun.git(git_at, "branch", branch, pushed)
        head = _head_of(tree, "HEAD") if has_tree \
            else _head_of(git_at, f"refs/heads/{branch}")
    elif pushed and head != pushed and _contains(git_at, head, pushed):
        # Row 3: P holds L and is not L: move the branch forward to P
        # (T-BRANCH: it fast-forwards to it, and the branch has no upstream
        # until the first push).
        if occupied:
            return _occupied(branch, occupied, head)
        if has_tree:
            gitrun.git(tree, "merge", "--ff-only", pushed)
        else:
            gitrun.git(git_at, "update-ref", f"refs/heads/{branch}", pushed)
        head = _head_of(tree, "HEAD") if has_tree \
            else _head_of(git_at, f"refs/heads/{branch}")

    arrived = _arrived(git_at, fetched, pushed, head)

    if not arrived:
        if fetched == pushed or (not pushed and fetched == head):
            return Arrival(_SAME, [], f"{branch} is where it was on {remote_name}", head)
        if fetched == head or (_contains(git_at, fetched, head)
                               and (not pushed or _contains(git_at, pushed, fetched))):
            # Row 5: nothing arrived, R is L, or R holds P and L holds R.
            # The record takes the head the remote holds; what the push did
            # to the record is answered by the wrappers.
            _record_pushed(root, cycle, story, fetched)
            return Arrival(_RECORDED, [],
                           f"{branch} on {remote_name} is an ancestor of this head",
                           head)
        cause, remedy = _REPLACED, checks.bringin_remedy(
            _REPLACED, story, remote_name, branch, pushed, fetched)
        return Arrival(_REPLACED, [], _blocked(branch, cause, [], remedy), head)

    pairs = _authors(git_at, arrived)

    if _contains(git_at, head, fetched):
        # Row 7: arrived, R holds L: forward, under the ids that arrived.
        if occupied:
            return _occupied(branch, occupied, head)
        _record_hand_commits(root, cycle, story, pairs)
        if has_tree:
            gitrun.git(tree, "merge", "--ff-only", fetched)
        else:
            # No worktree: the branch moves by its ref alone, and only while
            # the ref still stands where the table read it — nothing is
            # checked out and no other checkout is touched (T-NEVER).
            gitrun.git(git_at, "update-ref", f"refs/heads/{branch}", fetched, head)
        _record_pushed(root, cycle, story, fetched)
        head = _head_of(tree, "HEAD") if has_tree \
            else _head_of(git_at, f"refs/heads/{branch}")
        return Arrival(_BROUGHT_IN, list(pairs),
                       f"{len(pairs)} commit(s) brought in on {branch} by a "
                       f"fast-forward: {NEVER_REVERT}", head)

    if (not pushed or _contains(git_at, pushed, fetched)) \
            and (not pushed or _contains(git_at, pushed, head)):
        # Row 8: arrived, R and L hold P: a merge commit brings them in.
        _record_hand_commits(root, cycle, story, pairs)
        if not has_tree:
            remedy = checks.bringin_remedy(_UNMEASURED, story, remote_name, branch, pushed)
            detail = _blocked(branch, _UNMEASURED, pairs, remedy)
            return Arrival(_UNMEASURED, list(pairs),
                           f"{detail}; the story worktree of {story} is gone and the "
                           "merge that brings the commits in needs it", head)
        message = f"{story}: bring in {len(pairs)} commits"
        try:
            gitrun.git(tree, "merge", "--no-ff", "-m", message, fetched)
        except gitrun.GitError:
            try:  # aborted: the merge in progress must not survive (5.1)
                gitrun.git(tree, "merge", "--abort")
            except gitrun.GitError:
                pass
            cause, remedy = _DIVERGED, checks.bringin_remedy(
                _DIVERGED, story, remote_name, branch, pushed, fetched)
            return Arrival(_DIVERGED, list(pairs), _blocked(branch, cause, pairs, remedy),
                           head)
        _record_pushed(root, cycle, story, fetched)
        head = _head_of(tree, "HEAD") if has_tree \
            else _head_of(git_at, f"refs/heads/{branch}")
        return Arrival(_BROUGHT_IN, list(pairs),
                       f"{len(pairs)} commit(s) brought in on {branch} by a merge: "
                       f"{NEVER_REVERT}", head)

    if pushed and _contains(git_at, pushed, fetched) \
            and not _contains(git_at, pushed, head):
        # Row 9: arrived, R holds P, L does not: the branch holds a rebase
        # the remote never took (T-NEVER).
        return _put_back_or_drop(git_at, root, cycle, story, branch, tree, has_tree,
                                 remote_name, target, pushed, fetched, head, pairs,
                                 delivery)

    cause, remedy = _REPLACED, checks.bringin_remedy(
        _REPLACED, story, remote_name, branch, pushed, fetched)
    return Arrival(_REPLACED, list(pairs), _blocked(branch, cause, pairs, remedy), head)


class _Checkout:
    """The guard of a ref move (WR-team-delivery-a-C1-1): the checkout of
    the repository that stands on the story branch, asked the first time
    the table reads it — right before a ref move, and never before
    (WR-team-delivery-a-C2-1), so a bring-in that moves no ref asks
    nothing. True when a checkout stands on the branch; a listing that
    fails raises from the read, and :func:`bring_in`'s fault row answers
    it. ``remote_name`` is the remote whose head the table moves the
    branch to, and ``pushed`` is ``P``, the commit a checkout on a branch
    yet to be born detaches at (:func:`_occupied`)."""

    def __init__(self, git_at, branch: str, has_tree: bool, remote_name: str,
                 pushed: str):
        self.git_at = git_at
        self.branch = branch
        self.has_tree = has_tree
        self.remote_name = remote_name
        self.pushed = pushed
        self._path = None

    @property
    def path(self) -> str:
        if self._path is None:
            self._path = _checkout_on(self.git_at, self.branch, self.has_tree)
        return self._path

    def __bool__(self) -> bool:
        return bool(self.path)


def _checkout_on(git_at, branch: str, has_tree: bool) -> str:
    """The checkout a ref move of ``branch`` would pass under (read by
    :class:`_Checkout` right before the move): ``""`` when the story
    worktree stands (the table moves the branch through it) or when no
    checkout of the repository is on the branch. A listing that fails
    raises, and :func:`bring_in`'s fault row answers it."""
    occupied = "" if has_tree else _worktree_on(git_at, branch)
    # a guard never passes what it cannot measure: no try here
    return occupied


def _worktree_on(git_at, branch: str) -> str:
    """The path of a worktree of the repository ``git_at`` reads whose
    checked-out branch is ``refs/heads/<branch>`` — the main checkout
    included, ``git worktree list --porcelain``; ``""`` when none is. A
    listing that fails raises :class:`vsdd.state.gitrun.GitError`: the
    guard cannot measure, so it never reads as "no checkout"
    (WR-team-delivery-a-C2-1)."""
    from ..state import gitrun

    listing = gitrun.git(git_at, "worktree", "list", "--porcelain")
    path = ""
    for line in listing.splitlines():
        line = line.strip()
        if line.startswith("worktree "):
            path = line[len("worktree "):].strip()
        elif line == f"branch refs/heads/{branch}":
            return path
    return ""


def _occupied(branch: str, checkout: _Checkout, head: str) -> Arrival:
    """The blocked answer when the branch would move by its ref alone and a
    checkout stands on it (WR-team-delivery-a-C1-1): ``unmeasured``, the
    checkout's path in the detail, and nothing written. The remedy is the
    one line a person runs in that checkout (WR-team-delivery-a-C2-3), and
    it takes the checkout off the branch and leaves the ref move to the
    table (widen-team-delivery-a-r2-C1-1): ``git switch --detach`` keeps
    the checkout's files, its index and the commit it measured, and the
    next bring-in moves the branch itself, by row 3 and row 7, recording
    what arrived in ``delivery.hand_commits``. A fast-forward run by hand
    would bring the teammate's commits in under no record (T-ITEMS), and
    the next bring-in would take them for the holder's own. On a branch
    yet to be born (row 3's creation) there is no commit to stay at, so
    the checkout detaches at ``P``, the commit the branch is made at."""
    import shlex

    path = checkout.path
    remedy = f"git -C {shlex.quote(path)} switch --detach"
    if not head:  # a branch yet to be born: the detach names P
        remedy = f"{remedy} {checkout.pushed}"
    detail = _blocked(branch, _UNMEASURED, [], remedy)
    return Arrival(_UNMEASURED, [],
                   f"{detail}; {branch} is checked out at {path} and its ref is "
                   f"not moved under a checkout: with the checkout off it, the "
                   f"next run moves {branch} to its head on {checkout.remote_name} "
                   f"and records what arrived; the detach is the person's own "
                   f"step: run it in your own terminal", head)


def _put_back_or_drop(git_at, root, cycle, story, branch, tree, has_tree,
                      remote_name, target, pushed, fetched, head, pairs, delivery):
    """Row 9: the proofs of 5.3 — the closure's ``rebased`` record names this
    rebase (``from`` is ``P``, ``to`` is ``L`` or in ``L``), the story
    worktree is clean, and every commit the put-back drops has its patch in
    the pushed head, which fact 17's ``git cherry`` shows — then the writes
    in 5.2's order: ``hand_commits``, ``record_base`` at the rebase's base,
    the reset, the record removed, the fast-forward and ``pushed``."""
    from ..state import gitrun

    def blocked(cause: str, reason: str) -> Arrival:
        remedy = checks.bringin_remedy(cause, story, remote_name, branch, pushed,
                                       fetched)
        detail = _blocked(branch, cause, pairs, remedy)
        return Arrival(cause, list(pairs), f"{detail}; {reason}", head)

    if not has_tree:
        remedy = checks.bringin_remedy(_UNMEASURED, story, remote_name, branch, pushed,
                                       fetched)
        detail = _blocked(branch, _UNMEASURED, pairs, remedy)
        return Arrival(_UNMEASURED, list(pairs),
                       f"{detail}; the story worktree of {story} is gone and the "
                       "put-back resets in it", head)

    rebased = delivery.get("rebased") or {}
    rebased_from = str(rebased.get("from", "") or "")
    rebased_to = str(rebased.get("to", "") or "")
    rebased_base = str(rebased.get("base", "") or "")
    # 5.3: the record must name this rebase, and no base is guessed at: a
    # put-back without its record is a drop, never a reset at P.
    if rebased_from != pushed:
        return blocked(_DROP, f"the rebase record names {rebased_from[:12] or 'no commit'}, "
                              f"not the pushed head {pushed[:12]}")
    if not rebased_to or not (rebased_to == head or _contains(git_at, rebased_to, head)):
        return blocked(_DROP, f"the rebase record's head {rebased_to[:12] or '(none)'} "
                              "is not the branch's")
    from ..gates.gatelib import dirty_files

    dirty = dirty_files(tree, _config_of(git_at))
    if dirty:
        return blocked(_DROP, "the story worktree is not clean: "
                       + ", ".join(dirty))

    limit = ""
    try:
        # 5.3: the limit is the merge base of the head and the fetched
        # target, the remote's branch as this clone last fetched it. A
        # merge base that is the head itself would examine nothing, so
        # then the cherry runs with no limit; where the ref cannot be
        # read, the cherry runs with no limit too (the strictest reading).
        limit = gitrun.git(git_at, "merge-base",
                           f"refs/remotes/{remote_name}/{target}", head).strip()
    except gitrun.GitError:
        limit = ""
    if limit == head:
        limit = ""
    argv = ["cherry", pushed, head] + ([limit] if limit else [])
    try:
        marks = gitrun.git(git_at, *argv).splitlines()
    except gitrun.GitError as exc:
        remedy = checks.bringin_remedy(_UNMEASURED, story, remote_name, branch, pushed,
                                       fetched)
        detail = _blocked(branch, _UNMEASURED, pairs, remedy)
        return Arrival(_UNMEASURED, list(pairs), f"{detail}; {exc}", head)
    proven = all(not line.strip() or line.startswith("-") for line in marks)
    if not proven:
        return blocked(_DROP, "git cherry shows a commit whose patch the pushed "
                              "head lacks")

    # 5.2's write order: the hand commits, the base, the reset, the rebase
    # record removed, the merge, the pushed head.
    _record_hand_commits(root, cycle, story, pairs)
    record_to = str(target or delivery.get("branch", "") or "")
    if rebased_base and record_to:
        from ..state.admission import record_base

        record_base(root, cycle, story, record_to, rebased_base)
    gitrun.git(tree, "reset", "--hard", pushed)

    def mutate(record: dict) -> None:
        (record.setdefault("delivery", {})).pop("rebased", None)

    _closure_write(root, cycle, story, mutate)
    gitrun.git(tree, "merge", "--ff-only", fetched)
    _record_pushed(root, cycle, story, fetched)
    new_head = _head_of(tree, "HEAD")
    return Arrival(_PUT_BACK, list(pairs),
                   f"{branch} was put back at {pushed[:12]} and what arrived was "
                   f"brought in: {NEVER_REVERT}", new_head)


def _config_of(root):
    """The project's configuration, or ``None`` when it cannot be read (the
    dirty-file read then takes the library's default exclusions)."""
    from ..config import ConfigError, load as load_config

    try:
        return load_config(Path(root) / ".factory" / "factory.toml")
    except (ConfigError, OSError, ValueError, TypeError):
        return None


def _contains(git_at, inner: str, outer: str) -> bool:
    from ..state import commits

    return commits.contains(lambda cwd, *args: _git_run(git_at, args), git_at, inner, outer)


def _git_run(git_at, args):
    from ..state import gitrun

    return gitrun.git(git_at, *args)


def _arrived(git_at, fetched: str, pushed: str, head: str) -> list:
    from ..state import gitrun

    argv = ["rev-list", "--reverse", "--topo-order", fetched, "--not"]
    if pushed:
        argv.append(pushed)
    argv.append(head)
    return [one.strip() for one in gitrun.git(git_at, *argv).splitlines() if one.strip()]


def _blocked(branch: str, cause: str, pairs: list, remedy: str) -> str:
    return str(checks.bringin_blocked_refusal(branch, cause, pairs, remedy)["error"])


# ---------------------------------------------------- the push-table wrappers ---


def arrived(ctx, root, story, run, branch, remote_name, head, pushed, log=None, *,
            cycle: str = "", target: str = "", home=None, line: str = ""):
    """The push table's ``arrived`` row (A2): a push reported failure and the
    remote moved. One fetch; ``R`` equal to ``L`` is an accepted push whose
    answer was lost. What arrived is brought in and the run answers
    ``conflict`` (D1); a bring-in that cannot act refuses with the cause and
    its remedy; and a bring-in that answers ``same``, ``recorded`` or
    ``nothing`` — the remote holds neither the head the delivery pushed nor
    anything of it — answers P13a with git's ``line``: the push was not
    taken, and returning silently would read as an accepted push. Everything
    is recorded (3.1 through :func:`vsdd.delivery.deliver.record`)."""
    from . import deliver as deliver_mod

    cycle, target = _context(root, story, cycle, target)
    git_at = Path(home) if home is not None else Path(root)
    try:
        fetched = remote.fetch(ctx, remote_name, branch, home=home)
    except remote.RemoteError as exc:
        return deliver_mod.record(root, story, run,
                                  checks.push_unknown_refusal(branch, exc.message),
                                  log=log)
    if fetched == head:
        cause = _record_pushed_cause(root, cycle, story, head)
        if cause:
            return deliver_mod.record(
                root, story, run,
                checks.refused(f"the closure could not record the push: {cause}"),
                log=log)
        return None
    arrival = bring_in(root, cycle, story, remote=remote_name, fetched=fetched,
                       target=target, home=home)
    if arrival.state in (_NOTHING, _SAME, _RECORDED):
        # the push reported failure and the remote's head neither is nor
        # holds L (WR-team-delivery-a-11): the push was not taken
        cause = line or (f"the remote's head {fetched[:12]} does not contain the "
                         f"head the delivery pushed ({head[:12]})")
        return deliver_mod.record(root, story, run,
                                  checks.push_not_taken_refusal(branch, cause),
                                  log=log)
    return _answer(root, story, run, arrival, git_at, head, log=log)


def _answer(root, story, run, arrival: Arrival, git_at, head: str, *, log=None):
    """The shared mapping of a bring-in to 3.1's rows, through
    :func:`vsdd.delivery.deliver.record`: brought in answers ``conflict``; a
    block answers ``refused`` with its cause and remedy; a bring-in that
    changed nothing answers nothing (the push's own path)."""
    from . import deliver as deliver_mod

    if arrival.state in BLOCKED:
        return deliver_mod.record(root, story, run, checks.refused(arrival.detail),
                                  log=log)
    if arrival.state in (_BROUGHT_IN, _PUT_BACK):
        return deliver_mod.record(root, story, run, _conflict(arrival, git_at, head),
                                  log=log)
    return None


def unmoved(ctx, root, story, run, branch, remote_name, head, pushed, log=None, *,
            cycle: str = "", target: str = "", home=None):
    """The push table's ``none`` row (A1): the tool believes the remote
    already holds ``L``. One fetch: ``R`` is ``L``, the belief holds and the
    push is ``accepted`` without one (``(ACCEPTED, head)``); what arrived is
    brought in like :func:`arrived`; a fetch that fails is judged at the next
    push (1.4 row 6)."""
    cycle, target = _context(root, story, cycle, target)
    git_at = Path(home) if home is not None else Path(root)
    try:
        fetched = remote.fetch(ctx, remote_name, branch, home=home)
    except remote.RemoteError:
        return remote.ACCEPTED, head
    if fetched == head:
        # the belief holds; the record takes the head the remote confirmed
        _record_pushed_cause(root, cycle, story, head)
        return remote.ACCEPTED, head
    arrival = bring_in(root, cycle, story, remote=remote_name, fetched=fetched,
                       target=target, home=home)
    answered = _answer(root, story, run, arrival, git_at, head, log=log)
    if answered is None:
        return remote.ACCEPTED, head
    return answered


def _context(root, story: str, cycle: str, target: str) -> tuple:
    """The cycle and the target branch of the story, read from the closure
    when the caller does not carry them (3.3: the wrappers of the push
    table)."""
    from ..state.cycles import closure_find

    if cycle and target:
        return cycle, target
    closure = closure_find(root, "story", story) or {}
    delivery = closure.get("delivery") or {}
    return (cycle or str(closure.get("cycle", "") or ""),
            target or str(delivery.get("branch", "") or ""))


def _record_pushed_cause(root, cycle, story, head: str) -> str:
    """The pushed record of an accepted push, as the accepted path writes it.
    Returns ``""`` when written, else the cause."""
    from ..state.store import StoreBusy, StoreRefused
    from ..state.cycles import closure_update

    def mutate(record: dict) -> None:
        (record.setdefault("delivery", {}))["pushed"] = head

    if not cycle:
        # the same door as _closure_write, before the store is asked: the
        # cause is the no-cycle cause, not the store's empty-segment refusal
        # (co-final-product-172-C2-1)
        return str(_NoClosure(story))
    try:
        closure_update(root, cycle, "story", story, mutate)
    except (StoreBusy, StoreRefused, OSError) as exc:
        return "; ".join(str(one) for one in exc.args) or repr(exc)
    return ""


def _conflict(arrival: Arrival, git_at, head: str) -> dict:
    """The ``conflict`` answer of a brought-in head (3.1): what arrived, by
    the files it changed, and the last sentence of ``RT`` T2."""
    from ..state import verdicts

    files: list = []
    if arrival.head and head and arrival.head != head:
        listed = verdicts.changed_files(git_at, head, arrival.head)
        files = list(listed or [])
    return {
        "ok": True,
        "state": checks.CONFLICT,
        "detail": arrival.detail or NEVER_REVERT,
        "reviewed_sha": head,
        "changed_files": files,
        "diff_patch": "",
    }
