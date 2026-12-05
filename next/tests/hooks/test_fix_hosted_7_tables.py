"""The root conftest's fixtures for the walls' tables binding, held from
outside (ORCH-486 e).

The loader fixture ``policy_tables_bound_once`` binds the three modules
that take ``vsdd.hooks.policy.tables`` by name before any test can replace
the function; the guard ``policy_tables_standing`` fails, by its own name,
a test that leaves a stale stand-in behind. Neither fixture's own process
can show the order leak they end, so cases (i), (ii) and (iv) each run in
a fresh interpreter. Cases (i) and (ii) run the leaving test
``tests/hooks/test_auto_allow_inputs.py::test_recursive_reader_without_product_classes``
and then the corpus test, in that order, in one fresh process. Case (iii)
reads the guard's own judging in this process, on module objects made for
it. Case (iv), ``test_the_loader_binds_write_scopes_before_any_window``,
runs a made test file, ``tests/hooks/test_made_bound_window.py``, alone,
in a fresh interpreter, in a copy of the tests tree with the loader kept.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import types
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]

LEAVING = ("tests/hooks/test_auto_allow_inputs.py"
           "::test_recursive_reader_without_product_classes")
CORPUS = "tests/hooks/test_walls_read_corpus.py::test_corpus_passes"

LOADER = ('@pytest.fixture(autouse=True, scope="session")\n'
          "def policy_tables_bound_once():")

GUARD_MESSAGE = "stale copy of vsdd.hooks.policy.tables"

# The made test file of case (iv): it opens a window around
# ``vsdd.hooks.policy.tables`` and imports the laziest binder of the three
# inside it. With the loader standing, the import is no import -- the
# module is bound already and holds the real function; with the loader's
# third import gone, the window's first import copies the stand-in.
MADE_BOUND_TEST = """\
import sys

import vsdd.hooks.policy as policy


def test_write_scopes_is_bound_before_any_window():
    for name in ("vsdd.hooks.paths", "vsdd.rules.read_walls",
                 "vsdd.rules.write_scopes"):
        assert name in sys.modules, name
    real = policy.tables
    stand_in = lambda: None  # noqa: E731
    policy.tables = stand_in
    try:
        import vsdd.rules.write_scopes  # noqa: F401
        assert vsdd.rules.write_scopes.tables is not stand_in
        assert vsdd.rules.write_scopes.tables is real
    finally:
        policy.tables = real
"""


def _fresh_pytest(node_ids, cwd):
    """One fresh interpreter over ``node_ids``: its own pytest, no cache,
    the environment of the run, bytecode off. ``cwd`` is the tree the run
    treats as ``next/``."""
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONPATH"] = os.pathsep.join(
        filter(None, [str(NEXT / "plugins" / "vsdd-factory" / "py"),
                      env.get("PYTHONPATH", "")]))
    done = subprocess.run(
        [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
         "-rf", *node_ids],
        cwd=cwd, env=env, capture_output=True, text=True, timeout=900)
    return done.returncode, (done.stdout or "") + (done.stderr or "")


def _last_line(out: str) -> str:
    lines = [line.strip() for line in out.splitlines() if line.strip()]
    return lines[-1] if lines else ""


def test_leaving_test_then_corpus_test_pass():
    """Case (i): in a fresh process over this tree's tests, the leaving
    test followed by the corpus test, both pass -- the loader has bound the
    walls' modules before any test can replace the function, so the corpus
    meets walls that deny by class."""
    code, out = _fresh_pytest([LEAVING, CORPUS], NEXT)
    assert code == 0, out[-4000:]
    assert _last_line(out).startswith("2 passed"), _last_line(out)


def test_the_guard_names_the_culprit_without_the_loader(tmp_path):
    """Case (ii): a scratch copy of the tests tree whose root conftest has
    the loader taken out, the guard kept: the guard fails the leaving test,
    by its own name, with the module it found stale -- and puts the real
    function back, so the corpus test that follows in the same process is
    green."""
    copy = tmp_path / "next"
    copy.mkdir()
    shutil.copytree(NEXT / "tests", copy / "tests")
    shutil.copy2(NEXT / "pyproject.toml", copy / "pyproject.toml")
    os.symlink(NEXT / "plugins", copy / "plugins")
    os.symlink(NEXT / "tools", copy / "tools")
    conftest = copy / "tests" / "conftest.py"
    text = conftest.read_text(encoding="utf-8")
    start = text.index(LOADER)
    banner = text.index("\n# -------------------------------------"
                        "--------------------------------------\n"
                        "# The suite's default verdict of the step store",
                        start)
    stripped = text[:start].rstrip("\n") + "\n\n\n" + text[banner + 1:]
    assert "policy_tables_bound_once" not in stripped
    assert "def policy_tables_standing" in stripped
    compile(stripped, "conftest.py", "exec")
    conftest.write_text(stripped, encoding="utf-8")

    code, out = _fresh_pytest([LEAVING, CORPUS], copy)
    assert code == 1, out[-4000:]
    assert ("ERROR at teardown of "
            "test_recursive_reader_without_product_classes") in out, out[-4000:]
    assert GUARD_MESSAGE in out, out[-4000:]
    assert any(module in out for module in ("vsdd.rules.read_walls",
                                            "vsdd.hooks.paths")), out[-4000:]
    assert "ERROR at teardown of test_corpus_passes" not in out, out[-4000:]
    assert _last_line(out).startswith("2 passed, 1 error"), _last_line(out)


def test_the_guard_reading_on_made_modules():
    """Case (iii): the guard's own reading on module objects made here -- a
    name ``tables`` that is not the real function is named; the real
    function is not; a ``tables`` of the ``vsdd`` package's own (the
    surveys' one) is not; a module's own ``def tables`` under the module's
    own name (a helper of the tests tree, say) is not: the definition of
    the holder itself is never a stale copy (fix-hosted-7-C1-1)."""
    import tests.conftest as suite_conftest
    import vsdd.hooks.policy as policy_module
    from vsdd.state import surveys as surveys_module

    stranger = types.ModuleType("stranger_holder")
    stranger.tables = lambda: None  # not the real function: a stand-in
    holder = types.ModuleType("real_holder")
    holder.tables = policy_module.tables
    lawful = types.ModuleType("lawful_holder")
    lawful.tables = surveys_module.tables
    # A module of the tests tree of its own, whose ``tables`` is no
    # binder of the policy function but the module's own definition: its
    # function's ``__module__`` is the module's own name.
    own_home = types.ModuleType("tests.unit.some_helper")
    exec("def tables():\n    return ()\n", own_home.__dict__)
    assert own_home.tables.__module__ == "tests.unit.some_helper"

    stale = suite_conftest._stale_tables_holders(
        policy_module.tables,
        [("stranger", stranger), ("real", holder), ("lawful", lawful),
         ("tests.unit.some_helper", own_home)])
    assert "stranger" in stale
    assert "real" not in stale
    assert "lawful" not in stale
    assert "tests.unit.some_helper" not in stale


def test_the_loader_binds_write_scopes_before_any_window(tmp_path):
    """Case (iv): a scratch copy of the tests tree as case (ii) makes it,
    the loader kept whole this time, and one made test file run alone in a
    fresh process: the three binders stand in ``sys.modules`` before the
    made test opens its window, and importing ``vsdd.rules.write_scopes``
    inside the window cannot copy the stand-in (ORCH-486 b,
    fix-hosted-7-C1-2: the loader's third import is held)."""
    copy = tmp_path / "next"
    copy.mkdir()
    shutil.copytree(NEXT / "tests", copy / "tests")
    shutil.copy2(NEXT / "pyproject.toml", copy / "pyproject.toml")
    os.symlink(NEXT / "plugins", copy / "plugins")
    os.symlink(NEXT / "tools", copy / "tools")
    made = copy / "tests" / "hooks" / "test_made_bound_window.py"
    made.write_text(MADE_BOUND_TEST, encoding="utf-8")

    code, out = _fresh_pytest([made.relative_to(copy).as_posix()], copy)
    assert code == 0, out[-4000:]
    assert _last_line(out).startswith("1 passed"), _last_line(out)
