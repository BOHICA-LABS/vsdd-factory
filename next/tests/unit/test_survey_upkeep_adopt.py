"""The adoption and the conflict unit (plan widen/wave-3/survey-upkeep.md
3.4, 5.1, 5.3; D33-26; RS P4; the 1.4 row 11, the ad tests of section 7)."""

from __future__ import annotations

import subprocess

import pytest

from . import delivery_pr_fixtures as fp
from .delivery_fixtures import CYCLE, STORY

from vsdd.state import adoption
from vsdd.state.cycles import closure_read, closure_update
from vsdd.state.gitrun import git
from vsdd.state.worktrees import create_story, branch_name


def _branch_of(root) -> str:
    from vsdd.config import load

    return branch_name(load(root / ".factory" / "factory.toml"), STORY)


def _world(tmp_path, monkeypatch, *, worktree: bool = True,
           live_run: bool = False):
    ns = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    from vsdd.state.runs import run_end

    if live_run:
        # the survey's own run stays live and lock-holding; its record
        # names no story, so row 5 stays out of the facts
        _run_names_no_story(ns)
    else:
        run_end(ns.root, ns.run)  # row 5: the survey's own run is over
    if worktree:
        create_story(ns.root, STORY, _branch_of(ns.root), ns.base)
    return ns


def _run_names_no_story(ns) -> None:
    """The fixture's live, lock-holding run rewritten so its record names
    no story: row 5 stays out of the adoption's facts (WR-survey-upkeep-10)."""
    from vsdd.state.runs import run_path, run_read
    from vsdd.state.store import write_record

    record = run_read(ns.root, ns.run)
    record["stories"] = []
    record["subject"] = ""
    write_record(run_path(ns.root, ns.run), record, cap=2_000,
                 schema="run-record")


def _unit_ids(answer: dict) -> set:
    """The stories in the answer's ``units`` — built story units, by id."""
    return {str(unit.get("id", "")) for unit in answer["units"]
            if isinstance(unit, dict)}


def _second_remote(ns, name: str = "other") -> None:
    """A second remote of the clone: a bare repository beside ``up``."""
    other = ns.root.parent / "other.git"
    subprocess.run(["git", "init", "--bare", "-q", str(other)], check=True)
    subprocess.run(["git", "remote", "add", name, str(other)],
                   cwd=ns.root, check=True, capture_output=True)


def _config(root):
    from vsdd.config import load

    return load(root / ".factory" / "factory.toml")


def _advance_remote(ns, message: str = "a colleague's commit") -> str:
    """A second clone moves the remote branch ahead of this clone's head."""
    subprocess.run(["git", "push", "-q", "up", _branch_of(ns.root)],
                   cwd=ns.root, check=True)
    work = ns.root.parent / "colleague"
    subprocess.run(["git", "clone", "-q", str(ns.bare), str(work)], check=True)
    subprocess.run(["git", "checkout", "-q", _branch_of(ns.root)], cwd=work, check=True)
    (work / "COLLEAGUE.md").write_text(message + "\n", encoding="utf-8")
    subprocess.run(["git", "add", "COLLEAGUE.md"], cwd=work, check=True)
    subprocess.run(["git", "commit", "-q", "-m", message], cwd=work, check=True)
    subprocess.run(
        ["git", "push", "-q", "origin", f"refs/heads/{_branch_of(ns.root)}"],
        cwd=work, check=True,
    )
    return git(work, "rev-parse", "HEAD").strip()


def _make_pull(ns, body: str) -> int:
    body_file = ns.root / ".factory" / "local" / "tmp" / "ad-body.txt"
    body_file.parent.mkdir(parents=True, exist_ok=True)
    body_file.write_text(body, encoding="utf-8")
    import os

    done = subprocess.run(
        [str(fp.DOUBLE_DIR / "gh"), "pr", "create", "--head", _branch_of(ns.root),
         "--base", "develop", "--title", "the story", "--body-file", str(body_file)],
        capture_output=True, text=True,
        env={**os.environ, "GH_DOUBLE_STATE": str(ns.state_dir)},
    )
    assert done.returncode == 0, done.stderr
    return int(done.stdout.strip().split("/")[-1])


def test_table_rows_answer_in_order():
    """3.4's table by hand: one ``Facts`` a row, the first match answers."""
    facts = adoption.Facts(story=STORY, branch="story/" + STORY, remote="up",
                           remote_state="none")
    assert adoption.decide("none", facts).action == "none"
    facts = adoption.Facts(story=STORY, branch="story/" + STORY, remote="up",
                           remote_state="head", remote_head="a" * 40,
                           delivered=True, remote_behind=True)
    assert adoption.decide("none", facts).action == "none"  # delivered first
    facts = adoption.Facts(story=STORY, branch="story/" + STORY, remote="up",
                           remote_state="head", remote_head="a" * 40,
                           local_head="b" * 40, remote_behind=True)
    verdict = adoption.decide("none", facts)
    assert verdict.action == "none" and "ancestor" in verdict.reason
    # row 4 with the trailer and the base under the remote head
    facts = adoption.Facts(story=STORY, branch="story/" + STORY, remote="up",
                           remote_state="head", remote_head="a" * 40,
                           base="0" * 40, pull_body=f"work\n\nFactory-Story: {STORY}\n",
                           pull_number=3, base_under_remote=True)
    assert adoption.decide("none", facts).action == "adopt"
    # ... and none of it when the recorded base is not under the remote head
    facts = adoption.Facts(story=STORY, branch="story/" + STORY, remote="up",
                           remote_state="head", remote_head="a" * 40,
                           base="0" * 40, pull_body=f"Factory-Story: {STORY}\n",
                           pull_number=3, base_under_remote=False)
    assert adoption.decide("none", facts).action == "conflict"
    # row 5: a live run record names the story
    facts = adoption.Facts(story=STORY, branch="story/" + STORY, remote="up",
                           remote_state="head", remote_head="a" * 40,
                           run_named=True)
    assert adoption.decide("none", facts).action == "none"
    # row 6: else, unreadable included
    facts = adoption.Facts(story=STORY, branch="story/" + STORY, remote="up",
                           remote_state="unreadable")
    verdict = adoption.decide("none", facts)
    assert verdict.action == "conflict" and "ls-remote --heads" in verdict.reason


def test_claims_not_built():
    """D33-26 part 2: the one claim is ``none``; another key refuses."""
    facts = adoption.Facts(story=STORY, branch="story/" + STORY)
    with pytest.raises(adoption.AdoptionError) as refused:
        adoption.decide("here", facts)
    assert refused.value.code == "claim_not_built"


def test_trailer_is_the_one_home():
    """5.4 (1): the grant test is delivery-pr's own, by name."""
    from vsdd.delivery.pr import trailer_ok

    assert trailer_ok(f"prefix\nFactory-Story: {STORY}\n", STORY)
    assert not trailer_ok("Factory-Story: other\n", STORY)


def test_look_and_adopt_through_the_second_clone(tmp_path, monkeypatch):
    """Row 11, adopted: the remote branch carries the tool's open pull
    request and the recorded base is under its head; ``apply`` merges the
    story worktree forward, never forced."""
    ns = _world(tmp_path, monkeypatch)
    remote_sha = _advance_remote(ns)
    _make_pull(ns, f"the change\n\nFactory-Story: {STORY}\n")
    facts = adoption.look(ns.root, _config(ns.root), CYCLE, STORY)
    assert facts.remote_state == "head" and facts.remote_head == remote_sha
    assert facts.pull_number >= 1 and facts.base_under_remote
    verdict = adoption.decide("none", facts)
    assert verdict.action == "adopt"
    adoption.apply(ns.root, facts)
    assert git(ns.root, "rev-parse", f"refs/heads/{_branch_of(ns.root)}").strip() \
        == remote_sha


def test_conflict_names_m7_and_writes_the_key(tmp_path, monkeypatch):
    """Row 11, blocked ``conflict``: the remote branch has no pull request of
    the tool; ``admit_units`` writes the closure key ``adoption`` with M7's
    text and admits nothing."""
    ns = _world(tmp_path, monkeypatch)
    remote_sha = _advance_remote(ns)
    _run_names_no_story(ns)  # row 5: no live run record names the story
    from vsdd.state.surveys.units import admit_units

    run_id = ns.run
    answer = admit_units(ns.root, CYCLE, [STORY], run_id, wait=0)
    assert not answer["units"]
    assert any("is not this clone's" in note for note in answer["notes"])
    closure = closure_read(ns.root, CYCLE, "story", STORY)
    adoption_key = closure.get("adoption")
    assert adoption_key["kind"] == "conflict"
    assert str(ns.bare) in adoption_key["detail"] or "up/" in adoption_key["detail"]
    assert f"{remote_sha[:12]}" in adoption_key["detail"]
    assert "delivery" not in closure or "state" not in (closure.get("delivery") or {})


def test_other_answer_empties_the_key(tmp_path, monkeypatch):
    """Any answer that is no conflict empties the ``adoption`` key."""
    ns = _world(tmp_path, monkeypatch)
    closure_update(ns.root, CYCLE, "story", STORY,
                   lambda record: record.update(
                       {"adoption": {"kind": "conflict", "detail": "old", "at": "x"}}))
    _advance_remote(ns)
    _make_pull(ns, f"the change\n\nFactory-Story: {STORY}\n")
    _run_names_no_story(ns)
    facts = adoption.look(ns.root, _config(ns.root), CYCLE, STORY)
    assert adoption.decide("none", facts).action == "adopt"
    from vsdd.state.surveys.units import admit_units

    run_id = ns.run or "r-adhoc"
    admit_units(ns.root, CYCLE, [STORY], run_id, wait=0)
    assert closure_read(ns.root, CYCLE, "story", STORY).get("adoption") == {}


def test_unreadable_remote(tmp_path, monkeypatch):
    """5.1: a remote that answers nothing readable is the fact
    ``unreadable``, and the verdict is row 6."""
    ns = _world(tmp_path, monkeypatch)
    from vsdd.state import remotes

    monkeypatch.setattr(
        remotes, "branch_remote",
        lambda root, branch: remotes.Choice(branch, "none", "",
                                            "no remote is chosen"))
    facts = adoption.look(ns.root, _config(ns.root), CYCLE, STORY)
    assert facts.remote_state == "unreadable"
    assert adoption.decide("none", facts).action == "conflict"


def test_apply_proofs_leave_nothing_touched(tmp_path, monkeypatch):
    """5.3: a dirty worktree refuses the adoption and nothing is touched."""
    ns = _world(tmp_path, monkeypatch)
    _advance_remote(ns)
    _make_pull(ns, f"the change\n\nFactory-Story: {STORY}\n")
    tree = ns.root / ".worktrees" / STORY
    (tree / "DIRTY.md").write_text("uncommitted\n", encoding="utf-8")
    before = git(ns.root, "rev-parse", f"refs/heads/{_branch_of(ns.root)}").strip()
    facts = adoption.look(ns.root, _config(ns.root), CYCLE, STORY)
    with pytest.raises(adoption.AdoptionError) as dirty:
        adoption.apply(ns.root, facts)
    assert dirty.value.code == "dirty"
    assert git(ns.root, "rev-parse", f"refs/heads/{_branch_of(ns.root)}").strip() \
        == before


def test_remedy_names_the_ls_remote(tmp_path, monkeypatch):
    """M7's remedy is a command a person can run; the text carries it."""
    ns = _world(tmp_path, monkeypatch)
    _advance_remote(ns)
    facts = adoption.look(ns.root, _config(ns.root), CYCLE, STORY)
    verdict = adoption.decide("none", facts)
    remote, branch = facts.remote, facts.branch
    assert verdict.reason.endswith(f"git ls-remote --heads {remote} refs/heads/{branch}")


def test_ls_remote_failure_names_what_failed(tmp_path, monkeypatch):
    """5.1: a failing ``ls-remote`` is the fact ``unreadable``, and the
    conflict names what could not be read — no empty field, M7's shape only
    for a remote that answered (WR-survey-upkeep-11)."""
    ns = _world(tmp_path, monkeypatch)
    _advance_remote(ns)
    from vsdd.state import gitrun

    real = gitrun.git

    def broken(cwd, *args, **kw):
        if args and args[0] == "ls-remote":
            raise gitrun.GitError("ls-remote failed", 128, "fatal: gone")
        return real(cwd, *args, **kw)

    monkeypatch.setattr(gitrun, "git", broken)
    facts = adoption.look(ns.root, _config(ns.root), CYCLE, STORY)
    assert facts.remote_state == "unreadable" and facts.notes
    verdict = adoption.decide("none", facts)
    assert verdict.action == "conflict"
    assert "could not be read" in verdict.reason
    assert STORY in verdict.reason
    assert " at  " not in verdict.reason  # no empty field of M7's shape


def test_conflict_packet_row_carries_the_adoption(tmp_path, monkeypatch):
    """RS P4: the blocked packet of the story carries ``Adoption: <detail>``
    from the closure key; a packet of another kind gains nothing
    (WR-survey-upkeep-11: the conflict packet row's guard)."""
    ns = _world(tmp_path, monkeypatch)
    detail = f"story {STORY}: up/{_branch_of(ns.root)} at abcdef123456 is not this clone's"
    closure_update(ns.root, CYCLE, "story", STORY, lambda record: record.update(
        {"adoption": {"kind": "conflict", "detail": detail, "at": "now"}}))
    from vsdd.state.surveys.row_conflict import conflict

    lines = conflict(ns.root, CYCLE, {"id": f"blocked.{STORY}"})
    assert lines and lines[0].startswith("Adoption: "), lines
    assert STORY in lines[0]
    assert conflict(ns.root, CYCLE, {"id": "summary"}) == []
    # no adoption key, no line
    closure_update(ns.root, CYCLE, "story", STORY,
                   lambda record: record.update({"adoption": {}}))
    assert conflict(ns.root, CYCLE, {"id": f"blocked.{STORY}"}) == []


def test_apply_makes_a_branch_this_clone_lacks(tmp_path, monkeypatch):
    """WR-survey-upkeep-4: an adopt verdict over a branch this clone has
    neither as branch nor worktree makes the branch at the remote head —
    the story is no longer refused with 'nothing to adopt into'."""
    ns = _world(tmp_path, monkeypatch, worktree=False)
    remote_sha = _advance_remote(ns)
    _make_pull(ns, f"the change\n\nFactory-Story: {STORY}\n")
    branch = _branch_of(ns.root)
    tree = ns.root / ".worktrees" / STORY
    if (tree / ".git").exists():
        subprocess.run(["git", "worktree", "remove", "--force", str(tree)],
                       cwd=ns.root, check=True, capture_output=True)
    subprocess.run(["git", "branch", "-D", branch], cwd=ns.root, check=True,
                   capture_output=True)
    facts = adoption.look(ns.root, _config(ns.root), CYCLE, STORY)
    assert adoption.decide("none", facts).action == "adopt"
    adoption.apply(ns.root, facts)
    assert git(ns.root, "rev-parse", f"refs/heads/{branch}").strip() == remote_sha


def test_apply_maps_a_failed_merge_and_fetch(tmp_path, monkeypatch):
    """WR-survey-upkeep-4: a fetch that fails and a merge that cannot
    fast-forward answer an AdoptionError with a remedy, never a raise out
    of the wave's survey."""
    ns = _world(tmp_path, monkeypatch)
    remote_sha = _advance_remote(ns)
    _make_pull(ns, f"the change\n\nFactory-Story: {STORY}\n")
    from vsdd.state import gitrun

    real = gitrun.git

    def broken_merge(cwd, *args, **kw):
        if args and args[0] == "merge":
            raise gitrun.GitError("merge failed", 1, "not possible")
        return real(cwd, *args, **kw)

    monkeypatch.setattr(gitrun, "git", broken_merge)
    facts = adoption.look(ns.root, _config(ns.root), CYCLE, STORY)
    with pytest.raises(adoption.AdoptionError) as refused:
        adoption.apply(ns.root, facts)
    assert refused.value.code == "merge_failed"

    def broken_fetch(cwd, *args, **kw):
        if args and args[0] == "fetch":
            raise gitrun.GitError("fetch failed", 128, "no route")
        return real(cwd, *args, **kw)

    monkeypatch.setattr(gitrun, "git", broken_fetch)
    facts = adoption.look(ns.root, _config(ns.root), CYCLE, STORY)
    with pytest.raises(adoption.AdoptionError) as refused:
        adoption.apply(ns.root, facts)
    assert refused.value.code == "fetch_failed"
    del remote_sha


def test_two_remotes_read_the_target_branchs_remote(tmp_path, monkeypatch):
    """WR-survey-upkeep-3: the remote ``look`` reads is the target branch's
    — with two remotes and a story branch that was never pushed, the story
    branch's own remote question would answer ``ambiguous``; the target's
    answers ``up``, the fact is row 1's, and the story is admitted under the
    live run."""
    ns = _world(tmp_path, monkeypatch, live_run=True)  # never pushed
    _second_remote(ns)
    from vsdd.state.surveys.units import admit_units

    facts = adoption.look(ns.root, _config(ns.root), CYCLE, STORY)
    assert facts.remote == "up", facts
    assert facts.remote_state == "none", facts
    verdict = adoption.decide("none", facts)
    assert verdict.action == "none", verdict
    answer = admit_units(ns.root, CYCLE, [STORY], ns.run, wait=0)
    assert _unit_ids(answer) & {STORY} or STORY in answer["pending"], answer
    assert not any("not adopted" in note or "could not be admitted" in note
                   for note in answer["notes"]), answer


def test_adopted_then_admitted_through_the_live_run(tmp_path, monkeypatch):
    """Row 11 through the entry point (WR-survey-upkeep-10): with the
    survey's own run live and lock-holding, a story the remote pushed with
    the tool's open pull request is adopted and then admitted — the branch
    at the remote head, the worktree there, the closure's admission kept."""
    ns = _world(tmp_path, monkeypatch, live_run=True)
    remote_sha = _advance_remote(ns)
    _make_pull(ns, f"the change\n\nFactory-Story: {STORY}\n")
    from vsdd.state.surveys.units import admit_units

    answer = admit_units(ns.root, CYCLE, [STORY], ns.run, wait=0)
    assert _unit_ids(answer) & {STORY} or STORY in answer["pending"], answer
    assert not any("not adopted" in note for note in answer["notes"]), answer
    from vsdd.state.runs import run_read

    assert STORY in ((run_read(ns.root, ns.run) or {}).get("stories") or [])
    closure = closure_read(ns.root, CYCLE, "story", STORY)
    assert closure.get("adoption", {}) == {}, closure
    assert git(ns.root, "rev-parse", f"refs/heads/{_branch_of(ns.root)}").strip() \
        == remote_sha
    assert (ns.root / ".worktrees" / STORY / ".git").exists()


def test_conflict_story_stays_out_with_a_live_run(tmp_path, monkeypatch):
    """Row 11's blocked side through the entry point (WR-survey-upkeep-10):
    the remote branch moved and carries no pull request of the tool — the
    story stays out of the run and the closure key ``adoption`` carries the
    conflict."""
    ns = _world(tmp_path, monkeypatch, live_run=True)
    _advance_remote(ns)
    from vsdd.state.surveys.units import admit_units

    answer = admit_units(ns.root, CYCLE, [STORY], ns.run, wait=0)
    assert not _unit_ids(answer) & {STORY} \
        and STORY not in answer["pending"], answer
    closure = closure_read(ns.root, CYCLE, "story", STORY)
    assert closure["adoption"]["kind"] == "conflict", closure
    # the run admits nothing: its record's stories stay as the rewrite left
    # them (the fixture's closure already carries admitted_by from its own
    # survey)
    from vsdd.state.runs import run_read

    assert STORY not in ((run_read(ns.root, ns.run) or {}).get("stories") or [])


def test_a_run_store_fault_rises_from_look(tmp_path, monkeypatch):
    """5.1 (WR-survey-upkeep-12): a run store that cannot be read is the
    survey's path H — ``look`` raises, it never answers as if row 5 were
    measured."""
    ns = _world(tmp_path, monkeypatch)
    from vsdd.state import runs as runs_store
    from vsdd.state.store import StoreCorrupt

    def broken(project, **kw):
        raise StoreCorrupt("corrupt", "the runs cannot be read")

    monkeypatch.setattr(runs_store, "runs_list", broken)
    with pytest.raises(StoreCorrupt):
        adoption.look(ns.root, _config(ns.root), CYCLE, STORY)
