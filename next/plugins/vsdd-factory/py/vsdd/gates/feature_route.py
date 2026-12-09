"""``feature route`` (commands/feature-route.md): derives the change's route
from the change analysis (plan widen/wave-2/gate-plan.md 3.5, D2, D12), the
closing command of the delta step. The route is written into ``cycle.json``
only for a live ``feature`` run that holds no amendment and whose request
opened the cycle (CL-R1); an amendment run answers ``standard``, leaves
``cycle.json`` untouched, and — given ``--delta-file`` — stores the analysis
it was given in the ``feature`` closure's ``delta``, which the run's later
stages, each handed the closure's file, and the spec packet's analysis lines
read (5.3); a single project's alone — at a hub the call answers as before
and stores nothing (ORCH-1720).
"""

from __future__ import annotations

import json
from pathlib import Path

from . import planlib as PL

_GATE = "route"

#: D8, the other half: a ``trivial`` route over this many files is not
#: trivial. A constant, not a key.
STORY_FILES_MAX = 10

#: The file's byte cap (plan gate-plan.md 5.1); a bigger file is refused
#: with its size, never its text.
DELTA_FILE_MAX = 16_000

#: D12: the rule of ``feature-route.md`` made exact, one row per fast route
#: in the order they are tried. The first row whose predicate passes names
#: the route; the fall-through is ``standard``.
ROUTE_ROWS = (
    ("hotfix", lambda d, crit: d["intent"] == "bug-fix" and d["severity"] == "critical"
     and _no_contract_changes(d)),
    ("bugfix", lambda d, crit: d["intent"] == "bug-fix" and _no_contract_changes(d)),
    ("trivial", lambda d, crit: d["intent"] in ("feature", "enhancement")
     and _no_contract_changes(d) and d["files_estimate"] <= STORY_FILES_MAX
     and not (crit & set(d["modules"]))),
)


def _no_contract_changes(delta: dict) -> bool:
    return not delta["contracts_changed"] and not delta["contracts_added"]


def intents() -> tuple:
    """P5: survey-plan's intent list, the one home, imported when read. A
    caller that runs before survey-plan is on the stack is answered loudly
    (plan 5.1)."""
    try:
        from ..state.surveys.feature import INTENTS
    except ImportError as exc:
        raise PL.PlanRefused("no_surveys",
                             f"the intent list is unavailable: {exc}") from exc
    return tuple(INTENTS)


def severities() -> tuple:
    """P5: survey-plan's severity list, imported when read."""
    try:
        from ..state.surveys.feature import SEVERITIES
    except ImportError as exc:
        raise PL.PlanRefused("no_surveys",
                             f"the severity list is unavailable: {exc}") from exc
    return tuple(SEVERITIES)


def __getattr__(name: str):
    if name == "INTENTS":
        return intents()
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


# --------------------------------------------------------------------------
# The delta file (5.4)


class _Grammar(ValueError):
    """The delta file's grammar problems, each one failure line."""

    def __init__(self, problems: list[str]):
        super().__init__("; ".join(problems))
        self.problems = list(problems)


def read_delta(text: str) -> dict:
    """5.4's grammar: an object of exactly nine keys, each typed, no key
    twice. Raises :class:`ValueError` whose ``problems`` are one failure
    line each, for the command to put into ``failures``. (That the named
    contracts exist is measured with the project's catalogue by
    :func:`_delta_of`; the grammar here is the file's own.)"""
    if not isinstance(text, str):
        raise _Grammar(["the change analysis is not text"])
    problems: list[str] = []
    try:
        delta = json.loads(text, object_pairs_hook=_last_key_never)
    except _DuplicateKey as exc:
        delta = None
        problems.append(f"the change analysis defines {exc} twice")
    except json.JSONDecodeError:
        delta = None
        problems.append("the change analysis is not JSON")
    if delta is not None and not isinstance(delta, dict):
        problems.append("the change analysis is not a JSON object")
        delta = None
    if delta is None:
        raise _Grammar(problems)
    keys = {
        "intent", "severity", "contracts_changed", "contracts_added", "modules",
        "critical_modules", "ui", "cross_repo", "files_estimate",
    }
    given = set(delta)
    if given != keys:
        missing = sorted(keys - given)
        extra = sorted(given - keys)
        problems.append(
            "the change analysis does not have the nine keys"
            + (f"; missing: {', '.join(missing)}" if missing else "")
            + (f"; unknown: {', '.join(extra)}" if extra else "")
        )
    try:
        known_intents = intents()
        known_severities = severities()
    except PL.PlanRefused as exc:
        raise exc from None
    if delta.get("intent") not in known_intents:
        problems.append(
            f"intent {delta.get('intent')!r} is not one of {', '.join(known_intents)}")
    severity = delta.get("severity", "")
    if severity != "" and severity not in known_severities:
        problems.append(
            f"severity {severity!r} is not one of {', '.join(known_severities)} or ''")
    for name in ("contracts_changed", "contracts_added", "modules", "critical_modules"):
        problems.extend(_string_problems(delta.get(name), name))
    critical = set(delta.get("critical_modules", []) or [])
    if not critical <= set(delta.get("modules", []) or []):
        problems.append("critical_modules name modules the analysis does not list")
    if not isinstance(delta.get("ui"), bool):
        problems.append("ui is not a boolean")
    cross = delta.get("cross_repo")
    if not isinstance(cross, list) or not all(
            isinstance(one, str) and one.strip() for one in cross):
        problems.append("cross_repo is not a list of non-empty repository names")
    estimate = delta.get("files_estimate")
    if not isinstance(estimate, int) or isinstance(estimate, bool) or estimate < 0:
        problems.append("files_estimate is not an integer from 0")
    if problems:
        raise _Grammar(problems)
    return delta


class _DuplicateKey(ValueError):
    pass


def _last_key_never(pairs):
    """The ``object_pairs_hook`` that refuses a duplicated key: ``json.loads``
    alone keeps the last of two equal keys, and a file that defines
    ``intent`` twice is not a valid analysis (5.4, WR-gate-plan-25)."""
    out: dict = {}
    for key, value in pairs:
        if key in out:
            raise _DuplicateKey(f"{key!r}")
        out[key] = value
    return out


def _string_problems(value, name: str) -> list[str]:
    problems: list[str] = []
    if not isinstance(value, list):
        return [f"{name} is not a list"]
    if len(value) > 200:
        problems.append(f"{name} lists {len(value)} entries; at most 200")
    for one in value:
        if not isinstance(one, str) or not 1 <= len(one) <= 120:
            problems.append(f"{name} holds {one!r}; strings of 1 to 120 characters")
    return problems


def read_delta_file(path: Path) -> dict:
    """The delta file: present, a file, within the byte cap, UTF-8 (each a
    :class:`PL.PlanRefused`, ``ok: false``), and of the grammar (each problem
    one failure line, ``passed: false``). The error names the path, never the
    file's text (T20)."""
    path = Path(path)
    if not path.is_file():
        raise PL.PlanRefused("no_delta_file", f"the change analysis {path} is not a file")
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise PL.PlanRefused("no_delta_file", f"the change analysis {path}: {exc}") from exc
    if len(raw) > DELTA_FILE_MAX:
        raise PL.PlanRefused(
            "delta_too_large",
            f"the change analysis {path} is {len(raw)} bytes; at most {DELTA_FILE_MAX}",
        )
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise PL.PlanRefused("delta_unreadable", f"the change analysis {path} is not "
                             "UTF-8") from exc
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError as exc:
        raise PL.PlanRefused("delta_not_json",
                             f"the change analysis {path} is not JSON: {exc}") from exc
    if not isinstance(parsed, dict):
        raise PL.PlanRefused("delta_not_object",
                             f"the change analysis {path} is not a JSON object")
    try:
        return read_delta(text)
    except _Grammar as exc:
        raise PL.GrammarProblems(exc.problems) from exc


# --------------------------------------------------------------------------
# The route rule


def derive(delta: dict, *, critical) -> tuple[str, list[str]]:
    """The route and the reasons: one loop over :data:`ROUTE_ROWS`; the first
    row that passes names the route, the fall-through is ``standard`` and the
    reasons say why each fast route was refused."""
    critical = set(critical or ())
    reasons: list[str] = []
    route = "standard"
    for name, predicate in ROUTE_ROWS:
        if predicate(delta, critical):
            route = name
            break
        reasons.append(_reason(name, delta, critical))
    return route, reasons


def _reason(name: str, delta: dict, critical: set) -> str:
    if name == "hotfix":
        if delta["intent"] != "bug-fix":
            return f"not a hotfix: the intent is {delta['intent']!r}, not bug-fix"
        if delta["severity"] != "critical":
            return f"not a hotfix: the severity is {delta['severity']!r}, not critical"
        return "not a hotfix: contracts changed"
    if name == "bugfix":
        if delta["intent"] != "bug-fix":
            return f"not a bugfix: the intent is {delta['intent']!r}, not bug-fix"
        return "not a bugfix: contracts changed"
    if delta["intent"] not in ("feature", "enhancement"):
        return f"not trivial: the intent is {delta['intent']!r}"
    if not _no_contract_changes(delta):
        return "not trivial: contracts changed"
    if delta["files_estimate"] > STORY_FILES_MAX:
        return (f"not trivial: {delta['files_estimate']} files, over the "
                f"{STORY_FILES_MAX} a trivial change touches")
    return "not trivial: a critical module is touched"


# --------------------------------------------------------------------------
# The measurement


def _cross_repo_problems(root, config, cross) -> list[str]:
    """Why the delta's ``cross_repo`` cannot stand as given (3.2): in a
    single project any name is M1; at a hub a name that is no ``[[repo]]``
    entry is a failure of the route."""
    from ..hub import is_hub, member_entry

    if not is_hub(config):
        return [
            "this project is not a hub, and the delta names repositories: "
            "--repo " + ", ".join(str(one) for one in cross)
        ]
    return [
        f"the delta's cross-repo change names {one}, and it is no [[repo]] entry"
        for one in cross if not member_entry(config, str(one))
    ] or []


def _measure(project, subject: str, run: str, *, wait=None, retry="",
             delta_file="") -> dict:
    del wait, retry
    from ..config import load
    from ..hub import is_hub
    from ..state.runs import run_require
    from ..state.store import root_of

    del subject  # the subject is the cycle, read from the run
    root = Path(root_of(project))
    run_record = run_require(root, run)
    if str(run_record.get("workflow", "")) != "feature":
        raise PL.PlanRefused("no_feature_run", f"run {run!r} is a "
                             f"{run_record.get('workflow', '')!r} run, not a feature run")
    cycle = str(run_record.get("cycle", ""))
    cycle_record = _cycle_record(root, cycle)
    request = str(run_record.get("request", "") or "")
    amendment_held = bool(run_record.get("amendment", False))
    opens_cycle = (str(cycle_record.get("request", "")) == request
                   and str(cycle_record.get("kind", "")) in ("feature", "hotfix"))
    config = load(root / ".factory" / "factory.toml")

    story_items: list[dict] = []
    readiness: list[dict] = []
    reasons: list[str] = []
    route = "standard"
    amendment = amendment_held
    passed = True

    try:
        delta, sha = _delta_of(root, cycle, delta_file, run=run)
    except PL.GrammarProblems as exc:
        return PL.gate_result(
            _GATE, cycle, "",
            passed=False,
            failures=list(exc.problems),
            extra={"route": "", "amendment": amendment, "stories": [],
                   "readiness": [], "reasons": []},
        )

    if delta.get("cross_repo"):
        # a cross-repo change is a hub's (the widening's hub-gates): the
        # delta's members must name [[repo]] entries, else a failure of the
        # route; in a single project there is no member to name (M1)
        problems = _cross_repo_problems(root, config, delta.get("cross_repo"))
        if problems:
            raise PL.PlanRefused("cross_repo", "; ".join(problems))
    if amendment_held:
        # CL-R1: the amendment run answers standard and leaves cycle.json.
        # The analysis the call was given — with --delta-file — is stored
        # in the `feature` closure's `delta` (D2): it replaces the first
        # request's analysis, so the run's later stages, each handed the
        # closure's file, and the spec packet's analysis lines read the
        # amendment's (5.3, finding co-final-product-285-C1-4). Without the
        # file the stored analysis is derived again, to the same bytes (the
        # route's answer does not move).
        route, reasons = "standard", ["the run holds the amendment: the route is standard"]
        # The store is a standard-route cycle's alone — the only cycle a
        # feature run holds the amendment in (the opener marks the run when
        # its route comes out standard; a fast-route cycle writes no
        # amendment). A fast route's stored analysis — its readiness with it
        # — is the opener's derivation the plan's missing needs read
        # (P-CL-R3); an overwrite there answers the base's needs gone
        # (finding co-final-product-325-C1-1). And it is a single project's
        # alone: at a hub the store is not asked — the call answers as
        # before and the closure stands byte for byte, the feature
        # checkpoint's cross-repo hold among it (ORCH-1720). And it is
        # asked only where the stored analysis names no repository: a
        # stored ``cross_repo`` is never replaced by this call, whatever
        # the layout reads at the call — a hub rewritten by hand as a
        # single project in the middle of a cycle keeps its hold
        # (ORCH-1827); in a true single project the stored list is always
        # empty (a file that names repositories is refused there).
        if (delta_file and not is_hub(config)
                and not PL.stored_delta(root, cycle).get("cross_repo")
                and str(cycle_record.get("route", "")) == "standard"):
            _store_delta(root, cycle, delta, route, readiness, story_items, run)
    else:
        if not opens_cycle:
            raise PL.PlanRefused(
                "not_the_opener",
                f"run {run} did not open cycle {cycle} and holds no amendment",
            )
        critical, notes = _critical_modules(root, delta)
        route, reasons = derive(delta, critical=critical)
        if notes:
            reasons.extend(notes)
            if route == "trivial":
                # 5.1: a map that cannot be read — and D12's second sentence,
                # a delta module with no row — is "not trivial, with the reason"
                route = "standard"
        lacks = _planned_lacks(root, config)
        if route in ("trivial", "bugfix", "hotfix"):
            readiness = _readiness(route, lacks, delta)
        if route == "standard":
            # The spec claim (team-claims' hunk; the scope's `when`): the
            # run that may write the specification takes it before the
            # route's writes stand in the cycle. `claim_held` and M-HELD
            # only when another clone holds the scope; every other not-ok
            # answer carries the take's own error (finding
            # WR-team-claims-6: a failed sync is no held claim).
            from ..state.claims import STANDING, read as claim_read
            from ..state.claims import m_held, take as claim_take_fn

            claimed = claim_take_fn(
                root, [("spec", STANDING)], run=run, workflow="feature",
                subject=str(run_record.get("subject", "")),
            )
            if not claimed.get("ok"):
                if str(claimed.get("state", "")) == "elsewhere":
                    raise PL.PlanRefused(
                        "claim_held",
                        m_held("spec", STANDING,
                               claim_read(root, STANDING, "spec") or {}),
                    )
                message = str(claimed.get("error", "the claim was not taken"))
                remedy = str(claimed.get("remedy", ""))
                raise PL.PlanRefused(
                    "claim_not_taken",
                    f"{message}{' — ' + remedy if remedy else ''}",
                )
        # 5.2's order: (1) the stored delta, (2) cycle.json, (3) the run,
        # (4) the record — a kill in a gap is finished by the next call (T21)
        _store_delta(root, cycle, delta, route, readiness, story_items, run)
        _write_route(root, cycle, route)
        if route == "standard":
            from ..state.runs import run_set

            run_set(root, run, amendment=True)
            amendment = True
    evidence_path = PL.stamp(root, gate=_GATE, subject=cycle, sha=sha, passed=passed) if sha \
        else ""
    return PL.gate_result(
        _GATE, cycle, sha,
        passed=passed,
        failures=[] if passed else ["the change analysis fails its grammar"],
        metrics={},
        evidence=evidence_path,
        extra={
            "route": route,
            "amendment": amendment,
            "stories": story_items,
            "readiness": readiness,
            "reasons": reasons,
        },
    )


def _cycle_record(root, cycle: str) -> dict:
    from ..state.cycles import cycle_read
    from ..state.store import StoreRefused

    record = cycle_read(root, cycle)
    if record is None:
        raise StoreRefused("cycle_unknown", f"no cycle {cycle!r}")
    return record


def _stored_delta(root, cycle: str, run: str) -> dict:
    """The stored change analysis, named for the run it belongs to (3.5's
    remedy message; WR-gate-plan-24)."""
    from ..state.cycles import closure_read

    closure = closure_read(root, cycle, "feature", "") or {}
    delta = closure.get("delta")
    if not isinstance(delta, dict) or not delta:
        raise PL.PlanRefused(
            "no_stored_delta",
            f"no stored change analysis for run {run}; give --delta-file <path>",
        )
    return dict(delta)


def _delta_of(root, cycle: str, delta_file: str, run: str = "") -> tuple[dict, str]:
    """The analysis: the file validated when given, else the stored one
    derived again (P3SEAM-01 part 2; T18's second row) — its ``sha`` the
    digest of the file that was read, ``cycles/<cycle>/units/feature.json``
    (3.1: ``sha`` is the digest of the files read; WR-gate-plan-16)."""
    from ..state import digests
    from ..state.cycles import closure_path

    if delta_file:
        path = Path(delta_file)
        delta = dict(read_delta_file(path))
        unknown = _undefined_contracts(root, delta)
        if unknown:
            raise PL.GrammarProblems(unknown)
        sha = digests.digest([str(path)], root=root)
        return delta, sha
    delta = _stored_delta(root, cycle, run)
    closure_rel = closure_path(root, cycle, "feature", "")
    try:
        closure_rel = closure_rel.relative_to(root)
    except ValueError:
        pass
    # no handler here: a digest that fails is 5.1's row 2 — the error rises
    # to ``guarded`` as ``ok: false``, never a pass with no record
    # (WR-gate-plan-22)
    sha = digests.digest([str(closure_rel)], root=root)
    return delta, sha


def _undefined_contracts(root, delta: dict) -> list[str]:
    """5.4: ``contracts_changed`` are ids of contracts that exist — the
    catalogue's contract artifacts (WR-gate-plan-25)."""
    from ..state.catalogue import entries

    known = {str(entry.id) for entry in entries(root, "contract") if entry.id}
    problems: list[str] = []
    for ident in (str(one) for one in (delta.get("contracts_changed") or [])):
        if ident not in known:
            problems.append(f"contracts_changed names {ident}, and no contract "
                            "artifact of the project defines it")
    return problems


def _critical_modules(root, delta: dict) -> tuple[set, list]:
    """D12: the map's critical modules joined with the agent's list; the
    second member is the list of reasons — a map that cannot be read, and
    every delta module the map gives no row for (D12's second sentence: a
    module with no row is never trivial). Reasons, never a refusal (5.1,
    T17)."""
    critical = {str(one) for one in delta.get("critical_modules", [])}
    try:
        from .checks.modules import ModuleMapError, read as read_modules
    except ImportError:
        return critical, ["the module map is not built yet: no trivial route"]
    try:
        modules = read_modules(root)
    except ModuleMapError as exc:
        return critical, [f"the module map cannot be read ({exc}): no trivial route"]
    mapped: set[str] = set()
    for module in modules:
        mapped.add(str(module.name))
        if getattr(module, "criticality", "") == "critical":
            critical.add(str(module.name))
    notes = [
        f"module {name} has no row in the module map: not trivial"
        for name in (str(one) for one in delta.get("modules", []))
        if name not in mapped
    ]
    return critical, notes


def _planned_lacks(root, config) -> list:
    """The readiness lacks of the route's measure, through the plan gate's
    one place: at a hub measured once a ``[[repo]]`` entry, the lack named
    for its member, a member path that leaves the project a designed
    :class:`PL.PlanRefused` (the widening's ORCH-428,
    fix-scaffold-lack-C1-3)."""
    from . import gate_plan as GP

    return GP.planned_lacks(root, config)


def _readiness(route: str, lacks: list, delta: dict | None = None) -> list[dict]:
    """A fast route lists its own work as one ``story`` need and a readiness
    need per lack; ``standard`` lists none (the planner carries it). The
    story's kind is the route's (bugfix and hotfix write a ``fix``, trivial a
    ``feature``), or the kind the intent names when the shipped kind table
    has it — the kind P-ROUTE admits (3.3, WR-gate-plan-10). A member's
    lack (``api: scaffold``) carries the bare lack in ``need`` — the shipped
    [[schema:route-data]] types ``need``, so a member-named value would fail
    it (the widening's widen-hub-gates-r2-C1-1) — and the member in the
    item's ``repo`` (fix-scaffold-lack-C1-3)."""
    from . import gate_plan as GP

    items: list[dict] = []
    for lack in lacks:
        member, bare = GP.lack_of(lack)
        items.append({"need": bare, "kind": "chore", "method": PL.READINESS[bare],
                      "repo": member, "depends_on": []})
    items.append({"need": "story", "kind": _story_kind(route, delta or {}),
                  "method": "", "repo": "", "depends_on": []})
    return items


_STORY_KIND_BY_ROUTE = {"trivial": "feature", "bugfix": "fix", "hotfix": "fix"}


def _story_kind(route: str, delta: dict) -> str:
    """The kind of the story the route tells the story-writer to write: the
    route's own, or the intent's when the shipped kind table names it (the
    intent ``port``, say), read from ``artifacts.toml`` — never retyped."""
    kind = _STORY_KIND_BY_ROUTE.get(route, "feature")
    intent = str(delta.get("intent", "") or "")
    if intent and PL.kind_row(intent):
        return intent
    return kind


def _store_delta(root, cycle: str, delta: dict, route: str, readiness, stories, run) -> None:
    """The analysis as the ``feature`` closure's ``delta`` key (D2), each
    write repeating to the same bytes (5.2, T21): a second derivation leaves
    the stored record, ``at`` included, alone unless any carried value —
    readiness and stories and run with the nine keys and the route —
    changed (WR-gate-plan-25: the whole payload but ``at`` is compared)."""
    import time

    from ..state.cycles import closure_read, closure_update

    payload = dict(delta)
    payload["route"] = route
    payload["readiness"] = readiness
    payload["stories"] = stories
    payload["run"] = run
    payload["digest"] = _delta_digest(payload)

    record = closure_read(root, cycle, "feature", "") or {}
    stored_delta = record.get("delta")
    stored = stored_delta if isinstance(stored_delta, dict) else {}
    if stored and all(stored.get(k) == v for k, v in payload.items() if k != "at"):
        return
    payload["at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    def mutate(record: dict) -> None:
        record["delta"] = dict(payload)

    closure_update(root, cycle, "feature", "", mutate)


def _delta_digest(payload: dict) -> str:
    import hashlib

    carried = {k: v for k, v in payload.items() if k not in ("at", "digest")}
    raw = json.dumps(carried, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def _write_route(root, cycle: str, route: str) -> None:
    from ..state.cycles import cycle_read, cycle_write

    record = cycle_read(root, cycle) or {}
    if record.get("route", "") == route:
        return  # repeated to the same bytes (5.2, T21)
    record["route"] = route
    cycle_write(root, record)


def _refusal_subject(project, subject, run, _keywords) -> str:
    """The refusal's subject is the run's cycle once the run was read (3.1;
    WR-gate-plan-7); an unreadable run leaves the caller's subject."""
    try:
        from ..state.runs import run_require
        from ..state.store import root_of

        record = run_require(Path(root_of(project)), run)
        return str(record.get("cycle", "")) or str(subject)
    except Exception:  # noqa: BLE001 - the refusal itself is what is answered
        return str(subject)


# The gate name sits on the bare function before wrapping: ``guarded`` reads
# ``fn.gate``, never the wrapper's attribute.
_measure.gate = _GATE
_guarded_measure = PL.guarded(_measure, gate=_GATE, subject=_refusal_subject)


def measure(project, subject: str = "", run: str = "", *, wait=None, retry="",
            delta_file="") -> dict:
    """The route's measurement: a refusal keeps the route-data shape, so a
    relayed reader always finds ``route``, ``amendment``, ``stories`` and
    ``readiness`` (plan gate-plan.md 3.5)."""
    result = _guarded_measure(project, subject, run, wait=wait, retry=retry,
                              delta_file=delta_file)
    if not result.get("ok"):
        result.setdefault("route", "")
        result.setdefault("amendment", False)
        result.setdefault("stories", [])
        result.setdefault("readiness", [])
        result.setdefault("reasons", [])
    return result


measure.gate = _GATE
