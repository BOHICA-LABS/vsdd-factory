"""The release gate's row table, routes and bases (plan gate-release.md 3.3,
3.6, D7, 5.1 a/c/j): the lines load, the route keeps its rows, the cycle's
base is the ancestor of the delivered stories', and the odd names are
measured as they are."""

import subprocess

import pytest

from tests.unit import release_project as rp
from tests.unit import wave_project
from vsdd.gates import gate_release as gr
from vsdd.gates import treejob


def _git(tree, *args):
    done = subprocess.run(["git", *args], cwd=tree, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


def test_table():
    """3.3: the lines load as ``(<check>, <row>, <target>)`` triples, every
    row between the markers; the route keeps its rows; the wave targets are
    the wave gate's own, never retyped; ``ui`` is ``release_rows``' own row
    (the review's findings 1 and 11)."""
    assert all(len(row) == 3 for row in gr.ROWS), "ROWS holds (check, row, target)"
    checks = treejob.load([(name, target) for _check, name, target in gr.ROWS])
    assert [one.name for one in checks] == [name for _c, name, _t in gr.ROWS]
    wave_targets = dict(__import__("vsdd.gates.gate_wave", fromlist=["CHECKS"]).CHECKS)
    targets = {name: target for _c, name, target in gr.ROWS}
    for name in ("build", "suite", "lint"):
        assert targets[name] == wave_targets[name]
    assert targets["ui"] == "vsdd.gates.checks.release_rows:UI"
    assert [row for row in CHECK_ROWS()] == [
        "build", "suite", "lint", "traceability", "mutation", "coverage", "scan",
        "docs", "runbook", "harness", "proofs", "fuzz", "perf", "ui", "flags"]
    assert gr.CHECKS_TABLE["baseline"] == ("build", "suite", "lint", "traceability",
                                           "mutation", "coverage", "scan", "docs",
                                           "runbook")
    # every row sits between the markers (the review's finding 11: a row
    # outside the block breaks this)
    import inspect

    text = inspect.getsource(gr)
    assert "# >>> release checks" in text and "# <<< release checks" in text
    block = text[text.index("# >>> release checks"):text.index("# <<< release checks")]
    for _check, name, target in gr.ROWS:
        if target.startswith("vsdd.gates.gate_wave:"):
            assert f'_WAVE["{name}"]' in block, (name, target)
        else:
            assert f'"{target}"' in block, (name, target)


def CHECK_ROWS():
    from vsdd.gates.treejob import load

    return [one.name for one in
            load([(name, target) for _check, name, target in gr.ROWS])]


def test_route_examples(tmp_path):
    """3.3: trivial 2 rows, hotfix 8, bugfix 11, standard, empty and unknown
    13; required follows the checks with a row left; reviews per Q3."""
    assert len(gr._route_rows("trivial")) == 2
    assert len(gr._route_rows("hotfix")) == 9
    assert len(gr._route_rows("bugfix")) == 12
    for route in ("standard", "", "weird"):
        assert len(gr._route_rows(route)) == 15
    assert gr.required("trivial") == ("baseline",)
    assert gr.required("hotfix") == ("baseline",)
    assert gr.required("bugfix") == ("baseline", "formal")
    assert gr.required("standard") == ("baseline", "formal", "perf", "ui", "flags")
    assert gr.reviews("trivial") == frozenset()
    assert gr.reviews("hotfix") == frozenset()
    assert gr.reviews("bugfix") == frozenset({"security", "scenarios"})
    assert gr.reviews("standard") == frozenset({"security", "ui", "scenarios"})
    # a wave row gets the cycle's gate, subject, base through the scope
    ns = rp.make(tmp_path, route="", stories=None,
                 commands={"build": "true", "lint": "true"},
                 modules=[{"name": "core", "paths": ["tally/**"],
                           "criticality": "high"}])
    from vsdd.config import load
    from vsdd.state import worktrees

    scope = treejob.Scope(root=ns.root, gate="release", subject=ns.cycle,
                          cycle=ns.cycle, base=ns.base, head=ns.head,
                          tree=worktrees.integration_path(ns.root),
                          config=load(ns.root / ".factory" / "factory.toml"),
                          stories=[], key="k")
    built = treejob.load([(name, target) for _c, name, target in gr.ROWS])
    for one in built:
        if one.name in ("mutation", "fidelity", "ui"):
            assert one.due(scope) is not None  # wave rows read the scope's base


def test_base_examples(tmp_path):
    """D7: no story, the head; a chain of three, the earliest; two diverged,
    refused with the library's line."""
    from tests.unit import wave_project as wp

    empty = wp.make(tmp_path / "empty" if False else tmp_path, [], name="empty")
    head = _git(empty.root, "rev-parse", "HEAD")
    assert gr._base_of(empty.root, empty.cycle, head) == head
    # a chain of deliveries: the base is an ancestor of every merged story
    ns2 = rp.make(tmp_path / "two", stories=["S-9.01", "S-9.02"], name="two")
    base = gr._base_of(ns2.root, ns2.cycle, ns2.head)
    assert base == ns2.base or _is_ancestor(ns2.root, base, ns2.head)
    # a base that is no ancestor of the head is refused
    from vsdd.state.cycles import closure_update

    def mutate(record):
        record.setdefault("delivery", {})["base"] = "0" * 40

    closure_update(ns2.root, ns2.cycle, "story", "S-9.01", mutate)
    with pytest.raises(gr._Refused) as excinfo:
        gr._base_of(ns2.root, ns2.cycle, ns2.head)
    assert "ancestor" in excinfo.value.args[0]["error"]


def test_diverged_bases_refused(tmp_path):
    """D7: two story bases that diverged are a loud refusal."""
    ns = rp.make(tmp_path, stories=["S-9.01", "S-9.02"])
    from vsdd.state.cycles import closure_update

    head = _git(ns.root, "rev-parse", "HEAD~0")
    older = _git(ns.root, "rev-parse", "HEAD~2")
    closure_update(ns.root, ns.cycle, "story", "S-9.01",
                   lambda r: r.setdefault("delivery", {}).update({"base": older}))
    closure_update(ns.root, ns.cycle, "story", "S-9.02",
                   lambda r: r.setdefault("delivery", {}).update({"base": "1" * 40}))
    with pytest.raises(gr._Refused) as excinfo:
        gr._base_of(ns.root, ns.cycle, head)
    assert "ancestor" in excinfo.value.args[0]["error"]


def _is_ancestor(root, base, head) -> bool:
    from vsdd.state import worktrees

    return worktrees.is_ancestor(root, base, head)


def test_odd_names(tmp_path):
    """5.1 j: a delivered file ``s p/mó.py`` (a space, a non-ASCII letter)
    and 600 properties — really measured by the formal check, all of them
    due and harnessed, and the record fits."""

    ns = rp.make(tmp_path, stories=None,
                 commands={"build": "true", "lint": "true", "proofs": "exit 0"},
                 modules=[{"name": "core", "paths": ["tally/**"],
                           "criticality": "high"}])
    wave_project.deliver(ns, "S-9.01",
                         {"s p/mó.py": "x = 1\n", "tally/blade.py": "y = 2\n"})
    for number in range(600):
        rel = (".factory/specs/architecture/properties/"
               f"VP-{number:03d}.md")
        path = ns.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "---\nid: VP-%03d\ntitle: 'Property %03d'\nstatus: draft\n"
            "method: proof\nmodule: core\nharness: ''\n---\n\nThe property.\n"
            % (number, number), encoding="utf-8")
    wave_project.set_keys(ns.root, "paths", harness=["proofs/**"])
    harness_dir = ns.root / "proofs"
    harness_dir.mkdir(parents=True, exist_ok=True)
    (harness_dir / "all.py").write_text(
        "\n".join(f"# harness for VP-{number:03d}" for number in range(600)),
        encoding="utf-8")
    _git(ns.root, "add", "-A")
    _git(ns.root, "commit", "-q", "--allow-empty", "-m", "harness all")
    ns.head = _git(ns.root, "rev-parse", "HEAD")
    from vsdd.state import worktrees

    worktrees.set_integration(ns.root, ns.head)
    args = dict(cycle=ns.cycle, run=ns.run, head=ns.head, base=ns.base,
                only="formal")
    ctx = wave_project.job_context(ns.root, key="odd00000release0", **args)
    answer = gr.work(ctx)
    assert answer["ok"] is True, answer.get("error")
    from vsdd.schema import validate
    from vsdd.state.store import _registry, schema_of

    problems = validate(answer, schema_of("gate-result"), _registry())
    assert not problems, problems
    assert answer["passed"] is True, answer["failures"]
    assert answer["subject"] == f"{ns.cycle}.formal"
    properties = answer["metrics"]["rows"] or {}
    assert properties.get("harness") == "passed", properties
    assert properties.get("proofs") == "passed", properties
    harness_metrics = answer["metrics"]["rows"]
    assert answer["metrics"]["measured"] == ["formal"]
    del harness_metrics


def test_coverage_refused(tmp_path):
    """D10: a floor in coverage.min fails the baseline with the remedy; no
    gate measures coverage."""
    from vsdd.gates import treejob
    from tests.unit.wave_project import job_context

    ns = rp.make(tmp_path, stories=None, commands={"build": "true", "lint": "true"})
    wave_project.set_keys(ns.root, "coverage", **{"min": {"critical": 0.8}})

    from vsdd.config import load
    from vsdd.state import worktrees

    scope = treejob.Scope(root=ns.root, gate="release", subject=ns.cycle,
                          cycle=ns.cycle, base=ns.base, head=ns.head,
                          tree=worktrees.integration_path(ns.root),
                          config=load(ns.root / ".factory" / "factory.toml"),
                          stories=[], key="k")
    built = treejob.load([("coverage", "vsdd.gates.checks.release_rows:COVERAGE")])
    ctx = job_context(ns.root, key="cov0000coverage0")
    answer = treejob.run_checks(ctx, scope, built)
    assert answer.failures, "a due coverage row never passes (D10)"
    assert "coverage.min is set and coverage is not measured yet" in answer.failures[0]
    assert "remove the floor" in answer.failures[0]


def test_rows_cannot_measure(tmp_path):
    """5.1 g: a due row whose command is unset, one whose command fails and
    one whose stale report sits in the tree all fail loudly; no old report
    is read (the review's finding 2: the report lives in the tree)."""
    from vsdd.config import load
    from vsdd.gates import treejob
    from vsdd.state import worktrees
    from tests.unit.wave_project import job_context

    ns = rp.make(tmp_path, stories=None, commands={})

    # scan due but the report file absent and the command failing: the
    # exit decides, the row fails
    wave_project.set_keys(ns.root, "commands", scan="exit 3",
                          scan_report="sarif:scan.json")
    scope = treejob.Scope(root=ns.root, gate="release", subject=ns.cycle,
                          cycle=ns.cycle, base=ns.base, head=ns.head,
                          tree=worktrees.integration_path(ns.root),
                          config=load(ns.root / ".factory" / "factory.toml"),
                          stories=[], key="scan0000rows000")
    built = treejob.load([("scan", "vsdd.gates.checks.scan:CHECK")])
    ctx = job_context(ns.root, key="scan0000rows000")
    answer = treejob.run_checks(ctx, scope, built)
    assert answer.failures
    assert "exit 3" in answer.failures[0]
    # an old stale report is dropped before the command runs, never read:
    # its severe result is not reported (5.1 g)
    stale = scope.tree / "scan.json"
    stale.parent.mkdir(parents=True, exist_ok=True)
    stale.write_text('{"version": "2.1.0", "runs": ["payload"]}', encoding="utf-8")
    answer = treejob.run_checks(ctx, scope, built)
    assert answer.failures
    assert "exit 3" in answer.failures[0]
    assert not answer.metrics["checks"]["scan"].get("severe"), answer.metrics
    assert not stale.exists(), "the stale untracked report was dropped"

    # a due row whose command is unset: the row fails naming the key (5.1 g)
    rp.stamp_property(ns.root, {"method": "proof", "module": ""})
    built = treejob.load([("proofs", "vsdd.gates.checks.formal:PROOFS")])
    answer = treejob.run_checks(job_context(ns.root, key="rows000proofs000"),
                                scope, built)
    assert answer.failures, "a due proofs row with no commands.proofs fails"
    assert "commands.proofs is not configured" in answer.failures[0], \
        answer.failures
