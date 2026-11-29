"""T22 to T25 of ``plan schedule`` (plan widen/wave-2/gate-plan.md 7): the
real job, the layering by hand, the baseline suite rows and the digest
check inside the closure's write."""

import json
import time
from pathlib import Path

import pytest

from tests.unit import gate_plan_project as gp
from vsdd.gates import gate_plan, schedule
from vsdd.gates.jobs import JobContext
from vsdd.gates.planlib import PlanRefused


def _work(root, run: str = "r-1", *, digest: str | None = None,
          install_base_cases: bool = True):
    """The schedule job's work in process, with the baseline suite kept;
    ``install_base_cases=False`` runs without the stand-in, for the test
    that proves the refusal itself (widen-gate-plan-r3-C1-1)."""
    from vsdd.config import load
    from vsdd.state.gate_evidence import evidence_dir
    from vsdd.state.worktrees import target_head

    config = load(Path(root) / ".factory" / "factory.toml")
    job = schedule.job_spec(cycle="c-1", plan_digest=digest or gate_plan.plan_sha(root, "c-1"),
                            run=run, sha=gate_plan.plan_sha(root, "c-1"))
    log = Path(root) / ".factory" / "local" / "tmp" / "sched.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    ctx = JobContext(Path(root), key="sched", args=dict(job.args), config=config,
                     log=log, deadline=time.monotonic() + 60, guard={})

    def base_cases(ctx_, spec, report_rel, outputs):
        _branch, head = target_head(root, config)
        kept = evidence_dir(root, "_base") / f"{head[:12]}.xml"
        kept.parent.mkdir(parents=True, exist_ok=True)
        kept.write_text(
            "<testsuite tests=\"2\" failures=\"0\">"
            "<testcase classname=\"t\" name=\"one\"/>"
            "<testcase classname=\"t\" name=\"two\"/>"
            "</testsuite>", encoding="utf-8")
        return {}

    with gp.surveys_installed("delta"):
        if install_base_cases:
            with gp.base_cases_installed(base_cases):
                return schedule.work(ctx)
        return schedule.work(ctx)


def test_t22_real_job_pending_then_stored(tmp_path):
    """1.4 row 3 through the real job: ``--wait 0`` is pending at once; a
    run whose plan is not there yet is keyed by its digest; the failing
    gate stores no waves (the break does)."""
    from tests.unit._repo import set_keys
    from vsdd.cli import dispatch
    from vsdd.state.cycles import closure_read
    from vsdd.state.locks import run_begin

    root = gp.project(tmp_path)
    set_keys(root, "limits", stories_per_wave_run=1)
    gp.write_story(root, "S-1.02", gp.story_md("S-1.02", contracts=[gp.CONTRACT]))
    record = run_begin(root, scope="plan", workflow="plan", subject="",
                       session=gp.SESSION, cycle="c-1")
    begun_run = record["run"]
    run = str(begun_run["id"] if isinstance(begun_run, dict) else begun_run)
    import io

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(root), "plan", "schedule", "--run", run,
                          "--wait", "0", "--json"],
                         stdout=out, stderr=err, stdin_tty=True,
                         environ={"HOME": str(Path(root).parent)})
    assert code == 0, err.getvalue()
    answer = json.loads(out.getvalue())
    assert answer["ok"] is True and answer.get("state") == "pending", answer
    # the work stores the waves and the baseline; the command's result is the
    # plan gate's with the schedule's metrics
    output = _work(root, run)
    assert output["passed"] is True, output["failures"]
    waves = closure_read(root, "c-1", "plan", "")["waves"]
    assert waves and "W-01" in waves
    assert output["metrics"]["baseline"]["suite"] == "passing"
    assert output["metrics"]["scenarios"]["W-01"] >= 0


def test_t22_failing_gate_stores_nothing(tmp_path):
    """The gate fails: no waves stored, a failing record, exit 1."""
    from vsdd.state.cycles import closure_read

    root = gp.project(tmp_path)
    gp.write_story(root, "S-1.02", gp.story_md("S-1.02", points=99,
                                               contracts=[gp.CONTRACT]))
    output = _work(root)
    assert output["passed"] is False
    assert not ((closure_read(root, "c-1", "plan", "") or {}).get("waves"))
    from vsdd.state.gate_evidence import evidence_read

    record = evidence_read(root, "plan", "plan", output["sha"])
    assert record is not None and record["passed"] is False


def test_t22_real_job_names_the_base_cases_refusal(tmp_path):
    """Row 3 through the real job at this base (WR-gate-plan-17): the worker
    answers the base_cases refusal by name until the baseline unit is
    stacked, and stores no waves. The job runs in a subprocess worker
    (jobs._spawn_worker) that no stand-in reaches, so it holds only while
    ``gatelib.base_cases`` is truly absent; the refusal itself is proved on
    any tree by the in-process test beside this one."""
    if gp.provider("vsdd.gates.gatelib.base_cases"):
        pytest.skip("P24 is on the stack: "
                    "tests/cross/test_baseline__gate_plan.py::"
                    "test_real_job_stores_the_waves measures the real job")
    import io
    import json

    from vsdd.cli import dispatch
    from vsdd.state.cycles import closure_read
    from vsdd.state.locks import run_begin

    root = gp.project(tmp_path)
    record = run_begin(root, scope="plan", workflow="plan", subject="",
                       session=gp.SESSION, cycle="c-1")
    begun_run = record["run"]
    run = str(begun_run["id"] if isinstance(begun_run, dict) else begun_run)
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(root), "plan", "schedule", "--run", run,
                          "--wait", "60", "--json"],
                         stdout=out, stderr=err, stdin_tty=True,
                         environ={"HOME": str(Path(root).parent)})
    assert code == 1, err.getvalue()
    answer = json.loads(out.getvalue())
    assert answer["ok"] is False
    assert "base_cases is not built yet" in answer["error"], answer
    assert not ((closure_read(root, "c-1", "plan", "") or {}).get("waves"))


def test_t22_base_cases_refusal_in_process(tmp_path, monkeypatch):
    """Row 3 in process, on any tree (widen-gate-plan-r3-C1-1): with
    ``gatelib.base_cases`` made absent by ``make_absent``
    (widen-gate-plan-r3-C2-1), the schedule's work refuses before the gate,
    by name, and stores no waves. Without the made-absent name the test
    stands only on a stack below baseline."""
    from vsdd.state.cycles import closure_read

    root = gp.project(tmp_path)
    gp.make_absent(monkeypatch, "vsdd.gates.gatelib.base_cases")
    with pytest.raises(PlanRefused) as risen:
        _work(root, install_base_cases=False)
    assert risen.value.code == "no_base_cases", risen.value.message
    assert "gatelib.base_cases is not built yet" in risen.value.message
    assert not ((closure_read(root, "c-1", "plan", "") or {}).get("waves"))


def test_t24_baseline_suite_rows(tmp_path):
    """T24: no test command is suite ``none``; a command that writes no
    report is ``no_report``, never ``passing``; a real command with a report
    is passing; D5's estimate: three feature stories in two waves are 30."""
    from tests.unit._repo import set_keys
    from vsdd.config import load
    from vsdd.state.gate_evidence import evidence_dir
    from vsdd.state.worktrees import target_head

    root = gp.project(tmp_path)
    set_keys(root, "commands", test="true", test_report="junit:build/junit.xml")
    output = _work(root)
    assert output["metrics"]["baseline"]["suite"] == "passing"
    assert output["metrics"]["baseline"]["tests"] == 2
    # no test command: none
    set_keys(root, "commands", test="", test_report="")
    for kept in evidence_dir(root, "_base").glob("*.xml"):
        kept.unlink()
    config = load(Path(root) / ".factory" / "factory.toml")
    _branch, head = target_head(root, config)

    with gp.base_cases_installed(lambda *a, **k: (_ for _ in ()).throw(
            AssertionError("not called without a test command"))):
        measured_head, measured = _baseline(root, config)
    assert measured["suite"] == "none"
    # a command that writes no report: no_report, never passing
    config = load(Path(root) / ".factory" / "factory.toml")
    set_keys(root, "commands", test="true", test_report="junit:build/junit.xml")
    config = load(Path(root) / ".factory" / "factory.toml")
    _branch, head = target_head(root, config)
    kept = evidence_dir(root, "_base") / f"{head[:12]}.xml"
    if kept.exists():
        kept.unlink()
    measured_head, measured = _baseline(root, config)
    assert measured["suite"] == "no_report", measured
    # D5: three feature stories in two waves are 30 agents
    rows = {f"S-{n}": {"tests_stage": True, "demo": False}
            for n in range(1, 4)}
    estimate = schedule.estimate(rows, {"W-01": ["S-1"], "W-02": ["S-2", "S-3"]},
                                 config)
    assert estimate == {"stories": 3, "waves": 2, "agents": 30}, estimate


def _baseline(root, config):
    """The baseline rows with the test command configured; a missing kept
    report is ``no_report`` (the stub ``base_cases`` writes none)."""
    ctx = _context(root, config)
    with gp.base_cases_installed(lambda *a, **k: {}):
        return schedule._baseline(root, config, ctx)


def _context(root, config):
    log = Path(root) / ".factory" / "local" / "tmp" / "b.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    return JobContext(Path(root), key="b", args={"cycle": "c-1"}, config=config,
                      log=log, deadline=time.monotonic() + 60, guard={})


def test_t24_no_report_from_base_cases_names_the_lack(tmp_path):
    """T24 (WR-gate-plan-9): a test command with a ``junit:`` report path
    and the tests at the head, whose ``base_cases`` writes no report, is
    suite ``no_report`` — the plan gate's P-READY names the harness lack
    through the job (the break measures with no suite at all, and the lack
    is never named)."""
    from tests.unit._repo import set_keys
    from vsdd.config import load
    from vsdd.gates.jobs import JobContext

    root = gp.project(tmp_path)
    set_keys(root, "commands", test="true", test_report="junit:build/junit.xml")
    config = load(Path(root) / ".factory" / "factory.toml")
    job = schedule.job_spec(cycle="c-1", plan_digest=gate_plan.plan_sha(root, "c-1"),
                            run="r-1", sha=gate_plan.plan_sha(root, "c-1"))
    log = Path(root) / ".factory" / "local" / "tmp" / "nr.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    ctx = JobContext(Path(root), key="nr", args=dict(job.args), config=config,
                     log=log, deadline=time.monotonic() + 60, guard={})

    def base_cases_without_report(ctx_, spec, report_rel, outputs):
        return {}  # the command runs, but no report is written

    with gp.surveys_installed("delta"), gp.base_cases_installed(base_cases_without_report):
        output = schedule.work(ctx)
    assert output["passed"] is False
    assert any("the project lacks harness" in one for one in output["failures"]), \
        output["failures"]
    # the suite the command measured: it ran and kept no report
    from vsdd.state.gate_evidence import evidence_dir

    for kept in evidence_dir(root, "_base").glob("*.xml"):
        kept.unlink()
    _head, measured = _baseline(root, config)
    assert measured["suite"] == "no_report", measured


def test_t25_break_edit_between_outside_check_and_write(tmp_path, monkeypatch):
    """T25's break: the digest is checked inside the closure's write — a plan
    edited after the job key was computed but before the write is caught
    (the break, which checks outside the lock, stores stale waves)."""
    from vsdd.state import cycles as cycles_mod
    from vsdd.state.cycles import closure_read
    from vsdd.state.gate_evidence import evidence_dir
    from vsdd.state.worktrees import target_head

    root = gp.project(tmp_path)
    gp.write_story(root, "S-1.02", gp.story_md("S-1.02", contracts=[gp.CONTRACT]))
    config = _config(root)
    job = schedule.job_spec(cycle="c-1", plan_digest=gate_plan.plan_sha(root, "c-1"),
                            run="r-1", sha=gate_plan.plan_sha(root, "c-1"))
    log = Path(root) / ".factory" / "local" / "tmp" / "s3.log"
    ctx = JobContext(Path(root), key="s3", args=dict(job.args), config=config,
                     log=log, deadline=time.monotonic() + 60, guard={})

    def base_cases(ctx_, spec, report_rel, outputs):
        _branch, head = target_head(root, config)
        kept = evidence_dir(root, "_base") / f"{head[:12]}.xml"
        kept.parent.mkdir(parents=True, exist_ok=True)
        kept.write_text(
            "<testsuite tests=\"1\" failures=\"0\">"
            "<testcase classname=\"t\" name=\"one\"/></testsuite>",
            encoding="utf-8")
        return {}

    story_file = Path(root) / ".factory" / "stories" / "E-1" / "S-1.02.md"
    real_update = cycles_mod.closure_update

    def sneaky(project, cycle, kind, subject, mutate):
        # the plan changes in the gap between the job key and the write
        story_file.write_text(story_file.read_text(encoding="utf-8")
                              + "\nA late edit under the acceptance criteria.\n",
                              encoding="utf-8")
        return real_update(project, cycle, kind, subject, mutate)

    monkeypatch.setattr(cycles_mod, "closure_update", sneaky)
    with pytest.raises(PlanRefused) as excinfo:
        with gp.surveys_installed("delta"), gp.base_cases_installed(base_cases):
            schedule.work(ctx)
    assert "changed during scheduling" in str(excinfo.value)
    assert not (closure_read(root, "c-1", "plan", "") or {}).get("waves")


def test_t24_break_no_report_path_calls_no_base_cases(tmp_path):
    """T24: a test command with no ``junit:`` report path measures
    ``no_report`` without calling the baseline runner, and the schedule's
    gate answers the harness lack for the measured ``no_report`` suite
    (WR-gate-plan-9)."""
    from tests.unit._repo import set_keys
    from vsdd.config import load
    from vsdd.state.gate_evidence import evidence_dir

    root = gp.project(tmp_path)
    set_keys(root, "commands", test="true", test_report="")
    config = load(Path(root) / ".factory" / "factory.toml")
    for kept in evidence_dir(root, "_base").glob("*.xml"):
        kept.unlink()
    with gp.base_cases_installed(lambda *a, **k: (_ for _ in ()).throw(
            AssertionError("not called without a report path"))):
        head, measured = schedule._baseline(root, config, ctx=None)
    assert measured["suite"] == "no_report", measured

    # through the job: the measured no_report suite is the harness lack
    output = _work(root)
    assert output["passed"] is False
    assert any("the project lacks harness" in one for one in output["failures"]), \
        output["failures"]
    assert not ((gp_plan_closure(root) or {}).get("waves"))


def gp_plan_closure(root):
    from vsdd.state.cycles import closure_read

    return closure_read(root, "c-1", "plan", "")


def test_t22_failing_baseline_stores_no_waves(tmp_path):
    """T22: the baseline is measured before the waves are stored — a baseline
    that fails fails the job, and no waves are written (WR-gate-plan-9)."""
    from vsdd.state.cycles import closure_read

    root = gp.project(tmp_path)
    log = Path(root) / ".factory" / "local" / "tmp" / "sb.log"
    config = _config(root)
    job = schedule.job_spec(cycle="c-1", plan_digest=gate_plan.plan_sha(root, "c-1"),
                            run="r-1", sha=gate_plan.plan_sha(root, "c-1"))
    ctx = JobContext(Path(root), key="sb", args=dict(job.args), config=config,
                     log=log, deadline=time.monotonic() + 60, guard={})
    with gp.surveys_installed("delta"), gp.base_cases_installed(
            lambda *a, **k: (_ for _ in ()).throw(RuntimeError("the suite died"))):
        with pytest.raises(PlanRefused) as excinfo:
            schedule.work(ctx)
    assert "the baseline suite could not be measured" in str(excinfo.value)
    assert not (closure_read(root, "c-1", "plan", "") or {}).get("waves")


def test_t25_plan_edited_under_the_job(tmp_path):
    """T25: the plan edited while the job runs is named inside the closure's
    write and nothing is stored; a worker killed after the waves rewrites
    the same bytes. The break checks the digest outside the lock."""
    from vsdd.state.cycles import closure_read
    from vsdd.state.gate_evidence import evidence_dir
    from vsdd.state.worktrees import target_head

    root = gp.project(tmp_path)
    gp.write_story(root, "S-1.02", gp.story_md("S-1.02", contracts=[gp.CONTRACT]))
    stale = schedule.job_spec(cycle="c-1", plan_digest="0" * 16, run="r-1",
                              sha="0" * 16)
    log = Path(root) / ".factory" / "local" / "tmp" / "s2.log"
    config = _config(root)
    ctx = JobContext(Path(root), key="s2", args=dict(stale.args), config=config,
                     log=log, deadline=time.monotonic() + 60, guard={})

    def base_cases(ctx_, spec, report_rel, outputs):
        # the baseline writes the kept report, so the gate itself passes and
        # the refusal comes from the digest check under the write (5.2)
        _branch, head = target_head(root, config)
        kept = evidence_dir(root, "_base") / f"{head[:12]}.xml"
        kept.parent.mkdir(parents=True, exist_ok=True)
        kept.write_text(
            "<testsuite tests=\"1\" failures=\"0\">"
            "<testcase classname=\"t\" name=\"one\"/></testsuite>",
            encoding="utf-8")
        return {}

    with gp.surveys_installed("delta"), gp.base_cases_installed(base_cases):
        with pytest.raises(PlanRefused) as excinfo:
            schedule.work(ctx)
    assert "changed during scheduling" in str(excinfo.value)
    assert not (closure_read(root, "c-1", "plan", "") or {}).get("waves")
    # a worker killed after the waves: the next call rewrites the same bytes
    _work(root, "r-2")
    first = json.dumps(closure_read(root, "c-1", "plan", ""), sort_keys=True)
    _work(root, "r-2")
    assert json.dumps(closure_read(root, "c-1", "plan", ""), sort_keys=True) == first


def test_t23_delivered_dependency_layers(tmp_path):
    """T23's rows (WR-gate-plan-4): a dependency delivered in an earlier
    cycle is done and the story naming it is placed; a dependency admitted
    by another run and not yet delivered leaves the dependent unplaceable —
    ``layer_now`` raises naming it, and the schedule job fails naming it
    (the break passes ``done=set()``)."""
    from vsdd.state.cycles import closure_update

    # delivered in an earlier cycle
    from tests.unit.state_fixtures import open_cycle

    root = gp.project(tmp_path)
    open_cycle(root, "c-0")
    gp.write_story(root, "S-1.09", gp.story_md("S-1.09", cycle="c-0"))

    def deliver(record: dict) -> None:
        record.setdefault("delivery", {})["merged_sha"] = "0" * 40

    closure_update(root, "c-0", "story", "S-1.09", deliver)
    gp.write_story(root, "S-1.02", gp.story_md(
        "S-1.02", depends_on=["S-1.09"], contracts=[gp.CONTRACT]))
    layout = schedule.layer_now(root, "c-1")
    placed = [sid for ids in layout.values() for sid in ids]
    assert "S-1.02" in placed, layout

    # admitted by another run, not delivered: the dependent cannot layer
    from tests.unit._repo import set_keys
    from tests.unit.state_fixtures import spec_file as spec_file_in

    root = gp.project(tmp_path / "other")
    set_keys(root, "limits", stories_per_wave_run=24)
    # W-01's stories cite no contract, so only the dependent's wave needs a
    # scenario: the job's gate fails on the layering alone (P-SCEN silent),
    # and the work's layer_now is what refuses
    gp.write_story(root, "S-1.01", gp.story_md("S-1.01", contracts=[]))
    gp.write_story(root, "S-1.09", gp.story_md("S-1.09", contracts=[]))
    gp.write_story(root, "S-1.02", gp.story_md(
        "S-1.02", depends_on=["S-1.09"], contracts=[gp.CONTRACT]))
    spec_file_in(root, ".factory/holdout/HS-001.md",
                 "---\nid: HS-001\ntitle: The scenario\nstatus: active\n"
                 "contracts: [BC-1.01.001]\ncategory: ui\nmust_pass: true\n---\n\n"
                 "## The scenario\nIt holds.\n")
    output = _work(root)
    assert output["passed"] is True, output["failures"]
    closure_update(root, "c-1", "story", "S-1.09",
                   lambda record: record.update(admitted_by="r-other"))
    with pytest.raises(ValueError) as excinfo:
        schedule.layer_now(root, "c-1")
    assert "S-1.02" in str(excinfo.value)
    # the plan gate names the dependent; the job's work cannot layer — the
    # refusal the job layer turns into the job's failure
    passed, _findings, failures, _metrics = gate_plan.evaluate(root, "c-1")
    assert passed is False
    assert any("S-1.02" in one for one in failures), failures
    with pytest.raises(ValueError) as job_excinfo:
        _work(root)
    assert "S-1.02" in str(job_excinfo.value)


def test_t23_fixed_wave_is_copied_as_stored(tmp_path):
    """5.3: a wave with a closure record is copied as stored, whatever the
    layering would do (WR-gate-plan-17; the break drops the fixed waves)."""
    from tests.unit._repo import set_keys
    from vsdd.state.cycles import closure_read, closure_update

    root = gp.project(tmp_path)
    set_keys(root, "limits", stories_per_wave_run=1)
    gp.write_story(root, "S-1.02", gp.story_md("S-1.02", contracts=[gp.CONTRACT]))
    output = _work(root)
    assert output["passed"] is True, output["failures"]
    stored = closure_read(root, "c-1", "plan", "")["waves"]
    # fix W-01 with a closure record
    closure_update(root, "c-1", "wave", "W-01", lambda record: None)
    # a priority change that would reorder the unfixed layout
    gp.write_story(root, "S-1.01", gp.story_md("S-1.01", priority="P2",
                                               contracts=[gp.CONTRACT]))
    gp.write_story(root, "S-1.02", gp.story_md("S-1.02", priority="P0",
                                               contracts=[gp.CONTRACT]))
    layout = schedule.layer_now(root, "c-1")
    assert layout["W-01"] == stored["W-01"], (layout, stored)
    assert "W-01" in layout


def test_layer_orders_numerically(tmp_path):
    """T23's break sorts the ids as strings and puts S-10 before S-2."""
    # the production rows carry the natural id order in their priority
    # (D11: by priority then id; the break sorts the ids as strings)
    rows = {
        "S-2": {"priority": (0, [1]), "depends_on": [], "kind": "feature",
                "method": "tdd", "done": False},
        "S-10": {"priority": (0, [1]), "depends_on": [], "kind": "feature",
                 "method": "tdd", "done": False},
    }
    waves = schedule.layer(rows, fixed={}, done=set(), limit=24)
    assert waves["W-01"] == ["S-2", "S-10"], waves


def test_p4_move_stories(tmp_path):
    """P4's ``move_stories`` and ``wave_scenarios``: the moved story is in
    the next wave, noted in ``moved``; a story not in the wave is refused
    with nothing written."""
    from vsdd.state.cycles import closure_read
    from vsdd.state.store import StoreRefused

    root = gp.project(tmp_path)
    set_limits(root, 1)
    gp.write_story(root, "S-1.02", gp.story_md("S-1.02", contracts=[gp.CONTRACT]))
    _work(root)
    moved = schedule.move_stories(root, "c-1", "W-01", ["S-1.01"])
    assert moved == "W-02"
    closure = closure_read(root, "c-1", "plan", "")
    assert "S-1.01" in closure["waves"]["W-02"]
    assert closure["moved"]["S-1.01"] == "W-02"
    with pytest.raises(StoreRefused):
        schedule.move_stories(root, "c-1", "W-01", ["S-9.99"])
    schedule.move_stories(root, "c-1", "W-02", ["S-1.02"])
    # the moved places keep the layering current (T13's second row)
    result = gate_plan.measure(root, "", "")
    assert result["metrics"]["scheduled"] is True, result["failures"]


def _config(root):
    from vsdd.config import load

    return load(Path(root) / ".factory" / "factory.toml")


def set_limits(root, limit: int) -> None:
    from tests.unit._repo import set_keys

    set_keys(root, "limits", stories_per_wave_run=limit)
