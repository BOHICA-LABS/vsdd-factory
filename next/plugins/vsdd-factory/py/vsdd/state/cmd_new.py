"""``vsdd new``: stamp an artifact skeleton with the next free identifier
(command:new). One syntax: ``vsdd new <kind> [<name>] [<key>=<value> ...]``
(D7). The unminted file exists is the negative answer (exit 1); every
refusal is a usage error (exit 2) that writes nothing."""

from __future__ import annotations

from ..cli.dispatch import Command, Reply, Refuse, decode_text

_DEFERRED_ITEM_MESSAGE = (
    "add a deferred item with: vsdd defer add --title <text>"
)

#: The kinds _split refuses however the registry's rows read: one place for
#: _split's refusal and _usage's list, so the usage never names a kind
#: ``new`` then refuses (WB-catalogue-6).
_REFUSED_KINDS = ("deferred-item",)


def _usage() -> str:
    """The help form of a raw command (finding WB-catalogue-6): ``vsdd new
    --help`` answers this and exit 0, where without it the kind ``--help``
    is refused and exit 2. The form is the spec page's (commands/new.md);
    the kinds are the registry's own, those whose row a stamp stamps and
    _split does not refuse: a template to stamp and, minted, an ``id`` cell
    to mint from."""
    from . import artifacts

    kinds = sorted(
        name
        for name, row in artifacts.registry().kinds.items()
        if row.template
        and not (row.mint and row.id_re is None)
        and name not in _REFUSED_KINDS
    )
    return (
        "usage: vsdd new <kind> [<name>] [<key>=<value> ...]"
        "\n\n"
        "stamps an artifact skeleton with the next free identifier; the"
        " unminted file exists is the negative answer (exit 1), every"
        " refusal a usage error (exit 2) that writes nothing."
        "\n\nthe kinds the registry lets new make:\n"
        "  " + ", ".join(kinds) +
        "\na deferred item is added with: vsdd defer add --title <text>\n"
    )


def _split(words: list[str]) -> tuple[str, str, dict[str, str]]:
    if not words:
        raise Refuse("new needs a kind; the kinds are those of the registry")
    kind = words[0]
    rest = words[1:]
    name = ""
    if rest and "=" not in rest[0]:
        name = rest[0]
        rest = rest[1:]
    given: dict[str, str] = {}
    for pair in rest:
        key, sep, value = pair.partition("=")
        if not sep or not key:
            raise Refuse(f"{pair!r} is not a key=value pair")
        if key in given:
            raise Refuse(f"{key}: given twice")
        # D7: a value is percent-encoded free text; a malformed escape is a
        # refusal here, before anything is stamped.
        given[key] = decode_text(value)
    if kind in _REFUSED_KINDS:
        raise Refuse(_DEFERRED_ITEM_MESSAGE)
    return kind, name, given


def _run(inv, args) -> Reply:
    from . import catalogue
    from .artifacts import ArtifactError
    from .store import StoreBusy

    # The raw command reads its own first token (WB-catalogue-6): --help and
    # -h are a usage text at exit 0, not a kind; --json carries the usage in
    # its "usage" cell, so the reply holds data and not text alone.
    tokens = list(args.tokens)
    if tokens and tokens[0] in ("--help", "-h"):
        text = _usage()
        return Reply(code=0, text=text, data={"usage": text})

    kind, name, given = _split(tokens)
    try:
        stamped = catalogue.stamp(
            inv.root, kind, name=name, values=given, config=inv.config
        )
    except ArtifactError as exc:
        raise Refuse(str(exc)) from None
    except StoreBusy:
        raise Refuse("the state is busy; run the same command again") from None
    created = bool(stamped["created"])
    return Reply(
        ok=created,
        code=0 if created else 1,
        data=stamped,
        text=f"{stamped['path']}\n",
    )


COMMANDS = (
    Command(
        words=("new",),
        summary="stamp an artifact skeleton with the next free identifier",
        run=_run,
        needs="mounted",
        raw=True,
    ),
)
