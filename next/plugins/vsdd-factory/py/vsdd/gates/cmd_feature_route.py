"""The ``vsdd feature route`` command (commands/feature-route.md): the delta
step's closing command. It validates the change analysis file, stores it in
the cycle's feature closure, writes the derived route into ``cycle.json``,
and marks the standard route as an amendment."""

from __future__ import annotations

from ..cli.dispatch import Command, Reply
from . import feature_route


def _configure(parser) -> None:
    parser.add_argument("--run", required=True, help="the live feature run")
    parser.add_argument("--delta-file", default="",
                        help="the change analysis JSON the delta step wrote; "
                             "without it the stored one is derived again")


def _run(inv, args) -> Reply:
    delta_file = str(getattr(args, "delta_file", "") or "")
    result = feature_route.measure(inv.root, "", str(args.run), wait=inv.wait,
                                   retry=inv.retry_command(), delta_file=delta_file)
    result.pop("run", None)
    if result.get("ok") and result.get("passed"):
        return Reply.of(result, 0)
    return Reply.of(result, 1)


COMMANDS = (
    Command(
        words=("feature", "route"),
        summary="derive the change's route from the change analysis and write it "
                "into cycle.json",
        run=_run,
        configure=_configure,
        needs="mounted",
        output="route-data",
        failure={"gate": "route"},
    ),
)
