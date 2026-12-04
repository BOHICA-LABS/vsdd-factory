"""Reading the event log across days (commands/events.md 3.2, OBS-2).

The writer in :mod:`vsdd.events` reads one day; the queries of
``vsdd events`` read many. This module is the one reader the commands share.
A line is kept when it validates against ``EVENT_SCHEMA`` (the log's own
schema, so the launcher's whole-second ``ts`` and a null ``session_id`` are
fine) and its ``ts`` parses to a positive epoch: D2. Anything else is counted
in ``skipped`` — except a line that is not JSON at all, which the reader
drops uncounted, and a file that cannot be read as UTF-8, which raises.

The writer's day list is public — :meth:`EventLog.days` of
``vsdd/events.py`` — and never raises: it skips an entry that is not a
regular file. This reader keeps its own walk (OBS-2) so that it refuses
what it cannot read: a directory that cannot be listed raises
:class:`LogUnreadable` here, where the writer's list would answer an
empty log.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from ..events import EVENT_SCHEMA
from ..schema import is_valid
from ..state.store import parse_time

__all__ = ["LogUnreadable", "Log", "days", "read"]


class LogUnreadable(Exception):
    """A file of the log could not be read as UTF-8 (or the directory could
    not be listed). Carries ``path`` and the underlying ``cause``."""

    def __init__(self, path: Path, cause: Exception):
        super().__init__(f"cannot read {path}: {cause}")
        self.path = path
        self.cause = cause


@dataclass(frozen=True)
class Log:
    """One window over an events directory, in time order and stable."""

    directory: Path
    present: bool  # the directory exists
    files: int  # the daily files in the window
    events: tuple[dict, ...]  # the kept events, oldest first
    skipped: int  # lines dropped with a count (D2)


def days(directory: Path | str) -> list[date]:
    """Every ISO-date day the ``*.jsonl`` files of ``directory`` spell,
    ascending. Empty when the directory is absent. The walk is this
    reader's own (OBS-2), not the writer's public :meth:`EventLog.days`:
    that one never raises and skips an entry that is not a regular file,
    while this reader raises :class:`LogUnreadable` for a directory it
    cannot list, and :func:`read` refuses a daily entry it cannot read."""
    directory = Path(directory)
    try:
        names = sorted(p.stem for p in directory.iterdir() if p.suffix == ".jsonl")
    except FileNotFoundError:
        return []
    except OSError as exc:
        raise LogUnreadable(directory, exc) from exc
    found: list[date] = []
    for name in names:
        try:
            day = date.fromisoformat(name)
        except ValueError:
            continue  # a *.jsonl file that is not a daily file is not a day
        # date.fromisoformat also reads basic (20261125) and ISO-week
        # (2026W481) forms; a daily file spells the extended form and only
        # it (otherwise a day doubles)
        if day.isoformat() != name:
            continue
        found.append(day)
    return found


def read(
    directory: Path | str, first: date | None = None, last: date | None = None
) -> Log:
    """Every event of ``directory`` between ``first`` and ``last`` (dates,
    both ends included; ``None`` unbounded), in time order, stable.

    Only :class:`LogUnreadable` leaves: a daily file that exists but cannot
    be read as UTF-8 raises; a line that is not JSON — or JSON the reader
    cannot parse, too deep or too long — is dropped uncounted; a line that
    is JSON but fails the schema, carries no parseable ``ts``, or is not an
    object is counted in ``skipped`` (D2, 5.1 c).

    Lines split on ``\\n`` only: the writer emits ``\\n``, and a U+2028,
    U+2029 or U+0085 inside an event value is a character of the event, not
    a line break.
    """
    directory = Path(directory)
    present = directory.is_dir()
    if not present:
        return Log(directory=directory, present=False, files=0, events=(), skipped=0)
    window = days(directory)
    window = [day for day in window if (first is None or day >= first) and (last is None or day <= last)]
    events: list[dict] = []
    skipped = 0
    for day in window:
        path = directory / f"{day.isoformat()}.jsonl"
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise LogUnreadable(path, exc) from exc
        for line in text.split("\n"):  # \n only: str.splitlines cuts at U+2028 et al.
            line = line.strip()
            if not line:
                continue  # a blank line is not an event and not a skip
            try:
                parsed = json.loads(line)
            except (json.JSONDecodeError, ValueError, RecursionError):
                # not JSON, or JSON beyond the parser's depth and digit
                # limits (a 5000-digit number, a too-deep nest): dropped by
                # the reader, uncounted (D2)
                continue
            if not isinstance(parsed, dict) or not is_valid(parsed, EVENT_SCHEMA):
                skipped += 1
                continue
            if parse_time(parsed.get("ts")) <= 0.0:
                skipped += 1
                continue
            events.append(parsed)
    events.sort(key=lambda event: parse_time(event.get("ts")))  # stable
    return Log(
        directory=directory,
        present=True,
        files=len(window),
        events=tuple(events),
        skipped=skipped,
    )
