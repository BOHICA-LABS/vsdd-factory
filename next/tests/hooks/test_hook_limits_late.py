"""The hook core's fail-closed path under the platform's limits (ORCH-161,
ORCH-162, ORCH-168): the raised timeouts and their wires, the launch stamp and
the ``runner_late`` refusal, and the deadline remedy that tells a busy machine
from a slow rule.

Nothing here asserts the verdict of a real cold gate launch: the runner is
driven in process with a given stamp and a given clock (never slept for), and
the launcher with a fake uv of this file's own. The measured bounds of
``tests/hooks/test_latency.py`` are another file's and are not touched.
"""

from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from tests.hooks import _helpers as launcher_helpers
from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env, bash_call, entry, read_events
from tests.hooks._helpers import INTERPRETERS
from vsdd import events as vsdd_events
from vsdd.hooks import main as hook_main
from vsdd.hooks import registry

FIXTURES = "tests.hooks.fixture_rules"

BLOCKING = entry("probe", f"{FIXTURES}.blocking")
ADVISING = entry("probe", f"{FIXTURES}.advising")
SLEEPING = entry("slowpoke", f"{FIXTURES}.sleeping")

PLUGIN = Path(registry.__file__).resolve().parents[3]
HOOKS_JSON = PLUGIN / "hooks" / "hooks.json"

#: The busy machine's remedy, as the ruling words it (ORCH-168).
BUSY_REMEDY = "The machine is busy and the checks did not finish in time; call again."

#: The sentence the deadline's remedy gained behind the busy machine's
#: (ORCH-2777): a long or deeply nested command is refused again unless its
#: commands are put into a script file.
SCRIPT_FILE_AGAIN = (
    "If the command is very long or nests command strings deeply and is "
    "refused again, put the commands into a script file and run that file."
)

#: The size's sentence of the deadline's own remedy, where the cause is not
#: the machine (ORCH-2777): it stands before the quarantine's sentence.
SCRIPT_FILE_FIRST = (
    "If the command is very long or nests command strings deeply, it was not "
    "judged in time: put the commands into a script file and run that file, or "
    "type them with fewer levels of nesting."
)


def spec_of(name: str):
    return next(spec for spec in registry.EVENTS if spec.name == name)


def lateness_that_refuses(name: str) -> int:
    """The lateness that leaves less of the row's platform timeout than the
    row's own runner deadline, plus one second: a refusal, read from the row,
    never typed."""
    spec = spec_of(name)
    return int(spec.timeout * 1000 - spec.deadline * 1000 + 1000)


@pytest.fixture
def clock(monkeypatch):
    """The given clock: the runner reads it through ``hook_main._now_ms``,
    and a test moves it, never sleeps."""
    holder = {"now": int(time.time() * 1000)}
    monkeypatch.setattr(hook_main, "_now_ms", lambda: holder["now"])
    return holder


@pytest.fixture(autouse=True, scope="module")
def _leave_the_sleeping_fixture_unimported():
    """The deadline tests drive the sleeping fixture in process, and the
    import of a rule stays in ``sys.modules``. ``test_runner.py`` holds that
    an unselected rule is imported by no call it makes
    (:meth:`~tests.hooks.test_runner.TestSelect.test_unselected_rule_never_imports`),
    and this file sorts before it in the round's line: what this file
    imported is taken back out once its tests are done."""
    yield
    sys.modules.pop("tests.hooks.fixture_rules.sleeping", None)


# --- (a) the five rows and the wires -----------------------------------------


def test_event_rows_hold_raised_timeouts():
    """PreToolUse and UserPromptExpansion 30, PostToolUse, SubagentStart and
    SubagentStop 15, SessionStart and PreCompact as they were, SessionEnd on
    the platform's own budget; every runner deadline is what it was."""
    timeouts = {
        "PreToolUse": 30,
        "UserPromptExpansion": 30,
        "PostToolUse": 15,
        "SubagentStart": 15,
        "SubagentStop": 15,
        "SessionStart": 15,
        "PreCompact": 30,
        "SessionEnd": None,
    }
    deadlines = {
        "SessionStart": 8.0,
        "UserPromptExpansion": 4.0,
        "PreToolUse": 4.0,
        "PostToolUse": 4.0,  # the recorder's deadline inside the limit of 15 (ORCH-163)
        "SubagentStart": 1.0,
        "SubagentStop": 4.0,
        "PreCompact": 25.0,
        "SessionEnd": 1.0,
    }
    for name, timeout in timeouts.items():
        spec = spec_of(name)
        assert spec.timeout == timeout, name
        assert spec.deadline == deadlines[name], name


def test_generated_hooks_json_carries_raised_timeouts():
    document = json.loads(HOOKS_JSON.read_text(encoding="utf-8"))
    hooks = document["hooks"]
    timeouts = {
        "PreToolUse": 30,
        "UserPromptExpansion": 30,
        "PostToolUse": 15,
        "SubagentStart": 15,
        "SubagentStop": 15,
        "SessionStart": 15,
        "PreCompact": 30,
    }
    for name, timeout in timeouts.items():
        handler = hooks[name][0]["hooks"][0]
        assert handler["timeout"] == timeout, name
    end_handler = hooks["SessionEnd"][0]["hooks"][0]
    assert "timeout" not in end_handler  # the platform's own budget


# --- (b) the launcher's stamp ---------------------------------------------------

#: A fake uv of this file's own: it writes the stamp it was started with, so
#: the test reads what the launcher exported, and exits without a runner.
STAMP_UV = """#!/bin/sh
printf '%s' "${VSDD_FACTORY_HOOK_STARTED_MS-}" > "$VSDD_STAMP_OUT"
exit 0
"""

#: A `date` that records its arguments and then behaves as the real one.
RECORDING_DATE = """#!/bin/sh
printf '%s\\n' "$*" >> "$VSDD_DATE_LOG"
exec /bin/date "$@"
"""


def _launch(tmp: Path, project: Path, *, path: str | None = None, extra: dict | None = None,
            **kwargs) -> tuple:
    bin_dir = tmp / "uvbin"
    bin_dir.mkdir(exist_ok=True)
    uv = bin_dir / "uv"
    uv.write_text(STAMP_UV, encoding="utf-8")
    uv.chmod(0o755)
    stamp_out = tmp / "stamp.txt"
    full_path = os.environ["PATH"]
    if path is not None:
        full_path = f"{path}:{full_path}"
    full_path = f"{bin_dir}:{full_path}"  # the fake uv of this file, first, as test_launcher does
    result = launcher_helpers.launch(
        kwargs.pop("interpreter"),
        ["hook", kwargs.pop("mode", "gate")],
        project,
        path=full_path,
        extra_env={"VSDD_STAMP_OUT": str(stamp_out), **(extra or {})},
        **kwargs,
    )
    stamp = stamp_out.read_text() if stamp_out.exists() else None
    return result, stamp


def _fixed_date(tmp: Path, body: str) -> str:
    bin_dir = tmp / "datebin"
    bin_dir.mkdir(exist_ok=True)
    tool = bin_dir / "date"
    tool.write_text(body, encoding="utf-8")
    tool.chmod(0o755)
    return str(bin_dir)


@pytest.mark.parametrize("interpreter", sorted(INTERPRETERS))
def test_launcher_stamps_the_launch(tmp_path, interpreter):
    """The exported stamp is thirteen digits, within two seconds of the test's
    clock, and always over whatever value the environment held."""
    project = launcher_helpers.make_project(tmp_path / "work")
    result, stamp = _launch(tmp_path, project, interpreter=interpreter)
    assert result.returncode == 0, result.stderr
    assert stamp is not None and stamp.isdigit() and len(stamp) == 13, stamp
    assert abs(int(stamp) - int(time.time() * 1000)) < 2000

    result, stamp = _launch(
        tmp_path, project, interpreter=interpreter,
        extra={"VSDD_FACTORY_HOOK_STARTED_MS": "999"},
    )
    assert result.returncode == 0, result.stderr
    assert stamp is not None and stamp.isdigit() and len(stamp) == 13, stamp
    assert stamp != "999"  # the inherited value was overwritten


@pytest.mark.parametrize("interpreter", sorted(INTERPRETERS))
def test_launcher_stamps_a_date_without_percent_n(tmp_path, interpreter):
    """An older BSD date answers the seconds followed by N: the stamp is the
    seconds with three zeros, the start of the second."""
    project = launcher_helpers.make_project(tmp_path / "work")
    date_bin = _fixed_date(tmp_path, '#!/bin/sh\nprintf \'%s\\n\' "1796271925N"\n')
    result, stamp = _launch(tmp_path, project, interpreter=interpreter, path=date_bin)
    assert result.returncode == 0, result.stderr
    assert stamp == "1796271925000", stamp


@pytest.mark.parametrize("interpreter", sorted(INTERPRETERS))
def test_launcher_stamps_nothing_when_date_answers_elsewise(tmp_path, interpreter):
    """Any other answer, and a failing `date`, leave the variable unset, and
    the launch goes on."""
    project = launcher_helpers.make_project(tmp_path / "work")
    result, stamp = _launch(
        tmp_path, project, interpreter=interpreter,
        path=_fixed_date(tmp_path, "#!/bin/sh\nprintf '%s\\n' 'x'\n"),
    )
    assert result.returncode == 0, result.stderr
    assert stamp == "", stamp

    result, stamp = _launch(
        tmp_path, project, interpreter=interpreter,
        path=_fixed_date(tmp_path, "#!/bin/sh\nexit 1\n"),
    )
    assert result.returncode == 0, result.stderr
    assert stamp == "", stamp


@pytest.mark.parametrize("interpreter", sorted(INTERPRETERS))
def test_launcher_starts_no_date_outside_a_factory_project(tmp_path, interpreter):
    """A project that is no factory project is inert before the stamp: no
    `date` at all, and no runner either."""
    project = launcher_helpers.make_project(tmp_path / "work", factory=False)
    date_log = tmp_path / "date.log"
    date_bin = tmp_path / "recording-bin"
    date_bin.mkdir(exist_ok=True)
    tool = date_bin / "date"
    tool.write_text(RECORDING_DATE, encoding="utf-8")
    tool.chmod(0o755)
    result, stamp = _launch(
        tmp_path, project, interpreter=interpreter, path=str(date_bin),
        extra={"VSDD_DATE_LOG": str(date_log)},
    )
    assert result.returncode == 0, result.stderr
    assert stamp is None  # the fake uv never ran: the launcher exited first
    assert not date_log.exists() or date_log.read_text() == ""


@pytest.mark.parametrize("interpreter", sorted(INTERPRETERS))
def test_launcher_emergency_switch_starts_no_stamp_date(tmp_path, interpreter):
    """With the emergency switch set the only `date` calls are the event's
    own; none asks for +%s%N."""
    project = launcher_helpers.make_project(tmp_path / "work")
    date_log = tmp_path / "date.log"
    date_bin = tmp_path / "recording-bin"
    date_bin.mkdir(exist_ok=True)
    tool = date_bin / "date"
    tool.write_text(RECORDING_DATE, encoding="utf-8")
    tool.chmod(0o755)
    result, stamp = _launch(
        tmp_path, project, interpreter=interpreter, path=str(date_bin),
        extra={"VSDD_DATE_LOG": str(date_log)},
        hooks_off=True,
    )
    assert result.returncode == 0, result.stderr
    assert stamp is None  # the fake uv never ran: the launcher exited first
    text = date_log.read_text()
    assert "+%s%N" not in text, text
    assert "-u" in text  # the event's own calls


# --- (c) the runner with a given stamp and a given clock ------------------------


def _events_of_type(events, type_):
    return [event for event in events if event["type"] == type_]


def test_fresh_stamp_changes_nothing(clock, tmp_path):
    project = helpers.make_project(tmp_path)
    env = base_env(project, {"VSDD_FACTORY_HOOK_STARTED_MS": str(clock["now"])})
    code, out, err = helpers.run_hook(bash_call(project, "echo hi"), "gate",
                                      entries=(BLOCKING,), env=env)
    assert code == 10, err
    assert "fixture_block" in err, err
    assert _events_of_type(read_events(project), "runner.late") == []


def test_two_and_a_half_seconds_late_runs_the_rule(clock, tmp_path):
    """A launch late beyond the event's bound, but early enough for the rules:
    the rule runs and its verdict stands; one runner.late with its
    milliseconds, refusing nothing."""
    project = helpers.make_project(tmp_path)
    late = 2500
    env = base_env(project, {"VSDD_FACTORY_HOOK_STARTED_MS": str(clock["now"] - late)})
    code, out, err = helpers.run_hook(bash_call(project, "echo hi"), "gate",
                                      entries=(BLOCKING,), env=env)
    assert code == 10, err
    assert "fixture_block" in err, err  # the rule ran
    events = _events_of_type(read_events(project), "runner.late")
    assert len(events) == 1, events
    assert events[0]["ms"] == late
    assert events[0]["refused"] is False
    assert events[0]["mode"] == "gate"


def test_exactly_2000ms_late_writes_no_event(clock, tmp_path):
    project = helpers.make_project(tmp_path)
    env = base_env(project, {"VSDD_FACTORY_HOOK_STARTED_MS": str(clock["now"] - 2000)})
    code, out, err = helpers.run_hook(bash_call(project, "echo hi"), "gate",
                                      entries=(BLOCKING,), env=env)
    assert code == 10, err
    assert _events_of_type(read_events(project), "runner.late") == []


def test_late_launch_refuses_before_any_rule(clock, tmp_path):
    """Later than the row allows (computed from the row: timeout less
    deadline, plus a second): the call ends there, with no rule's verdict in
    it and nothing stored; a runner.late that refused, and the runner's own
    block, are what the log holds."""
    project = helpers.make_project(tmp_path)
    late = lateness_that_refuses("PreToolUse")
    env = base_env(project, {"VSDD_FACTORY_HOOK_STARTED_MS": str(clock["now"] - late)})
    code, out, err = helpers.run_hook(bash_call(project, "echo hi"), "gate",
                                      entries=(BLOCKING,), env=env)
    assert code == 10, err
    assert "runner_late" in err, err
    assert "the machine is busy: this check started" in err, err
    assert "fixture_block" not in err, err  # no rule ran
    events = read_events(project)
    late_events = _events_of_type(events, "runner.late")
    assert len(late_events) == 1, events
    assert late_events[0]["refused"] is True
    assert late_events[0]["ms"] == late
    blocks = _events_of_type(events, "rule.block")
    assert len(blocks) == 1, events
    assert blocks[0]["rule"] == "runner"
    assert blocks[0]["code"] == "runner_late"


@pytest.mark.parametrize("payload_name,on", [
    ("SubagentStop/step.json", (("SubagentStop", ()),)),
    ("PostToolUse/origin-verdict-workflow.json", (("PostToolUse", ("Workflow",)),)),
])
def test_late_launch_refuses_nothing_on_notify_events(
    clock, tmp_path, payload_name, on
):
    """The same stamp on a notify event refuses nothing: the rule runs and
    the event is logged, refusing False."""
    project = helpers.make_project(tmp_path)
    late = lateness_that_refuses("PreToolUse")  # late enough for a gate refusal
    env = base_env(project, {"VSDD_FACTORY_HOOK_STARTED_MS": str(clock["now"] - late)})
    rule = entry("recorder", f"{FIXTURES}.advising", on=on)
    code, out, err = helpers.run_hook(helpers.payload(payload_name), "notify",
                                      entries=(rule,), env=env)
    assert code == 0, err
    events = _events_of_type(read_events(project), "runner.late")
    assert len(events) == 1, events
    assert events[0]["refused"] is False


@pytest.mark.parametrize("raw", [None, "", "abc", "12.5", "9" * 5000])
def test_unreadable_stamps_behave_as_no_stamp(clock, tmp_path, raw):
    """Unset, empty, not all digits, thousands of digits (past the
    interpreter's own int(string) digit limit; C1-2), or a stamp ten seconds
    in the future: each behaves exactly as no stamp — the rule runs, and no
    event."""
    project = helpers.make_project(tmp_path)
    extra = {} if raw is None else {"VSDD_FACTORY_HOOK_STARTED_MS": raw}
    env = base_env(project, extra)
    code, out, err = helpers.run_hook(bash_call(project, "echo hi"), "gate",
                                      entries=(BLOCKING,), env=env)
    assert code == 10, err
    assert "fixture_block" in err, err
    assert _events_of_type(read_events(project), "runner.late") == []


def test_future_stamp_behaves_as_no_stamp(clock, tmp_path):
    project = helpers.make_project(tmp_path)
    env = base_env(project, {"VSDD_FACTORY_HOOK_STARTED_MS": str(clock["now"] + 10_000)})
    code, out, err = helpers.run_hook(bash_call(project, "echo hi"), "gate",
                                      entries=(BLOCKING,), env=env)
    assert code == 10, err
    assert "fixture_block" in err, err
    assert _events_of_type(read_events(project), "runner.late") == []


def test_stamp_is_read_against_the_wall_clock(tmp_path):
    """No clock replaced (ORCH-161): a wall-clock stamp old enough to refuse
    ends in runner_late, and a fresh wall-clock stamp gives the fixture's own
    block. With the stamp read against any other clock a real stamp reads as
    unreadable and the late check falls off without a sound."""
    project = helpers.make_project(tmp_path)
    stamp = int(time.time() * 1000) - lateness_that_refuses("PreToolUse")
    env = base_env(project, {"VSDD_FACTORY_HOOK_STARTED_MS": str(stamp)})
    code, out, err = helpers.run_hook(bash_call(project, "echo hi"), "gate",
                                      entries=(BLOCKING,), env=env)
    assert code == 10, err
    assert "runner_late" in err, err
    assert "fixture_block" not in err, err
    refused_late_events = len(_events_of_type(read_events(project), "runner.late"))

    fresh = base_env(
        project, {"VSDD_FACTORY_HOOK_STARTED_MS": str(int(time.time() * 1000))}
    )
    code, out, err = helpers.run_hook(bash_call(project, "echo hi"), "gate",
                                      entries=(BLOCKING,), env=fresh)
    assert code == 10, err
    assert "fixture_block" in err, err
    # the fresh call wrote no runner.late of its own
    late_events = _events_of_type(read_events(project), "runner.late")
    assert len(late_events) == refused_late_events, late_events


def test_refusal_captures_the_payload_and_logs_the_call(clock, tmp_path):
    """The refusal path keeps the capture and the debug lines of every path
    (ORCH-161): with VSDD_FACTORY_HOOKS_CAPTURE on a scratch directory and
    VSDD_FACTORY_HOOKS_DEBUG=1, a refused call leaves the capture file and one
    runner.call of code exit_10."""
    project = helpers.make_project(tmp_path)
    capture = tmp_path / "capture"
    late = lateness_that_refuses("PreToolUse")
    env = base_env(project, {
        "VSDD_FACTORY_HOOK_STARTED_MS": str(clock["now"] - late),
        "VSDD_FACTORY_HOOKS_CAPTURE": str(capture),
        "VSDD_FACTORY_HOOKS_DEBUG": "1",
    })
    code, out, err = helpers.run_hook(bash_call(project, "echo hi"), "gate",
                                      entries=(BLOCKING,), env=env)
    assert code == 10, err
    assert "runner_late" in err, err
    captured = list(capture.glob("PreToolUse/*.json"))
    assert captured, sorted(str(path) for path in capture.rglob("*"))
    calls = _events_of_type(read_events(project), "runner.call")
    assert len(calls) == 1, calls
    assert calls[0]["code"] == "exit_10", calls


def test_refusal_names_the_tool_and_heeds_the_explain_wall(clock, tmp_path):
    """The refusal is emitted as every block of the call is
    (fix-hook-limits-C1-1): the head names the caller's tool, and the More:
    line only where the caller's wall row grants explain."""
    project = helpers.make_project(tmp_path)
    late = lateness_that_refuses("PreToolUse")

    env = base_env(project, {"VSDD_FACTORY_HOOK_STARTED_MS": str(clock["now"] - late)})
    code, out, err = helpers.run_hook(bash_call(project, "echo hi"), "gate",
                                      entries=(BLOCKING,), env=env)
    assert code == 10, err
    assert "vsdd-factory blocked this Bash call. [runner/runner_late" in err, err
    assert "More: vsdd explain " in err, err

    held = base_env(project, {"VSDD_FACTORY_HOOK_STARTED_MS": str(clock["now"] - late)})
    payload = bash_call(project, "echo hi", agent_type="vsdd-factory:holdout-evaluator")
    code, out, err = helpers.run_hook(payload, "gate", entries=(BLOCKING,), env=held)
    assert code == 10, err
    assert "vsdd-factory blocked this Bash call. [runner/runner_late" in err, err
    assert "More: vsdd explain" not in err, err


# --- (d) ORCH-162: the step store through the real rule --------------------------


def _step_payload(p) -> dict:
    from tests.hooks.test_step_results import a_result

    return {
        "hook_event_name": "PreToolUse",
        "tool_name": "StructuredOutput",
        "session_id": "sess-rules",
        "agent_type": "vsdd-factory:implementer",
        "agent_id": "agent-7",
        "cwd": str(p.root),
        "tool_input": a_result(p),
    }


def test_step_record_refused_by_a_late_launch(clock, tmp_path):
    """ORCH-162: through the real rule, a StructuredOutput call carrying a
    valid step result, on a stamp too late for the row, leaves no step record
    and no step.recorded; with a fresh stamp it stores and logs."""
    from tests.hooks import rule_projects
    from tests.hooks.origin_steps import SHIPPED_ROW, session as origin_session
    from tests.hooks.test_step_results import ROW, events, stored

    p = rule_projects.story_project(tmp_path)
    late = lateness_that_refuses("PreToolUse")
    env = base_env(p.root, {"VSDD_FACTORY_HOOK_STARTED_MS": str(clock["now"] - late)})
    code, out, err = helpers.run_hook(_step_payload(p), "gate", entries=(ROW,), env=env)
    assert code == 10, err
    assert "runner_late" in err, err
    assert stored(p) is None, err
    assert events(p, "step.recorded") == []

    # the fresh call's payload carries the fence's forms F3 and F4: the
    # stand-in verdict row and the step's session, whose records judge the
    # shipped run — the store's own run_not_live stays the live check.
    keys = origin_session(tmp_path, p.root, session_id="sess-rules",
                          agent_id="agent-7", run=p.run)
    payload = _step_payload(p)
    payload.update(keys)
    env = base_env(p.root, {"VSDD_FACTORY_HOOK_STARTED_MS": str(clock["now"])})
    code, out, err = helpers.run_hook(payload, "gate", entries=(SHIPPED_ROW, ROW), env=env)
    assert code == 0, err
    assert stored(p) is not None, err
    assert events(p, "step.recorded")


# --- (e) ORCH-168: the deadline remedy tells a busy machine from a slow rule ------


@pytest.fixture
def shortened_deadline(monkeypatch):
    """The PreToolUse row with the runner deadline shortened to 0.5 s, built
    as tests/hooks/test_runner.py::test_deadline builds its own."""
    original = registry.EVENTS
    shortened = tuple(
        spec if spec.name != "PreToolUse" else
        type(spec)("PreToolUse", "gate", spec.matcher, spec.timeout, 0.5, spec.on_failure)
        for spec in original
    )
    monkeypatch.setattr(registry, "EVENTS", shortened)
    return shortened


def _seed_timeout(project, count, *, cause=None, rule="slowpoke"):
    """Count `rule.timeout` events of one rule, with or without a cause."""
    from vsdd import events as vsdd_events

    log = vsdd_events.EventLog(project / "events", "seeder")
    for _ in range(count):
        fields = {"rule": rule, "error": "deadline", "fail": "closed"}
        if cause is not None:
            fields["cause"] = cause
        log.log("rule.timeout", "error", **fields)


def _seed_slow(project):
    """One runner.slow of another call, with its documented extras."""
    from vsdd import events as vsdd_events

    log = vsdd_events.EventLog(project / "events", "another-call")
    log.log("runner.slow", "warn", code="exit_0", mode="gate", ms=400)


def _backdate_last(project, type_, seconds):
    """Rewrite the newest line of the given type to `seconds` ago."""
    directory = project / "events"
    days = sorted(directory.glob("*.jsonl"))
    path = days[-1]
    lines = path.read_text(encoding="utf-8").splitlines()
    stamp = (
        datetime.now(timezone.utc) - timedelta(seconds=seconds)
    ).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    for index in range(len(lines) - 1, -1, -1):
        event = json.loads(lines[index])
        if event.get("type") == type_:
            event["ts"] = stamp
            lines[index] = json.dumps(event)
            break
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _timeout_call(project, env):
    return helpers.run_hook(
        bash_call(project, "echo", tool_input={"command": "echo", "sleep": "3"}),
        "gate",
        entries=(SLEEPING,),
        env=env,
    )


def test_deadline_with_a_late_stamp_is_the_busy_machine(clock, tmp_path, shortened_deadline):
    project = helpers.make_project(tmp_path)
    late = 3000
    env = base_env(project, {"VSDD_FACTORY_HOOK_STARTED_MS": str(clock["now"] - late)})
    code, out, err = _timeout_call(project, env)
    assert code == 10, err
    assert "runner_timeout" in err, err
    assert BUSY_REMEDY in err, err
    assert SCRIPT_FILE_AGAIN in err, err  # ORCH-2777: the sentence behind it
    assert "VSDD_FACTORY_HOOKS_QUARANTINE" not in err, err
    timeouts = _events_of_type(read_events(project), "rule.timeout")
    assert len(timeouts) == 1, timeouts
    assert timeouts[0]["cause"] == "load"


def test_deadline_with_a_recent_slow_call_is_load(clock, tmp_path, shortened_deadline):
    """Fresh stamp, but the log holds a runner.slow of another call thirty
    seconds old: load."""
    project = helpers.make_project(tmp_path)
    _seed_slow(project)
    _backdate_last(project, "runner.slow", 30)
    code, out, err = _timeout_call(
        project, base_env(project, {"VSDD_FACTORY_HOOK_STARTED_MS": str(clock["now"])})
    )
    assert code == 10, err
    assert BUSY_REMEDY in err, err
    assert SCRIPT_FILE_AGAIN in err, err  # ORCH-2777: the sentence behind it
    timeouts = _events_of_type(read_events(project), "rule.timeout")
    assert any(event.get("cause") == "load" for event in timeouts), timeouts


@pytest.mark.parametrize("age", [120, None])
def test_deadline_without_load_names_the_quarantine(
    clock, tmp_path, shortened_deadline, age
):
    """No slow event, or one two minutes old: the deadline's own remedy, the
    size's sentence before the quarantine's, and cause rule (ORCH-2777)."""
    project = helpers.make_project(tmp_path)
    if age is not None:
        _seed_slow(project)
        _backdate_last(project, "runner.slow", age)
    code, out, err = _timeout_call(
        project, base_env(project, {"VSDD_FACTORY_HOOK_STARTED_MS": str(clock["now"])})
    )
    assert code == 10, err
    assert "runner_timeout" in err, err
    assert SCRIPT_FILE_FIRST in err, err  # ORCH-2777: the size's sentence
    assert err.index(SCRIPT_FILE_FIRST) < err.index(
        "VSDD_FACTORY_HOOKS_QUARANTINE=slowpoke"
    ), err  # ORCH-2777: the size's remedy stands before the quarantine's
    assert "VSDD_FACTORY_HOOKS_QUARANTINE=slowpoke" in err, err
    timeouts = _events_of_type(read_events(project), "rule.timeout")
    assert timeouts and all(event.get("cause") == "rule" for event in timeouts), timeouts


def test_quarantine_does_not_count_load_deadlines(clock, tmp_path, shortened_deadline):
    """Three rule.timeout events whose cause is load arm nothing; two with no
    cause, or with cause rule, arm the switch as before."""
    project = helpers.make_project(tmp_path)
    env = base_env(project, {
        "VSDD_FACTORY_HOOKS_QUARANTINE": "slowpoke",
        "VSDD_FACTORY_HOOK_STARTED_MS": str(clock["now"]),
    })
    _seed_timeout(project, 3, cause="load")
    code, out, err = _timeout_call(project, env)
    assert code == 10, err  # not skipped: the rule ran into its deadline
    assert "runner_timeout" in err, err

    _seed_timeout(project, 2, cause=None)
    code, out, err = _timeout_call(project, env)
    assert code == 0, err  # quarantined: the rule is skipped

    project = helpers.make_project(tmp_path / "again")
    env = base_env(project, {
        "VSDD_FACTORY_HOOKS_QUARANTINE": "slowpoke",
        "VSDD_FACTORY_HOOK_STARTED_MS": str(clock["now"]),
    })
    _seed_timeout(project, 2, cause="rule")
    code, out, err = _timeout_call(project, env)
    assert code == 0, err  # quarantined here too


def test_three_real_deadlines_arm_the_switch(tmp_path, shortened_deadline):
    """Three real deadlines of one rule in a row, on the real clock, fresh
    stamps, the switch set and no seeded events (ORCH-168): the first two
    strike with cause rule — a deadline's own runner.slow names the rule that
    was running, and is no other call's load — and the third call is
    quarantined, exiting 0 as at the base."""
    project = helpers.make_project(tmp_path)
    for _ in range(2):
        # The stamp is the call's own (widen-fix-hook-limits-r3-C1-1): taken
        # anew before every call, so no call of the three is judged on a
        # stamp a predecessor's deadline has aged past the runner-late line.
        fresh = {
            "VSDD_FACTORY_HOOKS_QUARANTINE": "slowpoke",
            "VSDD_FACTORY_HOOK_STARTED_MS": str(int(time.time() * 1000)),
        }
        env = base_env(project, dict(fresh))
        code, out, err = _timeout_call(project, env)
        assert code == 10, err
        assert "VSDD_FACTORY_HOOKS_QUARANTINE=slowpoke" in err, err
        timeouts = _events_of_type(read_events(project), "rule.timeout")
        assert timeouts and all(event.get("cause") == "rule" for event in timeouts), timeouts

    fresh = {
        "VSDD_FACTORY_HOOKS_QUARANTINE": "slowpoke",
        "VSDD_FACTORY_HOOK_STARTED_MS": str(int(time.time() * 1000)),
    }
    env = base_env(project, dict(fresh))
    code, out, err = _timeout_call(project, env)
    assert code == 0, err  # quarantined: the rule is skipped
    assert "runner_timeout" not in err, err
    # the slowness the two deadlines logged names the rule, never load
    slows = _events_of_type(read_events(project), "runner.slow")
    marked = [event for event in slows if "rule" in event]
    assert marked, slows
    assert all(event["rule"] == "slowpoke" for event in marked), slows


# --- (f) ORCH-201: the events module's own reader of the stamp -------------------


def test_stamp_ms_reads_back_the_writer_stamp():
    """The reader takes back what :func:`vsdd.events.stamp` wrote: epoch
    milliseconds within a second of the clock."""
    read = vsdd_events.stamp_ms(vsdd_events.stamp())
    assert read is not None
    assert abs(read - time.time() * 1000) < 1000


def test_stamp_ms_reads_the_whole_second_form():
    """The shell launcher's whole-second form reads as the instant it spells,
    at the start of its second; the writer's millisecond form keeps the
    milliseconds."""
    whole = datetime(2026, 12, 1, 2, 3, 4, tzinfo=timezone.utc)
    assert vsdd_events.stamp_ms("2026-12-01T02:03:04Z") == int(whole.timestamp() * 1000)
    stamped = datetime(2026, 12, 1, 2, 3, 4, 567000, tzinfo=timezone.utc)
    assert vsdd_events.stamp_ms("2026-12-01T02:03:04.567Z") == int(stamped.timestamp() * 1000)


@pytest.mark.parametrize("ts", [
    None,                              # no string
    20261201020304,                    # no string
    "",                                # the empty string
    "2026-12-01T02:03:04",             # no zone
    "2026-12-01 02:03:04.567Z",        # no T
    "2026-12-01T02:03:04.567+00:00",   # outside the grammar's Z forms
    "2026-13-45T99:03:04Z",            # the right shape, no such instant
])
def test_stamp_ms_unreadable_answers_none(ts):
    """A non-string, the empty string and four malformed spellings answer
    None, none of them raising: an unreadable stamp is no stamp, never a
    fault of the read."""
    assert vsdd_events.stamp_ms(ts) is None
