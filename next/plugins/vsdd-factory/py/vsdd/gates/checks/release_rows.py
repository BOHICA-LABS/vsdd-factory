"""The release gate's rows beyond the commands and the formal checks (plan
gate-release.md 3.6): ``coverage`` (D10: no gate measures coverage), ``docs``
and ``ui`` as configured commands, and ``mutation`` — ``wave-checks``' check
with its judge wrapped over the baseline's ``mutation`` part (RG3 Q11).
``command_row``'s failing-command finding takes the row's category and
owner; the defaults are unchanged (3.7)."""

from __future__ import annotations

from ...state.store import root_of
from .. import baseline as bl
from .. import treejob
from . import command_row, repro
from . import mutation

__all__ = ["COVERAGE", "DOCS", "UI", "MUTATION"]


def _coverage_due(scope) -> str:
    try:
        floors = scope.config.get("coverage", "min")
    except KeyError:
        floors = {}
    if floors:
        return ""  # due: the row then fails, loudly (D10)
    return "no coverage floor is set"


def _coverage_commands(scope) -> list:
    return []  # no gate measures coverage (D10); the judge fails with the remedy


def _coverage_judge(scope, ran) -> treejob.Outcome:
    line = ("coverage: coverage.min is set and coverage is not measured yet: "
            "remove the floor")
    made = treejob.finding(
        scope,
        "coverage",
        title="coverage is not measured",
        observed=line,
        repro=repro("config", root=root_of(scope.root)),
        clause="not-built",
        category="coverage",
        level="spec",
        owner="architect",
        expected="coverage is measured against coverage.min, or no floor is set",
        suggestion="remove the coverage.min floor until a unit measures coverage",
    )
    return treejob.Outcome(failures=[line], findings=[made])


COVERAGE = treejob.Check("coverage", _coverage_due, _coverage_commands, _coverage_judge,
                         fix_group="coverage")

def _docs_due(scope) -> str:
    if not scope.config.command("docs_check"):
        return "commands.docs_check is not configured"
    return ""


DOCS = command_row("docs", "docs_check", _docs_due, category="docs",
                   owner="technical-writer")


def _ui_due(scope) -> str:
    if _project_ui(scope):
        return ""
    for unit in scope.stories:
        if unit.get("ui") is True:
            return ""
    return "the project and no story of the cycle has ui"


def _project_ui(scope) -> bool:
    data = getattr(scope.config, "data", {})
    if isinstance(data, dict):
        return (data.get("project") or {}).get("ui") is True
    return False


UI = command_row("ui", "ui_check", _ui_due)


def _mutation_judge(scope, ran) -> treejob.Outcome:
    """``mutation.CHECK``'s judge wrapped (RG3 Q11): with a baseline whose
    ``mutation`` part is in ``ids``, a failing module whose identity the
    part holds is inherited and does not fail the release.
    ``baseline.judge_findings`` is the one comparison — the failing
    module's identity now, judged against the part, by module name. On
    ``BaselineError``, or with the part in ``exit`` or ``none``, or with no
    baseline, ``wave-checks``' judgment stands."""
    from ...state.store import root_of as _root

    answer = mutation.CHECK.judge(scope, ran)
    if not answer.failures:
        return answer
    # at a member the baseline is the member's (the widening's
    # WR-hub-gates-SO-1); the base shape stands in a single project
    repo = str(getattr(scope, "repo", "") or "")
    try:
        record = bl.load(_root(scope.root), scope.cycle, repo=repo) if repo \
            else bl.load(_root(scope.root), scope.cycle)
    except bl.BaselineError:
        record = None
    part = record.parts.get("mutation") if record is not None else None
    if part is None or part.mode != "ids":
        return answer
    rows = (answer.metrics or {}).get("modules") or {}
    now = [f"{name} {row.get('detected', 0)}/{row.get('valid', 0)}"
           for name, row in rows.items() if isinstance(row, dict)]
    verdict = bl.judge_findings(part, exit_code=0, now=now)
    new_ids = {bl.ident(one) for one in verdict.new}
    failures: list = []
    findings: list = []
    made_of = list(answer.findings) + [None] * (len(answer.failures) - len(answer.findings))
    for line, made in zip(answer.failures, made_of):
        module = _module_of_finding(made)
        row = rows.get(module) if module else None
        if row is not None:
            # the module's identity now, through the one comparison: a
            # failure the part holds at this score is inherited (RG3 Q11)
            identity = f"{module} {row.get('detected', 0)}/{row.get('valid', 0)}"
            if bl.ident(identity) not in new_ids:
                continue
        failures.append(line)
        if made is not None:
            findings.append(made)
    return treejob.Outcome(
        failures=failures, findings=findings, flaky=answer.flaky,
        metrics=answer.metrics,
    )


def _module_of_finding(made) -> str:
    """The module a finding names: the clause ``mutation.CHECK``'s judge
    put in ``spec_ref`` (``kill-rate:<module>`` or ``unscored:<module>``)."""
    if not isinstance(made, dict):
        return ""
    clause = str(made.get("spec_ref", ""))
    for head in ("kill-rate:", "unscored:"):
        if clause.startswith(head):
            return clause[len(head):]
    return ""


MUTATION = treejob.Check(
    "mutation",
    mutation.CHECK.due,
    mutation.CHECK.commands,
    _mutation_judge,
    fix_group=mutation.CHECK.fix_group,
)
