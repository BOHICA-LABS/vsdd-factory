"""Probe 6, tool: ``vsdd --version`` runs from the main session and from a
workflow step (plan 3.3)."""

from __future__ import annotations

import subprocess
from pathlib import Path

from tests.e2e.probe import Result
from tests.e2e.smoke import evidence
from tests.e2e.smoke.runner import Leg, SmokeProbe
from tests.e2e.probes.story import SPIKE_TOOLS

MAIN_PROMPT = "Run vsdd --version with the Bash tool and reply with its output line only."
STEP_QUESTION = "What does vsdd --version print? Run it once."
STEP_PROMPT = f"/vsdd-factory:spike {STEP_QUESTION}"


def _version_line(project: Path) -> str:
    from tests.e2e.smoke.projects import PLUGIN_SOURCE

    done = subprocess.run(
        ["sh", str(PLUGIN_SOURCE / "bin" / "vsdd"), "--version"],
        capture_output=True, text=True, timeout=300,
        env={"PATH": _path(), "HOME": str(project.parent), "LC_ALL": "C"},
    )
    return (done.stdout or done.stderr).strip().splitlines()[0] if (
        done.stdout or done.stderr
    ).strip() else ""


def _path() -> str:
    import os

    return os.environ.get("PATH", os.defpath)


def _main_reply(world) -> Result:
    leg = world.legs["main"]
    reply = evidence.reply(leg).strip()
    if not reply:
        return Result("main_reply", "probe", False, "not measurable: the reply is empty")
    wanted = _version_line(Path(leg.run_dir) / "project")
    if not wanted:
        return Result("main_reply", "probe", False, "not measurable: vsdd --version printed nothing")
    return Result(
        "main_reply", "probe", reply == wanted,
        "the reply is the tool's line" if reply == wanted else f"the reply is not {wanted!r}",
    )


def _step_result(world) -> Result:
    leg = world.legs["step"]
    if leg.attempt is None:
        return Result("step_result", "probe", False, "not measurable: no attempt")
    wanted = _version_line(Path(leg.run_dir) / "project")
    if not wanted:
        return Result("step_result", "probe", False, "not measurable: vsdd --version printed nothing")
    for agent_id, lines in leg.attempt.transcripts.items():
        for record in lines:
            if record.get("type") != "assistant":
                continue
            for item in (record.get("message") or {}).get("content") or []:
                if (
                    isinstance(item, dict)
                    and item.get("type") == "tool_use"
                    and item.get("name") == "Bash"
                    and "vsdd --version" in str((item.get("input") or {}).get("command", ""))
                ):
                    answer = _answer_of(lines, item.get("id", ""))
                    if wanted in answer:
                        return Result("step_result", "probe", True, "the step's call has the version")
    return Result("step_result", "probe", False, "no step's Bash call of vsdd --version carries the version")


def _answer_of(lines: list, tool_id: str) -> str:
    import json as _json

    for record in lines:
        if record.get("type") != "user":
            continue
        for item in (record.get("message") or {}).get("content") or []:
            if isinstance(item, dict) and item.get("tool_use_id") == tool_id:
                return _json.dumps(item)[:2000]
    return ""


PROBE = SmokeProbe(
    number=6,
    name="tool",
    legs=[
        Leg(name="main", recipe="ready", prompt=MAIN_PROMPT, tools="Bash"),
        Leg(name="step", recipe="ready", prompt=STEP_PROMPT, tools=SPIKE_TOOLS, workflow="spike",
            budget_usd=2, minutes=15),
    ],
    checks=[_main_reply, _step_result],
)

WORLD = {
    "main": {
        "session_id": "smoke-tool-main-1",
        "reply": _version_line(Path(".").resolve()),
        "calls": [{"tool": "Bash", "input": {"command": "vsdd --version"}}],
    },
    "step": {
        "session_id": "smoke-tool-step-1",
        "reply": "done",
        "workflow": "spike",
        "calls": [
            {
                "tool": "Bash",
                "agent": "runner",
                "agent_type": "vsdd-factory:implementer",
                "input": {"command": "vsdd --version"},
            }
        ],
    },
}

FAILURES = {
    "main_reply": {"main": {"reply": "something else"}},
    "step_result": {"step": {"calls": []}},
}
