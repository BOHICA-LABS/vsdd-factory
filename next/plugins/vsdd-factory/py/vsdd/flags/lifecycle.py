"""The life of a flag after it is planned (spec topics/flag-lifecycle.md;
package F3; plan widen/wave-5/flags-lifecycle.md).

F-APPROVE, the settle check (:func:`settle_check` with
:func:`confirmation` and :func:`approve_refusal`); the flag lines of the
``spec``, ``plan`` and ``release`` packets; the flag lines of the change log
and of ``vsdd report debt``; a pull request's Rollback and Feature flags
sections (:func:`pull_sections`); the deferred item of each live temporary
flag (:func:`items`, the checkpoint row :func:`keep_items`); the removal
decision a ``maintain`` checkpoint opens (:func:`open_removals`) and the
cleanup story (:func:`cleanup`).

The module level imports the standard library only — the settle check runs
inside ``settle_decision``'s lock and the hook imports it; every other
import is inside its function.

The refusal codes of :func:`settle_check`: ``flags_needed``,
``note_required``, ``flags_unasked``, ``flags_unreadable``, ``until_needed``,
``until_unasked`` (M1 to M5 are the messages with a remedy, each proved by a
test that runs the remedy).
"""

from __future__ import annotations

import datetime as _dt
import re
from pathlib import Path
from typing import NamedTuple

__all__: list[str] = []

#: The release section prints at most this many lines a row, then one
#: "(and <n> more)" line (D8).
ITEM_ROWS = 8

#: A text the unit writes is cut here: the deferred item's ``source``
#: carries the flag key (D5).
TEXT_MAX = 100

_UNTIL_RE = re.compile(r"\d{4}-\d{2}-\d{2}\Z")

#: The line the deferred item of a flag that has no decision id carries (D4).
_UNASKABLE = ("No decision can ask about this flag: remove it with a change "
              "request, or make it permanent with /vsdd-factory:author flag.")


def _faults(extra: tuple = ()) -> tuple:
    """The one ``except`` a row and a text function takes (5.1): the store,
    artifact, configuration and read faults, and the flags evidence's
    ``FlagsUnmeasured``. ``cleanup`` adds the admission and worktree ones
    (RR L2); the sweep's ``CheckFault`` joins where ``TC.removal`` is read
    (:func:`_removal_faults`)."""
    from ..config import ConfigError
    from ..state.artifacts import ArtifactError
    from ..state.store import StoreError
    from .story_checks import FlagsUnmeasured

    return (StoreError, ArtifactError, ConfigError, OSError,
            FlagsUnmeasured) + extra


def _removal_faults() -> tuple:
    """The faults ``TC.removal`` raises: :func:`_faults` and the tree
    check's own ``CheckFault`` (the cannot-measure of F-REMOVE)."""
    from .tree_checks import CheckFault

    return (CheckFault,) + _faults()


def _serious(exc: Exception) -> bool:
    """A fault of the interpreter's own is no row of 5.1."""
    return isinstance(exc, (KeyboardInterrupt, SystemExit, MemoryError,
                            RecursionError))


# ---------------------------------------------------------------------------
# F-APPROVE (3.2; D1 as the round fix-spec-files corrected it)


class Confirm(NamedTuple):
    """What ``confirmation`` answers: whether a plain ``approve`` needs
    ``flags``, the source and decision record of the flag system, and the
    reason the toolchain file could not be judged."""

    needed: bool
    source: str
    decision: str
    error: str


def _flags_table(root):
    """The toolchain file's ``[flags]`` table as it stands (D1, corrected by
    the round ``fix-spec-files``): the file the digest approved, read at
    ``toolchain.TOOLCHAIN_REL`` — never through the record's ``files``,
    which a ``spec`` record holds none of. ``None`` with no table: the file
    outside the approved set, or absent, is nothing to confirm (the base's
    ``toolchain._evaluate`` treats absence as ``none``); a file that stands
    and cannot be parsed is :class:`_Unreadable`."""
    import tomllib

    from ..config import ConfigError
    from ..state.digests import spec_file_set
    from ..state.toolchain import TOOLCHAIN_REL
    from .settings import check as st_check

    if TOOLCHAIN_REL not in spec_file_set(root):
        return None
    path = Path(root) / TOOLCHAIN_REL
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
        raise _Unreadable(f"{TOOLCHAIN_REL}: cannot be read: {exc}")
    table = data.get("flags")
    if not isinstance(table, dict):
        return None
    try:
        st_check(table, "approved", where="[flags]")
    except ConfigError as exc:
        raise _Unreadable(f"{TOOLCHAIN_REL}: {exc}")
    return table


class _Unreadable(Exception):
    """Why the toolchain file could not be judged (5.1's first row)."""


def confirmation(project, record: dict) -> Confirm:
    """Whether settling ``record`` ``approve`` needs ``flags`` (D1): the
    toolchain file says ``enabled = true`` with a ``decision`` and a
    ``source``, its ``decision`` is in the record's ``accepted``, and no
    ``spec`` decision stored ``approved`` holds that id in ``accepted``
    with a ``flags`` value — a later approval needs none. A corrupt store
    leaves the call (5.1); an unreadable toolchain file is ``error``."""
    from ..state.store import root_of

    root = Path(root_of(project))
    try:
        table = _flags_table(root)
    except _Unreadable as exc:
        return Confirm(False, "", "", str(exc))
    if table is None:
        return Confirm(False, "", "", "")
    enabled = table.get("enabled") is True
    decision = str(table.get("decision", "") or "")
    source = str(table.get("source", "") or "")
    if not enabled:
        return Confirm(False, source, decision, "")
    if not decision or not source:
        return Confirm(False, source, decision, f"{_toolchain_rel()}: [flags] "
                                                "enabled = true names no decision or no source")
    accepted = [str(one) for one in (record.get("accepted") or [])]
    if decision not in accepted:
        return Confirm(False, source, decision, "")
    if _already_confirmed(root, decision):
        return Confirm(False, source, decision, "")
    return Confirm(True, source, decision, "")


def _toolchain_rel() -> str:
    from ..state.toolchain import TOOLCHAIN_REL

    return TOOLCHAIN_REL


def _already_confirmed(root, decision: str) -> bool:
    """Whether an approved ``spec`` decision already confirmed the flag
    system: its ``accepted`` holds ``decision`` and its values hold
    ``flags`` (D1; flags-plan D11's set)."""
    from ..state.decisions import decisions_list

    for _qualified, one in decisions_list(root, kind="spec"):
        if one.get("status") != "approved":
            continue
        if decision not in [str(a) for a in (one.get("accepted") or [])]:
            continue
        if "flags" in (one.get("values") or {}):
            return True
    return False


def _m1(ident: str, decision: str, source: str) -> str:
    """M1, the remedy a needed approval carries (L3 fixes the packet's
    copy of it)."""
    text = (f"{ident} confirms the flag system of {decision}: "
            f"`{ident} approve flags={source}`")
    if source == "existing":
        text += f" or `{ident} approve flags=decline -- <why>`"
    return text


_M2 = "this approval confirms no flag system: `{ident} approve`"
_M3A = ("rejecting a flag's removal needs a day after {today}: "
        "`{ident} reject until=<yyyy-mm-dd>`")
_M3B = "`until` is for a flag's removal: `{ident} reject`"
_M4 = ("finding {fkey}: removing flag {flag} waits for a person: "
       "vsdd decide merge.{unit} approve, then /vsdd-factory:maintain")
_M5 = ("the flag proposal in {file} cannot be read ({why}): "
       "vsdd gate spec --only flags names the fault")


def _refusal(ident: str, decision: str, source: str,
             code: str) -> tuple[str, str]:
    """Every F-APPROVE refusal pair but ``until``'s (3.2): the code with
    M1, the remedy that names the source."""
    return code, _m1(ident, decision, source)


def approve_refusal(project, record: dict, choice: str, values, note: str,
                    today: str) -> tuple[str, str] | None:
    """The ``(code, text)`` settling ``record`` with ``choice`` is refused,
    or ``None`` (3.2's table). Never raises: a read that cannot be judged
    is the pair ``flags_unreadable`` and M5. ``values`` is the normalised
    dict, ``note`` the note as given. ``decline`` with words is taken on
    the ``existing`` source alone (plan 3.2; flag-system-choice.md); on
    another source it is ``flags_needed``."""
    kind = str(record.get("kind", ""))
    ident = str(record.get("id", "")) or kind
    stored = dict(values or {})
    if kind == "spec" and choice == "approve":
        conf = confirmation(project, record)
        if conf.error:
            file = conf.error.split(":")[0]
            return "flags_unreadable", _M5.format(file=file, why=conf.error)
        if not conf.needed:
            if "flags" in stored:
                return "flags_unasked", _M2.format(ident=ident)
            return None
        given = str(stored.get("flags", "") or "")
        if given == conf.source:
            return None
        if given == "decline":
            if conf.source != "existing":
                return _refusal(ident, conf.decision, conf.source,
                                "flags_needed")
            if str(note or "").strip():
                return None
            return _refusal(ident, conf.decision, conf.source, "note_required")
        return _refusal(ident, conf.decision, conf.source, "flags_needed")
    if kind == "merge" and choice == "reject":
        rid = str(record.get("id", "") or "")
        removal = rid.startswith("merge.flag-") or \
            str(record.get("subject", "") or "").startswith("flag-")
        if "until" not in stored:
            if removal:
                return "until_needed", _M3A.format(today=today, ident=ident)
            return None
        if not removal:
            return "until_unasked", _M3B.format(ident=ident)
        day = str(stored.get("until", "") or "")
        if _real_future_day(day, today):
            return None
        return "until_needed", _M3A.format(today=today, ident=ident)
    return None


def _real_future_day(day: str, today: str) -> bool:
    """5.4 (2): ``\\d{4}-\\d{2}-\\d{2}`` that ``date.fromisoformat`` takes,
    strictly after ``today``. The one until reader, shared with ``TC``'s
    ``real_day`` (one home)."""
    from .tree_checks import real_day

    if not _UNTIL_RE.fullmatch(day or "") or not real_day(day):
        return False
    try:
        return _dt.date.fromisoformat(day) > _dt.date.fromisoformat(today)
    except ValueError:
        return False


def settle_check(project, cycle, record, choice: str, values, note: str, *,
                 now: str) -> None:
    """F-APPROVE as the row of ``DEC.SETTLE_CHECKS`` (RR P1): the refusal of
    :func:`approve_refusal` raised as ``StoreRefused``, nothing written,
    the record staying open. ``cycle`` is unused."""
    from ..state.store import StoreRefused

    pair = approve_refusal(project, record, choice, values, note, (now or "")[:10])
    if pair is not None:
        raise StoreRefused(pair[0], pair[1])


# ---------------------------------------------------------------------------
# The removal decision (3.3; D4, D6; RR P6)


def unit_of(key: str) -> str | None:
    """The unit of the flag's removal decision, ``flag-<stem>`` (D4), when
    ``safe_segment`` takes the id; ``None`` when it does not: no decision,
    and no second id scheme beside ``TC``'s reader."""
    from ..state.artifacts import percent_stem
    from ..state.store import StoreRefused, safe_segment

    unit = f"flag-{percent_stem(str(key))}"
    try:
        safe_segment(f"merge.{unit}")
    except StoreRefused:
        return None
    return unit


def _until_rank(until: str) -> tuple:
    """RR P6's order of a rejected record: the day it is refused until,
    the greatest winning; a day that is no real date counts as the
    earliest."""
    from .tree_checks import real_day

    if not _UNTIL_RE.fullmatch(until or "") or not real_day(until):
        return (0, "")
    return (1, until)


def decision_of(project, key: str) -> dict | None:
    """The one removal decision of ``key`` RR P6 picks: a stored
    ``approved`` one; else the first ``open`` one in
    ``decisions_list``'s order; else the ``rejected`` record whose
    ``values.until`` is the greatest real day (one with no readable
    ``until`` counts as the earliest); else ``None``. Two records equal
    under the rule: the first in ``decisions_list``'s order. No
    ``opened``, ``settled`` or other time of a record is compared."""
    from ..state.decisions import decisions_list

    unit = unit_of(key)
    if unit is None:
        return None
    ident = f"merge.{unit}"
    opened: dict | None = None
    rejected: tuple | None = None
    for _qualified, record in decisions_list(project, kind="merge"):
        if str(record.get("id", "")) != ident:
            continue
        status = str(record.get("status", "") or "")
        if status == "approved":
            return record
        if status == "open":
            if opened is None:
                opened = record
            continue
        if status == "rejected":
            until = str((record.get("values") or {}).get("until", "") or "")
            rank = _until_rank(until)
            if rejected is None or rank > rejected[0]:
                rejected = (rank, record)
    if opened is not None:
        return opened
    return rejected[1] if rejected else None


def cleanup_ready(project, key: str) -> bool:
    """Whether the flag may be removed without another question (3.3): its
    flags state is on, and ``removal`` is ``auto`` or the picked decision
    is stored ``approved``. Only ``StoreCorrupt`` and ``ConfigError`` leave
    it (5.1)."""
    from .settings import state as flags_state, value as flags_value
    from ..config import load
    from ..state.store import root_of

    root = root_of(project)
    config = load(Path(root) / ".factory" / "factory.toml")
    data = config.data["flags"]
    if flags_state(data) != "on":
        return False
    if str(flags_value(data, "removal") or "") == "auto":
        return True
    record = decision_of(root, key)
    return bool(record) and record.get("status") == "approved"


def _members(root, config, site=None) -> tuple:
    """The members the flag rows serve (3.5, ORDER.md 9.3): ``("",)`` in a
    single project; ``(site.name,)`` in a run that names a member; every
    name of ``VH.names(config)`` in a hub-level run. Every caller loops over
    it and passes ``repo=<member>`` to each ``TC``, ``SCK`` and ``ST.value``
    call it makes."""
    from ..hub import is_hub, names as hub_names

    if site is not None:
        name = getattr(site, "name", "") or ""
        return (name,)
    if not is_hub(config):
        return ("",)
    return tuple(str(one) for one in hub_names(config))


def due(project, run: str, *, repo: str = "") -> list[dict]:
    """The run's own measured sweep (D6): one row ``{key, rel, finding}`` a
    ``remove-due`` finding of ``GS.sweep_data(root, run)`` whose path is a
    flag record's. At a hub the member named by ``repo`` (3.5,
    WR-hub-deliver-5): the member is chosen through the flag record the
    finding's path names — the path is the record's at the hub root, not
    the member's. Raises what ``sweep_data`` raises."""
    from ..gates.gate_sweep import sweep_data
    from ..state.artifacts import key_of_stem
    from ..state.store import root_of

    rows: list[dict] = []
    seen: set[str] = set()
    for record in sweep_data(root_of(project), run):
        if not isinstance(record, dict):
            continue
        for finding in (record.get("findings") or []):
            if not isinstance(finding, dict):
                continue
            if not str(finding.get("spec_ref", "")).startswith("remove-due"):
                continue
            path = str((finding.get("location") or {}).get("path", "") or "")
            if repo and not _finding_of_member(project, path, repo):
                continue
            key = key_of_stem(Path(path).stem)
            if key is None or key in seen:
                continue
            seen.add(key)
            rows.append({"key": key, "rel": path, "finding": finding})
    return rows


def _finding_of_member(root, path: str, repo: str) -> bool:
    """Whether a remove-due finding is the member's (3.5,
    WR-hub-deliver-5): the member is chosen through the flag record the
    finding's path names — the path is the record's at the hub root — or,
    when no record stands, through the story the record named."""
    from ..state.artifacts import key_of_stem
    from ..state.store import root_of
    from . import tree_checks as TC

    key = key_of_stem(Path(path).stem)
    if key is None:
        return False
    record = _record(root_of(root), key)
    if record is None:
        return False
    return TC._member_record(root_of(root), dict(record), repo)


def _run_site(root, run_id: str):
    """The run's member as the rows' site (3.5, WR-hub-deliver-6): the run
    record's ``repository``, read when the frame gave no site — the
    survey-only row ``hub_usage`` never sets ``ctx.site``. ``None`` names
    no member."""
    if not run_id:
        return None
    from types import SimpleNamespace
    from ..state.runs import run_require
    from ..state.store import StoreRefused

    try:
        record = run_require(root, run_id) or {}
    except StoreRefused:
        return None
    name = str(record.get("repository", "") or "")
    return SimpleNamespace(name=name) if name else None


def open_removals(ctx, *, site=None) -> None:
    """The checkpoint row ``flag_removals`` (after ``decide``): a ``maintain``
    run that a lock entry names, flags on and ``removal = "human"``, opens
    the ``merge.flag-<stem>`` decision of each due flag whose picked
    decision is absent or a ``rejected`` one whose ``until`` has passed
    (TOP, "Removal"). Raises nothing: a fault of the rows is a line of
    ``ctx.errors``."""
    try:
        effective = site or getattr(ctx, "site", None) \
            or _run_site(ctx.root, str(getattr(ctx, "run_id", "") or ""))
        opened = _open_removals(ctx.root, ctx, site=effective)
    except _faults() as exc:  # 5.1: the row never raises, the close stands
        if _serious(exc):
            raise
        ctx.errors.append(f"the flags removal question could not be read: {exc}")
        return
    for row in opened:
        ctx.opened.append(row)


def _open_removals(root, ctx, *, site=None) -> list[dict]:
    from .settings import state as flags_state, value as flags_value
    from ..config import load
    from ..state.store import locked, now

    frame = getattr(ctx, "frame", None)
    if str(getattr(frame, "workflow", "") or "") != "maintain":
        return []
    config = load(Path(root) / ".factory" / "factory.toml")
    if flags_state(config.data["flags"]) != "on":
        return []
    if not _run_is_locked(root, getattr(ctx, "run_id", "")):
        return []
    if str(flags_value(config.data["flags"], "removal") or "") != "human":
        return []
    today = now()[:10]
    opened: list[dict] = []
    # 5.2: the row reads, decides and writes under flush.lock; 5.3: the one
    # read that may replace a record is this read, under the lock.
    with locked(root, "flush.lock", 3):
        for repo in _members(root, config, site):
            opened.extend(_open_removals_member(root, ctx, config, today, repo))
    return opened


def _open_removals_member(root, ctx, config, today: str, repo: str) -> list[dict]:
    """The removal questions of one member's due flags (3.5); the caller
    holds flush.lock (5.2)."""
    opened: list[dict] = []
    for row in due(root, getattr(ctx, "run_id", ""), repo=repo):
        key = row["key"]
        unit = unit_of(key)
        if unit is None:
            continue  # D4: no decision id, no question
        record = decision_of(root, key)
        if record is not None and _still_waiting(record, today):
            continue
        if not _cycle_replaceable(root, ctx.cycle, f"merge.{unit}", today):
            continue  # 5.3: the cycle's own record is not a passed one
        from ..state.surveys.packet import open_unit_decision

        opened.append(open_unit_decision(
            root, cycle=ctx.cycle, kind="merge", unit=unit,
            detail=_removal_detail(root, key, record, today),
            run=getattr(ctx, "run_id", ""),
        ))
    return opened


def _cycle_replaceable(root, cycle: str, ident: str, today: str) -> bool:
    """5.3: the decision record of ``cycle`` is replaced only when it is a
    ``rejected`` one whose ``until`` has passed; a record absent from the
    cycle replaces nothing."""
    from ..state.decisions import decisions_list

    mine = [record for qualified, record in decisions_list(root, kind="merge")
            if str(record.get("id", "")) == ident
            and str(qualified).rsplit("@", 1)[-1] == cycle]
    if not mine:
        return True
    record = mine[0]
    if str(record.get("status", "")) != "rejected":
        return False
    until = str((record.get("values") or {}).get("until", "") or "")
    return bool(until) and not _real_future_day(until, today)


def _still_waiting(record: dict, today: str) -> bool:
    """Whether the picked decision still answers the question: an ``open``
    or ``approved`` one, or a ``rejected`` one whose ``until`` is ahead of
    today (5.3: only a passed ``until`` is replaced, the one read under the
    lock)."""
    status = str(record.get("status", "") or "")
    if status in ("open", "approved"):
        return True
    if status == "rejected":
        until = str((record.get("values") or {}).get("until", "") or "")
        if until and _real_future_day(until, today):
            return True
    return False


def _run_is_locked(root, run: str) -> bool:
    from ..state.locks import lock_entries

    if not run:
        return False
    return any(str(one.get("run", "")) == str(run)
               for one in lock_entries(root))


def _removal_detail(root, key: str, record: dict | None, today: str) -> dict:
    """The packet's sections (TOP, "Removal"; RR L3): the flag's title and
    lifetime, its removal condition, the story that turned it on and the
    release that shipped that; the question; the three answers as
    commands, and the sentence that says what ``until`` is for."""
    from ..state.store import root_of

    root = root_of(root)
    if record is None:
        record = {}
    title = str(record.get("title", "") or key)
    lifetime = str(record.get("lifetime", "unknown") or "unknown")
    condition = str(record.get("remove_when", "") or "none written")
    unit = unit_of(key)
    ident = f"merge.{unit}"
    decided = [
        f"the flag {key} ({title}) is temporary, lifetime {lifetime}",
        f"its removal condition: {condition}",
    ]
    try:
        enabled_by = _delivered_enable(root, key)
    except _faults() as exc:
        enabled_by = ""
        decided.append(f"not measured: the story that turned flag {key} on "
                       f"cannot be read: {exc}")
    released = _delivering_version(root, enabled_by) if enabled_by else ""
    if enabled_by:
        decided.append(f"the story that turned it on: {enabled_by}")
    if released:
        decided.append(f"the release that shipped that: {released}")
    decided.append("is the flag now on for everyone?")
    decided.append("until is for rejecting a flag's removal: the flag is not "
                   "asked about again before that day.")
    recommended = [
        f"{ident} approve",
        f"{ident} reject until=<yyyy-mm-dd>",
        "/vsdd-factory:author flag",
    ]
    return {
        "summary": f"remove flag {key}: is it on for everyone?",
        "decided": decided,
        "recommended": recommended,
    }


def _delivered_enable(root, key: str) -> str:
    """The story that turned the flag on (TOP, "Removal"): the delivered
    story naming ``key`` with ``flag_change: enable``, read through
    ``decisions.story_done`` (D3's one fact). ``""`` with none; a fault of
    5.1's tuple leaves the call — the caller answers the not-measured line
    (WR-flags-lifecycle-8)."""
    from ..state import catalogue
    from ..state.decisions import story_done

    entries = list(catalogue.index(root).values())
    for entry in sorted(entries, key=lambda one: str(one.id)):
        if entry.kind != "story" or not entry.readable:
            continue
        front = entry.frontmatter
        if str(front.get("flag", "")) == key \
                and str(front.get("flag_change", "")) == "enable" \
                and story_done(root, str(entry.id)):
            return str(entry.id)
    return ""


def _delivering_version(root, story: str) -> str:
    """The version of the cycle whose closure holds the story's merged sha
    (TOP, "Removal", row 7: "the release that shipped that"), through the
    cycles' own readers; D3's fact read, never retyped. ``""`` when no
    cycle record names a version."""
    from ..state.cycles import (
        closure_read,
        cycles_dir,
        cycle_read,
    )

    directory = cycles_dir(root)
    if not directory.is_dir():
        return ""
    for entry in sorted(directory.iterdir()):
        if not entry.is_dir() or entry.name == "_standing":
            continue
        closure = closure_read(root, entry.name, "story", story)
        if closure is None:
            continue
        if not (closure.get("delivery") or {}).get("merged_sha"):
            continue
        record = cycle_read(root, entry.name)
        version = str((record or {}).get("version", "") or "")
        if version:
            return version
    return ""


# --------------------------------------------------------------------------
# The cleanup story (3.3; D7; RR P3 stage 1, P5)


def _served(finding: dict, units: list, lines: list) -> tuple:
    """The pair ``cleanup`` answers on every served path (3.3): the units
    and the lines, ``_served`` building every pair."""
    return units, lines


def cleanup(root, *, cycle: str, run: str, finding: dict, repo: str = ""):
    """The answer to a ``remove-due`` finding (H3): ``None`` when the base's
    writer serves it — the finding is no removal's, or its path is no flag
    record's; ``([unit], [])`` when the story is written and admitted, the
    unit's ``fixes`` the finding's key; ``([], [line])`` otherwise: not in
    due, not ready, a row of 5.1. Raises nothing."""
    try:
        return _cleanup(root, cycle=cycle, run=run, finding=finding, repo=repo)
    except _faults((_admission_faults())) as exc:
        if _serious(exc):
            raise
        key = str(finding.get("key", "") or "")
        return _served(finding, [], [f"finding {key}: {exc}"])


def _admission_faults() -> tuple:
    from ..hub import HubError
    from ..state.admission import AdmissionError
    from ..state.worktrees import WorktreeError

    return (AdmissionError, WorktreeError, HubError)


def _cleanup(root, *, cycle: str, run: str, finding: dict, repo: str):
    from ..state.artifacts import key_of_stem
    from ..state.store import root_of

    root = root_of(root)
    if not str(finding.get("spec_ref", "")).startswith("remove-due"):
        return None
    path = str((finding.get("location") or {}).get("path", "") or "")
    key = key_of_stem(Path(path).stem)
    if key is None:
        return None
    fkey = str(finding.get("key", "") or "")
    try:
        record = _record(root, key)
    except _faults() as exc:
        return _served(finding, [], [f"finding {fkey}: the flag record "
                                     f"cannot be read: {exc}"])
    if record is None:
        return None
    due_keys = {row["key"] for row in due(root, run, repo=repo)}
    if key not in due_keys:
        return _served(finding, [], [f"finding {fkey}: no measured sweep of "
                                     f"this run found flag {key} due"])
    unit = unit_of(key)
    if not cleanup_ready(root, key):
        if unit is None:
            return _served(finding, [], [f"finding {fkey}: {_UNASKABLE}"])
        return _served(finding, [], [_M4.format(fkey=fkey, flag=key, unit=unit)])
    ident = _draft(root, cycle, key) or _write_cleanup(
        root, cycle=cycle, run=run, key=key, finding=finding, repo=repo)
    from ..state import admission

    unit_row = admission.admit(root, cycle=cycle, story=ident, run=run,
                               admitted_by=run)
    row = dict(unit_row) if isinstance(unit_row, dict) else {"id": ident}
    row["fixes"] = [fkey]  # an array of the key: the story-unit schema's cell
    return _served(finding, [row], [])


def _record(root, key: str):
    """The flag's record, read through the checks' one reader; a fault of
    5.1's tuple leaves the call, the callers answering the line."""
    from . import story_checks as SCK

    return SCK.records(root).get(key)


def _draft(root, cycle: str, key: str) -> str | None:
    """A draft cleanup story of the cycle for ``key`` (3.3, 5.2): neither
    delivered nor descoped, admitted again by the caller. ``None`` when
    there is none."""
    from ..frontmatter import split as split_frontmatter
    from ..state.cycles import closure_read

    directory = Path(root) / ".factory" / "stories"
    if not directory.is_dir():
        return None
    for path in sorted(directory.rglob("*.md")):
        try:
            front, _body = split_frontmatter(
                path.read_text(encoding="utf-8"))
        except (ValueError, OSError, UnicodeDecodeError):
            continue
        if str(front.get("flag", "")) != key:
            continue
        if str(front.get("flag_change", "")) != "remove":
            continue
        if str(front.get("cycle", "")) != cycle:
            continue
        ident = str(front.get("id", "") or path.stem)
        closure = closure_read(root, cycle, "story", ident)
        if closure is not None and (
                (closure.get("delivery") or {}).get("merged_sha")
                or closure.get("descoped")):
            continue  # delivered or descoped: not the draft
        return ident
    return None


def _mint_rel(ident: str) -> str:
    """The record path the mint's two writers share (RR P3): the one
    ``artifacts.path_for`` lookup and its one error text, for the mint's
    ``render`` and for the stage-1 mint in the mount alike."""
    from ..state.artifacts import ArtifactError, path_for

    hit = path_for(ident)
    if hit is None:
        raise ArtifactError(f"no artifact kind matches identifier {ident!r}")
    _kind, rel = hit
    return rel


def _write_cleanup(root, *, cycle: str, run: str, key: str, finding: dict,
                   repo: str = "") -> str:
    """The cleanup story (RR P3): on a team clone its id is taken inside a
    sync — the first statement is the call of ``MT.mint``, before any file
    lock, with ``values`` the finding's key, the flag and the cycle, and
    ``render`` the story's one text builder at ``artifacts.path_for``'s
    path (T-MINT). ``MT.mint`` answering ``off`` (team use off; a hub,
    where team use is refused) runs the stage-1 mint below: the id from
    ``artifacts.next_id``, the file written by rename under
    ``locked(root)`` and checked by ``artifacts.check_text``. Admitted by
    the caller. Returns the id; a mint that is neither ``ok`` nor ``off``
    is the line ``finding <key>: <error> <remedy>`` through ``cleanup``'s
    catcher, no story written and nothing admitted."""
    from ..state import minting as MT
    from ..state.artifacts import ArtifactError
    from ..state.store import root_of

    root = root_of(root)

    def render(ident: str):
        return (_mint_rel(ident),
                _cleanup_text(ident, cycle, key, finding, repo).encode("utf-8"))

    values = {"source": str(finding.get("key", "") or ""), "flag": key,
              "cycle": cycle}
    answer = MT.mint(root, "story", "0", values, render, run=run)
    if answer.get("ok"):
        return str(answer["id"])
    if answer.get("state") != "off":
        detail = " ".join(str(answer.get(part, ""))
                          for part in ("error", "remedy")
                          if str(answer.get(part, "")))
        raise ArtifactError(detail)

    # Stage 1, team use off (RR P3, stage 1): the mint in the mount. The
    # id, the render, the check and the write stand inside one
    # ``locked(root)``; the write goes through the store's
    # ``write_via_tmp`` and refuses an existing path (5.2): no story
    # another writer minted in between is overwritten, and a kill leaves
    # a draft, never a ``.tmp`` beside the story.
    from ..state.artifacts import check_text, next_id
    from ..state.store import locked, write_via_tmp

    with locked(root):
        ident = next_id(root, "story", "0")
        rel = _mint_rel(ident)
        text = _cleanup_text(ident, cycle, key, finding, repo)
        problems = check_text(rel, text, config=_config_of(root))
        if problems:
            raise ArtifactError("; ".join(str(one) for one in problems))
        target = Path(root) / rel
        if target.exists():
            raise ArtifactError(
                f"{rel} exists: another writer minted {ident}; mint again")
        write_via_tmp(target, text.encode("utf-8"))
    return ident


def _cleanup_text(ident: str, cycle: str, key: str, finding: dict,
                  repo: str) -> str:
    """The story's text (D7): a fix story's frontmatter keys in their order,
    then ``flag`` and ``flag_change: remove``; ``repo`` after ``kind`` when
    one is given (RR P5); the body the four criteria of TOP.

    A value the key reaches — ``title``, ``source``, ``flag`` — stands in
    the line this function wrote while the story record's frontmatter
    reader reads that line back as the same text, and stands written by the
    product's one frontmatter writer,
    :func:`state.registers.render_frontmatter`, where the reader refuses
    the line or reads another value out of it (co-final-product-168-C1-3:
    a bare value with an underscore is outside the subset). A value no
    form of the subset carries on one line is refused in one plain
    sentence that names the flag spelled with ``repr`` and the character:
    the caller's catcher answers ``finding <key>: ...`` with exit 1 and no
    story written. The title's text alone is cut, never the key of the
    ``flag`` line, as far as keeps its rendered line inside the registry's
    flat-frontmatter line cap (artifacts.``_FLAT_LINE_LIMIT``, the
    ``frontmatter_invalid`` a story record is refused for): a key of at
    most 179 characters keeps the base's title bytes. The cut measures the
    line as the writer's home writes it — a double quote and a backslash
    stand in the home's rendering longer than they stand in the key — and
    the home's cap refusal is read as still too long, so a key the base
    refused only for its title's length is cut and written
    (fix-flag-cleanup-key-C1-3)."""
    from ..frontmatter import FrontmatterError, parse as parse_frontmatter
    from ..state.artifacts import _FLAT_LINE_LIMIT, ArtifactError
    from ..state.registers import render_frontmatter
    from ..state.store import StoreRefused

    def keyed(name: str, value: str, own: str) -> str:
        """The line ``name: <value>``: the writer's own line while the
        reader reads it back as the same text, else the line
        :func:`render_frontmatter` renders; a value that survives neither
        is one plain refusal — the line-break sentence when the value
        carries a character the reader's own splitting breaks a line at
        (frontmatter.``_split_index`` splits where :meth:`str.splitlines`
        does, measured with its own rule), else the generic sentence."""
        try:
            read = parse_frontmatter(f"---\n{own}\n---\n").get(name)
        except FrontmatterError:
            pass
        else:
            if read == value:
                return own
        rendered = render_frontmatter([(name, value)]).splitlines()[1]
        try:
            if parse_frontmatter(f"---\n{rendered}\n---\n").get(name) == value:
                return rendered
        except FrontmatterError:
            pass
        brk = next((ch for ch in value
                    if len(("x" + ch + "x").splitlines()) > 1), None)
        why = (f"'s character {brk!r} is a line break, which a story "
               "record's frontmatter carries on no one line"
               if brk is not None else
               " is outside the story record's frontmatter subset in every "
               "form of the subset")
        raise ArtifactError(f"flag {key!r}: the {name} value{why}")

    fkey = str(finding.get("key", "") or "")[:TEXT_MAX]
    title = f"Remove flag {key}"

    def title_line(value: str, own: str) -> str:
        """The title's line as the writer's home writes it, without the
        home's cap refusal: a line the home refuses for its length reads
        as one line over the cap, so the cut loop cuts on — and the home
        is asked again once the cut made the line short enough."""
        try:
            return keyed("title", value, own)
        except StoreRefused as err:
            if err.code != "bad_text":
                raise
            return "x" * (_FLAT_LINE_LIMIT + 1)

    while len(title_line(title, f'title: "{title}"')) > _FLAT_LINE_LIMIT:
        title = title[:-1]
    head = [
        "---",
        f"id: {ident}",
        keyed("title", title, f'title: "{title}"'),
        "status: draft",
        f"cycle: {cycle}",
        "kind: fix",
    ]
    if repo:
        head.append(f"repo: {repo}")
    head += [
        "priority: P0",
        "criticality: medium",
        "contracts: []",
        keyed("source", fkey, f'source: "{fkey}"'),
        keyed("flag", key, f"flag: {key}"),
        "flag_change: remove",
        "---",
        "",
    ]
    criteria = (
        "no read of the key remains in the product's source",
        "no test sets the key or is still named for it",
        "the flag's definition is gone from the definitions files",
        "a regression test shows the on behaviour with no flag set",
    )
    body = ["## Acceptance criteria", ""]
    body += [f"- {line}" for line in criteria]
    return "\n".join(head) + "\n".join(body) + "\n"


# --------------------------------------------------------------------------
# The deferred item (3.4; D5; RR L1)


def _kept(written: list, retired: list, problems: list) -> dict:
    """The answer of :func:`items`, built on every path (3.4)."""
    return {"written": written, "retired": retired, "problems": problems}


def keep_items(ctx, *, site=None) -> None:
    """The checkpoint row ``flag_items`` (after ``closure``): the register of
    deferred items brought in line with the live temporary flags (3.4).
    Nothing while no lock entry names the run. Raises nothing: a fault of
    the rows is a line of ``ctx.errors``."""
    try:
        if not _run_is_locked(ctx.root, getattr(ctx, "run_id", "")):
            return
        config = _config_of(ctx.root)
        effective = (getattr(ctx, "site", None)
                     or _run_site(ctx.root, str(getattr(ctx, "run_id", "") or "")))
        answer = items(ctx.root, config, site=effective)
    except _faults() as exc:
        if _serious(exc):
            raise
        ctx.errors.append(f"the flags items could not be read: {exc}")
        return
    ctx.errors.extend(answer.get("problems", []))


def items(root, config, *, site=None) -> dict:
    """The register's flag items (3.4): ``written``, the deferred item of
    each live temporary flag that has none; ``retired``, the item of every
    flag removed, dropped or made permanent; ``problems``, the rows of 5.1.
    Nothing while flags are not on. At a hub every member is served in turn
    (3.5): a member that cannot be measured is one line of ``problems``.
    Read, decide and write under ``flush.lock`` (5.2); the lock's gate is
    the row's, and a busy register is a line of ``problems``."""
    from .settings import state as flags_state
    from ..state.store import StoreBusy, locked, root_of

    root = Path(root_of(root))
    if flags_state(config.data["flags"]) != "on":
        return _kept([], [], [])
    try:
        with locked(root, "flush.lock", 3):
            written: list[str] = []
            retired: list[str] = []
            problems: list[str] = []
            for repo in _members(root, config, site):
                try:
                    part = _kept_locked(root, config, repo=repo)
                except _faults() as exc:
                    if _serious(exc):
                        raise
                    who = f"member {repo}: " if repo else ""
                    problems.append(f"{who}the flag items cannot be read: {exc}")
                    continue
                written.extend(part["written"])
                retired.extend(part["retired"])
                problems.extend(part["problems"])
            return _kept(written, retired, problems)
    except StoreBusy as exc:
        return _kept([], [], [f"the flag items could not be written: "
                              f"the register is busy: {exc}"])


def _kept_locked(root, config, *, repo: str = "") -> dict:
    from . import records as RC
    from . import story_checks as SCK
    from .settings import value as flags_value
    from ..state import registers as REG
    from ..state.artifacts import percent_stem

    written: list[str] = []
    retired: list[str] = []
    problems: list[str] = []
    try:
        known = SCK.records(root)
    except _faults() as exc:
        problems.append(f"the flag records cannot be read: {exc}")
        return _kept(written, retired, problems)
    if repo:
        known = {key: record for key, record in known.items()
                 if str(record.get("repo", "")) == repo
                 or _story_of_repo(root, record, repo)}
    removal = str(flags_value(config.data["flags"], "removal")
                  or "human")
    ours: dict[str, tuple[str, dict, str]] = {}
    for key, record in known.items():
        rel = RC.rel_of(key)
        if rel is None:
            continue
        ours[f"flag-{percent_stem(key)}.md"] = (key, record, rel)
    _retire_ours(root, ours, retired, problems)
    for name, (key, record, record_rel) in sorted(ours.items()):
        rel = f"deferred/{name}"
        path = root / ".factory" / rel
        if path.is_file():
            continue
        if not _item_wanted(root, key, record, problems):
            continue
        try:
            day = _record_day(root, record_rel)
            if not day:
                continue  # no commit holds the record yet: the next checkpoint
            problems_left = REG.write_checked(root, config,
                                              f".factory/{rel}",
                                              _item_text(key, day, removal),
                                              ("deferred",), replace=False)
        except _faults() as exc:
            problems.append(f"the item of flag {key} could not be written: {exc}")
            continue
        if problems_left:
            first = problems_left[0]
            why = (f"{getattr(first, 'code', '')}: {getattr(first, 'message', '')}"
                   if hasattr(first, "code") else str(first))
            problems.append(f"the item of flag {key} could not be written: {why}")
            continue
        written.append(rel)
    return _kept(written, retired, problems)


def _story_of_repo(root, record: dict, repo: str) -> bool:
    """Whether the record's enabling story is a story of the member (3.5)."""
    from ..config import ConfigError
    from ..hub import HubError
    from ..state.artifacts import ArtifactError
    from ..state.hub import unit_site

    story = str(record.get("story", "") or "")
    if not story:
        return False
    try:
        return unit_site(root, "story", story).name == repo
    except (HubError, ArtifactError, ConfigError, OSError, ValueError):
        return False


def _item_wanted(root, key: str, record: dict, problems: list) -> bool:
    """D5's writer rule: a record ``active``, ``live``, ``temporary``."""
    from . import records as RC

    if str(record.get("status", "")) != "active":
        return False
    if str(record.get("lifetime", "")) != "temporary":
        return False
    try:
        return RC.state(root, record) == "live"
    except _faults() as exc:
        problems.append(f"the state of flag {key} cannot be read: {exc}")
        return False


def _retire_ours(root, ours: dict, retired: list, problems: list) -> None:
    """Retire the item of a flag removed, dropped or made permanent — 5.3's
    proof first: the item's ``source`` is D5's for that record. A person's
    own ``flag-*.md`` stays."""
    from ..frontmatter import split as split_frontmatter
    from ..state import registers as REG

    directory = root / ".factory" / "deferred"
    if not directory.is_dir():
        return
    for path in sorted(directory.glob("flag-*.md")):
        name = path.name
        held = ours.get(name)
        if held is None:
            continue  # any other flag-*.md is left
        key, record, _rel = held
        if not _item_retirable(root, key, record, problems):
            continue
        try:
            front, _body = split_frontmatter(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, ValueError) as exc:
            problems.append(f"the item of flag {key} cannot be read: {exc}")
            continue
        if str(front.get("source", "")) != _item_source(key):
            continue  # not ours by 5.3's proof
        try:
            answer = REG.retire(root, root / ".factory" / "deferred" / name,
                                config=_config_of(root))
        except _faults() as exc:
            problems.append(f"the item of flag {key} could not be retired: {exc}")
            continue
        if answer.get("ok", True):
            retired.append(f"deferred/{name}")
        else:
            problems.append(f"the item of flag {key} could not be retired: "
                            f"{answer.get('error', '')}")


def _item_retirable(root, key: str, record: dict, problems: list) -> bool:
    """Whether the record asks its item retired (3.4): removed, dropped or
    permanent."""
    from . import records as RC

    if str(record.get("status", "")) == "dropped":
        return True
    if str(record.get("lifetime", "")) == "permanent":
        return True
    try:
        return RC.state(root, record) == "removed"
    except _faults() as exc:
        problems.append(f"the state of flag {key} cannot be read: {exc}")
        return False


def _item_source(key: str) -> str:
    """D5: the item's ``source``, ``flag:<key>`` with the key without
    control characters, cut at ``TEXT_MAX`` — the one home of the text the
    item is written with and of the proof 5.3 retires by."""
    clean = "".join(ch for ch in key if ch.isprintable())[:TEXT_MAX]
    return f"flag:{clean}"


def _item_text(key: str, day: str, removal: str = "human") -> str:
    """The deferred item's text (D5, RR L1): ``title``, ``source``
    (:func:`_item_source`), ``target``, ``decided`` the day the flag's
    record was committed — every clone reads the same day — and no body
    but D4's line when no decision can ask, under ``removal = "human"``
    alone: under ``auto`` the cleanup story is written at once, so the
    line's ways out are not the flag's (WR-flags-lifecycle-10). The texts
    are cut: the title at ``TEXT_MAX``, the source by
    :func:`_item_source`."""
    year, month, rest = day.split("-")
    decided = _dt.date(int(year), int(month), int(rest))
    pairs = [
        ("title", f"Remove flag {key}"[:TEXT_MAX]),
        ("source", _item_source(key)),
        ("target", "unscheduled"),
        ("decided", decided),
    ]
    body = ""
    if removal == "human" and unit_of(key) is None:
        body = _UNASKABLE + "\n"
    from ..state.registers import render_frontmatter

    return render_frontmatter(pairs) + body


def _record_day(root, record_rel: str) -> str:
    """The committer day of the commit that added the record (RR L1): the
    last line ``git log --diff-filter=A --format=%cs`` prints in the mount.
    A record no commit holds prints nothing: the caller writes no item (the
    rule is stateless; the flush commits the record). A git fault is
    ``StoreRefused("git_failed")``: a line of ``problems``, as 5.1's row."""
    from ..state.store import git

    inner = (record_rel[len(".factory/"):]
             if record_rel.startswith(".factory/") else record_rel)
    out = git(Path(root) / ".factory", "log", "--diff-filter=A",
              "--format=%cs", "--", inner)
    days = [line.strip() for line in out.splitlines() if line.strip()]
    return days[-1] if days else ""


def _config_of(root):
    from ..config import load

    return load(Path(root) / ".factory" / "factory.toml")


# --------------------------------------------------------------------------
# The packets (3.5; D10, RR L3)


def _plan_checks():
    """flags-plan's module, imported where it is called (section 4): the
    tree holds it at the meeting; until then ``None``, and the packet rows
    name the promise."""
    try:
        from ..flags import plan_checks
    except ImportError:
        return None
    return plan_checks


def packet_spec(root, cycle: str, detail: dict) -> list[str]:
    """The ``spec`` packet's flag lines (D10, RR L3): the system and its
    record, the proposal's counts, the overrides, and the line that says
    whether this approval needs ``flags=``. With no ``[flags]`` table the
    row prints nothing; a table that holds ``detected = false`` and names
    no source prints the no-system sentence alone (ORCH-709: the packet of
    every ingested project without a flag system said nothing else in
    words whose values were all empty)."""
    if str(detail.get("_kind", "")) != "spec":
        return []
    record = {"accepted": [str(a) for a in (detail.get("accepted") or [])]}
    conf = confirmation(root, record)
    if conf.error:
        return ["- " + _M5.format(file=conf.error.split(":")[0],
                                  why=conf.error)]
    table = _table_of(root)
    if table is None:
        return []
    source = str(table.get("source", "") or "")
    decision = str(table.get("decision", "") or "")
    standard = str(table.get("standard", "") or "")
    removal = str(table.get("removal", "") or "")
    detected = table.get("detected") is True
    lines: list[str] = []
    if source or detected:
        # ORCH-709: an ingested project without a flag system holds
        # ``[flags]`` with ``detected = false`` alone — the system's line
        # and the record's line print only where a system stands.
        lines.append(f"- the flag system: source {source}, standard {standard}, "
                     f"removal answered by {removal}")
        lines.append(f"- the record {decision}{_record_title(root, decision)}")
    declined = str(table.get("declined", "") or "")
    if declined:
        lines.append(f"- the proposal was declined: {declined}")
    lines.extend(_choice_counts(root))
    lines.extend(_override_lines(root))
    if conf.needed:
        lines.append(f"- {_m1('spec', decision, source)}")
    else:
        lines.append("- This approval confirms no flag system: a plain "
                     "approve; flags= is refused.")
    return lines


def _table_of(root):
    try:
        return _flags_table(root)
    except _Unreadable:
        return None


def _record_title(root, decision: str) -> str:
    try:
        from ..state.artifacts import load_artifact

        artifact = load_artifact(root, f"specs/records/{decision}.md")
        return f' ("{str(artifact.frontmatter.get("title", "") or "")}")'
    except _faults():
        return ""


def _choice_counts(root) -> list[str]:
    """``PC.choice``'s counts, one line; until flags-plan is on the tree the
    line names the promise (section 4, EARLY CUT)."""
    PC = _plan_checks()
    if PC is None:
        return ["- the flag system's counts wait for flags-plan (F-FILL)"]
    try:
        choice = PC.choice(root)
        counts = (choice.metrics or {}).get("counts", {})
    except _faults() as exc:
        return [f"- the flag system's counts cannot be read: {exc}"]
    if not counts:
        return []
    listed = ", ".join(f"{key} {value}" for key, value in counts.items())
    return [f"- the proposal's counts: {listed}"]


def _override_lines(root) -> list[str]:
    from .settings import overrides as st_overrides

    try:
        config = _config_of(root)
        names = st_overrides(config.data["flags"])
    except _faults() as exc:
        return [f"- the overrides cannot be read: {exc}"]
    if not names:
        return []
    return [f"- the person's overrides in force: {', '.join(names)}"]


def packet_plan(root, cycle: str, detail: dict) -> list[str]:
    """The ``plan`` packet's flag lines (D10): a line a departure."""
    from ..state.gitrun import GitError

    if str(detail.get("_kind", "")) != "plan":
        return []
    PC = _plan_checks()
    if PC is None:
        return ["- the flag departures wait for flags-plan (F-FILL)"]
    try:
        rows = PC.departures(root, cycle)
    except (GitError, ValueError, *_faults()) as exc:
        # ORCH-353: since flags-plan's sync round departures catches nothing
        # of its own; these two rise by its code and 5.1's tuple holds
        # neither (flags-plan's own callers catch theirs, not this packet's)
        return [f"- the flag departures cannot be read: {exc}"]
    return [f"- {row.get('story', '')}: {row.get('reason', '')} "
            f"(flag {row.get('flag', '')})" for row in rows]


# --------------------------------------------------------------------------
# The release section (3.5; D8)


def packet_release(root, cycle: str, detail: dict) -> list[str]:
    """The ``release`` packet's section "### Feature flags" (D8):
    ``RELEASE_ROWS``, nine ``(name, fn)`` in TOP's order, one loop,
    ``ITEM_ROWS`` lines each, then "(and <n> more)"; ``requested`` the
    state's one line; off nothing. At a hub each member's rows stand under
    its ``<name>:`` line, read over the member's own integration worktree
    (3.5); a member that cannot be measured gives its line — the hub as
    such is no longer "not measured"."""
    if str(detail.get("_kind", "")) != "release":
        return []
    config = _config_of(root)
    lines: list[str] = []
    for repo in _members(root, config):
        try:
            view = _release_view(root, cycle, repo=repo)
        except _faults() as exc:
            if _serious(exc):
                raise
            member_lines = [f"not measured: {exc}"]
        else:
            if view["state"] == "off":
                continue
            if view["state"] == "requested":
                member_lines = [view["not_on"]]
            else:
                member_lines = []
                for _name, fn in RELEASE_ROWS:
                    try:
                        rows = fn(view)
                    except _faults() as exc:
                        if _serious(exc):
                            raise
                        rows = [f"not measured: {exc}"]
                    member_lines.extend(rows[:ITEM_ROWS])
                    if len(rows) > ITEM_ROWS:
                        member_lines.append(f"(and {len(rows) - ITEM_ROWS} more)")
        if repo:
            lines.append(f"### Feature flags — {repo}:")
            lines.extend(f"- {row}" for row in member_lines)
        else:
            lines.append("### Feature flags")
            lines.extend(f"- {row}" for row in member_lines)
    if len(_members(root, config)) > 1:
        lines.insert(0, "### Feature flags")
    return lines


def _not_there_yet(tree) -> str:
    """The line for a project whose integration worktree does not stand
    yet: :func:`worktrees.integration_path` only builds the path, and the
    sweep and the wave gates are what stand the worktree up, so a project
    before its first one answers the way on instead of git's complaint at
    the missing path (widen-flags-lifecycle-r2-C1-1)."""
    if tree is None or Path(tree).is_dir():
        return ""
    return (f"not measured: the integration worktree is not there yet "
            f"({tree}): the next sweep or wave gate makes it")


def _release_view(root, cycle: str, *, repo: str = "") -> dict:
    """Everything one section reads, read once (D8): the flags state, the
    cycle's delivered stories, the removal rows over the integration
    worktree, and the last ``release`` check, then ``wave``. At a hub the
    member's own tree and record (3.5)."""
    from . import settings as ST, tree_checks as TC
    from ..state import worktrees
    from ..state.cycles import closures_list
    from ..state.store import root_of
    from ..state.worktrees import WorktreeError

    root = root_of(root)
    config = _config_of(root)
    data = config.data["flags"]
    state = ST.state(data)
    view: dict = {"root": root, "state": state, "data": data,
                  "not_on": TC.NOT_ON.get(state, TC.NOT_ON["off"]),
                  "stories": [], "removal": [], "record": None,
                  "unmeasured": []}
    if state == "off":
        return view
    view["stories"] = [
        closure for closure in closures_list(root, cycle)
        if str(closure.get("workflow", "")) == "story"
        and _delivered(root, closure)
    ]
    if state != "on":
        return view
    try:
        tree = worktrees.integration_path(root, repo=repo)
    except (WorktreeError, *_faults()) as exc:
        tree = None
        who = f"{repo}: " if repo else ""
        view["unmeasured"].append(
            f"not measured: {who}the integration worktree cannot be read: {exc}")
    not_there = _not_there_yet(tree)
    if not_there:
        view["unmeasured"].append(not_there)
    elif tree is not None:
        try:
            view["removal"] = TC.removal(root, data, tree, repo=repo)
        except _removal_faults() as exc:
            who = f"{repo}: " if repo else ""
            view["unmeasured"].append(f"not measured: {who}{exc}")
    for gate in ("release", "wave"):
        try:
            view["record"] = TC.last(root, gate, repo=repo)
        except _faults() as exc:
            view["record"] = None
            view["unmeasured"].append(
                f"not measured: the last flags check cannot be read: {exc}")
        if view["record"] is not None:
            break
    return view


def _view_new(view) -> list[str]:
    """Flags that ship new in this release, off (TOP's first row): the
    records whose owning story this cycle delivered."""
    subjects = {str(one.get("subject", "") or "") for one in view["stories"]}
    return [
        f"the flag {key} ships new, off"
        for key, record in sorted(_records(view).items())
        if str(record.get("status", "")) == "active"
        and str(record.get("story", "")) in subjects
    ]


def _front(view, subject: str) -> dict:
    """One delivered story's frontmatter, read once a view; a story that
    cannot be read is a line of the unmeasured and no flag rows."""
    fronts = view.setdefault("fronts", {})
    if subject not in fronts:
        try:
            from ..state.artifacts import load_artifact

            fronts[subject] = load_artifact(view["root"], subject).frontmatter
        except _faults() as exc:
            fronts[subject] = {}
            view["unmeasured"].append(
                f"not measured: the story {subject} cannot be read: {exc}")
    return fronts[subject]


def _view_turned_on(view) -> list[str]:
    """Flags this release turns on in the definitions, each with how to
    roll it back: the runbook, how soon the kill switch takes effect, and
    the value the product falls back to (TOP's second row)."""
    from . import settings as ST

    data = view.get("data") or {}
    runbook = str(ST.value(data, "runbook") or "the runbook")
    seconds = ST.value(data, "kill_switch_seconds")
    lines = []
    for closure in view["stories"]:
        subject = str(closure.get("subject", "") or "")
        front = _front(view, subject)
        if str(front.get("flag_change", "")) != "enable":
            continue
        key = str(front.get("flag", "") or "")
        if not key:
            continue
        record = _records(view).get(key) or {}
        fallback = record.get("default")
        lines.append(
            f"the flag {key} is turned on ({subject}); roll it back as "
            f"{runbook} describes under \"Kill switch\" (within "
            f"{seconds if seconds is not None else '?'} seconds), the "
            "product falls back to "
            f"{fallback if fallback is not None else 'its default'}")
    return lines


def _view_removed(view) -> list[str]:
    """Flags this release removes, each with the behaviour that stays and
    the commit a rollback would revert (TOP's third row)."""
    lines = []
    for closure in view["stories"]:
        subject = str(closure.get("subject", "") or "")
        front = _front(view, subject)
        if str(front.get("flag_change", "")) not in ("remove", "withdraw"):
            continue
        key = str(front.get("flag", "") or "")
        if key:
            merged = str((closure.get("delivery") or {})
                         .get("merged_sha", "") or "")
            lines.append(f"the flag {key} is removed by {subject}: "
                         "the default stays"
                         + (f"; a rollback reverts {merged}" if merged else ""))
    return lines


def _view_definitions(view) -> list[str]:
    """The changes to the definitions files a person or the pipeline has
    still to apply (TOP's fourth row)."""
    lines = []
    for closure in view["stories"]:
        subject = str(closure.get("subject", "") or "")
        front = _front(view, subject)
        change = str(front.get("flag_change", "") or "")
        key = str(front.get("flag", "") or "")
        if key and change in ("enable", "remove", "withdraw"):
            lines.append(f"the definitions of {key} are changed by "
                         f"{subject}: apply them")
    return lines


def _view_irreversible(view) -> list[str]:
    """Stories with ``flag_irreversible``, with the line (TOP's fifth)."""
    lines = []
    for closure in view["stories"]:
        subject = str(closure.get("subject", "") or "")
        front = _front(view, subject)
        if front.get("flag_irreversible"):
            lines.append(f"{subject} is flag irreversible: turning the flag "
                         "off does not restore the earlier state")
    return lines


def _view_due(view) -> list[str]:
    """Live temporary flags whose removal condition is met, and whether each
    is on (TOP's sixth row): the ``met`` rows in the states ``due`` and
    ``not-on`` — a held or removing flag is not "due for removal", the
    other states have their own words (WR-flags-lifecycle-4)."""
    return [
        f"the flag {row['key']} is due for removal"
        + ("" if row["on"] else " (not on)")
        + ("" if row["measured"] else " (not measured)")
        for row in view["removal"]
        if row["met"] and row["state"] in ("due", "not-on")
    ]


def _view_exempt(view) -> list[str]:
    """Stories that carry ``flag_exempt``, and permanent flags, with their
    reasons (TOP's seventh row)."""
    lines = []
    for closure in view["stories"]:
        subject = str(closure.get("subject", "") or "")
        front = _front(view, subject)
        if front.get("flag_exempt"):
            lines.append(f"{subject} is exempt from the flags: "
                         f"{front.get('flag_exempt', '')}")
    lines.extend(
        f"the flag {key} is permanent"
        + (f" ({record['permanent_because']})"
           if str(record.get("permanent_because", "") or "") else "")
        for key, record in sorted(_records(view).items())
        if str(record.get("lifetime", "")) == "permanent"
    )
    return lines


def _view_debt(view) -> list[str]:
    """The debt figures of the last ``flags`` check (TOP's eighth)."""
    record = view["record"]
    if not record:
        return ["not recorded"]
    ev = record.get("flags") or {}
    rows = []
    for name, count in (
        ("bypasses", ev.get("bypasses_n", 0)),
        ("unkeyed reads", (ev.get("reads") or {}).get("unkeyed", 0)),
        ("defaults that disagree", ev.get("defaults_n", 0)),
        ("unknown lifetimes", len(ev.get("unknown") or [])),
    ):
        if count:
            rows.append(f"{count} {name}")
    return rows or ["no debt the last check recorded"]


def _view_unmeasured(view) -> list[str]:
    """Every item the cycle's gates reported as not measured (TOP's ninth)."""
    record = view["record"]
    if not record:
        rows = ["not recorded"]
    else:
        ev = record.get("flags") or {}
        rows = [str(line) for line in (ev.get("unmeasured") or [])]
    rows.extend(str(line) for line in (view.get("unmeasured") or []))
    return rows


RELEASE_ROWS = (
    ("new", _view_new),
    ("turned-on", _view_turned_on),
    ("removed", _view_removed),
    ("definitions", _view_definitions),
    ("irreversible", _view_irreversible),
    ("due", _view_due),
    ("exempt", _view_exempt),
    ("debt", _view_debt),
    ("unmeasured", _view_unmeasured),
)


def _records(view) -> dict:
    if "records" not in view:
        from . import story_checks as SCK

        try:
            view["records"] = SCK.records(view["root"])
        except _faults() as exc:
            view["records"] = {}
            view["unmeasured"].append(
                f"not measured: the flag records cannot be read: {exc}")
    return view["records"]


def _state_of(view, key: str) -> str:
    if "states" not in view:
        from . import records as RC

        states = {}
        for one, record in _records(view).items():
            try:
                states[one] = RC.state(view["root"], record)
            except _faults() as exc:
                states[one] = "planned"
                view["unmeasured"].append(
                    f"not measured: the state of flag {one} cannot be "
                    f"read: {exc}")
        view["states"] = states
    return view["states"].get(key, "planned")


# --------------------------------------------------------------------------
# The change log and the debt rows (3.5)


def changelog(root, cycle: str, *, repo: str = "") -> list[str]:
    """The change log's flag lines (3.5): ``- Flag <key> turned on
    (<story>)``, or ``removed``, one a delivered story of the cycle with
    ``flag_change`` in its frontmatter; with ``repo`` not empty, of the
    stories whose ``repo`` is that member alone (RR P5). Calls no reader
    of ``TC``."""
    from ..frontmatter import FrontmatterError, split as split_frontmatter
    from ..state.cycles import closures_list
    from ..state.store import root_of

    root = root_of(root)
    lines: list[str] = []
    for closure in closures_list(root, cycle):
        if str(closure.get("workflow", "")) != "story":
            continue
        if not _delivered(root, closure):
            continue
        subject = str(closure.get("subject", "") or "")
        if not subject:
            continue
        try:
            front, _body = split_frontmatter(
                (Path(root) / _story_rel(root, subject)).read_text(
                    encoding="utf-8"))
        except (FrontmatterError, ValueError, UnicodeDecodeError) as exc:
            lines.append(f"- not measured: the story {subject} cannot be "
                         f"read: {exc}")
            continue
        except _faults() as exc:
            lines.append(f"- not measured: the story {subject} cannot be "
                         f"read: {exc}")
            continue
        change = str(front.get("flag_change", "") or "")
        key = str(front.get("flag", "") or "")
        if not change or not key:
            continue
        if repo and str(front.get("repo", "") or "") != repo:
            continue
        what = "removed" if change in ("remove", "withdraw") else "turned on"
        lines.append(f"- Flag {key} {what} ({subject})")
    return lines


def _story_rel(root, subject: str) -> str:
    from ..state.artifacts import path_for

    hit = path_for(subject)
    if hit is None:
        from ..state.artifacts import ArtifactError

        raise ArtifactError(f"no artifact kind matches identifier {subject!r}")
    return hit[1]


def debt(root) -> list[dict]:
    """The ``flags`` rows of ``vsdd report debt`` (3.5): the figures of the
    last check, the live temporary flags past their removal condition and
    the unmeasured lines. ``[]`` unless flags are on. At a hub every
    member's rows are read over the member's own tree, a ``repo`` beside
    each past-removal row (3.5)."""
    from . import settings as ST
    from ..state.store import root_of

    root = root_of(root)
    try:
        config = _config_of(root)
        data = config.data["flags"]
        if ST.state(data) != "on":
            return []
    except _faults() as exc:
        # 5.1 row 2: a configuration that cannot be read is a row, never a
        # silent nothing (WR-flags-lifecycle-8)
        return [{"what": "not-measured",
                 "why": f"not measured: the flags configuration cannot be "
                        f"read: {exc}"}]
    rows: list[dict] = []
    for repo in _members(root, config):
        rows.extend(_debt_member(root, data, repo))
    return rows


def _debt_member(root, data, repo: str) -> list[dict]:
    """One member's debt rows (3.5); the hub level in a single project."""
    from . import tree_checks as TC
    from ..state import worktrees
    from ..state.worktrees import WorktreeError

    rows: list[dict] = []
    record = None
    for gate in ("release", "wave", "sweep"):
        try:
            record = TC.last(root, gate, repo=repo)
        except _faults() as exc:
            record = None
            rows.append({"what": "not-measured",
                         "why": f"not measured: the last flags check cannot "
                                f"be read: {exc}"})
        if record is not None:
            break
    if record is not None:
        ev = record.get("flags") or {}
        for what, count in (
            ("bypasses", ev.get("bypasses_n", 0)),
            ("unkeyed", (ev.get("reads") or {}).get("unkeyed", 0)),
            ("defaults", ev.get("defaults_n", 0)),
            ("unknown", len(ev.get("unknown") or [])),
        ):
            if count:
                rows.append({"what": what, "count": count})
        for line in (ev.get("unmeasured") or []):
            rows.append({"what": "not-measured", "why": str(line)})
    try:
        tree = worktrees.integration_path(root, repo=repo)
    except (WorktreeError, *_faults()) as exc:
        tree = None
        who = f"{repo}: " if repo else ""
        rows.append({"what": "not-measured",
                     "why": f"not measured: {who}{exc}"})
    not_there = _not_there_yet(tree)
    if not_there:
        rows.append({"what": "not-measured", "why": not_there})
    elif tree is not None:
        try:
            for row in TC.removal(root, data, tree, repo=repo):
                if not row["met"]:
                    continue
                decision = decision_of(root, row["key"])
                rows.append({
                    "what": "past-removal",
                    "flag": row["key"],
                    "on": bool(row["on"]),
                    "decision": str((decision or {}).get("status", "none")),
                    "repo": repo,
                })
        except _removal_faults() as exc:
            who = f"{repo}: " if repo else ""
            rows.append({"what": "not-measured", "why": f"not measured: {who}{exc}"})
    return rows


# --------------------------------------------------------------------------
# The pull request's sections (3.5; D9)


def pull_sections(root, story: str) -> list[str]:
    """The pull request's two flag sections (D9): the Rollback steps and,
    while flags are on, Feature flags. A source that cannot be read is the
    line ``- not measured: <text>``; the trailer stays the caller's."""
    try:
        return _pull_sections(root, story)
    except _faults() as exc:
        if _serious(exc):
            raise
        return [f"- not measured: {exc}"]


def _delivered(root, closure: dict) -> bool:
    """Whether a closure record says the story was delivered: D3's one
    fact, read through ``decisions.story_done``, never retyped."""
    from ..state.decisions import story_done

    subject = str(closure.get("subject", "") or "")
    return bool(subject) and story_done(root, subject)


def _pull_sections(root, story: str) -> list[str]:
    """The body :func:`pull_sections` guards: never raises but a fault of
    5.1's tuple. The Rollback heading and the revert stand on every path
    (D9, "Rollback, always"); a fault of the story's, the flag record's or
    the configuration's read is the line ``- not measured: <text>`` in the
    place of the step that fault blurs (WR-flags-lifecycle-C1-2,
    WR-flags-lifecycle-8)."""
    from . import records as RC
    from . import settings as ST
    from ..state.artifacts import load_artifact
    from ..state.store import root_of

    root = root_of(root)
    try:
        artifact = load_artifact(root, story)
    except _faults() as exc:
        return ["## Rollback",
                f"- not measured: the story {story} cannot be read: {exc}",
                "Revert the commit this pull request merges as."]
    front = artifact.frontmatter
    key = str(front.get("flag", "") or "")
    member = str(front.get("repo", "") or "")
    record_fault = None
    record = None
    if key:
        try:
            record = _record(root, key)
        except _faults() as exc:
            record_fault = exc
    removes = RC.removes(front) if key else False
    data_fault = None
    try:
        data = _config_of(root).data["flags"]
    except _faults() as exc:
        data, data_fault = {}, exc
    lines: list[str] = ["## Rollback"]
    if record_fault is not None and not removes:
        lines.append(f"- not measured: the flag record cannot be read: "
                     f"{record_fault}")
    elif data_fault is not None and not removes:
        lines.append(f"- not measured: the flags configuration cannot be "
                     f"read: {data_fault}")
    elif record is not None and not removes:
        runbook = str(_member_runbook(root, member)
                      or ST.value(data, "runbook") or "the runbook")
        seconds = ST.value(data, "kill_switch_seconds")
        lines.append(
            f"Turn the flag {key} off as {runbook} describes "
            f'under "Kill switch" (within {seconds if seconds is not None else "?"} '
            'seconds), then check as "Verify a rollback" describes.'
        )
        if front.get("flag_irreversible"):
            lines.append(str(front.get("flag_irreversible")))
    if record is not None and removes:
        lines.append(f"{key} is removed: turning it off is no way back")
    lines.append("Revert the commit this pull request merges as.")
    # WR-flags-lifecycle-8: the on answer comes from the data already read,
    # never a second silent read; where the configuration could not be
    # read, a story that names a flag or an exemption keeps the section,
    # and the fault is the line under the heading
    on = data_fault is not None or ST.state(data) == "on"
    if not on:
        return lines
    if not key and not front.get("flag_exempt"):
        return lines  # D9: the section is for a flag or an exempt story
    lines.append("")
    lines.append("## Feature flags")
    if data_fault is not None:
        lines.append(f"- not measured: the flags configuration cannot be "
                     f"read: {data_fault}")
    elif key:
        if record_fault is not None:
            lines.append(f"- not measured: the flag record cannot be read: "
                         f"{record_fault}")
        elif record is not None:
            lines.append(_flag_row(root, story, key, record, front))
        else:
            lines.append(f"- {key}: not recorded")
    else:
        lines.append(f"- {story}: the story is exempt: "
                     f"{front.get('flag_exempt', '')}")
    return lines


def _member_runbook(root, member: str) -> str:
    """The member's ``flags.runbook`` setting (3.5): the story's repo
    governs the read, not the hub's. Empty with no member, or where none is
    set."""
    if not member:
        return ""
    from .settings import value as flags_value

    try:
        config = _config_of(root)
        return str(flags_value(config.data["flags"], "runbook", member) or "")
    except _faults():
        return ""
def _flag_row(root, story: str, key: str, record: dict, front: dict) -> str:
    """One Feature flags row (D9, TOP): the key, what it controls, its
    default, the three states' passing counts, the moved tests and the on
    run's result, from the record and the green record; without one, "not
    recorded"; an unreadable green record, "not measured"."""
    title = str(record.get("title", "") or "")
    default = str(record.get("default", "") or "")
    parts = [f"{key}: {title} (default {default})"]
    try:
        metrics = _green_metrics(root, story)
    except _faults() as exc:
        metrics = {}
        parts.append(f"not measured: {exc}")
    if metrics:
        states = metrics.get("states")
        if states is not None:
            shown = states if isinstance(states, int) else len(states)
            parts.append(f"{shown} passing tests in the three states")
        moved = metrics.get("moved")
        if moved:
            names = ", ".join(str(one) for one in moved) \
                if isinstance(moved, list) else str(moved)
            parts.append(f"moved: {names}")
        moved_n = metrics.get("moved_n")
        if moved_n and not moved:
            parts.append(f"{moved_n} tests moved")
        on_suite = metrics.get("on_suite")
        if on_suite:
            parts.append(f"the run with the flag on: {on_suite}")
    if front.get("flag_exempt"):
        parts.append(f"the story is exempt: {front.get('flag_exempt')}")
    if not metrics and not parts[-1].startswith("not measured"):
        parts.append("not recorded")
    return "- " + "; ".join(parts)


def _green_metrics(root, story: str) -> dict:
    """The story's green record's ``metrics.flags``, read once; ``{}``
    without one. A fault of 5.1's tuple leaves the call."""
    from ..state.gate_evidence import evidence

    record = evidence(root, "green", story) or None
    if not record:
        return {}
    flags = (record.get("metrics") or {}).get("flags")
    return flags if isinstance(flags, dict) else {}
