"""The seam through the real commands (plan spike-bounds 7, ``se``): the
opening and the record through the hook and the launcher, the dispatch's
pairing at the real ``spike open``, the kill after the claim, and the unit's
own case in ``vsdd hooks selftest``."""

from __future__ import annotations

import json
import shlex
import subprocess

from tests.hooks import test_spike_bounds_support as sup
from tests.unit.test_registers_spikes_support import promised_registry  # noqa: F401
from tests.unit import test_registers_spikes_support as rs_sup
from vsdd.hooks import admissions

# every interpolated path is quoted: the test's own temporary root may hold a
# space (finding WR-spike-bounds-9, a TMPDIR like "tmp dir é")
OPENING = "vsdd -C {root} spike open --run {run} --step story/S-9.01/implement.1 --ref integration --json"


def git(root, *args):
    made = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    assert made.returncode == 0, (args, made.stderr)
    return made.stdout


def test_step(tmp_path):
    """O2 through the real ``spike open`` and ``spike record``: the opening
    through the hook and the launcher writes the entry, the runner works, the
    finding file is written with the Write tool and recorded. Every
    interpolated path is quoted, for a temporary root with a space (finding
    WR-spike-bounds-9)."""
    root = sup.make_project(tmp_path)
    run_id, _key = rs_sup.prepare(root, "Seam step question")
    command = OPENING.format(root=shlex.quote(str(root)), run=shlex.quote(run_id))
    # the step's session keys ride on the payload (form F4), so the real
    # judge reads a shipped session and the rewrite carries its verdict
    code, reply = sup.open_as(root, command, agent_id="a-runner", run=run_id)
    assert code == 0 and reply["state"] == "opened", reply
    entry_id = reply["entry"]["id"]
    # the runner's guarded calls pass now
    code, _out, err = sup.fire(root, sup.payload(root, "Bash", {"command": "ls"}))
    assert code == 0, err
    # the finding file written with the Write tool in the temporary directory
    code, _out, err = sup.fire(root, sup.payload(root, "Write", {"file_path": "/tmp/vsdd-spike-finding.json"}))
    assert code == 0, err
    # the result call is refused until the record: once
    code, _out, _err = sup.fire(root, sup.payload(root, "StructuredOutput", {"summary": "x"}))
    assert code == 10
    finding = rs_sup.finding("Seam step question", ledger_id=entry_id)
    finding_path = root / "finding.json"
    finding_path.write_text(json.dumps(finding), encoding="utf-8")
    code, reply = sup.open_as(
        root,
        f"vsdd spike record --id {shlex.quote(entry_id)} --json-file {shlex.quote(str(finding_path))} --json",
        agent_id="a-runner",
    )
    assert code == 0 and reply["state"] == "recorded", reply
    # a recorded entry: the finish passes
    code, _out, err = sup.fire(root, sup.payload(root, "StructuredOutput", {"summary": "x"}))
    assert code == 0, err


def test_dispatch(tmp_path):
    """O4: main's dispatch of the runner records the admission; the runner's
    ``spike open --question-file`` pairs it through the real store. The
    product-owner's dispatch is the walled case: its row may read holdout, so
    the open writes the walled entry at the second place and its runner's
    finish passes (finding WR-spike-bounds-5; widen/wave-3/spike-walled)."""
    root = sup.make_project(tmp_path)
    code, _out, err = sup.fire(
        root,
        sup.payload(root, "Agent", {"subagent_type": sup.SPIKE, "prompt": "go"}, agent_id=None, agent_type=None),
        entries=(sup.ROW,),
    )
    assert code == 0, err
    request = root / "question.json"
    request.write_text(json.dumps(rs_sup.spike_request("Dispatched seam question")), encoding="utf-8")
    code, reply = sup.open_as(
        root,
        f"vsdd spike open --question-file {shlex.quote(str(request))} --json",
        agent_id="a-runner",
    )
    assert code == 0 and reply["state"] == "opened", reply
    assert reply["entry"]["asker"] == "dispatch"
    assert reply["entry"]["asker_type"] == "main"  # D8: the row's name
    # the product-owner dispatches: the pairing stores its row, whose read
    # wall does not deny holdout, so the walled entry is at the second place
    code, _out, err = sup.fire(
        root,
        sup.payload(
            root, "Agent", {"subagent_type": sup.SPIKE, "prompt": "go again"},
            agent_id="a-po", agent_type="vsdd-factory:product-owner",
        ),
        entries=(sup.ROW,),
    )
    assert code == 0, err
    request2 = root / "question-po.json"
    request2.write_text(json.dumps(rs_sup.spike_request("Product owner walls")), encoding="utf-8")
    code, reply = sup.open_as(
        root,
        f"vsdd spike open --question-file {shlex.quote(str(request2))} --json",
        agent_id="a-runner-2",
    )
    assert code == 0 and reply["state"] == "opened", reply
    assert reply["entry"]["path"].startswith(".factory/holdout/evaluations/_spikes/"), reply
    # the walled runner is held to its record like any runner: the finish is
    # refused once, and passes after the record
    code, _out, err = sup.fire(root, sup.payload(root, "StructuredOutput", {"summary": "x"}, agent_id="a-runner-2"))
    assert code == 10, err
    finding = rs_sup.finding("Product owner walls", ledger_id=reply["entry"]["id"])
    finding_path = root / "finding-po.json"
    finding_path.write_text(json.dumps(finding), encoding="utf-8")
    code, recorded = sup.open_as(
        root,
        f"vsdd spike record --id {shlex.quote(reply['entry']['id'])} "
        f"--json-file {shlex.quote(str(finding_path))} --json",
        agent_id="a-runner-2",
    )
    assert code == 0 and recorded["state"] == "recorded", recorded
    code, _out, err = sup.fire(root, sup.payload(root, "StructuredOutput", {"summary": "x"}, agent_id="a-runner-2"))
    assert code == 0, err


def test_kill_claim(tmp_path):
    """5.2: a kill after the claim and before the ledger entry: the next
    ``spike open`` gets the stored list."""
    root = sup.make_project(tmp_path)
    code, _out, err = sup.fire(
        root,
        sup.payload(root, "Agent", {"subagent_type": sup.SPIKE, "prompt": "go"}, agent_id=None, agent_type=None),
        entries=(sup.ROW,),
    )
    assert code == 0, err
    stored = admissions.asker_types(root, session_id=sup.SESSION, agent_id="a-runner")
    assert stored == [""]
    request = root / "question.json"
    request.write_text(json.dumps(rs_sup.spike_request("Killed claim question")), encoding="utf-8")
    code, reply = sup.open_as(
        root,
        f"vsdd spike open --question-file {shlex.quote(str(request))} --json",
        agent_id="a-runner",
    )
    assert code == 0 and reply["state"] == "opened", reply
    assert reply["entry"]["asker_type"] == "main"  # D8: the row's name, not ""


def test_selftest(tmp_path):
    """O6: the unit's own case in ``vsdd hooks selftest`` — the shipped
    runner's ``ls`` blocks, through the real launcher."""
    result = subprocess.run(
        [sys_executable(), "-B", str(py_path()), "hooks", "selftest", "--json"],
        cwd=str(tmp_path), capture_output=True, text=True, timeout=600,
        env={**__import__("os").environ},
    )
    assert result.returncode == 0, result.stderr[-2000:]
    data = json.loads(result.stdout)
    cases = [case for case in data["cases"] if case["rule"] == "spike-bounds"]
    assert cases, data["cases"]
    assert all(case["status"] == "blocked" for case in cases), cases
    uncovered = data.get("uncovered", [])
    assert "spike-bounds" not in uncovered, uncovered


def sys_executable():
    import sys

    return sys.executable


def py_path():
    from tests.hooks import runner_helpers as helpers

    return helpers.PLUGIN / "py" / "cli.py"
