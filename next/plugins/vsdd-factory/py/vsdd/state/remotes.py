"""Where a branch is fetched and pushed: T-REMOTE's choice (plan 3.3).

The one reading of ``branch.<name>.remote`` and ``branch.<name>.merge`` and
of the repository's remotes. It answers for one branch; who holds the state
branch is ``mount.state_remotes`` and its file twin — the two questions are
kept apart (finding WR-records-locks-F1-5). Writes nothing; raises
:class:`GitError` when git itself fails and nothing else.
"""

from __future__ import annotations

from dataclasses import dataclass

from .gitrun import GitError
from .store import root_of

__all__: list[str] = []


def git(cwd, *args, **kwargs):
    """The module's hookable helper: a thin call of ``gitrun.git``, read at
    the call so a test's ``monkeypatch.setattr(gitrun, "git", ...)`` faults
    every reading here, as the push's tie test holds."""
    from .gitrun import git as run_git

    return run_git(cwd, *args, **kwargs)


@dataclass(frozen=True)
class Choice:
    """The one answer for one branch: how its fetch and push are aimed."""

    branch: str
    status: str
    remote: str
    message: str

    @property
    def ok(self) -> bool:
        return self.status in ("upstream", "single")


def remote_names(root, *, run_git=None) -> list[str]:
    """The repository's remote names, as ``git remote`` lists them — the one
    reading of the remote list (finding WR-team-core-14: ``branch_remote``,
    ``mount.state_remotes`` and, in M1's and S3's hands, ``commits.push_remote``
    and ``worktrees._remote_head`` all read it here). Raises
    :class:`GitError` when git itself fails. ``run_git`` is the caller's own
    git helper, so its tests fault their helper and still see the listing
    fail; the module's own when it is left out — read from :mod:`gitrun` at
    the call, so a test's ``monkeypatch.setattr(gitrun, "git", ...)``
    faults this reading too."""
    run_git = run_git or git  # the module's hookable helper
    return [line.strip() for line in run_git(root_of(root), "remote").splitlines() if line.strip()]


def _config_get(root, key: str) -> str | None:
    """The key's value; ``None`` when unset (exit 1); ``GitError`` for a
    fault — T3: a branch name with a blank, ``*`` or a line break is a
    literal key, and exit 1 is the unset answer for those too. The helper
    is read from :mod:`gitrun` at the call, so a faulted helper faults
    this read (the tie test of the push holds it)."""
    try:
        return git(root, "config", "--get", key, check=True)  # the module's helper
    except GitError as exc:
        if exc.returncode == 1:
            return None
        raise


def branch_remote(root, branch: str) -> Choice:
    """How the branch ``branch`` is fetched and pushed, by ``branch.<b>.remote``,
    ``branch.<b>.merge`` and the remotes (plan 3.3, T3):

    - a listed name with ``.merge`` unset or ``refs/heads/<b>``: ``upstream``;
    - a listed name with another merge ref: ``other_ref``;
    - ``.`` or a name no remote lists: ``no_remote``;
    - unset with one remote: ``single``, with that remote's name;
    - unset with several: ``ambiguous``; with none: ``none``.

    A message that is not ``.ok`` ends with its remedy, runnable as git
    commands with the placeholders filled: the choice stays the person's.
    """
    branch = str(branch)
    root = root_of(root)
    chosen = _config_get(root, f"branch.{branch}.remote")
    names = remote_names(root)
    if chosen is None:
        if len(names) == 1:
            return Choice(
                branch, "single", names[0],
                f"branch {branch} has no upstream; git records {names[0]} as the one remote",
            )
        if len(names) > 1:
            return Choice(
                branch, "ambiguous", "",
                f"branch {branch} has no upstream and {len(names)} remotes "
                f"({', '.join(names)}; the git config runs in your own "
                "terminal): "
                f"run git config branch.{branch}.remote <name>",
            )
        return Choice(
            branch, "none", "",
            f"branch {branch} has no upstream and the repository has no remote "
            "(the git config runs in your own terminal): "
            f"run git config branch.{branch}.remote <name>, "
            f"after git remote add <name> <address>",
        )
    chosen = chosen.strip()
    if chosen in names and chosen != ".":
        merge = _config_get(root, f"branch.{branch}.merge")
        if merge is None:
            return Choice(
                branch, "upstream", chosen,
                f"branch {branch} pushes to and fetches from {chosen}",
            )
        merge = merge.strip()
        if merge == f"refs/heads/{branch}":
            return Choice(
                branch, "upstream", chosen,
                f"branch {branch} pushes to and fetches from {chosen}",
            )
        return Choice(
            branch, "other_ref", chosen,
            f"branch {branch}'s upstream merge ref is {merge}, not its own "
            "name (the git config runs in your own terminal): "
            f"run git config branch.{branch}.merge refs/heads/{branch}",
        )
    return Choice(
        branch, "no_remote", "",
        f"branch {branch}'s remote is {chosen!r}, which no remote of this "
        "repository lists (the git config runs in your own terminal): "
        f"run git config branch.{branch}.remote <name>",
    )
