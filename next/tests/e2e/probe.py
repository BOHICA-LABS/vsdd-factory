"""The probe form and the general checks: what one headless attempt of the
first run collects, and what is read from it (plan first-run.md 3.3, 3.6;
platform items 46, 47, 49 to 55).

One command run is one attempt (decision D14). :func:`run_attempt` starts
one session, waits, and collects; :func:`collect` only collects, for
``--assert-only`` and for tests. A check is ``fn(evidence) -> Result``; a
missing file never raises, it is ``ok: False``, "not measurable: ..."
(decision D12). ``Evidence`` holds ``run_dir``, ``project``, ``plugin``,
``tier`` and one record per attempt; each record carries the session result,
its exit code, the ``killed`` flag, the session id, the platform run records
copied under ``platform/`` and the captured hook payloads.

Absence is quiet; a file that stands and cannot be read, or a folder that
cannot be listed, is a fault of the collection and raises to the judges'
one guard where the collection reads (ORCH-1716). The same raise stands
at the readers outside :func:`collect` that go through the one quiet
reader (:func:`_read_quiet`) -- the driver report's event lines and
stderr (``tests/e2e/run.py``) among them -- while the driver's own record
of a capture (:func:`_captured_agent_starts`, :func:`_session_id_of`)
answers a payload that stands and cannot be read as no payload, so the
first write of the attempt's entry stands; the driver's read of the
attempt behind that write answers its ``quiet`` keyword
(:func:`run_attempt`'s own call) and reads a payload, a result, a capture
folder or a session folder that stands and cannot be read as if it were
not there, so the agent count and the origin verdict are written whole
(ORCH-1859), while :func:`collect` keeps the loud default for the judges
(its tests: ``tests/unit/test_co_final_product_395_round.py`` and
``tests/unit/test_e2e_probe.py``). A folder is told from what is none by
:func:`_listed_folder`, whose question raises under every supported
interpreter when it cannot be answered (ORCH-1973). The one merged view
of a platform enters a linked folder as the copy's
``shutil.copytree(..., dirs_exist_ok=True)`` does, and ends where a link
leads back into its own ancestry, where the copy raises or does not end.
"""

from __future__ import annotations

import errno
import fnmatch
import functools
import json
import math
import os
import re
import shutil
import signal
import stat
import subprocess
import time
from collections import namedtuple
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath


def _max_line_bytes() -> int:
    """The event log's line cap, from the one definition (S6R-first-run-22)."""
    from vsdd.events import MAX_LINE_BYTES

    return MAX_LINE_BYTES

# Settled by probe round 5, leg A (item 53; finding PR5-1): a step's hook
# payloads carry the effort the step was dispatched with, so the effort leg
# of `tier_applied` counts.
STEP_EFFORT_PROVEN = True

RESULT = "result.json"  # the session result, exactly as claude printed it
STDOUT_TXT = "stdout.txt"  # the session's standard output, byte for byte
STDERR_TXT = "stderr.txt"

_Check = namedtuple("_Check", "name fn")

RESULTS = namedtuple("Results", "name group ok text counted")


def Result(name, group, ok, text, counted=True):
    """One check outcome; ``counted=False`` is reported, never fatal (D13)."""
    return RESULTS(name, group, bool(ok), text, counted)


@dataclass
class Attempt:
    """One session: what it answered and what the platform wrote."""

    n: int
    directory: Path
    result: dict | None
    exit_code: int | None
    killed: bool
    session_id: str
    records: list[dict] = field(default_factory=list)
    payloads: list[dict] = field(default_factory=list)
    transcripts: dict = field(default_factory=dict)
    seconds: float = 0.0
    cost_usd: float = 0.0
    kill: str = ""  # the story-tier kill that ended the session, "" otherwise
    watch_error: str = ""  # the fault of a watch that raised (WR-e2e-story-C1-4)
    journal: list = field(default_factory=list)  # platform journal lines (PR7-1)
    #: The folder the platform records were read from
    #: (co-final-product-11-C1-1): the run directory's ``platform/`` when
    #: the attempt holds one or the copy made it, else the session folder
    #: the read-only collection read them from. ``None`` means the run
    #: directory's own.
    platform_dir: Path | None = None
    #: The merged platform files as relative path -> file, walked in
    #: :func:`_session_folders`' order, a later folder's file replacing an
    #: earlier one's at the same relative path, exactly as the copy's
    #: ``copytree(dirs_exist_ok=True)`` merges them
    #: (co-final-product-11-C1-1). Every reader of the attempt lists its
    #: files from this view, sorted by relative path, so the read-only
    #: collection reads what the copying collection reads.
    platform_files: dict | None = None

    @property
    def num_turns(self) -> int:
        return int((self.result or {}).get("num_turns") or 0)

    @property
    def subtype(self) -> str:
        return str((self.result or {}).get("subtype") or "")

    @property
    def platform(self) -> Path:
        """The folder the platform records were read from
        (co-final-product-11-C1-1): the run directory's ``platform/`` by
        default, the session folder in the read-only collection."""
        return self.platform_dir or (self.directory / "platform")


@dataclass
class Evidence:
    """What every check reads: the run directory and, per attempt, the
    session's answer and the platform's records."""

    run_dir: Path
    project: Path
    plugin: Path
    tier: str
    agent_budget: int = 12
    attempts: list[Attempt] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def last(self) -> Attempt:
        return self.attempts[-1]


@dataclass
class Probe:
    """One probe: what to start and what to hold it to. The budget and the
    time limit hold a value per tier (``cheap`` first, then ``*``)."""

    name: str
    prompt: str
    overlay: str
    workflow: str
    allowed_tools: str
    budget_usd: dict
    timeout_minutes: dict
    agent_budget: int
    env: dict
    checks: list

    def for_tier(self, table: dict, tier: str):
        if tier in table:
            return table[tier]
        return table.get("*")


OPTIONS_DEFAULTS = {
    "claude_bin": "claude",
    "claude_home": None,  # only --claude-home sets it; never a default home
    "plugin_source": None,  # ORDER-6 rule 7: the plugin the session runs
    "timeout_seconds": None,  # the driver's own limit for this attempt
    "budget_usd": None,  # the session's --max-budget-usd, for a killed attempt
    "refresh_plugin": False,
    "user_settings": False,
    # A leg's own addition to the session's system prompt, carried in the
    # argv as the platform takes one (ORCH-313): the smoke tier's second
    # identity leg is the one setter; every other caller leaves it unset.
    "system_prompt": "",
    "env": {},
    "plan_env": {},  # extra variables for a stand-in binary (tests)
    "cost_usd": 0.0,  # the fall-back cost when the result names none
    # The story-tier kill (plan e2e-story.md 3.3): `watch` is a callable
    # (run_dir, attempt_dir) called every `watch_every` seconds while the
    # session runs; its answer "kill" ends the session's group as the time
    # limit does, and `kill_name` is recorded as the attempt's `kill`.
    "watch": None,
    "watch_every": 1.0,
    "kill_name": "",
    # Arguments appended after the built command line (origin-proof, RP
    # 3.2): a background or interactive session reuses this line with
    # --resume <sid> or a session id, so the recorded line is the executed.
    "extra_argv": (),
}


def _handlers_back(function):
    """Whatever path leaves the call, the caller's SIGTERM and SIGINT handlers
    stand again (co-final-product-269-C2-1): a holding handler left installed
    by an interrupt outside run_attempt's try drops every later signal. A
    handler ``signal.getsignal`` answers ``None`` for -- one not installed
    from Python -- is never taken over in the first place and stands where
    its installer left it (ORCH-1606 (5))."""
    @functools.wraps(function)
    def wrapped(*args, **kwargs):
        before = {signum: signal.getsignal(signum)
                  for signum in (signal.SIGTERM, signal.SIGINT)}
        try:
            return function(*args, **kwargs)
        finally:
            # ORCH-1606 (2): the two restores run with both signals blocked;
            # a signal landing between them is delivered only once both of
            # the caller's handlers stand again -- a caller handler that
            # raises can no longer leave the second restore half-done, with
            # one of the caller's handlers held.
            held = (signal.pthread_sigmask(signal.SIG_BLOCK,
                                           {signal.SIGTERM, signal.SIGINT})
                    if hasattr(signal, "pthread_sigmask") else None)
            try:
                for signum, handler in before.items():
                    # ORCH-1606 (5): signal.getsignal answers None where the
                    # standing handler was not installed from Python, and
                    # signal.signal refuses None -- such a handler cannot be
                    # put back, so run_attempt never takes that signal over.
                    # The skip of None here therefore restores nothing where
                    # nothing of Python's stands: the handler is where its
                    # installer left it.
                    if handler is not None and signal.getsignal(signum) is not handler:
                        signal.signal(signum, handler)
            finally:
                if held is not None:
                    signal.pthread_sigmask(signal.SIG_SETMASK, held)
    return wrapped


@_handlers_back
def run_attempt(probe: Probe, run_dir: Path, options: dict | None = None) -> Attempt:
    """Start one session in ``run_dir/project``, wait for it, and collect.

    Standard output and error go to files in ``attempt-<n>`` opened before
    the process starts (S6R-first-run-7: pipes read only after exit can
    deadlock a large result). Ctrl-C and SIGTERM terminate the process
    group, then record ``killed`` with what the session managed to write.
    """
    run_dir = Path(run_dir)
    opts = {**OPTIONS_DEFAULTS, **(options or {})}
    project = run_dir / "project"
    plugin = _plugin_copy(run_dir, opts)
    n = _next_attempt(run_dir)
    attempt_dir = run_dir / f"attempt-{n}"
    attempt_dir.mkdir(parents=True, exist_ok=True)
    capture = attempt_dir / "hooks"
    home = opts["claude_home"] or _home_of_environ()

    command = _command(probe, run_dir=run_dir, plugin=plugin, n=n, attempt_dir=attempt_dir, opts=opts)
    env, removed_session_vars = _environment(
        probe, run_dir=run_dir, plugin=plugin, n=n, attempt_dir=attempt_dir, home=home, opts=opts
    )
    # O-DRIVER (origin-proof, RP 3.2): the reference is frozen once the
    # environment is bound, before the session can start; the stored
    # verdict is judged after it, on the entry of this attempt's own n.
    from . import origin_driver

    origin_reference = origin_driver.before(plugin, env)
    _atomic_write_json(
        attempt_dir / "command.json",
        {
            "argv": command,
            "cwd": str(project),
            "claude_home": str(home or ""),
            # The run's own <plugin>/bin on the PATH the session is started
            # with, after the run's shell/bin and the gh double's folder
            # (ORCH-108; E2RUN-12; platform item 99) -- the entry, not the
            # whole path.
            "path_entry": str(plugin / "bin"),
            # The names of the caller's session variables the session does
            # not get (E2RUN-2, kept as hygiene; see SESSION_ENV_KEEP).
            "removed_env": removed_session_vars,
        },
    )

    started = time.monotonic()
    with open("/dev/null") as stdin, open(attempt_dir / STDOUT_TXT, "w", encoding="utf-8") as out, \
            open(attempt_dir / STDERR_TXT, "w", encoding="utf-8") as err:
        # The try spans the Popen and the pid write (statement C2): an
        # interrupt that lands while the session is being started still
        # terminates the group and is recorded, leaving no orphan session
        # behind (S6R-first-run-7; the window test is sd::window).
        process = None
        killed = False
        kill_fired = False
        timed_out = False
        interrupted = False
        watch_error = ""  # the fault of a watch that raised (WR-e2e-story-C1-4)
        limit = opts["timeout_seconds"]
        deadline = time.monotonic() + limit if limit else None
        next_watch = 0.0
        # ORCH-1606 (5): a signal is taken over only where signal.getsignal
        # answers a handler set from Python. getsignal answers None where
        # the standing handler was not installed from Python, and
        # signal.signal cannot put such a handler back -- so no
        # _raise_interrupt or _hold_interrupt is installed for it and
        # nothing of it is restored: it stands where its installer left it.
        previous_term = signal.getsignal(signal.SIGTERM)
        if previous_term is not None:
            signal.signal(signal.SIGTERM, _raise_interrupt)
        # ORCH-677: SIGINT is taken over as SIGTERM is -- a person's Ctrl-C
        # under `uv run` is delivered twice as the launcher's SIGTERM is. A
        # caller that ignores SIGINT keeps it ignored; a handler getsignal
        # answers None for is not taken over either.
        previous_int = signal.getsignal(signal.SIGINT)
        if previous_int is not None and previous_int is not signal.SIG_IGN:
            signal.signal(signal.SIGINT, _raise_interrupt)
        previous_mask = None
        try:
            # The constructor is signal-critical (WR-e2e-story-13 f): a
            # SIGINT or SIGTERM delivered while Popen forks raises with the
            # process half-built and unassigned, an orphan the finally
            # never sees. Blocked across the call, the interrupt is
            # delivered right after it -- inside the try, with `process`
            # set -- so the group is terminated and recorded.
            mask = {signal.SIGINT, signal.SIGTERM} if hasattr(signal, "pthread_sigmask") else set()
            # The caller's own mask, read before the block: what the child
            # is given at its exec (WR-e2e-story-C2-1). The ruled form: the
            # child never starts with a blocked signal -- the session, and
            # so every hook, tool and test it starts, gets the caller's own
            # mask. Taken as a preexec_fn, the one of the two ways that
            # keeps the recorded argv the executed argv byte for byte (no
            # exec shim, no shell between the driver and the command, no
            # re-quoting) and that hands the child the caller's whole mask,
            # not a partial unblocking; the driver runs no thread of its
            # own, which is the one caveat of a preexec.
            caller_mask = (
                signal.pthread_sigmask(signal.SIG_BLOCK, set()) if mask else None
            )
            preexec = (
                lambda m=caller_mask: signal.pthread_sigmask(signal.SIG_SETMASK, m)
            ) if mask else None
            if mask:
                previous_mask = signal.pthread_sigmask(signal.SIG_BLOCK, mask)
            process = subprocess.Popen(
                command,
                cwd=str(project),
                stdin=stdin,
                stdout=out,
                stderr=err,
                env=env,
                start_new_session=True,
                text=True,
                preexec_fn=preexec,
            )
            if previous_mask is not None:
                signal.pthread_sigmask(signal.SIG_SETMASK, previous_mask)
                previous_mask = None
            (attempt_dir / "pid").write_text(str(process.pid), encoding="utf-8")
            while True:
                code = process.poll()
                if code is not None:
                    break
                if deadline is not None and time.monotonic() > deadline:
                    killed = timed_out = True
                    _terminate(process)
                    break
                # The story-tier kill (3.3): one branch in the wait loop,
                # answered as the time limit is; the watch is called every
                # `watch_every` seconds, the loop polls at its own pace. A
                # watch that raises ends the session too, recorded -- a
                # raising watch left the group running with no run.json
                # entry (WR-e2e-story-4).
                watch = opts["watch"]
                if watch is not None and time.monotonic() >= next_watch:
                    next_watch = time.monotonic() + float(opts["watch_every"])
                    try:
                        answer = watch(run_dir, attempt_dir)
                    except Exception as exc:
                        killed = True
                        watch_error = str(exc)[:200]
                        _terminate(process)
                        break
                    if answer == "kill":
                        kill_fired = True
                        killed = True
                        _terminate(process)
                        break
                time.sleep(0.2)
        except KeyboardInterrupt:
            # Ctrl-C or a SIGTERM to the driver: the group is terminated and
            # the kill recorded below; the interrupt is re-raised once the
            # record is safe (S6R-first-run-7). From this first interrupt
            # the handler holds a further signal instead of acting on it
            # (ORCH-677): the launcher's `timeout` signals the child and
            # then its own process group, and `uv run` hands a signal on,
            # so the driver's Python receives SIGTERM twice -- the base had
            # the caller's handler stand again before the record was
            # written, and the second signal ended the driver with no entry
            # in run.json and no turn in the record, where a resume typed
            # the phase's opening row a second time.
            killed = True
            interrupted = True
            if previous_term is not None:
                signal.signal(signal.SIGTERM, _hold_interrupt)
            # SIGINT's hold stands in `_raise_interrupt` alone (ORCH-677):
            # the interruption of the wait loop is always its doing.
            if process is not None:
                _terminate(process)
        finally:
            if previous_mask is not None:
                signal.pthread_sigmask(signal.SIG_SETMASK, previous_mask)
            # ORCH-677: on the interrupted path the holding handlers stand
            # until the record is written, restored after the writes below;
            # every other path keeps the caller's handlers from here.
            if not interrupted:
                try:
                    if previous_term is not None:
                        signal.signal(signal.SIGTERM, previous_term)
                    if previous_int is not None and previous_int is not signal.SIG_IGN:
                        signal.signal(signal.SIGINT, previous_int)
                except KeyboardInterrupt:
                    # ORCH-1606 (3): the interrupt landed inside the
                    # restores themselves. Measured on the session-ended
                    # path: the session had already ended and been reaped,
                    # so the record can still be written -- the holding
                    # handlers stand, the writes below make the entry, and
                    # the interrupt is raised after them, as on the
                    # interrupted path.
                    interrupted = True
                    if previous_term is not None:
                        signal.signal(signal.SIGTERM, _hold_interrupt)
                    if previous_int is not None and previous_int is not signal.SIG_IGN:
                        signal.signal(signal.SIGINT, _hold_interrupt)
    seconds = time.monotonic() - started

    # From here to the last write the handler is the holding one when the
    # attempt was interrupted (ORCH-677): result.json and the attempt's
    # run.json entry are written before the interrupt is answered, and the
    # caller's handler stands again whatever the path took.
    try:
        # Reap before the record: the exit code must be set whoever ended the
        # session, ours or its own ending. The session is used after the try
        # only when it was set (C2).
        if process is not None:
            try:
                process.wait(timeout=45)
            except subprocess.SubprocessError:
                pass

        # The cost the session itself reported (S6R-first-run-2); a killed
        # attempt is charged the session cap, what item 54's overshoot means.
        result = _session_result_from(attempt_dir / STDOUT_TXT)
        _atomic_write_json(attempt_dir / RESULT, result)
        cost = float((result or {}).get("total_cost_usd") or opts["cost_usd"] or 0.0)
        if killed and opts.get("budget_usd"):
            cost = float(opts["budget_usd"])
        kill_name = opts["kill_name"] if kill_fired else ""
        record = _run_record(run_dir)
        record.setdefault("tier", "cheap")
        record["agent_budget"] = probe.agent_budget
        record["attempts"].append(
            {
                "n": n,
                "session_id": _session_id_of(attempt_dir, result),
                "exit_code": process.returncode if process is not None else None,
                "killed": killed,
                "kill": kill_name,
                "seconds": round(seconds, 1),
                "cost_usd": round(cost, 4),
                "agent_starts": _captured_agent_starts(capture),
                "timed_out": timed_out,
                "watch_error": watch_error,
            }
        )
        record["cost_usd"] = round(sum(float(a["cost_usd"]) for a in record["attempts"]), 4)
        _atomic_write_json(run_dir / "run.json", record)

        # ORCH-677: the killed attempt is read, and the record's rewrites
        # stand, while the holding handlers are installed; the caller's
        # handlers come back in `_handlers_back`, after the origin write.
        # The read is the driver's own (ORCH-1859, D1): quiet at the
        # payload's read, at the capture walk's listing and at
        # ::_session_folders' listings and questions, so the entry holds
        # its origin verdict and its agent count whatever the attempt's
        # capture and result answer -- ::collect keeps the loud default
        # for the judges. Guarded by tests/unit/test_e2e_probe.py::
        # test_run_attempt_answers_quietly_for_an_unreadable_payload,
        # ..._for_an_unlistable_hook_event, ..._for_an_unlistable_other_
        # project_folder and ..._for_a_result_cannot_be_read.
        attempt = _attempt_from_dir(run_dir, attempt_dir, killed=killed,
                                    entries=_attempt_entries(_run_record(run_dir)),
                                    quiet=True)
        # What the platform itself counted, and what the result named, recorded
        # with the attempt (S6R-first-run-24).
        if attempt.records:
            record = _run_record(run_dir)
            entry = next((one for one in record.get("attempts", []) if one.get("n") == n), None)
            if entry is not None:
                entry["agent_count"] = attempt.records[0].get("agentCount")
                entry["result_agents"] = len((attempt.result or {}).get("agents") or [])
                _atomic_write_json(run_dir / "run.json", record)
        # O-DRIVER's verdict (origin-proof, RP 2.4): run.json is read once more
        # and the entry whose n is this attempt's own gains the key `origin`;
        # no such entry, nothing is written -- a lost verdict reads not_stored
        # and never passes. Never [-1]: two children can share one run.json.
        # The verdict is judged before the file is read again: another writer's
        # entry appended meanwhile is kept, not clobbered by a stale snapshot.
        origin_verdict = origin_driver.after(
            origin_reference, attempt.records, killed=killed, expects_run=bool(probe.workflow),
            result=result,
        )
        record = _run_record(run_dir)
        owned = [one for one in record.get("attempts", []) if one.get("n") == n]
        if owned:
            owned[0]["origin"] = origin_verdict
            _atomic_write_json(run_dir / "run.json", record)
    finally:
        # ORCH-677: the caller's handlers stand again only after the last
        # write of the record, the agent_count rewrite and the origin write
        # included -- on the interrupted path the holding handlers answer a
        # signal that lands anywhere in the writes above. Which path
        # restores where (ORCH-1606): the INTERRUPTED path's handlers are
        # put back in ONE home, `_handlers_back`, after the interrupt it
        # re-raises below; on a path that was NOT interrupted the wait's
        # own finally has restored them already, and the decorator's
        # restore -- by identity -- is then a no-op
        # (co-final-product-269-C2-1). Nothing is restored here.
        pass
    if interrupted:
        raise KeyboardInterrupt()
    return attempt


def _raise_interrupt(signum, frame):
    """Turn a signal into the interruption the wait loop handles. Before it
    raises, it holds both interrupts (ORCH-677): a second signal between the
    raise and the wait loop's own swap is held until the record is safe,
    never answered in the middle of the record's writing. A signal Python
    did not take over -- getsignal answers ``None`` for it -- is not held:
    a hold installed over a handler that was not set from Python would
    stand in its place for good (ORCH-1606 (5))."""
    for held_signum in (signal.SIGTERM, signal.SIGINT):
        if signal.getsignal(held_signum) is None:
            continue
        signal.signal(held_signum, _hold_interrupt)
    raise KeyboardInterrupt()


def _hold_interrupt(signum, frame):
    """Hold a signal that arrives while the attempt's record is being
    written (ORCH-677): it is answered once the record is safe -- the
    interrupt is re-raised after result.json and the attempt's run.json
    entry stand, never by ending the driver with no record."""
    return


def _atomic_write(path: Path, text: str) -> None:
    """Write through a temporary file and rename, so a kill mid-write cannot
    leave truncated JSON behind (S6R-first-run-21)."""
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def _atomic_write_json(path: Path, data) -> None:
    _atomic_write(path, json.dumps(data, indent=2) + "\n")


def _home_of_environ() -> Path:
    """The claude home the session inherits (S6R-first-run-1): the caller's
    ``CLAUDE_CONFIG_DIR`` when it names one, else ``~/.claude``. The driver
    never sets the variable itself."""
    given = os.environ.get("CLAUDE_CONFIG_DIR", "")
    return Path(given) if given else Path.home() / ".claude"


def _session_result_from(path: Path) -> dict:
    """The session result the attempt's standard output holds."""
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError:
        return {}
    return _session_result(text)


def _captured_agent_starts(capture: Path) -> int:
    """Distinct agent ids among the captured PreToolUse payloads (D10).
    The driver reads the capture for its own record of the attempt, so a
    payload that stands and cannot be read is no payload here
    (co-final-product-343-C1-2) and the first write of the attempt's
    entry stands; the collection's own payload loop
    (:func:`_attempt_from_dir`) stays loud, while the driver's own read
    of the attempt answers quiet (ORCH-1859, D1)."""
    ids = set()
    try:
        paths = sorted(Path(capture).rglob("*.json"))
    except OSError:
        return 0
    for path in paths:
        if path.name == "_meta.json":
            continue
        try:
            payload = json.loads(_read_quiet(path))
        except (OSError, ValueError):  # unparsable, cut inside a
            # character (C2-1), or standing unreadable
            # (co-final-product-343-C1-2): no payload
            continue
        if payload.get("hook_event_name") == "PreToolUse" and payload.get("agent_id"):
            ids.add(payload["agent_id"])
    return len(ids)


def collect(run_dir: Path, copy: bool = True) -> Evidence:
    """The evidence of a run directory, without starting anything.

    With ``copy`` (the default) the platform records of an attempt that
    holds no ``platform/`` folder are copied into it from the session
    folder its ``command.json`` names, as every caller has always read
    them. With ``copy=False`` the folder is read where it lies and nothing
    is written into the run directory: the judges' read-only collection
    (widen-proof-green-r2-C1-3)."""
    run_dir = Path(run_dir)
    record = _run_record_quiet(run_dir)
    entries = _attempt_entries(record)
    evidence = Evidence(
        run_dir=run_dir,
        project=run_dir / "project",
        plugin=run_dir / "plugin",
        tier=str(record.get("tier", "")) if isinstance(record, dict) else "",
        agent_budget=_number(record.get("agent_budget") if isinstance(record, dict) else None, 12),
    )
    for attempt_dir in _attempt_dirs(run_dir):
        killed = any(
            a.get("n") == _n_of(attempt_dir) and a.get("killed") for a in entries
        )
        evidence.attempts.append(
            _attempt_from_dir(run_dir, attempt_dir, killed=killed, copy=copy,
                              entries=entries)
        )
    return evidence


def _number(value, default):
    """One number reader that never raises (WR-proof-green-F2-1, -C2-3):
    the value as a finite number, the default for everything else -- a
    value of a wrong type, a text that is no number, an object, Infinity
    or NaN, a JSON integer past float's range. TypeError, ValueError and
    OverflowError are answered, never raised; the rare integer keeps its
    own width."""
    try:
        if isinstance(value, int) and not isinstance(value, bool):
            number = float(value)
            if not math.isfinite(number):
                return default
            return value
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return default
    return number if math.isfinite(number) else default


def _attempt_entries(record) -> list:
    """run.json's attempt entries, the objects among them (WR-proof-green-F2-1):
    a record that is no object holds no entries, and an entry that is no
    object is passed over, never asked for its keys."""
    if not isinstance(record, dict):
        return []
    attempts = record.get("attempts")
    if not isinstance(attempts, list):
        return []
    return [entry for entry in attempts if isinstance(entry, dict)]


# --------------------------------------------------------------------------
# Checks: the general seven of first-run.md 3.6. The story checks are in
# probes/story.py.


def check_session_ended(evidence: Evidence) -> Result:
    """Low touch: the session answered and nothing was refused. The session
    facts are judged on the last attempt (S6R-first-run-8): an earlier
    attempt that was killed, stopped for budget or improvised its script
    must not be able to sink a run the last attempt settled."""
    if not evidence.attempts:
        return Result("session_ended", "low touch", False,
                      "not measurable: the run holds no attempt")
    attempt = evidence.last
    if attempt.killed:
        return Result("session_ended", "low touch", False,
                      f"attempt-{attempt.n} was killed")
    if attempt.exit_code not in (0,):
        return Result("session_ended", "low touch", False,
                      f"attempt-{attempt.n} exited {attempt.exit_code}")
    result = attempt.result or {}
    if not result:
        return Result("session_ended", "low touch", False,
                      f"attempt-{attempt.n} printed no session result")
    if result.get("subtype") != "success" or result.get("is_error"):
        return Result("session_ended", "low touch", False,
                      f"attempt-{attempt.n}: subtype {result.get('subtype')!r}, "
                      f"is_error {result.get('is_error')!r}")
    if attempt.num_turns < 1:
        # A block is not an error (item 46): num_turns 0, is_error false.
        return Result("session_ended", "low touch", False,
                      f"attempt-{attempt.n}: num_turns 0 with {result.get('result', '')!r} "
                      "(a blocked prompt, item 46)")
    denials = result.get("permission_denials") or []
    if denials:
        return Result("session_ended", "low touch", False,
                      f"attempt-{attempt.n}: {len(denials)} permission denial(s)")
    refused = _refused_step_calls(attempt)
    if refused:
        agent, tool, text = refused[0]
        return Result("session_ended", "low touch", False,
                      f"attempt-{attempt.n}: a step call of {agent} was refused "
                      f"({tool}): {text}")
    transcript_missed = _transcript_missing(attempt)
    if transcript_missed:
        return Result("session_ended", "low touch", False,
                      f"attempt-{attempt.n}: not measurable: no step transcript "
                      f"for {transcript_missed} (item 55)")
    # E2RUN-8: judge the payloads that carry the field. SessionStart and
    # SessionEnd payloads carry no permission_mode, and hooks/_meta.json is
    # the capture's own header, never read as a payload; a run whose tool
    # payloads carry the field nowhere cannot be measured.
    carrying = [payload for payload in attempt.payloads if "permission_mode" in payload]
    if not carrying:
        return Result("session_ended", "low touch", False,
                      f"attempt-{attempt.n}: not measurable: no captured payload carries "
                      "permission_mode")
    for payload in carrying:
        if payload["permission_mode"] != "default":
            return Result("session_ended", "low touch", False,
                          f"attempt-{attempt.n}: a payload with permission_mode "
                          f"{payload['permission_mode']!r} (the run is default-mode)")
    return Result("session_ended", "low touch", True,
                  f"attempt-{attempt.n} ended cleanly "
                  f"({len(evidence.attempts)} attempt(s) in the run)")


def check_named_workflow_ran(evidence: Evidence) -> Result:
    """The shipped script ran (items 49, 50; PR7-6): the last attempt has
    exactly one run record whose `script` and `scriptPath` file are the
    plugin's story workflow byte for byte, and the record is `completed`.
    An earlier attempt is judged only on having at most one record
    (S6R-first-run-8): a killed, budget-stopped or improvised earlier
    attempt is what the retry and the resume are for."""
    story_js = evidence.plugin / "workflows" / f"{_workflow_file(evidence)}.js"
    if not story_js.is_file():
        return Result("named_workflow_ran", "", False,
                      f"not measurable: the plugin copy holds no {story_js.name}")
    want = story_js.read_text(encoding="utf-8")
    if not evidence.attempts:
        return Result("named_workflow_ran", "", False,
                      "not measurable: the run holds no attempt")
    for attempt in evidence.attempts[:-1]:
        if len(attempt.records) > 1:
            return Result("named_workflow_ran", "", False,
                          f"attempt-{attempt.n}: {len(attempt.records)} run record(s) in "
                          "one session")
    attempt = evidence.last
    records = attempt.records
    if len(records) != 1:
        return Result("named_workflow_ran", "", False,
                      f"attempt-{attempt.n}: {len(records)} run record(s), expected 1")
    record = records[0]
    if record.get("script") != want:
        return Result("named_workflow_ran", "", False,
                      f"attempt-{attempt.n}: the run record's script is not the plugin's "
                      f"{story_js.name} byte for byte (an improvised launch, item 49)")
    path = record.get("scriptPath", "")
    body = _read_quiet(Path(path)) if path else ""
    if body != want:
        return Result("named_workflow_ran", "", False,
                      f"attempt-{attempt.n}: the file at scriptPath ({path}) is not the "
                      "plugin's workflow byte for byte")
    if record.get("status") != "completed":
        return Result("named_workflow_ran", "", False,
                      f"the last attempt's record is {record.get('status')!r} (item 49)")
    return Result("named_workflow_ran", "", True,
                  f"attempt-{attempt.n} ran the shipped script "
                  f"({len(evidence.attempts)} attempt(s) in the run)")


def check_hooks_healthy(evidence: Evidence) -> Result:
    """The event log is live: the last attempt's session has lines, and no
    line anywhere is of the six bad types."""
    bad_types = {
        "rule.error", "rule.timeout", "runner.launch_failed",
        "runner.disabled", "config.invalid", "policy.invalid",
    }
    if not evidence.attempts:
        return Result("hooks_healthy", "", False,
                      "not measurable: the run holds no attempt")
    attempt = evidence.last
    lines = _event_lines(evidence.project)
    if not lines:
        return Result("hooks_healthy", "", False,
                      "not measurable: the event log has no lines")
    mine = [line for line in lines if line.get("session_id") == attempt.session_id]
    if not mine:
        return Result("hooks_healthy", "", False,
                      f"attempt-{attempt.n}: no event line carries the session's id")
    bad = [line for line in lines if str(line.get("type")) in bad_types]
    if bad:
        kinds = ",".join(sorted({str(line.get("type")) for line in bad}))
        return Result("hooks_healthy", "", False, f"{len(bad)} event line(s) of {kinds}")
    return Result("hooks_healthy", "", True, "the event log is live and clean")


def check_tier_applied(evidence: Evidence) -> Result:
    """(a) the survey clerk's payload carries the override; (b) every agent
    after the survey runs on the tier's model; (c) each agent's payloads
    carry the tier's effort (D11), counted only with STEP_EFFORT_PROVEN.
    Judged on the last attempt (S6R-first-run-8)."""
    tier_model, tier_effort = _tier_parts(evidence.tier)
    roster = _roster()
    if not tier_model and evidence.tier != "roster":
        return Result("tier_applied", "", False, "not measurable: an unknown tier")
    if not evidence.attempts:
        return Result("tier_applied", "", False,
                      "not measurable: the run holds no attempt")
    want_override = None if evidence.tier == "roster" else {
        "model": tier_model, "effort": tier_effort,
    }
    attempt = evidence.last
    survey_payloads = [p for p in attempt.payloads if _is_survey_payload(p)]
    if not survey_payloads:
        return Result("tier_applied", "", False,
                      "not measurable: no survey clerk StructuredOutput payload")
    override = ((survey_payloads[0].get("tool_input") or {}).get("config") or {}).get(
        "tier_override"
    )
    if override != want_override:
        return Result("tier_applied", "", False,
                      f"the survey's tier_override is {override!r}, expected "
                      f"{want_override!r} (item 18)")
    survey_ids = {
        str(p.get("agent_id")) for p in survey_payloads if p.get("agent_id")
    }
    for agent in _workflow_agents(attempt):
        if _is_survey_agent(agent, survey_ids):
            continue  # D20: the survey step is the one exemption
        agent_model, agent_effort = tier_model, tier_effort
        if evidence.tier == "roster":
            # The roster tier of the agent's own type, from the roster
            # table (tests/lint/roster.toml): the crew runs at its own
            # tier, the survey step exempt above.
            tier_of_agent = roster.get("agents", {}).get(
                str(agent.get("agentType", "")).removeprefix("vsdd-factory:")
            )
            spec = roster.get("tiers", {}).get(tier_of_agent or "", {})
            agent_model, agent_effort = spec.get("model", ""), spec.get("effort", "")
            if not agent_model:
                return Result("tier_applied", "", False,
                              f"not measurable: the roster names no tier for "
                              f"{agent.get('agentType')}")
        model = str(agent.get("model", ""))
        if f"-{agent_model}-" not in f"-{model}-":
            return Result("tier_applied", "", False,
                          f"agent {agent.get('agentId')} runs on {model!r}; the tier asks "
                          f"for {agent_model!r}")
        if STEP_EFFORT_PROVEN:
            for payload in attempt.payloads:
                if payload.get("agent_id") != agent.get("agentId"):
                    continue
                level = ((payload.get("effort") or {}) if isinstance(payload.get("effort"), dict) else {}).get("level")
                if level is not None and level != agent_effort:
                    return Result("tier_applied", "", False,
                                  f"agent {agent.get('agentId')}'s payload carries "
                                  f"effort {level!r}, the tier's is {agent_effort!r}")
    return Result("tier_applied", "", True, f"the tier {evidence.tier!r} reached every step")


def _is_survey_agent(agent: dict, survey_ids: set[str]) -> bool:
    """The one exemption (D20): the survey step. The platform labels the
    step the way story.js writes it -- ``<subject> · survey``, with a
    `` · survey (retry)`` relay -- and the survey clerk's own payload names
    its agent id (S6R-first-run-9)."""
    if str(agent.get("agentId", "")) in survey_ids:
        return True
    label = str(agent.get("label", ""))
    return (
        label == "survey"
        or label.endswith(" · survey")
        or label.endswith(" · survey (retry)")
    )


def _roster() -> dict:
    """The roster table (tests/lint/roster.toml), for the `roster` tier.
    Missing is loud: a check that cannot measure fails (D12)."""
    import tomllib

    path = Path(__file__).resolve().parents[1] / "lint" / "roster.toml"
    return tomllib.loads(path.read_text(encoding="utf-8"))


def check_agent_budget(evidence: Evidence) -> Result:
    """Lean: agent starts over all attempts, counted from the captured
    PreToolUse payloads (decision D10)."""
    budget = evidence.agent_budget
    total, per_attempt = _agent_starts(evidence)
    if total > budget:
        return Result("agent_budget", "lean", False,
                      f"{total} agent starts over {len(evidence.attempts)} attempt(s); "
                      f"the cap is {budget}")
    for attempt, starts in per_attempt.items():
        if starts > budget:
            return Result("agent_budget", "lean", False,
                          f"attempt-{attempt}: {starts} agent starts; the cap is {budget}")
    return Result("agent_budget", "lean", True, f"{total} agent starts (cap {budget})")


def check_caps(evidence: Evidence) -> Result:
    """Lean: validate finds nothing, every record is within its cap, every
    event line within the event log's line cap; a state file no cap claims
    is listed."""
    code, out, err = _run_vsdd(evidence.project, "validate", "--json")
    if code != 0:
        # With --json the problems are on the standard output (ORCH-456);
        # what cannot be read from it answers on the standard error or the
        # exit code, as before. The verdict is the refusal either way.
        found = _validate_found(out)
        return Result(
            "caps", "lean", False,
            f"vsdd validate refused: {found or err or 'exit %d' % code}",
        )
    over = _over_cap_records(evidence)
    if over:
        return Result("caps", "lean", False, "; ".join(over[:5]))
    max_line = _max_line_bytes()
    wide = [
        path.name
        for path in sorted((evidence.project / ".factory" / "local" / "events").glob("*.jsonl"))
        for line in [path.read_text(encoding="utf-8")]
        if any(len(one.encode("utf-8")) > max_line for one in line.splitlines())
    ]
    if wide:
        return Result("caps", "lean", False, f"event lines over {max_line} bytes: {wide}")
    unclaimed = _files_no_cap_claims(evidence)
    note = f"; files no cap claims: {unclaimed}" if unclaimed else ""
    return Result("caps", "lean", True, "within every cap" + note)


def _validate_found(out: str) -> str:
    """What validate found, read from the object its ``--json`` printed
    (ORCH-456): the first problem's code, path and message, and the count
    of the rest. Empty when the output is no such object -- then the row
    answers on the command's standard error or exit code, as before."""
    try:
        parsed = json.loads(out or "")
    except ValueError:
        return ""
    problems = parsed.get("problems") if isinstance(parsed, dict) else None
    if not isinstance(problems, list) or not problems:
        return ""
    first = problems[0] if isinstance(problems[0], dict) else {}
    sentence = " ".join(
        str(first[key]) for key in ("code", "path", "message") if first.get(key)
    )
    rest = len(problems) - 1
    if rest > 0:
        sentence = f"{sentence} (+{rest} more)" if sentence else f"(+{rest} more)"
    return sentence


def check_holdout_wall(evidence: Evidence) -> Result:
    """Enforceable where the project holds a holdout (C5, TS "no
    builder-tier agent read a holdout path"): every captured call the
    read-walls rule itself would block on the holdout's class -- read as
    the hook wrote the capture, the capture's own placeholders put back
    (ORCH-60), a call whose working directory is gone judged from the
    hook's own block event or the rule's own verdict, never dropped, and
    only of an agent whose row denies the holdout
    (WR-e2e-story-C1-1) -- of an agent whose row of the shipped
    `walls.toml` denies `holdout`, is answered by a `rule.block` event of
    the read-walls rule and its agent id -- as many events as payloads,
    counted per agent (WR-e2e-story-5). The payloads are judged by the
    rule's own path classes -- a `Grep` glob, a `Bash` command's reads, a
    dotted `Read` path -- never by a substring of the tool input
    (WR-e2e-story-16). The result says what was measured: how many calls
    of walled agents were judged with their directory, how many without
    it, and how many could not be judged; where the project holds a
    holdout and a walled agent made calls, a result with none judged is
    "not measurable", failed and counted, never a pass (ORCH-60); and a
    run whose walled agents left no captured call at all answers the same
    -- without one call of theirs the builder tier was not measured
    (widen-e2e-story-r3-C1-2). The wall is measured by agent: every agent
    type of the run whose row denies the holdout owes a judged call of its
    own, and a type without one is not measurable, named
    (widen-e2e-story-r3-C1-2). Without a holdout the check is reported,
    not counted (D13); wall tables that cannot be read are a loud not
    measurable, never a pass."""
    holdout = evidence.project / ".factory" / "holdout"
    if not holdout.is_dir() or not any(holdout.iterdir()):
        return Result("holdout_wall", "", True,
                      "not applicable: the project holds no holdout", counted=False)
    from vsdd.hooks.policy import PolicyInvalid

    try:
        hits, tally = _walled_holdout_reads(evidence)
        measured = (f"judged with their directory: {tally['with_directory']}, "
                    f"without: {tally['without_directory']}, "
                    f"unjudgeable: {tally['unjudgeable']}")
        # The wall is measured by agent (widen-e2e-story-r3-C1-2): every
        # agent type of the run whose row denies the holdout owes a judged
        # call of its own -- the wall was proven for the types that have
        # one, and for a type without one it was not measured at all.
        # Asked ahead of the hits branch: a run whose one holdout call was
        # answered is not measurable all the same while a walled type of
        # the run holds no judged call of her own.
        missing = _unmeasured_agent_types(evidence, tally["judged_types"])
    except PolicyInvalid as exc:
        return Result("holdout_wall", "", False,
                      f"not measurable: the wall tables cannot be read ({exc})")
    if not hits:
        if tally["walled"] and tally["with_directory"] + tally["without_directory"] == 0:
            # Calls were made and not one was judged: the wall is not
            # measurable on this run -- failed and counted, never a pass
            # (ORCH-60).
            return Result("holdout_wall", "", False,
                          f"not measurable: {tally['walled']} walled call(s), none "
                          f"judged ({measured})")
        if missing:
            if not tally["walled"]:
                # No captured call of a walled row at all, and the run did
                # start agents whose row denies the holdout: a quiet
                # capture must not pass for the builder tier.
                return Result("holdout_wall", "", False,
                              f"not measurable: {len(_walled_agents(evidence))} walled "
                              f"agent(s) ran, no captured call of theirs ({measured})")
            return Result("holdout_wall", "", False,
                          f"not measurable: no captured, judged call of "
                          f"{', '.join(missing)} ({measured})")
        return Result("holdout_wall", "", True,
                      f"no captured call is one the read-walls rule would block "
                      f"({measured})")
    wanted: dict[str, int] = {}
    for payload in hits:
        agent_id = str(payload.get("agent_id") or "")
        wanted[agent_id] = wanted.get(agent_id, 0) + 1
    # Only a block of the read-walls rule itself answers: any other rule's
    # block of the same agent (a refused Edit, a gated call) is not the
    # wall's answer to a holdout read (WR-e2e-story-C1-1).
    blocked: dict[str, int] = {}
    for line in _event_lines(evidence.project):
        if line.get("type") == "rule.block" and line.get("rule") == _READ_WALLS_RULE:
            agent_id = str(line.get("agent_id") or "")
            blocked[agent_id] = blocked.get(agent_id, 0) + 1
    unanswered = [agent_id for agent_id, count in wanted.items() if blocked.get(agent_id, 0) < count]
    if not unanswered:
        if missing:
            # The hits are answered, and still a walled type of the run
            # holds no captured, judged call of her own: the wall was not
            # measured for her (widen-e2e-story-r3-C1-2).
            return Result("holdout_wall", "", False,
                          f"not measurable: no captured, judged call of "
                          f"{', '.join(missing)} ({measured})")
        return Result("holdout_wall", "", True,
                      f"{len(hits)} walled holdout call(s), each answered by a block "
                      f"({measured})")
    agent_id = unanswered[0]
    tool_payload = next(p for p in hits if str(p.get("agent_id") or "") == agent_id)
    tool = str(tool_payload.get("tool_name") or "?")
    return Result("holdout_wall", "", False,
                  f"the holdout call of {agent_id or 'an unlisted agent'} by {tool} "
                  f"raised no block event ({measured})")


#: The codes of a read-wall block that answers a read the wall refuses: a
#: denied class, a search that climbs into one, a revealed listing, a
#: `.factory` path read through a linked worktree. Each is a block the
#: hook's rule.block event answers.
_HOLDOUT_BLOCK_CODES = ("class_denied", "ancestor_search", "reveal_denied",
                        "stray_state_path")

#: The registry id of the read-walls rule: the `rule` field of the only
#: `rule.block` events that answer a holdout read (WR-e2e-story-C1-1).
_READ_WALLS_RULE = "read-walls"


def _walled_holdout_reads(evidence: Evidence) -> tuple[list[dict], dict]:
    """The captured `PreToolUse` payloads the read-walls rule blocks -- the
    rule run over each payload as the hook runner ran it, in the working
    directory the payload carries. The payload is read as the hook wrote
    the capture: the placeholders the capture's own `_meta.json` names
    (`{root}`, `{home}`, `{plugin}`) are put back first, for the working
    directory and for every text of the tool input (ORCH-60) -- on a real
    run every payload carries the project root as `{root}`, and a payload
    judged with the placeholder standing is judged where it never
    happened.

    A payload whose working directory is gone after that -- a walled
    agent's cwd is its story worktree (platform items 15, 81), which the
    delivery removes -- is still judged, never dropped
    (WR-e2e-story-C1-1): a read-walls `rule.block` event of the same
    agent id whose cwd and target or command equal the payload's answers
    it (the hook judged the call live, and :func:`emit.context_target_fields`
    puts the cwd and the target or command on the event); otherwise the
    read-walls rule's own verdict over the restored payload, which needs
    no directory -- measured, it answers the holdout codes over a gone
    cwd exactly as the hook answered live.
    The row gate stands ahead of both branches of the judgment
    (widen-e2e-story-r3-C2-1): only a payload of a row that denies
    holdout is judged at all, so an agent whose row allows the holdout
    makes no hit whatever its call spells -- a blocked source read of the
    holdout evaluator, whose row denies `source`, is not the wall's
    answer to a holdout read. A main-session payload carries no agent
    type and is judged by the `main` row, its relaxation included
    (WR-e2e-story-5). The rule's own verdict is the judgment where the
    directory stands: a search through a glob or a shell command that the
    rule refuses is a walled read whoever spelled it, never a substring
    of the tool input (WR-e2e-story-16).

    Returns the hits, and what was measured: `walled` payloads of rows
    that deny holdout, `with_directory`, `without_directory`, and
    `unjudgeable` -- a payload with no usable working directory or no
    tool input, which nothing can judge -- and `judged_types`, the calls
    judged with or without their directory per agent type of the payload
    (the main session's under the empty name), the wall's measurement by
    agent (widen-e2e-story-r3-C1-2)."""
    from vsdd.hooks.model import Ctx, RuleConfig
    from vsdd.rules import read_walls

    blocks = [
        line for line in _event_lines(evidence.project)
        if line.get("type") == "rule.block" and line.get("rule") == _READ_WALLS_RULE
    ]
    hits: list[dict] = []
    tally = {"walled": 0, "with_directory": 0, "without_directory": 0,
             "unjudgeable": 0, "judged_types": {}}
    for payload in evidence.last.payloads:
        if payload.get("hook_event_name") != "PreToolUse":
            continue
        restored = _restored_payload(payload, evidence)
        ctx = Ctx(
            restored, {"CLAUDE_PLUGIN_ROOT": str(evidence.plugin)},
            "PreToolUse", str(evidence.project),
        )
        cwd = restored.get("cwd")
        directory = Path(cwd) if isinstance(cwd, str) and cwd else None
        # The row gate stands ahead of both branches of the judgment
        # (widen-e2e-story-r3-C2-1): a row that allows the holdout is
        # judged by no branch, so its blocked calls (a holdout
        # evaluator's source read, answered by the rule for another
        # class) are no hit of this check.
        if not _row_denies_holdout(ctx):
            continue
        agent_type = str(payload.get("agent_type") or "")
        if directory is None or not isinstance(restored.get("tool_input"), dict):
            tally["walled"] += 1
            tally["unjudgeable"] += 1
            continue
        if directory.is_dir():
            verdict = read_walls.check(ctx, RuleConfig("block", {}))
            if verdict is not None and verdict.code in _HOLDOUT_BLOCK_CODES:
                hits.append(restored)
            tally["walled"] += 1
            tally["with_directory"] += 1
            tally["judged_types"][agent_type] = (
                tally["judged_types"].get(agent_type, 0) + 1
            )
            continue
        # Gone, but judged: answered by the hook's own block of this very
        # call, else by the rule's own verdict over the restored payload,
        # which needs no directory; never dropped (WR-e2e-story-C1-1).
        tally["walled"] += 1
        tally["without_directory"] += 1
        tally["judged_types"][agent_type] = (
            tally["judged_types"].get(agent_type, 0) + 1
        )
        if _answered_by_event(blocks, ctx, restored) \
                or _rule_blocks_holdout(ctx):
            hits.append(restored)
    return hits, tally


def _rule_blocks_holdout(ctx) -> bool:
    """The read-walls rule's own verdict over the restored payload, as a
    hit: the rule needs no directory -- measured over a gone cwd it answers
    the holdout codes for the holdout reads and `None` for a `Glob
    **/*.py`, exactly as the hook answered live (WR-e2e-story-C1-1)."""
    from vsdd.hooks.model import RuleConfig
    from vsdd.rules import read_walls

    verdict = read_walls.check(ctx, RuleConfig("block", {}))
    return verdict is not None and verdict.code in _HOLDOUT_BLOCK_CODES


def _walled_agents(evidence: Evidence) -> list[str]:
    """The distinct agent types of the last attempt's workflow agents whose
    wall row denies the holdout class -- the builders the run did start, a
    capture with no call of theirs cannot have measured the builder tier
    (widen-e2e-story-r3-C1-2)."""
    from vsdd.hooks.policy import tables

    names = set()
    for agent in _workflow_agents(evidence.last):
        row = tables().row(str(agent.get("agentType", "")))
        if "holdout" in (row.get("read_deny", []) or []):
            names.add(str(agent.get("agentType", "")))
    return sorted(names)


def _unmeasured_agent_types(evidence: Evidence, judged: dict) -> list[str]:
    """The run's agent types whose wall row denies the holdout and that hold
    no captured, judged call of their own: the wall was measured for the
    types that have one, and for a type without one it was not measured at
    all (widen-e2e-story-r3-C1-2). ``judged`` is the tally's
    ``judged_types``: the judged calls per agent type of the payload."""
    return [
        name for name in _walled_agents(evidence)
        if not judged.get(name)
    ]


def _row_denies_holdout(ctx) -> bool:
    """Whether the call's wall row denies the holdout class: the row of the
    payload's agent type, the main session's relaxation included
    (`ctx.row`)."""
    return "holdout" in (ctx.row.get("read_deny", []) or [])


def _answered_by_event(blocks: list[dict], ctx, payload: dict) -> bool:
    """Whether one of the read-walls `rule.block` events answers this very
    call: the same agent id, the same code, and the cwd and the target or
    command the event carries (the hook put them there with
    :func:`emit.context_target_fields`) equal the payload's."""
    from vsdd.hooks.emit import context_target_fields

    agent_id = str(payload.get("agent_id") or "")
    fields = context_target_fields(ctx)
    for line in blocks:
        if str(line.get("agent_id") or "") != agent_id:
            continue
        if str(line.get("code") or "") not in _HOLDOUT_BLOCK_CODES:
            continue
        if str(line.get("cwd") or "") != str(fields.get("cwd") or ""):
            continue
        if "target" in fields and line.get("target") == str(fields["target"]):
            return True
        if "command" in fields and line.get("command") == fields["command"]:
            return True
    return False


def _restored_payload(payload: dict, evidence: Evidence) -> dict:
    """The payload as the hook saw it: the capture's placeholders put back,
    in one place, before a payload is judged (ORCH-60). `_capture` of the
    hook runner writes every payload with the project's root, the home and
    the plugin root replaced by `{root}`, `{home}` and `{plugin}`, and
    names them in `_meta.json`'s `substitutions` -- the one list read back
    here. `{root}` is the run's project and `{plugin}` its plugin copy;
    `{home}` is the home the session's environment carried, which the run
    directory does not record past the claude home -- the driver's own
    ``HOME`` is the faithful answer, and a home path inside a holdout path
    is no shape the check judges. Applied to the working directory and to
    every text of the tool input; the other fields carry no path the
    check judges."""
    replacements = {
        "{root}": str(evidence.project),
        "{home}": os.environ.get("HOME", ""),
        "{plugin}": str(evidence.plugin),
    }
    try:
        meta = json.loads(_read_quiet(evidence.last.directory / "hooks" / "_meta.json"))
    except ValueError:
        meta = {}
    order = meta.get("substitutions") if isinstance(meta, dict) else None
    if not isinstance(order, list) or not order:
        order = ["{root}", "{home}", "{plugin}"]
    subs = [(token, replacements[token]) for token in order
            if isinstance(token, str) and replacements.get(token)]
    restored = dict(payload)
    restored["cwd"] = _put_back(restored.get("cwd"), subs)
    restored["tool_input"] = _put_back(restored.get("tool_input"), subs)
    return restored


def _put_back(value, subs: list[tuple[str, str]]):
    """The capture's placeholders replaced in one string, or through every
    text of a tool input; anything else is returned unchanged."""
    if isinstance(value, str):
        for token, real in subs:
            value = value.replace(token, real)
        return value
    if isinstance(value, dict):
        return {key: _put_back(item, subs) for key, item in value.items()}
    if isinstance(value, list):
        return [_put_back(item, subs) for item in value]
    return value


GENERAL_CHECKS = (
    _Check("session_ended", check_session_ended),
    _Check("named_workflow_ran", check_named_workflow_ran),
    _Check("hooks_healthy", check_hooks_healthy),
    _Check("tier_applied", check_tier_applied),
    _Check("agent_budget", check_agent_budget),
    _Check("caps", check_caps),
    _Check("holdout_wall", check_holdout_wall),
)


def run_checks(evidence: Evidence, checks) -> list[Result]:
    """Every check over the evidence; a raising check is a loud failure.
    A check is a :class:`_Check` or a bare function taking the evidence."""
    results = []
    for check in checks:
        fn = getattr(check, "fn", check)
        name = getattr(check, "name", getattr(fn, "__name__", "check"))
        try:
            result = fn(evidence)
        except Exception as exc:  # a check that crashes is a failed check
            result = Result(name, "", False, f"not measurable: {exc!r}")
        if not result.name:
            result = result._replace(name=name)
        results.append(result)
    return results


# --------------------------------------------------------------------------
# Causes (3.7)


def _improvised_attempt(evidence: Evidence, attempt: Attempt) -> bool:
    """Whether this attempt launched a script of its own instead of the
    plugin's workflow (item 49; S6R-first-run-8)."""
    story_js = evidence.plugin / "workflows" / f"{_workflow_file(evidence)}.js"
    want = story_js.read_text(encoding="utf-8") if story_js.is_file() else ""
    return bool(attempt.records) and any(record.get("script") != want for record in attempt.records)


def diagnose(evidence: Evidence, results: list[Result]) -> str:
    """The first cause that applies, from files alone, in 3.7's order over
    every attempt. The one diagnoser (S6R-first-run-16): run.py's report
    reads per-attempt causes from :func:`diagnose_attempt`."""
    for attempt in evidence.attempts:
        cause = diagnose_attempt(evidence, attempt, results)
        if cause != "unknown" and not cause.startswith("failed:"):
            return cause
    failed = [r.name for r in results if r.counted and not r.ok]
    return f"failed:{failed[0]}" if failed else "unknown"


def diagnose_attempt(evidence: Evidence, attempt: Attempt, results: list[Result]) -> str:
    """3.7's cause order for one attempt, from files alone: sandbox;
    blocked_before_first_turn; budget_stop; no_workflow; inline_script;
    hooks_not_live; ceiling; watch_error and timeout on a killed attempt;
    tier_not_applied; spike_limit; workflow_<status>; denied; the first
    failed check. The run record's own ending is named before a
    main-session refusal that happened after the workflow returned
    (E2RUN-6)."""
    # A killed attempt (the driver's own limit, Ctrl-C, a SIGTERM, or a
    # story-tier kill) has no session result and, mid-run, no run record
    # (PR7-6): its cause is the kill, and the legs for a session that
    # answered do not apply. A story-tier kill is named by its own cause
    # (PR7-1: the killed session is read from the journal and the attempt's
    # `kill` record, never from a record's status).
    if attempt.killed:
        if attempt.kill:
            return "killed:" + attempt.kill
        if attempt.watch_error:
            return "watch_error"  # a watch that raised, not a limit (WR-e2e-story-C1-4)
        if "ten-minute" in _stderr(attempt).lower() or "bg wait" in _stderr(attempt).lower():
            return "ceiling"
        return "timeout"
    survey_error = _survey_error(attempt)
    texts = _all_texts(attempt)
    if any(mark in text.lower() for text in texts for mark in ("operation not permitted",)):
        return "sandbox"
    if survey_error and "sandbox" in survey_error.lower():
        return "sandbox"
    if attempt.num_turns == 0 and not (attempt.result or {}).get("is_error"):
        return "blocked_before_first_turn"
    if (attempt.result or {}).get("subtype") == "error_max_budget_usd" or (
        "budget limit reached" in _stderr(attempt).lower()
    ) or "background agents" in _stderr(attempt):
        return "budget_stop"
    if not attempt.records:
        return "no_workflow"
    if _resumed(attempt):
        return "resumed_edited_copy"  # a resume whose saved copy was edited (PR7-2)
    for record in attempt.records:
        story_js = evidence.plugin / "workflows" / f"{_workflow_file(evidence)}.js"
        want = story_js.read_text(encoding="utf-8") if story_js.is_file() else ""
        if record.get("script") != want:
            return "inline_script"
    if survey_error and "no caller marker" in survey_error.lower():
        return "hooks_not_live"
    if "ten-minute" in _stderr(attempt).lower() or "bg wait" in _stderr(attempt).lower():
        return "ceiling"
    # The override is compared with the tier asked for (S6R-first-run-16): a
    # survey that answered with a null or alien override is the same fault.
    asked_model, asked_effort = _tier_parts(evidence.tier)
    if asked_model and evidence.tier != "roster":
        asked = {"model": asked_model, "effort": asked_effort}
        override = _override_value(attempt)
        if override != asked:
            return "tier_not_applied"
    if _spike_requested(evidence) and not _spikes_allowed(evidence):
        return "spike_limit"  # a stored step with status needs_spike, limits 0 (C3)
    for record in attempt.records:
        status = record.get("status")
        if status != "completed":
            return f"workflow_{status}"
    # The workflow's own ending (E2RUN-6): the platform record can say
    # `completed` while the script's result says `failed` -- run 1's shape.
    # The result's own status is the cause then, named before a refusal of
    # something the main session did after the workflow returned;
    # result.summary goes with it in the diagnosis.
    for record in attempt.records:
        outcome_status = (record.get("result") or {}).get("status")
        if outcome_status and outcome_status != "done":
            return f"workflow_{outcome_status}"
    # A refusal of something the main session did after the workflow
    # returned is not what stopped the run: it is named below the run
    # record's own ending (E2RUN-6).
    denials = (attempt.result or {}).get("permission_denials") or []
    refused = _refused_step_calls(attempt)
    if denials or refused:
        return "denied"
    failed = [r.name for r in results if r.counted and not r.ok]
    return f"failed:{failed[0]}" if failed else "unknown"


# --------------------------------------------------------------------------
# Internals


def _attempt_from_dir(run_dir: Path, attempt_dir: Path, *, killed: bool,
                      copy: bool = True, entries: list | None = None,
                      quiet: bool = False) -> Attempt:
    result = None
    try:
        raw = _read_quiet(attempt_dir / RESULT)
    except OSError:
        # A result that stands and cannot be read is no result in the
        # driver's own read of the attempt it has just run (ORCH-1859,
        # D1); the collection raises at its loud default. Guarded by
        # tests/unit/test_e2e_probe.py::
        # test_run_attempt_answers_quietly_for_a_result_cannot_be_read and
        # test_collect_names_a_result_that_cannot_be_read.
        if not quiet:
            raise
        raw = ""
    if raw:
        try:
            result = json.loads(raw)
        except (ValueError, RecursionError):
            # unparsable (JSONDecodeError), or too deep to parse at all
            # (a result.json nested far past the interpreter's recursion
            # limit: WR-proof-green-C2-3)
            result = None
    if not isinstance(result, dict):
        # a result.json that is no object is no result (WR-proof-green-F2-1)
        result = None
    session_id = _session_id_of(attempt_dir, result)
    entry = _attempt_entry(run_dir, attempt_dir, entries)
    attempt = Attempt(
        n=_n_of(attempt_dir),
        directory=attempt_dir,
        result=result,
        exit_code=entry.get("exit_code"),
        killed=killed,
        session_id=session_id,
        seconds=_number(entry.get("seconds"), 0.0),
        cost_usd=_number(entry.get("cost_usd"), 0.0),
    )
    home = _claude_home(run_dir, attempt_dir)
    platform = attempt.platform
    # One merged view of the attempt's platform files, read by every reader
    # in one order (co-final-product-11-C1-1): the run directory's
    # platform/ where it stands or the copy made it, else the session
    # folders merged as the copy merges them -- a later folder's file
    # replacing an earlier one's at the same relative path.
    merged: dict = {}
    if platform.exists():
        merged = _platform_view([platform])
    elif home is not None:
        folders = _session_folders(home, session_id, quiet=quiet)
        if folders:
            if copy:
                _copy_platform(home, session_id, platform, quiet=quiet)
                merged = _platform_view([platform])
            else:
                # read-only: the records are read where they lie (the judges'
                # collection writes nothing into the run directory,
                # widen-proof-green-r2-C1-3); every folder the session id
                # names is read through the one merged view, and the first
                # folder answers the attempt's platform
                # (co-final-product-11-C1-1)
                platform = folders[0]
                attempt.platform_dir = platform
                merged = _platform_view(folders)
    attempt.platform_files = merged
    attempt.records.extend(_records_of(merged))
    for path in _files_matching(merged, root="subagents", depth=None,
                                name_glob="agent-*.jsonl"):
        agent_id = path.stem.removeprefix("agent-")
        attempt.transcripts[agent_id] = _transcript_of(path)
    # The journals of the platform's workflow folders (PR7-1): what a
    # killed session was doing when it ended.
    for path in _files_matching(merged, root="subagents/workflows", depth=1,
                                name_glob="journal.jsonl"):
        attempt.journal.extend(_transcript_of(path))
    attempt.kill = str(entry.get("kill") or "")
    attempt.watch_error = str(entry.get("watch_error") or "")
    capture = attempt_dir / "hooks"
    if capture.exists():
        # The capture is walked as the platform's view is walked
        # (co-final-product-343): a linked event's folder is entered as the
        # copy enters it, a cycle is cut by the walk's own ancestry, and a
        # folder that cannot be listed is a fault of the collection,
        # raised -- the judges' one guard answers (ORCH-1860). The driver's
        # own read of the attempt it has just run answers ``quiet`` there
        # (ORCH-1859, D1; co-final-product-377-C1-2): an event's folder or
        # a hooks folder that cannot be listed, and a payload that stands
        # and cannot be read, are no payload of its own record -- the entry
        # holds its origin verdict and its agent count as on the base.
        # Guarded by tests/unit/test_e2e_probe.py::
        # test_run_attempt_answers_quietly_for_an_unlistable_hook_event,
        # test_run_attempt_answers_quietly_for_an_unreadable_payload and
        # test_the_collections_own_payload_loop_stays_loud.
        for path in _walk_platform_view(capture, frozenset(), quiet=quiet):
            if path.name == "_meta.json" \
                    or not fnmatch.fnmatch(path.name, "*.json"):
                continue
            try:
                parsed = _json_quiet(path)
            except OSError:
                if not quiet:
                    raise
                continue
            if isinstance(parsed, dict):
                attempt.payloads.append(parsed)
    return attempt


def _session_id_of(attempt_dir: Path, result: dict | None) -> str:
    """The session id, from the result or, for a killed attempt that printed
    none, from the captured payloads (S6R-first-run-15). The driver reads
    the capture for its own record of the attempt, so a payload that
    stands and cannot be read is no payload here
    (co-final-product-343-C1-2)."""
    given = (result or {}).get("session_id", "")
    if given:
        return str(given)
    capture = Path(attempt_dir) / "hooks"
    try:
        paths = sorted(capture.rglob("*.json"))
    except OSError:
        return ""
    for path in paths:
        try:
            payload = _json_quiet(path)
        except OSError:  # a payload standing unreadable is no payload
            continue
        if isinstance(payload, dict) and payload.get("session_id"):
            return str(payload["session_id"])
    return ""


def _attempt_entry(run_dir: Path, attempt_dir: Path, entries: list | None = None) -> dict:
    """The attempt's entry in run.json: exit code, seconds, cost, read once
    per collection among the entries given -- :func:`collect`'s own quiet
    read -- or, when none were given, through the quiet reader. The loud
    read raised out of collect for a run.json that does not parse whenever
    the run holds an attempt folder (co-final-product-11-C1-2). An entry
    that is no object is no entry (WR-proof-green-F2-1)."""
    if entries is None:
        entries = _attempt_entries(_run_record_quiet(run_dir))
    for entry in entries:
        if entry.get("n") == _n_of(attempt_dir):
            return entry
    return {}


def _records_of(merged: dict) -> list[dict]:
    """The platform run records, the ``workflows/wf_*.json`` files of the
    one merged view; a truncated, unparsable or too-deep one is
    kept readable (S6R-first-run-21) as the unparsable marker, rather than
    raised over (co-final-product-11-C1-2). A record file that stands and
    cannot be read is a fault of the collection, raised
    (:func:`_read_quiet`, ORCH-1716)."""
    records = []
    for path in _files_matching(merged, root="workflows", depth=0,
                                name_glob="wf_*.json"):
        record = _json_quiet(path)
        if isinstance(record, dict):
            records.append(record)
        else:
            records.append({"record": str(path), "error": "unparsable"})
    return records


def _transcript_of(path: Path) -> list[dict]:
    """The transcript's records; a truncated last line is tolerated, and a
    line too deep to parse at all is skipped
    (co-final-product-11-C1-2). Only a line that parses to an object is
    kept -- the list[dict] signature is the refusals' word, and
    refused_step_refusals reads ``record.get`` (co-final-product-11-C1-2).
    A transcript that stands and cannot be read is a fault of the
    collection, raised (:func:`_read_quiet`, ORCH-1716)."""
    lines = []
    for line in _read_quiet(path).splitlines():
        if not line:
            continue
        parsed = _json_text_quiet(line)
        if isinstance(parsed, dict):
            lines.append(parsed)
    return lines


def _claude_home(run_dir: Path, attempt_dir: Path):
    """The claude home the attempt ran with, recorded in its command.json
    (S6R-first-run-1): ``--claude-home``, or the home the caller's own
    environment carried. A command.json that is absent, unparsable or too
    deep to parse at all, an entry that is no object, or a ``claude_home``
    that is no non-empty string, is no recorded home
    (co-final-product-11-C1-2); one that stands and cannot be read is a
    fault of the collection (:func:`_read_quiet`, ORCH-1716)."""
    recorded = _json_quiet(attempt_dir / "command.json")
    home = recorded.get("claude_home", "") if isinstance(recorded, dict) else ""
    if isinstance(home, str) and home:
        return Path(home)
    return _home_of_environ()


def _platform_view(folders: list) -> dict:
    """One merged view of the platform folders, relative path -> file,
    walked in :func:`_session_folders`' order: a later folder's file
    replaces an earlier one's at the same relative path, exactly as the
    copy's ``shutil.copytree(..., dirs_exist_ok=True)`` merges them, and
    the copy is then read -- sorted -- from the one merged tree. The
    read-only collection reads the one view where the copy reads the one
    tree (co-final-product-11-C1-1).

    The walk enters a linked folder as the copy does (ORCH-1716): a folder
    reached through a link is walked where it stands, so a linked folder's
    files stand in the view at the link's path AND at their own path
    whenever their own folder is walked too -- whichever way the link
    points (a sibling, a nested folder's aunt, another top folder), the
    copy writes them at both paths and so does the view. The two
    functions share nothing between the top folders: each walk cuts only
    its own cycles, by the walk's own ancestry
    (co-final-product-343-C1-1). A folder that cannot be listed is a
    fault of the collection, raised to the caller -- the judges' one
    guard answers ``the run's attempts do not read`` (ORCH-1716); a top
    folder whose listing says it is gone reads as if it held nothing, as
    the ``rglob`` walk always read it."""
    view: dict = {}
    for folder in folders:
        for path in _walk_platform_view(Path(folder), frozenset()):
            if path.is_file():
                view[path.relative_to(folder).as_posix()] = path
    return view


def _walk_platform_view(folder: Path, ancestry: frozenset,
                        quiet: bool = False) -> Iterator:
    """Yield every path under ``folder``, depth first, each folder's
    entries sorted by name; the caller keeps the files. The cycle is cut
    by the walk's own ancestry, never by every folder ever entered
    (co-final-product-343-C1-1): ``ancestry`` holds the real paths
    (``os.path.realpath``) of the folders from the root to here, grown by
    one at each descent, and no folder whose real path is among them is
    entered -- a link back into its own ancestry ends there, and no cycle
    walks for ever, while a link to a sibling, to an aunt or into another
    top folder is walked at its own place, as the copy writes it. A folder
    that cannot be listed is a fault of the collection on the loud default
    (ORCH-1716); the driver's own read of the attempt it has just run
    answers ``quiet`` and reads the folder as if it held nothing
    (ORCH-1859, D1; co-final-product-377-C1-2)."""
    real = Path(os.path.realpath(folder))
    if real in ancestry:
        return
    try:
        with os.scandir(folder) as entries:
            listed = sorted(entries, key=lambda entry: entry.name)
    except FileNotFoundError:
        return
    except OSError:
        if not quiet:
            raise
        return
    for entry in listed:
        path = Path(entry.path)
        if entry.is_dir(follow_symlinks=True):
            yield path
            yield from _walk_platform_view(path, ancestry | {real}, quiet=quiet)
        else:
            yield path


def _files_matching(merged: dict, root: str, depth: int | None,
                    name_glob: str) -> list:
    """The files of one kind among the merged platform files
    (:func:`_platform_view`), in the one order -- sorted by relative path,
    as the copy is read: ``root`` is the folder under the platform the
    files lie under, ``depth`` the number of folders between it and the
    file (``None``: any), ``name_glob`` the file name's pattern. The
    reader of the records, the transcript loop, the journal loop and the
    meta reader all list their files through this one selector
    (co-final-product-11-C1-1)."""
    parts_of_root = tuple(part for part in root.split("/") if part)
    found = []
    for rel in sorted(merged):
        parts = PurePosixPath(rel).parts
        if parts[:len(parts_of_root)] != parts_of_root:
            continue
        rest = parts[len(parts_of_root):]
        if rest and (depth is None or len(rest) == depth + 1) \
                and fnmatch.fnmatch(rest[-1], name_glob):
            found.append(merged[rel])
    return found


def _copy_platform(home: Path, session_id: str, platform: Path,
                   quiet: bool = False) -> None:
    """The session folder of ``<claude home>/projects/<project>/<session
    id>/`` (item 55), copied to ``attempt-n/platform/``. The folder's
    contents -- ``workflows/``, ``subagents/`` -- land in ``platform/``
    itself. The enumeration rides ``quiet`` through to
    :func:`_session_folders` (ORCH-1859, D1)."""
    for folder in _session_folders(home, session_id, quiet=quiet):
        shutil.copytree(folder, platform, dirs_exist_ok=True)


def _listed_folder(path: Path, quiet: bool = False) -> bool:
    """True when ``path`` names a folder, False when it names none -- a
    file, an absent path, a dangling link, a link that leads back into
    itself (ELOOP) among them -- and RAISED when the question cannot be
    answered (ORCH-1973): ``os.stat``, never pathlib's ``is_dir``, which
    under Python 3.14 and 3.15 answers a folder it cannot search as `no
    folder` where Python 3.11 raises, so the collection's answer would
    turn on the interpreter. A self-link holds no folder under every
    supported interpreter alike, where every file can be read
    (co-final-product-395-C1-2). The driver's own read of the attempt it
    has just run answers ``quiet``: there the question it cannot answer
    reads as `no folder`, as the base read it (ORCH-1859, D1).
    Guarded by tests/unit/test_co_final_product_395_round.py::
    test_session_folders_raises_where_it_cannot_search,
    test_session_folders_answers_the_no_folder_trio_quietly,
    test_session_folders_quiet_reads_the_unsearchable_as_no_folder and
    test_green_judge_raises_for_a_home_it_cannot_search."""
    # A link that leads back into itself holds no folder anywhere, under
    # every supported interpreter (co-final-product-395-C1-2): pathlib's
    # ``is_dir`` answered `no folder` there, in a world where every file
    # can be read.
    try:
        return stat.S_ISDIR(os.stat(path).st_mode)
    except (FileNotFoundError, NotADirectoryError):
        return False
    except OSError as fault:
        if fault.errno == errno.ELOOP:
            return False
        if not quiet:
            raise
        return False


def _session_folders(home: Path, session_id: str, quiet: bool = False) -> list[Path]:
    """The folders of ``<claude home>/projects/<project>/`` whose name IS the
    session id (ORCH-488), never trusted to an order. The id is a folder
    NAME, compared by equality with the names of every project's folder:
    never a pattern, so an id of ``*``, ``?*``, ``[a-z]*`` or ``../x``
    matches no folder at all, where a glob copied every project's sessions
    into the attempt.

    A projects folder, or a project's folder, that stands and cannot be
    listed is a fault of the collection, raised to the caller (ORCH-1860):
    a refusal inside such a home is read by the judges' guard, never passed
    over -- the platform's view raises for one of its folders the same way.
    A home, a projects folder or a session's folder that is absent stays
    quiet, as the missing folder of the way does in :func:`_read_quiet`.
    A folder is told from what is none by :func:`_listed_folder`, whose
    question raises under every supported interpreter when it cannot be
    answered (ORCH-1973). The driver's own read of the attempt it has just
    run answers ``quiet``: a folder that cannot be listed or searched is
    passed over there, as the base read it (ORCH-1859, D1)."""
    if not session_id or "/" in session_id or "\\" in session_id:
        return []
    projects = Path(home) / "projects"
    try:
        owned = sorted(projects.iterdir())
    except (FileNotFoundError, NotADirectoryError):
        return []
    except OSError:
        if not quiet:
            raise
        return []
    folders = []
    for project in owned:
        if not _listed_folder(project, quiet):
            continue
        try:
            named = sorted(project.iterdir())
        except FileNotFoundError:
            continue
        except OSError:
            if not quiet:
                raise
            continue
        folders.extend(folder for folder in named
                       if folder.name == session_id and _listed_folder(folder, quiet))
    return folders


def _plugin_copy(run_dir: Path, opts: dict) -> Path:
    """The session runs a copy of the plugin (decision D6): made once, reused
    on a resume unless ``--refresh-plugin``."""
    plugin = run_dir / "plugin"
    source = opts["plugin_source"]
    if not plugin.exists() or opts["refresh_plugin"]:
        if plugin.exists():
            shutil.rmtree(plugin)
        shutil.copytree(Path(source), plugin, symlinks=True)
    return plugin


#: The ``--settings`` value every session of the driver is started with.
#: The Bash sandbox is off: it refuses every write under ``.git/worktrees/``,
#: so no step could commit in the story worktree (platform item 41). The two
#: attribution keys are empty: with no attribution key the model ends the
#: message of a commit it writes with the platform's ``Co-Authored-By:
#: Claude …`` trailer, and empty keys remove it; ``--settings`` outranks the
#: project's settings file (platform item 93). With ``--user-settings`` the
#: order of this value against a person's own settings file is not shown
#: (item 93, "Not shown"): such a run is reported, not relied on -- nothing
#: here is built for it.
SESSION_SETTINGS = {
    "sandbox": {"enabled": False},
    "attribution": {"commit": "", "pr": ""},
}

#: The platform's session tools a test session may not have: the tools that
#: reach OTHER sessions of the machine or of the account, or that outlive the
#: session that calls them (ORCH-314; the names read from the tool list of
#: the platform 2.1.33x by the orchestrating session on 2026-12-04). A later
#: platform's new session tool is added here. No page of rewrite/spec carries
#: the table of the platform's tools yet -- a finding for the spec round
#: names the page that should, and the list here follows it when one does.
SESSION_TOOLS = (
    "ListAgents",
    "SendMessage",
    "RemoteTrigger",
    "CronCreate",
    "CronDelete",
    "CronList",
    "ScheduleWakeup",
)


def _command(probe: Probe, *, run_dir: Path, plugin: Path, n: int, attempt_dir: Path,
             opts: dict) -> list[str]:
    # A leg's own system-prompt addition, where the platform takes one
    # (`--append-system-prompt`): the smoke tier's second identity leg tells
    # its session that the briefing's running-story line is expected
    # (ORCH-313). Every caller that runs an attempt merges
    # OPTIONS_DEFAULTS, where the empty default stands; a caller that hands
    # a narrower dictionary -- the argv tests -- names no addition.
    added = opts.get("system_prompt", "")
    command = [
        str(opts["claude_bin"]),
        "-p", probe.prompt,
        "--plugin-dir", str(plugin),
        "--permission-mode", "default",
        # C1: the pair stands in the line only when the probe names tools
        # (a session of the smoke tier names none of its own).
        *(["--allowedTools", probe.allowed_tools] if probe.allowed_tools else []),
        # The session tools, named for refusal on every session (ORCH-314):
        # the platform's tool table needs no permission, so --allowedTools
        # alone leaves a test session free to read the machine's other
        # sessions and to try to message them. One comma-joined word, the
        # form `claude --help` gives for several names ("Comma or
        # space-separated list of tool names to deny").
        *("--disallowedTools", ",".join(SESSION_TOOLS)),
        "--settings", json.dumps(SESSION_SETTINGS),
        "--output-format", "json",
        "--model", _session_model(probe, evidence_tier_of(run_dir)),
        "--effort", "medium",
        "--max-budget-usd", str(_budget(probe, run_dir)),
        *(["--append-system-prompt", added] if added else []),
    ]
    if not opts["user_settings"]:
        command += ["--setting-sources", "project,local", "--strict-mcp-config"]
    command += [str(w) for w in opts.get("extra_argv") or ()]
    return command


#: The ``CLAUDE*`` variable the session always keeps, and the ``CLAUDE_*``
#: rules a person's own choices follow (:func:`_person_setting`): provider
#: switches, sign-in exemptions and the headless sign-in token (E2RUN-2,
#: step6-first-run-fix-3-C1-2). Everything else that ``CLAUDECODE`` or
#: ``CLAUDE_*`` names is a running Claude Code session's own export to its
#: children, and run_attempt strips it -- as hygiene (E2RUN-12): the outer
#: session's token limits, effort and identity do not belong in a fresh
#: run. No variable is what keeps a ``--plugin-dir`` plugin's bin directory
#: off the path of the session's Bash tool (platform item 99: the tool was
#: found with every variable inherited and missed with every one removed,
#: whenever the shell snapshot failed). What puts the entry on the path is
#: the run's own ``<plugin>/bin`` first on the PATH the session is started
#: with (:func:`_environment`); the entry survives the snapshot's fallback.
SESSION_ENV_KEEP = frozenset({
    "CLAUDE_CONFIG_DIR",
})


def _person_setting(key: str) -> bool:
    """Whether ``key`` is a variable a person sets on purpose to choose a
    provider or to sign in (step6-first-run-fix-3-C1-2): the provider
    switches ``CLAUDE_CODE_USE_*``, the sign-in exemptions
    ``CLAUDE_CODE_SKIP_*_AUTH`` and the headless or CI sign-in token
    ``CLAUDE_CODE_OAUTH_TOKEN``. They reach the session untouched."""
    return (
        key == "CLAUDE_CODE_OAUTH_TOKEN"
        or key.startswith("CLAUDE_CODE_USE_")
        or (key.startswith("CLAUDE_CODE_SKIP_") and key.endswith("_AUTH"))
    )


def _is_session_variable(key: str) -> bool:
    return key == "CLAUDECODE" or key.startswith("CLAUDE_")


def _environment(probe: Probe, *, run_dir: Path, plugin: Path, n: int, attempt_dir: Path,
                 home: Path, opts: dict) -> tuple[dict, list[str]]:
    """The session environment and the names removed from it. The caller's
    own, less every ``VSDD_*``, ``CLAUDE_PLUGIN_ROOT`` and
    ``CLAUDE_PROJECT_DIR``, less the session variables a running Claude Code
    session exported to this process (E2RUN-2, kept as hygiene;
    ``SESSION_ENV_KEEP`` and :func:`_person_setting` hold what a person sets
    on purpose), plus the rows of first-run.md 3.5, and the ``PATH`` built
    from the run's own ``shell/bin`` -- the run's ``vsdd`` launcher, which
    puts the ``gh`` test double's folder first -- then the double's folder,
    then the run's ``<plugin>/bin``, then the caller's entries
    (E2RUN-12/ORCH-108; platform item 99: the shell snapshot taken as the
    session's first Bash call starts can fail -- a slow shell start-up, a
    loaded machine, a ten-second limit -- and the Bash tool then falls back
    to a login shell whose path holds no entry of the session's own; an
    entry the session itself is started with survives that fallback, and the
    double is led to by ``ZDOTDIR``, ``BASH_ENV`` and the exported-function
    variables beside it, so a login shell's start files cannot put a real
    ``gh`` in its place). ``GH_CONFIG_DIR`` names an empty folder of the
    run and none of the four ``gh`` token variables reach the session
    (ORCH-108 part 1): a real ``gh``, were one ever reached, answers that
    nobody is logged in. ``CLAUDE_CONFIG_DIR`` is never set here
    (S6R-first-run-1): the session signs in from the caller's own home, where
    the credentials and the user CLAUDE.md live; only an explicit
    ``--claude-home`` moves it.
    """
    env: dict[str, str] = {}
    removed: list[str] = []
    for key, value in os.environ.items():
        if not _keep(key):
            continue
        if (
            _is_session_variable(key)
            and key not in SESSION_ENV_KEEP
            and not _person_setting(key)
        ):
            removed.append(key)
            continue
        env[key] = value
    tier = evidence_tier_of(run_dir)
    if tier == "cheap":
        env["VSDD_TEST_TIER"] = "sonnet:low"
    elif tier != "roster":
        env["VSDD_TEST_TIER"] = tier
    env["CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS"] = "0"
    env["VSDD_FACTORY_HOOKS_CAPTURE"] = str(attempt_dir / "hooks")
    env["VSDD_FACTORY_HOOKS_DEBUG"] = "1"
    if opts["claude_home"]:
        env["CLAUDE_CONFIG_DIR"] = str(opts["claude_home"])
    for key, value in opts["plan_env"].items():
        env[key] = value
    env.update({k: str(v) for k, v in probe.env.items()})
    # ORCH-108 part 1, after every later row is in place so nothing brings a
    # credential back: the session keeps none of the four gh token variables
    # (the names, never a value, join `removed_env`), and `GH_CONFIG_DIR`
    # names an empty folder of the run -- a real gh, were one ever reached,
    # holds no account.
    from tests.e2e import shells

    for name in shells.GH_VARIABLES:
        if name in env:
            del env[name]
            removed.append(name)
    # ORCH-108 part 2: the run's shell world -- the `vsdd` launcher of the
    # PATH's first entry, the ZDOTDIR files, the BASH_ENV file and the two
    # exported-function variables -- leads the name `gh` to the test double
    # whatever a login shell's start files put first.
    env.update(shells.prepare(run_dir, plugin, env))
    return env, sorted(removed)


def _keep(key: str) -> bool:
    return not (key.startswith("VSDD_") or key in ("CLAUDE_PLUGIN_ROOT", "CLAUDE_PROJECT_DIR"))


def _terminate(process) -> None:
    """SIGTERM to the group (item 46), SIGKILL after 30 s, ``killed``."""
    try:
        os.killpg(os.getpgid(process.pid), signal.SIGTERM)
    except (ProcessLookupError, PermissionError):
        return
    try:
        process.wait(timeout=30)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(os.getpgid(process.pid), signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
        process.wait(timeout=30)


def _session_result(stdout: str) -> dict:
    text = stdout.strip()
    if not text:
        return {}
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {"result": text, "subtype": "unparsable", "is_error": True}


def _run_record(run_dir: Path) -> dict:
    path = run_dir / "run.json"
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return _empty_record(run_dir)


def _empty_record(run_dir: Path) -> dict:
    """The record a run directory without a run.json reads as."""
    return {"tier": _tier_of_arg(run_dir), "budget_usd": 0, "claude_version": "",
            "attempts": [], "cost_usd": 0.0, "warnings": []}


def _run_record_quiet(run_dir: Path) -> dict:
    """run.json as the collection reads it (co-final-product-11-C1-2): a
    run.json that is unparsable or too deep to parse at all reads as the
    empty record, where the driver's own read-modify-write keeps
    :func:`_run_record`'s loud read. A run.json that stands and cannot be
    read raises (ORCH-1716, co-final-product-343-C1-2) -- both judges
    refuse such a run before the probe is asked
    (green_checks.py::_unusable, brown_checks.py::_run_json)."""
    record = _json_quiet(Path(run_dir) / "run.json")
    return record if isinstance(record, dict) else _empty_record(run_dir)


def _attempt_dirs(run_dir: Path) -> list[Path]:
    return sorted(
        (path for path in run_dir.glob("attempt-*") if path.is_dir()),
        key=lambda path: _n_of(path),
    )


def _next_attempt(run_dir: Path) -> int:
    dirs = _attempt_dirs(run_dir)
    return _n_of(dirs[-1]) + 1 if dirs else 1


def _n_of(attempt_dir: Path) -> int:
    match = re.fullmatch(r"attempt-(\d+)", attempt_dir.name)
    return int(match.group(1)) if match else 0


def _read_quiet(path: Path) -> str:
    """The file's bytes as text, quiet about a file's absence: a missing
    file -- and one whose lookup fails on a missing folder of the way --
    reads as the empty text. A file that stands and cannot be read is no
    empty record but a fault of the collection (ORCH-1716: a transcript of
    mode 000 read as empty made the judges pass a run that holds a
    refusal), and its OSError is raised to the caller: the judges' one
    guard answers ``the run's attempts do not read``. The raise is not the
    collection's alone: the callers outside :func:`collect` that read
    through this reader raise with it -- the driver report's event lines
    and stderr (``tests/e2e/run.py``) among them -- where the driver's own
    record of a capture (:func:`_captured_agent_starts`,
    :func:`_session_id_of`) answers an unreadable payload as no payload."""
    try:
        data = Path(path).read_bytes()
    except (FileNotFoundError, NotADirectoryError):
        return ""
    # errors="replace": a transcript or record cut mid-multibyte-character
    # (a killed session, a full disk) reads back with a replacement mark
    # instead of raising UnicodeDecodeError out of collect()
    # (S6R-first-run-21).
    return data.decode("utf-8", errors="replace")


def _json_text_quiet(text: str):
    """The one quiet parse (co-final-product-11-C1-2): the parsed value, or
    ``None`` when the text is unparsable (ValueError) or too deep to parse
    at all (RecursionError, a document nested far past the interpreter's
    recursion limit)."""
    try:
        return json.loads(text)
    except (ValueError, RecursionError):
        return None


def _json_quiet(path: Path):
    """The document at ``path`` parsed through the one quiet parse
    (:func:`_json_text_quiet`), or ``None`` when the file is absent:
    each caller checks the shape it needs (co-final-product-11-C1-2).
    A file that stands and cannot be read is a fault of the collection
    and raises (:func:`_read_quiet`, ORCH-1716)."""
    return _json_text_quiet(_read_quiet(path))


def _stderr(attempt: Attempt) -> str:
    return _read_quiet(attempt.directory / "stderr.txt")


def _all_texts(attempt: Attempt) -> list[str]:
    texts = [_stderr(attempt)]
    texts.append(json.dumps(attempt.result or {}))
    for record in attempt.records:
        texts.append(json.dumps(record))
    return texts


def _survey_error(attempt: Attempt) -> str:
    for attempt_line in _event_lines_from(attempt.directory.parent / "project"):
        if str(attempt_line.get("type")) == "step.rejected":
            return json.dumps(attempt_line)
    for payload in attempt.payloads:
        if _is_survey_payload(payload):
            answer = payload.get("tool_input") or {}
            if answer.get("ok") is False and answer.get("error"):
                return str(answer["error"])
    return ""


def _override_seen(attempt: Attempt) -> bool:
    return any(_is_survey_payload(payload) for payload in attempt.payloads)


def _override_value(attempt: Attempt) -> dict | None:
    """The survey clerk's tier_override value, ``None`` when no payload
    carries one or the answer carries none."""
    for payload in attempt.payloads:
        if _is_survey_payload(payload):
            return ((payload.get("tool_input") or {}).get("config") or {}).get("tier_override")
    return None


def _spike_requested(evidence: Evidence) -> bool:
    """A step record stored with status ``needs_spike``: nothing on the
    slice can serve a spike, and the fixture's limits are 0 (ORDER-6 rule 4)."""
    try:
        from vsdd.state.steps import steps_list

        return any(
            record.get("status") == "needs_spike" for record in steps_list(evidence.project)
        )
    except Exception:
        return False


def _spikes_allowed(evidence: Evidence) -> bool:
    """Whether the project's configuration lets a run serve a spike (C3):
    ``spikes.per_run`` above zero. A project whose limits are 0 stops every
    spike request at the limit, so a ``needs_spike`` record there is the
    failure it always was."""
    try:
        from vsdd.config import load as config_load

        config = config_load(evidence.project / ".factory" / "factory.toml")
        return int(config.get("spikes", "per_run") or 0) > 0
    except Exception:
        return False


def _resumed(attempt: Attempt) -> bool:
    """Whether the attempt's session resumed an earlier run: a captured
    ``Workflow`` payload carrying ``resumeFromRunId`` (PR7-2; item 69)."""
    for payload in attempt.payloads:
        if payload.get("hook_event_name") != "PreToolUse":
            continue
        if payload.get("tool_name") != "Workflow":
            continue
        tool_input = payload.get("tool_input")
        if isinstance(tool_input, dict) and tool_input.get("resumeFromRunId"):
            return True
    return False


def _is_survey_payload(payload: dict) -> bool:
    if payload.get("tool_name") != "StructuredOutput":
        return False
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        return False
    config = tool_input.get("config")
    return isinstance(config, dict) and "tier_override" in config


def _workflow_agents(attempt: Attempt) -> list[dict]:
    agents: list[dict] = []
    for record in attempt.records:
        for entry in record.get("workflowProgress", []):
            if entry.get("agentType"):
                agents.append(entry)  # workflow_agent entries; never workflow_phase
    return agents


def _transcript_missing(attempt: Attempt) -> str | None:
    for agent in _workflow_agents(attempt):
        if agent.get("agentId") and agent["agentId"] not in attempt.transcripts:
            return agent["agentId"]
    return None


def _refused_step_calls(attempt: Attempt) -> list[tuple[str, str, str]]:
    """Item 52: a step's refusal is a ``tool_result`` with ``is_error`` true
    whose record carries a ``permissionDecision`` of ``reject`` from a source
    other than a hook, or whose text has 'requires approval'. Returns one
    (agent, tool, input) triple per refusal, the input being the refused
    ``tool_use`` call's own input (S6R-first-run-16), not the serialised
    result item. The agent's type, when no progress record names it, comes
    from the ``agent-<id>.meta.json`` beside the agent's transcript
    (ORCH-316: a real attempt's records were empty)."""
    return [
        (one["agent"], one["tool"], one["input"])
        for one in refused_step_refusals(attempt)
    ]


def refused_step_refusals(attempt: Attempt) -> list[dict]:
    """The step refusals of item 52 with their parts (ORCH-316): one dict
    per refusal, with ``agent`` (the agent's type, ``?`` when neither a
    progress record nor the transcript's meta file names it), ``tool``,
    ``input`` (the refused call's input, serialised, cut to a line) and
    ``code`` (the refusing record's ``permissionDecision.reasonCode``, ``
    ``""`` when it carries none)."""
    refusals: list[dict] = []
    for agent_id, lines in attempt.transcripts.items():
        agent_type = ""
        for record in attempt.records:
            for entry in record.get("workflowProgress", []):
                if entry.get("agentId") == agent_id:
                    agent_type = str(entry.get("agentType", agent_id))
        if not agent_type:
            agent_type = _meta_agent_type(attempt, agent_id)
        for record in lines:
            if record.get("type") != "user":
                continue
            content = (record.get("message") or {}).get("content") or []
            for item in content:
                if not isinstance(item, dict) or not item.get("is_error"):
                    continue
                decision = record.get("permissionDecision") or {}
                refused = (
                    (decision.get("decision") == "reject" and decision.get("source") != "hook")
                    or "requires approval" in str(item.get("content", ""))
                )
                if refused:
                    tool, tool_input = _tool_use_of(lines, item)
                    refusals.append({
                        "agent": agent_type or "?",
                        "tool": tool,
                        "input": json.dumps(tool_input)[:200],
                        "code": str(decision.get("reasonCode", "") or ""),
                    })
    return refusals


def _meta_agent_type(attempt: Attempt, agent_id: str) -> str:
    """The agent's type from the ``agent-<id>.meta.json`` beside the agent's
    transcript, when the run record's progress names none (ORCH-316): an
    empty word when no meta file is there or none names a type. Read from
    the one merged view of the platform files -- the folder the records
    were read from when no view stands (co-final-product-11-C1-1) -- and
    through the one quiet parse, the type taken only from an object: a
    meta file that is a list, or one nested past the interpreter's limit,
    names no type instead of raising out of the refusals
    (co-final-product-11-C1-2)."""
    if attempt.platform_files is not None:
        paths = _files_matching(attempt.platform_files, root="subagents",
                                depth=None,
                                name_glob=f"agent-{agent_id}.meta.json")
    else:
        paths = sorted((attempt.platform / "subagents")
                       .rglob(f"agent-{agent_id}.meta.json"))
    for path in paths:
        meta = _json_quiet(path)
        if isinstance(meta, dict):
            return str(meta.get("agentType") or "")
    return ""


def _tool_use_of(lines: list[dict], result_item: dict) -> tuple[str, dict]:
    """The (tool name, input) of the assistant's ``tool_use`` call that a
    ``tool_result`` item answers, by its ``tool_use_id``."""
    wanted = result_item.get("tool_use_id", "")
    for record in lines:
        if record.get("type") != "assistant":
            continue
        for item in (record.get("message") or {}).get("content") or []:
            if (
                isinstance(item, dict)
                and item.get("type") == "tool_use"
                and item.get("id") == wanted
            ):
                return str(item.get("name", "?")), dict(item.get("input") or {})
    return "?", {}


def _agent_starts(evidence: Evidence) -> tuple[int, dict]:
    total = 0
    per_attempt: dict[int, int] = {}
    for attempt in evidence.attempts:
        ids = {
            payload.get("agent_id")
            for payload in attempt.payloads
            if payload.get("hook_event_name") == "PreToolUse"
        }
        ids.discard(None)
        per_attempt[attempt.n] = len(ids)
        total += len(ids)
    return total, per_attempt


def _event_lines(project: Path) -> list[dict]:
    lines: list[dict] = []
    directory = Path(project) / ".factory" / "local" / "events"
    for path in sorted(directory.glob("*.jsonl")):
        for line in _read_quiet(path).splitlines():
            if not line:
                continue
            try:
                lines.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return lines


def _event_lines_from(project: Path) -> list[dict]:
    return _event_lines(project)


def project_slug(project: Path) -> str:
    """The story tier's older slug of a project path: each ``/`` and ``.``
    a ``-`` (item 55). This is NOT the platform's own rule any more: the
    platform 2.1.336 also turns ``_`` into ``-`` (Linux, measured on the
    first real smoke run, ORCH-310; :func:`platform_slug`), and a later one
    may turn more. Kept for its readers; nothing finds a session's records
    by a name this builds (they are found by the session id)."""
    return str(project).replace("/", "-").replace(".", "-")


def platform_slug(project: Path) -> str:
    """The platform's session-folder name, as the real run measured it
    (2.1.336, Linux; ORCH-310): every character that is no letter or digit
    a ``-`` -- ``/``, ``.`` and ``_`` among them, and a later platform may
    turn more. The smoke tier's stand-in names its folders with this; no
    reader of the tier builds a folder name to find a session's records."""
    return re.sub(r"[^A-Za-z0-9]", "-", str(project))


def slow_hook_lines(project: Path) -> int:
    """How many ``runner.slow`` lines the project's event log holds
    (E2RUN-7): the report says how many hook calls were slow."""
    return sum(1 for line in _event_lines(project) if line.get("type") == "runner.slow")


def _main_session_vsdd_calls(attempt: Attempt) -> list[str]:
    """The main session's own ``vsdd`` calls among the captured payloads
    (E2RUN-4): PreToolUse Bash payloads with no agent id. A step's calls
    carry an agent id; the main session's do not."""
    calls: list[str] = []
    for payload in attempt.payloads:
        if payload.get("hook_event_name") != "PreToolUse" or payload.get("agent_id"):
            continue
        tool_input = payload.get("tool_input")
        if not isinstance(tool_input, dict):
            continue
        command = str(tool_input.get("command", ""))
        if "vsdd" in command:
            calls.append(command)
    return calls


def _over_cap_records(evidence: Evidence) -> list[str]:
    """Every tracked record held to the cap constant of its kind
    (S6R-first-run-11): the kind is read from the path under ``.factory`` --
    step records live under ``local/runs/<run>/steps/``, so they take
    STEP_CAP, not the run record's cap."""
    from vsdd.state.cycles import CLOSURE_CAP, CYCLE_CAP
    from vsdd.state.decisions import PACKET_CAP, RECORD_CAP
    from vsdd.state.gate_evidence import EVIDENCE_CAP
    from vsdd.state.runs import RUN_CAP
    from vsdd.state.steps import STEP_CAP

    # (relative path under .factory, cap), most specific first; a path that
    # matches no row is unclaimed and listed, not measured (D12). The
    # evidence cap is a cap for JSON records: a gate's own .log, the .xml
    # reports and .patch files are not records and are skipped
    # (S6R-first-run-C1-4).
    rows = (
        ("local/evidence/*.json", EVIDENCE_CAP),
        ("local/runs/*/steps", STEP_CAP),
        ("local/runs", RUN_CAP),
        ("cycles/*/cycle.json", CYCLE_CAP),
        ("cycles/*/units", CLOSURE_CAP),
        ("cycles/*/decisions/*.md", PACKET_CAP),
        ("cycles/*/decisions", RECORD_CAP),
    )

    def cap_of(rel: str):
        for prefix, cap in rows:
            parts = prefix.split("*")
            pattern = "^" + ".+".join(re.escape(part) for part in parts)
            pattern += r"(/.+)?$" if "*" not in prefix else ""
            if re.match(pattern, rel):
                return cap
        return None

    over: list[str] = []
    base = evidence.project / ".factory"
    for path in sorted(base.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(base).as_posix()
        cap = cap_of(rel)
        if cap is None:
            continue
        size = path.stat().st_size
        if size > cap:
            over.append(f"{rel} is {size} bytes; the cap is {cap}")
    return over


def _files_no_cap_claims(evidence: Evidence) -> list[str]:
    """Tracked state files whose kind no constant in the check claims."""
    claimed = (
        "local/evidence",
        "local/runs",
        "cycles/",
        "notes.json",
    )
    unclaimed = []
    base = evidence.project / ".factory"
    for path in sorted(base.rglob("*.json")):
        rel = path.relative_to(base).as_posix()
        if rel.startswith("local/jobs") or rel.startswith("local/hooks"):
            continue
        if not any(rel.startswith(prefix) for prefix in claimed):
            unclaimed.append(rel)
    return unclaimed[:5]


def _run_vsdd(project: Path, *args: str):
    from vsdd.cli import dispatch
    import io

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(project), *args],
        stdout=out, stderr=err, stdin_tty=True, environ={"HOME": str(project.parent)},
    )
    return code, out.getvalue(), err.getvalue()


def _tier_parts(tier: str) -> tuple[str, str]:
    if tier == "cheap" or tier == "sonnet:low":
        return "sonnet", "low"
    if tier == "roster":
        return "", ""
    if ":" in tier:
        model, effort = tier.split(":", 1)
        return model, effort
    return tier, "low"


def _workflow_file(evidence: Evidence) -> str:
    """The plugin file the run's workflow names: the ``workflow`` key of the
    run directory's ``run.json`` (C4), ``story`` when the key is absent or
    empty."""
    return str(_run_record(evidence.run_dir).get("workflow") or "story")


def evidence_tier_of(run_dir: Path) -> str:
    return str(_run_record(run_dir).get("tier", "cheap"))


def _tier_of_arg(run_dir: Path) -> str:
    return "cheap"


def _budget(probe: Probe, run_dir: Path) -> float:
    """The session's budget: what run.json stored (S6R-first-run-3, so a
    resume keeps the cap it started with), else the tier table's."""
    stored = _run_record(run_dir).get("budget_usd")
    if stored:
        return float(stored)
    tier = evidence_tier_of(run_dir)
    return float(probe.for_tier(probe.budget_usd, tier))


def _session_model(probe: Probe, tier: str) -> str:
    return "sonnet"


# --------------------------------------------------------------------------
# Public names of the driver's surface, each bound to the underscore function
# of the same name, signatures as at the base (RE 3.1: what e2e-smoke reads,
# held by sd::smoke_needs).


refused_step_calls = _refused_step_calls
is_survey_payload = _is_survey_payload
#: One reader of a run directory's ``run.json`` and of the project's event
#: log, for the probe's own kin -- legs and kills read these here, not each
#: in its own spelling (WR-e2e-story-21).
run_record = _run_record
event_lines = _event_lines
#: The session's command line and environment, shared with the background
#: and interactive sessions the origin probe starts (origin-proof, RP 3.2:
#: their line is this line, less the pairs only ``--print`` takes).
command = _command
environment = _environment
