"""The kill at a deadline (plan jobs-rest.md D8, fact 5; finding ORCH-12).

At the deadline the group is TERM'd; the grace of five seconds runs with the
leader unreaped, so its id stays the group's; the KILL reaches the group in
every case, TERM-ignoring members included; only then is the leader reaped.
Where ``os.waitid`` cannot peek without reaping (macOS under Python 3.11 and
3.12), the grace runs in full.
"""

from __future__ import annotations

import os
import shlex
import time
from pathlib import Path

import pytest

from vsdd.gates.jobs import JobContext, JobTimeout

COMMAND = 'echo $$ > {pidfile}; (trap "" TERM; sh -c "sleep 20") & sleep 30'


def _context(tmp_path, seconds: float, log: Path) -> JobContext:
    return JobContext(
        root=tmp_path,
        key="killkey",
        args={},
        config=None,
        log=log,
        deadline=time.monotonic() + seconds,
        guard={"pgid": None},
    )


def test_term_ignored(tmp_path):
    """A TERM-ignoring member under a leader that dies of it: the cut leaves
    no process of the command's session (ORCH-12)."""
    pidfile = tmp_path / "leader.pid"
    log = tmp_path / "job.log"
    log.write_bytes(b"")
    ctx = _context(tmp_path, 1.0, log)
    began = time.monotonic()
    with pytest.raises(JobTimeout):
        ctx.run(COMMAND.format(pidfile=shlex.quote(str(pidfile))), cwd=tmp_path)
    assert time.monotonic() - began < 15.0
    leader = int(pidfile.read_text())
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        try:
            os.killpg(leader, 0)
        except OSError:
            return  # the whole group is gone
        time.sleep(0.1)
    raise AssertionError(f"the group of {leader} outlived the cut")


def test_grace_ends_early(tmp_path):
    """Where ``waitid`` can peek, a group dead of TERM ends the grace inside
    its five seconds (fact 5): the cut is reported well under 3 extra seconds."""
    if not hasattr(os, "waitid") or not hasattr(os, "WNOWAIT"):
        pytest.skip("os.waitid with WNOWAIT does not exist here")
    log = tmp_path / "job.log"
    log.write_bytes(b"")
    ctx = _context(tmp_path, 0.5, log)
    began = time.monotonic()
    with pytest.raises(JobTimeout):
        ctx.run("sleep 30", cwd=tmp_path)
    elapsed = time.monotonic() - began
    assert elapsed < 3.5, f"the grace did not end when the leader died of TERM: {elapsed:.1f}s"
