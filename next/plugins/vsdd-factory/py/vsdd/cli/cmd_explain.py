"""``vsdd explain <id>`` and ``vsdd explain --last`` (plan 3.2;
[[command:explain]]).

Answers for one recorded block: the newest ``rule.block`` event with that id,
or, with ``--last``, the newest of all, newest line first. The record is a
view of the event log; nothing is written. An unknown id or no recorded block
is the negative answer (exit 1); a misuse of the arguments or an unreadable
log is a usage error (exit 2, :class:`Refuse`).
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from .dispatch import Command, Refuse, Reply

_SUMMARY = "explain one block by its id, or the most recent block"

#: The record's keys, in plan 3.2's order; a negative answer carries them all
#: too, empty but ``error`` (WR-review: under ``--json`` the negative answer
#: is one record of the same shape, not a bare ``ok``).
_KEYS = (
    "id",
    "at",
    "tool",
    "target",
    "command",
    "agent_type",
    "rule",
    "kind",
    "relax",
    "code",
    "reason",
    "fix",
    "looked",
    "error",
)


def _configure(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("block_id", nargs="?", metavar="<id>", help="the block's id (b-xxxxxx)")
    parser.add_argument(
        "--last", action="store_true", help="the most recent block of this project"
    )


def _run(inv, args: argparse.Namespace) -> Reply:
    if args.last and args.block_id:
        raise Refuse("give one of a block id and --last, not both")
    if not args.last and not args.block_id:
        raise Refuse("give a block id, or --last for the most recent block")

    from ..hooks import main as runner

    directory = runner.events_dir_of(dict(inv.environ), inv.root)
    if directory is None:
        return _negative("")
    wanted = None if args.last else args.block_id
    try:
        # The read is lazy: it happens here, inside the handler, so a file
        # that cannot be opened or listed is the plan's exit 2, never an
        # internal error of the command (plan 3.2, WR-review).
        found, error = _answer(_rule_blocks(directory), wanted)
    except OSError as error:
        raise Refuse(f"cannot read the event log at {directory}: {error}") from error
    if found is None:
        return _negative(error)
    return Reply(ok=True, data=found, text=_render(found, inv.root))


def _negative(error: str) -> Reply:
    """The negative answer: the record's shape with every field empty but
    ``error``, as data (``--json`` prints the whole record) and as text."""
    text = error or "no block is recorded for this project"
    record = dict.fromkeys(_KEYS, "")
    record["error"] = text
    return Reply(ok=False, data=record, text=text)


def _answer(blocks, wanted: str | None) -> tuple[dict | None, str | None]:
    """The newest block for ``wanted`` (``None``: the newest of all), as a
    record of string keys, or ``(None, error)``. ``blocks`` is a lazy
    newest-first stream: the first match ends the read."""
    for event in blocks:
        block_id = str(event.get("id", "") or "")
        if wanted is None or block_id == wanted:
            return _record(event), None
    if wanted is None:
        return None, "no block is recorded for this project"
    return (
        None,
        f"no block {wanted} is recorded for this project; vsdd explain --last "
        "shows the most recent block",
    )


def _rule_blocks(directory: Path):
    """The ``rule.block`` events of the log, newest line first, one daily file
    at a time — the read stops at the first block the caller wants, not after
    the whole log. Lines that are not objects of the right type are skipped,
    and each line is decoded on its own with ``errors="replace"``: one
    non-UTF-8 byte costs its line, never the command. A directory that exists
    but cannot be read raises ``OSError``: the caller's exit 2."""
    if not directory.is_dir():
        if directory.exists():
            raise OSError(f"{directory} is not a directory")
        return iter(())
    return _blocks_newest_first(directory)


def _blocks_newest_first(directory: Path):
    # Scanned with os.scandir, not Path.glob: glob swallows a listing fault
    # and answers as if the directory were empty, while the plan says an
    # unreadable log is a refusal (plan 3.2, WR-review).
    with os.scandir(directory) as entries:
        days = sorted(
            (
                Path(entry.path)
                for entry in entries
                if entry.name.endswith(".jsonl") and entry.is_file()
            ),
            reverse=True,
        )
    for day in days:
        with day.open(encoding="utf-8", errors="replace") as handle:
            for line in reversed(handle.readlines()):
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if isinstance(event, dict) and event.get("type") == "rule.block":
                    yield event


def _record(event: dict) -> dict:
    """One block as the record ``vsdd explain`` answers with: every key a
    string, whatever the log line held."""
    from ..hooks import registry
    from ..hooks.model import relax_class

    rule = str(event.get("rule", "") or "")
    entry = next((row for row in registry.RULES if row.id == rule), None)
    if rule == "runner":
        kind, relax = "runner", "runner"
    elif entry is not None:
        kind = entry.kind
        relax = relax_class(entry)
    else:
        kind, relax = "unknown", "unknown"
    record = {
        "id": str(event.get("id", "") or ""),
        "at": _when(event.get("ts", "")),
        "tool": str(event.get("tool", "") or ""),
        "target": str(event.get("target", "") or ""),
        "command": str(event.get("command", "") or ""),
        "agent_type": str(event.get("agent_type", "") or ""),
        "rule": rule,
        "kind": kind,
        "relax": relax,
        "code": str(event.get("code", "") or ""),
        "reason": str(event.get("reason", "") or ""),
        "fix": str(event.get("fix", "") or ""),
        "looked": str(event.get("looked", "") or ""),
        "error": "",
    }
    return record


def _when(ts) -> str:
    """The event's ``ts`` (ISO 8601 UTC, milliseconds) as
    ``YYYY-MM-DD HH:MM:SS``; D6: ``explain`` prints UTC."""
    text = str(ts or "")
    if len(text) >= 19 and text[10] in ("T", " "):
        return text[:10] + " " + text[11:19]
    return text


def _render(record: dict, root) -> str:
    """The human answer, as the example of [[command:explain]] shows."""
    lines = []
    at = f"{record['at']} UTC" if record["at"] else "(not recorded)"
    what = record["target"] or record["command"]
    if what and root is not None and record["target"]:
        try:
            what = os.path.relpath(record["target"], str(root)).replace(os.sep, "/")
        except ValueError:
            what = record["target"]
    lines.append(
        f"Blocked: {record['tool'] or '(not recorded)'} of "
        f"{what or '(not recorded)'} by {record['agent_type'] or 'the main session'} at {at}"
    )
    rule = record["rule"]
    if record["relax"] == "runner":
        lines.append(f"Rule:    {rule} (the hook runner itself)")
    elif record["relax"] == "unknown":
        lines.append(f"Rule:    {rule or '(not recorded)'} (not a rule of this plugin version)")
    else:
        relaxing = {
            "locked": "locked",
            "fixed": "cannot be relaxed",
            "tunable": f"can be relaxed in [hooks.rules.{rule}]",
        }[record["relax"]]
        lines.append(f"Rule:    {rule} ({record['kind']}, {relaxing})")
    lines.append(f"Why:     {record['reason'] or '(not recorded)'}")
    if record["fix"]:
        lines.append(f"Fix:     {record['fix']}")
    if record["looked"]:
        lines.append(f"Looked at: {record['looked']}")
    return "\n".join(lines)


COMMANDS = (
    Command(words=("explain",), summary=_SUMMARY, run=_run, configure=_configure,
            needs="initialised"),
)
