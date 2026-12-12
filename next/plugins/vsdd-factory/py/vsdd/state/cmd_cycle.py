"""``vsdd cycle close`` (commands/cycle-close.md; the widen plan's 3.4).

The repair path for a cycle the ``release`` checkpoint did not close; person
only. Without ``--cycle`` the candidates are the open cycles and the closed
ones whose close has work left; more than one is a usage error. The command
closes a cycle whose ``release`` decision is stored ``approved``, or — since
decision D39 — a never-released cycle whose ``brief`` or ``spec`` decision
was settled ``drop``, or — since ORCH-504 — a feature cycle of a fast route
(or with no route yet) whose ``blocked.feature`` decision is stored
``rejected``, every story of it descoped and none merged: the cycle the
person descoped out of; or — since ORCH-853 — a maintenance cycle whose
every fix story is descoped and none merged, at a close with no version (a
version typed at the close leaves that clause out, ORCH-1130). A live run
lock entry, a refused flush and a release decision that is not approved
each exit 1 with a remedy; a usage or environment error exits 2.
"""

from __future__ import annotations

import argparse

from ..cli.dispatch import Command, Reply, Refuse
from .store import StoreRefused

_SUMMARY = (
    "close a cycle that is released, whose brief or spec was dropped, "
    "or whose feature or every maintenance fix was descoped (person only)"
)

_VERSION_REMEDY = (
    "give the released version: vsdd cycle close --cycle <id> --version <version>"
)

_SURVEY_REMEDY = (
    "the descope is settled; the feature survey takes the stories out "
    "and closes the cycle, or names what still stands in its way: "
    "/vsdd-factory:feature"
)

_LIVE_REMEDY = (
    "a run is live ({workflow} {subject}); wait, or when you know it is gone: "
    "vsdd lock release --force"
)

_FIELDS = (
    "cycle",
    "state",
    "closed",
    "version",
    "archive_commit",
    "requests",
    "pruned",
    "kept",
    "flush",
    "error",
)


def _run(inv, args: argparse.Namespace) -> Reply:
    inv.require_person("cycle close")
    from .cycles import (
        _check_cycle_id, cycle_close, cycle_dropped, cycle_read, cycles_open,
        cycles_unfinished, feature_survey_pending,
    )

    cycle = args.cycle or ""
    if cycle:
        try:
            _check_cycle_id(cycle)
        except StoreRefused as exc:
            raise Refuse(f"not a cycle id ({exc}); name a cycle with --cycle <id>") from None
    if not cycle:
        candidates = [record["id"] for record in cycles_open(inv.root)]
        for unfinished in cycles_unfinished(inv.root):
            if unfinished not in candidates:
                candidates.append(unfinished)
        if not candidates:
            return _refused("none", "", "no cycle is open and no close has work left")
        if len(candidates) > 1:
            raise Refuse(
                "several cycles are candidates: "
                + ", ".join(candidates)
                + "; name one with --cycle"
            )
        cycle = candidates[0]
    record = cycle_read(inv.root, cycle)
    if record is None:
        raise Refuse(f"no cycle {cycle!r}")
    # D39: a cycle whose brief or spec decision was settled drop closes
    # without a version — it was never released, so the close records none
    # (WR-survey-plan-18). The rule's one home is cycles.cycle_dropped.
    if not record.get("closed") and not args.version and not cycle_dropped(inv.root, cycle):
        # fix-feature-dead-end-C2-3: between the person's `descope` (the
        # blocked.feature decision stored rejected on a fast or unrouted
        # feature route) and the next feature survey, where no story of the
        # cycle is merged (cycles.feature_survey_pending, the window's one
        # predicate), the version remedy cannot work — the release
        # checkpoint has no approved decision — so the refusal names the
        # survey with the change request the cycle record names (the
        # predicate's answer), which takes the stories out and closes the
        # cycle or names what still stands in its way
        # (co-final-product-273-r3, ORCH-1592). Beside _descoped_feature.
        request = feature_survey_pending(inv.root, cycle)
        if request:
            raise Refuse(f"{cycle} is open; {_SURVEY_REMEDY} {request}")
        # ORCH-2547 (co-final-product-501-r2): the version remedy this
        # sentence names is refused too while no release decision of the
        # cycle is stored approved — the close typed with a version then
        # answers the second refusal below — and the release checkpoint is
        # the authority. Held by the round's test
        # next/tests/unit/test_co_final_product_501_round.py.
        raise Refuse(
            f"{cycle} is open; {_VERSION_REMEDY}; as the cycle stands, "
            "a close with a version is refused too unless its release "
            "decision is approved: the release checkpoint is the authority"
        )
    if not _closable(inv, cycle, record, version=args.version or ""):
        return _refused(
            "refused",
            cycle,
            f"no approved release decision for {cycle}; the release checkpoint is the authority",
        )
    error = _live_lock_error(inv)
    if error:
        return _refused("refused", cycle, error)
    try:
        result = cycle_close(inv.root, cycle, version=args.version or "")
    except StoreRefused as exc:
        return _refused("refused", cycle, str(exc))
    stored = result["record"]
    state = result["state"]
    data = {
        "cycle": cycle,
        "state": state,
        "closed": stored.get("closed", ""),
        "version": stored.get("version", ""),
        "archive_commit": stored.get("archive_commit", ""),
        "requests": result["requests"],
        "pruned": result["pruned"],
        "kept": result["kept"],
        "flush": result["flush"],
        "error": error or result["error"],
    }
    return Reply(ok=state in ("closed", "finished"), data=data)


def _refused(state: str, cycle: str, error: str) -> Reply:
    data = {field: (cycle if field == "cycle" else "") for field in _FIELDS}
    data["state"] = state
    data["requests"] = []
    data["pruned"] = []
    data["kept"] = []
    data["error"] = error
    return Reply(ok=False, data=data)


def _closable(inv, cycle: str, record: dict, version: str = "") -> bool:
    """D6's table :data:`_CLOSABLE`: either row closes. Finishing a close
    never re-asks the release. The stored status is read, never the computed
    one: the computed status would turn ``stale`` with the release's own
    merge or tag commit. ``version`` is what the caller's close carries: a
    version typed at the close is the release row's alone (ORCH-1130)."""
    if record.get("closed"):
        return True
    return any(row(inv, cycle, version) for row in _CLOSABLE)


def _release_row(inv, cycle: str, version: str = "") -> bool:
    """D6, row 1: the ``release`` decision stored ``approved``. A ``release``
    decision that exists but is open or asks for revision is not closable by
    it — the next row still may close."""
    from .decisions import decision_read
    from .store import StoreRefused

    try:
        release = decision_read(inv.root, f"release@{cycle}")
    except StoreRefused:
        return False
    return release.get("status", "") == "approved"


def _dropped_row(inv, cycle: str, version: str = "") -> bool:
    """D39, row 2: a never-released cycle whose ``brief`` or ``spec``
    decision was settled ``drop`` — and, ORCH-504, a feature cycle of a
    fast route (or with no route yet) whose ``blocked.feature`` decision is
    stored ``rejected``, every story of it descoped and none merged — and,
    ORCH-853, a maintenance cycle whose every fix story is descoped and
    none merged: the one home of the rule is
    :func:`cycles.cycle_dropped` (widen-survey-plan-r3-C1-2). The
    maintenance clause counts at a close with no version alone (ORCH-1130):
    a version typed at the close leaves it out, and the row answers as the
    base's does — the release checkpoint is the authority."""
    from .cycles import cycle_dropped

    return cycle_dropped(inv.root, cycle, typed_version=version)


_CLOSABLE = (_release_row, _dropped_row)


def _live_lock_error(inv) -> str:
    """The remedy message when a live lock entry stands; a stale one is the
    holder's problem no more. Empty when none is live."""
    from .locks import lock_entries, lock_is_stale

    for entry in lock_entries(inv.root):
        if not lock_is_stale(inv.root, entry):
            return _LIVE_REMEDY.format(
                workflow=entry.get("workflow", "?"), subject=entry.get("subject", "?")
            )
    return ""


COMMANDS = (
    Command(
        words=("cycle", "close"),
        summary=_SUMMARY,
        run=_run,
        needs="mounted",
        configure=lambda parser: (
            parser.add_argument("--cycle", default="", help="the cycle to close"),
            parser.add_argument("--version", default="", help="the released version"),
        ),
    ),
)
