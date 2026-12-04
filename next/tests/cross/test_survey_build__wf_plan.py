"""N1, N2 and N3 (plan widen/wave-3 wf-plan.md 4, x2), against
``survey-build`` (wave 3, S3; promise RS P9 in wave-3/ORDER.md section 6.1):
the ``clean`` records and a real passing schedule close the plan (``done``
holds ``schedule`` and ``review``), ``theCap``'s records leave it open with
``finding.plan``, and a located finding of the plan's review is stored
through the hook runner.

The run's whole setup - the seam project, the survey opening the run, the
stored records, the schedule's pass, the checkpoint's call - is the seam
test ``tests/unit/test_wf_plan_seam.py`` (``dumped_plan_run``, its s5), which
runs on every tree; this module keeps only the assertions of the promise.

The module skips, naming this unit and the promise, while ``survey-build``
is absent: its marker is the frame module N3's reading promises, which no
tree below survey-build carries. Written by wf-plan (the consumer); the
tests first run when both units are on a stack. Standard library only, plus
the shipped package.
"""

import importlib.util
import json
from pathlib import Path

import pytest

from tests.unit import survey_plan_project as spp
from tests.unit.test_wf_plan_seam import dumped_plan_run

NEXT = Path(__file__).resolve().parents[2]

#: RS P9's marker: the frame modules survey-build adds. Absent on every tree
#: below it, so the skip names the unit and the promise it waits for.
_ABSENT = importlib.util.find_spec("vsdd.state.surveys.story") is None
_REASON = (
    "survey-build (wave 3, S3) is not on this tree: promise RS P9 "
    "(stages done from the plan gate and the tool's verdict; unit_tree of "
    "'plan' is the project root) is unmet"
)

pytestmark = pytest.mark.skipif(_ABSENT, reason=_REASON)


def _dump(name: str) -> dict:
    import subprocess

    proc = subprocess.run(
        ["node", "tests/workflows/plan_scenario.mjs", "dump", name],
        cwd=NEXT, capture_output=True, text=True, timeout=300,
    )
    assert proc.returncode == 0, f"dump {name} failed:\n{proc.stdout}\n{proc.stderr}"
    return json.loads(proc.stdout)


def _step_records(dumped: dict) -> list[dict]:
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


def _rebuild(dumped: dict) -> dict:
    from vsdd.state import verdicts

    return verdicts.rebuild(
        _step_records(dumped),
        subject=dumped["subject"],
        cap=dumped["cap"],
        waived=dumped["waived"],
        acs=dumped["items"],
        changed=lambda since, head: None,
        perimeter="plan",
        workflow="plan",
    )


def test_clean_records_close_the_plan(tmp_path) -> None:
    """N1, N2: the review converged, so the checkpoint of the finished run
    holds `schedule` and `review` done and closes the plan; until N1 and N2
    land the same run ends `partial`, loudly (M2)."""
    from vsdd.state import cycles

    pieces = dumped_plan_run(tmp_path, "clean")
    root, cycle = pieces["root"], pieces["cycle"]
    answer = pieces["checkpoint"]

    # The next survey reads the stages from the plan gate's passing record
    # and the tool's verdict (RS P9 (a), (b)).
    code, out, err = spp.vsdd(root, "survey", "plan", "--json",
                              key=spp.caller_key(root), tmp=tmp_path)
    assert code == 0, (out, err)
    second = json.loads(out)
    assert "schedule" in second["done"], second["done"]
    assert "review" in second["done"], second["done"]

    # The closure reads closed: the checkpoint's close rule passed.
    closure = cycles.closure_read(root, cycle, "plan", "") or {}
    assert closure.get("state") == "closed", closure
    assert answer["status"] == "done", answer


def test_the_cap_leaves_the_plan_open_with_finding_plan(tmp_path) -> None:
    """N2: at the cap the verdict holds and opens `finding.plan`; the
    checkpoint does not close the plan on it."""
    from vsdd.state.decisions import decision_status, decisions_list

    dumped = _dump("theCap")
    rebuilt = _rebuild(dumped)
    verdict = rebuilt["loops"][-1]["verdict"]
    assert verdict["outcome"] == "blocked"
    assert verdict["reason"] == "cap"
    assert verdict["rounds_used"] >= dumped["cap"]

    pieces = dumped_plan_run(tmp_path, "theCap")
    root, cycle = pieces["root"], pieces["cycle"]

    # finding.plan: a decision of kind `finding` on the plan unit, open.
    opened = [
        qualified
        for qualified, _record in decisions_list(root, cycle=cycle, kind="finding")
        if qualified.split("@", 1)[0] == "finding.plan"
        and decision_status(root, qualified) == "open"
    ]
    assert opened, "the cap opened no finding.plan decision"
    from vsdd.state import cycles

    closure = cycles.closure_read(root, cycle, "plan", "") or {}
    assert closure.get("state") != "closed", closure


def test_a_located_finding_through_the_hook_runner_is_stored(tmp_path) -> None:
    """N3 (wave-3/ORDER.md 6.4): a located finding the plan's reviewer
    returned is stored through the hook runner; a finding that cites a file
    whose quote it does not carry is refused with `findings_ungrounded` at
    the runner's block exit 10 (hooks.md 2.2), and a finding that names no
    file is exempt from the grounding check and stored (widen-survey-build
    -r4-C1-4: the case's second half is the bad-quote refusal, measured)."""
    from tests.hooks.runner_helpers import run_hook
    from tests.hooks.test_runner import base_env
    from tests.hooks.origin_steps import SHIPPED_ROW
    from tests.hooks.test_step_results import ROW
    from tests.unit import gate_plan_project as gp
    from vsdd.state import locks
    from vsdd.state.steps import step_read

    root = gp.project(tmp_path)
    record = locks.run_begin(root, scope="plan", workflow="plan", subject="",
                             session=gp.SESSION, cycle="c-1")
    begun = record["run"]
    run_id = str(begun["id"] if isinstance(begun, dict) else begun)

    def payload_for(result: dict, agent_id: str) -> dict:
        return {
            "hook_event_name": "PreToolUse",
            "tool_name": "StructuredOutput",
            "session_id": "sess-plan-cross",
            "agent_type": "vsdd-factory:adversary",
            "agent_id": agent_id,
            "cwd": str(root),
            "tool_input": result,
        }

    def plan_result(**extra) -> dict:
        base = {
            "step": {"run": run_id, "workflow": "plan", "name": "review-adversary-l1-p1",
                     "subject": "", "attempt": 1, "method": "review-stories",
                     "loop": 1, "pass": 1},
            "status": "done", "summary": "one defect", "head": "h1", "gates": [],
            "data": {"reviewed_sha": "h1", "findings": [], "claim_checks": [],
                     "coverage": []},
        }
        base.update(extra)
        return base

    located = plan_result()
    located["data"]["findings"] = [{
        "key": "code:x", "title": "t", "severity": "high", "category": "code",
        "scope": "unit", "owner": "story-writer",
        "location": {"path": ".factory/stories/E-1/S-1.01.md"},
        "spec_ref": "BC-1.01.001", "repro": "read it", "observed": "o", "expected": "e",
    }]
    code, _err, rendered = run_hook(payload_for(located, "agent-1"), "gate",
                                    entries=(SHIPPED_ROW, ROW), env=base_env(root))
    assert code == 0, rendered
    stored = step_read(root, run_id, "plan//review-adversary-l1-p1.1")
    assert stored is not None, "a located plan finding was not stored"
    assert stored["data"]["findings"][0]["key"] == "code:x"

    ungrounded = plan_result()
    ungrounded["data"] = dict(ungrounded["data"], findings=[{
        "key": "code:y", "title": "u", "severity": "high", "category": "code",
        "scope": "unit", "owner": "story-writer",
        "location": {"path": ".factory/stories/E-1/S-1.01.md",
                     "quote": "no such line in the story file"},
        "spec_ref": "", "repro": "", "observed": "o", "expected": "e",
    }])
    # The second result is sent under the identity that holds the step
    # already: another agent's record for a stored step is refused
    # (store_step's step_exists, decision D4). Its finding cites the story
    # file with a quote the file does not carry, so the grounding check
    # fails and the rule blocks it with `findings_ungrounded` — the runner's
    # documented block exit 10 (hooks.md 2.2; the arrangement hunks named to
    # survey-build by widen-survey-build-r3-C1-6).
    code, _out, rendered = run_hook(payload_for(ungrounded, "agent-1"), "gate",
                                    entries=(SHIPPED_ROW, ROW), env=base_env(root))
    assert code == 10, rendered
    assert "findings_ungrounded" in rendered, rendered
