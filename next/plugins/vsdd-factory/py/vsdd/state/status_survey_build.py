"""The ``survey_build`` section of ``vsdd status`` and its repairs (plan
widen/wave-3/survey-upkeep.md 3.7; commands/status.md).

Two repairs of the story frame's leftovers, each observing first and acting
only on what the proofs name (5.3): ``dead_runs`` ends a live run whose
``started`` is older than ``state.retain_runs_days`` and that no lock entry
names — the run itself nor its parent — and ``descoped_worktrees`` removes
the worktree a descope could not take, never forced. The problem
``dead_run`` names the run a person may look at; the remedy is the repair.
"""

from __future__ import annotations

__all__: list[str] = []  # the facade lists only state-api names


def _horizon(root) -> float:
    import time

    from .status_fix import _retain_runs_days, _DAYS

    return time.time() - _retain_runs_days(root) * _DAYS


def _checked(obj) -> str:
    """The time the section's key carries: the status call's own time — the
    ``updated`` the object already took (:func:`status_report._object` sets
    it before the sections collect, so a caller's fixed ``now`` reaches the
    key) — and the clock's own reading only when the object carries no
    usable time. One status call therefore carries one time, and two calls
    under one fixed ``now`` are equal whole (ORCH-460). This never raises:
    :func:`collect` answers a fault of the section's verb with the key's
    ``corrupt`` state, and the section must answer its key where it stood
    before."""
    import time

    if isinstance(obj, dict):
        updated = obj.get("updated")
        if isinstance(updated, str) and updated:
            return updated
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _collect(root, obj: dict) -> dict:
    """The section's key: the dead runs the section would end, and the
    descoped stories whose worktree still stands. A store fault rises to
    :func:`collect`'s ``corrupt`` state — a check that cannot measure never
    answers as if all were well (WR-survey-upkeep-12)."""
    from .runs import runs_dir, runs_list
    from .store import parse_time, root_of

    root = root_of(root)
    limit = _horizon(root)
    locked = _locked_runs(root)
    dead: list[str] = []
    live = runs_list(root, live=True)
    for record in live:
        run_id = str(record.get("id", ""))
        parent = str(record.get("parent", "") or "")
        if run_id in locked or parent in locked:
            continue
        started = parse_time(str(record.get("start", "")))
        if started <= 0 or started >= limit:
            continue
        dead.append(run_id)
    standing = []
    for story, cycle in _descoped(root):
        if _worktree_stands(root, story):
            standing.append({"story": story, "cycle": cycle})
    return {
        "survey_build": {
            "dead_runs": dead,
            "descoped_worktrees": standing,
            "checked": _checked(obj),
            "dir": runs_dir(root).name,
        }
    }


def _locked_runs(root) -> set:
    """The run ids the run lock names, read from the lock's own record —
    never a collected copy that answers ``[]`` when the lock file cannot be
    read (WR-survey-upkeep-12). A corrupt lock rises; a repair answers
    ``kept``, the collect its ``corrupt`` state."""
    from .locks import lock_entries

    named: set = set()
    for entry in lock_entries(root):
        run = (entry or {}).get("run", "") if isinstance(entry, dict) else ""
        if run:
            named.add(str(run))
    return named


def _descoped(root) -> list:
    """Every closure of workflow ``story`` whose record says ``descoped``
    and that no delivery merged: ``(story, cycle)``. A store fault rises
    (5.1): the collect answers ``corrupt``, it never measures from a
    partly-read store (WR-survey-upkeep-12)."""
    from .cycles import closures_list, cycles_dir
    from .cycles import closure_read
    from .store import root_of

    out = []
    directory = cycles_dir(root_of(root))
    if not directory.is_dir():
        return out
    for entry in sorted(directory.iterdir()):
        if entry.name.startswith("_") or not entry.is_dir():
            continue
        for row in closures_list(root_of(root), entry.name):
            if str(row.get("workflow", "")) != "story":
                continue
            story = str(row.get("subject", ""))
            record = closure_read(root_of(root), entry.name, "story", story) or {}
            if record.get("descoped") and not (record.get("delivery") or {}).get("merged_sha"):
                out.append((story, entry.name))
    return out


def _worktree_stands(root, story: str) -> bool:
    from . import worktrees

    try:
        tree = worktrees.story_path(root, story)
    except worktrees.WorktreeError:
        return False
    return (tree / ".git").exists()


def collect(root, obj: dict) -> dict:
    """The section's ``collect`` verb; a store it cannot read is the key's
    ``corrupt`` state, its path quoted."""
    try:
        return _collect(root, obj)
    except Exception as exc:
        return {"survey_build": {"state": "corrupt", "error": str(exc)}}


def problems(root, obj: dict) -> list:
    key = obj.get("survey_build") if isinstance(obj, dict) else None
    if not isinstance(key, dict):
        return []
    if key.get("state") == "corrupt":
        return [{
            "code": "survey_build_corrupt",
            "text": "the survey's story frame could not be read",
            "fix": str(key.get("error", "") or "run /vsdd-factory:status --fix"),
        }]
    out: list[dict] = []
    for run_id in key.get("dead_runs") or []:
        out.append({
            "code": "dead_run",
            "text": f"run {run_id} is live and older than the retention keeps",
            "fix": "run /vsdd-factory:status --fix",
        })
    for row in key.get("descoped_worktrees") or []:
        story = str(row.get("story", ""))
        out.append({
            "code": "descoped_worktree",
            "text": f"story {story} is descoped and .worktrees/{story} still stands",
            "fix": "run /vsdd-factory:status --fix",
        })
    return out


# ------------------------------------------------------------------ repairs ---

from .status_fix import Repair  # noqa: E402


def repair_dead_runs(root, obj: dict) -> dict:
    """End every live run the proofs name (5.3): ``ended`` empty, no lock
    entry names it or its parent, ``started`` older than
    ``state.retain_runs_days``. The lock proof reads the lock's own record,
    never a collected copy (WR-survey-upkeep-12); a store fault of the runs
    or the lock is ``kept`` naming it, never ``nothing``."""
    from .runs import run_end, runs_list
    from .store import parse_time, root_of

    root = root_of(root)
    limit = _horizon(root)
    ended: list[str] = []
    kept: list[str] = []
    try:
        locked = _locked_runs(root)
    except Exception as exc:
        # The lock proof cannot be measured, so no run is ended: a
        # destructive repair is not taken when its proof cannot be read
        # (WR-survey-upkeep-12).
        return {"id": "dead_runs", "state": "kept",
                "detail": f"the run lock cannot be read: {exc}", "removed": 0}
    try:
        live = runs_list(root, live=True)
    except Exception as exc:
        message = f"the runs cannot be read: {exc}"
        return {"id": "dead_runs", "state": "kept", "detail": message,
                "removed": 0}
    for record in live:
        run_id = str(record.get("id", ""))
        parent = str(record.get("parent", "") or "")
        if run_id in locked or parent in locked:
            continue
        started = parse_time(str(record.get("start", "")))
        if started <= 0 or started >= limit:
            kept.append(f"{run_id}: younger than the retention keeps")
            continue
        done = run_end(root, run_id, reason="status-fix")
        if done is None:
            kept.append(f"{run_id}: the run is gone")
            continue
        ended.append(run_id)
    detail = [f"ended {run_id}" for run_id in ended] + kept
    state = "done" if ended else ("nothing" if not kept else "kept")
    return {"id": "dead_runs", "state": state,
            "detail": "; ".join(detail), "removed": len(ended)}


def repair_descoped_worktrees(root, obj: dict) -> dict:
    """Remove the descoped story's worktree (5.3): the closure says
    ``descoped``, the tree is the story's own work on the story's branch,
    nothing forced (the three proofs of survey-build 5.3, minus the merge
    the closure already states). A worktree that hangs elsewhere is
    ``kept`` with the reason."""
    from . import worktrees
    from .. import project as project_module
    from .store import root_of

    del obj
    root = root_of(root)
    removed: list[str] = []
    kept: list[str] = []
    for story, _cycle in _descoped(root):
        if not _worktree_stands(root, story):
            continue
        tree = worktrees.story_path(root, story)
        branch = worktrees.branch_name(_config(root), story)
        if project_module.main_checkout(tree) != root or \
                project_module.read_branch(tree) != branch:
            kept.append(f"{story}: the tree is not the story's work on {branch}")
            continue
        try:
            worktrees.remove_story(root, story, force=False)
        except worktrees.WorktreeError as exc:
            kept.append(f"{story}: {exc}")
            continue
        removed.append(story)
    state = "done" if removed else ("nothing" if not kept else "kept")
    detail = [f"removed .worktrees/{story}" for story in removed] + kept
    return {"id": "descoped_worktrees", "state": state,
            "detail": "; ".join(detail), "removed": len(removed)}


def _config(root):
    from ..config import ConfigError, load

    try:
        return load(root / ".factory" / "factory.toml")
    except (ConfigError, OSError):
        return None


REPAIRS: tuple[Repair, ...] = (
    Repair("dead_runs", repair_dead_runs),
    Repair("descoped_worktrees", repair_descoped_worktrees),
)
