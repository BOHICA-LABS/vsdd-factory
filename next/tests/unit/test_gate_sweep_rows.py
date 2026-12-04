"""The sweep's rows (plan gate-sweep.md 3.4, 5.1 g to i, 5.4; Q5): the table,
the command checks' grammar, the spec and debt and collect states."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.unit import sweep_project as sp
from vsdd.gates import treejob
from vsdd.gates.sweeps import collect, commands, debt, spec
from vsdd.state.store import StoreCorrupt

REPORT_LINE = ("bench: commands.bench does not name {report}: put {report}, "
               "unquoted, where the command takes the path of its report")


def _scope(ns, key: str = "rows0000testing0"):
    from vsdd.config import load
    from vsdd.gates.treejob import Scope

    return Scope(root=ns.root, gate="sweep", subject="sweep", cycle="",
                 base=ns.head, head=ns.head,
                 tree=ns.integration, config=load(ns.root / ".factory" / "factory.toml"),
                 key=key)


def _ran(name: str, code=0, output="/dev/null", cwd="/tmp"):
    return {name: treejob.Ran(code, 0.1, output, cwd)}


def test_table():
    """3.4: CHECKS is DESIGN_CHECKS in order, between the markers, loaded by
    treejob.load; every shipped row's fix_group ''. The flags row is
    ``tree_checks.CHECK`` (the flags build's)."""
    from vsdd.flags import tree_checks as TC
    from vsdd.gates import gate_sweep as gs

    names = [name for name, _dotted in gs.CHECKS]
    assert names == ["audit", "bench", "fidelity", "spec", "debt", "collect", "flags"]
    assert "flags" in gs.DESIGN_CHECKS
    text = (Path(gs.__file__).read_text(encoding="utf-8"))
    assert "# >>> sweep checks" in text and "# <<< sweep checks" in text
    between = text.partition("# >>> sweep checks")[2].partition("# <<< sweep checks")[0]
    assert '("flags", "vsdd.flags.tree_checks:CHECK")' in between
    loaded = treejob.load(gs.CHECKS)
    assert [one.name for one in loaded] == names
    assert dict(gs.CHECKS)["flags"] == "vsdd.flags.tree_checks:CHECK"
    assert treejob.load([("flags", "vsdd.flags.tree_checks:CHECK")])[0] is TC.CHECK
    for one in (commands.AUDIT, commands.BENCH, spec.SPEC, debt.DEBT, collect.COLLECT):
        assert one.fix_group == ""


def test_command_rows(tmp_path):
    """5.1 g: due when the command is set, skipped with the reason when not;
    exit 1, 127 and a not-run command fail with the wave checks' lines; the
    failing finding's repro is a pasted line."""
    ns = sp.project(tmp_path, commands={"audit": "true"})
    scope = _scope(ns)
    assert commands.AUDIT.due(scope) == ""
    plain = sp.project(tmp_path / "b")
    assert "commands.audit is not configured" in commands.AUDIT.due(_scope(plain))

    answer = commands.AUDIT.judge(scope, _ran("audit", 0))
    assert not answer.failures and not answer.findings
    answer = commands.AUDIT.judge(scope, _ran("audit", 1, str(ns.root / "out.txt")))
    assert answer.failures == ["audit: commands.audit failed (exit 1)"]
    assert len(answer.findings) == 1
    assert answer.findings[0]["repro"].startswith("cd ")
    answer = commands.AUDIT.judge(scope, _ran("audit", 127))
    assert answer.failures == ["audit: commands.audit failed (exit 127)"]
    answer = commands.AUDIT.judge(scope, _ran("audit", -1))
    assert answer.failures == ["audit: the command did not run"]


def test_component_sets_key(tmp_path):
    """5.1 g: a [[component]] that sets the key fails the check naming it."""
    ns = sp.project(tmp_path, commands={"audit": "true"})
    path = ns.root / ".factory" / "factory.toml"
    path.write_text(path.read_text(encoding="utf-8")
                    + '\n[[component]]\nname = "c-1"\n[component.commands]\naudit = "true"\n',
                    encoding="utf-8")
    answer = commands.AUDIT.judge(_scope(ns), _ran("audit", 0))
    assert answer.failures == ["audit: a [[component]] sets commands.audit: "
                               "component commands are not built"]


def test_component_sets_key_alone(tmp_path, monkeypatch):
    """5.1 g (WR-gate-sweep-4): the due rule of audit and bench takes a
    ``[[component]]`` that sets the key with the top-level key unset — the
    check is due, measures and fails naming the component; never 'not
    configured', audit and bench alike."""
    for name in ("audit", "bench"):
        ns = sp.project(tmp_path / name)
        path = ns.root / ".factory" / "factory.toml"
        path.write_text(path.read_text(encoding="utf-8")
                        + f'\n[[component]]\nname = "c-1"\n'
                          f'[component.commands]\n{name} = "true"\n',
                        encoding="utf-8")
        rows = [(name, f"vsdd.gates.sweeps.commands:{name.upper()}")]
        output = sp.in_process(ns, rows=rows)
        assert output["passed"] is False, (name, output)
        assert output["failures"] == [
            f"{name}: a [[component]] sets commands.{name}: "
            "component commands are not built"], output["failures"]


def test_bench_grammar(tmp_path):
    """Q5's cases: ``cp <file> {report}`` passes and the file is at the
    placed path; ``true`` fails with the placeholder line; unset, skipped."""
    source = tmp_path / "b.json"
    source.write_text("{}", encoding="utf-8")
    ns = sp.project(tmp_path / "one", commands={
        "bench": f"cp {json.dumps(str(source))} {{report}}"})
    scope = _scope(ns)
    assert commands.BENCH.due(scope) == ""
    answer = commands.BENCH.judge(scope, _ran("bench", 0, str(ns.root / "report.json")))
    assert not answer.failures

    ns_plain = sp.project(tmp_path / "plain", commands={"bench": "true"})
    answer = commands.BENCH.judge(_scope(ns_plain), _ran("bench", 0))
    assert answer.failures == [REPORT_LINE]

    ns_none = sp.project(tmp_path / "none")
    assert "commands.bench is not configured" in commands.BENCH.due(_scope(ns_none))


def test_spec_states(tmp_path, monkeypatch):
    """5.1 h: an ``ok`` false answer fails with the could-not-measure line; a
    real ``passed`` false fails through the spec gate's own lines; the
    findings keep their owners."""
    from vsdd.gates import gate_spec

    ns = sp.project(tmp_path)
    scope = _scope(ns)
    scope.sweep_run = ns.run

    def refused(project, subject="", run="", **keywords):
        return {"ok": False, "error": "the closure does not load",
                "failures": ["the closure does not load"], "metrics": {}}

    with monkeypatch.context() as clean:
        clean.setattr(gate_spec, "measure", refused)
        answer = spec.SPEC.judge(scope, {})
    assert answer.failures == ["spec: could not measure: the closure does not load"]

    ns_bad = sp.project(tmp_path / "bad")
    sp.spec_file(ns_bad.root, "specs/product/broken.md",
                 "---\nid: PRD-2\ntitle: Broken\nstatus: active\ncontracts: []\n"
                 "walls: 1\n---\n\n## The capability\n\nBody.\n")
    scope_bad = _scope(ns_bad)
    scope_bad.sweep_run = ns_bad.run
    answer = spec.SPEC.judge(scope_bad, {})
    assert answer.failures
    assert all(line.startswith("spec: ") for line in answer.failures)
    assert answer.findings
    assert all(one["owner"] for one in answer.findings)


def test_spec_and_collect_judge_by_identity(tmp_path, monkeypatch):
    """5.4 (2) (WR-gate-sweep-6): the spec row passes only when ``ok`` and
    ``passed`` are ``True``, collect only when ``ok`` is — a truthful stub
    that answers anything else fails."""
    from vsdd.gates import gate_spec
    from vsdd.state import registers

    ns = sp.project(tmp_path)
    scope = _scope(ns)

    def not_passed(project, subject="", run="", **keywords):
        return {"ok": True, "passed": False, "failures": [], "metrics": {}}

    monkeypatch.setattr(gate_spec, "measure", not_passed)
    answer = spec.SPEC.judge(scope, {})
    assert answer.failures == ["spec: the spec gate did not pass"]

    def word_passed(project, subject="", run="", **keywords):
        return {"ok": True, "passed": "no", "failures": [], "metrics": {}}

    monkeypatch.setattr(gate_spec, "measure", word_passed)
    answer = spec.SPEC.judge(scope, {})
    assert answer.failures == ["spec: the spec gate did not pass"]

    def word_ok(project, subject="", run="", **keywords):
        return {"ok": "yes", "error": "", "failures": [], "metrics": {}}

    monkeypatch.setattr(gate_spec, "measure", word_ok)
    answer = spec.SPEC.judge(scope, {})
    assert answer.failures == ["spec: could not measure: the spec gate refused "
                               "the measurement"]

    def collect_stub(*args, **kwargs):
        return {"ok": "yes", "state": "collected", "files": [], "sources": []}

    ns_good = sp.project(tmp_path / "good", sources=(("clean", "env"),), spec=False)
    sp.write_note(ns_good.root)
    monkeypatch.setattr(registers, "collect", collect_stub)
    answer = collect.COLLECT.judge(_scope(ns_good), {})
    assert answer.failures == ["collect: the collection failed"]


def test_collect_states(tmp_path, monkeypatch):
    """5.1 h: no source is skipped; a failing source fails with the
    collection's error; an unsafe name fails; a source sees no ``VSDD_*``
    name; its file lands under ``research/inputs/``."""
    ns_none = sp.project(tmp_path, spec=False)
    assert collect.COLLECT.due(_scope(ns_none)) != ""

    ns_broken = sp.project(tmp_path / "broken", sources=(("broken", "exit 3"),), spec=False)
    assert collect.COLLECT.due(_scope(ns_broken)) == ""
    answer = collect.COLLECT.judge(_scope(ns_broken), {})
    assert answer.failures and answer.failures[0].startswith("collect: ")

    ns_unsafe = sp.project(tmp_path / "unsafe", sources=(("a bad name", "cat note.txt"),),
                           spec=False)
    answer = collect.COLLECT.judge(_scope(ns_unsafe), {})
    assert answer.failures[0].startswith("collect: ")

    ns_good = sp.project(tmp_path / "good", sources=(("clean", "env"),), spec=False)
    sp.write_note(ns_good.root)
    monkeypatch.setenv("VSDD_PROBE", "1")
    answer = collect.COLLECT.judge(_scope(ns_good), {})
    assert not answer.failures
    assert answer.metrics["state"] == "collected"
    assert answer.metrics["files"]
    stored = Path(ns_good.root) / answer.metrics["files"][0]
    assert "research/inputs" in str(stored.relative_to(ns_good.root))
    assert "VSDD_PROBE" not in stored.read_text(encoding="utf-8")


def test_debt_examples(tmp_path):
    """The debt figure (sentence 4), and ``vsdd report debt`` on the same
    project: the sums of the verdict counts, the distinct flaky tests, the
    baseline records."""
    from vsdd.state import registers

    ns = sp.project(tmp_path, spec=False)
    root = ns.root
    empty = debt.figure({})
    assert empty == {"units_read": 0, "waivers": 0, "advisories": 0,
                     "flaky": 0, "baselines": 0}
    start = debt.figure(registers.debt_report(root))

    _verdict_closure(root, stamp="u-1", waived=2, advisory=1)
    report = registers.debt_report(root)
    figure = debt.figure(report)
    assert figure["units_read"] == start["units_read"] + 1
    assert figure["waivers"] == start["waivers"] + 2
    assert figure["advisories"] == start["advisories"] + 1

    after_first = debt.figure(registers.debt_report(root))
    _verdict_closure(root, stamp="u-2", waived=1)
    _verdict_closure(root, stamp="u-3", waived=3)
    report = registers.debt_report(root)
    assert debt.figure(report)["waivers"] == after_first["waivers"] + 4

    _flaky_closure(root, stamp="u-4", tests=["a", "b"])
    _flaky_closure(root, stamp="u-5", tests=["b", "c"])
    report = registers.debt_report(root)
    assert debt.figure(report)["flaky"] == start["flaky"] + 3

    _baseline_closure(root)
    report = registers.debt_report(root)
    assert debt.figure(report)["baselines"] == start["baselines"] + 1

    code, out, err = sp.run_vsdd(root, "report", "debt")
    assert code == 0, err
    fresh = registers.debt_report(root)
    assert sum(int(row["count"]) for row in out.get("waivers") or []) \
        == debt.figure(fresh)["waivers"]
    assert len(out.get("flaky") or []) == 0 or debt.figure(fresh)["flaky"] >= 1


def test_debt_corrupt(tmp_path):
    """5.1 h: a closure record that does not parse fails the row, and the
    row's figure is the zero one."""
    from vsdd.state import registers

    ns = sp.project(tmp_path / "a", spec=False)
    _verdict_closure(ns.root, stamp="u-1", waived=2)
    corrupt = ns.root / ".factory" / "cycles" / "c-1" / "units" / "verify.broken.json"
    corrupt.write_text("{not json", encoding="utf-8")
    with pytest.raises((StoreCorrupt, OSError)):
        registers.debt_report(ns.root)
    scope = _scope(ns)
    scope.sweep_run = ns.run
    answer = debt.DEBT.judge(scope, {})
    assert answer.failures and answer.failures[0].startswith("debt: ")
    assert answer.metrics == debt.figure({})


def test_debt_figure_reads_the_register(monkeypatch):
    """Plan 4, 5.4 (2) (WR-gate-sweep-11, WR-gate-sweep-C1-5): ``figure``
    reads ``registers.DEBT_ROWS`` — the four sentence-4 values by key, a row
    the register gains as its number of rows, never dropped; ``flags`` is
    asserted absent only while no row of the shipped ``DEBT_ROWS`` is named
    flags, since the flags build adds one."""
    from vsdd.state import registers

    report = {"units_read": 2, "waivers": [{"count": 1}], "advisories": [],
              "flaky": [{"tests": ["a", "b"]}, {"tests": ["b"]}],
              "baselines": [{"name": "b"}], "flags": [{"count": 3}, {"count": 4}]}
    figure = debt.figure(report)
    for key, wanted in (("units_read", 2), ("waivers", 1), ("advisories", 0),
                        ("flaky", 2), ("baselines", 1)):
        assert figure[key] == wanted, key
    if not any(name == "flags" for name, _fn in registers.DEBT_ROWS):
        assert "flags" not in figure, "a row of DEBT_ROWS is never dropped"
    monkeypatch.setattr(registers, "DEBT_ROWS",
                        tuple(registers.DEBT_ROWS) + (("flags", None),))
    assert debt.figure(report)["flags"] == 2


def test_report_placeholder_home():
    """GR-5 (WR-gate-sweep-8): the placeholder of a report-writing command
    has one home outside the wave-checks module, and it is the wave checks'
    own."""
    from vsdd.gates import gatelib
    from vsdd.gates.checks import mutation

    assert gatelib.REPORT_PLACEHOLDER == mutation.PLACEHOLDER == "{report}"


def test_unmeasured_shape(tmp_path):
    """3.4: one failure ``<check>: <line>`` and one finding, category
    integration, level system, owner devops, the repro quoting the path."""
    from tests.unit._repo import set_keys

    ns = sp.project(tmp_path)
    set_keys(ns.root, "commands", audit="true")
    scope = _scope(ns)
    from vsdd.gates.sweeps import unmeasured

    answer = unmeasured(scope, "audit", "returned an invalid finding",
                        repro=sp.repro_config(ns.root))
    assert answer.failures == ["audit: returned an invalid finding"]
    assert len(answer.findings) == 1
    finding = answer.findings[0]
    assert finding["category"] == "integration"
    assert finding["scope"] == "system"
    assert finding["owner"] == "devops"
    assert str(ns.root) in finding["repro"]


def _verdict_closure(root, *, stamp: str, waived: int = 0, advisory: int = 0) -> None:
    from vsdd.state.cycles import closure_update

    def mutate(record: dict) -> None:
        record["verdict"] = {"outcome": "converged", "waived": waived,
                             "advisory": advisory}

    closure_update(root, "c-1", "verify", f"unit-{stamp}", mutate)


def _flaky_closure(root, *, stamp: str, tests: list) -> None:
    from vsdd.state.cycles import closure_update

    def mutate(record: dict) -> None:
        record["flaky"] = list(tests)

    closure_update(root, "c-1", "verify", f"unit-{stamp}", mutate)


def _baseline_closure(root) -> None:
    from vsdd.state.cycles import closure_update

    def mutate(record: dict) -> None:
        record["baseline"] = {"name": "the-baseline"}

    closure_update(root, "c-1", "ingest", "", mutate)
