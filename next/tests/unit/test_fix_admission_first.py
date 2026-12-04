"""The first admission writes its keys (round fix-admission-first, finding
ORCH-132), WITHOUT team use.

In a project that delivers by pull request and whose remote answers, the
wave survey's ``admit_units`` asks the adoption first, and the adoption's
write makes the story's closure (the key ``adoption``, empty when there is
nothing to adopt). The admission that follows is still the story's first:
it writes ``position``, ``admitted_by`` and the delivery stamp, keeps what
the record already holds, and a later admission changes none of them — not
even where the worktree and the branch must be restored first. The two
last tests go through the real commands: ``vsdd survey wave`` as
wave.js calls it, then ``vsdd gate plan`` — once for the metric that
counts the admitted stories, once for the ``missing`` metric that judges a
readiness chore the wave survey admitted (the round's ruling 4b). Every
remote is a bare repository under the test's own directory.
"""

from __future__ import annotations

import json
import subprocess

from tests.unit import story_progress
from tests.unit import survey_build_project as sbp
from tests.unit._repo import set_keys
from tests.unit.survey_plan_project import caller_key
from vsdd.config import load
from vsdd.state import worktrees
from vsdd.state.cycles import closure_read, closure_update
from vsdd.state.locks import lock_release, lock_scope, run_begin
from vsdd.state.runs import run_end
from vsdd.state.surveys import units as units_module
from vsdd.state.surveys.units import _open_unit

STORY = story_progress.STORY
CYCLE = story_progress.CYCLE
WAVE = "w1"


def _project(tmp_path, mode: str = "pr", *, remote: bool = True):
    """The story-ready project, its one story planned into the wave, the
    delivery mode set, and (for ``remote``) a bare repository that answers:
    ``develop`` pushed with its upstream."""
    root = sbp.make(tmp_path / "project")
    sbp.plan_waves(root, {WAVE: [STORY]})
    set_keys(root, "delivery", mode=mode)
    if remote:
        bare = tmp_path / "bare.git"
        subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True)
        subprocess.run(["git", "-C", str(root), "remote", "add", "origin", str(bare)],
                       check=True)
        subprocess.run(["git", "-C", str(root), "push", "-q", "-u", "origin", "develop"],
                       check=True, capture_output=True)
    return root


def _wave_run(root, session: str = "s-1") -> str:
    begun = run_begin(root, scope=lock_scope(root), workflow="wave",
                      subject=WAVE, session=session, cycle=CYCLE)
    assert begun["ok"] is True, begun
    return begun["run"]["id"]


def _closure(root) -> dict:
    return closure_read(root, CYCLE, "story", STORY) or {}


def _four(closure: dict) -> tuple:
    delivery = closure.get("delivery") or {}
    return (closure.get("admitted_by"), closure.get("position"),
            delivery.get("run"), delivery.get("at"))


def test_first_admission_writes_the_keys_over_the_adoptions_write(tmp_path):
    root = _project(tmp_path)
    assert closure_read(root, CYCLE, "story", STORY) is None
    run = _wave_run(root)
    answer = units_module.admit_units(root, CYCLE, [STORY], run, wait=0)
    assert answer["notes"] == [], answer["notes"]
    closure = _closure(root)
    assert closure.get("admitted_by") == "plan", closure
    assert closure.get("position") == "ready", closure
    delivery = closure.get("delivery") or {}
    assert delivery.get("run") == run, delivery
    assert delivery.get("at"), delivery
    assert delivery.get("base") and delivery.get("branch"), delivery
    assert closure.get("adoption") == {}, closure
    assert _open_unit(closure)
    assert ([unit["id"] for unit in answer["units"]] == [STORY]
            or answer["pending"] == [STORY])


def test_a_conflict_record_is_no_dead_end(tmp_path):
    root = _project(tmp_path)
    closure_update(root, CYCLE, "story", STORY,
                   lambda record: record.update(
                       {"adoption": {"kind": "conflict", "detail": "old", "at": "x"}}))
    run = _wave_run(root)
    answer = units_module.admit_units(root, CYCLE, [STORY], run, wait=0)
    closure = _closure(root)
    assert closure.get("adoption") == {}, closure
    assert closure.get("admitted_by") == "plan", closure
    assert closure.get("position") == "ready", closure
    assert (closure.get("delivery") or {}).get("run") == run, closure
    assert _open_unit(closure)
    assert ([unit["id"] for unit in answer["units"]] == [STORY]
            or answer["pending"] == [STORY])


def test_second_admission_changes_none_of_the_four(tmp_path):
    root = _project(tmp_path)
    first = _wave_run(root)
    units_module.admit_units(root, CYCLE, [STORY], first, wait=0)
    four = _four(_closure(root))
    assert four[2] == first and all(four), four
    lock_release(root, run=first)
    run_end(root, first)
    second = _wave_run(root, session="s-2")
    assert second != first
    units_module.admit_units(root, CYCLE, [STORY], second, wait=0)
    assert _four(_closure(root)) == four


def test_readmission_with_the_branch_gone_changes_none_of_the_four(tmp_path):
    """The second half of the first-admission condition keeps an admitted
    record (ORCH-132 part (c); P3REQ-07, P3OPS-07): a story wave-admitted in
    mode pr whose worktree and branch are then gone is re-admitted into a
    new run — the worktree stands again, and the four fields keep the first
    admission's values. Here the re-admission enters admit's outer branch
    (the branch is missing), so the inner condition is read on an admitted
    record — the route the second admission of the plain re-admission above
    never takes."""
    root = _project(tmp_path)
    first = _wave_run(root)
    units_module.admit_units(root, CYCLE, [STORY], first, wait=0)
    four = _four(_closure(root))
    assert all(four), four
    lock_release(root, run=first)
    run_end(root, first)
    worktrees.remove_story(root, STORY)
    assert not worktrees.story_path(root, STORY).exists()
    config = load(root / ".factory" / "factory.toml")
    branch = worktrees.branch_name(config, STORY)
    subprocess.run(["git", "-C", str(root), "branch", "-D", branch],
                   check=True, capture_output=True)
    second = _wave_run(root, session="s-2")
    assert second != first
    units_module.admit_units(root, CYCLE, [STORY], second, wait=0)
    assert _four(_closure(root)) == four
    assert worktrees.verify_story(
        root, STORY, branch, _closure(root)["delivery"]["base"])


def test_local_mode_writes_no_adoption_key(tmp_path):
    root = _project(tmp_path, mode="local", remote=False)
    run = _wave_run(root)
    units_module.admit_units(root, CYCLE, [STORY], run, wait=0)
    closure = _closure(root)
    assert closure.get("admitted_by") == "plan" and closure.get("position") == "ready"
    assert (closure.get("delivery") or {}).get("run") == run
    assert "adoption" not in closure, closure


def test_the_real_survey_and_the_plan_gate_see_the_admission(tmp_path):
    """Through the dispatcher with a caller marker, as wave.js calls it: the
    wave survey admits the story, and the plan gate counts it."""
    root = _project(tmp_path)
    key = caller_key(root)
    code, out, err = sbp.vsdd(root, "survey", "wave", "--json", key=key)
    assert code == 0, (out, err)
    survey = json.loads(out)
    assert [unit["id"] for unit in survey["units"]] == [STORY], survey
    closure = _closure(root)
    assert closure.get("admitted_by") == "plan", closure
    assert (closure.get("delivery") or {}).get("run") == survey["run_id"], closure
    _code, out, _err = sbp.vsdd(root, "gate", "plan", "--json", key=key)
    assert json.loads(out)["metrics"]["admitted"] == 1


def test_the_plan_gate_counts_the_wave_admitted_chore(tmp_path):
    """Ruling 4b of the round: the ``missing`` metric of ``vsdd gate plan
    --story`` (CL-R3 part 3) holds the readiness needs of the stored route
    that no ADMITTED story answers. A readiness chore is planned into the
    wave and admitted through the real wave survey in mode pr; under
    ORCH-132 its closure held no ``admitted_by``, and the need stood
    missing although the chore stood admitted in the wave."""
    from tests.unit import gate_plan_project as gp

    CHORE = "S-9.02"
    root = _project(tmp_path)
    gp.write_story(root, CHORE, gp.story_md(
        CHORE, kind="chore", cycle=CYCLE, contracts=[], points=None).replace(
        "kind: chore", "kind: chore\nimpl_method: repo-setup"))

    def need(record: dict) -> None:
        delta = record.get("delta") or {}
        delta["readiness"] = [{"need": "scaffold", "kind": "chore",
                               "method": "repo-setup", "repo": "",
                               "depends_on": []}]
        record["delta"] = delta

    closure_update(root, CYCLE, "feature", "", need)
    sbp.plan_waves(root, {WAVE: [STORY, CHORE]})
    key = caller_key(root)
    code, out, err = sbp.vsdd(root, "survey", "wave", "--json", key=key)
    assert code == 0, (out, err)
    survey = json.loads(out)
    assert sorted(unit["id"] for unit in survey["units"]) == [STORY, CHORE], survey
    chore = closure_read(root, CYCLE, "story", CHORE) or {}
    assert chore.get("admitted_by") == "plan", chore
    assert (chore.get("delivery") or {}).get("run") == survey["run_id"], chore
    _code, out, _err = sbp.vsdd(root, "gate", "plan", "--story", STORY,
                                "--run", survey["run_id"], "--json", key=key)
    gate = json.loads(out)
    assert gate["metrics"]["missing"] == [], gate["metrics"]
