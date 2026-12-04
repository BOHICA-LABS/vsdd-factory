"""The status section ``flags`` and its briefing lines (plan
widen/wave-3/flags-plan.md 3.6; package F1).

Everything here reads the loaded configuration, the memory of the last fill
and the flag departures; nothing writes. The key's compact JSON is bounded
by :data:`FLAGS_BYTES` (RESOLUTIONS-state P8, ``status_team.SYNC_BYTES``'s
twin; the schema is not edited). A variable of ``flags.key_env`` is named
when it is set and not empty in this process's environment — its value is
never printed (config/flags.md, "Keys and local runs").
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .store import root_of

__all__: list[str] = []

#: The bound of the ``flags`` key's compact JSON (RESOLUTIONS-state P8).
FLAGS_BYTES = 1500

_REASON_CHARS = 80
_LINE_CHARS = 160
_STORIES = 20

#: The briefing announces a fill's changes for a day (plan D14).
ANNOUNCE_HOURS = 24


def _key(root) -> dict | None:
    """The ``flags`` key, ``None`` when it answers nothing: flags off with
    no fill to announce (3.6)."""
    from ..config import ConfigError, load
    from ..flags import plan_checks as PC
    from ..flags.fill import memory
    from ..state.gitrun import GitError
    from ..state.store import StoreError

    base = Path(root_of(root))
    try:
        config = load(base / ".factory" / "factory.toml")
    except (ConfigError, OSError, ValueError):
        return None
    data = getattr(config, "data", config)
    flags = data.get("flags") if isinstance(data, dict) else None
    values = flags.get("values", {}) if isinstance(flags, dict) else {}
    # the three states ride at the parse's top level, beside the values
    state = str(flags.get("state", "off")) if isinstance(flags, dict) else "off"
    mem = memory(base)
    fill_view = _fill_view(mem)
    # 3.6: null when off and there is no fill to announce — an announcement
    # older than a day is none (finding WR-flags-plan-22)
    if state == "off" and fill_view is None:
        return None
    try:
        departures = PC.departures(base, _cycle(base))
    except (StoreError, GitError, OSError):
        # the fault itself is the status's unreadable problem (finding
        # WR-flags-plan-19), :func:`problems` names it; the key rides
        # without the stories
        departures = []
    stories = [
        {
            "story": str(one.get("story", "")),
            "departs": str(one.get("departs", "")),
            "flag": str(one.get("flag", "")),
            "reason": str(one.get("reason", ""))[:_REASON_CHARS],
        }
        for one in departures[:_STORIES]
    ]
    key = {
        "state": state,
        "require": str(values.get("require", "")),
        "decision": str(values.get("decision", "") or ""),
        "overrides": [str(one) for one in (flags.get("overrides") or ())][:20],
        "key_env_set": [
            name for name in (values.get("key_env") or ())
            if isinstance(name, str) and os.environ.get(name)
        ],
        "stories": stories,
        "fill": fill_view,
    }
    return _fit(key)


def _fill_view(mem: dict) -> dict | None:
    """The memory's ``announce`` and ``disagree`` while ``announce.at`` is
    under 24 hours old, else ``None`` (plan 3.6, D14)."""
    announce = mem.get("announce")
    if not isinstance(announce, dict) or not announce.get("at"):
        return None
    try:
        at = datetime.fromisoformat(str(announce["at"]).replace("Z", "+00:00"))
        if at.tzinfo is None:
            at = at.replace(tzinfo=timezone.utc)
        age = datetime.now(timezone.utc) - at
    except (ValueError, TypeError):
        return None
    if abs(age) > timedelta(hours=ANNOUNCE_HOURS):
        return None
    view = {
        "at": str(announce.get("at", "")),
        "approved": [str(one) for one in (announce.get("approved") or ())][:20],
        "recorded": [str(one) for one in (announce.get("recorded") or ())][:20],
        "recorded_more": int(announce.get("recorded_more") or 0),
    }
    disagree = mem.get("disagree")
    if isinstance(disagree, list) and disagree:
        view["disagree"] = [str(one) for one in disagree][:20]
    return view


def _cycle(root: Path) -> str:
    from .cycles import cycles_open

    open_cycles = cycles_open(root)
    return str(open_cycles[0].get("id", "")) if open_cycles else ""


def _size(key: dict) -> int:
    return len(json.dumps(key, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))


def _fit(key: dict) -> dict:
    """Bound the compact JSON at :data:`FLAGS_BYTES` (RESOLUTIONS-state P8):
    each ``reason`` is cut at 80 characters — done in the builder — then,
    while over, ``stories`` loses its last entry (``stories_more`` rises),
    then the lists of ``fill`` lose theirs, each beside a ``<name>_more``."""
    while _size(key) > FLAGS_BYTES:
        if key.get("stories"):
            key["stories"].pop()
            key["stories_more"] = int(key.get("stories_more", 0)) + 1
            continue
        fill_view = key.get("fill")
        if isinstance(fill_view, dict):
            shrinkable = None
            for name in ("approved", "recorded", "disagree"):
                entries = fill_view.get(name)
                if entries:
                    if shrinkable is None or len(entries) > len(
                            fill_view.get(shrinkable, [])):
                        shrinkable = name
            if shrinkable is not None:
                fill_view[shrinkable].pop()
                fill_view[f"{shrinkable}_more"] = int(
                    fill_view.get(f"{shrinkable}_more", 0)) + 1
                continue
        break
    return key


def collect(root, obj: dict) -> dict:
    """The ``flags`` key: ``null`` when off with no ``fill``, else the
    state, the overrides, the departures and the memory's announcement."""
    key = _key(root)
    return {"flags": key}


def problems(root, obj: dict) -> list[dict]:
    """The section's problems (plan 3.6): ``flags_requested``,
    ``flag_key_in_session`` naming each set variable and never its value,
    ``flag_defaults_disagree``, ``flags_fill_refused``."""
    from ..config import ConfigError, load
    from ..flags.fill import memory

    base = Path(root_of(root))
    try:
        config = load(base / ".factory" / "factory.toml")
    except (ConfigError, OSError, ValueError):
        return []
    data = getattr(config, "data", config)
    flags = data.get("flags") if isinstance(data, dict) else None
    values = flags.get("values", {}) if isinstance(flags, dict) else {}
    # the three states ride at the parse's top level, beside the values
    state = str(flags.get("state", "off")) if isinstance(flags, dict) else "off"
    out: list[dict] = []
    if state == "requested":
        out.append({
            "code": "flags_requested",
            "text": "flags requested, flag system not chosen",
            "fix": "the architect proposes the flag system in the next "
                   "spec, ingest or feature run",
        })
    for name in (values.get("key_env") or ()):
        if isinstance(name, str) and os.environ.get(name):
            out.append({
                "code": "flag_key_in_session",
                "text": f"the flag key variable {name} is set in this session",
                "fix": "unset it for the session; an agent does not need the "
                       "secret key",
            })
    mem = memory(base)
    if isinstance(mem.get("disagree"), list) and mem["disagree"]:
        names = ", ".join(str(one) for one in mem["disagree"][:5])
        out.append({
            "code": "flag_defaults_disagree",
            "text": f"the inherited reads of {names} disagree on the default",
            "fix": "decide the default in the flag's record",
        })
    refused = mem.get("refused")
    if isinstance(refused, dict) and refused.get("error"):
        fix = M5_FIX if _is_m5(str(refused.get("error", ""))) else \
            "start the workflow again: its survey fills first"
        out.append({
            "code": "flags_fill_refused",
            "text": str(refused.get("error", ""))[:_REASON_CHARS],
            "fix": fix,
        })
    _departures_problem(base, out)
    return out


def _departures_problem(base, out: list[dict]) -> None:
    """A store or git fault reading the departures is the status's
    unreadable problem, in :func:`status_report.unreadable`'s form
    (finding WR-flags-plan-19): it is never a quiet ``[]``."""
    from ..config import ConfigError
    from ..flags import plan_checks as PC
    from ..state.gitrun import GitError
    from ..state.store import StoreError

    try:
        PC.departures(base, _cycle(base))
    except ConfigError:
        return  # the configuration's own error: the load above refused it
    except (StoreError, GitError, OSError) as exc:
        from .status_report import unreadable

        unreadable(out, "the flag departures", exc)


M5_FIX = "remove the approved lines from [flags] of .factory/factory.toml"


def _is_m5(error: str) -> bool:
    return "flags.approved" in error and "table" in error


def brief(obj: dict, session_id: str) -> list[tuple[str, str]]:
    """The briefing's flag lines, slot ``problems``, three at most, each cut
    at 160 characters (plan 3.6)."""
    _ = session_id
    key = obj.get("flags")
    if not isinstance(key, dict):
        return []
    lines: list[str] = []
    state = str(key.get("state", "off"))
    if state != "off":
        lines.append(f"Flags {state}"
                     + (f" ({key.get('require')})" if key.get("require") else ""))
    # D14: the last fill's changes are announced for a day, whatever the
    # state the flags ride at now (the survey fills before the flags are
    # on) — the key's ``fill`` view is None past the day
    fill_view = key.get("fill")
    if isinstance(fill_view, dict):
        bits: list[str] = []
        approved = [str(one) for one in (fill_view.get("approved") or ())]
        recorded = [str(one) for one in (fill_view.get("recorded") or ())]
        if approved:
            bits.append("approved " + ", ".join(approved[:3])
                        + (f" and {len(approved) - 3} more" if len(approved) > 3
                           else ""))
        if recorded:
            bits.append("recorded " + ", ".join(recorded[:3])
                        + (f" and {len(recorded) - 3} more" if len(recorded) > 3
                           else ""))
        if bits:
            lines.append("The last fill " + "; ".join(bits))
    for story in key.get("stories") or []:
        departs = story.get("departs", "")
        line = f"{story.get('story', '')}: {departs}"
        if departs == "exempt":
            line += f" — {story.get('reason', '')}"
        elif story.get("flag"):
            line += f" ({story.get('flag')})"
        lines.append(line)
    if key.get("key_env_set"):
        lines.append("flag key variable set: "
                     + ", ".join(str(one) for one in key["key_env_set"]))
    return [("problems", line[:_LINE_CHARS]) for line in lines[:3]]


def report(obj: dict) -> list[str]:
    """The report's flag lines: the state, the overrides, one line a story."""
    key = obj.get("flags")
    if not isinstance(key, dict):
        return []
    lines: list[str] = [f"Flags: {key.get('state', 'off')}"]
    overrides = key.get("overrides") or []
    if overrides:
        lines.append("Overrides: " + ", ".join(str(one) for one in overrides))
    for story in key.get("stories") or []:
        lines.append(f"{story.get('story', '')}: {story.get('departs', '')}"
                     + (f" ({story.get('flag')})" if story.get("flag") else ""))
    return [line[:_LINE_CHARS] for line in lines]
