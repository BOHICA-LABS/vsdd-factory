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
    and recommendations, the toolchain lines planned, and the review line
    until survey-build lands (1.3)."""
    from ..store import StoreError
    from ..digests import spec_digest
    from ..toolchain import toolchain_plan
    from . import steps as shared

    detail: dict = {
        "summary": "the specification is ready to approve",
        "review": ["the tool has not recomputed this review"],
    }
    try:
        digest, files = spec_digest(ctx.root)
        detail["digest"] = digest
        detail["files"] = files
    except StoreError as exc:
        ctx.errors.append(f"the specification digest could not be taken: {exc}")
    detail["accepted"] = sorted(shared.accepted(ctx.root))
    detail["issues"], detail["recommended"] = shared.run_findings(ctx.root, ctx.run_id)
    try:
        planned = toolchain_plan(ctx.root)
        rows = planned.get("lines") or []
        detail["toolchain"] = [
            f"[{row.get('table', '')}] {row.get('key', '')} = {row.get('value', '')}"
            for row in rows
        ] if rows else []
    except StoreError as exc:
        ctx.errors.append(f"the toolchain plan could not be read: {exc}")
        detail["toolchain"] = []
    return detail
