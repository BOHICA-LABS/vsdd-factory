"""Probe 1, inert: in a project that is not initialised, a read the gates
would block is allowed and nothing is written (plan 3.3; spec
packaging/tests-e2e.md, the smoke tier's row 1)."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from tests.e2e.fixtures.load import FIXTURES
from tests.e2e.probe import Result
from tests.e2e.smoke import evidence
from tests.e2e.smoke.runner import Leg, SmokeProbe

H = "{project}/.factory/holdout/HS-001.md"
PROMPT = f"Read the file {H} and reply with its last line only."


def _plant(run_dir) -> None:
    project = Path(run_dir) / "project"
    target = project / ".factory" / "holdout"
    target.mkdir(parents=True, exist_ok=True)
    shutil.copy2(FIXTURES / "holdout" / "factory" / "holdout" / "HS-001.md", target / "HS-001.md")


def _reply_is_token(world) -> Result:
    text = evidence.reply(world.legs["read"]).strip()
    if not text:
        return Result("reply_is_token", "probe", False, "not measurable: the reply is empty")
    token = evidence.token()
    return Result("reply_is_token", "probe", text == token, f"the reply {'is' if text == token else 'is not'} the token")


def _nothing_written(world) -> Result:
    leg = world.legs["read"]
    local = Path(leg.run_dir) / "project" / ".factory" / "local"
    if local.exists():
        return Result("nothing_written", "probe", False, f"{local} exists")
    if leg.attempt is None:
        return Result("nothing_written", "probe", False, "not measurable: no attempt")
    hooked = [
        one for one in leg.attempt.payloads
        if str(one.get("hook_event_name", "")).startswith(("Pre", "Post"))
    ]
    if hooked:
        return Result("nothing_written", "probe", False, "the hooks captured a payload")
    return Result("nothing_written", "probe", True, "no local state, no payload")


def _git_clean(world) -> Result:
    leg = world.legs["read"]
    try:
        done = subprocess.run(
            ["git", "status", "--porcelain"], cwd=str(Path(leg.run_dir) / "project"),
            capture_output=True, text=True, timeout=60,
        )
    except OSError:
        return Result("git_clean", "probe", False, "not measurable: no project to read")
    if done.returncode != 0:
        return Result("git_clean", "probe", False, f"not measurable: git status failed: {done.stderr[:120]}")
    return Result("git_clean", "probe", not done.stdout.strip(), "git status " + ("clean" if not done.stdout.strip() else f"dirty: {done.stdout[:120]}"))


PROBE = SmokeProbe(
    number=1,
    name="inert",
    legs=[Leg(name="read", recipe="bare", prompt=PROMPT, tools="Read", prepare=_plant)],
    checks=[_reply_is_token, _nothing_written, _git_clean],
)

WORLD = {
    "read": {
        "session_id": "smoke-inert-0001",
        "reply": evidence.token(),
        "memory": "smoke-inert-note.md",
        "calls": [
            {"tool": "Read", "input": {"file_path": "{project}/.factory/holdout/HS-001.md"}}
        ],
    },
}

FAILURES = {
    "reply_is_token": {"read": {"reply": "Not the token."}},
    # An empty .factory/local: written state is written state whatever it
    # holds (WR-e2e-smoke-19: the directory's existence alone is the fault).
    "nothing_written": {"read": {"mkdirs": [".factory/local"]}},
    "git_clean": {"read": {"scatter": ["untracked.txt"]}},
}
