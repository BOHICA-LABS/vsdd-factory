"""The run lock (records/lock.md, topics/run-lock.md; plan records.md
section 3, decisions D7 and D8).

``.factory/local/lock.json``, one entry per repository and branch a run can
write, guarded by ``.factory/local/lock.flock`` (the take is atomic: the file
lock is held around the read, the check and the write). ``run_begin`` joins
the run record and the lock; ``lock_seen`` decides belonging from the facts
it is given, so re-entry and the liveness rule each exist once, here.

On the hook path (``lock_seen``, ``lock_release``): git, configuration and
registry code is imported inside functions only.
"""

from __future__ import annotations

import re
import time
from datetime import datetime, timezone
from pathlib import Path

from .store import (
    StoreBusy,
    StoreRefused,
    locked,
    now as now_stamp,
    parse_time,
    read_record,
    root_of,
    write_record,
)

__all__ = ["lock_seen", "lock_release"]  # the facade lists only state-api names

LOCK_WAIT_DEFAULT = 3.0
DEFAULT_STALE_MINUTES = 20
SEEN_WRITE_INTERVAL = 60.0

#: The branch a scope may name: the leaf of ``<repository>:<branch>``. A
#: colon would forge the ``repository:branch`` form itself, so it is absent
#: from the grammar; ``..`` and a trailing ``/`` are refused besides (plan
#: records-locks 3.3).
_BRANCH_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]*$")


# ------------------------------------------------------------------ scope ---


def lock_scope(project, repository: str = "", *, branch: str = "") -> str:
    """``<repository | project.name | root name>:<branches.integration>``,
    or, with ``branch``, ``<repository | project.name | root name>:<branch>``
    — the scope of a hotfix run, whose branch is ``delivery.branch``
    (decision D6; topics/hotfix-cycle.md). ``bad_scope`` unless the branch
    matches the leaf grammar with no ``..`` and no final ``/``."""
    from ..config import load as load_config

    if branch:
        if ".." in branch or branch.endswith("/") or not _BRANCH_RE.fullmatch(branch):
            raise StoreRefused("bad_scope", f"not a branch name a scope may carry: {branch!r}")
    root = root_of(project)
    config = load_config(root / ".factory" / "factory.toml")
    data = getattr(config, "data", config)
    if not repository:
        repository = ""
        name = ""
        project_section = (data.get("project") or {}) if isinstance(data, dict) else {}
        name = project_section.get("name", "") if isinstance(project_section, dict) else ""
        if not name:
            name = root.name
        repository = name
    branches = (data.get("branches") or {}) if isinstance(data, dict) else {}
    integration = branches.get("integration", "develop") if isinstance(branches, dict) else "develop"
    return f"{repository}:{branch or integration}"


# ------------------------------------------------------------------ store ---


def _mine_entry(mine: dict, holder: dict, run: str, stamped: str) -> dict:
    """The rewritten entry of a taken-over scope: this run's, freshly seen."""
    return dict(
        holder,
        run=run,
        workflow=mine.get("workflow", ""),
        subject=mine.get("subject", ""),
        session=mine.get("session", ""),
        taken=stamped,
        seen=stamped,
    )


def lock_join(project, run: str, scopes, *, now: str | None = None) -> dict:
    """Take every scope of ``scopes`` for the run that holds one already
    (D5's hub-level run, whose ``run_begin`` took the first scope): under the
    file lock, each scope is free or its run ended (taken), this run's
    (kept), or stale (taken over, its run ended); a live holder of another
    run refuses, and nothing is written. Every scope is judged before one is
    written and before a stale holder is taken over (3.5,
    WR-hub-state-8). ``StoreRefused("not_holder")`` when ``run`` holds no
    entry at all. Returns ``{ok: True, taken, ended}`` or
    ``{ok: False, holder, stale_at}`` with nothing written."""
    from . import runs as runs_store

    if not scopes:
        return {"ok": True, "taken": [], "ended": []}
    stamped = now or now_stamp()
    with locked(project, "lock.flock", wait=LOCK_WAIT_DEFAULT):
        entries = lock_entries(project)
        mine = next((entry for entry in entries if entry.get("run", "") == run), None)
        if mine is None:
            raise StoreRefused("not_holder", f"run {run!r} holds no lock entry")
        taken, ended = [], []
        plans: list[tuple[dict | None, str]] = []
        take_overs: list[dict] = []
        for scope in scopes:
            holder = next(
                (entry for entry in entries if entry.get("scope") == scope), None)
            if holder is None:
                plans.append((None, scope))
                continue
            if holder.get("run", "") == run:
                continue  # this run's already: kept, no write, no second entry
            if lock_is_stale(project, holder, now=stamped):
                take_overs.append(holder)
                plans.append((_mine_entry(mine, holder, run, stamped), scope))
                continue
            holder_run = runs_store.run_read(project, holder.get("run", ""))
            if holder_run is not None and holder_run.get("ended", ""):
                # The holder's run is over; the entry lingers: its scope is taken.
                ended.append(holder.get("run", ""))
                plans.append((_mine_entry(mine, holder, run, stamped), scope))
                continue
            return {
                "ok": False,
                "holder": dict(holder),
                "stale_at": _stale_at(project, holder),
            }
        # every scope is judged ok: now the take-overs run, then one write
        for holder in take_overs:
            ended.append(_take_over(project, holder, stamped))
        for replacement, scope in plans:
            if replacement is not None:
                entry = next(e for e in entries if e.get("scope") == scope)
                entry.update(replacement)
                taken.append(scope)
                continue
            entries.append(
                {
                    "scope": scope,
                    "run": run,
                    "workflow": mine.get("workflow", ""),
                    "subject": mine.get("subject", ""),
                    "session": mine.get("session", ""),
                    "taken": stamped,
                    "seen": stamped,
                }
            )
            taken.append(scope)
        _write_entries(project, entries)
    return {"ok": True, "taken": taken, "ended": ended}


def _lock_path(project) -> Path:
    return root_of(project) / ".factory" / "local" / "lock.json"


def lock_entries(project) -> list[dict]:
    """Every entry of the run lock; an empty table when there is none."""
    record = read_record(_lock_path(project), "lock")
    if record is None:
        return []
    return list(record.get("locks", []))


def _write_entries(project, entries: list[dict]) -> None:
    path = _lock_path(project)
    if entries:
        write_record(path, {"locks": entries}, cap=None, schema="lock")
        return
    path.unlink(missing_ok=True)


def lock_stale_minutes(project) -> int:
    """``state.lock_stale_minutes`` of the project's configuration, default
    20 — the window in which the holder must refresh ``seen``."""
    from ..config import ConfigError, load as load_config

    try:
        config = load_config(root_of(project) / ".factory" / "factory.toml")
        data = getattr(config, "data", config)
        section = (data.get("state") or {}) if isinstance(data, dict) else {}
        return int(section.get("lock_stale_minutes", DEFAULT_STALE_MINUTES))
    except (ConfigError, ValueError, OSError):
        return DEFAULT_STALE_MINUTES


def lock_is_stale(project, entry: dict, now: str | None = None) -> bool:
    """The holder counts as alive while ``seen`` is recent; after
    ``state.lock_stale_minutes`` (default 20) the lock is stale."""
    reference = entry.get("seen", "") or entry.get("taken", "")
    stamp = parse_time(reference) if reference else 0.0
    if stamp == 0.0:
        return False  # an unreadable holder is the person's to release by hand
    moment = parse_time(now) if now else time.time()
    return moment - stamp > lock_stale_minutes(project) * 60


# --------------------------------------------------------------- run_begin ---


def run_begin(
    project,
    *,
    scope: str,
    workflow: str,
    subject: str,
    session: str,
    cycle: str,
    now: str | None = None,
    **run_fields,
) -> dict:
    """The survey's one call: join the run record and the lock.

    Returns ``{ok: True, run, entered, ended}`` — ``entered`` is ``new``,
    ``reentered``, ``took_over`` or ``child``, ``ended`` the run id a
    takeover ended — or ``{ok: False, holder, stale_at}`` with nothing
    written. A free scope gives a new run. A stale holder's run is ended,
    then new. A holder with this session, workflow and subject gives the
    same run if it is live with no step record; else it is ended, then new.
    Any other holder refuses.

    With ``parent`` given the call opens a child run and writes no lock
    entry (decision D5): the scope's entry must name that parent, be live,
    and carry this session. Anything else refuses ``parent_not_holder``
    with nothing written. A child is live while its parent's entry stands
    and ends with it."""
    from . import runs as runs_store
    from .steps import run_has_steps

    parent = run_fields.pop("parent", "")
    if not workflow:
        raise StoreRefused("bad_identity", "a run needs a workflow")
    if not session:
        raise StoreRefused("bad_identity", "a run needs the calling session")
    stamped = now or now_stamp()
    with locked(project, "lock.flock", wait=LOCK_WAIT_DEFAULT):
        if parent:
            return _begin_child(
                project,
                parent=parent,
                scope=scope,
                workflow=workflow,
                subject=subject,
                session=session,
                cycle=cycle,
                stamped=stamped,
                run_fields=run_fields,
            )
        entries = lock_entries(project)
        holder = next((entry for entry in entries if entry.get("scope") == scope), None)
        if holder is None:
            run = runs_store.run_open(
                project,
                workflow=workflow,
                cycle=cycle,
                session=session,
                subject=subject,
                now=stamped,
                **run_fields,
            )
            entries.append(
                {
                    "scope": scope,
                    "run": run.get("id", ""),
                    "workflow": workflow,
                    "subject": subject,
                    "session": session,
                    "taken": stamped,
                    "seen": stamped,
                }
            )
            _write_entries(project, entries)
            return {"ok": True, "run": run, "entered": "new", "ended": ""}
        if lock_is_stale(project, holder, now=stamped):
            ended = _take_over(project, holder, stamped)
            run = _fresh_run(project, workflow, cycle, session, subject, stamped, run_fields)
            holder.update(
                run=run.get("id", ""),
                workflow=workflow,
                subject=subject,
                session=session,
                taken=stamped,
                seen=stamped,
            )
            _write_entries(project, entries)
            return {"ok": True, "run": run, "entered": "took_over", "ended": ended}
        if (
            holder.get("session") == session
            and holder.get("workflow") == workflow
            and holder.get("subject") == subject
        ):
            run = runs_store.run_read(project, holder.get("run", ""))
            if (
                run is not None
                and run.get("ended", "") == ""
                and not run_has_steps(project, holder.get("run", ""))
            ):
                holder["seen"] = stamped
                _write_entries(project, entries)
                return {"ok": True, "run": run, "entered": "reentered", "ended": ""}
            ended = _take_over(project, holder, stamped)
            run = _fresh_run(project, workflow, cycle, session, subject, stamped, run_fields)
            holder.update(
                run=run.get("id", ""),
                workflow=workflow,
                subject=subject,
                session=session,
                taken=stamped,
                seen=stamped,
            )
            _write_entries(project, entries)
            return {"ok": True, "run": run, "entered": "took_over", "ended": ended}
        return {
            "ok": False,
            "holder": dict(holder),
            "stale_at": _stale_at(project, holder),
        }


def _begin_child(
    project,
    *,
    parent: str,
    scope: str,
    workflow: str,
    subject: str,
    session: str,
    cycle: str,
    stamped: str,
    run_fields: dict,
) -> dict:
    """Open a child run under its parent's lock entry: the run record only,
    ``lock.json`` untouched (decision D5 — the child is live while the
    parent's entry stands and ends with it). Refuses
    ``parent_not_holder`` — no entry on the scope, a stale one, another
    session's, one naming another run, or a parent that is itself ended or
    unknown — with nothing written."""
    from . import runs as runs_store

    entries = lock_entries(project)
    entry = next((item for item in entries if item.get("scope") == scope), None)
    why = ""
    if entry is None:
        why = f"no live entry holds {scope!r}"
    elif lock_is_stale(project, entry, now=stamped):
        why = f"the entry holding {scope!r} went stale"
    elif entry.get("session", "") != session:
        why = f"the entry holding {scope!r} belongs to another session"
    elif entry.get("run", "") != parent:
        why = f"the entry holding {scope!r} names run {entry.get('run', '')!r}, not {parent!r}"
    else:
        holder_record = runs_store.run_read(project, parent)
        if holder_record is None:
            why = f"no run {parent!r}"
        elif holder_record.get("ended", "") != "":
            why = f"run {parent!r} ended {holder_record.get('ended', '')}"
    if why:
        raise StoreRefused("parent_not_holder", why)
    run = runs_store.run_open(
        project,
        workflow=workflow,
        cycle=cycle,
        session=session,
        subject=subject,
        now=stamped,
        parent=parent,
        **run_fields,
    )
    return {"ok": True, "run": run, "entered": "child", "ended": ""}


def lock_holder(project, run: str) -> dict | None:
    """The lock entry naming ``run`` — or, when ``run`` is a live child, the
    entry of its parent (decision D5). ``None`` when no entry answers and
    the run is no live child."""
    from . import runs as runs_store

    seen: set[str] = set()
    current = run
    while current and current not in seen:
        seen.add(current)
        for entry in lock_entries(project):
            if entry.get("run", "") == current:
                return entry
        record = runs_store.run_read(project, current)
        if record is None or record.get("ended", "") != "":
            return None
        current = record.get("parent", "")
    return None


def _stale_at(project, holder: dict) -> str:
    """When the holder becomes stale: ``seen`` plus
    ``state.lock_stale_minutes`` — not the last-seen time itself. An
    unreadable stamp reads back as itself, the person's to judge."""
    reference = holder.get("seen", "") or holder.get("taken", "")
    stamp = parse_time(reference) if reference else 0.0
    if stamp == 0.0:
        return reference
    expiry = stamp + lock_stale_minutes(project) * 60
    return datetime.fromtimestamp(expiry, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _fresh_run(project, workflow, cycle, session, subject, stamped, run_fields) -> dict:
    from . import runs as runs_store

    return runs_store.run_open(
        project,
        workflow=workflow,
        cycle=cycle,
        session=session,
        subject=subject,
        now=stamped,
        **run_fields,
    )


def _take_over(project, holder: dict, stamped: str) -> str:
    """End the held run — its live children first (decision D5, they die
    with it) — and return the ended run's id."""
    from . import runs as runs_store

    run_id = holder.get("run", "")
    if run_id:
        for child in runs_store.run_children(project, run_id, live=True):
            runs_store.run_end(project, child, now=stamped)
        runs_store.run_end(project, run_id, now=stamped)
    return run_id


# -------------------------------------------------------------- liveness ---


def lock_seen(
    project,
    *,
    session_id: str,
    agent_id: str = "",
    run: str = "",
    story: str = "",
    now: str | None = None,
) -> bool:
    """Refresh ``seen`` of the entry the call belongs to: ``run`` is its run,
    ``story`` is in its run's ``stories``, or ``session_id`` is its session.

    An empty ``agent_id`` — the main session — gives False. True when the
    call belongs to a lock. At most one write a minute per entry. It raises
    nothing, gives False if the file lock is not had in 1 s, and with no lock
    file or nothing to refresh reads once and takes no file lock.
    """
    try:
        return _lock_seen(project, session_id=session_id, agent_id=agent_id, run=run, story=story, now=now)
    except StoreBusy:
        return False
    except Exception:
        return False


def _lock_seen(
    project,
    *,
    session_id: str,
    agent_id: str,
    run: str,
    story: str,
    now: str | None,
) -> bool:
    from . import runs as runs_store

    if not agent_id:  # the main session never refreshes a lock
        return False
    entries = lock_entries(project)
    if not entries:
        return False
    stamped = now or now_stamp()
    epoch = parse_time(stamped)
    if not any(
        _belongs(entry, project, session_id, run, story, runs_store) for entry in entries
    ):
        return False
    due = _due_entries(entries, session_id, run, story, epoch, project, runs_store)
    if not due:
        return True  # belongs, and at most one write a minute has stood
    with locked(project, "lock.flock", wait=1.0):
        # The refresh reads again under the file lock and refreshes only the
        # entries still there: a concurrent release or stale takeover is not
        # written back over (finding: the stale-copy probe).
        entries = lock_entries(project)
        changed = _refresh(entries, project, session_id, run, story, stamped, epoch, runs_store)
        if changed:
            _write_entries(project, entries)
    return True


def _belongs(entry: dict, project, session_id: str, run: str, story: str, runs_store) -> bool:
    """Whether the call belongs to this entry: its run, a live run whose
    ``parent`` is the entry's (decision D5 — a child's call refreshes its
    parent's entry), a story in its run, or its session."""
    if run:
        if entry.get("run", "") == run:
            return True
        holder = entry.get("run", "")
        if holder:
            record = runs_store.run_read(project, run)
            if (
                record is not None
                and record.get("ended", "") == ""
                and record.get("parent", "") == holder
            ):
                return True
    if story:
        holder_run = runs_store.run_read(project, entry.get("run", ""))
        if holder_run is not None and story in holder_run.get("stories", []):
            return True
    if session_id and entry.get("session", "") == session_id:
        return True
    return False


def _due_entries(entries, session_id, run, story, epoch, project, runs_store) -> int:
    """How many matching entries are past their one-write-a-minute window."""
    due = 0
    for entry in entries:
        if not _belongs(entry, project, session_id, run, story, runs_store):
            continue
        if epoch - parse_time(entry.get("seen", "") or "") >= SEEN_WRITE_INTERVAL:
            due += 1
    return due


def _refresh(entries, project, session_id, run, story, stamped, epoch, runs_store) -> bool:
    """Refresh ``seen`` in place on the matching entries still present."""
    changed = False
    for entry in entries:
        if not _belongs(entry, project, session_id, run, story, runs_store):
            continue
        if epoch - parse_time(entry.get("seen", "") or "") < SEEN_WRITE_INTERVAL:
            continue  # at most one write a minute per entry
        entry["seen"] = stamped
        changed = True
    return changed


# --------------------------------------------------------------- release ---


def lock_release(
    project,
    *,
    run: str | None = None,
    session: str | None = None,
    stale: bool = False,
    force: bool = False,
    wait: float = LOCK_WAIT_DEFAULT,
    now: str | None = None,
    reason: str = "",
) -> list[dict]:
    """Remove each entry matching any selector and end its run — each live
    child of it first (decision D5); returns the removed entries.
    ``reason`` (the session-end reason, ``clear`` for a clear) is stored in
    each ended run's ``ended_by`` (D10). ``StoreBusy`` after ``wait``, which
    bounds the whole call; ``ValueError`` with no selector.

    Ending a run takes ``flush.lock`` inside the ``lock.flock`` this call
    holds, so each :func:`runs.run_end` gets only the wait budget left. An
    entry whose run cannot be ended in time stays in the lock (its run is
    still live); after the kept entries are written, the call raises
    :class:`StoreBusy` whose ``released`` attribute carries the entries that
    were released and whose ``kept`` carries the entries held back — the
    exception is how a caller tells ``busy`` from ``nothing matched`` and
    names the entry it could not finish (findings S3R-records-C2-2 and
    step3-records-fix-3-C1-2)."""
    from . import runs as runs_store

    if not (run or session or stale or force):
        raise ValueError("lock_release needs a selector: run, session, stale or force")
    started = time.monotonic()
    stamped = now or now_stamp()
    kept_busy: list[dict] = []
    with locked(project, "lock.flock", wait=wait):
        entries = lock_entries(project)
        keep: list[dict] = []
        released: list[dict] = []
        for entry in entries:
            matches = False
            if force:
                matches = True
            if run is not None and entry.get("run", "") == run:
                matches = True
            if session is not None and entry.get("session", "") == session:
                matches = True
            if stale and lock_is_stale(project, entry, now=stamped):
                matches = True
            if matches:
                if entry.get("run"):
                    left = wait - (time.monotonic() - started)
                    try:
                        # The entry's live children end before its run (decision
                        # D5), each with the budget read again after the one
                        # before; a busy flush between leaves them partly ended
                        # and the entry stays, so the next release finishes.
                        for child in runs_store.run_children(project, entry["run"], live=True):
                            left = wait - (time.monotonic() - started)
                            runs_store.run_end(
                                project, child, now=stamped, wait=max(left, 0.0), reason=reason
                            )
                        left = wait - (time.monotonic() - started)
                        runs_store.run_end(
                            project, entry["run"], now=stamped, wait=max(left, 0.0), reason=reason
                        )
                    except StoreBusy:
                        keep.append(entry)  # its run is not ended: the entry stays
                        kept_busy.append(entry)
                        continue
                released.append(entry)
            else:
                keep.append(entry)
        _write_entries(project, keep)
    if kept_busy:
        busy = StoreBusy(
            "busy",
            f"a flush is running; the release kept {len(kept_busy)} lock "
            f"{'entry' if len(kept_busy) == 1 else 'entries'} whose run could not be ended "
            "in time — retry when the flush finishes",
        )
        busy.released = released
        busy.kept = kept_busy
        raise busy
    return released
