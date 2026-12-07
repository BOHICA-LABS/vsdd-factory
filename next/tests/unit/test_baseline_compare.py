"""The comparison rules by hand (the widen plan's D4, D5, D7; `cmp::examples`,
`cmp::findings_examples`). The record lists {A, B}; the base report: A fails,
B and C pass; N is the story's own."""

import json
import sys
from collections import Counter

from tests.unit import baseline_project
from tests.unit.test_baseline_record import HEAD  # a 40-hex commit id
from vsdd.gates import baseline as BL
from vsdd.gates.junit import Case


def part(mode="ids", exit=None, ids=("A", "B")):
    return BL.Part(name="tests", mode=mode, at=HEAD, exit=exit, count=len(ids),
                   ids=Counter(BL.ident(one) for one in ids), sample=[], reason="")


def reference(A=False, B=False, C=False):
    """The base report as read_report gives it: identity -> Case."""
    cases = {
        "A": Case(identity="A", classname="", name="a", failed=A),
        "B": Case(identity="B", classname="", name="b", failed=B),
        "C": Case(identity="C", classname="", name="c", failed=C),
    }
    return cases


def test_ids_inherited_with_reference():
    """{A}: the record lists A and A fails at the base: inherited, nothing
    new; a baseline test that no longer fails is fixed."""
    verdict = BL.judge_tests(part(), ["A"], reference=reference(A=True), own={"N"})
    assert verdict.inherited == ["A"]
    assert verdict.new == [] and verdict.rerun == [] and verdict.flaky == []
    assert verdict.fixed == [BL.ident("B")]

    # a moved baseline test: the reference is what separates it from inherited
    moved = BL.judge_tests(part(), ["A"], reference=reference(A=False), own={"N"})
    assert moved.inherited == [] and moved.rerun == ["A"]


def test_ids_inherited_without_reference():
    verdict = BL.judge_tests(part(), ["A"], reference=None, own={"N"})
    assert verdict.inherited == ["A"] and verdict.rerun == []


def test_rerun_then_flaky_or_new():
    """{B} or {C}: rerun, then flaky when it passed the second run, new when
    it did not (D5)."""
    first = BL.judge_tests(part(), ["B", "C"], reference=reference(), own={"N"})
    assert sorted(first.rerun) == ["B", "C"]
    assert first.new == [] and first.flaky == []
    resolved = BL.judge_tests(part(), ["B", "C"], second=["B"],
                              reference=reference(), own={"N"})
    assert resolved.flaky == ["C"] and resolved.new == ["B"]


def test_own_never_reruns():
    """{N}: new, no rerun — the story's own test failing is a new failure."""
    verdict = BL.judge_tests(part(), ["N"], reference=reference(), own={"N"})
    assert verdict.new == ["N"] and verdict.rerun == []


def test_exit_mode_counts_own_alone():
    """Mode exit with a failing suite: only the story's own tests fail, and
    the note says so (D4)."""
    row = part(mode="exit", exit=1)
    verdict = BL.judge_tests(row, ["A", "C"], reference=reference(), own={"N"})
    assert verdict.new == [] and verdict.inherited == [] and verdict.rerun == []
    assert "cannot fail this gate" in verdict.note
    own_verdict = BL.judge_tests(row, ["N"], reference=reference(), own={"N"})
    assert own_verdict.new == ["N"]


def test_none_mode_is_quiet():
    """Mode none: all lists empty for the story's strangers; the note names
    the part."""
    row = part(mode="none")
    verdict = BL.judge_tests(row, ["A", "C"], reference=reference(), own={"N"})
    assert verdict.new == [] and verdict.fixed == [] and verdict.inherited == []
    assert "tests" in verdict.note


def test_multiset_findings():
    """D7: `new` is the multiset now less the baseline (cmp::findings_examples)."""
    row = BL.Part(name="lint", mode="ids", at=HEAD, exit=0, count=3,
                  ids=Counter({BL.ident("a"): 2, BL.ident("b"): 1}), sample=[], reason="")
    assert BL.judge_findings(row, exit_code=0, now=["a", "a"]).new == []
    assert BL.judge_findings(row, exit_code=0, now=["a", "a", "a"]).new == ["a"]
    assert BL.judge_findings(row, exit_code=0, now=["c"]).new == ["c"]
    assert BL.judge_findings(row, exit_code=0, now=[]).new == []
    empty = BL.Part(name="lint", mode="ids", at=HEAD, exit=0, count=0,
                    ids=Counter(), sample=[], reason="")
    assert BL.judge_findings(empty, exit_code=0, now=["a"]).new == ["a"]
    # no readable report now is failed
    assert BL.judge_findings(row, exit_code=0, now=None).failed is True


def test_exit_mode_findings():
    """`exit` 1 then 1: passes with the note; 0 then 1 fails; 0 then 0
    passes (D7)."""
    failed_before = BL.Part(name="lint", mode="exit", at=HEAD, exit=1, count=0,
                            ids=Counter(), sample=[], reason="")
    clean_before = BL.Part(name="lint", mode="exit", at=HEAD, exit=0, count=0,
                           ids=Counter(), sample=[], reason="")
    unmeasured = BL.Part(name="lint", mode="none", at=HEAD, exit=None, count=0,
                         ids=Counter(), sample=[], reason="")
    passed = BL.judge_findings(failed_before, exit_code=1, now=None)
    assert passed.failed is False and "cannot fail this gate" in passed.note
    assert BL.judge_findings(clean_before, exit_code=1, now=None).failed is True
    assert BL.judge_findings(clean_before, exit_code=0, now=None).failed is False
    # mode none: the exit code alone
    assert BL.judge_findings(unmeasured, exit_code=0, now=None).failed is False
    assert BL.judge_findings(unmeasured, exit_code=3, now=[]).failed is True


def test_wave_suite_baseline_terms(tmp_path):
    """P3's terms through the real record (the review's finding 10): the
    wave gate's helper feeds the failing identities to the judgement — a
    passing case is never new — a listed failing case the base report shows
    failing is inherited, and an unreadable SARIF is judged failed."""
    import subprocess
    import types

    from vsdd.config import load
    from vsdd.gates import gate_wave
    from vsdd.gates.junit import read_report
    from vsdd.state.cycles import cycle_write

    root = baseline_project.make(tmp_path, suite=baseline_project.FAILED_A)
    head = baseline_project.head_of(root)
    BL.create(root, "ingest", head=head)
    ctx = baseline_project.job_context(root, commit=head)
    config = load(root / ".factory" / "factory.toml")
    BL.take(ctx, "ingest", head, config=config, outputs=[])
    record = BL.read(root, "ingest")
    assert BL.ident("tests.mod::test_a") in record.parts["tests"].ids
    cycle_write(root, {"id": "_standing", "kind": "product", "title": "standing",
                       "route": "", "opened": "2026-01-01", "baseline": "ingest",
                       "request": ""})

    # the wave's first report: test_a fails again, beside a passing stranger
    # the record does not list and the base report does not know
    (root / "suite.json").write_text(json.dumps({"cases": [
        {"classname": "tests.mod", "name": "test_a", "outcome": "fail"},
        {"classname": "tests.mod", "name": "test_new", "outcome": "pass"}],
        "exit": 1}), encoding="utf-8")
    done = subprocess.run([sys.executable, "tools/fake_suite.py"], cwd=root,
                          capture_output=True, text=True)
    assert done.returncode == 1, done.stderr
    cases = read_report(root / "build" / "junit.xml")
    base_report = {"tests.mod::test_a": cases["tests.mod::test_a"]}
    scope = types.SimpleNamespace(
        root=root, cycle="_standing", reference_error="", reference=base_report,
        own=frozenset(), run=None, config=config, tree=str(root))
    metrics: dict = {}
    # the lanes left no result (`{}`): the suite's did-not-run stand-in the
    # ruled hand-off reads — the part is in mode `ids`, so the answer does
    # not move.
    state, failures, flaky = gate_wave._suite_baseline(scope, {}, cases, metrics)
    assert (state, failures, flaky) == ("applied", [], []), (state, failures, flaky)
    assert metrics["inherited"] == 1  # the listed failing case is inherited

    # the lint half: an unreadable SARIF is no clean lint
    (root / "build" / "lint.sarif").write_text("<not sarif>", encoding="utf-8")
    assert gate_wave._lint_identities(scope) is None
    lint_part = BL.Part(name="lint", mode="ids", at=head, exit=0, count=0,
                        ids=Counter(), sample=[], reason="")
    verdict = BL.judge_findings(lint_part, exit_code=0,
                                now=gate_wave._lint_identities(scope))
    assert verdict.failed is True
