"""The ``spec`` frame (plan survey-plan.md 3.1, 3.2; decisions D7, D8;
finding CL-R2)."""

from __future__ import annotations

import sys

__all__: list[str] = []

from . import Frame  # noqa: E402

FRAME = Frame(
    workflow="spec",
    lock=True,
    options=("guidance",),
    preconditions=("cycle_open", "brief_approved"),
    gates=(("checks", "spec"),),
    decision="spec",
    module=sys.modules[__name__],
)

#: The sections the close's packet holds, in its order (ORCH-112): the
#: close_detail fills the run's feasibility issues and recommendations, the
#: toolchain lines planned, and the tool's verdict of the review (ORCH-686);
#: each names its own line for
#: a close that fills nothing, and the rest of the first drawing's nine the
#: frame does not fill.
PACKET_SECTIONS = (
    ("issues", "the run raised no feasibility issue"),
    ("recommended", "the run gave no recommendation"),
    ("toolchain", "no toolchain line is planned yet: the approved toolchain "
                  "file fills the unset [commands] keys at the next survey"),
    "review",
)


def frame_config(ctx) -> dict:
    """``amendment``: the CL-R2 mark — the latest ``spec`` decision is
    stored ``approved``, the cycle began with a brief, and it has no ``spec``
    decision of its own."""
    from . import steps as shared

    cycle_request = str(shared.cycle_record(ctx).get("request", ""))
    from ..cycles import own_spec_status

    return {
        "amendment": bool(
            _latest_spec_stored_approved(ctx.root)
            and cycle_request == "brief"
            and own_spec_status(ctx.root, ctx.cycle) == ""
        )
    }


def _latest_spec_stored_approved(root) -> bool:
    """The newest ``spec`` decision, by the records' stored places (T-ORDER),
    carries the stored status ``approved`` (CL-R2: a standing approval
    marks; the greenfield cycle's first survey, with no spec decision at
    all, does not)."""
    from ..decisions import decisions_list, order_key

    pairs = decisions_list(root, kind="spec")
    if not pairs:
        return False
    pairs.sort(key=order_key(pairs))
    _qualified, record = pairs[-1]
    return str(record.get("status", "")) == "approved"


def close_rule(ctx) -> bool:
    """D8: ``review`` and each gated stage done."""
    done = set(ctx.measured.get("done", []))
    if "review" not in done:
        return False
    for stage, _gate in ctx.frame.gates:
        if stage not in done:
            return False
    return True


def close_detail(ctx) -> dict:
    """The close decision's packet: the digest and files of the
    specification set, the accepted ADR ids, the run's feasibility issues
    and recommendations, the toolchain lines planned, and the tool's own
    verdict of the unit's review — a review stopped at its cap names the
    cap and the count in the summary, and each open finding in the review
    section (ORCH-686)."""
    from ..store import StoreError
    from ..digests import spec_digest
    from ..toolchain import planned_lines
    from . import steps as shared
    from .packet import close_review

    summary, review = close_review(ctx, "the specification")
    detail: dict = {"summary": summary, "review": review}
    try:
        digest, files = spec_digest(ctx.root)
        detail["digest"] = digest
        detail["files"] = files
    except StoreError as exc:
        ctx.errors.append(f"the specification digest could not be taken: {exc}")
    detail["accepted"] = sorted(shared.accepted(ctx.root))
    detail["issues"], detail["recommended"] = shared.run_findings(ctx.root, ctx.run_id)
    try:
        planned = planned_lines(ctx.root)
        rows = planned.get("lines") or []
        state = str(planned.get("state", ""))
        error = str(planned.get("error", ""))
        if state == "refused" and error:
            # ORCH-358: a refused file is not "no line planned" — the packet
            # carries the refusal, the file's name with it, through the one
            # helper both frames read, this frame's own noun. The plan's
            # error is the fault alone (ORCH-449); the helper names the file.
            from ..toolchain import refused_at_application

            detail["toolchain"] = [
                refused_at_application("toolchain file", ctx.root, error)
            ]
        elif state == "current":
            # ORCH-358: nothing the file holds is unset — said, not silent.
            detail["toolchain"] = ["the toolchain file sets nothing that is unset"]
        else:
            # ORCH-1369: the packet's lines print through the one helper
            # the ingest row prints through — the scrub of D33-21 and the
            # noted cut of ORCH-836 are said once, not twice. A line
            # within the cap that holds no machine path is byte for byte
            # this frame's own form. The cap is the packet's own less the
            # bullet's two bytes: the packet puts ``- `` before the line
            # and clips the line it printed (ORCH-1369's cap edge).
            from ..packets import _LINE_BYTES
            from ..store import root_of
            from .row_ingest_packet import _planned_row_line

            room = _LINE_BYTES - len("- ")
            detail["toolchain"] = [
                _planned_row_line(row, root_of(ctx.root), room) for row in rows
            ] if rows else []
    except StoreError as exc:
        ctx.errors.append(f"the toolchain plan could not be read: {exc}")
        detail["toolchain"] = []
    return detail


def checkpoint_closure(ctx) -> None:
    """The specification unit's closure stores the tool's verdict of its
    review as a story's does (ORCH-686), after the built-in closure write."""
    from .packet import store_review_verdict

    store_review_verdict(ctx)


def _planned_line(row: dict) -> str:
    """One planned line of the close's packet, the plan's own note appended
    when the line carries one — the catch-all replacement says so (ORCH-440).
    A member's row names its member (`[[repo]] api: [paths] tests =
    ['t/**']`, fix-toolchain-source-catch-all-C1-3): two planned lines can
    carry one key, the top level's and the member's, and the person who
    approves by this form — both frames' packet lines print through
    :func:`surveys.row_ingest_packet._planned_row_line`, which builds on it
    (ORCH-1369) — reads which is whose. A top-level row's line is
    unchanged."""
    line = f"[{row.get('table', '')}] {row.get('key', '')} = {row.get('value', '')}"
    member = str(row.get("repo", "") or "")
    if member:
        line = f"[[repo]] {member}: {line}"
    note = str(row.get("note", "") or "")
    return f"{line} ({note})" if note else line


def _hold_green_toolchain(ctx) -> None:
    """ORCH-374, part 4: the specification does not converge while the
    toolchain file of an empty repository is absent — a cycle with no
    baseline whose ``factory.toml`` holds no test command is held at the
    close, the fault and the three keys named, before the ``spec`` decision
    opens and its packet's toolchain lines are asked. The ask judges the
    frame's architecture stage: a run whose architecture stage is done
    (this run's records, or the cycle closure's stored entry) owes the
    file. A file that stands and states a command or a path is judged by
    the unit's one check with the project in hand (the write, ``vsdd
    validate`` and the spec gate's S-VALID); the absent file is asked here,
    and — ORCH-484's ruling, way (A) — the file as the tool stamps it, the
    absent file's case. The rows of this frame run in every frame's survey:
    an ingest or feature survey is none of an empty repository's business
    (r3-C2-1)."""
    if getattr(ctx.frame, "workflow", "") != "spec":
        return
    from ..store import StoreError
    from ..toolchain import green_minimum_absent_refusal

    if not close_rule(ctx):
        return  # the close is not due: the architect's stage may still run
    judged = False
    try:
        for record in steps_list_of(ctx):
            step = record.get("step") or {}
            if (str(step.get("name", "")) == "architecture"
                    and record.get("status", "") == "done"):
                judged = True
                break
        if not judged:
            from ..cycles import closure_read

            closure = closure_read(
                ctx.root, ctx.cycle, ctx.frame.workflow, ctx.subject) or {}
            entry = (closure.get("stages") or {}).get("architecture")
            judged = isinstance(entry, dict) and entry.get("state", "") == "done"
    except (StoreError, OSError, ValueError):
        return  # an unreadable stage record is the architecture stage's own
    if not judged:
        return
    refusal = green_minimum_absent_refusal(ctx.root)
    if refusal:
        ctx.hold.append(refusal)


def steps_list_of(ctx) -> list:
    """The run's step records, under the frame's own reading."""
    from ..steps import steps_list

    return steps_list(ctx.root, ctx.run_id)


def _send_the_architect_back(ctx) -> None:
    """ORCH-374, part 4: the held close must reach the architect. For a
    cycle where the absent-file hold answers — the architecture stage is
    done and the empty repository's toolchain file still stands absent (or
    states no command and no path, the stamped skeleton, ORCH-484's way
    (A)) — the survey's done set loses ``architecture``, so the next run's
    architecture step runs and writes the file, and the hold's sentence
    rides the run's ``config.guidance``, the three keys named. The sentence
    is kept beside the caller's guidance, not written over it, and joined
    to what the guidance step answers (r3-C2-1: the retry note is not
    crowded out); the rows of this frame run in every frame's survey, an
    ingest or feature survey is none of this."""
    if getattr(ctx.frame, "workflow", "") != "spec":
        return
    from ..toolchain import green_minimum_absent_refusal

    done = ctx.output.get("_done") or []
    if "architecture" not in done:
        return  # the stage has not run: nothing to send the architect back to
    refusal = green_minimum_absent_refusal(ctx.root)
    if not refusal:
        return  # not asked, or the file stands and states a key
    ctx.output["_done"] = [name for name in done if name != "architecture"]
    ctx.output["_green_refusal"] = refusal


from . import Row  # noqa: E402

#: The frame's rows (ORCH-374, part 4): the close held for the absent
#: toolchain file of an empty repository, after the assess step and before
#: the close rule opens the decision; and, after the survey's done measure,
#: the held close sending the architect back — the done set without
#: ``architecture`` and the hold's sentence as the run's guidance.
ROWS = (
    Row("checkpoint", "assess", "green_toolchain", _hold_green_toolchain),
    Row("survey", "done", "green_toolchain_rerun", _send_the_architect_back),
)
