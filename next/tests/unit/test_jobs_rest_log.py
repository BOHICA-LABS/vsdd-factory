"""The log cap (plan jobs-rest.md D5, 7; records/job.md).

``cut_log`` is the one writer of the cap: in place, from a line start, under
a line naming the bytes dropped, never raising, and never losing the next
line an ``O_APPEND`` writer adds.
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from tests.unit import _jobs_rest
from vsdd.gates import env, jobs
from vsdd.gates.jobs import LOG_CAP, JobContext, cut_log, job_key, root_of, stop_products


def _line(number: int, width: int = 99) -> bytes:
    return f"line {number:0>5} ".ljust(width, ".").encode() + b"\n"
    # With the newline exactly 100 bytes.


@pytest.fixture
def log_path(tmp_path) -> Path:
    return tmp_path / "x.log"


def test_cut_examples(log_path: Path):
    """The sentence of records/job.md, one example at a time."""
    # Absent: 0.
    assert cut_log(log_path) == 0
    # Empty: 0.
    log_path.write_bytes(b"")
    assert cut_log(log_path) == 0
    # Exactly the cap: 0.
    log_path.write_bytes(b"z" * LOG_CAP)
    assert cut_log(log_path) == 0
    assert len(log_path.read_bytes()) == LOG_CAP
    # 2,622 lines of 100 bytes: one line dropped, 2,621 lines under the line.
    lines = [_line(n) for n in range(2622)]
    log_path.write_bytes(b"".join(lines))
    dropped = cut_log(log_path)
    assert dropped == 100, dropped
    data = log_path.read_bytes()
    header = b"# log cut: 100 bytes dropped\n"
    assert data.startswith(header)
    kept = data[len(header):]
    assert len(kept) == 2621 * 100
    assert kept.startswith(_line(1)), "the newest lines were not the ones kept"
    assert kept.endswith(lines[-1])

    # over=2*LOG_CAP: at it nothing, a byte more is cut to the cap.
    log_path.write_bytes(b"z" * (2 * LOG_CAP))
    assert cut_log(log_path, over=2 * LOG_CAP) == 0
    log_path.write_bytes(b"z" * (2 * LOG_CAP + 1))
    assert cut_log(log_path, over=2 * LOG_CAP) == LOG_CAP + 1
    data = log_path.read_bytes()
    assert data.startswith(b"# log cut: ")
    assert len(data.split(b"\n", 1)[1]) == LOG_CAP

    # A smaller cap: eleven lines of ten bytes, cap 100: one line dropped.
    small = log_path.parent / "small.log"
    small.write_bytes(b"".join(f"0123456{i:02d}".encode() + b"\n" for i in range(11)))
    assert cut_log(small, cap=100) == 10
    body = small.read_bytes().split(b"\n", 1)[1]
    assert len(body) == 100

    # No newline at all: the last cap bytes, as they are.
    small.write_bytes(b"n" * 300)
    assert cut_log(small, cap=100) == 200
    assert small.read_bytes().startswith(b"# log cut: 200 bytes dropped\n")


def test_cut_never_raises(log_path: Path):
    """A log that is absent, a directory, or unreadable: 0, and unchanged."""
    assert cut_log(log_path) == 0
    directory = log_path.parent / "as-dir.log"
    directory.mkdir()
    assert cut_log(directory) == 0
    assert directory.is_dir()
    unreadable = log_path.parent / "quiet.log"
    unreadable.write_bytes(b"z" * (LOG_CAP + 5))
    unreadable.chmod(0o000)
    try:
        assert cut_log(unreadable) == 0
        assert os.stat(unreadable).st_size == LOG_CAP + 5  # unchanged
    finally:
        unreadable.chmod(0o644)


def test_foreign_file(root, tmp_path):
    """``prune`` cuts only the store's own ``<key>.log`` files: a neighbour's
    ``notes.log`` is never globbed (5.3)."""
    store = root_of(root) / ".factory" / "local" / "jobs"
    store.mkdir(parents=True, exist_ok=True)
    notes = store / "notes.log"
    notes.write_bytes(b"w" * (LOG_CAP + 10))
    jobs.prune(root)
    assert len(notes.read_bytes()) == LOG_CAP + 10, "a foreign log was cut"


def test_product_log(root, tmp_path):
    """A live product's log past twice the cap is cut by ``prune``, and the
    product's next line lands after the cut (D5)."""
    project = _jobs_rest.project(tmp_path / "prod", RUN)
    try:
        output, code = env.start(project, "demo-1", _jobs_rest.caller("sess-1", "agent-1"))
        assert code == 0, output
        key = job_key("env", "demo-1", "")
        log = root_of(project) / ".factory" / "local" / "jobs" / f"{key}.log"
        with open(log, "ab") as handle:
            handle.write(b"p" * (2 * LOG_CAP + 7))
        cut = jobs.prune(project)
        assert cut == []  # a live product is not removed
        data = log.read_bytes()
        assert data.startswith(b"# log cut:")
        assert len(data) <= LOG_CAP + 64, len(data)
        # The next line the product writes lands after the cut, not inside it.
        tail = b"the line after the cut\n"
        with open(log, "ab") as handle:
            handle.write(tail)
        assert log.read_bytes().endswith(tail)
    finally:
        stop_products(project, grace=1.5)


def test_append_survives(root, tmp_path):
    """A writer holding the log open in append mode writes after the cut at
    the new end (fact 2): the cut is never a rename."""
    appender_log = tmp_path / "appended.log"
    appender_log.write_bytes(b"")
    writer = subprocess.Popen(
        [
            sys.executable,
            "-c",
            "import os, time, sys\n"
            "fd = os.open(sys.argv[1], os.O_WRONLY | os.O_CREAT | os.O_APPEND)\n"
            "for _ in range(400):\n"
            "    os.write(fd, b'appended line\\n')\n"
            "    time.sleep(0.05)",
            str(appender_log),
        ],
        start_new_session=True,
    )
    try:
        _jobs_rest.wait_until(lambda: appender_log.stat().st_size > 50)
        appender_log.write_bytes(b"x" * (LOG_CAP + 3))  # the same trick truncate plays
        dropped = cut_log(appender_log)
        assert dropped > 0
        size_after_cut = appender_log.stat().st_size
        time.sleep(0.3)
        assert appender_log.stat().st_size > size_after_cut, (
            "the append writer's next lines were lost: the cut was not in place"
        )
        assert appender_log.read_bytes().startswith(b"# log cut:")
    finally:
        writer.kill()


RUN = "echo {port} > started.txt; echo $VSDD_PORT >> started.txt; sleep 30"


@pytest.fixture
def root(tmp_path):
    return _jobs_rest.project(tmp_path, RUN)


def test_job_end(root, tmp_path):
    """Row 5 and D5: a job whose command prints a megabyte is served, and its
    log ends at most ``LOG_CAP`` + 64 bytes - the header line among them -
    with the newest lines the last of them. A megabyte is past twice the cap,
    so the context's own poll cut could alone bring this log down; the leg
    that isolates the worker's end-of-job cut is
    ``test_job_end_cut_between_the_caps`` (WR-jobs-rest-C1-2)."""
    sp = _spec(
        root,
        command="megabyte-job",
        work="vsdd.gates.jobs:run_shell",
        args={
            "command": 'python3 -c "import sys;'
            " sys.stdout.write(''.join(f'line {i:06d} others\\n' for i in range(100000)))\"",
            "cwd": str(root),
        },
    )
    key = jobs.job_key(sp.command, sp.subject, sp.commit)
    log = root_of(root) / ".factory" / "local" / "jobs" / f"{key}.log"

    outcome = jobs.attach(root, sp, wait=60, retry="retry")
    assert outcome.pending is False and outcome.output["ok"] is True
    data = log.read_bytes()
    assert len(data) <= LOG_CAP + 64, len(data)
    assert b"# log cut:" in data
    # Newest kept: the last numbered line survives, the oldest does not.
    assert b"line 099999" in data, "the newest line was not kept"
    assert b"line 000000 others" not in data, "the oldest line was kept over a newer one"


def test_job_end_cut_between_the_caps(root, tmp_path):
    """The worker's end-of-job cut also catches what the context's own cut
    misses: a log between ``LOG_CAP`` and twice it is under the poll cut's
    ``over=2 * cap``, so with ``worker_main``'s ``cut_log`` removed the log
    stays oversized and this test fails (WR-jobs-rest-C1-2)."""
    sp = _spec(
        root,
        command="midband-job",
        work="vsdd.gates.jobs:run_shell",
        args={
            "command": 'python3 -c "import sys;'
            " sys.stdout.write(''.join(('line %06d ' % i).ljust(99, '.') + chr(10)"
            " for i in range(4000)))\"",  # 4000 lines of 100 bytes: 400,000
            "cwd": str(root),
        },
    )
    key = jobs.job_key(sp.command, sp.subject, sp.commit)
    log = root_of(root) / ".factory" / "local" / "jobs" / f"{key}.log"

    outcome = jobs.attach(root, sp, wait=60, retry="retry")
    assert outcome.pending is False and outcome.output["ok"] is True
    data = log.read_bytes()
    assert LOG_CAP < 400_000 < 2 * LOG_CAP  # the band only the end cut trims
    assert len(data) <= LOG_CAP + 64, len(data)
    assert b"# log cut:" in data
    # Newest kept: the last numbered line survives, the oldest does not.
    assert b"line 003999 ." in data, "the newest line was not kept"
    assert b"line 000000 ." not in data, "the oldest line was kept over a newer one"


def test_cut_carries_the_previous_count(log_path: Path):
    """A twice-cut log's header names the sum of both cuts' bytes
    (WR-jobs-rest-9), not the last cut's alone."""
    lines = [_line(n) for n in range(3000)]  # 300,000 bytes
    log_path.write_bytes(b"".join(lines))
    first = cut_log(log_path)
    assert first > 0
    data = log_path.read_bytes()
    header, _, _ = data.partition(b"\n")
    assert int(header.removeprefix(b"# log cut: ").removesuffix(b" bytes dropped")) == first
    # More than another cap lands, and the second cut's header carries the
    # first cut's count forward: the header says this cut's own drop plus
    # every byte the first cut dropped, not this cut's alone.
    with open(log_path, "ab") as handle:
        handle.write(b"a" * (2 * LOG_CAP))
    size_before = log_path.stat().st_size
    second = cut_log(log_path)
    assert second > 0
    data = log_path.read_bytes()
    header, _, body = data.partition(b"\n")
    total = int(header.removeprefix(b"# log cut: ").removesuffix(b" bytes dropped"))
    assert total == first + (size_before - len(body)), (
        f"the twice-cut header said {total} instead of the sum {first + size_before - len(body)}"
    )
    assert total > size_before - len(body), "the header carried no count forward"
    assert len(data) <= LOG_CAP + 64, len(data)


def _spec(root, **kwargs):
    from vsdd.gates.jobs import JobSpec

    kwargs.setdefault("command", "gate red")
    kwargs.setdefault("subject", "S-9.01")
    kwargs.setdefault("args", {"command": "echo ok", "cwd": str(root)})
    kwargs.setdefault("work", "vsdd.gates.jobs:run_shell")
    return JobSpec(commit="", error_shape={}, **kwargs)


def test_context_cut(root, tmp_path):
    """``JobContext.run`` with ``log_cap`` cuts the job log in its poll and at
    the command's end; without it the log is never cut (3.2)."""
    noisy = "python3 -c \"print('n' * 10240)\""
    log = tmp_path / "job.log"
    log.write_bytes(b"")
    ctx = JobContext(
        root=root,
        key="ctxkey",
        args={},
        config=None,
        log=log,
        deadline=time.monotonic() + 30,
        guard={"pgid": None},
        log_cap=1000,
    )
    result = ctx.run(noisy, cwd=root)
    assert result.returncode == 0
    data = log.read_bytes()
    assert len(data) < 3000, len(data)
    assert data.startswith(b"# log cut:")
    assert b"# exit 0" in data

    plain = tmp_path / "plain.log"
    plain.write_bytes(b"")
    uncapped = JobContext(
        root=root,
        key="ctxkey2",
        args={},
        config=None,
        log=plain,
        deadline=time.monotonic() + 30,
        guard={"pgid": None},
    )
    # The break "log_cap defaulting": a context built without the cap carries
    # no cap at all, so a plain job's log is never cut (WR-jobs-rest-8).
    assert uncapped._log_cap is None, "log_cap defaulted to a cap"
    assert uncapped.run(noisy, cwd=root).returncode == 0
    assert len(plain.read_bytes()) > 10000, "a log was cut without a cap"
