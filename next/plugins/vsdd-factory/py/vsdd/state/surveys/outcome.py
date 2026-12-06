"""What a frame run's records say of the unit: the blocked decision and the
runless streak (plan survey-plan.md 3.2, ``FR/outcome.py``).

The count is the rule of :func:`vsdd.state.unit_outcome.failed_runs` over
the frame's run set — the runs of this workflow whose subject is the unit,
newest last, broken at the first run in whose time a stored stage entry has
its ``at``. Folding the two implementations is SP-F2, close-out's.
"""

from __future__ import annotations

from ..store import root_of

__all__: list[str] = []  # the facade lists only state-api names


def assess(root, frame, cycle: str, unit: str, *, run: str, now: str,
           subject: str | None = None) -> dict:
    """``{decision, stuck}``: ``decision`` the row to open as
    ``{kind, unit, detail}``, or ``None``; ``stuck`` the runless count.
    A run that adds a stage is progress: the count is 0, as the story
    rule counts it (``unit_outcome.assess``). ``unit`` only names the
    decision; the records, closure and runs are read under ``subject`` —
    the run subject, which is ``""`` for a subjectless run (D7;
    WR-survey-plan-C1-2). Without a ``subject``, a locking frame reads
    under ``""`` and a lock-free one under the unit."""
    root = root_of(root)
    from ..cycles import closure_read
    from ..steps import steps_list
    from ..unit_outcome import blocked_row

    subject = ("" if frame.lock else unit) if subject is None else subject
    records = _records(root, frame, subject, run, steps_list)
    row = blocked_row(records)
    if row is not None:
        kind, reason, summary, detail = row
        return {
            "decision": {
                "kind": kind,
                "unit": unit,
                "detail": {
                    "id": f"{kind}.{unit}",
                    "reason": reason,
                    "summary": summary or f"step: {detail}",
                    "detail": detail,
                },
            },
            "stuck": 0,
        }
    stored = {
        name
        for name, entry in ((closure_read(root, cycle, frame.workflow, subject)
                             or {}).get("stages") or {}).items()
        if isinstance(entry, dict) and entry.get("state", "") == "done"
    }
    measured = _final_done(root, run, steps_list)
    progress = any(name not in stored for name in measured)
    count = 0 if progress else failed_runs(root, frame, cycle, unit, run, now,
                                           subject=subject)
    if count >= _stuck_limit(root):
        return {
            "decision": {
                "kind": "blocked",
                "unit": unit,
                "detail": {
                    "id": f"blocked.{unit}",
                    "reason": "stuck",
                    "summary": f"{count} runs without a stage entry and without a decision",
                    "detail": f"the {unit} unit is at {count} runs without progress",
                },
            },
            "stuck": count,
        }
    return {"decision": None, "stuck": count}


def failed_runs(root, frame, cycle: str, unit: str, run: str, now: str,
                subject: str | None = None) -> int:
    """The runless streak, by the rule of ``unit_outcome.failed_runs`` over
    the frame's run set — this cycle's runs (T20 ties the two). The
    lookups run under ``subject`` (the run subject, as :func:`assess`).
    Where a clone record exists the stored count answers instead (D33-15)."""
    root = root_of(root)
    from ..stuck import next_count, travels

    if travels(root):
        subject = ("" if frame.lock else unit) if subject is None else subject
        return next_count(root, cycle, frame.workflow, subject, unit, run)
    from ..cycles import closure_read
    from ..decisions import decisions_list
    from ..runs import run_read, runs_list

    if subject is None:
        subject = "" if frame.lock else unit
    newest_settled = ""
    from ..story_unit import UNIT_DECISION_KINDS, story_decision_id

    # A merge decision of a unit that is no story — release's
    # ``merge.back@<c>``, the maintain run's ``merge.maintain`` — is left
    # alone by the restart reading too (ORCH-43, wave-4 ORDER.md 9.3).
    wanted = tuple(filter(None, (story_decision_id(kind, unit)
                                 for kind in UNIT_DECISION_KINDS)))
    for qualified, record in decisions_list(root, cycle=cycle):
        if qualified.split("@", 1)[0] not in wanted:
            continue
        settled = str(record.get("settled", "") or "")
        if settled > newest_settled:
            newest_settled = settled
    stamps = _entry_stamps_frame(
        closure_read(root, cycle, frame.workflow, subject) or {}
    )
    candidates = [
        record
        for record in runs_list(root, workflow=frame.workflow, subject=subject)
        if str(record.get("cycle", "")) == cycle
        and (not newest_settled or str(record.get("start", "")) > newest_settled)
    ]
    if all(record.get("id", "") != run for record in candidates):
        mine = run_read(root, run)
        if mine is not None:
            candidates.append(mine)
    candidates.sort(key=lambda record: (record.get("start", ""), record.get("id", "")))
    count = 0
    for record in reversed(candidates):
        start = str(record.get("start", ""))
        end = str(record.get("ended", "") or "") or now
        if any(start <= stamp <= end for stamp in stamps):
            break
        count += 1
    return count


def _final_done(root, run_id: str, steps_list) -> set[str]:
    """The stage names this run's final done records mark (D1)."""
    from .done import final_stages

    return set(final_stages(root, run_id, steps_list))


def _records(root, frame, subject: str, run: str, steps_list) -> list[dict]:
    """The run's step records, in stored order, under the run subject."""
    return steps_list(root, run, workflow=frame.workflow, subject=subject)


def _entry_stamps_frame(closure: dict) -> list[str]:
    """Every ``at`` of the unit closure's stored stage entries."""
    stamps = []
    for entry in (closure.get("stages") or {}).values():
        if isinstance(entry, dict) and entry.get("at"):
            stamps.append(str(entry["at"]))
    return sorted(stamps)


def _stuck_limit(root) -> int:
    """``limits.failed_runs_before_stuck`` (2 by default)."""
    from ..unit_outcome import stuck_limit

    return stuck_limit(root)
