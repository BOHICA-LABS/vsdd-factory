"""The safe repairs of ``vsdd status --fix`` (plan widen/wave-2/status.md
5.2, 5.3). tf."""

from __future__ import annotations

import json
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _fresh_repo import repo  # noqa: E402
from vsdd.state import status_fix  # noqa: E402
from vsdd.state.store import parse_time  # noqa: E402


def _mounted(tmp_path, name="proj"):
    root = repo(tmp_path, name)
    from _repo import run_init

    run_init(root, "init")
    return root


def _stamp(offset_seconds: int) -> str:
    from vsdd.state.store import now

    return time.strftime(
        "%Y-%m-%dT%H:%M:%SZ", time.gmtime(parse_time(now()) + offset_seconds)
    )


def _lock_entry(root, run_id, *, taken_offset=0, seen_offset=0):
    entry = {
        "scope": "proj:develop",
        "run": run_id,
        "workflow": "wave",
        "subject": "W-01",
        "session": "sess_old",
        "taken": _stamp(taken_offset),
        "seen": _stamp(seen_offset),
    }
    return entry


def _write_lock(root, entries):
    path = root / ".factory" / "local" / "lock.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"locks": entries}), encoding="utf-8")


def _open_run(root, session="sess_old", *, workflow="wave", age_seconds=0):
    from vsdd.state import runs as runs_store

    record = runs_store.run_open(root, workflow=workflow, cycle="product-1", session=session)
    path = root / ".factory" / "local" / "runs" / record["id"] / "run.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["start"] = _stamp(-age_seconds)
    if age_seconds:
        data["ended"] = _stamp(-age_seconds)
    path.write_text(json.dumps(data), encoding="utf-8")
    return record["id"]


# --------------------------------------------------------------------- lock --

def test_lock_repair_releases_a_dead_holders_entry(tmp_path):
    root = _mounted(tmp_path)
    run_id = _open_run(root, age_seconds=3600)
    stale = _lock_entry(root, run_id, taken_offset=-3600, seen_offset=-3600)
    _write_lock(root, [stale])
    answer = status_fix.repair_lock(root, {"locks": [stale]})
    assert answer["state"] == "done" and answer["removed"] == 1
    # run again: nothing to release
    assert status_fix.repair_lock(root, {"locks": []})["state"] == "nothing"


def test_lock_repair_leaves_a_live_entry(tmp_path):
    root = _mounted(tmp_path)
    run_id = _open_run(root)
    live = _lock_entry(root, run_id)
    _write_lock(root, [live])
    answer = status_fix.repair_lock(root, {"locks": [live]})
    assert answer["state"] == "nothing"
    from vsdd.state.locks import lock_entries

    assert lock_entries(root) != []


# ---------------------------------------------------------------------- runs --

def test_runs_repair_by_hand(tmp_path):
    root = _mounted(tmp_path)
    old = _open_run(root, age_seconds=int(31 * 86400))       # ended 31 days ago
    edge = _open_run(root, age_seconds=int(30 * 86400) + 5)  # 30 days and 5 s
    fresh = _open_run(root)                                  # live
    by_hand = _open_run(root, age_seconds=int(31 * 86400))   # 29, 30, 31 days:
    # lock entry naming a run keeps it
    locked = _lock_entry(root, by_hand)
    obj = {"locks": [locked]}
    answer = status_fix.repair_runs(root, obj)
    assert answer["state"] == "done", answer
    removed = {(root / ".factory" / "local" / "runs").iterdir()}
    names = {p.name for p in (root / ".factory" / "local" / "runs").iterdir()}
    assert old not in names
    assert edge not in names
    assert fresh in names          # live: nothing removed
    assert by_hand in names        # named by a lock entry: kept
    # nothing left but the survivors
    assert names == {fresh, by_hand}
    del removed


def test_kill_between_rename_and_removal_is_finished(tmp_path):
    root = _mounted(tmp_path)
    old = _open_run(root, age_seconds=int(40 * 86400))
    directory = root / ".factory" / "local" / "runs" / old
    parking = root / ".factory" / "local" / "tmp" / f"run-{old}.123.rm"
    parking.parent.mkdir(parents=True, exist_ok=True)
    directory.rename(parking)  # the kill happened after the rename
    old_enough = time.time() - 2 * 86400  # older than the sweep's day
    import os

    os.utime(parking, (old_enough, old_enough))
    answer = status_fix.repair_tmp(root, {"locks": []})
    assert answer["state"] == "done"
    assert not parking.exists()
    assert status_fix.repair_runs(root, {"locks": []})["state"] == "nothing"
    del directory


# ------------------------------------------------------------------------ tmp --

def test_tmp_sweep_leaves_young_files_alone(tmp_path):
    root = _mounted(tmp_path)
    tmp_dir = root / ".factory" / "local" / "tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    young = tmp_dir / "young.tmp"
    young.write_text("x", encoding="utf-8")
    answer = status_fix.repair_tmp(root, {"locks": []})
    assert answer["state"] == "nothing"
    assert young.exists()


# ----------------------------------------------------------------- catalogue --

def test_catalogue_repair_rebuilds(tmp_path):
    root = _mounted(tmp_path)
    cache = root / ".factory" / "local" / "index.json"
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text("{ stale }", encoding="utf-8")
    answer = status_fix.repair_catalogue(root, {"locks": []})
    assert answer["state"] == "done"
    assert not cache.exists() or json.loads(cache.read_text(encoding="utf-8"))
    # again: the cache is fresh, nothing was there to remove
    assert status_fix.repair_catalogue(root, {"locks": []})["state"] == "nothing"


# --------------------------------------------------------------------- proofs --

def test_story_worktrees_proof_keeps_a_foreign_worktree(tmp_path):
    root = _mounted(tmp_path)
    story = "S-1.01"
    tree = root / ".worktrees" / story
    tree.mkdir(parents=True, exist_ok=True)
    git_dir = root / ".git" / "worktrees" / story
    git_dir.mkdir(parents=True, exist_ok=True)
    (tree / ".git").write_text(f"gitdir: {git_dir}\n", encoding="utf-8")
    (git_dir / "HEAD").write_text("ref: refs/heads/story/S-1.01\n", encoding="utf-8")
    # the story is not delivered: the repair keeps everything
    answer = status_fix.repair_story_worktrees(root, {"cycle": {"id": "product-1"}})
    assert answer["state"] == "nothing"
    assert tree.exists()


def test_repairs_table_order_mount_first():
    """The mount repair is first, and `hub_members` is one of the repairs;
    the whole listing is not pinned — a later unit adds a repair, and a
    whole listing would go red again under it (ORCH-69; ORCH-330)."""
    ids = [repair.id for repair in status_fix.REPAIRS]
    assert ids[0] == "mount"
    assert "hub_members" in ids


def test_mount_repair_reports_the_terminal_remedy(tmp_path, monkeypatch):
    root = _mounted(tmp_path)
    # a mount no worktree call can mend: detect stays not-ready, and the
    # answer is failed with the terminal remedy (judged by detect, D11)
    import vsdd.state.mount as mount

    def refusing(_root):
        raise RuntimeError("the worktree add failed")

    monkeypatch.setattr(mount, "mount_state", refusing)
    (root / ".factory" / ".git").unlink(missing_ok=True)
    # with the admin entry gone repair has nothing to point back at
    shutil.rmtree(root / ".git" / "worktrees" / "-factory", ignore_errors=True)
    answer = status_fix.repair_mount(root, {"condition": "partial"})
    assert answer["state"] == "failed"
    assert "mv .factory .factory.old" in answer["detail"]
    assert "git worktree prune" in answer["detail"]


def test_spike_worktrees_kept_while_open_or_young(tmp_path, monkeypatch):
    """tf::spikes: an open spike's worktree is never touched; a closed one
    inside the retention window is kept; a closed one past the window whose
    worktree hangs off another checkout is `kept`, not removed."""
    root = _mounted(tmp_path)
    import vsdd.state.spikes as spikes

    entry = {
        "id": "deep-clone",
        "name": "deep-clone",
        "opened": "2026-11-01T00:00:00Z",
        # the young case's time is measured from the clock (ORCH-57): a
        # literal here goes past the thirty-day window by 2026-12-01
        "recorded": _stamp(-1 * 86400),
        "worktree": ".worktrees/spike-deep-clone",
        "branch": "spike/deep-clone",
    }
    monkeypatch.setattr(
        spikes, "spikes_list", lambda _root, **k: [dict(entry)] if k.get("open_only") else []
    )
    tree = root / ".worktrees" / "spike-deep-clone"
    tree.mkdir(parents=True, exist_ok=True)
    # open spike: nothing to do
    assert status_fix.repair_spike_worktrees(root, {})["state"] == "nothing"
    assert tree.exists()
    # closed and young: kept
    monkeypatch.setattr(
        spikes,
        "spikes_list",
        lambda _root, **k: [] if k.get("open_only") else [dict(entry)],
    )
    assert status_fix.repair_spike_worktrees(root, {})["state"] == "nothing"
    assert tree.exists()
    # closed, past retention, foreign holder: kept with the reason
    import time as time_module

    old = time_module.strftime("%Y-%m-%dT%H:%M:%SZ", time_module.gmtime(time.time() - 40 * 86400))
    entry["recorded"] = old
    monkeypatch.chdir(tmp_path)
    holder = tmp_path / "elsewhere"
    holder.mkdir()
    git_dir = holder / "wt"
    git_dir.mkdir()
    (tree / ".git").write_text(f"gitdir: {git_dir}\n", encoding="utf-8")
    (git_dir / "HEAD").write_text("ref: refs/heads/spike/deep-clone\n", encoding="utf-8")
    answer = status_fix.repair_spike_worktrees(root, {})
    assert answer["state"] == "kept" and "hangs off another checkout" in answer["detail"]
    assert tree.exists()


# ------------------------------------------------------------- tf::killed --


def _deliver_story(root, story: str = "S-1.01") -> str:
    """A delivered story with a real worktree on its branch; the head sha."""
    import subprocess
    from .state_fixtures import open_cycle
    from vsdd.state.cycles import closure_path
    from vsdd.state.store import write_record

    open_cycle(root, "product-1")  # the cycle name needs its cycle.json

    subprocess.run(["git", "worktree", "add", "-b", f"story/{story}", str(root / ".worktrees" / story), "HEAD"],
                   cwd=root, check=True, capture_output=True)
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, check=True,
                          capture_output=True, text=True).stdout.strip()
    write_record(
        closure_path(root, "product-1", "story", story),
        {
            "schema": 1,
            "workflow": "story",
            "subject": story,
            "cycle": "product-1",
            "state": "closed",
            "stages": {},
            "delivery": {"merged_sha": head, "head": head},
        },
        cap=12_000,
        schema="closure-record",
    )
    return head


def test_killed_worktree_removal_is_finished_by_prune_and_repair(tmp_path):
    """tf::killed, the worktree half: a delivered story's worktree whose
    ``.git`` pointer was killed mid-removal is debris ``git worktree prune``
    opens; the next ``--fix`` finishes it (finding WR-status-9)."""
    root = _mounted(tmp_path)
    head = _deliver_story(root)
    path = root / ".worktrees" / "S-1.01"
    (path / ".git").unlink()  # the kill left the directory without its pointer
    answer = status_fix.repair_story_worktrees(root, {"cycle": {"id": "product-1"}})
    assert answer["state"] == "done", answer
    assert not path.exists()
    assert any("finished the removal" in detail for detail in answer["detail"].split("; "))
    del head


def test_story_worktree_kept_when_the_configuration_does_not_load(tmp_path):
    """The branch proof is required: a configuration that does not load
    keeps the worktree (finding WR-status-9, part 2)."""
    root = _mounted(tmp_path)
    _deliver_story(root)
    path = root / ".worktrees" / "S-1.01"
    (root / ".factory" / "factory.toml").write_text("{ nope", encoding="utf-8")
    answer = status_fix.repair_story_worktrees(root, {"cycle": {"id": "product-1"}})
    assert answer["state"] == "kept", answer
    assert "the branch proof cannot be computed" in answer["detail"]
    assert path.exists()


# -------------------------------------------------------------- tf::proofs --


def test_story_worktree_proof_each_kept_in_turn(tmp_path):
    """tf::proofs: the branch goes only when its head is the closure's
    delivery head; a branch whose work continued past it survives, and a
    story that is not delivered keeps its worktree (finding WR-status-10,
    B12-B15)."""
    root = _mounted(tmp_path)
    head = _deliver_story(root)  # S-1.01, worktree clean at the delivery head
    from vsdd.state.gitrun import git

    answer = status_fix.repair_story_worktrees(root, {"cycle": {"id": "product-1"}})
    assert answer["state"] == "done", answer
    assert not (root / ".worktrees" / "S-1.01").exists()
    # the branch's head is the delivery head: the branch went with the worktree
    assert git(root, "rev-parse", "--verify", "--quiet", "story/S-1.01", check=False).strip() == ""
    del head

    # a second delivered story whose branch moved past its delivery head:
    # the worktree goes, the branch stays
    story = "S-1.02"
    import subprocess
    from vsdd.state.cycles import closure_path
    from vsdd.state.store import write_record

    subprocess.run(
        ["git", "worktree", "add", "-b", f"story/{story}", str(root / ".worktrees" / story), "HEAD"],
        cwd=root, check=True, capture_output=True,
    )
    new_head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, check=True,
                              capture_output=True, text=True).stdout.strip()
    write_record(
        closure_path(root, "product-1", "story", story),
        {
            "schema": 1, "workflow": "story", "subject": story, "cycle": "product-1",
            "state": "closed", "stages": {}, "delivery": {"merged_sha": new_head, "head": new_head},
        },
        cap=12_000, schema="closure-record",
    )
    tree = root / ".worktrees" / story
    (tree / "extra.txt").write_text("work\n", encoding="utf-8")
    git(tree, "add", "-A")
    git(tree, "-c", "user.name=T", "-c", "user.email=t@example.test", "commit", "-qm", "work")
    answer = status_fix.repair_story_worktrees(root, {"cycle": {"id": "product-1"}})
    assert answer["state"] == "done", answer
    assert not tree.exists(), "the worktree of a delivered story is removed"
    assert git(root, "rev-parse", "--verify", "--quiet", f"story/{story}", check=False).strip() != "", (
        "a branch whose head moved past the delivery head is kept"
    )


def test_a_raising_repair_is_failed_and_the_rest_still_run(tmp_path, monkeypatch):
    """tf::failed: a repair that raises is `failed`, exit 1; later repairs
    and the flush still run (finding WR-status-10)."""
    root = _mounted(tmp_path)
    from vsdd.state import cmd_status as cmd
    from vsdd.state import status_checks as sc
    from vsdd.state import status_fix as sf

    def exploding(_root, _obj):
        raise RuntimeError("the repair exploded")

    # the command reads the core section's REPAIRS; patch that binding (and
    # the defining module's, for every other reader)
    repairs = tuple(
        sf.Repair(repair.id, exploding) if repair.id == "tmp" else repair
        for repair in sf.REPAIRS
    )
    monkeypatch.setattr(sc, "REPAIRS", repairs)
    monkeypatch.setattr(sf, "REPAIRS", repairs)
    obj = {"condition": "ready", "problems": [], "locks": [], "cycle": {}}
    answers = cmd._repairs(root, obj)
    states = {item["id"]: item["state"] for item in answers}
    assert states["tmp"] == "failed"
    assert "the repair exploded" in next(i["detail"] for i in answers if i["id"] == "tmp")
    assert states["catalogue"] in ("done", "nothing", "kept")  # later repairs ran
    assert states["flush"] == "done"  # the flush still ran
    failed = [i for i in answers if i["state"] == "failed"]
    assert failed


def test_lock_busy_is_kept(tmp_path, monkeypatch):
    """A busy store is `kept`, never a crash (finding WR-status-9, part 1)."""
    root = _mounted(tmp_path)
    from vsdd.state import status_fix
    from vsdd.state.store import StoreBusy

    def busy(_root, stale=True):
        raise StoreBusy("busy", "flush.lock is held")

    monkeypatch.setattr("vsdd.state.locks.lock_release", busy)
    answer = status_fix.repair_lock(root, {})
    assert answer["state"] == "kept"
    assert "retries" in answer["detail"]


def test_catalogue_repair_leaves_a_sound_cache(tmp_path):
    """A cache that parses is left alone: --fix rebuilds nothing on every
    run (finding WR-status-9, part 7)."""
    root = _mounted(tmp_path)
    cache = root / ".factory" / "local" / "index.json"
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text("{ \"fresh\": true }", encoding="utf-8")
    answer = status_fix.repair_catalogue(root, {"locks": []})
    assert answer["state"] == "nothing"
    assert json.loads(cache.read_text(encoding="utf-8")) == {"fresh": True}


def test_killed_removal_with_untracked_work_is_kept(tmp_path):
    """tf::killed with untracked work: a directory git no longer recognises
    is removed only when every file matches the delivery head's tree; an
    untracked file makes it kept, with the hand remedy (finding
    WR-status-C1-1)."""
    root = _mounted(tmp_path)
    head = _deliver_story(root)
    del head
    path = root / ".worktrees" / "S-1.01"
    (path / "untracked.txt").write_text("precious\n", encoding="utf-8")
    (path / ".git").unlink()
    answer = status_fix.repair_story_worktrees(root, {"cycle": {"id": "product-1"}})
    assert answer["state"] == "kept", answer
    assert path.exists()
    assert (path / "untracked.txt").read_text(encoding="utf-8") == "precious\n"
    assert "In your own terminal" in answer["detail"]


def test_killed_removal_observes_the_prune(tmp_path, monkeypatch):
    """The killed removal's first half of the proof is this run's prune
    observation: a prune that runs is what opens the directory (finding
    WR-status-9 part 4)."""
    root = _mounted(tmp_path)
    head = _deliver_story(root)
    del head
    path = root / ".worktrees" / "S-1.01"
    (path / ".git").unlink()
    monkeypatch.setattr(status_fix, "_prune_worktrees", lambda _root: [])
    answer = status_fix.repair_story_worktrees(root, {"cycle": {"id": "product-1"}})
    assert answer["state"] == "kept", answer
    assert path.exists()


def test_runs_repair_keeps_an_unsafe_run_directory(tmp_path):
    """A run directory whose name is no safe segment is `kept` with the
    reason, and the repair answers instead of crashing --fix to exit 1
    (finding WR-status-C1-2)."""
    root = _mounted(tmp_path)
    rogue = root / ".factory" / "local" / "runs" / ".half-written"
    rogue.mkdir(parents=True, exist_ok=True)
    answer = status_fix.repair_runs(root, {"locks": []})
    assert answer["state"] == "kept", answer
    assert "no safe path segment" in answer["detail"]
    assert rogue.is_dir()


def test_runs_repair_keeps_a_symlinked_entry(tmp_path):
    """tf::proofs, the symlink guard: a run directory that is a symlink
    pointing outside is left alone (finding WR-status-9 part 5)."""
    root = _mounted(tmp_path)
    run_id = _open_run(root, age_seconds=int(40 * 86400))
    directory = root / ".factory" / "local" / "runs" / run_id
    outside = tmp_path / "outside-home" / run_id
    shutil.move(str(directory), str(outside))
    directory.symlink_to(outside, target_is_directory=True)
    answer = status_fix.repair_runs(root, {"locks": []})
    assert answer["state"] == "nothing", answer
    assert directory.is_symlink() and outside.is_dir()


def test_story_worktree_dirty_tree_carries_the_sandbox_sentence(tmp_path):
    """tf::proofs: git refuses a dirty worktree, and the refusal's detail
    carries the sandbox sentence (finding WR-status-9 part 6)."""
    root = _mounted(tmp_path)
    _deliver_story(root)
    path = root / ".worktrees" / "S-1.01"
    (path / "untracked.txt").write_text("work\n", encoding="utf-8")
    answer = status_fix.repair_story_worktrees(root, {"cycle": {"id": "product-1"}})
    assert answer["state"] == "kept", answer
    assert "git refused" in answer["detail"]
    assert "sandbox" in answer["detail"]
    assert path.exists()


def test_mount_failure_names_what_was_run(tmp_path, monkeypatch):
    """The mount failure's detail names what the repair ran, not only the
    remedy (finding WR-status-9 part 6)."""
    root = _mounted(tmp_path)
    import vsdd.state.mount as mount

    def refusing(_root):
        raise RuntimeError("the worktree add failed")

    monkeypatch.setattr(mount, "mount_state", refusing)
    (root / ".factory" / ".git").unlink(missing_ok=True)
    shutil.rmtree(root / ".git" / "worktrees" / "-factory", ignore_errors=True)
    answer = status_fix.repair_mount(root, {"condition": "partial"})
    assert answer["state"] == "failed"
    assert "ran git worktree repair" in answer["detail"]


def test_merged_sha_alone_is_no_proof_to_drop_the_branch(tmp_path):
    """tf::proofs, B13's neighbour: a closure that carries only
    ``delivery.merged_sha`` and no ``head`` keeps the branch — the
    merged_sha is no proof (finding WR-status-9 part 3)."""
    import subprocess

    root = _mounted(tmp_path)
    _deliver_story(root)
    story = "S-1.01"
    from vsdd.state.cycles import closure_path
    from vsdd.state.store import write_record

    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()
    write_record(
        closure_path(root, "product-1", "story", story),
        {
            "schema": 1, "workflow": "story", "subject": story, "cycle": "product-1",
            "state": "closed", "stages": {}, "delivery": {"merged_sha": head},
        },
        cap=12_000, schema="closure-record",
    )
    answer = status_fix.repair_story_worktrees(root, {"cycle": {"id": "product-1"}})
    assert answer["state"] == "done", answer
    assert not (root / ".worktrees" / story).exists()
    from vsdd.state.gitrun import git

    assert git(root, "rev-parse", "--verify", "--quiet", f"story/{story}", check=False).strip() != "", (
        "no delivery head, no proof: the branch stays"
    )


def test_runs_repair_honours_the_configured_retention(tmp_path):
    """tf::proofs, the retention window: ``[state] retain_runs_days`` moves
    the horizon; a run past the configured window goes (finding
    WR-status-10, B14)."""
    root = _mounted(tmp_path)
    _open_run(root, age_seconds=int(2 * 86400))  # ended two days ago
    from _repo import set_keys

    set_keys(root, "state", retain_runs_days=1)
    answer = status_fix.repair_runs(root, {"locks": []})
    assert answer["state"] == "done", answer
    names = {p.name for p in (root / ".factory" / "local" / "runs").iterdir()}
    assert not names, names


def test_runs_repair_keeps_a_run_whose_record_does_not_prove_it(tmp_path):
    """tf::proofs, run_removable: a run whose record does not name its own
    directory is never removed (finding WR-status-10, B15)."""
    root = _mounted(tmp_path)
    run_id = _open_run(root, age_seconds=int(40 * 86400))
    path = root / ".factory" / "local" / "runs" / run_id / "run.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    record["id"] = "r-someone-else"  # the record names another directory
    path.write_text(json.dumps(record), encoding="utf-8")
    answer = status_fix.repair_runs(root, {"locks": []})
    assert answer["state"] == "nothing", answer
    assert (root / ".factory" / "local" / "runs" / run_id).is_dir()


def test_story_worktree_on_a_foreign_holder_is_kept(tmp_path):
    """tf::proofs, the main_checkout proof: a delivered story's worktree
    directory whose pointer leads to another repository is kept, even when
    that repository checks out the story's branch (finding WR-status-10,
    B12)."""
    import subprocess

    root = _mounted(tmp_path)
    _deliver_story(root)
    story = "S-1.01"
    foreign = tmp_path / "foreign"
    subprocess.run(["git", "init", "-q", "-b", "main", str(foreign)], check=True)
    subprocess.run(["git", "config", "user.email", "f@example.test"], cwd=foreign, check=True)
    subprocess.run(["git", "config", "user.name", "F"], cwd=foreign, check=True)
    (foreign / "f.txt").write_text("f\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=foreign, check=True)
    subprocess.run(["git", "commit", "-qm", "foreign"], cwd=foreign, check=True)
    subprocess.run(
        ["git", "worktree", "add", str(tmp_path / "foreign-wt"), "-b", f"story/{story}", "HEAD"],
        cwd=foreign, check=True, capture_output=True,
    )
    admin = foreign / ".git" / "worktrees" / "foreign-wt"
    (root / ".worktrees" / story / ".git").write_text(f"gitdir: {admin}\n", encoding="utf-8")
    answer = status_fix.repair_story_worktrees(root, {"cycle": {"id": "product-1"}})
    assert answer["state"] == "kept", answer
    assert "hangs off another checkout" in answer["detail"]
    assert (root / ".worktrees" / story).exists()


def test_story_worktree_checked_out_elsewhere_is_kept(tmp_path):
    """tf::proofs, the branch proof: a worktree whose checked-out branch is
    not the story's is kept (finding WR-status-10, B13)."""
    import subprocess

    root = _mounted(tmp_path)
    _deliver_story(root)
    story = "S-1.01"
    other = tmp_path / "diversion"
    subprocess.run(
        ["git", "worktree", "add", str(other), "-b", "diversion", "HEAD"],
        cwd=root, check=True, capture_output=True,
    )
    admins = root / ".git" / "worktrees"
    original = (root / ".worktrees" / story / ".git").read_text(encoding="utf-8")
    diversion_admin = [entry for entry in admins.iterdir() if entry.name == "diversion"][0]
    (root / ".worktrees" / story / ".git").write_text(
        original.replace(f"worktrees/{story}", f"worktrees/{diversion_admin.name}"),
        encoding="utf-8",
    )
    answer = status_fix.repair_story_worktrees(root, {"cycle": {"id": "product-1"}})
    assert answer["state"] == "kept", answer
    assert "is not the checked-out branch" in answer["detail"]
    assert (root / ".worktrees" / story).exists()
