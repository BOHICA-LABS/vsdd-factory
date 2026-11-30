"""The sweep's spec-coherence check (plan gate-sweep.md, sentence 4, D5):
``vsdd gate spec --full``, as a caller that may not read the holdout class.

Due when the project has specification files (D1: ``digests.spec_file_set``).
The measure runs in the worker's process — the scope is read, never executed.
Its findings keep their owners and none is fixable, the set being locked
(D6): the row relays them as the sweep made them, valid against the finding
schema because the plan gate built them so.
"""

from __future__ import annotations

from ...state.store import root_of
from .. import treejob

__all__ = ["SPEC"]


def _due(scope) -> str:
    from ...state import digests

    if digests.spec_file_set(root_of(scope.root)):
        return ""
    return "the project holds no specification file"


def _judge(scope, ran) -> treejob.Outcome:
    from .. import gate_spec

    answer = gate_spec.measure(root_of(scope.root), "",
                               getattr(scope, "sweep_run", ""),
                               full=True, holdout=False)
    own = dict(answer.get("metrics") or {})
    metrics = {
        "files": own.get("files", 0),
        "warnings": own.get("warnings", 0),
        "walled": own.get("walled", 0),
        "findings_total": len(answer.get("findings") or []),
    }
    if answer.get("ok") is not True:  # 5.4 (2): judged by identity, not truthiness
        error = str(answer.get("error", "") or "the spec gate refused the measurement")
        return treejob.Outcome(failures=[f"spec: could not measure: {error}"],
                               metrics=metrics)
    failures = []
    if answer.get("passed") is not True:  # 5.4 (2): passed is True or the row fails
        failures = [f"spec: {line}" for line in answer.get("failures") or []]
        if not failures:
            failures = ["spec: the spec gate did not pass"]
    return treejob.Outcome(failures=failures,
                           findings=list(answer.get("findings") or []),
                           metrics=metrics)


def _no_commands(scope) -> list:
    """The check runs no command in the tree; the judge measures."""
    return []


SPEC = treejob.Check("spec", _due, _no_commands, _judge, fix_group="")
