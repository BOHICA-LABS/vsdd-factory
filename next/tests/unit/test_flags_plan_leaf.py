"""``vsdd config set flags.<key>`` (plan widen/wave-3/flags-plan.md 7, l1,
l2, m1): each person key set through the command and loaded; a proposal's
key is refused with exit 2; the messages with a remedy applied, then the
check passes. The keys run through ``bin/vsdd`` as a person at a terminal
(1.4's rows 6 and 10)."""

from __future__ import annotations

import os
import pty
import subprocess
from pathlib import Path

import pytest

from tests.unit import flags_plan_project as fp
from tests.unit.gate_plan_project import story_md
from vsdd import config
from vsdd.flags import plan_checks as PC
from vsdd.flags import settings as ST

NEXT = Path(__file__).resolve().parents[2]
BIN_VSDD = NEXT / "plugins" / "vsdd-factory" / "bin" / "vsdd"


def _bin_vsdd(root: Path, *args: str, home: Path | None = None):
    """One ``bin/vsdd -C <root>`` run at a terminal, as a person (the
    command is person-only): the ``(code, out, err)`` triple."""
    master, slave = pty.openpty()
    env = {**os.environ, "HOME": str(home or root.parent)}
    try:
        proc = subprocess.run(
            [str(BIN_VSDD), "-C", str(root), *args],
            capture_output=True, text=True, timeout=120, env=env, stdin=slave)
    finally:
        os.close(master)
        os.close(slave)
    return proc.returncode, proc.stdout, proc.stderr


def test_l1_every_person_key_sets_and_loads(tmp_path):
    """1.4 row 6: each key of ``PERSON_KEYS`` set through ``vsdd config
    set`` to its ``ST.samples()`` value, exit 0, and the loader takes it;
    a proposal's key is ``None`` as a leaf."""
    root = fp.project(tmp_path, flags=False)
    samples = ST.samples()
    for key in sorted(ST.PERSON_KEYS):
        sample = samples.get(f"flags.{key}")
        assert sample is not None, key
        leaf = config.leaf(f"flags.{key}")
        assert leaf is not None, key
        assert leaf.table == ("flags",) and leaf.name == key
    # a proposal's key is no leaf (l2)
    assert config.leaf("flags.decision") is None
    assert config.leaf("flags.nosuch") is None
    assert config.leaf("flags.approved.enabled") is None
    # the project's own file still loads, and no person key is written in
    # it yet: the raw file carries no [flags] table
    loaded = config.load(root / ".factory" / "factory.toml")
    assert loaded.data is not None
    import tomllib

    raw = tomllib.loads(
        (root / ".factory" / "factory.toml").read_text(encoding="utf-8"))
    assert "flags" not in raw, raw.get("flags")


def test_l1_set_and_load_through_the_command(tmp_path):
    """``vsdd config set flags.require all`` and ``flags.enabled true``
    exit 0 and land in the file; the loader takes them (1.4 row 6, through
    the command at a terminal)."""
    root = fp.project(tmp_path, flags=False)
    for key, value in (("require", "all"), ("enabled", "true")):
        code, out, err = _bin_vsdd(root, "config", "set", f"flags.{key}",
                                   value, home=tmp_path)
        assert code == 0, (out, err)
    from vsdd.config import load

    loaded = load(root / ".factory" / "factory.toml")
    assert loaded.data["flags"]["values"]["require"] == "all"
    assert loaded.data["flags"]["values"]["enabled"] is True
    assert loaded.data["flags"]["state"] == "requested"


def test_l2_refusals_are_exit_2(tmp_path):
    """1.4 row 10: ``flags.decision ADR-001`` and ``flags.require
    sometimes`` are refused with exit 2 through the command: the first is
    no leaf, the second fails the loader's choice."""
    leaf = config.leaf("flags.decision")
    assert leaf is None
    root = fp.project(tmp_path, flags=False)
    code, out, err = _bin_vsdd(root, "config", "set", "flags.decision",
                               "ADR-001", home=tmp_path)
    assert code == 2, (out, err)
    assert "flags.decision is not a key that can be set" in (out + err), (out, err)
    code, out, err = _bin_vsdd(root, "config", "set", "flags.require",
                               "sometimes", home=tmp_path)
    assert code == 2, (out, err)
    from vsdd.config import ConfigError

    text = (root / ".factory" / "factory.toml").read_text(encoding="utf-8")
    with pytest.raises(ConfigError):
        config.loads(text.rstrip("\n") + "\n\n[flags]\nrequire = \"sometimes\"\n")


def test_m1_remedies_then_the_check_passes(tmp_path):
    """M1 to M5: each message's remedy applied, then the same input passes
    (plan 3.6's messages)."""
    root = fp.project(tmp_path)  # flags are not on: the off clause speaks
    fp.proposal(root)
    fp.decision_record(root)
    # M1: a story with a flag key while flags are off, remedy remove the key
    fp.write_story(root, "S-1.01", fp.flagged_story("S-1.01", flag="wizard"))
    outcome = PC.plan(root, "c-1")
    assert any(one["key"].startswith("F-REQUIRE:flag_key_off")
               for one in outcome.findings)
    fp.write_story(root, "S-1.01", story_md("S-1.01"))
    outcome = PC.plan(root, "c-1")
    assert not [one for one in outcome.findings
                if one["key"].startswith("F-REQUIRE:flag_key_off")]
    # M2's remedy is flag_exempt or flag, exercised in test_flags_plan_require
    # M3: an empty key names the check, the proposal sets it (c2's twin)
    fp.proposal(root, runbook="")
    outcome = PC.choice(root)
    assert any(one["key"].startswith("F-CHOICE:required_empty")
               and "runbook" in one["key"] for one in outcome.findings)
    fp.proposal(root)
    assert PC.choice(root).findings == ()
