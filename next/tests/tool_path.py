"""PATH helpers for tests that must find the real uv on any machine.

Hosted run 46810807935 (CI-2): eleven tests built their PATH from literal
system directories ('/usr/bin:/bin', sometimes with /usr/local/bin or
/opt/homebrew/bin added) and started the real launcher under it. On a
developer's Mac the launcher's own fallback list (find_uv in py/launch.sh)
answers at /opt/homebrew/bin; on GitHub's hosted runners setup-uv puts uv
under /opt/hostedtoolcache/uv/<version>/<arch>, which no fallback names, so
the launcher answered 'uv is not installed'. with_uv() appends one directory
of the test session's own whose single entry is a link named uv to the real
one, so `command -v uv` finds it wherever uv is installed, and adds nothing
else: a test that proves 'no gh on the PATH' or 'only system tools' keeps
proving it. Where uv is not installed the helper returns the base unchanged
and the tests that need uv skip as they do now.

with_tools() is the same idea for a PATH of named tools only (CI-6): one
directory holding a link apiece to the named tools of the ambient PATH, so a
half of a test that needs 'git, and what git starts' can run under a PATH
that cannot hold gh on any machine -- ubuntu ships gh in /usr/bin, macOS does
not, and a literal '/usr/bin:/bin' therefore disagrees between the legs.

For the author of a later test: one that starts the real launcher, bin/vsdd
or a copy of them, under a PATH it builds itself takes with_uv(<its base>);
a literal of system directories alone finds no uv on a hosted runner.
"""

from __future__ import annotations

import atexit
import functools
import os
import shutil
import subprocess
import tempfile

#: The system floor every literal in the suite spells: system directories only.
SYSTEM = "/usr/bin:/bin"

_dir_made: str | None = None


def _session_root() -> str:
    """A folder of this process's own under the system temp folder, made once
    a session with tempfile.mkdtemp, removed when the process ends, and never
    under the checkout."""
    global _dir_made
    if _dir_made is None:
        _dir_made = tempfile.mkdtemp(prefix="vsdd-tool-path-")
        atexit.register(shutil.rmtree, _dir_made, True)
    return _dir_made


def _link_all(directory: str, names: list[str]) -> None:
    for name in names:
        real = shutil.which(name)
        if real is None:
            raise RuntimeError(f"tool_path: {name!r} is not on the ambient PATH")
        os.symlink(os.path.realpath(real), os.path.join(directory, name))


def with_uv(base: str = SYSTEM) -> str:
    """``base``, then one directory this session owns that holds exactly one
    entry, a link named uv to the real one (the ambient PATH's uv). Adds
    nothing else to the PATH."""
    if shutil.which("uv") is None:
        return base
    directory = os.path.join(_session_root(), "uv-bin")
    os.makedirs(directory, exist_ok=True)
    link = os.path.join(directory, "uv")
    if not os.path.exists(link):
        _link_all(directory, ["uv"])
    return f"{base}{os.path.pathsep}{directory}" if base else directory


def with_tools(tools: list[str]) -> str:
    """One directory of the session's own, a sub-folder of the session's
    folder beside the uv link's, holding a link apiece to each named tool of
    the ambient PATH."""
    directory = tempfile.mkdtemp(prefix="vsdd-tools-", dir=_session_root())
    _link_all(directory, list(tools))
    return directory


@functools.lru_cache(maxsize=1)
def interpreter_env() -> dict[str, str]:
    """The environment entries a child needs to find uv's interpreters:
    ``UV_PYTHON_INSTALL_DIR``, as ``uv python dir`` prints it under the
    ambient environment. This is not a PATH entry: a test's scratch ``HOME``
    hides the folder, and a hosted runner's setup-uv keeps it where only
    that variable names it, so a PATH of ``with_uv()`` alone left the
    launcher's ``--python '>=3.11'`` with nothing to run (run 46950733850,
    the macOS legs' 'No interpreter found for Python >=3.11'). Layer the
    answer over the environment a child starts under, as ``run_shim`` does
    in tests/unit/test_doctor_shim.py and the selftest's test does in
    tests/hooks/test_hook_core_prompt.py. An empty mapping where uv is
    absent or the command fails: the child then searches as it would
    without this helper. The answer is cached for the session, as the uv
    link's directory is."""
    if shutil.which("uv") is None:
        return {}
    try:
        done = subprocess.run(["uv", "python", "dir"], capture_output=True,
                              text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return {}
    folder = done.stdout.strip() if done.returncode == 0 else ""
    return {"UV_PYTHON_INSTALL_DIR": folder} if folder else {}
