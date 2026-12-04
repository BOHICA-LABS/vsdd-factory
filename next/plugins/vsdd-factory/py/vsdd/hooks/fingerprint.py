"""The configuration fingerprint ([[record:config-fingerprint]]).

At every ``SessionStart`` the runner compares each gate-bearing top-level
section of the project's ``factory.toml`` with the session before it, and
announces a change once (plan 3.2; decisions D1 to D4). The record lives at
``<state>/local/hooks/config-fingerprint.json``; it is written only after the
announcement is printed, so a killed start never loses a change (D2), and
only under the ``fingerprint.lock`` with the on-disk record still the one
that was compared (5.2).

The digests come from the file's parsed TOML, not the loaded configuration: a
section is fingerprinted before the loader knows it, and a changed plugin
default, a comment, spacing or key order is no change (D1). A digest is the
SHA-256 hex of the section's canonical JSON; the empty string stands for an
absent section.
"""

from __future__ import annotations

import hashlib
import json
import os
import tomllib
from dataclasses import dataclass
from pathlib import Path

from .. import project as _project
from ..state import store as _store

__all__ = ["SECTIONS", "NOT_FINGERPRINTED", "RECORD", "LOCK", "CAP", "Check", "check", "commit",
           "digests"]

#: The fingerprinted sections (D4): the spec's fourteen, ``[team]`` (D33),
#: ``[flags]`` (FC-1), ``[coverage]``, ``[perf]`` (CS-F2) and ``[repo]``
#: (hub-state: a member's override changes the configuration the rules read).
SECTIONS: tuple[str, ...] = (
    "hooks",
    "commands",
    "paths",
    "branches",
    "delivery",
    "convergence",
    "holdout",
    "mutation",
    "limits",
    "component",
    "stops",
    "release",
    "spikes",
    "caps",
    "team",
    "flags",
    "coverage",
    "perf",
    "repo",
)

#: The top-level sections no digest is taken of, in this order and SECTIONS'
#: together covering every top-level name of the configuration schema.
NOT_FINGERPRINTED: tuple[str, ...] = (
    "schema",
    "project",
    "evidence",
    "notify",
    "discover",
    "maintain",
    "reference",
    "state",
)

RECORD = "config-fingerprint.json"
LOCK = "fingerprint.lock"
SCHEMA = "config-fingerprint"
CAP = 8192

_states = ("first", "same", "changed", "unreadable", "record_corrupt", "error")


@dataclass(frozen=True)
class Check:
    """One comparison (plan 3.1's table). ``state`` is one of :data:`_states`
    by way of the paths of :func:`check`; ``changed`` names the sections that
    differ, in :data:`SECTIONS` order; ``digests`` holds the current digests
    (``None`` when they could not be taken); ``previous`` is the record the
    comparison read, when it read one; ``error`` says what could not be
    read."""

    state: str
    changed: tuple[str, ...]
    digests: dict[str, str] | None
    previous: dict | None
    error: str


def _result(state: str, *, changed=(), digests=None, previous=None, error: str = "") -> Check:
    return Check(state=state, changed=tuple(changed), digests=digests, previous=previous,
                 error=error)


def digests(text: str) -> dict[str, str]:
    """The digests of one ``factory.toml`` text: every name of
    :data:`SECTIONS`, ``""`` for an absent section. Raises
    :class:`tomllib.TOMLDecodeError` for a text that is not TOML."""
    data = tomllib.loads(text)
    return {name: _digest(data[name]) if name in data else "" for name in SECTIONS}


def _digest(value) -> str:
    text = json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=_isoformat
    )
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _isoformat(value):
    """A TOML date, time or date-time, the one unserializable shape ``tomllib``
    yields, through its ISO form."""
    return value.isoformat()


def check(project) -> Check:
    """Compare the configuration with the record; read only, never raises."""
    try:
        return _check(project)
    except Exception as exc:  # 5.1's one broad except: said, exit 0, never silent
        return _result("error", error=f"{type(exc).__name__}: {exc}")


def _check(project) -> Check:
    state_dir = Path(getattr(project, "state_dir", Path(project.root) / ".factory"))
    factory = state_dir / _project.CONFIG_NAME
    try:
        text = factory.read_text(encoding="utf-8")
        current = digests(text)
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        # The invalid-configuration notice covers the same fault in the same
        # output; the record is kept (5.1: record kept).
        return _result("unreadable", error=f"cannot fingerprint {factory}: {exc}")

    record_path = _record_path(project)
    if not _under_state(project, record_path):
        return _result(
            "record_corrupt",
            digests=current,
            previous=None,
            error=f"{record_path} is not under the state directory",
        )
    try:
        record = _store.read_record(record_path, SCHEMA)
    except _store.StoreCorrupt as exc:
        return _result("record_corrupt", digests=current, previous=None, error=str(exc))

    if record is None:
        return _result("first", digests=current, previous=None)
    return _compare(record, current)


def _compare(record: dict, current: dict[str, str]) -> Check:
    held = record.get("sections")
    held = held if isinstance(held, dict) else {}
    changed = [name for name in SECTIONS if name in held and held.get(name) != current[name]]
    if changed:
        return _result("changed", changed=changed, digests=current, previous=record)
    if any(name not in held for name in SECTIONS):
        # The record lacks a name and the rest are equal: the first session
        # that knows a section the record does not (D4's later unit).
        return _result("first", digests=current, previous=record)
    return _result("same", digests=current, previous=record)


def commit(project, result: Check, session_id: str) -> bool:
    """Write the record for ``first``, ``changed`` and ``record_corrupt``,
    never outside the state directory; ``True`` when the record stands (a
    no-op state included), ``False`` on a busy lock, a record that moved, a
    schema refusal or a filesystem fault. Never raises."""
    if result.state not in ("first", "changed", "record_corrupt"):
        return True
    record_path = _record_path(project)
    try:
        with _store.locked(project, LOCK, wait=1.0):
            if not _under_state(project, record_path):
                return False  # 5.3: the proof fails and nothing is written
            if not _disk_matches(record_path, result):
                return False  # the record moved since check read it (5.2)
            record = {
                "v": 1,
                "ts": _store.now(),
                "session_id": session_id or "unknown",
                "sections": dict(result.digests or {}),
            }
            _store.write_record(record_path, record, cap=CAP, schema=SCHEMA)
            return True
    except (_store.StoreBusy, _store.StoreRefused, OSError):
        return False


def _disk_matches(record_path: Path, result: Check) -> bool:
    """Whether the record on disk is still what ``check`` compared: the very
    record, or its absence. ``check`` puts the record it read in ``previous``
    on every path that reads one — ``None`` only when no record stood — so
    the comparison is one for every state; ``first`` covers the upgrade case
    (WR-hook-core-1) where ``previous`` is a record that lacks a name of
    :data:`SECTIONS`."""
    try:
        current = _store.read_record(record_path, SCHEMA)
    except _store.StoreCorrupt:
        return result.state == "record_corrupt"
    return current == result.previous


def _record_path(project) -> Path:
    return Path(project.hooks_dir) / RECORD


def _under_state(project, record_path: Path) -> bool:
    """5.3: the record's resolved parent lies under the resolved state
    directory — a ``hooks`` directory symlinked elsewhere writes nothing."""
    try:
        state = os.path.realpath(str(project.state_dir))
        parent = os.path.realpath(str(record_path.parent))
        return os.path.commonpath([state, parent]) == state
    except (ValueError, OSError):
        return False
