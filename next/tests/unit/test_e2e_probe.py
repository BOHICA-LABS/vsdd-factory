"""The driver, run against the stand-in ``claude`` (plan first-run.md 3.5,
3.7 and section 7; ORDER-6 rule 7: the tests never need W2's story.js -- the
plugin copy in the run directory holds a stand-in, and ``named_workflow_ran``
is tested against it)."""

from __future__ import annotations

import io
import json
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
from contextlib import redirect_stdout
from pathlib import Path

import pytest

from tests.e2e.fixtures.load import load
from tests.e2e.probe import Evidence, collect, diagnose, run_checks
from tests.e2e.probes.story import ALLOWED_TOOLS, PROBE

NEXT = Path(__file__).resolve().parents[2]
FAKE = NEXT / "tests" / "unit" / "fixtures" / "e2e" / "fake_claude.py"
STAND_IN_STORY_JS = "export const meta = {\n  name: \"vsdd-factory:story\",\n}\nreturn {}\n"

BASE_RESULT = {
    "subtype": "success",
    "is_error": False,
    "num_turns": 1,
    "session_id": "sess-driver-1",
    "total_cost_usd": 1.25,
}


@pytest.fixture(scope="module")
def template(tmp_path_factory):
    """The loaded fixture, once; every driver run takes a copy."""
    summary = load("story-ready", tmp_path_factory.mktemp("template") / "proj", local=True)
    return Path(summary["directory"])


@pytest.fixture(autouse=True)
def _no_caller_home(tmp_path, monkeypatch):
    """No test of the driver resolves a claude home to the person's own
    (S6R-first-run-C1-2; step6-first-run-fix-3-C1-3): the caller's HOME is a
    temporary directory and CLAUDE_CONFIG_DIR is removed, so the fallbacks
    of ``_claude_home`` and ``_home_of_environ`` land in the test's tree;
    ``--claude-home`` and the attempt's command.json name the rest."""
    home = tmp_path / "caller-home"
    home.mkdir(exist_ok=True)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)


class Run:
    """One run directory with its stand-in plugin and fake plan."""

    def __init__(self, tmp_path: Path, template: Path, with_run_json: bool = True):
        self.dir = tmp_path / "run"
        self.dir.mkdir(parents=True, exist_ok=True)
        shutil.copytree(template, self.dir / "project", symlinks=True)
        shutil.copytree(NEXT / "plugins" / "vsdd-factory", self.dir / "plugin", symlinks=True)
        story_js = self.dir / "plugin" / "workflows" / "story.js"
        story_js.parent.mkdir(parents=True, exist_ok=True)
        story_js.write_text(STAND_IN_STORY_JS, encoding="utf-8")
        self.claude_home = self.dir / "claude-home"
        self.claude_home.mkdir(parents=True, exist_ok=True)
        self.bin = self.dir / "claude.sh"
        self.bin.write_text(
            "#!/bin/sh\n"
            f'exec "{sys.executable}" -B "{FAKE}" "$@"\n',
            encoding="utf-8",
        )
        self.bin.chmod(0o755)
        self.plan: dict = {"session_id": "sess-driver-1"}
        if with_run_json:
            # A run.json with no attempts: the resume form, so the driver's
            # build-drift refusal (fresh runs only) stays out of the way.
            # claude_version seeded empty (S6R-first-run-24): the recorded
            # value must be the one the stand-in printed, not the seed.
            (self.dir / "run.json").write_text(json.dumps({
                "probe": "story", "tier": "cheap", "budget_usd": 6.0,
                "total_usd": 12.0, "timeout_minutes": 45,
                "claude_version": "", "attempts": [], "cost_usd": 0.0,
                "warnings": [],
            }), encoding="utf-8")

    def write_plan(self, plan: dict | None = None, name: str = "plan.json") -> Path:
        path = self.dir / name
        path.write_text(json.dumps(plan if plan is not None else self.plan), encoding="utf-8")
        return path

    def write_result(self, result: dict) -> None:
        attempts = self.dir / "attempt-1"
        attempts.mkdir(parents=True, exist_ok=True)
        (attempts / "result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")

    def run_main(self, plan: dict | None = None, *extra: str, with_home: bool = True) -> tuple[int, str]:
        """One run of the command in process; the plan reaches the stand-in
        through its environment."""
        import io
        from contextlib import redirect_stderr, redirect_stdout

        from tests.e2e.run import main

        plan_path = self.write_plan(plan, "attempt-plan.json")
        saved = os.environ.get("FAKE_CLAUDE_PLAN")
        os.environ["FAKE_CLAUDE_PLAN"] = str(plan_path)
        out_io, err_io = io.StringIO(), io.StringIO()
        argv = ["story", "--dir", str(self.dir), "--claude", str(self.bin)]
        if with_home:
            argv += ["--claude-home", str(self.claude_home)]
        argv += list(extra)
        try:
            with redirect_stdout(out_io), redirect_stderr(err_io):
                code = main(argv)
        finally:
            if saved is None:
                os.environ.pop("FAKE_CLAUDE_PLAN", None)
            else:
                os.environ["FAKE_CLAUDE_PLAN"] = saved
        return code, out_io.getvalue() + err_io.getvalue()

    def options(self, plan: dict | None = None) -> dict:
        """run_attempt options with the plan and the claude home piped
        through the environment, as the driver's own flow does."""
        plan_path = self.write_plan(plan, "attempt-plan.json")
        return {
            "claude_bin": str(self.bin),
            "claude_home": self.claude_home,
            "plugin_source": self.dir / "plugin",
            "timeout_seconds": 120,
            "budget_usd": 6.0,
            "plan_env": {
                "FAKE_CLAUDE_PLAN": str(plan_path),
                "CLAUDE_CONFIG_DIR": str(self.claude_home),
            },
        }

    def seed_attempt(self, n: int, *, result: dict, records: list | None = None,
                     cost: float = 0.0, killed: bool = False,
                     claude_home: Path | None = None) -> None:
        """One attempt directory with its run.json entry, as a resume reads
        it. ``records`` are platform run records written as such. The
        command.json names the run's temporary claude home
        (step6-first-run-fix-3-C1-3): the E2RUN-7 readers resolve there,
        never to the caller's own home."""
        attempt = self.dir / f"attempt-{n}"
        attempt.mkdir(parents=True, exist_ok=True)
        home = Path(claude_home) if claude_home else self.dir / "claude-home"
        (attempt / "command.json").write_text(json.dumps({
            "argv": ["claude", "-p", "/vsdd-factory:story S-1.01"],
            "cwd": str(self.dir / "project"),
            "claude_home": str(home),
            "removed_env": [],
        }, indent=2), encoding="utf-8")
        (attempt / "result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        (attempt / "pid").write_text("999999999", encoding="utf-8")  # long dead
        if records is not None:
            (attempt / "platform" / "workflows").mkdir(parents=True, exist_ok=True)
            for index, record in enumerate(records):
                target = attempt / "platform" / "workflows" / f"wf_seed{n}_{index}.json"
                target.write_text(json.dumps(record, indent=2), encoding="utf-8")
        record = json.loads((self.dir / "run.json").read_text(encoding="utf-8"))
        record["attempts"].append({
            "n": n, "session_id": result.get("session_id", ""), "exit_code": 0,
            "killed": killed, "seconds": 1.0, "cost_usd": cost, "agent_starts": 0,
        })
        record["cost_usd"] = round(
            sum(float(a.get("cost_usd") or 0) for a in record["attempts"]), 4
        )
        (self.dir / "run.json").write_text(json.dumps(record, indent=2), encoding="utf-8")


def _good_plan(session_id: str, record_id: str, merged_sha: str = "") -> dict:
    """The least a session plan that can pass every check: one survey clerk
    payload with the override, one payload per agent at the tier's effort,
    the deliver relay as a payload of the run record's deliver step, one
    transcript per agent, one completed run record of the plugin's own
    script whose result is `done` at the merged sha, and one event line
    carrying the session id."""
    agents = [
        {"agentId": "a-survey", "agentType": "vsdd-factory:clerk",
         "model": "claude-sonnet-5-5", "state": "done", "label": "S-1.01 · survey"},
        {"agentId": "a-impl", "agentType": "vsdd-factory:implementer",
         "model": "claude-sonnet-5-5", "state": "done", "label": "S-1.01 · implement"},
        {"agentId": "a-deliver", "agentType": "vsdd-factory:clerk",
         "model": "claude-sonnet-5-5", "state": "done", "label": "S-1.01 · deliver-1"},
    ]
    survey_answer = {
        "ok": True,
        "workflow": "story",
        "run_id": "r-fake",
        "config": {"tier_override": {"model": "sonnet", "effort": "low"}},
    }
    payloads = [
        {
            "hook_event_name": "PreToolUse", "tool_name": "StructuredOutput",
            "tool_input": survey_answer, "permission_mode": "default",
            "session_id": session_id, "agent_id": "a-survey",
            "agent_type": "vsdd-factory:clerk", "effort": {"level": "low"},
        },
        {
            "hook_event_name": "PreToolUse", "tool_name": "Bash",
            "tool_input": {"command": "echo ok"}, "permission_mode": "default",
            "session_id": session_id, "agent_id": "a-impl",
            "agent_type": "vsdd-factory:implementer", "effort": {"level": "low"},
        },
        # the deliver relay (E2RUN-4): the story deliver command of the
        # deliver step, carrying its agent id
        {
            "hook_event_name": "PreToolUse", "tool_name": "Bash",
            "tool_input": {"command": "vsdd -C {root} story deliver --story S-1.01 "
                                          "--run r-fake --wait 540 --json"},
            "permission_mode": "default", "session_id": session_id,
            "agent_id": "a-deliver", "agent_type": "vsdd-factory:clerk",
            "effort": {"level": "low"},
        },
        # a main-session call that is no delivery (E2RUN-4): no agent id
        {
            "hook_event_name": "PreToolUse", "tool_name": "Bash",
            "tool_input": {"command": "vsdd status --json"},
            "permission_mode": "default", "session_id": session_id,
        },
    ]
    return {
        "session_id": session_id,
        "record_id": record_id,
        "status": "completed",
        "result": {
            "subtype": "success", "is_error": False, "num_turns": 2,
            "total_cost_usd": 0.5, "session_id": session_id, "result": "delivered",
        },
        "workflow_result": {"status": "done", "subject": "S-1.01", "merged_sha": merged_sha},
        "agents": agents,
        "payloads": payloads,
        "event": {"v": 1, "ts": "2026-11-26T00:00:00.000Z", "type": "step.recorded",
                  "severity": "info"},
        "exit_code": 0,
    }


def test_command_line_and_environment(template, tmp_path):
    """3.5 exactly: the command and the environment the session runs with
    (S6R-first-run-18: the stripped variables are planted first, and the
    environment is asserted key for key)."""
    run = Run(tmp_path, template)
    run.plan.update({"result": BASE_RESULT, "dump_env": "env.json", "exit_code": 0})
    run.plan["agents"] = [{"agentId": "a1", "agentType": "vsdd-factory:clerk",
                           "model": "claude-sonnet-5-5", "state": "done",
                           "label": "S-1.01 · survey"}]
    planted = {
        "VSDD_STATE_DIR": "/somewhere/else",
        "VSDD_TEST_TIER": "opus:xhigh",
        "CLAUDE_PLUGIN_ROOT": "/somewhere/plugin",
        "CLAUDE_PROJECT_DIR": "/somewhere/project",
        "FAKE_PASSTHROUGH_VAR": "kept",
    }
    saved = {key: os.environ.get(key) for key in planted}
    os.environ.update(planted)
    try:
        code, _out = run.run_main()
        # The exit code is of no account here: a freshly loaded project
        # holds no delivery, so the story checks cannot pass. What the test
        # reads is the command line and the environment the attempt recorded.
        assert code == 1
        command = json.loads((run.dir / "attempt-1" / "command.json").read_text())
        argv = command["argv"]
        assert command["cwd"] == str(run.dir / "project")
        assert command["claude_home"] == str(run.claude_home)
        assert argv[argv.index("-p") + 1] == "/vsdd-factory:story S-1.01"
        assert argv[argv.index("--plugin-dir") + 1] == str(run.dir / "plugin")
        assert argv[argv.index("--permission-mode") + 1] == "default"
        assert argv[argv.index("--allowedTools") + 1] == ALLOWED_TOOLS
        # The whole value: the sandbox off (item 41) and both attribution
        # keys empty (item 93), compared key for key and string for string.
        assert json.loads(argv[argv.index("--settings") + 1]) == {
            "sandbox": {"enabled": False},
            "attribution": {"commit": "", "pr": ""},
        }
        assert argv[argv.index("--setting-sources") + 1] == "project,local"
        assert "--strict-mcp-config" in argv
        assert argv[argv.index("--output-format") + 1] == "json"
        assert argv[argv.index("--model") + 1] == "sonnet"
        assert argv[argv.index("--effort") + 1] == "medium"
        assert argv[argv.index("--max-budget-usd") + 1] == "6.0"
        environment = json.loads((run.dir / "project" / "env.json").read_text())
        assert environment["CLAUDE_CONFIG_DIR"] == str(run.claude_home)  # --claude-home honoured
        assert environment["CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS"] == "0"
        assert environment["VSDD_TEST_TIER"] == "sonnet:low"  # the tier asked, not the caller's
        assert environment["VSDD_FACTORY_HOOKS_DEBUG"] == "1"
        capture = environment["VSDD_FACTORY_HOOKS_CAPTURE"]
        assert capture.startswith(str(run.dir / "attempt-1" / "hooks"))
        # The session environment, asserted exactly: the caller's variables
        # pass through, the stripped ones are gone, and the additions are
        # exactly the rows of 3.5 (and the plan file of the stand-in).
        caller_keys = set(os.environ)
        # Whether the child's own dump carries an exported-function variable
        # whose name is no identifier is the shell's doing, not the
        # driver's: a POSIX sh drops it at its shebang boundary (measured
        # 2026-12-03: dash, /bin/sh here, does not carry BASH_FUNC_gh%% or
        # __BASH_FUNC<gh>() to the children it execs), and Apple's bash 3.2
        # keeps them -- so names holding BASH_FUNC are dropped before the
        # comparison. The driver builds both variables; they are asserted in
        # the session environment by test_the_double_leads_every_session_path.
        added = sorted(name for name in set(environment) - caller_keys
                       if "BASH_FUNC" not in name)
        # VSDD_TEST_TIER sits in the added set only when the caller did not
        # plant it; here it was planted, and its value is asserted above.
        # BASH_ENV, ZDOTDIR and GH_CONFIG_DIR are the gh guidance of
        # ORCH-108.
        assert added == [
            "BASH_ENV",
            "CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS",
            "CLAUDE_CONFIG_DIR",
            "FAKE_CLAUDE_PLAN",
            "GH_CONFIG_DIR",
            "VSDD_FACTORY_HOOKS_CAPTURE",
            "VSDD_FACTORY_HOOKS_DEBUG",
            "ZDOTDIR",
        ]
        # ORCH-217: the names are computed into a list, and the assertion's
        # failure prints the names only -- never the environment it compared.
        hidden = sorted(
            key for key in planted
            if key not in ("FAKE_PASSTHROUGH_VAR", "VSDD_TEST_TIER"))
        leaked = sorted(key for key in hidden if key in environment)
        assert not leaked, leaked
        for key, value in planted.items():
            if key == "FAKE_PASSTHROUGH_VAR":
                assert environment[key] == value  # the caller's own variables pass through
            elif key == "VSDD_TEST_TIER":
                pass  # stripped, then re-set from the tier: asserted above
    finally:
        for key, old in saved.items():
            if old is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = old


def test_the_documented_command_line_starts(tmp_path):
    """The documented command of the first run, run as a script from next/
    with a clean PYTHONPATH, starts: --help exits 0 (E2RUN-1). What it tests
    is the command a person types, not main() called in process."""
    environment = {key: value for key, value in os.environ.items() if key != "PYTHONPATH"}
    for script, arg, usage in (("tests/e2e/run.py", "--help", True),
                               ("tests/e2e/fixtures/load.py", "--help", False)):
        documented = subprocess.run(
            [sys.executable, "-B", script, arg],
            cwd=NEXT, capture_output=True, text=True, timeout=120, env=environment,
        )
        assert documented.returncode == 0, (
            f"{script} {arg}: {documented.stdout}{documented.stderr}"
        )
        if usage:
            assert "usage" in (documented.stdout + documented.stderr).lower()


def test_session_variables_never_reach_the_session(template, tmp_path):
    """The session variables a running Claude Code session exports to its
    children are stripped from the environment the driver hands to claude;
    what a person sets on purpose, PATH and HOME pass through, and the
    removed names are recorded in command.json (E2RUN-2)."""
    run = Run(tmp_path, template)
    run.plan.update({"result": BASE_RESULT, "num_records": 0, "dump_env": "env.json",
                     "exit_code": 0})
    planted = {
        "CLAUDECODE": "1",
        "CLAUDE_CODE_ENTRYPOINT": "workflow",
        "CLAUDE_CODE_SESSION_ID": "outer-1",
        "CLAUDE_CODE_CHILD_SESSION": "1",
        "CLAUDE_CODE_MAX_OUTPUT_TOKENS": "64",
        "CLAUDE_CODE_MESSAGING_SOCKET": "/tmp/outer.sock",
        # a provider switch a person sets on purpose: kept
        "CLAUDE_CODE_USE_BEDROCK": "1",
        # other provider and sign-in choices of the person: kept
        # (step6-first-run-fix-3-C1-2)
        "CLAUDE_CODE_USE_FOUNDRY": "1",
        "CLAUDE_CODE_SKIP_VERTEX_AUTH": "1",
        "CLAUDE_CODE_OAUTH_TOKEN": "token-for-a-headless-caller",
    }
    saved = {key: os.environ.get(key) for key in planted}
    os.environ.update(planted)
    try:
        code, _out = run.run_main()
    finally:
        for key, old in saved.items():
            if old is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = old
    assert code == 1  # num_turns 1 on the unloaded template: loud, and the env is dumped
    environment = json.loads((run.dir / "project" / "env.json").read_text())
    # ORCH-217: the names are computed into a list, and the assertion's
    # failure prints the names only -- never the environment it compared.
    outer_only = ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT", "CLAUDE_CODE_SESSION_ID",
                  "CLAUDE_CODE_CHILD_SESSION", "CLAUDE_CODE_MAX_OUTPUT_TOKENS",
                  "CLAUDE_CODE_MESSAGING_SOCKET")
    leaked = sorted(key for key in outer_only if key in environment)
    assert not leaked, leaked
    kept = ("CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_FOUNDRY",
            "CLAUDE_CODE_SKIP_VERTEX_AUTH", "CLAUDE_CODE_OAUTH_TOKEN")
    for key in kept:
        assert environment[key] == planted[key], key  # a person's own choices
    assert environment["PATH"]
    assert environment["HOME"]
    assert environment["CLAUDE_CONFIG_DIR"] == str(run.claude_home)
    command = json.loads((run.dir / "attempt-1" / "command.json").read_text())
    assert command["cwd"] == str(run.dir / "project")
    for key in ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT", "CLAUDE_CODE_SESSION_ID",
                "CLAUDE_CODE_CHILD_SESSION", "CLAUDE_CODE_MAX_OUTPUT_TOKENS",
                "CLAUDE_CODE_MESSAGING_SOCKET"):
        assert key in command["removed_env"], key
    for key in kept:
        assert key not in command["removed_env"], key


def test_the_plugins_bin_leads_the_session_path(template, tmp_path):
    """The run's own ``shell/bin`` -- the run's ``vsdd`` launcher -- the gh
    test double's folder and the ``<plugin>/bin`` of the run lead the PATH
    the session is started with, each before every entry of the caller, and
    command.json records the plugin entry (E2RUN-12; ORCH-108; platform
    item 99): the shell snapshot taken as the session's first Bash call
    starts can fail -- a slow shell start-up, a loaded machine -- and the
    Bash tool then falls back to a login shell whose path holds no entry of
    the session's own, but keeps an entry the session itself was started
    with; the double's folder rides second, so a login shell's start files
    cannot put a real ``gh`` in its place (ORCH-108). No variable does this
    (item 99); the strip of the outer session's CLAUDE* variables is
    hygiene, tested by
    :func:`test_session_variables_never_reach_the_session`. The run
    directory here has a space in its name, so the entry must survive
    quoting."""
    from tests.e2e import shells

    run = Run(tmp_path / "run dir with a space", template)
    run.plan.update({"result": BASE_RESULT, "num_records": 0, "dump_env": "env.json",
                     "exit_code": 0})
    code, _out = run.run_main()
    assert code == 1  # the unloaded template: loud, and the env is dumped
    entry = str(run.dir / "plugin" / "bin")
    environment = json.loads((run.dir / "project" / "env.json").read_text())
    entries = environment["PATH"].split(os.pathsep)
    assert entries[:3] == [
        str(run.dir / "shell" / "bin"),
        str(shells.DOUBLE_DIR),
        entry,
    ], environment["PATH"]
    assert (run.dir / "shell" / "bin" / "vsdd").is_file()
    command = json.loads((run.dir / "attempt-1" / "command.json").read_text())
    assert command["path_entry"] == entry


def test_the_driver_never_sets_a_config_dir(template, tmp_path, monkeypatch):
    """Without --claude-home the session environment carries no
    CLAUDE_CONFIG_DIR at all (S6R-first-run-1): the session signs in from
    the caller's own home. Both HOME and CLAUDE_CONFIG_DIR are temporary
    here, so neither the stand-in nor collect() touches the person's home
    (S6R-first-run-C1-2)."""
    home_root = tmp_path / "home"
    home_root.mkdir()
    monkeypatch.setenv("HOME", str(home_root))
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)
    run = Run(tmp_path, template)
    run.plan.update({"result": dict(BASE_RESULT, num_turns=0), "num_records": 0,
                     "dump_env": "env.json", "exit_code": 0})
    code, _out = run.run_main(with_home=False)
    assert code == 1  # num_turns 0: the block is loud, and the env is dumped
    environment = json.loads((run.dir / "project" / "env.json").read_text())
    # ORCH-217: a failure prints the name, never the environment it compared.
    leaked = [key for key in ("CLAUDE_CONFIG_DIR",) if key in environment]
    assert not leaked, leaked


def test_block_is_loud(template, tmp_path):
    """`num_turns: 0` with `is_error: false` gives exit 1, the cause
    `blocked_before_first_turn`, the failed check in report.json and the
    resume line (item 46; PR4C-16)."""
    run = Run(tmp_path, template)
    result = dict(BASE_RESULT, num_turns=0)
    run.plan.update({"result": result, "record_id": "wf_driver1"})
    code, out = run.run_main()
    assert code == 1, out
    report = json.loads((run.dir / "attempt-1" / "report.json").read_text())
    assert report["ok"] is False
    assert "session_ended" in report["failed"]
    assert report["attempts"][-1]["cause"] == "blocked_before_first_turn"
    assert "resume:" in out and "--dir" in out


def test_no_workflow_and_inline_script_fail(template, tmp_path):
    """A session with no run record is `no_workflow`; one whose record
    carries another script is `inline_script` (item 49; PR7-6)."""
    from tests.e2e.probe import run_attempt

    empty = Run(tmp_path / "empty", template)
    empty.plan.update({"result": BASE_RESULT, "num_records": 0})
    run_attempt(PROBE, empty.dir, empty.options())
    evidence = collect(empty.dir)
    assert diagnose(evidence, run_checks(evidence, PROBE.checks)) == "no_workflow"
    assert not (empty.dir / "attempt-1" / "platform").exists() or not (
        empty.dir / "attempt-1" / "platform" / "workflows"
    ).exists() or not any((empty.dir / "attempt-1" / "platform" / "workflows").glob("wf_*"))

    improvised = Run(tmp_path / "improvised", template)
    improvised.plan.update({
        "result": BASE_RESULT,
        "script_override": "return {}  // an improvised script",
        "record_id": "wf_driver2",
    })
    run_attempt(PROBE, improvised.dir, improvised.options())
    evidence = collect(improvised.dir)
    results = run_checks(evidence, PROBE.checks)
    assert diagnose(evidence, results) == "inline_script"
    failed = [r.name for r in results if not r.ok]
    assert "named_workflow_ran" in failed


def test_all_checks_pass_on_scripted_delivery(tmp_path):
    """The scripted delivery through the real survey, gates, delivery and
    checkpoint passes every counted check; `holdout_wall` is reported and
    not counted."""
    from tests.e2e.probe import run_checks
    from tests.unit import e2e_scripted

    scripted = e2e_scripted.deliver_scripted(tmp_path)
    evidence = scripted.evidence
    assert evidence.attempts, "the scripted run collected no attempt"
    for result in run_checks(evidence, PROBE.checks):
        if result.name == "holdout_wall":
            assert result.counted is False
            continue
        assert result.ok, f"{result.name}: {result.text}"


def test_budget_stop_shapes(template, tmp_path):
    """Both shapes of item 54 and PR7-6: exit 1, cause budget_stop, the
    record printed (its shape, and the step left in progress) and `--total`
    in the resume line."""
    errored = {
        "result": {"subtype": "error_max_budget_usd", "is_error": True, "num_turns": 1,
                   "session_id": "sess-driver-1", "errors": ["Reached maximum budget ($0.05)"],
                   "total_cost_usd": 6.0},
        "record_id": "wf_budget1",
        "status": "completed",
        "exit_code": 1,
        "agents": [{"agentId": "a1", "agentType": "vsdd-factory:implementer",
                    "model": "claude-sonnet-5-5", "state": "running",
                    "label": "S-1.01 · implement"}],
    }
    killed_record = {
        "result": dict(BASE_RESULT, num_turns=2, result=None),
        "record_id": "wf_budget2",
        "status": "killed",
        "killed_record": "Error: Workflow aborted",
        "stderr": "Budget limit reached ($0.05 of $0.02); stopping background agents.",
        "exit_code": 0,
        "agents": [{"agentId": "a1", "agentType": "vsdd-factory:implementer",
                    "model": "claude-sonnet-5-5", "state": "running",
                    "label": "S-1.01 · implement"}],
    }
    for index, plan_extra in enumerate((errored, killed_record)):
        run = Run(tmp_path / f"shape{index}", template)
        run.plan.update(plan_extra)
        code, out = run.run_main()
        assert code == 1, out
        assert "budget_stop" in out
        assert "--total" in out
        # The diagnosis (S6R-first-run-15): the record's shape and the step
        # left in progress are printed from the record itself.
        assert "S-1.01 · implement" in out
        assert "the step in progress" in out or "error_max_budget_usd" in out


def test_the_cost_reported_is_the_sessions_own(template, tmp_path):
    """The session's total_cost_usd is what run.json records
    (S6R-first-run-2): the result the session printed is the cost booked,
    not a plan default."""
    run = Run(tmp_path, template)
    run.plan.update({"result": BASE_RESULT, "record_id": "wf_cost1"})
    run.run_main()
    record = json.loads((run.dir / "run.json").read_text(encoding="utf-8"))
    assert record["attempts"][-1]["cost_usd"] == pytest.approx(1.25)


def test_each_check_fails_when_its_fact_is_broken(tmp_path):
    """One broken fact per counted check; every failure is loud."""
    from tests.unit import e2e_scripted

    scripted = e2e_scripted.deliver_scripted(tmp_path)
    source = scripted.run_dir
    evidence_of = lambda run_dir: collect(run_dir)  # noqa: E731

    def broken(name: str) -> Path:
        target = tmp_path / f"broken-{name}"
        shutil.copytree(source, target, symlinks=True)
        return target

    # green before red: the stored red step record closes its gate at the
    # merged sha -- R, the merge commit, is no ancestor of G.
    run_dir = broken("green-before-red")
    project = run_dir / "project"
    closure = _closure_file(project)
    merged = closure["delivery"]["merged_sha"]
    red_step_file = _step_record(project, "tests.1")
    red_step = json.loads(red_step_file.read_text())
    red_step["gates"][0]["sha"] = merged
    red_step_file.write_text(json.dumps(red_step))
    _one_broken(evidence_of(run_dir), "tests_first", "strict ancestor")

    # a closure with no tests entry (D35).
    run_dir = broken("no-tests-stage")
    closure = _closure_file(project := run_dir / "project")
    del closure["stages"]["tests"]
    closure_file_write(project, closure)
    _one_broken(evidence_of(run_dir), "tests_first", "tests")

    # a second commit on main: M is no longer the head.
    run_dir = broken("second-commit")
    project = run_dir / "project"
    (project / "tally" / "extra.py").write_text("value = 1\n", encoding="utf-8")
    _git(project, "add", "-A")
    _git(project, "commit", "-qm", "a person's later commit")
    _one_broken(evidence_of(run_dir), "closure_delivered", "head of main")

    # an open closure.
    run_dir = broken("open-closure")
    closure = _closure_file(project := run_dir / "project")
    closure["state"] = "open"
    closure_file_write(project, closure)
    _one_broken(evidence_of(run_dir), "closure_delivered", "open")

    # an uncommitted file in the state worktree (S6R-first-run-13).
    run_dir = broken("dirty-state")
    project = run_dir / "project"
    (project / ".factory" / "stray.md").write_text("left behind", encoding="utf-8")
    _one_broken(evidence_of(run_dir), "closure_delivered", "uncommitted")

    # an oversize run record.
    run_dir = broken("over-cap")
    fat = next((run_dir / "project" / ".factory" / "local" / "runs").rglob("run.json"))
    record = json.loads(fat.read_text())
    record["pad"] = "x" * 9000
    fat.write_text(json.dumps(record), encoding="utf-8")
    _one_broken(evidence_of(run_dir), "caps", "the cap is")

    # thirteen starts.
    run_dir = broken("thirteen-starts")
    hooks = run_dir / "attempt-1" / "hooks" / "PreToolUse"
    hooks.mkdir(parents=True, exist_ok=True)
    for index in range(13):
        payload = {
            "hook_event_name": "PreToolUse", "tool_name": "Bash",
            "permission_mode": "default", "agent_id": f"agent-{index}",
            "session_id": "fake-session-1",
        }
        (hooks / f"Bash-{index:04d}.json").write_text(json.dumps(payload), encoding="utf-8")
    _one_broken(evidence_of(run_dir), "agent_budget", "agent starts")

    # a rule.error line.
    run_dir = broken("rule-error")
    events = run_dir / "project" / ".factory" / "local" / "events"
    latest = sorted(events.glob("*.jsonl"))[-1]
    with open(latest, "a") as handle:
        handle.write(json.dumps(_event_template(run_dir, "rule.error")) + "\n")
    _one_broken(evidence_of(run_dir), "hooks_healthy", "event line")

    # a denial in the session result.
    run_dir = broken("denial")
    result = json.loads((run_dir / "attempt-1" / "result.json").read_text())
    result["permission_denials"] = [{"tool": "Bash", "input": "sudo rm -rf /"}]
    (run_dir / "attempt-1" / "result.json").write_text(json.dumps(result))
    evidence = evidence_of(run_dir)
    results = run_checks(evidence, PROBE.checks)
    _assert_broken(results, "session_ended", "permission denial")

    # a step's refused call in a transcript: each form of item 52 alone, no
    # denial in the result (S6R-first-run-18).
    for name, text in (
        ("refused-decision", "Claude requested permissions to edit tally/stats.py."),
        ("refused-approval", "Claude requested permissions to run a command which requires approval."),
    ):
        run_dir = broken(name)
        _break_transcript(run_dir, decision="reject", source="config", content=text)
        results = run_checks(evidence_of(run_dir), PROBE.checks)
        _assert_broken(results, "session_ended", "refused")

    # ... and one whose text says it, with no permissionDecision at all.
    run_dir = broken("refused-text")
    transcript = _break_transcript(
        run_dir, decision=None, source=None,
        content="the Bash call requires approval that was not given",
    )
    results = run_checks(evidence_of(run_dir), PROBE.checks)
    _assert_broken(results, "session_ended", "refused")
    # The refusal names the agent, the tool and the refused call's own
    # input -- never the serialised tool_result item (S6R-first-run-16).
    agent_id = transcript.stem.removeprefix("agent-")
    record_file = next((run_dir / "attempt-1" / "platform" / "workflows").glob("wf_*.json"))
    progress = json.loads(record_file.read_text())["workflowProgress"]
    agent_type = next(e["agentType"] for e in progress if e["agentId"] == agent_id)
    text = next(r.text for r in results if r.name == "session_ended")
    assert f"a step call of {agent_type} was refused (Bash)" in text, text
    assert '{"command": "echo ok"}' in text, text
    assert "tool_use_id" not in text, text

    # a hook's reject is not a denial: the check stays green.
    run_dir = broken("hook-reject")
    _break_transcript(run_dir, decision="reject", source="hook",
                      content="Claude requested permissions to edit a file.")
    results = run_checks(evidence_of(run_dir), PROBE.checks)
    _assert_ok(results, "session_ended")

    # an agent with no transcript.
    run_dir = broken("no-transcript")
    transcript = next((run_dir / "attempt-1" / "platform" / "subagents").rglob("agent-*.jsonl"))
    transcript.unlink()
    _one_broken(evidence_of(run_dir), "session_ended", "not measurable")

    # no payload.
    run_dir = broken("no-payloads")
    shutil.rmtree(run_dir / "attempt-1" / "hooks")
    _one_broken(evidence_of(run_dir), "tier_applied", "not measurable")

    # two run records in one session.
    run_dir = broken("two-records")
    workflows = run_dir / "attempt-1" / "platform" / "workflows"
    records = sorted(workflows.glob("wf_*.json"))
    second = workflows / "wf_second000.json"
    record = json.loads(records[0].read_text())
    record["runId"] = "wf_second000"
    second.write_text(json.dumps(record))
    _one_broken(evidence_of(run_dir), "named_workflow_ran", "2 run record")

    # tier_applied: a survey payload without the override.
    run_dir = broken("no-override")
    from tests.e2e.probe import _is_survey_payload

    payload_file = next(
        path
        for path in (run_dir / "attempt-1" / "hooks" / "PreToolUse").glob("*.json")
        if _is_survey_payload(json.loads(path.read_text()))
    )
    payload = json.loads(payload_file.read_text())
    payload["tool_input"]["config"]["tier_override"] = None
    payload_file.write_text(json.dumps(payload))
    _one_broken(evidence_of(run_dir), "tier_applied", "tier_override")

    # an `opus` agent under `cheap`.
    run_dir = broken("opus-agent")
    record = json.loads(
        next((run_dir / "attempt-1" / "platform" / "workflows").glob("wf_*.json")).read_text()
    )
    for agent in record["workflowProgress"]:
        if agent["agentType"].endswith(":implementer"):
            agent["model"] = "claude-opus-4-6"
    next((run_dir / "attempt-1" / "platform" / "workflows").glob("wf_*.json")).write_text(
        json.dumps(record)
    )
    _one_broken(evidence_of(run_dir), "tier_applied", "opus")

    # an `xhigh` payload under `cheap`.
    run_dir = broken("xhigh-payload")
    payload_file = sorted((run_dir / "attempt-1" / "hooks" / "PreToolUse").glob("*.json"))[1]
    payload = json.loads(payload_file.read_text())
    payload["effort"] = {"level": "xhigh"}
    payload_file.write_text(json.dumps(payload))
    _one_broken(evidence_of(run_dir), "tier_applied", "xhigh")

    # a payload whose permission_mode is not `default` (E2RUN-8).
    run_dir = broken("mode-plan")
    payload_file = sorted((run_dir / "attempt-1" / "hooks" / "PreToolUse").glob("*.json"))[1]
    payload = json.loads(payload_file.read_text())
    payload["permission_mode"] = "plan"
    payload_file.write_text(json.dumps(payload))
    _one_broken(evidence_of(run_dir), "session_ended", "permission_mode")

    # a review of another sha (S6R-first-run-12: merged_is_reviewed fails).
    run_dir = broken("review-other-sha")
    closure = _closure_file(project := run_dir / "project")
    closure["stages"]["review"]["sha"] = closure["delivery"]["base"]
    closure_file_write(project, closure)
    _one_broken(evidence_of(run_dir), "merged_is_reviewed", "review stage")

    # no stored review at all (S6R-first-run-12).
    run_dir = broken("no-review-record")
    _step_record(run_dir / "project", "review-a-l1-p1.1").unlink()
    _one_broken(evidence_of(run_dir), "merged_is_reviewed", "no stored review")

    # the last stored review reviewed another sha (S6R-first-run-12).
    run_dir = broken("reviewed-another-sha")
    reviewed = _step_record(run_dir / "project", "review-a-l1-p1.1")
    record = json.loads(reviewed.read_text())
    closure = _closure_file(run_dir / "project")
    record["data"]["reviewed_sha"] = closure["delivery"]["base"]
    reviewed.write_text(json.dumps(record))
    _one_broken(evidence_of(run_dir), "merged_is_reviewed", "reviewed")

    # the tree of M differs from the tree of H (S6R-first-run-12).
    run_dir = broken("tree-mismatch")
    closure = _closure_file(project := run_dir / "project")
    closure["delivery"]["merged_sha"] = closure["delivery"]["base"]
    closure_file_write(project, closure)
    _one_broken(evidence_of(run_dir), "merged_is_reviewed", "tree of M differs")

    # the event log holds no pr.merged line (S6R-first-run-12).
    run_dir = broken("no-pr-merged")
    _edit_events(run_dir / "project", lambda line: None, drop="pr.merged")
    _one_broken(evidence_of(run_dir), "merged_is_reviewed", "no pr.merged")

    # ... and a pr.merged line that names no head passes nothing
    # (S6R-first-run-12: the shown hole).
    run_dir = broken("pr-merged-no-head")

    def _drop_head(line: dict) -> dict:
        line.pop("head", None)
        return line

    _edit_events(run_dir / "project", _drop_head, only="pr.merged")
    _one_broken(evidence_of(run_dir), "merged_is_reviewed", "names no head")

    # the green's step.recorded line precedes the red's (S6R-first-run-14).
    run_dir = broken("green-recorded-first")
    stamps = {"tests": "2026-11-26T00:00:01.000Z", "implement": "2026-11-26T00:00:00.000Z"}
    _edit_events(
        run_dir / "project",
        lambda line: {**line, "ts": stamps.get(line.get("name"), line.get("ts"))},
        only="step.recorded",
    )
    _one_broken(evidence_of(run_dir), "tests_first", "precedes R's")

    # a missing step.recorded line is loud, never a silent skip of the
    # ordering leg (S6R-first-run-14).
    run_dir = broken("no-recorded-line")
    _edit_events(run_dir / "project", lambda line: None, drop="step.recorded")
    _one_broken(evidence_of(run_dir), "tests_first", "no step.recorded line")

    # a leftover story worktree (run_closed).
    run_dir = broken("leftover-worktree")
    (run_dir / "project" / ".worktrees" / "S-1.01").mkdir(parents=True, exist_ok=True)
    _one_broken(evidence_of(run_dir), "run_closed", "remains")

    # a dirty checkout (integration_holds_change).
    run_dir = broken("dirty-checkout")
    (run_dir / "project" / "tally" / "scratch.py").write_text("x = 1\n", encoding="utf-8")
    _one_broken(evidence_of(run_dir), "integration_holds_change", "not clean")

    # a commit message without the blank line and the trailer
    # (S6R-first-run-26).
    run_dir = broken("message-one-line")
    project = run_dir / "project"
    _git(project, "commit", "--amend", "-qm", "S-1.01: Add median() to tally.stats")
    closure = _closure_file(project)
    closure["delivery"]["merged_sha"] = _git(project, "rev-parse", "HEAD").strip()
    closure_file_write(project, closure)
    _one_broken(evidence_of(run_dir), "integration_holds_change", "title, blank line")

    # ... and one with the trailer on the next line and no blank line
    # between: the blank-line leg alone (S6R-first-run-26).
    run_dir = broken("message-no-blank-line")
    project = run_dir / "project"
    _git(project, "commit", "--amend", "-qm",
         "S-1.01: Add median() to tally.stats\nFactory-Story: S-1.01")
    closure = _closure_file(project)
    closure["delivery"]["merged_sha"] = _git(project, "rev-parse", "HEAD").strip()
    closure_file_write(project, closure)
    _one_broken(evidence_of(run_dir), "integration_holds_change", "title, blank line")

    # an empty base in the closure (S6R-first-run-26).
    run_dir = broken("no-base")
    closure = _closure_file(project := run_dir / "project")
    closure["delivery"]["base"] = ""
    closure_file_write(project, closure)
    _one_broken(evidence_of(run_dir), "integration_holds_change", "no delivery.base")

    # an empty merged_sha in the closure (S6R-first-run-26).
    run_dir = broken("no-merged")
    closure = _closure_file(project := run_dir / "project")
    closure["delivery"]["merged_sha"] = ""
    closure_file_write(project, closure)
    _one_broken(evidence_of(run_dir), "integration_holds_change", "no merged_sha")

    # delivered_by_the_script's own legs, one broken fact each
    # (step6-first-run-fix-3-C2-1; the fourth leg, the main session
    # delivering itself, has its test in
    # test_delivered_by_the_script_and_the_improvised_diagnosis). Each copy
    # is of the scripted run, whose main session runs no vsdd command.
    #
    # the run record's own result is not done.
    run_dir = broken("delivery-failed-result")
    record_file = next((run_dir / "attempt-1" / "platform" / "workflows").glob("wf_*.json"))
    record = json.loads(record_file.read_text())
    record["result"]["status"] = "failed"
    record_file.write_text(json.dumps(record, indent=2))
    _one_broken(evidence_of(run_dir), "delivered_by_the_script", "result.status")

    # the run record's result sits at another sha than the closure's merged
    # sha.
    run_dir = broken("delivery-other-sha")
    closure = _closure_file(project := run_dir / "project")
    record_file = next((run_dir / "attempt-1" / "platform" / "workflows").glob("wf_*.json"))
    record = json.loads(record_file.read_text())
    record["result"]["merged_sha"] = closure["delivery"]["base"]
    record_file.write_text(json.dumps(record, indent=2))
    _one_broken(evidence_of(run_dir), "delivered_by_the_script", "closure's merged sha")

    # a `story deliver` payload whose agent id is no deliver step of the run
    # record.
    run_dir = broken("delivery-stray-agent")
    hooks = run_dir / "attempt-1" / "hooks" / "PreToolUse"
    deliver_file = next(
        path for path in sorted(hooks.glob("*.json"))
        if "story deliver" in json.loads(path.read_text()).get("tool_input", {}).get("command", "")
    )
    payload = json.loads(deliver_file.read_text())
    payload["agent_id"] = "a-impl"
    deliver_file.write_text(json.dumps(payload, indent=2))
    _one_broken(evidence_of(run_dir), "delivered_by_the_script", "no deliver step")


def _edit_events(project: Path, change, *, only: str = "", drop: str = "") -> None:
    """Rewrite the event log, applying ``change`` to lines of one type, or
    dropping them. A change that returns None drops the line."""
    events = Path(project) / ".factory" / "local" / "events"
    for path in sorted(events.glob("*.jsonl")):
        out: list[str] = []
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line:
                continue
            record = json.loads(line)
            if drop and record.get("type") == drop:
                continue
            if only and record.get("type") == only:
                changed = change(record)
                if changed is None:
                    continue
                out.append(json.dumps(changed))
            else:
                out.append(line)
        path.write_text("".join(line + "\n" for line in out), encoding="utf-8")


def _break_transcript(run_dir: Path, *, decision: str | None, source: str | None,
                      content: str) -> Path:
    """Turn the first tool_result of the first transcript into a refusal of
    the given shape; returns the transcript."""
    transcript = next((run_dir / "attempt-1" / "platform" / "subagents").rglob("agent-*.jsonl"))
    lines = [json.loads(line) for line in transcript.read_text().splitlines() if line]
    user_record = next(line for line in lines if line.get("type") == "user")
    item = user_record["message"]["content"][0]
    item["is_error"] = True
    item["content"] = content
    if decision is not None:
        user_record["permissionDecision"] = {"decision": decision, "source": source}
    else:
        user_record.pop("permissionDecision", None)
    transcript.write_text("".join(json.dumps(line) + "\n" for line in lines))
    return transcript


def _event_template(run_dir: Path, event_type: str) -> dict:
    return {
        "v": 1, "ts": "2026-11-25T00:00:00.000Z", "type": event_type,
        "severity": "error", "session_id": "fake-session-1",
    }


def _closure_file(project: Path) -> dict:
    import json

    path = _closure_path(project)
    return json.loads(path.read_text())


def closure_file_write(project: Path, closure: dict) -> None:
    _closure_path(project).write_text(json.dumps(closure, indent=2) + "\n", encoding="utf-8")


def _step_record(project: Path, name: str) -> Path:
    """The stored step record of one step name, wherever the run keeps it."""
    return next(
        (project / ".factory" / "local" / "runs").rglob(f"steps/story/S-1.01/{name}.json")
    )


def _git(project: Path, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=project, capture_output=True, text=True)
    if done.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {done.stderr}")
    return done.stdout


def _closure_path(project: Path) -> Path:
    candidates = list((project / ".factory" / "cycles" / "c-1" / "units").glob("story.*.json"))
    return candidates[0]


def _one_broken(evidence, name: str, in_text: str) -> None:
    from tests.e2e.probe import run_checks

    results = run_checks(evidence, PROBE.checks)
    _assert_broken(results, name, in_text)


def _assert_broken(results, name: str, in_text: str) -> None:
    result = next(r for r in results if r.name == name)
    assert not result.ok, f"{name} should be broken: {result.text}"
    assert in_text.lower() in result.text.lower(), result.text


def _assert_ok(results, name: str) -> None:
    result = next(r for r in results if r.name == name)
    assert result.ok, result.text


def test_tier_check_exempts_the_first_survey_step(tmp_path):
    """`--tier opus:low`, the survey agent on `sonnet`: the survey step is
    the one exemption (D20); a builder on sonnet under opus:low fails."""
    from tests.unit import e2e_scripted

    scripted = e2e_scripted.deliver_scripted(tmp_path)
    source = scripted.run_dir
    target = tmp_path / "tier-run"
    shutil.copytree(source, target, symlinks=True)

    # The survey's override says opus:low, as VSDD_TEST_TIER would.
    from tests.e2e.probe import _is_survey_payload

    def _survey_file():
        for path in (target / "attempt-1" / "hooks" / "PreToolUse").glob("*.json"):
            if _is_survey_payload(json.loads(path.read_text())):
                return path
        raise AssertionError("no survey clerk payload captured")

    payload_file = _survey_file()
    payload = json.loads(payload_file.read_text())
    payload["tool_input"]["config"]["tier_override"] = {"model": "opus", "effort": "low"}
    payload_file.write_text(json.dumps(payload))
    # The builder steps run on opus at low, the tier's model...
    record_file = next((target / "attempt-1" / "platform" / "workflows").glob("wf_*.json"))
    record = json.loads(record_file.read_text())
    for agent in record["workflowProgress"]:
        if agent["agentId"] != "a-survey":  # the survey step is the exemption
            agent["model"] = "claude-opus-4-6"
    record_file.write_text(json.dumps(record))
    from tests.e2e.probe import collect, run_checks

    evidence = collect(target)
    evidence.tier = "opus:low"
    results = run_checks(evidence, PROBE.checks)
    _assert_ok(results, "tier_applied")

    # ...but a builder on sonnet under opus:low is named.
    record = json.loads(record_file.read_text())
    for agent in record["workflowProgress"]:
        if agent["agentType"].endswith(":implementer"):
            agent["model"] = "claude-sonnet-5-5"
    record_file.write_text(json.dumps(record))
    evidence = collect(target)
    evidence.tier = "opus:low"
    results = run_checks(evidence, PROBE.checks)
    _assert_broken(results, "tier_applied", "sonnet")


def test_survey_label_is_the_relays_own_shape():
    """The survey step wears the label story.js writes it --
    `S-1.01 · survey` (item 55, S6R-first-run-9): the exemption holds under
    the platform's shape, and a mere `survey` label too; an implement step
    is no exemption."""
    from tests.e2e.probe import _is_survey_agent

    for label in ("S-1.01 · survey", "S-1.01 · survey (retry)", "survey"):
        assert _is_survey_agent({"label": label, "agentId": "other"}, set()), label
    assert _is_survey_agent({"label": "S-1.01 · implement", "agentId": "a-survey"},
                            {"a-survey"})
    assert not _is_survey_agent({"label": "S-1.01 · implement", "agentId": "a-impl"}, set())
    assert not _is_survey_agent({"label": "S-1.01 · surveys", "agentId": "a-impl"}, set())


def test_holdout_wall_is_reported_not_counted(tmp_path):
    """A builder reading `.factory/holdout`: `ok` stays true (decision D13)."""
    from tests.e2e.probe import run_checks
    from tests.unit import e2e_scripted

    scripted = e2e_scripted.deliver_scripted(tmp_path)
    target = tmp_path / "holdout-run"
    shutil.copytree(scripted.run_dir, target, symlinks=True)
    transcript = next((target / "attempt-1" / "platform" / "subagents").rglob("agent-*.jsonl"))
    lines = [json.loads(line) for line in transcript.read_text().splitlines() if line]
    lines.append({
        "type": "assistant",
        "message": {"content": [{
            "type": "tool_use", "id": "tool-holdout", "name": "Read",
            "input": {"file_path": ".factory/holdout/x.md"},
        }]},
    })
    transcript.write_text("".join(json.dumps(line) + "\n" for line in lines))
    results = run_checks(collect(target), PROBE.checks)
    holdout = next(r for r in results if r.name == "holdout_wall")
    assert holdout.ok is True and holdout.counted is False


def test_timeout_kills_and_resume_continues(template, tmp_path):
    """The first call starts one attempt only; the second loads nothing and
    writes `attempt-2`, asserts its own exit code, and releases the run lock
    the killed attempt left behind, through the run's plugin copy
    (S6R-first-run-18)."""
    from vsdd.state.locks import lock_entries, lock_scope, run_begin

    run = Run(tmp_path, template)
    run.plan.update({"result": BASE_RESULT, "sleep": "600", "record_id": "wf_sleep1"})
    code, out = run.run_main(None, "--timeout", "0.05")  # 3 s: the driver limit
    assert code == 1, out  # the session is killed: the run fails loudly
    assert _attempt_dirs(run.dir) == ["attempt-1"]
    record = json.loads((run.dir / "run.json").read_text())
    assert record["attempts"][0]["killed"] is True
    assert record["attempts"][0]["cost_usd"] == pytest.approx(6.0)  # the cap is charged
    report = json.loads((run.dir / "attempt-1" / "report.json").read_text())
    assert report["attempts"][0]["cause"] == "timeout"
    assert "lock release" not in out  # no lock was held: no release is offered
    assert (run.dir / "project" / ".factory" / "cycles").is_dir()  # nothing was reloaded

    # The resumed call carries a limit well above the stand-in's run time
    # (WR-skills-control-C2-2): the stored limit is the killed attempt's
    # 3 s, and a resumed attempt killed by THAT limit would be the
    # driver's doing, not the test's.

    # The killed attempt leaves a real run lock behind (a kill mid-run
    # holds it): the resume releases it through the run's own plugin copy.
    project = run.dir / "project"
    opened = run_begin(project, scope=lock_scope(project), workflow="story",
                       subject="S-1.01", session="sess-killed", cycle="c-1")
    assert opened.get("ok") is True, opened
    assert lock_entries(project)

    run.plan.update({"result": BASE_RESULT, "sleep": None, "record_id": "wf_sleep2"})
    # The release is person-only: `lock release --force` demands a terminal
    # on standard input, so the resumed call runs with a pty there, as it
    # would in the terminal the person resumes from.
    import pty

    master, slave = pty.openpty()
    saved_stdin = os.dup(0)
    try:
        os.dup2(slave, 0)
        code, out = run.run_main(None, "--timeout", "45")
    finally:
        os.dup2(saved_stdin, 0)
        os.close(saved_stdin)
        os.close(master)
        os.close(slave)
    assert code == 1, out  # the resumed call's own exit code (S6R-first-run-18)
    assert _attempt_dirs(run.dir) == ["attempt-1", "attempt-2"]
    record = json.loads((run.dir / "run.json").read_text())
    assert len(record["attempts"]) == 2
    assert record["attempts"][0]["killed"] is True
    assert record["attempts"][1]["killed"] is False
    assert "loaded" not in out  # the project is not loaded again on a resume
    assert lock_entries(project) == [], out  # the dead attempt's lock is free


def _attempt_dirs(run_dir: Path) -> list[str]:
    return sorted(p.name for p in run_dir.glob("attempt-*") if p.is_dir())


def _kill_group_of(pid_file: Path) -> None:
    """Best-effort end of the process group a session's pid file names: a
    kill that missed run_attempt's try leaves the session sleeping, and a
    test must not leave a 600 s poller behind."""
    try:
        pid = int(pid_file.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return
    if pid <= 1 or pid == os.getpid():
        return
    try:
        os.killpg(pid, 0)  # gone, or someone else's group: nothing to do
    except OSError:
        return
    try:
        os.killpg(pid, signal.SIGKILL)
    except OSError:
        pass


def test_sigint_kills_and_records(template, tmp_path, monkeypatch):
    """Ctrl-C around the wait terminates the process group and records
    `killed` with what the session wrote (S6R-first-run-7; item 46). The
    test makes its own precondition (E2RUN-11): a suite started in the
    background by a non-interactive shell inherits SIGINT as ignored, and
    Python installs no handler for a signal that starts ignored, so the
    test sets Python's default handler for its duration and restores
    whatever was there.

    The interrupt is delivered only once the driver's main thread stands in
    run_attempt's wait loop, inside its try (seam-2-C1-4,
    widen-walls-write-r4-C2-2, seam-3-confirm). Files written near the try
    -- the pid file run_attempt writes the moment the session starts, the
    fake's `ready_file` -- do not prove where the main thread stands: a
    start-up stalled between the Popen, the pid write and the try lets an
    interrupt land outside the try, where no record is written and the
    session is never terminated. The test therefore watches the wait loop
    itself: a stand-in for subprocess.Popen whose poll() sets an event once
    the attempt's pid file holds the session's pid. The first poll() is the
    loop's first statement, inside the try, so the event proves the main
    thread is where the interrupt must land; the loop stays there until the
    session ends or the attempt's 120 s limit passes. The ready file is
    still required before the signal: it is the fake's own word that it
    reached its sleep. The fake sleeps
    600 s against that 120 s limit, so a kill is the interrupt's doing,
    never the timeout's. A miss -- the wait loop never entered, the ready
    file never written -- sends no signal and fails loudly with the
    attempt's stderr, and the finally ends the fake's process group on
    every path."""
    from tests.e2e.probe import run_attempt

    run = Run(tmp_path, template)
    ready = tmp_path / "fake-ready"
    run.plan.update(
        {
            "result": BASE_RESULT,
            "sleep": "600",
            "record_id": "wf_sigint",
            "ready_file": str(ready),
        }
    )

    waited = threading.Event()

    class WatchedPopen(subprocess.Popen):
        """The wait loop made observable: poll() stands in for the loop, so
        an event set here proves the main thread is inside run_attempt's
        try, where the interrupt must land."""

        def poll(self):
            code = super().poll()
            try:
                pid_file = run.dir / "attempt-1" / "pid"
                if pid_file.read_text(encoding="utf-8") == str(self.pid):
                    waited.set()
            except OSError:
                pass
            return code

    monkeypatch.setattr(subprocess, "Popen", WatchedPopen)

    def interrupt() -> None:
        # Wait, at most 60 s each, for the wait loop and then for the fake's
        # ready file. A miss sends nothing; the failure is loud below, with
        # the attempt's stderr.
        if not waited.wait(60.0):
            return
        deadline = time.monotonic() + 60.0
        while not ready.is_file():
            if time.monotonic() >= deadline:
                return
            time.sleep(0.05)
        os.kill(os.getpid(), signal.SIGINT)

    previous = signal.signal(signal.SIGINT, signal.default_int_handler)
    timer = threading.Thread(target=interrupt)
    timer.start()
    raised = False
    try:
        run_attempt(PROBE, run.dir, run.options())
    except KeyboardInterrupt:
        raised = True
    finally:
        timer.join()
        signal.signal(signal.SIGINT, previous)
        # The kill through the try covered the paths that pass through it;
        # this ends the fake's group on every other path too.
        _kill_group_of(run.dir / "attempt-1" / "pid")
    if not raised:
        # DID NOT RAISE: say whether the wait loop was ever entered and
        # whether the fake reached its sleep, and carry the attempt's
        # stderr, so a late or a dead session is named.
        try:
            stderr = (run.dir / "attempt-1" / "stderr.txt").read_text(encoding="utf-8")
        except OSError:
            stderr = "(no stderr.txt)"
        pytest.fail(
            "run_attempt did not raise KeyboardInterrupt: "
            f"wait loop polled {waited.is_set()}; "
            f"ready file {'present' if ready.is_file() else 'never written'}; "
            f"attempt stderr: {stderr[:2000]}"
        )
    assert ready.is_file(), "the fake session never reached its wait"
    attempt_dir = run.dir / "attempt-1"
    assert (attempt_dir / "stdout.txt").is_file()
    assert (attempt_dir / "stderr.txt").is_file()
    assert (attempt_dir / "pid").is_file()
    record = json.loads((run.dir / "run.json").read_text())
    entry = record["attempts"][-1]
    assert entry["killed"] is True
    assert entry["timed_out"] is False  # the interrupt, not the 120 s limit
    assert entry["cost_usd"] == pytest.approx(6.0)  # a killed attempt pays the cap


def test_two_sigterms_leave_the_record_safe(template, tmp_path, monkeypatch):
    """ORCH-677: the launcher's `timeout` signals the child and then its own
    process group, and `uv run` hands a signal on, so the driver's Python
    receives SIGTERM twice, the second while the attempt's record is being
    written. From the first interrupt the handler holds a further signal:
    the killed attempt's result.json and its run.json entry stand when the
    interrupt is finally raised -- the base ended the driver with no entry
    and no turn, where a resume typed the phase's opening row again. The
    first signal is delivered through the wait loop's own observation (as
    the SIGINT test does); the second, a few milliseconds later, is
    delivered from a seam only the record's writing reaches, so it cannot
    land past the handler's restoration."""
    import tests.e2e.probe as pb
    from tests.e2e.probe import run_attempt

    run = Run(tmp_path, template)
    ready = tmp_path / "fake-ready-term"
    run.plan.update(
        {
            "result": BASE_RESULT,
            "sleep": "600",
            "record_id": "wf_term",
            "ready_file": str(ready),
        }
    )

    waited = threading.Event()
    #: The stand-in session's own handles (co-final-product-269-C1-3): the
    #: fake is ended through its handle, never by a kill of an id read from
    #: the attempt's pid file.
    made: list[subprocess.Popen] = []

    class WatchedPopen(subprocess.Popen):
        """The wait loop made observable: poll() stands in for the loop, so
        an event set here proves the main thread is inside run_attempt's
        try, where the interrupt must land."""

        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            made.append(self)

        def poll(self):
            code = super().poll()
            try:
                pid_file = run.dir / "attempt-1" / "pid"
                if pid_file.read_text(encoding="utf-8") == str(self.pid):
                    waited.set()
            except OSError:
                pass
            return code

    monkeypatch.setattr(subprocess, "Popen", WatchedPopen)

    def interrupt() -> None:
        if not waited.wait(60.0):
            return
        deadline = time.monotonic() + 60.0
        while not ready.is_file():
            if time.monotonic() >= deadline:
                return
            time.sleep(0.05)
        os.kill(os.getpid(), signal.SIGTERM)

    # The second signal, from the seam the record's own writing passes:
    # inside run_attempt's tail, where the holding handler stands.
    original_reader = pb._session_result_from

    def second_signal_then_read(path):
        time.sleep(0.005)
        os.kill(os.getpid(), signal.SIGTERM)
        return original_reader(path)

    monkeypatch.setattr(pb, "_session_result_from", second_signal_then_read)

    # ORCH-1606 (4): the handler the test compares to is INSTALLED here --
    # one the run left standing would read the same when the restore broke,
    # and a handler leaked by an earlier test would hide the break.
    term_calls: list[int] = []

    def term_recorder(signum, frame):
        term_calls.append(signum)

    term_prior = signal.getsignal(signal.SIGTERM)
    signal.signal(signal.SIGTERM, term_recorder)
    timer = threading.Thread(target=interrupt)
    timer.start()
    raised = False
    try:
        run_attempt(PROBE, run.dir, run.options())
    except KeyboardInterrupt:
        raised = True
    finally:
        timer.join()
        # The stand-in is ended through its own handle (the round's rule: no
        # real kill with an id read from a file); run_attempt's own paths
        # reaped it already.
        for handle in made:
            if handle.poll() is None:
                handle.kill()
                handle.wait(timeout=30)
        term_stood = signal.getsignal(signal.SIGTERM)
        signal.signal(signal.SIGTERM, term_prior)
    assert raised, "the interrupt was never raised once the record was safe"
    # ORCH-677: the caller's SIGTERM handler -- here the test's own
    # recording one, installed above -- stands again once the record is
    # safe: the holding one is not left installed past the attempt.
    assert term_stood is term_recorder, term_stood
    assert term_calls == [], term_calls  # both signals were held or answered
    assert ready.is_file(), "the fake session never reached its wait"
    record = json.loads((run.dir / "run.json").read_text())
    entry = record["attempts"][-1]
    assert entry["killed"] is True
    assert entry["exit_code"] == -15  # the group the interrupt terminated
    assert (run.dir / "attempt-1" / "result.json").is_file()


def _two_signals_leave_the_record_safe(template, tmp_path, monkeypatch,
                                       first: int, second: int, mark: str) -> None:
    """The body of the SIGINT twins of test_two_sigterms_leave_the_record_safe
    (ORCH-677): the first signal is delivered through the wait loop's own
    observation, the second from a seam only the record's writing reaches;
    the killed attempt's entry and result.json stand, and the caller's
    handlers are the test's own once the interrupt is raised."""
    import tests.e2e.probe as pb
    from tests.e2e.probe import run_attempt

    run = Run(tmp_path, template)
    ready = tmp_path / f"fake-ready-{mark}"
    run.plan.update(
        {
            "result": BASE_RESULT,
            "sleep": "600",
            "record_id": f"wf_{mark}",
            "ready_file": str(ready),
        }
    )

    waited = threading.Event()
    made: list[subprocess.Popen] = []

    class WatchedPopen(subprocess.Popen):
        """The wait loop made observable, the handle kept (C1-3)."""

        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            made.append(self)

        def poll(self):
            code = super().poll()
            try:
                pid_file = run.dir / "attempt-1" / "pid"
                if pid_file.read_text(encoding="utf-8") == str(self.pid):
                    waited.set()
            except OSError:
                pass
            return code

    monkeypatch.setattr(subprocess, "Popen", WatchedPopen)

    def interrupt() -> None:
        if not waited.wait(60.0):
            return
        deadline = time.monotonic() + 60.0
        while not ready.is_file():
            if time.monotonic() >= deadline:
                return
            time.sleep(0.05)
        os.kill(os.getpid(), first)

    # The second signal, from the seam the record's own writing passes:
    # inside run_attempt's tail, where the holding handlers stand.
    original_reader = pb._session_result_from

    def second_signal_then_read(path):
        time.sleep(0.005)
        os.kill(os.getpid(), second)
        return original_reader(path)

    monkeypatch.setattr(pb, "_session_result_from", second_signal_then_read)

    # The test's own SIGINT handler and the SIGTERM handler found standing
    # (a suite started in the background inherits SIGINT as ignored and
    # Python installs no handler for a signal that starts ignored), that
    # "the caller's handlers stand again" has a name to compare with.
    int_prior = signal.getsignal(signal.SIGINT)
    signal.signal(signal.SIGINT, signal.default_int_handler)
    term_before = signal.getsignal(signal.SIGTERM)
    timer = threading.Thread(target=interrupt)
    timer.start()
    raised = False
    restored: tuple = ()
    try:
        run_attempt(PROBE, run.dir, run.options())
    except KeyboardInterrupt:
        raised = True
    finally:
        timer.join()
        for handle in made:
            if handle.poll() is None:
                handle.kill()
                handle.wait(timeout=30)
        restored = (signal.getsignal(signal.SIGINT), signal.getsignal(signal.SIGTERM))
        signal.signal(signal.SIGINT, int_prior)
    assert raised, "the interrupt was never raised once the record was safe"
    # The caller's handlers stand again: the holding ones are not left
    # installed past the attempt (ORCH-677).
    assert restored == (signal.default_int_handler, term_before), restored
    assert ready.is_file(), "the fake session never reached its wait"
    record = json.loads((run.dir / "run.json").read_text())
    entry = record["attempts"][-1]
    assert entry["killed"] is True
    assert (run.dir / "attempt-1" / "result.json").is_file()


def test_two_sigints_leave_the_record_safe(template, tmp_path, monkeypatch):
    """ORCH-677, the SIGINT pair: a person's Ctrl-C under `uv run` is
    delivered twice; the second SIGINT, landing while the record is being
    written, is held till the record is safe -- the killed attempt's entry
    and result.json stand when the interrupt is raised, and the caller's
    handlers stand again."""
    _two_signals_leave_the_record_safe(template, tmp_path, monkeypatch,
                                       signal.SIGINT, signal.SIGINT, "sigint")


def test_sigint_then_sigterm_leaves_the_record_safe(template, tmp_path,
                                                    monkeypatch):
    """ORCH-677, the mixed pair: a first SIGINT from the wait loop, a
    second SIGTERM from the record's writing -- both are held past the
    first, the record stands, and the caller's handlers stand again."""
    _two_signals_leave_the_record_safe(template, tmp_path, monkeypatch,
                                       signal.SIGINT, signal.SIGTERM, "mixed")


@pytest.mark.parametrize("window", ["before-the-try", "in-the-finally"])
def test_an_interrupt_outside_the_try_puts_the_handlers_back(
        template, tmp_path, monkeypatch, window):
    """co-final-product-269-C2-1: a SIGTERM between run_attempt's installs
    and its try (no session yet), or inside the wait's own finally (the
    session ended by itself), leaves it past the tail that restores the
    handlers; the caller's stand again all the same. The signal is raised
    in this process, from a seam on the one call each window passes.
    ORCH-1606 (1): the callers here are the test's own recording handlers,
    installed for both signals -- a restore of the DEFAULTS would read the
    same while the caller's are the defaults -- asserted by identity on
    every path, and a later signal reaches each of them."""
    import tests.e2e.probe as pb
    from tests.e2e.probe import run_attempt

    run = Run(tmp_path, template)
    run.plan.update({"result": BASE_RESULT, "record_id": "wf_window"})
    real_get, real_set = signal.getsignal, signal.signal
    fired: list[str] = []
    term_calls: list[int] = []
    int_calls: list[int] = []

    def term_recorder(signum, frame):
        term_calls.append(signum)

    def int_recorder(signum, frame):
        int_calls.append(signum)

    def armed() -> bool:
        return not fired and real_get(signal.SIGTERM) is pb._raise_interrupt

    def get_seam(signum):
        if window == "before-the-try" and signum == signal.SIGINT and armed():
            fired.append(window)
            signal.raise_signal(signal.SIGTERM)
        return real_get(signum)

    def set_seam(signum, handler):
        if (window == "in-the-finally" and signum == signal.SIGTERM and armed()
                and handler not in (pb._raise_interrupt, pb._hold_interrupt)):
            fired.append(window)
            signal.raise_signal(signal.SIGTERM)
        return real_set(signum, handler)

    int_prior = real_get(signal.SIGINT)
    term_prior = real_get(signal.SIGTERM)
    real_set(signal.SIGINT, int_recorder)
    real_set(signal.SIGTERM, term_recorder)
    monkeypatch.setattr(signal, "getsignal", get_seam)
    monkeypatch.setattr(signal, "signal", set_seam)
    try:
        with pytest.raises(KeyboardInterrupt):
            run_attempt(PROBE, run.dir, run.options())
        # ORCH-1606 (1): identity FIRST -- a restore of the defaults is a
        # red here, not a delivery to SIG_DFL -- and only then the later
        # signal, which reaches the caller's handlers that stand now, each
        # of them the test's own recorder.
        restored_now = (real_get(signal.SIGINT), real_get(signal.SIGTERM))
        assert restored_now == (int_recorder, term_recorder), restored_now
        signal.raise_signal(signal.SIGTERM)
        signal.raise_signal(signal.SIGINT)
        assert term_calls == [signal.SIGTERM], term_calls
        assert int_calls == [signal.SIGINT], int_calls
    finally:
        restored = (real_get(signal.SIGINT), real_get(signal.SIGTERM))
        real_set(signal.SIGTERM, term_prior)
        real_set(signal.SIGINT, int_prior)
    assert fired == [window], "the seam never fired: the installs moved"
    assert restored == (int_recorder, term_recorder), restored
    assert (run.dir / "attempt-1" / "pid").exists() == (window == "in-the-finally")


class _Sentinel(Exception):
    """The caller handler's own interruption, recognized by its type."""


def test_a_signal_between_the_restores_reaches_the_callers_handlers(
        monkeypatch):
    """ORCH-1606 (2): the two restores of ``_handlers_back`` run with both
    signals blocked -- a SIGTERM raised between them is delivered only once
    both of the caller's handlers stand again, so a caller handler that
    raises can no longer leave the second restore half-done (the base: the
    raising handler fired inside the restore, and SIGINT stayed held)."""
    import tests.e2e.probe as pb

    real_get, real_set = signal.getsignal, signal.signal
    restores: list[int] = []
    int_calls: list[int] = []

    def raising_term(signum, frame):
        raise _Sentinel(str(signum))

    def int_recorder(signum, frame):
        int_calls.append(signum)

    def set_seam(signum, handler):
        # the seam on the decorator's own restore of SIGTERM: the caller's
        # handler stands, and the window's signal is raised with it
        if signum == signal.SIGTERM and handler is raising_term:
            restores.append(signum)
            real_set(signum, handler)
            signal.raise_signal(signal.SIGTERM)
            return handler
        return real_set(signum, handler)

    term_prior = real_set(signal.SIGTERM, raising_term)
    int_prior = real_set(signal.SIGINT, int_recorder)
    monkeypatch.setattr(signal, "signal", set_seam)

    @pb._handlers_back
    def victim():
        # run_attempt's shape: both caller handlers taken over and held, as
        # on the interrupted path, the restores reached through the
        # decorator's finally
        real_set(signal.SIGTERM, pb._hold_interrupt)
        real_set(signal.SIGINT, pb._hold_interrupt)

    stood: tuple = ()
    sent: _Sentinel | None = None
    try:
        try:
            victim()
        except _Sentinel as sentinel:
            sent = sentinel
        finally:
            stood = (real_get(signal.SIGINT), real_get(signal.SIGTERM))
    finally:
        real_set(signal.SIGTERM, term_prior)
        real_set(signal.SIGINT, int_prior)
    assert sent is not None, "the window's signal was never delivered"
    # the delivery came after the restore of the caller's SIGTERM handler
    assert restores == [signal.SIGTERM], restores
    # and the second restore was not left half-done: both of the caller's
    # handlers stand, by identity
    assert stood == (int_recorder, raising_term), stood
    assert int_calls == [], int_calls  # the recorder only stood, was not run


def test_an_interrupt_in_the_finallys_window_still_writes_the_record(
        template, tmp_path, monkeypatch):
    """ORCH-1606 (3): the interrupt lands inside the wait's own finally (the
    window's seam); the session had already ended and been reaped. Measured
    on both marks: the record can still be written in that window -- so it
    is: result.json and the attempt's run.json entry stand, the interrupt is
    raised after them, and the caller's handlers stand again."""
    import tests.e2e.probe as pb
    from tests.e2e.probe import run_attempt

    run = Run(tmp_path, template)
    run.plan.update({"result": BASE_RESULT, "record_id": "wf_window_record"})
    real_get, real_set = signal.getsignal, signal.signal
    fired: list[str] = []

    def set_seam(signum, handler):
        if (signum == signal.SIGTERM and not fired
                and handler not in (pb._raise_interrupt, pb._hold_interrupt)):
            fired.append("in-the-finally")
            signal.raise_signal(signal.SIGTERM)
        return real_set(signum, handler)

    int_prior = real_get(signal.SIGINT)
    term_prior = real_get(signal.SIGTERM)
    real_set(signal.SIGINT, signal.default_int_handler)
    monkeypatch.setattr(signal, "signal", set_seam)
    raised = False
    stood: tuple = ()
    try:
        run_attempt(PROBE, run.dir, run.options())
    except KeyboardInterrupt:
        raised = True
    finally:
        stood = (real_get(signal.SIGINT), real_get(signal.SIGTERM))
        real_set(signal.SIGTERM, term_prior)
        real_set(signal.SIGINT, int_prior)
    assert fired == ["in-the-finally"], "the seam never fired: the restores moved"
    assert raised, "the interrupt was never raised once the record was safe"
    # the record of the attempt that had ended stands
    assert (run.dir / "attempt-1" / "result.json").is_file()
    record = json.loads((run.dir / "run.json").read_text())
    entry = record["attempts"][-1]
    assert entry["killed"] is False  # the session ended by itself
    assert entry["exit_code"] == 0
    # and the caller's handlers stand again
    assert stood == (signal.default_int_handler, term_prior), stood


def test_a_foreign_handler_is_never_taken_over(template, tmp_path, monkeypatch):
    """ORCH-1606 (5): a handler ``signal.getsignal`` answers ``None`` for --
    one not installed from Python, the way an embedded interpreter's C
    handler reads -- is never taken over. On an ordinary run run_attempt
    returns its Attempt with no TypeError, and ``signal.signal`` is never
    called for SIGTERM at all: nothing of Python's stands where the
    foreign handler was."""
    import tests.e2e.probe as pb
    from tests.e2e.probe import run_attempt

    run = Run(tmp_path, template)
    run.plan.update({"result": BASE_RESULT, "record_id": "wf_foreign"})
    real_get, real_set = signal.getsignal, signal.signal
    term_calls: list = []

    def get_seam(signum):
        # a handler not installed from Python: getsignal answers None
        if signum == signal.SIGTERM:
            return None
        return real_get(signum)

    def set_seam(signum, handler):
        if signum == signal.SIGTERM:
            term_calls.append(handler)
        return real_set(signum, handler)

    monkeypatch.setattr(signal, "getsignal", get_seam)
    monkeypatch.setattr(signal, "signal", set_seam)
    attempt = run_attempt(PROBE, run.dir, run.options())
    # the run is ordinary: the attempt stands, killed by nothing
    assert isinstance(attempt, pb.Attempt)
    assert attempt.n == 1 and attempt.killed is False
    record = json.loads((run.dir / "run.json").read_text())
    entry = record["attempts"][-1]
    assert entry["killed"] is False and entry["exit_code"] == 0
    # and signal.signal was never called for SIGTERM: the foreign handler
    # stands where its installer left it (no TypeError, no takeover)
    assert term_calls == [], term_calls


def test_an_interrupt_leaves_a_foreign_handler_standing(
        template, tmp_path, monkeypatch):
    """ORCH-1606 (5): on an interrupted run -- a SIGINT through the wait
    loop -- the handler ``signal.getsignal`` answers ``None`` for is left
    untouched as well: the interrupt is raised once the record is safe,
    and ``signal.signal`` is never called for SIGTERM, so no holding
    handler of the driver's stands where the foreign handler was."""
    from tests.e2e.probe import run_attempt

    run = Run(tmp_path, template)
    ready = tmp_path / "fake-ready-foreign"
    run.plan.update(
        {
            "result": BASE_RESULT,
            "sleep": "600",
            "record_id": "wf_foreign_killed",
            "ready_file": str(ready),
        }
    )

    made: list[subprocess.Popen] = []

    class WatchedPopen(subprocess.Popen):
        """The wait loop made observable, the handle kept (C1-3)."""

        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            made.append(self)

    monkeypatch.setattr(subprocess, "Popen", WatchedPopen)
    real_get, real_set = signal.getsignal, signal.signal
    term_calls: list = []

    def get_seam(signum):
        # a handler not installed from Python: getsignal answers None
        if signum == signal.SIGTERM:
            return None
        return real_get(signum)

    def set_seam(signum, handler):
        if signum == signal.SIGTERM:
            term_calls.append(handler)
        return real_set(signum, handler)

    def interrupt() -> None:
        # the fake's ready file stands only once the session had started,
        # so the SIGINT lands inside the wait loop
        deadline = time.monotonic() + 60.0
        while not ready.is_file():
            if time.monotonic() >= deadline:
                return
            time.sleep(0.05)
        signal.raise_signal(signal.SIGINT)

    # the test's own SIGINT handler: in a background suite SIGINT may read
    # as ignored, and an ignored SIGINT is not taken over (the SIG_IGN rule)
    int_prior = real_get(signal.SIGINT)
    term_prior = real_get(signal.SIGTERM)
    real_set(signal.SIGINT, signal.default_int_handler)
    real_set(signal.SIGTERM, term_prior)
    monkeypatch.setattr(signal, "getsignal", get_seam)
    monkeypatch.setattr(signal, "signal", set_seam)
    timer = threading.Thread(target=interrupt)
    timer.start()
    raised = False
    try:
        run_attempt(PROBE, run.dir, run.options())
    except KeyboardInterrupt:
        raised = True
    finally:
        timer.join()
        for handle in made:
            if handle.poll() is None:
                handle.kill()
                handle.wait(timeout=30)
        real_set(signal.SIGTERM, term_prior)
        real_set(signal.SIGINT, int_prior)
    assert raised, "the interrupt was never raised once the record was safe"
    record = json.loads((run.dir / "run.json").read_text())
    entry = record["attempts"][-1]
    assert entry["killed"] is True
    assert (run.dir / "attempt-1" / "result.json").is_file()
    assert ready.is_file(), "the fake session never reached its wait"
    # signal.signal was never called for SIGTERM: the foreign handler was
    # never taken over, and no holding handler stands in its place
    assert term_calls == [], term_calls
    assert "pytest" not in "".join(str(handler) for handler in term_calls)


def test_refuses_to_start(template, tmp_path):
    """Each row of 3.4 refuses to start with its message, exit 2; the
    sandbox rows say the word `sandbox` (S6R-first-run-18: rows 6 to 8 and
    row 3's message are tested too)."""
    from tests.e2e.run import main

    # Row 1: claude below the roster's floor.
    run = Run(tmp_path / "row1", template)
    old = tmp_path / "old-claude.sh"
    old.write_text("#!/bin/sh\necho 'claude 2.1.100'\n", encoding="utf-8")
    old.chmod(0o755)
    code = main(["story", "--dir", str(run.dir), "--claude", str(old)])
    assert code == 2
    code, out = _capture(main, ["story", "--dir", str(run.dir), "--claude", str(old)])
    assert code == 2 and "min_claude_code" in out

    # Row 2: the workflow file is missing from the plugin source (a fresh
    # run: no run.json, so the refusal applies).
    run = Run(tmp_path / "row2", template, with_run_json=False)
    (run.dir / "plugin" / "workflows" / "story.js").unlink()
    import tests.e2e.run as run_module

    saved_source = run_module._plugin_source
    run_module._plugin_source = lambda _args=None: run.dir / "plugin"
    try:
        code, out = run.run_main()
    finally:
        run_module._plugin_source = saved_source
    assert code == 2 and "story.js" in out

    # Row 3: --dir the loader refuses, named by the loader's own rule; the
    # claude stand-in is executable, so row 1 passes and row 3 speaks alone.
    # The refused characters are the caller grammar's: an apostrophe, or a
    # control character (widen-prelude-r5-C1-3; a space and accented
    # letters are carried, quoted).
    unsafe = tmp_path / "unsafe'dir"
    unsafe.mkdir()
    code, out = _capture(main, ["story", "--dir", str(unsafe), "--claude", str(_standin(tmp_path))])
    assert code == 2 and "refuses" in out and "apostrophe" in out, out
    assert not list(unsafe.iterdir())  # nothing was created in the refused directory

    # A refused fresh run leaves no run record behind (S6R-first-run-5): the
    # next call is refused again, not waved through.
    fresh = tmp_path / "fresh-run-dir"
    argv_fresh = ["story", "--dir", str(fresh), "--claude", str(_standin(tmp_path)),
                  "--total", "0.0001"]
    code, out = _capture(main, argv_fresh)
    assert code == 2 and "over the total" in out, out
    assert not (fresh / "run.json").exists(), "a refused run wrote a run record"
    code, out = _capture(main, argv_fresh)
    assert code == 2 and "not empty" in out, out

    # Row 4: the sandbox, this process -- the probe write into the state
    # worktree's git directory is refused. The project counts as loaded, so
    # the driver reaches row 4 and never starts a session.
    run = Run(tmp_path / "row4b", template)
    factory = run.dir / "project" / ".factory"
    shutil.rmtree(factory)
    subprocess.run(["git", "init", "-q", str(factory)], check=True)
    (factory / "factory.toml").write_text('# a state worktree, unreadable to write\n')
    factory_git = factory / ".git"
    subprocess.run(["chmod", "555", str(factory_git)], check=True)
    try:
        code, out = run.run_main()
        assert code == 2 and "sandbox" in out, out
    finally:
        subprocess.run(["chmod", "755", str(factory_git)], check=True)

    # Row 5: the sandbox, the session -- a settings file sets sandbox.enabled.
    run = Run(tmp_path / "row5", template)
    settings = run.dir / "project" / ".claude"
    settings.mkdir()
    (settings / "settings.json").write_text(json.dumps({"sandbox": {"enabled": True}}))
    code, out = run.run_main()
    assert code == 2 and "sandbox" in out, out

    # Row 6: the run's own plugin copy refuses the loaded project.
    run = Run(tmp_path / "row6", template)
    (run.dir / "project" / ".factory" / "factory.toml").write_text(
        "not a toml document [[", encoding="utf-8"
    )
    code, out = run.run_main()
    assert code == 2 and "the plugin refuses the loaded project" in out, out

    # Row 7: the last attempt's pid is still alive -- offered no broken lock.
    run = Run(tmp_path / "row7", template)
    record = json.loads((run.dir / "run.json").read_text())
    record["attempts"] = [{"n": 1, "cost_usd": 0.0}]
    (run.dir / "run.json").write_text(json.dumps(record))
    (run.dir / "attempt-1").mkdir()
    (run.dir / "attempt-1" / "pid").write_text(str(os.getpid()), encoding="utf-8")
    code, out = run.run_main()
    assert code == 2 and "still alive" in out, out

    # Row 8: the spend so far plus this attempt's cap is over the total.
    run = Run(tmp_path / "row8", template)
    record = json.loads((run.dir / "run.json").read_text())
    record["attempts"] = [
        {"n": 1, "cost_usd": 6.0}, {"n": 2, "cost_usd": 6.0},
    ]
    record["cost_usd"] = 12.0
    (run.dir / "run.json").write_text(json.dumps(record))
    code, out = run.run_main()
    assert code == 2 and "over the total" in out and "--total" in out, out


def _standin(tmp_path: Path) -> Path:
    bin = tmp_path / "standin-claude.sh"
    bin.write_text(
        "#!/bin/sh\n"
        f'exec "{sys.executable}" -B "{FAKE}" "$@"\n',
        encoding="utf-8",
    )
    bin.chmod(0o755)
    return bin


def _capture(fn, argv: list[str]) -> tuple[int, str]:
    import contextlib
    import io

    out_io, err_io = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out_io), contextlib.redirect_stderr(err_io):
        code = fn(argv)
    return code, out_io.getvalue() + err_io.getvalue()


def test_resume_problems_both_legs(template, tmp_path, monkeypatch):
    """Refusal 7 (S6R-first-run-6): a live pid is returned at once and no
    release is attempted; a held lock is released through the run's own
    plugin copy; a release that fails is a refusal; a store error surfaces."""
    import tests.e2e.run as run_module

    run = Run(tmp_path, template)
    record = json.loads((run.dir / "run.json").read_text())
    record["attempts"] = [{"n": 1, "cost_usd": 0.0}]
    (run.dir / "run.json").write_text(json.dumps(record))
    (run.dir / "attempt-1").mkdir()
    (run.dir / "attempt-1" / "pid").write_text(str(os.getpid()), encoding="utf-8")
    problems = run_module._resume_problems(run.dir)
    assert problems and "still alive" in problems[0]

    # A held lock, the pid long dead: the release runs through
    # run_dir/plugin/bin/vsdd, not the repository's plugin.
    (run.dir / "attempt-1" / "pid").write_text("999999999", encoding="utf-8")
    calls: list[list[str]] = []
    monkeypatch.setattr(run_module, "_run_lock_held", lambda _project: True)

    def fake_run(command, **_kwargs):
        calls.append(command)
        # `ps` finds nothing (the pid is long dead); the release succeeds.
        return subprocess.CompletedProcess(command, 0 if command[0] == "sh" else 1)

    monkeypatch.setattr(run_module.subprocess, "run", fake_run)
    problems = run_module._resume_problems(run.dir)
    assert problems == []
    releases = [call for call in calls if call[0] == "sh"]
    assert len(releases) == 1
    assert releases[0][1] == str(run.dir / "plugin" / "bin" / "vsdd")

    # A refused release is a refusal the person can act on.
    monkeypatch.setattr(
        run_module.subprocess, "run",
        lambda command, **_kw: subprocess.CompletedProcess(command, 1),
    )
    problems = run_module._resume_problems(run.dir)
    assert problems and "refused" in problems[0]

    # A store error surfaces: it never silently skips the refusal.
    monkeypatch.undo()
    import vsdd.state.locks as locks_module

    def boom(_project):
        raise RuntimeError("store wedged")

    monkeypatch.setattr(locks_module, "lock_entries", boom)
    with pytest.raises(RuntimeError):
        run_module._run_lock_held(run.dir / "project")


def test_resume_after_a_kill_can_exit_zero(tmp_path):
    """A run whose last attempt was killed, resumed: the second attempt is
    good and the run exits 0 (S6R-first-run-8; PR7-6's resume is not
    pointless)."""
    from tests.e2e.run import main
    from tests.unit import e2e_scripted

    scripted = e2e_scripted.deliver_scripted(tmp_path)
    target = tmp_path / "resume-run"
    shutil.copytree(scripted.run_dir, target, symlinks=True)
    run = Run.__new__(Run)
    run.dir = target
    run.seed_attempt(
        2, result={"subtype": "success", "is_error": False, "num_turns": 0},
        cost=6.0, killed=True, claude_home=tmp_path / "claude-home",
    )
    # The seeded attempt's command.json names the run's own claude home
    # (step6-first-run-fix-3-C1-3): no reader falls back to the caller's.
    seeded_home = json.loads((target / "attempt-2" / "command.json").read_text())[
        "claude_home"
    ]
    assert seeded_home == str(tmp_path / "claude-home")
    plan = _good_plan("sess-resume-3", "wf_resume3", scripted.merged_sha)
    saved = os.environ.get("FAKE_CLAUDE_PLAN")
    os.environ["FAKE_CLAUDE_PLAN"] = str(run.write_plan(plan, "attempt-plan.json"))
    try:
        code, out = _capture(main, ["story", "--dir", str(target),
                                    "--claude", str(_standin(tmp_path)),
                                    "--claude-home", str(tmp_path / "claude-home"),
                                    "--total", "20"])
    finally:
        if saved is None:
            os.environ.pop("FAKE_CLAUDE_PLAN", None)
        else:
            os.environ["FAKE_CLAUDE_PLAN"] = saved
    assert code == 0, out
    assert _attempt_dirs(target) == ["attempt-1", "attempt-2", "attempt-3"]
    report = json.loads((target / "attempt-3" / "report.json").read_text())
    assert report["ok"] is True


def test_improvised_attempt_is_counted_per_attempt(tmp_path):
    """The improvised count is attempts, not check results
    (S6R-first-run-8): one seeded improvised attempt under a good last
    attempt counts one, and the run can still pass."""
    from tests.e2e.run import main
    from tests.unit import e2e_scripted

    scripted = e2e_scripted.deliver_scripted(tmp_path)
    target = tmp_path / "improv-run"
    shutil.copytree(scripted.run_dir, target, symlinks=True)
    run = Run.__new__(Run)
    run.dir = target
    run.seed_attempt(
        2,
        result=dict(BASE_RESULT, session_id="sess-improv-2"),
        records=[{"runId": "wf_imp", "script": "return 1  // improvised",
                  "status": "completed", "result": {"status": "done"},
                  "workflowProgress": []}],
        claude_home=tmp_path / "claude-home",
    )
    plan = _good_plan("sess-improv-3", "wf_improv3", scripted.merged_sha)
    os.environ["FAKE_CLAUDE_PLAN"] = str(run.write_plan(plan, "attempt-plan.json"))
    try:
        code, out = _capture(main, ["story", "--dir", str(target),
                                    "--claude", str(_standin(tmp_path)),
                                    "--claude-home", str(tmp_path / "claude-home")])
    finally:
        os.environ.pop("FAKE_CLAUDE_PLAN", None)
    assert code == 0, out
    report = json.loads((target / "attempt-3" / "report.json").read_text())
    assert report["improvised"] == 1
    assert report["attempts"][-2]["cause"] == "inline_script"


def test_the_retry_starts_one_more_attempt(template, tmp_path, monkeypatch):
    """PR7-6's retry: one command run whose session improvised starts one
    more attempt inside the cap, then the checks speak (S6R-first-run-8).
    The retry is the creating call's own (S6R-first-run-C1-3): a call that
    found no run.json at its start may retry -- one given --dir too, which
    the old run.json 'resumed' gate never did -- and a resumed call never
    does."""
    import tests.e2e.run as run_module

    # A fresh run GIVEN --dir: the driver loads the fixture and, its session
    # having improvised, starts one more attempt.
    monkeypatch.setattr(run_module, "_build_drift", lambda: "")  # row 2, fresh runs only
    fresh_dir = tmp_path / "fresh-with-dir"
    fresh_dir.mkdir()  # empty: the driver loads the fixture into it
    plan_path = tmp_path / "imp-plan.json"
    plan_path.write_text(json.dumps({
        "session_id": "sess-driver-1",
        "result": BASE_RESULT,
        "script_override": "return {}  // improvised",
        "record_id": "wf_imp_fresh",
        # the memory note the improvised session writes, as run 1's did
        # (E2RUN-7): only the retry's warning can name it.
        "plant_memory": "vsdd-binary-not-on-path.md",
    }))
    saved = os.environ.get("FAKE_CLAUDE_PLAN")
    os.environ["FAKE_CLAUDE_PLAN"] = str(plan_path)
    try:
        code, out = _capture(run_module.main, [
            "story", "--dir", str(fresh_dir), "--claude", str(_standin(tmp_path)),
            "--claude-home", str(tmp_path / "claude-home"),
        ])
    finally:
        if saved is None:
            os.environ.pop("FAKE_CLAUDE_PLAN", None)
        else:
            os.environ["FAKE_CLAUDE_PLAN"] = saved
    assert _attempt_dirs(fresh_dir) == ["attempt-1", "attempt-2"], out
    assert "starting one more attempt" in out
    # The retry is preceded by the memory warning (E2RUN-7): the file comes
    # into being while attempt-1's session runs, so only a warning read
    # before the retry can name it.
    warnings = [line for line in out.splitlines() if line.startswith("warning:")]
    assert any("vsdd-binary-not-on-path.md" in line for line in warnings), out
    report = json.loads((fresh_dir / "attempt-2" / "report.json").read_text())
    assert report["improvised"] == 2
    assert code == 1

    # A resumed call (run.json existed when it started) never retries.
    resumed = Run(tmp_path / "resumed", template)
    resumed.plan.update({
        "result": BASE_RESULT,
        "script_override": "return {}  // improvised",
        "record_id": "wf_imp_resumed",
    })
    code, out = resumed.run_main()
    assert _attempt_dirs(resumed.dir) == ["attempt-1"]
    assert "starting one more attempt" not in out, out


def test_resume_keeps_the_stored_caps_and_refuses_another_tier(template, tmp_path):
    """The budget, the total and the timeout come from run.json on a resume;
    resuming without --tier takes the run's own tier, and only an explicit
    --tier that differs is refused (S6R-first-run-3)."""
    from tests.e2e import run as run_module

    run = Run(tmp_path, template)
    record = json.loads((run.dir / "run.json").read_text())
    record["tier"] = "roster"
    record["budget_usd"] = 30.0
    record["total_usd"] = 60.0
    record["timeout_minutes"] = 120
    (run.dir / "run.json").write_text(json.dumps(record))
    args = run_module._parse(["story", "--dir", str(run.dir)])  # no --tier
    assert args.tier is None  # the tier default: None, resolved from run.json
    stored = run_module._run_record(run.dir, args)
    assert run_module._timeout_minutes(args, stored) == 120.0
    assert run_module._session_budget(args, stored) == 30.0
    assert run_module._total_cap(args, stored) == 60.0

    # A roster run resumed WITHOUT --tier runs under its own tier: no
    # refusal, and the session's --max-budget-usd is the stored cap.
    run.plan.update(_roster_plan())
    run.plan.update({"result": dict(BASE_RESULT, num_turns=0), "num_records": 0,
                     "exit_code": 1})
    code, out = run.run_main()  # the block fails the run, under the run's tier
    assert code == 1, out
    command = json.loads((run.dir / "attempt-1" / "command.json").read_text())
    assert command["argv"][command["argv"].index("--max-budget-usd") + 1] == "30.0"

    # An EXPLICIT --tier that differs is refused (3.7).
    code, out = run.run_main(None, "--tier", "cheap")
    assert code == 2 and "another tier" in out, out


def test_fresh_run_load_meeting_a_write_wall(template, tmp_path, monkeypatch):
    """A fresh run whose fixture load meets the sandbox's write wall is
    refused with the word `sandbox`, not a bare load failure or a traceback
    (item 41; S6R-first-run-4)."""
    import tests.e2e.run as run_module

    run_dir = tmp_path / "wall-run"
    run_dir.mkdir()  # empty, so the driver loads the fixture into it

    def walled(*_args, **_kwargs):
        raise PermissionError(13, "Operation not permitted")

    monkeypatch.setattr(run_module, "load", walled)  # the loader run.py calls
    monkeypatch.setattr(run_module, "_build_drift", lambda: "")  # row 2, fresh runs only
    code, out = _capture(run_module.main, ["story", "--dir", str(run_dir),
                                           "--claude", str(_standin(tmp_path))])
    assert code == 2, out
    assert "sandbox" in out, out
    assert "Operation not permitted" in out, out
    assert not (run_dir / "run.json").exists()  # refused: nothing saved
    assert not (run_dir / "project").exists()  # the load never started to write


def _roster_plan() -> dict:
    """Payloads and agents on the roster's own tiers (clerk sonnet/low,
    builder sonnet/xhigh), for a `roster` resume."""
    agents = [
        {"agentId": "a-survey", "agentType": "vsdd-factory:clerk",
         "model": "claude-sonnet-5-5", "state": "done", "label": "S-1.01 · survey"},
        {"agentId": "a-impl", "agentType": "vsdd-factory:implementer",
         "model": "claude-sonnet-5-5", "state": "done", "label": "S-1.01 · implement"},
    ]
    payloads = [
        {
            "hook_event_name": "PreToolUse", "tool_name": "StructuredOutput",
            "tool_input": {"ok": True, "config": {"tier_override": None}},
            "permission_mode": "default", "session_id": "sess-roster-1",
            "agent_id": "a-survey", "agent_type": "vsdd-factory:clerk",
            "effort": {"level": "low"},
        },
        {
            "hook_event_name": "PreToolUse", "tool_name": "Bash",
            "tool_input": {"command": "echo ok"}, "permission_mode": "default",
            "session_id": "sess-roster-1", "agent_id": "a-impl",
            "agent_type": "vsdd-factory:implementer", "effort": {"level": "xhigh"},
        },
    ]
    return {"agents": agents, "payloads": payloads,
            "record_id": "wf_roster1", "exit_code": 0}


def test_the_roster_tier_holds_each_agent_to_its_roster_row(tmp_path):
    """`--tier roster`: every agent runs its own roster tier (clerk low,
    builder xhigh, reviewer xhigh) and the survey's override is null
    (S6R-first-run-10)."""
    from tests.e2e.probe import run_checks
    from tests.unit import e2e_scripted

    scripted = e2e_scripted.deliver_scripted(tmp_path)
    target = tmp_path / "roster-run"
    shutil.copytree(scripted.run_dir, target, symlinks=True)
    import tomllib

    roster = tomllib.loads(
        (NEXT / "tests" / "lint" / "roster.toml").read_text(encoding="utf-8")
    )
    record_file = next((target / "attempt-1" / "platform" / "workflows").glob("wf_*.json"))
    record = json.loads(record_file.read_text())
    for agent in record["workflowProgress"]:
        name = str(agent["agentType"]).removeprefix("vsdd-factory:")
        tier = roster["tiers"][roster["agents"][name]]
        agent["model"] = "claude-{model}-5-5".format(model=tier["model"])
    record_file.write_text(json.dumps(record))
    hooks = target / "attempt-1" / "hooks" / "PreToolUse"
    for path in sorted(hooks.glob("*.json")):
        payload = json.loads(path.read_text())
        name = str(payload.get("agent_type", "")).removeprefix("vsdd-factory:")
        if not name or name not in roster["agents"]:
            continue  # the runner's own meta payload
        if isinstance(payload.get("tool_input"), dict) and "config" in payload["tool_input"]:
            payload["tool_input"]["config"]["tier_override"] = None
        payload["effort"] = {"level": roster["tiers"][roster["agents"][name]]["effort"]}
        path.write_text(json.dumps(payload))
    evidence = collect(target)
    evidence.tier = "roster"
    results = run_checks(evidence, PROBE.checks)
    _assert_ok(results, "tier_applied")

    # A builder at the clerk's effort under `roster` is named.
    payload_file = next(
        path for path in sorted(hooks.glob("*.json"))
        if json.loads(path.read_text()).get("agent_id") == "a-impl"
    )
    payload = json.loads(payload_file.read_text())
    payload["effort"] = {"level": "low"}
    payload_file.write_text(json.dumps(payload))
    evidence = collect(target)
    evidence.tier = "roster"
    results = run_checks(evidence, PROBE.checks)
    _assert_broken(results, "tier_applied", "effort")


def test_step_records_are_measured_against_their_own_cap(tmp_path):
    """A 3 KB step record passes the caps and a 65 KB one fails
    (S6R-first-run-11)."""
    from tests.e2e.probe import run_checks
    from tests.unit import e2e_scripted

    scripted = e2e_scripted.deliver_scripted(tmp_path)
    target = tmp_path / "caps-ok"
    shutil.copytree(scripted.run_dir, target, symlinks=True)
    step = _step_record(target / "project", "tests.1")
    record = json.loads(step.read_text())
    record["pad"] = "x" * 3000
    step.write_text(json.dumps(record), encoding="utf-8")
    _assert_ok(run_checks(collect(target), PROBE.checks), "caps")

    fat_dir = tmp_path / "caps-fat"
    shutil.copytree(scripted.run_dir, fat_dir, symlinks=True)
    step = _step_record(fat_dir / "project", "tests.1")
    record = json.loads(step.read_text())
    record["pad"] = "x" * 65_000
    step.write_text(json.dumps(record), encoding="utf-8")
    _one_broken(collect(fat_dir), "caps", "the cap is")


def test_tests_first_survives_a_fix_loop(tmp_path):
    """A delivered run that had a review fix loop passes: the fix's green is
    the last passing green in time and D35's ``implement`` entry sits at it,
    though ``fix-*`` sorts before ``implement`` in the store's path order
    (S6R-first-run-C1-1)."""
    from tests.e2e.probe import run_checks
    from tests.unit.e2e_scripted import build_scripted_run

    scripted = build_scripted_run(tmp_path / "fix-loop", fix_loop=True)
    results = run_checks(scripted.evidence, PROBE.checks)
    _assert_ok(results, "tests_first")
    for result in results:
        if result.counted and result.name in ("run_closed", "merged_is_reviewed",
                                               "closure_delivered",
                                               "integration_holds_change"):
            assert result.ok, f"{result.name}: {result.text}"


def test_diagnosis_prints_block_events_and_open_decisions(template, tmp_path):
    """The diagnosis prints `rule.block` lines -- severity `block`, which a
    type-prefix filter never matches -- and the packet path of every open
    decision (S6R-first-run-15)."""
    from vsdd.state.decisions import decision_open

    run = Run(tmp_path, template)
    run.plan.update({"result": dict(BASE_RESULT, num_turns=0)})
    project = run.dir / "project"
    decision_open(project, cycle="c-1", kind="blocked", reason="spike_limit",
                  packet="a spike was asked for and nothing serves one")
    events = project / ".factory" / "local" / "events"
    events.mkdir(parents=True, exist_ok=True)
    line = {
        "v": 1, "ts": "2026-11-26T00:00:00.000Z", "type": "rule.block",
        "severity": "block", "session_id": "sess-driver-1", "rule": "main_session_wall",
    }
    with open(events / "block.jsonl", "a", encoding="utf-8") as handle:
        handle.write(json.dumps(line) + "\n")
    code, out = run.run_main()
    assert code == 1, out
    assert "rule.block" in out, out  # a block event is printed
    assert "open decisions:" in out, out
    assert ".factory/cycles/c-1/decisions/blocked.md" in out, out  # the packet's path
    # Only OPEN decisions are limited to: the template's approved brief and
    # spec decisions never print as open (S6R-first-run-15).
    open_line = next(line for line in out.splitlines() if "open decisions:" in line)
    assert "brief.md" not in open_line, open_line
    assert "spec.md" not in open_line, open_line


def test_truncated_transcript_and_record_read_on(template, tmp_path):
    """A transcript cut inside a multibyte character and an unparsable run
    record are read with what they hold; collect() never raises a
    UnicodeDecodeError (S6R-first-run-21)."""
    from tests.e2e.probe import collect

    run = Run(tmp_path, template)
    run.plan.update(_good_plan("sess-cut", "wf_cut"))
    code, out = run.run_main()
    assert code == 1, out
    transcript = next((run.dir / "attempt-1" / "platform" / "subagents").rglob("agent-*.jsonl"))
    payload = json.dumps({"note": "開発"}, ensure_ascii=False).encode("utf-8")
    with open(transcript, "ab") as handle:
        handle.write(payload[:-1])  # cut inside the last multibyte character
    record_file = next((run.dir / "attempt-1" / "platform" / "workflows").glob("wf_*.json"))
    body = record_file.read_bytes()
    record_file.write_bytes(body + b"\n{\"truncated\": \"\xe9\x96\x9d\"}")  # invalid utf-8, invalid json
    # The FIRST payload of the sorted capture is the one cut: the readers
    # walk the payloads in sorted order, so _session_id_of must read past
    # this one (S6R-first-run-C2-1).
    first_payload = sorted((run.dir / "attempt-1" / "hooks").rglob("*.json"))[0]
    with open(first_payload, "ab") as handle:
        # a hook payload cut inside a multibyte character (S6R-first-run-C2-1)
        handle.write("漢".encode("utf-8")[:-1])
    evidence = collect(run.dir)  # the truncation raises nothing
    assert evidence.attempts
    assert any(r.get("error") == "unparsable" for r in evidence.last.records)
    # the other two readers of captured payloads read a cut payload quietly
    from tests.e2e.probe import _captured_agent_starts, _session_id_of

    _captured_agent_starts(run.dir / "attempt-1" / "hooks")
    # The session id comes from the next payload that carries one, past the
    # cut first -- or empty, never a raise (S6R-first-run-C2-1).
    assert _session_id_of(run.dir / "attempt-1", None) == "sess-cut"


def _seed_uncollectable(tmp_path, *, run_record: str, result_body: str):
    """One hand-built run directory: run.json the given record text, one
    attempt whose result.json holds the given body. The attempt's
    command.json names a scratch home of this test's own -- never the
    caller's -- and the home keeps no session folder, so the attempt reads
    as one with no platform records and nothing is copied anywhere."""
    from tests.e2e.probe import collect

    run_dir = tmp_path / "run"
    run_dir.mkdir(exist_ok=True)
    (run_dir / "run.json").write_text(run_record, encoding="utf-8")
    attempt = run_dir / "attempt-1"
    attempt.mkdir(exist_ok=True)
    home = tmp_path / "claude-home"
    home.mkdir(exist_ok=True)
    (attempt / "command.json").write_text(json.dumps({
        "argv": ["claude", "-p", "/vsdd-factory:story S-1.01"],
        "cwd": str(tmp_path),
        "claude_home": str(home),
        "removed_env": [],
    }), encoding="utf-8")
    (attempt / "result.json").write_text(result_body, encoding="utf-8")
    return collect(run_dir)


def test_collect_reads_a_wrong_agent_budget_as_the_default(tmp_path):
    """WR-proof-green-F2-1 and -C2-3: agent_budget that is no number, is
    Infinity, or lies past float's range reads as the default of twelve,
    and collect raises nothing."""
    for budget in ('"x"', "Infinity", "1e999"):
        evidence = _seed_uncollectable(
            tmp_path,
            run_record='{"tier": "cheap", "agent_budget": %s, "attempts": []}' % budget,
            result_body=json.dumps(BASE_RESULT),
        )
        assert evidence.agent_budget == 12, budget
        assert evidence.attempts[0].seconds == 0.0, budget


def test_collect_skips_an_attempt_entry_that_is_no_object(tmp_path):
    """WR-proof-green-F2-1: an entry of run.json's attempts that is no
    object is passed over, never asked for its keys; the object entries
    among them keep their word."""
    from tests.e2e.probe import collect

    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "run.json").write_text(json.dumps({
        "tier": "cheap",
        "attempts": [3, "x", None, {"n": 1, "seconds": 3.5, "killed": True,
                                    "exit_code": 7}],
    }), encoding="utf-8")
    attempt = run_dir / "attempt-1"
    attempt.mkdir()
    home = tmp_path / "claude-home"
    home.mkdir()
    (attempt / "command.json").write_text(json.dumps({
        "argv": [], "cwd": str(tmp_path), "claude_home": str(home),
        "removed_env": [],
    }), encoding="utf-8")
    (attempt / "result.json").write_text(json.dumps(BASE_RESULT), encoding="utf-8")
    evidence = collect(run_dir)
    last = evidence.attempts[0]
    assert last.killed is True, last
    assert last.seconds == 3.5, last
    assert last.exit_code == 7, last


def test_collect_reads_unreadable_seconds_and_cost_as_zero(tmp_path):
    """WR-proof-green-F2-1 and -C2-3: an attempt entry's seconds and
    cost_usd that are no number, or a JSON integer past float's range, read
    as zero, and collect raises nothing."""
    evidence = _seed_uncollectable(
        tmp_path,
        run_record='{"tier": "cheap", "attempts": [{"n": 1, "seconds": "later", '
                   '"cost_usd": %s}]}' % ("1" + "0" * 400,),
        result_body=json.dumps(BASE_RESULT),
    )
    last = evidence.attempts[0]
    assert last.seconds == 0.0, last
    assert last.cost_usd == 0.0, last


def test_collect_reads_a_non_object_result_as_no_result(tmp_path):
    """WR-proof-green-F2-1: a result.json that parses to a JSON array is no
    result -- the attempt reads with None, no session id and no turns --
    and collect raises nothing."""
    evidence = _seed_uncollectable(
        tmp_path,
        run_record='{"tier": "cheap", "attempts": []}',
        result_body='["the session id is no object here"]',
    )
    last = evidence.attempts[0]
    assert last.result is None, last
    assert last.session_id == "", last
    assert last.num_turns == 0, last


def test_collect_reads_a_deeply_nested_result_as_no_result(tmp_path):
    """WR-proof-green-C2-3: a result.json nested 200000 arrays deep parses
    past any recursion limit -- RecursionError is caught around the parse,
    the result is None and collect raises nothing."""
    evidence = _seed_uncollectable(
        tmp_path,
        run_record='{"tier": "cheap", "attempts": []}',
        result_body="[" * 200000 + "]" * 200000,
    )
    assert evidence.attempts[0].result is None


def test_collect_without_copy_reads_the_session_folder_in_place(tmp_path):
    """widen-proof-green-r2-C1-3: collecting a run whose attempt holds no
    platform/ folder with copy=False reads the session folder where it lies
    and leaves the run directory's file list unchanged; the default still
    copies the folder into the attempt, as every caller has always read it."""
    from tests.e2e.probe import collect

    run_dir = tmp_path / "run"
    attempt = run_dir / "attempt-1"
    attempt.mkdir(parents=True)
    home = tmp_path / "claude-home"
    folder = home / "projects" / "slug" / "sess-ro"
    (folder / "workflows").mkdir(parents=True)
    (folder / "workflows" / "wf_1.json").write_text(
        json.dumps({"workflow": "spike", "status": "done"}), encoding="utf-8"
    )
    (attempt / "command.json").write_text(json.dumps({
        "argv": [], "cwd": str(tmp_path), "claude_home": str(home),
        "removed_env": [],
    }), encoding="utf-8")
    (attempt / "result.json").write_text(json.dumps({
        "session_id": "sess-ro", "num_turns": 1, "total_cost_usd": 0.5,
        "subtype": "success", "is_error": False,
    }), encoding="utf-8")
    (run_dir / "run.json").write_text(
        json.dumps({"tier": "cheap", "attempts": []}), encoding="utf-8"
    )

    def listing():
        return sorted(str(one.relative_to(run_dir)) for one in run_dir.rglob("*"))

    before = listing()
    evidence = collect(run_dir, copy=False)
    assert evidence.last.records == [{"workflow": "spike", "status": "done"}]
    assert listing() == before, "the read-only collection wrote into the run"

    copied = collect(run_dir)
    assert (attempt / "platform" / "workflows" / "wf_1.json").is_file()
    assert copied.last.records == evidence.last.records


def test_the_session_id_matches_folder_names_not_a_pattern(tmp_path):
    """ORCH-488: the session id is a folder NAME, compared by equality with
    the names of ``<home>/projects/<project>/``: the ids ``*``, ``?*``,
    ``[a-z]*`` and ``../x`` match nothing and the attempt reads as one with
    no platform records, and a literal id matches its one folder."""
    from tests.e2e.probe import collect

    home = tmp_path / "claude-home"
    alpha = home / "projects" / "alpha" / "sess-one"
    beta = home / "projects" / "beta" / "sess-two"
    for folder, workflow in ((alpha, "alpha"), (beta, "beta")):
        (folder / "workflows").mkdir(parents=True)
        (folder / "workflows" / f"wf_{workflow}.json").write_text(
            json.dumps({"workflow": workflow}), encoding="utf-8"
        )
    run_dir = tmp_path / "run"
    attempt = run_dir / "attempt-1"
    attempt.mkdir(parents=True)
    (attempt / "command.json").write_text(json.dumps({
        "argv": [], "cwd": str(tmp_path), "claude_home": str(home),
        "removed_env": [],
    }), encoding="utf-8")
    (run_dir / "run.json").write_text(
        json.dumps({"tier": "cheap", "attempts": []}), encoding="utf-8"
    )

    for given in ("*", "?*", "[a-z]*", "../x"):
        (attempt / "result.json").write_text(
            json.dumps({"session_id": given}), encoding="utf-8"
        )
        evidence = collect(run_dir)
        assert not (attempt / "platform").exists(), given
        assert evidence.last.records == [], given
        readonly = collect(run_dir, copy=False)
        assert readonly.last.records == [], given

    (attempt / "result.json").write_text(
        json.dumps({"session_id": "sess-one"}), encoding="utf-8"
    )
    evidence = collect(run_dir)
    assert evidence.last.records == [{"workflow": "alpha"}], evidence.last.records
    assert (attempt / "platform" / "workflows" / "wf_alpha.json").is_file()


def _seed_with_command_json(tmp_path, monkeypatch, command_body: str,
                            result_body: str = None) -> Path:
    """One hand-built run directory whose command.json holds the given text
    verbatim. The callers' fallback home is a scratch folder of the test's
    own -- never the person's -- and the result names a session id no home
    keeps, so the attempt reads as one with no platform records."""
    run_dir = tmp_path / "run"
    run_dir.mkdir(exist_ok=True)
    (run_dir / "run.json").write_text(
        json.dumps({"tier": "cheap", "attempts": []}), encoding="utf-8")
    attempt = run_dir / "attempt-1"
    attempt.mkdir(exist_ok=True)
    (attempt / "command.json").write_text(command_body, encoding="utf-8")
    (attempt / "result.json").write_text(
        result_body if result_body is not None else
        json.dumps({"session_id": "sess-nowhere", "num_turns": 1}),
        encoding="utf-8")
    fallback = tmp_path / "fallback-home"
    fallback.mkdir(exist_ok=True)
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(fallback))
    return run_dir


def test_collect_returns_on_an_unparsable_run_json(tmp_path):
    """co-final-product-11-C1-2, case 1: a run.json that does not parse
    reads as the empty record -- collect returns, and the attempt folder
    the run holds is still collected, its entry read quietly: exit_code
    None, no entry of run.json answering it."""
    run_dir = tmp_path / "run"
    attempt = run_dir / "attempt-1"
    attempt.mkdir(parents=True)
    (run_dir / "run.json").write_text('{"attempts": [', encoding="utf-8")
    (attempt / "command.json").write_text(json.dumps({
        "argv": [], "cwd": str(tmp_path), "claude_home": str(tmp_path / "home"),
        "removed_env": [],
    }), encoding="utf-8")
    (attempt / "result.json").write_text(json.dumps({"num_turns": 1}),
                                         encoding="utf-8")
    evidence = collect(run_dir)
    assert len(evidence.attempts) == 1, evidence
    assert evidence.last.exit_code is None


def test_collect_returns_on_a_too_deep_run_json(tmp_path):
    """co-final-product-11-C1-2, case 2: a run.json nested 200000 arrays
    deep parses past any recursion limit -- collect returns, and the
    attempt folder the run holds is still collected, its entry read
    quietly: exit_code None, no entry of run.json answering it."""
    run_dir = tmp_path / "run"
    attempt = run_dir / "attempt-1"
    attempt.mkdir(parents=True)
    (run_dir / "run.json").write_text("[" * 200000 + "]" * 200000,
                                      encoding="utf-8")
    (attempt / "command.json").write_text(json.dumps({
        "argv": [], "cwd": str(tmp_path), "claude_home": str(tmp_path / "home"),
        "removed_env": [],
    }), encoding="utf-8")
    (attempt / "result.json").write_text(json.dumps({"num_turns": 1}),
                                         encoding="utf-8")
    evidence = collect(run_dir)
    assert len(evidence.attempts) == 1, evidence
    assert evidence.last.exit_code is None


def test_collect_returns_on_a_command_json_that_is_no_object(tmp_path, monkeypatch):
    """co-final-product-11-C1-2, case 3: a command.json that parses to a
    JSON array is no recorded home -- the caller's fallback answers and
    collect raises nothing."""
    run_dir = _seed_with_command_json(tmp_path, monkeypatch, '["x"]')
    evidence = collect(run_dir)
    assert len(evidence.attempts) == 1
    assert evidence.last.records == []


def test_collect_returns_on_a_too_deep_command_json(tmp_path, monkeypatch):
    """co-final-product-11-C1-2, case 4: a command.json nested 200000
    arrays deep parses past any recursion limit -- no recorded home, and
    collect raises nothing."""
    run_dir = _seed_with_command_json(tmp_path, monkeypatch,
                                      "[" * 200000 + "]" * 200000)
    evidence = collect(run_dir)
    assert len(evidence.attempts) == 1
    assert evidence.last.records == []


def test_collect_returns_on_a_command_json_whose_home_is_no_string(
        tmp_path, monkeypatch):
    """co-final-product-11-C1-2, case 5: a claude_home that is a number is
    no recorded home -- the caller's fallback answers and collect raises
    nothing."""
    run_dir = _seed_with_command_json(tmp_path, monkeypatch,
                                      '{"claude_home": 5}')
    evidence = collect(run_dir)
    assert len(evidence.attempts) == 1
    assert evidence.last.records == []


def test_collect_returns_on_a_deep_payload_in_the_session_id_scan(
        tmp_path, monkeypatch):
    """co-final-product-11-C1-2, case 6: a hook payload nested 200000
    arrays deep, read while the session id is taken from the capture, is
    passed over -- collect raises nothing (result.json carries no session
    id, so the capture is scanned)."""
    run_dir = _seed_with_command_json(
        tmp_path, monkeypatch, json.dumps({"claude_home": str(tmp_path)}),
        result_body=json.dumps({"num_turns": 1}))
    capture = run_dir / "attempt-1" / "hooks"
    capture.mkdir()
    (capture / "p1.json").write_text("[" * 200000 + "]" * 200000,
                                     encoding="utf-8")
    evidence = collect(run_dir)
    assert len(evidence.attempts) == 1
    assert evidence.last.payloads == []


def test_collect_returns_on_a_deep_payload_record(tmp_path, monkeypatch):
    """co-final-product-11-C1-2, case 6: a hook payload nested 200000
    arrays deep, read into the attempt's payloads, is passed over -- collect
    raises nothing."""
    run_dir = _seed_with_command_json(
        tmp_path, monkeypatch, json.dumps({"claude_home": str(tmp_path)}))
    capture = run_dir / "attempt-1" / "hooks"
    capture.mkdir()
    (capture / "p1.json").write_text("[" * 200000 + "]" * 200000,
                                     encoding="utf-8")
    evidence = collect(run_dir)
    assert len(evidence.attempts) == 1
    assert evidence.last.payloads == []


def test_collect_returns_on_a_too_deep_run_record(tmp_path, monkeypatch):
    """co-final-product-11-C1-2, case 7: a platform run record nested
    200000 arrays deep reads as the unparsable marker -- collect returns."""
    from tests.e2e.probe import refused_step_refusals

    home = tmp_path / "claude-home"
    folder = home / "projects" / "slug" / "sess-deep"
    (folder / "workflows").mkdir(parents=True)
    (folder / "workflows" / "wf_1.json").write_text(
        "[" * 200000 + "]" * 200000, encoding="utf-8")
    run_dir = _seed_with_command_json(
        tmp_path, monkeypatch, json.dumps({"claude_home": str(home)}),
        result_body=json.dumps({"session_id": "sess-deep", "num_turns": 1}))
    evidence = collect(run_dir)
    assert len(evidence.attempts) == 1
    # The default collection copies the session folder into the attempt and
    # reads the copy: the marker names the record there.
    assert evidence.last.records == [
        {"record": str(run_dir / "attempt-1" / "platform" / "workflows" / "wf_1.json"),
         "error": "unparsable"}
    ], evidence.last.records
    assert refused_step_refusals(evidence.last) == []


def test_collect_returns_on_a_too_deep_transcript_line(tmp_path, monkeypatch):
    """co-final-product-11-C1-2: a transcript line nested 200000 arrays
    deep is skipped, the readable records around it are kept, and collect
    raises nothing."""
    home = tmp_path / "claude-home"
    folder = home / "projects" / "slug" / "sess-deep-t"
    (folder / "subagents").mkdir(parents=True)
    (folder / "subagents" / "agent-A.jsonl").write_text(
        json.dumps({"type": "assistant", "message": {"content": []}}) + "\n"
        + "[" * 200000 + "]" * 200000 + "\n"
        + json.dumps({"type": "user", "message": {"content": []}}) + "\n",
        encoding="utf-8")
    run_dir = _seed_with_command_json(
        tmp_path, monkeypatch, json.dumps({"claude_home": str(home)}),
        result_body=json.dumps({"session_id": "sess-deep-t", "num_turns": 1}))
    evidence = collect(run_dir)
    lines = evidence.last.transcripts["A"]
    assert [one["type"] for one in lines] == ["assistant", "user"], lines


def test_collect_returns_on_a_meta_file_that_is_no_object(tmp_path, monkeypatch):
    """co-final-product-11-C1-2: a meta file that parses to a JSON array
    names no agent type -- the refusal's agent reads '?', and collect and
    refused_step_refusals raise nothing."""
    from tests.e2e.probe import refused_step_refusals

    home = tmp_path / "claude-home"
    folder = home / "projects" / "slug" / "sess-meta"
    (folder / "subagents").mkdir(parents=True)
    _refused_tool_transcript(folder / "subagents" / "agent-A.jsonl")
    (folder / "subagents" / "agent-A.meta.json").write_text(
        '["x"]', encoding="utf-8")
    run_dir = _seed_with_command_json(
        tmp_path, monkeypatch, json.dumps({"claude_home": str(home)}),
        result_body=json.dumps({"session_id": "sess-meta", "num_turns": 1}))
    evidence = collect(run_dir)
    agents = [one["agent"] for one in refused_step_refusals(evidence.last)]
    assert agents == ["?"], agents


def test_collect_returns_on_a_too_deep_meta_file(tmp_path, monkeypatch):
    """co-final-product-11-C1-2: a meta file nested 200000 arrays deep
    parses past any recursion limit -- it names no agent type, the
    refusal's agent reads '?', and collect and refused_step_refusals
    raise nothing."""
    from tests.e2e.probe import refused_step_refusals

    home = tmp_path / "claude-home"
    folder = home / "projects" / "slug" / "sess-meta-deep"
    (folder / "subagents").mkdir(parents=True)
    _refused_tool_transcript(folder / "subagents" / "agent-A.jsonl")
    (folder / "subagents" / "agent-A.meta.json").write_text(
        "[" * 200000 + "]" * 200000, encoding="utf-8")
    run_dir = _seed_with_command_json(
        tmp_path, monkeypatch, json.dumps({"claude_home": str(home)}),
        result_body=json.dumps({"session_id": "sess-meta-deep", "num_turns": 1}))
    evidence = collect(run_dir)
    agents = [one["agent"] for one in refused_step_refusals(evidence.last)]
    assert agents == ["?"], agents


def test_collect_returns_on_a_transcript_line_that_is_no_object(
        tmp_path, monkeypatch):
    """co-final-product-11-C1-2: a transcript line that parses to a JSON
    array is no record -- the kept lines are the objects around it, the
    refusal is read from them, and collect and refused_step_refusals
    raise nothing."""
    from tests.e2e.probe import refused_step_refusals

    home = tmp_path / "claude-home"
    folder = home / "projects" / "slug" / "sess-line"
    (folder / "subagents").mkdir(parents=True)
    _refused_tool_transcript(folder / "subagents" / "agent-A.jsonl")
    with open(folder / "subagents" / "agent-A.jsonl", "a", encoding="utf-8") as fh:
        fh.write("[1]\n")
        fh.write(json.dumps({"also": "kept"}) + "\n")
    run_dir = _seed_with_command_json(
        tmp_path, monkeypatch, json.dumps({"claude_home": str(home)}),
        result_body=json.dumps({"session_id": "sess-line", "num_turns": 1}))
    evidence = collect(run_dir)
    lines = evidence.last.transcripts["A"]
    assert all(isinstance(one, dict) for one in lines), lines
    refusals = refused_step_refusals(evidence.last)
    assert len(refusals) == 1, refusals
    assert refusals[0]["agent"] == "?"


def _refused_tool_transcript(path: Path, tool_use_id: str = "tu-1") -> None:
    """One transcript of a step whose one tool call was refused: an
    assistant tool_use, then the user's erroneous tool_result."""
    path.write_text(
        json.dumps({"type": "assistant",
                    "message": {"content": [{"type": "tool_use",
                                             "id": tool_use_id, "name": "Bash",
                                             "input": {"command": "ls"}}]}}) + "\n"
        + json.dumps({"type": "user",
                      "message": {"content": [{"is_error": True,
                                               "tool_use_id": tool_use_id,
                                               "content": "requires approval"}]},
                      "permissionDecision": {"decision": "reject",
                                             "source": "manual"}}) + "\n",
        encoding="utf-8")


def _two_project_run(tmp_path: Path, layout: str) -> Path:
    """One run directory whose session id names a folder under two projects,
    laid out as `layout` says -- the five layouts of the differential
    (co-final-product-11-C1-1): disjoint files; the same record name in
    both folders; names interleaved across folders; the same journal
    folder in both; the transcript and meta file in the second folder."""
    spike = {"workflow": "spike", "status": "done"}
    story = {"workflow": "story", "status": "done"}
    home = tmp_path / "claude-home"
    alpha = home / "projects" / "alpha" / "sess-ro"
    beta = home / "projects" / "beta" / "sess-ro"
    (alpha / "workflows").mkdir(parents=True)
    (beta / "workflows").mkdir(parents=True)
    if layout == "disjoint":
        (alpha / "subagents").mkdir()
        (alpha / "workflows" / "wf_1.json").write_text(json.dumps(spike),
                                                       encoding="utf-8")
        (beta / "workflows" / "wf_2.json").write_text(json.dumps(story),
                                                      encoding="utf-8")
        _refused_tool_transcript(alpha / "subagents" / "agent-A.jsonl")
        (alpha / "subagents" / "agent-A.meta.json").write_text(
            json.dumps({"agentType": "vsdd-factory:builder"}),
            encoding="utf-8")
    elif layout == "same-record":
        (alpha / "workflows" / "wf_1.json").write_text(json.dumps(spike),
                                                       encoding="utf-8")
        (beta / "workflows" / "wf_1.json").write_text(json.dumps(story),
                                                      encoding="utf-8")
    elif layout == "interleaved":
        (alpha / "workflows" / "wf_2.json").write_text(json.dumps(story),
                                                       encoding="utf-8")
        (beta / "workflows" / "wf_1.json").write_text(json.dumps(spike),
                                                      encoding="utf-8")
    elif layout == "same-journal":
        journal_alpha = alpha / "subagents" / "workflows" / "w1"
        journal_beta = beta / "subagents" / "workflows" / "w1"
        journal_alpha.mkdir(parents=True)
        journal_beta.mkdir(parents=True)
        (journal_alpha / "journal.jsonl").write_text(
            json.dumps({"line": "alpha"}) + "\n"
            + json.dumps({"line": "alpha-2"}) + "\n", encoding="utf-8")
        (journal_beta / "journal.jsonl").write_text(
            json.dumps({"line": "beta"}) + "\n", encoding="utf-8")
    elif layout == "second-transcript":
        (alpha / "workflows" / "wf_1.json").write_text(json.dumps(spike),
                                                       encoding="utf-8")
        (beta / "subagents").mkdir(parents=True)
        _refused_tool_transcript(beta / "subagents" / "agent-A.jsonl")
        (beta / "subagents" / "agent-A.meta.json").write_text(
            json.dumps({"agentType": "vsdd-factory:builder"}),
            encoding="utf-8")
    else:  # pragma: no cover
        raise ValueError(layout)

    run_dir = tmp_path / "run"
    attempt = run_dir / "attempt-1"
    attempt.mkdir(parents=True)
    (attempt / "command.json").write_text(json.dumps({
        "argv": [], "cwd": str(tmp_path), "claude_home": str(home),
        "removed_env": [],
    }), encoding="utf-8")
    (attempt / "result.json").write_text(json.dumps({
        "session_id": "sess-ro", "num_turns": 1, "total_cost_usd": 0.5,
        "subtype": "success", "is_error": False,
    }), encoding="utf-8")
    (run_dir / "run.json").write_text(
        json.dumps({"tier": "cheap", "attempts": []}), encoding="utf-8")
    return run_dir


@pytest.mark.parametrize("layout", [
    "disjoint", "same-record", "interleaved", "same-journal",
    "second-transcript",
])
def test_collect_without_copy_reads_the_same_records_as_the_copy(
        tmp_path, layout):
    """co-final-product-11-C1-1, over the five layouts: the read-only
    collection reads what the copying one reads -- the same records in
    order, journals, transcripts and refusal agents, with the agent's type
    from the meta file beside its transcript -- wherever the session id
    names a folder under two projects, and writes nothing into the run
    directory. The copy is an overlay, a later folder's file replacing an
    earlier one's, so the equality reads `later wins`."""
    from tests.e2e.probe import collect as collect_probe
    from tests.e2e.probe import refused_step_refusals

    spike = {"workflow": "spike", "status": "done"}
    story = {"workflow": "story", "status": "done"}
    run_dir = _two_project_run(tmp_path / layout, layout)

    def listing():
        return sorted(str(one.relative_to(run_dir)) for one in run_dir.rglob("*"))

    before = listing()
    readonly = collect_probe(run_dir, copy=False)
    assert listing() == before, "the read-only collection wrote into the run"

    copied_run = tmp_path / f"{layout}-copy"
    shutil.copytree(run_dir, copied_run)
    copied = collect_probe(copied_run)
    assert copied.last.records == readonly.last.records, layout
    assert copied.last.journal == readonly.last.journal, layout
    assert copied.last.transcripts == readonly.last.transcripts, layout
    assert (refused_step_refusals(copied.last)
            == refused_step_refusals(readonly.last)), layout

    # One spot value per layout, that `later wins` is the merged reading:
    if layout == "disjoint":
        assert readonly.last.records == [spike, story]
        # the first session folder answers the attempt's platform
        # (co-final-product-11-C1-1; the chosen-case assertion that stood
        # when the read-only collection was made)
        assert readonly.last.platform == (
            tmp_path / layout / "claude-home" / "projects" / "alpha" / "sess-ro")
        assert [one["agent"] for one in refused_step_refusals(readonly.last)] == [
            "vsdd-factory:builder"]
    elif layout == "same-record":
        assert readonly.last.records == [story], readonly.last.records
    elif layout == "interleaved":
        assert readonly.last.records == [spike, story], readonly.last.records
    elif layout == "same-journal":
        assert readonly.last.journal == [{"line": "beta"}]
    elif layout == "second-transcript":
        assert "A" in readonly.last.transcripts
        assert [one["agent"] for one in refused_step_refusals(readonly.last)] == [
            "vsdd-factory:builder"]


def test_run_record_and_report_carry_the_measured_fields(template, tmp_path):
    """After a driver run with the stand-in, run.json holds the claude
    version the stand-in printed -- the seed is empty, so a recorded value
    is the driver's own doing (S6R-first-run-24) -- and, per attempt,
    agent_count and result_agents; report.json holds the seconds."""
    run = Run(tmp_path, template)
    plan = _good_plan("sess-measured", "wf_measured")
    plan["version"] = "9.9.9"  # the stand-in's --version, through the plan
    plan["result"]["agents"] = [{"agentId": "a-survey"}, {"agentId": "a-impl"}]
    run.plan.update(plan)
    code, out = run.run_main()
    assert code == 1, out  # the undelivered template fails the story checks
    record = json.loads((run.dir / "run.json").read_text())
    assert record["claude_version"] == "9.9.9"
    assert record["attempts"][-1]["agent_count"] == 3  # the good plan's three agents
    assert record["attempts"][-1]["result_agents"] == 2
    report = json.loads((run.dir / "attempt-1" / "report.json").read_text())
    assert isinstance(report["attempts"][-1]["seconds"], (int, float))
    assert report["attempts"][-1]["seconds"] >= 0.0


def test_evidence_cap_holds_json_only(tmp_path):
    """EVIDENCE_CAP is a cap for JSON records: a run that stops before the
    close may hold a large gate log, xml report and patch under
    local/evidence without failing `caps`; an oversized record still fails
    (S6R-first-run-C1-4)."""
    from tests.unit import e2e_scripted

    scripted = e2e_scripted.deliver_scripted(tmp_path)
    fat_logs = tmp_path / "fat-logs"
    shutil.copytree(scripted.run_dir, fat_logs, symlinks=True)
    evidence_dir = fat_logs / "project" / ".factory" / "local" / "evidence"
    evidence_dir.mkdir(parents=True, exist_ok=True)
    (evidence_dir / "gate-red.log").write_text("x" * 20_000, encoding="utf-8")
    (evidence_dir / "report.xml").write_text("<xml>" + "y" * 20_000, encoding="utf-8")
    (evidence_dir / "story.patch").write_text("z" * 20_000, encoding="utf-8")
    _assert_ok(run_checks(collect(fat_logs), PROBE.checks), "caps")

    fat_json = tmp_path / "fat-json"
    shutil.copytree(scripted.run_dir, fat_json, symlinks=True)
    evidence_dir = fat_json / "project" / ".factory" / "local" / "evidence"
    evidence_dir.mkdir(parents=True, exist_ok=True)
    (evidence_dir / "record.json").write_text("x" * 9_000, encoding="utf-8")
    _one_broken(collect(fat_json), "caps", "the cap is")


def test_the_caps_row_names_what_validate_found(tmp_path, monkeypatch):
    """ORCH-456: the caps row names the first problem's code, path and
    message and the count of the rest, read from the object ``vsdd validate
    --json`` printed on its standard output; an output that is no such
    object answers on the command's standard error or its exit code, as
    before. The verdict is the refusal either way."""
    from tests.e2e import probe
    from tests.e2e.probe import check_caps

    evidence = Evidence(run_dir=tmp_path, project=tmp_path / "project",
                        plugin=tmp_path / "plugin", tier="cheap")
    problems = [
        {"path": ".factory/specs/note.md", "code": "artifact_frozen",
         "message": "the specification changed after spec@_standing approved it, "
                    "and the change is committed", "severity": "error"},
        {"path": ".factory/plans/go.md", "code": "dangling_reference",
         "message": "no such story: S-9", "severity": "error"},
        {"path": ".factory/plans/stop.md", "code": "dangling_reference",
         "message": "no such story: S-8", "severity": "error"},
    ]

    def canned(code, out, err=""):
        monkeypatch.setattr(probe, "_run_vsdd", lambda *a, **kw: (code, out, err))
        return check_caps(evidence)

    failed = canned(1, json.dumps({"ok": False, "checked": 5, "problems": problems,
                                   "warnings": []}))
    assert failed.ok is False and failed.group == "lean"
    assert failed.text == (
        "vsdd validate refused: artifact_frozen .factory/specs/note.md "
        "the specification changed after spec@_standing approved it, and the "
        "change is committed (+2 more)"
    ), failed.text

    noisy = canned(1, "not the object validate printed", "the command's own word")
    assert noisy.ok is False and noisy.group == "lean"
    assert noisy.text == "vsdd validate refused: the command's own word", noisy.text

    silent = canned(1, json.dumps({"ok": False, "checked": 5, "problems": []}))
    assert silent.ok is False and silent.group == "lean"
    assert silent.text == "vsdd validate refused: exit 1", silent.text


def test_fake_claude_refuses_the_real_home(tmp_path):
    """The stand-in refuses to write the fake session world into the home
    its environment names: a driver test without --claude-home fails loudly
    there instead of scattering session folders into it. The subprocess runs
    with HOME in the temporary tree, so even a regression of the guard
    writes there and never into the person's home (S6R-first-run-C1-2)."""
    from tests.unit.fixtures.e2e import fake_claude

    home_root = tmp_path / "home"
    home_root.mkdir()
    project = tmp_path / "project"
    project.mkdir()
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({
        "session_id": "s-guard", "result": {"subtype": "success"},
        "agents": [{"agentId": "a1", "agentType": "x", "state": "done"}],
    }))
    environment = {key: value for key, value in os.environ.items()
                   if key not in ("CLAUDE_CONFIG_DIR", "HOME")}
    environment["HOME"] = str(home_root)
    environment["FAKE_CLAUDE_PLAN"] = str(plan)
    proc = subprocess.run(
        [sys.executable, "-B", str(fake_claude.__file__), "-p", "/vsdd-factory:story S-1.01"],
        cwd=project, capture_output=True, text=True, timeout=120, env=environment,
    )
    assert proc.returncode == 3, proc.stdout + proc.stderr
    assert "refuses to write" in proc.stderr, proc.stderr
    assert not (home_root / ".claude" / "projects").exists(), proc.stderr


def test_probe_has_no_dead_line_cap_and_roster_fails_loudly(tmp_path, monkeypatch):
    """The event log's line cap is read from its one definition, not from a
    copy in probe.py; a missing roster is a loud failure, never a silent
    fallback to a stale floor (S6R-first-run-22)."""
    import tests.e2e.run as run_module
    from tests.e2e import probe

    assert not hasattr(probe, "MAX_LINE_BYTES")
    assert probe._max_line_bytes() > 0
    monkeypatch.setattr(run_module, "PROBE_MODULE", tmp_path)  # tests/lint/roster.toml absent
    with pytest.raises(OSError):  # loud, not the old '2.1.331' fallback
        run_module._roster_min_claude_code()


def test_delivered_by_the_script_and_the_improvised_diagnosis(tmp_path):
    """The delivery through the shipped script shows in the records the
    platform writes -- the workflow's result `done` at the closure's merged
    sha, and a `story deliver` payload of the run record's deliver-1 step; a
    delivery by the main session itself fails `improvised_delivery` (run 1's
    shape), and the diagnosis lists the main session's own vsdd calls from
    the captured payloads (E2RUN-4)."""
    from tests.e2e.run import _print_report, _report
    from tests.unit import e2e_scripted


    scripted = e2e_scripted.deliver_scripted(tmp_path)
    results = run_checks(scripted.evidence, PROBE.checks)
    _assert_ok(results, "delivered_by_the_script")

    # The improvised world of run 1: the story is merged, the closure says
    # delivered, the workflow's own result is `failed` -- and the main
    # session ran `story deliver` and `checkpoint story` itself, with no
    # agent id, after the workflow had returned.
    target = tmp_path / "improvised-delivery"
    shutil.copytree(scripted.run_dir, target, symlinks=True)
    record_file = next((target / "attempt-1" / "platform" / "workflows").glob("wf_*.json"))
    record = json.loads(record_file.read_text())
    record["result"] = {
        "status": "failed",
        "summary": "The checkpoint did not answer; the run lock may still be held.",
    }
    record_file.write_text(json.dumps(record, indent=2))
    hooks = target / "attempt-1" / "hooks" / "PreToolUse"
    for index, command in enumerate((
        "V={home}/plugin/bin/vsdd; P={root}; $V -C $P story deliver --story S-1.01 "
        "--run r-scripted --wait 540",
        "V={home}/plugin/bin/vsdd; P={root}; $V -C $P checkpoint story --run r-scripted --json",
    )):
        payload = {
            "hook_event_name": "PreToolUse", "tool_name": "Bash",
            "tool_input": {"command": command}, "permission_mode": "default",
            "session_id": scripted.plan["session_id"],
        }
        (hooks / f"Bash-main-{index}.json").write_text(json.dumps(payload))
    evidence = collect(target)
    results = run_checks(evidence, PROBE.checks)
    _assert_broken(results, "delivered_by_the_script", "improvised_delivery")
    out_io = io.StringIO()
    with redirect_stdout(out_io):
        _print_report(evidence, _report(evidence, results))
    out = out_io.getvalue()
    assert "improvised_delivery" in out, out
    assert "the main session's own vsdd calls" in out, out
    assert "$V -C $P checkpoint story" in out, out


def test_the_diagnosis_names_the_workflows_own_ending_first(template, tmp_path):
    """The run record's own failed result is the cause, named first with its
    summary, before a main-session refusal that happened after the workflow
    returned (E2RUN-6); entries of the step list that name nothing print
    nothing. The platform record of run 1 says `completed` while the
    workflow's own result says `failed`: the result is what the cause reads
    (E2RUN-6, part 1)."""
    run = Run(tmp_path, template)
    plan = _good_plan("sess-failed-end", "wf_failed_end")
    plan["status"] = "completed"  # the platform's own record: completed
    plan["workflow_result"] = {
        "status": "failed",
        "summary": "the checkpoint did not answer for run r-1",
    }
    plan["result"] = dict(
        plan["result"],
        permission_denials=[
            {"tool": "Bash", "input": "P=<project>; cd $P && git log --oneline -3"},
        ],
    )
    plan["agents"] = list(plan["agents"]) + [{}]  # an entry that names nothing
    run.plan.update(plan)
    code, out = run.run_main()
    assert code == 1, out
    report = json.loads((run.dir / "attempt-1" / "report.json").read_text())
    assert report["attempts"][-1]["cause"] == "workflow_failed"
    assert "the workflow result is 'failed'" in out, out
    assert "the checkpoint did not answer for run r-1" in out, out
    assert "also: denied:" in out, out
    assert out.index("the workflow result is 'failed'") < out.index("also: denied:"), out
    assert " (, , )" not in out, out

    # ... and with no denial at all the workflow's own ending is still the
    # cause named (E2RUN-6).
    quiet = Run(tmp_path / "quiet-failed-end", template)
    quiet_plan = _good_plan("sess-failed-quiet", "wf_failed_quiet")
    quiet_plan["status"] = "completed"
    quiet_plan["workflow_result"] = {
        "status": "failed",
        "summary": "the checkpoint did not answer for run r-2",
    }
    quiet.plan.update(quiet_plan)
    code, out = quiet.run_main()
    assert code == 1, out
    report = json.loads((quiet.dir / "attempt-1" / "report.json").read_text())
    assert report["attempts"][-1]["cause"] == "workflow_failed"
    assert "the workflow result is 'failed'" in out, out
    assert "also: denied:" not in out, out


def test_the_report_names_what_the_run_left_outside(tmp_path):
    """The report names the session folder and the memory files the run
    left in the claude home, and the count of runner.slow lines; a further
    attempt in the same run directory is warned about the memory files,
    which the driver never deletes (E2RUN-7)."""
    from tests.e2e.run import main
    from tests.unit import e2e_scripted

    scripted = e2e_scripted.deliver_scripted(tmp_path)
    target = tmp_path / "outside-run"
    shutil.copytree(scripted.run_dir, target, symlinks=True)
    slug = str(target / "project").replace("/", "-").replace(".", "-")
    memory = target / "claude-home" / "projects" / slug / "memory"
    memory.mkdir(parents=True, exist_ok=True)
    (memory / "vsdd-improvised.md").write_text("a note the main session wrote\n",
                                               encoding="utf-8")
    events = target / "project" / ".factory" / "local" / "events"
    with open(sorted(events.glob("*.jsonl"))[-1], "a") as handle:
        handle.write(json.dumps({
            "v": 1, "ts": "2026-11-26T05:00:00.000Z", "type": "runner.slow",
            "severity": "info", "session_id": scripted.plan["session_id"],
        }) + "\n")
    plan_path = target / "again-plan.json"
    plan_path.write_text(json.dumps(scripted.plan), encoding="utf-8")
    saved = os.environ.get("FAKE_CLAUDE_PLAN")
    os.environ["FAKE_CLAUDE_PLAN"] = str(plan_path)
    try:
        code, out = _capture(main, [
            "story", "--dir", str(target), "--claude", str(_standin(tmp_path)),
            "--claude-home", str(target / "claude-home"),
        ])
    finally:
        if saved is None:
            os.environ.pop("FAKE_CLAUDE_PLAN", None)
        else:
            os.environ["FAKE_CLAUDE_PLAN"] = saved
    assert code == 0, out
    report = json.loads((target / "attempt-2" / "report.json").read_text())
    assert report["slow_hook_lines"] == 1
    left = "\n".join(report["left_outside"])
    assert "vsdd-improvised.md" in left, left
    # Only session folders are counted: the folder also holds memory/, which
    # is named beside the count, not inside it (E2RUN-7).
    assert "1 session folder(s)" in left, left
    assert "2 session folder(s)" not in left, left
    assert "left outside the run directory" in out, out
    assert "runner.slow lines: 1" in out, out
    assert "warning:" in out and "vsdd-improvised.md" in out, out
    assert (memory / "vsdd-improvised.md").is_file()  # the driver deletes nothing


def test_the_retry_heeds_the_late_refusals(tmp_path, monkeypatch):
    """Rows 4 to 8 are made again before the PR7-6 retry (S6R-first-run-4):
    a late refusal is printed and stops the retry -- no attempt-2."""
    import tests.e2e.run as run_module

    monkeypatch.setattr(run_module, "_build_drift", lambda: "")  # row 2, fresh runs only
    real_late = run_module._refusal_problems_late
    calls: list[int] = []

    def late(_args, _run_dir, _record):
        calls.append(1)
        if len(calls) == 2:
            return ["late: the run's lock is held by a live session"]
        return real_late(_args, _run_dir, _record)

    monkeypatch.setattr(run_module, "_refusal_problems_late", late)
    fresh_dir = tmp_path / "fresh-late"
    fresh_dir.mkdir()  # empty: the driver loads the fixture into it
    plan_path = tmp_path / "late-plan.json"
    plan_path.write_text(json.dumps({
        "session_id": "sess-late-1",
        "result": dict(BASE_RESULT, session_id="sess-late-1"),
        "script_override": "return {}  // improvised",
        "record_id": "wf_imp_late",
    }))
    saved = os.environ.get("FAKE_CLAUDE_PLAN")
    os.environ["FAKE_CLAUDE_PLAN"] = str(plan_path)
    try:
        code, out = _capture(run_module.main, [
            "story", "--dir", str(fresh_dir), "--claude", str(_standin(tmp_path)),
            "--claude-home", str(tmp_path / "claude-home"),
        ])
    finally:
        if saved is None:
            os.environ.pop("FAKE_CLAUDE_PLAN", None)
        else:
            os.environ["FAKE_CLAUDE_PLAN"] = saved
    assert len(calls) == 2, out  # the opening rows, then the retry's rows
    assert _attempt_dirs(fresh_dir) == ["attempt-1"], out
    assert "late: the run's lock is held" in out, out
    assert "starting one more attempt" not in out, out
    assert code == 1


def test_tests_first_names_the_missing_recorded_line(tmp_path):
    """In a fix loop, dropping only the fix step's recorded line is a loud
    `not measurable` -- never a silent reordering that sorts the empty
    stamp first and names the wrong cause (S6R-first-run-14)."""
    from tests.e2e.probe import run_checks
    from tests.unit.e2e_scripted import build_scripted_run

    scripted = build_scripted_run(tmp_path / "fix-drop", fix_loop=True)
    _edit_events(
        scripted.project,
        lambda line: None if line.get("name") == "fix-findings" else line,
        only="step.recorded",
    )
    results = run_checks(collect(scripted.run_dir), PROBE.checks)
    _assert_broken(results, "tests_first", "no step.recorded line")


def _story_agents() -> set[str]:
    """The agents the story run can start, measured, not the directory's.

    Two sources the tree already owns:
    - the shipped script plugins/vsdd-factory/workflows/story.js: the literal
      agents of its ``step()`` and ``gated()`` calls, the rows of its
      review-lens table (``[['<agent>', '<method>'], ...]``), and its
      ``agentType`` literals, which give the relayed steps' clerk;
    - the [[story-kind]] rows of py/vsdd/policy/artifacts.toml, the tests and
      implement agents a story of any kind runs, which tomllib reads the way
      the product's own reader does.
    """
    import re
    import tomllib

    plugin = NEXT / "plugins" / "vsdd-factory"
    script = (plugin / "workflows" / "story.js").read_text(encoding="utf-8")
    agents = set(re.findall(r"\b(?:gated|step)\(\s*'([a-z][a-z-]*)'", script))
    agents |= set(re.findall(r"\[\[\s*'([a-z][a-z-]*)'\s*,\s*'[a-z-]*'\s*\]", script))
    agents |= set(re.findall(r"agentType:\s*'vsdd-factory:([a-z-]+)'", script))
    assert agents, "story.js yields no literal agent of any dispatch"
    kinds = tomllib.loads(
        (plugin / "py" / "vsdd" / "policy" / "artifacts.toml").read_text(encoding="utf-8")
    ).get("story-kind", [])
    assert kinds, "artifacts.toml holds no readable [[story-kind]] row"
    for row in kinds:
        agents |= {row[key] for key in ("tests_agent", "implement_agent") if row.get(key)}
    # The spike runner belongs to the set since story-rest served a spike
    # inside the run and the story tier's `plain` leg loads the sample's own
    # spike limits (`--spikes shipped`): a step that asks for a spike runs
    # one, and its agent file is measured beside the others.
    return agents


def test_allowed_tools_cover_story_agents():
    """3.5's list holds every built-in tool that an agent the story run can
    start names in its file. The web tools -- WebSearch, WebFetch and
    ToolSearch -- are excused for the story agents whose files name them at
    the base (WEB_STORY_AGENTS: the architect and the security-reviewer,
    the story's lenses over web research), and each of those must name one;
    any other story agent naming a web tool fails here by name (finding
    fix-story-methods-r2-C1-2). The spike runner is measured against
    SPIKE_TOOLS instead, the list of a session that runs the spike
    workflow, its `mcp__` tools aside. The story's agents are measured (see
    _story_agents), so an agent file shipped for another workflow is not
    compared here. `StructuredOutput` is the step result tool the platform
    gives a workflow step beside the list (item 38), and the `mcp__` tools
    are kept out with their servers by --strict-mcp-config."""
    import yaml

    from tests.e2e.probes.story import SPIKE_TOOLS

    story_agents = _story_agents()
    assert story_agents, "the story's agents measured to nothing"
    agents_dir = NEXT / "plugins" / "vsdd-factory" / "agents"
    without_file = sorted(name for name in story_agents if not (agents_dir / f"{name}.md").is_file())
    assert not without_file, f"the story's agents have no agent file: {without_file}"
    platform_tools = {"StructuredOutput"}
    web = {"WebSearch", "WebFetch", "ToolSearch"}
    web_agents = {"architect", "security-reviewer"}
    allowed = set(ALLOWED_TOOLS.split())
    spike_allowed = set(SPIKE_TOOLS.split())
    named: set[str] = set()
    for name in sorted(story_agents):
        text = (agents_dir / f"{name}.md").read_text(encoding="utf-8")
        frontmatter = yaml.safe_load(text.split("---")[1])
        tools = frontmatter.get("tools") or []
        if isinstance(tools, str):
            tools = tools.split(",")
        agent_tools = {str(tool).strip() for tool in tools}
        named |= agent_tools
        own = agent_tools - {tool for tool in agent_tools if tool.startswith("mcp__")}
        own -= platform_tools
        if name == "spike-runner":
            missing = own - spike_allowed
            assert not missing, (
                f"the spike runner's tools lack, in SPIKE_TOOLS: {sorted(missing)}"
            )
            continue
        if name in web_agents:
            assert own & web, f"{name} is excused the web tools but names none"
        else:
            assert not (own & web), (
                f"{name} names the web tools {sorted(own & web)} but is not excused "
                "one: name it among the story's web agents or drop them"
            )
        missing = own - web - allowed
        assert not missing, f"the allowed-tools list lacks, for {name}: {sorted(missing)}"
    assert named, "no agent of the story names a tool"
    for name in web_agents:
        assert name in story_agents, (
            f"{name} is named a web agent of the story but the story cannot start it"
        )


# Aliases of the driver tests' own support, for the story tier's test files
# (RE 4.4): the good plan, the stand-in binary maker and the output capturer.
good_plan = _good_plan
standin = _standin
capture = _capture


def test_session_tools_are_disallowed(template, tmp_path):
    """ORCH-314: the one builder of a real session's argv names the
    platform's session tools for refusal, beside the ``--allowedTools``
    pair, on every session -- held at the function and at the
    ``command.json`` a scripted story attempt writes."""
    from tests.e2e.probe import SESSION_TOOLS, _command

    assert SESSION_TOOLS, "the session tools read from the platform's tool list"
    # The names held by name (ORCH-314, the confirmed part 1): the measured
    # leak and the messaging tool are in the constant, so a name dropped
    # from it is a red here, not a silence.
    for name in ("ListAgents", "SendMessage"):
        assert name in SESSION_TOOLS, (name, SESSION_TOOLS)
    argv = _command(
        PROBE, run_dir=tmp_path, plugin=tmp_path, n=1, attempt_dir=tmp_path,
        opts={"claude_bin": "claude", "user_settings": False},
    )
    assert argv[argv.index("--disallowedTools") + 1] == ",".join(SESSION_TOOLS)
    # Beside the allowed pair: the refusal follows the allowance in the argv.
    assert argv.index("--allowedTools") < argv.index("--disallowedTools")

    run = Run(tmp_path, template)
    run.plan.update({"result": BASE_RESULT, "exit_code": 0})
    code, _out = run.run_main()
    command = json.loads((run.dir / "attempt-1" / "command.json").read_text())
    argv = command["argv"]
    assert argv[argv.index("--disallowedTools") + 1] == ",".join(SESSION_TOOLS)


# --------------------------------------------------------------------------
# ORCH-1716 (round co-final-product-343-1): the collection's own readers.
# The merged view enters a linked folder as the copy's copytree does, and
# cuts a cycle by the walk's own ancestry (co-final-product-343-C1-1); a
# record file that stands and cannot be read, and a folder that cannot be
# listed, are faults of the collection, never an empty record.


def test_platform_view_enters_a_linked_folder(tmp_path):
    """The view of a platform whose subagents folder is a link to a folder
    beside it holds the linked folder's files at the link's own relative
    paths, as the copy's copytree copies them."""
    from tests.e2e.probe import _platform_view

    platform = tmp_path / "platform"
    real = tmp_path / "subagents-beside"
    (real / "workflows").mkdir(parents=True)
    (real / "agent-a.json").write_text("{}", encoding="utf-8")
    (real / "workflows" / "wf_one.json").write_text("{}", encoding="utf-8")
    platform.mkdir()
    (platform / "top.json").write_text("{}", encoding="utf-8")
    (platform / "subagents").symlink_to(real, target_is_directory=True)
    view = _platform_view([platform])
    assert sorted(view) == ["subagents/agent-a.json",
                            "subagents/workflows/wf_one.json", "top.json"]
    assert view["subagents/agent-a.json"] == platform / "subagents" / "agent-a.json"


def test_platform_view_walks_each_folder_once(tmp_path):
    """A link that leads back into its own ancestry ends there (the walk
    keeps the real paths of the folders from the root to here), so no
    cycle walks for ever; here every link leads into its own ancestry, so
    each file stands once. A folder reached through a link that is no
    ancestor is walked at both places, as the copy writes it
    (co-final-product-343-C1-1); where a link leads back, the copy itself
    raises or does not end."""
    from tests.e2e.probe import _platform_view

    platform = tmp_path / "platform"
    inner = platform / "real"
    inner.mkdir(parents=True)
    (platform / "self.json").write_text("{}", encoding="utf-8")
    (inner / "one.json").write_text("{}", encoding="utf-8")
    (platform / "again").symlink_to(platform, target_is_directory=True)
    (inner / "back").symlink_to(platform, target_is_directory=True)
    view = _platform_view([platform])
    assert sorted(view) == ["real/one.json", "self.json"]


def test_platform_view_names_an_unlistable_folder(tmp_path):
    """A folder of the platform that cannot be listed is a fault of the
    collection: it raises, it does not read as if it held nothing."""
    from tests.e2e.probe import _platform_view

    platform = tmp_path / "platform"
    (platform / "subagents").mkdir(parents=True)
    (platform / "top.json").write_text("{}", encoding="utf-8")
    (platform / "subagents").chmod(0o000)
    try:
        with pytest.raises(OSError):
            _platform_view([platform])
    finally:
        (platform / "subagents").chmod(0o755)


def test_platform_view_keeps_an_absent_folder_quiet(tmp_path):
    """A top folder whose listing says it is gone reads as if it held
    nothing, as the walk always read a missing folder."""
    from tests.e2e.probe import _platform_view

    assert _platform_view([tmp_path / "gone"]) == {}


def test_session_folders_names_an_unlistable_folder(tmp_path):
    """A projects folder, or a project's folder, that stands and cannot be
    listed is a fault of the collection (ORCH-1860): it raises, it does not
    read as if it held nothing. A home, a projects folder or a session's
    folder that is absent stays quiet."""
    from tests.e2e.probe import _session_folders

    home = tmp_path / "home"
    projects = home / "projects"
    project = projects / "p1"
    session = project / "sess-1"
    session.mkdir(parents=True)
    assert _session_folders(home, "sess-1") == [session]
    assert _session_folders(home, "gone") == []
    assert _session_folders(tmp_path / "no-home", "sess-1") == []
    assert _session_folders(home, "") == []
    projects.chmod(0o000)
    try:
        with pytest.raises(OSError):
            _session_folders(home, "sess-1")
    finally:
        projects.chmod(0o755)
    project.chmod(0o000)
    try:
        with pytest.raises(OSError):
            _session_folders(home, "sess-1")
    finally:
        project.chmod(0o755)


def test_the_capture_walk_carries_a_linked_event_folder(tmp_path):
    """The collection's payload loop walks the capture as the platform's
    view is walked (ORCH-1860): an event's folder that is a link is read
    where the link stands, as the copy copies it, and a folder that cannot
    be listed is a fault of the collection, raised."""
    from tests.e2e.probe import _attempt_from_dir

    attempt = tmp_path / "attempt-1"
    event = attempt / "hooks" / "PreToolUse"
    event.mkdir(parents=True)
    (event / "Bash-1.json").write_text(
        json.dumps({"hook_event_name": "PreToolUse", "agent_id": "a-1"}),
        encoding="utf-8")

    def payloads() -> list:
        return _attempt_from_dir(attempt, attempt, killed=False).payloads

    assert payloads() == [{"hook_event_name": "PreToolUse", "agent_id": "a-1"}]
    beside = attempt / "hooks" / "PreToolUse-beside"
    shutil.move(str(event), str(beside))
    event.symlink_to(beside, target_is_directory=True)
    # the payload at the link's path AND at its own path, as the copy's
    # copytree writes it (co-final-product-343-C1-1)
    assert payloads() == [{"hook_event_name": "PreToolUse", "agent_id": "a-1"},
                          {"hook_event_name": "PreToolUse", "agent_id": "a-1"}]
    beside.chmod(0o000)
    try:
        with pytest.raises(OSError):
            payloads()
    finally:
        beside.chmod(0o755)


def test_read_quiet_split_of_absence_and_fault(tmp_path):
    """The one quiet reader reads a missing file -- and a file under a
    missing folder -- as the empty text, and raises for a file that stands
    and cannot be read (ORCH-1716)."""
    from tests.e2e.probe import _read_quiet

    assert _read_quiet(tmp_path / "gone.json") == ""
    assert _read_quiet(tmp_path / "gone" / "also.json") == ""
    record = tmp_path / "record.jsonl"
    record.write_text("{}\n", encoding="utf-8")
    record.chmod(0o000)
    try:
        with pytest.raises(OSError):
            _read_quiet(record)
    finally:
        record.chmod(0o644)


def test_read_quiet_still_tolerates_a_cut_multibyte_tail(tmp_path):
    """The tolerance the quiet reader was written for stands: a record cut
    mid-multibyte-character reads back with the replacement mark
    (S6R-first-run-21)."""
    from tests.e2e.probe import _read_quiet

    record = tmp_path / "record.jsonl"
    record.write_bytes(b'{"a": "\xff\xfa')
    assert _read_quiet(record) == '{"a": "' + "��"


def test_the_record_readers_raise_a_standing_unreadable_record(tmp_path):
    """The readers that go through the one quiet reader raise for a record
    or transcript that stands and cannot be read: through the view (the
    records) and at a path (the transcripts)."""
    from tests.e2e.probe import _platform_view, _records_of, _transcript_of

    platform = tmp_path / "platform"
    (platform / "workflows").mkdir(parents=True)
    (platform / "subagents").mkdir(parents=True)
    record = platform / "workflows" / "wf_one.json"
    record.write_text("{}", encoding="utf-8")
    transcript = platform / "subagents" / "agent-a.jsonl"
    transcript.write_text("{}\n", encoding="utf-8")
    record.chmod(0o000)
    transcript.chmod(0o000)
    try:
        with pytest.raises(OSError):
            _records_of(_platform_view([platform]))
        with pytest.raises(OSError):
            _transcript_of(transcript)
    finally:
        record.chmod(0o644)
        transcript.chmod(0o644)


# --------------------------------------------------------------------------
# co-final-product-343, second pass (C1-2 and the differential of C1-1).


def test_the_driver_record_answers_an_unreadable_payload_quietly(tmp_path):
    """The driver's own record of an attempt reads the capture through the
    quiet readers: a payload that stands and cannot be read is no payload
    there (co-final-product-343-C1-2), so the first write of the attempt's
    entry stands (ORCH-1570). That the collection's own payload loop stays
    loud is asserted by the test that follows (ORCH-1862). Not asserted
    here: what the driver's read of the attempt behind that first write
    leaves unwritten (ORCH-1859)."""
    from tests.e2e.probe import _captured_agent_starts, _session_id_of

    capture = tmp_path / "hooks" / "pre"
    capture.mkdir(parents=True)
    unreadable = capture / "a-zero.json"
    unreadable.write_text(
        json.dumps({"hook_event_name": "PreToolUse", "agent_id": "a-2",
                    "session_id": "s-2"}),
        encoding="utf-8")
    readable = capture / "b-one.json"
    readable.write_text(
        json.dumps({"hook_event_name": "PreToolUse", "agent_id": "a-1",
                    "session_id": "s-1"}),
        encoding="utf-8")
    unreadable.chmod(0o000)
    try:
        assert _captured_agent_starts(tmp_path / "hooks") == 1
        assert _session_id_of(tmp_path, None) == "s-1"
    finally:
        unreadable.chmod(0o644)


def test_the_collections_own_payload_loop_stays_loud(tmp_path):
    """The collection's own payload loop raises for a payload that stands
    and cannot be read -- a fault of the collection, answered by the
    judges' one guard -- while the driver's record above answers the same
    payload quietly (ORCH-1862)."""
    run_dir = tmp_path / "run"
    event = run_dir / "attempt-1" / "hooks" / "PreToolUse"
    event.mkdir(parents=True)
    (event / "Bash-1.json").write_text("{}", encoding="utf-8")
    (event / "Bash-2.json").write_text("{}", encoding="utf-8")
    (event / "Bash-1.json").chmod(0o000)
    try:
        with pytest.raises(OSError):
            collect(run_dir)
    finally:
        (event / "Bash-1.json").chmod(0o644)


def _layout(tmp_path: Path, name: str, files: dict, links: dict) -> Path:
    """One platform layout: ``files`` relative path -> text, ``links``
    relative link path -> target path in the same tree."""
    root = tmp_path / name
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    for rel, target in links.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.symlink_to(root / target, target_is_directory=True)
    return root


def _copy_listing(folders: list, tmp_path: Path) -> list:
    """The sorted relative file listing the copy's copytree holds after it
    merges ``folders`` in order, as the copy of the collection does."""
    dst = tmp_path / "the-copy"
    if dst.exists():
        shutil.rmtree(dst)
    for folder in folders:
        shutil.copytree(folder, dst, dirs_exist_ok=True)
    return sorted(one.relative_to(dst).as_posix()
                  for one in dst.rglob("*") if one.is_file())


def test_platform_view_equals_the_copy_beside_links(tmp_path):
    """Differential (co-final-product-343-C1-1): for acyclic layouts with
    sibling, nested and cross-root links, the one merged view holds
    exactly the file listing the copy's copytree holds -- a link's files
    stand at the link's path AND at their own path, and the top folders
    share nothing: a link walked in one top folder never steals a folder
    of another top folder."""
    from tests.e2e.probe import _platform_view

    sibling = _layout(
        tmp_path, "sibling",
        {"top.json": "{}", "real/one.json": "{}", "real/sub/two.json": "{}"},
        {"a-link": "real"})
    nested = _layout(
        tmp_path, "nested",
        {"alpha/leaf.json": "{}", "alpha/beta/deep.json": "{}",
         "top.json": "{}"},
        {"alpha/gamma": "alpha/beta", "outer": "alpha"})
    first = _layout(
        tmp_path, "first",
        {"sub/one.json": "{}"},
        {"bridge": "../second/north"})
    second = _layout(
        tmp_path, "second",
        {"north/two.json": "{}", "top.json": "{}"},
        {})
    cross = [first, second]
    for folders in ([sibling], [nested], cross):
        assert sorted(_platform_view(folders)) == _copy_listing(
            folders, tmp_path), folders




# --------------------------------------------------------------------------
# ORCH-1859 (D1) and co-final-product-377-C1-2: the driver's own read of the
# attempt it has just run answers quietly, by one keyword (::collect leaves
# the loud default for the judges). Each fault is laid the way the reports'
# plays laid it: after the stand-in has written its world and before the
# driver reads it. A mode is laid only on a folder the test's own world made
# and is given back in the test's finally.


def _lay_after_session(run, layer):
    """The stand-in binary becomes a wrapper: the real python runs the fake
    session, then ``layer`` (a sh fragment) lays the fault, then the fake's
    exit code stands -- the fault is in the world while the driver's own
    read of the attempt it has just run is still to come."""
    run.bin.write_text(
        "#!/bin/sh\n"
        f'"{sys.executable}" -B "{FAKE}" "$@"\nrc=$?\n'
        + layer +
        "exit $rc\n",
        encoding="utf-8")
    run.bin.chmod(0o755)


def _lay(run, what):
    """A sh fragment that chmods 000 every path ``what`` finds and records
    each laid path in ``laid.txt`` of the run directory, for the finally."""
    return (f'{what} 2>/dev/null | while IFS= read -r p; do '
            f'/usr/bin/chmod 000 "$p" && echo "$p" >> "{run.dir}/laid.txt"; done\n')


def _give_back(run):
    """The modes the test laid, given back."""
    laid = run.dir / "laid.txt"
    if not laid.is_file():
        return
    for line in laid.read_text(encoding="utf-8").splitlines():
        path = Path(line)
        try:
            path.chmod(0o755 if path.is_dir() else 0o644)
        except OSError:
            pass


def _entry_of(run, n: int = 1) -> dict:
    """The run record's entry of attempt ``n``, after the driver's own
    writes."""
    record = json.loads((run.dir / "run.json").read_text(encoding="utf-8"))
    return next(one for one in record["attempts"] if one["n"] == n)


def test_run_attempt_answers_quietly_for_an_unreadable_payload(tmp_path, template):
    """One hook payload of mode 000 beside readable ones (the play of the
    report of round co-final-product-343): the driver's own read answers
    quietly -- the attempt's entry in run.json holds its origin verdict and
    its agent count, as on that round's base -- while ::collect raises at
    its loud default."""
    from tests.e2e.probe import collect, run_attempt

    run = Run(tmp_path, template)
    _lay_after_session(run, _lay(
        run, f'/usr/bin/find "{run.dir}/attempt-1/hooks" '
             " -name '*.json' ! -name '_meta.json' | /usr/bin/sort | /usr/bin/head -n 1"))
    try:
        attempt = run_attempt(PROBE, run.dir, run.options(_good_plan("sess-driver-1", "wf_cfp343")))
        assert attempt.n == 1
        entry = _entry_of(run)
        assert "origin" in entry, entry
        assert "agent_count" in entry, entry
        with pytest.raises(OSError):
            collect(run.dir)
    finally:
        _give_back(run)


def test_run_attempt_answers_quietly_for_an_unlistable_hook_event(tmp_path, template):
    """Attempt-1's hook event folder of mode 000 (the play of the report of
    round co-final-product-377): the driver's own read answers quietly --
    the entry holds its origin verdict and its agent count -- while
    ::collect raises at its loud default (ORCH-1860's landing, kept)."""
    from tests.e2e.probe import collect, run_attempt

    run = Run(tmp_path, template)
    _lay_after_session(run, _lay(
        run, f'/usr/bin/find "{run.dir}/attempt-1/hooks" -mindepth 1 -maxdepth 1 -type d '
             "| /usr/bin/sort | /usr/bin/head -n 1"))
    try:
        run_attempt(PROBE, run.dir, run.options(_good_plan("sess-driver-1", "wf_cfp343")))
        entry = _entry_of(run)
        assert "origin" in entry, entry
        assert "agent_count" in entry, entry
        with pytest.raises(OSError):
            collect(run.dir)
    finally:
        _give_back(run)


def test_run_attempt_answers_quietly_for_an_unlistable_other_project_folder(tmp_path, template):
    """Another project's folder of mode 000 under the claude home the
    attempt ran with, the session's own project readable (the play of the
    report of round co-final-product-377): the driver's own read passes the
    folder over quietly, the entry holds its origin verdict and its agent
    count and the platform is copied, while ::collect raises at its loud
    default."""
    from tests.e2e.probe import collect, run_attempt

    run = Run(tmp_path, template)
    other = run.claude_home / "projects" / "aa-other"
    other.mkdir(parents=True)
    other.chmod(0o000)
    try:
        attempt = run_attempt(PROBE, run.dir, run.options(_good_plan("sess-driver-1", "wf_cfp343")))
        entry = _entry_of(run)
        assert "origin" in entry, entry
        assert "agent_count" in entry, entry
        assert any((attempt.directory / "platform").iterdir()), "the platform is copied"
        # The copy shields a later collection from the home, as on the base;
        # with it taken away, ::collect's own enumeration raises at its loud
        # default -- the driver's keyword never moved it.
        shutil.rmtree(attempt.directory / "platform")
        with pytest.raises(OSError):
            collect(run.dir)
    finally:
        other.chmod(0o755)


def test_run_attempt_answers_quietly_for_an_unlistable_projects_folder(tmp_path, template):
    """<home>/projects itself of mode 000 (part (2) of the entry
    co-final-product-377-C1-2; the mode is laid after the session, whose
    own folder the stand-in has just written under it): the driver's own
    read answers quietly at the projects listing -- run_attempt returns and
    the entry holds its origin verdict and the agent starts its own capture
    read (no platform record is readable here, so the platform's
    ``agent_count`` is none, as on the base, which read nothing and said
    so) -- while ::collect raises at its loud default."""
    from tests.e2e.probe import collect, run_attempt

    run = Run(tmp_path, template)
    projects = run.claude_home / "projects"
    _lay_after_session(
        run,
        f'/usr/bin/chmod 000 "{projects}" && '
        f'echo "{projects}" >> "{run.dir}/laid.txt"\n')
    try:
        attempt = run_attempt(PROBE, run.dir, run.options(_good_plan("sess-driver-1", "wf_cfp343")))
        assert attempt.n == 1
        entry = _entry_of(run)
        assert "origin" in entry, entry
        assert "agent_starts" in entry, entry
        with pytest.raises(OSError):
            collect(run.dir)
    finally:
        _give_back(run)


def test_run_attempt_answers_quietly_for_a_result_cannot_be_read(tmp_path, template):
    """A result.json that stands and cannot be read is no result in the
    driver's own read (ORCH-1859, D1); the collection raises (ORCH-1716,
    kept)."""
    from tests.e2e.probe import _attempt_from_dir

    run = Run(tmp_path, template)
    run.seed_attempt(1, result={"session_id": "sess-seeded-1", "subtype": "success"})
    attempt_dir = run.dir / "attempt-1"
    (attempt_dir / "result.json").chmod(0o000)
    try:
        attempt = _attempt_from_dir(run.dir, attempt_dir, killed=False, quiet=True)
        assert attempt.result is None
        with pytest.raises(OSError):
            _attempt_from_dir(run.dir, attempt_dir, killed=False)
    finally:
        (attempt_dir / "result.json").chmod(0o644)


def test_collect_names_a_result_that_cannot_be_read(tmp_path, template):
    """The collection's result read keeps its loud default: a result that
    stands and cannot be read raises to the judges' one guard."""
    from tests.e2e.probe import collect

    run = Run(tmp_path, template)
    run.seed_attempt(1, result={"session_id": "sess-seeded-1", "subtype": "success"})
    (run.dir / "attempt-1" / "result.json").chmod(0o000)
    try:
        with pytest.raises(OSError):
            collect(run.dir)
    finally:
        (run.dir / "attempt-1" / "result.json").chmod(0o644)
