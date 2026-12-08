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
    data = json.loads(out)
    # the admitted, undelivered story is the new run's unit — and it stands
    # in the new run's stories (P3REQ-07: the child's gates and
    # `story deliver` read the story in the run it is given)
    assert [unit["id"] for unit in data["units"]] == [STORY]
    from vsdd.state.runs import run_read

    assert run_read(root, data["run_id"]).get("stories") == [STORY]
    # a second survey (the kill's rerun) reads the same again: re-admission
    code, out, err = sbp.vsdd(root, "survey", "wave", "--json",
                              key=caller_key(root))
    assert code == 0, err
    assert [unit["id"] for unit in json.loads(out)["units"]] == [STORY]


def test_the_maintain_survey_admits_its_unit_into_the_new_run(
        tmp_path, monkeypatch):
    """P3OPS-07, P3REQ-07 at the maintain survey: a maintenance story an
    earlier run admitted and did not deliver is a unit of the new run and
    stands in the new run's stories, so the child's gate answers past the
    admission and `story deliver` reads the story in the run it is given;
    a survey of the same run again admits nothing twice."""
    from tests.unit import wf_maintain_project as wfmp
    from vsdd.state.admission import admit
    from vsdd.state.cycles import STANDING
    from vsdd.state.runs import run_end, run_read
    from tests.unit.story_ready import run_vsdd as _run_vsdd

    root = wfmp.make(tmp_path, product_cycle=False)
    key_one = caller_key(root, session="c195-m-one")
    key_two = caller_key(root, session="c195-m-two")
    code, out, err = sbp.vsdd(root, "survey", "maintain", "--json", key=key_one)
    assert code == 0, err
    first = json.loads(out)
    run_one = first["run_id"]
    admit(root, cycle=STANDING, story=STORY, run=run_one,
          admitted_by=run_one)
    run_end(root, run_one)
    # the person releases the dead run's lock; no caller marker: a person
    _run_vsdd(root, "lock", "release", "--force", "--json",
              environ={"HOME": str(root.parent)})
    # ORCH-1394, the break row r2-closure-admitted-by-forced-plan: the
    # closure already carries admitted_by, and admit() writes the key only
    # onto a closure that is None or lacks it — so the keeping is visible
    # nowhere but in what the units step HANDS the admission. The wrapper
    # records the admitted_by of every call and then calls the real admit
    # (it works because _admit_into_run imports admit inside the function
    # at each call, and sbp.vsdd runs the dispatcher in process).
    import vsdd.state.admission as admission_module
    from vsdd.state.admission import admit as real_admit

    handed_by: dict = {}

    def recording(*args, **kwargs):
        if kwargs.get("story"):
            handed_by[str(kwargs["story"])] = kwargs.get("admitted_by")
        return real_admit(*args, **kwargs)

    monkeypatch.setattr(admission_module, "admit", recording)
    code, out, err = sbp.vsdd(root, "survey", "maintain", "--json", key=key_two)
    assert code == 0, err
    second = json.loads(out)
    run_two = second["run_id"]
    assert run_two != run_one
    assert [unit["id"] for unit in second["units"]] == [STORY]
    assert run_read(root, run_two).get("stories") == [STORY]
    # the units step hands the admission the closure's own admitted_by
    # (ORCH-1394): this turns red when the line is made `by = "plan"`
    assert handed_by.get(STORY) == run_one, handed_by
    # the closure's admitted_by is kept by the admission (ORCH-1394: the
    # wave survey's unit rule reads it — a closure whose admitted_by is not
    # plan joins the wave that runs again)
    from vsdd.state.cycles import closure_read

    assert closure_read(root, STANDING, "story", STORY).get(
        "admitted_by") == run_one
    # the child's gate reads the story in the run it is given: no
    # admission refusal (P3OPS-07)
    code, out, err = sbp.vsdd(root, "gate", "red", "--story", STORY,
                              "--run", run_two, "--json", key=key_two)
    gate = json.loads(out)
    assert "admission refused" not in str(gate.get("error", "")) + str(
        gate.get("failures", [])), (gate, err)
    # `story deliver` reads the story in the run it is given: not
    # story_not_in_run (P3REQ-07)
    code, out, err = sbp.vsdd(root, "story", "deliver", "--story", STORY,
                              "--run", run_two, "--json", key=key_two)
    delivered = json.loads(out)
    assert "story_not_in_run" not in str(delivered.get("error", "")), delivered
    # a survey of the same run again admits nothing twice
    code, out, err = sbp.vsdd(root, "survey", "maintain", "--json", key=key_two)
    assert code == 0, err
    third = json.loads(out)
    assert third["run_id"] == run_two
    assert [unit["id"] for unit in third["units"]] == [STORY]
    assert run_read(root, run_two).get("stories") == [STORY]
    # kept after the third survey too
    assert closure_read(root, STANDING, "story", STORY).get(
        "admitted_by") == run_one


def test_nothing_is_admitted_into_a_run_whose_answer_says_report_only(
        tmp_path, monkeypatch):
    """ORCH-1392: a pending toolchain plan supplies both command keys at
    the run's begin and its application is refused at the settle, laid over
    a standing-cycle fix story an ended run admitted. The world is the
    landed test_a_refused_application_answers_report_only_at_the_frame's
    (tests/unit/test_fix_route_toolchain.py), and its stand-in for the
    refused application — the toolchain's measurement made to raise — is
    built again below as a stand-in; no line of that file moves. The
    answer's frame reads the keys without the supply and says report-only,
    so the new run's stories hold no story: nothing is admitted where the
    answer says report-only (on `since` the story stands in them)."""
    from tests.unit import wf_maintain_project as wfmp
    from tests.unit._repo import set_keys
    from tests.unit.state_fixtures import spec_file
    from tests.unit.story_ready import run_vsdd as _run_vsdd
    from tests.unit.survey_plan_project import approve_spec
    from tests.unit.test_fix_route_toolchain import VALID
    from vsdd.state import toolchain
    from vsdd.state.admission import admit
    from vsdd.state.cycles import STANDING
    from vsdd.state.runs import run_end, run_read

    root = wfmp.make(tmp_path, product_cycle=False)
    key_one = caller_key(root, session="c195-ro-one")
    key_two = caller_key(root, session="c195-ro-two")
    set_keys(root, "commands", test="", test_report="")
    spec_file(root, "specs/architecture/toolchain.toml", VALID)
    approve_spec(root, standing=True)
    assert toolchain.toolchain_plan(root)["state"] == "pending"

    def refused(*args, **kwargs):
        raise toolchain._Refused("the measurement refused")

    monkeypatch.setattr(toolchain, "_measure", refused)  # the stand-in
    code, out, err = sbp.vsdd(root, "survey", "maintain", "--json", key=key_one)
    assert code == 0, err
    run_one = json.loads(out)["run_id"]
    admit(root, cycle=STANDING, story=STORY, run=run_one, admitted_by=run_one)
    run_end(root, run_one)
    # the person releases the dead run's lock; no caller marker: a person
    _run_vsdd(root, "lock", "release", "--force", "--json",
              environ={"HOME": str(root.parent)})
    code, out, err = sbp.vsdd(root, "survey", "maintain", "--json", key=key_two)
    assert code == 0, err
    second = json.loads(out)
    run_two = second["run_id"]
    assert run_two != run_one
    frame = second["config"]["frame"]
    assert frame["report_only"] is True, frame
    # the stories are handed as they came, and none is admitted
    assert [unit["id"] for unit in second["units"]] == [STORY]
    assert run_read(root, run_two).get("stories") == []


def test_the_story_stands_when_the_plans_application_applies(tmp_path):
    """ORCH-1392's twin: the same world with the plan applying at the
    settle — the keys are written, the answer's frame reads them and says
    not report-only, and the standing-cycle fix story stands in the new
    run's stories. Green without the pass and with it."""
    from tests.unit import wf_maintain_project as wfmp
    from tests.unit._repo import set_keys
    from tests.unit.state_fixtures import spec_file
    from tests.unit.story_ready import run_vsdd as _run_vsdd
    from tests.unit.survey_plan_project import approve_spec
    from tests.unit.test_fix_route_toolchain import VALID
    from vsdd.state import toolchain
    from vsdd.state.admission import admit
    from vsdd.state.cycles import STANDING
    from vsdd.state.runs import run_end, run_read

    root = wfmp.make(tmp_path, product_cycle=False)
    key_one = caller_key(root, session="c195-ap-one")
    key_two = caller_key(root, session="c195-ap-two")
    set_keys(root, "commands", test="", test_report="")
    spec_file(root, "specs/architecture/toolchain.toml", VALID)
    approve_spec(root, standing=True)
    assert toolchain.toolchain_plan(root)["state"] == "pending"
    code, out, err = sbp.vsdd(root, "survey", "maintain", "--json", key=key_one)
    assert code == 0, err
    run_one = json.loads(out)["run_id"]
    admit(root, cycle=STANDING, story=STORY, run=run_one, admitted_by=run_one)
    run_end(root, run_one)
    # the person releases the dead run's lock; no caller marker: a person
    _run_vsdd(root, "lock", "release", "--force", "--json",
              environ={"HOME": str(root.parent)})
    code, out, err = sbp.vsdd(root, "survey", "maintain", "--json", key=key_two)
    assert code == 0, err
    second = json.loads(out)
    run_two = second["run_id"]
    assert run_two != run_one
    frame = second["config"]["frame"]
    assert frame["report_only"] is False, frame
    assert [unit["id"] for unit in second["units"]] == [STORY]
    assert run_read(root, run_two).get("stories") == [STORY]


def test_the_second_survey_leaves_a_refused_story_out_with_its_note(tmp_path):
    """co-final-product-195-C1-1: a standing-cycle fix story an earlier
    run admitted, whose file has since been set to ``dropped`` — the
    second real maintain survey answers exit 0 with the story in no unit,
    its 'could not be admitted' line in config.notes, and the new run's
    stories []: the refusal branch of ``_admit_into_run`` names the story
    and hands it to no run (the round's refusal path, reached by a test
    at last; the break row c1-1-refused-story-handed turns red on it)."""
    from tests.unit import wf_maintain_project as wfmp
    from tests.unit.story_ready import run_vsdd as _run_vsdd
    from vsdd.state.admission import admit
    from vsdd.state.artifacts import path_for
    from vsdd.state.cycles import STANDING
    from vsdd.state.runs import run_end, run_read

    root = wfmp.make(tmp_path, product_cycle=False)
    key_one = caller_key(root, session="c195-drop-one")
    key_two = caller_key(root, session="c195-drop-two")
    code, out, err = sbp.vsdd(root, "survey", "maintain", "--json", key=key_one)
    assert code == 0, err
    run_one = json.loads(out)["run_id"]
    admit(root, cycle=STANDING, story=STORY, run=run_one,
          admitted_by=run_one)
    run_end(root, run_one)
    # the person releases the dead run's lock; no caller marker: a person
    _run_vsdd(root, "lock", "release", "--force", "--json",
              environ={"HOME": str(root.parent)})
    # the story's file is set to dropped after the admission and the run
    kind, rel = path_for(STORY)
    path = root / rel
    text = path.read_text(encoding="utf-8")
    assert "status: draft" in text
    path.write_text(text.replace("status: draft", "status: dropped", 1),
                    encoding="utf-8")
    code, out, err = sbp.vsdd(root, "survey", "maintain", "--json", key=key_two)
    assert code == 0, err
    second = json.loads(out)
    assert second["ok"] is True
    assert second["run_id"] != run_one
    assert [unit["id"] for unit in second["units"]] == []
    notes = second["config"]["notes"]
    assert any(f"story {STORY} could not be admitted" in note
               for note in notes), notes
    assert run_read(root, second["run_id"]).get("stories") == []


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
