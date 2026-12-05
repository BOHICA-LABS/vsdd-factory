"""The last close-out product round (co-final-product-6): the tests that
guard its three product lines whose riders name no file of their own.

fix-skill-approval-words-C2-1: the two docstrings of the approval-words lint
carry the narrowed tail the round fixed into the assertion, not the broad
tail C1-1 removed (a later maintainer who takes the docstring as the rule
could put the broad tail back).

fix-vsdd-dir-wall-r2-C1-4: the launcher's ``clean_env`` unsets
``UV_CONFIG_FILE`` for both entries, as ``--no-config`` intends, so uv reads
no file the variable names and a non-TOML file there cannot end a call with
the missing-Python message. The hook test runs in a controlled environment
(co-final-product-6-C1-1): ``CLAUDE_PROJECT_DIR`` names the scratch project,
because ``find-root.sh`` starts there when the variable is set, and the
two switches ``VSDD_FACTORY_HOOKS`` and ``VSDD_EVENTS_DIR`` of the caller's
session are dropped, so an inherited one cannot turn the launcher inert.

co-final-product-6-C1-2: a configured command takes ``UV_CONFIG_FILE`` from
``[commands.env]``, not from the caller's environment -- the launcher the
``bin/vsdd`` call goes through unsets the variable, and ``command_env`` adds
the project's ``[commands.env]``, so the project's value is what the command
sees (with the caller's variable also set).

ORCH-461: the two baseline tests of the wave gate start the project's test
command from ``sys.executable``, as the file's other commands do, so they
pass on a machine that has ``python3`` and no ``python`` (a stock Ubuntu).
"""

from __future__ import annotations

import ast
import json
import os
import subprocess
import sys
from pathlib import Path

from tests.tree import ROOT

LAUNCH = ROOT / "plugins" / "vsdd-factory" / "py" / "launch.sh"
BIN_VSDD = ROOT / "plugins" / "vsdd-factory" / "bin" / "vsdd"
APPROVAL_LINT = ROOT / "tests" / "lint" / "test_fix_skill_approval_words.py"
GATE_WAVE_JOB = ROOT / "tests" / "unit" / "test_gate_wave_job.py"


def test_approval_words_docstrings_carry_the_narrowed_tail():
    """fix-skill-approval-words-C2-1: both docstrings of the approval-words
    lint describe the narrowed tail -- the session runs the line without
    asking for the approval the platform asks for -- and neither still says
    the broad 'without asking first' that fix-skill-approval-words-C1-1
    removed from the clause and its assertion."""
    module = ast.parse(APPROVAL_LINT.read_text(encoding="utf-8"),
                       str(APPROVAL_LINT))
    module_text = ast.get_docstring(module)
    assert module_text is not None
    assert ("the session runs the line without asking for "
            "the approval the platform asks for") in " ".join(module_text.split()), module_text
    function = next(node for node in module.body
                    if isinstance(node, ast.FunctionDef)
                    and node.name == "test_approval_clause_says_who_asks")
    function_text = ast.get_docstring(function)
    assert function_text is not None
    assert ("run the line without asking for that "
            "approval itself") in " ".join(function_text.split()), function_text
    for text in (module_text, function_text):
        assert "without asking first" not in text, text


def _holdout(scratch):
    holdout = scratch / "holdout.md"
    holdout.write_text("The attacker signs in.\nplain prose, not TOML\n",
                       encoding="utf-8")
    return holdout


def _environment(scratch, extra, project=None):
    """The caller's environment, with a scratch ``HOME`` and no bytecode: the
    launcher and the tool see the tree's own tests' controlled shape (as
    ``tests/hooks/_helpers.py`` builds it). With ``project``, the scratch
    project is also pinned as ``CLAUDE_PROJECT_DIR`` -- ``find-root.sh``
    starts there when the variable is set -- and the two switches an outer
    session may carry, ``VSDD_FACTORY_HOOKS`` and ``VSDD_EVENTS_DIR``, are
    dropped, so an inherited one cannot turn the launcher inert (finding
    co-final-product-6-C1-1)."""
    environment = os.environ.copy()
    environment["HOME"] = str(scratch / "home")
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    if project is not None:
        environment["CLAUDE_PROJECT_DIR"] = str(project)
    environment.pop("VSDD_FACTORY_HOOKS", None)
    environment.pop("VSDD_EVENTS_DIR", None)
    environment.update(extra)
    return environment


def test_launcher_cli_version_survives_a_hostile_uv_config_file(tmp_path):
    """fix-vsdd-dir-wall-r2-C1-4: with ``UV_CONFIG_FILE`` naming a file that
    is not TOML, ``sh py/launch.sh cli --version`` still exits 0 and prints
    the version: ``clean_env`` unsets the variable for the cli entry too, and
    no line of the named file reaches the output."""
    holdout = _holdout(tmp_path)
    done = subprocess.run(
        ["sh", str(LAUNCH), "cli", "--version"], capture_output=True, text=True,
        env=_environment(tmp_path, {"UV_CONFIG_FILE": str(holdout)}),
        cwd=str(tmp_path), timeout=180)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "vsdd " in done.stdout, done.stdout
    assert "The attacker signs in." not in done.stdout + done.stderr, done.stderr


def test_launcher_hook_entry_answers_alike_with_the_variable(tmp_path):
    """fix-vsdd-dir-wall-r2-C1-4: the hook entry answers a payload the same
    with ``UV_CONFIG_FILE`` naming a non-TOML file as without the variable --
    ``clean_env`` unsets it before uv runs -- and no line of the named file
    stands in either answer."""
    holdout = _holdout(tmp_path)
    project = tmp_path / "proj"
    (project / ".factory").mkdir(parents=True)
    (project / ".factory" / "factory.toml").write_text("schema = 1\n",
                                                       encoding="utf-8")
    payload = {
        "hook_event_name": "UserPromptExpansion", "session_id": "sess-round",
        "cwd": str(project), "permission_mode": "default",
        "expansion_type": "slash_command", "command_name": "vsdd-factory:decide",
        "command_args": "spec", "prompt": "/vsdd-factory:decide spec",
    }
    answers = {}
    for label, extra in (("with", {"UV_CONFIG_FILE": str(holdout)}),
                         ("without", {})):
        done = subprocess.run(
            ["sh", str(LAUNCH), "hook", "gate"], input=json.dumps(payload),
            capture_output=True, text=True, cwd=str(project), timeout=180,
            env=_environment(tmp_path, extra, project=project))
        answers[label] = done
        assert done.returncode == 2, done.stdout + done.stderr
        assert "decisions/bad_grammar" in done.stderr, done.stderr
        assert "The attacker signs in." not in done.stdout + done.stderr
    first = [line for line in answers["with"].stderr.splitlines()
             if line.strip()]
    second = [line for line in answers["without"].stderr.splitlines()
              if line.strip()]
    assert [line.split("b-")[0] for line in first] == \
        [line.split("b-")[0] for line in second], (first, second)


def test_baseline_tests_start_the_runner_from_this_interpreter():
    """ORCH-461: the two baseline tests of the wave gate build the project's
    test command from ``sys.executable``, as the file's other commands do --
    no bare ``python`` stands in either command, so the pair passes on a
    machine whose PATH holds ``python3`` and no ``python``."""
    module = ast.parse(GATE_WAVE_JOB.read_text(encoding="utf-8"),
                       str(GATE_WAVE_JOB))
    names = ("test_baseline_reference_none_when_the_base_wrote_no_report",
             "test_baseline_reference_none_reruns_an_unrecorded_case_at_the_second_call")

    def is_sys_executable(value):
        return (isinstance(value, ast.Attribute) and value.attr == "executable"
                and isinstance(value.value, ast.Name) and value.value.id == "sys")

    for node in module.body:
        if not isinstance(node, ast.FunctionDef) or node.name not in names:
            continue
        commands = [
            string for string in ast.walk(node)
            if isinstance(string, ast.JoinedStr)
            and any(isinstance(part, ast.Constant)
                    and "tools/junit_runner.py" in part.value
                    for part in string.values)
        ]
        assert commands, node.name
        for command in commands:
            assert any(isinstance(part, ast.FormattedValue)
                       and is_sys_executable(part.value)
                       for part in command.values), (node.name, ast.unparse(command))
            assert all("then python " not in part.value
                       for part in command.values
                       if isinstance(part, ast.Constant)), (node.name, ast.unparse(command))


def test_configured_command_takes_uv_config_file_from_commands_env(tmp_path):
    """co-final-product-6-C1-2: the project's configured command takes
    ``UV_CONFIG_FILE`` from ``[commands.env]``, not from the caller. The
    ``bin/vsdd`` call goes through the launcher, whose ``clean_env`` unsets
    the variable, and ``command_env`` then adds ``[commands.env]`` -- so the
    configured command sees the project's value, even with the caller's
    variable set as well (the caller's is not what reaches the command)."""
    from tests.unit import gate_project
    from tests.unit import story_ready
    from tests.unit._repo import set_keys

    root = story_ready.make_project(tmp_path)
    project_file = root / "uv-config.toml"
    project_file.write_text("schema = 1\n", encoding="utf-8")
    caller_file = tmp_path / "callers-uv-config.toml"
    caller_file.write_text("schema = 1\n", encoding="utf-8")
    seen = tmp_path / "seen-uv-config.txt"
    # the configured command answers with the variable it was given, then
    # runs the red tests the gate freezes and reads the report of
    set_keys(root, "commands",
             test=f'printf "%s" "$UV_CONFIG_FILE" > "{seen}"; python -B -m pytest -q',
             test_report="junit:report.xml")
    # the venv's bin back on PATH ([commands.env] PATH), as
    # test_fix_origin_riders.py's ORCH-174 test does, so the bare ``python``
    # of the test command resolves to the venv's own
    venv_bin = str(Path(sys.executable).parent)
    set_keys(root, "commands.env",
             PATH=venv_bin + os.pathsep + os.environ["PATH"],
             UV_CONFIG_FILE=str(project_file))
    code, out, err = story_ready.run_vsdd(
        root, "survey", "story", "--subject", gate_project.STORY, "--json",
        environ={"HOME": str(tmp_path),
                 "VSDD_CALLER": gate_project.write_caller(root, gate_project.IMPLEMENTER)})
    assert code == 0, err
    run_id = json.loads(out).get("run_id", "")
    assert run_id, out

    gate_project.commit_story(
        root,
        {"tests/test_the_pair.py": "def test_always_red():\n    assert False\n",
         "pytest.ini": "[pytest]\naddopts = --junitxml=report.xml\n"},
        "the story's red tests")

    environment = _environment(
        tmp_path,
        {"UV_CONFIG_FILE": str(caller_file),
         "VSDD_CALLER": gate_project.write_caller(root, gate_project.IMPLEMENTER)},
        project=root)
    Path(environment["HOME"]).mkdir(parents=True, exist_ok=True)
    done = subprocess.run(
        [str(BIN_VSDD), "-C", str(root), "gate", "red",
         "--story", gate_project.STORY, "--run", run_id, "--json"],
        capture_output=True, text=True, env=environment, cwd=str(tmp_path),
        timeout=300)
    assert done.returncode == 0, done.stdout + done.stderr
    assert seen.exists(), done.stdout + done.stderr
    answer = seen.read_text(encoding="utf-8")
    assert answer == str(project_file), (answer, done.stdout, done.stderr)
