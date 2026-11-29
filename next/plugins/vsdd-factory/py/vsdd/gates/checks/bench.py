"""The benchmark report reader (plan gate-release.md 3.6, 5.4): what
``commands.bench`` writes at the placed report path. Lower is better; a
benchmark where higher is better is outside the grammar (GR-7)."""

from __future__ import annotations

import json
from fractions import Fraction
from pathlib import Path

from .report import MAX_BYTES

__all__ = ["BenchError", "read"]


class BenchError(ValueError):
    """A benchmark report outside its grammar; the text is the failure
    line. A :class:`ValueError`, so a caller's ``except ValueError``
    catches it too."""


def _pairs(pairs) -> dict:
    """The object of a report, refusing duplicate keys (JSON's last-one-
    wins would hide them) and unknown keys — a benchmark entry is a
    ``name`` and a ``value``, nothing else (5.4)."""
    out: dict = {}
    for key, value in pairs:
        if key in out:
            raise BenchError(f"the benchmark report holds {key!r} twice in one object")
        if key not in ("name", "value"):
            raise BenchError(f"the benchmark report holds the unknown key {key!r}")
        out[key] = value
    return out


def read(path) -> dict:
    """The report: benchmark name to exact value (:class:`Fraction`, so a
    float in the file judges exactly, plan 4). A UTF-8 JSON array of
    objects, each a unique ``name`` and a ``value`` of 0 or more — nothing
    else is one."""
    try:
        raw = Path(path).read_bytes()
    except OSError as exc:
        raise BenchError(f"the benchmark report cannot be read: {exc}") from exc
    if len(raw) > MAX_BYTES:
        raise BenchError(f"the benchmark report holds {len(raw)} bytes, over {MAX_BYTES}")

    def _constant(word: str):
        raise BenchError(f"the benchmark report holds the number {word!r}")

    try:
        data = json.loads(raw.decode("utf-8"), parse_float=Fraction,
                          parse_int=Fraction, parse_constant=_constant,
                          object_pairs_hook=_pairs)
    except BenchError:
        raise
    except (ValueError, UnicodeDecodeError) as exc:
        raise BenchError(f"the benchmark report does not parse: {exc}") from exc
    if not isinstance(data, list):
        raise BenchError("the benchmark report is not a JSON array")
    out: dict = {}
    for entry in data:
        if not isinstance(entry, dict):
            raise BenchError("the benchmark report holds an entry that is not an object")
        name = entry.get("name")
        value = entry.get("value")
        if not isinstance(name, str) or not name:
            raise BenchError("a benchmark entry holds no name")
        if isinstance(value, bool) or not isinstance(value, Fraction):
            raise BenchError(f"benchmark {name} holds no number")
        if value < 0:
            raise BenchError(f"benchmark {name} is under 0")
        if name in out:
            raise BenchError(f"benchmark {name} is in the report twice")
        out[name] = value
    return out
