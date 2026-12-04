"""Cross test: the real smoke runner against ``check.py e2e-smoke``'s
contract (the promise is e2e-smoke's plan section 3.1; the consumer is
lint-close 3.2).

``check.py e2e-smoke`` starts the runner with no argument; a bare run here
would start every probe of the real runner -- paid sessions, the tier under
the person's cache, the real ``claude`` -- so this file holds only promises
that make nothing: ``--list`` exits 0, and a refusal (a ``--claude`` that is
no path) answers exit 2 before anything is made. Every child runs with
``HOME`` pointed at a temporary home, so nothing is written under a person's
cache folder. Both units must be on the tree for the real runner to exist:
until then this file skips, naming the unit and the promise -- never a
silent pass.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

NEXT = Path(__file__).resolve().parents[2]
RUNNER = NEXT / "tests" / "e2e" / "smoke" / "run.py"

if not RUNNER.is_file():
    pytestmark = pytest.mark.skipif(
        True, reason="e2e-smoke (package E1): tests/e2e/smoke/run.py is not on this tree; "
        "the promise is its plan 3.1 -- no argument, exits 0, 1, 2, 130, --list exits 0"
    )


def _run(*arguments: str, home: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-B", str(RUNNER), *arguments],
        capture_output=True, text=True, cwd=str(NEXT),
        stdin=subprocess.DEVNULL, timeout=300,
        env={**os.environ, "HOME": str(home)},
    )


def test_the_list_exits_zero(tmp_path):
    # T17 asks only that --list exits 0; neither the leg names nor any
    # other word of its stdout is promised here.
    result = _run("--list", home=tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr


def test_a_missing_claude_refuses_with_an_exit_of_the_table(tmp_path):
    # An exit of the table is held through the refusal that makes nothing:
    # a --claude that is no path is refused before anything is made (3.1).
    result = _run("--claude", str(tmp_path / "no-such-claude"), home=tmp_path)
    assert result.returncode == 2, result.stdout + result.stderr
