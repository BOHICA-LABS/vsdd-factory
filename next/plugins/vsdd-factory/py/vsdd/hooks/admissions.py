"""The spike admission store ([[record:spike-admission]]; plan
``rewrite/plans/widen/wave-2/spike-bounds.md`` 3.2).

One file a session, ``<state>/local/hooks/spikes/<name>.json``: the admissions
of the spike row's dispatches, the step journal readings that named a spike
step, and the runners' first sight and finish notes. Who asked is a fact the
hook records, never something the runner says.

Every write reads, decides and writes inside one file lock
(:func:`vsdd.state.store.locked`, ``spikes.lock``, wait 1.0 s) through
:func:`vsdd.state.store.write_record`, so a killed write leaves the old bytes
and a corrupt file stays until a person deletes it; a read on the pass path
takes no lock. The store raises :class:`StoreBusy`, :class:`StoreCorrupt` and
:class:`StoreRefused` with ``no_session``, ``admissions_full`` and
``runners_full``; the rule
maps them to ``store_unavailable`` and the pairing caller (``vsdd spike
open``) lets them pass through as the stores do.

Claiming (D5) sets the admission's ``agent_id`` to the claimer and ``claimed``
to the stamp, so an admission with ``agent_id == ""`` is unclaimed; a step
journal admission is born carrying its runner's ``agent_id``, and is never
paired.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

from ..state.store import (
    StoreBusy,
    StoreCorrupt,
    StoreRefused,
    locked,
    now as store_now,
    parse_time,
    read_record,
    state_dir_of,
    write_record,
)

__all__ = [
    "MAX_ADMISSIONS",
    "MAX_RUNNERS",
    "StoreBusy",
    "StoreCorrupt",
    "StoreRefused",
    "asker_types",
    "mark_runner",
    "note_runner",
    "read_deny",
    "runner_entry",
    "session_path",
    "spike_admit",
    "step_admit",
    "steps_of",
    "time_over",
]

#: The most admissions one file holds; the schema's ``maxItems`` (3.3, tied by
#: ``ru::table_ties``).
MAX_ADMISSIONS = 200

#: The most runner records one session file holds. The schema language of
#: [[schema:spike-admission]] has no ``maxProperties`` keyword to state it:
#: the bound is enforced by the writers — :func:`_runner_record` refuses a
#: record past it ``runners_full`` — and named in the runners' description
#: of the schema. A record past this is refused ``runners_full`` — the store
#: deletes nothing
#: (5.3), so a full map holds until a person starts a new session (finding
#: WR-spike-bounds-C1-4: pruning restarted a pruned runner's clock and made
#: ``asker_types`` write with nothing to claim). The bound, with
#: :data:`MAX_ADMISSIONS`, is what the cap is sized to (5.1, finding
#: WR-spike-bounds-6: the runners map is bounded so the cap cannot be
#: reached before ``admissions_full``).
MAX_RUNNERS = 64

#: The byte budget of one admission, resp. one runner record, generously
#: above the longest fields the participants name (a step key, an agent
#: type, an ISO stamp), compact-encoded under ``.factory/local/``.
_RECORD_BUDGET = 512

#: The write cap, sized to the schema's bounds: ``MAX_ADMISSIONS`` admissions
#: and ``MAX_RUNNERS`` runner records at :data:`_RECORD_BUDGET` each, plus
#: the envelope. ``over_cap`` past this is a fault of the content, not of a
#: healthy store (finding WR-spike-bounds-6).
CAP = (MAX_ADMISSIONS + MAX_RUNNERS) * _RECORD_BUDGET + 4096
SCHEMA = "spike-admission"

_DIRECTORY = ("local", "hooks", "spikes")
_LOCK = "spikes.lock"
_LOCK_WAIT = 1.0

#: The session ids kept as the file's own name; anything else — a path, a
#: space, a joiner, 300 characters — is hashed to ``h-`` and 40 hex digits.
_NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")


def session_path(project, session_id: str) -> Path:
    """The file of one session, under the state directory —
    ``<state>/local/hooks/spikes/<name>.json``, never a path beside it in the
    person's checkout (3.2; finding WR-spike-bounds-1). ``<name>.json`` for an
    id of the name grammar, else ``h-<40 hex>.json`` of its SHA-256. An empty
    id is the caller's refusal, not a second name."""
    directory = state_dir_of(project).joinpath(*_DIRECTORY)
    if _NAME_RE.fullmatch(session_id or ""):
        return directory / f"{session_id}.json"
    digest = hashlib.sha256((session_id or "").encode("utf-8")).hexdigest()[:40]
    return directory / f"h-{digest}.json"


def _blank(session_id: str) -> dict:
    return {"v": 1, "session_id": session_id, "admissions": [], "runners": {}}


def _read_session(path: Path) -> dict | None:
    """The session's record, ``None`` without a file. A file that is no JSON
    object or fails the schema raises :class:`StoreCorrupt` naming the path;
    a file that cannot be read (a directory among the unreadable) too — a
    corrupt file stays whatever it is (5.3)."""
    try:
        record = read_record(path, SCHEMA)
    except OSError as exc:
        raise _corrupt(path, exc) from exc
    except StoreCorrupt as exc:
        if not hasattr(exc, "path"):
            exc.path = str(path)
        raise
    return record


def _corrupt(path: Path, exc: Exception) -> StoreCorrupt:
    """The store's corruption fault, carrying the file's path for the rule's
    remedy (finding WR-spike-bounds-11: the remedy names the path)."""
    fault = StoreCorrupt("corrupt", f"{path}: {exc}")
    fault.path = str(path)
    return fault


def _mutate(project, session_id: str, decide) -> object:
    """One locked read, decide and write. The lock is the session store's one
    shared lock (5.2); the write validates under the schema and the cap, so a
    record that would not parse never lands. ``decide`` returns ``(value,
    dirty)``: nothing is written when the record did not change. The runners'
    bound is enforced where a record is made (finding WR-spike-bounds-C1-4)."""
    if not session_id:
        raise StoreRefused("no_session", "the call carries no session id")
    path = session_path(project, session_id)
    with locked(project, _LOCK, wait=_LOCK_WAIT):
        record = _read_session(path)
        if record is None:
            record = _blank(session_id)
        value, dirty = decide(record)
        if dirty:
            write_record(path, record, cap=CAP, schema=SCHEMA)
        return value


def _runner_record(record: dict, agent_id: str, stamped: str) -> dict:
    """The runner's record in ``record``, created at the first sight it
    needs. A new record past :data:`MAX_RUNNERS` is refused
    ``runners_full`` — the store deletes nothing (5.3), so nothing is pruned
    to make room (finding WR-spike-bounds-C1-4: a pruned runner's clock
    restarted at its next sight)."""
    runners = record["runners"]
    existing = runners.get(agent_id)
    if existing is None:
        if len(runners) >= MAX_RUNNERS:
            raise StoreRefused(
                "runners_full",
                f"the session's store holds {MAX_RUNNERS} runners already",
            )
        existing = {
            "first_seen": stamped,
            "asker_types": None,
            "finish_refused": False,
            "timed_out": False,
        }
        runners[agent_id] = existing
    return existing


# --- the writers -------------------------------------------------------------


def _append_admission(record: dict, project, session_id: str, admission: dict) -> None:
    """One admission appended, the count checked first: ``admissions_full``
    past :data:`MAX_ADMISSIONS` — the one check and the one shape for every
    writer (finding WR-spike-bounds-11)."""
    rows = record["admissions"]
    if len(rows) >= MAX_ADMISSIONS:
        raise StoreRefused(
            "admissions_full",
            f"{session_path(project, session_id)}: past {MAX_ADMISSIONS} admissions",
        )
    rows.append(admission)


def _admit(
    project,
    session_id: str,
    dispatcher_type: str,
    agent_id: str,
    now: str,
) -> dict:
    """One dispatch admission appended (`agent_id` empty, unclaimed)."""
    stamped = now or store_now()

    def decide(record: dict) -> tuple[dict, bool]:
        admission = {
            "at": stamped,
            "dispatcher_type": dispatcher_type or "",
            "agent_id": agent_id or "",
            "claimed": stamped if agent_id else "",
        }
        _append_admission(record, project, session_id, admission)
        return admission, True

    return _mutate(project, session_id, decide)


def spike_admit(project, session_id: str, dispatcher_type: str, *, now: str = "") -> dict:
    """Record one dispatch of the spike row's agent: the session and the
    dispatching caller's agent type (empty for the main session), unclaimed.
    Returns the admission appended. ``admissions_full`` past
    :data:`MAX_ADMISSIONS` — the 200th is taken, the 201st refused."""
    return _admit(project, session_id, dispatcher_type, "", now)


def step_admit(
    project, session_id: str, agent_id: str, step: str, *, run: str = "", now: str = ""
) -> dict:
    """Record the asking step of one runner — and, beside it, the vsdd run
    id the label carries (``spike <n> <run>: <key>``, ORCH-54's ruling) —
    from the platform's step journal (note 3 of the launch notes; the fix of
    ``WR-registers-spikes-14``). Born claimed: ``agent_id`` the runner's own,
    no dispatcher. The run is recorded only when the label named one. The
    check for an already-recorded triple stands inside the lock (finding
    WR-spike-bounds-11: the read-then-write race), so two hooks record the
    step once."""
    stamped = now or store_now()

    def decide(record: dict) -> tuple[dict, bool]:
        for admission in record["admissions"]:
            if (
                admission.get("agent_id") == agent_id
                and admission.get("step") == step
                and admission.get("run", "") == run
            ):
                return admission, False
        admission = {
            "at": stamped,
            "dispatcher_type": "",
            "agent_id": agent_id or "",
            "claimed": stamped,
            "step": step,
        }
        if run:
            admission["run"] = run
        _append_admission(record, project, session_id, admission)
        return admission, True

    return _mutate(project, session_id, decide)


def steps_of(project, session_id: str, agent_id: str) -> tuple[dict, ...]:
    """The admissions that carry a step, in file order — each the admission
    as the file holds it, its ``step`` among the fields; ``()`` with no file.
    May raise :class:`StoreCorrupt` for a file that cannot be read — the
    caller decides what a missing step means (``spike-bounds``'s
    ``_step_mismatch`` keeps today's reading)."""
    if not session_id or not agent_id:
        return ()
    record = _read_session(session_path(project, session_id))
    if record is None:
        return ()
    found = []
    for admission in record.get("admissions", []):
        if not isinstance(admission, dict) or admission.get("agent_id") != agent_id:
            continue
        step = admission.get("step")
        if isinstance(step, str) and step:
            found.append(admission)
    return tuple(found)


def note_runner(project, *, session_id: str, agent_id: str, now: str = "") -> tuple[dict, bool]:
    """The runner's record; whether this was first sight. First sight makes
    the file when it is missing and starts the time box's clock (D3). A
    runner already on the file is read without the lock — the pass path of
    5.2 takes none — and only a first sight writes."""
    if not session_id:
        raise StoreRefused("no_session", "the call carries no session id")
    stamped = now or store_now()
    if agent_id:
        seen = _read_session(session_path(project, session_id))
        if isinstance(seen, dict) and agent_id in seen.get("runners", {}):
            return seen["runners"][agent_id], False

    def decide(record: dict) -> tuple[tuple[dict, bool], bool]:
        runners = record["runners"]
        if agent_id in runners:
            return (runners[agent_id], False), False
        _runner_record(record, agent_id, stamped)
        return (runners[agent_id], True), True

    return _mutate(project, session_id, decide)


def mark_runner(
    project,
    *,
    session_id: str,
    agent_id: str,
    finish_refused: bool | None = None,
    timed_out: bool | None = None,
) -> dict:
    """Flags of the runner's record, set when the argument is not ``None``;
    the record, created at the first sight it needs."""
    stamped = store_now()

    def decide(record: dict) -> tuple[dict, bool]:
        entry_record = _runner_record(record, agent_id, stamped)
        dirty = False
        if finish_refused is not None and entry_record["finish_refused"] != finish_refused:
            entry_record["finish_refused"] = finish_refused
            dirty = True
        if timed_out is not None and entry_record["timed_out"] != timed_out:
            entry_record["timed_out"] = timed_out
            dirty = True
        return entry_record, dirty

    return _mutate(project, session_id, decide)


def asker_types(project, *, session_id: str, agent_id: str, now: str = "") -> list[str] | None:
    """The dispatcher types ``vsdd spike open`` pairs the runner with (D5):
    the stored list of a paired runner; else the session's oldest unclaimed
    admission (``agent_id == ""``) is claimed for ``agent_id`` — its
    ``agent_id`` and ``claimed`` set — and the stored answer is the
    dispatcher type of it and of every admission that was unclaimed while it
    was (``agent_id == ""``, or ``claimed`` at or after its ``at``), in file
    order, each once. ``None``, nothing written, with no unclaimed admission,
    no file or an empty id — a stale admission only adds walls, and no record
    is created for the asking runner either (finding WR-spike-bounds-C1-4).
    The pairing sets the stored answer on the runner's record and touches
    nothing else of it: the clock of D3 stands at the first sight (finding
    WR-spike-bounds-3)."""
    stamped = now or store_now()
    if not session_id or not agent_id:
        return None

    def decide(record: dict) -> tuple[list[str] | None, bool]:
        stored = record["runners"].get(agent_id)
        if isinstance(stored, dict) and isinstance(stored.get("asker_types"), list):
            return list(stored["asker_types"]), False
        mine = None
        for admission in record["admissions"]:
            if not admission.get("agent_id"):
                mine = admission
                break
        if mine is None:
            return None, False
        runner_record = _runner_record(record, agent_id, stamped)
        mine_at = parse_time(mine.get("at", ""))
        answer: list[str] = []
        for admission in record["admissions"]:
            wanted = admission is mine or not admission.get("agent_id") or (
                parse_time(admission.get("claimed", "")) >= mine_at
            )
            if wanted:
                kind = admission.get("dispatcher_type", "")
                if kind not in answer:
                    answer.append(kind)
        mine["agent_id"] = agent_id
        mine["claimed"] = stamped
        runner_record["asker_types"] = list(answer)
        return answer, True

    return _mutate(project, session_id, decide)


# --- the readers -------------------------------------------------------------


def time_over(first_seen: str, minutes: int, now: str) -> bool:
    """D3, strict: ``parse_time(now) - parse_time(first_seen) > minutes *
    60``. An unparseable stamp is epoch 0, so it is over — a clock that
    cannot be read holds nobody in the box."""
    return parse_time(now) - parse_time(first_seen) > minutes * 60


def runner_entry(ctx) -> dict | None:
    """The runner's ledger entry, read once a call — a miss is cached too
    (finding WR-spike-bounds-4): ``vsdd.state.spike_entry`` when its
    ``agent`` is the call's non-empty ``agent_id``; else — a named open
    entry whose ``sessions`` hold a line of this agent, the identity the
    tool's own ``_owns`` reads (state/spikes.py), the newest such entry,
    whatever the call's ``cwd`` (spike-bounds.md: every check matches the
    runner by agent_id, never by worktree). So a runner whose attach was
    superseded — another agent attached after it and decision D10 moved the
    entry's ``agent`` — is measured still (finding fix-spike-increment-C1-4):
    its increment is admitted and its first finish is refused once. Raises
    :class:`StoreCorrupt` naming the path — the rule's ``ledger_unreadable``."""
    if not ctx.agent_id:
        return None
    key = "spike_bounds.runner_entry"
    if key in ctx._cache:
        return ctx._cache[key]
    from vsdd.state.spikes import spikes_list
    import vsdd.state

    entry = vsdd.state.spike_entry(ctx.project, ctx.agent_id, ctx.cwd)
    if not (isinstance(entry, dict) and entry.get("agent") == ctx.agent_id):
        entry = None
        for candidate in reversed(
            spikes_list(ctx.project, open_only=True, named_only=True)
        ):
            if any(
                isinstance(line, dict) and line.get("agent") == ctx.agent_id
                for line in candidate.get("sessions") or []
            ):
                entry = candidate
                break
    ctx._cache[key] = entry
    return entry


def read_deny(ctx) -> tuple[str, ...]:
    """The entry's ``read_deny`` classes, ``()`` with no entry: what
    read-walls joins to the spike row's own list."""
    entry = runner_entry(ctx)
    if entry is None:
        return ()
    names = entry.get("read_deny")
    if not isinstance(names, list):
        return ()
    return tuple(name for name in names if isinstance(name, str))
