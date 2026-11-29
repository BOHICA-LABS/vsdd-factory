"""The shared runner helpers this unit extended (WR-hook-core-4,
WR-hook-core-12): `env_only` keeps the ambient environment out of a call, and
a key given in `env` wins over the keys `launch` sets itself."""

from __future__ import annotations

import json
import os

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from vsdd.hooks.model import RuleEntry

ENV_RULE = (
    "from vsdd.hooks.model import Block\n"
    "def check(ctx, cfg):\n"
    "    ambient = 'ZZ_AMBIENT' in ctx.env\n"
    "    cpd = ctx.env.get('CLAUDE_PROJECT_DIR', '-')\n"
    "    return Block('fixture_env', 'ambient=%s;cpd=%s' % (ambient, cpd), 'none')\n"
)

_ROW = {
    "id": "fixture-env",
    "on": (("PreToolUse", ("Bash",)),),
    "kind": "gate",
    "fail": "closed",
    "module": "vsdd.rules.fixture_env_src",
}


def _payload(project) -> dict:
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(project)
    payload["tool_input"] = {"command": "echo hi"}
    return payload


def test_run_hook_env_only(tmp_path, monkeypatch):
    """A fixture rule that reports `sorted` facts of `ctx.env` sees the
    ambient environment through `run_hook` without `env_only`, and not with
    it (WR-hook-core-4)."""
    helpers.rule_module("fixture_env_src", ENV_RULE)
    entries = (RuleEntry(**dict(_ROW)),)
    project = helpers.make_project(tmp_path)
    payload = _payload(project)

    monkeypatch.setenv("ZZ_AMBIENT", "1")
    code, out, err = helpers.run_hook(payload, "gate", entries=entries, env=base_env(project))
    assert code == 10
    assert "ambient=True" in err, err

    code, out, err = helpers.run_hook(
        payload, "gate", entries=entries, env=base_env(project), env_only=True
    )
    assert code == 10
    assert "ambient=False" in err, err


def test_launch_env_only_and_env_wins(tmp_path, monkeypatch):
    """The same through the real launcher: `env_only` inherits nothing
    ambient (WR-auto-allow-F1-2), and a key given in `env` wins over the
    `CLAUDE_PROJECT_DIR` and `VSDD_EVENTS_DIR` launch sets (WR-hook-core-12)."""
    project = helpers.make_project(tmp_path / "p1")
    # The override target is itself a factory project, or the launcher is
    # honestly inert under a CLAUDE_PROJECT_DIR with no state (the launch
    # resolves the root from that variable, not from the cwd).
    other = tmp_path / "elsewhere"
    (other / ".factory").mkdir(parents=True)
    (other / ".factory" / "factory.toml").write_text("schema = 1\n", encoding="utf-8")
    launch_sh, _plugin = helpers.launch_copy(tmp_path / "plugin-copy", rules=[(_ROW, ENV_RULE)])
    payload = json.dumps(
        {
            "hook_event_name": "PreToolUse",
            "tool_name": "Bash",
            "tool_input": {"command": "echo hi"},
            "session_id": "sess_env",
            "cwd": str(project),
        }
    )
    argv = ["hook", "gate"]

    # Ambient reaches the child when env_only is not asked:
    monkeypatch.setenv("ZZ_AMBIENT", "1")
    first = helpers.launch("sh", launch_sh, argv, project, stdin_text=payload, env=base_env(project))
    assert "ambient=True" in first.stderr, first.stderr

    # env_only: nothing ambient — ZZ_AMBIENT is set in this test process, and
    # the child sees none of it. PATH and HOME are the test's to give.
    minimal = dict(
        base_env(project),
        PATH=os.environ["PATH"],
        HOME=os.environ["HOME"],
    )
    second = helpers.launch(
        "sh", launch_sh, argv, project, stdin_text=payload, env=minimal, env_only=True
    )
    assert "ambient=False" in second.stderr, second.stderr

    # A key given in env wins over the CLAUDE_PROJECT_DIR launch sets:
    third = helpers.launch(
        "sh",
        launch_sh,
        argv,
        project,
        stdin_text=payload,
        env=dict(base_env(project), CLAUDE_PROJECT_DIR=str(other)),
    )
    assert f"cpd={other}" in third.stderr, third.stderr

    # And it wins in the env_only mode too (widen-lint-r3-C1-1): the helper
    # starts from `env` and defaults the key, it does not assign it.
    fourth = helpers.launch(
        "sh",
        launch_sh,
        argv,
        project,
        stdin_text=payload,
        env=dict(minimal, CLAUDE_PROJECT_DIR=str(other)),
        env_only=True,
    )
    assert f"cpd={other}" in fourth.stderr, fourth.stderr
