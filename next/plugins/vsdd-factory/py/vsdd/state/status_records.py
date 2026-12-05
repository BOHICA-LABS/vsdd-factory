"""The status section ``records`` (plan widen/wave-5/team-records.md 3.4).

The settlements of the decisions: what this clone has settled and the
remote does not hold yet, what the sync set aside because another clone's
settlement stood first, and the kinds whose order has two heads (T-SETTLE,
T-ORDER). Everything reads the mounted state and the clone record with no
fetch; nothing writes. The key's compact JSON is bounded by
:data:`RECORDS_BYTES`, cut under the ``settlements_more`` convention of the
wave's one schema editor; with team use off only the order answers.

One line per settlement (WR-team-records-12): the section's
:func:`problems` is the one rendering — each problem names its settlement
and the remedy — and the briefing carries it once through the report's
``Problem:`` lines; :func:`brief` adds nothing of its own.
"""

from __future__ import annotations

import json

from .store import StoreError, root_of

__all__: list[str] = []

#: The bound of the ``settlements`` key's compact JSON.
RECORDS_BYTES = 1_000

#: How many entries of each list are shown before the ``_more`` counters.
_LISTED = 5


def _decisions_of_aside(aside) -> list[dict]:
    """The aside entries that set a decision record aside, oldest last: the
    sync's aside writer marks a set-aside decision record
    ``decision_settled_first`` (WR-team-records-14)."""
    out: list[dict] = []
    for entry in aside or ():
        if not isinstance(entry, dict):
            continue
        if str(entry.get("reason", "")) != "decision_settled_first":
            continue
        ident = _qualified_of_path(str(entry.get("path", "")))
        if ident:
            record = dict(entry)
            record["id"] = ident
            out.append(record)
    return out


def qualified_of_path(path: str) -> str:
    """The qualified decision id of a record path in the mount,
    ``cycles/<cycle>/decisions/<bare>.json``; ``""`` for anything else. The
    one reader of the shape, shared with the sync's aside writer
    (WR-team-records-14)."""
    parts = path.split("/")
    if len(parts) != 4 or parts[0] != "cycles" or parts[2] != "decisions":
        return ""
    bare = parts[3]
    if not bare.endswith(".json"):
        return ""
    return f"{bare[:-len('.json')]}@{parts[1]}"


# The private spelling the section's own readers use.
_qualified_of_path = qualified_of_path


def _clone_record(base):
    """The clone record, ``None`` when team use is off or the record cannot
    be read — the doors' own faults (StoreCorrupt among them) named, never
    a broad swallow (WR-team-records-13)."""
    from .claims import team_on

    if not team_on(base):
        return None
    from .clone import clone_read

    try:
        return clone_read(base)
    except (StoreError, OSError, ValueError, TypeError):
        return None


def collect(root, obj: dict) -> dict:
    """The ``settlements`` key: ``unpublished`` (the ids the remote does not
    hold yet, T-SETTLE), ``set_aside`` (the settlements the sync set aside
    because another clone's stood first) and ``order`` (the kinds with two
    records at the greatest place, T-ORDER), each cut to
    :data:`_LISTED` entries beside the ``_more`` counters, the whole key
    under :data:`RECORDS_BYTES`. The order answers with team use off too:
    the links are written always (D5)."""
    _ = obj
    base = root_of(root)
    record = _clone_record(base)
    key: dict = {"unpublished": [], "set_aside": [], "order": []}
    if record is not None:
        listed = [str(one) for one in ((record.get("sync") or {}).get("unpublished") or ())]
        key["unpublished"] = listed[:_LISTED]
        key["unpublished_more"] = max(len(listed) - _LISTED, 0)
        asides = _decisions_of_aside(record.get("aside"))
        key["set_aside"] = [
            {"id": entry["id"], "at": str(entry.get("at", ""))} for entry in asides
        ][:_LISTED]
        key["set_aside_more"] = max(len(asides) - _LISTED, 0)
    key["order"] = _order_rows(base)[:_LISTED]
    return {"settlements": _fit(key)}


def _order_rows(base) -> list[dict]:
    """One row a kind whose order has two heads (T-ORDER, D4) — the store's
    :func:`vsdd.state.decisions.order_problem` read, not retyped
    (WR-team-records-13)."""
    from .decisions import decisions_list, order_problem

    by_kind: dict[str, list[tuple[str, dict]]] = {}
    for qualified, record in decisions_list(base):
        by_kind.setdefault(str(record.get("kind", "")), []).append((qualified, record))
    rows: list[dict] = []
    for kind in sorted(by_kind):
        ids = order_problem(base, kind)
        if ids:
            rows.append({"kind": kind, "ids": ids})
    return rows


def _fit(key: dict) -> dict:
    """Cut the longest list until the compact JSON is under
    :data:`RECORDS_BYTES`, counting beside ``<name>_more``."""
    def size() -> int:
        return len(json.dumps(key, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))

    while size() > RECORDS_BYTES:
        longest, shown = None, -1
        for name in ("unpublished", "set_aside", "order"):
            count = len(key.get(name) or [])
            if count > shown:
                longest, shown = name, count
        if longest is None or shown == 0:
            break
        key[longest].pop()
        key[f"{longest}_more"] = int(key.get(f"{longest}_more", 0)) + 1
    return key


def problems(root, obj: dict) -> list[dict]:
    """``decision_unpublished`` (a settlement the remote does not hold yet);
    ``decision_settled_first`` (of an aside entry: who stands, and both
    choices); ``decision_order`` (T-ORDER's two heads). The section's one
    rendering: a settlement is told here and nowhere again
    (WR-team-records-12)."""
    _ = obj
    base = root_of(root)
    out: list[dict] = []
    record = _clone_record(base)
    if record is not None:
        state = str((record.get("sync") or {}).get("state", "") or "")
        for entry in _decisions_of_aside(record.get("aside"))[:_LISTED]:
            problem = _settled_first(base, entry, state)
            if problem is not None:
                out.append(problem)
        listed = (record.get("sync") or {}).get("unpublished") or ()
        for qualified in [str(one) for one in listed][:_LISTED]:
            out.append(_unpublished(qualified, state))
    for row in _order_rows(base):
        out.append(
            {
                "code": "decision_order",
                "text": f"{row['kind']}: two decisions share the newest place: "
                + ", ".join(row["ids"]),
                "fix": "/vsdd-factory:status",
            }
        )
    return out


def _unpublished(qualified: str, state: str) -> dict:
    from .decisions import UNPUBLISHED_MESSAGE

    return {
        "code": "decision_unpublished",
        "text": UNPUBLISHED_MESSAGE.format(id=qualified, state=state),
        "fix": "vsdd sync",
    }


def _settled_first(base, entry: dict, state: str) -> dict | None:
    """The ``decision_settled_first`` problem of one aside entry: the id,
    who settled the standing record and on which clone, and both choices —
    the standing one, and this clone's from the kept file (T-SETTLE).
    ``None`` for an entry whose records cannot be read."""
    from .store import read_record, state_dir_of

    ident = str(entry.get("id", ""))
    standing = read_record(root_of(base) / ".factory" / str(entry.get("path", "")))
    if standing is None:
        return None
    who = str(standing.get("settled_by_person", "") or standing.get("settled_by", ""))
    clone = str(standing.get("settled_on", "") or "")
    theirs = str(standing.get("choice", "") or "")
    kept_path = str(entry.get("kept", ""))
    mine = ""
    if kept_path:
        try:
            kept = read_record(state_dir_of(base) / kept_path)
        except (StoreError, OSError, ValueError, TypeError):
            kept = None
        if kept is not None:
            mine = str(kept.get("choice", "") or "")
    return {
        "code": "decision_settled_first",
        "text": (
            f"{ident} was settled first by {who or 'another clone'}"
            + (f" on clone {clone}" if clone else "")
            + f"; the remote holds {theirs or 'no choice'}, this clone typed "
            + (mine or "no choice")
            + f". It is being set aside ({state or 'the sync sets it aside'})"
        ),
        "fix": "vsdd sync",
    }


def brief(obj: dict, session_id: str) -> list[tuple[str, str]]:
    """Nothing of its own (WR-team-records-12): every settlement the section
    reports is one :func:`problems` line, and the report's ``Problem:``
    lines render it once. A ``brief`` here would tell one settlement
    twice."""
    _ = obj, session_id
    return []
