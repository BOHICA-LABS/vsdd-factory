"""The round fix-gate-release, WR-gate-sweep-F1-1: the judge of a row built
with ``shell=reports.shell(...)`` decides on the command text the lanes were
planned with, and the report the row's own command wrote survives its judge.
fix-gate-release-C1-1: the derivation is one per scope — a shipped row plans
two projects in one process and each judge decides on its own project."""

from __future__ import annotations

import json
import shlex

import pytest


def _audit_row():
    from vsdd.gates.checks import command_row, reports

    return command_row(
        "auditrow", "audit", lambda scope: "",
        shell=reports.shell("auditrow", "audit", "json"),
    )


def test_report_survives_its_judge(tmp_path):
    """A row built with ``shell=`` runs through the lanes and the judge in a
    scratch scope; the report its command wrote exists after the judge
    returned and holds what the command wrote."""
    source = tmp_path / "report-source.json"
    source.write_text(json.dumps({"lived": True}), encoding="utf-8")
    from tests.unit import wave_checks_project, wave_project
    from vsdd.gates import treejob
    from vsdd.gates.checks import command_row, reports

    ns = wave_checks_project.project(
        tmp_path, commands={"audit": f"cp {shlex.quote(str(source))} {{report}}"})
    check = command_row(
        "auditrow", "audit", lambda scope: "",
        shell=reports.shell("auditrow", "audit", "json"),
    )
    ctx = wave_project.job_context(ns.root, key=ns.scope.key)
    measured = treejob.run_checks(ctx, ns.scope, [check])
    assert measured.passed, measured.failures

    report = reports.path_of(ns.scope, "auditrow", "json")
    assert report.is_file(), "the report the command wrote survives its judge"
    assert json.loads(report.read_text(encoding="utf-8")) == {"lived": True}


def test_refused_shell_still_answers_the_usable_outcome(tmp_path):
    """The judge keeps the refused-command outcome: a command naming no
    placeholder fails the row with the problem line, nothing run."""
    from tests.unit import wave_checks_project, wave_project
    from vsdd.gates import treejob
    from vsdd.gates.checks import command_row, reports

    ns = wave_checks_project.project(
        tmp_path, commands={"audit": "cp somewhere-else/its.json"})  # no {report}
    check = command_row(
        "auditrow", "audit", lambda scope: "",
        shell=reports.shell("auditrow", "audit", "json"),
    )
    ctx = wave_project.job_context(ns.root, key=ns.scope.key)
    measured = treejob.run_checks(ctx, ns.scope, [check])
    assert measured.passed is False
    assert measured.failures == [
        "auditrow: commands.audit does not name {report}: put {report}, "
        "unquoted, where the command takes the path of its report"
    ], measured.failures
    assert measured.findings and measured.findings[0]["title"] == "commands.audit is not usable"


_UNSET = [
    "auditrow: commands.audit is not configured, and the check is due: "
    "set it in .factory/factory.toml"
]


@pytest.mark.parametrize("order", ("AB", "BA"))
def test_two_projects_one_process_the_unset_answers_not_configured(tmp_path, order):
    """One row run over two projects in one process: project A carries a
    working ``commands.audit``, project B leaves it unset. Whichever project
    went first, B's judge answers the not-configured line — never A's
    command text or A's report path (fix-gate-release-C1-1)."""
    source = tmp_path / "report-source.json"
    source.write_text(json.dumps({"lived": True}), encoding="utf-8")
    from tests.unit import wave_checks_project, wave_project
    from vsdd.gates import treejob

    check = _audit_row()

    def run(letter):
        ns = wave_checks_project.project(
            tmp_path / f"projet-{letter}",
            commands=({"audit": f"cp {shlex.quote(str(source))} {{report}}"}
                      if letter == "A" else None))
        ctx = wave_project.job_context(ns.root, key=ns.scope.key)
        return treejob.run_checks(ctx, ns.scope, [check])

    for letter in order:
        answer = run(letter)
        if letter == "A":
            assert answer.passed, answer.failures
        else:
            assert answer.failures == _UNSET, answer.failures
            assert answer.findings[0]["title"] == "commands.audit is not configured"


@pytest.mark.parametrize("order", ((0, 1), (1, 0)))
def test_plan_then_judge_decides_on_that_scope_record(tmp_path, order):
    """Plan A, plan B, judge A judges A's record and judge B B's, in either
    order of planning: A's text is a working ``cp`` to the report, B's plan
    records B's refused command (fix-gate-release-C1-1)."""
    source = tmp_path / "report-source.json"
    source.write_text(json.dumps({"lived": True}), encoding="utf-8")
    from tests.unit import wave_checks_project

    made = [
        wave_checks_project.project(
            tmp_path / "projet-a",
            commands={"audit": f"cp {shlex.quote(str(source))} {{report}}"}),
        wave_checks_project.project(tmp_path / "projet-b",
                                    commands={"audit": "true"}),
    ]
    check = _audit_row()
    planned = [check.commands(ns.scope) for ns in made]

    answer_a = check.judge(made[0].scope, {})
    assert answer_a.failures == ["auditrow: the command did not run"], answer_a
    repro = answer_a.findings[0]["repro"]
    assert "report-source.json" in repro, repro  # A's own command words
    assert str(made[0].root) in repro, repro

    answer_b = check.judge(made[1].scope, {})
    assert answer_b.failures == [
        "auditrow: commands.audit does not name {report}: put {report}, "
        "unquoted, where the command takes the path of its report"
    ], answer_b.failures

    # the plans answer per scope as well: A planned one command, B none
    assert len(planned[0]) == 1 and planned[0][0].shell.startswith("cp "), planned
    assert planned[1] == [], planned
