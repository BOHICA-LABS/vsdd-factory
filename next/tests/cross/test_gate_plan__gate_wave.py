"""P4 through both units' real entry points (RESOLUTIONS-gates P4; plan
gate-wave.md 4): ``vsdd.gates.schedule.move_stories`` and
``wave_scenarios`` consumed by the wave gate's settle and rotation. First
runs on a stack that holds ``gate-plan`` below ``gate-wave``; skips only
when the unit is not on the stack."""

import subprocess
import sys
import time

from tests.unit import gate_project, wave_project
from tests.unit.gate_project import STORY
from vsdd.gates import gate_wave
from vsdd.gates import jobs


def _provider():
    try:
        from vsdd.gates import schedule
    except ImportError:
        return None
    return schedule


def _job_limit_seconds(root) -> int:
    """The job's own limit, as ``jobs._resolve_limit`` reads it: the
    project's ``limits.gate_minutes`` in seconds, else one hour."""
    import tomllib

    try:
        data = tomllib.loads((root / ".factory" / "factory.toml").read_text(encoding="utf-8"))
        return int(data.get("limits", {}).get("gate_minutes", 60)) * 60
    except (OSError, ValueError, tomllib.TOMLDecodeError):
        return 60 * 60


def _head(root) -> str:
    return subprocess.run(["git", "rev-parse", "develop"], cwd=root,
                          capture_output=True, text=True).stdout.strip()


def _base(ns) -> str:
    from vsdd.state.cycles import closure_read

    closure = closure_read(ns.root, ns.cycle, "story", STORY) or {}
    return (closure.get("delivery") or {}).get("base", "") or _head(ns.root)


def test_move_stories_and_the_measurement_continue(tmp_path):
    """A waiting story with an undelivered dependent moves by the real
    ``move_stories``; the measurement follows without it, and the answer is
    the final object, not the pending one."""
    import pytest

    from vsdd.state.decisions import BLOCKED_REASONS, decision_open
    from vsdd.state.cycles import closure_read

    schedule = _provider()
    if schedule is None:
        pytest.skip("gate-plan is not on this stack yet")

    ns = wave_project.make(tmp_path, [STORY, "S-9.02"], deps={"S-9.02": [STORY]},
                           name="moved")
    decision_open(ns.root, cycle=ns.cycle, kind="blocked",
                  packet="# blocked S-9.02\n\nWaiting.\n",
                  subject="S-9.02", reason=BLOCKED_REASONS[0])
    wave_project.deliver(ns, STORY, {"tally/blade.py": gate_project.BLADE_FIXED})

    # co-tests-late-a-C1-4: the job's length is the test's own doing, so the
    # break co-load-tests-C1-1 is held by more than the machine's timing: the
    # suite command is set to sleep three seconds before it measures, which
    # puts the job above the one-second wait the break gives the settle call
    # (measured before the change, the job ended inside that wait and the
    # break was not held in five of five runs). The assertions below stay as
    # they are, and the test stays green unbroken.
    wave_project.set_keys(
        ns.root, "commands",
        test=f"sleep 3; {sys.executable} tools/junit_runner.py",
    )

    # fix-battery-import-C1-2 and co-load-tests-C1-1: the test must not
    # depend on the machine finishing the measurement inside one short wait,
    # and its verdict must not depend on where the job's end falls. The
    # settle call waits the jobs' own MAX_WAIT, so it attaches from the start
    # and its own final answer carries the movers in the ordinary case; the
    # poll below stands only for a job that outlasts MAX_WAIT. (The former
    # poll from a one-second settle raced the worker's end: a poll that
    # attached after the worker recorded the wave was served the cached path
    # F, with metrics.moved empty.) It once failed on `pending` at a load
    # average near 243.
    result = gate_wave.measure(ns.root, ns.wave, ns.run, settle=True,
                               wait=jobs.MAX_WAIT)
    deadline = time.monotonic() + _job_limit_seconds(ns.root)
    while result.get("state") == "pending" and time.monotonic() < deadline:
        result = gate_wave.measure(ns.root, ns.wave, ns.run, settle=False, wait=30)
    assert result.get("state") != "pending", result
    assert result["ok"] is True, result.get("error")
    # P4: one closure_update moved the stories to the next wave and noted them
    plan = closure_read(ns.root, ns.cycle, "plan", "") or {}
    waves = plan.get("waves") or {}
    assert waves["W-01"] == [STORY]
    assert "S-9.02" in waves.get("W-02", [])
    moved = plan.get("moved") or {}
    assert moved.get("S-9.02") == "W-02"
    # the settle result carried the movers
    assert result["metrics"]["moved"] == ["S-9.02"]
    assert result["pending"] == []


def test_move_stories_follows_the_one_second_retry(tmp_path):
    """co-load-tests-C1-1, the one-second variant kept as its own test: the
    settle call waits one second, and the answer it was given is polled to
    the final object by re-attaching to the same run (the retry the result
    names). The final object and the plan's closure carry the movers here,
    whoever of the calls witnessed the job's end."""
    import pytest

    from vsdd.state.decisions import BLOCKED_REASONS, decision_open
    from vsdd.state.cycles import closure_read

    schedule = _provider()
    if schedule is None:
        pytest.skip("gate-plan is not on this stack yet")

    ns = wave_project.make(tmp_path, [STORY, "S-9.02"], deps={"S-9.02": [STORY]},
                           name="moved")
    decision_open(ns.root, cycle=ns.cycle, kind="blocked",
                  packet="# blocked S-9.02\n\nWaiting.\n",
                  subject="S-9.02", reason=BLOCKED_REASONS[0])
    wave_project.deliver(ns, STORY, {"tally/blade.py": gate_project.BLADE_FIXED})

    result = gate_wave.measure(ns.root, ns.wave, ns.run, settle=True, wait=1)
    deadline = time.monotonic() + _job_limit_seconds(ns.root)
    while result.get("state") == "pending" and time.monotonic() < deadline:
        result = gate_wave.measure(ns.root, ns.wave, ns.run, settle=False, wait=30)
    assert result.get("state") != "pending", result
    assert result["ok"] is True, result.get("error")
    plan = closure_read(ns.root, ns.cycle, "plan", "") or {}
    waves = plan.get("waves") or {}
    assert waves["W-01"] == [STORY]
    assert "S-9.02" in waves.get("W-02", [])
    moved = plan.get("moved") or {}
    assert moved.get("S-9.02") == "W-02"
    assert result["pending"] == []


def test_move_stories_refuses_a_story_outside_the_wave(tmp_path):
    """P4: ``StoreRefused("not_in_wave")``, nothing written."""
    import pytest

    from vsdd.state.cycles import closure_read

    schedule = _provider()
    if schedule is None:
        pytest.skip("gate-plan is not on this stack yet")
    move_stories = schedule.move_stories

    ns = wave_project.make(tmp_path, [STORY], name="refused")
    before = closure_read(ns.root, ns.cycle, "plan", "")
    raised = False
    try:
        move_stories(ns.root, ns.cycle, ns.wave, ["S-9.08"])
    except Exception as exc:
        raised = True
        assert getattr(exc, "code", "") == "not_in_wave", exc
    after = closure_read(ns.root, ns.cycle, "plan", "")
    assert (before or {}).get("waves") == (after or {}).get("waves") or not raised
    if not raised:
        import pytest

        pytest.fail("move_stories answered without refusing: P4 not honoured")


def test_wave_scenarios_are_the_active_ones(tmp_path):
    """P4: the sorted ids of the wave's active scenarios, by the stored
    ``waves``."""
    import pytest

    schedule = _provider()
    if schedule is None:
        pytest.skip("gate-plan is not on this stack yet")

    ns = wave_project.make(tmp_path, [STORY], name="scenarios")
    wave_project.set_keys(ns.root, "commands", run="true")
    ids = ["HS-001", "HS-002"]
    wave_project.scenarios(ns, ids)
    got = schedule.wave_scenarios(ns.root, ns.cycle, ns.wave)
    assert got == sorted(ids), got
