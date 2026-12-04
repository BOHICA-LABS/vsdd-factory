"""The checkpoint's push_record row (wave-2 ORDER.md 6.2 R3; plan
widen/wave-2/status.md 3.8).

One row of the frame's checkpoint table, run after the push step: it stores
the push answer's ``state`` and ``error`` in the run record, so the briefing
can say the last push failed without reading the lock (finding
WR-records-locks-6, -7 and -C2-1: one fault handler — whatever the push answered is what
is stored). A row is one new module; the frame finds it by the package.
"""

from __future__ import annotations

from . import Row

__all__ = ["ROWS"]


def _store_push(ctx) -> None:
    """Store the push the checkpoint made in the run record. A store that
    refuses (a busy ``flush.lock``, a refusal) becomes one line in the
    frame's errors, not a fault through the generic handler: the checkpoint
    has already closed, flushed and pushed, so the release and answer steps
    still run, and because ``checkpoint_answer`` sets ``ok`` false for any
    error the answer is ``ok false`` with the error naming the push record
    that was not stored (finding WR-status-14)."""
    from ..runs import run_set
    from ..store import StoreBusy, StoreRefused

    try:
        run_set(
            ctx.root,
            ctx.run_id,
            push={"state": ctx.push.get("state", ""), "error": ctx.push.get("error", "")},
        )
    except (StoreBusy, StoreRefused) as exc:
        ctx.errors.append(f"the push answer was not stored in the run record: {exc}")


ROWS = (Row("checkpoint", "push", "push_record", _store_push),)
