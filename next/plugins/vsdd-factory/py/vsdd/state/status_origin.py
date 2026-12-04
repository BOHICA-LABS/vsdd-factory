"""The status section ``origin`` (O-REPORT in
tables/script-origin-proof-checks.toml; plan widen/wave-4/origin-report.md
3, ledger D36-11).

One function, :func:`origin_report`, behind every line that reports refused
acceptance calls: the lines of ``vsdd status``, the rows of ``vsdd doctor``
(:mod:`vsdd.doctor.checks_origin_report`) and the briefing's problem, which
is a problem of the status object like any other. File reads only: the two
newest daily event files through
:func:`vsdd.state.status_report.recent_events` and this session's launch
record through :func:`vsdd.hooks.launches.read`; nothing is written, no
process starts, and no input on disk raises.

The refusals are read by code, never by state (D36-11 part 3, RS P2): the
codes table says a code is what a person acts on, and the states live in the
caller marker and the event log. An unread launch is shown as what it is,
with the reason the event carries (ORCH-114), never folded into a refusal
the person caused.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from .store import root_of

__all__: list[str] = []  # reached through the module's own names, plan 3.1

#: The events a briefing problem needs, one code (O-REPORT; the rule-errors
#: row's threshold beside which this line is listed).
REPEATS = 3

#: The bound of this section's own key, in compact JSON bytes (RS P7): the
#: six codes, the one start line and the newest row never exceed it
#: (``F::bound``).
ORIGIN_BYTES = 1500

#: The briefing's ``fix`` is cut to this many characters at a space, with an
#: ellipsis; the briefing drops its last lines past 1,200 characters (RS P7).
FIX_CHARS = 160

_NEWEST_WHAT_CHARS = 120
_NEWEST_START_CHARS = 320

#: The six keys of the report, in the order the lines name them (3.1).
_CODE_ROW = ("code", "count", "since", "workflow")

_CHECKS = ("open", "run", "store")

_RUN_RE = re.compile(r"[A-Za-z0-9_-]{1,64}")
_WORKFLOW_RE = re.compile(r"[a-z][a-z0-9-]{0,31}")
_AGENT_TYPE_RE = re.compile(r"[A-Za-z0-9:_-]{1,64}")

_UNREAD_REASON_ORDER = ("run", "script", "both", "line", "write", "other")

#: The record's own reasons for an unread launch (the schema's second shape).
_RECORD_UNREAD = ("run", "script", "both", "line")

#: The codes an unread launch causes (WR-origin-report-1): the verdict a
#: launch the rule could not read gives, and the one a launch whose record
#: write failed gives. No other code is softened by the pairing.
_UNREAD_CODES = frozenset(("platform_unrecognised", "launch_not_seen"))

#: The session the report's lines speak for when the caller names none: the
#: one module slot, written only by the status verbs — ``collect`` resets
#: it, the ``checks`` verb sets it to the caller marker's session — and
#: read by :func:`lines` and :func:`line_rows` unless their ``reader``
#: keyword names one. The command's verbs run in order in one process —
#: collect, then checks, then the report lines — so the slot holds the
#: reader by the time the newest line is phrased (WR-origin-report-C2-1).
#: The report itself writes nothing here: a report is read back with
#: whichever reader asks, so :func:`lines` stays a function of the report
#: and the reader (widen-origin-report-r2-C1-2).
_READER = {"session": ""}


def _unread_launch(event: dict) -> bool:
    """Whether one ``workflow.launch_unread`` event is an unread launch
    (WR-origin-report-C1-4): every event but the clear's ``began`` line,
    which was no launch. The one predicate the three readers share — the
    count of the report, the pairing by session and the record's write
    faults — and a write event that carries no ``failed`` field is a fault
    of the launch line, the careful reading."""
    return event.get("failed") != "began"


def origin_report(root, *, events_dir, session_id: str = "") -> dict:
    """The section's answer, nine keys (3.1). ``events_dir`` is the
    directory the report resolved (the object's ``_events_dir`` while the
    rows run), ``session_id`` the calling session when a caller marker names
    one. Raises for no input on disk: a fault of the event log is
    ``events: "unreadable"``, a fault of the launch record an unreadable
    ``launches`` row. The report writes no reader slot: the caller reads
    its lines back with the reader of its own choosing
    (widen-origin-report-r2-C1-2)."""
    rep = {
        "events": "read",
        "refused": 0,
        "malformed": 0,
        "codes": [],
        "codes_more": 0,
        "newest": None,
        "unread": 0,
        "unread_reasons": {},
        "launches": None,
    }
    events = _read_events(rep, events_dir)
    sessions = _session_unread(events)
    if session_id:
        rep["launches"] = launches(root, session_id, events=events)
        if isinstance(rep["launches"], dict) and rep["launches"].get("state") == "read":
            _fold_record(sessions, session_id, rep["launches"].get("unread_reasons") or {})
    _mark_newest(rep, sessions)
    _bound(rep)
    return rep


def _read_events(rep: dict, events_dir) -> list:
    """The two newest daily files, read but never required (5.1): a missing
    directory is a log that has not started, a file that is no directory and
    a daily file that does not read are ``unreadable``. The lines read, so
    the session's launch record can pair them (ORCH-114)."""
    if events_dir is None:
        rep["events"] = "unreadable"
        return []
    from . import status_report

    directory = Path(events_dir)
    if directory.exists() and not directory.is_dir():
        rep["events"] = "unreadable"
        return []
    try:
        events = status_report.recent_events(directory)
    except (OSError, ValueError):
        rep["events"] = "unreadable"
        return []
    per_code: dict[str, dict] = {}
    for event in events:
        if not isinstance(event, dict):
            continue
        kind = event.get("type")
        if kind == _event_refused():
            _refusal_line(rep, per_code, event)
        elif kind == _event_launch_unread():
            _unread_line(rep, event)
    rep["codes"], rep["codes_more"] = _code_rows(per_code)
    return events


def _session_unread(events: list) -> dict:
    """The sessions an unread launch belongs to, with the reasons
    (WR-origin-report-1): ``{session_id: {reason: count}}`` from the log's
    ``workflow.launch_unread`` events. A fault that was no launch — the
    clear's ``began`` line that could not be written
    (WR-origin-report-C1-4) — pairs nothing."""
    out: dict[str, dict] = {}
    for event in events:
        if not isinstance(event, dict) or event.get("type") != _event_launch_unread():
            continue
        if not _unread_launch(event):
            continue
        session = str(event.get("session_id") or "")
        if not session:
            continue
        reason = event.get("reason")
        reason = reason if isinstance(reason, str) else ""
        key = reason if reason in ("run", "script", "both", "write") else "other"
        reasons = out.setdefault(session, {})
        reasons[key] = int(reasons.get(key, 0)) + 1
    return out


def _fold_record(sessions: dict, session_id: str, reasons: dict) -> None:
    """Fold one session's record-line reasons into the map (ORCH-114): the
    record outlives the two files, and one launch is one row of the record
    or one event, never two — the greater count is the true one."""
    if not reasons:
        return
    held = sessions.setdefault(session_id, {})
    for reason, count in reasons.items():
        held[reason] = max(int(held.get(reason, 0)), int(count))


def _mark_newest(rep: dict, sessions: dict) -> None:
    """Mark the newest refusal with its own session's unread launch
    (WR-origin-report-1): ``newest.unread`` carries the reasons when the
    newest refusal's session holds an unread launch and its code is one an
    unread launch causes, else ``""``. A refusal no session wrote is never
    marked: the terminal has no launch record (ORCH-246)."""
    newest = rep.get("newest")
    if not isinstance(newest, dict):
        return
    session = str(newest.get("session_id") or "")
    if session == _terminal_session():
        newest["unread"] = ""
        return
    newest["unread"] = _unread_mark(str(newest.get("code", "")), sessions.get(session) or {})


def _terminal_session() -> str:
    """The session the event provider names a refusal no session wrote
    (ORCH-246), read from the tree, never typed."""
    from ..events import TERMINAL_SESSION

    return TERMINAL_SESSION


def _unread_mark(code: str, reasons: dict) -> str:
    """The mark of one code: any unread reason under
    ``platform_unrecognised``, a write fault under ``launch_not_seen``
    (a launch whose record write failed leaves no record at all), nothing
    under any other code — a refusal the person caused is never softened."""
    if code not in _UNREAD_CODES:
        return ""
    return _reason_pairs(_unread_reasons_of(code, reasons))


def _unread_reasons_of(code: str, reasons: dict) -> dict:
    """The reasons that show under ``code``: any of them under
    ``platform_unrecognised``, only a write fault under ``launch_not_seen``
    — a launch whose record write failed leaves no record at all."""
    if code == "launch_not_seen":
        return {key: count for key, count in reasons.items() if key == "write"}
    return dict(reasons)


def _bound(rep: dict) -> None:
    """The whole key at :data:`ORIGIN_BYTES` compact UTF-8 bytes (RS P7):
    past it the least-counted codes drop into ``codes_more`` until it fits."""
    compact = json.dumps(rep, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    while rep["codes"] and len(compact) > ORIGIN_BYTES:
        rep["codes"].pop()
        rep["codes_more"] = int(rep.get("codes_more") or 0) + 1
        compact = json.dumps(rep, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def _event_refused() -> str:
    from .origin_refusal import EVENT_REFUSED

    return EVENT_REFUSED


def _event_launch_unread() -> str:
    from ..hooks.model import EVENT_WORKFLOW_LAUNCH_UNREAD

    return EVENT_WORKFLOW_LAUNCH_UNREAD


def _refusal_line(rep: dict, per_code: dict, event: dict) -> None:
    """One ``origin.refused`` line (D5): an event is read when its ``ts``
    fits the event stamp, its ``check`` is one of the three and its ``code``
    is one the table tells; anything else of the type is malformed — counted
    and said, never shown."""
    from ..events import TS_READ_RE
    from .origin_refusal import ALL_CODES

    ts = event.get("ts", "")
    check = event.get("check", "")
    code = event.get("code", "")
    if not (isinstance(ts, str) and TS_READ_RE.fullmatch(ts)):
        rep["malformed"] += 1
        return
    if check not in _CHECKS or code not in ALL_CODES:
        rep["malformed"] += 1
        return
    rep["refused"] += 1
    row = per_code.setdefault(
        code, {"code": code, "count": 0, "oldest": ts, "newest": ts, "workflow": ""}
    )
    row["count"] += 1
    if ts < row["oldest"]:
        row["oldest"] = ts
    if ts >= row["newest"]:
        row["newest"] = ts
        row["workflow"] = _workflow_of(event)
    rep_newest = rep["newest"]
    if rep_newest is None or ts >= rep_newest["ts"]:
        rep["newest"] = _newest_row(event, ts, check, code)


def _workflow_of(event: dict) -> str:
    workflow = event.get("workflow", "")
    if isinstance(workflow, str) and _WORKFLOW_RE.fullmatch(workflow):
        return workflow
    return ""


def _agent_type_of(event: dict) -> str:
    agent_type = event.get("agent_type", "")
    if isinstance(agent_type, str) and _AGENT_TYPE_RE.fullmatch(agent_type):
        return agent_type
    return ""


def _what_of(event: dict) -> str:
    from .status_rule_errors import one_line

    command = event.get("command")
    step = event.get("step")
    source = command if isinstance(command, str) and command else (
        step if isinstance(step, str) else ""
    )
    return one_line(source)[:_NEWEST_WHAT_CHARS]


def _newest_row(event: dict, ts: str, check: str, code: str) -> dict:
    """The newest refusal in full (D2, D3, D10): its time, check, code,
    agent type, the command's words or the step's name, and run — the state
    a verdict carried is dropped — and the start line of the logged
    workflow. The envelope's own session stands beside them, the one fact
    the launch pairing reads (WR-origin-report-1)."""
    run = event.get("run", "")
    if not (isinstance(run, str) and _RUN_RE.fullmatch(run)):
        run = ""
    workflow = _workflow_of(event)
    from .origin_refusal import start_line

    return {
        "ts": ts,
        "check": check,
        "code": code,
        "run": run,
        "workflow": workflow,
        "agent_type": _agent_type_of(event),
        "what": _what_of(event),
        "start": start_line(workflow)[:_NEWEST_START_CHARS],
        "session_id": str(event.get("session_id") or ""),
    }


def _unread_line(rep: dict, event: dict) -> None:
    """One ``workflow.launch_unread`` line: counted by its reason (3.1), an
    unknown reason as ``other`` (ORCH-114: an unread launch is its own
    fact, beside the refusals, never one of them). The clear's ``began``
    fault is no launch and is not counted (WR-origin-report-C1-4)."""
    if not _unread_launch(event):
        return
    reason = event.get("reason")
    reason = reason if isinstance(reason, str) else ""
    key = reason if reason in ("run", "script", "both", "write") else "other"
    rep["unread"] += 1
    reasons = rep["unread_reasons"]
    reasons[key] = int(reasons.get(key, 0)) + 1


def _code_rows(per_code: dict) -> tuple[list, int]:
    """The six codes with most refusals, most first; ``codes_more`` counts
    the rest (D6). Ties order by code, so two reads of one log agree."""
    ranked = sorted(per_code.values(), key=lambda row: (-row["count"], row["code"]))
    listed = [
        {
            "code": row["code"],
            "count": row["count"],
            "since": row["oldest"][:10],
            "workflow": row["workflow"],
        }
        for row in ranked[:6]
    ]
    return listed, max(0, len(ranked) - len(listed))


def launches(root, session_id: str, events=None) -> dict:
    """This session's launch record, read (D4): a launch is a record line
    with ``run``; it is judged shipped when it names a workflow and its
    run's first line names one and carries no ``scriptPath`` among its
    keys — a resume of a named run counts, a later launch of the run with
    another text names none. A record line of the second shape — a launch
    the recorder could not read — is counted as ``unread`` with its reason
    (ORCH-114), and so is this session's ``workflow.launch_unread`` event of
    reason ``write`` among ``events``, whose record write failed and which
    no line of the record can carry. Never raises."""
    from ..hooks import launches as LN
    from .store import StoreCorrupt

    base = root_of(root)
    unreadable = {
        "state": "unreadable",
        "recorded": 0,
        "judged_shipped": 0,
        "unread": 0,
        "unread_reasons": {},
        "reason": "",
    }
    try:
        rows = LN.read(base, session_id)
    except LN.LaunchesUnreadable as exc:
        return {**unreadable, "reason": str(exc.reason or "malformed")}
    except (StoreCorrupt, OSError):
        return {**unreadable, "reason": "os"}
    first: dict[str, dict] = {}
    for row in rows:
        run = row.get("run")
        if isinstance(run, str) and run and run not in first:
            first[run] = row
    recorded = 0
    judged = 0
    unread = 0
    reasons: dict = {}
    for row in rows:
        missed = row.get("unread")
        if isinstance(missed, str) and missed:
            # The record's second shape: a launch the recorder could not
            # read, by its own reason (the shipped schema's enum).
            key = missed if missed in _RECORD_UNREAD else "line"
            unread += 1
            reasons[key] = int(reasons.get(key, 0)) + 1
            continue
        run = row.get("run")
        if not (isinstance(run, str) and run):
            continue
        recorded += 1
        if _judged_shipped(row, first.get(run, {})):
            judged += 1
    for key, count in _write_faults(events, session_id).items():
        unread += count
        reasons[key] = int(reasons.get(key, 0)) + count
    return {
        "state": "read",
        "recorded": recorded,
        "judged_shipped": judged,
        "unread": unread,
        "unread_reasons": reasons,
        "reason": "",
    }


def _write_faults(events, session_id: str) -> dict:
    """This session's ``workflow.launch_unread`` events of reason ``write``
    that name a launch (ORCH-114): the record's write failed, so no line of
    the record shows them — the event is the one witness, and no launch is
    counted twice. The clear's ``began`` line that could not be written logs
    the same event (WR-origin-report-C1-4) and is no launch: one predicate
    with the other readers decides, and a write event that carries no
    ``failed`` field is a fault of the launch line, the careful reading."""
    from ..hooks.model import EVENT_WORKFLOW_LAUNCH_UNREAD

    if not events:
        return {}
    faults: dict = {}
    for event in events:
        if not isinstance(event, dict) or event.get("type") != EVENT_WORKFLOW_LAUNCH_UNREAD:
            continue
        if str(event.get("session_id") or "") != session_id:
            continue
        if event.get("reason") == "write" and _unread_launch(event):
            faults["write"] = int(faults.get("write", 0)) + 1
    return faults


def _judged_shipped(row: dict, head: dict) -> bool:
    workflow = row.get("workflow")
    if not (isinstance(workflow, str) and workflow):
        return False
    head_workflow = head.get("workflow")
    if not (isinstance(head_workflow, str) and head_workflow):
        return False
    keys = head.get("keys")
    if not isinstance(keys, list):
        return False
    return "scriptPath" not in keys


#: The seven lines (3.3), each only with its cause.


def lines(rep: dict, *, reader: str | None = None) -> list:
    """The D36 lines of one report, in order, each only with its cause
    (3.3). One line a fact; a report with nothing to say answers no line.
    ``reader`` is the session the lines speak for, the status verbs' slot
    when it is not named (widen-origin-report-r2-C1-2)."""
    return [text for _cause, text in line_rows(rep, reader=reader)]


def line_rows(rep: dict, *, reader: str | None = None) -> list:
    """The seven lines as ``(cause, text)`` pairs, in order: the cause is
    the row of 3.3 the line answers, the one word the doctor's rows take
    their statuses from instead of matching the text. ``reader`` is the
    session the lines speak for, the status verbs' slot when it is not
    named — so one report read back keeps its own wording whichever report
    was built last (widen-origin-report-r2-C1-2)."""
    if reader is None:
        reader = _READER["session"]
    out: list = []
    launches_row = rep.get("launches") if isinstance(rep.get("launches"), dict) else {}
    if rep.get("events") == "unreadable":
        out.append(("log", "Refused calls: the event log could not be read"))
    refused = int(rep.get("refused") or 0)
    if refused > 0:
        listed = ", ".join(
            f"{row['code']} {int(row['count'])}" for row in (rep.get("codes") or [])
        )
        line = f"Calls refused, run not judged shipped (two newest days): {refused}: {listed}"
        more = int(rep.get("codes_more") or 0)
        if more:
            line += f", and {more} more codes"
        out.append(("refused", line))
    newest = rep.get("newest")
    if newest:
        who = newest.get("agent_type") or "the main session"
        line = (
            f"Newest: {newest['ts']} [origin/{newest['code']}] {newest['check']}"
            f" by {who}: {newest['what']}"
        )
        if newest.get("run"):
            line += f", run {newest['run']}"
        line += f". Run instead: {newest['start']}"
        if newest.get("unread"):
            # ORCH-114: a launch by name with no script is no refusal the
            # person caused; the line says so in this module's own words,
            # beside the start line, never in its stead. The sentence rides
            # the newest refusal's own session, read from its mark — the
            # reader's own launch is this session's, another session's is
            # named (WR-origin-report-C2-1).
            line += " " + _launch_sentence(
                newest["unread"], str(newest.get("session_id") or ""), reader
            )
        out.append(("newest", line))
    malformed = int(rep.get("malformed") or 0)
    if malformed > 0:
        out.append(("malformed", f"Refusal lines not read: {malformed}"))
    unread = int(rep.get("unread") or 0)
    if unread > 0:
        named = _reason_pairs(rep.get("unread_reasons") or {})
        out.append(("unread", f"Launches not read: {unread} ({named})"))
    if launches_row:
        if launches_row.get("state") != "read":
            out.append((
                "launches",
                f"Launches this session: the record could not be read"
                f" ({launches_row.get('reason', '') or 'malformed'})",
            ))
        else:
            recorded = int(launches_row.get("recorded") or 0)
            row_unread = int(launches_row.get("unread") or 0)
            if recorded > 0 or row_unread > 0:
                line = (
                    f"Launches this session: {recorded},"
                    f" {int(launches_row.get('judged_shipped') or 0)} judged shipped"
                )
                if row_unread > 0:
                    pairs = _reason_pairs(launches_row.get("unread_reasons") or {})
                    line += f", {row_unread} not read ({pairs})"
                out.append(("launches", line))
    return out


def _reason_pairs(reasons: dict) -> str:
    """The ``<reason> <k>`` pairs of one reason map, in the reason's order,
    only the reasons with a count."""
    return ", ".join(
        f"{reason} {int(reasons[reason])}"
        for reason in _UNREAD_REASON_ORDER
        if int(reasons.get(reason, 0)) > 0
    )


# ----------------------------------------------------------- the section verbs ---


def collect(root, obj: dict) -> dict:
    """The ``origin`` key of the status object (3.3): the report of the
    object's own events directory, with ``launches`` still ``None`` — the
    ``checks`` verb, the one verb given the invocation, fills it from the
    caller marker (D1). The reader slot is the status verbs' own: it is
    reset here, and no report builds a reader as a side effect
    (widen-origin-report-r2-C1-2)."""
    _READER["session"] = ""
    return {"origin": origin_report(root, events_dir=obj.get("_events_dir"))}


def problems(root, obj: dict) -> list:
    """One briefing problem for every listed code with :data:`REPEATS`
    refusals: the code, the count and that code's ``do``, as the rule-errors
    row lists a repeated rule (O-REPORT; RS P7). When every refusal of the
    code in the window belongs to a session that holds an unread launch, the
    fix is this module's own words about the launch instead of the code's
    two causes (WR-origin-report-1). The text and the fix ride through
    ``one_line``, the fix cut to :data:`FIX_CHARS` at a space."""
    from .status_rule_errors import one_line

    rep = obj.get("origin")
    if not isinstance(rep, dict) or rep.get("events") != "read":
        return []
    events = _events_of(obj)
    sessions = _session_unread(events)
    by_code: dict = {}
    for event in events:
        if isinstance(event, dict) and event.get("type") == _event_refused():
            code = event.get("code", "")
            if isinstance(code, str) and code:
                by_code.setdefault(code, []).append(event)
    out: list = []
    for row in rep.get("codes") or []:
        count = int(row.get("count") or 0)
        if count < REPEATS:
            continue
        code = str(row.get("code", ""))
        fix = _paired_fix(code, by_code.get(code) or [], sessions)
        if fix is None:
            from .origin_refusal import do_of

            fix = one_line(do_of(code, workflow=str(row.get("workflow", ""))))
        out.append(
            {
                "code": "origin_refused",
                "text": one_line(
                    f"{count} calls were refused as origin/{code} since {row.get('since', '')}"
                ),
                "fix": _ellipsize(fix),
            }
        )
    return out


def _events_of(obj: dict) -> list:
    """The object's event log read again, best effort — the pairing of the
    briefing reads the events the report read (ORP-6 leaves one read to the
    close-out)."""
    events_dir = obj.get("_events_dir")
    if events_dir is None:
        return []
    from . import status_report

    try:
        return status_report.recent_events(Path(events_dir))
    except (OSError, ValueError):
        return []


def _paired_fix(code: str, refusals: list, sessions: dict):
    """The launch sentence when every refusal of the code in the window
    belongs to a session that holds an unread launch, else ``None``: each
    refusal is gated as ``_unread_mark`` gates the newest row
    (WR-origin-report-1), the reasons a session holds are counted once a
    session, and the sentence names the sessions it sums
    (WR-origin-report-C2-1). A refusal no session wrote is never paired:
    the terminal has no launch record (ORCH-246)."""
    if not refusals:
        return None
    seen: dict[str, dict] = {}
    for event in refusals:
        session = str(event.get("session_id") or "")
        if session == _terminal_session():
            return None
        reasons = sessions.get(session) or {}
        if not _unread_mark(code, reasons):
            return None
        held = seen.setdefault(session, {})
        for reason, count in _unread_reasons_of(code, reasons).items():
            held[reason] = max(int(held.get(reason, 0)), int(count))
    if not seen:
        return None
    if len(seen) == 1:
        session, reasons = next(iter(seen.items()))
        return _launch_sentence(_reason_pairs(reasons), session)
    total: dict = {}
    for reasons in seen.values():
        for reason, count in reasons.items():
            total[reason] = int(total.get(reason, 0)) + int(count)
    return _sessions_sentence(len(seen), _reason_pairs(total))


def _launch_sentence(pairs: str, session_id: str = "", reader: str = "") -> str:
    """The one sentence, in this module's own words, that says an unread
    launch was not the person's fault (ORCH-114). The reader's own launch
    is this session's; another session's — or a launch read by a command
    that named no session — is named (WR-origin-report-C2-1)."""
    if session_id and session_id != reader:
        who = f"The launch of session {session_id} was not read"
    else:
        who = "This session's launch was not read"
    return (
        f"{who} ({pairs}),"
        " so its steps could not be judged; the launch was not at fault."
    )


def _sessions_sentence(count: int, pairs: str) -> str:
    """The sentence for the launches of several sessions summed by the
    briefing's pairing (WR-origin-report-C2-1)."""
    return (
        f"The launches of {count} sessions were not read ({pairs}),"
        " so their steps could not be judged; the launches were not at fault."
    )


def _ellipsize(text: str) -> str:
    """Cut to :data:`FIX_CHARS` at a space, with an ellipsis; whole text
    under the limit is kept whole."""
    if len(text) <= FIX_CHARS:
        return text
    cut = text[: FIX_CHARS - 1]
    space = cut.rfind(" ")
    if space <= 0:
        return cut + "…"
    return cut[:space] + " …"


def events_dir_for_reader(obj: dict, environ, root) -> Path | None:
    """The events directory the report reads (WR-origin-report-1): the
    object's own while the status rows run, the invocation's environment
    otherwise — the one resolver of the ``checks`` verb and of the doctor's
    row, which resolve by one helper and not two copies."""
    found = obj.get("_events_dir") if isinstance(obj, dict) else None
    if found is not None:
        return found
    from ..events import events_dir_of

    return events_dir_of(dict(environ) if environ is not None else {}, root)


def checks(root, obj: dict, inv) -> list:
    """Fill ``origin.launches`` from the caller marker (D1): the session the
    marker names is the session whose record the command answers for. The
    marker is read through the cached reader, so the command's own read
    stands; a corrupt marker leaves the key as ``collect`` answered it. The
    event log is read once more so the row counts this session's write
    faults (ORCH-114), as ``origin_report`` counts them — from the events
    directory the invocation resolves when the object carries none:
    ``status`` pops its own key before the checks verbs run
    (WR-origin-report-1). The session is written to the reader slot —
    beside ``collect``'s reset, one of the slot's two status-verb writers
    (widen-origin-report-r2-C1-2)."""
    from .store import StoreCorrupt

    key = getattr(inv, "caller_key", None)
    if not key:
        return []
    try:
        from .callers import caller

        marker = caller(key, project=root)
    except (StoreCorrupt, OSError, ValueError):
        return []
    if not isinstance(marker, dict):
        return []
    session = str(marker.get("session_id", "") or "")
    if not session:
        return []
    _READER["session"] = session
    rep = obj.get("origin")
    if isinstance(rep, dict):
        events = _recent_events(obj, inv, root)
        rep["launches"] = launches(root, session, events=events)
        # The launches row enlarged the key: the pairing is re-read from the
        # report's own session and the bound held again (WR-origin-report-7).
        sessions = _session_unread(events)
        row = rep["launches"]
        if isinstance(row, dict) and row.get("state") == "read":
            _fold_record(sessions, session, row.get("unread_reasons") or {})
        _mark_newest(rep, sessions)
        _bound(rep)
    return []


def _recent_events(obj: dict, inv, root) -> list:
    """The event log read again, best effort: the launch record's
    write faults are events, and the ``checks`` verb is the one verb given
    the invocation (ORCH-114). The directory is the object's own while it
    stands, the invocation's otherwise (WR-origin-report-1)."""
    from . import status_report

    events_dir = events_dir_for_reader(obj, getattr(inv, "environ", None), root)
    if events_dir is None:
        return []
    try:
        return status_report.recent_events(Path(events_dir))
    except (OSError, ValueError):
        return []


def report(obj: dict) -> list:
    """The status command's report lines: the header and the D36 lines
    indented under it, nothing when there is no line (3.3)."""
    rep = obj.get("origin")
    if not isinstance(rep, dict):
        return []
    rows = lines(rep)
    if not rows:
        return []
    return ["Script origin (decision D36):"] + [f"  {row}" for row in rows]
