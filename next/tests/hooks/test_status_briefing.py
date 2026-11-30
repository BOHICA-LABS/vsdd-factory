"""The session-briefing rule through the real runner (plan
widen/wave-2/status.md 3.6, D6). tb."""

from __future__ import annotations

import json
import os
import time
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


def _contexts(project: Path, source_payload: str, extra: dict | None = None) -> dict:
    code, out, err = run_hook(
        payload(source_payload), "brief", env=_base(project, extra)
    )
    assert code == 0, err
    rendered = json.loads(out)
    return rendered["hookSpecificOutput"]


def test_one_additional_context_per_source(tmp_path):
    project = helpers.make_project(tmp_path)
    for name, source in (
        ("SessionStart/status-resume.json", "resume"),
        ("SessionStart/status-clear.json", "clear"),
        ("SessionStart/status-fork.json", "fork"),
        ("SessionStart/startup.json", "startup"),
        ("SessionStart/compact.json", "compact"),
    ):
        rendered = _contexts(project, name)
        text = rendered["additionalContext"]
        assert "Full report: /vsdd-factory:status" in text
        if source == "compact":
            assert text.splitlines()[0] == (
                "Context was compacted. This briefing is computed from disk and is current."
            )
            text = text.split("vsdd-factory:", 1)[1] and "vsdd-factory:" + text.split("vsdd-factory:", 1)[1]
        assert "vsdd-factory:" in text, (name, text)


def test_a_subagent_gets_nothing(tmp_path):
    project = helpers.make_project(tmp_path)
    sub = payload("SessionStart/startup.json") | {"agent_id": "agent_1"}
    code, out, err = run_hook(sub, "brief", env=_base(project))
    assert code == 0, err
    # no context at all reaches a subagent: silence, or no additionalContext
    if out.strip():
        rendered = json.loads(out)
        assert not rendered.get("hookSpecificOutput", {}).get("additionalContext")


def test_ceiling_keeps_the_first_line(tmp_path, monkeypatch):
    project = helpers.make_project(tmp_path)
    import vsdd.rules.session_briefing as rule

    monkeypatch.setattr(rule, "RULE_CEILING", 120)
    code, out, err = run_hook(
        payload("SessionStart/startup.json"), "brief", env=_base(project)
    )
    assert code == 0, err
    text = json.loads(out)["hookSpecificOutput"]["additionalContext"]
    assert len(text) <= 120
    assert text.splitlines()[0].startswith("vsdd-factory:")


def test_rule_lines_when_there_is_something_to_say(tmp_path):
    project = helpers.make_project(tmp_path)
    events = project / ".factory" / "local" / "events"
    events.mkdir(parents=True, exist_ok=True)
    day = time.strftime("%Y-%m-%d", time.gmtime())
    stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    start = json.dumps(
        {"v": 1, "ts": stamp, "type": "compaction.start", "severity": "info",
         "session_id": "sess_9f83ab", "trigger": "manual"}
    )
    failed = json.dumps(
        {"v": 1, "ts": stamp, "type": "compaction.flush_failed", "severity": "error",
         "session_id": "sess_9f83ab", "trigger": "manual", "error": "disk full"}
    )
    (events / f"{day}.jsonl").write_text(start + "\n" + failed + "\n", encoding="utf-8")
    rendered = _contexts(project, "SessionStart/compact.json")
    text = rendered["additionalContext"]
    assert "The state flush before the last compaction failed" in text
    assert "disk full" in text
    assert "compaction.done" in _event_types(project)


def _event_types(project: Path) -> list[str]:
    events = project / ".factory" / "local" / "events"
    types = []
    for path in sorted(events.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                types.append(json.loads(line).get("type", ""))
    return types


def test_another_session_line_and_unwritable_log(tmp_path):
    project = helpers.make_project(tmp_path)
    events = project / ".factory" / "local" / "events"
    events.mkdir(parents=True, exist_ok=True)
    day = time.strftime("%Y-%m-%d", time.gmtime())
    stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    line = json.dumps(
        {"v": 1, "ts": stamp, "type": "session.start", "severity": "info",
         "session_id": "sess_other"}
    )
    (events / f"{day}.jsonl").write_text(line + "\n", encoding="utf-8")
    rendered = _contexts(project, "SessionStart/startup.json")
    text = rendered["additionalContext"]
    assert "Another session started in this project" in text
    assert "sess_other" in text
    # D6's fourth line: the unwritable log is said out loud. The events path
    # names a file, so the same call's ctx.log answers False (finding
    # WR-status-10, B21; the round-1 VSDD_LOG_READONLY switch exists nowhere).
    blocker = project / ".factory" / "local" / "not-a-directory"
    blocker.write_text("x\n", encoding="utf-8")
    rendered = _contexts(project, "SessionStart/startup.json",
                         {"VSDD_EVENTS_DIR": str(blocker)})
    assert "The event log is not writable." in rendered["additionalContext"]


def test_the_rule_logs_session_start(tmp_path):
    project = helpers.make_project(tmp_path)
    _contexts(project, "SessionStart/startup.json")
    types = _event_types(project)
    assert "session.start" in types


def test_auto_allow_scope_line_when_configured(tmp_path):
    """D6's first line: the scope, only when configured and not off."""
    project = helpers.make_project(tmp_path)
    config = project / ".factory" / "factory.toml"
    config.write_text(
        'schema = 1\n[hooks.rules.auto-allow]\nscope = "core"\n', encoding="utf-8"
    )
    rendered = _contexts(project, "SessionStart/startup.json")
    assert "The auto-allow scope is core." in rendered["additionalContext"]
    # and with the scope off, the line is absent
    config.write_text(
        'schema = 1\n[hooks.rules.auto-allow]\nscope = "off"\n', encoding="utf-8"
    )
    rendered = _contexts(project, "SessionStart/startup.json")
    assert "The auto-allow scope" not in rendered["additionalContext"]


def test_a_raising_briefing_reaches_the_fallback(tmp_path, monkeypatch):
    """tb::crash: a briefing that raises is the runner's fallback, never a
    swallowed fault and an empty session start (finding WR-status-5)."""
    project = helpers.make_project(tmp_path)
    import vsdd.state.status_report as report

    def exploding(*_a, **_k):
        raise RuntimeError("the briefing exploded")

    monkeypatch.setattr(report, "briefing", exploding)
    code, out, err = run_hook(
        payload("SessionStart/startup.json"), "brief", env=_base(project)
    )
    assert code == 0, err
    rendered = json.loads(out)
    text = rendered["hookSpecificOutput"]["additionalContext"]
    assert "could not run" in text  # FALLBACK_TEXT: the fault is announced


def test_the_ceiling_bounds_the_whole_text(tmp_path, monkeypatch):
    """RULE_CEILING cuts the joined text — the runner lines share the budget
    with the briefing's: this session's failed flush carries a 3,000
    character error, so the joined text is far over the patched ceiling and
    is cut (finding WR-status-5)."""
    project = helpers.make_project(tmp_path)
    events = project / ".factory" / "local" / "events"
    events.mkdir(parents=True, exist_ok=True)
    day = time.strftime("%Y-%m-%d", time.gmtime())
    stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    start = json.dumps(
        {"v": 1, "ts": stamp, "type": "compaction.start", "severity": "info",
         "session_id": "sess_9f83ab", "trigger": "manual"}
    )
    failed = json.dumps(
        {"v": 1, "ts": stamp, "type": "compaction.flush_failed", "severity": "error",
         "session_id": "sess_9f83ab", "error": "e" * 3_000}
    )
    (events / f"{day}.jsonl").write_text(start + "\n" + failed + "\n", encoding="utf-8")
    import vsdd.rules.session_briefing as rule

    monkeypatch.setattr(rule, "RULE_CEILING", 600)
    code, out, err = run_hook(
        payload("SessionStart/compact.json"), "brief", env=_base(project)
    )
    assert code == 0, err
    text = json.loads(out)["hookSpecificOutput"]["additionalContext"]
    assert len(text) <= 600, len(text)
    assert text.splitlines()[0].startswith(("vsdd-factory:", "Context was compacted."))
    assert "e" * 100 not in text  # the over-budget runner line is cut whole


def test_the_compaction_trigger_comes_from_this_session(tmp_path):
    """compaction.done carries the trigger of THIS session's newest
    compaction.start, never another session's newer one (finding
    WR-status-5)."""
    project = helpers.make_project(tmp_path)
    events = project / ".factory" / "local" / "events"
    events.mkdir(parents=True, exist_ok=True)
    day = time.strftime("%Y-%m-%d", time.gmtime())

    def write(session_id, ts, trigger):
        event = {"v": 1, "ts": ts, "type": "compaction.start", "severity": "info",
                 "session_id": session_id, "trigger": trigger}
        with (events / f"{day}.jsonl").open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event) + "\n")

    ours = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 10))
    write("sess_9f83ab", ours, "manual")
    newer = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    write("sess_other", newer, "automatic")  # newer, but another session's
    _contexts(project, "SessionStart/compact.json")
    done = [
        json.loads(line)
        for path in sorted(events.glob("*.jsonl"))
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and json.loads(line).get("type") == "compaction.done"
    ]
    assert done, "the compact source logs compaction.done"
    assert done[-1]["trigger"] == "manual"


def test_another_sessions_flush_is_not_this_sessions_news(tmp_path):
    """The failed-flush line reads this session's compaction events only
    (finding WR-status-5)."""
    project = helpers.make_project(tmp_path)
    events = project / ".factory" / "local" / "events"
    events.mkdir(parents=True, exist_ok=True)
    day = time.strftime("%Y-%m-%d", time.gmtime())
    stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    def write(session_id, kind, ts=None, **extra):
        event = {"v": 1, "ts": ts or stamp, "type": kind, "severity": "info",
                 "session_id": session_id, **extra}
        with (events / f"{day}.jsonl").open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event) + "\n")

    write("sess_A", "compaction.start", trigger="manual")
    write("sess_B", "compaction.flush_failed", severity="error", error="disk full of someone else")
    # this session's start (payload sess_9f83ab has no failed flush of its own)
    rendered = _contexts(project, "SessionStart/compact.json")
    text = rendered["additionalContext"]
    assert "The state flush before the last compaction failed" not in text
    # a failed flush OLDER than this session's start is not news either
    # (finding WR-status-10, B22)
    write("sess_9f83ab", "compaction.flush_failed", severity="error",
          ts=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 120)),
          error="stale trouble")
    write("sess_9f83ab", "compaction.start", trigger="manual")
    rendered = _contexts(project, "SessionStart/compact.json")
    text = rendered["additionalContext"]
    assert "The state flush before the last compaction failed" not in text
    # now this session's own flush failed after its own start: the line is there
    write("sess_9f83ab", "compaction.start", trigger="manual")
    write("sess_9f83ab", "compaction.flush_failed", severity="error", error="this one is ours")
    rendered = _contexts(project, "SessionStart/compact.json")
    text = rendered["additionalContext"]
    assert "The state flush before the last compaction failed" in text
    assert "this one is ours" in text


def test_another_session_line_respects_the_window_and_the_end(tmp_path):
    """tb::lines: the line at 29 minutes, gone at 31, gone after a
    session.end (finding WR-status-10, B19-B21)."""
    project = helpers.make_project(tmp_path)
    events = project / ".factory" / "local" / "events"
    events.mkdir(parents=True, exist_ok=True)
    day = time.strftime("%Y-%m-%d", time.gmtime())

    def at(seconds_ago: int) -> str:
        return time.strftime(
            "%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - seconds_ago)
        )

    def start(session_id, seconds_ago):
        event = {"v": 1, "ts": at(seconds_ago), "type": "session.start",
                 "severity": "info", "session_id": session_id}
        with (events / f"{day}.jsonl").open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event) + "\n")

    def end(session_id, seconds_ago):
        event = {"v": 1, "ts": at(seconds_ago), "type": "session.end",
                 "severity": "info", "session_id": session_id}
        with (events / f"{day}.jsonl").open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event) + "\n")

    start("sess_fresh", 29 * 60)
    rendered = _contexts(project, "SessionStart/startup.json")
    assert "Another session started in this project" in rendered["additionalContext"]
    # a session from 31 minutes ago is outside the window: no line
    (events / f"{day}.jsonl").write_text("", encoding="utf-8")
    start("sess_old", 31 * 60)
    rendered = _contexts(project, "SessionStart/startup.json")
    assert "Another session started" not in rendered["additionalContext"]
    # a session whose start is fresh but ended after it: no line
    (events / f"{day}.jsonl").write_text("", encoding="utf-8")
    start("sess_ended", 29 * 60)
    end("sess_ended", 28 * 60)
    rendered = _contexts(project, "SessionStart/startup.json")
    assert "Another session started" not in rendered["additionalContext"]


def test_the_tie_against_the_shipped_tables():
    """tb::table: the row the rule registers is the row the shipped tables
    hold, and the events it logs are shipped event types."""
    import pathlib
    import tomllib

    import vsdd.hooks.registry as hook_registry
    import vsdd.rules.session_briefing as rule_module

    rows = [row for row in hook_registry.RULES if row.id == "session-briefing"]
    assert len(rows) == 1
    row = rows[0]
    assert row.on == (("SessionStart", ()),)
    assert row.kind == "recorder"
    assert row.fail == "open"
    assert row.locked is True
    root = pathlib.Path(helpers.__file__).resolve().parents[3]
    rules_table = tomllib.loads((root / "rewrite" / "spec" / "tables" / "rules.toml").read_text("utf-8"))
    spec_row = rules_table["rules"]["session-briefing"]
    assert spec_row["tools"] == ["SessionStart"]
    assert spec_row["fail"] == "open, announced"
    events_table = tomllib.loads(
        (root / "rewrite" / "spec" / "tables" / "event-types.toml").read_text("utf-8")
)["event-types"]
    for name in (rule_module.EVENT_SESSION_START, rule_module.EVENT_COMPACTION_DONE):
        assert name in events_table, name


def test_sources_through_the_launcher(tmp_path):
    """tb::sources through launch: the sources' briefing reaches the session
    through the real launcher, not only through the runner in process
    (finding WR-status-10)."""
    launch_sh = (
        Path(helpers.__file__).resolve().parents[2]
        / "plugins" / "vsdd-factory" / "py" / "launch.sh"
    )
    environment = {"PATH": os.environ["PATH"], "HOME": os.environ["HOME"]}
    for name in (
        "SessionStart/startup.json",
        "SessionStart/status-resume.json",
        "SessionStart/status-clear.json",
        "SessionStart/compact.json",
    ):
        project = helpers.make_project(tmp_path / name.replace("/", "-") / "proj")
        done = helpers.launch(
            "sh", launch_sh, ["hook", "brief"], cwd=project, project=project,
            stdin_text=json.dumps(helpers.payload(name)),
            env=environment, env_only=True,
        )
        assert done.returncode == 0, (name, done.stderr)
        rendered = json.loads(done.stdout)
        text = rendered["hookSpecificOutput"]["additionalContext"]
        assert "Full report: /vsdd-factory:status" in text, (name, text)
        if name.endswith("compact.json"):
            assert text.splitlines()[0] == (
                "Context was compacted. This briefing is computed from disk and is current."
            )
