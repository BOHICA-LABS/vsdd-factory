"""The record a proof run leaves (plan 3.2): ``<run>/proof.json``.

One builder, :func:`build`, makes the record on every path; it is written
atomically after every act and read back by :func:`read`. ``RC.read`` is a
promise to ``proof-green`` and ``proof-brown`` (wave 7): no file is an
``OSError``, an unparsable object a ``ValueError``.

Money is booked per turn, never per attempt (ORCH-189, measured 2026-12-03):
a resumed session reports a running total at the end of each turn, so a
turn's ``cost_usd`` is what that turn spent -- the attempt's figure less the
largest figure an earlier attempt of the same ``session_id`` reported, never
below 0 -- and ``totals.cost_usd`` is the sum, over the session ids, of the
largest figure each reported. ``totals.booked_usd`` and the stop ``total``
are counted from those, never from ``run.json``'s own sum.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

#: The patterns, relative to ``<project>/.factory/local/``, of the files the
#: watch copies under ``kept/`` (plan 3.2, D4; N8 put ``runs/**`` beside the
#: evidence). One home: :func:`keep_matches` and the watch both read these.
KEEP = ("evidence/**/*.json", "runs/**/*.json")

SCHEMA = 1


def read(run_dir: Path) -> dict:
    """The record at ``<run>/proof.json``: no file ``OSError``, no object
    ``ValueError`` (3.2)."""
    text = (Path(run_dir) / "proof.json").read_text(encoding="utf-8")
    value = json.loads(text)
    if not isinstance(value, dict):
        raise ValueError(f"proof.json holds no object: {Path(run_dir)}")
    return value


def build(
    *,
    proof: str,
    recipe: str,
    script: dict,
    project: dict,
    tier: str,
    claude_version: str,
    total_usd: float,
    state: str,
    stop: dict,
    phase: str,
    turns: list,
    snapshots: int,
    origin: dict,
    checks: list,
    totals: dict,
    kept: int,
    watch_faults: list,
    commit: str,
    dirty: bool,
    lock_wait: str = "",
) -> dict:
    """One record, every key of 3.2 on every path. ``lock_wait`` (added at
    the fix round, WR-5): what the stale-lock wait read before the run went
    on, empty when none was due."""
    return {
        "schema": SCHEMA,
        "proof": proof,
        "recipe": recipe,
        "script": dict(script),
        "commit": commit,
        "dirty": bool(dirty),
        "project": project,
        "tier": tier,
        "claude_version": claude_version,
        "total_usd": total_usd,
        "state": state,
        "stop": {
            "reason": str(stop.get("reason", "")),
            "detail": str(stop.get("detail", "")),
            "resume": str(stop.get("resume", "")),
        },
        "phase": phase,
        "turns": list(turns),
        "snapshots": int(snapshots),
        "origin": {"state": str(origin.get("state", "")), "reason": str(origin.get("reason", ""))},
        "checks": [dict(check) for check in checks],
        "totals": {
            "cost_usd": 0.0, "booked_usd": 0.0, "agent_starts": 0, "seconds": 0.0,
            "sessions": 0, "denials": 0, "refused_steps": 0, **dict(totals),
        },
        "kept": int(kept),
        "watch_faults": list(watch_faults)[:50],
        "lock_wait": str(lock_wait),
    }


# --------------------------------------------------------------------------
# Money (ORCH-189)


class Bookkeeper:
    """The spent figures of the run's sessions, one home for the per-turn
    cost and the totals."""

    def __init__(self):
        self.maxima: dict[str, float] = {}
        self.anonymous = 0.0

    def spent(self, session_id: str, figure: float) -> float:
        """What one attempt spent: its figure less the largest an earlier
        attempt of the same session reported, never below 0; an attempt
        with no session id counts by itself."""
        figure = float(figure or 0.0)
        if not session_id:
            self.anonymous += figure
            return figure
        earlier = self.maxima.get(session_id)
        self.maxima[session_id] = figure if earlier is None else max(earlier, figure)
        if earlier is None:
            return figure
        return max(figure - earlier, 0.0)

    def replay(self, turns: list) -> None:
        """The Bookkeeper of a resume, rebuilt from the record's turns
        (WR-5): each session's largest reported figure is the sum of the
        per-turn figures the record holds, so the totals of a stopped run
        are never booked twice and never start from nought."""
        running: dict[str, float] = {}
        for turn in turns:
            if turn.get("attempt") is None:
                continue
            sid = str(turn.get("session_id") or "")
            spent = float(turn.get("cost_usd") or 0.0)
            if not sid:
                self.anonymous += spent
                continue
            figure = running.get(sid, 0.0) + spent
            running[sid] = figure
            self.maxima[sid] = max(self.maxima.get(sid, 0.0), figure)

    @property
    def booked(self) -> float:
        """The sum of what every turn spent."""
        return round(sum(self.maxima.values()) + self.anonymous, 4)

    def totals(self, turns: list) -> dict:
        """``totals`` of 3.2, from the turns."""
        session_turns = [one for one in turns if one.get("attempt") is not None]
        return {
            "cost_usd": self.booked,
            "booked_usd": round(sum(float(one.get("cost_usd", 0.0)) for one in turns), 4),
            "agent_starts": sum(int(one.get("agent_starts", 0)) for one in turns),
            "seconds": round(sum(float(one.get("seconds", 0.0)) for one in turns), 1),
            "sessions": len(session_turns),
            "denials": sum(int(one.get("denials", 0)) for one in turns),
            "refused_steps": sum(int(one.get("refused_steps", 0)) for one in turns),
        }


# --------------------------------------------------------------------------
# Origin (WG6-duties-6): the folded verdict of the session turns


def origin_of(turns: list) -> dict:
    """``OD.judge`` over the session turns' verdicts in order, the
    ``not_applicable`` ones left out; none left: ``not_applicable``,
    ``no_run``. Answer ``{state, reason}``."""
    from tests.e2e import origin_driver
    from tests.e2e.proofs.driver import is_session_turn

    verdicts = []
    for turn in turns:
        if not is_session_turn(turn):
            continue
        given = turn.get("origin") or {}
        verdict = {"state": str(given.get("state", "unmeasured")),
                   "reason": str(given.get("reason", "not_stored")),
                   "records": [], "text": ""}
        if verdict["state"] == "not_applicable":
            continue
        verdicts.append(verdict)
    if not verdicts:
        return {"state": "not_applicable", "reason": "no_run"}
    folded = origin_driver.judge(verdicts)
    return {"state": str(folded.get("state", "unmeasured")),
            "reason": str(folded.get("reason", ""))}


def checks_of(run_dir, turns: list, *, fix_red: bool, state: str = "") -> list:
    """The ``checks`` of 3.2: ``origin_driver`` -- ``origin`` by
    :func:`origin_driver.check_origin_driver`'s rule (``passed``: ok;
    ``not_applicable``: ok, not counted; else failed), so a reply that
    launched nothing neither sinks a passed run nor counts -- and, in
    ``brown-bare``, ``fix_red_reads_junit``, which reads the record's
    ``state`` for the not-reached rule of a stopped run (ORCH-301). The
    rule's shapes are held to the real function's answers by ``rc::keys``."""
    from tests.e2e.proofs import junit_red

    folded = origin_of(turns)
    folded_state = str(folded.get("state", "unmeasured"))
    ok = folded_state in ("passed", "not_applicable")
    counted = folded_state != "not_applicable"
    text = "the sessions' verdict is " + folded_state \
        if folded_state != "passed" else "every record holds the manifest's digest"
    checks = [{
        "name": "origin_driver", "group": "enforceable", "ok": ok,
        "text": text, "counted": counted,
    }]
    if fix_red:
        result = junit_red.check_fix_red_reads_junit(run_dir, state=state)
        checks.append(
            {"name": "fix_red_reads_junit", "group": result.group, "ok": bool(result.ok),
             "text": result.text, "counted": bool(result.counted)}
        )
    return checks


def origin_check_result(run_dir) -> object:
    """The real function of the tie, for the tests: one
    ``OD.check_origin_driver`` answer over ``run_dir``'s own record."""
    from tests.e2e import origin_driver

    class _Witness:
        pass

    witness = _Witness()
    witness.run_dir = Path(run_dir)
    return origin_driver.check_origin_driver(witness)


def ok_of(origin: dict, checks: list) -> bool:
    """Whether the run's exit is 0: ``origin.state`` ``passed`` and every
    counted check passed (3.1)."""
    if str(origin.get("state", "")) != "passed":
        return False
    return all(bool(check.get("ok")) for check in checks if check.get("counted"))


# --------------------------------------------------------------------------
# The tree the plugin was copied from


def commit_of(plugin_source: Path) -> tuple[str, bool]:
    """In ``next/`` of the tree ``plugin/`` was copied from: ``git rev-parse
    HEAD`` (40 hex), and whether ``git status --porcelain`` prints a line
    over the plugin, the e2e tests and the doubles. The git calls run in
    ``next/`` itself -- ``plugin_source`` is ``<next>/plugins/vsdd-factory``,
    so the tree is its parent's parent (WR-10: from the repository root the
    pathspec would name the old system's ``plugins/``)."""
    import subprocess

    tree = Path(plugin_source).resolve().parents[1]
    done = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=tree, capture_output=True, text=True
    )
    commit = done.stdout.strip() if done.returncode == 0 else ""
    done = subprocess.run(
        ["git", "status", "--porcelain", "--", "plugins/vsdd-factory", "tests/e2e",
         "tests/doubles"],
        cwd=tree, capture_output=True, text=True,
    )
    return commit, bool(done.stdout.strip())


def script_ref(script_path: Path) -> dict:
    """``{path, sha256}`` of the script as played."""
    data = Path(script_path).read_bytes()
    return {"path": str(script_path), "sha256": hashlib.sha256(data).hexdigest()}


def write_atomically(run_dir: Path, record: dict) -> None:
    """The record through a temporary file and rename, after every act."""
    path = Path(run_dir) / "proof.json"
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def write_json(path: Path, data) -> None:
    """Any JSON file of the run through a temporary file and rename: the
    one home of the atomic write the driver needs (WR-22: no underscore
    name of another module is imported)."""
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def kept_count(run_dir: Path) -> int:
    """The count of files under ``kept/``."""
    base = Path(run_dir) / "kept"
    if not base.is_dir():
        return 0
    return sum(1 for path in base.rglob("*") if path.is_file())
