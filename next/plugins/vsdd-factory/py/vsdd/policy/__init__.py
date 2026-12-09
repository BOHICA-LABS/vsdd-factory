"""Loads the shipped policy tables (conventions.md, "Policy tables").

The plugin ships three tables under ``py/vsdd/policy/``:

- ``artifacts.toml`` — the artifact registry, one table per artifact kind
  (paths, identifiers, frontmatter, caps, writers, lifecycles), with the
  story-kind table (the tests stage and implement stage of each kind and
  whether it has a red gate) and the ``[_unknown]`` policy;
- ``classes.toml`` — every path class, its globs and writer, and the
  precedence among the seven product classes;
- ``walls.toml`` — one row per caller (read denials, write grants, dispatch,
  command families, vsdd groups), the ``[callers]`` subcommand groups and the
  ``[reveals]`` table.

Each is the single definition of its facts: the design files under
``rewrite/spec/tables/`` point here. Standard library only (``tomllib`` is
3.11+, the floor).
"""

from __future__ import annotations

import copy
import tomllib
from pathlib import Path
from typing import Any

__all__ = ["POLICY_DIR", "TABLES", "load", "load_all"]

POLICY_DIR = Path(__file__).resolve().parent

TABLES = ("artifacts", "classes", "walls")

#: One kept parse a table, keyed by the table file's own bytes: a table that
#: has changed (a test or a person rewriting the file) answers from its new
#: text, read anew, and every caller is handed its own copy of the kept
#: table (ORCH-1797: a flush read the shipped table once per story file).
_PARSED: dict[str, tuple[tuple[str, bytes], dict[str, Any]]] = {}


def load(name: str) -> dict[str, Any]:
    """Parse one shipped table by name; ``KeyError`` for an unknown name.

    The parse is kept once a process against the table file's own bytes: the
    story check reads the table for every story file a flush judges, and the
    file is parsed once for them all; a table whose file has changed — its
    bytes differ — is parsed anew. Every caller is handed its own copy of
    the kept table, so a caller's write into what it got never reaches
    another reader (ORCH-1797)."""
    if name not in TABLES:
        raise KeyError(f"unknown policy table {name!r}; the shipped tables are {TABLES}")
    path = POLICY_DIR / f"{name}.toml"
    data = path.read_bytes()
    key = (str(path), data)
    cached = _PARSED.get(name)
    if cached is not None and cached[0] == key:
        table = cached[1]
    else:
        table = tomllib.loads(data.decode())
        _PARSED[name] = (key, table)
    return copy.deepcopy(table)


def load_all() -> dict[str, dict[str, Any]]:
    """Parse every shipped table, keyed by name."""
    return {name: load(name) for name in TABLES}
