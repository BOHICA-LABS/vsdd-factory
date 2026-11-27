"""``vsdd discover collect`` (commands/discover-collect.md).

The ``collect`` stage of the ``discover`` scan mode: run each command
configured under ``[[discover.source]]`` and store its output under
``research/inputs/``. The budget is ``--wait`` when given, else
``registers.COLLECT_BUDGET``. The work is ``vsdd.state.registers.collect``.
"""

from __future__ import annotations

from ..cli.dispatch import Command, Refuse, Reply
from ..config import ConfigError
from ..hooks.policy import PolicyInvalid
from . import registers
from .artifacts import RegistryError
from .store import StoreCorrupt, StoreRefused

_LEAVING = (StoreRefused, StoreCorrupt, ConfigError, PolicyInvalid, RegistryError)


def _run(inv, _args) -> Reply:
    budget = float(inv.wait) if inv.wait is not None else registers.COLLECT_BUDGET
    try:
        return Reply.of(
            registers.collect(inv.root, config=inv.config, environ=inv.environ, budget=budget)
        )
    except _LEAVING as exc:
        raise Refuse(str(exc)) from exc


COMMANDS = (
    Command(
        words=("discover", "collect"),
        summary="run each configured feedback source and store its output",
        run=_run,
        needs="mounted",
    ),
)
