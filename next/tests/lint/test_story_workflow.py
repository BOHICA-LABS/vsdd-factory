"""The story workflow's node scenarios and the verdict cross test (plan step-6 story-workflow.md 7).

``test_story_scenarios_pass_in_node`` runs the .mjs scenario suite, so a pytest run covers the
shipped ``plugins/vsdd-factory/workflows/story.js`` on every path of the plan's 3.5. The cross test
dumps seven scenarios and rebuilds each verdict from the step records the way the tool does
(``vsdd.state.verdicts.rebuild``), which is the meeting of the script's word and the stored records
(D19). Standard library only, plus the shipped package.
"""

import json
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest

NEXT = Path(__file__).resolve().parents[2]
SCENARIO = NEXT / "tests" / "workflows" / "story_scenario.mjs"
PLUGIN = NEXT / "plugins" / "vsdd-factory"

# The fresh scenarios the cross test dumps (D19): the clean path, a test finding fixed by the
# test-writer then the implementer, a coverage gap, a dispute ruled not_defect, the cap, and a
# repair that adds a file, so a loop 2. review_stale is left out: delivery data names no head (D17).
# refreezeAfterRepair (story-rest): a repair round with a re-freeze in it, the widened tool's path 4.
SCENARIOS = ["clean", "testFindingFirst", "coverageGap", "disputed", "theCap", "conflictRepaired", "refreezeAfterRepair"]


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
        stdin=subprocess.DEVNULL,
    )
    out = (proc.stdout + proc.stderr)[-8000:]
    assert proc.returncode == 0, f"node story tests failed:\n{out}"


def test_story_rest_scenarios_pass_in_node() -> None:
    """The widened unit's own suite (story-rest 1.1): the tool's ci_failed and awaiting_merge
    answers, the re-freeze after a repair, the served spike, direct and the flag items."""
    proc = subprocess.run(
        ["node", "--test", "tests/workflows/story_rest.test.mjs"],
        cwd=NEXT,
        capture_output=True,
        text=True,
        timeout=600,
        stdin=subprocess.DEVNULL,
    )
    out = (proc.stdout + proc.stderr)[-8000:]
    assert proc.returncode == 0, f"node story_rest tests failed:\n{out}"


def test_story_kind_rows_match_the_schema_enum() -> None:
    """fix-story-methods-C1-1: the [[story-kind]] rows the scenario test's line reader walks are
    exactly the rows the shipped schema's kind enum names, so a row the reader loses fails there
    with its methods named."""
    schema = json.loads((PLUGIN / "schemas" / "story-unit.schema.json").read_text(encoding="utf-8"))
    kind_enum = sorted(schema["properties"]["kind"]["enum"])
    kinds = tomllib.loads((PLUGIN / "py" / "vsdd" / "policy" / "artifacts.toml").read_text(encoding="utf-8"))["story-kind"]
    assert sorted(row["id"] for row in kinds) == kind_enum


def _dump(node: str, name: str) -> dict:
    proc = subprocess.run(
        ["node", str(SCENARIO), "dump", name],
        cwd=NEXT,
        capture_output=True,
        text=True,
        timeout=300,
        stdin=subprocess.DEVNULL,
    )
    assert proc.returncode == 0, f"dump {name} failed:\n{proc.stdout}\n{proc.stderr}"
    return json.loads(proc.stdout)


def _records(dumped: dict) -> list[dict]:
    """Each dumped result that carries a step identity, stored as the step-results rule stores
    it: the result plus the runner's own ``agent_type``, ``worktree_head`` and ``agent_id``
    (rules/step-results.md 2 and 5). A call that returned nothing (a dead agent) carries no
    result at all and is skipped (WR-story-rest-10)."""
    records = []
    for n, call in enumerate(dumped["calls"]):
        result = call["result"]
        if not isinstance(result, dict) or not (result.get("step") or {}).get("run"):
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
