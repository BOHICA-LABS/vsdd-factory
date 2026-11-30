"""The launch record (decision D36; [[record:workflow-launch]]).

One JSONL file per session,
``<root>/.factory/local/hooks/launches/<session id>.jsonl``. The rule
`script-origin` appends one line per accepted ``Workflow`` call (:func:`append`)
and the verdict reads the run's lines (:func:`read`); the lifecycle-log rule's
session-end pass prunes the files of dead sessions (:func:`prune`, the record's
"Its life"). Writers only append — one :func:`os.write` with ``O_APPEND`` — so
two launches of one session never interleave (fact F1 of the unit plan), and no
lock is taken: a prune that loses its race against a refresh refuses a run,
which is the safe side.

Every function is grammared against unexpected input: only
:class:`LaunchesUnreadable` leaves :func:`append` and :func:`read` beside the
``OSError`` of an unwritable directory; :func:`refresh` and :func:`prune` never
raise. Standard library only.
"""

from __future__ import annotations

import json
import os
import stat
import time
from datetime import datetime, timezone
from pathlib import Path

__all__ = [
    "MAX_BYTES",
    "MIN_KEEP_DAYS",
    "REFRESH_SECONDS",
    "LINE_CAP",
    "LaunchesUnreadable",
    "append",
    "path",
    "prune",
    "read",
    "refresh",
    "serialize",
    "stamp",
]

#: The file's largest size; a record over it is ``too_large`` everywhere.
MAX_BYTES = 1048576

#: A record older than this at the verdict's first read has its time set to
#: now (O-VERDICT's refresh; [[record:workflow-launch]], "Its life").
REFRESH_SECONDS = 3600

#: The prune's floor: no launch file goes while it is younger than a day,
#: whatever ``hooks.log_retention_days`` says (finding D36-6).
MIN_KEEP_DAYS = 1

#: One line's largest serialization; a line of 4096 bytes or more is never
#: written (decision D6: the caps that keep one record small).
LINE_CAP = 4096


class LaunchesUnreadable(Exception):
    """Why a launch record could not be used.

    :attr:`reason` is ``unsafe_id`` (a session id that is not a safe path
    segment), ``too_large`` (a record over :data:`MAX_BYTES`) or ``malformed``
    (a line that is not UTF-8, not a JSON object, not of the shipped schema, a
    digest that is not 64 lower-case hex digits, or a line of 4096 bytes or
    more). One line, no content of the record.
    """

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


def path(root, session_id) -> Path:
    """The record of one session:
    ``<root>/.factory/local/hooks/launches/<session id>.jsonl``. A session id
    that is no safe segment is :class:`LaunchesUnreadable`."""
    return (
        Path(root) / ".factory" / "local" / "hooks" / "launches" / f"{_safe(session_id)}.jsonl"
    )


def stamp() -> str:
    """The event log's millisecond UTC form, the timestamp every line carries.
    A fourth private copy of the stamp (finding OV-5): the event log's writer,
    the marker's and the two here spell one form."""
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _safe(session_id) -> str:
    """The validated session id, or ``LaunchesUnreadable("unsafe_id")``."""
    from ..state.store import StoreRefused, safe_segment

    try:
        return safe_segment(session_id)
    except StoreRefused as exc:
        raise LaunchesUnreadable("unsafe_id") from exc


def _schema():
    from ..state.store import schema_of

    return schema_of("workflow-launch")


def _wellformed(line: dict) -> bool:
    """The shipped schema's verdict on one line, plus the writer's own checks
    the shipped checker cannot say: the digest, when the line carries one, is
    64 lower-case hex digits (the schema has no ``pattern`` keyword)."""
    from ..schema import validate

    if not isinstance(line, dict) or validate(line, _schema()):
        return False
    digest = line.get("digest")
    if digest is not None and not (_is_hex64(digest) if isinstance(digest, str) else False):
        return False
    return True


def _is_hex64(text: str) -> bool:
    import re

    return re.fullmatch(r"[0-9a-f]{64}", text) is not None


def serialize(line: dict) -> bytes:
    """One line's exact serialization: compact, one trailing newline. The
    line's one serializer, the writer's `:data:`LINE_CAP`` measured on it
    (finding WR-origin-verdict-11: the cut and the writer cannot drift
    apart) — and a strict encoder: a string that carries a lone surrogate
    raises here, which is why :func:`launch_line` cleans what it puts on a
    line."""
    return (json.dumps(line, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")


def append(root, session_id, line: dict) -> None:
    """Append one line to the session's record: one ``os.write`` with
    ``O_APPEND`` (fact F1). A line that fails the shipped schema, carries a
    digest that is not 64 lower-case hex digits, or serializes to 4096 bytes
    or more raises ``LaunchesUnreadable("malformed")`` and writes nothing."""
    checked = dict(line) if isinstance(line, dict) else None
    if not _wellformed(checked):
        raise LaunchesUnreadable("malformed")
    checked["session_id"] = _safe(session_id)
    if not _wellformed(checked):
        raise LaunchesUnreadable("malformed")
    data = serialize(checked)
    if len(data) >= LINE_CAP:
        raise LaunchesUnreadable("malformed")
    file = path(root, session_id)
    file.parent.mkdir(parents=True, exist_ok=True)
    handle = os.open(file, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
    try:
        written = os.write(handle, data)
        if written != len(data):  # one write, whole: a short write is a fault
            raise OSError(f"short write of a launch line: {written} of {len(data)}")
    finally:
        os.close(handle)


def read(root, session_id) -> list[dict]:
    """The record's lines, in file order. ``[]`` when the session has no
    record yet; ``LaunchesUnreadable("too_large")`` for a record over
    :data:`MAX_BYTES`; ``LaunchesUnreadable("malformed")`` for a line that is
    not UTF-8, not a JSON object, or not of the shipped schema — and for a
    record that is no regular file: a link is not followed and something that
    is no file cannot hang the read."""
    file = path(root, session_id)
    try:
        # No follow, no block: a record linked to a FIFO or a device answers
        # malformed at once instead of hanging the hook on an open or a read
        # that never ends.
        handle = os.open(file, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return []
    except OSError as exc:
        raise LaunchesUnreadable("malformed") from exc
    try:
        status = os.fstat(handle)
        if not stat.S_ISREG(status.st_mode):
            raise LaunchesUnreadable("malformed")
        if status.st_size > MAX_BYTES:
            raise LaunchesUnreadable("too_large")
        chunks = []
        wanted = MAX_BYTES + 1
        while wanted > 0:
            block = os.read(handle, wanted)
            if not block:
                break
            chunks.append(block)
            wanted -= len(block)
        data = b"".join(chunks)
    except LaunchesUnreadable:
        raise
    except OSError as exc:
        raise LaunchesUnreadable("malformed") from exc
    finally:
        os.close(handle)
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise LaunchesUnreadable("malformed") from exc
    lines: list[dict] = []
    body = text.split("\n")
    if body and body[-1] == "":
        body.pop()
    for raw in body:
        if not raw:
            raise LaunchesUnreadable("malformed")
        try:
            line = json.loads(raw)
        except ValueError as exc:
            raise LaunchesUnreadable("malformed") from exc
        if not _wellformed(line):
            raise LaunchesUnreadable("malformed")
        lines.append(line)
    return lines


def refresh(root, session_id, *, now=None) -> bool:
    """Set a record's time to now when it is older than
    :data:`REFRESH_SECONDS`, so the time is that of the session's last judged
    step ([[record:workflow-launch]], "Its life"). Whether it was refreshed.
    Never raises."""
    try:
        file = path(root, session_id)
        moment = time.time() if now is None else now
        if file.stat().st_mtime > moment - REFRESH_SECONDS:
            return False
        os.utime(file, (moment, moment))
        return True
    except Exception:
        return False


def prune(root, *, keep: str, days: int, now=None) -> list[str]:
    """Delete dead sessions' records, their names returned. The proofs of the
    plan's 5.3, each required: ``launches/`` resolves inside the resolved
    ``<root>/.factory/local/``; the entry is a regular file, no link, named
    ``<safe segment>.jsonl``; the segment is not ``keep``; the file's age is
    over ``max(days, MIN_KEEP_DAYS)`` days. Never raises; a lost race against
    a refresh is the caller's refusal, the safe side."""
    try:
        return _prune(root, keep=keep, days=days, now=now)
    except Exception:
        return []


def _prune(root, *, keep: str, days, now) -> list[str]:
    moment = time.time() if now is None else now
    local = Path(os.path.realpath(Path(root) / ".factory" / "local"))
    directory = Path(
        os.path.realpath(Path(root) / ".factory" / "local" / "hooks" / "launches")
    )
    # Strictly inside: a launches/ that resolves to the local state directory
    # itself is not the record's home, and nothing is deleted there (5.3).
    if local not in directory.parents:
        return []
    if not directory.is_dir():
        return []
    try:
        floor = max(int(days), MIN_KEEP_DAYS) * 86400
    except (TypeError, ValueError):
        return []
    kept = _safe(keep)
    removed: list[str] = []
    for entry in sorted(directory.iterdir()):
        name = entry.name
        if not name.endswith(".jsonl"):
            continue
        segment = name[: -len(".jsonl")]
        if segment == kept or segment == keep:
            continue
        if _segments_isSafe(segment) is None:
            continue
        try:
            status = entry.lstat()
            if not stat.S_ISREG(status.st_mode):
                continue
            if status.st_mtime > moment - floor:
                continue
            entry.unlink()
        except OSError:
            continue
        removed.append(name)
    return removed


def _segments_isSafe(segment: str):
    """The segment when it is a safe one, else ``None``."""
    try:
        return _safe(segment)
    except LaunchesUnreadable:
        return None
