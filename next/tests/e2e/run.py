#!/usr/bin/env python3
"""The driver of the first headless run: one command that loads, starts
``claude -p``, waits, checks and diagnoses (plan first-run.md 3.4, 3.5, 3.7;
ORDER-6 section 7).

    cd next && uv run --no-sync python -B tests/e2e/run.py story \\
        [--dir D] [--tier cheap|roster|<model[:effort]>] [--budget USD]
        [--total USD] [--timeout MIN] [--assert-only] [--user-settings]
        [--refresh-plugin] [--claude BIN] [--claude-home H]

Exit 0: every counted check passed. Exit 1: the session or a check failed.
Exit 2: refused to start. One run of the command is one attempt (D14), with
one exception (PR7-6): a launch the main session improvised is a failed
attempt of its own, and the driver starts a fresh attempt inside the cap.
The driver never resumes after any other failure: the resume line tells the
command.

The run directory is under $HOME (decision D5, PR3-1): a project file under
a temp tree of Claude Code is not loaded into a headless session.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import secrets
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

PROBE_MODULE = Path(__file__).resolve().parent

if __package__ in (None, ""):
    # E2RUN-1: run as a script, run.py puts both the plugin's py directory
    # and next/ itself on sys.path -- the `tests.` imports die with
    # `ModuleNotFoundError: No module named 'tests'` when only the plugin's
    # py directory is there (next/ is on the path only in-process, under
    # pytest).
    _next = PROBE_MODULE.parent.parent
    sys.path.insert(0, str(_next / "plugins" / "vsdd-factory" / "py"))
    sys.path.insert(0, str(_next))

from tests.e2e import legs  # noqa: E402
from tests.e2e.fixtures.load import load  # noqa: E402
from tests.e2e.probe import (  # noqa: E402
    Evidence,
    Result,
    _attempt_dirs,
    _plugin_copy,
    collect,
    run_attempt,
    run_checks,
)
from tests.e2e.probes.story import (  # noqa: E402
    BUDGET_USD,
    MAX_TOTAL_USD,
    TIMEOUT_MINUTES,
    PROBE,
)


def _roster_min_claude_code() -> str:
    """The roster's floor, read from tests/lint/roster.toml (one fact one
    place). A missing or malformed roster is loud (S6R-first-run-22): a
    silent fallback would hold every run to a stale floor."""
    import tomllib

    path = PROBE_MODULE.parent.parent / "tests" / "lint" / "roster.toml"
    return str(tomllib.loads(path.read_text(encoding="utf-8"))["platform"]["min_claude_code"])


MIN_CLAUDE_CODE = _roster_min_claude_code()  # the roster is the one source (S6R-first-run-22)
PROVEN_VERSION = "2.1.332"  # the version the platform record was made on

_RUN_GLUE = "story"  # the probe's name in the command


def main(argv: list[str] | None = None) -> int:
    args = _parse(argv)
    run_dir = _run_directory(args.dir)
    # Whether this call found no run.json when it started: the PR7-6 retry
    # belongs to the call that created the run, never to a resume
    # (S6R-first-run-C1-3).
    fresh_start = not (run_dir / "run.json").is_file()
    record = _run_record(run_dir, args)  # in memory only until every refusal passes
    if not args.tier:
        # The tier is the run's own on a resume, `cheap` on a fresh run
        # (S6R-first-run-3); only an explicit --tier that differs is refused.
        args.tier = str(record.get("tier") or "cheap")
    # The leg (D1): the flags' own while the run holds no attempt (a fresh
    # run, or a run directory that holds none yet), the stored one on a
    # resume -- a resume under another leg is refused (row 9).
    leg = (
        legs.leg_of(**legs.values_of(args)) if not record.get("attempts")
        else legs.stored(run_dir)
    )

    # Refusals (exit 2), in order, before every attempt. Rows 1 to 3 and the
    # leg's rows hold before anything is created; the fixture loads; then
    # rows 4 to 8 are made against the loaded project before every
    # run_attempt (S6R-first-run-4), so the sandbox and the plugin validate
    # are never skipped by a run whose project did not exist yet.
    problems = _refusal_problems_early(args, run_dir, record)
    if problems:
        for problem in problems:
            print(problem, file=sys.stderr)
        return 2
    probe = legs.probe_for(leg, run_dir)
    # The kill is armed only while the run holds no attempt (5.2). A resume
    # that owes the leg its second attempt (RE 4.5) carries the restart
    # watch instead, never the kill.
    options = _options(args, run_dir)
    if not record.get("attempts"):
        options.update(legs.attempt_options(leg, run_dir, 1))
    elif legs.resume_restart_due(run_dir):
        options.update(legs.attempt_options(leg, run_dir, 2))
    if not problems and not args.assert_only and not _project_loaded(run_dir):
        problems = _load_problems(run_dir, args, leg)
    if not problems and not args.assert_only:
        _plugin_copy(run_dir, options)  # the copy row 6 validates with (D6)
        problems = _refusal_problems_late(args, run_dir, record)
    if problems:
        for problem in problems:
            print(problem, file=sys.stderr)
        return 2
    # The caps this run serves with, stored and read back on every attempt
    # (S6R-first-run-3): a flag raise, such as --total after a budget stop,
    # is remembered with the run.
    record["budget_usd"] = _session_budget(args, record)
    record["total_usd"] = _total_cap(args, record)
    record["timeout_minutes"] = _timeout_minutes(args, record)
    if not record.get("attempts") and leg:
        record["leg"] = legs.values_of(args)  # absent for the default leg (3.2)
    _save_run_record(run_dir, record)  # tier, budget, total, timeout, version

    evidence = collect(run_dir)
    if not args.assert_only:
        # E2RUN-7: a further attempt in the same run directory loads the
        # memory of the run's project slug. Warn loudly, naming the files;
        # the driver deletes nothing under the person's home.
        for warning in _memory_warnings(run_dir, options):
            print(warning, file=sys.stderr)
        attempt = run_attempt(probe, run_dir, options)
        # ORCH-1859 (D2): a file of the attempt the driver has just run that
        # stands and cannot be read is a fault the command names, never a
        # traceback -- the collection and the checks keep their loud
        # readers (a check that cannot read answers ``not measurable``),
        # and the command answers with one named sentence, a report that
        # says which file, and a non-zero end. Guarded by tests/unit/
        # test_co_final_product_395_round.py::
        # test_the_drivers_command_ends_whatever_the_read_answers
        # [events000/stderr000/payload000], beside
        # ..._the_fault_report_names_the_file.
        try:
            evidence = collect(run_dir)
            print(f"attempt-{attempt.n} exited {attempt.exit_code} in {attempt.seconds:.0f}s")
        except OSError as exc:
            return _unreadable_records(run_dir, evidence, leg, exc)

        # PR7-6: an improvised launch is a failed attempt with its own cause;
        # one fresh attempt inside the cap, then the checks speak. The retry
        # is the creating call's own (S6R-first-run-C1-3), and rows 4 to 8
        # are made again before it (S6R-first-run-4).
        results = run_checks(evidence, probe.checks)
        if _improvised(evidence) and fresh_start:
            record = _run_record(run_dir, args)
            late = _refusal_problems_late(args, run_dir, record)
            if late:
                for problem in late:
                    print(problem, file=sys.stderr)
            else:
                print("the main session improvised a script; starting one more attempt")
                # The retry is attempt 2 (5.2): the kill is not re-armed for
                # it -- it carries the kill's restart watch or none
                # (WR-e2e-story-11).
                retry_options = dict(options)
                retry_options.update(legs.attempt_options(leg, run_dir, 2))
                # The retry is an attempt in an existing run directory, right
                # after an improvised session -- the kind that wrote run 1's
                # memory note: it is warned about the memory like the first
                # attempt was (E2RUN-7).
                for warning in _memory_warnings(run_dir, retry_options):
                    print(warning, file=sys.stderr)
                run_attempt(probe, run_dir, retry_options)
                try:
                    evidence = collect(run_dir)
                except OSError as exc:
                    return _unreadable_records(run_dir, evidence, leg, exc)
        elif attempt.kill:
            # The kill fired (5.2): the kill.json is written -- it waits for
            # the run lock -- and attempt 2 is started by the same call,
            # carrying the kill's restart watch. A lock still held after the
            # wait starts nothing: the leg fails, and the printed resume
            # line's row 7 releases the lock on a person's terminal.
            _after_the_kill(args, run_dir, leg, probe, attempt)
            try:
                evidence = collect(run_dir)
            except OSError as exc:
                return _unreadable_records(run_dir, evidence, leg, exc)

    try:
        results = run_checks(evidence, probe.checks)
        report = _report(evidence, results, leg)
    except OSError as exc:
        return _unreadable_records(run_dir, evidence, leg, exc)
    report_path = evidence.last.directory / "report.json" if evidence.attempts else run_dir / "report.json"
    _atomic_json(report_path, report)
    _print_report(evidence, report)
    return 0 if report["ok"] else 1


def _unreadable_records(run_dir: Path, evidence: Evidence, leg: str,
                        exc: OSError) -> int:
    """ORCH-1859 (D2): the driver's end where a file of the attempt it has
    just run stands and cannot be read -- the event log and the attempt's
    stderr.txt among the seats of :func:`tests.e2e.probe._read_quiet`. One
    named sentence with the file's path is printed, a report that names the
    fault is written, and the command ends non-zero, never by a traceback;
    a lost origin verdict reads not_stored and never passes. The report is
    written to the attempt just run -- the newest one on disk, never to the
    evidence gathered before that attempt (co-final-product-395-C1-1) --
    and its attempts and totals are read from run.json's entries, which
    stand whatever the attempt's own files answer. Guarded by tests/unit/
    test_co_final_product_395_round.py::
    test_the_drivers_command_ends_whatever_the_read_answers
    [events000/stderr000/payload000], ..._the_fault_report_names_the_file
    and ..._the_fault_report_lands_in_the_attempt_just_run."""
    path = str(getattr(exc, "filename", "") or "") or str(exc)
    sentence = f"the attempt's records cannot be read: {path}"
    dirs = _attempt_dirs(run_dir)
    report_path = (dirs[-1] / "report.json") if dirs else (run_dir / "report.json")
    try:
        record = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        record = {}
    entries = [one for one in record.get("attempts") or [] if isinstance(one, dict)]
    report = {
        "probe": PROBE.name,
        "tier": evidence.tier,
        "leg": leg,
        "ok": False,
        "failed": ["records_unreadable"],
        "improvised": 0,
        "attempts": entries,
        "checks": [],
        "slow_hook_lines": 0,
        "left_outside": [],
        "totals": {
            "cost_usd": round(float(record.get("cost_usd") or 0.0), 4),
            "agent_starts": sum(int(one.get("agent_starts") or 0) for one in entries),
        },
        "fault": sentence,
    }
    _atomic_json(report_path, report)
    print(sentence, file=sys.stderr)
    return 1


def _parse(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="run.py", description=__doc__)
    parser.add_argument("probe", nargs="?", default="story")
    parser.add_argument("--dir", default="")
    # Default None, not cheap: a resume takes the run's own tier, and only
    # an explicit --tier that differs is refused (S6R-first-run-3).
    parser.add_argument("--tier", default=None)
    parser.add_argument("--budget", type=float, default=None)
    parser.add_argument("--total", type=float, default=None)
    parser.add_argument("--timeout", type=float, default=None)
    # The leg's flags (plan e2e-story.md 3.1): one leg is flags on this one
    # command line (D1).
    parser.add_argument("--mode", default="")
    parser.add_argument("--kill", default="")
    parser.add_argument("--slow-gate", type=float, default=0.0)
    parser.add_argument("--spikes", default="none")
    parser.add_argument("--holdout", action="store_true")
    # The behind-flag leg's own flag: nothing when it is parsed; the leg
    # rows and the loader read it (flags-duties.md C2).
    parser.add_argument("--overlay", default="")
    parser.add_argument("--assert-only", action="store_true")
    parser.add_argument("--user-settings", action="store_true")
    parser.add_argument("--refresh-plugin", action="store_true")
    parser.add_argument("--claude", default="claude")
    parser.add_argument("--claude-home", default="")
    args = parser.parse_args(argv)
    if args.probe != _RUN_GLUE:
        parser.error(f"unknown probe {args.probe!r}: only 'story' is built")
    if args.tier is not None and args.tier != "roster" and not re.fullmatch(
        r"[a-z0-9.:-]+", args.tier
    ):
        parser.error(f"unusable tier {args.tier!r}")
    return args


# --------------------------------------------------------------------------
# The run directory


def _run_directory(given: str) -> Path:
    if given:
        return Path(given).expanduser()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    return Path.home() / ".cache" / "vsdd-factory" / "e2e" / f"{_RUN_GLUE}-{stamp}-{secrets.token_hex(2)}"


def _project_loaded(run_dir: Path) -> bool:
    return (run_dir / "project" / ".factory" / "factory.toml").is_file()


def _run_record(run_dir: Path, args) -> dict:
    """The run record in memory: loaded when the directory holds one, else
    the fresh defaults of the tier. The budget, the total and the time limit
    are stored here and read back on every attempt (S6R-first-run-3)."""
    path = run_dir / "run.json"
    if path.is_file():
        record = json.loads(path.read_text(encoding="utf-8"))
        if args.tier and not record.get("tier"):
            record["tier"] = args.tier
        return record
    return {
        "probe": PROBE.name,
        "tier": args.tier or "cheap",
        "budget_usd": _fresh_value(args.budget, BUDGET_USD, args.tier or "cheap"),
        "total_usd": _fresh_value(args.total, MAX_TOTAL_USD, args.tier or "cheap"),
        "timeout_minutes": _fresh_value(args.timeout, TIMEOUT_MINUTES, args.tier or "cheap"),
        "claude_version": "",
        "attempts": [],
        "cost_usd": 0.0,
        "warnings": [],
    }


def _fresh_value(given, table: dict, tier: str):
    return float(given) if given else PROBE.for_tier(table, tier)


def _save_run_record(run_dir: Path, record: dict) -> None:
    run_dir.mkdir(parents=True, exist_ok=True)
    _atomic_json(run_dir / "run.json", record)


def _atomic_json(path: Path, data) -> None:
    """Write through a temporary file and rename: a kill mid-write cannot
    leave truncated JSON that breaks every later command (S6R-first-run-21)."""
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _session_budget(args, record: dict | None = None) -> float:
    """This attempt's session cap: ``--budget`` when given, else what run.json
    stored, else the tier table (S6R-first-run-3)."""
    if args.budget:
        return float(args.budget)
    stored = (record or {}).get("budget_usd")
    if stored:
        return float(stored)
    return float(PROBE.for_tier(BUDGET_USD, args.tier))


def _total_cap(args, record: dict | None = None) -> float:
    if args.total:
        return float(args.total)
    stored = (record or {}).get("total_usd")
    if stored:
        return float(stored)
    return float(PROBE.for_tier(MAX_TOTAL_USD, args.tier))


def _timeout_minutes(args, record: dict | None = None) -> float:
    if args.timeout:
        return float(args.timeout)
    stored = (record or {}).get("timeout_minutes")
    if stored:
        return float(stored)
    return float(PROBE.for_tier(TIMEOUT_MINUTES, args.tier))


# --------------------------------------------------------------------------
# Refusals (exit 2)


def _refusal_problems_early(args, run_dir: Path, record: dict) -> list[str]:
    """Rows 1 to 3 of 3.4: the claude version, build drift, the directory.
    Nothing has been created when they fail (S6R-first-run-5)."""
    # The run.json the refusals themselves record warnings into is not what
    # freshness reads: a fresh run is one that arrived without one.
    fresh = not (run_dir / "run.json").is_file()
    problems: list[str] = []

    # 1. the claude version against the roster's floor.
    version = _claude_version(args.claude)
    if version is None:
        problems.append(f"`{args.claude} --version` printed no version")
    else:
        record["claude_version"] = version  # stored on save (S6R-first-run-24)
        if _version_tuple(version) < _version_tuple(MIN_CLAUDE_CODE):
            problems.append(
                f"claude {version} is below the roster's min_claude_code {MIN_CLAUDE_CODE}"
            )
        elif version != PROVEN_VERSION:
            record.setdefault("warnings", []).append(
                f"claude {version} is not the version the platform record was made on "
                f"({PROVEN_VERSION})"
            )

    # 2. build drift, or the workflow file missing (fresh run or refresh).
    if fresh or args.refresh_plugin:
        workflow = _plugin_source(args) / "workflows" / "story.js"
        if not workflow.is_file():
            problems.append(f"the plugin holds no workflows/story.js: {_plugin_source(args)}")
        else:
            drifted = _build_drift()
            if drifted:
                problems.append(f"tools/build.py --check reports drift: {drifted}")

    # 3. --dir the loader would refuse, unless it holds a run.json.
    if args.dir and fresh:
        problem = _directory_problem(run_dir)
        if problem:
            problems.append(problem)

    # Row 9's leg rows: an unknown mode, kill or spikes value; `ciwait`
    # without `--mode pr`; a resume under another leg.
    problems.extend(legs.refusals(args, run_dir))
    return problems


def _refusal_problems_late(args, run_dir: Path, record: dict) -> list[str]:
    """Rows 4 to 8 of 3.4, made against the loaded project and the plugin
    copy before every attempt (S6R-first-run-4)."""
    fresh = not (run_dir / "run.json").is_file()
    problems: list[str] = []

    # A resume at another tier than the run's is refused (S6R-first-run-3).
    if not fresh and args.dir and record.get("tier") and args.tier != record["tier"]:
        problems.append(
            f"the run's tier is {record['tier']!r}; --tier {args.tier!r} would resume it "
            "under another tier"
        )

    # 4. the sandbox, this process (item 41): a write into .git/worktrees/.
    if (run_dir / "project" / ".factory").is_dir():
        problem = _process_sandboxed(run_dir)
        if problem:
            problems.append(problem)

    # 5. the sandbox, the session (a settings file sets sandbox.enabled).
    project = run_dir / "project"
    files = [project / ".claude" / "settings.json", project / ".claude" / "settings.local.json"]
    if args.user_settings:
        files.append(Path.home() / ".claude" / "settings.json")
    for path in files:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if (data.get("sandbox") or {}).get("enabled"):
            problems.append(
                f"{path} sets sandbox.enabled: the run needs the sandbox off "
                "(item 41); the driver passes --settings for that"
            )

    # 6. the plugin must validate the project.
    if _project_loaded(run_dir):
        code, _out, err = _validate_with_plugin(run_dir)
        if code != 0:
            problems.append(f"the plugin refuses the loaded project: {err.strip()[:400]}")

    # 7. resume: the last attempt's pid alive, or the run lock held.
    if args.dir and record.get("attempts"):
        problems.extend(_resume_problems(run_dir))

    # 8. the cost so far plus this attempt's cap over the total (D14).
    if not _within_total(args, record):
        spent = sum(float(a.get("cost_usd") or 0) for a in record.get("attempts", []))
        problems.append(
            f"the cost so far (${spent:.2f}) plus this attempt's cap "
            f"${_session_budget(args, record):.2f} is over the total "
            f"${_total_cap(args, record):.2f}: pass --total"
        )
    return problems


def _claude_version(binary: str) -> str | None:
    try:
        done = subprocess.run(
            [binary, "--version"], capture_output=True, text=True, timeout=60,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    match = re.search(r"(\d+\.\d+\.\d+)", done.stdout + done.stderr)
    return match.group(1) if match else None


def _version_tuple(version: str) -> tuple:
    return tuple(int(part) for part in version.split(".")[:3])


def _plugin_source(_args=None) -> Path:
    """The plugin the run copies: the repository's own (decision D6)."""
    return PROBE_MODULE.parent.parent / "plugins" / "vsdd-factory"


def _build_drift() -> str:
    done = subprocess.run(
        [sys.executable, "-B", "tools/build.py", "--check"],
        cwd=PROBE_MODULE.parent.parent, capture_output=True, text=True, timeout=300,
    )
    if done.returncode != 0:
        return (done.stdout + done.stderr).strip()[:400]
    return ""


def _load_problems(run_dir: Path, args, leg: str = "") -> list[str]:
    """The fixture load, made before rows 4 to 8 (S6R-first-run-4): a load
    failure is a loud refusal naming the step, and a wall the sandbox put up
    is named as the sandbox (a PermissionError rises out of the loader's own
    git and file steps before any refusal row runs). The leg's arguments
    (R2) shape the load -- the remote form and the keys of the `pr` legs,
    the sample's spike limits and the holdout fragment of `plain` -- and its
    after-load rows seed the double. The values are THIS call's
    (``legs.values_of(args)``): a fresh run's run.json is written only after
    the load, so the stored record cannot hold them yet
    (WR-e2e-story-1)."""
    from tests.e2e.fixtures.load import LoadFailed, LoadRefused

    record = _run_record(run_dir, args)
    # The values the load takes: the stored leg's on a resume -- the refusals
    # have refused any explicit difference -- else this call's, whose record
    # is written only after the load (WR-e2e-story-1).
    values = record.get("leg") or legs.values_of(args)
    try:
        if leg == "behind-flag":
            from tests.e2e.fixtures import flag_layer

            summary = flag_layer.load(run_dir / "project",
                                      **legs.load_arguments(leg, run_dir, values))
        else:
            summary = load(PROBE.overlay, run_dir / "project",
                           **legs.load_arguments(leg, run_dir, values))
    except LoadRefused as exc:
        return [f"load: {exc}"]
    except LoadFailed as exc:
        return [_load_problem_line(f"{exc.step}: {exc.reason}")]
    except OSError as exc:
        return [_load_problem_line(str(exc))]
    print(f"loaded {summary['story']} in {summary['directory']}")
    legs.after_load(leg, run_dir)
    return []


def _after_the_kill(args, run_dir: Path, leg: str, probe, attempt) -> None:
    """The kill leg's same-call restart (5.2): the snapshot waits for the
    run lock and writes kill.json; attempt 2, with the kill's restart
    watch, starts only when the lock came free."""
    from tests.e2e import kills

    kill = kills.KILLS.get(attempt.kill)
    if kill is None:
        return
    snapshot = kills.snapshot(run_dir, attempt, kill)
    if snapshot["lock"]:
        print(
            f"the run lock is still held {kills.LOCK_WAIT} s after the kill; "
            "the resume line below releases it on a terminal"
        )
        return
    _start_attempt(args, run_dir, leg, probe, 2,
                   f"the {attempt.kill} kill fired; starting attempt 2")


def _start_attempt(args, run_dir: Path, leg: str, probe, n: int, message: str) -> None:
    """One more attempt of a leg, announced, but only when the late refusal
    rows (4 to 8) hold against the run as it now stands (S6R-first-run-4,
    WR-e2e-story-11: a kill's restart is no licence to skip them); its
    options carry the leg's watch for the attempt number."""
    record = _run_record(run_dir, args)
    problems = _refusal_problems_late(args, run_dir, record)
    if problems:
        for problem in problems:
            print(problem, file=sys.stderr)
        return
    options = _options(args, run_dir)
    options.update(legs.attempt_options(leg, run_dir, n))
    for warning in _memory_warnings(run_dir, options):
        print(warning, file=sys.stderr)
    print(message)
    run_attempt(probe, run_dir, options)


def _load_problem_line(reason: str) -> str:
    """One load-failure line; a write wall of the sandbox (item 41) is the
    sandbox refusal, not a bare step failure (S6R-first-run-4)."""
    lowered = reason.lower()
    if "operation not permitted" in lowered or "permission denied" in lowered:
        return (
            "sandbox: the fixture load could not write ("
            + reason
            + "); run the driver from a shell outside the Bash sandbox (item 41)"
        )
    return f"load: {reason}"


def _directory_problem(run_dir: Path) -> str | None:
    """Row 3 is the loader's own refusal, one definition of it
    (S6R-first-run-5): characters, non-empty, inside a git work tree."""
    from tests.e2e.fixtures.load import LoadRefused, _refuse_bad_directory

    try:
        _refuse_bad_directory(run_dir)
    except LoadRefused as exc:
        return str(exc)
    return None


def _process_sandboxed(run_dir: Path) -> str | None:
    done = subprocess.run(
        ["git", "-C", "project/.factory", "rev-parse", "--absolute-git-dir"],
        cwd=run_dir, capture_output=True, text=True,
    )
    if done.returncode != 0:
        return None  # no state worktree yet: nothing the wall bites on
    target = Path(done.stdout.strip()) / "probe-write"
    try:
        target.write_text("probe", encoding="utf-8")
        target.unlink()
    except OSError as exc:
        return (
            "sandbox: this process cannot write into the state worktree "
            f"({exc}); run the driver from a shell outside the Bash sandbox (item 41)"
        )
    return None


def _validate_with_plugin(run_dir: Path) -> tuple[int, str, str]:
    bin_vsdd = run_dir / "plugin" / "bin" / "vsdd"
    if not bin_vsdd.is_file():
        return 2, "", f"no bin/vsdd in the plugin copy ({bin_vsdd})"
    done = subprocess.run(
        ["sh", str(bin_vsdd), "-C", str(run_dir / "project"), "validate", "--json"],
        capture_output=True, text=True, timeout=300,
    )
    return done.returncode, done.stdout, done.stderr


def _resume_problems(run_dir: Path) -> list[str]:
    """Row 7: a live session is not offered a broken lock (return at once);
    a held lock is released through the run's own plugin copy (decision D6),
    with this terminal's standard input, and its message is what the person
    answers to (S6R-first-run-6)."""
    problems: list[str] = []
    attempts = sorted(
        (path for path in run_dir.glob("attempt-*") if path.is_dir()),
        key=lambda path: int(path.name.rsplit("-", 1)[-1]),
    )
    if attempts:
        pid_file = attempts[-1] / "pid"
        if pid_file.is_file():
            pid = pid_file.read_text(encoding="utf-8").strip()
            if pid and _pid_alive(int(pid)):
                return [f"the last attempt's pid {pid} is still alive"]
    if not _run_lock_held(run_dir / "project"):
        return problems
    done = subprocess.run(
        ["sh", str(run_dir / "plugin" / "bin" / "vsdd"), "-C", str(run_dir / "project"),
         "lock", "release", "--force"],
        timeout=300,
    )
    if done.returncode != 0:
        problems.append("vsdd lock release --force was refused; run it in a terminal: "
                        f"exit {done.returncode}")
    return problems


def _run_lock_held(project: Path) -> bool:
    """A store error surfaces (S6R-first-run-6): skipping the refusal
    silently would resume over a live run."""
    from vsdd.state.locks import lock_entries

    return bool(lock_entries(project))


def _pid_alive(pid: int) -> bool:
    try:
        done = subprocess.run(["ps", "-p", str(pid)], capture_output=True, timeout=30)
        return done.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def _within_total(args, record: dict) -> bool:
    spent = sum(float(a.get("cost_usd") or 0) for a in record.get("attempts", []))
    return spent + _session_budget(args, record) <= _total_cap(args, record)


# --------------------------------------------------------------------------
# The work


def _options(args, run_dir: Path) -> dict:
    record = _run_record(run_dir, args)
    return {
        "claude_bin": args.claude,
        "claude_home": args.claude_home or None,  # never a default home (S6R-first-run-1)
        "plugin_source": _plugin_source(args),
        "timeout_seconds": _timeout_minutes(args, record) * 60,
        "budget_usd": _session_budget(args, record),
        "refresh_plugin": args.refresh_plugin,
        "user_settings": args.user_settings,
    }


def _improvised(evidence: Evidence) -> bool:
    """Whether the run's last attempt launched a script of its own instead
    of the plugin's workflow (item 49)."""
    from tests.e2e.probe import _improvised_attempt

    return bool(evidence.attempts) and _improvised_attempt(evidence, evidence.last)


def _report(evidence: Evidence, results: list[Result], leg: str = "") -> dict:
    counted = [r for r in results if r.counted]
    failed = [r.name for r in counted if not r.ok]
    attempts = [
        {
            "n": a.n,
            "session_id": a.session_id,
            "exit_code": a.exit_code,
            "killed": a.killed,
            "kill": a.kill,
            "num_turns": a.num_turns,
            "cost_usd": a.cost_usd,
            "seconds": round(a.seconds, 1),
            "cause": diagnose_one(evidence, a, results),
            "agent_starts": _attempt_agent_starts(evidence, a.n),
        }
        for a in evidence.attempts
    ]
    # Improvised launches are counted per attempt (S6R-first-run-8), not
    # per check result.
    from tests.e2e.probe import _improvised_attempt

    improvised = sum(1 for a in evidence.attempts if _improvised_attempt(evidence, a))
    return {
        "probe": PROBE.name,
        "tier": evidence.tier,
        "leg": leg,
        "ok": not failed,
        "failed": failed,
        "improvised": improvised,
        "attempts": attempts,
        "checks": [r._asdict() for r in results],
        "slow_hook_lines": _slow_hook_lines(evidence),
        "left_outside": _left_outside_lines(evidence),
        "totals": {
            "cost_usd": round(sum(a.cost_usd for a in evidence.attempts), 4),
            "agent_starts": _agent_starts(evidence),
        },
    }


def _slow_hook_lines(evidence: Evidence) -> int:
    from tests.e2e.probe import slow_hook_lines

    return slow_hook_lines(evidence.project)


def _left_outside_lines(evidence: Evidence) -> list[str]:
    """What the run left outside its directory (E2RUN-7): the session folder
    of the run's project slug in the claude home the attempt ran with, and
    the memory files in it. Named, never deleted."""
    from tests.e2e.probe import _claude_home, project_slug

    lines: list[str] = []
    seen: set[Path] = set()
    for attempt in evidence.attempts:
        home = _claude_home(evidence.run_dir, attempt.directory)
        if not home:
            continue
        folder = Path(home) / "projects" / project_slug(evidence.project)
        if not folder.is_dir() or folder in seen:
            continue
        seen.add(folder)
        # Only session folders are counted: the folder also holds memory/,
        # which is named beside them, not a session of the run (E2RUN-7).
        sessions = [
            path for path in sorted(folder.iterdir())
            if path.is_dir() and path.name != "memory"
        ]
        memory_dir = folder / "memory"
        memory = (
            sorted(path.name for path in memory_dir.iterdir() if path.is_file())
            if memory_dir.is_dir()
            else []
        )
        lines.append(
            f"left outside the run directory: {folder} "
            f"({len(sessions)} session folder(s), memory: "
            f"{', '.join(memory) if memory else 'none'})"
        )
    return lines


def _memory_warnings(run_dir: Path, options: dict | None = None) -> list[str]:
    """The loud warning before an attempt in an existing run directory
    (E2RUN-7): the memory files of the run's project slug, which the next
    session loads. A warning only -- the driver deletes nothing under the
    person's Claude Code home. The homes read are the ones the past
    attempts ran with and the one ``--claude-home`` names for the next."""
    from tests.e2e.probe import _attempt_dirs, _claude_home, _home_of_environ, project_slug

    if not (run_dir / "project").is_dir():
        return []
    homes: list[Path] = []
    given = (options or {}).get("claude_home")
    if given:
        homes.append(Path(given))
    for attempt_dir in _attempt_dirs(run_dir):
        home = _claude_home(run_dir, attempt_dir)
        if home and home not in homes:
            homes.append(home)
    if not homes:
        homes = [_home_of_environ()]
    warnings: list[str] = []
    for home in homes:
        memory = Path(home) / "projects" / project_slug(run_dir / "project") / "memory"
        if not memory.is_dir():
            continue
        files = sorted(path.name for path in memory.iterdir() if path.is_file())
        if not files:
            continue
        warnings.append(
            f"warning: {memory} holds {len(files)} memory file(s) the next attempt loads: "
            + ", ".join(files)
            + " (remove them or pass --claude-home; the driver deletes nothing "
            "under your home)"
        )
    return warnings


def _agent_starts(evidence: Evidence) -> int:
    from tests.e2e.probe import _agent_starts as starts

    total, _per = starts(evidence)
    return total


def _attempt_agent_starts(evidence: Evidence, n: int) -> int:
    from tests.e2e.probe import _agent_starts as starts

    _total, per = starts(evidence)
    return per.get(n, 0)


def diagnose_one(evidence: Evidence, attempt, results: list[Result]) -> str:
    """The one diagnoser, in 3.7's order (S6R-first-run-16): probe.py's
    ``diagnose_attempt``; the tested one is the one report.json prints."""
    from tests.e2e.probe import diagnose_attempt

    return diagnose_attempt(evidence, attempt, results)


def _print_report(evidence: Evidence, report: dict) -> None:
    print(json.dumps({key: report[key] for key in ("probe", "tier", "ok", "failed")}))
    for check in report["checks"]:
        mark = "ok" if check["ok"] else "FAIL"
        counted = "" if check["counted"] else " (reported, not counted)"
        print(f"  {mark} {check['name']}: {check['text']}{counted}")
    for line in report["left_outside"]:
        print(f"  {line}")
    if report["slow_hook_lines"]:
        print(f"  runner.slow lines: {report['slow_hook_lines']}")
    for attempt in report["attempts"]:
        print(
            f"attempt-{attempt['n']}: exit {attempt['exit_code']}, "
            f"{attempt['num_turns']} turn(s), cause {attempt['cause']}"
        )
        if attempt["cause"] == "inline_script":
            print("  the survey refused the main session's own script ([origin/not_shipped]): start the workflow by its command")
    if not report["ok"]:
        last = report["attempts"][-1] if report["attempts"] else None
        cause = last["cause"] if last else "unknown"
        _print_diagnosis(evidence)
        print(f"cause: {cause}")
        print(f"resume: uv run --no-sync python -B tests/e2e/run.py story --dir {evidence.run_dir}"
              + (" --total <USD>" if cause == "budget_stop" else ""))
    else:
        print(f"run directory: {evidence.run_dir}")


def _print_diagnosis(evidence: Evidence) -> None:
    """The diagnosis of 3.7, built from files alone (S6R-first-run-15): what
    the session answered, what the platform recorded, what the project's
    state says, and the last blocking events. A section that cannot be read
    prints nothing, never raises."""
    if not evidence.attempts:
        return
    attempt = evidence.last
    sections: list[str] = []
    result = attempt.result or {}
    sections.append(
        f"session: exit {attempt.exit_code}, subtype {result.get('subtype')!r}, "
        f"{attempt.num_turns} turn(s), cost ${attempt.cost_usd:.2f}"
        + (
            f", {len(result.get('permission_denials') or [])} denial(s)"
            if result.get("permission_denials")
            else ""
        )
    )
    for record in attempt.records:
        # The run record's own ending, named first, with the script's
        # summary (E2RUN-6): a denial of the main session's after-the-fact
        # command is not what stopped the run.
        outcome = record.get("result") or {}
        status = outcome.get("status")
        if status and status != "done":
            summary = str(outcome.get("summary", ""))[:200]
            sections.append(
                f"the workflow result is {status!r}"
                + (f": {summary}" if summary else "")
            )
        progress = [
            f"{entry.get('label', '')} ({entry.get('agentType', '')}, "
            f"{entry.get('model', '')}, {entry.get('state', '')})"
            for entry in record.get("workflowProgress", [])
            if any(entry.get(key) for key in ("label", "agentType", "model", "state"))
        ]
        if progress:
            sections.append("steps: " + "; ".join(progress))
        verdicts = outcome.get("verdicts")
        if verdicts:
            sections.append(f"verdicts: {json.dumps(verdicts)[:300]}")
        if record.get("status") == "killed":
            running = [
                entry.get("label", "")
                for entry in record.get("workflowProgress", [])
                if entry.get("state") not in (None, "done", "completed", "")
            ]
            sections.append(
                f"killed record: {record.get('error', '')!r}"
                + (f"; the step in progress: {', '.join(running)}" if running else "")
            )
    sections.extend(_project_state_sections(evidence))
    if attempt.session_id:
        sections.append(f"session id: {attempt.session_id}")
    # What the main session did beside the workflow: its refusals and its
    # own vsdd calls, printed as "also:" -- never the first cause
    # (E2RUN-6, E2RUN-4).
    for denial in (result.get("permission_denials") or [])[:5]:
        sections.append(f"also: denied: {json.dumps(denial)[:300]}")
    for agent, tool, text in _refused_triples(evidence):
        sections.append(f"also: refused step call: {agent} {tool}: {text[:200]}")
    own_calls = _own_vsdd_calls(evidence)
    if own_calls:
        sections.append("the main session's own vsdd calls: " + "; ".join(own_calls[:5]))
    events = _last_block_error_events(evidence)
    if events:
        sections.append("last events:")
        for line in events:
            sections.append(f"  {json.dumps(line)[:240]}")
    for section in sections:
        print(f"  # {section}")


def _refused_triples(evidence: Evidence):
    from tests.e2e.probe import _refused_step_calls

    if not evidence.attempts:
        return []
    return _refused_step_calls(evidence.last)


def _own_vsdd_calls(evidence: Evidence) -> list[str]:
    from tests.e2e.probe import _main_session_vsdd_calls

    if not evidence.attempts:
        return []
    return [call[:160] for call in _main_session_vsdd_calls(evidence.last)]


def _project_state_sections(evidence: Evidence) -> list[str]:
    sections: list[str] = []
    project = evidence.project
    try:
        from vsdd.state.locks import lock_entries
        from vsdd.state.runs import runs_list

        runs = runs_list(project)
        if runs:
            sections.append(f"vsdd run: {json.dumps(runs[-1])[:240]}")
        locks = lock_entries(project)
        if locks:
            sections.append(f"lock held: {json.dumps(locks[0])[:240]}")
    except Exception:
        pass
    try:
        from vsdd.state.decisions import decisions_list

        packets = [
            f"{kind}: .factory/cycles/{str(kind).rsplit('@', 1)[-1]}"
            f"/decisions/{str(kind).split('@', 1)[0]}.md"
            for kind, record in decisions_list(project)
            if record.get("status") == "open"  # only the open ones block (S6R-first-run-15)
        ]
        if packets:
            sections.append("open decisions: " + "; ".join(packets))
    except Exception:
        pass
    try:
        from vsdd.state.cycles import closure_find

        closure = closure_find(project, "story", "S-1.01") or {}
        delivery = closure.get("delivery") or {}
        sections.append(
            f"story: {closure.get('state')!r} at {closure.get('position')!r}, "
            f"delivery {delivery.get('state')!r}, detail {str(delivery.get('detail', ''))[:200]!r}"
        )
    except Exception:
        pass
    worktree = project / ".worktrees" / "S-1.01"
    if worktree.is_dir():
        head = _git_quiet(worktree, "rev-parse", "--short", "HEAD")
        status = _git_quiet(worktree, "status", "--porcelain")
        sections.append(
            f"worktree: head {head or '?'}"
            + (f", uncommitted: {status.splitlines()[:3]}" if status.strip() else "")
        )
    return sections


def _last_block_error_events(evidence: Evidence) -> list[dict]:
    from tests.e2e.probe import _event_lines

    # By severity, not by type: a block event is `rule.block` with severity
    # `block`, which a type-prefix test never matches (S6R-first-run-15).
    lines = [
        line for line in _event_lines(evidence.project) if line.get("severity") in ("block", "error")
    ]
    return lines[-10:]


def _git_quiet(tree: Path, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=tree, capture_output=True, text=True)
    return done.stdout if done.returncode == 0 else ""


# Public names of the driver's surface, each bound to the underscore function
# of the same name, signatures as at the base (RE 3.1: what e2e-smoke reads,
# held by sd::smoke_needs).


claude_version = _claude_version
version_tuple = _version_tuple
build_drift = _build_drift
plugin_source = _plugin_source
load_problem_line = _load_problem_line
process_sandboxed = _process_sandboxed


if __name__ == "__main__":
    sys.exit(main())
