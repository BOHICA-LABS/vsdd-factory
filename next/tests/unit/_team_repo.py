"""Test support for the team unit: the first clone and a second one.

``team(tmp_path, *, enabled, min_plugin="")`` builds the origin with
``_repo.make_project(remote=True)``, sets the ``[team]`` keys in its mounted
``factory.toml`` with ``_repo.set_keys``, commits and pushes the state
branch, and then clones the repository with ``-o shared``, so the second
clone's one remote is not named ``origin`` — the shape T-JOIN decides on.
Returns both roots and the origin's URL.

The autouse fixture clears ``GIT_AUTHOR_*``, ``GIT_COMMITTER_*`` and
``EMAIL``, so an identity comes from the repositories' configuration, as it
does for the tool's callers.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.unit._fresh_repo import F, cli, launcher, tool  # noqa: F401 - ride along
from tests.unit._repo import make_project, set_keys

IDENTITY_EMAIL = "factory@example.test"
IDENTITY_NAME = "Factory Test"


@pytest.fixture(autouse=True)
def no_person_environment(monkeypatch):
    """No identity from the environment: git is asked, as T-WHO asks it."""
    for name in list(os.environ):
        if (
            name.startswith("GIT_AUTHOR_")
            or name.startswith("GIT_COMMITTER_")
            or name == "EMAIL"
        ):
            monkeypatch.delenv(name)


def _git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )


def _configure_identity(root: Path) -> None:
    _git(root, "config", "user.email", IDENTITY_EMAIL)
    _git(root, "config", "user.name", IDENTITY_NAME)


def team(tmp_path, *, enabled: bool, min_plugin: str = "", remote: str = "shared"):
    """The first clone of a team, and a second one that did not create the
    state. The state branch holds ``[team]`` with the keys given; the second
    clone mounts it through the remote named ``remote``."""
    origin = make_project(tmp_path / "origin", remote=True)
    url = str(origin)
    set_keys(origin, "team", enabled=enabled, min_plugin=min_plugin)
    _git(origin / ".factory", "add", "-A")
    _git(origin / ".factory", "commit", "-qm", "vsdd test: the team's factory.toml")
    _git(origin / ".factory", "push", "origin", F)
    clone = Path(tmp_path) / "clone"
    _git(tmp_path, "clone", "-o", remote, url, str(clone))
    _configure_identity(clone)
    return SimpleNamespace(origin=origin, clone=clone, url=url, remote=remote)
