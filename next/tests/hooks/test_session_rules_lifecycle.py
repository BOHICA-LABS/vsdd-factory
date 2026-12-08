"""The ``lifecycle-log`` rule: the three lifecycle events and their fields
(plan 3.1), the product stop and its guard (5.3, 5.1), the prune and its
proofs (5.3), the refused stop (D10), and the launcher wiring."""

from __future__ import annotations

import fcntl
import json
import os
import subprocess
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from tests.unit._repo import make_project as repo_make_project
from vsdd.gates.jobs import _leader_start_now
from vsdd.hooks import registry
from vsdd.hooks.model import RuleEntry
from vsdd.rules import lifecycle_log

ROW = next(row for row in registry.RULES if row.id == "lifecycle-log")

SESSION = "sess_lc"
AGENT = "agt_51c0"

_NAMES = {"SubagentStart": "start", "SubagentStop": "stop", "SessionEnd": "end"}


def _events_dir(project: Path) -> Path:
    return Path(project) / ".factory" / "local" / "events"


def _env(project: Path, extra: dict | None = None) -> dict:
    return base_env(project, {"VSDD_EVENTS_DIR": str(_events_dir(project)), **(extra or {})})


def _fire(project, payload, entries=(ROW,), env_extra=None):
    payload = dict(payload)
    payload["cwd"] = str(project)
    return helpers.run_hook(
        payload, "notify", entries=entries, env=_env(project, env_extra)
    )


def _read(project_or_dir) -> list[dict]:
    """The events a call wrote: from an events directory, or from the log of
    the project given."""
    where = Path(project_or_dir)
    directory = where if where.name == "events" and not (where / ".factory").exists() else _events_dir(where)
    days = sorted(directory.glob("*.jsonl"))
    if not days:
        return []
    return [
        json.loads(line)
        for day in days
        for line in day.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def _payload(project, event, **changes) -> dict:
    value = helpers.payload(f"{event}/session-rules-{_NAMES[event]}.json")
    value["cwd"] = str(project)
    value["session_id"] = SESSION
    value.update(changes)
    return value


def test_events(tmp_path):
    """3.1: ``agent.start`` with the cwd, ``agent.stop`` with the stop count,
    ``session.end`` with the reason and the pruned count."""
    project = helpers.make_project(tmp_path)
    code, out, err = _fire(project, _payload(project, "SubagentStart"))
    assert code == 0 and out == "" and err == ""
    start = [e for e in _read(project) if e.get("type") == "agent.start"]
    assert len(start) == 1
    assert start[0].get("cwd") == str(project)
    assert start[0].get("agent_type") == "vsdd-factory:implementer"
    assert start[0].get("agent_id") == AGENT

    code, out, err = _fire(project, _payload(project, "SubagentStop"))
    assert code == 0 and err == ""
    stop = [e for e in _read(project) if e.get("type") == "agent.stop"]
    assert len(stop) == 1
    assert stop[0].get("cwd") == str(project)
    assert stop[0].get("stopped") == 0  # no products to stop
    assert not any(e.get("type") == "rule.error" for e in _read(project))

    code, out, err = _fire(project, _payload(project, "SessionEnd", reason="clear"))
    assert code == 0 and err == ""
    end = [e for e in _read(project) if e.get("type") == "session.end"]
    assert len(end) == 1
    assert end[0].get("reason") == "clear"
    assert end[0].get("pruned") == 0
    assert "prune_skipped" not in end[0]


def _product(project: Path, key: str, agent: str, command: str) -> subprocess.Popen:
    """One live product record of ``agent``'s, its lock held by the child."""
    store = Path(project) / ".factory" / "local" / "jobs"
    store.mkdir(parents=True, exist_ok=True)
    lock = store / f"{key}.lock"
    child = subprocess.Popen(
        ["sh", "-c",
         f'exec python3 -c \'import fcntl,sys; f=open(sys.argv[1],"w"); '
         f'fcntl.flock(f, fcntl.LOCK_EX); import time; time.sleep(60)\' "{lock}"'],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        start_new_session=True,  # a process group of its own, as env start does
    )
    lock.touch()
    _wait_lock(lock)
    record = {
        "kind": "product",
        "key": key,
        "subject": "preview",
        "port": 8100,
        "pid": child.pid,
        # the start mark, as a real start writes it: read after the fork
        "leader_start": _leader_start_now(child.pid),
        "state": "running",
        "session_id": SESSION,
        "agent_id": agent,
        "command": command,
        "started": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    (store / f"{key}.json").write_text(json.dumps(record), encoding="utf-8")
    return child


def _wait_lock(lock: Path, seconds: float = 5.0) -> None:
    """Wait until the child holds the lock file, so the stop that follows
    always sees a held lock."""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        fd = os.open(lock, os.O_RDWR)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            fcntl.flock(fd, fcntl.LOCK_UN)
            time.sleep(0.02)
            continue  # nobody holds it yet; the child has not got there
        except OSError:
            return  # held: the child is in place
        finally:
            os.close(fd)
    raise AssertionError(f"the product lock {lock} was never taken")


def test_product_stop(tmp_path):
    """5.3: the stop is filtered by the record's session and agent — the
    agent's product is stopped, another agent's product first is not."""
    project = helpers.make_project(tmp_path)
    mine = _product(project, "aaa51c0dea0000a1", AGENT, "sleep")
    other = _product(project, "bbb51c0dea0000b2", "agt_other", "sleep")
    try:
        code, out, err = _fire(project, _payload(project, "SubagentStop"))
        assert code == 0 and err == ""
        stop = [e for e in _read(project) if e.get("type") == "agent.stop"]
        assert len(stop) == 1
        assert stop[0].get("stopped") == 1  # mine stopped, the other's not
        assert not (Path(project) / ".factory/local/jobs/aaa51c0dea0000a1.json").exists()
        kept = json.loads((Path(project) / ".factory/local/jobs/bbb51c0dea0000b2.json").read_text())
        assert kept["agent_id"] == "agt_other"
    finally:
        for child in (mine, other):
            child.kill()
            child.wait()


def test_empty_agent(tmp_path, monkeypatch):
    """5.1: a stop with no ``agent_id`` stops nothing — the guard keeps the
    store's own filter from matching empty fields — and the stop is recorded."""
    called = []

    class _Spy:
        @staticmethod
        def stop_products(*args, **kwargs):
            called.append(kwargs)
            return []

    monkeypatch.setattr(lifecycle_log, "_JOBS", _Spy)
    project = helpers.make_project(tmp_path)
    payload = _payload(project, "SubagentStop")
    payload.pop("agent_id", None)
    payload.pop("agent_type", None)
    code, out, err = _fire(project, payload)
    assert code == 0 and err == ""
    assert called == []
    stop = [e for e in _read(project) if e.get("type") == "agent.stop"]
    assert len(stop) == 1
    assert stop[0].get("stopped") == 0
    assert not any(e.get("type") == "rule.error" for e in _read(project))


def test_stop_crash(tmp_path, monkeypatch):
    """5.1: a stop that raises is logged as ``rule.error``, the stop is still
    recorded, and the call exits 0."""
    class _Boom:
        @staticmethod
        def list_jobs(root):
            return []

        @staticmethod
        def stop_products(*args, **kwargs):
            raise RuntimeError("probe-stop-boom")

    monkeypatch.setattr(lifecycle_log, "_JOBS", _Boom)
    project = helpers.make_project(tmp_path)
    code, out, err = _fire(project, _payload(project, "SubagentStop"))
    assert code == 0 and out == ""
    events = _read(project)
    assert any(e.get("type") == "agent.stop" for e in events)
    faults = [e for e in events if e.get("type") == "rule.error"]
    assert any("RuntimeError: probe-stop-boom" in str(e.get("error")) for e in faults)


def test_count_crash_still_stops(tmp_path, monkeypatch):
    """5.1 (WR-session-rules-C1-2): a fault counting the live products — a
    ``list_jobs`` that raises — costs neither the record nor the stop:
    ``agent.stop`` is logged with ``stopped 0`` and the stop work runs."""
    stopped = []

    class _BadCount:
        @staticmethod
        def list_jobs(root):
            raise RuntimeError("probe-count-boom")

        @staticmethod
        def stop_products(*args, **kwargs):
            stopped.append(kwargs)
            return []

    monkeypatch.setattr(lifecycle_log, "_JOBS", _BadCount)
    project = helpers.make_project(tmp_path)
    code, out, err = _fire(project, _payload(project, "SubagentStop"))
    assert code == 0 and err == ""
    events = _read(project)
    stop = [e for e in events if e.get("type") == "agent.stop"]
    assert len(stop) == 1
    assert stop[0].get("stopped") == 0
    assert len(stopped) == 1  # the stop still ran
    faults = [e for e in events if e.get("type") == "rule.error"]
    assert any("RuntimeError: probe-count-boom" in str(e.get("error")) for e in faults)


def test_stop_cut_off_still_recorded(tmp_path, monkeypatch):
    """5.2: the record of the stop goes out before the stop, so a stop cut off
    part-way — here a ``stop_products`` double that raises a BaseException,
    the deadline's kind, which the rule cannot catch — has still written
    ``agent.stop``, with the live products counted before it (WR-review 4)."""
    import pytest as _pytest

    class _CutOff:
        @staticmethod
        def list_jobs(root):
            return []

        @staticmethod
        def stop_products(*args, **kwargs):
            raise KeyboardInterrupt("cut off at the deadline")

    monkeypatch.setattr(lifecycle_log, "_JOBS", _CutOff)
    project = helpers.make_project(tmp_path)
    with _pytest.raises(KeyboardInterrupt):
        _fire(project, _payload(project, "SubagentStop"))
    stop = [e for e in _read(project) if e.get("type") == "agent.stop"]
    assert len(stop) == 1
    assert stop[0].get("stopped") == 0


def test_refused_stop(tmp_path):
    """D10: at a stop a gate refuses, no ``agent.stop`` is written and no
    product is stopped; without the gate, both happen."""
    project = helpers.make_project(tmp_path)
    child = _product(project, "ccc51c0dea0000c3", AGENT, "sleep")
    try:
        gate = helpers.rule_module(
            "stop_gate",
            "from vsdd.hooks.model import Block\n\n\n"
            "def check(ctx, cfg):\n"
            "    return Block('stop_refused', 'not yet', 'wait')\n",
        )
        del gate  # registered in sys.modules; the row imports it by name
        gate_row = RuleEntry(
            id="stop-gate",
            on=(("SubagentStop", ()),),
            kind="gate",
            fail="closed",
            module="vsdd.rules.stop_gate",
        )
        stopped = []
        real = lifecycle_log._jobs()

        class _Watch:
            @staticmethod
            def list_jobs(root):
                return real.list_jobs(root)

            @staticmethod
            def stop_products(*args, **kwargs):
                stopped.append(kwargs)
                return real.stop_products(*args, **kwargs)

        lifecycle_log._JOBS = _Watch
        try:
            code, out, err = _fire(project, _payload(project, "SubagentStop"),
                                   entries=(ROW, gate_row))
            assert code == 10
            assert stopped == []  # no stop work under a Block
            events = _read(project)
            assert not any(e.get("type") == "agent.stop" for e in events)
            assert not any(e.get("type") == "rule.error" for e in events)

            # Without the gate: the stop is recorded and the product stopped.
            code, out, err = _fire(project, _payload(project, "SubagentStop"))
            assert code == 0
            stop = [e for e in _read(project) if e.get("type") == "agent.stop"]
            assert len(stop) == 1 and stop[0].get("stopped") == 1
        finally:
            lifecycle_log._JOBS = real
    finally:
        child.kill()
        child.wait()


def test_prune_examples(tmp_path):
    """Files older than ``log_retention_days`` are deleted: at 30, ages 29 and
    30 kept, 31 deleted; at 1, age 1 kept, 2 deleted. Names that are no daily
    files are kept."""
    project = helpers.make_project(tmp_path)
    (Path(project) / ".factory" / "factory.toml").write_text(
        "schema = 1\n[hooks]\nlog_retention_days = 30\n", encoding="utf-8"
    )
    directory = _events_dir(project)
    directory.mkdir(parents=True, exist_ok=True)
    today = datetime.now(timezone.utc).date()

    def name(age: int) -> str:
        return f"{today - timedelta(days=age)}.jsonl"

    for age in (29, 30, 31):
        (directory / name(age)).write_text("", encoding="utf-8")
    (directory / "notes.txt").write_text("", encoding="utf-8")
    (directory / f"{today}.jsonl.bak").write_text("", encoding="utf-8")

    code, out, err = _fire(project, _payload(project, "SessionEnd"))
    assert code == 0
    assert (directory / name(29)).exists() and (directory / name(30)).exists()
    assert not (directory / name(31)).exists()
    assert (directory / "notes.txt").exists()
    assert (directory / f"{today}.jsonl.bak").exists()
    end = [e for e in _read(project) if e.get("type") == "session.end"]
    assert end and end[0].get("pruned") == 1
    assert "prune_skipped" not in end[0]

    # At a retention of 1: age 1 kept, age 2 deleted. The files phase one
    # kept go first, so the count is the second phase's alone.
    (directory / name(29)).unlink()
    (directory / name(30)).unlink()
    (Path(project) / ".factory" / "factory.toml").write_text(
        "schema = 1\n[hooks]\nlog_retention_days = 1\n", encoding="utf-8"
    )
    for age in (1, 2):
        (directory / name(age)).write_text("", encoding="utf-8")
    code, out, err = _fire(project, _payload(project, "SessionEnd"))
    assert code == 0
    assert (directory / name(1)).exists()
    assert not (directory / name(2)).exists()
    end = [e for e in _read(project) if e.get("type") == "session.end"]
    assert end[-1].get("pruned") == 1


def test_prune_skipped(tmp_path):
    """5.3: the prune deletes only under its proofs — an event directory
    outside the project state, or an invalid configuration, deletes nothing
    and is recorded as ``prune_skipped``."""
    project = helpers.make_project(tmp_path)
    outside = Path(project) / "events"
    today = datetime.now(timezone.utc).date()
    old = outside / f"{today - timedelta(days=31)}.jsonl"
    outside.mkdir(parents=True, exist_ok=True)
    old.write_text("", encoding="utf-8")

    code, out, err = _fire(
        project, _payload(project, "SessionEnd"),
        env_extra={"VSDD_EVENTS_DIR": str(outside)},
    )
    assert code == 0
    end = [e for e in _read(outside) if e.get("type") == "session.end"]
    assert end and end[-1].get("pruned") == 0
    assert end[-1].get("prune_skipped")
    assert old.exists()  # nothing deleted

    # An invalid configuration is the other skipped proof.
    (Path(project) / ".factory" / "factory.toml").write_text(
        "schema = 1\n[hooks]\nlog_retention_days = nope\n", encoding="utf-8"
    )
    code, out, err = _fire(project, _payload(project, "SessionEnd"))
    assert code == 0
    end = [e for e in _read(project) if e.get("type") == "session.end"]
    assert end[-1].get("prune_skipped")


def test_launcher(tmp_path):
    """The lock the session held is still released through the real launcher,
    in three shells, beside the ``session.end`` event the rule writes."""
    project = repo_make_project(tmp_path)
    from vsdd.state import locks as run_locks

    run_locks.run_begin(
        project,
        scope=run_locks.lock_scope(project),
        workflow="wave", subject="W-1", session="sess_end",
        cycle="c1", stories=("S-3.01",),
    )
    payload = json.dumps(_payload(project, "SessionEnd", session_id="sess_end"))
    for interpreter in ("sh", "bash", "dash"):
        launch, _plugin = helpers.launch_copy(tmp_path / f"copy-{interpreter}")
        result = helpers.launch(
            interpreter, launch, ["hook", "notify"], cwd=project,
            stdin_text=payload, env={"VSDD_FACTORY_ROOT": str(project)},
        )
        assert result.returncode == 0, (interpreter, result.stderr)
        assert "Traceback" not in result.stderr
        assert run_locks.lock_entries(project) == [], interpreter
        lines = [
            json.loads(line)
            for day in sorted(_events_dir(project).glob("*.jsonl"))
            for line in day.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        assert any(
            e.get("type") == "session.end" and e.get("reason") == "exit" for e in lines
        ), interpreter
