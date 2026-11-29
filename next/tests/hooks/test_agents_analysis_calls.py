"""Package A3 hooks: the calls of the three analysis-and-research agents
(plan ``rewrite/plans/widen/wave-2/agents-analysis.md`` section 7, h1 to h3).

Every case runs the real hook runner in process with ``entries=`` naming the
two shipped rules the cases meet -- ``write-scopes`` and ``gate-guard``; a
missing row fails, it does not skip. The project is the story-ready state
mount, as ``test_walls_write_rule``'s allow cases build it, with ``[paths]``
set so the source class exists.

- h1 the researcher: a report in the research directory passes, a contract
  write is blocked ``write-scopes/class_not_granted``;
- h2 the analyzer: an analysis file passes, ``vsdd -C <dir> config --json``
  passes, an edit into the codebase's source is blocked
  ``write-scopes/class_not_granted``;
- h3 the runner: the question file under ``/tmp`` and its
  ``vsdd spike open --question-file`` pass; the same command by an
  implementer is blocked ``gate-guard/not_granted``.

Every interpolated path of a command is quoted with ``shlex.quote``: this
environment's temp path may hold a space (K6). The question-file case asks
the hook about the literal ``/tmp`` name the method pins (D7), which writes
nothing.
"""

from __future__ import annotations

import shlex
from pathlib import Path

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from tests.unit import story_ready
from tests.unit._repo import set_keys
from vsdd.hooks import registry

ROW_WRITE = next(entry for entry in registry.RULES if entry.id == "write-scopes")
ROW_GATE = next(entry for entry in registry.RULES if entry.id == "gate-guard")

ROWS = (ROW_WRITE, ROW_GATE)


@pytest.fixture(scope="module")
def root(tmp_path_factory):
    """The story-ready state mount, with ``[paths]`` so ``src/**`` is source."""
    project = story_ready.make_project(tmp_path_factory.mktemp("agents-analysis"))
    set_keys(project, "paths", source=["src/**"])
    return project


def _run(root, agent_type, tool, tool_input, cwd=None):
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": tool,
        "session_id": "sess-agents-analysis",
        "agent_id": "agent-a3",
        "agent_type": agent_type,
        "cwd": str(cwd or root),
        "permission_mode": "default",
        "tool_input": tool_input,
    }
    return helpers.run_hook(payload, "gate", entries=ROWS, env=base_env(root))


def _assert_allowed(root, agent_type, tool, tool_input, cwd=None):
    code, _out, err = _run(root, agent_type, tool, tool_input, cwd)
    assert code == 0, (agent_type, tool, err)


def _assert_blocked(root, agent_type, tool, tool_input, tag):
    code, _out, err = _run(root, agent_type, tool, tool_input)
    assert code == 10, (agent_type, tool, err)
    assert tag in err, err


def test_missing_rule_rows_fail_loudly():
    """A registry without one of the two rules fails the lookups at import,
    not a skip: the two rows these cases meet are exactly the shipped ones,
    once each."""
    assert {ROW_WRITE.id, ROW_GATE.id} == {"write-scopes", "gate-guard"}
    hits = [entry.id for entry in registry.RULES if entry.id in ("write-scopes", "gate-guard")]
    assert len(hits) == 2, hits


def test_researcher_writes(tmp_path_factory, root):
    """h1: the report passes; a contract write is class_not_granted."""
    report = root / ".factory" / "research" / "2026-11-28-market.md"
    _assert_allowed(root, "vsdd-factory:researcher", "Write", {"file_path": str(report)})
    contract = root / ".factory" / "specs" / "product" / "contracts" / "E-1" / "BC-1.1.001.md"
    _assert_blocked(
        root, "vsdd-factory:researcher", "Write", {"file_path": str(contract)},
        "write-scopes/class_not_granted",
    )


def test_analyzer_writes(tmp_path_factory, root):
    """h2: the analysis file and the config read pass; a source edit is blocked."""
    analysis = root / ".factory" / "analysis" / "codebase" / "inventory.md"
    _assert_allowed(root, "vsdd-factory:codebase-analyzer", "Write", {"file_path": str(analysis)})
    _assert_allowed(
        root, "vsdd-factory:codebase-analyzer", "Bash",
        {"command": f"vsdd -C {shlex.quote(str(root))} config --json"},
    )
    _assert_blocked(
        root, "vsdd-factory:codebase-analyzer", "Edit",
        {"file_path": f"{root}/src/lib.rs", "old_string": "a", "new_string": "b"},
        "write-scopes/class_not_granted",
    )


def test_spike_runner_opening(tmp_path_factory, root):
    """h3: the question file and its spike open pass; an implementer is refused."""
    question = Path("/tmp") / "vsdd-spike-question-abmqzd.json"
    _assert_allowed(root, "vsdd-factory:spike-runner", "Write", {"file_path": str(question)})
    command = f"vsdd spike open --question-file {shlex.quote(str(question))} --json"
    _assert_allowed(root, "vsdd-factory:spike-runner", "Bash", {"command": command})
    _assert_blocked(
        root, "vsdd-factory:implementer", "Bash",
        {"command": command},
        "gate-guard/not_granted",
    )
