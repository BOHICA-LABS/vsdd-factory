"""N1 (survey-build, plan wf-feature.md 4): the ``feature`` close is the
tool's verdict's.

The real survey opens the run on the imported project, the route takes the
standard branch over a contract the import carries, the dumped records of
the scenario ``stdFresh`` are stored through the real hook runner (each a
located step result, the review carrying a located ``review-specs``
finding), and the real checkpoint then answers ``needs_human`` and opens
the ``spec`` decision. The close reads the verdict, not a step named
``review`` — no step of the run is named so.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from tests.unit.importer_layouts import legacy_project, run_import
from tests.unit.survey_plan_project import caller_key, encode

NEXT = Path(__file__).resolve().parents[2]
SESSION = "sess-feature-close"


def _vsdd(root, key, *args, home):
    from tests.unit.survey_plan_project import vsdd as run

    return run(root, *args, key=key, tmp=home)


def _dump_stdfresh() -> dict:
    proc = subprocess.run(
        ["node", str(NEXT / "tests" / "workflows" / "feature_scenario.mjs"), "dump", "stdFresh"],
        capture_output=True, text=True, timeout=300, cwd=NEXT,
    )
    assert proc.returncode == 0, f"the dump failed:\n{proc.stdout[-800:]}\n{proc.stderr[-800:]}"
    return json.loads(proc.stdout)


def _located_finding() -> dict:
    """One located ``review-specs`` finding: under the product part, severe
    enough to hear, grounded in path and repro, owned by its writer."""
    return {
        "key": "code:specs:n1", "title": "The contract names no invariant",
        "severity": "low", "category": "code", "scope": "spec",
        "owner": "product-owner",
        "location": {"path": ".factory/specs/architecture/SS-01.md", "line_start": 1, "line_end": 2},
        "spec_ref": "BC-1", "repro": "read it", "observed": "wrong", "expected": "right",
    }


def _add_legacy_domain(root: Path) -> None:
    """One legacy domain-spec file, committed before the import: the
    flat-slugs layout carries the contract but no domain file, and the
    close's gated check measures the live specification."""
    import subprocess

    path = root / ".factory" / "specs" / "domain-spec" / "entities.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "---\ntitle: entities\n---\n# entities\n\n## CAP-001: The capability\n"
        "The capability the contract specifies.\n",
        encoding="utf-8")
    subprocess.run(["git", "add", "specs/domain-spec/entities.md"],
                   cwd=root / ".factory", check=True, capture_output=True)
    subprocess.run(["git", "commit", "-qm", "test: the domain"],
                   cwd=root / ".factory", check=True, capture_output=True)


def test_standard_close_needs_human_with_spec_decision(tmp_path: Path) -> None:
    root = legacy_project(tmp_path, "flat-slugs")
    _add_legacy_domain(root)
    code, data = run_import(root)
    assert code == 0, data
    key = caller_key(root, session=SESSION)
    code, out, err = _vsdd(root, key,
                           "survey", "feature", "--request-uri", encode("The change"),
                           "--intent", "feature", "--wait", "540", "--json",
                           home=tmp_path)
    assert code == 0, f"the survey refused: {code} {err} {out[:400]}"
    answer = json.loads(out)
    run_id = answer["run_id"]
    cycle = answer["cycle"]
    assert run_id, answer

    # the route: standard, over the contract the import carries.
    delta = tmp_path / "delta.json"
    delta.write_text(json.dumps({
        "intent": "feature", "severity": "medium",
        "contracts_changed": ["BC-1.02.003"], "contracts_added": [],
        "modules": ["auth"], "critical_modules": [], "cross_repo": [],
        "ui": False, "files_estimate": 4,
    }), encoding="utf-8")
    code, out, err = _vsdd(root, key, "feature", "route", "--run", run_id,
                           "--delta-file", str(delta), "--wait", "540", "--json",
                           home=tmp_path)
    assert code == 0, f"the route refused: {err} {out[:400]}"
    assert json.loads(out)["route"] == "standard", json.loads(out)

    # the dumped stdFresh records through the real hook runner: every step's
    # result is stored under the real run, the review's finding located, and
    # the review's coverage answering for the items the project's own check
    # prints — the tool counts a pass whose reviewer covered them.
    code, out, err = _vsdd(root, key, "gate", "spec", "--cycle", cycle, "--wait", "540",
                           "--json", home=tmp_path)
    assert code == 0, f"the cross-set check refused: {err} {out[:400]}"
    _check = json.loads(out)
    live_items = [one for part in ("product", "architecture", "ux")
                  for one in ((_check.get("metrics") or {}).get("items") or {}).get(part, [])
                  if isinstance(one, str)]
    live_sha = str(_check.get("sha", ""))

    from vsdd.hooks.model import RuleEntry

    STEP_RESULTS_ROW = RuleEntry(
        id="step-results",
        on=(("PreToolUse", ("StructuredOutput",)),),
        kind="gate",
        fail="closed",
        locked=True,
        rewrites=True,
        summary="the step-results row the close test stores the dumped records through",
    )
    dumped = _dump_stdfresh()
    from tests.hooks.origin_steps import SHIPPED_ROW, session as origin_session
    from tests.hooks.runner_helpers import run_hook
    from tests.hooks.test_runner import base_env

    # the step's session, the fence's forms F3 and F4: the stand-in row sets
    # the shipped verdict and the session records judge it too, so each
    # dumped record reaches the store as a step of the shipped run.
    session_keys = origin_session(tmp_path, root, session_id=SESSION,
                                  agent_id="agent-close", run=run_id)
    stored = 0
    for call in dumped["calls"]:
        result = call["result"] or {}
        if not result.get("step"):
            continue
        if result["step"].get("workflow") != "feature":
            continue  # the child's own calls ride the same list; its store is its own
        record = json.loads(json.dumps(result))
        record["step"]["run"] = run_id
        name = str(record["step"]["name"])
        if name == "review-product-l1-p1":
            record["data"]["findings"] = [_located_finding()]
        if record["step"]["subject"] == "" and name.startswith("review-"):
            record["data"]["coverage"] = [{"item": one, "state": "checked", "note": "shown"}
                                          for one in live_items]
            record["data"]["reviewed_sha"] = live_sha
            record["head"] = live_sha
        # the harness's own gate entries name evidence this project never stored;
        # the close's gated stage measures the real gates live.
        record["gates"] = []
        payload = {
            "hook_event_name": "PreToolUse",
            "tool_name": "StructuredOutput",
            "session_id": SESSION,
            "agent_type": call["agent_type"],
            "agent_id": "agent-close",
            "cwd": str(root),
            "tool_input": record,
        }
        payload.update(session_keys)
        code, out, err = run_hook(payload, "gate", entries=(SHIPPED_ROW, STEP_RESULTS_ROW),
                                  env=base_env(root))
        assert code == 0, f"{name}: the hook runner refused the record: {out[:400]} {err[:200]}"
        stored += 1
    assert stored >= 8, f"only {stored} records stored"

    from vsdd.state.steps import steps_list

    held = [(one["step"]["name"], one["step"]["subject"]) for one in steps_list(root, run_id)]
    assert len(held) == stored, held
    code, out, err = _vsdd(root, key, "checkpoint", "feature", "--run", run_id, "--json",
                           home=tmp_path)
    assert code == 0, f"the checkpoint refused: {err} {out[:400]}"
    close_answer = json.loads(out)
    assert close_answer["status"] == "needs_human", close_answer
    assert any(one.get("kind") == "spec" for one in close_answer.get("decisions", [])), close_answer


def test_standard_close_without_review_pass_names_the_verdict(tmp_path: Path) -> None:
    """WR-wf-feature-2's guard: the fast-route hunk of ``_review_verdict``
    cannot be widened to every feature frame. A standard-route close with NO
    counted review pass is still held by the verdict, and the answer names it."""
    root = legacy_project(tmp_path, "flat-slugs")
    _add_legacy_domain(root)
    code, data = run_import(root)
    assert code == 0, data
    key = caller_key(root, session=SESSION)
    code, out, err = _vsdd(root, key,
                           "survey", "feature", "--request-uri", encode("The change"),
                           "--intent", "feature", "--wait", "540", "--json",
                           home=tmp_path)
    assert code == 0, f"the survey refused: {code} {err} {out[:400]}"
    answer = json.loads(out)
    run_id = answer["run_id"]
    cycle = answer["cycle"]

    delta = tmp_path / "delta.json"
    delta.write_text(json.dumps({
        "intent": "feature", "severity": "medium",
        "contracts_changed": ["BC-1.02.003"], "contracts_added": [],
        "modules": ["auth"], "critical_modules": [], "cross_repo": [],
        "ui": False, "files_estimate": 4,
    }), encoding="utf-8")
    code, out, err = _vsdd(root, key, "feature", "route", "--run", run_id,
                           "--delta-file", str(delta), "--wait", "540", "--json",
                           home=tmp_path)
    assert code == 0, f"the route refused: {err} {out[:400]}"
    assert json.loads(out)["route"] == "standard", json.loads(out)

    code, out, err = _vsdd(root, key, "gate", "spec", "--cycle", cycle, "--wait", "540",
                           "--json", home=tmp_path)
    assert code == 0, f"the cross-set check refused: {err} {out[:400]}"

    from vsdd.hooks.model import RuleEntry

    STEP_RESULTS_ROW = RuleEntry(
        id="step-results",
        on=(("PreToolUse", ("StructuredOutput",)),),
        kind="gate",
        fail="closed",
        locked=True,
        rewrites=True,
        summary="the step-results row the no-review test stores the dumped records through",
    )
    dumped = _dump_stdfresh()
    from tests.hooks.origin_steps import SHIPPED_ROW, session as origin_session
    from tests.hooks.runner_helpers import run_hook
    from tests.hooks.test_runner import base_env

    # the step's session, the fence's forms F3 and F4 (the second test's
    # agent id and its own session of records).
    session_keys = origin_session(tmp_path, root, session_id=SESSION,
                                  agent_id="agent-close-noreview", run=run_id)
    stored = 0
    for call in dumped["calls"]:
        result = call["result"] or {}
        if not result.get("step"):
            continue
        if result["step"].get("workflow") != "feature":
            continue
        name = str(result["step"]["name"])
        if name.startswith("review-"):
            continue  # the run keeps no counted review pass
        record = json.loads(json.dumps(result))
        record["step"]["run"] = run_id
        record["gates"] = []
        payload = {
            "hook_event_name": "PreToolUse",
            "tool_name": "StructuredOutput",
            "session_id": SESSION,
            "agent_type": call["agent_type"],
            "agent_id": "agent-close-noreview",
            "cwd": str(root),
            "tool_input": record,
        }
        payload.update(session_keys)
        code, out, err = run_hook(payload, "gate", entries=(SHIPPED_ROW, STEP_RESULTS_ROW),
                                  env=base_env(root))
        assert code == 0, f"{name}: the hook runner refused the record: {out[:400]} {err[:200]}"
        stored += 1
    assert stored >= 5, f"only {stored} records stored"

    code, out, err = _vsdd(root, key, "checkpoint", "feature", "--run", run_id, "--json",
                           home=tmp_path)
    close_answer = json.loads(out)
    assert code == 1, close_answer
    assert close_answer["status"] != "needs_human", close_answer
    assert "the review verdict is" in str(close_answer.get("error", "")), close_answer
