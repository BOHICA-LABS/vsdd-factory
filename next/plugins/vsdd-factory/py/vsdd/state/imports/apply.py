"""The applier of the import: the five states and their steps (plan 5.2,
5.3, D1, D3, D10).

One loop, the state read from disk each turn; every step is one killable
unit, so a killed import resumes at the state it died in and finishes (A4).
The destructive actions of 5.3 -- moving the state branch, resetting the
mount, removing the import's work directory, removing clean story worktrees
-- each carry its proof first. Every file is written by ``write_via_tmp`` or
a store; the plan is pure (D2), so a dry run, an import and a restart agree.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import stat
import tempfile
from dataclasses import dataclass
from pathlib import Path

from ...config import ConfigError
from ...config import loads as load_config
from .. import detection
from ..cycles import STANDING, closure_update
from ..decisions import decision_open, settle_decision
from ..digests import spec_digest
from ...gates import baseline as BL
from ..gitrun import GitError, git as run_git
from ..gitrun import git_bytes
from ..mount import STATE_BRANCH, ensure_excludes, is_state_mount, mounted
from ..mount import state_remotes
from ..requests import request_new, requests_queued
from ..store import StoreBusy, StoreRefused, locked, now as now_stamp, write_via_tmp
from . import IMPORT_SUBJECT, REPORT_REL, TAG
from . import ImportRefused
from . import plan as plan_module
from . import report as report_module

__all__ = ["IMPORT_SUBJECT", "ImportRefused", "REPORT_REL", "TAG", "run"]

_W = ".git/vsdd-import"  # the import's work directory (plan 5.3 c)
_OWNER = "vsdd import"
_M6 = "is not the import's work directory; move it aside"
# The mount remedy of plan 3.5, word for word (widen-importer-r5-C1-1, the
# ruling of round 6). No registration name closes the moved-aside class: the
# tool cannot see a directory a person moved elsewhere by hand, so a worktree
# moved aside and pruned keeps a pointer that names its old registration and
# the next add at .factory takes that name -- a declared limit, written into
# the spec, never a remedy the command carries.
_MOUNT_CMD = "git worktree add .factory factory-artifacts"
_M3 = (f"the old state is not mounted; the worktree add runs in your own "
       f"terminal: run {_MOUNT_CMD}")
_STATE_REF = f"refs/heads/{STATE_BRANCH}"
_NO_STATE = (
    "there is no pre-1.0 state here (no factory-artifacts branch); "
    "vsdd init --fresh starts a project without an import"
)
_M3_PRUNED = (
    "the old state's mount .factory is a registration whose directory is gone; "
    "the prune and the add run in your own terminal: "
    f"run git worktree prune && {_MOUNT_CMD}"
)

# The one general refusal of the mount check (WR-importer-C1-3, the ruling of
# round 5): one constant and two short phrases drawn from the small tables
# below. It names no command that changes anything.
_NOT_MOUNTED = "the old state is not mounted at .factory"
_NEEDS_MOUNT = (
    "the import needs the branch factory-artifacts checked out in a worktree at "
    ".factory and nothing else there -- git worktree list shows what git holds; "
    "set that up and run again"
)
_AT_NOTHING = "nothing stands at .factory"
_AT_STRAY = "a file or a link stands at .factory"
_AT_DIR_WITHOUT_GIT = "a directory without a .git entry stands at .factory"
_AT_DIR_WITH_GIT = "a directory with a .git entry stands at .factory"
_AT_OPAQUE = "what stands at .factory cannot be read"
_GIT_SILENT = "git's own lists do not answer"

#: The fields of a ``git worktree list --porcelain -z`` record the reader
#: knows; a record carrying any other field is a fact the run does not know
#: and takes the general refusal (WR-importer-C1-3).
_KNOWN_FIELDS = frozenset(
    {"worktree", "HEAD", "branch", "bare", "detached", "locked", "prunable"}
)


def _m3_stray(target: str) -> str:
    """The refusal for a mount path where something stands that is no worktree
    of the state branch (WR-importer-C1-3). The remedy's move-aside target is
    the one the refusal saw free, quoted for the shell: run as printed, it
    moves the stray and never overwrites what a person had aside."""
    return (
        "the old state's mount .factory is not a worktree: move it aside "
        f"(mv .factory '{target}'), then, in your own terminal: "
        f"run git worktree prune && {_MOUNT_CMD}"
    )


def _general_refusal(at: str, where: str) -> str:
    """The one refusal for every combination of facts the closed table does
    not name: the two facts the run read, what the import needs, and to run
    again -- no command that changes anything (WR-importer-C1-3)."""
    return f"{_NOT_MOUNTED} ({at}; {where}): {_NEEDS_MOUNT}"
_PRUNABLE = "the story worktree's directory is gone or unusable: git worktree prune"
_IMPORT_REASON = IMPORT_SUBJECT.removeprefix("factory: ")


@dataclass
class _Prepared:
    """The plan and what surrounded its making: the configuration text the
    detection rendered, its answers, and the baseline's facts. ``outside``
    holds the old tree's entries that are no regular files -- tracked
    symlinks, submodules -- named in the report's ``not_imported``."""

    plan: object
    config_text: str
    detected: dict
    undetected: list
    head: str
    release_tag: str
    outside: list


def run(root, *, dry_run: bool, auto_allow: str, now=None, caller=None,
        keyed: bool = False) -> dict:
    """The whole import (plan 3.1's ``run``). Returns the printed object.
    Raises :class:`ImportRefused` for every refusal; the caller turns it
    into the dispatcher's refusal. ``caller`` is the call's caller marker,
    read the dispatcher's way (``callers.caller`` in the command, one read
    off ``inv.caller_key``), or ``None``; ``keyed`` says the call carried a
    key at all. A call that carries one has the old paths of a class its
    row denies withheld from the printed object (fix-import-titles-C1-1);
    a key set whose marker cannot be read is fail closed -- every old name
    is withheld."""
    root = Path(root).resolve()
    if not (root / ".git").is_dir():
        raise ImportRefused(
            "this is not a repository root (.git is not a directory here); "
            "run vsdd import at the repository's own root"
        )
    now = now or now_stamp()
    reader = _reader_of(caller, keyed)
    try:
        _require_identity(root)
        # The refusals of none, unmounted, partial and 1.0 are proved before
        # the lock is taken, and so is the blocked check of legacy and
        # tagged: taking the lock creates .factory/local/flush.lock, so a
        # refused run would leave the very file that breaks M3's and the
        # init --fresh remedies, and a blocked run would plant a local/
        # path the remedy's own add -A commits into the archived branch
        # (WR-importer-10, WR-importer-C1-3). Under the lock the refusals
        # are proved again from the disk, but the blocked answer and the
        # 1.0 refusal have no copies there (WR-importer-C1-3: their remedies
        # predate the lock's own file).
        blocked = _prove_before_the_lock(root, dry_run=dry_run, reader=reader)
        if blocked is not None:
            return blocked
        with locked(root, "flush.lock"):
            return _run_locked(root, dry_run=dry_run, auto_allow=auto_allow, now=now,
                               reader=reader)
    except StoreBusy:
        raise ImportRefused("state is busy; run again") from None  # M5
    except GitError as exc:
        raise ImportRefused(f"git failed: {exc.stderr}; run again") from None
    except StoreRefused as exc:
        raise ImportRefused(f"the store refused: {exc}") from None
    except ConfigError as exc:
        # a configuration text that does not load refuses before the tag
        # (plan 5.1; WR-importer-15)
        raise ImportRefused(f"the rendered configuration does not load: {exc}") from None


def _state_mount(root: Path) -> bool:
    """True when ``.factory`` is the state branch's registered worktree of
    this repository (WR-importer-C1-3): :func:`mount.is_state_mount` proves
    the pointer a regular file and its gitdir a registration of this
    repository that points back at ``.factory``, and :func:`mount.mounted`
    proves that registration's HEAD naming the state branch. Facts git
    records, in the place of the ``.git``-exists probe that read a worktree
    of another branch, a stale pointer, a plain file and a directory the run
    may not read as a mount. Neither helper raises; a mount it cannot read
    is no state mount."""
    return is_state_mount(root) and mounted(root)


def _refuse_unmounted(root: Path) -> None:
    """The mount refusal (WR-importer-C1-3, the ruling of round 5).

    The facts are two, read in the root and nowhere else: what stands at
    ``.factory`` (``os.lstat``, and one directory read for an entry named
    ``.git``), and the records of ``git worktree list --porcelain -z``. The
    refusal prints a command only when the facts are exactly a row of one
    closed table -- this function, in the order below -- and the generated
    test runs every printed command over every combination of facts; every
    other combination of facts, and every fact the run cannot read or does
    not know, gets the one general refusal, which names no command. Raised
    wherever the old proof would have run git in the parent."""
    raise ImportRefused(_mount_refusal(root))


def _mount_refusal(root: Path) -> str:
    """The refusal's text: a command for a row of the closed table, the
    general refusal otherwise (WR-importer-C1-3). Each row is judged by its
    own facts (widen-importer-r5-C2-1, the ruling of round 6): records
    beside the main worktree that lie neither at ``.factory`` nor on the
    state branch are no fact of the rows -- M3 prunes and moves nothing --
    while the pruning row admits exactly one prunable record, its own at
    ``.factory``, and the stray row every prunable record of the branch's
    own: ``git worktree prune`` would take any other prunable record too,
    and a commit that only a pruned detached record held would be left on no
    ref. A record lying under ``.factory`` dies with the stray's move-aside
    or the remedy's prune -- either way the general refusal."""
    at = _at_factory_fact(root)
    try:
        records = _worktree_records(root)
    except (ImportRefused, GitError):
        # git's list failing to come at all is a fact the run cannot read,
        # like a record of another form (WR-importer-C1-3, part 5)
        return _general_refusal(at, _GIT_SILENT)
    for record in records:
        if any(field not in _KNOWN_FIELDS for field in record):
            return _general_refusal(at, _GIT_SILENT)
        record["main"] = _same_path(record["worktree"], root)
        record["present"] = os.path.lexists(record["worktree"])
        record["pruned"] = "prunable" in record or not record["present"]
    at_factory = [r for r in records if _same_path(r["worktree"], root / ".factory")]
    nested = [r for r in records if _under_factory(r["worktree"], root)]
    holders = [r for r in records if r.get("branch") == _STATE_REF]
    live_holders = [r for r in holders if not r["pruned"] and r["present"]]
    local = bool(
        run_git(root, "rev-parse", "--verify", "--quiet", _STATE_REF, check=False).strip()
    )
    remotes = _remote_state(root)
    if remotes is None:
        return _general_refusal(at, _GIT_SILENT)
    held, orphan = remotes
    prunable = [r for r in records if "prunable" in r]
    prunable_holders = [r for r in prunable if r in holders]
    nothing = at == _AT_NOTHING
    clean_aside = all(r["pruned"] and "locked" not in r for r in (*at_factory, *holders))
    # the main worktree is listed, and nothing sits under the mount path:
    # whatever else git lists is no fact of rows (i) to (iii); a list that
    # names no worktree at all is a fact no command row reads
    beside = not nested and bool(records) and records[0]["main"]
    # (i) and (ii): nothing at the path, no record at it, none on the branch;
    # the branch local (i), or absent and held by exactly one configured
    # remote with no other tracking ref naming it (ii), whose name may hold
    # a slash (widen-importer-r4-C2-1). A story worktree in flight, a
    # prunable record elsewhere -- whatever live records stand beside -- M3
    # prunes and moves nothing (widen-importer-r5-C2-1).
    if (beside and nothing and not at_factory and not holders
            and (local or (len(held) == 1 and not orphan))):
        return _M3
    # (iii): a person deleted the directory; the registration stays, prunable
    # and unlocked, and holds the branch, and no other record is prunable --
    # whatever live records stand beside it (widen-importer-r5-C2-1).
    if (nothing and local and len(at_factory) == 1 and len(holders) == 1
            and at_factory[0] is holders[0] and clean_aside
            and not nested and len(prunable) == 1 and prunable[0] is at_factory[0]):
        return _M3_PRUNED
    # (iv): a stray that holds no .git entry -- a file, a dangling link, a
    # link whose target carries no .git entry, or a directory without one; a
    # link over a .git entry would cross-wire the moved-aside target -- no
    # live record on the branch, and every prunable record one of the state
    # branch's own, gone or replaced by the stray.
    if (at in (_AT_STRAY, _AT_DIR_WITHOUT_GIT) and local and not live_holders
            and clean_aside and not nested and len(prunable) == len(prunable_holders)
            and all(not r["present"] or _same_path(r["worktree"], root / ".factory")
                    for r in prunable_holders)
            and not os.path.lexists(root / ".factory" / ".git")):
        return _m3_stray(_free_aside(root))
    return _general_refusal(
        at, _branch_place(local, held, orphan, holders, live_holders)
    )


def _branch_place(local: bool, remotes: list[str], orphan: bool, holders: list,
                  live_holders: list) -> str:
    """The refusal's second phrase: where git's list holds the state branch
    (WR-importer-C1-3), named, never ordered about."""
    if live_holders:
        if any(r["main"] for r in live_holders):
            return "git lists the state branch in the main worktree"
        shown = " and ".join(r["worktree"] for r in live_holders[:2])
        return f"git lists the state branch at {shown}"
    if holders:
        shown = holders[0]["worktree"]
        return f"git lists the state branch at a gone path ({shown})"
    if not local and len(remotes) == 1:
        return f"the state branch is on the remote {remotes[0]}"
    if not local and remotes:
        return f"the state branch is on the remotes {', '.join(remotes)}"
    if not local and orphan:
        return "a tracking ref names the state branch with no configured remote"
    return "git lists no worktree on the state branch"


def _at_factory_fact(root: Path) -> str:
    """What stands at ``.factory``, by ``os.lstat`` and one directory read
    and nothing else (WR-importer-C1-3): nothing; a directory, with an
    answer for an entry named ``.git`` when the directory can be read; a
    file or a link; and, when even the listing is refused, the fact the run
    admits it cannot read."""
    path = root / ".factory"
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        return _AT_NOTHING
    except OSError:
        return _AT_OPAQUE
    if not stat.S_ISDIR(st.st_mode):
        return _AT_STRAY
    try:
        names = os.listdir(path)
    except OSError:
        return _AT_OPAQUE
    return _AT_DIR_WITH_GIT if ".git" in names else _AT_DIR_WITHOUT_GIT


def _same_path(left: str, right: Path) -> bool:
    """True when the path git gave is the path the run holds: git normalises
    the paths of its records, including a registration made with relative
    paths, so the comparison never joins a stored ``gitdir`` by hand
    (WR-importer-C1-3)."""
    if not os.path.isabs(left):
        return False
    return os.path.normpath(left) == os.path.normpath(str(right))


def _remote_state(root: Path) -> tuple[list[str], bool] | None:
    """The configured remotes that hold the state branch, sorted, and whether
    any tracking ref names the branch with no configured remote behind it
    (widen-importer-r4-C2-1); ``None`` when git fails to say, which the
    callers turn into the general refusal. The names come from the configured
    remotes themselves (:func:`mount.state_remotes`), never from a glob over
    ref names -- a remote's name may hold a slash, which the pattern
    ``refs/remotes/*/factory-artifacts`` misses, and the tracking refs it does
    find say nothing of whether a remote is configured at all. A ref under
    ``refs/remotes/<name>/`` of a configured remote is that remote's, whatever
    deeper shape its name carries, and is never an orphan -- the configured
    names read as ``git remote`` lists them, the one reading
    :func:`mount.state_remotes` itself uses (widen-importer-r4-C2-1 part b)."""
    try:
        held = state_remotes(root)
        from ..remotes import remote_names as remote_names_of

        configured = remote_names_of(root, run_git=run_git)
        raw = run_git(root, "for-each-ref", "--format=%(refname)", "refs/remotes/")
    except GitError:
        return None
    suffix = f"/{STATE_BRANCH}"

    def orphan_ref(line: str) -> bool:
        name = line.strip()
        if not name.endswith(suffix):
            return False
        return not any(
            name.startswith(f"refs/remotes/{remote}/") for remote in configured
        )

    orphan = any(orphan_ref(line) for line in raw.splitlines() if line.strip())
    return sorted(set(held)), orphan


def _under_factory(path: str, root: Path) -> bool:
    """True when a record's path lies strictly under ``.factory``: a worktree
    registered inside the mount path loses its directory to the stray's
    move-aside or its registration to the remedy's prune
    (WR-importer-C1-3, the fifth check on the class)."""
    base = os.path.normpath(str(root / ".factory"))
    given = os.path.normpath(path)
    return given != base and given.startswith(base + os.sep)


def _no_state_branch_refusal(root: Path) -> str:
    """The refusal for a local state branch that is absent
    (widen-importer-r4-C2-1): when a configured remote holds the branch, or
    a tracking ref names it, the branch is mountable and the mount's own
    refusal decides, on the same facts and closed table; the no-branch
    refusal only when nothing of the branch exists at all."""
    state = _remote_state(root)
    if state is None or state[0] or state[1]:
        _refuse_unmounted(root)  # raises the mount refusal
    return _NO_STATE


def _free_aside(root: Path) -> str:
    """The first sibling at which the moved-aside mount lands free:
    ``.factory.aside`` when nothing stands there, else the first of
    ``.factory.aside-2``, ``.factory.aside-3`` and so on that is free
    (WR-importer-C1-3: the printed remedy is safe to run as printed)."""
    if not os.path.lexists(root / ".factory.aside"):
        return ".factory.aside"
    number = 2
    while os.path.lexists(root / f".factory.aside-{number}"):
        number += 1
    return f".factory.aside-{number}"


def _reader_of(caller: dict | None, keyed: bool = False):
    """The caller's wall row as ``(deny, allow)``, ``None`` for a person's
    own call, and the fail-closed sentinel for a keyed call the reader
    cannot resolve (fix-import-titles-C1-1): the printed object withholds
    an old path whose class the row denies, judged by the same shipped
    tables the hook's read-walls rule judges. The row resolves the way the
    rules resolve it, ``hooks.policy``'s ``row``: the empty ``agent_type``
    of the main session's marker is the main row, an unlisted type is
    ``other``. A table that will not load reads fail closed -- a missing
    table relaxes nothing (hooks/policy.py)."""
    if caller is None:
        return _WITHHOLD_ALL if keyed else None
    try:
        from ...hooks.policy import PolicyInvalid, tables

        row = tables().row(str(caller.get("agent_type", "")))
    except PolicyInvalid:
        return _WITHHOLD_ALL
    return (
        tuple(row.get("read_deny", []) or []),
        tuple(row.get("read_allow", []) or []),
    )


class _WithholdAll:
    """The fail-closed reader (fix-import-titles-C1-1): a keyed call whose
    marker, table or classing cannot be read withholds every old name --
    the tool never claims a person's run it cannot prove."""


_WITHHOLD_ALL = _WithholdAll()


def _prove_before_the_lock(root: Path, *, dry_run: bool, reader=None) -> dict | None:
    """The refusals that a run must raise while it has written nothing at
    all (plan 1.4: refused, nothing changed): the state branch; the mount
    -- whatever the tag stands (WR-importer-C1-3: a kill after the tag
    leaves the tag at the tip and its mount may be gone with it); the 1.0
    refusal before the blocked check, so an ``init --fresh`` project with
    ordinary uncommitted work is refused as 1.0, never blocked toward M1
    (widen-importer-r3-C1-1) -- and, for the states that read the mount as
    their old tree, the uncommitted-work check (WR-importer-10). Returns
    the blocked object when the old state is dirty, else ``None``."""
    tip = run_git(
        root, "rev-parse", "--verify", "--quiet", f"refs/heads/{STATE_BRANCH}", check=False
    ).strip()
    if not tip:
        raise ImportRefused(_no_state_branch_refusal(root))
    if not _state_mount(root):
        _refuse_unmounted(root)  # M3 whatever the tag: git would read the parent
    tag_sha = _tag_sha(root)
    if not tag_sha:
        _check_legacy_mount(root, tip)
    if not _import_commit_of(root, tip):
        # the blocked rows of 5.2 read only legacy and tagged, and git alone
        mount_uncommitted, all_deleted, state_md_edited, worktree_uncommitted = (
            _uncommitted_of(root)
        )
        if mount_uncommitted or worktree_uncommitted:
            # widen-importer-r6-C2-2, the ruling of the close-out: ONE rule
            # in the place of the status codes -- M1's `git add -A` commit
            # drops STATE.md from the tip's tree exactly when the mount's
            # working tree holds no regular file STATE.md, so the fact is
            # os.path.isfile's (a pathlib predicate raises where os.path
            # answers False, ORCH-75, ORCH-102)
            return _blocked_result(
                root, tip, dry_run, mount_uncommitted, worktree_uncommitted,
                state_md_deleted=not os.path.isfile(root / ".factory" / "STATE.md"),
                state_md_edited=state_md_edited,
                all_deleted=all_deleted,
                reader=reader,
            )
    return None


def _check_legacy_mount(root: Path, tip: str) -> None:
    """The old state's mount holds a pre-1.0 tree. Judged by the state tip's
    tree, never by the mount's working files (widen-importer-r6-C1-2): a
    working file the person deleted, ``rm .factory/STATE.md``, is
    uncommitted work, the blocked answer's row, not a project of another
    kind -- and the deletion must survive, so the refusal of the pre-1.0
    mount may not read the disk. That the mount is a worktree at all its
    caller has proved on the line before (_prove_before_the_lock's mount
    check), so there is no mount guard here (widen-importer-r3-C2-1: none
    can be reached)."""
    names = set(run_git(root, "ls-tree", "--name-only", tip).splitlines())
    if "factory.toml" in names or "STATE.md" not in names:
        raise ImportRefused(
            "there is no pre-1.0 state here to import; a 1.0 project runs as it is "
            "(vsdd status) or starts with vsdd init --fresh"
        )


def _require_identity(root: Path) -> None:
    name = run_git(root, "config", "user.name", check=False).strip()
    email = run_git(root, "config", "user.email", check=False).strip()
    if not name or not email:
        raise ImportRefused(
            "git has no committer identity; set it (git config user.name, "
            "git config user.email) and run again"
        )


# ------------------------------------------------------------- the states --


def _run_locked(root: Path, *, dry_run: bool, auto_allow: str, now: str,
                reader=None) -> dict:
    tip = run_git(
        root, "rev-parse", "--verify", "--quiet", f"refs/heads/{STATE_BRANCH}", check=False
    ).strip()
    if not tip:
        # the same refusal _prove_before_the_lock raised, on the same facts
        # (widen-importer-r4-C2-1): the mount's own refusal when a remote
        # holds the branch, the no-branch refusal otherwise
        raise ImportRefused(_no_state_branch_refusal(root))
    import_commit = _import_commit_of(root, tip)
    tag_sha = _tag_sha(root)
    state = _state_of(root, tip, tag_sha, import_commit)
    started = state
    if state == "moved-on":
        _discard_work_dir(root)
        return _already(root, tip, dry_run)
    if state == "at-import" and not (root / _W).exists():
        # the import is complete and this run did not witness a kill; a run
        # whose state is still `switched` owes the mount its reset (5.2,
        # WR-importer-4: `already` only at at-import and moved-on)
        return _already(root, tip, dry_run)
    # The blocked check and the 1.0 refusal have no copies under the lock
    # (WR-importer-C1-3): the lock itself has created .factory/local/
    # flush.lock, so a blocked answer raised here would leave the very file
    # M1's add -A remedy commits into the archived branch. The proof before
    # the lock is the one the command has; the guards of _mount_index_at,
    # _staged_paths and _reset_mount below refuse a mount that a kill took
    # away after the proof.
    # The plan over the old tree is made before anything moves (D2): a
    # configuration that does not load refuses here, before the tag
    # (WR-importer-15), and so does a failure to measure (5.1: the
    # detection's own refusal, caught inside _prepare -- an internal error
    # of the planner itself is no refusal and keeps its crash, plan 3.1,
    # WR-importer-C2-2).
    prepared = _prepare(root, tag_sha or tip, auto_allow, now, dry_run=dry_run)
    if dry_run:
        return _planned(root, tip, prepared, reader)
    if state == "legacy":
        # 5.2, legacy -> tagged: the update carries an empty old value, so a
        # tag that appeared meanwhile fails this run (5.3 a).
        run_git(root, "update-ref", f"refs/tags/{TAG}", tip, "")
        state = "tagged"
        tag_sha = tip
    if state == "tagged":
        _build(root, prepared, tip, now)
        state = "switched"
    if state == "switched":
        _reset_mount(root, tag_sha)
        state = "at-import"
    if state == "at-import":
        return _finish(root, prepared, started, reader)
    raise ImportRefused(f"the old state is in a state the import cannot start from ({state})")


def _tag_sha(root: Path) -> str:
    return run_git(
        root, "rev-parse", "--verify", "--quiet", f"refs/tags/{TAG}", check=False
    ).strip()


def _import_commit_of(root: Path, tip: str) -> str:
    """The tip itself when its subject is the import's, else the newest
    ancestor that is one, else ""."""
    subject = run_git(root, "log", "-1", "--format=%s", tip, check=False).strip()
    if subject == IMPORT_SUBJECT:
        return tip
    found = run_git(
        root, "log", "-1", "--format=%H", "--fixed-strings",
        f"--grep={IMPORT_SUBJECT}", tip, check=False,
    ).strip()
    return found


def _state_of(root: Path, tip: str, tag_sha: str, import_commit: str) -> str:
    if import_commit and import_commit == tip:
        parent = run_git(root, "rev-parse", f"{tip}^", check=False).strip()
        if parent != tag_sha or not tag_sha:
            raise ImportRefused(
                "the import commit's parent is not the archive tag; the history was "
                f"changed under it: check git log --graph, restore the tag {TAG}, "
                "and run again"
            )
        # The mount's HEAD is the state branch, so the switch itself moved
        # it to the import commit; what separates `switched` from
        # `at-import` is the mount's index alone (WR-importer-C1-1): an
        # index at the tag's tree is switched, one at the import's tree is
        # at-import, whatever the working files hold -- ordinary uncommitted
        # work between flushes is never a half-finished import.
        at_tag = _mount_index_at(root, tag_sha)
        at_tip = _mount_index_at(root, tip)
        if at_tag:
            return "switched"
        if at_tip:
            return "at-import"
        # the mount's index is neither the import's tree nor the archived
        # one: no state row reads from here (WR-importer-4). The remedy
        # names the staged paths and moves nothing (WR-importer-C1-1).
        staged = _staged_paths(root / ".factory")
        raise ImportRefused(
            f"the mount .factory's staged state is neither the import's tree nor the "
            f"archived state ({', '.join(staged[:5])}): see what is staged "
            "in your own terminal (git -C .factory status) and settle the "
            "named paths yourself, then run again"
        )
    if import_commit:
        return "moved-on"
    if tag_sha and tag_sha != tip:
        raise ImportRefused(
            f"the tag {TAG} names {tag_sha[:12]}, not the old state's tip: delete or "
            f"rename it (git tag -d {TAG}) and run again"  # M4
        )
    if tag_sha:
        return "tagged"
    return "legacy"


def _mount_index_at(root: Path, sha: str) -> bool:
    """True when the mount's index alone holds the given tree: the state
    discrimination never reads the working files, so an unflushed edit
    after an import keeps the mount's answer `at-import` and a staged edit
    is what refuses (WR-importer-C1-1). Untracked files are no tree
    difference either. A mount that is no longer the state's -- a kill took
    it away, or it was never the state's -- is no tree at all: it refuses
    (WR-importer-C1-3), for running git here would read the parent or a
    foreign branch."""
    mount = root / ".factory"
    if not _state_mount(root):
        _refuse_unmounted(root)
    try:
        run_git(mount, "diff", "--cached", "--quiet", sha, "--")
    except GitError:
        return False
    return True


def _staged_paths(mount: Path) -> list[str]:
    """The paths the mount's index differs by, for the refusal's remedy."""
    if not _state_mount(mount.parent):
        _refuse_unmounted(mount.parent)  # never git in a plain .factory (WR-importer-C1-3)
    try:
        raw = run_git(mount, "diff", "--cached", "--name-only", "-z")
    except GitError:
        return []
    return [path for path in raw.split("\0") if path]


# ------------------------------------------------------------- blocked (C4) --


def _uncommitted_of(root: Path) -> tuple[list[str], bool, bool, list[dict]]:
    """The uncommitted paths of the old state and of the story worktrees
    (plan 5.2's blocked row); both empty when the import may start. The
    mount's answer carries beside the paths whether every uncommitted
    record of the mount is a deletion or a rename of a tracked file -- the
    shape the blocked answer's whole-mount restore reads
    (widen-importer-r6-C2-2) -- and whether STATE.md's own record is a
    staged edit whose worktree half is gone (``MD``): the one gone file
    whose uncommitted content lives in the index alone, so the remedy that
    restores it reads the index, not HEAD. The worktree entries carry each
    worktree's path relative to the root, so the message names it as the
    person sees it (WR-importer-10)."""
    uncommitted: list[str] = []
    all_deleted = False
    state_md_edited = False
    if _state_mount(root):
        uncommitted, all_deleted, state_md_edited = _mount_uncommitted(root / ".factory")
    worktrees: list[dict] = []
    for entry in _story_worktrees(root):
        path = Path(entry["worktree"])
        if not path.exists():
            continue  # prunable: nothing to commit there (WR-importer-5)
        dirt = _dirty_paths(path)
        if dirt:
            worktrees.append({"path": str(path.relative_to(root)), "files": dirt})
    return uncommitted, all_deleted, state_md_edited, worktrees


def _mount_uncommitted(mount: Path) -> tuple[list[str], bool, bool]:
    """One walk of the mount's porcelain records (widen-importer-r6-C2-2):
    the uncommitted paths beside the fact that every one of them loses
    nothing to the whole-mount restore -- a deletion whose index half is
    HEAD's (``' D'`` or ``'D '``), or a rename whose worktree half is clean
    and whose index blob is the old file's own. Every other record --
    ``RM``, ``MD``, ``AD``, a rename with edits, untracked files -- reads
    the fact false: the restore would discard a person's edit. The mount's
    own ``local/`` untracked files ride as always ignored."""
    raw = run_git(mount, "status", "--porcelain=v1", "-z", "-uall")
    records = raw.split("\0")
    out: list[str] = []
    all_deleted = True
    state_md_edited = False
    index = 0
    while index < len(records) and records[index]:
        record = records[index]
        status, path = record[:2], record[3:]
        paired = status[0] == "R"
        if path.startswith("local/") and status == "??":
            index += 1
            continue
        out.append(path)
        if status == " D" or status == "D ":
            pass  # a deletion of a tracked, unedited file: nothing is lost
        elif paired and status == "R " and _rename_lossless(
            mount, records[index + 1], path
        ):
            pass  # a rename that moved the bytes: nothing is lost
        else:
            all_deleted = False
        if path == "STATE.md" and status == "MD":
            state_md_edited = True
        index += 2 if paired else 1
    return out, all_deleted and bool(out), state_md_edited


def _rename_lossless(mount: Path, old: str, new: str) -> bool:
    """True when a staged, worktree-clean rename carries no edit: the blob
    under the new name in the index is the old name's blob at HEAD
    (widen-importer-r6-C2-2). A rename the hashes cannot be read for reads
    as an edit: the by-name remedy is printed, never the whole mount."""
    try:
        left = run_git(mount, "rev-parse", f"HEAD:{old}", check=False).strip()
        right = run_git(mount, "rev-parse", f":{new}", check=False).strip()
    except GitError:
        return False
    return bool(left) and left == right


def _dirty_paths(mount: Path, *, ignore_local_untracked: bool = False) -> list[str]:
    raw = run_git(mount, "status", "--porcelain=v1", "-z", "-uall")
    out: list[str] = []
    records = raw.split("\0")
    index = 0
    while index < len(records) and records[index]:
        record = records[index]
        status, path = record[:2], record[3:]
        paired = status[0] == "R"
        if ignore_local_untracked and path.startswith("local/") and status == "??":
            index += 1
            continue
        out.append(path)
        index += 2 if paired else 1
    return out


def _blocked_result(root: Path, tip: str, dry_run: bool, mount_uncommitted: list[str],
                    worktree_uncommitted: list[dict],
                    *, state_md_deleted: bool = False, state_md_edited: bool = False,
                    all_deleted: bool = False, reader=None) -> dict:
    uncommitted = [
        *mount_uncommitted,
        *(f"{entry['path']}/{one}" for entry in worktree_uncommitted
          for one in entry["files"]),
    ]
    parts = []
    if mount_uncommitted:  # M1, as 3.5 words it (WR-importer-10)
        if all_deleted and state_md_deleted:
            # widen-importer-r6-C2-2, the ruling of the close-out: every
            # uncommitted record is a deletion or a rename of a tracked file
            # and STATE.md is among the gone -- M1's commit remedy would
            # take the file the pre-1.0 judgement reads out of the tip's
            # tree, so the remedy restores the whole mount, which loses
            # nothing a person wrote. The sentence says what is so: the
            # records are deleted or moved files, STATE.md among them
            # (co-importer-r2-C2-2)
            others = len(mount_uncommitted) - 1
            lead = "STATE.md" if others == 0 else (
                f"STATE.md and {others} other file(s)"
            )
            parts.append(
                f"{lead} {'is' if others == 0 else 'are'} deleted or moved in .factory: "
                "restore them (git -C .factory restore --staged --worktree .) and "
                "run again; the restore runs in your own terminal"
            )
        else:
            if state_md_deleted:
                # widen-importer-r6-C2-2: the deleted STATE.md is the one path
                # the commit remedy would lead away from -- restored, the import
                # reads its tree again; the rest of the dirt stays M1's. A
                # staged edit of the gone file (co-importer-r2-C2-2) lives in
                # the index alone, so its remedy reads the index: restored
                # from HEAD it would be discarded, and the remedy must never
                # lose what a person wrote
                source = ("git -C .factory restore --worktree STATE.md"
                          if state_md_edited else
                          "git -C .factory restore --staged --worktree STATE.md")
                parts.append(
                    "the old state's STATE.md is deleted in .factory, and the import "
                    "reads it: restore it in your own terminal "
                    f"({source}) and run again"
                )
            if reader is None:
                parts.append(
                    f"the old state has {len(mount_uncommitted)} uncommitted file(s): "
                    f"{', '.join(mount_uncommitted[:10])}; commit them in .factory "
                    "and run again"
                )
            else:
                # fix-import-titles-C1-1: for a keyed caller the count and
                # where the names show, never the paths -- an old file's name
                # carries words of a walled class
                parts.append(
                    f"the old state has {len(mount_uncommitted)} uncommitted file(s) "
                    "(the status runs in your own terminal: "
                    "git -C .factory status names them); "
                    "commit them in .factory and run again"
                )
    for entry in worktree_uncommitted:  # M2
        parts.append(
            f"the story worktree {entry['path']} has uncommitted work; "
            "commit it there and run again"
        )
    object_, _lists = report_module.build(
        state="blocked",
        root=str(root),
        tip=tip,
        commit="",
        dry_run=dry_run,
        uncommitted=sorted(dict.fromkeys(uncommitted)),
        next_hint=(
            "; ".join(parts)
            or "the old state has uncommitted work: commit it in .factory (or in the "
               "named worktree) and run vsdd import again"
        ),
    )
    return _withheld_object(root, object_, reader, dry_run=dry_run)


# ---------------------------------------------- the caller's withheld names --


def _path_classes(root: Path, rel: str) -> tuple[str, ...]:
    """The classes the shipped policy tables name for one file's place: an
    old file's place is the mount at ``.factory``, a converted entry's its
    new path -- the place the entry's name travels to
    (fix-import-titles-C1-1). A fault of the reading raises
    :class:`~vsdd.hooks.policy.PolicyInvalid` and the entry is withheld: a
    missing table relaxes nothing (hooks/policy.py)."""
    from ...hooks import paths as hooks_paths
    from ...project import Project

    project = Project(root=root, state_dir=root / ".factory", worktree=None)
    return hooks_paths.classes_of(root / rel, project)


def _denied_of(reader, classes: tuple[str, ...]) -> list[str]:
    """The classes of ``classes`` the caller's row denies, judged the
    table's own way (the containment and read_allow included), or empty
    when the row denies none of them."""
    if reader is None or not classes:
        return []
    deny, allow = reader
    from ...hooks import reads
    from ...hooks.policy import tables

    return list(reads.denied(list(classes), list(deny), list(allow), tables().classes))


def _withheld_object(root: Path, object_: dict, reader, *, dry_run: bool = False) -> dict:
    """The printed object of a call that is not a person's own
    (fix-import-titles-C1-1, co-importer-r2-C1-1, ORCH-195): one walk
    under one rule over every printed list, each entry judged by
    :func:`_withheld_entry` -- so a list or key added later is covered by
    construction. ``next`` says once how many path names were withheld --
    old names and NEW names together, for the walk withholds both -- and
    where they show: for a dry run the state branch's tip, whose tree
    holds the old names alone -- a NEW name shows before the import in
    the person's terminal alone -- and after it the archive tag's tree.
    The keyed sentence names the caller's row; the fail-closed sentence
    names the call that is not a person's terminal (ORCH-195). A person's
    run prints every name."""
    if reader is None:
        return object_
    fail_closed = reader is _WITHHOLD_ALL
    withheld = 0
    out = dict(object_)
    for name, entries in out.items():
        if not isinstance(entries, list) or not entries:
            continue
        revised = []
        for entry in entries:
            entry, count = _withheld_entry(root, reader, fail_closed, entry)
            withheld += count
            revised.append(entry)
        out[name] = revised
    if withheld:
        place = (
            f"the state branch's tip, read in your own terminal "
            f"(git -C .factory ls-tree -r --name-only {object_.get('tip', '')})"
            if dry_run else
            f"the archive tag {TAG}'s tree: a NEW name's digest hashes "
            "'.factory/' before the path; list it in your own terminal: "
            "git -C .factory ls-tree -r --name-only HEAD"
        )
        # a NEW path's name stands in no tree before the import: the tip's
        # tree holds the old layout alone, so the person's terminal is the
        # one place a NEW name shows before the import (ORCH-195)
        fresh = (
            "; before the import a NEW name shows in the person's terminal "
            "(vsdd import --dry-run) alone" if dry_run else ""
        )
        if fail_closed:
            sentence = (
                f"{withheld} path name(s) are withheld from this object: the "
                "call is not a person's own terminal (vsdd import --dry-run); "
                f"the person's terminal or {place} shows them{fresh}"
            )
        else:
            sentence = (
                f"{withheld} path name(s) are withheld from this object for the "
                f"caller's row; the person's terminal or {place} shows them{fresh}"
            )
        out["next"] = f"{out['next']} {sentence}" if out.get("next") else sentence
    return out


def _withheld_entry(root: Path, reader, fail_closed: bool, entry):
    """One printed entry's withheld form and a count of the withholding,
    under the one rule of the close-out (co-importer-r2-C1-1, ORCH-195):
    the entry unchanged and 0 when the caller may be shown the old name.
    A converted entry -- a dict carrying ``from`` -- is judged by its
    ``to`` path, the place the old name travels to: withheld when the
    caller's row denies a class of that place, the old and the new name
    going together -- a kind that names by the basename keeps the old
    name in the new path. A string entry, and a dict carrying ``path``,
    is an old file of the mount or a NEW path: a story worktree's
    prefixed path is no old file of the mount; a NEW path
    (``.factory/...``) is judged by the classes its place reads as; an
    old-layout path's class the old layout alone knows, so the name is
    withheld whenever the caller is not a person, with the classes of its
    old place beside the digest for what they are worth. The fail-closed
    reader (fix-import-titles-C1-1; ORCH-195: a call that carries no key
    and is no person's terminal) withholds every old name and claims no
    classes. Entries that carry no path -- ``renamed`` the old and new
    story ids, ``requests`` the minted rows -- stand as they are."""
    from ...hooks.policy import PolicyInvalid

    if isinstance(entry, str):
        if entry.startswith(".worktrees/"):
            return entry, 0  # a story worktree's prefixed path is no old file
        try:
            classes = () if fail_closed else _path_classes(root, f".factory/{entry}")
        except PolicyInvalid:
            classes = ()  # the name is withheld whatever it reads as
        return (
            {
                "path_digest": report_module.path_digest(entry),
                "path_classes": list(classes),
            },
            1,
        )
    if not isinstance(entry, dict):
        return entry, 0
    if "from" in entry:
        if not fail_closed:
            try:
                denied = _denied_of(reader, _path_classes(root, entry.get("to", "")))
            except PolicyInvalid:
                denied = ["unreadable"]  # a fault of the reading withholds the pair
            if not denied:
                return entry, 0
        else:
            denied = []
        return (
            {key: value for key, value in entry.items()
             if key not in ("from", "to")}
            | {
                "from_digest": report_module.path_digest(entry["from"]),
                "to_digest": report_module.path_digest(entry.get("to", "")),
                "withheld_classes": denied,
            },
            1,
        )
    rel = entry.get("path")
    if not isinstance(rel, str) or ".worktrees/" in f"/{rel}":
        return entry, 0
    if rel.startswith(".factory/"):
        # a NEW path: judged by the classes its own place reads as
        if not fail_closed:
            try:
                denied = _denied_of(reader, _path_classes(root, rel))
            except PolicyInvalid:
                denied = ["unreadable"]  # a fault of the reading withholds the name
            if not denied:
                return entry, 0
            classes = tuple(denied)
        else:
            classes = ()
        return (
            {key: value for key, value in entry.items() if key != "path"}
            | {
                "path_digest": report_module.path_digest(rel),
                "path_classes": list(classes),
            },
            1,
        )
    try:
        classes = () if fail_closed else _path_classes(root, f".factory/{rel}")
    except PolicyInvalid:
        classes = ()  # the name is withheld whatever it reads as
    return (
        {key: value for key, value in entry.items() if key != "path"}
        | {
            "path_digest": report_module.path_digest(rel),
            "path_classes": list(classes),
        },
        1,
    )


# --------------------------------------------------------- moved-on (already) --


def _already(root: Path, tip: str, dry_run: bool) -> dict:
    """``already``: the stored report's lists, or empty (plan 3.1); every
    surviving story worktree is listed ``kept``. The report file's lists sit
    at its top level, uncapped (WR-importer-6)."""
    stored = _stored_report(root)
    lists = stored if isinstance(stored, dict) else {}
    kept = []
    for entry in _story_worktrees(root):
        prunable = "prunable" in entry or not Path(entry["worktree"]).exists()
        kept.append(
            {
                "path": entry["worktree"],
                "branch": _branch_of(entry),
                "action": "kept",
                "reason": _PRUNABLE if prunable else
                          "the import is done here; remove an idle worktree yourself -- "
                          "git worktree remove " + entry["worktree"],
            }
        )
    object_, _lists = report_module.build(
        state="already",
        root=str(root),
        tip=tip,
        commit=_import_commit_of(root, tip),
        dry_run=dry_run,
        plan=_PlanView(lists),
        request_rows=lists.get("requests", []),
        worktrees=kept,
        next_hint="the state is on the 1.0 layout; run vsdd status",
    )
    return object_


class _PlanView:
    """A read-only stand-in giving the stored report's lists to the builder."""

    def __init__(self, lists: dict):
        self.converted = lists.get("converted", [])
        self.left_out = lists.get("left_out", [])
        self.nonconforming = lists.get("nonconforming", [])
        self.waived = lists.get("waived", [])
        self.renamed = lists.get("renamed", [])
        self.defaults = lists.get("defaults", [])
        self.not_imported = lists.get("not_imported", [])
        self.requests = lists.get("requests", [])


def _branch_of(entry: dict) -> str:
    return entry.get("branch", "").replace("refs/heads/", "")


def _worktree_records(root: Path) -> list[dict]:
    """``git worktree list --porcelain -z`` read as it is written (5.4,
    WR-importer-5): records end at NUL NUL, their fields at one NUL; a
    record without a ``worktree`` field is of another form and stops the
    run (plan 5.4). A ``locked`` or ``prunable`` field may be bare."""
    raw = run_git(root, "worktree", "list", "--porcelain", "-z")
    out = []
    for record in raw.split("\0\0"):
        fields = [field for field in record.split("\0") if field]
        if not fields:
            continue
        entry: dict = {}
        for field in fields:
            key, _, value = field.partition(" ")
            entry[key] = value
        if "worktree" not in entry:
            raise ImportRefused(
                f"git worktree list printed a record of another form: {record!r}"
            )
        out.append(entry)
    return out


def _story_worktrees(root: Path) -> list[dict]:
    """The worktree records directly under ``<root>/.worktrees`` (plan 5.3
    d, WR-importer-5: not at any depth)."""
    return [
        entry
        for entry in _worktree_records(root)
        if Path(entry["worktree"]).parent == root / ".worktrees"
    ]


def _stored_report(root: Path) -> dict:
    try:
        return json.loads((root / ".factory" / REPORT_REL).read_text(encoding="utf-8"))
    except (OSError, ValueError):  # a report whose bytes do not decode does not parse (ORCH-818)
        return {}


# ---------------------------------------------------------------- preparation --


def _prepare(root: Path, treeish: str, auto_allow: str, now: str, *, dry_run: bool) -> _Prepared:
    """The plan over the old tree: the mount's working files before the tag
    exists, the tag's tree after (D2: both read the same committed bytes).
    The dry run renders the configuration without trial runs; the import
    detects as ``init`` does (plan 3.4), trials included. The refusal
    catches the measuring alone: a crash of the planner itself is an
    internal error, never a refusal (plan 3.1, WR-importer-C2-2)."""
    files, outside = _old_files(root, treeish)
    try:
        if dry_run:
            config_text, detected, undetected = detection.render_config(root, auto_allow or None)
        else:
            outcome = detection.detect_and_render(root, auto_allow or None)
            config_text, detected, undetected = outcome.text, outcome.detected, outcome.undetected
    except (ConfigError, GitError):
        raise
    except Exception as exc:  # noqa: BLE001 - 5.1's late refusals: measuring alone
        raise ImportRefused(f"the import could not plan the conversion: {exc}") from None
    head = _integration_head(root, config_text)
    release_tag = _release_tag(root)
    plan = plan_module.build_plan(
        files, now=now, head=head, release_tag=release_tag, config_text=config_text
    )
    return _Prepared(
        plan=plan,
        config_text=config_text,
        detected=detected,
        undetected=undetected,
        head=head,
        release_tag=release_tag,
        outside=outside,
    )


def _old_files(root: Path, treeish: str) -> tuple[dict[str, bytes], list[str]]:
    """The tree's blobs as raw bytes (WR-importer-1: ``git_bytes``, no text
    decoding, no trailing-newline trim, so a PNG or a CRLF design-system
    file rides as it stands), with the entries that are no regular files --
    submodules and tracked symlinks -- named for ``not_imported`` (5.1)."""
    raw = run_git(root, "ls-tree", "-r", "-z", "--full-tree", treeish)
    files: dict[str, bytes] = {}
    outside: list[str] = []
    for record in raw.split("\0"):
        if not record:
            continue
        meta, _, path = record.partition("\t")
        mode, kind, sha = meta.split()
        if kind != "blob" or mode == "120000":
            outside.append(path)
            continue
        files[path] = git_bytes(root, "cat-file", "blob", sha)
    return files, outside


def _integration_head(root: Path, config_text: str) -> str:
    """The integration branch's commit, the branch read from the rendered
    configuration's ``[branches]`` cell as flush reads it (WR-importer-13),
    the trunk's HEAD when there is none."""
    config = load_config(config_text)
    data = getattr(config, "data", config) or {}
    branches = (data.get("branches") or {}) if isinstance(data, dict) else {}
    branch = branches.get("integration", "develop")
    head = run_git(
        root, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}", check=False
    ).strip()
    return head or run_git(root, "rev-parse", "HEAD")


def _release_tag(root: Path) -> str:
    described = run_git(
        root, "describe", "--tags", "--abbrev=0", "--match", "v[0-9]*", "main", check=False
    ).strip()
    return described if re.match(r"^v\d", described) else ""


# ------------------------------------------------------------------ the build --


def _build(root: Path, prepared: _Prepared, tip: str, now: str) -> None:
    """The ``tagged`` step (5.2): the new tree beside the old one in ``W``,
    the records through their stores, one commit, one ref update."""
    plan = prepared.plan
    work = _prepare_work_dir(root)
    base = work / ".factory"
    base.mkdir(parents=True, exist_ok=True)
    for rel, content in plan.writes.items():
        target = base / rel[len(".factory/") :]
        target.parent.mkdir(parents=True, exist_ok=True)
        write_via_tmp(target, content)
    write_via_tmp(base / "factory.toml", _factory_toml(prepared).encode("utf-8"))
    write_via_tmp(base / ".gitignore", b"local/\n")
    write_via_tmp(base / "notes.json", b'{"notes": []}')
    _write_records(work, prepared, now=now)
    commit = _commit_work_dir(root, work, tip, prepared.head)
    run_git(root, "update-ref", f"refs/heads/{STATE_BRANCH}", commit, tip)  # 5.3 a


def _prepare_work_dir(root: Path) -> Path:
    work = root / _W
    if work.exists():
        _proof_ours(work)
        shutil.rmtree(work)
    work.mkdir(parents=True)
    write_via_tmp(
        work / "owner.json",
        json.dumps({"owner": _OWNER, "pid": os.getpid()}, sort_keys=True).encode("utf-8"),
    )
    return work


def _proof_ours(work: Path) -> None:
    """Proof for 5.3 c: ``W`` is a real directory, no link, holding the
    import's ``owner.json``; anything else is not this import's to remove."""
    if not (work.is_dir() and not work.is_symlink()):
        raise ImportRefused(f"{work} {_M6}")  # M6
    try:
        payload = json.loads((work / "owner.json").read_text(encoding="utf-8"))
        if payload.get("owner") == _OWNER:
            return
    except (OSError, json.JSONDecodeError):
        pass
    raise ImportRefused(f"{work} {_M6}")  # M6


def _discard_work_dir(root: Path) -> None:
    work = root / _W
    if not work.exists():
        return
    _proof_ours(work)
    shutil.rmtree(work)


def _factory_toml(prepared: _Prepared) -> str:
    """Plan 3.4 and D8: the rendered configuration plus ``[caps] waived``,
    the waived paths under the state directory. Each path is escaped for
    TOML and spelled as the glob literal it is: brackets and backslashes
    read as plain characters and never widen the pattern, while a ``*`` or
    ``?`` in a path rides as written and waives the wider set its glob
    spells -- the row is a glob row, and both readers of ``caps.waived``
    compile each entry as a glob; that is a limit of 1.0 until they match
    a waived entry as the path it is, through ``globs.literal_glob``,
    which is built and has no caller yet (WR-importer-15, WR-importer-C1-4,
    WR-importer-C2-4, WR-importer-F2-1)."""
    text = prepared.config_text
    if prepared.plan.waived:
        literals = ", ".join(
            f'"{_toml_escape(_glob_literal(entry["path"]))}"'
            for entry in prepared.plan.waived
        )
        text += f"\n[caps]\nwaived = [{literals}]\n"
    return text


def _toml_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', '\\"')


def _glob_literal(text: str) -> str:
    """The waived path as the glob literal it is (plan D8): the matcher is
    ``globs.glob_regex``, which reads ``[``, ``]`` and ``\\`` as plain
    characters, so they are written as they stand (WR-importer-C1-4); a
    ``*`` or ``?`` has no spelling in that matcher that matches its own
    path, so it rides as-is and waives the wider set its glob spells --
    both readers of ``caps.waived`` compile each entry as a glob, a limit
    of 1.0 until they match a waived entry as the path it is, through
    ``globs.literal_glob``, which is built and has no caller yet
    (WR-importer-F2-1); the spelling here is the raw path, whose reading
    agrees with the helper's for every path the grammar spells exactly."""
    return text


def _guarded(record: str, call, *args, **kwargs):
    """The store call names its record on refusal (plan 3.1,
    WR-importer-15: a refusal names its record, not only its code)."""
    try:
        return call(*args, **kwargs)
    except StoreRefused as exc:
        raise StoreRefused(exc.code, f"the {record}: {exc}") from None


def _write_records(work: Path, prepared: _Prepared, *, now: str) -> None:
    """Plan 3.4: the baseline, the import closure, the done stories'
    deliveries, the approved ``spec`` decision and the queued requests --
    each through its store."""
    plan = prepared.plan
    _guarded(
        "baseline record",
        BL.create,
        work, "import", head=prepared.head, release_tag=prepared.release_tag,
        contracts=plan.contracts,
    )

    def close_import(record, _now=now):
        record["state"] = "closed"
        record["closed"] = _now
        record["proven"] = list(plan.proven)

    _guarded("import closure", closure_update, work, STANDING, "import", "", close_import)
    for ident in plan.done:

        def close_story(record, _now=now, _sha=prepared.head):
            record["state"] = "closed"
            record["closed"] = _now
            record["admitted_by"] = "import"
            record["delivery"] = {"state": "merged", "merged_sha": _sha, "at": _now}

        _guarded(f"delivery closure of {ident}", closure_update,
                 work, STANDING, "story", ident, close_story)
    _guarded(
        "spec decision",
        decision_open,
        work,
        cycle=STANDING,
        kind="spec",
        packet="# spec\n\n" + _summary_counts(plan),
        digest=spec_digest(work)[0],
        accepted=plan.accepted,
        now=now,
    )
    _guarded(
        "spec decision",
        settle_decision, work, "spec@_standing", "approve", {}, "", "",
        settled_by="import", now=now,
    )
    for request in plan.requests:
        _guarded(
            f"change request for {request['epic']}",
            request_new, work, title=request["title"], body=request["body"], now=now,
        )


def _summary_counts(plan) -> str:
    """The packet's one-line summary: the counts of what was imported."""
    tally: dict[str, int] = {}
    for entry in plan.converted:
        tally[entry["kind"]] = tally.get(entry["kind"], 0) + 1
    parts = ", ".join(f"{count} {name}" for name, count in sorted(tally.items())) or "no files"
    return f"The import of the pre-1.0 state: {parts}."


def _commit_work_dir(root: Path, work: Path, parent: str, head: str) -> str:
    """Plan D3: the commit of ``W/.factory``, its parent the old tip. The
    tree is built from the files on disk one blob at a time -- ``git
    hash-object -w --no-filters`` and ``update-index --cacheinfo``, never
    ``git add`` (WR-importer-15 part 4): an ignore or attributes file of the
    receiving repository or of the old state must never swallow a planned
    file or rewrite its bytes. Less ``local/``, which the tree's own
    ``.gitignore`` names. The message is flush's own form, held by A2's tie
    (WR-importer-13), the Code-Head trailer the integration head as flush
    writes it, twelve hex."""
    base = work / ".factory"
    with tempfile.TemporaryDirectory(prefix="vsdd-import-") as scratch:
        env = {
            "GIT_DIR": str(root / ".git"),
            "GIT_INDEX_FILE": str(Path(scratch) / "index"),
        }
        for rel in sorted(_tree_files(base)):
            blob = run_git(root, "hash-object", "-w", "--no-filters", str(base / rel),
                           env={**env})
            run_git(root, "update-index", "--add", "--cacheinfo",
                    f"100644,{blob},{rel}", env={**env})
        tree = run_git(root, "write-tree", env={**env})
        short = run_git(root, "rev-parse", "--short=12", head, check=False).strip()
        message = _flush_message(_IMPORT_REASON, "-", short or "-")
        return run_git(
            root, "commit-tree", tree, "-p", parent, "--no-gpg-sign", "-m", message,
            env={**env},
        )


def _tree_files(base: Path) -> list[str]:
    """Every file under ``base`` as a tree path, ``local/`` -- named by the
    tree's own ``.gitignore`` -- left out."""
    out = []
    for path in sorted(base.rglob("*")):
        if not path.is_file() or path.is_symlink():
            continue
        rel = path.relative_to(base).as_posix()
        if rel.startswith("local/"):
            continue
        out.append(rel)
    return out


def _flush_message(reason: str, trailer_run: str, integration_head: str) -> str:
    """The commit message in flush's form (plan D3): a local form held by
    A2's byte-for-byte tie with ``commits``' own (WR-importer-13: the plan
    keeps flush's message form private and tied)."""
    lines = [f"factory: {reason}", "", f"Run: {trailer_run or '-'}"]
    lines.append(f"Code-Head: {integration_head or '-'}")
    return "\n".join(lines)


# -------------------------------------------------------- switched, at-import --


def _reset_mount(root: Path, tag_sha: str) -> None:
    """5.3 b, proof first: the mount is still the tag's tree, then the
    reset. An untracked ``local/`` survives (fact 2). A mount that is no
    longer the state's refuses: the proofs would run git in the parent
    repository or in a foreign branch's worktree (WR-importer-C1-3)."""
    mount = root / ".factory"
    if not _state_mount(root):
        _refuse_unmounted(root)
    run_git(mount, "diff", "--quiet", tag_sha, "--")
    run_git(mount, "diff", "--cached", "--quiet", tag_sha, "--")
    stray = [path for path in _untracked(mount) if not path.startswith("local/")]
    if stray:
        raise ImportRefused(
            f"the old state has untracked files outside local/ ({stray[0]}); move them "
            "and run again"
        )
    run_git(mount, "reset", "-q", "--hard", "HEAD")


def _untracked(mount: Path) -> list[str]:
    raw = run_git(mount, "status", "--porcelain=v1", "-z", "-uall")
    return [record[3:] for record in raw.split("\0") if record and record[:2] == "??"]


def _dangling_references(root: Path, prepared: _Prepared,
                         not_imported) -> list[dict]:
    """For every converted record that names an identifier the import
    neither converted nor found in the project (ORCH-455 part b): one row
    ``{record, identifier, file}`` — ``record`` the converted record's new
    path, ``identifier`` the name that dangles, and ``file`` the
    passed-over path of ``not_imported`` whose own name carries the
    identifier, ``""`` when none does. The references are the write-time
    reader's own (:func:`state.artifacts.check_paths`), run over the
    converted records on the written state; any fault of the check leaves
    the list empty, for the import ends as it does without it and refuses
    nothing more."""
    from ...config import load as load_project
    from ..artifacts import check_paths

    rels = sorted({entry["to"] for entry in prepared.plan.converted if entry.get("to")})
    if not rels:
        return []
    try:
        config = load_project(root / ".factory" / "factory.toml")
        problems = check_paths(root, rels, config=config, references=True)
    except Exception:  # noqa: BLE001 - a report line of courtesy, never a refusal
        return []
    out: list[dict] = []
    for problem in problems:
        if problem.code != "dangling_reference":
            continue
        hit = _DANGLING_IDENT.search(problem.message)
        if hit is None:
            continue
        identifier = hit.group(1)
        carried = next(
            (path for path in not_imported
             if identifier in Path(path).name),
            "",
        )
        out.append({"record": problem.rel, "identifier": identifier, "file": carried})
    return out


_DANGLING_IDENT = re.compile(r"^ *[a-z_]+: (.+?) (?:does not exist|is defined by no)")


def _finish(root: Path, prepared: _Prepared, started: str, reader=None) -> dict:
    """The ``at-import`` step: the excludes stand, the clean story worktrees
    go (D10), the report is written, and ``W`` goes last (WR-importer-4: a
    kill before it leaves ``W`` in place, so the resumed run redoes the
    finish instead of answering ``already`` with no report). A run that
    began past ``legacy`` answers ``finished`` (plan 3.1)."""
    ensure_excludes(root)
    commit = run_git(root, "rev-parse", f"refs/heads/{STATE_BRANCH}").strip()
    not_imported = sorted(
        (*prepared.plan.not_imported, *prepared.outside, *_outside_paths(root))
    )
    dangling = _dangling_references(root, prepared, not_imported)
    next_hint = "the state is on the 1.0 layout; run vsdd status"
    if dangling:
        next_hint = (
            f"{len(dangling)} converted records name what the import neither "
            "converted nor found; `vsdd validate` reads them all; "
            + next_hint
        )
    object_, lists = report_module.build(
        state="imported" if started == "legacy" else "finished",
        root=str(root),
        tip=commit,
        commit=commit,
        dry_run=False,
        plan=prepared.plan,
        request_rows=_request_rows(root, prepared),
        worktrees=_worktree_actions(root),
        not_imported=not_imported,
        dangling=dangling,
        config={"detected": prepared.detected, "undetected": prepared.undetected},
        next_hint=next_hint,
    )
    object_ = _withheld_object(root, object_, reader, dry_run=False)
    object_ = _write_report(root, object_, lists)
    _discard_work_dir(root)
    return object_


def _outside_paths(root: Path) -> list[str]:
    """Plan 1.3: old multi-repository state (``.factory-project/``) is
    untouched and listed (WR-importer-12)."""
    return [".factory-project/"] if (root / ".factory-project").exists() else []

def _request_rows(root: Path, prepared: _Prepared) -> list[dict]:
    """{id, epic, stories} for every request the build queued: the minted
    ids read back from the committed queue, in the plan's order."""
    queued = requests_queued(root)
    rows = []
    for request, plan_request in zip(queued, prepared.plan.requests):
        rows.append(
            {
                "id": request["id"],
                "epic": plan_request["epic"],
                "stories": list(plan_request["stories"]),
            }
        )
    return rows


def _worktree_actions(root: Path) -> list[dict]:
    """Plan D10, 5.3 d: clean story worktrees are removed, never forced;
    dirty, locked or prunable ones are kept, their reason carrying the
    remedy (WR-importer-5: a prunable record is never entered)."""
    actions = []
    for entry in _story_worktrees(root):
        path = Path(entry["worktree"])
        if "prunable" in entry or not path.exists():
            actions.append(
                {
                    "path": str(path),
                    "branch": _branch_of(entry),
                    "action": "kept",
                    "reason": _PRUNABLE,
                }
            )
            continue
        if _dirty_paths(path):
            actions.append(
                {
                    "path": str(path),
                    "branch": _branch_of(entry),
                    "action": "kept",
                    "reason": "the story worktree has uncommitted work; commit it there "
                              "and remove it yourself -- git worktree remove " + str(path),
                }
            )
            continue
        try:
            run_git(root, "worktree", "remove", str(path))
            removed = not path.exists()
            detail = ""
        except GitError as exc:
            removed = False
            detail = exc.stderr.strip() or (exc.args[0] if exc.args else "git refused")
        if removed:
            actions.append(
                {"path": str(path), "branch": _branch_of(entry), "action": "removed",
                 "reason": ""}
            )
        else:
            actions.append(
                {
                    "path": str(path),
                    "branch": _branch_of(entry),
                    "action": "kept",
                    "reason": f"git refused the removal: {detail} -- "
                              "git worktree remove " + str(path),
                }
            )
    return actions


# ----------------------------------------------------------------- the dry run --


def _planned(root: Path, tip: str, prepared: _Prepared, reader=None) -> dict:
    """The dry run: state ``planned``, every action a ``would_remove``, the
    report the one file written."""
    worktrees = []
    for entry in _story_worktrees(root):
        path = Path(entry["worktree"])
        prunable = "prunable" in entry or not path.exists()
        dirty = bool(_dirty_paths(path)) if not prunable else False
        worktrees.append(
            {
                "path": entry["worktree"],
                "branch": _branch_of(entry),
                "action": "kept" if (dirty or prunable) else "would_remove",
                "reason": _PRUNABLE if prunable
                else ("the story worktree has uncommitted work" if dirty else ""),
            }
        )
    request_rows = [
        {"id": "", "epic": request["epic"], "stories": list(request["stories"])}
        for request in prepared.plan.requests
    ]
    not_imported = sorted(
        (*prepared.plan.not_imported, *prepared.outside, *_outside_paths(root))
    )
    object_, lists = report_module.build(
        state="planned",
        root=str(root),
        tip=tip,
        commit="",
        dry_run=True,
        plan=prepared.plan,
        request_rows=request_rows,
        worktrees=worktrees,
        not_imported=not_imported,
        config={"detected": prepared.detected, "undetected": prepared.undetected},
        next_hint="vsdd import (a person, in a terminal) makes the import",
    )
    withheld = _withheld_object(root, object_, reader, dry_run=True)
    return _write_report(root, withheld, lists)


def _write_report(root: Path, object_: dict, whole_lists: dict) -> dict:
    """The report file under the state directory; its failure is the one
    broad except (plan 5.1): ``report`` empty, the error in ``next``. The
    file alone holds the whole lists (WR-importer-6), every old path as
    its digest (fix-import-titles-C1-1)."""
    try:
        path = root / ".factory" / REPORT_REL
        path.parent.mkdir(parents=True, exist_ok=True)
        write_via_tmp(
            path,
            json.dumps(
                report_module.file_payload(
                    object_, report_module.stored_lists(whole_lists)
                ),
                indent=2,
            ).encode("utf-8"),
        )
        object_["report"] = str(path)
    except Exception as exc:  # noqa: BLE001 - the one broad except of 5.1
        object_["report"] = ""
        object_["next"] = f"the report file could not be written: {exc}"
    return object_
