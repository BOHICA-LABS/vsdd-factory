"""The launch by name with no ``args`` and no ``script`` (ORCH-114) through
the real hook runner: the recorder writes the record's unread line, and
``vsdd status`` says what the record says — ``launches.unread`` with its
reason, the line ``not read (script 1)``, and the newest refusal telling
the person the launch was not at fault. It is never folded into a refusal
the person caused, and a step of the run is not refused for it."""

from __future__ import annotations

import io
import json
import os
from pathlib import Path

import pytest

from tests.hooks import origin_steps, rule_projects
from tests.hooks.runner_helpers import run_hook  # noqa: E402
from tests.hooks.test_runner import base_env  # noqa: E402
from vsdd.hooks import launches as LN
from vsdd.hooks.registry import RULES
from vsdd.state.steps import step_read

ROW = next(row for row in RULES if row.id == "script-origin")

SESSION = "sess-orch-114"

RUN = "wf_orch114-1a2b"


def _post_tool_use(root: Path) -> dict:
    """The ORCH-114 payload: a Workflow call by name alone — no ``args``,
    no ``script`` — whose response carries the run id."""
    return {
        "hook_event_name": "PostToolUse",
        "tool_name": "Workflow",
        "session_id": SESSION,
        "cwd": str(root),
        "tool_input": {"name": "vsdd-factory:ingest"},
        "tool_response": {"runId": RUN},
        "tool_use_id": "chatcmpl-tool-orch114",
    }


def _env(root: Path) -> dict:
    return {
        "VSDD_FACTORY_ROOT": str(root),
        "VSDD_EVENTS_DIR": str(root / ".factory" / "local" / "events"),
        "PATH": os.environ["PATH"],
        "HOME": os.environ["HOME"],
    }


@pytest.mark.origin_refused
def test_the_record_says_what_status_says(tmp_path):
    """The recorder's line for a by-name launch with no script is the
    record's unread shape with reason ``script``, and ``vsdd status`` reads
    it out as ``launches.unread``, in the lines and beside the refusal."""
    root = rule_projects.story_project(tmp_path).root
    code, out, err = run_hook(_post_tool_use(root), "notify", entries=(ROW,),
                              env=_env(root))
    assert code == 0, err
    lines = LN.read(root, SESSION)
    assert len(lines) == 1, lines
    assert lines[0]["unread"] == "script", lines

    # Three refusals of the session, as the real door writes them: the
    # verdict platform_unrecognised gives, beside the unread launch.
    from tests.unit import origin_report_project as ORP

    for number in range(3):
        ORP.refuse(
            root, SESSION, code="platform_unrecognised", workflow="ingest",
            step="review-adversary", run="", agent_type="vsdd-factory:adversary",
        )

    from tests.unit.caller_markers import write as marker_write
    from vsdd.cli import dispatch

    key = marker_write(root, session_id=SESSION, origin=None)
    out, err = io.StringIO(), io.StringIO()
    status_code = dispatch.main(
        ["-C", str(root), "status", "--json"],
        stdout=out, stderr=err, stdin_tty=True,
        environ={
            "HOME": str(tmp_path),
            "PATH": os.environ.get("PATH", ""),
            "VSDD_EVENTS_DIR": _env(root)["VSDD_EVENTS_DIR"],
            "VSDD_CALLER": key,
        },
    )
    assert status_code == 0, err.getvalue()
    rep = json.loads(out.getvalue())["origin"]
    assert rep["launches"]["state"] == "read"
    assert rep["launches"]["recorded"] == 0 and rep["launches"]["judged_shipped"] == 0
    assert rep["launches"]["unread"] == 1, rep["launches"]
    assert rep["launches"]["unread_reasons"] == {"script": 1}, rep["launches"]

    out, err = io.StringIO(), io.StringIO()
    status_code = dispatch.main(
        ["-C", str(root), "status"],
        stdout=out, stderr=err, stdin_tty=True,
        environ={
            "HOME": str(tmp_path),
            "PATH": os.environ.get("PATH", ""),
            "VSDD_EVENTS_DIR": _env(root)["VSDD_EVENTS_DIR"],
            "VSDD_CALLER": key,
        },
    )
    assert status_code == 0, err.getvalue()
    text = out.getvalue()
    assert "Launches not read: 1 (script 1)" in text
    assert "Launches this session: 0, 0 judged shipped, 1 not read (script 1)" in text
    # The sentence rides the report's own Newest line, and nothing else in
    # the text stands in for it (WR-origin-report-1, part 3): the checks
    # verb re-marked the newest row from the invocation's events, so the
    # line carries the sentence though the object's key was popped.
    newest = [line.strip() for line in text.splitlines() if line.strip().startswith("Newest:")]
    assert len(newest) == 1, newest
    assert "This session's launch was not read (script 1)," \
        " so its steps could not be judged; the launch was not at fault." in newest[0]

    # The reader slot is collect's to reset (widen-origin-report-r2-C2-1):
    # a status call with no caller at all, straight after the own-session
    # run while the slot still holds sess-orch-114, names the session the
    # launch was not read of — the reset emptying the slot is what turns
    # this session's sentence into the named one.
    out, err = io.StringIO(), io.StringIO()
    status_code = dispatch.main(
        ["-C", str(root), "status"],
        stdout=out, stderr=err, stdin_tty=True,
        environ={
            "HOME": str(tmp_path),
            "PATH": os.environ.get("PATH", ""),
            "VSDD_EVENTS_DIR": _env(root)["VSDD_EVENTS_DIR"],
        },
    )
    assert status_code == 0, err.getvalue()
    text = out.getvalue()
    newest = [line.strip() for line in text.splitlines() if line.strip().startswith("Newest:")]
    assert len(newest) == 1, newest
    assert "The launch of session sess-orch-114 was not read (script 1)," \
        " so its steps could not be judged; the launch was not at fault." in newest[0]

    # Seen from a second session (WR-origin-report-1, case C): the refusal
    # of the session that holds the unread launch is still told the launch
    # was not read, named as that session's own launch
    # (WR-origin-report-C2-1) — the pairing follows the refusal's own
    # session, and the second session's own record says nothing.
    second = marker_write(root, session_id="sess-second", origin=None)
    out, err = io.StringIO(), io.StringIO()
    status_code = dispatch.main(
        ["-C", str(root), "status"],
        stdout=out, stderr=err, stdin_tty=True,
        environ={
            "HOME": str(tmp_path),
            "PATH": os.environ.get("PATH", ""),
            "VSDD_EVENTS_DIR": _env(root)["VSDD_EVENTS_DIR"],
            "VSDD_CALLER": second,
        },
    )
    assert status_code == 0, err.getvalue()
    text = out.getvalue()
    newest = [line.strip() for line in text.splitlines() if line.strip().startswith("Newest:")]
    assert len(newest) == 1, newest
    assert "The launch of session sess-orch-114 was not read (script 1)," \
        " so its steps could not be judged; the launch was not at fault." in newest[0]
    assert "Launches this session" not in text


def test_a_step_of_the_unread_run_stores(tmp_path):
    """A step of the run whose launch was not read is not refused for it:
    through the shipped registry, a step of a shipped run stores, and the
    record keeps its unread line."""
    project = rule_projects.story_project(tmp_path)
    root = project.root
    from tests.unit import origin_report_project as ORP

    ORP.launch_unread(root, SESSION, reason="script")
    session_keys = origin_steps.session(
        tmp_path, root, shipped=True, keys=("name",),
        session_id=SESSION, agent_id="agent-1", run=project.run,
    )
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "StructuredOutput",
        "agent_type": "vsdd-factory:implementer",
    }
    payload.update(session_keys)
    payload["tool_input"] = rule_projects.step_result(project)
    status, out, err = run_hook(payload, "gate", env=base_env(root))
    assert status == 0, err
    record = step_read(root, project.run, f"story/{project.story}/implement.1")
    assert record is not None, err
    lines = LN.read(root, SESSION)
    assert any(line.get("unread") == "script" for line in lines), lines


def _broken_launches_dir(root: Path) -> None:
    """The launches record made unwritable: the directory of the records is
    a file, so the rule's own append raises and its fault path logs."""
    import shutil

    directory = root / ".factory" / "local" / "hooks" / "launches"
    if directory.is_dir():
        shutil.rmtree(directory)
    directory.parent.mkdir(parents=True, exist_ok=True)
    directory.write_text("not a directory", encoding="utf-8")


def _last_event(root: Path) -> dict:
    import datetime

    directory = Path(root) / ".factory" / "local" / "events"
    stamp = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    daily = directory / f"{stamp}.jsonl"
    rows = [json.loads(row) for row in daily.read_text(encoding="utf-8").splitlines() if row]
    assert rows, "the fault logged no event"
    return rows[-1]


def test_the_launch_fault_is_logged_as_the_launch_line(tmp_path):
    """The rule's own words at the record write (ORCH-114): a launch whose
    record could not be written logs the unread event marked
    ``failed="launch"`` — the keyword the report's three readers pair and
    count by (WR-origin-report-C1-4)."""
    root = rule_projects.story_project(tmp_path).root
    _broken_launches_dir(root)
    code, _out, err = run_hook(_post_tool_use(root), "notify", entries=(ROW,), env=_env(root))
    assert code == 0, err
    event = _last_event(root)
    assert event["type"] == "workflow.launch_unread", event
    assert event["reason"] == "write", event
    assert event["failed"] == "launch", event


def test_the_clears_fault_is_logged_as_began(tmp_path):
    """The clear's line that could not be written logs the unread event
    marked ``failed="began"`` (WR-origin-report-C1-4) — no launch, and no
    reader of the report counts it as one."""
    root = rule_projects.story_project(tmp_path).root
    _broken_launches_dir(root)
    payload = {
        "hook_event_name": "SessionStart",
        "source": "clear",
        "session_id": SESSION,
        "cwd": str(root),
    }
    code, _out, err = run_hook(payload, "notify", entries=(ROW,), env=_env(root))
    assert code == 0, err
    event = _last_event(root)
    assert event["type"] == "workflow.launch_unread", event
    assert event["reason"] == "write", event
    assert event["failed"] == "began", event
