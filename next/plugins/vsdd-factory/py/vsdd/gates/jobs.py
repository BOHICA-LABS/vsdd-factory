"""Detached, re-attaching jobs and the product environment (package G1).

Every long command runs its whole body in a detached worker process and the
command itself re-attaches: the first call starts the job, every call waits for
it and returns either the result or ``{"ok": true, "state": "pending",
"retry": <the same command>}`` (topics/long-commands.md). There is no job id
to carry: the key is the hash of the command, its subject and the commit.

The store is ``<root>/.factory/local/jobs/``. Per key: ``<key>.json`` (the
record, at most 4,000 bytes, written atomically), ``<key>.log``,
``<key>.result.json`` (jobs only; a result is its own file because a gate
result can exceed the record cap) and ``<key>.lock``. Two further per-key
locks hang beside the record: ``<key>.cmd.lock`` is held by the worker and
inherited by its command; ``attach`` unlinks it before each new attempt, so a
descendant that escaped an earlier command holds only an unlinked inode, and
a kill on a recorded ``command_pgid`` waits for the group leader's ``ps``
start time to match the record's ``command_started``; ``<key>.settle.lock``
is held by an ``env start`` call and is never passed to the product, which
separates a live start call from a stale ``starting`` record. ``slots/<n>.lock`` are
the semaphore of ``limits.parallel_gates``; ``ports.lock`` serialises port
choice for products.

Liveness is a file lock (D3): the starter takes ``flock`` on ``<key>.lock``
and hands the descriptor to the worker (or product). "Alive" means the lock
cannot be taken; no process-id reuse, no heartbeat; a kill or a reboot frees
it. ``pass_fds`` makes the descriptor inheritable in the worker against PEP
446's default, so the worker marks it non-inheritable again at startup; child
commands run with ``close_fds``, so a leftover child never makes a dead job
look alive.

This module imports the standard library, ``vsdd.config``, ``vsdd.project``
and ``vsdd.events`` only, so state or hook code may import it with no cycle.
"""

from __future__ import annotations

import calendar
import fcntl
import hashlib
import importlib
import json
import os
import re
import selectors
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import traceback
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from stat import S_ISREG

from ..config import Config, ConfigError
from ..config import load as _load_config
from ..doctor.proc import group_has_live_member, proc_state
from ..events import EventError, EventLog, TERMINAL_SESSION, events_dir_for
from ..project import FACTORY_DIR

__all__ = [
    "ALARM_MARGIN",
    "DEFAULT_WAIT",
    "LOG_CAP",
    "MAX_WAIT",
    "POLL",
    "RECORD_CAP",
    "RETAIN_DAYS",
    "CommandResult",
    "JobContext",
    "JobSpec",
    "JobTimeout",
    "Outcome",
    "RECORD_HEADROOM",
    "attach",
    "clamp_wait",
    "command_env",
    "cut_log",
    "job_key",
    "list_jobs",
    "prune",
    "product_ports",
    "root_of",
    "run_shell",
    "run_sleep",
    "stop_products",
    "store_of",
    "take_lock",
    "worker_main",
]

#: A call waits 100 seconds by default: inside the Bash tool's two-minute floor.
DEFAULT_WAIT = 100
#: One call never waits longer than this. D10 capped it at 240 until a
#: ten-minute foreground call was proven, which the platform's round-4 probe
#: Q7 then ran (a 590 s foreground call with an explicit timeout of 600000 ms
#: to its end inside a step, 2026-11-24; rewrite/spike/probes-round-4/CHECK.md).
MAX_WAIT = 540
#: Seconds between attaches' polls of the record and the lock.
POLL = 0.2
#: The record's byte cap.
RECORD_CAP = 4000
#: Headroom demanded at admission over the cap: a queued record's later writes
#: (state, started, finished, pid, command_pgid) grow by tens of bytes, so a
#: record admitted within this margin of the cap stays writable to the end
#: (S3R-jobs-C1-3). The worker's over-cap fallback is the second belt.
RECORD_HEADROOM = 128
#: Finished, lock-free keys younger than this are kept.
RETAIN_DAYS = 7
#: The byte cap of one job log (D5): what a log keeps, from a line start,
#: under a line naming the bytes dropped. The cap bounds what is kept, not
#: how fast a process writes.
LOG_CAP = 256 * 1024
#: The passes one cut carries an appending writer's additions down behind
#: the kept bytes (ORCH-821): a writer that never pauses must not hold the
#: job's poll loop and its time limit.
CARRY_PASSES = 64
#: Seconds past the run-time limit at which the worker's alarm backstop fires
#: (D9): the belt behind ``ctx.run``'s own deadline.
ALARM_MARGIN = 30

#: Seconds after the KILL of a product's group within which ``stop_products``
#: keeps polling for the lock to come free (WR-observe-F2-2): a group still
#: tearing down is not a product that escaped, and a stop that reported
#: nothing leaves its record for the next stop to delete unreported.
AFTER_KILL_WAIT = 2.0

#: How many immediate retries of a stale-inode ``take_lock`` answer a caller
#: gets whatever ``wait`` is (3.2): each retry is two stat calls wide, so the
#: bound is never a wait in practice, only a stop against pathologic churn.
INODE_SPINS = 50

_WORK_RE = re.compile(r"^vsdd(\.[a-z_][a-z0-9_]*)+:[a-z_][a-z0-9_]*$")
_KEY_RE = re.compile(r"[0-9a-f]{16}")

#: Tool variables a configured command must not inherit (D12).
_SCRUBBED_VARS = (
    "PYTHONSAFEPATH",
    "PYTHONUTF8",
    "PYTHONPYCACHEPREFIX",
    "UV_RUN_RECURSION_DEPTH",
)


class JobTimeout(Exception):
    """A job's command ran past the remaining run-time limit."""


# ---------------------------------------------------------------------------
# Arguments shared by every function: a Project, any object with ``.root``,
# a str or a Path.


def root_of(root: object) -> Path:
    """The project root of a ``Project``, an object with ``.root``, a str or a Path."""
    if isinstance(root, (str, os.PathLike)):
        return Path(root)
    inner = getattr(root, "root", None)
    if isinstance(inner, (str, os.PathLike)):
        return Path(inner)
    return Path(root)


def store_of(root: object) -> Path:
    """The job store under a project root (a ``Project``, ``.root``, str or Path)."""
    return root_of(root) / FACTORY_DIR / "local" / "jobs"


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _load_config_or_none(root: Path) -> Config | None:
    try:
        return _load_config(root / FACTORY_DIR / "factory.toml")
    except (OSError, ConfigError, ValueError):
        return None


def _new_nonce() -> str:
    return os.urandom(8).hex()


def _atomic_write(path: Path, data: bytes) -> None:
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _write_record(store: Path, key: str, record: dict) -> None:
    data = json.dumps(record, ensure_ascii=False, sort_keys=True).encode("utf-8")
    if len(data) > RECORD_CAP:
        # Shed the bulky optional fields (the args live in the payload and the
        # log) before refusing; the cap binds products as well as jobs.
        trimmed = dict(record)
        for optional in ("args", "error_shape"):
            trimmed.pop(optional, None)
            data = json.dumps(trimmed, ensure_ascii=False, sort_keys=True).encode("utf-8")
            if len(data) <= RECORD_CAP:
                break
        if len(data) > RECORD_CAP:
            raise ValueError(f"the record for {key} is {len(data)} bytes, over the {RECORD_CAP}-byte cap")
    _atomic_write(store / f"{key}.json", data)


def _write_result(store: Path, key: str, result: dict) -> None:
    data = json.dumps(result, ensure_ascii=False, sort_keys=True).encode("utf-8")
    _atomic_write(store / f"{key}.result.json", data)


def _minimal_record(record: dict, state: str) -> dict:
    """The last-resort record for a write that busts the cap (S3R-jobs-C1-3).

    Carries only what serving and liveness read: a record near the cap must
    cost the job its result, not the worker's life. Small enough to fit under
    any cap this module sets.
    """
    return {
        "v": 1,
        "key": record.get("key"),
        "kind": record.get("kind"),
        "state": state,
        "nonce": record.get("nonce"),
        "collected": bool(record.get("collected")),
        "starts": record.get("starts", 1),
    }


def _truncate(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb"):
        pass


def _append_line(path: Path, line: str) -> None:
    with open(path, "ab") as handle:
        handle.write((line.rstrip("\n") + "\n").encode("utf-8"))


def cut_log(path: Path, *, cap: int = LOG_CAP, over: int | None = None) -> int:
    """Cut the log at ``path`` in place to its last ``cap`` bytes (D5).

    When the file is larger than ``over`` (default ``cap``), the last ``cap``
    bytes are kept, less a partial first line, written in place under the line
    ``# log cut: <n> bytes dropped``; the bytes dropped are returned, else 0.
    The count carries the previous cut's line forward, so a twice-cut log's
    header names the sum (WR-jobs-rest-9). Only the tail is read: the size
    comes from a stat, and bytes appended while the tail was being read are
    copied back behind the payload. What an ``O_APPEND`` writer adds while
    the payload itself is written is carried down behind the kept bytes,
    pass after pass, until a read finds nothing more (``CARRY_PASSES`` at
    most); only what it adds between the cut's last read and its truncate
    can still be lost - nothing decides from a log (WR-jobs-rest-9). A next
    line the writer adds after the cut lands after it (the append writes at
    the new end). Never raises: a log that is absent, a directory,
    unreadable or unwritable is left as it is.
    In a log a few bytes over its cap, cut with no ``over`` (the header is
    longer than the bytes dropped), the early return keeps no carry: a line
    an appending writer adds between the late read and the payload write may
    be torn there, its first bytes overwritten by the payload's end, and a
    line no longer than those bytes (26 at most) is overwritten whole.
    """
    try:
        with open(path, "r+b") as handle:
            handle.seek(0, os.SEEK_END)
            size = handle.tell()
            if over is None:
                over = cap
            if size <= over:
                return 0
            # The previous cut's count, when the file begins with its line:
            # the new header carries it forward, so the sum is not lost.
            carried = 0
            handle.seek(0)
            head = handle.read(len(b"# log cut: ") + 64)
            if head.startswith(b"# log cut: ") and b"\n" in head:
                line = head[: head.find(b"\n")]
                try:
                    carried = int(line[len(b"# log cut: ") : -len(b" bytes dropped")])
                except ValueError:
                    carried = 0
            window_at = max(size - cap, 0)
            prefix = b""
            tail = b""
            if window_at > 0:
                handle.seek(window_at - 1)
                prefix = handle.read(1)
                tail = handle.read()
            else:
                handle.seek(0)
                tail = handle.read()
            # Less a partial first line: when the window begins mid-line, drop
            # through its newline, so only whole lines are kept. No newline in
            # the window - nothing there is a whole line - keeps it as it is.
            if window_at > 0 and prefix != b"\n":
                newline = tail.find(b"\n")
                if newline != -1:
                    tail = tail[newline + 1 :]
            # The previous header, when the kept tail still holds it, folds
            # into the new one instead of nesting two headers.
            if window_at == 0 and tail.startswith(b"# log cut: ") and b"\n" in tail:
                tail = tail.partition(b"\n")[2]
            # The count is read off the tail read and not off the stat: bytes
            # an appending writer adds between the seek to the end and this
            # read sit behind the end the read met and are kept, not dropped
            # -- counted from `size` the header comes up short, negative when
            # the writer's bytes outnumber the dropped ones, and the early
            # return's corner overruns its 26 bytes
            # (co-final-product-95-C1-1).
            dropped = carried + (handle.tell() - len(tail))
            payload = b"# log cut: %d bytes dropped\n" % dropped + tail
            # Bytes appended while we read sit behind the end the tail read
            # stopped at; they are copied back before the truncate, not lost.
            seen = handle.tell()
            handle.seek(seen)
            late = handle.read()
            seen += len(late)
            handle.seek(0)
            handle.write(payload + late)
            kept = len(payload) + len(late)
            if kept > seen:
                # A file a few bytes over its cap: the header made the
                # payload longer than what was read, the file is `kept`
                # bytes long now, and what an appending writer adds lands
                # behind it by itself.
                return dropped
            # What an appending writer added while the payload was written
            # lies behind `seen`: it is carried down behind the kept bytes,
            # pass after pass, until a read finds nothing more. The bound
            # of passes is a ruling: the cut runs inside JobContext.run's
            # poll loop, which also keeps the command's time limit, so a
            # writer that never pauses must not hold it.
            for _ in range(CARRY_PASSES):
                handle.seek(seen)
                more = handle.read()
                if not more:
                    break
                handle.seek(kept)
                handle.write(more)
                kept += len(more)
                seen += len(more)
            handle.truncate(kept)
            return dropped
    except OSError:
        return 0


def take_lock(path: Path, *, wait: float = 0.0) -> int | None:
    """Take an exclusive, non-blocking ``flock`` on ``path`` (D1); the descriptor.

    The lock is the path's inode: the descriptor is returned only while its
    ``(st_dev, st_ino)`` is the path's now, so a file the store re-created
    under us is closed and tried again at once - immediately, a bounded
    number of times, whatever ``wait`` is (3.2). A held lock is retried every
    0.05 s until ``wait`` has passed; ``None`` means the lock was not had and
    the caller owns no descriptor. An ``OSError`` of ``os.open`` - an
    unwritable store among them - raises, as 3.1 promises of ``start``.
    """
    deadline = time.monotonic() + max(wait, 0.0)
    spins = 0
    while True:
        fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o644)
        locked = _acquire(fd)
        if locked:
            try:
                mine = os.fstat(fd)
                target = os.stat(path)
                same = (mine.st_dev, mine.st_ino) == (target.st_dev, target.st_ino)
            except OSError:
                same = False
            if same:
                return fd
        else:
            os.close(fd)
            if time.monotonic() >= deadline:
                return None
            time.sleep(0.05)
            continue
        # Locked, but on an inode the path no longer names: try again at once.
        os.close(fd)
        spins += 1
        if spins >= INODE_SPINS:
            return None


def _acquire(fd: int) -> bool:
    """Take an exclusive, non-blocking ``flock`` on an open descriptor."""
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False


def _lock_held(path: Path) -> bool:
    """True when another process holds the lock file (or holds one we cannot test)."""
    try:
        fd = os.open(path, os.O_RDWR)
    except FileNotFoundError:
        return False
    except OSError:
        return True
    try:
        if _acquire(fd):
            fcntl.flock(fd, fcntl.LOCK_UN)
            return False
        return True
    finally:
        os.close(fd)


def _pid_alive(pid: object) -> bool:
    """True when a process id names a process that can still be signalled.

    A number that belongs to nobody is gone; an answer that leaves the
    question open (a process we may not signal) is alive, because the caller
    acts on the safer assumption. A zombie answers the signal-zero probe
    like a live process, so where /proc tells the state the zombie is
    declined (ORCH-214): in a container whose PID 1 reaps nothing an ended
    orphan stays a zombie, and a job read from one would never end.
    """
    if not isinstance(pid, int) or pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:
        return True
    return proc_state(pid) != "Z"


def _group_alive(pid: object) -> bool:
    """True when a process id names a process group that still has a member.

    A product's recorded pid is only its group leader: the leader forks the
    product's real work, every member inherits the product lock, and
    ``stop_products`` signals the whole group with ``killpg``. So a product
    lives exactly as long as its group answers a signal-zero probe
    (S3R-jobs-fix-3-C2-1): the group is gone when ``killpg`` says
    ``ProcessLookupError``; an answer that leaves the question open (a member
    we may not signal) is alive, as ``_pid_alive`` judges it. A zombie
    answers the probe too, so the group is live when one member is anything
    but a zombie (ORCH-214); without /proc (macOS) the probe's answer stands.
    """
    if not isinstance(pid, int) or pid <= 0:
        return False
    try:
        os.killpg(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:
        return True
    return group_has_live_member(pid)


def _may_signal(pid: object) -> bool:
    """True when a recorded process or group id may be signalled (ORCH-1138).

    One rule with one home, asked by every ``killpg`` and ``kill`` of this
    module that delivers a signal to an id taken from a record, and by the
    export engine's ``stop_group``. The signal-zero probes ``_pid_alive``
    and ``_group_alive`` do not ask it - signal 0 delivers nothing, so a
    probe is not a delivery, and
    ``test_co_late_tools_plugin.py::test_a_zombie_is_not_a_live_process_or_group``
    holds that they read the caller's own pid and group as alive - they keep
    their own judgement of a recorded id. The rule itself: a recorded id
    names a product only where it is an integer
    (never a bool: ``isinstance(True, int)`` holds, and a record that holds
    ``true`` would be signalled as group 1), greater than 1, and is neither
    the caller's own process group nor the caller's own process. On Linux
    ``os.killpg(1, sig)`` is ``kill(-1, sig)``: a signal to every process the
    person owns; ``killpg(0, sig)`` signals the caller's own group. Anything
    else - 1, 0, a negative number, a str, a float, None, the caller's own
    group, the caller itself - is a record that names no product: nothing is
    signalled.
    """
    if isinstance(pid, bool) or not isinstance(pid, int):
        return False
    if pid <= 1 or pid == os.getpgrp() or pid == os.getpid():
        return False
    return True


#: Where the process table lives. Absent on macOS, where the start mark is
#: read from the process table instead (``_ps_start``).
_PROC_ROOT = Path("/proc")
#: The process table's start line, the mark's macOS source: the same read
#: ``_leader_begun_near`` makes of it already.
_PS_BIN = "/bin/ps"
_PS_TIMEOUT = 5.0
#: The base system's own tool that tells who holds a file open, named by its
#: absolute path: clause (b)'s second source, asked only where ``/proc``
#: itself does not exist (macOS) and never on a system with ``/proc``
#: (ORCH-1401).
_LSOF_BIN = "/usr/sbin/lsof"
#: The tool's two bounds (ORCH-1401): its standard output is read within
#: 5 seconds and no further than 1 MiB. Past either bound, or where the tool
#: is absent, fails or prints a line the reader does not know, clause (b)
#: admits nothing.
_LSOF_TIMEOUT = 5.0
_LSOF_MAX_BYTES = 1_048_576
#: The longest run of digits a ``p`` or ``g`` line of the tool's answer may
#: carry and still be a known line (ORCH-1560): a pid or a group id fits in
#: ten, so the interpreter's limit on an integer's text (4,300 digits) is
#: never met. The round file's ``long-p`` and ``long-g`` shapes hold a line
#: past the cap refused on either letter, and its ``eleven-digits`` shape
#: holds the cap itself at ten
#: (tests/unit/test_co_final_product_229_round.py).
_LSOF_ID_DIGITS = 10


def _known_id(digits: str) -> bool:
    """One to ten ASCII digits: the body of a ``p`` or ``g`` line the reader
    of the tool's answer knows (ORCH-1560). Anything else - letters, an
    empty rest, a longer run of digits - is no known line."""
    return digits.isdigit() and len(digits) <= _LSOF_ID_DIGITS


def _ps_start(pid: int) -> int | None:
    """The start mark of a live process from the process table, epoch seconds.

    The mark's source where ``/proc`` itself does not exist (macOS): the
    ``/bin/ps -o lstart=`` line under ``LC_ALL=C``, taken as local time and
    returned as integer epoch seconds - the very source the record's mark
    was written from on such a system, so one system writes and compares
    with one source (ORCH-1310). ``None`` where the process is gone or the
    table does not tell.
    """
    try:
        run = subprocess.run(
            [_PS_BIN, "-o", "lstart=", "-p", str(pid)],
            capture_output=True,
            text=True,
            timeout=_PS_TIMEOUT,
            env={**os.environ, "LC_ALL": "C"},
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    text = (run.stdout or "").strip()
    if not text:
        return None
    try:
        return int(time.mktime(time.strptime(text, "%a %b %d %H:%M:%S %Y")))
    except ValueError:
        return None


def _leader_start_now(pid: int) -> int | None:
    """The start mark of a live process, as the system gives it (ORCH-1310).

    Linux reads ``/proc/<pid>/stat`` field 22: clock ticks after the boot,
    fixed when the process was born and never rewritten while it lives -
    steady across a leader that daemonizes, and exact where the ``ps``/
    wall-clock pair of ``_leader_begun_near`` holds a five-second window.
    Where ``/proc`` itself does not exist (macOS; not where only the pid is
    gone), the process table answers through ``_ps_start``, epoch seconds -
    the source the record's mark was written from there. ``None`` where the
    system does not tell: no process with the id, or the table silent, in
    which case clause (a) of ``_products_group`` admits nothing.
    """
    try:
        stat = _PROC_ROOT.joinpath(str(pid), "stat").read_text(
            encoding="utf-8", errors="replace"
        )
    except OSError:
        if not _PROC_ROOT.is_dir():
            return _ps_start(pid)  # no /proc at all: the process table answers
        return None
    after = stat.rpartition(")")[2].split()
    if len(after) < 20:
        return None
    try:
        return int(after[19])
    except ValueError:
        return None


def _members_holding(pgid: int, lock_path: Path) -> bool:
    """True when a living member of the recorded group holds the lock open.

    The group's members are read from ``/proc/<pid>/stat`` field 5 and each
    member's open descriptors from ``/proc/<pid>/fd``, matched against the
    lock file by device and inode - the steady read for a lock taken on an
    inherited descriptor, which ``/proc/locks`` credits only to the process
    that made the ``flock`` call (measured 2026-12-07: a child holding its
    parent's lock descriptor shows in the child's ``fd`` list while
    ``/proc/locks`` names the parent alone). Where ``/proc`` itself does not
    exist (macOS) the read is told by the system's own ``lsof`` instead
    (``_lsof_tells_the_group``, ORCH-1401). False where the system does not
    tell - the lock gone, a member unreadable, the tool silent - so clause
    (b) of ``_products_group`` admits nothing there.
    """
    try:
        found = os.stat(lock_path)
    except OSError:
        return False
    if not _PROC_ROOT.is_dir():
        # No /proc at all (macOS): clause (b) is told by the system's own
        # lsof, and only for a regular file - the tool is asked for a path,
        # never a pattern (ORCH-1401).
        if not S_ISREG(found.st_mode):
            return False
        return _lsof_tells_the_group(pgid, lock_path)
    wanted = (found.st_dev, found.st_ino)
    try:
        names = os.listdir(_PROC_ROOT)
    except OSError:
        return False
    for name in names:
        if not name.isdigit():
            continue
        try:
            after = (
                Path(f"/proc/{name}/stat").read_text(encoding="utf-8", errors="replace")
                .rpartition(")")[2]
                .split()
            )
            if len(after) < 3 or int(after[2]) != pgid:
                continue
        except (OSError, ValueError):
            continue
        descriptors = Path(f"/proc/{name}/fd")
        try:
            entries = os.listdir(descriptors)
        except OSError:
            continue
        for entry in entries:
            try:
                open_stat = os.stat(descriptors / entry)
            except OSError:
                continue
            if (open_stat.st_dev, open_stat.st_ino) == wanted:
                return True
    return False


def _lsof_holders(lock_path: Path) -> dict[int, int] | None:
    """The lock file's holders as the system's own ``lsof`` tells them.

    Started with no shell, by its absolute path, under ``LC_ALL=C``, with the
    lock's path as the ONE argument behind ``--`` (never a pattern) and
    ``-f`` before it, so the name is taken as a simple file; the machine
    form ``-F pgf`` asks the file descriptor field as well, which the
    ``lsof`` macOS ships (4.91) always prints, so that asking it makes old
    and new revisions answer alike: one ``p<pid>`` line per holder, the
    holder's ``g<pgid>`` line under it, then one ``f<fd>`` line per open
    descriptor of that holder, whose value the reader does not read.
    Read through a bounded reader: at most ``_LSOF_MAX_BYTES`` bytes of
    standard output within ``_LSOF_TIMEOUT`` seconds - each chunk taken
    with ``read1``, so the seconds bound is checked between chunks and a
    tool that says part of its answer and then holds its peace is still
    refused at the bound - standard output alone. The wait for the tool's
    end is bounded by the same deadline: a tool that says its answer, ends
    its output and outlives the bound is refused with the rest (the round
    file's ``closes`` shape). The answer is parted at the line feed alone -
    a carriage return or a form feed stands inside the line it separates
    (``form-feeds``, ``carriage-returns``) - and a ``p`` or ``g`` line is
    known only as one to ten ASCII digits (``long-p``, ``eleven-digits-g``;
    ORCH-1560).
    ``None`` wherever the answer is not exactly that - the tool absent,
    failed (a non-zero status), timed out, past the byte bound, or a line
    the reader does not know (an ``f`` line with no holder above it, and an
    ``f`` line that carries a control character, ``f-carriage-return`` among
    the shapes, among them) - and clause (b) then admits nothing
    (ORCH-1401; ORCH-2080).
    """
    try:
        proc = subprocess.Popen(
            [_LSOF_BIN, "-F", "pgf", "-f", "--", str(lock_path)],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env={**os.environ, "LC_ALL": "C"},
        )
    except OSError:
        return None
    out = bytearray()
    with proc:
        try:
            watcher = selectors.DefaultSelector()
            watcher.register(proc.stdout, selectors.EVENT_READ)
        except OSError:
            return None
        try:
            end = time.monotonic() + _LSOF_TIMEOUT
            while True:
                left = end - time.monotonic()
                if left <= 0:
                    proc.kill()  # past the seconds bound: not a known answer
                    return None
                if not watcher.select(left):
                    proc.kill()
                    return None
                chunk = proc.stdout.read1(4096)
                if not chunk:
                    break
                out.extend(chunk)
                if len(out) > _LSOF_MAX_BYTES:
                    proc.kill()  # past the bytes bound: not a known answer
                    return None
            try:
                if proc.wait(timeout=max(end - time.monotonic(), 0)) != 0:
                    return None
            except subprocess.TimeoutExpired:
                proc.kill()  # the tool outlived its seconds bound: no answer
                return None
        finally:
            watcher.close()
    holders: dict[int, int] = {}
    current: int | None = None
    text = bytes(out).decode("ascii", errors="replace")
    if text.endswith("\n"):
        text = text[:-1]  # the tool's last line ends with the line feed it owes
    for line in text.split("\n"):
        if line.startswith("p") and _known_id(line[1:]):
            current = int(line[1:])
        elif line.startswith("g") and _known_id(line[1:]) and current is not None:
            holders[current] = int(line[1:])
        elif line.startswith("f") and current is not None and line.isprintable():
            pass  # one open descriptor of the holder above; its value unread
        else:
            return None  # a line the reader does not know
    return holders


def _lsof_tells_the_group(pgid: int, lock_path: Path) -> bool:
    """Clause (b)'s second source where ``/proc`` itself does not exist.

    The lock file's holders are asked of the system's own ``lsof``
    (``_lsof_holders``): the recorded group is held to be the product's
    where one holder's process group is the recorded id and that holder
    still lives, asked of the process table as clause (a) asks. Wherever the
    tool does not answer, nothing is admitted (ORCH-1401). Never started on
    a system with ``/proc``.
    """
    holders = _lsof_holders(lock_path)
    if not holders:
        return False  # absent, failed, timed out or unclear: nothing admitted
    for holder, group in holders.items():
        if group == pgid and _leader_start_now(holder) is not None:
            return True
    return False


def _products_group(pid: object, born: object, lock_path: Path) -> bool:
    """True when a recorded group id is held to be the product's (ORCH-1310).

    One rule with one home, beside ORCH-1138's ``_may_signal``, asked by
    every signal this module delivers to an id read from a record:
    ``stop_products`` with ``_terminate`` (which asks again between its TERM
    and its KILL) and the worker-gone branch's stop of a recorded orphan in
    ``attach``; the start loop's answer asks it only to speak, never to
    signal. Held to be the product's where (a) a process with the recorded
    id lives and its start mark, as the system gives it, equals the mark the
    record holds - written at the product's start - or where (b) no process
    with the recorded id lives and a living member of the recorded group
    holds the product's lock file open, where the system tells it. A record
    without a mark is admitted by (b) alone. In every other case - a living
    impostor, an escaped holder, an empty group, a mark the system cannot
    read - False: nothing is signalled, the record stays and the product is
    not reported stopped.
    """
    if not _may_signal(pid):
        return False
    seen = _leader_start_now(pid)
    if seen is not None:
        return not isinstance(born, bool) and isinstance(born, int) and seen == born
    return _members_holding(pid, lock_path)


def _held_sentence(locks: list[str]) -> str:
    """The sentence owed when a kept product's group could not be told.

    Says that a process of the product still holds its lock, that its group
    could not be told from the record, and what a person does (ends it by
    hand), with the lock's path (ORCH-1310)."""
    shown = ", ".join(sorted(set(locks)))
    return (
        "a process of the product still holds its lock "
        f"at {shown} but its process group could not be told from the record; "
        "end it by hand"
    )


def _held_message(locks: list[str], stopped: int = 0) -> str:
    """The sentence with its head: what was stopped, then the sentence.

    Where nothing at all was stopped the head is the base's ``no product was
    stopped``; where other products were stopped and one was kept, the head
    says how many, and the caller's exit status says the stop did not finish
    (ORCH-1310's mixed stop)."""
    if not stopped:
        head = "no product was stopped"
    elif stopped == 1:
        head = "1 product was stopped"
    else:
        head = f"{stopped} products were stopped"
    return f"{head}: {_held_sentence(locks)}"


def _emit(root: Path, session_id: str | None, type_: str, **fields) -> None:
    """Write one event when a session id is known; the writer requires one (D21)."""
    if not session_id:
        return
    try:
        EventLog(events_dir_for(root), session_id).log(type_, **fields)
    except (EventError, OSError):
        pass  # an event failure never fails the job that logged it


def _session_of(session_id: str | None) -> str:
    """The session name a job's own events are left under (E2RUN-5).

    A person at a terminal runs a job with no caller marker and no session:
    its ``job.started`` and ``job.done`` are still left, under the fixed name
    :data:`~vsdd.events.TERMINAL_SESSION`, the one ``vsdd state decide``
    writes its line under.
    """
    return session_id or TERMINAL_SESSION


# ---------------------------------------------------------------------------
# The key and the spec


def job_key(command: str, subject: str, commit: str) -> str:
    """The first 16 hex digits of the SHA-256 of the three parts, newline-joined.

    ``command`` is the command's words plus every option that changes the work
    (``gate red --refreeze``); it never holds ``--run``, ``--wait``, ``--json``
    or ``-C`` (D11). ``commit`` is the full SHA the job measures, or ``""`` for
    a job keyed by its subject alone.
    """
    joined = "\n".join((command, subject, commit))
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()[:16]


@dataclass(frozen=True)
class JobSpec:
    """What a job runs, and the shape its failure keeps (D7).

    ``self_collect``: the worker itself marks the done record collected, so
    the result is served to the call that watched the job and never to a
    later one — a finished sync is not served again (plan team-sync 3.5;
    D33-31 part 1). No new record key: the ``collected`` mark is the job
    record's own (D5)."""

    command: str
    subject: str
    commit: str
    work: str
    args: dict
    error_shape: dict
    session_id: str | None = None
    limit_seconds: int | None = None
    self_collect: bool = False


@dataclass(frozen=True)
class Outcome:
    """The answer of one ``attach``: pending with the retry object, or a result."""

    pending: bool
    output: dict


@dataclass(frozen=True)
class CommandResult:
    """How one command inside a job ended."""

    returncode: int
    seconds: float
    output: Path


def _spec_problem(spec: JobSpec) -> str | None:
    if not isinstance(spec.command, str) or not spec.command.strip():
        return "command is empty"
    if not isinstance(spec.subject, str) or not spec.subject:
        return "subject is empty"
    if not isinstance(spec.work, str) or not _WORK_RE.fullmatch(spec.work):
        return f"work {spec.work!r} is not vsdd.<module>:<function>"
    for name, value in (("args", spec.args), ("error_shape", spec.error_shape)):
        if not isinstance(value, dict):
            return f"{name} is not an object"
        try:
            json.dumps(value)
        except (TypeError, ValueError) as exc:
            return f"{name} is not JSON: {exc}"
    return None


def _job_record(key: str, spec: JobSpec, nonce: str, starts: int, limit: int) -> dict:
    return {
        "v": 1,
        "key": key,
        "kind": "job",
        "command": spec.command,
        "subject": spec.subject,
        "commit": spec.commit,
        "state": "queued",
        "created": _now(),
        "started": None,
        "finished": None,
        "pid": None,
        "nonce": nonce,
        "session_id": spec.session_id,
        "agent_id": None,
        "starts": starts,
        "collected": False,
        "work": spec.work,
        "args": spec.args,
        "error_shape": spec.error_shape,
        "limit_seconds": limit,
        "command_pgid": None,
    }


def _resolve_limit(root: Path, spec: JobSpec) -> int:
    if spec.limit_seconds is not None:
        return int(spec.limit_seconds)
    config = _load_config_or_none(root)
    if config is not None:
        try:
            return int(config.get("limits", "gate_minutes")) * 60
        except (KeyError, TypeError, ValueError):
            pass
    return 60 * 60


def clamp_wait(seconds: int | None) -> int:
    """The bounded wait of one call: default 100, at most MAX_WAIT (D10)."""
    if seconds is None:
        return DEFAULT_WAIT
    if seconds < 0:
        raise ValueError(f"wait must not be negative, got {seconds}")
    return min(int(seconds), MAX_WAIT)


# ---------------------------------------------------------------------------
# The worker


def _spawn_worker(root: Path, lock_fd: int, key: str, spec: JobSpec, limit: int) -> None:
    """Start the detached worker with the job lock handed over (D2, D3)."""
    package_root = Path(__file__).resolve().parents[2]
    worker = Path(__file__).resolve().parent / "job_worker.py"
    payload = {
        "root": str(root),
        "key": key,
        "command": spec.command,
        "subject": spec.subject,
        "commit": spec.commit,
        "work": spec.work,
        "args": spec.args,
        "error_shape": spec.error_shape,
        "session_id": spec.session_id,
        "limit_seconds": limit,
        "self_collect": bool(getattr(spec, "self_collect", False)),
        "lock_fd": lock_fd,
    }
    cmd = [sys.executable]
    if sys.dont_write_bytecode:
        cmd.append("-B")  # D22: no bytecode in the plugin tree
    cmd += [str(worker), str(package_root), json.dumps(payload)]
    log = open(store_of(root) / f"{key}.log", "ab")  # noqa: SIM115 - handed to the child
    try:
        subprocess.Popen(
            cmd,
            pass_fds=(lock_fd,),
            start_new_session=True,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
        )
    finally:
        log.close()


def _resolve(work: str):
    module_part, _, name = work.partition(":")
    return getattr(importlib.import_module(module_part), name)


def _limit_message(limit_seconds: int) -> str:
    if limit_seconds >= 60 and limit_seconds % 60 == 0:
        return f"ran longer than {limit_seconds // 60} minutes (limits.gate_minutes)"
    return f"ran longer than {limit_seconds} seconds (limits.gate_minutes)"


def _job_failure(error_shape: dict, message: str, log_path: Path) -> dict:
    """One job-layer failure: the command's shape, one line, naming the log."""
    one_line = " ".join(str(message).split())
    return {**error_shape, "ok": False, "error": f"{one_line}; log: {log_path}"}


def _take_slot(store: Path, config: Config | None) -> None:
    """Take one of ``parallel_gates`` slot locks; a dead worker's slot frees itself (D8)."""
    count = 4
    if config is not None:
        try:
            count = int(config.get("limits", "parallel_gates"))
        except (KeyError, TypeError, ValueError):
            count = 4
    slots = store / "slots"
    slots.mkdir(parents=True, exist_ok=True)
    while True:
        for n in range(1, max(count, 1) + 1):
            fd = os.open(slots / f"{n}.lock", os.O_RDWR | os.O_CREAT, 0o644)
            if _acquire(fd):
                return  # held until the worker exits
            os.close(fd)
        time.sleep(POLL)


def _take_cmd_lock(path: Path) -> int | None:
    """Take the per-key command lock for the worker (D3, S3R-jobs-C1-1).

    The worker holds it and its commands inherit the descriptor through
    ``pass_fds``, so the flock lives exactly as long as the command's process
    tree. ``attach`` unlinks the file before each new attempt, so this
    worker's file is freshly created and taken at once; an ``attach`` that
    later finds it held knows a recorded ``command_pgid`` was born of the
    attempt whose lock it is. Returns ``None`` when the lock cannot be taken
    or the file cannot be opened: a worker that runs without the lock records
    no ``command_pgid``, and a missed kill is safe.
    """
    try:
        fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o644)
    except OSError:
        return None
    for _ in range(25):  # five seconds, then start unlocked
        if _acquire(fd):
            return fd
        time.sleep(POLL)
    os.close(fd)
    return None


def _leader_begun_near(pgid: int, begun: str | None, skew: float = 5.0) -> bool:
    """True when the group's leader looks like the process the record named.

    Compares the leader's ``ps`` birth time with the ISO time the record
    carried (``command_started``, or ``started``): a number reused after the
    recorded group died belongs to a leader born later, far from the record's
    time (S3R-jobs-C1-1). Anything that cannot be read - no such process, no
    parsable stamp, no recorded time - answers False, because a missed kill
    is safe and the group may already be gone.
    """
    if not isinstance(begun, str) or not begun:
        return False
    try:
        wanted = calendar.timegm(time.strptime(begun, "%Y-%m-%dT%H:%M:%SZ"))
    except ValueError:
        return False
    try:
        probe = subprocess.run(
            ["/bin/ps", "-o", "lstart=", "-p", str(pgid)],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
            # Pin the child's locale: ps prints the birth time in the caller's
            # ("Tue 24 Nov ..." under en_GB, "Di. 24 Nov. ..." under de_DE),
            # which the fixed-format read below cannot parse. With LC_ALL=C the
            # stamp is always "Tue Nov 24 18:27:07 2026" (S3R-jobs-fix-3-C1-1).
            env={**os.environ, "LC_ALL": "C"},
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    stamp = " ".join(probe.stdout.split())
    if probe.returncode != 0 or not stamp:
        return False
    try:
        born = time.strptime(stamp, "%a %b %d %H:%M:%S %Y")
    except ValueError:
        return False
    return abs(time.mktime(born) - wanted) <= skew


def worker_main(payload: dict) -> None:
    """The worker's body: take a slot, run the work function, write the result.

    Runs in the detached grandchild process (job_worker.py forked its
    intermediate away). Never returns; exits when the work is written.
    """
    root = Path(payload["root"])
    key = payload["key"]
    store = store_of(root)
    record_path = store / f"{key}.json"
    log_path = store / f"{key}.log"
    lock_fd = payload.get("lock_fd")
    if isinstance(lock_fd, int) and lock_fd >= 0:
        # pass_fds made the lock inheritable against PEP 446's default; mark it
        # non-inheritable so no child of this worker can hold the job lock.
        os.set_inheritable(lock_fd, False)
    config = _load_config_or_none(root)
    limit = int(payload["limit_seconds"])
    guard: dict = {"pgid": None}
    cmd_lock_fd = _take_cmd_lock(store / f"{key}.cmd.lock")

    def on_term(signum, frame):  # noqa: ARG001 - signal handler signature
        if _may_signal(guard["pgid"]):
            try:
                os.killpg(guard["pgid"], signal.SIGKILL)
            except OSError:
                pass
        os._exit(1)

    def on_alarm(signum, frame):  # noqa: ARG001 - signal handler signature
        # The backstop (D9): the limit passed without a result, outside or
        # inside ctx.run. Kill the command's group, report the time limit
        # properly and leave a done record: never a silent, lost worker.
        pgid = guard["pgid"]
        if _may_signal(pgid):
            try:
                os.killpg(pgid, signal.SIGKILL)
            except OSError:
                pass
        failure = _job_failure(payload["error_shape"], _limit_message(limit), log_path)
        try:
            _write_result(store, key, failure)
            cut_log(log_path)  # the log is cut when its job ends (D5)
            current = _read_json(record_path) or {}
            current.update({"state": "done", "finished": _now(), "pid": os.getpid()})
            if payload.get("self_collect"):
                current["collected"] = True  # self-collecting work marks itself served (team-sync 3.5)
            try:
                _write_record(store, key, current)
            except ValueError:
                _write_record(store, key, _minimal_record(current, "done"))
        except (OSError, ValueError):
            pass
        _emit(
            root,
            _session_of(payload.get("session_id")),
            "job.done",
            id=key,
            command=payload["command"],
            detail="past the run-time limit",
        )
        os._exit(0)

    signal.signal(signal.SIGTERM, on_term)
    signal.signal(signal.SIGALRM, on_alarm)
    _take_slot(store, config)  # queue time is outside the run-time limit (D8)
    record = _read_json(record_path) or {}
    record.update({"state": "running", "started": _now(), "pid": os.getpid()})
    try:
        _write_record(store, key, record)
    except ValueError:
        _write_record(store, key, _minimal_record(record, "running"))
    deadline = time.monotonic() + limit
    margin = int(payload.get("alarm_margin", ALARM_MARGIN))
    signal.alarm(limit + margin)  # D9: the backstop behind ctx.run's own deadline

    def note_command(pgid: int) -> None:
        """Record the running command's process group and when it began, so a
        lost worker's orphaned group can be identified at the next attach."""
        current = _read_json(record_path) or {}
        current.update(
            {
                "command_pgid": pgid,
                "command_started": _now(),
                # The leader's start mark, as the system gives it (ORCH-1310):
                # the stop of the recorded orphan asks it of _products_group.
                "leader_start": _leader_start_now(pgid),
            }
        )
        try:
            _write_record(store, key, current)
        except (OSError, ValueError):
            pass  # the field is an optimisation, never worth failing the job

    ctx = JobContext(
        root=root,
        key=key,
        args=payload["args"],
        config=config,
        log=log_path,
        deadline=deadline,
        guard=guard,
        limit_seconds=limit,
        # A worker that runs without the cmd lock records no group: its lock
        # is what later authorises the kill (S3R-jobs-C1-1).
        on_command=note_command if cmd_lock_fd is not None else None,
        cmd_lock_fd=cmd_lock_fd,
        log_cap=LOG_CAP,
    )
    try:
        returned = _resolve(payload["work"])(ctx)
        if not isinstance(returned, dict) or not isinstance(returned.get("ok"), bool):
            raise ValueError("the work function returned no object with a boolean ok")
        result = returned
    except JobTimeout as exc:
        result = _job_failure(payload["error_shape"], str(exc), log_path)
    except BaseException as exc:  # noqa: BLE001 - any crash is the job's failure
        try:
            _append_line(log_path, traceback.format_exc())
        except OSError:
            pass
        result = _job_failure(
            payload["error_shape"], f"the job crashed: {type(exc).__name__}: {exc}", log_path
        )
    guard["pgid"] = None
    _write_result(store, key, result)
    cut_log(log_path)  # the log is cut when its job ends (D5)
    record = _read_json(record_path) or {}
    record.update({"state": "done", "finished": _now(), "pid": os.getpid()})
    if payload.get("self_collect"):
        record["collected"] = True  # the result is never served to a later call (team-sync 3.5)
    try:
        _write_record(store, key, record)
    except ValueError:
        _write_record(store, key, _minimal_record(record, "done"))
    _emit(
        root,
        _session_of(payload.get("session_id")),
        "job.done",
        id=key,
        command=payload["command"],
        detail="ok" if result.get("ok") else "failed",
    )


# ---------------------------------------------------------------------------
# The context a work function runs with


class JobContext:
    """The handles of a running job: what the work function receives."""

    def __init__(
        self,
        root: Path,
        key: str,
        args: dict,
        config: Config | None,
        log: Path,
        deadline: float,
        guard: dict,
        limit_seconds: int | None = None,
        on_command=None,
        cmd_lock_fd: int | None = None,
        log_cap: int | None = None,
    ):
        self.root = root
        self.key = key
        self.args = args
        self.config = config
        self.log = log
        self._deadline = deadline
        self._guard = guard
        self._limit_seconds = limit_seconds
        self._on_command = on_command
        #: When set, ``run`` with no ``output=`` cuts the job log to this cap
        #: while the command runs and at its end (D5). Only the worker passes
        #: ``LOG_CAP``.
        self._log_cap = log_cap
        #: The per-key command lock, inherited by every command this context
        #: runs (D3, S3R-jobs-C1-1): while the flock lives, the recorded
        #: ``command_pgid`` is still this job's command.
        self._cmd_lock_fd = cmd_lock_fd

    def remaining(self) -> float:
        """Seconds of run-time limit left (queue time never counted, D8)."""
        return self._deadline - time.monotonic()

    def run(
        self,
        command: str,
        *,
        cwd: Path,
        env: dict[str, str] | None = None,
        output: Path | None = None,
    ) -> CommandResult:
        """Run ``command`` through ``/bin/sh`` in its own process group.

        Standard output and error go to ``output`` (truncated first) when
        given, else are appended to the job log; the log always gets one line
        naming the command and one with the exit code, and, with ``log_cap``
        set, is cut to its cap while the command runs and at its end. At the
        deadline the group is signalled (TERM, 5 seconds of grace with the
        leader unreaped, KILL to the group in every case, then the reap,
        D8/ORCH-12) and ``JobTimeout`` is raised. An empty ``command`` is a
        ``ValueError``.
        """
        if not isinstance(command, str) or not command.strip():
            raise ValueError("the command is empty")
        started = time.monotonic()
        limit = max(self._deadline - started, 0.0)
        full_env = command_env(self.root, self.config)
        if env:
            full_env.update(env)
        target = Path(output) if output is not None else self.log
        if output is not None:
            _truncate(target)  # the output file is truncated first
        _append_line(self.log, f"$ {command}")
        passed = (self._cmd_lock_fd,) if self._cmd_lock_fd is not None else ()
        process = subprocess.Popen(
            ["/bin/sh", "-c", command],
            cwd=Path(cwd),
            stdin=subprocess.DEVNULL,
            stdout=open(target, "ab"),  # noqa: SIM115 - closed in the finally
            stderr=subprocess.STDOUT,
            env=full_env,
            start_new_session=True,
            pass_fds=passed,
        )
        self._guard["pgid"] = process.pid
        if self._on_command is not None:
            try:
                self._on_command(process.pid)
            except OSError:
                pass
        timed_out = False
        try:
            while True:
                code = process.poll()
                if code is not None:
                    break
                left = self.remaining()
                if left <= 0:
                    timed_out = True
                    self._signal_group(process.pid, signal.SIGTERM)
                    # Five seconds of grace with the leader unreaped, so its id
                    # stays the group's (the proof the KILL needs), cut short
                    # only where waitid can peek without reaping (D8, fact 5).
                    self._grace(process)
                    # In every case the whole group, then the reap: a leader
                    # that died of TERM never skips the KILL its TERM-ignoring
                    # members still need (ORCH-12).
                    self._signal_group(process.pid, signal.SIGKILL)
                    process.wait()
                    break
                if self._log_cap is not None and output is None:
                    cut_log(self.log, cap=self._log_cap, over=2 * self._log_cap)
                time.sleep(min(POLL, max(left, 0.01)))
        finally:
            self._guard["pgid"] = None
            handle = process.stdout
            if handle is not None:
                handle.close()
        if self._log_cap is not None and output is None:
            cut_log(self.log, cap=self._log_cap, over=2 * self._log_cap)
        seconds = time.monotonic() - started
        code = process.returncode if process.returncode is not None else -1
        _append_line(self.log, f"# exit {code} ({seconds:.1f}s)" + (" at the limit" if timed_out else ""))
        if timed_out:
            # The message names the job's limit, not the seconds that happened
            # to be left when this command started.
            reported = int(self._limit_seconds) if self._limit_seconds is not None else int(limit)
            raise JobTimeout(_limit_message(reported))
        return CommandResult(code, seconds, target)

    @staticmethod
    def _grace(process: subprocess.Popen) -> None:
        """Five seconds of grace, the leader unreaped throughout (D8).

        Where ``os.waitid`` with ``WNOWAIT`` exists the grace ends when it
        shows the leader exited and still waitable; where it does not (macOS
        under Python 3.11 and 3.12, fact 5) the grace runs in full and the
        leader's poll is left to the reap that follows the KILL.
        """
        waitid = getattr(os, "waitid", None)
        can_peek = waitid is not None and hasattr(os, "WNOWAIT") and hasattr(os, "P_PID")
        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline:
            if can_peek:
                try:
                    seen = waitid(os.P_PID, process.pid, os.WEXITED | os.WNOWAIT | os.WNOHANG)
                except (ChildProcessError, OSError):
                    return  # not our child, or already gone: nothing waits
                if seen is not None:
                    return  # exited, still unreaped: the id is the group's
            time.sleep(0.05)

    @staticmethod
    def _signal_group(pid: int, sig: int) -> None:
        if not _may_signal(pid):
            return  # a belt: this pid is the worker's own Popen child
        try:
            os.killpg(pid, sig)
        except OSError:
            pass  # a process that is already gone is fine


def run_shell(ctx: JobContext) -> dict:
    """The built-in work function (``vsdd.gates.jobs:run_shell``): run one command."""
    command = ctx.args["command"]
    result = ctx.run(command, cwd=Path(ctx.args["cwd"]))
    return {"ok": True, "returncode": result.returncode, "seconds": result.seconds}


def run_sleep(ctx: JobContext) -> dict:
    """Sleep ``ctx.args["seconds"]`` (``vsdd.gates.jobs:run_sleep``).

    A work function that never calls ``ctx.run``, so the tests can hold a job
    past its limit in Python and exercise the worker's alarm backstop (D9)
    on an overrun outside ``ctx.run``.
    """
    seconds = float(ctx.args["seconds"])
    time.sleep(seconds)
    return {"ok": True, "slept": seconds}


def command_env(root: Path, config: Config | None = None) -> dict[str, str]:
    """The environment configured commands run in (D12): the person's, scrubbed.

    Removes the tool's Python and uv variables, every ``VSDD_*`` name,
    ``VIRTUAL_ENV`` when it is this interpreter's, and this interpreter's
    ``bin`` from ``PATH``; then adds ``[commands.env]``.
    """
    env = {
        name: value
        for name, value in os.environ.items()
        if name not in _SCRUBBED_VARS and not name.startswith("VSDD_")
    }
    if env.get("VIRTUAL_ENV") == sys.prefix:
        del env["VIRTUAL_ENV"]
    own_bin = os.path.normpath(str(Path(sys.prefix) / "bin"))
    env["PATH"] = os.pathsep.join(
        part
        for part in env.get("PATH", "").split(os.pathsep)
        if part and os.path.normpath(part) != own_bin
    )
    if config is None:
        config = _load_config_or_none(root)
    if config is not None:
        table = config.get("commands").get("env") or {}
        env.update({str(k): str(v) for k, v in table.items()})
    from ..flags.story_checks import scrub_env
    scrub_env(env, config)
    return env


# ---------------------------------------------------------------------------
# attach: the one entry the commands use


def attach(root: object, spec: JobSpec, *, wait: int | None = None, retry: str) -> Outcome:
    """Start the job for ``spec``'s key, or re-attach to the one running.

    Returns the work function's result, a failure the job layer made, or the
    pending answer ``{"ok": True, "state": "pending", "retry": retry}``. Never
    raises for a failed job. Raises ``ValueError`` for a malformed spec or a
    negative wait (nothing written); ``OSError`` from an unwritable store
    passes up.
    """
    root = root_of(root)
    wait = clamp_wait(wait)  # ValueError on a negative wait
    problem = _spec_problem(spec)
    if problem is not None:
        raise ValueError(problem)
    key = job_key(spec.command, spec.subject, spec.commit)
    limit = _resolve_limit(root, spec)
    probe = _job_record(key, spec, _new_nonce(), 1, limit)
    probe_len = len(json.dumps(probe, ensure_ascii=False, sort_keys=True).encode("utf-8"))
    if probe_len > RECORD_CAP - RECORD_HEADROOM:
        # Measured with the later writes in mind (S3R-jobs-C1-3): the worker's
        # running and done records are fatter than the queued one, and a
        # refused spec writes nothing at all. The message names the bar that
        # was applied, not the cap (S3R-jobs-C2-2).
        raise ValueError(
            f"the record would be {probe_len} bytes, over the "
            f"{RECORD_CAP - RECORD_HEADROOM}-byte limit "
            f"(the {RECORD_CAP}-byte cap less {RECORD_HEADROOM} bytes kept for later writes)"
        )
    # Nothing above may touch the store: a refused spec writes nothing at all.
    store = store_of(root)
    store.mkdir(parents=True, exist_ok=True)
    record_path = store / f"{key}.json"
    result_path = store / f"{key}.result.json"
    lock_path = store / f"{key}.lock"
    log_path = store / f"{key}.log"
    prune(root)
    deadline = time.monotonic() + wait
    mine = None
    restarted = False
    while True:
        record = _read_json(record_path)
        result = _read_json(result_path)
        if record is not None and result is not None and _serves(record, mine):
            record["collected"] = True
            _write_record(store, key, record)
            return Outcome(False, result)
        fd = os.open(lock_path, os.O_RDWR | os.O_CREAT, 0o644)
        try:
            if _acquire(fd):
                # No worker is alive: re-check step 1 before touching anything.
                record = _read_json(record_path)
                result = _read_json(result_path)
                if record is not None and result is not None and _serves(record, mine):
                    record["collected"] = True
                    _write_record(store, key, record)
                    return Outcome(False, result)
                starts = 1
                loss = record is not None and result is None and record.get("state") in (
                    "queued",
                    "running",
                )
                if loss:
                    # The worker was lost (D6): log it, kill anything its command
                    # left running, restart once per call, then fail loudly with
                    # the command's own shape (D7).
                    _emit(
                        root,
                        spec.session_id,
                        "job.lost",
                        id=key,
                        command=spec.command,
                        detail=f"worker gone at state {record.get('state')}",
                    )
                    orphan = record.get("command_pgid")
                    if _may_signal(orphan) and _lock_held(
                        store / f"{key}.cmd.lock"
                    ):
                        # The cmd lock is held only by the command's own process
                        # tree of the attempt that wrote this record: the worker
                        # opened the file fresh for that attempt and its commands
                        # inherited the descriptor (D3). The leader check keeps
                        # the group number itself honest: a number reused after
                        # the old group exited or a reboot names a leader born
                        # far from the record's time and is not signalled
                        # (S3R-jobs-C1-1). The same orphan kill is then held to
                        # the one rule of ORCH-1310: the recorded group id is
                        # signalled only where _products_group holds the group
                        # to be this record's - the leader born at the mark the
                        # record carries, or, the leader gone, a living member
                        # of the group holding this cmd lock open.
                        begun = record.get("command_started") or record.get("started")
                        if _leader_begun_near(orphan, begun) and _products_group(
                            orphan, record.get("leader_start"), store / f"{key}.cmd.lock"
                        ):
                            try:
                                os.killpg(orphan, signal.SIGKILL)
                            except OSError:
                                pass
                    prior = int(record.get("starts") or 1)
                    if restarted or prior >= 2:
                        # Once per call, and never more than twice for the job
                        # as a whole (D6): a job that dies every time is loud,
                        # whatever the length of one call.
                        failure = _job_failure(
                            spec.error_shape,
                            "the job lost its worker twice and kept dying",
                            log_path,
                        )
                        record.update({"state": "done", "finished": _now(), "collected": True})
                        _write_record(store, key, record)
                        _write_result(store, key, failure)
                        return Outcome(False, failure)
                    restarted = True
                    starts = prior + 1
                if result is not None:
                    result_path.unlink(missing_ok=True)
                nonce = _new_nonce()
                _truncate(log_path)
                _write_record(store, key, _job_record(key, spec, nonce, starts, limit))
                # A fresh cmd lock per attempt (S3R-jobs-C1-1): a descendant
                # that escaped an earlier command with setsid then holds only
                # an unlinked inode and can neither delay this attempt's
                # worker nor authorise a kill for it. Unlinked while this call
                # holds the job lock, so no live worker is disturbed.
                try:
                    (store / f"{key}.cmd.lock").unlink()
                except OSError:
                    pass
                _emit(
                    root,
                    _session_of(spec.session_id),
                    "job.started",
                    id=key,
                    command=spec.command,
                    detail=f"attempt {starts}",
                )
                _spawn_worker(root, fd, key, spec, limit)
                mine = nonce
            elif record is not None and result is None:
                mine = record.get("nonce")  # a worker is alive; wait for its result
        finally:
            os.close(fd)  # the worker holds its own reference to the lock
        if time.monotonic() >= deadline:
            return Outcome(True, {"ok": True, "state": "pending", "retry": retry})
        time.sleep(POLL)


def _serves(record: dict, mine: str | None) -> bool:
    """A result is served while uncollected, and to the call that started it (D5).

    Only a record in ``state: done`` is served from: that write is the worker's
    last, so what it says of ``collected`` and ``nonce`` is final. Serving from
    an earlier snapshot would let a result come back after it was collected,
    or turn a done record back into a running one.
    """
    if record.get("state") != "done":
        return False
    return not record.get("collected") or record.get("nonce") == mine


# ---------------------------------------------------------------------------
# Listing and pruning


def _iter_records(store: Path):
    if not store.is_dir():
        return
    for path in sorted(store.glob("*.json")):
        if path.name.endswith(".result.json"):
            continue
        record = _read_json(path)
        if isinstance(record, dict) and _KEY_RE.fullmatch(str(record.get("key", ""))):
            yield record


_TEMP_RE = re.compile(r"^\.([0-9a-f]{16})\.(?:result\.)?json\.")


def _key_paths(store: Path) -> dict[str, list[Path]]:
    keys: dict[str, list[Path]] = {}
    if not store.is_dir():
        return keys
    for path in store.iterdir():
        if not path.is_file():
            continue
        name = path.name
        if name == "ports.lock":
            continue
        if name.startswith("."):
            # A temporary of _atomic_write: left when a kill fell between
            # mkstemp and os.replace. It belongs to its key, so prune sees it.
            match = _TEMP_RE.match(name)
            if match is not None:
                keys.setdefault(match.group(1), []).append(path)
            continue
        for suffix in (".result.json", ".settle.lock", ".cmd.lock", ".json", ".log", ".lock"):
            if name.endswith(suffix):
                key = name[: -len(suffix)]
                if _KEY_RE.fullmatch(key):
                    keys.setdefault(key, []).append(path)
                break
    return keys


def list_jobs(root: object) -> list[dict]:
    """Every job and product record, with ``alive`` and (jobs) ``has_result``.

    Never raises on a torn or foreign file; it skips it.
    """
    store = store_of(root)
    listed: list[dict] = []
    for record in _iter_records(store):
        entry = dict(record)
        key = str(record["key"])
        entry["alive"] = _lock_held(store / f"{key}.lock")
        if record.get("kind") == "job":
            entry["has_result"] = (store / f"{key}.result.json").is_file()
        listed.append(entry)
    return listed


def prune(root: object, *, days: int = RETAIN_DAYS) -> list[str]:
    """Sweep the store: cut logs, and delete old lock-free keys with their files.

    Each key, before its age is considered: the log of a held key is cut past
    twice the cap when its record is a product's, never a live job's; the log
    of a free key is cut at the cap (D5). A free key whose settle lock is held
    is a start in flight and is left whole (D7).
    """
    store = store_of(root)
    cutoff = time.time() - days * 86400
    removed: list[str] = []
    keys = _key_paths(store)
    for key, paths in sorted(keys.items()):
        lock_path = store / f"{key}.lock"
        if _lock_held(lock_path):
            record = _read_json(store / f"{key}.json")
            if isinstance(record, dict) and record.get("kind") == "product":
                cut_log(store / f"{key}.log", over=2 * LOG_CAP)
            continue
        cut_log(store / f"{key}.log")
        if _lock_held(store / f"{key}.settle.lock"):
            continue  # a start call is settling this key: leave it (D7)
        newest = 0.0
        for path in paths:
            try:
                newest = max(newest, path.stat().st_mtime)
            except OSError:
                continue
        if newest and newest < cutoff:
            if _retire_key(store, key, paths, lock_path):
                removed.append(key)
    _sweep_job_temps(store, root, set(keys), cutoff)
    return removed


def _retire_key(store: Path, key: str, paths: list[Path], lock_path: Path) -> bool:
    """Delete an aged-out key's files; True when the key went, False when it stays.

    The key's settle lock is taken - never stolen - and held across the
    deletion, so a start call that takes it between prune's probe above and
    the unlink keeps it, and a second start cannot settle beside the first
    (D7, WR-jobs-rest-3). The product lock is unlinked only while free, and
    the cmd lock never while a live command's tree holds it.
    """
    settle_path = store / f"{key}.settle.lock"
    settle_fd = take_lock(settle_path, wait=0.0)
    if settle_fd is None:
        return False  # a start call took the settle lock in the last moment
    try:
        cmd_path = store / f"{key}.cmd.lock"
        if _lock_held(cmd_path):
            return False  # a command's tree still speaks for this key
        if not _unlink_lock_if_free(lock_path):
            return False  # a re-attach took the lock while we looked away
        for path in paths:
            if path == lock_path or path == settle_path:
                continue
            if path == cmd_path:
                _unlink_lock_if_free(cmd_path)
                continue
            try:
                path.unlink()
            except OSError:
                pass
        # Last, still held: a later opener meets a fresh inode, and
        # ``take_lock``'s inode check hands it back (fact 1).
        try:
            settle_path.unlink()
        except OSError:
            pass
        return True
    finally:
        os.close(settle_fd)  # releases this call's flock


_TMP_FILE_RE = re.compile(r"\A([0-9a-f]{16})\.")
_TMP_TREE_RE = re.compile(r"\A_tmp-[a-z0-9][a-z0-9.-]*-([0-9a-f]{16})\Z")


def _sweep_job_temps(store: Path, root: Path, keys: set[str], cutoff: float) -> None:
    """Remove a wave check's leftovers whose job is gone for good (WB-wave-checks-4).

    A check that runs in a tree of its own leaves ``.worktrees/_tmp-<check>-<key>``
    and files under ``local/tmp/<key>.*``; the frame removes them on the next
    run of the same job, and when the job is gone for good - its record aged
    out or deleted - nothing else did. Each candidate is judged against the
    store at this moment, not the snapshot the loop above walked: a job that
    attached while prune ran keeps its leftovers (WR-jobs-rest-4). Only a
    candidate older than the retention cutoff is swept, so a brand-new
    neighbour of a fresh store is never mistaken for an orphan.
    """
    local = store.parent
    try:
        candidates = list((local / "tmp").iterdir())
    except OSError:
        candidates = []
    for path in candidates:
        match = _TMP_FILE_RE.match(path.name)
        if match is None:
            continue
        key = match.group(1)
        if key in keys or _key_has_files(store, key):
            continue
        try:
            if path.is_file() and path.stat().st_mtime < cutoff:
                path.unlink()
        except OSError:
            pass
    for tree in _tmp_trees(root):
        match = _TMP_TREE_RE.match(tree.name)
        if match is None:
            continue
        key = match.group(1)
        if key in keys or _key_has_files(store, key):
            continue
        try:
            if tree.stat().st_mtime >= cutoff:
                continue
        except OSError:
            continue
        _drop_tree(root, tree)


def _key_has_files(store: Path, key: str) -> bool:
    """True when the store holds a file of ``key`` at this moment."""
    for suffix in (".json", ".log", ".result.json", ".lock", ".settle.lock", ".cmd.lock"):
        try:
            if (store / f"{key}{suffix}").exists():
                return True
        except OSError:
            return True  # unable to ask: the safer answer is to leave it
    return False


def _drop_tree(root: Path, tree: Path) -> None:
    """Remove a leftover ``_tmp-`` tree the way the wave gate does
    (``gate_wave._drop_stale_trees``): ``git worktree remove --force`` and a
    prune, so no registration is left behind; a directory git does not
    register is removed outright."""
    from ..state.store import StoreRefused, git

    try:
        git(root, "worktree", "remove", "--force", str(tree))
    except StoreRefused:
        pass
    try:
        git(root, "worktree", "prune")
    except StoreRefused:
        pass
    if tree.exists():
        shutil.rmtree(tree, ignore_errors=True)


def _tmp_trees(root: Path) -> list[Path]:
    """The ``_tmp-<check>-<key>`` trees of the worktrees directory."""
    try:
        return [entry for entry in (root / ".worktrees").iterdir() if entry.is_dir()]
    except OSError:
        return []


# ---------------------------------------------------------------------------
# Products


def _products(store: Path):
    for record in _iter_records(store):
        if record.get("kind") == "product":
            yield record


def stop_products(
    root: object,
    *,
    agent_id: str | None = None,
    session_id: str | None = None,
    subject: str | None = None,
    nonce: str | None = None,
    grace: float = 5.0,
    own_settle: bool = False,
    held: list[str] | None = None,
) -> list[dict]:
    """Stop matching products; return ``{subject, port, pid}`` for each one stopped.

    A filter that is given must equal the record's field; ``nonce`` is one
    more, so a caller that read the record may stop only what it read (D2).
    A matching record whose lock is already free is deleted and not returned.
    One still in ``state: starting`` is stale when its settle lock is free -
    the start call that held it died mid-settle - and its product is stopped
    by the pid the start wrote right after forking it; while the settle lock
    is held, a live start call is still settling and is left alone, unless
    ``own_settle`` says the caller holds that settle lock itself (the start
    loop's stop of a recorded orphan, D1). A product whose lock is still held
    after the KILL keeps its record and is not reported, so its port stays
    taken. The lock file is removed only after it has been taken, so a live
    holder is never made invisible. Never raises for a process that is gone.

    A matching record whose recorded group could not be held to be the
    product's is left wholly alone (ORCH-1310): nothing is signalled and the
    record stays; when ``held`` is given, the lock's path is appended there
    so the caller's answer can say what a person does.
    """
    root = root_of(root)
    store = store_of(root)
    stopped: list[dict] = []
    for record in list(_products(store)):
        if agent_id is not None and record.get("agent_id") != agent_id:
            continue
        if session_id is not None and record.get("session_id") != session_id:
            continue
        if subject is not None and record.get("subject") != subject:
            continue
        if nonce is not None and record.get("nonce") != nonce:
            continue
        key = str(record["key"])
        lock_path = store / f"{key}.lock"
        if not _lock_held(lock_path):
            _delete_key(store, key)
            continue
        if record.get("state") == "starting" and not own_settle:
            # The settle lock is held by the live start call and is never
            # passed to the product: held, a start call is still settling and
            # cleans up after itself. Free, the start call died mid-settle -
            # the record is stale and its product is stopped by pid below.
            # The start loop's own stop holds the settle lock itself and
            # names the nonce it read, so it is not passed over (D1, D2).
            if _lock_held(store / f"{key}.settle.lock"):
                continue
        pid = record.get("pid")
        # _terminate answers False where the record holds nothing that says
        # the group is the product's (ORCH-1310): nothing was signalled. The
        # lock is asked again just below; its path is noted in ``held`` only
        # where that look still finds it held (ORCH-1403) - a holder that
        # let the lock go inside the refusal was ending by itself, and the
        # stop reports it stopped instead of keeping a sentence about it.
        refused = _may_signal(pid) and not _terminate(
            pid, grace, lock_path, record.get("leader_start")
        )
        if _lock_held(lock_path):
            if refused and held is not None:
                held.append(str(lock_path))
            # Something in the product's chain outlived the KILL (it escaped
            # its process group): its record stays and it is not reported
            # stopped, or its port would be handed out while it listens.
            continue
        _delete_key(store, key)
        stopped.append(
            {"subject": record.get("subject"), "port": record.get("port"), "pid": pid}
        )
        _emit(
            root,
            record.get("session_id"),
            "env.stopped",
            id=key,
            command=record.get("command"),
            detail=f"stopped {record.get('subject')}",
        )
    return stopped


def _terminate(pid: int, grace: float, lock_path: Path, born: object = None) -> bool:
    """TERM the process group, wait up to ``grace`` for the lock, then KILL,
    and poll a bounded while longer for the teardown the KILL began
    (WR-observe-F2-2): a group not yet torn down when the one fixed look ran
    went unreported and kept its record, which the next stop then deleted
    unreported. The recorded group is signalled only where
    ``_products_group`` holds it to be the product's, asked at the TERM and
    again directly before the KILL (ORCH-1310). False when nothing was sent
    because the record holds nothing that says the group is the product's;
    True otherwise."""
    if not _may_signal(pid):
        return True  # a record that names no product: never signalled (ORCH-1138)
    if not _products_group(pid, born, lock_path):
        return False  # the record does not say the group is the product's (ORCH-1310)
    try:
        os.killpg(pid, signal.SIGTERM)
    except (OSError, ProcessLookupError):
        pass
    deadline = time.monotonic() + max(grace, 0.0)
    while time.monotonic() < deadline:
        if not _lock_held(lock_path):
            return True
        time.sleep(min(0.1, max(deadline - time.monotonic(), 0.01)))
    if not _products_group(pid, born, lock_path):
        # The TERM stood and the id changed hands before the KILL: the record's
        # mark no longer names the process that lives now, so nothing more is
        # sent (ORCH-1310).
        return True
    try:
        os.killpg(pid, signal.SIGKILL)
    except (OSError, ProcessLookupError):
        pass
    deadline = time.monotonic() + AFTER_KILL_WAIT
    while time.monotonic() < deadline:
        if not _lock_held(lock_path):
            return True
        time.sleep(min(0.1, max(deadline - time.monotonic(), 0.01)))
    return True


def _delete_key(store: Path, key: str) -> None:
    """Remove a key's files; the lock file goes only when nobody holds it.

    Unlinking a held lock hides a live product or worker and frees its port
    for a second start, so the lock is taken before it is removed.
    """
    for suffix in (".json", ".log", ".result.json"):
        path = store / f"{key}{suffix}"
        try:
            path.unlink()
        except OSError:
            pass
    for lock in (".lock", ".settle.lock", ".cmd.lock"):
        _unlink_lock_if_free(store / f"{key}{lock}")


def _unlink_lock_if_free(path: Path) -> bool:
    """Unlink a lock file only while this call holds it; False when held elsewhere."""
    try:
        fd = os.open(path, os.O_RDWR)
    except FileNotFoundError:
        return True
    except OSError:
        return False
    try:
        if not _acquire(fd):
            return False
        try:
            path.unlink()
        except OSError:
            pass
        return True
    finally:
        os.close(fd)  # closing releases the flock taken above


def product_ports(root: object, *, session_id: str | None = None) -> set[int]:
    """The ports of live products (those whose lock is held)."""
    store = store_of(root)
    ports: set[int] = set()
    for record in _products(store):
        if session_id is not None and record.get("session_id") != session_id:
            continue
        if not _lock_held(store / f"{record['key']}.lock"):
            continue
        port = record.get("port")
        if isinstance(port, int):
            ports.add(port)
    return ports
