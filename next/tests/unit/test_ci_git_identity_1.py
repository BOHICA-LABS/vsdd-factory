"""The suite's git is its own (CI-3): an identity and no developer configuration.

Holds the arrangement tests/conftest.py makes in pytest_configure: a
session git-configuration file that answers the suite's ``user.name`` and
``user.email``, the system configuration excluded (``GIT_CONFIG_NOSYSTEM``),
and a commit in a fresh scratch repository succeeding with git forbidden
to guess. ``test_sessionfinish_removes_the_git_conf_folder`` drives
pytest_sessionfinish directly and holds that the session's
git-configuration folder is removed. The second round's tests hold the
other halves of the arrangement: a second copy of the conftest's hooks,
driven inside a run the way tests/lint/test_lint_cache.py drives its,
leaves the run's own configuration in force when it is done -- absent
variables included -- and a child run that carries a person's own
``GIT_CONFIG_GLOBAL`` answers the suite's identity all the same. The
table ``ci_git_identity_breaks.json`` beside this file records the breaks
of the rounds; the last test holds that each break's ``old`` text stands
exactly once in the file it names, so the breaks tool can apply it.
"""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from tests.tree import ROOT as _TREE, tree_path

HERE = Path(__file__).resolve().parent
SUITE = HERE.parent
SUITE_EMAIL = "tests@example.invalid"


def test_session_answers_the_suite_identity():
    env_file = os.environ["GIT_CONFIG_GLOBAL"]
    assert Path(env_file).is_file(), env_file
    out = subprocess.run(["git", "config", "--global", "user.email"],
                         capture_output=True, text=True, check=True)
    assert out.stdout.strip() == SUITE_EMAIL
    name = subprocess.run(["git", "config", "--global", "user.name"],
                          capture_output=True, text=True, check=True)
    assert name.stdout.strip() == "vsdd tests"
    conf_dir = Path(env_file).parent
    session_cache = os.environ.get("XDG_CACHE_HOME") or ""
    assert not str(conf_dir).startswith(session_cache + os.sep), conf_dir
    real_root = Path.home() / ".cache" / "vsdd-factory" / "pycache"
    assert not str(conf_dir).startswith(str(real_root) + os.sep), conf_dir


def test_no_reading_of_the_system_configuration():
    assert os.environ.get("GIT_CONFIG_NOSYSTEM") == "1"


def test_commit_in_a_fresh_scratch_repository_with_guessing_forbidden(tmp_path):
    subprocess.run(["git", "init", str(tmp_path)], check=True, capture_output=True)
    done = subprocess.run(
        ["git", "-C", str(tmp_path), "-c", "user.useConfigOnly=true",
         "commit", "--allow-empty", "-m", "root"],
        capture_output=True, text=True)
    assert done.returncode == 0, done.stderr


def test_sessionfinish_removes_the_git_conf_folder():
    spec = importlib.util.spec_from_file_location(
        "suite_conftest_ci3", SUITE / "conftest.py")
    conftest = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(conftest)
    folder = Path(tempfile.mkdtemp(prefix="vsdd-ci3-probe-"))
    probe = folder / "gitconf"
    probe.mkdir()
    saved = dict(conftest._SESSION)
    try:
        conftest._SESSION.clear()
        conftest._SESSION["real_root"] = folder / "never-written"
        conftest._SESSION["roots"] = ()
        conftest._SESSION["before"] = {}
        conftest._SESSION["git_conf"] = probe

        class _Session:
            exitstatus = 0
        conftest.pytest_sessionfinish(_Session(), 0)
        assert not probe.exists()
    finally:
        conftest._SESSION.clear()
        conftest._SESSION.update(saved)
        shutil.rmtree(folder, ignore_errors=True)


def _load_conftest_copy(name):
    spec = importlib.util.spec_from_file_location(name, SUITE / "conftest.py")
    conftest = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(conftest)
    return conftest


class _SessionStub:
    exitstatus = 0


def test_a_second_copy_of_the_hooks_leaves_the_run_arrangement_in_force(monkeypatch, tmp_path):
    """A second copy of the conftest, driven inside a run the way
    tests/lint/test_lint_cache.py drives its, leaves the run's own git
    arrangement in force when its finish has run: the session's
    configuration file back in ``GIT_CONFIG_GLOBAL``, the file on the disk,
    the system configuration excluded still. Where the run carried no
    ``GIT_CONFIG_GLOBAL``, the copy's finish leaves the variable absent
    again, instead of naming a removed file."""
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.environ["GIT_CONFIG_GLOBAL"])
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", os.environ["GIT_CONFIG_NOSYSTEM"])
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "xdg-a"))
    session_global = os.environ["GIT_CONFIG_GLOBAL"]

    copy = _load_conftest_copy("suite_conftest_ci3_r2_copy_a")
    copy.pytest_configure(None)
    copy.pytest_sessionfinish(_SessionStub(), 0)
    in_force = os.environ["GIT_CONFIG_GLOBAL"]
    assert in_force == session_global, in_force
    assert Path(in_force).is_file(), in_force
    assert os.environ["GIT_CONFIG_NOSYSTEM"] == "1"
    email = subprocess.run(["git", "config", "--global", "user.email"],
                           capture_output=True, text=True, check=True)
    assert email.stdout.strip() == SUITE_EMAIL

    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "xdg-b"))
    monkeypatch.delenv("GIT_CONFIG_GLOBAL")
    copy = _load_conftest_copy("suite_conftest_ci3_r2_copy_b")
    copy.pytest_configure(None)
    assert os.environ["GIT_CONFIG_NOSYSTEM"] == "1"
    copy.pytest_sessionfinish(_SessionStub(), 0)
    assert "GIT_CONFIG_GLOBAL" not in os.environ
    assert os.environ["GIT_CONFIG_NOSYSTEM"] == "1"


def test_a_run_carrying_a_persons_global_configuration_still_answers_the_suite_identity(tmp_path):
    """A child run that carries a person's own ``GIT_CONFIG_GLOBAL`` answers
    the suite's identity all the same: the conftest replaces the ambient
    value instead of falling back to it (the setdefault break). The test
    holds that in the ordinary environment, where no ambient value need
    exist. The child writes no bytecode (``-B`` and the variable) and its
    temporary folders live under ``tmp_path``: nothing is left beside it."""
    persons = tmp_path / "persons-gitconfig"
    persons.write_text("[user]\n    email = person@example.test\n", encoding="utf-8")
    tempdir = tmp_path / "tmp"
    tempdir.mkdir()
    env = dict(os.environ)
    env["GIT_CONFIG_GLOBAL"] = str(persons)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["TMPDIR"] = str(tempdir)
    child = subprocess.run(
        [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
         "tests/unit/test_ci_git_identity_1.py::test_session_answers_the_suite_identity"],
        cwd=_TREE, env=env, capture_output=True, text=True, timeout=600)
    assert child.returncode == 0, child.stdout + child.stderr


def test_breaks_table_old_texts_stand_once():
    table = json.loads((HERE / "ci_git_identity_breaks.json").read_text(encoding="utf-8"))
    assert table, "the breaks table is not empty"
    for row in table:
        text = (tree_path(row["file"])).read_text(encoding="utf-8")
        count = text.count(row["old"])
        assert count == 1, f'{row["id"]}: {row["file"]} holds the old text {count} times'
