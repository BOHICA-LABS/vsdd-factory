"""The status object and the briefing (topics/status-report.md, briefing.md;
plan widen/wave-2/status.md 3.1).

:func:`status` computes the report from the records on every ask: tens of
small file reads, no subprocess, never a raise and never a write. The
briefing (:func:`briefing`) renders it, and ``vsdd status --json`` prints it,
so the two cannot disagree. What needs git is a check of the command, not a
part of this module (D4).

Sections. :data:`SECTIONS` is the one table every later extension joins
(D2): a later unit adds a module and one row, and the module defines any of
``collect``, ``problems``, ``brief``, ``report``, ``checks`` and
``REPAIRS`` (plan 3.3). One loop per verb runs the rows in order, each in a
``try``, so a faulting section can take only its own part down.
"""

from __future__ import annotations

import importlib
import json
import os
import stat
import subprocess
from dataclasses import dataclass
from pathlib import Path

from .store import root_of

__all__ = ["briefing", "status"]  # the facade lists only state-api names

#: The briefing's part of the design's limit (D5; topics/briefing.md).
BRIEF_CHARS = 1_200
#: The briefing's line limit; lines drop from the bottom, never the project,
#: driver and Next lines (D5).
BRIEF_LINES = 12
#: The slots of the briefing, in print order; a section's ``brief`` names a
#: slot of this tuple and the assembler prints its line there.
BRIEF_SLOTS = (
    "compact",
    "project",
    "position",
    "waiting",
    "running",
    "driver",
    "next",
    "spikes",
    "notes",
    "problems",
    "full",
)
#: The lines a fit never drops (D5).
BRIEF_PROTECTED = ("project", "driver", "next")

#: The object's compact size bound, in bytes of JSON (topics/status-report.md).
OBJECT_BYTES = 8_192

_DECISIONS_LISTED = 12
_SPIKES_LISTED = 8
_OTHERS_LISTED = 3
_STORIES_LISTED = 30
_QUESTION_CHARS = 120


@dataclass(frozen=True)
class Section:
    """One row of :data:`SECTIONS`: a module name in ``vsdd.state`` that
    defines any of the section verbs (plan 3.3)."""

    id: str
    module: str


#: The section table. A later unit adds one row between the markers; the
#: first row is this unit's core (its checks, repairs and briefing lines).
SECTIONS: tuple[Section, ...] = (
    # >>> sections
    Section("core", "vsdd.state.status_checks"),
    Section("spec-stale", "vsdd.state.status_spec_stale"),
    Section("rule-errors", "vsdd.state.status_rule_errors"),
    Section("team", "vsdd.state.status_team"),
    Section("survey_build", "vsdd.state.status_survey_build"),
    Section("flags", "vsdd.state.status_flags"),
    Section("origin", "vsdd.state.status_origin"),
    Section("hub", "vsdd.state.status_hub"),
    Section("claims", "vsdd.state.status_claims"),
    Section("records", "vsdd.state.status_records"),
    Section("hand", "vsdd.state.status_hand"),
    # ORCH-585: the last row names the path class a readiness chore's
    # method writes in while the class holds no glob.
    Section("readiness", "vsdd.state.status_readiness"),
    Section("spike-labels", "vsdd.state.status_spike_labels"),
    # <<< sections
)


def verbs_of(section: Section) -> object | None:
    """The row's module, imported once here; ``None`` when it will not
    import — the section loop's ``try`` turns that into ``section_failed``."""
    try:
        return importlib.import_module(section.module)
    except Exception:
        return None


def section_failed(problems: list[dict], text: str) -> dict:
    """The one ``section_failed`` problem, built in one home for the four
    section loops (collect, problems, brief, report; plan 3.3)."""
    problem = {
        "code": "section_failed",
        "text": text,
        "fix": "vsdd status lists what it could read; fix the record named",
    }
    problems.append(problem)
    return problem


def _mount_problem(condition: str) -> dict | None:
    """The mount problem of a condition, the one home ``_object`` and the
    command's ``mount`` check share (plan 3.1, 3.3)."""
    if condition == "ready":
        return None
    fix = "/vsdd-factory:status --fix" if condition == "partial" else "/vsdd-factory:setup"
    return {
        "code": "mount_broken",
        "text": f"the state directory is in the {condition} condition",
        "fix": fix,
    }


# ------------------------------------------------------------------ object ---


#: The one-slot private channel of the route's full texts (the pass's
#: sentence A): :func:`_next_part` lays them here — the object it builds
#: carries no key — and :func:`state.cmd_status.run`, the command that
#: holds the caller, drains it. One status computation a process runs; no
#: other reader of the object is handed the text by any other way.
_ROUTE_FULL_PRIVATE: list = []


def take_route_fault() -> dict | None:
    """The route's full texts, handed to the status command alone (the
    pass's sentence A): the object every builder answers holds no key, and
    draining here empties the channel, so nothing rides in it once the
    command has the text."""
    if not _ROUTE_FULL_PRIVATE:
        return None
    return _ROUTE_FULL_PRIVATE.pop(0)


def status(root, *, events_dir=None, now=None) -> dict:
    """The status object, every key always present (plan 3.1). Never
    raises, writes or starts a process; a part that cannot read comes back
    empty with an ``unreadable`` problem, a section that raises with
    ``section_failed``. Where the route's error names a holdout place, the
    object is built with the wall's word and the full texts ride beside it
    on the private channel :func:`take_route_fault` drains — the object
    any caller reads carries no key (the pass's sentence A)."""
    root = root_of(root)
    obj = _object(root, events_dir=events_dir, now=now)
    fit(obj)
    return obj


def _object(root: Path, *, events_dir, now) -> dict:
    from .mount import detect

    obj = {
        "schema": 1,
        "updated": _now_or(now),
        "project": "",
        "condition": detect(root),
        "cycle": None,
        "decisions": [],
        "spikes": [],
        "others": [],
        "requests_queued": 0,
        "driver": {"state": "off", "at": None, "session": ""},
        "running": None,
        "locks": [],
        "stories": [],
        "next": {"kind": "human", "command": "", "args": {}},
        "notes": [],
        "problems": [],
        "decisions_more": 0,
        "stories_more": 0,
        "problems_more": 0,
    }
    problems: list[dict] = obj["problems"]
    if obj["condition"] in ("none", "legacy", "unmounted"):
        _bare(obj, root, problems)
        return obj

    # The one events directory of this report (WR-status-7, OBS-2,
    # WR-survey-story-14): the argument the caller resolved from the
    # invocation's environment, else the process's default — kept here so
    # the events part and the section rows read the same directory.
    if events_dir is None:
        try:
            from ..events import events_dir_of

            events_dir = events_dir_of(os.environ, root)
        except Exception:
            events_dir = None
    obj["_events_dir"] = str(events_dir) if events_dir is not None else None
    if obj["condition"] == "partial":
        # the mount problem has one home (_mount_problem); the object carries
        # it so the briefing and --json answer it without the command's checks
        problems.append(_mount_problem("partial"))
    _project_name(obj, root, problems)
    _cycle_part(obj, root, problems, now=now)
    _driver_part(obj, root, problems)
    _locks_part(obj, root, problems, now=now)
    _notes_part(obj, root, problems)
    _spikes_part(obj, root, problems)
    _requests_part(obj, root, problems)
    _events_part(obj, root, problems, events_dir=events_dir)
    _push_part(obj, root, problems)
    _next_part(obj, root, problems)
    _collect_sections(obj, root, problems)
    _problems_sections(obj, root, problems)
    # The resolved directory is the section rows' input, not a key of the
    # report: status-report.md and the shipped schema name every key the
    # object carries (WR-survey-story-C1-3).
    obj.pop("_events_dir", None)
    return obj


def _now_or(now) -> str:
    from .store import now as now_stamp

    return now or now_stamp()


def _bare(obj: dict, root: Path, problems: list[dict]) -> None:
    """The three conditions with no records to read: empty lists, and one
    problem whose line is the condition's (plan 3.1, D3)."""
    obj["project"] = root.name
    lines = {
        "none": (
            "this is not an initialised vsdd-factory project; "
            "run /vsdd-factory:setup in this session"
        ),
        "legacy": (
            "this project has pre-1.0 factory state; to migrate it, run "
            "/vsdd-factory:setup in this session (a person can run the import in "
            "their own terminal)"
        ),
        "unmounted": (
            "this clone has factory state that is not mounted, so the factory "
            "gates are off here. Run /vsdd-factory:setup in this session to mount it."
        ),
    }
    code = {"none": "not_initialised", "legacy": "legacy_state", "unmounted": "unmounted"}
    problems.append(
        {"code": code[obj["condition"]], "text": lines[obj["condition"]], "fix": "/vsdd-factory:setup"}
    )
    obj["next"] = {
        "kind": "human",
        "command": "/vsdd-factory:setup",
        "args": {"reason": lines[obj["condition"]]},
    }


def _unreadable(problems: list[dict], path, exc) -> dict:
    problem = {
        "code": "unreadable",
        "text": f"cannot read {path}: {exc}",
        "fix": "restore the record from git or repair it; vsdd status lists the rest",
    }
    problems.append(problem)
    return problem


#: The form's public name (one home, rule K8): a section that reports a
#: fault in this form reads it by this name and never by another module's
#: underscore (finding widen-flags-plan-r2-C1-4).
unreadable = _unreadable


def _project_name(obj: dict, root: Path, problems: list[dict]) -> None:
    from ..config import load

    try:
        config = load(root / ".factory" / "factory.toml")
        data = getattr(config, "data", config)
        name = (data.get("project") or {}).get("name", "")
        obj["project"] = str(name) or root.name
    except Exception as exc:
        obj["project"] = root.name
        _unreadable(problems, root / ".factory" / "factory.toml", exc)


def _config_of(root: Path):
    from ..config import load

    return load(root / ".factory" / "factory.toml")


def _cycle_part(obj: dict, root: Path, problems: list[dict], *, now) -> None:
    """The open cycle's entry and, whether or not a cycle is open, the open
    decisions (ORCH-113: a decision opened in the standing cycle waits while
    no cycle runs, and the report and the briefing name it)."""
    try:
        from .cycles import closures_list, cycle_read, cycles_open

        open_cycles = cycles_open(root)
        if not open_cycles:
            # ORCH-113: with no cycle open the decisions part still runs: a
            # decision opened in the standing cycle (the ingest's spec
            # decision) is listed here and briefed. The cycle, stories and
            # others parts stay empty — there is no cycle to describe.
            _decisions_part(obj, root, "_standing", problems)
            return
        cycle = open_cycles[0]  # the oldest open one (cycles_open sorts)
        cycle_id = str(cycle.get("id", ""))
        record = cycle_read(root, cycle_id) or cycle
        units: dict[str, str] = {}
        for closure in closures_list(root, cycle_id):
            workflow = str(closure.get("workflow", ""))
            subject = str(closure.get("subject", ""))
            if subject == "" and workflow and workflow != "story":
                units[workflow] = str(closure.get("state", "open"))
        waves = _waves(root, cycle_id, units)
        entry = {
            "id": cycle_id,
            "kind": str(record.get("kind", "")),
            "title": str(record.get("title", "")),
            "opened": str(record.get("opened", "")),
            "units": units,
            "waves": waves,
            "wave": None,
        }
        entry["wave"] = _wave_counts(root, cycle_id)
        obj["cycle"] = entry
        _decisions_part(obj, root, cycle_id, problems)
        _stories_part(obj, root, cycle_id)
        _others_part(obj, open_cycles)
    except Exception as exc:
        problems.append(
            {
                "code": "section_failed",
                "text": f"the cycle section could not be computed: {exc}",
                "fix": "vsdd status lists what it could read; fix the record named",
            }
        )


def _waves(root: Path, cycle_id: str, units: dict) -> dict[str, str]:
    """Each wave of the plan closure: passed when its wave closure is closed,
    gating while the closure stands open, open with none yet (the spec's
    topic says so of this computation). At a hub the parts are the
    members' closures (hub-state 3.9, D4); a closed part of every member
    reads passed through ``SH.wave_closed``."""
    from . import hub as SH
    from .cycles import closure_read

    plan = closure_read(root, cycle_id, "plan", "") or {}
    names = plan.get("waves") or {}
    waves: dict[str, str] = {}
    for name in sorted(names):
        closure = closure_read(root, cycle_id, "wave", str(name))
        if closure is None:
            if SH.wave_closed(root, cycle_id, str(name)):
                # A hub whose members' parts are all closed: the wave is
                # done, its own closure standing or not (D4).
                waves[str(name)] = "passed"
            else:
                waves[str(name)] = "open"
        elif closure.get("state") == "closed":
            waves[str(name)] = "passed"
        else:
            waves[str(name)] = "gating"
    return waves


def _wave_counts(root: Path, cycle_id: str) -> dict | None:
    from .admission import open_wave
    from .story_unit import position

    wave = open_wave(root, cycle_id)
    if not wave:
        return None
    stories = _wave_stories(root, cycle_id, wave)
    delivered = 0
    blocked = 0
    for story in stories:
        try:
            pos = position(root, cycle_id, str(story))
        except Exception:
            pos = ""
        if pos == "delivered":
            delivered += 1
        elif _blocked(root, cycle_id, str(story)):
            blocked += 1
            delivered += 1  # a blocked story counts as delivered
    return {"id": wave, "stories": len(stories), "delivered": delivered, "blocked": blocked}


def _wave_stories(root: Path, cycle_id: str, wave: str) -> list[str]:
    """The open wave's units, as :func:`route._wave_state` reads them
    (ORCH-597): the plan's members in plan order, then the wave's own
    admissions whatever their state — every story a run of the wave
    admitted and delivered (co-final-product-15-C1-1; its C2-1 reading:
    a descoped admission stays out, the wave took it out) — then the
    survey's open units, read through the survey's one reader
    (fix-route-blocked-fix-story-C1-2). A clone that does not hold the
    admitting run's record does not count that wave's delivered fix
    stories (the answer the tree gave before co-final-product-15), never
    a wrong wave. A story whose blocking decision reads ``rejected`` —
    the person's ``vsdd decide blocked.<story> descope`` — leaves the
    units already, before the next survey's admit_units marks the
    closure descoped (co-final-product-69-C1-1)."""
    from .cycles import closure_read, closures_list

    plan = closure_read(root, cycle_id, "plan", "") or {}
    stories = [str(story)
               for story in (((plan.get("waves") or {}).get(wave)) or [])]
    # C1-1: an admission keeps its wave after `cycle_units` stops answering
    # it — the open units alone stand there. A story closure whose
    # `admitted_by` reads as a wave run of this wave (surveys/wave.py's
    # reading: `run_path`, `read_record`, the delivered ones alone) is the
    # wave's while its delivery stands; the open ones come from
    # `cycle_units` below, and a closure whose admitting run's record this
    # clone does not hold is nobody's wave here (C2-1).
    from .runs import run_path
    from .store import StoreRefused, read_record

    for record in closures_list(root, cycle_id):
        if str(record.get("workflow", "")) != "story":
            continue
        story = str(record.get("subject", ""))
        by = str(record.get("admitted_by", "") or "")
        if not story or story in stories or not by or by == "plan":
            continue
        if not (record.get("delivery") or {}).get("merged_sha"):
            continue  # descoped (the wave took it out) or still open
        try:
            run = read_record(run_path(root, by))
        except StoreRefused:  # no path segment: it names no run
            continue
        if run is None:  # no run record in this clone: not this wave's
            continue
        if str(run.get("workflow", "") or "") != "wave":
            continue
        if str(run.get("subject", "") or "") != wave:
            continue
        stories.append(story)
    from .story_unit import unit_decisions
    from .store import StoreError
    from .surveys.units import cycle_units

    for story in cycle_units(root, cycle_id, "wave", wave):
        if story in stories:
            continue
        # A blocking decision the person settled with a descope (its status
        # `rejected`, `vsdd decide blocked.<story> descope`) names the story
        # the next survey's admit_units takes out of the wave (P11); the
        # closure is marked descoped only then, and `cycle_units` answers
        # the story until then — the wave's units leave it out already
        # (co-final-product-69-C1-1).
        try:
            blocking = unit_decisions(root, cycle_id, story).get("blocking") or {}
        except (StoreError, OSError):  # an unreadable store is no rejection (C1-1)
            blocking = {}
        if str(blocking.get("status", "")) == "rejected":
            continue
        stories.append(story)
    return stories


def _blocked(root: Path, cycle_id: str, story: str) -> bool:
    from .decisions import decisions_list, decision_status

    try:
        for qualified, _record in decisions_list(root):
            ident = qualified.split("@", 1)[0]
            subject = ident.split(".", 1)[1] if "." in ident else ""
            if subject == story and decision_status(root, qualified) == "open":
                return True
    except Exception:
        return False
    return False


def _decisions_part(obj: dict, root: Path, cycle_id: str, problems: list[dict]) -> None:
    from .cycles import cycles_open
    from .decisions import decision_status, decisions_list

    try:
        many = len(cycles_open(root)) > 1
        rows = []
        for qualified, record in decisions_list(root):
            # A settlement this clone has not published reads open through
            # the doors (T-SETTLE) and is not a waiting decision here.
            if record.get("unpublished"):
                continue
            try:
                if decision_status(root, qualified) != "open":
                    continue
            except Exception:
                pass
            bare = qualified.split("@", 1)[0]
            # the qualified id is <bare>@<cycle>: the cycle is the part after
            # the @, not the part before it (the id the packet is named by)
            _bare_part, _sep, cycle_of = qualified.partition("@")
            kind = str(record.get("kind", ""))
            question = _question(root, cycle_of, bare, record)
            if kind == "blocked":
                # a blocked decision's line states its reason (topics/briefing.md)
                reason = str(record.get("reason", "") or "").strip()
                if reason:
                    question = f"{question} (blocked: {reason})"
            rows.append(
                {
                    "id": qualified if many else bare,
                    "kind": kind,
                    "question": question,
                    "packet": _packet_rel(root, cycle_of, bare),
                    "blocked": bool(record.get("blocked", False)),
                }
            )
        obj["decisions"] = rows[:_DECISIONS_LISTED]
        obj["decisions_more"] = max(0, len(rows) - _DECISIONS_LISTED)
    except Exception as exc:
        problems.append(
            {
                "code": "section_failed",
                "text": f"the decisions could not be listed: {exc}",
                "fix": "restore the decision record named, or settle it with vsdd decide",
            }
        )


def _packet_rel(root: Path, cycle: str, bare: str) -> str:
    """The packet's path relative to the project root, built from the
    decisions store's own directory helper (finding WR-status-2: the cycle
    is the ``@`` part of the qualified id)."""
    from .cycles import cycle_dir
    from .store import safe_segment

    checked_cycle = safe_segment(str(cycle))
    checked_bare = safe_segment(str(bare))
    directory = cycle_dir(root, checked_cycle) / "decisions" / f"{checked_bare}.md"
    try:
        return directory.relative_to(root).as_posix()
    except ValueError:
        return directory.as_posix()


def _question(root: Path, cycle: str, bare: str, record: dict) -> str:
    """The packet's third line (D12: ``# <id>``, blank, summary), cut at
    120; else "see the packet"."""
    path = root / _packet_rel(root, cycle, bare)
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
        summary = lines[2] if len(lines) > 2 else ""
    except (OSError, IndexError):
        summary = str(record.get("summary", ""))
    summary = summary.strip()
    if not summary:
        return "see the packet"
    if len(summary) > _QUESTION_CHARS:
        summary = summary[: _QUESTION_CHARS - 1] + "…"
    return summary


def _stories_part(obj: dict, root: Path, cycle_id: str) -> None:
    from .admission import open_wave
    from .cycles import closure_read
    from .story_unit import position

    wave = open_wave(root, cycle_id)
    plan = closure_read(root, cycle_id, "plan", "") or {}
    if not wave and not plan.get("waves"):
        # ORCH-303: a cycle that has no plan — a maintenance cycle
        # included — has no open wave: its admitted stories are listed
        # here, each with its position and, where its last step is
        # blocked, the step's reason. A cycle whose plan has waves that
        # are all closed falls through and lists [] as on the base
        # (co-final-product-7-C1-1: the plan-less branch was taken
        # whenever no wave was open, and uncapped).
        rows = _plan_less_stories(root, cycle_id)
        obj["stories"] = rows[:_STORIES_LISTED]
        obj["stories_more"] = max(0, len(rows) - _STORIES_LISTED)
        return
    stories = _wave_stories(root, cycle_id, wave)
    rows = []
    for story in stories:
        try:
            pos = position(root, cycle_id, str(story))
        except Exception:
            pos = ""
        rows.append({"id": str(story), "position": pos})
    obj["stories"] = rows[:_STORIES_LISTED]
    obj["stories_more"] = max(0, len(rows) - _STORIES_LISTED)


def _plan_less_stories(root: Path, cycle_id: str) -> list[dict]:
    """The admitted stories of a cycle that has no plan (ORCH-303), each
    with its position and, where its last step is blocked, the step's
    reason; a descoped closure reads ``descoped`` (ORCH-648) and a delivery
    that awaits a merge carries its state and its pull request (ORCH-600)."""
    from .cycles import closures_list
    from .story_unit import position

    rows: list[dict] = []
    for record in closures_list(root, cycle_id):
        if str(record.get("workflow", "")) != "story":
            continue
        story = str(record.get("subject", ""))
        if not story:
            continue
        try:
            pos = position(root, cycle_id, story)
        except Exception:
            pos = ""
        # ORCH-648: a descoped closure reads `descoped`, the closure's own
        # word — the ladder's position (story_unit's) says nothing of it.
        row: dict = {"id": story,
                     "position": "descoped" if record.get("descoped") else pos}
        # ORCH-600 (3): a delivery that awaits a merge carries its state and
        # the pull request, so the person sees what the story waits on.
        delivery = record.get("delivery") or {}
        if str(delivery.get("state", "")) == "awaiting_merge":
            row["delivery"] = "awaiting_merge"
            if delivery.get("pr"):
                row["pr"] = str(delivery.get("pr"))
        reason = _blocked_step_reason(root, story)
        if reason:
            row["reason"] = reason
        rows.append(row)
    return rows


def _blocked_step_reason(root: Path, story: str) -> str:
    """The reason of the story's last step, when that step's record reads
    ``blocked`` (ORCH-303); ``""`` when none does or the records cannot be
    read."""
    from . import steps as steps_store

    try:
        records = steps_store.steps_list(root, workflow="story", subject=story)
    except Exception:
        return ""
    best: tuple[tuple[int, int], dict] | None = None
    for index, record in enumerate(records):
        step = record.get("step") or {}
        try:
            attempt = int(step.get("attempt", 1))
        except (TypeError, ValueError):
            attempt = 1
        key = (attempt, index)
        if best is None or key > best[0]:
            best = (key, record)
    if best is None:
        return ""
    record = best[1]
    if str(record.get("status", "")) != "blocked":
        return ""
    blocked = record.get("blocked") or {}
    if not isinstance(blocked, dict):
        return ""
    words = str(blocked.get("question", "") or "").strip()
    return words or str(blocked.get("reason", "") or "").strip()


def _others_part(obj: dict, open_cycles: list[dict]) -> None:
    others = []
    for cycle in open_cycles[1:]:
        cycle_id = str(cycle.get("id", ""))
        kind = str(cycle.get("kind", ""))
        decisions = [row["id"] for row in obj["decisions"] if f"@{cycle_id}" in row["id"]]
        line = f"cycle {cycle_id} ({kind}) is in flight"
        if decisions:
            line += ": " + ", ".join(decisions)
        others.append(line)
    obj["others"] = others[:_OTHERS_LISTED]


def _driver_part(obj: dict, root: Path, problems: list[dict]) -> None:
    from .driver import driver_read
    from .store import StoreCorrupt

    try:
        flag = driver_read(root)
    except StoreCorrupt as exc:
        _unreadable(problems, root / ".factory" / "local" / "driver.json", exc)
        obj["problems"][-1]["fix"] = "vsdd driver off"
        return
    obj["driver"] = {
        "state": str(flag.get("state", "off")),
        "at": flag.get("at") or None,
        "session": str(flag.get("session", "")),
    }


def _locks_part(obj: dict, root: Path, problems: list[dict], *, now) -> None:
    from .locks import _stale_at, lock_entries, lock_is_stale
    from . import runs as runs_store
    from .store import StoreCorrupt

    try:
        entries = lock_entries(root)
    except Exception as exc:
        _unreadable(problems, root / ".factory" / "local" / "lock.json", exc)
        return
    rows = []
    for entry in entries:
        try:
            stale = lock_is_stale(root, entry, now=now)
            stale_at = str(_stale_at(root, entry) or "")
        except Exception:
            stale = False
            stale_at = ""
        rows.append(
            {
                "scope": str(entry.get("scope", "")),
                "run": str(entry.get("run", "")),
                "workflow": str(entry.get("workflow", "")),
                "subject": str(entry.get("subject", "")),
                "session": str(entry.get("session", "")),
                "taken": str(entry.get("taken", "")),
                "seen": str(entry.get("seen", "")),
                "stale": bool(stale),
                "stale_at": stale_at,
            }
        )
    obj["locks"] = rows
    live = next((row for row in rows if not row["stale"]), None)
    if live is None:
        obj["running"] = None
        return
    started = ""
    try:
        record = runs_store.run_read(root, live["run"])
        started = str((record or {}).get("start", ""))
    except StoreCorrupt as exc:
        # a corrupt run record is a loud unreadable, not a silent gap (5.1)
        _unreadable(problems, runs_store.runs_dir(root) / str(live["run"]) / "run.json", exc)
    except Exception:
        started = ""
    obj["running"] = {
        "run": live["run"],
        "workflow": live["workflow"],
        "subject": live["subject"],
        "started": started,
        "session": live["session"],
    }


def _notes_part(obj: dict, root: Path, problems: list[dict]) -> None:
    from .notes import notes_list
    from .store import StoreCorrupt

    try:
        obj["notes"] = notes_list(root)
    except StoreCorrupt as exc:
        _unreadable(problems, root / ".factory" / "notes.json", exc)


def _spikes_part(obj: dict, root: Path, problems: list[dict]) -> None:
    from .spikes import spikes_list

    try:
        entries = spikes_list(root, open_only=True, named_only=True)
    except Exception as exc:
        # ORCH-1844: the object knows no caller, so the part judges the
        # reader's error by the one home
        # (status_checks._holdout_place_line), as the route's part does:
        # where the error names a holdout place the problem answers the
        # wall's word — no place behind the wall, no interpreter's error,
        # no absolute path — and the remedy that works; every other error
        # keeps the base's line. The check's own spikes_unreadable line
        # (status_checks._check_spikes) names the folder; the command takes
        # the double out where the caller is known.
        from .status_checks import _holdout_place_line

        problem = _unreadable(problems, root / ".factory" / "spikes", exc)
        line = _holdout_place_line(exc)
        if line is not None:
            problem["text"] = line
            problem["fix"] = (
                "the product-owner gives the folder read and search "
                "permission again, then runs vsdd status again"
            )
        return
    names = []
    for entry in entries:
        name = str(entry.get("name", "") or entry.get("id", ""))
        # A name is shown as text, never joined into a path (5.1).
        if name:
            names.append(name)
    obj["spikes"] = names[:_SPIKES_LISTED]


def _requests_part(obj: dict, root: Path, problems: list[dict]) -> None:
    from .requests import requests_queued

    try:
        obj["requests_queued"] = len(requests_queued(root))
    except Exception as exc:
        _unreadable(problems, root / ".factory" / "requests", exc)


def _events_part(obj: dict, root: Path, problems: list[dict], *, events_dir) -> None:
    """The event log's part: read but not required. Unreadable now, so a
    briefing line never hides a broken log (5.1) — a directory path that
    exists but is no directory is unreadable, not silence."""
    if events_dir is None:
        return
    directory = Path(events_dir)
    try:
        if directory.exists() and not directory.is_dir():
            raise NotADirectoryError(f"not a directory: {directory}")
        recent_events(directory)
    except Exception as exc:
        _unreadable(problems, directory, exc)


#: The push states the report stays quiet about; every other stored state
#: (refused, missing, failed, unreachable, partial, rewritten, …) is a
#: problem (plan 3.1; finding WR-status-4).
_QUIET_PUSH_STATES = frozenset({"off", "no_remote", "synced", "team", ""})


def _push_part(obj: dict, root: Path, problems: list[dict]) -> None:
    """The push the checkpoint stored in the newest run record (the
    briefing's push source); a stored push that is not quiet is a problem.
    An entry of the runs' directory that is neither a directory nor a
    symlink is passed over, as the close's own walk passes one over; an
    entry that cannot be told (its own lstat fails) is read as before, so
    the read's own fault rises; a run directory's own damaged record stays
    the loud ``unreadable`` (5.1)."""
    from . import runs as runs_store
    from .store import StoreCorrupt

    directory = runs_store.runs_dir(root)
    try:
        entries = sorted(directory.iterdir()) if directory.is_dir() else []
    except OSError:
        return
    records: list[dict] = []
    for entry in entries:
        try:
            mode = os.lstat(entry).st_mode
        except OSError:
            mode = None  # cannot be told: read as before, the read's own fault rises
        if mode is not None and not stat.S_ISDIR(mode) and not stat.S_ISLNK(mode):
            continue  # a stray file among the runs (.DS_Store) is no run
        try:
            record = runs_store.run_read(root, entry.name)
        except StoreCorrupt as exc:
            # a corrupt run record is a loud unreadable, not a silent gap (5.1)
            _unreadable(problems, entry / "run.json", exc)
            continue
        except Exception:
            continue
        if record:
            records.append(record)
    # the newest push, ordered as runs_list orders them — (start, id), never
    # the directory name, whose random suffix outranks the minute's order
    # (finding WR-status-C1-4)
    records.sort(key=lambda item: (str(item.get("start", "")), str(item.get("id", ""))))
    push: dict = {}
    for record in reversed(records):
        found = record.get("push")
        if isinstance(found, dict) and found.get("state"):
            push = found
            break
    state = str(push.get("state", ""))
    if state in _QUIET_PUSH_STATES:
        return
    problems.append(
        {
            "code": "push_failed",
            "text": f"the last state push {state}: {push.get('error', '')}".rstrip(),
            "fix": (
                "remove the cause and push from your own terminal "
                "(git -C .factory push); the next checkpoint pushes too"
            ),
        }
    )


#: The key the route's full texts would ride under were they kept in the
#: object — they are not: :func:`_next_part` lays them straight onto the
#: one-slot private channel (:func:`take_route_fault` drains it) and clears
#: the channel at its own start, so every builder of the object — the
#: command's :func:`status`, and any builder beside it, the round behind
#: co-final-product-144's among them — answers an object with no key, and
#: :func:`state.cmd_status.run`, the command that holds the caller, alone
#: receives the full texts (the pass's sentence A; the pass's second
#: check, r2-C1-1). The name stands for the tests that assert its absence.
_ROUTE_FAULT_FULL = "_route_fault_full"


def _next_part(obj: dict, root: Path, problems: list[dict]) -> None:
    from .route import next_step

    # the channel is this computation's: a fault of an earlier
    # computation in the same process must not survive this one
    _ROUTE_FULL_PRIVATE.clear()
    try:
        obj["next"] = next_step(root)
    except Exception as exc:
        words, machine = _route_fault(exc, root)
        # (G11), through (G3)(a)'s one home: where the route's error names
        # a place at or under the holdout, the object carries the wall's
        # word — the gate's refusal line, the error's class and the folder
        # alone — and the full text rides under the private key (the pass's
        # sentence A); every other error, and the answer to a caller the
        # wall admits (restored by the command), is the base's text.
        from .artifacts import names_holdout_place
        from .status_checks import _holdout_place_line

        line = _holdout_place_line(exc)
        base_reason = f"the route could not be computed: {words}"
        base_problem = (
            {
                "code": "section_failed",
                "text": "the route could not be computed; the cause is on the Next line",
                "fix": "vsdd status --json carries the full error",
                "detail": str(exc),
            }
            if machine
            else {
                "code": "section_failed",
                "text": f"the route raised: {exc}",
                "fix": "vsdd status",
            }
        )
        if line is None:
            obj["next"] = {
                "kind": "human",
                "command": "",
                "args": {"reason": base_reason},
            }
            problems.append(base_problem)
            return
        shown_reason = (
            f"the route could not be computed: {line}"
            if names_holdout_place(words)
            else base_reason
        )
        shown_problem = (
            dict(base_problem, detail=line)
            if machine
            else dict(base_problem, text=f"the route raised: {line}")
        )
        obj["next"] = {
            "kind": "human",
            "command": "",
            "args": {"reason": shown_reason},
        }
        problems.append(shown_problem)
        _ROUTE_FULL_PRIVATE.append({
            "reason": base_reason,
            "problem": base_problem,
            "shown_reason": shown_reason,
            "shown_text": shown_problem["text"],
            "shown_detail": shown_problem.get("detail"),
        })


def _route_fault(exc: BaseException, root: Path) -> tuple[str, bool]:
    """The route fault's cause in words a person can act on, and whether the
    exception's own text is machine text the briefing must not carry
    (STACK-status-1 part 2). Measured conditions: a project that is no git
    repository — the route's one subprocess, ``git ls-files`` in
    surveys/routes.py, exits 128 and says so on stderr —; a git that fails
    for another reason; a git command that times out; and git missing
    outright, named by the program name exactly (finding
    widen-status-r3-C1-1). Any other fault already speaks in words and
    passes through unchanged."""
    if isinstance(exc, subprocess.CalledProcessError) and _is_git_cmd(exc.cmd):
        stderr = _stderr_text(getattr(exc, "stderr", None))
        if exc.returncode == 128 and (
            "not a git repository" in stderr or not (root / ".git").exists()
        ):
            return (
                "this project is not a git repository; the factory reads the tracked "
                "files with git, so initialise one (git init) or run it inside a repository",
                True,
            )
        return (
            f"a git command failed (exit {exc.returncode}); check the repository, "
            "then run vsdd status again",
            True,
        )
    if isinstance(exc, subprocess.TimeoutExpired) and _is_git_cmd(exc.cmd):
        return (
            "a git command timed out; check the repository, then run vsdd status again",
            True,
        )
    # The program name exactly: subprocess raises FileNotFoundError with
    # ``filename`` set to the executable, so only the git program itself
    # answers install advice — a fault over a project path that merely holds
    # the letters git (<tmp>/github/…, .gitignore) keeps its own text
    # (widen-status-r3-C1-1).
    if isinstance(exc, FileNotFoundError) and getattr(exc, "filename", None) == "git":
        return (
            "git is not installed or not on the path; install it, then run vsdd status again",
            True,
        )
    return str(exc), False


def _is_git_cmd(cmd: object) -> bool:
    """Whether a subprocess error's command is a git invocation.

    The route's one subprocess is the list ``["git", "ls-files", "-z"]``
    (surveys/routes.py), so a list command is the only shape a fault here
    can carry; a string command has no producer (finding
    widen-status-r3-C1-1)."""
    if isinstance(cmd, (list, tuple)):
        return bool(cmd) and cmd[0] == "git"
    return False


def _stderr_text(stderr: object) -> str:
    """A subprocess error's stderr as text: raw bytes (the route's call
    captures without ``text=True``), a string, or nothing."""
    if isinstance(stderr, bytes):
        return stderr.decode("utf-8", "replace")
    return str(stderr) if stderr else ""


def _fit(obj: dict) -> None:
    """Shorten ``stories``, then ``problems``, then ``decisions`` until the
    compact JSON is under :data:`OBJECT_BYTES` (plan 3.1)."""
    order = (("stories", "stories_more"), ("problems", "problems_more"), ("decisions", "decisions_more"))

    def size() -> int:
        return len(json.dumps(obj, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))

    # The sections' counted lists go before the core's three (RS P7): what
    # may be cut is a list that stands beside an integer <name>_more in the
    # same object, at the top level or inside a section's object.
    core = {key for key, _counter in order}
    while size() > OBJECT_BYTES:
        found = None
        for holder in (obj, *(v for v in obj.values() if isinstance(v, dict))):
            for key, value in holder.items():
                if holder is obj and key in core:
                    continue
                counter = holder.get(f"{key}_more")
                if (isinstance(value, list) and value
                        and isinstance(counter, int) and not isinstance(counter, bool)):
                    length = len(json.dumps(value, separators=(",", ":"), ensure_ascii=False))
                    if found is None or length > found[0]:
                        found = (length, holder, key)
        if found is None:
            break
        _length, holder, key = found
        holder[key].pop()
        holder[f"{key}_more"] += 1

    changed = True
    while size() > OBJECT_BYTES and changed:
        changed = False
        for key, counter in order:
            if obj.get(key):
                obj[key].pop()
                obj[counter] = int(obj.get(counter, 0)) + 1
                changed = True
                break


#: The public name of the fitter: the command fits again after its checks
# extended the problems (plan 3.1; the facade lists only the state-api names,
# so the command imports this one and not a private).
fit = _fit


# --------------------------------------------------------- the section loops ---


def _collect_sections(obj: dict, root: Path, problems: list[dict]) -> None:
    """One loop over the rows' ``collect`` verbs, in row order, each in a
    ``try`` (plan 3.3): a verb answers new keys; an existing key, a raise
    and a module that will not import are a ``section_failed``."""
    for section in SECTIONS:
        module = verbs_of(section)
        if module is None:
            section_failed(problems, f"the {section.id} section's module does not import")
            continue
        collect = getattr(module, "collect", None)
        if collect is None:
            continue
        try:
            found = collect(root, obj)
        except Exception as exc:
            section_failed(problems, f"the {section.id} section's collect raised: {exc}")
            continue
        if not isinstance(found, dict):
            continue
        for key, value in found.items():
            if key in obj:
                section_failed(
                    problems,
                    f"the {section.id} section answers the existing key {key}",
                )
                continue
            obj[key] = value


def _problems_sections(obj: dict, root: Path, problems: list[dict]) -> None:
    """One loop over the rows' ``problems`` verbs (plan 3.3: file reads
    only), each in a ``try``; a problem extends the object's."""
    for section in SECTIONS:
        module = verbs_of(section)
        if module is None:
            continue  # the collect loop named it; one fault, one problem
        found_problems = getattr(module, "problems", None)
        if found_problems is None:
            continue
        try:
            problems.extend(dict(problem) for problem in found_problems(root, obj))
        except Exception as exc:
            section_failed(problems, f"the {section.id} section's problems raised: {exc}")


# --------------------------------------------------------------- briefing ---


def briefing(root, session_id: str, source: str, *, events_dir=None, now=None) -> str:
    """The session briefing: the status object rendered by the section rows'
    ``brief`` verbs, cut at the limits from the bottom with the project,
    driver and Next lines kept (D5)."""
    obj = status(root_of(root), events_dir=events_dir, now=now)
    return render(obj, session_id, source)


def render(obj: dict, session_id: str, source: str = "") -> str:
    """Render an object that :func:`status` computed: one loop over the
    rows' ``brief`` verbs, the compact line first for source ``compact``.

    A module that will not import is not named here — ``_collect_sections``
    named it once (one fault, one problem; finding WR-status-C1-3). The
    problem lines are built only after every ``brief`` verb ran, so a brief
    fault is named in the text it belongs to."""
    problems: list[dict] = obj.setdefault("problems", [])
    lines: list[tuple[str, str]] = []
    if source == "compact":
        lines.append(
            ("compact", "Context was compacted. This briefing is computed from disk and is current.")
        )
    for section in SECTIONS:
        module = verbs_of(section)
        if module is None:
            continue  # the collect loop named the import failure once
        brief = getattr(module, "brief", None)
        if brief is None:
            continue
        try:
            lines.extend((slot, str(text)) for slot, text in brief(obj, session_id))
        except Exception as exc:
            section_failed(problems, f"the {section.id} section's brief raised: {exc}")
    rendered: list[tuple[str, str]] = []
    placed = False
    for slot, text in lines:
        if slot == "full" and not placed:
            rendered.extend(_problem_lines(problems))
            placed = True
        rendered.append((slot, text))
    if not placed:
        rendered.extend(_problem_lines(problems))
    return _render(rendered)


def _problem_lines(problems: list[dict]) -> list[tuple[str, str]]:
    """The briefing's ``Problem:`` lines, one per problem with its ``Fix:``."""
    lines: list[tuple[str, str]] = []
    for problem in problems:
        line = f"Problem: {problem.get('text', '')}"
        if problem.get("fix"):
            line += f" Fix: {problem['fix']}"
        lines.append(("problems", line))
    return lines


def _render(lines: list[tuple[str, str]]) -> str:
    kept = list(lines)
    while kept and (len(kept) > BRIEF_LINES or sum(len(text) + 1 for _slot, text in kept) > BRIEF_CHARS):
        droppable = len(kept) - 1
        while droppable >= 0 and kept[droppable][0] in BRIEF_PROTECTED:
            droppable -= 1
        if droppable < 0:
            break
        del kept[droppable]
    return "\n".join(text for _slot, text in kept)


# ------------------------------------------------------------ recent events ---


def recent_events(events_dir) -> list[dict]:
    """The events of the two newest daily files, newest file first (D6's
    readers). Lines that are no JSON object are skipped; a file that cannot
    be read raises, and the caller's ``try`` answers for it."""
    directory = Path(events_dir)
    if not directory.is_dir():
        return []
    days = sorted(
        (path for path in directory.glob("*.jsonl") if path.is_file()),
        key=lambda path: path.name,
        reverse=True,
    )[:2]
    events: list[dict] = []
    for path in days:
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(event, dict):
                events.append(event)
    return events
