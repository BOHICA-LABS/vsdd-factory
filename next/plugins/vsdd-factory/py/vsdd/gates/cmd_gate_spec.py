"""The ``vsdd gate spec`` command (commands/gate-spec.md): the cheap half of
the gate — parse, check the caller, and hand the work to
:func:`vsdd.gates.gate_spec.measure`, which measures in the caller's
process."""

from __future__ import annotations

from ..cli.dispatch import Command, Reply
from . import gate_spec
from . import planlib as PL


def _configure(parser) -> None:
    parser.add_argument("--full", action="store_true", help="the whole set, not the delta")
    parser.add_argument("--only", default="", help="one part: product, architecture, ux, scenarios")
    parser.add_argument("--cycle", default="", help="the cycle, when several are open")


def _run(inv, args) -> Reply:
    holdout = PL.reads_holdout(inv)
    result = gate_spec.measure(
        inv.root, "", "", wait=inv.wait, retry=inv.retry_command(),
        full=bool(args.full), only=str(args.only or ""), cycle=str(args.cycle or ""),
        holdout=holdout,
    )
    result.pop("run", None)
    if result.get("ok") and result.get("passed"):
        return Reply.of(result, 0)
    return Reply.of(result, 1)


COMMANDS = (
    Command(
        words=("gate", "spec"),
        summary="check the specification set, or one part of it with --only",
        run=_run,
        configure=_configure,
        needs="mounted",
        output="gate-result",
        failure={"gate": "spec"},
    ),
)
