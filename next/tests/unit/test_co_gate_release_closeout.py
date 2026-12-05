"""The close-out round co-gate-release: the four entries left for it, each
with the test that fails on the break recorded for it in
``co_gate_release_breaks.json`` (the launch notes).

- fix-gate-release-C1-1: the judge of a row built with ``shell=`` falls
  back, for a scope that was never planned in this process, to a derivation
  that places with ``drop=False`` — no report the command wrote is
  unlinked, and the command text read is this scope's.
- fix-gate-release-C1-3: the release worker hands the run's head, not its
  base, to the shared home of the integration tree, and a check whose
  command reads a file present only at the head passes.
- fix-gate-release-C1-4: every module of ``vsdd.gates.checks`` imports
  first in a fresh process — no cycle with ``gates.baseline``.
- fix-measured-verdicts-C2-2: a failing row of the release's main phase
  that carries no finding of its own gains the default finding of the one
  home both gates share.
"""

from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

import pytest

from tests.tree import tree_path

HERE = Path(__file__).resolve().parent
NEXT = HERE.parents[1]
PY = NEXT / "plugins" / "vsdd-factory" / "py"
TABLE = HERE / "co_gate_release_breaks.json"

ENTRIES = json.loads(TABLE.read_text(encoding="utf-8"))

_NOT_RUN = ["auditrow: the command did not run"]
_UNSET = [
    "auditrow: commands.audit is not configured, and the check is due: "
    "set it in .factory/factory.toml"
]


# ---------------------------------------------------------------------------
# fix-gate-release-C1-1: the judge's fallback for a scope never planned.


def _audit_row():
    from vsdd.gates.checks import command_row, reports

    return command_row(
        "auditrow", "audit", lambda scope: "",
        shell=reports.shell("auditrow", "audit", "json"),
    )


def test_judge_fallback_for_a_scope_never_planned_keeps_the_report(tmp_path):
    """A row judged for a scope its commands never planned derives its
    command text afresh, placing with ``drop=False``: the report a command
    wrote before the judge was reached is still there after (C1-1), and the
    command words in the repro are this scope's own."""
    source = tmp_path / "report-source.json"
    source.write_text(json.dumps({"lived": True}), encoding="utf-8")
    from tests.unit import wave_checks_project
    from vsdd.gates.checks import reports

    ns = wave_checks_project.project(
        tmp_path, commands={"audit": f"cp {shlex.quote(str(source))} {{report}}"})
    check = _audit_row()

    planted = reports.path_of(ns.scope, "auditrow", "json")
    planted.parent.mkdir(parents=True, exist_ok=True)
    planted.write_text('{"planted": true}', encoding="utf-8")

    answer = check.judge(ns.scope, {})  # never planned: no commands() first

    assert answer.failures == _NOT_RUN, answer.failures
    assert planted.is_file(), "the fallback derivation must not unlink the report"
    assert json.loads(planted.read_text(encoding="utf-8")) == {"planted": True}
    repro = answer.findings[0]["repro"]
    assert "report-source.json" in repro, repro  # this scope's command words
    assert str(ns.root) in repro, repro


def test_judge_fallback_for_a_scope_never_planned_unset_command(tmp_path):
    """The fallback reads this scope's configuration, not a carried one: a
    scope whose command is unset answers the not-configured line, never a
    former project's command or its report path (C1-1, promise 3.7)."""
    from tests.unit import wave_checks_project

    check = _audit_row()
    ns = wave_checks_project.project(tmp_path, commands=None)

    answer = check.judge(ns.scope, {})  # never planned, command unset

    assert answer.failures == _UNSET, answer.failures
    assert answer.findings[0]["title"] == "commands.audit is not configured"
    assert str(ns.root) in answer.findings[0]["repro"]


# ---------------------------------------------------------------------------
# fix-gate-release-C1-3: the head, not the base, is what the release
# measures.

KEYS = {"lint": "true"}


def _head(root):
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=root,
                          capture_output=True, text=True).stdout.strip()


def test_release_work_forces_the_integration_tree_to_the_head(tmp_path):
    """A story delivered after the sample was made: its head differs from
    the base, the run's check reads a file only the head carries, and the
    integration worktree stands at the head when the worker returns
    (fix-gate-release-C1-3, break c2)."""
    from tests.unit import release_project as rp
    from tests.unit import wave_project
    from vsdd.gates import gate_release

    ns = rp.make(tmp_path, stories=None,
                 commands={**KEYS, "build": "cat marker-of-the-head.txt"})
    marker = "marker-of-the-head.txt"
    rp.deliver_story(ns, "S-9.01", {marker: "head only\n"})
    assert ns.head != ns.base

    ctx = wave_project.job_context(ns.root, key="job07700work000",
                                   cycle=ns.cycle, run=ns.run, head=ns.head,
                                   base=ns.base, only="")
    output = gate_release.work(ctx)

    integrated = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=Path(ns.root) / ".worktrees" / "_integration",
        capture_output=True, text=True).stdout.strip()
    assert integrated == ns.head, (
        f"the integration tree stood at {integrated}, the run's head is {ns.head}")
    assert output["passed"] is True, output["failures"]
    assert output["metrics"]["rows"]["build"] == "passed", output["metrics"]["rows"]


# ---------------------------------------------------------------------------
# fix-gate-release-C1-4: every module of the checks package imports first.

_MODULES = sorted(one.stem for one in (PY / "vsdd" / "gates" / "checks").glob("*.py"))


def test_the_walk_over_the_package_is_not_empty_and_names_the_entry():
    """The module walk found the package and the entry's own module (ORCH-69:
    the walk is held by name, not by a count a later unit would move)."""
    assert "baseline_part" in _MODULES
    assert "__init__" in _MODULES


@pytest.mark.parametrize("stem", _MODULES)
def test_importing_each_check_module_first_in_a_fresh_process(stem):
    """Every module of ``vsdd.gates.checks`` is importable first in a fresh
    process (fix-gate-release-C1-4): none drags ``gates.baseline`` in at
    module import, whose ``_parts_with_mutation`` would read
    ``checks.baseline_part.ROW`` back while it is partly initialised."""
    env = dict(os.environ, PYTHONPATH=str(PY), PYTHONDONTWRITEBYTECODE="1")
    done = subprocess.run(
        [sys.executable, "-B", "-c", f"import vsdd.gates.checks.{stem}"],
        capture_output=True, text=True, env=env)
    assert done.returncode == 0, done.stderr


# ---------------------------------------------------------------------------
# fix-measured-verdicts-C2-2: the release's main phase calls the one home.

_MODULE_MAP = [{"name": "core", "paths": ["tally/**"], "criticality": "high"}]


def test_release_main_phase_raising_proof_row_gains_the_default(tmp_path,
                                                                monkeypatch):
    """A proof row whose judge raises in the release's main phase fails
    carrying no finding of its own, and the default finding of the one home
    both gates share follows it (fix-measured-verdicts-C2-2): 'proofs failed
    on the integration head'. The phase that stops granting defaults fails
    this test."""
    from tests.unit import release_project as rp
    from tests.unit import wave_project
    from vsdd.gates import gate_release, treejob
    from vsdd.gates.checks import formal

    def boom(scope, ran):
        raise RuntimeError("proof boom")

    monkeypatch.setattr(formal, "PROOFS", treejob.Check(
        "proofs", formal.PROOFS.due, formal.PROOFS.commands, boom,
        fix_group=formal.PROOFS.fix_group))

    ns = rp.make(tmp_path, stories=None, modules=_MODULE_MAP,
                 commands={"build": "true", "lint": "true", "proofs": "exit 0"})
    wave_project.set_keys(ns.root, "paths", harness=["proofs/**"])
    rp.stamp_property(ns.root, {"method": "proof", "module": ""})
    rp.write_harness(ns, "VP-001")  # tracked harness file; the tree is committed

    ctx = wave_project.job_context(ns.root, key="job08800work000",
                                   cycle=ns.cycle, run=ns.run, head=ns.head,
                                   base=ns.base, only="")
    output = gate_release.work(ctx)

    assert output["passed"] is False, output
    assert "formal" in output["metrics"]["measured"], output["metrics"]
    assert any("proofs crashed" in one for one in output["failures"]), output["failures"]
    titles = [one["title"] for one in output["findings"]]
    assert "proofs failed on the integration head" in titles, titles


# ---------------------------------------------------------------------------
# The table of breaks keeps itself honest (the launch notes), as its
# neighbouring round's reader does.


def test_the_table_parses_as_a_list_of_well_shaped_entries():
    assert isinstance(ENTRIES, list) and ENTRIES
    for entry in ENTRIES:
        assert set(entry) == {"id", "file", "old", "new", "tests", "why"}, entry
        assert entry["id"] and entry["why"]
        assert isinstance(entry["tests"], list) and entry["tests"]


@pytest.mark.parametrize("entry", ENTRIES, ids=[one["id"] for one in ENTRIES])
def test_every_break_s_old_stand_exactly_once(entry):
    file = tree_path(entry["file"])
    assert file.is_file(), entry["file"]
    text = file.read_text(encoding="utf-8")
    assert entry["old"] != entry["new"], entry["id"]
    assert text.count(entry["old"]) == 1, (
        f"{entry['id']}: the old text stands {text.count(entry['old'])} times")
    for node in entry["tests"]:
        _assert_collected(node)


def _assert_collected(node: str) -> None:
    """The test id names a test of this tree: its file is here and the
    trailing name is a test defined in it (collected, not run). A
    parametrized id's square brackets name the case, not the function."""
    parts = node.split("::")
    path = NEXT / parts[0]
    assert path.is_file(), node
    text = path.read_text(encoding="utf-8")
    name = parts[-1].split("[", 1)[0]
    assert f"def {name}(" in text, f"{name} is defined in no file of {parts[0]}"
    for klass in parts[1:-1]:
        assert f"class {klass}" in text, node
