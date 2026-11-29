"""The baseline <-> survey-plan cross test (ORDER.md 6.1, P4).

The ingest gate is registered under "" and its evidence is dropped by the
ingest checkpoint's close; a baseline page closure is skipped by the
frame's lister, so a paged baseline never turns ``baseline_of`` away from
the standing import. First runs when baseline and survey-plan are stacked.
"""

from __future__ import annotations

import json

from tests.unit import survey_plan_project as spp
from tests.unit.story_ready import run_vsdd


def test_ingest_gate_measured_under_empty_subject(tmp_path):
    from vsdd.state import gate_evidence

    seen: list[str] = []

    def ingest_gate(root, subject, run, wait=0, retry=""):
        seen.append(subject)
        return {"ok": True, "passed": True, "state": "ok", "error": ""}

    gate_evidence.register_gate("ingest", ingest_gate)
    try:
        root = spp.make(tmp_path)
        key = spp.caller_key(root)
        code, out, _err = run_vsdd(
            root, "survey", "ingest", "--json",
            environ={"VSDD_CALLER": key, "HOME": str(tmp_path)},
        )
        data = json.loads(out)
        assert code == 0, data
        run_id = data["run_id"]
        # The ingest frame's gated stage is coverage; a done record there
        # makes the checkpoint measure the gate under "" (P4) and drop the
        # evidence at the close.
        spp.step_record(root, run_id, "coverage", workflow="ingest", subject="")
        spp.step_record(root, run_id, "review", workflow="ingest", subject="")
        code, out, _err = run_vsdd(
            root, "checkpoint", "ingest", "--run", run_id, "--json",
            environ={"HOME": str(tmp_path)},
        )
        data = json.loads(out)
        assert code == 0, data
        assert seen == [""], seen
        assert not gate_evidence.evidence_dir(root, "ingest").exists()
    finally:
        gate_evidence._REGISTERED.pop("ingest", None)


def test_a_paged_baseline_keeps_the_standing_import(tmp_path):
    """P4's baseline page is a separate closure —
    ``closure(_standing, "baseline-page", "<name>-<part>-<NNN>")`` — that
    the frame's listers skip: beside the closed import closure it changes
    nothing. ``baseline_of``, route rows 6 and 7 and the frame's
    standing-closure reads answer as before (WR-survey-plan-24)."""
    from vsdd.state.cycles import STANDING, closure_read, closure_update
    from vsdd.state.route import next_step
    from vsdd.state.surveys.feature import baseline_of

    try:
        from vsdd.gates.baseline import create as bl_create
    except ImportError:
        import pytest

        pytest.skip("baseline is not on the stack: no BL.create writes the "
                    "import record")

    root = spp.make(tmp_path, brief=False, with_cycle=False)
    spp.approve_spec(root, standing=True)
    # The record an imported project carries (P5, P6): the importer's
    # ``BL.create`` writes the standing import closure's ``baseline`` before
    # the closure is closed, so the standing read has a record to hold once
    # the baseline package is on the stack.
    from vsdd.config import load
    from vsdd.state.worktrees import target_head

    config = load(root / ".factory" / "factory.toml")
    _branch, head = target_head(root, config)
    bl_create(root, "import", head=head)
    closure_update(root, STANDING, "import", "",
                   lambda record: record.update({"state": "closed",
                                                 "closed": "2026-11-20T08:00:00Z"}))
    assert baseline_of(root) == "import"
    before = next_step(root)

    # The pager's page: a separate closure of its own, shaped as P4 says —
    # the page payload beside the closure state — and named in the import's
    # own namespace. The summary counts no contract pages, so the reader
    # counts none: the page is skipped, never corrupting the read.
    closure_update(root, STANDING, "baseline-page", "import-contracts-001",
                   lambda record: record.update({"state": "baseline-page",
                                                 "closed": "2026-11-21T08:00:00Z",
                                                 "baseline": {"kind": "page", "v": 1,
                                                              "part": "contracts",
                                                              "page": 1,
                                                              "items": ["BC-IMPORT-001"]}}))
    page = closure_read(root, STANDING, "baseline-page", "import-contracts-001")
    assert page["state"] == "baseline-page"
    assert baseline_of(root) == "import"
    assert next_step(root) == before
    assert closure_read(root, STANDING, "import", "")["state"] == "closed"
