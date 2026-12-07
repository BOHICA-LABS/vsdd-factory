"""The spike-bounds rule ([[rule:spike-bounds]]; plan
``rewrite/plans/widen/wave-2/spike-bounds.md``).

A spike runner works only with an open ledger entry, inside its time box,
starts no agent and does not finish unrecorded. The store of who dispatched it
is :mod:`vsdd.hooks.admissions`; containment is `own-worktree`
(:mod:`vsdd.hooks.paths`) and read-walls under the asker's walls.

Fail closed, locked. One lookup per call in ``_TABLE`` ``(state, kind)``;
events are constants of this module and are written through ``ctx.log``.
"""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

from ..hooks.shell import first_reading

__all__ = [
    "EVENT_SPIKE_LABEL_UNREAD",
    "EVENT_SPIKE_START",
    "EVENT_SPIKE_STOP_UNRECORDED",
    "EVENT_SPIKE_TIMEOUT",
    "SELFTEST_CASES",
    "check",
    "read_label",
]

#: A spike runner was first seen (the time box starts; tables/event-types.toml).
EVENT_SPIKE_START = "spike.start"
#: A spike runner's time box ended — emitted once, at the first over-block.
EVENT_SPIKE_TIMEOUT = "spike.timeout"
#: A spike runner finished without a finding — the let-through second finish,
#: or the stop the rule could not measure.
EVENT_SPIKE_STOP_UNRECORDED = "spike.stop_unrecorded"
#: A spike step's label of a form the rule does not know — neither the step
#: form ``spike <n> <run>: <key>`` nor the named form ``spike open|close
#: <name>`` (tables/event-types.toml). Emitted once, at the first guarded
#: call that reads it, so a drift between the label's writer and its reader
#: is loud on the event log and named by a problem row of ``vsdd status``
#: (state/status_spike_labels) instead of passing in silence.
EVENT_SPIKE_LABEL_UNREAD = "spike.label_unread"

#: The step form of the shipped label (``rewrite/spec/topics/prelude-run-spike.md``):
#: ``spike <n> <run>: <step key or the question's first 48 characters>``.
#: The run and the step key are the admission's facts (ORCH-54's ruling);
#: the question label names no key and records none.
_STEP_LABEL = re.compile(r"^spike (\d+) (\S+): (.+)$")

#: The named form of the shipped label: a person's named spike opened or
#: closed by its name. It carries neither a run nor a step key.
_NAMED_LABEL = re.compile(r"^spike (?:open|close) (\S+)$")

_METHOD_DIRS = ("methods", "templates")

#: The selftest case (3.6): a spike runner's first ``ls`` with no open entry.
#: It holds only with this unit's read-walls change: the spike row is judged
#: by its row alone, so nothing blocks the ``ls`` before this rule does.
SELFTEST_CASES: tuple[dict, ...] = (
    {
        "code": "no_open_entry",
        "payload": {
            "hook_event_name": "PreToolUse",
            "tool_name": "Bash",
            "tool_input": {"command": "ls"},
            "session_id": "selftest",
            "cwd": "{root}",
            "agent_type": "vsdd-factory:spike-runner",
            "agent_id": "a-selftest",
        },
        "files": {".factory/factory.toml": "schema = 1\n"},
    },
)


def _block(code: str, **facts: str) -> "Block":  # noqa: F821 - Block is a dataclass
    """The one builder (3.1): the code and its facts, ``reason`` and ``fix``."""
    from ..hooks.model import Block

    return Block(code, facts["reason"], facts["fix"])


def check(ctx, cfg):
    """The rule's one entry point: the first block of the call, or ``None``."""
    if ctx.event == "SubagentStop":
        return _stop(ctx)
    if ctx.event != "PreToolUse":
        return None
    walled = _walled_write(ctx)
    if walled is not None:
        return walled
    if ctx.row.spike:
        # a row fault here is the rule's crash: the core's mapping
        return _runner(ctx)  # a dispatch by the runner itself is nesting (D6)
    if ctx.tool in ("Agent", "Task"):
        return _dispatch(ctx)
    return None


# --- the walled worktree: the one call the read walls do not judge --------------


def _walled_write(ctx):
    """A write aimed at the kept worktree of a walled spike by a caller whose
    row denies ``holdout``: a file-writing tool's target or a ``Bash`` write
    target with a form the one class reading gives ``holdout`` outside the
    state directory. Reads are read-walls' (the class is the wall's own)."""
    from ..hooks import paths

    if ctx.project is None:
        return None
    if ctx.tool not in paths.FILE_TOOLS and ctx.tool != "Bash":
        return None
    if "holdout" not in (ctx.row.get("read_deny") or ()):
        return None
    targets = []
    if ctx.tool == "Bash":
        command = ctx.command
        if command is None:
            return None
        from ..hooks.writes import shell_command_targets, write_targets

        for segment in command.segments:
            targets.extend((path, None) for path in write_targets(segment) + shell_command_targets(segment))
    else:
        literal = ctx.target_literal
        if literal is None:
            return None
        field = {"NotebookEdit": "notebook_path"}.get(ctx.tool, "file_path")
        typed = ctx.tool_input.get(field)
        targets.append((literal, typed if isinstance(typed, str) and typed else None))
    for path, raw in targets:
        for form in paths.forms_of(path, ctx.project, where=ctx.cwd, raw=raw):
            if "holdout" not in form.classes or form.region == "state":
                continue
            spike = paths.walled_at(form.path, ctx.project, ctx.cwd)
            if not spike:
                return _block(
                    "ledger_unreadable",
                    reason="the spike ledger cannot be read, so every kept "
                    f"worktree is walled; {form.path} is in one.",
                    fix="Return blocked and report the fault.",
                )
            return _block(
                "walled_worktree",
                reason=f"{form.path} is in the kept worktree of walled spike "
                f"{spike}; {ctx.row.name} is denied holdout.",
                fix="This wall is locked. Work from the finding you were given, "
                "or return blocked and say what you need.",
            )
    return None


# --- the dispatch (D7; S2) ------------------------------------------------------


def _dispatch(ctx):
    """A dispatch of the spike row's agent records an admission; any other
    dispatch records nothing. A dispatch another rule already blocked records
    nothing — that only spares a write, whatever the row order."""
    from ..state.store import StoreBusy, StoreCorrupt, StoreRefused

    if ctx.project is None or not ctx.session_id:
        return None
    wanted = ctx.tool_input.get("subagent_type")
    if not isinstance(wanted, str) or not wanted:
        return None  # ru::dispatch_inputs: nothing recorded, kind other
    from ..hooks import policy

    row = policy.tables().row(wanted)
    if not row.spike:
        return None
    if ctx.blocked:
        return None
    try:
        from ..hooks import admissions

        # a dispatcher that is itself an agent carries its type; the main
        # session is empty (the store's main-session sentinel)
        admissions.spike_admit(ctx.project, ctx.session_id, ctx.agent_type)
    except (StoreBusy, StoreCorrupt, StoreRefused, OSError) as exc:
        return _store_block(ctx, exc)
    return None


# --- the runner's call -----------------------------------------------------------


def _runner(ctx):
    from ..state.store import StoreCorrupt, StoreRefused, StoreBusy, now as store_now

    if not ctx.agent_id or not ctx.session_id:
        return _block(
            "runner_unidentified",
            reason="this call carries no agent id or no session id.",
            fix="Return blocked and report the fault.",
        )
    if ctx.tool in ("Agent", "Task"):
        return _block(
            "no_nesting",
            reason="a spike cannot start a spike.",
            fix="Do the work yourself, or record what you have.",
        )
    try:
        entry = _entry(ctx)
    except StoreCorrupt as exc:
        return _block(
            "ledger_unreadable",
            reason=f"the spike ledger cannot be read: {exc}.",
            fix="Return blocked and report the fault.",
        )
    from ..hooks import admissions

    try:
        record, first = admissions.note_runner(
            ctx.project, session_id=ctx.session_id, agent_id=ctx.agent_id
        )
    except (StoreBusy, StoreCorrupt, StoreRefused, OSError) as exc:
        return _store_block(ctx, exc)
    if first:
        ctx.log(EVENT_SPIKE_START, "info", agent_id=ctx.agent_id, worktree=ctx.cwd)
        _note_step(ctx)  # the platform's step journal: no error, no block, ever
    over = False
    if entry is not None:
        minutes = entry.get("minutes")
        if not isinstance(minutes, int) or isinstance(minutes, bool) or minutes < 1:
            # 5.1: minutes that cannot be measured is the ledger's reading
            # failing (WR-spike-bounds-4)
            return _block(
                "ledger_unreadable",
                reason=f"the spike ledger cannot be read: the entry's time "
                f"box is {minutes!r} minutes; it cannot be measured.",
                fix="Return blocked and report the fault.",
            )
        over = admissions.time_over(record["first_seen"], minutes, store_now())
    state = "no_entry" if entry is None else ("over" if over else "open_entry")
    verdict = _TABLE.get((state, _call_kind(ctx)), "E" if entry is None else "T")
    if verdict == "E":
        return _no_open_entry()
    if verdict == "T":
        return _time_block(ctx, record, entry)
    if verdict == "F":
        return _finish(ctx, record, entry)
    if kind_of(ctx) == "open":
        return _step_mismatch(ctx, entry)
    return None


def _no_open_entry() -> "Block":  # noqa: F821
    return _block(
        "no_open_entry",
        reason="the spike ledger holds no open entry for this runner.",
        fix="Run your opening command, vsdd spike open as your prompt gives "
        "it, as one plain command; if it refused or returned an earlier "
        "finding, return that as your result.",
    )


def _time_block(ctx, record, entry) -> "Block":  # noqa: F821
    from ..hooks import admissions
    from ..state.store import StoreBusy, StoreCorrupt, StoreRefused, parse_time

    minutes = entry.get("minutes")
    ended = datetime.fromtimestamp(
        parse_time(record["first_seen"]) + int(minutes) * 60, tz=timezone.utc
    ).strftime("%Y-%m-%dT%H:%M:%SZ")
    if not record.get("timed_out"):
        try:
            record = admissions.mark_runner(
                ctx.project, session_id=ctx.session_id, agent_id=ctx.agent_id, timed_out=True
            )
        except (StoreBusy, StoreCorrupt, StoreRefused, OSError):
            record = dict(record, timed_out=True)  # the block stands without the note
        ctx.log(EVENT_SPIKE_TIMEOUT, "warn", agent_id=ctx.agent_id, worktree=ctx.cwd)
    named = bool(entry.get("name"))
    increment = " --increment" if named else ""
    return _block(
        "time_box_over",
        reason=f"time box over: record what you have ({minutes} minutes, "
        f"ended {ended}).",
        fix="Write the finding file in the temporary directory with the "
        "Write tool, then run vsdd spike record --id "
        f"{entry.get('id', '')} --json-file <that file>{increment}.",
    )


# --- the finish (D4) --------------------------------------------------------------


def _recorded(entry, agent_id: str) -> bool:
    """Whether the entry is recorded: a verdict, or a named entry whose line
    for this agent is one ``spike record --increment`` wrote — the line
    carries the mark, so it is newer than the agent's open or attach."""
    if entry.get("verdict"):
        return True
    if not entry.get("name"):
        return False
    sessions = entry.get("sessions")
    if not isinstance(sessions, list):
        return False
    return any(
        isinstance(line, dict)
        and line.get("agent") == agent_id
        and bool(line.get("increment"))
        for line in sessions
    )


def _finish(ctx, record, entry):
    """The result call's finish: the one finish of D4, shared with the
    stop."""
    return _finish_verdict(ctx, record, entry)


def _finish_verdict(ctx, record, entry):
    """The one finish of the result call and the stop (D4): refused once,
    then let through and logged. The note is written before the block, so a
    kill between them leaves the next finish passing (5.2)."""
    from ..hooks import admissions
    from ..state.store import StoreBusy, StoreCorrupt, StoreRefused

    if _recorded(entry, ctx.agent_id):
        return None
    stop_hook_active = bool(ctx.raw.get("stop_hook_active")) if isinstance(ctx.raw, dict) else False
    if record.get("finish_refused") or stop_hook_active:
        ctx.log(
            EVENT_SPIKE_STOP_UNRECORDED,
            "warn",
            agent_id=ctx.agent_id,
            worktree=ctx.cwd,
            ledger_id=entry.get("id", ""),
        )
        return None
    try:
        admissions.mark_runner(
            ctx.project, session_id=ctx.session_id, agent_id=ctx.agent_id, finish_refused=True
        )
    except (StoreBusy, StoreCorrupt, StoreRefused, OSError):
        pass  # the refusal stands without the note; the next finish is measured again
    record_cmd = (
        "vsdd spike record --increment --id {id} --json-file <file>"
        if entry.get("name")
        else "vsdd spike record --id {id} --json-file <file>"
    )
    return _block(
        "finish_unrecorded",
        reason=f"ledger entry {entry.get('id', '')} has no recorded finding.",
        fix="Run %s first; a "
        "second finish without it is let through and logged." % record_cmd.replace(
            "{id}", entry.get("id", "")
        ),
    )


# --- the stop ---------------------------------------------------------------------


def _stop(ctx):
    """At a stop any fault is the one broad ``except``: the stop passes and
    ``spike.stop_unrecorded`` names the error (5.1)."""
    try:
        return _stop_measured(ctx)
    except Exception as exc:  # the one broad except of the plan's 5.1
        try:
            ctx.log(
                EVENT_SPIKE_STOP_UNRECORDED,
                "warn",
                agent_id=ctx.agent_id,
                worktree=ctx.cwd,
                error=str(exc) or type(exc).__name__,
            )
        except Exception:
            pass  # the event log cannot take a stop down with it
        return None


def _stop_measured(ctx):
    from ..state.store import StoreBusy, StoreCorrupt, StoreRefused

    if ctx.project is None:
        return None
    if not ctx.row.spike:
        return None
    entry = _entry(ctx)
    if entry is None:
        return None
    if entry.get("asker") != "dispatch":
        return None  # a step's runner is held by its result call, not its stop
    from ..hooks import admissions

    try:
        record, _first = admissions.note_runner(
            ctx.project, session_id=ctx.session_id, agent_id=ctx.agent_id
        )
    except (StoreBusy, StoreCorrupt, StoreRefused, OSError):
        raise  # the broad except turns it into the pass and the event
    return _finish_verdict(ctx, record, entry)


# --- the table and the kinds (5.2, 5.4) --------------------------------------------

#: ``(state, kind)`` -> "" passes, "E" no_open_entry, "T" time_box_over, "F"
#: the finish check. Defaults: a state or kind the table misses is the strict
#: neighbour (an unmeasured call with no entry is E, with an entry T).
_TABLE: dict[tuple[str, str], str] = {
    ("no_entry", "open"): "",
    ("no_entry", "close"): "",
    ("no_entry", "record"): "E",
    ("no_entry", "tmp_write"): "",
    ("no_entry", "method_read"): "",
    ("no_entry", "result"): "",
    ("no_entry", "other"): "E",
    ("open_entry", "open"): "",
    ("open_entry", "close"): "",
    ("open_entry", "record"): "",
    ("open_entry", "tmp_write"): "",
    ("open_entry", "method_read"): "",
    ("open_entry", "result"): "F",
    ("open_entry", "other"): "",
    ("over", "open"): "T",
    ("over", "close"): "",
    ("over", "record"): "",
    ("over", "tmp_write"): "",
    ("over", "method_read"): "T",
    ("over", "result"): "F",
    ("over", "other"): "T",
}


def kind_of(ctx) -> str:
    """The call's kind by 5.4: S1's ``vsdd spike open|close|record``, S3's
    ``tmp_write`` and ``method_read``, the result call, else ``other``."""
    if ctx.tool == "StructuredOutput":
        return "result"
    if ctx.tool == "Bash":
        return _bash_kind(ctx)
    if ctx.tool == "Write":
        return "tmp_write" if _write_in_tmp(ctx) else "other"
    if ctx.tool == "Read":
        return "method_read" if _read_of_method(ctx) else "other"
    return "other"


def _call_kind(ctx) -> str:
    try:
        return kind_of(ctx)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, IndexError):
        # an unreadable call is other: the table decides. A PolicyInvalid of
        # the class table is not swallowed — the core maps it (5.1).
        return "other"


def _bash_kind(ctx) -> str:
    from ..hooks.caller import is_vsdd_call
    from ..rules.gate_guard import tool_call

    command = ctx.command
    if command is None or not is_vsdd_call(command):
        return "other"
    segments = first_reading(command)
    if len(segments) != 1:
        return "other"
    if segments[0].program != "vsdd":
        # S1's own grammar, narrower than the caller's allow-list: the plain
        # name only, so the grant runs no /tmp/vsdd or ./vsdd (finding
        # WR-spike-bounds-7)
        return "other"
    call = tool_call(segments[0])
    if call is None or call.cut:
        return "other"
    head = tuple(call.words[:2])
    for kind in (("spike", "open"), ("spike", "close"), ("spike", "record")):
        if head == kind:
            return kind[1]
    return "other"


def _write_in_tmp(ctx) -> bool:
    """S3's ``tmp_write``: the Write tool, every form of the path in the
    temporary directory."""
    if ctx.project is None:
        return False
    path = ctx.target_literal
    if path is None:
        return False  # a Write with no path: kind other (5.1)
    from ..hooks import paths

    typed = ctx.tool_input.get("file_path")
    raw = typed if isinstance(typed, str) else None
    forms = paths.forms_of(path, ctx.project, where=ctx.cwd, plugin_root="", raw=raw)
    return bool(forms) and all(form.region == "tmp" for form in forms)


def _read_of_method(ctx) -> bool:
    """S3's ``method_read``: the resolved target under the plugin's
    ``methods/`` or ``templates/``."""
    target = ctx.target
    if target is None:
        return False
    from ..hooks.caller import PLUGIN_ROOT

    root = Path(os.path.realpath(str(PLUGIN_ROOT)))
    resolved = Path(os.path.realpath(str(target)))
    for leaf in _METHOD_DIRS:
        if resolved.is_relative_to(root / leaf):
            return True
    return False


# --- the step journal (the fix of WR-registers-spikes-14; ORCH-54) -------------------

#: A step key, the grammar ``spike open --step`` documents
#: (`<workflow>/<subject>/<name>.<attempt>`). The shipped label of a spike
#: step carries the key after its run id; a question label (the question's
#: first 48 characters) carries no key and records no admission.
_STEP_KEY = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*/[A-Za-z0-9_./-]+")


def read_label(label: str) -> tuple[str, str] | None:
    """The ``(run, step key)`` the shipped step form of a spike label names,
    ``None`` for a label of any other shape: the named form
    ``spike open|close <name>``, a question label (the text after the run is
    no step key), or a form the prelude no longer writes. The one reader both
    the rule and the tie test against the shipped prelude
    (``tests/cross/test_prelude__spike_bounds_label.py``) go through."""
    match = _STEP_LABEL.fullmatch(label or "")
    if match is None:
        return None
    run, key = match.group(2), match.group(3)
    if not _STEP_KEY.fullmatch(key):
        return None
    return run, key


def _note_step(ctx) -> None:
    """Record the asking step and the run the platform's step journal names,
    once, at the runner's first guarded call. The journal is an undocumented
    platform file: a missing or unreadable file, a missing line or another
    shape is no error and no block — the runner then keeps today's reading,
    an admission with no step."""
    try:
        transcript = ctx.raw.get("transcript_path") if isinstance(ctx.raw, dict) else None
        if not isinstance(transcript, str) or not transcript:
            return
        if not ctx.session_id or not ctx.agent_id:
            return
        if not transcript.endswith(".jsonl"):
            return  # item 56: the payload carries the main session's transcript
        journal = _step_journal(Path(transcript), ctx.agent_id)
        if journal is None:
            return
        label = _journal_label(journal, ctx.agent_id)
        if label is None:
            return
        read = read_label(label)
        if read is None:
            _note_unread(ctx, label)
            return
        run, step = read
        from ..hooks import admissions

        admissions.step_admit(ctx.project, ctx.session_id, ctx.agent_id, step, run=run)
    except Exception:
        pass  # the journal is a courtesy: a fault of it decides nothing


#: The step form as the drift's judge knows it: compiled with ``re.DOTALL``,
#: because a question label carries the question's first 48 characters, and a
#: question may hold a newline, which ``.`` without the flag does not match
#: (finding fix-spike-label-C1-3). :func:`read_label` keeps its own pattern:
#: a label whose key spans a newline records no admission.
_UNREAD_STEP = re.compile(r"^spike \d+ \S+: .+$", re.DOTALL)


def _note_unread(ctx, label: str) -> None:
    """A spike label of a form the rule does not know is not passed over in
    silence: the event is the drift, loud on the event log and named by a
    problem row of ``vsdd status``. The opening is
    not refused on it — the journal is a courtesy, and a legitimate runner
    opens with the step and the run its own prompt gives. The question label
    and the named form are known; only an unknown ``spike ``-prefixed form
    speaks."""
    if not label.startswith("spike "):
        return
    if _NAMED_LABEL.fullmatch(label) or _UNREAD_STEP.fullmatch(label):
        return  # the named form, or the step form over a question label
    ctx.log(EVENT_SPIKE_LABEL_UNREAD, "warn", label=label[:200])


def _step_journal(transcript: Path, agent_id: str) -> Path | None:
    """The journal of the runner's step, the way item 56 lays the session
    folder out: the main session's transcript is ``<session folder>.jsonl``
    — the folder is the path without the suffix — and the step's transcript
    ``agent-<agent_id>.jsonl`` sits in exactly one
    ``subagents/workflows/<run id>/`` below it (a plain Agent dispatch's sits
    directly in ``subagents/``, which this search does not enter). Exactly one
    directory matched for every workflow step, item 56; zero or several — a
    `/clear` cut, say — name no run directory, and nothing is read. The
    directory's id is the platform's; vsdd's own run id is read from the
    label the journal's ``started`` line carries, which the prelude writes
    and the opening's ``--run`` names too."""
    session_folder = Path(transcript.as_posix()[: -len(".jsonl")])
    runs = session_folder / "subagents" / "workflows"
    try:
        run_dirs = sorted(entry for entry in runs.iterdir() if entry.is_dir())
    except OSError:
        return None
    matches = [d / f"agent-{agent_id}.jsonl" for d in run_dirs]
    matches = [match for match in matches if match.is_file()]
    if len(matches) != 1:
        return None
    return matches[0].parent / "journal.jsonl"


def _journal_label(journal: Path, agent_id: str) -> str | None:
    try:
        with open(journal, encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(event, dict):
                    continue
                if event.get("type") == "started" and event.get("agentId") == agent_id:
                    label = event.get("label")
                    return label if isinstance(label, str) else None
    except OSError:
        return None
    return None


def _entry(ctx) -> dict | None:
    from ..hooks import admissions

    return admissions.runner_entry(ctx)


def _step_mismatch(ctx, entry) -> "Block | None":  # noqa: F821
    """The step-key admission (note [3], as ORCH-54's ruling completes it):
    ``spike open --step <key>`` is refused when an admission of the calling
    agent names another step, and its ``--run`` when an admission names
    another run — whether or not the opening names a ``--step`` (the run is
    read before the step, so a runner that opens on the run entrance with
    another run's id is refused too). The admission records the run id the
    label carries (``spike <n> <run>: <key>``), and the prelude puts the
    same ``RUN.id`` in the label and in the opening's ``First run:`` line,
    so a legitimate runner's two ids agree. A fault of the store here keeps
    today's reading — the ledger, not the journal, decides whose walls the
    runner inherits."""
    key = _step_argument(ctx)
    run_arg = _flag_value(ctx, "--run")
    from ..hooks import admissions
    from ..state.store import StoreCorrupt

    try:
        steps = admissions.steps_of(ctx.project, ctx.session_id, ctx.agent_id)
    except (StoreCorrupt, OSError):
        return None
    for admission in steps:
        step = admission.get("step")
        if key and isinstance(step, str) and step and step != key:
            return _block(
                "asker_mismatch",
                reason=f"the step journal says this runner was sent for "
                f"{step}, not {key}.",
                fix="Run vsdd spike open with the asking step your prompt "
                "gives, or return blocked and report the fault.",
            )
        admitted_run = admission.get("run")
        if (
            run_arg
            and isinstance(admitted_run, str)
            and admitted_run
            and admitted_run != run_arg
        ):
            return _block(
                "asker_mismatch",
                reason=f"the step journal says this runner was sent for the "
                f"run {admitted_run}, not {run_arg}.",
                fix="Run vsdd spike open with the asking run your prompt "
                "gives, or return blocked and report the fault.",
            )
    return None


def _step_argument(ctx) -> str:
    """The value of ``--step`` in the call's one segment, as typed: the word
    after ``--step``, or the part after ``=``. Unreadable values name no key."""
    return _flag_value(ctx, "--step")


def _flag_value(ctx, flag: str) -> str:
    """The value of one ``--flag`` in the call's one segment, as typed: the
    word after it, or the part after ``=``, the last occurrence deciding —
    the reading the argparse parser of ``vsdd spike open`` gives the same
    words (``state/cmd_spike.py`` keeps the last, finding
    fix-spike-label-C1-5). A leading ``-C <dir>`` pair is skipped, the way
    ``dispatch.main`` reads it by hand and never gives the pair to the
    parser. Unreadable values name nothing."""
    command = ctx.command
    if command is None:
        return ""
    from ..rules.gate_guard import tool_call

    call = tool_call(reading[0]) if len(reading := first_reading(command)) == 1 else None
    if call is None:
        return ""
    assign = flag + "="
    args = command.segments[0].args
    if len(args) >= 2 and args[0] == "-C":
        # The dispatcher reads a leading -C <dir> pair by hand and never
        # gives it to the parser (finding fix-no-abbrev-C1-1): the reader
        # skips it too, so a -C value that looks like a flag is not read
        # as the opening's option.
        args = args[2:]
    value = ""
    for index, arg in enumerate(args):
        if arg == flag and index + 1 < len(args):
            value = _plain_value(args[index + 1])
        elif arg.startswith(assign):
            value = _plain_value(arg[len(assign) :])
    return value


def _plain_value(word: str) -> str:
    """The word when it can be the value of a flag as typed, else ``""``."""
    return word if _plain(word) else ""


def _plain(value: str) -> bool:
    return bool(value) and " " not in value and "$" not in value and '"' not in value


# --- the store's refusal ------------------------------------------------------------


def _store_block(ctx, exc: Exception) -> "Block":  # noqa: F821
    from ..state.store import StoreBusy, StoreCorrupt, StoreRefused

    code = getattr(exc, "code", "")
    if isinstance(exc, StoreBusy) or code == "busy":
        fix = "Make the same call again."
    elif isinstance(exc, StoreCorrupt):
        # the remedy names the file to delete, not the whole fault
        path = getattr(exc, "path", None)
        fix = f"A person deletes {path or exc}; then dispatch the runner again."
    elif isinstance(exc, StoreRefused) and code in ("admissions_full", "over_cap", "runners_full"):
        # a store past its bounds, by the count or by the cap, has the one
        # remedy (findings WR-spike-bounds-6 and WR-spike-bounds-C1-4)
        fix = "Start a new session."
    elif isinstance(exc, StoreRefused) and code == "no_session":
        fix = "Return blocked and report the fault."
    else:
        fix = "Return blocked and report the fault."
    return _block(
        "store_unavailable",
        reason=f"the spike admission store cannot be used: {exc}.",
        fix=fix,
    )
