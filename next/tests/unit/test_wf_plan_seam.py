"""The plan workflow's seams, through the real code (plan widen/wave-3
wf-plan.md 7, rows s1 to s3).

s1: a real ``vsdd survey plan`` through the dispatcher answers, typed, every
key the script reads, with the decoded guidance. s2: a real ``plan schedule
--run`` answers ``sha``, ``metrics.waves`` and ``metrics.estimate``, a failing
plan carries ``failures``, and ``gate plan --story`` in the run passes with no
``unit`` (gate-plan D10). s3: the dumped step records stored through the real
``store_step`` lie under ``steps/plan/_/`` and ``step_read`` finds the
outline. Standard library only, plus the shipped package.
"""

import json
from pathlib import Path

from tests.unit import gate_plan_project as gp
from tests.unit import survey_plan_project as spp
from tests.unit.survey_plan_project import CYCLE

GUIDANCE = "keep stories é small*"
GUIDANCE_ENCODED = "keep%20stories%20%C3%A9%20small%2A"


def _plan_survey(tmp_path, monkeypatch, **make_extra):
    """One real plan survey over the seam project, answered whole."""
    root = spp.make(tmp_path, **make_extra)
    spp.approve_spec(root, CYCLE)
    from tests.unit._repo import set_keys

    set_keys(root, "commands", test="", test_report="")
    key = spp.caller_key(root)
    code, out, err = spp.vsdd(
        root, "survey", "plan", f"--guidance-uri={GUIDANCE_ENCODED}", "--json",
        key=key, tmp=tmp_path,
    )
    return root, code, out, err


def test_s1_survey_plan_answers_whole_and_typed(tmp_path, monkeypatch) -> None:
    root, code, out, err = _plan_survey(tmp_path, monkeypatch)
    assert code == 0, (out, err)
    data = json.loads(out)

    typed = {
        "ok": bool, "error": str, "run_id": str, "workflow": str, "subject": str,
        "cycle": str, "scope": str, "project_dir": str, "plugin_root": str,
        "preconditions": list, "done": list, "limits": dict, "rounds_used": int,
        "waived": list, "next": dict,
    }
    for key, kind in typed.items():
        assert key in data, f"the survey answers no {key}"
        assert isinstance(data[key], kind), f"{key} is {type(data[key]).__name__}, not {kind.__name__}"
    assert data["ok"] is True
    assert data["error"] == ""
    assert data["workflow"] == "plan"
    assert data["cycle"] == CYCLE
    assert data["scope"] in ("full", "delta")
    assert data["project_dir"] == str(root)
    assert isinstance(data["config"], dict)
    for key in ("tier_override", "guidance", "revise", "review_rules", "notes"):
        assert key in data["config"], f"config carries no {key}"
    assert data["config"]["tier_override"] is None
    assert data["config"]["guidance"] == GUIDANCE, (
        f"the guidance is not the decoded text: {data['config']['guidance']!r}"
    )

    # The limits ride under the prelude's names; an unknown key would fail the run.
    prelude = (Path(__file__).resolve().parents[2] / "workflow-lib" / "prelude.js").read_text("utf-8")
    match = __import__("re").search(r"const LIMIT_KEYS = \[([^]]*)\]", prelude)
    assert match, "the prelude's LIMIT_KEYS was not found"
    limit_keys = set(__import__("re").findall(r"'([^']+)'", match.group(1)))
    assert limit_keys, "the prelude's LIMIT_KEYS parsed empty"
    assert set(data["limits"]) <= limit_keys, data["limits"]


def test_s2_plan_schedule_answers_the_measures_of_the_review(tmp_path) -> None:
    """The relay's answer carries what 3.5's ``measure()`` reads: ``sha``,
    ``metrics.waves`` over the gate's own items, and ``metrics.estimate``; a
    failing plan carries ``failures``; and ``gate plan --story`` in the run
    passes admitting no ``unit`` (D10)."""
    import io

    from tests.unit._repo import set_keys
    from vsdd.cli import dispatch
    from vsdd.gates import gate_plan
    from vsdd.state.locks import run_begin

    root = gp.project(tmp_path)
    set_keys(root, "limits", stories_per_wave_run=1)
    gp.write_story(root, "S-1.02", gp.story_md("S-1.02", contracts=[]))
    from tests.unit.test_gate_plan_schedule import _covering_scenario, _work

    _covering_scenario(root)
    record = run_begin(root, scope="plan", workflow="plan", subject="",
                       session=gp.SESSION, cycle="c-1")
    begun = record["run"]
    run = str(begun["id"] if isinstance(begun, dict) else begun)

    def schedule_json() -> dict:
        out, err = io.StringIO(), io.StringIO()
        code = dispatch.main(["-C", str(root), "plan", "schedule", "--run", run,
                              "--wait", "0", "--json"],
                             stdout=out, stderr=err, stdin_tty=True,
                             environ={"HOME": str(Path(root).parent),
                                      "VSDD_CALLER": spp.caller_key(root)})
        return code, json.loads(out.getvalue())

    # --wait 0 is pending at once; the work in process is the job's answer,
    # what the relay returns when the command re-attaches (commands/gate-plan.md 3.4).
    code, answer = schedule_json()
    assert code == 0 and answer.get("state") == "pending", answer

    output = _work(root, run)
    assert output["ok"] is True and output["passed"] is True, output["failures"]
    assert isinstance(output["sha"], str) and output["sha"], output
    waves = output["metrics"]["waves"]
    assert isinstance(waves, dict) and waves, output["metrics"]
    named = sorted({story for members in waves.values() for story in members})
    assert named == sorted(gate_plan.items(root, "plan", "")), (
        f"the waves' ids are not the gate's items: {named}"
    )
    assert all(
        " " not in story and "/" not in story
        for story in named
    ), "a story id survives the prelude's safe()"
    estimate = output["metrics"]["estimate"]
    assert isinstance(estimate.get("agents"), int), estimate
    assert "waves" in estimate and "stories" in estimate, estimate

    # A plan the gate refuses: the same answer carries the failures.
    gp.write_story(root, "S-1.03", gp.story_md("S-1.03", points=99,
                                               contracts=[gp.CONTRACT]))
    failing = _work(root, run)
    assert failing["passed"] is False
    assert isinstance(failing["failures"], list) and failing["failures"]

    # gate plan --story in the plan run: judged, and it admits no unit (D10).
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(root), "gate", "plan", "--story", "S-1.01",
                          "--run", run, "--json"],
                         stdout=out, stderr=err, stdin_tty=True,
                         environ={"HOME": str(Path(root).parent),
                                  "VSDD_CALLER": spp.caller_key(root)})
    story_answer = json.loads(out.getvalue())
    assert code == 0, (story_answer, err.getvalue())
    assert story_answer["passed"] is True, story_answer["failures"]
    assert not story_answer.get("unit"), story_answer.get("unit")


def test_s3_dumped_records_store_under_steps_plan(tmp_path) -> None:
    """The dumped ``clean`` records through the real ``store_step`` lie under
    ``steps/plan/_/``, and ``step_read`` finds the outline at the prelude's
    spike key ``plan//outline.1``."""
    import subprocess

    from vsdd.state import runs, steps

    dumped = json.loads(
        subprocess.run(
            ["node", "tests/workflows/plan_scenario.mjs", "dump", "clean"],
            cwd=Path(__file__).resolve().parents[2],
            capture_output=True, text=True, timeout=300,
        ).stdout
    )

    # A live run for the records to sit under: the real survey opens one.
    root = spp.make(tmp_path)
    spp.approve_spec(root, CYCLE)
    from tests.unit._repo import set_keys

    set_keys(root, "commands", test="", test_report="")
    key = spp.caller_key(root)
    code, out, err = spp.vsdd(root, "survey", "plan", "--json", key=key, tmp=tmp_path)
    assert code == 0, (out, err)
    run_id = json.loads(out)["run_id"]

    stored = 0
    stored_records = []
    for n, call in enumerate(dumped["calls"]):
        result = dict(call["result"])
        result["step"] = dict(result["step"], run=run_id, workflow="plan")
        steps.store_step(root, result, call["agent_type"],
                         result.get("head", ""), agent_id=f"ag-{n}")
        stored += 1
        stored_records.append(result)
    assert stored >= 3, "the clean run made too few step records"
    assert any(
        record["step"]["name"] == "review-adversary-l1-p1" for record in stored_records
    ), "the review step record is missing"

    subject_dir = steps.steps_dir(root, run_id) / "plan" / "_"
    assert subject_dir.is_dir(), "the records do not lie under steps/plan/_/"
    outline = steps.step_read(root, run_id, "plan//outline.1")
    assert outline is not None, "step_read does not find the outline"
    assert outline["step"]["name"] == "outline"
    assert outline["step"]["workflow"] == "plan"
    assert outline["step"]["subject"] == ""
    assert outline["step"]["method"] == "decompose"
    assert runs.run_read(root, run_id) is not None


def test_s4_gate_plan_answers_the_readiness_lacks(tmp_path) -> None:
    """The readiness relay's command, in a real plan run: ``vsdd gate plan
    --json`` answers ``metrics.lacks`` in a cycle with no story (the plan's
    open question 2, answered by the gate as built), so the outline and the
    write stage are handed the readiness chores."""
    root = spp.make(tmp_path)
    spp.approve_spec(root, CYCLE)
    code, out, err = spp.vsdd(root, "gate", "plan", "--json",
                              key=spp.caller_key(root), tmp=tmp_path)
    assert code in (0, 1), (out, err)  # 1 when the plan does not pass yet
    data = json.loads(out)
    metrics = data.get("metrics")
    assert isinstance(metrics, dict), data
    lacks = metrics.get("lacks")
    assert isinstance(lacks, list), metrics
    assert all(isinstance(one, str) for one in lacks), lacks


def _dump(name: str) -> dict:
    """One scenario dump of the shipped plan.js: the records and items the
    cross test (tests/cross/test_survey_build__wf_plan.py) reads."""
    import subprocess

    proc = subprocess.run(
        ["node", "tests/workflows/plan_scenario.mjs", "dump", name],
        cwd=Path(__file__).resolve().parents[2],
        capture_output=True, text=True, timeout=300,
    )
    assert proc.returncode == 0, f"dump {name} failed:\n{proc.stdout}\n{proc.stderr}"
    return json.loads(proc.stdout)


def dumped_plan_run(tmp_path, name: str = "clean") -> dict:
    """The plan run the cross test's promise assertions read (WR-wf-plan-3):
    the seam s2 project with the approved specification its builder wrote, a
    real ``vsdd survey plan`` opening the run, the dumped scenario's step
    records stored under it through the real ``store_step``, the real plan
    schedule measuring a pass, and the real checkpoint asked.

    Runs on every tree, with or without ``survey-build``: which word the
    checkpoint answers, and what the next survey counts as done, is promise
    RS P9, and is asserted only in the cross test. Returns a dict with
    ``root``, ``run_id``, ``cycle``, ``schedule`` (the passing answer of the
    schedule's work done in process; the real job's own answer is collected
    by the helper's wait and not kept) and ``checkpoint`` (the close's typed
    answer)."""
    import io
    import time

    from tests.unit._repo import set_keys
    from tests.unit.test_gate_plan_schedule import _covering_scenario, _work
    from vsdd.cli import dispatch
    from vsdd.state import steps

    root = gp.project(tmp_path)
    set_keys(root, "limits", stories_per_wave_run=1)
    gp.write_story(root, "S-1.02", gp.story_md("S-1.02", contracts=[]))
    # The plan gate of this stack asks the readiness chore of the standing
    # epic: kind chore, impl_method toolchain, in E-0 (gate_plan's P-READY;
    # the arrangement hunk named to wf-plan by widen-survey-build-r3-C1-6).
    chore = gp.story_md("S-0.01", kind="chore", contracts=[]).replace(
        "kind: chore", "kind: chore\nimpl_method: toolchain")
    gp.write_story(root, "S-0.01", chore)
    _covering_scenario(root)

    code, out, err = spp.vsdd(root, "survey", "plan", "--json",
                              key=spp.caller_key(root), tmp=tmp_path)
    assert code == 0, (out, err)
    answer = json.loads(out)
    assert answer["ok"] is True, answer
    run_id = answer["run_id"]
    cycle = answer["cycle"]

    dumped = _dump(name)
    for n, call in enumerate(dumped["calls"]):
        result = call["result"]
        if not (result.get("step") or {}).get("run"):
            continue
        record = dict(result)
        record["step"] = dict(record["step"], run=run_id, workflow="plan")
        steps.store_step(root, record, call["agent_type"],
                         result.get("head", ""), agent_id=f"ag-{n}")

    out_io, err_io = io.StringIO(), io.StringIO()
    scheduled = dispatch.main(
        ["-C", str(root), "plan", "schedule", "--run", run_id, "--wait", "0",
         "--json"],
        stdout=out_io, stderr=err_io, stdin_tty=True,
        # A run command: its call carries a fresh shipped marker (the
        # origin gate, ORDER 1.2's rule 2), minted per subprocess call.
        environ={"HOME": str(tmp_path), "VSDD_CALLER": spp.caller_key(root)},
    )
    assert scheduled == 0, (out_io.getvalue(), err_io.getvalue())
    # The call above started the real detached schedule worker, which writes
    # this project's store under the store's lock. The helper waits for the
    # job it started before it goes on: the same command typed again
    # re-attaches, with a bounded wait, until its answer is no longer
    # pending, so that no second process writes the store while the
    # checkpoint measures (ORCH-2238: the plan gate's evidence write waits
    # two seconds for that lock; a worker that held it longer left the clean
    # run open on a hosted leg of check/21). The bound as it is: the deadline
    # of 120 seconds is read before each call and a call waits at most 20, so
    # the helper gives up after 120 seconds and at most one call of 20 more.
    # The job's own answer is collected by these calls and not kept.
    job = json.loads(out_io.getvalue())
    job_deadline = time.monotonic() + 120
    while job.get("state") == "pending":
        assert time.monotonic() < job_deadline, (
            "the schedule job the helper started is still pending after "
            f"120 s; its last answer: {job}")
        again_out, again_err = io.StringIO(), io.StringIO()
        dispatch.main(
            ["-C", str(root), "plan", "schedule", "--run", run_id, "--wait",
             "20", "--json"],
            stdout=again_out, stderr=again_err, stdin_tty=True,
            # Each call of a run command carries a marker of its own.
            environ={"HOME": str(tmp_path), "VSDD_CALLER": spp.caller_key(root)},
        )
        assert again_out.getvalue().lstrip().startswith("{"), (
            again_out.getvalue(), again_err.getvalue())
        job = json.loads(again_out.getvalue())
    schedule = _work(root, run_id)

    # The stored review pass covered the dumped run's items; the readiness
    # chore the plan gate of this stack asks is an item the review never
    # saw, so the person waives its coverage key on `finding.plan` — the
    # decision the checkpoint would otherwise open (the arrangement hunk
    # named to wf-plan by widen-survey-build-r3-C1-6, with the waivers of
    # WR-wf-ingest-C2-3).
    from vsdd.state.decisions import decision_open, settle_decision

    decision_open(root, cycle=cycle, kind="finding", subject="plan",
                  packet="# the plan review's coverage of the readiness chore")
    settle_decision(root, f"finding.plan@{cycle}", "waive",
                    [("key", "coverage::S-0.01")],
                    "the readiness chore postdates the review", "sess-x")

    out_io, err_io = io.StringIO(), io.StringIO()
    closed = dispatch.main(
        ["-C", str(root), "checkpoint", "plan", "--run", run_id, "--json"],
        stdout=out_io, stderr=err_io, stdin_tty=True,
        # A run command: its call carries a fresh shipped marker (the
        # origin gate, ORDER 1.2's rule 2), minted per subprocess call.
        environ={"HOME": str(tmp_path), "VSDD_CALLER": spp.caller_key(root)},
    )
    # 0 when the dump's verdict closes (the clean run); 1 when it holds at
    # the cap — the close held loudly, the hold naming finding.plan, which
    # the person settles (the arrangement hunk named to wf-plan by
    # widen-survey-build-r3-C1-6).
    assert closed in (0, 1), (out_io.getvalue(), err_io.getvalue())
    checkpoint = json.loads(out_io.getvalue())
    # A busy store is the store's own refusal and no answer about the plan.
    # This guard reads ONE word, ``StoreBusy``: the busy answer of the plan
    # gate's evidence write, which then reads as itself here with the
    # checkpoint's error (ORCH-2238). Three other busy-store answers of a
    # checkpoint carry no such word and are NOT read by it; each ends
    # ``: flush.lock is held by another process``: the review verdict not
    # stored in the closure, the push answer not stored in the run record,
    # the standing cycle not pruned. Behind the wait above none of them
    # arises from the helper's own job (the guard's widening: ORCH-2244).
    assert "StoreBusy" not in str(checkpoint.get("error") or ""), checkpoint
    return {"root": root, "run_id": run_id, "cycle": cycle,
            "schedule": schedule, "checkpoint": checkpoint}


def test_s5_dumped_run_schedules_to_a_pass_and_the_checkpoint_answers(tmp_path) -> None:
    """The run x2's promise assertions read, on any tree (WR-wf-plan-3): the
    real plan schedule measures a pass over the stored records, and the
    checkpoint answers, typed."""
    pieces = dumped_plan_run(tmp_path)
    schedule = pieces["schedule"]
    assert schedule["ok"] is True and schedule["passed"] is True, schedule["failures"]
    answer = pieces["checkpoint"]
    assert answer["ok"] is True, answer
    assert answer["status"] in ("", "done", "partial", "needs_human",
                                "blocked", "failed"), answer
    assert isinstance(answer["decisions"], list), answer
