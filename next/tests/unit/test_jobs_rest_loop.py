"""``env start`` as one loop under one rule (plan jobs-rest.md 5.2, 7).

The environment is the template's: the stub ``curl`` is first on ``PATH``,
``HOME`` is under ``tmp_path``, and no test shortens a timer an expected
event must beat - waits end on the stub's file or a released lock. Unless a
test says otherwise the readiness look is switched off (``probe_tool``
answers ``None``, ``READY_SECONDS`` is 0), so the timing stays the settle
timing every other test of the unit assumes.
"""

from __future__ import annotations

import fcntl
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from tests.unit import _jobs_rest
from vsdd.gates import env, jobs
from vsdd.gates.env import start
from vsdd.gates.jobs import (
    _lock_held,
    _new_nonce,
    job_key,
    prune,
    root_of,
    stop_products,
)

RUN = "echo {port} > started.txt; echo $VSDD_PORT >> started.txt; sleep 30"

HOLD_LOCK = (
    "import fcntl, os, sys, time;"
    "fd = os.open(sys.argv[1], os.O_RDWR | os.O_CREAT);"
    "fcntl.flock(fd, fcntl.LOCK_EX); time.sleep(30)"
)

HELPER = Path(__file__).resolve().parent / "_jobs_helper.py"


@pytest.fixture
def root(tmp_path, monkeypatch):
    project = _jobs_rest.project(tmp_path, RUN)
    monkeypatch.setattr(env, "SETTLE_SECONDS", 0.3)
    monkeypatch.setattr(env, "READY_SECONDS", 0.0)
    monkeypatch.setattr(env, "probe_tool", lambda: None)
    yield project
    stop_products(project, grace=1.5)


def record_for(root: Path, subject: str) -> dict:
    key = job_key("env", subject, "")
    path = root_of(root) / ".factory" / "local" / "jobs" / f"{key}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def store_of_(root: Path) -> Path:
    return root_of(root) / ".factory" / "local" / "jobs"


class Spy:
    """``env.stop_products`` wrapped to count what the loop stops (7)."""

    def __init__(self, monkeypatch):
        self.calls: list[dict] = []
        self.stopped: list[list] = []
        original = env.stop_products

        def wrapped(*args, **kwargs):
            self.calls.append(kwargs)
            result = original(*args, **kwargs)
            self.stopped.append(result)
            return result

        monkeypatch.setattr(env, "stop_products", wrapped)

    @property
    def killed(self) -> int:
        return sum(len(one) for one in self.stopped)


def wait_for_settle(key: str, store: Path, timeout: float = 10.0) -> None:
    """Wait until a start call in flight wrote its starting record under S."""
    _jobs_rest.wait_until(
        lambda: _lock_held(store / f"{key}.settle.lock")
        and (store / f"{key}.json").exists(),
        timeout=timeout,
    )


# --- one rule: the calls of a subject run one at a time (C2-1, C2-2) ----------


def test_live_settler(root, monkeypatch):
    """A second start during the first's settle gets its pid, and the product
    is never stopped (step3-jobs-fix-4-C2-1)."""
    spy = Spy(monkeypatch)
    store = store_of_(root)
    key = job_key("env", "demo-1", "")
    outcomes: list = []

    def first_start() -> None:
        outcomes.append(start(root, "demo-1", _jobs_rest.caller("sess-1", "agent-1")))

    thread = threading.Thread(target=first_start)
    thread.start()
    wait_for_settle(key, store)
    second, code = start(root, "demo-1", _jobs_rest.caller("sess-2", "agent-2"))
    assert code == 0, second
    thread.join(timeout=15)
    assert outcomes, "the first start never returned"
    first, first_code = outcomes[0]
    assert first_code == 0, first
    assert second["pid"] == first["pid"]
    assert spy.killed == 0, "the settling product was stopped"
    time.sleep(0.3)
    os.kill(first["pid"], 0)


def test_stale_starting(root, monkeypatch):
    """A stale ``starting`` record under a start yet to clear it (C2-2): the
    overlapping call answers the first start's pid, with the stale record's
    commit at the head and at another commit both, and is never the reason
    its product dies."""
    store = store_of_(root)
    key = job_key("env", "demo-1", "")
    lock_path = store / f"{key}.lock"
    entered = threading.Event()

    original_clear = env._clear

    def delayed_clear(*args, **kwargs):
        entered.set()  # this start holds L, and has not cleared yet
        time.sleep(0.5)  # the overlapping start decides in this window
        return original_clear(*args, **kwargs)

    def dance(stale_commit: str) -> int:
        entered.clear()  # each leg waits for its own start's clear
        stale = {
            "v": 1,
            "key": key,
            "kind": "product",
            "command": RUN,
            "subject": "demo-1",
            "commit": stale_commit,
            "state": "starting",
            "created": "2026-01-01T00:00:00Z",
            "started": None,
            "finished": None,
            "pid": 999999,
            "nonce": "b" * 16,
            "session_id": "sess-A",
            "agent_id": "agent-A",
            "port": 28100,
            "url": "http://127.0.0.1:28100",
            "cwd": str(root / ".worktrees" / "_integration"),
        }
        store.mkdir(parents=True, exist_ok=True)
        (store / f"{key}.json").write_text(json.dumps(stale), encoding="utf-8")
        monkeypatch.setattr(env, "_clear", delayed_clear)
        outcomes: list = []

        def first_start() -> None:
            outcomes.append(start(root, "demo-1", _jobs_rest.caller("sess-1", "agent-1")))

        thread = threading.Thread(target=first_start)
        thread.start()
        wait_for_lock_taken(lock_path)
        assert entered.wait(5.0), "the first start never reached its clear"
        second, code = start(root, "demo-1", _jobs_rest.caller("sess-2", "agent-2"))
        assert code == 0, second
        thread.join(timeout=15)
        assert outcomes, "the first start never returned"
        first, first_code = outcomes[0]
        assert first_code == 0, first
        assert second["pid"] == first["pid"], "the overlap acted on the stale record"
        record = record_for(root, "demo-1")
        assert record["state"] == "running" and record["pid"] == first["pid"]
        time.sleep(0.3)
        os.kill(first["pid"], 0)
        return first["pid"]

    first_pid = dance("")  # a stale record with no commit at all
    stop_products(root, subject="demo-1", grace=1.5)
    _poll_gone(first_pid)
    head = env._head(root / ".worktrees" / "_integration")
    dance(head)  # the same stale record naming the worktree's head commit


def wait_for_lock_taken(path: Path, timeout: float = 10.0) -> None:
    """Wait until somebody holds the flock at ``path``."""
    _jobs_rest.wait_until(lambda: _lock_held(path), timeout=timeout)


# --- a killed call's orphan, and a holder the tool cannot stop ----------------


def test_dead_settler(root, monkeypatch):
    """A killed call's orphan is stopped by nonce and replaced (S3R-jobs-C1-2)."""
    spy = Spy(monkeypatch)
    helper = subprocess.Popen(
        [sys.executable, "-B", str(HELPER), "env-start", str(root), "demo-1"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        store = store_of_(root)
        key = job_key("env", "demo-1", "")
        deadline = time.monotonic() + 10
        record: dict = {}
        while time.monotonic() < deadline:
            try:
                record = record_for(root, "demo-1")
            except FileNotFoundError:
                record = {}
            if (
                record.get("state") == "starting"
                and isinstance(record.get("pid"), int)
                and _lock_held(store / f"{key}.settle.lock")
            ):
                break
            time.sleep(0.05)
        else:
            raise AssertionError("the settling start never wrote its record")
        helper.kill()  # the settling call dies; its product keeps the lock
        helper.wait(timeout=10)
        killed_pid = record["pid"]
        output, code = start(root, "demo-1", _jobs_rest.caller("sess-2", "agent-2"))
        assert code == 0, output
        assert output["pid"] != killed_pid
        assert spy.stopped and [s["subject"] for s in spy.stopped[0]] == ["demo-1"]
        _poll_gone(killed_pid)
        assert record_for(root, "demo-1")["state"] == "running"
    finally:
        if helper.poll() is None:
            helper.kill()


def test_lock_stays_held(root, monkeypatch):
    """A product that left its group is stopped once; when the lock stays
    held the call is refused, and never kills twice (5.2 row 5)."""
    store = store_of_(root)
    store.mkdir(parents=True, exist_ok=True)
    key = job_key("env", "demo-1", "")
    keeper = subprocess.Popen(["sleep", "30"], start_new_session=True)
    spy = Spy(monkeypatch)
    try:
        holder = _hold(store / f"{key}.lock")
        record = {
            "v": 1,
            "key": key,
            "kind": "product",
            "command": RUN,
            "subject": "demo-1",
            "commit": "",
            "state": "running",
            "created": "2026-01-01T00:00:00Z",
            "started": _nowish(),
            "finished": None,
            "pid": keeper.pid,
            "leader_start": jobs._leader_start_now(keeper.pid),
            "nonce": "c" * 16,
            "session_id": "sess-K",
            "agent_id": "agent-K",
            "port": 28100,
            "url": "http://127.0.0.1:28100",
            "cwd": str(root / ".worktrees" / "_integration"),
        }
        (store / f"{key}.json").write_text(json.dumps(record), encoding="utf-8")
        monkeypatch.setattr(env, "_STARTING_WAIT", 0.4)
        output, code = start(root, "demo-1", _jobs_rest.caller("sess-1", "agent-1"))
        assert code == 1, output
        assert "product lock stays held" in output["error"]
        assert len(spy.calls) == 1, "the loop stopped the same nonce again"
        _poll_gone(keeper.pid)  # the recorded group was killed by the one stop
        try:
            os.killpg(holder.pid, 0)
        except OSError:
            raise AssertionError("the escaped holder was killed")
    finally:
        keeper.kill()


def _hold(path: Path):
    """Spawn a holder of the flock at ``path``; the holder process."""
    holder = subprocess.Popen(
        [sys.executable, "-c", HOLD_LOCK, str(path)], start_new_session=True
    )
    wait_for_lock_taken(path)
    return holder


def _nowish() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _poll_gone(pid: int, timeout: float = 5.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not _alive(pid):
            return
        time.sleep(0.1)
    raise AssertionError(f"process {pid} is still alive")


def _alive(pid: int) -> bool:
    """True while the process runs; our own children are reaped first, so a
    killed ``sleep`` is not mistaken for a live one over its zombie."""
    try:
        done, _ = os.waitpid(pid, os.WNOHANG)
        if done == pid:
            return False  # reaped: it is gone
    except ChildProcessError:
        pass  # not our child; the probe and the state decide
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    probe = subprocess.run(
        ["/bin/ps", "-o", "stat=", "-p", str(pid)],
        capture_output=True, text=True, timeout=5, check=False,
    )
    return probe.returncode == 0 and not probe.stdout.strip().startswith("Z")


# --- the holders the tool cannot resolve (5.1) --------------------------------


def _shapes(root: Path, key: str) -> dict:
    base = {
        "v": 1,
        "key": key,
        "kind": "product",
        "command": RUN,
        "subject": "demo-1",
        "commit": "",
        "state": "starting",
        "created": "2026-01-01T00:00:00Z",
        "started": None,
        "finished": None,
        "pid": None,
        "nonce": "b" * 16,
        "session_id": "sess-A",
        "agent_id": "agent-A",
        "port": 28100,
        "url": "http://127.0.0.1:28100",
        "cwd": str(root / ".worktrees" / "_integration"),
    }
    other_key = dict(base, key="0" * 16)
    return {
        "absent": None,
        "not-json": None,
        "schema-broken": dict(base, state="posted"),
        "another-key": other_key,
        "starting-no-pid": base,
        "group-gone": dict(base, state="running", pid=999999),
    }


def test_unusable_holder(root, monkeypatch):
    """Six shapes of a holder the record cannot resolve: nothing stopped,
    the holder alive, the refusal after the wait (5.1)."""
    store = store_of_(root)
    store.mkdir(parents=True, exist_ok=True)
    key = job_key("env", "demo-1", "")
    shapes = _shapes(root, key)
    monkeypatch.setattr(env, "_STARTING_WAIT", 0.4)
    for name in ("absent", "not-json", "schema-broken", "another-key",
                 "starting-no-pid", "group-gone"):
        record = shapes[name]
        (store / f"{key}.json").unlink(missing_ok=True)
        if name == "not-json":
            (store / f"{key}.json").write_text("{oops", encoding="utf-8")
        elif record is not None:
            (store / f"{key}.json").write_text(json.dumps(record), encoding="utf-8")
        holder = _hold(store / f"{key}.lock")
        spy = Spy(monkeypatch)
        try:
            output, code = start(root, "demo-1", _jobs_rest.caller("sess-1", "agent-1"))
            assert code == 1, f"{name}: {output}"
            assert "product lock stays held" in output["error"]
            assert len(spy.calls) == 0, f"{name}: a stop was ordered"
            assert spy.killed == 0, f"{name}: something was stopped"
            try:
                os.kill(holder.pid, 0)
            except OSError:
                raise AssertionError(f"{name}: the holder was killed")
        finally:
            holder.kill()
            (store / f"{key}.lock").unlink(missing_ok=True)
            (store / f"{key}.json").unlink(missing_ok=True)
            (store / f"{key}.result.json").unlink(missing_ok=True)


def test_stop_matches_nonce(root, monkeypatch):
    """The stop the loop orders carries the nonce it read: a record that
    changed underneath is not signalled (D2)."""
    store = store_of_(root)
    store.mkdir(parents=True, exist_ok=True)
    key = job_key("env", "demo-1", "")
    keeper = subprocess.Popen(["sleep", "30"], start_new_session=True)
    try:
        holder = _hold(store / f"{key}.lock")
        del holder
        nonce = "d" * 16
        record = {
            "v": 1,
            "key": key,
            "kind": "product",
            "command": RUN,
            "subject": "demo-1",
            "commit": "",
            "state": "running",
            "created": "2026-01-01T00:00:00Z",
            "started": _nowish(),
            "finished": None,
            "pid": keeper.pid,
            "leader_start": jobs._leader_start_now(keeper.pid),
            "nonce": nonce,
            "session_id": "sess-K",
            "agent_id": "agent-K",
            "port": 28100,
            "url": "http://127.0.0.1:28100",
            "cwd": str(root / ".worktrees" / "_integration"),
        }
        (store / f"{key}.json").write_text(json.dumps(record), encoding="utf-8")
        monkeypatch.setattr(env, "_STARTING_WAIT", 0.4)

        original = jobs.stop_products
        seen: list = []
        first_alive: list = []

        def rewrites_nonce(*args, **kwargs):
            # The record changes between the loop's read and its stop: the
            # nonce the stop carries no longer names what is on the disk.
            current = dict(record, nonce="e" * 16)
            (store / f"{key}.json").write_text(json.dumps(current), encoding="utf-8")
            result = original(*args, **kwargs)
            seen.append(result)
            if len(seen) == 1:
                first_alive.append(_alive(keeper.pid))
            return result

        monkeypatch.setattr(env, "stop_products", rewrites_nonce)
        output, code = start(root, "demo-1", _jobs_rest.caller("sess-1", "agent-1"))
        assert code == 1, output
        assert "product lock stays held" in output["error"]
        # The first stop, carrying the nonce it read, matched nothing: the
        # live group was not signalled by it (D2). The next round read the
        # new nonce and stopped the product by it - a legitimate second stop.
        assert seen and seen[0] == [], "a stop fired at a nonce the record no longer carries"
        assert first_alive == [True], "the live group was signalled on a stale nonce"
        # The second round read the new nonce and stopped the product by it;
        # the lock itself is the escaped holder's, so the stop reports nothing
        # (a product whose lock is still held is not reported, D5).
        assert len(seen) == 2 and seen[1] == []
        _poll_gone(keeper.pid)  # stopped by the nonce the second read carried
    finally:
        keeper.kill()


def test_still_settling(root, monkeypatch):
    """S held past the wait is refusal 7; S freed inside the wait is taken
    and the start answers (D1)."""
    store = store_of_(root)
    store.mkdir(parents=True, exist_ok=True)
    key = job_key("env", "demo-1", "")
    settle = store / f"{key}.settle.lock"
    fd = os.open(settle, os.O_RDWR | os.O_CREAT, 0o644)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        # Unlock only in the timer: the finally below closes, and a second
        # close on a fast answer would raise (a released lock is unlocked).
        releaser = threading.Timer(0.5, lambda: fcntl.flock(fd, fcntl.LOCK_UN))
        releaser.daemon = True
        releaser.start()
        # Freed inside the wait: the lock is taken and the product answers.
        # With the wait taken out (S taken without waiting) this call would
        # refuse at once instead of answering (break of 7).
        output, code = start(root, "demo-1", _jobs_rest.caller("sess-1", "agent-1"))
        assert code == 0, output
        assert record_for(root, "demo-1")["state"] == "running"
        stop_products(root, subject="demo-1")
    finally:
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
        except OSError:
            pass
        os.close(fd)

    # Held past the wait (this subject's own settle lock): refusal 7.
    key2 = job_key("env", "demo-2", "")
    fd2 = os.open(store / f"{key2}.settle.lock", os.O_RDWR | os.O_CREAT, 0o644)
    try:
        fcntl.flock(fd2, fcntl.LOCK_EX)
        monkeypatch.setattr(env, "_STARTING_WAIT", 0.2)
        refused, code = start(root, "demo-2", _jobs_rest.caller("sess-1", "agent-1"))
        assert code == 1, refused
        assert "still settling" in refused["error"]
    finally:
        fcntl.flock(fd2, fcntl.LOCK_UN)
        os.close(fd2)


# --- the kill points (5.2) -----------------------------------------------------


def test_clears_stale(root):
    """A stale record with the lock free is cleared and the product launched,
    at the head commit and at another one (5.1)."""
    store = store_of_(root)
    store.mkdir(parents=True, exist_ok=True)
    key = job_key("env", "demo-1", "")
    for commit in ("", "0" * 40):
        stale = {
            "v": 1,
            "key": key,
            "kind": "product",
            "command": RUN,
            "subject": "demo-1",
            "commit": commit,
            "state": "running",
            "created": "2026-01-01T00:00:00Z",
            "started": None,
            "finished": None,
            "pid": 999999,
            "nonce": "b" * 16,
            "session_id": "sess-A",
            "agent_id": "agent-A",
            "port": 28100,
            "url": "http://127.0.0.1:28100",
            "cwd": str(root / ".worktrees" / "_integration"),
        }
        (store / f"{key}.json").write_text(json.dumps(stale), encoding="utf-8")
        (store / f"{key}.result.json").write_text("{}", encoding="utf-8")
        output, code = start(root, "demo-1", _jobs_rest.caller("sess-1", "agent-1"))
        assert code == 0, output
        assert output["pid"] != 999999
        record = record_for(root, "demo-1")
        assert record["state"] == "running" and record["pid"] == output["pid"]
        assert not (store / f"{key}.result.json").exists(), "the stale result was not cleared"
        stop_products(root, subject="demo-1")
        assert not (store / f"{key}.json").exists()


def test_head_unreadable(root, monkeypatch):
    """An unreadable head reads as the empty commit: a record with a commit is
    replaced, one with the empty commit is answered (step-3 D17). The break
    "an empty head never equal" makes the empty-head leg relaunch instead of
    answer, which is what this test must catch."""
    monkeypatch.setattr(env, "_head", lambda worktree: "")
    started, code = start(root, "demo-1", _jobs_rest.caller("sess-1", "agent-1"))
    assert code == 0, started
    record = record_for(root, "demo-1")
    assert record["commit"] == "" and record["pid"] == started["pid"]
    # The empty commit against the empty head: answered, not replaced.
    answered, code = start(root, "demo-1", _jobs_rest.caller("sess-2", "agent-2"))
    assert code == 0, answered
    assert answered["pid"] == started["pid"], (
        "an empty head was treated as never equal to the record's commit"
    )
    record["commit"] = "0" * 40
    (store_of_(root) / f"{record['key']}.json").write_text(json.dumps(record), encoding="utf-8")
    replaced, code = start(root, "demo-1", _jobs_rest.caller("sess-2", "agent-2"))
    assert code == 0, replaced
    assert replaced["pid"] != started["pid"], "the older commit was not replaced"
    _poll_gone(started["pid"])


def test_record_rewritten(root, monkeypatch):
    """An unlink landing between a start's writes is healed by the next write
    of the whole record (JR-3): every record the start writes is whole, so a
    write that merges only the pid fails this test at write time."""
    original = env._write_record
    from vsdd.schema import is_valid
    from vsdd.state.store import schema_of

    schema = schema_of("job-record")
    state = {"written": 0, "bad": []}

    def unlinks_then_validates(store_, key_, record):
        original(store_, key_, record)
        state["written"] += 1
        if not is_valid(record, schema):
            state["bad"].append(dict(record))
        if state["written"] == 1:
            # The stopper's unlink lands after the start's first write.
            (store_ / f"{key_}.json").unlink(missing_ok=True)

    monkeypatch.setattr(env, "_write_record", unlinks_then_validates)
    output, code = start(root, "demo-1", _jobs_rest.caller("sess-1", "agent-1"))
    assert code == 0, output
    assert state["bad"] == [], f"a partial record was written: {state['bad']}"
    record = record_for(root, "demo-1")
    assert is_valid(record, schema_of("job-record")), "the healed record lost its fields"
    assert record["pid"] == output["pid"] and record["nonce"]


def test_kills_nothing_written(root):
    """A kill after S or L were taken leaves nothing: the next start launches."""
    output, code = start(root, "demo-1", _jobs_rest.caller("sess-1", "agent-1"))
    assert code == 0, output
    record = record_for(root, "demo-1")
    assert record["state"] == "running"


def test_kills_before_fork(root):
    """A kill after the starting record, before the fork: a stale record, a
    free lock - cleared, launched."""
    store = store_of_(root)
    store.mkdir(parents=True, exist_ok=True)
    key = job_key("env", "demo-1", "")
    stale = {
        "v": 1,
        "key": key,
        "kind": "product",
        "command": RUN,
        "subject": "demo-1",
        "commit": "",
        "state": "starting",
        "created": "2026-01-01T00:00:00Z",
        "started": None,
        "finished": None,
        "pid": None,
        "nonce": "b" * 16,
        "session_id": "sess-A",
        "agent_id": "agent-A",
        "port": 28100,
        "url": "http://127.0.0.1:28100",
        "cwd": str(root / ".worktrees" / "_integration"),
    }
    (store / f"{key}.json").write_text(json.dumps(stale), encoding="utf-8")
    output, code = start(root, "demo-1", _jobs_rest.caller("sess-1", "agent-1"))
    assert code == 0, output
    assert output["pid"] > 0
    assert record_for(root, "demo-1")["pid"] == output["pid"]


def test_kills_pid_unwritten(root, monkeypatch):
    """A kill after the fork, before the pid is written: an orphan the tool
    cannot name holds L; the limit of JR-1 is refusal 8, and nothing is killed."""
    store = store_of_(root)
    store.mkdir(parents=True, exist_ok=True)
    key = job_key("env", "demo-1", "")
    stale = {
        "v": 1,
        "key": key,
        "kind": "product",
        "command": RUN,
        "subject": "demo-1",
        "commit": "",
        "state": "starting",
        "created": "2026-01-01T00:00:00Z",
        "started": None,
        "finished": None,
        "pid": None,
        "nonce": "b" * 16,
        "session_id": "sess-A",
        "agent_id": "agent-A",
        "port": 28100,
        "url": "http://127.0.0.1:28100",
        "cwd": str(root / ".worktrees" / "_integration"),
    }
    (store / f"{key}.json").write_text(json.dumps(stale), encoding="utf-8")
    holder = _hold(store / f"{key}.lock")
    spy = Spy(monkeypatch)
    monkeypatch.setattr(env, "_STARTING_WAIT", 0.4)
    try:
        output, code = start(root, "demo-1", _jobs_rest.caller("sess-1", "agent-1"))
        assert code == 1, output
        assert "product lock stays held" in output["error"]
        assert spy.killed == 0, "an unnamed orphan was stopped"
        try:
            os.kill(holder.pid, 0)
        except OSError:
            raise AssertionError("the orphan was killed")
    finally:
        holder.kill()


def test_kills_after_running(root):
    """A kill after the running record: a recorded product - the next start
    answers it."""
    first, code = start(root, "demo-1", _jobs_rest.caller("sess-1", "agent-1"))
    assert code == 0, first
    second, code = start(root, "demo-1", _jobs_rest.caller("sess-2", "agent-2"))
    assert code == 0, second
    assert second["pid"] == first["pid"]


# --- the locks the loop trusts (D1, D7) ----------------------------------------


def test_take_lock(root, monkeypatch):
    """The lock taken is the path's inode: an ``_acquire`` that lands on a
    file unlinked under us is not the lock the path now names (fact 1)."""
    store = store_of_(root)
    store.mkdir(parents=True, exist_ok=True)
    path = store / "fact.lock"
    path.write_bytes(b"")
    original = jobs._acquire
    state = {"first": True}

    def unlinks_once(fd):
        if state["first"]:
            state["first"] = False
            try:
                path.unlink()
            except OSError:
                pass
        return original(fd)

    monkeypatch.setattr(jobs, "_acquire", unlinks_once)
    fd = jobs.take_lock(path, wait=1.0)
    assert fd is not None, "the lock was never taken"
    try:
        mine = os.fstat(fd)
        target = os.stat(path)
        assert (mine.st_dev, mine.st_ino) == (target.st_dev, target.st_ino), (
            "the descriptor names an inode the path does not"
        )
        assert jobs.take_lock(path, wait=0.0) is None, "a taken lock was taken again"
    finally:
        os.close(fd)


def test_prune_settling_key(root, monkeypatch):
    """A key whose settle lock is held is left whole by prune, old as it is (D7)."""
    store = store_of_(root)
    store.mkdir(parents=True, exist_ok=True)
    old = time.time() - 30 * 86400
    for name in ("settled", "freetosweep"):
        key = job_key("env", name, "")
        record = {
            "v": 1,
            "key": key,
            "kind": "product",
            "command": RUN,
            "subject": name,
            "commit": "",
            "state": "running",
            "created": "2026-01-01T00:00:00Z",
            "started": None,
            "finished": None,
            "pid": 999999,
            "nonce": _new_nonce(),
            "session_id": None,
            "agent_id": None,
            "port": 28100,
            "url": "http://127.0.0.1:28100",
            "cwd": str(root / ".worktrees" / "_integration"),
        }
        (store / f"{key}.json").write_text(json.dumps(record), encoding="utf-8")
        (store / f"{key}.log").write_text("log\n", encoding="utf-8")
        (store / f"{key}.lock").write_bytes(b"")
        for suffix in (".json", ".log", ".lock"):
            os.utime(store / f"{key}{suffix}", (old, old))
        if name == "settled":
            # The settle lock file is created next (O_CREAT) and must be as
            # old as the key: only its held flock may protect the key (D7),
            # never the file's own fresh mtime.
            settle_path = store / f"{key}.settle.lock"
            settle_path.write_bytes(b"")
            os.utime(settle_path, (old, old))
    fd = os.open(store / f"{job_key('env', 'settled', '')}.settle.lock", os.O_RDWR | os.O_CREAT, 0o644)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        removed = prune(root, days=7)
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)
    kept = job_key("env", "settled", "")
    swept = job_key("env", "freetosweep", "")
    assert kept not in removed and swept in removed
    assert (store / f"{kept}.json").exists(), "the settling key's files went"
    assert (store / f"{kept}.lock").exists()
    assert not (store / f"{swept}.json").exists()


# --- the wave checks' leftovers (WB-wave-checks-4) ------------------------------


def test_tmp_swept(root):
    """A ``_tmp-`` tree and temporary files whose job is gone for good go; the
    ones of a job the store still names stay (WB-wave-checks-4). The gone tree
    is a registered worktree, and the sweep removes it the wave gate's way, so
    no registration is left behind (WR-jobs-rest-4). Only a candidate older
    than the retention cutoff is swept: a fresh orphan tree and a fresh
    temporary file of a job gone for good survive, so a brand-new neighbour of
    a fresh store is never mistaken for a swept one."""
    store = store_of_(root)
    store.mkdir(parents=True, exist_ok=True)
    living = "ab" * 8
    gone = "cd" * 8
    fresh = "ef" * 8
    (store / f"{living}.json").write_text("{}", encoding="utf-8")
    local_tmp = root_of(root) / ".factory" / "local" / "tmp"
    local_tmp.mkdir(parents=True, exist_ok=True)
    (local_tmp / f"{living}.check.json").write_text("{}", encoding="utf-8")
    (local_tmp / f"{gone}.check.json").write_text("{}", encoding="utf-8")
    (local_tmp / f"{fresh}.check.json").write_text("{}", encoding="utf-8")
    trees = root_of(root) / ".worktrees"
    (trees / f"_tmp-mutation-{living}").mkdir(parents=True, exist_ok=True)
    (trees / f"_tmp-mutation-{living}" / "marker.txt").write_text("x", encoding="utf-8")
    subprocess.run(
        ["git", "-C", str(root), "worktree", "add", "--detach",
         str(trees / f"_tmp-mutation-{gone}")],
        check=True, capture_output=True, text=True, timeout=60,
    )
    (trees / f"_tmp-mutation-{fresh}").mkdir(parents=True, exist_ok=True)
    (trees / f"_tmp-mutation-{fresh}" / "marker.txt").write_text("x", encoding="utf-8")
    (trees / "_integration").mkdir(parents=True, exist_ok=True)  # never swept
    old = time.time() - 30 * 86400  # past the 7-day cutoff of the sweep
    os.utime(local_tmp / f"{gone}.check.json", (old, old))
    os.utime(trees / f"_tmp-mutation-{gone}", (old, old))
    prune(root)
    assert (local_tmp / f"{living}.check.json").exists()
    assert not (local_tmp / f"{gone}.check.json").exists()
    assert (trees / f"_tmp-mutation-{living}").exists()
    assert not (trees / f"_tmp-mutation-{gone}").exists()
    assert (trees / "_integration").exists()
    # Fresh, unaged orphans of a job gone for good: only age brings the sweep.
    assert (local_tmp / f"{fresh}.check.json").exists(), "an unaged temporary file was swept"
    assert (trees / f"_tmp-mutation-{fresh}").exists(), "an unaged orphan tree was swept"
    # The registered worktree is gone by more than its directory: the
    # registration is too (the sweep prunes, the wave gate's way).
    listing = subprocess.run(
        ["git", "-C", str(root), "worktree", "list", "--porcelain"],
        check=True, capture_output=True, text=True, timeout=60,
    ).stdout
    assert f"_tmp-mutation-{gone}" not in listing, (
        "the swept worktree's registration was left behind"
    )


def test_tmp_sweep_judges_the_store_at_that_moment(root, monkeypatch):
    """The sweep judges each candidate against the store at that moment, not
    the snapshot prune took first: a job that attached while prune ran keeps
    its tree and its outputs (WB-wave-checks-4, WR-jobs-rest-4)."""
    store = store_of_(root)
    store.mkdir(parents=True, exist_ok=True)
    late = "ef" * 8  # attaches while prune runs: the snapshot misses it
    gone = "ab" * 8  # gone for good
    local_tmp = root_of(root) / ".factory" / "local" / "tmp"
    local_tmp.mkdir(parents=True, exist_ok=True)
    trees = root_of(root) / ".worktrees"
    trees.mkdir(parents=True, exist_ok=True)
    old = time.time() - 30 * 86400
    (local_tmp / f"{late}.check.json").write_text("{}", encoding="utf-8")
    (local_tmp / f"{gone}.check.json").write_text("{}", encoding="utf-8")
    os.utime(local_tmp / f"{late}.check.json", (old, old))
    os.utime(local_tmp / f"{gone}.check.json", (old, old))
    for key in (late, gone):
        tree = trees / f"_tmp-mutation-{key}"
        tree.mkdir(parents=True, exist_ok=True)
        (tree / "keep.txt").write_text("x", encoding="utf-8")
        os.utime(tree, (old, old))

    original = jobs._key_paths

    def snapshot_with_late_attach(a_store):
        keys = original(a_store)
        # The record lands after the snapshot, as an attach during prune's
        # loop does: the key is live again by the time the sweep judges.
        (a_store / f"{late}.json").write_text("{}", encoding="utf-8")
        return keys

    monkeypatch.setattr(jobs, "_key_paths", snapshot_with_late_attach)
    prune(root, days=7)
    assert (local_tmp / f"{late}.check.json").exists(), (
        "a job attached during prune lost its temporary output"
    )
    assert (trees / f"_tmp-mutation-{late}").exists(), (
        "a job attached during prune lost its tree"
    )
    assert not (local_tmp / f"{gone}.check.json").exists()
    assert not (trees / f"_tmp-mutation-{gone}").exists()


def test_take_lock_retries_an_inode_swap_at_zero_wait(root, monkeypatch):
    """With ``wait=0`` an inode mismatch is tried again at once, not read as
    a refusal: a lock whose path was replaced under the opener is had when
    the path's own inode is free (3.2, WR-jobs-rest-5)."""
    store = store_of_(root)
    store.mkdir(parents=True, exist_ok=True)
    path = store / "swap.lock"
    path.write_bytes(b"")
    spare = store / "swap.spare"
    original = jobs._acquire
    state = {"swapped": False}

    def swaps_once(fd):
        result = original(fd)
        if not state["swapped"]:
            state["swapped"] = True
            spare.write_bytes(b"")
            os.replace(spare, path)  # the path now names another inode
        return result

    monkeypatch.setattr(jobs, "_acquire", swaps_once)
    fd = jobs.take_lock(path, wait=0.0)
    assert fd is not None, "a free lock was read as None because the path swapped"
    try:
        mine = os.fstat(fd)
        target = os.stat(path)
        assert (mine.st_dev, mine.st_ino) == (target.st_dev, target.st_ino)
    finally:
        os.close(fd)


def test_start_on_a_read_only_store_raises(root):
    """The ``OSError`` of an unwritable store leaves ``start``, as 3.1
    promises: ``take_lock`` no longer swallows it as a held lock
    (WR-jobs-rest-5)."""
    store = store_of_(root)
    store.mkdir(parents=True, exist_ok=True)
    os.chmod(store, 0o500)
    try:
        with pytest.raises(OSError):
            start(root, "demo-1", _jobs_rest.caller("sess-1", "agent-1"))
    finally:
        os.chmod(store, 0o755)


def test_prune_leaves_a_settle_lock_taken_between_probe_and_delete(root, monkeypatch):
    """prune's probe said the settle lock was free, a start took it in the
    moment after, and the deletion must not bare-unlink it: the key stays
    whole, and a second start cannot settle beside the first (D7,
    WR-jobs-rest-3)."""
    store = store_of_(root)
    store.mkdir(parents=True, exist_ok=True)
    key = job_key("env", "settled", "")
    record = {
        "v": 1,
        "key": key,
        "kind": "product",
        "command": RUN,
        "subject": "demo-1",
        "commit": "",
        "state": "starting",
        "created": "2026-01-01T00:00:00Z",
        "started": None,
        "finished": None,
        "pid": 999999,
        "nonce": "b" * 16,
        "session_id": None,
        "agent_id": None,
        "port": 28100,
        "url": "http://127.0.0.1:28100",
        "cwd": str(root / ".worktrees" / "_integration"),
    }
    (store / f"{key}.json").write_text(json.dumps(record), encoding="utf-8")
    (store / f"{key}.log").write_text("log\n", encoding="utf-8")
    (store / f"{key}.lock").write_bytes(b"")
    old = time.time() - 30 * 86400
    for name in (f"{key}.json", f"{key}.log", f"{key}.lock"):
        os.utime(store / name, (old, old))
    settle_path = store / f"{key}.settle.lock"
    fd = os.open(settle_path, os.O_RDWR | os.O_CREAT, 0o644)
    fcntl.flock(fd, fcntl.LOCK_EX)
    # The settle lock file is aged with the rest of the key: only its held
    # flock may protect the key, never the file's own fresh mtime - else
    # prune's retirement is never reached and the test cannot fail (D7,
    # WR-jobs-rest-3).
    os.utime(settle_path, (old, old))

    original = jobs._lock_held

    def blind_to_settle(path):
        if path == settle_path:
            return False  # the probe's blind moment: S is really held below
        return original(path)

    monkeypatch.setattr(jobs, "_lock_held", blind_to_settle)
    try:
        removed = prune(root, days=7)
        assert removed == [], "a key whose settle lock was taken mid-prune was retired"
        assert settle_path.exists(), "prune unlinked the settle lock a start call holds"
        assert (store / f"{key}.json").exists(), "prune deleted the key of a live settler"
        assert _lock_held(settle_path), "the settle lock this process holds was lost"
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)


def test_prune_leaves_a_key_whose_cmd_lock_is_held(root):
    """An aged key whose cmd lock a live command's tree still holds is left
    whole: prune skips the key, and the cmd lock's own path stays (D7,
    WR-jobs-rest-3)."""
    store = store_of_(root)
    store.mkdir(parents=True, exist_ok=True)
    key = job_key("env", "busy", "")
    record = {
        "v": 1,
        "key": key,
        "kind": "product",
        "command": RUN,
        "subject": "demo-1",
        "commit": "",
        "state": "running",
        "created": "2026-01-01T00:00:00Z",
        "started": None,
        "finished": None,
        "pid": 999999,
        "nonce": "b" * 16,
        "session_id": None,
        "agent_id": None,
        "port": 28100,
        "url": "http://127.0.0.1:28100",
        "cwd": str(root / ".worktrees" / "_integration"),
    }
    (store / f"{key}.json").write_text(json.dumps(record), encoding="utf-8")
    (store / f"{key}.log").write_text("log\n", encoding="utf-8")
    (store / f"{key}.lock").write_bytes(b"")
    cmd_path = store / f"{key}.cmd.lock"
    cmd_path.write_bytes(b"")
    old = time.time() - 30 * 86400
    for name in (f"{key}.json", f"{key}.log", f"{key}.lock", f"{key}.cmd.lock"):
        os.utime(store / name, (old, old))
    # Another descriptor - the live command's - holds the cmd lock.
    fd = os.open(cmd_path, os.O_RDWR)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        removed = prune(root, days=7)
        assert removed == [], "a key whose cmd lock is held was retired"
        assert (store / f"{key}.json").exists(), "prune deleted a key a command speaks for"
        assert (store / f"{key}.log").exists()
        assert (store / f"{key}.lock").exists()
        assert cmd_path.exists(), "prune unlinked the cmd lock a live command holds"
        assert _lock_held(cmd_path), "the cmd lock this process holds was disturbed"
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)
