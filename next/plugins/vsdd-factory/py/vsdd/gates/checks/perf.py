"""The release gate's perf check (plan gate-release.md 3.6, D13): the
benchmarks of ``commands.bench`` measured at the head and compared with the
same command at the cycle's base. Lower is better; a benchmark fails when
``head * 100 > base * (100 + perf.regression_pct)``, judged exactly
(:class:`fractions.Fraction` all the way, plan 4).

The reference is primed before the lanes: :func:`reference` runs the
command once at the base in a detached worktree and keeps its report in
``evidence_dir(root, "_base")``, named for the base commit and the command
text, so two heads of a cycle share one base run and a changed command
measures again. ``GR.work`` calls it and hangs the answer on the scope;
the judge never runs a command. A reference run that fails or is killed
fails perf with the base run's last output line and keeps nothing (D13).
"""

from __future__ import annotations

import hashlib
import shlex
from fractions import Fraction
from pathlib import Path

from ...state.store import root_of, safe_segment, write_via_tmp
from .. import treejob
from . import bench, reports, repro
from .mutation import PLACEHOLDER

__all__ = ["Reference", "CHECK", "reference"]

_TMP = ".factory/local/tmp"

_DEFAULT_PCT = Fraction(10)


class Reference:
    """The primed answer of the base run: the values, or the line the job
    answers perf with when the reference cannot be had (D13)."""

    def __init__(self, values=None, error: str = ""):
        self.values = values or {}
        self.error = error


def reference(ctx, scope) -> dict:
    """The benchmarks at ``scope.base``. Raises :class:`ReferenceError` —
    the line is the base run's last output line, or the report's fault —
    and the caller makes it perf's failure (D13)."""
    from ...state import worktrees
    from ...state.gate_evidence import evidence_dir

    shell = scope.config.command("bench")
    if not shell:
        return {}
    root = root_of(scope.root)
    digest = hashlib.sha256(shell.encode("utf-8")).hexdigest()[:16]
    kept = evidence_dir(root, "_base") / f"{scope.base[:12]}.{digest}.bench"
    if kept.is_file():
        try:
            return bench.read(kept)
        except bench.BenchError:
            pass  # a kept report outside the grammar: measure again
    with worktrees.detached(root, scope.base, f"bench-{safe_segment(scope.key)}",
                            repo=scope.repo) as tree:
        report = Path(tree) / _TMP / f"{safe_segment(scope.key)}.bench.json"
        report.parent.mkdir(parents=True, exist_ok=True)  # the detached tree is fresh
        output = root / _TMP / f"{safe_segment(scope.key)}.bench-base.out"
        done = ctx.run(shell.replace(PLACEHOLDER, shlex.quote(str(report))),
                       cwd=Path(tree), output=output)
        if done.returncode != 0:
            raise ReferenceError(_last_line(output))
        try:
            values = bench.read(report)
        except bench.BenchError as exc:
            raise ReferenceError(str(exc)) from exc
        try:
            write_via_tmp(kept, report.read_bytes())
            _prune_old(evidence_dir(root, "_base"))
        except OSError:
            pass
    return values


class ReferenceError(Exception):
    """The base run failed or its report is outside the grammar."""


def _last_line(output) -> str:
    try:
        text = Path(output).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return "the reference run gave no output"
    lines = [one for one in text.splitlines() if one.strip()]
    return lines[-1] if lines else "the reference run gave no output"


def _prune_old(directory) -> None:
    """Base reports older than ``state.retain_runs_days`` go: the green
    gate's pruner is the one home of the rule, and the directory is the
    same ``evidence/_base`` the green gate keeps its base reports in."""
    from .. import gatelib

    gatelib.retain_old_base_reports(directory)


def _due(scope) -> str:
    if not scope.config.command("bench"):
        return "commands.bench is not configured"
    return ""


def _commands(scope) -> list:
    made = reports.placed(scope, "perf", "bench", "json")
    if made.problem or not made.shell:
        return []  # the judge answers the grammar, loud
    # the shared tree, in table order (D3): no benchmark runs beside another
    # command — an OWN tree would race the shared lane's proofs and fuzz
    return [treejob.Cmd("perf", made.shell, tree=treejob.SHARED)]


def _regressions(head: dict, base: dict, pct: Fraction) -> list:
    """The judged benchmarks and the failure lines, in name order (D13)."""
    judged: dict = {}
    failures: list[str] = []
    for name in sorted(head):
        value = head[name]
        if name not in base:
            judged[name] = {"head": float(value), "verdict": "new"}  # recorded, not judged
            continue
        judged[name] = {"head": float(value), "base": float(base[name]), "verdict": "ok"}
        if value * 100 > base[name] * (100 + pct):
            judged[name]["verdict"] = "regressed"
            failures.append(
                f"perf: benchmark {name} ran at {float(value):g} at the head and at "
                f"{float(base[name]):g} at the base, over the budget of {float(pct):g} percent"
            )
    for name in sorted(set(base) - set(head)):
        judged[name] = {"base": float(base[name]), "verdict": "gone"}
        failures.append(f"perf: benchmark {name} ran at the base and not at the head: "
                        "keep it, or a person waives the finding")
    return judged, failures


def _judge(scope, ran) -> treejob.Outcome:
    made = reports.placed(scope, "perf", "bench", "json", drop=False)
    if made.problem:
        return treejob.Outcome(
            failures=[made.problem],
            findings=[treejob.finding(
                scope, "perf", title="commands.bench names no report",
                observed=made.problem,
                repro=repro("config", root=root_of(scope.root)),
                clause="placeholder", category="spec", level="spec", owner="architect",
                expected="commands.bench names {report} where its report path goes",
                suggestion="put {report}, unquoted, where the command takes the report path",
            )],
        )
    primed = getattr(scope, "bench_reference", None)
    if primed is None:
        # Loud, never silent: the worker primes the reference before the
        # lanes; a judge without one is a defect of the caller.
        return treejob.Outcome(
            failures=["perf: the reference run did not happen: run the gate again"],
        )
    if primed.error:
        return treejob.Outcome(
            failures=[primed.error],
            findings=[treejob.finding(
                scope, "perf", title="the base benchmarks cannot be measured",
                observed=primed.error,
                repro=f"the command at the base, in .worktrees/_tmp-bench-{safe_segment(scope.key)}",
                clause="reference", category="performance", level="integration",
                owner="implementer",
                expected="commands.bench runs at the base as it runs at the head",
                suggestion="read the base run's output at .factory/local/tmp/",
            )],
        )
    entry = ran.get("perf")
    code = entry.code if entry is not None else -1
    try:
        head = bench.read(made.path)
    except bench.BenchError as exc:
        line = f"perf: {exc}" if code != -1 else f"perf: the command did not run: {exc}"
        return treejob.Outcome(
            failures=[line],
            findings=[treejob.finding(
                scope, "perf", title="the benchmark report cannot be read",
                observed=line,
                repro=repro("at", where=entry.cwd, shell=made.shell)
                if entry is not None else made.shell,
                clause="report", category="performance", level="integration",
                owner="implementer",
                expected="commands.bench writes a JSON array of name and value at {report}",
                suggestion="read the run's output at .factory/local/tmp/",
            )],
        )
    try:
        pct = Fraction(repr(float(scope.config.get("perf", "regression_pct"))))
    except KeyError:
        pct = _DEFAULT_PCT
    judged, failures = _regressions(head, primed.values, pct)
    metrics = {"benchmarks": judged}
    if not failures:
        return treejob.Outcome(metrics=metrics)
    gone = next((name for name, row in judged.items() if row.get("verdict") == "gone"), "")
    finding = treejob.finding(
        scope, "perf",
        title="a benchmark of the base did not run at the head" if gone
        else "benchmarks regressed beyond the budget",
        observed=failures[0],
        repro=repro("at", where=entry.cwd, shell=made.shell)
        if entry is not None else made.shell,
        clause=f"bench:{gone or _first_regressed(judged)}",
        category="performance", level="integration", owner="implementer",
        expected="every benchmark of the base runs at the head within the budget",
        suggestion="make it faster, or a person waives the finding",
    )
    return treejob.Outcome(failures=failures, findings=[finding], metrics=metrics)


def _first_regressed(judged: dict) -> str:
    return next((name for name, row in judged.items() if row.get("verdict") == "regressed"), "")


CHECK = treejob.Check("perf", _due, _commands, _judge, fix_group="integration")
