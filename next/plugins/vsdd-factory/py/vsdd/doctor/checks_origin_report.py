"""The ``origin.report`` rows of ``vsdd doctor`` (O-REPORT in
tables/script-origin-proof-checks.toml; plan widen/wave-4/
origin-report.md 3.4, ledger D36-14 part 2).

One row, one function: :func:`report` turns one call of
:func:`vsdd.state.status_origin.origin_report` into the table's
:class:`Line` grammar. It never raises and never answers ``fail`` — the row
refuses nothing, so the exit status is left alone — and its one broad
``except`` is 5.1's row for the row's own answer, the last resort of a row
that already answers ``unmeasured`` for everything it cannot read.

The statuses come from the report's own counts, never from the wording of
its lines (WR-origin-report-8): a line of ``vsdd.state.status_origin``
reworded cannot turn a refused report into a clean one. The summaries are
that module's own words, read through ``SO.line_rows`` by cause.

The session is the caller marker's, exactly as ``checks_hooks.live`` reads
it: a marker of a corrupt state answers no session, so the launches line
says ``skipped`` rather than inventing one.
"""

from __future__ import annotations

from .table import Line

__all__ = ["report"]

_NO_MARKER = "no caller marker: run vsdd doctor through the Bash tool"


def report(env) -> list:
    """O-REPORT's lines, one :class:`Line` each (3.4). A line's ``data``
    holds the report's own nine keys."""
    try:
        return _lines(env)
    except Exception as exc:  # the one broad except of 5.1
        return [
            Line(
                "origin.report",
                "unmeasured",
                f"the refused calls could not be reported: {type(exc).__name__}",
            )
        ]


def _lines(env) -> list:
    from ..state import status_origin as SO
    from ..state.callers import caller
    from ..state.store import StoreCorrupt

    root = env.root
    session = ""
    key = getattr(env.inv, "caller_key", None)
    if key:
        try:
            marker = caller(key, project=root)
        except (StoreCorrupt, OSError, ValueError):
            marker = None
        if isinstance(marker, dict):
            session = str(marker.get("session_id", "") or "")
    rep = SO.origin_report(root, events_dir=_events_dir(env), session_id=session)
    data = dict(rep)
    # The row's reader is this row's own session, named and not borrowed
    # from the status verbs' slot: one report read back keeps its own
    # wording whichever report was built last (widen-origin-report-r2-C1-2).
    rows = SO.line_rows(rep, reader=session)
    out: list = []
    out.append(_refused_line(rows, rep, data))
    tails = [text for cause, text in rows if cause in ("malformed", "unread")]
    if tails:
        out.append(Line("origin.report.unread", "warn", " ".join(tails), data=data))
    out.append(_launches_line(rows, rep, data, session))
    return out


def _refused_line(rows: list, rep: dict, data: dict) -> Line:
    """The row's statuses from the report's counts: ``unmeasured`` when the
    log could not be read, ``warn`` when a call was refused, ``ok`` only
    when the log reads and no refusal stands in it."""
    if rep.get("events") == "unreadable":
        summary = next(text for cause, text in rows if cause == "log")
        return Line("origin.report.refused", "unmeasured", summary, data=data)
    if not rep.get("refused") and not rep.get("newest"):
        return Line(
            "origin.report.refused",
            "ok",
            "no call was refused in the two newest days",
            data=data,
        )
    summary = " ".join(text for cause, text in rows if cause in ("refused", "newest"))
    newest = rep.get("newest") or {}
    return Line(
        "origin.report.refused",
        "warn",
        summary,
        fix=str(newest.get("start", "") or ""),
        data=data,
    )


def _launches_line(rows: list, rep: dict, data: dict, session: str) -> Line:
    """The session's launches (3.4): ``warn`` while the session holds an
    unread launch (ORCH-114), ``ok`` at a record with none and nothing
    refused about it, ``unmeasured`` at an unread record, ``skipped``
    without a marker."""
    row = rep.get("launches")
    if not session or not isinstance(row, dict):
        return Line("origin.report.launches", "skipped", _NO_MARKER, data=data)
    if row.get("state") != "read":
        summary = next(text for cause, text in rows if cause == "launches")
        return Line("origin.report.launches", "unmeasured", summary, data=data)
    unread = int(row.get("unread") or 0)
    recorded = int(row.get("recorded") or 0)
    if recorded == 0 and unread == 0:
        return Line(
            "origin.report.launches",
            "ok",
            "this session recorded no launch",
            data=data,
        )
    summary = next(text for cause, text in rows if cause == "launches")
    return Line("origin.report.launches", "warn" if unread > 0 else "ok", summary, data=data)


def _events_dir(env):
    """The events directory the invocation's environment resolves, or
    ``None`` — the row reads what the commands read, through the one
    resolver the status ``checks`` verb shares (WR-origin-report-1)."""
    from ..state.status_origin import events_dir_for_reader

    return events_dir_for_reader(None, env.environ, env.root)
