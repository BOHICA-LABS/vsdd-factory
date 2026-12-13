"""The built-in steps of the frame machine (plan survey-plan.md 3.1, 3.2).

Every step is ``fn(ctx)``; the frame module may carry its own function of
the same name (``survey_<step>`` / ``checkpoint_<step>``), which runs after
the built-in one, and rows registered after the step run last. A step
reports a checked end through :class:`~vsdd.state.surveys.Stop` — with an
error it ends ``ok`` false, without one the step has built the whole answer
itself (the pending object, an ended run). Only the dispatcher's ``Refuse``
(a usage error) leaves the machine.
"""

from __future__ import annotations

from ..store import StoreError
from . import Stop

__all__: list[str] = []  # the facade lists only state-api names

#: Free text arrives percent-encoded and is bounded: a decoded text over
#: this many bytes is a usage refusal (plan 5.1; D11 bounds ``run.request``
#: by the same figure).
TEXT_CAP = 1200


# ---------------------------------------------------------- survey steps ---


def survey_usage(ctx) -> None:
    """The frame's options (path J), the decoded free texts, and the hub
    refusal, before anything is read."""
    from ...cli.dispatch import Refuse, decode_text
    from ..surveys import FRAMES

    args, frame = ctx.args, ctx.frame
    texts = {
        "request": str(getattr(args, "request_uri", "") or ""),
        "guidance": str(getattr(args, "guidance_uri", "") or ""),
        "question": str(getattr(args, "question_uri", "") or ""),
    }
    for slot, raw in texts.items():
        if not raw:
            ctx.texts[slot] = ""
            continue
        if slot not in frame.options:
            raise Refuse(f"--{slot.replace('_', '-')} is not an option of survey {frame.workflow}")
        text = decode_text(raw)
        if len(text.encode("utf-8")) > TEXT_CAP:
            raise Refuse(f"the --{slot.replace('_', '-')} text is over {TEXT_CAP} bytes")
        ctx.texts[slot] = text
    amend = bool(getattr(args, "amend", False))
    if amend and "amend" not in frame.options:
        raise Refuse(f"--amend is not an option of survey {frame.workflow}")
    ctx.texts["amend"] = amend
    stage = str(getattr(args, "stage", "") or "")
    if stage and "stage" not in frame.options:
        # the parsed option is refused when the frame's options lack it
        # (WR-hub-state-21: `survey wave --stage x` is no silent ignore)
        raise Refuse(f"--stage is not an option of survey {frame.workflow}")
    intent = str(getattr(args, "intent", "") or "")
    severity = str(getattr(args, "severity", "") or "")
    if intent:
        if "intent" not in frame.options:
            raise Refuse(f"--intent is not an option of survey {frame.workflow}")
        if intent not in _intents():
            raise Refuse(f"--intent {intent!r} is not one of " + ", ".join(_intents()))
    if severity:
        if "severity" not in frame.options:
            raise Refuse(f"--severity is not an option of survey {frame.workflow}")
        if severity not in _severities():
            raise Refuse(f"--severity {severity!r} is not one of " + ", ".join(_severities()))
    ctx.texts["intent"] = intent
    ctx.texts["severity"] = severity
    subject = str(getattr(args, "subject", "") or "")
    if subject and "subject" not in frame.options:
        raise Refuse(f"--subject is not an option of survey {frame.workflow}")
    if FRAMES.get(frame.workflow) is None:  # pragma: no cover - defensive
        raise Refuse(f"no frame for {frame.workflow!r}")


def _intents() -> tuple[str, ...]:
    from .feature import INTENTS

    return INTENTS


def _severities() -> tuple[str, ...]:
    from .feature import SEVERITIES

    return SEVERITIES


def survey_marker(ctx) -> None:
    """The caller marker: only the marker is consumed here (path E)."""
    from ..surveys import Stop
    from ..callers import caller

    inv = ctx.inv
    ctx.marker = caller(inv.caller_key or "", project=ctx.root) if inv.caller_key else None
    ctx.output["next"] = route_next(ctx.root)
    if ctx.marker is None:
        raise Stop("no caller marker: the hooks are not active for this session")


def survey_preconditions(ctx) -> None:
    """The common rows plus the frame's rows (path E: unmet stops with
    every row listed, nothing written but a queued request's file)."""
    from ..preconditions import check
    from ..surveys import Stop

    ctx.cycle = _cycle_for(ctx)
    names_hook = getattr(ctx.module, "precondition_rows", None)
    rows = check(
        ctx.root,
        ctx.frame.workflow,
        subject=ctx.subject,
        cycle=ctx.cycle,
        hooks_alive=ctx.marker is not None,
        origin=(ctx.marker or {}).get("origin"),
        row_names=names_hook(ctx) if names_hook else None,
    )
    ctx.output["preconditions"] = rows
    unmet = [row for row in rows if not row["met"]]
    if unmet:
        raise Stop("; ".join(f"{row['name']}: {row['detail'] or 'unmet'}" for row in unmet))


def waiting_decision(root, decision: str, cycle: str, unit: str) -> str:
    """The bare id of the open decision that holds this unit's survey, or
    ``''`` when none does — the one search the survey's wait step and the
    route's wrap both read (ORCH-165), so the two cannot drift: the frame's
    own decision kind, then ``spec-gap``, ``blocked`` and ``finding`` as
    ``<kind>.<unit>``, in the cycle the survey reads. No cycle, no wait: a
    first feature survey has no cycle of its own yet."""
    from ..decisions import decision_status, decisions_list

    if not cycle:
        return ""
    for qualified, _record in decisions_list(root, kind=decision, cycle=cycle):
        bare = qualified.split("@", 1)[0]
        ident_subject = bare.split(".", 1)[1] if "." in bare else ""
        if ident_subject not in ("", unit):
            continue
        if decision_status(root, qualified) == "open":
            return bare
    for kind in ("spec-gap", "blocked", "finding"):
        ident = f"{kind}.{unit}"
        for qualified, _record in decisions_list(root, kind=kind, cycle=cycle):
            if qualified.split("@", 1)[0] != ident:
                continue
            if decision_status(root, qualified) == "open":
                return ident
    return ""


def survey_waits(ctx) -> None:
    """The unit's own decision is open: M1, exit 1, nothing written
    (path F). Only the run cycle's decisions wait the unit. Existing
    decisions are listed per kind, so an absent one is no refusal to
    swallow; a corrupt record read rises (5.1: path H), never a silent
    skip (WR-survey-plan-19)."""
    from ..surveys import Stop
    from ..cycles import cycle_dir

    unit = ctx.subject or ctx.frame.workflow
    blocking = waiting_decision(ctx.root, ctx.frame.decision, ctx.cycle, unit)
    if not blocking:
        return
    packet = cycle_dir(ctx.root, ctx.cycle) / "decisions" / f"{blocking}.md"
    from ..packets import settle_line as _settle_line

    raise Stop(
        f"{unit} waits on decision {blocking}: `vsdd decide {blocking} <choice> "
        f"[key=value ...] [-- note]`; the packet is {packet}. "
        + _settle_line(blocking),
        fields={"decisions": [blocking]},
    )


def survey_flush(ctx) -> None:
    """The opening flush: ``failed`` or ``partial`` is exit 1, before any
    lock (path G). A refused file is named (5.1: a corrupt record's answer
    names it, WR-survey-plan-19) — after the one home folds what stands
    behind the holdout wall for this call's caller: the paths the home
    shows are listed as today and, where it folds any, their count and
    the wall's word stand in the list for them (ruling Y1,
    co-final-product-154-r2-C1-3); a caller the wall admits reads the
    base's list byte for byte."""
    from ..artifacts import fold_behind_holdout, holdout_wall_word
    from ..surveys import Stop
    from ..commits import flush

    flushed = flush(ctx.root, f"survey {ctx.frame.workflow}")
    if not flushed["ok"] and flushed["state"] in ("failed", "partial"):
        detail = flushed.get("error") or f"the opening flush is {flushed['state']}"
        refused = [
            str(row.get("path", "")) for row in flushed.get("rejected") or []
        ]
        if refused:
            shown, walled = fold_behind_holdout(
                ctx.root, [(path, path) for path in refused], ctx.inv)
            if walled:
                shown = list(shown) + [holdout_wall_word(len(walled))]
            detail += "; the files refused: " + ", ".join(shown)
        raise Stop(detail)


def survey_begin(ctx) -> None:
    """``run_begin`` for a locking frame (D7); the lock-free rule of D11
    for the others. A hotfix cycle's lock scope names the hotfix branch
    (3.1, WR-survey-build-16) — the scopes are taken from the cycle the run
    picked, not from the standing one (WR-hub-state-6). At a hub the run
    takes the site's scopes (D5: one member's, the hub's own and every
    member's at the hub level) and the run names its ``repository``
    (hub-state 3.6). An ingest run at a hub holds the amendment when the
    specification is approved (WR-hub-state-4)."""
    from ..surveys import Stop
    from ..locks import lock_scope, run_begin

    session = (ctx.marker or {}).get("session_id", "")
    repository = str(getattr(getattr(ctx, "site", None), "name", "") or "")
    if ctx.frame.lock:
        _pick_scopes(ctx)
        begun = run_begin(
            ctx.root,
            scope=ctx.scopes[0] if ctx.scopes else _lock_scope(ctx, lock_scope),
            workflow=ctx.frame.workflow,
            subject=ctx.subject,
            session=session,
            cycle=ctx.cycle,
            repository=repository,
        )
        if not begun.get("ok"):
            holder = begun.get("holder") or {}
            raise Stop(
                "the lock is held by a live run: "
                + _holder_line(holder)
                + f" (stale at {begun.get('stale_at', '')})"
            )
        ctx.run_id = (begun.get("run") or {}).get("id", "")
        _stamp_amendment(ctx)
        request_id = str(getattr(ctx, "request_id", "") or "")
        if request_id:
            try:
                from ..runs import run_set

                run_set(ctx.root, ctx.run_id, request=request_id)
            except StoreError as exc:
                ctx.errors.append(f"the run's request could not be stored: {exc}")
        return
    run = resumable(ctx, session)
    if run is None:
        from ..runs import run_open

        run = run_open(
            ctx.root,
            workflow=ctx.frame.workflow,
            cycle=ctx.cycle,
            session=session,
            subject=ctx.subject,
            repository=repository,
            request=_run_request(ctx),
        )
    ctx.run_id = run.get("id", "")
    _stamp_amendment(ctx)


def _pick_scopes(ctx) -> None:
    """The scopes of the run, from the site the hub rows built and the
    cycle the run picked (WR-hub-state-6): a hotfix cycle's branch, else
    the site's own. Written back onto ``ctx.scopes``, which ``hub_join``
    reads."""
    site = getattr(ctx, "site", None)
    if site is None:
        return  # a corrupt configuration: the base's _lock_scope fallback
    from .. import hub as sh

    ctx.scopes = sh.scopes(ctx.root, site, branch=_cycle_hotfix_branch(ctx))


def _cycle_hotfix_branch(ctx) -> str:
    """The hotfix branch of the run's cycle, ``""`` when it is no hotfix
    cycle (the base's ``_lock_scope`` read, on the picked cycle). A reserved
    ``hotfix-<v>`` id with no record of it yet is the hotfix's scope too
    (WR-survey-upkeep-2: the opening's run and lock come before the cycle
    record exists), as the base's ``_lock_scope`` arm reads it."""
    from ..cycles import cycle_read
    from ..worktrees import WorktreeError, hotfix_branch

    record = cycle_read(ctx.root, ctx.cycle) or {}
    if str(record.get("kind", "")) == "hotfix":
        try:
            return hotfix_branch(str(record.get("id", "")))
        except ValueError as exc:
            raise WorktreeError("hotfix_id", str(exc)) from exc
    if not str(record.get("kind", "") or "") and str(ctx.cycle or "").startswith(
        "hotfix-"
    ):
        try:
            return hotfix_branch(str(ctx.cycle))
        except ValueError as exc:
            raise WorktreeError("hotfix_id", str(exc)) from exc
    return ""


def _stamp_amendment(ctx) -> None:
    """The run record carries the amendment the rows set (WR-hub-state-4)."""
    if not getattr(ctx, "amendment", False) or not ctx.run_id:
        return
    try:
        from ..runs import run_set

        run_set(ctx.root, ctx.run_id, amendment=True)
    except StoreError as exc:
        ctx.errors.append(f"the run's amendment could not be stored: {exc}")


def _lock_scope(ctx, lock_scope) -> object:
    """The lock scope of the survey's run: the project's, unless the run is
    a hotfix's — its scope names the hotfix branch (3.1). The opening
    reserves the hotfix id before the cycle record exists (5.2's write
    order: the run and the lock come first), so a reserved
    ``hotfix-<v>`` id with no record of it is the hotfix's scope too
    (WR-survey-upkeep-2)."""
    from ..cycles import cycle_read
    from .. import worktrees

    record = cycle_read(ctx.root, ctx.cycle) or {}
    kind = str(record.get("kind", "") or "")
    if kind == "hotfix":
        return lock_scope(ctx.root, branch=worktrees.hotfix_branch(
            str(record.get("id", ""))))
    if not kind and str(ctx.cycle or "").startswith("hotfix-"):
        return lock_scope(ctx.root, branch=worktrees.hotfix_branch(
            str(ctx.cycle)))
    return lock_scope(ctx.root)


def _run_request(ctx) -> str:
    """The free text a lock-free run carries, 1,200 bytes at most (D11)."""
    text = ctx.texts.get("request") or ctx.texts.get("question") or ""
    return text.encode("utf-8")[:TEXT_CAP].decode("utf-8", "ignore")


def resumable(ctx, session: str) -> dict | None:
    """D11: the session's live run of this workflow and subject comes back
    when it holds no step record, else it is ended and a fresh one opens.
    Another session's run is untouched."""
    from ..runs import run_end, runs_list
    from ..steps import run_has_steps

    for record in runs_list(
        ctx.root, live=True, workflow=ctx.frame.workflow, subject=ctx.subject
    ):
        if str(record.get("session", "")) != session:
            continue
        run_id = str(record.get("id", ""))
        if run_has_steps(ctx.root, run_id):
            run_end(ctx.root, run_id)
            return None
        return record
    return None


def survey_done(ctx) -> None:
    """The stages (D1, D2): a pending gate answers the gates' own pending
    object and keeps the run and the lock (path D); a gate that cannot be
    measured is path H. A frame that reports a refusal of its own gate as a
    note (``gate_hold_note``) answers with the stage not done instead of
    ending the survey (WR-hub-state-4)."""
    from ...gates.jobs import clamp_wait
    from ..surveys import Stop
    from . import done as done_mod

    measured = done_mod.stages(
        ctx.root,
        ctx.frame,
        ctx.cycle,
        ctx.subject,
        run=ctx.run_id,
        wait=clamp_wait(ctx.inv.wait),
        retry=ctx.inv.retry_command(),
    )
    if measured.get("state") == "failed":
        note_fn = getattr(ctx.module, "gate_hold_note", None)
        held = note_fn(ctx, measured) if note_fn is not None else ""
        if held:
            measured["state"] = "ok"
            measured["error"] = ""
            ctx.errors.append(held)
    ctx.measured = measured
    if measured["state"] == "pending":
        ctx.output = {"ok": True, "state": "pending", "retry": ctx.inv.retry_command()}
        raise Stop("", code=0)
    if measured["state"] == "failed":
        raise Stop(measured.get("error") or "a gated stage could not be measured")
    ctx.output["_done"] = measured["done"]


def survey_answer(ctx) -> None:
    """Every field of the survey object, real (path A). The units run
    before the notes are copied, so a note the units' work appends — an
    adoption that is no object, a worktree a descope could not take —
    reaches ``config.notes`` (WR-survey-build-14, WR-survey-build-16)."""
    from ..decisions import decisions_list

    output = ctx.output
    output["ok"] = True
    output["run_id"] = ctx.run_id
    output["cycle"] = ctx.cycle
    scope = getattr(ctx.module, "scope", None)
    output["scope"] = scope(ctx) if scope else ""
    from ...delivery.branch import left as _remote_left

    output["head"] = _head(ctx.root, timeout=_remote_left(ctx))
    output["done"] = sorted(output.get("_done", []))
    output.pop("_done", None)
    # r3-C2-2's ruling: the answer keeps its twenty typed keys, the gate
    # answers among them no more — a gated stage reads done only when its
    # gate passed (row_stages._gated_stages), and the gate's own command
    # answers `passed` to whoever asks it.
    units = getattr(ctx.module, "units", None)
    output["units"] = units(ctx) if units else []
    spikes = getattr(ctx.module, "spikes_used", None)
    output["spikes_used"] = spikes(ctx) if spikes else 0
    frame_config = getattr(ctx.module, "frame_config", None)
    # The frame's own rows run before the notes are copied, so a note the
    # frame's work appends — a member's count that cannot be read, a
    # delivered story whose file cannot be read — reaches config.notes too
    # (WR-hub-state-16).
    frame = dict(frame_config(ctx)) if frame_config else {}
    output["config"] = {
        "tier_override": _tier_override(ctx.inv),
        "review_rules": _review_rules(ctx.root),
        "holdout": _holdout(ctx.root),
        "notes": list(ctx.errors),
        "revise": _revise(ctx),
        "guidance": _guidance(ctx),
        "frame": frame,
    }
    # the held-back sentence is answered in the guidance above, never leaked
    # as a key of the answer (r3-C2-1)
    output.pop("_green_refusal", None)
    config = config_of(ctx.root)
    output["limits"] = config.prelude_limits() if config else {}
    output["decisions"] = [
        qualified.split("@", 1)[0] for qualified, _ in decisions_list(ctx.root, cycle=ctx.cycle)
    ]


# ------------------------------------------------------- checkpoint steps ---


def checkpoint_run(ctx) -> None:
    """The run record: validated like the story checkpoint's; an ended run
    writes nothing and answers from the closures (3.2)."""
    from ...cli.dispatch import Refuse
    from ..surveys import Stop
    from ..runs import run_read

    try:
        record = run_read(ctx.root, ctx.run_id)
    except Exception as exc:
        raise Refuse(f"no run {ctx.run_id!r}: {exc}") from exc
    if record is None:
        raise Refuse(f"no run {ctx.run_id!r}")
    if record.get("workflow", "") != ctx.frame.workflow:
        raise Refuse(
            f"run {ctx.run_id!r} is a {record.get('workflow', '')!r} run, "
            f"not {ctx.frame.workflow!r}"
        )
    ctx.cycle = str(record.get("cycle", "") or "")
    ctx.subject = str(record.get("subject", "") or "")
    ctx.run = record
    if record.get("ended", ""):
        # An ended run answers what its close said (ORCH-164): the closure's
        # status and the open decision of the unit beside the time it ended,
        # so a session that asks again is told the run is over and not sent
        # to start the workflow once more.
        status, open_decisions = _closed_status(ctx)
        raise Stop("", code=0, fields={
            "ok": True,
            "error": "",
            "status": status,
            "progress": False,
            "decisions": open_decisions,
            "next": route_next(ctx.root),
            "ended": str(record.get("ended", "") or ""),
        })


def checkpoint_stages(ctx) -> None:
    """The stages and the gates, measured now (D2)."""
    from ...gates.jobs import clamp_wait
    from . import done as done_mod

    ctx.measured = done_mod.stages(
        ctx.root,
        ctx.frame,
        ctx.cycle,
        ctx.subject,
        run=ctx.run_id,
        wait=clamp_wait(ctx.inv.wait),
        retry=ctx.inv.retry_command(),
    )


def checkpoint_assess(ctx) -> None:
    """The blocked record and the stuck count (FR/outcome.py). The unit is
    the run subject, or the workflow for a subjectless run (D7) — the
    unit only names the decision; the records, closure and runs are read
    under the run's own subject (WR-survey-plan-C1-2)."""
    from ..store import now as now_stamp
    from . import outcome as outcome_mod

    ctx.assessed = outcome_mod.assess(
        ctx.root, ctx.frame, ctx.cycle, ctx.subject or ctx.frame.workflow,
        run=ctx.run_id, now=now_stamp(), subject=ctx.subject,
    )


def checkpoint_decide(ctx) -> None:
    """The close rule (D8); a blocked unit's decision (D7). The decisions
    the rows after ``assess`` opened stand (WR-survey-build-4: the step
    resets nothing), and a close the hold keeps back (RS P15) never runs."""
    from . import held
    from . import packet as packet_mod

    ctx.closed = False
    blocked = (getattr(ctx, "assessed", {}) or {}).get("decision")
    if blocked is not None:
        ctx.opened.append(
            packet_mod.open_unit_decision(
                ctx.root,
                cycle=ctx.cycle,
                kind=blocked["kind"],
                unit=blocked["unit"],
                detail=blocked["detail"],
                run=ctx.run_id,
            )
        )
        return
    if held(ctx):
        return
    close = getattr(ctx.module, "close_rule", None)
    if close is None or not close(ctx):
        return
    ctx.closed = True
    kind_fn = getattr(ctx.module, "decision_kind", None)
    kind = kind_fn(ctx) if kind_fn else ctx.frame.decision
    if kind:
        open_it = True
        gatekeeper = getattr(ctx.module, "open_decision", None)
        if gatekeeper is not None:
            open_it = gatekeeper(ctx)
        if open_it:
            detail_fn = getattr(ctx.module, "close_detail", None)
            detail = detail_fn(ctx) if detail_fn else _close_detail(ctx)
            ctx.opened.append(
                packet_mod.open_unit_decision(
                    ctx.root,
                    cycle=ctx.cycle,
                    kind=kind,
                    unit="",
                    detail=detail,
                    run=ctx.run_id,
                    frame=ctx.module,
                )
            )


def _amendment_finish_order(ctx, point: str, done: set) -> list:
    """The stage names in the order the stages finished across the cycle's
    feature runs begun at or after the amendment's receipt — the runs by
    start, each run's final done records in their stored order, the gated
    stages behind them (ORCH-1492, ruled r3 (R1)). Asked by
    :func:`checkpoint_closure` only where the closure holds a ``reopened``
    entry to replace: a closure whose cycle held no amendment is written as
    the base writes it."""
    from ..runs import run_read, runs_list
    from ..steps import steps_list
    from .done import final_stages

    records: dict[str, dict] = {}
    for record in runs_list(ctx.root, workflow=ctx.frame.workflow,
                            subject=ctx.subject):
        if str(record.get("cycle", "")) != ctx.cycle:
            continue
        records[str(record.get("id", ""))] = record
    mine = run_read(ctx.root, ctx.run_id)
    if mine is not None:
        records[str(mine.get("id", ""))] = mine
    names: list[str] = []
    for run_id, record in sorted(
        records.items(),
        key=lambda item: (str(item[1].get("start", "")), item[0]),
    ):
        if str(record.get("start", "")) < point:
            continue
        for name in final_stages(ctx.root, run_id, steps_list):
            if name in done and name not in names:
                names.append(name)
    return names + sorted(done - set(names))


def checkpoint_closure(ctx) -> None:
    """One ``closure_update``: the stage entries, each new or changed one
    stamped with its ``at`` (D3 reads them), the new ones written in the
    order of the run's final done records (WR-survey-plan-C1-6); where the
    entry an amendment reopened stands, the entries take the order the
    stages finished across the runs since the receipt (ORCH-1492, ruled r3
    (R1)); a close adds ``state: closed``, ``closed`` and the decision
    pointer (3.2). Only a stage the measurement says is done is written
    (D2, WR-survey-plan-C2-1): a gated stage whose gate measured failed, or
    is not registered, is stored no entry."""
    from ..cycles import closure_update
    from ..store import now as now_stamp
    from ..steps import steps_list
    from .done import amendment_point, final_stages

    closed = getattr(ctx, "closed", False)
    stamp = now_stamp()
    pointer = ctx.opened[0]["id"] if ctx.opened else ""
    done = set(ctx.measured.get("done", []))
    raw = final_stages(ctx.root, ctx.run_id, steps_list)
    ordered = [name for name in raw if name in done] + sorted(done - set(raw))
    point = amendment_point(ctx.root, ctx.cycle)
    finish = _amendment_finish_order(ctx, point, done) if point else []

    def mutate(record: dict) -> None:
        stages = record.setdefault("stages", {})
        plan = ordered
        if finish and any(isinstance(stages.get(name), dict)
                          and stages[name].get("state", "") == "reopened"
                          for name in ordered):
            plan = finish  # the reopened entries re-stamp in finishing order
        for name in plan:
            held = stages.get(name)
            if isinstance(held, dict) and held.get("state", "") == "done":
                continue  # not new, same verdict: the stored entry keeps its at
            if isinstance(held, dict) and held.get("state", "") == "reopened":
                stages.pop(name)  # it takes the place it finished in
            stages[name] = {
                "state": "done", "sha": "", "artifacts": [], "at": stamp,
            }
        if closed:
            record["state"] = "closed"
            record["closed"] = stamp
            if pointer:
                record["decision"] = pointer

    closure_update(ctx.root, ctx.cycle, ctx.frame.workflow, ctx.subject, mutate)
    if closed:
        _drop_measured_evidence(ctx)
        ctx.output["progress"] = True
        _reconcile_requests(ctx)
        _prune_standing(ctx)


def checkpoint_notify(ctx) -> None:
    """The notification (D12) for each decision this checkpoint opened,
    one per decision id (fix-review-data-C1-F1: the review verdict's row
    and the assess close both append the one blocked decision to
    ``ctx.opened``; the worker starts once per entry, so the walk dedups
    the way the answer does). A row's own ``_cycle`` — set where the row
    was built — wins: the assess close opens the brief in the product
    cycle while the ctx carries the standing one (WR-survey-plan-C1-3)."""
    from .notify import notify

    session = str((getattr(ctx, "run", {}) or {}).get("session", "") or "")
    for record in _opened_once(ctx.opened):
        enriched = dict(record)
        enriched.setdefault("_cycle", ctx.cycle)
        enriched["_session"] = session
        enriched.setdefault("summary", _row_fields(ctx.root, enriched, ctx.cycle)[1])
        notify(ctx.root, enriched, session=session)


def _row_fields(root, row: dict, fallback_cycle: str = "") -> tuple[str, str]:
    """The packet path and the one-line summary of one opened decision's
    row: the summary the row holds, else read from the packet; the
    packet's cycle is the row's own ``_cycle``, else ``fallback_cycle``."""
    from ..cycles import cycle_dir

    cycle = str(row.get("_cycle", "") or "") or fallback_cycle
    path = cycle_dir(root, cycle) / "decisions" / f"{row.get('id', '')}.md"
    summary = str(row.get("summary", "") or "")
    if not summary:
        summary = _summary_line(path)
    return str(path), summary


def _summary_line(path) -> str:
    """The first non-heading line of the packet, or ``""``."""
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if stripped and not stripped.startswith("# "):
                return stripped
    except OSError:
        return ""
    return ""


def checkpoint_flush(ctx) -> None:
    from ..commits import flush

    flushed = flush(ctx.root, f"checkpoint {ctx.frame.workflow}", run=ctx.run_id)
    if not flushed["ok"]:
        ctx.errors.append(flushed.get("error") or f"the flush is {flushed.get('state', 'failed')}")


def checkpoint_push(ctx) -> None:
    """The push answer (WR-records-locks-F1-4): ``commits.push`` is the
    step's answer, which the rows after the step store; ``off``,
    ``no_remote`` and ``team`` are ok answers."""
    from ..commits import push

    ctx.push = push(ctx.root)
    if not ctx.push.get("ok"):
        ctx.errors.append(ctx.push.get("error") or "the push failed")


def checkpoint_release(ctx) -> None:
    """The lock is released whatever happened (3.2's last row)."""
    from ..locks import lock_release
    from ..runs import run_end, run_read
    from ..store import StoreBusy

    try:
        lock_release(ctx.root, run=ctx.run_id)
    except StoreBusy as busy:
        ctx.errors.append(
            "LOUD: the lock release could not end the run "
            f"({len(getattr(busy, 'kept', []))} kept) because a flush holds it"
        )
        return
    except Exception as exc:
        ctx.errors.append(f"LOUD: the lock release failed: {exc}")
        return
    try:
        if run_read(ctx.root, ctx.run_id) is not None:
            run_end(ctx.root, ctx.run_id)
    except Exception:
        pass


def checkpoint_answer(ctx) -> None:
    outcome = str(getattr(ctx.args, "outcome", "") or "")
    if getattr(ctx, "closed", False):
        decision_kind = ctx.frame.decision
        kind_fn = getattr(ctx.module, "decision_kind", None)
        if kind_fn is not None:
            decision_kind = kind_fn(ctx)
        is_open = _decision_open(ctx, decision_kind) if decision_kind else False
        ctx.output["status"] = "needs_human" if (ctx.opened or is_open) else "done"
    elif ctx.opened:
        ctx.output["status"] = "blocked"
    elif outcome == "failed":
        ctx.output["status"] = "failed"
    else:
        # A frame's own done answer of a run that closed nothing (ORCH-1364:
        # the verify frame's run on a unit closed already at the stored
        # verdict's head — the frame says when that answer is done). The
        # frames without the hook answer ``partial`` as they always did.
        done = getattr(ctx.module, "answer_done", None)
        ctx.output["status"] = "done" if (done is not None and done(ctx)) \
            else "partial"
    if ctx.errors:
        ctx.output["error"] = "; ".join(ctx.errors)
        ctx.output["ok"] = False
    else:
        ctx.output["ok"] = True
    ctx.output["decisions"] = [
        {"id": str(record.get("id", "")), "kind": str(record.get("kind", "")),
         "summary": _row_fields(ctx.root, record, ctx.cycle)[1]}
        for record in _opened_once(ctx.opened)
    ]
    ctx.output["next"] = route_next(ctx.root)
    _answer_one_reading(ctx)


def _answer_one_reading(ctx) -> None:
    """ORCH-1363 (the remainder of part (2) of ORCH-660): one answer, one
    reading. The answer composes ``status`` and ``decisions`` from what the
    close opened and ``next`` from the route, and a decision can go stale —
    or be settled — between its opening and the route's read; the answer
    then says ``needs_human`` beside a ``next`` that is a workflow, with a
    decision the route does not name. When the route answers a workflow and
    every decision the close opened reads otherwise than open at that
    moment, the status is the workflow's — ``done`` by a close, else the
    status the base composes for a run with no decision opened
    (``failed`` under ``--outcome failed``, else ``partial``) — and the
    summary names each opened decision and how it reads. Where one opened
    decision still reads open, or the close opened none, the base's answer
    stands byte for byte; a driver reads this answer, so no key is renamed
    or dropped and ``decisions`` still lists what the close opened."""
    if not ctx.opened or str(ctx.output["next"].get("kind", "")) != "workflow":
        return
    lines: list[str] = []
    for record in _opened_once(ctx.opened):
        reading = _decision_reading(ctx, record)
        if reading == "open":
            return
        lines.append(f"the close opened {record.get('id', '')}: "
                     f"it reads {reading}")
    if getattr(ctx, "closed", False):
        ctx.output["status"] = "done"
    elif str(getattr(ctx.args, "outcome", "") or "") == "failed":
        ctx.output["status"] = "failed"
    else:
        ctx.output["status"] = "partial"
    ctx.output["summary"] = "; ".join(lines)


def _decision_reading(ctx, record: dict) -> str:
    """How one opened decision reads now — the stored status, ``stale``
    when the kind's digest no longer matches (topic digests). A reading
    that cannot be taken counts as ``open``, and the base's answer stands:
    the rule re-orders a coherent answer, it never swallows a read."""
    from ..decisions import decision_status

    cycle = str(record.get("_cycle", "") or "") or ctx.cycle
    try:
        return decision_status(ctx.root, f"{record.get('id', '')}@{cycle}")
    except Exception:
        return "open"


def _opened_once(opened: list) -> list:
    """The opened decisions, one row per id, the first occurrence kept
    (fix-review-data-C1-F1): a decision the review verdict's row and the
    assess close both open stands as one record in the store
    (:func:`packet.open_unit_decision` replaces by id), and the answer's
    list holds it once too."""
    once: dict = {}
    for record in opened:
        once.setdefault(str(record.get("id", "")), record)
    return list(once.values())


def release_quietly(ctx) -> str:
    """Release the failed run's lock and end the run; never raises. The
    faults of both calls come back as the text the caller appends to the
    error (WR-survey-plan-15): a release fault is never silence."""
    from ..locks import lock_release
    from ..runs import run_end

    if not ctx.run_id:
        return ""
    faults: list[str] = []
    try:
        lock_release(ctx.root, run=ctx.run_id)
    except Exception as exc:
        faults.append(f"the lock could not be released: {exc}")
    try:
        run_end(ctx.root, ctx.run_id)
    except Exception as exc:
        faults.append(f"the run could not be ended: {exc}")
    return "; ".join(faults)


def open_story_less_merges(root, cycle: str) -> list[dict]:
    """The cycle's open decisions of kind ``merge`` that name no story —
    the release frame's ``merge.back@<c>`` when a hotfix's merge back
    conflicts, the maintain run's ``merge.maintain`` (wave-4 ORDER.md 9.3,
    ORCH-43) — one answer row each. A story's own ``merge.<S>`` is the
    story frames' business and stays out."""
    from ..decisions import decision_status, decisions_list
    from ..story_unit import merge_story

    rows: list[dict] = []
    for qualified, record in decisions_list(root, cycle=cycle, kind="merge"):
        bare = qualified.split("@", 1)[0]
        if merge_story(bare):
            continue
        if decision_status(root, qualified) == "open":
            enriched = dict(record or {})
            enriched["id"] = bare
            enriched.setdefault("kind", "merge")
            _path, summary = _row_fields(root, enriched, cycle)
            rows.append({"id": bare, "kind": "merge", "summary": summary})
    return rows


# ----------------------------------------------------------------- helpers ---


def hold_story_less_merges(ctx) -> None:
    """ORCH-43's hold: while an open ``merge`` decision of the cycle names no
    story — the release frame's ``merge.back@<c>`` when a hotfix's merge
    back into the integration branch conflicts, the maintain run's
    ``merge.maintain`` — the frame's close holds (a line naming the
    decision, read before the close): the cycle and the closure stay open,
    and the route names the decision until it is settled, then the frame
    again (wave-4 ORDER.md 9.3). A store it cannot read is the answer's
    named error, the close standing (5.1)."""
    from ..store import StoreError

    try:
        waiting = open_story_less_merges(ctx.root, ctx.cycle)
    except StoreError as exc:
        ctx.errors.append(f"the open merge decisions cannot be read: {exc}")
        return
    for row in waiting:
        ctx.hold.append(
            f"the merge decision {row['id']} names no story: settle it "
            "before the close"
        )


def route_next(root) -> dict:
    from ..route import next_step

    try:
        return next_step(root)
    except Exception:
        return {"kind": "human", "command": "", "args": {
            "reason": "the route could not be computed"}}


def _holder_line(holder: dict) -> str:
    return (
        f"workflow {holder.get('workflow', '')!r}, subject {holder.get('subject', '')!r}, "
        f"run {holder.get('run', '')!r}, session {holder.get('session', '')!r}, "
        f"seen {holder.get('seen', '')!r}"
    )


def _cycle_for(ctx) -> str:
    """The cycle the frame runs in: the open cycle for the cycle frames,
    the standing cycle for the rest. A ``feature`` survey that will open
    its own cycle answers the id reserved at the request step (5.2's
    write order: the run record then names its cycle)."""
    from ..cycles import STANDING

    if ctx.frame.workflow in ("spec", "plan"):
        cycles = open_cycles(ctx.root)
        return cycles[0].get("id", "") if len(cycles) == 1 else ""
    if ctx.frame.workflow == "feature":
        opened = getattr(ctx, "feature_cycle", "")
        if opened:
            return opened
        reserved = str(getattr(ctx, "feature_reserve", "") or "")
        if reserved:
            return reserved
        cycles = open_cycles(ctx.root)
        return cycles[0].get("id", "") if len(cycles) == 1 else ""
    return STANDING


def open_cycles(root) -> list[dict]:
    from ..cycles import cycles_open

    try:
        return cycles_open(root)
    except Exception:
        return []


def config_of(root):
    from ...config import ConfigError, load

    try:
        return load(root / ".factory" / "factory.toml")
    except (ConfigError, OSError):
        return None


def cycle_record(ctx) -> dict:
    """The cycle record of the ctx's cycle, empty when there is none (the
    one cycle-read helper of the frame package, WR-survey-plan-25)."""
    from ..cycles import cycle_read

    return cycle_read(ctx.root, ctx.cycle) or {}


def _head(root, timeout: int = 60) -> str:
    from .. import worktrees

    try:
        config = config_of(root)
        return worktrees.target_head(root, config, timeout=timeout)[1] if config else ""
    except Exception:
        return ""


def _tier_override(inv) -> dict | None:
    from ..survey import tier_override as _override

    return _override(inv)


def _review_rules(root) -> str:
    from ..survey import review_rules as _rules

    return _rules(root)


def _holdout(root) -> dict:
    from ..survey import holdout as _hold

    return _hold(config_of(root))


def _revise(ctx) -> dict:
    """The newest settled ``revise`` or ``hold`` of the unit, as
    ``{stage, note}``, or ``{}`` when none stands (D3)."""
    from .done import revise_records

    unit = ctx.subject or ctx.frame.workflow
    best = None
    for _qualified, record in revise_records(
        ctx.root, ctx.cycle, unit, ctx.frame.workflow, ctx.frame.decision
    ):
        if best is None or str(record.get("settled", "")) > str(best.get("settled", "")):
            best = record
    if best is None:
        return {}
    stage = str((best.get("values") or {}).get("stage", "") or "review")
    return {"stage": stage, "note": str(best.get("note", "") or "")}


def _guidance(ctx) -> str:
    """The caller's ``--guidance`` when it gave one; ORCH-206's rider
    otherwise: the note of the unit's newest settled ``retry`` of a blocked
    decision, handed to the next run as ``config.guidance`` — once per
    settled decision, and never over a guidance the caller typed. The green
    refusal's sentence the spec frame's row held back (ORCH-374, part 4) is
    joined after either, so it rides beside the retry note and does not
    crowd it out (r3-C2-1)."""
    own = ctx.texts.get("guidance", "")
    if own:
        words = own
    else:
        from .done import retry_guidance

        unit = ctx.subject or ctx.frame.workflow
        words = retry_guidance(
            ctx.root, ctx.cycle, unit, ctx.subject, ctx.frame.workflow,
            ctx.frame.decision,
        )
    refusal = str(ctx.output.get("_green_refusal", "") or "")
    if refusal:
        words = f"{words} {refusal}" if words else refusal
    return words



def _close_detail(ctx) -> dict:
    """The close decision's detail: what is decided and the digest."""
    from ..digests import spec_digest

    detail: dict = {"summary": ""}
    try:
        digest, files = spec_digest(ctx.root)
        detail["digest"] = digest
        detail["files"] = files
        detail["accepted"] = sorted(accepted(ctx.root))
    except StoreError as exc:
        # The digest refusing is a fault the answer names, not silence (5.1).
        ctx.errors.append(f"the specification digest could not be taken: {exc}")
    detail["issues"], detail["recommended"] = run_findings(ctx.root, ctx.run_id)
    return detail


def accepted(root) -> set[str]:
    """The ADR ids of the specification that are not ``rejected``. The
    registry's kind spells them ``ADR-<NNN>.md``; the read is
    case-insensitive so the set is the same on Linux."""
    from ...frontmatter import parse

    accepted_ids: set[str] = set()
    specs = root / ".factory" / "specs"
    if not specs.is_dir():
        return accepted_ids
    for path in sorted(specs.rglob("*.md")):
        if not path.name.upper().startswith("ADR-"):
            continue
        try:
            meta = parse(path.read_text(encoding="utf-8")) or {}
        except Exception:
            continue
        if str(meta.get("status", "") or "").lower() != "rejected":
            accepted_ids.add(path.stem)
    return accepted_ids


def run_findings(root, run_id: str) -> tuple[list[str], list[str]]:
    """The run's feasibility issues and recommendations, from the step
    records' ``data`` (the packet's ``issues`` and ``recommended`` rows,
    plan 3.4). Each step counts once — the data of its final record
    (co-final-product-80-C1-2) — and among a step and its retries the
    final record is told by what the names and the attempts say: the cut
    name, then the retry's number, then the attempt, one record a
    (subject, cut name) pair, never by the records' file times
    (ORCH-1187); a run with no retry, and each step name under one
    subject, answers as before. The steps stand in
    the records' path order, the walk ``steps_list`` makes, so the order
    the packet shows does not follow the records' file times either
    (co-final-product-169-C1-3); two different steps' items both stand. A
    corrupt record read rises (5.1); nothing is swallowed."""
    from ..steps import cut_retry, retry_number, steps_list

    records = steps_list(root, run_id)
    ranks: dict = {}
    for record in records:
        step = record.get("step") or {}
        name = str(step.get("name", "") or "")
        if not name:
            continue
        key = (str(step.get("subject", "") or ""), cut_retry(name))
        rank = (retry_number(name), step.get("attempt", 0))
        held = ranks.get(key)
        if held is None or rank >= held[0]:
            ranks[key] = (rank, name, step.get("attempt", 0))
    issues: list[str] = []
    recommended: list[str] = []
    for record in steps_list(root, run_id):
        step = record.get("step") or {}
        held = ranks.get((str(step.get("subject", "") or ""),
                          cut_retry(str(step.get("name", "")))))
        if held is None or (held[1], held[2]) != (str(step.get("name", "")),
                                                  step.get("attempt", 0)):
            continue  # an attempt its retry superseded (ORCH-1187)
        data = record.get("data") or {}
        if not isinstance(data, dict):
            continue
        feasibility = data.get("feasibility")
        if isinstance(feasibility, dict):
            issues += [str(item) for item in feasibility.get("issues") or []]
        recommended += [str(item) for item in data.get("recommended") or []]
    return issues, recommended


def _decision_open(ctx, kind: str) -> bool:
    from ..decisions import decision_status, decisions_list

    for qualified, record in decisions_list(ctx.root, cycle=ctx.cycle, kind=kind):
        if str(record.get("subject", "") or "") not in ("", ctx.subject):
            continue
        if decision_status(ctx.root, qualified) == "open":
            return True
    return False


def _closed_status(ctx) -> tuple[str, list]:
    """The status and the open decisions an ended run answers from the
    closures (3.2; ORCH-164). A closure that is closed answers ``done``, or
    ``needs_human`` while the decision its pointer names stands open. A
    closure that is not closed reads the unit's open ``blocked`` and
    ``spec-gap`` decisions in its cycle — the ids the run's own close opened
    (outcome.py), read through the one predicate the route and the survey
    read (:func:`waiting_decision`) — and answers ``blocked`` with the open
    one held in the list, as the first close's answer held it; with none
    open it answers ``partial``."""
    from ..cycles import closure_read

    closure = closure_read(ctx.root, ctx.cycle, ctx.frame.workflow, ctx.subject) or {}
    state = str(closure.get("state", "") or "")
    if state == "closed":
        pointer = str(closure.get("decision", "") or "")
        if pointer:
            from ..decisions import decision_status

            try:
                if decision_status(ctx.root, f"{pointer}@{ctx.cycle}") == "open":
                    return "needs_human", []
            except Exception:
                return "needs_human", []
        return "done", []
    unit = ctx.subject or ctx.frame.workflow
    blocking = waiting_decision(ctx.root, "blocked", ctx.cycle, unit)
    if blocking:
        return "blocked", [_open_decision_row(ctx, blocking)]
    return "partial", []


def _open_decision_row(ctx, bare: str) -> dict:
    """One open decision of an ended run, spelled as the live close's answer
    spells its decisions: the id, the kind, and the packet's summary line."""
    from ..decisions import decision_read
    from ..store import StoreRefused

    try:
        record = decision_read(ctx.root, f"{bare}@{ctx.cycle}") or {}
    except StoreRefused:
        record = {}  # the decision settled between the read and this one
    kind = str(record.get("kind", "") or "") or bare.split(".", 1)[0]
    return {"id": bare, "kind": kind, "summary": _row_fields(ctx.root, record, ctx.cycle)[1]}


def _drop_measured_evidence(ctx) -> None:
    """A close drops the evidence of each gate the frame measured, under
    the gate's own name (D8): the evidence directory is the subject's, and
    the gate's own name is the subject the gate's records live under."""
    from ..gate_evidence import evidence_drop

    for gate in sorted((ctx.measured.get("gates") or {}).keys()):
        if gate:
            evidence_drop(ctx.root, gate)


def _reconcile_requests(ctx) -> None:
    """Requests reconciled after a close (the handed call of wave 1); a
    store refusal or a corrupt request file is loud (5.1)."""
    try:
        from ..requests import requests_reconcile

        requests_reconcile(ctx.root, ctx.cycle)
    except StoreError as exc:
        ctx.errors.append(f"the requests could not be reconciled: {exc}")
    except Exception as exc:
        raise Stop(f"the requests could not be reconciled: {exc}") from exc


def _prune_standing(ctx) -> None:
    """The standing cycle pruned at a close (the handed call of wave 1);
    a store fault is loud (5.1)."""
    try:
        from ..cycles import standing_prune

        standing_prune(ctx.root)
    except StoreError as exc:
        ctx.errors.append(f"the standing cycle could not be pruned: {exc}")
    except Exception as exc:
        raise Stop(f"the standing cycle could not be pruned: {exc}") from exc
