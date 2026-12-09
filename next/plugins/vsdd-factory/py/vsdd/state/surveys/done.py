"""The stages a frame's run has done, and the gated ones measured now
(plan survey-plan.md 3.5, decisions D1, D2, P3OPS-08).

A stage is the ``step.name`` of a final done record, ``-retry<n>`` cut.
Done records of the run count; so do the closure's stored entries, an
earlier run of the same workflow and unit that ended without a checkpoint,
and — never — records of runs started before the newest settled ``revise``
or ``hold`` of the unit, or another unit's records. For the feature frame
with an active amendment request in the cycle the same point lifts to the
newest active amendment request's receipt (ORCH-1492): the survey counts as
done only the stage entries made after it. A gated stage is done only when
its registered gate, measured now, passes.
"""

from __future__ import annotations

from ..store import root_of

__all__: list[str] = []  # the facade lists only state-api names

#: The stages the two pages name for an amendment
#: (rewrite/spec/workflows/feature.md "delta and route", "evolve (standard
#: route)", "checks, review (standard route)"; rewrite/spec/topics/
#: amendments.md "the story-writer re-traces the stories the change analysis
#: names"): the change analysis in its amendment form, the stages that write
#: the specification set, their reviews and checks. A stage the pages do not
#: name is not reopened by an amendment: the survey's own stage opens
#: nothing for one (the page: "its survey opens nothing"), the close is no
#: agent stage of the run (the frame's close rule runs it), and the
#: fast-route stages never meet one — a run the survey marks as holding the
#: amendment is always on the standard route (CL-R1).
AMENDMENT_STAGES = frozenset({
    "delta",
    "evolve",
    "evolve-architecture",
    "evolve-properties",
    "evolve-clones",
    "evolve-port",
    "evolve-scenarios",
    "evolve-ux",
    "checks",
    "review",
})


def stages(root, frame, cycle: str, subject: str, *, run: str, wait: int = 0,
           retry: str = "") -> dict:
    """``{state, done, gates, error}``: ``state`` ``ok``, ``pending`` or
    ``failed``; ``done`` the stage names; ``gates`` each measured gate's
    answer, by name — save that a reference ingest's run (the skip
    ``_reference_skip``, a known reference's alone; widen-survey-build-r6-C1-1,
    ORCH-967) answers the done stages it gathered with state ``ok``, no gate
    measured and no error. While the closure read at the function's head
    stands closed, a run its own checkpoint closed —
    its id in the closure's ``closed_runs``, or its start strictly before
    the closure's ``closed_since``, and not the current ``run`` — lends no
    record; a closure with neither key (every other frame's, and every
    record written before they existed) behaves as before. Raises only what
    the stores raise."""
    root = root_of(root)
    from ..cycles import closure_read

    done: set[str] = set()
    closure = closure_read(root, cycle, frame.workflow, subject) or {}
    # ORCH-1492: for the feature frame with an active amendment request in
    # the cycle, one point from which done is counted, read beside the
    # revise's by the same mechanism — the newest active amendment request's
    # receipt. Stage entries and run records made before it lend nothing,
    # so the amendment run owes again what the amendment changes.
    reopened = ""
    if frame.workflow == "feature" and cycle:
        reopened = amendment_point(root, cycle)
    for stage, entry in (closure.get("stages") or {}).items():
        if not (isinstance(entry, dict) and entry.get("state") == "done"
                and _holds(entry, root)):
            continue
        if reopened:
            at = str(entry.get("at", "") or "")
            if str(stage) in AMENDMENT_STAGES and at and not at > reopened:
                continue
        done.add(str(stage))

    from ..runs import run_read, runs_list
    from ..steps import steps_list

    stamp = revise_point(root, cycle, subject or frame.workflow, frame.workflow,
                         frame.decision)
    point = stamp if stamp > reopened else reopened
    candidates: dict[str, dict] = {}
    for record in runs_list(root, workflow=frame.workflow, subject=subject):
        if str(record.get("cycle", "")) != cycle:
            continue  # this unit's records, not another cycle's (plan 3.5)
        candidates[str(record.get("id", ""))] = record
    mine = run_read(root, run)
    if mine is not None:
        candidates[str(mine.get("id", ""))] = mine
    for record in candidates.values():
        if stamp and str(record.get("start", "")) < stamp:
            continue
        if point > stamp and str(record.get("start", "")) < point:
            continue  # a run begun before the amendment's receipt lends nothing
        # A run this unit's checkpoint closed (WR-wf-maintain-C2-1) lends the
        # next survey nothing while the closure stands closed: by id in the
        # closure's closed_runs, bounded by closed_since
        # (widen-wf-maintain-r3-C1-1 — a run the list let go started before
        # the previous close, which listed it); the current run and every
        # unclosed run lend as before.
        closed_since = str(closure.get("closed_since", ""))
        if str(closure.get("state", "")) == "closed" \
                and (str(record.get("id", "")) in (closure.get("closed_runs") or [])
                     or (closed_since and str(record.get("start", "")) < closed_since)) \
                and str(record.get("id", "")) != run:
            continue
        done |= _final_done(root, str(record.get("id", "")), steps_list)

    gates: dict[str, dict] = {}
    state, error = "ok", ""
    if frame.workflow == "ingest":
        from .ingest import _reference_skip

        if _reference_skip(root, subject, run):
            # widen-survey-build-r6-C1-1, ruled 2026-12-06: a reference
            # run's survey and checkpoint measure no gate (the ingest gate
            # measures the calling project, and the coverage stage is a
            # project stage), so the reference survey opens on a project
            # whose specification is approved and the reference checkpoint
            # closes; the row's own skip stays. The skip is a known
            # reference's alone (ORCH-967): the run record and the
            # reference's real path are ``_reference_skip``'s, and a run
            # whose configuration does not read is no known reference
            # (co-final-product-63-r2-C1-1) — the gate is measured as on
            # the base, whose answer carries the gate's own line.
            return {"state": state, "done": sorted(done), "gates": gates, "error": error}
    for stage, gate in frame.gates:
        # Every gated stage is measured now, with or without a step record
        # (promise 7 of wave-3 ORDER.md 6.1, WR-wf-ingest-C2-3): the stage
        # is done when its gate, measured now, passes, and a gate that has
        # not answered is no done stage at the survey or the checkpoint
        # (WR-survey-build-C2-2).
        answer = _measure(root, gate, subject, run, wait, retry)
        if answer is None:  # the gate is not registered: not done
            done.discard(stage)
            continue
        gates[gate] = answer
        if str(answer.get("state", "") or "") == "pending":
            done.discard(stage)
            return {"state": "pending", "done": sorted(done), "gates": gates, "error": ""}
        if not answer.get("ok"):
            done.discard(stage)
            return {
                "state": "failed",
                "done": sorted(done),
                "gates": gates,
                "error": str(answer.get("error", "") or "") or f"the {gate} gate did not pass",
            }
        if answer.get("passed") is False:  # measured and failed: not done (D2)
            done.discard(stage)
            continue
        done.add(stage)
    return {"state": state, "done": sorted(done), "gates": gates, "error": error}


def _holds(entry: dict, root) -> bool:
    """An entry stands when the artifacts it stores are still there (5.1:
    an artifact of an entry gone is not done); an entry with no artifacts
    stands."""
    artifacts = entry.get("artifacts") or []
    if not artifacts:
        return True
    for item in artifacts:
        path = str(item)
        if not path:
            continue
        candidate = root / path
        if not candidate.exists() and not _exists(path):
            return False
    return True


def _exists(path: str) -> bool:
    from pathlib import Path

    try:
        return Path(path).exists()
    except OSError:
        return False


def _final_done(root, run_id: str, steps_list) -> set[str]:
    """The stage names of the run's final done records (D1)."""
    return set(final_stages(root, run_id, steps_list))


def final_stages(root, run_id: str, steps_list) -> list[str]:
    """The stage names of the run's final done records, in the order of the
    work (D1; WR-survey-plan-C1-6): a stage's first final record names its
    place, ``covers`` names follow their record. The order is the records'
    stored order — their file times, since a record's path sorts by name,
    which is not the order of the work. The walk is
    :func:`vsdd.state.steps.final_records`, the one walk of the final
    records (WR-survey-upkeep-15)."""
    from ..steps import cut_retry, final_records

    names: list[str] = []
    for name, record in final_records(root, run_id):
        if record.get("status", "") != "done":
            continue
        stage = cut_retry(name)
        if stage and stage not in names:
            names.append(stage)
        for cover in sorted(_covers(record)):
            if cover not in names:
                names.append(cover)
    return names


def _covers(record: dict) -> set[str]:
    """D1: an ``intake`` step adds the names of ``data.covers`` that fit the
    grammar, a name kept only within the claiming agent's scope — the
    ``row_stages.INTAKE_SCOPE`` row of the step's own name, the one table
    both readers of a covers claim share (co-spec-late-C1-8;
    fix-review-data-r2-C1-3); no other step marks stages through ``covers``
    (D1, 5.4)."""
    import re

    from .row_stages import INTAKE_SCOPE

    name = str((record.get("step") or {}).get("name", "") or "")
    scope = INTAKE_SCOPE.get(name)
    if scope is None:
        return set()
    data = record.get("data")
    if not isinstance(data, dict):
        return set()
    covers = data.get("covers")
    if not isinstance(covers, list):
        return set()
    found = set()
    for item in covers:
        if (isinstance(item, str) and item in scope
                and re.fullmatch(r"[a-z][a-z0-9-]{0,39}", item)):
            found.add(item)
    return found


def _measure(root, gate: str, subject: str, run: str, wait: int, retry: str) -> dict | None:
    """The gate's answer, measured now; ``None`` when no gate is
    registered under the name."""
    from ..surveys import GATE_SUBJECTS
    from ..gate_evidence import registered_gate

    fn = registered_gate(gate)
    if fn is None:
        return None
    gate_subject = GATE_SUBJECTS.get(gate, subject)
    return fn(root, gate_subject, run, wait=max(int(wait), 0), retry=retry)


def owned(bare: str, unit: str, workflow: str, decision: str = "") -> bool:
    """Whether a decision's bare id is the unit's own (D7): the workflow's
    bare decision, the frame's close decision, or the unit's exceptional
    ``<kind>.<unit>`` id. Another workflow's bare decision — a ``plan``
    revise against a ``spec`` unit — is nobody else's."""
    if bare == workflow or (decision and bare == decision):
        return True
    _kind, dot, suffix = bare.partition(".")
    return bool(dot) and suffix == unit


def revise_records(root, cycle: str, unit: str, workflow: str,
                   decision: str = "") -> list[tuple[str, dict]]:
    """The unit's settled ``revise``, ``direct`` and ``hold`` decisions in
    its cycle, as ``(qualified id, record)`` — the person's direct spells
    its choice word ``direct`` on a ``finding`` or ``blocked`` decision and
    stands as the same revise family (D3; ORCH-40). Another unit's —
    another workflow's bare decision included — is not the unit's
    (D7, ``owned``)."""
    from ..decisions import decisions_list

    pairs = decisions_list(root, cycle=cycle)
    return [
        (qualified, record)
        for qualified, record in pairs
        if record.get("choice") in ("revise", "hold", "direct")
        and owned(str(qualified).split("@", 1)[0], unit, workflow, decision)
    ]


def revise_point(root, cycle: str, unit: str, workflow: str, decision: str = "") -> str:
    """The settled time of the unit's newest ``revise`` or ``hold``;
    records of runs started before it no longer count (D3)."""
    newest = ""
    for _qualified, record in revise_records(root, cycle, unit, workflow, decision):
        settled = str(record.get("settled", "") or "")
        if settled > newest:
            newest = settled
    return newest


def amendment_point(root, cycle: str) -> str:
    """The received stamp of the newest active amendment request of the
    cycle, ``""`` when none stands — the point from which done is counted
    for the feature frame's amendment run, read beside
    :func:`revise_point` by the same mechanism (ORCH-1492): a settled
    ``spec-gap`` ``amend`` reopens the stages the two pages name, and the
    survey counts as done only the entries made after its request's
    receipt. Reads the one typed query, cycle-scoped
    (:func:`requests.amendments_active`); the request store's own errors
    rise, as the stores' do."""
    from ..requests import amendments_active

    newest = ""
    for record in amendments_active(root, cycle):
        received = str(record.get("received", "") or "")
        if received > newest:
            newest = received
    return newest


def retry_guidance(root, cycle: str, unit: str, subject, workflow: str,
                   decision: str = "") -> str:
    """ORCH-206: the note of the unit's newest settled ``retry`` of a
    ``blocked`` decision, as the next run's ``config.guidance`` — the note
    reaches the blocked step's task once, as the person's word in it, and
    nothing done is reopened (``config.revise`` stays ``{}``; a ``retry``
    is no revise).

    ORCH-634, ORCH-636: the note of the unit's newest settled ``spec-gap``
    decision whose choice is ``not-a-gap`` is the second source — the newest
    settlement of the two wins, handed on by the same rule. A note blank
    after ``strip()`` is no note: the settlement still governs and still
    ends older notes, and it hands nothing.

    The note is handed on once per settled decision: it ends when a later
    close of the unit has run — a stage entry of the unit's closure stamped
    after the settlement — or when a newer decision of the unit's was
    settled, a newer ``retry`` (the newest note wins) or a newer
    revise-family settlement alike. The caller's own ``--guidance`` wins
    where both stand; this answers only the note.
    """
    from ..cycles import closure_read
    from ..decisions import decisions_list
    from ..store import root_of

    root = root_of(root)
    if not cycle:
        return ""
    newest, note = "", ""
    sources = (("blocked", "retry"), ("spec-gap", "not-a-gap"))
    for kind, choice in sources:
        for qualified, record in decisions_list(root, cycle=cycle, kind=kind):
            if str(record.get("choice", "")) != choice:
                continue
            if not owned(str(qualified).split("@", 1)[0], unit, workflow, decision):
                continue
            settled = str(record.get("settled", "") or "")
            if settled > newest:
                text = str(record.get("note", "") or "")
                newest, note = settled, ("" if not text.strip() else text)
    if not newest:
        return ""
    latest = newest
    closure = closure_read(root, cycle, workflow, subject) or {}
    for entry in (closure.get("stages") or {}).values():
        at = str((entry or {}).get("at", "") or "") if isinstance(entry, dict) else ""
        if at > latest:
            latest = at
    for _qualified, record in revise_records(root, cycle, unit, workflow, decision):
        settled = str(record.get("settled", "") or "")
        if settled > latest:
            latest = settled
    return "" if latest > newest else note
