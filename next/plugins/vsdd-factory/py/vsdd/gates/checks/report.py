"""The one reader of a mutation report (plan wave-checks.md 3.6, grammar
G-R).

The interchange form is the ``mutation-testing-elements`` JSON of
stryker-mutator: an object whose ``files`` maps a path to an object with a
``mutants`` array, a mutant's ``status`` one of eight named values. Nothing
else is read. A form outside the grammar raises :class:`ReportError`; the
message says what is wrong and names no file — the check's own line carries
the path once, in ``it is kept at <path>`` (WR-wave-checks-13) — and the
file itself is kept for the person.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

__all__ = ["Counts", "MAX_BYTES", "ReportError", "read"]

#: The most report the reader accepts: 32 MiB of UTF-8 JSON.
MAX_BYTES = 32 * 2**20

#: The eight mutant statuses of the schema; ``CompileError``, ``RuntimeError``
#: and ``Ignored`` count nowhere (plan D6).
_STATUSES = (
    "Killed",
    "Survived",
    "NoCoverage",
    "CompileError",
    "RuntimeError",
    "Timeout",
    "Ignored",
    "Pending",
)

_DETECTED = ("Killed", "Timeout")
_UNDETECTED = ("Survived", "NoCoverage")


class ReportError(ValueError):
    """The report is outside G-R; the text says what, never where — the
    check's line names the file once, at its ``it is kept at`` tail."""


@dataclass(frozen=True)
class Counts:
    """One file's mutants: the detected, the valid but undetected, and the
    mutants that were never run."""

    detected: int
    undetected: int
    pending: int


def read(path, tree) -> dict:
    """The report's counts, keyed by tree-relative POSIX path: absolute keys
    under the resolved tree the command ran in are taken relative to it, a
    relative key is taken as it is, anything else is :class:`ReportError`
    (WC-5 keeps the ledger of the forms outside the grammar)."""
    path = Path(path)
    try:
        size = os.stat(path).st_size
    except OSError as exc:
        # the bare reason: the caller's line says ``cannot be read`` once,
        # never twice (WR-wave-checks-C1-2, the report reader's own case)
        raise ReportError(str(exc.strerror or exc)) from exc
    if size > MAX_BYTES:
        raise ReportError(f"is {size} bytes; at most {MAX_BYTES}")
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise ReportError(str(exc)) from exc
    try:
        data = json.loads(text)
    except (ValueError, RecursionError) as exc:  # not JSON, or nesting too deep
        raise ReportError(f"not JSON ({exc})") from exc
    if not isinstance(data, dict) or not isinstance(data.get("files"), dict):
        raise ReportError("no files object")
    base = Path(tree).resolve()
    counts: dict[str, Counts] = {}
    for key, value in data["files"].items():
        relative = _relative_of(key, base)
        tallied = _counts_of(value)
        seen = counts.get(relative)
        counts[relative] = tallied if seen is None else _sum(seen, tallied)
    return counts


def _relative_of(key, base: Path) -> str:
    """The tree-relative POSIX form of one report key (G-R)."""
    if not isinstance(key, str) or not key:
        raise ReportError(f"a file key is not a path: {key!r}")
    if "\\" in key:  # a POSIX path, never a Windows one (WC-5)
        raise ReportError(f"the file key {key!r} is not a relative POSIX path")
    pure = PurePosixPath(key)
    if pure.is_absolute():
        try:
            return str(Path(key).resolve().relative_to(base)).replace(os.sep, "/")
        except ValueError as exc:  # absolute elsewhere: outside the grammar
            raise ReportError(f"the file key {key!r} is not under {base}") from exc
    if any(one in ("", ".", "..") for one in key.split("/")):
        raise ReportError(f"the file key {key!r} is not a relative path")
    return key


def _counts_of(value) -> Counts:
    """One file's ``Counts`` from its ``mutants`` array (G-R)."""
    if not isinstance(value, dict):
        raise ReportError("a files entry is not an object")
    if "mutants" not in value:  # the grammar names the key; no silent empty
        raise ReportError("a files entry has no mutants key")
    mutants = value["mutants"]
    if not isinstance(mutants, list):
        raise ReportError("mutants is not an array")
    detected = undetected = pending = 0
    for mutant in mutants:
        if not isinstance(mutant, dict):
            raise ReportError("a mutant is not an object")
        status = mutant.get("status")
        if status not in _STATUSES:
            raise ReportError(f"the mutant status {status!r} is none of {_STATUSES}")
        if status in _DETECTED:
            detected += 1
        elif status in _UNDETECTED:
            undetected += 1
        elif status == "Pending":
            pending += 1
    return Counts(detected, undetected, pending)


def _sum(one: Counts, other: Counts) -> Counts:
    return Counts(
        one.detected + other.detected,
        one.undetected + other.undetected,
        one.pending + other.pending,
    )
