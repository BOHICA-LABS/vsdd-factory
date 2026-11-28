"""The notification of an opened decision (plan survey-plan.md 3.5; D12;
finding P3COV-06). ``CHANNELS`` names the built channels; ``github-issue``
answers ``notify.failed`` until delivery-pr's host module grows the
operation (D33-18)."""

from __future__ import annotations

import subprocess
import sys

from ..store import root_of

__all__ = ["CHANNELS", "NOTIFY_TIMEOUT", "notify"]

#: The built channels (D12): ``command`` runs ``notify.command`` detached.
CHANNELS = {"command"}

#: Seconds the worker lets the command run.
NOTIFY_TIMEOUT = 60


def notify(root, opened: dict, *, session: str = "") -> None:
    """Send one notification for the opened decision. Never raises: a
    failure is the ``notify.failed`` event, never silent. The events
    directory is resolved before the worker starts; without one the worker
    would exit in silence, so the failure is logged here instead
    (WR-survey-plan-19)."""
    root = root_of(root)
    try:
        channel, command = _channel(root)
    except Exception as exc:
        _failed(root, session, opened, f"the notify channel cannot be read: {exc}")
        return
    if channel == "none":
        return
    if channel not in CHANNELS:
        _failed(root, session, opened, f"the notify channel {channel!r} is not built yet")
        return
    if not command:
        _failed(root, session, opened, "notify.channel is 'command' and notify.command is empty")
        return
    events_dir = _events_dir(root)
    if not events_dir:
        _failed(root, session, opened,
                "the events directory cannot be resolved; the worker would log nothing")
        return
    packet_path = str(opened.get("packet", "") or _packet_path(root, opened))
    try:
        worker = _worker_script()
        environ = _environ(root, opened, packet_path, session, events_dir)
        subprocess.Popen(
            [sys.executable, "-B", str(worker), command],
            env=environ, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, start_new_session=True,
        )
    except Exception as exc:
        _failed(root, session, opened, f"the notify worker could not start: {exc}")


def _events_dir(root) -> str:
    """The events directory the worker will log to, resolved before the
    worker starts (WR-survey-plan-19); empty when it cannot be determined."""
    try:
        from ...events import events_dir_for

        return str(events_dir_for(root))
    except Exception:
        return ""


def _worker_script():
    """The worker script this package ships."""
    from pathlib import Path

    return Path(__file__).resolve().parent / "notify_worker.py"


def _channel(root) -> tuple[str, str]:
    from ...config import load

    config = load(root / ".factory" / "factory.toml")
    table = config.data.get("notify") or {}
    return (
        str(table.get("channel", "none") or "none"),
        str(table.get("command", "") or ""),
    )


def _environ(root, opened: dict, packet_path: str, session: str,
             events_dir: str) -> dict:
    """The four ``VSDD_DECISION_*`` variables in the worker's environment,
    never in the command text (D12; tables/environment.toml). The events
    directory is resolved by the caller, before the worker starts."""
    import os

    environ = dict(os.environ)
    environ["VSDD_DECISION_ID"] = str(opened.get("id", ""))
    environ["VSDD_DECISION_KIND"] = str(opened.get("kind", ""))
    environ["VSDD_DECISION_SUMMARY"] = str(opened.get("summary", ""))
    environ["VSDD_DECISION_PACKET"] = packet_path
    if events_dir:
        environ["VSDD_EVENTS_DIR"] = events_dir
    environ["VSDD_NOTIFY_SESSION"] = session
    return environ


def _packet_path(root, opened: dict) -> str:
    from ..cycles import cycle_dir
    from ..store import safe_segment

    try:
        cycle = str(opened.get("_cycle", "") or "")
        ident = str(opened.get("id", ""))
        safe_segment(ident)
        return str(cycle_dir(root, cycle) / "decisions" / f"{ident}.md")
    except Exception:
        return ""


def _failed(root, session: str, opened: dict, detail: str) -> None:
    """The loud failure: logged, never raised (5.1). When the events
    directory cannot be resolved, the default location stands in — the
    log line itself must not go missing (WR-survey-plan-19)."""
    try:
        from pathlib import Path

        from ...events import EventLog, events_dir_for

        try:
            where = events_dir_for(root)
        except Exception:
            where = Path(root) / ".factory" / "local" / "events"
        EventLog(where, session or "unknown").log(
            "notify.failed",
            severity="warn",
            decision=str(opened.get("id", "")),
            detail=detail,
        )
    except Exception:
        pass
