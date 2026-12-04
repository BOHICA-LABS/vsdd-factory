"""The status section ``rule-errors`` (plan widen/wave-2/survey-story.md
3.3; HC-3, hook-core's finding WB-hook-core-5): the rules whose
``rule.error`` events repeat.

A rule is repeated at :data:`RULE_ERROR_REPEATS` ``rule.error`` events in
the two newest daily event files (D5): one failure is the block's own
message; a repeating one is a crash loop the briefing must name. File reads
only: the events are read, never written, and any line that is no JSON
object, an event of another type, a ``rule.error`` without a rule and a
``rule.error`` whose ``ts`` is no event stamp are skipped (5.4); the events
feed a notice, no grant. What a counted event's fields carry reaches the
problem only through the composed, printable text (WR-survey-story-16).
"""

from __future__ import annotations

import os
import re

#: The events a rule needs before this section speaks (plan D5): one is the
#: block's own message, three are a pattern.
RULE_ERROR_REPEATS = 3

_LAST_ERROR_CHARS = 120

#: The rule-id grammar of ``hooks/registry.py`` (HD1: a rule is one module
#: ``vsdd/rules/<id with underscores>.py``, so an id names like a module):
#: an event whose ``rule`` is no such string names no shipped rule and is
#: skipped (WR-survey-story-16).
_RULE_ID = re.compile(r"[a-z][a-z0-9_\-]*")

__all__: list[str] = []  # the facade lists only state-api names


def problems(root, obj) -> list[dict]:
    """One problem per rule with :data:`RULE_ERROR_REPEATS` or more
    ``rule.error`` events in the two newest daily files. Each rule's events
    are ordered by ``ts``, oldest first: the last error is the newest
    event's detail, cut to 120 characters, and ``since`` names the day of
    the oldest counted event (WR-survey-story-4). Only events whose ``ts``
    matches the event stamp grammar (:data:`events.TS_READ_RE`) are counted
    (WR-survey-story-16), so the day of the oldest counted event is a date.
    The events come from the directory the report resolved (``obj``'s
    ``_events_dir``, WR-survey-story-14), or the process environment's when
    the row is called directly."""
    from ..events import TS_READ_RE, events_dir_of
    from ..hooks.main import quarantine_fix
    from ..hooks.model import EVENT_RULE_ERROR
    from . import status_report
    from .store import root_of

    root = root_of(root)
    directory = obj.get("_events_dir")
    if directory is None:
        try:
            directory = events_dir_of(os.environ, root)
        except Exception:
            return []
    try:
        events = status_report.recent_events(directory)
    except Exception:
        return []  # an unreadable event directory is the core's ``unreadable``
    counted: dict[str, list[dict]] = {}
    for event in events:
        if event.get("type") != EVENT_RULE_ERROR:
            continue
        rule = event.get("rule", "")
        if not isinstance(rule, str) or not _RULE_ID.fullmatch(rule):
            continue
        stamp = event.get("ts", "")
        if not isinstance(stamp, str) or not TS_READ_RE.fullmatch(stamp):
            continue
        counted.setdefault(rule, []).append(event)
    found = []
    for rule in sorted(counted):
        items = sorted(counted[rule], key=lambda event: str(event.get("ts", "")))
        if len(items) < RULE_ERROR_REPEATS:
            continue
        last = items[-1]
        detail = str(last.get("detail", "") or "")[:_LAST_ERROR_CHARS]
        day = items[0]["ts"][:10]
        text = (
            f"the rule {rule} failed {len(items)} times since {day}: "
            f"its last error was {detail}"
        )
        # One rule over the composed text, not one guard per field
        # (WR-survey-story-16): whatever any event field carried, the line
        # the briefing prints is printable and on one line.
        found.append(
            {
                "code": "rule_errors",
                "rule": rule,
                "text": _one_line(text),
                "fix": _one_line(quarantine_fix(rule)),
            }
        )
    return found


def brief(obj, session_id: str) -> list[tuple[str, str]]:
    """The briefing's one line naming the rules with repeated errors
    (HC-3), empty when none; the problem lines carry the details. The ids
    are the problems' ``rule`` field, the value the row counted under
    (WR-survey-story-4), never a re-reading of the text."""
    rules = sorted(
        str(problem["rule"])
        for problem in obj.get("problems", [])
        if problem.get("code") == "rule_errors" and problem.get("rule")
    )
    if not rules:
        return []
    return [("problems", "Rules failing repeatedly: " + ", ".join(rules))]


def _one_line(text: str) -> str:
    """The composed problem text on one line: control characters and
    separators — a newline among them, and event text can carry anything a
    tool call printed — collapse to a space, so no line of the briefing is
    forged from an event (WR-survey-story-16)."""
    return "".join(char if char.isprintable() else " " for char in text)


#: The one public name of the flattener: the ``origin`` section's problems
#: ride in the same briefing lines (plan widen/wave-4/origin-report.md 3.3),
#: and no copy of the loop is written.
one_line = _one_line
