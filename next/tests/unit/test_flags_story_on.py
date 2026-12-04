"""F-ON (plan section 7, ``on``): D7's run, the clauses o1 to o3, o5, the
evidence's on_suite, and 5.2's killed-between and 5.3's report path."""

from __future__ import annotations

import json

from tests.unit import flags_story_project as world
from vsdd.flags import story_checks as SCK
from vsdd.gates.junit import Case


def _gate(root, suite):
    tree = world.worktree_of(root)
    spec = {
        "story": world.STORY,
        "head": _head(tree),
        "base": _head(tree),
        "cycle": "c-1",
        "worktree": tree,
        "config": _config(root),
    }
    gate = SCK.Gate.open(
        root, spec, since="", suite=suite, command=None, base_cases=None,
        base_tree=None, judge=lambda failing, cases: (list(failing), [], ""),
    )
    return gate


def _config(root):
    from vsdd.config import load

    return load(root / ".factory" / "factory.toml")


def _head(tree):
    import subprocess

    done = subprocess.run(["git", "rev-parse", "HEAD"], cwd=tree, capture_output=True,
                          text=True)
    return done.stdout.strip()


def _case(identity, passed):
    return Case(identity=identity, classname="t", name=identity, failed=not passed)


def test_clauses(tmp_path):
    """o1, o2 and the on_suite report (o4), through a stand-in suite: the
    on-run's cases are the callable's answer, the override variable set."""
    root, _run = world.make_project(tmp_path)
    seen = {}
    report = {
        "tests.test_checkout_flags.TestCheckoutV2.test_flag_on_checkout_v2":
            _case("on", True),
        "tests.test_checkout_flags.TestCheckoutV2.test_bill_always":
            _case("bill", False),
    }

    def suite(override_env):
        seen.update(override_env)
        return report, 0

    gate = _gate(root, suite)
    lines = gate.suite()
    values = json.loads(seen[world.OVERRIDE_ENV])
    assert values == {world.KEY: True}
    # o1: a new failure among the rest, the judge keeping every failure
    assert any("test_bill_always fails with checkout_v2 on" in one for one in lines), lines


def test_remedy_back(tmp_path):
    """o2: a moved test that passes with the flag on, and its remedy."""
    root, _run = world.make_project(tmp_path)
    report = {
        "tests.test_x.TestX.test_moved__flag_old_checkout_v2":
            _case("moved", True),
    }

    def suite(override_env):
        return report, 0

    gate = _gate(root, suite)
    lines = gate.suite()
    assert any("give it its own name back and re-freeze" in one for one in lines), lines
    evidence = gate.evidence()
    assert evidence["on_suite"]["moved_passing"] == 1


def test_no_report(tmp_path):
    """o5: no report, and an exit other than 0 with no failed case."""
    root, _run = world.make_project(tmp_path)

    def suite(override_env):
        return {}, 3

    gate = _gate(root, suite)
    lines = gate.suite()
    assert any("wrote no JUnit report" in one for one in lines), lines

    def suite_exit(override_env):
        return {"tests.t.TestX.test_a": _case("a", True)}, 3

    gate = _gate(root, suite_exit)
    lines = gate.suite()
    assert any("exited 3 with no failed case" in one for one in lines), lines


def test_killed_between(tmp_path):
    """5.2, WR-flags-story-13: the runner ``_flag_suite`` deletes the
    report before the on-run, so a kill between leaves no report and no
    cases; the plain report is written back afterwards."""
    root, _run = world.make_project(tmp_path)
    tree = world.worktree_of(root)
    report_rel = "build/junit.xml"
    path = tree / report_rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(JUNIT_PLAIN)
    outputs: list[str] = []

    class _Result:
        returncode = 0

    the_root = root

    class _Ctx:
        root = the_root
        key = "test-killed"

        @staticmethod
        def run(command, *, cwd, env, output):
            if killed[0]:
                return _Result()  # the on-run died before it wrote a report
            path.write_bytes(JUNIT_ON)
            return _Result()

    spec = {
        "story": world.STORY,
        "head": "0" * 40,
        "base": "0" * 40,
        "cycle": "c-1",
        "worktree": tree,
        "config": _config(root),
    }
    from vsdd.gates.gatelib import _flag_suite

    # a kill after the delete, before the on-run's report: no cases, and the
    # plain report is put back
    killed = [True]
    cases, code = _flag_suite(_Ctx(), spec, report_rel, outputs, {"X": "1"})
    assert cases == {} and code == 0
    assert path.read_bytes() == JUNIT_PLAIN
    # the on-run's own report is read and then replaced by the plain report
    killed = [False]
    path.write_bytes(JUNIT_PLAIN)
    cases, code = _flag_suite(_Ctx(), spec, report_rel, outputs, {"X": "1"})
    assert code == 0
    assert "t.T::test_flag_on_checkout_v2" in cases, cases
    assert path.read_bytes() == JUNIT_PLAIN


JUNIT_PLAIN = (
    b"<testsuites><testsuite name='t'><testcase name='test_bill' classname='t.T'/>"
    b"</testsuite></testsuites>"
)
JUNIT_ON = (
    b"<testsuites><testsuite name='t'>"
    b"<testcase name='test_flag_on_checkout_v2' classname='t.T'/>"
    b"</testsuite></testsuites>"
)


def test_o4(tmp_path):
    """o4, TAB's report: the on_suite counts ride the evidence, the head
    report on disk fills the state counts, and with no default or moved
    failure the gate reports ``override not shown to reach the suite`` in
    ``unmeasured`` (WR-flags-story-10)."""
    root, _run = world.make_project(tmp_path)
    path = world.worktree_of(root) / "build" / "junit.xml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(JUNIT_ON)  # the plain run's report, on disk
    report = {
        "tests.t.TestT.test_flag_on_checkout_v2": _case("on", True),
        "tests.t.TestT.test_bill_always": _case("bill", True),
    }

    def suite(override_env):
        return report, 0

    gate = _gate(root, suite)
    lines = gate.suite()
    evidence = gate.evidence()
    assert evidence["on_suite"] == {"ran": 1, "tests": 2, "failed": 0, "left_out": 0,
                                    "moved_passing": 0}, evidence["on_suite"]
    assert evidence["states"]["on"] == 1, evidence["states"]
    assert "override not shown to reach the suite" in (gate._unmeasured_list or [])
    assert not any("fails with" in one for one in lines), lines


def test_rerun(tmp_path):
    """WR-flags-story-3: a rerun identity of the baseline's verdict runs the
    on-suite a second time, and the second report decides."""
    from vsdd.gates.gatelib import _flag_judge_of

    root, _run = world.make_project(tmp_path)
    calls = []

    def suite(override_env):
        calls.append(dict(override_env or {}))
        return {"t.T.test_existing": _case("existing", True)}, 0

    gate = _gate(root, suite)
    gate.judge = _flag_judge_of(gate)
    # the baseline part holds the existing test, the base report says it
    # passes: the first verdict sends it to the rerun
    part = type("P", (), {"mode": "report", "ids": {"t.T.test_existing"},
                          "name": "tests"})()
    gate._baseline_record = type("R", (), {"parts": {"tests": part}})()
    gate._base_cases = lambda: {"t.T.test_existing": _case("existing", True)}
    gate._override = {world.OVERRIDE_ENV: '{"checkout_v2": true}'}
    keep, flaky, note = gate.judge(["t.T.test_existing"],
                                   {"t.T.test_existing": _case("existing", True)})
    assert len(calls) == 1, calls  # the on-suite ran again for the rerun
    # the second report passes it: flaky, not new
    assert keep == [] and "t.T.test_existing" in flaky, (keep, flaky)


def test_report_path(tmp_path):
    """5.3: the write-back touches the report path ``_require_report`` gave,
    and no other file."""
    from vsdd.gates.gatelib import _flag_suite

    root, _run = world.make_project(tmp_path)
    tree = world.worktree_of(root)
    report_rel = "build/junit.xml"
    path = tree / report_rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(JUNIT_PLAIN)
    other = tree / "build" / "other.xml"
    other.write_bytes(b"<other/>")
    the_root = root

    class _Result:
        returncode = 0

    class _Ctx:
        root = the_root
        key = "test-report-path"

        @staticmethod
        def run(command, *, cwd, env, output):
            path.write_bytes(JUNIT_ON)
            return _Result()

    spec = {
        "story": world.STORY,
        "head": "0" * 40,
        "base": "0" * 40,
        "cycle": "c-1",
        "worktree": tree,
        "config": _config(root),
    }
    outputs: list[str] = []
    the_root = root
    _flag_suite(_Ctx(), spec, report_rel, outputs, {"X": "1"})
    assert path.read_bytes() == JUNIT_PLAIN
    assert other.read_bytes() == b"<other/>"
