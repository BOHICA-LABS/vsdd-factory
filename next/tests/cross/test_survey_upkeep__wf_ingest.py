"""The survey-upkeep <-> wf-ingest cross test (wave-3 ORDER.md 6.1, promise 8,
survey-upkeep 3.8 / RW S1f; finding WI-1).

The ``spec`` packet of an ingest close holds the lines ``low_confidence``,
``security_critical`` and ``baseline_parts``: the low-confidence areas of the
synthesis record, the critical findings of the security audit, and the
measured baseline's parts. First runs when survey-upkeep is stacked under this
unit; while it is absent the packet's ingest rows are not built and the test
skips, loudly, naming the unit and the promise. The skip keys on the unit's
own file for exactly this promise (``surveys/row_ingest_packet.py``), never on
a string inside a file another unit owns.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.unit import survey_plan_project

NEXT = Path(__file__).resolve().parents[2]
PACKET_ROWS = NEXT / "plugins" / "vsdd-factory" / "py" / "vsdd" / "state" / "surveys" / "row_ingest_packet.py"


def _packet_rows_absent() -> bool:
    """True while survey-upkeep's ingest packet rows are unbuilt: the unit's
    own file for the promise is not on the tree."""
    return not PACKET_ROWS.is_file()


SKIP_REASON = (
    "the survey-upkeep unit is not on this tree (promise 8 of wave-3 ORDER.md "
    "6.1, survey-upkeep 3.8 / RW S1f, finding WI-1: the spec packet of an "
    "ingest close holds low_confidence, security_critical and baseline_parts)"
)


def _synthesis_summary() -> str:
    return "Covered: 12 of 12 files. Low confidence: the dependency picture rests on two pins."


@pytest.mark.skipif(_packet_rows_absent(), reason=SKIP_REASON)
def test_ingest_close_packet_holds_the_report_lines(tmp_path):
    """An ingest close's spec packet leads with the synthesis record's
    low-confidence line, the critical findings of the security audit, and
    every line of the measured baseline's parts, ``<part>: <mode>`` (WI-1).

    The packet is read where the tool writes it: the file of the decision
    the close's answer names, ``.factory/cycles/_standing/decisions/spec.md``
    — the answer's own JSON names the decision, the packet text stands in
    the decision's file (WR-survey-upkeep-9)."""
    from tests.unit import baseline_project
    from vsdd.gates import gate_ingest as gi
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_store

    # The measured baseline the packet draws from: the baseline fixture with a
    # real gate ingest measure over a run of its own (as the stage-done part of
    # the survey-build cross test arranges it).
    root = baseline_project.make(tmp_path)
    key = survey_plan_project.caller_key(root)
    # --wait 60: the take's job answers inside the call, so the answer is the
    # done object with the run id. A wait-less survey answers the gates'
    # bare pending object {ok, state, retry} (survey-build's third round,
    # path D; WR-survey-upkeep-C1-1), and run_id is read off the answer.
    code, out, err = survey_plan_project.vsdd(
        root, "survey", "ingest", "--guidance-uri", "packet", "--wait", "60", "--json",
        key=key, tmp=tmp_path,
    )
    assert code == 0, f"the real survey failed: {out}\n{err}"
    survey = json.loads(out)
    run_id = survey["run_id"]

    head = head_sha(root)
    analysis = root / ".factory" / "analysis" / "codebase" / "codebase.md"
    analysis.parent.mkdir(parents=True, exist_ok=True)
    for path in gi.coverage(root, head)["uncited"]:
        with analysis.open("a", encoding="utf-8") as handle:
            handle.write(f"Cites `{path}` on a line of its own.\n")
    measured = gi.measure(root, "ingest", run_id, wait=60)
    assert measured["ok"] is True and measured["passed"] is True, measured["failures"]
    part_lines = [
        f"- {part}: {body['mode']}"
        for part, body in (measured["metrics"]["baseline"]["parts"]).items()
    ]
    assert part_lines, "the measured baseline carries no parts"

    store = steps_store.store_step
    records = (
        ("synthesis", "ingest-synthesis", "vsdd-factory:codebase-analyzer", {"summary": _synthesis_summary()}, None),
        ("security", "security-review", "vsdd-factory:security-reviewer", {
            "reviewed_sha": head, "findings": [{
                "key": "security:deps:rce", "title": "A critical dependency finding",
                "severity": "critical", "category": "security", "scope": "unit",
                "owner": "codebase-analyzer", "location": {"path": "requirements.txt"},
                "spec_ref": "", "repro": "pip-audit", "observed": "rce", "expected": "patched",
            }], "claim_checks": [], "coverage": [],
        }, None),
    )
    for name, method, agent, data, _extra in records:
        store(
            root,
            {"step": {"run": run_id, "workflow": "ingest", "name": name, "subject": "",
                      "method": method, "attempt": 1},
             "status": "done", "summary": data.get("summary", ""), "head": head,
             "artifacts": [], "gates": [], "data": data},
            agent, head,
        )

    # The close's own arrangement (nothing of the packet rows reads it): the
    # review's two converged passes close the review verdict, so the project
    # run's close is not held by the review (the unit's stage test and the
    # survey-build cross test store the same two records).
    for pass_ in (1, 2):
        store(
            root,
            {"step": {"run": run_id, "workflow": "ingest",
                      "name": f"review-adversary-l1-p{pass_}", "subject": "",
                      "method": "review-specs", "loop": 1, "pass": pass_,
                      "attempt": 1},
             "status": "done", "summary": "", "head": head,
             "artifacts": [], "gates": [],
             "data": {"reviewed_sha": head, "findings": [],
                      "claim_checks": [], "coverage": []}},
            "vsdd-factory:adversary", head,
        )

    code, out, err = survey_plan_project.vsdd(
        root, "checkpoint", "ingest", "--run", run_id, "--wait", "60",
        "--json", key=key, tmp=tmp_path,
    )
    assert code == 0, f"the real checkpoint failed: {out}\n{err}"
    closed = json.loads(out)
    assert closed["status"] == "needs_human", closed
    assert "spec" in [str(row.get("id", "")) for row in closed["decisions"]], closed

    # The packet is the decision's file the answer names.
    decision = root / ".factory" / "cycles" / "_standing" / "decisions" / "spec.md"
    assert decision.is_file(), sorted(
        path.name for path in decision.parent.glob("*.md"))
    packet = decision.read_text(encoding="utf-8")
    assert "- Low confidence: the dependency picture rests on two pins." in packet, packet
    assert "A critical dependency finding" in packet, packet
    # The third promised line (WI-1): every measured baseline part, as its
    # '<part>: <mode>' line of the parts the gate just measured — not the
    # row's bare name (WR-wf-ingest-7).
    assert all(line in packet for line in part_lines), packet
