"""A cleared run: the release at a session's end names the clear in both
refusals, and `vsdd status` answers (plan widen/wave-2/status.md 3.8, D10,
PR7-3). tx."""

from __future__ import annotations

import json
import os
from pathlib import Path

from tests.hooks import runner_helpers as helpers
from vsdd.hooks import liveness
from vsdd.hooks.model import Ctx
from vsdd.state import locks, runs, steps
from vsdd.state.store import StoreRefused


def _project(tmp_path: Path) -> Path:
    project = helpers.make_project(tmp_path)
    (project / ".factory" / "local").mkdir(parents=True, exist_ok=True)
    return project


def _ctx(payload: dict, project: Path) -> Ctx:
    env = {
        "VSDD_FACTORY_ROOT": str(project),
        "VSDD_EVENTS_DIR": str(project / ".factory" / "local" / "events"),
        "HOME": os.environ["HOME"],
    }
    return Ctx(payload, env, "notify", str(project))


def _locked_run(project: Path, session: str = "sess_1"):
    from vsdd.state.locks import run_begin

    answer = run_begin(
        project, scope="proj:develop", workflow="wave", subject="W-01",
        session=session, cycle="product-1",
    )
    assert answer["ok"] is True
    return answer["run"]["id"]


def _end(project: Path, reason: str, session: str = "sess_1") -> None:
    payload = {
        "hook_event_name": "SessionEnd", "session_id": session, "cwd": str(project),
        "reason": reason,
    }
    liveness.release(_ctx(payload, project))


def test_clear_ends_the_run_and_both_refusals_name_it(tmp_path):
    project = _project(tmp_path)
    run_id = _locked_run(project)
    _end(project, "clear")
    record = runs.run_read(project, run_id)
    assert record["ended"] != "" and record["ended_by"] == "clear"

    # A step result after the clear is refused with the clear named.
    with _refused(store_step_guarded, project, run_id) as error:
        assert "the session was cleared (/clear) while it ran" in error
        assert "vsdd status" in error

    # and `vsdd status` answers afterwards: the lock is gone, the project is quiet
    from vsdd.cli.dispatch import main

    import io

    out, err = io.StringIO(), io.StringIO()
    code = main(["-C", str(project), "status", "--json"], stdout=out, stderr=err,
                stdin_tty=True, environ={"HOME": str(project.parent)})
    data = json.loads(out.getvalue())
    assert code == 0, err.getvalue()
    assert data["ok"] is True and data["running"] is None


def test_other_reason_keeps_the_plain_end(tmp_path):
    project = _project(tmp_path)
    run_id = _locked_run(project)
    _end(project, "other")
    record = runs.run_read(project, run_id)
    assert record["ended"] != ""
    assert "ended_by" not in record  # the old text: a plain end
    with _refused(store_step_guarded, project, run_id) as error:
        assert "cleared" not in error


def test_refresh_on_a_step_result_and_on_a_run_call(tmp_path):
    project = _project(tmp_path)
    run_id = _locked_run(project, session="sess_live")

    import time as time_module

    now = time_module.time()
    stamp = time_module.strftime("%Y-%m-%dT%H:%M:%SZ", time_module.gmtime(now - 3600))
    step_ctx = _ctx(
        {
            "hook_event_name": "PreToolUse", "tool_name": "StructuredOutput",
            "session_id": "sess_live", "cwd": str(project), "agent_id": "a1",
            "agent_type": "workflow-subagent",
            "tool_input": {"step": {"run": run_id, "workflow": "story",
                                    "subject": "S-1", "name": "n", "attempt": 1}},
        },
        project,
    )

    run_ctx = _ctx(
        {
            "hook_event_name": "PreToolUse", "tool_name": "Bash",
            "session_id": "sess_live", "cwd": str(project), "agent_id": "a1",
            "agent_type": "workflow-subagent",
            "tool_input": {"command": f"vsdd gate red --run {run_id}"},
        },
        project,
    )
    # the step-result half (tx::refresh): a StructuredOutput call on a stale
    # entry refreshes it (finding WR-status-15)
    entry = locks.lock_entries(project)[0]
    entry["seen"] = stamp
    _write_lock(project, [entry])
    assert liveness.refresh(step_ctx) is True
    assert locks.lock_entries(project)[0]["seen"] > stamp
    # the --run half: re-staled, a vsdd call carrying --run refreshes too
    entry = locks.lock_entries(project)[0]
    entry["seen"] = stamp
    _write_lock(project, [entry])
    assert liveness.refresh(run_ctx) is True
    assert locks.lock_entries(project)[0]["seen"] > stamp


def _write_lock(project: Path, entries: list[dict]) -> None:
    path = project / ".factory" / "local" / "lock.json"
    path.write_text(json.dumps({"locks": entries}), encoding="utf-8")


def store_step_guarded(project, run_id):
    return steps.store_step(
        project,
        {"step": {"run": run_id, "workflow": "story", "subject": "S-1.01",
                  "name": "implement", "attempt": 1},
         "status": "done", "summary": "s", "head": "", "data": {}},
        "workflow-subagent", "",
    )


class _refused:
    """Run the call, catch its ``StoreRefused`` and hand over the message."""

    def __init__(self, call, *args):
        self.call = call
        self.args = args

    def __enter__(self) -> str:
        try:
            self.call(*self.args)
        except StoreRefused as exc:
            return str(exc)
        raise AssertionError("no StoreRefused was raised")

    def __exit__(self, *_):
        return False


def test_gate_red_run_after_a_clear_names_it(tmp_path):
    """tx::refusal, P3OPS-20 part 3 (B2): the ``--run`` call after a clear
    is refused with the clear named (finding WR-status-11). The caller is a
    clerk of a shipped run — the origin gate admits it, and the refusal the
    answer names is the clear's own."""
    import io

    from tests.unit._fresh_repo import repo as fresh_repo
    from tests.unit._repo import run_init
    from tests.unit.caller_markers import write
    from vsdd.cli.dispatch import main as dispatch_main

    project = fresh_repo(tmp_path, "cleared-run")
    run_init(project, "init")
    run_id = _locked_run(project)
    _end(project, "clear")
    key = write(project, session_id="sess_1")
    out, err = io.StringIO(), io.StringIO()
    code = dispatch_main(
        ["-C", str(project), "gate", "red", "--story", "S-1.01", "--run", run_id, "--json"],
        stdout=out, stderr=err, stdin_tty=True,
        environ={"HOME": str(project.parent), "VSDD_CALLER": key},
    )
    assert code != 0
    data = json.loads(err.getvalue() or out.getvalue())
    message = json.dumps(data)
    assert "cleared" in message, data
    assert "/clear" in message
