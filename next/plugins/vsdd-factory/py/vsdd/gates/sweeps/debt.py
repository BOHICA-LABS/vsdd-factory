"""The sweep's debt check (plan gate-sweep.md, sentence 4, D6): the figure
of ``vsdd report debt``, in the worker's process.

Always due: a sweep without ``--only`` is never empty. The check never fails
on debt — debt is what the sweep reports, not a fault — it fails only when
the report cannot be read (a closure record that does not parse or fails its
schema, 5.1 h), and then its figure is the zero one.
"""

from __future__ import annotations

from ...state.store import StoreCorrupt, StoreRefused, root_of
from .. import treejob

__all__ = ["DEBT", "figure"]


def figure(report: dict) -> dict:
    """The sweep's figure of a debt report (sentence 4): ``units_read``; the
    sums of the waiver and advisory rows' counts; the distinct inherited
    flaky tests; the baseline records — one row of
    :data:`vsdd.state.registers.DEBT_ROWS` each, the four named by
    sentence 4 as they are counted there, any row the register gains as its
    number of rows (plan 4, 5.4 (2); WR-gate-sweep-11)."""
    from ...state import registers

    out = {"units_read": int(report.get("units_read", 0) or 0)}
    for key, _reader in registers.DEBT_ROWS:
        rows = list(report.get(key) or [])
        if key in ("waivers", "advisories"):
            out[key] = sum(int(row.get("count", 0) or 0) for row in rows)
        elif key == "flaky":
            tests: set = set()
            for row in rows:
                tests.update(str(one) for one in row.get("tests") or [])
            out[key] = len(tests)
        else:
            out[key] = len(rows)
    return out


def _judge(scope, ran) -> treejob.Outcome:
    from ...state import registers

    try:
        report = registers.debt_report(root_of(scope.root))
    except (StoreRefused, StoreCorrupt) as exc:
        code = getattr(exc, "code", "") or "corrupt"
        return treejob.Outcome(failures=[f"debt: {code}: {exc}"], metrics=figure({}))
    return treejob.Outcome(metrics=figure(report))


def _due(scope) -> str:
    return ""


def _no_commands(scope) -> list:
    """The check runs no command in the tree; the judge measures."""
    return []


DEBT = treejob.Check("debt", _due, _no_commands, _judge, fix_group="")
