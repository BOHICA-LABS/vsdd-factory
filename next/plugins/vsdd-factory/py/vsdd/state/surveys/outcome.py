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
    rule counts it (``unit_outcome.assess``) — and a run whose child holds
    an open decision or whose child's delivery awaits a merge is not
    counted, as the story's rule spares it (ORCH-600), on the feature frame
    of a fast route and on the verify frame alone; a child's own stage
    entry bounds the count on those frames, as the frame's entry bounds it
    (ORCH-665). On the feature frame a child whose own rule would open a
    decision is the frame's stop: a specification gap opens the frame's
    ``blocked`` decision at the first run and the naming lines ride the
    detail's ``review`` list (ORCH-611, ORCH-620), any other kind at the
    stuck rule. ``unit`` only names the decision; the records, closure and
    runs are read under ``subject`` —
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
    if row is None and frame.workflow == "feature":
        # ORCH-764: where row 2's reader answered nothing, the feature frame
        # of a fast route is asked of its child's red-gate stop itself — one
        # stop, one decision, the frame's, at the first run (ORCH-600's rule
        # has every other stop of a child so). The verify frame is not in
        # this entry.
        stop = _child_red_gate_stop(root, frame, run)
        if stop is not None:
            summary, detail = stop
            return {
                "decision": {
                    "kind": "blocked",
                    "unit": unit,
                    "detail": {
                        "id": f"blocked.{unit}",
                        "reason": "stuck",
                        "summary": summary,
                        "detail": detail,
                        "child": True,  # ORCH-1017: a child's stop; the
                    },                  # builder keeps the frame's loop lines out
                },
                "stuck": 0,
            }
        # ORCH-611 and ORCH-620: beside the red gate, a child story whose
        # own rule answers a specification gap of its own is the frame's
        # stop at the first run too (a second run of the same child finds
        # the same gap); the frame's decision names every stopped child —
        # a fast run's batch runs in parallel, so two children of one run
        # can both stop (C1-1) — and says the ruled way out: 1.0 keeps
        # amendments out of a fast-route cycle. A child whose rule answers
        # another kind keeps the stuck rule's moment and gains the naming
        # lines there, in the stuck branch below.
        stopped = _child_own_stop(root, cycle, run)
        gap = next(((story, theirs) for story, theirs in stopped
                    if theirs.get("kind") == "spec-gap"), None)
        if gap is not None:
            story, theirs = gap
            return {
                "decision": {
                    "kind": "blocked",
                    "unit": unit,
                    "detail": {
                        "id": f"blocked.{unit}",
                        "reason": "stuck",
                        "summary": f"story {story}: {theirs.get('summary', '')}",
                        "detail": f"story {story}: {theirs.get('detail', '')}",
                        "review": _child_stop_lines(root, stopped, unit, run=run),
                        "child": True,  # ORCH-1017: a child's stop; the
                    },                  # builder keeps the frame's loop lines out
                },
                "stuck": 0,
            }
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
    progress = (
        any(name not in stored for name in measured)
        or (frame.workflow in CHILD_STORY_FRAMES
            and _child_waits(root, cycle, run))
    )
    count = 0 if progress else failed_runs(root, frame, cycle, unit, run, now,
                                           subject=subject)
    if count and frame.workflow in CHILD_STORY_FRAMES:
        count = min(count, _child_streak(root, frame, cycle, run, now, subject))
    if count >= _stuck_limit(root):
        detail = {
            "id": f"blocked.{unit}",
            "reason": "stuck",
            "summary": f"{count} runs without a stage entry and without a decision",
            "detail": f"the {unit} unit is at {count} runs without progress",
        }
        if frame.workflow == "feature":
            # ORCH-611 and ORCH-620: the frame's own stuck words gain the
            # naming lines, one block per stopped child (C1-1); the way out
            # rides only a child's specification gap. The verify frame keeps
            # its own packet (not this entry).
            stopped = _child_own_stop(root, cycle, run)
            if stopped:
                detail["review"] = _child_stop_lines(root, stopped, unit, run=run)
                detail["child"] = True  # ORCH-1017: the naming lines make the
                                        # frame's own stuck stop a child's too
        return {
            "decision": {
                "kind": "blocked",
                "unit": unit,
                "detail": detail,
            },
            "stuck": count,
        }
    return {"decision": None, "stuck": count}


def _child_red_gate_stop(root, frame, run: str) -> tuple[str, str] | None:
    """ORCH-764: the frame's own decision for a child story's red-gate stop,
    asked where row 2's reader answered nothing. Each child story of the
    run — the run record's ``stories``, as ``_child_waits`` reads them — is
    asked with the story rule's own reader of the stop
    (``unit_outcome.no_honest_red``, whose rule does not move) over the
    child's own records of this run, the story workflow's under the
    child's subject, not the frame's. The first child that holds the stop
    gives the first round's summary word for word and the detail prefixed
    with the story the frame's decision is framed by."""
    from ..runs import run_read
    from ..steps import steps_list
    from ..unit_outcome import no_honest_red

    record = run_read(root, run) or {}
    for story in [str(item) for item in record.get("stories", [])]:
        found = no_honest_red(steps_list(root, run, workflow="story", subject=story))
        if found is not None:
            summary, detail = found
            return summary, f"story {story}: {detail}"
    return None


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


def _child_waits(root, cycle: str, run: str) -> bool:
    """ORCH-600's spare, the story rule's own (``unit_outcome._decision``: a
    delivery that awaits its merge opens no stuck decision — the merge
    decision governs): a run whose child holds an open decision — the
    ``merge.<story>`` the child-stories row opens, or the one the child's
    closure names — or whose child's delivery awaits a merge, is not counted
    toward ``blocked.<frame>``. Only a live child's wait spares the run:
    a descoped child, and a closed one, wait for nothing (C1-1) — the
    descope and the close leave the delivery's ``awaiting_merge`` standing,
    and a spare that read them would hold every later run out of the
    frame's stuck rule with nothing left to decide."""
    from ..cycles import closure_read
    from ..decisions import decision_status
    from ..runs import run_read
    from ..store import StoreRefused

    record = run_read(root, run) or {}
    for story in [str(item) for item in record.get("stories", [])]:
        closure = closure_read(root, cycle, "story", story) or {}
        if closure.get("descoped") or str(closure.get("state", "")) == "closed":
            continue  # C1-1: a descoped or closed child is no live waiter
        if str((closure.get("delivery") or {}).get("state", "")) == "awaiting_merge":
            return True
        for bare in (f"merge.{story}", str(closure.get("decision", "") or "")):
            if not bare:
                continue
            try:
                if decision_status(root, f"{bare}@{cycle}") == "open":
                    return True
            except StoreRefused:
                continue
    return False


#: The frames whose children the child-stories row assesses for the frame
#: (ORCH-600's ruling): ``feature`` on a fast route and ``verify`` — the
#: runs that admit the cycle's stories and the fix stories as their
#: children. The spare of the frame's stuck rule and the children's bound
#: of the count (ORCH-665) hold on these frames alone: a wave, a maintain
#: and a story run answer as they did before the row existed. The row's
#: own tables keep :data:`row_units._LEAVES_STOP_TO_FRAME`.
CHILD_STORY_FRAMES = ("feature", "verify")


def _child_streak(root, frame, cycle: str, run: str, now: str,
                  subject: str) -> int:
    """ORCH-665: the frame's runless streak as the children's own stage
    entries bound it — the same walk :func:`failed_runs` makes over the
    frame's closure entries, made over the closures of the stories of the
    frame's runs of this cycle. The frame's runs under the run subject
    (the run itself added from ``run_read`` when the list lacks it), oldest
    last, are walked from the newest back; a run in whose window (its
    start to its end, ``now`` where it has not ended) lies the ``at`` of a
    stage entry of the closure of a story of any of those runs ends the
    walk and is not counted; the answer is the number of runs walked
    before it. ``assess`` takes it with ``min``, so the children's entries
    bound the count once more and never raise it: the run that was spared
    while a child waited is not counted when the wait ends by a merge that
    files the child's stage, and the streak counts from the next run. The
    run added from ``run_read`` when the list lacks it, and the window's
    end (``ended``, else ``now``), mirror :func:`failed_runs`'s own reads;
    no checkpoint of the round's tests reaches either — breaking the
    branch with ``if False`` and the end with ``end = now`` each left all
    30 tests of ``test_fix_fast_route_child_stories.py`` green (measured
    2026-12-05 on the mark's tree) — so the two ride on
    :func:`failed_runs`'s own coverage."""
    from ..cycles import closure_read
    from ..runs import run_read, runs_list

    candidates = [
        record
        for record in runs_list(root, workflow=frame.workflow, subject=subject)
        if str(record.get("cycle", "")) == cycle
    ]
    if all(record.get("id", "") != run for record in candidates):
        mine = run_read(root, run)
        if mine is not None:
            candidates.append(mine)
    candidates.sort(key=lambda record: (record.get("start", ""), record.get("id", "")))
    stamps: list[str] = []
    for record in candidates:
        for story in [str(item) for item in record.get("stories", [])]:
            closure = closure_read(root, cycle, "story", story) or {}
            stamps.extend(_entry_stamps_frame(closure))
    count = 0
    for record in reversed(candidates):
        start = str(record.get("start", ""))
        end = str(record.get("ended", "") or "") or now
        if any(start <= stamp <= end for stamp in stamps):
            break
        count += 1
    return count


def _child_own_stop(root, cycle: str, run: str) -> list[tuple[str, dict]]:
    """ORCH-611: every child of the run whose own story rule would open a
    decision of its own — ``[(story, decision row)]`` in the run record's
    order, the row exactly :func:`vsdd.state.unit_outcome.assess` answers,
    asked read only the way ``row_units._stops_itself`` asks it (the child's
    ``blocked``, ``finding`` and ``spec-gap`` decisions stay the frame's one
    decision) — empty when no child holds a stop. A fast run's batch runs in
    parallel and its results are read together, so two children of one run
    can both stop (C1-1): the walk answers every one of them. It reads the
    run record's ``stories`` as :func:`_child_red_gate_stop` and
    :func:`_child_waits` read them, so a run of a frame that lists no
    children (a standard route's) is answered with an empty list."""
    from ..runs import run_read
    from ..unit_outcome import assess as story_assess

    record = run_read(root, run) or {}
    stopped: list[tuple[str, dict]] = []
    for story in [str(item) for item in record.get("stories", [])]:
        assessed = story_assess(root, run=run, cycle=cycle, story=story)
        decision = (assessed or {}).get("decision")
        if decision is not None:
            stopped.append((story, decision))
    return stopped


def _child_stop_lines(root, stopped, frame_unit: str, run: str = "") -> list[str]:
    """ORCH-611 and ORCH-620: the naming lines the frame's blocked detail
    carries for a child's own stop, in its ``review`` list — one block per
    stopped child of :data:`stopped`, the child's id, the decision its own
    rule answers with the reason the row carries (a blocked step's stop
    with the step's name alone, ORCH-1017: the step's reason stands once,
    in the packet builder's own line behind its wall), the blocking
    findings of its last review in their public form (a walled finding by
    its walled key alone, topics/walled-findings.md), the command that
    reads a finding whole, carried only where the child's public verdict
    holds a blocking finding (ORCH-1017) — ended, when any child's rule
    answers a specification gap, with the ruled way out once: 1.0 keeps
    amendments out of a fast-route cycle, so the change is descoped and
    filed again with the request corrected, and ``retry`` and ``direct``
    are named as the dead ends they are there.

    A child stopped by a blocked step whose own record is not the one the
    packet builder's line prints carries that child's own reason in its
    naming block, read from the child's own final record of the step and
    behind the wall where that record is a walled review loop's
    (CO-FINAL-PRODUCT-241-C1-1): the builder's line prints one record
    alone, so every stopped child's reason then stands exactly once, and
    never in the clear. Where the builder's record cannot be named (the
    run's blocked records cannot be read: ``("", "")``), every
    blocked-step child's block is its own and a plain reason may stand
    twice, in the builder's line and in the child's own
    (CO-FINAL-PRODUCT-241-R2-C1-1). Where that block's own read of the
    record fails
    (ORCH-1435: the store's typed errors alone), no record of the step
    stands under the child's subject, or the record read holds no reason,
    the wall fails closed and the brackets carry the step's name alone:
    ORCH-1607, the child's own block prints only what its own read gave it,
    never the row's words — the row was built from an earlier read of the
    same list, and where the two reads differ its words are an older
    record's reason, a walled one's in the clear."""
    from ..packets import _cut_word
    from ..store import StoreRefused
    from ..verdicts import public_verdict
    from .packet import _detail_step

    lines: list[str] = []
    gapped = False
    printed = _printed_blocked(root, run)
    for story, theirs in stopped:
        reason = str(theirs.get("detail", "") or "")
        # ORCH-1017: the brackets carry the row's reason; a blocked step's
        # stop carries the step's name alone, its reason standing once in
        # the builder's own line behind its wall.
        step = _detail_step(reason)
        bracket = f"step {step}" if step else _cut_word(reason, 220)
        child_alone = step and (story, step) != printed
        if child_alone:
            # CO-FINAL-PRODUCT-241-C1-1: the builder's own line prints one
            # record alone, and this child's is not it — its reason would
            # stand nowhere in the packet, so the naming block carries it.
            own = _child_step_reason(root, run, story, step)
            # ORCH-1607: the child's own block prints only what its own read
            # gave it — the record's words, and the step's name alone where
            # that record holds no reason; the row's words are an earlier
            # read's and stand nowhere in the naming block.
            if own:
                bracket = f"step {step}: {own}"
            else:
                bracket = f"step {step}"
        lines.append(f"the child story {story}: its own rule answers "
                     f"{theirs.get('id', '')}"
                     + (f" ({bracket})" if bracket else ""))
        try:
            verdict = public_verdict(root, story)
        except StoreRefused:
            verdict = {}
        left_blocking = False
        for finding in verdict.get("blocking") or []:
            if not isinstance(finding, dict):
                continue
            left_blocking = True
            key = str(finding.get("key", "") or "")
            severity = str(finding.get("severity", "") or "")
            if finding.get("walled") or key.startswith("walled:"):
                lines.append(f"its last review left blocking: {key} [{severity}] "
                             "(details are inside the holdout wall)")
                continue
            ref = str(finding.get("spec_ref", "") or "")
            title = str(finding.get("title", "") or "")
            line = f"its last review left blocking: {key} [{severity}]"
            if ref:
                line += f" on {ref}"
            if title:
                line += f": {_cut_word(title, 220)}"
            lines.append(line)
        if left_blocking:
            lines.append(f"a finding is read whole with vsdd review show {story}")
        if str(theirs.get("kind", "")) == "spec-gap":
            gapped = True
    if gapped:
        lines.append(
            f"On a fast route 1.0 writes no amendment. Descope this change "
            f"(vsdd decide blocked.{frame_unit} descope), then file it again "
            "with the request corrected, so that the analysis names the "
            "contract that changes; retry and direct end at this stop while "
            "the gap stands.")
    return lines


def _printed_blocked(root, run: str) -> tuple[str, str]:
    """CO-FINAL-PRODUCT-241-C1-1: the ``(subject, step name)`` of the record
    the packet builder's own line prints for the frame's decision — the
    run's first blocked final record (one record per step name across
    subjects, ``steps.final_records``), the fallback of
    ``packet._blocked_step``, for the frame's detail of both branches that
    call :func:`_child_stop_lines` names no step (it begins
    ``story <id>:`` or says the runless count). ``("", "")`` when the run is
    unknown, unreadable, or holds no blocked record."""
    if not run:
        return "", ""
    from ..store import StoreError
    from ..steps import final_records

    try:
        records = final_records(root, run)
    except (StoreError, OSError, ValueError):
        return "", ""
    for _name, record in records:
        if record.get("status", "") == "blocked":
            step = record.get("step") or {}
            return (str(step.get("subject", "") or ""),
                    str(step.get("name", "") or ""))
    return "", ""


def _child_step_reason(root, run: str, story: str, step: str) -> str | None:
    """CO-FINAL-PRODUCT-241-C1-1: the reason a stopped child's blocked step
    carries in its naming block, read from the child's own final record of
    the step — the latest attempt of the named step under the child's
    subject — :data:`packet.WALL_LINE` in the reason's place where that
    record is a walled review loop's (``packet._walled_loop``), so no walled
    loop's reason stands in the clear. ``None`` when the store's list of
    steps cannot be read (ORCH-1435: its typed errors alone — a
    ``StoreError``, an ``OSError`` or a ``ValueError``; any other fault
    rises) or no record of the step stands under the child's subject: the
    wall fails closed, the brackets carry the step's name alone. The
    record's own words: ``"a spike is owed"`` — the row's own constant,
    ``unit_outcome._row_blocked_record``'s needs-spike detail — where the
    record's status is ``needs_spike``; ``""`` for a blocked record that
    holds no reason, the brackets then carrying the step's name alone
    (ORCH-1607: the naming block prints only what this read gave it, never
    the row's words — the row was built from an earlier read of the same
    list)."""
    from ..store import StoreError
    from ..steps import steps_list
    from .packet import WALL_LINE, _walled_loop

    try:
        records = steps_list(root, run, workflow="story", subject=story)
    except (StoreError, OSError, ValueError):
        return None
    held = None
    for candidate in records:
        walked = candidate.get("step") or {}
        if str(walked.get("name", "") or "") != step:
            continue
        if held is None or (int(walked.get("attempt", 0) or 0)
                            >= int((held.get("step") or {}).get("attempt", 0) or 0)):
            held = candidate
    if held is None:
        return None
    if _walled_loop(held.get("step") or {}, held):
        return WALL_LINE
    # ORCH-1607: the record's own words — the row's constant where the
    # record is a needs-spike step, the blocked reason where it holds one,
    # nothing where it holds none.
    if str(held.get("status", "") or "") == "needs_spike":
        return "a spike is owed"
    return str((held.get("blocked") or {}).get("reason", "") or "")
