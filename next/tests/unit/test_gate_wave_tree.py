"""The check table's machinery (plan gate-wave.md 3.3, 5.1 h/j, 5.4;
RESOLUTIONS-gates P2): lanes, load, only, the finding, the ties."""

import subprocess
import time
from pathlib import Path

import pytest

from tests.unit import wave_project
from vsdd.gates import treejob
from vsdd.gates.treejob import Cmd, Check, Outcome, Scope


def _scope(tmp_path: Path) -> Scope:
    return Scope(
        root=tmp_path,
        gate="wave",
        subject="W-01",
        cycle="c-1",
        base="",
        head="0" * 40,
        tree=tmp_path,
        config=None,
        key="key000000000000",
    )


class _Ctx:
    """The little ctx run_checks needs for a pure-unit table."""

    log = None

    def __init__(self, root):
        self.root = root
        self.ran: list[str] = []

    def run(self, command: str, *, cwd, output=None):
        started = time.monotonic()
        done = subprocess.run(
            ["/bin/sh", "-c", command], cwd=cwd, capture_output=True, text=True
        )
        if output is not None:
            Path(output).write_text(done.stdout + done.stderr, encoding="utf-8")
        self.ran.append(command)
        return type("R", (), {"returncode": done.returncode, "seconds": time.monotonic() - started})


def test_load_and_bad_row(tmp_path):
    checks = treejob.load((("a", "tests.unit.test_gate_wave_tree:_CHECK_A"),))
    assert [one.name for one in checks] == ["a"]
    with pytest.raises(treejob.TreeJobError) as exc:
        treejob.load((("a", "tests.unit.nope_missing_module:CHECK"),))
    assert "check a cannot be loaded" in str(exc.value)
    with pytest.raises(treejob.TreeJobError):
        treejob.load((("a", "tests.unit.test_gate_wave_tree:_CHECK_A"), ("a", "tests.unit.test_gate_wave_tree:_CHECK_A")))


_CHECK_A = Check("a", lambda scope: "", lambda scope: [], lambda scope, ran: Outcome())


def test_shared_in_order_and_lanes_overlap(tmp_path):
    """Two shared commands run in table order; an own tree's command overlaps
    the shared lane (D3)."""
    ns = wave_project.make(tmp_path, [wave_project.STORY])
    head = wave_project.deliver(ns, wave_project.STORY)
    wave_project.set_keys(ns.root, "commands", test="", test_report="junit:build/junit.xml")
    from vsdd.config import load

    tree = ns.root  # a real directory: the lanes run with it as their cwd
    scope = Scope(
        root=ns.root,
        gate="wave",
        subject=ns.wave,
        cycle=ns.cycle,
        base="",
        head=head,
        tree=tree,
        config=load(ns.root / ".factory" / "factory.toml"),
        key="key000000000000",
    )
    checks = (
        Check(
            "slow_shared",
            lambda scope: "",
            lambda scope: [Cmd("s1", "sleep 0.3"), Cmd("s2", "sleep 0.3")],
            lambda scope, ran: Outcome(),
        ),
        Check(
            "slow_own",
            lambda scope: "",
            lambda scope: [Cmd("o1", "sleep 0.3", tree=treejob.OWN)],
            lambda scope, ran: Outcome(),
        ),
    )
    ctx = _Ctx(ns.root)
    measured = treejob.run_checks(ctx, scope, checks)
    assert measured.passed
    times = measured.times
    assert times["s2"]["start"] >= times["s1"]["end"] - 0.05  # one tree, in order
    overlapping = (
        times["o1"]["start"] < times["s1"]["end"] and times["s1"]["start"] < times["o1"]["end"]
    )
    assert overlapping, times
    # the own tree is removed with the job key's name, a stranger's stays
    own = ns.root / ".worktrees" / f"_tmp-slow_own-{scope.key}"
    assert not own.exists()
    stranger = ns.root / ".worktrees" / "_tmp-other"
    stranger.mkdir(exist_ok=True)
    try:
        treejob.run_checks(_Ctx(ns.root), scope, checks)
        assert stranger.exists()
    finally:
        import shutil

        shutil.rmtree(stranger, ignore_errors=True)


def test_own_one_tree(tmp_path):
    """One OWN tree a check (D3, P2): the check's OWN commands share it and
    run in table order, not at once and not in two trees."""
    ns = wave_project.make(tmp_path, [wave_project.STORY])
    head = wave_project.deliver(ns, wave_project.STORY)
    scope = Scope(
        root=ns.root,
        gate="wave",
        subject=ns.wave,
        cycle=ns.cycle,
        base="",
        head=head,
        tree=ns.root,
        config=None,
        key="key000000000000",
    )
    checks = (
        Check(
            "own_pair",
            lambda scope: "",
            lambda scope: [
                Cmd("o1", "pwd", tree=treejob.OWN),
                Cmd("o2", "pwd", tree=treejob.OWN),
            ],
            lambda scope, ran: Outcome(),
        ),
    )
    measured = treejob.run_checks(_Ctx(ns.root), scope, checks)
    assert measured.passed, measured.failures
    times = measured.times
    # o2 starts only after o1 has ended: one lane, in order
    assert times["o2"]["start"] >= times["o1"]["end"] - 0.05, times
    # both commands ran in one and the same detached tree
    first = (ns.root / ".factory" / "local" / "tmp" / f"{scope.key}.o1.out").read_text()
    second = (ns.root / ".factory" / "local" / "tmp" / f"{scope.key}.o2.out").read_text()
    assert first == second
    assert "_tmp-own_pair-" in first


def test_only_names_a_row(tmp_path):
    ns = wave_project.make(tmp_path, [wave_project.STORY])
    scope = _scope(ns.root)
    checks = (treejob.Check("a", lambda s: "", lambda s: [], lambda s, r: Outcome()),
              treejob.Check("b", lambda s: "", lambda s: [], lambda s, r: Outcome()))
    ctx = _Ctx(ns.root)
    measured = treejob.run_checks(ctx, scope, checks, only="a")
    assert "a" in measured.metrics["checks"]
    with pytest.raises(treejob.TreeJobError):
        treejob.run_checks(ctx, scope, checks, only="nope")


def test_skipped_reason_and_not_built_yet(tmp_path):
    ns = wave_project.make(tmp_path, [wave_project.STORY])
    scope = _scope(ns.root)
    checks = (
        treejob.Check("late", lambda s: "commands.late is not configured",
                      lambda s: [], lambda s, r: Outcome()),
    )
    measured = treejob.run_checks(_Ctx(ns.root), scope, checks)
    assert measured.metrics["skipped"]["late"] == "commands.late is not configured"
    from vsdd.gates import gate_wave

    missing = gate_wave._not_built({"suite": {}, "lint": {}, "build": {}}, {})
    assert missing == {"mutation": "not built yet", "fidelity": "not built yet",
                       "ui": "not built yet", "flags": "not built yet"}
    # a due reason survives: `not built yet` is only for names with no row
    kept = gate_wave._not_built(
        {"suite": {}, "build": {}}, {"lint": "commands.lint is not configured"})
    assert "lint" not in kept
    assert kept["mutation"] == "not built yet"
    assert gate_wave.DESIGN_CHECKS == (
        "suite", "lint", "build", "mutation", "fidelity", "ui", "flags")


def test_row_crash_and_missing_result(tmp_path):
    ns = wave_project.make(tmp_path, [wave_project.STORY])
    scope = _scope(ns.root)

    def boom(scope, ran):
        raise RuntimeError("the judge exploded")

    def boom_due(scope):
        raise KeyError("config")

    def boom_commands(scope):
        raise RuntimeError("no commands today")

    checks = (
        treejob.Check("good", lambda s: "", lambda s: [], lambda s, r: Outcome()),
        treejob.Check("boom", lambda s: "", lambda s: [], boom),
        treejob.Check("bad_due", boom_due, lambda s: [], lambda s, r: Outcome()),
        treejob.Check("bad_cmds", lambda s: "", boom_commands, lambda s, r: Outcome()),
        treejob.Check("dead", lambda s: "", lambda s: [Cmd("dead", "true")],
                      lambda s, r: Outcome()),
    )
    ctx = _Ctx(ns.root)
    measured = treejob.run_checks(ctx, scope, checks)
    assert not measured.passed
    assert any("check boom crashed: RuntimeError: the judge exploded" in one
               for one in measured.failures)
    assert measured.metrics["checks"]["good"]["passed"] is True
    # a crash in due() or commands() fails the check (5.1 j): the table can
    # not pass although the check could not measure
    for name, kind in (("bad_due", "KeyError"), ("bad_cmds", "RuntimeError")):
        assert name not in measured.metrics["skipped"], name
        row = measured.metrics["checks"][name]
        assert row["passed"] is False, name
        assert any(f"check {name} crashed: {kind}:" in one for one in measured.failures)
    # the lanes ran but left no result for "dead": the command did not run
    dead_row = measured.metrics["checks"]["dead"]
    assert dead_row["passed"] is True  # `true` ran; only the missing result is -1


def test_no_result_is_not_exit_zero(tmp_path, monkeypatch):
    """5.1 j, the second checker: a command whose timing the lanes left no
    answer for did not run — the judge sees code -1, the row's exit is -1,
    never 0, and a judge that says so fails the check."""
    ns = wave_project.make(tmp_path, [wave_project.STORY])
    scope = _scope(ns.root)

    def judge(inner_scope, ran):
        done = ran.get("second")
        if done.code == -1:
            return Outcome(failures=["ghost did not run"])
        return Outcome()

    checks = (
        treejob.Check(
            "ghost",
            lambda s: "",
            lambda s: [Cmd("first", "true"), Cmd("second", "true")],
            judge,
        ),
    )
    original = treejob._run_lanes

    def drop_second(inner_ctx, inner_scope, plan_path, plan):
        timings = original(inner_ctx, inner_scope, plan_path, plan)
        timings.pop("second", None)  # as if the lanes left no result for it
        return timings

    monkeypatch.setattr(treejob, "_run_lanes", drop_second)
    measured = treejob.run_checks(_Ctx(ns.root), scope, checks)
    row = measured.metrics["checks"]["ghost"]
    assert row["exit"] == -1  # a missing result is not read as exit 0
    assert row["passed"] is False
    assert any("ghost did not run" in one for one in measured.failures)


def test_differential(tmp_path):
    """5.4, the second checker: the wave suite's own judge against the
    green gate's grammar, over exits {0, 1, -1} and five report states. The
    law (5.4): a check passes when each of its commands exits 0 and the
    report parses — anything else fails."""
    from vsdd.config import load
    from vsdd.gates import gate_wave
    from vsdd.gates.junit import JUnitError, read_report

    ns = wave_project.make(tmp_path, [wave_project.STORY])
    wave_project.set_keys(ns.root, "commands",
                          test="true", test_report="junit:build/junit.xml")
    config = load(ns.root / ".factory" / "factory.toml")
    report_path = ns.root / "build" / "junit.xml"

    def green_gate_grammar(ran_code, state):
        """The law of 5.4: each command exits 0 and the report parses with no
        failed or errored case — anything else fails."""
        if ran_code != 0 or state == "missing":
            return False
        try:
            cases = read_report(report_path)
        except JUnitError:
            return False
        return not any(one.failed or one.harness_error for one in cases.values())

    states = ("ok", "missing", "junk", "failed case", "errored case")
    for state in states:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        if state == "junk":
            report_path.write_text("<not xml", encoding="utf-8")
        elif state == "failed case":
            report_path.write_text(
                "<testsuites><testsuite name='s'>"
                "<testcase name='t'><failure message='x'/></testcase>"
                "</testsuite></testsuites>",
                encoding="utf-8")
        elif state == "errored case":
            report_path.write_text(
                "<testsuites><testsuite name='s'>"
                "<testcase name='t'><error message='x'/></testcase>"
                "</testsuite></testsuites>",
                encoding="utf-8")
        elif state == "missing":
            if report_path.exists():
                report_path.unlink()
        elif state == "ok":
            report_path.write_text(
                "<testsuites><testsuite name='s'><testcase name='t'/></testsuite></testsuites>",
                encoding="utf-8")
        for code in (0, 1, -1):
            scope = Scope(
                root=ns.root, gate="wave", subject=ns.wave, cycle=ns.cycle, base="",
                head="0" * 40, tree=ns.root, config=config, key=f"differ0000{state[:3]}",
            )

            # the judge under test is the wave suite's own
            outcome = gate_wave._suite_judge(
                scope, {"suite": treejob.Ran(code, 0.01, "", str(scope.tree))})
            want = green_gate_grammar(code, state)
            assert (not outcome.failures) == want, (state, code, outcome.failures, want)


def test_finding_schema(tmp_path):
    ns = wave_project.make(tmp_path, [wave_project.STORY])
    scope = _scope(ns.root)
    one = treejob.finding(scope, "suite", title="t", observed="o", repro="run it")
    assert one["key"] == "integration:.factory/factory.toml:W-01/suite"
    assert one["severity"] == "high" and one["scope"] == "integration"
    assert one["location"]["path"] == ".factory/factory.toml"
    assert one["spec_ref"] == ""
    with pytest.raises(ValueError):
        treejob.finding(scope, "suite", title="t", observed="o", repro="")
    long_clause = "C" * 250
    two = treejob.finding(scope, "suite", title="t", observed="o", repro="r", clause=long_clause)
    # C2-1: one cutter, the key fits the flat `source: "<key>"` line (190)
    assert len(two["key"]) == 190 and "~" in two["key"]
    plain = "integration:.factory/factory.toml:W-01/suite." + long_clause
    assert two["key"].startswith(plain[:173] + "~")
    # C1-1: a key the flat `source: "<key>"` line cannot carry verbatim: a
    # quote, a backslash, a line separator (newline, U+2028), a C0 control,
    # DEL; the digest form is pure in the key, within the limit, and itself
    # carried. A tab rides the flat line, so its key is carried verbatim.
    for where in ('tests/a"b/x.py', "tests/a\\b/x.py", "tests/a\nb/x.py",
                  "tests/a\u2028b/x.py", "tests/a\x85b/x.py"):
        made = treejob.finding(scope, "suite", title="t", observed="o", repro="r",
                               path=where)
        assert "~" in made["key"] and len(made["key"]) <= treejob.KEY_LIMIT, made["key"]
        assert treejob.carried(made["key"]), made["key"]
    tabbed = treejob.finding(scope, "suite", title="t", observed="o", repro="r",
                             path="tests/a\tb/x.py")
    assert treejob.carried(tabbed["key"]) and "~" not in tabbed["key"]
    # WR-wave-checks-8: a printable non-ASCII path is carried verbatim — the
    # rule is the test's own, stated once beside the differentials
    from tests.unit.test_gate_wave_fix import carried_rule

    accented = treejob.finding(scope, "suite", title="t", observed="o", repro="r",
                               path="tests/café/x.py")
    assert carried_rule(accented["key"]), accented["key"]
    assert treejob.carried(accented["key"]) and "~" not in accented["key"]
    odd = treejob.finding(scope, "suite", title="t", observed="o", repro="r",
                          path='tests/a"b/x.py')
    other = treejob.finding(scope, "suite", title="t", observed="o", repro="r",
                            path='tests/a"b/y.py')
    assert other["key"] != odd["key"]  # the digest keeps the keys apart
    # valid against the shipped schema
    from vsdd.schema import validate
    from vsdd.state.store import _registry, schema_of

    assert validate(one, schema_of("finding"), _registry()) == []
    for key in ("key", "title", "severity", "category", "scope", "owner", "location",
                "spec_ref", "repro", "observed", "expected"):
        assert key in two
    # judge() at wave: an Outcome's metrics ride the check row of the gate
    # result, and the result stays valid against wave-gate-data
    from vsdd.gates import gate_wave

    outcome = treejob.Outcome(metrics={"custom": 1})
    result = gate_wave.result(
        "W-01", ok=True, passed=False, sha="a" * 40, findings=[], fix_units=[],
        error="e", failures=["e"],
        metrics={"checks": {"suite": {"passed": False, "seconds": 1.0, "exit": 1,
                                       **dict(outcome.metrics)}},
                 "skipped": {}, "round": 1, "seconds": 1.0, "baseline": "", "moved": []},
    )
    assert validate(result, schema_of("wave-gate-data"), _registry()) == []


def test_finding_repro_cut_is_marked(tmp_path):
    """ORCH-24: a repro over the schema's 800 cap is stored at exactly 800
    characters ending in the cut mark; one of the cap or less is whole."""
    ns = wave_project.make(tmp_path, [wave_project.STORY])
    scope = _scope(ns.root)
    from vsdd.schema import validate
    from vsdd.state.store import _registry, schema_of

    long = treejob.finding(scope, "suite", title="t", observed="o", repro="r" * 2000)
    assert len(long["repro"]) == 800
    assert long["repro"].endswith(treejob.REPRO_CUT)
    assert validate(long, schema_of("finding"), _registry()) == []
    edge = treejob.finding(scope, "suite", title="t", observed="o", repro="r" * 800)
    assert edge["repro"] == "r" * 800 and treejob.REPRO_CUT not in edge["repro"]
    under = treejob.finding(scope, "suite", title="t", observed="o", repro="r" * 799)
    assert under["repro"] == "r" * 799


def test_table_ties():
    """Section 4's tie: the criticality order is the policy table's."""
    from vsdd.gates.gate_wave import _criticality_order
    from vsdd.policy import load as load_policy

    allowed = load_policy("artifacts").get("story", {}).get("frontmatter", {}).get(
        "criticality", ())
    assert list(_criticality_order()) == ["critical", "high", "medium", "low"]
    assert list(allowed) == list(_criticality_order())
    for check in treejob.load((("suite", "vsdd.gates.gate_wave:_SUITE"),
                               ("lint", "vsdd.gates.gate_wave:_LINT"),
                               ("build", "vsdd.gates.gate_wave:_BUILD"))):
        assert check.fix_group == "integration"
    # the command key of the suite's check is the configuration's, one home
    assert treejob.command_of("suite") == "test"
    assert treejob.command_of("lint") == "lint"


def test_wave_finding_buckets(tmp_path):
    """WR-gate-wave-14 (5): the wave's findings sit in convergence's buckets
    at perimeter ``wave`` — a placed high finding blocks (a holdout finding
    needs no location), a low one advises, and a waived key advises."""
    from vsdd.state import convergence

    ns = wave_project.make(tmp_path, [wave_project.STORY])
    scope = _scope(ns.root)
    placed = treejob.finding(scope, "suite", title="t", observed="o", repro="run it")
    holdout = {
        "key": "holdout:HS-1", "title": "the scenario failed", "severity": "high",
        "category": "holdout", "scope": "integration", "grounded": True,
    }
    soft = dict(placed, key="soft:1", severity="low")
    answer = convergence.judge([placed, holdout, soft], "wave", [])
    assert [one["key"] for one in answer["blocking"]] == [placed["key"], "holdout:HS-1"]
    assert [one["key"] for one in answer["advisory"]] == ["soft:1"]
    answered = convergence.judge([placed], "wave", [placed["key"]])
    assert answered["advisory"] == [placed] and not answered["blocking"]


def test_row_exit_is_the_first_nonzero(tmp_path):
    """WR-gate-wave-17: a row whose commands exit 0 and 3 reports exit 3 —
    the first nonzero code, never the minimum."""
    ns = wave_project.make(tmp_path, [wave_project.STORY])
    scope = _scope(ns.root)
    checks = (
        treejob.Check(
            "mixed",
            lambda s: "",
            lambda s: [Cmd("ok", "true"), Cmd("three", "exit 3")],
            lambda s, r: Outcome(),
        ),
    )
    measured = treejob.run_checks(_Ctx(ns.root), scope, checks)
    assert measured.metrics["checks"]["mixed"]["exit"] == 3, measured.metrics
