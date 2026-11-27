"""The pure computations behind every ``vsdd events`` query (commands/events.md 3.1).

Functions here take a :class:`vsdd.observe.log.Log` and return plain data; the
command module turns a reply into output. Nothing here reads files, the clock
or the environment, so every row is testable by construction.

Field subsets: ``E`` = ``ts, type, severity, rule, code``; ``A`` =
``session_id, agent_type, agent_id, start``. A missing field is ``null``.
Counts and orders follow D3: count descending, then ``rule``, then ``code``.
"""

from __future__ import annotations

from collections import Counter

from ..hooks.model import (
    EVENT_RULE_ADVISE,
    EVENT_RULE_BLOCK,
    EVENT_RULE_ERROR,
    EVENT_RULE_TIMEOUT,
    EVENT_RULE_WOULD_BLOCK,
)
from ..state.store import parse_time
from .log import Log

__all__ = [
    "AGENT_START",
    "AGENT_STOP",
    "PR_CREATED",
    "PR_MERGED",
    "top",
    "recent",
    "grep",
    "rules",
    "stats",
    "reasons",
    "replay",
    "session_list",
    "report",
    "durations",
    "summary",
    "open_rows",
    "percentile",
    "pair",
    "counts_of",
]

#: The event types this package answers about. ``agent.start`` and
#: ``agent.stop`` are written by the lifecycle hook ([[rule:lifecycle-log]]);
#: the names tie to ``H/model.py``'s constants there. ``pr.created`` and
#: ``pr.merged`` are tied to [[table:event-types]] by the type-table scan
#: (T14).
AGENT_START = "agent.start"
AGENT_STOP = "agent.stop"
PR_CREATED = "pr.created"
PR_MERGED = "pr.merged"

#: The rule outcomes, one name each — the model's constants, never literals
#: here (plan 4).
OUTCOMES = (EVENT_RULE_BLOCK, EVENT_RULE_WOULD_BLOCK, EVENT_RULE_ADVISE, EVENT_RULE_ERROR, EVENT_RULE_TIMEOUT)
_OUTCOME_ERRORS = (EVENT_RULE_ERROR, EVENT_RULE_TIMEOUT)

_E_KEYS = ("ts", "type", "severity", "rule", "code")
_A_KEYS = ("session_id", "agent_type", "agent_id", "start")


def _e(event: dict) -> dict:
    """The E subset of an event; a missing field is ``null``."""
    return {key: event.get(key) for key in _E_KEYS}


def _a(event: dict) -> dict:
    """The A subset of an event; a missing field is ``null``. ``start`` is
    the event's own ``ts``."""
    return {
        "session_id": event.get("session_id"),
        "agent_type": event.get("agent_type"),
        "agent_id": event.get("agent_id"),
        "start": event.get("ts"),
    }


def _count_order(item: tuple) -> tuple:
    """Count descending, then ``rule``, then ``code`` (D3's order) for a
    ``((rule, code), count)`` item."""
    (rule, code), count = item
    return (-count, rule or "", code or "")


def counts_of(log: Log) -> dict:
    """D3's counts over one window: the four rule outcomes and the distinct
    ``code`` and ``rule`` tallies. ``codes`` runs over ``rule.block``,
    ``rule.would_block`` and ``rule.advise`` only — a ``rule.error`` or
    ``rule.timeout`` code (the runner logs one) is not a block code."""
    blocks = would_blocks = advice = errors = 0
    codes: set = set()
    rules: set = set()
    for event in log.events:
        rule = event.get("rule")
        kind = event.get("type")
        if kind == EVENT_RULE_BLOCK:
            blocks += 1
        elif kind == EVENT_RULE_WOULD_BLOCK:
            would_blocks += 1
        elif kind == EVENT_RULE_ADVISE:
            advice += 1
        elif kind in _OUTCOME_ERRORS:
            errors += 1
        else:
            continue
        if kind in OUTCOMES[:3] and event.get("code"):
            codes.add(event["code"])
        if rule:
            rules.add(rule)
    return {
        "blocks": blocks,
        "would_blocks": would_blocks,
        "advice": advice,
        "errors": errors,
        "codes": len(codes),
        "rules": len(rules),
    }


def top(log: Log, limit: int = 10) -> dict:
    """The most frequent block codes and rules over ``rule.block``."""
    code_counts: Counter = Counter()
    rule_counts: Counter = Counter()
    for event in log.events:
        if event.get("type") != EVENT_RULE_BLOCK:
            continue
        rule = event.get("rule")
        code = event.get("code")
        code_counts[(rule, code)] += 1
        rule_counts[rule] += 1
    codes = [
        {"count": count, "code": code, "rule": rule}
        for (rule, code), count in sorted(code_counts.items(), key=_count_order)[:limit]
    ]
    rules_out = [
        {"count": count, "rule": rule}
        for rule, count in sorted(
            rule_counts.items(), key=lambda item: (-item[1], item[0] or "")
        )[:limit]
    ]
    return {"codes": codes, "rules": rules_out}


def recent(log: Log, limit: int = 10, severity: str | None = None, type_: str | None = None) -> dict:
    """The last ``limit`` events, each as ``E`` plus ``session_id``."""
    rows = []
    for event in log.events:
        if severity is not None and event.get("severity") != severity:
            continue
        if type_ is not None and event.get("type") != type_:
            continue
        rows.append({**_e(event), "session_id": event.get("session_id")})
    return {"rows": rows[-limit:]}


def grep(log: Log, code: str, limit: int = 50) -> dict:
    """The last ``limit`` whole events whose ``code`` equals ``code``."""
    rows = [event for event in log.events if event.get("code") == code]
    return {"rows": rows[-limit:]}


def rules(log: Log) -> dict:
    """One row per rule seen: each rule outcome's count over the window."""
    counted: dict[str, Counter] = {}
    for event in log.events:
        kind = event.get("type")
        if kind not in OUTCOMES:
            continue
        rule = event.get("rule")
        if rule is None:
            continue
        counted.setdefault(rule, Counter())[kind] += 1
    rows = [
        {
            "rule": rule,
            "block": counter[EVENT_RULE_BLOCK],
            "would_block": counter[EVENT_RULE_WOULD_BLOCK],
            "advise": counter[EVENT_RULE_ADVISE],
            "error": counter[EVENT_RULE_ERROR],
            "timeout": counter[EVENT_RULE_TIMEOUT],
        }
        for rule, counter in sorted(counted.items())
    ]
    return {"rules": rows}


def stats(log: Log) -> dict:
    """First and last day and D3's counts."""
    first = last = None
    if log.events:
        stamps = [str(event.get("ts")) for event in log.events]
        first = min(stamps)[:10]
        last = max(stamps)[:10]
    return {"first": first, "last": last, **counts_of(log)}


def reasons(log: Log) -> dict:
    """One row per ``(type, severity, rule, code)`` group with its count."""
    group_counts: Counter = Counter()
    for event in log.events:
        group_counts[
            (
                event.get("type"),
                event.get("severity"),
                event.get("rule"),
                event.get("code"),
            )
        ] += 1
    rows = [
        {"count": count, "type": kind, "severity": sev, "rule": rule, "code": code}
        for (kind, sev, rule, code), count in sorted(
            group_counts.items(),
            key=lambda item: (
                -item[1],
                item[0][2] or "",
                item[0][3] or "",
                item[0][0] or "",
                item[0][1] or "",
            ),
        )
    ]
    return {"rows": rows}


def replay(log: Log, session: str | None = None, limit: int = 200) -> dict:
    """One session's activity in order: ``E`` plus ``what``, the first
    ``limit`` rows. With no session, the one whose last event is newest."""
    chosen = session
    if chosen is None:
        newest: dict = {}
        for event in log.events:
            sid = event.get("session_id")
            if sid is None:
                continue
            stamps = newest.get(sid)
            stamp = str(event.get("ts"))
            if stamps is None or stamp > stamps:
                newest[sid] = stamp
        chosen = max(newest, key=lambda key: (newest[key], key)) if newest else None
    rows = []
    for event in log.events:
        if chosen is None or event.get("session_id") != chosen:
            continue
        rows.append({**_e(event), "what": _what(event)})
        if len(rows) >= limit:
            break
    return {"session": chosen, "rows": rows}


def _what(event: dict) -> str:
    """One line saying what happened: the type, then its discriminating
    fields — rule/code for the rule outcomes, the agent for the agent
    lifecycle, the tool event otherwise."""
    kind = str(event.get("type"))
    if kind.startswith("rule."):
        return f"{kind}: {event.get('rule')}/{event.get('code')} ({event.get('severity')})"
    if kind in (AGENT_START, AGENT_STOP):
        return f"{kind}: {event.get('agent_type')} ({event.get('agent_id')})"
    extra = event.get("code") or event.get("event") or event.get("tool")
    return f"{kind}: {extra}" if extra else kind


def session_list(log: Log) -> dict:
    """Every session id with its event count and first and last stamps, and
    the number of events that carry no session at all."""
    gathered: dict[str, list] = {}
    no_session = 0
    for event in log.events:
        sid = event.get("session_id")
        if sid is None:
            no_session += 1
            continue
        gathered.setdefault(sid, []).append(str(event.get("ts")))
    sessions = [
        {
            "session_id": sid,
            "events": len(stamps),
            "first": min(stamps),
            "last": max(stamps),
        }
        for sid, stamps in sorted(gathered.items())
    ]
    return {"sessions": sessions, "no_session": no_session}


def report(log: Log, first, last) -> dict:
    """The Markdown report over ``[first, last]``: the counts, the top ten
    block codes, the count a rule. The window filter is the caller's; this
    counts the events it is given."""
    counted = counts_of(log)
    best = top(log, limit=10)
    per_rule = rules(log)
    lines = [
        "# Factory event report",
        "",
        f"From {first} to {last}: {len(log.events)} events"
        f" ({counted['blocks']} blocks, {counted['would_blocks']} would-blocks,"
        f" {counted['advice']} advice, {counted['errors']} errors).",
        "",
        "## Top block codes",
        "",
    ]
    if best["codes"]:
        for row in best["codes"]:
            lines.append(f"- {row['count']} {row['rule']}/{row['code']}")
    else:
        lines.append("- none")
    lines += ["", "## Blocks a rule", ""]
    if per_rule["rules"]:
        for row in per_rule["rules"]:
            lines.append(
                f"- {row['rule']}: {row['block']} blocks, {row['would_block']} would-blocks,"
                f" {row['advise']} advice, {row['error']} errors, {row['timeout']} timeouts"
            )
    else:
        lines.append("- none")
    lines.append("")
    return {
        "from": str(first),
        "to": str(last),
        "total": len(log.events),
        **counted,
        "markdown": "\n".join(lines),
    }


def pair(events, session: str | None = None, agent: str | None = None) -> tuple[list, int, list]:
    """D4's pairing. Returns ``(rows, unmatched_stops, open_starts)`` where a
    row is ``A`` plus ``stop`` and ``seconds`` and an open start is ``A``.

    A stop pairs with the latest unpaired start of its
    ``(session_id, agent_id)`` key; an event line about an agent whose
    ``agent_id`` is absent or empty is skipped outright.
    """
    unpaired: dict[tuple, list[dict]] = {}
    rows: list[dict] = []
    unmatched = 0
    for event in events:
        kind = event.get("type")
        if kind not in (AGENT_START, AGENT_STOP):
            continue
        agent_id = event.get("agent_id")
        if not agent_id:
            continue
        if session is not None and event.get("session_id") != session:
            continue
        if agent is not None and event.get("agent_type") != agent:
            continue
        key = (event.get("session_id"), agent_id)
        if kind == AGENT_START:
            unpaired.setdefault(key, []).append(event)
            continue
        starts = unpaired.get(key)
        if not starts:
            unmatched += 1
            continue
        start = starts.pop()  # the latest unpaired start of this key
        start_stamp = str(start.get("ts"))
        stop_stamp = str(event.get("ts"))
        seconds = round(parse_time(stop_stamp) - parse_time(start_stamp), 3)
        rows.append(
            {
                **_a(start),
                "stop": stop_stamp,
                "seconds": seconds,
            }
        )
    # Every start left over is open, not one a key.
    open_starts = [
        _a(start) for key in unpaired for start in unpaired[key]
    ]
    return rows, unmatched, open_starts


def durations(
    log: Log, session: str | None = None, agent: str | None = None, limit: int = 50
) -> dict:
    """Agent run times from start and stop pairs (D4)."""
    rows, unmatched, _open = pair(log.events, session=session, agent=agent)
    rows.sort(key=lambda row: (str(row.get("start")), row.get("agent_type") or "", row.get("agent_id") or ""))
    return {"rows": rows[-limit:], "unmatched_stops": unmatched}


def summary(log: Log) -> dict:
    """Durations a type: count, min, percentiles, max and mean."""
    rows, _unmatched, _open = pair(log.events)
    agent_rows: dict[str, list[float]] = {}
    for row in rows:
        agent_rows.setdefault(row.get("agent_type") or "", []).append(float(row["seconds"]))
    out = []
    for agent_type, values in sorted(agent_rows.items()):
        values.sort()
        n = len(values)
        out.append(
            {
                "agent_type": agent_type,
                "n": n,
                "min": values[0],
                "p50": percentile(values, 50),
                "p90": percentile(values, 90),
                "p99": percentile(values, 99),
                "max": values[-1],
                "mean": round(sum(values) / n, 3),
            }
        )
    return {"rows": out}


def open_rows(log: Log) -> dict:
    """Starts with no paired stop: one ``A`` row each."""
    _, _, open_starts = pair(log.events)
    return {"rows": sorted(
        open_starts,
        key=lambda row: (str(row.get("start")), row.get("agent_type") or "", row.get("agent_id") or ""),
    )}


def percentile(values: list[float], p: int) -> float:
    """Of ascending ``values``, the one at index ``(p * (n - 1)) // 100`` (D5)."""
    if not values:
        raise ValueError("percentile of nothing")
    ordered = sorted(values)
    return ordered[(p * (len(ordered) - 1)) // 100]
