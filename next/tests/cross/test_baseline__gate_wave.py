"""P3 through both units' real entry points (RESOLUTIONS-gates P3; plan
gate-wave.md 4, ``job::baseline_stand_in``): the wave gate's suite check
judged by the real ``vsdd.gates.baseline``, the record written by the
baseline unit's own path. First runs on a stack that holds ``baseline``
below ``gate-wave``; skips only when the unit is not on the stack."""

import subprocess
import sys

from tests.unit import wave_project
from tests.unit.gate_project import STORY
from tests.unit.story_ready import write_caller
from vsdd.gates import gate_wave

FAILING_TEST = '''import unittest


class TestBroken(unittest.TestCase):
    def test_breaks(self):
        self.fail("the wave must see this")
'''

SECOND_FAILING_TEST = '''import unittest


class TestMoreBroken(unittest.TestCase):
    def test_more_breaks(self):
        self.fail("the wave must see this too")
'''

BASELINE_TEST = '''import unittest


class TestWasAlreadyBroken(unittest.TestCase):
    def test_was_broken(self):
        self.fail("broken at the baseline too")
'''


def _provider():
    try:
        from vsdd.gates import baseline
    except ImportError:
        return None
    return baseline


def _head(root) -> str:
    return subprocess.run(["git", "rev-parse", "develop"], cwd=root,
                          capture_output=True, text=True).stdout.strip()


def _work(ns, base):
    import time
    import types

    from vsdd.config import load
    from vsdd.gates.jobs import JobContext

    log = ns.root / ".factory" / "local" / "jobs" / "wave0000cross00.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.touch()
    ctx = JobContext(
        root=ns.root, key="wave0000cross00",
        args={"wave": ns.wave, "cycle": ns.cycle, "run": ns.run, "head": _head(ns.root),
              "base": base, "branch": "develop", "moved": []},
        config=load(ns.root / ".factory" / "factory.toml"),
        log=log, deadline=time.monotonic() + 3600.0, guard={"pgid": None},
        limit_seconds=3600,
    )
    schedule = types.ModuleType("vsdd.gates.schedule")
    schedule.wave_scenarios = lambda *a, **k: []
    schedule.move_stories = lambda *a, **k: "W-02"
    saved = sys.modules.get("vsdd.gates.schedule")
    sys.modules["vsdd.gates.schedule"] = schedule
    try:
        return gate_wave.work(ctx)
    finally:
        if saved is not None:
            sys.modules["vsdd.gates.schedule"] = saved
        else:
            sys.modules.pop("vsdd.gates.schedule", None)


def test_baseline_terms_of_a_wave(tmp_path):
    """P3: with the baseline record the baseline unit wrote, an inherited
    failure passes and a new one fails; without the record, every failure
    counts."""
    baseline = _provider()
    if baseline is None:
        import pytest

        pytest.skip("baseline is not on this stack yet")

    import io
    import json

    from tests.unit import gate_project
    from vsdd.cli import dispatch
    from vsdd.state.cycles import cycle_read, cycle_write
    from vsdd.state.runs import run_open

    ns = wave_project.make(tmp_path, [STORY], name="baselined")
    wave_project.deliver(ns, STORY, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "tests/test_was_broken.py": BASELINE_TEST,
                                     "tests/test_broken.py": FAILING_TEST})
    wave_project.set_keys(ns.root, "commands", build="", lint="",
                          test=f"{sys.executable} tools/junit_runner.py",
                          test_report="junit:build/junit.xml")
    record = cycle_read(ns.root, ns.cycle)
    record["baseline"] = "ingest"  # BL.NAMES: ingest or import (plan 3.2)
    cycle_write(ns.root, record)

    # D9 of the baseline plan: the coverage share counts every source-class
    # file of the head against the paths cited in a *.md directly under
    # .factory/analysis/codebase, read from disk at every call. Every tracked
    # path of the head is cited, so the share is met when the ingest
    # measures and the record is written on the share-met row (3.4, exit 0).
    # (The product tree ignores .factory/ — it is the factory-artifacts
    # worktree — so the overview is deliberately not committed here; D9 does
    # not read it from a commit.)
    tracked = subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", "develop"], cwd=ns.root,
        capture_output=True, text=True, check=True).stdout.split()
    analysis = ns.root / ".factory" / "analysis" / "codebase"
    analysis.mkdir(parents=True, exist_ok=True)
    cited = "\n".join(f"- `{one}`" for one in sorted(tracked))
    (analysis / "overview.md").write_text(
        "# Codebase overview\n\n" + cited
        + "\n- `.factory/analysis/codebase/overview.md`\n",
        encoding="utf-8")
    assert (ns.root / ".factory" / "analysis" / "codebase" / "overview.md").exists()

    # The ingest gate measures an existing codebase before the specification
    # settles, not after (plan 3.4's R-row, `_refuse_approved`): the loader
    # has approved the cycle's spec decision, so it stands open while the
    # baseline is measured, and is approved again after — the story's own
    # order (measure, then settle the specification).
    from vsdd.state.decisions import decision_open, settle_decision
    from vsdd.state.digests import spec_digest

    digest, files = spec_digest(ns.root)
    decision_open(ns.root, cycle=ns.cycle, kind="spec",
                  packet="# the specification", digest=digest, files=files)
    ingest_run = run_open(ns.root, workflow="ingest", cycle=ns.cycle,
                          session="the clerk")

    def ingest_once():
        out, err = io.StringIO(), io.StringIO()
        code = dispatch.main(
            ["-C", str(ns.root), "gate", "ingest", "--run", ingest_run["id"],
             "--wait", "540", "--json"],
            stdout=out, stderr=err, stdin_tty=True,
            # A run command: a fresh shipped marker per call (the origin
            # gate, ORDER 1.2's rule 2).
            environ={"HOME": str(tmp_path), "VSDD_CALLER": write_caller(ns.root)})
        answer = json.loads(out.getvalue()) if out.getvalue().strip() else {}
        return code, answer, err.getvalue()

    code, ingest, err = ingest_once()
    for _attempt in range(4):
        if code != 0 or ingest.get("state") != "pending":
            break
        code, ingest, err = ingest_once()
    assert code == 0, (ingest, err)
    settle_decision(ns.root, f"spec@{ns.cycle}", "approve", [], "", "the clerk")
    stored = baseline.load(ns.root, ns.cycle)
    assert stored is not None, "gate ingest wrote no baseline record"
    # The wave's base is the head the record measured: the real wave's base
    # stands at or after the record's head, and the base report the record's
    # own measure kept is the reference (D7: one suite run at the base).
    baseline_head = str(ingest["sha"])

    # the second failing test is new against the baseline: the gate fails
    wave_project.deliver(ns, STORY, {}, message="keep the head")
    (ns.root / "tests" / "test_more_broken.py").write_text(SECOND_FAILING_TEST)
    subprocess.run(["git", "add", "-A"], cwd=ns.root, capture_output=True)
    subprocess.run(["git", "commit", "-qm", "a new failing test"], cwd=ns.root,
                   capture_output=True)
    output = _work(ns, baseline_head)
    assert output["ok"] is True
    suite = output["metrics"]["checks"]["suite"]
    if suite.get("baseline") != "applied":
        import pytest

        pytest.fail(f"the baseline did not apply: {suite}")
    assert output["passed"] is False
    assert any("does not list" in one for one in output["failures"])

    # only the inherited failure is left: it does not fail the gate
    (ns.root / "tests" / "test_more_broken.py").unlink()
    subprocess.run(["git", "add", "-A"], cwd=ns.root, capture_output=True)
    subprocess.run(["git", "commit", "-qm", "the new failure is gone"], cwd=ns.root,
                   capture_output=True)
    output = _work(ns, baseline_head)
    assert output["passed"] is True, output["failures"]
    suite = output["metrics"]["checks"]["suite"]
    assert suite.get("baseline") == "applied"
    assert suite.get("inherited", 0) >= 1
