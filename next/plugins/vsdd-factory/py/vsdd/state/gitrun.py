"""The tool's one git subprocess helper (state-core.md 3.3).

Every git call the product makes runs on :func:`_run`, through
:func:`git` (text, stdout without its trailing newline) or
:func:`git_bytes` (raw bytes, plan D11); ``_run`` is the one home of the
subprocess call and of the three :class:`GitError` branches — a timeout
(code 124), a ``git`` that cannot run (127) and a non-zero exit. It sets
``LC_ALL=C`` so messages and paths never depend on the person's locale,
and ``GIT_TERMINAL_PROMPT=0`` so a credential prompt can never hang a
hook. The repository-locating ``GIT_*`` variables are stripped from the
inherited environment, so ``cwd`` decides the repository even under a hook
or script that exports ``GIT_DIR``; the caller's ``GIT_NAMESPACE`` and
``GIT_REPLACE_REF_BASE`` go with them, so a replacement base or a
namespace of the caller's shell moves no answer of the tool's git children
(ORCH-1104).
"""

from __future__ import annotations

import os
import signal
import subprocess

__all__ = []

#: The subcommands of git that reach the network (plan team-sync 3.1). Such
#: a call takes the network form: it can never wait for a person.
NETWORK_COMMANDS = ("ls-remote", "fetch", "push")

#: The settings and environment of the network form (topics/team-sync.md,
#: "Credentials"; finding WB-team-core-1, one home here): no askpass program
#: runs, no credential helper may interact, and ssh is told never to ask.
_NETWORK_ARGS = ("-c", "core.askPass=", "-c", "credential.interactive=false")
_NETWORK_ENV = {"GIT_ASKPASS": "", "SSH_ASKPASS_REQUIRE": "never"}

#: The four global pathspec settings that make git read a pathspec
#: literally, with the other three modes forced off (git reads ``0`` as
#: off): the one home of the four (finding ORCH-882), read as one object by
#: :mod:`vsdd.state.commits` for the state paths and by the flag scanner's
#: per-file patch call (finding fix-red-by-removal-C2-4 named the need).
#: A record or file name may hold ``[ ] * ?`` and a leading ``:``, and git
#: reads those as patterns and pathspec magic; literal mode beside a
#: person's inherited glob or icase setting makes git exit 128, so those
#: two are forced off, and noglob with them so that the four stand as one
#: set (git 2.43.0 tolerates noglob beside literal, measured). The call
#: takes them by ``env=`` — they are never written into this process's
#: ``os.environ``, where another thread of the same process would see them
#: while the call runs.
LITERAL_PATHSPECS = {
    "GIT_LITERAL_PATHSPECS": "1",
    "GIT_GLOB_PATHSPECS": "0",
    "GIT_NOGLOB_PATHSPECS": "0",
    "GIT_ICASE_PATHSPECS": "0",
}


def subcommand(args: tuple[str, ...]) -> str:
    """The first argument that is no option and no value of ``-c`` or
    ``-C``: the subcommand a ``git`` argv runs (plan team-sync 3.1)."""
    skip = False
    for arg in (str(a) for a in args):
        if skip:
            skip = False
            continue
        if arg in ("-c", "-C"):
            skip = True
            continue
        if arg.startswith("-"):
            continue
        return arg
    return ""


class GitError(Exception):
    """A git command failed (or timed out). ``returncode`` and ``stderr``."""

    def __init__(self, message: str, returncode: int, stderr: str):
        super().__init__(message)
        self.returncode = returncode
        self.stderr = stderr


#: Environment variables that tell git where its repository lives. They are
#: stripped, so ``git(cwd, ...)`` always addresses ``cwd``; a caller that
#: really wants one passes it in ``env`` and wins over the stripping. The
#: caller's ``GIT_NAMESPACE`` and ``GIT_REPLACE_REF_BASE`` are stripped
#: beside them (ORCH-1104, ruling (V2)(2) of 2026-12-07): a replacement
#: base or a namespace named by the caller's shell must not move what the
#: tool's git children read.
_REPO_LOCATING_KEYS = (
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_COMMON_DIR",
    "GIT_NAMESPACE",
    "GIT_REPLACE_REF_BASE",
)


def _environment(extra: dict | None = None) -> dict:
    """The git environment (WR-flags-core-11, one home): the stripped
    repository-locating variables, ``LC_ALL=C``, ``GIT_TERMINAL_PROMPT=0``;
    ``extra`` wins over them. :func:`git` and :func:`git_bytes` both run
    under it."""
    full = {key: value for key, value in os.environ.items() if key not in _REPO_LOCATING_KEYS}
    full["LC_ALL"] = "C"
    full["GIT_TERMINAL_PROMPT"] = "0"
    if extra:
        full.update(extra)
    return full


def _run(
    cwd,
    args: tuple[str, ...],
    *,
    text: bool,
    timeout: int,
    input: str | bytes | None,  # noqa: A002 - the subprocess spelling
    env: dict | None,
    check: bool,
):
    """The one subprocess call of this module, and the one home of all
    three :class:`GitError` branches (WR-flags-core-11): the argv, the
    environment of :func:`_environment`, the timeout (124), a ``git``
    that cannot run (127) and — under ``check`` — the non-zero exit, its
    ``.stderr`` decoded. Answers the completed run; the caller reads the
    stdout.

    A text call whose subcommand is in :data:`NETWORK_COMMANDS` takes the
    network form (plan team-sync 3.1): the two ``-c`` settings first, the
    askpass environment, standard input from ``/dev/null``, a session of
    its own, and at the limit the whole process group killed — a waiting
    askpass or credential helper would survive a kill of git alone."""
    full = _environment(env)
    if text and subcommand(args) in NETWORK_COMMANDS:
        return _run_network(cwd, args, timeout=timeout, env=full, check=check)
    try:
        proc = subprocess.run(
            ["git", *(str(a) for a in args)],
            cwd=str(cwd),
            capture_output=True,
            text=text,
            encoding="utf-8" if text else None,
            errors="surrogateescape" if text else None,
            input=input,
            timeout=timeout,
            env=full,
        )
    except subprocess.TimeoutExpired as exc:
        # TimeoutExpired carries raw bytes even under text=True.
        detail = exc.stderr or b""
        if isinstance(detail, str):
            detail = detail.encode("utf-8", "replace")
        rendered = detail.decode("utf-8", "replace").strip()
        raise GitError(
            f"git {' '.join(map(str, args))} timed out after {timeout} s: {rendered}",
            124,
            rendered,
        ) from exc
    except FileNotFoundError as exc:
        raise GitError(
            f"git is not available: {exc}", 127, f"git is not available: {exc}"
        ) from exc
    if check and proc.returncode != 0:
        stderr = proc.stderr
        if isinstance(stderr, bytes):
            stderr = stderr.decode("utf-8", "replace")
        raise GitError(
            f"git {' '.join(map(str, args))} exited {proc.returncode}: {stderr.strip()}",
            proc.returncode,
            stderr,
        )
    return proc


def _decode(raw: bytes | str) -> str:
    if isinstance(raw, str):
        return raw
    return raw.decode("utf-8", "surrogateescape")


def _run_network(cwd, args, *, timeout: int, env: dict, check: bool):
    """The network form of :func:`_run` (plan team-sync 3.1, fact 10): the
    two ``-c`` settings first, the askpass environment, standard input from
    ``/dev/null``, the call in a session of its own, and at the limit the
    whole process group killed — git alone killed left a waiting transport
    running (fact 10). A call that would have asked a person fails at
    once, with git's own line."""
    argv = ["git", *_NETWORK_ARGS, *(str(a) for a in args)]
    full = dict(env)
    full.update(_NETWORK_ENV)
    try:
        proc = subprocess.Popen(
            argv,
            cwd=str(cwd),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            stdin=subprocess.DEVNULL,
            start_new_session=True,
            env=full,
        )
    except FileNotFoundError as exc:
        raise GitError(
            f"git is not available: {exc}", 127, f"git is not available: {exc}"
        ) from exc
    try:
        out, err = proc.communicate(timeout=max(int(timeout), 1))
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)  # the session made pid the group
        except OSError:
            pass
        out, err = proc.communicate()
        rendered = _decode(err or b"").strip()
        raise GitError(
            f"git {' '.join(map(str, args))} timed out after {timeout} s: {rendered}",
            124,
            rendered,
        ) from None
    code = proc.returncode
    if check and code != 0:
        raise GitError(
            f"git {' '.join(map(str, args))} exited {code}: {_decode(err or b'').strip()}",
            code,
            _decode(err or b""),
        )
    return subprocess.CompletedProcess(argv, code, _decode(out or b""), _decode(err or b""))


def git(
    cwd,
    *args: str,
    check: bool = True,
    timeout: int = 60,
    input: str | None = None,  # noqa: A002 - the subprocess spelling
    env: dict | None = None,
) -> str:
    """Run ``git <args>`` in ``cwd``; stdout without its trailing newline.

    Raises :class:`GitError` with ``.returncode`` and ``.stderr`` on a non-zero
    exit when ``check``, on a timeout, and when ``git`` itself cannot run;
    all three branches are :func:`_run`'s.
    """
    proc = _run(cwd, args, text=True, timeout=timeout, input=input, env=env, check=check)
    out = proc.stdout
    return out[:-1] if out.endswith("\n") else out


def git_bytes(
    cwd,
    *args: str,
    timeout: int = 60,
    input: bytes | None = None,  # noqa: A002 - the subprocess spelling
    env: dict | None = None,
) -> bytes:
    """Run ``git <args>`` in ``cwd``; stdout as raw bytes, undecoded (plan
    D11, flags-core): a patch may hold bytes that are no UTF-8, which
    :func:`git`'s text decoding would lose. ``input`` feeds the command's
    standard input as raw bytes (finding WR-team-sync-C1-4: a merged
    result is hashed as the exact bytes, no text round trip). ``env`` is
    handed to :func:`_run` as :func:`git`'s is (finding ORCH-882: the
    scanner's four literal-pathspec settings ride it, never the process
    environment). The subprocess call and the three error branches are
    :func:`_run`'s, the environment :func:`_environment`'s; a non-zero
    exit always raises :class:`GitError`, its ``.stderr`` the decoded
    text."""
    proc = _run(cwd, args, text=False, timeout=timeout, input=input, env=env, check=True)
    return proc.stdout


def cat_file_batch(cwd) -> subprocess.Popen:
    """One ``git cat-file --batch`` child in ``cwd``, appended last (plan
    widen/wave-3/flags-plan.md 3.3; ``git()``, which team-sync rewrites,
    stands unchanged above): feed it an object id a line, and each answers
    ``<oid> <type> <size>\\n`` then ``size`` bytes then ``\\n``; an absent
    object answers ``<oid> missing\\n``. Raw streams both ways, no capture:
    the caller reads as the answers come. The environment is
    :func:`_environment`'s, so ``cwd`` decides the repository and no
    credential prompt can hang the child. The caller owns the child: it
    closes the pipes and waits."""
    try:
        return subprocess.Popen(  # noqa: S603 - the product's own git child
            ["git", "cat-file", "--batch"],
            cwd=str(cwd),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env=_environment(None),
        )
    except FileNotFoundError as exc:
        raise GitError(f"git is not available: {exc}", 127, f"git is not available: {exc}") from exc
