"""The fixture the two Bash rules' test files share (the finding
WR-rules-bash-21): a factory project with real git, moved out of
``test_rules_bash_rows`` so the files import no test module."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest


def _git(root: Path, *args: str) -> str:
    run = subprocess.run(["git", *args], cwd=str(root), capture_output=True,
                         text=True, check=False)
    assert run.returncode == 0, run.stderr
    return run.stdout


@pytest.fixture
def bash_project(tmp_path: Path) -> dict:
    """A factory project with real git: a tracked source tree whose names
    hold spaces and accents, build output git ignores, a story worktree, a
    spike worktree and a linked worktree under ``.claude`` (plan 2)."""
    root = tmp_path / "bash-project"
    root.mkdir()
    (root / ".factory").mkdir()
    (root / ".factory" / "factory.toml").write_text(
        "schema = 1\n\n[paths]\nsource = ['src/**']\n"
        "tests = ['tests/**', 'src/**/tests.rs']\n", encoding="utf-8")
    (root / ".gitignore").write_text("target/\n__pycache__/\n", encoding="utf-8")
    (root / "src").mkdir()
    (root / "src" / "na me é.rs").write_text("fn main() {}\n", encoding="utf-8")
    (root / "docs").mkdir()
    (root / "docs" / "note.md").write_text("notes\n", encoding="utf-8")
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "t@t")
    _git(root, "config", "user.name", "t")
    _git(root, "checkout", "-q", "-b", "develop")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "init")
    story = root / ".worktrees" / "S-9.02"
    _git(root, "worktree", "add", "-q", str(story), "-b", "story/S-9.02")
    spike = root / ".worktrees" / "spike-x"
    _git(root, "worktree", "add", "-q", str(spike), "-b", "spike/x")
    linked = root / ".claude" / "worktrees" / "a"
    _git(root, "worktree", "add", "-q", str(linked), "-b", "wt-a")
    holdout = root / ".factory" / "holdout"
    holdout.mkdir(parents=True)
    (holdout / "HS-001.md").write_text("# h\n", encoding="utf-8")
    return {"root": root, "story": story, "spike": spike, "linked": linked,
            "tmp": str(tmp_path)}
