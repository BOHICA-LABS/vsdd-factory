"""The ``session-briefing`` rule ([[rule:session-briefing]]; plan
widen/wave-2/status.md 3.6, D6).

Composes and prints the session briefing at every ``SessionStart``: the
state design's briefing, computed from the records, then the two standing
lines, first of the runner lines, and the runner lines of decision D6 — the
four each only when there is something to say. A subagent receives nothing.
Fails open: a fault is the runner's announcement, never a blocked session
start.
"""

from __future__ import annotations

import time

from ..hooks.model import (
    EVENT_COMPACTION_FLUSH_FAILED,
    EVENT_COMPACTION_START,
    EVENT_SESSION_END,
    Context,
)

__all__ = ["EVENT_COMPACTION_DONE", "EVENT_SESSION_START", "RULE_CEILING", "check"]

#: The rule's own hard ceiling (plan 3.6; the briefing's part is 1,200
#: characters and 12 lines before the rule ever sees it).
RULE_CEILING = 2_000

#: The events this rule logs, its two module constants (plan 3.6).
EVENT_SESSION_START = "session.start"
EVENT_COMPACTION_DONE = "compaction.done"

_ANOTHER_SESSION_WINDOW = 30 * 60

#: The standing lines (ORCH-592, ORCH-670): the plugin tells a main session
#: these two and nothing else that stands at every start. First of the runner
#: lines, so the rule's ceiling — cutting from the bottom — never cuts them:
#: the briefing's own part is capped at 1,200 characters, far under the
#: ceiling both lines fit in.
_STANDING = (
    "This session does no step's work by hand, changes nothing of the plugin "
    "and commits nothing for a story under way: it tells the person."
)

#: The second standing line (ORCH-670): of a run that ended, the session says
#: what its result says — no count and no claim of its own about other stories
#: or the wave, whose truth in a team belongs to the result alone.
_STANDING_RESULT = (
    "When a run ends, tell the person what its result says and its next "
    "command; add no count or claim about other stories or the wave."
)

#: The bound on the another-session line's id (finding ORCH-1234): the
#: ceiling cuts whole lines from the bottom, and the session id the event log
#: holds can be of any length, so an unbounded id would push that line and the
#: lines after it out of the briefing in the longest world. The first 40
#: characters stand, with a word that the id was cut; every id Claude Code
#: gives (36 characters) is shown whole, byte for byte as before. The bound is
#: on the line alone: the comparison that finds the other session reads the id
#: whole.
_ID_SHOWN = 40
_ID_CUT = "… (cut)"

#: The bound on the failed-flush line's error (finding
#: co-final-product-198-C1-1): the ceiling cuts whole lines from the bottom,
#: and an unbounded error — ``<type>: <message>`` or the flush's own text,
#: which can carry git's stderr — would push that line and the lines after it
#: out of the briefing in the longest world (the briefing at its cap and every
#: D6 line present). With the first 200 characters kept, that world joins to
#: about 1,960 characters and the ceiling's cut from the bottom takes no line
#: it did not already take before the second standing line landed. The cut's
#: words say where the error is whole — the event log's file, which holds it
#: whole; no command of the product prints it (ORCH-1241).
_ERROR_SHOWN = 200
_ERROR_CUT = "… (cut; whole in the event log)"


def check(ctx, cfg):  # noqa: ARG001 - cfg is the rule's tuning table
    """One ``SessionStart``: the briefing, the two standing lines, then D6's
    four lines, joined and cut at :data:`RULE_CEILING` on a line boundary. ``None``
    for a subagent. A briefing that raises reaches the runner: its
    ``fail=open`` answer is the core's fallback, never a swallowed fault and
    an empty session start (finding WR-status-5)."""
    if ctx.agent_id:
        return None
    source = str(ctx.raw.get("source", "") or "")
    text = _briefing_text(ctx, source)
    lines = [text] if text else []
    lines.extend(_runner_lines(ctx, source))
    return Context(_ceiling("\n".join(lines)))


def _briefing_text(ctx, source: str) -> str:
    from ..hooks import main
    from ..state.status_report import briefing

    return briefing(
        ctx.root,
        ctx.session_id,
        source,
        events_dir=main.events_dir_of(ctx.env, ctx.root),
    )


def _ceiling(text: str) -> str:
    """Cut at :data:`RULE_CEILING` on a line boundary, from the bottom."""
    if len(text) <= RULE_CEILING:
        return text
    lines = text.splitlines()
    out: list[str] = []
    used = 0
    for line in lines:
        if used + len(line) + 1 > RULE_CEILING and out:
            break
        out.append(line)
        used += len(line) + 1
    return "\n".join(out)


def _runner_lines(ctx, source: str) -> list[str]:
    """The two standing lines, then D6's four lines, each only when there is
    something to say."""
    lines: list[str] = [_STANDING, _STANDING_RESULT]
    events_dir = _events_dir(ctx)
    recent: list[dict] = []
    if events_dir is not None:
        try:
            from ..state.status_report import recent_events

            recent = recent_events(events_dir)
        except Exception:
            recent = []
    scope = _auto_allow_scope(ctx)
    if scope:
        lines.append(f"The auto-allow scope is {scope}.")
    other = _another_session(recent, str(ctx.session_id or ""))
    if other:
        shown_other = other
        if len(shown_other) > _ID_SHOWN:
            shown_other = shown_other[:_ID_SHOWN] + _ID_CUT
        lines.append(
            "Another session started in this project under 30 minutes ago and has "
            f"not ended (session {shown_other})."
        )
    flush_failed = _flush_failed(recent, str(ctx.session_id or ""))
    if flush_failed:
        shown = flush_failed
        if len(shown) > _ERROR_SHOWN:
            shown = shown[:_ERROR_SHOWN] + _ERROR_CUT
        lines.append(
            f"The state flush before the last compaction failed ({shown}); "
            "tell the person. The next checkpoint flushes."
        )
    logged = ctx.log(EVENT_SESSION_START, "info", source=source)
    if not logged:
        lines.append("The event log is not writable.")
    if source == "compact":
        ctx.log(EVENT_COMPACTION_DONE, "info", trigger=_compaction_trigger(recent, str(ctx.session_id or "")))
    return lines


def _events_dir(ctx):
    try:
        from ..hooks import main

        return main.events_dir_of(ctx.env, ctx.root)
    except Exception:
        return None


def _auto_allow_scope(ctx) -> str:
    """The configured scope of the ``auto-allow`` rule, when it is not
    ``off`` and reads (D6's first line)."""
    try:
        project = ctx.project
        if project is None:
            return ""
        rules = project.config.get("hooks", "rules") or {}
        options = rules.get("auto-allow")
        scope = options.get("scope", "off") if isinstance(options, dict) else "off"
        return str(scope) if scope and scope != "off" else ""
    except Exception:
        return ""


def _recent_of(recent: list[dict], kind: str) -> list[dict]:
    return [event for event in recent if str(event.get("type", "")) == kind]


def _another_session(recent: list[dict], own_session: str) -> str:
    """The session id of another session whose ``session.start`` is under 30
    minutes old with no ``session.end`` after it (D6's second line). Our own
    session is never another session."""
    now = time.time()
    starts: dict[str, float] = {}
    for event in _recent_of(recent, EVENT_SESSION_START):
        session = str(event.get("session_id", "") or "")
        if not session or session == own_session:
            continue
        stamp = _stamp(event)
        earlier = starts.get(session)
        if earlier is None or stamp > earlier:
            starts[session] = stamp
    for event in _recent_of(recent, EVENT_SESSION_END):
        session = str(event.get("session_id", "") or "")
        if session in starts and _stamp(event) >= starts[session]:
            del starts[session]
    for session, stamp in starts.items():
        if session and 0 < now - stamp < _ANOTHER_SESSION_WINDOW:
            return session
    return ""


def _flush_failed(recent: list[dict], own_session: str) -> str:
    """The error of a ``compaction.flush_failed`` after this session's last
    ``compaction.start`` (D6's third line; the compaction rule logs it).
    Both kinds are read for this session's id only (finding WR-status-5):
    another session's failed flush is not this session's news. The caller
    bounds what the line shows to :data:`_ERROR_SHOWN`."""
    last_start = 0.0
    for event in _recent_of(recent, EVENT_COMPACTION_START):
        if str(event.get("session_id", "") or "") != own_session:
            continue
        stamp = _stamp(event)
        if stamp > last_start:
            last_start = stamp
    for event in _recent_of(recent, EVENT_COMPACTION_FLUSH_FAILED):
        if str(event.get("session_id", "") or "") != own_session:
            continue
        if _stamp(event) >= last_start and last_start > 0:
            return str(event.get("error", "") or "the flush did not finish")
    return ""


def _compaction_trigger(recent: list[dict], own_session: str) -> str:
    """The trigger of the newest ``compaction.start`` of this session, else
    empty."""
    best = (0.0, "")
    for event in _recent_of(recent, EVENT_COMPACTION_START):
        if str(event.get("session_id", "") or "") != own_session:
            continue
        stamp = _stamp(event)
        if stamp >= best[0]:
            best = (stamp, str(event.get("trigger", "") or ""))
    return best[1]


def _stamp(event: dict) -> float:
    from ..state.store import parse_time

    return parse_time(str(event.get("ts", "") or ""))
