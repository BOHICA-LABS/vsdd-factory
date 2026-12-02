"""The cross test of ``survey-upkeep`` (provider) and ``wf-spike-discover``
(consumer): ORDER.md 6.1, promise 8 — the close rules of a ``discover`` scan
and of a ``spike`` run read the disk (the stage records and the ledger), not a
step record no step leaves (WSD-4; ``RW`` S1f). Promise 8's scan side: the
three final score records stand, every candidate's title is in the registry,
and ``register`` counts among the closed stages; a candidate the script
withheld holds the close. Written by the consumer; it first runs when both
units are on a stack. Until then it skips, naming the unit and the promise."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.unit import survey_plan_project

NEXT = Path(__file__).resolve().parents[2]

try:  # the provider, survey-upkeep: not on this stack yet
    from vsdd.state import worktrees as _worktrees

    HAVE_PROVIDER = hasattr(_worktrees, "create_spike")
except Exception:  # pragma: no cover - the package is always importable here
    HAVE_PROVIDER = False

_SKIP_REASON = (
    "survey-upkeep is not on this stack yet: its promise 8 of ORDER.md 6.1 "
    "(the scan's and the spike's close rules read the disk) is what this test holds"
)

SCORE_DIMENSIONS = (
    ("score-product-owner", "value"), ("score-product-owner", "alignment"),
    ("score-product-owner", "urgency"), ("score-architect", "feasibility"),
    ("score-architect", "effort"), ("score-adversary", "novelty"),
    ("score-adversary", "challenge"),
)


def _scan_stage_records(root: Path, run_id: str, titles: list[str], store) -> None:
    """The synthesis record and the three final score records of a scan,
    stored the way the hook stores them: every scorer answers every idea."""
    scores = [{"idea": f"C{i + 1}", "dimension": dim, "evidence": "e", "value": 7}
              for i in range(len(titles)) for _, dim in SCORE_DIMENSIONS]
    records = [
        ("synthesize", "discovery", {"candidates": [{"title": t, "summary": "s"} for t in titles]}),
        ("score-product-owner", "score-ideas", {"scores": scores}),
        ("score-architect", "score-ideas", {"scores": scores}),
        ("score-adversary", "score-ideas", {"scores": scores}),
    ]
    for name, method, data in records:
        store(
            root,
            {"step": {"run": run_id, "workflow": "discover", "name": name, "subject": "",
                      "method": method, "attempt": 1},
             "status": "done", "summary": "", "head": "", "artifacts": [], "gates": [],
             "data": data},
            "vsdd-factory:researcher", "",
        )


def test_scan_closes_on_ideas_and_spike_checkpoint_is_ok(tmp_path: Path) -> None:
    """A scan whose three scoring records are final and whose candidate
    titles the registry holds closes with decision ``ideas`` and
    ``register`` among the closed stages; a candidate a relay never
    delivered holds the close, named; a spike run's checkpoint answers
    ``ok`` true though the run leaves a ledger entry and no step record
    (WSD-4)."""
    if not HAVE_PROVIDER:
        pytest.skip(_SKIP_REASON)
    root = survey_plan_project.make(tmp_path)
    key = survey_plan_project.caller_key(root, session="x-spike-discover")

    # The scan: the real survey, the stored stage records, the register
    # relay through the real tool, then the close.
    code, out, err = survey_plan_project.vsdd(
        root, "survey", "discover", "--json", key=key, tmp=tmp_path
    )
    assert code == 0, f"{out}\n{err}"
    survey = json.loads(out)
    run_id = survey["run_id"]

    from vsdd.state import steps as steps_store

    _scan_stage_records(root, run_id, ["Cross idea"], steps_store.store_step)

    from tests.unit.test_registers_ideas_support import enc

    code, out, err = survey_plan_project.vsdd(
        root, "idea", "register",
        "--idea-uri", enc(json.dumps({"title": "Cross idea", "summary": "s", "score": 7})),
        "--json", key=key, tmp=tmp_path,
    )
    assert code == 0, f"{out}\n{err}"

    code, out, err = survey_plan_project.vsdd(
        root, "checkpoint", "discover", "--run", run_id, "--json", key=key, tmp=tmp_path
    )
    assert code == 0, f"{out}\n{err}"
    closed = json.loads(out)
    # The scan closed on the disk state, not on a register step record.
    assert closed["status"] in ("needs_human", "done"), closed
    kinds = [d.get("kind") for d in closed.get("decisions", [])]
    assert "ideas" in kinds, closed
    # Register counts among the closed stages: the registry, not a step record.
    record = json.loads(
        (root / ".factory" / "local" / "runs" / run_id / "run.json").read_text(encoding="utf-8")
    )
    assert "register" in record.get("stages", {}), record.get("stages")
    assert record["stages"]["register"].get("state") == "done", record["stages"]

    # The negative case: a candidate the register relay never delivered holds the
    # close, and the close names it (survey-upkeep 3.8, row 20).
    code, out, err = survey_plan_project.vsdd(
        root, "survey", "discover", "--json", key=key, tmp=tmp_path
    )
    assert code == 0, f"{out}\n{err}"
    second = json.loads(out)
    _scan_stage_records(root, second["run_id"], ["Withheld idea"], steps_store.store_step)
    code, out, err = survey_plan_project.vsdd(
        root, "checkpoint", "discover", "--run", second["run_id"], "--json", key=key, tmp=tmp_path
    )
    assert code == 0, f"{out}\n{err}"
    held = json.loads(out)
    assert held["status"] == "partial", held
    assert "Withheld idea" in json.dumps(held), held

    # The spike: the real survey opens the run, the checkpoint of a run with no step
    # record answers ok (its status is the finding's, the wrapper's, not the tool's).
    code, out, err = survey_plan_project.vsdd(
        root, "survey", "spike", "--question-uri", "the%20cross%20question", "--json",
        key=key, tmp=tmp_path,
    )
    assert code == 0, f"{out}\n{err}"
    spike_survey = json.loads(out)
    code, out, err = survey_plan_project.vsdd(
        root, "checkpoint", "spike", "--run", spike_survey["run_id"], "--json", key=key, tmp=tmp_path
    )
    assert code == 0, f"{out}\n{err}"
    spike_closed = json.loads(out)
    assert spike_closed.get("ok") is True, spike_closed
