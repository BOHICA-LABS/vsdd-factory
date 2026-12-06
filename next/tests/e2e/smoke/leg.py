#!/usr/bin/env python3
"""One leg's child: the process the runner starts for a leg (plan
widen/wave-4/e2e-smoke.md D2, D3, D4; fact 1 -- ``signal.signal`` works in
the main thread only, so each leg is one command of its own).

    python -B tests/e2e/smoke/leg.py <probe file> <leg name> <run dir>
        [--claude BIN] [--claude-home H] [--plugin DIR]

The child builds the leg's project when the run directory holds none yet,
applies the leg's ``prepare`` once, makes the run directory's plugin copy,
strips what the leg strips, writes the run record the driver reads the
session cap and the workflow's file from (``tier`` ``cheap``,
``budget_usd``, ``workflow`` -- D2, atomically), and starts the session
through the driver's ``run_attempt``. Its ``watch`` answers ``kill`` once
the runner's file ``<run dir>/stop-<leg>`` exists, with ``kill_name``
``stopped`` (D3). When the leg ends it copies the main transcript to
``attempt-<n>/main.jsonl`` (D4) and exits: 0 with its attempt in
``run.json``, 130 when it was interrupted.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shutil
import sys
from pathlib import Path

SMOKE_DIR = Path(__file__).resolve().parent
NEXT = SMOKE_DIR.parents[2]

if __package__ in (None, ""):
    _next = SMOKE_DIR.parents[2]
    sys.path.insert(0, str(_next / "plugins" / "vsdd-factory" / "py"))
    sys.path.insert(0, str(_next))

from tests.e2e.fixtures.load import LoadFailed, LoadRefused  # noqa: E402
from tests.e2e.probe import _plugin_copy, run_attempt  # noqa: E402
from tests.e2e.smoke import projects  # noqa: E402
from tests.e2e.smoke.runner import Leg, SmokeProbe, session_records  # noqa: E402

DRIVER_AGENT_BUDGET = 12


def main(argv: list[str] | None = None) -> int:
    args = _parse(argv)
    module = _load_module(args.probe_file)
    probe = getattr(module, "PROBE", None)
    if not isinstance(probe, SmokeProbe):
        print(f"{args.probe_file}: no PROBE", file=sys.stderr)
        return 2
    setattr(probe, "_world", dict(getattr(module, "WORLD", {})))
    leg = next((one for one in probe.legs if one.name == args.leg_name), None)
    if leg is None:
        print(f"{args.probe_file}: no leg {args.leg_name!r}", file=sys.stderr)
        return 2
    run_dir = Path(args.run_dir)
    try:
        return _run_leg(leg, probe, run_dir, args)
    except KeyboardInterrupt:
        return 130
    except (LoadRefused, LoadFailed) as exc:
        print(f"the leg's project cannot be built: {exc}", file=sys.stderr)
        return 2


def _run_leg(leg: Leg, probe: SmokeProbe, run_dir: Path, args) -> int:
    run_dir = Path(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    # The project, once per run directory (a shared run directory holds the
    # sharing leg's project: D2). Built when no project is there yet; a
    # run directory whose project exists -- of any recipe -- is kept.
    if not _loaded(run_dir):
        projects.build(leg.recipe, run_dir / "project")
        # The marker lives beside the project: inside it, a bare recipe's
        # git status would no longer be clean.
        (run_dir / ".built").write_text("built\n", encoding="utf-8")
    _write_world_plan(probe, leg, run_dir)
    # The plugin copy, once, before the strip (D2; 5.3): a target stripped
    # from a copy this leg made, no symlink.
    source = args.plugin or str(NEXT / "plugins" / "vsdd-factory")
    _plugin_copy(run_dir, {"plugin_source": source, "refresh_plugin": False})
    for relative in leg.strip:
        from tests.e2e.smoke.runner import strip_from

        strip_from(run_dir / "plugin", relative)
    # The leg's prepare, once per run directory (rn::sequence: a resume
    # does not run it twice).
    if leg.prepare is not None and not (run_dir / ".prepared").exists():
        leg.prepare(run_dir)
        (run_dir / ".prepared").write_text("prepared\n", encoding="utf-8")
    _write_run_record(leg, run_dir)
    options = {
        "plugin_source": source,
        "claude_bin": args.claude,
        "claude_home": args.claude_home or None,
        "timeout_seconds": _seconds(leg, getattr(args, "slow", 1.0)),
        "budget_usd": leg.budget_usd,  # booked for a killed attempt (RE 3.1)
        "cost_usd": leg.budget_usd,  # booked when the result names no cost
        # D3: the stop file, answered as the time limit is.
        "watch": _watch(run_dir, leg),
        "watch_every": 0.25,
        "kill_name": "stopped",
        # The leg's own system-prompt addition, the driver's argv carries
        # (ORCH-313): empty for every leg whose probe names none.
        "system_prompt": leg.system_prompt,
        "plan_env": {
            "SMOKE_WORLD": str(run_dir / "world"),
            "SMOKE_LEG": leg.name,
            # The project path as the runner spells it: the world's session
            # folder slug is built from it (item 55), never from getcwd's
            # own spelling of the same directory.
            "SMOKE_PROJECT": str(run_dir / "project"),
        },
    }
    driver_probe = _driver_form(leg, probe, run_dir)
    attempt = run_attempt(driver_probe, run_dir, options)
    warning = _copy_main_transcript(run_dir, attempt)
    # The leg's own final entry, beside the run record: in a shared run
    # directory the runner reads this, not run.json's last entry (5.2). A
    # transcript the copy could not take rides in the entry as its warning,
    # for the runner to surface in the tier's record (ORCH-310).
    _atomic_json(
        run_dir / f"leg-{leg.name}-final.json",
        {
            "n": attempt.n,
            "exit_code": attempt.exit_code,
            "session_id": attempt.session_id,
            "killed": attempt.killed,
            "kill": attempt.kill,
            "cost_usd": attempt.cost_usd,
            "timed_out": bool(attempt.killed and not attempt.kill),
            "transcript_warning": warning,
        },
    )
    return 0


def _driver_form(leg: Leg, probe: SmokeProbe, run_dir: Path):
    """The driver's ``Probe`` form of the leg: the fields
    ``run_attempt`` reads, the leg's values in them (RE 3.1). The prompt's
    ``{project}`` stands for the run directory's project."""
    from tests.e2e.probe import Probe

    return Probe(
        name=f"{probe.id}.{leg.name}",
        prompt=leg.prompt.replace("{project}", str(run_dir / "project")),
        overlay=leg.recipe,
        workflow=leg.workflow,
        allowed_tools=leg.tools,
        budget_usd={"*": leg.budget_usd},
        timeout_minutes={"*": leg.minutes},
        agent_budget=DRIVER_AGENT_BUDGET,
        env=dict(leg.env),
        checks=[],
    )


def _write_world_plan(probe: SmokeProbe, leg: Leg, run_dir: Path) -> None:
    """The probe's ``WORLD`` plan for the leg, written where the world
    reads it, with ``{project}`` spelled out."""
    plan = dict(getattr(probe, "_world", {}).get(leg.name, {}))
    directory = run_dir / "world"
    directory.mkdir(parents=True, exist_ok=True)
    text = json.dumps(plan, indent=2).replace("{project}", str(run_dir / "project"))
    (directory / f"{leg.name}.json").write_text(text + "\n", encoding="utf-8")


def _watch(run_dir: Path, leg: Leg):
    """The runner's stop: the file ``<run dir>/stop-<leg>`` (D3)."""
    stop_file = Path(run_dir) / f"stop-{leg.name}"

    def _watch(run_dir_, _attempt_dir):
        return "kill" if stop_file.is_file() else ""

    return _watch


def _seconds(leg, slow: float) -> float:
    """The leg's time cap in seconds: its minutes, stretched by ``--slow``
    (ORCH-315, for a loaded model server). The factor touches no dollar
    cap."""
    return float(leg.minutes) * float(slow) * 60.0


def _write_run_record(leg: Leg, run_dir: Path) -> None:
    """The run record the driver reads its cap and the workflow's file
    from (D2), written atomically, read fresh each time. In a shared run
    directory the sharer's child writes run.json three times -- its entry,
    its agent count, its origin verdict -- and the first leg is stopped
    only when the sharer's final file stands (5.2, probe 10, ORCH-823), so
    the writes of one run directory do not ordinarily meet; what can still
    meet goes through one temporary name, run.json.tmp, and a write that
    reads the record fresh keeps another writer's entry (no lock)."""
    path = run_dir / "run.json"
    record = {}
    if path.is_file():
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            record = {}
    if not record:
        record = {"attempts": [], "cost_usd": 0.0, "warnings": []}
    record.setdefault("probe", leg.name)
    record["tier"] = "cheap"
    record["budget_usd"] = float(leg.budget_usd)
    record["workflow"] = leg.workflow
    tmp = path.with_name("run.json.tmp")
    tmp.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _copy_main_transcript(run_dir: Path, attempt) -> str:
    """The main transcript, copied to ``attempt-<n>/main.jsonl`` when the
    leg ends (D4), so ``--assert-only`` works after the removal of the
    session records. Found by the session id under ``<home>/projects/*/``
    (ORCH-310), through the runner's one lookup ``session_records`` -- the
    removal's symlink rule with it, a symlinked transcript found as itself
    and never copied (e2e-smoke-owed-C1-6). None found, no copy; more than
    one, no copy. Returns the warning to carry in the leg's final entry,
    ``""`` when the copy stands or no session was made."""
    if not attempt.session_id:
        return ""
    home = _home_of(attempt)
    if home is None:
        return ""
    found = session_records(home, attempt.session_id)
    if len(found) > 1:
        warning = (
            "the main transcript stands in more than one project folder of "
            f"{home}/projects/: {', '.join(str(one) for one in found)}: not copied"
        )
    elif not found:
        return ""
    elif found[0].is_symlink():
        warning = (
            f"the main transcript {found[0]} is a symlink: not copied, the "
            "link's target with it"
        )
    else:
        shutil.copy2(found[0], attempt.directory / "main.jsonl")
        return ""
    print(warning, file=sys.stderr)
    return warning


def _home_of(attempt):
    try:
        command = json.loads((attempt.directory / "command.json").read_text(encoding="utf-8"))
        home = command.get("claude_home") or ""
        return Path(home) if home else None
    except (OSError, json.JSONDecodeError):
        return None


def _loaded(run_dir: Path) -> bool:
    """The run directory's project is this runner's own build: the marker
    the leg child lays beside it (5.2: a stranger's project is rebuilt)."""
    return (Path(run_dir) / ".built").is_file()


def _atomic_json(path: Path, data) -> None:
    tmp = Path(path).with_name(Path(path).name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _load_module(path: str):
    spec = importlib.util.spec_from_file_location("vsdd_smoke_probe_file", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _parse(argv):
    parser = argparse.ArgumentParser(prog="leg.py", description=__doc__)
    parser.add_argument("probe_file")
    parser.add_argument("leg_name")
    parser.add_argument("run_dir")
    parser.add_argument("--claude", default="claude")
    parser.add_argument("--claude-home", default="")
    parser.add_argument("--plugin", default="")
    parser.add_argument("--slow", type=float, default=1.0)
    return parser.parse_args(argv)


if __name__ == "__main__":
    sys.exit(main())
