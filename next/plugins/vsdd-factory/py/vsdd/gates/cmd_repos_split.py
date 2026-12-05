"""The ``vsdd repos split`` command (plan widen/wave-5 hub-run.md 3.2).

The thin wrapper every gate command is: it refuses what a caller causes
(exit 2, the usage class), hands the work to :func:`vsdd.gates.repos.split`,
validates the answer against the ``repos-split-result`` schema and prints
it. ``repos split`` takes no argument and no option.
"""

from __future__ import annotations

from ..cli.dispatch import Command, Refuse, Reply
from . import repos

_SUMMARY = "make a member repository for every active subsystem's repo and append its [[repo]] entry"


def _run(inv, _args) -> Reply:
    result = repos.split(inv.root)
    if not result.get("ok"):
        # 3.2's table: every refusal of the split is the checked answer,
        # exit 1, the M-text naming its remedy; the dispatcher answers a
        # stray argument itself (exit 2).
        return Reply.of(result, 1)
    _validate(result)
    return Reply.of(result, 0)


def _validate(result: dict) -> None:
    from ..schema import validate
    from ..state.store import _registry, schema_of

    problems = validate(result, schema_of("repos-split-result"), _registry())
    if problems:
        raise Refuse(
            "the repos split result fails its schema: "
            + "; ".join(str(one) for one in problems[:5])
        )


COMMANDS = (
    Command(
        words=("repos", "split"),
        summary=_SUMMARY,
        run=_run,
        needs="mounted",
        output="repos-split-result",
    ),
)
