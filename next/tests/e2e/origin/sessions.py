"""The three session kinds of the origin probe (plan origin-proof.md 3.2).

*Headless* sessions go through ``PB.run_attempt``, whose ``extra_argv``
carries ``--resume <sid>`` or F10's flag. *Background* and *interactive*
sessions take their line from ``PB.command`` less the pairs only
``--print`` takes (RP 5.2, fact 1), their environment from
``PB.environment`` alone -- the pair it returns is unpacked, the caller's
variables riding ``plan_env`` -- and each calls ``OD.before`` first and
appends an entry of ``run_attempt``'s keys and ``origin`` to ``run.json``,
with ``attempt-<n>/command.json``, so ``PB.collect`` reads it.
"""

from __future__ import annotations

import json
import os
import shlex
import shutil
import sys
import tempfile
import subprocess
import time
import uuid
from pathlib import Path

from .. import probe as pb

#: The prompt of a shipped leg: ``/vsdd-factory:spike <Q>``, Q a counting
#: question the sample answers (plan 3.3).
K = "/vsdd-factory:spike {question}"

#: A session is 2 dollars and 15 minutes; legs 4 and 5 take 0.5 and 5.
SESSION_BUDGET_USD = 2.0
SESSION_TIMEOUT_MINUTES = 15

#: The wait for a background session's ``done``, in minutes (3.2).
BACKGROUND_LIMIT_MINUTES = 15

#: The interactive session's screens (RP 2.7): a pane text and the keys
#: that answer it, and the ready text that hands over to the leg's lines.
TRUST_TEXT = "trust this folder"
TRUST_KEYS = "Down Enter"
SCREENS = ((TRUST_TEXT, TRUST_KEYS),)

#: The pane's ready text (RP 2.7). This constant is the one home of the
#: words: the scripted platform ``W`` reads the same string from
#: ``ORIGIN_READY_TEXT``, which every session's environment carries.
READY_TEXT = "? for shortcuts"

#: How long a pane may show neither a known screen nor the ready text
#: before the session is ended and the leg answers ``first_run_screen``
#: (RP 2.7). Injected as a default so tests can pass a fake clock.
SCREEN_LIMIT_SECONDS = 120.0

_INTERACTIVE_DROP = ("-p", "--output-format", "--max-budget-usd")

#: The interactive session's tmux socket is
#: ``<temp dir>/otm<8 random characters>/s`` -- 14 bytes more than the
#: temp root -- so a temp root whose socket path would pass the system's
#: bound leaves tmux answering "File name too long" and the session
#: unmeasured (ORCH-2296).


def _socket_path_bound() -> int:
    """The bytes a unix socket's path holds: the system's ``sun_path``
    less its end. Linux's ``sun_path`` is 108 bytes (measured on the
    worker: a socket binds at 107 bytes and is refused at 108); macOS's
    is 104 bytes by that system's own ``sys/un.h``, read from the
    definition and measured by nobody. The bound is read by the system
    the code runs on, at the call."""
    if sys.platform == "darwin":
        return 103
    return 107


def _socket_room(base: str) -> int:
    """The bytes the interactive session's tmux socket path would hold
    under the temp root ``base`` (``<base>/otm<8>/s``): the temp root as
    the file system encodes it, in bytes, plus the socket folder's own
    name and ``/s``."""
    return len(os.fsencode(base)) + len("/otm") + 8 + len("/s")


def _refuse_long_socket(probe) -> None:
    """The play is refused before it starts when the tmux socket's path
    would pass the system's bound: the sentence names the session it
    refuses (``origin-`` and the probe's name; where the probe bears
    none, the interactive session), the bound with the system's name
    and the temp root with its length in bytes, and no folder is made,
    no session started (ORCH-2296 -- a play under a long temp root
    failed twice with the multiplexer's answer dropped and no word of
    the bound)."""
    base = tempfile.gettempdir()
    room = _socket_room(base)
    bound = _socket_path_bound()
    if room > bound:
        name = str(getattr(probe, "name", "") or "")
        subject = f"origin-{name}" if name else "the interactive session"
        system = "macOS" if sys.platform == "darwin" else "Linux"
        raise SessionError(
            f"{subject} is refused: the tmux socket's path would hold "
            f"{room} bytes, past the {bound} bytes a unix socket's path "
            f"holds on {system}; the temp root {base} is "
            f"{len(os.fsencode(base))} bytes long")


class SessionError(RuntimeError):
    """A session that could not be started or waited for."""


def start_reference(plugin: Path, opts: dict) -> object:
    """The frozen reference of one session, taken before it starts."""
    from .. import origin_driver as od

    return od.before(plugin, opts.get("env") or os.environ)


def run_headless(probe: pb.Probe, run_dir: Path, options: dict | None = None,
                 extra_argv: list[str] | None = None) -> pb.Attempt:
    """A headless session through the driver's own ``run_attempt``."""
    opts = {**(options or {})}
    merged = {**pb.OPTIONS_DEFAULTS, **opts}
    if extra_argv:
        merged["extra_argv"] = tuple((*merged.get("extra_argv", ()), *extra_argv))
    return pb.run_attempt(probe, run_dir, merged)


def run_background(probe: pb.Probe, run_dir: Path, options: dict | None = None,
                   *, resume_sid: str = "", session_id: str = "",
                   done_limit_minutes: float = BACKGROUND_LIMIT_MINUTES) -> dict:
    """A background session: the driver's line less the ``--print`` pairs,
    ``--bg --resume <sid>`` and the prompt last, waited for by the
    session's own process at most 15 minutes, then ended
    (WR-origin-proof-2: no scripted world's marker is waited for)."""
    from .. import origin_driver as od

    opts = {**pb.OPTIONS_DEFAULTS, **(options or {})}
    run_dir = Path(run_dir)
    plugin = _plugin_copy(run_dir, opts)
    n = _next_n(run_dir)
    attempt_dir = run_dir / f"attempt-{n}"
    attempt_dir.mkdir(parents=True, exist_ok=True)
    started_wall = time.time()
    started_clock = time.monotonic()
    env, _removed = pb.environment(probe, run_dir=run_dir, plugin=plugin, n=n,
                                   attempt_dir=attempt_dir,
                                   home=_home_of(opts), opts=opts)
    reference = od.before(plugin, env)
    command = _dropped(pb.command(probe, run_dir=run_dir, plugin=plugin, n=n,
                                  attempt_dir=attempt_dir, opts=opts))
    command += ["--bg", "--resume", resume_sid, probe.prompt]
    _write_command(attempt_dir, command, run_dir)
    process = _spawn(command, run_dir, attempt_dir, env)
    (attempt_dir / "pid").write_text(str(process.pid), encoding="utf-8")
    limit = done_limit_minutes * 60.0
    while time.monotonic() - started_clock < limit:
        if process.poll() is not None:
            break
        time.sleep(1.0)
    killed = False
    if process.poll() is None:
        killed = _end_group(process, attempt_dir)
    try:
        process.wait(timeout=45)
    except subprocess.SubprocessError:
        killed = _end_group(process, attempt_dir) or killed
    entry = _entry(run_dir, attempt_dir, n, process, killed, reference,
                   probe.workflow or "", expects_run=bool(probe.workflow), opts=opts,
                   session_id=session_id, project=run_dir / "project", home=_home_of(opts),
                   started=(started_clock, started_wall))
    append_entry(run_dir, entry)
    return entry


def run_interactive(probe: pb.Probe, run_dir: Path, options: dict | None = None,
                    *, lines: list[dict] | None = None, session_id: str = "",
                    tmux: str = "tmux", line_minutes: float = 15.0) -> dict:
    """An interactive session in a ``tmux`` session of the leg's own name:
    the screens are answered by the rows of :data:`SCREENS`, the leg's lines
    are typed and each one's ``done`` awaited by the run record's status,
    then ``/exit`` and ``tmux kill-session``. The session's argv is the
    window's own command (``-f /dev/null``, ``-c <project>``), never a
    login shell: a caller's ``$SHELL`` and its start files never see the
    typed lines (WR-origin-proof-C1-1). The session's id is the uuid the
    command line carries (``--session-id``), and that is what the entry
    records."""
    _refuse_long_socket(probe)
    from .. import origin_driver as od

    opts = {**pb.OPTIONS_DEFAULTS, **(options or {})}
    run_dir = Path(run_dir)
    plugin = _plugin_copy(run_dir, opts)
    n = _next_n(run_dir)
    attempt_dir = run_dir / f"attempt-{n}"
    attempt_dir.mkdir(parents=True, exist_ok=True)
    session_name = f"origin-{probe.name}"
    started_wall = time.time()
    started_clock = time.monotonic()
    env, _removed = pb.environment(probe, run_dir=run_dir, plugin=plugin, n=n,
                                   attempt_dir=attempt_dir,
                                   home=_home_of(opts), opts=opts)
    reference = od.before(plugin, env)
    base = _dropped(pb.command(probe, run_dir=run_dir, plugin=plugin, n=n,
                               attempt_dir=attempt_dir, opts=opts))
    sid = str(uuid.uuid4())
    base += ["--session-id", sid]
    world = Path(env.get("ORIGIN_WORLD", run_dir / "world.json"))
    plan = json.loads(world.read_text(encoding="utf-8")) if world.is_file() else {}
    plan["interactive"] = True
    # The driver's own acts before a line (WR-origin-proof-7) are
    # callables of this process; the persisted plan carries the JSON of
    # the line only.
    plan["lines"] = [{key: value for key, value in line.items() if not callable(value)}
                     for line in (lines or [])]
    world.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    _write_command(attempt_dir, base, run_dir)
    pane_log = attempt_dir / "pane.txt"
    # tmux is given the session's own environment: the new session's
    # server inherits it, and each of the driver's variables rides -e.
    tmux_env = dict(env)
    # A tmux server of this attempt's own, on a short socket at the root
    # of the temporary tree (a unix socket is 108 characters at most, and
    # the attempt's own path is longer): no shared server's age or
    # environment touches the session, and the server is gone when the
    # session is. Its configuration is /dev/null: no start file of the
    # server's own stands between the driver and the session.
    sock_dir = Path(tempfile.mkdtemp(prefix="otm"))
    sock = str(sock_dir / "s")

    def tmux_client(*words: str, **kw):
        return subprocess.run([tmux, "-S", sock, *words],
                              capture_output=True, text=True, **kw)

    done = tmux_client("-f", "/dev/null", "new-session", "-d", "-s", session_name,
                       "-x", "200", "-y", "50", env=tmux_env)
    if done.returncode != 0:
        raise SessionError(f"tmux refused the session {session_name}: {done.stderr.strip()}")
    for key, value in env.items():
        # The session's own environment: the world child it runs sees the
        # driver's variables whatever server the session lands on.
        tmux_client("set-environment", "-t", session_name, "-k", key, value,
                    env=tmux_env)
    # The session's argv is the drive window's own command: tmux execs it
    # in the project, so no login shell starts and no shell's start files
    # read the typed lines (WR-origin-proof-C1-1).
    command_line = " ".join(shlex.quote(str(word)) for word in base)
    first_window = tmux_client("new-window", "-t", session_name, "-n", "drive",
                               "-c", str(run_dir / "project"), command_line,
                               env=tmux_env)
    if first_window.returncode != 0:
        raise SessionError(f"tmux refused the session's window: "
                           f"{first_window.stderr.strip()}")
    target = f"{session_name}:drive"
    home = _home_of(opts)
    project = run_dir / "project"
    try:
        client = _TmuxClient(tmux, sock)
        _answer_screens(client, target, pane_log=pane_log)
        from tests.e2e.probe import project_slug

        transcript = (Path(home) / "projects" / project_slug(run_dir / "project")
                      / f"{sid}.jsonl")
        for line in (lines or []):
            # The driver's own act before the line is typed (WR-origin-
            # proof-7, the reload fact): the plugin update is the driver's
            # edit, never a scripted world's act.
            before = line.get("before")
            if callable(before):
                before()
            # The line's baseline, taken BEFORE the line is typed
            # (WR-origin-proof-2): the count of the session's launch lines,
            # the count of the transcript's records, and the typing's own
            # wall time. A platform records the typed prompt at once, so
            # no check keys on the transcript's growth -- the growth may
            # be the prompt's own record, never the answer.
            baseline = _baseline(project, sid, transcript)
            subprocess.run([*client.prefix, "send-keys", "-t", target,
                            shlex.join([str(line.get("prompt", ""))]), "Enter"],
                           capture_output=True, text=True, env=tmux_env)
            check = _done_check(home, run_dir / "project", sid, line,
                                baseline=baseline)
            _await_done(client, target, line, pane_log, done_check=check,
                        minutes=line_minutes)
        subprocess.run([*client.prefix, "send-keys", "-t", target, "/exit", "Enter"],
                       capture_output=True, text=True, env=tmux_env)
    except SessionError:
        entry = _entry(run_dir, attempt_dir, n, None, True, reference,
                       probe.workflow or "", expects_run=bool(probe.workflow), opts=opts,
                       session_id=sid, project=run_dir / "project", home=home,
                       started=(started_clock, started_wall))
        append_entry(run_dir, entry)
        raise
    finally:
        tmux_client("kill-session", "-t", session_name, env=tmux_env)
        shutil.rmtree(sock_dir, ignore_errors=True)
    entry = _entry(run_dir, attempt_dir, n, None, False, reference,
                   probe.workflow or "", expects_run=bool(probe.workflow), opts=opts,
                   session_id=sid, project=run_dir / "project", home=home,
                   started=(started_clock, started_wall))
    append_entry(run_dir, entry)
    return entry


class _TmuxClient:
    """A tmux client bound to one server socket: the argv prefix every
    driver call shares."""

    def __init__(self, tmux: str, sock: str):
        self.tmux = tmux
        self.sock = sock

    @property
    def prefix(self) -> list[str]:
        return [self.tmux, "-S", self.sock]


def _answer_screens(tmux, session_name: str, *, pane_log: Path | None = None,
                    clock=time.monotonic, pause=time.sleep) -> None:
    """The rows of :data:`SCREENS`, then the ready text; after 120 seconds
    with neither, the session's last pane is saved and the leg is ``not
    measurable: first_run_screen`` -- failed, never passed (RP 2.7). The
    pane is saved here too, whatever the wait that gave up
    (WR-origin-proof-2)."""
    answered: set[int] = set()
    deadline = clock() + SCREEN_LIMIT_SECONDS
    while clock() < deadline:
        pane = _pane(tmux, session_name)
        for index, (text, keys) in enumerate(SCREENS):
            if index not in answered and text in pane:
                answered.add(index)
                subprocess.run([*tmux.prefix, "send-keys", "-t", session_name, *keys.split()],
                               capture_output=True, text=True)
                pause(0.5)
        if READY_TEXT in pane:
            return
        pause(1.0)
    if pane_log is not None:
        pane_log.write_text(_pane(tmux, session_name), encoding="utf-8")
    raise SessionError("not measurable: first_run_screen")


def _baseline(project: Path, sid: str, transcript: Path) -> dict:
    """One typed line's baseline, taken before the line is typed
    (WR-origin-proof-2): the launch lines the session's record holds, the
    records the transcript holds, and the wall time the typing happens
    at. The done check is judged against this, never against the
    transcript's growth: a platform records the typed prompt at once. An
    unreadable launch record ends the line here
    (widen-origin-proof-r2-C2-2): a count of 0 means the record holds no
    launch lines, never that the record is torn."""
    from vsdd.hooks.launches import LaunchesUnreadable

    try:
        launch_lines = _launch_lines_now(project, sid)
    except LaunchesUnreadable as exc:
        raise SessionError("not measurable: launch record") from exc
    return {"launches": len(launch_lines),
            "records": _count_records(transcript),
            "at": time.time()}


def _launch_lines_now(project: Path, sid: str) -> list:
    """The session's launch lines, through the product's own reader. Only
    the product's own unreadable record is answered by a caller beside
    this reader (widen-origin-proof-r2-C2-2): a product that fails to
    import is a loud failure, never silence."""
    if not sid:
        return []
    from vsdd.hooks import launches

    return launches.read(project, sid) or []


def _count_records(transcript: Path) -> int:
    """The records the session's transcript file holds, 0 without it."""
    try:
        return len(transcript.read_text(encoding="utf-8").splitlines())
    except OSError:
        return 0


def _line_run(line: dict) -> str:
    """The run the typed line's launch act opens, ``""`` when none."""
    for act in line.get("acts") or []:
        if "launch" in act:
            return str(act["launch"].get("run") or "")
    return ""


def _done_check(home: Path, project: Path, sid: str, line: dict,
                baseline: dict | None = None):
    """One typed line's done (WR-origin-proof-2), judged against the
    baseline taken before the line was typed:

    - a line whose acts launch a run is done when the session's launch
      record holds MORE lines than its baseline and the newest line's run
      record is closed, its mtime later than the typing -- a run record
      an earlier line closed is not this line's answer;
    - a line with no launch (``/reload-plugins``) is done when a record
      AFTER the typed line's own record stands: the typed line itself,
      which a platform records at once, never counts as its answer.

    The run is read from the product's launch record, never the world's
    acts; no marker of the world's is waited for."""
    if not sid:
        return None
    from tests.e2e.probe import project_slug

    folder = Path(home) / "projects" / project_slug(project) / sid
    prompt = str(line.get("prompt", ""))
    baseline = baseline or {"launches": 0, "records": 0, "at": 0.0}
    transcript = folder.parent / f"{sid}.jsonl"
    if _line_run(line):
        from vsdd.hooks.launches import LaunchesUnreadable

        def check() -> bool:
            try:
                lines = _launch_lines_now(project, sid)
            except LaunchesUnreadable:
                return False  # an unreadable record: not done this poll
            if len(lines) <= int(baseline.get("launches") or 0):
                return False
            run = _newest_run(lines)
            if not run:
                return False
            record = folder / "workflows" / f"{run}.json"
            try:
                data = json.loads(record.read_text(encoding="utf-8"))
                closed = isinstance(data, dict) and str(data.get("status", "")) in (
                    "completed", "done", "closed")
                written = record.stat().st_mtime > float(baseline.get("at") or 0.0)
            except (OSError, ValueError):
                return False
            return closed and written

        return check

    def check() -> bool:
        records = _transcript_records(transcript)
        typed_at = None
        for index in range(int(baseline.get("records") or 0), len(records)):
            if _first_text_holds(records[index], prompt):
                typed_at = index
                break
        if typed_at is None:
            return False
        # A record AFTER the typed line's own record: the prompt's own
        # record is never its answer.
        return len(records) - 1 > typed_at

    return check


def _transcript_records(transcript: Path) -> list:
    """The session transcript's parsed records, in order."""
    try:
        lines = transcript.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    records = []
    for one in lines:
        try:
            records.append(json.loads(one))
        except ValueError:
            continue
    return records


def _first_text_holds(record: dict, prompt: str) -> bool:
    """Whether the record's first content text holds the typed line."""
    if not prompt:
        return False
    content = (record.get("message") or {}).get("content")
    if not isinstance(content, list) or not content:
        return False
    first = content[0] if isinstance(content[0], dict) else {}
    return prompt in str(first.get("text") or "")


def _newest_run(lines: list) -> str:
    """The run of the newest launch line the list holds, ``""`` when none
    (WR-origin-proof-2). The list is the poll's ONE read of the product's
    record (widen-origin-proof-r3-C1-4): a second read beside it would
    count the reader's faults as 'no run' and wait out the limit with no
    word of why."""
    for one in reversed(lines):
        if one.get("run"):
            return str(one["run"])
    return ""


def _await_done(tmux, session_name: str, line: dict, pane_log: Path, *,
                done_check=None, minutes: float = 15.0,
                clock=time.monotonic, pause=time.sleep) -> None:
    """One typed line's ``done``, waited by the run record's status (or
    the transcript's answer, for a line with no launch) with the leg's
    own minutes as the bound (WR-origin-proof-2); never a marker of the
    world's. The bound without a done is a screen no row names: the pane
    is saved and the leg is not measurable."""
    deadline = clock() + max(minutes, SCREEN_LIMIT_SECONDS / 60.0) * 60.0
    while clock() < deadline:
        if done_check is not None and done_check():
            return
        pause(1.0)
    if pane_log is not None:
        pane_log.write_text(_pane(tmux, session_name), encoding="utf-8")
    raise SessionError("not measurable: first_run_screen")


def _pane(tmux, session_name: str, *, env=None) -> str:
    prefix = tmux.prefix if isinstance(tmux, _TmuxClient) else [tmux]
    done = subprocess.run([*prefix, "capture-pane", "-p", "-t", session_name],
                          capture_output=True, text=True, env=env)
    return done.stdout if done.returncode == 0 else ""


def _dropped(command: list[str]) -> list[str]:
    """The line less the ``-p``/``--output-format``/``--max-budget-usd``
    pairs, which only work with ``--print`` (RP 5.2, fact 1)."""
    dropped: list[str] = []
    index = 0
    while index < len(command):
        word = str(command[index])
        if word in _INTERACTIVE_DROP and index + 1 < len(command):
            index += 2
            continue
        dropped.append(word)
        index += 1
    return dropped


def _spawn(command: list[str], run_dir: Path, attempt_dir: Path, env: dict):
    """One session process, its own group, the environment PB built."""
    return subprocess.Popen(
        command, cwd=str(run_dir / "project"), env=env,
        stdout=open(attempt_dir / "stdout.txt", "w", encoding="utf-8"),
        stderr=open(attempt_dir / "stderr.txt", "w", encoding="utf-8"),
        stdin=subprocess.DEVNULL, start_new_session=True)


def _entry(run_dir: Path, attempt_dir: Path, n: int, process, killed: bool,
           reference, workflow: str, *, expects_run: bool, opts: dict,
           session_id: str, project: Path, home: Path,
           started: tuple[float, float] | None = None) -> dict:
    """One entry of ``run_attempt``'s keys, the verdict beside it. The
    session's seconds stand on both clocks (ORCH-171): the driver's ``s``
    and the wall's. The session's id is the executed one -- the
    ``--session-id`` or ``--resume`` the command carried -- and the records
    are read from the folder that id names."""
    session_id = session_id or _session_id(attempt_dir)
    records = _records(attempt_dir, home, project, session_id)
    verdict = od_after(reference, records, killed=killed, expects_run=expects_run)
    waited, waited_wall = (0.0, 0.0)
    if started is not None:
        waited = time.monotonic() - started[0]
        waited_wall = time.time() - started[1]
    return {
        "n": n,
        "session_id": session_id,
        "exit_code": process.returncode if process is not None else None,
        "killed": killed,
        "kill": "",
        "seconds": round(waited, 3),
        "wall_seconds": round(waited_wall, 3),
        "cost_usd": float(opts.get("cost_usd") or 0.0),
        "agent_starts": [],
        "timed_out": False,
        "watch_error": "",
        "origin": verdict,
    }


def od_after(reference, records, *, killed: bool, expects_run: bool) -> dict:
    """The verdict of one session, judged here as ``run_attempt`` judges
    its own (the same module, the same function)."""
    from .. import origin_driver as od

    return od.after(reference, records, killed=killed, expects_run=expects_run)


def append_entry(run_dir: Path, entry: dict) -> None:
    """One entry appended to ``run.json`` under a temporary name and a
    rename (plan 5.2)."""
    record = pb.run_record(run_dir)
    record.setdefault("attempts", []).append(entry)
    record["cost_usd"] = round(sum(float(a.get("cost_usd") or 0) for a in record["attempts"]), 4)
    pb._atomic_write_json(Path(run_dir) / "run.json", record)


def _write_command(attempt_dir: Path, command: list[str], run_dir: Path) -> None:
    pb._atomic_write_json(attempt_dir / "command.json", {
        "argv": command,
        "cwd": str(run_dir / "project"),
    })


def _records(attempt_dir: Path, home: Path, project: Path, session_id: str) -> list[dict]:
    """The run records of the session folder, copied under the attempt's
    ``platform/`` as the driver's own collection copies them: a truncated
    or unparsable one is kept readable rather than raised over. The folder
    is found by the platform's own slug rule (``PB.project_slug``), so a
    project path with unusual characters reads the same folder the
    platform wrote."""
    from tests.e2e.probe import project_slug

    folder = home / "projects" / project_slug(project) / session_id
    platform = attempt_dir / "platform"
    if folder.is_dir() and not platform.is_dir():
        shutil.copytree(folder, platform, symlinks=False)
    records = []
    for path in sorted((platform / "workflows").glob("wf_*.json")):
        if not path.is_file():
            continue
        try:
            records.append(json.loads(path.read_text(encoding="utf-8")))
        except json.JSONDecodeError:
            records.append({"record": str(path), "error": "unparsable"})
    return records


def _session_id(attempt_dir: Path) -> str:
    raw = (attempt_dir / "stdout.txt")
    if raw.is_file():
        try:
            data = json.loads(raw.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("session_id"):
                return str(data["session_id"])
        except ValueError:
            pass
    return ""


def _end_group(process, attempt_dir: Path) -> bool:
    """End the session's group, by the proof of 5.3: the pid's command line
    must hold this run's plugin directory. Without the proof nothing is
    signalled and the item fails (``rn::kill_proof``)."""
    import signal

    plugin = Path(attempt_dir).parent / "plugin"
    try:
        # -ww: ps's unlimited width (procps: twice for unlimited; macOS ps:
        # "specified more than once, as many columns as necessary"), so a
        # COLUMNS in the inherited environment (GNU readline's, among
        # others) cannot cut the line before this run's plugin path.
        line = subprocess.run(["ps", "-ww", "-o", "command=", "-p", str(process.pid)],
                              capture_output=True, text=True).stdout or ""
    except OSError:
        line = ""
    if "--plugin-dir" not in line or str(plugin) not in line:
        return False
    try:
        os.killpg(os.getpgid(process.pid), signal.SIGTERM)
    except (OSError, ProcessLookupError):
        return False
    return True


def _plugin_copy(run_dir: Path, opts: dict) -> Path:
    """The plugin copy the session runs (the driver's own copying)."""
    from ..probe import _plugin_copy as copy_of

    return copy_of(run_dir, opts)


def _home_of(opts: dict) -> Path:
    return Path(opts.get("claude_home") or pb._home_of_environ())


def _next_n(run_dir: Path) -> int:
    return pb._next_attempt(run_dir)


def seed_run_record(run_dir: Path, version: str, tier: str = "cheap") -> None:
    """Before the first session of a run directory, ``run.json`` is written
    as ``PB.run_record`` with ``claude_version`` set, atomically; the
    driver reads the file and keeps the key (RP 2.1)."""
    run_dir = Path(run_dir)
    record = pb.run_record(run_dir)
    record["tier"] = tier
    record.setdefault("claude_version", "")
    record["claude_version"] = version
    record.setdefault("attempts", [])
    record.setdefault("cost_usd", 0.0)
    record.setdefault("warnings", [])
    pb._atomic_write_json(run_dir / "run.json", record)
