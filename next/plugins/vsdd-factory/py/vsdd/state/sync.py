"""The sync: the one way state leaves or enters a clone (command:sync,
table:sync-checks; plan team-sync 3.3).

One function, :func:`sync`, never raising, whose six steps run under the
locks of 5.2 (the whole sync under ``sync.lock``, the local steps under
``flush.lock``, no file lock across a network call) and whose every
outcome is a state of section 3.3's table. The preflight is its first
network call (D2); the mount moves only by a fast-forward that keeps an
agent's uncommitted file and refuses over one it would overwrite (5.3);
the push names the head it was built on and is judged by commits, never by
git's text (T-PUSH). While team use is off the sync is the state push of
topics/state-commits and nothing else.
"""

from __future__ import annotations

import os
import stat
import time
from collections import namedtuple
from contextlib import contextmanager
from importlib import import_module
from pathlib import Path

from ..config import ConfigError
from .gitrun import GitError, git
from .store import StoreBusy, StoreCorrupt, StoreRefused, locked, now, root_of

__all__ = ["hold", "opening", "remedy"]  # the facade lists only state-api names; the
# function itself is vsdd.state.sync.sync — the module is not named after a flat
# export (topics/state-api.md, which names the three flat names this adds).

#: The reasons a sync may take (plan team-sync 3.3). The first four flush
#: everything when no run but the caller's own is live; every other reason
#: flushes only the paths its caller names.
REASONS = (
    "survey", "checkpoint", "fix", "sync", "join", "settle", "claim",
    "mint", "open", "deliver", "decide",
)
_FULL_REASONS = frozenset(REASONS[:4])

#: The wait for ``sync.lock`` and every network call of a sync inside a
#: foreground command (T-FRESH); the job gets the job's numbers (3.6).
DEFAULT_BUDGET = 60.0
CALL_SECONDS = 30
JOB_BUDGET = 600.0

#: Lost races before ``busy`` (T-PUSH: five times at most).
MAX_ROUNDS = 5

#: The keys of ``factory.toml`` typed as paths or globs (spec
#: tables/config-keys.toml; the test tie reads that table): T-LOCAL's key
#: set. Their values must be relative and off the machine.
LOCAL_PATH_KEYS: tuple[str, ...] = (
    "paths.tests", "paths.harness", "paths.ci", "paths.repo_config",
    "paths.manifests", "paths.docs", "paths.source",
    "delivery.protected_paths", "caps.waived", "component.paths",
)


# ------------------------------------------------------------------ rows ---

#: One row of :data:`ROWS`: the moment it runs at (``early``, ``switch``,
#: ``local``, ``carried``) and the function — a ``"module:function"``
#: pointer resolved when the row runs, or the callable itself (plan
#: team-sync 3.3).
Row = namedtuple("Row", "kind, pointer")

ROWS = (
    # >>> sync rows
    # Shipped: the switch row. team-claims (4) adds its rows.
    Row("switch", "vsdd.state.sync:push_on"),
    Row("early", "vsdd.state.claims_sync:early"),
    Row("switch", "vsdd.state.claims_sync:switch_refusal"),
    Row("local", "vsdd.state.claims_sync:local"),
    Row("carried", "vsdd.state.claims_sync:carried"),
    # The settle sweep (T-SETTLE, D2 of widen/wave-5/team-records.md): a
    # finished sync takes every id it published out of the clone record's
    # list, wherever the sync ran.
    Row("finished", "vsdd.state.decisions:published_row"),
    # <<< sync rows
)


def _resolve(name: str, pointer):
    """The callable a row's pointer names: a dotted module path and the
    function, imported here so another unit's rows resolve the same as the
    shipped ones (finding WR-team-sync-9: the pointer is not bound to this
    module)."""
    module, _, function = str(pointer).partition(":")
    if not function:
        raise LookupError(f"row {name!r}: {pointer!r} is not module:function")
    return getattr(import_module(module), function)


def _rows(kind: str) -> list[tuple[str, object, object]]:
    """The rows of ``kind``: ``(name, pointer, callable)`` — :data:`ROWS`
    holds ``Row(kind, pointer)``, a ``"module:function"`` pair or a
    callable, and the pointer as written rides beside the resolution so a
    failure names the row as it was written (finding WR-team-sync-9).
    team-claims (4) appends its own rows under the same markers."""
    out: list[tuple[str, object, object]] = []
    for entry in ROWS:
        name, pointer = entry  # a Row, or the same pair as a plain tuple
        if name != kind:
            continue
        if callable(pointer):
            out.append((name, pointer, pointer))
            continue
        try:
            out.append((name, pointer, _resolve(name, pointer)))
        except (ImportError, AttributeError, LookupError, ValueError):
            # A pointer that does not resolve is a defect of the shipped
            # table, not a silence: the row is dropped loudly, and the next
            # sync that runs the kind answers ``failed`` naming the row.
            out.append((name, pointer, _BrokenRow(name, pointer)))
    return out


class _BrokenRow:
    """A row whose pointer does not resolve; calling it answers the
    failure that names it (plan 5.1: a raising row is ``failed`` naming
    the row)."""

    def __init__(self, name: str, pointer):
        self._name, self._pointer = name, pointer

    @property
    def row_pointer(self) -> str:
        return str(self._pointer)

    def __call__(self, *args, **kwargs):
        raise RuntimeError(f"the {self._name} row {self._pointer!r} does not resolve")


def _row_label(name: str, pointer, fn) -> str:
    """How a failure names the row: the ``module:function`` pointer as
    written, or the callable's own home when the row shipped one (finding
    WR-team-sync-9: the kind's word alone is no name — a raised message
    holds it too)."""
    written = str(pointer) if not callable(pointer) else ""
    if written:
        return written
    module = getattr(fn, "__module__", "") or "?"
    qual = getattr(fn, "__qualname__", "") or getattr(fn, "__name__", "") or "?"
    return f"{module}:{qual}"


# ---------------------------------------------------------- the messages ---

M_WHO = (
    "git has no identity for this clone: "
    'git config user.name "<name>" and git config user.email <email>'
)
M_NOREC = "team use is on and this clone has no record: run /vsdd-factory:status --fix"
M_CLAIMS = "team use is on and work claims are not built yet: no run starts on a team"


def _fresh(state: str, error: str) -> str:
    """M-FRESH (finding WR-team-sync-19: the remedy follows a ``. ``)."""
    detail = f": {error}" if error else ""
    return f"no run starts: the opening sync ended {state}{detail}. "


# -------------------------------------------------------------- results ----

_OK_STATES = frozenset({"synced", "off", "no_remote"})


def _result(
    state: str,
    *,
    remote: str = "",
    head: str = "",
    remote_head: str = "",
    built_on: str = "",
    error: str = "",
    pulled: int = 0,
    pushed: int = 0,
    aside=None,
    settled=None,
    lost=None,
    hand_edits=None,
    ok: bool | None = None,
) -> dict:
    """Every answer of :func:`sync`, with every key (plan team-sync 3.3).
    ``ok`` is true for ``synced`` — and for team-off's ``off`` and
    ``no_remote``, where the push did its work — and false otherwise.
    ``built_on`` is R0, the head the clone had built on when the outcome
    was judged (finding WR-team-sync-10: the rewritten remedy must name
    R0, never the remote's own head)."""
    if ok is None:
        ok = state in _OK_STATES
    return {
        "ok": bool(ok),
        "state": state,
        "remote": str(remote),
        "head": str(head),
        "remote_head": str(remote_head),
        "built_on": str(built_on),
        "error": str(error),
        "pulled": int(pulled),
        "pushed": int(pushed),
        "aside": list(aside or []),
        "settled": list(settled or []),
        "lost": list(lost or []),
        "hand_edits": list(hand_edits or []),
        "remedy": "",
        "at": now(),
    }


def result(state: str, **fields) -> dict:
    """The result builder's public name (finding WR-team-sync-18: callers
    imported the private ``_result``). The keys and the states are
    :func:`_result`'s."""
    return _result(state, **fields)


def _spent(spent_at: float) -> float:
    return time.monotonic() - spent_at


def _remaining(deadline: float) -> int:
    return max(int(deadline - time.monotonic()), 1)


# ----------------------------------------------------------- the row fns ---

def push_on(root, cfg) -> str:
    """The shipped ``switch`` row: a clone taking up team use is switching
    only when its own configuration says so — ``factory.toml`` carries
    ``team.enabled = true`` — and a refusal otherwise (plan team-sync 3.3,
    D1). The question reads :func:`team_on`, the one home (finding
    WR-team-sync-18: an inline copy read ``team.enabled`` here again).
    Answers ``""`` or the refusal."""
    if not team_on(cfg):
        return (
            "no clone record and team use off at the fetched factory.toml: "
            "set team.enabled = true and run /vsdd-factory:status --fix"
        )
    return ""


def _run_switch_rows(root, cfg) -> str:
    for _name, pointer, fn in _rows("switch"):
        try:
            text = fn(root, cfg)
        except Exception as exc:
            return f"the switch row {_row_label(_name, pointer, fn)} failed: {exc!r}"
        if text:
            return text
    return ""


def _run_early_rows(root, full: bool) -> tuple[bool, str]:
    """The ``early`` rows: ``(work_left, failure)`` — a row that answers
    true says work is left (no early ``synced``), a row that raises gives
    the failure text that names it (plan 5.1)."""
    for name, pointer, fn in _rows("early"):
        try:
            if fn(root, full):
                return True, ""
        except Exception as exc:
            return False, f"the early row {_row_label(name, pointer, fn)} failed: {exc!r}"
    return False, ""


def _run_local_rows(root, plan) -> str:
    for _name, pointer, fn in _rows("local"):
        try:
            fn(root, plan)
        except Exception as exc:
            return f"the local row {_row_label(_name, pointer, fn)} failed: {exc!r}"
    return ""


def _carried(path: str) -> bool:
    """Whether a ``carried`` row claims ``path`` — the combine leaves the
    path to the unit that claimed it (plan team-sync 3.3)."""
    for _name, _pointer, fn in _rows("carried"):
        try:
            if fn(path):
                return True
        except Exception:
            continue  # a raising carried row claims nothing
    return False


# ------------------------------------------------------------- helpers ----

def _cfg_of(root: Path):
    from ..config import load as load_config

    config = load_config(root / ".factory" / "factory.toml")
    data = getattr(config, "data", config)
    return data if isinstance(data, dict) else {}


def team_on(cfg: dict) -> bool:
    """Whether team use is on in the configuration mapping ``cfg`` (the
    one home of the question; finding WR-team-sync-18: four private
    duplicates stood in the sync's modules)."""
    team = (cfg.get("team") or {}) if isinstance(cfg, dict) else {}
    return bool(team.get("enabled"))


#: The private spelling the module's own code reads (kept for the callers
#: already built against it).
_team_on = team_on


def _mount_head(root: Path, run_git=git) -> str:
    try:
        return run_git(root / ".factory", "rev-parse", "--verify", "--quiet", "HEAD", check=False).strip()
    except GitError:
        return ""


def _contains(run_git, root: Path, inner: str, outer: str) -> bool:
    """Containment, answered by commits' one home (:func:`contains`,
    finding WR-team-sync-18: no duplicate of it here)."""
    from .commits import contains

    return contains(run_git, root, inner, outer)


def _merge_base(run_git, root: Path, one: str, other: str) -> str:
    """The merge base or ``""``, from commits' one home (:func:`merge_base`)."""
    from .commits import merge_base

    return merge_base(run_git, root, one, other)


def _authors_of(run_git, root: Path, span: str) -> tuple[list[str], int]:
    out = run_git(root, "log", "--format=%an", span)
    names: list[str] = []
    lines = [line.strip() for line in out.splitlines() if line.strip()]
    for name in lines:
        if name and name not in names:
            names.append(name)
    return names, len(lines)


def _fetched_config(root: Path, head: str):
    """The configuration at the fetched head, read from git without
    mounting. Answers the parsed configuration; ``None`` when the head
    holds no ``factory.toml`` and ``False`` when the file is there but
    does not load — the two refusals differ (D2; finding
    widen-team-sync-r3-C2-2: the caller read one 'does not load' for
    both, and its remedy looped). The floor's judgement rides on this
    file (D2): its loader refusal is the sync's ``refused``."""
    from ..config import ConfigError, loads

    try:
        text = git(root, "show", f"{head}:factory.toml")
    except GitError:
        return None
    try:
        loaded = getattr(loads(text), "data", None)
    except (ConfigError, ValueError, TypeError):
        return False
    return loaded if isinstance(loaded, dict) else False


def _fetched_load_reason(root: Path, head: str) -> str:
    """The loader's own reason the ``factory.toml`` at ``head`` does not
    load — ``""`` when the file is there and loads, or is absent (finding
    widen-team-sync-r4-C2-1: the refusal carries the loader's reason)."""
    from ..config import ConfigError, loads

    try:
        text = git(root, "show", f"{head}:factory.toml")
    except GitError:
        return ""
    try:
        loads(text)
    except (ConfigError, ValueError, TypeError) as exc:
        return str(exc)
    return ""


def _does_not_load_refusal(root: Path, listed: str, remote: str) -> str:
    """The refusal for a fetched ``factory.toml`` that does not load, for
    the clone with a record and for the record-less one: the remote's
    state branch, its head, the loader's own reason, and a remedy made
    there — never ``status --fix``, which runs this same arm and refuses
    again (finding widen-team-sync-r4-C2-1, the looping remedy)."""
    from .mount import STATE_BRANCH

    reason = _fetched_load_reason(root, listed)
    shown = f" ({reason})" if reason else ""
    return (
        f"the state branch {STATE_BRANCH} on {remote} at {listed[:12]} "
        f"holds a factory.toml that does not load{shown}: repair the file "
        "there, on a clone that holds it or on the branch by hand, then vsdd sync"
    )


def _record_or_none(root: Path) -> dict | None:
    from .clone import clone_read

    try:
        return clone_read(root)
    except StoreCorrupt:
        return None


_CORRUPT_REMEDY = (
    "remove '{path}', then run /vsdd-factory:status --fix"
)


def _record_text(root: Path) -> str:
    """The removal remedy a corrupt record's reader answers (5.1 row 1,
    finding WR-team-sync-15: M-NOREC alone loops — ``status --fix`` refuses
    while the unreadable file stands), ``""`` when the record reads or is
    simply absent."""
    from .clone import clone_read
    from .store import state_dir_of

    path = state_dir_of(root) / "local" / "clone.json"
    try:
        clone_read(root)
        return ""
    except StoreCorrupt as exc:
        return _CORRUPT_REMEDY.format(path=path) + f" (the record does not load: {exc})"
    except (OSError, ValueError, TypeError):
        return ""  # absent or unreadable for another reason: not the removal's case


def _fetched_floor_refused(fetched_cfg) -> str:
    """The preflight's plugin-floor rule applied to the configuration at the
    fetched head (D2, T-VERSION; finding WR-team-sync-7): the fetched
    ``team.min_plugin`` this plugin does not meet is a refusal naming both
    versions. ``""`` when the floor is met or none is set."""
    from .preflight import plugin_version, version_key

    team = (fetched_cfg.get("team") or {}) if isinstance(fetched_cfg, dict) else {}
    floor = str(team.get("min_plugin") or "")
    if not floor:
        return ""
    floor_key = version_key(floor)
    if floor_key is None:
        return (
            f"team.min_plugin at the fetched head is {floor!r}, not a version: "
            "correct it in the fetched factory.toml"
        )
    mine = plugin_version()
    mine_key = version_key(mine) if mine else None
    if mine_key is None or mine_key < floor_key:
        return (
            f"the fetched head wants plugin {floor} and this clone runs {mine or 'an unreadable version'}: "
            "upgrade the plugin, then run vsdd sync"
        )
    return ""


# ------------------------------------------------------------ the entry ----

def sync(
    root,
    reason: str = "sync",
    paths=(),
    *,
    run: str = "",
    budget: float = DEFAULT_BUDGET,
    call_seconds: int = CALL_SECONDS,
    label: str = "",
) -> dict:
    """Bring this clone's state and the remote's together (command:sync).
    Never raises: a surprise is ``failed`` with its ``repr``. ``label``:
    the person's name for this clone, written into a record made at this
    sync (finding WR-team-sync-15: the host name stood in for it)."""
    started = time.monotonic()
    try:
        return _sync(root, reason, paths, run=run, budget=budget, call_seconds=call_seconds,
                     started=started, label=label)
    except Exception as exc:  # a surprise is a state failure, never a raise
        return _result("failed", error=f"sync failed unexpectedly: {exc!r}")


def _sync(root, reason, paths, *, run: str, budget, call_seconds: int, started: float,
          label: str = "") -> dict:
    if reason not in REASONS:
        return _result("failed", error=f"sync reason {reason!r} is none of {REASONS}")
    root = root_of(root)
    # ``budget`` ``None``: the job's budget for every call, no whole-sync
    # deadline (plan team-sync 3.3; finding WR-team-sync-10).
    deadline = time.monotonic() + (float(budget) if budget is not None else 1.0e18)
    if budget is not None and _spent(started) >= budget:
        return _result("unreachable", error="the budget is spent")
    try:
        cfg = _cfg_of(root)
    except (ConfigError, OSError, ValueError, TypeError) as exc:
        return _result("failed", error=f"factory.toml does not load: {exc}")

    if not (_team_on(cfg) or reason == "join"):
        # Team use off: the state push of topics/state-commits, nothing
        # else of the above (command:sync, last paragraph) — unless the
        # reason is `join`, T-SOLO's join of a clone the team formed
        # around, which runs the team steps over the fetched
        # configuration and mounts it with the combine.
        from .commits import push as push_state

        answer = push_state(root, budget=budget if budget is not None else JOB_BUDGET)
        # A push that joined carries five person-facing fields of the inner
        # team sync's answer, handed on here to the answer a person reads:
        # pulled (what it pulled), hand_edits (what the incoming check
        # reported), aside (what it set aside), lost (the claims this clone
        # lost) and built_on (the head the clone had built on, which the
        # remedy of a rewritten answer reads). A push that did not join
        # carries none of the keys and the answer reads pulled 0, the three
        # lists empty and built_on empty, as before.
        out = _result(
            str(answer.get("state", "failed")),
            remote=str(answer.get("remote", "")),
            head=str(answer.get("head", "")),
            remote_head=str(answer.get("remote_head", "")),
            error=str(answer.get("error", "")),
            pushed=int(bool(answer.get("pushed"))),
            pulled=int(answer.get("pulled", 0)),
            aside=list(answer.get("aside", [])),
            lost=list(answer.get("lost", [])),
            hand_edits=list(answer.get("hand_edits", [])),
            built_on=str(answer.get("built_on", "")),
        )
        out["ok"] = bool(answer.get("ok"))
        out["remedy"] = remedy(out)
        return out

    try:
        from ..config import load as load_config

        config_object = load_config(root / ".factory" / "factory.toml")
        return _sync_under_lock(
            root, reason, paths, run=run, cfg=cfg, config_object=config_object,
            team_on=_team_on(cfg), deadline=deadline, started=started, budget=budget,
            call_seconds=call_seconds, label=label,
        )
    except StoreBusy:
        return _result("busy", error="another sync of this clone holds the lock; it does the work")


def push_step_words(state: str, detail: str, remote: str, built_on: str) -> str:
    """The push step's words for a missing and a rewritten result, one
    wording for every caller: the sync's own push and the mint's vain
    result both speak it (finding co-final-product-329-C2-1 part (e)) —
    the sentences the sync spoke, moved, not written anew."""
    from .mount import STATE_BRANCH

    if state == "missing":
        return (
            f"the push found the {STATE_BRANCH} branch of {remote} gone. "
            "To put it back, in your own terminal: "
            f"git -C .factory -c core.hooksPath=/dev/null push {remote} "
            f"refs/heads/{STATE_BRANCH}:refs/heads/{STATE_BRANCH}"
        )
    if state == "rewritten":
        return (
            f"{detail}: nothing was pushed. To put it back, in your own "
            "terminal: push the old head back with "
            f"git -C .factory -c core.hooksPath=/dev/null push {remote} "
            f"{built_on}:refs/heads/{STATE_BRANCH}"
        )
    return detail


def _sync_under_lock(root, reason, paths, *, run, cfg, config_object, team_on, deadline,
                     started, budget, call_seconds: int, label: str = ""):
    from .mount import STATE_BRANCH
    from .preflight import run as run_preflight

    def call_limit() -> int:
        """The seconds one network call may take (finding WR-team-sync-10:
        every call bounded by ``min(call_seconds, remaining)``; a ``None``
        budget reads the job's number per call)."""
        per_call = call_seconds if budget is not None else JOB_BUDGET
        return max(min(int(per_call), _remaining(deadline)), 1)

    lock_wait = _remaining(deadline) if budget is not None else int(JOB_BUDGET)
    with hold(root, wait=lock_wait):
        # Step 1, preflight: D2's first listing, and D1's record. The
        # non-remote lines are graded first (finding WR-team-sync-6: the
        # remote line graded first turned a refused upstream-state into an
        # unreachable whose remedy loops), and refused or unmeasured
        # refuses; then the remote line, `missing` refused and
        # `unmeasured` unreachable.
        try:
            report = run_preflight(root, config_object, network=True)
        except Exception as exc:
            return _finished(_result("failed", error=f"the preflight failed: {exc!r}"),
                             root=root)
        lines = {line["id"]: line for line in report.get("lines", ())}
        remote = str(report.get("remote", ""))
        listed = str(report.get("listed", ""))
        blocker = next(
            (line for line in report.get("lines", ())
             if line.get("id") != "remote" and line.get("status") not in ("ok", "not_asked")),
            None,
        )
        if blocker is not None:
            return _finished(_result(
                "refused", remote=remote, error=str(blocker.get("message", "")),
            ), root=root)
        # The note is computed above the anchor lines the team proof's
        # table quotes, so the three lines stand unbroken
        # (co-final-product-329-r2-C2-1).
        note = lines.get("remote", {}).get("message") or \
            f"{remote} holds no {STATE_BRANCH}"
        if lines.get("remote", {}).get("status") == "refused":
            return _finished(_result(
                "missing", remote=remote,
                error=(
                    f"{note}. To put it back, in your own terminal: "
                    f"git -C .factory -c core.hooksPath=/dev/null push {remote} "
                    f"refs/heads/{STATE_BRANCH}:refs/heads/{STATE_BRANCH}"
                ),
            ), root=root)
        if lines.get("remote", {}).get("status") == "unmeasured":
            return _finished(_result(
                "unreachable", remote=remote, error=lines["remote"]["message"]
            ), root=root)

        record = _record_or_none(root)
        if record is None:
            corrupt = _record_text(root)
            if corrupt:
                return _finished(_result("refused", remote=remote, error=corrupt), root=root)
        if record is None and listed:
            # The listed head is fetched before its configuration is read,
            # as step 3 fetches (finding widen-team-sync-r3-C2-2: the
            # preflight's listing is older than this clone's last fetch;
            # a `git show` of a head the clone never fetched answered
            # 'does not load' — an untrue refusal whose remedy looped).
            try:
                git(root, "fetch", remote,
                    f"+refs/heads/{STATE_BRANCH}:refs/remotes/{remote}/{STATE_BRANCH}",
                    timeout=call_limit())
            except GitError as exc:
                return _finished(_result("unreachable", remote=remote, error=str(exc)),
                                 root=root)
            fetched_cfg = _fetched_config(root, listed)
            if fetched_cfg is None:
                # The remedy is not status --fix: that runs this same path
                # and refuses again (finding widen-team-sync-r3-C2-2, the
                # looping remedy of the first text).
                return _finished(_result(
                    "refused", remote=remote,
                    error=f"the state branch {STATE_BRANCH} on {remote} at {listed[:12]} "
                          "holds no factory.toml: put it back there, then vsdd sync",
                ), root=root)
            if fetched_cfg is False:
                # The remedy is made there, never status --fix: that runs
                # this same path and refuses again (finding
                # widen-team-sync-r4-C2-1, the looping remedy of M_NOREC).
                return _finished(_result(
                    "refused", remote=remote,
                    error=_does_not_load_refusal(root, listed, remote),
                ), root=root)
            floor = _fetched_floor_refused(fetched_cfg)
            if floor:
                return _finished(_result("refused", remote=remote, error=floor), root=root)
            if not _team_on(fetched_cfg):
                # The switch rows read the mounted configuration: the intent
                # to switch is this clone's own (D1, the shipped push_on).
                refusal = _run_switch_rows(root, cfg)
                if refusal:
                    return _finished(_result("refused", remote=remote, error=refusal),
                                     root=root)
            record = _give_record(root, reason, fetched_cfg, listed, label=label)
            if isinstance(record, dict) and record.get("_state"):
                return _finished(_result(str(record["_state"]), remote=remote,
                                         error=str(record.get("error", ""))), root=root)
        if record is None:
            return _finished(_result("refused", remote=remote, error=M_NOREC), root=root)

        # Step 2, flush: full for the first four reasons when no other run
        # is live, partial otherwise (command:sync step 2).
        flush_paths = None
        full = reason in _FULL_REASONS and _no_live_run_but(root, run)
        if not full:
            flush_paths = tuple(paths)
        flush_answer = _flush(root, reason, run=run, paths=flush_paths, cfg=cfg)
        if flush_answer["state"] in ("busy",):
            return _finished(_result("busy", remote=remote, error=flush_answer["error"]),
                             root=root)
        if flush_answer["state"] in ("failed", "partial"):
            return _finished(_result(
                "refused", remote=remote, error=flush_answer["error"] or "the flush was refused"
            ), root=root)
        head = _mount_head(root)
        if not head:
            return _finished(_result("failed", remote=remote, error="the state branch has no commit yet"),
                             root=root)

        seen_head = str(record.get("sync", {}).get("remote_head", ""))
        rounds = 0
        while True:
            rounds += 1
            if _spent(started) >= (budget if budget is not None else float("inf")):
                return _finished(_result("unreachable", remote=remote, head=head,
                                         error="the budget is spent"), root=root)
            # Step 3, fetch: D3's early synced, else fetch and T-HISTORY.
            if rounds > 1:
                from .commits import remote_head as list_remote_head

                try:
                    listed = list_remote_head(root, remote, STATE_BRANCH,
                                              timeout=call_limit()) or ""
                except GitError as exc:
                    return _finished(_result("unreachable", remote=remote, head=head,
                                             error=str(exc)), root=root)
            unknown = list(record.get("sync", {}).get("unknown") or ())
            early = _run_early_rows(root, full)
            if early[1]:
                return _finished(_result("failed", remote=remote, head=head, error=early[1]),
                                 root=root)
            if (
                rounds == 1
                and listed
                and seen_head
                and listed == seen_head
                and head == seen_head
                and not unknown
                and not early[0]
            ):
                return _finished(_result(
                    "synced", remote=remote, head=head, remote_head=seen_head,
                ), root=root)
            try:
                git(root, "fetch", remote,
                    f"+refs/heads/{STATE_BRANCH}:refs/remotes/{remote}/{STATE_BRANCH}",
                    timeout=call_limit())
            except GitError as exc:
                return _finished(_result("unreachable", remote=remote, head=head, error=str(exc)),
                                 root=root)
            if not listed:
                from .commits import remote_head as list_remote_head

                try:
                    listed = list_remote_head(root, remote, STATE_BRANCH,
                                              timeout=call_limit()) or ""
                except GitError as exc:
                    return _finished(_result("unreachable", remote=remote, head=head, error=str(exc)),
                                     root=root)
            if not listed:
                return _finished(_result(
                    "missing", remote=remote, head=head,
                    error=(
                        f"{remote} has no {STATE_BRANCH} branch. To put it back, "
                        "in your own terminal: "
                        f"git -C .factory -c core.hooksPath=/dev/null push {remote} "
                        f"refs/heads/{STATE_BRANCH}:refs/heads/{STATE_BRANCH}"
                    ),
                ), root=root)
            fetched_cfg = _fetched_config(root, listed)
            if fetched_cfg is None:
                # Which of the two causes it is, named (finding
                # widen-team-sync-r4-C2-1): the head holds no factory.toml.
                return _finished(_result(
                    "refused", remote=remote, head=head,
                    error=f"the state branch {STATE_BRANCH} on {remote} at {listed[:12]} "
                          "holds no factory.toml: put it back there, then vsdd sync",
                ), root=root)
            if fetched_cfg is False:
                # Does not load — the floor's judgement stands in its own
                # refusal below, never folded into this one.
                return _finished(_result(
                    "refused", remote=remote, head=head,
                    error=_does_not_load_refusal(root, listed, remote),
                ), root=root)
            floor = _fetched_floor_refused(fetched_cfg)
            if floor:
                # The record names the floor version, never the whole
                # configuration (finding WR-team-sync-C1-5: the dict's repr
                # stood in the record and on status).
                _write_newer_plugin(
                    root,
                    str((fetched_cfg.get("team") or {}).get("min_plugin") or ""),
                )
                return _finished(_result(
                    "refused", remote=remote, head=head, remote_head=listed, error=floor,
                ), root=root)
            if seen_head and not _contains(git, root, seen_head, listed) \
                    and _contains(git, root, seen_head, head):
                # The commits this clone built on and the remote lost are
                # those in R0 that the fetched head lacks — over
                # listed..R0, never the other way (finding
                # WR-team-sync-10: the old span answered "lost 0 commits
                # ... unknown authors" over a rewound remote).
                names, count = _authors_of(git, root, f"{listed}..{seen_head}")
                return _finished(_result(
                    "rewritten", remote=remote, head=head, remote_head=listed,
                    built_on=seen_head,
                    error=(
                        f"the state branch on {remote} lost {count} commits this clone "
                        "built on; nothing was combined or pushed. To put it "
                        "back, in your own terminal: push the old head back with "
                        f"git -C .factory -c core.hooksPath=/dev/null push {remote} "
                        f"{seen_head}:refs/heads/{STATE_BRANCH}, or move the mount onto "
                        f"the remote's history, which drops the lost commits "
                        f"(by {', '.join(names) or 'unknown authors'}): "
                        f"git -C .factory reset --hard "
                        f"refs/remotes/{remote}/{STATE_BRANCH}"
                    ),
                ), root=root)

            # Step 4, local, under flush.lock: what arrived, the combine,
            # the fast-forward, then the record's remote_head (T-HISTORY).
            local_answer = _local(
                root, cfg, record, remote, listed, head,
                deadline=deadline, full=full, run=run, call_limit=call_limit,
            )
            if local_answer["state"] not in ("ok",):
                return _finished(local_answer, root=root)
            head = str(local_answer.get("head", head))
            seen_head = str(local_answer.get("remote_head", listed))

            # The fetch's listing told the mount fast-forwarded onto the
            # fetched head with nothing of ours to publish: the remote
            # already holds it, no push (finding WR-team-sync-2, the
            # only-theirs-ahead case answers here, `pulled` counted).
            if local_answer.get("forwarded"):
                return _finished(_result(
                    "synced", remote=remote, head=head, remote_head=listed,
                    pulled=int(local_answer.get("pulled", 0)),
                    aside=local_answer.get("aside", []),
                    settled=local_answer.get("settled", []),
                    hand_edits=local_answer.get("hand_edits", []),
                    lost=local_answer.get("lost", []),
                ), root=root)

            # Step 5, push, judged by commits (T-PUSH). The head we built
            # on is named in the lease and has to be an ancestor of what
            # we push (5.3: contains(R0, commit)); anything else is a
            # surprise, never a push.
            if seen_head and not _contains(git, root, seen_head, head):
                return _finished(_result(
                    "failed", remote=remote, head=head, remote_head=seen_head,
                    error=(
                        f"the mount's head {head[:12]} does not descend from "
                        f"{seen_head[:12]}, the head the record names: the push is refused"
                    ),
                ), root=root)
            # the lease names the head the local step measured (the fresh
            # listing; the record's head where the mount took the fetched
            # work) — the push adds to that head or does nothing (T-PUSH)
            built_on = str(local_answer.get("lease_head") or seen_head)
            local_check = _local_paths_of(root, head)
            if local_check:
                return _finished(_result(
                    "refused", remote=remote, head=head, remote_head=seen_head,
                    error=f"T-LOCAL: {local_check}",
                ), root=root)
            travel = _travelled_paths(root, head)
            if travel:
                return _finished(_result(
                    "refused", remote=remote, head=head, remote_head=seen_head,
                    error=f"T-LOCAL: {travel}",
                ), root=root)
            # ORCH-936, the push judge: no commit of the span this push
            # would add may turn a state path into a symbolic link. An
            # earlier whole flush (`vsdd status --fix`, the compaction
            # flush, the survey's flushes, a settlement's flush) can have
            # committed one where this sync's own pre-judge never ran; the
            # remote would take the link's text — an absolute path of this
            # machine — as the record's blob, and every clone that took it
            # would hold a link in a record's place. Judged on the tree
            # entries of built_on..head, before the push; fails closed.
            try:
                span_links = _span_links(root, built_on, head)
            except GitError as exc:
                return _finished(_result(
                    "refused", remote=remote, head=head, remote_head=seen_head,
                    error=(
                        "the commits to push could not be judged "
                        f"({exc}); nothing was pushed"
                    ),
                ), root=root)
            if span_links:
                return _finished(_result(
                    "refused", remote=remote, head=head, remote_head=seen_head,
                    built_on=built_on,
                    error=_PUSH_REFUSAL.format(
                        path=span_links[0], built_on=built_on[:12],
                    ),
                ), root=root)
            from .sync_push import push_commit

            answer = push_commit(
                root, head, built_on=built_on, remote=remote,
                timeout=call_limit(),
            )
            verdict = answer["verdict"]
            if verdict == "accepted":
                seen_head = head
                # The accepted push is one of the two moments R0 moves
                # (finding WR-team-sync-C1-1): the remote measurably holds
                # the pushed head, so the record names it now.
                _record_outcome(root, None, "", head, "", only_head=True)
                # Step 6, outcome: the mount's head must be the pushed
                # commit (plan 5.2); anything else goes round once more.
                if _mount_head(root) != head and rounds < MAX_ROUNDS:
                    continue
                return _finished(_result(
                    "synced", remote=remote, head=head, remote_head=seen_head,
                    pulled=int(local_answer.get("pulled", 0)), pushed=1,
                    aside=local_answer.get("aside", []),
                    settled=local_answer.get("settled", []),
                    hand_edits=local_answer.get("hand_edits", []),
                    lost=local_answer.get("lost", []),
                ), root=root)
            if verdict == "lost_race" and rounds < MAX_ROUNDS:
                continue  # back to the listing, with R0 as it was (fact 20)
            if verdict == "lost_race":
                return _finished(_result(
                    "busy", remote=remote, head=head, remote_head=answer.get("remote_head", ""),
                    error=f"five pushes in a row lost to other clones; last: {answer.get('error', '')}",
                ), root=root)
            if verdict == "unknown":
                _record_unknown(root, head)
                return _finished(_result(
                    "unpushed", remote=remote, head=head,
                    remote_head=answer.get("remote_head", ""),
                    error=answer.get("error", "the push got no answer"),
                ), root=root)
            state = verdict if verdict in ("missing", "rewritten") else "refused"
            detail = str(answer.get("error", "the remote did not take the push"))
            spoken = push_step_words(state, detail, remote, built_on)
            if state == "rewritten":
                # The rewritten result carries built_on (R0), so the carrier
                # and the remedy name the same commit
                # (co-final-product-329-r2-C2-2).
                return _finished(_result(
                    state, remote=remote, head=head, built_on=built_on,
                    remote_head=str(answer.get("remote_head", "")),
                    error=spoken,
                ), root=root)
            return _finished(_result(
                state, remote=remote, head=head,
                remote_head=str(answer.get("remote_head", "")),
                error=spoken,
            ), root=root)


def _finished(result: dict, *, root=None) -> dict:
    """The remedy, then the record: the first seven rows of the state
    table are written to the clone record, whatever the push made of the
    remote (3.3; finding WR-team-sync-3: only the accepted push wrote).
    Only ``state``, ``at``, ``error``, ``remote`` and ``ahead`` move here
    (finding WR-team-sync-C1-1: the answer's ``remote_head`` names a head
    the mount does not hold for rewritten, diverged, blocked, the
    refusals, busy and unpushed — the record's R0 moves only in the local
    step, after the fast-forward and after an accepted push). The
    unknown list moves only with the settlement's residue (finding
    WR-team-sync-C1-2: the answer's ``lost`` is always empty, and a
    written outcome used to empty ``sync.unknown`` beneath it)."""
    result["remedy"] = remedy(result)
    if root is not None:
        state = str(result.get("state", ""))
        if state in _WRITTEN_STATES:
            _record_outcome(
                root,
                state,
                str(result.get("head", "")),
                "",
                str(result.get("error", "")),
                remote=str(result.get("remote", "")),
                at=result.get("at"),
            )
    _run_finished_rows(root, result)
    return result


def _run_finished_rows(root, result: dict) -> None:
    """The ``finished`` rows, run by :func:`_finished` when it was given a
    root — where every sync ends (D2 of widen/wave-5/team-records.md). A
    raising row is the sync's failure, named: the result answers
    ``failed`` with the row's pointer, and the ids stay listed (5.1)."""
    if root is None:
        return
    for name, pointer, fn in _rows("finished"):
        try:
            fn(root, result)
        except Exception as exc:
            # The answer is rebuilt whole (WR-team-records-4): a raising row
            # is a failed sync, so ``ok`` is false and the remedy answers
            # the failure, not the state the sync had reached.
            rebuilt = _result(
                "failed",
                remote=str(result.get("remote", "")),
                head=str(result.get("head", "")),
                remote_head=str(result.get("remote_head", "")),
                built_on=str(result.get("built_on", "")),
                error=f"the finished row {_row_label(name, pointer, fn)} failed: {exc!r}",
                pulled=int(result.get("pulled") or 0),
                pushed=int(result.get("pushed") or 0),
                aside=result.get("aside") or (),
                settled=result.get("settled") or (),
                lost=result.get("lost") or (),
                hand_edits=result.get("hand_edits") or (),
            )
            rebuilt["remedy"] = remedy(rebuilt)
            rebuilt["at"] = result.get("at") or rebuilt["at"]
            result.clear()
            result.update(rebuilt)
            return


#: The states of the state table's first seven rows, written to the clone
#: record (plan team-sync 3.3).
_WRITTEN_STATES = frozenset({
    "synced", "unpushed", "unreachable", "missing", "rewritten", "diverged",
    "blocked", "refused", "busy",
})


def _no_live_run_but(root: Path, run: str) -> bool:
    """No lock entry that is not stale names a run other than ``run``."""
    from .locks import lock_entries, lock_is_stale
    from .store import StoreCorrupt

    try:
        entries = lock_entries(root)
    except StoreCorrupt:
        return True
    for entry in entries:
        other = str(entry.get("run", "") or "")
        if other and other != run and not lock_is_stale(root, entry):
            return False
    return True


#: The refusal a symbolic link standing in a state file's place takes
#: (ORCH-936): the road of a record that does not parse — the sync is
#: ``refused``, nothing of the link is committed, and the line names the
#: file and a remedy a person can act on. It is also the answer's remedy:
#: for ``refused`` the remedy is the error. Kept inside the status's
#: remedy column: the clone record cuts an error at 200 characters
#: (``status_team._ERROR_CHARS``), so the reason and the whole remedy
#: come FIRST and the path LAST — the cut can then shorten only the path,
#: which ``vsdd sync`` itself printed whole (finding
#: co-final-product-118-C2-1; ORCH-1032). The way-out words are conditional
#: because a link can stand where no record ever stood, and a clone whose
#: HEAD already holds the link has nothing to restore from ``HEAD``: the
#: record is restored from git only if a record stood there.
_LINK_REFUSAL = (
    "a symbolic link stands in a state file's place; nothing of it is "
    "committed. Remove it; if a record stood there, restore it from git, "
    "then vsdd sync: {path}"
)

#: The push's refusal (ORCH-936, the push judge): the span this push would
#: add holds a commit that made a state path a symbolic link — an earlier
#: whole flush may have committed it; the remote would take the link's
#: text, an absolute path of this machine, as the record's blob. Same
#: 200-character discipline, the reason and the whole remedy first and the
#: path last (co-final-product-118-C2-1), so the status's cut can shorten
#: only the path: the head is named for the undo before it. The record's
#: good text survives in git — after the ``reset --soft`` HEAD holds it
#: again, and so does the remote's copy
#: ``refs/remotes/<remote>/<state branch>:<path>`` — and at
#: ``<built_on>:<path>``; the page of the sync (command:sync) spells that
#: restore out.
_PUSH_REFUSAL = (
    "A link in a record's place; push refused. Your own terminal: "
    "git -C .factory reset --soft {built_on}, remove the link, "
    "restore the record from git, vsdd sync: {path}"
)


def _changed_links(root: Path, paths=None) -> list[str]:
    """The changed state files that are symbolic links (ORCH-936), judged
    on the entry itself with ``lstat`` — the link is never followed, read
    or written through. The same lister of changed state files a flush
    reads (:func:`artifacts.changed_paths`), narrowed the way a partial
    flush's own paths are narrowed (:func:`commits._in_paths`)."""
    from .artifacts import changed_paths
    from .commits import _in_paths

    base = root / ".factory"
    try:
        changed = changed_paths(root)
    except GitError:
        return []
    if paths is not None:
        changed = _in_paths(changed, tuple(paths))
    links: list[str] = []
    for full in changed:
        state_rel = full[len(".factory/"):] if full.startswith(".factory/") else full
        try:
            if stat.S_ISLNK(os.lstat(base / state_rel).st_mode):
                links.append(state_rel)
        except OSError:
            continue  # gone between the listing and the judging: no link there
    return links


def _arriving_links(root: Path, base: str, listed: str) -> list[str]:
    """The state paths the arriving span ``base..listed`` holds as symbolic
    links (mode ``120000``), judged on the tree entry's mode, never through
    a read of the content (ORCH-936: an arriving link is not taken, and
    nothing of it is written into the state directory). Raises GitError —
    the local step refuses the arrival then, and takes nothing (C1-1: a
    GitError is never read as a tree clean of links)."""
    span = f"{base}..{listed}" if base else listed
    raw = git(root, "diff-tree", "-r", "--no-renames", "-z", span)
    records = raw.split("\0")
    links: list[str] = []
    index = 0
    while index < len(records) - 1:
        meta, path = records[index], records[index + 1]
        index += 2
        if not meta.startswith(":") or not path:
            continue
        modes = meta[1:].split(" ")
        if len(modes) >= 2 and modes[1] == "120000":
            links.append(path)
    return links


def _span_links(root: Path, base: str, head: str) -> list[str]:
    """The state paths a commit of the span ``base..head`` made into a
    symbolic link — any entry whose new mode is ``120000`` (ORCH-936, the
    push judge). Judged on the tree entries, never through a read of the
    content: the link is not followed. ``--format=%H`` keeps the commit
    headers to one bare sha each, so no message line can masquerade as a
    raw entry in the ``-z`` stream; a record that does not start with
    ``:`` is a header, skipped. Fails closed on GitError."""
    span = f"{base}..{head}" if base else head
    raw = git(root, "log", "--raw", "--no-renames", "-z", "--format=%H", span)
    records = raw.split("\0")
    links: list[str] = []
    index = 0
    while index < len(records):
        meta = records[index].strip()
        if not meta.startswith(":"):
            index += 1
            continue
        path = records[index + 1].strip() if index + 1 < len(records) else ""
        index += 2
        modes = meta[1:].split(" ")
        if path and len(modes) >= 2 and modes[1] == "120000":
            links.append(path)
    return links


def _flush(root: Path, reason: str, *, run: str, paths, cfg) -> dict:
    from .commits import flush

    # ORCH-936, the way out: a changed state file that is no regular file is
    # refused as one that does not parse is — the same refusal, the same
    # place in the answer, the same exit code and the same line of the
    # status; nothing of the link is committed, and the refusal names the
    # file. Judged before the flush stages anything, on the entry itself.
    # The link's committable neighbours are committed first (the road of a
    # record that does not parse: neighbours commit, the record does not),
    # so a record beside the link is not held hostage by it; the link
    # itself is never staged.
    links = _changed_links(root, paths)
    if links:
        name = links[0]
        neighbour = _commit_neighbours(root, reason, run=run, paths=paths, links=links)
        if neighbour is not None:
            return neighbour
        return {
            "ok": False,
            "state": "partial",
            "rejected": [{
                "path": ".factory/" + name,
                "problems": [
                    f"symbolic_link: {name} is a symbolic link, not a regular file",
                ],
            }],
            "error": _LINK_REFUSAL.format(path=name),
        }
    try:
        if paths is None:
            return flush(root, reason, run=run)
        return flush(root, reason, run=run, paths=paths)
    except StoreBusy:
        return {"state": "busy", "error": "another flush is running; it does the work"}
    except Exception as exc:  # never raise from the flush step
        return {"state": "failed", "error": f"the flush failed unexpectedly: {exc!r}"}


def _commit_neighbours(root: Path, reason: str, *, run: str, paths, links: list[str]):
    """The changed state files but the links, committed by their own flush
    (ORCH-936): a record beside a link commits as it would beside a record
    that does not parse, and only the link stays back. The neighbours'
    ``busy`` answer is the caller's to map, so it is returned whole; any
    other answer — faults among the neighbours — is carried by the link
    refusal that follows, and ``None`` says exactly that. The flush is
    called straight, with no handler around it: it never raises
    (PR4C-08 — ``StoreBusy``, ``GitError`` and any surprise come back as
    results), and the measure of co-final-product-118-C2-2 found the
    handler it replaced unreachable."""
    from .commits import flush

    committable = _neighbour_paths(root, paths, links)
    if not committable:
        return None
    answer = flush(root, reason, run=run, paths=committable)
    if answer.get("state") == "busy":
        return answer
    return None


def _neighbour_paths(root: Path, paths, links: list[str]) -> list[str]:
    """The set the flush itself would commit, without the links
    (ORCH-936), state-relative: the status's changes, deletions and a
    killed flush's staged work, narrowed by the caller's paths, with the
    leftovers row's create-only candidates put aside again (ORCH-182) —
    the same narrowing a whole flush reads them by. Empty when the set
    cannot be measured: the link refusal then stands alone."""
    from .artifacts import changed_paths
    from .commits import _deleted_paths, _in_paths, _staged_paths

    try:
        changed = changed_paths(root)
        changed = sorted(
            set(changed) | set(_deleted_paths(root)) | set(_staged_paths(root))
        )
        if paths is None:
            from .surveys.row_leftovers import candidates as leftovers_candidates
            from .surveys.row_leftovers import classified as leftovers_classified
            from .store import StoreError

            try:
                excluded = set(leftovers_candidates(root))
            except StoreError:
                excluded = set(leftovers_classified(root))
            if excluded:
                changed = [
                    rel for rel in changed if rel[len(".factory/"):] not in excluded
                ]
        else:
            changed = _in_paths(changed, tuple(paths))  # paths are state-relative
        dropped = {".factory/" + name for name in links}
        return [
            rel[len(".factory/"):] for rel in changed
            if rel not in dropped and rel.startswith(".factory/")
        ]
    except GitError:
        return []


def _give_record(root: Path, reason: str, fetched_cfg: dict, listed: str, *, label: str = ""):
    """D1's record for a clone with none: a switch when the fetched
    configuration has team use off, ``joined`` for the reason ``join``,
    ``remade`` for ``fix``, and M-NOREC — a refusal — for any other
    (plan team-sync 5.5 D1). The record's ``remote_head`` starts at the
    merge base of the mount's head and the fetched head (T-HISTORY); for a
    switch, what this clone last shared with the remote. ``label`` is the
    person's name for the clone; the host name stands in when it is empty
    (finding WR-team-sync-15)."""
    from .clone import clone_new, default_label

    mount_head = _mount_head(root)
    base = _merge_base(git, root, mount_head, listed) if mount_head else ""
    start = base or listed
    if _team_on(fetched_cfg):
        how = "joined" if reason == "join" else ("remade" if reason == "fix" else "")
    else:
        how = "switched"
    if how == "":
        return {"_state": "refused", "error": M_NOREC}
    try:
        return clone_new(root, how=how, label=label.strip() or default_label(),
                         remote_head=start)
    except StoreRefused as exc:
        return {"_state": "refused", "error": f"no clone record could be made: {exc}"}


def _claims_plan(root, full: bool, base: str, head: str, listed: str):
    """A combine plan seeded with the spans, for the branches of the local
    step where the combine itself does not run and the claims row still
    owes its reports (team-claims' hunk). Answers ``(plan, refusal)``."""
    from .sync_combine import Plan

    plan = Plan()
    plan.root = root
    plan.full = bool(full)
    plan.base = str(base or "")
    plan.ours = str(head or "")
    plan.theirs = str(listed or "")
    refusal = _run_local_rows(root, plan)
    return plan, refusal


def _inplace_claims_commit(root, plan, base_head: str, run: str):
    """The claims rows' tree mutations as one commit over ``base_head``'s
    own tree — a single parent, the head (finding WR-team-claims-2): a
    release or an in-flight taking rides the sync that proposed it. The
    caller merges the answer with ``--ff-only``."""
    from .commits import state_message
    from .sync_combine import build

    return build(
        root, plan, ours_head=base_head, theirs_head=base_head,
        message=state_message(root, "sync claims", run=run),
    )


def _theirs_claim_releasable(root, at: str, path: str, full: bool) -> bool:
    """Whether the claim file ``path`` names at the fetched head ``at`` is
    releasable — or absent there at all: the removal then stands over the
    fetched tree (T-RELEASE; finding WR-team-claims-2, parts 1 and 2)."""
    from .claims import is_claim
    from .claims_sync import claim_at, releasable

    if not is_claim(path):
        return False
    record = claim_at(root, at, path)
    if record is None:
        return True  # the fetched tree has no such claim: nothing is restored
    if not isinstance(record, dict) or record.get("unreadable"):
        return False  # a file that does not read is another holder's (5.4)
    return bool(releasable(record, full=full, root=root))


def _local(root: Path, cfg: dict, record: dict, remote: str, listed: str, head: str,
           *, deadline: float, full: bool, run: str = "", call_limit=None) -> dict:
    """Step 4 under ``flush.lock``: T-INCOMING's reports, the settlement of
    unknown pushes, T-COMBINE's decision, the aside files, the build, the
    fast-forward (5.3), and only then the record's ``remote_head``.
    Together with the entry writes of the local step, the entry writes are
    made here and not after the push (finding WR-team-sync-3: a refused
    push lost them)."""
    from .mount import STATE_BRANCH
    from .sync_combine import CombineFault, build, decide, incoming
    from .store import locked

    _ = cfg
    try:
        with locked(root, "flush.lock", wait=_remaining(deadline)):
            record = _record_or_none(root) or record
            seen_head = str(record.get("sync", {}).get("remote_head", ""))
            base = _merge_base(git, root, head, listed) if head else ""
            if head != listed and not base:
                return _result(
                    "refused", remote=remote, head=head, remote_head=listed,
                    error=(
                        f"the state branch on {remote} shares no history with this clone's; "
                        "nothing was combined. Run vsdd init --fresh, then put this "
                        "clone's state back, in your own terminal: "
                        f"git -C .factory -c core.hooksPath=/dev/null push "
                        f"{remote} refs/heads/{STATE_BRANCH}:refs/heads/{STATE_BRANCH}"
                    ),
                )
            # T-LOCAL at the arrival (T-INCOMING: a path under local/ in an
            # arriving commit is refused): judged once, on the tree that
            # arrived, and only where a tree arrived at all — base == listed
            # says the fetched head is this mount's own history already, and
            # this clone's own head is the push half's to judge. While that
            # tree tracks one, nothing of it is taken.
            arrived_local = (
                _travelled_paths(root, listed) if listed and base != listed else ""
            )
            if arrived_local:
                # The clause names THAT path's own last commit: the message
                # of _travelled_paths begins with the path it found, and
                # T-INCOMING promises the last commit that changed it and
                # its author (finding fix-sync-local-arrive-C2-1: the whole
                # folder's pathspec named another path's commit and author
                # whenever the arriving tree tracked two local/ paths).
                name = arrived_local.partition(" is tracked under ")[0]
                last_changed = ""
                try:
                    last_changed = git(
                        root, "log", "-1", "--format=%h %an", listed,
                        "--", f":(literal){name}",
                    ).strip()
                except GitError:
                    last_changed = ""
                who = ""
                if last_changed:
                    sha, _, author = last_changed.partition(" ")
                    who = f" (last changed in {sha} by {author})"
                return _result(
                    "refused", remote=remote, head=head, remote_head=listed,
                    error=(
                        f"T-LOCAL: on the state branch of {remote}, {arrived_local}{who}; "
                        "nothing that arrived was taken. Remove the path there with a "
                        "commit, then sync"
                    ),
                )
            # ORCH-936, the way in: an arriving entry whose mode is a link
            # is not taken — this clone's file stands as it is, whatever it
            # is, the answer names the path and says why, and nothing of
            # the arriving link is written into the state directory, not
            # even to be set aside. Judged on the tree entry's mode, before
            # any read of the content; a link this clone's head already
            # holds at that path is refused the same way (finding
            # co-final-product-118-C1-1: no arriving link is taken, however
            # the mount's own file stands). Fails closed: when the one git
            # call that reads the tree fails, the arrival is refused and
            # nothing of it is taken (C1-1).
            if listed and base != listed and head != listed:
                try:
                    arriving = _arriving_links(root, base, listed)
                except GitError as exc:
                    return _result(
                        "refused", remote=remote, head=head, remote_head=listed,
                        error=(
                            "the arriving entries could not be judged "
                            f"({exc}); nothing of the arrival was taken"
                        ),
                    )
            else:
                arriving = []
            if arriving:
                name = arriving[0]
                return _result(
                    "refused", remote=remote, head=head, remote_head=listed,
                    error=(
                        f"a symbolic link arrives from {remote}; nothing "
                        "taken. Put the record back in its place on the "
                        "state branch with a commit, then vsdd sync "
                        f"({name})"
                    ),
                )
            hand_edits: list[dict] = []
            judged = _judge_arrived(root, base, listed)
            if base and seen_head:
                reports = incoming(root, seen_head, listed, judged)
                hand_edits.extend(reports)
                for entry in reports:
                    if entry.get("kind") == "newer_plugin" and entry.get("version"):
                        _write_newer_plugin(root, entry["version"])
            elif judged:
                for problem in judged:
                    hand_edits.append(
                        {"kind": "fails_check", "path": problem.get("path", ""),
                         "commit": "", "author": "", "detail": "; ".join(problem["problems"])}
                    )
            settled, unknown = _settle_unknown(record, listed, root)
            ours_paths, theirs_paths = _both_listings(root, head, listed, base)
            aside_entries: list[dict] = []
            forwarded = False
            entries_done = False
            remote_advanced = listed
            lease_head = listed
            claim_losses: list = []
            if head == listed:
                # The two heads agree: nothing to combine — but the claims
                # rows still run here, and a release or in-flight taking
                # they propose rides this sync as one in-place commit
                # (finding WR-team-claims-2: a dead run's claim must go
                # even when the remote sits still).
                combined, pulled = listed, 0
                seeded, seeded_refusal = _claims_plan(root, full, base, head, listed)
                if seeded_refusal:
                    return _result("failed", remote=remote, head=head,
                                   remote_head=listed, error=seeded_refusal)
                claim_losses = list(seeded.lost)
                if seeded.stage or seeded.removals:
                    commit = _inplace_claims_commit(root, seeded, head, run)
                    if commit is None:
                        return _result("failed", remote=remote, head=head,
                                       remote_head=listed,
                                       error="the claims commit was not built")
                    blocked = _blocked_file(root, head, commit)
                    if blocked:
                        return _result(
                            "blocked", remote=remote, head=head, remote_head=listed,
                            error=(
                                f"the state directory holds an uncommitted file the "
                                f"fast-forward would overwrite: {blocked}; move or "
                                "commit it, then run vsdd sync"
                            ),
                        )
                    git(root / ".factory", "merge", "--ff-only", commit)
                    combined = commit
                    head = commit
            elif base == head:
                # Only the remote moved (finding WR-team-sync-2), or this
                # mount sits strictly behind it (finding ORCH-359): the
                # mount fast-forwards onto the fetched head, no commit is
                # built and its commits are the `pulled` count. A clone
                # that is only behind never builds a combine first, so a
                # pair that only syncs adds no commit to the state branch,
                # and a head an unlucky push left behind — its own commits
                # carrying no path — is never asked to fast-forward onto a
                # head it is no ancestor of: that case falls through to the
                # combine below, so the next sync recovers.
                # The claims row runs for its reports alone (team-claims'
                # hunk): a claim this clone held and lost, taken over by
                # another, is answered on this very sync (T-HOLD). Tree
                # mutations it proposes wait for a sync that combines.
                seeded = _claims_plan(root, full, base, head, listed)
                if seeded[1]:
                    return _result("failed", remote=remote, head=head,
                                   remote_head=listed, error=seeded[1])
                claim_losses = list(seeded[0].lost)
                entries_done = True
                entry_state, entry_error = _record_entries(root, aside_entries, settled, unknown)
                if entry_error:
                    return _result(
                        entry_state, remote=remote, head=head, remote_head=listed,
                        error=entry_error,
                    )
                blocked = _blocked_file(root, head, listed)
                if blocked:
                    return _result(
                        "blocked", remote=remote, head=head, remote_head=listed,
                        error=(
                            f"the state directory holds an uncommitted file the fast-forward "
                            f"would overwrite: {blocked}; move or commit it, then run vsdd sync"
                        ),
                    )
                git(root / ".factory", "merge", "--ff-only", listed)
                combined, pulled = listed, _count_between(root, base, listed)
                forwarded = True
                if seeded[0].stage or seeded[0].removals:
                    # The rows' releases and takings ride this sync too, one
                    # in-place commit over the fetched head (finding
                    # WR-team-claims-2): the mount takes it, the push
                    # publishes it.
                    commit = _inplace_claims_commit(root, seeded[0], listed, run)
                    if commit is None:
                        return _result("failed", remote=remote, head=combined,
                                       remote_head=listed,
                                       error="the claims commit was not built")
                    blocked = _blocked_file(root, combined, commit)
                    if blocked:
                        return _result(
                            "blocked", remote=remote, head=combined,
                            remote_head=listed,
                            error=(
                                f"the state directory holds an uncommitted file the "
                                f"fast-forward would overwrite: {blocked}; move or "
                                "commit it, then run vsdd sync"
                            ),
                        )
                    git(root / ".factory", "merge", "--ff-only", commit)
                    combined = commit
                    forwarded = False
            elif ours_paths and not theirs_paths and base == listed:
                # Only this clone moved and the remote sits at the base:
                # the push publishes the mount's head, no combine in between
                # (finding WR-team-sync-2). The record's remote head stays
                # where it was (T-HISTORY: the mount has not taken the
                # fetched work), and the push leases the freshly measured
                # head, so a remote that moved under it declines.
                combined, pulled = head, 0
                remote_advanced = seen_head or listed
                lease_head = listed
                # The claims rows run in this branch too: the takings and
                # releases they propose ride this sync's push as one
                # in-place commit over the mount's head (finding
                # WR-team-claims-2).
                seeded, seeded_refusal = _claims_plan(root, full, base, head, listed)
                if seeded_refusal:
                    return _result("failed", remote=remote, head=head,
                                   remote_head=listed, error=seeded_refusal)
                claim_losses = list(seeded.lost)
                if seeded.aside:
                    _write_aside_files(root, seeded, head, listed, aside_entries)
                    _restore_their_versions(root, seeded, listed)
                    entries_done = True
                    entry_state, entry_error = _record_entries(
                        root, aside_entries, settled, unknown)
                    if entry_error:
                        return _result(
                            entry_state, remote=remote, head=head,
                            remote_head=listed, aside=[e for e in aside_entries],
                            settled=settled, error=entry_error,
                        )
                if seeded.stage or seeded.removals:
                    commit = _inplace_claims_commit(root, seeded, head, run)
                    if commit is None:
                        return _result("failed", remote=remote, head=head,
                                       remote_head=listed,
                                       error="the claims commit was not built")
                    blocked = _blocked_file(root, head, commit)
                    if blocked:
                        return _result(
                            "blocked", remote=remote, head=head, remote_head=listed,
                            error=(
                                f"the state directory holds an uncommitted file the "
                                f"fast-forward would overwrite: {blocked}; move or "
                                "commit it, then run vsdd sync"
                            ),
                        )
                    git(root / ".factory", "merge", "--ff-only", commit)
                    combined = commit
            else:
                plan = decide(
                    root, ours_paths, theirs_paths,
                    ours_head=head, theirs_head=listed, base=base,
                )
                plan.full = full
                refusal = _run_local_rows(root, plan)
                claim_losses = list(plan.lost)
                if refusal:
                    return _result(
                        "failed", remote=remote, head=head, remote_head=listed,
                        error=refusal,
                    )
                theirs_set = {p for _status, p in theirs_paths}
                for path in list(plan.stage) + list(plan.removals):
                    if _carried(path):
                        # A carried path is the claiming unit's to reconcile:
                        # the fetched tree stands for it (plan 3.3) — except
                        # where the claims unit owns the path: a taking the
                        # rows staged with nothing fetched against it, or a
                        # removal whose fetched claim is releasable or
                        # already gone (finding WR-team-claims-2, parts 1
                        # and 2).
                        if path in plan.stage and path not in theirs_set:
                            continue
                        if path in plan.removals \
                                and _theirs_claim_releasable(root, listed, path, full):
                            continue
                        plan.stage.pop(path, None)
                        if path in plan.removals:
                            plan.removals.remove(path)
                        if path not in plan.take:
                            plan.take.append(path)
                if plan.conflicts:
                    names, count = _both_authors(root, head, listed, base)
                    first = plan.conflicts[0]
                    words = _conflict_words(first, root, base, head, listed)
                    return _result(
                        "diverged", remote=remote, head=head, remote_head=listed,
                        aside=[e for e in aside_entries],
                        hand_edits=hand_edits, settled=settled,
                        error=(
                            "The merge runs in your own terminal: "
                            f"a path both sides changed does not combine ({first['path']}): "
                            + (f"{words}: " if words else "")
                            + f"the mount's head {head[:12]} and the fetched head {listed[:12]} "
                            f"({count} commits by {', '.join(names) or 'unknown authors'}). "
                            f"Merge in .factory/ with git, then run vsdd sync"
                        ),
                    )
                _write_aside_files(root, plan, head, listed, aside_entries)
                entries_done = True
                # The record's new entries and the cap they cost are judged
                # before the mount moves: over cap is refused with nothing
                # moved (finding WR-team-sync-3, 5.1's r:cap).
                entry_state, entry_error = _record_entries(root, aside_entries, settled, unknown)
                if entry_error:
                    return _result(
                        entry_state, remote=remote, head=head, remote_head=listed,
                        aside=[e for e in aside_entries], settled=settled,
                        error=entry_error,
                    )
                pulled = len(plan.take) + len(plan.stage)
                if base == listed and not plan.stage and not plan.removals:
                    combined = head  # nothing to combine: the mount already holds it
                else:
                    message = (
                        f"factory: sync combines {listed[:12]} into {head[:12]}\n\n"
                        f"Run: {run or '-'}\n"
                        f"Clone: {_clone_id(record)}\n"
                        f"Plugin: {_plugin_id()}"
                    )
                    combined = build(
                        root, plan, ours_head=head, theirs_head=listed,
                        message=message,
                    )
                blocked = _blocked_file(root, head, combined)
                if blocked:
                    return _result(
                        "blocked", remote=remote, head=head, remote_head=listed,
                        error=(
                            f"the state directory holds an uncommitted file the fast-forward "
                            f"would overwrite: {blocked}; move or commit it, then run vsdd sync"
                        ),
                    )
                git(root / ".factory", "merge", "--ff-only", combined)
            # The mount holds the fetched work; the record's remote_head is
            # the fetched head, written here and never before (T-HISTORY).
            # Where no fast-forward ran, the entry writes ride here; where
            # one did, they went before it, with the cap judged (finding
            # WR-team-sync-3).
            _record_outcome(
                root, None, "", remote_advanced, "", only_head=True,
                aside_entries=None if entries_done else aside_entries,
                settled_entries=None if entries_done else settled,
                unknown_left=None if entries_done else unknown,
            )
            out = _result(
                "ok", remote=remote, head=combined, remote_head=remote_advanced,
                pulled=pulled, aside=aside_entries, settled=settled,
                hand_edits=hand_edits, ok=True,
                lost=list(unknown) + claim_losses,
            )
            out["forwarded"] = forwarded
            out["lease_head"] = lease_head
            return out
    except StoreBusy:
        return _result("busy", remote=remote, head=head, error="another flush is running; it does the work")
    except GitError as exc:
        from .commits import sandbox_cause

        cause = sandbox_cause(str(exc), getattr(exc, "stderr", ""))
        return _result("failed", remote=remote, head=head, error=cause or str(exc))
    except CombineFault as exc:
        # A faulted merge (git merge-file's exit 255) is failed with
        # nothing moved (plan 5.1; finding WR-team-sync-C1-3).
        return _result("failed", remote=remote, head=head, error=str(exc))
    except Exception as exc:
        return _result("failed", remote=remote, head=head, error=f"the combine failed unexpectedly: {exc!r}")


def _both_authors(root, head: str, listed: str, base: str) -> tuple[list[str], int]:
    """Both sides' authors and their commit count together (finding
    WR-team-sync-19: the diverged message named only the remote's side)."""
    ours_names, _ = _authors_of(git, root, f"{listed}..{head}") if head != listed else ([], 0)
    theirs_names, theirs_count = _authors_of(git, root, f"{base}..{listed}" if base else listed) if listed else ([], 0)
    names = list(ours_names)
    for name in theirs_names:
        if name not in names:
            names.append(name)
    return names, theirs_count


def _count_between(root, base: str, head: str) -> int:
    """The commits of ``base..head``, the remote's side for ``pulled``."""
    try:
        return int(git(root, "rev-list", "--count", f"{base}..{head}" if base else head))
    except (GitError, ValueError):
        return 0


def _write_newer_plugin(root, version: str) -> None:
    """The record's ``newer_plugin`` report (T-INCOMING, finding
    WR-team-sync-3: nothing wrote it): the newest plugin version a fetched
    commit or the fetched floor named, shown by status and the briefing."""
    from .clone import clone_update
    from .preflight import version_key

    def mutate(rec: dict) -> None:
        current = str(rec.get("newer_plugin", "") or "")
        mine = version_key(current) if current else None
        theirs = version_key(str(version))
        if not current or theirs is None or mine is None or theirs >= mine:
            rec["newer_plugin"] = str(version)

    try:
        clone_update(root, mutate)
    except (StoreRefused, StoreCorrupt):
        pass  # a report, never a refusal


def _travelled_paths(root: Path, head: str) -> str:
    """T-LOCAL's one judge, the push half's reading (finding WR-team-sync-16):
    a path under ``.factory/local/`` the pushed commit tracks never leaves
    the clone. Answers the message, ``""`` when the tree is clean of them.
    The push and the arrival call it by its own name
    ``_travelled_paths``; only ``cmd_init``'s join reads it through its
    public name :func:`tracked_local` (widen-hub-state-r2-C1-3)."""
    try:
        raw = git(root, "ls-tree", "-r", "--name-only", head)
    except GitError:
        return ""
    for path in raw.splitlines():
        name = path.strip()
        if name == "local" or name.startswith("local/"):
            return f"{name} is tracked under .factory/local/, which never leaves the clone"
    return ""


#: T-LOCAL's reading under its public name: one home; the push and the
#: arrival call it as ``_travelled_paths``, and ``cmd_init``'s join through
#: this public alias, the historical name staying for team-sync's landed
#: rows and tests.
tracked_local = _travelled_paths


def _both_listings(root, head: str, listed: str, base: str):
    from .sync_combine import changed_between

    ours = changed_between(root, base, head) if base else []
    theirs = changed_between(root, base, listed) if base else []
    return ours, theirs


def _judge_arrived(root: Path, base: str, listed: str) -> list[dict]:
    """What arrived judged as a flush judges a change (T-INCOMING: once,
    on the tree that arrived): each fetched record's parse, schema and
    cap."""
    import json

    problems: list[dict] = []

    span = f"{base}..{listed}" if base else listed
    try:
        raw = git(root, "diff-tree", "-r", "--no-renames", "--name-only", "-z", span)
    except GitError:
        return problems
    for path in (name for name in raw.split("\0") if name.startswith("cycles/")):
        try:
            text = git(root, "show", f"{listed}:{path}")
        except GitError:
            continue
        try:
            json.loads(text)
        except ValueError as exc:
            problems.append({"path": path, "commit": listed, "problems": [f"does not parse: {exc}"]})
    return problems


def _settle_unknown(record: dict, listed: str, root: Path) -> tuple[list[dict], list[str]]:
    """T-PUSH's settlement: each commit whose push got no answer is
    measured — the remote had taken it when this clone's head is contained
    in the fetched head. A settled entry names the paths of its commit the
    ``carried`` rows claim (finding WR-team-sync-9: ``carried`` was
    written empty without calling them). Answers ``(settled,
    unknown_left)``."""
    settled: list[dict] = []
    unknown: list[str] = []
    for entry in list((record.get("sync") or {}).get("unknown") or ()):
        commit = entry if isinstance(entry, str) else str(entry.get("commit", ""))
        if not commit:
            continue
        if _contains(git, root, commit, listed):
            settled.append(
                {"commit": commit, "carried": _carried_paths(root, commit),
                 "request": _request_of(entry), "accepted": True, "at": now()}
            )
        else:
            unknown.append(entry if not isinstance(entry, str) else
                           {"commit": entry, "request": ""})
    return settled, unknown


def _carried_paths(root: Path, commit: str) -> list[str]:
    """The paths ``commit`` changed that a ``carried`` row claims (finding
    WR-team-sync-9); ``[]`` when the commit's own listing cannot be read."""
    from .sync_combine import changed_between

    try:
        pairs = changed_between(root, f"{commit}^", commit)
    except GitError:
        return []
    return [path for _status, path in pairs if _carried(path)]


def _request_of(entry) -> str:
    if isinstance(entry, dict):
        return str(entry.get("request", ""))
    return ""


def _write_aside_files(root: Path, plan, ours_head: str, theirs_head: str, sink: list) -> None:
    """Each set-aside version saved under ``.factory/local/aside/``, in a
    folder named by both heads, a second run writing the same (5.2). The
    entry's ``kept`` is the file's path relative to the state directory
    (finding WR-team-sync-1: a ``relative_to`` chain that raised)."""
    from .store import state_dir_of

    state_dir = state_dir_of(root)
    folder = state_dir / "local" / "aside" / f"{ours_head[:12]}-{theirs_head[:12]}"
    for index, entry in enumerate(plan.aside):
        path = entry.get("path", "")
        try:
            text = git(root, "show", f"{ours_head}:{path}")
        except GitError:
            text = ""
        safe = path.replace("/", "_") or "unnamed"
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / f"{index:02d}-{safe}"
        target.write_text(text, encoding="utf-8", errors="surrogateescape")
        entry["kept"] = target.relative_to(state_dir).as_posix()
        # The reason the entry carries (WR-team-records-14): a set-aside
        # decision record is one a settlement stood first on, named so the
        # records status section can read it. It is a settlement only when
        # the set-aside version carries `settled` (WR-team-records-C1-2):
        # two clones that merely opened one decision set each other aside
        # too, and no settlement was made there. Every other record is a
        # change on both sides.
        import json

        from .status_records import qualified_of_path

        ours = None
        if qualified_of_path(str(path)) and text.strip():
            try:
                ours = json.loads(text)
            except ValueError:
                ours = None
        # The claims row's own reason stands (finding WR-team-claims-3); the
        # combine's default, and the decision's reason, are written only
        # where the path has none.
        entry["reason"] = entry.get("reason") or (
            "decision_settled_first"
            if isinstance(ours, dict) and "settled" in ours
            else "record_changed_on_both"
        )
        entry["theirs_by"] = entry.get("theirs_by") or entry.get("who", "the remote's")
        entry["at"] = now()
        sink.append(entry)
    plan.aside.clear()
    plan.aside.extend(sink)


def _restore_their_versions(root: Path, plan, theirs: str) -> None:
    """Each set-aside path yields in the tree the in-place commit builds:
    the fetched version stands and this clone's is kept in the aside file
    (finding WR-team-claims-3). A path the fetched tree holds is staged
    with its fetched blob; one this clone added is removed from the tree.
    Without it, the commit over the mount's own head would withhold
    nothing and the push would publish this clone's version under the
    other clone's claim. The read of the fetched blob is asked with its
    check, and git's own exit 1 is the fetched tree lacking the path — the
    removal goes on, as for a path this clone added — and an exit 0 with
    an empty output reads as ``lacks``; every other way the read ends
    without git's answer, another status, a death by a signal, a timeout,
    a git that cannot be started, an OSError, rises from here
    (ORCH-2517): the sync's standing handlers answer ``failed``, nothing
    is merged and nothing is pushed, and the next sync, git answering,
    sets the removal aside and puts the file back."""
    base = root / ".factory"
    for entry in plan.aside:
        path = str(entry.get("path", ""))
        if not path:
            continue
        # Only a read of git that answered reads the path out of the
        # set-asides: where git fails instead of answering, the failure
        # rises and nothing of this sync is published (ORCH-2517).
        try:
            blob = git(base, "rev-parse", "--verify", "--quiet",
                       f"{theirs}:{path}", check=True).strip()
        except GitError as err:
            if err.returncode == 1:
                blob = ""  # git's own answer: the fetched tree lacks the path
            else:
                raise
        if blob:
            plan.stage[path] = blob
        else:
            plan.remove(path)


def _blocked_file(root: Path, head: str, combined: str) -> str:
    """The first path of the mount's uncommitted or untracked work the
    fast-forward would overwrite (5.3, fact 7); ``""`` when none."""
    from .sync_combine import changed_between

    try:
        incoming_paths = {path for _status, path in changed_between(root, head, combined)}
    except GitError:
        return ""
    raw = git(root / ".factory", "status", "--porcelain=v1", "-z", "-uall")
    records = raw.split("\0")
    index = 0
    while index < len(records):
        record = records[index]
        index += 1
        if not record:
            continue
        name = record[3:]
        flag = record[:2]
        if flag[0] in ("R", "C") and index < len(records):
            index += 1
        if "D" in flag and "?" not in flag:
            continue
        if name and name in incoming_paths:
            return name
    return ""


def _local_paths_of(root: Path, head: str) -> str:
    """T-LOCAL's keys judged on the ``factory.toml`` that is being pushed:
    every path- or glob-typed key holds a relative path that does not
    start with ``~``. Answers the message, ``""`` when fine."""
    text = _fetched_text(root, head)
    if text is None:
        return ""
    try:
        import tomllib

        data = tomllib.loads(text)
    except (ValueError, TypeError):
        return ""
    for key in LOCAL_PATH_KEYS:
        parts = key.split(".")
        node = data
        for part in parts:
            if not isinstance(node, dict):
                node = None
                break
            node = node.get(part)
        values = node if isinstance(node, list) else ([] if node is None else [node])
        for value in values:
            if not isinstance(value, str):
                continue
            if value.startswith("~") or value.startswith("/") or (
                len(value) > 1 and value[1] == ":"
            ):
                return f"{key} holds {value!r}: a path key is relative to the project"
    return ""


def _fetched_text(root: Path, head: str) -> str | None:
    try:
        return git(root, "show", f"{head}:factory.toml")
    except GitError:
        return None


def _fresh_entries(existing, incoming, field: str) -> list:
    """The entries of ``incoming`` whose ``field`` (an aside's ``kept``, a
    settled entry's ``commit``) the record's list does not already hold
    (5.2: found by ``kept``, never doubled; finding WR-team-sync-C2-1:
    the whole-entry compare grew a second copy of the same ``kept`` on
    every later sync, because the entry's ``at`` is new each run)."""
    seen = {
        str(entry.get(field, "")) if isinstance(entry, dict) else str(entry)
        for entry in (existing or ())
    }
    return [
        entry for entry in (incoming or ())
        if (str(entry.get(field, "")) if isinstance(entry, dict) else str(entry))
        not in seen
    ]


def _record_entries(root: Path, aside_entries, settled, unknown) -> tuple[str, str]:
    """The sync's entry writes — aside, settled, the unknown residue — made
    before the fast-forward, so the record's cap is judged with the new
    entries while nothing has moved (finding WR-team-sync-3, 5.1's r:cap).
    Answers ``("", "")`` when written, else the outcome state and the
    error: ``refused`` with the pruning remedy over the cap, ``failed``
    with the schema's detail for a record that fails its schema, and
    ``refused`` with M-NOREC for a record that is gone (finding
    WR-team-sync-C2-2: one over-cap remedy served every refusal)."""
    from .clone import clone_update
    from .store import StoreCorrupt, StoreRefused

    def mutate(rec: dict) -> None:
        if aside_entries:
            rec.setdefault("aside", []).extend(
                _fresh_entries(rec.get("aside"), aside_entries, "kept")
            )
        if settled:
            rec.setdefault("settled", []).extend(
                _fresh_entries(rec.get("settled"), settled, "commit")
            )
        rec.setdefault("sync", {})["unknown"] = list(unknown)

    try:
        clone_update(root, mutate)
    except StoreRefused as exc:
        code = str(getattr(exc, "code", "") or "")
        if code == "schema_invalid":
            return "failed", str(exc)
        if code == "no_record":
            return "refused", M_NOREC
        return "refused", (
            "the clone record is over its cap: delete what you have dealt "
            "with under .factory/local/aside/, then vsdd status --fix "
            f"({exc})"
        )
    except StoreCorrupt:
        return "", ""  # a record that cannot be written does not unsync the clone
    return "", ""


def _record_outcome(
    root: Path,
    state: str | None,
    _head: str,
    remote_head: str,
    error: str,
    *,
    aside_entries=None,
    settled_entries=None,
    unknown_left=None,
    record=None,
    only_head: bool = False,
    remote: str = "",
    at: str | None = None,
) -> None:
    """Write the outcome to the clone record under ``flush.lock`` — step 6
    — through :func:`clone.clone_update`, whose pruning the cap asks for.
    The first seven rows write state, ``at``, the remote head, the cause,
    the remote's name and the ``ahead`` count (finding WR-team-sync-3);
    ``only_head`` advances the remote head alone. ``at`` is the answer's
    own clock read (finding widen-team-sync-r4-C1-1): the record holds the
    answer's ``at``, not a second read taken after the remedy, the flush
    lock and the record's read — on a whole-second clock the two reads
    could straddle a second boundary."""
    from .clone import clone_update
    from .mount import STATE_BRANCH

    def mutate(rec: dict) -> None:
        sync_view = rec.setdefault("sync", {})
        if remote_head:
            sync_view["remote_head"] = remote_head
        if unknown_left is not None:
            # The settlement's residue rides the local step's own write
            # (finding WR-team-sync-C1-2: only the settlement names it,
            # never the outcome rows).
            sync_view["unknown"] = list(unknown_left)
        if only_head:
            if aside_entries:
                rec.setdefault("aside", []).extend(
                    _fresh_entries(rec.get("aside"), aside_entries, "kept")
                )
            if settled_entries:
                rec.setdefault("settled", []).extend(
                    _fresh_entries(rec.get("settled"), settled_entries, "commit")
                )
            return
        if state is not None:
            sync_view["state"] = state
            sync_view["at"] = at if at is not None else now()
            if remote:
                sync_view["remote"] = remote
            sync_view["error"] = error
            sync_view["ahead"] = _ahead_count(
                root, _head, str(sync_view.get("remote", "")),
                str(sync_view.get("remote_head", "")), STATE_BRANCH,
            )
        if aside_entries:
            rec.setdefault("aside", []).extend(
                _fresh_entries(rec.get("aside"), aside_entries, "kept")
            )
        if settled_entries:
            rec.setdefault("settled", []).extend(
                _fresh_entries(rec.get("settled"), settled_entries, "commit")
            )

    _ = record
    try:
        clone_update(root, mutate)
    except (StoreRefused, StoreCorrupt):
        pass  # a record that cannot be written does not unsync the clone


def _ahead_count(root: Path, head: str, remote: str, remote_head: str, branch: str) -> int:
    """The state commits this clone holds that the remote has not taken
    (the schema's ``sync.ahead``); 0 when nothing separates the two."""
    if not head:
        return 0
    if remote_head and remote_head == head:
        return 0
    span = ""
    if remote_head:
        span = f"{remote_head}..{head}"
    elif remote:
        try:
            track = git(root, "rev-parse", "--verify", "--quiet",
                        f"refs/remotes/{remote}/{branch}", check=False).strip()
        except GitError:
            track = ""
        if track:
            span = f"{track}..{head}"
    if not span:
        return 0
    try:
        return max(int(git(root, "rev-list", "--count", span)), 0)
    except (GitError, ValueError):
        return 0


def _record_unknown(root: Path, commit: str) -> None:
    """T-PUSH's ``unknown``: the commit is written to the clone record and
    the next sync that reaches the remote settles it."""
    from .clone import clone_update

    def mutate(rec: dict) -> None:
        sync_view = rec.setdefault("sync", {})
        known = sync_view.setdefault("unknown", [])
        if not any(
            (entry.get("commit") == commit) if isinstance(entry, dict) else (entry == commit)
            for entry in known
        ):
            known.append({"commit": commit, "request": ""})

    try:
        clone_update(root, mutate)
    except (StoreRefused, StoreCorrupt):
        pass


#: The public name the claims' take records an unknown push by (finding
#: WR-team-claims-16: shared helpers carry public names).
record_unknown = _record_unknown


# ----------------------------------------------------- besides the sync ----

@contextmanager
def hold(root, *, wait: float):
    """``local/sync.lock``, re-entrant in a process through the store's
    lock: one sync of a clone at a time (command:sync step 1)."""
    with locked(root_of(root), "sync.lock", wait=wait):
        yield


def claims_built() -> bool:
    """Whether the work claims are built (D5): true when
    :mod:`vsdd.state.claims` — team-claims' module — is found. Until then
    no run starts on a team."""
    try:
        from . import claims  # noqa: F401 - the import is the question

        return True
    except ImportError:
        return False


def opening(root) -> str:
    """A survey's opening sync (T-FRESH): ``""`` with team use off, else a
    full sync whose non-``synced`` outcome is M-FRESH, then M-CLAIMS when
    the claims are not built. The text a survey row turns into
    :class:`~vsdd.state.surveys.Stop`."""
    root = root_of(root)
    try:
        cfg = _cfg_of(root)
    except (ConfigError, OSError, ValueError, TypeError):
        return ""
    if not _team_on(cfg):
        return ""
    result = sync(root, "survey", budget=DEFAULT_BUDGET)
    if result["state"] != "synced":
        text = _fresh(result["state"], result.get("error", ""))
        if result.get("remedy"):
            text += result["remedy"]
        return text
    if not claims_built():
        return M_CLAIMS
    return ""


def _clone_id(record: dict) -> str:
    return str((record or {}).get("id", ""))


def _plugin_id() -> str:
    from .preflight import plugin_version

    return plugin_version() or "-"


def stamp(root, cfg) -> str:
    """The flush's question, with team use on (plan team-sync 3.2): has
    git an identity (M-WHO) and this clone a record (M-NOREC)? ``""`` when
    the commit may be made; the message, when it may not. The identity line
    is read from :func:`preflight.run` with no network call — the one
    public reader (finding WR-team-sync-C1-2: the private reader was
    renamed in preflight, a file outside this unit's lines). A record that
    is there but does not read is the removal remedy (5.1 row 1, finding
    WR-team-sync-15: M-NOREC alone would loop ``status --fix``)."""
    from ..config import load as load_config
    from .preflight import run as run_preflight

    if not team_on(cfg):
        return ""
    try:
        config_object = load_config(root_of(root) / ".factory" / "factory.toml")
        report = run_preflight(root, config_object, network=False)
        identity_line = next(
            (one for one in report.get("lines", ()) if one.get("id") == "identity"), {}
        )
        if identity_line.get("status") == "refused":
            return M_WHO
    except (ConfigError, GitError, OSError, ValueError, TypeError):
        return M_WHO
    base = root_of(root)
    if _record_or_none(base) is None:
        corrupt = _record_text(base)
        return corrupt or M_NOREC
    return ""


def _conflict_words(conflict: dict, root, base: str, ours_head: str, theirs_head: str) -> str:
    """The first conflict's reason in words, where the reason is not a
    plain merge conflict (ORCH-873): for the configuration, that the two
    sides' edits merge into a file that does not load, with the loader's
    own reason as :func:`sync_combine._config_load_problem` returns it; for
    a record, that they merge into text that does not parse. ``""`` for a
    plain conflict, whose answer and remedy stay the base's, byte for
    byte."""
    reason = str(conflict.get("reason", ""))
    path = str(conflict.get("path", ""))
    if reason == "merged_factory_toml_does_not_load":
        problem = _recombined_load_problem(root, base, ours_head, theirs_head, path)
        return (f"the two sides' edits of {path} merge into a file that "
                f"does not load ({problem})")
    if reason == "merged_record_does_not_parse":
        return f"the two sides' edits of {path} merge into text that does not parse"
    return ""


def _recombined_load_problem(root, base: str, ours_head: str, theirs_head: str,
                             path: str) -> str:
    """The loader's reason for the merge the combine already made: the same
    three-way merge run again — the sides and the base are the commits the
    combine decided over, so the merged text and the reason are the ones
    that were judged (reading :func:`sync_combine._config_load_problem`,
    never a second loader)."""
    from .sync_combine import _config_load_problem, _merge_one_file

    try:
        merged = _merge_one_file(root, base, ours_head, theirs_head, path)
    except Exception:  # a fault here was no fault in the combine's own run
        return "the loader's reason was not measured"
    if merged is None:
        return "the loader's reason was not measured"
    return _config_load_problem(merged) or "the loader's reason was not measured"


def _aside_repair_path(error: str) -> str:
    """The path the diverged answer's reason words name ('the two sides'
    edits of <path> merge into ...'), ``""`` for a plain merge conflict."""
    marker = "the two sides' edits of "
    if marker not in error:
        return ""
    body = error.split(marker, 1)[1]
    end = body.find(" merge into")
    return body[:end] if end > 0 else ""


def remedy(result: dict) -> str:
    """What a person does about a sync outcome (command:sync, "Output and
    failure cases"); ``""`` for ``synced`` and the quiet team-off states."""
    state = str(result.get("state", ""))
    remote = str(result.get("remote", ""))
    from .mount import STATE_BRANCH

    if state in ("synced", "off", "no_remote", ""):
        return ""
    if state in ("unpushed", "busy", "unreachable"):
        return "vsdd sync"
    if state == "missing":
        return (
            f"git -C .factory -c core.hooksPath=/dev/null push {remote} "
            f"refs/heads/{STATE_BRANCH}:refs/heads/{STATE_BRANCH}"
        )
    if state == "rewritten":
        # R0, the head this clone built on and the remote lost — carried in
        # the result as ``built_on``, never the remote's own head (finding
        # WR-team-sync-10: the old remedy pushed the rewound remote's head
        # straight back).
        vanished = str(result.get("built_on", "")) or str(result.get("head", ""))
        if not vanished:
            # No commit is known to push back and none is guessed: a push
            # whose source is empty deletes the branch on the remote when
            # the line is typed (ORCH-2066). The sync measures the head.
            return "vsdd sync"
        return (
            f"git -C .factory -c core.hooksPath=/dev/null push {remote} {vanished}:refs/heads/{STATE_BRANCH}, "
            f"or git -C .factory reset --hard refs/remotes/{remote}/{STATE_BRANCH}; then vsdd sync"
        )
    if state == "diverged":
        named = _aside_repair_path(str(result.get("error", "")))
        if named:
            # The combine refused a merge git itself makes cleanly (ORCH-873):
            # the person's git merge succeeds, the merged file does not load
            # or parse, and the remedy says what follows the merge.
            return (f"git -C .factory merge refs/remotes/{remote}/{STATE_BRANCH}, "
                    f"then repair {named}, commit, then vsdd sync")
        return f"git -C .factory merge refs/remotes/{remote}/{STATE_BRANCH}, then vsdd sync"
    if state == "blocked":
        return str(result.get("error", ""))
    return str(result.get("error", ""))


# ----------------------------------------------------------------- job -----

def job_spec(root, *, session: str | None, label: str, settle: str = ""):
    """The job specification of ``vsdd sync`` (plan team-sync 3.6): command
    ``sync``, subject the state branch, no commit, work
    :func:`work`, the error shape of ``_result`` with ``failed``,
    ``self_collect`` — a finished sync is never served to a later call.
    ``settle`` names the decision to settle; the record's one path is
    resolved here and carried in the args (finding WR-team-sync-11: the
    decision id is no cycle id, and the old paths guessed it)."""
    from ..gates.jobs import JobSpec
    from .mount import STATE_BRANCH

    args: dict = {}
    if label:
        args["label"] = label
    if settle:
        args["settle"] = settle
        args["settle_path"] = _decision_record_path(root, settle)
    return JobSpec(
        command="sync",
        subject=f"settle:{settle}" if settle else STATE_BRANCH,
        commit="",
        work="vsdd.state.sync:work",
        args=args,
        error_shape=_result("failed"),
        session_id=session,
        self_collect=True,
    )


def _decision_record_path(root, decision_id: str) -> str:
    """The state-relative path of one decision's record, ``""`` when the
    id does not resolve here: the one path a settle job flushes. The shape
    and its one resolver live in the store's :func:`decisions.record_location`
    (WR-team-records-13); this is its read, not a second definition."""
    from .decisions import record_location

    return record_location(root_of(root), decision_id)[0]


def work(job) -> dict:
    """The job's work function: apply ``--label``, then the full sync with
    the job's budgets (plan team-sync 3.6). A settle job flushes the one
    path the job carries — the decision record's (finding WR-team-sync-11)."""
    root = getattr(job, "root", "")
    args = getattr(job, "args", {}) or {}
    label = str(args.get("label", "") or "")
    settle = str(args.get("settle", "") or "")
    if label:
        _apply_label(root, label)
    reason = "settle" if settle else "sync"
    if settle:
        path = str(args.get("settle_path", "") or "") or _decision_record_path(root, settle)
        if not path:
            # The reason `settle` is partial: flushing `None` (everything)
            # would defeat the settle job's one-path scoping, and flushing
            # no paths at all would commit nothing (finding
            # WR-team-sync-C1-6: tuple(None) answered failed with a
            # TypeError). An unresolvable id is refused, naming it.
            return _result(
                "refused",
                error=f"the settle id {settle!r} names no decision record in this clone; "
                      "nothing was synced",
            )
        result = sync(root, reason, paths=(path,), budget=JOB_BUDGET, label=label)
    else:
        result = sync(root, reason, budget=JOB_BUDGET, label=label)
    return result


def _apply_label(root, label: str) -> None:
    from .clone import clone_update

    text = str(label).strip()
    if not text:
        return
    try:
        clone_update(root, lambda record: record.update({"label": text}))
    except (StoreRefused, StoreCorrupt):
        pass
