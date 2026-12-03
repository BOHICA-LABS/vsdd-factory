"""The shell world of a session the driver starts (ORCH-108, plan
e2e-story.md 3.5): the means that lead the name ``gh`` to the run's test
double whatever a login shell's start files put first, and the empty `gh`
configuration that leaves a reached gh without credentials.

The fault this repairs: a session of the leg `pr` reached the person's own
signed-in `gh` through its Bash tool, whose commands run in a login shell,
and a login shell's start files put Homebrew's bin before every entry the
session brought -- so the double, second on the starting `PATH`, lost. The
means below were measured on 2026-12-02 (zsh 5.9, /bin/bash 3.2.57,
Homebrew's bash) with a stand-in that only logs, and never started:

- (W)  the run's own ``bin/vsdd``, first on the session `PATH`, puts the
  double's folder first on the `PATH` and execs the plugin's own launcher.
  The product's child lookup finds the double whatever the shell, because
  no start file adds another ``vsdd`` and the run's is first among the
  entries the session brought.
- (Z1) ``ZDOTDIR`` names the run's ``shell/zdot``; its four start files
  each source the person's file of the same name first, then put the
  double's folder first on ``path`` -- the person's setup survives, and
  the double leads in every zsh mode, ``-lc``, ``-lic``, ``-ic`` and
  ``-c``.
- (B2) ``BASH_ENV`` names the run's ``shell/bashenv``, which sources the
  caller's ``BASH_ENV`` first and puts the double's folder first. A bash
  that is not interactive reads it (``-lc``, ``-c``); an interactive bash
  does not.
- (B1) two exported-function variables name the double's ``gh`` for an
  interactive bash: ``BASH_FUNC_gh%%`` (bash 4.3 and later) and
  ``__BASH_FUNC<gh>()`` (Apple's 3.2.57, whose Shellshock patch wraps the
  function name between ``__BASH_FUNC<`` and ``>()``).

The limit, held by the spec page in plain words: in an INTERACTIVE bash
the ``PATH`` itself is not mended, so a child process of another program,
which looks ``gh`` up itself, finds there what the start files put first;
that program then has no credentials, for every session's environment
gives ``gh`` an empty configuration folder (``GH_CONFIG_DIR`` under the
run directory) and none of the four token variables -- a real ``gh``, were
one ever reached, answers that nobody is logged in.

Nothing here teaches the product anything of a double: the files are the
run's own, written beside the run's plugin copy, and no product file
changes; the hooks start the launcher by its own path under
``CLAUDE_PLUGIN_ROOT``, as before. Every path written into a shell file is
quoted for that shell: a run directory may hold a space (WR-e2e-story-1).
"""

from __future__ import annotations

import os
import shlex
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]

#: The gh test double every session is led to (plan delivery-pr.md 3.6).
DOUBLE_DIR = NEXT / "tests" / "doubles" / "gh"

#: The four variables that hand a real ``gh`` the person's credentials. The
#: session keeps none of them; the names, never a value, are recorded in the
#: attempt's ``command.json`` (ORCH-108 part 1).
GH_VARIABLES = ("GH_TOKEN", "GITHUB_TOKEN", "GH_ENTERPRISE_TOKEN",
                "GITHUB_ENTERPRISE_TOKEN")

#: The empty configuration folder under the run directory that
#: ``GH_CONFIG_DIR`` names: a ``gh`` that reads it holds no account.
CONFIG_DIRNAME = "gh-config"

#: The zsh start files the run's ``ZDOTDIR`` folder holds. Each sources the
#: caller's file of the same name first, then puts the double's folder first.
ZSH_START_FILES = (".zshenv", ".zprofile", ".zshrc", ".zlogin")

#: The file of the run's shell world an interactive bash reads on its own
#: (`BASH_ENV`); the launcher beside it is (W).
BASH_ENV_FILE = "bashenv"


def prepare(run_dir: Path, plugin: Path, env: dict) -> dict:
    """Write the run's shell world and return the variables it stands for.

    ``env`` is the session environment assembled so far: the ``PATH`` it
    carries trails the built order, and the caller-held ``ZDOTDIR``,
    ``BASH_ENV`` and ``HOME`` of ``os.environ`` name what the run's own
    start files source first -- a person who keeps their zsh files in
    another folder keeps their setup. The double's folder goes to EVERY
    session, the remotely run legs' and the local ones' alike: in a leg
    that runs against nothing, ``GH_DOUBLE_STATE`` stays unset and the
    double refuses with its own sentence -- a session that types ``gh``
    reaches nothing (ORCH-108 part 2).
    """
    run_dir = Path(run_dir)
    shell = run_dir / "shell"
    bin_dir = shell / "bin"
    zdir = shell / "zdot"
    bin_dir.mkdir(parents=True, exist_ok=True)
    zdir.mkdir(parents=True, exist_ok=True)
    (run_dir / CONFIG_DIRNAME).mkdir(parents=True, exist_ok=True)

    _write_launcher(bin_dir / "vsdd", Path(plugin))
    _write_zsh_files(zdir)
    _write_bashenv(shell / BASH_ENV_FILE)
    return {
        # (1): an empty configuration, and no token variable ever reaches
        # the session -- the removal of the four names happens in
        # `_environment`, after every later row is in place.
        "GH_CONFIG_DIR": str(run_dir / CONFIG_DIRNAME),
        # (W, Z1, B2, B1): the built order of the PATH, and the three means
        # that mend what a shell's start files reorder.
        "PATH": os.pathsep.join([
            str(bin_dir), str(DOUBLE_DIR), str(Path(plugin) / "bin"),
            env.get("PATH") or os.defpath,
        ]),
        "ZDOTDIR": str(zdir),
        "BASH_ENV": str(shell / BASH_ENV_FILE),
        "BASH_FUNC_gh%%": _function_value(),
        "__BASH_FUNC<gh>()": _function_value(),
    }


def _write_launcher(path: Path, plugin: Path) -> None:
    """(W) the run's own ``vsdd``: the double's folder first on the ``PATH``,
    then the plugin's own launcher -- the product's child lookup. Quoted, for
    a run directory that holds a space."""
    text = (
        "#!/bin/sh\n"
        "# The run's own launcher (ORCH-108): the gh test double first on the\n"
        "# PATH, then the plugin's own launcher; the plugin learns nothing.\n"
        f"PATH={shlex.quote(str(DOUBLE_DIR))}:\"$PATH\"\n"
        "export PATH\n"
        "exec " + shlex.quote(str(plugin / "bin" / "vsdd")) + " \"$@\"\n"
    )
    path.write_text(text, encoding="utf-8")
    path.chmod(0o755)


def _write_zsh_files(zdir: Path) -> None:
    """(Z1) the four zsh start files of the run's ``ZDOTDIR``: the person's
    own file of the same name sourced first (the caller's ``ZDOTDIR`` when
    one is held, else the home), then the double's folder first on ``path``.
    Whichever of the four a zsh mode reads last, the double leads after it.
    ``.zlogin`` -- a login zsh's last start file -- is written beside the
    others, its own call: the breaks table takes the path line out of it
    alone."""
    source_dir = os.environ.get("ZDOTDIR") or os.environ.get("HOME", "")
    for name in ZSH_START_FILES[:-1]:
        _write_zsh_file(zdir / name, name, source_dir)
    _write_zsh_file(zdir / ".zlogin", ".zlogin", source_dir)


def _write_zsh_file(path: Path, name: str, source_dir: str, *,
                    with_path: bool = True) -> None:
    own = shlex.quote(str(Path(source_dir) / name)) if source_dir else ""
    lines = [f"[ -r {own} ] && . {own}"] if own else []
    if with_path:
        double = shlex.quote(str(DOUBLE_DIR))
        lines.append(f"path=({double} ${{path:#{double}}})")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _write_bashenv(path: Path) -> None:
    """(B2) the file ``BASH_ENV`` names: the caller's own sourced first, then
    the double's folder first on the ``PATH`` -- read by a bash that is not
    interactive, after the profile."""
    caller = os.environ.get("BASH_ENV", "")
    lines = []
    if caller:
        quoted = shlex.quote(caller)
        lines.append(f"[ -r {quoted} ] && . {quoted}")
    double = shlex.quote(str(DOUBLE_DIR))
    lines.append(f"PATH={double}:\"$PATH\"")
    lines.append("export PATH")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _function_value() -> str:
    """(B1) the exported function's value, in the shape a bash writes it: the
    typed name ``gh`` reaches the double's program."""
    return f'() {{  {shlex.quote(str(DOUBLE_DIR / "gh"))} "$@"\n}}'
