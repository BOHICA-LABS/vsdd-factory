"""The stages the tool judges, in every frame that has a perimeter (plan
widen/wave-3/survey-build.md 3.8; RS P9 a, b; RW S1a to S1e).

The rows after the survey's ``done`` and the checkpoint's ``stages``
measure each of the frame's gated stages by its registered gate now,
whatever the step records name (WR-survey-build-4), and add ``review`` —
and, for ``spec``, what each final ``intake`` record's ``data.covers``
names — to the done set, by the tool's verdict and never by a step's name.
The checkpoint row after ``assess`` holds the close by ``ctx.hold`` (RS
P15) and opens the decision ``VERDICT_ROWS`` names. The row after the
answer prints ``rounds_used`` and ``waived`` on path A and fills
``config.frame``'s ``items``, ``ui`` and ``scenario_rounds_used`` for the
specification's perimeter. The ``wave`` and ``verify`` closes are their
frames' own close rules, which judge the verdict at the commit of ``ref``
and need ``standing``; the story's is built.
"""

from __future__ import annotations

__all__: list[str] = []

#: The frames the rows judge: a perimeter that is not the story's, and not
#: one of the two frames whose close rule judges the verdict itself.
JUDGED = ("spec", "plan", "ingest", "feature")


def _gated_stages(ctx, *, survey: bool) -> None:
    """3.8 (WR-survey-build-4): each of the frame's gated stages is
    measured by its registered gate now, whatever the step records and
    closure entries name — the plan's ``schedule`` is done by the plan
    gate's passing, not by a step that happened to be named ``schedule``.
    The row asks no gate for a known reference: the frame ``ingest``'s
    one gated stage is the script's ``coverage`` row, a project row
    (workflows/ingest.js: ``modes: ['project']``), the reference close
    rule reads no gate, and the skip asks ``surveys/ingest.py``'s
    ``_reference_skip`` (of the project root, the subject and the run's
    id), not the frame's mode, at this row's survey and checkpoint step
    alike (widen-survey-build-r6-C1-1: without the skip, a
    closed reference unit's ``--wait 0`` checkpoint answered the gate's
    pending line over ``status: done``). The skip is a known reference's
    alone (ORCH-967): the run record and the reference's real path are the
    function's own questions, so a member's project run keeps its gate.
    The frame's done step itself (``done.stages``,
    which ``survey_done`` and ``checkpoint_stages`` run before the rows)
    asks the same function and measures no gate for a known reference
    either, so the reference survey opens on a project whose
    specification is approved; a hub member's project run, by ``--repo``
    or by ``--subject``, asks its gate at the row and at the done step
    exactly as any project run's — the callers ask the one home
    (co-final-product-63-r2-C1-1), so a run whose configuration does not
    read measures its gate too, as the base's answer does.
    A gate the done step measured already stands (its answer is reused, not
    taken again). The done stages are updated in place: ``survey_done``
    aliased ``ctx.output['_done']`` to this very list, and a list the row
    replaced would lose every stage the rows after this one append
    (WR-survey-build-4's regression at the survey). A gate that has not
    answered is no done stage (WR-survey-build-C2-2): at the survey a
    pending gate answers the gates' own pending object and keeps the run and
    the lock (path D) and a failed gate is a checked end, as the done step's
    are; in the checkpoint a pending gate holds with a line naming the gate
    and the retry, and an ok-false gate's error is loud in
    ``ctx.errors``."""
    if not ctx.frame.gates:
        return
    if ctx.frame.workflow == "ingest":
        from .ingest import _reference_skip

        if _reference_skip(ctx.root, ctx.subject, ctx.run_id):
            return
    from ...gates.jobs import clamp_wait
    from . import Stop
    from .done import _measure

    done = ctx.measured.setdefault("done", [])
    gates = dict(ctx.measured.get("gates") or {})
    wait = clamp_wait(ctx.inv.wait) if ctx.inv is not None else 0
    retry = ctx.inv.retry_command() if ctx.inv is not None else ""
    pending = failed = ""
    for stage, gate in ctx.frame.gates:
        answer = gates.get(gate)
        if answer is None:  # not measured with the records already
            answer = _measure(ctx.root, gate, ctx.subject, ctx.run_id, wait, retry)
            if answer is None:  # the gate is not registered: not done
                continue
            gates[gate] = answer
        if str(answer.get("state", "") or "") == "pending":
            pending = pending or gate
            done[:] = [one for one in done if one != stage]
            continue  # a gate that has not answered is no done stage
        if not answer.get("ok"):
            failed = failed or gate
            done[:] = [one for one in done if one != stage]
            continue
        if answer.get("passed") is False:  # measured and failed: not done
            done[:] = [one for one in done if one != stage]
            continue
        if stage not in done:
            done.append(stage)
    ctx.measured["gates"] = gates
    if not survey:
        if pending:
            ctx.errors.append(f"the {pending} gate has not answered: run "
                              f"`{retry}` to measure it again")
        if failed:
            ctx.errors.append(str(gates[failed].get("error", "") or "")
                              or f"the {failed} gate did not pass")
        return
    if pending:
        ctx.output = {"ok": True, "state": "pending", "retry": retry}
        raise Stop("", code=0)
    if failed:
        raise Stop(str(gates[failed].get("error", "") or "")
                   or f"the {failed} gate did not pass")


def _survey_gated_stages(ctx) -> None:
    """The survey's gated stages, measured now (3.8)."""
    _gated_stages(ctx, survey=True)


def _checkpoint_gated_stages(ctx) -> None:
    """The checkpoint's gated stages, measured now (3.8)."""
    _gated_stages(ctx, survey=False)


def _judge_subject(ctx) -> tuple[str, str]:
    """The one subject rule of the judged frames' project runs
    (WR-wf-ingest-C2-3, one function so a fourth reader cannot choose its
    own): the verdict is read at the subject the run's own records carry —
    ``ctx.subject``, the member's name for a member's own run (ORCH-903)
    and ``''`` for a hub-level or single project's run — and the waivers
    are the decision unit's, what the person settles on
    ``finding.<subject or workflow>``: ``finding.<member>`` for a member's
    own run, ``finding.<workflow>`` for a hub-level run and a single
    project (topics/verdicts.md). Answers ``(read at, waivers at)``."""
    return ctx.subject, ctx.subject or ctx.frame.workflow


def _fast_route_no_decision(ctx) -> bool:
    """WR-wf-feature-2: a ``feature`` frame whose cycle runs a fast route
    closes with no decision — the frame module's own statement of that
    (``feature.decision_kind``, D8), the reading its close_rule makes before
    it asks ``_fast_close``. No review runs on a fast route, so the review
    verdict cannot judge the close; the close is close_rule's own."""
    if ctx.frame.workflow != "feature":
        return False
    kind_fn = getattr(ctx.module, "decision_kind", None)
    return kind_fn is not None and kind_fn(ctx) == ""


def _cycle_kw(ctx) -> dict:
    """The judged-cycle keyword of the frame's verdict reads: the cycle is
    named only where the ctx carries one, so a double written to the base's
    signature, and a reader whose ctx has no cycle, read as the base read —
    the one open cycle (fix-feature-close-packet-C2-1)."""
    cycle = getattr(ctx, "cycle", "")
    return {"cycle": cycle} if cycle else {}


def _stages_row(ctx) -> None:
    """``review`` is done — and counts for the close — by the tool's
    verdict of every review loop of the frame (ORCH-754), the unit's own
    and each loop beside it that ``packet.REVIEW_LOOPS`` names; ``spec``
    also holds what the final ``intake`` records' ``data.covers`` names,
    and the ``scenarios`` verdict (RW S1d; WR-survey-build-4). Runs for the
    survey's done step and, the same judgement, for the checkpoint's stages
    step."""
    from .. import verdicts
    from ..store import StoreError
    from ..unit_outcome import verdict_closes

    if ctx.frame.workflow not in JUDGED:
        return
    read_at, waivers_at = _judge_subject(ctx)
    try:
        # The verdict is read at the subject the run's own records carry —
        # the review records of every judged frame's project run answer ''
        # (spec.js UNIT, plan.js's and ingest.js's converge subject), so the
        # workflow name itself finds no record — and the waivers are the
        # decision unit's (WR-wf-ingest-C2-3; topics/verdicts.md).
        verdict = verdicts.verdict(ctx.root, read_at, workflow=ctx.frame.workflow,
                                   waivers_from=waivers_at, **_cycle_kw(ctx))
    except (StoreError, ValueError) as exc:  # 5.1: the fault is named
        ctx.errors.append(f"the review verdict cannot be read: {exc}")
        return
    faults: list = []
    others = _other_loops(ctx, faults)
    closes = verdict_closes(verdict, _perimeter(ctx)) and not faults
    for _name, other_at, other in others:
        if _loop_owed(ctx, other, other_at, faults) \
                and not verdict_closes(other, _perimeter(ctx)):
            closes = False
    owed = _scenario_close_owed(ctx, others, faults)
    if faults:
        ctx.errors.extend(faults)  # 5.1: named; the stage answers not done
    done = ctx.measured.setdefault("done", [])
    if _review_stands(ctx):
        if closes and "review" not in done:
            done.append("review")
    elif "review" in done and not _review_stage_played(ctx):
        # No record of the frame's own review loop of a run begun at or
        # after the settlement stands (ORCH-1967): a `review` done.stages
        # counted from the closure's kept entry leaves the done set too —
        # a `review` a run's own final stage record earns stays.
        done[:] = [one for one in done if one != "review"]
    if owed:
        # co-final-product-374-r2-C1-2's survey half: the close is held
        # with `the scenario review has no pass on record since the
        # person's revise`, and the written workflow plays the scenario
        # loop only inside the review's block (workflows/spec.js:
        # `if (todo('review'))`) — `review` leaves the done set, the
        # verdict's, the closure's kept entry and a run's own alike, so
        # the hold's sentence is true: the next run enters the review
        # block and runs the scenario review.
        done[:] = [one for one in done if one != "review"]
    if ctx.frame.workflow == "spec":
        for name in _intake_covers(ctx.root, ctx.run_id):
            if name not in ctx.measured.setdefault("done", []):
                ctx.measured["done"].append(name)
        for _name, _other_at, other in others:
            if _other_loop_stands(ctx, other):
                done = ctx.measured.setdefault("done", [])
                if "scenarios" not in done:
                    done.append("scenarios")


def _review_stands(ctx) -> bool:
    """Whether the verdict's ``review`` may stand in the done set (the rider
    of co-final-product-285-r3-C2-4). A settled ``revise``, ``hold`` or
    ``direct`` of the unit clears the run's measurement (D3: the run's
    measurement then redoes the cleared stages) — ``done.stages`` answers
    it, and where no record of the frame's own review loop of a later run
    stands, a ``review`` it counts from the closure's kept entry leaves the
    done set with it, a ``review`` a run's own final stage record earns
    staying (ORCH-1967). For the ``spec`` and ``feature`` frames the verdict's
    ``review`` stands, past such a settlement, only where a record of the
    frame's own review loop — a ``review-`` step whose subject is the
    unit's, never the scenario loop's ``scenarios`` (ORCH-1968) — of a run
    of this cycle begun at or after ``done.revise_point`` stands; the one
    exception keeps the cap's road open: where the frame's own loop stands
    at its cap with the person's granted pass spent (``_own_loop_at_cap``),
    a scenario-loop record of a run begun at or after the settlement stands
    for the review too. Whatever stage the settlement names, named or by
    default the review, the standing of the ``review`` rests on the run
    walk alone, and where no such record stands the row takes a ``review``
    ``done.stages`` counted out of the done set as well (ORCH-1967); while
    the scenario close is owed (``_scenario_close_owed``) the row holds no
    ``review`` in the done set at all. The other frames keep the verdict's
    word alone."""
    if ctx.frame.workflow not in ("spec", "feature"):
        return True
    cycle = getattr(ctx, "cycle", "")
    if not cycle:
        return True
    from .done import revise_point

    unit = getattr(ctx, "subject", "") or ctx.frame.workflow
    stamp = revise_point(ctx.root, cycle, unit, ctx.frame.workflow,
                         ctx.frame.decision)
    if not stamp:
        return True
    return _review_record_stands(ctx, stamp)


def _review_stage_played(ctx) -> bool:
    """Whether a final done ``review`` stage record of a run of this cycle
    begun at or after the settlement — the row's own run among them —
    stands: a ``review`` done.stages counted from such a record is the
    run's own walked work and stays in the done set; only a ``review``
    counted from the closure's kept entry leaves when no record of the
    frame's own review loop stands (ORCH-1967)."""
    from ..runs import runs_list
    from ..steps import steps_list
    from .done import _final_done, revise_point

    cycle = getattr(ctx, "cycle", "")
    if not cycle:
        return True
    unit = getattr(ctx, "subject", "") or ctx.frame.workflow
    stamp = revise_point(ctx.root, cycle, unit, ctx.frame.workflow,
                         ctx.frame.decision)
    ids = [str(getattr(ctx, "run_id", "") or "")]
    for record in runs_list(ctx.root, workflow=ctx.frame.workflow,
                            subject=getattr(ctx, "subject", "")):
        if str(record.get("cycle", "")) != cycle:
            continue  # this unit's records, not another cycle's (plan 3.5)
        started = str(record.get("start", "") or "")
        if stamp and started and started < stamp:
            continue
        ids.append(str(record.get("id", "")))
    for run_id in ids:
        if run_id and "review" in _final_done(ctx.root, run_id, steps_list):
            return True
    return False


def _review_record_stands(ctx, stamp: str) -> bool:
    """A record of the frame's OWN review loop of a run begun at or after
    ``stamp`` stands — the run walk ``done.stages`` itself reads, this
    cycle's runs of the frame's workflow and subject, a record's step name
    one of the review loops' (the ``review-`` prefixed step names every
    loop's passes carry) and its step's subject the unit's own, never the
    scenario loop's ``scenarios``: the scenario loop beside the frame's own
    is ``_other_loops``' row, and its records stand for its own verdict,
    not for the frame's review (ORCH-1968). The one exception keeps the
    cap's road open: where the frame's own loop stands at its cap with the
    person's granted pass spent (:func:`._own_loop_at_cap`), the script
    plays no pass of it any more, and a scenario-loop record of a run begun
    at or after the settlement stands for the review too (ORCH-1968's cap
    world: without it a cycle whose loop is at its cap never reaches the
    person again). The walk holds the row's own run: the checkpoint reads
    the run's cycle, subject and workflow off the run record itself and a
    survey creates its run in the cycle it answers, so no reading of the
    row's own run beside the walk answers a record the walk does not
    hold."""
    from ..runs import runs_list
    from ..steps import steps_list

    cycle = getattr(ctx, "cycle", "")
    subject = getattr(ctx, "subject", "")
    candidates: list[str] = []
    for record in runs_list(ctx.root, workflow=ctx.frame.workflow,
                            subject=subject):
        if str(record.get("cycle", "")) != cycle:
            continue  # this unit's records, not another cycle's (plan 3.5)
        started = str(record.get("start", "") or "")
        if stamp and started and started < stamp:
            continue
        candidates.append(str(record.get("id", "")))
    for run_id in candidates:
        for record in steps_list(ctx.root, run_id):
            step = record.get("step") or {}
            name = str(step.get("name", "") or "")
            if not name.startswith("review-"):
                continue
            if str(step.get("subject", "") or "") == "scenarios":
                continue  # the scenario loop's record, not the frame's own
            return True
    return _own_loop_at_cap(ctx) and _scenario_record_stands(ctx, stamp)


def _own_loop_at_cap(ctx) -> bool:
    """Whether the frame's own review loop stands at its cap and the
    person's granted pass is spent (ORCH-1968's cap road):
    ``verdicts.rounds_used`` at or past ``verdicts.cap_of`` with
    :func:`._person_pass_stands` False — while the grant stands the pass is
    still to be played, and a loop under its cap can play one."""
    from .. import verdicts
    from ..store import StoreRefused

    read_at, _waivers_at = _judge_subject(ctx)
    try:
        rounds = verdicts.rounds_used(ctx.root, read_at,
                                      workflow=ctx.frame.workflow,
                                      **_cycle_kw(ctx))
    except (StoreRefused, ValueError):
        return False
    if rounds < verdicts.cap_of(ctx.root, ctx.frame.workflow):
        return False
    return not _person_pass_stands(ctx)


#: The ``spec`` stages the written workflow lists at or before ``scenarios``
#: (workflows/spec.js's ``STAGES``, tied to this table by
#: test_scenarios_redo_ties_the_workflow_stages):
#: a settlement naming one of them owes the scenario loop's own work again,
#: so the scenario verdict's ``scenarios`` stands in the done set only past
#: a record of that loop's step of a run begun at or after the settlement
#: (ORCH-1967). A settlement naming a stage after ``scenarios`` — ``ux``,
#: ``checks``, the review, the default — leaves the verdict's
#: ``scenarios`` standing.
SCENARIOS_REDO = frozenset({
    "intake", "domain", "contracts", "architecture", "feasibility",
    "assessments", "scenarios",
})

#: The ``feature`` frame's twin of ``SCENARIOS_REDO`` (ORCH-2177): the
#: stages the written feature workflow lists at or before
#: ``evolve-scenarios`` (workflows/feature.js's ``todo`` walk, tied to this
#: table by test_feature_scenarios_redo_ties_the_workflow_stages in
#: tests/unit/test_co_final_product_412_round.py): a settlement naming one
#: of them owes the feature frame's scenario loop its end the same way a
#: ``spec`` frame's does.
FEATURE_SCENARIOS_REDO = frozenset({
    "delta", "story-draft", "evolve", "evolve-architecture",
    "evolve-properties", "evolve-clones", "evolve-port", "evolve-scenarios",
})


def _scenarios_redo(ctx) -> frozenset:
    """The stage set the frame's workflow owes: the ``spec`` workflow's
    ``SCENARIOS_REDO`` or, in the ``feature`` frame, its twin
    ``FEATURE_SCENARIOS_REDO`` (ORCH-2177). Every workflow but
    ``feature`` reads ``SCENARIOS_REDO``, the base's set, so their
    answers are the base's."""
    return FEATURE_SCENARIOS_REDO \
        if ctx.frame.workflow == "feature" else SCENARIOS_REDO


def _scenarios_stands(ctx) -> bool:
    """Whether the scenario verdict's ``scenarios`` may stand in the done
    set (ORCH-1967, the ``spec`` frame's overlay). With no settlement of
    the unit standing, it stands by the verdict alone. Where a settled
    ``revise``, ``hold`` or ``direct`` names ``scenarios`` — or a stage the
    written workflow lists before it (``SCENARIOS_REDO``) — it stands only
    where a run of this cycle begun at or after that settlement holds the
    scenario loop's step record again, as the frame's own ``review`` stands
    only past a record of its own loop; the settlement that owes the loop
    is the newest one naming it, whatever later settlements name
    (ORCH-2104)."""
    stamp = _scenario_stamp(ctx)
    if not stamp:
        return True
    return _scenario_record_stands(ctx, stamp)


def _scenario_stamp(ctx) -> str:
    """The newest settled ``revise``, ``hold`` or ``direct`` that owes the
    scenario loop its end — one naming ``scenarios`` or a stage the frame's
    workflow lists before it (:func:`._scenarios_redo`: the ``spec``
    workflow's ``SCENARIOS_REDO`` or the feature frame's
    ``FEATURE_SCENARIOS_REDO``, ORCH-2177) — or ``''`` where no
    settlement stands or none names the loop (ORCH-1967;
    co-final-product-374-r2-C1-2). The newest settlement NAMING the loop:
    a later settlement that names another stage or none — a ``direct``
    settled on the unit's blocked decision reads as the review — lifts
    nothing, so the loop stays owed until a run has replayed it since the
    person's word (ORCH-2104). Two naming settlements cannot stand at once
    through the decision store: the ``stage`` key rides the unit's own
    ``spec`` decision alone, and that decision's second settle replaces its
    record — the newest of the naming records is then the person's last
    word that names (co-final-product-374-r3-C1-3, shown by
    test_two_settlements_name_through_the_units_own_decision)."""
    cycle = getattr(ctx, "cycle", "")
    if not cycle:
        return ""
    from .done import revise_records

    unit = getattr(ctx, "subject", "") or ctx.frame.workflow
    records = revise_records(ctx.root, cycle, unit, ctx.frame.workflow,
                             ctx.frame.decision)
    newest = ""
    for _qualified, record in records:
        stage = str((record.get("values") or {}).get("stage", "") or "review")
        if stage not in _scenarios_redo(ctx):
            continue  # a settlement naming another stage or none is not owed
        settled = str(record.get("settled", "") or "")
        if settled > newest:
            newest = settled
    return newest


def _other_loop_stands(ctx, other) -> bool:
    """Whether a review loop beside the frame's own (:func:`._other_loops`,
    the scenario loop) stands in the done set and counts for the close
    (ORCH-754; co-final-product-374-r2-C1-2): its verdict closes, and —
    where the newest settlement owes the scenario loop its end — a run
    begun at or after the settlement holds the scenario loop's step record
    again, as the frame's own ``review`` stands only past a record of its
    own loop."""
    from ..unit_outcome import verdict_closes

    if not verdict_closes(other, _perimeter(ctx)):
        return False
    return _scenarios_stands(ctx)


def _scenario_record_stands(ctx, stamp: str) -> bool:
    """A scenario-loop step record of a run begun at or after ``stamp``
    stands — the same walk ``_review_record_stands`` reads, the step's
    subject the scenario loop's own ``scenarios`` and its name one of the
    review loops'."""
    from ..runs import runs_list
    from ..steps import steps_list

    cycle = getattr(ctx, "cycle", "")
    subject = getattr(ctx, "subject", "")
    for record in runs_list(ctx.root, workflow=ctx.frame.workflow,
                            subject=subject):
        if str(record.get("cycle", "")) != cycle:
            continue  # this unit's records, not another cycle's (plan 3.5)
        started = str(record.get("start", "") or "")
        if stamp and started and started < stamp:
            continue
        for step in steps_list(ctx.root, str(record.get("id", ""))):
            named = step.get("step") or {}
            if str(named.get("subject", "") or "") == "scenarios" \
                    and str(named.get("name", "") or "").startswith("review-"):
                return True
    return False


def _scenario_close_owed(ctx, others, faults: list) -> bool:
    """Whether :func:`._other_loop_holds` holds the close with `the
    scenario review has no pass on record since the person's revise`: a
    loop beside the frame's own is owed its end (:func:`._loop_owed`), the
    settlement owes the scenario loop its end (:func:`._scenario_stamp`)
    and no run of this cycle has replayed the loop since (:func:
    `._scenario_record_stands`). The survey's done set follows the close
    (co-final-product-374-r2-C1-2's survey half): while this answers True
    the row holds no `review` in the done set, so the next run's survey
    leaves the review block to do, as the close's hold line asks; the
    block's passes then answer to the scenario loop's own count,
    :func:`._scenario_rounds`, read beside this rule
    (co-final-product-374-r3-C1-1). A fault of the reads is named in
    `faults` (5.1), never swallowed, once: the asks this helper makes
    beside the closes loop are read into a list of their own and only a
    line the closes loop has not named is passed on
    (co-final-product-374-r3-C1-3)."""
    stamp = _scenario_stamp(ctx)
    if not stamp or _scenario_record_stands(ctx, stamp):
        return False
    mine: list = []
    owed = False
    for _name, read_at, other in others:
        if _loop_owed(ctx, other, read_at, mine):
            owed = True
    for line in mine:
        if line not in faults:
            faults.append(line)
    return owed


def _other_loops(ctx, faults: list) -> list:
    """The frame's review loops beside the unit's own — the rows after the
    first of ``packet.REVIEW_LOOPS``, the one table the packet reads
    (ORCH-754). Answers ``[(loop, read_at, verdict)]``; a verdict that
    cannot be read is named in ``faults`` and answers no verdict, and a
    frame whose run runs no review answers none (WR-wf-feature-2)."""
    from .. import verdicts
    from ..store import StoreError
    from .packet import review_loops

    if _fast_route_no_decision(ctx):  # WR-wf-feature-2: no review, no verdict
        return []
    loops = []
    for loop, read_at, waivers_at in review_loops(ctx)[1:]:
        try:
            loops.append((loop, read_at,
                          verdicts.verdict(ctx.root, read_at,
                                           workflow=ctx.frame.workflow,
                                           waivers_from=waivers_at,
                                           **_cycle_kw(ctx))))
        except (StoreError, ValueError) as exc:  # 5.1: the fault is named
            faults.append(f"the {loop} review verdict cannot be read: {exc}")
    return loops


def _loop_owed(ctx, verdict, read_at: str, faults: list) -> bool:
    """Whether the loop is owed its end (ORCH-754): a counted pass stands,
    or — with none — the frame's perimeter holds the loop's items (the
    hidden scenarios, ``gates.gate_spec.items``; the landed builders'
    projects hold none, so no landed close moves). An unreadable item list
    is named in ``faults``, and the loop is owed: a review that cannot be
    shown unowed is owed its end."""
    if int(verdict.get("passes") or 0) > 0:
        return True
    from ...gates.gate_spec import items as gate_items

    items = gate_items(ctx.root, ctx.frame.workflow, read_at, **_cycle_kw(ctx))
    if items is None:
        faults.append(f"the {read_at} items cannot be read: the {read_at} "
                      "review is owed its end")
        return True
    return bool(items)


# The stages a done intake step may claim, by the step's name — the claiming
# agent's scope (co-spec-late-C1-8): the product-owner's ``intake`` its three
# stages, the architect's ``intake-retry1`` its two; an intake step of any
# other name claims nothing. The script keeps the same names in its CLAIMABLE
# table (workflows/spec.js, read by readCovers); the test
# test_intake_scope_ties_spec_claimable ties the two tables row for row.
INTAKE_SCOPE = {
    "intake": ("domain", "contracts", "scenarios"),
    "intake-retry1": ("architecture", "assessments"),
}


def _intake_covers(root, run_id: str) -> list:
    """The stages a done intake step claimed, a name kept only within the
    claiming agent's scope (``INTAKE_SCOPE``): a claim outside it is ignored,
    as the script's ``readCovers`` ignores it, so an out-of-scope claim
    stored in one run cannot skip a stage of the other agent when the run is
    resumed and the done list is read back."""
    from ..steps import steps_list

    covers: list = []
    for record in steps_list(root, run_id):
        name = str((record.get("step") or {}).get("name", ""))
        scope = INTAKE_SCOPE.get(name)
        if scope is None or record.get("status", "") != "done":
            continue
        data = record.get("data") or {}
        values = data.get("covers")
        if isinstance(values, list):
            covers.extend(item for item in map(str, values) if item in scope)
    return covers


def _runs_no_review(ctx) -> bool:
    """Whether the review verdict row must not judge this run: a reference
    ingest — the frame ``ingest`` whose subject is no member's name, the
    frame's own mode (``state/surveys/ingest.py::reference_run``, ORCH-903
    way (A)) — runs no review (the workflow's ``review`` row has modes
    ``['project']`` only) and closes with no decision (D8,
    ``decision_kind``), so no counted pass can ever stand and the row
    would hold the close for ever (ORCH-173; the orchestrating session's
    ruling of 2026-12-02: the review verdict judges a run that has a
    review). A member's project run has a review, and its records carry
    the member's name: the row judges it."""
    from .ingest import reference_run

    return ctx.frame.workflow == "ingest" and reference_run(ctx.root,
                                                            ctx.subject)


def _review_verdict(ctx) -> None:
    """The close is judged by the verdict (RS P9 a's table): ``converged``
    closes; a blocked cap closes at the specification and the release
    perimeters and holds elsewhere, opening what ``VERDICT_ROWS`` names;
    another blocked verdict holds and opens; no counted pass holds. The
    hold is a line in ``ctx.hold`` (P15); the unit stays open."""
    from .. import verdicts
    from ..cycles import cycle_dir
    from ..store import StoreError
    from ..unit_outcome import VERDICT_ROWS, verdict_closes
    from .packet import open_unit_decision

    if _fast_route_no_decision(ctx):  # WR-wf-feature-2: no decision, no verdict
        return
    if ctx.frame.workflow not in JUDGED:
        return
    if _runs_no_review(ctx):
        return
    read_at, waivers_at = _judge_subject(ctx)
    unit = waivers_at  # the one rule's decision unit (r4-C1-5)
    try:
        # at the records' subject, with the decision unit's waivers, as
        # _stages_row (WR-wf-ingest-C2-3); the items read the judged cycle,
        # not the one open cycle (fix-feature-close-packet-C2-1)
        verdict = verdicts.verdict(ctx.root, read_at, workflow=ctx.frame.workflow,
                                   waivers_from=waivers_at, **_cycle_kw(ctx))
    except (StoreError, ValueError) as exc:  # 5.1: named, never silent
        ctx.hold.append(f"the review verdict cannot be read: {exc}")
        return
    if verdict_closes(verdict, _perimeter(ctx)):
        _other_loop_holds(ctx, unit)  # ORCH-754: every loop judges the close
        return
    reason = str(verdict.get("reason", "") or "")
    row = VERDICT_ROWS.get(reason)
    if row is not None and verdict.get("outcome") == "blocked":
        kind, note, summary = row
        ident = f"{kind}.{unit}"
        ctx.opened.append(open_unit_decision(
            ctx.root, cycle=ctx.cycle, kind=kind, unit=unit,
            detail={
                "summary": summary,
                "review": _finding_lines(verdict),
                "reason": note,
            },
            run=ctx.run_id,
        ))
        ctx.hold.append(
            f"the review verdict holds ({reason}): settle {ident}, packet "
            f"{cycle_dir(ctx.root, ctx.cycle) / 'decisions' / (ident + '.md')}"
        )
        return
    try:
        # the whys of the read, named: the verdict's own problems first,
        # then the rebuilt read's, without repeats — the computed verdict
        # carries none of the rebuilt whys, so the rebuilt read is asked
        # here too (5.1; fix-feature-close-packet-C2-1)
        rebuilt = verdicts.rebuilt(ctx.root, read_at,
                                   workflow=ctx.frame.workflow, cycle=ctx.cycle)
        problems = "; ".join(dict.fromkeys(
            [str(one) for one in verdict.get("problems") or []]
            + [str(one) for one in rebuilt.get("problems") or []]))
    except (StoreError, ValueError) as exc:  # 5.1: named, never silent
        problems = f"the problems cannot be read: {exc}"
    uncounted = _uncounted(ctx.root, read_at, ctx.frame.workflow)
    ctx.hold.append(
        f"the review verdict is {verdict.get('outcome', '')} "
        f"({reason or 'no_result'})"
        + (f": {uncounted}" if uncounted else "")
        + (f": {problems}" if problems else "")
    )


def _other_loop_holds(ctx, unit: str) -> None:
    """ORCH-754: the unit's own verdict having closed, every other review
    loop of the frame (:func:`.packet.review_loops`, the scenario review)
    judges the close by the one table the unit's own loop is judged by (RS
    P9 a): converged closes; a blocked cap closes at the specification; a
    loop owed its end that ended any other way holds the close, opening the
    decision ``VERDICT_ROWS`` names for a blocked verdict — a reviewer's
    blocked pass ``blocked.<unit>`` with the reason ``reviewer``, a
    specification gap ``spec-gap.<unit>`` — and, for a failed verdict,
    opening nothing the first time: the close holds and the next run
    retries the loop. The hold names the loop, its verdict (or that it has
    no pass on record) and the count against the cap, in a person's words.
    A scenario finding is printed only as its walled key and its severity,
    and the walled set is read only where a finding is printed
    (topics/walled-findings.md)."""
    from .. import verdicts
    from ..cycles import cycle_dir
    from ..store import StoreError
    from ..unit_outcome import VERDICT_ROWS, verdict_closes
    from .packet import _open_line, open_unit_decision

    for loop, read_at, other in _other_loops(ctx, ctx.hold):
        if not _loop_owed(ctx, other, read_at, ctx.hold):
            continue
        stamp = _scenario_stamp(ctx)
        if stamp and not _scenario_record_stands(ctx, stamp):
            # co-final-product-374-r2-C1-2: the settlement owes the
            # scenario loop its end and no run has replayed it — the close
            # holds, whatever the loop's records before the person's word
            # answered, so the person is never asked to approve scenarios
            # no review read since the revise.
            ctx.hold.append(
                f"the {loop} review has no pass on record since the "
                f"person's revise: the next run runs the {loop} review")
            return
        if verdict_closes(other, _perimeter(ctx)):
            continue
        reason = str(other.get("reason", "") or "")
        row = VERDICT_ROWS.get(reason)
        named = f"{loop} review"
        if row is not None and other.get("outcome") == "blocked":
            kind, note, summary = row
            open_findings = [(position, finding)
                             for position in ("blocking", "deferred")
                             for finding in (other.get(position) or [])]
            walled: set = set()
            if open_findings:  # the set is read where a finding is printed
                try:
                    walled = set(verdicts.rebuilt(ctx.root, read_at,
                                                  workflow=ctx.frame.workflow)
                                 .get("walled") or [])
                except (StoreError, ValueError) as exc:  # 5.1: named, never silent
                    ctx.hold.append(f"the {named} verdict cannot be read: {exc}")
                    return
            lines = [_open_line(position, finding, walled, ctx.root)
                     for position, finding in open_findings]
            ident = f"{kind}.{unit}"
            ctx.opened.append(open_unit_decision(
                ctx.root, cycle=ctx.cycle, kind=kind, unit=unit,
                detail={
                    "summary": f"the {named}: {summary}",
                    "review": lines,
                    "reason": note,
                },
                run=ctx.run_id,
            ))
            ctx.hold.append(
                f"the {named} verdict holds ({reason}): settle {ident}, packet "
                f"{cycle_dir(ctx.root, ctx.cycle) / 'decisions' / (ident + '.md')}"
            )
            return
        rounds = int(other.get("rounds_used") or 0)
        cap = verdicts.cap_of(ctx.root, ctx.frame.workflow)
        uncounted = _uncounted(ctx.root, read_at, ctx.frame.workflow)
        problems = "; ".join(str(problem) for problem in other.get("problems", []))
        if not int(other.get("passes") or 0):
            ctx.hold.append(
                f"the {named} has no pass on record (rounds used {rounds} "
                f"of the cap {cap}): the next run runs the {loop} review"
            )
            return
        hold_words = (f"the {named} verdict is {other.get('outcome', '')} "
                      f"({reason or 'no_result'}), rounds used {rounds} "
                      f"of the cap {cap}")
        if uncounted:
            hold_words += f": {uncounted}"
        if problems:
            hold_words += f": {problems}"
        ctx.hold.append(hold_words
                        + f": the next run retries the {loop} review")
        return


def _uncounted(root, subject: str, workflow: str) -> str:
    """The records of the run the verdict came from that did not count, and
    why — the hold names them (ORCH-256 b: a hold never ends ``failed
    (no_result)`` without telling which record did not count). A fault of
    the read is named in the hold, never swallowed (fix-review-data-C1-5).
    The last loop's run is the one the outcome came from; a skipped entry
    whose why is ``attempt`` lost a ranking and is no miss. At most three
    are named, the 600 characters a summary may have kept."""
    from .. import verdicts
    from ..store import StoreError

    try:
        rebuilt_ = verdicts.rebuilt(root, subject, workflow=workflow)
    except (StoreError, ValueError) as exc:  # 5.1: named, never silent
        return f"the records that did not count cannot be read: {exc}"
    loops = rebuilt_.get("loops") or []
    last_run = str((loops[-1] or {}).get("run", "")) if loops else ""
    entries = [
        one
        for one in rebuilt_.get("skipped", [])
        if one.get("why") != "attempt"
        and (not last_run or str(one.get("run", "")) == last_run)
    ]
    if not entries:
        return ""
    named = "; ".join(
        f"step {one.get('step', '?')} of run {one.get('run', '?')} "
        f"({one.get('why', '?')})"
        for one in entries[:3]
    )
    if len(entries) > 3:
        named += f"; and {len(entries) - 3} more"
    return f"these records did not count: {named}"


def _finding_lines(verdict: dict) -> list:
    """The open findings with both positions: blocking first, then the
    deferred (the specification's two positions, RS P9 a)."""
    lines = []
    for key, findings in (("blocking", verdict.get("blocking", [])),
                          ("deferred", verdict.get("deferred", []))):
        for finding in findings:
            lines.append(f"{key}: {finding.get('key', '')}"
                         f" ({finding.get('severity', '')})")
    return lines


def _counters_row(ctx) -> None:
    """Path A also prints ``rounds_used`` and ``waived`` from the verdict
    (RS P9 a; WR-survey-build-16: the waived of every judged frame, not the
    story's and the wave's alone); ``config.frame`` gains ``items`` for the
    specification and plan perimeters, ``architecture`` for ``spec`` and
    ``feature`` (the stored data of the newest done architecture record,
    ORCH-204) and, for ``spec``, ``ui`` and ``scenario_rounds_used``
    (RS P9 b). A corrupt record rises to the machine's path H (5.1,
    WR-survey-build-18); only a refusal is the counter's default."""
    from .. import verdicts
    from ..store import StoreRefused

    output = ctx.output
    read_at, waivers_at = _judge_subject(ctx)
    perimeter = _perimeter(ctx)
    if perimeter:
        try:
            rounds = verdicts.rounds_used(
                ctx.root, read_at,
                workflow=ctx.frame.workflow,
                **(_cycle_kw(ctx) if ctx.frame.workflow in JUDGED else {}))
            if ctx.frame.workflow in ("wave", "verify") and _direct_stands(ctx):
                # ORCH-40: while a person's direct stands, the counter is
                # capped at the cap less one, so the granted pass fits
                # (the one clamp a story's survey uses).
                rounds = verdicts.granted_rounds(
                    rounds, verdicts.cap_of(ctx.root, ctx.frame.workflow))
            elif ctx.frame.workflow in ("spec", "feature") and _person_pass_stands(ctx):
                # ORCH-256 (c): the person's answer that sends the unit back
                # to its review buys exactly one more pass; while it stands
                # and no run has yet spent it, the counter is capped at the
                # cap less one, as the wave's direct is.
                rounds = verdicts.granted_rounds(
                    rounds, verdicts.cap_of(ctx.root, ctx.frame.workflow))
            output["rounds_used"] = rounds
        except (StoreRefused, ValueError):
            pass  # the counter is not worth a fault
    if ctx.frame.workflow == "story" and output.get("units"):
        output["waived"] = list(output["units"][0].get("waived", []))
    elif ctx.frame.workflow == "wave" and ctx.subject:
        try:
            output["waived"] = verdicts.waivers(ctx.root, ctx.subject)
        except (StoreRefused, ValueError):
            output["waived"] = []
    else:
        try:
            output["waived"] = verdicts.waivers(ctx.root, waivers_at)
        except (StoreRefused, ValueError):
            output["waived"] = []
    config_frame = ((output.get("config") or {}).get("frame") or {})
    if perimeter not in ("spec", "plan"):
        return
    if ctx.frame.workflow in ("spec", "feature"):
        # The stored architecture data rides the frame (D5; ORCH-204): the
        # two lists a resumed run reads, or the not-established form.
        config_frame["architecture"] = _stored_architecture(ctx)
    items = verdicts.items(ctx.root, ctx.frame.workflow, waivers_at)
    if items is None:
        config_frame["items"] = []
        ctx.output.setdefault("config", {}).setdefault("notes", []).append(
            "the loop items cannot be named for this unit"
        )
    else:
        config_frame["items"] = list(items)
    if ctx.frame.workflow == "spec":
        config_frame["ui"] = _project_ui(ctx.root)
        try:
            config_frame["scenario_rounds_used"] = _scenario_rounds(ctx, "spec")
        except (StoreRefused, ValueError):
            config_frame["scenario_rounds_used"] = 0
    elif ctx.frame.workflow == "feature":
        # ORCH-258: the feature frame's survey writes the scenarios loop's
        # count as the spec frame's does — the one reading,
        # ``rounds_used`` at the subject scenarios with the workflow
        # feature — so a feature cycle's scenarios loop ends at its cap
        # across runs instead of starting at zero every run.
        try:
            config_frame["scenario_rounds_used"] = _scenario_rounds(ctx, "feature")
        except (StoreRefused, ValueError):
            config_frame["scenario_rounds_used"] = 0
    ctx.output["config"]["frame"] = config_frame


def _stored_architecture(ctx) -> dict | bool:
    """The data of the newest done architecture step record of the unit
    (``architecture`` for ``spec``, ``evolve-architecture`` for ``feature``),
    read the way the done list reads the records: the run's own and every run
    of this workflow and unit in this cycle, none begun before the newest
    settled ``revise`` or ``hold``, the record of the highest file time
    winning (D1, D2, D5). ``False`` — the frame's not-established form — when
    no done record holds the two lists as arrays: a record written before the
    lists were always returned. The assessment steps are told to establish
    the answer from the architecture and the brief then, never handed an
    input that is missing (ORCH-204)."""
    from ..runs import run_read, runs_list
    from ..steps import steps_dir
    from ..store import read_record
    from .done import revise_point

    name = "architecture" if ctx.frame.workflow == "spec" else "evolve-architecture"
    stamp = revise_point(ctx.root, ctx.cycle, ctx.subject or ctx.frame.workflow,
                         ctx.frame.workflow, ctx.frame.decision)
    runs: list[str] = []
    for record in runs_list(ctx.root, workflow=ctx.frame.workflow, subject=ctx.subject):
        if str(record.get("cycle", "")) != ctx.cycle:
            continue  # this unit's records, not another cycle's (plan 3.5)
        if stamp and str(record.get("start", "")) < stamp:
            continue
        runs.append(str(record.get("id", "")))
    mine = run_read(ctx.root, ctx.run_id)
    if mine is not None:
        runs.append(str(mine.get("id", "")))
    best: tuple[tuple[int, str], dict] | None = None
    for run_id in runs:
        directory = steps_dir(ctx.root, run_id)
        if not directory.is_dir():
            continue
        for path in directory.rglob("*.json"):
            record = read_record(path, "step-record") or {}
            step_name = str((record.get("step") or {}).get("name", "") or "")
            if step_name.split("-retry", 1)[0] != name or record.get("status", "") != "done":
                continue
            key = (path.stat().st_mtime_ns, str(path))
            if best is None or key > best[0]:
                best = (key, record)
    if best is None:
        return False
    data = best[1].get("data")
    if isinstance(data, dict) and isinstance(data.get("clones_required"), list) \
            and isinstance(data.get("port_candidates"), list):
        return data
    return False


def _direct_stands(ctx) -> bool:
    """Whether a person's ``direct`` — a settled ``revise`` — or a ``hold``
    stands for the unit (ORCH-40): the same reading ``config.revise``
    answers, by the one record walk."""
    from .done import revise_records

    return bool(revise_records(
        ctx.root, ctx.cycle, ctx.subject or ctx.frame.workflow,
        ctx.frame.workflow, ctx.frame.decision))


def _person_pass_stands(ctx) -> bool:
    """Whether the person's answer that buys the unit one more pass still has
    the pass to buy (ORCH-256 c). What stands is what ``_direct_stands``
    reads: a settled ``revise`` on the unit's ``spec`` decision — the
    approval decision's ``revise [stage=<name>] -- <guidance>`` choice — or
    a settled ``direct`` on its ``blocked`` decision, either spelling the
    revise family's ``revise`` choice. It stands until a run other than this
    one, of the same workflow and subject, started at or after the answer was
    settled — the stamps are whole seconds, and the run that spends the grant
    is the one the survey after the settlement created — so a further run
    without a new answer of the person gets none. ``retry`` is an approved
    settlement, not the revise family, and grants no pass."""
    if not ctx.cycle:
        return False
    from .done import revise_point
    from ..runs import run_read
    from ..steps import steps_list

    newest = revise_point(
        ctx.root, ctx.cycle, ctx.subject or ctx.frame.workflow,
        ctx.frame.workflow, ctx.frame.decision)
    if not newest:
        return False
    read_at, _waivers_at = _judge_subject(ctx)
    this_run = str(getattr(ctx, "run_id", "") or "")
    run_ids = {
        str((one.get("step") or {}).get("run", ""))
        for one in steps_list(ctx.root, workflow=ctx.frame.workflow, subject=read_at)
    }
    for run_id in run_ids:
        if not run_id or run_id == this_run:
            continue  # this very run is the grant's beneficiary, not its spender
        started = str((run_read(ctx.root, run_id) or {}).get("start", "") or "")
        if started and started >= newest:
            return False
    return True


def _scenario_rounds(ctx, workflow: str) -> int:
    """The scenarios loop's count across runs (ORCH-258), the person's
    granted pass applied to it as to ``rounds_used`` (ORCH-256 c). While a
    settlement owes the loop its end and no run of the cycle has replayed
    it since (:func:`._scenario_stamp`, :func:`._scenario_record_stands`),
    the count is the granted one whether or not the person's grant still
    stands: the owed loop keeps one pass until a run has played it, so the
    written workflow's scenario loop plays the pass the hold line names
    (co-final-product-374-r3-C1-1). The count is the judged cycle's own
    (ORCH-2018)."""
    from .. import verdicts

    rounds = verdicts.rounds_used(ctx.root, "scenarios", workflow=workflow,
                                  **_cycle_kw(ctx))
    stamp = _scenario_stamp(ctx)
    if _person_pass_stands(ctx) \
            or (bool(stamp) and not _scenario_record_stands(ctx, stamp)):
        return verdicts.granted_rounds(rounds, verdicts.cap_of(ctx.root, workflow))
    return rounds


def _project_ui(root) -> bool:
    from ...config import ConfigError, load

    try:
        config = load(root / ".factory" / "factory.toml")
        return bool((config.data.get("project") or {}).get("ui", False))
    except (ConfigError, OSError):
        return False


def _perimeter(ctx) -> str:
    from ..verdicts import WORKFLOW_PERIMETER

    return WORKFLOW_PERIMETER.get(ctx.frame.workflow, "")


from . import Row  # noqa: E402

ROWS = (
    Row("survey", "done", "gated_stages", _survey_gated_stages),
    Row("checkpoint", "stages", "gated_stages", _checkpoint_gated_stages),
    Row("survey", "done", "stages", _stages_row),
    Row("checkpoint", "stages", "stages", _stages_row),
    Row("checkpoint", "assess", "review_verdict", _review_verdict),
    Row("survey", "answer", "counters", _counters_row),
)
