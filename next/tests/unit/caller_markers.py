"""The one caller-marker writer of the test suite (RS P5; plan
widen/wave-4/origin-refusals.md 3.5).

A test takes its markers from here, directly or through the builders that
call :func:`write` — ``story_ready.write_caller``,
``gate_project._write_caller``, ``state_fixtures.caller_marker`` — and never
writes a marker file by hand. The verdict travels in the marker's ``origin``
object, exactly the six keys the runner writes for the rule
``script-origin``.
"""

from __future__ import annotations

import secrets

__all__ = ["shipped", "verdict", "write"]


def shipped(run: str = "wf_test") -> dict:
    """The shipped verdict a step of a shipped run carries (the six keys,
    ``state`` shipped)."""
    return verdict("shipped", run=run)


def verdict(state: str, **keys) -> dict:
    """One verdict of ``state``; a key not given is empty. ``keys`` holds
    ``run``, ``workflow``, ``digest``, ``name`` as strings and ``keys`` as
    a list. The shape is the runner's own — ``hooks.origin.verdict`` — read,
    never retyped (the fence's one-home rule)."""
    from vsdd.hooks.origin import verdict as runner_verdict

    return runner_verdict(state, run=keys.get("run", ""), first=keys)


def write(root, *, session_id, agent_id: str = "", agent_type: str = "", cwd=None,
          origin=shipped()) -> str:
    """One caller marker written through the runner's own writer; returns
    the key a ``VSDD_CALLER`` carries. ``origin=None`` writes a marker with
    no verdict at all — a call the rule never judged."""
    from vsdd.hooks.caller import write_marker

    class _Context:
        pass

    context = _Context()
    context.session_id = session_id
    context.agent_id = agent_id
    context.agent_type = agent_type
    context.cwd = str(cwd or root)
    context.origin = origin
    key = secrets.token_hex(16)
    write_marker(context, key, root)
    return key
