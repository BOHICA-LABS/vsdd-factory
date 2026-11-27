"""``vsdd idea register`` (commands/idea-register.md).

The ``register`` stage of the ``discover`` scan mode. Each ``--idea-uri`` is
one candidate: the prelude's ``enc()`` of one JSON object with exactly
``title``, ``summary`` and ``score`` (a script writes no file and a clerk has
no stdin, so the candidates travel in arguments). The work is
``vsdd.state.registers``.
"""

from __future__ import annotations

import argparse
import json

from ..cli.dispatch import Command, Refuse, Reply, decode_text
from ..config import ConfigError
from ..hooks.policy import PolicyInvalid
from . import registers
from .artifacts import RegistryError
from .store import StoreCorrupt, StoreRefused

_LEAVING = (StoreRefused, StoreCorrupt, ConfigError, PolicyInvalid, RegistryError)


def _object_once(pairs):
    """The ``object_pairs_hook`` of the candidate reader: a key given twice is
    outside the grammar (5.4 (2)), which ``json.loads`` would otherwise hide
    by keeping the last value."""
    seen: dict = {}
    for key, value in pairs:
        if key in seen:
            raise _RepeatedKey(key)
        seen[key] = value
    return seen


class _RepeatedKey(Exception):
    def __init__(self, key: str):
        super().__init__(key)
        self.key = key


def _candidates(values: list[str]) -> list[dict]:
    decoded = []
    for value in values:
        text = decode_text(value)
        try:
            candidate = json.loads(text, object_pairs_hook=_object_once)
        except json.JSONDecodeError as exc:
            raise Refuse(f"--idea-uri {value!r} is not one JSON object: {exc}") from exc
        except _RepeatedKey as exc:
            raise Refuse(
                f"--idea-uri {value!r} repeats the key {exc.key!r}; "
                "a candidate holds each key exactly once"
            ) from exc
        decoded.append(candidate)
    return decoded


def _register(inv, args: argparse.Namespace) -> Reply:
    try:
        return Reply.of(
            registers.register_ideas(
                inv.root,
                _candidates(args.idea_uri),
                config=inv.config,
                wait=float(inv.wait) if inv.wait is not None else 3.0,
            )
        )
    except _LEAVING as exc:
        raise Refuse(str(exc)) from exc


COMMANDS = (
    Command(
        words=("idea", "register"),
        summary="write candidates into the idea registry; duplicates and cooldown removed",
        run=_register,
        needs="mounted",
        configure=lambda parser: parser.add_argument(
            "--idea-uri",
            action="append",
            required=True,
            help="one candidate: enc() of a JSON object (title, summary, score)",
        ),
    ),
)
