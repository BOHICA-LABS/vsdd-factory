"""The ``vsdd gate release`` command (plan gate-release.md 1.4, 3.1).

The command is the cheap half: it refuses what a caller causes (exit 2, the
gate shape), hands the work to :func:`vsdd.gates.gate_release.measure` —
which attaches the gate's one job — validates the result against the
``gate-result`` schema and answers it. ``--run`` is required; ``--only``
names a check, never a row (D2); ``--repo`` names the member the release
gate measures at a hub (hubgate.sites with every=True); without it the
run's repository, else every member with a story in the run's cycle,
joined; with neither the gate is refused, exit 2, ``gate release at a hub
needs --repo <name> (members: <names>)``; in a single project it is
refused, exit 2.
"""

from __future__ import annotations

from ..cli.dispatch import Command, Refuse, Reply
from . import gate_release, hubgate

_SUMMARY = ("run the release checks on the cycle's delivery head as one job; "
            "the baseline first, then what is due, and write the round")

_COMMAND = "release"


def _configure(parser) -> None:
    parser.add_argument("--only", default="", help="one check of the release gate")
    parser.add_argument("--run", required=True, help="the run the caller works in")
    parser.add_argument(
        "--repo", default="", help="the member the release gate measures, at a hub"
    )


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
            "the release gate result fails its schema: "
            + "; ".join(str(one) for one in problems[:5])
        )


def _run(inv, args) -> Reply:
    marker = _marker_of(inv)
    session_id = marker.get("session_id") if marker else None
    result = gate_release.measure(
        inv.root,
        "",
        args.run,
        wait=inv.wait,
        retry=inv.retry_command(),
        only=str(args.only or ""),
        session_id=session_id,
        repo=str(args.repo or ""),
    )
    error = str(result.get("error", "") or "")
    # the hub refusals' exit code comes from the code the gate carries, in
    # one home (5.1; the widening's WR-hub-gates-12): exit 2 for a
    # caller-caused hub fault, exit 1 for a member's own state
    hub_exit = hubgate.exit_code(result)
    result = hubgate.strip(result)
    if hub_exit == 2 or (hub_exit is None and not result.get("ok")
                         and any(word in error for word in gate_release.USAGE_ERRORS)):
        # A caller-caused fault: exit 2, naming the key (R2).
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
        failure={"gate": _COMMAND},
    ),
)
