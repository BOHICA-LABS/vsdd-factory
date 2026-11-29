"""The report builder of ``vsdd doctor`` (plan doctor.md 3.1).

One builder, :func:`build`: keys on every path are ``state`` (a condition),
``root``, ``checks``, ``branches``, ``counts`` and ``shim``. Only a ``fail``
line makes exit 1 (D1); warnings and unmeasured lines are printed apart and
never change the exit.
"""

from __future__ import annotations

from . import shim as shim_module
from .table import SECTIONS, Env, run_checks

__all__ = ["EMPTY_COUNTS", "build", "install_report", "render", "section_of"]

#: The zero counts (3.1), one home for the report and the ``--install-shim``
#: path (WR-doctor-12).
EMPTY_COUNTS = {"ok": 0, "warn": 0, "fail": 0, "unmeasured": 0, "skipped": 0}

_EMPTY_COUNTS = EMPTY_COUNTS


def section_of(ident: str) -> str:
    """The section an id sits in: its first word when that is a section."""
    head, _, _rest = ident.partition(".")
    return head if head in SECTIONS else ""


def _counts_of(lines) -> dict:
    counts = dict(_EMPTY_COUNTS)
    for line in lines:
        counts[line.status] = counts.get(line.status, 0) + 1
    return counts


def install_report(condition: str, root: str, shim: dict) -> dict:
    """The 3.1 report of an ``--install-shim`` run, built here and not in the
    command (WR-doctor-12): no check ran, every count is zero."""
    return {
        "state": condition,
        "root": root,
        "checks": [],
        "branches": [],
        "counts": dict(EMPTY_COUNTS),
        "shim": dict(shim),
        "ok": True,
    }


def build(env: Env, checks=None) -> dict:
    """Run the table and answer the report object (3.1). ``checks`` defaults
    to the table; a test may hand a fixture table."""
    from . import table as table_module

    lines = run_checks(env, table_module.CHECKS if checks is None else checks)
    counts = _counts_of(lines)
    branches = []
    for line in lines:
        data = dict(getattr(line, "data", {}) or {})
        if "branch" in data:
            branches.append({
                "branch": str(data.get("branch", "")),
                "login": str(data.get("login", "")),
                "answer": str(data.get("answer", "unmeasured")),
                "reason": str(data.get("reason", "")),
            })
    target = shim_module.path_of(dict(env.environ))
    return {
        "state": env.condition,
        "root": str(env.root) if env.root is not None else "",
        "checks": [
            {
                "id": line.id,
                "section": section_of(line.id),
                "status": line.status,
                "summary": line.summary,
                "fix": line.fix,
                "data": dict(line.data or {}),
            }
            for line in lines
        ],
        "branches": branches,
        "counts": counts,
        "shim": {"path": str(target) if target is not None else "", "action": "none"},
        "ok": counts["fail"] == 0,
    }


def render(built: dict) -> str:
    """The text the command prints without ``--json`` (3.1): the ok lines
    (the skipped after them), then ``Warnings:`` for warn and unmeasured,
    then ``Failed:``, then the count line."""
    out: list = []
    checks = built.get("checks", [])
    passed = [one for one in checks if one["status"] in ("ok", "skipped")]
    warned = [one for one in checks if one["status"] in ("warn", "unmeasured")]
    failed = [one for one in checks if one["status"] == "fail"]
    for row in passed:
        _row_lines(out, row)
    if warned:
        out.append("Warnings:")
        for row in warned:
            _row_lines(out, row)
    if failed:
        out.append("Failed:")
        for row in failed:
            _row_lines(out, row)
    counts = {**_EMPTY_COUNTS, **built.get("counts", {})}
    out.append(
        "doctor: {ok} ok, {warn} warnings, {unmeasured} unmeasured, "
        "{fail} failed, {skipped} skipped".format(**counts)
    )
    return "\n".join(out) + "\n"


def _row_lines(out: list, row: dict) -> None:
    out.append(f"{row['status']} {row['id']}: {row['summary']}")
    if row.get("fix"):
        out.append(f"  fix: {row['fix']}")
