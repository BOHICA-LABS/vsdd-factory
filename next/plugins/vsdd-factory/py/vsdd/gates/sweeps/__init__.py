"""The sweep checks of ``vsdd gate sweep`` (plan widen/wave-3/gate-sweep.md
3.4): one :class:`vsdd.gates.treejob.Check` per module, joined to the
sweep's table by one row line of ``vsdd.gates.gate_sweep.CHECKS``.

:data:`unmeasured` is the outcome of a check the sweep could not record: the
one failure line and the one finding the reader needs, in the shape every
row of the table shares.
"""

from __future__ import annotations

from .. import treejob

__all__ = ["unmeasured"]


def unmeasured(scope, check: str, line: str, *, repro: str) -> treejob.Outcome:
    """The outcome of a check whose sweep data cannot stand (3.4): one
    failure ``<check>: <line>``, one finding by ``treejob.finding`` —
    category ``integration``, level ``system``, owner ``devops``. The
    ``repro`` is a line a person pastes, built by ``checks.repro``."""
    text = f"{check}: {line}"
    return treejob.Outcome(
        failures=[text],
        findings=[
            treejob.finding(
                scope,
                check,
                title=f"the sweep could not record {check}",
                observed=text,
                repro=repro,
                clause="unmeasured",
                category="integration",
                level="system",
                owner="devops",
                expected=f"{check} answers sweep data that validates against "
                         "the sweep-data schema",
                suggestion="read the check's failure in the sweep's log at "
                           ".factory/local/evidence/sweep/",
            )
        ],
    )
