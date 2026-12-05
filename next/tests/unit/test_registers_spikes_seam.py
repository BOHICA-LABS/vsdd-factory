"""The seams: the hook runner's marker, the launcher, the non-ASCII path
(plan 7, ``seam``; O10, R5, O8)."""

from __future__ import annotations

import json

import pytest

from tests.hooks import runner_helpers
from tests.hooks.runner_helpers import PLUGIN
from tests.hooks.test_runner import base_env, bash_call
from tests.unit import _repo
from tests.unit import test_registers_spikes_support as sup
from tests.unit.test_registers_spikes_support import promised_registry  # noqa: F401

LAUNCH_SH = PLUGIN / "py" / "launch.sh"

pytestmark = pytest.mark.usefixtures("promised_registry")


def test_hook_marker(tmp_path):
    """O10: the real hook runner writes the marker of a spike runner's
    ``vsdd spike`` call — with the verdict the stand-in rule sets (the
    fence's form F3; ``entries=(SHIPPED_ROW,)``) — and the rewritten
    command's key opens through the real ``py/launch.sh cli``."""
    from tests.hooks.origin_steps import SHIPPED_ROW

    root = _repo.make_project(tmp_path)
    run_id, key = sup.prepare(root)
    value = bash_call(root, f"vsdd spike open --run {run_id} --step {key} --json")
    value["agent_id"] = "a-seam"
    value["agent_type"] = "vsdd-factory:spike-runner"
    code, out, err = runner_helpers.run_hook(value, "gate", env=base_env(root),
                                             entries=(SHIPPED_ROW,))
    assert code == 0, (out, err)
    rendered = json.loads(out)["hookSpecificOutput"]["updatedInput"]["command"]
    assert rendered.startswith("VSDD_CALLER=")
    marker_key = rendered.split(" ")[0][len("VSDD_CALLER=") :]
    marker_path = root / ".factory" / "local" / "hooks" / "calls" / f"{marker_key}.json"
    assert marker_path.is_file()
    # The marker the runner wrote is the shipped shape:
    from vsdd.schema import validate

    errors = validate(
        json.loads(marker_path.read_text()),
        sup.REGISTRY["caller-marker.schema.json"],
        sup.REGISTRY,
    )
    assert not errors, errors
    # The rewritten command is what the runner executes; open runs in process
    # with the hook-written key (the stand-in registry travels with the test
    # process, finding WR-registers-spikes-6, part 8):
    code_open, opened_reply = sup.spike(
        root, "spike", "open", "--run", run_id, "--step", key, "--json",
        environ={"VSDD_CALLER": marker_key},
    )
    assert code_open == 0 and opened_reply["state"] == "opened", opened_reply
    assert opened_reply["entry"]["agent"] == "a-seam"
    # The entry the hook-marked runner opened is readable by its marker:
    from vsdd.state import spikes as spikes_lib

    mine = spikes_lib.spike_entry(root, "a-seam", "")
    assert mine is not None and mine["id"] == opened_reply["ledger_id"]

    # And the close through the real launcher, with its own hook-written
    # key — a marker is read once, so the close's command is rewritten by
    # its own hook pass. The command here is ``spike close`` on a name with
    # no entry: the one reply the base's registry row (a required verdict)
    # cannot disturb, because the refusal is spoken before any entry is
    # written.
    finding_path = tmp_path / "final.json"
    finding_path.write_text(json.dumps(sup.finding("A final finding")))
    close_value = bash_call(root, f"vsdd spike close --name nosuch --json-file {finding_path} --json")
    close_value["agent_id"] = "a-seam"
    close_value["agent_type"] = "vsdd-factory:spike-runner"
    code_hook2, out2, err2 = runner_helpers.run_hook(close_value, "gate", env=base_env(root),
                                                     entries=(SHIPPED_ROW,))
    assert code_hook2 == 0, (out2, err2)
    close_command = json.loads(out2)["hookSpecificOutput"]["updatedInput"]["command"]
    close_key = close_command.split(" ")[0][len("VSDD_CALLER="):]
    result = runner_helpers.launch(
        "/bin/sh",
        LAUNCH_SH,
        ["cli", "-C", str(root), "spike", "close", "--name", "nosuch",
         "--json-file", str(finding_path), "--json"],
        cwd=root,
        env={"VSDD_CALLER": close_key, "HOME": str(tmp_path)},
    )
    assert result.returncode == 1, (result.stdout, result.stderr)
    reply = json.loads(result.stdout)
    assert reply["state"] == "refused" and reply["reason"] == "no_open_named", reply
    assert reply["finding"] is None  # only open's refusal carries a finding


@pytest.mark.origin_refused
def test_launcher(tmp_path):
    """R5: outside an initialised project the launcher exits 2; inside one,
    a spike command that opens a run without a marker is refused by the
    dispatcher's origin gate (exit 2, ``unjudged``) — no caller is exempt;
    a spike command that names no run keeps the ``no_caller`` refusal."""
    outside = tmp_path / "plain"
    outside.mkdir()
    result = runner_helpers.launch(
        "/bin/sh", LAUNCH_SH,
        ["cli", "spike", "open", "--run", "r-x", "--step", "story/S-9.01/implement.1"],
        cwd=outside,
        env={"HOME": str(tmp_path)},
    )
    assert result.returncode == 2, (result.returncode, result.stdout, result.stderr)
    root = _repo.make_project(tmp_path / "nest")
    inside = runner_helpers.launch(
        "/bin/sh", LAUNCH_SH,
        ["cli", "-C", str(root), "spike", "open", "--run", "r-x", "--step",
         "story/S-9.01/implement.1", "--json"],
        cwd=root,
        env={"HOME": str(tmp_path)},
    )
    assert inside.returncode == 2, (inside.stdout, inside.stderr)
    reply = json.loads(inside.stdout)
    assert reply["ok"] is False and "[origin/unjudged]" in reply["error"], reply
    finding = tmp_path / "finding.json"
    finding.write_text("{}")  # the marker is read before the finding is valid
    no_run = runner_helpers.launch(
        "/bin/sh", LAUNCH_SH,
        ["cli", "-C", str(root), "spike", "record", "--id", "sp-1",
         "--json-file", str(finding), "--json"],
        cwd=root,
        env={"HOME": str(tmp_path)},
    )
    body = json.loads(no_run.stdout) if no_run.stdout.strip() else {}
    # A command that opens no run is no run command: the launcher's own
    # no_caller refusal stands, unconditionally.
    assert no_run.returncode == 1, (no_run.returncode, no_run.stdout, no_run.stderr)
    assert body.get("reason") == "no_caller", body


def test_space_and_non_ascii(tmp_path):
    """O8: a project path with a space and a non-ASCII letter opens and
    records a spike end to end."""
    root = _repo.make_project(tmp_path / "räum für werk" / "proj")
    run_id, key = sup.prepare(root, "Une question à examiner")
    env = sup.marker_for(root, cwd=root)
    code, reply = sup.spike(root, "spike", "open", "--run", run_id, "--step", key,
                            "--json", environ=env)
    assert code == 0, reply
    entry = reply["entry"]
    path = tmp_path / "the finding.json"
    path.write_text(json.dumps(sup.finding(entry["question"], ledger_id=entry["id"])))
    code2, reply2 = sup.spike(root, "spike", "record", "--id", entry["id"],
                              "--json-file", str(path), "--json",
                              environ=sup.marker_for(root))
    assert code2 == 0 and reply2["state"] == "recorded", reply2
    stored = spikes_list(root)
    assert stored[0]["answer"] == "it holds"


def spikes_list(root):
    from vsdd.state import spikes as spikes_lib

    return spikes_lib.spikes_list(root)
