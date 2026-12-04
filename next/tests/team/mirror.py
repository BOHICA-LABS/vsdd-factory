"""The mirror (plan proof-team-1 3.2; spec proof-team.md "The harness").

A mirror is a second bare repository that follows the team's first:
``git clone --mirror`` of the team's bare repository under the team's
``remote/`` directory, refreshed with one forced fetch of every ref. With
:meth:`Mirror.serve` a clone is pointed at it through an ``insteadOf``
rewrite of the team's address, so a scenario can prove what
``vsdd doctor`` prints of the two addresses and what a fetch reaches.

The mirror is a test-side repository, not a team repository: it is made and
read with the harness's closed git environment for a git outside a clone,
never with an environment of the caller's.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from .harness import HarnessError, closed_git_env

__all__ = ["Mirror", "mirror"]


class Mirror:
    """One mirror of the team's bare repository, and the rewrite to it."""

    def __init__(self, team, path: Path, name: str):
        self.team = team
        self.path = Path(path)
        self.name = name

    @property
    def address(self) -> str:
        """The URL the mirror is served at, from the team's own address:
        ``https://github.com/acme/<name>.git`` for the team's
        ``https://github.com/acme/tally.git``."""
        head = self.team.address.rsplit("/", 1)[0]
        return f"{head}/{self.name}.git"

    def refresh(self) -> None:
        """Follow the team's bare repository: one forced fetch of every
        ref, so rewinds and deletions propagate too."""
        self._git("fetch", "origin", "+refs/*:refs/*")

    def serve(self, clone) -> None:
        """Point the clone's remote at this mirror: its URL becomes the
        mirror's ``address``, and an ``insteadOf`` maps that address back
        onto the mirror's path — and only while that remote's URL is the
        team's (plan 5.3, ``not_ours``): a rewrite of a stranger's address
        is not this mirror's to make. The clone's doctor then prints the
        mirror's address, where the team's other clones print the team's."""
        url = clone.git(
            "config", "--get", f"remote.{clone.remote_name}.url"
        ).strip()
        if url != self.team.address:
            raise HarnessError(
                "not_ours",
                f"{clone.name}.{clone.remote_name} is {url!r}, not the team's "
                f"{self.team.address!r}; the mirror serves the team's address only",
            )
        clone.git("config", f"url.{self.path}.insteadOf", self.address)
        clone.git("remote", "set-url", clone.remote_name, self.address)

    def _git(self, *args: str) -> str:
        done = subprocess.run(
            ["git", *args],
            cwd=str(self.path),
            env=closed_git_env(self.team.directory / "git-home" / "mirror"),
            capture_output=True,
            text=True,
        )
        if done.returncode != 0:
            raise HarnessError(
                "git_failed", f"git {' '.join(args)}: {done.stderr.strip()}"
            )
        return done.stdout


def mirror(team, name: str = "mirror") -> Mirror:
    """``git clone --mirror`` of ``team.remote.bare`` at the team's
    ``remote/<name>.git``; the mirror follows the bare repository from its
    own ``refresh()`` on."""
    if not Path(team.bare).is_dir():
        raise HarnessError("no_bare", f"{team.bare} is not the team's bare repository")
    path = Path(team.remote_dir) / f"{name}.git"
    if path.exists():
        raise HarnessError("exists", str(path))
    done = subprocess.run(
        ["git", "clone", "--mirror", "-q", str(team.bare), str(path)],
        cwd=str(team.directory),
        env=closed_git_env(team.directory / "git-home" / "mirror"),
        capture_output=True,
        text=True,
    )
    if done.returncode != 0:
        raise HarnessError(
            "git_failed", f"git clone --mirror {name}: {done.stderr.strip()}"
        )
    return Mirror(team, path, name)
