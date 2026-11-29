"""The one runner under :func:`vsdd.state.gitrun.git` and
:func:`vsdd.state.gitrun.git_bytes` (WR-flags-core-11): the same three
:class:`~vsdd.state.gitrun.GitError` branches, so the same failure through
either door raises the same message, code and stderr."""

from __future__ import annotations

import inspect
import os
import subprocess

import pytest

import vsdd.state.gitrun as gitrun
from vsdd.state.gitrun import GitError, git, git_bytes


def _git(root, *args: str) -> None:
    env = dict(os.environ)
    env.update(
        {
            "GIT_CONFIG_GLOBAL": "/dev/null",
            "GIT_CONFIG_SYSTEM": "/dev/null",
            "GIT_TERMINAL_PROMPT": "0",
        }
    )
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, env=env)


class TestOneRunner:
    def test_an_unknown_commit_raises_the_same_error_twice(self, tmp_path):
        _git(tmp_path, "init", "-b", "develop")
        _git(tmp_path, "config", "user.email", "factory@example.test")
        _git(tmp_path, "config", "user.name", "Factory Test")
        _git(tmp_path, "commit", "--allow-empty", "-m", "base")
        with pytest.raises(GitError) as text_call:
            git(tmp_path, "rev-parse", "no-such-commit")
        with pytest.raises(GitError) as bytes_call:
            git_bytes(tmp_path, "rev-parse", "no-such-commit")
        assert text_call.value.returncode == bytes_call.value.returncode
        assert text_call.value.returncode != 0
        assert str(text_call.value) == str(bytes_call.value)
        assert text_call.value.stderr == bytes_call.value.stderr

    def test_git_without_check_answers_an_unknown_commit(self, tmp_path):
        # the non-zero exit is _run's under ``check``; without it the exit
        # is the caller's to take: stdout answers, no raise
        _git(tmp_path, "init", "-b", "develop")
        _git(tmp_path, "config", "user.email", "factory@example.test")
        _git(tmp_path, "config", "user.name", "Factory Test")
        _git(tmp_path, "commit", "--allow-empty", "-m", "base")
        with pytest.raises(GitError):
            git(tmp_path, "rev-parse", "no-such-commit")
        out = git(tmp_path, "rev-parse", "no-such-commit", check=False)
        assert out == "no-such-commit"  # rev-parse echoes the unresolved argument

    def test_a_missing_binary_raises_the_same_error_twice(self, monkeypatch):
        def gone(*args, **kwargs):
            raise FileNotFoundError("[Errno 2] No such file or directory: 'git'")

        monkeypatch.setattr(subprocess, "run", gone)
        with pytest.raises(GitError) as text_call:
            git(".", "status")
        with pytest.raises(GitError) as bytes_call:
            git_bytes(".", "status")
        assert text_call.value.returncode == bytes_call.value.returncode == 127
        assert str(text_call.value) == str(bytes_call.value)
        assert "not available" in text_call.value.stderr

    def test_a_timeout_raises_code_124_from_the_shared_branch(self, monkeypatch):
        def slow(*args, **kwargs):
            raise subprocess.TimeoutExpired(cmd="git", timeout=1, stderr=b"busy")

        monkeypatch.setattr(subprocess, "run", slow)
        with pytest.raises(GitError) as text_call:
            git(".", "status", timeout=1)
        with pytest.raises(GitError) as bytes_call:
            git_bytes(".", "status", timeout=1)
        assert text_call.value.returncode == bytes_call.value.returncode == 124
        assert str(text_call.value) == str(bytes_call.value)
        assert "timed out" in str(text_call.value)

    def test_the_module_docstring_names_both_doors(self):
        # WR-flags-core-r3-C1-3: git_bytes calls _run directly, so the
        # module's own docstring may not claim every call goes through git
        doc = " ".join(inspect.getdoc(gitrun).split())
        assert "git_bytes" in doc, doc
        assert "Every git call the product makes goes through" not in doc, doc
        # _run stays the one home of the subprocess call and its branches
        assert "one home of the subprocess call" in doc, doc

    def test_the_plain_calls_still_answer(self, tmp_path):
        _git(tmp_path, "init", "-b", "develop")
        _git(tmp_path, "config", "user.email", "factory@example.test")
        _git(tmp_path, "config", "user.name", "Factory Test")
        (tmp_path / "hello.txt").write_text("hi\n", encoding="utf-8")
        _git(tmp_path, "add", "-A")
        assert git(tmp_path, "status", "--porcelain") == "A  hello.txt"
        _git(tmp_path, "commit", "--allow-empty", "-m", "later")
        assert git_bytes(tmp_path, "rev-parse", "HEAD").decode().strip()
