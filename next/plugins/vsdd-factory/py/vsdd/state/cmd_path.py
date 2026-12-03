"""``vsdd path <id>``: print the path of one identified artifact
(command:path). Derived view; writes nothing."""

from __future__ import annotations

from ..cli.dispatch import Command, Reply


def _configure(parser) -> None:
    parser.add_argument("ident", help="the artifact's identifier, e.g. S-9.01")


def _run(inv, args) -> Reply:
    from . import artifacts

    ident = args.ident
    hit = artifacts.path_for(ident)
    if hit is not None:
        kind, rel = hit
        exists = (inv.root / rel).exists() if inv.root is not None else False
        if not exists:
            return Reply(
                ok=False,
                code=1,
                text=f"vsdd path: no {kind} artifact {ident} exists at {rel}",
                data={"id": ident, "kind": kind, "path": rel, "exists": False},
            )
        return Reply(
            ok=True,
            text=rel,  # without --json it prints the path alone
            data={"id": ident, "kind": kind, "path": rel, "exists": True},
        )
    # ORCH-125: an identifier of an item ([[item]]) answers the item's name
    # as `kind`, the kind of its files, and the path of the file whose
    # heading defines it; `exists` false and exit 1 when none does.
    item = artifacts.item_rel(inv.root, ident)
    if item is not None:
        name, file_kind, rel = item
        if rel is None:
            return Reply(
                ok=False,
                code=1,
                text=f"vsdd path: no {name} {ident} is a heading of a {file_kind} file",
                data={"id": ident, "kind": name, "path": "",
                      "exists": False, "file_kind": file_kind},
            )
        return Reply(
            ok=True,
            text=rel,  # without --json it prints the path alone
            data={"id": ident, "kind": name, "path": rel,
                  "exists": True, "file_kind": file_kind},
        )
    return Reply(
        ok=False,
        code=1,
        text=f"vsdd path: no artifact kind matches {ident}",
        data={"id": ident, "kind": "", "path": "", "exists": False},
    )


COMMANDS = (
    Command(
        words=("path",),
        summary="print the path of an identified artifact",
        run=_run,
        configure=_configure,
        needs="initialised",
    ),
)
