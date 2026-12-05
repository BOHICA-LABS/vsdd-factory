"""The ``vsdd gate integration`` command (plan widen/wave-5 hub-run.md 3.1).

The thin wrapper every gate command is: it refuses what a caller causes
(exit 2, the usage class — no hub, a configuration that does not load),
hands the work to :func:`vsdd.gates.gate_integration.measure` — which
attaches the gate's job — validates the answer against the ``gate-result``
schema and prints it. ``--run`` is required; there is no ``--only`` (D1)
and no ``--repo`` (M3: the gate measures every member).
"""

from __future__ import annotations

from ..cli.dispatch import Command, Refuse, Reply
from . import gate_integration

_SUMMARY = ("set every member's integration tree to its head and run the "
            "configured integration command over them all, one job")

_COMMAND = "integration"


def _configure(parser) -> None:
    parser.add_argument("--run", required=True, help="the run the caller works in")


def _marker_of(inv) -> dict | None:
    if not inv.caller_key:
        return None
    from ..state.callers import caller

    return caller(inv.caller_key, project=inv.root)


def _validate(result: dict) -> None:
    from ..schema import validate
    from ..state.store import _registry, schema_of

    problems = validate(result, schema_of("gate-result"), _registry())
    if problems:
        raise Refuse(
            "the gate integration result fails its schema: "
            + "; ".join(str(one) for one in problems[:5])
        )


def _run(inv, args) -> Reply:
    marker = _marker_of(inv)
    session_id = marker.get("session_id") if marker else None
    result = gate_integration.measure(
        inv.root,
        args.run,
        wait=inv.wait,
        retry=inv.retry_command(),
        session_id=session_id,
    )
    error = str(result.get("error", "") or "")
    if not result.get("ok") and any(word in error for word in gate_integration.USAGE_ERRORS):
        # A caller-caused fault: exit 2, naming the remedy (R2).
        raise Refuse(error)
    if result.get("state") != "pending":
        _validate(result)
    if result.get("state") == "pending" or result.get("passed"):
        return Reply.of(result, 0)
    return Reply.of(result, 1)


COMMANDS = (
    Command(
        words=("gate", _COMMAND),
        summary=_SUMMARY,
        run=_run,
        configure=_configure,
        needs="mounted",
        output="gate-result",
        failure={"gate": _COMMAND, "subject": _COMMAND},
    ),
)
