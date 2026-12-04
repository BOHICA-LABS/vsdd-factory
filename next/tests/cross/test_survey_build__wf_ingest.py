"""The survey-build <-> wf-ingest cross test (wave-3 ORDER.md 6.1, promise 7,
RS P9; RW S1e).

Three parts, all promised to this unit:

- N3: a located finding of the ingest review reaches the store. The
  ``step-results`` rule locates a finding's path through
  ``worktrees.unit_tree(root, "ingest", subject)``, which survey-build makes
  the project root; through the real hook runner the record is stored instead
  of refused ``step-results/tree_unknown``.
- S1e, the stage-done part, over the real ``gate ingest``: a gated stage
  (``coverage``) is done when its gate, measured now, passes, with or without a
  step record (promise 7, RS P9 (a)); the review stage is done by the tool's
  verdict over the run's subject. No ``coverage`` record is stored: the stage
  is a relay. A finished project run closes ``needs_human`` (decision ``spec``).
- N3's skip is precise: the test skips only on ``worktrees``' own refusal that
  the ``ingest`` tree is not built, never on any other fault, which fails.

First runs when survey-build is stacked under this unit; while survey-build is
absent the ``unit_tree`` of ``ingest`` is ``missing`` and the tests skip,
loudly, naming the unit and the promise.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from tests.unit import survey_plan_project

NEXT = Path(__file__).resolve().parents[2]


def _snapshot(root: Path) -> dict:
    """Every file under ``root``, recursively, as {relative path: (size,
    sha256)}: a guard that sees an append into a file that already existed,
    not only a new file's name (WR-wf-wave-14)."""
    out = {}
    if not root.is_dir():
        return out
    for path in sorted(root.rglob("*")):
        if path.is_file():
            data = path.read_bytes()
            out[str(path.relative_to(root))] = (len(data), hashlib.sha256(data).hexdigest())
        elif path.is_dir():
            out[str(path.relative_to(root)) + "/"] = ()
    return out


def _ingest_unit_tree_missing() -> bool:
    """True only on worktrees' own refusal that the ingest tree is unbuilt
    (survey-build's promise 7); any other fault is a failure, not a skip."""
    from vsdd.state import worktrees

    try:
        worktrees.unit_tree(Path("/"), "ingest", "")
    except worktrees.WorktreeError:
        return True
    return False


SKIP_REASON = (
    "the survey-build unit is not on this tree (promise 7 of wave-3 ORDER.md "
    "6.1, RS P9: unit_tree(root, 'ingest', subject) is the project root, a "
    "gated stage is done when its gate measured now passes, and the ingest "
    "review stage is done by the tool's verdict at perimeter spec)"
)


def _ingest_result(root: Path, run_id: str, head: str) -> dict:
    """One result of the ingest review step, a located finding on the spec."""
    return {
        "step": {
            "run": run_id, "workflow": "ingest", "name": "review-adversary-l1-p1",
            "subject": "", "method": "review-specs", "loop": 1, "pass": 1, "attempt": 1,
        },
        "status": "done",
        "summary": "",
        "head": head,
        "artifacts": [],
        "gates": [],
        "data": {
            "reviewed_sha": head,
            "findings": [{
                "key": "code:.factory-specs-product-BC-1:clause", "title": "The contract drifts",
                "severity": "high", "category": "spec", "scope": "spec", "owner": "product-owner",
                "location": {"path": ".factory/specs/product/BC-1.md", "line_start": 1, "line_end": 2},
                "spec_ref": "BC-1", "repro": "read the file", "observed": "drifted", "expected": "settled",
            }],
            "claim_checks": [],
            "coverage": [],
        },
    }


def _ensure_bc1(root: Path) -> None:
    spec = root / ".factory" / "specs" / "product" / "BC-1.md"
    if not spec.is_file():
        spec.parent.mkdir(parents=True, exist_ok=True)
        spec.write_text("---\ntitle: BC-1\nstatus: draft\n---\n# BC-1\n", encoding="utf-8")


def _survey(root, key, tmp_path, guidance: str = "cross") -> dict:
    # --wait 60, not 0: the gate's measurement is asynchronous, and a
    # wait-less survey answers the gates' pending object with no run id
    # (the arrangement hunk named to wf-ingest in this round's record).
    code, out, err = survey_plan_project.vsdd(
        root, "survey", "ingest", "--guidance-uri", guidance, "--wait", "60", "--json",
        key=key, tmp=tmp_path,
    )
    assert code == 0, f"the real survey failed: {out}\n{err}"
    survey = json.loads(out)
    assert survey["ok"] is True, survey
    return survey


@pytest.mark.skipif(_ingest_unit_tree_missing(), reason=SKIP_REASON)
def test_located_finding_of_the_review_is_stored(tmp_path):
    """N3: the review step's located finding is stored, not refused
    ``step-results/tree_unknown``, because the ingest tree is the project
    root. Sent through the real hook runner (ORDER.md 6.4)."""
    from tests.hooks.origin_steps import SHIPPED_ROW
    from tests.hooks.runner_helpers import run_hook
    from tests.hooks.test_step_results import ROW
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_store

    root = survey_plan_project.make(tmp_path)
    key = survey_plan_project.caller_key(root)
    survey = _survey(root, key, tmp_path)
    run_id = survey["run_id"]
    head = head_sha(root)

    result = _ingest_result(root, run_id, head)
    # The project has the spec file the finding points at, so the stored
    # finding's location is a real path under the project root.
    _ensure_bc1(root)

    # The rule's payload is the result the runner reports, as the prelude's
    # step() shape carries it out of a Workflow call.
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "StructuredOutput",
        "session_id": "sess-cross-ingest",
        "agent_type": "vsdd-factory:adversary",
        "agent_id": "agent-cross-1",
        "cwd": str(root),
        "tool_input": result,
    }
    # The hook runner's factory root is the project, not the repository: the
    # run's event log lands under the project's .factory/, never under next/
    # (WR-wf-wave-14: the runner wrote next/.factory/local/events here, and an
    # append into a day's file that already existed slipped past a name-only
    # guard). Every file under next/.factory is held to its bytes.
    events = NEXT / ".factory"
    before = _snapshot(events)
    code, out, err = run_hook(payload, "gate", entries=(SHIPPED_ROW, ROW),
                              env={"VSDD_FACTORY_ROOT": str(root), "VSDD_CALLER": key})
    assert code == 0, f"the step-results rule refused the ingest finding: {err}"
    after = _snapshot(events)
    grown = {name for name in after.keys() | before.keys()
             if before.get(name) != after.get(name)}
    assert not grown, f"the hook runner wrote under next/: {sorted(grown)}"

    record = steps_store.step_read(root, run_id, "ingest//review-adversary-l1-p1.1")
    assert record is not None, "the review step's record is not stored"
    stored_findings = record["data"]["findings"]
    assert stored_findings[0]["location"]["path"] == ".factory/specs/product/BC-1.md"


@pytest.mark.skipif(_ingest_unit_tree_missing(), reason=SKIP_REASON)
def test_finished_run_closes_needs_human_over_the_review_verdict(tmp_path):
    """S1e, the stage-done part: with a passing ``gate ingest`` arranged over
    the baseline fixture and no ``coverage`` step record at all (the coverage
    stage is a relay), a run whose review converged closes ``needs_human``
    with the decision ``spec``, and the fresh survey's ``done`` holds
    ``coverage`` (promise 7, RS P9 (a))."""
    from tests.unit import baseline_project
    from vsdd.gates import gate_ingest as gi
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_store

    root = baseline_project.make(tmp_path)
    key = survey_plan_project.caller_key(root)
    survey = _survey(root, key, tmp_path)
    run_id = survey["run_id"]

    # A passing ingest gate: every source file cited by the one analysis file.
    head = head_sha(root)
    analysis = root / ".factory" / "analysis" / "codebase" / "codebase.md"
    analysis.parent.mkdir(parents=True, exist_ok=True)
    for path in gi.coverage(root, head)["uncited"]:
        with analysis.open("a", encoding="utf-8") as handle:
            handle.write(f"Cites `{path}` on a line of its own.\n")
    measured = gi.measure(root, "ingest", run_id, wait=60)
    assert measured["ok"] is True and measured["passed"] is True, measured["failures"]

    # The fresh survey's done holds the gated stage with no record behind it.
    fresh = _survey(root, key, tmp_path, guidance="cross-2")
    assert "coverage" in fresh["done"], fresh["done"]
    names = [r["step"]["name"] for r in steps_store.steps_list(root, fresh["run_id"])]
    assert "coverage" not in names, names

    # The records of a finished ingest: the stages the script dispatches and the
    # review's two passes, converged, stored under the live run the checkpoint
    # runs. No record is named `coverage`: the stage is a relay, and its done
    # comes from the gate measured now (promise 7). The records carry no
    # finding, so no spec file is written here: an uncommitted file under
    # .factory/ would have the fresh survey refuse the changed tree.
    store = steps_store.store_step
    for name, method, agent, pass_ in (
        ("map", "ingest-broad", "vsdd-factory:codebase-analyzer", None),
        ("synthesis", "ingest-synthesis", "vsdd-factory:codebase-analyzer", None),
        ("synthesize", "domain-spec", "vsdd-factory:product-owner", None),
        ("review-adversary-l1-p1", "review-specs", "vsdd-factory:adversary", 1),
        ("review-adversary-l1-p2", "review-specs", "vsdd-factory:adversary", 2),
    ):
        identity_pass = {"loop": 1, "pass": pass_} if pass_ else {}
        result = {
            "step": {"run": fresh["run_id"], "workflow": "ingest", "name": name,
                     "subject": "",
                     "method": method, "attempt": 1, **identity_pass},
            "status": "done", "summary": "", "head": head, "artifacts": [], "gates": [],
            "data": {"reviewed_sha": head, "findings": [], "claim_checks": [], "coverage": []},
        }
        store(root, result, agent, head)

    code, out, err = survey_plan_project.vsdd(
        root, "checkpoint", "ingest", "--run", fresh["run_id"], "--wait", "60",
        "--json", key=key, tmp=tmp_path,
    )
    assert code == 0, f"the real checkpoint failed: {out}\n{err}"
    closed = json.loads(out)
    assert closed["status"] == "needs_human", closed
    kinds = [d.get("kind") for d in closed.get("decisions", [])]
    assert "spec" in kinds, closed
