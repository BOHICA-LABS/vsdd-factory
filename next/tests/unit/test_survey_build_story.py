"""The story as a frame (plan widen/wave-3/survey-build.md 7, ``st``): row
1 of 1.4 at every step — the base's keys with their values typed here
(RS P14) — and a row module added to ``FR/`` running for ``story``
(``st::rows_reach``).

The project is the story-ready one, team use off, no ``[flags]``: no row of
another unit changes the answer.
"""

from __future__ import annotations
import json


from tests.unit import story_progress
from tests.unit import survey_build_project as sbp
from tests.unit import survey_plan_project as spp
from tests.unit.survey_plan_project import caller_key  # noqa: F401

import pytest

STORY = story_progress.STORY
CYCLE = story_progress.CYCLE
WAVE = "w1"

SURVEY_KEYS = (
    "ok", "error", "run_id", "workflow", "subject", "cycle", "scope",
    "project_dir", "plugin_root", "head", "preconditions", "done", "units",
    "config", "limits", "spikes_used", "rounds_used", "decisions", "waived",
    "next",
)

CONFIG_KEYS = ("tier_override", "review_rules", "holdout", "notes", "revise",
               "guidance", "frame")


def _survey(root, *extra: str, key: str | None = None, tmp=None):
    from tests.unit.story_ready import run_vsdd

    argv = ("survey", "story", "--subject", STORY, *extra, "--json")
    environ = {"HOME": str(tmp or root.parent), "VSDD_CALLER": key or caller_key(root)}
    code, out, err = run_vsdd(root, *argv, environ=environ)
    return code, (json.loads(out) if out.strip() else {}), err


def test_same_as_base(tmp_path):
    """Row 1: ``survey story`` on the story-ready project, every step live,
    prints the base's keys with the base's values typed here (RS P14):
    ``done`` is the closure's — an earlier run's review step record puts
    nothing in it (WR-survey-build-10)."""
    root = sbp.make(tmp_path)
    code, data, err = _survey(root)
    assert code == 0, err
    for field in SURVEY_KEYS:
        assert field in data, field
    assert data["ok"] is True
    assert data["workflow"] == "story"
    assert data["subject"] == STORY
    assert data["cycle"] == CYCLE
    assert data["run_id"]
    assert data["scope"] in ("delta", "full")
    assert isinstance(data["units"], list) and data["units"]
    unit = data["units"][0]
    assert unit["id"] == STORY
    assert set(CONFIG_KEYS) <= set(data["config"])
    assert data["config"]["tier_override"] is None
    assert data["config"]["frame"] == {}
    assert data["preconditions"][0]["name"] == "project_ready"
    assert data["done"] == []  # the closure holds no stage entries yet

    # an earlier run's review step record is no done entry: the closure's
    # entries are the story's done (break: the built-in done step)
    from vsdd.state import steps as steps_mod

    record = {
        "step": {"run": data["run_id"], "name": "review",
                 "workflow": "story", "subject": STORY, "attempt": 1,
                 "method": "tdd"},
        "status": "done", "summary": "review", "head": sbp.head_of(root),
        "artifacts": [], "gates": [], "data": {},
    }
    steps_mod.store_step(root, record, "clerk", record["head"])
    code, data, err = _survey(root)
    assert code == 0, err
    assert data["done"] == [], data  # still the closure's entries


@pytest.mark.origin_refused
def test_the_no_marker_answer_lists_its_rows(tmp_path):
    """RS P14's no-marker answer, at the listing D2 decides for the row
    ``shipped_script`` (RS P3): the refusal lists the rows judged so far —
    project_ready, hooks_alive, shipped_script — and the frame's own rows
    are judged later, on synced state under team use."""
    from tests.unit.story_ready import run_vsdd

    root = sbp.make(tmp_path)
    code, out, err = run_vsdd(root, "survey", "story", "--subject", STORY,
                              "--json", environ={"HOME": str(tmp_path)})
    data = json.loads(out)
    assert code == 1
    names = [row["name"] for row in data["preconditions"]]
    assert names == ["project_ready", "hooks_alive", "shipped_script"], names
    assert data["error"].startswith("hooks_alive: no caller marker"), data["error"]
    assert "shipped_script: [origin/unjudged]" in data["error"], data["error"]


def test_same_as_base_checkpoint(tmp_path):
    """Row 1: ``checkpoint story`` at every step of the story-ready
    project; the base's keys, typed here."""
    root = sbp.make(tmp_path)
    code, survey, err = _survey(root)
    assert code == 0, err
    from tests.unit.story_ready import run_vsdd

    code, out, err = run_vsdd(root, "checkpoint", "story", "--run",
                              survey["run_id"], "--json",
                              environ={"HOME": str(root.parent), "VSDD_CALLER": caller_key(root)})
    assert code == 0, err
    data = json.loads(out)
    for field in ("ok", "error", "status", "progress", "decisions", "next"):
        assert field in data, field
    assert data["status"] == "partial", data  # the typed value (RS P14)


def test_story_without_subject_is_usage(tmp_path):
    """A missing ``--subject`` is a usage refusal, exit 2 (finding
    S3R-survey-2)."""
    from tests.unit.story_ready import run_vsdd

    root = sbp.make(tmp_path)
    code, _out, err = run_vsdd(root, "survey", "story", "--json", environ={
        "HOME": str(tmp_path), "VSDD_CALLER": caller_key(root)})
    assert code == 2
    assert "--subject" in err


def test_refusal_leaves_no_lock(tmp_path):
    """A story whose spec is unmet: exit 1, no lock taken (fr::refused)."""

    root = sbp.make(tmp_path)
    from tests.unit._repo import set_keys

    set_keys(root, "commands", test="", test_report="")
    code, data, _err = _survey(root)
    assert code == 1
    assert data["ok"] is False
    from vsdd.state.locks import lock_entries

    assert lock_entries(root) == []


def test_rows_reach(tmp_path):
    """A row module added to ``FR/`` runs for ``story`` (P1): a survey row
    after ``marker`` and a checkpoint row after ``run`` both see the story
    ctx (RS P14's second half; the row order the story tests pin)."""
    from tests.unit.story_ready import run_vsdd

    root = sbp.make(tmp_path)
    seen: list = []

    with spp.probe_row("survey", "marker", "probe_story",
                       lambda ctx: seen.append(("survey", ctx.subject))):
        with spp.probe_row("checkpoint", "run", "probe_story_cp",
                           lambda ctx: seen.append(("checkpoint", ctx.subject))):
            code, data, err = _survey(root)
            assert code == 0, err
            code, out, err = run_vsdd(
                root, "checkpoint", "story", "--run", data["run_id"],
                "--json", environ={"HOME": str(tmp_path), "VSDD_CALLER": caller_key(root)})
            assert code == 0, err
    assert ("survey", STORY) in seen
    assert ("checkpoint", STORY) in seen


def test_settlement_hold_refusal(tmp_path):
    """The settlement hold (P3OPS-14 part 2) is the frame row: a story an
    active spike request holds waits on it, the remedy with the mission."""
    root = sbp.make(tmp_path)

    import unittest.mock as mock

    def held(root_, cycle_, story_):
        return {"spike": "SP-001", "request": "CR-001"}

    with mock.patch("vsdd.state.surveys.settle.hold", held):
        code, data, err = _survey(root)
    assert code == 1
    assert f"story {STORY} waits on spike SP-001" in (
        str(data.get("error", "")) + err)


def test_walled_waiver_expands_and_directed_open_findings(tmp_path, monkeypatch):
    """WB-verdicts-rest-2 and WB-prelude-7 through the survey (WR-survey-
    build-20): a waiver word ``walled:<12 hex>`` reaches ``units[0].waived``
    as the walled finding's own key — which the script's ``judge`` reads as
    advisory (the conformance cases j10 and j11 hold judge()'s side) — and
    a directed unit carries its open findings."""
    root = sbp.make(tmp_path)
    from vsdd.state import verdicts

    key = "a-walled-finding"
    sbp.plan_waves(root, {WAVE: [STORY]})
    sbp.admit(root, CYCLE, STORY)
    monkeypatch.setattr(verdicts, "waivers",
                        lambda project, subject: [verdicts.walled_key(key)],
                        raising=False)  # the raw waiver word the script reads
    monkeypatch.setattr(verdicts, "rebuilt",
                        lambda project, subject: {"walled": [key]}, raising=False)
    blocking = [{"key": "open-1", "severity": "high"}]
    monkeypatch.setattr(verdicts, "public_verdict", lambda project, subject: {
        "blocking": blocking,
        "deferred": [], "advisory": [], "dismissed": [],
    }, raising=False)
    code, data, err = _survey(root)
    assert code == 0, err
    unit = data["units"][0]
    assert unit["waived"] == [key], unit  # break: the raw walled:<hex> word
    assert unit["open_findings"] == blocking, unit  # break: no line (KeyError)


def test_checkpoint_story_on_an_ended_run_types_the_statuses(tmp_path):
    """WR-survey-build-9: an ended run answers the story statuses — open
    decision ``blocked``, ``--outcome failed`` ``failed``, a mismatched
    ``--subject`` the usage refusal. The closed-status reading of the
    closures would answer ``partial`` for the first two (break)."""
    from tests.unit.story_ready import run_vsdd
    from vsdd.state.cycles import closure_update
    from vsdd.state.decisions import decision_open
    from vsdd.state.runs import run_end

    root = sbp.make(tmp_path)
    code, survey, err = _survey(root)
    assert code == 0, err
    decision_open(root, cycle=CYCLE, kind="blocked", subject=STORY,
                  packet="# blocked", reason="environment")
    closure_update(root, CYCLE, "story", STORY,
                   lambda record: record.update({"decision": f"blocked.{STORY}"}))
    run_id = survey["run_id"]
    run_end(root, run_id)

    environ = {"HOME": str(tmp_path), "VSDD_CALLER": caller_key(root)}
    code, out, err = run_vsdd(root, "checkpoint", "story", "--run", run_id,
                              "--json", environ=environ)
    assert code == 0, err
    assert json.loads(out)["status"] == "blocked", out

    code, out, err = run_vsdd(root, "checkpoint", "story", "--run", run_id,
                              "--outcome", "failed", "--json", environ=environ)
    assert code == 0, err
    assert json.loads(out)["status"] == "failed", out

    code, _out, err = run_vsdd(root, "checkpoint", "story", "--run", run_id,
                               "--subject", "S-other", "--json", environ=environ)
    assert code == 2, err
    assert "S-other" in err, err


def test_deferred_finding_is_an_object_valid_against_the_schema(
        tmp_path, monkeypatch):
    """WR-survey-build-2: a stored (patched) public verdict whose deferred
    findings are objects gives a survey that exits 0, ``units[0].deferred``
    led by the object, valid against story-unit.schema.json (break: the
    keys returned again)."""
    root = sbp.make(tmp_path)
    from vsdd.state import verdicts

    deferred = [{"key": "D-1", "severity": "low"}]
    monkeypatch.setattr(verdicts, "public_verdict", lambda project, subject: {
        "blocking": [], "deferred": deferred,
        "advisory": [], "dismissed": [],
    }, raising=False)
    code, data, err = _survey(root)
    assert code == 0, err
    unit = data["units"][0]
    assert unit["deferred"] == deferred, unit
    from vsdd.schema import load_registry, validate
    from vsdd.state.store import SCHEMA_DIR, schema_of

    registry = load_registry(SCHEMA_DIR)
    problems = validate(unit, schema_of("story-unit"), registry)
    assert not problems, problems


def test_adoption_note_reaches_config_notes(tmp_path):
    """WR-survey-build-16 (5.1): an ``adoption`` that is no object is no
    conflict and is named in ``config.notes`` — the units run before the
    notes are copied (WR-survey-build-14)."""
    from vsdd.state.cycles import closure_update

    root = sbp.make(tmp_path)
    closure_update(root, CYCLE, "story", STORY,
                   lambda record: record.update({"adoption": "weird"}))
    code, data, err = _survey(root)
    assert code == 0, err
    notes = [str(note) for note in data["config"]["notes"]]
    assert any("adoption is no object" in note for note in notes), notes
    unit = data["units"][0]
    assert unit["blocked"] == {"kind": "", "decision": "", "open": False}, unit
