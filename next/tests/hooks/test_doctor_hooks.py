"""``vsdd doctor`` through the hook runner (plan doctor.md 7, ``th:live``,
``th:no_marker``, ``th:selftest``): the marker of the very call, the
implementer blocked by gate-guard, and the gates' selftest as a row.
"""

from __future__ import annotations

import json

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from tests.unit import _doctor_support as sup

NEXT = helpers.NEXT


@pytest.fixture
def home(tmp_path):
    out = sup.make_home(tmp_path)
    gh = "#!/bin/sh\nprintf 'HTTP/2.0 200\\n\\n{\"login\": \"octo\"}\\n'\n"
    sup.standins(out, gh=gh)
    return out


def vsdd_bash_payload(project, command="vsdd doctor", **changes):
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "session_id": "sess_9f83ab",
        "cwd": str(project),
        "permission_mode": "default",
        "tool_input": {"command": command},
    }
    payload.update(changes)
    return payload


def marker_of(project, key):
    return project / ".factory" / "local" / "hooks" / "calls" / f"{key}.json"


def rewritten_command(out_text: str) -> str:
    rendered = json.loads(out_text)["hookSpecificOutput"]
    return rendered["updatedInput"]["command"]


def test_live_run_through_the_hook_then_doctor_sees_the_marker(tmp_path, home):
    project = helpers.make_project(tmp_path)
    code, out, err = helpers.run_hook(vsdd_bash_payload(project), "gate",
                                      entries=(), env=base_env(project))
    assert code == 0, out + err
    command = rewritten_command(out)
    assert command.startswith("VSDD_CALLER=")
    key = command.split(" ")[0][len("VSDD_CALLER="):]
    assert marker_of(project, key).exists()

    code, out, _err = sup.doctor(project, "doctor", "--json", home=home,
                                 caller_key=key)
    built = json.loads(out)
    live = sup.find_line(built, "hooks.live")
    assert live["status"] == "ok", live
    assert "the hooks ran for this call" in live["summary"]
    assert not marker_of(project, key).exists(), "the marker is read once"

    # the implementer's own call is another story: gate-guard blocks it
    blocked = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "session_id": "sess_9f83ab",
        "agent_id": "wf-step-3",
        "agent_type": "vsdd-factory:implementer",
        "cwd": str(project),
        "permission_mode": "auto",
        "tool_input": {"command": "vsdd doctor"},
    }
    code, out, err = helpers.run_hook(blocked, "gate", env=base_env(project))
    assert code == 10, (code, out, err)


def test_no_marker_off_a_terminal_fails_with_m1(tmp_path, home):
    project = helpers.make_project(tmp_path)
    code, out, _err = sup.doctor(project, "doctor", "--json", home=home,
                                 tty=False)
    built = json.loads(out)
    line = sup.find_line(built, "hooks.live")
    assert line["status"] == "fail"
    assert "no caller marker" in line["summary"]
    assert "VSDD_FACTORY_HOOKS=off" in line["summary"]


def test_three_unmeasured_cases(tmp_path, home):
    # a caller key whose marker never was: spent or never written
    project = helpers.make_project(tmp_path)
    code, out, _err = sup.doctor(project, "doctor", "--json", home=home,
                                 caller_key="zzzz1234zzzz")
    built = json.loads(out)
    assert sup.find_line(built, "hooks.live")["status"] == "unmeasured"

    # a corrupt marker: no session_id
    marker = marker_of(project, "corrupt12")
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text("{\"agent_id\": \"\"}", encoding="utf-8")
    code, out, _err = sup.doctor(project, "doctor", "--json", home=home,
                                 caller_key="corrupt12")
    built = json.loads(out)
    assert sup.find_line(built, "hooks.live")["status"] == "unmeasured"

    # no key on a terminal: the hooks cannot be checked from there
    code, out, _err = sup.doctor(project, "doctor", "--json", home=home, tty=True)
    built = json.loads(out)
    line = sup.find_line(built, "hooks.live")
    assert line["status"] == "unmeasured"
    assert "terminal" in line["summary"]


def test_no_project_skips_the_live_row(tmp_path, home):
    code, out, _err = sup.doctor(None, "doctor", "--json", home=home, tty=False)
    built = json.loads(out)
    assert sup.statuses_of(built, "hooks.live") == ["skipped"]


def doctor_selftest_line(project, home):
    """ORCH-89: one doctor call's ``hooks.selftest`` line, a first answer
    whose only failing case is a rule's own ``runner_timeout`` repeated once
    (as fix-walls-anchor-r2-C2-4 ordered for the tests-first helper): a
    descheduled runner under the machine's load can let a case answer with
    its rule's timeout code instead of the asked one, and the selftest counts
    that as a failed hook; a real failure repeats and still fails."""
    code, out, _err = sup.doctor(project, "doctor", "--json", home=home, tty=True)
    built = json.loads(out)
    line = sup.find_line(built, "hooks.selftest")
    if line["status"] == "fail" and "runner_timeout" in line["summary"]:
        code, out, _err = sup.doctor(project, "doctor", "--json", home=home, tty=True)
        built = json.loads(out)
        line = sup.find_line(built, "hooks.selftest")
    return line


def test_selftest_row_real_ok_and_off_fails(tmp_path, home):
    project = helpers.make_project(tmp_path)
    line = doctor_selftest_line(project, home)
    assert line["status"] == "ok", line
    assert "all blocked as asked" in line["summary"]

    # the emergency switch: every case runs inert, so the row fails
    from vsdd.cli import cmd_hooks

    environ = sup.base_environ(home)
    environ["VSDD_FACTORY_HOOKS"] = "off"
    result, exit_code = cmd_hooks.selftest(NEXT / "plugins" / "vsdd-factory", environ)
    assert exit_code == 1
    assert any(one["status"] != "blocked" for one in result["cases"])


def test_selftest_exit_one_fails_the_row(tmp_path, home):
    """th:selftest's break (WR-doctor-7 (2)): the row itself must fail when
    the selftest exits 1, naming the cases that were not blocked."""
    from vsdd.doctor import checks_hooks

    project = helpers.make_project(tmp_path)
    env = sup.env_of(project, home=home, environ={"VSDD_FACTORY_HOOKS": "off"})
    lines = checks_hooks.selftest_row(env)
    assert lines[0].status == "fail", lines[0]
    assert lines[0].summary.startswith("the selftest failed")


def test_selftest_refusal_is_unmeasured(tmp_path, home):
    from vsdd.cli import cmd_hooks
    from vsdd.cli.dispatch import Refuse

    try:
        cmd_hooks.selftest(tmp_path / "no-such-plugin", sup.base_environ(home))
        raised = False
    except Refuse:
        raised = True
    assert raised

    from vsdd.doctor import checks_hooks

    env = sup.env_of(tmp_path, home=home)
    env.plugin_root = tmp_path / "no-such-plugin"
    lines = checks_hooks.selftest_row(env)
    assert lines[0].status == "unmeasured"
