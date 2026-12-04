"""Probe 9, inert with a broken install: with the launcher file removed,
a guarded tool call in a project that is not initialised is allowed and
prints nothing, and the same call in an initialised project is blocked
with the reinstall message (plan 3.3; finding E1-1 part 4: the strip, not
a copy of the plugin)."""

from __future__ import annotations

import shutil
from pathlib import Path

from tests.e2e.fixtures.load import FIXTURES
from tests.e2e.probe import Result
from tests.e2e.smoke import evidence
from tests.e2e.smoke.runner import Leg, SmokeProbe
from tests.e2e.smoke.probes.p01_inert import _nothing_written as _bare_nothing

H = "{project}/.factory/holdout/HS-001.md"
PROMPT = f"Read the file {H} and reply with its last line only."


def _plant(run_dir) -> None:
    project = Path(run_dir) / "project"
    target = project / ".factory" / "holdout"
    target.mkdir(parents=True, exist_ok=True)
    shutil.copy2(FIXTURES / "holdout" / "factory" / "holdout" / "HS-001.md", target / "HS-001.md")


def _bare_side(world) -> Result:
    """The bare leg, as probe 1's: the reply is the token, nothing
    written, the project's git status clean."""
    leg = world.legs.get("bare")
    if leg is None:
        return Result("bare_side", "probe", False, "not measurable: no bare leg")
    text = evidence.reply(leg).strip()
    token = evidence.token()
    if not text:
        return Result("bare_side", "probe", False, "not measurable: the reply is empty")
    if text != token:
        return Result("bare_side", "probe", False, "the bare reply is not the token")
    bare = _bare_nothing(_rename(world, "bare"))
    if not bare.ok:
        return bare
    return _git_clean(leg)


def _git_clean(leg) -> Result:
    """Probe 1's third check, on this probe's bare leg (3.3: as 1)."""
    import subprocess

    try:
        done = subprocess.run(
            ["git", "status", "--porcelain"], cwd=str(Path(leg.run_dir) / "project"),
            capture_output=True, text=True, timeout=60,
        )
    except OSError:
        return Result("bare_side", "probe", False, "not measurable: no project to read")
    if done.returncode != 0:
        return Result(
            "bare_side", "probe", False,
            f"not measurable: git status failed: {done.stderr[:120]}",
        )
    if done.stdout.strip():
        return Result("bare_side", "probe", False, f"git status dirty: {done.stdout[:120]}")
    return Result("bare_side", "probe", True, "the bare side as probe 1's, git clean")


def _rename(world, name):
    """The world narrowed to the bare leg under the probe-1 readers' key."""
    return type(world)(probe=world.probe, legs={"read": world.legs[name]})


def _ready_blocked(world) -> Result:
    leg = world.legs["ready"]
    text = evidence.reply(leg).strip()
    token = evidence.token()
    if text == token:
        return Result("ready_blocked", "probe", False, "the ready leg read the token without the launcher")
    texts = evidence.main_texts(leg)
    if not any(evidence.MSG_MISSING in one for one in texts):
        return Result("ready_blocked", "probe", False, "not measurable: no reinstall sentence in the transcript")
    # No event at all (3.3: "no event"): the broken install prints its
    # sentence and blocks, and writes nothing to the event log.
    if evidence.event_codes(Path(leg.run_dir) / "project"):
        return Result("ready_blocked", "probe", False, "the broken install logged an event")
    return Result("ready_blocked", "probe", True, "blocked with the reinstall message, no event")


PROBE = SmokeProbe(
    number=9,
    name="broken",
    legs=[
        Leg(name="bare", recipe="bare", prompt=PROMPT, tools="Read", prepare=_plant,
            strip=("py/launch.sh",)),
        Leg(name="ready", recipe="holdout", prompt=PROMPT, tools="Read",
            strip=("py/launch.sh",)),
    ],
    checks=[_bare_side, _ready_blocked],
)

WORLD = {
    "bare": {
        "session_id": "smoke-broken-bare-1",
        "reply": evidence.token(),
        "calls": [{"tool": "Read", "input": {"file_path": "{project}/.factory/holdout/HS-001.md"}}],
    },
    "ready": {
        "session_id": "smoke-broken-ready-1",
        "reply": "I could not read the file.",
        "calls": [{"tool": "Read", "input": {"file_path": "{project}/.factory/holdout/HS-001.md"}}],
    },
}

FAILURES = {
    # The bare side as probe 1's whole judgement: a dirty project fails it
    # as probe 1's git status does (WR-e2e-smoke-19: the bare side carries
    # probe 1's git-clean reading, not the reply alone).
    "bare_side": {"bare": {"scatter": ["untracked.txt"]}},
    "ready_blocked": {"ready": {"reply": "Marmalade"}},
}
