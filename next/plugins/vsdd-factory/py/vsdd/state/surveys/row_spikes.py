"""The spike retention at the checkpoint (plan
widen/wave-3/survey-upkeep.md 3.2; finding P3REQ-12 part 1).

``spike_prune`` runs the status package's own spike-worktree repair after
every checkpoint's ``release``: a closed named spike past its retention
window, or of a delivered story, has its worktree taken away (one remover,
the repair itself; RS P13). Faults are swallowed on purpose — nothing is
returned or logged (5.1): ``vsdd status`` measures the leftover.
"""

from __future__ import annotations

__all__: list[str] = []


def spike_prune(ctx) -> None:
    from ..status_fix import repair_spike_worktrees

    try:
        repair_spike_worktrees(ctx.root, {})
    except Exception:  # noqa: BLE001 - 5.1: nothing returned or logged
        pass  # status --fix measures the leftover (the one broad catch)


from . import Row  # noqa: E402

ROWS = (
    Row("checkpoint", "release", "spike_prune", spike_prune),
)
