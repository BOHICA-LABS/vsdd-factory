"""Builders for the ``observe`` unit's tests (plan 7.2, support). No tests.

The template environment: a child's ``PATH`` exactly :func:`tool_dir`,
``HOME`` under the test's temporary directory, no ``VSDD_EVENTS_DIR`` — in
the child's mapping and, for in-process runs, in the test process too.
No test starts Docker and none sleeps; the docker double is a POSIX ``sh``
script, so the ``obs`` rows run everywhere this suite does.
"""

from __future__ import annotations

import json
import os
import shutil
import stat
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from vsdd.events import EventLog

REAL_UV = shutil.which("uv")


def make_environ(tmp_path: Path, tool: Path | None = None, **over: str) -> dict:
    """The template environment: the process's own, minus
    ``VSDD_EVENTS_DIR``, with ``HOME`` under ``tmp_path`` and ``PATH``
    exactly the tool directory."""
    env = {key: value for key, value in os.environ.items() if key != "VSDD_EVENTS_DIR"}
    env["HOME"] = str(tmp_path)
    if tool is not None:
        env["PATH"] = str(tool)
    env.pop("VSDD_CALLER", None)
    env.update(over)
    return env


def apply_environ(monkeypatch, env: dict) -> None:
    """Put the template mapping into the test process too, for the readers
    that consult ``os.environ`` directly."""
    for key in list(os.environ):
        if key == "VSDD_EVENTS_DIR":
            monkeypatch.delenv(key, raising=False)
        elif key not in env:
            monkeypatch.delenv(key, raising=False)
    for key, value in env.items():
        monkeypatch.setenv(key, value)


def write_event(directory, day, type_: str, severity: str = "info", **fields) -> dict:
    """Append one event line built by the real ``EventLog.build``, its ``ts``
    set to ``day`` — a :class:`~datetime.date` (midnight UTC) or an ISO
    stamp string whose date part names the file."""
    directory = Path(directory)
    if isinstance(day, date):
        stamp = f"{day.isoformat()}T00:00:00.000Z"
        day_name = day.isoformat()
    else:
        stamp = day if "T" in str(day) else f"{day}T00:00:00.000Z"
        day_name = str(day)[:10]
    session_id = fields.pop("session_id", "s1")
    if session_id is None:
        # The launcher's shape: a line the writer in Python cannot build
        # (it demands a session id), the schema admits (D2).
        event = {
            "v": 1,
            "ts": stamp,
            "type": type_,
            "severity": severity,
            "session_id": None,
        }
        event.update(fields)
    else:
        log = EventLog(directory, session_id)
        event = log.build(type_, severity, **fields)
        event["ts"] = stamp
    line = json.dumps(event, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / f"{day_name}.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(line + "\n")
    return event


def write_non_json_line(directory, day, text: str) -> None:
    """A line that is not JSON at all: the reader drops it, uncounted."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / f"{day}.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(text + "\n")


_TOOL_WRAPPERS = ("uv", "python3", "sh", "dirname", "cat")


def tool_dir(tmp: Path, docker: bool = True) -> Path:
    """A child's whole ``PATH``: ``sh`` wrappers that ``exec`` the real
    ``uv``, this interpreter (as ``python3``), ``sh``, ``dirname`` and
    ``cat`` — with the docker double when asked. No system directory: Ubuntu
    has ``/usr/bin/docker``, and its ``/bin`` is ``/usr/bin``."""
    bin_dir = Path(tmp) / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    targets = {"uv": REAL_UV, "python3": sys.executable}
    for name in ("sh", "dirname", "cat"):
        found = shutil.which(name)
        targets[name] = found
    for name, target in targets.items():
        wrapper = bin_dir / name
        wrapper.write_text(
            "#!/bin/sh\n" + f'exec {json.dumps(str(target))} "$@"\n', encoding="utf-8"
        )
        wrapper.chmod(wrapper.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    if docker:
        docker_double(tmp)
    return bin_dir


def docker_double(tmp: Path) -> Path:
    """The docker double (plan 2): a POSIX ``sh`` script that logs its
    arguments to ``$DOUBLE_LOG``, prints ``$DOUBLE_LS`` for ``compose ls``
    and ``$DOUBLE_PS`` for ``ps -q``, exits ``$DOUBLE_EXIT`` (0 for
    ``compose version``) — or ``$DOUBLE_UP_EXIT``, ``$DOUBLE_DOWN_EXIT``,
    ``$DOUBLE_LOGS_EXIT`` for that subcommand alone; on ``up`` it rewrites
    ``$DOUBLE_LS`` to a project ``observability`` carrying the ``-f`` values
    as ``ConfigFiles``, on ``down`` to ``[]``."""
    bin_dir = Path(tmp) / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    script = bin_dir / "docker"
    script.write_text(
        """#!/bin/sh
# the docker double: logged argv, canned output, no daemon
: "${DOUBLE_LOG:?DOUBLE_LOG must name the argv log}"
printf '%s\n' "$*" >> "$DOUBLE_LOG"
# the subcommand follows the compose preamble (docker compose -p P -f F ...);
# walk past the options and their values, then take the first bare word.
sub=""
rest=""
files=""
prev=""
state=0
for word in "$@"; do
  if [ "$state" = 2 ]; then rest="$rest $word"; continue; fi
  case "$prev" in
    -f)
      prev=""
      if [ -n "$files" ]; then files="$files,$word"; else files="$word"; fi
      continue ;;
  esac
  case "$word" in
    docker|compose|-p|observability) continue ;;
    -f) prev="-f" ;;
    *) state=2; sub="$word" ;;
  esac
done
rest=${rest# }
case "$sub" in
  version) exit ${DOUBLE_VEXIT:-0} ;;
  ls)
    [ -f "${DOUBLE_LS-}" ] && cat "$DOUBLE_LS" || printf '[]'
    exit ${DOUBLE_EXIT:-0} ;;
  ps)
    case " $rest " in *" -q "*)
      [ -f "${DOUBLE_PS-}" ] && cat "$DOUBLE_PS" || : ;;
    esac
    exit ${DOUBLE_EXIT:-0} ;;
  up)
    echo "starting the observability stack"
    printf '[{"Name":"observability","Status":"running","ConfigFiles":"%s"}]' "$files" \
      > "${DOUBLE_LS:-/dev/null}"
    exit ${DOUBLE_UP_EXIT:-${DOUBLE_EXIT:-0}} ;;
  down)
    printf '[]' > "${DOUBLE_LS:-/dev/null}"
    exit ${DOUBLE_DOWN_EXIT:-${DOUBLE_EXIT:-0}} ;;
  logs)
    exit ${DOUBLE_LOGS_EXIT:-${DOUBLE_EXIT:-0}} ;;
  *) exit ${DOUBLE_EXIT:-0} ;;
esac
""",
        encoding="utf-8",
      )
    script.chmod(script.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return bin_dir


def double_log(tmp: Path) -> Path:
    """The argv log the double appends to, one invocation a line."""
    path = Path(tmp) / "double.log"
    if not path.exists():
        path.write_text("", encoding="utf-8")
    return path


def double_argv(log_path: Path) -> list[list[str]]:
    """Every invocation the double recorded, as argv lists."""
    out = []
    for line in Path(log_path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            out.append(shlex_split(line))
    return out


def shlex_split(line: str) -> list[str]:
    import shlex

    return shlex.split(line)


def days_ending(today: date, count: int) -> list[date]:
    """The ``count`` UTC dates ending at ``today``."""
    return [today - timedelta(days=count - 1 - index) for index in range(count)]


def utc_today() -> date:
    return datetime.now(timezone.utc).date()
