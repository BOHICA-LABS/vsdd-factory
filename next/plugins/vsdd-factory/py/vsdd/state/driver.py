"""The driver flag (records/driver-flag.md; plan widen/wave-2/status.md 3.5).

``local/driver.json``; not tracked; cap 500 bytes. ``on``, ``paused`` at a
decision id, or absent — absent reads as ``off`` — and the session. Written
by ``vsdd driver on``, ``vsdd driver pause <decision>`` and ``vsdd driver
off`` for the ``drive`` skill; the briefing reads it (decision D7: the
driver line follows the flag naming this session, not a live run).

No read precedes a write, so no lock guards one: each write is whole (D9).
``on`` and ``pause`` overwrite another session's flag.
"""

from __future__ import annotations

from .store import (
    StoreRefused,
    now as now_stamp,
    read_record,
    root_of,
    write_record,
)

__all__: list[str] = []  # the facade lists only state-api names

#: The byte cap of the file (records/driver-flag.md).
DRIVER_CAP = 500

_OFF = {"state": "off", "at": "", "session": ""}


def driver_path(project):
    return root_of(project) / ".factory" / "local" / "driver.json"


def driver_read(project) -> dict:
    """The flag as ``{state, at, session}``; absent, ``{"off", "", ""}``.
    A file that does not parse or fails its schema raises
    :class:`~vsdd.state.store.StoreCorrupt` naming the path."""
    record = read_record(driver_path(project), "driver-flag")
    if record is None:
        return dict(_OFF)
    return {
        "state": str(record.get("state", "off")),
        "at": str(record.get("at", "")),
        "session": str(record.get("session", "")),
    }


def driver_set(project, state: str, *, session: str, at: str = "", now: str | None = None) -> dict:
    """Write the flag whole: ``{"state", "at", "session", "since"}``, the
    moment it was written in ``since``. Returns what :func:`driver_read`
    answers afterwards."""
    if state not in ("on", "paused"):
        raise StoreRefused("schema_invalid", f"the driver state is on or paused, not {state!r}")
    write_record(
        driver_path(project),
        {"state": state, "at": str(at), "session": str(session), "since": now or now_stamp()},
        cap=DRIVER_CAP,
        schema="driver-flag",
    )
    return driver_read(project)


def driver_clear(project) -> bool:
    """Remove the flag; ``True`` when a file was there (a corrupt one
    included — turning the driver off cleans it up), ``False`` when none."""
    try:
        path = driver_path(project)
    except Exception:
        return False
    existed = path.exists()
    path.unlink(missing_ok=True)
    return existed
