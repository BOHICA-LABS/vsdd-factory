"""The survey rows of the flag life (spec topics/flag-lifecycle.md; package
F3; plan widen/wave-5/flags-lifecycle.md, section 3).

Two checkpoint rows — ``flag_items`` after ``closure`` (the deferred item of
each live temporary flag) and ``flag_removals`` after ``decide`` (the
``merge.flag-<stem>`` decision a ``maintain`` run opens) — and three packet
rows: ``flags_spec`` after ``toolchain``, ``flags_plan`` after ``estimate``
and ``flags_release`` after ``assessment``. Every function is
:mod:`vsdd.flags.lifecycle`'s; the module is the table's wiring and raises
nothing the lifecycle has not already answered. The lifecycle module is
imported inside each function (plan section 2: the hook imports it; no row
module holds it at import time).
"""

from __future__ import annotations

__all__: list[str] = []

from . import Row


def _items(ctx) -> None:
    from ...flags import lifecycle

    lifecycle.keep_items(ctx, site=getattr(ctx, "site", None))


def _removals(ctx) -> None:
    from ...flags import lifecycle

    lifecycle.open_removals(ctx, site=getattr(ctx, "site", None))


def _spec(root, cycle, detail) -> list[str]:
    """The row's lines through the packet's scrub with the project's root,
    as the rows of ``row_ingest_packet.py`` scrub theirs (ORCH-1370,
    D33-21): the lifecycle's cannot-be-read sentences carry the toolchain
    file's absolute path in the system's own error text, which no tracked
    packet holds. A line that holds no machine path stands byte for byte
    as the lifecycle module wrote it."""
    from ..packets import _scrub
    from ..store import root_of
    from ...flags import lifecycle

    project = root_of(root)
    return [_scrub(line, project)
            for line in lifecycle.packet_spec(root, cycle, detail)]


def _plan(root, cycle, detail) -> list[str]:
    from ...flags import lifecycle

    return lifecycle.packet_plan(root, cycle, detail)


def _release(root, cycle, detail) -> list[str]:
    from ...flags import lifecycle

    return lifecycle.packet_release(root, cycle, detail)


ROWS = (
    Row("checkpoint", "closure", "flag_items", _items),
    Row("checkpoint", "decide", "flag_removals", _removals),
    Row("packet", "toolchain", "flags_spec", _spec),
    Row("packet", "estimate", "flags_plan", _plan),
    Row("packet", "assessment", "flags_release", _release),
)
