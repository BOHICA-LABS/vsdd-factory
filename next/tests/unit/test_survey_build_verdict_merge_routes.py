"""The verdict in every close, the stages, the hold (``vd``); the merge
decision and descoping (``mg``); the route rows 5, 17 to 19 (``rt``) —
plan widen/wave-3/survey-build.md 7 and section 3.6, 3.8.
"""

from __future__ import annotations
import json

from tests.unit import story_progress
from tests.unit import survey_build_project as sbp
from tests.unit.survey_plan_project import caller_key, probe_row

STORY = story_progress.STORY
CYCLE = story_progress.CYCLE
WAVE = "w1"


def _prepare(tmp_path, *, admit=True):
    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {WAVE: [STORY]})
    if admit:
        sbp.admit(root, CYCLE, STORY)
    return root


def _survey(root, workflow, *extra, key=None):
    code, out, err = sbp.vsdd(root, "survey", workflow, *extra, "--json",
                              key=key or caller_key(root))
    return code, (json.loads(out) if out.strip() else {}), err


def _checkpoint(root, workflow, run_id, *extra, key=None):
    code, out, err = sbp.vsdd(root, "checkpoint", workflow, "--run", run_id,
                              *extra, "--json", key=key or caller_key(root))
    return code, (json.loads(out) if out.strip() else {}), err


# ------------------------------------------------------------------ vd -----

def test_verdict_closes_table():
    """RS P9's table by hand: the one rule of ``verdict_closes`` — at the
    release every blocked verdict closes ("another blocked: the same"),
    whatever its reason (WR-survey-build-12)."""
    from vsdd.state.unit_outcome import verdict_closes

    converged = {"outcome": "converged", "reason": "clean"}
    cap = {"outcome": "blocked", "reason": "cap"}
    blocked = {"outcome": "blocked", "reason": "reviewer_blocked"}
    spec_gap = {"outcome": "blocked", "reason": "spec_gap"}
    stuck = {"outcome": "blocked", "reason": "stuck"}
    none = {"outcome": "failed", "reason": "no_result"}
    assert verdict_closes(converged, "spec")
    assert verdict_closes(cap, "spec")
    assert verdict_closes(cap, "release")
    assert not verdict_closes(cap, "plan")
    assert not verdict_closes(blocked, "spec")
    assert verdict_closes(blocked, "release")
    assert verdict_closes(spec_gap, "release")
    assert verdict_closes(stuck, "release")
    assert not verdict_closes(none, "plan")
    assert not verdict_closes(none, "release")


def test_verdict_rows_constant():
    """The inline map of ``_decision`` is the constant ``VERDICT_ROWS``."""
    from vsdd.state.unit_outcome import VERDICT_ROWS

    assert VERDICT_ROWS["spec_gap"][0] == "spec-gap"
    assert VERDICT_ROWS["reviewer_blocked"][0] == "blocked"
    assert VERDICT_ROWS["cap"][0] == "finding"


def test_hold_keeps_the_unit_open(tmp_path):
    """RS P15: a row that appends to ``ctx.hold`` keeps open a unit whose
    close rule holds; the reasons join the error."""
    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {"w1": [STORY]})
    sbp.admit(root, CYCLE, STORY)
    sbp.deliver(root, CYCLE, STORY)
    code, out, err = sbp.vsdd(root, "survey", "wave", "--subject", "w1",
                              "--json", key=caller_key(root))
    survey = json.loads(out)
    assert code == 0, err

    def holding_row(ctx):
        ctx.hold.append("the hold reason of the probe")

    with probe_row("checkpoint", "assess", "probe_hold", holding_row):
        code, out, err = sbp.vsdd(root, "checkpoint", "wave", "--run",
                                  survey["run_id"], "--json",
                                  key=caller_key(root))
    assert "the hold reason of the probe" in out or "the hold reason" in err
    from vsdd.state.cycles import closure_read

    closure = closure_read(root, CYCLE, "wave", "w1") or {}
    assert closure.get("state") != "closed"


def test_child_stories_serve_the_wave_with_one_notify(tmp_path, monkeypatch):
    """WR-survey-build-6 and -8: the child-stories row assesses a wave
    run's stories — a story whose delivery awaits a merge opens
    ``merge.<s>`` with the patch id as its digest — and the decision is
    notified once (the frame machine's sender, not two)."""
    from vsdd.state.decisions import decision_read
    from vsdd.state.runs import run_admit, run_open
    from vsdd.state.surveys import Ctx, tables
    from vsdd.state.surveys.row_units import child_stories

    root = _prepare(tmp_path)
    sbp.await_merge(root, CYCLE, STORY, patch_id="p2", detail="waits")
    run = run_open(root, workflow="wave", cycle=CYCLE, session="s-x",
                   subject=WAVE, request="")
    run_admit(root, run.get("id", ""), STORY)
    frame = tables()[0]["wave"]
    ctx = Ctx(root=root, frame=frame, cycle=CYCLE, subject=WAVE,
              run_id=run.get("id", ""))
    ctx.run = {"stories": [STORY], "id": run.get("id", "")}

    import vsdd.state.surveys.notify as notify_mod

    sent: list = []
    monkeypatch.setattr(notify_mod, "notify",
                        lambda project, row, **kw: sent.append(row.get("id")),
                        raising=False)
    child_stories(ctx)
    record = decision_read(root, f"merge.{STORY}@{CYCLE}")
    assert record is not None and record["status"] == "open", ctx.errors
    assert record.get("digest") == "p2"  # RS P3: the patch id is the digest

    # one sender: the frame's notify step notifies each opened decision
    ctx2 = Ctx(root=root, frame=frame, cycle=CYCLE, subject=WAVE,
               run_id=run.get("id", ""))
    ctx2.opened = list(ctx.opened)
    from vsdd.state.surveys.steps import checkpoint_notify

    checkpoint_notify(ctx2)
    assert sent == [f"merge.{STORY}"], sent  # one notify for the decision


def test_stages_judge_the_verdict_not_the_step_record(tmp_path, monkeypatch):
    """RS P9 a (vd::stages): the review stage is done by the verdict — a
    frame whose run holds no step record named review closes when the
    verdict closes, and a ``no_result`` verdict holds the close
    (WR-survey-build-4)."""
    from vsdd.state.surveys import Ctx, tables
    from vsdd.state.surveys.row_stages import _review_verdict, _stages_row

    _, rows = tables()
    names = [name for table, step, name, _fn in
             ((r.table, r.after, r.name, r.fn) for r in rows)
             if table == "checkpoint" and step in ("stages", "assess")]
    assert "stages" in names and "review_verdict" in names

    root = sbp.make(tmp_path)
    frame = tables()[0]["plan"]
    ctx = Ctx(root=root, frame=frame, cycle=CYCLE, subject="", run_id="r-x")
    verdict = {"outcome": "converged", "reason": "clean", "head": "h",
               "blocking": [], "deferred": []}
    sbp.stand_verdict(
        monkeypatch,
        lambda project, subject, workflow="story", **_waivers: verdict)
    ctx.measured = {"done": []}
    _stages_row(ctx)
    assert "review" in ctx.measured["done"]  # no step record named review

    ctx = Ctx(root=root, frame=frame, cycle=CYCLE, subject="", run_id="r-x")
    _review_verdict(ctx)
    assert not ctx.hold  # converged: the close may run

    no_result = {"outcome": "no_result", "reason": "", "problems": [
        "round source missing: the reviewer file is gone",
    ], "blocking": [], "deferred": []}
    sbp.stand_verdict(
        monkeypatch,
        lambda project, subject, workflow="story", **_waivers: no_result)
    ctx = Ctx(root=root, frame=frame, cycle=CYCLE, subject="", run_id="r-x")
    _review_verdict(ctx)
    assert ctx.hold  # no counted pass: the close is held
    assert any("round source missing" in line for line in ctx.hold), ctx.hold
    assert not ctx.opened  # a no_result opens no decision


def _release_decision(root):
    from vsdd.state.decisions import decision_read
    from vsdd.state.store import StoreRefused

    try:
        return decision_read(root, f"release@{CYCLE}")
    except StoreRefused:
        return None


def test_trivial_verify_closes_on_standing_alone(tmp_path, monkeypatch):
    """VD::close (9.4): on ``trivial`` — no required step, so no review
    record can count — ``GR.standing`` ok and complete closes verify and
    opens ``release`` with no review record; a failed check holds it
    (WR-survey-build-11)."""

    root = _trivial_cycle(tmp_path / "closes")
    sbp.gr_stand_in(monkeypatch, standing={
        "ok": True, "error": "", "cycle": CYCLE, "sha": sbp.head_of(root),
        "base": "", "route": "trivial", "required": (), "checks": {},
        "out_of_date": [], "complete": True, "proven": [], "flaky": [],
    })
    code, data, err = _survey(root, "verify")
    assert code == 0, err
    assert data["config"]["frame"]["route"] == "trivial"
    code, data, err = _checkpoint(root, "verify", data["run_id"])
    record = _release_decision(root)
    assert record is not None and record["status"] == "open", data

    # a failed check: the close holds, no decision
    root = _trivial_cycle(tmp_path / "holds")
    sbp.gr_stand_in(monkeypatch, standing={
        "ok": True, "error": "", "cycle": CYCLE, "sha": sbp.head_of(root),
        "base": "", "route": "trivial", "required": (),
        "checks": {"traceability": "failed"}, "out_of_date": [],
        "complete": False, "proven": [], "flaky": [],
    })
    code, data, err = _survey(root, "verify")
    assert code == 0, err
    code, data, err = _checkpoint(root, "verify", data["run_id"])
    assert _release_decision(root) is None, data
    assert "traceability" in str(data.get("error", "")), data


def _trivial_cycle(tmp_path):
    from pathlib import Path

    Path(tmp_path).mkdir(parents=True, exist_ok=True)
    root = _prepare(Path(tmp_path))
    sbp.deliver(root, CYCLE, STORY)
    sbp.wave_closed(root, WAVE)
    from vsdd.state.cycles import CYCLE_CAP, cycle_dir
    from vsdd.state.store import read_record, write_record

    path = cycle_dir(root, CYCLE) / "cycle.json"
    record = read_record(path, "cycle-record")
    record["route"] = "trivial"
    write_record(path, record, cap=CYCLE_CAP, schema="cycle-record")
    return root


def test_no_proven_when_the_gate_does_not_stand(tmp_path, monkeypatch):
    """FR::no_proven (5.1, WR-survey-build-11): a standing that does not
    stand is the packet's review line, ``proven`` is unwritten, and on a
    route with steps the close is still the verdict's."""
    from vsdd.state.cycles import closure_read
    from vsdd.state import verdicts as verdicts_mod

    root = _prepare(tmp_path)
    sbp.wave_closed(root, WAVE)
    head = sbp.head_of(root)
    sbp.gr_stand_in(monkeypatch, standing={
        "ok": False, "error": "the suite gate does not stand", "cycle": CYCLE,
        "sha": head, "base": "", "route": "standard", "required": (),
        "checks": {"suite": "failed"}, "out_of_date": [], "complete": False,
        "proven": [], "flaky": [],
    })
    sbp.stand_verdict(
        monkeypatch,
        lambda project, subject, workflow="story", **_waivers: {
            "perimeter": "release", "subject": subject,
            "head": head, "passes": 1, "rounds_used": 1,
            "outcome": "converged", "reason": "clean",
            "blocking": [], "advisory": [], "deferred": [],
            "dismissed": [], "coverage_missing": [],
        } if workflow == "verify" else verdicts_mod.verdict(
            project, subject, workflow=workflow))
    code, data, err = _survey(root, "verify")
    assert code == 0, err
    code, data, err = _checkpoint(root, "verify", data["run_id"])
    record = _release_decision(root)
    assert record is not None and record["status"] == "open", data
    closure = closure_read(root, CYCLE, "verify", "") or {}
    assert closure.get("proven", []) == [], closure  # nothing is proven


def test_descope_row8_puts_the_story_in_no_unit_list(tmp_path):
    """MG::descope (row 8): the rejected story is descoped — closed, its
    worktree note loud — and the wave's survey lists no unit for it."""
    from vsdd.state.cycles import closure_read
    from vsdd.state.decisions import decision_open, settle_decision

    root = _prepare(tmp_path)
    decision_open(root, cycle=CYCLE, kind="blocked", subject=STORY,
                  packet="# blocked", reason="environment")
    settle_decision(root, f"blocked.{STORY}@{CYCLE}", "descope", [], "",
                    "sess-x")
    code, data, err = _survey(root, "wave")
    assert code == 0, err
    closure = closure_read(root, CYCLE, "story", STORY) or {}
    assert closure.get("state") == "closed"
    assert closure.get("descoped", "").startswith("blocked.")
    assert data["units"] == []  # row 8: the story is in no unit list


def test_descope_proofs_keep_a_foreign_worktree(tmp_path):
    """MG::proofs (5.3): the worktree the descope removes is the story's own
    work of this project, on the story's branch — a worktree that fails a
    proof is kept, nothing touched."""
    import subprocess

    from vsdd.config import load
    from vsdd.state.cycles import closure_read
    from vsdd.state.surveys.units import descope
    from vsdd.state import worktrees

    root = _prepare(tmp_path)
    config = load(root / ".factory" / "factory.toml")
    branch = worktrees.branch_name(config, STORY)
    tree = worktrees.story_path(root, STORY)
    subprocess.run(["git", "worktree", "add", "-q", "-b", branch, str(tree)],
                   cwd=root, check=True)
    answer = descope(root, CYCLE, STORY, {"id": "merge.S", "kind": "merge"},
                     config=config)
    assert answer["state"] == "descoped", answer
    assert not tree.exists()  # the story's own worktree is gone

    # a worktree that is no linked worktree of this project fails the proof
    other = worktrees.story_path(root, "S-9.02")
    subprocess.run(["git", "worktree", "add", "-q", "--detach", str(other)],
                   cwd=root, check=True)
    answer = descope(root, CYCLE, "S-9.02",
                     {"id": "merge.S-other", "kind": "merge"}, config=config)
    assert answer["state"] == "kept", answer
    assert other.exists()  # nothing touched
    closure = closure_read(root, CYCLE, "story", "S-9.02") or {}
    assert not closure  # the closure is untouched too


def test_evaluation_fault_is_loud_and_the_close_stands(tmp_path, monkeypatch):
    """UN::faults (5.1, WR-survey-build-26): the evaluation's refusal is the
    answer's error — exit 1, the close stands, and notify, flush and the
    release still run."""
    import vsdd.state.evaluations as evaluations
    from vsdd.state.cycles import closure_read
    from vsdd.state.store import StoreCorrupt

    root = _prepare(tmp_path)
    sbp.deliver(root, CYCLE, STORY)
    from vsdd.gates import gate_wave

    head = sbp.head_of(root)
    sbp.integration_tree(root, head)
    rounds = [{"run": "r-1", "round": 1, "sha": head, "passed": True,
               "findings": [], "needs": {}, "batches": 1, "holdout": {},
               "proven": []}]
    monkeypatch.setattr(gate_wave, "review_rounds", lambda p, s: rounds,
                        raising=False)
    from vsdd.state import verdicts as verdicts_mod

    verdict = {"perimeter": "wave", "subject": WAVE, "head": head, "passes": 1,
               "rounds_used": 1, "outcome": "converged", "reason": "clean",
               "blocking": [], "advisory": [], "deferred": [], "dismissed": [],
               "coverage_missing": []}
    sbp.stand_verdict(
        monkeypatch,
        lambda p, s, workflow="story": verdict
        if workflow == "wave" else verdicts_mod.verdict(
            p, s, workflow=workflow))
    monkeypatch.setattr(verdicts_mod, "summary",
                        lambda p, s, workflow="story": dict(
                            verdict, patch_id="", passes=1, rounds_used=1,
                            advisory=0, dismissed=0, waived=0)
                        if workflow == "wave" else verdicts_mod.summary(
                            p, s, workflow=workflow), raising=False)
    monkeypatch.setattr(
        evaluations, "evaluation_write",
        lambda project, **kw: (_ for _ in ()).throw(
            StoreCorrupt("the evaluation file is corrupt")),
        raising=False)
    code, data, err = _survey(root, "wave", "--subject", WAVE)
    assert code == 0, err
    run_id = data["run_id"]
    code, data, err = _checkpoint(root, "wave", run_id)
    assert code == 1, data
    assert "the evaluation file is corrupt" in str(data.get("error", "")), data
    closure = closure_read(root, CYCLE, "wave", WAVE) or {}
    assert closure.get("state") == "closed"  # the close stands
    # the machine's later steps ran under the fault (WR-survey-build-26):
    # the push step's answer is stored in the run record by the
    # push_record row that follows it
    from vsdd.state.runs import run_read

    record = run_read(root, run_id) or {}
    assert "push" in record, record  # break: the row's Stop ends the machine


def test_subject_examples_refused(tmp_path):
    """RT::examples: the subject the survey does not take is the usage
    refusal, exit 2."""
    root = _prepare(tmp_path, admit=False)
    for bad in ("../x", "W 1", "W-é", "*"):
        code, _out, err = _survey(root, "wave", "--subject", bad)
        assert code == 2, (bad, err)


# ------------------------------------------------------------------ mg -----

def test_merge_states(tmp_path):
    """5.2: a closure against its merge decision — rejected descopes, an
    approval after the wait leaves it, a later patch opens again."""
    from vsdd.state.surveys.units import descope

    root = sbp.make(tmp_path)
    sbp.await_merge(root, CYCLE, STORY, patch_id="p1", at="2026-11-20T08:00:00Z")
    decision = {"id": f"merge.{STORY}", "kind": "merge"}
    answer = descope(root, CYCLE, STORY, decision,
                     config=__import__("vsdd.config", fromlist=["load"]).
                     load(root / ".factory" / "factory.toml"))
    assert answer["state"] == "descoped"
    from vsdd.state.cycles import closure_read

    closure = closure_read(root, CYCLE, "story", STORY) or {}
    assert closure["state"] == "closed"
    assert closure["descoped"] == f"merge.{STORY}@{CYCLE}"
    # a second descope of a descoped closure: the closure stands
    answer = descope(root, CYCLE, STORY, decision,
                     config=__import__("vsdd.config", fromlist=["load"]).
                     load(root / ".factory" / "factory.toml"))
    assert answer["state"] == "descoped"


# ------------------------------------------------------------------ rt -----

def test_route_rows(tmp_path):
    """Rows 17 to 19 by hand (3.6): all waves closed answers ``verify``;
    an approved release decision answers ``release``; in a cycle whose
    verify is not due, an open decision answers ``human`` with the ids."""
    from vsdd.state.decisions import decision_open, settle_decision
    from vsdd.state.route import next_step

    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {"w1": [STORY]})
    sbp.admit(root, CYCLE, STORY)
    sbp.wave_closed(root, "w1")
    answer = next_step(root)
    assert answer == {"kind": "workflow", "command": "verify", "args": {}}

    decision_open(root, cycle=CYCLE, kind="blocked", packet="# blocked",
                  subject=STORY, reason="environment")
    answer = next_step(root)
    assert answer == {"kind": "workflow", "command": "verify", "args": {}}

    decision_open(root, cycle=CYCLE, kind="release", packet="# release",
                  ref="refs/heads/develop", digest=sbp.head_of(root))
    settle_decision(root, f"release@{CYCLE}", "approve", [], "", "sess-x")
    answer = next_step(root)
    assert answer == {"kind": "workflow", "command": "release", "args": {}}


def test_route_row19_answers_the_open_decisions(tmp_path):
    """Row 19: in a cycle whose verify is not due — the hotfix with an
    admitted story neither delivered nor descoped — an open decision
    answers ``human`` with the ids."""
    from vsdd.state.decisions import decision_open
    from vsdd.state.route import next_step

    root = sbp.make(tmp_path)
    hotfix = sbp.open_hotfix(root)
    sbp.admit(root, hotfix, STORY)
    decision_open(root, cycle=hotfix, kind="blocked", packet="# blocked",
                  subject=STORY, reason="environment")
    answer = next_step(root)
    assert answer["kind"] == "human", answer
    ids = answer["args"].get("decisions") or []
    assert any(ident.startswith("blocked.") for ident in ids), answer


def test_route_second_cycle_prefers_the_hotfix(tmp_path):
    """Row 5: a hotfix beside another open cycle is served first, and the
    workflow answer carries ``cycle`` in args."""
    from vsdd.state.route import next_step

    root = sbp.make(tmp_path)
    hotfix = sbp.open_hotfix(root)
    sbp.admit(root, hotfix, STORY)
    sbp.deliver(root, hotfix, STORY)
    answer = next_step(root)
    assert answer["kind"] == "workflow", answer
    assert answer["command"] == "verify", answer
    assert answer["args"].get("cycle") == hotfix


def test_required_checks_routes(tmp_path, monkeypatch):
    """D4: each route's tuple, the gate's part stood in (``GR.required``
    answers nothing, so the steps alone) — and a route of no built name is
    the ValueError (WR-survey-build-16 b)."""
    from vsdd.state.surveys import verify as verify_frame

    monkeypatch.setattr(verify_frame, "_gate_required", lambda route: (),
                        raising=False)
    assert verify_frame.required_checks("standard", "product", True).checks == (
        "adversarial", "security", "scenarios", "ui-review")
    assert verify_frame.required_checks("standard", "product", False).checks == (
        "adversarial", "security", "scenarios", "ui-review")
    assert verify_frame.required_checks("bugfix", "product", False).checks == (
        "adversarial", "security", "scenarios")
    assert verify_frame.required_checks("hotfix", "hotfix", False).checks == (
        "adversarial",)
    assert verify_frame.required_checks("trivial", "product", False).checks == ()
    assert verify_frame.required_checks("standard", "maintenance", False).checks == (
        "adversarial", "security", "scenarios", "ui-review")
    import pytest

    with pytest.raises(ValueError):
        verify_frame.required_checks("weird", "product", False)


def test_the_gates_measure_their_stages_through_checkpoint_plan(
        tmp_path, monkeypatch):
    """VD::stages (3.8, WR-survey-build-4): the plan's ``schedule`` is done
    by the plan gate measured now — no step record has to name it — so the
    checkpoint closes and the closure carries the stage."""
    from vsdd.state import gate_evidence
    from vsdd.state.cycles import closure_read, closure_update
    from vsdd.state.runs import run_open

    root = sbp.make(tmp_path)
    closure_update(root, CYCLE, "plan", "", lambda record: None)
    run = run_open(root, workflow="plan", cycle=CYCLE, session="s-1",
                   subject="", request="")
    verdict = {"outcome": "converged", "reason": "clean", "head": "h",
               "blocking": [], "deferred": []}
    sbp.stand_verdict(
        monkeypatch,
        lambda project, subject, workflow="story", **_waivers: verdict)
    measured: list = []

    def _gate(name):
        def answer(root_, subject, run_, wait, retry):
            measured.append(name)
            return {"ok": True, "state": "ok", "passed": True}
        return answer

    monkeypatch.setattr(gate_evidence, "registered_gate", _gate, raising=False)
    code, data, err = _checkpoint(root, "plan", run.get("id", ""))
    assert measured == ["plan"], measured  # measured by its gate, now
    closure = closure_read(root, CYCLE, "plan", "") or {}
    assert closure.get("state") == "closed", closure
    assert set(closure.get("stages") or {}) >= {"schedule", "review"}, closure
    assert data["status"] in ("done", "needs_human"), data


def test_a_decision_opened_after_assess_survives_decide(tmp_path, monkeypatch):
    """WR-survey-build-4: the checkpoint's decide resets nothing — the
    blocked decision the review-verdict row opened after ``assess`` is
    still in the answer."""
    from vsdd.state.surveys import Ctx, tables
    from vsdd.state.surveys.row_stages import _review_verdict
    from vsdd.state.surveys.steps import checkpoint_decide

    root = sbp.make(tmp_path)
    frame = tables()[0]["plan"]
    ctx = Ctx(root=root, frame=frame, cycle=CYCLE, subject="", run_id="r-x")
    verdict = {"outcome": "blocked", "reason": "reviewer_blocked", "head": "h",
               "blocking": [{"key": "k", "severity": "high"}], "deferred": []}
    sbp.stand_verdict(monkeypatch, lambda *a, **k: verdict)
    _review_verdict(ctx)
    assert ctx.opened and ctx.opened[0]["id"] == "blocked.plan", ctx.opened
    checkpoint_decide(ctx)
    # the step resets nothing: the row's decision stands (break: ctx.opened = [])
    assert ctx.opened and ctx.opened[0]["id"] == "blocked.plan", ctx.opened
    assert ctx.hold  # the close is held; the reason reaches the answer


def test_one_notify_through_the_story_checkpoint(tmp_path, monkeypatch):
    """WR-survey-build-8: with a channel configured, a decision the story
    checkpoint's assessment opens — a blocked step record giving
    ``blocked.<s>`` — is notified exactly once: one ``notify.failed`` event
    (break: a sender restored in ``apply_assessment``, two)."""
    from tests.unit._repo import set_keys

    root = _prepare(tmp_path)
    # A channel the configuration accepts whose send fails: `command` with
    # no command, so both a restored sender and the frame's notify step log
    # `notify.failed` (WR-survey-build-8: `carrier-pigeon` failed
    # config.load, and the test could not fail).
    set_keys(root, "notify", channel="command")
    from vsdd.state import steps as steps_mod
    from vsdd.state.runs import run_admit, run_open

    run = run_open(root, workflow="story", cycle=CYCLE, session="sess-ev",
                   subject=STORY, request="")
    run_admit(root, run.get("id", ""), STORY)
    record = {
        "step": {"run": run.get("id", ""), "name": "implement",
                 "workflow": "story", "subject": STORY, "attempt": 1,
                 "method": "tdd"},
        "status": "blocked", "summary": "the environment is broken",
        "head": sbp.head_of(root), "artifacts": [], "gates": [],
        "blocked": {"kind": "environment", "reason": "the compiler is gone"},
        "data": {},
    }
    steps_mod.store_step(root, record, "clerk", record["head"])
    code, data, err = _checkpoint(root, "story", run.get("id", ""))
    from vsdd.state.decisions import decision_read

    assert decision_read(root, f"blocked.{STORY}@{CYCLE}") is not None, data
    from vsdd.events import EventLog, events_dir_for

    events = EventLog(events_dir_for(root), "sess-ev").read()
    sends = [e for e in events if e.get("type") == "notify.failed"
             and e.get("decision") == f"blocked.{STORY}"]
    assert len(sends) == 1, sends  # break: a second sender, two events


def test_an_earlier_approval_opens_the_waiting_merge_again(tmp_path):
    """C1-2 guard 7: ``merge.<s>`` approved at T with the delivery waiting
    at a later ``at`` opens a new merge decision — the approval is another
    patch's (break: the comparison of the approval's time with the
    delivery's made always true)."""
    from tests.unit._repo import set_keys
    from vsdd.state.decisions import decision_open, settle_decision
    from vsdd.state.runs import run_admit, run_open

    root = _prepare(tmp_path)
    set_keys(root, "delivery", merge="human")
    decision_open(root, cycle=CYCLE, kind="merge", subject=STORY,
                  packet="# the merge", digest="patch-1")
    settle_decision(root, f"merge.{STORY}@{CYCLE}", "approve", [], "", "sess-x",
                    now="2000-01-01T00:00:00Z")
    from vsdd.state.store import now as now_stamp

    sbp.await_merge(root, CYCLE, STORY, patch_id="patch-2", at=now_stamp())

    run = run_open(root, workflow="story", cycle=CYCLE, session="sess-ev",
                   subject=STORY, request="")
    run_admit(root, run.get("id", ""), STORY)
    code, data, err = _checkpoint(root, "story", run.get("id", ""))
    from vsdd.state.decisions import decision_read

    record = decision_read(root, f"merge.{STORY}@{CYCLE}")
    assert record is not None, data
    assert record["status"] == "open", record
    assert record["digest"] == "patch-2", record


def test_a_rejected_merge_descopes_through_the_story_checkpoint(tmp_path):
    """WR-survey-build-14, the checkpoint half: through ``checkpoint story``
    a rejected ``merge.<s>`` whose story worktree holds an untracked file
    descopes the story, keeps the worktree, and the answer names the
    removal's fault (break: the old branch, a descoped answer's error
    dropped)."""
    import subprocess

    from vsdd.config import load
    from vsdd.state import worktrees
    from vsdd.state.cycles import closure_read
    from vsdd.state.decisions import decision_open, settle_decision
    from vsdd.state.runs import run_admit, run_open

    root = _prepare(tmp_path)
    sbp.await_merge(root, CYCLE, STORY, patch_id="p1", detail="waits")
    decision_open(root, cycle=CYCLE, kind="merge", subject=STORY,
                  packet="# the story waits to merge")
    settle_decision(root, f"merge.{STORY}@{CYCLE}", "reject", [], "", "s-rej")
    config = load(root / ".factory" / "factory.toml")
    tree = worktrees.story_path(root, STORY)
    subprocess.run(["git", "worktree", "add", "-q", "-b",
                    worktrees.branch_name(config, STORY), str(tree)],
                   cwd=root, check=True)
    (tree / "scratch.txt").write_text("untracked\n", encoding="utf-8")
    run = run_open(root, workflow="story", cycle=CYCLE, session="s-descope",
                   subject=STORY, request="")
    run_admit(root, run.get("id", ""), STORY)
    code, data, err = _checkpoint(root, "story", run.get("id", ""))
    closure = closure_read(root, CYCLE, "story", STORY) or {}
    assert closure.get("descoped", "").startswith("merge."), closure
    assert tree.exists()  # the removal was not forced
    assert "could not be removed" in str(data.get("error", "")), data


def test_a_hotfix_cycles_lock_scope_names_the_hotfix_branch(tmp_path):
    """WR-survey-build-16 c (3.1): a survey in a hotfix cycle takes the
    lock of the hotfix's branch, not of the project's scope (break: the
    project's scope)."""
    from vsdd.state.locks import lock_scope
    from vsdd.state.surveys import Ctx, tables
    from vsdd.state.surveys.steps import _lock_scope

    root = sbp.make(tmp_path)
    hotfix = sbp.open_hotfix(root)
    ctx = Ctx(root=root, frame=tables()[0]["story"], cycle=hotfix,
              subject=STORY, run_id="r-x")
    scope = _lock_scope(ctx, lock_scope)
    assert "hotfix/1.2.1" in str(scope), scope


def test_the_story_survey_counts_spikes_used(tmp_path, monkeypatch):
    """WR-survey-build-16 d: ``survey story`` answers ``spikes_used == 1``
    with one ledger entry of the unit (break: 0)."""
    from vsdd.state import spikes as spikes_mod

    entries = [{"id": "SP-001", "asker": f"story/{STORY}", "run": "",
                "opened": ""}]
    monkeypatch.setattr(spikes_mod, "spikes_list", lambda project, **kw: entries,
                        raising=False)
    root = _prepare(tmp_path)
    code, data, err = _survey(root, "story", "--subject", STORY)
    assert code == 0, err
    assert data["spikes_used"] == 1, data["spikes_used"]


# ---------------------------------------------------------------- orch -----


def _release_ready_project(tmp_path):
    """The release-close project: the decision approved, the release
    closure written."""
    from vsdd.state.cycles import closure_update
    from vsdd.state.decisions import decision_open, settle_decision

    root = _prepare(tmp_path)
    decision_open(root, cycle=CYCLE, kind="release", packet="# release",
                  ref="refs/heads/develop", digest=sbp.head_of(root))
    settle_decision(root, f"release@{CYCLE}", "approve", [], "", "sess-x")
    closure_update(root, CYCLE, "release", "",
                   lambda record: record.update({"version": "1.2.1",
                                                 "tag": "v1.2.1"}))
    return root


def test_an_open_merge_back_holds_the_release_checkpoint(tmp_path):
    """ORCH-43 (wave-4 ORDER.md 9.3), the release frame: with the hotfix's
    ``merge.back@<c>`` open, the release checkpoint lists it once among its
    decisions and answers ``needs_human`` (break: the frame's checkpoint
    takes the unit for a story's and lists nothing)."""
    from vsdd.state.decisions import decision_open

    root = _release_ready_project(tmp_path)
    decision_open(root, cycle=CYCLE, kind="merge", subject="back",
                  packet="# the hotfix's merge back conflicts")
    code, data, err = _survey(root, "release")
    assert code == 0, err
    code, data, err = _checkpoint(root, "release", data["run_id"])
    rows = [str(row.get("id", "")) for row in data.get("decisions", [])]
    assert rows == ["merge.back"], rows  # listed, once
    assert data["status"] == "needs_human", data


def test_an_open_maintain_merge_holds_the_maintain_checkpoint(tmp_path):
    """ORCH-43, the maintain frame: with the run's batched
    ``merge.maintain`` open, the maintain checkpoint lists it once and
    answers ``needs_human``."""
    import shutil

    from vsdd.state.decisions import decision_open

    root = sbp.make(tmp_path)
    shutil.rmtree(root / ".factory" / "cycles" / CYCLE)  # the standing cycle
    decision_open(root, cycle="_standing", kind="merge", subject="maintain",
                  packet="# the batched answer waits")
    code, data, err = _survey(root, "maintain", "--report-only")
    assert code == 0, err
    code, data, err = _checkpoint(root, "maintain", data["run_id"])
    rows = [str(row.get("id", "")) for row in data.get("decisions", [])]
    assert rows == ["merge.maintain"], rows
    assert data["status"] == "needs_human", data


def test_the_route_names_an_open_story_less_merge_before_the_release_row(tmp_path):
    """ORCH-43: the row ``only open decisions remain`` is tried before the
    row '``release@<c>`` is approved' for a cycle that holds an open
    ``merge.back@<c>`` — the route names the decision, not the release
    workflow (break: the release row first)."""
    from vsdd.state.decisions import decision_open, settle_decision
    from vsdd.state.route import next_step

    root = sbp.make(tmp_path)
    hotfix = sbp.open_hotfix(root)
    sbp.admit(root, hotfix, STORY)
    import subprocess

    subprocess.run(["git", "branch", "hotfix/1.2.1", "HEAD"], cwd=root,
                   check=True)  # the merge-back branch, at the head
    decision_open(root, cycle=hotfix, kind="release", packet="# release",
                  ref="refs/heads/hotfix/1.2.1", digest=sbp.head_of(root))
    settle_decision(root, f"release@{hotfix}", "approve", [], "", "sess-rel")
    decision_open(root, cycle=hotfix, kind="merge", subject="back",
                  packet="# the hotfix's merge back conflicts")
    answer = next_step(root)
    assert answer["kind"] == "human", answer
    ids = answer["args"].get("decisions") or []
    assert "merge.back" in ids, answer


def test_a_story_less_merge_settlement_leaves_the_failed_runs_alone(tmp_path):
    """ORCH-43, the failed-runs restart: a settled ``merge.maintain`` names
    no story, so the restart reading leaves it alone — both the run before
    and the run after the settlement count (break: the reader takes the
    unit for a story, the streak restarts at the settlement, and the early
    run stops counting)."""
    from vsdd.state.decisions import decision_open, settle_decision
    from vsdd.state.runs import run_open
    from vsdd.state.surveys import outcome as outcome_mod
    from vsdd.state.surveys import tables

    root = sbp.make(tmp_path)
    frame = tables()[0]["maintain"]
    run_open(root, workflow="maintain", cycle=CYCLE, session="s-1",
             subject="", request="")
    decision_open(root, cycle=CYCLE, kind="merge", subject="maintain",
                  packet="# the batched answer waits")
    settle_decision(root, f"merge.maintain@{CYCLE}", "approve", [], "", "s-2")
    late = run_open(root, workflow="maintain", cycle=CYCLE, session="s-2",
                    subject="", request="")
    count = outcome_mod.failed_runs(root, frame, CYCLE, "maintain",
                                    late.get("id", ""),
                                    "2026-12-01T00:00:00Z", subject="")
    assert count == 2, count


def test_an_open_story_less_merge_keeps_the_cycle_open(tmp_path):
    """ORCH-43, the hold: while an open merge decision of the hotfix cycle
    names no story, the release close holds — the cycle record carries no
    ``closed``, the route names the decision, and after `merge.back
    approve` it names release again."""
    import subprocess

    from vsdd.state.cycles import closure_update, cycle_read
    from vsdd.state.decisions import decision_open, settle_decision
    from vsdd.state.route import next_step

    root = sbp.make(tmp_path)
    hotfix = sbp.open_hotfix(root)
    sbp.admit(root, hotfix, STORY)
    subprocess.run(["git", "branch", "hotfix/1.2.1", "HEAD"], cwd=root,
                   check=True)  # the merge-back branch, at the head
    decision_open(root, cycle=hotfix, kind="release", packet="# release",
                  ref="refs/heads/hotfix/1.2.1", digest=sbp.head_of(root))
    settle_decision(root, f"release@{hotfix}", "approve", [], "", "sess-rel")
    closure_update(root, hotfix, "release", "",
                   lambda record: record.update({"version": "1.2.1",
                                                 "tag": "v1.2.1"}))
    decision_open(root, cycle=hotfix, kind="merge", subject="back",
                  packet="# the hotfix's merge back conflicts")
    from vsdd.state.runs import run_open

    run = run_open(root, workflow="release", cycle=hotfix, session="s-rel",
                   subject="", request="")
    code, data, err = _checkpoint(root, "release", run.get("id", ""))
    assert "merge.back" in str(data.get("error", "")), data  # the hold names it
    record = cycle_read(root, hotfix) or {}
    assert record is not None and not record.get("closed"), record
    route = next_step(root)
    assert "merge.back" in str(route.get("args", {}).get("reason", "")), route

    settle_decision(root, f"merge.back@{hotfix}", "approve", [], "", "sess-x")
    route = next_step(root)
    assert route.get("kind") == "workflow" and route.get("command") == "release", route


def test_an_open_maintain_merge_keeps_the_standing_open(tmp_path, monkeypatch):
    """ORCH-43, the hold for the maintain frame: with ``merge.maintain``
    open and a sweep the close would take, the close holds — the standing
    cycle stays open, the sweep data stays (no drop with the hold), and the
    route names the decision while it is open (clause 3, the second id).
    Breaks: the hold an error line; the standing cycle left out of the
    hoist."""
    import shutil

    from vsdd.gates import gate_sweep as GS
    from vsdd.state.cycles import closure_read, cycle_read
    from vsdd.state.decisions import decision_open
    from vsdd.state.route import next_step

    root = sbp.make(tmp_path)
    shutil.rmtree(root / ".factory" / "cycles" / CYCLE)  # the standing cycle
    decision_open(root, cycle="_standing", kind="merge", subject="maintain",
                  packet="# the batched answer waits")
    sweep = {"sweep": "deps", "run": "r-x", "sha": "0" * 40, "truncated": False,
             "findings": [], "fixable": []}
    dropped: list = []
    monkeypatch.setattr(GS, "sweep_data", lambda project, run: [dict(sweep)],
                        raising=False)
    monkeypatch.setattr(GS, "drop_run",
                        lambda project, run: dropped.append(run), raising=False)
    code, data, err = _survey(root, "maintain", "--report-only")
    assert code == 0, err
    code, data, err = _checkpoint(root, "maintain", data["run_id"])
    assert "merge.maintain" in str(data.get("error", "")), data
    record = cycle_read(root, "_standing") or {}
    assert record is not None and not record.get("closed"), record
    assert data["status"] == "needs_human", data
    closure = closure_read(root, "_standing", "maintain", "") or {}
    assert closure.get("state") != "closed", closure  # the close stood down
    assert dropped == []  # the sweep data stays: the close dropped nothing
    answer = next_step(root)
    assert answer["kind"] == "human", answer
    assert answer["args"]["decisions"] == ["merge.maintain"], answer
    assert "merge.maintain" in answer["args"]["reason"], answer


def test_story_less_merges_are_no_story_s_decisions(tmp_path):
    """ORCH-43, the clause-1 readers the first round missed: a settled
    story-less merge restarts no unit's failed-runs count —
    ``unit_outcome.failed_runs`` for `maintain` and `back`,
    ``surveys.outcome.failed_runs`` for `back` — and an open one blocks no
    story's decisions in ``story_unit.unit_decisions`` (break: the grammar
    takes the unit for a story)."""
    from vsdd.state import story_unit, unit_outcome
    from vsdd.state.decisions import decision_open, settle_decision
    from vsdd.state.runs import run_open
    from vsdd.state.surveys import outcome as outcome_mod
    from vsdd.state.surveys import tables

    root = sbp.make(tmp_path)
    frame = tables()[0]["maintain"]
    from vsdd.state.cycles import closure_update
    from vsdd.state.runs import run_admit

    early = run_open(root, workflow="maintain", cycle=CYCLE, session="s-1",
                     subject="", request="")
    for unit in ("maintain", "back"):
        decision_open(root, cycle=CYCLE, kind="merge", subject=unit,
                      packet="# a story-less merge waits")
        settle_decision(root, f"merge.{unit}@{CYCLE}", "reject", [], "",
                        "s-2")
        closure_update(root, CYCLE, "story", unit, lambda record: None)
    late = run_open(root, workflow="maintain", cycle=CYCLE, session="s-2",
                    subject="", request="")
    for unit in ("maintain", "back"):
        run_admit(root, early.get("id", ""), unit)
        run_admit(root, late.get("id", ""), unit)
        count = unit_outcome.failed_runs(root, CYCLE, unit, late.get("id", ""),
                                         "2026-12-01T00:00:00Z")
        assert count == 2, (unit, count)
        count = outcome_mod.failed_runs(root, frame, CYCLE, unit,
                                        late.get("id", ""),
                                        "2026-12-01T00:00:00Z", subject="")
        assert count == 2, (unit, count)
        decisions = story_unit.unit_decisions(root, CYCLE, unit)
        assert decisions["blocking"] is None, (unit, decisions["blocking"])


def test_descope_with_a_dirty_worktree_notes_and_keeps(tmp_path):
    """MG::descope_killed (5.2, WR-survey-build-14): the worktree a removal
    cannot take stays, and its note is loud in ``config.notes`` — through
    the wave survey, never swallowed."""
    import subprocess

    from vsdd.config import load
    from vsdd.state import worktrees
    from vsdd.state.cycles import closure_read
    from vsdd.state.decisions import decision_open, settle_decision

    root = _prepare(tmp_path)
    decision_open(root, cycle=CYCLE, kind="blocked", subject=STORY,
                  packet="# blocked", reason="environment")
    settle_decision(root, f"blocked.{STORY}@{CYCLE}", "descope", [], "",
                    "sess-x")
    config = load(root / ".factory" / "factory.toml")
    tree = worktrees.story_path(root, STORY)
    subprocess.run(["git", "worktree", "add", "-q", "-b",
                    worktrees.branch_name(config, STORY), str(tree)],
                   cwd=root, check=True)
    (tree / "scratch.txt").write_text("untracked\n", encoding="utf-8")
    code, data, err = _survey(root, "wave")
    assert code == 0, err
    closure = closure_read(root, CYCLE, "story", STORY) or {}
    assert closure.get("state") == "closed" and closure.get("descoped"), closure
    assert tree.exists()  # the removal was not forced
    notes = [str(note) for note in data["config"]["notes"]]
    assert any("could not be removed" in note for note in notes), notes


def test_merge_approval_runs_again_without_reopening(tmp_path):
    """MG::merge (row 7): the approved merge decision is not opened again
    while the delivery waits on the same patch; the run answers partial."""
    from vsdd.state.decisions import decision_status, decisions_list, \
        settle_decision
    from vsdd.state.runs import run_admit, run_open

    root = _prepare(tmp_path)
    sbp.await_merge(root, CYCLE, STORY, patch_id="p1",
                    at="2026-11-20T08:00:00Z")
    first = run_open(root, workflow="story", cycle=CYCLE, session="s-1",
                     subject=STORY, request="")
    run_admit(root, first.get("id", ""), STORY)
    code, data, err = _checkpoint(root, "story", first.get("id", ""))
    assert data["status"] == "needs_human", data
    settle_decision(root, f"merge.{STORY}@{CYCLE}", "approve", [], "", "s-2")

    second = run_open(root, workflow="story", cycle=CYCLE, session="s-3",
                      subject=STORY, request="")
    run_admit(root, second.get("id", ""), STORY)
    code, data, err = _checkpoint(root, "story", second.get("id", ""))
    merges = [str(ident).split("@", 1)[0] for ident, _r in
              decisions_list(root, cycle=CYCLE, kind="merge")]
    assert merges == [f"merge.{STORY}"], merges  # break: opened again
    assert decision_status(root, f"merge.{STORY}@{CYCLE}") == "approved"
    assert data["status"] == "partial", data


def test_no_delivery_record_no_merge(tmp_path):
    """MG::no_record (1.3): with no delivery record nothing opens — the
    story waits for its delivery, the checkpoint answers partial."""
    from vsdd.state.decisions import decisions_list
    from vsdd.state.runs import run_admit, run_open

    root = _prepare(tmp_path)
    run = run_open(root, workflow="story", cycle=CYCLE, session="s-1",
                   subject=STORY, request="")
    run_admit(root, run.get("id", ""), STORY)
    code, data, err = _checkpoint(root, "story", run.get("id", ""))
    assert code == 0, err
    assert data["status"] == "partial", data
    assert decisions_list(root, cycle=CYCLE, kind="merge") == [], data


def test_maintain_opens_a_merge_each(tmp_path):
    """MG::each (RS P3 d): the maintain run's waiting stories each get
    their own ``merge.<s>`` — the one batched decision is wf-maintain's."""
    import shutil

    from vsdd.state.decisions import decision_status, decisions_list
    from vsdd.state.runs import run_admit, run_open

    root = sbp.make(tmp_path)
    shutil.rmtree(root / ".factory" / "cycles" / CYCLE)  # the standing cycle
    sbp.await_merge(root, "_standing", "S-fix-1", patch_id="p1")
    sbp.await_merge(root, "_standing", "S-fix-2", patch_id="p2")
    run = run_open(root, workflow="maintain", cycle="_standing",
                   session="s-1", subject="", request="")
    run_admit(root, run.get("id", ""), "S-fix-1")
    run_admit(root, run.get("id", ""), "S-fix-2")
    code, data, err = _checkpoint(root, "maintain", run.get("id", ""))
    opened = [str(row.get("id", "")) for row in data.get("decisions", [])]
    assert "merge.S-fix-1" in opened and "merge.S-fix-2" in opened, data
    assert decision_status(root, "merge.S-fix-1@_standing") == "open"
    assert decision_status(root, "merge.S-fix-2@_standing") == "open"
    assert decisions_list(root, cycle="_standing", kind="merge"), data


def test_conflict_never_shadows_a_blocking_decision(tmp_path):
    """VD::blocked (D8, WR-survey-build-16): with a blocking decision open,
    the unit is blocked by the decision; the adoption conflict never
    shadows it."""
    from vsdd.state.cycles import closure_update
    from vsdd.state.decisions import decision_open
    from vsdd.state.story_unit import build

    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {WAVE: [STORY]})
    sbp.admit(root, CYCLE, STORY)
    decision_open(root, cycle=CYCLE, kind="blocked", subject=STORY,
                  packet="# blocked", reason="environment")
    closure_update(root, CYCLE, "story", STORY,
                   lambda record: record.update({"adoption": {"kind": "conflict"}}))
    unit = build(root, CYCLE, STORY)
    assert unit["blocked"] == {"kind": "blocked",
                               "decision": f"blocked.{STORY}", "open": True}, unit


def test_a_blocked_child_opens_blocked_and_the_row_runs_first(tmp_path):
    """WR-survey-build-6: the child-stories row is registered after ``run``
    (plan 3.2) - a blocked step record of the run's story opens
    ``blocked.<s>`` through the story checkpoint."""
    from vsdd.state import steps as steps_mod
    from vsdd.state.decisions import decision_status
    from vsdd.state.runs import run_admit, run_open
    from vsdd.state.surveys import tables

    assert any(row.table == "checkpoint" and row.after == "run"
               and row.name == "child_stories" for row in tables()[1]), \
        "the child-stories row runs after decide (WR-survey-build-6's break)"
    root = _prepare(tmp_path)
    run = run_open(root, workflow="story", cycle=CYCLE, session="s-1",
                   subject=STORY, request="")
    run_admit(root, run.get("id", ""), STORY)
    record = {
        "step": {"run": run.get("id", ""), "name": "implement",
                 "workflow": "story", "subject": STORY, "attempt": 1,
                 "method": "tdd"},
        "status": "blocked", "summary": "the environment is broken",
        "head": sbp.head_of(root), "artifacts": [], "gates": [],
        "blocked": {"kind": "environment", "reason": "the compiler is gone"},
        "data": {},
    }
    steps_mod.store_step(root, record, "clerk", record["head"])
    code, data, err = _checkpoint(root, "story", run.get("id", ""))
    assert decision_status(root, f"blocked.{STORY}@{CYCLE}") == "open", data


def test_one_subject_rule_moves_all_three_readers(tmp_path, monkeypatch):
    """widen-survey-build-r4-C1-5: the review-verdict row's decision unit,
    the counters row's waived output and the items unit read
    ``_judge_subject``'s waivers-at value — a change of the rule moves all
    three together (the one subject rule, topics/verdicts.md). Break: one
    of the three back to its own ``ctx.subject or ctx.frame.workflow``."""
    from vsdd.state import verdicts as verdicts_mod
    from vsdd.state.surveys import Ctx, tables
    from vsdd.state.surveys import row_stages
    from vsdd.state.surveys.row_stages import _counters_row, _review_verdict

    root = sbp.make(tmp_path)
    frame = tables()[0]["plan"]
    monkeypatch.setattr(row_stages, "_judge_subject",
                        lambda ctx: ("", "moved"), raising=False)
    sbp.stand_verdict(
        monkeypatch,
        lambda project, subject, workflow="story", **_waivers: {
            "outcome": "blocked", "reason": "cap", "head": "h",
            "blocking": [], "deferred": []})
    waived_at: list = []
    monkeypatch.setattr(verdicts_mod, "waivers",
                        lambda project, unit: waived_at.append(unit) or [],
                        raising=False)
    items_at: list = []
    monkeypatch.setattr(verdicts_mod, "items",
                        lambda project, workflow, unit:
                        items_at.append(unit) or [],
                        raising=False)

    ctx = Ctx(root=root, frame=frame, cycle=CYCLE, subject="", run_id="r-x")
    _review_verdict(ctx)
    assert [str(row.get("id", "")) for row in ctx.opened] == [
        "finding.moved"], ctx.opened

    ctx = Ctx(root=root, frame=frame, cycle=CYCLE, subject="", run_id="r-x")
    ctx.output = {"config": {"frame": {}}}
    _counters_row(ctx)
    assert waived_at == ["moved"], waived_at
    assert items_at == ["moved"], items_at
