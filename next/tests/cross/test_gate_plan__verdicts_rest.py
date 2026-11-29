"""P21 (RG) through both units' real entry points: the items the plan gates
name, consumed through the verdict's ``ITEM_SOURCES`` rows. First runs on a
stack that holds ``gate-plan`` below ``verdicts-rest``; skips when the
provider is not there."""

import pytest

from tests.unit import story_ready
from vsdd.state import runs, verdicts


def _providers():
    try:
        from vsdd.gates import gate_plan, gate_spec

        return gate_spec, gate_plan
    except ImportError:
        return None


def test_item_sources_are_the_gates_rows(tmp_path):
    """The shipped ``ITEM_SOURCES`` rows name the two gate functions (P8):
    the specification verdict consumes the real ``items`` answers, and no
    missing-source problem stands when the provider is on the stack."""
    providers = _providers()
    if providers is None:
        pytest.skip("gate-plan is not on this stack yet")
    gate_spec, gate_plan = providers
    rows = {
        (perimeter, module, function)
        for perimeter, module, function in verdicts.ITEM_SOURCES
        if perimeter in ("spec", "plan")
    }
    assert ("spec", "vsdd.gates.gate_spec", "items") in rows
    assert ("plan", "vsdd.gates.gate_plan", "items") in rows
    assert callable(gate_spec.items) and callable(gate_plan.items)

    root = story_ready.make_project(tmp_path)
    run = runs.run_open(root, workflow="spec", cycle="c-1", session="sess", subject="SPEC-1")

    # The real provider answers: the promise's shape is a list or None.
    items = verdicts.items(root, "spec", "SPEC-1")
    assert items is None or isinstance(items, list)
    plan_items = verdicts.items(root, "plan", "")
    assert plan_items is None or isinstance(plan_items, list)

    # A review pass that accounts for the real items converges with no
    # missing-source problem (R8, the stood-in-free path).
    from tests.unit import verdicts_rest_fixtures as support

    support.store_pass(
        root, run["id"], "", "SPEC-1", workflow="spec", method="review-specs",
        agent_type="vsdd-factory:adversary",
        coverage=[{"item": item, "state": "checked", "note": ""} for item in (items or [])],
    )
    rebuilt = verdicts.rebuilt(root, "SPEC-1", workflow="spec")
    assert rebuilt["problems"] == []
    if items is not None:
        assert rebuilt["verdict"]["outcome"] == "converged"
        assert rebuilt["verdict"]["reason"] == "clean"
