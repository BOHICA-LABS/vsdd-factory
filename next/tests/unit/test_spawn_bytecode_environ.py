"""The suite's bytecode switch reaches the children of the run (ORCH-73).

tests/conftest.py turns bytecode writing off with the run-time statement
``sys.dont_write_bytecode = True`` and, beside it, by putting
``PYTHONDONTWRITEBYTECODE=1`` into ``os.environ``. The statement binds one
interpreter; a child that is a new interpreter -- a spawn child of
multiprocessing among them, as the gate-release tests start -- takes its
flags from ``sys.flags`` and never loads the conftest, and so knows the
run-time switch of its parent from nowhere. The variable travels where
statements do not: the environment.

These tests hold the line however this suite was started, with or without
``-B``: without the conftest's statement, both fail under ``python -B -m
pytest`` and under ``python -m pytest`` alike, because the child pytest of
the second test always starts without ``-B`` and without the variable.

The module imports nothing of the plugin package: it measures the
mechanism, not a side effect of a ``vsdd`` import.
"""

import multiprocessing
import os
import subprocess
import sys
from pathlib import Path

import pytest

# The suite's root, next/: two levels above this file's tests/unit folder,
# where the child pytest must run for the node id to resolve.
NEXT = Path(__file__).resolve().parents[2]

#: The variable that arms the inner test with a scratch directory. The
#: outer test of the second pair sets it in the child pytest's environment
#: only; a run that does not carry it skips, which the outer test reads
#: from the child's output and refuses.
ARM_VARIABLE = "VSDD_SPAWN_BYTECODE_TEST_SCRATCH"

#: The node id the child pytest runs: the inner test alone, one process.
INNER_NODE = (
    "tests/unit/test_spawn_bytecode_environ.py"
    "::test_probe_imports_a_package_under_a_spawn_child"
)

#: The package the outer test writes into the scratch directory, one
#: module whose only content is its own presence.
PROBE_PACKAGE_NAME = "spawn_probe_pkg"


def _probe_target(scratch: str) -> None:
    """The spawn child's whole work: import the scratch package.

    Runs in a new interpreter dressed by whatever ``sys.flags`` and
    environment it was born with -- which is exactly what the outer test
    measures. It imports nothing else, least of all the plugin package.
    """
    import importlib

    sys.path.insert(0, scratch)
    importlib.import_module(PROBE_PACKAGE_NAME)


def test_suite_process_carries_the_variable(tmp_path):
    """(1) The suite's own process has the variable set to ``1``, and the
    conftest's own statements are what put it there: a child started
    WITHOUT the variable -- the name taken out of the environment it is
    given, and popped again by the child before anything is imported --
    that imports the conftest's module answers with the variable ``1`` and
    the run-time switch set, so no environment the caller brought can
    satisfy this test for the conftest (ORCH-73; the finding ORCH-86). The
    child points ``sys.pycache_prefix`` at a directory of its own before it
    turns the switch off and executes the conftest's module, so the
    bytecode the import writes stands under the prefix and nothing is
    written beside a source; the test holds that the conftest's own
    bytecode is there. The second test is the one that holds the line into
    the children of the run, a spawn child among them: it never loads the
    conftest and is armed by the environment alone."""
    assert os.environ.get("PYTHONDONTWRITEBYTECODE") == "1", (
        "PYTHONDONTWRITEBYTECODE is not 1 in the suite's own environment: "
        "tests/conftest.py must put it beside its run-time statement, or a "
        "spawn child of multiprocessing writes bytecode again"
    )
    prefix = tmp_path / "pycache"
    child_environment = {
        key: value
        for key, value in os.environ.items()
        if key not in ("PYTHONDONTWRITEBYTECODE", "PYTHONPYCACHEPREFIX")
    }
    done = subprocess.run(
        [sys.executable, "-B", "-c",
         "import importlib.util, os, sys\n"
         "sys.pycache_prefix = sys.argv[2]\n"
         "sys.dont_write_bytecode = False\n"
         "os.environ.pop('PYTHONDONTWRITEBYTECODE', None)\n"
         "spec = importlib.util.spec_from_file_location("
         "'the_suite_conftest', sys.argv[1])\n"
         "module = importlib.util.module_from_spec(spec)\n"
         "spec.loader.exec_module(module)\n"
         "print(os.environ.get('PYTHONDONTWRITEBYTECODE'))\n"
         "print(int(sys.dont_write_bytecode))\n",
         str(NEXT / "tests" / "conftest.py"),
         str(prefix)],
        env=child_environment, capture_output=True, text=True, timeout=120,
        cwd=str(NEXT),
    )
    assert done.returncode == 0, done.stderr[-2000:]
    variable, switch = done.stdout.split()
    assert variable == "1", (
        f"the conftest's own import left the variable {variable!r} in a "
        f"child that started without it: {done.stderr[-800:]}"
    )
    assert switch == "1", (
        f"the conftest's import left the run-time switch unset: {done.stdout}"
    )
    # The import ran with the switch off, so its bytecode had to go
    # somewhere: the prefix, set before the module was executed. The
    # prefix starts empty, so this holds deterministically -- a check on
    # next/tests/__pycache__ alone would pass whenever a valid cache
    # already stands there.
    written = sorted(
        str(path.relative_to(prefix))
        for path in prefix.rglob("*conftest*.pyc")
    )
    assert written, (
        "the conftest's bytecode stands nowhere under the pycache prefix: "
        "either the import wrote no cache or sys.pycache_prefix was not "
        "set in the child before it executed the conftest's module, and "
        "the cache went to next/tests/__pycache__ beside the source"
    )


def test_spawn_pytest_child_leaves_no_pycache(tmp_path):
    """(2) A pytest started without -B and without the variable still
    leaves no bytecode under a package its spawn child imports.

    The outer test writes a small package into the scratch directory, then
    starts a child pytest WITHOUT ``-B`` and with the variable taken out of
    the child's environment -- a suite started as the helper starts it. The
    child's own cache prefix (``PYTHONPYCACHEPREFIX`` of this test's own,
    under ``tmp_path``) catches what pytest writes before the conftest arms
    itself -- the conftest's and the tests package's bytecode -- so the run
    adds nothing beside a source under ``next/tests`` either (finding
    co-tests-late-b-C2-2). The child's own run loads the conftest, and
    whatever switch the conftest gives its children is what the spawn
    grandchild of the inner test carries when it imports the scratch
    package. The outer test holds that the child pytest passed, that the
    inner test ran rather than skipped -- read from the child's own output
    -- and that no ``__pycache__`` stands under the scratch package
    afterwards."""

    scratch = tmp_path / "spawn-probe"
    package = scratch / PROBE_PACKAGE_NAME
    package.mkdir(parents=True)
    (package / "__init__.py").write_text(
        '"""A package to import: its content is only its presence."""\n'
        "\n"
        'NAME = "spawn-probe"\n',
        encoding="utf-8",
    )
    child_pycache = tmp_path / "child-pycache"

    # What this run may not add: names and modification times of every file
    # under next/tests/__pycache__, taken before the child is started. A
    # tree whose cache folder starts empty shows a write the clearest.
    watched = NEXT / "tests" / "__pycache__"

    def cache_state() -> dict:
        if not watched.is_dir():
            return {}
        return {
            str(path.relative_to(watched)): path.stat().st_mtime_ns
            for path in sorted(watched.rglob("*"))
            if path.is_file()
        }

    caches_before = cache_state()

    # The child pytest starts as a fresh suite does: no -B on its command
    # line, no bytecode variable in its environment. The ambient cache
    # prefix is stripped with the variable -- this test's own prefix takes
    # its place, so pytest's first writes land under it and not beside a
    # source under next/tests. The switch can reach its children only
    # through the conftest's own statement.
    child_environment = {
        key: value
        for key, value in os.environ.items()
        if key not in ("PYTHONDONTWRITEBYTECODE", "PYTHONPYCACHEPREFIX")
    }
    child_environment[ARM_VARIABLE] = str(scratch)
    child_environment["PYTHONPYCACHEPREFIX"] = str(child_pycache)
    child = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
         INNER_NODE],
        cwd=NEXT,
        env=child_environment,
        capture_output=True,
        text=True,
        timeout=600,
    )
    output = (child.stdout + child.stderr)[-4000:]
    assert child.returncode == 0, f"the child pytest failed:\n{output}"

    # The inner test ran in the child, not skipped: the child's own output
    # says one test passed. A skipped inner test measures nothing.
    assert "1 passed" in child.stdout, (
        f"the inner test did not pass in the child pytest:\n{output}"
    )

    leftovers = sorted(
        str(path.relative_to(scratch)) for path in scratch.rglob("__pycache__")
    )
    assert leftovers == [], (
        "__pycache__ stands under the scratch package: the spawn child "
        "imported it with bytecode writing on, so the conftest's variable "
        f"did not reach the grandchildren: {leftovers}"
    )

    caches_after = cache_state()
    added = sorted(set(caches_after) - set(caches_before))
    gone = sorted(set(caches_before) - set(caches_after))
    changed = sorted(
        name for name in caches_after
        if name in caches_before and caches_after[name] != caches_before[name]
    )
    assert caches_after == caches_before, (
        "the child pytest's run added files to next/tests/__pycache__ "
        f"(names and mtimes before, then after): {added} added, "
        f"{gone} gone, changed: {changed}"
    )


def test_probe_imports_a_package_under_a_spawn_child():
    """Armed only where ``ARM_VARIABLE`` names a scratch directory.

    In the suite's own process it skips (nothing armed it); it is meant for
    the child pytest of ``test_spawn_pytest_child_leaves_no_pycache``, where
    it starts the spawn child that imports the probe package. The import is
    the whole experiment: the bytecode it writes, or does not, is the only
    thing the outer test reads. The spawn child inherits the child pytest's
    cache prefix, and the prefix's mirror keeps no ``__pycache__`` folder of
    its own -- so this test counts the probe package's ``__pycache__`` under
    the scratch directory AND, under ``PYTHONPYCACHEPREFIX``, every ``.pyc``
    of the mirror that names the probe package: a cache written under the
    prefix is the conftest's switch lost, exactly as one written beside the
    probe would be, and a count of the scratch alone would let it hide."""
    scratch = os.environ.get(ARM_VARIABLE)
    if not scratch:
        pytest.skip(f"not armed: {ARM_VARIABLE} does not name a scratch directory")
    context = multiprocessing.get_context("spawn")
    process = context.Process(target=_probe_target, args=(scratch,))
    process.start()
    process.join(300)
    assert process.exitcode == 0, (
        f"the spawn child of the probe exited {process.exitcode}"
    )
    caches = sorted(
        str(path)
        for path in Path(scratch).rglob("__pycache__")
        if path.parent.name == PROBE_PACKAGE_NAME
    )
    inherited_prefix = os.environ.get("PYTHONPYCACHEPREFIX")
    if inherited_prefix and Path(inherited_prefix).is_dir():
        caches += sorted(
            str(path.relative_to(inherited_prefix))
            for path in Path(inherited_prefix).rglob("*.pyc")
            if PROBE_PACKAGE_NAME in path.parts
        )
    assert caches == [], (
        "bytecode of the probe package stands beside it or under the "
        f"inherited cache prefix: the spawn child imported it with "
        f"bytecode writing on: {caches}"
    )
