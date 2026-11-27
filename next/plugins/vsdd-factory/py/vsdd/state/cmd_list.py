"""``vsdd list``: the derived catalogue of one artifact kind
(command:list). One syntax: ``vsdd list <kind>``."""

from __future__ import annotations

from ..cli.dispatch import Command, Reply, Refuse


def _configure(parser) -> None:
    parser.add_argument("kind", help="an artifact kind of the registry")


def _run(inv, args) -> Reply:
    from . import catalogue
    from .artifacts import ArtifactError

    try:
        ctx = catalogue.context(inv.root)
        found = catalogue.entries(inv.root, args.kind, ctx)
        rows = []
        for entry in found:
            status = catalogue.status(inv.root, entry, ctx)
            rows.append(
                {
                    "id": entry.id,
                    "path": entry.rel,
                    "title": entry.title,
                    "status": status,
                    "written": entry.written,
                    "readable": entry.readable,
                    "problem": entry.problem,
                }
            )
    except ArtifactError as exc:
        raise Refuse(str(exc)) from None  # an unknown kind: exit 2
    # A file a computed status depended on and could not read is part of what
    # the register cannot measure, with the rows of the kind that are
    # unreadable themselves.
    unreadable = sorted(
        {row["path"] for row in rows if not row["readable"]} | set(ctx.deps)
    )
    return Reply(
        ok=not unreadable,
        code=0 if not unreadable else 1,
        data={"kind": args.kind, "count": len(rows), "rows": rows, "unreadable": unreadable},
        text="\n".join(f"{row['id']}  {row['status']}  {row['title']}" for row in rows) + ("\n" if rows else ""),
    )


COMMANDS = (
    Command(
        words=("list",),
        summary="list one artifact kind with computed statuses",
        run=_run,
        configure=_configure,
        needs="initialised",
    ),
)
