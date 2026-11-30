"""The sweep's collect check (plan gate-sweep.md, sentence 4, D5):
``vsdd discover collect`` with its default budget, in the worker's process.

Due when a ``[[discover.source]]`` is configured. The collection's environment
is the configured-command environment (``jobs.command_env``): a source sees
no ``VSDD_*`` name. A failed source fails the check, with the collection's
own error line.
"""

from __future__ import annotations

from ...state.store import root_of
from .. import treejob

__all__ = ["COLLECT"]


def _due(scope) -> str:
    if scope.config.get("discover", "source"):
        return ""
    return "no [[discover.source]] is configured"


def _judge(scope, ran) -> treejob.Outcome:
    from .. import jobs
    from ...state import registers

    root = root_of(scope.root)
    answer = registers.collect(
        root,
        config=scope.config,
        environ=jobs.command_env(root, scope.config),
        budget=registers.COLLECT_BUDGET,
    )
    metrics = {
        "state": str(answer.get("state", "")),
        "files": list(answer.get("files") or []),
        "sources": list(answer.get("sources") or []),
    }
    if answer.get("ok") is not True:  # 5.4 (2): judged by identity, not truthiness
        error = str(answer.get("error", "") or "the collection failed")
        return treejob.Outcome(failures=[f"collect: {error}"], metrics=metrics)
    return treejob.Outcome(metrics=metrics)


def _no_commands(scope) -> list:
    """The check runs no command in the tree; the judge measures."""
    return []


COLLECT = treejob.Check("collect", _due, _no_commands, _judge, fix_group="")
