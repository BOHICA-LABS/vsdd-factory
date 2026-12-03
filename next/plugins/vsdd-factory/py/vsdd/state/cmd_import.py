"""The ``vsdd import`` command (plan 3.1): the conversion of pre-1.0 state
in place. A dry run is ordinary; the real import is person only, like
``init --fresh``, because it rewrites the state tree."""

from __future__ import annotations

import argparse

from .callers import caller as read_caller
from ..cli.dispatch import Command, Invocation, Refuse, Reply
from .store import StoreCorrupt
from .imports.apply import ImportRefused, run

__all__ = ["COMMANDS"]


def _configure(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--dry-run", action="store_true", help="plan and report, write only the report"
    )
    parser.add_argument(
        "--auto-allow",
        choices=("off", "core", "extended"),
        default="off",
        help="the auto-allow scope written into the new configuration (default off)",
    )


def _caller_of(invocation: Invocation) -> tuple[dict | None, bool]:
    """The call's caller, read the dispatcher's way (state/callers.py):
    ``caller(inv.caller_key, project=inv.root)``, once, and nothing reads
    ``os.environ``. The project is the root the dispatcher found, or --
    the import may run before any project root of its own is found, on the
    legacy layout -- the invocation's start directory, where the state's
    mount stands. The boolean says the call carried a key at all: a key
    set whose marker cannot be read is fail closed -- the import withholds
    every old path name (fix-import-titles-C1-1), never a person's run it
    cannot prove."""
    key = invocation.caller_key
    if not key:
        return None, False
    project = invocation.root if invocation.root is not None else invocation.start
    try:
        return read_caller(key, project=project), True
    except StoreCorrupt:
        return None, True


def _run(invocation: Invocation, args: argparse.Namespace) -> Reply:
    if not args.dry_run:
        invocation.require_person("import")
    caller, keyed = _caller_of(invocation)
    try:
        result = run(
            invocation.start,
            dry_run=bool(args.dry_run),
            auto_allow=args.auto_allow,
            caller=caller,
            keyed=keyed,
        )
    except ImportRefused as exc:
        raise Refuse(str(exc)) from None
    ok = result.get("state") != "blocked"
    return Reply(ok=ok, data=result, code=0 if ok else 1)


COMMANDS = (
    Command(
        words=("import",),
        summary="convert pre-1.0 state in place (the real import: a person)",
        run=_run,
        configure=_configure,
        needs="none",
    ),
)
