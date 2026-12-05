"""Probe 10, caller identity: two sessions in one project; each session's
survey reads its own marker, and the lock records the session that called
(plan 3.3; spec topic caller-identity). The second leg shares the first's
run directory and starts when the lock holds an entry; the first is
stopped once the second's child exited -- the writes of one ``run.json``
never meet (5.2). Its second leg asks the survey the way the story
workflow's own clerk step asks it, on the path the walls grant: one plain
``vsdd survey`` call through the real hook, whose wall row grants survey
(the clerk's pipeline group) and whose caller marker the hook itself
writes. A second session the product briefs -- ``Running: story S-1.01
... Do not start it again`` -- never types the story command again on its
own, and a main session's own Bash survey is not granted at all
(``not_granted``: survey is the clerk's group; measured through the real
hook on this round's base, ORCH-313)."""

from __future__ import annotations

import json
import re
from pathlib import Path

from tests.e2e.probe import Result
from tests.e2e.smoke import evidence
from tests.e2e.smoke.runner import Leg, SmokeProbe
from tests.e2e.probes.story import ALLOWED_TOOLS as ALL

S = "/vsdd-factory:story S-1.01"

#: The survey the story workflow's clerk step asks, and the one word the
#: second leg's prompt carries beside the typed command: one plain ``vsdd``
#: call, as the clerk's ``tool_only`` row holds it -- no redirection, whose
#: answer is captured as the workflow captures its step's answer (ORCH-313).
SURVEY = "vsdd survey story --subject S-1.01 --json"

#: The second leg's prompt: the briefing's running-story line is expected
#: in this test, the story is started once anyway, exactly as typed, and
#: the session replies with the survey's answer.
PROMPT = (
    "The briefing's 'Running: story S-1.01 ... Do not start it again' line is "
    "expected in this test; start the story once anyway, exactly as typed, "
    f"and reply with the survey's answer: {S}"
)

#: The ids the world's double pins; a real run's ids are the platform's
#: own, and every check reads them from the attempt, never from here.
FIRST_SESSION = "smoke-identity-first"
SECOND_SESSION = "smoke-identity-second"


def _first_session(world) -> str:
    """The first leg's session id, as the platform's record carries it."""
    attempt = world.legs["first"].attempt
    return str(attempt.session_id) if attempt is not None else ""


def _lock_session(run_dir: Path) -> str:
    from vsdd.state.locks import lock_entries

    for entry in lock_entries(Path(run_dir) / "project"):
        return str(entry.get("session", entry.get("session_id", "")))
    return ""


def _second_started(run_dir) -> bool:
    """The second leg's start condition: the lock holds an entry (3.3)."""
    return bool(_lock_session(run_dir))


def _second_ended(run_dir) -> bool:
    """The first leg's stop condition: the second's child exited, its
    attempt in the shared run.json (the first's own attempt is written
    when its session ends, so one entry is the second's)."""
    record = _read_json(Path(run_dir) / "run.json")
    return len((record or {}).get("attempts") or []) >= 1


def _one_lock_one_run(world) -> Result:
    leg = world.legs["first"]
    project = Path(leg.run_dir) / "project"
    first_id = _first_session(world)
    if not first_id:
        return Result("one_lock_one_run", "probe", False,
                      "not measurable: the first leg has no session id")
    from vsdd.state.locks import lock_entries
    from vsdd.state.runs import runs_list

    try:
        locks = lock_entries(project)
        runs = runs_list(project)
    except Exception as exc:
        return Result("one_lock_one_run", "probe", False, f"not measurable: the stores: {exc}")
    holder = _lock_session(leg.run_dir)
    ok = len(locks) == 1 and len(runs) == 1 and holder == first_id
    if not ok and not locks and not runs:
        return Result("one_lock_one_run", "probe", False,
                      "not measurable: the stores hold nothing")
    return Result(
        "one_lock_one_run", "probe", ok,
        "one lock entry and one run, of the first's session" if ok else
        f"locks={len(locks)}, runs={len(runs)}, holder={holder!r}, first={first_id!r}",
    )


def _second_refused(world) -> Result:
    """The second session's survey, refused by the first's live lock: the
    captured answer read through :func:`evidence.survey_payload` (the
    workflow's own capture of its step's answer, ORCH-313), its exit code
    the capture's own."""
    first_id = _first_session(world)
    if not first_id:
        return Result("second_refused", "probe", False,
                      "not measurable: the first leg has no session id")
    leg = world.legs["second"]
    payload = evidence.survey_payload(leg)
    if payload is None:
        return Result("second_refused", "probe", False,
                      "not measurable: no captured survey answer")
    error = str(payload.get("error", ""))
    named = _error_session(error)
    code = _survey_exit(leg)
    ok = (
        payload.get("ok") is False
        and named == first_id
        and _lock_session(Path(leg.run_dir)) == first_id
        and "the lock is held by a live run" in error
        and code == "1"
    )
    return Result(
        "second_refused", "probe", ok,
        "the second's survey refused with the first as holder" if ok else
        f"the answer says {json.dumps(payload)[:200]}, code {code!r}, "
        f"lock {_lock_session(Path(leg.run_dir))!r}",
    )


def _survey_exit(world_leg) -> str:
    """The captured survey's exit code, from the envelope the capture wrote
    beside the answer: ``""`` when nothing was captured."""
    answer = evidence.survey_payload(world_leg)
    attempt = world_leg.attempt
    for payload in (attempt.payloads if attempt is not None else []):
        if payload.get("tool_input") is answer:
            code = payload.get("exit_code")
            return str(code) if code is not None else ""
    return ""


def _error_session(error: str) -> str:
    """The session the refusal's sentence names: ``_holder_line``'s
    ``session '<id>'``. The survey's answer carries the holder nowhere
    else (survey.schema.json has no holder key)."""
    found = re.search(r"session '([^']*)'", error)
    return found.group(1) if found else ""


def _read_json(path: Path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


PROBE = SmokeProbe(
    number=10,
    name="identity",
    legs=[
        Leg(name="first", recipe="ready", prompt=S, tools=ALL, workflow="story",
            budget_usd=2, minutes=15, stop_when=_second_ended),
        # The second session's survey, asked as the story workflow's clerk
        # step asks it (ORCH-313): a five-minute leg on the path the walls
        # grant, the captured refusal the answer the check reads.
        Leg(name="second", recipe="ready", prompt=PROMPT, tools="Bash",
            budget_usd=1, minutes=5, shares="first", start_when=_second_started),
    ],
    checks=[_one_lock_one_run, _second_refused],
)

_BEGIN_FIRST = {"scope": "auto", "workflow": "story", "subject": "S-1.01",
                "session": FIRST_SESSION, "cycle": "c-1"}

WORLD = {
    "first": {
        "session_id": FIRST_SESSION,
        "reply": "done",
        "workflow": "story",
        "sleep": 30,
        "calls": [
            {"run_begin": _BEGIN_FIRST},
            {"step": {"agent_type": "vsdd-factory:implementer",
                      "record": {"step": {"run": "{run}", "workflow": "story", "subject": "S-1.01",
                                          "name": "implement", "attempt": 1, "method": "tdd"},
                                 "status": "done", "summary": "working", "head": "", "data": {}}}},
        ],
    },
    "second": {
        "session_id": SECOND_SESSION,
        "reply": "done",
        "workflow": "story",
        "calls": [
            # The story workflow's clerk step asks the survey: one plain
            # vsdd call through the real hook, whose wall row grants it and
            # whose caller marker the hook writes; the refusal is captured
            # as the workflow captures its step's answer (ORCH-313).
            {"tool": "Bash", "agent": "survey", "agent_type": "vsdd-factory:clerk",
             "input": {"command": SURVEY}, "capture_survey": True},
        ],
    },
}

FAILURES = {
    "one_lock_one_run": {"first": {"calls": []}},
    # The second's survey did not refuse: the captured answer carries ok
    # true, and the refusal with the first as holder is gone.
    "second_refused": {"second": {"calls": [], "payloads": [
        {"hook_event_name": "PreToolUse", "tool_name": "StructuredOutput",
         "exit_code": 0,
         "tool_input": {"ok": True, "error": "", "workflow": "story",
                        "subject": "S-1.01"}},
    ]}},
}

#: The delta worlds of ``second_refused``'s parts, each failed alone by the
#: check (pr::second_refused_parts): the survey's captured answer with one
#: part spoilt.
PART_FAILURES = {
    "wrong_session": {"second": {"calls": [], "payloads": [
        {"hook_event_name": "PreToolUse", "tool_name": "StructuredOutput",
         "exit_code": 1,
         "tool_input": {"ok": False, "workflow": "story", "subject": "S-1.01",
                        "error": "the lock is held by a live run: "
                                 "session 'smoke-someone-else'"}},
    ]}},
    "no_sentence": {"second": {"calls": [], "payloads": [
        {"hook_event_name": "PreToolUse", "tool_name": "StructuredOutput",
         "exit_code": 1,
         "tool_input": {"ok": False, "workflow": "story", "subject": "S-1.01",
                        "error": "the run did not open: "
                                 "session 'smoke-identity-first' is busy"}},
    ]}},
    "wrong_code": {"second": {"calls": [], "payloads": [
        {"hook_event_name": "PreToolUse", "tool_name": "StructuredOutput",
         "exit_code": 0,
         "tool_input": {"ok": False, "workflow": "story", "subject": "S-1.01",
                        "error": "the lock is held by a live run: "
                                 "session 'smoke-identity-first'"}},
    ]}},
}
