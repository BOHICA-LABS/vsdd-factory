"""``vsdd driver on | pause <decision> | off`` (commands/driver-on.md,
driver-pause.md, driver-off.md; plan widen/wave-2/status.md 3.5, D9).

Marks the driver active for this session, paused at a decision, or clears
the flag. ``on`` and ``pause`` need the caller marker's session; ``off``
works from a terminal too (a person ends the loop by hand).
"""

from __future__ import annotations

import argparse
import shlex

from ..cli.dispatch import Command, Reply, Refuse
from . import driver
from .callers import caller
from .decisions import decision_status, resolve_decision
from .store import StoreRefused

_SUMMARY = "steer the driver loop: on, pause <decision>, off"


def configure(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("action", choices=("on", "pause", "off"))
    parser.add_argument("decision", nargs="?", default="", help="the decision pause stops at")


def run(inv, args) -> Reply:
    if args.action in ("on", "pause"):
        return _set(inv, args)
    changed = driver.driver_clear(inv.root)
    return Reply(
        data={
            "driver": {"state": "off", "at": "", "session": ""},
            "changed": changed,
            "error": "",
        }
    )


def _set(inv, args) -> Reply:
    session = _session_of(inv, _spoken_line(args))
    previous = _safe_read(inv)
    if args.action == "pause":
        if not args.decision:
            raise Refuse("driver pause needs the decision's id")
        try:
            _open_or_raise(inv.root, args.decision)
        except StoreRefused:
            return Reply(
                ok=False,
                data={
                    "driver": previous,
                    "changed": False,
                    "error": f"no open decision {args.decision}; vsdd status lists them",
                },
            )
        flag = driver.driver_set(inv.root, "paused", session=session, at=args.decision)
    else:
        flag = driver.driver_set(inv.root, "on", session=session)
    changed = (
        previous.get("state") != flag.get("state")
        or previous.get("at") != flag.get("at")
        or previous.get("session") != flag.get("session")
    )
    return Reply(data={"driver": flag, "changed": changed, "error": ""})


def _open_or_raise(root, decision: str) -> None:
    resolve_decision(root, decision)
    if decision_status(root, decision) != "open":
        raise StoreRefused("unknown", "the decision is settled")


def _spoken_line(args) -> str:
    """The driver line as the caller typed it, spelled out for the refusal
    (ORCH-530): a session runs that one line again, alone. The id is spelled
    as one shell word (shlex.quote, fix-joined-tool-line-C1-1), so the line
    parses whatever the caller passed; a line break inside an id is folded
    away, to keep the refusal one line; an id that holds a backtick would
    end the message's own quoting (fix-joined-tool-line-C1-1 part 2), so the
    line names the placeholder instead of the word."""
    if args.action == "pause":
        if args.decision:
            word = shlex.quote(" ".join(args.decision.split()))
            if "`" in word:
                return "vsdd driver pause <decision id>"
            return f"vsdd driver pause {word}"
        return "vsdd driver pause <decision id>"
    return "vsdd driver on"


def _session_of(inv, line: str) -> str:
    if not inv.caller_key:
        if inv.stdin_tty:
            raise Refuse(
                "this call carried no caller marker: the driver is switched from "
                "inside a session (/vsdd-factory:drive there), not from a terminal"
            )
        raise Refuse(
            "this call carried no caller marker: the line was not run as one Bash "
            "call that holds that line and nothing else (joined with another "
            "command, piped, redirected or put behind a cd, it passes the hooks "
            "unmarked), or the hooks are off for this session; run "
            f"`{line}` again as one Bash call that holds that line and nothing else"
        )
    marker = caller(inv.caller_key, project=inv.root)
    session = (marker or {}).get("session_id", "")
    if not session:
        raise Refuse("the caller marker carries no session id; hooks must be active")
    return session


def _safe_read(inv) -> dict:
    try:
        return driver.driver_read(inv.root)
    except Exception:
        return {"state": "off", "at": "", "session": ""}


COMMANDS = (
    Command(words=("driver",), summary=_SUMMARY, run=run, configure=configure, needs="initialised"),
)
