"""P13/P25 cross test (plan widen/wave-2/gate-plan.md 4): the module map
reader the route's criticality join consumes — ``vsdd.gates.checks.modules``
by the grammar of wave-checks 5.4 — and D12's join with the agent's list.
When wave-checks is on the stack the real reader and its grammar are
exercised, never a stand-in (WR-gate-plan-19)."""

from pathlib import Path

import pytest

from tests.unit import gate_plan_project as gp
from vsdd.gates import feature_route as FR


def _provider():
    """The wave-checks reader when it is on the stack, else ``None``."""
    try:
        from vsdd.gates.checks import modules as provider
    except ImportError:
        return None
    return provider


def test_derive_joins_the_maps_critical_modules(tmp_path):
    """D12: a module the map calls critical makes the fast route standard,
    even when the agent's ``critical_modules`` stays empty. With the real
    reader on the stack, a written ``modules.toml`` is read by the real
    grammar; a module with no row in it is never critical by silence."""
    delta = {
        "intent": "enhancement", "severity": "",
        "contracts_changed": [], "contracts_added": [],
        "modules": ["app", "aux"], "critical_modules": [],
        "ui": False, "cross_repo": [], "files_estimate": 2,
    }
    provider = _provider()
    if provider is not None:
        # the real reader: a written module map, the real grammar
        (tmp_path / ".factory").mkdir(exist_ok=True)
        (tmp_path / ".factory" / "modules.toml").write_text(
            "[[module]]\nname = 'app'\npaths = ['app/**']\n"
            "criticality = 'critical'\n"
            "[[module]]\nname = 'aux'\npaths = ['aux/**']\n"
            "criticality = 'low'\n", encoding="utf-8")
        critical, notes = FR._critical_modules(tmp_path, delta)
        assert "app" in critical and "aux" not in critical, (critical, notes)
        route, _ = FR.derive(delta, critical=critical)
        assert route == "standard"
        # a module the real map has no row for is named
        stranged = dict(delta, modules=["app", "unmapped"])
        critical, notes = FR._critical_modules(tmp_path, stranged)
        assert any("unmapped" in one for one in notes), notes
        return
    with gp.modules_installed([("app", ["app/**"], "critical"),
                               ("aux", ["aux/**"], "low")]):
        critical, note = FR._critical_modules(tmp_path, delta)
        assert "app" in critical and "aux" not in critical
        route, _ = FR.derive(delta, critical=critical)
        assert route == "standard"
        route, _ = FR.derive(delta, critical=set())
        assert route == "trivial"
    with gp.modules_installed([], failing="the map does not parse"):
        critical, notes = FR._critical_modules(Path(tmp_path), delta)
        assert notes and "no trivial route" in " ".join(notes)


def test_no_map_on_the_stack_is_a_reason(tmp_path):
    """5.1: no reader on the stack — the route answers with the reason, and
    never trivial by the map's silence. Skipped, not silent, once
    wave-checks is stacked (WR-gate-plan-19)."""
    if _provider() is not None:
        pytest.skip("wave-checks is on the stack; there is no reader-less path")
    delta = {
        "intent": "enhancement", "severity": "",
        "contracts_changed": [], "contracts_added": [],
        "modules": ["app"], "critical_modules": [],
        "ui": False, "cross_repo": [], "files_estimate": 2,
    }
    critical, notes = FR._critical_modules(Path(tmp_path), delta)
    assert critical == {"app"} or critical == set()
    assert "not built yet" in " ".join(notes)
