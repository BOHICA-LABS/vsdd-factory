"""T-BRANCH's blocks in the survey (plan widen/wave-6/team-delivery.md 3.4;
RESOLUTIONS-team.md P5).

``units`` (survey, after ``answer``, before ``row_team_claims``' row there by
module-name order) turns what ``row_team_delivery`` kept in
``ctx.team_arrivals`` into blocked units. A bring-in the table blocked reads
as a conflict: the closure gains ``adoption = {kind: "conflict", detail, at}``
and the unit ``blocked = {kind: "conflict", decision: "", open: true}``. A
story the budget could not read is ``environment``: the unit's ``blocked``,
no closure key. ``open`` is true in both, so ``starts`` keeps the unit out of
the batch the run is about to claim, and ``row_team_claims`` counts the batch
after this row wrote it. In a ``story`` run either block is ``Stop`` with the
detail: the story's survey ends.
"""

from __future__ import annotations

from . import Ctx, Row, Stop
from .row_team_delivery import UNREAD

__all__: list[str] = []

_CONFLICT = "conflict"
_ENVIRONMENT = "environment"


def _blocked_unit(kind: str) -> dict:
    return {"kind": kind, "decision": "", "open": True}


def survey_blocks(ctx: Ctx) -> None:
    """The ``units`` row: the blocks of the bring-in table's answers (P5)."""
    from ...delivery import branch as BR
    from ..cycles import closure_update
    from ..store import now as now_stamp

    arrivals = getattr(ctx, "team_arrivals", None) or {}
    if not arrivals:
        return
    story_run = ctx.frame.workflow == "story"
    by_id = {str(one.get("id", "")): one for one in ctx.output.get("units") or []}
    for story, arrival in arrivals.items():
        state = str(getattr(arrival, "state", "") or "")
        if state in BR.BLOCKED:
            kind = _CONFLICT
            detail = str(getattr(arrival, "detail", "") or "")

            def adopt(record: dict, _detail: str = detail) -> None:
                record["adoption"] = {"kind": _CONFLICT, "detail": _detail,
                                      "at": now_stamp()}

            # the adoption key is this run's own act: a story the run does
            # not hold — another member's at a hub — is left as it stands
            if story_run or story in by_id:
                closure_update(ctx.root, ctx.cycle, "story", story, adopt)
        elif state == UNREAD:
            kind = _ENVIRONMENT
            detail = str(getattr(arrival, "detail", "") or "")
        else:
            continue
        unit = by_id.get(story)
        if unit is not None:
            unit["blocked"] = _blocked_unit(kind)
        if story_run:
            raise Stop(detail)


ROWS = (
    Row("survey", "answer", "team_blocks_units", survey_blocks),
)
