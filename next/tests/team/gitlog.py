"""The record of the git calls a clone made (plan team-harness 3.3).

The wrapper ``tests/team/bin/git`` writes one NUL-ended record per call into
the clone's log directory: the count of the records there, the working
directory, then every argument. ``read_calls`` reads the directory oldest
first; a damaged record raises ``HarnessError("bad_call_record")`` — a
silent gap in the record would hide exactly the call a test looks for.
"""

from __future__ import annotations

from pathlib import Path
from typing import NamedTuple

__all__ = ["Call", "read_calls"]


class Call(NamedTuple):
    """One git call: the working directory and the whole argv."""

    cwd: str
    argv: tuple


def read_calls(log_dir) -> "list[Call]":
    """Every record of the log directory, the oldest first."""
    from .harness import HarnessError

    directory = Path(log_dir)
    if not directory.is_dir():
        return []
    seen = []
    for path in sorted(directory.glob("rec.*")):
        raw = path.read_bytes()
        if not raw.endswith(b"\0"):
            raise HarnessError("bad_call_record", f"{path}: the record is cut short")
        parts = raw.split(b"\0")[:-1]
        if len(parts) < 2:
            raise HarnessError("bad_call_record", f"{path}: the record has no argument fields")
        try:
            count = int(parts[0])
        except ValueError:
            raise HarnessError(
                "bad_call_record", f"{path}: the count field is not a number"
            ) from None
        call = Call(
            cwd=parts[1].decode("utf-8", "surrogateescape"),
            argv=tuple(
                one.decode("utf-8", "surrogateescape") for one in parts[2:]
            ),
        )
        seen.append((count, path.stat().st_mtime_ns, path.name, call))
    seen.sort(key=lambda row: (row[0], row[1], row[2]))
    return [row[3] for row in seen]
