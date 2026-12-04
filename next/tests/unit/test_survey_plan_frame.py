"""T1 to T4, T6 and T23 of the survey-plan build (plan section 7): the
survey and checkpoint objects, the usage refusals, row 1, the lock-free
frames, the precondition paths and the remedies."""

from __future__ import annotations

import json

import pytest

from . import survey_plan_project as spp
from .state_fixtures import CYCLE
from .story_ready import make_project as make_story_project

KEYS = {
    "ok", "error", "run_id", "workflow", "subject", "cycle", "scope",
    "project_dir", "plugin_root", "head", "preconditions", "done", "units",
    "config", "limits", "spikes_used", "rounds_used", "decisions", "waived",
    "next",
}
CHECK_KEYS = {"ok", "error", "status", "progress", "decisions", "next"}


def _data(out: str) -> dict:
    return json.loads(out)


def test_t1_objects_carry_the_whole_schema_on_every_path(tmp_path):
    root = spp.make(tmp_path)
    key = spp.caller_key(root)
    code, out, _err = spp.vsdd(root, "survey", "spec", "--json", key=key, tmp=tmp_path)
    data = _data(out)
    assert code == 0, data
    assert KEYS <= set(data)
    assert data["ok"] is True and data["cycle"] == CYCLE
    assert isinstance(data["config"]["frame"], dict)
    assert data["config"]["notes"] == [] and data["config"]["revise"] == {}
    run_id = data["run_id"]
    code, out, _err = spp.vsdd(root, "checkpoint", "spec", "--run", run_id,
                               "--json", key=spp.caller_key(root), tmp=tmp_path)
    close = _data(out)
    # WR-survey-build-4 (RS P9 a, P15): the review verdict of a fresh spec
    # unit is no_result, the close is held, and the hold's reason travels to
    # the answer's error — the unit stays open, `partial`.
    assert code == 1 and close["ok"] is False, close
    assert "no_result" in close["error"]
    assert CHECK_KEYS <= set(close)
    assert close["status"] == "partial" and close["progress"] is False

    # An unmet precondition: every row listed, ok false, exit 1.
    bare = spp.make(tmp_path / "nobrief", brief=False)
    code, out, _err = spp.vsdd(bare, "survey", "spec", "--json",
                               key=spp.caller_key(bare), tmp=tmp_path)
    denied = _data(out)
    assert code == 1 and denied["ok"] is False
    assert KEYS <= set(denied)
    names = {row["name"] for row in denied["preconditions"]}
    assert {"project_ready", "hooks_alive", "cycle_open", "brief_approved"} <= names
    assert denied["run_id"] == ""


def test_t1_checkpoint_of_ended_run_and_failed_outcome(tmp_path):
    root = spp.make(tmp_path)
    key = spp.caller_key(root)
    _code, out, _err = spp.vsdd(root, "survey", "spec", "--json", key=key, tmp=tmp_path)
    run_id = _data(out)["run_id"]
    code, out, _err = spp.vsdd(
        root, "checkpoint", "spec", "--run", run_id, "--outcome", "failed",
        "--json", key=spp.caller_key(root), tmp=tmp_path,
    )
    data = _data(out)
    # WR-survey-build-4 (RS P15): the held close's reason travels; the
    # --outcome word still names the status.
    assert code == 1 and data["status"] == "failed" and data["progress"] is False
    assert "no_result" in data["error"]
    # An ended run writes nothing and answers from the closure.
    code, out, _err = spp.vsdd(root, "checkpoint", "spec", "--run", run_id,
                               "--json", key=spp.caller_key(root), tmp=tmp_path)
    again = _data(out)
    assert code == 0 and again["status"] in ("partial", "done", "blocked")
    assert again["progress"] is False


def test_t2_usage_refusals_and_a_landing_frame(tmp_path):
    root = spp.make(tmp_path)
    key = spp.caller_key(root)

    def refused(*args: str) -> str:
        code, out, err = spp.vsdd(root, "survey", *args, "--json", key=key,
                                  tmp=tmp_path)
        assert code == 2, (args, out, err)
        data = _data(out)
        assert KEYS <= set(data)  # the whole object prints in its empty form
        return data["error"]

    assert "not an option" in refused("spec", "--amend")
    assert "not an option" in refused("spec", "--subject", "S-1.01")
    assert "intent" in refused("feature", "--request-uri", "a", "--intent", "wild")
    assert "severity" in refused("feature", "--request-uri", "a",
                                 "--severity", "urgent")
    assert "escape" in refused("spec", "--guidance-uri", "%zz")
    long_text = "x" * 1201
    assert "1200" in refused("spec", "--guidance-uri", long_text)
    assert "subject" in refused("spike", "--subject", "../x")
    assert "subject" in refused("spike", "--subject", "has space")
    assert "no request" in refused("feature", "--json") or "request" in refused(
        "feature", "--json"
    )
    # The feature's --subject is D6's request text: a change-request id.
    assert "change request id" in refused("feature", "--subject", "CR-1")
    code, out, _err = spp.vsdd(root, "survey", "feature", "--subject", "CR-001",
                               "--json", key=key, tmp=tmp_path)
    accepted = _data(out)
    assert code == 1  # accepted: the request queues, a usage refusal exits 2
    assert accepted["subject"] == ""  # the feature runs under subject ""
    assert accepted["config"]["frame"]["queued"].startswith("CR-")

    # A module added to FR/: its row and its frame land.
    import vsdd.state.surveys as surveys_module

    probe = Path_of(surveys_module) / "probe_widen.py"
    try:
        probe.write_text(
            "from . import Frame, Row\n"
            "def _row(ctx):\n"
            "    ctx.errors.append('probe-row')\n"
            "FRAME = Frame(workflow='probeframe', lock=False, options=(),\n"
            "              preconditions=(), gates=(), decision='', module=None)\n"
            "ROWS = [Row('survey', 'answer', 'probe_row', _row)]\n",
            encoding="utf-8",
        )
        surveys_module._FRAMES = None
        frames, rows = surveys_module.tables()
        assert "probeframe" in frames
        assert any(row.name == "probe_row" for row in rows)
    finally:
        probe.unlink(missing_ok=True)
        surveys_module._FRAMES = None
        surveys_module.tables()


def Path_of(module):
    from pathlib import Path

    return Path(module.__file__).resolve().parent


def test_t3_row_1_and_the_cl_r2_marks(tmp_path):
    # Row 1 of section 1.4: `survey spec` runs, takes the lock, closes.
    root = spp.make(tmp_path)
    key = spp.caller_key(root)
    code, out, _err = spp.vsdd(root, "survey", "spec", "--json", key=key, tmp=tmp_path)
    data = _data(out)
    assert code == 0 and data["run_id"]
    from vsdd.state.locks import lock_entries
    from vsdd.state.runs import run_read

    assert any(entry.get("run") == data["run_id"] for entry in lock_entries(root))
    assert run_read(root, data["run_id"]).get("workflow") == "spec"

    # CL-R2, the `none` leg: the greenfield cycle's first survey marks
    # nothing — no spec decision exists yet to be the latest approved one.
    assert data["config"]["frame"]["amendment"] is False

    # CL-R2: the mark holds when the cycle began with a brief and has no
    # spec decision of its own — an earlier (standing) approval marks, the
    # cycle's own approved one does not, its own revise does not, and a CR
    # cycle does not.
    spp.approve_spec(root, standing=True)
    code, out, _err = spp.vsdd(root, "survey", "spec", "--json", key=key, tmp=tmp_path)
    assert _data(out)["config"]["frame"]["amendment"] is True

    rooted = spp.make(tmp_path / "own")
    spp.approve_spec(rooted, CYCLE)
    code, out, _err = spp.vsdd(rooted, "survey", "spec", "--json",
                               key=spp.caller_key(rooted), tmp=tmp_path)
    assert _data(out)["config"]["frame"]["amendment"] is False

    revised = spp.make(tmp_path / "revise")
    spp.revise_spec(revised, CYCLE)
    code, out, _err = spp.vsdd(revised, "survey", "spec", "--json",
                               key=spp.caller_key(revised), tmp=tmp_path)
    assert _data(out)["config"]["frame"]["amendment"] is False

    cr = _cr_cycle(tmp_path / "crcycle")
    from types import SimpleNamespace

    from vsdd.state.surveys.spec import frame_config

    assert frame_config(SimpleNamespace(root=cr, cycle="feature-1"))["amendment"] is False


def _cr_cycle(path):
    """A cycle a change request opened: request CR-001, route written."""
    from vsdd.state.cycles import cycle_write
    from .state_fixtures import _make_project
    import tests.unit.state_fixtures as sf

    root = _make_project(path)
    sf.approve = None
    cycle_write(
        root,
        {
            "id": "feature-1",
            "kind": "feature",
            "title": "A change",
            "route": "standard",
            "opened": "2026-11-24T08:00:00Z",
            "baseline": "",
            "request": "CR-001",
        },
    )
    return root


@pytest.mark.parametrize("workflow,free", [("spike", "question"), ("discover", "request")])
def test_t4_lock_free_frames_resume_and_leave_others_alone(tmp_path, workflow, free):
    root = spp.make(tmp_path)
    key = spp.caller_key(root, session="sess-spike-1")
    text = spp.encode("why is the queue slow" if workflow == "spike" else "idea text")
    flag = "--question-uri" if free == "question" else "--request-uri"
    code, out, _err = spp.vsdd(
        root, "survey", workflow, flag, text, "--json", key=key, tmp=tmp_path
    )
    data = _data(out)
    assert code == 0, data
    first = data["run_id"]
    assert first, data
    from vsdd.state.locks import lock_entries
    from vsdd.state.runs import run_read, run_require
    from vsdd.state.steps import run_has_steps

    assert lock_entries(root) == []  # a lock-free frame takes no lock
    record = run_read(root, first)
    assert record["workflow"] == workflow and record["subject"] == ""

    # Re-entry: the same run when it holds no step record.
    code, out, _err = spp.vsdd(
        root, "survey", workflow, flag, text, "--json", key=key, tmp=tmp_path
    )
    assert _data(out)["run_id"] == first

    # A record in it: the next survey ends the run and opens a new one.
    spp.step_record(root, first, "survey", workflow=workflow, subject="",
                    summary="asked")
    assert run_has_steps(root, first)
    code, out, _err = spp.vsdd(
        root, "survey", workflow, flag, text, "--json", key=key, tmp=tmp_path
    )
    second = _data(out)["run_id"]
    assert second and second != first
    assert run_read(root, first).get("ended")
    assert not run_require(root, second).get("ended")

    # Another session's live run is untouched.
    other_key = spp.caller_key(root, session="sess-other-9")
    code, out, _err = spp.vsdd(
        root, "survey", workflow, flag, text, "--json", key=other_key, tmp=tmp_path
    )
    theirs = _data(out)["run_id"]
    assert theirs and theirs != second
    assert not run_read(root, theirs).get("ended")


def test_t6_each_precondition_met_then_unmet(tmp_path):
    # cycle_open unmet: no cycle at all.
    root = spp.make(tmp_path)
    import shutil

    shutil.rmtree(root / ".factory" / "cycles" / CYCLE)
    code, out, _err = spp.vsdd(root, "survey", "spec", "--json",
                               key=spp.caller_key(root), tmp=tmp_path)
    data = _data(out)
    assert code == 1
    rows = {row["name"]: row for row in data["preconditions"]}
    assert rows["cycle_open"]["met"] is False
    assert rows["cycle_open"]["detail"]

    # brief_approved unmet: the cycle is there, the decision is not settled.
    root = spp.make(tmp_path / "b")
    from vsdd.state.decisions import decision_open

    decision_open(root, cycle=CYCLE, kind="brief", packet="# brief")
    code, out, _err = spp.vsdd(root, "survey", "spec", "--json",
                               key=spp.caller_key(root), tmp=tmp_path)
    data = _data(out)
    rows = {row["name"]: row for row in data["preconditions"]}
    assert rows["brief_approved"]["met"] is False

    # Met: the survey starts.
    root = spp.make(tmp_path / "c")
    code, out, _err = spp.vsdd(root, "survey", "spec", "--json",
                               key=spp.caller_key(root), tmp=tmp_path)
    assert _data(out)["ok"] is True

    # plan's rows: spec_approved and own_spec unmet, then met.
    root = spp.make(tmp_path / "plan")
    code, out, _err = spp.vsdd(root, "survey", "plan", "--json",
                               key=spp.caller_key(root), tmp=tmp_path)
    data = _data(out)
    assert code == 1
    rows = {row["name"]: row for row in data["preconditions"]}
    assert rows["spec_approved"]["met"] is False
    assert rows["own_spec"]["met"] is False
    spp.approve_spec(root, CYCLE)
    code, out, _err = spp.vsdd(root, "survey", "plan", "--json",
                               key=spp.caller_key(root), tmp=tmp_path)
    data = _data(out)
    rows = {row["name"]: row for row in data["preconditions"]}
    assert rows["spec_approved"]["met"] is True
    assert rows["own_spec"]["met"] is True

    # feature's baseline_exists unmet: exit 1, and no feature cycle is
    # written (5.2: the cycle opens after the run and the lock). The
    # request itself is written first (D6) and stays queued.
    root = spp.make(tmp_path / "feat", with_cycle=False)
    code, out, _err = spp.vsdd(root, "survey", "feature", "--request-uri",
                               spp.encode("make the wide table narrow"),
                               "--json", key=spp.caller_key(root), tmp=tmp_path)
    data = _data(out)
    assert code == 1, data
    rows = {row["name"]: row for row in data["preconditions"]}
    assert rows["baseline_exists"]["met"] is False
    from vsdd.state.cycles import cycles_open as _open

    assert _open(root) == []
    assert data["cycle"] == ""


def test_t6_path_f_the_units_own_decision_is_open(tmp_path):
    from vsdd.state.decisions import decision_open

    root = spp.make(tmp_path)
    decision_open(root, cycle=CYCLE, kind="spec", packet="# the specification")
    code, out, _err = spp.vsdd(root, "survey", "spec", "--json",
                               key=spp.caller_key(root), tmp=tmp_path)
    data = _data(out)
    assert code == 1 and data["ok"] is False
    assert "spec waits on decision spec:" in data["error"]
    assert "vsdd decide spec <choice>" in data["error"]
    assert data["error"].rstrip().endswith(f"decisions{data['error'][-1]}spec.md") or \
        f"cycles/{CYCLE}/decisions/spec.md" in data["error"]


def test_t23_remedies_name_the_command(tmp_path):
    # M1: the remedy is the decide line, and running it as the refused
    # caller would lets the survey start.
    from vsdd.state.decisions import decision_open

    root = spp.make(tmp_path)
    decision_open(root, cycle=CYCLE, kind="blocked", subject="spec",
                  reason="environment", packet="# blocked")
    key = spp.caller_key(root)
    code, out, _err = spp.vsdd(root, "survey", "spec", "--json", key=key,
                               tmp=tmp_path)
    data = _data(out)
    assert "spec waits on decision blocked.spec:" in data["error"]
    assert "`vsdd decide blocked.spec <choice>" in data["error"]
    code, out, _err = spp.vsdd(root, "decide", "blocked.spec", "retry",
                               "--json", tmp=tmp_path)
    assert code == 0, out
    code, out, _err = spp.vsdd(root, "survey", "spec", "--json", key=key,
                               tmp=tmp_path)
    assert _data(out)["ok"] is True

    # M2: the queued request's remedy is the feature survey with the id,
    # which queues again beside the open cycle — accepted, exit 1.
    code, out, _err = spp.vsdd(root, "survey", "feature", "--request-uri",
                               spp.encode("a wish for M2"), "--json", key=key,
                               tmp=tmp_path)
    data = _data(out)
    assert code == 1
    queued = data["config"]["frame"]["queued"]
    assert f"queued: {queued} starts when cycle {CYCLE} closes" in data["error"]
    assert f"/vsdd-factory:feature {queued}" in data["error"]
    code, out, _err = spp.vsdd(root, "survey", "feature", "--request-uri",
                               spp.encode(queued), "--json", key=key,
                               tmp=tmp_path)
    again = _data(out)
    assert code == 1
    assert again["config"]["frame"]["queued"] == queued  # the id takes it again


def test_t6_a_cycle_decision_waits_not_the_standing_frames(tmp_path):
    """Path F reads the run cycle's decisions only: an open ``spec``
    decision in the product cycle holds no standing frame — the ingest
    starts (WR-survey-plan-6, part 3)."""
    from vsdd.state.decisions import decision_open

    root = spp.make(tmp_path)
    decision_open(root, cycle=CYCLE, kind="spec", packet="# the specification")
    code, out, _err = spp.vsdd(root, "survey", "ingest", "--json",
                               key=spp.caller_key(root), tmp=tmp_path)
    data = _data(out)
    assert code == 0, data
    assert data["run_id"]


def _write_active_amendment(root, ident: str = "CR-007") -> None:
    """An active amendment request in the open cycle, in the store's own
    file grammar."""
    path = root / ".factory" / "requests" / f"{ident}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "---\n"
        f"id: {ident}\n"
        "title: Amend the specification\n"
        "status: active\n"
        "received: 2026-11-25T08:00:00Z\n"
        f"cycle: {CYCLE}\n"
        "amendment: true\n"
        "decision: spec-gap.delta\n"
        "---\n"
        "the gaps the amendment covers\n",
        encoding="utf-8",
    )


def test_t6_gap_amended_and_reference_present_met_then_unmet(tmp_path):
    """The two remaining precondition rows, each met then unmet
    (WR-survey-plan-18)."""
    from vsdd.state.decisions import decision_open

    # gap_amended, unmet: --amend with no active amendment request.
    root = spp.make(tmp_path / "gap-unmet")
    code, out, _err = spp.vsdd(root, "survey", "feature", "--amend", "--json",
                               key=spp.caller_key(root), tmp=tmp_path)
    data = _data(out)
    assert code == 1, data
    rows = {row["name"]: row for row in data["preconditions"]}
    assert rows["gap_amended"]["met"] is False
    assert rows["gap_amended"]["detail"]

    # gap_amended, met: an active amendment request in the open cycle.
    root = spp.make(tmp_path / "gap-met")
    _write_active_amendment(root)
    decision_open(root, cycle=CYCLE, kind="spec-gap", subject="delta",
                  packet="# the gaps")
    code, out, _err = spp.vsdd(root, "survey", "feature", "--amend", "--json",
                               key=spp.caller_key(root), tmp=tmp_path)
    data = _data(out)
    assert code == 0, data
    assert data["cycle"] == CYCLE

    # reference_present, unmet: a subject with no .reference tree.
    root = spp.make(tmp_path / "ref-unmet")
    code, out, _err = spp.vsdd(root, "survey", "ingest", "--subject", "contracts",
                               "--json", key=spp.caller_key(root), tmp=tmp_path)
    data = _data(out)
    assert code == 1, data
    rows = {row["name"]: row for row in data["preconditions"]}
    assert rows["reference_present"]["met"] is False
    assert ".reference/contracts" in rows["reference_present"]["detail"]

    # reference_present, met: the reference tree with a .git in it.
    root = spp.make(tmp_path / "ref-met")
    reference = root / ".reference" / "contracts"
    reference.mkdir(parents=True)
    (reference / ".git").write_text("gitdir: elsewhere\n", encoding="utf-8")
    code, out, _err = spp.vsdd(root, "survey", "ingest", "--subject", "contracts",
                               "--json", key=spp.caller_key(root), tmp=tmp_path)
    data = _data(out)
    assert code == 0, data
    # the frame's source is the clone's absolute root when the clone is
    # there (WB-wf-ingest-3) — the pin moved from the reference's name
    assert data["config"]["frame"]["source"] == str(reference)


def test_t23_m4_and_m5_remedies(tmp_path):
    """M4's remedy is the cycle close, run as the refused caller; M5's
    queued request holds when the caller runs the feature survey again
    (WR-survey-plan-18)."""
    from vsdd.state.decisions import decision_open, settle_decision

    # M4: the dropped brief; the close runs exactly as the remedy names it
    # — no --version, for a dropped cycle was never released (D39,
    # WR-survey-plan-18) — then a fresh brief decision opens.
    root = spp.make(tmp_path / "m4")
    spp.open_brief_file(root)
    decision_open(root, cycle=CYCLE, kind="brief", packet="# the brief")
    settle_decision(root, f"brief@{CYCLE}", "drop", [], "gone", "s")
    key = spp.caller_key(root)
    code, out, _err = spp.vsdd(root, "checkpoint", "brief", "--json", tmp=tmp_path)
    data = _data(out)
    assert code == 1
    assert "the brief was dropped" in data["error"]
    assert f"vsdd cycle close --cycle {CYCLE}" in data["error"]
    code, out, _err = spp.vsdd(root, "cycle", "close", "--cycle", CYCLE,
                               "--json", tmp=tmp_path)
    closed = _data(out)
    assert code == 0, closed
    assert closed["version"] == ""  # no release is recorded
    from vsdd.state.surveys.feature import baseline_of

    assert baseline_of(root) == ""  # the closed cycle is no baseline
    code, out, _err = spp.vsdd(root, "checkpoint", "brief", "--json", tmp=tmp_path)
    data = _data(out)
    assert code == 0 and data["status"] == "needs_human", data

    # M5, built by survey-upkeep: without a released version the critical
    # request queues with M9's remedy; the caller's next feature survey
    # holds the same queued request.
    root = spp.make(tmp_path / "m5")
    key = spp.caller_key(root)
    code, out, _err = spp.vsdd(
        root, "survey", "feature", "--request-uri", spp.encode("an urgent wish"),
        "--severity", "critical", "--json", key=key, tmp=tmp_path,
    )
    data = _data(out)
    assert code == 1
    queued = data["config"]["frame"]["queued"]
    assert "no released version to cut a hotfix from" in data["error"]
    code, out, _err = spp.vsdd(
        root, "survey", "feature", "--request-uri", spp.encode(queued),
        "--json", key=key, tmp=tmp_path,
    )
    again = _data(out)
    assert code == 1
    assert again["config"]["frame"]["queued"] == queued


def test_refusals_name_the_built_workflows(tmp_path):
    """The refusal names what is built (WR-survey-plan-26); `multi` — the
    frame this unit's round added — is in the listing, and the whole
    sentence is not pinned: a later frame lands, and a whole listing would
    go red again under it (ORCH-69; ORCH-330)."""
    root = spp.make(tmp_path)
    code, out, _err = spp.vsdd(root, "survey", "hub", "--json", tmp=tmp_path)
    data = _data(out)
    assert code == 2
    built = [one.strip() for one in
             data["error"].rpartition("built: ")[2].split(",")]
    assert "multi" in built, data["error"]
    assert "only 'story' is" not in data["error"]
    code, out, _err = spp.vsdd(root, "checkpoint", "hub", "--run", "r-none",
                               "--json", key=spp.caller_key(root), tmp=tmp_path)
    data = _data(out)
    assert code == 2
    built = [one.strip() for one in
             data["error"].rpartition("built: ")[2].split(",")]
    assert "multi" in built, data["error"]


def test_t23_the_story_ready_project_is_unchanged(tmp_path):
    """The base's story survey over a story-ready project answers as it
    did: without a subject it is the dispatcher's usage refusal."""
    root = make_story_project(tmp_path)
    code, out, _err = spp.vsdd(root, "survey", "story", "--json", tmp=tmp_path)
    data = _data(out)
    assert code == 2, data
    assert "subject" in data["error"]
    assert KEYS <= set(data)
