"""Test support for ``vsdd doctor`` (plan doctor.md 2, 7).

``doctor`` runs the command in process through the real dispatcher and
answers ``(code, out, err)``; the environment is the caller's: ``HOME``,
``PATH``, ``CLAUDE_CONFIG_DIR`` all under the test's temporary folder, so
nothing here reads, prints or writes the person's real configuration.

``standins`` builds a ``PATH`` directory of little ``sh`` executables; a row
script printed to stdout when run. ``invocation`` builds the dispatcher's
real :class:`~vsdd.cli.dispatch.Invocation` for row-level tests.
"""

from __future__ import annotations

import functools
import io
import os
import shutil
import stat
import subprocess
import textwrap
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory"
BIN_VSDD = PLUGIN / "bin" / "vsdd"


@functools.lru_cache(maxsize=1)
def uv_bin_dir() -> str:
    """The real uv's directory, so a whole-run test's launcher (and its
    selftest) runs the real tool while a row stand-in can shadow it only
    inside a row-level test's own PATH."""
    found = shutil.which("uv")
    return os.path.dirname(found) if found else ""


@functools.lru_cache(maxsize=1)
def uv_python_dir() -> str:
    """Where the real uv keeps its interpreters: a test's ``HOME`` hides them,
    and the launcher's ``uv run`` must still find one at the floor."""
    try:
        done = subprocess.run(["uv", "python", "dir"], capture_output=True, text=True,
                              timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return done.stdout.strip() if done.returncode == 0 else ""


def make_home(tmp_path) -> Path:
    """A private HOME with a private CLAUDE_CONFIG_DIR beneath it."""
    home = tmp_path / "home"
    (home / ".claude").mkdir(parents=True, exist_ok=True)
    (home / ".local" / "bin").mkdir(parents=True, exist_ok=True)
    return home


def base_environ(home, extra: dict | None = None, *, path: str | None = None) -> dict:
    """The environment every doctor test runs under: the test's ``HOME``, a
    ``PATH`` that names the stand-in tools first and the system's ``/usr/bin``
    and ``/bin`` after — never the Homebrew cellar, so a tool the test did
    not stand in is simply missing."""
    environment = {
        "HOME": str(home),
        "CLAUDE_CONFIG_DIR": str(Path(home) / ".claude"),
        "XDG_CACHE_HOME": str(Path(home) / ".cache"),
        "PATH": path or str(Path(home) / "standins") + os.pathsep
        + uv_bin_dir() + os.pathsep + "/usr/bin:/bin",
        "PYTHONDONTWRITEBYTECODE": "1",
        # the launcher's `uv run --python '>=3.11'` must find an interpreter
        # even though the test's HOME hides the real one
        "UV_PYTHON_INSTALL_DIR": uv_python_dir(),
        "UV_CACHE_DIR": str(Path(home) / ".cache" / "uv"),
    }
    environment.update(extra or {})
    return environment


def standins(directory, **scripts) -> str:
    """Executable ``sh`` stand-ins on a ``PATH``: ``standins(d, uv="echo uv 1.2")``
    makes ``uv`` print ``uv 1.2``. A script may span lines."""
    standin_dir = Path(directory) / "standins"
    standin_dir.mkdir(parents=True, exist_ok=True)
    for name, body in scripts.items():
        path = standin_dir / name
        path.write_text(textwrap.dedent(body).rstrip() + "\n", encoding="utf-8")
        path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return str(standin_dir)


def invocation(root, *, home, environ=None, tty=False, caller_key=None, argv=()):
    """The dispatcher's real ``Invocation`` for row-level tests: its
    ``config`` and ``condition`` behave exactly as a run's."""
    from vsdd.cli.dispatch import Invocation

    start = Path(root) if root is not None else Path(home)
    return Invocation(
        words=("doctor",),
        argv=tuple(str(one) for one in argv) or ("doctor",),
        start=start,
        root=Path(root) if root is not None else None,
        json=False,
        wait=None,
        caller_key=caller_key,
        stdin_tty=tty,
        plugin_root=PLUGIN,
        environ=base_environ(home, environ),
    )


def doctor(root, *args, home=None, environ=None, tty=False, caller_key=None) \
        -> tuple[int, str, str]:
    """One in-process run of ``vsdd <args>`` through the real dispatcher.
    Outside a project the call stands where the test's ``HOME`` is, so no
    run reads the working tree's own ``.claude`` by accident."""
    from vsdd.cli import dispatch

    out, err = io.StringIO(), io.StringIO()
    environment = base_environ(home, environ)
    if caller_key is not None:
        environment["VSDD_CALLER"] = caller_key
    else:
        environment.pop("VSDD_CALLER", None)
    code = dispatch.main(
        [str(one) for one in args],
        cwd=str(home) if root is None else str(root),
        environ=environment,
        stdout=out,
        stderr=err,
        stdin_tty=tty,
    )
    return code, out.getvalue(), err.getvalue()


def doctor_binary(root, *args, home=None, environ=None) -> tuple[int, str, str]:
    """The same run by the plugin's real ``bin/vsdd``, a real process."""
    import subprocess

    environment = base_environ(home, environ)
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    done = subprocess.run(
        [str(BIN_VSDD), *[str(one) for one in args]],
        cwd=None if root is None else str(root),
        env=environment,
        capture_output=True,
        text=True,
        timeout=300,
    )
    return done.returncode, done.stdout, done.stderr


def env_of(root, *, home, environ=None, tty=False, caller_key=None):
    """The real ``table.Env`` of one imaginary invocation, for row tests."""
    from vsdd.doctor import table

    return table.environment(invocation(root, home=home, environ=environ, tty=tty,
                                        caller_key=caller_key))


def write_settings(path: Path, document: dict) -> None:
    """One settings file as JSON."""
    import json

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=1), encoding="utf-8")


def statuses_of(built: dict, ident: str) -> list:
    """The statuses of every check line with the id or the ``<id>.`` head."""
    return [one["status"] for one in built["checks"]
            if one["id"] == ident or one["id"].startswith(ident + ".")]


def summary_of(built: dict, ident: str) -> str:
    for one in built["checks"]:
        if one["id"] == ident:
            return one["summary"]
    raise AssertionError(f"no check line {ident!r}: "
                         f"{[one['id'] for one in built['checks']]}")


def find_line(built: dict, head: str) -> dict:
    """The first check line whose id begins with ``head``."""
    for one in built["checks"]:
        if one["id"] == head or one["id"].startswith(head + "."):
            return one
    raise AssertionError(f"no check line starting {head!r}")


def sh_standin_body(lines: str) -> str:
    """A stand-in body from lines, ensuring it is sh-runnable."""
    return "#!/bin/sh\n" + lines


# --------------------------------------------------------- fixture table rows ---
# The rows tt:loop's fixture table points at; each is real importable code,
# which is the contract the table's run pointer promises. Every row answers
# the id its check carries (or a sub-id of it), as the grammar demands.

def row_ok(env) -> tuple:
    from vsdd.doctor.table import Line

    return (Line("machine.okline", "ok", "the fixture row answers"),)


def row_first(env) -> tuple:
    from vsdd.doctor.table import Line

    return (Line("machine.first", "ok", "the machine row ran"),)


def row_line(env) -> tuple:
    from vsdd.doctor.table import Line

    return (Line("machine.fine", "ok", "fine"),)


def row_crashes(env) -> tuple:
    raise RuntimeError("the row is having a bad day")


def row_bad_status(env) -> tuple:
    from vsdd.doctor.table import Line

    return (Line("machine.bad", "perfect", ""),)


def row_bad_id(env) -> tuple:
    from vsdd.doctor.table import Line

    return (Line("machine.Not A Valid Tail", "ok", ""),)


def row_two(env) -> tuple:
    from vsdd.doctor.table import Line

    return (Line("project.second.one", "ok", ""),
            Line("project.second.two", "ok", ""))
