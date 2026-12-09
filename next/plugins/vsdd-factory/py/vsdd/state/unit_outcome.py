"""What one run's records and evidence say of a story (plan survey-2.md 3.5,
topics/human-stops.md "Which decision a blocked step becomes").

:func:`assess` maps the run's step records, the evidence and the tool's
verdict onto stage entries with their own commits, the closure's verdict and
``flaky``, and at most one decision per story — the checkpoint applies what
it returns and nothing here writes. A "final record" is, per ``step.name``,
the run's record with the highest ``step.attempt``; no name is parsed.
Results the script makes itself (``gate``, ``agent_budget``, ``spike_limit``,
"no usable result") are never stored, so row 2 of the decision mapping reads
only kinds an agent sets, and failure is read from progress (decision D5).
"""

from __future__ import annotations

from .store import root_of

__all__: list[str] = []  # the facade lists only state-api names

#: Row 2's map: a blocked step record's kind to the decision it opens
#: (topics/human-stops.md). Kinds ``gate``, ``conflict``, ``other`` and
#: ``agent_budget`` open nothing (row 5) — except a conflict behind the red
#: gate's no red test or red by removal, which the row after row 2 opens at
#: once (ORCH-637) — and a ``failed`` record: the next run retries, and the
#: second failure opens ``stuck`` by row 4.
_BLOCK_KINDS = {
    "spec_gap": ("spec-gap", ""),
    "reviewer_blocked": ("blocked", "reviewer"),
    "environment": ("blocked", "environment"),
}

#: Row 2's map, as the constant (plan widen/wave-3/survey-build.md 2): a
#: blocked verdict's reason to the decision it opens — kind, reason,
#: summary. The one table; the frames' ``review_verdict`` row reads it too
#: (RS P9 a).
VERDICT_ROWS = {
    "spec_gap": ("spec-gap", "", "the review found a specification gap"),
    "reviewer_blocked": ("blocked", "reviewer", "a reviewer returned blocked"),
    "cap": ("finding", "", "the review loop ended blocked at the cap"),
}


def assess(root, *, run: str, cycle: str, story: str, now: str | None = None) -> dict:
    """The story's outcome for the checkpoint: ``{position, stages, verdict,
    flaky, decision, pointer, progress, failed_runs, notes}``. One write:
    on a team clone ``failed_runs`` stores the closure's ``stuck`` count
    (D33-15); nothing else here writes. ``notes`` names a D35 entry a
    delivered story's evidence present but incomplete cannot give — the
    checkpoint repeats it loudly; where the story holds no records of the
    gate at all, the close is quiet."""
    root = root_of(root)
    from . import story_unit, verdicts
    from .cycles import closure_read
    from .store import now as now_stamp

    closure = closure_read(root, cycle, "story", story) or {}
    stored_stages = closure.get("stages") or {}
    held = str(closure.get("decision", "") or "")
    run_records = _records(root, run, story)
    stamp = now or now_stamp()
    merged = (closure.get("delivery") or {}).get("merged_sha") or ""
    blocking = story_unit.unit_decisions(root, cycle, story)["blocking"]

    if merged:
        stages, notes = _delivered_stages(root, story, run_records, closure, str(merged))
        decision = None  # row 1: a delivered story opens none
        progress = _progress(stages, stored_stages)
    else:
        stages = _stage_entries(root, cycle, story, run_records, closure)
        notes: list[str] = []
        progress = _progress(stages, stored_stages)
        awaits = str((closure.get("delivery") or {}).get("state", "") or "") == "awaiting_merge"
        decision = _decision(root, cycle, story, run, run_records, stamp,
                             progress, blocking, awaits_merge=awaits)
        # ORCH-757: the red-gate stop's row carries the measured facts under
        # ``no_red``, attached by the row's own branch in :func:`_decision` —
        # id, kind, reason, summary and detail stay as the first round made
        # them, and no decision another row opened gains the key (C1-2).

    row_two_three = decision is not None and decision["reason"] != "stuck"
    if progress or row_two_three:
        failed_runs_count = 0
    else:
        failed_runs_count = failed_runs(root, cycle, story, run, stamp)

    return {
        "position": story_unit.position(root, cycle, story),
        "stages": stages,
        "verdict": verdicts.summary(root, story),
        "flaky": _flaky(root, story, run_records),
        "decision": decision,
        "pointer": _pointer(held, decision, blocking, run_records),
        "progress": progress,
        "failed_runs": failed_runs_count,
        "notes": notes,
    }


def _pointer(held: str, decision: dict | None, blocking: dict | None, run_records) -> str:
    """The closure's next ``decision`` (D4): the decision this assessment
    opens; else the held one while it is a settled ``revise`` whose granted
    pass has not run; else the held one while it is the story's own open
    decision (ORCH-684: a second checkpoint of the same run leaves the
    pointer standing while ``blocked.<story>`` waits, whatever step records
    the run holds); else the stored pointer when the run stored no step
    record at all (a run that died early undoes nothing); else empty."""
    if decision is not None:
        return str(decision["id"])
    a_pass_ran = any(
        isinstance((record.get("step") or {}).get("pass"), int) for record in run_records
    )
    if blocking is not None and blocking["status"] == "revise" and not a_pass_ran:
        return held
    if (blocking is not None and blocking.get("status") == "open"
            and held == str(blocking.get("id", ""))):
        return held
    if not run_records:
        return held
    return ""


def failed_runs(root, cycle: str, story: str, run: str, now: str) -> int:
    """The runless streak: over the runs whose ``stories`` hold the story and
    which began after the newest ``settled`` time of the unit's decisions,
    newest first, this run included — the number before the first in whose
    time (``start`` to ``ended``, or ``now``) a stored stage entry has its
    ``at``. A clone without run records starts the count again.

    Where a clone record exists the stored count answers instead (D33-15:
    no time is compared, and the count travels with the unit)."""
    from .stuck import next_count, travels

    if travels(root):
        return next_count(root, cycle, "story", story, story, run)
    from .decisions import decisions_list
    from .runs import run_read, runs_list
    from .story_unit import UNIT_DECISION_KINDS, story_decision_id

    newest_settled = ""
    wanted = tuple(filter(None, (story_decision_id(kind, story)
                                 for kind in UNIT_DECISION_KINDS)))
    for qualified, record in decisions_list(root, cycle=cycle):
        if qualified.split("@", 1)[0] not in wanted:
            continue
        settled = str(record.get("settled", "") or "")
        if settled > newest_settled:
            newest_settled = settled
    stamps = _entry_stamps(root, cycle, story)
    candidates = [
        record
        for record in runs_list(root)
        if story in [str(item) for item in record.get("stories", [])]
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


# ------------------------------------------------------------- stage entries ---


def _delivered_stages(root, story: str, run_records, closure, merged: str) -> tuple[dict, list[str]]:
    """A delivered story's stage entries, and the loud notes for what could
    not be written: ``tests`` at the commit of the passing red or re-freeze
    record and ``implement`` at the commit of the passing green record that
    the delivered lookup gives (decision D35) — the checkpoint drops that
    evidence after the close — then ``review`` at the tool verdict's head
    when it is converged, and ``deliver`` at ``merged_sha``. A kind with no
    red gate has no ``tests`` entry; where the lookup answers nothing, the
    entry is left out, the note says so and no commit is invented — the
    worktree is gone by the close, and an entry an earlier checkpoint stored
    keeps its commit and its ``at``."""
    from . import story_unit

    delivery = closure.get("delivery") or {}
    stages: dict = {}
    notes: list[str] = []
    if story_unit.kind_has_red_gate(story_unit.story_kind(root, story)):
        stage = story_unit.STAGE_FOR["red"]
        record, problem = _delivered_record(root, "red", story, delivery)
        if record is None:
            if problem:  # quiet when no record of the gate exists at all
                notes.append(
                    f"the delivered story {story} carries no {stage} entry: {problem}"
                )
        else:
            sha = str(record.get("sha", ""))
            stages[stage] = {
                "state": "done",
                "sha": sha,
                "artifacts": _artifacts(run_records, "red", sha, closure, stage),
            }
    stage = story_unit.STAGE_FOR["green"]
    record, problem = _delivered_record(root, "green", story, delivery)
    if record is None:
        if problem:  # quiet when no record of the gate exists at all
            notes.append(
                f"the delivered story {story} carries no {stage} entry: {problem}"
            )
    else:
        sha = str(record.get("sha", ""))
        stages[stage] = {
            "state": "done",
            "sha": sha,
            "artifacts": _artifacts(run_records, "green", sha, closure, stage),
        }
    verdict = story_unit.tool_verdict(root, story)
    if verdict.get("outcome") == "converged" and verdict.get("head"):
        sha = str(verdict["head"])
        stages[story_unit.STAGE_FOR["review"]] = {
            "state": "done",
            "sha": sha,
            "artifacts": _artifacts(
                run_records, "review", sha, closure, story_unit.STAGE_FOR["review"]
            ),
        }
    stages[story_unit.DELIVER_STAGE] = {
        "state": "done",
        "sha": merged,
        "artifacts": _artifacts(
            run_records, story_unit.DELIVER_STAGE, merged, closure,
            story_unit.DELIVER_STAGE,
        ),
    }
    return stages, notes


def _delivered_record(root, gate: str, story: str, delivery: dict) -> tuple[dict | None, str]:
    """The stored record a delivered story's D35 entry is written at, with the
    reason when there is none. Delivery has removed the worktree, so the
    lookup reads the subject's stored records against the delivery's own
    facts and touches no git (the commits need not be reachable). The records
    come read and ordered from ``gate_evidence._evidence_records`` — the one
    reader of evidence records, newest last by ``(seq, at, file name)`` —
    only the selection is this module's, because it is the worktree-free one:
    ``red`` the latest passing or re-freeze record — the subject's evidence
    directory holds the story branch's records alone, so the latest is the
    branch's last since its base; ``green`` the passing record at the
    delivered head (``delivery.head``), else the one carrying the delivery's
    patch id. A corrupt record rises loudly, like every lookup.

    The reason is empty — quiet — when the subject holds no evidence at all:
    a clone that closes the story without the evidence keeps the entries an
    earlier checkpoint stored and none is invented ([[record:closure]]). A
    reason names a record lost while the story's evidence is otherwise
    present: that is the loud case."""
    from .gate_evidence import evidence_records as _evidence_records

    found = _evidence_records(root, story, gate)
    if not found and not _evidence_records(root, story):
        return None, ""  # no evidence of any gate: quiet
    if gate == "red":
        for record in reversed(found):
            if record.get("passed") or record.get("refreeze"):
                return record, ""
        return None, "no passing red record remains for the story"
    head = str(delivery.get("head", "") or "")
    if head:
        for record in reversed(found):
            if record.get("passed") and str(record.get("sha", "")) == head:
                return record, ""
    mark = str(delivery.get("patch_id", "") or "")
    if mark:
        for record in reversed(found):
            if record.get("passed") and str(record.get("patch_id", "") or "") == mark:
                return record, ""
    return None, "no passing green record at the delivered head or with its patch id"


def _stage_entries(root, cycle: str, story: str, run_records, closure) -> dict:
    """One entry per needed rung that holds, with the rung's commit."""
    from . import story_unit

    stages = {}
    for rung in story_unit.ladder(root, cycle, story):
        if not (rung["needed"] and rung["holds"]):
            continue
        gate, sha = rung["gate"], rung["sha"]
        stages[rung["stage"]] = {
            "state": "done",
            "sha": sha,
            "artifacts": _artifacts(run_records, gate, sha, closure, rung["stage"]),
        }
    return stages


# -------------------------------------------------------------- the decision ---


#: The keys a delivery's refusal marks in the closure's ``delivery`` record
#: (ORCH-684, ORCH-1798): ``nothing_changed`` when the story's branch held no
#: commit above its base, ``nothing_to_merge`` when a branch that holds
#: commits merges to nothing. A key's value is the full id of the commit the
#: story stands at. The record is read by its key, never by reading the
#: detail's sentence back.
_NOTHING_CHANGED = "nothing_changed"
_NOTHING_TO_MERGE = "nothing_to_merge"

#: The words of the one decision the story's checkpoint opens at that run
#: (row 68's words; the same text the delivery answers with), and the words
#: of the nothing-to-merge decision (ORCH-1798's ruling).
_NOTHING_CHANGED_WORDS = (
    "{story} changed nothing: its criteria are met at {sha}, "
    "or its work was never committed"
)
_NOTHING_TO_MERGE_WORDS = (
    "{story} has nothing to merge: {target} already holds its change, "
    "or its commits undo each other"
)


def _refused_marker(root, cycle: str, story: str, run: str, key: str) -> str:
    """The marker ``key`` of the closure's delivery record when the record
    says that THIS run refused the story, and the empty string otherwise.
    The record of the checkpoint's own run alone (``delivery.run``): after a
    person's ``direct``, a later run that has not reached the delivery opens
    nothing from the older record."""
    from .cycles import closure_read

    closure = closure_read(root, cycle, "story", story) or {}
    delivery = closure.get("delivery") or {}
    if str(delivery.get("state", "")) != "refused":
        return ""
    if str(delivery.get("run", "")) != run:
        return ""
    return str(delivery.get(key, "") or "")


def _nothing_changed_at(root, cycle: str, story: str, run: str) -> str:
    """The commit the story's criteria stand at when the closure's delivery
    record says that THIS run refused the story with nothing to merge, and
    the empty string otherwise. The record of the checkpoint's own run alone
    (``delivery.run``): after a person's ``direct``, a later run that has not
    reached the delivery opens nothing from the older record. Where the
    decision the case opened still stands open, the caller opens nothing
    again over it (a second checkpoint leaves the record, its opened stamp
    and its packet as first written)."""
    return _refused_marker(root, cycle, story, run, _NOTHING_CHANGED)


def _nothing_to_merge_at(root, cycle: str, story: str, run: str) -> str:
    """The commit the story stands at when the closure's delivery record says
    that THIS run refused it because its commits merge to nothing (ORCH-1798's
    marker ``nothing_to_merge``), and the empty string otherwise — the same
    own-run read as :func:`_nothing_changed_at`."""
    return _refused_marker(root, cycle, story, run, _NOTHING_TO_MERGE)


def _refused_target(root, cycle: str, story: str) -> str:
    """The target branch the closure's delivery record names (the words of
    the nothing-to-merge decision name it); empty when it holds none."""
    from .cycles import closure_read

    closure = closure_read(root, cycle, "story", story) or {}
    return str((closure.get("delivery") or {}).get("branch", "") or "")


def _decision(root, cycle: str, story: str, run: str, run_records, stamp, progress: bool,
              blocking: dict | None, awaits_merge: bool = False):
    """At most one decision per story, by the row order of the plan's 3.5.
    A story whose delivery awaits its merge is row 5's, whatever the count:
    the merge decision the frame's rows open is the one it waits on (plan
    widen/wave-3/survey-build.md 3.2, 5.2)."""
    from . import story_unit

    row = _row_blocked_record(run_records)
    if row is not None:
        kind, reason, summary, detail = row
        return _decision_row(kind, f"{kind}.{story}", reason, summary, detail)

    # ORCH-1798: the delivery refused this run's story because its commits
    # merge to nothing — the target already holds the change a sibling made,
    # or the commits undo each other — though the branch holds commits above
    # its base. The record's second marker opens the decision at the first
    # checkpoint, under the same open guard, with words of its own.
    # C1-1: both rows stand down beside ANY open decision of the story —
    # ordinary use holds no other one open while the story delivers (the
    # story survey refuses the story while a decision stands open), and the
    # stand-down keeps a second decision from opening beside the one the
    # story holds.
    merged_at = _nothing_to_merge_at(root, cycle, story, run)
    if merged_at:
        if (blocking or {}).get("status") == "open":
            return None  # an open decision of the story holds the row back
        row = _decision_row(
            "blocked", f"blocked.{story}", "stuck",
            _NOTHING_TO_MERGE_WORDS.format(
                story=story, target=_refused_target(root, cycle, story)),
            f"the delivery of run {run} was refused: the branch holds commits, "
            "but their merge is empty",
        )
        row[_NOTHING_TO_MERGE] = merged_at
        return row

    # ORCH-684 (row 68): the delivery refused this run's story with no
    # commit above its base — the plan's second readiness chore had nothing
    # of its own to change. One decision, at once, with the true words: the
    # person is asked before the stuck rule counts, and a story whose work
    # was lost (uncommitted work, a run ended early) is never delivered
    # without a merge on this row's word — (a) is not built, and everything
    # here goes by (b).
    nothing_at = _nothing_changed_at(root, cycle, story, run)
    if nothing_at:
        if (blocking or {}).get("status") == "open":
            return None  # an open decision of the story holds the row back
        row = _decision_row(
            "blocked", f"blocked.{story}", "stuck",
            _NOTHING_CHANGED_WORDS.format(story=story, sha=nothing_at[:12]),
            f"the delivery of run {run} was refused: the branch holds no commit "
            "above its base, so there is nothing to merge",
        )
        row[_NOTHING_CHANGED] = nothing_at
        return row

    found = _no_honest_red_facts(run_records)
    if found is not None:  # ORCH-637 part (1): no retry cures it; the person is asked at once
        row = _decision_row("blocked", f"blocked.{story}", "stuck",
                            found["summary"], found["detail"])
        # ORCH-757: the red-gate stop's row alone carries the measured facts,
        # read from this row's own walk — a decision another row opened (a
        # verdict's, a blocked record's, the stuck rule's own) carries none
        # (C1-2).
        row["no_red"] = {key: found[key] for key in _NO_RED_KEYS}
        return row

    if awaits_merge:
        return None  # the merge decision governs; the next run retries

    verdict = story_unit.tool_verdict(root, story)
    if verdict.get("outcome") == "blocked":
        held_revise = (blocking or {}).get("status") == "revise"
        a_pass_ran = any(
            isinstance((record.get("step") or {}).get("pass"), int)
            for record in run_records
        )
        if not (held_revise and not a_pass_ran):  # D4: the person's direct stands
            reason = str(verdict.get("reason", "") or "")
            mapped = VERDICT_ROWS.get(reason)
            if mapped is not None:
                kind, blocked_reason, summary = mapped
                return _decision_row(
                    kind, f"{kind}.{story}", blocked_reason, summary,
                    f"the review verdict is blocked: {reason}",
                )

    if not progress:  # with progress the count is 0 and row 4 cannot fire
        count = failed_runs(root, cycle, story, run, stamp)
        if count >= _stuck_limit(root):
            return _decision_row(
                "blocked", f"blocked.{story}", "stuck",
                f"{count} runs without a stage entry and without a decision",
                f"the story is at {story_unit.position(root, cycle, story)!r} "
                f"after {count} runs without progress",
            )
    return None  # row 5: the next run retries


def verdict_closes(verdict, perimeter: str) -> bool:
    """The one rule of RS P9's table: ``converged`` closes at every
    perimeter; at the release every blocked verdict closes — the release
    decision is the stop, whatever blocked it ("another blocked: the
    same"); a blocked cap closes at the specification, where no arbiter
    rules; any other blocked verdict, and no counted pass, holds."""
    if not isinstance(verdict, dict):
        return False
    outcome = verdict.get("outcome", "")
    if outcome == "converged":
        return True
    if outcome == "blocked":
        if perimeter == "release":
            return True
        return perimeter == "spec" and verdict.get("reason", "") == "cap"
    return False


def _row_blocked_record(run_records):
    """Row 2: the first final record that is ``blocked`` with a kind an agent
    set, or ``needs_spike``, as ``(kind, reason, summary, detail)``;
    ``None`` when none is."""
    finals: dict[str, dict] = {}
    for record in run_records:
        name = str((record.get("step") or {}).get("name", "") or "")
        attempt = (record.get("step") or {}).get("attempt", 0)
        held = finals.get(name)
        if held is None or attempt >= (held["step"].get("attempt", 0)):
            finals[name] = record
    for record in run_records:
        if not any(record is held for held in finals.values()):
            continue
        status = record.get("status", "")
        step_name = str((record.get("step") or {}).get("name", ""))
        blocked = record.get("blocked") or {}
        blocked_kind = str(blocked.get("kind", "") or "")
        summary = str(record.get("summary", "") or "")
        if status == "blocked" and blocked_kind in _BLOCK_KINDS:
            kind, reason = _BLOCK_KINDS[blocked_kind]
            return kind, reason, summary, f"step {step_name}: {blocked.get('reason', '')}"
        if status == "needs_spike":
            return "blocked", "spike_limit", summary, f"step {step_name}: a spike is owed"
    return None


#: The red gate's two answers that a second run of the same step cannot cure
#: honestly (ORCH-637 part (1)): a failure line that is the first, or that
#: begins with the second.
_NO_RED_LINE = "no red test"
_REMOVAL_LINE = "red by removal"

#: The gate's texts the measured facts read besides those two (ORCH-757),
#: each tied to gates/gatelib.py's source by a test: the two beginnings of
#: the new-test lines (a skipped new test, one that did not build) and the
#: two middles of the removal lines (after the place or identity, before
#: the gate's own trailing clauses).
_SKIPPED_NEW_LINE = "new test is skipped: "
_BUILD_ERROR_LINE = "build or harness error in "
_REMOVAL_PLACE_MID = ": the tests step took out what the story's base holds"
_REMOVAL_GONE_MID = ": a test of the story's base is gone"

#: The keys of the red-gate stop's measured facts (ORCH-757): the row's
#: ``no_red`` dict holds these and nothing else. ``red`` is the last red
#: entry's own red count from the gate's metrics (ORCH-885), read with the
#: same care as ``new``. ``earlier_removal`` is whether any failed ``red``
#: entry of the record holds a removal line of a place (ORCH-951).
#: ``lines_last`` is how many of ``lines`` are the last entry's own removal
#: lines, the list's head (ORCH-1105).
_NO_RED_KEYS = (
    "passed_all", "new", "red", "sha", "removed", "also", "also_open", "gone", "lines",
    "lines_last", "earlier_removal",
)


def _row_no_honest_red(run_records):
    """The first final record that is ``blocked`` with kind ``conflict`` and
    carries a failed ``red`` gate entry whose failures hold ``no red test``
    or a line beginning ``red by removal``, with the record's own last ``red``
    entry failed after it (ORCH-886), as ``(summary, detail)``; ``None``
    when none is. No step name is parsed: the red gate is the mark."""
    found = _no_honest_red_facts(run_records)
    if found is None:
        return None
    return found["summary"], found["detail"]


def _no_honest_red_facts(run_records):
    """The same walk :func:`_row_no_honest_red` makes, and the measured
    facts of the stop beside its words (ORCH-757): the row's ``no_red``
    dict, what the final record's failed ``red`` entries measured, under the
    keys of :data:`_NO_RED_KEYS` — read by :func:`_entry_facts`, and attached
    to the row by the row's own branch in :func:`_decision`, so no other
    decision's row carries the key (C1-2). The record's LAST ``red`` entry
    decides (ORCH-886): a record whose last ``red`` entry passed holds an
    honest red, and opens no such stop whatever failed entry stands before
    it; a record whose last ``red`` entry failed answers as before."""
    finals: dict[str, dict] = {}
    for record in run_records:
        name = str((record.get("step") or {}).get("name", "") or "")
        attempt = (record.get("step") or {}).get("attempt", 0)
        held = finals.get(name)
        if held is None or attempt >= (held["step"].get("attempt", 0)):
            finals[name] = record
    for record in run_records:
        if not any(record is held for held in finals.values()):
            continue
        blocked = record.get("blocked") or {}
        if record.get("status", "") != "blocked" or str(blocked.get("kind", "")) != "conflict":
            continue
        record_red_entries = [
            entry
            for entry in (record.get("gates") or [])
            if isinstance(entry, dict) and str(entry.get("gate", "")) == "red"
        ]
        if record_red_entries and record_red_entries[-1].get("passed") is True:
            continue  # ORCH-886: the last red entry passed: an honest red stands
        for entry in record.get("gates") or []:
            if not isinstance(entry, dict) or entry.get("passed") is not False:
                continue
            if str(entry.get("gate", "")) != "red":
                continue
            lines = [str(line) for line in (entry.get("failures") or [])]
            if any(line == _NO_RED_LINE or line.startswith(_REMOVAL_LINE) for line in lines):
                step_name = str((record.get("step") or {}).get("name", ""))
                detail = f"step {step_name} stopped: conflict: {blocked.get('reason', '')}"
                question = str(blocked.get("question", "") or "")
                if question:
                    detail += f" It asks: {question}"
                return {
                    "summary": (
                        "a step stopped at the red gate with no honest red: "
                        "a second run cannot cure it"
                    ),
                    "detail": detail,
                    **_entry_facts(record),
                }
    return None


def _entry_facts(record):
    """The measured facts of the record's LAST ``red`` entry, read from its
    own lines by the gate's texts (:data:`_NO_RED_LINE`, the removal lines'
    two forms and their middles, the skipped and the build-error beginnings):
    see :func:`_no_honest_red_facts`. The word at the launch of the round
    co-final-product-74 is ``last``: where the last red entry passed there
    are no facts, and where it failed, passed_all, new, red, sha, removed,
    also, also_open and gone are that entry's alone — an earlier
    measure's sentence leaves the packet, and no sentence joins the figures
    of two entries (fix-blocked-step-opens-r2 C2-1). A removal line's place
    stands in ``removed`` where its entry holds no ``no red test`` (the
    tests were red, and only there), in ``also`` where the entry's new tests
    all passed, and in ``also_open`` where it holds ``no red test`` beside a
    skipped or unbuilt new test; ``red`` is the entry's red count from the
    gate's own metrics (ORCH-885), and ``lines`` holds the removal lines of
    every failed red entry of the record, the last included — the last
    entry's own first, and the earlier failed entries' after it in record
    order, ``lines_last`` counting the last entry's own at the list's head
    (ORCH-1105) — the same span ``earlier_removal`` reads (C1-2), so a
    failed entry before a passed one stands in it too: the plain sentences
    stay the last entry's, while an earlier failed entry's removal line
    stands in the packet beside its fellows, whole: the packet's
    failing-gates block shows an entry's first failure line alone under its
    own cap, and the packet's builder subtracts the lines that block shows
    (ORCH-951).
    ``earlier_removal`` says whether any failed red entry of the record
    holds a removal line of a place — the gate names the story that wrote
    such a line, so the packet's gate-names-no-delivery sentence is said
    only where none stands (ORCH-951)."""
    red_entries = [
        entry
        for entry in (record.get("gates") or [])
        if isinstance(entry, dict) and str(entry.get("gate", "")) == "red"
    ]
    last = red_entries[-1] if red_entries else None
    passed_all = False
    new = None
    red = None
    sha = ""
    removed: list[str] = []
    also: list[str] = []
    also_open: list[str] = []
    gone: list[str] = []
    pool: list[str] = []
    lines_last = 0
    # ORCH-951 (1): the gate names a delivering story in a failed entry's
    # removal line of a place (gates/gatelib.py writes it there), so the
    # fact is read off every failed red entry of the record, not the last
    # one alone. The place half of the test is what carries the name: the
    # gone form names no story, so it leaves the sentence standing (C1-1).
    earlier_removal = any(
        entry.get("passed") is False
        and any(
            str(line).startswith(_REMOVAL_LINE) and _REMOVAL_PLACE_MID in str(line)
            for line in (entry.get("failures") or [])
        )
        for entry in red_entries
    )
    if last is not None and last.get("passed") is False:
        lines = [str(line) for line in (last.get("failures") or [])]
        no_red = _NO_RED_LINE in lines
        excluded = any(
            line.startswith(_SKIPPED_NEW_LINE) or line.startswith(_BUILD_ERROR_LINE)
            for line in lines
        )
        metrics = last.get("metrics")
        if not isinstance(metrics, dict):
            metrics = {}
        if no_red and not excluded:
            passed_all = True
            value = metrics.get("new")
            if isinstance(value, int) and not isinstance(value, bool) and value > 0:
                new = value
            sha = str(last.get("sha", "") or "")[:12]
        value = metrics.get("red")
        if isinstance(value, int) and not isinstance(value, bool) and value > 0:
            red = value
        # ORCH-951 (2): every failed red entry before the last one hands its
        # removal lines to the pool too, in record order: the failing-gates
        # block shows an entry's first failure line alone, and the packet's
        # builder subtracts the lines that block shows. The span is the
        # record's whole red-entry list — the same span earlier_removal
        # above reads (C1-2) — so a red entry the record passed stands in
        # it, and the guard below skips it: only a failed entry's lines
        # enter the pool. They follow the last entry's own lines, which go
        # in first (ORCH-1105): they are the measure the packet's plain
        # sentences speak of, and the packet says them whole.
        for at, line in enumerate(lines):
            if not line.startswith(_REMOVAL_LINE):
                continue
            pool.append(line)
            lines_last += 1
            body = line[len(_REMOVAL_LINE) + 2:]
            if _REMOVAL_PLACE_MID in body:
                place = body.split(_REMOVAL_PLACE_MID, 1)[0].strip()
                bucket = removed if not no_red else (also if not excluded else also_open)
                if place and place not in bucket:
                    bucket.append(place)
            elif _REMOVAL_GONE_MID in body:
                identity = body.split(_REMOVAL_GONE_MID, 1)[0].strip()
                if identity and identity not in gone:
                    gone.append(identity)
        for entry in red_entries[:-1]:
            if entry.get("passed") is not False:
                continue
            for line in (entry.get("failures") or []):
                text = str(line)
                if text.startswith(_REMOVAL_LINE) and text not in pool:
                    pool.append(text)
    return {
        "passed_all": passed_all,
        "new": new,
        "red": red,
        "sha": sha,
        "removed": removed,
        "also": also,
        "also_open": also_open,
        "gone": gone,
        "lines": pool,
        "lines_last": lines_last,
        "earlier_removal": earlier_removal,
    }


def _decision_row(kind: str, ident: str, reason: str, summary: str, detail: str) -> dict:
    """``{kind, id, reason, summary, detail, open}``: ``open`` because the
    checkpoint opens the decision the row names."""
    return {"kind": kind, "id": ident, "reason": reason, "summary": summary,
            "detail": detail, "open": True}


def _stuck_limit(root) -> int:
    """``limits.failed_runs_before_stuck`` (2 by default)."""
    from ..config import load

    try:
        config = load(root / ".factory" / "factory.toml")
        value = (getattr(config, "data", {}).get("limits") or {}).get(
            "failed_runs_before_stuck", 2
        )
    except Exception:
        return 2
    return value if isinstance(value, int) and value > 0 else 2


# ------------------------------------------------------------------ helpers ---


def _records(root, run: str, story: str) -> list[dict]:
    """The run's step records of the story, in stored order."""
    from .steps import steps_list

    return steps_list(root, run, workflow="story", subject=story)


def _artifacts(run_records, gate: str, sha: str, closure, stage: str) -> list[str]:
    """The artifacts of the run's done step records that carry a passing gate
    entry of ``gate`` at ``sha`` (a re-freeze is named ``red``); the stored
    entry's artifacts when none does."""
    artifacts: list[str] = []
    for record in run_records:
        if record.get("status", "") != "done":
            continue
        for entry in record.get("gates") or []:
            if (
                isinstance(entry, dict)
                and entry.get("passed") is True
                and str(entry.get("sha", "")) == sha
                and str(entry.get("gate", "")) == gate
            ):
                for item in record.get("artifacts") or []:
                    if item not in artifacts:
                        artifacts.append(str(item))
    if not artifacts:
        stored = (closure.get("stages") or {}).get(stage)
        if isinstance(stored, dict):
            return [str(item) for item in (stored.get("artifacts") or [])]
    return artifacts


def _flaky(root, story: str, run_records) -> list[str]:
    """That of the green record covering the head, then of each passing
    ``green`` entry in the run's step records — deduplicated. A lookup that
    cannot answer (an unknown base, say) contributes nothing: the flaky list
    is incidental, never worth a fault."""
    from .gate_evidence import evidence
    from .store import StoreRefused

    flaky: list[str] = []
    try:
        covering = evidence(root, "green", story) or {}
    except StoreRefused:
        covering = {}
    for item in covering.get("flaky") or []:
        if item not in flaky:
            flaky.append(str(item))
    for record in run_records:
        for entry in record.get("gates") or []:
            if (
                isinstance(entry, dict)
                and entry.get("passed") is True
                and str(entry.get("gate", "")) == "green"
            ):
                for item in entry.get("flaky") or []:
                    if item not in flaky:
                        flaky.append(str(item))
    return flaky


def _progress(stages: dict, stored_stages: dict) -> bool:
    """An entry of ``stages`` is new or has a new sha."""
    for stage, entry in stages.items():
        stored = stored_stages.get(stage)
        if not isinstance(stored, dict):
            return True
        if stored.get("state", "") != "done" or str(stored.get("sha", "")) != str(
            entry["sha"]
        ):
            return True
    return False


def _entry_stamps(root, cycle: str, story: str) -> list[str]:
    """Every ``at`` of the story closure's stored stage entries."""
    from .cycles import closure_read

    closure = closure_read(root, cycle, "story", story) or {}
    stamps = []
    for entry in (closure.get("stages") or {}).values():
        if isinstance(entry, dict) and entry.get("at"):
            stamps.append(str(entry["at"]))
    return sorted(stamps)


#: The checkpoint's blocked-record reader, by its one name (plan
#: survey-plan.md 3.4); the frame outcome row reads it here.
blocked_row = _row_blocked_record

#: The public name of the red-gate stop's reader (ORCH-764): the frames'
#: outcome asks it over a child story's own records.
no_honest_red = _row_no_honest_red


#: The public name of the stuck limit (finding WR-survey-plan-25).
stuck_limit = _stuck_limit
