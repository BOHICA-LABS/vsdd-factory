"""The job's ``self_collect`` (plan team-sync 3.5, D33-31; ``j`` tests).

The alarm case runs the real ``worker_main`` in a subprocess of the test's
own, so the SIGALRM backstop fires for real and nothing leaks into the
suite's own process.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from tests.unit._repo import make_project
from vsdd.gates.jobs import JobSpec, job_key, store_of
from vsdd.state.store import root_of

_DRIVER = """
import json, sys
sys.path.insert(0, {py!r})
sys.path.insert(0, {tests!r})
from vsdd.gates.jobs import worker_main
worker_main(json.loads(sys.argv[1]))
"""


def _spec(work: str, *, self_collect: bool, limit: int = 60) -> JobSpec:
    return JobSpec(
        command="synctest",
        subject="F",
        commit="",
        work=work,
        args={},
        error_shape={"ok": False, "state": "failed", "error": ""},
        session_id=None,
        self_collect=self_collect,
        limit_seconds=limit,
    )


def _payload(tmp_path: Path, spec: JobSpec) -> dict:
    root = root_of(tmp_path)
    key = job_key(spec.command, spec.subject, spec.commit)
    store = store_of(root)
    store.mkdir(parents=True, exist_ok=True)
    from vsdd.gates.jobs import _job_record, _new_nonce

    record = _job_record(key, spec, _new_nonce(), 1, spec.limit_seconds or 60)
    record["state"] = "running"
    (store / f"{key}.json").write_text(json.dumps(record), encoding="utf-8")
    return {
        "root": str(root),
        "key": key,
        "command": spec.command,
        "subject": spec.subject,
        "commit": spec.commit,
        "work": spec.work,
        "args": spec.args,
        "error_shape": spec.error_shape,
        "session_id": None,
        "limit_seconds": spec.limit_seconds,
        "self_collect": spec.self_collect,
        "lock_fd": -1,
    }


def _run_worker(py_root: Path, payload: dict) -> None:
    next_root = Path(__file__).resolve().parents[2]
    program = _DRIVER.format(py=str(next_root / "plugins" / "vsdd-factory" / "py"),
                             tests=str(next_root / "tests"))
    subprocess.run(
        [sys.executable, "-B", "-c", program, json.dumps(payload)],
        check=True, capture_output=True, text=True, timeout=120,
    )


def _record(tmp_path: Path, spec: JobSpec) -> dict:
    root = root_of(tmp_path)
    key = job_key(spec.command, spec.subject, spec.commit)
    return json.loads((store_of(root) / f"{key}.json").read_text(encoding="utf-8"))


def _result(tmp_path: Path, spec: JobSpec) -> dict:
    root = root_of(tmp_path)
    key = job_key(spec.command, spec.subject, spec.commit)
    return json.loads((store_of(root) / f"{key}.result.json").read_text(encoding="utf-8"))


def test_self_collect_marks_the_done_record(tmp_path):
    """j:later_call — with ``self_collect`` the worker itself marks the
    done record collected at its end, so a later call starts a new sync
    instead of being served the finished one."""
    root = make_project(tmp_path)
    spec = _spec("tests.unit.test_team_sync_job:work_ok", self_collect=True)
    payload = _payload(tmp_path, spec)
    _run_worker(root, payload)
    assert _result(tmp_path, spec)["ok"] is True
    assert _record(tmp_path, spec).get("collected") is True


def test_without_self_collect_the_attacher_collects(tmp_path):
    root = make_project(tmp_path)
    spec = _spec("tests.unit.test_team_sync_job:work_ok", self_collect=False)
    _run_worker(root, _payload(tmp_path, spec))
    assert _record(tmp_path, spec).get("collected") is False


def test_alarm_handler_marks_collected(tmp_path):
    """The alarm backstop's done record carries the mark too: the worker
    of a self-collecting job that runs past its limit."""
    root = make_project(tmp_path)
    spec = _spec("tests.unit.test_team_sync_job:work_slow", self_collect=True, limit=1)
    payload = _payload(tmp_path, spec)
    _run_worker(root, payload)
    record = _record(tmp_path, spec)
    assert record.get("state") == "done"
    assert record.get("collected") is True


def work_ok(ctx) -> dict:  # noqa: ANN001 - the job work shape
    return {"ok": True, "state": "synced"}


def work_slow(ctx) -> dict:  # noqa: ANN001 - sleeps past the limit
    import time

    time.sleep(10)
    return {"ok": True, "state": "synced"}


def test_j_settle_carries_the_record_path(tmp_path, monkeypatch):
    """j:settle — the job's args carry the decision record's own path,
    resolved when the spec is made, and the work flushes that one path
    (finding WR-team-sync-11: the decision id was treated as a cycle id,
    so the flush published nothing)."""

    from vsdd.state.sync import _decision_record_path, job_spec

    root = tmp_path / "proj"
    root.mkdir()
    # an unresolvable id carries no path
    assert _decision_record_path(root, "no-such-decision") == ""

    from vsdd.state import decisions as decisions_module

    def fake_resolve(project, decision_id):
        assert decision_id == "d1"
        return "cy1", "d1"

    monkeypatch.setattr(decisions_module, "resolve_decision", fake_resolve)
    spec = job_spec(root, session=None, label="", settle="d1")
    assert spec.subject == "settle:d1"
    assert spec.args["settle"] == "d1"
    assert spec.args["settle_path"] == "cycles/cy1/decisions/d1.json"
    # the work's paths are the carried path alone: the flush commits it
    from vsdd.state import sync as sync_module

    seen = {}

    def fake_sync(root_arg, reason, paths=(), *, run="", budget=None, call_seconds=30,
                  label=""):
        seen["reason"], seen["paths"] = reason, paths
        return sync_module._result("synced")

    monkeypatch.setattr(sync_module, "sync", fake_sync)
    work_job = type("Job", (), {})()
    work_job.root = root
    work_job.args = dict(spec.args)
    sync_module.work(work_job)
    assert seen["reason"] == "settle"
    assert seen["paths"] == ("cycles/cy1/decisions/d1.json",)


def test_the_label_reaches_the_first_record(tmp_path):
    """WR-team-sync-15's second half: a `--label` given with the first team
    sync is the label the new record carries, not the host name."""
    from tests.unit._team_sync import pair
    from vsdd.state.clone import clone_read
    from vsdd.state.sync import work

    ns = pair(tmp_path)
    job = type("Job", (), {})()
    job.root = ns.origin
    job.args = {"label": "ada laptop"}
    answer = work(job)
    assert answer["state"] == "synced", answer["error"]
    record = clone_read(ns.origin)
    assert record["label"] == "ada laptop"


def test_j_settle_unknown_id_is_refused(tmp_path):
    """C1-6 — an unresolvable settle id is refused through ``work``,
    naming the id, with nothing synced (finding WR-team-sync-C1-6:
    ``paths=None`` made the partial flush answer failed with a
    TypeError)."""
    from tests.unit._repo import make_project
    from vsdd.state.sync import work

    root = make_project(tmp_path)
    job = type("Job", (), {})()
    job.root = root
    job.args = {"settle": "D-404"}
    answer = work(job)
    assert answer["state"] == "refused", answer["error"]
    assert "D-404" in answer["error"]
    assert "Type" not in answer["error"]
