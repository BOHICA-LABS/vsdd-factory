"""The cycle and closure record stores (records/cycle.md, records/closure.md).

Cycle records: ``cycles/<cycle>/cycle.json``; closure records:
``cycles/<cycle>/units/<workflow>[.<subject>].json``; both tracked, written
with ``indent=2`` and key order kept, because the order of ``stages`` is data.
:func:`closure_update` is the one write path for every writer, the survey
included: it owns the read-modify-write under ``flush.lock`` and the
validation.

The note store (:func:`read_notes`) lives here too: ``notes.json`` at the
state root is the other tracked record. Init writes ``{"notes": []}``, and a
project with that form reads as no notes.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from .store import (
    DecisionRefused,
    StoreCorrupt,
    StoreRefused,
    _literal_segment,
    locked,
    read_record,
    root_of,
    safe_segment,
    write_record,
)

__all__: list[str] = []  # the facade lists only state-api names

CYCLE_CAP = 2_000
CLOSURE_CAP = 16_000


def cycles_dir(project) -> Path:
    return root_of(project) / ".factory" / "cycles"


def cycle_dir(project, cycle: str) -> Path:
    return cycles_dir(project) / safe_segment(cycle)


def cycle_read(project, cycle: str) -> dict | None:
    """The cycle record, or ``None``."""
    return read_record(cycle_dir(project, cycle) / "cycle.json", "cycle-record")


def cycle_write(project, record: dict) -> dict:
    """Write one cycle record: the opening command, ``vsdd feature route``
    (the route) and the release checkpoint (the close fields).

    A read-modify-write like every tracked write, so it goes under
    ``flush.lock`` (decision D1)."""
    cycle = record.get("id", "")
    path = cycle_dir(project, cycle) / "cycle.json"
    with locked(project, "flush.lock"):
        write_record(path, record, cap=CYCLE_CAP, schema="cycle-record")
    return record


def cycles_open(project) -> list[dict]:
    """Every cycle without ``closed``, ``_standing`` excluded, by ``opened``."""
    records: list[dict] = []
    directory = cycles_dir(project)
    if not directory.is_dir():
        return records
    for entry in sorted(directory.iterdir()):
        if not entry.is_dir() or entry.name == "_standing":
            continue
        record = read_record(entry / "cycle.json", "cycle-record")
        if record is None or record.get("closed"):
            continue
        records.append(record)
    from .stuck import travels

    if travels(project):
        # D33-7 part 4: two clones' clocks need not agree, so where a clone
        # record exists the open cycles are ordered by the place of their
        # kind in the cycle schema's enum, then by id — never by `opened`.
        order = _kind_places()
        records.sort(key=lambda record: (order(record.get("kind", "")),
                                         record.get("id", "")))
        return records
    records.sort(key=lambda record: (record.get("opened", ""), record.get("id", "")))
    return records


def _kind_places():
    """The place of each cycle kind in the shipped schema's enum — the one
    reading of the order; a kind outside the enum orders last."""
    from .store import schema_of

    try:
        enum = [str(one) for one in schema_of("cycle-record")["properties"]["kind"]["enum"]]
    except (KeyError, TypeError):
        return lambda kind: (1, str(kind))
    places = {kind: (0, index) for index, kind in enumerate(enum)}
    return lambda kind: places.get(str(kind), (0, len(enum)))


# ---------------------------------------------------------------- closures ---


def closure_path(project, cycle: str, workflow: str, subject: str = "") -> Path:
    directory = cycle_dir(project, cycle) / "units"
    name = safe_segment(workflow)
    if subject:
        name = f"{name}.{_literal_segment(subject)}"
    return directory / f"{name}.json"


def closure_read(project, cycle: str, workflow: str, subject: str = "") -> dict | None:
    """The unit's closure record, or ``None``."""
    return read_record(closure_path(project, cycle, workflow, subject), "closure-record")


def closures_list(project, cycle: str) -> list[dict]:
    """Every closure record of the cycle, by path."""
    directory = cycle_dir(project, cycle) / "units"
    if not directory.is_dir():
        return []
    records: list[tuple[str, dict]] = []
    for path in sorted(directory.glob("*.json")):
        record = read_record(path, "closure-record")
        if record is not None:
            records.append((path.name, record))
    return [record for _, record in records]


def closure_update(project, cycle: str, workflow: str, subject: str, mutate) -> dict:
    """The one write path. Under ``flush.lock`` it loads the record or builds
    a fresh ``{schema: 1, workflow, subject, cycle, state: "open", stages:
    {}}``, calls ``mutate(record)``, validates and writes. Admission sets
    ``delivery.base`` through it. The fresh record is built here, never
    copied from a template, so one new closure's mutation cannot leak into
    the next one."""
    with locked(project, "flush.lock"):
        path = closure_path(project, cycle, workflow, subject)
        record = read_record(path, "closure-record")
        if record is None:
            record = {
                "schema": 1,
                "workflow": workflow,
                "subject": subject,
                "cycle": cycle,
                "state": "open",
                "stages": {},
            }
        mutate(record)
        write_record(path, record, cap=CLOSURE_CAP, schema="closure-record")
        return record


def closure_find(project, workflow: str, subject: str) -> dict | None:
    """The closure record for one workflow and subject over the open cycles
    and ``_standing``; ``ambiguous_unit`` when two hold one."""
    from .cycles import cycles_open as _open  # local import keeps the module flat

    seen: list[tuple[str, dict]] = []
    names = [record["id"] for record in _open(project)]
    if "_standing" not in names:
        names.append("_standing")
    for cycle in names:
        record = closure_read(project, cycle, workflow, subject)
        if record is not None:
            seen.append((cycle, record))
    if not seen:
        return None
    if len(seen) > 1:
        raise DecisionRefused(
            "ambiguous_unit",
            f"{workflow}.{subject} has closure records in " + ", ".join(c for c, _ in seen),
            choices=[c for c, _ in seen],
        )
    return seen[0][1]


# ------------------------------------------------------------------- notes ---


def read_notes(project) -> list:
    """The person's notes from ``notes.json`` at the state root, oldest first,
    as they are stored: a plain string for the first notes, and a
    ``{at, text}`` object once the status report enriches them.

    Init writes the file as ``{"notes": []}``, and that form reads as no
    notes. A missing file is no notes; a file that does not parse is
    :class:`StoreCorrupt`.
    """
    path = root_of(project) / ".factory" / "notes.json"
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return []
    except UnicodeDecodeError as exc:
        # bytes that are not UTF-8 are a file that does not parse: the
        # status names the file (ORCH-818)
        from .store import StoreCorrupt

        raise StoreCorrupt("corrupt", f"{path}: does not parse: {exc}") from exc
    except OSError as exc:
        from .store import StoreCorrupt

        raise StoreCorrupt("corrupt", f"{path}: cannot be read: {exc}") from exc
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        from .store import StoreCorrupt

        raise StoreCorrupt("corrupt", f"{path}: does not parse: {exc}") from exc
    except ValueError as exc:
        # An integer past the interpreter's digit limit (4,300 digits) is a
        # plain ValueError, not a JSONDecodeError: the same corrupt mapping
        # ::read_record gives such a file (ORCH-874)
        from .store import StoreCorrupt

        raise StoreCorrupt("corrupt", f"{path}: does not parse: {exc}") from exc
    except RecursionError as exc:
        # a nesting the parser's stack cannot take raises out of json.loads
        # the same way (::read_record maps it the same, ORCH-874)
        from .store import StoreCorrupt

        raise StoreCorrupt("corrupt", f"{path}: does not parse: {exc}") from exc
    notes = data.get("notes") if isinstance(data, dict) else None
    if not isinstance(notes, list):
        return []
    return list(notes)


# --------------------------------------------- opening, closing, pruning ---
#
# Everything below is the widening's cycle work (the widen plan's 3.1): the
# standing cycle's constant, the id predicate CL-R2 names, opening, closing,
# the unfinished read and the destructive prunes. Every write runs under
# ``flush.lock`` and through :func:`write_record` or :func:`write_via_tmp`;
# the write orders are 5.2's.

#: The standing cycle's directory name.
STANDING = "_standing"

#: A standing decision is pruned when it settled more than this many days ago.
STANDING_KEEP_DAYS = 90

#: The width a cycle id has at most: the one home of the bound. Requests
#: keep room for an id this wide when they measure the cap (finding
#: WR-cycles-C2-1), so ``CYCLE_ID_RE`` is built from it and the two cannot
#: drift apart.
CYCLE_ID_MAX = 40

#: A cycle id: 2 to ``CYCLE_ID_MAX`` lower-case characters, dots and dashes
#: among them, never ``..``. The upper bound is ``CYCLE_ID_RE`` plus the
#: ``..`` check; the two together are the one predicate (finding CL-R2).
CYCLE_ID_RE = re.compile(rf"[a-z0-9][a-z0-9.-]{{1,{CYCLE_ID_MAX - 1}}}")


def cycle_next_id(project, kind: str) -> str:
    """``<kind>-<n>`` with ``n`` one above the highest directory so named."""
    directory = cycles_dir(project)
    highest = 0
    if directory.is_dir():
        for entry in directory.iterdir():
            match = re.fullmatch(re.escape(kind) + r"-(\d+)", entry.name)
            if match:
                highest = max(highest, int(match.group(1)))
    return f"{kind}-{highest + 1}"


def _check_cycle_id(cycle: str) -> None:
    """The id predicate: a full ``CYCLE_ID_RE`` match, no ``..``, and never
    the standing cycle's name; refuses ``bad_cycle_id``."""
    if cycle == STANDING:
        raise StoreRefused("bad_cycle_id", "the standing cycle never opens and never closes")
    if not isinstance(cycle, str) or not CYCLE_ID_RE.fullmatch(cycle) or ".." in cycle:
        raise StoreRefused("bad_cycle_id", f"{cycle!r} is not a cycle id")


def _claimed_opening(function):
    """The opening's claim (T-OPEN; team-claims' hunk 5): with team use
    on, the opening takes the ``open`` scope its ``kind`` names, and the
    claim's removal rides the opening's own push. Off with team use."""
    from .claims import _claimed_opening as decorated

    return decorated(function)


@_claimed_opening
def cycle_open(project, *, kind: str, title: str, request: str, id: str | None = None,
               baseline: str = "", now: str | None = None) -> dict:
    """Open a cycle and activate its request, in 5.2's write order.

    ``product`` opens with ``request="brief"``; every other kind with a
    change-request id that is ``queued`` or ``active`` (D4). At most one
    hotfix and one cycle of another kind are open. Refusals, in this order:
    ``bad_cycle_id``, ``bad_request``, ``cycle_exists``,
    ``cycle_already_open`` naming the open ids, ``schema_invalid``,
    ``over_cap``. Calling it again for the same open cycle — the recovery of
    a kill between the two writes — returns the stored record and makes its
    request active if it is still queued."""
    from .store import locked, now as now_stamp

    ident = id if id is not None else cycle_next_id(project, kind)
    _check_cycle_id(ident)
    with locked(project, "flush.lock"):
        attached = _check_request(project, kind, request, ident)
        existing = cycle_read(project, ident)
        if existing is not None:
            if existing.get("closed"):
                raise StoreRefused("cycle_exists", f"{ident} is closed; ids are never reused")
            if existing.get("kind") != kind or existing.get("request") != request:
                raise StoreRefused(
                    "cycle_exists",
                    f"{ident} is already open with kind {existing.get('kind')!r} "
                    f"and request {existing.get('request')!r}",
                )
            _activate(project, attached, ident)
            return existing
        clash = [
            record["id"]
            for record in cycles_open(project)
            if (record.get("kind") == "hotfix") == (kind == "hotfix")
        ]
        if clash:
            raise StoreRefused(
                "cycle_already_open",
                "a cycle of the same class is open: " + ", ".join(clash),
            )
        record = {
            "id": ident,
            "kind": kind,
            "title": title,
            "route": "standard" if request == "brief" else "",
            "opened": now or now_stamp(),
            "baseline": baseline,
            "request": request,
        }
        cycle_write(project, record)
        _activate(project, attached, ident)
        return record


def _check_request(project, kind: str, request: str, ident: str):
    """D4's request rule: the record of a CR request (``None`` for a brief),
    refused ``bad_request`` when it cannot run in this cycle."""
    from .requests import request_read

    if kind == "product":
        if request != "brief":
            raise StoreRefused(
                "bad_request", "a product cycle opens with the brief, not {req!r}".format(
                    req=request)
            )
        return None
    from .requests import REQUEST_ID_RE

    if not REQUEST_ID_RE.fullmatch(request):
        raise StoreRefused("bad_request", f"{request!r} is not a change request id")
    record = request_read(project, request)
    if record is None:
        raise StoreRefused("bad_request", f"no change request {request!r}")
    if record["status"] not in ("queued", "active") or record["cycle"] not in ("", ident):
        raise StoreRefused(
            "bad_request",
            f"{request} is {record['status']} in cycle {record['cycle']!r}",
        )
    return record


def _activate(project, attached, ident: str) -> None:
    """Write 2 of the opening: the request becomes active with the cycle set
    (a no-op when it already is)."""
    from .requests import request_set

    if attached is not None and attached["status"] == "queued":
        request_set(project, attached["id"], status="active", cycle=ident)


def cycle_dropped(project, cycle: str, *, typed_version: str = "") -> bool:
    """D39: the cycle's ``brief`` or ``spec`` decision was settled
    ``drop`` — the cycle was never released, so the close records no
    version (WR-survey-plan-18). The one home of the rule: ``cycle_close``
    and ``cycle close`` ask it here, never a copy
    (widen-survey-plan-r3-C1-2). One clause more (ORCH-504): a cycle of
    the feature workflow, kind ``feature`` or ``hotfix``, whose route is
    a fast one or not yet written, whose
    frame's own decision — ``blocked.feature``, or ``spec-gap.feature``
    at the frame's own gap on a fast route (ORCH-944) — is stored
    ``rejected`` — the person's
    ``descope`` — whose every story closure is descoped and none of whose
    stories is merged — was descoped out of the cycle: it closes with no
    version too. A clause beside it (ORCH-853): a cycle of kind
    ``maintenance`` that holds at least one story closure, whose every
    story closure is descoped and none of whose stories is merged, closes
    with no version too. The maintenance clause is the descope clause of a
    close with no version alone (ORCH-1130): a version typed at the close
    is never taken by it — with ``typed_version`` given the clause is left
    out, so the person's close typed with a version answers as on the base
    (refused with no approved release decision, the release checkpoint's
    own close with one); D39's drop and ORCH-504's clause keep the answer
    they always gave a typed version."""
    from .decisions import decision_read
    from .store import StoreRefused

    for kind in ("brief", "spec"):
        try:
            settled = decision_read(project, f"{kind}@{cycle}")
        except StoreRefused:
            continue
        if settled.get("status", "") != "open" and settled.get("choice", "") == "drop":
            return True
    if not typed_version and _descoped_maintenance(project, cycle):
        return True
    if _descoped_feature(project, cycle):
        return True
    return False


def feature_cycle_on_a_fast_route(project, cycle: str) -> dict | None:
    """The cycle's record when the cycle is of the feature workflow — the
    kinds :func:`surveys.feature.survey_begin` opens (``feature`` and
    ``hotfix``) — and its route is a fast one (``trivial``, ``bugfix``,
    ``hotfix``) or not yet written; ``None`` otherwise. Two callers ask
    it: the reader :func:`frame_rejected_decision` — the three seats of
    the dead-end rule read its answer through that reader — and, since
    ORCH-944, the settle check
    :func:`state.requests.fast_route_amend_check`, so one wording of the
    kinds and the route stands for the reader and the check both: a cycle
    of another kind, a standard route and a route written so hold no
    fast-route answer. It is not the only spelling of the two conditions:
    :func:`feature_survey_pending` keeps its own kind and route lines on
    the cycle record and asks the reader behind them
    (co-final-product-441-C2-1; folding them into this predicate is left
    for after 1.0)."""
    record = cycle_read(project, cycle)
    # the kinds surveys/feature.py::survey_begin opens
    if record is None or str(record.get("kind", "")) not in ("feature", "hotfix"):
        return None
    if str(record.get("route", "") or "") not in ("", "trivial", "bugfix", "hotfix"):
        return None
    return record


def frame_rejected_decision(project, cycle: str, workflow: str = "feature") -> dict | None:
    """The frame's own decision of this cycle stored ``rejected`` — the
    person's ``descope`` — or ``None``. The one home of the question, asked
    by the three seats of the dead-end rule:
    :func:`surveys.feature._rejected_frame_decision` (with
    :func:`surveys.feature._descope_out`), :func:`_descoped_feature` and
    :func:`delivery.governed._frame_descoped`. The decision is the
    ``blocked.<workflow>`` one, read first as the base read it (ORCH-504),
    or — since ORCH-944, at the frame's own gap on a fast route — the
    ``spec-gap.<workflow>`` one beside it. The cycle record is read through
    :func:`feature_cycle_on_a_fast_route`, which holds the kinds and
    the route it turns on (``feature`` and ``hotfix`` on a fast route or
    unrouted — a cycle of another kind, a standard route and a route
    written so hold no frame descope of this kind). The stored status,
    read as the close reads the release's (D6: the record through the
    reader's door, never the computed status); a refusal of the store for
    the decision's id reads as no such decision."""
    from .decisions import decision_read
    from .store import StoreRefused

    if feature_cycle_on_a_fast_route(project, cycle) is None:
        return None
    for kind in ("blocked", "spec-gap"):
        try:
            frame = decision_read(project, f"{kind}.{workflow}@{cycle}")
        except StoreRefused:
            continue
        if str(frame.get("status", "")) == "rejected":
            return frame
    return None


def _descoped_feature(project, cycle: str) -> bool:
    """ORCH-504's clause of :func:`cycle_dropped`: a cycle of the feature
    workflow, kind ``feature`` or ``hotfix``, whose route is a fast one or
    not yet written, whose frame's own decision — ``blocked.feature`` (the
    person's ``descope``, ORCH-504) or, at the frame's own gap on a fast
    route, ``spec-gap.feature`` (ORCH-944) — is stored ``rejected`` (read
    as the close reads the release's, D6, through
    :func:`frame_rejected_decision`), whose every story closure is
    descoped — none left that is neither merged nor descoped — and none of
    whose stories is merged: the cycle's whole work was taken out of it, so
    there is no released version to close with. The decision alone does not
    take the stories out — the survey does
    (:func:`surveys.feature._descope_out`) — so a close typed between the
    person's ``descope`` and the next survey still refuses
    (fix-feature-dead-end-C1-1); an empty story list holds, the unrouted
    case."""
    if frame_rejected_decision(project, cycle) is None:
        return False
    stories = [
        closure for closure in closures_list(project, cycle)
        if closure.get("workflow") == "story"
    ]
    return all(closure.get("descoped") for closure in stories) and not any(
        (closure.get("delivery") or {}).get("merged_sha") for closure in stories
    )


def _hub_reading(project) -> bool | None:
    """The hub half of :func:`feature_survey_pending`'s window, asked last,
    only where the window would otherwise hold
    (co-final-product-273-r2-C2-1): ``True`` at a hub, ``False`` at a
    single project, ``None`` where the project's own configuration does not
    load — the one read of the configuration the window's predicate makes,
    so a close outside the window reads none.

    A second definition stands beside :func:`state.worktrees._at_hub` on
    purpose (fix-feature-dead-end-C2-3): that one answers False too where
    no ``factory.toml`` stands at all, this one answers ``None`` — never an
    error, the question ``hub or not`` is left unanswered — also where the
    configuration is there but does not load
    (co-final-product-273-r2-C2-1): a close beside such a configuration
    answers the base's sentence, inside the window and outside it, so the
    window's predicate of :func:`feature_survey_pending` closes where the
    configuration could not be read."""
    from .hub import _config_or_none, _is_hub_config
    from ..config import ConfigError

    try:
        config = _config_or_none(root_of(project))
    except ConfigError:
        return None
    return _is_hub_config(config)


def feature_survey_pending(project, cycle: str) -> str:
    """The window between the person's ``descope`` and the next feature
    survey (fix-feature-dead-end-C2-3): a cycle of the feature workflow,
    kind ``feature`` or ``hotfix``, whose route is a fast one or not yet
    written, whose frame's own decision — ``blocked.feature`` or, at the
    frame's own gap on a fast route, ``spec-gap.feature`` (ORCH-944) — is
    stored ``rejected``, the decision of :func:`_descoped_feature`'s
    clause through :func:`frame_rejected_decision` — and none of whose
    story closures holds a merged delivery yet (a closure whose
    ``delivery`` holds a ``merged_sha``). The one read of the
    cycle record decides the window and gives the request: the answer is
    the change request's id the cycle record names (its ``request``,
    ``CR-`` and three digits or more, :data:`state.requests.REQUEST_ID_RE`),
    the one command the survey takes, and where the record names no change
    request's id the window does not hold and the close answers the base's
    sentence (co-final-product-273-r3, ORCH-1592). The window alone: where
    a story of the cycle is merged, the cycle goes on to its release and
    the close answers the version remedy as the base does. The one home
    of the condition ``cycle close``'s refusal reads: asked beside
    :func:`cycle_dropped`, in the window the version its refusal named
    cannot work (no release was approved), so the refusal names the
    survey with the request, which takes the stories out and closes the
    cycle, or names what still stands in its way. Shaped like the head of
    :func:`_descoped_feature` — the kinds surveys/feature.py::survey_begin
    opens, the route, the decision read as the close reads the release's
    (D6), the story closures :func:`closures_list` reads — and asked
    beside it. Since ORCH-944 the decision is read through
    :func:`frame_rejected_decision`, which asks the kinds and the route
    again (:func:`feature_cycle_on_a_fast_route`); the two conditions on
    the cycle record stand written out here as well, before the reader is
    asked (co-final-product-441-C2-1; the fold is left for after 1.0).
    Not at a hub: there the survey the sentence names refuses the member's
    story worktree (ORCH-850's false sentence) and closes nothing, so the
    predicate answers empty — the project read by :func:`_hub_reading` —
    and the close says the version remedy the base says. The hub guard is
    asked last, only where the window would otherwise hold
    (co-final-product-273-r2-C2-1): a close outside the window reads no
    configuration, and where the configuration does not load the window
    does not hold either — the close answers the base's bytes there,
    inside the window and outside it. The baseline question stands beside
    the survey's own preconditions (ORCH-1753, cured as its ruling's way
    (a)): it is asked only where the survey typed as named itself asks
    ``baseline_exists`` — not for the frame's one open feature cycle, whose
    survey asks ``cycle_open`` in its place
    (:func:`surveys.feature.precondition_rows`, ORCH-198: the baseline was
    judged when the cycle opened and the cycle stored it) — so there the
    close's sentence names the survey, whose command takes the stories out
    and closes the cycle whatever became of the standing ``spec`` decision
    after the opening (measured end to end through the real commands,
    2026-12-08). Where the window's cycle is a hotfix, or a second cycle
    stands open beside it, the survey asks ``baseline_exists``, and the
    question is asked here: :func:`surveys.feature.baseline_of` answers the
    project's baseline — closed cycle records, the standing closure, the
    standing ``spec`` decision and the baseline gate's record — and where
    it answers empty the survey typed there refuses ``baseline_exists``
    before anything else, so the predicate answers empty and the close says
    the version remedy the base says: never a step the typed survey would
    refuse. A read of records and decisions, never of the
    configuration."""
    from .requests import REQUEST_ID_RE
    from .store import StoreError
    from .surveys.feature import baseline_of

    record = cycle_read(project, cycle)
    if record is None or str(record.get("kind", "")) not in ("feature", "hotfix"):
        return ""
    if str(record.get("route", "") or "") not in ("", "trivial", "bugfix", "hotfix"):
        return ""
    request = str(record.get("request", ""))
    if not REQUEST_ID_RE.fullmatch(request):
        return ""
    if frame_rejected_decision(project, cycle) is None:
        return ""
    stories = [
        closure for closure in closures_list(project, cycle)
        if closure.get("workflow") == "story"
    ]
    if any(
        (closure.get("delivery") or {}).get("merged_sha") for closure in stories
    ):
        return ""
    # ORCH-1753 (way (a) of its cure): the survey typed as named refuses
    # `baseline_exists` where the project's baseline as
    # surveys.feature.baseline_of reads it answers empty (ORCH-1592), and
    # its own rows ask `cycle_open` in `baseline_exists`'s place for the
    # frame's one open feature cycle (surveys.feature's
    # precondition_rows, ORCH-198). The question is asked only where the
    # survey itself asks `baseline_exists`; the read touches cycle and
    # closure records, the clone record (cycles_open's order), the
    # standing spec decision and the baseline gate's record — never the
    # configuration, so a factory.toml that does not load keeps answering
    # the base's bytes (co-final-product-273-r2-C2-1).
    try:
        open_cycles = cycles_open(root_of(project))
    except StoreError:
        open_cycles = []
    own_open = (
        len(open_cycles) == 1
        and str(open_cycles[0].get("kind", "")) == "feature"
        and str(open_cycles[0].get("id", "")) == cycle
    )
    if not own_open and not baseline_of(root_of(project)):
        return ""
    # fix-feature-dead-end-C2-3, the hub, asked last
    # (co-final-product-273-r2-C2-1): the survey the sentence names closes
    # nothing at a hub — its refusal of the member's story worktree stands
    # in the way — and where the configuration does not load the close
    # answers the version remedy, word for word the base's, inside the
    # window and outside it.
    hub = _hub_reading(project)
    if hub is None or hub:
        return ""
    return request


def _descoped_maintenance(project, cycle: str) -> bool:
    """The maintenance clause of :func:`cycle_dropped` (ORCH-853, the
    sibling of ORCH-504's, :func:`_descoped_feature`): a cycle of kind
    ``maintenance`` that holds at least one story closure, whose every
    story closure is descoped and none of whose stories is merged, was
    descoped out of the batch — the person's ``vsdd cycle close --cycle
    <id>`` closes it with no version. Not dropped here: a cycle with a
    delivered story, with a story that is neither delivered nor descoped,
    or with no story closure at all — the maintenance run opens the cycle
    before any story is admitted, so a cycle without one can stand. A
    story closure that cannot be read is no descoped one:
    :func:`closures_list` reads every closure of the cycle, so a record
    that does not parse raises through it and the clause catches
    nothing."""
    record = cycle_read(project, cycle)
    if record is None or str(record.get("kind", "")) != "maintenance":
        return False
    stories = [
        closure for closure in closures_list(project, cycle)
        if closure.get("workflow") == "story"
    ]
    return bool(stories) and all(closure.get("descoped") for closure in stories) and not any(
        (closure.get("delivery") or {}).get("merged_sha") for closure in stories
    )


def cycle_close(project, cycle: str, *, version: str = "", now: str | None = None) -> dict:
    """Close one cycle: 5.2's write order under the lock. The opening flush
    is committed first and its ``HEAD`` is the ``archive_commit`` (D5);
    where this clone's own sync has reported a claim of the cycle lost (team
    use on, an entry of the cycle in the flush row's lost list), the close
    asks the claim guard for ``cycle.json``, forgets the cycle's losses and
    runs one more whole flush, whose ``HEAD`` is the ``archive_commit``; then
    the close fields, the requests (D7), the tree directories, the local
    runs and the evidence, then a last flush. A cycle already closed is
    finished: its record stays byte for byte, the rest of the order is
    completed, which is the recovery of a kill in the middle. The cycle's
    losses are forgotten behind the opening flush, its head check, the
    guard's ask and the hold of the record the close is about to write
    (the cap and the schema, asked before the clearing, ORCH-2418): a
    refusal at any of those keeps every entry; where the second flush
    fails, or where the HEAD read behind it is not 40 hex digits, the
    entries are written back; a failure of git's own at that reading
    (``git_failed``) stands outside the put-back and leaves them cleared
    (ORCH-2430). A close of a cycle already closed forgets the cycle's
    losses where team use holds the cycle's entry in the flush row's lost
    list (ORCH-2420), and its last flush commits the record the
    lost-claim selection held back. Refuses
    ``bad_cycle_id`` (``_standing`` included), ``unknown_cycle``,
    ``version_required`` (an open cycle not dropped (D39), no version) and
    ``flush_failed`` with the flush's message."""
    from .store import StoreRefused, locked, now as now_stamp

    _check_cycle_id(cycle)
    result = {
        "cycle": cycle,
        "state": "",
        "record": {},
        "requests": [],
        "pruned": [],
        "kept": [],
        "flush": "",
        "error": "",
    }
    with locked(project, "flush.lock"):
        record = cycle_read(project, cycle)
        if record is None:
            raise StoreRefused("unknown_cycle", f"no cycle {cycle!r}")
        if record.get("closed"):
            result["state"] = "finished"
            # ORCH-2420's way back at the close, on the measure of
            # tests/unit/test_co_final_product_474_round.py's
            # closed-cycle cell: the cycle stands closed, so the close's
            # open path — the guard, the flushes it can refuse at, the
            # record's write — is not this close's. Where team use holds
            # an entry of the closed cycle in the flush row's lost list,
            # the losses are forgotten here, as the trunk's flush
            # ``cycle <id> closed`` forgot them, and the last flush below
            # commits the records the lost-claim selection held back.
            # The flush row is read at every close of a cycle that is
            # already closed, before team use is asked. With team use
            # off, and where no entry of the cycle stands, nothing is
            # forgotten, nothing more is committed and every answer is
            # the one the close gave before this cure.
            from .claims import team_on
            from .claims_sync import flush_row, forget_lost_cycle

            try:
                lost_there = flush_row(root_of(project)).get("lost", [])
            except (StoreCorrupt, OSError):
                lost_there = []  # a row that cannot be read clears nothing
            if team_on(root_of(project)) and any(
                    item.get("cycle") == cycle for item in lost_there):
                forget_lost_cycle(root_of(project), cycle)
        else:
            if not version and not cycle_dropped(project, cycle):
                raise StoreRefused(
                    "version_required", "closing an open cycle needs the released version"
                )
            outcome = _flush(project, f"cycle {cycle} close")
            if not outcome["ok"] or outcome["state"] not in ("committed", "clean"):
                raise StoreRefused(
                    "flush_failed", outcome["error"] or f"flush state {outcome['state']!r}"
                )
            head = _git_output(project, "rev-parse", "HEAD")
            if not re.fullmatch(r"[0-9a-f]{40}", head):
                raise StoreRefused(
                    "flush_failed", f"the state branch's HEAD {head!r} is not 40 hex digits"
                )
            path = cycle_dir(project, cycle) / "cycle.json"
            # ORCH-2251's exit at the close (the ruling (P2) of
            # co-final-product-468-r2) with ORCH-2418's hold beside it.
            # Where entries of the cycle stand in the flush row's lost
            # list (team use on), the close asks the guard for the cycle
            # record's path — claim_not_held where another clone holds
            # the cycle's claim — then holds the record it is about to
            # write against the record's cap and its schema, the two
            # refusals of ``store.write_record``, asked before the cycle
            # record is written and before the clearing (the opening
            # flush may already have committed). Both sit before the
            # entries leave: a close refused there keeps every entry and
            # the lost run's record stands uncommitted (held by
            # tests/unit/test_co_final_product_474_round.py's over-cap
            # cell). Then the entries leave and one more whole flush with
            # the close's reason commits the records the lost-claim
            # selection held back: its HEAD is the archive commit. Where
            # that flush is not ok, or neither committed nor clean, or
            # where the HEAD read behind it is not 40 hex digits, the
            # entries the clearing removed are put back and the close is
            # refused flush_failed. A failure of git's own at that
            # reading of HEAD (``git_failed``: git exits non-zero, times
            # out or cannot run) arises behind the clearing too and
            # stands outside the put-back: the entries then stay cleared
            # and the second flush may already have committed the lost
            # run's record, as before this cure (ORCH-2430: read in the
            # code, played by nobody). Where no entry of the cycle
            # stands, and with team use off, the close runs with one
            # first flush and no ask, as before this cure.
            from .claims import guard, team_on
            from .claims_sync import forget_lost_cycle, flush_row, write_flush_row

            try:
                lost_now = flush_row(root_of(project)).get("lost", [])
            except (StoreCorrupt, OSError):
                lost_now = []  # a row that cannot be read clears nothing
            if team_on(root_of(project)) and any(
                    item.get("cycle") == cycle for item in lost_now):
                guard(path)
                refusal = _unwritten_refusal(
                    path,
                    dict(record, closed=now or now_stamp(), version=version,
                         archive_commit=head),
                    CYCLE_CAP,
                )
                if refusal is not None:
                    raise refusal
                snapshot = [dict(item) for item in lost_now]
                forget_lost_cycle(root_of(project), cycle)
                archived = _flush(project, f"cycle {cycle} close")
                if not archived["ok"] or archived["state"] not in (
                        "committed", "clean"):
                    write_flush_row(
                        root_of(project),
                        lambda row, kept=snapshot: row.update({"lost": kept}))
                    raise StoreRefused(
                        "flush_failed",
                        archived["error"] or f"flush state {archived['state']!r}",
                    )
                head = _git_output(project, "rev-parse", "HEAD")
                if not re.fullmatch(r"[0-9a-f]{40}", head):
                    write_flush_row(
                        root_of(project),
                        lambda row, kept=snapshot: row.update({"lost": kept}))
                    raise StoreRefused(
                        "flush_failed",
                        f"the state branch's HEAD {head!r} is not 40 hex digits",
                    )
            record["closed"] = now or now_stamp()
            record["version"] = version
            record["archive_commit"] = head
            write_record(path, record, cap=CYCLE_CAP, schema="cycle-record")
            result["state"] = "closed"
        result["record"] = record
        result["requests"] = _settle_requests(project, cycle, record)
        _prune(project, cycle, record, result)
        final = _flush(project, f"cycle {cycle} closed")
        result["flush"] = final["state"]
        result["error"] = "" if final["ok"] else final["error"]
    return result


def _unwritten_refusal(path: Path, record: dict, cap: int) -> StoreRefused | None:
    """The refusal :func:`write_record` would raise for ``record`` at
    ``path``, asked without writing: the schema's judgement first, then
    the encoded size against ``cap`` — the encoded form the tracked one
    (``indent=2``), the only form a cycle record takes. Answers ``None``
    when the write would go through. The close asks this before it clears
    the cycle's lost-claim entries, so a close refused for its record
    keeps every entry (ORCH-2418, held by
    tests/unit/test_co_final_product_474_round.py's over-cap cell)."""
    from ..schema import validate
    from .store import _encoded, _registry, _under_local, schema_of

    problems = validate(record, schema_of("cycle-record"), _registry())
    if problems:
        detail = "; ".join(str(problem) for problem in problems[:5])
        return StoreRefused(
            "schema_invalid", f"{path.name}: fails cycle-record: {detail}"
        )
    data = _encoded(record, compact=_under_local(path))
    if len(data) > cap:
        return StoreRefused(
            "over_cap", f"{path.name} is {len(data)} bytes; the cap is {cap}"
        )
    return None


def _flush(project, reason: str) -> dict:
    from .commits import flush

    return flush(root_of(project), reason)


def _git_output(project, *args: str) -> str:
    from .store import git

    return git(root_of(project) / ".factory", *args).strip()


def _settle_requests(project, cycle: str, record: dict) -> list[str]:
    """D7: the request the cycle record names becomes ``done`` — a queued one
    first made ``active`` with this cycle, the recovery of a kill between the
    opening's two writes (5.2 row 1) — and every other active one of the
    cycle ``dropped``. At the descope close — the cycle a clause of
    :func:`cycle_dropped` names (ORCH-504's, or the maintenance clause beside
    it, ORCH-853) — the named request becomes ``dropped`` at a close with no
    version alone: a version typed beside a descope clause's close stands in
    the record and settles the request as the release row's alone does
    (``done``, ORCH-1130; a request that was not delivered does not read
    done at the descope close the clauses serve). The ids changed, in
    order."""
    from .requests import requests_list, request_set

    changed: list[str] = []
    named = record.get("request", "")
    delivered = "done"
    if not str(record.get("version", "") or "") and (
        _descoped_feature(project, cycle) or _descoped_maintenance(project, cycle)
    ):
        delivered = "dropped"
    for item in requests_list(project):
        if item["status"] == "done":
            continue
        if (
            item["id"] == named
            and item["status"] in ("queued", "active")
            and item["cycle"] in ("", cycle)
        ):
            if item["status"] == "queued":
                request_set(project, item["id"], status="active", cycle=cycle)
            request_set(project, item["id"], status=delivered)
            changed.append(item["id"])
        elif item["cycle"] == cycle and item["status"] == "active":
            request_set(project, item["id"], status="dropped")
            changed.append(item["id"])
    return changed


def cycles_unfinished(project) -> list[str]:
    """Closed cycles with a request neither ``done`` nor ``dropped`` — the
    record's named request whichever cycle field it carries, the recovery of
    a kill between the opening's two writes — or, with pruning on, a
    *removable* target of A1 or A2 (5.3): what the close kept with a reason
    does not hold the cycle. A kill in the middle of a close lists the cycle
    here."""
    from .requests import REQUEST_ID_RE, request_read, requests_list

    out: list[str] = []
    for record in _all_records(project):
        if not record.get("closed"):
            continue
        cycle = record["id"]
        pending = any(
            item["status"] not in ("done", "dropped")
            for item in requests_list(project, cycle=cycle)
        )
        named = str(record.get("request", ""))
        if not pending and REQUEST_ID_RE.fullmatch(named):
            attached = request_read(project, named)
            if (
                attached is not None
                and attached["status"] not in ("done", "dropped")
                and attached["cycle"] in ("", cycle)
            ):
                pending = True
        if pending:
            out.append(cycle)
            continue
        on, _reason = _prune_on(project)
        if on and (_tree_targets(project, cycle, record) or _run_targets(project, cycle)):
            out.append(cycle)
    return sorted(out)


def _tree_proof(project, cycle: str, record: dict, state_rel: str) -> str:
    """A1's proof for one tree directory, shared by the prune and
    ``cycles_unfinished``: ``""`` when the directory is removable, else the
    reason it is kept (5.3). One status call serves the decision and the
    names the kept reason carries."""
    path = root_of(project) / ".factory" / state_rel
    if path.is_symlink() or not path.is_dir():
        return "not a real directory"
    status, error = _status_report(project, state_rel)
    if status is None:
        # A refusal proves nothing either way; the kept reason is the
        # refusal, not a claim about the directory's contents
        # (WR-cycles-C2-2).
        return f"git would not report on it: {error}"
    if status:
        return "holds uncommitted, untracked or ignored files: " + status.replace(
            "\x00", "\n"
        ).strip()
    archive = str(record.get("archive_commit", ""))
    if archive:
        try:
            _git(project, "diff", "--quiet", archive, "--", state_rel)
        except StoreRefused as exc:
            return str(exc)
    return ""


def _tree_targets(project, cycle: str, record: dict) -> bool:
    """Whether a removable directory of A1 is still on the tree."""
    for state_rel in (f"demo/{cycle}", f"holdout/evaluations/{cycle}"):
        path = root_of(project) / ".factory" / state_rel
        if path.exists() and _tree_proof(project, cycle, record, state_rel) == "":
            return True
    return False


def _runs_walk(project):
    """One walk over ``local/runs/`` shared by the prune and the unfinished
    read (A2): ``(entry, removable, named, problem)`` per real directory.
    ``removable`` is the run's record when A2's whole proof holds, else
    ``None``; ``named`` is the raw record when one reads back. ``problem`` is
    a kept-line reason — a name that is no run id, a record that does not
    validate — or ``""``. A stray file (``.DS_Store`` and kin) is not a run.
    A corrupt record ends the walk: none of that kind is pruned (5.1's
    row)."""
    runs = root_of(project) / ".factory" / "local" / "runs"
    if not runs.is_dir():
        return
    for entry in sorted(runs.iterdir()):
        if not entry.is_dir():
            continue
        try:
            removable = run_removable(project, entry.name)
        except StoreRefused as exc:
            yield entry, None, None, f"the name is not a run id: {exc}"
            continue
        if removable is not None:
            yield entry, removable, removable, ""
            continue
        try:
            named = read_record(entry / "run.json")
        except StoreCorrupt as exc:
            yield entry, None, None, f"a run record does not validate: {exc}; no run is pruned"
            return
        except OSError as exc:
            yield entry, None, None, f"a run record cannot be read: {exc}; no run is pruned"
            return
        yield entry, None, named, ""


def _run_targets(project, cycle: str) -> bool:
    """Whether a removable local run naming this cycle still exists (A2's
    proof)."""
    for _entry, removable, _named, problem in _runs_walk(project):
        if problem or removable is None:
            continue
        if removable.get("cycle") == cycle:
            return True
    return False


def _all_records(project) -> list[dict]:
    directory = cycles_dir(project)
    records: list[dict] = []
    if not directory.is_dir():
        return records
    for entry in sorted(directory.iterdir()):
        if not entry.is_dir() or entry.name == STANDING:
            continue
        record = read_record(entry / "cycle.json", "cycle-record")
        if record is not None:
            records.append(record)
    return records


def own_spec_status(project, cycle: str) -> str:
    """CL-R2's one predicate: this cycle's own ``spec`` decision's status,
    ``""`` when the cycle holds no ``spec`` decision at all. Decisions of
    other cycles — and of ``_standing`` — are never read."""
    from .decisions import decision_status

    if not (cycle_dir(project, cycle) / "decisions" / "spec.json").is_file():
        return ""
    return decision_status(project, f"spec@{cycle}")


def run_removable(project, run: str) -> dict | None:
    """The one proof before a run directory is removed (A2): the run record
    when ``run.json`` validates, names its directory and has ended."""
    from .store import StoreCorrupt

    path = root_of(project) / ".factory" / "local" / "runs" / safe_segment(run) / "run.json"
    try:
        record = read_record(path, "run-record")
    except StoreCorrupt:
        return None
    if record is None:
        return None
    if record.get("id") != run or not record.get("ended"):
        return None
    return record


def standing_prune(project, *, now=None) -> list[str]:
    """D8: a decision record and packet of ``_standing`` whose ``settled``
    lies more than :data:`STANDING_KEEP_DAYS` before ``now``, whose kind is
    not ``spec``, and whose both files are committed and unchanged, is
    removed — the packet first, so a kill leaves a record that still
    qualifies. The destructive pass holds the flush lock from first read to
    last unlink (5.2). Returns the root-relative paths removed."""
    from .store import StoreCorrupt, locked, parse_time

    with locked(project, "flush.lock"):
        directory = cycle_dir(project, STANDING) / "decisions"
        if not directory.is_dir():
            return []
        moment = parse_time(now) if now else _now_epoch()
        removed: list[str] = []
        for path in sorted(directory.glob("*.json")):
            try:
                record = read_record(path, "decision-record")
            except StoreCorrupt:
                continue  # no readable settled stamp: kept (T7)
            if record is None:
                continue
            settled = str(record.get("settled", ""))
            stamp = parse_time(settled)
            if not settled or stamp == 0.0 or record.get("kind", "") == "spec":
                continue
            if moment - stamp <= STANDING_KEEP_DAYS * 86400:
                continue
            packet = path.with_suffix(".md")
            if not _committed_and_unchanged(project, path.relative_to(root_of(project))):
                continue
            if packet.is_file() and not _committed_and_unchanged(
                project, packet.relative_to(root_of(project))
            ):
                continue
            if packet.is_file():
                packet.unlink()
                removed.append(packet.relative_to(root_of(project)).as_posix())
            path.unlink()
            removed.append(path.relative_to(root_of(project)).as_posix())
        return removed


def _now_epoch() -> float:
    import time

    return time.time()


def _committed_and_unchanged(project, rel) -> bool:
    """Fact 1: ``git status --porcelain=v1 -z --untracked-files=all --ignored``
    prints nothing for a committed, unchanged directory or file. ``rel`` is
    project-relative; the pathspec is state-relative, the git call runs in the
    state worktree. A git refusal proves nothing and is not committed
    (finding C1-1)."""
    state_rel = Path(rel).as_posix()
    if state_rel.startswith(".factory/"):
        state_rel = state_rel[len(".factory/") :]
    status = _status_output(project, state_rel)
    return status is not None and status == ""


def _status_report(project, state_rel: str) -> tuple[str | None, str]:
    """Fact 1's porcelain output for a state-relative pathspec, with git's
    error beside it: the output is ``None`` and the error the refusal's
    message when git refuses — a moved project's broken worktree pointer
    among them. A refusal is not the empty output of a clean tree."""
    try:
        return (
            _git_output(
                project, "status", "--porcelain=v1", "-z", "--untracked-files=all",
                "--ignored", "--", state_rel,
            ),
            "",
        )
    except StoreRefused as exc:
        return None, str(exc)


def _status_output(project, state_rel: str) -> str | None:
    """Fact 1's porcelain output for a state-relative pathspec; ``None`` when
    git refuses."""
    return _status_report(project, state_rel)[0]


def _prune_on(project) -> tuple[bool, str]:
    """Whether the prunes run at all: ``state.prune_closed_cycles``. A
    ``factory.toml`` that does not load reads as pruning off, and the second
    item is the reason a ``kept`` line reports (5.1's row)."""
    try:
        from ..config import ConfigError, load as load_config

        config = load_config(root_of(project) / ".factory" / "factory.toml")
        data = getattr(config, "data", config)
        section = data.get("state") or {}
        return section.get("prune_closed_cycles", True) is not False, ""
    except ConfigError as exc:
        return False, f"pruning skipped: {exc}"


def _prune(project, cycle: str, record: dict, result: dict) -> None:
    """A1 to A3, each proof first; a failing proof leaves the target and adds
    a ``kept`` line (5.3)."""
    on, reason = _prune_on(project)
    if not on:
        if reason:
            result["kept"].append({"path": ".factory/factory.toml", "reason": reason})
        return
    _prune_tree_dirs(project, cycle, record, result)
    _prune_runs(project, cycle, result)
    _prune_evidence(project, cycle, result)


def _prune_tree_dirs(project, cycle: str, record: dict, result: dict) -> None:
    """A1: ``demo/<cycle>/`` and ``holdout/evaluations/<cycle>/`` leave the
    working tree once A1's whole proof holds (5.3)."""
    for state_rel in (f"demo/{cycle}", f"holdout/evaluations/{cycle}"):
        path = root_of(project) / ".factory" / state_rel
        if not path.exists():
            continue
        reason = _tree_proof(project, cycle, record, state_rel)
        if reason:
            result["kept"].append({"path": f".factory/{state_rel}", "reason": reason})
            continue
        _rmtree(path)
        result["pruned"].append(f".factory/{state_rel}")


def _git(project, *args: str) -> str:
    from .store import git

    return git(root_of(project) / ".factory", *args)


def _prune_runs(project, cycle: str, result: dict) -> None:
    """A2: the cycle's own ended runs leave ``local/runs/``, each proven by
    :func:`run_removable` — the walk the unfinished read shares. A corrupt
    record prunes none of that kind (5.1's row); a live run of this cycle is
    kept with its reason; a healthy run of another cycle is not this close's
    to touch."""
    seen = list(_runs_walk(project))
    for entry, _removable, _named, problem in seen:
        if problem:
            result["kept"].append(
                {"path": f".factory/local/runs/{entry.name}", "reason": problem}
            )
        elif _removable is None and _named is not None and _named.get("cycle") == cycle:
            result["kept"].append(
                {"path": f".factory/local/runs/{entry.name}", "reason": "the run is live"}
            )
    if any("does not validate" in problem or "cannot be read" in problem for *_, problem in seen):
        return
    for entry, removable, _named, problem in seen:
        if problem or removable is None:
            continue
        if removable.get("cycle") == cycle:
            _rmtree(entry)
            result["pruned"].append(f".factory/local/runs/{entry.name}")


def _prune_evidence(project, cycle: str, result: dict) -> None:
    """A3: the evidence of a subject that a closure of this cycle — and of no
    open one and not ``_standing`` — holds. A subject-less closure (the plan
    closure among them) holds no evidence and is skipped."""
    from .gate_evidence import evidence_dir, evidence_drop
    from .store import StoreError

    subjects: list[str] = []
    for closure in closures_list(project, cycle):
        subject = str(closure.get("subject", ""))
        if not subject:
            continue
        if subject not in subjects:
            subjects.append(subject)
    holder_cycles = [record["id"] for record in cycles_open(project)]
    if STANDING not in holder_cycles:
        holder_cycles.append(STANDING)
    holders = {
        subject
        for other in holder_cycles
        if other != cycle
        for other_closure in closures_list(project, other)
        for subject in [str(other_closure.get("subject", ""))]
        if subject
    }
    for subject in subjects:
        if subject in holders:
            result["kept"].append(
                {"path": f".factory/local/evidence/{subject}",
                 "reason": "an open cycle or _standing holds a closure of the subject"}
            )
            continue
        try:
            target = evidence_dir(project, subject)
        except StoreError as exc:
            result["kept"].append(
                {"path": f".factory/local/evidence/{subject}", "reason": str(exc)}
            )
            continue
        if target.is_symlink():
            result["kept"].append(
                {"path": f".factory/local/evidence/{subject}",
                 "reason": "the evidence directory is a link"}
            )
            continue
        if not target.is_dir():
            continue  # nothing that exists is removed: nothing to list
        try:
            evidence_drop(project, subject)
        except (StoreError, OSError) as exc:
            result["kept"].append(
                {"path": f".factory/local/evidence/{subject}", "reason": str(exc)}
            )
            continue
        result["pruned"].append(f".factory/local/evidence/{subject}")


def _rmtree(path) -> None:
    import shutil

    shutil.rmtree(path)


#: The public name of the committed-and-unchanged check (finding
#: WR-survey-plan-25); the frame package reads it for D9.
committed_and_unchanged = _committed_and_unchanged
