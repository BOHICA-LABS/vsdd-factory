"""The release gate's scan check (plan gate-release.md 3.6, D11): the
SARIF report ``commands.scan_report`` names (``sarif:<path>`` inside the
measured tree), judged by exit and by the severe results against the
baseline's ``scan`` part.

A result is severe when its SARIF ``level`` is ``error`` — a level absent or
outside the four strings takes the rule's ``defaultConfiguration.level`` (the
rule named by ``ruleId``, or by ``ruleIndex``), else ``warning`` (5.4, plan
4) — and with a baseline only a new severe result fails;
``wave-checks``' ``read_sarif`` is the one reader of the identities and
``baseline.judge_findings`` the one comparison. A report that cannot be
read at all leaves the exit code deciding, and a baseline in ``ids`` mode
fails (D11). The report is an artifact of the tree: a tracked one is the
3.9 line, and a stale untracked one is unlinked before the command runs
(5.3). One finding a severe result (D6); the result carries at most 12 of
them, the rest counted."""

from __future__ import annotations

import json
from pathlib import Path

from ...state.store import root_of
from .. import baseline as bl
from .. import treejob
from . import repro

__all__ = ["CHECK", "severe", "ScanError"]

_FOUR = ("error", "warning", "note", "none")


class ScanError(ValueError):
    """The report cannot be parsed for its levels (5.4): no result is
    judged, the exit code decides."""


def _levels(path) -> list:
    """The resolved level of every result, in the order ``read_sarif``
    yields them: the result's ``level`` when it is one of the four strings,
    else the rule's ``defaultConfiguration.level`` — the rule named by
    ``ruleId`` or by ``ruleIndex`` — else ``warning``."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ScanError(str(exc)) from exc
    if not isinstance(data, dict) or not isinstance(data.get("runs"), list):
        raise ScanError("the report holds no runs")
    levels: list = []
    for run in data["runs"]:
        by_id, by_index = _rules_of(run)
        for result in (run or {}).get("results") or []:
            if not isinstance(result, dict):
                raise ScanError("a result is not an object")
            levels.append(_resolved_level(result, by_id, by_index))
    return levels


def _rules_of(run) -> tuple:
    """The driver's rules as ``{id: level}`` and ``[level, ...]``: the one
    reading of ``defaultConfiguration.level``, by ``ruleId`` and
    ``ruleIndex`` alike (5.4)."""
    driver = ((run or {}).get("tool") or {}).get("driver") or {}
    by_id: dict = {}
    by_index: list = []
    for rule in driver.get("rules") or []:
        level = ((rule or {}).get("defaultConfiguration") or {}).get("level", "")
        by_index.append(str(level) if isinstance(rule, dict) else "")
        if isinstance(rule, dict) and rule.get("id"):
            by_id[str(rule["id"])] = str(level)
    return by_id, by_index


def _resolved_level(result: dict, by_id: dict, by_index: list) -> str:
    level = result.get("level")
    if isinstance(level, str) and level in _FOUR:
        return level
    rule = result.get("ruleId")
    if isinstance(rule, str) and rule in by_id and by_id[rule] in _FOUR:
        return by_id[rule]
    index = result.get("ruleIndex")
    if isinstance(index, int) and not isinstance(index, bool) \
            and 0 <= index < len(by_index) and by_index[index] in _FOUR:
        return by_index[index]
    return "warning"


def _severe_results(report, tree) -> list:
    """The read_sarif findings whose result is severe (5.4): the file is
    read by ``baseline.read_sarif`` — the one home of the identities, with
    the tree the line hashes are read in — and the levels by
    :func:`_levels`, result for result. A report either reader refuses is
    :class:`ScanError` or :class:`bl.ReportError`: no readable report."""
    rows = bl.read_sarif(report, tree)
    levels = _levels(report)
    if len(levels) != len(rows):  # the two readers disagree: loud, never silent
        raise ScanError("the report's results cannot be lined up with its findings")
    return [(row, level) for row, level in zip(rows, levels) if level == "error"]


def severe(path) -> frozenset:
    """The ``(tool, rule)`` pairs with a severe result; a pair once per
    result, collapsed here. Only an unreadable report is refused; an absent
    file answers nothing."""
    if not Path(path).is_file():
        return frozenset()
    try:
        results = _severe_results(path, Path(path).parent)
    except (bl.ReportError, ScanError):
        return frozenset()
    return frozenset((row.tool, row.rule) for row, _level in results)


def _due(scope) -> str:
    if not scope.config.command("scan"):
        return "commands.scan is not configured"
    return ""


def _report(scope):
    """The report path inside the measured tree, from
    ``commands.scan_report`` (D11); ``None`` when the key is unset or not a
    path inside the tree — then the exit decides."""
    relative = bl.sarif_relative(scope.config, "scan_report")
    if not relative:
        return None
    return Path(str(scope.tree)) / relative


def _commands(scope) -> list:
    shell = scope.config.command("scan")
    if not shell:
        return []
    report = _report(scope)
    if report is not None and report.is_file() and not _tracked(scope, report):
        # a stale report of an earlier run is dropped, but never a tracked
        # file (5.3 (c): the scan report is unlinked only when untracked)
        try:
            report.unlink()
        except OSError:
            pass
    return [treejob.Cmd("scan", shell)]


def _tracked(scope, report) -> bool:
    """Whether ``git ls-files --error-unmatch`` holds the report: a tracked
    report is never read (5.3 (a), 3.9)."""
    from ...state.store import StoreRefused, git

    try:
        relative = Path(report).relative_to(Path(scope.tree))
        git(scope.tree, "ls-files", "--error-unmatch", "--", str(relative))
    except (StoreRefused, ValueError, OSError):
        return False
    return True


def _part(scope):
    # at a member the baseline is the member's (the widening's
    # WR-hub-gates-SO-1); the base shape stands in a single project
    repo = str(getattr(scope, "repo", "") or "")
    try:
        record = bl.load(root_of(scope.root), scope.cycle, repo=repo) if repo \
            else bl.load(root_of(scope.root), scope.cycle)
    except bl.BaselineError:
        return None  # strict: each severe result fails (D9's rule, D11)
    if record is None:
        return None
    return record.parts.get("scan")


def _judge(scope, ran) -> treejob.Outcome:
    entry = ran.get("scan")
    code = entry.code if entry is not None else -1
    part = _part(scope)
    report = _report(scope)
    failures: list[str] = []
    findings: list[dict] = []
    results: list = []
    readable = False
    if report is not None and report.is_file() and not _tracked(scope, report):
        try:
            results = _severe_results(report, scope.tree)
            readable = True
        except (bl.ReportError, ScanError):
            readable = False  # no readable report: the exit decides (D11)
    if report is not None and _tracked(scope, report):
        # 3.9, run in its test: the report is an artifact of the tree
        line = (f"scan: the report {report.relative_to(Path(scope.tree))} is tracked: "
                f"untrack it (git rm --cached "
                f"{report.relative_to(Path(scope.tree))}) and run the gate again")
        return _one(scope, entry, line, "tracked", "the scan report is tracked")
    if readable:
        if part is not None:
            now = [row.identity for row, _level in results] \
                if part.mode == "ids" else None
            verdict = bl.judge_findings(part, exit_code=code, now=now)
        else:
            verdict = None
        if code != 0 and (verdict is None or verdict.failed):
            failures.append(f"scan: commands.scan failed (exit {code})")
        new_results = results
        if verdict is not None and part is not None and part.mode == "ids":
            new_ids = {str(one) for one in verdict.new}
            new_results = [(row, level) for row, level in results
                           if row.identity in new_ids]
        for row, _level in new_results:
            line = f"scan: {row.tool} reports {row.rule} at critical or high"
            failures.append(line)
            findings.append(treejob.finding(
                scope, "scan", title=f"{row.tool} {row.rule} is severe",
                observed=line,
                repro=repro("at", where=entry.cwd, shell=scope.config.command("scan"))
                if entry is not None else scope.config.command("scan"),
                clause=f"severe:{row.tool}:{row.rule}",
                category="security", level="integration", owner="implementer",
                path=_result_path(row, scope),
                expected=f"{row.tool} {row.rule} is inherited from the baseline or fixed",
                suggestion="triage the finding, or fix what it reports",
            ))
        if not failures:
            return treejob.Outcome(metrics={"severe": len(results)})
        return treejob.Outcome(
            failures=failures, findings=findings,
            metrics={"severe": len(results), "new": len(findings)},
        )
    # No readable report (the key unset, the file absent or outside the
    # grammars): the exit decides (D11); a baseline in ids mode fails.
    if part is not None and part.mode == "ids":
        verdict = bl.judge_findings(part, exit_code=code, now=None)
        if verdict.failed:
            failures.append("scan: the baseline holds scan findings and no readable report")
    if code != 0:
        failures.append(f"scan: commands.scan failed (exit {code})")
    if not failures:
        return treejob.Outcome(metrics={"severe": 0})
    made_finding = treejob.finding(
        scope, "scan", title="the scan report cannot be read",
        observed=failures[0],
        repro=repro("at", where=entry.cwd, shell=scope.config.command("scan"))
        if entry is not None else scope.config.command("scan"),
        clause="unreadable", category="integration", level="integration",
        owner="implementer",
        expected="commands.scan exits 0 with a readable SARIF report",
        suggestion="read the report at .factory/local/tmp/")
    return treejob.Outcome(failures=failures, findings=[made_finding])


def _one(scope, entry, line: str, clause: str, title: str) -> treejob.Outcome:
    made_finding = treejob.finding(
        scope, "scan", title=title, observed=line,
        repro=repro("at", where=entry.cwd, shell=scope.config.command("scan"))
        if entry is not None else scope.config.command("scan"),
        clause=clause, category="spec", level="spec",
        owner="architect",
        expected="the scan report is an untracked artifact of the tree",
        suggestion="untrack the report, or point commands.scan_report outside git",
    )
    return treejob.Outcome(failures=[line], findings=[made_finding])


def _result_path(row, scope) -> str:
    """The result's file when it is in the tree, else the project
    configuration (plan 3.6). ``row.path`` is worktree-relative as the SARIF
    reader answered it."""
    if row.path and (Path(str(scope.tree)) / row.path).exists():
        return row.path
    return ".factory/factory.toml"


CHECK = treejob.Check("scan", _due, _commands, _judge, fix_group="integration")
