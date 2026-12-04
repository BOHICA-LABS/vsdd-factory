"""The late launch line (ORCH-163): a run whose ``PostToolUse`` capture the
platform cancelled left no line on the record, and under the origin refusals
every step of the run was refused for it. At the run's first acceptance call
the rule reads the run's saved copy and writes the line then, marked late;
a copy missing or unreadable, and a copy no workflow of the manifest names,
leaves the judge to the rows. One case apiece, through the real runner with
the rule's row alone."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import read_events
from tests.unit import origin_sessions as OSession
from vsdd.hooks import launches as LN
from vsdd.hooks import origin as OR
from vsdd.hooks import workflow_manifest as WM
from vsdd.hooks.caller import PLUGIN_ROOT
from vsdd.hooks.registry import RULES

ROW = next(row for row in RULES if row.id == "script-origin")
RUN = "wf_a2c47ea1-daa"
AGENT = "afc0f68ae0c912b1a"
_PLUGIN_PY = str(PLUGIN_ROOT / "py")

#: The recorder's half, run as its own process: the ``PostToolUse`` call the
#: platform makes when the Workflow tool returns, through the real runner,
#: a given number of seconds behind the test's first acceptance call.
_RECORDER_CHILD = (
    "import json, os, sys, time\n"
    "sys.path.insert(0, sys.argv[1])\n"
    "from vsdd.hooks import main as hook_main\n"
    "from vsdd.hooks.registry import RULES\n"
    "row = next(row for row in RULES if row.id == 'script-origin')\n"
    "payload = json.loads(sys.argv[2])\n"
    "time.sleep(float(sys.argv[3]))\n"
    "code = hook_main.run('notify', json.dumps(payload), os.environ, entries=(row,))\n"
    "sys.exit(code)\n"
)

def ENV(project):
    """The closed environment of a runner call in the fixture project."""
    return {
        "VSDD_FACTORY_ROOT": str(project),
        "VSDD_EVENTS_DIR": str(project / ".factory" / "local" / "events"),
        "PATH": os.environ["PATH"],
        "HOME": os.environ["HOME"],
    }


def _fixture(tmp_path: Path, *, copy: bool = True):
    """The leg's session, its record empty, with the one saved copy a run
    keeps: the shipped workflow's text when ``copy``."""
    fx = OSession.build(tmp_path, "A")
    scripts = fx.folder / "workflows" / "scripts"
    (scripts / f"named-{RUN}.js").unlink()
    if copy:
        (scripts / f"late-{RUN}.js").write_text(
            (PLUGIN_ROOT / "workflows" / "story.js").read_text(encoding="utf-8"),
            encoding="utf-8",
        )
    return fx


def _step_payload(fx) -> dict:
    """One acceptance call of the run's step: a step identity whose run is
    the leg's, the leg's agent, the leg's session folder."""
    return {
        "hook_event_name": "PreToolUse",
        "tool_name": "StructuredOutput",
        "session_id": fx.session_id,
        "agent_id": AGENT,
        "agent_type": "vsdd-factory:worker",
        "cwd": str(fx.project),
        "transcript_path": str(fx.folder) + ".jsonl",
        "tool_input": {
            "step": {"run": RUN, "workflow": "named", "subject": "",
                     "name": "s1", "attempt": 1, "method": "worker"},
            "status": "done", "summary": "s", "head": "", "data": {},
        },
    }


def test_the_lost_launch_is_recorded_late(tmp_path):
    """An acceptance call of a run whose record holds no line reads the run's
    saved copy and leaves the launch line marked late; the call is judged
    ``shipped`` as a launch the recorder saw."""
    fx = _fixture(tmp_path)
    payload = _step_payload(fx)
    code, out, err = helpers.run_hook(payload, "gate", entries=(ROW,), env=ENV(fx.project))
    assert code == 0, err
    lines = LN.read(fx.project, fx.session_id)
    assert len(lines) == 1, lines
    assert lines[0]["run"] == RUN and lines[0]["late"] is True, lines
    assert lines[0]["workflow"] == "story", lines
    # the same payload judged now carries the shipped verdict: the launch the
    # recorder missed is on the record
    assert OR.judge(payload, str(fx.project), wait=0.05)["state"] == "shipped"
    # the refusal of the acceptance call wrote no launch by itself: no
    # workflow.launched stands beside the late line
    launched = [event for event in read_events(fx.project)
                if event["type"] == "workflow.launched"]
    assert launched == [], launched


def test_an_edited_copy_is_refused_with_no_line(tmp_path):
    """The same late read of a copy the session edited: no late line is
    written — the late line attests a shipped workflow's launch, and the
    recordless run of any other copy is refused as the rows answer it."""
    fx = _fixture(tmp_path, copy=False)
    copy = fx.folder / "workflows" / "scripts" / f"late-{RUN}.js"
    copy.write_text(
        (PLUGIN_ROOT / "workflows" / "story.js").read_text(encoding="utf-8")
        + "\n// the session's own edited copy\n",
        encoding="utf-8",
    )
    payload = _step_payload(fx)
    code, out, err = helpers.run_hook(payload, "gate", entries=(ROW,), env=ENV(fx.project))
    assert code == 0, err
    assert LN.read(fx.project, fx.session_id) == []
    assert OR.judge(payload, str(fx.project), wait=0.05)["state"] == "no_launch_record"


def test_a_missing_copy_judges_nothing_and_writes_nothing(tmp_path):
    """No saved copy, no line: the judge's own rows answer, and the record
    stays as it was."""
    fx = _fixture(tmp_path, copy=False)
    payload = _step_payload(fx)
    code, out, err = helpers.run_hook(payload, "gate", entries=(ROW,), env=ENV(fx.project))
    assert code == 0, err
    assert LN.read(fx.project, fx.session_id) == []
    assert OR.judge(payload, str(fx.project), wait=0.05)["state"] == "no_launch_record"


def _recorder_payload(fx) -> dict:
    """The ``PostToolUse`` payload of the run's launch: the real recorder's
    call for a launch by name, whose saved copy is the leg's (story.js)."""
    return {
        "hook_event_name": "PostToolUse",
        "tool_name": "Workflow",
        "session_id": fx.session_id,
        "cwd": str(fx.project),
        "transcript_path": str(fx.folder) + ".jsonl",
        "tool_input": {"name": "vsdd-factory:story"},
        "tool_response": {
            "runId": RUN,
            "scriptPath": str(fx.folder / "workflows" / "scripts" / f"late-{RUN}.js"),
        },
    }


def test_the_recorder_answer_within_the_wait_makes_no_late_line(tmp_path):
    """The recorder writes its line while the first acceptance call waits
    (finding C1-1): the late read of the record meets it there, so no late
    line is written beside it, and the run's second call is judged shipped on
    the recorder's own line."""
    fx = _fixture(tmp_path)
    payload = _step_payload(fx)
    recorder = subprocess.Popen(
        [sys.executable, "-B", "-c", _RECORDER_CHILD, _PLUGIN_PY,
         json.dumps(_recorder_payload(fx)), "0.3"],
        env={**ENV(fx.project), "PYTHONDONTWRITEBYTECODE": "1"},
        stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )
    code, out, err = helpers.run_hook(payload, "gate", entries=(ROW,), env=ENV(fx.project))
    assert code == 0, err
    assert recorder.wait(timeout=30) == 0, recorder.stderr.read()
    lines = LN.read(fx.project, fx.session_id)
    assert lines and lines[0]["run"] == RUN, lines
    assert [line for line in lines if line.get("late") is True] == [], lines
    assert OR.judge(payload, str(fx.project), wait=0.05)["state"] == "shipped"


def test_the_recorders_line_after_the_wait_is_the_same_launch(tmp_path):
    """The recorder later than the wait (finding C1-1): its line follows the
    late line of the same launch — one launch, recorded twice — and the
    run's later calls are judged shipped, not a launch conflict."""
    fx = _fixture(tmp_path)
    payload = _step_payload(fx)
    code, out, err = helpers.run_hook(payload, "gate", entries=(ROW,), env=ENV(fx.project))
    assert code == 0, err
    lines = LN.read(fx.project, fx.session_id)
    assert len(lines) == 1 and lines[0].get("late") is True, lines
    # the recorder's own capture arrives now, after the wait of O-VERDICT
    code, out, err = helpers.run_hook(
        _recorder_payload(fx), "notify", entries=(ROW,), env=ENV(fx.project)
    )
    assert code == 0, err
    lines = LN.read(fx.project, fx.session_id)
    assert len(lines) == 2, lines
    assert lines[0].get("late") is True, lines
    assert lines[1]["digest"] == lines[0]["digest"] and lines[1]["resume"] is not True, lines
    assert OR.judge(payload, str(fx.project), wait=0.05)["state"] == "shipped"


def test_the_recorders_line_inside_the_window_is_the_same_launch(tmp_path, monkeypatch):
    """Finding C2-1: the recorder's line may land inside the few
    milliseconds between the late read of the record and the late line's
    append — the record then holds the recorder's line first and the late
    line second, both neither a resume, one digest. The same-launch rule is
    order-free: the run's next call is judged shipped, not a launch
    conflict."""
    fx = _fixture(tmp_path)
    payload = _step_payload(fx)
    root = str(fx.project)
    # the recorder's own capture, as its PostToolUse call writes it
    recorder_line, unread = OR.launch_line(
        _recorder_payload(fx),
        WM.read(PLUGIN_ROOT),
        ts=LN.stamp(),
        saved_script=(
            fx.folder / "workflows" / "scripts" / f"late-{RUN}.js"
        ).read_text(encoding="utf-8"),
    )
    assert unread == "" and recorder_line.get("late") is None, recorder_line
    real_read = OR.read_capped

    def read_in_window(path):
        # the recorder writes inside the window: after the late read of the
        # record, before the late line is appended
        text = real_read(path)
        if text:
            LN.append(fx.project, fx.session_id, recorder_line)
        return text

    monkeypatch.setattr(OR, "read_capped", read_in_window)
    line = OR.late_line(payload, root, ts=LN.stamp())
    assert line is not None and line.get("late") is True, line
    LN.append(fx.project, fx.session_id, line)
    lines = LN.read(fx.project, fx.session_id)
    assert [entry.get("late") is True for entry in lines] == [False, True], lines
    # the run's next call: one launch written twice, whoever stands first
    assert OR.judge(payload, root, wait=0.05)["state"] == "shipped"


def test_the_miss_path_waits_once(tmp_path, monkeypatch):
    """Finding C2-2: the wait of O-VERDICT is paid once per call — the late
    read of the record has waited and found no entry, and the judge reads
    the record it left without a second wait on the miss path. A counting
    sleep stands in for both worlds', through the rule's own judge."""
    fx = _fixture(tmp_path, copy=False)  # a recordless run whose copy is missing
    payload = _step_payload(fx)
    root = str(fx.project)
    sleeps: list[float] = []
    clock = {"now": 0.0}

    def fake_monotonic():
        return clock["now"]

    def fake_sleep(seconds):
        sleeps.append(seconds)
        clock["now"] += seconds

    monkeypatch.setattr(
        OR, "time", SimpleNamespace(monotonic=fake_monotonic, sleep=fake_sleep)
    )
    real_judge = OR.judge

    def counting_judge(*args, **kwargs):
        kwargs.setdefault("sleep", fake_sleep)
        return real_judge(*args, **kwargs)

    monkeypatch.setattr(OR, "judge", counting_judge)

    class Ctx:
        event = "PreToolUse"
        tool = "StructuredOutput"

        def __init__(self, raw, project):
            self.raw = raw
            self.root = project
            self.tool_input = raw.get("tool_input")

    ctx = Ctx(payload, root)
    from vsdd.rules import script_origin

    script_origin.check(ctx, None)
    # the miss path's own answer is the rows' for a recordless run
    assert ctx.origin["state"] == "no_launch_record", ctx.origin
    # one wait's worth of sleeps at most: the judge's second wait is gone
    assert len(sleeps) <= OR.WAIT_SECONDS / OR.WAIT_STEP, sleeps
