"""The git of pull-request delivery (plan delivery-pr.md 3.5, D3, D10; the
push table 3.3; T-REMOTE, T-PUSH, F4, F12, F15, F17).

The remote of the target branch is read through the team module's
``branch_remote`` (promise P10); the address through ``git config --get``,
which answers the configured address and not the rewritten one (D3). Every
fetch writes the remote-tracking ref alone (F15); a push that did not report
success is judged by a fetch and a comparison of commits, never by its exit
status (F3, F17, T-PUSH).
"""

from __future__ import annotations

from pathlib import Path

from ..state import gitrun

ACCEPTED = "accepted"
NOT_TAKEN = "not_taken"
ARRIVED = "arrived"
UNKNOWN = "unknown"


class RemoteError(Exception):
    """A git call of the remote failed (3.5); ``message`` carries git's line."""

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


def address(root, remote: str, *, home=None) -> str:
    """The configured address of ``remote`` (D3): what the person configured,
    with no ``insteadOf`` rewriting applied. ``home`` is the directory the
    git call runs at (D6: ``None`` is the project root, as today)."""
    try:
        return gitrun.git(home if home is not None else root,
                          "config", "--get", f"remote.{remote}.url").strip()
    except gitrun.GitError as exc:
        raise RemoteError(f"the remote {remote} has no address: {exc}") from exc


def remote_head(root, remote: str, branch: str, *, home=None) -> str:
    """The head of the remote-tracking ref; empty when none is fetched."""
    try:
        return gitrun.git(home if home is not None else root,
                          "rev-parse", f"refs/remotes/{remote}/{branch}").strip()
    except gitrun.GitError:
        return ""


def fetch(ctx, remote: str, branch: str, *, home=None) -> str:
    """Fetch one branch to its remote-tracking ref and answer its head
    (F15): the ``+`` refspec form, so a rewound branch arrives too. Writes no
    other ref. Raises :class:`RemoteError` when the fetch fails. ``home`` is
    the directory the git calls run at (D6: ``None`` is the project root)."""
    root = Path(home) if home is not None else Path(ctx.root)
    refspec = f"+refs/heads/{branch}:refs/remotes/{remote}/{branch}"
    try:
        gitrun.git(root, "fetch", remote, refspec)
        return gitrun.git(root, "rev-parse", f"refs/remotes/{remote}/{branch}").strip()
    except gitrun.GitError as exc:
        raise RemoteError(f"the fetch of {branch} from {remote} failed: {exc}") from exc


def _has_upstream(root, branch: str, *, home=None) -> bool:
    try:
        return bool(
            gitrun.git(home if home is not None else root,
                       "for-each-ref", "--format=%(upstream)",
                       f"refs/heads/{branch}").strip()
        )
    except gitrun.GitError:
        return False


def _push_argv(root, remote: str, branch: str, *, lease: str, home=None) -> list:
    argv = ["push"]
    if not _has_upstream(root, branch, home=home):
        argv.append("-u")  # F4: the first push sets the upstream to its own name
    argv += [remote, f"refs/heads/{branch}:refs/heads/{branch}"]
    if lease:
        argv.insert(2, f"--force-with-lease=refs/heads/{branch}:{lease}")  # F12, F16
    return argv


def _judged(ctx, remote: str, branch: str, head: str, pushed: str, line: str,
            *, home=None):
    """The judgement of a push that did not report success (3.3, F3, F17):
    the fetch fails, ``unknown``; the fetched head contains ``L``, accepted;
    it equals ``P``, ``not_taken``; else commits arrived, ``arrived``."""
    try:
        fetched = fetch(ctx, remote, branch, home=home)
    except RemoteError:
        return UNKNOWN, line
    root = Path(home) if home is not None else Path(ctx.root)
    if fetched == head:
        return ACCEPTED, ""
    from ..state.worktrees import is_ancestor

    if is_ancestor(root, head, fetched):
        return ACCEPTED, ""
    if pushed and fetched == pushed:
        return NOT_TAKEN, line
    return ARRIVED, line


def push(ctx, tree, remote: str, branch: str, head: str, *, pushed: str = "", lease: str = "",
         home=None) -> tuple:
    """Push the story branch (3.3) and judge the result. ``tree`` is the
    working tree the call runs in; ``pushed``, the head the remote last took
    from this clone; ``lease``, the head the remote must still be at (F12).
    ``home`` is the directory the branch-reading git calls run at (D6:
    ``None`` is the project root). Answers ``(state, detail)``:
    ``accepted`` with the head, or one of ``not_taken``, ``arrived``,
    ``unknown`` with git's line."""
    root = Path(home) if home is not None else Path(ctx.root)
    argv = _push_argv(root, remote, branch, lease=lease, home=home)
    try:
        gitrun.git(tree, *argv)
        return ACCEPTED, head
    except gitrun.GitError as exc:
        lines = [one.strip() for one in exc.stderr.splitlines() if one.strip()]
        line = lines[-1] if lines else str(exc)
        state, detail = _judged(ctx, remote, branch, head, pushed, line, home=home)
        return state, detail
