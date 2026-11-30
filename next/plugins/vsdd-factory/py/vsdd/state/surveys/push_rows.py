"""The story checkpoint's push step (plan widen/wave-2/survey-story.md 3.2;
D4, P3OPS-14).

A function, not a frame: the story checkpoint keeps its built order and
gains the checkpoint table's ``push`` step and the rows placed after it, so
``status``'s ``push_record`` row stores the push answer for stories too.
The module defines no ``FRAME`` and no ``ROWS`` — the package's loader takes
nothing from it.
"""

from __future__ import annotations

__all__: list[str] = []


def push_rows(root, run_id: str) -> str:
    """Run the checkpoint table's step ``push`` and every row placed after
    it, with a context whose ``push`` is the answer of ``commits.push``;
    return the error text, or ``""`` when the answer is ok (``off``,
    ``no_remote`` and ``team`` are). Never raises: a row that raises is the
    error "the push row <name> failed: <exception>", and so is a fault of
    the step itself, named the same way.

    The rows come from :func:`surveys.rows_after` — the one query, with the
    names its faults are reported by; a row sees the push answer in
    ``ctx.push``.
    """
    from . import Ctx
    from . import rows_after
    from . import steps as builtin

    ctx = Ctx(root=root, frame=None, cycle="", subject="", run_id=str(run_id or ""), errors=[])
    try:
        builtin.checkpoint_push(ctx)
    except Exception as exc:  # the step's fault is text, like a row's
        ctx.errors.append(f"the push row push failed: {exc}")
    try:
        after = rows_after("checkpoint", "push")
    except Exception as exc:  # the table itself faulting is named, not silent
        after = []
        ctx.errors.append(f"the push row table failed: {exc}")
    for name, fn in after:
        try:
            fn(ctx)
        except Exception as exc:
            ctx.errors.append(f"the push row {name} failed: {exc}")
    return "; ".join(ctx.errors)
