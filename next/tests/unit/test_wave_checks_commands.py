"""The two command rows (plan wave-checks.md 3.4, tests T5 to T10): the UI
states, the exit-code grammar, the due-and-unset remedy, the fidelity due
table, and where each command runs."""

from pathlib import Path

import pytest

from tests.unit import wave_checks_project as sample
from tests.unit.gate_project import STORY
from vsdd.gates import treejob
from vsdd.gates.checks import ui


def test_ui_states(tmp_path):
    """T5 (U1, U2, R2): the default configuration does not run the check; a
    ``ui`` story runs ``commands.ui_check`` in the measured tree; a failing
    one fails with a finding."""
    ns = sample.project(tmp_path / "default")
    measured = sample.run(ns, only="ui")
    assert measured.metrics["skipped"]["ui"] == "no story of the wave has ui"
    assert measured.passed

    ns = sample.project(tmp_path / "passing", commands={"ui_check": "true"},
                        story_fields={"ui": "true"})
    measured = sample.run(ns, only="ui")
    assert measured.passed, measured.failures
    assert measured.metrics["checks"]["ui"]["exit"] == 0
    assert measured.findings == []

    ns = sample.project(tmp_path / "failing", commands={"ui_check": "exit 3"},
                        story_fields={"ui": "true"})
    measured = sample.run(ns, only="ui")
    assert not measured.passed
    assert measured.failures == ["ui: commands.ui_check failed (exit 3)"], measured.failures
    assert measured.findings and measured.findings[0]["owner"] == "implementer"


@pytest.mark.parametrize("code", [1, 2, 126, 127, 255, 137])
def test_exit_codes(tmp_path, code):
    """T6 (G-E): only 0 passes; any other recorded code fails naming it."""
    ns = sample.project(tmp_path / f"c{code}", commands={"ui_check": f"exit {code}"},
                        story_fields={"ui": "true"})
    measured = sample.run(ns, only="ui")
    assert not measured.passed
    assert measured.failures == [f"ui: commands.ui_check failed (exit {code})"]


def test_signal_and_missing_entry(tmp_path):
    """T6: a command killed by a signal is a failure with its code; an entry
    missing or marked -1 is ``the command did not run``, with a finding."""
    ns = sample.project(tmp_path / "sig", commands={"ui_check": "kill -9 $$"},
                        story_fields={"ui": "true"})
    measured = sample.run(ns, only="ui")
    assert not measured.passed
    # the runner records a signal death as the negative number (POSIX) —
    # the grammar pins only the line's shape and a nonzero code
    assert len(measured.failures) == 1 and measured.failures[0].startswith(
        "ui: commands.ui_check failed (exit "), measured.failures
    assert int(measured.failures[0].rsplit("exit ", 1)[1].rstrip(")")) != 0

    scope = ns.scope
    outcome = ui.CHECK.judge(scope, {})
    assert outcome.failures == ["ui: the command did not run"]
    assert outcome.findings

    outcome = ui.CHECK.judge(scope, {"ui": treejob.Ran(-1, 0.0, "", str(scope.tree))})
    assert outcome.failures == ["ui: the command did not run"]
    assert outcome.findings


def test_due_and_unset(tmp_path):
    """T7 (R3): a ``ui`` story without ``commands.ui_check`` fails with the
    remedy; after the remedy it passes; a ``[[component]]`` that sets the key
    fails naming the component commands — with the top-level key unset and
    with it set alike (WR-wave-checks-5's measured cases)."""
    ns = sample.project(tmp_path / "unset", story_fields={"ui": "true"})
    measured = sample.run(ns, only="ui")
    assert not measured.passed
    assert measured.failures == [
        "ui: commands.ui_check is not configured, and the check is due: "
        "set it in .factory/factory.toml"], measured.failures
    assert measured.findings[0]["category"] == "spec"

    ns.scope.config = _reload(ns.root, ui_check="true")
    measured = sample.run(ns, only="ui")
    assert measured.passed, measured.failures

    config = ns.root / ".factory" / "factory.toml"
    config.write_text(config.read_text()
                      + '\n[[component]]\nname = "ui-kit"\n'
                        '[component.commands]\nui_check = "make ui"\n')

    # the measured case WR-wave-checks-5 (1): the top-level key set and a
    # component setting it too is a failure, never a pass
    ns.scope.config = _reload(ns.root, ui_check="true")
    measured = sample.run(ns, only="ui")
    assert not measured.passed, measured.failures
    assert measured.failures == [
        "ui: a [[component]] sets commands.ui_check: component commands are not built"
    ], measured.failures

    # the measured case WR-wave-checks-5 (2), at ui: a component alone does
    # not silence the remedy — the due check fails naming the component
    ns.scope.config = _reload(ns.root, ui_check="")
    measured = sample.run(ns, only="ui")
    assert not measured.passed
    assert measured.failures == [
        "ui: a [[component]] sets commands.ui_check: component commands are not built"
    ], measured.failures


def test_component_cases(tmp_path):
    """T7 and WR-wave-checks-5 (2) and (3): fidelity set only by a component
    is due and fails, never skipped; mutation with the top-level key and a
    component fails too."""
    ns = sample.project(tmp_path / "fidelity-component",
                        commands={"fidelity": "true"})
    config = ns.root / ".factory" / "factory.toml"
    config.write_text(config.read_text()
                      + '\n[[component]]\nname = "clone-kit"\n'
                        '[component.commands]\nfidelity = "true"\n')
    from vsdd.config import load

    ns.scope.config = load(config)

    # the top-level command is set as well: the judge names the component
    measured = sample.run(ns, only="fidelity")
    assert not measured.passed, measured.failures
    assert measured.failures == [
        "fidelity: a [[component]] sets commands.fidelity: component commands are not built"
    ], measured.failures

    ns.scope.config = _reload(ns.root, fidelity="")
    measured = sample.run(ns, only="fidelity")
    assert "fidelity" not in measured.metrics["skipped"], measured.metrics
    assert not measured.passed
    assert measured.failures == [
        "fidelity: a [[component]] sets commands.fidelity: component commands are not built"
    ], measured.failures

    mut = sample.project(tmp_path / "mutation-component", commands={"mutation": "true"},
                         modules=[{"name": "tally", "paths": ["tally/*"],
                                   "criticality": "medium"}],
                         changes={STORY: {"tally/blade.py": "x = 1\n"}})
    mconfig = mut.root / ".factory" / "factory.toml"
    mconfig.write_text(mconfig.read_text()
                       + '\n[[component]]\nname = "mut-kit"\n'
                         '[component.commands]\nmutation = "true {report}"\n')
    mut.scope.config = load(mconfig)
    measured = sample.run(mut, only="mutation")
    assert not measured.passed, measured.failures
    assert measured.failures == [
        "mutation: a [[component]] sets commands.mutation: component commands are not built"
    ], measured.failures

    # WR-wave-checks-5 (3): the top-level key unset and a component setting
    # it is due — never skipped by the unset command — and fails naming the
    # component, with the spec finding at the project configuration
    alone = sample.project(tmp_path / "mutation-component-only",
                           modules=[{"name": "tally", "paths": ["tally/*"],
                                     "criticality": "medium"}],
                           changes={STORY: {"tally/blade.py": "x = 1\n"}})
    aconfig = alone.root / ".factory" / "factory.toml"
    aconfig.write_text(aconfig.read_text()
                       + '\n[[component]]\nname = "mut-kit"\n'
                         '[component.commands]\nmutation = "true {report}"\n')
    alone.scope.config = load(aconfig)
    measured = sample.run(alone, only="mutation")
    assert "mutation" not in measured.metrics["skipped"], measured.metrics
    assert not measured.passed, measured.failures
    assert measured.failures == [
        "mutation: a [[component]] sets commands.mutation: component commands are not built"
    ], measured.failures
    made = measured.findings[0]
    assert (made["category"], made["scope"], made["owner"]) == \
        ("spec", "spec", "architect"), made
    assert made["location"]["path"] == ".factory/factory.toml", made


def test_fidelity_due_table(tmp_path):
    """T8 (sentence 3, by hand, rows by kind — WR-wave-checks-14): a facade
    story and a harness story of method ``clone-fidelity`` make the check
    due; a harness story of another method and a bare ``impl_method`` do
    not; the command alone makes it due; neither skips it; a facade story
    without the command fails."""
    table = [
        ("facade and command", {"kind": "facade"},
         {"fidelity": "true"}, "run"),
        ("facade, method overridden", {"kind": "facade", "impl_method": "fix-findings"},
         {"fidelity": "true"}, "run"),
        ("harness and command", {"kind": "harness", "impl_method": "clone-fidelity"},
         {"fidelity": "true"}, "run"),
        ("harness, other method", {"kind": "harness", "impl_method": "proofs"},
         {"fidelity": "true"}, "run"),
        ("command alone", {}, {"fidelity": "true"}, "run"),
        ("neither", {}, {}, "skipped"),
        ("facade alone", {"kind": "facade"}, {}, "unset"),
        ("facade alone, method overridden",
         {"kind": "facade", "impl_method": "fix-findings"}, {}, "unset"),
        ("harness clone-fidelity alone",
         {"kind": "harness", "impl_method": "clone-fidelity"}, {}, "unset"),
        ("harness other method, no command",
         {"kind": "harness", "impl_method": "proofs"}, {}, "skipped"),
        ("method without kind", {"impl_method": "service-clone"}, {}, "skipped"),
        ("no stories", {}, {"fidelity": "true"}, "run"),
    ]
    for index, (label, fields, commands, want) in enumerate(table):
        stories = () if label == "no stories" else (STORY,)
        ns = sample.project(tmp_path / f"f{index}-{label.split()[0]}", commands=commands,
                            story_fields=fields, stories=stories)
        measured = sample.run(ns, only="fidelity")
        if want == "skipped":
            assert "fidelity" in measured.metrics["skipped"], (label, measured.metrics)
            continue
        assert "fidelity" not in measured.metrics["skipped"], (label, measured.metrics)
        if want == "unset":
            assert not measured.passed
            assert measured.failures == [
                "fidelity: commands.fidelity is not configured, and the check is due: "
                "set it in .factory/factory.toml"], (label, measured.failures)
        else:
            assert measured.passed, (label, measured.failures)


def test_where_commands_run(tmp_path):
    """T10: ``ui`` runs at the resolved ``scope.tree``; a mutation command
    that rewrites source leaves the integration tree unchanged (its tree is
    its own)."""
    changes = {STORY: {"tally/blade.py": "x = 1\n"}}
    ns = sample.project(tmp_path / "where", commands={"ui_check": "pwd > ui-cwd.txt"},
                        story_fields={"ui": "true"})
    measured = sample.run(ns, only="ui")
    assert measured.passed, measured.failures
    cwd_file = ns.scope.tree / "ui-cwd.txt"
    assert cwd_file.exists()
    assert Path(cwd_file.read_text().strip()).resolve() == ns.scope.tree.resolve()

    payload = {"files": {"tally/blade.py": {"mutants": [{"status": "Killed"}] * 10}}}
    source = sample.write_report(ns.root, payload)
    ns.scope.config = _reload(ns.root, mutation=f"cp '{source}' {{report}}; "
                                                "echo rewritten > tally/blade.py")
    modules = [{"name": "tally", "paths": ["tally/*"], "criticality": "medium"}]

    mapped = sample.project(tmp_path / "own-tree", commands={"mutation": "true"},
                            modules=modules, changes=changes)
    mapped.scope.config = _reload(mapped.root, mutation=(
        f"cp '{source}' {{report}}; echo rewritten > tally/blade.py"))
    measured = sample.run(mapped, only="mutation")
    assert measured.passed, measured.failures
    integrated = (Path(mapped.scope.tree) / "tally" / "blade.py").read_text()
    assert "rewritten" not in integrated  # the source rewrite hit its own tree


def _reload(root, **commands):
    from tests.unit import wave_project as wave_project_mod

    wave_project_mod.set_keys(root, "commands", **commands)
    from vsdd.config import load

    return load(Path(root) / ".factory" / "factory.toml")
