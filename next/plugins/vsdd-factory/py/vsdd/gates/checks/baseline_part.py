"""The baseline's ``mutation`` part (plan gate-release.md 3.8, RG3 Q11,
finding BL-1): the ``PartRow`` that joins the row to
``vsdd.gates.baseline.PARTS``, and the measurement ``BL.take`` runs for it.

The part runs ``mutation.CHECK``'s commands in the tree the take gives and
reads ``mutation.scores`` — the wave gate's own rule, never retyped. The
identities are ``<module> <detected>/<valid>`` for each module under its
kill rate (a module with no valid mutants does not reach it); the mode is
``ids`` with those, ``exit`` on ``mutation.Unmeasured``, ``none`` when
``commands.mutation`` is empty. The row's ``story_gate`` is false: the green
gate's take leaves it out, so a story is never blocked on kill rates the
cycle did not touch.
"""

from __future__ import annotations

from fractions import Fraction
from pathlib import Path

from .. import treejob
from . import mutation

__all__ = ["ROW", "measure"]  # noqa: F822 - ROW is built on the first read, below (fix-gate-release-C1-4)

_TMP = ".factory/local/tmp"


def _baseline():
    """``gates.baseline``, imported on call, not at module level
    (fix-gate-release-C1-4): the module runs ``_parts_with_mutation`` at its
    own import, and that reads this module's ``ROW`` — a top-level import
    here makes the two import each other, and a fresh process importing this
    module first died on the partly initialised module."""
    from .. import baseline

    return baseline


def __getattr__(name: str):
    """PEP 562: ``ROW`` is built on the first ask (fix-gate-release-C1-4).
    Building it needs ``PartRow`` of ``gates.baseline``, whose import runs
    ``_parts_with_mutation`` — the asker itself when the cycle's other end
    imports this module — so the row is deferred to the first attribute read
    instead of the module body. The import is taken first, and when that
    re-entrant ask has already built the row and stored it, the stored one
    is the answer (co-gate-release-C1-1): the outer ask builds a second
    ``PartRow`` no more, and ``baseline.PARTS[-1]`` and this module's
    ``ROW`` are one object in every import order."""
    if name == "ROW":
        bl = _baseline()
        stored = globals().get("ROW")  # the re-entrant import may have built it
        if stored is not None:
            return stored
        row = bl.PartRow("mutation", "mutation", "", "mutation",
                         story_gate=False)
        globals()["ROW"] = row
        return row
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


class _Error(Exception):
    """The part cannot be measured; the text is the stored reason."""


def _measure_mutation(ctx, tree, config, outputs, commit: str) -> tuple:
    """Everything the mutation part needs but the verdict: the module sums
    and their thresholds at ``tree``. Raises :class:`_Error` with the line
    the part's reason keeps."""
    from ...state.store import safe_segment
    
    shell = config.command("mutation")
    if not shell:
        return None  # mode none, the caller's shape
    scope = treejob.Scope(
        root=Path(ctx.root),
        gate="baseline",
        subject="",
        cycle="",
        base=commit,
        head=commit,
        tree=Path(tree),
        config=config,
        stories=[],
        key=f"baseline-{safe_segment(ctx.key)}",
    )
    commands = mutation.CHECK.commands(scope)
    ran: dict = {}
    for command in commands:
        output = Path(ctx.root) / _TMP / f"{scope.key}.baseline-mutation.out"
        done = ctx.run(command.shell, cwd=Path(tree), output=output)
        try:
            outputs.append(output.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            outputs.append("")
        ran[command.name] = treejob.Ran(done.returncode, done.seconds, str(output),
                                        str(tree))
    try:
        sums = mutation.scores(scope, ran)
        mods = mutation.modules.read(scope.root)
        thresholds = mutation.thresholds(scope, mods)
    except mutation.Unmeasured as exc:
        raise _Error("; ".join(exc.lines)) from exc
    exit_code = ran["mutation"].code if "mutation" in ran else None
    under = {}
    for name, (detected, valid) in sums.items():
        threshold = thresholds[name]
        rate = Fraction(detected, valid) if valid else Fraction(0)
        if not valid or rate < threshold:
            under[name] = (detected, valid)
    return sums, under, exit_code


def measure(ctx, tree, config, outputs, commit: str) -> tuple:
    """The part's answer in ``_measure_part``'s shape: ``(answer, items,
    sample, report_read)``. ``ids`` with one identity per module under its
    kill rate; ``exit`` when the scores cannot be read (the command's exit
    in it); ``none`` with no command (RG3 Q11)."""
    from .. import baseline as bl

    try:
        answer = _measure_mutation(ctx, tree, config, outputs, commit)
    except _Error as exc:
        return (
            {"mode": "exit", "count": 0, "exit": None, "reason": str(exc)},
            [], [], False,
        )
    if answer is None:
        return (
            {"mode": "none", "count": 0, "exit": None,
             "reason": "commands.mutation is not configured"},
            [], [], False,
        )
    _sums, under, exit_code = answer
    identities = [f"{name} {detected}/{valid}" for name, (detected, valid) in under.items()]
    items = [bl.ident(one) for one in identities]
    sample = [one[: bl.SAMPLE_CUT] for one in sorted(identities)[: bl.SAMPLE_IDS]]
    return (
        {"mode": "ids", "count": len(items), "exit": exit_code, "reason": ""},
        items, sample, False,
    )


# ROW is not built here: it is built on the first read, by the module
# ``__getattr__`` above. The part row joins ``baseline.PARTS`` (RG3 Q11):
# named ``mutation``, measured over ``mutation.scores``, never taken by a
# story gate. Deferring the build keeps a fresh process that imports this
# module first out of ``gates.baseline`` at import time
# (fix-gate-release-C1-4).
