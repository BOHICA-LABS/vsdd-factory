"""The ``machine.curl`` row of ``vsdd doctor`` (JR-4; ORDER.md 6.2, R-CURL).

``vsdd env start`` measures readiness with ``curl``; the row answers whether
the tool is there at all. It never fails and never raises: a machine without
``curl`` still runs, and ``env start`` answers ``ready: false`` — the row
says so in its summary, where the person who can fix it reads it.
"""

from __future__ import annotations

from .table import Line

__all__ = ["curl"]


def curl(env) -> list:  # noqa: ARG001 - the row reads no project state
    """``curl`` on ``PATH``, through the one look ``env start`` asks (D3)."""
    from ..gates.env import probe_tool

    tool = probe_tool()
    if tool:
        return [Line("machine.curl", "ok", f"curl found at {tool}")]
    return [
        Line(
            "machine.curl",
            "warn",
            "curl was not found on PATH: vsdd env start cannot measure readiness "
            "and answers ready false",
            fix="install curl",
        )
    ]
