"""The late close-out round co-tests-late-2's hook-side test: the
failed-flush line, with the ``compaction`` rule itself logging the event
(finding WR-status-10, the tb::lines case the owner record calls missing).
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from tests.hooks import runner_helpers as helpers  # noqa: E402
from tests.hooks.runner_helpers import payload, run_hook  # noqa: E402


def _base(project: Path, extra: dict | None = None) -> dict:
    environment = {
        "VSDD_FACTORY_ROOT": str(project),
        "VSDD_EVENTS_DIR": str(project / ".factory" / "local" / "events"),
        "HOME": os.environ["HOME"],
    }
    environment.update(extra or {})
    return environment


def _event_types(project: Path) -> list[str]:
    events = project / ".factory" / "local" / "events"
    types = []
    for path in sorted(events.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                types.append(json.loads(line).get("type", ""))
    return types


def test_the_compaction_rule_logs_a_failed_flush_and_the_briefing_carries_it(tmp_path):
    """tb::lines: the ``compaction`` rule runs on ``PreCompact`` with a flush
    that fails for real — the project's state directory is no git mount, so
    ``commits.flush`` answers ``partial`` ("the state directory is not
    mounted on the state branch") — and logs ``compaction.flush_failed``
    itself; the next ``SessionStart`` briefing for the same session carries
    D6's line, naming the error. No synthetic event file is written: the
    rule logs through the real event log. (Finding WR-status-10; break: the
    failed-flush line dropped from the briefing's sources, the row
    briefing-flush-failed-line of co_tests_late_2_breaks.json.)"""
    project = helpers.make_project(tmp_path)
    code, out, err = run_hook(payload("PreCompact/manual.json"), "brief", env=_base(project))
    assert code == 0, err
    # the compaction rule's own instruction rides plain stdout (mode notify)
    # and names the failed flush
    assert "The state flush before this compaction failed" in out, out
    assert "not mounted on the state branch" in out, out
    types = _event_types(project)
    assert "compaction.start" in types, types
    assert "compaction.flush_failed" in types, types

    # the next session start for the same session carries the line
    code, out, err = run_hook(payload("SessionStart/compact.json"), "brief", env=_base(project))
    assert code == 0, err
    text = json.loads(out)["hookSpecificOutput"]["additionalContext"]
    assert "The state flush before the last compaction failed" in text, text
    assert "not mounted on the state branch" in text, text
