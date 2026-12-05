"""The unit-side tests of the round fix-origin-riders.

Three riders live here. ORCH-174: two sources of one byte length, both gate
runs inside one second, are seen apart by the gate, because the fixture's
test command writes no bytecode for the project under test. ORCH-192: the
suite's scratch repositories read no ignore rule from outside the session --
the session gitconfig of ``tests/conftest.py`` names empty excludes and
attributes files of its own, so a global ignore file reaches no repository
of the run. widen-origin-refusals-r3-C1-2: the autouse fixture
``origin_refused_asserted`` of ``tests/conftest.py``, the guard of the
origin-refusal class's green half, is measured by a probe of its own."""

import ast
import json as _json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from tests.unit import gate_project
from tests.unit.gate_project import STORY


def test_equal_length_sources_are_seen_apart_by_the_gate(tmp_path):
    """ORCH-174: a pair of sources of one byte length is judged by the gate
    as what each source says, not as one of them twice.

    The trap this test holds shut: Python validates a ``__pycache__`` file by
    the source's mtime and size, so two sources of one length written inside
    one second can let a stale bytecode file stand for the later source. The
    fixture's own test command runs with ``-B`` (ORCH-174 part (1)), so the
    project under test gathers no bytecode of its own; under the break that
    takes the ``-B`` out, the red gate's test run plants one, and the green
    gate here runs the old behaviour and refuses, where it must pass."""
    from tests.unit import story_ready
    from tests.unit._repo import set_keys

    # the fixture's project, whose commands.test is the fixture's own
    # ``python -B -m pytest -q``: the other commands stand aside and the
    # report is the junit one, written by the committed pytest.ini
    root = story_ready.make_project(tmp_path)
    set_keys(root, "commands", test_report="junit:build/junit.xml", build="",
             lint="", format_check="", ui_check="", docs_check="", run="",
             mutation="", scan="")
    # the interpreter the fixture's bare ``python`` resolves to: the venv's
    # own, named by [commands.env]'s PATH, so the pytest the fixture's test
    # command means is the one this suite runs with
    venv_bin = str(Path(sys.executable).parent)
    set_keys(root, "commands.env", PATH=venv_bin + os.pathsep + os.environ["PATH"])
    red_test = (
        "import tally.blade\n\n\ndef test_the_behaviour():\n"
        "    assert tally.blade.sharpen(3) == 4\n"
    )
    ini = "[pytest]\naddopts = --junitxml=build/junit.xml\n"
    # The first source behaves differently from BLADE_FIXED and is one byte
    # long as BLADE_FIXED is: the pair the class shuts out.
    first = gate_project.BLADE_FIXED.replace("return teeth + 1", "return teeth + 2")
    assert first != gate_project.BLADE_FIXED
    assert len(first.encode()) == len(gate_project.BLADE_FIXED.encode())

    code, out, err = story_ready.run_vsdd(
        root, "survey", "story", "--subject", STORY, "--json",
        environ={"HOME": str(tmp_path),
                 "VSDD_CALLER": gate_project.write_caller(root, gate_project.IMPLEMENTER)})
    assert code == 0, err
    run_id = _json.loads(out).get("run_id", "")
    assert run_id, out

    gate_project.commit_story(
        root,
        {"tally/blade.py": first, "tests/test_blade.py": red_test,
         "pytest.ini": ini},
        "the story's work, test red at the story head")
    blade = (gate_project.worktree_of(root, STORY) / "tally" / "blade.py").resolve()
    stood = os.stat(blade).st_mtime_ns

    # The gates run in a child of their own, whose environment is built from
    # nothing (the form of test_kill_mid_measure_is_bounded): the fixture's
    # test command is then the run's one word on bytecode -- the suite's own
    # PYTHONDONTWRITEBYTECODE of tests/conftest.py reaches no grandchild --
    # and the break, which takes the -B out, is what lets the red gate's
    # test run plant the stale bytecode the green gate must not read.
    from tests.hooks.runner_helpers import PLUGIN

    py = str(PLUGIN / "py")

    def run(*words):
        # a fresh marker per call (the fence's form F2), as
        # test_kill_mid_measure_is_bounded's subprocesses take one
        env = {"HOME": str(tmp_path),
               "VSDD_CALLER": gate_project.write_caller(root, gate_project.IMPLEMENTER),
               "PATH": os.environ["PATH"], "PYTHONPATH": py}
        proc = subprocess.run(
            [sys.executable, "-B", "-c",
             "import sys; from vsdd.cli.dispatch import main; "
             "raise SystemExit(main(sys.argv[1:]))", "-C", str(root),
             *words, "--json"],
            capture_output=True, text=True, env=env, timeout=300)
        payload = _json.loads(proc.stdout) if proc.stdout.strip() else {}
        return proc.returncode, payload, proc.stderr

    # the red gate passes: the frozen test is red against the first source
    code, payload, err = run("gate", "red", "--story", STORY, "--run", run_id)
    if code != 0:
        pytest.fail(f"gate red refused here: {payload or err}")

    # the behaviour is written: one byte length again, and the mtime held to
    # the first source's, so a bytecode file the red run wrote (the break)
    # would be taken as valid for the second source
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED},
                              "the behaviour")
    os.utime(blade, ns=(stood, stood))
    code, payload, err = run("gate", "green", "--story", STORY, "--run", run_id)
    assert code == 0, f"the green gate refused the equal-length fix: {payload or err}"


def test_the_suite_scratch_repository_ignores_nothing_from_outside(tmp_path):
    """ORCH-192: a scratch repository of the suite reads no ignore rule from
    outside itself. The session gitconfig names empty excludes and attributes
    files (tests/conftest.py), so a global ignore file and a global
    attributes file -- planted here through ``XDG_CONFIG_HOME``, the place
    they come from on every machine, a CI runner's included -- reach no
    repository of the run: ``check-ignore`` answers 1 and ``check-attr``
    prints nothing. Breaks: the ``core.excludesFile`` line, or the
    ``core.attributesFile`` line, taken out of the session gitconfig -- the
    planted rule reaches the repository and this test fails on every
    machine."""
    xdg = tmp_path / "xdg"
    (xdg / "git").mkdir(parents=True)
    (xdg / "git" / "ignore").write_text(".claude\n", encoding="utf-8")
    (xdg / "git" / "attributes").write_text("* diff=planted\n", encoding="utf-8")
    # the session's own GIT_CONFIG_GLOBAL stays in force (it is the
    # arrangement under test, whose empty excludes and attributes files must
    # shadow the global ones); the system configuration stays out, so the
    # probe reads the same rules on every machine
    git_env = {
        "HOME": str(xdg), "XDG_CONFIG_HOME": str(xdg),
        "PATH": os.environ["PATH"], "GIT_CONFIG_NOSYSTEM": "1",
    }
    if os.environ.get("GIT_CONFIG_GLOBAL"):
        git_env["GIT_CONFIG_GLOBAL"] = os.environ["GIT_CONFIG_GLOBAL"]
    repo = tmp_path / "scratch"
    (repo / ".claude").mkdir(parents=True)
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True, capture_output=True,
                   env=git_env)
    subprocess.run(["git", "config", "user.name", "vsdd tests"], cwd=repo,
                   check=True, capture_output=True, env=git_env)
    subprocess.run(["git", "config", "user.email", "tests@example.invalid"], cwd=repo,
                   check=True, capture_output=True, env=git_env)
    (repo / ".claude" / "settings.local.json").write_text("{}\n", encoding="utf-8")
    probe = subprocess.run(
        ["git", "check-ignore", "-v", "--", ".claude/settings.local.json"],
        cwd=repo, capture_output=True, text=True, env=git_env)
    assert probe.returncode == 1, (
        "the scratch repository ignored a path by a rule from outside it: "
        f"{probe.stdout!r} {probe.stderr!r}")
    attrs = subprocess.run(
        ["git", "check-attr", "-a", "--", ".claude/settings.local.json"],
        cwd=repo, capture_output=True, text=True, env=git_env)
    assert attrs.stdout.strip() == "", (
        "the scratch repository read an attribute by a rule from outside it: "
        f"{attrs.stdout!r} {attrs.stderr!r}")
    # the file is offered by a plain add, as the cutover test adds its project
    staged = subprocess.run(["git", "add", "--", ".claude"], cwd=repo,
                            capture_output=True, text=True, env=git_env)
    assert staged.returncode == 0, staged.stderr
    listed = subprocess.run(["git", "status", "--porcelain"], cwd=repo,
                            capture_output=True, text=True, env=git_env)
    assert "A  .claude/settings.local.json" in listed.stdout, listed.stdout


_PROBE_HEAD = "import json\nimport pytest\n\n\n"


def _probe_file(folder: Path, marked: bool) -> Path:
    """One probe test whose project writes an ``origin.refused`` event into
    its own ``tmp_path``: the unmarked twin the fixture must fail, and the
    marked twin that asserts its refusal and answers nothing."""
    deco = "@pytest.mark.origin_refused\n" if marked else ""
    body = (
        "def test_refusal_probe(tmp_path):\n"
        "    events = tmp_path / 'p' / '.factory' / 'local' / 'events'\n"
        "    events.mkdir(parents=True)\n"
        "    (events / 'x.jsonl').write_text(\n"
        "        json.dumps({'type': 'origin.refused'}) + chr(10),\n"
        "        encoding='utf-8')\n"
    )
    folder.mkdir(parents=True, exist_ok=True)
    probe = folder / "test_probe.py"
    probe.write_text(_PROBE_HEAD + deco + body, encoding="utf-8")
    return probe


def _run_probe(probe: Path, home: Path) -> tuple[int, str]:
    """One run of ``pytest`` over the probe from ``next/``, with the suite's
    own ``tests.conftest`` loaded as the plugin (the probe lies outside the
    package, so no conftest of the tree is read on its own)."""
    from tests.hooks.runner_helpers import PLUGIN

    next_root = Path(__file__).resolve().parents[2]
    proc = subprocess.run(
        [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
         "-p", "tests.conftest", str(probe)],
        cwd=next_root, capture_output=True, text=True, timeout=300,
        env={"HOME": str(home), "PATH": os.environ["PATH"],
             "PYTHONDONTWRITEBYTECODE": "1",
             "PYTHONPATH": str(Path(PLUGIN) / "py")})
    return proc.returncode, proc.stdout


def test_the_origin_refused_fixture_fails_an_unasserted_refusal(tmp_path):
    """widen-origin-refusals-r3-C1-2: the autouse fixture
    ``origin_refused_asserted`` of ``tests/conftest.py`` is the guard of the
    class's green half. A test whose own temp project holds an
    ``origin.refused`` event the test does not assert is failed at the
    teardown with the fixture's message; its marked twin, which asserts the
    refusal, answers nothing. Break: the teardown check removed, and the
    first run here answers no error."""
    code, out = _run_probe(_probe_file(tmp_path / "plain", marked=False), tmp_path)
    assert code != 0, out
    assert "1 passed" in out and "1 error" in out, out
    assert "origin.refused event" in out, out

    code, out = _run_probe(_probe_file(tmp_path / "marked", marked=True), tmp_path)
    assert code == 0, out
    assert "1 passed" in out and "1 error" not in out, out


def _is_fixture(node) -> bool:
    for deco in node.decorator_list:
        got = deco.func if isinstance(deco, ast.Call) else deco
        if isinstance(got, ast.Attribute) and got.attr == "fixture":
            return True
        if isinstance(got, ast.Name) and got.id == "fixture":
            return True
    return False


def _module_aliases(tree):
    """The names ``vsdd.state`` and ``vsdd.state.verdicts`` are bound to in
    one module, under any alias, whole-module."""
    state_aliases, verdicts_aliases = set(), set()

    def hear(binding, full):
        if full == "vsdd.state":
            state_aliases.add(binding or "vsdd")
        elif full == "vsdd.state.verdicts":
            verdicts_aliases.add(binding or "verdicts")

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for one in node.names:
                hear(one.asname, one.name)
        elif isinstance(node, ast.ImportFrom) and node.module == "vsdd.state":
            for one in node.names:
                hear(one.asname, "vsdd.state.verdicts" if one.name == "verdicts" else "")
    return state_aliases, verdicts_aliases


def _walk_own(root):
    """The nodes of one statement's own scope: a nested function is not the
    teardown."""
    stack = list(ast.iter_child_nodes(root))
    while stack:
        node = stack.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            continue
        yield node
        stack.extend(ast.iter_child_nodes(node))


def _is_state_module(node, state_aliases) -> bool:
    if isinstance(node, ast.Name):
        return node.id in state_aliases
    return (isinstance(node, ast.Attribute) and node.attr == "state"
            and isinstance(node.value, ast.Name) and node.value.id == "vsdd")


def _pops_the_flat_name(node, state_aliases) -> bool:
    """A call ``X.__dict__.pop("verdict", ...)``, or ``vars(X).pop(...)``,
    with ``X`` the ``vsdd.state`` module under any alias."""
    if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and node.func.attr == "pop"):
        return False
    holder = node.func.value
    if isinstance(holder, ast.Attribute):
        if holder.attr != "__dict__" or not _is_state_module(holder.value, state_aliases):
            return False
    elif isinstance(holder, ast.Call):
        if not (isinstance(holder.func, ast.Name) and holder.func.id == "vars"
                and len(holder.args) == 1
                and _is_state_module(holder.args[0], state_aliases)):
            return False
    else:
        return False
    return bool(node.args) and isinstance(node.args[0], ast.Constant) \
        and node.args[0].value == "verdict"


def test_every_verdict_fixture_teardown_lifts_the_facade():
    """WB-origin-refusals-r4-1: every collected fixture that stands a fake
    ``vsdd.state.verdicts.verdict`` in lifts the facade's flat name at its
    teardown. A read of ``vsdd.state.verdict`` while the fake stood
    materialized the flat name on the package, where it outlives the test
    and stands for a later test of another file in the same process; the
    teardown drops it -- ``state_pkg.__dict__.pop("verdict", None)``, or
    ``vars(...)`` of the same module. Every module under ``tests/`` is
    scanned, the shared helper modules among them, not only the test
    modules (fix-origin-riders-C2-2): a helper no test registers as a
    plugin would bring the leak in without a failure here. The rows of
    breaks that take the pop out of a copy fail here."""
    tests_root = Path(__file__).resolve().parents[1]
    broken = []
    for path in sorted(tests_root.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), str(path))
        state_aliases, verdicts_aliases = _module_aliases(tree)
        for node in tree.body:
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            if not _is_fixture(node):
                continue
            patched = any(
                isinstance(one, ast.Attribute)
                and one.attr == "verdict"
                and isinstance(one.value, ast.Name)
                and one.value.id in verdicts_aliases
                for stmt in node.body if isinstance(stmt, ast.Assign)
                for one in stmt.targets)
            if not patched:
                continue
            cut = None
            for index, stmt in enumerate(node.body):
                if any(isinstance(x, (ast.Yield, ast.YieldFrom))
                       for x in ast.walk(stmt)):
                    cut = index
                    break
            lifted = cut is not None and any(
                _pops_the_flat_name(x, state_aliases)
                for stmt in node.body[cut + 1:] for x in _walk_own(stmt))
            if not lifted:
                broken.append(f"{path.relative_to(tests_root.parent)}:"
                              f"{node.lineno} ({node.name})")
    assert not broken, (
        "fixtures that stand vsdd.state.verdicts.verdict in and lift no flat "
        "name at their teardown (WB-origin-refusals-r4-1): " + ", ".join(broken))
