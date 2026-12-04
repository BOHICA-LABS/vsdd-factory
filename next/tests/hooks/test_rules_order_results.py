"""The step-results side of the widening (plan wave-2 rules-order D8, Ts):
walled findings both ways, the faults, and the no ``vsdd step record``
fact (AU-P2-17)."""

from __future__ import annotations

from tests.hooks import rule_projects
from tests.hooks.runner_helpers import run_hook
from tests.hooks.test_runner import base_env
from vsdd.hooks.model import RuleEntry
from vsdd.state import verdicts

ROW = RuleEntry(
    id="step-results",
    on=(("PreToolUse", ("StructuredOutput",)),),
    kind="gate",
    fail="closed",
    locked=True,
    rewrites=True,
    summary="fixture row for the widening's step-results tests",
)


def call(p, result, *, agent_type="vsdd-factory:scenario-reviewer"):
    from tests.hooks.origin_steps import SHIPPED_ROW

    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "StructuredOutput",
        "session_id": "sess-rules",
        "agent_type": agent_type,
        "agent_id": "agent-7",
        "cwd": str(p.root),
        "tool_input": result,
    }
    code, out, err = run_hook(payload, "gate", entries=(SHIPPED_ROW, ROW),
                              env=base_env(p.root))
    rewrite = out.strip() if "grounded" in out else None
    return code, err, out.strip() or None, rewrite


def a_result(p, data):
    return {
        "step": {"run": p.run, "workflow": "story", "subject": p.story,
                 "name": "implement", "attempt": 1, "method": "tdd"},
        "status": "done",
        "summary": "s",
        "head": p.head,
        "data": data,
    }


def test_walled_present(tmp_path):
    """D8, present: the store decides who is walled. The scenario-reviewer's
    result is stored whole (no walled_not_built refusal), and an ungrounded
    walled finding's block line and events hold neither its key nor its
    path — its walled key only."""
    p = rule_projects.story_project(tmp_path)
    from tests.unit.story_ready import write_caller
    write_caller(p.root)
    (p.worktree / ".factory" / "holdout").mkdir(parents=True, exist_ok=True)
    cited = p.worktree / ".factory" / "holdout" / "scenarios" / "s2.md"
    cited.parent.mkdir(parents=True, exist_ok=True)
    cited.write_text("the hidden scenario\n", encoding="utf-8")
    finding = {
        "key": "holdout:leak", "title": "Leak", "severity": "low",
        "category": "code", "scope": "unit", "owner": "implementer",
        "spec_ref": "", "repro": "", "observed": "o", "expected": "e",
        "location": {"path": ".factory/holdout/scenarios/s2.md",
                     "quote": "missing quotation"},
    }
    # ungrounded the first time: the block names the walled key, no path,
    # no plain key
    code, err, _rendered, _rewrite = call(p, a_result(p, {"findings": [finding]}))
    assert code == 10, err
    assert "walled_not_built" not in err, err
    assert "holdout:leak" not in err, err
    assert ".factory/holdout" not in err, err
    assert "walled:" in err, err
    # the second return is stored, marked
    code, err, _rendered, rewrite = call(p, a_result(p, {"findings": [finding]}))
    assert code == 0, err
    assert rewrite is not None
    assert "grounded" in rewrite


def test_walled_fault(tmp_path, monkeypatch):
    """5.1: a walled predicate that raises is the runner's rule_error."""
    p = rule_projects.story_project(tmp_path)
    finding = {
        "key": "code:x", "title": "X", "severity": "low", "category": "code",
        "scope": "unit", "owner": "implementer", "spec_ref": "", "repro": "",
        "observed": "o", "expected": "e",
        "location": {"path": "src/main.rs"},
    }

    def boom(agent_type, node):
        raise RuntimeError("predicate down")

    monkeypatch.setattr(verdicts, "is_walled", boom)
    code, err, _r, _rw = call(p, a_result(p, {"findings": [finding]}))
    assert code == 10, err
    assert "rule_error" in err, err


def test_grounding_fault(tmp_path):
    """3.6: a fault while the cited file is read answers `location cannot be
    checked`, never `""` — a finding is not grounded by accident."""
    import os
    import stat

    from vsdd.grounding import ground

    tree = tmp_path / "tree"
    (tree / "src").mkdir(parents=True)
    locked = tree / "src" / "main.rs"
    locked.write_text("x\n", encoding="utf-8")
    mode = locked.stat().st_mode
    os.chmod(locked, mode & ~stat.S_IRWXU & ~stat.S_IRWXG & ~stat.S_IRWXO)
    try:
        why = ground({"location": {"path": "src/main.rs", "quote": "x"}},
                     tree=tree, project_root=tree)
        assert why
        assert why != ""
    finally:
        os.chmod(locked, mode)
    # a fault resolving the cited path names the exception type: a NUL in
    # the path reads nowhere, and the answer is never ""
    why = ground({"location": {"path": "src/\0.rs"}}, tree=tree, project_root=tree)
    assert why.startswith("location cannot be checked: "), why


def test_walled_refused_without_the_predicate(tmp_path, monkeypatch):
    """D8's absent side, moved here from test_step_results.py — a file whose
    lines the unit's paths.txt did not name (the finding WR-rules-order-17):
    with the verdicts module's predicate made absent (its own attribute
    patched and put back), a walled finding refuses out loud, every time."""
    import vsdd.state.verdicts as verdicts_module

    monkeypatch.delattr(verdicts_module, "is_walled")
    finding = {
        "key": "holdout:leak", "title": "Leak", "severity": "low", "category": "code",
        "scope": "unit", "owner": "implementer", "spec_ref": "", "repro": "",
        "observed": "o", "expected": "e",
        "location": {"path": ".factory/holdout/scenarios/s2.md"},
    }
    # Dot segments do not carry a path out of the wall (S4R-rules-25), and
    # the state-relative spelling is walled too.
    walled_paths = (
        ".factory/holdout/scenarios/s2.md",
        ".factory/./holdout/scenarios/s2.md",
        "holdout/scenarios/s2.md",
    )
    for path in walled_paths:
        for agent in ("vsdd-factory:implementer", "vsdd-factory:scenario-reviewer"):
            fresh = rule_projects.story_project(tmp_path)
            walled = dict(finding, location={"path": path})
            code, err, _r, _rw = call(fresh, a_result(fresh, data={"findings": [walled]}),
                                      agent_type=agent)
            assert code == 10, (path, agent, err)
            assert "walled_not_built" in err, (path, agent, err)
            # And again: the refusal is not once-per-step.
            code, err, _r, _rw = call(fresh, a_result(fresh, data={"findings": [walled]}),
                                      agent_type=agent)
            assert code == 10, (path, agent, err)
            assert "walled_not_built" in err, (path, agent, err)
    # The scenario-reviewer's findings are walled as a whole.
    reviewer = rule_projects.story_project(tmp_path)
    benign = dict(finding, location={"path": "src/main.rs"}, key="code:benign")
    code, err, _r, _rw = call(reviewer, a_result(reviewer, data={"findings": [benign]}),
                              agent_type="vsdd-factory:scenario-reviewer")
    assert code == 10, err
    assert "walled_not_built" in err, err


def test_no_step_record(tmp_path):
    """AU-P2-17: there is no ``vsdd step record`` command — nine of the
    twenty agents have no shell. The dispatch refuses it."""
    import subprocess
    import sys

    from tests.hooks.runner_helpers import PLUGIN

    proc = subprocess.run(
        [sys.executable, "-B", str(PLUGIN / "py" / "cli.py"), "step", "record"],
        capture_output=True, text=True, timeout=60,
        env={"PYTHONPATH": str(PLUGIN / "py"), "PATH": os_path(),
             "PYTHONDONTWRITEBYTECODE": "1"},
    )
    assert proc.returncode != 0, proc.stdout


def os_path():
    import os

    return os.environ.get("PATH", "/usr/bin:/bin")
