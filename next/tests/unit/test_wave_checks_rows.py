"""The rows of the wave-checks package (plan wave-checks.md 3.1, 3.3, 3.5,
tests T1 to T4): the table, the outcome contract on every path, the finding
table, and the unsafe key that touches nothing."""

import json
import shlex
from pathlib import Path

import pytest

from tests.unit import wave_checks_project as sample
from tests.unit.gate_project import STORY
from vsdd.gates import checks, gate_wave, treejob
from vsdd.gates.checks import mutation as mutation_check
from vsdd.schema import validate
from vsdd.state.store import StoreRefused, _registry, schema_of

MAP = [{"name": "tally", "paths": ["tally/*"], "criticality": "medium"}]
UNDER_REPORT = {"files": {"tally/blade.py": {"mutants": (
    [{"status": "Killed"}] * 7 + [{"status": "Survived"}] * 3)}}}
UNSCORED_REPORT = {"files": {"tally/blade.py": {"mutants": (
    [{"status": "Killed"}] * 9 + [{"status": "Pending"}])}}}
BAD_STATUS_REPORT = {"files": {"tally/blade.py": {"mutants": [{"status": "Zapped"}]}}}
EDGE_REPORT = {"files": {"tools/edge.py": {"mutants": [{"status": "Killed"}] * 10}}}


def _printer(payload: dict) -> str:
    """A fake mutation tool: write the payload at ``{report}`` and exit 0.
    The JSON is compact, so the repro line of a finding, which carries the
    command, stays within the finding's repro cap (WR-wave-checks-C1-1)."""
    return "printf '%s' '" + json.dumps(payload, separators=(",", ":")) + "' > {report}"


def test_rows():
    """T2: ``ROWS`` names are ``NAMES`` in order and load through
    ``TJ.load``; the three lines stand between the markers of
    ``gate_wave.CHECKS``, after ``build``."""
    loaded = treejob.load(checks.ROWS)
    assert [one.name for one in loaded] == list(checks.NAMES)
    assert checks.NAMES == ("mutation", "fidelity", "ui")
    source = Path(gate_wave.__file__).read_text(encoding="utf-8")
    table = source[source.index("CHECKS = ("):]
    block = table.split("# >>> wave checks")[1].split("# <<< wave checks")[0]
    for name in checks.NAMES:
        assert f'("{name}", "vsdd.gates.checks.{name}:CHECK"),' in block, block
    names = [name for name, _row in gate_wave.CHECKS]
    tail = names[names.index("mutation"):]
    assert tail[:3] == ["mutation", "fidelity", "ui"]
    assert names.index("build") < names.index("mutation")


def test_path_table(tmp_path):
    """T1: every check on every path of 3.3 and 5.1 — the outcome's keys and
    types, failures and findings together, each finding valid against the
    finding schema, severe, placed."""
    ui_shapes = [
        ("ui not due", dict()),
        ("ui due and unset", dict(story_fields={"ui": "true"})),
        ("ui measured, passed", dict(commands={"ui_check": "true"},
                                     story_fields={"ui": "true"})),
        ("ui measured, failed", dict(commands={"ui_check": "exit 3"},
                                     story_fields={"ui": "true"})),
    ]
    for label, kwargs in ui_shapes:
        ns = sample.project(tmp_path / f"ui-{label.replace(' ', '-')}",
                            modules=MAP, **kwargs)
        measured = sample.run(ns, only="ui")
        if label == "ui not due":
            reason = measured.metrics["skipped"]["ui"]
            assert reason == "no story of the wave has ui", reason
            continue
        if label == "ui due and unset":
            assert "ui" not in measured.metrics["skipped"], measured.metrics
        assert not measured.passed or label == "ui measured, passed", measured.metrics
        row = measured.metrics["checks"]["ui"]
        assert isinstance(row["passed"], bool), row
        assert isinstance(row["seconds"], float), row
        assert isinstance(row["exit"], int), row
        assert bool(measured.failures) == bool(measured.findings), (label, measured)
        schema, registry = schema_of("finding"), _registry()
        for one in measured.findings:
            assert validate(one, schema, registry) == [], one
            assert one["severity"] == "high", one
            assert one["location"]["path"], one

    mutation_shapes = [
        ("mutation cannot measure", dict(commands={"mutation": "true"})),
        ("mutation unconfigured", dict()),
    ]
    for label, kwargs in mutation_shapes:
        ns = sample.project(tmp_path / f"mut-{label.replace(' ', '-')}", modules=MAP,
                            changes={STORY: {"tally/blade.py": "x = 1\n"}}, **kwargs)
        measured = sample.run(ns, only="mutation")
        if label == "mutation unconfigured":
            assert measured.metrics["skipped"]["mutation"] == \
                "commands.mutation is not configured"
            continue
        assert not measured.passed, measured.metrics
        assert measured.failures and measured.findings, measured.metrics
        row = measured.metrics["checks"]["mutation"]
        assert isinstance(row["passed"], bool) and isinstance(row["exit"], int), row
        schema, registry = schema_of("finding"), _registry()
        for one in measured.findings:
            assert validate(one, schema, registry) == [], one


@pytest.mark.parametrize("root_name", ["plain", "a project"])
def test_finding_table(tmp_path, root_name, monkeypatch):
    """T3: 3.5 — each case's category, level, owner, path and exact line,
    every failure line within ``FAILURE_LENGTH`` and every repro free of a
    literal ``{report}`` (WR-wave-checks-13). Run once more with a project
    root that holds a space (WR-wave-checks-C1-1, U4): a repro is a line a
    person or an agent pastes, so it survives such a root."""
    under_line = ("mutation: module tally (medium) kill rate 0.7 is under 0.8: "
                  "7 of 10 mutants detected")
    unscored_line = ("mutation: module tally was touched and has no kill rate: "
                     "9 valid mutants, 1 not run")
    no_report_line = "mutation: the command wrote no report (exit 0)"
    unreadable_line = "mutation: the report cannot be read: "
    placeholder_line = ("mutation: commands.mutation does not name {report}: put {report}, "
                        "unquoted, where the command takes the path of its report")
    map_line = "mutation: the module map "  # the path the reader names, absolute
    unmapped_line = ("mutation: 1 changed source files are in no module: tools/edge.py")
    failed_line = "ui: commands.ui_check failed (exit 3)"
    unset_line = ("ui: commands.ui_check is not configured, and the check is due: "
                  "set it in .factory/factory.toml")
    component_line = "ui: a [[component]] sets commands.ui_check: component commands are not built"
    map_path = ".factory/specs/architecture/modules.toml"
    map_utf8_line = "mutation: the module map "  # the path the reader names, absolute
    cases = [
        ("under", "under", under_line, ("test", "integration", "test-writer"), "tally/blade.py"),
        ("unscored", "unscored", unscored_line,
         ("test", "integration", "verifier"), ".factory/factory.toml"),
        ("no report", "none", no_report_line,
         ("test", "integration", "verifier"), ".factory/factory.toml"),
        ("unreadable", "bad status", unreadable_line,
         ("test", "integration", "verifier"), ".factory/factory.toml"),
        ("placeholder", None, placeholder_line,
         ("spec", "spec", "architect"), ".factory/factory.toml"),
        ("map unreadable", None, map_line,
         ("traceability", "spec", "architect"), map_path),
        ("map not utf-8", None, map_utf8_line,
         ("traceability", "spec", "architect"), map_path),
        ("file in no module", None, unmapped_line,
         ("traceability", "spec", "architect"), map_path),
        ("command failed", None, failed_line,
         ("integration", "integration", "implementer"), ".factory/factory.toml"),
        ("due and unset", None, unset_line,
         ("spec", "spec", "architect"), ".factory/factory.toml"),
        ("component", None, component_line,
         ("spec", "spec", "architect"), ".factory/factory.toml"),
    ]
    commands = {
        "under": _printer(UNDER_REPORT),
        "unscored": _printer(UNSCORED_REPORT),
        "no report": "true {report}",  # names the report, writes nothing
        "unreadable": _printer(BAD_STATUS_REPORT),
        "placeholder": "true",
        "map unreadable": "true {report}",
        "map not utf-8": "true {report}",
        "file in no module": _printer(EDGE_REPORT),
    }
    for label, payload, line, fields, path in cases:
        if label in ("command failed", "due and unset", "component"):
            ns = sample.project(
                tmp_path / root_name / label.replace(" ", "-"),
                commands={} if label == "due and unset" else {"ui_check": "exit 3"
                                                              if label == "command failed"
                                                              else "true"},
                story_fields={"ui": "true"})
            if label == "component":
                config = ns.root / ".factory" / "factory.toml"
                config.write_text(config.read_text()
                                  + "\n[[component]]\nname = \"ui-kit\"\n"
                                    "[component.commands]\nui_check = \"make ui\"\n")
                from vsdd.config import load

                ns.scope.config = load(config)
            measured = sample.run(ns, only="ui")
        else:
            changed = {"tally/blade.py": "x = 1\n"}
            if label == "file in no module":
                changed = {"tools/edge.py": "x = 1\n"}
            ns = sample.project(
                tmp_path / root_name / label.replace(" ", "-"),
                commands={"mutation": commands[label]}, modules=MAP,
                changes={STORY: changed})
            if label == "map unreadable":
                (ns.root / sample.MAP_REL).write_text("broken toml [[[\n", encoding="utf-8")
            if label == "map not utf-8":
                (ns.root / sample.MAP_REL).write_bytes(b"[module]\nname = \xff\xfebroken\n")
            measured = sample.run(ns, only="mutation")
        assert not measured.passed, (label, measured.metrics)
        assert any(one.startswith(line) for one in measured.failures), \
            (label, measured.failures)
        finding = measured.findings[0]
        assert (finding["category"], finding["scope"], finding["owner"]) == fields, finding
        assert finding["location"]["path"] == path, finding
        from vsdd.gates.gatelib import FAILURE_LENGTH

        for failure in measured.failures:
            assert len(failure) <= FAILURE_LENGTH, (label, failure)
        assert "{report}" not in finding["repro"], (label, finding["repro"])
        if label == "unreadable":  # a refused report is kept for the person
            assert "it is kept at" in " ".join(measured.failures), measured.failures
        # WR-wave-checks-C1-1: a repro is a line a person or an agent pastes,
        # so it runs from any directory and survives a project path with a
        # space: shlex.split carries the root, tree or cwd it names as one
        # word equal to the absolute path, and the measured-run repro builds
        # a fresh tree per use from a mktemp template, never a fixed tree
        # name. The measured line's configured-command tail may be cut by the
        # finding's 800-character repro cap, so a measured repro is asserted
        # on the scaffold the builder composes, ahead of the command.
        if "worktree add" in finding["repro"]:
            scaffold = finding["repro"].split('&& cd "$T" &&')[0]
            words = shlex.split(scaffold)
            assert str(ns.root) in words, (label, finding["repro"], words)
            assert "mktemp -d" in finding["repro"], finding["repro"]
            template = f"{ns.root}/.worktrees/_repro-{ns.scope.key}.XXXXXX"
            assert any(one.startswith(template) for one in words), \
                (label, finding["repro"], words)
        else:
            words = shlex.split(finding["repro"])
            assert str(ns.root) in words or str(ns.scope.tree) in words, \
                (label, finding["repro"], words)
        if label == "map not utf-8":
            # WR-wave-checks-C1-2: the exact line, the fault the bare reason,
            # and the finding at the map itself
            from vsdd.gates.checks import modules as modules_reader

            with pytest.raises(modules_reader.ModuleMapError) as excinfo:
                modules_reader.read(ns.root)
            assert measured.failures == [
                f"mutation: the module map {ns.root / sample.MAP_REL} "
                f"cannot be read: {excinfo.value.fault}"], measured.failures

    # WR-wave-checks-C1-1, the three branches of the package's repro lines
    # the table above does not reach, each run under both roots: the range
    # git cannot list (mutation._repro_of, clause range), the source class
    # that cannot be told (_judge) and the due ui check whose command did
    # not run (command_row, judge with no entry in ran). Every one of them
    # is a line a person or an agent pastes: shlex.split carries the root,
    # tree or cwd it names as one word equal to the absolute path — a break
    # back to an unquoted f-string fails the 'a project' run.
    from vsdd.gates.checks import ui as ui_check
    import vsdd.project

    labelled = tmp_path / root_name

    ranged = sample.project(labelled / "range-cannot-be-listed",
                            commands={"mutation": _printer(UNDER_REPORT)},
                            modules=MAP, changes={STORY: {"tally/blade.py": "x = 1\n"}})
    ranged.scope.base = "0" * 40  # no such commit: git cannot list the range
    measured = sample.run(ranged, only="mutation")
    assert not measured.passed, measured.metrics
    assert any("cannot be listed" in one for one in measured.failures), measured.failures
    words = shlex.split(measured.findings[0]["repro"])
    assert str(ranged.root) in words, (measured.findings[0]["repro"], words)

    def broken(path, *, root=None, config=None):
        raise ValueError("the classes' precedence cannot be read")

    classes = sample.project(labelled / "source-class-cannot-be-told",
                             commands={"mutation": _printer(EDGE_REPORT)},
                             modules=MAP, changes={STORY: {"tools/edge.py": "x = 1\n"}})
    monkeypatch.setattr(vsdd.project, "path_class", broken)
    measured = sample.run(classes, only="mutation")
    monkeypatch.undo()
    assert measured.failures == [
        "mutation: the source class cannot be told: the classes' precedence cannot be read"
    ], measured.failures
    repro = measured.findings[0]["repro"]
    assert repro.startswith("vsdd -C "), repro
    words = shlex.split(repro)
    assert str(classes.root) in words, (repro, words)

    not_run = sample.project(labelled / "ui-command-not-run",
                             commands={"ui_check": "true"},
                             story_fields={"ui": "true"})
    outcome = ui_check.CHECK.judge(not_run.scope, {})
    assert outcome.failures == ["ui: the command did not run"], outcome.failures
    repro = outcome.findings[0]["repro"]
    assert repro.startswith("cd "), repro
    words = shlex.split(repro)
    assert str(not_run.scope.tree) in words, (repro, words)


def test_line_fits_when_the_kept_path_alone_passes_the_cap(tmp_path, monkeypatch):
    """T3, WR-wave-checks-13 (2): a report whose key is an absolute path
    outside the tree under a long directory makes the reason long, and a job
    key under a deep root makes the kept path long — alone longer than the
    cap. The line stays within ``FAILURE_LENGTH``, keeps its ``mutation:``
    head and names the kept file at its tail. At the real cap the case needs
    a kept path over about 380 characters, so the test lowers the cap: the
    shape it proves must not depend on the depth of the tester's temporary
    root."""
    from vsdd.gates import gatelib

    ns = sample.project(tmp_path / "long", commands={"mutation": "true {report}"},
                        modules=MAP, changes={STORY: {"tally/blade.py": "x = 1\n"}})
    deep = "/".join(f"directory-{number:02d}" for number in range(30))
    ns.scope.key = "job" + "k" * 197  # the kept path passes the lowered cap
    payload = {"files": {f"/{deep}/elsewhere.py": {"mutants": [{"status": "Killed"}]}}}
    path = mutation_check.report_path(ns.scope)
    assert len(str(path)) > 250  # the tail alone passes the lowered cap
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")
    monkeypatch.setattr(gatelib, "FAILURE_LENGTH", 250)
    ran = {"mutation": treejob.Ran(0, 0.1, "", str(ns.scope.tree))}
    outcome = mutation_check.CHECK.judge(ns.scope, ran)

    assert len(outcome.failures) == 1, outcome.failures
    line = outcome.failures[0]
    assert len(line) <= gatelib.FAILURE_LENGTH, (len(line), line)
    assert line.startswith("mutation: the report cannot be read: "), line
    assert "; it is kept at " in line, line
    assert line.endswith(".mutation.json"), line  # the kept file's name survives
    made = outcome.findings[0]
    assert (made["category"], made["scope"], made["owner"]) == \
        ("test", "integration", "verifier"), made


def test_line_keeps_its_head_when_the_room_is_five(tmp_path, monkeypatch):
    """T3, WR-wave-checks-C2-1 (1): a kept path that leaves the line a few
    characters of room — five here, not a negative room — still leaves the
    head's fixed clause standing: the path is cut to its end, and the line
    begins ``mutation: the report cannot be read: ``, not a head cut
    mid-word. The cap is computed from the path the run got, so the room is
    five whatever the length of the temporary root (ORCH-74)."""
    from vsdd.gates import gatelib

    ns = sample.project(tmp_path / "roomy", commands={"mutation": "true {report}"},
                        modules=MAP, changes={STORY: {"tally/blade.py": "x = 1\n"}})
    ns.scope.key = "k" * 60
    path = mutation_check.report_path(ns.scope)
    # the room of five is made by the cap: the line's fixed parts plus the
    # whole path, and five more characters
    cap = len(str(path)) + len("; it is kept at ") + 5
    assert cap - (len("; it is kept at ") + len(str(path))) == 5
    payload = {"files": {"/elsewhere.py": {"mutants": [{"status": "Zapped"}]}}}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")
    monkeypatch.setattr(gatelib, "FAILURE_LENGTH", cap)
    ran = {"mutation": treejob.Ran(0, 0.1, "", str(ns.scope.tree))}
    outcome = mutation_check.CHECK.judge(ns.scope, ran)

    assert len(outcome.failures) == 1, outcome.failures
    line = outcome.failures[0]
    assert len(line) <= gatelib.FAILURE_LENGTH, (len(line), line)
    assert line.startswith("mutation: the report cannot be read: "), line
    assert "; it is kept at " in line, line
    assert line.endswith(".mutation.json"), line  # the kept file's name survives
    made = outcome.findings[0]
    assert (made["category"], made["scope"], made["owner"]) == \
        ("test", "integration", "verifier"), made


def test_unsafe_key_touches_nothing(tmp_path):
    """T4 (5.3): with a key that is no safe segment nothing is touched —
    ``StoreRefused("unsafe_id")`` out of the row's callables; with a safe key
    the old report goes."""
    ns = sample.project(tmp_path, modules=MAP, commands={"mutation": "true {report}"},
                        changes={STORY: {"tally/blade.py": "x = 1\n"}})
    ns.scope.key = "../escape"
    with pytest.raises(StoreRefused) as excinfo:
        mutation_check.CHECK.commands(ns.scope)
    assert excinfo.value.code == "unsafe_id"
    with pytest.raises(StoreRefused) as excinfo:
        mutation_check.CHECK.judge(ns.scope, {})
    assert excinfo.value.code == "unsafe_id"

    tmp = Path(ns.root) / ".factory" / "local" / "tmp"
    planted = tmp / "wave0000checks00.mutation.json"
    planted.write_text("{}", encoding="utf-8")
    ns.scope.key = "wave0000checks00"
    issued = mutation_check.CHECK.commands(ns.scope)
    assert issued and issued[0].tree == treejob.OWN
    assert not planted.exists()  # the old report goes at step (a)
