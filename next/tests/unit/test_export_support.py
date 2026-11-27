"""Helpers only, for the ``test_export_*`` files: the engine doubles and the
launcher environment (plan of ``export``, section 2, ``sup``).

``doubles(directory)`` writes one POSIX ``sh`` script per engine program —
``npx``, ``node``, ``excalidraw``, ``drawio``. Each appends its name and
arguments to ``$DOUBLE_LOG``, keeps what ``npx -y`` installed as marker files
in ``$DOUBLE_STATE``, and brings about, by ``$DOUBLE_MODE``, each engine row
of the plan's 5.1 and 5.2 tables: a clean render, a failure, a not-set-up
engine, a hang (with a second process of its own), or a growing file that
never settles. The target appears on the double's own.

``launcher_env(tmp)`` gives ``PATH=<private>:/usr/bin:/bin``, the private
directory holding the doubles and ``sh`` wrappers that ``exec`` the real
``uv`` and ``sys.executable`` (tried: ``bin/vsdd --version`` works so), and
a ``HOME`` that is not the project root.
"""

from __future__ import annotations

import os
import shlex
import shutil
import stat
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PLUGIN = REPO / "plugins" / "vsdd-factory"
VSDD = PLUGIN / "bin" / "vsdd"

_WHOLE_FILE_SH = r'''
write_whole() {
  case "$1" in
    *.pdf)
      printf '%%PDF-1.4\n1 0 obj\nendobj\ntrailer<<>>\n%%%%EOF\n' > "$1" ;;
    *.svg)
      printf '<svg xmlns="http://www.w3.org/2000/svg"></svg>\n' > "$1" ;;
    *.png)
      printf '\211PNG\r\n\032\n' > "$1"
      printf '\000\000\000\000IEND\256\102\140\202' >> "$1" ;;
  esac
}
'''

_NPX_SH = f'''#! /bin/sh
trap 'echo signalled >> "$DOUBLE_LOG"' TERM INT HUP
mkdir -p "${{DOUBLE_STATE:-/tmp}}"
echo "npx $*" >> "$DOUBLE_LOG"
case " $* " in
  *" -y "*)
    mkdir -p "${{DOUBLE_STATE:-/tmp}}"
    pkg=$(echo "$*" | sed -e 's/^npx //')
    : > "${{DOUBLE_STATE:-/tmp}}/installed" ;;
esac
{_WHOLE_FILE_SH}
out=""
prev=""
for a in "$@"; do
  if [ "$prev" = "-o" ]; then out="$a"; fi
  prev="$a"
done
if [ -z "$out" ]; then
  out=$(eval "echo \\${{$#}}")
fi
case "${{DOUBLE_MODE:-ok}}" in
  ok)
    write_whole "$out"
    exit 0 ;;
  exit_zero_partial)
    printf '%%PDF-1.4\nhalf a page' > "$out"
    exit 0 ;;
  exit_fail)
    echo "boom: the engine failed" >&2
    exit 3 ;;
  exit_fail_raw)
    printf '\\377\\376 boom: the engine failed' >&2
    exit 3 ;;
  not_setup)
    echo "Executable doesn't exist at /tmp/no-such-browser" >&2
    exit 1 ;;
  no_yes)
    echo "npx canceled due to missing packages and no YES option" >&2
    exit 1 ;;
  hang_whole)
    write_whole "$out"
    echo $$ > "${{DOUBLE_STATE:-/tmp}}/engine.pid"
    sleep 300 &
    echo $! > "${{DOUBLE_STATE:-/tmp}}/second.pid"
    sleep 300 ;;
  hang_bare)
    echo $$ > "${{DOUBLE_STATE:-/tmp}}/engine.pid"
    sleep 300 ;;
  term_ignorer)
    write_whole "$out"
    echo $$ > "${{DOUBLE_STATE:-/tmp}}/engine.pid"
    # The ignorer files its own pid only once its trap is set: a pid read
    # from second.pid is a member that already ignores TERM, so a test
    # driving a stop knows the member will outlive a plain SIGTERM
    # (WR-export-C2-3).
    sh -c 'trap "" TERM; echo $$ > "${{DOUBLE_STATE:-/tmp}}/second.pid"; exec sleep 300' &
    sleep 300 ;;
  stderr_tail)
    i=0
    while [ $i -lt 260 ]; do
      echo "filler line $i to push the tail of the standard error back" >&2
      i=$((i+1))
    done
    printf '%%PDF-1.4\nhalf a page' > "$out"
    exit 0 ;;
  late_not_setup)
    echo "Executable doesn't exist at /tmp/no-such-browser" >&2
    i=0
    while [ $i -lt 260 ]; do
      echo "filler line $i to push the set-up phrase up out of the tail" >&2
      i=$((i+1))
    done
    printf '%%PDF-1.4\nhalf a page' > "$out"
    exit 0 ;;
  grow)
    echo $$ > "${{DOUBLE_STATE:-/tmp}}/engine.pid"
    while :; do
      printf '%%PDF-1.4 more bytes' >> "$out"
      sleep 1
    done ;;
  savepage)
    out_dir=$(dirname $(eval "echo \\${{$#}}"))
    cp "$out_dir/page.html" "${{DOUBLE_STATE:-/tmp}}/page.html" 2>/dev/null
    write_whole "$out"
    exit 0 ;;
  *)
    write_whole "$out"
    exit 0 ;;
esac
'''

_NODE_SH = '''#! /bin/sh
echo "node $*" >> "$DOUBLE_LOG"
# The absolute path: this double runs with the PATH under test, which may
# name nothing but the double itself.
/bin/sleep "${DOUBLE_NODE_DELAY-0}"
echo "${DOUBLE_NODE_VERSION-v24.21.0}"
exit ${DOUBLE_NODE_EXIT-0}
'''

_PROGRAM_SH = '''#! /bin/sh
name=$(basename "$0")
trap 'echo signalled >> "$DOUBLE_LOG"' TERM INT HUP
mkdir -p "${{DOUBLE_STATE:-/tmp}}"
echo "$name $*" >> "$DOUBLE_LOG"
{_whole}
out=""
prev=""
for a in "$@"; do
  if [ "$prev" = "--out" ] || [ "$prev" = "--output" ]; then out="$a"; fi
  prev="$a"
done
case "${{DOUBLE_MODE:-ok}}" in
  ok) write_whole "$out"; exit 0 ;;
  exit_fail) echo "boom: the engine failed" >&2; exit 3 ;;
  hang_whole)
    write_whole "$out"
    echo $$ > "${{DOUBLE_STATE:-/tmp}}/engine.pid"
    sleep 300 ;;
  *) write_whole "$out"; exit 0 ;;
esac
'''


def doubles(directory: Path) -> Path:
    """Write the engine doubles into ``directory`` and return it."""
    directory.mkdir(parents=True, exist_ok=True)
    _script(directory / "npx", _NPX_SH)
    _script(directory / "node", _NODE_SH)
    for name in ("excalidraw", "drawio"):
        _script(directory / name, _PROGRAM_SH.format(_whole=_WHOLE_FILE_SH))
    return directory


def _script(path: Path, body: str) -> None:
    path.write_text(body, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def launcher_env(tmp: Path) -> dict:
    """The environment of a ``bin/vsdd`` run: the doubles and wrappers on
    ``PATH``, a private ``HOME``, everything else inherited."""
    tmp = Path(tmp)
    private = tmp / "priv"
    doubles(private)
    _script(private / "uv", f"#! /bin/sh\nexec {shlex.quote(_real_uv())} \"$@\"\n")
    for name in ("python3", "python"):
        _script(private / name, f"#! /bin/sh\nexec {shlex.quote(sys.executable)} \"$@\"\n")
    home = tmp / "home"
    home.mkdir(exist_ok=True)
    env = dict(os.environ)
    env["PATH"] = f"{private}:/usr/bin:/bin"
    env["HOME"] = str(home)
    env["DOUBLE_LOG"] = str(tmp / "double.log")
    env["DOUBLE_STATE"] = str(tmp / "state")
    env.setdefault("DOUBLE_MODE", "ok")
    return env


#: The usual homes of ``uv`` before the test process's ``PATH`` is asked.
UV_PLACES = ("/opt/homebrew/bin/uv", "/usr/local/bin/uv")


def _real_uv() -> str:
    """The real ``uv`` binary, resolved once. Never a bare name: a wrapper
    that ``exec uv`` from a ``PATH`` holding the wrapper execs itself for
    ever, so an unresolved ``uv`` is a loud failure, not a hang."""
    found = os.environ.get("VSDD_REAL_UV")
    if found:
        return found
    for candidate in UV_PLACES:
        if Path(candidate).exists():
            return candidate
    located = shutil.which("uv")
    if located is None:
        raise RuntimeError(
            "uv was not found for the launcher wrappers: not in "
            f"{', '.join(UV_PLACES)} and not on the test process's PATH. "
            "Set VSDD_REAL_UV to the uv binary."
        )
    return located


def read_double_log(env: dict) -> str:
    return Path(env["DOUBLE_LOG"]).read_text(encoding="utf-8") if Path(env["DOUBLE_LOG"]).is_file() else ""


def run_vsdd(root: Path, argv: list[str], env: dict, timeout: int = 120, cwd: Path | None = None):
    """One whole run of ``bin/vsdd`` with the doubles on ``PATH``; from
    ``cwd`` when given, else from ``root``."""
    import subprocess

    return subprocess.run(
        ["sh", str(VSDD), *argv],
        cwd=str(cwd or root),
        env=env,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
