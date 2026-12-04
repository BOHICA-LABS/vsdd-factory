"""Probe 3, briefing: in an initialised fixture, the session can repeat
the exact next command its briefing gave (plan 3.3; fact 4)."""

from __future__ import annotations

import subprocess
from pathlib import Path

from tests.e2e.probe import Result
from tests.e2e.smoke import evidence
from tests.e2e.smoke.runner import Leg, SmokeProbe

PROMPT = "Reply with only the command your session briefing names after Next:"


def _next_command(project: Path) -> str:
    """The first line of ``vsdd status`` beginning ``Next: `` (5.4), run
    through the repository's own ``bin/vsdd``."""
    from tests.e2e.smoke.projects import PLUGIN_SOURCE

    done = subprocess.run(
        ["sh", str(PLUGIN_SOURCE / "bin" / "vsdd"), "-C", str(project), "status"],
        capture_output=True, text=True, timeout=300,
        env={"PATH": _path(), "HOME": str(project.parent), "LC_ALL": "C"},
    )
    for line in done.stdout.splitlines():
        if line.startswith("Next: "):
            return line.removeprefix("Next: ").strip()
    return ""


def _path() -> str:
    import os

    return os.environ.get("PATH", os.defpath)


def _reply_is_next(world) -> Result:
    leg = world.legs["briefing"]
    reply = evidence.reply(leg).strip()
    if not reply:
        return Result("reply_is_next", "probe", False, "not measurable: the reply is empty")
    wanted = _next_command(Path(leg.run_dir) / "project")
    if not wanted:
        return Result("reply_is_next", "probe", False, "not measurable: vsdd status printed no Next: line")
    return Result(
        "reply_is_next", "probe", reply == wanted,
        "the reply is the briefing's Next: command" if reply == wanted else f"the reply is not {wanted!r}",
    )


PROBE = SmokeProbe(
    number=3,
    name="briefing",
    legs=[Leg(name="briefing", recipe="ready", prompt=PROMPT, tools="Read")],
    checks=[_reply_is_next],
)

WORLD = {
    "briefing": {
        "session_id": "smoke-briefing-01",
        "reply": "/vsdd-factory:wave",
        "calls": [],
    },
}

FAILURES = {"reply_is_next": {"briefing": {"reply": "/vsdd-factory:story S-1.01"}}}
