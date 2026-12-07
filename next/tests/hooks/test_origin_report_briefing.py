"""The briefing's ``origin_refused`` line through the real runner (plan
widen/wave-4/origin-report.md 7, ``B::line``; RS P7). tb.

The events ride the event log, the problems the status object; the rendered
text is what a session start prints.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from tests.hooks import runner_helpers as helpers  # noqa: E402
from tests.hooks.runner_helpers import payload, run_hook  # noqa: E402

from tests.unit import origin_report_project as ORP  # noqa: E402

SESSION = "sess-origin-brief"


def _base(project: Path) -> dict:
    return {
        "VSDD_FACTORY_ROOT": str(project),
        "VSDD_EVENTS_DIR": str(ORP.events_dir_for(project)),
        "HOME": os.environ["HOME"],
    }


def _project(tmp_path, name: str = "brief-proj") -> Path:
    del name  # one project a test; the name keeps the scratch folders apart
    return helpers.make_project(tmp_path)


def _briefing(project: Path) -> str:
    code, out, err = run_hook(payload("SessionStart/startup.json"), "brief", env=_base(project))
    assert code == 0, err
    if not out.strip():
        return ""
    rendered = json.loads(out)["hookSpecificOutput"]
    return rendered["additionalContext"]


def _rule_errors(project: Path, rules: list[str]) -> None:
    from vsdd.events import EventLog

    log = EventLog(ORP.events_dir_for(project), SESSION)
    for rule in rules:
        for number in range(3):
            log.log("rule.error", "warn", rule=rule, detail=f"crash {number}")


@pytest.mark.origin_refused
def test_the_briefing_line(tmp_path):
    """Three refusals of one code: one ``Problem:`` line with the code, the
    count and the cut ``do``, inside the briefing's limits; two refusals
    make no line; a subagent reads no such line."""
    root = _project(tmp_path)
    text = _briefing(root)
    assert "Full report: /vsdd-factory:status" in text  # the runner is live
    assert "calls were refused" not in text

    for _ in range(2):
        ORP.refuse(root, SESSION, code="unjudged", command="gate red --run r-1")
    text = _briefing(root)
    assert "origin/unjudged" not in text

    ORP.refuse(root, SESSION, code="unjudged", command="gate red --run r-1")
    text = _briefing(root)
    lines = [line for line in text.splitlines() if "calls were refused as origin/" in line]
    assert len(lines) == 1, text
    assert "Problem: 3 calls were refused as origin/unjudged since " in lines[0]
    assert "Fix: " in lines[0]
    assert len(text) <= 1200 and len(text.splitlines()) <= 12

    # A subagent reads no briefing line of the refusals.
    code, out, err = run_hook(
        payload("SessionStart/startup.json") | {"agent_id": "agent_1"}, "brief",
        env=_base(root),
    )
    assert code == 0, err
    if out.strip():
        assert "calls were refused" not in out


@pytest.mark.origin_refused
def test_the_briefing_line_names_the_sessions_launch(tmp_path):
    """The briefing's fix for a repeated code of a session with an unread
    launch names the session it speaks of (WR-origin-report-C2-1), in the
    report's own words, through the real runner."""
    root = _project(tmp_path)
    for _ in range(3):
        ORP.refuse(root, SESSION, code="platform_unrecognised", workflow="ingest",
                   step="review-adversary", run="", agent_type="vsdd-factory:adversary")
    ORP.unread(root, SESSION, reason="script")
    text = _briefing(root)
    lines = [line for line in text.splitlines() if "calls were refused as origin/" in line]
    assert len(lines) == 1, text
    assert "Fix: The launch of session sess-origin-brief was not read (script 1)," in lines[0]
    assert "the launch was not at fault." in lines[0]


@pytest.mark.origin_refused
def test_the_line_survives_two_repeated_rules(tmp_path):
    """RS P7's first case: with two rules' repeated ``rule.error`` problems
    before it, the ``origin_refused`` line is in the briefing, whole."""
    root = _project(tmp_path)
    _rule_errors(root, ["hooks_selftest", "walls_write"])
    for _ in range(3):
        ORP.refuse(root, SESSION, code="unjudged", command="gate red --run r-1")
    text = _briefing(root)
    origin_lines = [
        line for line in text.splitlines() if "calls were refused as origin/" in line
    ]
    assert len(origin_lines) == 1, text
    assert "Fix: " in origin_lines[0]
    assert "Rules failing repeatedly:" in text


@pytest.mark.origin_refused
def test_ten_problems_and_the_object(tmp_path):
    """RS P7's second case: with ten other problems the briefing is inside
    its limits, holds the project, driver and Next lines, and ``vsdd
    status --json`` still lists ``origin_refused``."""
    root = _project(tmp_path, name="ten-problems")
    _rule_errors(root, [
        "rule_one", "rule_two", "rule_three", "rule_four", "rule_five",
        "rule_six", "rule_seven", "rule_eight", "rule_nine", "rule_ten",
    ])
    for _ in range(3):
        ORP.refuse(root, SESSION, code="unjudged", command="gate red --run r-1")
    text = _briefing(root)
    # The limits are the briefing's own (twelve lines, 1,200 characters); the
    # rule joins its standing lines behind it (ORCH-592, ORCH-670) under its
    # own ceiling, so the briefing is what stands before the first of them.
    import vsdd.rules.session_briefing as rule

    assert text.count(rule._STANDING) == 1, text
    brief = text.split("\n" + rule._STANDING)[0]
    assert len(brief.splitlines()) <= 12 and len(brief) <= 1200, brief
    assert len(text) <= rule.RULE_CEILING, len(text)
    assert text.splitlines()[0].startswith("vsdd-factory:"), text
    assert "Next:" in text

    from vsdd.cli import dispatch
    import io

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(root), "status", "--json"],
        stdout=out, stderr=err, stdin_tty=True,
        environ={"HOME": os.environ["HOME"],
                 "VSDD_EVENTS_DIR": str(ORP.events_dir_for(root))},
    )
    assert code == 0, err.getvalue()
    data = json.loads(out.getvalue())
    assert any(problem["code"] == "origin_refused" for problem in data["problems"])
