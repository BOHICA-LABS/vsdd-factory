"""The packet rows of the survey-build decisions (plan
widen/wave-3/survey-build.md 3.2, 3.5).

A packet row is ``fn(root, cycle, detail) -> list[str]`` appended after its
section of every packet :func:`vsdd.state.surveys.packet.open_unit_decision`
builds. ``merge`` quotes the delivery detail a waiting merge carries; the
section is a no-op for every other packet (the detail key is absent).
``report`` quotes the ``maintain`` close's report lines.
"""

from __future__ import annotations

__all__: list[str] = []

from . import Row  # noqa: E402


def merge(root, cycle, detail) -> list:
    """The waiting merge's own facts, in the packet's ``assessment``
    section: the delivery detail the wait carries, word for word."""
    if not isinstance(detail, dict):
        return []
    lines = []
    if detail.get("detail"):
        lines.append(f"- the delivery said: {detail['detail']}")
    if detail.get("needs_person"):
        lines.append(f"- a person is needed: {detail['needs_person']}")
    return lines


def report(root, cycle, detail) -> list:
    """The ``maintain`` close's report lines, in the packet's ``ideas``
    section's place — the sweep's findings as the close wrote them."""
    if not isinstance(detail, dict):
        return []
    lines = detail.get("report")
    if not isinstance(lines, list):
        return []
    return [f"- {line}" for line in lines]


ROWS = (
    Row("packet", "assessment", "merge", merge),
    Row("packet", "issues", "report", report),
)
