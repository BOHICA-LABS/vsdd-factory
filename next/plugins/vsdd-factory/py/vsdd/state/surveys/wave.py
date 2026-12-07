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
    """The wave id, the run's member and the wave's own fix stories (D4;
    WR-hub-state-1, WR-hub-state-10; ORCH-597): at a member the subject is
    the part ``W-NN.<repo>`` and ``wave`` is the wave it belongs to.
    ``fix_stories`` is always there, the empty list where there is none
    (:func:`_own_fix_stories`): the wave script stops before the gate while
    a listed story's unit waits, and it trusts the list."""
    from ...hub import split_subject

    wave_id, repo = split_subject(str(ctx.subject or ""))
    return {"wave": wave_id, "repo": repo, "fix_stories": _own_fix_stories(ctx)}


def _own_fix_stories(ctx) -> list[dict]:
    """The wave's own fix stories (ORCH-597 part (2), the survey's half):
    one ``{id, decision}`` for each unit the survey's own reader answers
    (``cycle_units``: an open story of this wave, neither delivered nor
    descoped, at a member the member's alone), in its order, whose story
    closure's ``admitted_by`` is a run of this wave: its run record says
    ``workflow`` ``wave`` and ``subject`` the survey's subject (at a member
    the part). The kind of the story file is not read: the mark of a
    wave's own fix story is who admitted it. A plan member is never listed,
    nor a story a run of another workflow, of another wave or of another
    member's part admitted, nor — where no recorded round of this wave's
    closure names the run (:func:`_ghost_of_this_wave`) — one whose admitting
    run has no run record in this clone: the record stands in
    ``.factory/local/runs`` alone and is not tracked, the closure's rounds
    are tracked and travel with a team's state, and a record that stands
    always rules over the rounds (ORCH-597 part (2), the closure-rounds
    reading, ruled 2026-12-07). ``decision`` is the story's blocking
    decision as the
    unit's own ``blocked`` field names it (``unit_decisions``, any of the
    unit's kinds) while it is open, else ``""``. The reading adds no
    refusal: an ``admitted_by`` that is no path segment names no run, and a
    run record is read as the survey reads every run record (``runs_list``:
    without the schema), so one that does not parse refuses the survey with
    the store's own words, as it does before this step."""
    from ..cycles import closure_read
    from ..runs import run_path
    from ..store import StoreRefused, read_record
    from ..story_unit import unit_decisions
    from .units import cycle_units

    subject = str(ctx.subject or "")
    repo = str(getattr(getattr(ctx, "site", None), "name", "") or "")
    listed: list[dict] = []
    for story in cycle_units(ctx.root, ctx.cycle, "wave", subject, repo=repo):
        closure = closure_read(ctx.root, ctx.cycle, "story", story) or {}
        if _ghost_of_this_wave(ctx, subject, closure):
            # ORCH-597 part (2), the closure-rounds reading (ruled
            # 2026-12-07): no run record stands for the admitting run in
            # this clone and a recorded round of this wave's closure names
            # it — the story is listed here, the record's clauses under
            # answering every admission a record stands for.
            decide = unit_decisions(ctx.root, ctx.cycle, story)["blocking"]
            open_now = decide is not None and decide["status"] == "open"
            listed.append({"id": story,
                           "decision": decide["id"] if open_now else ""})
            continue
        by = str(closure.get("admitted_by", "") or "")
        if not by or by == "plan":
            continue
        try:
            run = read_record(run_path(ctx.root, by))
        except StoreRefused:  # no path segment: it names no run
            continue
        if run is None:  # no run record in this clone
            continue
        if str(run.get("workflow", "") or "") != "wave":
            continue
        if str(run.get("subject", "") or "") != subject:
            continue
        blocking = unit_decisions(ctx.root, ctx.cycle, story)["blocking"]
        waits = blocking is not None and blocking["status"] == "open"
        listed.append({"id": story, "decision": blocking["id"] if waits else ""})
    return listed


def _ghost_of_this_wave(ctx, run_subject: str, story_closure: dict) -> bool:
    """ORCH-597 part (2), the closure-rounds reading (ruled 2026-12-07):
    whether the story closure's ``admitted_by`` names a run whose record
    stands nowhere in this clone — another clone's run, or the local folder
    was cleaned — while a recorded round of the wave ``run_subject``'s
    closure names that id (``stages.gate-r<n>.run``, written by the wave
    gate's worker before the gate's command admits the fix stories). A run
    record stands in ``.factory/local/runs`` alone and is not tracked, the
    closure's rounds travel with a team's state, and a record that stands
    always rules: where one stands, the answer is ``False`` and the
    record's own clauses decide."""
    from ..cycles import closure_read
    from ..runs import run_path
    from ..store import StoreRefused, read_record

    by = str(story_closure.get("admitted_by", "") or "")
    if not by or by == "plan":
        return False
    try:
        record = read_record(run_path(ctx.root, by))
    except StoreRefused:  # no path segment: it names no run
        return False
    if record is not None:  # a record that stands always rules
        return False
    wave = closure_read(ctx.root, ctx.cycle, "wave", run_subject) or {}
    stages = wave.get("stages") or {}
    return any(
        key.startswith("gate-r") and isinstance(entry, dict)
        and str(entry.get("run", "") or "") == by
        for key, entry in stages.items()
    )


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
    if not repo:
        # the checkpoint sets no site: a member's wave names it in its subject
        repo = _member_of_subject(str(ctx.subject or ""))
    if cycle_units(ctx.root, ctx.cycle, "wave", ctx.subject, repo=repo):
        return False
    rounds = review_rounds(ctx.root, ctx.subject)
    if not rounds or not rounds[-1].get("passed"):
        return False
    head = str(rounds[-1].get("sha", "") or "")
    if not head or head != _integration_head(ctx.root, repo):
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


class _Member(str):
    """The member of the run's subject, carrying the subject whole
    (ORCH-851): the lost member's refusal names the subject whose member
    it was. A member a survey's site set is a plain string and rode no
    subject."""

    subject: str


def _member_of_subject(subject: str) -> _Member:
    from ...hub import split_subject

    member = _Member(split_subject(subject)[1])
    member.subject = subject
    return member


def _integration_head(root, repo: str = "") -> str:
    """The integration worktree's head, the member's at a hub. The refusal
    of a member the configuration lost is reworded here (ORCH-851): the
    sentence names the run's subject and the member and says what to do,
    not ``--repo`` — an option this call never typed, the member having
    come from the run's subject."""
    from .. import worktrees
    from ..gitrun import GitError

    try:
        tree = worktrees.integration_path(root, repo)
    except worktrees.WorktreeError as exc:
        words = _lost_member_words(str(exc), repo,
                                   str(getattr(repo, "subject", "") or ""))
        if words is not None:
            raise worktrees.WorktreeError("git", words) from exc
        raise
    if not (tree / ".git").exists():
        return ""
    try:
        return worktrees.head(tree)
    except (worktrees.WorktreeError, GitError, OSError):
        return ""


def _lost_member_words(words: str, repo: str, subject: str) -> str | None:
    """ORCH-851's sentence where ``words`` is the library's refusal of a
    member the configuration no longer holds; ``None`` leaves every other
    refusal as it stood."""
    if not repo or "is no [[repo]] entry" not in words:
        return None
    whose = f"of this run's subject {subject}" if subject else "of this run"
    return (f"the member {repo} {whose} is no [[repo]] entry of the "
            "hub's factory.toml: put its entry back and run the wave again")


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
