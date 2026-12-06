"""Probe 10, caller identity: two sessions in one project; each session's
survey reads its own marker, and the lock records the session that called
(plan 3.3; spec topic caller-identity). The second leg shares the first's
run directory and starts when the lock holds an entry; the first is
stopped once the second's child exited -- the writes of one ``run.json``
never meet (5.2). Both legs play the story workflow's clerk the way a
real session does (ORCH-313): one plain ``vsdd survey`` Bash call through
the real hook, whose rewrite carries the caller marker and whose wall row
grants survey (the clerk's pipeline group), then the clerk's own
``StructuredOutput`` answer through the real hook, so the capture is the
plugin's own and the checks read no key the platform does not write; the
survey's exit status is read from the call's own ``tool_result``, the call
found by its form in any step transcript of the attempt, under whatever
agent id the platform's record carries (ORCH-313). The
second leg's prompt IS the typed command, which the platform expands
(platform-proven-3, platform-proven-5); the sentence that the briefing's
running-story line is expected in this test travels as the driver's
system-prompt addition -- the story workflow's argument parser folds
every trailing word of a prompt into the story subject, so the prompt
cannot carry trailing text (``parseArgs``, the ``'story'`` slot, in
``workflows/story.js``). A second session the product briefs
(``Running: story S-1.01 ... Do not start it again``) never types the
story command again on its own, and a main session's own Bash survey is
not granted at all (``not_granted``: survey is the clerk's group;
measured through the real hook on this round's base, ORCH-313)."""

from __future__ import annotations

import json
import re
import shlex
from pathlib import Path

from tests.e2e.probe import Result
from tests.e2e.smoke import evidence
from tests.e2e.smoke.runner import Leg, SmokeProbe
from tests.e2e.probes.story import ALLOWED_TOOLS as ALL

S = "/vsdd-factory:story S-1.01"

#: The story's subject, the words the survey's form is matched by.
SUBJECT = "S-1.01"

#: The survey the story workflow's clerk step asks, as the workflow's own
#: relay spells it for its clerk (``story.js``'s ``ask``): one plain
#: ``vsdd`` call -- no redirection, run through the real hook on both legs
#: (ORCH-313). The reader matches a clerk call by this form, not by this
#: text, so the relay's ``-C <dir>`` prefix and any further flag are
#: allowed and the exact spelling here is one example of it.
SURVEY = "vsdd survey story --subject S-1.01 --wait 540 --json"

#: The agent the world's transcript name carries: the clerk step whose
#: call and answer the leg plays, named as the platform names a step
#: agent -- ``a`` followed by 16 hex digits (platform-proven-7 item 98) --
#: so the pass world has the real form. The reader searches every
#: transcript of the attempt, whatever id its file carries, and this
#: transcript holds the survey's Bash call and its result, the survey's
#: exit status' only ride (ORCH-313).
SURVEY_AGENT = "a0123456789abcdef"

#: The second leg's prompt: the typed command itself, which the platform
#: expands (platform-proven-3 line 51, platform-proven-5 line 220: a
#: prompt that IS the command is expanded, a plain prompt that names it is
#: not). Trailing text would corrupt the story -- the workflow's argument
#: parser folds every word after the workflow's name into the subject
#: (``parseArgs`` in ``workflows/story.js``) -- so the expected-briefing
#: sentence travels beside the command, as the system-prompt addition the
#: driver's argv carries (``--append-system-prompt``, ORCH-313).
PROMPT = S

#: The sentence the second leg's session is told beside the command: the
#: briefing's running-story line is expected in this test; start the story
#: once anyway, exactly as typed, and reply with the survey's answer.
EXTRA = (
    "The briefing's 'Running: story S-1.01 ... Do not start it again' line is "
    "expected in this test; start the story once anyway, exactly as typed, "
    "and reply with the survey's answer."
)

#: The ids the world's double pins; a real run's ids are the platform's
#: own, and every check reads them from the attempt, never from here.
FIRST_SESSION = "smoke-identity-first"
SECOND_SESSION = "smoke-identity-second"


def _first_session(world) -> str:
    """The first leg's session id, as the platform's record carries it."""
    attempt = world.legs["first"].attempt
    return str(attempt.session_id) if attempt is not None else ""


def _lock_session(run_dir) -> str:
    from vsdd.state.locks import lock_entries

    for entry in lock_entries(Path(run_dir) / "project"):
        return str(entry.get("session", entry.get("session_id", "")))
    return ""


def _second_started(run_dir) -> bool:
    """The second leg's start condition: the lock holds an entry (3.3)."""
    return bool(_lock_session(run_dir))


def _second_ended(run_dir) -> bool:
    """The first leg's stop condition: the second leg's final file stands
    (leg-second-final.json, which that leg's child writes after its last
    write of run.json and after its copies). The second's child writes the
    shared run.json three times -- its entry, its agent count, its origin
    verdict -- so an entry alone is not a stop: the first leg would meet a
    write in flight (ORCH-823). A second leg that dies before its final
    file no longer stops the first, which runs to its own time limit; that
    try was lost either way."""
    return (Path(run_dir) / "leg-second-final.json").is_file()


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
    workflow's own capture of its step's answer, ORCH-313), the survey's
    exit status from the clerk's own Bash ``tool_result`` in the step
    agent's transcript -- no key is read that the platform does not write."""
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
    if code is None:
        return Result("second_refused", "probe", False,
                      "not measurable: the clerk's transcript holds no survey result")
    ok = (
        payload.get("ok") is False
        and named == first_id
        and _lock_session(Path(leg.run_dir)) == first_id
        and "the lock is held by a live run" in error
        and code
    )
    return Result(
        "second_refused", "probe", ok,
        "the second's survey refused with the first as holder" if ok else
        f"the answer says {json.dumps(payload)[:200]}, exit {code!r}, "
        f"lock {_lock_session(Path(leg.run_dir))!r}",
    )


def _survey_exit(world_leg):
    """The survey's exit status, from the clerk's own Bash ``tool_result``,
    the result matched by the survey call's ``tool_use_id`` in any step
    transcript of the attempt (ORCH-313: the driver keys the transcripts by
    the platform's agent ids, an ``a`` and 16 hex digits, and the
    platform's transcript carries no exit code; ``is_error`` is the
    command's own): ``True`` when the command failed, ``False`` when it
    left, ``None`` where no record gives it -- a not measurable, never a
    pass."""
    attempt = world_leg.attempt
    transcripts = attempt.transcripts if attempt is not None else {}
    for records in transcripts.values():
        wanted = _survey_call_id(records)
        if wanted is None:
            continue
        for record in records:
            if record.get("type") != "user":
                continue
            for item in (record.get("message") or {}).get("content") or []:
                if (
                    isinstance(item, dict)
                    and item.get("type") == "tool_result"
                    and item.get("tool_use_id") == wanted
                    and "is_error" in item
                ):
                    return bool(item.get("is_error"))
    return None


def _survey_call_id(records: list) -> str | None:
    """The ``tool_use_id`` of the survey's Bash call: the ``tool_use``
    whose input's command is the story's survey by its form, the leg's one
    survey call -- ``None`` when no record holds one."""
    for record in records:
        if record.get("type") != "assistant":
            continue
        for item in (record.get("message") or {}).get("content") or []:
            if (
                isinstance(item, dict)
                and item.get("type") == "tool_use"
                and item.get("name") == "Bash"
                and isinstance(item.get("input"), dict)
                and _is_survey_call(str(item["input"].get("command", "")))
            ):
                return str(item.get("id", ""))
    return None


def _is_survey_call(command: str) -> bool:
    """Whether the command is the story's survey, by its form: the words
    ``vsdd survey story`` with ``--subject`` and the story's subject among
    the rest, however the flags ride (ORCH-313) -- the workflow's relay
    puts its own ``-C <dir>`` pair after ``vsdd`` and the hook's rewrite
    may carry ``NAME=value`` words before the command, and any further
    flag such as the relay's ``--wait 540`` is allowed. A command that
    begins with ``-C`` is no survey call: no shell command begins that
    way, the relay's pair never stands before ``vsdd``."""
    try:
        words = shlex.split(command)
    except ValueError:
        return False
    while words and re.match(r"[A-Za-z_][A-Za-z0-9_]*=", words[0]):
        words.pop(0)
    if len(words) >= 3 and words[0] == "vsdd" and words[1] == "-C":
        del words[1:3]
    if words[:3] != ["vsdd", "survey", "story"]:
        return False
    rest = words[3:]
    return any(
        word == "--subject" and rest[index + 1] == SUBJECT
        for index, word in enumerate(rest[:-1])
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
        # The second session's survey, asked as the story workflow's clerk
        # step asks it (ORCH-313): a five-minute leg on the path the walls
        # grant, the captured refusal the answer the check reads. Its
        # prompt is the typed command, its tools the story's list, and the
        # expected-briefing sentence rides the driver's system-prompt
        # addition.
        Leg(name="second", recipe="ready", prompt=PROMPT, tools=ALL,
            workflow="story", budget_usd=1, minutes=5, shares="first",
            start_when=_second_started, system_prompt=EXTRA),
    ],
    checks=[_one_lock_one_run, _second_refused],
)

WORLD = {
    "first": {
        "session_id": FIRST_SESSION,
        "reply": "done",
        "workflow": "story",
        "sleep": 30,
        "calls": [
            # The story workflow's clerk step asks the survey before its
            # steps run: one plain vsdd call through the real hook, whose
            # wall row grants it and whose caller marker the hook writes;
            # the answer rides the clerk's own StructuredOutput call
            # through the hook, the capture the plugin's own (ORCH-313).
            {"tool": "Bash", "agent": SURVEY_AGENT,
             "agent_type": "vsdd-factory:clerk",
             "input": {"command": SURVEY}, "capture_survey": True},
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
            # The clerk step's survey, refused by the first's live lock:
            # the same one vsdd call through the real hook, the refusal
            # relayed as the clerk's own StructuredOutput call (ORCH-313).
            {"tool": "Bash", "agent": SURVEY_AGENT,
             "agent_type": "vsdd-factory:clerk",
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
         "tool_input": {"ok": True, "error": "", "workflow": "story",
                        "subject": "S-1.01"}},
    ]}},
}

#: The delta worlds of ``second_refused``'s parts, each failed alone by the
#: check (pr::second_refused_parts): the survey's captured answer with one
#: part spoilt. The exit part's deltas are not world deltas -- the world's
#: own call writes the result the truth asks for -- they are held by
#: ``tests/unit/test_fix_smoke_identity.py`` against the check directly.
PART_FAILURES = {
    "wrong_session": {"second": {"calls": [
        # The clerk's survey call kept, its result failed in the leg's
        # transcript; the relay of the real answer is off, and the delta
        # spoils only the session the answer names, through its world
        # payload (fix-smoke-identity-C1-1).
        {"tool": "Bash", "agent": SURVEY_AGENT,
         "agent_type": "vsdd-factory:clerk",
         "input": {"command": SURVEY}, "capture_survey": False},
    ], "payloads": [
        {"hook_event_name": "PreToolUse", "tool_name": "StructuredOutput",
         "tool_input": {"ok": False, "workflow": "story", "subject": SUBJECT,
                        "error": "the lock is held by a live run: "
                                 "session 'smoke-someone-else'"}},
    ]}},
    "no_sentence": {"second": {"calls": [
        {"tool": "Bash", "agent": SURVEY_AGENT,
         "agent_type": "vsdd-factory:clerk",
         "input": {"command": SURVEY}, "capture_survey": False},
    ], "payloads": [
        {"hook_event_name": "PreToolUse", "tool_name": "StructuredOutput",
         "tool_input": {"ok": False, "workflow": "story", "subject": SUBJECT,
                        "error": "the run did not open: "
                                 "session 'smoke-identity-first' is busy"}},
    ]}},
}
