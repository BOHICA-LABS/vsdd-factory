"""The run record store (records/run.md; plan records.md section 3).

``local/runs/<run-id>/run.json``; not tracked; cap 2,000 bytes. A run is live
while its ``ended`` is empty (decision D5). Run membership is the one check
every gate makes: :func:`run_require`.
"""

from __future__ import annotations

import os
import stat
from pathlib import Path

from .store import (
    StoreCorrupt,
    StoreRefused,
    locked,
    now as now_stamp,
    random_suffix,
    read_record,
    root_of,
    safe_segment,
    write_record,
)

__all__: list[str] = []  # the facade lists only state-api names

RUN_CAP = 2_000
_RUN_ID_PREFIX = "r-"


def run_path(project, run_id: str) -> Path:
    return root_of(project) / ".factory" / "local" / "runs" / safe_segment(run_id) / "run.json"


def runs_dir(project) -> Path:
    return root_of(project) / ".factory" / "local" / "runs"


def _new_id(stamped: str, clone: str = "") -> str:
    """The run id (D33-10 by the id): with a clone record, the clone's
    first eight characters stand between the minute and the suffix, so two
    clones cannot mint the same id in one minute and every tracked field
    that names a run names the clone with it."""
    stem = f"{stamped[:10].replace('-', '')}-{stamped[11:16].replace(':', '')}"
    if clone:
        return f"{_RUN_ID_PREFIX}{stem}-{str(clone)[:8]}-{random_suffix(2)}"
    return f"{_RUN_ID_PREFIX}{stem}-{random_suffix(2)}"


def run_open(
    project,
    *,
    workflow: str,
    cycle: str,
    session: str,
    subject: str = "",
    repository: str = "",
    parent: str = "",
    request: str = "",
    amendment: bool = False,
    stories=(),
    now: str | None = None,
) -> dict:
    """A new run record; only a workflow that takes no lock calls this
    directly — everything else goes through ``vsdd.state.locks.run_begin``."""
    stamped = now or now_stamp()
    clone = _clone_of(project)
    if not workflow:
        raise StoreRefused("bad_identity", "a run needs a workflow")
    if not session:
        raise StoreRefused("bad_identity", "a run needs the calling session")
    record = {
        "workflow": workflow,
        "subject": subject,
        "repository": repository,
        "cycle": cycle,
        "session": session,
        "start": stamped,
        "agents": 0,
        "parent": parent,
        "stories": list(stories),
        "request": request,
        "amendment": bool(amendment),
        "ended": "",
    }
    directory = runs_dir(project)
    directory.mkdir(parents=True, exist_ok=True)
    while True:  # colliding ids are near-impossible; the loop makes it certain
        run_id = _new_id(stamped, clone)
        path = run_path(project, run_id)
        try:
            path.parent.mkdir(exist_ok=False)  # the race-proof exists-then-write
        except FileExistsError:
            continue
        record["id"] = run_id
        write_record(path, record, cap=RUN_CAP, schema="run-record")
        return record


def run_read(project, run_id: str) -> dict | None:
    """The run record, or ``None`` for a run that does not exist."""
    return read_record(run_path(project, run_id), "run-record")


def _clone_of(project) -> str:
    """This clone's record id, ``""`` without a readable one (D33-10: the
    id's clone part; the one home of the question is claims.clone_id)."""
    from .claims import clone_id

    return clone_id(project)


def run_live(project, run_id: str) -> bool:
    """True when the run exists and its ``ended`` is empty (decision D5)."""
    record = run_read(project, run_id)
    return record is not None and record.get("ended", "") == ""


def run_require(project, run_id: str, *, story: str | None = None) -> dict:
    """The run record for every command given ``--run``: ``run_unknown``,
    ``run_ended``, or, with ``story``, ``story_not_in_run`` — the one
    membership check (findings P3OPS-07, P3REQ-07). A run the session was
    cleared out of says so, with the command that starts the work again
    (D10, PR7-3). Binding the run for the claims' guard rides here
    (team-claims' hunk 2)."""
    record = run_read(project, run_id)
    if record is None:
        raise StoreRefused("run_unknown", f"no run {run_id!r}")
    if record.get("ended", "") != "":
        raise StoreRefused("run_ended", ended_message(record))
    if story is not None and story not in record.get("stories", []):
        raise StoreRefused("story_not_in_run", f"story {story!r} is not admitted to {run_id!r}")
    _bind_claims(project, record)
    return record


def _bind_claims(project, record: dict) -> None:
    """Bind the run for the claims' guard's case 2 (D4, team-claims' hunk
    2): a line on standard error when the binding cannot be made, and
    nothing bound — the guard is never the reason a run check fails. The
    one broad except the unit's plan allows."""
    import sys

    run_id = str(record.get("id", ""))
    try:
        from .claims import bind

        bind(project, run_id)
    except Exception as exc:  # noqa: BLE001 — nothing bound is the answer
        print(f"vsdd: the claims guard is not bound for {run_id!r}: {exc!r}",
              file=sys.stderr)


#: The sentence an agent of an ended run is told (the rider ORCH-68): what
#: is true and what to do, since no answer of its can store the record any
#: more — the run's script closed it at its checkpoint while the agent
#: worked. One home, beside the end itself in :func:`ended_message`, so the
#: step store's refusal and every gate command's admission refusal carry
#: the same words.
RUN_ENDED_AGENT_SENTENCE = (
    " The run has ended: nothing this agent returns can be stored — stop and "
    "say so in your last message."
)


def ended_message(record: dict) -> str:
    """The ``run_ended`` message of a record: the plain end for most runs;
    for one whose session was cleared, the reason and the way back (D10).
    Both arms carry the agent sentence (the rider ORCH-68); the cleared
    arm keeps the person's way back beside it."""
    ended = record.get("ended", "")
    if record.get("ended_by", "") != "clear":
        return f"run {record.get('id', '')!r} ended {ended}.{RUN_ENDED_AGENT_SENTENCE}"
    return (
        f"run {record.get('id', '')!r} ended {ended}: the session was cleared (/clear) "
        "while it ran, and a clear ends the session's runs. Run vsdd status for the "
        "command that starts the work again." + RUN_ENDED_AGENT_SENTENCE
    )


def run_admit(project, run_id: str, story: str) -> dict:
    """Record ``story`` in the run; admitting it twice changes nothing.

    A read-modify-write, so it holds ``flush.lock`` (decision D1): a
    concurrent ``run_set`` or ``run_end`` cannot drop the admission."""
    with locked(project, "flush.lock"):
        record = run_require(project, run_id)
        if story not in record["stories"]:
            record["stories"].append(story)
            write_record(run_path(project, run_id), record, cap=RUN_CAP, schema="run-record")
        return record


def run_set(project, run_id: str, *, agents=None, amendment=None, request=None, push=None,
            cycle=None, rounds_given=None) -> dict:
    """Update the mutable fields of a live run: the agent count, the amendment
    flag, the request or question, the state push the checkpoint made, the
    cycle a run joined after its opening (Q9: ``new-fix --maintain``), or the
    rounds the survey handed the script per story (S4R-verdicts-15:
    ``{story: count}``, merged into the record's map). Under ``flush.lock``
    (decision D1). With ``cycle``: the record's cycle must be empty,
    ``_standing``, or already this value, and the value must be a safe path
    segment; else ``StoreRefused`` and nothing is written."""
    with locked(project, "flush.lock"):
        record = run_require(project, run_id)
        if rounds_given is not None:
            given = record.setdefault("rounds_given", {})
            for story, count in dict(rounds_given).items():
                given[str(story)] = int(count)
        if cycle is not None:
            try:
                safe_segment(str(cycle))
            except StoreRefused as exc:
                raise StoreRefused("unsafe_id", str(exc)) from exc
            current = str(record.get("cycle", ""))
            if current not in ("", "_standing", str(cycle)):
                raise StoreRefused(
                    "run_cycle",
                    f"run {run_id!r} is of cycle {current!r}; it cannot join {str(cycle)!r}",
                )
            record["cycle"] = str(cycle)
        if agents is not None:
            record["agents"] = int(agents)
        if amendment is not None:
            record["amendment"] = bool(amendment)
        if request is not None:
            record["request"] = request
        if push is not None:
            record["push"] = {"state": str(push.get("state", "")), "error": str(push.get("error", ""))}
        write_record(run_path(project, run_id), record, cap=RUN_CAP, schema="run-record")
        return record


def run_end(
    project, run_id: str, *, now: str | None = None, wait: float = 3.0, reason: str = ""
) -> dict | None:
    """Set ``ended`` once — the first end time stays; ``None`` for a run that
    does not exist. ``reason`` (a session's clear, D10) is stored as
    ``ended_by`` with the end. Under ``flush.lock`` (decision D1), waited for
    at most ``wait`` seconds: a caller already holding another file lock
    passes the budget it has left, so its own deadline bounds the whole call."""
    path = run_path(project, run_id)
    with locked(project, "flush.lock", wait=wait):
        record = read_record(path, "run-record")
        if record is None:
            return None
        if record.get("ended", "") == "":
            record["ended"] = now or now_stamp()
            if reason:
                record["ended_by"] = str(reason)
            write_record(path, record, cap=RUN_CAP, schema="run-record")
        return record


def runs_list(project, *, live: bool | None = None, workflow=None, subject=None) -> list[dict]:
    """Every run record, by ``start``; the filters narrow.

    An entry of the runs' directory that is neither a directory nor a
    symlink (a Finder ``.DS_Store``) is passed over, as ``run_children``
    passes over a record it cannot read; the telling is the entry's own
    ``lstat``, and an entry whose ``lstat`` fails is read as before, so
    the read's own fault rises; a run directory's own damaged record
    still raises, and a symlinked entry is read through, as before.

    Two runs whose ``start`` is equal — one whole-second stamp sees both
    (ORCH-993) — have no defined order: the stamp is whole seconds and the
    id's last two characters are random, so within one second the id's
    random suffix decides, and a reader that keeps the latest record of a
    step name answers from it differently from play to play. Runs of
    different ``start`` order by ``start`` as before.
    """
    records: list[dict] = []
    directory = runs_dir(project)
    if not directory.is_dir():
        return records
    for entry in sorted(directory.iterdir()):
        try:
            mode = os.lstat(entry).st_mode
        except OSError:
            mode = None  # cannot be told: read as before, the read's own fault rises
        if mode is not None and not stat.S_ISDIR(mode) and not stat.S_ISLNK(mode):
            continue  # a stray file among the runs (.DS_Store) is no run
        record = read_record(entry / "run.json")
        if record is None:
            continue
        if live is True and record.get("ended", "") != "":
            continue
        if live is False and record.get("ended", "") == "":
            continue
        if workflow is not None and record.get("workflow", "") != workflow:
            continue
        if subject is not None and record.get("subject", "") != subject:
            continue
        records.append(record)
    records.sort(key=lambda record: (str(record.get("start", "") or ""), str(record.get("id", "") or "")))
    return records


def run_children(project, parent: str, *, live: bool = True) -> list[str]:
    """Sorted ids of the runs whose ``parent`` is ``parent``; with ``live``,
    only those whose ``ended`` is empty. A run record that does not parse is
    skipped: a release or takeover could not end it, and must go on with the
    rest (plan records-locks 5.1)."""
    ids: list[str] = []
    directory = runs_dir(project)
    if not directory.is_dir():
        return ids
    for entry in sorted(directory.iterdir()):
        try:
            record = read_record(entry / "run.json")
        except StoreCorrupt:
            continue
        if record is None or record.get("parent", "") != parent:
            continue
        if live and record.get("ended", "") != "":
            continue
        if record.get("id", ""):
            ids.append(record["id"])
    return sorted(ids)
