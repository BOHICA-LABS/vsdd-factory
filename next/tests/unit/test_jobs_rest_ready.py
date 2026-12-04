"""The readiness look of ``env start`` (plan jobs-rest.md 5.1, D3, D4, D6).

The stub ``curl`` answers by file: the product's own ``up-$VSDD_PORT`` is the
event the watch waits for, so no test shortens a timer an expected event must
beat. ``READY_SECONDS`` is shortened only where the event is expected never
to come.
"""

from __future__ import annotations

import fcntl
import os
import random
import shutil
import sys
import time
from pathlib import Path

import pytest

from tests.unit import _jobs_rest
from vsdd.gates import env
from vsdd.gates.env import start
from vsdd.gates.jobs import stop_products


@pytest.fixture
def root(tmp_path, monkeypatch):
    project = _jobs_rest.project(tmp_path, _jobs_rest.listen_run(tmp_path / "stub"))
    yield project
    stop_products(project, grace=1.5)


def _stub(tmp_path, monkeypatch, mode: str) -> Path:
    stubs = tmp_path / "stub"
    _jobs_rest.stub_curl(stubs, mode)
    _jobs_rest.put_on_path(monkeypatch, stubs)
    return stubs


def test_answers_ends_watch(root, tmp_path, monkeypatch):
    """An answer ends the watch: ``ready`` true long before the settle
    window of sixty seconds has passed."""
    _stub(tmp_path, monkeypatch, "upfile")
    monkeypatch.setattr(env, "SETTLE_SECONDS", 60.0)
    began = time.monotonic()
    output, code = start(root, "demo-1", _jobs_rest.caller("sess-1", "agent-1"))
    elapsed = time.monotonic() - began
    assert code == 0, output
    assert output["ready"] is True
    assert elapsed < 60.0, "the watch ran out the settle window despite the answer"
    calls = (tmp_path / "stub" / "calls.txt").read_text().splitlines()
    assert calls, "the watch never asked the stub"


def test_unanswered(root, tmp_path, monkeypatch):
    """A product that never answers, one whose look hangs, and a machine
    without ``curl``: exit 0, ``ready`` false, the log line of 5.1. The
    product outlives every watch by minutes, so its exit can never race the
    readiness event; the event the waits wait for is the expiry itself."""
    from tests.unit._repo import set_keys

    set_keys(root, "commands", run="exec sleep 300")
    _stub(tmp_path, monkeypatch, "never")
    monkeypatch.setattr(env, "READY_SECONDS", 1.0)
    monkeypatch.setattr(env, "SETTLE_SECONDS", 0.3)  # the expiry at 1 s ends the watch
    output, code = start(root, "demo-1", _jobs_rest.caller("sess-1", "agent-1"))
    assert code == 0, output
    assert output["ready"] is False
    log = Path(output["log"]).read_text(encoding="utf-8")
    assert "# not ready: http://127.0.0.1:28100 did not answer in 1 s (last curl exit 7)" in log
    stop_products(root, subject="demo-1")

    hang_dir = tmp_path / "hang-stub"
    _jobs_rest.stub_curl(hang_dir, "hang")
    monkeypatch.setenv("PATH", f"{hang_dir}{os.pathsep}{os.environ.get('PATH', '')}")
    output, code = start(root, "demo-2", _jobs_rest.caller("sess-1", "agent-1"))
    assert code == 0, output
    assert output["ready"] is False
    log = Path(output["log"]).read_text(encoding="utf-8")
    assert "# not ready: http://127.0.0.1:28100 did not answer in 1 s (last curl exit unknown)" in log
    stop_products(root, subject="demo-2")

    monkeypatch.setattr(env, "probe_tool", lambda: None)
    output, code = start(root, "demo-3", _jobs_rest.caller("sess-1", "agent-1"))
    assert code == 0, output
    assert output["ready"] is False
    log = Path(output["log"]).read_text(encoding="utf-8")
    assert "# readiness not measured: curl was not found on PATH" in log


def test_joined_looks_once(root, tmp_path, monkeypatch):
    """The answer from the running record looks once, now (D3)."""
    _stub(tmp_path, monkeypatch, "upfile")
    monkeypatch.setattr(env, "SETTLE_SECONDS", 60.0)
    first, code = start(root, "demo-1", _jobs_rest.caller("sess-1", "agent-1"))
    assert code == 0, first
    calls = (tmp_path / "stub" / "calls.txt").read_text().splitlines()
    assert calls, "the first start never looked"
    before = len(calls)
    second, code = start(root, "demo-1", _jobs_rest.caller("sess-2", "agent-2"))
    assert code == 0, second
    assert second["pid"] == first["pid"]
    after = (tmp_path / "stub" / "calls.txt").read_text().splitlines()
    assert len(after) == before + 1, "the joined answer looked more than once"


def test_port_choice(root, tmp_path, monkeypatch):
    """The port is the lowest neither a live product record holds nor a look
    answers: held ports are passed over as records, answering ones as looks,
    and neither is an attempt of the three (D4)."""
    _stub(tmp_path, monkeypatch, "upfile")
    monkeypatch.setattr(env, "SETTLE_SECONDS", 0.3)
    monkeypatch.setattr(env, "READY_SECONDS", 2.0)
    stubs = tmp_path / "stub"

    output, code = start(root, "demo-1", _jobs_rest.caller("sess-1", "agent-1"))
    assert code == 0, output
    assert output["port"] == 28100

    # 28100 held by a live product of another subject: 28101 is picked (D4).
    # The held product's own up-file goes: the held port must not answer, so
    # the pass-over can only be the record exclusion's work (WR-jobs-rest-8).
    (stubs / "up-28100").unlink()
    output, code = start(root, "demo-2", _jobs_rest.caller("sess-1", "agent-1"))
    assert code == 0, output
    assert output["port"] == 28101, output
    log = Path(output["log"]).read_text(encoding="utf-8")
    assert "# port 28100 was already answering; passed over" not in log, (
        "a held record was passed over by the look, not by the record exclusion"
    )
    stop_products(root, subject="demo-2")
    (stubs / "up-28101").unlink()  # demo-2's product answered by its own up-file

    # 28100 held by nobody's record, answering: the fresh launch passes it
    # over, and the pass-over is no attempt of the three (D4).
    (stubs / "up-28100").touch()
    stop_products(root, subject="demo-1")
    output, code = start(root, "demo-1", _jobs_rest.caller("sess-1", "agent-1"))
    assert code == 0, output
    assert output["port"] == 28101, output
    log = Path(output["log"]).read_text(encoding="utf-8")
    assert "# port 28100 was already answering; passed over" in log
    stop_products(root, subject="demo-1")
    (stubs / "up-28100").unlink()

    # 28100 held by demo-1's record and 28101 answering: 28102 (D4). The held
    # product's own up-file goes first: the held port must not answer, so the
    # pass-over can only be the record exclusion's work (WR-jobs-rest-8).
    output, code = start(root, "demo-1", _jobs_rest.caller("sess-1", "agent-1"))
    assert code == 0, output
    assert output["port"] == 28100
    (stubs / "up-28100").unlink()
    (stubs / "up-28101").touch()
    output, code = start(root, "demo-2", _jobs_rest.caller("sess-1", "agent-1"))
    assert code == 0, output
    assert output["port"] == 28102, output
    log = Path(output["log"]).read_text(encoding="utf-8")
    assert "# port 28101 was already answering; passed over" in log
    assert "# port 28100 was already answering; passed over" not in log, (
        "a held record was passed over by the look, not by the record exclusion"
    )
    stop_products(root, subject="demo-2")
    (stubs / "up-28101").unlink()

    stop_products(root, subject="demo-1")  # every port free, every one answering
    for port in range(28100, 28200):
        (stubs / f"up-{port}").touch()
    output, code = start(root, "demo-2", _jobs_rest.caller("sess-1", "agent-1"))
    assert code == 1, output
    assert "no port is free in 28100-28199" in output["error"]
    # The refusal keeps the log it names, passed-over ports included
    # (WR-jobs-rest-12): the record goes, the evidence stays.
    assert Path(output["log"]).exists(), "the refusal deleted the log it named"
    log = Path(output["log"]).read_text(encoding="utf-8")
    assert "# port 28100 was already answering; passed over" in log
    stop_products(root, subject="demo-1")


def _run_for(stubs: Path, exits: set[int]) -> str:
    """A run command that exits on the named ports and serves the rest."""
    doors = "".join(f'if [ "$VSDD_PORT" = {port} ]; then exit 1; fi; ' for port in sorted(exits))
    return doors + f"echo $$ >> started.txt; : > {_jobs_rest.quoted(stubs)}/up-$VSDD_PORT; exec sleep 60"


def test_three_in_all(root, tmp_path, monkeypatch):
    """Exits count launches, passed-over ports do not: one exit lands on the
    next port, three exits are refusal 4 (D4, D3)."""
    _stub(tmp_path, monkeypatch, "upfile")
    monkeypatch.setattr(env, "SETTLE_SECONDS", 0.3)
    stubs = tmp_path / "stub"

    from tests.unit._repo import set_keys

    def clear_up_files() -> None:
        for leftover in stubs.glob("up-*"):
            leftover.unlink()

    set_keys(root, "commands", run=_run_for(stubs, {28100}))
    output, code = start(root, "demo-1", _jobs_rest.caller("sess-1", "agent-1"))
    assert code == 0, output
    assert output["port"] == 28101, output
    stop_products(root, subject="demo-1")
    clear_up_files()

    set_keys(root, "commands", run=_run_for(stubs, {28100, 28101}))
    output, code = start(root, "demo-1", _jobs_rest.caller("sess-1", "agent-1"))
    assert code == 0, output
    assert output["port"] == 28102, output
    stop_products(root, subject="demo-1")
    clear_up_files()

    set_keys(root, "commands", run=_run_for(stubs, {28100, 28101, 28102}))
    output, code = start(root, "demo-1", _jobs_rest.caller("sess-1", "agent-1"))
    assert code == 1, output
    assert "exited with 1 on three ports" in output["error"]

    # A port the look passed over is not one of the three: 28100 answers, the
    # command exits on 28101 and 28102, the product lands on 28103.
    (stubs / "up-28100").touch()
    set_keys(root, "commands", run=_run_for(stubs, {28101, 28102}))
    output, code = start(root, "demo-1", _jobs_rest.caller("sess-1", "agent-1"))
    assert code == 0, output
    assert output["port"] == 28103, output
    stop_products(root, subject="demo-1")


#: The spans of the repair of ORCH-179: the test runs in the three-port
#: span ``[low, low + 2]`` of one of the lows 28130, 28133, ..., 28196 --
#: inside the range the shipped ``env-result`` schema answers on (its
#: ``port`` is bounded to 28100 to 28199) and clear of the lowest ports,
#: which unfixed trees and real products take first.
SPAN_FIRST = 28130
SPAN_LAST = 28196
SPAN_STEP = 3
SPAN_LOCK_DIR = Path("/tmp/vsdd-factory-tests")

#: The descriptors of the spans this process holds; the ``span_door``
#: fixture closes them at the test's end.
HELD_SPANS: list = []


def _free_span_low() -> int:
    """The low port of the three-port span this test runs in (finding
    ORCH-179): the first of the spans 28130, 28133, ..., 28196 whose lock
    file ``/tmp/vsdd-factory-tests/real-curl-span-<low>.lock`` this line
    can hold an exclusive flock of (``LOCK_EX | LOCK_NB``), walked from a
    random start, the descriptor held to the test's end (the ``span_door``
    fixture closes it). Two lines of the suite that run the test at the
    same moment on one machine therefore never take one span, the way two
    draws of a free port can. The span stays inside 28100 to 28199, the
    bound the shipped ``env-result`` schema's ``port`` answers on (its
    ``port`` is bounded to that range, so a start on a port outside the
    product's own range fails the answer's validation, measured 2026-12-03
    at the start's own check), and the walk starts at 28130 to keep clear
    of the lowest ports."""
    SPAN_LOCK_DIR.mkdir(parents=True, exist_ok=True)
    lows = list(range(SPAN_FIRST, SPAN_LAST + 1, SPAN_STEP))
    first = random.randrange(len(lows))
    refused = ""
    for offset in range(len(lows)):
        low = lows[(first + offset) % len(lows)]
        door = open(SPAN_LOCK_DIR / f"real-curl-span-{low}.lock", "a",
                    encoding="utf-8")
        try:
            fcntl.flock(door, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as err:
            refused = f"{low}: {err}"
            door.close()
            continue
        HELD_SPANS.append(door)
        return low
    raise AssertionError(
        f"every span {SPAN_FIRST} to {SPAN_LAST} of the repair of ORCH-179 "
        f"is held by another line ({refused})")


@pytest.fixture
def span_door():
    """The finalizer of the span locks: a descriptor ``_free_span_low``
    holds is kept to the test's end and closed here (finding ORCH-179)."""
    yield HELD_SPANS
    while HELD_SPANS:
        HELD_SPANS.pop().close()


@pytest.mark.skipif(shutil.which("curl") is None, reason="curl is not installed")
def test_real_curl(root, tmp_path, monkeypatch, span_door):
    """Fact 3 against the real ``curl``: a serving product answers, silence
    does not. A dead proxy is set, never deleted, so the look is proven with
    proxy variables standing and ``--noproxy`` shielding it
    (WR-jobs-rest-8). The test runs in a port span of its own, taken by the
    locked span of :func:`_free_span_low` -- exclusive to this line on the
    machine -- and set on the module in process, so the two products of
    this test answer nobody else's server (finding ORCH-179)."""
    for name in ("http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY"):
        monkeypatch.setenv(name, "http://127.0.0.1:9")  # a dead proxy: nothing listens there
    monkeypatch.setattr(env, "READY_SECONDS", 5.0)
    monkeypatch.setattr(env, "SETTLE_SECONDS", 60.0)
    port = _free_span_low()
    monkeypatch.setattr(env, "_PORT_LOW", port)
    monkeypatch.setattr(env, "_PORT_HIGH", port + 2)
    from tests.unit._repo import set_keys

    set_keys(root, "commands", run=f'exec {sys.executable} -m http.server "$VSDD_PORT"')
    output, code = start(root, "demo-1", _jobs_rest.caller("sess-1", "agent-1"))
    assert code == 0, output
    assert output["ready"] is True, output
    stop_products(root, subject="demo-1")

    set_keys(root, "commands", run="exec sleep 300")
    quiet, code = start(root, "demo-2", _jobs_rest.caller("sess-1", "agent-1"))
    assert code == 0, quiet
    assert quiet["ready"] is False, quiet
    stop_products(root, subject="demo-2")
