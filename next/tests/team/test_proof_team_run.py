"""The two-session run's driver (plan proof-team-1 3.5, 7; RT 2.2): the
paths, the records, the refusals, the blind checks, the limit and the
overlap -- through the stand-in ``claude``, never a real session.

The stand-in is the driver tests' own ``fake_claude`` behind a wrapper that
records the session environment the plan names key by key, and the stamps
the overlap is read from. Each full run builds its own team: the driver's
refusals, the make, the three records, the sessions and the checks, in
order."""

from __future__ import annotations

import io
import json
import os
import signal
import subprocess
import sys
import threading
import time
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
import types

import pytest

from tests.team import walk as W
from tests.team.harness import DD

NEXT = Path(__file__).resolve().parents[2]
FAKE = NEXT / "tests" / "unit" / "fixtures" / "e2e" / "fake_claude.py"
DRIVER = NEXT / "tests" / "e2e" / "team_run.py"

_BASE_RESULT = {
    "subtype": "success",
    "is_error": False,
    "num_turns": 2,
    "session_id": "sess-team-run",
    "total_cost_usd": 0.5,
}

_GOOD_PLAN = {
    "session_id": "sess-team-run",
    "result": _BASE_RESULT,
    "plugin_script": True,
    "status": "completed",
    "agents": [
        {
            "agentId": "ag1",
            "agentType": "vsdd-factory:clerk",
            "model": "claude-sonnet-5-5",
            "state": "done",
            "label": "worker",
        }
    ],
    "transcripts": {"ag1": [{"type": "assistant", "message": {"content": []}}]},
    "payloads": [
        {
            "hook_event_name": "PreToolUse",
            "tool_name": "Bash",
            "agent_id": "ag1",
            "permission_mode": "default",
            "effort": {"level": "low"},
            "tool_input": {"command": "ls"},
        },
        {
            "hook_event_name": "PreToolUse",
            "tool_name": "StructuredOutput",
            "agent_id": "srv",
            "permission_mode": "default",
            "tool_input": {
                "config": {"tier_override": {"model": "sonnet", "effort": "low"}}
            },
        },
    ],
}

_ROSTER_PLAN = {
    **_GOOD_PLAN,
    "payloads": [
        _GOOD_PLAN["payloads"][0],
        {
            **_GOOD_PLAN["payloads"][1],
            # the roster tier's own crew: the survey clerk's override names
            # no model and effort of its own (D20)
            "tool_input": {"config": {"tier_override": None}},
        },
    ],
}

_STANDIN = '''\
"""The team run's stand-in: the environment written, then the fake."""
import json, os, runpy, sys, time

sys.path.insert(0, {next!r})
capture = os.environ.get("VSDD_FACTORY_HOOKS_CAPTURE", "")
key = "x"
if capture:
    run_dir = os.path.dirname(capture)
    key = os.path.basename(os.path.dirname(run_dir))
out = os.environ.get("TEAM_RUN_STANDIN_OUT", "")
if out:
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "begin-" + key), "w") as handle:
        handle.write(repr(time.time()))
    with open(os.path.join(out, "env-" + key + ".json"), "w") as handle:
        json.dump(dict(os.environ), handle, indent=1, sort_keys=True)
plan_path = os.environ.get("FAKE_CLAUDE_PLAN")
if plan_path and key != "x":
    plan = json.load(open(plan_path))
    if isinstance(plan, dict) and plan.get("session_id"):
        plan["session_id"] = "sess-team-" + key
        if isinstance(plan.get("result"), dict):
            plan["result"]["session_id"] = "sess-team-" + key
        if key == "b-wave":
            # the wave session ran the shipped wave.js: its run record
            # names that file, byte for byte
            words = list(sys.argv)
            plugin = words[words.index("--plugin-dir") + 1] if "--plugin-dir" in words else ""
            wave = os.path.join(plugin, "workflows", "wave.js")
            if plugin and os.path.isfile(wave):
                plan["script_override"] = open(wave).read()
        amended = os.path.join(out, "plan-" + key + ".json")
        json.dump(plan, open(amended, "w"))
        os.environ["FAKE_CLAUDE_PLAN"] = amended
nap = os.environ.get("TEAM_RUN_STANDIN_SLEEP", "")
naps = os.environ.get("TEAM_RUN_STANDIN_SLEEPS", "")
if naps:
    nap = json.loads(naps).get(key, nap)
if nap:
    time.sleep(float(nap))
# a session the test holds at a gate: the wave session of test_n_exit_zero,
# both sessions of test_n_parent_limit's own-deadline row and the second
# story session of the signal row wait, with a bound, for the file the test
# writes -- or, in the signal row and the own-deadline row, never writes
gate = os.environ.get("TEAM_RUN_STANDIN_GATE", "")
gated = os.environ.get("TEAM_RUN_STANDIN_GATE_KEYS", "b-wave")
if gate and key in gated.split(","):
    waiting = time.monotonic() + float(
        os.environ.get("TEAM_RUN_STANDIN_GATE_BOUND", "120")
    )
    while not os.path.exists(gate) and time.monotonic() < waiting:
        time.sleep(0.05)
code = 0
try:
    sys.argv = ["claude"] + sys.argv[1:]
    runpy.run_path({fake!r}, run_name="__main__")
except SystemExit as stopping:
    code = stopping.code or 0
finally:
    if out:
        with open(os.path.join(out, "end-" + key), "w") as handle:
            handle.write(repr(time.time()))
sys.exit(code)
'''


def _run_main(argv: "list[str]") -> "tuple[int, str]":
    from tests.e2e.team_run import main

    out, err = io.StringIO(), io.StringIO()
    try:
        with redirect_stdout(out), redirect_stderr(err):
            code = main(argv)
    finally:
        pass
    return code, out.getvalue() + err.getvalue()


def _write_standin(directory: Path) -> Path:
    script = directory / "team-standin.py"
    script.write_text(
        _STANDIN.format(next=str(NEXT), fake=str(FAKE)), encoding="utf-8"
    )
    wrapper = directory / "claude-sh"
    wrapper.write_text(
        "#!/bin/sh\n"
        'if [ "$1" = "--version" ] || [ "$1" = "-v" ]; then\n'
        '  echo "2.1.333 (claude version, stand-in)"\n'
        "  exit 0\n"
        "fi\n"
        f'exec "{sys.executable}" -B "{script}" "$@"\n',
        encoding="utf-8",
    )
    wrapper.chmod(0o755)
    return wrapper


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    """The full run once, stories only, every session ended cleanly."""
    directory = tmp_path_factory.mktemp("team-world")
    out = directory / "standin-out"
    out.mkdir()
    plan = directory / "plan.json"
    plan.write_text(json.dumps(_GOOD_PLAN), encoding="utf-8")
    wrapper = _write_standin(directory)
    environment = dict(os.environ)
    environment["FAKE_CLAUDE_PLAN"] = str(plan)
    environment["TEAM_RUN_STANDIN_OUT"] = str(out)
    environment["TEAM_RUN_STANDIN_SLEEP"] = "1.5"
    environment["HOME"] = str(directory / "caller-home")
    environment.pop("CLAUDE_CONFIG_DIR", None)
    saved = dict(os.environ)
    os.environ.clear()
    os.environ.update(environment)
    try:
        code, printed = _run_main(
            [
                "story",
                "--dir", str(directory / "run"),
                "--only", "stories",
                "--claude", str(wrapper),
                "--claude-home", str(directory / "claude-home"),
            ]
        )
    finally:
        os.environ.clear()
        os.environ.update(saved)
    return {
        "code": code,
        "printed": printed,
        "dir": directory / "run",
        "out": out,
        "wrapper": wrapper,
        "caller_home": str(directory / "caller-home"),
    }


def test_n_paths(world):
    """3.5 by key, type and exit on every path (RT 2.2): the directory's
    layout, each run directory's record, the two roots, the run's own
    record and the report; the environment's keys from what the stand-in
    wrote."""
    directory = world["dir"]
    assert (directory / "remote" / "gh").is_dir()
    assert (directory / "a" / "project" / ".factory").is_dir()
    assert (directory / "b" / "project" / ".factory").is_dir()
    wave_link = directory / "b-wave" / "project"
    assert wave_link.is_symlink()
    assert wave_link.resolve() == (directory / "b" / "project").resolve()
    # no root is its clone's HOME
    for clone in ("a", "b"):
        assert (directory / clone / "project").resolve() != (directory / clone).resolve()

    for session in ("a", "b"):
        record = json.loads((directory / session / "run.json").read_text())
        assert record["probe"] == "team"
        assert record["tier"] == "cheap"
        assert record["workflow"] == "story"
        assert isinstance(record["budget_usd"], float)
        assert record["claude_version"], record
        assert record["attempts"], session
        assert record["warnings"] == []
    # the wave's record is the full run's: --only stories writes none
    assert not (directory / "b-wave" / "run.json").is_file()

    record = json.loads((directory / "run.json").read_text())
    assert record["leg"] == "team"
    assert record["tier"] == "cheap"
    assert record["claude_version"], record
    assert len(record["attempts"]) == 2, record
    for index, attempt in enumerate(record["attempts"], start=1):
        assert attempt["n"] == index
        assert attempt["clone"] == ("a" if index == 1 else "b")
        assert attempt["session_id"], attempt
        assert attempt["exit_code"] == 0, attempt
        assert attempt["killed"] is False
        assert isinstance(attempt["seconds"], float)
        assert isinstance(attempt["cost_usd"], float)
        assert "agent_starts" in attempt
    assert record["cost_usd"] == pytest.approx(
        sum(one["cost_usd"] for one in record["attempts"]), abs=0.01
    )

    report = json.loads((directory / "attempt-1" / "report.json").read_text())
    assert set(report) >= {"ok", "failed", "checks", "attempts"}
    # no test pins the count of RN.CHECKS (ORDER.md 10.1): the failed list
    # is read by name -- each failed name is a check of the table with a
    # failed, counted result -- and this part's five checks by name
    from tests.e2e import team_run as RN

    for name in report["failed"]:
        assert name in {check for check, _fn in RN.CHECKS}, name
        rows = [row for row in report["checks"] if row["name"] == name]
        assert rows and all(row["ok"] is False and row["counted"] for row in rows), name
    assert report["ok"] is False
    named = [one["name"] for one in report["checks"]]
    for check in ("session_ended", "named_workflow_ran", "tier_applied"):
        assert named.count(check) == 2, named
    assert "runs_overlapped" in named and "no_refused_write" in named
    for check in report["checks"]:
        if check["name"] == "runs_overlapped":
            assert (
                check["ok"] is False
                and check["counted"] is True
                and "not measurable" in check["text"]
            ), check
            break
    else:
        raise AssertionError("runs_overlapped is not in the report")

    # the session environment, key by key (RT 2.2), from the stand-in's own
    # record of it; the absence of the harness's keys is read the same way
    env = json.loads((world["out"] / "env-a.json").read_text())
    parts = env["PATH"].split(os.pathsep)
    assert parts[1].endswith("doubles" + os.sep + "gh"), parts[:2]
    assert env["GH_DOUBLE_STATE"] == str((directory / "remote" / "gh").absolute())
    assert env["GH_DOUBLE_PYTHON"] == sys.executable
    assert env["GIT_CONFIG_GLOBAL"] == "/dev/null"
    assert env["GIT_CONFIG_NOSYSTEM"] == "1"
    for absent in ("TEAM_GIT_LOG", "TEAM_CLOCK_SKEW", "TEAM_REAL_GIT",
                   "PYTHONPATH", "TEAM_HOOK_PYTHON"):
        assert absent not in env, absent
    assert env["HOME"] == world["caller_home"]


def test_n_overlap(world):
    """Both story children started before either ended: the stand-in's
    begin and end stamps overlap."""
    begins, ends = {}, {}
    for session in ("a", "b"):
        begins[session] = float((world["out"] / f"begin-{session}").read_text())
        ends[session] = float((world["out"] / f"end-{session}").read_text())
    assert begins["a"] <= ends["b"], (begins, ends)
    assert begins["b"] <= ends["a"], (begins, ends)


def test_n_limit(tmp_path: Path, monkeypatch):
    """5.2: the limit ends the session, recorded killed, the run exit 1."""
    directory = tmp_path / "limited"
    out = tmp_path / "standin-out-limit"
    out.mkdir()
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps(_GOOD_PLAN), encoding="utf-8")
    wrapper = _write_standin(tmp_path)
    monkeypatch.setenv("FAKE_CLAUDE_PLAN", str(plan))
    monkeypatch.setenv("TEAM_RUN_STANDIN_OUT", str(out))
    monkeypatch.setenv("TEAM_RUN_STANDIN_SLEEP", "30")
    monkeypatch.setenv("HOME", str(tmp_path / "caller-home"))
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)
    code, _printed = _run_main(
        [
            "story",
            "--dir", str(directory),
            "--only", "stories",
            "--timeout", "0.06",
            "--claude", str(wrapper),
            "--claude-home", str(tmp_path / "claude-home"),
        ]
    )
    assert code == 1
    report = json.loads((directory / "attempt-1" / "report.json").read_text())
    assert report["ok"] is False
    record = json.loads((directory / "run.json").read_text())
    for attempt in record["attempts"]:
        assert attempt["killed"] is True, attempt


# --------------------------------------------------------------------------
# The refusals: exit 2, one line each on standard error, in order.


def _refuses(argv: "list[str]", standin: Path) -> "tuple[int, str]":
    saved = dict(os.environ)
    os.environ.clear()
    os.environ.update({k: v for k, v in saved.items() if not k.startswith("TEAM_RUN_")})
    os.environ.pop("FAKE_CLAUDE_PLAN", None)
    line = ["story", *argv]
    if "--claude" not in argv:
        line += ["--claude", str(standin)]
    if "--claude-home" not in argv:
        # every play of the run's entry carries a scratch home, also a call
        # meant to be refused first (ORCH-417/420; WR-proof-team-2-C2-2)
        line += ["--claude-home", str(standin.parent / "refusals-home")]
    try:
        return _run_main(line)
    finally:
        os.environ.clear()
        os.environ.update(saved)


def test_n_refusals(tmp_path: Path, monkeypatch):
    """A row a refusal, in the order of RT 2.2: unknown --only, the
    directory, the work tree, the version, the floor, build drift, the
    workflows, the sandbox and the plugin's validation."""
    from tests.e2e import run as RU
    from tests.e2e import team_run as RN

    empty = tmp_path / "empty"
    empty.mkdir()
    standin = _write_standin(tmp_path)
    good_claude = tmp_path / "good-version.sh"
    good_claude.write_text('#!/bin/sh\necho "claude version 9.9.9 (any)"\n')
    good_claude.chmod(0o755)
    old_claude = tmp_path / "old-version.sh"
    old_claude.write_text('#!/bin/sh\necho "claude version 1.2.3 (any)"\n')
    old_claude.chmod(0o755)

    code, printed = _refuses(["--dir", str(empty), "--only", "everything"], standin)
    assert code == 2 and "unknown --only" in printed, printed

    # a first word other than story: the leg's argv, misdirected
    code, printed = _run_main(["team", "--dir", str(empty), "--claude", str(standin),
                               "--claude-home", str(empty / "home")])
    assert code == 2 and "story" in printed, printed

    # an unknown tier books nothing: the roster's two tiers are named
    code, printed = _refuses(["--dir", str(empty), "--tier", "chaep"], standin)
    assert code == 2 and "unknown --tier" in printed and "roster" in printed, printed

    # a timeout at or below zero is no limit
    for bad in ("0", "-1"):
        code, printed = _refuses(["--dir", str(empty), "--timeout", bad], standin)
        assert code == 2 and "--timeout" in printed, printed

    # a --dir that is a file
    code, printed = _refuses(["--dir", str(good_claude)], standin)
    assert code == 2 and "not a directory" in printed, printed

    held = tmp_path / "held"
    held.mkdir()
    (held / "something").write_text("x", encoding="utf-8")
    code, printed = _refuses(["--dir", str(held)], standin)
    assert code == 2 and "holds something" in printed, printed

    # a work tree of the test's own: the checkout itself need not be one (a
    # hosted floor leg downloads an archive with no .git, and so does a
    # release), and a refusal that did not hold must never make a run
    # directory inside the tree
    work_tree = tmp_path / "a-work-tree"
    subprocess.run(["git", "init", "-q", str(work_tree)], check=True,
                   capture_output=True, text=True)
    inside = work_tree / "a-run"
    code, printed = _refuses(["--dir", str(inside)], standin)
    assert code == 2 and "git work tree" in printed, printed
    assert not inside.exists(), "the refused run made its directory"

    no_version = tmp_path / "no-version.sh"
    no_version.write_text('#!/bin/sh\necho "nothing to see"\n')
    no_version.chmod(0o755)
    code, printed = _refuses(
        ["--dir", str(empty), "--claude", str(no_version)], standin
    )
    assert code == 2 and "printed no version" in printed, printed

    code, printed = _refuses(["--dir", str(empty), "--claude", str(old_claude)], standin)
    assert code == 2 and "below the roster's min_claude_code" in printed, printed

    saved_drift = RU.build_drift
    RU.build_drift = lambda: "a file drifted"
    try:
        code, printed = _refuses(
            ["--dir", str(empty), "--claude", str(good_claude)], standin
        )
        assert code == 2 and "drift: a file drifted" in printed, printed
    finally:
        RU.build_drift = lambda: ""
    try:
        # the wave workflow is a row of the full run: its refusal is
        # arranged on a plugin source of the test's own, and asserts
        # nothing about what the tree holds. Beside it the positive row,
        # on the real tree: with wave.js standing the full form is not
        # refused for the wave workflow -- it goes on to its next row,
        # the make, stubbed here so the row is named and no team is made.
        def past_the_workflows(directory):
            from tests.team.harness import HarnessError

            raise HarnessError(
                "past_the_workflows", "the make is the row after the workflows"
            )

        saved_source = RU.plugin_source
        bare_source = tmp_path / "plugin-source-no-wave"
        (bare_source / "workflows").mkdir(parents=True, exist_ok=True)
        (bare_source / "workflows" / "story.js").write_text(
            "// stand-in\n", encoding="utf-8"
        )
        try:
            RU.plugin_source = lambda: bare_source
            code, printed = _refuses(
                ["--dir", str(empty), "--claude", str(good_claude)], standin
            )
            assert code == 2 and "workflows/wave.js" in printed, printed
            RU.plugin_source = saved_source
            with monkeypatch.context() as layer:
                layer.setattr(RN, "_make_team", past_the_workflows)
                code, printed = _run_main(
                    [
                        "story",
                        "--dir", str(tmp_path / "past-the-workflows"),
                        "--claude-home", str(tmp_path / "past-the-workflows" / "home"),
                        "--claude", str(good_claude),
                    ]
                )
            assert code == 2 and "make_team: past_the_workflows" in printed, printed
        finally:
            RU.plugin_source = saved_source
    finally:
        RU.build_drift = saved_drift

    # the late rows, once the team is made: the sandbox and the validation
    saved_sandbox = RU.process_sandboxed
    RU.process_sandboxed = lambda run_dir: "sandbox: probe"
    try:
        code, printed = _run_main(
            [
                "story",
                "--dir", str(tmp_path / "sandboxed"),
                "--claude-home", str(tmp_path / "sandboxed" / "home"),
                "--only", "stories",
                "--claude", str(good_claude),
            ]
        )
        assert code == 2 and "sandbox: probe" in printed, printed
    finally:
        RU.process_sandboxed = saved_sandbox

    def refusing_team(directory):
        from tests.team.harness import make_team

        team = make_team(
            directory,
            project=_two_stories_partial(),
            team=True,
            root_name="project",
        )
        form = directory / "a" / "project" / ".factory" / "factory.toml"
        form.write_text("[delivery]\nmode = 99\n", encoding="utf-8")
        return team

    monkeypatch.setattr(RN, "_make_team", refusing_team)
    code, printed = _run_main(
        [
            "story",
            "--dir", str(tmp_path / "refused-project"),
            "--claude-home", str(tmp_path / "refused-project" / "home"),
            "--only", "stories",
            "--claude", str(good_claude),
        ]
    )
    assert code == 2 and "the plugin refuses the loaded project" in printed, printed

    # make_team's own refusal reaches the line with its code
    from tests.e2e.fixtures.load import LoadFailed, LoadRefused
    from tests.team.harness import HarnessError

    def bad_root_team(directory):
        raise HarnessError("bad_root", "the root wandered")

    monkeypatch.setattr(RN, "_make_team", bad_root_team)
    code, printed = _run_main(
        [
            "story",
            "--dir", str(tmp_path / "bad-root"),
            "--claude-home", str(tmp_path / "bad-root" / "home"),
            "--only", "stories",
            "--claude", str(good_claude),
        ]
    )
    assert code == 2 and "bad_root" in printed, printed

    # the overlay that does not load: the line carries the code
    class OverlayRefused(LoadRefused):
        code = "overlay_refused"

    def unloaded(directory):
        raise OverlayRefused("the overlay does not load")

    monkeypatch.setattr(RN, "_make_team", unloaded)
    code, printed = _run_main(
        [
            "story",
            "--dir", str(tmp_path / "unloaded"),
            "--claude-home", str(tmp_path / "unloaded" / "home"),
            "--only", "stories",
            "--claude", str(good_claude),
        ]
    )
    assert code == 2 and "make_team: overlay_refused:" in printed, printed
    assert "the overlay does not load" in printed, printed

    # a LoadFailed of the project's build, named the same way
    def broken_build(directory):
        raise LoadFailed("init", "the project is draft, not ready")

    monkeypatch.setattr(RN, "_make_team", broken_build)
    code, printed = _run_main(
        [
            "story",
            "--dir", str(tmp_path / "broken-build"),
            "--claude-home", str(tmp_path / "broken-build" / "home"),
            "--only", "stories",
            "--claude", str(good_claude),
        ]
    )
    assert code == 2 and "the project is draft" in printed, printed


def _two_stories_partial():
    from functools import partial

    return partial(W.two_stories, root_name="project")


def test_n_blind(tmp_path: Path, monkeypatch):
    """5.1: a session with no result and a claim never added are failed,
    counted, "not measurable: ..." -- around each check, nowhere else. A
    status the driver cannot read, a status call that times out, an event
    log missing or holding a line that is no JSON, and a per-session check
    that raises: one row a cause, each isolated."""
    from types import SimpleNamespace

    from tests.e2e import team_run as RN
    from tests.e2e.probe import Evidence

    def blind_run():
        run = RN.Run(directory=tmp_path, tier="cheap")
        for session in ("a", "b"):
            run.sessions[session] = Evidence(
                run_dir=tmp_path / session, project=tmp_path, plugin=tmp_path,
                tier="cheap",
            )
        return run

    run = blind_run()
    results = RN._run_checks(run)
    named = {}
    for result in results:
        named.setdefault(result.name, []).append(result)
    for check in ("session_ended", "named_workflow_ran", "tier_applied"):
        for result in named[check]:
            assert result.ok is False and result.counted is True, result
            assert "not measurable" in result.text, result
    for result in named["runs_overlapped"]:
        assert result.ok is False and "not measurable" in result.text, result
    # no_refused_write cannot read a status of either clone: not
    # measurable, failed, counted -- never a quiet pass
    refused = named["no_refused_write"]
    assert refused and all(
        r.ok is False and r.counted is True and "not measurable" in r.text
        for r in refused
    ), refused

    # ---- no_refused_write, one row a cause ------------------------------
    # a status both clones answered well, but no event log at all
    run = blind_run()
    run.statuses["a"] = {"problems": []}
    run.statuses["b"] = {"problems": []}
    results = RN._check_no_refused_write(run)
    assert results and all(
        one.ok is False and one.counted is True and "not measurable" in one.text
        for one in results
    ), results
    assert all("no event log" in one.text for one in results), results

    # a planted log holding a line that is no JSON
    run = blind_run()
    _plant_events(tmp_path)
    log = (
        tmp_path / "a" / "project" / ".factory" / "local" / "events"
        / "session.jsonl"
    )
    log.write_text(log.read_text() + "not json at all\n", encoding="utf-8")
    results = RN._check_no_refused_write(run)
    assert results and all(one.ok is False and one.counted for one in results), results
    assert any("not JSON" in one.text for one in results), results

    # a status of {}: no problems list is no reading, though the log is
    # good -- planted anew, so this row is isolated from the non-JSON row
    # before it
    run = blind_run()
    _plant_events(tmp_path)
    run.statuses["a"] = {}
    run.statuses["b"] = {"problems": []}
    results = RN._check_no_refused_write(run)
    assert any(
        one.ok is False and one.counted and "no problems list" in one.text
        for one in results
    ), results

    # the status call times out inside _status: the answer is {}, and the
    # report is written all the same (5.1)
    def blowing(*args, **kwargs):
        raise subprocess.TimeoutExpired(cmd="vsdd", timeout=300)

    with monkeypatch.context() as layer:
        layer.setattr(RN.subprocess, "run", blowing)
        assert RN._status(tmp_path / "s") == {}
        # the record's own version call is no real claude: '/bin/false' is
        # the binary the record asks, were this layer's patch not there
        finished = RN._finish(
            SimpleNamespace(claude="/bin/false", tier="cheap"), blind_run(), None
        )
    assert finished == 1
    report = json.loads((tmp_path / "attempt-1" / "report.json").read_text())
    assert "no_refused_write" in report["failed"], report["failed"]

    # ---- the catch around a per-session check ---------------------------
    # one session's evidence makes the probe's own check raise: that
    # session's row is failed, counted, "not measurable: ...", and the
    # other session's row stands
    import tests.e2e.probe as probe_module

    real_check = probe_module.check_session_ended

    def one_sided(evidence):
        if evidence.run_dir.name == "a":
            raise RuntimeError("the evidence blew up")
        return real_check(evidence)

    monkeypatch.setattr(probe_module, "check_session_ended", one_sided)
    results = RN._run_checks(blind_run())
    ended = [one for one in results if one.name == "session_ended"]
    blown = [one for one in ended if "RuntimeError" in one.text]
    standing = [one for one in ended if "RuntimeError" not in one.text]
    assert len(blown) == 1 and blown[0].ok is False and blown[0].counted is True, ended
    assert "not measurable" in blown[0].text, blown
    assert len(standing) == 1, ended

    # a check that raises is caught, failed, counted, the fault's repr
    def raising(_run):
        raise RuntimeError("the check exploded")

    monkeypatch.setattr(RN, "CHECKS", (*RN.CHECKS, ("raising", raising)))
    results = RN._run_checks(run)
    blown = [one for one in results if one.name == "raising"]
    assert blown and blown[0].ok is False and blown[0].counted is True, blown
    assert "RuntimeError" in blown[0].text and "exploded" in blown[0].text, blown


# --------------------------------------------------------------------------
# The kept directory, the wave's order, the parent's kill points and the
# pairing of the claim history -- each through the stand-in, never a real
# session (the launch notes' rule).


def _wait_for(path: Path, bound: float = 120.0) -> bool:
    """Whether ``path`` appeared within ``bound`` seconds: a wait on the
    event, never a sleep read at a moment."""
    end = time.monotonic() + bound
    while time.monotonic() < end:
        if path.exists():
            return True
        time.sleep(0.2)
    return False


def _standin_source(tmp_path: Path) -> Path:
    """A stand-in plugin source: the two workflow files the run's refusal
    asks for, and a ``bin/vsdd`` that validates and answers status."""
    source = tmp_path / "plugin-source"
    (source / "workflows").mkdir(parents=True, exist_ok=True)
    (source / "workflows" / "story.js").write_text("// stand-in\n", encoding="utf-8")
    (source / "workflows" / "wave.js").write_text("// stand-in\n", encoding="utf-8")
    (source / "bin").mkdir(parents=True, exist_ok=True)
    (source / "bin" / "vsdd").write_text(
        "#!/bin/sh\n"
        'case "$*" in\n'
        "  *validate*) exit 0 ;;\n"
        "  *' status '*) echo '{\"ok\": true, \"problems\": []}' ;;\n"
        "  *) echo '{}' ;;\n"
        "esac\n",
        encoding="utf-8",
    )
    (source / "bin" / "vsdd").chmod(0o755)
    return source


def _plant_events(directory: Path) -> None:
    """One innocuous event line per clone: the record the stand-in session
    does not write, and the D8 check reads directly."""
    for clone in ("a", "b"):
        log = (
            directory / clone / "project" / ".factory" / "local" / "events"
            / "session.jsonl"
        )
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text(
            json.dumps({"note": "the stand-in session wrote no events"}) + "\n",
            encoding="utf-8",
        )


def _plant_history(bare: Path, scratch: Path, events, holders: "dict | None" = None) -> str:
    """One commit per ``(story, present)`` of ``events`` on the bare's
    state branch, oldest first, by plumbing: the claim history the overlap
    check reads. ``holders`` maps a story to the clone record id of the
    session that runs it, spelled the claims code's way -- a claim's
    ``holder`` is a record with a ``clone`` (WR-proof-team-2-r2-C1-3); a
    history planted without it carries the plain ``"plant"`` word. No push
    and no hook of the team's -- the refspec is written by update-ref, and
    nothing else of the tree changes."""
    env = dict(W.bare_env(bare))
    scratch.mkdir(parents=True, exist_ok=True)
    env["GIT_INDEX_FILE"] = str(scratch / "index")
    # a bare repository's core.bare refuses update-index: the index is
    # built against this scratch work tree, never against anyone's clone
    env["GIT_WORK_TREE"] = str(scratch)
    for key, value in (
        ("GIT_AUTHOR_NAME", "C"),
        ("GIT_AUTHOR_EMAIL", "c@example.invalid"),
        ("GIT_COMMITTER_NAME", "C"),
        ("GIT_COMMITTER_EMAIL", "c@example.invalid"),
    ):
        env[key] = value

    def git(*argv: str, text: str = "") -> str:
        done = subprocess.run(
            ["git", f"--git-dir={bare}", *argv],
            cwd=str(scratch),
            env=env,
            input=text,
            capture_output=True,
            text=True,
        )
        assert done.returncode == 0, (argv, done.stderr)
        return done.stdout.strip()

    head = ""
    probe = subprocess.run(
        ["git", "-C", str(bare), "rev-parse", "--verify", "--quiet",
         f"refs/heads/{W.F}"],
        capture_output=True,
        text=True,
    )
    if probe.returncode == 0:
        head = probe.stdout.strip()
    if head:
        git("read-tree", W.F)
    else:
        git("read-tree", "--empty")
    for story, present in events:
        path = f"cycles/c-1/claims/story.{story}.json"
        if present:
            taken = (holders or {}).get(story)
            body = json.dumps(
                {"story": story,
                 "holder": {"clone": taken} if taken else "plant"}
            )
            blob = git("hash-object", "-w", "--stdin", text=body)
            git("update-index", "--add", "--cacheinfo", f"100644,{blob},{path}")
        else:
            git("update-index", "--force-remove", path)
        tree = git("write-tree")
        message = f"plant: {story} claimed" if present else f"plant: {story} released"
        argv = ["commit-tree", tree, "-m", message]
        if head:
            argv += ["-p", head]
        head = git(*argv)
    git("update-ref", f"refs/heads/{W.F}", head)
    return head


def _plant_delivery(directory: Path, holders: dict) -> None:
    """The delivered end state part 2's checks measure, built the way the
    run builds it (WR-proof-team-2-9, WR-proof-team-2-4): each story's
    behaviour committed on a branch of its own off the integration head,
    the branch opened as a pull request on the double and merged by the
    double's own merge handler (a real merge commit of the bare), the
    closures carrying that merge sha and the adoption's by-tool
    ``merged_by`` (the person and the clone record id of the clone that
    merged: the top's adoption names its own merger,
    widen-proof-team-2-r3-K1e), the wave closure closed. Plumbing and the
    double: no push, no hook, no session."""
    from tests.doubles.gh import control

    from tests.doubles.gh import gh_double

    bare = directory / "remote" / "bare.git"
    store = directory / "remote" / "gh"
    scratch = directory.parent / "plant-scratch"
    scratch.mkdir(parents=True, exist_ok=True)
    env = dict(W.bare_env(bare))
    env["GIT_INDEX_FILE"] = str(scratch / "index")
    env["GIT_WORK_TREE"] = str(scratch)
    for key, value in (
        ("GIT_AUTHOR_NAME", "C"),
        ("GIT_AUTHOR_EMAIL", "c@example.invalid"),
        ("GIT_COMMITTER_NAME", "C"),
        ("GIT_COMMITTER_EMAIL", "c@example.invalid"),
    ):
        env[key] = value

    def git(*argv: str, text: str = "") -> str:
        done = subprocess.run(
            ["git", f"--git-dir={bare}", *argv],
            cwd=str(scratch), env=env, input=text, capture_output=True, text=True,
        )
        assert done.returncode == 0, (argv, done.stderr)
        return done.stdout.strip()

    def blob(text: str) -> str:
        return git("hash-object", "-w", "--stdin", text=text)

    integration = _integration_of_directory(directory)

    # the kept copy's store still points its repo at the world's bare;
    # retarget it so the double's create and merge act on this bare
    gh_double.update_state(Path(store),
                           lambda s: {**s, "repo": str(bare), "pulls": [],
                                      "next_number": 1})

    def gh(*argv: str) -> None:
        gh_env = {k: v for k, v in env.items()
                  if k not in ("GIT_INDEX_FILE", "GIT_WORK_TREE", "GIT_DIR")}
        done = subprocess.run(
            [str(DD / "gh"), *argv],
            env={**gh_env, "GH_DOUBLE_STATE": str(store),
                 "GH_DOUBLE_PYTHON": sys.executable},
            capture_output=True, text=True,
        )
        assert done.returncode == 0, (argv, done.stderr[-800:])

    # each story's behaviour committed on a branch of its own, opened as a
    # pull request on the double, and merged by the double's own handler
    stories = (
        ("S-1.01", "tally/stats.py", _PLANT_STATS, None),
        ("S-1.02", "tally/spread.py", None, _PLANT_SPREAD),
    )
    for story, path, stats, spread in stories:
        head = git("rev-parse", f"refs/heads/{integration}").strip()
        branch = f"story/{story}"
        git("read-tree", head)
        shown = subprocess.run(
            ["git", f"--git-dir={bare}", "show", f"{head}:{path}"],
            cwd=str(scratch), env=env, capture_output=True, text=True,
        )
        existing = shown.stdout if shown.returncode == 0 else ""
        if path.endswith("stats.py"):
            body = existing if "def median" in existing else existing + "\n\n" + stats
        else:
            body = spread
        mark = blob(body)
        git("update-index", "--add", "--cacheinfo", f"100644,{mark},{path}")
        tree = git("write-tree")
        commit = git("commit-tree", tree, "-p", head,
                     "-m", f"plant: {story}'s behaviour")
        git("update-ref", f"refs/heads/{branch}", commit)
        gh("pr", "create", "--head", branch, "--base", integration,
           "--title", story, "--body", "")
        state = control.read(store)
        number = len(state.get("pulls") or [])
        gh("pr", "merge", str(number), "--merge")

    # the double's own record holds what it merged: one pull a story, MERGED
    state = control.read(store)
    pulls = state.get("pulls") or []
    by_branch = {str(one.get("branch", "")): one for one in pulls}
    merged = {}
    for story, _path, _stats, _spread in stories:
        pull = by_branch[f"story/{story}"]
        assert str(pull.get("state", "")).upper() == "MERGED", pull
        merged[story] = str(pull.get("merged", ""))

    # the closures: the adoption's own answer at the merge sha -- merged_by
    # with its person, the record id of the clone that merged, how gates
    def mutate(ref: str, *records: "tuple[str, str]") -> str:
        if subprocess.run(["git", "--git-dir=" + str(bare), "rev-parse", "--verify",
                           "--quiet", ref], capture_output=True, text=True).returncode == 0:
            git("read-tree", ref)
        else:
            git("read-tree", "--empty")
        for path, content in records:
            mark = blob(content)
            git("update-index", "--add", "--cacheinfo", f"100644,{mark},{path}")
        tree = git("write-tree")
        argv = ["commit-tree", tree, "-m", "plant: the delivered end state"]
        head = subprocess.run(
            ["git", "--git-dir=" + str(bare), "rev-parse", "--verify", "--quiet", ref],
            capture_output=True, text=True,
        ).stdout.strip()
        if head:
            argv += ["-p", head]
        head = git(*argv)
        git("update-ref", ref, head)
        return head

    records = []
    ran = {"S-1.01": "a", "S-1.02": "b"}
    for story in ("S-1.01", "S-1.02"):
        session = ran[story]
        records.append((
            f"cycles/c-1/units/story.{story}.json",
            json.dumps({
                "schema": 1, "workflow": "story", "subject": story, "cycle": "c-1",
                "state": "closed", "stages": {},
                "delivery": {
                    "merged_sha": merged[story],
                    "merged_by": {"person": f"plant: the clone {session}",
                                  "clone": holders[session], "how": "gates"},
                    "landed": [merged[story]],
                    "run": "r-plant",
                },
            }),
        ))
    records.append((
        "cycles/c-1/units/wave.W-01.json",
        json.dumps({
            "schema": 1, "workflow": "wave", "subject": "W-01", "cycle": "c-1",
            "state": "closed", "stages": {},
        }),
    ))
    mutate(f"refs/heads/{W.F}", *records)


def _integration_of_directory(directory: Path) -> str:
    """The integration branch's one home, read the way the run reads it:
    the sample project's own configuration (RN._integration_of)."""
    from tests.e2e import team_run as RN

    return RN._integration_of(types.SimpleNamespace())


_PLANT_STATS = (
    "def median(values):\n"
    "    items = sorted(values)\n"
    "    if not items:\n"
    "        raise ValueError('median() requires at least one value')\n"
    "    count = len(items)\n"
    "    middle = count // 2\n"
    "    if count % 2:\n"
    "        return items[middle]\n"
    "    return (items[middle - 1] + items[middle]) / 2\n"
)

_PLANT_SPREAD = (
    "def value_range(values):\n"
    "    items = list(values)\n"
    "    if not items:\n"
    "        raise ValueError('value_range() requires at least one value')\n"
    "    return max(items) - min(items)\n"
)


def test_n_assert_only(world, tmp_path: Path):
    """``--assert-only`` judges a kept directory the way the run judged it
    (plan 5.2; RT 3.3): the failed names of the run's own report, read by
    name, and a green answer once the claim history the overlap check
    reads is planted. The judgement runs on a copy of the world's
    directory: the world stays what the run made, for the tests that read
    it before this one."""
    import shutil

    directory = world["dir"]
    run_report = json.loads((directory / "attempt-1" / "report.json").read_text())
    kept = tmp_path / "kept"
    shutil.copytree(directory, kept, symlinks=True)
    code, printed = _run_main(
        ["story", "--dir", str(kept), "--assert-only", "--claude",
         str(world["wrapper"]), "--claude-home", str(tmp_path / "home")]
    )
    assert code == 1, printed
    kept_report = json.loads((kept / "attempt-1" / "report.json").read_text())
    record = json.loads((kept / "run.json").read_text())
    assert record["leg"] == "team"
    # only the directories that hold an attempt, and only the stories ran
    assert [one["clone"] for one in record["attempts"]] == ["a", "b"], record
    # the same failed names as the run that kept the directory, compared by
    # name -- the two reports of the two calls, never one with itself
    assert sorted(kept_report["failed"]) == sorted(run_report["failed"]), (
        kept_report["failed"], run_report["failed"]
    )
    for name in kept_report["failed"]:
        rows = [row for row in kept_report["checks"] if row["name"] == name]
        assert rows and all(row["ok"] is False for row in rows), name
    # the overlap check is measurable here, failed: no claim was ever made
    overlap = [r for r in kept_report["checks"] if r["name"] == "runs_overlapped"]
    assert overlap and all("not measurable" in r["text"] for r in overlap)

    # a planted claim history -- each holder the claims code's record of
    # the clone whose session runs the story -- and the kept directory
    # answers green
    from tests.e2e import team_run as RN

    holders = {clone: RN._clone_identity(RN.Run(directory=kept, tier="cheap"),
                                         clone)
               for clone in ("a", "b")}
    assert all(holders.values()), holders
    _plant_events(kept)
    _plant_history(
        kept / "remote" / "bare.git", tmp_path,
        [("S-1.01", True), ("S-1.02", True), ("S-1.02", False), ("S-1.01", False)],
        holders={"S-1.01": holders["a"], "S-1.02": holders["b"]},
    )
    _plant_delivery(kept, holders)
    code, printed = _run_main(
        ["story", "--dir", str(kept), "--assert-only", "--claude",
         str(world["wrapper"]), "--claude-home", str(tmp_path / "home")]
    )
    green = json.loads((kept / "attempt-1" / "report.json").read_text())
    # ONE ARM (the tree holds origin-proof): the kept directory answers
    # green whole -- the world's own run stored the origin verdicts its
    # real reference judged, the merged_by tie measures, the holders
    # planted the claims code's way (WR-proof-team-2-r2-C1-3).
    assert code == 0, printed
    assert green["failed"] == [], green


def test_n_refuses_the_default_claude(tmp_path: Path, monkeypatch):
    """ORCH-490: under a test (PYTEST_CURRENT_TEST set), the entry point
    refuses a call that names no ``--claude`` -- exit 2, the remedy named
    -- before the default claude of the PATH is asked for anything: a
    ``claude`` first on the PATH is never played, its ``--version``
    included. The same call outside a test run reaches ``--assert-only``,
    which starts no session and reads no claude version without
    ``--claude``: the record's ``claude_version`` is empty."""
    played = tmp_path / "played.log"
    standin = tmp_path / "bin" / "claude"
    standin.parent.mkdir()
    standin.write_text(
        "#!/bin/sh\n"
        f'echo "$@" >> {json.dumps(str(played))}\n'
        'echo "2.1.333 (claude version, stand-in)"\n'
        "exit 0\n",
        encoding="utf-8",
    )
    standin.chmod(0o755)
    monkeypatch.setenv(
        "PATH", f"{standin.parent}{os.pathsep}{os.environ.get('PATH', '')}"
    )

    code, printed = _run_main(
        ["story", "--dir", str(tmp_path / "kept"), "--assert-only"]
    )
    assert code == 2, printed
    assert "the default claude is not played under a test" in printed, printed
    assert not played.exists(), printed

    # the same call outside a test run: --assert-only reads no claude
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    code, printed = _run_main(
        ["story", "--dir", str(tmp_path / "kept-2"), "--assert-only"]
    )
    assert code == 1, printed  # the kept directory holds nothing to judge
    record = json.loads((tmp_path / "kept-2" / "run.json").read_text())
    assert record["claude_version"] == "", (record, printed)
    assert not played.exists(), printed


def test_n_wave_order(tmp_path: Path, monkeypatch):
    """D2: the wave session starts when both story sessions have ended --
    the full form, the stand-in's wave.js, the wave's begin stamp not
    before either story's end stamp."""
    from tests.e2e import run as RU

    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps(_GOOD_PLAN), encoding="utf-8")
    wrapper = _write_standin(tmp_path)
    (tmp_path / "standin-out").mkdir()
    monkeypatch.setattr(RU, "plugin_source", lambda: _standin_source(tmp_path))
    monkeypatch.setenv("FAKE_CLAUDE_PLAN", str(plan))
    monkeypatch.setenv("TEAM_RUN_STANDIN_OUT", str(tmp_path / "standin-out"))
    monkeypatch.setenv("TEAM_RUN_STANDIN_SLEEP", "1.0")
    monkeypatch.setenv("HOME", str(tmp_path / "caller-home"))
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)
    code, printed = _run_main(
        [
            "story",
            "--dir", str(tmp_path / "run"),
            "--claude", str(wrapper),
            "--claude-home", str(tmp_path / "claude-home"),
        ]
    )
    # the claim checks cannot measure a run no claim was made in: exit 1
    assert code == 1, printed
    out = tmp_path / "standin-out"
    begins = {s: float((out / f"begin-{s}").read_text()) for s in ("a", "b", "b-wave")}
    ends = {s: float((out / f"end-{s}").read_text()) for s in ("a", "b", "b-wave")}
    assert begins["b-wave"] >= max(ends["a"], ends["b"]), (begins, ends)


def test_n_exit_zero(tmp_path: Path, monkeypatch):
    """The exit-0 path of 3.5: the full form, the roster tier's booking in
    every run record, and the overlap proved by a claim history planted
    while the wave session ran. Named for the exit-0 answer it walks; on
    this tree the planted run answers 1 -- the one counted debt of the
    run is the origin verdict (its launch record owes, the finding the
    report of WR-proof-team-2-r2-C1-3 carried), asserted below, and the
    run reads green whole once origin-proof's verdict stands."""
    from tests.e2e import run as RU

    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps(_GOOD_PLAN), encoding="utf-8")
    wrapper = _write_standin(tmp_path)
    (tmp_path / "standin-out").mkdir()
    monkeypatch.setattr(RU, "plugin_source", lambda: _standin_source(tmp_path))
    plan.write_text(json.dumps(_ROSTER_PLAN), encoding="utf-8")
    monkeypatch.setenv("FAKE_CLAUDE_PLAN", str(plan))
    monkeypatch.setenv("TEAM_RUN_STANDIN_OUT", str(tmp_path / "standin-out"))
    monkeypatch.setenv("TEAM_RUN_STANDIN_SLEEP", "1.0")
    # the wave session waits at the gate, with a bound, while the history
    # is planted: a bound, never a sleep raced against (E12)
    gate = tmp_path / "claims-planted"
    monkeypatch.setenv("TEAM_RUN_STANDIN_GATE", str(gate))
    monkeypatch.setenv("HOME", str(tmp_path / "caller-home"))
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)
    directory = tmp_path / "run"
    argv = [
        "story",
        "--dir", str(directory),
        "--tier", "roster",
        "--claude", str(wrapper),
        "--claude-home", str(tmp_path / "claude-home"),
    ]
    box: dict = {}

    def drive():
        box["answer"] = _run_main(argv)

    worker = threading.Thread(target=drive, daemon=True)
    worker.start()
    assert _wait_for(directory / "b-wave" / "attempt-1"), "the wave never started"
    # the wave session runs now: the claims the sessions' surveys would
    # have taken, added and removed the way overlapping runs leave them
    _plant_events(directory)
    from tests.e2e import team_run as RN

    holders = {clone: RN._clone_identity(RN.Run(directory=directory, tier="cheap"),
                                         clone)
               for clone in ("a", "b")}
    assert all(holders.values()), holders
    _plant_history(
        directory / "remote" / "bare.git", tmp_path,
        [("S-1.01", True), ("S-1.02", True), ("S-1.02", False), ("S-1.01", False)],
        holders={"S-1.01": holders["a"], "S-1.02": holders["b"]},
    )
    _plant_delivery(directory, holders)
    gate.write_text("go", encoding="utf-8")
    worker.join(timeout=300.0)
    code, printed = box["answer"]
    # the run's own answer is pinned at the report read below: the one
    # counted debt row of this tree while the origin verdict is owed
    # (WR-proof-team-2-5), green whole once it stands
    for session in ("a", "b", "b-wave"):
        record = json.loads((directory / session / "run.json").read_text())
        assert record["tier"] == "roster", record
        assert record["budget_usd"] == 30.0, record
        assert record["timeout_minutes"] == 120.0, record
    record = json.loads((directory / "run.json").read_text())
    assert record["leg"] == "team" and record["tier"] == "roster"
    assert len(record["attempts"]) == 3, record
    report = json.loads((directory / "attempt-1" / "report.json").read_text())
    # ONE ARM (the tree holds origin-proof): the planted run fails counted
    # with its reason asserted -- the stand-in sessions' records hold no
    # launch record of the manifest, so the product's origin verdict is
    # failed, `manifest_missing`, one counted row a session, and no other
    # check fails; the merged_by tie measures, the holders planted the
    # claims code's way (WR-proof-team-2-r2-C1-3).
    assert code == 1, printed
    assert sorted(report["failed"]) == ["origin_driver"], report
    od_rows = [r for r in report["checks"] if r["name"] == "origin_driver"]
    assert od_rows and all(r["counted"] and not r["ok"] for r in od_rows), od_rows
    assert all("manifest_missing" in r["text"] for r in od_rows), od_rows
    assert {r["text"].split(":")[0] for r in od_rows} == {"a", "b", "b-wave"}, od_rows


def test_n_parent_limit(tmp_path: Path, monkeypatch):
    """5.2: the parent's own limit ends a child by its pid -- recorded
    killed, the report written, exit 1."""
    from tests.e2e import team_run as RN

    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps(_GOOD_PLAN), encoding="utf-8")
    wrapper = _write_standin(tmp_path)
    (tmp_path / "standin-out").mkdir()
    monkeypatch.setenv("FAKE_CLAUDE_PLAN", str(plan))
    monkeypatch.setenv("TEAM_RUN_STANDIN_OUT", str(tmp_path / "standin-out"))
    monkeypatch.setenv("TEAM_RUN_STANDIN_SLEEP", "30")
    monkeypatch.setenv("HOME", str(tmp_path / "caller-home"))
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)
    # the child's own limit is 3.6 s; the parent's wait is that plus the
    # slack, so a slack below the child's life reaches the parent's path
    monkeypatch.setattr(RN, "_CHILD_SLACK", -3.0)
    # the limit ends the child: when _terminate returns, the child is
    # reaped, not merely marked
    ended = []
    real_terminate = RN._terminate

    def spying(process):
        real_terminate(process)
        ended.append(process.poll())

    monkeypatch.setattr(RN, "_terminate", spying)
    code, printed = _run_main(
        [
            "story",
            "--dir", str(tmp_path / "run"),
            "--only", "stories",
            "--timeout", "0.06",
            "--claude", str(wrapper),
            "--claude-home", str(tmp_path / "claude-home"),
        ]
    )
    assert code == 1, printed
    assert ended and all(one is not None for one in ended), ended
    record = json.loads((tmp_path / "run" / "run.json").read_text())
    for attempt in record["attempts"]:
        assert attempt["killed"] is True, attempt

    # each child's limit is counted from its own start (5.2): A is slow and
    # is ended at the limit; B runs past its own deadline and is ended
    # killed at it -- not left to end on its own one limit after A's wait
    # returned. Both stand-ins wait at gates the test never writes, so
    # neither ends on its own: the row holds by B's kill, and by value --
    # the timeout of B's first wait holds no more than what was left of
    # B's own deadline once A's share was spent, never the bare limit
    # counted from A's return (E12: no time bound in disguise).
    directory = tmp_path / "own-deadline"
    (tmp_path / "standin-out-deadline").mkdir(exist_ok=True)
    monkeypatch.setenv("TEAM_RUN_STANDIN_OUT", str(tmp_path / "standin-out-deadline"))
    monkeypatch.setenv("FAKE_CLAUDE_PLAN", str(plan))
    monkeypatch.setenv("TEAM_RUN_STANDIN_GATE", str(tmp_path / "never-written"))
    monkeypatch.setenv("TEAM_RUN_STANDIN_GATE_KEYS", "a,b")
    monkeypatch.setattr(RN, "_CHILD_SLACK", -40.0)
    # the parent's limit is 60 s by 1.0 minute less the 40 s of negative
    # slack: 20 s, so A is ended at 20 s, and B -- past its own 20 s
    # deadline -- is ended killed just after
    real_popen = RN.subprocess.Popen
    waits: "list[tuple[str, float, float]]" = []

    class SpyingPopen(real_popen):
        def communicate(self, *args, **kwargs):
            arguments = [str(one) for one in (self.args or [])]
            which = (
                arguments[arguments.index("--which") + 1]
                if "--which" in arguments
                else ""
            )
            begun = time.monotonic()
            try:
                return super().communicate(*args, **kwargs)
            finally:
                waits.append(
                    (which, float(kwargs.get("timeout") or 0.0),
                     time.monotonic() - begun)
                )

    monkeypatch.setattr(RN.subprocess, "Popen", SpyingPopen)
    code, printed = _run_main(
        [
            "story",
            "--dir", str(directory),
            "--only", "stories",
            "--timeout", "1.0",
            "--claude", str(wrapper),
            "--claude-home", str(tmp_path / "claude-home"),
        ]
    )
    assert code == 1, printed
    record = json.loads((directory / "run.json").read_text())
    for attempt in record["attempts"]:
        assert attempt["killed"] is True, attempt
    a_waits = [one for one in waits if one[0] == "a"]
    b_waits = [one for one in waits if one[0] == "b"]
    assert a_waits and b_waits, waits
    a_spent = a_waits[0][2]
    b_timeout = b_waits[0][1]
    # A was ended at its limit, not sooner, and its end took its limit
    assert a_spent >= 19.0, (waits, a_spent)
    # B's first wait is bounded by B's own deadline, reached after A's
    # share of the twenty seconds; a wait counted from A's return would be
    # the bare limit and fail here by value
    assert b_timeout <= 20.0 - a_spent + 2.0, (waits, b_timeout)


def test_n_signal(tmp_path: Path, monkeypatch):
    """5.2: a signal to the driver ends each child by its pid, the report
    stands and every attempt is recorded killed -- the children run in
    sessions of their own, so the signal is the parent's to carry."""
    monkeypatch.setenv("FAKE_CLAUDE_PLAN", str(tmp_path / "plan.json"))
    monkeypatch.setenv("TEAM_RUN_STANDIN_OUT", str(tmp_path / "standin-out"))
    monkeypatch.setenv("TEAM_RUN_STANDIN_SLEEP", "30")
    monkeypatch.setenv("HOME", str(tmp_path / "caller-home"))
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)
    (tmp_path / "standin-out").mkdir()
    (tmp_path / "plan.json").write_text(json.dumps(_GOOD_PLAN), encoding="utf-8")
    wrapper = _write_standin(tmp_path)
    directory = tmp_path / "run"
    environment = dict(os.environ)
    process = subprocess.Popen(
        [
            sys.executable, "-B", str(DRIVER),
            "story",
            "--dir", str(directory),
            "--only", "stories",
            "--timeout", "1",
            "--claude", str(wrapper),
            "--claude-home", str(tmp_path / "claude-home"),
        ],
        cwd=str(NEXT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=environment,
        text=True,
    )
    try:
        for session in ("a", "b"):
            assert _wait_for(
                directory / session / "attempt-1", 180.0
            ), f"session {session} never started"
        process.send_signal(signal.SIGTERM)
        out, err = process.communicate(timeout=180.0)
    finally:
        if process.poll() is None:
            process.kill()
            process.communicate(timeout=60.0)
    assert process.returncode == 1, (out, err)
    report = json.loads((directory / "attempt-1" / "report.json").read_text())
    assert report["ok"] is False, report
    record = json.loads((directory / "run.json").read_text())
    assert record["leg"] == "team"
    for attempt in record["attempts"]:
        assert attempt["killed"] is True, attempt


def test_n_signal_marks_only_the_live_child(tmp_path: Path, monkeypatch):
    """5.2, the second part: the signal path ends the child that runs by
    its pid, and leaves a child that had already ended on its own its own
    record -- a's attempt keeps its own exit code, killed False, while b,
    held at a gate the test never opens, is killed (WR-proof-team-1-4)."""
    monkeypatch.setenv("FAKE_CLAUDE_PLAN", str(tmp_path / "plan.json"))
    monkeypatch.setenv("TEAM_RUN_STANDIN_OUT", str(tmp_path / "standin-out-alive"))
    # a ends at once; b waits at a gate the test never opens, bounded
    monkeypatch.setenv("TEAM_RUN_STANDIN_SLEEPS", json.dumps({"a": "0", "b": "30"}))
    monkeypatch.setenv("TEAM_RUN_STANDIN_GATE", str(tmp_path / "never-written"))
    monkeypatch.setenv("TEAM_RUN_STANDIN_GATE_KEYS", "b")
    monkeypatch.setenv("HOME", str(tmp_path / "caller-home"))
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)
    (tmp_path / "standin-out-alive").mkdir()
    (tmp_path / "plan.json").write_text(json.dumps(_GOOD_PLAN), encoding="utf-8")
    wrapper = _write_standin(tmp_path)
    directory = tmp_path / "run"
    process = subprocess.Popen(
        [
            sys.executable, "-B", str(DRIVER),
            "story",
            "--dir", str(directory),
            "--only", "stories",
            "--timeout", "1",
            "--claude", str(wrapper),
            "--claude-home", str(tmp_path / "claude-home"),
        ],
        cwd=str(NEXT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=dict(os.environ),
        text=True,
    )
    try:
        assert _wait_for(tmp_path / "standin-out-alive" / "end-a", 180.0), (
            "session a never ended"
        )
        assert _wait_for(tmp_path / "standin-out-alive" / "begin-b", 180.0), (
            "session b never started"
        )
        # the parent's own wait for a has returned: the child log stands,
        # so a is reaped and the signal path cannot mark it killed
        assert _wait_for(directory / ".a-child.log", 180.0), (
            "the parent's wait for a never returned"
        )
        process.send_signal(signal.SIGTERM)
        out, err = process.communicate(timeout=180.0)
    finally:
        if process.poll() is None:
            process.kill()
            process.communicate(timeout=60.0)
    assert process.returncode == 1, (out, err)
    record = json.loads((directory / "run.json").read_text())
    by_clone = {one["clone"]: one for one in record["attempts"]}
    assert set(by_clone) == {"a", "b"}, record
    assert by_clone["a"]["killed"] is False, record
    assert by_clone["a"]["exit_code"] == 0, record
    assert by_clone["b"]["killed"] is True, record


def test_n_signal_full(tmp_path: Path, monkeypatch):
    """The full form under a signal (5.2): the wave session is never
    spawned past it -- no begin stamp, no attempt -- and a and b stand in
    the report as killed, exit 1. The driver is a subprocess of its own,
    its plugin source a stand-in that holds both workflow files."""
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps(_GOOD_PLAN), encoding="utf-8")
    wrapper = _write_standin(tmp_path)
    out = tmp_path / "standin-out-full"
    out.mkdir()
    source = _standin_source(tmp_path)
    driver = tmp_path / "signal-driver.py"
    driver.write_text(
        "import sys\n"
        "from pathlib import Path\n"
        f"sys.path.insert(0, {str(NEXT)!r})\n"
        f"sys.path.insert(0, {str(NEXT / 'plugins' / 'vsdd-factory' / 'py')!r})\n"
        "from tests.e2e import run as RU\n"
        f"RU.plugin_source = lambda: Path({str(source)!r})\n"
        "from tests.e2e import team_run\n"
        "sys.exit(team_run.main(['story', *sys.argv[1:]]))\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("FAKE_CLAUDE_PLAN", str(plan))
    monkeypatch.setenv("TEAM_RUN_STANDIN_OUT", str(out))
    monkeypatch.setenv("TEAM_RUN_STANDIN_SLEEP", "30")
    monkeypatch.setenv("HOME", str(tmp_path / "caller-home"))
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)
    directory = tmp_path / "run"
    process = subprocess.Popen(
        [
            sys.executable, "-B", str(driver),
            "--dir", str(directory),
            "--timeout", "1",
            "--claude", str(wrapper),
            "--claude-home", str(tmp_path / "claude-home"),
        ],
        cwd=str(NEXT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=dict(os.environ),
        text=True,
    )
    try:
        for session in ("a", "b"):
            assert _wait_for(out / f"begin-{session}", 180.0), (
                f"session {session} never started"
            )
        process.send_signal(signal.SIGTERM)
        finished = process.communicate(timeout=180.0)
        out_text, err_text = finished
    finally:
        if process.poll() is None:
            process.kill()
            process.communicate(timeout=60.0)
    assert process.returncode == 1, (out_text, err_text)
    # the wave session never began: no stamp, no attempt, no run
    assert not (out / "begin-b-wave").exists(), sorted(p.name for p in out.iterdir())
    wave = json.loads((directory / "b-wave" / "run.json").read_text())
    assert wave["attempts"] == [], wave
    assert not (directory / "b-wave" / "attempt-1").exists()
    # a and b, and only a and b, recorded killed
    record = json.loads((directory / "run.json").read_text())
    assert [one["clone"] for one in record["attempts"]] == ["a", "b"], record
    for attempt in record["attempts"]:
        assert attempt["killed"] is True, attempt
    report = json.loads((directory / "attempt-1" / "report.json").read_text())
    assert report["ok"] is False, report


def test_n_wave_codes(tmp_path: Path):
    """D8 reads every session grouped by clone: the wave session's
    transcript is B's, and a refused-write code in one of its tool results
    fails the check naming it."""
    from types import SimpleNamespace

    from tests.e2e import team_run as RN

    def run_with(wave_transcript):
        run = RN.Run(directory=tmp_path, tier="cheap")
        for session in ("a", "b", "b-wave"):
            run.sessions[session] = SimpleNamespace(
                attempts=[SimpleNamespace(transcripts={"ag": []})]
            )
        run.sessions["b-wave"].attempts[0].transcripts["ag"] = wave_transcript
        run.statuses["a"] = {"problems": []}
        run.statuses["b"] = {"problems": []}
        _plant_events(tmp_path)
        return run

    quiet = [{"type": "user", "message": {"content": []}}]
    assert RN._check_no_refused_write(run_with(quiet))[0].ok is True

    held = [
        {
            "type": "user",
            "message": {
                "content": [
                    {
                        "type": "tool_result",
                        "tool_use_id": "t1",
                        "content": "claim_held: story.S-1.01 is held elsewhere",
                    }
                ]
            },
        }
    ]
    results = RN._check_no_refused_write(run_with(held))
    assert results and results[0].ok is False, results
    assert "claim_held" in results[0].text, results
    assert "b-wave" in results[0].text, results
    # prose outside a tool result is no evidence: the same words in a
    # record of another kind are nobody's refusal
    prose = [{"type": "assistant", "message": {"content": [
        {"type": "text", "text": "claim_held was printed by the wave"}
    ]}}]
    assert RN._check_no_refused_write(run_with(prose))[0].ok is True


def test_n_overlap_rule(tmp_path: Path):
    """The pairing of the claim history (K16): a run's claims overlap --
    added before the other's removal; a sequential run does not; and a
    claim taken again after the run hides nothing."""
    from tests.e2e import team_run as RN

    def check(events) -> bool:
        bare = tmp_path / f"bare-{abs(hash(str(events)))}.git"
        subprocess.run(
            ["git", "init", "--bare", "--quiet", "--initial-branch", W.F, str(bare)],
            check=True,
            capture_output=True,
        )
        _plant_history(bare, tmp_path, events)
        run = RN.Run(directory=tmp_path, tier="cheap", bare=bare)
        results = RN.check_runs_overlapped(run)
        return all(one.ok for one in results)

    # at once: each claim added before the other's was removed
    assert check(
        [("S-1.01", True), ("S-1.02", True), ("S-1.02", False), ("S-1.01", False)]
    )
    # one after the other: the runs did not overlap
    assert not check(
        [("S-1.01", True), ("S-1.01", False), ("S-1.02", True), ("S-1.02", False)]
    )
    # at once, and the story was claimed again afterwards: the history
    # pairs the first add with the first removal after it
    assert check(
        [
            ("S-1.01", True), ("S-1.02", True), ("S-1.02", False),
            ("S-1.01", False), ("S-1.01", True), ("S-1.01", False),
        ]
    )
