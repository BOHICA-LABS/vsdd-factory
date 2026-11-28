"""The cross test of wave-2 ORDER P-X1 (consumer ``config-set``, provider
``gate-guard``): row 10 of the plan's ordinary use — ``vsdd config set`` is
blocked through the Bash tool for every caller, main's model included,
while ``vsdd config --json`` passes (the class, not the command, is
person-only).

The provider's promise (wave-1 ``gate-guard``, R1 and D1):
``vsdd.rules.gate_guard.HUMAN_ONLY`` holds ``"config set"``, matched on the
longest subcommand, and the block's tag is ``gate-guard/person_only``. It
first runs when ``gate-guard`` is stacked; the reviewer reads it against the
promise until then.
"""

from __future__ import annotations

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env

SET = "vsdd config set limits.gate_minutes 90"
SHOW = "vsdd config --json"


def _payload(root, command: str, changes: dict | None = None) -> str:
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(root)
    payload["tool_input"] = {"command": command}
    payload.update(changes or {})
    return payload


def _gate(root, payload: dict) -> tuple[int, str, str]:
    return helpers.run_hook(payload, "gate", env=base_env(root))


def test_blocked(tmp_path):
    """Row 10: the main session and an implementer are blocked through the
    Bash tool, by the person-only tag; ``config --json`` passes."""
    project = helpers.make_project(tmp_path)

    code, out, err = _gate(project, _payload(project, SET))
    assert code == 10, err
    assert "gate-guard/person_only" in err, err

    implementer = _payload(project, SET, {"agent_type": "vsdd-factory:implementer"})
    code, out, err = _gate(project, implementer)
    assert code == 10, err
    assert "gate-guard/person_only" in err, err

    code, out, err = _gate(project, _payload(project, SHOW))
    assert code == 0, err
