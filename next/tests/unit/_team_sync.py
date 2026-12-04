"""Test support for the sync unit (plan team-sync, section 2).

``pair(tmp_path)`` builds the origin with ``_repo.make_project(remote=True)``
and a second clone of the same bare repository, each with its own identity
and its own remote name; the state branch is pushed to the bare repository,
so the origin's ``vsdd sync`` makes it ``switched`` and the second clone's
real ``vsdd init`` makes it ``joined``. ``hook(bare, name, body)`` installs
a ``pre-receive`` or ``post-receive`` script. Every remote is a bare
repository under the test's own directory, named by a file path: no test
reaches a network host.
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from types import SimpleNamespace

from tests.unit._fresh_repo import F
from tests.unit._repo import make_project, set_keys
from tests.unit._team_repo import IDENTITY_EMAIL, IDENTITY_NAME

__all__ = ["IDENTITY_EMAIL", "IDENTITY_NAME", "F", "hook", "pair"]


def _git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True)


def _identity(root: Path, index: int) -> None:
    _git(root, "config", "user.name", f"{IDENTITY_NAME} {index}")
    _git(root, "config", "user.email", f"{IDENTITY_EMAIL}.{index}")


def hook(bare: Path, name: str, body: str) -> Path:
    """The hook ``name`` (``pre-receive``, ``post-receive``) at the bare
    repository, with ``body`` as its text, executable."""
    path = Path(bare) / "hooks" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("#!/bin/sh\n" + body + "\n", encoding="utf-8")
    path.chmod(0o755)
    return path


def pair(tmp_path, *, enable_team: bool = True):
    """The origin (clone A) and a second clone B of one bare repository.

    The origin is mounted by the real ``vsdd init``; the state branch holds
    ``[team] enabled = <enable_team>``. The origin's remote names the bare
    repository ``shared``; B's names it ``upstream`` — T-REMOTE reads the
    upstream, never a name. Each clone has an identity of its own."""
    tmp_path = Path(tmp_path)
    origin = make_project(tmp_path / "origin", remote=True)
    bare = tmp_path / "origin" / "remote.git"  # make_project's bare, under the origin
    _git(origin, "remote", "rename", "origin", "shared")
    # The state branch goes to the bare with team use OFF, as it was mounted;
    # the origin's own factory.toml carries the person's new [team] line,
    # uncommitted — the switch the first sync publishes. A story reaches the
    # shared branch through a pull request and CI (T-SWITCH), so the pair's
    # delivery is the team's: mode pr, CI required, and the integration
    # branch's remote named the way a team's host serves it — git's
    # insteadOf rewrite puts the bare repository under the address, so no
    # test reaches a network host.
    _git(origin / ".factory", "push", "shared", F)
    if enable_team:
        set_keys(origin, "delivery", mode="pr", ci="required")
        set_keys(origin, "team", enabled=True)
    _git(origin, "remote", "set-url", "shared", "git@github.com:vsdd-factory/pair.git")
    _git(origin, "config", f"url.{bare}.insteadOf", "git@github.com:vsdd-factory/pair.git")
    clone = tmp_path / "clone-b"
    _git(tmp_path, "clone", "-o", "upstream", str(bare), str(clone))
    # B joins under the team's switch rows, so its remote's CONFIGURED
    # address is served the way A's is: git's insteadOf rewrite puts the
    # bare repository under the same team address.
    _git(clone, "remote", "set-url", "upstream", "git@github.com:vsdd-factory/pair.git")
    _git(clone, "config", f"url.{bare}.insteadOf", "git@github.com:vsdd-factory/pair.git")
    _identity(origin, 1)
    _identity(clone, 2)
    return SimpleNamespace(origin=origin, clone=clone, bare=bare, remote=str(bare))
