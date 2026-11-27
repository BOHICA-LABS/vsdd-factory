"""``vsdd new``: stamp an artifact skeleton with the next free identifier
(command:new). One syntax: ``vsdd new <kind> [<name>] [<key>=<value> ...]``
(D7). The unminted file exists is the negative answer (exit 1); every
refusal is a usage error (exit 2) that writes nothing."""

from __future__ import annotations

from ..cli.dispatch import Command, Reply, Refuse, decode_text

_DEFERRED_ITEM_MESSAGE = (
    "add a deferred item with: vsdd defer add --title <text>"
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
    if kind == "deferred-item":
        raise Refuse(_DEFERRED_ITEM_MESSAGE)
    return kind, name, given


def _run(inv, args) -> Reply:
    from . import catalogue
    from .artifacts import ArtifactError
    from .store import StoreBusy

    kind, name, given = _split(list(args.tokens))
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
