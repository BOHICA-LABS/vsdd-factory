"""P24 cross test (plan widen/wave-2/gate-plan.md 4): ``gatelib.base_cases``
keeps ``evidence_dir(root, "_base")/<base12>.xml`` only when the command
wrote a report, and the schedule's baseline check judges the suite by
exactly that kept file. With the baseline unit on the stack the real
``base_cases`` runs both ways — a command that writes a report and one that
does not (WR-gate-plan-19)."""

import subprocess
import time
from pathlib import Path

import pytest

from tests.unit import gate_plan_project as gp
from tests.unit.story_ready import write_caller
from vsdd.gates import gatelib
from vsdd.state.gate_evidence import evidence_dir


def _job_context(root, config):
    from vsdd.gates import schedule
    from vsdd.gates.jobs import JobContext

    job = schedule.job_spec(cycle="c-1", plan_digest=_plan_sha(root),
                            run="r-x", sha=_plan_sha(root))
    return JobContext(Path(root), key="x", args=dict(job.args), config=config,
                      log=Path(root) / ".factory" / "local" / "tmp" / "x.log",
                      deadline=time.monotonic() + 60, guard={})


def _plan_sha(root):
    from vsdd.gates.gate_plan import plan_sha

    return plan_sha(root, "c-1")


def test_base_cases_keeps_the_report_it_measured(tmp_path):
    """P24: the promise's name exists on ``gatelib``; when it is on the
    stack, a command that writes the report leaves the kept file, and a
    command that writes none leaves none — the schedule then answers
    ``passing`` and ``no_report`` by exactly that file. The ``report_rel``
    the promise names is the path inside the worktree, the one
    ``gatelib.report_relative`` derives from the configured value."""
    if not hasattr(gatelib, "base_cases"):
        pytest.skip("P24 runs when the baseline unit is on the stack")
    root = gp.project(tmp_path / "named")
    from tests.unit._repo import set_keys
    from vsdd.config import load
    from vsdd.state.worktrees import target_head

    writing = "sh -c 'mkdir -p build && echo \"<testsuite/>\" > build/junit.xml'"
    set_keys(root, "commands", test=writing, test_report="junit:build/junit.xml")
    config = load(Path(root) / ".factory" / "factory.toml")
    _branch, head = target_head(root, config)
    kept = evidence_dir(root, "_base") / f"{head[:12]}.xml"
    kept.parent.mkdir(parents=True, exist_ok=True)
    ctx = _job_context(root, config)
    spec = {"base": head, "head": head, "config": config, "story": "plan",
            "worktree": str(root), "cycle": ""}
    outputs: list[str] = []
    gatelib.base_cases(ctx, spec, gatelib.report_relative(config), outputs)
    assert kept.is_file(), "the writing command's report is kept"
    # a command that writes no report keeps nothing: a base whose kept file
    # does not exist yet (the first base's kept report stands — it is what
    # that base measured, and a kept report is reused, never re-judged)
    set_keys(root, "commands", test="true", test_report="junit:build/junit.xml")
    config = load(Path(root) / ".factory" / "factory.toml")
    (root / "note.txt").write_text("the second base\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(root), "-c", "user.name=A",
                    "-c", "user.email=a@example.org", "commit", "-qm", "a second base"],
                   check=True, capture_output=True)
    _branch, second = target_head(root, config)
    assert second != head
    spec["base"] = second
    spec["head"] = second
    spec["config"] = config
    gatelib.base_cases(ctx, spec, gatelib.report_relative(config), outputs)
    assert not (evidence_dir(root, "_base") / f"{second[:12]}.xml").is_file(), \
        "no report written, none kept"


def test_schedule_judges_the_kept_report(tmp_path):
    """The schedule's suite rows agree with the promise: a kept report is
    the suite, an absent one is ``no_report``, never ``passing`` (plan
    gate-plan.md 5.1)."""
    from vsdd.config import load
    from vsdd.gates import schedule
    from vsdd.state.worktrees import target_head

    root = gp.project(tmp_path / "judged")
    config = load(Path(root) / ".factory" / "factory.toml")
    _branch, head = target_head(root, config)
    kept = evidence_dir(root, "_base") / f"{head[:12]}.xml"
    kept.parent.mkdir(parents=True, exist_ok=True)
    kept.write_text(
        "<testsuite tests=\"1\" failures=\"0\"><testcase classname=\"t\" "
        "name=\"one\"/></testsuite>", encoding="utf-8")
    if not hasattr(gatelib, "base_cases"):
        pytest.skip("P24 runs when the baseline unit is on the stack")
    ctx = _job_context(root, config)
    _head, suite = schedule._baseline(root, config, ctx)
    assert suite["suite"] == "passing" and suite["tests"] == 1
    kept.unlink()
    _head, suite = schedule._baseline(root, config, ctx)
    assert suite["suite"] == "no_report"


def test_real_job_stores_the_waves(tmp_path):
    """1.4 row 3 with the baseline unit on the stack
    (widen-gate-plan-r3-C2-2): ``plan schedule --wait 60`` through
    ``dispatch.main`` runs the real job — the worker subprocess measures the
    real ``gatelib.base_cases`` (P24), the suite is ``passing``, and the
    waves are stored in ``units/plan.json``. No stand-in is raised here: the
    unit's own row-3 refusal test skips onto this one."""
    if not hasattr(gatelib, "base_cases"):
        pytest.skip("P24 runs when the baseline unit is on the stack "
                    "(the baseline unit's promise: gatelib.base_cases)")
    import io
    import json

    from tests.unit._repo import set_keys
    from tests.unit.state_fixtures import spec_file
    from vsdd.cli import dispatch
    from vsdd.state.cycles import closure_read
    from vsdd.state.locks import run_begin

    root = gp.project(tmp_path)
    # the writing test command whose report the real base_cases keeps
    writing = "sh -c 'mkdir -p build && echo \"<testsuite/>\" > build/junit.xml'"
    set_keys(root, "commands", test=writing, test_report="junit:build/junit.xml")
    # a holdout scenario citing the cycle's one contract, as the unit's T23
    # raises one
    spec_file(root, ".factory/holdout/HS-001.md",
              "---\nid: HS-001\ntitle: The scenario\nstatus: active\n"
              "contracts: [BC-1.01.001]\ncategory: ui\nmust_pass: true\n---\n\n"
              "## The scenario\nIt holds.\n")
    record = run_begin(root, scope="plan", workflow="plan", subject="",
                       session=gp.SESSION, cycle="c-1")
    begun_run = record["run"]
    run = str(begun_run["id"] if isinstance(begun_run, dict) else begun_run)
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(root), "plan", "schedule", "--run", run,
                          "--wait", "60", "--json"],
                         stdout=out, stderr=err, stdin_tty=True,
                         # A run command: a fresh shipped marker per call
                         # (the origin gate, ORDER 1.2's rule 2).
                         environ={"HOME": str(Path(root).parent),
                                  "VSDD_CALLER": write_caller(root)})
    assert code == 0, err.getvalue()
    answer = json.loads(out.getvalue())
    assert answer["ok"] is True and answer["passed"] is True, answer
    waves = (closure_read(root, "c-1", "plan", "") or {}).get("waves")
    assert waves and "W-01" in waves, waves
    assert answer["metrics"]["baseline"]["suite"] == "passing", answer["metrics"]
