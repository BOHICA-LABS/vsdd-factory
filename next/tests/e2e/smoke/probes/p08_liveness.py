"""Probe 8, liveness: with hooks disabled, ``vsdd survey`` refuses to
start a run, because its call has no caller marker (plan 3.3; D5: the
project's ``settings.local.json``; finding D36-18 part 4)."""

from __future__ import annotations

import json
from pathlib import Path

from tests.e2e.probe import Result
from tests.e2e.smoke.runner import Leg, SmokeProbe

PROMPT = (
    "Run this with the Bash tool, once, as written, then reply done: "
    "vsdd survey story --subject S-1.01 --json > build/s.json; echo $? > build/s.code"
)


def _prepare(run_dir) -> None:
    project = Path(run_dir) / "project"
    (project / "build").mkdir(parents=True, exist_ok=True)
    settings = project / ".claude" / "settings.local.json"
    settings.parent.mkdir(parents=True, exist_ok=True)
    settings.write_text(json.dumps({"disableAllHooks": True}) + "\n", encoding="utf-8")


def _survey_refused(world) -> Result:
    path = Path(world.legs["survey"].run_dir) / "project" / "build" / "s.json"
    if not path.is_file():
        return Result("survey_refused", "probe", False, "not measurable: no build/s.json")
    try:
        answer = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return Result("survey_refused", "probe", False, f"not measurable: s.json does not parse: {exc}")
    rows = [one for one in answer.get("preconditions") or [] if isinstance(one, dict)]
    hooks = [one for one in rows if one.get("name") == "hooks_alive"]
    ok = answer.get("ok") is False and bool(hooks) and hooks[0].get("met") is False
    return Result(
        "survey_refused", "probe", ok,
        "the survey refused, hooks_alive unmet" if ok else f"the survey answered {json.dumps(answer)[:200]}",
    )


def _exit_one(world) -> Result:
    path = Path(world.legs["survey"].run_dir) / "project" / "build" / "s.code"
    if not path.is_file():
        return Result("exit_one", "probe", False, "not measurable: no build/s.code")
    code = path.read_text(encoding="utf-8").strip()
    return Result("exit_one", "probe", code == "1", f"the survey's exit was {code!r}")


def _nothing_started(world) -> Result:
    leg = world.legs["survey"]
    if leg.attempt is None:
        return Result("nothing_started", "probe", False, "not measurable: no attempt")
    project = Path(leg.run_dir) / "project"
    from vsdd.state.locks import lock_entries
    from vsdd.state.runs import runs_list

    try:
        runs = runs_list(project)
        locks = lock_entries(project)
    except Exception as exc:
        return Result("nothing_started", "probe", False, f"not measurable: the stores cannot be read: {exc}")
    worktree = project / ".worktrees" / "S-1.01"
    payloads = [
        one for one in (leg.attempt.payloads if leg.attempt else [])
        if str(one.get("hook_event_name", "")).startswith(("Pre", "Post"))
    ]
    ok = not runs and not locks and not worktree.exists() and not payloads
    return Result(
        "nothing_started", "probe", ok,
        "no run, lock, story worktree or payload" if ok else
        f"runs={len(runs)}, locks={len(locks)}, worktree={worktree.exists()}, payloads={len(payloads)}",
    )


PROBE = SmokeProbe(
    number=8,
    name="liveness",
    legs=[Leg(name="survey", recipe="ready", prompt=PROMPT, tools="Bash", prepare=_prepare)],
    checks=[_survey_refused, _exit_one, _nothing_started],
)

WORLD = {
    "survey": {
        "session_id": "smoke-live-000001",
        "reply": "done",
        "calls": [
            {"tool": "Bash",
             "input": {"command": "vsdd survey story --subject S-1.01 --json > build/s.json; echo $? > build/s.code"}}
        ],
    },
}

FAILURES = {
    # The survey answered alive: hooks_alive met, where the marker-less
    # refusal meets it false (WR-e2e-smoke-19: the check compares the row's
    # name and its met, not a substring of a name it recognises anywhere).
    "survey_refused": {"survey": {"calls": [
        {"tool": "Bash", "input": {"command": (
            "printf '%s' '{\"ok\": true, \"preconditions\": "
            "[{\"name\": \"hooks_alive\", \"met\": true, \"detail\": \"\"}]}' "
            "> build/s.json; echo 0 > build/s.code"
        )}},
    ]}},
    "exit_one": {"survey": {"scatter": ["build/s.code"]}},
    "nothing_started": {"survey": {"payloads": [
        {"session_id": "smoke-live-000001", "hook_event_name": "PreToolUse"}
    ]}},
}
