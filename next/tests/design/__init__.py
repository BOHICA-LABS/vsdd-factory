"""The design's first home (CI-F2, package R1/CO1; wave-5 ``release-tools``).

A test that reads a design file reads it through :func:`design_path` -- the
single reader, `tools/check.py`'s -- and never by a path built from
``rewrite/spec``. The copies of the design's directories land here only at
cutover step X8 (``fill.py --write``; plan release-tools.md, decision D1);
before that every read resolves to the spec beside the tree, so the module
collects and the reads answer on today's layout and on the promoted one.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

_NEXT = Path(__file__).resolve().parents[2]

#: The checker loaded once by path, its names re-exported: a second import
#: path would give a second registry (the module's own convention, see
#: tests/lint/test_lint_homes.py).
_spec = importlib.util.spec_from_file_location(
    "vsdd_check_for_design", _NEXT / "tools" / "check.py"
)
_check = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(_check)

design_path = _check.design_path
CheckError = _check.CheckError

__all__ = ["design_path", "CheckError"]
