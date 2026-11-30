"""Test support of the jobs-rest unit: a project, a stub ``curl``, the product.

``project`` builds a scratch repository with the real ``vsdd init``
(``tests.unit._repo``), adds the integration worktree ``env start`` runs a
non-story subject in, and sets ``commands.run``. ``stub_curl`` writes an
executable POSIX ``curl`` that answers by file (mode ``upfile``), never
(``never``), always (``always``) or by hanging (``hang``), recording every
call in ``calls.txt``. ``listen_run`` is the run command of a product that
answers the stub: it writes ``up-$VSDD_PORT`` and sleeps.
"""

from __future__ import annotations

import os
import shlex
import stat
from pathlib import Path

from tests.unit._repo import make_project as _make_project
from tests.unit._repo import set_keys

_LISTEN_RUN = "echo $$ >> started.txt; : > {directory}/up-$VSDD_PORT; exec sleep 60"


def listen_run(directory: object) -> str:
    """The run command of a product a stubbed readiness look answers: the
    port's file is the event the watch waits for, so no test shortens a timer
    an event must beat. ``directory`` is spliced in quoted here, so no call
    site can hand the template a raw path (WR-jobs-rest-6): a temporary path
    with a space stays one word of shell.
    """
    return _LISTEN_RUN.format(directory=quoted(directory))

_STUB_MODES = {
    "upfile": (
        "echo \"$@\" >> {directory}/calls.txt\n"
        "port=$(printf '%s\\n' \"$@\" | tail -n 1 | sed \"s|http://127.0.0.1:||; s|/.*||\")\n"
        "if [ -f {directory}/up-$port ]; then exit 0; fi\n"
        "exit 7\n"
    ),
    "never": "echo \"$@\" >> {directory}/calls.txt\nexit 7\n",
    "always": "echo \"$@\" >> {directory}/calls.txt\nexit 0\n",
    "hang": "echo \"$@\" >> {directory}/calls.txt\nsleep 30\n",
}


def quoted(path: object) -> str:
    """A path as one word of POSIX shell text, for the templates above."""
    return shlex.quote(str(path))


def project(tmp_path: Path, run: str | None) -> Path:
    """A real project with the integration worktree and ``commands.run`` set."""
    root = _make_project(tmp_path)
    if run is not None:
        set_keys(root, "commands", run=run)
    (root / ".worktrees" / "_integration").mkdir(parents=True, exist_ok=True)
    return root


def stub_curl(directory: Path, mode: str) -> Path:
    """Write the stub ``curl`` of ``mode`` into ``directory``; its path.

    The caller puts the directory first on ``PATH`` (the look the product
    code runs reads ``os.environ``). ``upfile`` answers 0 exactly when
    ``<directory>/up-<port>`` exists, with the port taken from the URL, the
    command's last argument; every mode appends one line to ``calls.txt``.
    The directory is spliced in quoted, so a temporary path with a space
    stays one word of shell (WR-jobs-rest-6).
    """
    if mode not in _STUB_MODES:
        raise ValueError(f"no such stub mode: {mode}")
    directory.mkdir(parents=True, exist_ok=True)
    body = _STUB_MODES[mode].format(directory=quoted(directory))
    stub = directory / "curl"
    stub.write_text("#!/bin/sh\n" + body, encoding="utf-8")
    stub.chmod(stub.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return stub


def put_on_path(monkeypatch, directory: Path) -> None:
    """Put ``directory`` first on the test process's ``PATH``."""
    parts = [str(directory)] + (
        os.environ.get("PATH", "").split(os.pathsep) if os.environ.get("PATH") else []
    )
    monkeypatch.setenv("PATH", os.pathsep.join(parts))


def caller(session: str, agent: str) -> dict:
    """The caller mapping an agent's marked call carries."""
    return {"session_id": session, "agent_id": agent, "agent_type": "clerk", "cwd": "/"}


def wait_until(action, timeout: float = 10.0, tick: float = 0.05) -> None:
    """Poll ``action`` until it returns true; ``AssertionError`` at the timeout."""
    import time

    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if action():
            return
        time.sleep(tick)
    raise AssertionError("the awaited state never arrived")
