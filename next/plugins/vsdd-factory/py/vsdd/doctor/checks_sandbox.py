"""The eight sandbox needs (plan doctor.md D8, ``sandbox-needs.md``).

Each need is one line ``sandbox.<x>``, probed with a write unless the need
says otherwise; the fix names the Bash sandbox (M4). Destructive steps follow
5.3: what this call made, it may remove; a stranger's file, and a foreign
``index.lock``, stay.
"""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from . import proc
from .table import Line

__all__ = ["SANDBOX_FIX", "bytecode_cache", "git_remote", "git_worktrees", "host_api",
           "signing", "state_dir", "uv_cache", "worktrees_dir"]

#: M4, the one home of the sandbox sentence (plan 3.6).
SANDBOX_FIX = "allow writes to {path} in the Bash sandbox or switch it off: a factory " \
    "run needs it off in 1.0"

_SANDBOX_FIX = SANDBOX_FIX


def _line(ident: str, fault: str, ok_text: str) -> Line:
    if fault:
        return Line(ident, "fail", f"{ok_text} takes no write ({fault})",
                    fix=_SANDBOX_FIX.format(path=ok_text))
    return Line(ident, "ok", f"{ok_text} takes a write")


def state_dir(env) -> list:
    """Write access to ``<root>/.factory/local`` — state, records, the log."""
    target = Path(env.root) / ".factory" / "local"
    fault = proc.probe_write(target)
    return [_line("sandbox.state-dir", fault, target)]


def worktrees_dir(env) -> list:
    """Write access to ``<root>/.worktrees``, made when absent and removed
    again only when this call made it (5.3)."""
    target = Path(env.root) / ".worktrees"
    made = not target.is_dir()
    fault = proc.probe_write(target)
    if made and not fault:
        try:
            target.rmdir()
        except OSError:
            made = False  # nothing to clean up; the directory stays, probed
    if fault:
        return [Line("sandbox.worktrees-dir", "fail",
                     f"{target} takes no write ({fault})",
                     fix=_SANDBOX_FIX.format(path=target))]
    return [Line("sandbox.worktrees-dir", "ok", f"{target} takes a write")]


def git_worktrees(env) -> list:
    """Writing git's own files for a linked worktree (fact 1): the state
    directory's index, rewritten as a commit does, under the store's
    ``flush.lock``."""
    from ..state import store
    from ..state.gitrun import git

    state = Path(env.root) / ".factory"
    try:
        with store.locked(env.root, "flush.lock", wait=3.0):
            return [_index_test(state, git)]
    except store.StoreBusy:
        return [Line("sandbox.git-worktrees", "unmeasured",
                     "another run holds the state's flush.lock")]
    except OSError as exc:
        return [Line("sandbox.git-worktrees", "unmeasured",
                     f"the flush lock is out of reach ({exc})")]


def _index_test(state: Path, git) -> Line:
    from ..state.gitrun import GitError

    try:
        raw = git(state, "rev-parse", "--git-path", "index.lock").strip()
    except (GitError, OSError) as exc:
        return Line("sandbox.git-worktrees", "fail", f"git did not answer: {exc}",
                    fix="/vsdd-factory:status --fix")
    lock = Path(raw) if Path(raw).is_absolute() else state / raw
    if lock.is_file():
        return Line("sandbox.git-worktrees", "unmeasured",
                    f"a lock sits at {lock}: another git holds the index")
    try:
        git(state, "update-index", "--force-write-index")
    except (GitError, OSError) as exc:
        return Line("sandbox.git-worktrees", "fail",
                    f"git could not write the state worktree's index: {exc}",
                    fix=_SANDBOX_FIX.format(path=".git/"))
    return Line("sandbox.git-worktrees", "ok",
                "git writes the state worktree's index (the commit path works)")


def signing(env) -> list:
    """Signed commits (facts 2 and 3): skipped when this repository does not
    sign, unmeasured without an identity, otherwise a real ``commit-tree -S``
    into a private object directory."""
    from ..state.gitrun import git

    answer = _git_output(git, env)
    if answer is None:
        return [Line("sandbox.signing", "unmeasured", "git did not answer")]
    gpgsign, code = answer
    if code == 1:
        return [Line("sandbox.signing", "skipped",
                     "this repository does not sign commits (commit.gpgsign is unset or false)")]
    if code != 0 or gpgsign not in ("true", "false"):
        return [Line("sandbox.signing", "unmeasured",
                     "commit.gpgsign is not a boolean git answers")]
    if gpgsign == "false":
        return [Line("sandbox.signing", "skipped",
                     "this repository does not sign commits (commit.gpgsign is false)")]
    return [_sign_probe(env, git)]


def _git_output(git, env) -> tuple[str, int] | None:
    from ..state.gitrun import GitError

    try:
        raw = git(env.root, "config", "--get", "--type=bool", "commit.gpgsign")
        return raw.strip(), 0
    except GitError as exc:
        return "", exc.returncode
    except OSError:
        return None


def _git_plain(env, *args: str) -> proc.Ran:
    return proc.run(["git", *args], environ=dict(env.environ), cwd=env.root)


def _sign_probe(env, git) -> Line:
    tree = _git_plain(env, "hash-object", "-t", "tree", "/dev/null")
    if tree.code != 0:
        return Line("sandbox.signing", "unmeasured", "git cannot hash the empty tree")
    ident = _git_plain(env, "var", "GIT_AUTHOR_IDENT")
    if ident.code != 0:
        return Line("sandbox.signing", "unmeasured",
                    "git has no author identity: git var GIT_AUTHOR_IDENT fails")
    scratch = tempfile.mkdtemp(prefix="vsdd-doctor-signing-")
    objects = Path(scratch) / "objects"
    objects.mkdir(parents=True, exist_ok=True)
    environment = dict(env.environ)
    environment["GIT_OBJECT_DIRECTORY"] = str(objects)
    environment["GIT_ALTERNATE_OBJECT_DIRECTORIES"] = str(Path(env.root) / ".git" / "objects")
    done = proc.run(
        ["git", "commit-tree", "-S", tree.out.strip(), "-m", "vsdd-doctor signing probe"],
        environ=environment, cwd=env.root,
    )
    _drop_scratch(scratch)
    if done.code == 0:
        return Line("sandbox.signing", "ok",
                    "git signs a commit (the probe object stayed out of the repository)")
    detail = (done.err or done.out).strip().splitlines()[-1] if (done.err or done.out) else ""
    return Line("sandbox.signing", "fail",
                f"the signed commit failed: {detail or f'exit {done.code}'}",
                fix="let the Bash tool reach the gpg home and its agent socket, or "
                    "switch the sandbox off: a factory run needs it off in 1.0")


def _drop_scratch(scratch: str) -> None:
    """The signing probe's whole scratch tree goes, by the exact path this
    call's ``mkdtemp`` printed (5.3, WR-doctor-9): ``rmtree`` so the object
    subdirectories go with it."""
    shutil.rmtree(scratch, ignore_errors=True)


def uv_cache(env) -> list:
    """Write access to what ``uv cache dir`` prints."""
    done = proc.run(["uv", "cache", "dir"], environ=env.environ,
                    timeout=proc.CHILD_TIMEOUT)
    if done.reason != "" or done.code != 0:
        return [Line("sandbox.uv-cache", "unmeasured", "uv did not name a cache directory")]
    target = (done.out or "").strip().splitlines()[0] if done.out.strip() else ""
    if not target:
        return [Line("sandbox.uv-cache", "unmeasured", "uv named no cache directory")]
    fault = proc.probe_write(target)
    return [_line("sandbox.uv-cache", fault, Path(target))]


def bytecode_cache(env) -> list:
    """Write access to ``$PYTHONPYCACHEPREFIX``'s parent (3.2)."""
    raw = str(env.environ.get("PYTHONPYCACHEPREFIX", "") or "")
    if not raw:
        return [Line("sandbox.bytecode-cache", "unmeasured",
                     "PYTHONPYCACHEPREFIX is not set, so no bytecode folder is named")]
    parent = Path(raw).expanduser().parent
    fault = proc.probe_write(parent)
    return [_line("sandbox.bytecode-cache", fault, parent)]


def git_remote(env) -> list:
    """The remote answers a listing: ``git ls-remote --heads`` of at most
    three names of ``git remote``; none is skipped."""
    from ..state.gitrun import GitError, git

    try:
        names = [one.strip() for one in
                 git(env.root, "remote").splitlines() if one.strip()]
    except (GitError, OSError) as exc:
        return [Line("sandbox.git-remote", "fail", f"git did not answer: {exc}")]
    if not names:
        return [Line("sandbox.git-remote", "skipped",
                     "the repository has no remote: no network is needed")]
    out = []
    for name in names[:3]:
        try:
            git(env.root, "ls-remote", "--heads", name, timeout=proc.CHILD_TIMEOUT)
        except (GitError, OSError) as exc:
            out.append(Line(
                "sandbox.git-remote", "fail", f"the remote {name} did not answer: {exc}",
                fix="reach the remote from the Bash tool: allow the network or switch "
                    "the sandbox off",
            ))
            continue
        out.append(Line("sandbox.git-remote", "ok", f"the remote {name} answers a listing"))
    return out


def host_api(env) -> list:
    """The host's api over the network (3.2): ``pr`` mode only, reading the
    status ``machine.host-tool`` already asked for."""
    from .table import delivery_mode

    mode = delivery_mode(env)
    if mode != "pr":
        return [Line("sandbox.host-api", "skipped",
                     f"delivery.mode is {mode or 'unset'}: the host's api is not needed")]
    from .checks_machine import tool_status

    status = tool_status(env)
    reason = str(status.get("reason", ""))
    name = str(status.get("tool", "the host tool"))
    if reason == "":
        return [Line("sandbox.host-api", "ok", f"{name} reaches the host's api")]
    if reason == "no_answer":
        return [Line("sandbox.host-api", "fail",
                     f"{name} did not answer inside the limit: the api is not reachable",
                     fix="allow network to the host's api address in the Bash sandbox "
                         "or switch it off: a factory run needs it off in 1.0")]
    how = {
        "tool_missing": "is not on PATH",
        "not_logged_in": "is not logged in",
    }.get(reason, "answered what could not be read")
    return [Line("sandbox.host-api", "unmeasured",
                 f"the api was not measured: {name} {how} ({reason})")]
