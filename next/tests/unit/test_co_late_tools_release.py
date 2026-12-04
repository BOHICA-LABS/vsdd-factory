"""The close-out's small release-tools entries (round co-late-tools): the
retire rerun of a project that held no settings file, the by-name remedy
after a finished retire, the one spelling rule of the read-back
(WR-release-tools-C2-2), and the guard around ``_is_repository`` reached by
a hung ``git rev-parse`` (WR-release-tools-C2-4). The double answers for
``claude``; no real session, no person's configuration."""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

from tests.unit.importer_layouts import legacy_project

NEXT = Path(__file__).resolve().parents[2]

_cu_spec = importlib.util.spec_from_file_location("vsdd_cutover_tool", NEXT / "tools" / "cutover.py")
CU = importlib.util.module_from_spec(_cu_spec)
assert _cu_spec is not None and _cu_spec.loader is not None
_cu_spec.loader.exec_module(CU)

DOUBLE = NEXT / "tests" / "doubles" / "claude_plugin" / "claude"
FINAL = "1.0.0"


def record_of(tmp_path: Path, project: Path) -> Path:
    """One scratch installs record naming one project."""
    config = tmp_path / "config"
    (config / "plugins").mkdir(parents=True, exist_ok=True)
    record = {
        "version": 2,
        "plugins": {
            CU.NAME: [{
                "scope": "project",
                "projectPath": str(project),
                "installPath": str(project / ".claude" / "plugins" / "vsdd-factory"),
                "version": FINAL,
            }]
        },
    }
    path = config / "plugins" / "installed_plugins.json"
    path.write_text(json.dumps(record, indent=2), encoding="utf-8")
    return path


def env_of(record: Path) -> dict:
    return {"CLAUDE_CONFIG_DIR": str(record.parent.parent)}


def _apply(project: str, environ: dict, *extra: str):
    """One apply through the double, from the tool's own main."""
    process = subprocess.run(
        [sys.executable, "-B", "-c",
         "import importlib.util, sys;"
         "spec = importlib.util.spec_from_file_location('cu', 'tools/cutover.py');"
         "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m);"
         "sys.exit(m.main(sys.argv[1:]))", "apply", project, *extra],
        cwd=str(NEXT), capture_output=True, text=True,
        env={**environ, "PATH": f"{DOUBLE.parent}:{os.environ.get('PATH', '')}"},
    )
    assert process.returncode in (0, 1, 2), process.stdout + process.stderr
    return process.returncode, json.loads(process.stdout)


def test_retire_rerun_without_a_settings_file_is_answered_from_the_record(tmp_path):
    """WR-release-tools-C2-2, the part the last round left: a project
    retired while it held no .claude/settings.local.json leaves no backup,
    and its rerun answers already: the installs record no longer lists the
    project and ``_retire_finished`` finds no settings file, so there is no
    backup to wait for."""
    project = legacy_project(tmp_path / "bare")
    (project / ".claude").mkdir(exist_ok=True)
    record = record_of(tmp_path, project)
    environ = env_of(record)
    code, reply = _apply(str(project), environ, "--retire")
    assert code == 0 and reply["state"] == "retired", reply
    assert not (project / ".claude" / "settings.local.json.pre-1.0").exists(), "no backup stands"
    code, reply = _apply(str(project), environ, "--retire")
    assert code == 0 and reply["state"] == "already", reply
    assert [step["name"] for step in reply["steps"]] == list(CU.RETIRE_STEPS), reply["steps"]
    assert all(not step["did"] for step in reply["steps"]), reply["steps"]


def test_retire_by_name_after_the_fact_names_the_path_form_alone(tmp_path):
    """WR-release-tools-C2-2, the remedy: addressed by name after a finished
    retire, the refusal's second line no longer appeals to the installs
    record, which lists nothing any more."""
    project = legacy_project(tmp_path / "vantage")
    (project / ".claude").mkdir(exist_ok=True)
    (project / ".claude" / "settings.local.json").write_text(
        json.dumps({"agent": "vsdd-factory:orchestrator:orchestrator"}), encoding="utf-8"
    )
    record = record_of(tmp_path, project)
    environ = env_of(record)
    code, reply = _apply(str(project), environ, "--retire")
    assert code == 0 and reply["state"] == "retired", reply
    code, reply = _apply(project.name, environ, "--retire")
    assert code == 2 and reply["state"] == "refused" and reply["ok"] is False, reply
    assert "plan lists them" in reply["problems"][0], reply["problems"]
    assert reply["problems"][1] == (
        "after a finished retire the record lists nothing:"
        " give the project's absolute path"
    ), reply["problems"]


def test_read_back_matches_the_record_through_one_spelling(tmp_path):
    """WR-release-tools-C2-2, part 3: _read_back matches the record through
    _same_path like installed_now -- a record spelled with a trailing slash
    and a normalised project read back as one install (a raw comparison
    drops the entry)."""
    project = tmp_path / "slashed"
    project.mkdir()
    record_path = record_of(tmp_path, project)
    document = json.loads(record_path.read_text(encoding="utf-8"))
    document["plugins"][CU.NAME][0]["projectPath"] = str(project) + "/"
    record_path.write_text(json.dumps(document), encoding="utf-8")
    ok, problems = CU._read_back(CU.UPDATE_ARGV, project, record_path)
    assert (ok, problems) == (True, []), problems


def test_plan_survives_a_git_timeout_on_rev_parse(tmp_path, monkeypatch, capsys):
    """WR-release-tools-C2-4, the second case: the guard around
    _is_repository in row() -- a hung ``git rev-parse`` is the row's problem
    too, and plan prints the row, never main's shaped reply."""
    project = tmp_path / "guarded"
    project.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=str(project), check=True, capture_output=True)
    record = record_of(tmp_path, project)
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(record.parent.parent))
    real_run = subprocess.run

    def timing_out_run(argv, **kwargs):
        if "rev-parse" in argv:
            raise subprocess.TimeoutExpired(cmd=list(argv), timeout=120)
        return real_run(argv, **kwargs)

    monkeypatch.setattr(subprocess, "run", timing_out_run)
    code = CU.main(["plan", "--json"])
    out = json.loads(capsys.readouterr().out)
    assert code == 1, out
    assert isinstance(out, list) and out, out
    assert any("did not end within 120 s" in problem for problem in out[0]["problems"]), out
