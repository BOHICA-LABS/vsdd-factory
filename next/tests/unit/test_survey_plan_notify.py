"""T22 of the survey-plan build: the notification (D12) — the channels, the
four variables never in the command text, and the loud failure."""

from __future__ import annotations

import time

from . import survey_plan_project as spp
from .state_fixtures import CYCLE

from vsdd.state.surveys.notify import notify

RECEIVED = {"command": None}


def _channel(root, channel: str, command: str) -> None:
    from tests.unit._repo import set_keys

    set_keys(root, "notify", channel=channel, command=command)


def _opened(summary: str) -> dict:
    return {"id": "spec", "kind": "spec", "summary": summary,
            "_cycle": CYCLE, "_session": "sess-notify-1"}


def _events(root):
    events = root / ".factory" / "local" / "events"
    if not events.is_dir():
        return []
    return sorted(path for path in events.rglob("*.jsonl"))


def _wait_for(predicate, seconds: float = 20.0) -> bool:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.2)
    return False


def test_t22_channel_none_sends_nothing(tmp_path):
    root = spp.make(tmp_path, with_cycle=False)
    notify(root, _opened("the specification is ready"), session="sess-notify-1")
    assert _events(root) == [] or not any(
        "notify" in path.read_text(encoding="utf-8") for path in _events(root)
    )


def test_t22_command_gets_the_variables_not_the_text(tmp_path, monkeypatch):
    root = spp.make(tmp_path, with_cycle=False)
    script = root / "notify-probe.sh"
    script.write_text(
        'printf "%s|%s|%s" "$VSDD_DECISION_ID" "$VSDD_DECISION_SUMMARY" '
        '"$VSDD_DECISION_PACKET" > "$VSDD_PROBE_OUT"\n',
        encoding="utf-8",
    )
    out_path = root / "probe-out.txt"
    _channel(root, "command", f'sh "{script}"')
    opened = _opened("sum($) with $(rm -rf /) tricks and `backticks`")
    monkeypatch.setenv("VSDD_PROBE_OUT", str(out_path))
    for name in ("VSDD_DECISION_ID", "VSDD_DECISION_SUMMARY",
                 "VSDD_DECISION_PACKET"):
        monkeypatch.delenv(name, raising=False)  # no leak in, none out
    notify(root, opened, session="sess-notify-1")
    assert _wait_for(lambda: out_path.exists())
    got = out_path.read_text(encoding="utf-8")
    ident, summary, packet = got.split("|", 2)
    assert ident == "spec"
    assert "$(rm -rf /)" in summary and "`backticks`" in summary
    assert packet.endswith("decisions/spec.md")


def test_t22_the_story_checkpoint_names_the_packet(tmp_path, monkeypatch):
    """The story checkpoint's own notification carries the run's cycle, so
    the packet path is real (the frame's checkpoint sets it too; this is the
    story path through ``_notify_channel``)."""
    from vsdd.state.checkpoint import _notify_channel
    from vsdd.state.runs import run_open

    root = spp.make(tmp_path, with_cycle=False)
    run = run_open(root, workflow="story", cycle=CYCLE, session="sess-notify-1",
                   stories=["S-1.01"])
    script = root / "notify-probe2.sh"
    script.write_text(
        'printf "%s" "$VSDD_DECISION_PACKET" > "$VSDD_PROBE_OUT"\n',
        encoding="utf-8",
    )
    out_path = root / "probe-packet.txt"
    _channel(root, "command", f'sh "{script}"')
    monkeypatch.setenv("VSDD_PROBE_OUT", str(out_path))
    for name in ("VSDD_DECISION_ID", "VSDD_DECISION_SUMMARY",
                 "VSDD_DECISION_PACKET"):
        monkeypatch.delenv(name, raising=False)
    opened = {"id": "blocked.S-1.01", "kind": "blocked",
              "summary": "the story waits"}
    _notify_channel(root, opened, run["id"])
    assert _wait_for(lambda: out_path.exists())
    packet = out_path.read_text(encoding="utf-8")
    assert packet.endswith(f"cycles/{CYCLE}/decisions/blocked.S-1.01.md"), packet


def test_t22_failing_command_is_notify_failed(tmp_path):
    root = spp.make(tmp_path, with_cycle=False)
    _channel(root, "command", "exit 3")
    notify(root, _opened("doomed"), session="sess-notify-1")
    assert _wait_for(lambda: _has_event(root, "notify.failed"))
    text = _event_text(root, "notify.failed")
    assert "exit 3" in text or "3" in text


def test_t22_an_unresolvable_events_directory_is_loud(tmp_path, monkeypatch):
    """The events directory is resolved before the worker starts; when it
    cannot be, notify.failed is logged and no worker starts — the worker
    without the events directory would exit in silence
    (WR-survey-plan-19, part 3)."""
    from tests.unit._repo import set_keys

    root = spp.make(tmp_path, with_cycle=False)
    script = root / "never-runs.sh"
    out_path = root / "probe-out.txt"
    script.write_text('printf run > "$VSDD_PROBE_OUT"\n', encoding="utf-8")
    set_keys(root, "notify", channel="command", command=f'sh "{script}"')
    monkeypatch.setenv("VSDD_PROBE_OUT", str(out_path))

    import vsdd.events

    def broken(root_arg):
        raise RuntimeError("no events directory from the test")

    monkeypatch.setattr(vsdd.events, "events_dir_for", broken)
    notify(root, _opened("unresolved"), session="sess-notify-1")
    assert _wait_for(lambda: _has_event(root, "notify.failed"))
    text = _event_text(root, "notify.failed")
    assert "events directory" in text, text
    assert not out_path.exists(), "no worker may start without an events dir"


def test_t22_the_workers_budget_is_a_minute(tmp_path):
    # The slow command's leg: the worker's own budget is 60 s, so the call
    # returns at once and the failure lands within the minute (D12).
    from vsdd.state.surveys.notify import NOTIFY_TIMEOUT

    assert NOTIFY_TIMEOUT == 60
    root = spp.make(tmp_path, with_cycle=False)
    started = time.monotonic()
    _channel(root, "command", "sleep 120")
    notify(root, _opened("slow"), session="sess-notify-1")
    assert time.monotonic() - started < 5  # detached: the call is quick


def test_t22_github_issue_is_not_built_but_loud(tmp_path):
    root = spp.make(tmp_path, with_cycle=False)
    _channel(root, "github-issue", "anything")
    notify(root, _opened("issue"), session="sess-notify-1")
    assert _wait_for(lambda: _has_event(root, "notify.failed"))
    text = _event_text(root, "notify.failed")
    assert "github-issue" in text


def _has_event(root, name: str) -> bool:
    return name in _event_text(root, name)


def _event_text(root, name: str) -> str:
    return "\n".join(
        path.read_text(encoding="utf-8") for path in _events(root)
    )
