"""The port claim of ``vsdd env start`` as one critical section (fix-env-head-r2).

The scan for a free port and the starting record that claims it are one
critical section under ``ports.lock``: the lock is held from the scan until
the starting record naming the port is on disk, so two starts at once can
never claim one port. The landed test
``test_env.test_concurrent_starts_claim_distinct_ports`` races four starts at
natural speed; this file delays the record write to make the window certain.
"""

from __future__ import annotations

import errno
import threading
import time
from pathlib import Path

import pytest

from tests.unit.test_env import caller, make_project
from vsdd.gates import env
from vsdd.gates.env import start
from vsdd.gates.jobs import _lock_held, job_key, root_of, stop_products

#: The width of the window the broken claim leaves open between releasing
#: ``ports.lock`` and writing the starting record.
CLAIM_DELAY = 0.3


@pytest.fixture
def root(tmp_path: Path, monkeypatch):
    project = make_project(tmp_path)
    monkeypatch.setattr(env, "SETTLE_SECONDS", 0.3)
    yield project
    stop_products(project, grace=1.5)


@pytest.fixture(autouse=True)
def no_readiness(monkeypatch):
    """As ``test_env``'s fixture: the timing of this file asks no ``curl``."""
    monkeypatch.setattr(env, "READY_SECONDS", 0.0)
    monkeypatch.setattr(env, "probe_tool", lambda: None)


def _slow_claim_write(root: Path, monkeypatch) -> None:
    """Delay the claim write of every start: the record naming the port
    reaches the disk late, so a start that released ``ports.lock`` before the
    write loses the port to whoever scans in the window."""
    real_write_record = env._write_record

    def slow_write_record(store, key, record):
        if record.get("state") == "starting" and record.get("pid") is None:
            time.sleep(CLAIM_DELAY)
        real_write_record(store, key, record)

    monkeypatch.setattr(env, "_write_record", slow_write_record)


def test_delayed_record_write_claims_distinct_ports(root: Path, monkeypatch):
    """Two starts at once with the record write delayed answer two ports."""
    _slow_claim_write(root, monkeypatch)
    outcomes: list = []
    failures: list = []

    def boot(n: int) -> None:
        try:
            output, code = start(root, f"demo-{n}", caller(f"sess-{n}", f"agent-{n}"))
            assert code == 0, f"start {n} failed: {output}"
            outcomes.append(output["port"])
        except Exception as exc:  # pragma: no cover - reported through the assert
            failures.append(exc)

    threads = [threading.Thread(target=boot, args=(n,)) for n in (1, 2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert failures == []
    assert len(outcomes) == 2
    assert len(set(outcomes)) == 2, f"two starts shared a port: {sorted(outcomes)}"


# --- every way out of the section releases ports.lock (fix-env-head-r2-C1-1) --


def test_claim_write_failure_releases_ports_lock(root: Path, monkeypatch):
    """A claim write that raises leaves ``ports.lock`` free, the port intact.

    The first start's claim write raises ``OSError`` (ENOSPC): the start
    raises, and the descriptor under ``ports.lock`` must be closed on the way
    out, so the lock is free and a second start of the same process answers
    exit 0 on the first port.
    """
    real_write_record = env._write_record
    raised: list = []

    def failing_write_record(store, key, record):
        if record.get("state") == "starting" and record.get("pid") is None and not raised:
            raised.append(key)
            raise OSError(errno.ENOSPC, "No space left on device")
        real_write_record(store, key, record)

    monkeypatch.setattr(env, "_write_record", failing_write_record)
    with pytest.raises(OSError):
        start(root, "demo-1", caller("sess-1", "agent-1"))
    store = root_of(root) / ".factory" / "local" / "jobs"
    assert raised == [job_key("env", "demo-1", "")], "the claim write never raised"
    assert not _lock_held(store / "ports.lock"), (
        "ports.lock stayed held after the failed claim write"
    )
    output, code = start(root, "demo-2", caller("sess-2", "agent-2"))
    assert code == 0, output
    assert output["port"] == 28100, "the first port was lost with the lock"


def test_no_port_refusal_releases_ports_lock(root: Path, monkeypatch):
    """After the 'no port is free' refusal ``ports.lock`` is not held."""
    store = root_of(root) / ".factory" / "local" / "jobs"
    monkeypatch.setattr(env, "_pick_port", lambda *args, **kwargs: None)
    output, code = start(root, "demo-1", caller("sess-1", "agent-1"))
    assert code == 1, output
    assert "no port is free in 28100-28199" in output["error"]
    assert not _lock_held(store / "ports.lock"), (
        "ports.lock stayed held after the no-port refusal"
    )


def test_record_size_refusal_releases_ports_lock(tmp_path: Path, monkeypatch):
    """After the record-size refusal ``ports.lock`` is not held."""
    from vsdd.gates.jobs import RECORD_CAP

    root = make_project(tmp_path, run=f"true {'#' * (RECORD_CAP + 500)}; sleep 30")
    monkeypatch.setattr(env, "SETTLE_SECONDS", 0.3)
    store = root_of(root) / ".factory" / "local" / "jobs"
    output, code = start(root, "demo-1", caller("sess-1", "agent-1"))
    assert code == 1, output
    assert str(RECORD_CAP) in output["error"]
    assert not _lock_held(store / "ports.lock"), (
        "ports.lock stayed held after the record-size refusal"
    )
