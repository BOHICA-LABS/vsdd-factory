"""The scripted delivery of the story-ready fixture: the real survey, the
real gates, real delivery and the real checkpoint -- and, beside them, the
session result, payloads, run record and step transcripts a real session
leaves (plan first-run.md section 7, ``deliver_scripted(tmp_path) ->
Evidence``; the fake world is written by ``fake_claude.py``).

The run is built once per process into its own scratch directory, removed
at exit, and handed to every caller as the same
:class:`~types.SimpleNamespace` (the project is delivered; a test that
mutates it takes a copy of its own).
``needs_person`` is empty for the reference change, which the delivery
result records.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace

from .test_e2e_fixture import (
    REFERENCE_EXPORT,
    REFERENCE_MEDIAN,
    REFERENCE_TESTS,
    run_vsdd,
)
from tests.e2e.fixtures.load import load
from tests.unit import delivery_fixtures, gate_project, story_ready

NEXT = Path(__file__).resolve().parents[2]
REPO_PLUGIN = NEXT / "plugins" / "vsdd-factory"

STORY = "S-1.01"
CYCLE = "c-1"

# The stub the story's first commit carries: the tests fail on assertions,
# and the green gate's stub marker stands in the source until it is replaced.
MEDIAN_STUB = '''"""Small statistical helpers. Pure standard library, no I/O, no state."""

# VSDD-STUB: the behaviour is not written yet

import unittest


def _check_non_empty(items, name):
    if not items:
        raise ValueError(f"{name}() requires at least one value")


def mean(values):
    """Return the arithmetic mean of a non-empty sequence of numbers."""
    items = list(values)
    _check_non_empty(items, "mean")
    return sum(items) / len(items)


def variance(values):
    """Return the population variance of a non-empty sequence of numbers.

    The population variance is the average squared deviation from the
    mean; the sample (n-1) estimator is deliberately not offered.
    """
    items = list(values)
    _check_non_empty(items, "variance")
    average = mean(items)
    return sum((value - average) ** 2 for value in items) / len(items)


def median(values):
    """A stub: every vector below fails on the assertion, never on an error."""
    return 0
'''

STUB_EXPORT = '''"""tally — the sample project for the vsdd-factory end-to-end test tiers."""

from .stats import mean, median, variance

__all__ = ["mean", "median", "variance"]
'''

# One session id everywhere, as in a real run: the caller markers, the
# event log, the hook payloads and the platform records all carry it.
SESSION_ID = story_ready.SESSION
RUN_RECORD_ID = "wf_scripted1"


def deliver_scripted(tmp_path) -> SimpleNamespace:
    """One delivered story with a scripted session around it.

    Built once per process, under the caller's temporary tree -- never in
    the per-user temporary folder, whose folders nothing removed
    (ORCH-17; S6R-first-run-23). The path is required. A test that mutates
    the project takes a copy of its own.
    """
    if tmp_path is None:
        raise TypeError("deliver_scripted() requires the caller's tmp_path")
    global _SCRIPTED_RUN
    if _SCRIPTED_RUN is None:
        run_dir = Path(tmp_path).parent / "vsdd-e2e-scripted"
        _SCRIPTED_RUN = build_scripted_run(run_dir)
    return _SCRIPTED_RUN


_SCRIPTED_RUN: SimpleNamespace | None = None


def build_scripted_run(
    run_dir: Path,
    *,
    mode: str = "local",
    extra_files: dict | None = None,
    monkeypatch=None,
    fix_loop: bool = False,
) -> SimpleNamespace:
    """The whole scripted flow inside ``run_dir``: project, plugin copy,
    delivery, checkpoint and the fake session world. With ``fix_loop``, one
    review fix loop sits between the first green and the review: the fix's
    green is then the last passing green and the commit D35's ``implement``
    entry is written at (S6R-first-run-C1-1). With ``mode="pr"``, the load
    is the remote form, the `gh` double is seeded and the delivery runs
    against it -- the double reaches the delivery job's worker only through
    the process environment, so ``monkeypatch`` is required (pytest's, to
    be undone at the build's end): a bare call would set up nothing and
    the delivery's ``gh`` calls would reach whatever ``gh`` is on the
    path (WR-e2e-story-23). ``extra_files`` are written into the story
    worktree before the red commit."""
    if mode == "pr" and monkeypatch is None:
        raise TypeError(
            "build_scripted_run(mode='pr') needs the caller's monkeypatch: "
            "the double's environment is set on os.environ for the build"
        )
    run_dir = Path(run_dir)
    plugin = run_dir / "plugin"
    shutil.copytree(REPO_PLUGIN, plugin, symlinks=True)
    story_js = plugin / "workflows" / "story.js"
    if not story_js.is_file():
        story_js.parent.mkdir(parents=True, exist_ok=True)
        story_js.write_text(_STAND_IN_STORY_JS, encoding="utf-8")

    project = run_dir / "project"
    double_env: dict = {}
    if mode == "pr":
        from tests.doubles.gh import control
        from tests.unit.delivery_pr_fixtures import DOUBLE_DIR

        bare = run_dir / "origin.git"
        summary = load("story-ready", project, local=False, remote=bare)
        state = run_dir / "gh-double"
        control.seed(state, bare)
        control.set_checks(state, {1: [{"name": "ci", "bucket": "pass", "link": ""}]})
        double_env = {
            "PATH": f"{DOUBLE_DIR}{os.pathsep}{os.environ.get('PATH', '')}",
            "GH_DOUBLE_STATE": str(state),
        }
        if monkeypatch is not None:
            # The delivery job's gh calls run under the runner's own
            # environment over the ambient one: the double reaches them
            # through the process environment, not the call's.
            monkeypatch.setenv("GH_DOUBLE_STATE", str(state))
            monkeypatch.setenv(
                "PATH", f"{DOUBLE_DIR}{os.pathsep}{os.environ.get('PATH', '')}"
            )
    else:
        summary = load("story-ready", project, local=True)
    base = summary["base"]

    run = _survey(project)
    tree = project / ".worktrees" / STORY

    # The story's first commit: the stub and the reference tests, red, and
    # whatever extra files a caller plants beside them.
    _write(tree, {"tally/stats.py": MEDIAN_STUB, "tally/__init__.py": STUB_EXPORT,
                  "tests/test_median.py": REFERENCE_TESTS})
    if extra_files:
        _write(tree, extra_files)
    red_head = _commit(tree, "S-1.01: the tests, red first")

    code, result_red, err = gate_project.run_gate(
        project, "gate", "red", "--story", STORY, "--run", run,
        env=gate_project.env_with(project, gate_project.IMPLEMENTER),
    )
    if code != 0 or not result_red.get("passed"):
        raise AssertionError(f"the red gate refused: {result_red} {err}")

    # The story's second commit: the reference median, green.
    _write(tree, {"tally/stats.py": REFERENCE_MEDIAN, "tally/__init__.py": REFERENCE_EXPORT})
    green_head = _commit(tree, "S-1.01: the behaviour, written")

    code, result_green, err = gate_project.run_gate(
        project, "gate", "green", "--story", STORY, "--run", run,
        env=gate_project.env_with(project, gate_project.IMPLEMENTER),
    )
    if code != 0 or not result_green.get("passed"):
        raise AssertionError(f"the green gate refused: {result_green} {err}")

    _store_gate_steps(project, run, red_head, green_head, result_red, result_green)
    if fix_loop:
        green_head = _fix_loop(project, run, green_head)
    _store_review_and_verdict(project, run, green_head)

    # Delivery and the checkpoint, as the workflow's clerk steps run them.
    # In `pr` mode the delivery clerk runs with the double first on its
    # PATH and the state directory set.
    clerk_env = gate_project.env_with(project, "vsdd-factory:clerk")
    clerk_env.update(double_env)
    code, out, err = run_vsdd(
        project, "story", "deliver", "--story", STORY, "--run", run,
        "--wait", "540", "--json",
        environ=clerk_env,
    )
    if code != 0:
        raise AssertionError(f"story deliver failed ({code}): {out} {err}")
    delivered = json.loads(out)

    code, out, err = run_vsdd(
        project, "checkpoint", "story", "--run", run, "--json",
        environ=clerk_env,
    )
    if code != 0:
        raise AssertionError(f"the checkpoint failed ({code}): {out} {err}")

    # The fake session world: result, payloads, run record, transcripts.
    attempts_dir = run_dir / "attempt-1"
    (attempts_dir / "hooks").mkdir(parents=True, exist_ok=True)
    home = run_dir / "claude-home"
    plan = _fake_plan(plugin, delivered.get("merged_sha", ""))
    _write_result_and_stderr(attempts_dir, plan,
                             leg={"mode": mode, "kill": "", "slow_gate": 0.0,
                                  "spikes": "none", "holdout": False})
    from tests.unit.fixtures.e2e import fake_claude

    fake_claude.write_fake_world(
        home=home, project=project, capture=attempts_dir / "hooks",
        plan=plan, plugin_dir=plugin,
    )

    from tests.e2e.probe import collect

    evidence = collect(run_dir)
    return SimpleNamespace(
        run_dir=run_dir, project=project, plugin=plugin, evidence=evidence,
        run=run, base=base, head=green_head, merged_sha=delivered.get("merged_sha", ""),
        delivery=delivered, needs_person=delivered.get("needs_person", []),
        plan=plan,
    )


def _survey(project: Path) -> str:
    run = delivery_fixtures.run_survey(project, STORY)
    return run


def _store_gate_steps(project: Path, run: str, red_head: str, green_head: str,
                      red_result: dict, green_result: dict) -> None:
    """The tests and implement step results, through the store, each with the
    gate result it closed -- and the ``step.recorded`` line the hook rule
    writes."""
    from vsdd.events import EventLog
    from vsdd.state import store_step

    def identity(name: str) -> dict:
        return {
            "run": run, "workflow": "story", "name": name,
            "subject": STORY, "attempt": 1,
        }

    tests_step = {
        "step": {**identity("tests"), "method": "write-tests", "loop": 1, "pass": 1},
        "status": "done",
        "summary": "the reference tests, failing on assertions",
        "head": red_head,
        "data": {"resolutions": []},
        "gates": [red_result],
    }
    implement_step = {
        "step": {**identity("implement"), "method": "implement", "loop": 1, "pass": 1},
        "status": "done",
        "summary": "median, written",
        "head": green_head,
        "data": {"test_defects": [], "resolutions": []},
        "gates": [green_result],
    }
    store_step(project, tests_step, gate_project.TEST_WRITER, red_head, agent_id="a-tests")
    store_step(project, implement_step, gate_project.IMPLEMENTER, green_head, agent_id="a-impl")
    log = EventLog(project / ".factory" / "local" / "events", story_ready.SESSION)
    # The step identity only: the real step.recorded event carries the step
    # identity, never a sha key (S6R-first-run-14).
    log.log("step.recorded", "info", **identity("tests"))
    log.log("step.recorded", "info", **identity("implement"))


def _fix_loop(project: Path, run: str, green_head: str) -> str:
    """One review fix loop (S6R-first-run-C1-1): the fix commits, re-closes
    the green gate at the new head, and the ``fix-findings`` step is stored
    and recorded. Its green is the last passing green in time -- and the
    commit D35's ``implement`` entry is written at -- though its name sorts
    before ``implement`` in the store's path order."""
    from vsdd.events import EventLog
    from vsdd.state import store_step

    tree = project / ".worktrees" / STORY
    _write(tree, {"tally/stats.py": REFERENCE_MEDIAN + "\n\n# touched by the review fix\n"})
    fix_head = _commit(tree, "S-1.01: the review fix")
    code, result, err = gate_project.run_gate(
        project, "gate", "green", "--story", STORY, "--run", run,
        env=gate_project.env_with(project, gate_project.IMPLEMENTER),
    )
    if code != 0 or not result.get("passed"):
        raise AssertionError(f"the fix loop's green gate refused: {result} {err}")
    store_step(
        project,
        {
            "step": {
                "run": run, "workflow": "story", "name": "fix-findings",
                "subject": STORY, "attempt": 1, "method": "fix-findings",
                "loop": 2, "pass": 1,
            },
            "status": "done",
            "summary": "the review fix",
            "head": fix_head,
            "data": {"test_defects": [], "resolutions": []},
            "gates": [result],
        },
        gate_project.IMPLEMENTER, fix_head, agent_id="a-impl",
    )
    log = EventLog(project / ".factory" / "local" / "events", story_ready.SESSION)
    log.log("step.recorded", "info", run=run, workflow="story", subject=STORY,
            name="fix-findings", attempt=1)
    return fix_head


def _store_review_and_verdict(project: Path, run: str, head: str) -> None:
    """One converged review pass at the story head -- every criterion
    accounted -- and the closure verdict it stands on."""
    from vsdd.state.cycles import closure_update
    from vsdd.state.gate_evidence import patch_id
    from vsdd.state import store_step

    store_step(
        project,
        {
            "step": {
                "run": run, "workflow": "story", "name": "review-a-l1-p1",
                "subject": STORY, "attempt": 1,
                "method": "review-story-diff", "loop": 1, "pass": 1,
            },
            "status": "done",
            "summary": "s",
            "head": head,
            "data": {
                "reviewed_sha": head,
                "findings": [],
                "claim_checks": [],
                "coverage": [
                    {"item": f"AC-{index}", "state": "checked", "note": ""}
                    for index in (1, 2, 3, 4)
                ],
            },
        },
        delivery_fixtures.ADVERSARY,
        head,
    )

    tree = project / ".worktrees" / STORY
    base = delivery_fixtures.base_of(project, STORY)
    mark = patch_id(tree, base, head)

    def set_verdict(record: dict) -> None:
        record["verdict"] = {
            "perimeter": "story", "head": head, "patch_id": mark, "passes": 1,
            "rounds_used": 1, "outcome": "converged",
        }

    closure_update(project, CYCLE, "story", STORY, set_verdict)


def _fake_plan(plugin: Path, merged_sha: str = "") -> dict:
    """The session world the checks read, in the shapes of the second real
    run (run 2, delivered through the shipped script): the survey clerk's
    payload with the override, one transcript per workflow_agent entry, one
    run record that carries the plugin's story.js byte for byte, the
    workflow's own result ``done`` at the merged sha, and the deliver and
    close relays as Bash payloads of those steps' agents. The main session
    runs no ``vsdd`` command of its own."""
    agents = [
        {"agentId": "a-survey", "agentType": "vsdd-factory:clerk",
         "model": "claude-sonnet-5-5", "state": "done", "label": "S-1.01 · survey"},
        {"agentId": "a-tests", "agentType": "vsdd-factory:test-writer",
         "model": "claude-sonnet-5-5", "state": "done", "label": "S-1.01 · tests #1"},
        {"agentId": "a-impl", "agentType": "vsdd-factory:implementer",
         "model": "claude-sonnet-5-5", "state": "done", "label": "S-1.01 · implement #1"},
        {"agentId": "a-review", "agentType": "vsdd-factory:adversary",
         "model": "claude-sonnet-5-5", "state": "done", "label": "S-1.01 · review-adversary-l1-p1 #1"},
        {"agentId": "a-deliver", "agentType": "vsdd-factory:clerk",
         "model": "claude-sonnet-5-5", "state": "done", "label": "S-1.01 · deliver-1"},
        {"agentId": "a-close", "agentType": "vsdd-factory:clerk",
         "model": "claude-sonnet-5-5", "state": "done", "label": "S-1.01 · close"},
    ]
    # The Bash commands the delivery and close steps run, as run 2 captured
    # them: each carries the step's own agent id (E2RUN-4).
    commands = {
        "a-deliver": "vsdd -C {root} story deliver --story S-1.01 --run r-scripted "
                     "--wait 540 --json",
        "a-close": "vsdd -C {root} checkpoint story --run r-scripted --json",
    }
    survey_answer = {
        "ok": True,
        "workflow": "story",
        "run_id": "r-scripted",
        "config": {"tier_override": {"model": "sonnet", "effort": "low"}},
    }
    payloads = []
    for agent in agents:
        payloads.append(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "StructuredOutput" if agent["agentId"].endswith(("survey", "impl")) else "Bash",
                "tool_input": survey_answer if agent["agentId"] == "a-survey" else {
                    "command": commands.get(agent["agentId"], "echo ok"),
                },
                "permission_mode": "default",
                "session_id": SESSION_ID,
                "agent_id": agent["agentId"],
                "agent_type": agent["agentType"],
                "cwd": "{root}",
                "effort": {"level": "low"},
            }
        )
    return {
        "session_id": SESSION_ID,
        "record_id": RUN_RECORD_ID,
        "status": "completed",
        "result": {
            "subtype": "success",
            "is_error": False,
            "num_turns": 2,
            "cost_usd": 0.42,
            "total_cost_usd": 0.42,
            "session_id": SESSION_ID,
            "result": "delivered",
        },
        "workflow_result": {
            "status": "done",
            "subject": STORY,
            "summary": f"Story {STORY} is delivered.",
            "merged_sha": merged_sha,
            "agents": agents,
        },
        "agents": agents,
        "payloads": payloads,
        "exit_code": 0,
        "stderr": "",
    }


def _write_result_and_stderr(attempts_dir: Path, plan: dict, leg: dict | None = None) -> None:
    (attempts_dir / "result.json").write_text(json.dumps(plan["result"], indent=2), encoding="utf-8")
    (attempts_dir / "pid").write_text("999999999", encoding="utf-8")
    # The attempt's command, as run_attempt records it: the claude home the
    # session ran with is what collect() reads the platform records from.
    (attempts_dir / "command.json").write_text(
        json.dumps({"argv": ["claude", "-p", "/vsdd-factory:story S-1.01"],
                    "cwd": str(attempts_dir.parent / "project"),
                    "claude_home": str(attempts_dir.parent / "claude-home"),
                    "removed_env": []}, indent=2),
        encoding="utf-8",
    )
    record = {
        "tier": "cheap",
        "budget_usd": 6.0,
        "agent_budget": 12,
        "claude_version": "2.1.332",
        "attempts": [{
            "n": 1, "session_id": SESSION_ID, "exit_code": 0, "killed": False,
            "seconds": 6.0, "cost_usd": 0.42, "agent_starts": 6,
        }],
        "cost_usd": 0.42,
        "warnings": [],
    }
    if leg is not None:
        record["leg"] = leg
    (attempts_dir.parent / "run.json").write_text(json.dumps(record, indent=2), encoding="utf-8")


_STAND_IN_STORY_JS = """export const meta = {
  name: "vsdd-factory:story",
  description: "stand-in for the scripted delivery of the fixture",
  whenToUse: "test",
}

const result = {status: "done", subject: "S-1.01", agents: [], verdicts: []}
return result
"""


# --- the small git helpers ----------------------------------------------------


def _write(tree: Path, files: dict) -> None:
    for relative, text in files.items():
        path = tree / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def _commit(tree: Path, message: str) -> str:
    _git(tree, "add", "-A")
    _git(tree, "commit", "-qm", message)
    return _git(tree, "rev-parse", "HEAD").strip()


def _git(tree: Path, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=tree, capture_output=True, text=True)
    if done.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {done.stderr}")
    return done.stdout
