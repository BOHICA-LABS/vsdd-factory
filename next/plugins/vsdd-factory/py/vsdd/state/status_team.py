"""The status section ``team`` and its briefing line (plan team-sync 3.7).

Everything here reads the clone record, the last sync's outcome in it and
the preflight measured with no network call; nothing fetches (the
briefing runs inside a hook's time limit) and nothing writes but the two
repairs. The key's compact JSON is bounded by :data:`SYNC_BYTES` (RS P8,
``status_flags.FLAGS_BYTES``'s twin; neither schema changes).
"""

from __future__ import annotations

import json
from pathlib import Path

from .store import root_of

__all__: list[str] = []

#: The bound of the ``sync`` key's compact JSON (RS P8).
SYNC_BYTES = 1500

_ERROR_CHARS = 200

#: Each list of the record is cut to five, beside a ``<name>_more`` count.
_LISTED = 5

#: The paths the ``sync_aside`` problem names (ORCH-816): the first three.
_ASIDE_LISTED = 3


def _record(root: Path) -> dict | None:
    from .clone import clone_read
    from .store import StoreCorrupt, StoreRefused

    try:
        return clone_read(root)
    except (StoreRefused, StoreCorrupt, OSError, ValueError, TypeError):
        return None


def _record_is_corrupt(root: Path) -> bool:
    """Whether a clone record is there but does not read (5.1 row 1: the
    corrupt record is a problem whose remedy removes it, never a quiet
    ``null`` — finding WR-team-sync-4)."""
    from .clone import clone_read
    from .store import StoreCorrupt

    try:
        clone_read(root_of(root))
    except StoreCorrupt:
        return True
    except Exception:
        return False
    return False


def _cut_lists(record: dict) -> dict:
    """The record's four lists, cut to five (plan team-sync 3.7). They
    live where the schema puts them: ``unpublished`` and ``unknown`` under
    ``sync``, ``aside`` and ``settled`` at the top level (finding
    WR-team-sync-4: everything was read at the top level, so the key's
    lists were always empty)."""
    sync_view = record.get("sync") or {}
    out: dict = {}
    for name, source in (
        ("unpublished", sync_view),
        ("unknown", sync_view),
        ("aside", record),
        ("settled", record),
    ):
        entries = list(source.get(name) or ())
        out[name] = entries[:_LISTED]
        more = len(entries) - _LISTED
        if more > 0:
            out[f"{name}_more"] = more
    return out


def _fit(key: dict) -> dict:
    """Cut ``error`` at 200 characters, then the longest list, until the
    compact JSON is under :data:`SYNC_BYTES` (RS P8)."""
    key["error"] = str(key.get("error", ""))[:_ERROR_CHARS]

    def size() -> int:
        return len(json.dumps(key, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))

    while size() > SYNC_BYTES:
        longest = None
        for name in ("unpublished", "unknown", "aside", "settled"):
            entries = key.get(name) or []
            if entries and (longest is None or len(entries) > len(key.get(longest, []))):
                longest = name
        if longest is None:
            break
        counter = f"{longest}_more"
        key[longest].pop()
        key[counter] = int(key.get(counter, 0)) + 1
    return key


def collect(root, obj: dict) -> dict:
    """The ``sync`` key: ``null`` without a record, else the record's sync
    outcome cut to the section's limits (plan team-sync 3.7). A record
    that does not read is its own problem: the key answers with the state
    ``corrupt`` and the quoted path — the section's only key is ``sync``
    (plan 3.7; finding WR-team-sync-C1-7: the old answer put a second,
    top-level ``corrupt`` key beside it)."""
    base = root_of(root)
    record = _record(base)
    if record is None:
        if _record_is_corrupt(base):
            from .store import state_dir_of

            path = state_dir_of(base) / "local" / "clone.json"
            return {
                "sync": {
                    "state": "corrupt",
                    "error": f"the clone record does not load: '{path}'",
                }
            }
        return {"sync": None}
    sync_view = record.get("sync") or {}
    key = {
        "clone": str(record.get("id", "")),
        "label": str(record.get("label", "")),
        "how": str(record.get("how", "")),
        "state": str(sync_view.get("state", "")),
        "at": str(sync_view.get("at", "")),
        "ahead": int(sync_view.get("ahead", 0) or 0),
        "error": str(sync_view.get("error", "")),
        "remote": str(sync_view.get("remote", "")),
        "newer_plugin": _newer_plugin(record),
    }
    key.update(_cut_lists(record))
    return {"sync": _fit(key)}


def _newer_plugin(record: dict) -> str:
    """The newest ``Plugin:`` trailer this clone has not matched, from the
    record's own sync bookkeeping; ``""`` when none is named."""
    return str(record.get("newer_plugin", "") or "")


def _aside_problem(key: dict) -> dict:
    """The ``sync_aside`` problem (ORCH-816): the paths — the first three
    — beside the count, and a fix line that says what in fact clears an
    entry. Measured on the base (5ab7e497): a fresh entry stands until the
    retention ends, ``vsdd status --fix`` answering ``nothing`` before
    then; past it, the repair removes the kept copy and drops the entry.
    Under another clone's claim (reason ``claim_held_elsewhere``, measured
    by this round's restore test): a kept copy restored by hand is set
    aside again at the next sync while the claim holds, and ``vsdd claim
    take`` — the claim_lost problems' remedy — is the way back."""
    listed = [entry for entry in (key.get("aside") or []) if isinstance(entry, dict)]
    total = len(listed) + int(key.get("aside_more") or 0)
    paths = ", ".join(str(entry.get("path", "")) for entry in listed[:_ASIDE_LISTED])
    text = f"the clone record lists {total} aside entries"
    if paths:
        text = f"{text}: {paths}"
    fix = (
        "an entry stands until the retention ends: vsdd status --fix then "
        "removes the kept copy and drops it; nothing typed there clears a "
        "fresh entry"
    )
    if any(str(entry.get("reason", "")) == "claim_held_elsewhere" for entry in listed):
        fix += (
            "; a copy restored by hand is set aside again while the other "
            "clone's claim holds: vsdd claim take is the way back"
        )
    return {"code": "sync_aside", "text": text, "fix": fix}


def problems(root, obj: dict) -> list[dict]:
    """``sync_<state>`` with the remedy, for every state that is not
    ``synced``; one for each list that holds entries; ``newer_plugin``
    when it is not empty; the corrupt record's removal (plan team-sync
    3.7, findings WR-team-sync-4 and WR-team-sync-C1-7: the corrupt state
    is read out of the ``sync`` key the section answers, and its path is
    quoted)."""
    key = obj.get("sync")
    if isinstance(key, dict) and key.get("state") == "corrupt":
        from .store import state_dir_of

        path = state_dir_of(root_of(root)) / "local" / "clone.json"
        return [
            {
                "code": "sync_corrupt",
                "text": "the clone record does not load",
                "fix": f"remove '{path}', then run /vsdd-factory:status --fix",
            }
        ]
    if not key:
        return []
    out: list[dict] = []
    state = str(key.get("state", ""))
    if state and state != "synced" and state != "never":
        from .sync import remedy as sync_remedy

        fix = sync_remedy(
            {
                "state": state,
                "remote": key.get("remote", ""),
                "head": "",
                "error": key.get("error", ""),
            }
        )
        # ORCH-2066: the record keeps the head the remote lost; for a
        # rewritten state the remedy is asked again with it, so the Fix
        # names that head where the record holds one.
        if state == "rewritten":
            record = _record(root_of(root)) or {}
            head = str((record.get("sync") or {}).get("remote_head", ""))
            if head:
                fix = sync_remedy(
                    {
                        "state": state,
                        "remote": key.get("remote", ""),
                        "head": head,
                        "error": key.get("error", ""),
                    }
                )
        out.append(
            {
                "code": f"sync_{state}",
                "text": (
                    f"the last sync ended {state}"
                    + (f": {key.get('error', '')}" if key.get("error") else "")
                ),
                "fix": fix or "vsdd sync",
            }
        )
    for name in ("unpublished", "unknown", "aside", "settled"):
        if key.get(name):
            if name == "aside":
                out.append(_aside_problem(key))
                continue
            out.append(
                {
                    "code": f"sync_{name}",
                    # The count only: the ids are the records section's
                    # lines, and the settlement publishes at a sync
                    # (WR-team-records-12).
                    "text": f"the clone record lists {len(key[name])} {name} entries",
                    "fix": "vsdd sync" if name == "unpublished" else "vsdd status --fix",
                }
            )
    if key.get("newer_plugin"):
        out.append(
            {
                "code": "newer_plugin",
                "text": f"state written by plugin {key['newer_plugin']}: upgrade this clone",
                "fix": "upgrade the plugin",
            }
        )
    return out


def brief(obj: dict, session_id: str) -> list[tuple[str, str]]:
    """The briefing's team line, slot ``problems`` (plan team-sync 3.7)."""
    _ = session_id
    key = obj.get("sync")
    if not key:
        return []
    line = f"Sync: {key.get('state', 'never')} of clone {key.get('label') or key.get('clone', '')}"
    if key.get("at"):
        line += f" at {key['at']}"
    if key.get("error"):
        line += f": {str(key['error'])[:_ERROR_CHARS]}"
    return [("problems", line)]


def report(obj: dict) -> list[str]:
    """The report's ``Sync:`` line (the section verb's one argument)."""
    key = obj.get("sync")
    if not key:
        return []
    line = f"Sync: {key.get('state', 'never')} ({key.get('how', '')}, {key.get('label', '')})"
    if key.get("error"):
        line += f" — {str(key['error'])[:_ERROR_CHARS]}"
    return [line]


def checks(root, obj, inv) -> list[dict]:
    """The preflight measured with no network call (plan team-sync 3.7):
    a problem for a line that is not ``ok``; nothing with team use off,
    whose push has its own checks already."""
    _ = (obj, inv)
    from ..config import ConfigError, load
    from .preflight import run as run_preflight
    from .sync import team_on

    try:
        cfg = load(root_of(root) / ".factory" / "factory.toml")
    except (ConfigError, OSError, ValueError) as exc:
        return [_problem("preflight", f"the configuration did not load: {exc}")]
    if not team_on(getattr(cfg, "data", cfg)):
        return []
    try:
        report_dict = run_preflight(root, cfg, network=False)
    except Exception as exc:  # one check never takes the report down
        return [_problem("preflight", f"the preflight could not run: {exc}")]
    out: list[dict] = []
    for line in report_dict.get("lines", ()):
        if line.get("status") not in ("ok", "not_asked"):
            out.append(
                _problem(str(line.get("id", "preflight")), str(line.get("message", "")))
            )
    return out


def _problem(code: str, text: str) -> dict:
    return {"code": f"team_{code}", "text": text, "fix": "/vsdd-factory:status --fix"}


# ---------------------------------------------------------------- repairs ---

from .status_fix import Repair  # noqa: E402 - the repair table's row type


def _repair_team_sync(root, obj) -> dict:
    """``team_sync``: the sync of the ``fix`` reason (plan team-sync 3.7)."""
    _ = obj
    from .sync import sync

    result = sync(root_of(root), "fix")
    if result.get("state") == "synced":
        return {"id": "team_sync", "state": "done", "detail": "the sync ended synced", "removed": 0}
    if result.get("state") == "off":
        return {"id": "team_sync", "state": "nothing", "detail": "team use is off", "removed": 0}
    return {
        "id": "team_sync",
        "state": "failed",
        "detail": f"the sync ended {result.get('state')}: {result.get('error', '')}",
        "removed": 0,
    }


def _repair_team_aside(root, obj) -> dict:
    """``team_aside``: a set-aside file past its retention is deleted and
    its entry dropped (5.3, finding WR-team-sync-5). The deletion is
    driven by the record's own entries, never by a walk over folders: an
    entry whose ``kept``, resolved, is a regular file under
    ``.factory/local/aside/`` and whose ``at`` is past
    ``state.retain_runs_days`` loses its file, and the entry goes with it —
    an entry the record still names is protected by that, whatever the
    folder's mtime says."""
    _ = obj
    import os
    import time
    from pathlib import Path as _Path

    from .clone import clone_update, retention_days
    from .store import parse_time, state_dir_of

    state_dir = state_dir_of(root_of(root))
    base = _Path(state_dir) / "local" / "aside"
    record = _record(root_of(root))
    if record is None:
        return {"id": "team_aside", "state": "nothing", "detail": "", "removed": 0}
    horizon = time.time() - retention_days(root_of(root)) * 86400.0
    removed: list[str] = []
    dropped: dict = {}

    def expired(entry: dict) -> bool:
        stamped = parse_time(str(entry.get("at", "")))
        return stamped > 0 and stamped <= horizon

    for name in ("aside", "settled"):
        for entry in list(record.get(name) or []):
            if not (isinstance(entry, dict) and expired(entry)):
                continue
            kept_relative = str(entry.get("kept", ""))
            if not kept_relative:
                continue  # an entry without a file of its own stands
            # ``kept`` is relative to the state directory (as the local step
            # wrote it); resolved, it must be a file under local/aside/ —
            # the containment is a path relation, never a string prefix
            # (finding WR-team-sync-5: ' local/aside2/x' passed the old
            # prefix test and lost its file), so a symlink out of the
            # folder is not ours to delete either.
            resolved = (_Path(state_dir) / kept_relative).resolve()
            if resolved.is_file() and resolved.is_relative_to(base.resolve()):
                try:
                    os.unlink(resolved)
                    removed.append(resolved.name)
                    dropped.setdefault(name, []).append(entry)
                except OSError:
                    continue
            elif not resolved.exists():
                # The file is already gone: the entry has nothing left to
                # name, so it is dropped with no deletion (finding
                # WR-team-sync-5).
                dropped.setdefault(name, []).append(entry)
            else:
                continue  # a kept path outside the aside folder stands
    if not removed and not dropped:
        return {"id": "team_aside", "state": "nothing", "detail": "", "removed": 0}

    gone = {
        "aside": {str(entry.get("kept", "")) for entry in dropped.get("aside", [])},
        "settled": {str(entry.get("kept", "")) for entry in dropped.get("settled", [])},
    }

    def mutate(rec: dict) -> None:
        rec["aside"] = [
            entry for entry in list(rec.get("aside") or [])
            if str(entry.get("kept", "")) not in gone["aside"]
        ]
        rec["settled"] = [
            entry for entry in list(rec.get("settled") or [])
            if str(entry.get("kept", "")) not in gone["settled"]
        ]

    from .store import StoreCorrupt, StoreRefused

    try:
        clone_update(root_of(root), mutate)
    except (StoreRefused, StoreCorrupt, OSError, ValueError, TypeError):
        pass  # the files are gone; the entry prune can wait for the next run
    if not removed:
        # Only ghost entries were dropped: the prune ran, no file was this
        # run's to delete (finding WR-team-sync-5: the early return on
        # `removed` alone left a lone ghost entry in the record forever).
        return {"id": "team_aside", "state": "nothing", "detail": "", "removed": 0}
    return {
        "id": "team_aside",
        "state": "done",
        "detail": "; ".join(removed[:3]),
        "removed": len(removed),
    }


REPAIRS = (
    Repair("team_sync", _repair_team_sync),
    Repair("team_aside", _repair_team_aside),
)
