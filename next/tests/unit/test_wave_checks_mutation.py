"""The mutation check (plan wave-checks.md, tests T11 to T20): the worked
examples of sentence 2, the due rule, the placeholder and its remedy, the
old report, the unmapped source file, spaces and non-ASCII, the leftovers,
the dependencies that leave, and the ``scores`` promise."""

import json
from pathlib import Path

import pytest

from tests.unit import wave_checks_project as sample
from tests.unit.gate_project import STORY
from vsdd.gates import treejob
from vsdd.gates.checks import mutation
from vsdd.state import worktrees
from vsdd.state.worktrees import WorktreeError

MAP = [
    {"name": "tally", "paths": ["tally/*"], "criticality": "medium"},
    {"name": "core", "paths": ["src/*"], "criticality": "high"},
]


def _printer(payload) -> str:
    return "printf '%s' '" + json.dumps(payload) + "' > {report}"


def _files(**per_file) -> dict:
    return {"files": {name: {"mutants": [{"status": one} for one in statuses]}
                      for name, statuses in per_file.items()}}


def _run_mutation(tmp_path, name, *, command, modules=MAP, changes=None, payload=None):
    """The sample whose mutation command first copies the test's report to
    ``{report}``: ``command`` may hold ``{report-src}`` for the report the
    test wrote, beside the gate's ``{report}``."""
    if payload is not None:
        source = Path(tmp_path) / name / "report-source.json"
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_text(json.dumps(payload), encoding="utf-8")
        command = command.replace("{report-src}", f"'{source}'")
    return sample.project(tmp_path / name, commands={"mutation": command},
                          modules=modules, changes=changes)


def _verdicts(measured) -> dict:
    """The metrics of a measured run: a check that could not measure answers
    no ``modules`` at all."""
    return measured.metrics["checks"]["mutation"].get("modules", {})


def test_worked_examples(tmp_path):
    """T11: the table of plan 7 — verdicts by hand, the float traps exact."""
    medium = [{"name": "tally", "paths": ["tally/*"], "criticality": "medium"}]
    high = [{"name": "core", "paths": ["src/*"], "criticality": "high"}]
    low = [{"name": "tally", "paths": ["tally/*"], "criticality": "low"}]
    cases = [
        ("at the limit", medium, "tally", "tally/blade.py",
         ["Killed"] * 8 + ["Survived"] * 2, "passed"),
        ("under", medium, "tally", "tally/blade.py",
         ["Killed"] * 7 + ["Survived"] * 3, "under"),
        ("rounding would pass", high, "core", "src/core.py",
         ["Killed"] * 179 + ["Survived"] * 21, "under"),
        ("timeout is detected", low, "tally", "tally/blade.py",
         ["Killed"] * 6 + ["Timeout"] + ["Survived"] * 3, "passed"),
        ("no coverage is valid", high, "core", "src/core.py",
         ["Killed"] * 19 + ["NoCoverage"], "passed"),
        ("dead statuses count nowhere", medium, "tally", "tally/blade.py",
         ["Killed"] * 8 + ["Survived"] * 2 + ["CompileError"] * 5 + ["Ignored"] * 3,
         "passed"),
        ("touched, nothing in the report", medium, "tally", "tally/blade.py",
         [], "unscored"),
        ("a mutant not run", medium, "tally", "tally/blade.py",
         ["Killed"] * 9 + ["Pending"], "unscored"),
        ("untouched is not judged", medium, "tally", "tally/blade.py",
         [], "passed"),
        ("the float trap", medium, "tally", "tally/blade.py",
         ["Killed"] * 7 + ["Survived"] * 43, "passed"),
    ]
    for index, (label, modules, module, changed_file, statuses, want) in enumerate(cases):
        changes = {STORY: {changed_file: "x = 1\n"}}
        if label == "touched, nothing in the report":
            ns = sample.project(tmp_path / f"ex{index}", commands={"mutation": "true {report}"},
                                modules=modules, changes=changes)
        elif label == "untouched is not judged":
            # the range changes a file of another module: the judged one is not
            ns = _run_mutation(tmp_path / f"ex{index}", f"ex{index}",
                               command="cp {report-src} {report}",
                               modules=[medium[0], high[0]],
                               changes={STORY: {"src/core.py": "x = 1\n"}},
                               payload=_files(**{"src/core.py": ["Killed"] * 10,
                                                 "tally/blade.py": ["Survived"] * 10}))
            measured = sample.run(ns, only="mutation")
            row = _verdicts(measured)[module]
            assert row["verdict"] == want and measured.passed, (label, _verdicts(measured))
            continue
        else:
            ns = _run_mutation(tmp_path / f"ex{index}", f"ex{index}",
                               command="cp {report-src} {report}", changes=changes,
                               modules=modules, payload=_files(**{changed_file: statuses}))
        if label == "the float trap":
            # the worked example's rate is 0.14 at n = 50, where a float
            # multiply goes wrong and the exact fraction does not
            config_path = ns.root / ".factory" / "factory.toml"
            seeded = config_path.read_text()
            if "kill_rate" in seeded:
                assert "medium = 0.8\n" in seeded
                seeded = seeded.replace("medium = 0.8\n", "medium = 0.14\n")
            else:
                assert "[mutation]" in seeded
                seeded = seeded.replace(
                    "[mutation]", "[mutation]\nkill_rate = { medium = 0.14 }", 1)
            config_path.write_text(seeded)
            from vsdd.config import load

            ns.scope.config = load(config_path)
        measured = sample.run(ns, only="mutation")
        row = _verdicts(measured).get(module)
        if row is None:  # the check could not measure: no module was judged
            assert want == "unscored" and not measured.passed, (label, measured.failures)
            continue
        assert row["verdict"] == want, (label, _verdicts(measured), measured.failures)
        if want == "under":
            assert not measured.passed, (label, measured.failures)
        if want == "passed" and label != "touched, nothing in the report":
            assert row["score"] is not None, row

    # two touched, one under: one failure line, one finding
    payload = _files(
        **{"tally/blade.py": ["Killed"] * 7 + ["Survived"] * 3,
           "src/core.py": ["Killed"] * 10})
    ns = _run_mutation(tmp_path / "two", "two", command="cp {report-src} {report}",
                       payload=payload,
                       changes={STORY: {"tally/blade.py": "x = 1\n",
                                        "src/core.py": "y = 2\n"}})
    measured = sample.run(ns, only="mutation")
    assert not measured.passed
    assert len(measured.failures) == 1, measured.failures
    assert len(measured.findings) == 1, measured.findings

    # exit 2 and a report of 10 Killed: the report decides, the exit is 2
    ns = _run_mutation(tmp_path / "exit2", "exit2",
                       command="cp {report-src} {report}; exit 2",
                       payload=_files(**{"tally/blade.py": ["Killed"] * 10}),
                       changes={STORY: {"tally/blade.py": "x = 1\n"}})
    measured = sample.run(ns, only="mutation")
    assert measured.passed, measured.failures
    assert measured.metrics["checks"]["mutation"]["exit"] == 2


def test_due_rule(tmp_path):
    """T12: rows 1, 3 and 5 of 5.1, and U5 — the check is due when the
    range changed a file of a module; it is not due when the command is
    unset or the range changed no module's file and no source file."""
    changes = {STORY: {"tally/blade.py": "x = 1\n"}}

    ns = sample.project(tmp_path / "unset", modules=MAP)
    measured = sample.run(ns, only="mutation")
    assert measured.metrics["skipped"]["mutation"] == "commands.mutation is not configured"

    ns = sample.project(tmp_path / "nomap", commands={"mutation": "true {report}"},
                        changes=changes)  # no module map at all
    marker = ns.root / "mutation-ran"
    ns.scope.config = _reloaded(ns.root,
                                mutation=f"touch '{marker}' && true {{report}}")
    measured = sample.run(ns, only="mutation")
    assert "mutation" not in measured.metrics["skipped"]
    assert not measured.passed  # due, and the map's absence fails it loud
    assert any("cannot be read" in one for one in measured.failures)
    assert not marker.exists()  # WR-wave-checks-6: no map, no run command

    ns = sample.project(tmp_path / "nochanges", commands={"mutation": "true"},
                        modules=MAP)  # delivered empty: no changed file
    measured = sample.run(ns, only="mutation")
    assert measured.metrics["skipped"]["mutation"] == "the range changed no file of a module"

    ns = sample.project(tmp_path / "testonly", commands={"mutation": "true"},
                        modules=MAP, changes={STORY: {"tests/test_x.py": "def test_x(): pass\n"}})
    measured = sample.run(ns, only="mutation")
    assert measured.metrics["skipped"]["mutation"] == "the range changed no file of a module"

    ns = sample.project(tmp_path / "due", commands={"mutation": "true"}, modules=MAP,
                        changes=changes)
    measured = sample.run(ns, only="mutation")
    assert "mutation" not in measured.metrics["skipped"]


def test_placeholder_and_remedy(tmp_path):
    """T13 (R4): a command without ``{report}`` fails with the remedy line
    and the command is not run (WR-wave-checks-6); it passes once the remedy
    is applied."""
    changes = {STORY: {"tally/blade.py": "x = 1\n"}}
    ns = sample.project(tmp_path / "raw", commands={"mutation": "true"}, modules=MAP,
                        changes=changes)
    marker = ns.root / "mutation-ran"
    ns.scope.config = _reloaded(ns.root, mutation=f"touch '{marker}'; true")
    measured = sample.run(ns, only="mutation")
    assert measured.failures == [
        "mutation: commands.mutation does not name {report}: put {report}, unquoted, "
        "where the command takes the path of its report"], measured.failures
    assert not marker.exists()  # WR-wave-checks-6: no {report}, no run
    payload = _files(**{"tally/blade.py": ["Killed"] * 10})
    source = sample.write_report(ns.root, payload)
    ns.scope.config = _reloaded(ns.root, mutation=f"cp '{source}' {{report}}")
    measured = sample.run(ns, only="mutation")
    assert measured.passed, measured.failures


def test_no_report_and_old_report(tmp_path):
    """T14 (R5): ``true`` as the command fails; a passing report planted at
    the path is not read — step (a) removed it first."""
    changes = {STORY: {"tally/blade.py": "x = 1\n"}}
    ns = sample.project(tmp_path / "nosrc", commands={"mutation": "true {report}"},
                        modules=MAP, changes=changes)
    tmp = ns.root / ".factory" / "local" / "tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    planted = tmp / "wave0000checks00.mutation.json"
    planted.write_text(json.dumps(_files(**{"tally/blade.py": ["Killed"] * 10})))
    measured = sample.run(ns, only="mutation")
    assert not planted.exists()  # the old report was removed before the run
    assert measured.failures == ["mutation: the command wrote no report (exit 0)"]
    assert not measured.passed


def test_source_file_in_no_module(tmp_path):
    """T15 (R6): a changed source file in no module fails; it passes once the
    file is in a module."""
    changes = {STORY: {"tools/edge.py": "x = 1\n"}}
    ns = sample.project(tmp_path / "unmapped", commands={"mutation": "true"},
                        modules=MAP, changes=changes)
    payload = _files(**{"tools/edge.py": ["Killed"] * 10})
    source = sample.write_report(ns.root, payload)
    ns.scope.config = _reloaded(ns.root, mutation=f"cp '{source}' {{report}}")
    measured = sample.run(ns, only="mutation")
    assert not measured.passed
    assert any("changed source files are in no module" in one
               for one in measured.failures), measured.failures
    assert any(one["category"] == "traceability" for one in measured.findings)
    assert "tools/edge.py" in measured.metrics["checks"]["mutation"]["unmapped"]

    other = sample.project(
        tmp_path / "mapped", commands={"mutation": "true {report}"},
        modules=MAP + [{"name": "edge", "paths": ["tools/edge.py"],
                        "criticality": "low"}],
        changes=changes)
    other.scope.config = _reloaded(other.root, mutation=f"cp '{source}' {{report}}")
    measured = sample.run(other, only="mutation")
    assert measured.passed, measured.failures


def test_space_and_non_ascii(tmp_path):
    """T16 (U4, row 10): a space, a non-ASCII letter and a bracket in the
    project's path and the source file are read as text."""
    changes = {STORY: {"tally/teil énérgo [x].py": "x = 1\n"}}
    modules = [{"name": "tél ly", "paths": ["tally/*"], "criticality": "medium"}]
    payload = _files(**{"tally/teil énérgo [x].py": ["Killed"] * 10})
    ns = sample.project(tmp_path / "proj é space", commands={"mutation": "true"},
                        modules=modules, changes=changes, name="nàme é")
    source = sample.write_report(ns.root, payload)
    ns.scope.config = _reloaded(ns.root, mutation=f"cp '{source}' {{report}}")
    measured = sample.run(ns, only="mutation")
    assert measured.passed, measured.failures
    assert _verdicts(measured)["tél ly"]["verdict"] == "passed"


def test_leftovers(tmp_path):
    """T18 (5.2): after a real leftover tree of this job key and a partial
    report the run passes; no report and no ``_tmp-mutation-*`` is left."""
    changes = {STORY: {"tally/blade.py": "x = 1\n"}}
    ns = sample.project(tmp_path / "leftover", commands={"mutation": "true"},
                        modules=MAP, changes=changes)
    leaked = worktrees.detached(ns.root, ns.scope.head, "mutation-wave0000checks00")
    leaked.__enter__()  # abandoned on purpose: the next run removes it
    partial = ns.root / ".factory" / "local" / "tmp" / "wave0000checks00.mutation.json"
    partial.parent.mkdir(parents=True, exist_ok=True)
    partial.write_text("{\"files\": {")  # a partial report of a killed run
    payload = _files(**{"tally/blade.py": ["Killed"] * 10})
    source = sample.write_report(ns.root, payload)
    ns.scope.config = _reloaded(ns.root, mutation=f"cp '{source}' {{report}}")
    measured = sample.run(ns, only="mutation")
    assert measured.passed, measured.failures
    assert not partial.exists()
    left = list((ns.root / ".worktrees").glob("_tmp-mutation-*"))
    assert left == [], left


def test_dependencies_leave(tmp_path, monkeypatch):
    """T19 (row 4): a git fault and the time limit leave the check — the
    row never swallows them; a range git cannot list is a cannot-measure
    with its finding (WR-wave-checks-2), never an empty range that passes."""
    from vsdd.state import verdicts

    ns = sample.project(tmp_path / "leave", commands={"mutation": "true"}, modules=MAP,
                        changes={STORY: {"tally/blade.py": "x = 1\n"}})
    monkeypatch.setattr(verdicts, "changed_files",
                        lambda *a, **k: (_ for _ in ()).throw(
                            WorktreeError(1, "git cannot list the range")))
    with pytest.raises(WorktreeError):
        mutation.CHECK.due(ns.scope)

    monkeypatch.setattr(verdicts, "changed_files", lambda *a, **k: None)
    assert mutation.CHECK.due(ns.scope) == ""  # due: the judge fails loud
    with pytest.raises(mutation.Unmeasured) as excinfo:
        mutation.scores(ns.scope, {})
    assert isinstance(excinfo.value, mutation.Unmeasured)

    # WR-wave-checks-2, with a real git fault and a passing report: git that
    # cannot list the range fails the check with its finding
    ranged = sample.project(tmp_path / "range", commands={"mutation": "true"},
                            modules=MAP, changes={STORY: {"tally/blade.py": "x = 1\n"}})
    payload = _files(**{"tally/blade.py": ["Killed"] * 10})
    source = sample.write_report(ranged.root, payload)
    ranged.scope.config = _reloaded(ranged.root, mutation=f"cp '{source}' {{report}}")
    ranged.scope.base = "0" * 40  # no such commit: git cannot list the range
    measured = sample.run(ranged, only="mutation")
    assert not measured.passed, measured.metrics
    assert any("cannot be listed" in one for one in measured.failures), measured.failures
    finding = measured.findings[0]
    assert (finding["category"], finding["scope"], finding["owner"]) == \
        ("test", "integration", "verifier"), finding


def test_report_keys_resolve_in_the_command_s_tree(tmp_path):
    """WR-wave-checks-1 (U7 through the frame): the report's absolute keys
    are read under the tree the command ran in — the mutation row's own tree
    — so a report written there is read; stamped with the integration tree
    instead, the same report is refused."""
    changes = {STORY: {"tally/blade.py": "x = 1\n"}}
    ns = sample.project(tmp_path / "owntree", commands={"mutation": "true"},
                        modules=MAP, changes=changes)
    payload = _files(**{"MUTROOT/tally/blade.py": ["Killed"] * 10})
    source = sample.write_report(ns.root, payload)
    ns.scope.config = _reloaded(
        ns.root,
        mutation=f"sed \"s|MUTROOT|$(pwd)|\" '{source}' > {{report}}")
    measured = sample.run(ns, only="mutation")
    assert measured.passed, measured.failures
    verdicts = measured.metrics["checks"]["mutation"]["modules"]
    assert verdicts["tally"]["verdict"] == "passed", verdicts


def test_metrics_keep_every_module(tmp_path):
    """WR-wave-checks-10: ``metrics.modules`` holds every module of the map,
    touched or not; the unmapped changed paths ride beside them, at most 20,
    sorted."""
    modules = [{"name": f"m{index:02d}", "paths": [f"m{index:02d}/*"],
                "criticality": "medium"} for index in range(25)]
    changes = {STORY: {"m00/a.py": "x = 1\n",
                       **{f"tools/u{index:02d}.py": "x = 1\n" for index in range(25)}}}
    payload = _files(**{f"m{index:02d}/f.py": ["Killed"] * 10 for index in range(25)})
    ns = _run_mutation(tmp_path, "many-modules", command="cp {report-src} {report}",
                       modules=modules, changes=changes, payload=payload)
    measured = sample.run(ns, only="mutation")
    metrics = measured.metrics["checks"]["mutation"]
    assert len(metrics["modules"]) == 25, metrics
    assert "m24" in metrics["modules"]  # the module over the cap of the old build
    assert metrics["modules"]["m00"]["verdict"] == "passed"
    unmapped = metrics["unmapped"]
    assert len(unmapped) == 20 and unmapped == sorted(unmapped), unmapped
    assert "tools/u24.py" not in unmapped and "tools/u00.py" in unmapped
    assert not measured.passed  # the unmapped source files fail the check


def test_unremovable_old_report_fails(tmp_path, monkeypatch):
    """WR-wave-checks-12 (3): an old report that cannot be removed is a
    cannot-measure — one failure of the check's own, within the cap, and one
    verifier finding — never a stale report silently read, and never a crash
    of ``commands`` the frame answers with a failure that has no finding.
    WR-wave-checks-C2-1 (2): the line is fitted by the check's own helper —
    a report path that alone pushes the line past the lowered cap leaves the
    line within it, headed, and naming the file, which a cut by the cap
    alone would not."""
    from vsdd.gates import gatelib
    from vsdd.gates.gatelib import FAILURE_LENGTH

    ns = sample.project(tmp_path / "stuck", commands={"mutation": "true {report}"},
                        modules=MAP, changes={STORY: {"tally/blade.py": "x = 1\n"}})
    deep = "/".join(f"directory-{number:02d}" for number in range(30))
    stuck_dir = ns.root / ".factory" / "local" / "tmp-stuck" / deep
    stuck_dir.mkdir(parents=True, exist_ok=True)
    planted = stuck_dir / "wave0000checks00.mutation.json"
    planted.write_text(json.dumps(_files(**{"tally/blade.py": ["Killed"] * 10})))
    assert len("mutation: the old report cannot be removed: no command ran and "
               "one still lies at") + 1 + len(str(planted)) > 250  # past the cap
    monkeypatch.setattr(gatelib, "FAILURE_LENGTH", 250)
    monkeypatch.setattr(
        mutation, "report_path",
        lambda scope: stuck_dir / f"{scope.key}.mutation.json")
    stuck_dir.chmod(0o555)  # the unlink in step (a) fails
    try:
        measured = sample.run(ns, only="mutation")
    finally:
        stuck_dir.chmod(0o755)
    assert not measured.passed, measured.metrics
    assert len(measured.failures) == 1, measured.failures
    assert measured.failures[0].startswith("mutation: "), measured.failures
    assert "cannot be removed" in measured.failures[0], measured.failures
    assert len(measured.failures[0]) <= FAILURE_LENGTH, measured.failures
    assert measured.failures[0].endswith(".mutation.json"), measured.failures
    assert len(measured.findings) == 1, measured.findings
    made = measured.findings[0]
    assert (made["category"], made["scope"], made["owner"]) == \
        ("test", "integration", "verifier"), made


def test_path_class_fault_is_a_finding_not_a_crash(tmp_path, monkeypatch):
    """WR-wave-checks-12 (4): a fault out of ``path_class`` — a configuration
    or class table it cannot read — is answered loud by the due rule and by
    the judge alike: the due rule keeps the check due, the judge fails with
    the source-class finding, and neither is a crash the frame reports with a
    failure that carries no finding. ``path_class`` is patched on the real
    ``vsdd.project`` module, which the check imports at call time."""
    import vsdd.project

    def broken(path, *, root=None, config=None):
        raise ValueError("the classes' precedence cannot be read")

    ns = _run_mutation(tmp_path, "classfault", command="cp {report-src} {report}",
                       payload=_files(**{"tally/blade.py": ["Killed"] * 10}),
                       changes={STORY: {"tools/edge.py": "x = 1\n"}})
    monkeypatch.setattr(vsdd.project, "path_class", broken)
    measured = sample.run(ns, only="mutation")
    assert not measured.passed, measured.metrics
    assert measured.failures == [
        "mutation: the source class cannot be told: the classes' precedence cannot be read"
    ], measured.failures
    made = measured.findings[0]
    assert (made["category"], made["scope"], made["owner"]) == \
        ("traceability", "spec", "architect"), made


def test_unknown_criticality_is_no_default_pass(tmp_path, monkeypatch):
    """WR-wave-checks-12 (5): a criticality with no kill rate is a
    cannot-measure (``module-map``), never a threshold of 0.0 that passes
    every module."""
    ns = _run_mutation(tmp_path, "nocrit", command="cp {report-src} {report}",
                       payload=_files(**{"tally/blade.py": ["Killed"] * 10}),
                       changes={STORY: {"tally/blade.py": "x = 1\n"}})
    from vsdd.gates.checks.modules import Module

    monkeypatch.setattr(
        mutation.modules, "read",
        lambda root: (Module("tally", ("tally/*",), "immense"),))
    measured = sample.run(ns, only="mutation")
    assert not measured.passed, measured.metrics
    assert any("no kill rate" in one for one in measured.failures), measured.failures
    finding = measured.findings[0]
    assert finding["spec_ref"] == "module-map", finding


def test_scores(tmp_path):
    """T20 (3.6): ``scores`` answers every module of the map, touched or
    not, and raises ``Unmeasured`` with a report missing; the report
    survives ``scores`` (WR-wave-checks-15: only the judge consumes it)."""
    changes = {STORY: {"tally/blade.py": "x = 1\n"}}
    ns = sample.project(tmp_path / "scores", commands={"mutation": "true {report}"},
                        modules=MAP, changes=changes)
    payload = _files(**{"tally/blade.py": ["Killed"] * 6,
                        "src/core.py": ["Survived"] * 4})
    scope = ns.scope
    ran = {"mutation": treejob.Ran(0, 0.1, "", str(scope.tree))}
    with pytest.raises(mutation.Unmeasured) as excinfo:
        mutation.scores(scope, ran)
    assert excinfo.value.clause == "no-report"
    assert excinfo.value.lines[0].startswith("mutation: the command wrote no report")
    path = mutation.report_path(scope)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")
    pairs = mutation.scores(scope, ran)
    assert pairs == {"tally": (6, 6), "core": (0, 4)}, pairs
    assert path.exists()  # WR-wave-checks-15: scores reads, it never unlinks


def _reloaded(root, **commands):
    from tests.unit import wave_project as wp

    wp.set_keys(root, "commands", **commands)
    from vsdd.config import load

    return load(Path(root) / ".factory" / "factory.toml")
