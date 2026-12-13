"""The round's own guard (ORCH-309): the plan survey's frame names the
cycle's stored change analysis on a delta scope, and answers no such value
in any other world.

Four real ``vsdd survey plan`` worlds on the survey-plan project: the
cycle's record given a baseline (delta) or not (full), the stored change
analysis written, or not, through the real closure store at
``cycles/<cycle>/units/feature.json`` — the place ``vsdd feature route``
stores it and ``gate plan`` reads it. The frame's ``change_analysis`` is
the standing file's path in the one world where both hold; the survey's
other frame keys (``items``, a later row's own) are nobody's business here.

Beside them: the stop's cell of the narrow second pass in the landed world
``test_fix_plan_delta_base.real_order_world`` (a feature closure that holds
no stored analysis: the frame names nothing, ORCH-309's cure), the same on
the survey-plan project, the routed twin that keeps its path, the confirmer's
fifth world (a first plan made again) with its twin, and one computed cell
said so in its own test: ``frame_config`` handed a context of its own where
the feature closure does not parse answers the empty object, as on the base.
"""

from __future__ import annotations

import json
from pathlib import Path

from tests.unit import survey_plan_project as spp
from tests.unit import test_fix_plan_delta_base as D
from tests.unit.state_fixtures import CYCLE
from tests.unit.test_fix_plan_delta_base import plan_review_ok_local  # noqa: F401

DELTA = {"intent": "feature", "contracts_changed": [], "contracts_added": [],
         "modules": []}
STAMP = "2026-12-01T08:00:00Z"


def _world(tmp_path: Path, name: str, *, baseline: bool, analysis: bool):
    """One project of the landed survey-plan shape, with the scope and the
    stored analysis the world's two flags ask for. Returns its root and the
    path the stored analysis would stand at."""
    root = spp.make(tmp_path / name)
    spp.approve_spec(root, CYCLE)
    if baseline:
        from vsdd.state.cycles import cycle_read, cycle_write

        record = cycle_read(root, CYCLE)
        record["baseline"] = "product-0"
        cycle_write(root, record)
    analysis_path = root / ".factory" / "cycles" / CYCLE / "units" / "feature.json"
    if analysis:
        from vsdd.state.cycles import closure_update

        closure_update(
            root, CYCLE, "feature", "",
            lambda record: record.update({
                "delta": {
                    "intent": "feature",
                    "contracts_changed": [],
                    "contracts_added": [],
                    "modules": [],
                },
            }),
        )
    assert analysis_path.is_file() == analysis
    return root, analysis_path


def _survey(root: Path, tmp_path: Path, name: str) -> dict:
    code, out, err = spp.vsdd(root, "survey", "plan", "--json",
                              key=spp.caller_key(root), tmp=tmp_path / name)
    assert code == 0, (out, err)
    return json.loads(out)


def test_frame_config_names_the_stored_analysis(tmp_path):
    """ORCH-309: ``frame_config`` answers the stored analysis's path where
    the scope is delta and the file stands, and no ``change_analysis`` key
    in each other world (delta without the file, full with it, full
    without it)."""
    root, analysis_path = _world(tmp_path, "delta-analysis", baseline=True, analysis=True)
    data = _survey(root, tmp_path, "delta-analysis")
    assert data["scope"] == "delta"
    frame = data["config"]["frame"]
    assert frame["change_analysis"] == str(analysis_path)
    assert Path(frame["change_analysis"]).is_file()

    root, _ = _world(tmp_path, "delta-bare", baseline=True, analysis=False)
    data = _survey(root, tmp_path, "delta-bare")
    assert data["scope"] == "delta"
    assert "change_analysis" not in data["config"]["frame"]

    root, _ = _world(tmp_path, "full-analysis", baseline=False, analysis=True)
    data = _survey(root, tmp_path, "full-analysis")
    assert data["scope"] == "full"
    assert "change_analysis" not in data["config"]["frame"]

    root, _ = _world(tmp_path, "full-bare", baseline=False, analysis=False)
    data = _survey(root, tmp_path, "full-bare")
    assert data["scope"] == "full"
    assert "change_analysis" not in data["config"]["frame"]


def test_frame_config_stop_cell_real_order(tmp_path):
    """The stop's cell (ORCH-309's cure), in the landed world: the cycle's
    feature closure stands and the plan gate's own reader reads no analysis
    in it, and the real ``vsdd survey plan --json`` answers exit 0 with scope
    delta and no ``change_analysis`` — every planner agent is told the cycle,
    the scope and the two directories alone, as on the base."""
    root, cycle = D.real_order_world(tmp_path)
    from vsdd.gates.planlib import stored_delta

    assert (root / ".factory" / "cycles" / cycle / "units" / "feature.json").is_file()
    assert stored_delta(root, cycle) == {}
    code, survey = D._survey_plan(root, tmp_path)
    assert code == 0, survey
    assert survey["scope"] == "delta"
    assert "change_analysis" not in survey["config"]["frame"]


def test_frame_config_delta_closure_without_delta_answers_as_the_base(tmp_path):
    """The stop's cell on the survey-plan project: a feature closure that
    holds no ``delta`` key, written through the real closure store as a
    checkpoint stores a stage, and the scope delta by a baseline on the
    cycle's record: the frame names no ``change_analysis``."""
    root = spp.make(tmp_path / "delta-closure-no-delta")
    spp.approve_spec(root, CYCLE)
    from vsdd.state.cycles import cycle_read, cycle_write

    record = cycle_read(root, CYCLE)
    record["baseline"] = "product-0"
    cycle_write(root, record)
    spp.stage_entry(root, CYCLE, "feature", "", "delta", at=STAMP)
    code, out, err = spp.vsdd(root, "survey", "plan", "--json",
                              key=spp.caller_key(root), tmp=tmp_path)
    assert code == 0, (out, err)
    data = json.loads(out)
    assert data["scope"] == "delta"
    assert "change_analysis" not in data["config"]["frame"]


def test_frame_config_routed_real_order_keeps_its_path(tmp_path):
    """The same order with the change analysis stored by the real route
    command in process before the checkpoint: the frame names the cycle's
    feature closure, ``.factory/cycles/<cycle>/units/feature.json`` under the
    project, written out here from the project and the cycle, and that file
    stands."""
    from tests.unit import test_fix_fast_route_story_contracts as contracts

    root, cycle, run_id = D.open_feature_on_baseline(tmp_path)
    contracts.analysis(root, run_id, tmp_path / "deltas", intent="feature",
                       contracts_added=[D.NEW_CONTRACT_ID])
    D._write_uncommitted(root, D.NEW_CONTRACT_REL,
                         D.contract_text(D.NEW_CONTRACT_ID, "The mode of a list"))
    for name in D.EVOLVE_STAGES:
        spp.step_record(root, run_id, name, workflow="feature", subject="")
    code, closed = D._checkpoint(root, tmp_path, run_id)
    assert code == 0, closed
    D._approve_spec(root, cycle)
    analysis_path = root / ".factory" / "cycles" / cycle / "units" / "feature.json"
    assert analysis_path.is_file()
    code, survey = D._survey_plan(root, tmp_path)
    assert code == 0, survey
    assert survey["scope"] == "delta"
    assert survey["config"]["frame"]["change_analysis"] == str(analysis_path)


def test_frame_config_first_plan_made_again(tmp_path):
    """A first plan made again (delta scope by a plan closed before, written
    through the real closure store): ``units/plan.json`` stands, no feature
    closure stands, and the frame names no ``change_analysis``; with the
    stored analysis written as the first world writes it, the frame names
    the path."""
    from vsdd.state.cycles import closure_path, closure_update

    root = spp.make(tmp_path / "replan-bare")
    spp.approve_spec(root, CYCLE)
    closure_update(root, CYCLE, "plan", "",
                   lambda record: record.update({"state": "closed", "closed": STAMP}))
    assert closure_path(root, CYCLE, "plan", "").is_file()
    assert not closure_path(root, CYCLE, "feature", "").is_file()
    code, out, err = spp.vsdd(root, "survey", "plan", "--json",
                              key=spp.caller_key(root), tmp=tmp_path / "bare")
    assert code == 0, (out, err)
    data = json.loads(out)
    assert data["scope"] == "delta"
    assert "change_analysis" not in data["config"]["frame"]

    root = spp.make(tmp_path / "replan-analysis")
    spp.approve_spec(root, CYCLE)
    closure_update(root, CYCLE, "plan", "",
                   lambda record: record.update({"state": "closed", "closed": STAMP}))
    closure_update(root, CYCLE, "feature", "",
                   lambda record: record.update({"delta": dict(DELTA)}))
    analysis_path = root / ".factory" / "cycles" / CYCLE / "units" / "feature.json"
    assert analysis_path.is_file()
    code, out, err = spp.vsdd(root, "survey", "plan", "--json",
                              key=spp.caller_key(root), tmp=tmp_path / "twin")
    assert code == 0, (out, err)
    data = json.loads(out)
    assert data["scope"] == "delta"
    assert data["config"]["frame"]["change_analysis"] == str(analysis_path)


def test_frame_config_unreadable_closure_answers_empty(tmp_path):
    """The reader's fault, computed and said so — no real survey runs here:
    the real one refuses at its flush before the frame is answered, on every
    tree alike. ``frame_config`` handed a context of its own in a delta world
    whose feature closure does not parse answers the empty object, as on the
    base. The test takes what the call gives, a raise among it, and asserts
    the empty object: a fault out of the frame reads red by the assertion."""
    root = spp.make(tmp_path / "c-delta-corrupt")
    spp.approve_spec(root, CYCLE)
    from vsdd.state.cycles import cycle_read, cycle_write

    record = cycle_read(root, CYCLE)
    record["baseline"] = "product-0"
    cycle_write(root, record)
    units = root / ".factory" / "cycles" / CYCLE / "units"
    units.mkdir(parents=True, exist_ok=True)
    (units / "feature.json").write_text("{not json", encoding="utf-8")
    from types import SimpleNamespace

    from vsdd.state.surveys.plan import frame_config

    try:
        answer = frame_config(SimpleNamespace(root=root, cycle=CYCLE))
    except Exception as fault:  # what the call gives, a raise among it
        answer = fault
    assert answer == {}, f"frame_config answered {answer!r}"
