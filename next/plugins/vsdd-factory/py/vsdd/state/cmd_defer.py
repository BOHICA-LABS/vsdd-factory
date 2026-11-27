"""``vsdd defer add`` and ``vsdd defer list`` (commands/{defer-add,defer-list}.md).

The command registrations, the decoding of the free-text arguments and the
translation of the store's refusals into a :class:`Refuse` only: the work is
``vsdd.state.registers``. Free text travels percent-encoded; ``decode_text``
turns it back, so a title with no ``%`` passes unchanged and a literal ``%``
arrives as ``%25``.
"""

from __future__ import annotations

import argparse

from ..cli.dispatch import Command, Invocation, Refuse, Reply, decode_text
from ..config import ConfigError
from ..hooks.policy import PolicyInvalid
from . import registers
from .artifacts import RegistryError
from .store import StoreCorrupt, StoreRefused

_LEAVING = (StoreRefused, StoreCorrupt, ConfigError, PolicyInvalid, RegistryError)


def _wait(inv: Invocation) -> float:
    return float(inv.wait) if inv.wait is not None else 3.0


def _add(inv, args: argparse.Namespace) -> Reply:
    try:
        return Reply.of(
            registers.defer_add(
                inv.root,
                title=decode_text(args.title),
                target=decode_text(args.target),
                source=decode_text(args.source),
                severity=decode_text(args.severity),
                body=decode_text(args.body),
                slug=decode_text(args.slug),
                config=inv.config,
                wait=_wait(inv),
            )
        )
    except _LEAVING as exc:
        raise Refuse(str(exc)) from exc
    except Refuse as exc:
        raise Refuse(f"{exc}; write a literal % as %25, or pass the value through enc()") from exc


def _list(inv, _args: argparse.Namespace) -> Reply:
    try:
        _ = inv.config  # a configuration that does not load is a loud exit 2
        return Reply.of(registers.defer_list(inv.root))
    except _LEAVING as exc:
        raise Refuse(str(exc)) from exc


_ADD = "add an entry to the deferred-work register"
_LIST = "list the deferred-work register"

COMMANDS = (
    Command(
        words=("defer", "add"),
        summary=_ADD,
        run=_add,
        needs="mounted",
        configure=lambda parser: _configure_add(parser),
    ),
    Command(
        words=("defer", "list"),
        summary=_LIST,
        run=_list,
        needs="initialised",
    ),
)


def _configure_add(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--title", required=True, help="what is deferred (percent-encoded)")
    parser.add_argument("--target", default="unscheduled", help="a story, an epic or unscheduled")
    parser.add_argument("--source", default="", help="who asked for it")
    parser.add_argument("--severity", default="", help="how badly it hurts")
    parser.add_argument("--body", default="", help="the entry's body")
    parser.add_argument("--slug", default="", help="the file name, when the title will not make one")
