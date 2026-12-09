"""``vsdd list``: the derived catalogue of one artifact kind
(command:list). One syntax: ``vsdd list <kind>``."""

from __future__ import annotations

from ..cli.dispatch import Command, Reply, Refuse
from .store import StoreCorrupt

#: The remedy of the unreadable-record refusal (ORCH-849, ORCH-1051): a
#: person repairs or removes the record by hand and the three doors answer
#: again; ``vsdd status`` runs on such a project and names the record among
#: its problems, ``vsdd doctor`` runs but names no record. Where the fault
#: is the folder above the record — the cycle's units folder with no
#: access, or a file standing in the place of ``.factory/cycles`` (the
#: report of co-final-product-174: worlds x1, kx1, cy1) — the record named
#: cannot be repaired or removed until that folder is, so the remedy names
#: the folder as well (ORCH-1140). The door tests and the breaks row
#: cfp405-remedy-folder-words-taken-out hold these words.
UNREADABLE_REMEDY = (
    "repair or remove the record named by hand,"
    " or the folder above it where the fault names one;"
    " vsdd status lists what the project cannot read"
)


def unreadable_record(label: str, exc) -> Reply:
    """The named refusal the three doors of the catalogue answer for a
    store record the computed statuses read and cannot read
    (ORCH-849, ORCH-1051): exit 1, the fault's own text with the file it
    names, and a remedy. It takes the form of the family's exit-1
    store-fault answer, ``cmd_claim_release._fault`` (its data keys
    ``error`` and ``remedy`` stand; the other family members raise
    ``Refuse``, the usage exit 2 the finding declines); with ``--json`` the
    dispatcher answers the same refusal as data. The view keeps raising
    toward every other caller — no gate's verdict moves. ``label`` is the
    door's own words that head the text (``coverage``, ``list <kind>`` or
    ``refs``)."""
    answer = {
        "ok": False,
        "error": str(exc),
        "remedy": UNREADABLE_REMEDY,
    }
    text = (
        f"{label}: a record of the project's state cannot be read\n"
        f"  error: {answer['error']}\n"
        f"  remedy: {answer['remedy']}"
    )
    return Reply(ok=False, data=answer, text=text, code=1)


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
    except StoreCorrupt as exc:
        # a record the statuses cannot read: exit 1
        return unreadable_record(f"{' '.join(inv.words)} {args.kind}", exc)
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
