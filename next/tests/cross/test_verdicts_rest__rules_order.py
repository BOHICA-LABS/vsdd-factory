"""Cross: verdicts-rest and rules-order (P30). A scenario-reviewer's result
is stored whole through the full registry, and an ungrounded walled finding's
block line and events hold neither its key nor its path — its walled key
only (decision D8)."""

from __future__ import annotations

from tests.hooks import rule_projects
from tests.hooks.runner_helpers import run_hook
from tests.hooks.test_runner import base_env
from vsdd.hooks import registry

_SESSIONS: dict = {}


def call(p, result, *, agent_type="vsdd-factory:scenario-reviewer"):
    # A step identity through the full registry carries the session keys of
    # a session the real recorder judged shipped (ORDER 1.2's rule 4), minted
    # once per project: the launch ledger takes the repeat.
    root_key = str(p.root)
    if root_key not in _SESSIONS:
        from pathlib import Path

        from tests.hooks import origin_steps

        holder = Path(p.root).parent / "origin-session-holder"
        holder.mkdir(parents=True, exist_ok=True)
        _SESSIONS[root_key] = origin_steps.session(
            holder, p.root, shipped=True, keys=("name",),
            session_id="sess-rules", agent_id="agent-7", run=p.run,
        )
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "StructuredOutput",
        "session_id": "sess-rules",
        "agent_type": agent_type,
        "agent_id": "agent-7",
        "cwd": str(p.root),
        "tool_input": result,
    }
    payload.update(_SESSIONS[root_key])
    code, out, err = run_hook(payload, "gate", env=base_env(p.root))
    rewrite = out.strip() if "grounded" in out else None
    return code, err, rewrite


def a_result(p, data):
    return {
        "step": {"run": p.run, "workflow": "story", "subject": p.story,
                 "name": "implement", "attempt": 1, "method": "tdd"},
        "status": "done",
        "summary": "s",
        "head": p.head,
        "data": data,
    }


def test_scenario_reviewers_result_is_stored(tmp_path):
    """Through the full registry: the walled findings go into the step record
    whole, the evaluation file beside it."""
    p = rule_projects.story_project(tmp_path)
    cited = p.worktree / ".factory" / "holdout" / "scenarios" / "s2.md"
    cited.parent.mkdir(parents=True, exist_ok=True)
    cited.write_text("the hidden scenario\n", encoding="utf-8")
    finding = {
        "key": "code:visible", "title": "V", "severity": "low",
        "category": "code", "scope": "unit", "owner": "implementer",
        "spec_ref": "", "repro": "", "observed": "o", "expected": "e",
        "location": {"path": "src/main.rs", "quote": "the hidden scenario"},
    }
    # the citation must ground: the quote is in the file
    cited.write_text(finding["location"]["quote"] + "\n", encoding="utf-8")
    (p.worktree / "src").mkdir(exist_ok=True)
    (p.worktree / "src" / "main.rs").write_text(finding["location"]["quote"] + "\n",
                                                encoding="utf-8")
    code, err, rewrite = call(p, a_result(p, {"findings": [finding]}))
    assert code == 0, err
    # and a second return: no once-per-step refusal without the store
    code, err, rewrite = call(p, a_result(p, {"findings": [finding]}))
    assert code == 0, err


def test_ungrounded_walled_finding_is_dressed_by_its_walled_key(tmp_path):
    """The block line and the events hold neither the finding's key nor its
    path: the walled key only (decision D8, P30)."""
    p = rule_projects.story_project(tmp_path)
    (p.worktree / "src").mkdir(exist_ok=True)
    (p.worktree / "src" / "main.rs").write_text("x\n", encoding="utf-8")
    finding = {
        "key": "holdout:secret", "title": "S", "severity": "low",
        "category": "code", "scope": "unit", "owner": "implementer",
        "spec_ref": "", "repro": "", "observed": "o", "expected": "e",
        "location": {"path": "src/main.rs", "quote": "no such quotation here"},
    }
    code, err, _rewrite = call(p, a_result(p, {"findings": [finding]}))
    assert code == 10, err
    assert "walled_not_built" not in err, err
    assert "holdout:secret" not in err, err
    assert "walled:" in err, err
    # the events carry no path either; the events directory is the one the
    # runner was given, ``VSDD_EVENTS_DIR`` (the finding WR-rules-order-9:
    # the leg read the no-override location and saw nothing)
    from vsdd.events import events_dir_of

    events_dir = events_dir_of(base_env(p.root), str(p.root))
    assert events_dir is not None and events_dir.exists(), events_dir
    diary = " ".join(
        event.read_text(encoding="utf-8", errors="replace")
        for event in sorted(events_dir.glob("**/*")) if event.is_file()
    )
    assert diary, events_dir
    combined = err + diary
    assert "src/main.rs" not in combined, combined[:400]
    assert "walled:" in combined, combined[:400]
    assert registry.select("PreToolUse", "StructuredOutput")
