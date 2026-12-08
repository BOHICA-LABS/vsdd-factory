"""Twelve processes making one start call at once (plan jobs-rest.md 1.4 row 3).

One product ever started; every call answers it. The storm runs on real
processes, not threads: each caller is its own interpreter, as the agents'
calls are. Bound: 150 seconds.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from tests.unit import _jobs_rest
from vsdd.gates import jobs
from vsdd.gates.jobs import job_key, product_ports, stop_products

CALLER = """
import json, sys
sys.path.insert(0, {plugin!r})
from vsdd.gates.env import start

subject, root = sys.argv[1], sys.argv[2]
caller = {{"session_id": "sess-storm", "agent_id": "agent-" + sys.argv[3], "agent_type": "clerk", "cwd": "/"}}
output, code = start(root, subject, caller)
print(json.dumps({{"code": code, "output": output}}))
"""

HOLDER = (
    "import fcntl, os, sys, time;"
    "fd = os.open(sys.argv[1], os.O_RDWR | os.O_CREAT);"
    "fcntl.flock(fd, fcntl.LOCK_EX); time.sleep(30)"
)


def _storm(root: Path, how_many: int = 12) -> list[dict]:
    plugin = str(Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "py")
    program = CALLER.format(plugin=plugin)
    processes = [
        subprocess.Popen(
            [sys.executable, "-B", "-c", program, "demo-1", str(root), str(n)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        for n in range(how_many)
    ]
    answers = []
    for process in processes:
        out, err = process.communicate(timeout=150)
        assert process.returncode == 0, f"a caller crashed: {err}"
        answers.append(json.loads(out.strip().splitlines()[-1]))
    return answers


def _assert_one_product(root: Path, answers: list[dict]) -> None:
    codes = {one["code"] for one in answers}
    assert codes == {0}, answers
    pids = {one["output"]["pid"] for one in answers}
    ports = {one["output"]["port"] for one in answers}
    assert len(pids) == 1, f"two products started: {pids}"
    assert len(ports) == 1, f"two ports claimed: {ports}"
    started = (root / ".worktrees" / "_integration" / "started.txt").read_text().splitlines()
    # One product: one line from {port}, one from $VSDD_PORT (both spellings
    # reached the command).
    assert len(started) == 2, f"the product started {len(started) // 2} times: {started}"
    assert product_ports(root) == ports


def test_one_product(tmp_path):
    """The clean storm: one product, one line in started.txt, one pid."""
    root = _jobs_rest.project(tmp_path, "echo {port} > started.txt; echo $VSDD_PORT >> started.txt; sleep 30")
    try:
        _assert_one_product(root, _storm(root))
    finally:
        stop_products(root, grace=1.5)


def test_one_product_over_a_stale_running_record(tmp_path):
    """A stale ``running`` record is cleared once under the lock: still one
    product, and every call answers it."""
    root = _jobs_rest.project(tmp_path, "echo {port} > started.txt; echo $VSDD_PORT >> started.txt; sleep 30")
    try:
        key = job_key("env", "demo-1", "")
        record = {
            "v": 1,
            "key": key,
            "kind": "product",
            "command": "run",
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
        store = root / ".factory" / "local" / "jobs"
        store.mkdir(parents=True, exist_ok=True)
        (store / f"{key}.json").write_text(json.dumps(record), encoding="utf-8")
        _assert_one_product(root, _storm(root))
    finally:
        stop_products(root, grace=1.5)


def test_one_product_behind_a_dead_settlers_orphan(tmp_path):
    """A dead settler's orphan holds the lock: one caller stops it by nonce,
    the rest answer the product the storm starts."""
    root = _jobs_rest.project(tmp_path, "echo {port} > started.txt; echo $VSDD_PORT >> started.txt; sleep 30")
    store = root / ".factory" / "local" / "jobs"
    # The store folder stands before the holder starts: the holder opens
    # <store>/<key>.lock with O_CREAT as soon as its interpreter is up, and
    # where the read the record's mark makes is slow (the process table on a
    # system without /proc) the folder is not there yet and the holder dies
    # unheld (ORCH-1402).
    store.mkdir(parents=True, exist_ok=True)
    holder = subprocess.Popen(
        [sys.executable, "-c", HOLDER, str(store / f"{job_key('env', 'demo-1', '')}.lock")],
        start_new_session=True,
    )
    try:
        key = job_key("env", "demo-1", "")
        record = {
            "v": 1,
            "key": key,
            "kind": "product",
            "command": "run",
            "subject": "demo-1",
            "commit": "",
            "state": "starting",
            "created": "2026-01-01T00:00:00Z",
            "started": None,
            "finished": None,
            "pid": holder.pid,
            "leader_start": jobs._leader_start_now(holder.pid),
            "nonce": "c" * 16,
            "session_id": None,
            "agent_id": None,
            "port": 28100,
            "url": "http://127.0.0.1:28100",
            "cwd": str(root / ".worktrees" / "_integration"),
        }
        (store / f"{key}.json").write_text(json.dumps(record), encoding="utf-8")
        from vsdd.gates.jobs import _lock_held

        _jobs_rest.wait_until(lambda: _lock_held(store / f"{key}.lock"))
        answers = _storm(root)
        codes = {one["code"] for one in answers}
        assert codes == {0}, answers
        pids = {one["output"]["pid"] for one in answers}
        assert len(pids) == 1, f"two products started: {pids}"
        started = (root / ".worktrees" / "_integration" / "started.txt").read_text()
        assert started.count("\n") == 2, started  # one product, two spellings

        def orphan_stopped() -> bool:
            try:
                return os.waitpid(holder.pid, os.WNOHANG)[0] == holder.pid
            except ChildProcessError:
                return True  # reaped elsewhere

        _jobs_rest.wait_until(orphan_stopped, timeout=10)
    finally:
        holder.kill()
        stop_products(root, grace=1.5)


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True
