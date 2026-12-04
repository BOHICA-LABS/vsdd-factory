"""The survey's precondition row ``shipped_script`` (O-OPEN in
tables/script-origin-checks.toml; plan widen/wave-4/origin-refusals.md 3.3).

One row of the frame machine, registered after ``usage`` — before
``survey_marker``, the ``feature`` request file and ``team_sync`` (decision
D1) — so a caller the rule ``script-origin`` did not judge shipped ends the
survey before anything is read but the marker: three rows listed, the event
``origin.refused`` written, ``ok`` false, exit 1, and nothing opened, locked,
flushed or synced.

The row's own check is ``vsdd.state.origin_refusal``: this module places it
and names the refusal in the answer's ``error`` with the remedy first
(:func:`vsdd.state.origin_refusal.lead`; RS P4).
"""

from __future__ import annotations

__all__: list[str] = []

from ..store import root_of
from . import Row

#: The rows the refusal lists (decision D2): the ones judged so far. Under
#: team use the others are judged on synced state, which a refused survey
#: must not reach.
_LISTED = ("project_ready", "hooks_alive", "shipped_script")


def judge(ctx) -> None:
    """The row: read the marker once (``survey_marker`` reads the cached
    answer after it), admit a shipped verdict, refuse every other caller."""
    from .. import origin_refusal as RF
    from ..preconditions import check
    from ..surveys import Stop
    from ..store import StoreCorrupt

    key = getattr(ctx.inv, "caller_key", None) or ""
    marker = None
    if key:
        try:
            from ..callers import caller

            marker = caller(key, project=ctx.root)  # cached for survey_marker
        except StoreCorrupt:
            raise  # path H, as today: exit 1, nothing written
    origin = marker.get("origin") if isinstance(marker, dict) else None
    if RF.admits(origin):
        return
    workflow = ctx.frame.workflow
    subject = str(ctx.subject or "")
    rows = [
        row
        for row in check(
            ctx.root,
            workflow,
            subject=subject,
            hooks_alive=marker is not None,
            origin=origin,
            row_names=(),
        )
        if row["name"] in _LISTED
    ]
    ctx.output["preconditions"] = rows
    ctx.output["next"] = _next(ctx)
    _refuse_event(ctx, RF, marker, origin)
    raise Stop(_error(rows, RF, origin, workflow, subject), code=1)


def _error(rows: list, RF, origin, workflow: str, subject: str) -> str:
    """Every unmet row named; this one by its ``lead``, so the way back
    stands first in what a script passes on (RS P4)."""
    lines = []
    for row in rows:
        if row["met"]:
            continue
        if row["name"] == "shipped_script":
            lines.append(
                f"shipped_script: {RF.lead(origin, workflow=workflow, subject=subject)}"
            )
        else:
            lines.append(f"{row['name']}: {row['detail'] or 'unmet'}")
    return "; ".join(lines)


def _next(ctx) -> dict:
    """``next`` naming the workflow asked for, in the route's own form
    (RS P3): the ``--subject`` given, and ``--repo`` when it fits the
    subject's pattern — never echoed otherwise."""
    from .. import origin_refusal as RF

    args = {"subject": str(ctx.subject)} if ctx.subject else {}
    repo = str(getattr(ctx.args, "repo", "") or "")
    if repo and RF.SUBJECT_RE.fullmatch(repo):
        args["repo"] = repo
    return {"kind": "workflow", "command": ctx.frame.workflow, "args": args}


def _refuse_event(ctx, RF, marker, origin) -> None:
    """One event, ``origin.refused``, and nothing else is written (O-OPEN)."""
    session_id = str((marker or {}).get("session_id", ""))
    agent_type = str((marker or {}).get("agent_type", ""))
    fields = RF.event_fields(
        "open",
        origin,
        command="survey",
        workflow=RF.named_workflow(ctx.frame.workflow, str(ctx.subject or "")),
    )
    RF.log_refusal(root_of(ctx.root), session_id, fields, agent_type=agent_type)


ROWS = (
    Row(table="survey", after="usage", name="shipped_script", fn=judge),
)
