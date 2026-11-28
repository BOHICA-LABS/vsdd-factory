"""GG-5 / WB-gate-guard-4: the homes in the core are what gate-guard reads.
The rule's own names stay as aliases and decide on the same groups; runs when
gate-guard is stacked above hook-core."""

from __future__ import annotations

import pytest

from vsdd.hooks import caller, policy, shell

pytest.importorskip("vsdd.rules.gate_guard")


def test_plugin_identity_homes_agree():
    """The rule's plugin root and name are the core's, and the program test
    answers as the rule's own copy does. WB-gate-guard-4: the three names
    are the core's objects under the rule's own names — identity, not equal
    values, so a second spelling of any of them in the rule fails here."""
    from vsdd.rules import gate_guard

    assert gate_guard.PLUGIN_ROOT is caller.PLUGIN_ROOT
    assert gate_guard.PLUGIN_NAME is caller.PLUGIN_NAME
    assert gate_guard.is_tool_program is caller.is_tool_program
    for program in ("vsdd", "/a/b/vsdd", "vsddx", ""):
        assert gate_guard.is_tool_program(program) == caller.is_tool_program(program)


def test_explain_grants_agree_with_the_rule():
    """For every row of the wall table, `grants_tool_entry(row, "explain")`
    equals the rule deciding `vsdd explain b-000000` granted — the call built
    by `tool_call` over one segment and decided through
    `decide_tool_call(call, row, walls)`, the promise of
    wave-1/gate-guard.md 3.2 (WR-hook-core-6)."""
    from vsdd.rules import gate_guard

    tables = policy.tables()
    rows = [tables.row(""), tables.row("other")]
    rows += [policy.PolicyRow(name, data, bool(data.get("spike"))) for name, data in tables.walls.items()
             if isinstance(data, dict) and name not in ("callers", "reveals")]
    call = gate_guard.tool_call(shell.parse("vsdd explain b-000000", "/").segments[0])
    for row in rows:
        decided = gate_guard.decide_tool_call(call, row, tables.walls)
        granted = decided.verdict == "granted"
        assert policy.grants_tool_entry(row, "explain") == granted, row.name
