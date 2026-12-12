#!/usr/bin/env python3
"""The story tier: every leg in one command, a retry a leg (plan
e2e-story.md 3.6, D1; RE 3.4).

    cd next && uv run --no-sync python -B tests/e2e/tier.py \\
        [--legs a,b] [--out DIR] [--within MINUTES] [--list-legs] \\
        [--attempt-minutes M] [--gate-attempt-minutes M] \\
        [--tier T] [--claude BIN] [--claude-home H]

A leg is one call of its driver in ``<out>/<leg>-1`` -- the story run of
:func:`tests.e2e.run.main`, or the function ``legs.RUNNERS`` names for the
leg (``team``), imported at the call. Exit 1 runs it once more in
``<leg>-2``; exit 2 is not retried. With ``--within M`` each call gets
``--timeout``: the caller's ``--attempt-minutes`` (``--gate-attempt-minutes``
for ``gate11``) where the flag is set; else, a tier being named, a runner
leg's own minutes first (``legs.MINUTES``) and, for every other leg, the
larger of 12 minutes an attempt (24 for ``gate11``) and the driver's own
default for that tier (``TIMEOUT_MINUTES`` of probes/story.py -- ORCH-376's
floor, which is asked for by naming the tier or by the flag); else, neither
flag nor tier named, the base's sizing -- ``legs.MINUTES`` for a runner leg,
else 12 minutes an attempt, 24 for ``gate11``. The hosted story job's call,
which names neither flag nor tier, keeps that base's sizing (the
orchestrating session's ruling of 2026-12-11). A second try starts only
when the time left covers two attempts; otherwise the leg fails, ``cause:
no_time``. Where the caller asks -- by the leg's flag or a named tier --
and a limit is passed (``--within`` or the flag), a first try that FAILED
(exit 1), whose every attempt ended at the limit before the leg's point
and none of which carries the platform's run record, is not tried again
within the call: its cause reads ``timeout_before_point`` (ORCH-376). A
call that does not ask retries such a try, as the base did, and so does a
call that names a tier and passes neither ``--within`` nor the flag. A
call that sets neither ``--within`` nor the flag passes no ``--timeout``
and the driver's own default holds. With no
``--legs`` the tier runs the legs that have no runner (D9): a runner leg is
named, as the matrix names it. The tier never
resumes a killed run: a leg whose record names a free lock is picked up by
running the leg once more.

``<out>/tier.json`` is rewritten atomically after each leg:
``{ok, tier, legs: [{leg, ok, tries: [...)}], totals}``. Exit 0 when every
leg passed; 1 when a leg failed twice; 2 for an unknown leg, a leg refused
by the driver, or a used ``--out``.
"""

from __future__ import annotations

import argparse
import json
import os
import secrets
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

TIER_MODULE = Path(__file__).resolve().parent

if __package__ in (None, ""):
    # E2RUN-1, as run.py has it: run as a script, tier.py puts the plugin's
    # py directory and next/ itself on sys.path.
    _next = TIER_MODULE.parent.parent
    sys.path.insert(0, str(_next / "plugins" / "vsdd-factory" / "py"))
    sys.path.insert(0, str(_next))

from tests.e2e import kills, legs  # noqa: E402
from tests.e2e.run import main as run_main  # noqa: E402

#: Minutes an attempt, with ``--within`` (RE 3.4): the driver's per-attempt
#: limit for every leg but the eleven-minute gate's, whose attempt is 24.
#: Where the caller names a tier, the floor under them is the story probe's
#: TIMEOUT_MINUTES for that tier (ORCH-376); the caller's
#: ``--attempt-minutes`` (``--gate-attempt-minutes`` for the gate) stands
#: above both. With neither the flag nor a tier named, these constants are
#: the whole sizing, as the hosted story job's call gets it.
ATTEMPT_MINUTES = 12
GATE_ATTEMPT_MINUTES = 24


def main(argv: list[str] | None = None) -> int:
    started = time.monotonic()
    args = _parse(argv)
    if args.list_legs:
        for leg in legs.LEGS:
            print(leg)
        return 0
    wanted = _legs_requested(args)
    if wanted is None:
        print("unknown leg: pass --list-legs for the built legs", file=sys.stderr)
        return 2
    out = _tier_directory(args.out)
    if out.exists() and any(out.iterdir()):
        print(f"the tier directory is not empty: {out} "
              "(pass an empty --out, or --legs <leg>)", file=sys.stderr)
        return 2
    out.mkdir(parents=True, exist_ok=True)

    legs_out = []
    totals = {"cost_usd": 0.0, "agent_starts": 0, "seconds": 0.0}
    for leg in wanted:
        record = _run_leg(args, out, leg, started)
        legs_out.append(record)
        for try_record in record["tries"]:
            totals["cost_usd"] = round(totals["cost_usd"] + try_record["cost_usd"], 4)
            totals["agent_starts"] += try_record["agent_starts"]
            totals["seconds"] = round(totals["seconds"] + try_record["seconds"], 1)
        _atomic_json(out / "tier.json", {
            "ok": all(one["ok"] for one in legs_out),
            "tier": args.tier or "cheap",
            "legs": legs_out,
            "totals": totals,
        })
    ok = all(one["ok"] for one in legs_out)
    refused = any(
        one["tries"] and one["tries"][0]["exit"] == 2 for one in legs_out
    )
    if refused:
        return 2
    return 0 if ok else 1


def _parse(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="tier.py", description=__doc__)
    parser.add_argument("--legs", default="")
    parser.add_argument("--out", default="")
    parser.add_argument("--within", type=float, default=None)
    # The caller's own attempt minutes (ORCH-376): the gate's flag is its
    # own, for the gate's eleven-minute sleep is already inside its number.
    parser.add_argument("--attempt-minutes", type=int, default=None)
    parser.add_argument("--gate-attempt-minutes", type=int, default=None)
    parser.add_argument("--list-legs", action="store_true")
    # Passed through to the driver.
    parser.add_argument("--tier", default="")
    parser.add_argument("--claude", default="claude")
    parser.add_argument("--claude-home", default="")
    return parser.parse_args(argv)


def _legs_requested(args) -> list[str] | None:
    if not args.legs:
        return [leg for leg in legs.LEGS if leg not in legs.RUNNERS]  # T1, D9
    wanted = [one.strip() for one in args.legs.split(",") if one.strip()]
    for leg in wanted:
        if leg not in legs.LEGS:
            return None
    return wanted


def _tier_directory(given: str) -> Path:
    if given:
        return Path(given).expanduser()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    return Path.home() / ".cache" / "vsdd-factory" / "e2e" / f"tier-{stamp}-{secrets.token_hex(2)}"


def _run_leg(args, out: Path, leg: str, started: float) -> dict:
    """One leg: a first try, and one more when the first failed but was not
    refused and the time left covers two attempts (RE 3.4). Where the
    caller asks -- by the leg's flag or a named tier -- and a limit is
    passed (``--within`` or the flag), a first try that failed, whose every
    attempt ended at the time limit before the leg's point and none of
    which carries the platform's run record, is not tried again within the
    same call: its cause reads ``timeout_before_point`` (ORCH-376)."""
    tries: list[dict] = []
    gate = leg == "gate11"
    flagged = args.gate_attempt_minutes if gate else args.attempt_minutes
    if flagged is not None:
        attempt_minutes = flagged
    elif args.tier:
        # The floor is asked for by naming the tier (ORCH-376): with a tier
        # named, the constants never sit below the driver's own default for
        # it. The hosted story job's call names neither tier nor flag and
        # keeps the base's sizing in the branch below.
        attempt_minutes = legs.MINUTES.get(
            leg,
            max(
                GATE_ATTEMPT_MINUTES if gate else ATTEMPT_MINUTES,
                _probe_floor(args.tier),
            ),
        )
    else:
        # Neither the leg's flag nor a tier named: the base's sizing --
        # ``legs.MINUTES`` first (a runner leg owns its window), else the
        # constants.
        attempt_minutes = legs.MINUTES.get(
            leg, GATE_ATTEMPT_MINUTES if gate else ATTEMPT_MINUTES
        )
    limited = args.within is not None or flagged is not None
    # The caller asks (ORCH-376, the second pass's ruling): the floor's
    # company, the withholding of the second try, applies only where the
    # caller asks for it -- by the leg's flag or by naming a tier. The
    # hosted story job's call asks neither and keeps the base's second try.
    asked = flagged is not None or bool(args.tier)
    for number in (1, 2):
        directory = out / f"{leg}-{number}"
        if number == 2 and tries and tries[0]["exit"] == 2:
            break  # exit 2 is not retried
        if number == 2 and tries and tries[0]["exit"] == 0:
            break
        if number == 2 and args.within is not None:
            left = args.within - (time.monotonic() - started) / 60.0
            if left < 2 * attempt_minutes:
                tries.append({
                    "dir": "", "exit": 1, "failed": ["no_time"], "cause": "no_time",
                    "cost_usd": 0.0, "agent_starts": 0, "seconds": 0.0,
                })
                break
        argv = ["story", "--dir", str(directory), *legs.FLAGS[leg]]
        if limited:
            argv += ["--timeout", str(attempt_minutes)]
        if args.tier:
            argv += ["--tier", args.tier]
        if args.claude and args.claude != "claude":
            argv += ["--claude", args.claude]
        if args.claude_home:
            argv += ["--claude-home", args.claude_home]
        began = time.monotonic()
        try:
            driver = legs.runner(leg, run_main)
        except (ImportError, AttributeError) as exc:
            # 5.1: a runner whose module does not import, or whose module
            # names no such function, is the tier's own failure of that
            # leg, exit 1, the import error in the record
            tries.append({
                "dir": str(directory), "exit": 1, "failed": [str(exc)],
                "cause": "import", "cost_usd": 0.0, "agent_starts": 0,
                "seconds": round(time.monotonic() - began, 1),
            })
            return {"leg": leg, "ok": False, "tries": tries}
        code = driver(argv)
        seconds = round(time.monotonic() - began, 1)
        measured = _measures(directory, seconds)
        tries.append({
            "dir": str(directory),
            "exit": code,
            "failed": measured["failed"],
            "cause": measured["cause"],
            "cost_usd": measured["cost_usd"],
            "agent_starts": measured["agent_starts"],
            "seconds": seconds,
        })
        # The second try is withheld only where a limit was passed and the
        # caller asked (the flag, or a tier named), and only for a first
        # try that failed and was not refused -- a passing try keeps its
        # empty cause and a refused one its own (co-final-product-482-C1-2).
        withheld = (
            limited
            and asked
            and number == 1
            and code == 1
            and _timeout_before_point(directory, leg)
        )
        if withheld:
            tries[-1]["cause"] = "timeout_before_point"
            break
    return {
        "leg": leg,
        "ok": bool(tries) and tries[-1]["exit"] == 0,
        "tries": tries,
    }


def _probe_floor(tier_name: str) -> int:
    """The driver's own default for ``tier_name``, from the story probe's
    ``TIMEOUT_MINUTES``: the floor an attempt's minutes never go below
    (ORCH-376)."""
    from tests.e2e.probes.story import TIMEOUT_MINUTES

    return int(TIMEOUT_MINUTES.get(tier_name or "cheap", TIMEOUT_MINUTES["*"]))


#: The one key the story probe writes into an attempt's entry only where
#: the platform's own run record stands (probe.py, under ``if
#: attempt.records``): an attempt that carries it reached the platform, so
#: its try did not end before the leg's point (ORCH-376). Named once, here;
#: ``_timeout_before_point`` reads it through ``_platform_recorded``.
RUN_RECORD_KEY = "agent_count"


def _platform_recorded(attempts: list) -> bool:
    """Whether any attempt's entry holds the platform's run record, by the
    one key the probe writes where records exist (ORCH-376)."""
    return any(RUN_RECORD_KEY in one for one in attempts if isinstance(one, dict))


def _timeout_before_point(directory: Path, leg: str) -> bool:
    """Whether the try in ``directory`` ended at the time limit before the
    leg's point: the run record holds every attempt timed out, no attempt
    carries the platform's run record, and a kill leg's kill never fired --
    a second try would end the same way (ORCH-376)."""
    try:
        record = json.loads(
            (Path(directory) / "run.json").read_text(encoding="utf-8")
        )
    except (OSError, ValueError):
        return False
    attempts = record.get("attempts") or []
    if not attempts or not all(
        isinstance(one, dict) and one.get("timed_out") for one in attempts
    ):
        return False
    if _platform_recorded(attempts):
        return False  # the platform's run record stands: the point was reached
    kill = kills.leg_kill(leg)
    if kill is None:
        return True  # no point marker: every attempt timed out is enough
    return not kills.read(directory)  # the leg's point is the kill's firing


def _measures(directory: Path, seconds: float) -> dict:
    """What a try cost, read from the run directory it left behind.

    The tier reads run.json itself, on purpose, and not through the probe's
    reader (WR-e2e-story-21): the leg's own report already named the
    failure, so bookkeeping of a torn record reads as zeros here instead of
    ending the whole tier over one leg's totals."""
    measured = {
        "failed": [], "cause": "", "cost_usd": 0.0,
        "agent_starts": 0, "seconds": seconds,
    }
    record_path = Path(directory) / "run.json"
    if record_path.is_file():
        try:
            record = json.loads(record_path.read_text(encoding="utf-8"))
        except ValueError:
            record = {}
        measured["cost_usd"] = round(float(record.get("cost_usd") or 0.0), 4)
        measured["agent_starts"] = sum(
            int(one.get("agent_starts") or 0) for one in record.get("attempts") or []
        )
    reports = sorted(Path(directory).glob("attempt-*/report.json"))
    if reports:
        try:
            report = json.loads(reports[-1].read_text(encoding="utf-8"))
            measured["failed"] = list(report.get("failed") or [])
            attempts = report.get("attempts") or []
            if attempts:
                measured["cause"] = str(attempts[-1].get("cause") or "")
        except ValueError:
            pass
    return measured


def _atomic_json(path: Path, data) -> None:
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


if __name__ == "__main__":
    sys.exit(main())
