"""``vsdd doctor`` through the hook runner (plan doctor.md 7, ``th:live``,
``th:no_marker``, ``th:selftest``): the marker of the very call, the
implementer blocked by gate-guard, and the gates' selftest as a row.
"""

from __future__ import annotations

import json
from pathlib import Path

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


def selftest_repeat_wanted(cases) -> bool:
    """ORCH-89: the load shape of the measured failure, judged from the
    selftest's own case records -- every case not blocked is a wrong_block
    whose detail begins ``blocked as <its own rule>/runner_timeout``. A real
    failure (a case that did not block, or one whose detail names another
    rule's timeout) is not the load's shape and is not repeated."""
    offenders = [one for one in cases if one.get("status") != "blocked"]
    if not offenders:
        return False
    return all(
        one.get("status") == "wrong_block"
        and str(one.get("detail", "")).startswith(
            f"blocked as {one.get('rule')}/runner_timeout")
        for one in offenders
    )


def selftest_case_records(home) -> list:
    """The selftest's own case records, from the same command the row runs:
    doctor's ``hooks.selftest`` row drops each case's detail, so the measured
    failure reads ``tests-first:no_red_evidence (wrong_block)`` and the
    summary alone cannot tell the load's shape from a real one (ORCH-89).
    The records are of a second selftest run in this test process --
    ``cmd_hooks.selftest`` is called again here -- and not of the first
    answer the doctor call judged: until doctor's row carries each case's
    detail (ORCH-89 part (1), left-for-builder), the first answer cannot be
    re-judged from its own record."""
    from vsdd.cli import cmd_hooks

    result, _code = cmd_hooks.selftest(
        NEXT / "plugins" / "vsdd-factory", sup.base_environ(home))
    return result.get("cases", [])


def doctor_selftest_line(project, home):
    """ORCH-89: one doctor call's ``hooks.selftest`` line, a first answer
    judged from the selftest's own case records: a descheduled runner under
    the machine's load can let every failing case answer with its rule's
    timeout code instead of the asked one, and the selftest counts that as a
    failed hook; the helper repeats once for that shape, and a real failure
    repeats and still fails. The case records are of a second selftest run
    (selftest_case_records runs ``cmd_hooks.selftest`` again in this
    process), not of the first answer; when the second run differs from the
    first, the judgement is not of the answer doctor gave (ORCH-89's parts
    (1) and (2) stay left-for-builder)."""
    code, out, _err = sup.doctor(project, "doctor", "--json", home=home, tty=True)
    built = json.loads(out)
    line = sup.find_line(built, "hooks.selftest")
    if line["status"] == "fail" and selftest_repeat_wanted(selftest_case_records(home)):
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


def test_helper_repeats_the_measured_load_shape(tmp_path, home, monkeypatch):
    """ORCH-89: the helper's judgement, fed through doctor's real row. The
    measured first answer -- the row ``tests-first:no_red_evidence
    (wrong_block)``, whose case record carries ``blocked as
    tests-first/runner_timeout`` -- is written by checks_hooks.selftest_row
    over the selftest's own case records; the helper repeats once on it and
    returns the second answer."""
    from vsdd.cli import cmd_hooks
    from vsdd.doctor import checks_hooks

    cases = [
        {"rule": "tests-first", "code": "no_red_evidence", "status": "wrong_block",
         "detail": "blocked as tests-first/runner_timeout"},
        {"rule": "gate-guard", "code": "allow", "status": "blocked", "detail": ""},
    ]

    def measured_shape(plugin_root, environ):
        return {"launcher": str(Path(plugin_root) / "py" / "launch.sh"),
                "cases": [dict(one) for one in cases],
                "uncovered": [],
                "gates": []}, 1

    monkeypatch.setattr(cmd_hooks, "selftest", measured_shape)
    row = checks_hooks.selftest_row(sup.env_of(tmp_path, home=home))[0]
    assert row.status == "fail", row
    assert row.summary == ("the selftest failed: "
                           "tests-first:no_red_evidence (wrong_block)"), row

    ok = {"checks": [{"id": "hooks.selftest", "status": "ok",
                      "summary": "the selftest ran 10 cases over 10 gates, "
                                 "all blocked as asked"}]}
    # the first answer is the measured row as doctor's JSON carries it
    measured = {"checks": [{"id": row.id, "status": row.status,
                            "summary": row.summary}]}
    answers = iter([json.dumps(measured), json.dumps(ok)])
    calls: list = []

    def fake_doctor(project, *args, **kwargs):
        calls.append({"project": project})
        return 0, next(answers), ""

    monkeypatch.setattr(sup, "doctor", fake_doctor)
    line = doctor_selftest_line(tmp_path, home)
    assert len(calls) == 2, f"the helper must repeat once, it called {len(calls)} times"
    assert line["status"] == "ok", line
    assert "all blocked as asked" in line["summary"]


def test_selftest_repeat_wanted_judges_only_the_load_shape():
    """co-tests-late-a-C1-2: the ``only when`` half of the helper's
    judgement. The measured shape -- a tests-first wrong_block whose detail
    names its own rule's runner_timeout, every other case blocked -- wants
    the repeat; every case blocked, a case that did not block, a
    wrong_block that names ANOTHER rule's timeout, and the measured shape
    beside a second, real wrong_block do not."""

    def case(rule, code, status, detail=""):
        return {"rule": rule, "code": code, "status": status, "detail": detail}

    measured = case(
        "tests-first", "no_red_evidence", "wrong_block",
        "blocked as tests-first/runner_timeout instead of "
        "tests-first/no_red_evidence",
    )
    # the measured load shape: every case not blocked is that wrong_block
    assert selftest_repeat_wanted([
        measured,
        case("gate-guard", "allow", "blocked"),
        case("sibling-walls", "allow", "blocked"),
    ]) is True
    # every case blocked: nothing failed, so nothing is repeated
    assert selftest_repeat_wanted([
        case("tests-first", "no_red_evidence", "blocked"),
        case("gate-guard", "allow", "blocked"),
    ]) is False
    # a case that did not block: a real failure
    assert selftest_repeat_wanted([
        case("tests-first", "no_red_evidence", "not_blocked"),
    ]) is False
    # a wrong_block whose detail names ANOTHER rule's timeout
    assert selftest_repeat_wanted([
        case("tests-first", "no_red_evidence", "wrong_block",
             "blocked as gate-guard/runner_timeout instead of "
             "tests-first/no_red_evidence"),
    ]) is False
    # the measured shape beside a second, real wrong_block
    assert selftest_repeat_wanted([
        measured,
        case("gate-guard", "allow", "wrong_block",
             "blocked as gate-guard/allow instead of gate-guard/block"),
    ]) is False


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
