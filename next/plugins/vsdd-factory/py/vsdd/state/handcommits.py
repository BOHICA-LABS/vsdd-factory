"""The hand commits of a target branch: the commits on its first-parent
line that no delivery and no release recorded (plan
widen/wave-6/hand-commits-1.md 3; [[topic:team-delivery]], "Commits made
by hand"; the definition is [[table:team-delivery-checks]]'s head).

Everything here reads; only the patch files ``hand.<12>.patch`` and the
two records ``noticed.json`` and ``refused.json`` beside the ``_hand``
evidence are written, each one rename (5.2, 5.3), and — by
:func:`note_unrecorded`, for the survey of the run that runs the story
(ORCH-626: its own, or the wave's, the fast-route feature's or the
maintain run's that admitted it; a run begun new or taken over writes the
whole range, a re-entered one only the commits made before it began) — the
story closure's ``delivery.hand_commits``, through T-BRANCH's writer. Every
public function but four answers through its 5.1 edge and never raises —
``listing`` answers ``unmeasured``, ``packet`` and ``changelog`` the one
fault line, ``review_items`` ``(None, why)``, ``unit_items``,
``note_unrecorded``, ``note_in_run`` and ``note_at_begin`` ``[]``,
``run_begun`` ``False``, ``failure_line``
``hand commits: not measurable: <why>``. The four:
``entry`` raises (:class:`GitError`, and :class:`ConfigError` when the
project's configuration cannot be read), ``noticed`` raises on a record
that does not read (``StoreCorrupt``; its callers wrap it),
``target_branch`` raises ``ValueError`` for a hotfix id that spells no
version, and ``refuse`` raises ``StoreError`` and ``OSError`` when the
note cannot be written — a gate must learn that its refusal was not
noted (a departure from plan 3.1's never-raises table, carried to
hand-commits part 2, whose gates call it) — the rows of 3.1, each in
its docstring. The states of a listing:

- ``listed`` — measured; ``commits`` holds the entries, oldest first, at
  most :data:`LISTED`, and ``more`` counts the rest;
- ``off`` — no remote for the branch, or no cycle; nothing measured;
- ``rewritten`` — the start the last perimeter covered is no ancestor of
  the head in hand (M-REWRITTEN);
- ``unmeasured`` — git cannot answer (M-SHALLOW or git's own line), or a
  record does not read (the file and the key named).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from ..config import ConfigError
from .digests import COMMIT_ID_RE
from .gitrun import GitError, git
from .store import StoreError, root_of

__all__: list[str] = []

#: The review item of one hand commit (RT P1): ``hand:`` and the id's
#: first 12 hex. :func:`item` spells it; a script builds the same string.
ITEM = re.compile(r"hand:[0-9a-f]{12}")

#: The commit id grammar of every recorded id (RT P1): 40 or 64 lowercase
#: hex — the digests' own reader, never a restatement. Any other value in a
#: record is ``unmeasured``. Read with :meth:`~re.Pattern.fullmatch`.
ID = COMMIT_ID_RE

#: The commits of a range beyond this many are not listed; ``more`` counts
#: them, and the one item :data:`MORE` stands for them.
LISTED = 50

#: The one item for the commits beyond the 50 listed (RT P1): no reviewer
#: can mark it, so such a range runs to the cap and opens ``finding``.
MORE = "hand:more"

#: The workflows whose shipped script shows the items (RT P2; the ruling
#: that opened ``verify.js`` to team-delivery's B6).
PRESENTED = ("story", "wave", "verify")

#: The subject's cap (3.1) and the files' cap per path class (3.1).
SUBJECT_CHARS = 120
_FILES_LISTED = 20

#: The subject of the ``_hand`` evidence: the survey's and the gates'
#: notices, the patches of the listings, the noted refusals.
HAND_EVIDENCE = "_hand"

_M_SHALLOW = (
    "history_unmeasured: this clone is shallow, so {branch} cannot be "
    "measured from {start12}: run git fetch --unshallow, then the command "
    "again"
)
_M_REWRITTEN = (
    "history_rewritten: {branch} at {head12} no longer holds {start12}, the "
    "head the last perimeter covered: run git merge {start} on {branch}, "
    "then the command again"
)
_UNMEASURED = "history_unmeasured: {what}"


class _Fault(Exception):
    """One unmeasured reading; ``what`` names the file and the key (5.1)."""

    def __init__(self, what: str):
        super().__init__(what)
        self.what = what


#: The faults the public functions answer through their 5.1 edge: the
#: store's and the decisions' (:class:`~.store.StoreError` and its
#: kinds), git's, the configuration's, the filesystem's, a bad id's, and
#: the listing's own :class:`_Fault`. Never ``Exception``: an unexpected
#: error is a red to be read, not a row.
_EDGES = (StoreError, GitError, ConfigError, OSError, ValueError, _Fault)

#: The public spelling of the same tuple (the widening's review): the
#: gates' reader of the entry faults names it here, never as another
#: module's underscore name.
EDGES = _EDGES


@dataclass(frozen=True)
class Listing:
    """The answer of :func:`listing`. ``commits`` holds ``{commit, author,
    subject}`` dicts, oldest first, at most :data:`LISTED` of them;
    ``more`` counts the rest. ``error`` is ``""`` unless the state is
    ``rewritten`` or ``unmeasured``."""

    state: str
    error: str
    branch: str
    start: str
    head: str
    commits: tuple
    more: int


def item(commit: str) -> str:
    """The review item of one commit: ``hand:`` and the first 12 hex."""
    return "hand:" + str(commit or "")[:12]


def ancestry(root, older: str, younger: str) -> str:
    """``yes`` when ``older`` is an ancestor of (or is) ``younger`` — git
    exits 0; ``no`` when git exits 1; ``unknown`` for any other answer: a
    fault, or a commit git cannot place, as in a shallow clone (T5)."""
    code, _message = _ancestry(root, older, younger)
    return {0: "yes", 1: "no"}.get(code, "unknown")


def target_branch(root, config, cycle_record) -> str:
    """The branch whose hand commits a cycle's perimeters measure: a hotfix
    cycle's ``hotfix/<version>``, else ``branches.integration`` (3.4;
    ``WT.target_of``'s choice without its fetch — no network call, D6).
    A hotfix id that spells no version raises ``ValueError``, as
    ``worktrees.hotfix_branch`` does."""
    record = cycle_record or {}
    if str(record.get("kind", "")) == "hotfix":
        from .worktrees import hotfix_branch

        return hotfix_branch(str(record.get("id", "")))
    data = getattr(config, "data", config) if config is not None else {}
    if not isinstance(data, dict):
        data = {}
    branches = data.get("branches", {})
    if not isinstance(branches, dict):
        branches = {}
    return str(branches.get("integration", "develop"))


def listing(root, cycle, *, branch, head, before="", evidence="",
            git_at=None, member="") -> Listing:
    """The hand commits of ``branch`` in ``cycle`` (3.2). ``head`` is the
    commit measured at — the caller's, never fetched here (D6). ``before``
    narrows the start to the waves closed before that wave; ``""`` for a
    release and a survey. With ``evidence``, each listed commit's patch is
    written into that subject's evidence folder as ``hand.<12>.patch``.
    ``git_at`` names the tree the git reads run in — the member's own
    repository at a hub, whose branch and commits the records' root cannot
    see (the widening's H2 fix); the records always read and write at
    ``root``. ``member`` narrows the start's base to that member's stories
    at a hub part, as the release gate's own base reads there (the
    widening's WR-hub-gates-2). Every 5.1 fault answers ``unmeasured``, its
    reason in ``error``; it never raises."""
    branch = str(branch or "")
    head = str(head or "")
    try:
        return _listing_of(root_of(root), cycle, branch=branch, head=head,
                           before=before, evidence=evidence, git_at=git_at,
                           member=str(member or ""))
    except _EDGES as exc:
        return _unmeasured(branch, head, "", str(exc))


def _listing_of(root, cycle, *, branch, head, before="", evidence="",
                git_at=None, member="") -> Listing:
    """The measurement :func:`listing` guards: every fault of the records,
    of git and of the store is a 5.1 row here."""
    cycle = str(cycle or "")
    branch = str(branch or "")
    head = str(head or "")
    if not cycle or not branch:
        return Listing("off", "", branch, "", head, (), 0)
    where = git_at if git_at else root
    from .remotes import branch_remote

    try:
        choice = branch_remote(where, branch)
    except GitError as exc:
        return _unmeasured(branch, head, "",
                           f"the remote of {branch} cannot be read: {exc}")
    if not choice.ok:
        return Listing("off", "", branch, "", head, (), 0)
    if not head:
        # An empty head is nothing measured (5.1 row 6): the branch's tip
        # cannot be read, so no range exists — answering `listed` with
        # nothing would sell the packet and the change log an empty lie.
        return _unmeasured(
            branch, head, "",
            f"the head of {branch} cannot be read: git rev-parse answers "
            "nothing",
        )
    from .store import StoreCorrupt

    try:
        recorded, record_fault = _recorded_ids(root)
        if record_fault:
            raise _Fault(record_fault)
    except GitError as exc:
        return _unmeasured(branch, head, "", str(exc))
    except _Fault as fault:
        return _unmeasured(branch, head, "", fault.what)
    try:
        start = _start(root, cycle, str(before or ""), head, member=member,
                       where=where)
    except _Fault as fault:
        return _unmeasured(branch, head, "", fault.what)
    except StoreCorrupt as exc:
        return _unmeasured(branch, head, "", str(exc))
    if start == head:
        return Listing("listed", "", branch, start, head, (), 0)
    code, message = _ancestry(where, start, head)
    if code == 1:
        return Listing(
            "rewritten",
            _M_REWRITTEN.format(branch=branch, head12=head[:12],
                                start12=start[:12], start=start),
            branch, start, head, (), 0,
        )
    if code != 0:
        if _is_shallow(where):
            return _unmeasured(
                branch, head, start,
                _M_SHALLOW.format(branch=branch, start12=start[:12]),
            )
        return _unmeasured(
            branch, head, start,
            f"the ancestry of {branch} cannot be read: {message}",
        )
    try:
        rows = _log_range(where, start, head)
    except GitError as exc:
        return _unmeasured(branch, head, start, str(exc))
    except _Fault as fault:
        return _unmeasured(branch, head, start, fault.what)
    hand = [row for row in rows if row["commit"] not in recorded]
    if evidence:
        # 5.1: a subject whose patches cannot be written (a refused path, a
        # fault of the store, git's own) is unmeasured, the reason named —
        # a listing whose patches are missing is not a measured one.
        try:
            for row in hand[:LISTED]:
                _write_patch(root, row["commit"], evidence, git_at=where)
        except (GitError, OSError, StoreError) as exc:
            return _unmeasured(
                branch, head, start,
                f"the patches of {evidence} cannot be written: {exc}",
            )
    return Listing("listed", "", branch, start, head, tuple(hand[:LISTED]),
                   max(0, len(hand) - LISTED))


def entry(root, commit: str, *, evidence: str = "", git_at=None) -> dict:
    """One commit's own record: ``{commit, author, subject, files, patch}``
    (3.1). ``author`` is ``Name <email>``; ``subject`` is cut at 120;
    ``files`` maps a class of ``project.path_class`` (``other`` for none)
    to at most 20 paths. ``patch`` is ``""`` without ``evidence``; with
    it, the patch is written into that subject's evidence folder and its
    path is the value. ``git_at`` names the tree the git reads run in (the
    member's repository at a hub); the classes read the configuration at
    ``root``. Raises :class:`GitError`, and
    :class:`ConfigError` when the project's configuration cannot be read
    (the 5.1 row of ``entry``)."""
    root = root_of(root)
    where = git_at if git_at else root
    commit = str(commit)
    line = git(where, "show", "-s", "--format=%H%x00%an%x00%ae%x00%s", commit)
    fields = (line.split("\0") + ["", "", ""])[:4]
    files: dict = {}
    raw_paths = _changed_paths(where, commit)
    for path in (part for part in raw_paths.split("\0") if part):
        files.setdefault(_class_of(root, path) or "other", []).append(path)
    files = {name: paths[:_FILES_LISTED] for name, paths in files.items()}
    patch = _write_patch(root, commit, evidence, git_at=where) if evidence else ""
    return {
        "commit": commit,
        "author": f"{fields[1]} <{fields[2]}>",
        "subject": fields[3][:SUBJECT_CHARS],
        "files": files,
        "patch": patch,
    }


def review_items(project, workflow: str, subject: str,
                 head: str, cycle: str = "") -> tuple:
    """The items a verdict of ``workflow`` must account for (3.4): the
    ``(items | None, why)`` pair part 2's ``_compute`` reads. ``story``:
    the closure's ``hand_commits`` that ``head`` holds; ``wave``: the
    listing before that wave; ``verify``: the cycle's listing; a workflow
    outside :data:`PRESENTED`: ``([] , "")``. A listing with ``more`` over
    0 adds the one item :data:`MORE`. ``None``: the listing is neither
    ``listed`` nor ``off``, or an entry has no commit id. A fault of the
    records or of the configuration is ``(None, why)`` (5.1); it never
    raises. ``cycle`` names the cycle the verdict judges
    (co-final-product-471-C1-3): at a named cycle the closure read is that
    cycle's own; with none named it is the one open cycle's."""
    project = root_of(project)
    workflow = str(workflow)
    head = str(head or "")
    try:
        return _review_items_of(project, workflow, subject, head, cycle)
    except _EDGES as exc:
        return None, str(exc)


def _review_items_of(project, workflow: str, subject: str, head: str,
                     cycle: str = "") -> tuple:
    """The measurement :func:`review_items` guards."""
    if workflow not in PRESENTED:
        return [], ""
    if workflow == "story":
        return _story_review_items(project, subject, head)
    return _range_review_items(project, workflow, subject, head, cycle)


def unit_items(root, cycle: str, story: str, head: str, *,
               write: bool = False) -> list:
    """The items of the story closure's ``delivery.hand_commits`` entries
    that ``head`` holds — all of them, with ``head`` ``""`` (3.1); each a
    :data:`ITEM` string, the form the verdict's ``reviewed`` items carry.
    With ``write``, each patch goes into the story's evidence folder,
    beside its diff patch. Only an unreadable entry is left out; the rest
    stand (3.4 fails the verdict through :func:`review_items`). A fault
    of the records is ``[]`` — the verdict's other readers name the why
    (5.1); it never raises."""
    root = root_of(root)
    try:
        return _unit_items_of(root, str(cycle or ""), story,
                              str(head or ""), write=write)
    except _EDGES:
        return []


def _unit_items_of(root, cycle: str, story: str, head: str, *,
                   write: bool) -> list:
    """The measurement :func:`unit_items` guards."""
    entries, _fault = _hand_entries(root, story)
    items = []
    for index, one in enumerate(entries):
        commit, _author, fault = _read_entry(one, index, story)
        if not commit:
            continue  # an unreadable entry is left out (3.1)
        try:
            if head and not _holds(root, head, commit):
                continue
            if write:
                _write_patch(root, commit, story)
        except (_Fault, GitError, OSError, StoreError):
            continue  # an entry whose placement or patch cannot be had
        items.append(item(commit))
    return items


def run_begun(root, run: str) -> bool:
    """Whether the run ``run`` that runs a story — the story's own, or the
    wave's, the fast-route feature's or the maintain run's that admitted it
    — was begun by the survey that reads it now: new or taken over
    (ORCH-626). Every lock entry naming the run holds ``taken`` equal to
    ``seen``. ``locks.run_begin`` stamps both for a new run and for a
    takeover, and refreshes ``seen`` alone when it hands the same session a
    live run with no step record again (re-entered: a run whose first step,
    or a child's, may be at work). ``False`` when no entry names the run — a
    report-only ``maintain`` run takes no lock — or when the lock cannot be
    read; never raises.

    It is the first half of the writer's one switch (:func:`_switch`, read
    by :func:`note_at_begin` and :func:`note_in_run`): a run it reads as
    begun writes the whole range of :func:`note_unrecorded`; a run a lock
    entry names that it does not read as begun — re-entered, or its
    ``seen`` refreshed by a subagent before the read — writes only the
    commits committed before the second the run began (the entry's
    ``taken``), which no step of that run can have made: a run's steps, its
    children's among them, start only after a call of the run has answered
    its units, and every call comes after the begin
    (widen-hand-commits-r1-C2-1, its second round). So a first call that
    stops before its write — a re-measure or a baseline take that answers
    pending (``row_baseline.baseline_take``, a row after ``settle``, stops
    before the units step where the wave's admission and the fast route's
    build write), or a call that dies after ``begin`` — leaves the commit to
    the same command run again, which re-enters the run and names it; and a
    stage's commit made after the run began is named by no re-entered
    survey. The bounds, the stamps being whole seconds: a commit made by
    hand in the run's first second, just before the begin, is not named by
    a re-entered survey (it reads as the run's own); a re-entry within the
    take's own second reads as begun, so the whole range is written — a
    report-taker's play named a step at work when its second call came
    0.02 s after the first; a commit whose committer time was set back by a
    second or more (a clock stepped back, ``GIT_COMMITTER_DATE``, a rebase
    with ``--committer-date-is-author-date``) reads as made before the run.
    A report-only ``maintain`` survey that resumes the same session's live
    locking run with no step record (D11) refreshes no ``seen``, so that run
    reads as begun — the maintain survey passes no run while it is
    report-only, so nothing is written then."""
    from .locks import lock_entries

    try:
        mine = [one for one in lock_entries(root)
                if one.get("run", "") == str(run or "")]
    except _EDGES:
        return False
    return bool(mine) and all(
        one.get("taken") == one.get("seen") for one in mine)


def note_unrecorded(root, cycle: str, story: str, head: str, *,
                    before: str = "") -> list:
    """Write into the story closure's ``delivery.hand_commits`` the commits
    of the story's branch that no step of the story recorded (ORCH-626,
    T-ITEMS): from the head the story's newest step record names, over
    every run, to ``head``, oldest first, each with its author line —
    through T-BRANCH's writer (``delivery.branch._record_hand_commits``, one
    ``closure_update``), so each id stands once and an id T-BRANCH recorded
    is not written again. Answers the entries written. With ``before`` — a
    stamp, ISO 8601 whole seconds ending ``Z``, as the lock's ``taken`` —
    only the commits of the range whose committer time is earlier than that
    second are written (a re-entered run's, :func:`_switch`); ``""``, the
    default, writes the whole range.

    The range is ``git log --reverse --no-merges <recorded>..<head> --not
    <target>``, read in the story's own repository (``hub.unit_site``'s
    ``git``: the project's, a member's at a hub, whose branch and target the
    member's configuration names; the records stay at ``root``): no merge
    is named — T-BRANCH's
    bring-in merge, the delivery's merge-in (D10), a merge of the target by
    hand — and no commit the target branch holds, at its own head or at its
    remote-tracking one. Nothing is written when no step record of the
    story names a head (the first step's own commits are a stage's); when
    the newest one names no commit id, or one that is no ancestor of
    ``head`` (a rebase or a reset); when the story is delivered or has no
    closure; when the target branch resolves to no commit; or when the
    range holds nothing new — the closure is not rewritten then. A closure,
    a step record or a run record that does not read, a write the store
    refuses, and any other fault of the store or of git (:data:`EDGES`, and
    the site's and the story file's own errors) leave the unit as it is
    without the call: it never raises.

    A run that starts after a killed step, or takes over a run whose step
    was still at work, finds that step's commits unrecorded: they are
    named, rightly — no step record covers them, and a reviewer looks at
    them. A merge's own conflict resolution is not named: the merge commit
    is passed over. A commit made while a run is live, between two of its
    steps, is recorded as the next step's head and is not named; closing
    that needs ``workflows/story.js`` to read the head before each step.

    The callers write for the survey of the run that runs the story, each
    through the one switch (:func:`_switch`: the whole range for a run
    :func:`run_begun` reads as begun, the commits made before the run began
    for a re-entered one, nothing for a run no lock entry names):
    :func:`note_at_begin`, in the call that begins the run and before the
    story is measured again — the story frame's row after ``begin`` and the
    wave's admission (``surveys/units.py::admit_units``, between ``admit``
    and ``settle``) — and :func:`note_in_run`, ``story_unit.build``'s
    keyword, for the story's own units step and for the fast-route
    feature's and the maintain run's, whose admission and build stand with
    no measure between. A stage's own commits, made and not yet recorded,
    are never named: no survey of a re-entered run names a commit made
    after the run began, and no build of a free story, no admission and no
    gate writes. The limits that stay: a commit between two steps of a
    live run, or one made by hand after the run began while no step of it
    is recorded (a re-entered survey cannot tell it from a stage's); a
    merge's own conflict resolution; the stamps' whole seconds and a
    committer time set back (:func:`run_begun`); a hub presents no member's
    item."""
    from ..hub import HubError
    from .artifacts import ArtifactError

    try:
        return _note_unrecorded_of(root_of(root), str(cycle or ""),
                                   str(story or ""), str(head or ""),
                                   str(before or ""))
    except _EDGES + (ArtifactError, HubError):
        return []


def _note_unrecorded_of(root, cycle: str, story: str, head: str,
                        before: str = "") -> list:
    """The writing :func:`note_unrecorded` guards."""
    from . import hub as SH
    from .cycles import closure_read

    if not ID.fullmatch(head):
        return []  # a head that is no commit id is not read
    closure = closure_read(root, cycle, "story", story)
    if closure is None:
        return []  # no closure: the writer makes none of its own
    delivery = closure.get("delivery") or {}
    if delivery.get("merged_sha"):
        return []  # delivered: what landed is the delivery's own record
    # The closure's schema holds every entry to {commit, author}: the read
    # above refuses any other, so each entry here names its id.
    known = {str(one.get("commit", "")) for one in delivery.get("hand_commits") or []}
    recorded = _newest_recorded_head(root, story)
    if not ID.fullmatch(recorded):
        return []  # no step record names a commit: a stage's own commits
    # The story's own repository — the project's, a member's at a hub — holds
    # the story's branch, the worktree's commits and the target's refs.
    site = SH.unit_site(root, "story", story)
    where = site.git
    if _ancestry(where, recorded, head)[0] != 0:
        return []  # a rebase or a reset: the recorded head is off the line
    targets = _target_heads(where, root, site.config, cycle)
    if not targets:
        return []  # the target's own commits cannot be told apart
    rows = _unrecorded_rows(where, recorded, head, targets)
    fresh = [(commit, author) for commit, author in rows if commit not in known]
    if not fresh:
        return []  # nothing new: the closure is not rewritten
    if before:
        # A re-entered run: only what stood before the run began, which no
        # step of the run can have made (widen-hand-commits-r1-C2-1).
        rows = fresh = _committed_before(where, fresh, before)
        if not fresh:
            return []  # all made since the run began: nothing is written
    from ..delivery.branch import _record_hand_commits

    _record_hand_commits(root, cycle, story, rows)
    return [{"commit": commit, "author": author} for commit, author in fresh]


def note_at_begin(root, cycle: str, story: str, run: str) -> list:
    """The write of :func:`note_unrecorded` in the call that begins the run
    that runs ``story``, before the story is measured again (ORCH-626, the
    ruling's way (A)): when a lock entry names ``run``, the head of the
    story's worktree is read as ``story_unit.build`` reads it —
    ``worktrees.story_path``, then ``git rev-parse HEAD`` where its ``.git``
    stands — and the commits on the story's branch that no step of the
    story recorded are written up to it, through the one switch
    (:func:`_switch`): all of them for a run begun by this call, those made
    before the run began for a re-entered one. Two callers: the story
    frame's survey row after ``begin`` (after the claim and T-BRANCH's
    bring-in, before ``settle``), and the wave's admission
    (``surveys/units.py::admit_units``, directly after ``admit`` and before
    ``settle``; never for a free story, one another clone holds or one
    descoped). A first call whose re-measure answers pending has then
    written; the same command run again re-enters the run and finds the
    entries in the closure. A first call that stops or dies before this
    write — a baseline take that answers pending before the wave's units
    step, a call killed in the claim's or T-BRANCH's row or while the wave
    re-measures an earlier story — leaves the commits made before the run
    began to the call that re-enters it (widen-hand-commits-r1-C2-1).
    Answers the entries written: ``[]`` when no lock entry names the run,
    when no worktree stands or when nothing is new. The edges of
    :func:`note_unrecorded` hold here too, and a story id the worktrees
    refuse: a fault of the store, of git or of the site leaves the survey
    as without the call; it never raises."""
    from .worktrees import WorktreeError

    try:
        return _note_at_begin_of(root_of(root), str(cycle or ""),
                                 str(story or ""), str(run or ""))
    except _EDGES + (WorktreeError,):
        return []


def _note_at_begin_of(root, cycle: str, story: str, run: str) -> list:
    """The reading :func:`note_at_begin` guards: the switch first, the
    worktree after it."""
    from . import worktrees

    since = _switch(root, run)
    if since is None:
        return []  # no lock entry names the run: no survey of it began it
    tree = worktrees.story_path(root, story)
    if not (tree / ".git").exists():
        return []  # no worktree stands: nothing is read
    return note_unrecorded(root, cycle, story, git(tree, "rev-parse", "HEAD"),
                           before=since)


def note_in_run(root, cycle: str, story: str, head: str, run: str) -> list:
    """``story_unit.build``'s keyword (ORCH-626): the commits on the story's
    branch up to ``head`` that no step of the story recorded, written for
    the run ``run`` through the one switch (:func:`_switch`) — the whole
    range when the survey that reads it began the run, the commits made
    before the run began when it re-entered it, nothing when no lock entry
    names it. The units steps whose admission and build stand with no
    measure between pass it: the story's own survey, a fast-route
    feature's, a maintain run's. Answers the entries written; a lock that
    does not read, and every edge of :func:`note_unrecorded`, is ``[]``: it
    never raises."""
    try:
        since = _switch(root_of(root), str(run or ""))
    except _EDGES:
        return []  # a lock that does not read switches nothing on
    if since is None:
        return []  # no lock entry names the run: no survey of it began it
    return note_unrecorded(root, cycle, story, head, before=since)


def _switch(root, run: str):
    """The writer's one switch for the run ``run`` (ORCH-626;
    widen-hand-commits-r1-C2-1): ``""`` — the whole range — when
    :func:`run_begun` reads the run as begun by this call; the run's own
    begin, the oldest ``taken`` of the lock entries naming it, when one
    names it and it reads otherwise (re-entered, or ``seen`` refreshed):
    only the commits made before that second are written, which no step of
    the run can have made; ``None`` — nothing written — when no lock entry
    names the run (a run of no survey, a lock-free run such as a report-only
    ``maintain`` run's, ``""``), and when the oldest stamp is the empty
    string: an empty stamp is no stamp, nothing stands before it and
    nothing is written (widen-hand-commits-r2-C2-2 — ``""`` is the whole
    range's answer, never an entry's). A lock that does not read raises the
    store's error (the callers' edge)."""
    from .locks import lock_entries

    if run_begun(root, run):
        return ""
    stamps = [str(one.get("taken", "")) for one in lock_entries(root)
              if one.get("run", "") == str(run or "")]
    return (min(stamps) or None) if stamps else None


def _committed_before(where, pairs: list, before: str) -> list:
    """The ``(commit, author)`` pairs whose commit's committer time is
    earlier than the second ``before`` names, in their order (a re-entered
    run's, :func:`_switch`): one ``git log --no-walk=unsorted``, a time a
    pair, read in the story's own repository. A stamp that does not read
    is no second: nothing stands before it. An answer of another length,
    or a time that is no number, is a fault (5.4 (2), the caller's edge)."""
    from .store import parse_time

    limit = parse_time(before)
    stamps = git(where, "log", "--no-walk=unsorted", "--format=%ct",
                 *(commit for commit, _author in pairs)).split()
    return [pair for pair, stamp in zip(pairs, stamps, strict=True)
            if int(stamp) < limit]


def refuse(root, run: str, workflow: str, subject: str, error: str) -> None:
    """Note a gate's refusal of the measurement, for this ``run`` alone
    (3.3, RT P3): one rename of ``refused.json``. Raises ``StoreError``
    and ``OSError`` when the note cannot be written: a gate must learn
    that its refusal was not noted (a departure from 3.1's never-raises
    table, passed to hand-commits part 2, whose gates call refuse)."""
    record = {
        "schema": 1,
        "at": _now(),
        "run": str(run or ""),
        "workflow": str(workflow or ""),
        "subject": str(subject or ""),
        "error": str(error or ""),
    }
    _write_record(_hand_dir(root) / "refused.json", record)


def refused(root, run: str, subject: str = "") -> str:
    """The error of a noted refusal whose ``run`` is this run (3.3):
    ``""`` when the record is absent, unreadable, or another run's — a
    fault of the read, the store's, the filesystem's or bytes that are
    not utf-8 (:class:`ValueError`), is this function's 5.1 row, never a
    raise. With ``subject``, ``""`` unless the noted record's subject is
    this subject too: one run gates subject after subject at a hub, and a
    subject's note stands until that subject's own gate withdraws it."""
    try:
        record = _read_hand_record(root, "refused.json")
    except (StoreError, OSError, ValueError):
        return ""
    if not record:
        return ""
    if str(record.get("run", "")) != str(run or ""):
        return ""
    if subject and str(record.get("subject", "")) != str(subject):
        return ""
    return str(record.get("error", ""))


def noticed(root) -> dict | None:
    """The last survey's notice (3.5): the ``noticed.json`` record, or
    ``None`` when none is there. A record that does not read raises, so a
    caller that must not fault wraps this (SH does)."""
    return _read_hand_record(root, "noticed.json")


def notice_path(root) -> Path:
    """The notice record's one path (3.5): every writer and reader names
    it here, never rebuilt beside the call."""
    return _hand_dir(root) / "noticed.json"


def changelog(root, cycle: str, *, repo: str = "") -> list:
    """The release change log's hand-commit lines (3.5, HC-5): a line a
    hand commit of the whole cycle, from the cycle's first perimeter's
    start to the release closure's ``approved``; unmeasured, one line
    saying so; with ``repo`` (a hub), ``[]`` — the members' change logs
    are their own. A fault of a record or of the configuration is the one
    fault line (5.1 row 6); it never raises."""
    try:
        return _changelog_of(root_of(root), cycle, repo)
    except _EDGES as exc:
        return _fault_line(exc)


def _changelog_of(root, cycle: str, repo: str) -> list:
    """The measurement :func:`changelog` guards."""
    if repo:
        return []
    wanted = _cycle_listing(root, cycle)
    if isinstance(wanted, str):
        return [f"- {wanted}"]
    if wanted is None or wanted.state == "off":
        return []
    if wanted.state != "listed":
        return [f"- {wanted.error}"]
    return [_changelog_line(row) for row in wanted.commits]


def packet(root, cycle: str, detail) -> list:
    """The decision packet's hand-commit lines (3.5): ``[]`` unless the
    detail names a release or a wave of the plan. A line a hand commit of
    the cycle, or of that wave; else ``no hand commit``, or the
    ``error``. At a hub, one line: no perimeter reviews the members' hand
    commits (HC-6; the default the user's question waits on) — asked
    after the kind's filter, so a detail of another kind answers ``[]``
    at a hub too. A fault of a record, of the configuration or of a
    decision is the one fault line (5.1 row 6); it never raises."""
    if not isinstance(detail, dict):
        return []
    try:
        return _packet_of(root_of(root), cycle, detail)
    except _EDGES as exc:
        return _fault_line(exc)


def _fault_line(exc: Exception) -> list:
    """5.1 row 6's one fault line of ``packet`` and ``changelog``."""
    return [f"- {exc}"]


def _packet_of(root, cycle: str, detail) -> list:
    """The measurement :func:`packet` guards."""
    kind = detail.get("_kind")
    unit = detail.get("_unit")
    wave = ""
    if kind != "release":
        wave = str(unit or "")
        if not wave or not _is_wave_of_plan(root, cycle, wave):
            return []
    if at_hub(root):
        return ["- hand commits of the members are listed by each member's "
                "gate and reviewed at no perimeter"]
    wanted = _cycle_listing(root, cycle, wave=wave)
    if isinstance(wanted, str):
        return [f"- {wanted}"]
    if wanted is None or wanted.state == "off":
        return []
    if wanted.state != "listed":
        return [f"- {wanted.error}"]
    if not wanted.commits:
        return ["- no hand commit"]
    covered = {} if wave else _covering(root, cycle, wanted)
    gaps = _spec_gaps(root, cycle)
    lines = []
    for row in wanted.commits:
        who = wave or covered.get(row["commit"], "release")
        line = f"- {row['commit'][:12]} {row['author']}: {row['subject']} ({who}"
        # The release perimeter's own unit is the verify run, so its
        # spec-gap decision is spec-gap.verify (T-GAP). The mark prints
        # the id as ``_spec_gaps`` holds it: one ``spec-gap.``
        marks = gaps.get("verify") if who == "release" else gaps.get(who)
        if not marks:
            # A fault of the decisions' walk (the ``*`` mark) marks every
            # line that has no mark of its own (5.1 row 6).
            marks = gaps.get("*")
        if marks:
            line += f"; {marks}"
        lines.append(line + ")")
    return lines


def failure_line(root, cycle: str, story: str, head: str) -> str:
    """The green gate's line beside a failure (3.1, H9): ``""`` when the
    story's closure holds no ``delivery.hand_commits`` entry that ``head``
    holds; else ``hand commits on this branch: <12> (<author>), ...``, cut
    at 400; a closure or an entry it cannot read:
    ``hand commits: not measurable: <why>``. Never raises."""
    root = root_of(root)
    try:
        return _failure_line_of(root, cycle, story, head)
    except _EDGES as exc:
        return f"hand commits: not measurable: {exc}"


def _failure_line_of(root, cycle: str, story: str, head: str) -> str:
    """The measurement :func:`failure_line` guards."""
    from .store import DecisionRefused, StoreCorrupt

    try:
        entries, fault = _hand_entries(root, story)
        if fault:
            return f"hand commits: not measurable: {fault}"
        held = []
        for index, one in enumerate(entries):
            commit, author, entry_fault = _read_entry(one, index, story)
            if not commit:
                return (f"hand commits: not measurable: {entry_fault}")
            try:
                if head and not _holds(root, head, commit):
                    continue
            except _Fault as fault:
                return f"hand commits: not measurable: {fault.what}"
            held.append({"commit": commit, "author": author})
    except (StoreCorrupt, DecisionRefused, GitError, OSError,
            ValueError) as exc:
        return f"hand commits: not measurable: {exc}"
    if not held:
        return ""
    line = "hand commits on this branch: " + ", ".join(
        f"{one['commit'][:12]} ({one['author']})" for one in held
    )
    return line[:400]


# -------------------------------------------------------- the measurements --


def _unmeasured(branch: str, head: str, start: str, what: str) -> Listing:
    return Listing("unmeasured", _UNMEASURED.format(what=what),
                   branch, start, head, (), 0)


def _ancestry(root, older: str, younger: str) -> tuple:
    """The exit code and message of ``merge-base --is-ancestor``."""
    try:
        git(root, "merge-base", "--is-ancestor", str(older), str(younger))
    except GitError as exc:
        return exc.returncode, str(exc)
    return 0, ""


def _is_shallow(root) -> bool:
    try:
        return git(root, "rev-parse", "--is-shallow-repository").strip() == "true"
    except GitError:
        return False


def _start(root, cycle: str, before: str, head: str, member: str = "",
           where=None) -> str:
    """The commit the cycle's next perimeter measures from (3.2): the
    highest-numbered ``done`` round of the last closed wave before
    ``before``, else the baseline's head, else the cycle's stories' base,
    else the head in hand. At a hub member's part every input is the
    member's own — the part's wave closures under
    :func:`hub.unit_subject`'s ``<wave>.<member>``, the member's baseline
    (workflow ``ingest``, subject ``<member>``), the member's stories, and
    the ancestry of their bases read in ``where``, the member's repository
    (ORCH-1069; in a single project ``where`` is ``root`` and no answer
    moves by a byte)."""
    from .cycles import closure_read

    where = where if where is not None else root
    plan = closure_read(root, cycle, "plan", "") or {}
    waves = plan.get("waves")
    if waves is not None and not isinstance(waves, dict):
        raise _Fault(f"{_closure_file(cycle, 'plan')}: waves")
    start = ""
    for wave in sorted((str(one) for one in waves), key=str) if waves else []:
        if before and wave >= before:
            continue
        closure = closure_read(root, cycle, "wave", _part_of(wave, member))
        if closure is None or closure.get("state", "") != "closed":
            continue
        start = _round_sha(root, closure, wave, cycle) or start
    if start:
        return start
    from ..gates.baseline import BaselineError
    from ..gates.baseline import load as _load

    try:
        baseline = _load(root, cycle, repo=member)
    except BaselineError as exc:
        if exc.code != "no_record":
            raise _Fault(str(exc))
        baseline = None
    if baseline is not None:
        sha = str(getattr(baseline, "head", "") or "")
        if not sha:
            raise _Fault("the baseline record names no head")
        return sha
    return _stories_base(root, cycle, member=member, where=where) or head


def _part_of(wave: str, member: str) -> str:
    """The closure subject of ``wave``: ``<wave>.<member>`` at a hub
    member's part — the gate records its rounds there — else ``wave``."""
    if not member:
        return wave
    from ..hub import unit_subject

    return unit_subject(wave, member)


def _round_sha(root, closure, wave: str, cycle: str) -> str:
    """The ``sha`` of the highest-numbered ``done`` round of a wave
    closure (3.2); a round entry whose shape is not the gate's is a
    fault."""
    stages = closure.get("stages")
    if stages is not None and not isinstance(stages, dict):
        raise _Fault(f"{_closure_file(cycle, 'wave', wave)}: stages")
    best = (-1, "")
    for key, one in (stages or {}).items():
        if not key.startswith("gate-r"):
            continue
        if not isinstance(one, dict):
            raise _Fault(f"{_closure_file(cycle, 'wave', wave)}: stages.{key}")
        if one.get("state", "") != "done":
            continue
        try:
            number = int(key[len("gate-r"):])
        except ValueError as exc:
            raise _Fault(
                f"{_closure_file(cycle, 'wave', wave)}: stages.{key}"
            ) from exc
        if number > best[0]:
            best = (number, str(one.get("sha", "") or ""))
    return best[1]


def _stories_base(root, cycle: str, member: str = "", where=None) -> str:
    """The ``delivery.base`` among the cycle's story closures that lies
    under all the others (3.2; ``GR._base_of``'s last clause without its
    head check); ``""`` with no story — the head in hand stands. At a
    member, that member's stories alone count — read once through
    :func:`gates.planlib.stories_of`, the one home of the cycle's stories
    filter, kept whose ``repo`` frontmatter names the member, as
    ``gate_release._delivered_closures`` reads them (the round's C1-1) —
    and the ancestry of the bases is read in ``where``, the member's own
    repository, where a git fault is unmeasured and never a silent
    ``False`` (ORCH-1069; the widening's WR-hub-gates-2, WR-hub-gates-18):
    another member's base is no commit of this member's repository."""
    from .cycles import closures_list

    where = where if where is not None else root
    member_stories = None
    if member:
        from ..gates.planlib import stories_of

        member_stories = {
            one["id"] for one in stories_of(root, cycle)
            if str((one["meta"] or {}).get("repo", "") or "") == member
        }
    bases = []
    for closure in closures_list(root, cycle):
        if str(closure.get("workflow", "")) != "story":
            continue
        if member_stories is not None and str(
                closure.get("subject", "")) not in member_stories:
            continue
        delivery = closure.get("delivery")
        value = delivery.get("base", "") if isinstance(delivery, dict) else ""
        if value:
            bases.append(str(value))
    unique = sorted(set(bases))
    if not unique:
        return ""
    if member:
        from ..gates import hubgate

        is_ancestor_among = hubgate.is_ancestor
    else:
        from .worktrees import is_ancestor as is_ancestor_among

        where = root
    for candidate in unique:
        if all(one == candidate or is_ancestor_among(where, candidate, one)
               for one in unique):
            return candidate
    raise _Fault(
        "no base of the cycle's stories is an ancestor of the others: "
        + ", ".join(one[:12] for one in unique)
    )


def _recorded_ids(root) -> tuple:
    """Every commit id the records of every cycle hold (3.2, 5.4 (1)): a
    story closure's ``delivery.merged_sha`` and each id of
    ``delivery.landed``, unless ``delivery.merged_by.how`` is
    ``unreviewed``; a release closure's ``release.commit`` and each
    ``release.landed[i].commit``. Answers ``(ids, fault)``, the fault
    naming the file and the key."""
    from .cycles import cycles_dir
    from .store import StoreCorrupt, read_record

    ids: set = set()
    directory = cycles_dir(root)
    if not directory.is_dir():
        return ids, ""
    for cycle_path in sorted(directory.iterdir()):
        units = cycle_path / "units"
        if not units.is_dir():
            continue
        for path in sorted(units.glob("*.json")):
            try:
                record = read_record(path, "closure-record")
            except StoreCorrupt as exc:
                return ids, str(exc)
            if record is None:
                continue
            try:
                _record_ids_of(record, path, ids)
            except _Fault as fault:
                return ids, fault.what
    return ids, ""


def _record_ids_of(record, path: Path, ids: set) -> None:
    """One closure's recorded ids, by the grammar of RT P1; anything else
    in a named key is a fault naming the file and the key."""
    workflow = str(record.get("workflow", ""))
    if workflow == "story":
        delivery = record.get("delivery")
        if not isinstance(delivery, dict):
            return
        merged_by = delivery.get("merged_by")
        how = merged_by.get("how", "") if isinstance(merged_by, dict) else ""
        if str(how) == "unreviewed":
            return
        merged_sha = str(delivery.get("merged_sha", "") or "")
        if merged_sha and not ID.fullmatch(merged_sha):
            raise _Fault(f"{path.name}: delivery.merged_sha")
        landed = delivery.get("landed")
        if landed is None:
            landed = [merged_sha] if merged_sha else []
        if not isinstance(landed, list):
            raise _Fault(f"{path.name}: delivery.landed")
        for index, one in enumerate(landed):
            one = str(one or "")
            if not one:
                continue
            if not ID.fullmatch(one):
                raise _Fault(f"{path.name}: delivery.landed[{index}]")
            ids.add(one)
        if merged_sha and ID.fullmatch(merged_sha):
            ids.add(merged_sha)
    elif workflow == "release":
        release = record.get("release")
        if not isinstance(release, dict):
            return
        commit = str(release.get("commit", "") or "")
        if commit:
            if not ID.fullmatch(commit):
                raise _Fault(f"{path.name}: release.commit")
            ids.add(commit)
        landed = release.get("landed")
        if landed is None:
            return
        if not isinstance(landed, list):
            raise _Fault(f"{path.name}: release.landed")
        for index, one in enumerate(landed):
            if not isinstance(one, dict):
                raise _Fault(f"{path.name}: release.landed[{index}]")
            one_commit = str(one.get("commit", "") or "")
            if not one_commit:
                continue
            if not ID.fullmatch(one_commit):
                raise _Fault(f"{path.name}: release.landed[{index}].commit")
            ids.add(one_commit)


def _log_range(root, start: str, head: str) -> list:
    """The first-parent commits of ``start..head``, oldest first (3.2,
    T5): NUL between commits, a line a field; another shape is
    ``unmeasured`` (5.4 (2)). Every first-parent commit is a hand commit:
    the factory commits nothing to a product branch of its own motion, so
    no commit is excluded by its paths."""
    raw = git(root, "log", "--first-parent", "--reverse", "-z",
              "--format=%H%n%an%n%s", f"{start}..{head}")
    rows = []
    for record in raw.split("\0"):
        if not record:
            continue
        fields = record.split("\n")
        if len(fields) != 3 or not ID.fullmatch(fields[0]):
            raise GitError(
                "git log answered a shape this tool does not read (5.4): "
                + record[:80], 0, ""
            )
        rows.append({"commit": fields[0], "author": fields[1],
                     "subject": fields[2][:SUBJECT_CHARS]})
    return rows


def _newest_recorded_head(root, story: str) -> str:
    """The ``head`` of the story's newest step record over every run, read
    at the steps' own path with the store's reader (records/step.md): the
    newest by its own time — its file's — then its run's start, then its
    path. A record whose head is empty (a step with no worktree) is passed
    over; ``""`` when none names one. A record that does not read raises
    the store's ``StoreCorrupt`` (the caller's 5.1 edge)."""
    from .runs import runs_list
    from .steps import step_key, step_path
    from .store import read_record

    found = []
    key = step_key("story", story, "x", 1)
    for run in runs_list(root):
        folder = step_path(root, str(run.get("id", "")), key).parent
        for path in folder.glob("*.json"):
            record = read_record(path, "step-record") or {}
            named = str(record.get("head", "") or "")
            if named:
                found.append((path.stat().st_mtime_ns, str(run.get("start", "")),
                              str(path), named))
    return max(found)[-1] if found else ""


def _target_heads(where, root, config, cycle: str) -> list:
    """The heads of the target branch the story's range leaves out, as
    ``where`` holds them: the branch's own (``refs/heads/<branch>``) and
    every remote's tracking ref of it (``refs/remotes/<remote>/<branch>``,
    so a story that merged the remote's head names none of its commits);
    ``[]`` when none stands."""
    from .cycles import cycle_read

    branch = target_branch(root, config, cycle_read(root, cycle) or {})
    return git(where, "for-each-ref", "--format=%(objectname)",
               f"refs/heads/{branch}", f"refs/remotes/*/{branch}").split()


def _unrecorded_rows(where, recorded: str, head: str, targets: list) -> list:
    """The ``(commit, author)`` pairs of ``recorded..head``, oldest first,
    no merge among them and nothing a head of ``targets`` holds (ORCH-626).
    The author is ``Name <email>``, read with ``-z`` as T-BRANCH reads it;
    another shape is a fault (5.4 (2))."""
    raw = git(where, "log", "--reverse", "--no-merges", "-z",
              "--format=%H%x1f%an <%ae>", f"{recorded}..{head}",
              "--not", *targets)
    rows = []
    for record in raw.split("\0"):
        record = record.strip()
        if not record:
            continue
        commit, mark, author = record.partition("\x1f")
        if not mark or not ID.fullmatch(commit):
            raise GitError(
                "git log answered a shape this tool does not read (5.4): "
                + record[:80], 0, ""
            )
        rows.append((commit, author.strip()))
    return rows


def _cycle_listing(root, cycle: str, *, wave: str = ""):
    """The listing the packet and the change log read (3.5): the wave's
    own range for a wave; for the release packet and the change log the
    cycle's whole range, from the cycle's first perimeter's start to the
    release closure's ``approved`` (1.4 row 6, T-GAP: both list every
    hand commit of the cycle). Answers a :class:`Listing`; the fault's
    text when the measurement cannot even be begun (5.1 row 6: the packet
    and the change log print it as their one line); ``None`` when there
    is no target branch to measure. Never raises."""
    from ..config import load
    from .cycles import cycle_read
    from .store import StoreCorrupt

    try:
        config = load(root / ".factory" / "factory.toml")
        record = cycle_read(root, cycle) or {}
        branch = target_branch(root, config, record)
        if not branch:
            return None
        from .remotes import branch_remote

        if not branch_remote(root, branch).ok:
            return None
        head = _measured_head(root, config, branch)
        before = wave
        if wave:
            covered = _covered_head(root, cycle, wave)
            if covered:
                head = covered
        else:
            approved = _release_approved(root, cycle)
            if approved:
                from .worktrees import is_ancestor

                try:
                    if is_ancestor(root, approved, head):
                        head = approved
                except GitError:
                    pass
            # The whole cycle: bounded where the cycle's first perimeter
            # began, never by the wave closed last (whose round would cut
            # the earlier hand commits out of the packet and the log).
            before = _first_wave(root, cycle)
        return listing(root, cycle, branch=branch, head=head, before=before)
    except (ConfigError, GitError, _Fault, OSError, ValueError,
            StoreCorrupt) as exc:
        return str(exc)


def _measured_head(root, config, branch: str) -> str:
    """The head the packet and the change log measure (D6, no network):
    the branch's own commit in ``local`` mode; the tracking ref's in
    ``pr`` mode — the local branch is not what a delivery lands on."""
    from ..delivery.checks import delivery_mode

    if delivery_mode(config) == "pr":
        from .remotes import branch_remote

        remote = branch_remote(root, branch).remote
        if not remote:
            return ""
        return _ref_head(root, f"refs/remotes/{remote}/{branch}")
    return _ref_head(root, branch)


def _ref_head(root, ref: str) -> str:
    try:
        return git(root, "rev-parse", ref).strip()
    except GitError:
        return ""


def _first_wave(root, cycle: str) -> str:
    """The plan's first wave, whose start bounds the cycle's whole range
    (3.5): the smallest key of the plan closure's ``waves``; ``""`` with
    no waves — every wave is then past ``before``, and the start falls to
    the baseline, the stories' base or the head."""
    from .cycles import closure_read

    plan = closure_read(root, cycle, "plan", "") or {}
    waves = plan.get("waves")
    if not isinstance(waves, dict) or not waves:
        return ""
    return min((str(one) for one in waves), key=str)


def _covered_head(root, cycle: str, wave: str) -> str:
    """The commit the wave's own gate covered: its highest ``done`` round's
    ``sha``; ``""`` when the wave closure holds none. A closure whose
    rounds cannot be read faults (5.1): the fault rises to
    :func:`_cycle_listing`, whose one fault line names the file and the
    key — the packet never labels a wave's own commits by the release."""
    from .cycles import closure_read

    closure = closure_read(root, cycle, "wave", wave)
    if closure is None:
        return ""
    return _round_sha(root, closure, wave, cycle)


def _release_approved(root, cycle: str) -> str:
    """The release closure's ``approved`` commit, by the promise ``REL``
    3.4 names (3.5); ``""`` when no closure is there or it names none."""
    from .cycles import closure_read

    closure = closure_read(root, cycle, "release", "") or {}
    release = closure.get("release")
    approved = release.get("approved", "") if isinstance(release, dict) else ""
    approved = str(approved or "")
    return approved if ID.fullmatch(approved) else ""


def _covering(root, cycle: str, wanted: Listing) -> dict:
    """The wave that covered each of the listing's commits (TDC T-GAP):
    the first closed wave whose round's head holds the commit — the
    round's head is the wave's own perimeter's end, so the commit lies in
    that wave's span. A commit no round's head holds is the release
    perimeter's."""
    from .cycles import closure_read

    plan = closure_read(root, cycle, "plan", "") or {}
    waves = plan.get("waves")
    if not isinstance(waves, dict) or not wanted.commits:
        return {}
    ends: list = []
    for wave in sorted((str(one) for one in waves), key=str):
        closure = closure_read(root, cycle, "wave", wave)
        if closure is None or closure.get("state", "") != "closed":
            continue
        end = _covered_head(root, cycle, wave)
        if end:
            ends.append((wave, end))
    covers: dict = {}
    for row in wanted.commits:
        for wave, end in ends:
            # the commit lies in this wave's span when it stands at or
            # before the wave's own end: (E_previous, E_end].
            if ancestry(root, row["commit"], end) == "yes":
                covers[row["commit"]] = wave
                break
    return covers


def _spec_gaps(root, cycle: str) -> dict:
    """The ``spec-gap`` decisions of the cycle by their unit (D8): the
    newest decision of each unit, its ``<id>: <status>`` mark — a blocked
    result names no commit, so the packet ties one to a hand commit by
    its unit (T-GAP). A decision record that cannot be read is the mark
    ``spec-gap: not readable: <why>`` on the line it would have marked
    (5.1 row 6), never a faulted packet."""
    from .decisions import decision_status, decisions_list

    try:
        rows = decisions_list(root, cycle=cycle, kind="spec-gap")
    except (StoreError, OSError, ValueError) as exc:
        # The walk's fault is no unit's: it marks every line that has no
        # mark of its own — a wave's as well as the release's (5.1 row 6).
        return {"*": f"spec-gap: not readable: {exc}"}
    newest: dict = {}
    for qualified, _record in rows:
        bare = qualified.split("@", 1)[0]
        unit = bare[len("spec-gap."):] if bare.startswith("spec-gap.") else ""
        newest[unit] = bare
    out: dict = {}
    for unit, bare in newest.items():
        try:
            out[unit] = f"{bare}: {decision_status(root, bare)}"
        except (StoreError, OSError, ValueError, KeyError) as exc:
            out[unit] = f"spec-gap: not readable: {exc}"
    return out


def _is_wave_of_plan(root, cycle: str, wave: str) -> bool:
    from .cycles import closure_read

    plan = closure_read(root, cycle, "plan", "") or {}
    waves = plan.get("waves")
    return isinstance(waves, dict) and wave in waves


def at_hub(root) -> bool:
    """Whether this project is a hub (HC-6): ``vsdd.hub.is_hub`` imported
    inside — hub-state's module beside ``vsdd.state``, not inside it —
    and absent means no hub. The promise answers from the project's
    configuration, which is read here. Only the import is guarded: the
    read's and the answer's own faults are the packet's edge (5.1), never
    a silenced no."""
    try:
        from ..hub import is_hub
    except ImportError:
        return False
    from ..config import load

    return bool(is_hub(load(Path(root) / ".factory" / "factory.toml")))


def _story_review_items(project, story: str, head: str) -> tuple:
    entries, fault = _hand_entries(project, story)
    if fault:
        return None, fault
    held = []
    for index, one in enumerate(entries):
        commit, author, entry_fault = _read_entry(one, index, story)
        if not commit:
            return None, entry_fault
        try:
            if head and not _holds(project, head, commit):
                continue
        except _Fault as fault:
            return None, fault.what
        held.append({"commit": commit, "author": author})
    return [item(one["commit"]) for one in held], ""


def _hand_entries(root, story: str) -> tuple:
    """The story closure's ``delivery.hand_commits`` entries:
    ``(entries, fault)`` — the fault names the closure when it cannot be
    read (5.1: a corrupt record, two cycles holding the subject); ``""``
    when the entries are there or the closure holds none."""
    from .cycles import closure_find
    from .store import DecisionRefused, StoreCorrupt

    try:
        closure = closure_find(root, "story", story)
    except (StoreCorrupt, DecisionRefused) as exc:
        return [], f"the story {story}'s closure cannot be read: {exc}"
    if closure is None:
        return [], ""
    delivery = closure.get("delivery")
    entries = delivery.get("hand_commits") if isinstance(delivery, dict) else None
    if entries is None:
        return [], ""
    if not isinstance(entries, list):
        return [], f"the story {story}'s closure: delivery.hand_commits"
    return entries, ""


def _read_entry(one, index: int, story: str) -> tuple:
    """One ``delivery.hand_commits`` entry read: ``(commit, author,
    fault)`` — the fault names the entry when it is no map or holds no
    commit id (RT P1, 3.4); the other fields are ``""`` then."""
    where = f"the story {story}'s closure: delivery.hand_commits[{index}]"
    if not isinstance(one, dict):
        return "", "", where
    commit = str(one.get("commit", "") or "")
    if not ID.fullmatch(commit):
        return "", "", where + " has no commit id"
    return commit, str(one.get("author", "") or ""), ""


def _range_review_items(project, workflow: str, subject: str, head: str,
                        cycle: str = "") -> tuple:
    """The items of a wave's or the cycle's listing (3.4). ``cycle`` names
    the cycle the verdict judges: at a named cycle the closure read is that
    cycle's own (``closure_read``, as the release gate's round source reads
    it), so a verify closure of another open cycle stands not in the way;
    with none named the read is the one open cycle's, as it always was."""
    from ..config import load
    from .cycles import closure_find, closure_read, cycle_read
    from .store import DecisionRefused, StoreCorrupt

    try:
        closure = (closure_read(project, cycle, workflow, subject) if cycle
                   else closure_find(project, workflow, subject))
    except (StoreCorrupt, DecisionRefused) as exc:
        return None, f"the {workflow}'s closure cannot be read: {exc}"
    cycle = str(closure.get("cycle", "")) if closure else ""
    try:
        config = load(Path(root_of(project)) / ".factory" / "factory.toml")
        record = cycle_read(project, cycle) if cycle else {}
        branch = target_branch(project, config, record)
        wanted = listing(project, cycle, branch=branch, head=head,
                         before=(subject if workflow == "wave" else ""))
    except (ConfigError, GitError, ValueError, OSError, StoreCorrupt) as exc:
        return None, str(exc)
    if wanted.state == "off":
        return [], ""
    if wanted.state != "listed":
        return None, wanted.error
    items = [item(one["commit"]) for one in wanted.commits]
    if wanted.more > 0:
        items.append(MORE)
    return items, ""


def _holds(root, head: str, commit: str) -> bool:
    """Whether a recorded commit stands on the head's line (3.2): ``yes``
    is held, ``no`` is not — and ``unknown`` is a fault, never ``no``
    (5.1: git's exit 128 is no answer, so a commit git cannot place is
    not silently dropped from the verdict)."""
    where = ancestry(root, commit, head)
    if where == "unknown":
        raise _Fault(
            f"the placement of {commit[:12]} against {head[:12]} cannot "
            "be read from git"
        )
    return where == "yes"


# ----------------------------------------------------- patches and records --


def _parent_of(root, commit: str) -> str:
    """The commit's first parent, or ``""`` for a commit with none."""
    parents = git(root, "rev-list", "--parents", "-n", "1", commit).split()
    return parents[1] if len(parents) >= 2 else ""


def _changed_paths(root, commit: str) -> str:
    """The commit's changed paths, NUL separated; for a commit with no
    parent, ``diff-tree --root`` (no SHA-1 empty-tree constant — the id
    grammar holds SHA-256 repositories too)."""
    parent = _parent_of(root, commit)
    if parent:
        return git(root, "diff", "--no-color", "--no-ext-diff",
                   "--name-only", "-z", parent, commit)
    return git(root, "diff-tree", "--root", "-r", "--no-commit-id",
               "--name-only", "-z", commit)


def _write_patch(root, commit: str, evidence: str, git_at=None) -> str:
    """The commit's patch, in the subject's evidence folder (D7, T5): the
    commit, author, date and subject lines, then the diff against the
    first parent — ``diff-tree --root`` for a commit with none — by
    rename. The diff is read through :func:`gates.diffpatch.read_patch` —
    git's own words, then the ``--text --no-textconv`` words, more than
    one read, and the candidate blobs through ``cat-file`` with them
    (plan D11's byte read): a diff that decodes
    as UTF-8 is written as the text reader answers it, byte for byte the
    strict encode's file; one that does not is git's bytes, one final
    newline off, as :func:`gates.diffpatch.write_patch` writes (finding
    co-final-product-47-C1-1). The head lines are the text reader's
    answer and encode with ``'utf-8', 'surrogateescape'``: a repository
    whose ``i18n.logOutputEncoding`` is not UTF-8 keeps the author's
    bytes, where the strict encode would raise (finding
    co-final-product-232-C1-1). ``git_at`` names the tree the git reads
    run in. A patch the folder already holds is kept: every write of one
    commit's patch has the same bytes (the id, author and content are the
    commit's), so the listing's write and the entry's read agree and each
    patch is written once. Answers the path."""
    from .gate_evidence import evidence_dir
    from .store import write_via_tmp
    from ..gates.diffpatch import patch_text, read_patch

    root = root_of(root)
    where = git_at if git_at else root
    commit = str(commit)
    parent = _parent_of(where, commit)
    head_lines = git(where, "show", "-s", "--format="
                     "commit %H%nauthor %an <%ae>%ndate %aI%nsubject %s",
                     commit)
    if parent:
        # --text --no-textconv (ORCH-1558, one rule with gates/diffpatch.py's
        # read_patch): the reviewer reads the changed lines of a file git can
        # read as text whatever an attribute of the tree says, and no
        # textconv filter's view stands in for the file's true bytes; a
        # section whose blob holds a NUL byte keeps git's own words — the
        # one 'Binary files' line unless an attribute makes git read the
        # file as text or through a textconv driver, in which case its
        # words are what the base wrote.
        raw = read_patch(
            where,
            ("diff", "--no-color", "--no-ext-diff", parent, commit),
            ("diff", "--no-color", "--no-ext-diff", "--text", "--no-textconv",
             parent, commit))
    else:
        raw = read_patch(
            where,
            ("diff-tree", "--root", "-p", "--no-commit-id", "--no-color",
             commit),
            ("diff-tree", "--root", "-p", "--no-commit-id", "--no-color",
             "--text", "--no-textconv", commit))
    target = evidence_dir(root, evidence) / f"hand.{commit[:12]}.patch"
    if not target.exists():
        # ORCH-1679's one home of the writers' text rule
        # (co-final-product-367-C1-4): the body is
        # :func:`gates.diffpatch.patch_text`'s — a diff that decodes as
        # UTF-8 with every \r\n and every lone \r a \n and one final
        # newline off, git's own bytes with one final newline off where it
        # does not — and the head lines and the trailing newline are as
        # they were.
        body = patch_text(raw)
        write_via_tmp(target, head_lines.encode("utf-8", "surrogateescape")
                      + b"\n" + body + b"\n")
    return str(target)


def _class_of(root, path: str):
    """The product class of one changed path (3.1): ``None`` — the entry's
    ``other`` class, the 5.1 row of ``entry`` — when the path cannot be
    classed. A configuration that cannot be read is no classing (5.1):
    ``ConfigError`` rises to ``entry``, whose row it is."""
    from .. import project as project_mod

    try:
        return project_mod.path_class(str(Path(root_of(root)) / path),
                                      root=root_of(root))
    except ConfigError:
        raise  # the 5.1 row of entry: an unreadable configuration classes no path
    except (OSError, ValueError):
        return None


def _hand_dir(root) -> Path:
    from .gate_evidence import evidence_dir

    return evidence_dir(root_of(root), HAND_EVIDENCE)


def _read_hand_record(root, name: str):
    from .store import read_record

    return read_record(_hand_dir(root) / name)


def _write_record(path: Path, record: dict) -> None:
    from .store import write_via_tmp

    text = json.dumps(record, indent=2, ensure_ascii=False, sort_keys=True)
    write_via_tmp(path, (text + "\n").encode("utf-8"))


def _now() -> str:
    from .store import now

    return now()


def _closure_file(cycle: str, workflow: str, subject: str = "") -> str:
    name = workflow + (f".{subject}" if subject else "")
    return f".factory/cycles/{cycle}/units/{name}.json"


def _changelog_line(row: dict) -> str:
    return f"- {row['subject']} ({row['commit'][:12]}, by hand)"
