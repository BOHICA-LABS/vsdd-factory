"""``vsdd note`` (commands/note.md; plan widen/wave-2/status.md 3.4).

Adds a note a person asked to keep to ``notes.json``. Refuses a note longer
than 200 characters and one the redactor would change; never flushes.
"""

from __future__ import annotations

import argparse
import re

from ..cli.dispatch import Command, Reply, Refuse
from . import notes
from .store import StoreBusy, StoreCorrupt, StoreRefused

_SUMMARY = "add a note a person asked to keep to notes.json (at most 200 characters)"


def configure(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("text", nargs="+", help="the note, as one quoted argument")


def run(inv, args) -> Reply:  # noqa: ARG001 - the invocation is unused
    text = re.sub(r"\s+", " ", " ".join(args.text)).strip()
    if not text:
        raise Refuse("a note needs text: vsdd note '<text>'")
    before = _safe_list(inv)
    data = {"note": None, "kept": len(before), "dropped": 0, "error": ""}
    try:
        stored = notes.note_add(inv.root, text)
    except StoreRefused as exc:
        data["error"] = str(exc)
        return Reply(ok=False, data=data)
    except (StoreCorrupt, StoreBusy) as exc:
        raise Refuse(str(exc)) from exc
    data["note"] = stored
    after = _safe_list(inv)
    data["kept"] = len(after)
    data["dropped"] = max(len(before) + 1 - len(after), 0)
    return Reply(data=data)


def _safe_list(inv) -> list[dict]:
    try:
        return notes.notes_list(inv.root)
    except StoreCorrupt:
        return []


COMMANDS = (
    Command(words=("note",), summary=_SUMMARY, run=run, configure=configure, needs="mounted"),
)
