"""The close-out round co-final-product-390 (finding
co-final-product-276-r2-C1-2, the flush's staging): a changed path git lists
with a trailing slash -- an untracked nested git repository under the state
tree -- is one the flush refuses and names, left uncommitted, never handed to
``git add``, the rest committed.

Measured on the base 7d96772bb under 3.14.10, in process through
``commits.flush`` and through the real close (``checkpoint spec --run <run>
--outcome failed --json``): with no commit in the nested repository the whole
flush answered ``failed`` on ``git add -A -- analysis/nested/ ...`` exiting
128 ('does not have a commit checked out') and committed nothing, the
checkpoint's own record included; with a commit in it the flush staged the
folder as a gitlink (mode 160000) that a later commit of the index would
take. The refusal seats in ``_flush_locked``, not in ``refused_paths``: the
status's ``validate_failed`` check asks that function over the changed files
too, and its answer is held to the base (the status's row for the folder,
'unreadable ... Is a directory', is unchanged by these tests).
"""

from __future__ import annotations

import subprocess

from .state_fixtures import git_env, make_project
from vsdd.state import commits


def _nested(root, *, with_commit: bool) -> None:
    """An untracked nested git repository at .factory/analysis/nested/,
    made with the real ``git init`` beside the open cycle's record."""
    inner = root / ".factory" / "analysis" / "nested"
    inner.mkdir(parents=True)
    subprocess.run(
        ["git", "init", "-q", "-b", "main"],
        cwd=str(inner), check=True, capture_output=True, env=git_env(),
    )
    (inner / "inner.md").write_text("a nested repository\n", encoding="utf-8")
    if with_commit:
        subprocess.run(["git", "add", "-A"], cwd=str(inner), check=True,
                       capture_output=True, env=git_env())
        subprocess.run(
            ["git", "-c", "user.name=Round 390",
             "-c", "user.email=r390@example.test", "commit", "-q", "-m",
             "inner"],
            cwd=str(inner), check=True, capture_output=True, env=git_env(),
        )


def _stash_of_the_index(root) -> str:
    """``git -C .factory diff --cached --name-only``: what the index holds
    above the head after the close."""
    done = subprocess.run(
        ["git", "-C", str(root / ".factory"), "diff", "--cached",
         "--name-only"],
        capture_output=True, text=True, env=git_env(),
    )
    return done.stdout


def _index_modes(root) -> list[str]:
    """The index's mode cells: one ``160000`` line is a staged gitlink."""
    done = subprocess.run(
        ["git", "-C", str(root / ".factory"), "ls-files", "-s"],
        capture_output=True, text=True, env=git_env(),
    )
    return [line for line in done.stdout.split("\n") if "160000" in line]


def test_a_nested_repository_without_a_commit_is_refused_and_named(tmp_path):
    """World 1 (no commit in the nested repository): the flush answers
    ``partial`` and names the folder, the cycle's record committed -- never
    the base's ``failed`` on git add's exit 128 that left even the
    checkpoint's own record uncommitted. RED with the folder handed to
    ``git add`` again: the flush then answers ``failed`` and commits
    nothing."""
    root = make_project(tmp_path)
    _nested(root, with_commit=False)

    result = commits.flush(root, "round 390", run="r-round-390")

    assert result["state"] == "partial", result
    assert result["ok"] is False, result
    assert "cycles/product-1/cycle.json" in result["files"], result
    assert result["commit"], result
    named = [row for row in result["rejected"]
             if row["path"] == ".factory/analysis/nested/"]
    assert len(named) == 1, result
    assert named[0]["problems"][0].startswith("nested_repository:"), result
    assert "some changed files stay uncommitted" in result["error"], result


def test_a_nested_repository_with_a_commit_leaves_no_gitlink_behind(tmp_path):
    """World 2 (a commit in the nested repository): the flush answers
    ``partial`` and names the folder, the cycle's record committed, and the
    index holds no entry for the folder after the close -- no staged
    gitlink, no entry of mode 160000, where the base staged ``A
    analysis/nested`` for a later commit of the index to take. RED with the
    folder handed to ``git add`` again: the index then holds the
    gitlink."""
    root = make_project(tmp_path)
    _nested(root, with_commit=True)

    result = commits.flush(root, "round 390", run="r-round-390")

    assert result["state"] == "partial", result
    assert "cycles/product-1/cycle.json" in result["files"], result
    named = [row for row in result["rejected"]
             if row["path"] == ".factory/analysis/nested/"]
    assert len(named) == 1, result
    assert named[0]["problems"][0].startswith("nested_repository:"), result
    assert "analysis/nested" not in _stash_of_the_index(root), result
    assert _index_modes(root) == [], result
