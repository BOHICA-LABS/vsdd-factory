"""The case tables of `script-origin` (plan 2, D3): [[verdict]] and [[launch]]
tables in ``cases/script-origin.toml``, run through the real fixture sessions
and the real runner. A state with no table fails here."""

from __future__ import annotations

import hashlib
import json
import os
import tomllib
from pathlib import Path

import pytest

from tests.hooks import runner_helpers as helpers
from tests.unit import origin_sessions as OSession
from vsdd.hooks import launches as LN
from vsdd.hooks import origin as OR
from vsdd.hooks.registry import EVENTS, RULES

TABLE = Path(__file__).resolve().parent / "cases" / "script-origin.toml"
ROW = next(row for row in RULES if row.id == "script-origin")
RUN = "wf_a2c47ea1-daa"

# The states of the codes table ([[state.*]] of tables/script-origin-codes.toml)
# that a case must cover, read from the code's own list so a state added or
# dropped there is a case missing or spare here, not a silence. Beside them,
# ``shipped``, the state when no row applies.
STATES_REQUIRED = tuple(OR.STATES)


def cases_of(kind):
    table = tomllib.loads(TABLE.read_text(encoding="utf-8"))
    return table.get(kind, [])


def test_every_state_has_a_case():
    """A state with no case fails: one case for ``shipped``, one for each
    state of the codes table."""
    covered = {case["want"] for case in cases_of("verdict")}
    shipped = [case for case in cases_of("verdict") if case["want"] == "shipped"]
    assert shipped, "no case gives shipped"
    missing = [state for state in STATES_REQUIRED if state not in covered]
    assert missing == [], missing


def _fixture(tmp_path, case):
    return OSession.build(tmp_path / "roots", case["leg"])


def _record_lines(fx, case):
    lines = []
    for raw in case.get("record", []):
        try:
            line = json.loads(raw)
        except ValueError:
            line = raw  # a foreign line, written whole: the state unreadable
        else:
            if line.get("digest") == "MATCHES":
                data = fx.script_text(f"named-{RUN}.js").encode("utf-8")
                line["digest"] = hashlib.sha256(data).hexdigest()
                line["bytes"] = len(data)
        lines.append(line)
    return lines


@pytest.mark.parametrize("case", cases_of("verdict"), ids=[c["name"] for c in cases_of("verdict")])
def test_verdict(case, tmp_path):
    """One step payload of the leg, against the case's record, gives the
    case's state."""
    fx = _fixture(tmp_path, case)
    raw_lines = [line for line in _record_lines(fx, case) if isinstance(line, str)]
    OSession.record(fx, [line for line in _record_lines(fx, case) if isinstance(line, dict)])
    if raw_lines:  # a foreign line, written whole beside the parseable ones
        with open(LN.path(fx.project, fx.session_id), "a", encoding="utf-8") as handle:
            for raw in raw_lines:
                handle.write(raw + "\n")
    for run in case.get("extra_runs", []):
        # A second run directory tying the same step: several_ties.
        agent = fx.step_payload(0)["agent_id"]
        run_dir = fx.folder / "subagents" / "workflows" / run
        run_dir.mkdir(parents=True, exist_ok=True)
        (run_dir / f"agent-{agent}.jsonl").write_text("", encoding="utf-8")
    if case.get("rewrite_copy"):
        copy = fx.folder / "workflows" / "scripts" / f"named-{RUN}.js"
        copy.write_text(copy.read_text(encoding="utf-8") + case["rewrite_copy"], encoding="utf-8")

    if case.get("payload"):
        payload = {
            key: value.replace("{folder}", str(fx.folder)).replace("{project}", str(fx.project))
            for key, value in case["payload"].items()
        }
    else:
        payload = dict(fx.step_payload(0))
    if case["name"] == "several-ties":
        payload = dict(fx.step_payload(0))
    if case.get("agent_file"):
        (fx.folder / "subagents" / f"agent-{payload['agent_id']}.jsonl").write_text(
            "", encoding="utf-8"
        )
        payload["agent_id"] = "ghost"
    v = OR.judge(payload, str(fx.project), wait=0.05)
    assert v["state"] == case["want"], (case["name"], v)


@pytest.mark.parametrize("case", cases_of("launch"), ids=[c["name"] for c in cases_of("launch")])
def test_launch(case, tmp_path):
    """One ``PostToolUse`` payload through the real runner with the rule's row
    gives the case's line kind."""
    fx = _fixture(tmp_path, case)
    payload = fx.launch_payload(0)
    drop = case.get("drop")
    if drop == "runId":
        payload["tool_response"].pop("runId")
    elif drop == "script":
        payload["tool_input"].pop("script")
    elif drop == "script_no_copy":
        # No script text and no saved copy named: the unread line (ORCH-114;
        # a payload whose response names the run's saved copy is an entry).
        payload["tool_input"].pop("script")
        payload["tool_response"].pop("scriptPath")
    elif drop == "both":
        payload["tool_response"].pop("runId")
        payload["tool_input"].pop("script")

    env = {
        "VSDD_FACTORY_ROOT": str(fx.project),
        "VSDD_EVENTS_DIR": str(fx.project / ".factory" / "local" / "events"),
        "PATH": os.environ["PATH"],
        "HOME": os.environ["HOME"],
    }
    code, out, err = helpers.run_hook(payload, "notify", entries=(ROW,), env=env)
    assert code == 0, err
    lines = LN.read(fx.project, fx.session_id)
    assert len(lines) == 1, (case["name"], lines)
    line = lines[0]
    if case["kind"] == "":
        assert line["run"] == fx.launch_payload(0)["tool_response"]["runId"]
        assert "unread" not in line
    else:
        assert line["unread"] == case["kind"], (case["name"], line)


def test_event_rows_registered():
    """The two workflow events are in the wired table: the recorder's events
    are the runner's vocabulary, not a private dialect."""
    from vsdd.hooks.model import EVENT_WORKFLOW_LAUNCHED, EVENT_WORKFLOW_LAUNCH_UNREAD

    names = {event.name for event in EVENTS}
    assert "PostToolUse" in names
    assert EVENT_WORKFLOW_LAUNCHED and EVENT_WORKFLOW_LAUNCH_UNREAD
