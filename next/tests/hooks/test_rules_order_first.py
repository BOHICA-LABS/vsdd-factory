"""The tests-first side of the widening (plan wave-2 rules-order 3.4, D5,
Tf): the stage method, the ``@<method>`` grants, the moved tool list, and
the ordinary-use rows."""

from __future__ import annotations

from tests.hooks import rule_projects
from tests.hooks.runner_helpers import run_hook
from tests.hooks.test_runner import base_env
from vsdd.hooks.model import RuleEntry
from vsdd.state import story_unit

ROW = RuleEntry(
    id="tests-first",
    on=(("PreToolUse", ("Edit", "Write", "MultiEdit", "NotebookEdit", "Bash")),),
    kind="gate",
    fail="closed",
    spike_exempt=True,
    summary="fixture row for the widening's tests-first tests",
)

TEST_WRITER = "vsdd-factory:test-writer"
IMPLEMENTER = "vsdd-factory:implementer"


def call(p, agent_type, command=None, *, file_path=None, cwd=None):
    tool = "Bash" if command is not None else "Write"
    tool_input = {"command": command} if command is not None else {"file_path": file_path}
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": tool,
        "session_id": "sess-rules",
        "agent_type": agent_type,
        "cwd": str(cwd if cwd is not None else p.worktree),
        "tool_input": tool_input,
    }
    code, _out, err = run_hook(payload, "gate", entries=(ROW,), env=base_env(p.root))
    return code, err


def test_cases(tmp_path):
    """Section 6's per-finding rows of the plan, the tests-first findings,
    one central case each (the finding WR-rules-order-9, part 9). The breaks
    live in the dedicated tests."""
    from types import SimpleNamespace

    from vsdd.rules import tests_first

    # WB-walls-write-2, D5: the methoded grant holds by the stage method —
    # a feature story's tests stage is failing-tests, the story's own key
    # decides first
    p = rule_projects.story_project(tmp_path, kind="feature")
    ctx = SimpleNamespace(
        row={"name": "fixture", "write": ["tests:frozen@regression-test"]},
        project=p,
        agent_type=TEST_WRITER,
    )
    assert tests_first._holds(ctx, p.story, "tests", "frozen") is False
    rule_projects.set_front(p.root, p.story, "tests_method", "regression-test")
    assert tests_first._holds(ctx, p.story, "tests", "frozen") is True
    # the kind row's implement agent (3.4)
    assert story_unit.stage_method(str(p.root), p.story,
                                   "vsdd-factory:implementer") == "tdd"


def test_stage_method(tmp_path):
    """3.4 by hand: the kind row's implement and tests agents, the story's
    own key first; ``""`` for another agent, no story file, no kind row."""
    p = rule_projects.story_project(tmp_path)  # a feature story
    root = str(p.root)
    assert story_unit.stage_method(root, p.story, "vsdd-factory:implementer") == "tdd"
    assert story_unit.stage_method(root, p.story, "implementer") == "tdd"
    assert story_unit.stage_method(root, p.story, "vsdd-factory:test-writer") == "failing-tests"
    # the story's own key first
    rule_projects.set_front(root, p.story, "impl_method", "tdd-special")
    assert story_unit.stage_method(root, p.story, "vsdd-factory:implementer") == "tdd-special"
    # no story file
    assert story_unit.stage_method(root, "S-9.99", "vsdd-factory:implementer") == ""
    # another agent
    assert story_unit.stage_method(root, p.story, "vsdd-factory:devops") == ""
    assert story_unit.stage_method(root, p.story, "") == ""


def test_stage_method_chore(tmp_path):
    """A chore's implement method is the kind's ``repo-setup``; a story key
    overrides it."""
    p = rule_projects.story_project(tmp_path, kind="chore")
    root = str(p.root)
    assert story_unit.stage_method(root, p.story, "vsdd-factory:devops") == "repo-setup"
    rule_projects.set_front(root, p.story, "impl_method", "ci")
    assert story_unit.stage_method(root, p.story, "vsdd-factory:devops") == "ci"


def test_grants(tmp_path):
    """D5 through walls-write's code: a ``@<method>`` grant holds only when
    the stage the story's kind gives the caller is that method (finding
    WB-walls-write-2). The shipped ``tests:frozen`` grant, which carries no
    method, holds in every story."""
    p = rule_projects.story_project(tmp_path, kind="fix")
    rule_projects.freeze(p.root, ["tests/test_sample.py"])
    rule_projects.red(p, frozen=["tests/test_sample.py"])
    code, err = call(p, TEST_WRITER, file_path=str(p.worktree / "tests" / "test_sample.py"))
    assert code == 0, err
    # the methoded grant: the fixture row carries it, the stage method
    # decides
    from types import SimpleNamespace
    from vsdd.rules import tests_first

    ctx = SimpleNamespace(
        row={"name": "fixture", "write": ["tests:frozen@regression-test"]},
        project=p,
        agent_type=TEST_WRITER,
    )
    assert tests_first._holds(ctx, p.story, "tests", "frozen") is True
    # a feature story's tests stage is failing-tests: the grant does not hold
    q = rule_projects.story_project(tmp_path, kind="feature")
    ctx_q = SimpleNamespace(
        row={"name": "fixture", "write": ["tests:frozen@regression-test"]},
        project=q,
        agent_type=TEST_WRITER,
    )
    assert tests_first._holds(ctx_q, q.story, "tests", "frozen") is False
    # the story's own key decides first
    rule_projects.set_front(q.root, q.story, "tests_method", "regression-test")
    assert tests_first._holds(ctx_q, q.story, "tests", "frozen") is True
    # the main session's agent resolves to no stage: no hold
    ctx_main = SimpleNamespace(
        row={"name": "fixture", "write": ["tests:frozen@regression-test"]},
        project=q,
        agent_type="",
    )
    assert tests_first._holds(ctx_main, q.story, "tests", "frozen") is False


def test_file_tools(tmp_path):
    """WR-walls-write-11: the rule's tool test is ``paths.FILE_TOOLS`` — one
    tuple, the move made, and no second tuple of its own (the finding
    WR-rules-order-9: the test must fail on a stray copy)."""
    from vsdd.hooks import paths
    from vsdd.rules import tests_first

    assert not hasattr(tests_first, "_FILE_TOOLS")
    assert paths.FILE_TOOLS == ("Edit", "Write", "MultiEdit", "NotebookEdit")
    strays = {
        name: value
        for name, value in vars(tests_first).items()
        if isinstance(value, tuple) and value
        and all(isinstance(item, str) for item in value)
    }
    assert strays == {}, strays


def test_ordinary(tmp_path):
    """1.4 row 4: the implementer after red, writing by shell and by
    subshell — the subshell's writes read since decision D2. The substituted
    worktree is quoted for the shell text (the finding WR-rules-order-11)."""
    import shlex

    p = rule_projects.story_project(tmp_path)
    rule_projects.red(p)
    code, err = call(p, IMPLEMENTER, command="sed -i s/a/b/ src/lib.rs")
    assert code == 0, err
    wt = shlex.quote(str(p.worktree))
    code, err = call(p, IMPLEMENTER,
                     command=f"(cd {wt} && pytest -q > /tmp/ro-out.txt 2>&1)")
    assert code == 0, err


def test_inner_writes(tmp_path):
    """1.4 row 10: the implementer's shell write of source before red is
    blocked, and a test file's write after red by a test writer's row is
    held by the frozen set (TF inner writes)."""
    p = rule_projects.story_project(tmp_path)
    code, err = call(p, IMPLEMENTER, command="(echo x > src/lib.rs)")
    assert code == 10, err
    assert "no_red_evidence" in err, err
    rule_projects.freeze(p.root, ["tests/test_sample.py"])
    rule_projects.red(p, frozen=["tests/test_sample.py"])
    code, err = call(p, IMPLEMENTER, command="(echo x > tests/test_sample.py)")
    assert code == 10, err
    assert "red_test_frozen" in err, err
