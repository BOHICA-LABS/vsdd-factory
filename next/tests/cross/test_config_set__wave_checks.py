"""The cross test of ``config-set`` and ``wave-checks`` (P12): the keys
``commands.{lint_report,format_report,scan_report,fidelity}`` are strings,
default empty, and ``vsdd config set`` writes the one the fidelity check
runs. Written through both units' real entry points: ``vsdd config set``
and ``vsdd.gates.checks.fidelity``."""

import json
import os
import pty
import subprocess
from pathlib import Path

import pytest

from tests.unit import wave_checks_project as sample


def _config_set_available() -> bool:
    try:
        import vsdd.state.cmd_config_set  # noqa: F401 - the provider's module
    except ImportError:
        return False
    return True


pytestmark = pytest.mark.skipif(
    not _config_set_available(),
    reason="config-set is not on this stack (P12: config set writes "
           "commands.fidelity; the fidelity check reads it)")


def _config_set(ns, *args, home=None):
    bin_vsdd = (Path(__file__).parents[2] / "plugins" / "vsdd-factory" / "bin" / "vsdd")
    env = {"HOME": str(home or ns.root.parent), "PATH": os.environ["PATH"]}
    master, slave = pty.openpty()  # config set is a person's command
    try:
        done = subprocess.run(
            [str(bin_vsdd), "-C", str(ns.root), "config", "set", *args, "--json"],
            capture_output=True, text=True, env=env, timeout=300, stdin=slave)
    finally:
        os.close(master)
        os.close(slave)
    assert done.returncode == 0, done.stderr
    payload = json.loads(done.stdout)
    assert payload["ok"] is True and payload["state"] == "set", payload


def test_fidelity_key_round_trip(tmp_path):
    """P12 and U6/R2 in one flow: ``vsdd config set commands.fidelity``
    writes the key, the loader reads it back, and the fidelity check is due
    by the command alone, passes on exit 0, and fails on exit 1."""
    ns = sample.project(tmp_path)
    from vsdd.config import load

    assert ns.scope.config.command("fidelity") == ""  # the default is empty
    _config_set(ns, "commands.fidelity", "true", home=tmp_path)
    ns.scope.config = load(Path(ns.root) / ".factory" / "factory.toml")
    assert ns.scope.config.command("fidelity") == "true"

    measured = sample.run(ns, only="fidelity")
    assert "fidelity" not in measured.metrics["skipped"]
    assert measured.passed, measured.failures

    _config_set(ns, "commands.fidelity", "exit 1", home=tmp_path)
    ns.scope.config = load(Path(ns.root) / ".factory" / "factory.toml")
    measured = sample.run(ns, only="fidelity")
    assert not measured.passed
    assert measured.failures == ["fidelity: commands.fidelity failed (exit 1)"]


def test_facade_story_is_due(tmp_path):
    """U6 through the real Config: a ``facade`` story — the kind decides, an
    ``impl_method`` alone does not (WR-wave-checks-14) — makes the check due,
    and the command set through ``config set`` runs for it; without the
    command the due check fails with the remedy, it is never skipped. The
    method is overridden as T8's row has it, so the kind alone decides: the
    fixture's builder fills ``service-clone``, which cannot tell the kind
    rule from the method rule."""
    fields = {"kind": "facade", "impl_method": "fix-findings"}
    ns = sample.project(tmp_path / "due", story_fields=dict(fields))
    _config_set(ns, "commands.fidelity", "true", home=tmp_path)
    from vsdd.config import load

    ns.scope.config = load(Path(ns.root) / ".factory" / "factory.toml")
    measured = sample.run(ns, only="fidelity")
    assert measured.passed, measured.failures
    assert "fidelity" not in measured.metrics["skipped"]

    unset = sample.project(tmp_path / "unset", story_fields=dict(fields))
    measured = sample.run(unset, only="fidelity")
    assert "fidelity" not in measured.metrics["skipped"], measured.metrics
    assert not measured.passed
    assert measured.failures == [
        "fidelity: commands.fidelity is not configured, and the check is due: "
        "set it in .factory/factory.toml"], measured.failures
