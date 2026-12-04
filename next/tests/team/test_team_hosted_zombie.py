"""The hosted run's zombie read (ORCH-209): a departed process whose parent
died before it is a zombie in the job's container for the life of the
container, because its PID 1 (``tail -f /dev/null``) reaps no orphan — and
``kill(pid, 0)`` succeeds for one. One liveness reader of the harness reads
the state letter from /proc besides the probe; here the reader, the control
that would have read the zombie as live, and the hook's own ``alive`` are
measured on a zombie of the test's own. Skipped where /proc is absent
(macOS): there a real init reaps the orphan at once and the fact cannot be
watched."""

from __future__ import annotations

import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from tests.team.harness import _stat_state, pid_live

HOOK = Path(__file__).resolve().parent / "bin" / "receive-hook"

pytestmark = pytest.mark.skipif(
    not Path("/proc/self").exists(),
    reason="no /proc on this machine (macOS): a zombie cannot be watched here",
)


def _hook_alive_source() -> str:
    """The shipped hook's own ``alive``, read out of the file it stands in."""
    text = HOOK.read_text(encoding="utf-8")
    match = re.search(r"^alive\(\) \{\n.*?\n\}\n", text, re.M | re.S)
    assert match, "the hook holds no alive()"
    return match.group(0)


def _hook_alive(pid: int) -> bool:
    """The hook's ``alive`` on the pid, run in a fresh sh — the hook cannot
    be sourced whole, it would read the test's stdin."""
    done = subprocess.run(
        ["sh", "-c", _hook_alive_source() + f"\nif alive {pid}; then exit 0; fi\nexit 1\n"],
        capture_output=True, text=True, timeout=10,
    )
    return done.returncode == 0


def test_zombie_reads_gone():
    """A child that has exited and is not yet waited for is a zombie: the
    signal-zero probe still succeeds (the control that the plain reading
    was wrong), the reader says gone, and the hook's ``alive`` agrees; a
    live process reads live to both. The child is reaped at the end."""
    proc = subprocess.Popen([sys.executable, "-c", "pass"])
    try:
        # wait for the Z in /proc, never a sleep
        end = time.monotonic() + 10.0
        while _stat_state(proc.pid) != "Z" and time.monotonic() < end:
            time.sleep(0.05)
        assert _stat_state(proc.pid) == "Z", "the child never showed as a zombie"
        control = True
        try:
            os.kill(proc.pid, 0)
        except OSError:
            control = False
        assert control, "kill(pid, 0) no longer succeeds for a zombie"
        assert pid_live(proc.pid) is False, "the reader read a zombie as live"
        assert _hook_alive(proc.pid) is False, "the hook's alive read a zombie as live"
        assert pid_live(os.getpid()) is True, "the reader read a live process as gone"
        assert _hook_alive(os.getpid()) is True, "the hook's alive read a live process gone"
    finally:
        proc.wait(timeout=10)


def test_reader_reads_a_live_process_live():
    """A process still running reads live to the reader, its state letter
    read from /proc."""
    proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    try:
        end = time.monotonic() + 10.0
        while _stat_state(proc.pid) is None and time.monotonic() < end:
            time.sleep(0.05)
        state = _stat_state(proc.pid)
        assert state in ("R", "S", "D"), state
        assert pid_live(proc.pid) is True
    finally:
        proc.terminate()
        proc.wait(timeout=10)


# a stand-in sed, first on PATH: the hook's alive calls
# `sed -n '...' /proc/$1/stat` between its -r test and its state read, and
# the stand-in is what makes the departure between the two deterministic
# (the old comment's "cannot be broken on purpose" was false). The killing
# stand-in kills the pid its file argument names, waits bounded until the
# pid is gone -- so the death has landed before alive probes again -- then
# prints the can't-read line sed prints for a vanished file and exits 2.
_SED_KILLER = """\
#!/bin/sh
for arg in "$@"; do
  case "$arg" in
    /proc/*/stat)
      target=${arg#/proc/}
      target=${target%/stat}
      ;;
  esac
done
[ -n "$target" ] || exit 0
kill "$target" 2>/dev/null
tried=0
while kill -0 "$target" 2>/dev/null && [ "$tried" -lt 200 ]; do
  tried=$((tried + 1))
  sleep 0.05
done
echo "sed: can't read /proc/$target/stat: No such file or directory" >&2
exit 2
"""

# a silent stand-in sed: it prints nothing, so alive's state read comes up
# empty while the pid is alive, and the second probe must settle it live
_SED_QUIET = """\
#!/bin/sh
exit 0
"""


def test_alive_departed_between_reads(tmp_path: Path):
    """A pid that departs between the two reads of the hook's ``alive`` --
    the ``-r`` test saw /proc/PID/stat, the state read finds it gone --
    reads gone, with nothing on the hook's stderr; a live pid under a
    silent stand-in sed reads live, its stderr empty too. Skipped, by the
    module's own mark, where /proc is absent."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()

    def _alive_with(script: str, target: int) -> subprocess.CompletedProcess:
        standin = bin_dir / "sed"
        standin.write_text(script, encoding="utf-8")
        standin.chmod(0o755)
        env = {
            "PATH": f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}",
            "LC_ALL": "C",
        }
        return subprocess.run(
            ["sh", "-c", _hook_alive_source()
             + f"\nif alive {target}; then exit 0; fi\nexit 1\n"],
            env=env, capture_output=True, text=True, timeout=10,
        )

    departed = subprocess.Popen(["sleep", "30"])
    # a kill is reaped at once whatever PID 1 is: a thread of this process
    # waits for the child, as the job's container's PID 1 (tail) would not
    reaper = threading.Thread(target=departed.wait, daemon=True)
    reaper.start()
    try:
        done = _alive_with(_SED_KILLER, departed.pid)
        reaper.join(timeout=10)
        assert done.returncode == 1, (done.returncode, done.stdout, done.stderr)
        assert done.stderr == "", done.stderr
    finally:
        if departed.poll() is None:
            departed.terminate()
            departed.wait(timeout=10)

    live = subprocess.Popen(["sleep", "30"])
    try:
        done = _alive_with(_SED_QUIET, live.pid)
        assert done.returncode == 0, (done.returncode, done.stdout, done.stderr)
        assert done.stderr == "", done.stderr
    finally:
        live.terminate()
        live.wait(timeout=10)
