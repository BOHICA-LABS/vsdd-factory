"""The rows of package M3 in the survey and checkpoint tables (plan
widen/wave-5/team-handoff.md 2).

``handoff`` (checkpoint, after ``closure``) hands on each undelivered story
of the run this clone holds, and lists what did not travel;
``sync`` (checkpoint, after ``push``) stores the sync's outcome the frame's
push step answered (TS-3); ``rounds`` (survey, after ``answer``) records,
on the run, the rounds the script was handed per story (S4R-verdicts-15).
Each row returns at once with team use off. Whether the checkpoint's three
keys are then absent or carried is ORCH-133's ruling, owed by team-claims'
round: until it lands, the shipped checkpoint-result schema still lists
them as required.
"""

from __future__ import annotations

from . import Ctx, Row

__all__: list[str] = []


def _run_stories(root, run_id: str) -> list[str]:
    """The stories of the run the checkpoint belongs to."""
    if not run_id:
        return []
    from ..runs import run_read

    record = run_read(root, run_id)
    return [str(one) for one in ((record or {}).get("stories") or ())]


def _undelivered(root, cycle: str, run_id: str) -> list[str]:
    """The run's stories that are not delivered (a story whose position
    cannot be read — a store refusal or a missing artifact — is undelivered
    here: the hand-off answers, loudly)."""
    from ..artifacts import ArtifactError
    from ..store import StoreRefused
    from ..story_unit import position

    out: list[str] = []
    for story in _run_stories(root, run_id):
        try:
            delivered = position(root, cycle, story) == "delivered"
        except (StoreRefused, ArtifactError):
            delivered = False
        if not delivered:
            out.append(story)
    return out


def checkpoint_handoff(ctx: Ctx) -> None:
    """The ``handoff`` row (T-HANDOFF): each undelivered story of the run
    that the claim store gives ``here`` is handed on. ``not_pushed``
    gathers ``{story, state, error}`` and ``uncommitted``
    ``{story, paths}``; the row stops nothing — a fault of one story is a
    listed line, and the checkpoint ends the run whatever the answers."""
    from ..claims import state_of
    from ..handoff import hand_off

    root = ctx.root
    if not _team_on(root):
        return
    for story in _undelivered(root, ctx.cycle, ctx.run_id):
        if state_of(root, ctx.cycle, story) != "here":
            continue
        answer = hand_off(root, ctx.cycle, story, strict=False)
        if not answer.get("ok"):
            ctx.output.setdefault("not_pushed", []).append({
                "story": story,
                "state": str(answer.get("state", "failed")),
                "error": str(answer.get("error", "")),
            })
        if answer.get("uncommitted"):
            ctx.output.setdefault("uncommitted", []).append({
                "story": story,
                "paths": list(answer.get("uncommitted") or ()),
            })


def checkpoint_sync(ctx: Ctx) -> None:
    """The ``sync`` row (TS-3): what the frame's push step answered, the
    key the checkpoint result carries, built by the one builder of the
    six keys. Set with team use on only."""
    if not _team_on(ctx.root):
        return
    from ..handoff import sync_keys

    ctx.output["sync"] = sync_keys(ctx.push)


def survey_rounds(ctx: Ctx) -> None:
    """The ``rounds`` row (S4R-verdicts-15): the figure the survey handed
    the script for each unit with a count above 0, stored on the run
    record, so the replay asks for what the script was given."""
    from ..runs import run_set
    from ..store import StoreError

    root = ctx.root
    if not ctx.run_id or not _team_on(root):
        return
    given = {
        str(unit.get("id", "")): int(unit.get("rounds_used", 0) or 0)
        for unit in (ctx.output.get("units") or ())
        if isinstance(unit, dict)
        and isinstance(unit.get("rounds_used"), int)
        and not isinstance(unit.get("rounds_used"), bool)
        and unit.get("rounds_used", 0) > 0
    }
    if not given:
        return
    try:
        run_set(root, ctx.run_id, rounds_given=given)
    except StoreError as exc:  # the count is a record, never a stop
        # WR-team-handoff-6: the fault is named, never swallowed — a run
        # record over its cap loses the figure silently otherwise. The
        # name reaches the answer: `survey_answer` has copied ctx.errors
        # into the result's notes already, so the note is appended to the
        # copied list too (WR-team-handoff-6 part 5).
        fault = f"the rounds figure was not recorded: {exc}"
        ctx.errors.append(fault)
        config = ctx.output.get("config")
        if isinstance(config, dict):
            config.setdefault("notes", []).append(fault)


def _team_on(root) -> bool:
    from ..claims import team_on

    return team_on(root)


# >>> rows
ROWS = (
    Row("checkpoint", "closure", "handoff", checkpoint_handoff),
    Row("checkpoint", "push", "sync", checkpoint_sync),
    Row("survey", "answer", "rounds", survey_rounds),
)
# <<< rows
