"""co-final-product-76's round: every parser fault of a store record — an
integer past the digit limit, a nesting past the parser's depth, a path that
is no regular file — answers as the corrupt record that names its path, in
the store and through a real command that reads one (the riders
fix-descoped-contract-readers-r2-C1-2 and fix-red-gate-packet-words-C1-4)."""

from __future__ import annotations

import errno
import fcntl
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from tests.tool_path import with_uv
from vsdd.state.store import StoreCorrupt, read_record

from .state_fixtures import make_project

_BIN_VSDD = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "bin" / "vsdd"
_PLUGIN_PY = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "py"

_READ_ONE = (
    "import sys\n"
    "from vsdd.state.store import read_record\n"
    "try:\n"
    "    record = read_record(sys.argv[1], 'closure-record')\n"
    "except Exception as exc:\n"
    "    print(repr(exc))\n"
    "else:\n"
    "    print(record)\n"
)


def test_integer_past_the_digit_limit_names_the_path(tmp_path):
    """A 5,000-digit integer is a plain ValueError of json.loads, not a
    JSONDecodeError; read_record turns it into the corrupt record that
    names its path (fix-descoped-contract-readers-r2-C1-2)."""
    path = tmp_path / "closure.json"
    path.write_text("1" * 5000, encoding="utf-8")
    with pytest.raises(StoreCorrupt) as exc:
        read_record(path, "closure-record")
    assert exc.value.code == "corrupt"
    assert str(path) in str(exc.value)
    assert "does not parse" in str(exc.value)


def test_nesting_past_the_parsers_depth_names_the_path(tmp_path):
    """A nesting the parser's stack cannot take raises out of json.loads as
    RecursionError and answers as the corrupt record that names its path
    (fix-red-gate-packet-words-C1-4). 200,000 levels trip Python 3.11, the
    floor, and the runtimes after it (measured 2026-12-06, Python 3.14.10:
    RecursionError; see the round's report for the seconds it takes). The
    nested text is built as a string, never as an object."""
    path = tmp_path / "closure.json"
    path.write_text("[" * 200_000 + "]" * 200_000, encoding="utf-8")
    with pytest.raises(StoreCorrupt) as exc:
        read_record(path, "closure-record")
    assert exc.value.code == "corrupt"
    assert str(path) in str(exc.value)
    assert "does not parse" in str(exc.value)


def test_folder_and_fifo_are_refused_not_read(tmp_path):
    """A path that is no regular file is refused as the corrupt record that
    names its path, before its read can block
    (fix-descoped-contract-readers-r2-C1-2). The FIFO leg is played in a
    child process with a timeout: on the base the open of a FIFO blocks
    until a writer comes, so the child would never answer."""
    directory = tmp_path / "closing-dir"
    directory.mkdir()
    began = time.monotonic()
    with pytest.raises(StoreCorrupt) as exc:
        read_record(directory, "closure-record")
    # nothing that is no regular file is ever waited for (ORCH-940):
    # the folder is refused in under a second, with no wait
    assert time.monotonic() - began < 1.0
    assert exc.value.code == "corrupt"
    assert str(directory) in str(exc.value)
    assert "not a regular file" in str(exc.value)

    fifo = tmp_path / "reports.pipe"
    os.mkfifo(fifo)
    began = time.monotonic()
    child = subprocess.run(
        [sys.executable, "-B", "-c", _READ_ONE, str(fifo)],
        capture_output=True,
        text=True,
        timeout=60,
        env={
            "PYTHONPATH": str(_PLUGIN_PY),
            "PYTHONDONTWRITEBYTECODE": "1",
            "PATH": "/usr/bin:/bin",
            "HOME": str(tmp_path),
        },
    )
    # and the FIFO with it: refused in under a second, no wait, the
    # child answering inside the second (ORCH-940)
    assert time.monotonic() - began < 1.0, child.stdout
    assert child.returncode == 0, child.stderr
    assert "not a regular file" in child.stdout
    assert str(fifo) in child.stdout


def _status(project: Path, home: Path) -> subprocess.CompletedProcess:
    """The real ``vsdd status`` of the tree's own launcher over the scratch
    project, under a PATH of system tools plus uv, with the caller's key."""
    return subprocess.run(
        [_BIN_VSDD, "-C", str(project), "status"],
        capture_output=True,
        text=True,
        timeout=120,
        env={
            "HOME": str(home),
            "PATH": with_uv("/usr/bin:/bin"),
            "TERM": "dumb",
            "VSDD_CALLER": "implementer",
            "PYTHONDONTWRITEBYTECODE": "1",
        },
    )


@pytest.mark.parametrize(
    "payload",
    [
        pytest.param("1" * 5000, id="integer-past-the-digit-limit"),
        pytest.param("[" * 200_000 + "]" * 200_000, id="nesting-past-the-parser-depth"),
    ],
)
def test_status_names_the_record_it_cannot_compute(tmp_path, payload):
    """``vsdd status`` on a project whose cycle record does not parse
    answers exit 0 with its section_failed problem, and now names the
    record's path (the riders of co-final-product-76). On the base the
    sentence carries only the bare ValueError or RecursionError text, and
    the person is left without the file that holds the fault."""
    project = make_project(tmp_path)
    record = project / ".factory" / "cycles" / "product-1" / "cycle.json"
    original = record.read_text(encoding="utf-8")
    record.write_text(payload, encoding="utf-8")
    done = _status(project, tmp_path)
    record.write_text(original, encoding="utf-8")

    assert done.returncode == 0
    out = done.stdout + done.stderr
    assert "could not be computed" in out
    assert str(record) in out
    assert "does not parse" in out


# --------------------------------------------------- the lease (ORCH-940) ---


_LEASE_HOLDER = (
    "import fcntl, os, signal, sys, time\n"
    "path, delay, ready = sys.argv[1], float(sys.argv[2]), sys.argv[3]\n"
    "fd = os.open(path, os.O_RDWR)\n"
    "asked = []\n"
    "def on_sigio(*_):\n"
    "    asked.append(time.monotonic())\n"
    "signal.signal(signal.SIGIO, on_sigio)\n"
    "fcntl.fcntl(fd, fcntl.F_SETLEASE, fcntl.F_WRLCK)\n"
    "open(ready, 'w').write('1')\n"
    "end = time.monotonic() + 18.0\n"
    "while time.monotonic() < end:\n"
    "    time.sleep(0.05)\n"
    "    if asked and time.monotonic() - asked[0] >= delay:\n"
    "        fcntl.fcntl(fd, fcntl.F_SETLEASE, fcntl.F_UNLCK)\n"
    "        break\n"
    "os.close(fd)\n"
)

_LEASE_ENV = {
    "PATH": "/usr/bin:/bin",
    "PYTHONDONTWRITEBYTECODE": "1",
}


def _lease_unsupported(where: Path) -> str | None:
    """Why no write lease can be taken at ``where`` — the fcntl's own
    error where the kernel or the file system gives none, a platform
    whose ordinary open breaks no lease, an interpreter without
    F_SETLEASE — else ``None`` (co-final-product-76-r2-C1-2)."""
    if sys.platform != "linux":
        return (
            "the lease world measured is Linux's: on "
            f"{sys.platform} an ordinary process's open does not break a lease"
        )
    if not hasattr(fcntl, "F_SETLEASE"):
        return "the fcntl of this interpreter gives no F_SETLEASE"
    probe = where / "lease-probe.json"
    probe.write_text("{}", encoding="utf-8")
    fd = os.open(probe, os.O_RDWR)
    try:
        try:
            fcntl.fcntl(fd, fcntl.F_SETLEASE, fcntl.F_WRLCK)
        except OSError as exc:
            return f"the kernel or the file system gives no write lease: {exc}"
        fcntl.fcntl(fd, fcntl.F_SETLEASE, fcntl.F_UNLCK)
    finally:
        os.close(fd)
    return None


def _holder_holding(path: Path, delay: float, work: Path) -> subprocess.Popen:
    """A child that holds a write lease on ``path`` and gives it up
    ``delay`` seconds after the kernel asks, bounded at twenty seconds."""
    ready = work / "lease-ready"
    if ready.exists():
        ready.unlink()
    holder = subprocess.Popen(
        [sys.executable, "-B", "-c", _LEASE_HOLDER, str(path), str(delay), str(ready)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        env=dict(_LEASE_ENV, HOME=str(work)),
    )
    deadline = time.monotonic() + 20.0
    while not ready.exists() and time.monotonic() < deadline:
        time.sleep(0.02)
    if not ready.exists():
        holder.kill()
        holder.wait()
        pytest.fail("the holder child never took its lease")
    return holder


def _stop(holder: subprocess.Popen) -> None:
    if holder.poll() is None:
        holder.kill()
    holder.wait()


def test_record_under_another_processs_write_lease_reads_to_its_value(tmp_path):
    """A readable, regular record on which another process holds a write
    lease (fcntl F_SETLEASE: what a file server takes for a client's
    oplock or delegation) is waited for, not answered as corrupt: the
    reader tries its non-blocking open again until the holder gives the
    lease up, and the record then reads to its value (ORCH-940).  Skipped
    where the kernel or the file system gives no lease."""
    reason = _lease_unsupported(tmp_path)
    if reason:
        pytest.skip(reason)
    path = tmp_path / "leased.json"
    path.write_text('{"a": 1}', encoding="utf-8")
    holder = _holder_holding(path, 0.5, tmp_path)
    try:
        began = time.monotonic()
        assert read_record(path) == {"a": 1}
        took = time.monotonic() - began
    finally:
        _stop(holder)
    assert took >= 0.4, f"answered after {took:.2f}s: the lease was not waited for"


def test_a_regular_file_is_read_through_a_blocking_descriptor(tmp_path, monkeypatch):
    """Once the descriptor is known to be a regular file's it is put back
    into the blocking state before the read, so a record's read is the
    base's read on every file system (ORCH-940): a spy on os.fdopen reads
    the descriptor's flags."""
    path = tmp_path / "record.json"
    path.write_text('{"a": 1}', encoding="utf-8")
    seen = []
    real_fdopen = os.fdopen

    def spy(fd, *args, **kwargs):
        seen.append(bool(fcntl.fcntl(fd, fcntl.F_GETFL) & os.O_NONBLOCK))
        return real_fdopen(fd, *args, **kwargs)
    monkeypatch.setattr(os, "fdopen", spy)
    assert read_record(path) == {"a": 1}
    assert seen == [False]


def _descriptor_count() -> int:
    base = Path("/proc/self/fd")
    if not base.is_dir():
        base = Path("/dev/fd")
    return len(os.listdir(base))


def test_no_descriptor_leaks_across_a_thousand_reads_of_each_kind(tmp_path):
    """The count of the process's open descriptors is equal before and
    after a thousand reads of each kind — a regular file, a missing one,
    a folder, a FIFO, a link loop, a file of mode 000, an empty file, a
    file that fails its schema — with the lease's world read once inside
    the count, its every read costing the holder's half second (ORCH-940)."""
    kinds = {}
    path = tmp_path / "regular.json"
    path.write_text('{"a": 1}', encoding="utf-8")
    kinds["regular"] = path
    kinds["missing"] = tmp_path / "missing.json"
    path = tmp_path / "folder"
    path.mkdir()
    kinds["folder"] = path
    path = tmp_path / "queue.pipe"
    os.mkfifo(path)
    kinds["fifo"] = path
    path = tmp_path / "loop"
    os.symlink(path, path)
    kinds["loop"] = path
    path = tmp_path / "closed.json"
    path.write_text("{}", encoding="utf-8")
    os.chmod(path, 0)
    kinds["mode000"] = path
    path = tmp_path / "empty.json"
    path.write_text("", encoding="utf-8")
    kinds["empty"] = path
    path = tmp_path / "wrong.json"
    path.write_text('{"a": 1}', encoding="utf-8")
    kinds["schema"] = path
    leased = tmp_path / "leased.json"
    leased.write_text('{"a": 1}', encoding="utf-8")

    before = _descriptor_count()
    for name, path in kinds.items():
        schema = "closure-record" if name == "schema" else None
        for _ in range(1000):
            try:
                read_record(path, schema)
            except StoreCorrupt:
                pass
    reason = _lease_unsupported(tmp_path)
    if not reason:
        holder = _holder_holding(leased, 0.5, tmp_path)
        try:
            assert read_record(leased) == {"a": 1}
        finally:
            _stop(holder)
    after = _descriptor_count()
    assert before == after, f"{before} descriptors open before, {after} after"


def test_every_open_of_the_lease_wait_is_non_blocking(tmp_path, monkeypatch):
    """Every open of the wait for a lease is non-blocking, the refused
    first open and the retried ones alike (ORCH-940;
    co-final-product-76-r2-C1-1): a spy on os.open refuses the first two
    opens of the record with EAGAIN and records every call's flags."""
    path = tmp_path / "leased.json"
    path.write_text('{"a": 1}', encoding="utf-8")
    real_open = os.open
    flags_seen = []

    def spy(opened, flags, *args, **kwargs):
        flags_seen.append(flags)
        if len(flags_seen) <= 2:
            raise BlockingIOError(errno.EAGAIN, os.strerror(errno.EAGAIN))
        return real_open(opened, flags, *args, **kwargs)

    monkeypatch.setattr(os, "open", spy)
    assert read_record(path) == {"a": 1}
    assert len(flags_seen) >= 3
    assert all(value & os.O_NONBLOCK for value in flags_seen)


def test_the_lease_wait_paces_its_retried_opens(tmp_path, monkeypatch):
    """The wait for a lease is paced inside its loop (ORCH-940;
    co-final-product-76-r2-C2-2; ORCH-1056): a spy on os.open refuses
    the first eight opens of the record with EAGAIN, and the opens of
    the record and the sleeps are recorded in one list, in their
    order.  The order is the first refused open with no sleep behind
    it, then each refused open of the wait's loop with one sleep of a
    twentieth of a second behind it, then the open that is given: a
    sleep that stands anywhere but behind a refused open of the loop,
    or a loop that tries again with no sleep at any of its first
    seven retries (the refused opens less the first), gives another
    order; a loop that paces more retries than the test refuses is
    beyond what this count shows."""
    path = tmp_path / "leased.json"
    path.write_text('{"a": 1}', encoding="utf-8")
    real_open = os.open
    events = []
    refused = 8

    def spy(opened, flags, *args, **kwargs):
        if os.fspath(opened) == os.fspath(path):
            events.append("open")
            if events.count("open") <= refused:
                raise BlockingIOError(errno.EAGAIN, os.strerror(errno.EAGAIN))
        return real_open(opened, flags, *args, **kwargs)

    monkeypatch.setattr(os, "open", spy)
    monkeypatch.setattr(time, "sleep", events.append)
    assert read_record(path) == {"a": 1}
    assert events == ["open"] + ["open", 0.05] * (refused - 1) + ["open"]


def test_what_is_no_regular_file_is_refused_at_its_first_refused_open(
        tmp_path, monkeypatch):
    """What is no regular file — a FIFO, a folder — is refused at its
    first refused open and never waited for (ORCH-940;
    co-final-product-76-r2-C1-1): the spy refuses the first open with
    EAGAIN and answers any second open itself, so a break into the wait
    fails at once and never waits.  A look at the path that itself fails
    is no regular file either: the same refusal, with the first open's
    error."""
    opens = []

    def spy(opened, flags, *args, **kwargs):
        opens.append(flags)
        if len(opens) > 1:
            raise AssertionError("the reader waited: a second open")
        raise BlockingIOError(errno.EAGAIN, os.strerror(errno.EAGAIN))

    monkeypatch.setattr(os, "open", spy)
    fifo = tmp_path / "queue.pipe"
    os.mkfifo(fifo)
    directory = tmp_path / "closing-dir"
    directory.mkdir()
    for stray in (fifo, directory):
        opens.clear()
        began = time.monotonic()
        with pytest.raises(StoreCorrupt) as exc:
            read_record(stray)
        assert time.monotonic() - began < 1.0, str(stray)
        assert opens == [os.O_RDONLY | os.O_NONBLOCK], str(stray)
        assert f"{stray}: cannot be read: [Errno {errno.EAGAIN}]" in str(exc.value), str(stray)

    # the stat leg: a look at the path that itself fails is refused at
    # once, with the first open's error, and no second open is made
    record = tmp_path / "record.json"
    record.write_text('{"a": 1}', encoding="utf-8")
    real_stat = os.stat

    def failing_look(looked, *args, **kwargs):
        if looked == record:
            raise PermissionError(errno.EACCES, os.strerror(errno.EACCES))
        return real_stat(looked, *args, **kwargs)

    monkeypatch.setattr(os, "stat", failing_look)
    opens.clear()
    began = time.monotonic()
    with pytest.raises(StoreCorrupt) as exc:
        read_record(record)
    assert time.monotonic() - began < 1.0
    assert opens == [os.O_RDONLY | os.O_NONBLOCK]
    assert f"{record}: cannot be read: [Errno {errno.EAGAIN}]" in str(exc.value)


def test_the_lease_probe_skips_where_fcntl_has_no_lease(tmp_path, monkeypatch):
    """The lease probe answers its reason, and never raises, where the
    interpreter's fcntl gives no F_SETLEASE, and where the platform is
    not Linux's — on XNU an ordinary process's open does not break a
    lease — so the lease tests skip with the reason on the hosted macOS
    legs (co-final-product-76-r2-C1-2)."""
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.delattr(fcntl, "F_SETLEASE", raising=False)
    first = _lease_unsupported(tmp_path)
    assert first
    assert "F_SETLEASE" in first

    monkeypatch.undo()
    monkeypatch.setattr(sys, "platform", "darwin")
    second = _lease_unsupported(tmp_path)
    assert second
    assert "darwin" in second


# ------------------------ the wait retries by the path (ORCH-1002) ---


@pytest.mark.parametrize(
    "leg, expected",
    [
        pytest.param("replace", {"a": 2}, id="replaced-record-reads-to-its-new-value"),
        pytest.param("remove", None, id="removed-record-answers-none"),
    ],
)
def test_while_the_lease_breaks_the_wait_retries_by_the_path(
        tmp_path, monkeypatch, leg, expected):
    """While another process's write lease on a record is breaking, the
    wait's open is tried again BY THE PATH, so the read answers what
    stands at the path when an open is given (ORCH-1002): a record
    replaced meanwhile reads to its new value, a record removed meanwhile
    answers None — the answer a read begun after the change gives, where
    the base's blocking open, once begun, read the file it had begun to
    open.  No real lease and no wait: the spy on os.open refuses the
    record's first open with EAGAIN and, just before it lets an open
    through, makes the leg's change at the path; time.sleep is stood in,
    so the test takes no time.  The counter sees the spy reached and one
    open given after the refusal — the retry the pin rests on."""
    path = tmp_path / "breaking.json"
    path.write_text('{"a": 1}', encoding="utf-8")
    real_open = os.open
    opened = []
    acted = []

    def spy(opened_path, flags, *args, **kwargs):
        if os.fspath(opened_path) != os.fspath(path):
            return real_open(opened_path, flags, *args, **kwargs)
        opened.append(os.fspath(opened_path))
        if len(opened) == 1:
            raise BlockingIOError(errno.EAGAIN, os.strerror(errno.EAGAIN))
        if not acted:
            acted.append(True)
            if leg == "replace":
                standing = tmp_path / "breaking-next.json"
                standing.write_text('{"a": 2}', encoding="utf-8")
                os.replace(standing, path)
            else:
                path.unlink()
        return real_open(opened_path, flags, *args, **kwargs)

    monkeypatch.setattr(os, "open", spy)
    monkeypatch.setattr(time, "sleep", lambda seconds: None)
    assert read_record(path) == expected
    assert len(opened) >= 2, (
        "the spy was not reached, or no open was given after the refusal"
    )


# ------------- the seats behind the open (ORCH-1057) -------------


@pytest.mark.parametrize("seat", ["fstat", "set_blocking", "read"])
def test_the_seats_behind_the_open_answer_the_refusal(tmp_path, monkeypatch, seat):
    """A fault of every seat of read_record's try behind its open — the
    look (os.fstat), the restoring of the blocking state
    (os.set_blocking) and the handle's read — is answered as the corrupt
    record that names the path, never as a bare OSError, and leaves the
    process's descriptors as it found them (ORCH-1057): errno EIO is
    planted for the record's own descriptor alone, at the one seat of
    the parameter, and read_record answers StoreCorrupt
    '<path>: cannot be read: [Errno 5] Input/output error' with the
    count of open descriptors the one before.  The open's own seat is
    held by the repaired test of co-final-product-49 and by the row
    co76-j1-read-fault-leaves-as-a-bare-oserror of the round's table;
    these seats behind the open are held by no other test.  The fifth
    seat, os.fdopen, is planted by none: a stand-in that raises before
    the real os.fdopen takes the descriptor leaves it open, while a
    real failure inside os.fdopen closes it (measured, the join
    repair's seats-head.txt of 2026-12-06); the read's fault therefore
    stands in the handle the real os.fdopen returns, which the with
    closes whatever its read answers."""
    path = tmp_path / "seated.json"
    path.write_text('{"a": 1}', encoding="utf-8")
    real_open = os.open
    real_fstat = os.fstat
    real_set_blocking = os.set_blocking
    real_fdopen = os.fdopen
    record_fds = []

    def opened(target, flags, *args, **kwargs):
        fd = real_open(target, flags, *args, **kwargs)
        if os.fspath(target) == os.fspath(path):
            record_fds.append(fd)
        return fd

    def is_record(fd):
        return record_fds and fd == record_fds[0]

    def looking(fd, *args, **kwargs):
        if seat == "fstat" and is_record(fd):
            raise OSError(errno.EIO, os.strerror(errno.EIO))
        return real_fstat(fd, *args, **kwargs)

    def blocking(fd, state, *args, **kwargs):
        if seat == "set_blocking" and is_record(fd):
            raise OSError(errno.EIO, os.strerror(errno.EIO))
        return real_set_blocking(fd, state, *args, **kwargs)

    def fdopening(fd, *args, **kwargs):
        handle = real_fdopen(fd, *args, **kwargs)
        if seat == "read" and is_record(fd):

            def faulty_read(*args, **kwargs):
                raise OSError(errno.EIO, os.strerror(errno.EIO))

            handle.read = faulty_read
        return handle

    monkeypatch.setattr(os, "open", opened)
    monkeypatch.setattr(os, "fstat", looking)
    monkeypatch.setattr(os, "set_blocking", blocking)
    monkeypatch.setattr(os, "fdopen", fdopening)
    before = _descriptor_count()
    with pytest.raises(StoreCorrupt) as exc:
        read_record(path)
    after = _descriptor_count()

    assert before == after, f"{before} descriptors open before, {after} after"
    assert exc.value.code == "corrupt"
    expected = f"{path}: cannot be read: [Errno {errno.EIO}] {os.strerror(errno.EIO)}"
    assert expected in str(exc.value), str(exc.value)
