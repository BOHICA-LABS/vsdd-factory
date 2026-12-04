"""The refusal at the launch (ORCH-158): the platform's own resume of a
shipped workflow is blocked at ``PreToolUse`` with the remedy to start it by
its name, before any agent of the resumed script works against a run the
product may have closed. The cases are the ``[[resume]]`` tables of
``cases/script-origin.toml``, run through the real runner with the rule's row
alone; a launch that is no such resume passes untouched."""

from __future__ import annotations


import os
import tomllib
from pathlib import Path

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import read_events
from tests.unit import origin_sessions as OSession
from vsdd.hooks.caller import PLUGIN_ROOT
from vsdd.hooks.registry import RULES

TABLE = Path(__file__).resolve().parent / "cases" / "script-origin.toml"
ROW = next(row for row in RULES if row.id == "script-origin")
RUN = "wf_a2c47ea1-daa"


def cases_of(kind):
    table = tomllib.loads(TABLE.read_text(encoding="utf-8"))
    return table.get(kind, [])


def _prepare(fx, case: dict) -> Path:
    """The leg's session with the one saved copy a run keeps: the leg's own
    copy goes, and the copy the case holds stands — the shipped workflow's
    text, or the session's edited one. A case with a ``path`` writes the
    session's own edited copy there too, elsewhere than the saved copy."""
    text = (PLUGIN_ROOT / "workflows" / "story.js").read_text(encoding="utf-8")
    scripts = fx.folder / "workflows" / "scripts"
    (scripts / f"named-{RUN}.js").unlink()
    copy = scripts / f"shipped-{RUN}.js"
    if case["copy"] == "foreign":
        copy.write_text(text + "\n// the session's own edited copy\n", encoding="utf-8")
    else:
        copy.write_text(text, encoding="utf-8")
    own = case.get("path")
    if own:
        elsewhere = fx.project / own
        elsewhere.parent.mkdir(parents=True, exist_ok=True)
        elsewhere.write_text(text + "\n// the session's own edited copy\n", encoding="utf-8")
    return copy


def _resume_payload(fx, case: dict) -> dict:
    """One ``PreToolUse`` ``Workflow`` payload of the leg, with the keys of
    the case: a resume names the run and the platform's scriptPath, a launch
    by name its name. A case with a ``path`` names the session's own edited
    copy by it, relative to the payload's cwd."""
    tool_input: dict = {}
    for key in case.get("keys", ["resumeFromRunId", "scriptPath"]):
        if key == "resumeFromRunId":
            tool_input[key] = RUN
        elif key == "scriptPath":
            tool_input[key] = case.get("path") or str(
                fx.folder / "workflows" / "scripts" / f"shipped-{RUN}.js"
            )
        elif key == "name":
            tool_input[key] = "vsdd-factory:story"
    if case.get("inline"):
        tool_input["script"] = (
            (PLUGIN_ROOT / "workflows" / "story.js").read_text(encoding="utf-8")
            + "\n// the session's own edited copy\n"
        )
    return {
        "hook_event_name": "PreToolUse",
        "tool_name": "Workflow",
        "session_id": fx.session_id,
        "cwd": str(fx.project),
        "transcript_path": str(fx.folder) + ".jsonl",
        "tool_input": tool_input,
    }


@pytest.mark.parametrize("case", cases_of("resume"), ids=[c["name"] for c in cases_of("resume")])
def test_resume(case, tmp_path):
    """One ``PreToolUse`` payload of a resume through the real runner: a
    shipped script's resume is refused with the remedy and writes no
    ``workflow.launched``; every other launch passes."""
    fx = OSession.build(tmp_path, "A")
    _prepare(fx, case)

    env = {
        "VSDD_FACTORY_ROOT": str(fx.project),
        "VSDD_EVENTS_DIR": str(fx.project / ".factory" / "local" / "events"),
        "PATH": os.environ["PATH"],
        "HOME": os.environ["HOME"],
    }
    code, out, err = helpers.run_hook(_resume_payload(fx, case), "gate", entries=(ROW,), env=env)
    launched = [event for event in read_events(fx.project) if event["type"] == "workflow.launched"]
    assert launched == [], (case["name"], launched)
    if case["want"] == "refused":
        assert code == 10, err
        assert "script-origin/platform_resume" in err, err
        assert case["remedy"] in err, err
    else:
        assert code == 0, err


def test_refused_resume_names_the_run(tmp_path):
    """The refusal names the run id it refused, so a person can tell which run
    the remedy continues."""
    fx = OSession.build(tmp_path, "A")
    _prepare(fx, {"copy": "shipped"})
    payload = _resume_payload(fx, {"copy": "shipped"})
    env = {
        "VSDD_FACTORY_ROOT": str(fx.project),
        "VSDD_EVENTS_DIR": str(fx.project / ".factory" / "local" / "events"),
        "PATH": os.environ["PATH"],
        "HOME": os.environ["HOME"],
    }
    code, out, err = helpers.run_hook(payload, "gate", entries=(ROW,), env=env)
    assert code == 10, err
    assert RUN in err, err
    assert "the survey continues the run from its records" in err, err
    # the judge of the same call is never reached: the rule's one block is
    # the whole answer, and no marker is written for a refused call
    markers = list((fx.project / ".factory" / "local" / "hooks" / "calls").glob("*.json")) \
        if (fx.project / ".factory" / "local" / "hooks" / "calls").exists() else []
    assert markers == [], markers
