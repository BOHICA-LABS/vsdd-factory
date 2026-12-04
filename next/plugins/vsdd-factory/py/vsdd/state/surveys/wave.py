"""The ``wave`` frame (plan widen/wave-3/survey-build.md 3.1, 3.2; RS P9).

The subject is the open wave: ``--subject``, else
``admission.open_wave``. The close needs every listed story delivered or
descoped, the last of ``gate_wave.review_rounds`` passed at the integration
head, and the tool's verdict converged there (5.1: no round, a failed round
or one at another commit leaves the wave open). Rows beyond the common ones
are the wave's own: the plan ready, the baseline check, the earlier waves
closed and the commands configured.
"""

from __future__ import annotations

import sys

__all__: list[str] = []

from . import Frame  # noqa: E402
from . import Stop  # noqa: E402


def survey_request(ctx) -> None:
    """The subject is the wave: the given one, else the open wave. An
    unknown wave id is the dispatcher's refusal (fr::refused)."""
    from ...cli.dispatch import Refuse
    from ..admission import open_wave
    from ..cycles import closure_read
    from . import pick_cycle

    ctx.cycle = pick_cycle(ctx.root, ctx.args)
    if not ctx.subject:
        ctx.subject = open_wave(ctx.root, ctx.cycle)
        if not ctx.subject:
            raise Stop("no wave of the plan closure is open")
        ctx.output["subject"] = ctx.subject
        return
    plan = closure_read(ctx.root, ctx.cycle, "plan", "") or {}
    waves = plan.get("waves") or {}
    if ctx.subject not in waves:
        raise Refuse(
            f"--subject {ctx.subject!r} is not a wave of the plan closure"
        )


def frame_config(ctx) -> dict:
    """The wave id and the run's member (D4; WR-hub-state-1, WR-hub-state-10):
    at a member the subject is the part ``W-NN.<repo>`` and ``wave`` is the
    wave it belongs to."""
    from ...hub import split_subject

    wave_id, repo = split_subject(str(ctx.subject or ""))
    return {"wave": wave_id, "repo": repo}


def units(ctx) -> list:
    """The wave's open units, admitted into this run; the survey-upkeep
    adoption call will stand before ``admit`` in ``admit_units``. At a hub
    the run's member's stories only (hub-state 3.6)."""
    from ...gates.jobs import clamp_wait
    from .units import admit_units, cycle_units

    repo = str(getattr(getattr(ctx, "site", None), "name", "") or "")
    answer = admit_units(
        ctx.root, ctx.cycle,
        cycle_units(ctx.root, ctx.cycle, "wave", ctx.subject, repo=repo),
        ctx.run_id, wait=clamp_wait(ctx.inv.wait),
        retry=ctx.inv.retry_command(),
    )
    ctx.errors.extend(answer["notes"])
    if answer["pending"]:
        ctx.output = {"ok": True, "state": "pending",
                      "retry": ctx.inv.retry_command()}
        raise Stop("", code=0)
    return answer["units"]


def scope(ctx) -> str:
    from .plan import plan_scope

    return plan_scope(ctx.root, ctx.cycle)


def close_rule(ctx) -> bool:
    """Every listed story delivered or descoped; the last round passed at
    the integration head; the verdict converged there (3.2). At a hub the
    run's member's stories only (hub-state 3.6)."""
    from .. import verdicts
    from ...gates.gate_wave import review_rounds
    from .units import cycle_units
    from . import held

    if held(ctx):
        return False
    repo = str(getattr(getattr(ctx, "site", None), "name", "") or "")
    if cycle_units(ctx.root, ctx.cycle, "wave", ctx.subject, repo=repo):
        return False
    rounds = review_rounds(ctx.root, ctx.subject)
    if not rounds or not rounds[-1].get("passed"):
        return False
    head = str(rounds[-1].get("sha", "") or "")
    if not head or head != _integration_head(ctx.root):
        return False
    verdict = verdicts.verdict(ctx.root, ctx.subject, workflow="wave")
    if verdict.get("outcome") != "converged":
        return False
    if str(verdict.get("head", "") or "") != head:
        return False
    ctx.measured["wave_verdict"] = verdicts.summary(ctx.root, ctx.subject,
                                                    workflow="wave")
    return True


def checkpoint_closure(ctx) -> None:
    """The wave's close writes ``state``, ``closed`` and the verdict; the
    wave's evidence drops (3.2). A store fault is loud, never silent."""
    from ..cycles import closure_update
    from ..gate_evidence import evidence_drop

    verdict = (ctx.measured or {}).pop("wave_verdict", None)

    def mutate(record: dict) -> None:
        if verdict is not None:
            record["verdict"] = verdict

    closure_update(ctx.root, ctx.cycle, "wave", ctx.subject, mutate)
    if verdict is not None:
        evidence_drop(ctx.root, ctx.subject)


def _integration_head(root) -> str:
    from .. import worktrees
    from ..gitrun import GitError

    tree = worktrees.integration_path(root)
    if not (tree / ".git").exists():
        return ""
    try:
        return worktrees.head(tree)
    except (worktrees.WorktreeError, GitError, OSError):
        return ""


def _preconditions(ctx) -> None:
    from . import preconditions_step

    preconditions_step(ctx)


ROWS = ()

FRAME = Frame(
    workflow="wave",
    lock=True,
    options=("subject",),
    preconditions=("spec_approved", "plan_ready", "baseline_check",
                   "earlier_waves_closed", "commands_configured"),
    gates=(),
    decision="",
    module=sys.modules[__name__],
    steps={("survey", "preconditions"): _preconditions},
)
