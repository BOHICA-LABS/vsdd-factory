"""The hosted run's descriptor leak (ORCH-212): git 2.56.1 hands a receive
hook a descriptor above 2 that is the pushing client's standard error. The
outlast waiter runs detached in a session of its own, so a group kill
leaves it alive — holding the client's pipe unless it closes every
inherited descriptor above 2 first; the harness then waits for ever on a
pipe only the waiter holds (the macOS legs' ``not_reaped``). Here the hook
runs for ``post`` under an armed ``outlast`` with an extra pipe handed down
above 2, its group is killed, and the pipe's read end must see
end-of-file inside a bound while the waiter lives. Runs without the new
git; the proof with git 2.56.1 in the real image is the orchestrating
session's."""

from __future__ import annotations

import fcntl
import os
import select
import signal
import subprocess
import sys
import time
from pathlib import Path

from tests.team.harness import pid_live

HOOK = Path(__file__).resolve().parent / "bin" / "receive-hook"
LINE = "0000000000000000000000000000000000000000 0123456789012345678901234567890123456789 refs/heads/main\n"
EOF_BOUND = 10.0
MARKER_BOUND = 10.0


def test_waiter_holds_no_client_pipe(tmp_path: Path):
    """The hook's detached waiter closes every descriptor above 2: after
    the hook's group is killed, the handed-down pipe's read end reaches
    end-of-file inside the bound while the waiter itself is still alive,
    named by its marker under waiting/."""
    ctl = tmp_path / "ctl"
    phase = ctl / "post"
    phase.mkdir(parents=True)
    (ctl / ".team-harness").write_text("descriptor-test\n", encoding="utf-8")
    (phase / "rule").write_text("outlast *\n", encoding="utf-8")

    read_end, write_end = os.pipe()
    # the pipe's write end handed down above 2, as git 2.56.1 hands the
    # client's standard error down as descriptor 5
    target = _free_fd_from(5)
    os.dup2(write_end, target)
    try:
        proc = subprocess.Popen(
            ["sh", str(HOOK), "post", str(ctl)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, env=_hook_env(),
            pass_fds=(target,), start_new_session=True,
        )
    finally:
        # the copies of the write end that are the test's own go; the child
        # holds what it was handed
        os.close(write_end)
        os.close(target)
    try:
        proc.stdin.write(LINE.encode("utf-8"))
        proc.stdin.close()
        # Python 3.11 and 3.12 flush the closed stdin in communicate
        proc.stdin = None

        waiter = _waiter_pid(phase, proc)
        # the hook's group dies; the waiter has a session of its own
        os.killpg(proc.pid, signal.SIGKILL)
        assert _reaches_end_of_file(read_end), (
            "the killed group's pipe never closed: the waiter holds a "
            "descriptor of the client's"
        )
        assert pid_live(waiter), "the waiter did not outlive the killed group"
    finally:
        (phase / "release").touch()
        _leave(proc)
        try:
            os.close(read_end)
        except OSError:
            pass


def _free_fd_from(start: int) -> int:
    """The first descriptor from ``start`` that is free, that dup2 may take
    without clobbering one the runner holds."""
    target = start
    while True:
        try:
            fcntl.fcntl(target, fcntl.F_GETFD)
        except OSError:
            return target
        target += 1


def _hook_env() -> dict:
    return {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "LC_ALL": "C",
        "TEAM_HOOK_PYTHON": sys.executable,
        "TEAM_HOLD_BOUND": "30",
    }


def _waiter_pid(phase: Path, proc: subprocess.Popen) -> int:
    """The pid of the detached waiter, from its marker under waiting/."""
    marker_dir = phase / "waiting"
    end = time.monotonic() + MARKER_BOUND
    names: "list[int]" = []
    while time.monotonic() < end:
        if marker_dir.is_dir():
            names = sorted(int(one.name) for one in marker_dir.iterdir()
                           if one.name.isdigit())
            if names:
                return names[0]
        time.sleep(0.05)
    try:
        out, err = proc.communicate(timeout=10)
        text = err.decode("utf-8", "replace")
    except (subprocess.TimeoutExpired, ValueError):
        text = "<the hook would not answer>"
    raise AssertionError(f"the outlast hook wrote no waiting marker: {text}")


def _reaches_end_of_file(read_end: int) -> bool:
    """Whether the read end ends inside the bound — a poll for the event,
    never one read nor a blind sleep."""
    end = time.monotonic() + EOF_BOUND
    while time.monotonic() < end:
        ready, _, _ = select.select([read_end], [], [], 0.1)
        if ready and os.read(read_end, 4096) == b"":
            return True
    return False


def _leave(proc: subprocess.Popen) -> None:
    """The waiter is released by the rule's release file; the reap is
    bounded, as the harness's own waits are."""
    try:
        proc.communicate(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.communicate(timeout=10)
