"""The seam of promise P14 (plan artifacts-rule 4, ``x::``): the hook core's
``Ctx.new_content`` and ``vsdd.hooks.edits.result`` are one computation, and
the gate-guard rule judges a settings edit by it. Written by the consumer;
first run when both units are on one stack."""

from __future__ import annotations

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from vsdd.hooks import edits, registry
from vsdd.hooks.model import Ctx

ROW = {row.id: row for row in registry.RULES}["artifacts"]
GG_ROW = {row.id: row for row in registry.RULES}["gate-guard"]

SETTINGS = {"file_path": "{root}/.claude/settings.json"}


def ctx_for(project, tool, tool_input):
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": tool,
        "session_id": "sess_x",
        "cwd": str(project),
        "tool_input": tool_input,
    }
    return Ctx(payload, base_env(project), "gate", str(project))


def test_x1_property_equals_result(tmp_path):
    """For the tools the rule runs on, ``Ctx.new_content`` is
    ``edits.result`` of the same call; a fault is raised again at each read."""
    target = tmp_path / "doc.md"
    target.write_text("hello world\n", encoding="utf-8")
    for tool, tool_input in (
        ("Write", {"file_path": str(target), "content": "written\n"}),
        (
            "Edit",
            {"file_path": str(target), "old_string": "world", "new_string": "there"},
        ),
    ):
        ctx = ctx_for(tmp_path, tool, tool_input)
        assert ctx.new_content == edits.result(tool, tool_input, ctx.target)
    absent = ctx_for(
        tmp_path, "Edit", {"file_path": str(target), "old_string": "nope", "new_string": "x"}
    )
    with pytest.raises(edits.EditUnreadable):
        absent.new_content
    with pytest.raises(edits.EditUnreadable):
        absent.new_content  # raised again at each read, from the cache


def _settings_run(project, old, new):
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Edit",
        "session_id": "sess_x",
        "cwd": str(project),
        "tool_input": {
            "file_path": str(project / ".claude" / "settings.json"),
            "old_string": old,
            "new_string": new,
        },
    }
    return helpers.run_hook(payload, "gate", entries=(GG_ROW,), env=base_env(project))


def test_x2_gate_guard_settings_edit(tmp_path):
    """GG-4: a main session's settings Edit is judged by its result."""
    project = helpers.make_project(tmp_path)
    settings = project / ".claude" / "settings.json"
    settings.parent.mkdir(parents=True, exist_ok=True)
    settings.write_text('{"a": 1}\n', encoding="utf-8")
    code, out, err = _settings_run(project, '"a": 1', '"a": 2')
    assert code == 0, out + err
    # the second edit keeps the settings file valid JSON: the switch lands
    # inside the one object (WR-artifacts-rule-2)
    code, out, err = _settings_run(project, '"a": 1', '"disableAllHooks": true')
    assert code == 10, out + err
    assert "gate-guard/settings_disables" in out + err
    code, out, err = _settings_run(project, '"absent": 1', '"a": 2')
    assert code == 10, out + err
    assert "gate-guard/settings_unmeasured" in out + err


def test_x3_fixture_rule_reads_new_content(tmp_path):
    """A fixture rule reading ``ctx.new_content`` sees the text after the
    edit, through the real runner."""
    project = helpers.make_project(tmp_path)
    target = project / "doc.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("before\n", encoding="utf-8")
    seen: list[str] = []

    def check(ctx, cfg):
        seen.append(ctx.new_content)
        return None

    module = helpers.rule_module("x3_new_content", check)
    entries = helpers.entries_for(
        (
            "x3-new-content",
            "x3_new_content",
            {
                "module": "vsdd.rules.x3_new_content",
                "on": (("PreToolUse", ("Edit",)),),
            },
        )
    )
    assert module is not None
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Edit",
        "session_id": "sess_x3",
        "cwd": str(project),
        "tool_input": {
            "file_path": str(target),
            "old_string": "before",
            "new_string": "after",
        },
    }
    code, out, err = helpers.run_hook(payload, "gate", entries=entries, env=base_env(project))
    assert code == 0, out + err
    assert seen == ["after\n"]
