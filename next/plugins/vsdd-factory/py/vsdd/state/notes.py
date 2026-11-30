"""The note store (records/notes.md; plan widen/wave-2/status.md 3.4).

``notes.json`` at the state root; tracked. Up to five notes a person asked to
keep, each free text of at most 200 characters; the oldest is dropped. A new
note longer than the limit is refused, not cut (D8), and so is one the event
redactor would change — notes are pushed, so a secret must not ride in one.

``vsdd note`` does not flush (topics/state-commits.md); the next checkpoint
pushes the file like any tracked record.
"""

from __future__ import annotations

from .cycles import read_notes
from .store import (
    StoreRefused,
    locked,
    now as now_stamp,
    root_of,
    write_record,
)

__all__: list[str] = []  # the facade lists only state-api names

#: A note is at most this many characters; a longer one is refused.
NOTE_MAX = 200
#: The newest notes a list shows and the store keeps.
NOTES_KEEP = 5
#: The byte cap of the file, so one flushed note store can never wedge flush.
NOTES_CAP = 6_000


def notes_path(project):
    return root_of(project) / ".factory" / "notes.json"


def _entry(note) -> dict:
    """One note as ``{at, text}``: a plain string (what init and old writes
    stored) reads as ``at`` empty; anything unreadable is shown as text,
    never joined into a path (plan 5.1)."""
    if isinstance(note, dict):
        return {"at": str(note.get("at", "")), "text": str(note.get("text", ""))}
    if isinstance(note, str):
        return {"at": "", "text": note}
    return {"at": "", "text": str(note)}


def _cut(text: str) -> str:
    if len(text) <= NOTE_MAX:
        return text
    return text[: NOTE_MAX - 1] + "…"


def notes_list(project) -> list[dict]:
    """The notes, oldest first, each ``{at, text}``, the newest
    :data:`NOTES_KEEP` of them, a longer text cut to 199 characters and
    ``…`` (the display cuts; the store refuses, D8). A file that does not
    parse raises :class:`~vsdd.state.store.StoreCorrupt`."""
    entries = [_entry(note) for note in read_notes(project)]
    for entry in entries:
        entry["text"] = _cut(entry["text"])
    return entries[-NOTES_KEEP:]


def note_add(project, text: str, *, now: str | None = None) -> dict:
    """Append one note and keep the newest :data:`NOTES_KEEP`; returns the
    stored ``{at, text}``. Refuses ``too_long`` past :data:`NOTE_MAX` and
    ``secret`` when the event redactor would change the text (D8: notes are
    pushed). Reads, decides and writes under ``flush.lock`` (plan 5.2), so
    two processes each keep their note."""
    from ..events import redact

    if not isinstance(text, str) or not text.strip():
        raise StoreRefused("bad_identity", "a note needs text")
    if len(text) > NOTE_MAX:
        raise StoreRefused(
            "too_long",
            f"shorten the note to {NOTE_MAX} characters (it has {len(text)}) and "
            "run the same command again",
        )
    if redact(text) != text:
        raise StoreRefused(
            "secret",
            "the note would carry a secret; redact it and run the same command again",
        )
    stamp = now or now_stamp()
    path = notes_path(project)
    with locked(project, "flush.lock"):
        stored = [ _entry(note) for note in read_notes(project) ]
        stored.append({"at": stamp, "text": text})
        kept = stored[-NOTES_KEEP:]
        write_record(path, {"notes": kept}, cap=NOTES_CAP, schema="notes")
    return {"at": stamp, "text": text}
