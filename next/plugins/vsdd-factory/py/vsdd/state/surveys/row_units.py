"""The checkpoint rows of the units under a parent run (plan
widen/wave-3/survey-build.md 3.2, 3.3; RS P3 a, P9 c; D8).

``child_stories`` (after ``run``) applies the story checkpoint's assessment
to each story of the run and opens the ``merge.<story>`` decision by the
states of 5.2 — for ``story``, for ``wave``, and for ``maintain``, whose
waiting stories each get their own decision (RS P3 d); since ORCH-600 also
for ``feature`` on a fast route and for ``verify``, whose runs admit the
cycle's stories and the fix stories as their children, where a delivered
child's closure closes and a waiting one's ``merge`` decision opens as a
story's does. ``evaluation`` (after ``closure``)
writes the holdout evaluation of the run's units, the path
``evaluation_write`` returns. ``retire`` (after ``closure``) retires each
path of a done record's ``data.superseded`` (D8). ``child_merges_wait``
(after ``answer``) and ``child_merges_hold`` (after the survey's ``waits``)
give the feature frame of a fast route and the verify frame the answer and
the survey's stop while a child's ``merge``
decision is open (ORCH-600). The rows are no-ops in
the frames they do not serve.
"""

from __future__ import annotations

__all__: list[str] = []

from ..store import StoreError, root_of  # noqa: E402
from . import Row  # noqa: E402

#: The frames whose run admits stories (plan 3.2): ``story``, ``wave`` and
#: ``maintain`` — the wave run admits the wave's stories through
#: ``admit_units``, the maintain run the fixes (WR-survey-build-6) — and,
#: since ORCH-600, ``feature`` on a fast route and ``verify``: the run
#: admits the cycle's stories (:func:`surveys.feature.units`) and the fix
#: stories (``delivery.newfix``) as its children, and the row assesses them
#: where the delivery is governed.
_SERVES = ("story", "wave", "maintain", "feature", "verify")

#: The frames whose children the frame's own assessment answers (ORCH-600's
#: ruling): a child whose assessment would open the child's own ``blocked``,
#: ``finding`` or ``spec-gap`` decision for a step of this run is left to
#: the frame — one stop, one decision, the frame's ``blocked.<frame>``.
_LEAVES_STOP_TO_FRAME = ("feature", "verify")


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
        if ctx.frame.workflow in _LEAVES_STOP_TO_FRAME and _stops_itself(ctx, story):
            # ORCH-600: the child's stop is the frame's one decision for this
            # run; the row opens nothing of the child's and writes no stages.
            continue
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


def _stops_itself(ctx, story: str) -> bool:
    """Whether the story's own assessment would open the story's decision
    for a step of this run — asked first, read only, through the reader
    ``checkpoint.apply_assessment`` itself assesses with (ORCH-600): the
    child's ``blocked``, ``finding`` and ``spec-gap`` decisions stay the
    frame's one decision, its ``merge`` decision the row's own."""
    from ..unit_outcome import assess as story_assess

    assessed = story_assess(ctx.root, run=ctx.run_id, cycle=ctx.cycle, story=story)
    return assessed.get("decision") is not None


def waiting_child(root, cycle: str, workflow: str) -> str:
    """The bare id of the first open ``merge`` decision a child of the
    workflow's runs in the cycle holds, ``""`` when none waits (ORCH-600):
    the one reading the survey's stop and the route's wrap share, as
    :func:`surveys.steps.waiting_decision` is the one the frames' own
    decisions read. The ids are read in the story's alphabetical order, so
    the answer names the same wait twice in a row."""
    root = root_of(root)
    from ..decisions import decision_status
    from ..runs import runs_list
    from ..store import StoreRefused

    stories: list[str] = []
    for record in runs_list(root, workflow=workflow):
        if str(record.get("cycle", "")) != cycle:
            continue
        for story in [str(item) for item in record.get("stories", [])]:
            if story not in stories:
                stories.append(story)
    for story in sorted(stories):
        try:
            if decision_status(root, f"merge.{story}@{cycle}") == "open":
                return f"merge.{story}"
        except StoreRefused:
            continue
    return ""


def child_merges_hold(ctx) -> None:
    """ORCH-600, bounded to its ruling: while a child of the frame's runs
    holds an open ``merge`` decision, the survey stops for it in M1's form,
    before any run opens — the person's word is what waits, as the frame's
    own decision stops the unit (:func:`surveys.steps.survey_waits`). The
    stop serves the feature frame of a fast route and the verify frame
    alone: a wave and a maintain run answer as on the base, their surveys
    unchecked here. The verify frame's own ``verify_ready`` row answers
    first when a fix story is admitted and neither delivered nor
    descoped."""
    from ..store import StoreError
    from . import Stop

    if ctx.frame.workflow not in ("feature", "verify"):
        return
    try:
        waiting = waiting_child(ctx.root, ctx.cycle, ctx.frame.workflow)
    except StoreError as exc:  # 5.1: named, the answer flows
        ctx.errors.append(f"the waiting children cannot be read: {exc}")
        return
    if not waiting:
        return
    from ..cycles import cycle_dir
    from ..packets import settle_line

    packet = cycle_dir(ctx.root, ctx.cycle) / "decisions" / f"{waiting}.md"
    raise Stop(
        f"{waiting.split('.', 1)[1]} waits on decision {waiting}: "
        f"`vsdd decide {waiting} <choice> [key=value ...] [-- note]`; "
        f"the packet is {packet}. " + settle_line(waiting),
        fields={"decisions": [waiting]},
    )


def child_merges_wait(ctx) -> None:
    """ORCH-600, bounded to its ruling: while a child of the run holds an
    open ``merge`` decision the frame's answer is ``needs_human`` and the
    decision is listed once among the answer's rows, as
    ``story_less_merges`` answers the release's and the maintain run's.
    The row serves the feature frame of a fast route and the verify frame
    alone: the maintain run's answer names its batch ``merge.maintain``
    alone (D3 of plan widen/wave-4/wf-maintain.md 3.6), and a wave answers
    as on the base."""
    from ..decisions import decision_status
    from ..store import StoreRefused
    from .steps import _row_fields

    if ctx.frame.workflow not in ("feature", "verify"):
        return
    run = getattr(ctx, "run", {}) or {}
    rows = list(ctx.output.get("decisions") or [])
    ids = {str(row.get("id", "")) for row in rows}
    waited = False
    for story in [str(item) for item in run.get("stories", [])]:
        ident = f"merge.{story}"
        try:
            if decision_status(ctx.root, f"{ident}@{ctx.cycle}") != "open":
                continue
        except StoreRefused:
            continue
        waited = True
        if ident not in ids:
            rows.append({"id": ident, "kind": "merge",
                         "summary": _row_fields(ctx.root, {"id": ident}, ctx.cycle)[1]})
    if not waited:
        return
    ctx.output["decisions"] = rows
    ctx.output["status"] = "needs_human"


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
    # The frame's answer and the survey's stop while a child's merge
    # decision is open (ORCH-600).
    Row("checkpoint", "answer", "child_merges_wait", child_merges_wait),
    Row("survey", "waits", "child_merges_hold", child_merges_hold),
)
