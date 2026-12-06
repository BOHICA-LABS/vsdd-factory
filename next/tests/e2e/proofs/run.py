#!/usr/bin/env python3
"""One command that plays a proof (E3, E4; plan widen/wave-6/proof-drivers.md).

    cd next && uv run --no-sync python -B tests/e2e/proofs/run.py <proof> \\
        [--dir D] [--tier cheap|roster|<model[:effort]>] [--total USD]
        [--until COND] [--say TEXT] [--claude BIN] [--claude-home H]
        [--assert-only] [--list]

``<proof>`` is a name under ``tests/e2e/proofs/scripts/`` or a path to a
script. The command builds the script's recipe's project, then the driver
(:mod:`tests.e2e.proofs.driver`) plays the script: the turns a person types
first, then a loop that reads ``vsdd status --json`` and types a decision's
answer or ``/vsdd-factory:drive``. Every session is a
:func:`tests.e2e.probe.run_attempt`, so O-DRIVER judges each. One record,
``proof.json``, is written after every act.

Exit 0: the last goal held -- or ``--until`` held -- with ``origin.state``
``passed`` and every counted check passed. Exit 1: a stop, or the origin
not passed, or a counted check failed. Exit 2: refused before anything was
made. Exit 130: interrupted, the session ended and the record written.
"""

from __future__ import annotations

import argparse
import os
import re
import secrets
import shlex
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

PROOFS = Path(__file__).resolve().parent
NEXT = PROOFS.parents[2]

if __package__ in (None, ""):
    sys.path.insert(0, str(NEXT / "plugins" / "vsdd-factory" / "py"))
    sys.path.insert(0, str(NEXT))

from tests.e2e import run as RN  # noqa: E402
from tests.e2e.proofs import record as RC  # noqa: E402
from tests.e2e.proofs import script as SC  # noqa: E402
from tests.e2e.proofs.driver import (  # noqa: E402
    DEFAULT_CLAUDE, PYTEST_REFUSAL, Driver, Stop, play,
)
from tests.e2e.proofs.projects import Refused, build  # noqa: E402

SCRIPTS = PROOFS / "scripts"

USAGE = "usage: run.py <proof> [--dir D] [--tier TIER] [--total USD] [--until COND]"


def main(argv: list[str] | None = None) -> int:
    args = _parse(argv)
    # ORCH-417, ORCH-420 (WR-C1-1; widen-proof-drivers-r2-C2-1): under a
    # test the command never plays the default binary. The refusal judges
    # what the call was given -- no --claude, a bare program name, no
    # --claude-home -- never a comparison with the default's value, which a
    # drifted default would slip past. It stands before the script is
    # loaded, before the binary is asked for its version and before
    # anything is made; no variable switches it off -- the real tiers are
    # played from a shell or a workflow job, never under pytest.
    if os.environ.get("PYTEST_CURRENT_TEST") and (
            args.claude is None or "/" not in str(args.claude)
            or not args.claude_home):
        return _refused(PYTEST_REFUSAL)
    # Only the absent flag resolves to the default (widen-proof-drivers-r3-C1-2):
    # an explicit empty --claude stays given, and outside a test it meets the
    # 'claude is missing' refusal below, as before the default was None.
    if args.claude is None:
        args.claude = DEFAULT_CLAUDE
    if args.list:
        for path in sorted(SCRIPTS.glob("*.toml")):
            print(path.stem)
        return 0
    path = _script_path(args.proof)
    if path is None:
        return _refused(f"unknown proof: {args.proof!r} "
                        f"(a name under {SCRIPTS}, or a script's path)")
    try:
        script = SC.load(path)
    except SC.ScriptError as exc:
        return _refused(str(exc))
    try:
        until = _until_words(args.until)
        _check_until(until, script)
    except SC.ScriptError as exc:
        return _refused(str(exc))
    raises = _raises(args.raises, script)
    if isinstance(raises, str):
        return _refused(raises)

    run_dir = _run_directory(args.dir, script.proof)
    # Recorded is the directory a run left behind, proof.json or run.json;
    # the record is read only where proof.json stands (a run interrupted
    # before the first act holds run.json alone).
    recorded = _recorded(run_dir)
    record = RC.read(run_dir) if (run_dir / "proof.json").is_file() else None
    problems = _refusals(args, run_dir, script, record, fresh=not recorded)
    if problems:
        return _refused(*problems)
    # --assert-only judges the record anew and starts nothing (3.1; WR-8):
    # with no record to judge it refuses, whatever --dir holds.
    if args.assert_only:
        if record is None:
            return _refused(
                f"--assert-only found no proof.json in {run_dir}: play the proof "
                "without --assert-only first, or pass --dir of a run that stands")
        return _assert_only(run_dir, record)

    try:
        if (run_dir / "project").exists():
            # A resume (5.2): the project the first call built stands, and
            # the build wrote it once. Building again would refuse on the
            # filled directory; the summary the record kept stands in.
            project_summary = _project_summary(record, script, run_dir)
        else:
            project_summary = build(script.recipe, run_dir)
    except Refused as exc:
        return _refused(f"the recipe {script.recipe!r} was refused: {exc}")
    except Exception as exc:
        print(f"the recipe {script.recipe!r} failed: {exc}", file=sys.stderr)
        return 1

    # The conditions --until judges, parsed once (WR-6: a comma list is a
    # list of conditions; the driver never re-splits a string).
    parsed_until = SC.parse_conditions(until, "--until") if until else []
    _prepare_run(run_dir, args, script)
    driver = _driver(args, script, run_dir, project_summary, record, raises,
                     until=parsed_until)
    driver.recorder = _interim_recorder(driver)
    # A resume of a run a stop left behind (the launch, G(4); ORCH-197): a
    # session that died inside a workflow run holds the run's lock for
    # twenty minutes past its last sight. The driver waits, and writes what
    # it read into the record; it never releases the lock by hand.
    if record is not None and (record.get("turns") or []) and \
            str((record.get("stop") or {}).get("reason", "")) in (
                "session", "timeout", "interrupted", "turns", "status"):
        driver.lock_note = driver.wait_for_stale_lock()
    state, stop = "done", None
    try:
        state, stop = play(driver)
    except Stop as stopped:
        state, stop = "stopped", stopped
    except KeyboardInterrupt:
        # The interrupted attempt's turn is recorded too (WR-24): the
        # session that was running when the signal landed becomes a turn
        # `recovered`, as a kill between two writes does.
        _recover(driver)
        state, stop = "stopped", Stop("interrupted")
    except Refused as exc:
        # WR-18: a refusal out of the loop is a stop with the record
        # written -- main raises nothing and never leaves the run without
        # its final record.
        state, stop = "stopped", Stop("terminal", f"the recipe was refused: {exc}")
    # A stop leaves the run on disk: the turn the record lacks is recovered
    # by the next call on the same --dir (5.2).
    driver.recorder = None
    record = _finish(driver, state, stop)
    RC.write_atomically(run_dir, record)
    if stop is not None and stop.reason:
        print(stop.detail, file=sys.stderr)
        print(f"stop {stop.reason}", file=sys.stderr)
        print(f"stop.resume: {_resume_line(driver, stop)}", file=sys.stderr)
    elif stop is not None and stop.detail:
        # a never-held --until: the done row's detail, on standard error (WR-6)
        print(stop.detail, file=sys.stderr)
    else:
        print(f"done: {script.proof} in {run_dir}")
    for check in record["checks"]:
        mark = "ok" if check.get("ok") else "FAILED"
        print(f"{check['name']}: {mark} ({check['text']})")
    if stop is not None and stop.reason == "interrupted":
        return 130
    if stop is not None and stop.reason and stop.reason != "until":
        return 1  # a stop of 5.2 or 5.1, whatever the origin answered
    # An `--until` stop takes the done path's exit (WR-6): origin and the
    # counted checks decide, as 3.1's table reads.
    return 0 if RC.ok_of(record["origin"], record["checks"]) else 1


INTERRUPTED = 130


def _parse(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="run.py", description=__doc__,
                                     usage=USAGE)
    parser.add_argument("proof", nargs="?", default="", help="a script's name or path")
    parser.add_argument("--dir", default="")
    parser.add_argument("--tier", default=None)
    parser.add_argument("--total", type=float, default=None)
    parser.add_argument("--raise", dest="raises", action="append", default=[],
                        metavar="NAME=USD[,MINUTES]",
                        help="raise one of the script's caps without editing it")
    parser.add_argument("--until", default="")
    parser.add_argument("--say", default="")
    parser.add_argument("--claude", default=None)
    parser.add_argument("--claude-home", dest="claude_home", default="")
    parser.add_argument("--assert-only", dest="assert_only", action="store_true")
    parser.add_argument("--list", action="store_true")
    args = parser.parse_args(argv)
    if args.tier is not None and args.tier != "roster" and not re.fullmatch(
        r"[a-z0-9.:-]+", args.tier
    ):
        parser.error(f"unusable tier {args.tier!r}")
    return args


def _script_path(proof: str) -> Path | None:
    candidate = Path(proof)
    if candidate.is_file():
        return candidate
    named = SCRIPTS / f"{proof}.toml"
    if named.is_file():
        return named
    return None


def _run_directory(given: str, proof: str) -> Path:
    if given:
        return Path(given).expanduser()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    return Path.home() / ".cache" / "vsdd-factory" / "e2e" / \
        f"proof-{proof}-{stamp}-{secrets.token_hex(2)}"


def _recorded(run_dir: Path) -> bool:
    return (run_dir / "proof.json").is_file() or (run_dir / "run.json").is_file()


# --------------------------------------------------------------------------
# Refusals (exit 2), before anything is made


def _refusals(args, run_dir: Path, script, record, *, fresh: bool) -> list[str]:
    problems: list[str] = []
    if args.dir:
        problem = _directory_problem(run_dir)
        if problem:
            return [problem]
    if record is not None:
        named = str(record.get("proof", "")) if isinstance(record, dict) else ""
        if named and named != script.proof:
            problems.append(
                f"{run_dir} holds the proof {named!r}: pass --dir of another run "
                f"or play {named!r} again"
            )
        stored = (record or {}).get("tier") if isinstance(record, dict) else None
        if args.tier and stored and args.tier != stored:
            problems.append(
                f"the run's tier is {stored!r}: another tier starts a new run"
            )
    if not fresh and _last_pid_alive(run_dir):
        problems.append(
            "the last session is still alive: end it, or play the proof in a new --dir"
        )
    version = RN.claude_version(args.claude)
    if not version:
        problems.append(
            f"claude is missing: {args.claude} answered nothing -- pass --claude <binary>"
        )
    elif RN.version_tuple(version) < RN.version_tuple(RN.MIN_CLAUDE_CODE):
        problems.append(
            f"claude {version} is under the roster's floor {RN.MIN_CLAUDE_CODE}: "
            "upgrade Claude Code, or pass --claude <binary>"
        )
    drifted = RN.build_drift()
    if drifted:
        problems.append(f"the build drifted; run tools/build.py: {drifted}")
    commit, _dirty = RC.commit_of(RN.plugin_source())
    if not commit:
        # WR-9 part 4: the refusal names its remedy, like every refusal.
        problems.append(
            f"the tree {NEXT} is no git checkout: the record names the commit the "
            "plugin was copied from -- run from a git checkout of the repository"
        )
    return problems


def _directory_problem(run_dir: Path) -> str | None:
    from tests.e2e.proofs.projects import directory_problem

    if (run_dir / "proof.json").is_file() or (run_dir / "run.json").is_file():
        return None  # a run's own directory is its own
    problem = directory_problem(run_dir)
    return None if problem is None else f"--dir refused: {problem}"


def _last_pid_alive(run_dir: Path) -> bool:
    import os

    attempts = sorted(run_dir.glob("attempt-*/pid"),
                      key=lambda path: _attempt_number(path.parent.name))
    if not attempts:
        return False
    try:
        pid = int(attempts[-1].read_text(encoding="utf-8").strip())
        os.kill(pid, 0)
    except (OSError, ValueError):
        return False
    return True


def _attempt_number(name: str) -> int:
    """``attempt-12`` sorts after ``attempt-9`` (WR-5: the pids are not
    read as strings)."""
    digits = name.partition("-")[2]
    return int(digits) if digits.isdigit() else 0


def _until_words(until: str) -> list[str]:
    return [word for word in until.split(",")] if until else []


_RAISE_RE = re.compile(r"([A-Za-z0-9_.-]+)=([0-9]+(?:\.[0-9]+)?)(?:,([0-9]+))?")


def _raises(words: list[str], script) -> dict | str:
    """The ``--raise`` flags as data: a caps name to ``(usd, minutes)``, the
    minutes part optional. An unknown caps name or a malformed word is a
    refusal that names the remedy (a raise that silently did nothing would
    hide the cap it meant to lift)."""
    raises: dict[str, tuple[float, int]] = {}
    for word in words:
        found = _RAISE_RE.fullmatch(word.strip())
        if not found:
            return (f"the raise {word!r} is not NAME=USD[,MINUTES] -- for example "
                    "w=9,7: dollars, then minutes")
        name, usd, minutes = found.group(1), found.group(2), found.group(3)
        if name not in script.caps:
            named = ", ".join(sorted(script.caps)) or "(the script names none)"
            return (f"the script holds no caps {name!r} to raise; its caps are "
                    f"{named}")
        raises[name] = (float(usd), int(minutes or 0))
    return raises


def _check_until(words: list[str], script) -> None:
    if not words:
        return
    # The same grammar the script's conditions take (3.3; WG6-duties-2).
    SC.parse_conditions(words, "--until")


# --------------------------------------------------------------------------
# The run


def _project_summary(record: dict | None, script, run_dir: Path) -> dict:
    """The project summary of a resume: the record's, else the bare shape
    the driver's snapshots read."""
    summary = dict((record or {}).get("project") or {})
    summary.setdefault("recipe", script.recipe)
    summary.setdefault("directory", str(run_dir / "project"))
    summary.setdefault("members", [])
    summary.setdefault("base", {})
    return summary


def _prepare_run(run_dir: Path, args, script) -> None:
    """Before the first act: ``run.json``, ``PB.run_record``'s default with
    ``tier`` and ``claude_version`` set, and the plugin copy (3.1;
    WG6-duties-9): a first act ``terminal`` finds ``plugin/bin/vsdd``. The
    commit and the dirtiness of the tree the copy came from are measured
    once, here, and stored in ``run.json`` (WR-10: a resume reads what the
    copy was made from, not the HEAD of now)."""
    from tests.e2e import probe as pb

    run_dir.mkdir(parents=True, exist_ok=True)
    if not (run_dir / "run.json").is_file():
        stored = pb.run_record(run_dir)
        stored["tier"] = args.tier or "cheap"
        stored["claude_version"] = RN.claude_version(args.claude)
        stored["commit"], stored["dirty"] = RC.commit_of(RN.plugin_source())
        RC.write_json(run_dir / "run.json", stored)
    if not (run_dir / "plugin").exists():
        shutil.copytree(RN.plugin_source(), run_dir / "plugin", symlinks=True)
    if not (run_dir / "proof.json").is_file():
        RC.write_atomically(run_dir, _blank(args, script, run_dir))


def _stored_commit(run_dir: Path) -> tuple[str, bool]:
    """The commit and dirtiness stored with the copy in ``run.json``
    (WR-10); a run of no ``run.json`` measures now."""
    import json as _json

    path = Path(run_dir) / "run.json"
    if path.is_file():
        try:
            stored = _json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            stored = {}
        if isinstance(stored, dict) and stored.get("commit"):
            return str(stored["commit"]), bool(stored.get("dirty"))
    return RC.commit_of(RN.plugin_source())


def _blank(args, script, run_dir: Path) -> dict:
    commit, dirty = _stored_commit(run_dir)
    return RC.build(
        proof=script.proof,
        recipe=script.recipe,
        script=RC.script_ref(script.path),
        project={},
        tier=args.tier or "cheap",
        claude_version=RN.claude_version(args.claude),
        total_usd=args.total if args.total else script.total_for(args.tier or "cheap"),
        state="open",
        stop={},
        phase=script.phases[0].name,
        turns=[], snapshots=0, origin={"state": "", "reason": ""}, checks=[],
        totals={}, kept=0, watch_faults=[], commit=commit, dirty=dirty,
    )


def _driver(args, script, run_dir: Path, project_summary: dict, record: dict | None,
            raises: dict | None = None, until=None) -> Driver:
    from tests.e2e import probe as pb

    stored = pb.run_record(run_dir)
    driver = Driver(
        script=script,
        run_dir=run_dir,
        tier=args.tier or str((record or {}).get("tier") or stored.get("tier") or "cheap"),
        claude_bin=args.claude,
        claude_home=args.claude_home,
        total_usd=args.total if args.total is not None else (
            # A resume keeps the total the run started with (WR-5).
            _number_or_none((record or {}).get("total_usd"))
            if (record or {}).get("total_usd") is not None
            else script.total_for(args.tier or "cheap")),
        until=until if until is not None else args.until,
        until_text=args.until,
        say=args.say,
        raises=raises or {},
        project=run_dir / "project",
        plugin=run_dir / "plugin",
        double=run_dir / "gh-double",
        project_summary=project_summary,
        script_reference=RC.script_ref(script.path),
    )
    # The turns the record holds are the run's past: the loop goes on from
    # them, and only an attempt they lack is recovered (5.2).
    driver.turns.extend(
        turn for turn in ((record or {}).get("turns") or []) if isinstance(turn, dict)
    )
    _restore(driver, record)
    _recover(driver)
    return driver


def _number_or_none(value) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _restore(driver: Driver, record: dict | None) -> None:
    """The driver's in-memory state, rebuilt from the record (WR-5): the
    snapshots taken, the Bookkeeper's figures, the refusals already
    counted, the session a reply resumes, the watch's faults."""
    driver.snapshots = int((record or {}).get("snapshots") or 0)
    driver.watch_faults = list((record or {}).get("watch_faults") or [])
    driver.book.replay([turn for turn in driver.turns
                        if isinstance(turn, dict)])
    counts: dict[str, int] = {}
    anonymous = 0
    for turn in driver.turns:
        if turn.get("attempt") is None:
            continue
        sid = str(turn.get("session_id") or "")
        count = int(turn.get("refused_steps") or 0)
        if sid:
            counts[sid] = counts.get(sid, 0) + count
        else:
            anonymous += count
    driver._refused_seen = counts
    driver._refused_anonymous = anonymous
    # The driving session: the newest session turn that ended by itself and
    # well -- the record holds no subtype, so its exit answers.
    for turn in reversed(driver.turns):
        if turn.get("attempt") is None or turn.get("killed"):
            continue
        if turn.get("exit_code") == 0 and turn.get("session_id"):
            driver.newest_self_ended = str(turn["session_id"])
            break


def _recover(driver: Driver) -> None:
    """An attempt the record lacks -- a kill between two writes -- becomes a
    turn ``recovered`` and the loop goes on (5.2)."""
    from tests.e2e import probe as pb

    seen = {turn.get("attempt") for turn in driver.turns if turn.get("attempt") is not None}
    record = pb.run_record(driver.run_dir)
    entries = [(entry.get("n"), entry) for entry in record.get("attempts", [])]
    # the attempts in numeric order, whatever order the file holds (WR-5)
    entries.sort(key=lambda pair: pair[0] if isinstance(pair[0], int) else 0)
    for n, entry in entries:
        if not isinstance(n, int) or n in seen:
            continue
        attempt = None
        for candidate in pb.collect(driver.run_dir).attempts:
            if candidate.n == n:
                attempt = candidate
                break
        if attempt is None:
            continue
        driver._remember(attempt)
        turn = driver._turn_from(row_id="recovered", act="session",
                                prompt="(the session the last run left)", into="",
                                workflow="", decision=None, attempt=attempt, tools="")
        turn["origin"] = {
            "state": str((entry.get("origin") or {}).get("state", "unmeasured")),
            "reason": str((entry.get("origin") or {}).get("reason", "not_stored")),
        }
        driver.turns[-1] = turn
    # The record's phase is the last turn's phase, else the first.
    if driver.turns:
        names = [phase.name for phase in driver.script.phases]
        last = str(driver.turns[-1].get("phase", ""))
        if last in names:
            driver.phase_index = names.index(last)


def _finish(driver: Driver, state: str, stop: Stop | None) -> dict:
    """The record on every path (3.2): the origin is folded from the turns,
    the checks answer by ``origin_driver``'s own rule and, in ``brown-bare``,
    the JUnit check. The commit and the dirtiness are what ``run.json``
    stored at the copy (WR-10)."""
    run_dir = driver.run_dir
    origin = RC.origin_of(driver.turns)
    checks = RC.checks_of(run_dir, driver.turns,
                          fix_red=driver.script.proof == "brown-bare",
                          state=state)
    stop_dict = {"reason": stop.reason if stop else "", "detail": stop.detail if stop else "",
                 # 3.1 prints a resume only for a stop (WR-C2-6): a done
                 # row -- a never-held --until''s Stop("") is truthy --
                 # carries no resume line.
                 "resume": _resume_line(driver, stop)
                 if stop is not None and stop.reason else ""}
    kept = RC.kept_count(run_dir)
    from tests.e2e import probe as pb

    stored = pb.run_record(run_dir)
    commit, dirty = _stored_commit(run_dir)
    record = RC.build(
        proof=driver.script.proof,
        recipe=driver.script.recipe,
        script=driver.script_reference,
        project=driver.project_summary,
        tier=driver.tier,
        claude_version=str(stored.get("claude_version", "")),
        total_usd=driver.total_usd if driver.total_usd is not None
        else driver.script.total_for(driver.tier),
        state=state,
        stop=stop_dict,
        phase=driver.phase().name,
        turns=driver.turns,
        snapshots=driver.snapshots,
        origin=origin,
        checks=checks,
        totals=driver.book.totals(driver.turns),
        kept=kept,
        watch_faults=driver.watch_faults,
        commit=commit,
        dirty=dirty,
        lock_wait=driver.lock_note,
    )
    return record


def _interim_recorder(driver: Driver):
    """The record between the acts, state ``open``: a kill lands on a record
    that names every turn already played."""
    def recorder() -> None:
        RC.write_atomically(driver.run_dir, _finish(driver, "open", None))

    return recorder


def _assert_only(run_dir: Path, record: dict) -> int:
    """``--assert-only`` judges the record anew and starts nothing (3.1)."""
    turns = record.get("turns") or []
    origin = RC.origin_of(turns)
    checks = RC.checks_of(run_dir, turns,
                          fix_red=str(record.get("proof", "")) == "brown-bare",
                          state=str(record.get("state", "")))
    if RC.ok_of(origin, checks):
        for check in checks:
            mark = "ok" if check.get("ok") else "FAILED"
            print(f"{check['name']}: {mark} ({check['text']})")
        return 0
    for check in checks:
        mark = "ok" if check.get("ok") else "FAILED"
        print(f"{check['name']}: {mark} ({check['text']})", file=sys.stderr)
    print(f"origin: {origin.get('state', 'unmeasured')}", file=sys.stderr)
    return 1


def _resume_line(driver: Driver, stop: Stop | None) -> str:
    """The command that goes on (3.1; WR-12): the full form of ``C``, with
    the run's own ``--dir`` always named -- both paths spelled through
    ``shlex.quote``, so a run directory or a checkout whose name holds a
    space or a quote prints a line that runs. A proof played from a
    script's own path resumes by that path."""
    played = driver.script.path
    named = Path(played).resolve().parent == SCRIPTS.resolve()
    what = played.stem if named else shlex.quote(str(played))
    base = (f"cd {shlex.quote(str(NEXT))} && uv run --no-sync python -B "
            f"tests/e2e/proofs/run.py "
            f"{what} --dir {shlex.quote(str(driver.run_dir))}")
    if stop is None:
        return base
    if stop.reason == "total":
        return f"{base} --total <more>"
    if stop.reason == "needs_person" and getattr(stop, "answer", ""):
        return f"{base} --say {shlex.quote(stop.answer)}"
    return base


def _refused(*problems: str) -> int:
    for problem in problems:
        print(problem, file=sys.stderr)
    print(USAGE, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
