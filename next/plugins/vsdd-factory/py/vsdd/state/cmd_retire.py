"""``vsdd retire <path>`` (commands/retire.md).

Deletes one file in a class that allows deletion and refuses anywhere else;
the one route a shell deletion inside the state directory has. The work is
``vsdd.state.registers.retire``; this module resolves the path against the
start directory and translates the store's refusals into a ``Refuse``; a
relative path whose first component is ``.factory`` is read against the
project root when the start directory holds no such file.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from ..cli.dispatch import Command, Refuse, Reply
from ..config import ConfigError
from ..hooks.policy import PolicyInvalid
from . import registers
from .artifacts import RegistryError
from .store import StoreCorrupt, StoreRefused

_LEAVING = (StoreRefused, StoreCorrupt, ConfigError, PolicyInvalid, RegistryError)


def _run(inv, args: argparse.Namespace) -> Reply:
    given = Path(args.path)
    if not given.is_absolute():
        relative = given
        given = inv.start / given  # one path, relative to the start directory
        if not given.exists() and relative.parts and relative.parts[0] == ".factory":
            # The printed paths are relative to the project root: a call from
            # below the root reads one there when the start directory holds
            # no such file (WR-skills-authoring-F13).
            given = inv.root / relative
    try:
        return Reply.of(
            registers.retire(
                inv.root,
                given,
                config=inv.config,
                wait=float(inv.wait) if inv.wait is not None else 3.0,
            )
        )
    except _LEAVING as exc:
        raise Refuse(str(exc)) from exc


COMMANDS = (
    Command(
        words=("retire",),
        summary="delete one file in the deferred or research class",
        run=_run,
        needs="mounted",
        configure=lambda parser: parser.add_argument(
            "path", help="the file to delete, relative to the start directory"
        ),
    ),
)
