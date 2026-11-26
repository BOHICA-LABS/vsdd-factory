"""The story workflow's node scenarios and the verdict cross test (plan step-6 story-workflow.md 7).

``test_story_scenarios_pass_in_node`` runs the .mjs scenario suite, so a pytest run covers the
shipped ``plugins/vsdd-factory/workflows/story.js`` on every path of the plan's 3.5. The cross test
dumps six scenarios and rebuilds each verdict from the step records the way the tool does
(``vsdd.state.verdicts.rebuild``), which is the meeting of the script's word and the stored records
(D19). Standard library only, plus the shipped package.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

NEXT = Path(__file__).resolve().parents[2]
SCENARIO = NEXT / "tests" / "workflows" / "story_scenario.mjs"

# The fresh scenarios the cross test dumps (D19): the clean path, a test finding fixed by the
# test-writer then the implementer, a coverage gap, a dispute ruled not_defect, the cap, and a
# repair that adds a file, so a loop 2. review_stale is left out: delivery data names no head (D17).
SCENARIOS = ["clean", "testFindingFirst", "coverageGap", "disputed", "theCap", "conflictRepaired"]


def _node() -> str:
    node = shutil.which("node")
    if not node:
        raise AssertionError("node is not on PATH; the story scenarios cannot run")
    return node


def test_story_scenarios_pass_in_node() -> None:
    proc = subprocess.run(
        ["node", "--test", "tests/workflows/story.test.mjs"],
        cwd=NEXT,
        capture_output=True,
        text=True,
        timeout=600,
    )
    out = (proc.stdout + proc.stderr)[-8000:]
    assert proc.returncode == 0, f"node story tests failed:\n{out}"


def _dump(node: str, name: str) -> dict:
    proc = subprocess.run(
        ["node", str(SCENARIO), "dump", name],
        cwd=NEXT,
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert proc.returncode == 0, f"dump {name} failed:\n{proc.stdout}\n{proc.stderr}"
    return json.loads(proc.stdout)


def _records(dumped: dict) -> list[dict]:
    """Each dumped result that carries a step identity, stored as the step-results rule stores
    it: the result plus the runner's own ``agent_type``, ``worktree_head`` and ``agent_id``
    (rules/step-results.md 2 and 5)."""
    records = []
    for n, call in enumerate(dumped["calls"]):
        result = call["result"]
        if not (result.get("step") or {}).get("run"):
            continue
        record = dict(result)
        record["agent_type"] = call["agent_type"]
        record["worktree_head"] = result.get("head") or ""
        record["agent_id"] = f"ag-{n}"
        records.append(record)
    return records


@pytest.mark.parametrize("name", SCENARIOS)
def test_script_records_rebuild_to_the_script_verdict(name: str) -> None:
    from vsdd.state import verdicts

    dumped = _dump(_node(), name)
    table = dumped["changed"]

    def changed(since: str, head: str):
        return table.get(f"{since}..{head}")

    rebuilt = verdicts.rebuild(
        _records(dumped),
        subject=dumped["subject"],
        cap=dumped["cap"],
        waived=dumped["waived"],
        acs=dumped["acs"],
        changed=changed,
    )
    assert rebuilt["skipped"] == [], f"{name}: records the tool skips: {rebuilt['skipped']}"
    loops = rebuilt["loops"]
    assert len(loops) == len(dumped["verdicts"]), (
        f"{name}: the tool rebuilt {len(loops)} loops for the script's {len(dumped['verdicts'])}"
    )
    for entry, loop in zip(dumped["verdicts"], loops):
        verdict = loop["verdict"]
        for field in ("outcome", "reason", "passes", "rounds_used", "head", "coverage_missing"):
            assert verdict[field] == entry[field], (
                f"{name}: loop {entry['loop']} field {field}: "
                f"rebuild {verdict[field]!r} != script {entry[field]!r}"
            )
    every_converged = all(entry["outcome"] == "converged" for entry in dumped["verdicts"])
    assert rebuilt["chain"] is every_converged, f"{name}: chain {rebuilt['chain']}"
