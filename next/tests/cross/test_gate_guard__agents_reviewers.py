"""The vsdd commands of the reviewer files, through the real gate-guard rule
(need N4 of ``rewrite/plans/widen/wave-2/agents-reviewers.md``; the promise
of wave-1 gate-guard P12: ``decide_tool_call``, verdict ``not_granted``).

x1 (``test_commands_pass_as_their_agents``): every ``vsdd`` command the six
agents and twelve methods name, as the agent that names it, in a factory
project, through ``run_hook`` with ``entries=None`` -- no block. The command
list is the pairs of the unit's t6 (finding WR-agents-reviewers-4): each
agent file with its own agent, each method with every agent that lists it,
a Bash-less owner's method included.

x1 (``test_path_as_the_evaluator_is_blocked``): the refusal t6 asks for by
name -- ``vsdd -C <root> path HS-001`` as the holdout-evaluator, whose wall
row holds only the ``env`` group, is blocked with the ``gate-guard/`` tag.

Paths are quoted with ``shlex.quote``: the project directory holds a space.
When gate-guard is not on this tree the file skips, the reason naming the
unit and the promise."""

from __future__ import annotations

import re
import shlex

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from tests.lint import test_agents_reviewers_files as unit
from tests.unit import story_ready

PLUGIN = helpers.PLUGIN

EVALUATOR = "vsdd-factory:holdout-evaluator"

#: The plan's placeholder words, filled with a benign value so the file's
#: command is a call the judge can hear.
PLACEHOLDERS = {"<subject>": "hs", "<id>": "SCR-001"}


def _provider_absent() -> str:
    try:
        import vsdd.rules.gate_guard  # noqa: F401
    except ImportError:
        return "gate-guard P12 (wave-1): the judge of a vsdd call is not on this tree"
    return ""


_ABSENT = _provider_absent()
pytestmark = pytest.mark.skipif(bool(_ABSENT), reason=_ABSENT or "gate-guard P12")


def _run(root, agent_type, command):
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "session_id": "sess-agents-reviewers",
        "agent_id": "agent-a6",
        "agent_type": agent_type,
        "cwd": str(root),
        "permission_mode": "default",
        "tool_input": {"command": command},
    }
    environment = base_env(root, {"CLAUDE_PLUGIN_ROOT": str(PLUGIN)})
    return helpers.run_hook(payload, "gate", entries=None, env=environment)


def _pass(root, agent_type, command):
    code, _out, err = _run(root, agent_type, command)
    assert code == 0, (agent_type, command, err)


def _filled(project, words: str) -> str:
    return f"vsdd -C {shlex.quote(str(project))} {words}"


def _runnable(command: str) -> str:
    """A file's command spelled as a call: every ``<placeholder>`` of the
    plan's words filled with a benign value."""
    for name, value in PLACEHOLDERS.items():
        command = command.replace(name, value)
    return re.sub(r"<[^>]*>", "s", command)


def test_commands_pass_as_their_agents(tmp_path):
    """Every command the files name, as the agent that names it: no block.
    The pairs are the unit's t6 pairs, the Bash-less owners' methods
    included (finding WR-agents-reviewers-4)."""
    project = story_ready.make_project(tmp_path / "my proj")
    agents = unit._agent_texts()
    methods = unit._method_texts()
    seen = set()
    for _label, text, agent in unit._command_pairs(agents, methods):
        for command in unit._vsdd_commands(text):
            key = (agent, command)
            if key in seen:
                continue
            seen.add(key)
            _pass(project, f"vsdd-factory:{agent}", _filled(project, _runnable(command)))
    # the two Bash agents' commands were among those heard
    assert any(agent == "holdout-evaluator" for agent, _c in seen), seen
    assert any(command.startswith("env") for _a, command in seen), seen


def test_path_as_the_evaluator_is_blocked(tmp_path):
    """The t6 refusal: a command outside the evaluator's [callers] groups."""
    project = story_ready.make_project(tmp_path / "my proj")
    code, _out, err = _run(project, EVALUATOR, _filled(project, "path HS-001"))
    assert code == 10, (EVALUATOR, err)
    assert "gate-guard" in err, err


def test_the_pairs_cover_the_six_agents_and_the_twelve_methods():
    """The pair list t6 judges and this file runs is whole: every one of the
    six agents with its own file, every one of the twelve methods with its
    listing agent (finding WR-agents-reviewers-4)."""
    agents = unit._agent_texts()
    methods = unit._method_texts()
    pairs = unit._command_pairs(agents, methods)
    assert {agent for _l, _t, agent in pairs} == set(unit.SET)
    method_files = {label for label, _t, _a in pairs if label.startswith("methods/")}
    assert method_files == {f"methods/{name}.md" for name in unit.TWELVE}
