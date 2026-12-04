"""P11: the configuration schema's top-level names are exactly the
fingerprint's two tuples (config-set provides the schema; hook-core the
tuples). Read by the reviewer against the promise; it first runs when both
units are on a stack."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from vsdd import config
from vsdd.hooks import fingerprint

NEXT = Path(__file__).resolve().parents[2]
SCHEMA = NEXT / "plugins" / "vsdd-factory" / "schemas" / "config.schema.json"

NAMES = set(fingerprint.SECTIONS) | set(fingerprint.NOT_FINGERPRINTED)


def test_tuples_partition_the_configuration():
    """The two tuples share no name, `repo` is fingerprinted, and no length
    is pinned: a later unit adds a section, and a count of the table would
    go red again under it (ORCH-69; ORCH-330)."""
    assert not set(fingerprint.SECTIONS) & set(fingerprint.NOT_FINGERPRINTED)
    assert "repo" in fingerprint.SECTIONS
    assert "repo" not in fingerprint.NOT_FINGERPRINTED
    data = config.loads("schema = 1\n").data
    for name in data:
        assert name in NAMES, name
    for name in fingerprint.SECTIONS:
        assert name in data or name in ("team", "flags", "coverage", "perf"), name


def test_schema_top_level_properties_are_the_two_tuples():
    """CS-F2's promise: the top-level properties of the configuration schema
    are exactly the 27 names of the two tuples. Requires config-set's schema
    with the four later sections; until that unit stacks, the schema knows
    fewer names and the equality is what the stack checks (WR-hook-core-6:
    a missing measure skips with a reason, it never passes silent)."""
    if not SCHEMA.is_file():
        pytest.skip("config-set's schema is not stacked yet")
    document = json.loads(SCHEMA.read_text(encoding="utf-8"))
    properties = document.get("properties", {})
    if "team" not in properties:
        pytest.skip("config-set's schema with the later sections is not stacked yet")
    assert set(properties) == NAMES, sorted(set(properties) ^ NAMES)


def test_team_added_between_two_starts_is_announced(tmp_path):
    """Plan 4's second case for this file (WR-hook-core-6): `[team] enabled =
    true` added between two session starts is announced, whatever
    `config.invalid` says about the section the loader does not know yet.
    STACK-status-1: the first start announces no change of the
    configuration — the fingerprint's notice is absent from whatever the
    start prints; it is not a silent start, because the session-briefing
    row prints the briefing on every start."""
    project = helpers.make_project(tmp_path)
    payload = {
        "hook_event_name": "SessionStart",
        "source": "startup",
        "session_id": "sess_config_set",
        "cwd": str(project),
    }
    code, out, err = helpers.run_hook(payload, "brief", env=base_env(project))
    assert code == 0, (code, out, err)
    document = json.loads(out) if out.strip() else {}
    assert "gate-bearing configuration changed" not in document.get(
        "systemMessage", ""
    ), document

    (project / ".factory" / "factory.toml").write_text(
        "schema = 1\n[team]\nenabled = true\n", encoding="utf-8"
    )
    code, out, err = helpers.run_hook(payload, "brief", env=base_env(project))
    assert code == 0, err
    document = json.loads(out)
    system = document.get("systemMessage", "")
    assert "gate-bearing configuration changed: [team]" in system, document
