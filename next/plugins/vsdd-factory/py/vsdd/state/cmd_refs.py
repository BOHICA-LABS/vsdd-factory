"""``vsdd refs``: the derived reverse links of one identifier
(command:refs). One syntax: ``vsdd refs <id> [--include-walled]``."""

from __future__ import annotations

from ..cli.dispatch import Command, Reply


def _configure(parser) -> None:
    parser.add_argument("id", help="an artifact or item identifier")
    parser.add_argument(
        "--include-walled",
        action="store_true",
        help="also read the classes the wall table names for this command",
    )


def _run(inv, args) -> Reply:
    from . import catalogue

    found = catalogue.links(inv.root, args.id, include_walled=args.include_walled)
    lines = [f"{row['path']}  {row['via']}" for row in found["links"]]
    ok = bool(found["targets"] or found["links"]) and not found["unreadable"]
    return Reply(
        ok=ok,
        code=0 if ok else 1,
        data=found,
        text="\n".join(lines) + ("\n" if lines else ""),
    )


COMMANDS = (
    Command(
        words=("refs",),
        summary="show what links to an identifier",
        run=_run,
        configure=_configure,
        needs="initialised",
    ),
)
