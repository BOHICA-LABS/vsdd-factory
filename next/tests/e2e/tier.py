#!/usr/bin/env python3
"""The story tier: every leg in one command, a retry a leg (plan
e2e-story.md 3.6, D1; RE 3.4).

    cd next && uv run --no-sync python -B tests/e2e/tier.py \\
        [--legs a,b] [--out DIR] [--within MINUTES] [--list-legs] \\
        [--tier T] [--claude BIN] [--claude-home H]

A leg is one call of its driver in ``<out>/<leg>-1`` -- the story run of
:func:`tests.e2e.run.main`, or the function ``legs.RUNNERS`` names for the
leg (``team``), imported at the call. Exit 1 runs it once more in
``<leg>-2``; exit 2 is not retried. With ``--within M`` each call gets
``--timeout`` -- ``legs.MINUTES`` for a runner leg, otherwise 12 minutes an
attempt and 24 for ``gate11``, whose gate sleeps eleven -- and a second try
starts only when the time left covers two attempts; otherwise the leg
fails, ``cause: no_time``. With no ``--legs`` the tier runs the legs that
have no runner (D9): a runner leg is named, as the matrix names it. The
tier never resumes a killed run: a leg whose record names a free lock is
picked up by running the leg once more.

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

from tests.e2e import legs  # noqa: E402
from tests.e2e.run import main as run_main  # noqa: E402

#: Minutes an attempt, with ``--within`` (RE 3.4): the driver's per-attempt
#: limit for every leg but the eleven-minute gate's, whose attempt is 24.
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
    refused and the time left covers two attempts (RE 3.4)."""
    tries: list[dict] = []
    attempt_minutes = legs.MINUTES.get(
        leg, GATE_ATTEMPT_MINUTES if leg == "gate11" else ATTEMPT_MINUTES
    )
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
        if args.within is not None:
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
    return {
        "leg": leg,
        "ok": bool(tries) and tries[-1]["exit"] == 0,
        "tries": tries,
    }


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
