"""The status section ``hand`` and its briefing line (plan
widen/wave-6/hand-commits-1.md 3.5; [[table:team-delivery-checks]],
T-NOTICE).

Everything here reads the survey's last notice,
:data:`vsdd.state.handcommits.HAND_EVIDENCE`'s ``noticed.json``; ``vsdd
status`` reads its record, never git (D6), and writes nothing (5.2). The
section's key is ``hand_commits``: ``null`` with no record, else the
record less its ``commits``, five authors at most. A record that does not
read is ``null``, and the problem ``hand_unmeasured`` names it (5.1
row 6) — the next survey writes the record whole again.
"""

from __future__ import annotations

from .store import root_of

__all__: list[str] = []

#: Each map of the record is cut to five, beside a ``<name>_more`` count
#: (the section verb's list rule).
_LISTED = 5

_ERROR_CHARS = 200


def _record(root):
    """The notice as this section reads it: ``None`` when absent, corrupt
    or of another shape (5.1)."""
    from . import handcommits as HC
    from .store import StoreCorrupt

    try:
        record = HC.noticed(root)
    except (StoreCorrupt, OSError, ValueError):
        return None
    if not isinstance(record, dict):
        return None
    return record


def collect(root, obj: dict) -> dict:
    """The ``hand_commits`` key (3.5): ``None`` with no record, else the
    record less ``commits``, five authors."""
    record = _record(root_of(root))
    if record is None:
        return {"hand_commits": None}
    key = {
        name: record.get(name)
        for name in ("schema", "at", "cycle", "branch", "start", "head",
                     "state", "error", "count")
    }
    authors = record.get("authors")
    if isinstance(authors, dict):
        ranked = sorted(((str(one), authors[one]) for one in authors),
                        key=lambda pair: (-_count(pair[1]), pair[0]))
        key["authors"] = dict(ranked[:_LISTED])
        more = len(ranked) - _LISTED
        if more > 0:
            key["authors_more"] = more
    else:
        key["authors"] = {}
    key["error"] = str(key.get("error", "") or "")[:_ERROR_CHARS]
    return {"hand_commits": key}


def problems(root, obj: dict) -> list:
    """``hand_unmeasured`` — the record's error — for any state but
    ``listed`` and ``off`` (3.5, 5.1); the remedy is a fresh survey, which
    writes the record anew. A record that is there but does not read (5.1
    row 6: ``noticed.json`` not JSON) is the problem too, its own words."""
    key = obj.get("hand_commits")
    if not isinstance(key, dict):
        return _corrupt_problem(root)
    state = str(key.get("state", "") or "")
    if state in ("listed", "off", ""):
        return []
    error = str(key.get("error", "") or "")
    return [{
        "code": "hand_unmeasured",
        "text": error or f"the hand commits are {state}",
        "fix": "run a survey",
    }]


def _corrupt_problem(root) -> list:
    """The problem of a record present but unreadable (5.1 row 6): the
    file exists and the store cannot read it. A missing file is no
    problem: there is no survey yet."""
    from . import handcommits as HC
    from .store import StoreCorrupt

    path = HC.notice_path(root_of(root))
    if not path.is_file():
        return []
    try:
        HC.noticed(root_of(root))
    except (StoreCorrupt, OSError, ValueError):
        return [{
            "code": "hand_unmeasured",
            "text": "the survey's hand-commit notice cannot be read",
            "fix": "run a survey",
        }]
    return []


def brief(obj: dict, session_id: str) -> list:
    """The briefing's hand-commit line, slot ``notes``: one line for a
    measured, listed count over 0 (3.5, T6) — never beside an
    ``unreachable`` or ``unmeasured`` problem, whose count is not this
    clone's to speak of."""
    _ = session_id
    key = obj.get("hand_commits")
    if not isinstance(key, dict):
        return []
    if str(key.get("state", "") or "") != "listed":
        return []
    count = key.get("count")
    if not isinstance(count, int) or count <= 0:
        return []
    branch = str(key.get("branch", "") or "")
    start = str(key.get("start", "") or "")
    authors = key.get("authors")
    counted = ""
    if isinstance(authors, dict) and authors:
        counted = " (" + ", ".join(
            f"{name} {_count(authors[name])}" for name in authors
        ) + ")"
    return [("notes",
             f"Hand commits: {count} on {branch} since {start[:12]}{counted}")]


def _count(value) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0
