"""Test support for the ``origin`` section: records written by the real
writers, never typed by hand (plan widen/wave-4/origin-report.md 2).

``refuse`` and ``unread`` log through :class:`vsdd.events.EventLog` — the
one writer an event line has — and ``launch`` appends through
:func:`vsdd.hooks.launches.append`, which checks the shipped schema. The
only thing a test controls besides the fields is which daily file a line
lands in: :func:`file_under` renames today's file, so a test can build a
second and a third day beside the newest one.
"""

from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

__all__ = [
    "events_dir_for",
    "file_under",
    "launch",
    "refuse",
    "shift_today_to",
    "unread",
]


def events_dir_for(project) -> Path:
    return Path(project) / ".factory" / "local" / "events"


def refuse(
    project,
    session_id: str = "sess-report",
    *,
    check: str = "run",
    code: str = "unjudged",
    run: str = "r-1",
    workflow: str = "story",
    command: str = "",
    step: str = "",
    state: str = "",
    agent_type: str = "builder",
) -> dict:
    """One ``origin.refused`` event, written by the event log."""
    from vsdd.events import EventLog

    fields: dict = {"check": check, "code": code, "run": run}
    if state:
        fields["state"] = state
    if command:
        fields["command"] = command
    elif step:
        fields["step"] = step
    if workflow:
        fields["workflow"] = workflow
    EventLog(events_dir_for(project), session_id).log(
        "origin.refused", "warn", agent_type=agent_type, **fields
    )
    return fields


def unread(
    project,
    session_id: str = "sess-report",
    *,
    reason: str = "script",
    failed: str = "",
) -> None:
    """One ``workflow.launch_unread`` event, written by the event log; a
    write fault carries what failed — ``launch`` for the launch line,
    ``began`` for the clear's line (WR-origin-report-C1-4)."""
    from vsdd.events import EventLog

    fields = {"reason": reason}
    if failed:
        fields["failed"] = failed
    EventLog(events_dir_for(project), session_id).log(
        "workflow.launch_unread", "warn", **fields
    )


def launch(
    project,
    session_id: str = "sess-report",
    *,
    run: str = "wf_1a2b3c4d-5e6f",
    workflow: str = "story",
    keys: list | None = None,
    name: str = "vsdd-factory:story",
    resume: bool = False,
    digest: str = "",
) -> None:
    """One launch line, appended through the record's own writer."""
    from vsdd.hooks import launches as LN

    if not digest:
        digest = hashlib.sha256(f"{run}:{workflow}".encode("utf-8")).hexdigest()
    LN.append(
        project,
        session_id,
        {
            "v": 1,
            "ts": "2026-12-01T09:14:03.118Z",
            "session_id": session_id,
            "run": run,
            "digest": digest,
            "bytes": 118213,
            "manifest": "read",
            "workflow": workflow,
            "keys": list(keys if keys is not None else ["args", "name"]),
            "name": name,
            "resume": resume,
        },
    )


def launch_unread(
    project,
    session_id: str = "sess-report",
    *,
    reason: str = "script",
) -> None:
    """The record's second shape, appended through the record's own writer,
    with the event the recorder logs beside it (ORCH-114): every unread
    launch shows in the record and in the log, so the pairing by session
    reads the same reasons from either."""
    from vsdd.events import EventLog
    from vsdd.hooks import launches as LN

    LN.append(
        project,
        session_id,
        {"v": 1, "ts": "2026-12-01T09:14:03.118Z", "session_id": session_id, "unread": reason},
    )
    EventLog(events_dir_for(project), session_id).log(
        "workflow.launch_unread", "warn", reason=reason
    )


def began(project, session_id: str = "sess-report") -> None:
    """The record's third shape: a session begun again after /clear."""
    from vsdd.hooks import launches as LN

    LN.append(
        project,
        session_id,
        {"v": 1, "ts": "2026-12-01T09:14:03.118Z", "session_id": session_id, "began": "clear"},
    )


def file_under(project, day: str) -> Path:
    """Today's daily events file, by the event log's own naming."""
    import datetime

    stamp = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    return events_dir_for(project) / f"{stamp}.jsonl" if day == "today" else (
        events_dir_for(project) / f"{day}.jsonl"
    )


def shift_today_to(project, day: str) -> None:
    """Move today's daily file to ``day``, so a second and a third day stand
    beside the newest one. Lines keep the writer's stamps."""
    directory = events_dir_for(project)
    import datetime

    today = directory / f"{datetime.datetime.now(datetime.timezone.utc).date().isoformat()}.jsonl"
    target = directory / f"{day}.jsonl"
    directory.mkdir(parents=True, exist_ok=True)
    if target.exists():
        combined = today.read_text(encoding="utf-8") + target.read_text(encoding="utf-8")
        target.write_text(combined, encoding="utf-8")
        today.unlink()
        return
    shutil.move(str(today), str(target))
