"""The ``release`` frame (plan widen/wave-3/survey-build.md 3.2, 3.1; RS P2).

The close needs the release closure — ``version`` and ``tag``, what
``wf-release`` (4) writes — and closes the cycle through
``cycles.cycle_close``; the evidence of the cycle and of each design check
drops with it (RS P2, Gates Q4). ``config.frame`` names the approved
decision's ``ref`` and commit.
"""

from __future__ import annotations

import sys

__all__: list[str] = []

from . import Frame  # noqa: E402


def survey_request(ctx) -> None:
    """The cycle is the picked one (3.1). The M8 refusal stands at the
    close, not here (WR-survey-build-5): the survey runs, and the
    checkpoint carries the remedy."""
    from . import pick_cycle

    ctx.cycle = pick_cycle(ctx.root, ctx.args)


def frame_config(ctx) -> dict:
    approved = _approved_release(ctx)
    return {"ref": str(approved.get("ref", "") or ""),
            "commit": str(approved.get("digest", "") or "")}


def _approved_release(ctx) -> dict:
    from ..decisions import decision_read

    return decision_read(ctx.root, f"release@{ctx.cycle}") or {}


def checkpoint_closure(ctx) -> None:
    """The close only when the close rule closed (WR-survey-build-5: a
    hold, or an unpublished cycle, closes nothing): ``cycle_close`` with
    the closure's version, then the evidence of the cycle and of each
    design check drops (RS P2). ``cycle_close`` refusing is a fault the
    answer names with its code; the close stands (5.1)."""
    if not getattr(ctx, "closed", False):
        return
    from ..cycles import cycle_close, closure_read
    from ..gate_evidence import evidence_drop
    from ..store import StoreError
    from . import Stop

    closure = closure_read(ctx.root, ctx.cycle, "release", "") or {}
    version = str(closure.get("version", "") or "")
    try:
        cycle_close(ctx.root, ctx.cycle, version=version)
    except StoreError as exc:
        raise Stop(str(exc)) from exc
    evidence_drop(ctx.root, ctx.cycle)
    for check in _design_checks():
        evidence_drop(ctx.root, f"{ctx.cycle}.{check}")


def _design_checks() -> tuple:
    try:
        from ...gates import gate_release as GR

        return tuple(GR.DESIGN_CHECKS)
    except ImportError:
        return ()


def close_rule(ctx) -> bool:
    """M8 when the cycle is not released (release.md, 5.1): the answer's
    error names the workflow that writes the closure, and the close
    stands. While an open merge decision of the cycle names no story the
    close holds (ORCH-43): the cycle stays open, and the route names the
    decision, then release again once it is settled."""
    from ..cycles import closure_read
    from . import held
    from .steps import hold_story_less_merges

    hold_story_less_merges(ctx)
    if held(ctx):
        return False
    # (ORCH-1545 R3): the release frame's close refuses, with the story's
    # id and the way out, while a story unit the cycle admitted is open and
    # not descoped — the one reader the verification's start asks
    # (``state/surveys/verify.py``'s :func:`_open_admitted_units`, the
    # single home of the reading), cut to the wave survey's row-3 rule: a
    # fix story a run admitted. The close opens no decision (ORCH-1694):
    # the way out is the story's line from the one helper, which names no
    # command the same tree answers unknown or not_open.
    from .verify import _open_admitted_units, _story_way_out

    open_units = _open_admitted_units(ctx.root, ctx.cycle)
    if open_units:
        for story in open_units:
            ctx.errors.append(
                f"story {story} is admitted to the cycle and neither"
                f" delivered nor descoped: "
                + _story_way_out(ctx.root, ctx.cycle, story, opens=False)
                + " before the cycle is closed")
        return False
    closure = closure_read(ctx.root, ctx.cycle, "release", "") or {}
    if (str(closure.get("version", "") or "")
            and str(closure.get("tag", "") or "")):
        return True
    ctx.errors.append(
        f"cycle {ctx.cycle} is not released: run /vsdd-factory:release again"
    )
    return False


def checkpoint_answer(ctx) -> None:
    """A closed release answers ``done``: the cycle is gone, no decision
    waits."""
    if getattr(ctx, "closed", False):
        ctx.output["status"] = "done"


def _preconditions(ctx) -> None:
    from . import preconditions_step

    preconditions_step(ctx)


def _assess_none(ctx) -> None:
    """The release frame's close judges the release closure, and the
    checkpoint's assess reads no unit of its own — the run's stories are
    the wave's, assessed there (WR-survey-build-5's tail: a stuck count
    over a release run would open a spurious decision and hold the
    close)."""


ROWS = ()

FRAME = Frame(
    workflow="release",
    lock=True,
    options=(),
    preconditions=("picked_cycle_open", "release_approved"),
    gates=(),
    decision="",
    module=sys.modules[__name__],
    steps={
        ("survey", "preconditions"): _preconditions,
        ("checkpoint", "assess"): _assess_none,
    },
)
