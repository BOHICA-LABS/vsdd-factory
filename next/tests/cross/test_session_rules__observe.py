"""The seam between ``session-rules`` and ``observe`` (wave-1 ORDER 6, P11;
plan 7.2, T13).

The promise: ``lifecycle-log`` writes ``agent.start`` and ``agent.stop``
through ``Ctx.log``, with ``session_id``, ``agent_type``, ``agent_id``
(non-empty for a subagent) and ``cwd``; the names hang from
``H/model.py``'s ``EVENT_AGENT_START`` and ``EVENT_AGENT_STOP``. This test
fires a ``SubagentStart`` and a ``SubagentStop`` of one
``vsdd-factory:implementer`` — a caller every wave 1 gate passes, its
``last_assistant_message`` set — through the real hook runner in a factory
project, then asks ``events durations``: the pair meets, one row.

First runs when ``observe`` stands on a stack with ``session-rules`` below
it; on the bare trunk the lifecycle rule is not there yet. Break: the
lifecycle rule not writing ``agent_id`` loses the row — durations pair on
``(session_id, agent_id)`` — and this test fails.
"""

from __future__ import annotations

import json
from pathlib import Path

from tests.hooks import runner_helpers
from vsdd.cli import dispatch
from vsdd.hooks import model
from vsdd.observe import queries

CALLER = "vsdd-factory:implementer"
AGENT_ID = "agent-1"
SESSION = "sess_cross_observe"


def _fire(runner_root: Path, event: str, extra: dict, tmp_path: Path):
    """One lifecycle call through the real runner."""
    payload = runner_helpers.payload(
        "SubagentStop/step.json",
        hook_event_name=event,
        session_id=SESSION,
        agent_id=AGENT_ID,
        agent_type=CALLER,
        cwd=str(runner_root),
        last_assistant_message="the step's summary, long enough to be worth recording",
    )
    payload.pop("story", None)
    payload.update(extra)
    # VSDD_FACTORY_ROOT is what the runner reads to find the project
    # (main.py's _run_guarded); without it the runner returns 0 inert and
    # logs nothing. The whole registry runs (plan T13, ORDER.md 7's rule 1)
    # — this caller passes every gate — so the call is measured the way a
    # real session is, no row picked by hand: a hand-built entry tuple is
    # not what the runner takes, and one row cannot measure P11's
    # blocked-stop half.
    code, out, err = runner_helpers.run_hook(
        payload,
        "notify",
        env={"VSDD_FACTORY_ROOT": str(runner_root), "HOME": str(tmp_path)},
    )
    assert code in (0, 1), (event, code, err)


def test_agent_pair_meets_in_durations(tmp_path, monkeypatch):
    monkeypatch.delenv("VSDD_EVENTS_DIR", raising=False)
    runner_root = runner_helpers.make_project(tmp_path)
    _fire(runner_root, "SubagentStart", {}, tmp_path)
    _fire(runner_root, "SubagentStop", {}, tmp_path)
    events_dir = runner_root / ".factory" / "local" / "events"
    assert events_dir.is_dir(), "the runner wrote no log at all"
    lines = [
        json.loads(line)
        for file in sorted(events_dir.glob("*.jsonl"))
        for line in file.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    starts = [event for event in lines if event["type"] == "agent.start"]
    stops = [event for event in lines if event["type"] == "agent.stop"]
    assert starts and stops, lines
    for event in starts + stops:
        assert event["session_id"] == SESSION
        assert event["agent_type"] == CALLER
        assert event["agent_id"] == AGENT_ID  # non-empty for a subagent
        assert event["cwd"] == str(runner_root)

    # the tool's answer: the pair is one duration row
    import io

    sink = io.StringIO()
    code = dispatch.main(
        ["-C", str(runner_root), "events", "durations", "--json"],
        cwd=str(runner_root),
        environ={"HOME": str(tmp_path), "PATH": ""},
        stdout=sink,
        stderr=sink,
        stdin_tty=True,
    )
    assert code == 0, sink.getvalue()
    payload = json.loads(sink.getvalue())
    rows = [row for row in payload["rows"] if row["agent_type"] == CALLER]
    assert len(rows) == 1, payload["rows"]
    assert rows[0]["agent_id"] == AGENT_ID and rows[0]["session_id"] == SESSION
    assert rows[0]["seconds"] >= 0.0


def test_the_two_names_are_the_models():
    """The tie of section 4: the queries' spellings are the model's."""
    assert queries.AGENT_START == model.EVENT_AGENT_START
    assert queries.AGENT_STOP == model.EVENT_AGENT_STOP
