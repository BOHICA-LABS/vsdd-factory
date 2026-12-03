"""The `claude` double's package: the executable script beside this file,
and the two helpers its tests share."""

from __future__ import annotations

import os
from pathlib import Path

DIR = Path(__file__).resolve().parent
SCRIPT = DIR / "claude"


def path_prefix(environ: dict | None = None) -> str:
    """The double first on PATH: a project that runs `claude ...` runs it."""
    environ = dict(os.environ if environ is None else environ)
    return f"{DIR}{os.pathsep}{environ.get('PATH', '')}"


def env(environ: dict | None = None, **keys) -> dict:
    """The environment the double answers: PATH and the caller's knobs."""
    merged = dict(os.environ if environ is None else environ)
    merged["PATH"] = path_prefix(environ)
    merged.update({key: value for key, value in keys.items() if value is not None})
    return merged
