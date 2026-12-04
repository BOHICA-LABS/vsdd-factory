"""The survey's F-FILL row (tables/flag-checks.toml, F-FILL; plan
widen/wave-3/flags-plan.md 3.2, RESOLUTIONS-state P12): the fill runs in
every frame whose run holds the lock, after ``settle`` — so after the
toolchain is applied and after both first preconditions.

The row raises nothing. A ``refused`` answer's ``error`` becomes a line of
``config.notes``, by the way the shared settle step notes the toolchain's
refusals; the memory's ``refused`` and the status problem are
:mod:`vsdd.state.status_flags`'s and F-REQUIRE's to read.
"""

from __future__ import annotations

from . import Row

__all__: list[str] = []


def step(ctx) -> None:
    """The fill, only in a run that holds the lock (RESOLUTIONS-state P12):
    a ``discover`` run, a ``spike`` run and a report-only ``maintain`` run
    hold none, and for them the row does nothing. The row raises nothing: a
    store error reading the lock holders is a note, not a raise (finding
    WR-flags-plan-22)."""
    from ..locks import lock_entries
    from ..store import StoreError

    try:
        holders = lock_entries(ctx.root)
    except (OSError, StoreError, ValueError) as exc:
        ctx.errors.append(
            f"the flags could not be filled: the lock holders cannot be "
            f"read: {exc}")
        return
    if not any(str(entry.get("run", "")) == str(ctx.run_id) for entry in holders):
        return
    from ...flags.fill import fill

    result = fill(ctx.root)
    error = str(result.get("error", "") or "")
    if error and str(result.get("state", "")) == "refused":
        ctx.errors.append(f"the flags could not be filled: {error}")


ROWS = (
    Row("survey", "settle", "flags_fill", step),
)
