"""T26 (plan wave-checks.md 7): the three rows through the real ``bin/vsdd
gate wave`` — U1, U2, R2, U3 and R1 — ``metrics.checks.*``,
``metrics.skipped``, the findings and one fix unit; no check named ``not
built yet`` but ``flags``."""

import json
import os
import subprocess
from pathlib import Path

from tests.unit import gate_project, wave_project
from tests.unit.gate_project import STORY
from tests.unit.test_gate_wave_job import FAILING_TEST, delivered

BIN_VSDD = (Path(gate_project.__file__).parents[2]
            / "plugins" / "vsdd-factory" / "bin" / "vsdd")

MAP = [{"name": "tally", "paths": ["tally/*"], "criticality": "medium"}]


def _invoke(ns, tmp_path):
    from tests.unit.story_ready import write_caller

    # A run command carries a fresh marker per call (the fence's form F2).
    env = {"HOME": str(tmp_path), "PATH": os.environ["PATH"],
           "VSDD_CALLER": write_caller(ns.root)}
    done = subprocess.run(
        [str(BIN_VSDD), "-C", str(ns.root), "gate", "wave", "--wave", ns.wave,
         "--run", ns.run, "--json"],
        capture_output=True, text=True, env=env, timeout=600)
    # a failed gate answers its result with exit 1; the shape is the same
    assert done.returncode in (0, 1) and done.stdout.strip(), done.stderr
    return json.loads(done.stdout)


def _plant_report(ns, statuses):
    """The report the mutation command composes at ``{report}``, its file
    keys absolute under the tree the command runs in (WR-wave-checks-1, U7
    through the real command): a placeholder in the keys becomes ``pwd`` of
    the command's own tree."""
    payload = {"files": {"MUTROOT/tally/blade.py": {
        "mutants": [{"status": one} for one in statuses]}}}
    directory = ns.root / ".factory" / "local" / "tmp"
    directory.mkdir(parents=True, exist_ok=True)
    source = directory / "report-source.json"
    source.write_text(json.dumps(payload), encoding="utf-8")
    return f"sed \"s|MUTROOT|$(pwd)|\" '{source}' > {{report}}"


def test_through_the_command(tmp_path):
    """U1: the default configuration skips all three with their reasons; no
    design name is unexplained (flags off is its own reason)."""
    from vsdd.flags import tree_checks as TC

    ns = delivered(tmp_path, failing=FAILING_TEST)
    wave_project.set_keys(ns.root, "commands", mutation="", fidelity="", ui_check="")
    result = _invoke(ns, tmp_path)
    assert result["ok"] is True and result["passed"] is False, result.get("error")
    skipped = result["metrics"]["skipped"]
    assert skipped["mutation"] == "commands.mutation is not configured"
    assert skipped["fidelity"] == "commands.fidelity is not configured"
    assert skipped["ui"] == "no story of the wave has ui"
    assert skipped["flags"] == TC.NOT_ON["off"]
    assert not any(one == "not built yet" for name, one in skipped.items()), skipped


def test_ui_through_the_command(tmp_path):
    """U2 and R2: the UI check runs for a ``ui`` story, passing and failing
    through the real command."""
    ns = delivered(tmp_path, failing=FAILING_TEST)
    _edit_ui(ns)
    wave_project.set_keys(ns.root, "commands", ui_check="true")
    result = _invoke(ns, tmp_path)
    assert result["metrics"]["checks"]["ui"]["passed"] is True, result["failures"]

    wave_project.set_keys(ns.root, "commands", ui_check="exit 4")
    result = _invoke(ns, tmp_path)
    assert result["metrics"]["checks"]["ui"]["passed"] is False
    assert "ui: commands.ui_check failed (exit 4)" in result["failures"]
    findings = [one for one in result["findings"] if one["spec_ref"] == "ui_check"]
    assert findings, result["findings"]


def test_mutation_through_the_command(tmp_path):
    """U3 and R1: a touched module at its rate passes with ``metrics.modules``;
    a module under its rate fails with a finding and one fix unit."""
    ns = delivered(tmp_path, failing=FAILING_TEST)
    _write_map(ns)
    wave_project.set_keys(ns.root, "commands",
                          mutation=_plant_report(ns, ["Killed"] * 8 + ["Survived"] * 2))
    result = _invoke(ns, tmp_path)
    row = result["metrics"]["checks"]["mutation"]
    assert row["passed"] is True, result["failures"]
    assert row["modules"]["tally"]["verdict"] == "passed", row

    ns = delivered(tmp_path, failing=FAILING_TEST, name="under")
    _write_map(ns)
    wave_project.set_keys(ns.root, "commands",
                          mutation=_plant_report(ns, ["Killed"] * 7 + ["Survived"] * 3))
    result = _invoke(ns, tmp_path)
    assert result["passed"] is False
    row = result["metrics"]["checks"]["mutation"]
    assert row["passed"] is False and row["modules"]["tally"]["verdict"] == "under"
    line = ("mutation: module tally (medium) kill rate 0.7 is under 0.8: "
            "7 of 10 mutants detected")
    assert line in result["failures"], result["failures"]
    assert any(one["owner"] == "test-writer" for one in result["findings"])
    assert len(result["fix_units"]) == 1, result["fix_units"]
    story = next((ns.root / ".factory" / "stories" / "E-0").glob("*.md"))
    assert "commands.mutation` passes on the integration head" in story.read_text()


def _edit_ui(ns):
    path = next((ns.root / ".factory" / "stories").glob(f"*/{STORY}.md"))
    text = path.read_text()
    path.write_text(text.replace("criticality:", "ui: true\ncriticality:"))


def _write_map(ns):
    from tests.unit import wave_checks_project as sample

    sample.write_modules(ns.root, MAP)
