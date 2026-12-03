"""The units under a parent run (plan widen/wave-3/survey-build.md 7,
``un``): row 3 of 1.4 — each admitted, undelivered story is in the new run
— ``cycle_units`` by hand, ``spikes_used``, the evaluations, the retire of
D8 and the adoption-conflict key.
"""

from __future__ import annotations
import json
import pytest

from tests.unit import story_progress
from tests.unit import survey_build_project as sbp
from tests.unit.survey_plan_project import caller_key

STORY = story_progress.STORY
CYCLE = story_progress.CYCLE
WAVE = "w1"


def _prepare(tmp_path, *, waves=(WAVE,), admit=True):
    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {name: [STORY] for name in waves})
    if admit:
        sbp.admit(root, CYCLE, STORY)
    return root


def _survey(root, workflow, *extra, key=None):
    code, out, err = sbp.vsdd(root, "survey", workflow, *extra, "--json",
                              key=key or caller_key(root))
    return code, (json.loads(out) if out.strip() else {}), err


def _checkpoint(root, workflow, run_id, *extra, key=None):
    code, out, err = sbp.vsdd(root, "checkpoint", workflow, "--run", run_id,
                              *extra, "--json", key=key or caller_key(root))
    return code, (json.loads(out) if out.strip() else {}), err


def test_cycle_units_by_hand(tmp_path):
    """Planned and never run; admitted; delivered; descoped — the open unit
    list of 3.3 (WR-survey-build-3: a planned story with no closure is a
    wave unit, so the close cannot pass it over; a story a run admitted —
    a fix story — is a wave unit too, and a plan-admitted story of another
    wave stays out)."""
    from vsdd.state.cycles import closure_update
    from vsdd.state.surveys.units import cycle_units

    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {WAVE: [STORY]})
    assert cycle_units(root, CYCLE, "wave", WAVE) == [STORY]  # planned: open
    sbp.admit(root, CYCLE, STORY)
    assert cycle_units(root, CYCLE, "wave", WAVE) == [STORY]
    sbp.deliver(root, CYCLE, STORY)
    assert cycle_units(root, CYCLE, "wave", WAVE) == []
    sbp.deliver(root, CYCLE, STORY, merged_sha="")
    closure_update(root, CYCLE, "story", STORY,
                   lambda record: record.update({"descoped": "finding.S@x"}))
    assert cycle_units(root, CYCLE, "wave", WAVE) == []
    # the fix story: admitted by a run, listed nowhere, undelivered — the
    # wave that runs again admits it into its units (3.3, row 3)
    closure_update(root, CYCLE, "story", "S-fix",
                   lambda record: record.update({"admitted_by": "r-123"}))
    assert cycle_units(root, CYCLE, "wave", WAVE) == ["S-fix"]
    # a plan-admitted story listed under another wave is not this wave's
    sbp.plan_waves(root, {WAVE: [STORY], "w2": ["S-later"]})
    closure_update(root, CYCLE, "story", "S-later",
                   lambda record: record.update({"admitted_by": "plan"}))
    assert cycle_units(root, CYCLE, "wave", WAVE) == ["S-fix"]
    assert cycle_units(root, CYCLE, "wave", "w2") == ["S-later", "S-fix"]


def test_readmit_into_a_new_run(tmp_path):
    """Row 3: a kill mid-child — a new session's survey admits each
    admitted, undelivered story of the wave into the new run."""
    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {WAVE: [STORY]})
    sbp.admit(root, CYCLE, STORY)
    code, out, err = sbp.vsdd(root, "survey", "wave", "--json",
                              key=caller_key(root))
    assert code == 0, err
    # the admitted, undelivered story is the new run's unit — and a second
    # survey (the kill's rerun) reads the same again: re-admission
    assert [unit["id"] for unit in json.loads(out)["units"]] == [STORY]
    code, out, err = sbp.vsdd(root, "survey", "wave", "--json",
                              key=caller_key(root))
    assert code == 0, err
    assert [unit["id"] for unit in json.loads(out)["units"]] == [STORY]


def test_spikes_used_counts_the_units_entries(tmp_path, monkeypatch):
    """``spikes_used``: 0, 1, another unit's entry is no unit's."""
    from vsdd.state import spikes as spikes_mod
    from vsdd.state.surveys.units import spikes_used

    root = sbp.make(tmp_path)
    assert spikes_used(root, CYCLE, "story", STORY) == 0
    entries = [
        {"id": "SP-001", "asker": f"story/{STORY}", "run": "", "opened": ""},
        {"id": "SP-002", "asker": "story/S-other", "run": "", "opened": ""},
    ]
    monkeypatch.setattr(spikes_mod, "spikes_list", lambda project, **kw: entries)
    assert spikes_used(root, CYCLE, "story", STORY) == 1
    assert spikes_used(root, CYCLE, "story", "S-other") == 1


def test_conflict_key(tmp_path, monkeypatch):
    """D8: a closure whose ``adoption`` names a conflict is a unit blocked
    with kind ``conflict``, decision empty, open; an absent or empty
    adoption is no conflict; a value that is no object reads as none."""
    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {WAVE: [STORY]})
    sbp.admit(root, CYCLE, STORY)
    code, out, err = sbp.vsdd(root, "survey", "wave", "--subject", WAVE,
                              "--json", key=caller_key(root))
    assert code == 0, err

    from vsdd.state.cycles import closure_update

    closure_update(root, CYCLE, "story", STORY,
                   lambda record: record.update({"adoption": {"kind": "conflict"}}))
    code, out, err = sbp.vsdd(root, "survey", "wave", "--subject", WAVE,
                              "--json", key=caller_key(root))
    data = json.loads(out)
    assert code == 0, err
    units = [unit for unit in data["units"] if unit["id"] == STORY]
    assert units and units[0]["blocked"] == {"kind": "conflict",
                                             "decision": "", "open": True}


def test_evaluation_written_once(tmp_path, monkeypatch):
    """The evaluation row: the wave's evaluation is written by the wave
    checkpoint; a second checkpoint writes nothing new (un::evaluation)."""
    import vsdd.state.evaluations as evaluations

    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {WAVE: [STORY]})
    sbp.admit(root, CYCLE, STORY)
    sbp.deliver(root, CYCLE, STORY)
    calls = []
    monkeypatch.setattr(evaluations, "evaluation_write",
                        lambda project, **kw: calls.append(kw) or
                        {"written": True, "path": "p", "walled": [], "scores": []})
    code, out, err = sbp.vsdd(root, "survey", "wave", "--subject", WAVE,
                              "--json", key=caller_key(root))
    data = json.loads(out)
    assert code == 0, err
    sbp.vsdd(root, "checkpoint", "wave", "--run", data["run_id"], "--json",
             key=caller_key(root))
    assert calls and calls[0]["workflow"] == "wave"


def test_waiting_packet_names_the_person(tmp_path):
    """G4B-4: the stuck packet quotes the waiting answer's ``needs_person``
    when the closure's ``delivery.state`` is ``awaiting_merge``, as it does
    for a refused delivery."""
    from vsdd.state.packets import render

    root = sbp.make(tmp_path)
    sbp.await_merge(root, CYCLE, STORY, detail="the merge waits",
                    needs_person="protected_path")
    row = {"id": f"blocked.{STORY}", "kind": "blocked", "reason": "stuck",
           "summary": "2 runs without progress", "detail": "2 runs without progress"}
    _summary, packet = render("blocked", STORY, row, root=root)
    assert "Last delivery state: awaiting_merge." in packet
    assert "A person is needed: protected_path." in packet


def test_retire_serves_the_release_retro(tmp_path):
    """Un::retire (D8, WR-survey-build-5): a done record of a RELEASE run
    with ``data.superseded`` is retired — a path the registry refuses is
    the answer's error, the close standing. Serving ``maintain`` alone
    fails this."""
    from vsdd.state import steps as steps_mod
    from vsdd.state.cycles import closure_read, cycle_read

    root = _release_ready(tmp_path)
    code, data, err = _survey(root, "release")
    assert code == 0, err
    record = {
        "step": {"run": data["run_id"], "name": "retro", "workflow": "release",
                 "subject": "", "attempt": 1, "method": "tdd"},
        "status": "done", "summary": "retro", "head": sbp.head_of(root),
        "artifacts": [], "gates": [],
        "data": {"superseded": ["../escape.md"]},
    }
    steps_mod.store_step(root, record, "clerk", record["head"])
    code, data, err = _checkpoint(root, "release", data["run_id"])
    assert data["status"] == "done", data
    assert "../escape.md" in str(data.get("error", "")), data  # retire ran
    assert "could not be retired" in str(data.get("error", "")), data
    assert (cycle_read(root, CYCLE) or {}).get("closed"), data  # the close stands
    assert (closure_read(root, CYCLE, "release", "") or {}).get("state") == "closed"


def _release_ready(tmp_path):
    """The release-close project of fr::release: the decision approved, the
    release closure written."""
    from vsdd.state.cycles import closure_update
    from vsdd.state.decisions import decision_open, settle_decision

    root = _prepare(tmp_path)
    decision_open(root, cycle=CYCLE, kind="release", packet="# release",
                  ref="refs/heads/develop", digest=sbp.head_of(root))
    settle_decision(root, f"release@{CYCLE}", "approve", [], "", "sess-x")
    closure_update(root, CYCLE, "release", "",
                   lambda record: record.update({"version": "1.2.1",
                                                 "tag": "v1.2.1"}))
    return root


def test_gate_plan_judges_a_story_again_for_a_new_run(tmp_path):
    """Un::gate_plan_again (P3REQ-07 part 2, WR-survey-build-21): a story
    judged into the wave run -- ``gate plan --story``'s fast route admits
    through :func:`vsdd.state.admission.admit` -- is judged again into the
    next run: the admission run again changes nothing but the new run's
    stories."""
    from vsdd.state.admission import admit
    from vsdd.state.locks import lock_release, lock_scope, run_begin
    from vsdd.state.runs import run_end, run_read

    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {WAVE: [STORY]})
    first = run_begin(root, scope=lock_scope(root), workflow="wave",
                      subject=WAVE, session="s-1", cycle=CYCLE)
    run_one = first["run"]["id"]
    unit = admit(root, cycle=CYCLE, story=STORY, run=run_one,
                 admitted_by="plan")
    assert unit.get("id") == STORY
    assert run_read(root, run_one)["stories"] == [STORY]

    lock_release(root, run=run_one)
    run_end(root, run_one)
    second = run_begin(root, scope=lock_scope(root), workflow="wave",
                       subject=WAVE, session="s-2", cycle=CYCLE)
    run_two = second["run"]["id"]
    unit = admit(root, cycle=CYCLE, story=STORY, run=run_two,
                 admitted_by="plan")
    assert unit.get("id") == STORY  # judged again, the same unit
    assert run_read(root, run_two)["stories"] == [STORY]
    from vsdd.state.cycles import closure_read

    closure = closure_read(root, CYCLE, "story", STORY) or {}
    assert closure.get("admitted_by") == "plan"  # the stored keeper stands


def test_remove_story_forces_by_default(tmp_path):
    """WR-survey-build-15: the removal is forced by default, as at the base -
    the delivery's cleanup removes a merged story's worktree that holds an
    untracked file - and the descope's own call does not force."""
    import subprocess

    from vsdd.config import load
    from vsdd.state import worktrees

    root = sbp.make(tmp_path)
    config = load(root / ".factory" / "factory.toml")
    tree = worktrees.story_path(root, STORY)
    subprocess.run(["git", "worktree", "add", "-q", "-b",
                    worktrees.branch_name(config, STORY), str(tree)],
                   cwd=root, check=True)
    (tree / "scratch.txt").write_text("untracked\n", encoding="utf-8")
    assert worktrees.remove_story(root, STORY) is True  # forced by default
    assert not tree.exists()

    subprocess.run(["git", "worktree", "add", "-q", "-b",
                    worktrees.branch_name(config, STORY) + "-2", str(tree)],
                   cwd=root, check=True)
    (tree / "scratch.txt").write_text("untracked\n", encoding="utf-8")
    with pytest.raises(worktrees.WorktreeError):  # the gentle removal refuses
        worktrees.remove_story(root, STORY, force=False)
    assert tree.exists()  # and keeps the dirty worktree
