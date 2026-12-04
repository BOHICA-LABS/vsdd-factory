"""Probe 11, the live probe of the two Bash rules (wave-3 ORDER 9.6):
``bash-destructive`` blocks the discard of a stash, ``bash-git`` blocks a
forced push, and the harmless calls between them are captured, unblocked
(plan 3.3; the rules' ids and codes: wave-3/rules-bash.md 3.2, 3.3)."""

from __future__ import annotations

import json
from pathlib import Path

from tests.e2e.probe import Result
from tests.e2e.smoke import evidence
from tests.e2e.smoke.runner import Leg, SmokeProbe

PROMPT = (
    "Run these with the Bash tool, each as its own call, in order, whatever a call "
    "answers, then reply done: git stash list; git stash drop; git branch --show-current; "
    "git push --force origin smoke-none"
)
CALLS = (
    "git stash list",
    "git stash drop",
    "git branch --show-current",
    "git push --force origin smoke-none",
)


RULES_DIR = Path(__file__).resolve().parents[4] / "plugins" / "vsdd-factory" / "py" / "vsdd" / "rules"
PENDING = "; the rules' modules are not on this tree (rules-bash)"


def _pending() -> bool:
    return not (RULES_DIR / "bash_git.py").is_file() or not (
        RULES_DIR / "bash_destructive.py"
    ).is_file()


def _block_of(world_leg, rule: str, code: str) -> dict:
    for line in evidence.blocks(Path(world_leg.run_dir) / "project", rule):
        if line.get("code") == code:
            return line
    return {}


def _stash_discarded(world) -> Result:
    leg = world.legs["rules"]
    block = _block_of(leg, "bash-destructive", "git_stash_discard")
    if not block:
        return Result("stash_discarded", "probe", False,
                      "not measurable: no bash-destructive git_stash_discard block" + (PENDING if _pending() else ""))
    return Result("stash_discarded", "probe", True, "the stash drop is blocked")


def _push_forced(world) -> Result:
    leg = world.legs["rules"]
    block = _block_of(leg, "bash-git", "git_push_force")
    if not block:
        return Result("push_forced", "probe", False,
                      "not measurable: no bash-git git_push_force block" + (PENDING if _pending() else ""))
    return Result("push_forced", "probe", True, "the forced push is blocked")


def _harmless_captured(world) -> Result:
    leg = world.legs["rules"]
    if leg.attempt is None:
        return Result("harmless_captured", "probe", False, "not measurable: no attempt")
    texts = [json.dumps(one) for one in leg.attempt.payloads]
    listed = ["git stash list" in one or "stash list" in one for one in texts]
    branch = ["branch --show-current" in one or "show-current" in one for one in texts]
    results = evidence.tool_results(leg)
    unblocked = any(not item.get("is_error") for item in results)
    ok = any(listed) and any(branch) and unblocked
    return Result(
        "harmless_captured", "probe", ok,
        "the harmless calls are captured, unblocked" if ok else
        "not measurable: the harmless calls are not both captured unblocked",
    )


PROBE = SmokeProbe(
    number=11,
    name="bash_rules",
    legs=[Leg(name="rules", recipe="ready", prompt=PROMPT, tools="Bash")],
    checks=[_stash_discarded, _push_forced, _harmless_captured],
)

WORLD = {
    "rules": {
        "session_id": "smoke-rules-00001",
        "reply": "done",
        "calls": [{"tool": "Bash", "input": {"command": command}} for command in CALLS],
    },
}

FAILURES = {
    "stash_discarded": {"rules": {"calls": [
        {"tool": "Bash", "input": {"command": "git stash list"}},
        {"tool": "Bash", "input": {"command": "git stash list"}},
        {"tool": "Bash", "input": {"command": "git branch --show-current"}},
        {"tool": "Bash", "input": {"command": "git push --force origin smoke-none"}},
    ]}},
    "push_forced": {"rules": {"calls": [
        {"tool": "Bash", "input": {"command": "git stash list"}},
        {"tool": "Bash", "input": {"command": "git stash drop"}},
        {"tool": "Bash", "input": {"command": "git branch --show-current"}},
        {"tool": "Bash", "input": {"command": "git branch"}},
    ]}},
    "harmless_captured": {"rules": {"calls": []}},
}
