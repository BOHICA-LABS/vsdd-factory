"""The ``skill`` row (ORCH-396) through the real runner, the real rule table
and the real plugin tree.

No stand-in: every call runs ``hook_main.run`` in gate mode with the shipped
registry's own rows, and the plugin the rule reads is the plugin these tests
live in. Every shipped skill and workflow of the tree is approved by name
(the folders are read, never a list typed twice), the one real call on
record is approved, every malformed or foreign input of NO_PERMIT_INPUTS
gets no permit and no word from any other rule, nothing is permitted at
``off``, the callers split the way the row reads them, and the generated
``hooks.json`` names the tool in its ``PreToolUse`` matcher alone.
"""

from __future__ import annotations

import json
import re

import pytest

from tests.hooks import runner_helpers as helpers

PLUGIN = helpers.PLUGIN

#: The one real call on record (smoke-real-1, probe 10, 2026-12-04): a
#: session that typed ``/vsdd-factory:story S-1.01`` called the tool
#: ``Skill`` with this input before it called ``Workflow``, and was refused.
SEEN = {"skill": "vsdd-factory:story", "args": "S-1.01"}

NO_PERMIT_INPUTS = (
    {"skill": "other:status"},  # another plugin's skill
    {"skill": "vsdd-factory:absent"},  # a name that is no shipped file
    {"skill": "status"},  # a bare name
    {"skill": "vsdd-factory:../skills/status"},  # a path part in the stem
    {"skill": "vsdd-factory:Status"},  # a capital in the stem
    {"skill": "vsdd-factory:status/../status"},  # a path part behind a stem prefix
    {"skill": ""},  # an empty name
    {"skill": 3},  # a name that is no string
    {},  # an empty input
    {"skill": "vsdd-factory:status", "script": "return 1"},  # an extra field
    {"skill": "vsdd-factory:status", "args": 3},  # args that is no string
    {"skill": "vsdd-factory:status", "args": None},  # a null args is carried, not absent
)

CALLERS = (
    ("vsdd-factory:implementer", "a1", "status", True),  # a plugin agent, a skill
    ("vsdd-factory:implementer", "a1", "story", False),  # a workflow's name, an agent
    ("vsdd-factory:clerk", "a1", "status", False),  # a tool-only row
    ("workflow-subagent", "a1", "status", False),  # an agent outside the plugin's rows
    ("other", "a1", "status", False),  # an unlisted agent
    ("", "a1", "story", False),  # an agent_id with no agent_type is no main session
)


def _shipped_skills():
    return sorted(path.parent.name for path in PLUGIN.glob("skills/*/SKILL.md"))


def _shipped_workflows():
    return sorted(path.stem for path in PLUGIN.glob("workflows/*.js"))


def _call(tmp_path, scope, tool_input, caller="", agent_id=None):
    root = helpers.make_project(tmp_path, story="S-1.02")
    (root / ".factory" / "factory.toml").write_text(
        f"schema = 1\n[hooks.rules.auto-allow]\nscope = \"{scope}\"\n",
        encoding="utf-8",
    )
    payload = helpers.payload("PreToolUse/auto-allow-skill.json")
    payload["cwd"] = str(root)
    payload["tool_input"] = tool_input
    if caller:
        payload["agent_type"] = caller
    if caller or agent_id:
        payload["agent_id"] = agent_id or "a1"
    env = {
        "VSDD_FACTORY_ROOT": str(root),
        "VSDD_EVENTS_DIR": str(root / ".factory" / "events"),
        "HOME": str(tmp_path),
    }
    code, out, err = helpers.run_hook(payload, "gate", env=env)
    decision = None
    if out.strip():
        specific = json.loads(out).get("hookSpecificOutput", {})
        decision = (
            specific.get("permissionDecision"),
            specific.get("permissionDecisionReason", ""),
        )
    return code, decision, out, err


def test_the_shipped_names_are_there():
    """The walk is not empty and holds the names the row is judged by; no
    stem names both a shipped skill and a shipped workflow (the skill is
    looked for first)."""
    skills, workflows = _shipped_skills(), _shipped_workflows()
    assert "status" in skills and "story" in workflows, (skills, workflows)
    assert not set(skills) & set(workflows), "a stem names a skill and a workflow"


@pytest.mark.parametrize("stem", _shipped_skills())
def test_every_shipped_skill_main(tmp_path, stem):
    code, decision, out, err = _call(tmp_path, "core", {"skill": f"vsdd-factory:{stem}"})
    assert code == 0, err
    assert decision is not None and decision[0] == "allow", (out, err)
    assert "skill" in decision[1], (out, err)


@pytest.mark.parametrize("stem", _shipped_workflows())
def test_every_shipped_workflow_main(tmp_path, stem):
    code, decision, out, err = _call(
        tmp_path, "core", {"skill": f"vsdd-factory:{stem}", "args": "S-1.02"}
    )
    assert code == 0, err
    assert decision is not None and decision[0] == "allow", (out, err)
    assert "skill" in decision[1], (out, err)


def test_the_observed_call(tmp_path):
    code, decision, out, err = _call(tmp_path, "core", dict(SEEN))
    assert code == 0, err
    assert decision is not None and decision[0] == "allow", (out, err)
    assert "skill" in decision[1], (out, err)


@pytest.mark.parametrize("tool_input", NO_PERMIT_INPUTS)
def test_no_permit(tmp_path, tool_input):
    code, decision, out, err = _call(tmp_path, "core", tool_input)
    assert code == 0, err
    assert decision is None and out.strip() == "", (out, err)


def test_nothing_at_off(tmp_path):
    code, decision, out, err = _call(tmp_path, "off", {"skill": "vsdd-factory:status"})
    assert code == 0, err
    assert decision is None and out.strip() == "", (out, err)


@pytest.mark.parametrize("caller,agent_id,stem,allowed", CALLERS)
def test_callers(tmp_path, caller, agent_id, stem, allowed):
    code, decision, out, err = _call(
        tmp_path, "core", {"skill": f"vsdd-factory:{stem}"}, caller=caller, agent_id=agent_id
    )
    assert code == 0, err
    assert (decision is not None and decision[0] == "allow") is allowed, (caller, stem, out, err)


def test_matcher_names_the_tool_once():
    """The generated ``hooks.json`` names ``Skill`` in its ``PreToolUse``
    matcher and in no other event's."""
    hooks_json = helpers.NEXT / "plugins" / "vsdd-factory" / "hooks" / "hooks.json"
    parsed = json.loads(hooks_json.read_text(encoding="utf-8"))
    named = {}
    for event, groups in parsed["hooks"].items():
        for group in groups:
            matcher = group.get("matcher") if isinstance(group, dict) else None
            if matcher:
                named[event] = re.findall(r"(?:^|\|)(Skill)(?:\||$)", matcher)
    assert named["PreToolUse"], named
    others = {event: found for event, found in named.items() if event != "PreToolUse"}
    for event, found in others.items():
        assert not found, (event, found)
    assert sum(len(found) for found in named.values()) == 1, named
