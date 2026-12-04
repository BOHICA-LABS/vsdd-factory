"""``vsdd path <id>``: print the path of one identified artifact
(command:path). Derived view; writes nothing."""

from __future__ import annotations

import argparse

from ..cli.dispatch import Command, Reply


def _quantifier(pattern: str, index: int) -> tuple[int | None, int]:
    """The repetition the pattern holds at ``index``: its least count and
    the index past it. ``None`` when the repetition is not one this reader
    knows."""
    if index < len(pattern) and pattern[index] == "{":
        end = pattern.find("}", index)
        if end < 0:
            return None, index
        body = pattern[index + 1 : end]
        least = body.split(",")[0].strip()
        if not least.isdigit():
            return None, index
        return int(least), end + 1
    if index < len(pattern) and pattern[index] in "+?":
        return 1, index + 1
    if index < len(pattern) and pattern[index] == "*":
        return 0, index + 1
    return 1, index


def _least_form(pattern: str) -> str | None:
    """The least identifier a row's pattern admits (the residual of
    ORCH-131, finding fix-method-paths-C1-3): its literals kept, every
    ``\\d`` hole its least number at the hole's own width (``001``), every
    short class its least character — ``S-1.01``, ``BC-1.01.001``,
    ``ADR-001``, ``CAP-001``. ``None`` when the pattern holds a cell this
    reader does not know, so that row's form is left out rather than
    invented."""
    out: list[str] = []
    index = 0
    while index < len(pattern):
        char = pattern[index]
        if char in "^$()":
            index += 1
            continue
        if char == "\\":
            index += 1
            if index >= len(pattern):
                return None
            escape = pattern[index]
            index += 1
            if escape == "d":
                width, index = _quantifier(pattern, index)
                if width is None:
                    return None
                if width:
                    out.append("1".zfill(width))
            elif escape in ".$-+^{}[]|()":
                out.append(escape)
            else:
                return None
            continue
        if char == "[":
            end = pattern.find("]", index + 1)
            if end < 0:
                return None
            body = pattern[index + 1 : end]
            if body.startswith("^"):
                return None
            index = end + 1
            width, index = _quantifier(pattern, index)
            if width is None:
                return None
            if width == 0:
                continue
            first = next((c for c in body if c.isalnum()), None)
            if first is None:
                return None
            out.append(first)
            continue
        out.append(char)
        index += 1
    return "".join(out) or None


def _identifier_forms() -> str:
    """The epilog of ``vsdd path --help`` (finding fix-method-paths-C1-3):
    each kind with an ``id`` cell and a mint, its mint rendered at its
    least value (n 1 and group 1), and each [[item]] with its first form.
    Read from the registry here, never typed: the command page's forms are
    this text's shadow, not its source."""
    from . import artifacts

    registry_ = artifacts.registry()
    lines = ["identifier forms, from the registry:"]
    for name in sorted(registry_.kinds):
        row = registry_.kinds[name]
        if row.id_re is None or not row.mint:
            continue
        form = _least_form(row.id_re.pattern)
        if form is not None:
            lines.append(f"  {name}: {form}")
    items = []
    for name in sorted(registry_.items or {}):
        form = _least_form(registry_.items[name].pattern.pattern)
        if form is not None:
            items.append(f"  {name}: {form}")
    if items:
        lines.append("items, the heading identifiers of their kind's files:")
        lines.extend(items)
    return "\n".join(lines)


def _configure(parser) -> None:
    parser.add_argument("ident", help="the artifact's identifier, e.g. S-9.01")
    # The forms ride the registry (fix-method-paths-C1-3); the raw
    # description keeps the one form a line.
    parser.formatter_class = argparse.RawDescriptionHelpFormatter
    parser.epilog = _identifier_forms()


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
    # ORCH-131: a name that is no identifier ends a guess at once. The
    # answer says what the name is not, names the kinds whose identifier
    # answers (read from the registry; their forms on the command's page),
    # and says where a file of a kind without one goes instead. The exit
    # code and the JSON shape keep their keys, key for key; `detail` is the
    # one key added, the sentence the plain form prints as its text. The
    # kinds the sentence names are built here; the page holds their forms.
    kinds = sorted(
        name for name, kind in artifacts.registry().kinds.items()
        if kind.id_re is not None and not kind.stem
    )
    detail = (
        f"vsdd path: {ident} is no identifier of an artifact kind or of an item; "
        f"identifiers exist for the kinds {', '.join(kinds)}, and for items the "
        "heading identifiers of their kind's files; a file of a kind with no "
        "identifier goes under the directory the task gives, as its method says, "
        "and vsdd path is not asked for it; their forms: vsdd path --help"
    )
    return Reply(
        ok=False,
        code=1,
        text=detail,
        data={"id": ident, "kind": "", "path": "", "exists": False, "detail": detail},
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
