"""The floor rule as a test (finding WR-team-sync-14): under
``VSDD_GIT_FLOOR=1`` a skipped fact fails the run before the session
counts it; without the variable a skip stays a skip."""

from __future__ import annotations

from pathlib import Path

pytest_plugins = ["pytester"]

_RUN = """
import pytest

def test_passes():
    assert True

def test_skips():
    pytest.skip("not here")
"""


def _run(pytester, monkeypatch, floor: str):
    monkeypatch.setenv("VSDD_GIT_FLOOR", floor)
    (pytester.path / "conftest.py").write_text(
        (Path(__file__).parent / "conftest.py").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    pytester.makepyfile(_RUN)
    return pytester.runpytest("-q", "-p", "no:cacheprovider")


def test_without_the_floor_a_skip_stays_a_skip(pytester, monkeypatch):
    result = _run(pytester, monkeypatch, "")
    result.assert_outcomes(passed=1, skipped=1)


def test_under_the_floor_the_skip_counts_a_failure(pytester, monkeypatch):
    """The break of the old rule: the run said ``1 skipped`` and exited 0."""
    result = _run(pytester, monkeypatch, "1")
    result.assert_outcomes(passed=1, failed=1)
    assert "a skip is a failure under the git floor" in result.outlines[-1] \
        or any("did not run" in line for line in result.outlines)
