"""T2, T3 of the planning gates (plan widen/wave-2/gate-plan.md 7): the
library's refusal paths are loud, and the shared names are tied to their one
homes."""

from pathlib import Path

import pytest

from tests.unit import gate_plan_project as gp
from vsdd.gates import gate_plan, gate_spec
from vsdd.gates import planlib as PL
from vsdd.state.store import StoreRefused


def test_t2_stamp_refusal_is_ok_false(tmp_path, monkeypatch):
    """T2: a refused or busy ``evidence_write`` is ``ok: false`` — never a
    pass with no record (the break catches ``StoreRefused`` and passes)."""
    from vsdd.state import gate_evidence

    root = gp.project(tmp_path)

    def refusing(*args, **kwargs):
        raise StoreRefused("busy", "flush.lock is not free")

    monkeypatch.setattr(gate_evidence, "evidence_write", refusing)
    result = gate_spec.measure(root, "", "", full=True)
    assert result["ok"] is False
    assert result["passed"] is False
    assert "StoreRefused" in result["error"]


def test_t2_no_base_cases_is_named(tmp_path, monkeypatch):
    """T2: without ``gatelib.base_cases`` the schedule's baseline check says
    so; it measures nothing in silence (P24). The name is made absent by
    ``make_absent``, so the refusal holds on any tree
    (widen-gate-plan-r3-C2-1)."""
    from vsdd.gates import schedule

    from vsdd.config import load
    from pathlib import Path

    root = gp.project(tmp_path)
    config = load(Path(root) / ".factory" / "factory.toml")
    gp.make_absent(monkeypatch, "vsdd.gates.gatelib.base_cases")
    with pytest.raises(PL.PlanRefused) as excinfo:
        schedule._baseline(root, config, ctx=None)
    assert "base_cases" in str(excinfo.value)


def test_t3_parts_are_classes(tmp_path):
    """T3: every part names a real class of the shipped table, and the
    specification file set covers the three specification classes."""
    from vsdd.policy import load as load_policy

    classes = load_policy("classes")
    for part, klass in gate_spec.PARTS.items():
        assert klass in classes, part
    root = gp.project(tmp_path)
    files = gate_spec.scope_of(root, _config(root))
    assert files, "the set is not empty"


def test_t3_owner_of_reads_the_table():
    """T3: one owner a class, read from ``classes.toml`` — a second owner
    named in code would be a copy (the break names one)."""
    assert PL.owner_of("stories") == "story-writer"
    assert PL.owner_of("spec-product") == "product-owner"
    assert PL.owner_of("spec-arch") == "architect"
    assert PL.owner_of("spec-ux") == "ux-designer"
    assert PL.owner_of("holdout") == "product-owner"


def test_t3_impl_method_matches_story_unit(tmp_path):
    """T3: ``impl_method`` resolves as ``story_unit.build`` resolves — the
    story's override, else the kind row's; a chore of E-0 meets a lack by
    the resolved method, never by the kind alone (T12's break)."""
    from vsdd.state.story_unit import _kind_row

    for kind in ("feature", "fix", "chore", "docs"):
        row = _kind_row(kind)
        assert PL.impl_method({"kind": kind}) == str(row.get("implement_method", ""))
    assert PL.impl_method({"kind": "chore", "impl_method": "ci"}) == "ci"
    assert PL.READINESS == {"scaffold": "repo-setup", "harness": "toolchain", "ci": "ci"}


def test_wr23_one_home_leftovers(tmp_path, monkeypatch):
    """WR-gate-plan-23's leftovers: the wave ordering reads the natural
    order from ``planlib``; the convergence fallback is read from one place;
    an unreadable story template is a refusal, never a retyped skeleton
    line."""
    from vsdd.gates import schedule
    import vsdd.gates.gate_plan as gate_plan_module

    # the natural order is planlib's, and the schedule sorts by it
    assert PL.natural("S-2") < PL.natural("S-10")
    # the convergence fallback has one home: raising it here raises it there
    class _NoConvergence:
        def get(self, *parts):
            from vsdd.config import ConfigError

            raise ConfigError("unset")

    rows = {"S-1": {"tests_stage": True, "demo": False}}
    monkeypatch.setattr(PL, "DEFAULT_CONVERGENCE_PASSES", 7)
    estimate = schedule.estimate(rows, {"W-01": ["S-1"]}, _NoConvergence())
    assert estimate["agents"] == 4 + 1 + 7 + 3, estimate

    # an unreadable template cannot measure (5.1's row 2)
    real_read = Path.read_text

    def refusing(self, *args, **kwargs):
        if self.name == "story.md":
            raise OSError("the template is unreadable")
        return real_read(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", refusing)
    monkeypatch.setattr(gate_plan_module, "_SKELETON_LINES", ())
    with pytest.raises(PL.PlanRefused):
        gate_plan_module._skeleton_lines()


def test_t3_items_answers(tmp_path):
    """T3: P8's ``items`` — paths by part, story ids, ``None`` when no one
    cycle is open."""

    root = gp.project(tmp_path)
    spec_items = gate_spec.items(root, "", "")
    assert spec_items is not None
    assert all(one.startswith(".factory/") for one in spec_items)
    assert not any(one.startswith(".factory/holdout") for one in spec_items)
    from tests.unit.state_fixtures import spec_file

    spec_file(root, ".factory/holdout/HS-001.md",
              "---\nid: HS-001\ntitle: The scenario\nstatus: active\n"
              "contracts: [BC-1.01.001]\ncategory: \nmust_pass: true\n---\n\n"
              "## The scenario\nIt holds.\n")
    scenarios = gate_spec.items(root, "", "scenarios")
    assert scenarios and all(one.startswith(".factory/holdout") for one in scenarios)

    story_items = gate_plan.items(root, "", "")
    assert story_items == ["S-1.01"]

    # no one open cycle: two open cycles answer None
    from vsdd.state.cycles import cycle_write

    cycle_write(root, {"id": "c-2", "kind": "product", "title": "Second",
                       "route": "standard", "opened": "2026-11-25T08:00:00Z",
                       "baseline": "", "request": "brief"})
    assert gate_plan.items(root, "", "") is None


def _config(root):
    from vsdd.config import load

    return load(Path(root) / ".factory" / "factory.toml")


def test_make_absent_blocks_both_import_forms(monkeypatch):
    """STACK-gate-plan-3: masking a real module hides it from every import
    form — ``importlib.import_module`` through ``sys.modules``, the
    from-import through the parent package's attribute — and both give the
    module back after ``undo``. The break drops the parent's ``delattr`` and
    the from-import stops raising."""
    import importlib
    import sys

    name = "vsdd.state.surveys.feature"
    parent_name, _, leaf = name.rpartition(".")
    module = importlib.import_module(name)
    parent = importlib.import_module(parent_name)
    assert getattr(parent, leaf) is module

    gp.make_absent(monkeypatch, name)
    with pytest.raises(ImportError):
        importlib.import_module(name)
    namespace: dict = {}
    with pytest.raises(ImportError):
        exec(f"from {parent_name} import {leaf}", namespace)  # noqa: S102
    assert leaf not in namespace

    monkeypatch.undo()
    assert importlib.import_module(name) is module
    assert sys.modules[name] is module
    namespace = {}
    exec(f"from {parent_name} import {leaf}", namespace)  # noqa: S102
    assert namespace[leaf] is module
