"""The stuck count that travels (finding D33-15; plan widen/wave-5/
team-handoff.md 3.4).

On one clone the runless streak is compared out of the clocks: a run's
``start`` against a decision's ``settled`` time, and a stage entry's ``at``
against the run's span. On a team those times are written by different
machines, and a clone that took a story over holds none of the earlier
runs' records. So where a clone record exists — one clone has one clock —
the count is read from the unit's closure instead: the checkpoint keeps it
as the closure's ``stuck``, ``{count, run, stages, settled}``, adds one for
a run with no new stage entry and no decision, and sets it to one on
progress or on a settlement. No time is compared, and the count travels
with the unit.
"""

from __future__ import annotations

import hashlib

from .store import root_of

__all__: list[str] = []


def travels(root) -> bool:
    """Whether a clone record exists (D1): the team-era readings — the
    stored stuck count, and ``cycles_open``'s order by kind — answer only
    where one clone has one clock. A record that is there but corrupt
    still exists: its ``StoreCorrupt`` rises to the caller (5.1), named
    with the record's path."""
    from .clone import clone_read

    return clone_read(root_of(root)) is not None


def next_count(root, cycle: str, workflow: str, subject: str, unit: str,
               run: str) -> int:
    """The runless streak by section 7's table, stored as the closure's
    ``stuck`` before it is answered: ``1`` with none stored; one more for
    a new run without progress; the stored count again for the run it was
    stored under (5.2: a kill after the write repeats the answer);
    ``1`` again after a stage entry was stored or a decision of the unit
    was settled since. ``stages`` and ``settled`` are progress marks —
    digests of the ``(stage, state, sha)`` entries and of the settled
    decision ids of the unit — so a stage re-stored at a new sha counts as
    the progress it is (WR-team-handoff-4). ``unit`` names the decision's
    unit, ``subject`` the closure's; they are the same for a story and
    differ on a subjectless frame. A corrupt clone record or closure
    record raises :class:`StoreCorrupt` naming the file (5.1's
    ``c:blind``)."""
    from .cycles import closure_read, closure_update

    root = root_of(root)
    travels(root)  # a corrupt clone record's StoreCorrupt rises here
    closure = closure_read(root, cycle, workflow, subject) or {}
    stored = closure.get("stuck") if isinstance(closure.get("stuck"), dict) else {}
    stages_now = _stages_mark(closure)
    settled_now = _settled_of_unit(root, cycle, unit)
    stored_count = _int_of(stored.get("count"))
    if _progressed(stored, stages_now, settled_now):
        count = 1
    elif not stored_count:
        count = 1
    elif str(stored.get("run", "")) == str(run):
        count = stored_count
    else:
        count = stored_count + 1
    record = {"count": count, "run": str(run),
              "stages": stages_now, "settled": settled_now}

    def mutate(record_of: dict) -> None:
        record_of["stuck"] = dict(record)

    closure_update(root, cycle, workflow, subject, mutate)
    return count


def _progressed(stored: dict, stages_now: str, settled_now: str) -> bool:
    """Whether the unit's mark changed since the stored count was written
    (the table's last rows, and the stage re-stored at a new sha,
    WR-team-handoff-4): the marks are digests, so the judgment is the
    inequality of the marks, never a count of entries."""
    return (str(stored.get("stages", "")) != stages_now
            or str(stored.get("settled", "")) != settled_now)


def _int_of(value) -> int:
    if isinstance(value, int) and not isinstance(value, bool) and value > 0:
        return value
    return 0


def _stages_mark(closure: dict) -> str:
    """A digest of the closure's ``(stage, state, sha)`` entries: the
    progress mark a stage re-stored at a new sha moves, which a count of
    the entries does not (WR-team-handoff-4)."""
    stages = closure.get("stages")
    parts: list[str] = []
    if isinstance(stages, dict):
        for name in sorted(stages):
            entry = stages[name]
            if isinstance(entry, dict):
                parts.append(f"{name}\0{entry.get('state', '')}"
                             f"\0{entry.get('sha', '')}")
            else:
                parts.append(str(entry))
    elif isinstance(stages, list):
        parts.extend(str(one) for one in stages)
    return _digest(parts)


def _settled_of_unit(root, cycle: str, unit: str) -> str:
    """A digest of the settled decision ids of the unit, read through the
    decision store's listing door — the same reading the time-comparison
    makes, marked instead of stamped."""
    from .decisions import decisions_list
    from .story_unit import UNIT_DECISION_KINDS, story_decision_id

    wanted = tuple(filter(None, (story_decision_id(kind, unit)
                                 for kind in UNIT_DECISION_KINDS)))
    settled = sorted(qualified for qualified, record
                     in decisions_list(root, cycle=cycle)
                     if qualified.split("@", 1)[0] in wanted
                     and str(record.get("settled", "") or ""))
    return _digest(settled)


def _digest(parts: list[str]) -> str:
    """The mark's one form: the SHA-256 of the parts joined by NUL, so any
    progress — a new entry, a new state, a new sha, a new settled id —
    changes it and sameness of work leaves it."""
    return hashlib.sha256("\0".join(parts).encode("utf-8")).hexdigest()
