"""Child processes and probe writes for ``vsdd doctor`` (plan doctor.md 3.2,
"One home": ``DR/proc.py``). Every function here never raises: a fault comes
back as a status or a reason, so one dead tool costs one line and not the
whole report.

``run`` caps every child at ten seconds by default — a row that begun before
the deadline runs to its end, but its children do not hang the report
(plan 3.2). ``probe_write`` and ``claude_version`` carry the grammars of
plan 5.2 and D3; ``report_names_files`` carries D7's last question.
"""

from __future__ import annotations

import os
import re
import secrets
import subprocess
from collections import namedtuple
from pathlib import Path

__all__ = ["Ran", "VERSION_RE", "claude_version", "pid_alive", "probe_pid_of", "probe_write",
           "report_names_files", "run", "shim_pid_of"]

#: The anchored version grammar (5.4): ``N.N.N`` whole strings only.
VERSION_RE = re.compile(r"(?:^|\s)(\d+\.\d+\.\d+)(?:\s|$)")

_RanBase = namedtuple("Ran", "code out err reason")

#: The child limit of plan 3.2: "a child: 10 s".
CHILD_TIMEOUT = 10.0

_PROBE_MARK = "vsdd-doctor"


class Ran(_RanBase):
    """One finished child: ``code``, ``out``, ``err`` and ``reason`` — ``""``
    when it ran, else ``missing``, ``timeout`` or ``cannot_start``."""

    @property
    def ok(self) -> bool:
        return self.reason == "" and self.code == 0


def run(argv, *, environ, cwd=None, timeout: float = CHILD_TIMEOUT) -> Ran:
    """One child, argv whole and input closed. Never raises: a tool that
    cannot be found answers ``reason="missing"``; one that outlives
    ``timeout`` answers ``reason="timeout"``; any other obstacle to start
    answers ``reason="cannot_start"``. The child sees the environment the
    caller passes and nothing else (the tests give ``HOME`` and ``PATH``
    themselves)."""
    words = [str(one) for one in argv]
    environment = dict(environ)
    environment.setdefault("LC_ALL", "C")
    try:
        done = subprocess.run(  # noqa: S603 - argv whole, never a shell
            words,
            cwd=None if cwd is None else str(cwd),
            env=environment,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=max(float(timeout), 0.0),
        )
    except subprocess.TimeoutExpired:
        return Ran(-1, "", "", "timeout")
    except FileNotFoundError:
        return Ran(-1, "", "", "missing")
    except OSError:
        return Ran(-1, "", "", "cannot_start")
    return Ran(
        done.returncode,
        done.stdout.decode("utf-8", "replace"),
        done.stderr.decode("utf-8", "replace"),
        "",
    )


def _version_in(text: str) -> str:
    found = VERSION_RE.search(text or "")
    return found.group(1) if found else ""


def claude_version(environ) -> dict:
    """The Claude Code version the two sources give (D3, fact 4), never
    raising. Keys ``version`` (``"N.N.N"`` or ``""``), ``source``
    (``session``, ``path``, ``""``), ``path_version`` and ``reason``.
    ``session`` is the last ``/``-part of ``$CLAUDE_CODE_EXECPATH``;
    ``path`` the first word of ``claude --version``. Each source counts only
    when it matches :data:`VERSION_RE`; the session's wins."""
    out = {"version": "", "source": "", "path_version": "", "reason": ""}
    session_raw = str(environ.get("CLAUDE_CODE_EXECPATH", "") or "")
    session = _version_in(session_raw.rsplit("/", 1)[-1])
    path_version = ""
    reason = ""
    if not str(environ.get("PATH", "") or "").strip():
        reason = "no PATH: the claude on it cannot be asked"
    else:
        done = run(["claude", "--version"], environ=environ,
                   timeout=CHILD_TIMEOUT)
        if done.reason == "":
            first = done.out.strip().split(" ")[0] if done.out.strip() else ""
            path_version = _version_in(first)
        elif done.reason == "timeout":
            reason = "claude --version did not answer inside 10 s"
        else:
            reason = "claude is not on PATH"
    out["path_version"] = path_version
    if session:
        out["version"] = session
        out["source"] = "session"
        if path_version and path_version != session:
            out["reason"] = f"claude --version says {path_version}, the session's is {session}"
        return out
    if path_version:
        out["version"] = path_version
        out["source"] = "path"
        return out
    out["reason"] = reason or "no version anywhere: neither the session nor claude --version"
    return out


def probe_write(directory) -> str:
    """A write probe (5.2): ``""`` when ``directory`` takes a write, else the
    error text. Creates the directory when absent, sweeps leftovers of the
    probe pattern whose pid is dead and that hold their own name, writes a
    ``.vsdd-doctor-<pid>-<8 hex>.tmp`` file holding its own name, and unlinks
    it again — tolerating another process's sweep of this one's file
    (WR-doctor-10: concurrent probes answer no fault). A file that holds
    anything else is somebody else's and stays (5.3)."""
    path = Path(directory)
    try:
        path.mkdir(parents=True, exist_ok=True)
        _sweep_leftovers(path)
        target = path / f".vsdd-doctor-{os.getpid()}-{secrets.token_hex(4)}.tmp"
        with open(target, "x", encoding="utf-8") as handle:
            handle.write(f"{_PROBE_MARK} {target.name}\n")
        try:
            target.unlink()
        except FileNotFoundError:
            pass  # another concurrent probe's sweep took it: the write proved
    except OSError as exc:
        return f"{exc.__class__.__name__}: {exc}"
    return ""


def _sweep_leftovers(directory: Path) -> None:
    """Leftover probe files whose pid is dead and that hold their own name
    go; a live process's probe file is that process's, and anything else
    there was not this tool's to remove (5.2, WR-doctor-10)."""
    for leftover in directory.glob(".vsdd-doctor-*-*.tmp"):
        try:
            if pid_alive(probe_pid_of(leftover.name)):
                continue
            mark = f"{_PROBE_MARK} {leftover.name}"
            if leftover.read_text(encoding="utf-8").startswith(mark):
                leftover.unlink()
        except OSError:
            continue


def probe_pid_of(name: str) -> int:
    """The pid in a ``.vsdd-doctor-<pid>-<hex>.tmp`` name; 0 when the name
    does not carry one."""
    parts = name.split("-")
    if len(parts) > 2 and parts[-2].isdigit():
        return int(parts[-2])
    return 0


def shim_pid_of(name: str) -> int:
    """The pid in a ``.vsdd-<pid>.tmp`` name beside the shim; 0 when the
    name carries none (one pid name-parser a format, both here beside the
    one ``pid_alive`` — WR-doctor-C1-4)."""
    digits = name[len(".vsdd-"):-len(".tmp")] if name.startswith(".vsdd-") else ""
    return int(digits) if digits.isdigit() else 0


def proc_state(pid: int) -> str | None:
    """The state character of ``/proc/<pid>/stat``: ``R``, ``S``, ``Z`` ...
    ``None`` where /proc is absent (macOS) or the process vanished under the
    read: the caller's probe answer stands (ORCH-214)."""
    try:
        with open(f"/proc/{pid}/stat", "rb") as handle:
            data = handle.read()
    except OSError:
        return None
    fields = data.rpartition(b")")[2].split()
    try:
        return fields[0].decode("ascii")
    except (IndexError, UnicodeDecodeError):
        return None


def group_has_live_member(pgid: int) -> bool:
    """True when a member of the process group ``pgid`` reads as anything
    but a zombie: the group is live when one member is (ORCH-214). A group
    whose every member is a zombie -- an ended orphan that no PID 1 reaps --
    is not a running product. Without /proc (macOS) the caller's probe
    answer stands and this is ``True``."""
    try:
        entries = os.listdir("/proc")
    except OSError:
        return True
    for entry in entries:
        if not entry.isdigit():
            continue
        try:
            with open(f"/proc/{entry}/stat", "rb") as handle:
                data = handle.read()
        except OSError:
            continue  # gone under the walk: the members read decide
        fields = data.rpartition(b")")[2].split()
        try:
            member = int(fields[2]) == pgid
        except (IndexError, ValueError):
            continue
        if member and fields[0] != b"Z":
            return True
    return False


def pid_alive(pid: int) -> bool:
    """True when a process holds ``pid`` and is no zombie (0 is no pid and
    answers false).

    The probe first: a zombie answers ``os.kill(pid, 0)`` like a live
    process, so where /proc tells the state the zombie is declined
    (ORCH-214) -- in a container whose PID 1 reaps nothing an orphan that
    has ended stays a zombie, and a shim or a probe read from one would
    never end. Without /proc (macOS) the probe's own answer stands."""
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True  # someone else's live process
    except OSError:
        return False
    return proc_state(pid) != "Z"


def report_names_files(cases, tests_files) -> bool:
    """D7's question: does the report name the file of its failures? True
    when one case carries a ``file`` attribute, or
    ``junit.file_from_classname`` finds its file among ``tests_files``."""
    from ..gates.junit import file_from_classname

    for case in cases:
        if getattr(case, "file_attr", ""):
            return True
        classname = getattr(case, "classname", "")
        if classname and file_from_classname(classname, tests_files):
            return True
    return False
