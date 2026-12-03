"""The interpreter folder (CI-2), the light round ci2-uv-python.

The hosted run 46950733850 of the trunk was the first whose test legs ended
inside their limit, and on its macOS legs sixteen tests failed on one answer
of uv: 'No interpreter found for Python >=3.11 in virtual environments,
managed installations, or search path'. The tests start the shim or the
launcher under an environment built from nothing -- a PATH of
``with_uv()``, a scratch ``HOME`` -- and name nothing of where uv keeps its
interpreters. On a developer's machine an interpreter stands beside uv or in
uv's folder under the account's home; on the macOS runner the action
setup-uv keeps the interpreters in a folder that only the job's variable
``UV_PYTHON_INSTALL_DIR`` names.

Four guards live here.

The first holds the one home of the interpreter folder, the
``interpreter_env`` function of tests/tool_path.py: it answers that variable
as ``uv python dir`` prints it under the ambient environment, an empty
mapping where uv is absent or the command fails, and the same mapping object
for the whole session.

The second and the third are the stand-in for the macOS runner, and they are
red on the round's base wherever ``/usr/bin/python3`` is older than 3.11 (as
on this machine, 3.9.6, and on macos-26 runners; where ``/usr/bin/python3``
satisfies the floor the red cannot be shown and the test passes trivially --
that is what 'the test says so' means here): the shim started through
``run_shim`` under a PATH of ``with_uv()`` alone and a scratch ``HOME``
resolves and runs its plugin, and the selftest under the same stand-in reads
the case ``blocked``.

The fourth holds that the doctor's own folder helper reads the one home, so
``_doctor_support.base_environ`` and ``run_shim`` cannot drift apart.
"""

from __future__ import annotations

import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path

import pytest

from tests.tool_path import with_uv

TESTS = Path(__file__).resolve().parents[1]


def test_the_interpreter_env_answers_the_folder(tmp_path):
    """The one home answers ``UV_PYTHON_INSTALL_DIR`` as ``uv python dir``
    prints it under the ambient environment; the same object every call
    (cached for the session); an empty mapping where uv is absent and where
    the command fails, both in a child process of this one."""
    import tests.tool_path as tp

    if shutil.which("uv") is None:
        pytest.skip("uv is not installed")
    done = subprocess.run(["uv", "python", "dir"], capture_output=True,
                          text=True, timeout=60)
    folder = done.stdout.strip() if done.returncode == 0 else ""
    answer = tp.interpreter_env()
    if folder:
        assert answer == {"UV_PYTHON_INSTALL_DIR": folder}, answer
    else:
        assert answer == {}, answer
    assert tp.interpreter_env() is answer, "the answer is not the session's own"

    failing = tmp_path / "failing-uv"
    failing.mkdir()
    fake = failing / "uv"
    fake.write_text("#!/bin/sh\nexit 3\n", encoding="utf-8")
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    code = "import tests.tool_path as t; print(sorted(t.interpreter_env().items()))"
    child_env = {"PYTHONDONTWRITEBYTECODE": "1", "HOME": os.environ.get("HOME", "")}
    for path, expected in ((str(tmp_path / "no-uv-here"), "[]"), (str(failing), "[]")):
        child = subprocess.run(
            [sys.executable, "-B", "-c", code], cwd=str(TESTS.parent),
            env={**child_env, "PATH": path},
            capture_output=True, text=True, timeout=120,
        )
        assert child.returncode == 0, child.stderr
        assert child.stdout.strip() == expected, (path, child.stdout)


def test_shim_resolves_under_the_runner_stand_in(tmp_path):
    """The shim under the runner stand-in -- a PATH of ``with_uv()`` (uv
    alone beside /usr/bin and /bin) and a scratch ``HOME`` -- resolves the
    installed plugin and runs it. Red on the base wherever /usr/bin/python3
    is older than 3.11: uv's own folder is hidden by the scratch HOME and no
    PATH entry can bring it back, so run_shim must carry the interpreter
    folder (run 46950733850, the macOS legs, fifteen tests)."""
    from tests.unit import _doctor_support as sup
    from tests.unit.test_doctor_shim import plugin_copy, run_shim, write_installed

    if shutil.which("uv") is None:
        pytest.skip("uv is not installed")
    home = sup.make_home(tmp_path)
    sup.standins(home)
    entry, install = plugin_copy(tmp_path, project=tmp_path)
    write_installed(home, {"vsdd-factory@acme": [entry]})
    done = run_shim(home, cwd=tmp_path, extra_env={"PATH": with_uv()})
    assert done.returncode == 0, done.stderr
    assert f"RAN {install}" in done.stdout


def test_selftest_blocks_under_the_runner_stand_in(tmp_path):
    """The selftest under the runner stand-in: the environment the
    selftest's own test gives its children (``selftest_env``), a scratch
    ``HOME`` under it, and the case reads ``blocked``. Red on the base
    wherever /usr/bin/python3 is older than 3.11: the launcher's floor check
    finds no interpreter and the case reads ``launch_failed``
    (run 46950733850, the macOS hooks leg)."""
    from tests.hooks import runner_helpers as helpers
    from tests.hooks.test_hook_core_prompt import selftest_env
    from vsdd.cli import cmd_hooks

    if shutil.which("uv") is None:
        pytest.skip("uv is not installed")

    source = (
        "from vsdd.hooks.model import Block\n"
        "SELFTEST_CASES = ({\n"
        "    'code': 'no_decision',\n"
        "    'payload': {\n"
        "        'hook_event_name': 'UserPromptExpansion',\n"
        "        'command_name': 'vsdd-factory:fixture-choose',\n"
        "        'command_args': 'spec approve variant=B',\n"
        "        'session_id': 'selftest',\n"
        "        'cwd': '{root}',\n"
        "    },\n"
        "    'files': {},\n"
        "},)\n"
        "def check(ctx, cfg):\n"
        "    return Block('no_decision', 'no context was given', 'give context')\n"
    )
    row = {
        "id": "fixture-decide",
        "on": (("UserPromptExpansion", ()),),
        "kind": "gate",
        "fail": "closed",
        "module": "vsdd.rules.fixture_decide_case",
    }
    launch, plugin_root = helpers.launch_copy(tmp_path / "copy", [(row, source)])
    assert launch.is_file()
    helpers.rule_module("fixture_decide_case", source)
    entry = helpers.entries_for((row["id"], "fixture_decide_case", dict(row)))

    environment = selftest_env()
    home = tmp_path / "home"
    (home / ".claude").mkdir(parents=True)
    environment["HOME"] = str(home)
    environment["CLAUDE_CONFIG_DIR"] = str(home / ".claude")
    result, code = cmd_hooks.selftest(plugin_root, environment, rules=entry)
    cases = [case for case in result["cases"] if case["rule"] == "fixture-decide"]
    assert cases and cases[0]["status"] == "blocked", cases
    assert code == 0


def test_doctor_support_reads_the_one_home(tmp_path, monkeypatch):
    """The doctor's folder helper reads the one home: it answers what
    tests.tool_path's ``interpreter_env`` answers, and ``base_environ`` lays
    the same entry over its environment, so the doctor's tests and the
    shim's cannot drift apart."""
    import tests.tool_path as tp
    from tests.unit import _doctor_support as sup

    distinct = str(tmp_path / "interpreter-folder")
    monkeypatch.setattr(tp, "interpreter_env",
                        lambda: {"UV_PYTHON_INSTALL_DIR": distinct})
    assert sup.uv_python_dir() == distinct
    environment = sup.base_environ(tmp_path)
    assert environment["UV_PYTHON_INSTALL_DIR"] == distinct
