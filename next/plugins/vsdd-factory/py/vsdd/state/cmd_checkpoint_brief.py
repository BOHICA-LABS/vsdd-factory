"""The ``vsdd checkpoint brief`` command ([[command:checkpoint-brief]];
plan survey-plan.md 3.3).

Takes no run and opens the cycle and the ``brief`` decision; the longest
word match resolves ``("checkpoint", "brief")`` here, ahead of the plain
``("checkpoint",)`` command.
"""

from __future__ import annotations

from ..cli.dispatch import Command, Refuse, Reply
from .store import schema_of

_SUMMARY = "open the cycle and the brief decision when the draft is ready (no run)"


def _run(inv, args) -> Reply:
    from .callers import caller
    from .store import root_of
    from .surveys.brief import open_brief

    root = root_of(inv.root)
    session = ""
    if inv.caller_key:
        marker = caller(inv.caller_key, project=root)
        session = str((marker or {}).get("session_id", "") or "")
    output = open_brief(root, session=session)
    problems = _violations(output)
    if problems:
        raise Refuse("the checkpoint object fails its schema: " + "; ".join(problems))
    return Reply.of(output, 0 if output.get("ok") else 1)


def _violations(output: dict) -> list[str]:
    from ..schema import validate
    from .store import registry

    return [
        str(problem)
        for problem in validate(output, schema_of("checkpoint-result"), registry())[:5]
    ]


COMMANDS = (
    Command(
        words=("checkpoint", "brief"),
        summary=_SUMMARY,
        run=_run,
        needs="initialised",
        output="checkpoint-result",
        failure={"status": "failed", "next": {"kind": "human", "command": "", "args": {}}},
    ),
)
