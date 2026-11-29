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
or script that exports ``GIT_DIR``.
"""

from __future__ import annotations

import os
import subprocess

__all__ = []


class GitError(Exception):
    """A git command failed (or timed out). ``returncode`` and ``stderr``."""

    def __init__(self, message: str, returncode: int, stderr: str):
        super().__init__(message)
        self.returncode = returncode
        self.stderr = stderr


#: Environment variables that tell git where its repository lives. They are
#: stripped, so ``git(cwd, ...)`` always addresses ``cwd``; a caller that
#: really wants one passes it in ``env`` and wins over the stripping.
_REPO_LOCATING_KEYS = (
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_COMMON_DIR",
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
    stdout."""
    full = _environment(env)
    try:
        proc = subprocess.run(
            ["git", *(str(a) for a in args)],
            cwd=str(cwd),
            capture_output=True,
            text=text,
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


def git_bytes(cwd, *args: str, timeout: int = 60) -> bytes:
    """Run ``git <args>`` in ``cwd``; stdout as raw bytes, undecoded (plan
    D11, flags-core): a patch may hold bytes that are no UTF-8, which
    :func:`git`'s text decoding would lose. The subprocess call and the
    three error branches are :func:`_run`'s, the environment
    :func:`_environment`'s; a non-zero exit always raises
    :class:`GitError`, its ``.stderr`` the decoded text."""
    proc = _run(cwd, args, text=False, timeout=timeout, input=None, env=None, check=True)
    return proc.stdout
