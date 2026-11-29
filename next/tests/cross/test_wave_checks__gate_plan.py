"""P13/P25 cross test (plan widen/wave-2/gate-plan.md 4): the module map
reader the route's criticality join consumes — ``vsdd.gates.checks.modules``
by the grammar of wave-checks 5.4 — and D12's join with the agent's list.
When wave-checks is on the stack the real reader and its grammar are
exercised, never a stand-in (WR-gate-plan-19); the map is written at the
place the artifact registry gives, the place the reader reads, and the
reader-less path of ``feature_route._critical_modules`` is made absent by
the test itself, on every tree (STACK-wave-checks-1)."""

import sys
from pathlib import Path

from tests.unit import gate_plan_project as gp
from vsdd.gates import feature_route as FR
from vsdd.policy import load as load_policy

#: The map's place under a project root, the registry cell ``glob`` of the
#: ``module-map`` artifact — derived, never typed (STACK-wave-checks-1).
_MAP_GLOB = str(load_policy("artifacts")["module-map"]["glob"])


def _provider():
    """The wave-checks reader when it is on the stack, else ``None``."""
    try:
        from vsdd.gates.checks import modules as provider
    except ImportError:
        return None
    return provider


def _write_map(root: Path, text: str) -> Path:
    """The map into the place the registry gives, parents included."""
    place = root / _MAP_GLOB
    place.parent.mkdir(parents=True, exist_ok=True)
    place.write_text(text, encoding="utf-8")
    return place


def _shape_project_root(root: Path) -> None:
    """The project root the reader reads within: the reader takes the
    criticalities the map's rows may name from the project configuration's
    ``mutation.kill_rate`` (``modules._criticalities``); a configuration of
    the schema version alone fills the rates by their defaults."""
    factory = root / ".factory"
    factory.mkdir(exist_ok=True)
    (factory / "factory.toml").write_text("schema = 1\n", encoding="utf-8")


_GOOD_MAP = (
    "[[module]]\nname = 'app'\npaths = ['app/**']\ncriticality = 'critical'\n"
    "[[module]]\nname = 'aux'\npaths = ['aux/**']\ncriticality = 'low'\n"
)


def test_derive_joins_the_maps_critical_modules(tmp_path):
    """D12: a module the map calls critical makes the fast route standard,
    even when the agent's ``critical_modules`` stays empty. With the real
    reader on the stack, a written ``modules.toml`` is read by the real
    grammar; a module with no row in it is never critical by silence, and a
    map that does not parse answers with the reason that holds "no trivial
    route" — never a silent trivial route (5.1)."""
    delta = {
        "intent": "enhancement", "severity": "",
        "contracts_changed": [], "contracts_added": [],
        "modules": ["app", "aux"], "critical_modules": [],
        "ui": False, "cross_repo": [], "files_estimate": 2,
    }
    provider = _provider()
    if provider is not None:
        # the real reader: the map at the place the registry gives, the
        # project configuration answering the criticalities, the real grammar
        _shape_project_root(tmp_path)
        _write_map(tmp_path, _GOOD_MAP)
        critical, notes = FR._critical_modules(tmp_path, delta)
        assert "app" in critical and "aux" not in critical, (critical, notes)
        route, _ = FR.derive(delta, critical=critical)
        assert route == "standard"
        # a module the real map has no row for is named
        stranged = dict(delta, modules=["app", "unmapped"])
        critical, notes = FR._critical_modules(tmp_path, stranged)
        assert any("unmapped" in one for one in notes), notes
        # a map that does not parse, through the real reader: the reason
        # holds "no trivial route", and the route never stays trivial —
        # 5.1's flip to standard in ``feature_route._measure``, measured
        # here by FR.measure behind the real reader (the unit tier measures
        # the same flip through the stand-in)
        _write_map(tmp_path, "not TOML {{{")
        silenced = dict(delta, modules=["app"], critical_modules=[])
        critical, notes = FR._critical_modules(tmp_path, silenced)
        assert notes and "no trivial route" in " ".join(notes), notes
        root = gp.project(tmp_path / "measure")
        _write_map(root, "not TOML {{{")
        run = gp.feature_run(root, "standard")
        analysis = gp.delta_file(
            tmp_path, intent="enhancement", modules=["app"], files_estimate=4,
            contracts_changed=[], contracts_added=[])
        with gp.surveys_installed():
            out = FR.measure(root, "", run, delta_file=str(analysis))
        assert out["route"] == "standard", out
        assert any("cannot be read" in one and "no trivial route" in one
                   for one in out["reasons"]), out["reasons"]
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


def test_no_map_on_the_stack_is_a_reason(tmp_path, monkeypatch):
    """5.1: the reader absent — the route answers with the reason, and never
    trivial by the map's silence. The test makes the provider absent itself
    and puts back what was there: ``None`` under
    ``sys.modules['vsdd.gates.checks.modules']``, so every import of it
    raises the ImportError the answer lives behind, and the parent package's
    ``modules`` attribute dropped — the ``from .checks import modules`` path
    with it (STACK-wave-checks-1)."""
    monkeypatch.setitem(sys.modules, "vsdd.gates.checks.modules", None)
    import vsdd.gates.checks as checks

    monkeypatch.delattr(checks, "modules", raising=False)
    delta = {
        "intent": "enhancement", "severity": "",
        "contracts_changed": [], "contracts_added": [],
        "modules": ["app"], "critical_modules": [],
        "ui": False, "cross_repo": [], "files_estimate": 2,
    }
    critical, notes = FR._critical_modules(Path(tmp_path), delta)
    assert critical == {"app"} or critical == set()
    assert "not built yet" in " ".join(notes)
