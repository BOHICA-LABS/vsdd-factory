"""The due stages of a hub's route (plan widen/wave-5 hub-run.md 3.4;
:data:`vsdd.state.hub.DUE`).

Four rows, in the route's order — ``split``, ``synthesize``,
``contracts``, ``integrate`` — each ``{stage: fn(root, config) -> bool}``.
One that cannot measure answers ``True``: the stage's own command then
says why. The rows are read by :func:`vsdd.state.hub.route` through
``SH.DUE`` and by the ``multi`` frame's close (RH P7: the checkpoint closes
when no row holds).
"""

from __future__ import annotations

__all__ = ["contracts", "integrate", "split", "synthesize"]


def split(root, config) -> bool:
    """Due when 3.2's decision stands and an ``active`` subsystem's
    ``repo`` names no ``[[repo]]`` entry."""
    from ..state import decisions
    from ..state.store import root_of
    from . import repos

    root = root_of(root)
    try:
        latest = decisions.latest_decision(root, "spec")
        if latest is None:
            return False
        _qualified, record = latest
        # the decision's stored approval is what the structure rests on: a
        # later subsystem stales the digest (topic digests), never the
        # split's own mandate
        if record.get("status") != "approved":
            return False
        if (record.get("values") or {}).get("topology") != "split":
            return False
        entries = {row["name"] for row in repos.current_entries(root)}
        for row in repos.active_subsystems(root):
            name = str(row.get("repo", "") or "")
            if name and name not in entries:
                return True
        return False
    except Exception:
        return True  # it cannot measure: the stage's command says why


def synthesize(root, config) -> bool:
    """Due when a member exists, each member holds its baseline, the latest
    standing ``spec`` decision is not settled ``revise`` or ``rejected``
    (co-final-product-278-C1-1), and one is the ``repo`` of no ``active``
    subsystem."""
    from .. import hub as vh
    from ..state import decisions
    from ..state.store import root_of
    from ..state.surveys.feature import members_without_baseline
    from . import repos

    root = root_of(root)
    try:
        names = [str(name) for name in vh.names(config)]
        if not names:
            return False
        # the one reader of a member's baseline — the standing ingest or
        # import closure closed WITH its record: the same read the split's
        # guard makes, so the row and the split's guard read a member's
        # baseline alike (ORCH-2042, ORCH-2206, co-final-product-429-C1-1)
        waiting = members_without_baseline(root)
        if any(name in waiting for name in names):
            return False
        # a revise or a drop of the specification sends the hub back to its
        # ingest: the walk's own answer stands then, as at a single project
        # (co-final-product-278-C1-1). The decisions' own readers; a newest
        # place two records share (D4) holds no settled decision to read.
        latest = decisions.latest_decision(root, "spec")
        if latest is not None and not decisions.order_problem(root, "spec"):
            if decisions.decision_status(root, latest[0]) in ("revise", "rejected"):
                return False
        owned = {
            str(row.get("repo", "") or "")
            for row in repos.active_subsystems(root)
        }
        return any(name not in owned for name in names)
    except Exception:
        return True  # it cannot measure: the stage's command says why


def contracts(root, config) -> bool:
    """Due when a pair is ``new`` or ``stale`` (the reader's ``changed``:
    the job separates ``rebuilt`` from ``stale``)."""
    from ..state.store import root_of
    from . import gate_contracts

    root = root_of(root)
    try:
        states = gate_contracts.pairs(root, config)
    except Exception:
        return True  # it cannot measure: the stage's command says why
    return any(state in ("new", "changed") for state in states.values())


def integrate(root, config) -> bool:
    """Due when ``commands.integration`` is set, a cycle is open, the gate
    has not passed at the hub head, and a wave of the cycle is closed or
    the first clause of ``verify_ready`` holds (SB 3.6, row 17; its
    function, called). M12's remedy is due wherever this row holds."""
    from ..state import cycles
    from ..state.preconditions import _row_verify_ready
    from ..state.store import root_of
    from . import gate_integration as GI

    root = root_of(root)
    try:
        if not GI._integration_command(config):
            return False
        open_cycles = cycles.cycles_open(root)
        if not open_cycles:
            return False
        cycle = str(open_cycles[0].get("id", ""))
        if GI.passed_at(root, config):
            return False
        for wave in _waves_of(root, cycle):
            from ..state import hub as SH

            if SH.wave_closed(root, cycle, wave):
                return True
        met, _detail = _row_verify_ready(root, cycle, "")
        return bool(met)
    except Exception:
        return True  # it cannot measure: the stage's command says why


def _waves_of(root, cycle: str) -> list:
    """The distinct wave ids of the cycle's wave closures."""
    from ..hub import split_subject
    from ..state.cycles import closures_list

    waves: list[str] = []
    for closure in closures_list(root, cycle):
        if str(closure.get("workflow", "")) != "wave":
            continue
        wave, _repo = split_subject(str(closure.get("subject", "")))
        if wave and wave not in waves:
            waves.append(wave)
    return waves
