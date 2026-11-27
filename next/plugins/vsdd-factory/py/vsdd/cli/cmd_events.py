"""``vsdd events``: read-only queries, replay, reports and agent durations
over the event log (commands/events.md 3.1).

Fourteen commands, all read-only, all ``needs="initialised"``. There is no
``vsdd events emit`` and no ``events regenerate``: a word the dispatcher does
not match exits 2 on its own. A refusal is the dispatcher's ``Refuse``: exit
2, ``vsdd events ...: <message>`` on stderr, and with ``--json`` exactly
``{"ok": false, "error": <message>}`` on stdout.
"""

from __future__ import annotations

import argparse
import json
from datetime import date, datetime, timedelta, timezone

from ..events import EVENT_SCHEMA, SEVERITIES, EventLog, events_dir_for
from ..observe import log as obslog
from ..observe import queries
from .dispatch import Command, Invocation, Refuse, Reply

__all__ = ["COMMANDS"]



# ---------------------------------------------------------------- arg types ---

_POSITIVE = "a positive integer"


def _positive(text: str) -> int:
    try:
        value = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not {_POSITIVE}") from None
    if value < 1:
        raise argparse.ArgumentTypeError(f"needs {_POSITIVE} (1 or more), got {value}")
    return value


def _iso_date(text: str) -> date:
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not an ISO date (YYYY-MM-DD)") from None


def _dotted_type(text: str) -> str:
    # the writer's own check, not a second spelling of its rule
    if EventLog.check(text, "info"):
        raise argparse.ArgumentTypeError(f"{text!r} is not a dotted event type (section.event)")
    return text


# ------------------------------------------------------------------ builder ---

_RESULT_ROWLESS = "No events in {}"


def _result(
    log: obslog.Log | None, text: str | None = None, *, ok: bool = True, code: int | None = None, **keys
) -> Reply:
    """The one reply builder every path of every query goes through: the
    common keys of 3.1 (``log``, ``present``, ``files``, ``events``,
    ``skipped``) plus the command's own keys. ``log`` is ``None`` for the
    one command that reads no log, ``schema``; its answer carries its own
    keys alone."""
    if log is None:
        return Reply(ok=ok, data=dict(keys), text=text, code=code)
    data = {
        "log": str(log.directory),
        "present": log.present,
        "files": log.files,
        "events": len(log.events),
        "skipped": log.skipped,
        **keys,
    }
    return Reply(ok=ok, data=data, text=text, code=code)


def _window(inv: Invocation, args) -> tuple:
    """The ``(first, last)`` UTC dates of ``--days N`` (D1): the N dates
    ending today. Without ``--days``, every file."""
    span = getattr(args, "days", None)
    if span is None:
        return None, None
    last = datetime.now(timezone.utc).date()
    return last - timedelta(days=span - 1), last


def _read(inv: Invocation, args) -> obslog.Log:
    first, last = _window(inv, args)
    directory = events_dir_for(inv.root)
    try:
        return obslog.read(directory, first=first, last=last)
    except obslog.LogUnreadable as exc:
        raise Refuse(str(exc)) from exc


def _render(header: str, lines: list[str], log: obslog.Log, empty: bool) -> str | None:
    """A header and a line a row — or the one empty line (3.1's text rule)."""
    if empty:
        return _RESULT_ROWLESS.format(log.directory)
    return "\n".join([header, *lines])


# -------------------------------------------------------------------- runs ---


def _run_top(inv: Invocation, args) -> Reply:
    log = _read(inv, args)
    out = queries.top(log, limit=args.limit)
    empty = not (out["codes"] or out["rules"])
    lines = [
        f"  {row['count']} {row['rule']}/{row['code']}" for row in out["codes"]
    ] + [f"  {row['count']} {row['rule']}" for row in out["rules"]]
    return _result(
        log,
        _render("top block codes, and blocks a rule:", lines, log, empty),
        codes=out["codes"],
        rules=out["rules"],
    )


def _run_recent(inv: Invocation, args) -> Reply:
    log = _read(inv, args)
    out = queries.recent(log, limit=args.limit, severity=args.severity, type_=args.type)
    lines = [
        f"  {row['ts']} {row['type']} {row['severity']}"
        f" {_rule_code(row['rule'], row['code'])} {row['session_id']}"
        for row in out["rows"]
    ]
    return _result(
        log,
        _render(f"the last {args.limit} events:", lines, log, not out["rows"]),
        rows=out["rows"],
    )


def _rule_code(rule, code) -> str:
    return f"{rule}/{code}" if rule is not None or code is not None else "-"


def _run_grep(inv: Invocation, args) -> Reply:
    log = _read(inv, args)
    out = queries.grep(log, code=args.code, limit=args.limit)
    lines = [f"  {json.dumps(event, sort_keys=True)}" for event in out["rows"]]
    return _result(
        log,
        _render(f"events with code {args.code!r}:", lines, log, not out["rows"]),
        rows=out["rows"],
    )


def _run_rules(inv: Invocation, args) -> Reply:
    log = _read(inv, args)
    out = queries.rules(log)
    lines = [
        f"  {row['rule']}: {row['block']} blocks, {row['would_block']} would-blocks,"
        f" {row['advise']} advice, {row['error']} errors, {row['timeout']} timeouts"
        for row in out["rules"]
    ]
    return _result(log, _render("a rule, its blocks, would-blocks, advice, errors, timeouts:", lines, log, not out["rules"]), rules=out["rules"])


def _run_stats(inv: Invocation, args) -> Reply:
    log = _read(inv, args)
    out = queries.stats(log)
    lines = [
        f"  first {out['first']}, last {out['last']}",
        f"  blocks {out['blocks']}, would-blocks {out['would_blocks']},"
        f" advice {out['advice']}, errors {out['errors']}",
        f"  distinct codes {out['codes']}, distinct rules {out['rules']}",
    ]
    return _result(
        log,
        _render("event totals:", lines, log, not log.events),
        **out,
    )


def _run_reasons(inv: Invocation, args) -> Reply:
    log = _read(inv, args)
    out = queries.reasons(log)
    lines = [
        f"  {row['count']} {row['type']} {row['severity']} {_rule_code(row['rule'], row['code'])}"
        for row in out["rows"]
    ]
    return _result(log, _render("counts a shape of event:", lines, log, not out["rows"]), rows=out["rows"])


def _run_replay(inv: Invocation, args) -> Reply:
    if args.list and args.session is not None:
        raise Refuse("--list takes no session")
    log = _read(inv, args)
    if args.list:
        out = queries.session_list(log)
        lines = [
            f"  {row['session_id']}: {row['events']} events, {row['first']} to {row['last']}"
            for row in out["sessions"]
        ]
        lines.append(f"  no session: {out['no_session']}")
        return _result(
            log,
            _render("sessions in the log:", lines, log, not out["sessions"]),
            sessions=out["sessions"],
            no_session=out["no_session"],
        )
    out = queries.replay(log, session=args.session, limit=args.limit)
    lines = [f"  {row['ts']} {row['what']}" for row in out["rows"]]
    # A session asked for by name and not in the log is the negative answer
    # (3.1's path table): ok false, exit 1, the same keys, rows empty — and
    # the text names the session, not the empty log.
    if args.session is not None and not out["rows"]:
        return _result(
            log,
            f"No session {args.session} in {log.directory}",
            ok=False,
            code=1,
            session=out["session"],
            rows=[],
        )
    return _result(
        log,
        _render(f"session {out['session']} in order:", lines, log, not out["rows"]),
        session=out["session"],
        rows=out["rows"],
    )


def _run_report(inv: Invocation, args) -> Reply:
    today = datetime.now(timezone.utc).date()
    if args.report_kind == "daily":
        first = args.date or today
        last = first
    elif args.report_kind == "weekly":
        last = args.end or today
        first = last - timedelta(days=6)
    else:
        first, last = args.from_date, args.to_date
        if first > last:
            raise Refuse(f"--from {first} is after --to {last}")
    log = _read_between(inv, first, last)
    out = queries.report(log, first, last)
    return _result(log, out["markdown"], **out)


def _read_between(inv: Invocation, first: date, last: date) -> obslog.Log:
    directory = events_dir_for(inv.root)
    try:
        return obslog.read(directory, first=first, last=last)
    except obslog.LogUnreadable as exc:
        raise Refuse(str(exc)) from exc


def _run_durations(inv: Invocation, args) -> Reply:
    log = _read(inv, args)
    out = queries.durations(
        log, session=args.session, agent=args.agent, limit=args.limit
    )
    lines = [
        f"  {row['start']} to {row['stop']}: {row['seconds']}s"
        f" {row['agent_type']} ({row['agent_id']}), session {row['session_id']}"
        for row in out["rows"]
    ]
    lines.append(f"  unmatched stops: {out['unmatched_stops']}")
    empty = not (out["rows"] or out["unmatched_stops"])
    return _result(
        log,
        _render("agent durations (start, stop, seconds):", lines, log, empty),
        rows=out["rows"],
        unmatched_stops=out["unmatched_stops"],
    )


def _run_summary(inv: Invocation, args) -> Reply:
    log = _read(inv, args)
    out = queries.summary(log)
    lines = [
        f"  {row['agent_type']}: n {row['n']}, min {row['min']}, p50 {row['p50']},"
        f" p90 {row['p90']}, p99 {row['p99']}, max {row['max']}, mean {row['mean']}"
        for row in out["rows"]
    ]
    return _result(log, _render("durations a type:", lines, log, not out["rows"]), rows=out["rows"])


def _run_open(inv: Invocation, args) -> Reply:
    log = _read(inv, args)
    out = queries.open_rows(log)
    lines = [
        f"  {row['start']} {row['agent_type']} ({row['agent_id']}), session {row['session_id']}"
        for row in out["rows"]
    ]
    return _result(
        log, _render("open agent starts:", lines, log, not out["rows"]), rows=out["rows"]
    )


def _run_schema(inv: Invocation, args) -> Reply:
    del inv, args  # the schema is shipped; the log is not read
    return _result(
        None, json.dumps(EVENT_SCHEMA, indent=2, sort_keys=True), schema=EVENT_SCHEMA
    )


# ---------------------------------------------------------------- commands ---


def _configure_days(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--days", type=_positive, default=None, metavar="N")


def _configure_limit(parser: argparse.ArgumentParser, default: int) -> None:
    parser.add_argument("--limit", type=_positive, default=default, metavar="N")


def _top_configure(parser: argparse.ArgumentParser) -> None:
    _configure_days(parser)
    _configure_limit(parser, 10)


def _recent_configure(parser: argparse.ArgumentParser) -> None:
    _configure_days(parser)
    _configure_limit(parser, 10)
    parser.add_argument("--severity", choices=SEVERITIES, default=None)
    parser.add_argument("--type", dest="type", type=_dotted_type, default=None)


def _grep_configure(parser: argparse.ArgumentParser) -> None:
    _configure_days(parser)
    parser.add_argument("code")
    _configure_limit(parser, 50)


def _replay_configure(parser: argparse.ArgumentParser) -> None:
    _configure_days(parser)
    parser.add_argument("session", nargs="?", default=None)
    _configure_limit(parser, 200)
    parser.add_argument("--list", action="store_true", default=False)


def _durations_configure(parser: argparse.ArgumentParser) -> None:
    _configure_limit(parser, 50)
    parser.add_argument("--session", default=None)
    parser.add_argument("--agent", default=None)
    _configure_days(parser)


def _report_daily_configure(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--date", type=_iso_date, default=None)
    parser.set_defaults(report_kind="daily")


def _report_weekly_configure(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--end", type=_iso_date, default=None)
    parser.set_defaults(report_kind="weekly")


def _report_range_configure(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--from", dest="from_date", type=_iso_date, required=True)
    parser.add_argument("--to", dest="to_date", type=_iso_date, required=True)
    parser.set_defaults(report_kind="range")


COMMANDS = (
    Command(
        words=("events", "top"),
        summary="most frequent block codes and rules over rule.block",
        run=_run_top,
        configure=_top_configure,
        needs="initialised",
    ),
    Command(
        words=("events", "recent"),
        summary="the last events, filterable by severity and type",
        run=_run_recent,
        configure=_recent_configure,
        needs="initialised",
    ),
    Command(
        words=("events", "grep"),
        summary="whole events with one code",
        run=_run_grep,
        configure=_grep_configure,
        needs="initialised",
    ),
    Command(
        words=("events", "rules"),
        summary="a rule, its blocks, would-blocks, advice, errors, timeouts",
        run=_run_rules,
        configure=_configure_days,
        needs="initialised",
    ),
    Command(
        words=("events", "stats"),
        summary="totals over the window: outcomes, distinct codes and rules",
        run=_run_stats,
        configure=_configure_days,
        needs="initialised",
    ),
    Command(
        words=("events", "reasons"),
        summary="counts a shape of event (type, severity, rule, code)",
        run=_run_reasons,
        configure=_configure_days,
        needs="initialised",
    ),
    Command(
        words=("events", "replay"),
        summary="one session's hook activity in order; --list names the sessions",
        run=_run_replay,
        configure=_replay_configure,
        needs="initialised",
    ),
    Command(
        words=("events", "report", "daily"),
        summary="one day's Markdown report",
        run=_run_report,
        configure=_report_daily_configure,
        needs="initialised",
    ),
    Command(
        words=("events", "report", "weekly"),
        summary="seven days' Markdown report ending at --end",
        run=_run_report,
        configure=_report_weekly_configure,
        needs="initialised",
    ),
    Command(
        words=("events", "report", "range"),
        summary="a Markdown report over an inclusive range",
        run=_run_report,
        configure=_report_range_configure,
        needs="initialised",
    ),
    Command(
        words=("events", "durations"),
        summary="agent run times from start and stop pairs",
        run=_run_durations,
        configure=_durations_configure,
        needs="initialised",
    ),
    Command(
        words=("events", "summary"),
        summary="durations a type: min, percentiles, max, mean",
        run=_run_summary,
        configure=_configure_days,
        needs="initialised",
    ),
    Command(
        words=("events", "open"),
        summary="agent starts with no paired stop",
        run=_run_open,
        configure=_configure_days,
        needs="initialised",
    ),
    Command(
        words=("events", "schema"),
        summary="the JSON Schema the event writer validates against",
        run=_run_schema,
        needs="initialised",
    ),
)
