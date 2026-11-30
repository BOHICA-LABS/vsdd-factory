"""The ``lifecycle-log`` rule ([[rule:lifecycle-log]]): record the agent and
session lifecycle, and stop the products an agent left running.

Recording only, fail open. The lock's liveness stays the core's (D1):
``main._liveness`` refreshes on every guarded call and releases at session
end, wired with no rule. On ``SubagentStop`` this rule stops the products that
agent started with ``vsdd env start`` and left running, limited to the
session and agent of the call; with a ``Block`` already standing among the
call's outcomes it does no stop work and logs nothing — a refused stop is not
recorded as one (D10). On ``SessionEnd`` it prunes the event files older than
the retention period, only under the proofs of the plan's destructive-actions
table (5.3), and records ``session.end`` after the prune.
"""

from __future__ import annotations

import os
from pathlib import Path

from ..hooks.model import (
    EVENT_AGENT_START,
    EVENT_AGENT_STOP,
    EVENT_RULE_ERROR,
    EVENT_SESSION_END,
)

__all__ = ["PRODUCT_GRACE", "check"]

#: Seconds a product is given to exit on its own before it is killed.
PRODUCT_GRACE = 0.5

_ENTRY_ID = "lifecycle-log"

#: The jobs module, imported on first use so a fault there is a logged event
#: and not a dead rule; a test stands a double in its place.
_JOBS = None


def _jobs():
    global _JOBS
    if _JOBS is None:
        from ..gates import jobs

        _JOBS = jobs
    return _JOBS


def check(ctx, cfg):
    """Record the call's lifecycle event; stop products at a stop."""
    event = ctx.event
    if event == "SubagentStart":
        ctx.log(EVENT_AGENT_START, "info", cwd=ctx.cwd)
        return None
    if event == "SubagentStop":
        _stop(ctx)
        return None
    if event == "SessionEnd":
        _end_of_session(ctx)
    return None


def _stop(ctx) -> None:
    """One agent's stop: the record of the stop, then the products. With a
    ``Block`` standing (a gate refused the stop) nothing is done or logged."""
    if ctx.blocked:
        return
    # The record goes out first (plan 3.1 "before the stop", 5.2 "the event,
    # then the stop"): a stop cut off part-way — the 4 s deadline raises a
    # BaseException this rule cannot catch, and Claude Code's own cancel is
    # not ours to catch either — has still recorded the stop, with the live
    # products this session and agent had at it (P11). The count itself is
    # for the record only: a fault there is logged and the record and the
    # stop still happen, as plan 5.1 promises for the stop work (WR-review).
    try:
        pending = _live_products(ctx)
    except Exception as exc:
        ctx.log(
            EVENT_RULE_ERROR,
            "error",
            rule=_ENTRY_ID,
            error=f"{type(exc).__name__}: {exc}",
            fail="open",
        )
        pending = 0
    ctx.log(EVENT_AGENT_STOP, "info", cwd=ctx.cwd, stopped=pending)
    if not ctx.agent_id:
        return
    try:
        _jobs().stop_products(
            ctx.root or ctx.project,
            agent_id=ctx.agent_id,
            session_id=ctx.session_id,
            grace=PRODUCT_GRACE,
        )
    except Exception as exc:
        # Never a crash of the call: the stop failed, and it is said out
        # loud (5.1). The record of the stop is already out above.
        ctx.log(
            EVENT_RULE_ERROR,
            "error",
            rule=_ENTRY_ID,
            error=f"{type(exc).__name__}: {exc}",
            fail="open",
        )


def _live_products(ctx) -> int:
    """The live product records of this session and agent, counted before the
    stop: the same filter :func:`stop_products` applies, so the count is what
    the stop is about to end."""
    if not ctx.agent_id:
        return 0
    where = ctx.root or ctx.project
    if not where:
        return 0
    count = 0
    for record in _jobs().list_jobs(where):
        if record.get("kind") != "product":
            continue
        if record.get("agent_id") != ctx.agent_id:
            continue
        if record.get("session_id") != ctx.session_id:
            continue
        if record.get("alive"):
            count += 1
    return count


def _end_of_session(ctx) -> None:
    """One session's end: the prune under its proofs, then the record."""
    pruned, skipped = _prune(ctx)
    fields = {"reason": str(ctx.raw.get("reason", "") or ""), "pruned": len(pruned)}
    if skipped:
        fields["prune_skipped"] = skipped
    launches_pruned, launches_skipped = _prune_launches(ctx)
    fields["launches_pruned"] = len(launches_pruned)
    if launches_skipped:
        # A skipped prune of the launch records is said out loud, not read
        # from a silent zero: launches_pruned 0 is a fact, the skip its why.
        fields["launches_prune_skipped"] = launches_skipped
    ctx.log(EVENT_SESSION_END, "info", **fields)


def _prune_launches(ctx) -> tuple:
    """The launch records of dead sessions, deleted under the same proofs as
    the event files (finding D36-6): the configuration loaded, and the
    launches directory resolving inside the governing project's
    ``.factory/local/``. Never the ending session's own record, never a file
    younger than one day whatever ``hooks.log_retention_days`` says
    ([[record:workflow-launch]], "Its life" — the launch record's reader
    refreshes a record it reads, so the file's age is the session's last
    judged step). Returns ``(names, skipped)``: a fault is a skipped prune
    with its reason, never a fault of the session end — deleting a record can
    only refuse a run, never admit one."""
    try:
        project = ctx.project
        if project is None:
            return [], "no project"
        if project.config_error is not None:
            return [], f"invalid configuration: {project.config_error}"
        days = int(project.config.get("hooks", "log_retention_days"))
        from ..hooks import launches

        # The session's own project: the root the launcher exported, the one
        # the records were written under.
        return launches.prune(ctx.root or project.root, keep=ctx.session_id or "", days=days), ""
    except Exception as exc:
        return [], f"{type(exc).__name__}: {exc}"


def _prune(ctx):
    """Delete the event files older than the retention period. Returns
    ``(names, skipped)``: ``skipped`` is a reason string when the proofs of
    5.3 failed and nothing was deleted. The proofs: the configuration loaded,
    and the resolved event directory sits inside the governing project's
    ``.factory/local/`` — a directory the override points anywhere else is
    never cleaned."""
    project = ctx.project
    if project is None:
        return [], "no project"
    if project.config_error is not None:
        return [], f"invalid configuration: {project.config_error}"
    try:
        days = int(project.config.get("hooks", "log_retention_days"))
    except (KeyError, TypeError, ValueError):
        return [], "invalid configuration: log_retention_days"
    from ..hooks import main as runner

    directory = runner.events_dir_of(ctx.env, ctx.root)
    if directory is None:
        return [], "no event directory"
    resolved = Path(os.path.realpath(directory))
    local = Path(os.path.realpath(project.root / ".factory" / "local"))
    if local != resolved and local not in resolved.parents:
        return [], f"outside the project state: {resolved}"
    from ..events import EventLog

    removed = EventLog(resolved, ctx.session_id or "unknown").prune(days)
    return removed, ""
