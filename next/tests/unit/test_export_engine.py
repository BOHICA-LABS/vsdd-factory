"""The engine runner's tests: the table of the plan's 5.2, the statuses of
3.3, the refusals of 5.1, the placements of 5.2 and the pins of 3.4.

The engine doubles come from ``test_export_support``; the clock is driven,
not waited on, except the tests that set a child of their own running — a
whole ``vsdd`` process, or a runner over the engine — each bounded by a
timeout of its own.
"""

from __future__ import annotations

import errno
import os
import re
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from .test_export_support import PLUGIN, doubles, launcher_env
from vsdd.cli import dispatch
from vsdd.cli.dispatch import Refuse
from vsdd.export import engine

# The way a child of this test reports the member of the group it made.
_RUNNER = r"""
import os, signal, subprocess, sys, time
state, pydir = sys.argv[1], sys.argv[2]
sys.path.insert(0, pydir)
from vsdd.export import engine

flag = os.path.join(state, "member.pid")
# The group's leader exits at once, leaving behind a member that ignores
# TERM: its trap first, then its own pid, then the sleep.
leader = subprocess.Popen(
    ["sh", "-c", 'sh -c \'trap "" TERM; echo $$ > "$FLAG"; exec sleep 300\' &'],
    start_new_session=True,
    env=dict(os.environ, FLAG=flag),
)
deadline = time.monotonic() + 10
while time.monotonic() < deadline and not os.path.exists(flag):
    time.sleep(0.05)
assert os.path.exists(flag), "the member never armed its trap"
time.sleep(0.5)  # the leader has exited; nothing has reaped it
engine.STOP_GRACE_SECONDS = 1.0
engine._RUNNING = leader
engine._stop_current(signal.SIGTERM, None)  # takes the signal itself at the end
"""

_RUNNER_RACE = r"""
import os, signal, subprocess, sys, time
from pathlib import Path
npx, pydir = sys.argv[1], sys.argv[2]
sys.path.insert(0, pydir)
from vsdd.export import engine

engine.STOP_GRACE_SECONDS = 1.0
engine._install_handlers()
state = Path(os.environ["DOUBLE_STATE"])
flag = state / "engine.pid"
real_popen = subprocess.Popen


class RacingPopen(real_popen):
    # The Popen of run_engine, wrapped: once the engine has forked and filed
    # its pid — its registration in run_engine still ahead of it — the runner
    # SIGTERMs its own process. The handler must park the signal, and
    # run_engine must deliver it after the registration, so the engine goes
    # with the process it was just starting for.
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline and not flag.exists():
            time.sleep(0.02)
        os.kill(os.getpid(), signal.SIGTERM)


subprocess.Popen = RacingPopen

# The stop of the delivered signal is recorded by the child itself: one line
# "pgid signal" per killpg, so the test can assert the SIGTERM to the
# engine's pid followed by the SIGKILL without leaning on the double's own
# trap having beaten a clock (widen-export-r3-C2-2).
sent_log = state / "signals"
real_killpg = os.killpg


def spying_killpg(pid, sig, *args):
    with open(sent_log, "a", encoding="utf-8") as handle:
        handle.write(f"{pid} {sig}\n")
    return real_killpg(pid, sig, *args)


os.killpg = spying_killpg

outfile = state / "race.pdf"
engine.run_engine(
    [npx, "--no", "--", "pin", "pdf", "x", str(outfile)],
    outfile=outfile,
    stdout_path=state / "race.out",
    stderr_path=state / "race.err",
    timeout=30,
)
"""

_FAILED_START = r"""
import errno, os, signal, subprocess, sys
from pathlib import Path
state, pydir = sys.argv[1], sys.argv[2]
sys.path.insert(0, pydir)
from vsdd.export import engine

engine._install_handlers()
state = Path(state)
real_popen = subprocess.Popen


class DyingStart(real_popen):
    # The Popen of run_engine, wrapped: as soon as the engine has forked —
    # its registration in run_engine still ahead of it — the runner SIGTERMs
    # its own process, and the start then fails with an OSError (ENOEXEC).
    # The parked signal must be taken on the way out: the child ends by
    # SIGTERM, never by the OSError (widen-export-r3-C2-1).
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        os.kill(os.getpid(), signal.SIGTERM)
        raise OSError(errno.ENOEXEC, "Exec format error")


subprocess.Popen = DyingStart
outfile = state / "failed.pdf"
try:
    engine.run_engine(
        [sys.executable, "-B", "-c", "pass"],
        outfile=outfile,
        stdout_path=state / "failed.out",
        stderr_path=state / "failed.err",
        timeout=30,
    )
except OSError as exc:
    # Reachable only when the parked signal was swallowed: the child then
    # exits 0, not by the signal.
    print(
        f"run_engine raised [{exc.errno}] {exc.strerror} "
        f"STARTING {engine._STARTING} PENDING {engine._PENDING}"
    )
"""

_AFTER_RUN = r"""
import os, signal, subprocess, sys
from pathlib import Path
npx, pydir = sys.argv[1], sys.argv[2]
sys.path.insert(0, pydir)
from vsdd.export import engine

engine._install_handlers()
state = Path(os.environ["DOUBLE_STATE"])
outfile = state / "after.pdf"
outcome = engine.run_engine(
    [npx, "--no", "--", "pin", "pdf", "x", str(outfile)],
    outfile=outfile,
    stdout_path=state / "after.out",
    stderr_path=state / "after.err",
    timeout=30,
)
assert outcome["rendered"] is True, outcome
# The run is over and the handlers are still installed — run_engine neither
# installs nor restores them: the signal is taken now, not parked.
os.kill(os.getpid(), signal.SIGTERM)
print(f"survived the SIGTERM STARTING {engine._STARTING} PENDING {engine._PENDING}")
"""


@pytest.fixture(params=[False, True], ids=["waitid", "no-waitid"])
def without_waitid(request, monkeypatch):
    """The stop's two shapes: ``os.waitid`` present, and absent — on a floor
    interpreter of macOS before 3.13 the attribute is absent really, and here
    its absence is simulated so the fallback of WR-export-C2-1 is exercised
    everywhere."""
    if request.param:
        monkeypatch.delattr(os, "waitid", raising=False)


# ---------------------------------------------------------------- helpers ---


class Driven:
    """A driven clock: every ``sleep`` advances the time by ``step``."""

    def __init__(self, step: float = 0.1, start: float = 0.0):
        self.step = step
        self.now = start
        self.ticks = 0

    def clock(self) -> float:
        return self.now

    def sleep(self, _seconds: float) -> None:
        self.now += self.step
        self.ticks += 1


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


@pytest.fixture()
def project(tmp_path: Path) -> Path:
    from ._repo import make_project

    return make_project(tmp_path)


@pytest.fixture()
def double_dir(tmp_path: Path) -> Path:
    return doubles(tmp_path / "doubles")


def _npx_call(double_dir: Path, outfile: Path) -> list[str]:
    """One call of the ``npx`` double, shaped like the tool's own."""
    return [str(double_dir / "npx"), "--no", "--", "pin", "pdf", "x", str(outfile)]


def _deliver(
    double_dir: Path,
    target: Path,
    *,
    mode: str = "ok",
    replace: bool = False,
    setup_kind: str | None = None,
    driven: Driven | None = None,
    timeout: float = engine.TIMEOUT,
    monkeypatch=None,
    prewrite: bool = False,
):
    """One ``deliver`` of the ``npx`` double, with the doubles' environment.

    With ``prewrite``, the build writes a whole PDF into the private
    directory before the engine starts — the stand-in for an engine that
    wrote its file and then hangs.
    """

    def build(private: Path) -> list[str]:
        outfile = private / "out.pdf"
        if prewrite:
            outfile.write_bytes(b"%PDF-1.4 whole file\n%%EOF")
        return _npx_call(double_dir, outfile)

    env = _double_env(double_dir, mode)
    setter = monkeypatch.setenv if monkeypatch is not None else os.environ.__setitem__
    for name, value in env.items():
        setter(name, value)
    kwargs: dict = {}
    if driven is not None:
        kwargs.update(clock=driven.clock, sleep=driven.sleep)
    return engine.deliver(
        build,
        source=target.with_suffix(".md"),
        target=target,
        fmt="pdf",
        engine="pin@test",
        setup_kind=setup_kind,
        replace=replace,
        timeout=timeout,
        **kwargs,
    )


def _double_env(double_dir: Path, mode: str) -> dict:
    return {
        "DOUBLE_MODE": mode,
        "DOUBLE_STATE": str(double_dir.parent / "state"),
        "DOUBLE_LOG": str(double_dir.parent / "double.log"),
    }


def _leader_and_member(state: Path) -> tuple[subprocess.Popen, Path]:
    """One group stopped on demand: a leader that dies of SIGTERM at once,
    and a member that ignores TERM, filing its pid — the member lasts until
    the SIGKILL of the grace's end, so its end shows that SIGKILL reaching
    the group."""
    flag = state / "member.pid"
    leader = subprocess.Popen(  # noqa: S603 - the test's own engine stand-in
        [
            "sh",
            "-c",
            "trap 'exit 0' TERM\n"
            'sh -c \'trap "" TERM; echo $$ > "$FLAG"; sleep 300\' &\n'
            "sleep 300\n",
        ],
        env=dict(os.environ, FLAG=str(flag)),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    return leader, flag


def _pid_text(path: Path) -> str | None:
    """The file's text once it holds a whole number, else ``None``:
    `echo $$ > f` creates the file before it writes the number, so a reader
    that comes between the two finds it empty (ORCH-26)."""
    if not path.is_file():
        return None
    text = path.read_text()
    return text if text.strip().isdigit() else None


def _await_pid(path: Path, seconds: float, message: str) -> int:
    """Wait until ``path`` holds a pid, and answer it."""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        text = _pid_text(path)
        if text is not None:
            return int(text)
        time.sleep(0.05)
    raise AssertionError(message)


def _await_armed(flag: Path, seconds: float = 10.0) -> int:
    """Wait until the member has filed its pid, and answer it."""
    return _await_pid(flag, seconds, "the member never armed its trap")


def _await_gone(pid: int, seconds: float = 10.0) -> None:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline and _alive(pid):
        time.sleep(0.1)
    assert not _alive(pid), "the TERM-ignoring member survived the SIGKILL"


def _spy_on_killpg(monkeypatch, pid: int) -> list[tuple[int, float]]:
    """Record one ``(signal, time.monotonic())`` pair per signal aimed at
    ``pid``'s group: the stop's grace, measured in process, where no machine
    load can shift a child's chance to beat a clock (widen-export-r3-C2-2)."""
    real_killpg = os.killpg
    sent: list[tuple[int, float]] = []

    def spy_killpg(target, sig, *args):
        if target == pid:
            sent.append((sig, time.monotonic()))
        return real_killpg(target, sig, *args)

    monkeypatch.setattr(os, "killpg", spy_killpg)
    return sent


def test_await_armed_waits_out_the_empty_window(tmp_path):
    """ORCH-26: `echo $$ > f` creates the file before it writes the number,
    so the helper waits until the number is there instead of reading an
    empty file — a thread writes the pid 0.2 s after the file appears."""
    flag = tmp_path / "member.pid"
    flag.write_text("", encoding="utf-8")

    def late_writer():
        time.sleep(0.2)
        flag.write_text("4321\n", encoding="utf-8")

    writer = threading.Thread(target=late_writer)
    writer.start()
    try:
        assert _await_armed(flag, seconds=5.0) == 4321
    finally:
        writer.join()


# -------------------------------------------------------------- 3.3 node ----


def _empty_dir(tmp_path: Path) -> str:
    empty = tmp_path / "empty-path"
    empty.mkdir(exist_ok=True)
    return str(empty)


def test_node_status_table(tmp_path, double_dir, monkeypatch):
    assert set(engine.node_status({})) == {"ok", "npx", "node", "version", "floor", "reason"}
    # A PATH that names nothing: no npx.
    status = engine.node_status({"PATH": _empty_dir(tmp_path)})
    assert status["ok"] is False and status["reason"] == "npx_missing"
    assert status["npx"] == "" and status["floor"] == "22.13.0"
    # No PATH at all.
    status = engine.node_status({})
    assert status["ok"] is False and status["reason"] == "npx_missing"
    # npx without node: a directory holding npx alone.
    alone = tmp_path / "npx-alone"
    doubles(alone)
    (alone / "node").unlink()
    status = engine.node_status({"PATH": str(alone)})
    assert status["ok"] is False and status["reason"] == "node_missing"
    # A node whose version is unreadable.
    monkeypatch.setenv("DOUBLE_NODE_VERSION", "garbage")
    status = engine.node_status({"PATH": f"{double_dir}:{_empty_dir(tmp_path)}"})
    assert status["ok"] is False and status["reason"] == "version_unreadable"
    assert status["version"] == ""
    # A node below the floor.
    monkeypatch.setenv("DOUBLE_NODE_VERSION", "v21.0.0")
    status = engine.node_status({"PATH": f"{double_dir}:{_empty_dir(tmp_path)}"})
    assert status["ok"] is False and status["reason"] == "below_floor"
    assert status["version"] == "v21.0.0"
    # An empty PATH is an unset one.
    assert engine.node_status({"PATH": ""})["reason"] == "npx_missing"


def test_node_floor_examples(tmp_path, double_dir, monkeypatch):
    path = {"PATH": f"{double_dir}:{_empty_dir(tmp_path)}"}
    for version, ok in [
        ("v22.12.9", False),
        ("v21.9.0", False),
        ("v22.9.0", False),
        ("v22.13.0", True),
        ("v23.0.0", True),
        ("v24.21.0", True),
    ]:
        monkeypatch.setenv("DOUBLE_NODE_VERSION", version)
        status = engine.node_status(path)
        assert status["ok"] is ok, version
        assert status["reason"] == ("" if ok else "below_floor"), version
    # Unreadable spellings: anything but v<n>.<n>.<n>. A superscript digit
    # raises under str.isdigit, and a non-ASCII decimal is not a version —
    # not even when every digit is one (fullwidth, Arabic-Indic), which the
    # ASCII-only regex of _VERSION_LINE must reject (WR-export-11).
    for version in (
        "v22",
        "22.13.0",
        "",
        "v²2.13.0",
        "vA.13.0",
        "v٣٣.١٣. 出",
        "v２２.１３.０",
        "v٢٢.١٣.٠",
    ):
        monkeypatch.setenv("DOUBLE_NODE_VERSION", version)
        status = engine.node_status(path)
        assert status["reason"] == "version_unreadable", version


def test_node_version_exit_nonzero(tmp_path, double_dir, monkeypatch):
    """node --version exiting non-zero: the version is unreadable (3.3)."""
    monkeypatch.setenv("DOUBLE_NODE_EXIT", "1")
    status = engine.node_status({"PATH": f"{double_dir}:{_empty_dir(tmp_path)}"})
    assert status["ok"] is False and status["reason"] == "version_unreadable"
    assert status["version"] == ""


def test_node_version_timeout(double_dir, tmp_path, monkeypatch):
    """node --version taking past the check's seconds: unreadable, not a hang."""
    monkeypatch.setattr(engine, "NODE_CHECK_SECONDS", 0.05)
    monkeypatch.setenv("DOUBLE_NODE_DELAY", "3")
    status = engine.node_status({"PATH": f"{double_dir}:{_empty_dir(tmp_path)}"})
    assert status["ok"] is False and status["reason"] == "version_unreadable"


def test_node_fails_to_start(double_dir, tmp_path):
    """A node that cannot be started: unreadable, and never a raise (3.6)."""
    broken = tmp_path / "broken-node"
    doubles(broken)
    (broken / "node").write_text("#! /nonexistent-interpreter\n", encoding="utf-8")
    (broken / "node").chmod(0o755)
    status = engine.node_status({"PATH": f"{broken}:{_empty_dir(tmp_path)}"})
    assert status["ok"] is False and status["reason"] == "version_unreadable"


def test_require_node_message(double_dir, monkeypatch):
    monkeypatch.setenv("DOUBLE_NODE_VERSION", "v21.0.0")
    monkeypatch.setenv("PATH", f"{double_dir}:/usr/bin:/bin")
    with pytest.raises(Refuse) as caught:
        engine.require_node(dict(os.environ))
    assert "needs Node.js 22.13.0 or later with npx on PATH (below_floor)" in str(caught.value)


# ------------------------------------------------------------- 5.1 refusals --


def test_sources_refused(project):
    missing = project / "nope.md"
    with pytest.raises(Refuse) as caught:
        engine.read_source(missing, suffixes=(".md",), decode=True)
    assert "does not exist" in str(caught.value)
    (project / "adir.md").mkdir()
    with pytest.raises(Refuse) as caught:
        engine.read_source(project / "adir.md", suffixes=(".md",), decode=True)
    assert "is a directory" in str(caught.value)
    empty = project / "empty.md"
    empty.write_bytes(b"")
    with pytest.raises(Refuse) as caught:
        engine.read_source(empty, suffixes=(".md",), decode=True)
    assert "empty" in str(caught.value)
    one = project / "one.md"
    one.write_bytes(b"x")
    engine.read_source(one, suffixes=(".md",), decode=True)
    bad = project / "bad.md"
    bad.write_bytes(b"\xff\xfe\x00")
    with pytest.raises(Refuse) as caught:
        engine.read_source(bad, suffixes=(".md",), decode=True)
    assert "UTF-8" in str(caught.value)
    # The boundary: 5,000,000 accepted, 5,000,001 refused.
    full = project / "full.md"
    full.write_bytes(b"x" * engine.MAX_SOURCE_BYTES)
    engine.read_source(full, suffixes=(".md",), decode=True)
    over = project / "over.md"
    over.write_bytes(b"x" * (engine.MAX_SOURCE_BYTES + 1))
    with pytest.raises(Refuse) as caught:
        engine.read_source(over, suffixes=(".md",), decode=True)
    assert "bytes" in str(caught.value)
    # A wrong suffix.
    rst = project / "r.rst"
    rst.write_text("x", encoding="utf-8")
    with pytest.raises(Refuse) as caught:
        engine.read_source(rst, suffixes=(".md",), decode=True)
    assert "does not end in" in str(caught.value)


def test_fifo_source_refused(tmp_path):
    """A FIFO is refused without being read: reading it would block for ever
    (plan 5.1: input the command does not expect)."""
    import threading

    fifo = tmp_path / "pipe.md"
    os.mkfifo(fifo)
    outcome: dict = {}

    def reader():
        try:
            engine.read_source(fifo, suffixes=(".md",), decode=True)
            outcome["error"] = None  # pragma: no cover - the wrong behaviour
        except Refuse as exc:
            outcome["error"] = str(exc)
        except Exception as exc:  # noqa: BLE001 - the test reports any shape
            outcome["error"] = f"raised {exc!r}"

    thread = threading.Thread(target=reader, daemon=True)
    thread.start()
    thread.join(timeout=10)
    assert outcome.get("error") is not None, "reading a FIFO must refuse, not block"
    assert "regular file" in outcome["error"], outcome["error"]


def test_device_source_refused(tmp_path):
    """A character device (here reached through a symlink) is no source: its
    read would not end."""
    if not Path("/dev/zero").is_char_device():
        pytest.skip("/dev/zero is not a character device on this machine")
    link = tmp_path / "zero.md"
    os.symlink("/dev/zero", link)
    with pytest.raises(Refuse) as caught:
        engine.read_source(link, suffixes=(".md",), decode=True)
    assert "regular file" in str(caught.value)


def test_target_refused(project):
    source = project / "docs" / "report.md"
    source.parent.mkdir(exist_ok=True)
    source.write_text("# x\n", encoding="utf-8")
    # Outside the project and the temporary directory.
    with pytest.raises(Refuse) as caught:
        engine.resolve_target(
            source, fmt="pdf", out=Path("/opt/vsdd-export-probe/x.pdf"), replace=False, root=project
        )
    assert "is outside the project" in str(caught.value)
    assert "--out" in str(caught.value)
    # Under the temporary directory it works.
    under_tmp = Path(engine.tmp_roots()[0]) / "vsdd-export-probe-ok.pdf"
    engine.resolve_target(source, fmt="pdf", out=under_tmp, replace=False, root=project)
    # Another suffix.
    with pytest.raises(Refuse):
        engine.resolve_target(
            source, fmt="pdf", out=project / "docs" / "r.svg", replace=False, root=project
        )
    # A missing directory.
    with pytest.raises(Refuse) as caught:
        engine.resolve_target(
            source, fmt="pdf", out=project / "no-such-dir" / "r.pdf", replace=False, root=project
        )
    assert "directory does not exist" in str(caught.value)
    # Naming a directory.
    (project / "docs" / "adir").mkdir(exist_ok=True)
    with pytest.raises(Refuse):
        engine.resolve_target(
            source, fmt="pdf", out=project / "docs" / "adir", replace=False, root=project
        )
    # The managed directories, whichever of them is named.
    for managed in (".factory", ".worktrees", ".git"):
        managed_root = project / managed
        managed_root.mkdir(exist_ok=True)
        with pytest.raises(Refuse) as caught:
            engine.resolve_target(
                source, fmt="pdf", out=managed_root / "x.pdf", replace=False, root=project
            )
        assert f"is inside {managed}" in str(caught.value)
    # On a case-folding filesystem the managed directory is classed by its
    # spelling on disk: .FACTORY is .factory.
    probe = project / ".Case-Probe"
    probe.mkdir(exist_ok=True)
    try:
        folded = os.path.samefile(probe, project / ".case-probe")
    except OSError:
        folded = False  # a case-sensitive filesystem: the spelling decides
    if folded:
        for typed, canonical in ((".FACTORY", ".factory"), (".Git", ".git")):
            with pytest.raises(Refuse) as caught:
                engine.resolve_target(
                    source, fmt="pdf", out=project / typed / "x.pdf", replace=False, root=project
                )
            assert f"is inside {canonical}" in str(caught.value)
    # An existing target without --replace, and the message's remedy.
    existing = project / "docs" / "r.pdf"
    existing.write_bytes(b"old")
    with pytest.raises(Refuse) as caught:
        engine.resolve_target(source, fmt="pdf", out=existing, replace=False, root=project)
    assert "Run the command again with --replace" in str(caught.value)
    engine.resolve_target(source, fmt="pdf", out=existing, replace=True, root=project)
    # A symlink or a directory under --replace gets its own refusal: its
    # remedy is not --replace again.
    link = project / "docs" / "linked.pdf"
    os.symlink(existing, link)
    with pytest.raises(Refuse) as caught:
        engine.resolve_target(source, fmt="pdf", out=link, replace=True, root=project)
    assert "symlink" in str(caught.value)
    assert "--replace to replace it" not in str(caught.value)
    adir = project / "docs" / "adir.pdf"
    adir.mkdir()
    with pytest.raises(Refuse) as caught:
        engine.resolve_target(source, fmt="pdf", out=adir, replace=True, root=project)
    assert "directory" in str(caught.value)
    assert "--replace to replace it" not in str(caught.value)
    # The same refusal without --replace: the remedy cannot be the flag whose
    # advice would then be refused in its turn (WR-export-13). A symlinked
    # target carries the remedy; a named directory keeps the earlier refusal.
    with pytest.raises(Refuse) as caught:
        engine.resolve_target(source, fmt="pdf", out=link, replace=False, root=project)
    assert "symlink" in str(caught.value)
    assert "Name another file with --out" in str(caught.value)
    with pytest.raises(Refuse) as caught:
        engine.resolve_target(source, fmt="pdf", out=adir, replace=False, root=project)
    assert "directory" in str(caught.value)
    # The default target, a directory, gets the shape refusal too: without
    # --replace it is not "run again with --replace" (WR-export-13).
    default = project / "docs" / "report.pdf"
    default.mkdir()
    with pytest.raises(Refuse) as caught:
        engine.resolve_target(source, fmt="pdf", out=None, replace=False, root=project)
    assert "directory" in str(caught.value)
    assert "Name another file with --out" in str(caught.value)
    default.rmdir()


def test_cannot_start(tmp_path):
    """An engine that cannot be started: deliver refuses (3.6)."""
    target = tmp_path / "r.pdf"

    def build(private):
        del private
        return [str(tmp_path / "certainly-absent-program"), "--x"]

    with pytest.raises(Refuse) as caught:
        engine.deliver(build, source=target, target=target, fmt="pdf", engine="x")
    assert "could not be started" in str(caught.value)
    # The failed start left the start window shut and empty: the flag of the
    # start in flight was reset on the way out, and no signal stayed parked
    # (widen-export-r3-C2-1).
    assert engine._STARTING is False and engine._PENDING is None


def test_run_stderr_not_utf8(double_dir, monkeypatch, tmp_path):
    """A standard error that is not UTF-8: decoded with replacement, never a
    raise (plan 5.1)."""
    result, code = _deliver(
        double_dir, tmp_path / "r.pdf", mode="exit_fail_raw", monkeypatch=monkeypatch
    )
    assert code == 1 and result["reason"] == "engine_failed"
    assert "boom" in result["detail"]
    assert "�" in result["detail"]


def test_stderr_tail_counts_characters(tmp_path):
    """The detail's tail is the last 2,000 characters, not bytes (3.2)."""
    stderr_path = tmp_path / "err"
    stderr_path.write_text("ü" * 1500 + "x" * 1000, encoding="utf-8")  # 4,000 bytes
    tail = engine._stderr_tail(stderr_path, limit=2000)
    assert len(tail) == 2000
    assert tail.endswith("x" * 1000)


def test_run_engine_stderr_tail_from_the_engine(tmp_path):
    """The tail of an engine_failed run is cut by run_engine itself through
    the one helper, over the decoded text: a double's 1,500 'ü' then 1,000
    'x' leave exactly the last 2,000 characters, ending in the x's — a cut
    by bytes would carry 1,500 (WR-export-C2-5)."""
    argv = [
        sys.executable,
        "-B",
        "-c",
        "import sys; sys.stderr.write('\\u00fc' * 1500 + 'x' * 1000); sys.exit(1)",
    ]
    outcome = engine.run_engine(
        argv,
        outfile=tmp_path / "out.pdf",
        stdout_path=tmp_path / "engine.out",
        stderr_path=tmp_path / "engine.err",
    )
    assert outcome["rendered"] is False and outcome["returncode"] == 1
    assert outcome["stderr"] == "ü" * 1000 + "x" * 1000
    assert len(outcome["stderr"]) == 2000
    assert outcome["not_set_up"] is False


def test_unreadable_sources_refused(tmp_path):
    """A source or stylesheet that cannot be read: the refusal of 5.1, not an
    internal error."""
    locked = tmp_path / "locked.md"
    locked.write_text("# x\n", encoding="utf-8")
    locked.chmod(0o000)
    locked_css = tmp_path / "locked.css"
    locked_css.write_text("body {}\n", encoding="utf-8")
    locked_css.chmod(0o000)
    try:
        if os.geteuid() != 0:  # root reads anything
            with pytest.raises(Refuse) as caught:
                engine.read_source(locked, suffixes=(".md",), decode=True)
            assert "cannot be read" in str(caught.value)
            with pytest.raises(Refuse) as caught:
                engine.read_source(locked_css, suffixes=(".css",), decode=True)
            assert "cannot be read" in str(caught.value)
    finally:
        locked.chmod(0o644)
        locked_css.chmod(0o644)


def test_deliver_honors_environ(double_dir, monkeypatch, tmp_path):
    """The engine is looked up and run in the environ of the invocation, not
    the process's own (3.6)."""
    target = tmp_path / "r.pdf"
    for name, value in _double_env(double_dir, "ok").items():
        monkeypatch.setenv(name, value)
    # The process's own PATH names nothing: only the environ passed to
    # deliver can find the double.
    monkeypatch.setenv("PATH", "")

    def build(private: Path) -> list[str]:
        return ["npx", "--no", "--", "pin", "pdf", "x", str(private / "out.pdf")]

    environ = {
        "DOUBLE_MODE": "ok",
        "DOUBLE_STATE": str(double_dir.parent / "state"),
        "DOUBLE_LOG": str(double_dir.parent / "double.log"),
        "PATH": f"{double_dir}:/usr/bin:/bin",
    }
    result, code = engine.deliver(
        build, source=target, target=target, fmt="pdf", engine="pin@test", environ=environ
    )
    assert code == 0 and result["rendered"] is True
    assert target.read_bytes().startswith(b"%PDF-1.4")


def test_handlers_restored(double_dir, monkeypatch, tmp_path):
    """After a call the caller's own handlers are back (5.3, the caller's
    state)."""
    flag: list[int] = []

    def mine(signum, frame):
        flag.append(signum)

    previous = {num: signal.getsignal(num) for num in (signal.SIGINT, signal.SIGTERM)}
    try:
        signal.signal(signal.SIGTERM, mine)
        result, code = _deliver(double_dir, tmp_path / "r.pdf", monkeypatch=monkeypatch)
        assert code == 0 and result["rendered"] is True
        assert signal.getsignal(signal.SIGTERM) is mine
    finally:
        for num, handler in previous.items():
            signal.signal(num, handler)


def test_sigign_left_alone(double_dir, monkeypatch, tmp_path):
    """A signal the caller ignores, as under nohup, stays ignored during and
    after the call (5.3)."""
    previous = {num: signal.getsignal(num) for num in (signal.SIGINT, signal.SIGTERM)}
    seen: list[object] = []
    try:
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        for name, value in _double_env(double_dir, "ok").items():
            monkeypatch.setenv(name, value)

        def build(private: Path) -> list[str]:
            # Read during the call: the installed handler is read then, not
            # only the restored one afterwards.
            seen.append(signal.getsignal(signal.SIGINT))
            return _npx_call(double_dir, private / "out.pdf")

        result, code = engine.deliver(
            build, source=tmp_path / "in.md", target=tmp_path / "r.pdf", fmt="pdf",
            engine="pin@test",
        )
        assert code == 0 and result["rendered"] is True
        assert seen == [signal.SIG_IGN], "the call installed over the caller's SIG_IGN"
        assert signal.getsignal(signal.SIGINT) == signal.SIG_IGN
    finally:
        for num, handler in previous.items():
            signal.signal(num, handler)


def test_handler_of_no_python_origin_left_alone(double_dir, monkeypatch, tmp_path):
    """A signal whose handler was not installed from Python reads back as
    None: the call leaves it alone, and its end cleans up anyway
    (WR-export-C1-4)."""
    import tempfile

    real_getsignal = signal.getsignal

    def none_for_sighup(num):
        return None if num == signal.SIGHUP else real_getsignal(num)

    monkeypatch.setattr(signal, "getsignal", none_for_sighup)
    before = set(Path(tempfile.gettempdir()).glob("vsdd-export-*"))
    result, code = _deliver(double_dir, tmp_path / "r.pdf", monkeypatch=monkeypatch)
    assert code == 0 and result["rendered"] is True
    after = set(Path(tempfile.gettempdir()).glob("vsdd-export-*"))
    assert after.issubset(before), "the call's private directory survived its end"


def test_launcher_wrappers_resolve(tmp_path, monkeypatch):
    """The launcher's uv wrapper names a real binary, never the bare name:
    a wrapper that `exec uv` from the PATH it defines execs itself for ever
    (support, launcher_env). The self-test resolves through the PATH itself
    — with the usual homes emptied — so a machine whose uv sits in a usual
    home exercises the same lookup every machine does (WR-export-4)."""
    from . import test_export_support
    from .test_export_support import _real_uv

    monkeypatch.setattr(test_export_support, "UV_PLACES", ())
    monkeypatch.delenv("VSDD_REAL_UV", raising=False)
    resolved = _real_uv()
    assert "/" in resolved, resolved  # never a bare name
    assert Path(resolved).exists(), resolved
    # And the wrapper the launcher writes execs the real uv: run it the way
    # a launcher run does, on the wrapper's own PATH.
    env = test_export_support.launcher_env(tmp_path)
    wrapper = Path(env["PATH"].split(":")[0]) / "uv"
    assert wrapper.is_file()
    done = subprocess.run(  # noqa: S603
        ["sh", str(wrapper), "--version"],
        capture_output=True,
        text=True,
        timeout=30,
        env={**os.environ, "PATH": env["PATH"]},
    )
    assert done.returncode == 0, done.stderr


# ----------------------------------------------------------------- 5.2 run ---


def test_run_table(project, double_dir, monkeypatch, tmp_path):
    source = project / "docs" / "a.md"
    source.parent.mkdir(exist_ok=True)
    source.write_text("# a\n", encoding="utf-8")
    target = project / "docs" / "a.pdf"

    # Exited 0, whole: rendered, no stop.
    result, code = _deliver(double_dir, target, monkeypatch=monkeypatch)
    assert code == 0 and result["rendered"] is True and result["stopped"] is False
    assert result["ok"] is True and result["reason"] == "" and result["bytes"] > 0
    assert target.read_bytes().startswith(b"%PDF-1.4")
    # The start window is shut and empty after every row of the table: the
    # flag of the start in flight is reset once the engine is registered, and
    # no signal stayed parked (widen-export-r3-C2-1).
    assert engine._STARTING is False and engine._PENDING is None
    target.unlink()

    # Exited 0, not whole: 1, engine_failed.
    result, code = _deliver(double_dir, target, mode="exit_zero_partial", monkeypatch=monkeypatch)
    assert code == 1 and result["ok"] is False
    assert result["reason"] == "engine_failed" and result["rendered"] is False
    assert result["stopped"] is False
    assert not target.exists()
    monkeypatch.setenv("DOUBLE_MODE", "ok")
    assert engine._STARTING is False and engine._PENDING is None

    # Exited non-zero: 1, engine_failed, the detail carrying the standard error.
    result, code = _deliver(double_dir, target, mode="exit_fail", monkeypatch=monkeypatch)
    assert code == 1 and result["reason"] == "engine_failed"
    assert "boom" in result["detail"]
    assert not target.exists()
    assert engine._STARTING is False and engine._PENDING is None

    # A NOT_SET_UP phrase: the Refuse of the set-up message.
    with pytest.raises(Refuse) as caught:
        _deliver(double_dir, target, mode="not_setup", setup_kind="pdf", monkeypatch=monkeypatch)
    message = str(caught.value)
    assert message.startswith("the PDF engine is not set up on this machine; nothing was written.")
    assert "downloads about 220 MB" in message
    assert engine.SETUP_COMMANDS["pdf"] in message
    assert not target.exists()
    assert engine._STARTING is False and engine._PENDING is None

    # Running, file settled: stop the group, rendered, stopped. The double
    # writes nothing (hang_bare); the whole file is in the private directory
    # before the call.
    driven = Driven(step=0.1)
    result, code = _deliver(double_dir, target, mode="hang_bare", driven=driven, timeout=30.0, monkeypatch=monkeypatch, prewrite=True)
    assert code == 0 and result["rendered"] is True and result["stopped"] is True
    assert result["reason"] == "" and result["bytes"] > 0
    assert engine._STARTING is False and engine._PENDING is None

    # Running at the deadline, whole: stop the group, rendered, stopped.
    # (The settle row left a target; this call replaces it.)
    driven = Driven(step=0.1)
    result, code = _deliver(double_dir, target, mode="hang_bare", driven=driven, timeout=1.0, monkeypatch=monkeypatch, prewrite=True, replace=True)
    assert code == 0 and result["rendered"] is True and result["stopped"] is True
    assert result["reason"] == ""
    assert engine._STARTING is False and engine._PENDING is None

    # Running at the deadline, not whole: 1, engine_timeout. (The previous
    # row's target is gone: this call wrote nothing.)
    target.unlink()
    driven = Driven(step=0.1)
    result, code = _deliver(double_dir, target, mode="hang_bare", driven=driven, timeout=1.0, monkeypatch=monkeypatch)
    assert code == 1 and result["reason"] == "engine_timeout"
    assert result["stopped"] is True and result["rendered"] is False
    assert not target.exists()
    assert engine._STARTING is False and engine._PENDING is None


def test_settle_boundary(double_dir, monkeypatch, tmp_path):
    """Unchanged 1.9 s goes on; 2.0 s stops (a driven clock, a real file)."""
    target = tmp_path / "out.pdf"

    def build(private: Path) -> list[str]:
        # The engine wrote its whole file and hangs; nothing changes after.
        (private / "out.pdf").write_bytes(b"%PDF-1.4 whole\n%%EOF")
        return _npx_call(double_dir, private / "out.pdf")

    for name, value in _double_env(double_dir, "hang_bare").items():
        monkeypatch.setenv(name, value)
    driven = Driven(step=0.1)
    result, code = engine.deliver(
        build,
        source=tmp_path / "in.md",
        target=target,
        fmt="pdf",
        engine="pin@test",
        timeout=60.0,
        clock=driven.clock,
        sleep=driven.sleep,
    )
    assert code == 0 and result["rendered"] is True and result["stopped"] is True
    # The settle window is 2.0 s: the loop polled through the whole window (a
    # settle at 0 s would have stopped at the first poll) and no longer than
    # a poll or two past it.
    assert engine.SETTLE_SECONDS == 2.0
    assert 19 <= driven.ticks <= 22, driven.ticks
    # And 1.9 s in, the call is still waiting: the stop comes at 2.0.
    assert driven.now >= 2.0


def test_complete_examples(tmp_path):
    # A whole PNG ends with the whole 12-byte IEND chunk: length 0, the type,
    # and the CRC every IEND chunk carries.
    whole_png = (
        b"\x89PNG\r\n\x1a\n" + b"\x00" * 4 + b"\x00\x00\x00\x00IEND\xaeB`\x82"
    )
    cut_png = b"\x89PNG\r\n\x1a\n" + b"\x00" * 4 + b"\x00\x00\x00\x00IEND\xaeB"
    whole_svg = b"<svg xmlns='x'></svg>  \n"
    whole_pdf = b"%PDF-1.4\n" + b"x" * 2048 + b"%%EOF"
    cases = [
        (whole_pdf, "pdf", True),
        (b"%PDF-1.4 head only", "pdf", False),
        (b"%PDF-1.4 no end", "pdf", False),
        (b"", "pdf", False),
        (whole_svg, "pdf", False),
        (whole_svg, "svg", True),
        (b"<svg unclosed", "svg", False),
        (b"<sv g></svg>", "svg", False),
        (b"</svg>only a tail", "svg", False),
        (b"", "svg", False),
        (whole_png, "png", True),
        (b"\x89PNG\r\n\x1a\n cut", "png", False),
        (cut_png, "png", False),
        (b"\x89PNG\r\n\x1a\n" + b"\x00" * 4 + b"\x00\x00\x00\x00IEND\x00\x00\x00\x00", "png", False),
        (b"\x00\x00\x00\x00IEND\xaeB`\x82", "png", False),
        (b"", "png", False),
        (whole_pdf, "png", False),
    ]
    for data, fmt, expected in cases:
        path = tmp_path / f"f.{fmt}"
        path.write_bytes(data)
        assert engine.complete(path, fmt) is expected, (data, fmt)


# -------------------------------------------------------------- 5.3 stops ----


def test_no_signal_after_exit(double_dir, monkeypatch, tmp_path):
    """An engine that exits by itself is never signalled — not even at the
    poll that reaps it: every recorded signal found a live target."""
    real_killpg, real_kill = os.killpg, os.kill
    dead_targets: list[tuple[str, int]] = []

    def spyKill(kind, real):
        def call(pid, sig, *args):
            try:
                real(pid, 0)  # the probe: is anything of the target alive?
            except OSError:
                dead_targets.append((kind, pid))
            return real(pid, sig, *args)

        return call

    monkeypatch.setattr(os, "killpg", spyKill("killpg", real_killpg))
    monkeypatch.setattr(os, "kill", spyKill("kill", real_kill))
    result, code = _deliver(double_dir, tmp_path / "r.pdf", monkeypatch=monkeypatch)
    assert code == 0 and result["rendered"] is True
    time.sleep(0.2)
    log = (double_dir.parent / "double.log").read_text(encoding="utf-8")
    assert "signalled" not in log
    assert not dead_targets, dead_targets


def test_stop_spares_bystander(double_dir, monkeypatch, tmp_path):
    """SIGTERM goes to the engine's group alone — not to the caller's own
    group, where the bystander sits."""
    for name, value in _double_env(double_dir, "hang_bare").items():
        monkeypatch.setenv(name, value)
    engine_proc = subprocess.Popen(  # noqa: S603 - the double under test
        [str(double_dir / "npx"), "--no", "--", "pin", "pdf", "x",
         str(tmp_path / "out.pdf")],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    # No start_new_session: the bystander shares the test's own group, which
    # a mistaken killpg(os.getpgid(0)) would signal.
    bystander = subprocess.Popen(["sleep", "120"])  # noqa: S603
    try:
        # The engine is up (its pid filed) before anything is signalled.
        engine_file = double_dir.parent / "state" / "engine.pid"
        for _ in range(100):
            if engine_file.is_file():
                break
            time.sleep(0.1)
        assert engine_file.is_file(), "the double never started"
        assert _alive(engine_proc.pid)
        engine.stop_group(engine_proc.pid)
        # The SIGKILL of the grace's end needs a moment to take effect.
        for _ in range(50):
            if engine_proc.poll() is not None:
                break
            time.sleep(0.1)
        assert engine_proc.poll() is not None
        assert _alive(bystander.pid), "the bystander must survive the engine's stop"
        # The double's own output went to the test's tmp_path, never into the
        # suite's working directory (WR-export-C1-1).
        assert not (Path.cwd() / "out.pdf").exists()
    finally:
        bystander.kill()
        bystander.wait()


def test_stop_takes_child(double_dir, monkeypatch, tmp_path):
    """An engine's second process goes with it: the group, not the pid."""
    for name, value in _double_env(double_dir, "hang_whole").items():
        monkeypatch.setenv(name, value)
    engine_proc = subprocess.Popen(  # noqa: S603
        [str(double_dir / "npx"), "--no", "--", "pin", "pdf", "x",
         str(tmp_path / "out.pdf")],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    try:
        second_file = double_dir.parent / "state" / "second.pid"
        second_pid = _await_pid(
            second_file, 10.0, "the double never started its second process"
        )
        assert _alive(second_pid)
        engine.stop_group(engine_proc.pid)
        # The SIGKILL of the grace's end needs a moment to take effect.
        for _ in range(50):
            if engine_proc.poll() is not None:
                break
            time.sleep(0.1)
        assert engine_proc.poll() is not None
        assert not _alive(second_pid), "the engine's second process must go with it"
        # The double's output went to the test's tmp_path, never into the
        # suite's working directory (WR-export-C1-1).
        assert not (Path.cwd() / "out.pdf").exists()
    finally:
        if _alive(engine_proc.pid):
            engine.stop_group(engine_proc.pid)


@pytest.mark.usefixtures("without_waitid")
def test_stop_takes_term_ignoring_child(double_dir, monkeypatch, tmp_path):
    """A group member that ignores SIGTERM does not survive the stop: the
    SIGKILL of the grace's end takes it (WR-export-14), with os.waitid
    present and with it absent (WR-export-C2-1)."""
    for name, value in _double_env(double_dir, "term_ignorer").items():
        monkeypatch.setenv(name, value)
    engine_proc = subprocess.Popen(  # noqa: S603
        [str(double_dir / "npx"), "--no", "--", "pin", "pdf", "x",
         str(tmp_path / "out.pdf")],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    try:
        second_file = double_dir.parent / "state" / "second.pid"
        ignorer_pid = _await_pid(
            second_file, 10.0, "the double never started its ignorer"
        )
        assert _alive(ignorer_pid)
        engine.stop_group(engine_proc.pid)
        for _ in range(50):
            if not _alive(ignorer_pid) and engine_proc.poll() is not None:
                break
            time.sleep(0.1)
        assert engine_proc.poll() is not None
        assert not _alive(ignorer_pid), "the TERM-ignoring member must be SIGKILLed"
    finally:
        if _alive(engine_proc.pid):
            engine.stop_group(engine_proc.pid)


@pytest.mark.usefixtures("without_waitid")
def test_leader_unreaped_at_the_sigkill(double_dir, monkeypatch, tmp_path):
    """At the SIGKILL the leader is still unreaped — a zombie holds the group
    id, so the kill cannot reach a group that reused the pid
    (WR-export-C1-3)."""
    for name, value in _double_env(double_dir, "term_ignorer").items():
        monkeypatch.setenv(name, value)
    engine_proc = subprocess.Popen(  # noqa: S603
        [str(double_dir / "npx"), "--no", "--", "pin", "pdf", "x",
         str(tmp_path / "out.pdf")],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    real_killpg = os.killpg
    observed: list[bool] = []

    def spy_killpg(pid, sig, *args):
        if sig == signal.SIGKILL:
            # The leader must not have been reaped: still a zombie or a
            # running child — never a stranger's pid. Observed with waitid
            # where it exists, with the unreaping kill probe where the
            # fixture (or the interpreter) has none.
            if hasattr(os, "waitid"):
                try:
                    os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
                    observed.append(True)
                except OSError:
                    observed.append(False)
            else:
                observed.append(_alive(pid))
        return real_killpg(pid, sig, *args)

    monkeypatch.setattr(os, "killpg", spy_killpg)
    try:
        second_file = double_dir.parent / "state" / "second.pid"
        ignorer_pid = _await_pid(
            second_file, 10.0, "the double never started its ignorer"
        )
        engine.stop_group(engine_proc.pid)
        assert observed == [True], observed
        for _ in range(50):
            if not _alive(ignorer_pid):
                break
            time.sleep(0.1)
        assert not _alive(ignorer_pid), "the TERM-ignoring member must be gone"
    finally:
        monkeypatch.setattr(os, "killpg", real_killpg)
        if _alive(engine_proc.pid):
            engine.stop_group(engine_proc.pid)


def test_sigterm_stops_ignored_term_child(project, tmp_path):
    """SIGTERM to a vsdd process takes a group member that ignores SIGTERM:
    the way out is the whole stop, SIGKILL after the grace (WR-export-14)."""
    env = launcher_env(tmp_path)
    env["DOUBLE_MODE"] = "term_ignorer"
    source = project / "a.mmd"
    source.write_text("flowchart TD\n  A-->B\n", encoding="utf-8")
    cli = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "py" / "cli.py"
    proc = subprocess.Popen(  # noqa: S603
        [sys.executable, "-B", str(cli), "-C", str(project), "render", "diagram", "a.mmd"],
        cwd=str(project),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    state = Path(env["DOUBLE_STATE"])
    second_file = state / "second.pid"
    deadline = time.monotonic() + 30
    ignorer_pid = None
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            break
        text = _pid_text(second_file)
        if text is not None:
            ignorer_pid = int(text)
            break
        time.sleep(0.1)
    assert ignorer_pid is not None, "the engine never started its ignorer"
    proc.send_signal(signal.SIGTERM)
    stopped_at = time.monotonic()
    while time.monotonic() < stopped_at + 30:
        if not _alive(ignorer_pid):
            break
        time.sleep(0.2)
    assert not _alive(ignorer_pid), "the ignorer outlived its dispatcher's SIGTERM"
    proc.wait(timeout=30)


def test_sigterm_stops_engine(project, tmp_path):
    """SIGTERM to a process running dispatch.main ends its engine within 30 s."""
    env = launcher_env(tmp_path)
    env["DOUBLE_MODE"] = "hang_bare"
    source = project / "a.mmd"
    source.write_text("flowchart TD\n  A-->B\n", encoding="utf-8")
    cli = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "py" / "cli.py"
    proc = subprocess.Popen(  # noqa: S603
        [sys.executable, "-B", str(cli), "-C", str(project), "render", "diagram", "a.mmd"],
        cwd=str(project),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    state = Path(env["DOUBLE_STATE"])
    engine_file = state / "engine.pid"
    deadline = time.monotonic() + 30
    engine_pid = None
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            break
        text = _pid_text(engine_file)
        if text is not None:
            engine_pid = int(text)
            break
        time.sleep(0.1)
    assert engine_pid is not None, "the engine never started"
    assert _alive(engine_pid)
    proc.send_signal(signal.SIGTERM)
    stopped_at = time.monotonic()
    while time.monotonic() < stopped_at + 30:
        if not _alive(engine_pid):
            break
        time.sleep(0.2)
    assert not _alive(engine_pid), "the engine outlived its dispatcher's SIGTERM"
    proc.wait(timeout=30)


def test_deliver_without_waitid_still_renders(double_dir, monkeypatch, tmp_path):
    """Without os.waitid — macOS CPython before 3.13 — the settle stop goes
    down the fallback and the call still renders, stopped true, never an
    AttributeError out of the stop (WR-export-C2-1). The whole file is in
    the private directory before the engine starts (the stand-in for an
    engine that wrote and hangs), so the test rides no child's start-up."""
    monkeypatch.delattr(os, "waitid", raising=False)
    driven = Driven(step=0.1)
    result, code = _deliver(
        double_dir,
        tmp_path / "r.pdf",
        mode="hang_bare",
        prewrite=True,
        driven=driven,
        timeout=30.0,
        monkeypatch=monkeypatch,
    )
    assert code == 0 and result["rendered"] is True and result["stopped"] is True
    assert (tmp_path / "r.pdf").read_bytes().startswith(b"%PDF-1.4")


@pytest.mark.usefixtures("without_waitid")
def test_grace_owed_after_the_leader_dies(tmp_path, monkeypatch):
    """The SIGKILL waits out the whole grace even once the leader is dead —
    measured in process: the stop's two signals are recorded with their
    times, and the gap between them is the grace less at most one poll —
    with os.waitid present and with it absent, the floor's shape on macOS
    before 3.13 (WR-export-C1-3, widen-export-r3-C1-1, widen-export-r3-C2-2).
    The member ignores TERM, so only the SIGKILL takes it: its end shows the
    SIGKILL reaching the group."""
    state = tmp_path / "grace"
    state.mkdir()
    leader, flag = _leader_and_member(state)
    try:
        member = _await_armed(flag)
        sent = _spy_on_killpg(monkeypatch, leader.pid)
        engine.stop_group(leader.pid)
        # The whole grace between SIGTERM and SIGKILL. No child has to beat
        # the clock any more: the monotonic gap cannot be shortened by load.
        assert [sig for sig, _ in sent] == [signal.SIGTERM, signal.SIGKILL], sent
        gap = sent[1][1] - sent[0][1]
        assert engine.STOP_GRACE_SECONDS > 0, "the grace itself was zeroed"
        assert gap >= engine.STOP_GRACE_SECONDS - engine._POLL_SECONDS, sent
        _await_gone(member)
    finally:
        if _alive(leader.pid):
            engine.stop_group(leader.pid)


def test_grace_kept_when_the_waitid_observer_raises(tmp_path, monkeypatch):
    """An OSError out of the waitid observation — neither the EINTR that PEP
    475 retries nor the ChildProcessError caught just above — leaves the
    leader presumed ours: the grace runs out in full, measured in process,
    and the SIGKILL still goes to the group (widen-export-r3-C1-1,
    widen-export-r3-C2-2). The plant also puts the attribute where the
    interpreter has none, so the waitid branch itself is what runs, on every
    interpreter."""
    attempts: list[tuple] = []

    def broken_waitid(*args, **kwargs):
        attempts.append(args)
        raise OSError(errno.EINVAL, "Invalid argument")

    monkeypatch.setattr(os, "waitid", broken_waitid, raising=False)
    # Presumed ours: the observation answers True while knowing nothing.
    assert engine._still_ours(os.getpid()) is True
    assert attempts, "the planted waitid never ran"

    state = tmp_path / "waitid-err"
    state.mkdir()
    leader, flag = _leader_and_member(state)
    try:
        member = _await_armed(flag)
        sent = _spy_on_killpg(monkeypatch, leader.pid)
        engine.stop_group(leader.pid)
        # The observation never answered: the loop had nothing to break on,
        # and the gap between the stop's two signals is the whole grace.
        assert [sig for sig, _ in sent] == [signal.SIGTERM, signal.SIGKILL], sent
        gap = sent[1][1] - sent[0][1]
        assert engine.STOP_GRACE_SECONDS > 0, "the grace itself was zeroed"
        assert gap >= engine.STOP_GRACE_SECONDS - engine._POLL_SECONDS, sent
        # It was asked again and again through the wait.
        assert len(attempts) > 1, attempts
        _await_gone(member)
    finally:
        if _alive(leader.pid):
            engine.stop_group(leader.pid)


def test_sigterm_takes_the_unreaped_leader_case(tmp_path):
    """SIGTERM while the engine's leader has exited but is not reaped still
    stops the group: the handler's gate observes the leader without reaping
    it, so a TERM-ignoring member does not slip past the stop
    (WR-export-C2-3). Runs in a child process, whose end by the signal
    itself is part of the way out."""
    state = tmp_path / "runner"
    state.mkdir()
    done = subprocess.run(  # noqa: S603 - the runner is this module's own
        [sys.executable, "-B", "-c", _RUNNER, str(state), str(PLUGIN / "py")],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert done.returncode == -signal.SIGTERM, done.stdout + done.stderr
    member = int((state / "member.pid").read_text())
    for _ in range(100):
        if not _alive(member):
            break
        time.sleep(0.1)
    assert not _alive(member), "the TERM-ignoring member survived the unreaped leader's stop"


def test_signal_inside_the_engines_start_is_delivered(project, tmp_path):
    """A SIGTERM between the engine's fork and its registration still stops
    the engine: the handler parks it while the start is in flight, and
    run_engine delivers it once the registration is done — the process ends
    by the signal, and the engine it was just starting for goes with it
    (plan 5.2, widen-export-r3-C1-2). Runs in a child process, whose end by
    the signal itself is part of the way out."""
    double_dir = doubles(tmp_path / "doubles")
    state = tmp_path / "state"
    state.mkdir()
    env = dict(
        os.environ,
        DOUBLE_MODE="hang_bare",
        DOUBLE_STATE=str(state),
        DOUBLE_LOG=str(tmp_path / "double.log"),
    )
    done = subprocess.run(  # noqa: S603 - the runner is this module's own
        [sys.executable, "-B", "-c", _RUNNER_RACE, str(double_dir / "npx"), str(PLUGIN / "py")],
        capture_output=True,
        text=True,
        timeout=60,
        env=env,
    )
    assert done.returncode == -signal.SIGTERM, done.stdout + done.stderr
    engine_pid = int((state / "engine.pid").read_text())
    for _ in range(100):
        if not _alive(engine_pid):
            break
        time.sleep(0.1)
    assert not _alive(engine_pid), "the engine outlived the signal parked at its start"
    # The delivered stop reached the engine's group, recorded by the child
    # itself: SIGTERM to the engine's pid, then the SIGKILL of the grace's
    # end — no double's trap has to finish inside the grace for it.
    records = [
        (int(pgid), int(sig))
        for pgid, sig in (line.split() for line in (state / "signals").read_text().splitlines())
    ]
    assert records == [(engine_pid, signal.SIGTERM), (engine_pid, signal.SIGKILL)], records


def test_signal_inside_a_failed_start_is_taken(tmp_path):
    """A SIGTERM parked inside a start that then fails is taken on the way
    out: the child ends by SIGTERM, never by the start's OSError — which
    deliver would turn into its refusal while the signal sits swallowed in
    the park (widen-export-r3-C2-1). Runs in a child process, whose end by
    the signal itself is part of the way out."""
    state = tmp_path / "failed-start"
    state.mkdir()
    done = subprocess.run(  # noqa: S603 - the runner is this module's own
        [sys.executable, "-B", "-c", _FAILED_START, str(state), str(PLUGIN / "py")],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert done.returncode == -signal.SIGTERM, done.stdout + done.stderr


def test_signal_after_the_run_is_taken(tmp_path):
    """A SIGTERM after the run, while the handlers are still installed, is
    taken at once: the start window's flag was reset when the engine was
    registered, so the signal is not parked for a delivery that never comes
    — the child ends by SIGTERM, not exit 0 (widen-export-r3-C2-1). Runs in
    a child process, whose end by the signal itself is part of the way out."""
    double_dir = doubles(tmp_path / "doubles")
    state = tmp_path / "state"
    state.mkdir()
    env = dict(
        os.environ,
        DOUBLE_MODE="ok",
        DOUBLE_STATE=str(state),
        DOUBLE_LOG=str(tmp_path / "double.log"),
    )
    done = subprocess.run(  # noqa: S603 - the runner is this module's own
        [sys.executable, "-B", "-c", _AFTER_RUN, str(double_dir / "npx"), str(PLUGIN / "py")],
        capture_output=True,
        text=True,
        timeout=120,
        env=env,
    )
    assert done.returncode == -signal.SIGTERM, done.stdout + done.stderr


# ------------------------------------------------------------ 5.2 placing ----


def test_place(tmp_path, project, monkeypatch):
    source = tmp_path / "out.pdf"
    source.write_bytes(b"%PDF-1.4 whole")
    target = project / "docs" / "r.pdf"
    target.parent.mkdir(exist_ok=True)

    # Without --replace: the link leaves the hidden copy for the caller.
    hidden = engine.place(source, target, replace=False)
    assert target.read_bytes() == b"%PDF-1.4 whole"
    assert hidden.is_file() and hidden.name.startswith(".") and hidden.name.endswith(".tmp")
    hidden.unlink()

    # With --replace: the copy becomes the target.
    source.write_bytes(b"%PDF-1.4 second")
    hidden = engine.place(source, target, replace=True)
    assert target.read_bytes() == b"%PDF-1.4 second"
    assert not hidden.exists()

    # A symlink or a directory is not replaced even with --replace.
    link = project / "docs" / "l.pdf"
    os.symlink(target, link)
    with pytest.raises(OSError):
        engine.place(source, link, replace=True)
    adir = project / "docs" / "d.pdf"
    adir.mkdir()
    with pytest.raises(OSError):
        engine.place(source, adir, replace=True)
    assert adir.is_dir()

    # A write that fails mid-copy: the hidden file is gone (5.1, the row of
    # "placing fails ... hidden file removed").
    real_fsync = os.fsync

    def failing_fsync(fd):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(os, "fsync", failing_fsync)
    try:
        with pytest.raises(OSError):
            engine.place(source, project / "docs" / "r2.pdf", replace=False)
    finally:
        monkeypatch.setattr(os, "fsync", real_fsync)
    leftovers = [p.name for p in (project / "docs").iterdir() if p.name.endswith(".tmp")]
    assert leftovers == []


def _deliver_patched_link(double_dir, target, break_link: bool, monkeypatch):
    if break_link:
        def broken_link(src, dst, *args, **kwargs):
            raise OSError("the link fails after the copy")

        monkeypatch.setattr(os, "link", broken_link)
    return _deliver(double_dir, target, monkeypatch=monkeypatch)


def test_kill_between_copy_and_place(double_dir, project, monkeypatch):
    """A raise after the copy leaves the target as it was; the next call works."""
    target = project / "docs" / "r.pdf"
    target.parent.mkdir(exist_ok=True)
    target.write_bytes(b"the old whole file")
    result, code = _deliver_patched_link(double_dir, target, break_link=True, monkeypatch=monkeypatch)
    assert code == 1 and result["reason"] == "write_failed"
    assert target.read_bytes() == b"the old whole file"
    # Step (d) ran: no hidden copy beside the target.
    leftovers = [p.name for p in target.parent.iterdir() if p.name.endswith(".tmp")]
    assert leftovers == []
    # And the next call works.
    result, code = _deliver(double_dir, target, replace=True, monkeypatch=monkeypatch)
    assert code == 0 and result["rendered"] is True
    assert target.read_bytes().startswith(b"%PDF-1.4")


def test_place_race_appeared(double_dir, project, monkeypatch):
    """The target appeared meanwhile: 1, write_failed, the hidden file removed."""
    target = project / "docs" / "r.pdf"
    target.parent.mkdir(exist_ok=True)
    real_link = os.link

    def racing_link(src, dst, *args, **kwargs):
        with open(dst, "wb") as handle:  # the target appeared meanwhile
            handle.write(b"someone else")
        real_link(src, dst)

    monkeypatch.setattr(os, "link", racing_link)
    result, code = _deliver(double_dir, target, monkeypatch=monkeypatch)
    monkeypatch.setattr(os, "link", real_link)
    assert code == 1 and result["reason"] == "write_failed"
    assert target.read_bytes() == b"someone else"
    leftovers = [p.name for p in target.parent.iterdir() if p.name.endswith(".tmp")]
    assert leftovers == []


def test_cleanup_spares_siblings(double_dir, project, monkeypatch):
    """Removal touches only what this call made."""
    target = project / "docs" / "r.pdf"
    target.parent.mkdir(exist_ok=True)
    sibling_dir = project / "docs" / "vsdd-export-other"
    sibling_dir.mkdir()
    (sibling_dir / "keep").write_text("x", encoding="utf-8")
    sibling_file = project / "docs" / ".x.pdf.1.zz.tmp"
    sibling_file.write_text("x", encoding="utf-8")
    result, code = _deliver(double_dir, target, monkeypatch=monkeypatch)
    assert code == 0
    assert (sibling_dir / "keep").is_file()
    assert sibling_file.is_file()


# ----------------------------------------------------------- 3.4 the pins ----


def test_registered():
    table = dispatch.commands()
    assert ("export", "pdf") in table
    assert ("render", "diagram") in table


def test_pins_exact():
    pattern = re.compile(r"^[A-Za-z0-9@/._-]+@(\d+)\.(\d+)\.(\d+)$")
    for name, pin in engine.ENGINE_PINS.items():
        assert pattern.fullmatch(pin), f"{name}: {pin} is not name@n.n.n"
        assert pin in engine.SETUP_COMMANDS[name], name
    assert engine.SETUP_COMMANDS["pdf"].endswith("install --no-remove --only-shell chromium")
    assert engine.SETUP_COMMANDS["mermaid"].endswith("--version")
    assert len(set(engine.ASSET_PATHS)) == 27
    assert engine.NODE_FLOOR == (22, 13, 0)
    assert engine.TIMEOUT == 90
    assert engine.SETTLE_SECONDS == 2.0
    assert engine.MAX_SOURCE_BYTES == 5_000_000
    # The grace is the plan's promise, "SIGTERM to its group, SIGKILL after
    # 2 s" (plan 5.3): pinned here because the gap tests measure against the
    # constant itself, so a shrunk constant slips past them (fix-export-tests-C1-1).
    assert engine.STOP_GRACE_SECONDS == 2.0
    assert engine.MANAGED_DIRS == (".factory", ".worktrees", ".git")


def test_result_shape(project):
    result = engine.result(
        ok=True,
        rendered=True,
        source="a.md",
        output="a.pdf",
        deliverable="a.pdf",
        fmt="pdf",
        engine="pin",
    )
    assert set(result) == {
        "ok",
        "rendered",
        "source",
        "output",
        "deliverable",
        "format",
        "engine",
        "reason",
        "detail",
        "warnings",
        "bytes",
        "stopped",
    }
    assert result["bytes"] == 0  # a.pdf does not exist here
    empty = engine.result(
        ok=False,
        rendered=False,
        source="a.md",
        output="",
        deliverable="",
        fmt="pdf",
        engine="pin",
        reason="engine_failed",
    )
    assert empty["bytes"] == 0
    assert empty["warnings"] == []
    assert empty["stopped"] is False
