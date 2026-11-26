"""Test support for the ``init --fresh`` and detection unit (plan 2).

``make_project`` runs ``init``, so it does not fit here: the tests of the
create path need a repository with no state at all. This module gives the
plumbing one step at a time: :func:`repo` (one commit, no ``init``),
:func:`state_branch`, :func:`bare_remote`, :func:`tool` (a ``sh`` stand-in),
:func:`cli` (the dispatcher in process) and :func:`launcher` (``P/bin/vsdd``).

Test files start with::

    from ._fresh_repo import *  # noqa: F401,F403 - fixtures ride along

which puts the fixtures into the module's namespace: ``tenv`` (autouse: a
first-in-PATH stand-in directory beside the system's) and ``bound`` (15
seconds, then the test fails — the leash of the kill tests).
"""

from __future__ import annotations

import io
import json
import os
import signal
import subprocess
from pathlib import Path

import pytest

from vsdd.cli import dispatch
from vsdd.state.gitrun import git

F = "factory-artifacts"
RC = "factory-artifacts-rc"

ROOT = Path(__file__).resolve().parents[2]
LAUNCHER = ROOT / "plugins" / "vsdd-factory" / "bin" / "vsdd"


@pytest.fixture(autouse=True)
def tenv(tmp_path, monkeypatch):
    """The template environment: stand-ins first on PATH, the system after."""
    bin_dir = tmp_path / "fakebin"
    bin_dir.mkdir()
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}")
    yield bin_dir


@pytest.fixture
def bound():
    """15 seconds, then the test fails loudly: the kill tests' leash."""

    def handler(signum, frame):  # noqa: ARG001 - signal signature
        raise AssertionError("the test ran past its 15-second bound")

    old_handler = signal.signal(signal.SIGALRM, handler)
    signal.setitimer(signal.ITIMER_REAL, 15)
    yield
    signal.setitimer(signal.ITIMER_REAL, 0)
    signal.signal(signal.SIGALRM, old_handler)


def commit_all(root: Path, message: str) -> None:
    subprocess.run(["git", "add", "-A"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-qm", message], cwd=root, check=True, capture_output=True)


def repo(tmp_path, name: str = "proj", *, files: dict | None = None, branch: str = "develop"):
    """A scratch repository with one commit on ``branch``; no ``init``."""
    root = Path(tmp_path) / name
    root.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "-b", branch, str(root)], check=True, capture_output=True)
    subprocess.run(
        ["git", "config", "user.email", "factory@example.test"], cwd=root, check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "config", "user.name", "Factory Test"], cwd=root, check=True, capture_output=True
    )
    (root / "README.md").write_text("# scratch\n", encoding="utf-8")
    commit_all(root, "initial")
    for file_name, text in (files or {}).items():
        path = root / file_name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    if files:
        commit_all(root, "files")
    return root


def state_branch(root: Path, files: dict, *, mount: bool = False) -> str:
    """A state branch holding ``files``, built with plumbing (as
    ``_create_branch`` does; ``worktree add --orphan`` needs git 2.42).
    Mounts at ``<root>/.factory`` when ``mount``; a branch that exists is
    replaced, a worktree that is already mounted is kept and refreshed."""
    entries = []
    for name, text in sorted(files.items()):
        sha = git(root, "hash-object", "-w", "--stdin", input=text)
        entries.append(f"100644 blob {sha}\t{name}")
    tree = git(root, "mktree", input="\n".join(entries) + "\n")
    commit = git(root, "commit-tree", tree, "--no-gpg-sign", "-m", "vsdd test: state")
    old = git(root, "rev-parse", "-q", "--verify", f"refs/heads/{F}", check=False).strip()
    git(root, "update-ref", f"refs/heads/{F}", commit, old)
    if mount:
        target = Path(root) / ".factory"
        if (target / ".git").exists():
            for name, text in files.items():  # refresh the mounted copy
                (target / name).write_text(text, encoding="utf-8")
        else:
            git(root, "worktree", "add", str(target), F)
    return commit


def bare_remote(root: Path, name: str = "origin") -> Path:
    """A bare remote beside ``root``, added under ``name``, HEAD pushed."""
    bare = root.parent / f"{name}.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True, capture_output=True)
    git(root, "remote", "add", name, str(bare))
    git(root, "push", "-q", name, "HEAD")
    return bare


def tool(bin_dir, name: str, script: str) -> Path:
    """A ``sh`` stand-in: ``<bin_dir>/<name>`` runs ``script`` when called."""
    path = Path(bin_dir) / name
    path.write_text("#!/bin/sh\n" + script.rstrip("\n") + "\n", encoding="utf-8")
    path.chmod(0o755)
    return path


def cli(root, *args, tty: bool = True, caller: str | None = None) -> tuple[int, dict, str]:
    """The real dispatcher, in process, quietly. Returns (code, data, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    environ = {"HOME": str(Path(root).parent)}
    if caller is not None:
        environ["VSDD_CALLER"] = caller
    code = dispatch.main(
        ["-C", str(root), *args],
        stdout=out,
        stderr=err,
        stdin_tty=tty,
        environ=environ,
    )
    data = json.loads(out.getvalue()) if out.getvalue().strip() else {}
    return code, data, err.getvalue()


def launcher(root, *args, env: dict | None = None) -> subprocess.CompletedProcess:
    """``P/bin/vsdd`` as a subprocess — the person's route through the shim."""
    base = {"PATH": os.environ.get("PATH", ""), "HOME": str(root)}
    base.update(env or {})
    return subprocess.run(
        [str(LAUNCHER), "-C", str(root), *args],
        capture_output=True,
        text=True,
        env=base,
    )
