"""The checkpoint rows of the units under a parent run (plan
widen/wave-3/survey-build.md 3.2, 3.3; RS P3 a, P9 c; D8).

``child_stories`` (after ``run``) applies the story checkpoint's assessment
to each story of the run and opens the ``merge.<story>`` decision by the
states of 5.2 — for ``story``, and for ``maintain``, whose waiting stories
each get their own decision (RS P3 d). ``evaluation`` (after ``closure``)
writes the holdout evaluation of the run's units, the path
``evaluation_write`` returns. ``retire`` (after ``closure``) retires each
path of a done record's ``data.superseded`` (D8). The rows are no-ops in
the frames they do not serve.
"""

from __future__ import annotations

__all__: list[str] = []

from ..store import StoreError  # noqa: E402
from . import Row  # noqa: E402

#: The frames whose run admits stories (plan 3.2): ``story``, ``wave`` and
#: ``maintain`` — the wave run admits the wave's stories through
#: ``admit_units``, the maintain run the fixes (WR-survey-build-6).
_SERVES = ("story", "wave", "maintain")


def child_stories(ctx) -> None:
    from ..checkpoint import _delivered, apply_assessment
    from ..cycles import closure_read
    from ..decisions import decision_read, decision_status
    from .packet import open_unit_decision
    from .units import descope

    if ctx.frame.workflow not in _SERVES:
        return
    run = getattr(ctx, "run", {}) or {}
    progress = False
    for story in [str(item) for item in run.get("stories", [])]:
        try:
            from ...gates.jobs import stop_products

            stop_products(ctx.root, subject=story)
        except (OSError, StoreError) as exc:
            # the products' fault is the run's, loud
            ctx.errors.append(f"the product of {story} could not be stopped: {exc}")
        changed, opened, notes = apply_assessment(
            ctx.root, ctx.cycle, story, ctx.run_id)
        ctx.errors.extend(notes)
        progress = progress or changed or opened is not None
        if opened is not None:
            ctx.opened.append(opened)

        closure = closure_read(ctx.root, ctx.cycle, "story", story) or {}
        if closure.get("descoped"):
            continue
        delivery = closure.get("delivery") or {}
        if str(delivery.get("state", "")) != "awaiting_merge":
            continue
        ident = f"merge.{story}"
        qualified = f"{ident}@{ctx.cycle}"
        from ..store import StoreRefused

        try:
            record = decision_read(ctx.root, qualified)
            status = decision_status(ctx.root, qualified)
        except StoreRefused:
            record, status = {}, ""  # no merge decision yet
        patch = str(delivery.get("patch_id", "") or "")
        if status == "open":
            continue  # the run is needs_human (the story statuses)
        if status == "rejected":
            answer = descope(ctx.root, ctx.cycle, story,
                             {"id": ident, "kind": "merge"},
                             config=_config(ctx.root))
            # A worktree the removal could not take is loud even though the
            # story is descoped (WR-survey-build-14, mg::descope_killed).
            if answer.get("error"):
                ctx.errors.append(str(answer["error"]))
            elif answer.get("state") != "descoped":
                ctx.errors.append(f"story {story} was kept")
            continue
        if status == "approved" and patch:
            settled = str(record.get("settled", "") or "")
            if settled > str(delivery.get("at", "") or ""):
                continue  # approved for this patch: the next survey delivers
        ctx.opened.append(open_unit_decision(
            ctx.root, cycle=ctx.cycle, kind="merge", unit=story,
            detail={
                "summary": str(delivery.get("detail", "")
                              or f"story {story} waits to merge"),
                "review": [str(delivery.get("detail", ""))]
                if delivery.get("detail") else [],
            },
            run=ctx.run_id,
            digest=patch,
            dependencies=tuple(delivery.get("dependencies") or []),
            ref=str(delivery.get("pr", "") or ""),
        ))
        _delivered(ctx.root, ctx.cycle, story)  # the statuses read it afresh
    ctx.child_progress = progress or getattr(ctx, "child_progress", False)


def _config(root):
    from ...config import load

    return load(root / ".factory" / "factory.toml")


def evaluation(ctx) -> None:
    """The holdout evaluation of the run's units, once each — the story's
    and the wave's (un::evaluation) — at the path ``evaluation_write``
    returns. A refusal is the code in the answer's error, the close
    standing (5.1; WR-survey-build-26: the row raises nothing, so notify,
    flush, push and the count still run; the written answer is read by
    nothing here, so none is stored)."""
    from ..evaluations import evaluation_write
    from ..store import StoreError

    workflow = ctx.frame.workflow
    subjects: list = []
    if workflow == "story":
        run = getattr(ctx, "run", {}) or {}
        subjects = [str(item) for item in run.get("stories", [])]
    elif workflow == "wave":
        subjects = [ctx.subject]
    else:
        return
    for subject in subjects:
        try:
            evaluation_write(ctx.root, cycle=ctx.cycle,
                             workflow=workflow, subject=subject,
                             run=ctx.run_id)
        except StoreError as exc:  # 5.1: the code, close stands
            ctx.errors.append(f"the evaluation of {subject or workflow} "
                              f"could not be written: {exc}")
            continue


def _in_project(root, path) -> str:
    """A path of ``data.superseded`` as the registry reads it: an absolute
    path as it stands, any other against the project the command names
    (``-C``), never against the directory the command was typed in
    (ORCH-241)."""
    import os

    literal = str(path)
    return literal if os.path.isabs(literal) else os.path.join(str(root), literal)


def retire(ctx) -> None:
    """D8: ``registers.retire`` for each path of a done record's
    ``data.superseded`` — the ``maintain`` run's, and the ``release`` run's
    retro (WR-survey-build-5). A path the registry refuses, and a
    ``superseded`` that is no list, is the code in the answer's error; the
    close stands (5.1, WR-survey-build-26)."""
    from ..registers import retire as retire_path
    from ..steps import steps_list
    from ..store import StoreError

    if ctx.frame.workflow not in ("maintain", "release"):
        return
    for record in steps_list(ctx.root, ctx.run_id):
        if record.get("status", "") != "done":
            continue
        data = record.get("data") or {}
        superseded = data.get("superseded", None) if isinstance(data, dict) else None
        if superseded is None:
            continue
        if not isinstance(superseded, list):
            ctx.errors.append("the done record's superseded is no list of paths")
            continue
        for path in superseded:
            try:
                answer = retire_path(ctx.root, _in_project(ctx.root, path),
                                     config=_config(ctx.root))
            except (StoreError, OSError, ValueError) as exc:
                ctx.errors.append(f"the path {path} could not be retired: {exc}")
                continue
            if not answer.get("ok", True):
                ctx.errors.append(f"the path {path} could not be retired: "
                                  f"{answer.get('error', answer.get('reason', ''))}")


def story_less_merges(ctx) -> None:
    """ORCH-43's second clause (wave-4 ORDER.md 9.3): while a ``merge``
    decision that names no story — the release frame's ``merge.back@<c>``,
    the maintain run's ``merge.maintain`` — is open, the frame that opened
    it lists it once among its decisions and answers ``needs_human``."""
    from ..store import StoreError
    from .steps import open_story_less_merges

    if ctx.frame.workflow not in ("release", "maintain"):
        return
    try:
        waiting = open_story_less_merges(ctx.root, ctx.cycle)
    except StoreError as exc:  # 5.1: named, the answer flows
        ctx.errors.append(f"the open merge decisions cannot be read: {exc}")
        return
    if not waiting:
        return
    rows = list(ctx.output.get("decisions") or [])
    ids = {str(row.get("id", "")) for row in rows}
    ctx.output["decisions"] = rows + [row for row in waiting
                                      if row["id"] not in ids]
    ctx.output["status"] = "needs_human"


ROWS = (
    # After ``run`` (plan 3.2; WR-survey-build-6): the close rule and the
    # closure read the descopes and the deliveries the row writes in the
    # same checkpoint.
    Row("checkpoint", "run", "child_stories", child_stories),
    Row("checkpoint", "closure", "evaluation", evaluation),
    Row("checkpoint", "closure", "retire", retire),
    Row("checkpoint", "answer", "story_less_merges", story_less_merges),
)
