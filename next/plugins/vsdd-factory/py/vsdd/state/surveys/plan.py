"""The ``plan`` frame (plan survey-plan.md 3.1, 3.2; decisions D8, D10;
promise P2)."""

from __future__ import annotations

import sys

__all__: list[str] = []

from . import Frame  # noqa: E402
from . import Stop  # noqa: E402

FRAME = Frame(
    workflow="plan",
    lock=True,
    options=("guidance",),
    preconditions=("cycle_open", "spec_approved", "own_spec"),
    gates=(("schedule", "plan"),),
    decision="plan",
    module=sys.modules[__name__],
)

#: The sections the close's packet holds (ORCH-112), with the line an empty
#: estimate prints: the estimate of the measured plan gate, and the review
#: line.
PACKET_SECTIONS = (
    ("estimate", "the plan gate measured no estimate"),
    "review",
)


def plan_scope(root, cycle: str) -> str:
    """``delta`` with a baseline or a plan closed before, else ``full``
    (promise P2, plan 3.5)."""
    from ..cycles import closure_read, cycle_read

    record = cycle_read(root, cycle) or {}
    if str(record.get("baseline", "") or ""):
        return "delta"
    closure = closure_read(root, cycle, "plan", "") or {}
    if str(closure.get("state", "")) == "closed" and closure.get("closed"):
        return "delta"
    return "full"


def plan_ready(root, cycle: str) -> bool:
    """The plan closed, no ``plan`` decision open (the wave precondition's
    own reading; promised to nobody)."""
    from ..cycles import closure_read
    from ..decisions import decision_status, decisions_list

    closure = closure_read(root, cycle, "plan", "") or {}
    if str(closure.get("state", "")) != "closed":
        return False
    for qualified, _record in decisions_list(root, cycle=cycle, kind="plan"):
        if decision_status(root, qualified) == "open":
            return False
    return True


def scope(ctx) -> str:
    return plan_scope(ctx.root, ctx.cycle)


def frame_config(ctx) -> dict:
    """The plan frame's own value (ORCH-309): on a delta scope whose cycle's
    stored change analysis the plan gate's own reader
    (:func:`vsdd.gates.planlib.stored_delta`, the ``delta`` key of the
    cycle's ``feature`` closure) reads as one, the frame names the closure's
    path from its one home, :func:`vsdd.state.cycles.closure_path` —
    amendments.md: the story-writer re-traces the stories the analysis
    names. In every other world — a full scope, no analysis stored, or the
    closure unreadable — the frame is the empty object, as on the base."""
    if scope(ctx) != "delta":
        return {}
    from ..store import StoreError
    from ...gates.planlib import stored_delta
    from ..cycles import closure_path

    try:
        analysis = stored_delta(ctx.root, ctx.cycle)
    except StoreError:
        return {}
    if not analysis:
        return {}
    return {"change_analysis": str(closure_path(ctx.root, ctx.cycle, "feature", ""))}


def close_rule(ctx) -> bool:
    """D8: ``schedule`` and ``review`` done."""
    done = set(ctx.measured.get("done", []))
    return "schedule" in done and "review" in done


def open_decision(ctx) -> bool:
    """The plan decision opens when ``stops.plan`` is ``always`` or the
    measured plan answer's ``metrics.estimate.agents`` is over
    ``stops.plan_ceiling_agents`` — unless ``plan`` is stored approved after
    the newest entry (D8). A malformed answer opens it too, as a fault
    (5.1: ``ok`` false, plan open)."""
    from ...config import ConfigError, load

    answer = (ctx.measured.get("gates") or {}).get("plan") or {}
    agents = _agents(answer)
    try:
        config = load(ctx.root / ".factory" / "factory.toml")
        stops = config.data.get("stops") or {}
    except (ConfigError, OSError, AttributeError):
        stops = {}
    always = str(stops.get("plan", "auto") or "auto") == "always"
    if agents is None:
        ctx.errors.append("the plan gate's answer carries no metrics.estimate.agents")
        return True
    if always:
        return not _approved_after_newest(ctx)
    # The loader merges the configuration's own default, so the table is the
    # one home of the ceiling; an unreadable configuration cannot judge.
    ceiling = stops.get("plan_ceiling_agents")
    if not isinstance(ceiling, int) or isinstance(ceiling, bool):
        ctx.errors.append("stops.plan_ceiling_agents is not readable from the configuration")
        return True
    if agents > ceiling:
        return not _approved_after_newest(ctx)
    return False


def _agents(answer: dict):
    metrics = answer.get("metrics")
    if not isinstance(metrics, dict):
        return None
    estimate = metrics.get("estimate")
    if not isinstance(estimate, dict):
        return None
    agents = estimate.get("agents")
    return agents if isinstance(agents, int) and not isinstance(agents, bool) else None


def _approved_after_newest(ctx) -> bool:
    from ..cycles import closure_read
    from ..decisions import decision_status, decisions_list

    newest = ""
    closure = closure_read(ctx.root, ctx.cycle, ctx.frame.workflow, ctx.subject) or {}
    for entry in (closure.get("stages") or {}).values():
        if isinstance(entry, dict) and entry.get("at"):
            newest = max(newest, str(entry["at"]))
    if not newest:
        return False  # no entry: nothing the approval could be after
    for qualified, record in decisions_list(ctx.root, cycle=ctx.cycle, kind="plan"):
        if decision_status(ctx.root, qualified) != "approved":
            continue
        if str(record.get("settled", "")) > newest:
            return True
    return False


def close_detail(ctx) -> dict:
    """The plan decision's packet: the estimate of the measured answer and
    the tool's own verdict of the unit's review (ORCH-686). The summary
    stays the plan's: a plan review blocked at its cap does not close — it
    holds and opens ``finding.plan``."""
    from .packet import close_review

    answer = (ctx.measured.get("gates") or {}).get("plan") or {}
    metrics = answer.get("metrics") if isinstance(answer.get("metrics"), dict) else {}
    estimate = metrics.get("estimate") if isinstance(metrics.get("estimate"), dict) else {}
    summary, review = close_review(ctx, "the plan")
    return {
        # the plan's own summary: a plan review blocked at its cap does not
        # close — it holds and opens ``finding.plan`` — so the close's own
        # words stand where they are the plan's ready-to-approve sentence,
        # which carries what was taken as advisory beside them (ORCH-722),
        # and the plan's sentence stands where the review ended another way.
        "summary": summary if summary.startswith(
            "the plan is ready to approve") else "the plan is ready to approve",
        "review": review,
        "estimate": estimate or None,
    }


def checkpoint_closure(ctx) -> None:
    """D10: the plan checkpoint sets an amendment request ``done`` once the
    cycle's own ``spec`` decision was approved after the request's
    ``received`` — every cycle whose plan checkpoint runs, whatever its
    opening request and kind (WR-survey-story-1: the story-ready product
    cycle's first plan settles the amendment it caused too, or the route
    answers ``feature --amend`` again). Runs after the built-in closure
    write; a store fault is loud (5.1), never silent. First the plan unit's
    closure stores the tool's verdict of its review, as a story's does
    (ORCH-686)."""
    from ..cycles import own_spec_status
    from ..requests import amendments_active, request_set
    from ..store import StoreError
    from .packet import store_review_verdict

    store_review_verdict(ctx)
    try:
        if own_spec_status(ctx.root, ctx.cycle) != "approved":
            return
        settled = own_spec_settled(ctx.root, ctx.cycle)
        for record in amendments_active(ctx.root, ctx.cycle):
            received = str(record.get("received", "") or "")
            if settled > received:
                request_set(ctx.root, str(record.get("id", "")), status="done")
    except StoreError as exc:
        ctx.errors.append(f"the amendment request could not be settled: {exc}")
    except Exception as exc:
        raise Stop(f"the amendment request could not be settled: {exc}") from exc
    return


def own_spec_settled(root, cycle: str) -> str:
    """The cycle's own ``spec`` decision's settled stamp, ``""`` when the
    cycle holds none — the approval-time comparison of D10, shared with the
    route's rows 10 and 14 (WR-survey-story-1)."""
    from ..decisions import decision_read

    record = decision_read(root, f"spec@{cycle}")
    return str((record or {}).get("settled", "") or "")
