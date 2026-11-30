"""N5 (plan widen/wave-3 wf-plan.md 4): the script's word and the tool's
word agree. The dumped records of the plan's scenarios, stored the way the
step-results rule stores them, rebuild through ``vsdd.state.verdicts.rebuild``
to the verdict the script itself reported — at the ``plan`` perimeter, for the
``plan`` workflow, subject ``''``. Both units are on this tree: verdicts-rest
stands below wf-plan. Standard library only, plus the shipped package.
"""

import json
import subprocess
from pathlib import Path

import pytest

NEXT = Path(__file__).resolve().parents[2]
SCENARIO = NEXT / "tests" / "workflows" / "plan_scenario.mjs"

# The scenarios the cross test rebuilds (x1): the clean first pass, a fix the
# review drove (the plan re-measured on the new sha and items), the cap with
# arbitration, a dispute ruled not_defect, and a coverage gap.
SCENARIOS = ["clean", "reviewFixed", "theCap", "disputed", "coverageGap"]

FIELDS = ("outcome", "reason", "passes", "rounds_used", "head", "coverage_missing")


def _dump(name: str) -> dict:
    proc = subprocess.run(
        ["node", str(SCENARIO), "dump", name],
        cwd=NEXT, capture_output=True, text=True, timeout=300,
    )
    assert proc.returncode == 0, f"dump {name} failed:\n{proc.stdout}\n{proc.stderr}"
    return json.loads(proc.stdout)


def _records(dumped: dict) -> list[dict]:
    """Each dumped result that carries a step identity, stored as the
    step-results rule stores it: the result plus the runner's own
    ``agent_type``, ``worktree_head`` and ``agent_id``."""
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

    dumped = _dump(name)
    assert dumped["error"] is None, f"{name}: {dumped['error']}"

    def changed(since: str, head: str):
        return None

    rebuilt = verdicts.rebuild(
        _records(dumped),
        subject=dumped["subject"],
        cap=dumped["cap"],
        waived=dumped["waived"],
        acs=dumped["items"],
        changed=changed,
        perimeter="plan",
        workflow="plan",
    )
    assert rebuilt["skipped"] == [], f"{name}: records the tool skips: {rebuilt['skipped']}"
    loops = rebuilt["loops"]
    assert len(loops) == len(dumped["verdicts"]), (
        f"{name}: the tool rebuilt {len(loops)} loops for the script's "
        f"{len(dumped['verdicts'])}"
    )
    for entry, loop in zip(dumped["verdicts"], loops):
        verdict = loop["verdict"]
        for field in FIELDS:
            assert verdict[field] == entry[field], (
                f"{name}: field {field}: rebuild {verdict[field]!r} != "
                f"script {entry[field]!r}"
            )
