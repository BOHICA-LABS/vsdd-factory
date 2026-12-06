"""The cross test of ``survey-build`` (provider) and ``wf-spec`` (consumer): RW S1c and S1d
with N7's ``unit_tree`` (wave-3 ORDER.md 6.1 row 7, 6.4).

Written by the consumer against the promises; it runs when both units are on the trunk.
The skip predicate is survey-build's own code, never a symptom of this unit: the staged
frame reads ``config.frame.ui`` and ``config.frame.scenario_rounds_used`` (S1c/S1d), and
``worktrees.unit_tree(root, "spec", "")`` answers the project root (N7, survey-build 3.5).
While either is absent, every test skips, naming the unit and the promise.

The records this test stores carry the step names and the item spelling the shipped
script dispatches (``review-<part>-l1-p<k>``, items as the gate's ``metrics.items``
prints them, under ``.factory/``).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

NEXT = Path(__file__).resolve().parents[2]


def _spec_project(tmp_path: Path) -> Path:
    """The project the spec run works in: one open product cycle, brief
    approved, and the specification files the spec gate's full scope reads
    planted here — the test's own arrangement, not survey-plan's fixture's
    (widen-survey-build-r3-C1-7: on the bare fixture the gate answers
    ``nothing to check: no file in the full scope``). The planted set is
    what the dumped fresh run's review passes cover, so the verdict
    converges: the domain file and the holdout scenario, both registered
    artifact kinds."""
    from tests.unit import survey_plan_project
    from tests.unit.state_fixtures import spec_file

    root = survey_plan_project.make(tmp_path)
    spec_file(root, ".factory/specs/product/domain/DC-1.md",
              "---\ntitle: The domain\n---\n\n## Domain\nEverything is here.\n")
    spec_file(root, ".factory/holdout/HS-001.md",
              "---\nid: HS-001\ntitle: The scenario\nstatus: active\n"
              "contracts: []\ncategory: ui\nmust_pass: true\n---\n\n"
              "## The scenario\nIt holds.\n")
    return root


@pytest.fixture
def spec_run(tmp_path: Path):
    """A real ``survey spec`` with its answer and run id."""
    from tests.unit import survey_plan_project as spp

    root = _spec_project(tmp_path)
    key = spp.caller_key(root)
    code, out, err = spp.vsdd(root, "survey", "spec", "--wait", "540", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the survey refused: {code} {err}"
    answer = json.loads(out)
    assert answer.get("run_id"), f"the survey opened no run: {out[:200]}"
    return root, key, answer


def _survey_build_or_skip(root: Path, answer: dict) -> Path:
    """The project root when survey-build's promises hold, else the skip, naming them.

    The skip names survey-build's own absent code alone: the staged frame keys. A
    ``unit_tree`` that answers for the spec workflow's subject is survey-build 3.5's
    promise (N7), and its refusal, once the code is present, is a failure, never a
    skip — a skip here would turn N7's failure into the very symptom the finding
    named (WR-wf-spec-13)."""
    frame = (answer.get("config") or {}).get("frame") or {}
    if not (isinstance(frame.get("ui"), bool) and "scenario_rounds_used" in frame):
        pytest.skip("survey-build (S3): the spec frame's staged-done reading "
                    "(RW S1c/S1d: config.frame.ui, config.frame.scenario_rounds_used) is not built")
    from vsdd.state import worktrees

    if not hasattr(worktrees, "unit_tree"):
        pytest.skip("survey-build (S3): worktrees.unit_tree (N7, RW S1) is not built")
    return worktrees.unit_tree(root, "spec", "")


def test_unit_tree_stores_a_located_finding(spec_run, tmp_path: Path) -> None:
    """N7: ``worktrees.unit_tree(root, "spec", "")`` is the project root, so a located
    finding of the review step, sent through ``run_hook``, is stored and not refused
    ``step-results/tree_unknown`` (ORDER.md 6.4)."""
    from tests.hooks.runner_helpers import run_hook
    from tests.hooks.test_runner import base_env
    from tests.hooks.origin_steps import SHIPPED_ROW
    from tests.hooks.test_step_results import ROW
    from vsdd.state import worktrees as worktrees_mod
    from vsdd.state import steps as steps_mod

    root, key, answer = spec_run
    tree = _survey_build_or_skip(root, answer)
    run_id = answer["run_id"]
    # The finding cites a specification file the arrangement plants (a
    # registered artifact kind on disk), so the grounding check locates it
    # (widen-survey-build-r3-C1-7).
    finding = {
        "key": "code:specs:x1", "title": "a located finding", "severity": "high",
        "category": "code", "scope": "spec", "owner": "product-owner",
        "location": {"path": ".factory/specs/product/domain/DC-1.md"},
        "spec_ref": "BC-1", "repro": "read it", "observed": "wrong", "expected": "right",
    }
    record = {
        "step": {"run": run_id, "workflow": "spec", "subject": "", "name": "review-product-l1-p1",
                 "attempt": 1, "method": "review-specs", "loop": 1, "pass": 1},
        "status": "done", "summary": "", "head": "h1", "gates": [],
        "data": {"reviewed_sha": "h1", "findings": [finding], "claim_checks": [], "coverage": [
            {"item": ".factory/specs/product/domain/DC-1.md", "state": "checked", "note": "ok"},
        ]},
    }
    payload = {
        # PreToolUse: the step-results rule's own event
        # ((("PreToolUse", ("StructuredOutput",))), hooks/registry.py) — a
        # PostToolUse call is answered by no rule and stores nothing (the
        # arrangement hunk named to survey-build by widen-survey-build-r3-C1-7).
        "hook_event_name": "PreToolUse", "tool_name": "StructuredOutput",
        "session_id": "sess-wf-spec-cross", "agent_type": "vsdd-factory:adversary",
        "agent_id": "agent-9", "cwd": str(root),
        "tool_input": record,
    }
    env = base_env(root)
    env.update({"VSDD_CALLER": key})
    # The gate lane with the step-results row, as the rule's own tests call
    # it (test_step_results.call): the "step-results" mode alone ran no rule
    # and stored nothing (the arrangement hunk named to survey-build by
    # widen-survey-build-r3-C1-7).
    hooked = run_hook(payload, "gate", entries=(SHIPPED_ROW, ROW), env=env)
    code = hooked[0]
    assert code in (0, None), f"the step-results rule refused the record: {hooked[1:]}"
    stored = steps_mod.steps_list(root, run_id)
    assert stored, "the located finding was not stored"
    assert tree == Path(root), "N7: the spec unit's tree is not the project root"
    assert worktrees_mod.unit_tree(root, "spec", "") == Path(root)


def test_stage_done_reading(spec_run, tmp_path: Path) -> None:
    """RW S1c/S1d: after the run's records are stored, the close answers ``needs_human``
    with the decision ``spec`` opened, and the next survey's ``done`` lists ``checks`` and
    ``review`` — checks done when the ``spec`` gate passed with no step record, review
    done by the verdicts. The reading is survey-build's; the records are this unit's."""
    from tests.unit import survey_plan_project as spp
    from vsdd.state.steps import store_step

    root, key, answer = spec_run
    _survey_build_or_skip(root, answer)
    run_id = answer["run_id"]

    # ORCH-374, part 4: the specification does not converge while the
    # toolchain file an empty repository needs is absent — the run's
    # architecture stage is done, so the file stands before the close.
    toolchain = root / ".factory" / "specs" / "architecture" / "toolchain.toml"
    toolchain.parent.mkdir(parents=True, exist_ok=True)
    toolchain.write_text(
        '[commands]\ntest = "python -m pytest -q"\n'
        'test_report = "junit:report.xml"\n'
        '[paths]\ntests = ["tests/**"]\nmanifests = ["pyproject.toml"]\n',
        encoding="utf-8",
    )

    proc = __import__("subprocess").run(
        ["node", str(NEXT / "tests" / "workflows" / "spec_scenario.mjs"), "dump", "fresh"],
        capture_output=True, text=True, timeout=300,
    )
    assert proc.returncode == 0, f"dump fresh failed:\n{proc.stdout}\n{proc.stderr}"
    dumped = json.loads(proc.stdout)
    count = 0
    for loop in dumped["loops"]:
        for call in loop["calls"]:
            result = call["result"]
            if not (result.get("step") or {}).get("run"):
                continue
            record = dict(result)
            record["step"]["run"] = run_id
            record["step"]["workflow"] = "spec"
            # The toolchain file the close now asks for (ORCH-374, part 4)
            # widens the scope the dumped review answered: the reviewer
            # accounted for it, as a real pass written today would.
            data = record.get("data") or {}
            if str(record["step"].get("name", "")).startswith("review-") \
                    and isinstance(data.get("coverage"), list):
                record["data"] = dict(data, coverage=list(data["coverage"]) + [
                    {"item": ".factory/specs/architecture/toolchain.toml",
                     "state": "checked", "note": "shown"},
                ])
            # Each record keeps the subject the script emitted: '' for the run's own steps,
            # 'scenarios' for the scenario loop's. store_step keeps the field as given;
            # _literal_segment spells '' as '_' only in the path segment, never in the
            # stored record (WR-wf-spec-13).
            store_step(root, record, call["agent_type"], result.get("head") or "")
            count += 1
    assert count > 0, "the dumped fresh run stored no records"

    # The close: needs_human, with the run's decision spec opened.
    code, out, err = spp.vsdd(root, "checkpoint", "spec", "--run", run_id, "--json", key=key, tmp=tmp_path)
    assert code != 2, err
    closed = json.loads(out)
    assert closed.get("status") == "needs_human", f"the close answered {closed.get('status')!r}"
    decisions = closed.get("decisions") or []
    assert any(one.get("kind") == "spec" for one in decisions), f"no spec decision: {decisions}"

    # The person approves the specification the close decided — a survey
    # waits on the open decision until it is settled (the arrangement hunk
    # named to survey-build by widen-survey-build-r3-C1-7).
    from vsdd.state.decisions import settle_decision

    settle_decision(root, f"spec@{answer['cycle']}", "approve", [], "", "sess-spec-cross")

    # The next survey's done lists the staged names: checks and review among them.
    code, out, err = spp.vsdd(root, "survey", "spec", "--wait", "540", "--json", key=key, tmp=tmp_path)
    assert code == 0, err
    again = json.loads(out)
    done = set(again.get("done") or [])
    for name in ("checks", "review"):
        assert name in done, f"the staged-done reading lacks {name}: {sorted(done)}"
