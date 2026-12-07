"""``vsdd coverage``: the derived coverage and traceability view
(command:coverage). One syntax: ``vsdd coverage [--include-walled]``."""

from __future__ import annotations

from ..cli.dispatch import Command, Reply
from .cmd_list import unreadable_record


def _configure(parser) -> None:
    parser.add_argument(
        "--include-walled",
        action="store_true",
        help="also read the classes the wall table names for this command",
    )


def _run(inv, args) -> Reply:
    from . import catalogue
    from .store import StoreCorrupt

    try:
        found = catalogue.coverage(inv.root, include_walled=args.include_walled)
    except StoreCorrupt as exc:
        # a record the view's status cannot read: exit 1
        return unreadable_record(" ".join(inv.words), exc)
    apart = set(found.get("descoped") or ())
    lines = [
        f"{row['id']}  {row['status']}  {row['path']}"
        + (f"  descoped with its story {', '.join(row['descoped'])}" if row["id"] in apart else "")
        for row in found["contracts"]
    ]
    ok = not found["unreadable"]
    return Reply(
        ok=ok,
        code=0 if ok else 1,
        data=found,
        text="\n".join(lines) + ("\n" if lines else ""),
    )


COMMANDS = (
    Command(
        words=("coverage",),
        summary="show derived coverage and traceability",
        run=_run,
        configure=_configure,
        needs="initialised",
    ),
)
