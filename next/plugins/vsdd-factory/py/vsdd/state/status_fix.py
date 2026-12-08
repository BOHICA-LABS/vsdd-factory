"""The safe repairs of ``vsdd status --fix`` (plan widen/wave-2/status.md
5.2, 5.3; commands/status.md).

Every repair observes, then acts; the same command finishes it. A proof
that fails gives ``kept`` with the reason — nothing is removed that the
proofs do not name. ``--fix`` never forces and mounts nothing in an
``unmounted`` clone (D11; ``init`` does). A kill between the steps of one
repair is finished by the next run: a renamed run directory becomes a
``.rm`` sweep of ``tmp``, and a worktree removal killed halfway is opened
by ``git worktree prune``, which the worktree repairs run first — its
observation (the admin entries it removed) is the first half of the killed
removal's proof (finding WR-status-C1-1).

This module is the core section's ``REPAIRS`` (the row lives in
``status_report.SECTIONS``); a later unit's row module carries its own.
"""

from __future__ import annotations

import shutil
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .store import parse_time, root_of

__all__: list[str] = []  # the facade lists only state-api names

_DAYS = 24 * 60 * 60


@dataclass(frozen=True)
class Repair:
    """One repair of the ``--fix`` table: an id and a ``run(root, obj)``."""

    id: str
    run: Callable[[object, dict], dict]


def _answer(repair_id: str, state: str, detail: str = "", removed: int = 0) -> dict:
    return {"id": repair_id, "state": state, "detail": detail, "removed": removed}


def _nothing(repair_id: str) -> dict:
    return _answer(repair_id, "nothing")


# ------------------------------------------------------------------- mount ---


def repair_mount(root, obj: dict) -> dict:
    """Bring the mount back: ``git worktree repair``, then
    ``mount.mount_state``, with ``detect`` after each. Still not ready: the
    rest of the table is skipped (plan 5.2). Judged by ``detect``, never by
    an exit code — ``repair`` exits 0 with nothing to repair."""
    from .gitrun import git
    from .mount import detect, mount_state

    root = Path(root_of(root))
    if detect(root) == "ready":
        return _nothing("mount")
    try:
        git(root, "worktree", "repair", ".factory")
    except Exception:
        pass  # the detect after each step is the judge (plan 4)
    if detect(root) == "ready":
        return _answer("mount", "done", "git worktree repair restored the mount")
    try:
        mount_state(root)
    except Exception:
        pass
    if detect(root) == "ready":
        return _answer("mount", "done", "the state directory is mounted again")
    return _answer(
        "mount",
        "failed",
        "ran git worktree repair and the remount; the state directory is still not "
        "mounted. In your own terminal: mv .factory .factory.old && git worktree prune "
        "&& vsdd init — then copy .factory.old/local to .factory/local to keep this "
        "machine's run records; if the Bash sandbox refused the write, run vsdd "
        "status --fix in your own terminal",
    )


# -------------------------------------------------------------------- lock ---


def repair_lock(root, obj: dict) -> dict:
    """Release the stale entries of the run lock; a live entry stays (the
    store's rule). A busy store is ``kept`` — the release retries next
    time (finding WR-status-9)."""
    from .locks import lock_release
    from .store import StoreBusy

    try:
        released = lock_release(root, stale=True)
    except StoreBusy:
        return _answer("lock", "kept", "a flush is running; the release retries next time")
    if not released:
        return _nothing("lock")
    runs = ", ".join(str(entry.get("run", "")) for entry in released)
    return _answer("lock", "done", f"released {runs}", len(released))


# ----------------------------------------------------------- story worktrees ---


def _prune_worktrees(root: Path) -> list[str]:
    """``git worktree prune`` before the worktree repairs (plan 5.2), with
    the entries it removed as the observation: the admin entry of a removal
    killed halfway is gone after this, and the directory it left behind is
    finished by the repair that names it. The ``Removing`` lines ride on
    stderr, not stdout (git 2.50), so both streams are read. The child's
    environment is :func:`state.gitrun._environment`'s — the one home
    (ORCH-1429, ruling (P0) of 2026-12-07); none is built here."""
    import subprocess as sp

    from .gitrun import _environment

    environment = _environment()
    try:
        proc = sp.run(
            ["git", "worktree", "prune", "--verbose"],
            cwd=str(root), capture_output=True, text=True, timeout=60, env=environment,
        )
    except Exception:
        return []
    output = "\n".join(stream for stream in (proc.stdout, proc.stderr) if stream)
    names: list[str] = []
    for line in output.splitlines():
        line = line.strip()
        # git 2.50: "Removing worktrees/<name>: <reason>"
        if line.startswith("Removing "):
            body = line[len("Removing "):]
            names.append(body.split(":", 1)[0].rsplit("/", 1)[-1].strip())
    return names


def _sandbox_sentence() -> str:
    return "if the Bash sandbox refused the write, run vsdd status --fix in your own terminal"


def repair_story_worktrees(root, obj: dict) -> dict:
    """Remove the worktree of a delivered story: the story is done, the
    directory hangs off this root's ``.worktrees`` and carries the story's
    branch. The branch goes only when its head is the closure's delivery
    head. Never ``--force``: git refuses a dirty tree, and that refusal is
    the answer. The branch proof is required: a configuration that does not
    load keeps the worktree (finding WR-status-9)."""
    from ..config import load
    from ..project import main_checkout, read_branch
    from .decisions import story_done
    from .gitrun import git
    from .store import safe_segment
    from .worktrees import branch_name, story_path

    root = Path(root_of(root))
    pruned = _prune_worktrees(root)
    removed = 0
    details: list[str] = []
    kept = 0
    for closure in _story_closures(root, obj):
        story = str(closure.get("subject", ""))
        if not story or not story_done(root, story):
            continue
        path = story_path(root, story)
        if not path.is_dir():
            continue
        try:
            config = load(root / ".factory" / "factory.toml")
            wanted = branch_name(getattr(config, "data", config), story)
        except Exception as exc:
            kept += 1
            details.append(f"{story}: the branch proof cannot be computed: {exc}")
            continue
        if not wanted:
            kept += 1
            details.append(f"{story}: the branch proof cannot be computed")
            continue
        holder = main_checkout(path)
        if holder is None and not (path / ".git").exists():
            # a removal killed halfway: the pointer is gone and the prune
            # just removed the admin entry that named it (WR-status-C1-1)
            if _finished_killed_removal(root, path, details, story, pruned, _delivery_head(closure)):
                removed += 1
                continue
            kept += 1
            continue
        if holder is None or holder.resolve() != root.resolve():
            kept += 1
            details.append(f"{story}: the worktree hangs off another checkout")
            continue
        if read_branch(path) != wanted:
            kept += 1
            details.append(f"{story}: {wanted} is not the checked-out branch")
            continue
        try:
            git(root, "worktree", "remove", str(path))
        except Exception as exc:
            kept += 1
            details.append(f"{story}: git refused: {exc}; {_sandbox_sentence()}")
            continue
        removed += 1
        head = _delivery_head(closure)
        if head:
            _drop_branch(root, wanted, head)
        details.append(f"removed {safe_segment(story)}")
    return _finish("story_worktrees", removed, kept, details)


def _finished_killed_removal(
    root: Path, path: Path, details: list[str], name: str, pruned: list[str], head: str
) -> bool:
    """Finish a removal killed halfway: a ``.worktrees/<name>`` directory
    that git no longer recognises (its ``.git`` pointer gone). It is removed
    only on the proof of plan 5.3 (finding WR-status-C1-1): this run's prune
    removed the admin entry pointing at the directory, and every file left
    matches the delivery head's tree, so nothing unrecorded is lost.Anything
    else is ``kept`` with the reason and a hand remedy."""
    if (path / ".git").exists():
        return False
    if name not in pruned or not head or not _files_match_tree(root, path, head):
        details.append(
            f"{name}: git no longer recognises this worktree and its .git pointer is "
            "gone; kept. In your own terminal: look inside for unpushed work, then "
            "remove the directory and run git worktree prune"
        )
        return False
    try:
        shutil.rmtree(path)
    except OSError as exc:
        details.append(f"{name}: {exc}")
        return False
    details.append(f"finished the removal of {name}: git worktree prune opened it")
    return True


def _files_match_tree(root: Path, path: Path, head: str) -> bool:
    """Every regular file under ``path`` is the delivery head's tree: same
    names, same blobs, nothing extra — the second half of the killed
    removal's proof (finding WR-status-C1-1)."""
    from .gitrun import git

    try:
        listing = git(root, "ls-tree", "-r", head)
    except Exception:
        return False
    wanted: dict[str, str] = {}
    for line in listing.splitlines():
        left, tab, name = line.partition("\t")
        if not tab or not name.strip():
            continue
        parts = left.split()
        wanted[name.strip()] = parts[2] if len(parts) > 2 else ""
    actual: dict[str, str] = {}
    for item in sorted(path.rglob("*")):
        if not item.is_file():
            continue
        rel = item.relative_to(path).as_posix()
        if rel == ".git" or rel.startswith(".git/"):
            continue
        try:
            actual[rel] = git(root, "hash-object", str(item)).strip()
        except Exception:
            return False
    return actual == wanted


def _story_closures(root: Path, obj: dict) -> list[dict]:
    from .cycles import closure_read

    if not (obj.get("cycle") or {}).get("id"):
        return []
    cycle_id = str(obj["cycle"]["id"])
    closure_read(root, cycle_id, "plan", "")  # a corrupt plan closure is reported, not swept past
    from .cycles import closures_list

    return [
        dict(closure)
        for closure in closures_list(root, cycle_id)
        if closure.get("workflow") == "story" and closure.get("subject")
    ]


def _delivery_head(closure: dict) -> str:
    """The closure's delivery head — the one proof of the branch drop; a
    ``merged_sha`` fallback is no proof (finding WR-status-9)."""
    return str((closure.get("delivery") or {}).get("head", "") or "")


def _drop_branch(root: Path, branch: str, head: str) -> None:
    from .gitrun import git

    try:
        point = git(root, "rev-parse", "--verify", "--quiet", branch, check=False).strip()
    except Exception:
        return
    if point and point == head:
        try:
            git(root, "branch", "-D", branch)
        except Exception:
            pass


# ----------------------------------------------------------- spike worktrees ---


def repair_spike_worktrees(root, obj: dict) -> dict:  # noqa: ARG001
    """Remove the worktree of a closed named spike past its retention
    window, named by a recorded ledger entry; never ``--force``. The window
    is the spike package's own ``spikes.retain_days`` (finding WB-status-1:
    the number lives beside the ledger's caps, not here); the clause gains
    the asking unit's delivery (P3REQ-12 part 2): the entry of a step of a
    story is removed also when the story is delivered, the one remover
    reading ``decisions.story_done``."""
    from ..project import main_checkout
    from .gitrun import git
    from .spikes import spikes_list, unit_of, worktree_rel
    from .store import safe_segment

    root = Path(root_of(root))
    retain_days = _spike_retain_days(root)
    pruned = _prune_worktrees(root)
    removed = 0
    kept = 0
    details: list[str] = []
    try:
        entries = spikes_list(root, open_only=False, named_only=True)
        open_names = {
            str(item.get("name", "") or item.get("id", ""))
            for item in spikes_list(root, open_only=True, named_only=True)
        }
    except Exception:
        return _answer("spike_worktrees", "kept", "the spike ledger does not read")
    for entry in entries:
        name = str(entry.get("name", "") or entry.get("id", ""))
        if not name or name in open_names:
            continue
        asker = str(entry.get("asker", "") or "")
        want = unit_of(asker)
        story = want.split("/", 1)[1] if want.startswith("story/") else ""
        recorded = parse_time(str(entry.get("recorded", "")))
        window_past = recorded > 0 and time.time() - recorded >= retain_days * _DAYS
        story_done = False
        if story:
            from .decisions import story_done

            story_done = story_done(root, story)
        if not window_past and not story_done:
            continue
        rel = worktree_rel(name)
        path = root / rel
        if not path.is_dir():
            continue
        holder = main_checkout(path)
        if holder is None and not (path / ".git").exists():
            # no ledger entry carries a tree to prove against, so a spike's
            # killed removal is kept with the hand remedy (WR-status-C1-1)
            if _finished_killed_removal(root, path, details, name, pruned, ""):
                removed += 1
                continue
            kept += 1
            continue
        if holder is None or holder.resolve() != root.resolve():
            kept += 1
            details.append(f"{name}: the worktree hangs off another checkout")
            continue
        if holder.resolve() != root.resolve():
            kept += 1
            details.append(f"{name}: the worktree hangs off another checkout")
            continue
        try:
            git(root, "worktree", "remove", str(path))
        except Exception as exc:
            kept += 1
            details.append(f"{name}: git refused: {exc}; {_sandbox_sentence()}")
            continue
        removed += 1
        details.append(f"removed {safe_segment(name)}")
    return _finish("spike_worktrees", removed, kept, details)


# -------------------------------------------------------------------- runs ---


def repair_runs(root, obj: dict) -> dict:  # noqa: ARG001
    """Rename each removable old run's directory away and remove it. The
    directories are iterated, never a record id joined into a path: a name
    that is no safe segment, and a symlink, is skipped (finding
    WR-status-9). A kill between the rename and the removal leaves a
    ``.rm`` directory, which the ``tmp`` repair sweeps."""
    from .cycles import run_removable
    from . import runs as runs_store
    from .store import StoreRefused, safe_segment

    root = Path(root_of(root))
    days = _retain_runs_days(root)
    removed = 0
    kept = 0
    details: list[str] = []
    horizon = time.time() - days * _DAYS
    directory = runs_store.runs_dir(root)
    try:
        entries = sorted(directory.iterdir()) if directory.is_dir() else []
    except OSError:
        entries = []
    locked = {str(entry.get("run", "")) for entry in (obj.get("locks") or [])}
    for entry in entries:
        run_id = entry.name
        if entry.is_symlink() or not entry.is_dir():
            continue  # never follow a symlink out of the runs directory
        try:
            safe_segment(run_id)
        except StoreRefused:
            # an id that is no safe segment is kept, not a crash: the repair
            # still answers, exit 0 (finding WR-status-C1-2)
            kept += 1
            details.append(f"{run_id}: the id is no safe path segment")
            continue
        if run_id in locked:
            continue
        try:
            record = runs_store.run_read(root, run_id) or {}
        except Exception:
            record = {}
        ended = parse_time(str(record.get("ended", "")))
        if ended <= 0 or ended >= horizon:
            continue
        if run_removable(root, run_id) is None:
            continue
        parking = root / ".factory" / "local" / "tmp" / f"run-{run_id}.{_pid_safe()}.rm"
        try:
            parking.parent.mkdir(parents=True, exist_ok=True)
            entry.rename(parking)
            shutil.rmtree(parking)
        except OSError as exc:
            kept += 1
            details.append(f"{run_id}: {exc}")
            continue
        removed += 1
        details.append(f"removed {run_id}")
    return _finish("runs", removed, kept, details)


def _retain_runs_days(root: Path) -> int:
    from ..config import load

    try:
        config = load(root / ".factory" / "factory.toml")
        return int(config.get("state", "retain_runs_days"))
    except Exception:
        return 30


def _spike_retain_days(root: Path) -> int:
    """The spike retention window, the spike package's own configuration key
    beside the ledger's caps (WB-status-1): ``spikes.retain_days``. A
    configuration that cannot serve reads the key's default where it lives,
    the configuration's own table — never a retyped literal
    (WR-survey-upkeep-12)."""
    from ..config import SPECS, ConfigError, load

    try:
        config = load(root / ".factory" / "factory.toml")
        return int(config.get("spikes", "retain_days"))
    except (ConfigError, OSError):
        default, _kind = SPECS["spikes"]["retain_days"]
        return int(default)


def _pid_safe() -> str:
    return str(_pid()).replace("/", "_")


def _pid() -> int:
    import os

    return os.getpid()


# ------------------------------------------------------------ jobs, evidence ---


def repair_jobs(root, obj: dict) -> dict:  # noqa: ARG001
    """``jobs.prune`` as built: the job records and trees past retention."""
    from ..gates.jobs import prune

    try:
        removed_items = prune(root)
    except Exception as exc:
        return _answer("jobs", "failed", f"the prune raised: {exc}")
    if not removed_items:
        return _nothing("jobs")
    return _answer("jobs", "done", "; ".join(removed_items[:3]), len(removed_items))


def repair_evidence(root, obj: dict) -> dict:  # noqa: ARG001
    """Drop the evidence of a delivered subject; ``_base`` is never touched."""
    from .decisions import story_done
    from .gate_evidence import evidence_drop

    root = Path(root_of(root))
    directory = root / ".factory" / "local" / "evidence"
    if not directory.is_dir():
        return _nothing("evidence")
    removed = 0
    kept = 0
    details: list[str] = []
    for entry in sorted(directory.iterdir()):
        subject = entry.name
        if not entry.is_dir() or subject == "_base":
            continue
        if subject.startswith(".") or "/" in subject:
            continue
        if not story_done(root, subject):
            kept += 1
            continue
        try:
            evidence_drop(root, subject)
        except Exception as exc:
            kept += 1
            details.append(f"{subject}: {exc}")
            continue
        removed += 1
        details.append(f"dropped {subject}")
    return _finish("evidence", removed, kept, details)


# ----------------------------------------------------------------- tmp -----


def repair_tmp(root, obj: dict) -> dict:  # noqa: ARG001
    """A regular ``local/tmp/*.tmp`` file or a ``*.rm`` directory a day old
    is swept — the debris of a killed write or run removal."""
    root = Path(root_of(root))
    tmp_dir = root / ".factory" / "local" / "tmp"
    if not tmp_dir.is_dir():
        return _nothing("tmp")
    horizon = time.time() - _DAYS
    removed = 0
    details: list[str] = []
    for entry in sorted(tmp_dir.iterdir()):
        try:
            age = entry.stat().st_mtime
        except OSError:
            continue
        if age >= horizon:
            continue
        if entry.is_file() and entry.name.endswith(".tmp"):
            pass
        elif entry.is_dir() and entry.name.endswith(".rm"):
            pass
        else:
            continue
        try:
            if entry.is_dir():
                shutil.rmtree(entry)
            else:
                entry.unlink()
        except OSError as exc:
            details.append(f"{entry.name}: {exc}")
            continue
        removed += 1
        details.append(f"swept {entry.name}")
    return _finish("tmp", removed, 0, details)


# ------------------------------------------------------------ catalogue ---


def repair_catalogue(root, obj: dict) -> dict:  # noqa: ARG001
    """Rebuild an unsound catalogue cache: delete exactly
    ``.factory/local/index.json`` and rebuild it through ``catalogue.index``.
    A cache that parses is left alone — ``--fix`` rebuilds nothing on every
    run (finding WR-status-9)."""
    import json

    from .catalogue import index

    root = Path(root_of(root))
    cache = root / ".factory" / "local" / "index.json"
    try:
        stored = cache.read_text(encoding="utf-8") if cache.is_file() else None
    except UnicodeDecodeError:
        # bytes that are not UTF-8 are a cache that does not parse: it is
        # removed and rebuilt below (ORCH-818)
        stored = ""
    except OSError:
        stored = None
    if stored is None:
        return _nothing("catalogue")  # no cache: nothing to rebuild
    try:
        json.loads(stored)
        return _nothing("catalogue")  # the cache parses: sound, left alone
    except ValueError:
        pass
    try:
        cache.unlink(missing_ok=True)
        index(root)
    except Exception as exc:
        return _answer("catalogue", "failed", f"the rebuild raised: {exc}")
    return _answer("catalogue", "done", "rebuilt the catalogue cache", 1)


def _finish(repair_id: str, removed: int, kept: int, details: list[str]) -> dict:
    if kept and not removed:
        return _answer(repair_id, "kept", "; ".join(details[:3]), 0)
    if not details:
        return _nothing(repair_id)
    return _answer(repair_id, "done", "; ".join(details[:3]), removed)


def repair_hub_members(root, obj: dict) -> dict:  # noqa: ARG001
    """Clone each member of the hub whose state is ``missing`` from its
    entry's url (plan widen/wave-4/hub-state.md 3.9; 5.2: the clone, then
    the exclude lines). A clone that fails is kept, its cause named, and
    nothing is deleted — a partial directory is the person's to remove
    (5.1). Nothing with no hub, and nothing when every member is there."""
    base = root_of(root)
    from .status_hub import _in_service

    if not _in_service(base):
        return _nothing("hub_members")
    from .gitrun import GitError, git
    from . import hub as SH
    from .mount import ensure_excludes
    from .surveys.steps import config_of

    cloned = 0
    kept = 0
    details: list[str] = []
    for row in SH.members(base, config_of(base)):
        if row["state"] != "missing":
            continue
        if not row["url"]:
            kept += 1
            details.append(f"member {row['name']} names no url to clone from")
            continue
        try:
            # the url is one argv word after `--` (5.4, WR-hub-state-15): a
            # url that reads as an option is still a url
            git(base, "clone", "--", row["url"], row["path"], timeout=300)
        except GitError as exc:
            kept += 1
            detail = exc.stderr.strip() or str(exc)
            details.append(
                f"member {row['name']}: the clone of {row['url']} failed: {detail}"
            )
            continue
        cloned += 1
        details.append(f"cloned {row['name']} into {row['path']}")
    if cloned:
        try:
            ensure_excludes(base)
        except Exception as exc:  # a loud note, never silence (5.1)
            details.append(f"the exclude lines could not be written: {exc}")
    return _finish("hub_members", cloned, kept, details)


#: The ``--fix`` table, mount first; a mount that cannot be repaired leaves
#: the rest skipped (plan 5.2).
REPAIRS: tuple[Repair, ...] = (
    Repair("mount", repair_mount),
    Repair("lock", repair_lock),
    Repair("story_worktrees", repair_story_worktrees),
    Repair("spike_worktrees", repair_spike_worktrees),
    Repair("runs", repair_runs),
    Repair("jobs", repair_jobs),
    Repair("evidence", repair_evidence),
    Repair("tmp", repair_tmp),
    Repair("catalogue", repair_catalogue),
    Repair("hub_members", repair_hub_members),
)
