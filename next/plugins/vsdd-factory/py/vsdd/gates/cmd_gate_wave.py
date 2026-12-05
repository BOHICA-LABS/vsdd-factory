"""The ``vsdd gate wave`` command (plan gate-wave.md 1.4, 3.1).

The command is the cheap half: it refuses what a caller causes (exit 2, the
gate shape), hands the work to :func:`vsdd.gates.gate_wave.measure` — which
attaches the gate's one job — validates the result against the
``wave-gate-data`` schema and answers it. ``--wave`` and ``--run`` are
required; ``--settle`` is the flag that moves the stories that wait on a
person. There is no ``--only`` (D11): its syntax gives none.
"""

from __future__ import annotations

from ..cli.dispatch import Command, Refuse, Reply
from . import gate_wave, hubgate

_SUMMARY = "run every due wave check on the integration head as one job; write the round and the fix units"

_COMMAND = "wave"


def _configure(parser) -> None:
    parser.add_argument("--wave", required=True, help="the wave id (W-<n>)")
    parser.add_argument("--run", required=True, help="the run the caller works in")
    parser.add_argument(
        "--repo",
        default="",
        help="the member whose part of the wave the gate measures, at a hub",
    )
    parser.add_argument(
        "--settle",
        action="store_true",
        help="move the stories that wait on a person to the next wave, with their dependents",
    )


def _marker_of(inv) -> dict | None:
    if not inv.caller_key:
        return None
    from ..state.callers import caller

    return caller(inv.caller_key, project=inv.root)


def _validate(result: dict) -> None:
    from ..schema import validate
    from ..state.store import _registry, schema_of

    problems = validate(result, schema_of("wave-gate-data"), _registry())
    if problems:
        raise Refuse(
            "the wave gate result fails its schema: "
            + "; ".join(str(one) for one in problems[:5])
        )


def _run(inv, args) -> Reply:
    marker = _marker_of(inv)
    session_id = marker.get("session_id") if marker else None
    result = gate_wave.measure(
        inv.root,
        args.wave,
        args.run,
        wait=inv.wait,
        retry=inv.retry_command(),
        settle=bool(args.settle),
        session_id=session_id,
        repo=str(getattr(args, "repo", "") or ""),
    )
    # the hub refusals' exit code comes from the code the gate carries, in
    # one home (5.1; the widening's WR-hub-gates-12): exit 2 for a
    # caller-caused hub fault, exit 1 for a member's own state
    hub_exit = hubgate.exit_code(result)
    result = hubgate.strip(result)
    error = str(result.get("error", "") or "")
    if hub_exit == 2 or (hub_exit is None and not result.get("ok")
                         and error.startswith(gate_wave.USAGE_ERRORS)):
        # A caller-caused fault: exit 2, naming the key (5.1 a, row 9).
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
        output="wave-gate-data",
        failure={"gate": _COMMAND},
    ),
)
