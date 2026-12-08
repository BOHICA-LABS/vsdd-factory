"""The harness chore's create grant (finding ORCH-480): through the real
hook, and once through the real hook and the real plan.

The harness chore of a codebase with no suite is a chore story whose
resolved implement method is ``toolchain``; its write scope held
configuration alone, so the runner the configured test command named could
not be written by the agent the plan gave the story to. This file holds the
cases of the grant ``source:create@toolchain`` / ``tests:create@toolchain``
(allowed: new files in the classes ``source`` and ``tests`` in a chore
story of that method, a change of an existing file still ``create_only``,
another method and other callers unchanged) and the chain of the finding's
part (3): ``planlib.lacks`` names ``harness``, devops creates the runner and
a first test through the real hook, the configured test command writes its
JUnit report, the real green gate reads it, and ``lacks`` no longer names
``harness``.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from tests.design import design_path
from tests.hooks import rule_projects
from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from vsdd.hooks import registry

STORY = "S-9.02"


def _rule_row(rule_id: str):
    return next(entry for entry in registry.RULES if entry.id == rule_id)


def _story(tmp_path, impl_method: str, kind: str = "chore"):
    """A surveyed story with a red record, its ``impl_method`` set the way
    the case-table fixtures set theirs (after the survey, which is how the
    story file is read at hook time)."""
    p = rule_projects.story_project(tmp_path, kind=kind)
    rule_projects.red(p)
    rule_projects.set_front(p.root, p.story, "impl_method", impl_method)
    return p


def _judged(p, relative: str, agent_type: str = "vsdd-factory:devops", tool: str = "Write"):
    """One judged file write by ``agent_type`` in the story's worktree,
    through the real hook runner with the write-scopes rule alone."""
    payload = helpers.payload("PreToolUse/walls-write-write.json")
    payload["cwd"] = str(p.worktree)
    payload["agent_type"] = agent_type
    payload["tool_name"] = tool
    payload["tool_input"]["file_path"] = str(p.worktree / relative)
    entries = (_rule_row("write-scopes"),)
    return helpers.run_hook(payload, "gate", entries=entries, env=base_env(p.root))


def _assert_allowed(code, _out, err):
    assert code == 0, err


def _assert_blocked(code, _out, err, block_code: str):
    assert code == 10, err
    assert f"write-scopes/{block_code}" in err, err


# --- the grant: new files in the classes source and tests ---------------------


def test_devops_creates_the_runner_in_a_toolchain_chore(tmp_path):
    """A new file of the class source in a chore story of method toolchain:
    allowed by ``source:create@toolchain`` (the leg's tools/junit_runner.py;
    this project's [paths].source matches the path under src/)."""
    p = _story(tmp_path, "toolchain")
    _assert_allowed(*_judged(p, "src/junit_runner.py"))


def test_devops_creates_a_first_test_in_a_toolchain_chore(tmp_path):
    """A new file of the class tests in a chore story of method toolchain:
    allowed by ``tests:create@toolchain`` (the first test where the
    project's tests glob matched no file)."""
    p = _story(tmp_path, "toolchain")
    _assert_allowed(*_judged(p, "tests/test_smoke.py"))


# --- what must not widen ------------------------------------------------------


def test_devops_changes_an_existing_source_file_in_a_toolchain_chore(tmp_path):
    """A change of a source file of the base in a toolchain chore: still
    blocked ``create_only`` — the grant carries new files and the story's
    own, and src/module.py is a file of the base (the fixture's initial
    commit, which the story worktree was cut from)."""
    p = _story(tmp_path, "toolchain")
    _assert_blocked(*_judged(p, "src/module.py"), block_code="create_only")


def test_devops_changes_an_existing_test_file_in_a_toolchain_chore(tmp_path):
    """A change of a test file of the base in a toolchain chore: still
    blocked ``create_only`` — tests/test_module.py is a file of the base."""
    p = _story(tmp_path, "toolchain")
    _assert_blocked(*_judged(p, "tests/test_module.py"), block_code="create_only")


def test_the_create_stays_blocked_in_a_chore_of_another_method(tmp_path):
    """The same new source file in a chore story of method ci: still blocked
    ``class_not_granted`` — the grant is qualified with ``@toolchain``."""
    p = _story(tmp_path, "ci")
    _assert_blocked(*_judged(p, "src/other.rs"), block_code="class_not_granted")


def test_the_tests_create_stays_blocked_in_a_chore_of_another_method(tmp_path):
    """A new test file in a chore story of method ci: still blocked
    ``class_not_granted`` — the tests grant carries the ``@toolchain``
    qualifier the way the source grant does."""
    p = _story(tmp_path, "ci")
    _assert_blocked(*_judged(p, "tests/test_smoke.py"), block_code="class_not_granted")


def test_the_tests_create_stays_blocked_in_a_story_of_another_kind(tmp_path):
    """A new test file by devops in a feature story: still blocked — the
    story's resolved method for devops's stage is neither toolchain nor
    repo-setup."""
    p = _story(tmp_path, "tdd", kind="feature")
    _assert_blocked(*_judged(p, "tests/test_smoke.py"), block_code="class_not_granted")


def test_the_create_stays_blocked_in_a_story_of_another_kind(tmp_path):
    """A new source file by devops in a feature story: still blocked — the
    story's resolved method for devops's stage is neither toolchain nor
    repo-setup."""
    p = _story(tmp_path, "tdd", kind="feature")
    _assert_blocked(*_judged(p, "src/new.rs"), block_code="class_not_granted")


def test_devops_still_may_not_edit_factory_toml(tmp_path):
    """A class devops's row already answers for, unchanged: the project
    configuration stays ``class_read_only``."""
    p = _story(tmp_path, "toolchain")
    payload = helpers.payload("PreToolUse/walls-write-write.json")
    payload["cwd"] = str(p.worktree)
    payload["agent_type"] = "vsdd-factory:devops"
    payload["tool_input"]["file_path"] = str(p.root / ".factory" / "factory.toml")
    entries = (_rule_row("write-scopes"),)
    _assert_blocked(
        *helpers.run_hook(payload, "gate", entries=entries, env=base_env(p.root)),
        block_code="class_read_only",
    )


def test_devops_unclassified_target_stays_unclassified(tmp_path):
    """A path in no class, unchanged: the write is refused as
    ``unclassified``, as the landed case b3 answers on the base."""
    p = _story(tmp_path, "toolchain")
    _assert_blocked(*_judged(p, "scripts/build.sh"), block_code="unclassified")


# --- no other caller's row changed ---------------------------------------------


def test_implementer_answers_what_it_answered(tmp_path):
    """The implementer's answer for the same new file in the same story is
    its plain ``source`` grant: allowed, as before the grant."""
    p = _story(tmp_path, "toolchain")
    _assert_allowed(*_judged(p, "src/junit_runner.py", agent_type="vsdd-factory:implementer"))


def test_test_writer_answers_what_it_answered(tmp_path):
    """The test-writer's answer for a test file in the toolchain story is
    its ``tests:frozen`` grant, as the landed case w2 answers after red."""
    p = _story(tmp_path, "toolchain")
    payload = helpers.payload("PreToolUse/walls-write-write.json")
    payload["cwd"] = str(p.worktree)
    payload["agent_type"] = "vsdd-factory:test-writer"
    payload["tool_input"]["file_path"] = str(p.worktree / "tests" / "test_tw.py")
    entries = (_rule_row("write-scopes"), _rule_row("tests-first"))
    code, _out, err = helpers.run_hook(payload, "gate", entries=entries, env=base_env(p.root))
    _assert_allowed(code, _out, err)


def test_verifier_answers_what_it_answered(tmp_path):
    """The verifier holds no ``source`` grant: the same new file is still
    blocked ``class_not_granted`` for it."""
    p = _story(tmp_path, "toolchain")
    _assert_blocked(
        *_judged(p, "src/junit_runner.py", agent_type="vsdd-factory:verifier"),
        block_code="class_not_granted",
    )


def test_technical_writer_answers_what_it_answered(tmp_path):
    """The technical-writer holds no ``source`` grant: the same new file is
    still blocked ``class_not_granted`` for it."""
    p = _story(tmp_path, "toolchain")
    _assert_blocked(
        *_judged(p, "src/junit_runner.py", agent_type="vsdd-factory:technical-writer"),
        block_code="class_not_granted",
    )


# --- the sentences the grant hangs on -------------------------------------------


def test_the_method_and_the_pages_name_what_the_chore_may_create():
    """Step 3 of the method and the L-KIND sentence of the design's
    lint-checks table say the grant: the words the breaks table pulls out
    are the round's own (ORCH-480). The table is read through
    ``design_path``, the design's single reader."""
    method = (helpers.PLUGIN / "methods" / "toolchain.md").read_text(encoding="utf-8")
    assert (
        "Where the configured test command names a runner that does not exist, "
        "create it; where the project has no test file, create a first test; "
        "each a new file." in method
    ), method
    table = design_path("tables/lint-checks.toml").read_text(encoding="utf-8")
    assert "for repo-setup and toolchain new files" in table, table


# --- the chain through the real hook and the real plan --------------------------


def _git(tree: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", "-C", str(tree), *args],
        check=True,
        capture_output=True,
        text=True,
        env=dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t",
                 GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t"),
    )
    return done.stdout.strip()


def _leg_sample(tmp_path: Path) -> Path:
    """The e2e tally sample without its tests and without the runner the
    test command names: the brownfield leg's shape (its own first run
    schedules the harness chore). The sample's ``factory.toml`` rides along,
    so the project takes its ``[paths]`` from it."""
    from tests.unit.gate_project import SAMPLE

    product = Path(tmp_path) / "leg-sample"
    shutil.copytree(SAMPLE, product)
    shutil.rmtree(product / "tests")
    (product / "tools" / "junit_runner.py").unlink()
    return product


def test_harness_chain_through_the_hook_and_the_plan(tmp_path):
    """``lacks`` names harness on the leg's shape; the chore's implement
    step creates the runner and one test through the real hook; the
    configured test command writes its JUnit report; the real green gate
    (run through ``tests/unit`` ``gate_project.run_gate``, the in-process
    vsdd dispatcher) reads the report; and ``lacks`` no longer names
    harness once the story branch reaches the integration head."""
    from tests.unit import story_ready
    from tests.unit._repo import set_keys
    from vsdd.config import load
    from vsdd.gates import planlib

    product = _leg_sample(tmp_path)
    root = story_ready.make_project(Path(tmp_path) / "leg-project", product=product, story=STORY)
    worktree = root / ".worktrees" / STORY
    rule_projects.set_front(root, STORY, "kind", "chore")
    rule_projects.set_front(root, STORY, "impl_method", "toolchain")
    set_keys(
        root,
        "commands",
        test=f"{sys.executable} tools/junit_runner.py",
        test_report="junit:build/junit.xml",
        build="",
        lint="",
        format_check="",
        ui_check="",
        docs_check="",
    )
    # The scratch builder's own initial test file leaves the integration head
    # with the project's only test; the leg's shape holds none.
    _git(root, "rm", "-rq", "tests")
    _git(root, "commit", "-qm", "bring the product in without its suite")
    key = story_ready.write_caller(root)
    environ = {"HOME": str(Path(root).parent), "VSDD_CALLER": key}
    code, out, err = story_ready.run_vsdd(
        root, "survey", "story", "--subject", STORY, "--json", environ=environ
    )
    assert code == 0, err
    run_id = json.loads(out).get("run_id", "")
    assert run_id, out

    config = load(root / ".factory" / "factory.toml")
    assert "harness" in planlib.lacks(root, config, measured_suite="")

    # Through the real hook: the runner and the first test are allowed.
    p = rule_projects.StoryProject(
        root=root, story=STORY, worktree=worktree, run=run_id, session=""
    )
    _assert_allowed(*_judged(p, "tools/junit_runner.py"))
    _assert_allowed(*_judged(p, "tests/test_smoke.py"))
    _assert_allowed(*_judged(p, "tests/__init__.py"))

    # The story worktree holds what the writes created, committed at its head.
    from tests.unit.gate_project import SAMPLE

    runner_target = worktree / "tools" / "junit_runner.py"
    runner_target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(SAMPLE / "tools" / "junit_runner.py", runner_target)
    tests_dir = worktree / "tests"
    tests_dir.mkdir(parents=True, exist_ok=True)
    (tests_dir / "__init__.py").write_text("", encoding="utf-8")
    (tests_dir / "test_smoke.py").write_text(
        "def test_ac1_harness_runs():\n    assert True\n", encoding="utf-8"
    )
    _git(worktree, "add", "-A")
    _git(worktree, "commit", "-qm", "the harness: runner and first test")

    # The green gate reads the JUnit report the configured command wrote.
    from tests.unit.gate_project import run_gate

    gate_code, result, _err = run_gate(root, "gate", "green", "--story", STORY, "--run", run_id)
    assert gate_code == 0, (result.get("failures"), _err)
    assert result["passed"] is True, result["failures"]
    assert (worktree / "build" / "junit.xml").is_file()

    # The story branch reaches the integration head (the delivery's fold,
    # played by a real merge), and the harness lack is met.
    _git(root, "merge", "-m", "the harness chore lands", f"story/{STORY}")
    lacks_after = planlib.lacks(root, load(root / ".factory" / "factory.toml"), measured_suite="")
    assert "harness" not in lacks_after, lacks_after
    assert "scaffold" not in lacks_after, lacks_after


# --- ORCH-1455: the clause on the leg's applied [paths] --------------------------
#
# The bare brownfield leg applied the recovered toolchain file: factory.toml
# read harness = ["tools/**"], source = ["tally/**"] — the runner's folder of
# the class harness, which the grants of ORCH-480 did not reach. These cases
# run through the real hook entry with the whole registry (no entries=
# filter, the shape the launch's own hook call takes).


def _leg_paths_story(tmp_path, impl_method: str = "toolchain"):
    """The leg's shape at its story step: the tally sample without its suite,
    the applied ``[paths]`` (``harness = ["tools/**"]``,
    ``source = ["tally/**"]``), a chore story whose resolved implement method
    is ``impl_method``. The story worktree's base holds ``tools/lint.py`` and
    ``tools/lint_sarif.py``, as the leg's held."""
    from tests.unit import story_ready
    from tests.unit._repo import set_keys

    product = _leg_sample(tmp_path)
    root = story_ready.make_project(Path(tmp_path) / "leg-paths-project", product=product, story=STORY)
    rule_projects.set_front(root, STORY, "kind", "chore")
    rule_projects.set_front(root, STORY, "impl_method", impl_method)
    set_keys(root, "paths", harness=["tools/**"], source=["tally/**"])
    key = story_ready.write_caller(root)
    environ = {"HOME": str(Path(root).parent), "VSDD_CALLER": key}
    code, out, err = story_ready.run_vsdd(
        root, "survey", "story", "--subject", STORY, "--json", environ=environ
    )
    assert code == 0, err
    run_id = json.loads(out).get("run_id", "")
    assert run_id, out
    return rule_projects.StoryProject(
        root=root, story=STORY, worktree=root / ".worktrees" / STORY, run=run_id, session=""
    )


def _judged_whole(p, cwd: Path, target: Path, agent_type: str = "vsdd-factory:devops"):
    """One judged write through the real hook entry with the whole
    registry."""
    payload = helpers.payload("PreToolUse/walls-write-write.json")
    payload["cwd"] = str(cwd)
    payload["agent_type"] = agent_type
    payload["tool_name"] = "Write"
    payload["tool_input"]["file_path"] = str(target)
    return helpers.run_hook(payload, "gate", env=base_env(p.root))


def test_devops_creates_the_runner_where_the_paths_class_it_harness(tmp_path):
    """The leg's stop, on the mark: a new file of the class harness in a
    chore story of method toolchain, allowed by ``harness:create@toolchain``
    — refused ``class_not_granted`` on the base."""
    p = _leg_paths_story(tmp_path)
    _assert_allowed(*_judged_whole(p, p.worktree, p.worktree / "tools" / "junit_runner.py"))


def test_devops_changes_a_harness_file_of_the_base_in_a_toolchain_chore(tmp_path):
    """A change of ``tools/lint.py``, a file of the base, in the toolchain
    chore: still blocked ``create_only`` — the clause carries new files and
    the story's own, as its ``source`` and ``tests`` shapes do."""
    p = _leg_paths_story(tmp_path)
    _assert_blocked(
        *_judged_whole(p, p.worktree, p.worktree / "tools" / "lint.py"),
        block_code="create_only",
    )


def test_the_harness_create_stays_blocked_in_a_chore_of_the_ci_method(tmp_path):
    """A new harness file in a chore story of method ci: refused
    ``class_not_granted`` — the clause is qualified with ``@toolchain``."""
    p = _leg_paths_story(tmp_path, impl_method="ci")
    _assert_blocked(
        *_judged_whole(p, p.worktree, p.worktree / "tools" / "junit_runner.py"),
        block_code="class_not_granted",
    )


def test_the_harness_create_stays_blocked_in_a_chore_of_the_repo_setup_method(tmp_path):
    """A new harness file in a chore story of method repo-setup: refused
    ``class_not_granted`` — no other method's grant moves."""
    p = _leg_paths_story(tmp_path, impl_method="repo-setup")
    _assert_blocked(
        *_judged_whole(p, p.worktree, p.worktree / "tools" / "junit_runner.py"),
        block_code="class_not_granted",
    )


def test_devops_creates_no_harness_file_outside_a_story(tmp_path):
    """The same create in the integration checkout, outside a story
    worktree: refused ``story_only``, as before the clause."""
    p = _leg_paths_story(tmp_path)
    _assert_blocked(
        *_judged_whole(p, p.root, p.root / "tools" / "junit_runner.py"),
        block_code="story_only",
    )


def test_other_callers_answer_in_the_toolchain_chore_what_they_answered(tmp_path):
    """The implementer, the test-writer and the technical-writer hold no
    grant of the class harness: the same create is refused for each, as
    before the clause. The verifier holds the class: its answer is allow, as
    before the clause."""
    p = _leg_paths_story(tmp_path)
    for agent in ("vsdd-factory:implementer", "vsdd-factory:test-writer", "vsdd-factory:technical-writer"):
        _assert_blocked(
            *_judged_whole(p, p.worktree, p.worktree / "tools" / "junit_runner.py", agent_type=agent),
            block_code="class_not_granted",
        )
    _assert_allowed(
        *_judged_whole(p, p.worktree, p.worktree / "tools" / "junit_runner.py", agent_type="vsdd-factory:verifier")
    )
