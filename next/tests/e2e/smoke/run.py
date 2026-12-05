#!/usr/bin/env python3
"""The smoke tier: one command that builds each probe's project, starts its
sessions through the story driver's ``run_attempt``, judges them, tries a
failed probe once more, caps the cost and reports (plan
widen/wave-4/e2e-smoke.md 3.1, D1 to D3, 5.2; spec packaging/tests-e2e.md).

    cd next && uv run --no-sync python -B tests/e2e/smoke/run.py \\
        [<probe> ...] [--dir D] [--jobs N] [--total USD] [--slow FACTOR]
        [--plugin DIR] [--claude BIN] [--claude-home H] [--assert-only]
        [--keep-sessions] [--list]

Exit 0: every probe passed, at its first or second try, or was judged again
under ``--assert-only``. Exit 1: a probe failed twice, or its try was not
started for the total. Exit 130: interrupted, the legs ended, the report was
written. Exit 2: refused before anything was made. ``--list`` prints the
probes and exits 0.

The tier directory holds ``smoke.json`` (its own record), ``report.json``
and, a try, ``<probe>.<try>/<leg>/`` -- the driver's run directories. The
scheduler is one loop over the legs' table (5.2): a leg whose condition
holds, whose job is free and whose try's reservation fits the total is
started; a leg whose ``stop_when`` holds is stopped through the stop file
(D3); a try complete is judged, and a failed try is followed by one more.
"""

from __future__ import annotations

import json
import math
import os
import secrets
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

SMOKE_DIR = Path(__file__).resolve().parent
NEXT = SMOKE_DIR.parents[2]

if __package__ in (None, ""):
    _next = SMOKE_DIR.parents[2]
    sys.path.insert(0, str(_next / "plugins" / "vsdd-factory" / "py"))
    sys.path.insert(0, str(_next))

from tests.e2e import run as _driver  # noqa: E402
from tests.e2e.fixtures import load as _load  # noqa: E402
from tests.e2e.fixtures.load import LoadRefused  # noqa: E402
from tests.e2e.smoke import runner  # noqa: E402

TIER_NAME = "smoke"
DEFAULT_JOBS = 4
DEFAULT_TOTAL_USD = 30.0

SMOKE_JSON = "smoke.json"
REPORT_JSON = "report.json"

POLL_SECONDS = 0.25


class _Interrupted(BaseException):
    """A SIGINT or SIGTERM reached the runner: the children are ended, the
    report is written, and the command exits 130 (3.1)."""


_INTERRUPT_FLAG = {"flag": False}


def _interrupt_handler(_signum, _frame):
    """Record the interrupt; the loop honours it between passes."""
    _INTERRUPT_FLAG["flag"] = True


def main(argv: list[str] | None = None) -> int:
    try:
        args = _parse(argv)
    except SystemExit as exc:  # argparse's own exit: --help's 0 stands, a
        # bad option or a usage error is a refusal (rn::flags; C1-4)
        return exc.code if isinstance(exc.code, int) else 2
    tier_dir = _tier_directory(args.dir)
    _INTERRUPT_FLAG["flag"] = False
    previous_int = signal.signal(signal.SIGINT, _interrupt_handler)
    previous_term = signal.signal(signal.SIGTERM, _interrupt_handler)
    try:
        return _main(args, tier_dir)
    finally:
        signal.signal(signal.SIGINT, previous_int)
        signal.signal(signal.SIGTERM, previous_term)


def _main(args, tier_dir: Path) -> int:

    probes, refusal = _discover(args)
    if refusal:
        for line in refusal:
            print(line, file=sys.stderr)
        return 2
    if args.list:
        for probe in probes:
            print(probe.id)
        return 0

    smoke_path = tier_dir / SMOKE_JSON
    smoke, refusal = _record(tier_dir, smoke_path)
    if refusal:
        print(refusal, file=sys.stderr)
        return 2

    problems = _refusals(args, tier_dir, smoke, probes, fresh=not smoke_path.is_file())
    if problems:
        for problem in problems:
            print(problem, file=sys.stderr)
        return 2

    if args.assert_only:
        return _assert_only(smoke, probes, tier_dir)

    return _run_tier(args, probes, tier_dir, smoke_path, smoke)


# --------------------------------------------------------------------------
# The command line, discovery, the record, the refusals


def _parse(argv):
    import argparse

    parser = argparse.ArgumentParser(prog="smoke/run.py", description=__doc__)
    parser.add_argument("probes", nargs="*", default=[], metavar="PROBE")
    parser.add_argument("--dir", default="")
    parser.add_argument("--jobs", type=int, default=DEFAULT_JOBS)
    parser.add_argument("--total", type=float, default=None)
    # ORCH-315: on a loaded model server a leg's answers take longer than the
    # cap assumes; the factor stretches every leg's minutes and touches no
    # dollar cap.
    parser.add_argument(
        "--slow", type=float, default=1.0,
        help="stretch every leg's minutes by this factor for a loaded model "
             "server (default 1; it changes no dollar cap)",
    )
    parser.add_argument("--plugin", default="")
    parser.add_argument("--claude", default="claude")
    parser.add_argument("--claude-home", default="")
    parser.add_argument("--assert-only", action="store_true")
    parser.add_argument("--keep-sessions", action="store_true")
    parser.add_argument("--list", action="store_true")
    return parser.parse_args(argv)


def _discover(args):
    try:
        probes = runner.discover()
    except runner.ProbeError as exc:
        return None, [str(exc)]
    if not args.probes:
        return probes, None
    wanted = []
    for given in args.probes:
        found = [one for one in probes if one.name == given or one.id == given]
        if not found:
            return None, [f"unknown probe {given!r}: pass --list for the built probes"]
        if found[0] not in wanted:
            wanted.append(found[0])
    return wanted, None


def _tier_directory(given: str) -> Path:
    if given:
        return Path(given).expanduser()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    return (
        Path.home()
        / ".cache"
        / "vsdd-factory"
        / "e2e"
        / f"{TIER_NAME}-{stamp}-{secrets.token_hex(2)}"
    )


def _record(tier_dir: Path, smoke_path: Path):
    """The tier's record, read when ``--dir`` names a tier; otherwise the
    fresh record. A record that does not parse is refused (5.1)."""
    if not smoke_path.is_file():
        return {
            "tier": "cheap",
            "claude_version": "",
            "probes": {},
            "totals": {"cost_usd": 0.0},
            "left_outside": [],
            "running": {},
        }, ""
    try:
        record = json.loads(smoke_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return None, f"{smoke_path} does not parse: {exc}"
    refusal = _bad_record(record, smoke_path)
    if refusal:
        return None, refusal
    record.setdefault("running", {})
    record.setdefault("left_outside", [])
    return record, ""


def _bad_record(record, smoke_path: Path) -> str:
    """The record's shape, checked before anything reads into it (5.1: a
    record that is not a smoke tier's is a refusal, never a KeyError).
    Every key the runner indexes later is required here: a probe's
    ``tries``, a trial's ``try`` and ``legs``, a leg's ``run_dir`` -- so
    ``_run_tier``, ``_trial_of`` and ``_refusals`` read them only through
    this shape."""
    if not isinstance(record, dict) or not isinstance(record.get("probes"), dict):
        return f"{smoke_path} is not a smoke tier's record"
    for state in record["probes"].values():
        if not isinstance(state, dict) or not isinstance(state.get("tries"), list):
            return f"{smoke_path} is not a smoke tier's record"
        for trial in state["tries"]:
            if not isinstance(trial, dict) or not isinstance(trial.get("try"), int):
                return f"{smoke_path} is not a smoke tier's record"
            trial_legs = trial.get("legs") or {}
            if not isinstance(trial_legs, dict):
                return f"{smoke_path} is not a smoke tier's record"
            for leg in trial_legs.values():
                if not isinstance(leg, dict) or not isinstance(leg.get("run_dir"), str):
                    return f"{smoke_path} is not a smoke tier's record"
    return ""


def _refusals(args, tier_dir: Path, smoke: dict, probes, fresh: bool) -> list[str]:
    problems: list[str] = []
    if args.jobs < 1:
        problems.append(f"--jobs {args.jobs} starts no leg: pass --jobs 2 or more")
    # A factor the legs' minutes cannot take (e2e-smoke-owed-C1-3): a zero
    # factor makes the time cap 0, which the driver reads as none, and a
    # negative one ends every leg at once.
    if not math.isfinite(args.slow) or args.slow <= 0:
        problems.append(
            f"--slow {args.slow} is no positive finite factor: pass --slow 2 or more"
        )
    # A probe whose legs hold each other alive needs the jobs to keep them
    # (5.2: probe 10's two legs run at once).
    needed = _concurrent_legs(probes)
    if args.jobs < needed:
        problems.append(
            f"--jobs {args.jobs} is below the {needed} legs a selected probe "
            f"runs at once: pass --jobs {needed} or more"
        )
    # A tier still running, its runner or any of its recorded children: the
    # remedy is the command's own (5.2, 5.3's text).
    running = smoke.get("running") or {}
    pids = [str(running.get("pid", ""))] + [
        str(one) for one in (running.get("children") or [])
    ]
    alive = [int(one) for one in pids if one.strip().isdigit() and _alive(one)]
    if alive:
        problems.append(
            f"the tier in {tier_dir} is still running (pid {alive[0]}): "
            f"wait, or stop it: kill {alive[0]}"
        )
    # The claude binary, at the roster's floor (5.1, R1): --assert-only
    # starts no session and needs no binary, as it reads records only.
    if not args.assert_only:
        version = _driver.claude_version(args.claude)
        if version is None:
            problems.append(f"`{args.claude} --version` printed no version")
        else:
            smoke["claude_version"] = version
            floor = _driver.MIN_CLAUDE_CODE  # the roster is the one source
            if _driver.version_tuple(version) < _driver.version_tuple(floor):
                problems.append(
                    f"claude {version} is below the roster's min_claude_code {floor}"
                )
        # Build drift, on a fresh run only: a resume keeps its judgement.
        if fresh and not args.plugin:
            drifted = _driver.build_drift()
            if drifted:
                problems.append(f"tools/build.py --check reports drift: {drifted}")
    # A --dir the loader refuses, before anything is made (R1).
    if fresh:
        try:
            _load._refuse_bad_directory(tier_dir)
        except LoadRefused as exc:
            problems.append(
                f"{exc}; pass --dir <a path of A-Za-z0-9_@%+=:,./- outside a git work tree>"
            )
    # The kept tries' records still parse (5.1: an unparsable run.json).
    for state in (smoke.get("probes") or {}).values():
        for trial in state.get("tries", []):
            for leg in (trial.get("legs") or {}).values():
                path = Path(leg["run_dir"]) / "run.json"
                if path.is_file():
                    try:
                        json.loads(path.read_text(encoding="utf-8"))
                    except (OSError, json.JSONDecodeError) as exc:
                        problems.append(f"{path} does not parse: {exc}")
    return problems


def _concurrent_legs(probes) -> int:
    """The most legs any selected probe holds at once: a leg that waits for
    another's condition (start_when, shares) needs that other alive, so a
    probe whose legs condition one another needs one job per leg (5.2)."""
    needed = 1
    for probe in probes:
        if any(leg.start_when is not None or leg.shares for leg in probe.legs):
            needed = max(needed, len(probe.legs))
    return needed


def _alive(pid) -> bool:
    try:
        os.kill(int(pid), 0)
    except (ProcessLookupError, TypeError, ValueError):
        return False
    except PermissionError:
        return True
    return True


def _atomic_json(path: Path, data) -> None:
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


# --------------------------------------------------------------------------
# The scheduler


class _Unit:
    """One probe's one try: the legs the loop starts, watches and judges."""

    def __init__(self, probe, try_number: int, run_base: Path):
        self.probe = probe
        self.try_number = try_number
        self.run_base = run_base
        self.jobs = {}  # leg name -> job dict
        self.trial = {}

    @property
    def cap(self) -> float:
        return sum(float(leg.budget_usd) for leg in self.probe.legs)

    def complete(self) -> bool:
        return bool(self.jobs) and all(
            job["state"] in ("ended", "stopped", "timed_out", "crashed")
            for job in self.jobs.values()
        )


def _run_tier(args, probes, tier_dir: Path, smoke_path: Path, smoke: dict) -> int:
    from tests.e2e.smoke import leg as leg_module

    tier_dir.mkdir(parents=True, exist_ok=True)
    if args.total is not None:
        smoke["total_usd"] = float(args.total)
    # The default total is sized for two tries of every probe at their legs'
    # caps (ORCH-315: a probe's retry fits without a larger --total), never a
    # constant typed beside the probes it must cover.
    smoke.setdefault("total_usd", _two_tries_total(probes))
    smoke["slow"] = float(args.slow)
    if smoke_path.is_file():
        _close_after_kill(smoke)  # a resume: the unjudged try closed, its records gone
    units: list[_Unit] = []
    for probe in probes:
        state = smoke["probes"].setdefault(
            probe.name, {"number": probe.number, "tries": [], "state": ""}
        )
        if state.get("state") == "passed":
            continue
        # A resume runs the probe's unjudged tries anew: the tries judged
        # whole are kept (5.2), a try closed for a kill is not a judged one,
        # and a probe judged twice is finished. The next try's number is the
        # record's last, so no directory is used again (5.3).
        if _judged_whole(smoke, probe.name) >= 2:
            continue
        units.append(_make_unit(probe, len(state["tries"]) + 1, tier_dir, smoke))

    children: list[subprocess.Popen] = []
    reserved = 0.0
    was_interrupted = False
    try:
        retry_added = False
        while units:
            if _INTERRUPT_FLAG["flag"]:
                raise _Interrupted()
            # The total: a try's reservation is taken before its legs start
            # (3.1: the try is not started when the total would be passed).
            for unit in list(units):
                if getattr(unit, "checked", False):
                    continue
                if _fits(unit.cap, smoke, reserved):
                    reserved += unit.cap
                    unit.checked = True
                else:
                    _mark_not_run(unit, smoke)
                    units.remove(unit)
            # Starts: a leg whose condition holds, a job free, the total kept.
            for unit in units:
                for leg in unit.probe.legs:
                    job = unit.jobs[leg.name]
                    if job["process"] is not None:
                        continue
                    if _running_count(units) >= args.jobs:
                        break
                    if leg.shares and not (
                        Path(job["run_dir"]) / "attempt-1"
                    ).is_dir():
                        continue  # the sharer's attempt dir first: the driver
                        # takes its attempt number from the directories there
                    if not _condition_allows(unit, leg, smoke):
                        continue
                    job["process"] = _spawn(leg_module, unit, leg, args)
                    children.append(job["process"])
                    smoke["running"] = {
                        "pid": os.getpid(),
                        "children": [one.pid for one in children if one.poll() is None],
                    }
                    _atomic_json(smoke_path, smoke)
            # Stops (D3) through the stop file.
            for unit in units:
                _tick_stops(unit, smoke)
            # A complete try: judged, retried once, or closed.
            for unit in list(units):
                if not _unit_complete(unit):
                    continue
                _judge(unit, smoke, args)
                _remove_records(unit, smoke, args)  # every judged try (5.3)
                _atomic_json(smoke_path, smoke)
                # The judged try's reservation is released: its cost is
                # booked now, and the cap is never counted twice (rn::total).
                reserved = max(0.0, reserved - unit.cap)
                if unit.trial["ok"]:
                    units.remove(unit)
                elif _judged_whole(smoke, unit.probe.name) < 2:
                    # One more try while the probe's judged, not closed,
                    # tries number fewer than two, if the total allows it
                    # (R2, 3.1, 5.2: the count from the record, never from
                    # this try's number -- a resume's closed try is not a
                    # judged one, so a kill on try 1 still grants both its
                    # judged tries; WR-e2e-smoke-C1-1).
                    nxt = _make_unit(unit.probe, unit.try_number + 1, tier_dir, smoke)
                    if _fits(nxt.cap, smoke, reserved):
                        reserved += nxt.cap
                        nxt.checked = True
                        units.append(nxt)
                        retry_added = True  # the closer waits a spawn pass
                    else:
                        # The retry is refused for the total: its try's legs
                        # are not_run and the probe with them (R2; the
                        # remedy is printed with the report).
                        _mark_not_run(nxt, smoke)
                        smoke["probes"][unit.probe.name]["state"] = "not_run"
                    units.remove(unit)
                else:
                    units.remove(unit)
            if not units:
                break
            if retry_added:
                # A try was just appended: give its legs their spawn pass
                # before the closer may end the tier.
                retry_added = False
            elif not _anything_running(units):
                # Nothing runs and no condition of an unstarted leg can
                # hold again: its satisfier's session has ended. The
                # unstarted legs are not_run, and the tries are judged as
                # they stand -- a loud failure, never a hang.
                for unit in list(units):
                    for leg in unit.probe.legs:
                        job = unit.jobs[leg.name]
                        if job["process"] is None:
                            job["state"] = "not_run"
                    _judge(unit, smoke, args)
                    _remove_records(unit, smoke, args)  # every judged try (5.3)
                    _atomic_json(smoke_path, smoke)
                    units.remove(unit)
                break
            time.sleep(POLL_SECONDS)
    except _Interrupted:
        was_interrupted = True
        _terminate(children)
        _drain(children)
        for unit in units:
            _read_back(unit, smoke)
            _record_not_judged(unit, smoke, args)
    finally:
        smoke["running"] = {}
        # Two sums, named apart (ORCH-315): what the sessions themselves
        # reported, and what the tier booked against its total -- a killed or
        # designedly stopped leg is booked at its whole cap, because its real
        # cost is unknown. The total is judged against the booked sum.
        smoke["totals"] = {"cost_usd": _booked(smoke), "printed_usd": _printed(smoke)}
        _atomic_json(smoke_path, smoke)

    states = _probe_states(smoke, probes)
    report = runner.report(
        states,
        smoke.get("claude_version", ""),
        smoke.get("totals", {"cost_usd": 0.0}),
        smoke.get("left_outside", []),
    )
    if was_interrupted:
        report["interrupted"] = True
    _atomic_json(tier_dir / REPORT_JSON, report)
    spent = _booked(smoke)
    printed = _printed(smoke)
    if any(one["state"] == "not_run" for one in states) and spent > 0:
        print(
            f"the total of {spent} dollars is booked ({printed} printed by the "
            "sessions): pass --total <more>",
            file=sys.stderr,
        )
    if was_interrupted:
        return 130
    return 0 if report["ok"] else 1


def _judged_whole(smoke: dict, name: str) -> int:
    """The probe's judged, not closed, tries, counted from the record (R2,
    5.2): a probe is finished at two, and a try a kill closed is no judged
    one (rn::resume; WR-e2e-smoke-C1-1)."""
    state = (smoke.get("probes") or {}).get(name) or {}
    return len(
        [
            one
            for one in state.get("tries", [])
            if one.get("judged") and not one.get("closed")
        ]
    )


def _probe_states(smoke: dict, probes) -> list[dict]:
    """Each probe's state and its tries, for ``runner.report``: report.json
    carries the tries with their legs, checks and prompts (3.1), on every
    path, so the prompt counts reach whoever reads the report."""
    states = []
    for probe in probes:
        state = (smoke.get("probes") or {}).get(probe.name) or {}
        states.append(
            {
                "probe": probe.name,
                "state": state.get("state", "failed"),
                "tries": state.get("tries", []),
            }
        )
    return states


def _make_unit(probe, try_number: int, tier_dir: Path, smoke: dict) -> _Unit:
    """One probe's one try, its trial rows seeded (3.1's leg keys). A leg
    that shares another's run directory is given that directory (3.2)."""
    unit = _Unit(probe, try_number, tier_dir / f"{probe.id}.{try_number}")
    unit.checked = False
    directories = {}
    for leg in probe.legs:
        directories[leg.name] = (
            unit.run_base / leg.shares if leg.shares else unit.run_base / leg.name
        )
    for leg in probe.legs:
        unit.jobs[leg.name] = {
            "leg": leg,
            "run_dir": str(directories[leg.name]),
            "process": None,
            "state": "waiting",
            "exit_code": None,
            "session_id": "",
            "cost_usd": 0.0,
        }
    trial = _trial_of(smoke, probe, try_number)
    for leg in probe.legs:
        trial["legs"][leg.name] = {
            "state": "waiting",
            "run_dir": str(run_dir_of(unit, leg)),
            "exit_code": None,
            "session_id": "",
            "cost_usd": 0.0,
            "printed_usd": 0.0,
            "num_turns": 0,
            "agent_starts": 0,
        }
    unit.trial = trial
    return unit


def run_dir_of(unit: _Unit, leg) -> Path:
    return Path(unit.jobs[leg.name]["run_dir"])


def _trial_of(smoke: dict, probe, try_number: int) -> dict:
    state = smoke["probes"].setdefault(probe.name, {"number": probe.number, "tries": []})
    for trial in state["tries"]:
        if trial["try"] == try_number:
            return trial
    trial = {"try": try_number, "legs": {}, "checks": [], "prompts": [], "ok": False}
    state["tries"].append(trial)
    state["tries"].sort(key=lambda one: one["try"])
    return trial


def _condition_allows(unit: _Unit, leg, smoke: dict | None = None) -> bool:
    if leg.start_when is None:
        return True
    try:
        return bool(leg.start_when(unit.jobs[leg.name]["run_dir"]))
    except Exception as exc:
        # The one broad except (5.1): a raising condition is false, logged,
        # and the leg ends when its time limit ends.
        if smoke is not None:
            smoke.setdefault("warnings", []).append(
                f"a condition of {unit.probe.id}.{leg.name} raised: {exc!s:.120}"
            )
        return False


def _tick_stops(unit: _Unit, smoke: dict) -> None:
    for leg in unit.probe.legs:
        job = unit.jobs[leg.name]
        if job["process"] is None or job["process"].poll() is not None:
            continue
        if leg.stop_when is None:
            continue
        try:
            stop = bool(leg.stop_when(job["run_dir"]))
        except Exception as exc:
            # The one broad except (5.1): a raising stop condition is false,
            # logged, and the leg ends when its time limit ends.
            stop = False
            smoke.setdefault("warnings", []).append(
                f"a stop condition of {unit.probe.id}.{leg.name} raised: {exc!s:.120}"
            )
        if stop and not (Path(job["run_dir"]) / f"stop-{leg.name}").is_file():
            (Path(job["run_dir"]) / f"stop-{leg.name}").write_text(
                "stop\n", encoding="utf-8"
            )


def _unit_complete(unit: _Unit) -> bool:
    if not unit.jobs:
        return False
    for leg in unit.probe.legs:
        job = unit.jobs[leg.name]
        if job["process"] is None:
            return False
        if job["process"].poll() is None:
            return False
    return True


def _anything_running(units: list[_Unit]) -> bool:
    return any(
        one["process"] is not None and one["process"].poll() is None
        for unit in units
        for one in unit.jobs.values()
    )


def _running_count(units: list[_Unit]) -> int:
    return sum(
        1
        for unit in units
        for one in unit.jobs.values()
        if one["process"] is not None and one["process"].poll() is None
    )


def _spawn(leg_module, unit: _Unit, leg, args) -> subprocess.Popen:
    command = [
        sys.executable,
        "-B",
        str(SMOKE_DIR / "leg.py"),
        str(unit.probe.file),
        leg.name,
        str(unit.jobs[leg.name]["run_dir"]),
        "--claude",
        args.claude,
        "--plugin",
        args.plugin or str(_driver.plugin_source(None)),
    ]
    if args.claude_home:
        command += ["--claude-home", args.claude_home]
    # ORCH-315: a loaded model server's stretch, carried to the leg's child
    # (it is the child that caps the session's time).
    command += ["--slow", str(args.slow)]
    run_dir = Path(unit.jobs[leg.name]["run_dir"])
    run_dir.mkdir(parents=True, exist_ok=True)
    # A stale final entry of a dead child is not this leg's evidence (5.1).
    stale = run_dir / f"leg-{leg.name}-final.json"
    if stale.is_file():
        stale.unlink()
    # The attempt the child takes: the count of the run directory's
    # attempt-* directories plus one -- recorded at spawn, so a crash ends
    # the leg's own session group in a shared run directory, never the
    # highest-numbered one (5.1 row 2; WR-e2e-smoke-C1-5), and written into
    # the trial's leg row, so every later read of the run record keys on
    # this one number (widen-e2e-smoke-r2-C1-2).
    mine_n = len([one for one in run_dir.glob("attempt-*") if one.is_dir()]) + 1
    unit.jobs[leg.name]["attempt"] = mine_n
    unit.trial["legs"][leg.name]["attempt"] = mine_n
    err = open(run_dir / "child-stderr.txt", "w", encoding="utf-8")
    try:
        return subprocess.Popen(
            command,
            cwd=str(NEXT),
            stdin=subprocess.DEVNULL,
            stdout=err,
            stderr=err,
            env={**os.environ, "LC_ALL": "C"},
        )
    finally:
        err.close()  # the child holds its own descriptor of the file


def _judge(unit: _Unit, smoke: dict, args) -> None:
    """One complete try: the children's states, the checks, the prompt
    counts (D6), the probe's state."""
    for leg in unit.probe.legs:
        _read_back_leg(unit, leg, smoke)
    for leg in unit.probe.legs:
        if unit.jobs[leg.name]["state"] == "crashed":
            _end_session_group(smoke, unit, leg)
    world, results = runner.judge_try(
        unit.probe,
        {name: job["run_dir"] for name, job in unit.jobs.items()},
        {name: job["state"] for name, job in unit.jobs.items()},
    )
    judged = runner.probe_result(unit.probe, world, results)
    attempted = {name: job.get("attempt") for name, job in unit.jobs.items()}
    unit.trial["legs"] = judged["legs"]
    for name, one in attempted.items():
        # The spawn's record survives the judging: the trial's leg row keeps
        # naming the attempt the leg took (widen-e2e-smoke-r2-C1-2).
        if one is not None and name in unit.trial["legs"]:
            unit.trial["legs"][name]["attempt"] = one
    unit.trial["checks"] = judged["checks"]
    unit.trial["prompts"] = judged["prompts"]
    unit.trial["ok"] = judged["ok"]
    unit.trial["judged"] = True
    state = smoke["probes"][unit.probe.name]
    state["state"] = "passed" if judged["ok"] else "failed"


def _read_back(unit: _Unit, smoke: dict | None = None) -> None:
    for leg in unit.probe.legs:
        job = unit.jobs[leg.name]
        if job["process"] is not None and job["process"].poll() is not None:
            _read_back_leg(unit, leg, smoke)


def _read_back_leg(unit: _Unit, leg, smoke: dict | None = None) -> None:
    job = unit.jobs[leg.name]
    if job["process"] is None:
        # The leg never started (the closer marked it not_run): no read-back,
        # whose shared run.json would be another leg's attempt (5.2) and
        # would paint the leg ended that never ran.
        return
    run_dir = Path(job["run_dir"])
    # The leg's own final entry when the child wrote one; without it, the
    # run record's entry for the leg's own attempt, recorded at its spawn,
    # and no other (one key for a leg's attempt; widen-e2e-smoke-r2-C1-2).
    # run.json's last entry in a shared run directory is another leg's
    # (5.2): a leg whose n has no entry reads back crashed at 0, never the
    # last entry.
    entry = _read_json(run_dir / f"leg-{leg.name}-final.json")
    recorded = job.get("attempt")
    if entry is None:
        record = _read_json(run_dir / "run.json") or {}
        attempts = record.get("attempts") or []
        entry = next(
            (
                one
                for one in attempts
                if isinstance(one, dict)
                and recorded is not None
                and one.get("n") == recorded
            ),
            {},
        )
    child_code = job["process"].returncode if job["process"] is not None else None
    if child_code not in (None, 0):
        # The child's own exit first: a child that died other than 0 leaves
        # the leg crashed, whatever its files were made to say (5.1).
        job["state"] = "crashed"
    elif entry.get("killed") and entry.get("kill") == "stopped":
        job["state"] = "stopped"
    elif entry.get("timed_out"):
        job["state"] = "timed_out"
    elif not entry:
        job["state"] = "crashed"
    else:
        code = entry.get("exit_code")
        job["state"] = "ended" if code == 0 else "crashed"
    job["exit_code"] = entry.get("exit_code")
    job["session_id"] = str(entry.get("session_id") or "")
    job["cost_usd"] = float(entry.get("cost_usd") or 0.0)
    # The leg child's word about the main transcript it could not copy:
    # surfaced in the tier's record, where the report's reader reads it
    # (ORCH-310: the reason names both project folders when two hold the id).
    if smoke is not None and entry.get("transcript_warning"):
        smoke.setdefault("warnings", []).append(str(entry["transcript_warning"]))


def _end_session_group(smoke: dict, unit: _Unit, leg) -> None:
    """After a crashed child: the session's group, ended by the runner (5.3,
    5.1 row 2), its answer logged in the tier's record. The attempt whose
    group ends is the leg's own, recorded at its spawn (WR-e2e-smoke-C1-5)
    -- the leg's final entry's n when one was written. A leg with nothing
    recorded, or a recorded attempt whose directory is not there, is a leg
    that made no attempt of its own: nothing is ended, and the warning says
    so -- the directory's only attempt may be another leg's (probe 10's
    shared run directory)."""
    run_dir = Path(unit.jobs[leg.name]["run_dir"])
    mine = None
    recorded = unit.jobs[leg.name].get("attempt")
    if not recorded:
        final = _read_json(run_dir / f"leg-{leg.name}-final.json")
        recorded = final.get("n") if isinstance(final, dict) else None
    if recorded:
        if (run_dir / f"attempt-{recorded}").is_dir():
            mine = run_dir / f"attempt-{recorded}"
    if mine is None:
        smoke.setdefault("warnings", []).append(
            f"the crashed leg {unit.probe.id}.{leg.name}: it made no attempt "
            "of its own: nothing is ended"
        )
        return
    answer = runner.end_session_group(mine, run_dir)
    smoke.setdefault("warnings", []).append(
        f"the crashed leg {unit.probe.id}.{leg.name}: its session group in "
        f"{mine.name}: {answer or 'already gone'}"
    )


def _record_not_judged(unit: _Unit, smoke: dict, args) -> None:
    for leg in unit.probe.legs:
        job = unit.jobs[leg.name]
        if job["process"] is None and job["state"] == "waiting":
            job["state"] = "not_run"
        trial_leg = unit.trial["legs"][leg.name]
        trial_leg["state"] = job["state"]
        trial_leg["exit_code"] = job["exit_code"]
        trial_leg["session_id"] = job["session_id"]
        trial_leg["cost_usd"] = job["cost_usd"]
        trial_leg["printed_usd"] = _printed_of_attempt(
            Path(trial_leg["run_dir"]), trial_leg.get("attempt")
        )
    if not unit.trial.get("judged"):
        unit.trial["interrupted"] = True


def _remove_records(unit: _Unit, smoke: dict, args) -> None:
    """A judged try's session records go (5.3), unless --keep-sessions. A
    leg whose child recorded no session made no records to remove. An
    attempt the run record sidesteps -- no session id of its own -- is
    passed over, and a removal whose proof refuses is never the runner's
    end: the records stay, and the refusal's sentence stands in the
    warnings and in the report's left_outside (rn::remove;
    WR-e2e-smoke-C1-2). What stays is named once per slug folder, after the
    run directory's last removal (widen-e2e-smoke-r2-C2-2)."""
    if args.keep_sessions:
        return
    folders: dict[str, Path] = {}
    # One removal per attempt: a shared run directory is walked once per
    # leg, and an attempt whose records the first pass removed must not be
    # looked up again (ORCH-310: the lookup reads what stands).
    processed: set[tuple[str, str]] = set()
    for leg in unit.probe.legs:
        if not unit.jobs[leg.name]["session_id"]:
            continue
        run_dir = Path(unit.jobs[leg.name]["run_dir"])
        for attempt_dir in sorted(run_dir.glob("attempt-*")):
            if not attempt_dir.is_dir():
                continue
            key = (str(run_dir), attempt_dir.name)
            if key in processed:
                continue
            if not runner.attempt_session_id(run_dir, attempt_dir):
                continue  # nothing recorded for the attempt: nothing to remove
            processed.add(key)
            # The slug folder is recorded before the removal: afterwards the
            # transcript is gone, and the by-session-id lookup would find
            # nothing to name the folder by (ORCH-310).
            _touched_folder(folders, run_dir, attempt_dir)
            try:
                runner.remove_session_records(run_dir, attempt_dir)
            except runner.ProbeError as exc:
                smoke.setdefault("warnings", []).append(f"the records stay: {exc}")
                smoke.setdefault("left_outside", []).append(str(exc))
                continue
    _name_left(folders, smoke)


def _touched_folder(folders: dict[str, Path], run_dir: Path, attempt_dir: Path) -> None:
    """The slug folder whose records a removal touched: the parent of
    ``session_folders``' first path (widen-e2e-smoke-r2-C2-2)."""
    try:
        _home, paths = runner.session_folders(run_dir, attempt_dir)
    except runner.ProbeError:
        return
    if paths:
        folders[str(paths[0].parent)] = paths[0].parent


def _name_left(folders: dict[str, Path], smoke: dict) -> None:
    """What the removals left under each slug folder, named once, after the
    directory's last removal (5.3; widen-e2e-smoke-r2-C2-2): the report
    never names a record a later removal in the same directory took."""
    known = smoke.setdefault("left_outside", [])
    for folder in folders.values():
        for one in runner.left_outside(folder):
            if one not in known:
                known.append(one)


def _close_after_kill(smoke: dict) -> None:
    """A resume: a try a kill left unjudged is closed -- its session records
    removed, its booked cost read from its run.json -- and its directory is
    never used again: the next try's number is the record's last (5.2, 5.3;
    rn::resume). The judged tries are kept as they stand. EVERY leg books
    its own attempt -- the legs of one shared run directory between them
    take the directory's attempts once each, so they sum to its run.json's
    spend exactly (5.2; WR-e2e-smoke-6). Each leg's cost is its own
    attempt's, replaced, never added to the read-back the interrupt's
    record already carries, so a resume counts the booked spend once. Each
    closed leg's state, exit code and session id are the entry its one key
    names (widen-e2e-smoke-r2-C2-1): a closed try's row never carries a
    state outside 3.1's five, and never the seed's ``waiting``."""
    for state in smoke.get("probes", {}).values():
        for trial in state.get("tries", []):
            if trial.get("judged"):
                continue
            claims: dict = {}
            folders: dict[str, Path] = {}
            swept: set[tuple[str, str]] = set()
            for name, leg in (trial.get("legs") or {}).items():
                run_dir = Path(leg.get("run_dir", ""))
                for attempt_dir in sorted(run_dir.glob("attempt-*")):
                    if attempt_dir.is_dir():
                        key = (str(run_dir), attempt_dir.name)
                        if key in swept:
                            continue
                        swept.add(key)
                        # the folder named before the removal, whose
                        # transcript the removal may take (ORCH-310)
                        _touched_folder(folders, run_dir, attempt_dir)
                        _left_of(run_dir, attempt_dir, smoke, strict=False)
                entry, recorded = _leg_entry(run_dir, name, leg, claims)
                leg["cost_usd"] = float(entry.get("cost_usd") or 0.0) if entry else 0.0
                leg["printed_usd"] = _printed_of_attempt(run_dir, recorded)
                leg["state"] = _closed_state(entry, bool(recorded))
                if entry:
                    leg["exit_code"] = entry.get("exit_code")
                    leg["session_id"] = str(entry.get("session_id") or "")
            _name_left(folders, smoke)
            trial["ok"] = False
            trial["judged"] = True
            trial["closed"] = True
            if not state.get("state"):
                state["state"] = "failed"


def _leg_entry(run_dir: Path, name: str, leg: dict, claims: dict) -> tuple[dict, bool]:
    """One leg's own booked entry, from its run.json (5.2), on one key for a
    leg's attempt (widen-e2e-smoke-r2-C1-2): the leg's row carries the
    attempt number its spawn recorded -- the final entry's n when the row
    carries none -- and the entry with that n and no other is booked. The
    lookup skips an attempt the directory's taken set already holds, so two
    rows that record the same n book that entry once, and the legs of one
    shared run directory sum to its run.json's spend exactly once
    (WR-e2e-smoke-6). A row with an n and no entry books nothing; a row
    with no recorded n is a leg that made no attempt, and books nothing --
    every leg the runner starts gets its n at spawn, so no spare lookup
    reads a last entry that may be another leg's
    (widen-e2e-smoke-r2-C1-2). Answers the entry and the attempt's own
    number, ``None`` when the row recorded no attempt of its own -- the
    number the leg's printed cost reads its attempt's result by (ORCH-315)."""
    record = _read_json(run_dir / "run.json") or {}
    attempts = [one for one in record.get("attempts") or [] if isinstance(one, dict)]
    taken = claims.setdefault(str(run_dir), set())
    recorded = leg.get("attempt")
    if not recorded:
        final = _read_json(run_dir / f"leg-{name}-final.json")
        recorded = final.get("n") if isinstance(final, dict) else None
    if recorded is None:
        return {}, None
    mine = next(
        (
            one
            for one in attempts
            if one.get("n") == recorded and one.get("n") not in taken
        ),
        None,
    )
    if mine is None:
        return {}, recorded
    taken.add(mine.get("n"))
    return mine, recorded


def _closed_state(entry: dict, recorded: bool) -> str:
    """A closed leg's state, from the entry its one key names
    (widen-e2e-smoke-r2-C2-1): a leg killed stopped is stopped, a timed-out
    leg timed_out, an entry that exits 0 ended, any other entry crashed; a
    row with an n and no entry is crashed, a row with no attempt not_run.
    Always one of ``runner.STATES`` (3.1's five)."""
    if entry:
        if entry.get("killed") and entry.get("kill") == "stopped":
            return "stopped"
        if entry.get("timed_out"):
            return "timed_out"
        return "ended" if entry.get("exit_code") == 0 else "crashed"
    return "crashed" if recorded else "not_run"


def _left_of(run_dir: Path, attempt_dir: Path, smoke: dict, *, strict: bool) -> list[str]:
    """The session records of one attempt, removed; a proof that fails is
    logged in the tier's record when the removal is a courteous one (a
    resume's leftovers), in the warnings and in left_outside, as the judged
    path logs it, and a loud ProbeError when the try is judged."""
    try:
        return runner.remove_session_records(run_dir, attempt_dir, strict=strict)
    except runner.ProbeError as exc:
        if not strict:
            smoke.setdefault("warnings", []).append(f"the records stay: {exc}")
            smoke.setdefault("left_outside", []).append(str(exc))
            return []
        raise

def _mark_not_run(unit: _Unit, smoke: dict) -> None:
    unit.trial["ok"] = False
    state = smoke["probes"][unit.probe.name]
    if state.get("state") != "failed":
        state["state"] = "not_run"
    for leg_name in unit.trial["legs"]:
        unit.trial["legs"][leg_name]["state"] = "not_run"


def _two_tries_total(probes) -> float:
    """The default total, sized for two tries of every probe at its legs'
    caps (ORCH-315): the eleven probes' caps sum to 23.50 dollars a try, so
    the default was 47.00 on the base -- probe 7's second try, a reservation
    of 12.00, fits. ``--total`` overrides it."""
    return round(
        sum(float(leg.budget_usd) for probe in probes for leg in probe.legs) * 2, 4
    )


def _fits(cap: float, smoke: dict, reserved: float) -> bool:
    """Booked plus caps equal to the total runs, a cent more is not_run."""
    return _booked(smoke) + reserved + cap <= _total(smoke)


def _total(smoke: dict) -> float:
    return float(smoke.get("total_usd", DEFAULT_TOTAL_USD))


def _booked(smoke: dict) -> float:
    total = 0.0
    for state in smoke.get("probes", {}).values():
        for trial in state.get("tries", []):
            for leg in (trial.get("legs") or {}).values():
                total += float(leg.get("cost_usd") or 0.0)
    return round(total, 4)


def _printed(smoke: dict) -> float:
    """The second sum (ORCH-315): what the sessions themselves reported,
    apart from the booking -- a leg killed or stopped by design books its
    whole cap, whose amount the platform never printed."""
    total = 0.0
    for state in smoke.get("probes", {}).values():
        for trial in state.get("tries", []):
            for leg in (trial.get("legs") or {}).values():
                total += float(leg.get("printed_usd") or 0.0)
    return round(total, 4)


def _printed_of_attempt(run_dir: Path, attempt_n) -> float:
    """One attempt's printed cost, from its own result record; 0.0 when the
    attempt printed none (a kill before the result) or no number is
    recorded."""
    if not attempt_n:
        return 0.0
    data = _read_json(Path(run_dir) / f"attempt-{attempt_n}" / "result.json") or {}
    return round(float(data.get("total_cost_usd") or 0.0), 4)


def _terminate(children: list[subprocess.Popen]) -> None:
    """An interrupt: each child SIGTERM, which the driver records as a
    kill (5.2); the group of the session is the child's own to end."""
    for process in children:
        try:
            process.terminate()
        except (OSError, ProcessLookupError):
            pass


def _drain(children: list[subprocess.Popen]) -> None:
    limit = time.monotonic() + 120.0  # waits of 120 seconds at most (7)
    for process in children:
        left = max(1.0, limit - time.monotonic())
        try:
            process.wait(timeout=left)
        except subprocess.TimeoutExpired:
            try:
                process.kill()
                process.wait(timeout=30)
            except (subprocess.TimeoutExpired, OSError):
                pass


def _read_json(path: Path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


# --------------------------------------------------------------------------
# --assert-only: the tries judged again from their records (3.1)


def _assert_only(smoke: dict, probes, tier_dir: Path) -> int:
    # The probes the tier's record holds: a probe the record knows nothing
    # of was not run, and has nothing to judge again.
    wanted = [probe for probe in probes if (smoke.get("probes") or {}).get(probe.name)]
    if not wanted:
        print("the record holds no probe to assert", file=sys.stderr)
        return 2
    for probe in wanted:
        state = (smoke.get("probes") or {}).get(probe.name)
        if not state.get("tries"):
            print(f"{probe.name}: no judged try to assert", file=sys.stderr)
            return 2
        trial = state["tries"][-1]
        _assert_probe(probe, trial)
    states = [
        {
            "probe": name,
            "state": "passed" if one.get("tries")[-1].get("ok") else "failed",
            "tries": one.get("tries", []),
        }
        for name, one in (smoke.get("probes") or {}).items()
        if one.get("tries")
    ]
    record = runner.report(
        states,
        smoke.get("claude_version", ""),
        smoke.get("totals", {"cost_usd": 0.0}),
        smoke.get("left_outside", []),
    )
    _atomic_json(Path(tier_dir) / REPORT_JSON, record)
    return 0 if record["ok"] else 1


def _assert_probe(probe, trial: dict) -> None:
    world, results = runner.judge_try(
        probe,
        {name: leg["run_dir"] for name, leg in trial["legs"].items()},
        {name: leg.get("state", "ended") for name, leg in trial["legs"].items()},
    )
    judged = runner.probe_result(probe, world, results)
    trial["checks"] = judged["checks"]
    trial["prompts"] = judged["prompts"]
    trial["ok"] = judged["ok"]


if __name__ == "__main__":
    sys.exit(main())
