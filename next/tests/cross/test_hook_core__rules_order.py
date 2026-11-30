"""Cross: hook-core and rules-order (P29's wire; plan wave-2 rules-order 4).
The typed decide rides the hook core's ``UserPromptExpansion`` fields through
the real launcher — blocked and settled, under each interpreter — and
``vsdd hooks selftest`` reports the rule's own case blocked."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys

from tests.hooks import rule_projects
from tests.hooks import runner_helpers as helpers
from tests.hooks.runner_helpers import launch, launch_copy

PY = helpers.PLUGIN / "py"

INTERPRETERS = ("sh", "bash", "dash")


def _env(extra: dict | None = None) -> dict:
    environment = dict(os.environ)
    environment.pop("PYTHONPATH", None)
    environment.update(extra or {})
    return environment


def _project(tmp_path):
    project = tmp_path / "proj"
    (project / ".factory").mkdir(parents=True)
    (project / ".factory" / "factory.toml").write_text("schema = 1\n", encoding="utf-8")
    return project


def _payload(project, args):
    return {
        "hook_event_name": "UserPromptExpansion",
        "session_id": "sess-cross",
        "cwd": str(project),
        "permission_mode": "default",
        "expansion_type": "slash_command",
        "command_name": "vsdd-factory:decide",
        "command_args": args,
        "prompt": f"/vsdd-factory:decide {args}",
    }


def test_typed_decide_blocks_through_the_launcher(tmp_path):
    launch_sh, _plugin = launch_copy(tmp_path)
    project = _project(tmp_path)
    for interpreter in INTERPRETERS:
        result = launch(interpreter, launch_sh, ["hook", "gate"], project,
                        stdin_text=json.dumps(_payload(project, "spec")))
        # a grammar refusal is a block: exit 2 through the launcher, the
        # rule's tag on the first stderr line
        assert result.returncode == 2, (interpreter, result.stderr)
        assert "decisions/bad_grammar" in result.stderr, (interpreter, result.stderr)


def test_typed_decide_settles_through_the_launcher(tmp_path):
    """A well-formed typed call settles through the real launcher: exit 0,
    the recorded context the hook core hands the model, under each
    interpreter — a fresh project per interpreter, for the settlement is a
    person's once (the finding WR-rules-order-16)."""
    from tests.unit import story_progress

    launch_sh, _plugin = launch_copy(tmp_path / "copy")
    for interpreter in INTERPRETERS:
        p = rule_projects.story_project(tmp_path)
        story_progress.decision_open(p.root, "finding", story="S-9.01")
        result = launch(interpreter, launch_sh, ["hook", "gate"], p.root,
                        stdin_text=json.dumps(
                            _payload(p.root,
                                     "finding.S-9.01 waive key=code:x:1 -- manual")))
        assert result.returncode == 0, (interpreter, result.stderr)
        document = json.loads(result.stdout)
        context = document["hookSpecificOutput"]
        assert context["hookEventName"] == "UserPromptExpansion", interpreter
        assert "finding.S-9.01 is recorded: waive" in context["additionalContext"], (
            interpreter, context)
        # the second type: the settlement is answered, not repeated
        again = launch(interpreter, launch_sh, ["hook", "gate"], p.root,
                       stdin_text=json.dumps(
                           _payload(p.root,
                                    "finding.S-9.01 waive key=code:x:1 -- manual")))
        assert again.returncode == 2, (interpreter, again.stderr)
        assert "decisions/not_open" in again.stderr, (interpreter, again.stderr)


def test_hooks_selftest_reports_the_case(tmp_path):
    """The rule's ``SELFTEST_CASES`` rides ``vsdd hooks selftest``: the
    bad-grammar case is blocked through the real launcher, and every gate
    rule shipped confirms its own case (the finding WR-rules-order-16: no
    literal count)."""
    project = _project(tmp_path)
    proc = subprocess.run(
        [sys.executable, "-B", str(PY / "cli.py"), "hooks", "selftest"],
        cwd=str(project), capture_output=True, text=True, env=_env(), timeout=300,
    )
    text = proc.stdout + proc.stderr
    assert "decisions: PASS" in text, text[:400]
    summary = re.search(r"(\d+) of (\d+) gates confirmed", text)
    assert summary, text[:400]
    assert summary.group(1) == summary.group(2), text[max(0, summary.start() - 200):]


def test_the_wire_carries_the_event():
    """Seam 1's wiring: the decisions row puts ``UserPromptExpansion`` on the
    shipped hooks.json."""
    hooks_json = helpers.PLUGIN / "hooks" / "hooks.json"
    document = json.loads(hooks_json.read_text(encoding="utf-8"))
    assert "UserPromptExpansion" in document["hooks"]
