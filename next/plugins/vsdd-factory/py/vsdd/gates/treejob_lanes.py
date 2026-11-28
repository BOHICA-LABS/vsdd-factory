"""The lane runner of the wave gate's check table (plan gate-wave.md 3.3, D3).

One process runs every lane at once so commands in different trees overlap
while one tree's commands keep their table order. It is started by
``run_checks`` as one ``ctx.run``::

    <sys.executable> -I -B treejob_lanes.py <plan.json>

with ``plan`` ``{"lanes": [[{name, shell, cwd, output}, ...], ...],
"result": <path>}``; lane one holds every shared-tree command. Each command
runs through ``/bin/sh -c`` in turn inside its lane, its output truncated and
written to ``output``. The result ``{name: {code, seconds, start, end}}`` is
written by rename to the result path; ``start``/``end`` are
``time.monotonic()`` seconds, the same clock for every lane of the process.
A command that could not even start records ``code: -1``.

The script imports nothing of vsdd. It is a child of one ``ctx.run``, whose
session puts it in its own process group, so a kill of that group takes the
lanes and every command they started (F3).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path


def _run_command(entry: dict, timings: dict) -> None:
    """One command of one lane, in turn; its timing lands in ``timings``."""
    name = str(entry.get("name", ""))
    output = Path(entry["output"]) if entry.get("output") else None
    if output is not None:
        try:
            output.parent.mkdir(parents=True, exist_ok=True)
            with open(output, "wb"):
                pass  # truncated first, like ctx.run
        except OSError:
            pass
    started = time.monotonic()
    code = 0
    try:
        done = subprocess.run(
            ["/bin/sh", "-c", str(entry.get("shell", ""))],
            cwd=str(entry.get("cwd") or "."),
            stdin=subprocess.DEVNULL,
            stdout=open(output, "ab") if output is not None else subprocess.DEVNULL,
            stderr=subprocess.STDOUT,
        )
        code = done.returncode
    except OSError:
        code = -1  # the command did not run
    finally:
        if output is not None:
            try:
                open(output, "ab").close()
            except OSError:
                pass
    timings[name] = {
        "code": int(code),
        "seconds": round(time.monotonic() - started, 3),
        "start": started,
        "end": time.monotonic(),
    }


def _lane(entries: list, timings: dict) -> None:
    for entry in entries:
        _run_command(entry, timings)


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print("usage: treejob_lanes.py <plan.json>", file=sys.stderr)
        return 2
    plan = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    timings: dict = {}
    threads = []
    for lane in plan.get("lanes", []):
        thread = threading.Thread(target=_lane, args=(lane, timings))
        thread.start()
        threads.append(thread)
    for thread in threads:
        thread.join()
    text = json.dumps(timings, sort_keys=True).encode("utf-8")
    result = Path(plan["result"])
    result.parent.mkdir(parents=True, exist_ok=True)
    handle, tmp = tempfile.mkstemp(dir=result.parent, prefix=".lanes.")
    with os.fdopen(handle, "wb") as sink:
        sink.write(text)
    os.replace(tmp, result)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
