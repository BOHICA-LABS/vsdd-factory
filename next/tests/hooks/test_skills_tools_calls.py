"""Package K3b hooks: the calls the two forked skills put in the
researcher's mouth (plan ``rewrite/plans/widen/wave-3/skills-tools.md``
sections 2, 7, h1).

Every case runs the real hook runner in process with ``entries=`` naming the
two shipped rules the cases meet -- ``write-scopes`` and ``read-walls``; a
missing row fails, it does not skip. The project is the story-ready state
mount, as ``test_agents_analysis_calls`` builds it.

- W1/B4: a report ``Write`` into the research directory passes, a contract
  write is blocked ``write-scopes/class_not_granted``;
- W3: ``Read`` of the config and of a file in each fact place of the ``retro``
  skill passes, a run record is blocked ``read-walls/class_denied``;
- the ``Glob`` a retrospective may run from a fact place passes, the same
  pattern from the project root is blocked ``read-walls/ancestor_search``;
- the break: with ``research`` dropped from the researcher row's ``write``
  (a launch copy whose shipped walls.toml is edited), the report ``Write``
  is blocked, so the pass cases lean on the row.

The five cases carry h1's plan name: each begins ``test_fork_calls``.
"""

from __future__ import annotations

import json

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from tests.unit import story_ready
from vsdd.hooks import registry

ROW_WRITE = next(entry for entry in registry.RULES if entry.id == "write-scopes")
ROW_WALLS = next(entry for entry in registry.RULES if entry.id == "read-walls")

ROWS = (ROW_WRITE, ROW_WALLS)

CALLER = "vsdd-factory:researcher"


@pytest.fixture(scope="module")
def root(tmp_path_factory):
    return story_ready.make_project(tmp_path_factory.mktemp("skills-tools"))


def _run(root, tool, tool_input, cwd=None):
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": tool,
        "session_id": "sess-skills-tools",
        "agent_id": "agent-k3b",
        "agent_type": CALLER,
        "cwd": str(cwd or root),
        "permission_mode": "default",
        "tool_input": tool_input,
    }
    return helpers.run_hook(payload, "gate", entries=ROWS, env=base_env(root))


def _allowed(root, tool, tool_input, cwd=None):
    code, _out, err = _run(root, tool, tool_input, cwd)
    assert code == 0, (tool, tool_input, err)


def _blocked(root, tool, tool_input, tag):
    code, _out, err = _run(root, tool, tool_input)
    assert code == 10, (tool, tool_input, err)
    assert tag in err, (tag, err)


def test_fork_calls_rule_rows():
    """The two rows these cases meet are exactly the shipped ones, once each."""
    assert {ROW_WRITE.id, ROW_WALLS.id} == {"write-scopes", "read-walls"}
    hits = [entry.id for entry in registry.RULES if entry.id in ("write-scopes", "read-walls")]
    assert len(hits) == 2, hits


def test_fork_calls_report_write(root):
    """W1, B4: the report Write passes; the contract Write is class_not_granted."""
    report = root / ".factory" / "research" / "2026-11-27-topic.md"
    _allowed(root, "Write", {"file_path": str(report)})
    contract = root / ".factory" / "specs" / "product" / "prd.md"
    _blocked(root, "Write", {"file_path": str(contract)}, "write-scopes/class_not_granted")


def test_fork_calls_fact_places(root):
    """W3, B4: the config and each fact place of the retro skill are readable;
    a run record under .factory/local/runs is class_denied."""
    places = (
        root / ".factory" / "factory.toml",
        root / ".factory" / "cycles" / "c-1" / "cycle.json",
        root / ".factory" / "spikes" / "SP-001.md",
        root / ".factory" / "local" / "events" / "2026-11-28.jsonl",
        root / ".factory" / "research" / "2026-11-01-old.md",
    )
    for path in places:
        _allowed(root, "Read", {"file_path": str(path)})
    _blocked(
        root, "Read", {"file_path": str(root / ".factory" / "local" / "runs" / "r1" / "run.json")},
        "read-walls/class_denied",
    )


def test_fork_calls_glob(root):
    """W3, B4: the one Glob from inside a fact place passes; the same pattern
    from the project root is an ancestor search."""
    _allowed(root, "Glob", {"pattern": "**/*.json", "path": str(root / ".factory" / "cycles")})
    _blocked(
        root, "Glob", {"pattern": "**/*.json", "path": str(root)}, "read-walls/ancestor_search"
    )


def test_fork_calls_break(tmp_path, root):
    """The break, applied in a launch copy whose shipped walls.toml carries
    no ``research`` in the researcher row's ``write``: the report Write of
    the pass case is blocked, so the pass leans on the row."""
    report = root / ".factory" / "research" / "2026-11-27-topic.md"
    _launch, plugin = helpers.launch_copy(tmp_path)
    walls = plugin / "py" / "vsdd" / "policy" / "walls.toml"
    text = walls.read_text(encoding="utf-8")
    row_at = text.index('["vsdd-factory:researcher"]')
    write_at = text.index('write = ["research"]', row_at)
    walls.write_text(text[:write_at] + text[write_at + len('write = ["research"]'):], encoding="utf-8")
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Write",
        "session_id": "sess-skills-tools-break",
        "agent_id": "agent-k3b",
        "agent_type": CALLER,
        "cwd": str(root),
        "permission_mode": "default",
        "tool_input": {"file_path": str(report)},
    }
    result = helpers.launch(
        "sh", _launch, ["hook", "gate"], root,
        stdin_text=json.dumps(payload),
        env={"VSDD_EVENTS_DIR": str(root / ".factory" / "local" / "events")},
    )
    assert result.returncode == 2, (result.stdout, result.stderr)  # launch.sh: a block is 10 -> 2
    assert "write-scopes/class_not_granted" in result.stderr, result.stderr
