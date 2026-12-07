"""The claim's state at the survey's adoption, and the first admission's
keys (findings D33-26, ORCH-132; the ``sv:adopt`` seam).

Through ``admit_units`` — the survey frame's settle-step call — on a
project with a remote and team use on: the story this clone holds is
decided by the rows of ``none`` (the adopting row adopts; the conflict
row writes the closure key ``adoption`` and keeps the story out of the
run), a story held elsewhere reaches no adoption call and writes no key,
and a free story is listed and neither admitted nor adopted; with team
use off the answers are survey-upkeep's own, unchanged. The first
admission writes ``position``, ``admitted_by`` and the delivery stamp
even when the adoption's write made the closure record (ORCH-132), and a
second admission changes none of the four. A spy at
``adoption.decide`` sees the claim's own state passed — ``here`` with
team use on, ``none`` with it off — and the rows of ``here`` are the very
tuple of ``none``'s. Every remote is a bare repository under the test's
own directory and every pull request goes through the suite's gh double:
no test reaches a network host.
"""

from __future__ import annotations

import os
import subprocess

import pytest

from tests.unit._team_claims import pair, take, wave_story
from tests.unit._team_repo import set_keys
from tests.unit.delivery_fixtures import CYCLE as UPK_CYCLE
from tests.unit.delivery_fixtures import STORY as UPK_STORY
from tests.unit.delivery_pr_fixtures import (
    DOUBLE_DIR,
    deliverable_pr,
    remote_choice,
)
from tests.unit.story_progress import CYCLE
from tests.unit.survey_build_project import make, plan_waves
from vsdd.state import adoption, claims
from vsdd.state.cycles import closure_read, closure_update
from vsdd.state.gitrun import git
from vsdd.state.surveys import units as units_module
from vsdd.state.surveys.units import _open_unit
from vsdd.state.worktrees import branch_name, create_story

PROJECT_STORY = "S-9.01"


# --------------------------------------------------------------- the seams ---


def _config(root):
    from vsdd.config import load

    return load(root / ".factory" / "factory.toml")


def _branch_of(root) -> str:
    return branch_name(_config(root), PROJECT_STORY)


def _closure(root, cycle, story):
    return closure_read(root, cycle, "story", story) or {}


def _run(root, run_id):
    """A real run record under the wanted id, since admission requires
    one and the story belongs to the run the claim names."""
    from tests.unit._team_claims import _commit_state
    from vsdd.state.locks import _write_entries, lock_entries
    from vsdd.state.runs import run_open, run_path
    from vsdd.state.store import now as now_stamp, write_record

    _commit_state(root, "story file")
    record = run_open(root, workflow="story", cycle=CYCLE, session="s1",
                      subject="W-01", stories=[PROJECT_STORY])
    record["id"] = run_id
    write_record(run_path(root, run_id), record, cap=2000, schema="run-record")
    # the admission requires its run to hold the lock
    entries = [entry for entry in lock_entries(root)
               if entry.get("run") != run_id]
    entries.append({"scope": "repo:develop", "run": run_id,
                    "workflow": "story", "subject": "W-01",
                    "session": "s1", "taken": now_stamp(),
                    "seen": now_stamp()})
    _write_entries(root, entries)
    return record


def _mounted(clone):
    """Mount clone B by the real vsdd init, then make sure the join's
    record is there (T-SOLO's join writes it at the mount)."""
    from vsdd.cli import dispatch
    import io

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(clone), "init"], stdout=out, stderr=err,
                         stdin_tty=True, environ={"HOME": str(clone)})
    assert code == 0, err.getvalue()
    from vsdd.state.clone import clone_new, clone_read
    from vsdd.state.store import StoreRefused

    if clone_read(clone) is None:
        try:
            clone_new(clone, how="joined", label="clone-b",
                      remote_head="0" * 64)
        except StoreRefused as exc:
            if exc.code != "clone_exists":
                raise


def _spy_decide(monkeypatch) -> list:
    """Record the claim every ``adoption.decide`` call is given."""
    seen = []
    real = adoption.decide

    def spying(claim, facts):
        seen.append(str(claim))
        return real(claim, facts)

    monkeypatch.setattr(adoption, "decide", spying)
    return seen


def _take(root, run_id):
    """The claim taken through the suite helper (ORCH-159): the helper
    sets ``claims._budget_until`` back to ``0.0`` before each take, so a
    process that has spent its one take budget cannot answer ``busy``
    here, and the whole answer is printed when ``ok`` is not true."""
    taken = take(root, [(f"story.{PROJECT_STORY}", CYCLE)],
                 run=run_id, workflow="story", subject=PROJECT_STORY)
    assert taken["ok"] is True, taken
    return taken


def _seed_double(tmp_path, monkeypatch, bare) -> os.PathLike:
    """The gh double first on PATH, its state seeded for the bare."""
    from tests.doubles.gh import control

    state_dir = tmp_path / "gh-double"
    control.seed(state_dir, bare)
    monkeypatch.setenv("PATH",
                       f"{DOUBLE_DIR}{os.pathsep}{os.environ.get('PATH', '')}")
    monkeypatch.setenv("GH_DOUBLE_STATE", str(state_dir))
    return state_dir


def _make_pull(state_dir, root, body: str) -> int:
    body_file = root / ".factory" / "local" / "tmp" / "ad-body.txt"
    body_file.parent.mkdir(parents=True, exist_ok=True)
    body_file.write_text(body, encoding="utf-8")
    done = subprocess.run(
        [str(DOUBLE_DIR / "gh"), "pr", "create", "--head", _branch_of(root),
         "--base", "develop", "--title", "the story", "--body-file",
         str(body_file)],
        capture_output=True, text=True,
        env={**os.environ, "GH_DOUBLE_STATE": str(state_dir)},
    )
    assert done.returncode == 0, done.stderr
    return int(done.stdout.strip().split("/")[-1])


def _advance_remote(ns, message: str = "a colleague's commit") -> str:
    """This clone's branch pushed, then a second clone moving the remote
    branch ahead of it."""
    branch = _branch_of(ns.origin)
    subprocess.run(["git", "push", "-q", "shared", branch],
                   cwd=ns.origin, check=True)
    work = ns.origin.parent / "colleague"
    subprocess.run(["git", "clone", "-q", str(ns.bare), str(work)],
                   check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "Colleague"],
                   cwd=work, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "colleague@example.test"],
                   cwd=work, check=True, capture_output=True)
    subprocess.run(["git", "checkout", "-q", branch], cwd=work, check=True)
    (work / "COLLEAGUE.md").write_text(message + "\n", encoding="utf-8")
    subprocess.run(["git", "add", "COLLEAGUE.md"], cwd=work, check=True)
    subprocess.run(["git", "commit", "-q", "-m", message], cwd=work,
                   check=True)
    subprocess.run(
        ["git", "push", "-q", "origin", f"refs/heads/{branch}"],
        cwd=work, check=True,
    )
    return git(work, "rev-parse", "HEAD").strip()


def _colleague_commit(ns) -> str:
    """A second clone moving the pushed branch ahead, as a person's
    colleague would."""
    work = ns.root.parent / "colleague"
    subprocess.run(["git", "clone", "-q", str(ns.bare), str(work)],
                   check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "Colleague"],
                   cwd=work, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "colleague@example.test"],
                   cwd=work, check=True, capture_output=True)
    subprocess.run(["git", "checkout", "-q", _branch_of(ns.root)], cwd=work,
                   check=True)
    (work / "COLLEAGUE.md").write_text("a colleague's commit\n",
                                       encoding="utf-8")
    subprocess.run(["git", "add", "COLLEAGUE.md"], cwd=work, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "a colleague's commit"],
                   cwd=work, check=True)
    subprocess.run(["git", "push", "-q", "origin",
                    f"refs/heads/{_branch_of(ns.root)}"], cwd=work,
                   check=True)
    return git(work, "rev-parse", "HEAD").strip()


# ------------------------------------------- D33-26: the sv:adopt branches ---


def test_here_story_the_one_rule_answers_none_and_moves_nothing(tmp_path, monkeypatch):
    """Team on, the claim ``here``: the one rule answers ``none`` — no
    adoption act runs, the branch stays this clone's, and the story joins
    the run; what arrived on its branch is brought in by T-BRANCH's survey
    row (D33-26 part 3, package M4). Even a pull request that carries the
    trailer and the base is not consulted."""
    ns = pair(tmp_path)
    wave_story(ns.origin, PROJECT_STORY, wave="W-01", cycle=CYCLE)
    set_keys(ns.origin, "team", enabled=True)
    base = git(ns.origin, "rev-parse", "develop").strip()
    create_story(ns.origin, PROJECT_STORY, _branch_of(ns.origin), base)
    from vsdd.state.admission import record_base

    record_base(ns.origin, CYCLE, PROJECT_STORY, "develop", base)
    _advance_remote(ns)
    state_dir = _seed_double(tmp_path, monkeypatch, ns.bare)
    _make_pull(state_dir, ns.origin,
               f"the change\n\nFactory-Story: {PROJECT_STORY}\n")
    _take(ns.origin, "r-A")
    _run(ns.origin, "r-A")
    local_sha = git(ns.origin, "rev-parse",
                    f"refs/heads/{_branch_of(ns.origin)}").strip()
    seen = _spy_decide(monkeypatch)
    answer = units_module.admit_units(ns.origin, CYCLE, [PROJECT_STORY],
                                      "r-A", wait=0)
    # the claim's own state is what the adoption was given (D33-26)
    assert seen == ["here"]
    # the one rule answered none: no adoption act moved the branch
    assert git(ns.origin, "rev-parse",
               f"refs/heads/{_branch_of(ns.origin)}").strip() == local_sha
    closure = _closure(ns.origin, CYCLE, PROJECT_STORY)
    assert closure.get("adoption") == {}
    assert PROJECT_STORY in [unit["id"] for unit in answer["units"]]


def test_here_story_the_one_rule_writes_no_conflict_key(tmp_path, monkeypatch):
    """Team on, the claim ``here``, the branch another clone pushed with
    no pull request of the tool: the one rule answers ``none`` — no
    conflict key is written, the branch stays as it stands, and the story
    joins the run; bringing what arrived in is the survey row's act
    (D33-26 part 3, package M4)."""
    ns = pair(tmp_path)
    wave_story(ns.origin, PROJECT_STORY, wave="W-01", cycle=CYCLE)
    set_keys(ns.origin, "team", enabled=True)
    base = git(ns.origin, "rev-parse", "develop").strip()
    create_story(ns.origin, PROJECT_STORY, _branch_of(ns.origin), base)
    _advance_remote(ns)
    _seed_double(tmp_path, monkeypatch, ns.bare)  # no pull request created
    _take(ns.origin, "r-A")
    _run(ns.origin, "r-A")
    seen = _spy_decide(monkeypatch)
    answer = units_module.admit_units(ns.origin, CYCLE, [PROJECT_STORY],
                                      "r-A", wait=0)
    assert seen == ["here"]
    # none, not conflict: no conflict note and no conflict key — the story
    # is admitted for the run (its re-measure may answer pending)
    assert not any("is not this clone's" in note for note in answer["notes"])
    assert PROJECT_STORY in [unit["id"] for unit in answer["units"]] \
        or PROJECT_STORY in answer["pending"], answer
    closure = _closure(ns.origin, CYCLE, PROJECT_STORY)
    assert closure.get("adoption") == {}


def test_elsewhere_story_writes_no_key_and_calls_no_adoption(tmp_path,
                                                             monkeypatch):
    """A story another clone holds reaches no adoption call: no unit, no
    admission, and no closure key written."""
    ns = pair(tmp_path)
    _mounted(ns.clone)
    for root in (ns.origin, ns.clone):
        wave_story(root, PROJECT_STORY, wave="W-01", cycle=CYCLE)
        set_keys(root, "team", enabled=True)
        from tests.unit._team_claims import _commit_state

        _commit_state(root, "story file")
    _take(ns.origin, "r-A")
    from vsdd.state.sync import sync as run_sync

    run_sync(ns.clone, "sync")
    _run(ns.clone, "r-B")
    seen = _spy_decide(monkeypatch)
    answer = units_module.admit_units(ns.clone, CYCLE, [PROJECT_STORY],
                                      "r-B", wait=0)
    assert seen == []
    assert answer["units"] == []
    assert _closure(ns.clone, CYCLE, PROJECT_STORY) == {}
    claim = claims.read(ns.clone, CYCLE, f"story.{PROJECT_STORY}")
    assert claim["holder"]["clone"] != claims.clone_id(ns.clone)


def test_free_story_is_listed_and_neither_admitted_nor_adopted(tmp_path):
    """Team on, no claim taken: the story is listed and nothing is
    written for it — no admission, no adoption key."""
    root = make(tmp_path, story=PROJECT_STORY)
    plan_waves(root, {"W-01": [PROJECT_STORY]})
    set_keys(root, "team", enabled=True)
    answer = units_module.admit_units(root, CYCLE, [PROJECT_STORY], "r-1",
                                      wait=0)
    assert [unit["id"] for unit in answer["units"]] == [PROJECT_STORY]
    closure = _closure(root, CYCLE, PROJECT_STORY)
    assert not closure.get("admitted_by"), "the free story's admission waited"
    assert "adoption" not in closure


def test_with_team_off_the_answers_are_the_none_answers(tmp_path, monkeypatch):
    """Team use off: the claim is ``none`` and the answers are
    survey-upkeep's own — the conflict writes the key with M7's text and
    keeps the story out of the run."""
    from vsdd.state.runs import run_end

    ns = deliverable_pr(tmp_path, monkeypatch)
    remote_choice(monkeypatch)
    create_story(ns.root, UPK_STORY, _branch_of(ns.root), ns.base)
    subprocess.run(["git", "push", "-q", "up", _branch_of(ns.root)],
                   cwd=ns.root, check=True)
    _colleague_commit(ns)
    run_end(ns.root, ns.run)  # row 5: the survey's own run is over
    seen = _spy_decide(monkeypatch)
    answer = units_module.admit_units(ns.root, UPK_CYCLE, [UPK_STORY],
                                      ns.run, wait=0)
    assert seen == ["none"]
    assert answer["units"] == []
    assert any("is not this clone's" in note for note in answer["notes"])
    closure = closure_read(ns.root, UPK_CYCLE, "story", UPK_STORY) or {}
    assert closure.get("adoption", {}).get("kind") == "conflict"


def test_the_rows_are_tied_and_elsewhere_answers_none():
    """The table of D33-26 as part 3 settled it (package M4): ``here`` is
    one rule, always ``none`` — what arrived is brought in by the survey
    row, so the table decides nothing for a story this clone holds — and
    ``elsewhere``'s one row always answers ``none``. A key that is none of
    the three refuses."""
    held = adoption.RULES["here"]
    assert len(held) == 1 and held[0].action == "none"
    facts = adoption.Facts(story=PROJECT_STORY, branch="story/S-9.01",
                           remote="up", remote_state="head",
                           remote_head="a" * 40)
    verdict = adoption.decide("here", facts)
    assert verdict.action == "none"
    verdict = adoption.decide("elsewhere", facts)
    assert verdict.action == "none"
    with pytest.raises(adoption.AdoptionError) as refused:
        adoption.decide("unbuilt", facts)
    assert refused.value.code == "claim_not_built"


# ------------------------- ORCH-132: the first admission writes its keys ---


def test_first_admission_writes_the_keys_over_the_adoptions_write(
        tmp_path, monkeypatch):
    """On a project with a remote, a story with no closure: the adoption's
    write makes the record, and the first admission still writes
    ``admitted_by``, ``position`` and the delivery stamp; the key
    ``adoption`` stands empty beside them and the unit is open."""
    ns = pair(tmp_path)
    wave_story(ns.origin, PROJECT_STORY, wave="W-01", cycle=CYCLE)
    set_keys(ns.origin, "team", enabled=True)
    _take(ns.origin, "r-A")
    _run(ns.origin, "r-A")
    seen = _spy_decide(monkeypatch)
    answer = units_module.admit_units(ns.origin, CYCLE, [PROJECT_STORY],
                                      "r-A", wait=0)
    assert seen == ["here"]
    closure = _closure(ns.origin, CYCLE, PROJECT_STORY)
    assert closure.get("admitted_by")
    assert closure.get("position") == "ready"
    delivery = closure.get("delivery") or {}
    assert delivery.get("run") == "r-A"
    assert delivery.get("at")
    assert delivery.get("base")
    assert closure.get("adoption") == {}
    assert _open_unit(closure)
    assert ([unit["id"] for unit in answer["units"]] == [PROJECT_STORY]
            or answer["pending"] == [PROJECT_STORY])


def test_adoption_conflict_record_then_admitted(tmp_path, monkeypatch):
    """A record that holds only an adoption conflict: the verdict no
    longer conflicts, the key is emptied and the same four keys are
    written — the conflict record without delivery state is no dead end."""
    ns = pair(tmp_path)
    wave_story(ns.origin, PROJECT_STORY, wave="W-01", cycle=CYCLE)
    set_keys(ns.origin, "team", enabled=True)
    closure_update(ns.origin, CYCLE, "story", PROJECT_STORY,
                   lambda record: record.update(
                       {"adoption": {"kind": "conflict", "detail": "old",
                                     "at": "x"}}))
    _take(ns.origin, "r-A")
    _run(ns.origin, "r-A")
    answer = units_module.admit_units(ns.origin, CYCLE, [PROJECT_STORY],
                                      "r-A", wait=0)
    closure = _closure(ns.origin, CYCLE, PROJECT_STORY)
    assert closure.get("adoption") == {}
    assert closure.get("admitted_by")
    assert closure.get("position") == "ready"
    delivery = closure.get("delivery") or {}
    assert delivery.get("run") == "r-A"
    assert delivery.get("at")
    assert delivery.get("base")
    assert _open_unit(closure)
    assert ([unit["id"] for unit in answer["units"]] == [PROJECT_STORY]
            or answer["pending"] == [PROJECT_STORY])


def test_second_admission_changes_none_of_the_four(tmp_path, monkeypatch):
    """Admitted twice — the second survey under a new run: the four keys
    of the first admission stand, the story joins only the new run."""
    ns = pair(tmp_path)
    wave_story(ns.origin, PROJECT_STORY, wave="W-01", cycle=CYCLE)
    set_keys(ns.origin, "team", enabled=True)
    _take(ns.origin, "r-A")
    _run(ns.origin, "r-A")
    units_module.admit_units(ns.origin, CYCLE, [PROJECT_STORY], "r-A",
                             wait=0)
    closure = _closure(ns.origin, CYCLE, PROJECT_STORY)
    four = (closure.get("admitted_by"), closure.get("position"),
            (closure.get("delivery") or {}).get("run"),
            (closure.get("delivery") or {}).get("at"))
    _run(ns.origin, "r-B")
    units_module.admit_units(ns.origin, CYCLE, [PROJECT_STORY], "r-B",
                             wait=0)
    closure = _closure(ns.origin, CYCLE, PROJECT_STORY)
    four_again = (closure.get("admitted_by"), closure.get("position"),
                  (closure.get("delivery") or {}).get("run"),
                  (closure.get("delivery") or {}).get("at"))
    assert four_again == four
    assert four[2] == "r-A"


def test_local_mode_writes_no_adoption_key(tmp_path):
    """Local delivery: the adoption call answers before it writes — no
    ``adoption`` key stands on the closure, and the admission's own keys
    are those the base always wrote. Team use rides on ``pr``, so the
    claim is ``none`` here and no claim is taken."""
    root = make(tmp_path, story=PROJECT_STORY)
    plan_waves(root, {"W-01": [PROJECT_STORY]})
    set_keys(root, "delivery", mode="local")
    _run(root, "r-1")
    answer = units_module.admit_units(root, CYCLE, [PROJECT_STORY], "r-1",
                                      wait=0)
    closure = _closure(root, CYCLE, PROJECT_STORY)
    assert closure.get("admitted_by")
    assert closure.get("position") == "ready"
    delivery = closure.get("delivery") or {}
    assert delivery.get("run") == "r-1"
    assert delivery.get("at")
    assert "adoption" not in closure
    assert ([unit["id"] for unit in answer["units"]] == [PROJECT_STORY]
            or answer["pending"] == [PROJECT_STORY])
