"""Cross: status and rules-order (P29). After ``vsdd driver pause`` the
decisions rule's context carries the resume sentence, word for word."""

from __future__ import annotations

import os
import subprocess
import sys

from tests.hooks import rule_projects
from tests.hooks.runner_helpers import run_hook
from tests.hooks.test_runner import base_env
from vsdd.hooks.model import RuleEntry

ROW = RuleEntry(
    id="decisions",
    on=(("UserPromptExpansion", ()),),
    kind="gate",
    fail="closed",
    locked=True,
    summary="fixture row for the cross test",
)

RESUME = (
    "The driver was paused at this decision. Resume the driver loop: start "
    "the command in `next` with the Workflow tool and continue."
)


def vsdd(root, *args, environ=None):
    from tests.hooks.runner_helpers import PLUGIN

    environment = dict(os.environ)
    environment.pop("PYTHONPATH", None)
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    if environ:
        environment.update(environ)
    return subprocess.run(
        [sys.executable, "-B", str(PLUGIN / "py" / "cli.py"), "-C", str(root), *args],
        capture_output=True, text=True, env=environment, timeout=120,
    )


def test_paused_driver_adds_the_resume_sentence(tmp_path):
    p = rule_projects.story_project(tmp_path)
    from tests.unit import story_progress

    story_progress.decision_open(p.root, "finding", story="S-9.01")

    # status's entry point pauses the driver at the decision in this session
    from tests.unit.story_ready import write_caller

    key = write_caller(p.root)  # the marker's session: sess-1234-5678
    proc = vsdd(p.root, "driver", "pause", "finding.S-9.01",
                environ={"VSDD_CALLER": key})
    assert proc.returncode == 0, proc.stderr

    code, out, err = run_hook(
        {
            "hook_event_name": "UserPromptExpansion",
            "session_id": "sess-1234-5678",
            "cwd": str(p.root),
            "permission_mode": "default",
            "expansion_type": "slash_command",
            "command_name": "vsdd-factory:decide",
            "command_args": "finding.S-9.01 waive key=code:x:1 -- manual check",
            "prompt": "/vsdd-factory:decide finding.S-9.01 waive key=code:x:1 -- manual check",
        },
        "gate",
        entries=(ROW,),
        env=base_env(p.root),
    )
    assert code == 0, err
    assert RESUME in out, out
