"""The push of the state branch and its judgment (T-PUSH; plan team-sync
3.4, :func:`sync_push.push_commit`).

One push, carrying the lease of the head it was built on, made through the
network form of the git helper; the reason git printed is never the
answer. After a push that did not report success the remote is listed and
fetched again and the verdict is measured by comparing commits: contained
is ``accepted``, a missing branch or a vanished head is T-HISTORY's
answer, an unchanged head is ``refused``, a moved head that holds what was
built on is a ``lost_race``, and a listing or fetch that fails as well is
``unknown`` (fact 1: what tells a lost race from a declined push is a
fetch afterwards).
"""

from __future__ import annotations

from .gitrun import GitError, git
from .store import root_of

__all__: list[str] = []

#: Containment is commits' one answer (finding WR-team-sync-18: this
#: module kept its own private copy of the verdict).
from .commits import contains as _contains  # noqa: E402 - the one home


def push_commit(root, commit: str, *, built_on: str, remote: str, timeout: int) -> dict:
    """Push ``commit`` — the mount's head — to ``refs/heads/<state
    branch>``, naming the head it was built on (T-PUSH): the push carries
    ``--force-with-lease=refs/heads/<branch>:<built_on>``, so the remote
    takes it only while its head is still that commit. The verdict is
    measured after the push by listing and fetching, never from git's
    text; a fetch made to judge a push writes no record and moves no
    mount (facts 12, 16, 20). Answers ``verdict`` (``accepted``,
    ``missing``, ``rewritten``, ``refused``, ``lost_race``, ``unknown``),
    ``remote_head``, ``error``."""
    from . import mount as mount_module
    from .commits import remote_head as list_remote_head

    branch = mount_module.STATE_BRANCH
    root = root_of(root)
    state_base = root / ".factory"
    try:
        listed = list_remote_head(root, remote, branch, timeout=timeout)
    except GitError as exc:
        return {"verdict": "unknown", "remote_head": "", "error": str(exc)}
    try:
        git(
            state_base,
            "-c", "core.hooksPath=/dev/null",
            "push", remote,
            f"--force-with-lease=refs/heads/{branch}:{built_on}",
            f"{commit}:refs/heads/{branch}",
            timeout=timeout,
        )
        push_fault = ""
    except GitError as exc:
        push_fault = str(exc)
    try:
        listed_now = list_remote_head(root, remote, branch, timeout=timeout)
        if listed_now is not None:
            git(
                root, "fetch", remote,
                f"+refs/heads/{branch}:refs/remotes/{remote}/{branch}",
                timeout=timeout,
            )
    except GitError as exc:
        # The listing or the fetch fails as well: unknown, whatever the push
        # reported (fact 3: an accepted answer can be lost).
        return {"verdict": "unknown", "remote_head": listed or "", "error": str(exc)}
    if listed_now is None:
        # The branch vanished while the push ran, or was never there: the
        # sync's T-HISTORY answers the caller from this.
        return {"verdict": "missing", "remote_head": "", "error": ""}
    if _contains(git, root, commit, listed_now):
        return {"verdict": "accepted", "remote_head": listed_now, "error": ""}
    if built_on and not _contains(git, root, built_on, listed_now):
        return {
            "verdict": "rewritten",
            "remote_head": listed_now,
            "error": f"the state branch on {remote} no longer contains {built_on[:12]}",
        }
    if built_on and listed_now == built_on:
        # The remote's head is where this push was built on: it did not
        # move, so the push was not taken and nobody else moved the branch
        # — git's own line says why (fact 1). A head the first listing
        # already held is no evidence of stillness: the other clone's push
        # may land between this mint's sync and this listing, and that
        # race is a lost race, not a refusal (WR-team-handoff-2).
        return {
            "verdict": "refused",
            "remote_head": listed_now,
            "error": push_fault or "the push was not taken",
        }
    return {"verdict": "lost_race", "remote_head": listed_now, "error": ""}
