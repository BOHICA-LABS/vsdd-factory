#!/usr/bin/env python3
"""The detached notify worker (D12): runs one command, bounded at 60
seconds, and logs the event. A script, not a frame: the frame loader skips
it.

    python -B notify_worker.py "<notify.command>"

The ``VSDD_DECISION_*`` variables arrive in the environment, never in the
command text. The command runs under ``/bin/sh -c``; a failure, a timeout
or a missing events directory is the ``notify.failed`` event. Success logs
nothing: the design names only ``notify.failed``.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def _timeout() -> int:
    """The worker budget's one home is ``notify.NOTIFY_TIMEOUT``; there is
    no second figure to fall back to (WR-survey-plan-25)."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    from vsdd.state.surveys.notify import NOTIFY_TIMEOUT

    return NOTIFY_TIMEOUT


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        _log("notify.failed", "the worker needs exactly one command")
        return 2
    command = argv[1]
    events_dir = os.environ.get("VSDD_EVENTS_DIR", "")
    if not events_dir:
        return 2
    timeout = _timeout()
    try:
        done = subprocess.run(
            ["/bin/sh", "-c", command],
            timeout=timeout,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            env=dict(os.environ),
        )
    except subprocess.TimeoutExpired:
        _log("notify.failed", f"the notify command ran past {timeout} s")
        return 1
    except OSError as exc:
        _log("notify.failed", f"the notify command could not start: {exc}")
        return 1
    if done.returncode != 0:
        detail = done.stderr.decode("utf-8", "replace").strip()
        _log("notify.failed", f"the notify command exited {done.returncode}: {detail[:200]}")
        return 1
    return 0  # success is silent: the design names only notify.failed


def _log(event: str, detail: str) -> None:
    try:
        events_dir = os.environ["VSDD_EVENTS_DIR"]
        session = os.environ.get("VSDD_NOTIFY_SESSION", "unknown")
        sys.path.insert(0, str(
            Path(__file__).resolve().parents[3]
        ))
        from vsdd.events import EventLog

        EventLog(Path(events_dir), session).log(
            event,
            severity="warn" if event == "notify.failed" else "info",
            decision=os.environ.get("VSDD_DECISION_ID", ""),
            detail=detail,
        )
    except Exception:
        pass


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
