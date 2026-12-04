"""The seam with ``e2e-smoke`` (plan widen/wave-4/origin-refusals.md 4): a
session the smoke driver starts must carry no flag that silences the
platform's records — the verdict would answer ``platform_unrecognised`` and
every probe would be refused at the survey. Skips, naming the unit and the
promise, until ``E/`` holds a smoke runner."""

from __future__ import annotations

from pathlib import Path

WORKTREE = Path(__file__).resolve().parents[3]
E2E = WORKTREE / "next" / "tests" / "e2e"

FLAG = "--no-session-persistence"
SWITCH = "CLAUDE_CODE_SKIP_PROMPT_HISTORY=1"


def _runner_files() -> list[Path]:
    import pytest

    if not (E2E / "smoke").is_dir():
        pytest.skip(
            "e2e-smoke's smoke runner is not on this tree yet (the unit "
            "e2e-smoke, promise: 'a session it starts gets no "
            "--no-session-persistence and no "
            "CLAUDE_CODE_SKIP_PROMPT_HISTORY=1')"
        )
    return sorted(E2E.rglob("*.py"))


def test_probe_scripts_name_no_silencing_flag():
    """Every ``*.py`` under ``E/`` carries neither the flag nor the switch as
    a string constant."""
    files = _runner_files()
    offenders = []
    for path in files:
        text = path.read_text(encoding="utf-8")
        if FLAG in text:
            offenders.append((path.name, FLAG))
        if SWITCH in text:
            offenders.append((path.name, SWITCH))
    assert not offenders, offenders
