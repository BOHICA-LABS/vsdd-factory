"""``create_spike`` and spike retention (plan widen/wave-3/
survey-upkeep.md 3.5, 3.7; P3REQ-12; the 1.4 row 10, the sp tests)."""

from __future__ import annotations

import time

import pytest

from . import survey_upkeep_project as sup
from tests.unit._repo import set_keys

from vsdd.state import status_fix
from vsdd.state.gitrun import git
from vsdd.state.spikes import render_entry
from vsdd.state.worktrees import WorktreeError, branch_exists, create_spike

NAME = "probe"
BRANCH = "spike/probe"
DAY = 24 * 60 * 60


def _seed(root, *, recorded_ago: float | None, name: str = NAME, asker: str = "",
          open_: bool = False, sessions: list | None = None) -> dict:
    """One ledger entry through the module's own grammar: the fields the
    repair reads are the artifact's, and ``recorded`` is a body row."""
    stamp = time.strftime(
        "%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - (recorded_ago or 0)))
    opened = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - DAY))
    entry = {
        "id": "SP-001" if name == NAME else name,
        "name": name,
        "asker": asker or "main",
        "run": "",
        "ref": "",
        "opened": opened,
        "minutes": 0,
        "verdict": "" if open_ else "confirmed",
        "agent": "",
        "asker_type": "",
        "read_deny": [],
        "question_hash": "",
        "worktree": f".worktrees/spike-{name}",
        "branch": f"spike/{name}",
        "recorded": "" if (open_ or recorded_ago is None) else stamp,
        "confidence": 0,
        "question": f"the {name} question",
        "answer": "what the spike found",
        "sessions": sessions or [],
    }
    path = root / ".factory" / "spikes" / f"{entry['id']}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_entry(entry), encoding="utf-8")
    return entry


def _spike_worktree(root, name: str = NAME) -> None:
    create_spike(root, name, f"spike/{name}", sup.sb.head_of(root))


def test_create(tmp_path):
    """Row 10, twice: the worktree exists on the branch; the second call is
    a no-op (idempotent, as ``create_story``)."""
    root = sup.sb.make(tmp_path)
    base = sup.sb.head_of(root)
    tree = create_spike(root, NAME, BRANCH, base)
    assert (tree / ".git").exists()
    assert git(tree, "rev-parse", "--abbrev-ref", "HEAD").strip() == BRANCH
    assert create_spike(root, NAME, BRANCH, base) == tree


def test_create_through_the_command(tmp_path):
    """Row 10 through ``bin/vsdd`` (WR-survey-upkeep-10): the named open of
    the real command makes the worktree on the branch."""
    import json

    root = sup.sb.make(tmp_path)
    from tests.unit.test_registers_spikes_support import marker_for

    key = marker_for(root, agent_id="a-runner")["VSDD_CALLER"]
    from vsdd.state.runs import run_open

    record = run_open(root, workflow="spike", cycle="_standing",
                      session="sess-spike", subject="",
                      request="the spike question")
    code, out, err = sup.vsdd(root, "spike", "open", "--run", str(record["id"]),
                              "--name", "wired", "--json", key=key)
    assert code == 0, out or err
    reply = json.loads(out)
    assert reply["state"] in ("opened", "attached"), reply
    tree = root / ".worktrees" / "spike-wired"
    assert (tree / ".git").exists()
    assert git(tree, "rev-parse", "--abbrev-ref", "HEAD").strip() == "spike/wired"


def test_create_mismatch_and_occupied(tmp_path):
    """The worktree on another branch is ``branch_mismatch``; a plain
    directory is ``occupied``."""
    root = sup.sb.make(tmp_path)
    base = sup.sb.head_of(root)
    create_spike(root, NAME, BRANCH, base)
    with pytest.raises(WorktreeError) as mismatch:
        create_spike(root, NAME, "spike/other", base)
    assert mismatch.value.code == "branch_mismatch"
    plain = root / ".worktrees" / "spike-plain"
    plain.mkdir(parents=True)
    (plain / "note.txt").write_text("not a worktree\n", encoding="utf-8")
    with pytest.raises(WorktreeError) as occupied:
        create_spike(root, "plain", "spike/plain", base)
    assert occupied.value.code == "occupied"


def test_names(tmp_path):
    """5.1: a name that is no safe path segment is ``unsafe_id``."""
    root = sup.sb.make(tmp_path)
    with pytest.raises(Exception) as unsafe:
        create_spike(root, "a/b", "spike/a-b", sup.sb.head_of(root))
    assert getattr(unsafe.value, "code", "") == "unsafe_id"


def test_prune_window(tmp_path):
    """P3REQ-12 part 1: a closed named spike inside the window is kept; one
    past the window loses its worktree; an open spike's worktree is never
    touched (13, 14, 15 days read from ``recorded`` against
    ``spikes.retain_days``, its default 14). The comparison is ``>=``
    (``status_fix.repair_spike_worktrees``: ``time.time() - recorded >=
    retain_days * _DAYS``), so the boundary age itself — 14 days to the
    second — falls on the removed side, and the seeded 14-day row sits on
    that side: its second-truncated ``recorded`` stamp only grows older.
    The branch of the closed named spike is kept (WR-survey-upkeep-11:
    ``sp::branch_kept``)."""
    root = sup.sb.make(tmp_path)
    _spike_worktree(root)
    _seed(root, recorded_ago=13 * DAY)
    assert status_fix.repair_spike_worktrees(root, {})["state"] == "nothing"
    assert (root / ".worktrees" / f"spike-{NAME}").exists()
    _seed(root, recorded_ago=15 * DAY)
    answer = status_fix.repair_spike_worktrees(root, {})
    assert answer["state"] == "done" and answer["removed"] == 1
    assert not (root / ".worktrees" / f"spike-{NAME}").exists()
    assert branch_exists(root, BRANCH)
    _spike_worktree(root)
    _seed(root, recorded_ago=14 * DAY)
    answer = status_fix.repair_spike_worktrees(root, {})
    assert answer["state"] == "done" and answer["removed"] == 1
    assert not (root / ".worktrees" / f"spike-{NAME}").exists()
    _spike_worktree(root)
    _seed(root, recorded_ago=45 * DAY, open_=True)
    assert status_fix.repair_spike_worktrees(root, {})["state"] == "nothing"
    assert (root / ".worktrees" / f"spike-{NAME}").exists()


def test_prune_window_follows_the_key(tmp_path):
    """WB-status-1: the window is the configuration's ``spikes.retain_days``,
    not a constant of the reader. Through the fixture's own ``set_keys`` the
    key takes another number (7; the default 14 is ``test_prune_window``),
    and the removal follows it: one day inside is kept, one day past loses
    the worktree."""
    root = sup.sb.make(tmp_path)
    set_keys(root, "spikes", retain_days=7)
    _spike_worktree(root)
    _seed(root, recorded_ago=6 * DAY)
    assert status_fix.repair_spike_worktrees(root, {})["state"] == "nothing"
    assert (root / ".worktrees" / f"spike-{NAME}").exists()
    _seed(root, recorded_ago=8 * DAY)
    answer = status_fix.repair_spike_worktrees(root, {})
    assert answer["state"] == "done" and answer["removed"] == 1
    assert not (root / ".worktrees" / f"spike-{NAME}").exists()


def test_retention_runs_at_the_real_checkpoint(tmp_path):
    """P3REQ-12 part 1 through the real checkpoint (WR-survey-upkeep-7): a
    closed named spike past its window, named by a session line of the
    checkpointing run, loses its worktree at the release step and keeps its
    branch."""
    root = sup.sb.make(tmp_path)
    _spike_worktree(root)
    from vsdd.state.runs import run_open

    record = run_open(root, workflow="spike", cycle="_standing",
                      session="sess-prune", subject="", request="")
    run_id = str(record["id"])
    stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - DAY))
    _seed(root, recorded_ago=45 * DAY,
          sessions=[{"at": stamp, "run": run_id, "agent": "a-1"}])
    import json

    code, out, err = sup.vsdd(root, "checkpoint", "spike", "--run", run_id,
                              "--json")
    assert code == 0, out or err
    data = json.loads(out)
    assert data["ok"] is True, data
    assert not (root / ".worktrees" / f"spike-{NAME}").exists()
    assert branch_exists(root, BRANCH)


def test_asker_delivered_early(tmp_path):
    """P3REQ-12 part 2: a step of a story whose delivery merged loses its
    worktree before the window; a story still running keeps it."""
    root = sup.sb.make(tmp_path)
    _spike_worktree(root)
    _seed(root, recorded_ago=2 * DAY, asker="story/S-9.01/implement.1")
    assert status_fix.repair_spike_worktrees(root, {})["state"] == "nothing"
    from vsdd.state.cycles import closure_update

    closure_update(root, CYCLE_OF, "story", "S-9.01",
                   lambda record: record.setdefault("delivery", {})
                   .update({"merged_sha": "a" * 40}))
    answer = status_fix.repair_spike_worktrees(root, {})
    assert answer["state"] == "done" and answer["removed"] == 1


def test_prune_foreign_holder_kept(tmp_path):
    """5.1: a worktree that hangs off another checkout is kept with the
    reason."""
    root = sup.sb.make(tmp_path)
    _spike_worktree(root)
    _seed(root, recorded_ago=45 * DAY)
    tree = root / ".worktrees" / f"spike-{NAME}"
    gitdir = root / "elsewhere" / "wt.git"
    gitdir.mkdir(parents=True)
    (tree / ".git").write_text(f"gitdir: {gitdir}\n", encoding="utf-8")
    answer = status_fix.repair_spike_worktrees(root, {})
    assert answer["state"] == "kept" and "another checkout" in answer["detail"]


def test_spike_prune_row_never_raises(tmp_path, monkeypatch):
    """5.1: the checkpoint row is silent about every fault of the repair."""
    from vsdd.state.surveys.row_spikes import spike_prune

    def broken(root, obj):
        raise OSError("the ledger is gone")

    monkeypatch.setattr(status_fix, "repair_spike_worktrees", broken)
    spike_prune(type("Ctx", (), {"root": tmp_path})())


CYCLE_OF = "c-1"
