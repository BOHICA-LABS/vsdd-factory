"""The ``compaction`` rule: the summariser instruction by caller, the state
flush of plan 3.1 with its limit and its failures, and the launcher wiring of
the ``PreCompact`` event (wave 1, session-rules plan section 7)."""

from __future__ import annotations

import json
import time
from pathlib import Path

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env, read_events
from tests.unit._repo import make_project as repo_make_project
from vsdd.hooks import registry
from vsdd.state import commits as state_commits
from vsdd.state.artifacts import changed_paths

ROW = next(row for row in registry.RULES if row.id == "compaction")

MAIN_MARK = "A fresh briefing follows."
STEP_MARK = "step identity block"


def _fire(project, payload, entries=(ROW,), mode="notify"):
    return helpers.run_hook(
        payload, mode, entries=entries, env=base_env(project)
    )


def _payload(project, **changes) -> dict:
    value = helpers.payload("PreCompact/session-rules-automatic.json")
    value["cwd"] = str(project)
    value.update(changes)
    return value


def test_instructions(tmp_path):
    """3.1: the instruction text by caller, on plain stdout, with
    ``compaction.start`` carrying the trigger."""
    project = repo_make_project(tmp_path)
    code, out, err = _fire(project, _payload(project))
    assert code == 0, err
    assert err == ""
    assert MAIN_MARK in out and STEP_MARK not in out  # the main session's text
    assert str(project) in out  # the project root is in it
    assert not out.lstrip().startswith("{")  # plain stdout, not JSON
    events = read_events(project)
    start = [e for e in events if e.get("type") == "compaction.start"]
    assert len(start) == 1
    assert start[0].get("trigger") == "auto"
    assert not any(e.get("type") == "compaction.flush_failed" for e in events)

    # A step or subagent compacting keeps its identity block instead:
    code, out, err = _fire(project, _payload(project, agent_type="workflow-subagent",
                                              agent_id="wf-7"))
    assert code == 0 and err == ""
    assert STEP_MARK in out and MAIN_MARK not in out
    assert not any(e.get("type") == "compaction.flush_failed" for e in read_events(project))


def test_flush_commits(tmp_path):
    """A pending tracked state file is committed by the flush the rule runs;
    mounted and clean, neither the event nor the sentence appears. The change
    is a tracked configuration file, so the flush's own validation has
    nothing to reject."""
    project = repo_make_project(tmp_path)
    config = project / ".factory" / "factory.toml"
    config.write_text(config.read_text(encoding="utf-8") + "\n# pending\n", encoding="utf-8")

    code, out, err = _fire(project, _payload(project))
    assert code == 0, err
    assert "failed" not in out  # no FLUSH_FAILED sentence
    assert MAIN_MARK in out
    events = read_events(project)
    assert not any(e.get("type") == "compaction.flush_failed" for e in events)
    assert changed_paths(project) == []  # the flush committed it

    # Mounted and clean: neither again.
    code, out, err = _fire(project, _payload(project))
    assert code == 0 and "failed" not in out
    assert not any(
        e.get("type") == "compaction.flush_failed" for e in read_events(project)
    )

    # A step's compaction flushes the state the same as the main session's
    # (WR-review 2): pending state ends committed for a step too, and the
    # step's own text stays the identity block, without the failure sentence.
    config.write_text(config.read_text(encoding="utf-8") + "\n# pending-step\n", encoding="utf-8")
    step_payload = _payload(project, agent_type="workflow-subagent", agent_id="wf-9")
    code, out, err = _fire(project, step_payload)
    assert code == 0, err
    assert STEP_MARK in out and "failed" not in out
    assert changed_paths(project) == []  # the step's flush committed it

    # The state not mounted on the state branch: the event and the sentence.
    bare = helpers.make_project(tmp_path / "bare")
    code, out, err = _fire(bare, _payload(bare))
    assert code == 0  # compaction is never blocked (fails open, announced)
    assert "The state flush before this compaction failed" in out
    failed = [e for e in read_events(bare) if e.get("type") == "compaction.flush_failed"]
    assert len(failed) == 1
    assert failed[0].get("state") == "partial"
    assert failed[0].get("severity") == "error"  # plan 3.1's severity (WR-review 11)

    # A step's failed flush is logged too, without the main session's text:
    code, out, err = _fire(bare, _payload(bare, agent_type="workflow-subagent",
                                           agent_id="wf-10"))
    assert code == 0
    assert "The state flush before this compaction failed" not in out
    failed = [e for e in read_events(bare) if e.get("type") == "compaction.flush_failed"]
    assert len(failed) == 2
    assert failed[-1].get("severity") == "error"


def test_flush_limit(tmp_path, monkeypatch):
    """A flush that would outlive the limit is abandoned at it: the call is
    back almost immediately, the sentence goes out, and the event says
    ``limit``."""
    import vsdd.state.commits as commits_module
    from vsdd.rules import compaction as rule

    project = helpers.make_project(tmp_path)

    def slow_flush(root, reason, *, run=""):
        time.sleep(5)
        return {**state_commits._CLEAN}

    monkeypatch.setattr(commits_module, "flush", slow_flush)
    monkeypatch.setattr(rule, "FLUSH_LIMIT", 0.2)
    started = time.monotonic()
    code, out, err = _fire(project, _payload(project))
    elapsed = time.monotonic() - started
    assert code == 0
    assert elapsed < 2, elapsed
    assert "The state flush before this compaction failed" in out
    failed = [e for e in read_events(project) if e.get("type") == "compaction.flush_failed"]
    assert len(failed) == 1
    assert failed[0].get("state") == "limit"


def test_flush_raises(tmp_path, monkeypatch):
    """A flush that raises is one failed flush: the event names the exception
    and the sentence goes out; the rule itself does not crash."""
    import vsdd.state.commits as commits_module
    from vsdd.rules import compaction as rule

    project = helpers.make_project(tmp_path)

    def boom(root, reason, *, run=""):
        raise RuntimeError("probe-flush-boom")

    monkeypatch.setattr(commits_module, "flush", boom)
    monkeypatch.setattr(rule, "FLUSH_LIMIT", 0.2)
    code, out, err = _fire(project, _payload(project))
    assert code == 0
    assert "probe-flush-boom" in out
    failed = [e for e in read_events(project) if e.get("type") == "compaction.flush_failed"]
    assert len(failed) == 1
    assert failed[0].get("state") == "raised"
    assert "RuntimeError" in str(failed[0].get("error"))


def test_launcher(tmp_path):
    """The ``PreCompact`` wire: through the real launcher, in three shells,
    the instruction rides plain stdout and ``compaction.start`` is logged."""
    project = helpers.make_project(tmp_path)
    payload = json.dumps(_payload(project))
    for interpreter in ("sh", "bash", "dash"):
        launch, _plugin = helpers.launch_copy(tmp_path / f"copy-{interpreter}")
        result = helpers.launch(
            interpreter, launch, ["hook", "notify"], cwd=project,
            stdin_text=payload, env={"VSDD_FACTORY_ROOT": str(project)},
        )
        assert result.returncode == 0, (interpreter, result.stderr)
        assert MAIN_MARK in result.stdout and STEP_MARK not in result.stdout
        assert "Traceback" not in result.stderr
        directory = Path(project) / ".factory" / "local" / "events"
        lines = [
            json.loads(line)
            for day in sorted(directory.glob("*.jsonl"))
            for line in day.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        assert any(e.get("type") == "compaction.start" for e in lines), interpreter
