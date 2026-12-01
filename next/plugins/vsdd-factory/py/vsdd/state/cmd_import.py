"""The ``vsdd import`` command (plan 3.1): the conversion of pre-1.0 state
in place. A dry run is ordinary; the real import is person only, like
``init --fresh``, because it rewrites the state tree."""

from __future__ import annotations

import argparse

from ..cli.dispatch import Command, Invocation, Refuse, Reply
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


def _run(invocation: Invocation, args: argparse.Namespace) -> Reply:
    if not args.dry_run:
        invocation.require_person("import")
    try:
        result = run(invocation.start, dry_run=bool(args.dry_run), auto_allow=args.auto_allow)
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
