"""The cross test of promise 6 ([[Q6]] of RESOLUTIONS-gates.md; gate-sweep
provides, delivery-governed consumes): `sweep_data(project, run) -> list`,
each entry `{sweep, findings, fixable, run, sha, truncated}`, raising
`StoreRefused("unsafe_id")` and `StoreCorrupt` only.

Skips, naming the unit and the promise, while `gate-sweep` is not on the
tree.
"""

from __future__ import annotations

import importlib.util

import pytest

from tests.unit import delivery_governed_fixtures as gf
from tests.unit import story_ready


def _sweep_data():
    spec = importlib.util.find_spec("vsdd.gates.gate_sweep")
    if spec is None:
        pytest.skip("gate-sweep is not on the tree yet: the promise is Q6 "
                    "(gate_sweep.sweep_data feeds `story new-fix --maintain`)")
    from vsdd.gates.gate_sweep import sweep_data

    return sweep_data


def test_sweep_data_feeds_maintain(tmp_path, monkeypatch):
    """The real `sweep_data` serves `--maintain`: the fixable findings of the
    measured sweeps become fix stories."""
    ns = story_ready.make_project(tmp_path)
    gf.set_cycle_kind(ns, "maintenance")
    run = gf.make_run(ns, workflow="maintain", cycle="")
    # the run's evidence directory carries one measured sweep
    directory = ns / ".factory" / "local" / "evidence" / "sweep" / "data" / run
    directory.mkdir(parents=True, exist_ok=True)
    finding = gf.finding("audit:x", owner="devops")
    record = {"sweep": "audit", "findings": [finding], "fixable": ["audit:x"],
              "run": run, "sha": "0" * 40, "truncated": False}
    (directory / "audit.json").write_text(__import__("json").dumps(record),
                                          encoding="utf-8")
    sweep_data = _sweep_data()
    entries = sweep_data(ns, run)
    assert entries and entries[0]["sweep"] == "audit"
    out = gf and gf and _new_maintain(ns, run)
    assert out["ok"], out["error"]
    assert len(out["units"]) == 1 and out["units"][0]["kind"] == "chore"


def test_sweep_data_refuses_an_unsafe_run(tmp_path):
    """Q6: `StoreRefused("unsafe_id")` for an unsafe run id, `[]` for none."""
    from vsdd.state.store import StoreRefused

    sweep_data = _sweep_data()
    ns = story_ready.make_project(tmp_path)
    assert sweep_data(ns, "no-such-run") == []
    with pytest.raises(StoreRefused):
        sweep_data(ns, "../x")


def _new_maintain(root, run: str) -> dict:
    from vsdd.delivery.newfix import new_fix

    return new_fix(root, run_id=run, maintain=True, wave="", verify=False,
                   round_number=0)
