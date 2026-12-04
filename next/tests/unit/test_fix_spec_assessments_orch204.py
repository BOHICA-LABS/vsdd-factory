"""ORCH-204 and ORCH-205, through the real ``vsdd survey`` and real stores.

The survey of a ``spec`` unit hands the stored data of the newest done
architecture step record in ``config.frame.architecture`` (D5); a record
written before the lists were always returned, and no record at all, answer
the not-established ``False`` — the form the assessment steps are told to
establish the answer from, never a missing input. The feature's
``evolve-architecture`` alike. The config of every printed survey, a
refusal's included, carries all seven required members, empty where the
survey has nothing to say.
"""

from __future__ import annotations

import json
from pathlib import Path

from tests.unit import survey_build_project as sbp
from tests.unit import survey_plan_project as spp
from tests.unit.state_fixtures import CYCLE

ARCHITECTURE_DATA = {
    "feasibility": {"ok": True, "issues": []},
    "clones_required": ["svc"],
    "port_candidates": [],
}


def _passing_gate(monkeypatch, name: str) -> None:
    """The registered gate ``name`` measures passing now."""
    from vsdd.state import gate_evidence

    monkeypatch.setitem(gate_evidence._REGISTERED, name,
                        lambda root, subject, run, wait=0, retry="":
                        {"ok": True, "state": "ok", "passed": True})


def _survey(root, workflow, monkeypatch, *extra, tmp=None):
    for gate in ("spec", "plan", "integration"):
        _passing_gate(monkeypatch, gate)
    code, out, err = spp.vsdd(root, "survey", workflow, *extra, "--json",
                              key=spp.caller_key(root), tmp=tmp)
    assert code == 0, err
    return json.loads(out)


def _refused_survey(root, monkeypatch, workflow, *extra, tmp=None):
    """A survey that refuses before the caller marker is read (no key)."""
    for gate in ("spec", "plan", "integration"):
        _passing_gate(monkeypatch, gate)
    code, out, err = spp.vsdd(root, "survey", workflow, *extra, "--json", tmp=tmp)
    data = json.loads(out) if out.strip() else {}
    return code, data


def test_the_stored_architecture_rides_the_spec_frame(tmp_path, monkeypatch):
    """The newest done architecture record's data is the frame's, whole."""
    from vsdd.state.runs import run_open

    root = spp.make(tmp_path)
    run = run_open(root, workflow="spec", cycle=CYCLE, session="s", subject="")
    spp.step_record(root, run["id"], "architecture", workflow="spec",
                    subject="", data=dict(ARCHITECTURE_DATA))
    data = _survey(root, "spec", monkeypatch, tmp=tmp_path)
    assert data["config"]["frame"]["architecture"] == ARCHITECTURE_DATA


def test_a_record_without_the_lists_is_not_established(tmp_path, monkeypatch):
    """A done record that holds no lists — a record written before they were
    always returned — and no record at all answer the not-established form."""
    from vsdd.state.runs import run_open

    root = spp.make(tmp_path)
    run = run_open(root, workflow="spec", cycle=CYCLE, session="s", subject="")
    spp.step_record(root, run["id"], "architecture", workflow="spec",
                    subject="", data={"feasibility": {"ok": True, "issues": []}})
    data = _survey(root, "spec", monkeypatch, tmp=tmp_path)
    assert data["config"]["frame"]["architecture"] is False

    # No record at all: the same form, never a missing key.
    bare = spp.make(tmp_path / "bare")
    bare_data = _survey(bare, "spec", monkeypatch, tmp=tmp_path)
    assert bare_data["config"]["frame"]["architecture"] is False


def test_a_record_of_another_cycle_or_subject_is_not_the_units(tmp_path, monkeypatch):
    """The frame reads this unit's records only (D5): a done architecture of
    another cycle, and one of another subject, with none in this unit's cycle
    and subject, answer the not-established form."""
    from vsdd.state.runs import run_open

    root = spp.make(tmp_path)
    older = run_open(root, workflow="spec", cycle=f"{CYCLE}-earlier", session="s", subject="")
    spp.step_record(root, older["id"], "architecture", workflow="spec",
                    subject="", data=dict(ARCHITECTURE_DATA))
    data = _survey(root, "spec", monkeypatch, tmp=tmp_path)
    assert data["config"]["frame"]["architecture"] is False, "another cycle's record is not this unit's"

    second = spp.make(tmp_path / "second")
    stranger = run_open(second, workflow="spec", cycle=CYCLE, session="s", subject="CR-042")
    spp.step_record(second, stranger["id"], "architecture", workflow="spec",
                    subject="CR-042", data=dict(ARCHITECTURE_DATA))
    data = _survey(second, "spec", monkeypatch, tmp=tmp_path)
    assert data["config"]["frame"]["architecture"] is False, "another subject's record is not this unit's"


def test_the_newest_retry_record_wins(tmp_path, monkeypatch):
    """The newest done record of the unit is read: a later attempt's lists,
    not the first attempt's (D1, the final record of the name)."""
    import time

    from vsdd.state.runs import run_open

    root = spp.make(tmp_path)
    run = run_open(root, workflow="spec", cycle=CYCLE, session="s", subject="")
    spp.step_record(root, run["id"], "architecture", workflow="spec",
                    subject="", data={"clones_required": ["old"], "port_candidates": ["old"]})
    time.sleep(0.01)  # the file times order the records; one clock tick apart
    spp.step_record(root, run["id"], "architecture-retry1", workflow="spec",
                    subject="", attempt=2, data=dict(ARCHITECTURE_DATA))
    data = _survey(root, "spec", monkeypatch, tmp=tmp_path)
    assert data["config"]["frame"]["architecture"] == ARCHITECTURE_DATA


def test_the_feature_frame_carries_the_evolve_architecture_data(tmp_path, monkeypatch):
    """A feature cycle's stored evolve-architecture data rides the frame: the
    first survey opens the feature cycle, its run stores the record, and the
    next survey of the same cycle reads it (the resumed run's shape)."""
    from vsdd.state.requests import request_new

    root = spp.make(tmp_path)
    spp.release_baseline(root)
    sbp.close_cycle(root, CYCLE)
    request_new(root, title="the change", body="CR body")
    first = _survey(root, "feature", monkeypatch, "--subject", "CR-001", tmp=tmp_path)
    assert first["run_id"], first
    spp.step_record(root, first["run_id"], "evolve-architecture", workflow="feature",
                    subject="", data=dict(ARCHITECTURE_DATA))
    data = _survey(root, "feature", monkeypatch, tmp=tmp_path)
    assert data["config"]["frame"]["architecture"] == ARCHITECTURE_DATA


def test_a_refused_survey_prints_the_whole_config(tmp_path, monkeypatch):
    """A refusal's config is the schema's empty object: all seven members,
    their empty values (ORCH-205; state/survey.py's refused survey). The
    missing caller marker is a usage refusal, exit 2, whose object the
    dispatcher prints in the schema's empty form."""
    root = spp.make(tmp_path)
    code, data = _refused_survey(root, monkeypatch, "spec")
    assert code == 2
    assert data["ok"] is False
    config = data["config"]
    assert set(config) == {"tier_override", "review_rules", "holdout",
                           "notes", "revise", "guidance", "frame"}
    assert config["tier_override"] is None
    assert config["review_rules"] == ""
    assert config["holdout"] == {"mean_min": 0, "must_pass_min": 0, "stddev_max": 0}
    assert config["notes"] == []
    assert config["revise"] == {}
    assert config["guidance"] == ""
    assert config["frame"] == {}


def test_the_assessment_methods_say_what_none_is():
    """Clause 3 of ORCH-204's ruling, in the methods the steps read: where the
    task, the architecture and the brief name nothing to assess, the step is
    void — one record form for both methods, done with the empty list, never
    `blocked` — and `blocked` stays for a named input that is missing."""
    methods = Path("plugins/vsdd-factory/methods")
    for name, empty_list in (("port-assessment", "port_candidates"),
                             ("clone-assessment", "clones_required")):
        text = (methods / f"{name}.md").read_text(encoding="utf-8")
        assert "the step is void" in text, f"{name}: the void step is not stated"
        assert "the one record form both assessment methods share" in text, name
        assert f"returns `done` with `{empty_list}` `[]`" in text, name
        assert "never `blocked` for that" in text, name
        assert "which is the void step of `When`" in text, f"{name}: the Inputs line"
        assert "always, `[]` where the product has no service" in (methods / "architecture.md").read_text(encoding="utf-8"), \
            "architecture.md: the lists are always returned"
