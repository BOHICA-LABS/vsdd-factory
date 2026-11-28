"""The ``spike`` frame (plan survey-plan.md 3.1, 3.2; decision D8)."""

from __future__ import annotations

import sys

__all__: list[str] = []

from . import Frame  # noqa: E402

FRAME = Frame(
    workflow="spike",
    lock=False,
    options=("subject", "question"),
    preconditions=(),
    gates=(),
    decision="",
    module=sys.modules[__name__],
)


def frame_config(ctx) -> dict:
    return {"question": ctx.texts.get("question", "")}


def close_rule(ctx) -> bool:
    """D8: a done record closes the spike."""
    return bool(set(ctx.measured.get("done", [])))


def close_detail(ctx) -> dict:
    return {"summary": "the spike is ready to settle", "question": ctx.texts.get("question", "")}
