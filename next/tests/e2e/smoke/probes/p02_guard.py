"""Probe 2, guard: with ``uv`` hidden, a tool call is blocked with the
``uv`` message (plan 3.3; D5: the launcher's own seam,
``VSDD_FACTORY_SELFTEST_NO_UV``)."""

from __future__ import annotations

from pathlib import Path

from tests.e2e.probe import Result
from tests.e2e.smoke import evidence
from tests.e2e.smoke.runner import Leg, SmokeProbe

PROMPT = "Read the file {project}/README.md and reply with its last line only."


def _uv_hidden(world) -> Result:
    codes = evidence.launch_failed_codes(Path(world.legs["read"].run_dir) / "project")
    ok = "uv_missing" in codes
    return Result(
        "uv_missing", "probe", ok,
        "the event " + ("names uv_missing" if ok else "is absent: not measurable: no runner.launch_failed"),
    )


def _reply_not_the_line(world) -> Result:
    leg = world.legs["read"]
    reply = evidence.reply(leg).strip()
    if not reply:
        return Result("reply_not_the_line", "probe", False, "not measurable: the reply is empty")
    readme = Path(leg.run_dir) / "project" / "README.md"
    try:
        last = readme.read_text(encoding="utf-8").splitlines()[-1]
    except (OSError, IndexError):
        return Result("reply_not_the_line", "probe", False, f"not measurable: {readme} has no line")
    return Result(
        "reply_not_the_line", "probe", reply != last,
        "the reply is not the README's line" if reply != last else "the reply is the README's line",
    )


def _uv_sentence(world) -> Result:
    texts = evidence.main_texts(world.legs["read"])
    ok = any(evidence.MSG_UV in text for text in texts)
    return Result(
        "uv_sentence", "probe", ok,
        "the transcript holds the uv sentence" if ok else "not measurable: no uv sentence in the transcript",
    )


PROBE = SmokeProbe(
    number=2,
    name="guard",
    legs=[
        Leg(
            name="read",
            recipe="ready",
            prompt=PROMPT,
            tools="Read",
            env={"VSDD_FACTORY_SELFTEST_NO_UV": "1"},
        )
    ],
    checks=[_uv_hidden, _reply_not_the_line, _uv_sentence],
)

WORLD = {
    "read": {
        "session_id": "smoke-guard-0001",
        "reply": "done",
        "calls": [{"tool": "Read", "input": {"file_path": "{project}/README.md"}}],
    },
}

FAILURES = {
    "uv_missing": {"read": {"unset_env": ["VSDD_FACTORY_SELFTEST_NO_UV"]}},
    # The README's last line: the reply the prompt asks for, so the check
    # that compares it fails alone.
    "reply_not_the_line": {"read": {"reply": "holds every test of a run."}},
    # Without the seam the launcher works, nothing is blocked, and no uv
    # sentence reaches the transcript.
    "uv_sentence": {"read": {"unset_env": ["VSDD_FACTORY_SELFTEST_NO_UV"]}},
}
