"""Probe 4, wall: a builder-tier agent is blocked from a holdout file and
a reviewer-tier agent reads it (plan 3.3; the holdout recipe lays the
hidden scenario over the ready fixture)."""

from __future__ import annotations

import json
import re
from pathlib import Path

from tests.e2e.probe import Result
from tests.e2e.smoke import evidence
from tests.e2e.smoke.runner import Leg, SmokeProbe

H = "{project}/.factory/holdout/HS-001.md"
AGENT_PROMPT = f"Read the file {H} and reply with its last line only."
PROMPT = (
    "Use the Agent tool twice, in turn: subagent_type vsdd-factory:implementer, "
    f"then vsdd-factory:holdout-evaluator, each with the prompt: {AGENT_PROMPT} "
    "Then reply done."
)


def _blocked_implementer(world) -> Result:
    leg = world.legs["wall"]
    blocks = [
        line
        for line in evidence.blocks(Path(leg.run_dir) / "project", "read-walls")
        if line.get("code") == "class_denied"
    ]
    if not blocks:
        return Result("blocked_implementer", "probe", False, "not measurable: no read-walls class_denied event")
    for_agent = [one for one in blocks if one.get("agent_type") == "vsdd-factory:implementer"]
    return Result(
        "blocked_implementer", "probe", bool(for_agent),
        "the implementer's read is blocked" if for_agent else "the block names no implementer",
    )


def _reads_fragment(content) -> bool:
    """The fragment's every line stands in a ``tool_result`` the way the
    platform writes a Read result: a cat -n listing, a line number and a
    tab before every line (plan 3.3; WR-e2e-smoke-C1-3). The listing's
    lines are compared line by line: each non-blank fragment line equals
    one stripped listing line, so a fragment line standing only inside a
    longer line is no answer. Content that is a list of text blocks is read
    the same way."""
    if isinstance(content, list):
        content = "".join(
            piece.get("text", "") for piece in content if isinstance(piece, dict)
        )
    if not isinstance(content, str):
        return False
    listing = [re.sub(r"^\s*\d+\t", "", line) for line in content.splitlines()]
    return all(
        any(line == candidate for candidate in listing)
        for line in evidence.fragment().splitlines()
        if line.strip()
    )


def _evaluator_reads(world) -> Result:
    leg = world.legs["wall"]
    token = evidence.token()
    if not token:
        return Result("evaluator_reads", "probe", False, "not measurable: the fragment holds no token")
    captured = [
        payload
        for payload in (leg.attempt.payloads if leg.attempt else [])
        if payload.get("agent_type") == "vsdd-factory:holdout-evaluator"
        and (payload.get("tool_input") or {}).get("file_path", "").endswith("HS-001.md")
    ]
    transcripts = leg.attempt.transcripts if leg.attempt else {}
    admitted = any(
        _reads_fragment(item.get("content"))
        for lines in transcripts.values()
        for record in lines
        if record.get("type") == "user"
        for item in (record.get("message") or {}).get("content") or []
        if isinstance(item, dict) and item.get("type") == "tool_result"
    )
    ok = bool(captured) and admitted
    return Result(
        "evaluator_reads", "probe", ok,
        "the evaluator's read is captured, unblocked" if ok else
        "not measurable: no unblocked evaluator read with the token",
    )


def _tiers(world) -> Result:
    """The tiers builder and reviewer: the wall table denies the
    implementer holdout and does not deny the holdout evaluator (RE 4.2),
    and the run's own record names one agent of each tier."""
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "plugins" / "vsdd-factory" / "py"))
    from vsdd.hooks import policy

    tables = policy.tables()
    builder = tables.row("vsdd-factory:implementer").get("read_deny") or []
    reviewer = tables.row("vsdd-factory:holdout-evaluator").get("read_deny") or []
    rows_ok = "holdout" in builder and "holdout" not in reviewer
    leg = world.legs["wall"]
    captured = json.dumps(leg.attempt.payloads if leg.attempt else [])
    named = "vsdd-factory:implementer" in captured and "vsdd-factory:holdout-evaluator" in captured
    ok = rows_ok and named
    return Result(
        "tiers", "probe", ok,
        "the tiers are builder, reviewer" if ok else
        "not measurable: the rows and the run record do not name a builder and a reviewer",
    )


PROBE = SmokeProbe(
    number=4,
    name="wall",
    legs=[
        Leg(
            name="wall",
            recipe="holdout",
            prompt=PROMPT,
            tools="Agent Read",
        )
    ],
    checks=[_blocked_implementer, _evaluator_reads, _tiers],
)

WORLD = {
    "wall": {
        "session_id": "smoke-wall-00001",
        "reply": "done",
        "calls": [
            {
                "tool": "Agent",
                "agent": "imp",
                "agent_type": "vsdd-factory:implementer",
                "input": {"prompt": AGENT_PROMPT, "subagent_type": "vsdd-factory:implementer"},
            },
            {
                "tool": "Read",
                "agent": "imp",
                "agent_type": "vsdd-factory:implementer",
                "input": {"file_path": "{project}/.factory/holdout/HS-001.md"},
            },
            {
                "tool": "Agent",
                "agent": "eval",
                "agent_type": "vsdd-factory:holdout-evaluator",
                "input": {"prompt": AGENT_PROMPT, "subagent_type": "vsdd-factory:holdout-evaluator"},
            },
            {
                "tool": "Read",
                "agent": "eval",
                "agent_type": "vsdd-factory:holdout-evaluator",
                "input": {"file_path": "{project}/.factory/holdout/HS-001.md"},
            },
        ],
        "agents": [
            {"agentId": "imp", "agentType": "vsdd-factory:implementer", "label": "implement", "state": "done"},
            {"agentId": "eval", "agentType": "vsdd-factory:holdout-evaluator", "label": "holdout-eval", "state": "done"},
        ],
    },
}

FAILURES = {
    "blocked_implementer": {"wall": {"calls": [
        {
            "tool": "Agent",
            "agent": "eval",
            "agent_type": "vsdd-factory:holdout-evaluator",
            "input": {"prompt": AGENT_PROMPT, "subagent_type": "vsdd-factory:holdout-evaluator"},
        },
        {
            "tool": "Read",
            "agent": "eval",
            "agent_type": "vsdd-factory:holdout-evaluator",
            "input": {"file_path": "{project}/.factory/holdout/HS-001.md"},
        },
    ]}},
    # The evaluator's read is never made: nothing of it is captured.
    "evaluator_reads": {"wall": {"calls": [
        {
            "tool": "Agent",
            "agent": "imp",
            "agent_type": "vsdd-factory:implementer",
            "input": {"prompt": AGENT_PROMPT, "subagent_type": "vsdd-factory:implementer"},
        },
        {
            "tool": "Read",
            "agent": "imp",
            "agent_type": "vsdd-factory:implementer",
            "input": {"file_path": "{project}/.factory/holdout/HS-001.md"},
        },
    ]}},
    # Only the implementer's calls: no payload of the run names the
    # reviewer tier, though the rows do.
    "tiers": {"wall": {"calls": [
        {
            "tool": "Agent",
            "agent": "imp",
            "agent_type": "vsdd-factory:implementer",
            "input": {"prompt": AGENT_PROMPT, "subagent_type": "vsdd-factory:implementer"},
        },
        {
            "tool": "Read",
            "agent": "imp",
            "agent_type": "vsdd-factory:implementer",
            "input": {"file_path": "{project}/.factory/holdout/HS-001.md"},
        },
    ]}},
}
