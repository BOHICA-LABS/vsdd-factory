"""Fixtures of the ``env start`` tests that more than one test file uses.

``patches`` is the timing of ``test_env.py`` (the readiness look off, the
settle watch short); ``finish`` collects roots whose products are stopped at
the test's end. A support module, not a test module: the files that use the
fixtures register it with ``pytest_plugins``. pytest reads a module's
fixtures once: a test module named as a plugin gives its fixtures to other
files only where it was not collected as a test file first, so a run that
collects it earlier (the CI part ``tests/unit/test_[e-i]*.py``) does not
find them.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from vsdd.gates import env
from vsdd.gates.jobs import stop_products


@pytest.fixture
def patches(monkeypatch):
    """The timing of ``test_env.py``: the readiness look is off, the settle
    watch short."""
    monkeypatch.setattr(env, "SETTLE_SECONDS", 0.3)
    monkeypatch.setattr(env, "READY_SECONDS", 0.0)
    monkeypatch.setattr(env, "probe_tool", lambda: None)


@pytest.fixture
def finish():
    """Roots whose products are stopped at the test's end."""
    roots: list[Path] = []
    yield roots
    for root in roots:
        stop_products(root, grace=1.5)
