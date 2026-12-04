#!/usr/bin/env python3
"""The two-session run of the team proof (plan proof-team-1 3.5; spec
proof-team-run.md "One run through the platform"; RT 2.2).

    python -B tests/e2e/team_run.py --dir D [--tier T] [--timeout M]
        [--only stories] [--assert-only]

Three sessions on one team of two clones: A runs ``/vsdd-factory:story
S-1.01`` and B runs ``/vsdd-factory:story S-1.02`` at once, then B runs
``/vsdd-factory:wave`` (decision D2). ``--only stories`` runs the two story
sessions alone, which is what the rehearsal on a tree before the wave
workflow needs. ``--timeout M`` limits each session; the default is the
story probe's own limit for the tier. The session environment is built here
(O7 10.3), never read from another module: the double's directory first on
``PATH``, ``GH_DOUBLE_STATE`` at ``<dir>/remote/gh``, ``GH_DOUBLE_PYTHON``,
``GIT_CONFIG_GLOBAL=/dev/null``, ``GIT_CONFIG_NOSYSTEM=1``.

Endings: refused, exit 2, one line on standard error; a session failed or
killed, or a check failed or not measurable, exit 1; every counted check
passed, exit 0. ``<dir>/run.json`` carries the record of the run and
``<dir>/attempt-1/report.json`` the checks. It never resumes: a ``--dir``
that holds anything is refused, and after a kill ``--assert-only`` reports
what is there. The child form, ``--child <run directory> --which a|b|wave``,
is the one session of that directory; it is not a row of the plan's
ordinary use.

Imported as a module this starts no session: the tests run ``main`` and the
checks against directories of their own.
"""

from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

if __package__ in (None, ""):
    _NEXT = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(_NEXT))
    sys.path.insert(0, str(_NEXT / "plugins" / "vsdd-factory" / "py"))

from tests.e2e import run as RU  # process_sandboxed: R1, the one writer of it
from tests.e2e.fixtures.load import LoadFailed, LoadRefused
from tests.e2e.probe import Probe, Result, collect, run_attempt, run_record
from tests.e2e.probes import story as ST
from tests.team import walk as W
from tests.team.harness import HarnessError

NEXT = Path(__file__).resolve().parents[2]
DOUBLE = NEXT / "tests" / "doubles" / "gh"

_SESSION_ORDER = ("a", "b", "b-wave")
_STORY_RUNS = ("a", "b")
_WAVE_RUN = "b-wave"
_CLONES = ("a", "b")

#: Slack over a child's own limit, for its fixed steps: the plugin copy and
#: the collect. The parent kills by the child's pid past its own wait.
_CHILD_SLACK = 300.0

#: The tiers this driver books (plan 3.5: `--tier T` is cheap or roster;
#: the roster row is what `--tier roster` books, there is no other).
_TIERS = ("cheap", "roster")

#: The four codes of a refused write to another's unit (decision D8). The
#: list is tied to the literals of the claims code by part 2's ``g:codes``.
CLAIM_CODES = ("claim_not_held", "claim_held", "claim_lost", "claim_held_elsewhere")

_OVERLAY_CACHE: "dict | None" = None


# --------------------------------------------------------------------------
# The run context the checks read


@dataclass
class Run:
    """What one invocation of the driver made, and what the checks read:
    the ``--dir``, one evidence per session that ran, the team, the bare
    repository the claim history reads (``<dir>/remote/bare.git``, on the
    run's own path and on ``--assert-only``'s alike), and the answers of
    the ``vsdd status --json`` calls run after the sessions."""

    directory: Path
    tier: str
    sessions: dict = field(default_factory=dict)
    team: object = None
    statuses: dict = field(default_factory=dict)
    bare: "Path | None" = None

    @property
    def cycle(self) -> str:
        return _overlay()["cycle"]["id"]


def _overlay() -> dict:
    """The two-stories overlay's manifest, read once, the one home of the
    wave's stories and of the cycle's id."""
    import tomllib

    global _OVERLAY_CACHE
    if _OVERLAY_CACHE is None:
        _OVERLAY_CACHE = tomllib.loads(
            (W.TWO_STORIES / "overlay.toml").read_text(encoding="utf-8")
        )
    return _OVERLAY_CACHE


def _stories() -> list:
    return list(_overlay()["plan"]["waves"]["W-01"])


# --------------------------------------------------------------------------
# The checks: one table of (name, fn), the shape of the probe's own;
# part 2 extends it by rows (O7 10.1) and no test pins the count.


def _per_session(run: Run, fn, name: str) -> list:
    results = []
    for session, evidence in run.sessions.items():
        try:
            answer = fn(evidence)
        except Exception as exc:  # a check that crashes is a failed check
            results.append(Result(name, "", False, f"not measurable: {exc!r}"))
            continue
        results.append(
            Result(name, answer.group, answer.ok, f"{session}: {answer.text}", answer.counted)
        )
    return results


def _check_session_ended(run: Run) -> list:
    from tests.e2e.probe import check_session_ended

    return _per_session(run, check_session_ended, "session_ended")


def _check_named_workflow_ran(run: Run) -> list:
    from tests.e2e.probe import check_named_workflow_ran

    return _per_session(run, check_named_workflow_ran, "named_workflow_ran")


def _check_tier_applied(run: Run) -> list:
    from tests.e2e.probe import check_tier_applied

    return _per_session(run, check_tier_applied, "tier_applied")


def check_runs_overlapped(run: Run) -> list:
    """On the remote's state branch, the commit that added each story's
    claim is an ancestor of the one that removed the other's (RT row
    WG7-teamproof-18). The history is read oldest first: each story's
    first add is paired with every other story's first removal after it,
    so a claim taken again after the run does not hide the overlap. A
    claim never added or removed is not measurable: failed, counted
    (5.1)."""
    results = []
    stories = _stories()
    events_of: "dict[str, list]" = {}
    for story in stories:
        path = f"cycles/{_overlay()['cycle']['id']}/claims/story.{story}.json"
        events = _claim_events(run, path)
        added = [one for one in events if one[1] == "A"]
        removed = [one for one in events if one[1] == "D"]
        if not added:
            results.append(
                Result(
                    "runs_overlapped", "", False,
                    f"not measurable: no commit on the remote's {W.F} added the "
                    f"claim of {story} ({path})",
                )
            )
        elif not removed:
            results.append(
                Result(
                    "runs_overlapped", "", False,
                    f"not measurable: no commit on the remote's {W.F} removed the "
                    f"claim of {story} ({path})",
                )
            )
        else:
            events_of[story] = events
    for story, events in events_of.items():
        added_at, added = min(
            (index, commit) for index, state, commit in events if state == "A"
        )
        for other in stories:
            if other == story or other not in events_of:
                continue
            after = [
                commit
                for index, state, commit in events_of[other]
                if state == "D" and index > added_at
            ]
            if not after:
                results.append(
                    Result(
                        "runs_overlapped", "", False,
                        f"the claim of {other} was never removed after "
                        f"{story}'s claim was added: the story sessions did "
                        "not run at once",
                    )
                )
            elif not _is_ancestor(run, added, after[0]):
                results.append(
                    Result(
                        "runs_overlapped", "", False,
                        f"the commit that added {story}'s claim is no ancestor "
                        f"of the one that removed {other}'s: the story "
                        "sessions did not run at once",
                    )
                )
    if results:
        return results
    return [
        Result(
            "runs_overlapped", "", True,
            "each story's claim was added before the other's was removed",
        )
    ]


def _claim_events(run: Run, path: str) -> "list[tuple[int, str, str]]":
    """Every ``(index, state, commit)`` of ``path`` on the remote's state
    branch, oldest first: ``index`` is the event's place in the whole
    chronological history of the branch, so the events of two claim files
    interleave by it."""
    if run.bare is None:
        return []
    done = _commit_states(run.bare, W.F)
    return [
        (position, states[path], commit)
        for position, (commit, states) in enumerate(reversed(done))
        if path in states
    ]


def _commit_states(bare, ref: str) -> "list[tuple[str, dict]]":
    done = W.bare_git(bare, "log", "--format=%H", "--name-status", "--no-renames", ref)
    if not done:
        return []
    history: list = []
    commit: "str | None" = None
    states: dict = {}
    for line in done.splitlines():
        line = line.strip()
        if not line:
            continue
        if len(line) == 40 and all(one in "0123456789abcdef" for one in line):
            if commit is not None:
                history.append((commit, states))
            commit, states = line, {}
        elif commit is not None:
            parts = line.split("\t")
            if len(parts) >= 2:
                states[parts[-1]] = parts[0]
    if commit is not None:
        history.append((commit, states))
    return history


def _is_ancestor(run: Run, younger: str, older: str) -> bool:
    done = subprocess.run(
        ["git", "merge-base", "--is-ancestor", younger, older],
        cwd=str(run.bare),
        env=W.bare_env(run.bare),
        capture_output=True,
        text=True,
    )
    return done.returncode == 0


def _check_no_refused_write(run: Run) -> list:
    """D8: none of ``CLAIM_CODES`` in a line of a clone's event log, in a
    tool result of its sessions' transcripts, or among the ``problems`` of
    ``vsdd status --json`` run on the clone after the run. The sessions are
    grouped by clone (``b-wave``'s session ran in B's root, through the
    link); what cannot be read is not measurable: failed, counted."""
    results: list = []
    for clone in _CLONES:
        sessions = [one for one in run.sessions if _clone_of(one) == clone]
        project = run.directory / clone / "project"
        places: "list[str]" = []

        lines, problem = _event_log(project)
        if problem and sessions:
            results.append(
                Result(
                    "no_refused_write", "", False,
                    f"not measurable: {clone}: {problem}",
                )
            )
        for line in lines:
            body = json.dumps(line)
            for code in CLAIM_CODES:
                if code in body:
                    places.append(f"{code} in {clone}'s event log")

        for session in sessions:
            for attempt in run.sessions[session].attempts:
                for _agent, records in attempt.transcripts.items():
                    for text in _tool_results(records):
                        for code in CLAIM_CODES:
                            if code in text:
                                places.append(
                                    f"{code} in a tool result of {session}"
                                )

        seen = run.statuses.get(clone)
        if not isinstance(seen, dict) or not isinstance(seen.get("problems"), list):
            results.append(
                Result(
                    "no_refused_write", "", False,
                    f"not measurable: {clone}: vsdd status gave no problems list"
                    + ("" if seen is None else f" ({list(seen)})"),
                )
            )
        else:
            body = json.dumps(seen["problems"])
            for code in CLAIM_CODES:
                if code in body:
                    places.append(f"{code} in {clone}'s status problems")
        if places:
            results.append(
                Result(
                    "no_refused_write", "", False,
                    f"{places[0]} (D8: a refused write to the other's unit)",
                )
            )
    if results:
        return results
    return [
        Result(
            "no_refused_write", "", True,
            "no clone's event log, transcript or status names a refused write",
        )
    ]


def _clone_of(session: str) -> str:
    """The clone a session ran in: the wave session ran in B's root, so its
    records are B's."""
    return "b" if session == _WAVE_RUN else session


def _event_log(project: Path) -> "tuple[list, str | None]":
    """The clone's event lines, read here: ``_event_lines`` of the probe
    skips a line that is not JSON and a missing log, and the D8 check may
    not. A line that is not JSON, or no log at all, is the problem."""
    directory = Path(project) / ".factory" / "local" / "events"
    paths = sorted(directory.glob("*.jsonl")) if directory.is_dir() else []
    if not paths:
        return [], f"no event log under {directory}"
    lines = []
    for path in paths:
        for number, line in enumerate(
            path.read_text(encoding="utf-8", errors="replace").splitlines(), start=1
        ):
            if not line.strip():
                continue
            try:
                lines.append(json.loads(line))
            except ValueError:
                return [], f"a line of {path.name} is not JSON (line {number})"
    return lines, None


def _tool_results(records) -> "list[str]":
    """The text of every ``tool_result`` item of one agent's transcript:
    the only place a refused-write answer is worded. Record types of
    another kind say nothing of the product's refusals."""
    texts: "list[str]" = []
    for record in records or []:
        if not isinstance(record, dict) or record.get("type") != "user":
            continue
        content = (record.get("message") or {}).get("content") or []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "tool_result":
                texts.append(json.dumps(item.get("content")))
    return texts


CHECKS = (
    ("session_ended", _check_session_ended),
    ("named_workflow_ran", _check_named_workflow_ran),
    ("tier_applied", _check_tier_applied),
    ("runs_overlapped", check_runs_overlapped),
    ("no_refused_write", _check_no_refused_write),
)


# --------------------------------------------------------------------------
# The driver


def main(argv: "list[str] | None" = None) -> int:
    args = _parse(list(sys.argv[1:] if argv is None else argv))
    if args.child:
        return _child(args)
    if args.first not in (None, "", "story"):
        return _refused(
            f"unknown command {args.first!r}: story is the leg this driver runs"
        )
    only = args.only or ""
    if only not in ("", "stories"):
        return _refused(f"unknown --only {only!r}: stories is what this driver runs")
    wave_runs = only == ""
    if args.tier and args.tier not in _TIERS:
        return _refused(
            f"unknown --tier {args.tier!r}: the roster's tiers are "
            f"{', '.join(_TIERS)}"
        )
    if args.timeout is not None and args.timeout <= 0:
        return _refused(
            f"--timeout {args.timeout:g} is not a limit in minutes above zero"
        )
    directory = Path(args.dir or "").absolute()
    if not args.assert_only:
        problem = _refuse_directory(directory)
        if problem:
            return _refused(problem)
        problems = _refuse_platform(args, wave_runs)
        if problems:
            return _refused(problems[0])
    if args.assert_only:
        return _assert_only(args, directory)
    try:
        team = _make_team(directory)
    except (HarnessError, LoadFailed, LoadRefused) as exc:
        return _refused(_team_problem(exc))
    _link_wave_root(directory / _WAVE_RUN)
    for session in _STORY_RUNS + ((_WAVE_RUN,) if wave_runs else ()):
        _write_run_record(args, directory / session, _workflow_of(session))
    _seed_double_checks(team)
    for session in _STORY_RUNS:
        problem = _refuse_late(directory / session)
        if problem:
            return _refused(problem)
    limit = _limit(args)
    running: "list[_Child]" = []
    _install_signals(running)
    # D2: the wave session starts when both story sessions have ended.
    # Each child's limit is counted from its own start (5.2).
    try:
        for session in _STORY_RUNS:
            running.append(_spawn(directory / session, session, args, limit))
        for child in list(running):
            child.wait()
        if wave_runs:
            running.append(_spawn(directory / _WAVE_RUN, _WAVE_RUN, args, limit))
            running[-1].wait()
    except _Interrupted:
        return _interrupted(args, directory, team, running, wave_runs)
    finally:
        _restore_signals()
    run = Run(directory=directory, tier=args.tier or "cheap", team=team, bare=team.bare)
    for session in _STORY_RUNS:
        run.statuses[session] = _status(directory / session)
        run.sessions[session] = collect(directory / session)
    if wave_runs:
        run.sessions[_WAVE_RUN] = collect(directory / _WAVE_RUN)
    return _finish(args, run, {child.which: child.killed for child in running})


class _Interrupted(Exception):
    """A signal reached the driver while its children ran (5.2): the
    handler ended every live child by its pid."""


def _install_signals(running: "list[_Child]") -> None:
    """The parent's kill points (5.2): a signal ends each live child by its
    pid -- SIGTERM, then at most 30 s, then its group is killed -- the
    report is written and the driver exits 1. The children run in sessions
    of their own, so no signal reaches them but this one."""

    def on_signal(signum, _frame):
        for child in list(running):
            child.end()
        raise _Interrupted(f"signal {signum}")

    handlers: dict = {}
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        try:
            handlers[sig] = signal.signal(sig, on_signal)
        except (ValueError, OSError):
            pass
    globals()["_HANDLERS"] = handlers


def _restore_signals() -> None:
    for sig, handler in globals().get("_HANDLERS", {}).items():
        try:
            signal.signal(sig, handler)
        except (ValueError, OSError):
            pass


def _interrupted(args, directory: Path, team, running, wave_runs: bool) -> int:
    """The report of a signal: what the directory holds, the children the
    handler ended marked killed, exit 1 (5.2)."""
    run = Run(
        directory=directory,
        tier=args.tier or "cheap",
        team=team,
        bare=getattr(team, "bare", None),
    )
    for child in running:
        try:
            child.wait()
        except Exception:
            pass
        if child.which in _SESSION_ORDER:
            run.sessions[child.which] = collect(directory / child.which)
            try:
                run.statuses[child.which] = _status(directory / child.which)
            except Exception:
                run.statuses[child.which] = {}
    return _finish(args, run, {child.which: child.killed for child in running})


def _workflow_of(session: str) -> str:
    return "wave" if session == _WAVE_RUN else "story"


class _Child:
    """One child process, ended by its own pid at the limit (5.2). Its
    standard streams are kept in ``<dir>/.<run directory>-child.log`` for
    the report and the diagnosis."""

    def __init__(self, process: subprocess.Popen, which: str, limit: float, log: Path):
        self.process = process
        self.which = which
        self.limit = limit
        self.log = log
        # the child's own deadline, counted from its start (5.2), not from
        # the moment its parent comes to wait for it
        self.deadline = time.monotonic() + limit
        self.killed = False

    def wait(self) -> None:
        interrupted = False
        try:
            out, err = self.process.communicate(
                timeout=max(self.deadline - time.monotonic(), 1.0)
            )
        except subprocess.TimeoutExpired:
            self.killed = True
            _terminate(self.process)
            out, err = self._drained()
        except _Interrupted:
            # the signal handler already sent SIGTERM to this child's group
            out, err = self._drained()
            interrupted = True
        text = (out or "") + (err or "")
        try:
            self.log.write_text(text, encoding="utf-8")
        except OSError:
            pass
        if interrupted:
            # the signal must reach main, which writes the report and
            # returns 1 whatever the checks say (5.2); swallowing it here
            # would go on and spawn the next session
            raise _Interrupted(f"signal reached the driver at {self.which}")

    def end(self) -> None:
        """The parent's signal path (5.2): end this child by its pid. A
        child that ended on its own is left alone: it was not killed."""
        if self.killed:
            return
        if self.process.poll() is not None:
            return
        self.killed = True
        try:
            os.killpg(self.process.pid, signal.SIGTERM)
        except OSError:
            pass

    def _drained(self) -> "tuple[str, str]":
        """The streams of a child that was signalled: bounded, so a child
        that holds its pipes past its own end is killed, not waited out."""
        try:
            return self.process.communicate(timeout=30.0)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(self.process.pid, signal.SIGKILL)
            except OSError:
                pass
            try:
                return self.process.communicate(timeout=30.0)
            except (subprocess.TimeoutExpired, _Interrupted, OSError):
                return "", ""
        except (_Interrupted, OSError):
            return "", ""


def _terminate(process: subprocess.Popen) -> None:
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except OSError:
        return
    try:
        process.wait(timeout=30)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except OSError:
            pass
        process.wait(timeout=30)


def _spawn(run_dir: Path, which: str, args, limit: float) -> _Child:
    command = [
        sys.executable,
        "-B",
        str(Path(__file__).resolve()),
        "--child",
        str(run_dir),
        "--which",
        which,
        "--tier",
        args.tier or "cheap",
        "--claude",
        args.claude or "claude",
    ]
    if args.timeout:
        command += ["--timeout", str(args.timeout)]
    if args.claude_home:
        command += ["--claude-home", str(args.claude_home)]
    command += ["--plugin-source", str(RU.plugin_source())]
    process = subprocess.Popen(
        command,
        cwd=str(NEXT),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True,
        text=True,
    )
    return _Child(process, which, limit, run_dir.parent / f".{run_dir.name}-child.log")


def _child(args) -> int:
    """One session of one run directory: the driver's own form, in its main
    thread (``run_attempt`` sets a signal handler)."""
    run_dir = Path(args.child).absolute()
    record = run_record(run_dir)
    probe, options = _session_probe(args, run_dir, str(record.get("tier") or "cheap"))
    attempt = run_attempt(probe, run_dir, options)
    print(f"attempt-{attempt.n} of {run_dir.name} exited {attempt.exit_code}")
    return 0


def _session_probe(args, run_dir: Path, tier: str) -> "tuple[Probe, dict]":
    if args.which == _WAVE_RUN:
        prompt, workflow = "/vsdd-factory:wave", "wave"
    else:
        subjects = _stories()
        subject = subjects[0] if args.which == "a" else subjects[-1]
        prompt, workflow = f"/vsdd-factory:story {subject}", "story"
    probe = Probe(
        name=f"team-{workflow}",
        prompt=prompt,
        overlay="two-stories",
        workflow=workflow,
        allowed_tools=ST.ALLOWED_TOOLS,
        budget_usd=ST.BUDGET_USD,
        timeout_minutes=ST.TIMEOUT_MINUTES,
        agent_budget=ST.PROBE.agent_budget,
        env=_session_environment(run_dir),
        checks=[],
    )
    source = (
        Path(args.plugin_source).absolute() if args.plugin_source else RU.plugin_source()
    )
    options = {
        "claude_bin": args.claude or "claude",
        "claude_home": Path(args.claude_home).absolute() if args.claude_home else None,
        "plugin_source": source,
        "timeout_seconds": 60.0 * _minutes(args),
        "budget_usd": probe.for_tier(ST.BUDGET_USD, tier),
    }
    return probe, options


def _minutes(args) -> float:
    """The session's limit: ``--timeout M`` minutes, else the story probe's
    own for the tier (RT 2.2)."""
    if args.timeout:
        return float(args.timeout)
    return float(ST.PROBE.for_tier(ST.TIMEOUT_MINUTES, args.tier or "cheap"))


def _limit(args) -> float:
    """The parent's wait for one child: its own limit, plus slack for the
    child's fixed steps (the plugin copy, the collect)."""
    return 60.0 * _minutes(args) + _CHILD_SLACK


def _session_environment(run_dir: Path) -> dict:
    """The session environment, key by key (RT 2.2; O7 10.3), built here:
    the double's directory first on the caller's ``PATH``; the double's
    state at ``<dir>/remote/gh``, absolute; the double's Python as the
    harness's ``Clone.env()`` gives it; and git held to the files of the
    session. Nothing else of the clone's environment: no ``HOME`` (the
    session signs in from the caller's), no harness ``bin``, no
    ``PYTHONPATH``, no ``TEAM_*``; each clone's identity and its
    ``insteadOf`` lie in its local git configuration."""
    directory = Path(run_dir).absolute().parent
    return {
        "PATH": os.pathsep.join([str(DOUBLE), os.environ.get("PATH", os.defpath)]),
        "GH_DOUBLE_STATE": str(directory / "remote" / "gh"),
        "GH_DOUBLE_PYTHON": sys.executable,
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_CONFIG_NOSYSTEM": "1",
    }


# --------------------------------------------------------------------------
# Refusals


def _refused(problem: str) -> int:
    print(f"refused: {problem}", file=sys.stderr)
    return 2


def _refuse_directory(directory: Path) -> "str | None":
    """A ``--dir`` that holds anything, or that lies in a work tree: the
    driver never resumes (5.2)."""
    if directory.exists() and not directory.is_dir():
        return f"the run directory is not a directory: {directory} (pass a new --dir)"
    if directory.exists() and any(directory.iterdir()):
        return f"the run directory holds something: {directory} (pass a new --dir)"
    probe = directory
    while probe != probe.parent:
        if (probe / ".git").exists():
            return f"the run directory lies in a git work tree: {directory}"
        probe = probe.parent
    return None


def _refuse_platform(args, wave_runs: bool) -> "list[str]":
    """The rows of RT 2.2 that hold before anything is made, in order:
    the version, the floor, build drift, the workflows the sessions run."""
    problems: list = []
    binary = args.claude or "claude"
    version = RU.claude_version(binary)
    if version is None:
        return [f"{binary} --version printed no version"]
    floor = RU.MIN_CLAUDE_CODE
    if RU.version_tuple(version) < RU.version_tuple(floor):
        problems.append(f"claude {version} is below the roster's min_claude_code {floor}")
    drift = RU.build_drift()
    if drift:
        problems.append(f"tools/build.py --check reports drift: {drift}")
    source = RU.plugin_source()
    wanted = ["workflows/story.js"]
    if wave_runs:
        wanted.append("workflows/wave.js")
    for script in wanted:
        if not (source / script).is_file():
            problems.append(f"the plugin source holds no {script}: {source}")
    return problems


def _refuse_late(run_dir: Path) -> "str | None":
    """Once the team is made, for each story clone: the sandbox (item 41,
    through R1's one public binding) and the plugin's own validation."""
    sandboxed = RU.process_sandboxed(run_dir)
    if sandboxed:
        return sandboxed
    done = subprocess.run(
        [
            "sh",
            str(RU.plugin_source() / "bin" / "vsdd"),
            "-C",
            str(run_dir / "project"),
            "validate",
            "--json",
        ],
        capture_output=True,
        text=True,
        timeout=300,
    )
    if done.returncode != 0:
        detail = done.stderr.strip() or done.stdout.strip() or f"exit {done.returncode}"
        return f"the plugin refuses the loaded project: {detail[:400]}"
    return None


def _team_problem(exc: Exception) -> str:
    code = getattr(exc, "code", "")
    text = str(exc)
    return f"make_team: {code}: {text}" if code else f"make_team: {text}"


# --------------------------------------------------------------------------
# The world the sessions run in


def _make_team(directory: Path):
    from functools import partial

    from tests.team.harness import make_team

    return make_team(
        directory,
        project=partial(W.two_stories, root_name="project"),
        team=True,
        root_name="project",
    )


def _link_wave_root(wave_dir: Path) -> None:
    """``<dir>/b-wave`` with ``project`` a symbolic link to B's root (RT
    2.2): a run directory of its own for the wave session, sharing B's
    files."""
    wave_dir.mkdir(parents=True, exist_ok=True)
    link = wave_dir / "project"
    if not link.is_symlink():
        os.symlink(os.path.join("..", "b", "project"), link)


def _write_run_record(args, run_dir: Path, workflow: str) -> None:
    """The record a run directory holds before its first attempt, as
    ``RU::_save_run_record`` writes one for a fresh run: by a rename, with
    the tier, the budget, the limit and the version this call starts with
    (RT 2.2)."""
    tier = args.tier or "cheap"
    record = {
        "probe": "team",
        "tier": tier,
        "budget_usd": float(ST.PROBE.for_tier(ST.BUDGET_USD, tier)),
        "timeout_minutes": _minutes(args),
        "claude_version": RU.claude_version(args.claude or "claude") or "",
        "workflow": workflow,
        "attempts": [],
        "cost_usd": 0.0,
        "warnings": [],
    }
    _atomic_json(run_dir / "run.json", record)


def _seed_double_checks(team) -> None:
    """The checks of pull requests 1 and 2 set to ``pass`` in the double's
    state, so a delivery's pull request merges."""
    from tests.doubles.gh import control

    control.set_checks(team.store, {"1": [{"name": "ci", "bucket": "pass", "link": ""}]})
    control.set_checks(team.store, {"2": [{"name": "ci", "bucket": "pass", "link": ""}]})


def _status(run_dir: Path) -> dict:
    """``vsdd status --json`` on a clone after the sessions, through that
    run directory's plugin copy, in the session environment (RT 2.2) --
    never under a clone's shifted clock. A status that cannot be had is an
    empty answer: the D8 check reads it as not measurable, and the driver
    still writes its report."""
    try:
        done = subprocess.run(
            [
                "sh",
                str(run_dir / "plugin" / "bin" / "vsdd"),
                "-C",
                str(run_dir / "project"),
                "status",
                "--json",
            ],
            capture_output=True,
            text=True,
            env=_session_environment(run_dir),
            timeout=300,
        )
    except (subprocess.TimeoutExpired, OSError):
        return {}
    try:
        return json.loads(done.stdout or "{}")
    except ValueError:
        return {}


# --------------------------------------------------------------------------
# The endings


def _finish(args, run: Run, killed: "dict[str, bool] | None" = None) -> int:
    ended = killed or {}
    attempts = []
    causes = []
    for index, session in enumerate(run.sessions, start=1):
        record = run_record(run.directory / session)
        entry = (record.get("attempts") or [{}])[-1]
        died = bool(entry.get("killed")) or bool(ended.get(session))
        attempts.append(
            {
                "n": index,
                "clone": session,
                "session_id": _last_session_id(run.sessions[session]),
                "exit_code": entry.get("exit_code"),
                "killed": died,
                "seconds": entry.get("seconds"),
                "cost_usd": entry.get("cost_usd"),
                "agent_starts": entry.get("agent_starts"),
            }
        )
        if died:
            causes.append({"n": index, "cause": "killed"})
        else:
            causes.append({"n": index, "cause": f"exit {entry.get('exit_code')}"})
    checks = _run_checks(run)
    failed: list = []
    for result in checks:
        if result.counted and not result.ok and result.name not in failed:
            failed.append(result.name)
    report = {
        "ok": not failed,
        "failed": failed,
        "checks": [result._asdict() for result in checks],
        "attempts": causes,
    }
    record = {
        "leg": "team",
        "tier": run.tier,
        "claude_version": RU.claude_version(args.claude or "claude") or "",
        "cost_usd": round(sum(float(one.get("cost_usd") or 0.0) for one in attempts), 4),
        "attempts": attempts,
    }
    _atomic_json(run.directory / "attempt-1" / "report.json", report)
    _atomic_json(run.directory / "run.json", record)
    _print_report(record, report)
    return 0 if not failed else 1


def _assert_only(args, directory: Path) -> int:
    """Judge what the directory holds (5.2): a kept directory, read the
    same way the run would read it -- the bare repository under ``remote/``
    for the claim history, a status call per clone that ran, and only the
    directories that hold an attempt."""
    run = Run(
        directory=directory,
        tier=args.tier or "cheap",
        bare=directory / "remote" / "bare.git",
    )
    for session in _SESSION_ORDER:
        run_dir = directory / session
        if not (run_dir / "run.json").is_file():
            continue
        record = run_record(run_dir)
        if not (record.get("attempts") or []):
            continue
        run.sessions[session] = collect(run_dir)
        if _clone_of(session) == session:
            run.statuses[session] = _status(run_dir)
    return _finish(args, run)


def _last_session_id(evidence) -> str:
    return evidence.attempts[-1].session_id if evidence.attempts else ""


def _run_checks(run: Run) -> "list[Result]":
    """Every check of the table over the run; a raising check is failed,
    counted, the fault's repr -- around each check, and nowhere else."""
    results = []
    for name, fn in CHECKS:
        try:
            answers = fn(run)
        except Exception as exc:
            results.append(Result(name, "", False, f"not measurable: {exc!r}"))
            continue
        for answer in answers:
            if not answer.name:
                answer = answer._replace(name=name)
            results.append(answer)
    return results


def _print_report(record: dict, report: dict) -> None:
    print(
        json.dumps(
            {
                "leg": record["leg"],
                "tier": record["tier"],
                "ok": report["ok"],
                "failed": report["failed"],
                "attempts": record["attempts"],
            },
            indent=2,
        )
    )


def _atomic_json(path: Path, data) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def _parse(argv: list) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="team_run.py",
        description="the two-session run of the team proof (plan proof-team-1 3.5)",
    )
    parser.add_argument("first", nargs="?", help="a first word, ignored: a leg's argv")
    parser.add_argument("--dir", help="the run directory, made fresh")
    parser.add_argument("--tier", help="cheap or roster; cheap by default")
    parser.add_argument("--timeout", type=float, help="each session's limit, in minutes")
    parser.add_argument("--claude", help="the claude binary; claude by default")
    parser.add_argument(
        "--claude-home", help="the config directory a session signs in from"
    )
    parser.add_argument(
        "--only", help="restrict the run: stories runs the two story sessions"
    )
    parser.add_argument(
        "--assert-only",
        action="store_true",
        help="judge what the directory holds; start no session",
    )
    parser.add_argument("--child", help="internal: run one session of this run directory")
    parser.add_argument("--which", help="internal: a, b or b-wave")
    parser.add_argument(
        "--plugin-source",
        help="internal: the plugin source the session's copy is made from",
    )
    return parser.parse_args(argv)


if __name__ == "__main__":
    sys.exit(main())
