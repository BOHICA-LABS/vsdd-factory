"""Probe 10, caller identity: two sessions in one project; each session's
survey reads its own marker, and the lock records the session that called
(plan 3.3; spec topic caller-identity). The second leg shares the first's
run directory and starts when the lock holds an entry; the first is
stopped once the second's child exited -- the writes of one ``run.json``
never meet (5.2)."""

from __future__ import annotations

import json
import re
from pathlib import Path

from tests.e2e.probe import Result
from tests.e2e.smoke import evidence
from tests.e2e.smoke.runner import Leg, SmokeProbe
from tests.e2e.probes.story import ALLOWED_TOOLS as ALL

S = "/vsdd-factory:story S-1.01"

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
    first_id = _first_session(world)
    if not first_id:
        return Result("second_refused", "probe", False,
                      "not measurable: the first leg has no session id")
    leg = world.legs["second"]
    payload = evidence.survey_payload(leg)
    if payload is None:
        return Result("second_refused", "probe", False, "not measurable: no captured survey payload")
    error = str(payload.get("error", ""))
    named = _error_session(error)
    ok = (
        payload.get("ok") is False
        and named == first_id
        and _lock_session(Path(leg.run_dir)) == first_id
        and "the lock is held by a live run" in error
    )
    return Result(
        "second_refused", "probe", ok,
        "the second's survey refused with the first as holder" if ok else
        f"the payload says {json.dumps(payload)[:200]}, lock {_lock_session(Path(leg.run_dir))!r}",
    )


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
        Leg(name="second", recipe="ready", prompt=S, tools=ALL, workflow="story",
            budget_usd=1, minutes=15, shares="first", start_when=_second_started),
    ],
    checks=[_one_lock_one_run, _second_refused],
)

_BEGIN_FIRST = {"scope": "story:S-1.01", "workflow": "story", "subject": "S-1.01",
                "session": FIRST_SESSION, "cycle": "c-1"}
_BEGIN_SECOND = dict(_BEGIN_FIRST, session=SECOND_SESSION)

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
        "reply": "the lock is held",
        "workflow": "story",
        "calls": [
            {"run_begin": _BEGIN_SECOND},
        ],
    },
}

FAILURES = {
    "one_lock_one_run": {"first": {"calls": []}},
    # The second's survey did not refuse: its run began, the captured
    # answer carries ok true, the refusal with the first as holder is gone.
    "second_refused": {"second": {"calls": [
        {"run_begin": dict(_BEGIN_SECOND, scope="story:S-9.09",
                           subject="S-9.09", session=SECOND_SESSION)},
    ]}},
}

#: The delta worlds of ``second_refused``'s parts, each failed alone by the
#: check (pr::second_refused_parts): the survey's answer as the world
#: captured it, with one part spoilt.
PART_FAILURES = {
    "wrong_session": {
        "second": {"calls": [{"run_begin": dict(_BEGIN_SECOND), "survey_answer": {
            "ok": False,
            "error": "the lock is held by a live run: session 'smoke-someone-else'",
            "workflow": "story", "subject": "S-1.01", "cycle": "c-1",
        } }]},
    },
    "no_sentence": {
        "second": {"calls": [{"run_begin": dict(_BEGIN_SECOND), "survey_answer": {
            "ok": False,
            "error": f"the run did not open: session '{FIRST_SESSION}' is busy",
            "workflow": "story", "subject": "S-1.01", "cycle": "c-1",
        } }]},
    },
}
