#!/usr/bin/env python3
"""The greenfield proof's checks (E3; plan widen/wave-7/proof-green.md).

One command that judges the run directory the greenfield driver left and
starts no session:

    cd next && uv run --no-sync python -B tests/e2e/proofs/green_checks.py \\
        <run dir> [--max-prompts N] [--max-escape X] [--json]

It writes ``<run dir>/proof-green.json`` (5.2: one write, through a
per-process temporary file and ``os.replace``) and exits 0 when every
counted check passed, 1 when one failed or could not measure, and 2 --
writing nothing -- when the directory is not the record of a greenfield run
(M1). The record itself is read through
:func:`tests.e2e.proofs.record.read` alone, the driver's verdict is read
back, and the figures of platform items 7, 21 and 22 are the report's
``figures`` (the prompt count, the escape rate, the agent starts, the run's
cost). Neither ``judge`` nor ``figures`` raises (3.1).
"""

from __future__ import annotations

import argparse
import functools
import hashlib
import json
import math
import os
import re
import stat
import sys
import threading
import tomllib
from collections import namedtuple
from pathlib import Path

PROOFS = Path(__file__).resolve().parent
NEXT = PROOFS.parents[2]

if __package__ in (None, ""):
    sys.path.insert(0, str(NEXT / "plugins" / "vsdd-factory" / "py"))
    sys.path.insert(0, str(NEXT))

from tests.e2e import probe as PB  # noqa: E402
from tests.e2e.proofs import record as RC  # noqa: E402

PROOF = "green"
REPORT = "proof-green.json"

#: GC's own check row; PB's is an underscore name (3.1).
Check = namedtuple("Check", "name fn")

DRIVE_PROMPT = "/vsdd-factory:drive"
INIT_TERMINAL = "vsdd init --auto-allow extended"
#: 5.4's grammar: the one surface the unit reads, closed. A typed command
#: starts at the first character; ``drive`` bare, the other four skills may
#: carry an argument, and blanks may trail. A reply is any non-empty line
#: that does not start with ``/`` once leading blanks are gone. Anything
#: else fails ``sessions``.
TYPED_RE = re.compile(r"/vsdd-factory:(drive|(?:setup|brief|decide|feature)(?: .*)?)\s*$")
COMMIT_RE = re.compile(r"[0-9a-f]{40}")
#: The three decisions of the product cycle, in the order they are typed
#: (3.3; the later feature cycle's are outside it, D3).
DECISION_ORDER = ("brief", "spec", "release")
#: The perimeters whose yield the escape rate measures (D6), read from the
#: one home ``vsdd.state.verdicts.PERIMETERS``; the workflows and the review
#: methods are the row's own.
PERIMETER_NAMES = ("story", "wave", "release")
FIGURES = ("prompts", "escape", "agent_starts", "cost_usd", "hooks")

M1 = (
    "green_checks: {path} is not the record of a greenfield run ({reason}): "
    "pass the directory the driver printed"
)

#: The tree's own script of the proof (ORCH-751): the record names the
#: script it played, and `record` fails unless that script is this file
#: with this digest -- one digest, for the greenfield proof has one script.
#: The judge reads no script file to decide this; a tree whose script was
#: edited by one row and played fails. The round that changes a script
#: moves the constant: the tie in tests/cross/test_proof_drivers__proof_green.py
#: holds the constant and the file equal (the digest measured at this base,
#: 25c25784231d, over 2,344 bytes).
SCRIPT_NAME = "green.toml"
SCRIPT_SHA256 = "f6031dd97259e2f1e94e81c48d93d1834ef46e10dad3b03ec06fa70194e151aa"
#: The prefix that marks a row's text a feature request (the loader's
#: FEATURE_PREFIX, written here: the judge must load on every tree it
#: judges from, the older ones whose loader has no effect key included).
FEATURE_REQUEST = "/vsdd-factory:feature"


# --------------------------------------------------------------------------
# Small readers. Every ``vsdd`` import is inside the function that needs it,
# so the command runs on trees below the modules' units (the launch notes).


def _record(evidence) -> dict:
    """The record; the one reader is ``RC.read`` (3.2)."""
    return RC.read(evidence.run_dir)


def _turns(record: dict) -> list:
    return [turn for turn in record.get("turns") or [] if isinstance(turn, dict)]


def _session_turns(record: dict) -> list:
    return [turn for turn in _turns(record) if turn.get("attempt") is not None]


def _attempts_by_n(evidence) -> dict:
    return {attempt.n: attempt for attempt in evidence.attempts}


def _events(project: Path) -> list:
    """The project's event objects, in file order; never raises, and a line
    that parses to something but an object is not an event."""
    return [line for line in PB.event_lines(project) if isinstance(line, dict)]


def _number(value) -> float:
    """The figure a turn or a record carries, as a float; never raises."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _count(value) -> int:
    return int(_number(value))


def _flatten(data: dict, prefix: str = "") -> dict:
    flat: dict = {}
    for key, value in data.items():
        dotted = f"{prefix}.{key}" if prefix else str(key)
        if isinstance(value, dict):
            flat.update(_flatten(value, dotted))
        else:
            flat[dotted] = value
    return flat


def _enclosing_table(dotted: str) -> str:
    """The table a dotted key sits in: ``commands.env.K`` reads
    ``commands.env``, and ``flags.approved.K`` (and
    ``flags.approved.repo.<name>.K``) read ``flags.approved``."""
    parts = dotted.split(".")
    if len(parts) >= 3 and parts[0] == "commands" and parts[1] == "env":
        return "commands.env"
    if len(parts) >= 3 and parts[0] == "flags" and parts[1] == "approved":
        return "flags.approved"
    return parts[0] if len(parts) == 2 else ""


def _not_measurable(name: str, group: str, what: str):
    return PB.Result(name, group, False, f"not measurable: {what}")


# --------------------------------------------------------------------------
# The checks, in 3.3's order.


def _check_record(evidence):
    """N3: the record carries the commit the plugin was copied from, and
    the script it names as played is the tree's own scripts/green.toml with
    the digest of the judge's constant (ORCH-751): a leg played by a script
    of another place or of another text is not this tree's proof. The judge
    reads no script file to decide this."""
    record = _record(evidence)
    commit = str(record.get("commit", ""))
    if not COMMIT_RE.fullmatch(commit):
        return PB.Result("record", "", False, "the record holds no commit of 40 hex")
    script = record.get("script")
    if not isinstance(script, dict):
        return PB.Result(
            "record", "", False,
            f"the record's script is {script!r}, not a mapping of path and "
            f"sha256 (the judge's digest is {SCRIPT_SHA256})")
    path = script.get("path")
    digest = script.get("sha256")
    if not isinstance(path, str) or not isinstance(digest, str):
        return PB.Result(
            "record", "", False,
            f"the record's script names no text path and sha256 "
            f"(the judge's digest is {SCRIPT_SHA256})")
    place = Path(path)
    if (place.name != SCRIPT_NAME or place.parent.name != "scripts"
            or place.parent.parent.name != "proofs"):
        return PB.Result(
            "record", "", False,
            f"the record's script is {path!r} (digest {digest}, the judge's "
            f"{SCRIPT_SHA256}), not the tree's own "
            f"tests/e2e/proofs/scripts/{SCRIPT_NAME}")
    if digest != SCRIPT_SHA256:
        return PB.Result(
            "record", "", False,
            f"the record's script digest is {digest}, not the judge's "
            f"{SCRIPT_SHA256}, for the tree's own scripts/{SCRIPT_NAME}")
    return PB.Result("record", "", True, f"the record of a greenfield run at {commit[:7]}")


def _check_driver_ok(evidence):
    """RP 3.2: the record is on an exit 0 path of PDR 3.1, the origin
    passed, and every counted check of the record is ok."""
    record = _record(evidence)
    checks = record.get("checks")
    origin = record.get("origin")
    if not isinstance(checks, list) or not isinstance(origin, dict):
        return _not_measurable("driver_ok", "enforceable",
                               "the record's checks or origin is absent")
    state = str(record.get("state", ""))
    reason = str((record.get("stop") or {}).get("reason", ""))
    on_zero = (state == "done" and reason == "") or (state == "stopped" and reason == "until")
    if not on_zero:
        where = f"the record is {state}" + (f" at {reason}" if reason else "")
        return PB.Result("driver_ok", "enforceable", False, where)
    ostate = str(origin.get("state", ""))
    if ostate != "passed":
        return PB.Result("driver_ok", "enforceable", False,
                         f"the sessions' origin is {ostate}")
    bad = [str(one.get("name", "?")) for one in checks
           if isinstance(one, dict) and one.get("counted") and not one.get("ok")]
    if bad:
        return PB.Result("driver_ok", "enforceable", False,
                         "a counted check of the record failed: " + ", ".join(bad))
    return PB.Result("driver_ok", "enforceable", True,
                     "the record is on an exit 0 path and the origin passed")


#: The six bad types of the probe's hooks check (tests/e2e/probe.py).
BAD_HOOK_EVENTS = frozenset((
    "rule.error", "rule.timeout", "runner.launch_failed",
    "runner.disabled", "config.invalid", "policy.invalid",
))
#: The ruling of the orchestrating session (widen-proof-green-r4-hooks-deadline):
#: a `rule.timeout` whose cause is `load` -- the call launched more than
#: 2,000 ms late, or another call logged `runner.slow` within the last
#: minute, the machine's own measure (ORCH-168) -- is counted and printed,
#: and fails the check only above this many in a leg; a leg is played on a
#: machine that is not saturated. Every other line of the six bad types, and
#: a `rule.timeout` whose cause is `rule` or absent, fails as the probe reads it.
MAX_LOAD_DEADLINES = 2


def _check_hooks_healthy(evidence):
    """RP 3.2: PB's own check, taken from the public tuple by name -- and,
    on its failure, the one sparing the ruling allows: every line of the six
    bad types a `rule.timeout` of cause `load`, at most MAX_LOAD_DEADLINES
    in a leg, and the answer names each one. The sparing reaches only the
    probe's failure on exactly these lines, the sentence
    f"{n} event line(s) of rule.timeout" that it writes after its attempt,
    line and session-liveness checks have passed and over the same six types
    BAD_HOOK_EVENTS copies (a kind the copy misses makes the counts differ);
    in every other case the probe's own answer stands word for word (its
    not-measurable answers too)."""
    answer = _general_check(evidence, "hooks_healthy")
    if answer.ok:
        return answer
    lines = [line for line in _events(evidence.project)
             if str(line.get("type", "")) in BAD_HOOK_EVENTS]
    if answer.text != f"{len(lines)} event line(s) of rule.timeout":
        return answer
    loads = [line for line in lines
             if str(line.get("type", "")) == "rule.timeout"
             and str(line.get("cause", "")) == "load"]
    if len(loads) != len(lines) or len(loads) > MAX_LOAD_DEADLINES:
        return answer
    named = "; ".join(f"{line.get('rule', '?')} on {line.get('event', '?')}"
                      f" ({line.get('ms', '?')} ms)" for line in loads)
    return PB.Result("hooks_healthy", "", True,
                     f"the event log is live; {len(loads)} deadline(s) the "
                     f"machine caused: {named}")


def _check_caps(evidence):
    """RP 3.2: PB's own check, taken from the public tuple by name."""
    return _general_check(evidence, "caps")


def _general_check(evidence, name: str):
    general = {getattr(check, "name", getattr(check.fn, "__name__", "")): check
               for check in PB.GENERAL_CHECKS}
    if name not in general:
        return _not_measurable(name, "", "no such general check of the probe")
    return general[name].fn(evidence)


def _prompt_grants(prompt: str) -> str:
    """5.4's grammar: ``""`` when the turn's prompt is one the grammar
    grants, else the reason it is not."""
    prompt = str(prompt)
    if prompt == INIT_TERMINAL:
        return ""
    stripped = prompt.strip()
    if not stripped:
        return "the prompt is empty"
    if not stripped.startswith("/"):
        return ""  # a reply: a first character that is not /
    if prompt.startswith("/") and TYPED_RE.fullmatch(prompt):
        return ""
    return f"the typed command {prompt!r} is not one of the five skills"


def _retyped_api_errors(record, attempts) -> list:
    """The turns the ruling on ORCH-370 passes over (ORCH-412): a turn with
    an attempt whose session the platform ended on a server error before its
    first model answer -- its stored origin reads `unmeasured` with reason
    `api_error` and its attempt's result shows no model answer (`num_turns`
    0, or an empty or absent `modelUsage`) -- that a later turn of the same
    `row` and `prompt` follows. Such a turn is no session of the proof: the
    driver stops with the word `api_error`, the run is resumed, and the same
    row is played again. Every other turn is judged as today."""
    spared: list = []
    sessions = [turn for turn in _turns(record) if turn.get("attempt") is not None]
    for index, turn in enumerate(sessions):
        origin = turn.get("origin") or {}
        if str(origin.get("state", "")) != "unmeasured" \
                or str(origin.get("reason", "")) != "api_error":
            continue
        attempt = attempts.get(turn.get("attempt"))
        result = attempt.result if attempt is not None else None
        if not isinstance(result, dict):
            continue
        if _count(result.get("num_turns")) > 0 and result.get("modelUsage"):
            continue  # a model answer stands: judged as today
        if any(other.get("row") == turn.get("row")
               and other.get("prompt") == turn.get("prompt")
               for other in sessions[index + 1:]):
            spared.append(turn)
    return spared


def _check_sessions(evidence):
    """Each session turn ended well, each act and prompt is one the grammar
    grants, no row is `say`, a row `drive` stands in the phase `feature`
    alone and at most once there, and the build phase holds exactly one
    `/vsdd-factory:drive` prompt. The feature phase's one row `drive` is
    the driver's own (ORCH-643): the feature command's session ends with
    its run, and the driver then drives in a new session, so the row passes
    when `_feature_drive_fault` finds nothing; every other test of a turn
    holds for it as for any. ORCH-706: every session that types the drive
    skill counts, whatever the row that typed it and whatever the phase's
    name -- a turn outside the build phase whose prompt is the drive skill
    and that is not the feature phase's row `drive` fails after the walk,
    with a sentence that says how many such turns and, for each, its
    number, its row and its phase. A turn of the api-error pass-over
    (ORCH-412) is no session of the proof; every answer names every turn
    passed over, its row and the reason `api_error`
    (WR-proof-green-C2-1)."""
    record = _record(evidence)
    attempts = _attempts_by_n(evidence)
    spared = _retyped_api_errors(record, attempts)
    unspared = [turn for turn in _turns(record)
                if not any(turn is one for one in spared)]
    clause = ""
    if spared:
        named = ", ".join(f"turn {turn.get('n')} of row {turn.get('row')!r}"
                          for turn in spared)
        clause = (f"the platform's api_error ended {named} before its first "
                  "model answer and the driver played its row again")

    def answer(result):
        if not clause:  # the pass-over names itself in every answer (C2-1)
            return result
        return PB.Result(result.name, result.group, result.ok,
                         f"{result.text}; {clause}", result.counted)

    drove = 0
    feature_drives = 0  # the rows `drive` of the phase feature (ORCH-643)
    strays = []  # ORCH-706: the drive skill typed outside the build phase by another row
    blank_build = []  # r7-C2-1: the drive skill typed with trailing blanks in the build phase
    retyped = []
    for turn in _turns(record):
        if any(turn is one for one in spared):
            retyped.append(turn)
            continue
        prompt = str(turn.get("prompt", ""))
        granted = _prompt_grants(prompt)
        if granted:
            return answer(_not_measurable("sessions", "low touch", granted))
        act = str(turn.get("act", ""))
        if act == "terminal":
            if prompt != INIT_TERMINAL:
                return answer(PB.Result("sessions", "low touch", False,
                                        f"the terminal row types {prompt!r}"))
            continue
        if act not in ("session", "reply"):
            return answer(_not_measurable(
                "sessions", "low touch",
                f"turn {turn.get('n')}: the act {act!r} is outside the grammar of 5.4"))
        row = str(turn.get("row", ""))
        if row == "drive" and str(turn.get("phase", "")) == "feature":
            feature_drives += 1
            # a second one is the driver typing drive again: it fails by the
            # count after the walk, as the build phase's second prompt does
            if feature_drives == 1:
                index = next(i for i, one in enumerate(unspared) if one is turn)
                fault = _feature_drive_fault(
                    evidence, turn, unspared[index - 1] if index else None)
                if fault:
                    return answer(PB.Result("sessions", "low touch", False,
                                            f"turn {turn.get('n')}: the driver row is "
                                            f"'drive' and {fault}"))
        elif row in ("say", "drive"):
            return answer(PB.Result("sessions", "low touch", False,
                                    f"turn {turn.get('n')}: the driver row is "
                                    f"{turn.get('row')!r}"))
        if turn.get("attempt") is None:
            continue
        attempt = attempts.get(turn.get("attempt"))
        if attempt is None or attempt.result is None:
            return answer(_not_measurable(
                "sessions", "low touch",
                f"turn {turn.get('n')}: the attempt or its result is absent"))
        if turn.get("exit_code") != 0:
            return answer(PB.Result("sessions", "low touch", False,
                                    f"turn {turn.get('n')} exited {turn.get('exit_code')}"))
        if turn.get("killed"):
            return answer(PB.Result("sessions", "low touch", False,
                                    f"turn {turn.get('n')} was killed at its cap"))
        if attempt.result.get("is_error"):
            return answer(PB.Result("sessions", "low touch", False,
                                    f"turn {turn.get('n')}'s session ended in an error"))
        if attempt.num_turns <= 0:
            return answer(PB.Result("sessions", "low touch", False,
                                    f"turn {turn.get('n')}'s session typed nothing"))
        if _in_build_phase(turn) and prompt == DRIVE_PROMPT:
            # ORCH-706: a turn with no phase key reads as the build phase's,
            # so a second drive in such a turn fails by the build count.
            # r7-C1-1: the proof's own drives stay the exact prompt -- a turn
            # of the build phase (or of no phase) that types the drive skill
            # with trailing blanks is no `drove`
            drove += 1
        elif _in_build_phase(turn) and _types_drive(turn):
            # r7-C2-1: the build phase's own drive skill with trailing
            # blanks, named by its own sentence below -- no stray outside
            # the build phase, and no silent pass
            blank_build.append(turn)
        elif _types_drive(turn) and not (row == "drive"
                                         and str(turn.get("phase", "")) == "feature"):
            strays.append(turn)
    if blank_build:
        return answer(PB.Result("sessions", "low touch", False,
                                f"{DRIVE_PROMPT} was typed with trailing blanks "
                                "in the build phase: " + _where(blank_build)))
    if drove == 0:
        return answer(PB.Result("sessions", "low touch", False,
                                f"no turn of the build phase typed {DRIVE_PROMPT}"))
    if drove > 1:
        return answer(PB.Result("sessions", "low touch", False,
                                f"{DRIVE_PROMPT} was typed {drove} times in the build phase"))
    if strays:
        return answer(PB.Result("sessions", "low touch", False,
                                f"{DRIVE_PROMPT} was typed by {len(strays)} turn(s) outside "
                                "the build phase beside the driver's own: " + _where(strays)))
    if feature_drives > 1:
        return answer(PB.Result("sessions", "low touch", False,
                                f"{DRIVE_PROMPT} was typed {feature_drives} times in the "
                                "feature phase"))
    return answer(PB.Result("sessions", "low touch", True,
                            "every session ended of its own, by the grammar of 5.4"))


def _feature_drive_fault(evidence, turn: dict, before) -> str:
    """ORCH-643: `""` when the row `drive` of the phase `feature` is the
    driver's own -- a new session (act `session`) whose prompt is
    `/vsdd-factory:drive`, after a turn of that phase (`before`, the turn
    the api-error pass-over does not spare just before it) that ended of its
    own (exit 0, not killed) and whose snapshot -- the one taken after it --
    names a workflow as next: the feature command's session ends with its
    run, and the driver drives on. Else what fails, in those words."""
    if str(turn.get("act", "")) != "session":
        return "it is no new session"
    if str(turn.get("prompt", "")) != DRIVE_PROMPT:
        return f"its prompt is not {DRIVE_PROMPT}"
    if before is None or str(before.get("phase", "")) != "feature":
        return "no turn of the feature phase stands before it"
    if before.get("exit_code") != 0 or before.get("killed"):
        return f"turn {before.get('n')} before it did not end of its own"
    path = evidence.run_dir / "snapshots" / f"{before.get('snapshot')}.json"
    try:
        taken = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return f"the snapshot after turn {before.get('n')} before it does not read"
    status = taken.get("status") if isinstance(taken, dict) else None
    nxt = status.get("next") if isinstance(status, dict) else None
    kind = str(nxt.get("kind", "")) if isinstance(nxt, dict) else ""
    if kind != "workflow":
        return (f"the snapshot after turn {before.get('n')} before it names "
                f"{kind or 'nothing'!r} as next, not a workflow")
    return ""


def _check_three_decisions(evidence):
    """Three settled decisions by the drive session, none open, and the
    build phase's decision turns are those three, typed into it. Beside
    them stand only the taken merge decisions (ORCH-653, `_taken_merges`):
    those the product's dependency rule opened and the script's own merge
    row answered, typed between spec and release; the passing answer names
    each and says how many. A merge that is not taken is a fourth stop, with
    the reason it is not taken; so is every other kind. A turn of the
    api-error pass-over (ORCH-412) is no session of the proof: its row was
    played again, and the turn that played it is the typed one."""
    from vsdd.state import decisions as DE
    from vsdd.state.store import StoreError

    record = _record(evidence)
    attempts = _attempts_by_n(evidence)
    spared = _retyped_api_errors(record, attempts)
    project = evidence.project
    cycle = _product_cycle(project)
    if not isinstance(cycle, dict):
        return _not_measurable("three_decisions", "low touch", cycle)
    drive, drives, turn = _drive_session(record, spared)
    if drives != 1 or not drive:
        return _not_measurable("three_decisions", "low touch",
                                _drive_sentence(drives, drive,
                                                _drive_outside(record, spared),
                                                turn))
    try:
        rows = DE.decisions_list(project, cycle=str(cycle.get("id", "")))
    except StoreError as exc:  # a record that does not read
        return _not_measurable("three_decisions", "low touch", str(exc))
    settled = {}
    for qualified, rec in rows:
        status = str(rec.get("status", ""))
        kind = str(rec.get("kind", ""))
        if status == "open":
            return PB.Result("three_decisions", "low touch", False,
                             f"{qualified} stands open")
        if status != "approved":
            return PB.Result("three_decisions", "low touch", False,
                             f"{qualified} is {status}, not approved")
        if str(rec.get("settled_by", "")) != "session" or \
                str(rec.get("settled_by_session", "")) != drive:
            return PB.Result("three_decisions", "low touch", False,
                             f"{qualified} was not settled by the drive session")
        settled[kind] = (qualified, rec)
    missing = [kind for kind in DECISION_ORDER if kind not in settled]
    if missing:
        return _not_measurable("three_decisions", "low touch",
                               f"no settled {'/'.join(missing)} decision")
    taken, untaken = [], ""
    if "merge" in settled:
        taken, untaken = _taken_merges(project, str(cycle.get("id", "")), rows,
                                       record, spared, drive)
    extra = sorted(kind for kind in settled if kind not in DECISION_ORDER
                   and not (kind == "merge" and not untaken))
    if extra:
        return PB.Result("three_decisions", "low touch", False,
                         "a fourth stop, by kind: " + ", ".join(extra)
                         + (f" ({untaken})" if "merge" in extra else ""))
    typed = []
    for turn in _turns(record):
        if any(turn is one for one in spared):
            continue
        decision = turn.get("decision")
        if not isinstance(decision, dict):
            continue
        if str(turn.get("phase", "")) != "build":
            continue
        typed.append((str(decision.get("id", "")), str(turn.get("into", ""))))
    given = [name for name, _into in typed]
    if not _typed_in_order(given, [bare for bare, _story, _why in taken]):
        return PB.Result("three_decisions", "low touch", False,
                         "the build phase's typed decisions are " + ", ".join(given))
    strayed = [name for name, into in typed if into != drive]
    if strayed:
        return PB.Result("three_decisions", "low touch", False,
                         "typed outside the driving session: " + ", ".join(strayed))
    named = ""
    if taken:
        named = (f"; taken beside them, {len(taken)} merge decision(s) that the "
                 "dependency rule opened and the script's merge row answered: "
                 + "; ".join(f"{bare} (story {story}: {why})"
                             for bare, story, why in taken))
    return PB.Result("three_decisions", "low touch", True,
                     "brief, spec and release settled approved, typed into the drive session"
                     + named)


def _typed_in_order(given: list, taken: list) -> bool:
    """The build phase's typed decisions are brief, spec and release in that
    order, and the taken merges (ORCH-653) each once between spec and
    release; with none taken, exactly the three."""
    first, second, last = DECISION_ORDER
    if not taken:
        return given == [first, second, last]
    return (given[:2] == [first, second] and given[-1:] == [last]
            and sorted(given[2:-1]) == sorted(taken))


#: The product's sentence of a delivery that waits for a person
#: (`vsdd/delivery/governed.py::measure`, its `detail`): the packet of the
#: `merge.<story>` decision the product opens for it carries the line, its
#: reasons joined by `; ` (ORCH-653).
MERGE_WAIT = "waits for a person's merge decision: "
#: ORCH-707: the ecosystems the product's own `dependencies.ECOSYSTEMS`
#: holds (the tie test `gt::merge_forms_tie` holds the two equal where the
#: product stands); the judge writes them itself, for it must load on every
#: tree it judges from.
ECOSYSTEMS = ("npm", "pypi", "cargo", "go")
#: ORCH-707: the other stops the product's measure writes a reason of; a
#: dependency reason holds none of them anywhere, for a person's stop
#: joined to an entry by the list's comma is no dependency reason.
OTHER_STOPS = ("protected path", "delivery.merge", "was approved for another patch")
#: The two forms the product's dependency rule writes a reason in
#: (`governed.py::measure`, `delivery.dependency_changes = "human"`): the new
#: entries, `dependency <ecosystem>:<name>[ <spec>], ...` -- the entries joined
#: by `, `, the spec to the end when the requirement carries one (it may hold
#: a comma), the note the approved list left last, an ecosystem one of
#: ECOSYSTEMS -- and a manifest it cannot read, `<path> is not read as a
#: manifest (<why>)`, with a path that holds no blank. The spec may be empty
#: (r7-C1-2): the product's writer (`dependencies.py::_pypi_entry`) takes the
#: rest of a requirement after its name, whitespace removed, and the reason's
#: join (`governed.py::measure`) strips the writer's one trailing blank, so
#: an unpinned requirement lays `dependency <ecosystem>:<name>`, the bare
#: name (the record's `dependencies` keep entry_text's blank), and the judge
#: reads a packet's lines stripped -- the form takes the bare name and an
#: entry with a spec alike, as the product writes
#: them (`gt::merge_forms_tie` measures the writer's own details). Every
#: other reason the product writes --
#: `delivery.merge = "human"`, `protected path ...`, `merge.<story> was
#: approved for another patch` -- is a person's stop. Tied to the product's
#: own sentences by `gt::merge_forms_tie`, which makes a real dependency
#: change and reads the product's detail.
DEPENDENCY_FORMS = (
    re.compile(r"dependency (?:" + "|".join(ECOSYSTEMS) + r"):\S+(?: .*)?"),
    re.compile(r"\S+ is not read as a manifest \(.+\)"),
)
#: A typed decision, in a session or at a terminal: the id it names.
TYPED_DECISION_RE = re.compile(r"(?:/vsdd-factory:decide|vsdd decide)\s+(\S+)")


def _dependency_reason(reason: str) -> bool:
    """Whether one reason of the wait line is in a form of the dependency
    rule (DEPENDENCY_FORMS), whole (ORCH-707: none of the product's other
    stops stands anywhere in it)."""
    if any(stop in reason for stop in OTHER_STOPS):
        return False
    return any(form.fullmatch(reason) for form in DEPENDENCY_FORMS)


def _merge_reasons(project, cycle_id: str, bare: str) -> tuple:
    """`(reasons, fault)`: the reasons the product wrote into the merge
    decision's packet when it opened it -- the lines that begin with
    MERGE_WAIT (the head's summary, and the review section's `- ` line),
    cut at `; ` -- or the fault that leaves them unread: no packet, no such
    line, only a line the packet's summary cap cut (it ends with U+2026),
    or a cut line no whole line of the same packet is the beginning of
    (ORCH-707: the product's writer lays the summary cut at its cap and the
    whole detail in the review line, so a cut line is passed over only when
    its text before the ellipsis is the beginning of a whole wait line;
    every other cut line leaves the merge not taken)."""
    from vsdd.state import cycles as CY

    path = CY.cycles_dir(project) / cycle_id / "decisions" / f"{bare}.md"
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return [], "its packet does not read"
    lines = []
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("- "):
            line = line[2:]
        if line.startswith(MERGE_WAIT):
            lines.append(line[len(MERGE_WAIT):])
    if not lines:
        return [], f"its packet holds no line {MERGE_WAIT.strip()!r}"
    whole = [line for line in lines if not line.endswith("\u2026")]
    if not whole:
        return [], "its packet's line of reasons is cut"
    for line in lines:
        if line.endswith("\u2026") and not any(
                one.startswith(line[:-1].rstrip()) for one in whole):
            return [], "its packet holds a cut line of reasons that no whole line begins with"
    reasons = []
    for line in whole:
        for reason in line.split("; "):
            if reason not in reasons:
                reasons.append(reason)
    return reasons, ""


def _typed_id(turn: dict) -> str:
    """The bare id of the decision a turn typed: its `decision`'s, else the
    one its prompt names (`/vsdd-factory:decide <id>`, `vsdd decide <id>`);
    `""` when it typed none."""
    decision = turn.get("decision")
    if isinstance(decision, dict) and decision.get("id"):
        return str(decision.get("id")).partition("@")[0]
    found = TYPED_DECISION_RE.match(str(turn.get("prompt", "")))
    return found.group(1).partition("@")[0] if found else ""


def _taken_merges(project, cycle_id: str, rows, record, spared, drive: str) -> tuple:
    """`(taken, untaken)` (ORCH-653, the orchestrating session's ruling): the
    product cycle's merge decisions the judge takes beside the three, each as
    `(id, story, reasons)`, and the first that is not taken, in a sentence.
    A merge is taken when (1) its record is `approved`, settled by `session`,
    by the drive session, as the three are; (2) every reason of its packet's
    wait line is the dependency rule's (`_dependency_reason`); and (3)
    exactly one turn of the phase build the api-error pass-over does not
    spare typed it, the driver's row `decide`, a `reply` into the drive
    session, choosing `approve` -- the script's `[answers] merge`. `taken`
    is empty when one is not."""
    taken = []
    for qualified, rec in rows:
        if str(rec.get("kind", "")) != "merge":
            continue
        bare = str(rec.get("id", ""))
        if str(rec.get("status", "")) != "approved" \
                or str(rec.get("settled_by", "")) != "session" \
                or str(rec.get("settled_by_session", "")) != drive:
            return [], f"{qualified} is not taken: it was not approved by the drive session"
        reasons, fault = _merge_reasons(project, cycle_id, bare)
        if fault:
            return [], f"{qualified} is not taken: {fault}"
        others = [reason for reason in reasons if not _dependency_reason(reason)]
        if others:
            return [], (f"{qualified} is not taken: the product opened it for "
                        + "; ".join(others))
        turns = [turn for turn in _turns(record)
                 if not any(turn is one for one in spared)
                 and _in_build_phase(turn) and _typed_id(turn) == bare]
        if len(turns) != 1:
            return [], (f"{qualified} is not taken: {len(turns)} turn(s) of the "
                        "build phase typed it, not one")
        turn = turns[0]
        decision = turn.get("decision") if isinstance(turn.get("decision"), dict) else {}
        if str(turn.get("row", "")) != "decide" or str(turn.get("act", "")) != "reply" \
                or str(turn.get("into", "")) != drive \
                or str(decision.get("kind", "")) != "merge" \
                or str(decision.get("choice", "")) != "approve":
            return [], (f"{qualified} is not taken: turn {turn.get('n')} typed it, not "
                        "the script's row decide approving it into the drive session")
        taken.append((bare, bare.split(".", 1)[-1], "; ".join(reasons)))
    return taken, ""


def _product_cycle(project) -> dict:
    """The project's one cycle of kind `product`; the answer is the error
    text when the count is not exactly one."""
    found = _cycles_of_kind(project, "product")
    if len(found) == 1:
        return found[0]
    if not found:
        return "no cycle of kind product"
    return f"{len(found)} cycles of kind product"


def _drive_session(record, spared):
    """The `session_id` of the one turn whose prompt is `/vsdd-factory:drive`
    the reader of the drive turns (`_drive_turns`) holds, together with the
    number of the turns it holds unspared (r2-C1-1) and the one turn itself,
    for the sentence that names it (r7-C1-1); a turn of the
    api-error pass-over (ORCH-412) is no session of the proof. ORCH-706:
    the reader holds every turn that typed the drive skill, whatever its
    row and its phase, less the feature phase's rows `drive` (those
    `sessions` holds as ORCH-643 rules) -- and the drive session of the
    proof is the build phase's (ORCH-643): the session of the one turn only
    when that turn is of the build phase (`_in_build_phase`, a turn with no
    phase key reading as the build phase's), so a second drive in a turn
    with no phase fails by the build phase's count.
    `spared` is the list `_retyped_api_errors` gave, read once a check. The
    id is `""` unless exactly one turn typed it, and the drive session of the
    proof stays the prompt the driver types: the reader counts a prompt with
    trailing blanks (the grammar of 5.4 grants it), the session it takes is
    the one whose prompt is DRIVE_PROMPT itself (r7-C1-1)."""
    turns = _drive_turns(record, spared)
    if len(turns) == 1 and _in_build_phase(turns[0]) \
            and str(turns[0].get("prompt", "")) == DRIVE_PROMPT \
            and turns[0].get("session_id"):
        return str(turns[0].get("session_id")), 1, turns[0]
    return "", len(turns), turns[0] if len(turns) == 1 else None


def _types_drive(turn) -> bool:
    """Whether the turn typed the drive skill: its prompt, trailing blanks
    taken off, is DRIVE_PROMPT. The grammar of 5.4 (TYPED_RE) grants
    `/vsdd-factory:drive` with trailing blanks, and the driver plays a
    script row's text verbatim, so a rescue row `/vsdd-factory:drive ` types
    the drive skill: every count of the drive skill reads this, never the
    string alone (ORCH-706, r7-C1-1)."""
    return str(turn.get("prompt", "")).rstrip() == DRIVE_PROMPT


def _drive_turns(record, spared) -> list:
    """ORCH-706, the one reader of the drive turns for the checks that ask
    for the drive session: every turn the api-error pass-over does not
    spare whose prompt is the drive skill (`_types_drive`, trailing blanks
    granted), whatever its row and its phase,
    less the feature phase's rows `drive` (the driver's own, ORCH-643)."""
    return [turn for turn in _turns(record)
            if _types_drive(turn)
            and not (str(turn.get("row", "")) == "drive"
                     and str(turn.get("phase", "")) == "feature")
            and not any(turn is one for one in spared)]


def _where(turns) -> str:
    """ORCH-706: each turn named by its number, its row and its phase, in
    the order the record holds them."""
    return "; ".join(f"turn {turn.get('n')} by the row {str(turn.get('row', ''))!r} "
                     f"in the phase {str(turn.get('phase', ''))!r}" for turn in turns)


def _drive_outside(record, spared) -> str:
    """ORCH-706: the turns of the reader that stand outside the build
    phase, as `_where` lays them; `""` when there are none."""
    return _where([turn for turn in _drive_turns(record, spared)
                   if not _in_build_phase(turn)])


def _drive_sentence(drives: int, drive: str = "", outside: str = "",
                    turn=None) -> str:
    """What the drive-session checks answer when the count of the turns
    that typed `/vsdd-factory:drive` is not one, or the one turn that typed
    it holds no session id (r2-C1-1; r2-C2-1). ORCH-706: where turns of the
    drive skill stand outside the build phase, the sentence says so, each
    with its number, its row and its phase; where every one of them is of
    the build phase, the sentence of today stands word for word.
    r7-C1-1: where the one turn is of the build phase and typed the drive
    skill with trailing blanks, not DRIVE_PROMPT itself, the sentence says
    that, with the turn named -- it holds a session id, so the sentence of
    the lost id would be false."""
    if drives == 0:
        return f"no turn typed {DRIVE_PROMPT}"
    if drives == 1 and outside:
        return (f"no turn of the build phase typed {DRIVE_PROMPT}: one typed it "
                f"outside the build phase ({outside})")
    if drives == 1 and turn is not None and _in_build_phase(turn) \
            and str(turn.get("prompt", "")) != DRIVE_PROMPT:
        return (f"the build phase's turn {turn.get('n')} typed the drive skill "
                f"with trailing blanks, not {DRIVE_PROMPT} itself "
                f"({_where([turn])})")
    if drives == 1 and not drive:
        return f"the turn that typed {DRIVE_PROMPT} holds no session id"
    return f"{drives} turns typed {DRIVE_PROMPT}, not one" + _outside(outside)


def _outside(outside: str) -> str:
    """ORCH-706: the where-clause of the count sentence."""
    return f": outside the build phase {outside}" if outside else ""


#: The catch-all `["**"]` the real `vsdd init` writes for `[paths] source`
#: when it found no source folder: the blank template's value in the state
#: branch's first commit. ORCH-440: the product's own toolchain application
#: replaces it by code -- `py/vsdd/state/toolchain.py`, the line
#: `elif key == "source" and held == ["**"] and list(value) != ["**"]`:`
#: (the note `replaces the catch-all init wrote`) -- so for the class
#: `source` alone the judge reads it as unset, as the product does.
CATCH_ALL_SOURCE = ["**"]


def _check_config_by_code(evidence):
    """`factory.toml` differs from the state branch's first commit by
    allowed tables only, unset in the first commit, and every changed key
    is one the toolchain names, holding its value. Unset
    reads as the blank template's value -- and, for the class `source`
    alone, as the catch-all init wrote (ORCH-440), which the product's own
    toolchain application replaces by code. `release.version_files` is the
    key the product itself sets by code (ORCH-644, the toolchain's
    application and the release's start): a changed one passes where it
    was unset in the first commit and holds the detection's own answer
    over the project and the toolchain's `[paths].manifests`. The
    toolchain file exists and
    its plan is applied (5.1: no toolchain, or a plan that is `none`,
    `refused` or `not_approved`, cannot measure)."""
    from vsdd.state import toolchain as TC

    project = evidence.project
    state = project / ".factory"
    # ORCH-1007: the judge's git reads run under the one bound; past it, or
    # when the child does not run, the check is not measurable with the
    # child named, never a pass and never an exception out of the judge
    root_commit, blocker = _git_child(
        project, "git rev-list for the state branch's first commit",
        ["git", "-C", str(state), "rev-list", "--max-parents=0", "HEAD"])
    if blocker:
        return _not_measurable("config_by_code", "low touch", blocker)
    if root_commit.returncode != 0 or not root_commit.stdout.strip():
        return _not_measurable("config_by_code", "low touch", "no state branch")
    commit = (root_commit.stdout.decode("utf-8", errors="replace")
              .strip().splitlines()[0])
    shown, blocker = _git_child(
        project, "git show for the first commit's factory.toml",
        ["git", "-C", str(state), "show", f"{commit}:factory.toml"])
    if blocker:
        return _not_measurable("config_by_code", "low touch", blocker)
    if shown.returncode != 0:
        return _not_measurable("config_by_code", "low touch",
                               "the first commit holds no factory.toml")
    try:
        # a strict decode: a byte that is no UTF-8 in the first commit's
        # file is not read through U+FFFD and called a value (r2-C1-3) --
        # the error leaves the check and run_checks names it not measurable
        first = tomllib.loads(shown.stdout.decode("utf-8"))
        now = tomllib.loads((state / "factory.toml").read_text(encoding="utf-8"))
    except (tomllib.TOMLDecodeError, OSError) as exc:
        return _not_measurable("config_by_code", "low touch", str(exc))
    toolchain_path = project / TC.TOOLCHAIN_REL
    if not toolchain_path.is_file():
        return _not_measurable("config_by_code", "low touch", "no toolchain file")
    try:
        toolchain = tomllib.loads(toolchain_path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        return _not_measurable("config_by_code", "low touch", str(exc))
    plan = TC.toolchain_plan(project)
    plan_state = str(plan.get("state", ""))
    if plan_state in ("none", "not_approved", "refused"):
        return _not_measurable("config_by_code", "low touch",
                               "the toolchain plan is "
                               + ": ".join(word for word in (plan_state, str(plan.get("error", "")))
                                           if word))
    applied = _flatten(toolchain)
    before = _flatten(first)
    after = _flatten(now)
    # The four code tables. `flags.approved` is the table F-FILL alone
    # writes (`config/flags.md`, `Who writes it`; `tables/flag-checks.toml`,
    # F-FILL): the survey's mirror of the approved toolchain's `[flags]`, so
    # a changed key there is coded exactly when it holds the value it
    # mirrors. `factory.toml`'s own `[flags]` is a person's table
    # (`config/flags.md`, `Who writes it`): it is no code table, and a
    # changed key of it is the person's edit the check fails (the ruling on
    # widen-proof-green-r5-C1-1, part (2)).
    tables = ("commands", "commands.env", "paths", "flags.approved")
    changed = []
    for key in sorted(set(before) | set(after)):
        if before.get(key, _MISSING) == after.get(key, _MISSING):
            continue
        changed.append(key)
        if key == "release.version_files":
            # (T3, co-final-product-396-C1-2): the key the product sets by
            # code, at the toolchain's application and at the release's
            # start. It passes exactly where it was unset in the state
            # branch's first commit and now holds the one answer the
            # product's own detection gives over the project and the
            # configuration's own [paths].manifests; any other value of it
            # fails with this text of its own.
            if not _unset_in_first_commit(key, before.get(key, _MISSING)):
                return PB.Result("config_by_code", "low touch", False,
                                 f"{key} was already set in the first commit")
            named = [one for one in (toolchain.get("paths") or {})
                     .get("manifests") or () if isinstance(one, str) and one]
            from vsdd.state.detection import version_files as _vf

            answer, why_no = _vf(project, named)
            if after.get(key, _MISSING) != answer:
                spare = why_no or "no manifest holds a version"
                return PB.Result("config_by_code", "low touch", False,
                                 f"{key} does not hold the detection's "
                                 f"answer ({spare})")
            continue
        if _enclosing_table(key) not in tables:
            return PB.Result("config_by_code", "low touch", False,
                             f"{key} is not a key of the four code tables")
        was = before.get(key, _MISSING)
        if not _unset_in_first_commit(key, was):
            # Unset in `A` means absent or the blank template's value -- and,
            # for the class `source` alone, the catch-all init wrote (the
            # product's own rule, ORCH-440): a key the first commit carried
            # set beyond that was a person's or the loader's.
            return PB.Result("config_by_code", "low touch", False,
                             f"{key} was already set in the first commit")
        # The application set it, or no one did: a changed key holds the
        # toolchain's value. A key of `flags.approved` holds the value of
        # the toolchain's `[flags]` it mirrors -- `enabled` excepted, which
        # the approval itself decides (F-FILL).
        mirror = "flags.approved."
        applied_key = ("flags." + key[len(mirror):]) \
            if key.startswith(mirror) else key
        decided = key.startswith(mirror) and key.endswith(".enabled")
        if not decided:
            if applied_key not in applied:
                return PB.Result("config_by_code", "low touch", False,
                                 f"{key} is not a key the toolchain names")
            if applied[applied_key] != after.get(key, _MISSING):
                return PB.Result("config_by_code", "low touch", False,
                                 f"{key} does not hold the toolchain's value")
    if not changed:
        return PB.Result("config_by_code", "low touch", False,
                         "nothing changed since the first commit")
    if not str(now.get("commands", {}).get("test", "")):
        return PB.Result("config_by_code", "low touch", False, "commands.test is not set")
    if plan.get("lines"):
        return PB.Result("config_by_code", "low touch", False,
                         f"the toolchain still plans {len(plan['lines'])} key(s)")
    return PB.Result("config_by_code", "low touch", True,
                     f"{len(changed)} key(s) changed, all by code")


class _MISSING:
    pass


def _unset_in_first_commit(key: str, was: object) -> bool:
    """Whether a first-commit value of `key` counts as unset: absent, the
    blank template's value (`""`, `None`, `[]`) -- or, for the class
    `source` alone, the catch-all `["**"]` init wrote, which the product's
    own toolchain application replaces by code (ORCH-440, the constant
    `CATCH_ALL_SOURCE` above). Every other set value was a person's or the
    loader's."""
    if was is _MISSING or was in ("", None, []):
        return True
    return key == "paths.source" and was == CATCH_ALL_SOURCE


def _check_scaffold_alone(evidence):
    """The first wave's one story is the scaffold chore, and no other story
    stepped before the first wave's first recorded step. A real wave writes
    no `integration-r<k>` step (ORCH-494): its recorded steps are its reviews
    (`review-<lens>-l<n>-p<k>`) and its gate is the `gate-r<k>` stage of the
    wave's unit, written by the tool -- so the wave's end is the first
    `step.recorded` line of workflow `wave` whose subject is the plan
    closure's first wave, whatever the step's name."""
    from vsdd.gates import planlib as PL
    from vsdd.state import cycles as CY
    from vsdd.state.store import StoreError

    project = evidence.project
    cycle = _product_cycle(project)
    if not isinstance(cycle, dict):
        return _not_measurable("scaffold_alone", "enforceable", cycle)
    try:
        closure = CY.closure_read(project, str(cycle.get("id", "")), "plan")
    except StoreError as exc:
        return _not_measurable("scaffold_alone", "enforceable", str(exc))
    if not isinstance(closure, dict):
        return _not_measurable("scaffold_alone", "enforceable", "no plan closure")
    waves = closure.get("waves") or {}
    if not waves:
        return _not_measurable("scaffold_alone", "enforceable", "no wave in the plan closure")
    first = list(waves)[0]
    stories = list(waves[first] or [])
    if len(stories) != 1:
        return PB.Result("scaffold_alone", "enforceable", False,
                         f"the first wave {first} holds {len(stories)} stories")
    story = str(stories[0])
    meta, _rel = PL.story_meta(project, story)
    if not meta:
        return _not_measurable("scaffold_alone", "enforceable",
                               f"no story file for {story}")
    if PL.impl_method(meta) != "repo-setup":
        return PB.Result("scaffold_alone", "enforceable", False,
                         f"{story}'s implement method is {PL.impl_method(meta)!r}")
    events = _events(project)
    gate = None
    story_steps = 0
    for line in events:
        if line.get("type") != "step.recorded":
            continue
        workflow = str(line.get("workflow", ""))
        subject = str(line.get("subject", ""))
        if workflow == "wave" and subject == first:
            gate = line
            break
        if workflow == "story":
            story_steps += 1
            if subject != story:
                return PB.Result("scaffold_alone", "enforceable", False,
                                 f"a story step of {subject} ran before the wave")
    if gate is None:
        return _not_measurable("scaffold_alone", "enforceable",
                               "no step of the first wave in the event log")
    if not story_steps:
        return _not_measurable("scaffold_alone", "enforceable",
                               "no step.recorded line of story in the event log")
    return PB.Result("scaffold_alone", "enforceable", True,
                     f"{story} ran alone before the first wave's first step")


def _check_driver_resumed(evidence):
    """After each of the three `decision.recorded` lines the next
    `workflow.launched` line is the drive session's, not a resume, and
    spec, plan, release in turn. After the line of a taken merge decision
    (ORCH-653, `_taken_merges`) the next `workflow.launched` line is the
    drive session's, not a resume, and `wave`; the three are held on the
    lines that remain."""
    record = _record(evidence)
    spared = _retyped_api_errors(record, _attempts_by_n(evidence))
    drive, drives, turn = _drive_session(record, spared)
    if drives != 1 or not drive:
        return _not_measurable("driver_resumed", "low touch",
                               _drive_sentence(drives, drive,
                                               _drive_outside(record, spared),
                                               turn))
    if not (evidence.project / ".factory" / "local" / "events").is_dir():
        return _not_measurable("driver_resumed", "low touch", "no event file")
    lined = []
    for line in _events(evidence.project):
        kind = str(line.get("type", ""))
        if kind == "decision.recorded":
            lined.append(("decision", line))
        elif kind == "workflow.launched":
            lined.append(("launch", line))
    merges = _taken_ids(evidence, record, drive)
    relaunched = []  # the launch lines that answered a taken merge
    for name in merges:
        if not any(kind == "decision" and str(line.get("decision", "")) == name
                   for kind, line in lined):
            return PB.Result("driver_resumed", "low touch", False,
                             f"no decision.recorded line of {name}")
    for place, (kind, line) in enumerate(lined):
        name = str(line.get("decision", "")) if kind == "decision" else ""
        if name not in merges:
            continue
        after = next((other for what, other in lined[place + 1:] if what == "launch"), None)
        if after is None:
            return PB.Result("driver_resumed", "low touch", False,
                             f"no launch after {name}")
        workflow = str(after.get("workflow", ""))
        if str(after.get("session_id", "")) != drive:
            return PB.Result("driver_resumed", "low touch", False,
                             f"after {name} a launch of {workflow!r} outside the "
                             "driving session")
        if after.get("resume"):
            return PB.Result("driver_resumed", "low touch", False,
                             f"after {name} the launch of {workflow!r} resumed a session")
        if workflow != "wave":
            return PB.Result("driver_resumed", "low touch", False,
                             f"expected a launch of wave after {name}, got {workflow!r}")
        relaunched.append(after)
    lined = [(kind, line) for kind, line in lined
             if not (kind == "decision" and str(line.get("decision", "")) in merges)
             and not any(line is one for one in relaunched)]
    launched = []
    awaited = False  # a launch before the first decision awaits no one
    for kind, line in lined:
        if kind == "decision":
            awaited = True
            continue
        if awaited:
            launched.append(line)
            awaited = False
    if len(launched) < len(DECISION_ORDER):
        return PB.Result("driver_resumed", "low touch", False,
                         f"no launch after a decision ({len(launched)} of "
                         f"{len(DECISION_ORDER)})")
    for expected, line in zip(("spec", "plan", "release"), launched):
        if str(line.get("session_id", "")) != drive:
            return PB.Result("driver_resumed", "low touch", False,
                             f"a launch of {line.get('workflow')!r} outside the "
                             "driving session")
        if line.get("resume"):
            return PB.Result("driver_resumed", "low touch", False,
                             f"the launch of {line.get('workflow')!r} resumed a session")
        if str(line.get("workflow", "")) != expected:
            return PB.Result("driver_resumed", "low touch", False,
                             f"expected a launch of {expected}, got "
                             f"{line.get('workflow')!r}")
    return PB.Result("driver_resumed", "low touch", True,
                     "each decision relaunched the driving session")


def _taken_ids(evidence, record, drive: str) -> list:
    """The ids of the taken merge decisions of the product cycle
    (`_taken_merges`); none when one merge is not taken, or when the cycle
    or its decisions do not read -- `three_decisions` answers those, and
    this check then holds the three on every line, as before ORCH-653."""
    from vsdd.state import decisions as DE
    from vsdd.state.store import StoreError

    try:
        cycle = _product_cycle(evidence.project)
        if not isinstance(cycle, dict):
            return []
        rows = DE.decisions_list(evidence.project, cycle=str(cycle.get("id", "")))
    except (StoreError, OSError, ValueError):
        return []
    spared = _retyped_api_errors(record, _attempts_by_n(evidence))
    taken, _untaken = _taken_merges(evidence.project, str(cycle.get("id", "")), rows,
                                    record, spared, drive)
    return [bare for bare, _story, _why in taken]


def _in_build_phase(turn: dict) -> bool:
    """ORCH-502-judge: the proof means the product cycle's release, and a
    delivered feature types a `release` decision of its own in the phase
    `feature`; the turn is of the build phase. A turn row that carries no
    phase -- none is known -- reads as a build-phase turn."""
    return str(turn.get("phase", "")) in ("", "build")


def _check_route_done(evidence):
    """The snapshot of the newest build-phase turn the api-error pass-over
    does not spare that typed release's decision reads done, no cycle, the
    driver off (ORCH-445: after a resume the dead turn is the first of its
    row; ORCH-502-judge: the feature phase's decisions stand outside it)."""
    record = _record(evidence)
    spared = _retyped_api_errors(record, _attempts_by_n(evidence))
    turn = None
    for candidate in _turns(record):
        if any(candidate is one for one in spared):
            continue
        decision = candidate.get("decision")
        if isinstance(decision, dict) and decision.get("id") == "release" \
                and _in_build_phase(candidate):
            turn = candidate
    if turn is None:
        return _not_measurable("route_done", "restartable", "no turn for release")
    n = turn.get("snapshot")
    path = evidence.run_dir / "snapshots" / f"{n}.json"
    if not path.is_file():
        return _not_measurable("route_done", "restartable",
                               "no snapshot of the turn that typed release")
    try:
        taken = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return _not_measurable("route_done", "restartable", str(exc))
    status = taken.get("status")
    if not isinstance(status, dict) or "next" not in status:
        return _not_measurable("route_done", "restartable", "a status with no next")
    nxt = status.get("next") or {}
    if str(nxt.get("kind", "")) != "done":
        return PB.Result("route_done", "restartable", False,
                         f"the route stands at {nxt.get('kind')!r}")
    if status.get("cycle") is not None:
        return PB.Result("route_done", "restartable", False,
                         "the cycle is still open")
    driver = status.get("driver") or {}
    if str(driver.get("state", "")) != "off":
        return PB.Result("route_done", "restartable", False,
                         f"the driver is {driver.get('state')!r}")
    return PB.Result("route_done", "restartable", True,
                     "the route is done and the driver off")


#: ORCH-1307, ORCH-1424: a version or a tag's name is cut at 96
_SPOKEN_CHARS = 96
_SPOKEN_MARK = " [... {} characters]"


def _spoken(word: str) -> str:
    """A word a project's own run wrote -- a cycle's version, a tag's name
    or a baseline -- as a sentence carries it (ORCH-1307, ORCH-1424), as
    the brownfield judge's ::_spoken does since co-final-product-231:
    every character that cannot be printed stands in repr's marked form,
    and a word past the bound is cut with its length said. The word
    decides the ref git is asked for; only the sentence that names it is
    marked, so two plays of one tree still answer one line."""
    word = str(word)
    if len(word) > _SPOKEN_CHARS:
        return repr(word[:_SPOKEN_CHARS])[1:-1] + _SPOKEN_MARK.format(len(word))
    return repr(word)[1:-1]


def _check_feature_delta(evidence):
    """One feature cycle opened after the product cycle closed, trivial,
    baselined on the release, launched in its own phase's session; a turn of
    the api-error pass-over (ORCH-412) is no session of the proof, so the
    phase's session is read from the first turn it does not spare
    (r2 ORCH-445)."""
    from vsdd.config import ConfigError, load as _load_config
    from vsdd.state import cycles as CY
    from vsdd.state.store import StoreError

    project = evidence.project
    record = _record(evidence)
    product = _product_cycle(project)
    if not isinstance(product, dict):
        return _not_measurable("feature_delta", "lean", product)
    try:
        directory = CY.cycles_dir(project)
        records = []
        if directory.is_dir():
            for entry in sorted(directory.iterdir()):
                if not entry.is_dir() or entry.name == "_standing":
                    continue
                rec = CY.cycle_read(project, entry.name)
                if isinstance(rec, dict):
                    records.append(rec)
    except StoreError as exc:
        return _not_measurable("feature_delta", "lean", str(exc))
    features = [rec for rec in records if rec.get("kind") == "feature"]
    if not features:
        return PB.Result("feature_delta", "lean", False, "no feature cycle")
    if len(features) > 1:
        return PB.Result("feature_delta", "lean", False,
                         f"{len(features)} feature cycles")
    feature = features[0]
    if str(feature.get("route", "")) != "trivial":
        return PB.Result("feature_delta", "lean", False,
                         f"the feature cycle's route is {feature.get('route')!r}")
    version = str(product.get("version", ""))
    if not version:
        return _not_measurable("feature_delta", "lean", "no version of the closed cycle")
    closed = str(product.get("closed", ""))
    opened = str(feature.get("opened", ""))
    if closed and opened and opened < closed:
        return PB.Result("feature_delta", "lean", False,
                         "the feature cycle opened before the product cycle closed")
    baseline = str(feature.get("baseline", ""))
    if not baseline:
        return PB.Result("feature_delta", "lean", False, "no baseline")
    try:
        format_word = str(_load_config(project / ".factory" / "factory.toml")
                          .get("release", "tag_format"))
    except (OSError, ConfigError) as exc:
        # a check never passes on a default it fell back to when the
        # configuration does not read (WR-proof-green-C1-2); the loader's
        # own default for an unset key is `v{version}` and needs no guard
        return _not_measurable("feature_delta", "lean", str(exc))
    # ORCH-1007: the read under the judge's one bound; past it, or when the
    # child does not run, the check fails with the child named. ORCH-1087:
    # the tag is a ref's exact name, never a revision -- the check reads
    # through the tag's reader, which asks the standing, the hash and the
    # peel, and hands no name to git after the hash. The tag of the delta's
    # read is the product cycle's release tag, as the check read it on
    # `since` (fix-green-judge-request-effect-r3-C1-1): the feature cycle's
    # own version and tag are no part of the read, and the baseline test
    # below stays on the product cycle's version and its tag
    tag = format_word.replace("{version}", version)
    done, blocker, unresolved = _tag_commit(project, tag)
    if blocker:
        return PB.Result("feature_delta", "lean", False, blocker)
    if unresolved:
        return PB.Result("feature_delta", "lean", False,
                         f"the release tag {_spoken(tag)} does not resolve")
    if baseline not in (version, tag):
        return PB.Result("feature_delta", "lean", False,
                         f"the baseline {_spoken(baseline)} is neither "
                         f"{_spoken(version)} nor {_spoken(tag)}")
    launches = _events(project)
    spared = _retyped_api_errors(record, _attempts_by_n(evidence))
    firsts = [turn for turn in _turns(record)
              if turn.get("phase") == "feature"
              and not any(turn is one for one in spared)]
    if not firsts:
        return _not_measurable("feature_delta", "lean", "no turn of the feature phase")
    session = str(firsts[0].get("session_id", ""))
    if not any(str(line.get("type", "")) == "workflow.launched"
               and str(line.get("workflow", "")) == "feature"
               and str(line.get("session_id", "")) == session
               for line in launches):
        return PB.Result("feature_delta", "lean", False,
                         "no launch of feature in the feature phase's session")
    return PB.Result("feature_delta", "lean", True,
                     f"the feature runs in delta scope on '{_spoken(baseline)}'")


#: The seconds a git child of the effect reader may run: the bound the
#: judge's other git reads use. A child that runs past it fails the check
#: with one sentence that says which, never a pass and never an exception
#: out of the judge (ORCH-838's ruling, on row 80's check as on the others).
GIT_BOUND_SECONDS = 60

#: The caller's git variables that choose the repository a git child reads
#: or its objects (fix-green-judge-request-effect-r2-C1-4): `GIT_DIR`
#: overrides `-C`, the rest name another work tree, object store, index,
#: namespace or home of the replace refs. Every child of `_git_child` runs
#: without them, in the repository the check named, and nowhere else.
GIT_ENV_DROPS = frozenset((
    "GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE",
    "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_NAMESPACE", "GIT_REPLACE_REF_BASE"))


def _cycles_of_kind(project, kind: str) -> list:
    """The project's cycles of one kind, in directory order; the one reader
    under _product_cycle and _one_feature_cycle (fix-green-judge-request-
    effect-C1-3). Read through the cycles' own module: a cycle record that
    does not read is corruption and raises."""
    from vsdd.state import cycles as CY

    found = []
    directory = CY.cycles_dir(project)
    if directory.is_dir():
        for entry in sorted(directory.iterdir()):
            if not entry.is_dir() or entry.name == "_standing":
                continue
            rec = CY.cycle_read(project, entry.name)
            if isinstance(rec, dict) and rec.get("kind") == kind:
                found.append(rec)
    return found


def _one_feature_cycle(project) -> dict | str:
    """The project's one cycle of kind `feature`, by _product_cycle's form
    (ORCH-798); the answer is the error text when the count is not exactly
    one."""
    found = _cycles_of_kind(project, "feature")
    if len(found) == 1:
        return found[0]
    if not found:
        return "no feature cycle"
    return f"{len(found)} feature cycles"


def _script_named() -> str:
    """ORCH-751's last rule: every answer feature_effect gives after the
    load names the script it read, its path under the tree and its digest,
    as `record` names the script's digest -- from a failed cell a reader
    can tell which script's effect was looked for."""
    path = PROOFS / "scripts" / SCRIPT_NAME
    try:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        digest = "unreadable"
    return (f"the script read was tests/e2e/proofs/scripts/{SCRIPT_NAME}, "
            f"digest {digest}")


def _at_tag(tag: str) -> str:
    """The words every failing sentence of the effect check names the read
    in: the tag it read (the director's term (1) on row 80). ORCH-1424: the
    tag is said through ::_spoken, as in every sentence of the judge that
    names it."""
    return f"at the tag {_spoken(tag)}"


def _git_child(project, what: str, argv: list, table=None, value=None) -> tuple:
    """`(answer, blocker)`: one bounded git child of the judge's readers,
    `what` naming the child in the sentences. ORCH-838's ruling: a child
    that exits otherwise than answered below, runs past its bound or leaves
    no answer FAILS the check with one sentence that says which, never a
    pass and never an exception out of the judge; nothing git prints is
    read as an answer. The caller reads the answer's exit and output. A
    reader that holds no value and table of its own calls the child without
    them and its sentence names none (ORCH-1007); where `feature_effect`
    calls the child, the call site answers the blocker with the script
    read named after it (fix-green-judge-request-effect-C1-4). The child
    runs with the caller's repository-choosing git variables dropped
    (GIT_ENV_DROPS, fix-green-judge-request-effect-r2-C1-4)."""
    import subprocess

    unread = "" if table is None else f", the value {value!r} under {table} unread"
    # the caller's git environment does not choose the repository the child
    # reads (fix-green-judge-request-effect-r2-C1-4): `-C` decides, and the
    # objects come from the repository's own store
    env = {key: one for key, one in os.environ.items()
           if key not in GIT_ENV_DROPS}
    try:
        return subprocess.run(argv, capture_output=True, check=False,
                              timeout=GIT_BOUND_SECONDS, env=env), ""
    except subprocess.TimeoutExpired:
        return None, (f"{what} ran past the bound of {GIT_BOUND_SECONDS} s "
                      f"the judge's git reads use{unread}")
    except (OSError, ValueError) as exc:
        return None, f"{what} does not run{unread}: {exc!r}"


def _tag_commit(project, tag: str, table=None, value=None) -> tuple:
    """`(commit, blocker, unresolved)`: the commit the release tag names.
    ORCH-1087: the tag is a ref's exact name, never a revision -- no
    revision syntax, no describe name, no abbreviation. The standing is
    asked by its exit code (`git show-ref --verify --quiet`: exit 1 answers
    unresolved; nothing git prints is read as an answer), the ref's own
    value is counted only as forty hex (`git show-ref --verify --hash`)
    and those forty hex are peeled by `git
    --no-replace-objects rev-parse --verify --quiet <forty hex>^{commit}`;
    after the hash no name is handed to git again. The standing's and the
    hash's die for a name that yields no usable ref -- show-ref --verify
    exits 128 with 'not a valid ref' for a name that is no ref, and with
    'bad ref' where the ref's object cannot be read -- answers unresolved,
    as the read by revision answered: the exit code decides, never a word
    git printed. Every other exit is named. The peel's own quiet
    miss (exit 1) answers unresolved, as the read by revision did; the
    peel's every otherwise-exit is named (r2's K9). Every caller asks
    the peel -- feature_delta's read, which names no released tree, peels
    too (fix-green-judge-request-effect-r3-C2-2). A child
    past its bound or that does not run answers the blocker, with the
    value and the table named when the caller reads them -- and the
    otherwise-exits name the value and the table only when the caller
    reads one, the delta's read naming neither (ORCH-1007). Every child
    runs with the caller's repository-choosing git variables dropped
    (GIT_ENV_DROPS, fix-green-judge-request-effect-r2-C1-4)."""
    unread = ("" if table is None
              else f", the value {value!r} under {table} unread")
    standing, blocker = _git_child(
        project, f"git show-ref for the tag {_spoken(tag)}",
        ["git", "--no-replace-objects", "-C", str(project),
         "show-ref", "--verify", "--quiet", "--", f"refs/tags/{tag}"],
        table, value)
    if blocker:
        return "", blocker, False
    if standing.returncode in (1, 128):
        return "", "", True
    if standing.returncode != 0:
        err = " ".join(standing.stderr.decode("utf-8", errors="replace").split())
        return "", (f"git show-ref for the tag {_spoken(tag)} failed "
                    f"(exit {standing.returncode}){unread}: {err}"), False
    hashed, blocker = _git_child(
        project, f"git show-ref for the tag {_spoken(tag)}",
        ["git", "--no-replace-objects", "-C", str(project),
         "show-ref", "--verify", "--hash", "--", f"refs/tags/{tag}"],
        table, value)
    if blocker:
        return "", blocker, False
    one = hashed.stdout.decode("utf-8", errors="replace").strip()
    if hashed.returncode == 128:
        return "", "", True
    if hashed.returncode != 0 or not COMMIT_RE.fullmatch(one):
        err = " ".join(hashed.stderr.decode("utf-8", errors="replace").split())
        return "", (f"git show-ref for the tag {_spoken(tag)} failed "
                    f"(exit {hashed.returncode}){unread}: {err}"), False
    peeled, blocker = _git_child(
        project, f"git rev-parse for the tag {_spoken(tag)}",
        ["git", "--no-replace-objects", "-C", str(project),
         "rev-parse", "--verify", "--quiet", f"{one}^{{commit}}"],
        table, value)
    if blocker:
        return "", blocker, False
    if peeled.returncode == 1:
        return "", "", True
    commit = peeled.stdout.decode("utf-8", errors="replace").strip()
    if peeled.returncode != 0 or not COMMIT_RE.fullmatch(commit):
        err = " ".join(peeled.stderr.decode("utf-8", errors="replace").split())
        return "", (f"git rev-parse for the tag {_spoken(tag)} failed "
                    f"(exit {peeled.returncode}){unread}: {err}"), False
    return commit, "", False


def _check_feature_effect(evidence):
    """ORCH-798: the effect the script's feature request names stands in
    the tree the feature cycle released. The script is the tree's own
    scripts/green.toml, loaded through the scripts' loader; the file form's
    meaning is the grammar home's own words, the comment above
    EFFECT_FILE_KEYS in tests/e2e/proofs/script.py: the file, read as TOML,
    holds that value under that table, whatever the key is called. The
    check reads no word of a story and no record of a unit: one file at one
    tag decides. The tag is asked as a ref's exact name, never a revision,
    and peeled to its commit (the tag's reader `_tag_commit`: the standing
    by its exit code, the ref's value counted only as forty hex, the peel
    by that object id, replace refs set aside on every read of the check;
    ORCH-1087), the path's tree entry is taken in that
    commit (`git ls-tree -z`, replace refs set aside on every read of the
    check) and judged by its mode: a regular file is read by its own object
    id (`git cat-file blob <oid>`), all under GIT_BOUND_SECONDS, and after
    the peel no name git could resolve otherwise is used
    (ORCH-1006, fix-green-judge-request-effect-C2-1). Every sentence after
    the load names the script read (ORCH-751)."""
    from tests.e2e.proofs import script as SC
    from vsdd.config import ConfigError, load as _load_config

    script_path = PROOFS / "scripts" / SCRIPT_NAME
    try:
        loaded = SC.load(script_path)
    except SC.ScriptError as exc:
        return PB.Result(
            "feature_effect", "lean", False,
            f"the tree's own scripts/{SCRIPT_NAME} does not load: {exc}")
    except (OSError, ValueError) as exc:
        return PB.Result(
            "feature_effect", "lean", False,
            f"the tree's own scripts/{SCRIPT_NAME} does not read: {exc!r}")
    named = _script_named()
    phases = [phase for phase in loaded.phases if phase.name == "feature"]
    if len(phases) != 1:
        return PB.Result("feature_effect", "lean", False,
                         f"{len(phases)} phases named feature in the script; "
                         f"{named}")
    # the loader's own prefix where the tree's loader knows it (C1-3); the
    # local copy stands for the older trees whose loader has no such
    # constant -- the judge loads on every tree it judges from
    prefix = getattr(SC, "FEATURE_PREFIX", FEATURE_REQUEST)
    # the loader's own rule for a request row, its text stripped of
    # leading blanks first (fix-green-judge-request-effect-C2-3)
    requests = [row for row in phases[0].open
                if str(row.text).lstrip().startswith(prefix)]
    if not requests:
        return PB.Result("feature_effect", "lean", False,
                         f"the phase feature types no feature request; {named}")
    if len(requests) > 1:
        return PB.Result("feature_effect", "lean", False,
                         f"{len(requests)} feature requests in the phase "
                         f"feature; {named}")
    effect = getattr(requests[0], "effect", None)
    if not isinstance(effect, dict):
        # the loader refuses a request whose row names no effect (the
        # director's term (2) on row 80); an older tree's loader, which
        # knows no effect key at all, answers at the load above or here
        return PB.Result("feature_effect", "lean", False,
                         f"the feature request names no effect; {named}")
    file, table, value = effect.get("file"), effect.get("table"), effect.get("value")
    if file is None or table is None or value is None:
        return PB.Result(
            "feature_effect", "lean", False,
            "the effect of the feature request is not the file form of "
            f"file, table and value, so the request's effect is not read; "
            f"{named}")
    cycle = _one_feature_cycle(evidence.project)
    if not isinstance(cycle, dict):
        return _not_measurable("feature_effect", "lean", f"{cycle}; {named}")
    version = str(cycle.get("version", ""))
    if not version:
        return _not_measurable("feature_effect", "lean",
                               f"the feature cycle released no version; {named}")
    try:
        format_word = str(_load_config(evidence.project / ".factory" / "factory.toml")
                          .get("release", "tag_format"))
    except (OSError, ConfigError) as exc:
        # a check never passes on a default it fell back to when the
        # configuration does not read (WR-proof-green-C1-2)
        return _not_measurable("feature_effect", "lean", f"{exc}; {named}")
    tag = format_word.replace("{version}", version)
    # one rule over the children of the read: every one of them runs with
    # replace refs set aside (fix-green-judge-request-effect-r2-C1-1), so
    # the commit the tag's reader answers is the tag's own and nothing is
    # read through a replacement. The tag is a ref's exact name, never a
    # revision (ORCH-1087): the reader asks the standing, the hash and the
    # peel, and hands no name to git after the hash
    released, blocker, unresolved = _tag_commit(
        evidence.project, tag, table, value)
    if blocker:
        return PB.Result("feature_effect", "lean", False, f"{blocker}; {named}")
    if unresolved:
        return PB.Result(
            "feature_effect", "lean", False,
            f"the release tag {_spoken(tag)} does not resolve, so the value "
            f"{value!r} under {table} reads nothing from {file}; {named}")
    # the path's tree entry, read in the commit the tag names with replace
    # refs set aside, and judged by its mode -- never by an object's kind at
    # a name git could resolve otherwise (ORCH-1006,
    # fix-green-judge-request-effect-C2-1). The spelling answers as the
    # tree's own <tag>:<path> read answers
    # (fix-green-judge-request-effect-r2-C2-1): leading './' parts are
    # dropped; one trailing '/' is dropped and remembered; what remains must
    # be non-empty and hold no empty part and no '.' part, or the check
    # answers 'no such file' and reads nothing
    asked = str(file)
    while asked.startswith("./"):
        asked = asked[2:]
    trailing = asked.endswith("/")
    if trailing:
        asked = asked[:-1]
    if not asked or any(part in ("", ".") for part in asked.split("/")):
        return PB.Result(
            "feature_effect", "lean", False,
            f"no such file {_at_tag(tag)}: the value {value!r} under {table} "
            f"read nothing from {file}; {named}")
    listed, blocker = _git_child(
        evidence.project, f"git ls-tree {_spoken(tag)} -- {file}",
        ["git", "--no-replace-objects", "--literal-pathspecs", "-C",
         str(evidence.project), "ls-tree", "-z", released, "--", asked],
        table, value)
    if blocker:
        return PB.Result("feature_effect", "lean", False, f"{blocker}; {named}")
    if listed.returncode != 0:
        err = " ".join(listed.stderr.decode("utf-8", errors="replace").split())
        return PB.Result(
            "feature_effect", "lean", False,
            f"git ls-tree {_spoken(tag)} -- {file} failed (exit {listed.returncode}), "
            f"the value {value!r} under {table} unread: {err}; {named}")
    entries = [one for one in listed.stdout.split(b"\0") if one]
    if not entries:
        return PB.Result(
            "feature_effect", "lean", False,
            f"no such file {_at_tag(tag)}: the value {value!r} under {table} "
            f"read nothing from {file}; {named}")
    if len(entries) != 1:
        return PB.Result(
            "feature_effect", "lean", False,
            f"git ls-tree {_spoken(tag)} -- {file} lists {len(entries)} entries, not "
            f"one, the value {value!r} under {table} unread; {named}")
    # the entry is taken only when the path it carries is the effect's file
    # as the tree spells it (fix-green-judge-request-effect-r2-C1-2): any
    # other path is never read
    carried = entries[0].split(b"\t", 1)
    if len(carried) != 2 or carried[1] != asked.encode("utf-8"):
        actual = carried[-1].decode("utf-8", errors="replace")
        return PB.Result(
            "feature_effect", "lean", False,
            f"git ls-tree {_spoken(tag)} -- {asked} answers the path {actual!r}, not "
            f"the effect's file, the value {value!r} under {table} unread; "
            f"{named}")
    head = entries[0].split(b"\t", 1)[0].decode("ascii", errors="replace").split()
    mode, kind, oid = (head + ["", "", ""])[:3]
    if trailing and mode != "040000":
        # a spelling that ended in a slash names a folder: a file read at
        # such a spelling reads nothing, and a folder named so answers the
        # folder sentence below (fix-green-judge-request-effect-r2-C2-1)
        return PB.Result(
            "feature_effect", "lean", False,
            f"no such file {_at_tag(tag)}: the value {value!r} under {table} "
            f"read nothing from {file}; {named}")
    if mode == "040000":
        return PB.Result(
            "feature_effect", "lean", False,
            f"the path {file} is a folder {_at_tag(tag)}, not a readable "
            f"file, the value {value!r} under {table} unread; {named}")
    if mode == "160000":
        return PB.Result(
            "feature_effect", "lean", False,
            f"the path {file} is a submodule {_at_tag(tag)}, not a readable "
            f"file, the value {value!r} under {table} unread; {named}")
    if mode == "120000":
        return PB.Result(
            "feature_effect", "lean", False,
            f"the path {file} is a symbolic link {_at_tag(tag)}, not read, "
            f"the value {value!r} under {table} unread; {named}")
    if mode not in ("100644", "100755") or kind != "blob":
        return PB.Result(
            "feature_effect", "lean", False,
            f"git ls-tree {_spoken(tag)} -- {file} answers mode {mode!r} and kind "
            f"{kind!r} for the path, not a file's, the value {value!r} under "
            f"{table} unread; {named}")
    # the file by its own object id, replace refs set aside: no name git
    # could resolve otherwise is used after the first rev-parse
    blob, blocker = _git_child(
        evidence.project, f"git cat-file blob {_spoken(tag)}:{file}",
        ["git", "--no-replace-objects", "-C", str(evidence.project),
         "cat-file", "blob", oid], table, value)
    if blocker:
        return PB.Result("feature_effect", "lean", False, f"{blocker}; {named}")
    if blob.returncode != 0:
        err = " ".join(blob.stderr.decode("utf-8", errors="replace").split())
        return PB.Result(
            "feature_effect", "lean", False,
            f"git cat-file blob {_spoken(tag)}:{file} failed, the value {value!r} under "
            f"{table} unread: {err}; {named}")
    try:
        text = blob.stdout.decode("utf-8")
    except UnicodeDecodeError as exc:
        return PB.Result(
            "feature_effect", "lean", False,
            f"the file {file} {_at_tag(tag)} is not UTF-8, the value "
            f"{value!r} under {table} unread: {exc}; {named}")
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        return PB.Result(
            "feature_effect", "lean", False,
            f"the file {file} {_at_tag(tag)} does not parse as TOML, the "
            f"value {value!r} under {table} unread: {exc}; {named}")
    walked = data
    for part in str(table).split("."):
        if not isinstance(walked, dict) or part not in walked:
            return PB.Result(
                "feature_effect", "lean", False,
                f"the table {table} does not stand in {file} "
                f"{_at_tag(tag)}, where the value {value!r} was looked "
                f"for; {named}")
        walked = walked[part]
    if not isinstance(walked, dict):
        return PB.Result(
            "feature_effect", "lean", False,
            f"in {file} {_at_tag(tag)} the table {table} is {walked!r}, "
            f"not a table holding the value {value!r}; {named}")
    # the kind as well as the value (C1-2): a TOML 1 is no effect value
    # true, and 1.0 is no 1 -- Python equality holds across the kinds
    if not any(type(found) is type(value) and found == value
               for found in walked.values()):
        stand = ", ".join(repr(one) for one in walked.values()) or "(none)"
        return PB.Result(
            "feature_effect", "lean", False,
            f"the value {value!r} does not stand under {table} in {file} "
            f"{_at_tag(tag)}: the values that stand there are {stand}; {named}")
    return PB.Result(
        "feature_effect", "lean", True,
        f"the effect stands: {value!r} under {table} in {file} "
        f"{_at_tag(tag)}; {named}")


# --------------------------------------------------------------------------
# The figures of platform items 7, 21 and 22, and the checks over them.


#: ORCH-441: the forms the methods' own sentences name as approved (the
#: command sentence of the approval rule, the git sentence, and the plugin's
#: own tool). Defined below, beside the readers, as a tuple of
#: `(form, predicate)`: the second limit reads it, and emptying it removes
#: the limit.
#: The one filter after ` 2>&1` that the command sentence reads (word for
#: word, for the tie test with tests/lint/test_method_command_spelling.py).
NAMED_FILTERS = ("| tail -n <N>", "| head -n <N>", "| wc -l", "| grep <one pattern>")
#: The verbs the git sentence reads, where the `vsdd.rules.auto_allow.GIT`
#: table is not offered by the tree the judge runs from.
GIT_FALLBACK = ("add", "commit", "status", "diff", "log")


def _filter_pattern(named: str) -> str:
    """One row of NAMED_FILTERS as a regular-expression body, its leading
    `|` left to the prefix of the whole pattern: the words read literally,
    `<N>` the count, `<one pattern>` one grep pattern."""
    out = ""
    rest = named.strip().removeprefix("|").strip()
    while rest:
        if rest.startswith("<N>"):
            out += r"\d+"
            rest = rest[len("<N>"):]
        elif rest.startswith("<one pattern>"):
            out += r"[^|;&]+"
            rest = rest[len("<one pattern>"):]
        else:
            out += re.escape(rest[0])
            rest = rest[1:]
    return out


#: The trailing filter of the command sentence, built from NAMED_FILTERS
#: itself (r2 ORCH-441), so the tie test ties constants the code reads.
_TRAILING_FILTER = re.compile(
    r"\s*\|\s*(?:" + "|".join(_filter_pattern(word) for word in NAMED_FILTERS)
    + r")$")

#: The classes of a counted refusal, as the rehearsal's reading of the real
#: leg used them; a Bash command falls in the first class its shape meets,
#: and a refusal of another tool is a tool refusal.
CLASS_MORE_AROUND = "a configured command with more around it"
CLASS_GIT_SHAPE = "git after cd or two verbs in one"
CLASS_GIT_VERB = "a git verb the table does not read"
CLASS_FILE_MOVE = "a plain file move (rm, mkdir, mv, cp)"
CLASS_INTERPRETER = "an interpreter one-liner or a test line that is no configured command"
CLASS_READ = "a read program"
CLASS_TOOL = "a tool refusal (Write, Read, Edit, with the rule's code)"
CLASS_OTHER = "other"

_FILE_MOVES = frozenset(("rm", "mkdir", "mv", "cp", "rmdir", "ln", "touch"))
_INTERPRETERS = frozenset(("python", "python3", "node", "npm", "npx", "perl", "ruby",
                           "sh", "bash", "dash", "zsh", "uv", "pytest"))
_READ_PROGRAMS = frozenset(("ls", "cat", "head", "tail", "grep", "rg", "find", "wc",
                            "sort", "uniq", "diff", "stat", "file", "which", "pwd",
                            "echo", "printf", "date", "whoami", "uname", "du", "df",
                            "env", "printenv", "true", "false"))
_SEGMENTS = re.compile(r"&&|\|\||;|\|")
#: The classes in the order the sentences of the answers name them (r2
#: ORCH-441). Every class `_bash_class` and `_class_rows` give is named
#: here, and a class not named here is read by no sentence.
CLASS_ORDER = (CLASS_MORE_AROUND, CLASS_GIT_SHAPE, CLASS_GIT_VERB, CLASS_FILE_MOVE,
               CLASS_INTERPRETER, CLASS_READ, CLASS_TOOL, CLASS_OTHER)


def _refusal_records(attempt) -> list:
    """GC's own reader of item 52: one record per refused step call of the
    attempt, counted once by agent id and `tool_use_id`, carrying the tool
    and -- where the platform's transcript holds them -- the Bash command
    and the rule's code. Tied to the probe's count by ``gt::prompt_tie``;
    `_refused_pairs` derives its (agent, id) pairs from these records."""
    out: dict = {}
    for agent_id, lines in attempt.transcripts.items():
        calls = _tool_calls(lines)
        for record in lines:
            if record.get("type") != "user":
                continue
            decision = record.get("permissionDecision") or {}
            for item in (record.get("message") or {}).get("content") or []:
                if not isinstance(item, dict) or not item.get("is_error"):
                    continue
                refused = (
                    (decision.get("decision") == "reject"
                     and decision.get("source") != "hook")
                    or "requires approval" in str(item.get("content", ""))
                )
                if not refused:
                    continue
                tool_use_id = str(item.get("tool_use_id", ""))
                key = (agent_id, tool_use_id if tool_use_id in calls else "?")
                if key not in out:
                    tool, command = calls.get(tool_use_id, ("?", None))
                    out[key] = {"agent": agent_id, "tool_use_id": key[1],
                                "tool": tool, "command": command,
                                "code": str(decision.get("reasonCode")
                                            or decision.get("reason") or "")}
    return list(out.values())


def _refused_pairs(attempt) -> list:
    """GC's own reader of item 52, kept beside ``PB.refused_step_calls``:
    one (agent, id) pair per refused step call of the attempt."""
    return [(record["agent"], record["tool_use_id"])
            for record in _refusal_records(attempt)]


def _denial_records(attempt) -> list:
    """The attempt's result `permission_denials`, in the platform's real keys
    -- `tool_name`, `tool_input: {command}`, `reasonCode` (ORCH-441). One
    record per denial, of the shape `_class_rows` reads; the one reader for
    `_prompts_figure` and `_session_refusals`. No invented `tool`/`command`/
    `reason` keys are read beside them (r2-C2-2): no record the driver
    writes holds them."""
    out = []
    for entry in (attempt.result or {}).get("permission_denials") or []:
        data = entry if isinstance(entry, dict) else {}
        tool_input = data.get("tool_input")
        command = tool_input.get("command") if isinstance(tool_input, dict) else None
        out.append({"agent": "unknown", "role": "unknown",
                    "tool": str(data.get("tool_name") or "?"),
                    "command": command,
                    "code": str(data.get("reasonCode") or "")})
    return out


def _tool_calls(lines: list) -> dict:
    """The `{tool_use_id: (tool, command)}` of one transcript's tool calls."""
    calls = {}
    for record in lines:
        if record.get("type") != "assistant":
            continue
        for item in (record.get("message") or {}).get("content") or []:
            if isinstance(item, dict) and item.get("type") == "tool_use":
                data = item.get("input")
                calls[str(item.get("id", ""))] = (
                    str(item.get("name", "?")),
                    data.get("command") if isinstance(data, dict) else None)
    return calls


def _scope_of(project) -> str:
    """The auto-allow scope the project was initialised at (D5), through the
    loader that owns the configuration's keys."""
    from vsdd.config import ConfigError, load as _load_config

    try:
        rules = _load_config(project / ".factory" / "factory.toml").data.get("hooks") or {}
        return str(((rules.get("rules") or {}).get("auto-allow") or {}).get("scope", ""))
    except (OSError, KeyError, ConfigError):
        return ""


def _git_verbs() -> frozenset:
    """The verbs the git sentence reads: the keys of the tree's own
    `vsdd.rules.auto_allow.GIT` where the module offers the table, else the
    fallback five. The handler is narrowed to the import's own failures
    (r2-C1-2): any other break of the import is a red, not a silent
    fallback."""
    try:
        from vsdd.rules import auto_allow as AA

        table = getattr(AA, "GIT", None)
        if isinstance(table, dict) and table:
            return frozenset(str(key) for key in table)
    except (ImportError, AttributeError):  # trees below the module's unit
        pass
    return frozenset(GIT_FALLBACK)


def _project_commands(project) -> tuple:
    """The project's `[commands]`, as the configuration prints them, read
    through the loader that owns the configuration's keys."""
    from vsdd.config import ConfigError, load as _load_config

    try:
        table = (_load_config(project / ".factory" / "factory.toml").data
                 .get("commands") or {})
    except (OSError, KeyError, ConfigError):
        return ()
    return tuple(str(value) for value in table.values()
                 if isinstance(value, str) and value.strip())


def _programs(command: str) -> list:
    programs = []
    for segment in _SEGMENTS.split(command):
        words = segment.strip().split()
        if words:
            programs.append(words[0].strip("'\""))
    return programs


def _first_git_verb(command: str) -> str:
    """The verb of the command's first git call; `git -C <path> <verb>`."""
    for segment in _SEGMENTS.split(command):
        words = segment.strip().split()
        if words and words[0] == "git":
            rest = words[1:]
            if rest[:1] == ["-C"]:
                rest = rest[2:]
            return rest[0] if rest else ""
    return ""


@functools.lru_cache(maxsize=None)
def _worktree_paths(project: str) -> frozenset:
    """The directories `git -C <project> worktree list --porcelain` names
    (r2 ORCH-441); the judge starts no program but git, and a project that
    is no repository, or no git on the machine, names none. The read is one
    bounded child of `_git_child` (ORCH-1104, part (1)): the caller's
    repository-choosing git variables are dropped. A child that runs past
    its bound is raised, not answered (co-final-product-255-C1-1): the
    base's `TimeoutExpired`, which run_checks reads as the check's not
    measurable with the child named, for a child past its bound never
    passes (ORCH-838). A child that does not run, or exits otherwise than
    answered, keeps answering the empty set, as before. A path of the
    listing that is no UTF-8 is read with a replacement character and
    never empties the listing (ORCH-1549, ratified by (J-b))."""
    done, blocker = _git_child(
        project, "git worktree list for the command sentence's cd targets",
        ["git", "-C", project, "worktree", "list", "--porcelain"])
    if blocker:
        if "ran past the bound" in blocker:
            raise TimeoutError(blocker)
        return frozenset()
    if done.returncode != 0:
        return frozenset()
    stdout = done.stdout.decode("utf-8", errors="replace")
    return frozenset(os.path.normpath(line[len("worktree "):])
                     for line in stdout.splitlines()
                     if line.startswith("worktree "))


def _named_command(command: str, project, commands, git_verbs) -> bool:
    """The command sentence's form: the whole command is
    `cd <worktree> && <the command as the configuration prints it>`, the
    worktree the project or any of its worktrees -- a path under
    `<project>/.worktrees/`, or one the project's worktree list names, the
    target word's shell quotes taken off -- with nothing after it but ` 2>&1`
    and one filter the approval rule reads (r2 ORCH-441)."""
    import shlex

    body = str(command).strip()
    matched = re.match(r"^cd\s+(.+?)\s*&&\s*(.*)$", body)
    if not matched:
        return False
    try:
        parts = shlex.split(matched.group(1))
    except ValueError:
        return False
    if len(parts) != 1:
        return False
    try:
        target = os.path.normpath(parts[0])
        home = os.path.normpath(str(project))
    except ValueError:
        return False
    under = os.path.join(home, ".worktrees") + os.sep
    if target != home and not target.startswith(under) \
            and target not in _worktree_paths(str(project)):
        return False
    rest = matched.group(2).strip()
    rest = _TRAILING_FILTER.sub("", rest, count=1)
    if rest.endswith(" 2>&1"):
        rest = rest[:-5].rstrip()
    if _SEGMENTS.search(rest):
        return False  # no `;`, no `||`, no second call
    return rest in commands


def _named_git(command: str, project, commands, git_verbs) -> bool:
    """The git sentence's form: `git -C <path> <verb> ...`, the whole
    command, one verb a call, the verb a key of the table."""
    words = str(command).strip().split()
    if len(words) < 4 or words[0] != "git" or words[1] != "-C":
        return False
    if _SEGMENTS.search(str(command).strip()):
        return False
    return words[3] in git_verbs


def _named_vsdd(command: str, project, commands, git_verbs) -> bool:
    """The plugin's own tool as the whole command: `vsdd -C <project dir>`
    ...` (and the launcher's path that ends in bin/vsdd)."""
    words = str(command).strip().split()
    if len(words) < 4:
        return False
    if not (words[0] == "vsdd" or words[0].endswith("/bin/vsdd")):
        return False
    if words[1] != "-C" or _SEGMENTS.search(str(command).strip()):
        return False
    try:
        return os.path.normpath(words[2]) == os.path.normpath(str(project))
    except ValueError:
        return False


#: ORCH-441: the forms the methods' own sentences name as approved, each with
#: its reader, in the order the sentences carry them: the command sentence,
#: the git sentence, and the plugin's own tool. A refusal of one of these
#: forms fails `prompts_wave` at any ceiling; emptying the list removes that
#: second limit.
METHOD_NAMED = (
    ("cd <worktree> && <the command as the configuration prints it>", _named_command),
    ("git -C <worktree> <verb>", _named_git),
    ("vsdd -C <project dir> ...", _named_vsdd),
)


def _bash_class(command: str, project, commands, git_verbs) -> tuple:
    """`(class, method_named)` of a refused Bash command, by the first
    class its shape meets of the rehearsal's reading; `method_named` reads
    the closed list METHOD_NAMED (r2 ORCH-441)."""
    text = str(command).strip()
    named = any(predicate(text, project, commands, git_verbs)
                for _form, predicate in METHOD_NAMED)
    programs = _programs(text)
    git_calls = sum(1 for segment in _SEGMENTS.split(text)
                    if segment.strip().split() and segment.strip().split()[0] == "git")
    if git_calls:
        if "cd" in programs or git_calls > 1:
            return CLASS_GIT_SHAPE, named
        verb = _first_git_verb(text)
        if verb and verb not in git_verbs:
            return CLASS_GIT_VERB, named
    if not named:
        for word in commands:
            if re.search(rf"(?<![\w-]){re.escape(word)}(?![\w-])", text):
                return CLASS_MORE_AROUND, named
    first = next((program for program in programs if program != "cd"), "")
    if first in _FILE_MOVES:
        return CLASS_FILE_MOVE, named
    if first in _INTERPRETERS:
        return CLASS_INTERPRETER, named
    if first in _READ_PROGRAMS:
        return CLASS_READ, named
    return CLASS_OTHER, named


def _class_rows(refusals: list, project, commands, git_verbs) -> list:
    """The `by_class` rows of the counted refusals: one
    `{class, method_named, agent, tool, form, count}` per class, agent,
    tool and form."""
    tally: dict = {}
    for record in refusals:
        tool = str(record.get("tool", "?"))
        command = record.get("command")
        if tool == "Bash" and isinstance(command, str) and command.strip():
            klass, named = _bash_class(command, project, commands, git_verbs)
            verb = _first_git_verb(command)
            first = next((program for program in _programs(command)
                          if program != "cd"), "")
            form = f"git {verb}" if verb else first
        else:
            klass, named = CLASS_TOOL, False
            form = "{} ({})".format(tool, record.get("code") or "the platform's permission")
        key = (klass, named, str(record.get("role", "unknown")), tool, form)
        entry = tally.setdefault(key, {"class": klass, "method_named": named,
                                       "agent": key[2], "tool": tool,
                                       "form": form, "count": 0})
        entry["count"] += 1
    return [tally[key] for key in sorted(tally)]


def _session_refusals(evidence, events, session) -> list:
    """Best effort for a leg resumed by hand: the counted refusals of one
    session, without the strictness the figure's error paths hold."""
    refusals: list = []
    seen: set = set()
    for attempt in evidence.attempts:
        if attempt.session_id != session:
            continue
        roles = {}
        for record in attempt.records:
            for entry in record.get("workflowProgress") or []:
                if entry.get("agentId"):
                    roles[str(entry["agentId"])] = str(entry.get("agentType", "unknown"))
        refusals.extend(_denial_records(attempt))
        for agent_id in attempt.transcripts:
            workflows = {str(line.get("workflow", "")) for line in events
                         if line.get("type") == "step.recorded"
                         and str(line.get("agent_id", "")) == agent_id}
            if workflows and not workflows & {"wave", "story"}:
                continue
            for record in _refusal_records(attempt):
                if record["agent"] != agent_id:
                    continue
                key = (record["agent"], record["tool_use_id"])
                if key in seen:
                    continue
                seen.add(key)
                refusals.append({**record, "role": roles.get(agent_id, "unknown")})
    return refusals


def _prompts_figure(evidence, record) -> dict:
    """D5: the prompt count of the one session that launched `wave`, over
    its attempts' denials and the refused step calls of the wave's and the
    story's agents (item 52), each counted once by agent id and
    `tool_use_id`. Other steps' refusals are the figure `prompts.other`.
    Every counted refusal is classified (ORCH-441): `by_class` holds one
    `{class, method_named, agent, tool, form, count}` row per class of the
    rehearsal's reading; where more than one session launched `wave`, the
    rows come per session under `by_class`."""
    events = _events(evidence.project)
    launchers = {str(line.get("session_id", "")) for line in events
                 if line.get("type") == "workflow.launched"
                 and str(line.get("workflow", "")) == "wave"}
    if len(launchers) != 1 or not next(iter(launchers), ""):
        commands = _project_commands(evidence.project)
        git_verbs = _git_verbs()
        return {"error": f"{len(launchers)} session(s) launched wave",
                "by_class": {session: _class_rows(
                    _session_refusals(evidence, events, session),
                    evidence.project, commands, git_verbs)
                             for session in sorted(launchers)}}
    session = next(iter(launchers))
    if _scope_of(evidence.project) != "extended":
        return {"error": f"the project's scope is {_scope_of(evidence.project)!r}"}
    turns = [turn for turn in _turns(record)
             if str(turn.get("session_id", "")) == session
             and turn.get("attempt") is not None]
    if any(str(turn.get("tools", "")) for turn in turns):
        return {"error": "the drive session was started with --allowedTools"}
    attempts = [attempt for attempt in evidence.attempts
                if attempt.session_id == session]
    if not attempts:
        return {"error": "no attempt of the drive session"}
    denials = 0
    for attempt in attempts:
        result = attempt.result or {}
        if "permission_denials" not in result:
            return {"error": "no permission_denials list"}
        denials += len(result.get("permission_denials") or [])
    counted: dict = {}
    other: set = set()
    roles: dict = {}
    for attempt in attempts:
        for record in attempt.records:
            for entry in record.get("workflowProgress") or []:
                if entry.get("agentId"):
                    roles.setdefault(str(entry["agentId"]),
                                     str(entry.get("agentType", "unknown")))
        agents = set(attempt.transcripts)
        for entry in _progress_agents(attempt):
            if entry not in agents:
                return {"error": f"agent {entry} holds no transcript"}
        for agent_id in attempt.transcripts:
            workflows = {str(line.get("workflow", "")) for line in events
                         if line.get("type") == "step.recorded"
                         and str(line.get("agent_id", "")) == agent_id}
            for record in _refusal_records(attempt):
                if record["agent"] != agent_id:
                    continue
                pair = (record["agent"], record["tool_use_id"])
                if not workflows or workflows & {"wave", "story"}:
                    counted.setdefault(pair, record)
                else:
                    other.add(pair)
    # one identity a refusal (session, agent, call, ORCH-495): the rows are
    # built from the counted records themselves, so the rows' sum equals the
    # count however many turns of the session the attempts re-cover -- each
    # attempt folder holds the session's subagent transcripts whole
    refusals = []
    for attempt in attempts:
        refusals.extend(_denial_records(attempt))
    for record in counted.values():
        refusals.append({**record,
                         "role": roles.get(record["agent"], "unknown")})
    commands = _project_commands(evidence.project)
    return {"count": denials + len(counted), "other": len(other),
            "by_class": _class_rows(refusals, evidence.project, commands,
                                    _git_verbs())}


def _progress_agents(attempt) -> list:
    ids = []
    for record in attempt.records:
        for entry in record.get("workflowProgress") or []:
            agent = entry.get("agentId")
            if agent:
                ids.append(str(agent))
    return ids


def _check_prompts_wave(evidence, limits=None):
    """D5's count against the ceiling the command is given, reported by
    class (ORCH-441); a refusal of a command a method names fails at any
    ceiling."""
    record = _record(evidence)
    figure = _prompts_figure(evidence, record)
    if "error" in figure:
        return _not_measurable("prompts_wave", "low touch", figure["error"])
    count = int(figure["count"])
    named = [row for row in figure["by_class"] if row["method_named"]]
    if named:
        forms = ", ".join(dict.fromkeys(row["form"] for row in named))
        total = sum(row["count"] for row in named)
        return PB.Result("prompts_wave", "low touch", False,
                         f"{total} refusal(s) of a command a method names ({forms}): "
                         "the approval rule must read what the methods name")
    given = limits if limits is not None else _DEFAULT_LIMITS
    limit = given.get("max_prompts", 0)
    # one sentence per CLASS, the rows summed (r2 ORCH-441)
    counted: dict = {}
    for row in figure["by_class"]:
        counted[row["class"]] = counted.get(row["class"], 0) + int(row["count"])
    order = [klass for klass in CLASS_ORDER if klass in counted]
    classes = ", ".join(f"{klass} {counted[klass]}" for klass in order)
    if count > int(limit):
        return PB.Result("prompts_wave", "low touch", False,
                         f"{count} prompt(s) above the ceiling of {limit} given "
                         f"(the aim is 0); by class: {classes}")
    if count == 0:
        return PB.Result("prompts_wave", "low touch", True,
                         "0 prompts in the wave session")
    return PB.Result("prompts_wave", "low touch", True,
                     f"{count} prompt(s) in the wave session, none of a command "
                     f"a method names; by class: {classes}")


def _perimeters() -> tuple:
    """D6's three rows, read from the one home of the perimeter table."""
    from vsdd.state import verdicts as VD

    return tuple(VD.PERIMETERS[name] for name in PERIMETER_NAMES)


def _findings_of(kept: Path) -> tuple:
    """The review records of the three perimeters under ``kept/runs/``, as
    `(perimeter name, [(record, findings)])`; a finding is a `done` step
    record with a `pass`, its workflow and method a row's of the perimeter
    table."""
    found = []
    for row in _perimeters():
        records = []
        for path in sorted(kept.glob("**/steps/*/*/*.json")):
            try:
                rec = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                return "", f"{path}: a step record that is no JSON: {exc}"
            if not isinstance(rec, dict):
                return "", f"{path}: a step record that is no object"
            step_top = rec.get("step") or {}
            if rec.get("status") != "done" or not step_top.get("pass"):
                continue
            step = rec.get("step") or {}
            if step.get("workflow") in row.workflows and step.get("method") in row.methods:
                records.append((rec, rec.get("data", {}).get("findings") or []))
        if not records:
            return "", f"no review record of {row.name}"
        found.append((row.name, records))
    return found, ""


def _escape_rate(kept: Path) -> tuple:
    """The rate of D6: escaped findings over all, None with no finding."""
    found, error = _findings_of(kept)
    if error:
        return None, error
    firsts: dict = {}
    for name, rows in found:
        for _rec, findings in rows:
            for finding in findings:
                if not isinstance(finding, dict):
                    continue
                key = str(finding.get("key", ""))
                if key and key not in firsts:
                    firsts[key] = (name, str(finding.get("scope", "")))
    escaped = 0
    counted = 0
    for key, (name, scope) in firsts.items():
        if scope == "spec":
            continue
        counted += 1
        if (name == "wave" and scope == "unit") or (
                name == "release" and scope in ("unit", "integration")):
            escaped += 1
    if not counted:
        return None, ""
    return escaped / counted, ""


def _check_escape_rate(evidence, limits=None):
    kept = evidence.run_dir / "kept" / "runs"
    if not kept.is_dir():
        return _not_measurable("escape_rate", "enforceable", "no kept/runs/")
    rate, error = _escape_rate(kept)
    if error:
        return _not_measurable("escape_rate", "enforceable", error)
    given = limits if limits is not None else _DEFAULT_LIMITS
    limit = given.get("max_escape")
    shown = "no finding" if rate is None else f"{rate:.3f}"
    if limit is not None and rate is not None and rate > float(limit):
        return PB.Result("escape_rate", "enforceable", False,
                         f"the escape rate {shown} is above {limit}: findings first "
                         "caught at a later perimeter (D9's cure, A4)")
    return PB.Result("escape_rate", "enforceable", True,
                     f"the escape rate is {shown}")


def _agent_starts(evidence) -> dict:
    """D7, item 22, per wave of the plan closure: a wave's starts are the
    distinct agents of its own `step.recorded` lines -- the wave script
    gives them the wave id as subject -- together with the agents of its
    stories' lines; `per_story` splits the story's agents. A figure not
    taken is {"error": text}."""
    from vsdd.state import cycles as CY
    from vsdd.state.store import StoreError

    lines = [line for line in _events(evidence.project)
             if line.get("type") == "step.recorded"]
    product = _product_cycle(evidence.project)
    if not isinstance(product, dict):
        return {"error": product}
    try:
        closure = CY.closure_read(evidence.project, str(product.get("id", "")), "plan")
    except StoreError as exc:
        return {"error": str(exc)}
    waves = (closure or {}).get("waves") if isinstance(closure, dict) else None
    if not waves:
        return {"error": "no plan closure"}
    figure: dict = {}
    for wave, stories in waves.items():
        wave_id = str(wave)
        story_ids = [str(story) for story in (stories or [])]
        wave_agents = {str(line.get("agent_id", "")) for line in lines
                       if str(line.get("workflow", "")) == "wave"
                       and str(line.get("subject", "")) == wave_id
                       and line.get("agent_id")}
        per_story = {}
        for story in story_ids:
            per_story[story] = {str(line.get("agent_id", "")) for line in lines
                                if str(line.get("workflow", "")) == "story"
                                and str(line.get("subject", "")) == story
                                and line.get("agent_id")}
        started = wave_agents | set().union(*per_story.values()) if per_story \
            else wave_agents
        figure[wave_id] = {"starts": len(started), "stories": len(story_ids),
                           "per_story": {story: len(agents)
                                         for story, agents in per_story.items()}}
    return figure


def _check_agent_starts(evidence):
    figure = _agent_starts(evidence)
    if "error" in figure:
        return PB.Result("agent_starts", "lean", False,
                         f"not measurable: {figure['error']}", counted=False)
    total = sum(wave["starts"] for wave in figure.values())
    stories = sum(wave["stories"] for wave in figure.values())
    shown = "; ".join(f"{wave}: {wave_figure['starts']} start(s) over "
                      f"{wave_figure['stories']} story/stories"
                      for wave, wave_figure in figure.items())
    return PB.Result("agent_starts", "lean", True,
                     f"{total} agent start(s) and {stories} story/stories: {shown}",
                     counted=False)


def _hooks_figure(evidence) -> dict:
    """The deadlines the machine caused (the ruling on the hooks check): the
    `rule.timeout` lines whose cause is `load` (ORCH-168), each as
    `{rule, event, ms}`, and their count."""
    loads = [line for line in _events(evidence.project)
             if str(line.get("type", "")) == "rule.timeout"
             and str(line.get("cause", "")) == "load"]
    return {"load_deadlines": [{"rule": line.get("rule", ""),
                                "event": line.get("event", ""),
                                "ms": line.get("ms", "")} for line in loads],
            "count": len(loads)}


def figures(evidence) -> dict:
    """The figures of platform items 7, 21 and 22 and the run's cost; never
    raises -- each figure is taken in its own guard, and a figure not taken
    is {"error": text}. The cost is the record's `totals.cost_usd`
    (ORCH-189: what the turns spent), read from `RC.read` alone."""
    report: dict = {}
    for key in FIGURES:
        report[key] = {"error": "no record"}
    try:
        record = _record(evidence)
    except Exception as exc:
        for key in FIGURES:
            report[key] = {"error": repr(exc)}
        return report
    try:
        report["prompts"] = _prompts_figure(evidence, record)
    except Exception as exc:
        report["prompts"] = {"error": repr(exc)}
    try:
        totals = record.get("totals")
        if not isinstance(totals, dict):
            report["cost_usd"] = {"error": "the record's totals are no object"}
        else:
            report["cost_usd"] = _number(totals.get("cost_usd"))
    except Exception as exc:
        report["cost_usd"] = {"error": repr(exc)}
    try:
        kept = Path(evidence.run_dir) / "kept" / "runs"
        if not kept.is_dir():
            report["escape"] = {"error": "no kept/runs/"}
        else:
            rate, error = _escape_rate(kept)
            report["escape"] = {"error": error} if error else rate
    except Exception as exc:
        report["escape"] = {"error": repr(exc)}
    try:
        report["agent_starts"] = _agent_starts(evidence)
    except Exception as exc:
        report["agent_starts"] = {"error": repr(exc)}
    try:
        report["hooks"] = _hooks_figure(evidence)
    except Exception as exc:
        report["hooks"] = {"error": repr(exc)}
    return report


# --------------------------------------------------------------------------
# The command.


def _row(result) -> dict:
    return {"name": result.name, "group": result.group, "ok": bool(result.ok),
            "text": result.text, "counted": bool(result.counted)}


def _report(*, proof: str = "", ok: bool = False, failed: list = None,
            commit: str = "", tier: str = "", limits: dict = None,
            sessions: list = None, checks: list = None, figures_: dict = None,
            not_shown: list = None) -> dict:
    """The one builder of the report's object (3.1); `not_shown` carries
    what E3 does not show for a product with nothing to start (ORCH-446)."""
    return {
        "proof": proof, "ok": bool(ok), "failed": list(failed or []),
        "commit": commit, "tier": tier, "limits": dict(limits or {}),
        "sessions": list(sessions or []), "checks": list(checks or []),
        "figures": dict(figures_ or {}), "not_shown": list(not_shown or []),
    }


def _not_shown(project) -> list:
    """What E3 does not show (ORCH-446): the proof's product is a library
    with nothing to start, so 1.0 shows neither demo evidence nor an
    evaluated hidden scenario. Empty when the project's configuration holds
    a `[commands] run`; one sentence when the configuration does not read;
    the key never raises and never fails a check."""
    from vsdd.config import load as _load_config

    try:
        commands = (_load_config(project / ".factory" / "factory.toml").data
                    .get("commands") or {})
    except Exception as exc:  # the key never raises (r2 ORCH-446): the
        # loader's own readers let UnicodeDecodeError and RecursionError
        # through, and _not_shown runs outside judge's one guard
        return [f"the project's configuration does not read: {exc!r}"]
    if commands.get("run"):
        return []
    return ["no demo evidence: the product has nothing to start",
            "no holdout evaluation at a wave's gate or at verify: a product "
            "with nothing to start has no evaluated hidden scenario in 1.0"]


def _bare_report(run_dir: Path, reason: str, limits: dict) -> dict:
    failed = PB.Result("record", "", False, reason)
    return _report(
        failed=["record"],
        limits=limits,
        checks=[_row(failed)],
        figures_={key: {"error": reason} for key in FIGURES},
    )


def _unreadable(value, kind) -> bool:
    """ORCH-768: whether a driver value of run.json stands and is no finite
    number of its kind (`kind` is int or float; a float field reads a whole
    number, for the driver writes seconds and cost as floats and the caps
    and counters as integers); a value that is absent reads. Here `None` is
    only the absence: that a key other than an attempt's `exit_code` stands
    with the JSON null is the caller's refusal (`_null_stands`), for only
    `exit_code` may be null."""
    if value is None:
        return False
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return True
    if kind is int:
        return not isinstance(value, int)
    try:
        return not math.isfinite(value)
    except (TypeError, OverflowError, ValueError):
        return True


def _null_stands(holder, key) -> bool:
    """ORCH-768: whether `key` stands in `holder` with the JSON null, which
    is a value and not an absence; the callers refuse a null that stands in
    run.json's `agent_budget` or `attempts` (r9) or in an attempt's `n`,
    `seconds` or `cost_usd`, and only an attempt's `exit_code` may hold
    one."""
    return key in holder and holder[key] is None


def _entry_fault(attempt) -> str:
    """ORCH-768: why one entry of run.json's attempts is not the driver's, or
    `""` when every value it lays is of its kind: `n` and `exit_code`
    integers (`exit_code` null among them, the killed attempt's), `seconds`
    and `cost_usd` finite numbers; a null any of the other three stands with
    is refused, for only `exit_code` may be null."""
    for key, kind in (
        ("n", int),
        ("exit_code", int),
        ("seconds", float),
        ("cost_usd", float),
    ):
        no_value = (_unreadable(attempt.get(key), kind)
                    or key != "exit_code" and _null_stands(attempt, key))
        if no_value:
            return (f"run.json's attempts hold an entry whose {key} is no "
                    f"{'integer' if kind is int else 'number'}")
    return ""


def _unusable(run_dir: Path) -> str:
    """Why the directory is not the record of a greenfield run, or `None`.
    ORCH-768: the judge reads the driver's own values of run.json itself,
    before the probe is asked -- a record the probe would rather take with
    defaults is refused here, for a judge never passes what it cannot
    read."""
    run_json = run_dir / "run.json"
    if not run_json.is_file():
        return "run.json is absent"
    try:
        run_record = json.loads(run_json.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "run.json holds no object"
    if not isinstance(run_record, dict):
        return "run.json holds no object"
    attempts = run_record.get("attempts")
    if attempts is not None and not isinstance(attempts, list):
        return "run.json's attempts are no list"
    if _null_stands(run_record, "attempts"):
        return "run.json's attempts are no list"
    if _null_stands(run_record, "agent_budget"):
        return "run.json's agent_budget is no integer"
    if _unreadable(run_record.get("agent_budget"), int):
        return "run.json's agent_budget is no integer"
    for attempt in attempts or []:
        if not isinstance(attempt, dict):
            return "run.json's attempts hold an entry that is no object"
        fault = _entry_fault(attempt)
        if fault:
            return fault
    try:
        record = RC.read(run_dir)
    except OSError:
        return "proof.json is absent"
    except ValueError as exc:
        return str(exc)
    if str(record.get("proof", "")) != PROOF:
        return f"the record names proof {record.get('proof', '')!r}"
    turns = record.get("turns")
    if turns is not None and not isinstance(turns, list):
        return "the record's turns are no list"
    if not any(isinstance(turn, dict) and turn.get("attempt") is not None
               for turn in turns or []) and not any(run_dir.glob("attempt-*")):
        return "the record holds no attempt"
    return None


def _session_refusal(attempt_n: int, rel: str, kind: str) -> str:
    """The bare report's reason where a session folder the read-only
    collection read where it lies holds an entry the sealed judge's copy
    refused to make (ORCH-1715): the entry once, by its name relative to
    its session folder, said through ::_spoken (a word the run wrote), the
    attempt's number, and one word for the fault of (a) to (e): `special`
    an entry that is neither a plain file nor a folder, `absent` a link
    that leads nowhere, `unreadable` a file that cannot be opened for
    reading, `unlistable` a folder that cannot be listed, and
    `linked-folder` a link to a folder -- the copy read through it, the
    read-only collection does not enter it."""
    return (f"the run's attempts do not read: attempt {attempt_n} "
            f"session folder {kind} '{_spoken(rel)}'")


def _session_entry_refusal(folder: Path, rel: str,
                           attempt_n: int) -> str | None:
    """One walk of one folder of a session folder (ORCH-1715), in sorted
    order, each folder entered once, no link followed beyond one step,
    nothing opened for writing and no record read a second time: an entry
    is judged by lstat, one stat of a link's target, `os.access` and the
    listing itself, and the walk stops at the first entry it refuses. A
    folder that can be listed but not searched refuses the run by its own
    name, relative to its session folder -- the walk's one sentence, never
    the guard's repr of the error the search's refusal raises. The fault
    of a link is the fault of what it leads to, one step: to a plain
    file the judge can open it passes, as the copy read it; to a folder it
    is `linked-folder`; to anything else `special`; nowhere, or round in
    a ring of links, `absent`."""
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return _session_refusal(attempt_n, rel, "unlistable")
    for name in names:
        path = folder / name
        rel_entry = name if rel == "." else f"{rel}/{name}"
        try:
            info = os.lstat(path)
        except OSError:
            return _session_refusal(attempt_n, rel, "unlistable")
        kind_info = info
        if stat.S_ISLNK(info.st_mode):
            try:
                kind_info = os.stat(path)
            except OSError:
                return _session_refusal(attempt_n, rel_entry, "absent")
            if stat.S_ISDIR(kind_info.st_mode):
                return _session_refusal(attempt_n, rel_entry, "linked-folder")
        if stat.S_ISDIR(kind_info.st_mode):
            fault = _session_entry_refusal(path, rel_entry, attempt_n)
            if fault is not None:
                return fault
        elif not stat.S_ISREG(kind_info.st_mode):
            return _session_refusal(attempt_n, rel_entry, "special")
        elif not os.access(path, os.R_OK):
            return _session_refusal(attempt_n, rel_entry, "unreadable")
    return None


def _unreadable_session(evidence) -> str | None:
    """Why the judging refuses a run whose own records the read-only
    collection cannot fully read (ORCH-1715): for every attempt the
    collection read where it lies (its `platform_dir` is a session folder),
    every session folder its id names -- the probe's own readers over the
    home the attempt recorded -- is walked once, and the first refusal is
    answered as the copy's failure was: the bare report. A session folder
    that is itself a link reads as the collection read it."""
    for attempt in evidence.attempts:
        if getattr(attempt, "platform_dir", None) is None:
            continue
        home = PB._claude_home(evidence.run_dir, attempt.directory)
        for folder in PB._session_folders(home, attempt.session_id):
            fault = _session_entry_refusal(folder, ".", attempt.n)
            if fault is not None:
                return fault
    return None


def _attempt_roots(run_dir: Path, attempt_dir: Path) -> list:
    """The folders of one attempt whose entries the read-only collection
    reads as its platform files (ORCH-1889): the attempt's own platform
    folder where it stands, else every session folder the attempt's id
    names under the home its command.json recorded -- the walk's own
    rulers, asked the way :func:`_unreadable_session` asks them."""
    platform = attempt_dir / "platform"
    if platform.exists():
        return [platform]
    home = PB._claude_home(run_dir, attempt_dir)
    if home is None:
        return []
    recorded = PB._json_quiet(attempt_dir / "result.json")
    session_id = PB._session_id_of(
        attempt_dir, recorded if isinstance(recorded, dict) else None)
    return PB._session_folders(home, session_id)


def _guarded_reason(run_dir: Path, exc: Exception) -> str:
    """The one guard's reason where the collection itself refuses
    (ORCH-1889): an OSError whose own file name lies in a session folder
    of one of the run's attempts -- or in the attempt's own platform
    folder the collection read instead -- is said as the walk says one of
    its own, by :func:`_session_entry_refusal` over that folder: the
    attempt, the fault and the entry relative to its session folder,
    through ::_spoken. The error's file name only chooses the folder
    walked and the attempt that owns it; it names no entry beyond them.
    An error whose file name lies elsewhere, or names no file at all, and
    a folder whose walk refuses nothing, keep the repr the guard has
    always answered."""
    fallback = f"the run's attempts do not read: {exc!r}"
    try:
        if not isinstance(exc, OSError):
            return fallback
        name = getattr(exc, "filename", None)
        if not name:
            return fallback
        error = Path(os.path.abspath(name))
        for attempt_dir in PB._attempt_dirs(run_dir):
            for root in _attempt_roots(run_dir, attempt_dir):
                try:
                    error.relative_to(Path(os.path.abspath(root)))
                except ValueError:
                    continue
                fault = _session_entry_refusal(
                    Path(root), ".", PB._n_of(attempt_dir))
                if fault is not None:
                    return fault
        return fallback
    except Exception:  # the judge never raises, whatever the tree holds
        return fallback


def judge(run_dir, *, max_prompts: int = 0, max_escape=None) -> dict:
    """The report of 3.1 over the run directory; never raises. The
    collection is read-only (ORCH-1548): the judging writes nothing into
    the run directory but this module's report, and the docstring's
    one-write sentence holds."""
    run_dir = Path(run_dir)
    limits = {"max_prompts": max_prompts, "max_escape": max_escape}
    try:
        reason = _unusable(run_dir)
        if reason is not None:
            return _bare_report(run_dir, reason, limits)
        record = RC.read(run_dir)
        # read-only (ORCH-1548, widen-proof-green-r2-C1-3): the judging
        # writes nothing into the run directory but the report below, as
        # the brownfield judge's collection does not
        evidence = PB.collect(run_dir, copy=False)
        # ORCH-1715: behind the read-only call and inside this one guard,
        # the session folders the collection read where they lie are walked
        # as the sealed judge's copy walked them, and the first entry it
        # would have refused is refused to the same bare report
        fault = _unreadable_session(evidence)
        if fault is not None:
            return _bare_report(run_dir, fault, limits)
    except Exception as exc:  # one guard over the whole read (WR-proof-green-2)
        return _bare_report(run_dir, _guarded_reason(run_dir, exc), limits)
    results = PB.run_checks(evidence, _bound(limits))
    failed = [result.name for result in results if result.counted and not result.ok]
    sessions = [_report_session(turn) for turn in _session_turns(record)]
    return _report(
        proof=str(record.get("proof", "")),
        ok=not failed,
        failed=failed,
        commit=str(record.get("commit", "")),
        tier=str(record.get("tier", "")),
        limits=limits,
        sessions=sessions,
        checks=[_row(result) for result in results],
        figures_=figures(evidence),
        not_shown=_not_shown(evidence.project),
    )


def _report_session(turn: dict) -> dict:
    """One row of the report's `sessions` (3.1); the numbers never raise."""
    return {
        "n": turn.get("n"), "typed": turn.get("prompt", ""),
        "session_id": turn.get("session_id", ""),
        "exit_code": turn.get("exit_code"),
        "cost_usd": _number(turn.get("cost_usd")),
        "agent_starts": _count(turn.get("agent_starts")),
    }


def _bound(limits: dict) -> tuple:
    """The checks of 3.3 with the limits the command was given bound into
    the two checks that judge them."""
    out = []
    for check in CHECKS:
        if check.name == "prompts_wave":
            out.append(Check(check.name,
                             functools.partial(_check_prompts_wave, limits=limits)))
        elif check.name == "escape_rate":
            out.append(Check(check.name,
                             functools.partial(_check_escape_rate, limits=limits)))
        else:
            out.append(check)
    return tuple(out)


def _write(run_dir: Path, report: dict) -> None:
    """5.2: one write, through a temporary name this writer alone holds and
    `os.replace` (two concurrent judges share no temporary file)."""
    target = run_dir / REPORT
    tmp = run_dir / f"{REPORT}.{os.getpid()}.{threading.get_ident()}.tmp"
    tmp.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, target)


def _int_limit(word: str) -> int:
    try:
        value = int(word)
    except (TypeError, ValueError):
        raise argparse.ArgumentTypeError(f"{word!r} is not an int")
    if value < 0:
        raise argparse.ArgumentTypeError(
            f"--max-prompts must be an int of at least 0, not {word!r}")
    return value


def _escape_limit(word: str) -> float:
    try:
        value = float(word)
    except (TypeError, ValueError):
        raise argparse.ArgumentTypeError(f"{word!r} is not a number")
    if not math.isfinite(value) or not 0 <= value <= 1:
        raise argparse.ArgumentTypeError(
            f"--max-escape must be a finite number between 0 and 1, not {word!r}")
    return value


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="green_checks",
        description="Judge the run directory the greenfield driver left (E3).")
    parser.add_argument("run_dir", help="the run directory the driver printed")
    parser.add_argument("--max-prompts", type=_int_limit, default=0,
                        help="the ceiling of the wave session's prompt count "
                             "(default 0); the count is E3's measure, reported by class")
    parser.add_argument("--max-escape", type=_escape_limit, default=None,
                        help="the limit of the escape rate (none: recorded only)")
    parser.add_argument("--json", action="store_true",
                        help="print only the report object on the standard output")
    args = parser.parse_args(argv)  # a usage error exits 2 by itself
    run_dir = Path(args.run_dir)
    report = judge(run_dir, max_prompts=args.max_prompts, max_escape=args.max_escape)
    checks = report["checks"]
    if len(checks) == 1 and checks[0]["name"] == "record" and not checks[0]["ok"]:
        print(M1.format(path=run_dir, reason=checks[0]["text"]), file=sys.stderr)
        return 2
    _write(run_dir, report)
    if args.json:
        # only the object: the whole output parses as JSON (3.1)
        print(json.dumps(report, indent=2))
        return 0 if report["ok"] else 1
    if not report["ok"]:
        print(f"green_checks: failed: {', '.join(report['failed'])}; {REPORT} written")
        code = 1
    else:
        print(f"green_checks: every counted check passed; {REPORT} written")
        code = 0
    for row in checks:
        mark = "ok  " if row["ok"] else "FAIL"
        print(f"  {mark} {row['name']}: {row['text']}")
    for sentence in report["not_shown"]:
        print(f"  not shown: {sentence}")
    return code


#: The checks of 3.3, in its order. `agent_starts` alone is not counted.
CHECKS = (
    Check("record", _check_record),
    Check("driver_ok", _check_driver_ok),
    Check("hooks_healthy", _check_hooks_healthy),
    Check("caps", _check_caps),
    Check("sessions", _check_sessions),
    Check("three_decisions", _check_three_decisions),
    Check("config_by_code", _check_config_by_code),
    Check("scaffold_alone", _check_scaffold_alone),
    Check("driver_resumed", _check_driver_resumed),
    Check("route_done", _check_route_done),
    Check("feature_delta", _check_feature_delta),
    Check("feature_effect", _check_feature_effect),
    Check("prompts_wave", _check_prompts_wave),
    Check("escape_rate", _check_escape_rate),
    Check("agent_starts", _check_agent_starts),
)

#: The limits of a check called without the command's (3.1: the defaults).
_DEFAULT_LIMITS = {"max_prompts": 0, "max_escape": None}

if __name__ == "__main__":
    sys.exit(main())
