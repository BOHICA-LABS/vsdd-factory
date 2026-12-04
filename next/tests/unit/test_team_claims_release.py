"""T-RELEASE by hand (plan widen/wave-4/team-claims.md section 7, the
``r`` row): the table of what a checkpoint of run R and what a full sync
removes, worked over real run records, closures and cycle records. The
claims are of this clone; another clone's claim is never removed."""

from __future__ import annotations

import json

import pytest

from tests.unit._team_repo import set_keys
from tests.unit.story_ready import make_project
from vsdd.state import claims
from vsdd.state.claims_sync import release_run, releasable
from vsdd.state.cycles import closure_update
from vsdd.state.locks import lock_entries
from vsdd.state.runs import run_end, run_open
from vsdd.state.surveys import Ctx
from vsdd.state.surveys.row_team_claims import checkpoint_release

HOLDER = {"name": "A", "email": "a@example.invalid", "clone": "e8e8d4137442d5ff",
          "label": "lab"}


def _claim(scope, cycle, run, *, workflow="wave", subject=""):
    return {"schema": 1, "scope": scope, "cycle": cycle, "workflow": workflow,
            "subject": subject, "holder": HOLDER, "run": run,
            "at": "2026-11-26T14:02:11Z", "plugin": "1.0.0"}


def _write_claim(root, scope, cycle, run, *, story=None):
    record = _claim(scope, cycle, run, subject=story or "")
    record["holder"] = dict(HOLDER, clone=claims.clone_id(root))
    path = claims.claim_path(root, cycle, scope)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    return path


@pytest.fixture()
def project(tmp_path):
    root = make_project(tmp_path)
    set_keys(root, "team", enabled=True)
    from vsdd.state.clone import clone_new
    from vsdd.state.store import StoreRefused

    try:
        clone_new(root, how="switched", label="lab", remote_head="0" * 64)
    except StoreRefused as exc:
        if exc.code != "clone_exists":
            raise
    return root


def _live_run(root, run_id="r-live", workflow="wave", story=None):
    run = run_open(root, workflow=workflow, cycle="c1", session="s1",
                   subject="W-01", stories=[story] if story else [])
    record = dict(run)
    record["id"] = run_id
    from vsdd.state.runs import run_path
    from vsdd.state.store import write_record

    write_record(run_path(root, run_id), record, cap=2000, schema="run-record")
    return run_id


def _lock(root, run_id="r-live", workflow="wave"):
    """A lock entry naming ``run_id``: the rows' D3 gate reads it."""
    from vsdd.state.locks import _write_entries
    from vsdd.state.store import now as now_stamp

    entries = [entry for entry in lock_entries(root) if entry.get("run") != run_id]
    entries.append({
        "scope": "repo:develop", "run": run_id, "workflow": workflow,
        "subject": "W-01", "session": "s1", "taken": now_stamp(),
        "seen": now_stamp(),
    })
    _write_entries(root, entries)


def _ctx(root, run_id="r-live"):
    from vsdd.state.surveys import FRAMES

    return Ctx(root=root, frame=FRAMES["wave"], cycle="c1", subject="W-01",
               run_id=run_id)


def test_cycle_claim_of_a_live_run_removed_at_the_checkpoint_kept_in_a_full_sync(project):
    run_id = _live_run(project)
    _lock(project)
    _write_claim(project, "cycle", "c1", run_id)
    assert releasable(_read(project, "cycle", "c1"), ending=run_id, root=project)
    checkpoint_release(_ctx(project, run_id))
    assert claims.read(project, "c1", "cycle") is None
    # a second claim, no checkpoint: a full sync keeps a live run's claim
    _write_claim(project, "cycle", "c1", run_id)
    assert not releasable(_read(project, "cycle", "c1"), full=True, root=project)


def test_cycle_claim_of_a_dead_run_removed_by_a_full_sync(project):
    run_id = _live_run(project)
    run_end(project, run_id)
    _write_claim(project, "cycle", "c1", run_id)
    assert releasable(_read(project, "cycle", "c1"), full=True, root=project)
    assert not releasable(_read(project, "cycle", "c1"), ending="r-other")


def test_begun_story_claim_kept_unbegun_removed(project):
    run_id = _live_run(project, workflow="story")
    _lock(project)
    # not begun: no commit beyond the base, no pushed head
    _write_claim(project, "story.S-9.01", "c1", run_id)
    claim = _read(project, "story.S-9.01", "c1")
    assert releasable(claim, ending=run_id, root=project) == "the story is not begun"
    checkpoint_release(_ctx(project, run_id))
    assert claims.read(project, "c1", "story.S-9.01") is None
    # begun: the closure records a pushed head other than the base
    _write_claim(project, "story.S-9.01", "c1", run_id)

    def mutate(record: dict) -> None:
        delivery = record.setdefault("delivery", {})
        delivery.setdefault("base", "0" * 40)
        delivery["pushed"] = "1" * 40

    closure_update(project, "c1", "story", "S-9.01", mutate)
    claim = _read(project, "story.S-9.01", "c1")
    assert not releasable(claim, ending=run_id, root=project)
    assert not releasable(claim, full=True, root=project)


def test_begun_by_a_commit_beyond_the_base(project):
    run_id = _live_run(project, workflow="story")
    _lock(project)
    _write_claim(project, "story.S-9.01", "c1", run_id)
    # the branch holds a commit beyond the base: begun, whoever's run.
    # The base is the mount's own head — a real commit; git refuses a
    # zero id as a branch point (git 2.43), and the plan's row means the
    # branch's first commit beyond whatever base the closure records.
    from vsdd.state.worktrees import create_story

    base = _mount_head(project)
    closure_update(project, "c1", "story", "S-9.01",
                   lambda record: record.setdefault("delivery", {}).update(
                       {"base": base}))
    create_story(project, "S-9.01", "story/S-9.01", base)
    tree = _story_tree(project, "S-9.01")
    assert tree is not None, "the story worktree was not created"
    # the story worktree's root is the state tree itself: one commit made
    # there is the commit beyond the base the closure records
    from vsdd.state.gitrun import git as run_git

    run_git(tree, "add", "-A")
    run_git(tree, "commit", "-q", "--allow-empty", "-m", "work")
    claim = _read(project, "story.S-9.01", "c1")
    assert releasable(claim, ending=run_id, root=project) == ""


def _story_tree(root, story: str):
    from vsdd.state.worktrees import story_path

    tree = story_path(root, story)
    return tree if (tree / ".git").exists() else None


def test_delivered_story_claim_removed_whatever_its_run(project):
    # D5: a story claim whose story is delivered or descoped, whatever
    # its run.
    _live_run(project)
    _write_claim(project, "story.S-9.01", "c1", "r-old")
    closure_update(project, "c1", "story", "S-9.01",
                   lambda record: record.setdefault("delivery", {}).update(
                       {"merged_sha": "2" * 40}))
    claim = _read(project, "story.S-9.01", "c1")
    assert "delivered" in releasable(claim, full=True, root=project)
    assert "delivered" in releasable(claim, ending="r-old", root=project)


def test_descoped_story_claim_removed(project):
    _live_run(project)
    _write_claim(project, "story.S-9.01", "c1", "r-old")
    closure_update(project, "c1", "story", "S-9.01",
                   lambda record: record.update({"descoped": "rejected.S-9.01@c1"}))
    claim = _read(project, "story.S-9.01", "c1")
    assert "descoped" in releasable(claim, full=True, root=project)


def test_a_persons_claim_with_an_empty_run_stays(project):
    _live_run(project)
    _write_claim(project, "story.S-9.01", "c1", "")
    claim = _read(project, "story.S-9.01", "c1")
    assert not releasable(claim, full=True, root=project)
    _write_claim(project, "cycle", "c1", "")
    claim = _read(project, "cycle", "c1")
    assert not releasable(claim, full=True, root=project)


def test_open_claim_kept_at_the_checkpoint_removed_by_a_full_sync(project):
    _live_run(project)
    _write_claim(project, "open", "_standing", "r-1")
    claim = _read(project, "open", "_standing")
    assert not releasable(claim, ending="r-1", root=project)
    # the fixture's clone record names a head nothing was pushed to: the
    # records are unpublished, and the claim stays — the removal travels
    # with the record's own commit (T-RELEASE's last row)
    from vsdd.state.clone import clone_update

    clone_update(project, lambda record: record["sync"].update({"remote_head": ""}))
    assert not releasable(_read(project, "open", "_standing"), full=True,
                          root=project)
    # the opening's record pushed: every cycle record of the scope's kinds
    # stands on the remote, and the full sync removes the claim. The
    # existing open cycle c-1 is the record.
    from tests.unit._team_claims import _commit_state

    _commit_state(project, "the opening")
    head = _mount_head(project)
    clone_update(project, lambda record: record["sync"].update({"remote_head": head}))
    assert "every cycle record of the scope's kinds stands on the remote" in \
        releasable(_read(project, "open", "_standing"), full=True, root=project)


def test_release_run_unlinks_only_this_runs_releasable_claims(project):
    run_id = _live_run(project, workflow="story")
    _lock(project)
    _write_claim(project, "story.S-9.01", "c1", run_id)
    _write_claim(project, "story.S-9.02", "c1", "r-keeper")
    released = release_run(project, run_id)
    assert "story.S-9.01@c1" in released
    assert claims.read(project, "c1", "story.S-9.01") is None
    assert claims.read(project, "c1", "story.S-9.02") is not None


def test_another_clones_claim_is_never_removed(project):
    _live_run(project)
    record = _claim("cycle", "c1", "r-theirs")
    record["holder"] = {"name": "B", "email": "b@example.invalid",
                        "clone": "ffffffffffffffff", "label": "theirs"}
    path = claims.claim_path(project, "c1", "cycle")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    assert not releasable(_read(project, "cycle", "c1"), ending="r-theirs",
                          root=project)
    assert not releasable(_read(project, "cycle", "c1"), full=True, root=project)
    release_run(project, "r-theirs")
    assert claims.read(project, "c1", "cycle") is not None


def test_checkpoint_release_returns_quietly_off_or_unlocked(project):
    # D3: the rows return at once with team use off or when no lock
    # entry names the run.
    set_keys(project, "team", enabled=False)
    _write_claim(project, "cycle", "c1", "r-live")
    checkpoint_release(_ctx(project, "r-live"))
    assert claims.read(project, "c1", "cycle") is not None


def _mount_head(root) -> str:
    from vsdd.state.gitrun import git

    return git(root / ".factory", "rev-parse", "HEAD").strip()


def _read(root, scope, cycle):
    from vsdd.state.claims import read

    return read(root, cycle, scope)


def test_checkpoint_bind_leaves_the_in_flight_mark_to_the_sync(project):
    # finding WR-team-claims-2, B5 (D6): `in_flight` settles only at the
    # sync row that found nothing owed — the checkpoint's bind row does
    # not touch it (break tc-bind-settles makes the bind row settle it).
    from tests.unit._team_claims import _commit_state
    from vsdd.state.claims_sync import flush_row, write_flush_row

    run_id = _live_run(project)
    _lock(project, run_id)
    write_flush_row(project, lambda record: record.update({"in_flight": ""}))
    from vsdd.state.surveys.row_team_claims import checkpoint_bind

    checkpoint_bind(_ctx(project, run_id))
    assert flush_row(project).get("in_flight") == "", flush_row(project)
    # the sync's own settlement is the one writer (D6): a second bind
    # still leaves it, and the mark is only the sync's to make
    checkpoint_bind(_ctx(project, run_id))
    assert flush_row(project).get("in_flight") == ""
    _ = _commit_state
