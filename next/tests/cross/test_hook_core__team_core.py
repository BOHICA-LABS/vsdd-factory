"""The cross test over hook-core and team-core (promise P17, case D33-2):
``[team]`` is among the fingerprinted sections from the start, so a change
to it under ``[team]`` is announced at the next session start, and only
once.

First run on a stack that holds hook-core: the call is
``tests.hooks.runner_helpers.run_hook`` over the recorded
``SessionStart/startup`` payload in its ``brief`` mode, ``entries=()`` — no
rule row is under test here. The hook call carries the environment
``run_hook`` needs (finding WR-team-core-8): the factory root, the events
directory and the home.

The announcement is asserted on the briefing's own text — the context the
hook returns to the model and the message it returns to the person — not on
the raw output bytes, where the word ``team`` also occurs in paths."""

from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path

import pytest

from tests.hooks import runner_helpers
from tests.unit._repo import make_project, set_keys


def _base_env(root: Path) -> dict:
    return {
        "VSDD_FACTORY_ROOT": str(root),
        "VSDD_EVENTS_DIR": str(root / "events"),
        "HOME": os.environ["HOME"],
    }


def _texts(output: str) -> str:
    """The briefing's own words: the additional context and the system
    message of every JSON object the hook printed."""
    texts: list[str] = []
    for line in output.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            value = json.loads(line)
        except ValueError:
            continue
        specific = value.get("hookSpecificOutput") or {}
        context = specific.get("additionalContext")
        if isinstance(context, str):
            texts.append(context)
        message = value.get("systemMessage")
        if isinstance(message, str):
            texts.append(message)
    return "\n".join(texts)


def _announce(root: Path) -> str:
    payload = runner_helpers.payload("SessionStart/startup.json")
    payload["cwd"] = str(root)
    code, out, err = runner_helpers.run_hook(payload, "brief", entries=(), env=_base_env(root))
    assert code == 0, err
    return out


def test_a_team_change_is_announced_once(tmp_path):
    # Decided by what hook-core provides — never a blanket try/except over
    # the body: the configuration fingerprint lands with hook-core, whose
    # round above this unit runs these assertions for the first time.
    if importlib.util.find_spec("vsdd.hooks.fingerprint") is None or "team" not in getattr(
        importlib.import_module("vsdd.hooks.fingerprint"), "SECTIONS", ()
    ):
        pytest.skip("the configuration fingerprint lands with hook-core (D33-2)")
    root = make_project(tmp_path)
    first = _announce(root)  # establishes the fingerprint
    set_keys(root, "team", enabled=True)
    second = _announce(root)
    third = _announce(root)
    # The change is announced at the next start, in the briefing's own text,
    # and only once (finding WR-team-core-8: asserted on the announcement,
    # never on the raw output, where tmp_path holds the word too).
    assert _texts(first) == "" or "team" not in _texts(first), first
    assert "team" in _texts(second), second
    assert "team" not in _texts(third), third
