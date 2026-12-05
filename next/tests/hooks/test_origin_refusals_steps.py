"""The step-results rule meets the verdict (O-STORE; plan
widen/wave-4/origin-refusals.md 7, ``hs``): through the real registry, a step
of a shipped run is stored, a step of an improvised run is blocked with the
message and one event, a result with no step identity passes unstored, and
the origin block stands before the rule's own checks."""

from __future__ import annotations

import json

from tests.hooks import origin_steps, rule_projects
from tests.hooks.runner_helpers import run_hook
from tests.hooks.test_runner import base_env
from vsdd.state.steps import step_read

import pytest


def call_real(p, result, session_keys, entries=None):
    """One StructuredOutput call through the hook runner with the registry
    as shipped — the real ``script-origin`` rows judge the payload."""
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "StructuredOutput",
        "agent_type": "vsdd-factory:implementer",
    }
    payload.update(session_keys)
    payload["tool_input"] = result
    code, out, err = run_hook(payload, "gate", entries=entries, env=base_env(p.root))
    return code, err, (json.loads(out) if out.strip() else None)


def events(p, kind):
    found = []
    directory = p.root / "events"
    if not directory.is_dir():
        return found
    for path in sorted(directory.rglob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(event, dict) and event.get("type") == kind:
                found.append(event)
    return found


def a_result(p, **changes):
    result = rule_projects.step_result(p)
    result.update(changes)
    return result


def test_stored(tmp_path):
    """U3: a step of a run judged shipped stores through the real registry."""
    p = rule_projects.story_project(tmp_path)
    session_keys = origin_steps.session(
        tmp_path, p.root, shipped=True, keys=("name",),
        session_id="sess-origin", agent_id="agent-7", run=p.run,
    )
    result = a_result(p)
    code, err, rendered = call_real(p, result, session_keys)
    assert code == 0, err
    record = step_read(p.root, p.run, f"story/{p.story}/implement.1")
    assert record is not None, err
    assert "origin" not in record
    recorded = events(p, "step.recorded")
    assert any(event.get("run") == p.run for event in recorded)


@pytest.mark.origin_refused
def test_refused(tmp_path):
    """R3: a step result of an improvised run — the same result from a run
    judged shipped stores (the launcher case beside its twin)."""
    p = rule_projects.story_project(tmp_path)
    improvised = origin_steps.session(
        tmp_path, p.root, shipped=False, keys=(),
        session_id="sess-origin-impro", agent_id="agent-7", run=p.run,
    )
    code, err, _rendered = call_real(p, a_result(p), improvised)
    assert code != 0, err
    assert "not_shipped_run" in err
    assert "[origin/not_shipped]" in err
    assert step_read(p.root, p.run, f"story/{p.story}/implement.1") is None
    refused = events(p, "origin.refused")
    assert len(refused) == 1, refused
    event = refused[0]
    assert event["check"] == "store"
    assert event["state"] == "not_shipped"
    assert event["code"] == "not_shipped"
    assert event["step"] == "implement"
    assert event["run"] == p.run
    # D5: the origin.refused event stands beside the runner's rule.block,
    # and no step.rejected is written.
    assert events(p, "rule.block"), "the runner's own block line is missing"
    assert not events(p, "step.rejected")

    shipped_keys = origin_steps.session(
        tmp_path, p.root, shipped=True, keys=("name",),
        session_id="sess-origin-shipped", agent_id="agent-7", run=p.run,
    )
    code, err, _rendered = call_real(p, a_result(p), shipped_keys)
    assert code == 0, err
    assert step_read(p.root, p.run, f"story/{p.story}/implement.1") is not None


@pytest.mark.origin_refused
def test_refused_file_wording(tmp_path):
    """D36-9 part 6's file case at O-STORE: a run that started from a script
    file — the verdict ``not_shipped`` with ``scriptPath`` among the keys —
    is refused like every other verdict; nothing stores."""
    p = rule_projects.story_project(tmp_path)
    filed = origin_steps.session(
        tmp_path, p.root, shipped=False, keys=("scriptPath",),
        session_id="sess-origin-file", agent_id="agent-7", run=p.run,
    )
    code, err, _rendered = call_real(p, a_result(p), filed)
    assert code != 0, err
    assert "not_shipped_run" in err
    assert "[origin/not_shipped]" in err
    assert step_read(p.root, p.run, f"story/{p.story}/implement.1") is None
    refused_events = events(p, "origin.refused")
    assert len(refused_events) == 1, refused_events
    assert refused_events[0]["check"] == "store"
    assert refused_events[0]["code"] == "not_shipped"
    assert refused_events[0]["state"] == "not_shipped"


def test_no_identity(tmp_path):
    """U4: a result with no step identity passes unstored, a person's own
    workflow's relayed object included."""
    p = rule_projects.story_project(tmp_path)
    session_keys = origin_steps.session(
        tmp_path, p.root, shipped=True, keys=("name",),
        session_id="sess-origin-none", agent_id="", run=p.run,
    )
    relayed = {"relayed": {"by": "clerk", "note": "no step.run here"}}
    code, err, rendered = call_real(p, relayed, session_keys)
    assert code == 0, err
    assert rendered is None
    assert step_read(p.root, p.run, f"story/{p.story}/implement.1") is None
    assert not events(p, "origin.refused")


@pytest.mark.origin_refused
def test_old_core(tmp_path):
    """5.1: a context with no attribute ``origin`` is blocked — no fixture
    row stands in, so nothing judged shipped passes by accident."""
    p = rule_projects.story_project(tmp_path)
    from tests.hooks.test_step_results import ROW

    result = a_result(p)
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "StructuredOutput",
        "session_id": "sess-old-core",
        "agent_type": "vsdd-factory:implementer",
        "agent_id": "agent-7",
        "cwd": str(p.root),
        "tool_input": result,
    }
    code, out, err = run_hook(payload, "gate", entries=(ROW,),
                              env=base_env(p.root))
    assert code != 0, (out, err)
    assert "not_shipped_run" in (out + err)


@pytest.mark.origin_refused
def test_order(tmp_path):
    """The origin block comes before a gate mismatch and an ungrounded
    finding: a step of a run that cannot count is told so at once."""
    p = rule_projects.story_project(tmp_path)
    improvised = origin_steps.session(
        tmp_path, p.root, shipped=False, keys=(),
        session_id="sess-origin-order", agent_id="agent-7", run=p.run,
    )
    result = a_result(
        p,
        gates=[{"gate": "green", "subject": p.story, "sha": "a" * 40, "passed": True}],
        data={"findings": [{"key": "f-1", "location": {"path": "src/x.py",
                                                       "line": 1, "snippet": "x"}}]},
    )
    code, err, _rendered = call_real(p, result, improvised)
    assert code != 0, err
    # The refusal answers alone: the rule never reaches the gate mismatch or
    # the ungrounded findings of the same result.
    assert "not_shipped_run" in err
    assert "gate_result_mismatch" not in err
    assert "findings_ungrounded" not in err
