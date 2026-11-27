"""``vsdd report debt`` (commands/report-debt.md).

The derived report of waivers, advisory findings, flaky inherited tests and
the debt a baseline recorded, all read from closure records. Writes nothing.
The work is ``vsdd.state.registers.debt_report``; this module forces the
configuration to load, so an invalid ``factory.toml`` is a loud exit 2.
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
    try:
        _ = inv.config  # a configuration that does not load is a loud exit 2
        return Reply.of(registers.debt_report(inv.root))
    except _LEAVING as exc:
        raise Refuse(str(exc)) from exc


COMMANDS = (
    Command(
        words=("report", "debt"),
        summary="report the waivers, advisory findings, flaky tests and baseline debt",
        run=_run,
        needs="initialised",
    ),
)
