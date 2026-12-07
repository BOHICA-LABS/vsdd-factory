"""ORCH-705 (the close-out's last test pass): the hooks' test helper makes a
linked worktree the way git itself makes one, and git itself opens it.

Measured first, on the base ``4b3f6845`` through a scratch clone, the one
line flipped (``HEAD`` as ``ref: refs/heads/<branch>``): tests/hooks whole
answers ``5696 passed, 20 skipped, 2 xfailed in 2165.38s`` against the
base's ``1 failed, 5695 passed, 20 skipped, 2 xfailed in 2550.93s`` — no
test moved. The base's one red, ``test_flags_approve_typed.py::test_typed``,
passes alone on the base three times and under the flip three times: a red
of the full run's order, not of the helper. So no assertion of a landed test
was touched: the default form is the git form, and this test says so.

git refuses the helper's world unless the git directory carries the
``commondir`` pointer to the shared store (measured on 2026-12-06 with git
2.43.0: ``symbolic-ref`` answers ``fatal: not a git repository`` on a
helper-shaped world without it, inside a real repository too), so the
helper writes it, and the world it makes is one ``git`` itself opens.
"""

from __future__ import annotations

import os
import subprocess

from tests.hooks.runner_helpers import make_project
from vsdd.hooks.gitfs import head_name


def _scratch_env(tmp_path: os.PathLike) -> dict:
    """A scratch git configuration of the test's own: nothing of the person's
    configuration is read or written."""
    config = tmp_path / "gitconfig"
    config.write_text("[init]\n\tdefaultBranch = main\n", encoding="utf-8")
    env = dict(os.environ)
    env["GIT_CONFIG_GLOBAL"] = str(config)
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    return env


def _opened_branch(worktree, env) -> str:
    answer = subprocess.run(
        ["git", "symbolic-ref", "HEAD"],
        cwd=str(worktree),
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert answer.returncode == 0, answer.stderr
    return answer.stdout.strip()


def test_helper_worktree_is_one_git_itself_opens(tmp_path):
    """The worktree the helper makes, set in a real repository, is one git
    itself opens: symbolic-ref answers the branch under ``refs/heads/``, and
    the product's branch reader answers the branch for the same git
    directory."""
    root = make_project(tmp_path, story="S-1.02")
    env = _scratch_env(tmp_path)
    subprocess.run(["git", "init", "-q", str(root)], check=True,
                   capture_output=True, timeout=30, env=env)
    worktree = root / ".worktrees" / "S-1.02"
    git_dir = root / ".git" / "worktrees" / "S-1.02"
    assert _opened_branch(worktree, _scratch_env(tmp_path)) == "refs/heads/story/S-1.02"
    assert head_name(git_dir) == ("branch", "story/S-1.02")


def test_the_default_form_is_the_git_form(tmp_path):
    """ORCH-705's default: ``make_project`` writes the branch as git does,
    under ``refs/heads/``, and the ``commondir`` pointer with it — the form
    the helper's consumers measure."""
    make_project(tmp_path, story="S-1.02")
    root = tmp_path / "factory-project"
    git_dir = root / ".git" / "worktrees" / "S-1.02"
    assert (git_dir / "HEAD").read_text(encoding="utf-8") == (
        "ref: refs/heads/story/S-1.02\n")
    assert (git_dir / "commondir").read_text(encoding="utf-8") == "../..\n"
    assert (git_dir / "gitdir").read_text(encoding="utf-8") == (
        str(root / ".worktrees" / "S-1.02" / ".git") + "\n")
    assert (root / ".worktrees" / "S-1.02" / ".git").read_text(
        encoding="utf-8").startswith("gitdir: ")


def test_a_spike_worktree_carries_a_slash_branch(tmp_path):
    """The slash form survives: a spike's branch is ``spike/<name>`` and git
    answers it whole."""
    root = make_project(tmp_path, story="spike-sample")
    subprocess.run(["git", "init", "-q", str(root)], check=True,
                   capture_output=True, timeout=30,
                   env=_scratch_env(tmp_path))
    worktree = root / ".worktrees" / "spike-sample"
    assert _opened_branch(worktree, _scratch_env(tmp_path)) == (
        "refs/heads/spike/sample")
