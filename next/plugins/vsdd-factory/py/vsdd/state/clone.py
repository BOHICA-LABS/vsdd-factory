"""The clone record (record:clone; ``.factory/local/clone.json``).

The one record that says which clone this is. It never leaves the clone, so
nothing here is read from a tracked file: the record lives under
``local/`` and is written compact like every store there. One writer at a
time holds ``flush.lock`` for the read-judge-write of :func:`clone_new`
(plan 5.2); the cap is the record's own (``CLONE_CAP``).

A new record always starts ``sync.state`` at ``"never"`` (``SYNC_NEVER``):
no sync has run, so there is no outcome to report and no head to name but
the one the mount took in when the record was made.
"""

from __future__ import annotations

import os
import re
import secrets
import unicodedata
from pathlib import Path

from .digests import COMMIT_ID_RE
from .store import (
    StoreCorrupt,
    StoreRefused,
    _encoded,
    locked,
    now,
    parse_time,
    read_record,
    root_of,
    state_dir_of,
    write_record,
)

__all__: list[str] = []

#: The byte cap of the record (record:clone, "Cap and lifetime").
CLONE_CAP = 8000

#: The values of ``how``; ``joined`` is the one this module's writers make.
HOWS = ("switched", "joined", "remade")

#: ``sync.state`` of a record ``vsdd init`` wrote, until the first sync ends.
SYNC_NEVER = "never"

#: Where the record lives, under ``.factory/local/``.
NAME = "clone.json"

_LOCK_NAME = "flush.lock"
_LOCK_WAIT = 5.0

_ID_RE = re.compile(r"^[0-9a-f]{16}$")


def _path_of(project) -> Path:
    return state_dir_of(project) / "local" / NAME


def clean_label(text: str) -> str:
    """``text`` stripped, 1 to 40 characters, no control character and no
    line separator; else :class:`StoreRefused` ``bad_label`` (plan 3.2)."""
    if not isinstance(text, str):
        raise StoreRefused("bad_label", f"a label is a string, not {type(text).__name__}")
    stripped = text.strip()
    if not 1 <= len(stripped) <= 40:
        raise StoreRefused("bad_label", "a label is 1 to 40 characters")
    for char in stripped:
        if unicodedata.category(char) in ("Cc", "Zl", "Zp"):
            raise StoreRefused("bad_label", "a label holds no control character")
    return stripped


def default_label() -> str:
    """The host name, cleaned and cut to 40; ``"clone"`` when that fails."""
    raw = os.uname().nodename.strip()[:40]
    try:
        return clean_label(raw)
    except StoreRefused:
        return "clone"


def clone_read(project) -> dict | None:
    """The clone record; ``None`` when there is none.

    A file that does not parse, fails the shipped ``clone`` schema, or whose
    ``id`` is not sixteen lowercase hex digits raises
    :class:`StoreCorrupt` naming the path (plan 3.2).
    """
    path = _path_of(project)
    record = read_record(path, schema="clone")
    if record is None:
        return None
    if not _ID_RE.fullmatch(str(record.get("id", ""))):
        raise StoreCorrupt("corrupt", f"{path}: the id is not sixteen hex characters")
    return record


def clone_new(project, *, how: str, label: str, remote_head: str) -> dict:
    """Write the first record of this clone, under ``flush.lock``.

    Refuses a record that is already there (``clone_exists``: the record is
    made once; updating it is the sync's), a ``how`` outside ``HOWS`', a
    label that :func:`clean_label` refuses, a ``remote_head`` that is not 40
    or 64 hex digits, and over the cap — every one before any byte moves,
    with the old file, when there is one, unchanged.
    """
    if how not in HOWS:
        raise StoreRefused("bad_how", f"how is one of {', '.join(HOWS)}: {how!r}")
    clean = clean_label(label)
    head = str(remote_head)
    if not COMMIT_ID_RE.fullmatch(head):  # the one commit-id grammar (finding WR-team-core-14)
        raise StoreRefused("bad_head", f"remote_head is 40 or 64 hex digits: {head!r}")
    path = _path_of(project)
    root = root_of(project)
    with locked(root, _LOCK_NAME, wait=_LOCK_WAIT):
        if path.is_file():
            raise StoreRefused("clone_exists", f"{path} is there; the record is made once")
        record = {
            "schema": 1,
            "id": secrets.token_hex(8),
            "label": clean,
            "created": now(),
            "how": how,
            "sync": {
                "state": SYNC_NEVER,
                "at": now(),
                "remote_head": head,
                "ahead": 0,
                "unpublished": [],
                "unknown": [],
                "error": "",
            },
            "aside": [],
            "settled": [],
        }
        try:
            write_record(path, record, cap=CLONE_CAP, schema="clone")
        except StoreRefused as exc:
            if exc.code == "over_cap":
                raise StoreRefused(
                    "over_cap", f"{path.name} would exceed the cap of {CLONE_CAP} bytes"
                ) from exc
            raise
        written = read_record(path, schema="clone")
    if written is None:  # pragma: no cover - os.replace wrote and vanished
        raise StoreCorrupt("corrupt", f"{path}: vanished after the write")
    return written


#: The retention's fallback (state.retain_runs_days' own default).
_RETENTION_DAYS_FALLBACK = 30


def _retention_days(root) -> int:
    """``state.retain_runs_days`` of the project's configuration — the
    retention the aside and settled entries are pruned by (record:clone)."""
    try:
        from ..config import load as load_config

        data = load_config(root_of(root) / ".factory" / "factory.toml").data
        state = (data.get("state") or {}) if isinstance(data, dict) else {}
        return int(state.get("retain_runs_days") or _RETENTION_DAYS_FALLBACK)
    except Exception:  # a configuration that does not load keeps the default
        return _RETENTION_DAYS_FALLBACK


#: The public name the aside repair reads (finding WR-team-sync-5): one
#: retention, the record pruning's own.
retention_days = _retention_days


def _over_cap_refused(size: int) -> StoreRefused:
    return StoreRefused(
        "over_cap",
        f"{NAME} is {size} bytes, over the cap of {CLONE_CAP}: delete what you have "
        "dealt with under .factory/local/aside/, then /vsdd-factory:status --fix",
    )


def clone_update(project, mutate, *, now=None) -> dict:
    """Read the clone record, call ``mutate(record)``, and write it back
    under ``flush.lock`` (plan team-sync 3.4; record:clone).

    When the mutated record would pass ``CLONE_CAP``, entries of ``aside``
    and ``settled`` past ``state.retain_runs_days`` go first, the oldest of
    the two lists together; the write is refused ``over_cap`` when none can
    go. Raises ``StoreRefused`` ``no_record`` when there is no record — the
    record is made once, by :func:`clone_new`. ``now`` is the epoch second
    the pruning is measured at; the clock's own, when it is left out. The
    written record is answered.
    """
    import time

    root = root_of(project)
    path = _path_of(project)
    with locked(root, _LOCK_NAME, wait=_LOCK_WAIT):
        record = clone_read(root)
        if record is None:
            raise StoreRefused(
                "no_record", f"{path} is not there: run /vsdd-factory:status --fix"
            )
        mutate(record)
        horizon = (float(now) if now is not None else time.time()) - (
            _retention_days(root) * 86400.0
        )

        def droppable(key: str) -> list[tuple[float, int]]:
            entries = record.get(key)
            if not isinstance(entries, list):
                return []
            stamps = [
                (parse_time(str(entry.get("at", ""))) if isinstance(entry, dict) else 0.0,
                 position)
                for position, entry in enumerate(entries)
            ]
            aged = [(stamp, pos) for stamp, pos in stamps if stamp <= horizon]
            aged.sort()
            return aged

        while True:
            data = _encoded(record, compact=True)
            if len(data) <= CLONE_CAP:
                break
            candidates = [("aside", *pair) for pair in droppable("aside")] + [
                ("settled", *pair) for pair in droppable("settled")
            ]
            if not candidates:
                raise _over_cap_refused(len(data))
            key, _stamp, position = min(candidates, key=lambda pair: pair[1])
            del record[key][position]
        try:
            write_record(path, record, cap=CLONE_CAP, schema="clone")
        except StoreRefused as exc:
            if exc.code == "over_cap":
                raise _over_cap_refused(len(_encoded(record, compact=True))) from exc
            raise
        written = read_record(path, schema="clone")
    if written is None:  # pragma: no cover - os.replace wrote and vanished
        raise StoreCorrupt("corrupt", f"{path}: vanished after the write")
    return written


