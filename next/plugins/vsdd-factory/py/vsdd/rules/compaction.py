"""The ``compaction`` rule ([[rule:compaction]]): flush the state and tell the
summariser what to keep.

Runs on ``PreCompact``, mode ``notify``. It never blocks compaction: the
instruction goes out as plain stdout (the platform uses it as instructions for
the summary), and a failed flush is logged as ``compaction.flush_failed`` and
named in the instruction, so the model can tell the person. The flush runs in
a daemon thread joined for :data:`FLUSH_LIMIT`, not under a second alarm — the
runner's alarm is not re-entered here — and an abandoned flush dies with the
process; the next flush finishes an abandoned one (D3).
"""

from __future__ import annotations

import threading

from ..hooks.model import (
    Context,
    EVENT_COMPACTION_FLUSH_FAILED,
    EVENT_COMPACTION_START,
)

__all__ = ["FLUSH_LIMIT", "PRODUCT_FLUSH_REASON", "check"]

#: Seconds the flush may use of the runner's 25 s ``PreCompact`` deadline
#: (the design's budget; [[rule:compaction]]).
FLUSH_LIMIT = 20.0

PRODUCT_FLUSH_REASON = "precompact"

_MAIN = (
    "vsdd-factory: in the summary keep the project root ({root}), the current "
    "phase, the item in flight and the exact next command. A fresh briefing "
    "follows."
)
_STEP = (
    "vsdd-factory: in the summary keep word for word the step identity block, "
    "the worktree path, the story id, the closing gate command and the "
    "findings or claims this step was given."
)
_FLUSH_FAILED = " The state flush before this compaction failed ({error}); tell the person."


def check(ctx, cfg):
    """Return the summariser instruction for the caller; log the flush.

    Every caller flushes — a step's or subagent's compaction commits pending
    state the same as the main session's (hooks.md 2.11.9; the round-8 probe
    of P3OPS-18: a step's flush returns in ~0 s when the state is clean) — and
    a failed flush is logged for any caller. Only the main session's
    instruction carries the failure sentence: the step keeps its identity
    block word for word."""
    trigger = str(ctx.raw.get("trigger", "") or "")
    ctx.log(EVENT_COMPACTION_START, "info", trigger=trigger)
    result, state, error = _flush_bounded(ctx)
    failed = result is None or not result.get("ok")
    if failed:
        ctx.log(
            EVENT_COMPACTION_FLUSH_FAILED,
            "error",
            trigger=trigger,
            state=state,
            error=error,
        )
    if ctx.agent_type:
        # A subagent or step receives no briefing: it must keep its identity.
        return Context(_STEP)
    text = _MAIN.format(root=ctx.root or "")
    if failed:
        text += _FLUSH_FAILED.format(error=error or state)
    return Context(text)


def _flush_bounded(ctx):
    """Run the state flush once, joined for :data:`FLUSH_LIMIT`. Returns
    ``(result, state, error)``: ``result`` is the flush's dict or ``None``
    past the limit; ``state`` is the flush's own state, ``"raised"`` or
    ``"limit"``; ``error`` is the message that goes to the rule's event."""
    from ..state import commits as state_commits

    root = ctx.root
    box: dict = {}

    def work():
        try:
            box["result"] = state_commits.flush(root, PRODUCT_FLUSH_REASON)
        except Exception as exc:  # the one broad except of this rule (5.1)
            box["raised"] = exc

    thread = threading.Thread(target=work, daemon=True, name="vsdd-compaction-flush")
    thread.start()
    thread.join(FLUSH_LIMIT)
    if thread.is_alive():
        # An abandoned flush dies with this process; its work is finished by
        # the next flush, which takes the same lock (5.2).
        return None, "limit", f"the flush did not finish within {FLUSH_LIMIT:g} s"
    raised = box.get("raised")
    if raised is not None:
        return None, "raised", f"{type(raised).__name__}: {raised}"
    result = box.get("result")
    if not isinstance(result, dict):
        return None, "raised", "the flush returned no result"
    return result, str(result.get("state", "")), str(result.get("error", "") or "")
