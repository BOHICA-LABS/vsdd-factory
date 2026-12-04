"""The stand-in row of ``script-origin`` in a fixture registry: it sets the
shipped verdict a real judge would (form F3; plan
widen/wave-4/origin-refusals.md 3.5). A hook-runner test that sends a step
identity adds :data:`tests.hooks.origin_steps.SHIPPED_ROW` to its entries
and lets this row put ``ctx.origin`` on the call's context.
"""

from __future__ import annotations

__all__ = ["check"]


def check(ctx, cfg):
    """Set the shipped verdict; refuse nothing, print nothing."""
    from tests.unit.caller_markers import shipped

    ctx.origin = shipped()
    return None
