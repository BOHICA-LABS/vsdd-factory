"""Delivery on a team, the two answers of package M4 that name the team
(plan widen/wave-6/team-delivery-a.md 3.5; T-DELIVERY in
[[table:team-delivery-checks]]).

:func:`refusal` is the delivery's team row, read before anything else moves:
the opening sync, then the mode, then the claim. :func:`lost` answers whether
this clone has lost the story — team use on and the claim held by another
clone or unreadable — which the checkpoint's rows of part B read. ``claims``
is imported inside both, so a project with team use off pays nothing.
"""

from __future__ import annotations

from pathlib import Path

from . import checks

__all__ = ["lost", "refusal"]


def refusal(ctx, root, story, run, config) -> dict | None:
    """The team's refusal, or ``None`` when the delivery may run (3.1):
    ``None`` unless team use is on; then the opening sync (M-SYNC), the mode
    (M-MODE) and the claim (M-CLAIM), each as T-DELIVERY reads it. A
    configuration that cannot be read at all is refused with its cause
    (5.1), never silently passed."""
    from ..config import ConfigError
    from ..state import claims, sync as sync_module
    from ..state.cycles import closure_find
    from ..state.store import StoreBusy, StoreCorrupt, StoreRefused

    root = Path(root)
    try:
        on = claims.team_on(root)
    except (StoreBusy, StoreRefused, StoreCorrupt, OSError, ValueError,
            TypeError) as exc:
        return checks.refused(f"team use cannot be read: {exc}")
    if not on:
        return None

    result = sync_module.sync(root, "deliver", run=run)
    state = str(result.get("state", ""))
    if state not in ("synced", "off", "no_remote", ""):
        return checks.sync_refused(
            state, str(result.get("error", "") or ""), sync_module.remedy(result))

    try:
        mode = checks.delivery_mode(config)
    except (ConfigError, OSError, StoreBusy, StoreRefused, ValueError,
            TypeError, KeyError, AttributeError) as exc:
        return checks.refused(f"the configuration cannot be read: {exc}")
    if mode == "local":
        return checks.team_mode_refused("mode", "local")
    data = getattr(config, "data", config)
    delivery = (data or {}).get("delivery", {}) if isinstance(data, dict) else {}
    ci = str((delivery or {}).get("ci", "required"))
    if ci == "none":
        return checks.team_mode_refused("ci", '"none"')

    closure = closure_find(root, "story", story) or {}
    cycle = str(closure.get("cycle", "") or "")
    if claims.state_of(root, cycle, story) != "here":
        claim = claims.read(root, cycle, f"story.{story}") or {}
        holder = dict(claim.get("holder") or {})
        return checks.claim_refusal(story, holder)
    return None


def lost(root, cycle: str, story: str) -> bool:
    """Whether this clone has lost the story (3.5): team use on and the
    claim not held here. A fault of the claim's reads is ``True``: the
    delivery must not start on a story this clone may no longer hold."""
    from ..state import claims

    try:
        if not claims.team_on(root):
            return False
        return claims.state_of(root, cycle, story) != "here"
    except Exception:  # noqa: BLE001 - lost answers true on a fault (5.1)
        return True
