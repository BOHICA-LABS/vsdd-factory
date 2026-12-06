"""The close-out round co-final-product-13's own tests.

Three entries, each with the test that fails without its fix:

ORCH-638  the status report's ``unclassed_files`` problem leaves the files
          the factory itself writes at a release out (the change log and
          the configured version files, the set
          :func:`vsdd.gates.release_files.release_files` names); a file a
          person added is still listed. Measured before the fix (scratch
          project, commit 71a383bc, 2026-12-05): the problem named
          ``CHANGELOG.md`` beside the person's file.
ORCH-674  methods/toolchain.md carries neither the committing methods'
          command sentence nor their git sentence, and its row on
          tests/lint/method_command_spelling_owed.json stands again with
          holder ``lint-close`` and ci.md's walker reason. Measured (this
          tree, 2026-12-05): with the sentences in, the byte-for-byte text
          turns two landed lints red — the walker
          tests/lint/test_agents_support_files.py::TestCommands reads the
          git sentence's teaching span ``git -C <worktree> <verb> ...`` as a
          concrete call (the subcommand ``<verb>`` is no key of
          vsdd.rules.auto_allow.FAMILY), a STOP for that wording until its
          holder teaches the walker the teaching form, and
          tests/lint/test_builder_sentence.py demands the builders' bullet
          of every carrier. The method waits owed with its four siblings;
          the sentences are imported from the lint's module, their one home
          in code.
ORCH-675  methods/design-system.md names every file of the shipped
          ``assets/design-system/`` by its relative path — the step's
          backticked paths held equal to the folder, neither more nor
          less — and orders no search of the plugin's folder (no Glob,
          Grep, ``ls`` or ``find`` in step 1); the keep clause stays.
          Measured at the same commit: the folder holds 23 starter files
          (no ``.gitkeep``), all named in step 1.
"""

from __future__ import annotations

import json
import re
from types import SimpleNamespace

from tests.lint.test_method_command_spelling import (  # noqa: F401 - re-read below
    COMMAND_SENTENCE,
    GIT_SENTENCE,
    MARKER,
)
from tests.tree import ROOT

from ._fresh_repo import commit_all, repo

METHODS = ROOT / "plugins" / "vsdd-factory" / "methods"
PLUGIN = ROOT / "plugins" / "vsdd-factory"
OWED = ROOT / "tests" / "lint" / "method_command_spelling_owed.json"

#: The design-system conditions another landed lint (WR-agents-product-10)
#: pins word for word; they stay.
COPY_CLAUSE = "When none exists: copy every file under `assets/design-system/`"
KEEP_CLAUSE = "a file already there is kept, never written over"

#: An empty greenfield project's configuration: the docs class the
#: specification's toolchain writes (README and CLAUDE.md), the project's
#: own configuration keyed, and the release's own files configured.
FACTORY = (
    "schema = 1\n\n[paths]\ndocs = [\"README.md\", \"CLAUDE.md\"]\n"
    "repo_config = [\".gitignore\", \".factory/factory.toml\"]\n\n"
    "[release]\nversion_files = [{path = \"VERSION\"}]\nchangelog = \"CHANGELOG.md\"\n"
)


# --- ORCH-638: the release's own files are no person's problem -------------


def _released_project(tmp_path):
    """A scripted release on an empty project: the landed release writer
    writes the configured version file and the change log, committed as a
    release lands them. The tool's own ``.factory`` state rides untracked
    (a ``.gitignore``, as a real project holds one): ``path_class`` classes
    nothing under ``.factory/``, and the person's tracked files are the
    finding's tracked set."""
    root = repo(tmp_path, "green")
    factory = root / ".factory"
    factory.mkdir()
    (factory / "factory.toml").write_text(FACTORY, encoding="utf-8")
    (root / ".gitignore").write_text(".factory/\n", encoding="utf-8")
    commit_all(root, "the project's configuration")
    from vsdd.config import load
    from vsdd.gates.release import _write_release_files

    config = load(factory / "factory.toml")
    touched = _write_release_files(
        SimpleNamespace(config=config, version="1.2.3", day="2026-12-05",
                        root=root, cycle="c1", repo=""),
        root,
    )
    assert sorted(touched) == ["CHANGELOG.md", "VERSION"]
    commit_all(root, "the release")
    return root


def _unclassed(root):
    from vsdd.state.status_checks import _check_unclassed

    return [
        problem
        for problem in _check_unclassed(root, {}, None)
        if problem["code"] == "unclassed_files"
    ]


def test_a_release_leaves_no_unclassed_problem(tmp_path):
    """After a scripted release on an empty project the status holds no
    unclassed_files entry for the change log or the version file."""
    assert _unclassed(_released_project(tmp_path)) == []


def test_a_persons_file_is_still_listed(tmp_path):
    """A file a person added is still listed, and the factory's own files
    are not named beside it."""
    root = _released_project(tmp_path)
    notes = root / "notes"
    notes.mkdir()
    (notes / "tally.md").write_text("# tally\n", encoding="utf-8")
    commit_all(root, "the person's note")
    problems = _unclassed(root)
    assert len(problems) == 1, problems
    text = problems[0]["text"]
    assert "notes/tally.md" in text, text
    assert "CHANGELOG.md" not in text and "VERSION" not in text, text


# --- ORCH-674: the toolchain method waits owed with its siblings -----------


def test_the_toolchain_method_carries_neither_sentence():
    """With the byte-for-byte sentence in, the walker of
    tests/lint/test_agents_support_files.py (a landed pin, off this round's
    lines) reads the teaching span as a concrete call and the builder-sentence
    lint demands the bullet: the method goes back owed until its holder lands
    both."""
    text = (METHODS / "toolchain.md").read_text(encoding="utf-8")
    assert MARKER in text, "the carrier clause moved: this test anchors on it"
    assert "Git writes:" in text
    assert text.count(COMMAND_SENTENCE) == 0, text
    assert text.count(GIT_SENTENCE) == 0, text


def test_the_toolchain_owed_row_names_its_holder():
    rows = json.loads(OWED.read_text(encoding="utf-8"))
    row = next(row for row in rows if row["method"] == "toolchain.md")
    assert row["holder"] == "lint-close", row
    assert "walker" in row["why"], row


# --- ORCH-675: the design-system method names its assets -------------------


def _asset_names():
    assets = PLUGIN / "assets" / "design-system"
    return sorted(
        path.relative_to(assets).as_posix()
        for path in assets.rglob("*")
        if path.is_file() and path.name != ".gitkeep"
    )


def _design_steps() -> str:
    text = (METHODS / "design-system.md").read_text(encoding="utf-8")
    _, _, rest = text.partition("## Steps")
    return rest.partition("\n## ")[0]


def _design_step_one(steps: str) -> str:
    """The line that begins the copy step: where the named paths stand."""
    return next(
        line for line in steps.splitlines() if line.startswith("1. When none exists")
    )


def _named_paths(step_one: str) -> set[str]:
    """The backticked relative paths of the step: spans that hold a slash or
    a dot and name no folder (a trailing slash)."""
    return {
        token
        for token in re.findall(r"`([^`]+)`", step_one)
        if ("/" in token or "." in token) and not token.endswith("/")
    }


def test_the_design_system_method_names_every_asset():
    steps = _design_steps()
    names = _asset_names()
    assert names, "assets/design-system/ holds no starter file"
    assert [name for name in names if f"`{name}`" not in steps] == [], steps
    named = _named_paths(_design_step_one(steps))
    assert named == set(names), (
        sorted(named - set(names)),
        sorted(set(names) - named),
    )


def test_the_design_system_method_orders_no_search_of_the_plugins_folder():
    steps = _design_steps()
    step_one = _design_step_one(steps)
    assert "Glob" not in steps, steps
    for searched in ("Grep", "`ls", "`find"):
        assert searched not in step_one, (searched, step_one)
    assert COPY_CLAUSE in steps
    assert KEEP_CLAUSE in steps
