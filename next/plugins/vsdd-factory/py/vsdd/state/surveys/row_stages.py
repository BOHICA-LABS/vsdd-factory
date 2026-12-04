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
    ``ctx.subject``, ``''`` for a project run — and the waivers are the
    decision unit's, what the person settles on ``finding.<workflow>``
    (topics/verdicts.md). Answers ``(read at, waivers at)``."""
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


def _stages_row(ctx) -> None:
    """``review`` is done — and counts for the close — by the tool's
    verdict; ``spec`` also holds what the final ``intake`` records'
    ``data.covers`` names, and the ``scenarios`` verdict
    (RW S1d; WR-survey-build-4). Runs for the survey's done step and, the
    same judgement, for the checkpoint's stages step."""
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
                                   waivers_from=waivers_at)
    except (StoreError, ValueError) as exc:  # 5.1: the fault is named
        ctx.errors.append(f"the review verdict cannot be read: {exc}")
        return
    if verdict_closes(verdict, _perimeter(ctx)):
        done = ctx.measured.setdefault("done", [])
        if "review" not in done:
            done.append("review")
    if ctx.frame.workflow == "spec":
        for name in _intake_covers(ctx.root, ctx.run_id):
            if name not in ctx.measured.setdefault("done", []):
                ctx.measured["done"].append(name)
        try:
            scenarios = verdicts.verdict(ctx.root, "scenarios",
                                         workflow="spec")
        except (StoreError, ValueError) as exc:
            ctx.errors.append(f"the scenarios verdict cannot be read: {exc}")
            return
        if verdict_closes(scenarios, _perimeter(ctx)):
            done = ctx.measured.setdefault("done", [])
            if "scenarios" not in done:
                done.append("scenarios")


def _intake_covers(root, run_id: str) -> list:
    from ..steps import steps_list

    covers: list = []
    for record in steps_list(root, run_id):
        name = str((record.get("step") or {}).get("name", ""))
        base = name.split("-retry", 1)[0]
        if base != "intake" or record.get("status", "") != "done":
            continue
        data = record.get("data") or {}
        values = data.get("covers")
        if isinstance(values, list):
            covers.extend(str(item) for item in values)
    return covers


def _runs_no_review(ctx) -> bool:
    """Whether the review verdict row must not judge this run: a reference
    ingest — the frame ``ingest`` with a subject — runs no review (the
    workflow's ``review`` row has modes ``['project']`` only) and closes
    with no decision (D8, ``decision_kind``), so no counted pass can ever
    stand and the row would hold the close for ever (ORCH-173; the
    orchestrating session's ruling of 2026-12-02: the review verdict judges
    a run that has a review)."""
    return ctx.frame.workflow == "ingest" and bool(ctx.subject)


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
        # _stages_row (WR-wf-ingest-C2-3)
        verdict = verdicts.verdict(ctx.root, read_at, workflow=ctx.frame.workflow,
                                   waivers_from=waivers_at)
    except (StoreError, ValueError) as exc:  # 5.1: named, never silent
        ctx.hold.append(f"the review verdict cannot be read: {exc}")
        return
    if verdict_closes(verdict, _perimeter(ctx)):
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
    problems = "; ".join(str(problem) for problem in verdict.get("problems", []))
    ctx.hold.append(
        f"the review verdict is {verdict.get('outcome', '')} "
        f"({reason or 'no_result'})"
        + (f": {problems}" if problems else "")
    )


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
                workflow=ctx.frame.workflow)
            if ctx.frame.workflow in ("wave", "verify") and _direct_stands(ctx):
                # ORCH-40: while a person's direct stands, the counter is
                # capped at the cap less one, so the granted pass fits
                # (the one clamp a story's survey uses).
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
            config_frame["scenario_rounds_used"] = verdicts.rounds_used(
                ctx.root, "scenarios", workflow="spec")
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
