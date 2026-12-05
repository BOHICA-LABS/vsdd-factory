"""The ``vsdd gate ingest`` command (plan ``wave-2/baseline.md`` 3.4).

The command is the cheap half: it checks the caller and hands the work to
:data:`vsdd.gates.gate_ingest.measure`, which attaches to the baseline's own
job. The gate answers under the subject ``ingest`` whatever the caller passes
(D11), so there is no ``--story`` and no ``--only``."""

from __future__ import annotations

from ..cli.dispatch import Command, Refuse, Reply
from . import hubgate
from .gate_ingest import measure


def _marker_of(inv) -> dict | None:
    if not inv.caller_key:
        return None
    from ..state.callers import caller

    return caller(inv.caller_key, project=inv.root)


def _configure(parser) -> None:
    parser.add_argument("--run", required=True, help="the ingest run the caller works in")
    parser.add_argument(
        "--repo", default="", help="the member the ingest gate measures, at a hub"
    )


def _run(inv, args) -> Reply:
    marker = _marker_of(inv)
    session_id = marker.get("session_id") if marker else None
    result = measure(
        inv.root, "", args.run, wait=inv.wait, retry=inv.retry_command(),
        session_id=session_id,
        repo=str(getattr(args, "repo", "") or ""),
    )
    result.pop("run", None)
    # the hub refusals' exit code comes from the code the gate carries, in
    # one home (5.1; the widening's WR-hub-gates-12): exit 2 for a
    # caller-caused hub fault, exit 1 for a member's own state
    hub_exit = hubgate.exit_code(result)
    result = hubgate.strip(result)
    if hub_exit == 2:
        # A caller-caused fault: exit 2, naming the key (R2).
        raise Refuse(str(result.get("error", "")))
    if result.get("state") != "pending":
        _validate(result)
    if result.get("state") == "pending" or (result.get("ok") and result.get("passed")):
        return Reply.of(result, 0)
    return Reply.of(result, 1)


def _validate(result: dict) -> None:
    from ..schema import validate
    from ..state.store import _registry, schema_of

    problems = validate(result, schema_of("gate-result"), _registry())
    if problems:
        raise Refuse("the gate result fails its schema: "
                     + "; ".join(str(one) for one in problems[:5]))


COMMANDS = (
    Command(
        words=("gate", "ingest"),
        summary="measure the ingest coverage and the baseline record of the codebase",
        run=_run,
        configure=_configure,
        needs="mounted",
        output="gate-result",
        failure={"gate": "ingest"},
    ),
)
