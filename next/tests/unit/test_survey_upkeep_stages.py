"""The stages judged with no step record, and the ingest packet (plan
widen/wave-3/survey-upkeep.md 3.8; RW S1f, WI-1; the up tests)."""

from __future__ import annotations

import json

from . import survey_upkeep_project as sup
from .survey_plan_project import step_record

from vsdd.state.runs import run_read
from vsdd.state.store import root_of


def _run(root, workflow: str) -> str:
    from vsdd.state.runs import run_open

    record = run_open(root, workflow=workflow, cycle="_standing", session="sess-up",
                      subject="", request="")
    return str(record["id"])


def _scores(root, run_id: str) -> None:
    for name in ("score-product-owner", "score-architect", "score-adversary"):
        step_record(root, run_id, name, workflow="discover", status="done")


def _seed_idea(root, title: str) -> None:
    from vsdd.config import load
    from vsdd.state.registers import register_ideas

    answer = register_ideas(
        root, [{"title": title, "summary": "the summary", "score": 3}],
        config=load(root_of(root) / ".factory" / "factory.toml"))
    assert answer.get("code", "ok") == "ok" or answer.get("ok"), answer


def test_scan_register_done_through_the_real_checkpoint(tmp_path):
    """Row 17: a scan whose register step was a clerk's relay — the decision
    ``ideas`` opens and the run ends when every candidate is in the
    registry, by the real ``register_ideas`` and checkpoint."""
    root = sup.make(tmp_path)
    run_id = _run(root, "discover")
    _scores(root, run_id)
    step_record(root, run_id, "register", workflow="discover", status="done")
    step_record(root, run_id, "synthesize", workflow="discover", status="done",
                data={"candidates": [{"title": "Split the tally module"}]})
    _seed_idea(root, "split the TALLY module!")  # the key, not the typing
    code, out, err = sup.vsdd(root, "checkpoint", "discover", "--run", run_id,
                              "--json")
    assert code == 0, out or err
    data = json.loads(out)
    assert data["ok"] is True, data
    assert (run_read(root, run_id) or {}).get("ended", "")
    packet = (root / ".factory" / "cycles" / "_standing" / "decisions"
              / "ideas.md")
    assert packet.is_file()


def test_scan_open_holds_and_names_the_candidate(tmp_path):
    """Row 20: a candidate the script withheld holds the close, loudly —
    the hold names it; the stopped checkpoint releases the run
    (WR-survey-upkeep-15: the docstring said the run does not end)."""
    root = sup.make(tmp_path)
    run_id = _run(root, "discover")
    _scores(root, run_id)
    step_record(root, run_id, "register", workflow="discover", status="done")
    step_record(root, run_id, "synthesize", workflow="discover", status="done",
                data={"candidates": [{"title": "Never registered"}]})
    code, out, err = sup.vsdd(root, "checkpoint", "discover", "--run", run_id,
                              "--json")
    data = json.loads(out)
    assert "Never registered" in str(data.get("error", ""))
    assert not (root / ".factory" / "cycles" / "_standing" / "decisions"
                / "ideas.md").exists()


def test_scan_shapes_and_examples(tmp_path):
    """By hand: no candidate is done; a missing score record is not; a
    retry's record counts; a candidates list that is no list holds."""
    from vsdd.state.surveys.row_scan import _register_judgment

    root = sup.make(tmp_path)
    run_id = _run(root, "discover")
    _scores(root, run_id)
    step_record(root, run_id, "synthesize", workflow="discover", status="done",
                data={"candidates": []})
    done, holds = _register_judgment(root, run_id)
    assert done and not holds
    # no score record: not done
    run_id = _run(root, "discover")
    step_record(root, run_id, "synthesize", workflow="discover", status="done",
                data={"candidates": []})
    done, holds = _register_judgment(root, run_id)
    assert not done and not holds
    # a retry's final record counts
    run_id = _run(root, "discover")
    for attempt, status in ((1, "failed"), (2, "done")):
        step_record(root, run_id, f"score-adversary-retry{attempt}",
                    workflow="discover", status=status, attempt=attempt)
    for name in ("score-product-owner", "score-architect"):
        step_record(root, run_id, name, workflow="discover", status="done")
    step_record(root, run_id, "synthesize", workflow="discover", status="done",
                data={"candidates": []})
    done, holds = _register_judgment(root, run_id)
    assert done, holds
    # data.candidates no list: not done, a line in hold
    run_id = _run(root, "discover")
    _scores(root, run_id)
    step_record(root, run_id, "synthesize", workflow="discover", status="done",
                data={"candidates": "three things"})
    done, holds = _register_judgment(root, run_id)
    assert not done and holds and "candidates" in holds[0]
    # the final attempt's record is the one read: two done attempts, the
    # second's empty candidate list is judged (WR-survey-upkeep-11)
    run_id = _run(root, "discover")
    _scores(root, run_id)
    step_record(root, run_id, "synthesize", workflow="discover", status="done",
                data={"candidates": [{"title": "First attempt says"}]},
                attempt=1)
    step_record(root, run_id, "synthesize", workflow="discover", status="done",
                data={"candidates": []}, attempt=2)
    done, holds = _register_judgment(root, run_id)
    assert done and not holds, holds


def test_named_spike_session_line_counts(tmp_path):
    """Row 18 by way of 3.8: a named spike whose session line names the run
    ends ``ok`` — the ledger's entry is the stage, not the script's summary
    (D10, WR-survey-upkeep-11)."""
    import time

    root = sup.make(tmp_path)
    run_id = _run(root, "spike")
    stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    entry = {
        "id": "SP-001", "name": "probe", "asker": "main", "run": "",
        "ref": "", "opened": stamp, "minutes": 0, "verdict": "",
        "agent": "a-1", "asker_type": "", "read_deny": [], "question_hash": "",
        "worktree": ".worktrees/spike-probe", "branch": "spike/probe",
        "recorded": "", "confidence": 0,
        "question": "the question", "answer": "",
        "sessions": [{"at": stamp, "run": run_id, "agent": "a-1"}],
    }
    from pathlib import Path

    from vsdd.state.spikes import render_entry

    path = Path(root_of(root)) / ".factory" / "spikes" / "SP-001.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_entry(entry), encoding="utf-8")
    code, out, err = sup.vsdd(root, "checkpoint", "spike", "--run", run_id,
                              "--json")
    assert code == 0, out or err
    data = json.loads(out)
    assert data["ok"] is True, data
    # the finding stage is marked: the close finishes instead of answering
    # partial (WR-survey-upkeep-11: a break that skips the session-line
    # branch leaves the checkpoint partial)
    assert data["status"] == "done", data
    assert (run_read(root, run_id) or {}).get("ended", "")


def test_a_corrupt_registry_holds_loudly(tmp_path):
    """5.1: a registry that cannot be read — the checkpoint answers
    ``ok`` false and its error names the store's fault
    (WR-survey-upkeep-11: ``up::faults``)."""
    root = sup.make(tmp_path)
    run_id = _run(root, "discover")
    _scores(root, run_id)
    step_record(root, run_id, "register", workflow="discover", status="done")
    step_record(root, run_id, "synthesize", workflow="discover", status="done",
                data={"candidates": [{"title": "Split the tally module"}]})
    (root / ".factory" / "ideas").mkdir(parents=True, exist_ok=True)
    (root / ".factory" / "ideas" / "not-an-id.md").write_text("x",
                                                              encoding="utf-8")
    code, out, err = sup.vsdd(root, "checkpoint", "discover", "--run", run_id,
                              "--json")
    data = json.loads(out)
    assert code != 0 and data["ok"] is False, data
    assert "idea" in str(data.get("error", "")), data


def test_spike_stage_is_the_ledgers_entry(tmp_path):
    """Row 18 and 20: a spike run whose ledger entry carries a verdict ends
    ``ok``; another run's entry is not counted; no entry keeps the base's
    answer."""
    root = sup.make(tmp_path)
    run_id = _run(root, "spike")
    stamp = "2026-11-30T00:00:00Z"
    entry = {
        "id": "SP-001", "name": "", "asker": "main", "run": run_id,
        "ref": "", "opened": stamp, "minutes": 0, "verdict": "confirmed",
        "agent": "", "asker_type": "", "read_deny": [], "question_hash": "",
        "worktree": "", "branch": "", "recorded": stamp, "confidence": 0,
        "question": "the question", "answer": "the answer",
    }
    from pathlib import Path

    from vsdd.state.spikes import render_entry

    path = Path(root_of(root)) / ".factory" / "spikes" / "SP-001.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_entry(entry), encoding="utf-8")
    code, out, err = sup.vsdd(root, "checkpoint", "spike", "--run", run_id,
                              "--json")
    assert code == 0, out or err
    data = json.loads(out)
    assert data["ok"] is True
    assert (run_read(root, run_id) or {}).get("ended", "")
    # another run's entry is not counted: the row adds no finding
    other = _run(root, "spike")
    from vsdd.state.surveys import FRAMES
    from vsdd.state.surveys.row_scan import _finding_stage

    ctx = type("Ctx", (), {})()
    ctx.root, ctx.frame, ctx.run_id = root, FRAMES["spike"], other
    ctx.measured = {}
    _finding_stage(ctx)
    assert "finding" not in ctx.measured.get("done", [])


def test_ingest_packet_lines(tmp_path):
    """Row 19: the three kinds of line by hand; a close that is no ingest
    gains none; an absent summary and a broken baseline say so."""
    root = sup.make(tmp_path)
    run_id = _run(root, "ingest")
    step_record(root, run_id, "synthesis", workflow="ingest", status="done",
                summary="the recovered shape\nLow confidence: the portal module\nbeta")
    step_record(root, run_id, "security", workflow="ingest", status="done",
                data={"findings": [
                    {"key": "SEC-1", "title": "the leak", "severity": "critical"},
                    {"key": "SEC-2", "title": "a nibble", "severity": "low"},
                ]})
    from vsdd.gates.baseline import create

    create(root, "ingest", head=sup.sb.head_of(root))
    from vsdd.state.surveys import ingest as ingest_frame
    from vsdd.state.surveys.packet import open_unit_decision

    record = open_unit_decision(
        root, cycle="_standing", kind="spec", unit="",
        detail={"summary": "the recovered baseline is ready to approve"},
        frame=ingest_frame)
    packet = (root / ".factory" / "cycles" / "_standing" / "decisions"
              / f"{record['id']}.md").read_text(encoding="utf-8")
    assert "- Low confidence: the portal module" in packet
    assert "- SEC-1: the leak" in packet
    assert "- tests: none" in packet
    assert "SEC-2" not in packet
    # a close that is no ingest gains none of the rows: the ingest run is
    # ended, so no live ingest run stands behind the packet
    from vsdd.state.runs import run_end

    run_end(root, run_id)
    stranger = open_unit_decision(
        root, cycle="_standing", kind="spec", unit="",
        detail={"summary": "another frame's packet"}, )
    stranger_packet = (root / ".factory" / "cycles" / "_standing" / "decisions"
                       / f"{stranger['id']}.md").read_text(encoding="utf-8")
    assert "Low confidence" not in stranger_packet
    assert "SEC-1" not in stranger_packet
    # the shipped summary writes the sentence after the coverage sentence on
    # one line: quoted from there to the end of the line
    # (WR-survey-upkeep-6, the cross test's summary)
    run_id = _run(root, "ingest")
    step_record(root, run_id, "synthesis", workflow="ingest", status="done",
                summary="Covered: 12 of 12 files. Low confidence: two pins.")
    step_record(root, run_id, "security", workflow="ingest", status="done",
                data={"findings": []})
    record = open_unit_decision(
        root, cycle="_standing", kind="spec", unit="",
        detail={"summary": "the inline form"}, frame=ingest_frame)
    packet = (root / ".factory" / "cycles" / "_standing" / "decisions"
              / f"{record['id']}.md").read_text(encoding="utf-8")
    assert "- Low confidence: two pins." in packet, packet


def test_ingest_packet_says_when_records_are_absent(tmp_path):
    """5.1: an absent record gives the ``returned no`` line; a baseline that
    cannot serve is the line ``baseline: <error>``."""
    root = sup.make(tmp_path)
    _run(root, "ingest")
    from vsdd.state.surveys import ingest as ingest_frame
    from vsdd.state.surveys.packet import open_unit_decision

    record = open_unit_decision(
        root, cycle="_standing", kind="spec", unit="",
        detail={"summary": "the recovered baseline is ready to approve"},
        frame=ingest_frame)
    packet = (root / ".factory" / "cycles" / "_standing" / "decisions"
              / f"{record['id']}.md").read_text(encoding="utf-8")
    assert "the synthesis step returned no summary" in packet
    assert "the security step returned no findings" in packet
    assert "no baseline record stands for the ingest" in packet
    from vsdd.state.cycles import closure_update as _cu

    _cu(root, "_standing", "ingest", "", lambda record: record.update(
        {"baseline": {"parts": "junk"}}))
    record = open_unit_decision(
        root, cycle="_standing", kind="spec", unit="",
        detail={"summary": "again"}, frame=ingest_frame)
    packet = (root / ".factory" / "cycles" / "_standing" / "decisions"
              / f"{record['id']}.md").read_text(encoding="utf-8")
    assert "baseline:" in packet


def test_ingest_packet_through_the_real_checkpoint(tmp_path):
    """Row 19 through the dispatcher (WR-survey-upkeep-10): at a real
    ``checkpoint ingest --run <id>`` whose close opens the ``spec`` packet,
    the packet holds the three kinds of line — the synthesis record's
    low-confidence sentence, the security record's critical finding, and a
    baseline part. The arrangement is the survey-build cross test's
    (tests/cross/test_survey_build__wf_ingest.py): the baseline fixture, the
    gate measured passing, the review's two passes converged."""
    from tests.unit import baseline_project
    from vsdd.gates import gate_ingest as gi
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_store

    root = baseline_project.make(tmp_path)
    key = sup.spp.caller_key(root)
    code, out, err = sup.spp.vsdd(
        root, "survey", "ingest", "--guidance-uri", "packet", "--wait", "60",
        "--json", key=key, tmp=tmp_path,
    )
    assert code == 0, f"the real survey failed: {out}\n{err}"
    run_id = json.loads(out)["run_id"]

    # A passing ingest gate: every source file cited by the analysis file.
    head = head_sha(root)
    analysis = root / ".factory" / "analysis" / "codebase" / "codebase.md"
    analysis.parent.mkdir(parents=True, exist_ok=True)
    for path in gi.coverage(root, head)["uncited"]:
        with analysis.open("a", encoding="utf-8") as handle:
            handle.write(f"Cites `{path}` on a line of its own.\n")
    measured = gi.measure(root, "ingest", run_id, wait=60)
    assert measured["ok"] is True and measured["passed"] is True, measured["failures"]

    # The close's records on the live run: the packet rows read the final
    # done records of the run, and the review's two passes converge.
    store = steps_store.store_step

    def _store(name, method, agent, data, summary=""):
        store(root, {"step": {"run": run_id, "workflow": "ingest",
                              "name": name, "subject": "", "method": method,
                              "attempt": 1},
                     "status": "done", "summary": summary, "head": head,
                     "artifacts": [], "gates": [], "data": data},
              agent, head)

    # the low-confidence row reads the record's own summary field
    _store("synthesis", "ingest-synthesis", "vsdd-factory:codebase-analyzer",
           {}, summary="the recovered shape\nLow confidence: the portal module")
    _store("security", "security-review", "vsdd-factory:security-reviewer",
           {"reviewed_sha": head, "findings": [{
               "key": "SEC-1", "title": "the leak", "severity": "critical",
               "category": "security", "scope": "unit",
           }], "claim_checks": [], "coverage": []})
    for pass_ in (1, 2):
        store(root, {"step": {"run": run_id, "workflow": "ingest",
                              "name": f"review-adversary-l1-p{pass_}",
                              "subject": "", "method": "review-specs",
                              "loop": 1, "pass": pass_, "attempt": 1},
                     "status": "done", "summary": "", "head": head,
                     "artifacts": [], "gates": [],
                     "data": {"reviewed_sha": head, "findings": [],
                              "claim_checks": [], "coverage": []}},
              "vsdd-factory:adversary", head)

    code, out, err = sup.spp.vsdd(
        root, "checkpoint", "ingest", "--run", run_id, "--wait", "60",
        "--json", key=key, tmp=tmp_path,
    )
    assert code == 0, f"the real checkpoint failed: {out}\n{err}"
    closed = json.loads(out)
    assert closed["status"] == "needs_human", closed
    decision = (root / ".factory" / "cycles" / "_standing" / "decisions"
                / "spec.md")
    assert decision.is_file(), sorted(
        path.name for path in decision.parent.glob("*.md"))
    packet = decision.read_text(encoding="utf-8")
    assert "- Low confidence: the portal module" in packet, packet
    assert "- SEC-1: the leak" in packet, packet
    # the measured baseline's parts, as '<part>: <mode>' lines of the parts
    # the gate just measured (WI-1; WR-wf-ingest-7)
    part_lines = [
        f"- {part}: {body['mode']}"
        for part, body in (measured["metrics"]["baseline"]["parts"]).items()
    ]
    assert part_lines and all(line in packet for line in part_lines), packet


def test_the_final_walk_is_shared(tmp_path, monkeypatch):
    """WR-survey-upkeep-15: ``done.final_stages`` and
    ``row_scan.final_done_records`` read one walk of
    :func:`vsdd.state.steps.final_records` — a record injected through the
    helper reaches both readers, where a second, private walk would not."""
    from vsdd.state import steps as steps_store
    from vsdd.state.surveys.done import final_stages
    from vsdd.state.surveys.row_scan import final_done_records

    root = sup.make(tmp_path)
    run_id = _run(root, "discover")
    step_record(root, run_id, "synthesize", workflow="discover",
                status="done", data={"candidates": []})
    real = steps_store.final_records

    def with_extra(project, rid):
        return real(project, rid) + [
            ("register", {"status": "done",
                          "step": {"name": "register", "attempt": 1},
                          "data": {}})
        ]

    monkeypatch.setattr(steps_store, "final_records", with_extra)
    assert "register" in final_stages(root, run_id, steps_store.steps_list)
    assert "register" in final_done_records(root, run_id, {"register"})
