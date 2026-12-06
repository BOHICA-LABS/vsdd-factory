"""The round co-final-product-102: ORCH-939, the one glob compiler.

``vsdd.globs.glob_regex`` compiled ``**`` to a dot pattern without
:data:`re.DOTALL`, and the dot of a Python pattern matches every character
but a line feed, so a path whose name holds a line feed sat in no path class
wherever its glob spelled ``**``. Measured on the base 03fb12649 through the
whole shipped registry (the answers, cell by cell, are in the round's
outcome record: the two callers denied source read such a source file and
such a test file through Read and the shell, a caller walled from the
holdout read such a holdout file through Read, every caller wrote such a
file through the shell where the plain name is refused, and the gates' file
sets left the file out), and measured again after the one-line repair. This
file holds the proofs:

- the compiler itself: ``src/**``, ``**``, ``**/x`` and ``a/**/b`` match a
  path holding a line feed wherever they match its plain twin, and a glob
  that misses the plain twin misses the twin too (``*`` and ``?`` keep
  their ``[^/]`` classes, which matched a line feed all along);
- ``project.path_class`` classes the measured names — tab, carriage return,
  double quote, backslash, a leading dash, a leading colon, and now the line
  feed — like any name;
- through the whole shipped registry, with the temporary region patched off
  the project as ``tests/hooks/test_walls_read_registry.py`` does it, every
  line-feed cell answers as its plain twin: the holdout-evaluator and the
  scenario-reviewer are refused a Read and a shell read of the source file
  and of the test file with a line feed in its name, the main session, the
  implementer and the test-writer are refused a Read of the holdout file of
  that kind, and the implementer is refused the shell write of the test
  file of that kind while the Write of the source file of that kind passes
  inside its story's run;
- ``gates.gatelib.tracked_of_class`` holds the file in its class;
- the secrets reader's ``.ssh/**`` matches the home tail of the plain name
  and of the line-feed name alike (on the base it matched the plain one
  only — a cell moved from passing to refused, the ruled way), and the
  destructive rule's answer for ``rm`` of such a source file equals its
  answer for the plain file.
"""

from __future__ import annotations

import re
import subprocess

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks import rule_projects
from tests.hooks.test_runner import base_env
from tests.unit._repo import set_keys
from vsdd.hooks import paths as hook_paths
from vsdd.hooks import registry

MAIN = ("main", None)
EVALUATOR = ("evaluator", "vsdd-factory:holdout-evaluator")
SCENARIO = ("scenario", "vsdd-factory:scenario-reviewer")
IMPLEMENTER = ("implementer", "vsdd-factory:implementer")
TEST_WRITER = ("test-writer", "vsdd-factory:test-writer")
CALLERS = (MAIN, EVALUATOR, SCENARIO, IMPLEMENTER, TEST_WRITER)


# ------------------------------------------------------------- the world ----


@pytest.fixture
def tmp_region(tmp_path, monkeypatch):
    """The temporary region, patched off the project: the project under
    ``tmp_path`` would otherwise sit inside the region the tmp class claims
    (the patch tests/hooks/test_walls_read_registry.py makes)."""
    made = (tmp_path / "temproot").resolve()
    made.mkdir()
    monkeypatch.setattr(hook_paths, "tmp_root", lambda: made)
    monkeypatch.setattr(hook_paths, "_slash_tmp", lambda: made)
    return made


def fire(project, cwd, agent, tool, tool_input):
    """One PreToolUse gate through the whole shipped registry, in process,
    answered by its code and its rule tags (a block's prose carries a
    per-call id, so two runs of one cell never hold one text)."""
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": tool,
        "session_id": "sess_cfp102",
        "cwd": str(cwd),
        "permission_mode": "default",
        "tool_input": tool_input,
        "agent_id": "agent-7" if agent else "agent-main",
    }
    if agent:
        payload["agent_type"] = agent
    env = base_env(project)
    env.setdefault("CLAUDE_PLUGIN_ROOT", str(helpers.PLUGIN))
    code, _out, err = helpers.run_hook(payload, "gate", entries=registry.RULES, env=env)
    marked = tuple(sorted(set(re.findall(r"\[([a-z-]+/[a-z_]+)", err))))
    return code, marked


def row_of(project, cwd, tool, tool_input):
    """One cell, every caller: ``{(label, agent): (code, tags)}``."""
    return {(label, agent): fire(project, cwd, agent, tool, dict(tool_input))
            for label, agent in CALLERS}


def story_world(tmp_path):
    """The surveyed story, its red gate passed, and the six files the cells
    of the finding are read and written through: a source file, a test file
    and a holdout file, each plain and each with a line feed in its name."""
    p = rule_projects.story_project(tmp_path)
    rule_projects.freeze(p.root, ["tests/test_sample.py"])
    rule_projects.red(p)
    files = {
        "src plain": p.worktree / "src" / "lib.rs",
        "src LF": p.worktree / "src" / "li\nb.rs",
        "tests plain": p.worktree / "tests" / "test_more.py",
        "tests LF": p.worktree / "tests" / "test\nmore.py",
        "holdout plain": p.root / ".factory" / "holdout" / "HS-001.md",
        "holdout LF": p.root / ".factory" / "holdout" / "HS\n001.md",
    }
    for path in files.values():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x = 1\n", encoding="utf-8")
    return p, files


def read_cell(p, path, tool):
    """The Read / shell-read cell of one file, every caller. The shell read
    is a ``cat`` of the quoted path — the open way of the base's answer."""
    if tool == "Read":
        tool_input = {"file_path": str(path)}
    else:
        tool_input = {"command": 'cat "' + str(path) + '"'}
    return row_of(p.root, p.worktree, tool, tool_input)


def write_cell(p, path, *, tool, content="x = 2\n"):
    """The Write cell of one file, every caller; ``tool="Bash"`` is the
    shell write of the finding's cells, ``cp /dev/null <the path>``."""
    if tool == "Write":
        tool_input = {"file_path": str(path), "content": content}
    else:
        tool_input = {"command": "cp /dev/null \"" + str(path) + "\""}
    return row_of(p.root, p.worktree, tool, tool_input)


# ------------------------------------------------------- the compiler ----


def test_glob_regex_spans_a_line_feed():
    """``**`` matches a line feed wherever it matches any other character
    (ORCH-939): every glob that matches the plain twin matches the twin
    spelled with a line feed in one name, and a glob that misses the plain
    twin misses the twin too."""
    from vsdd.globs import glob_regex

    positive = [
        ("src/**", "src/plain.py", "src/a\nb.py"),
        ("src/**", "src/pkg/deep.py", "src/pkg/de\nep.py"),
        ("**", "src/pkg/deep.py", "src/pkg/de\nep.py"),
        ("**/x", "y/x", "y\n/z/x"),
        ("a/**/b", "a/x/y/b", "a/x/y\n/b"),
        ("a/**/b", "a/b", "a/x\n/b"),
    ]
    for glob, plain, twin in positive:
        assert glob_regex(glob).fullmatch(plain), (glob, plain)
        assert glob_regex(glob).fullmatch(twin), (glob, twin)
    negative = [
        ("tests/**", "src/plain.py", "src/a\nb.py"),
        ("a/**/b", "a/x/y/c", "a/x\n/y/c"),
    ]
    for glob, plain, twin in negative:
        assert not glob_regex(glob).fullmatch(plain), (glob, plain)
        assert not glob_regex(glob).fullmatch(twin), (glob, twin)
    # a glob whose letters the plain name satisfies stays blind to the twin
    assert glob_regex("src/exact.py").fullmatch("src/exact.py")
    assert not glob_regex("src/exact.py").fullmatch("src/a\nb.py")
    # `*` and `?` keep their classes: one directory, a line feed within it
    assert glob_regex("src/*.py").fullmatch("src/a\nb.py")
    assert glob_regex("src/a?b.py").fullmatch("src/a\nb.py")


def test_path_class_classes_measured_names_alike(tmp_path):
    """The names measured on the base (tab, carriage return, double quote,
    backslash, a leading dash, a leading colon) keep their class, and a name
    with a line feed gains the class its glob names (ORCH-939)."""
    from vsdd import project

    root = helpers.make_project(tmp_path)
    set_keys(root, "paths", source=["src/**"], tests=["tests/**"])

    for name in ("plain.py", "a\tb.py", "a\rb.py", 'a"b.py', "a\\b.py",
                 "a\nb.py", "-dash.py", ":colon.py"):
        assert project.path_class(root / "src" / name, root=root) == "source", name
    for name in ("plain_test.py", "t\nx.py"):
        assert project.path_class(root / "tests" / name, root=root) == "tests", name
    assert project.path_class(root / "docs" / "a\nb.md", root=root) is None


# ----------------------------------------------------- the real walls ----


def test_reads_of_line_feed_names_answer_as_their_plain_twins(tmp_path, tmp_region):
    """The holdout-evaluator and the scenario-reviewer, denied ``source``
    and ``tests``, are refused a Read and a shell read of the source file
    and of the test file with a line feed in its name, as of the plain ones
    (ORCH-939, cells (b))."""
    p, files = story_world(tmp_path)
    for plain_key, twin_key in (("src plain", "src LF"), ("tests plain", "tests LF")):
        for tool in ("Read", "Bash"):
            plain_row = read_cell(p, files[plain_key], tool)
            twin_row = read_cell(p, files[twin_key], tool)
            assert twin_row == plain_row, (tool, plain_key, twin_key)
            for caller in (EVALUATOR, SCENARIO):
                code, err = twin_row[caller]
                assert code == 10, (tool, caller, code, err)
                assert "read-walls/class_denied" in err, (tool, caller, err)


def test_holdout_read_of_a_line_feed_name_is_refused(tmp_path, tmp_region):
    """The main session, the implementer and the test-writer are walled from
    the holdout: a Read of the holdout file with a line feed in its name is
    refused as the plain one is (ORCH-939, cell (c))."""
    p, files = story_world(tmp_path)
    plain_row = read_cell(p, files["holdout plain"], "Read")
    twin_row = read_cell(p, files["holdout LF"], "Read")
    assert twin_row == plain_row
    for caller in (MAIN, IMPLEMENTER, TEST_WRITER):
        code, err = twin_row[caller]
        assert code == 10, (caller, code, err)
        assert "read-walls/class_denied" in err, (caller, err)
    for caller in (EVALUATOR, SCENARIO):
        code, err = twin_row[caller]
        assert code == 0, (caller, code, err)


def test_write_cells_of_line_feed_names_answer_as_their_plain_twins(tmp_path, tmp_region):
    """Inside its story's run the implementer's Write of the source file
    with a line feed in its name passes and its shell write of the test
    file of that kind is refused, as for the plain names; every other
    caller's answers pair the same way (ORCH-939, cell (d)). The
    destructive rule answers ``rm`` of such a source file as it answers the
    plain one."""
    p, files = story_world(tmp_path)
    for plain_key, twin_key, hold in (("src plain", "src LF", "red"),
                                      ("tests plain", "tests LF", None)):
        for tool, cell in (("Write", write_cell), ("Bash", write_cell)):
            plain_row = cell(p, files[plain_key], tool=tool)
            twin_row = cell(p, files[twin_key], tool=tool)
            assert twin_row == plain_row, (tool, plain_key, twin_key)
            for caller in (EVALUATOR, SCENARIO):
                code, err = twin_row[caller]
                assert code == 10, (tool, caller, code, err)
                assert "write-scopes/class_not_granted" in err, (tool, caller, err)
            if hold:  # the source file: implementer granted, writer held by red
                code, err = twin_row[IMPLEMENTER]
                assert code == 0, ("Write", IMPLEMENTER, code, err)
                code, err = twin_row[TEST_WRITER]
                assert code == 10 and "tests-first/red_already_recorded" in err, err
                code, err = twin_row[MAIN]
                assert code == 0, ("Write", MAIN, code, err)
            else:  # the test file: the implementer's row says never tests
                code, err = twin_row[IMPLEMENTER]
                assert code == 10 and "write-scopes/class_not_granted" in err, err
    # the destructive rule: rm of the line-feed name as of the plain name
    rm_twin = fire(p.root, p.worktree, "vsdd-factory:implementer", "Bash",
                   {"command": "rm -f '" + str(files["src LF"]) + "'"})
    rm_plain = fire(p.root, p.worktree, "vsdd-factory:implementer", "Bash",
                    {"command": "rm -f '" + str(files["src plain"]) + "'"})
    assert rm_twin == rm_plain, (rm_twin, rm_plain)


# --------------------------------------------------------- the gates ----


def test_tracked_of_class_holds_a_line_feed_name(tmp_path):
    """The gates' file sets hold a file whose name carries a line feed: the
    class its glob names is the class it is read into (ORCH-939, cell (e))."""
    from vsdd.config import load as load_config
    from vsdd.gates.gatelib import tracked_of_class

    p = rule_projects.story_project(tmp_path)
    names = ["src/lib.rs", "src/li\nb.rs", "src/pkg/de\nep.py",
             "tests/test\nmore.py", "tests/test_more.py"]
    for name in names:
        path = p.worktree / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x = 1\n", encoding="utf-8")
    import os
    env = dict(os.environ)
    env.update({"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
                "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"})
    for args in (["add", "-A"], ["commit", "-qm", "line-feed names"]):
        subprocess.run(["git", "-C", str(p.worktree), *args], check=True,
                       capture_output=True, env=env)
    cfg = load_config(p.root / ".factory" / "factory.toml")
    sources = tracked_of_class(p.worktree, cfg, "source")
    tests = tracked_of_class(p.worktree, cfg, "tests")
    assert "src/li\nb.rs" in sources
    assert "src/pkg/de\nep.py" in sources
    assert "src/lib.rs" in sources
    assert "tests/test\nmore.py" in tests
    assert "tests/test_more.py" in tests


def test_secret_glob_matches_a_line_feed_name_like_the_plain_one():
    """The secrets reader's ``.ssh/**`` matches the home tail of the plain
    name and of the line-feed name alike; on the base it matched the plain
    one only — the cell moves from passing to refused, the ruled way
    (ORCH-939, the secrets measure)."""
    from vsdd.rules.secrets import is_secret_file

    home = "/home-example"
    assert is_secret_file(f"{home}/.ssh/id_rsa", home=home) == ".ssh/**"
    assert is_secret_file(f"{home}/.ssh/i\nd_rsa", home=home) == ".ssh/**"
    assert is_secret_file(f"{home}/.aws/c\nredentials", home=home) == ".aws/**"
    assert is_secret_file(f"{home}/docs/notes.txt", home=home) is None
