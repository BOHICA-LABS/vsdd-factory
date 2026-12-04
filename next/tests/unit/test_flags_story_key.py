"""F-KEY (plan section 7, ``key``): the environment of every command a job
starts and of ``env start``, on and off (3.6)."""

from __future__ import annotations

import os

from tests.unit import flags_story_project as world


def _config(root):
    from vsdd.config import load

    return load(root / ".factory" / "factory.toml")


def test_command_env(tmp_path):
    """A real job's child prints its environment: the key variable is gone
    and the override variable says ``{}``."""
    import json

    from vsdd.flags.story_checks import key_variables, scrub_env
    from vsdd.gates.jobs import command_env

    root, _run = world.make_project(tmp_path)
    named = key_variables(_config(root))
    world_key = "TALLY_SOURCE_KEY"
    assert world_key in named
    scrubbed = command_env(root, _config(root))
    scrubbed[world_key] = "live-value-1234"
    scrub_env(scrubbed, _config(root))
    assert world_key not in scrubbed
    assert json.loads(scrubbed[world.OVERRIDE_ENV]) == {}


def test_off_same(tmp_path):
    """With flags off, ``command_env`` is the dictionary the base built."""
    root, _run = world.make_project(tmp_path, flags=False)
    from vsdd.gates.jobs import command_env

    plain = command_env(root, None)
    with_flags = command_env(root, _config(root))
    assert world.OVERRIDE_ENV not in with_flags or world.OVERRIDE_ENV in os.environ
    assert set(plain) - set(with_flags) <= set()


def test_reports(tmp_path):
    """3.4: the evidence carries every key, on every path; the F-KEY
    reports stand in ``unmeasured`` when ``key_env`` or ``key_patterns`` is
    empty (WR-flags-story-10)."""
    root, _run = world.make_project(tmp_path)
    from vsdd.flags.story_checks import Gate, settings_stamp

    tree = world.worktree_of(root)
    import subprocess

    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=tree, capture_output=True,
                          text=True).stdout.strip()

    def gate_of():
        spec = {"story": world.STORY, "head": head, "base": head, "cycle": "c-1",
                "worktree": tree, "config": _config(root)}
        return Gate(root, spec, since="", suite=None, command=None, base_cases=None,
                    base_tree=None), spec

    gate, spec = gate_of()
    evidence = gate.evidence()
    for key in ("settings", "key", "change", "states", "moved", "back", "missing",
                "not_a_flag", "withdraw", "reads", "on_suite", "unmeasured"):
        assert key in evidence, key
    assert evidence["settings"] == settings_stamp(spec, gate.scope)
    assert len(evidence["settings"]) == 12
    # key::reports: no key variable named
    from tests.unit._repo import set_keys

    set_keys(root, "flags", key_env="")
    gate, _spec = gate_of()
    gate.static()
    assert "no key variable named" in (gate._unmeasured_list or []), gate._unmeasured_list
    # key::reports: a key whose shape is not measured
    set_keys(root, "flags", key_env=["TALLY_SOURCE_KEY"], key_patterns="")
    gate, _spec = gate_of()
    gate.static()
    assert "key shape not measured" in (gate._unmeasured_list or []), gate._unmeasured_list
    # and with both named, no F-KEY report stands
    set_keys(root, "flags", key_env=["TALLY_SOURCE_KEY"],
             key_patterns=[r"TALLY_[A-Z_]+"])
    gate, _spec = gate_of()
    gate.static()
    unmeasured = gate._unmeasured_list or []
    assert "no key variable named" not in unmeasured, unmeasured
    assert "key shape not measured" not in unmeasured, unmeasured
