"""Report placement for a check whose command names ``{report}`` (RG3 Q5,
plan gate-release.md 3.7): one home of the path a command's report is
written to and of the line a command that names no placeholder fails with.

``placed`` is the reader a check's ``commands`` builds its
:data:`vsdd.gates.treejob.Cmd` from; ``shell`` is the callable form
``command_row(check, key, due, shell=...)`` takes. The placeholder is the
gates' shared home (``gatelib.REPORT_PLACEHOLDER``), pointed at, never
retyped here.
"""

from __future__ import annotations

import shlex
from dataclasses import dataclass
from pathlib import Path

from ...state.store import root_of, safe_segment
from ..gatelib import REPORT_PLACEHOLDER as PLACEHOLDER

__all__ = ["Placed", "path_of", "placed", "shell"]


@dataclass(frozen=True)
class Placed:
    """The command text with the report path in it, the path itself, and
    ``""`` or the line the check fails with when the command names no
    placeholder (then ``shell`` is ``""``)."""

    shell: str
    path: Path
    problem: str


def path_of(scope, row: str, ext: str) -> Path:
    """The report path of one row of this job: ``<root>/.factory/local/
    tmp/<job key>.<row>.<ext>``, the job key through ``safe_segment``."""
    segment = safe_segment(scope.key)
    return root_of(scope.root) / ".factory" / "local" / "tmp" / f"{segment}.{row}.{ext}"


def placed(scope, row: str, key: str, ext: str, *, drop: bool = True) -> Placed:
    """Read ``commands.<key>``, put the quoted path where the placeholder
    stands, and unlink an old regular report so no stale one is read (plan
    5.3) — ``drop=False`` reads the form for a judge that must not unlink
    the report it is about to read. A command that names no placeholder
    answers the problem line with an empty ``shell``; nothing is placed and
    nothing is unlinked."""
    shell_text = scope.config.command(key)
    path = path_of(scope, row, ext)
    if not shell_text:
        return Placed("", path, "")
    if PLACEHOLDER not in shell_text:
        return Placed("", path, _problem(row, key))
    if drop and path.is_file():
        try:
            path.unlink()
        except OSError:
            pass
    return Placed(shell_text.replace(PLACEHOLDER, shlex.quote(str(path))), path, "")


def shell(row: str, key: str, ext: str):
    """The ``command_row`` form (RG3 Q5): a callable that answers the placed
    command text and raises :class:`ValueError` with the problem line when
    the configured command names no placeholder — which fails the row with
    that text, nothing run. ``drop`` passes through to :func:`placed`: the
    planner leaves the default (a stale report is unlinked before the
    command runs), a judge that derives for a scope never planned passes
    ``drop=False``, so the report the command wrote survives its judge."""

    def text(scope, *, drop: bool = True) -> str:
        made = placed(scope, row, key, ext, drop=drop)
        if made.problem:
            raise ValueError(made.problem[len(row) + 2:] if made.problem.startswith(f"{row}: ")
                             else made.problem)
        return made.shell

    return text


def _problem(row: str, key: str) -> str:
    return (
        f"{row}: commands.{key} does not name {PLACEHOLDER}: put {PLACEHOLDER}, "
        f"unquoted, where the command takes the path of its report"
    )
