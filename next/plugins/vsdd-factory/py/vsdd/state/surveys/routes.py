"""The route's before-rows hook (plan survey-plan.md 3.6; R1 of ORDER.md 1).

Replaces the story survey's ``_request_queued`` guard in
``vsdd.state.route.next_step``: called after the configuration is read and
the hub case handled, before the single-cycle walk. Answers with the rows
the frame build serves — 4, 6, 7, 8, 9, 11 and the stale row — or ``None``
when the project is a story-ready one and the walk below carries on.

The helpers raise the stores' typed errors and never catch (5.1;
WR-survey-plan-19): :func:`before_rows` is the one boundary, and a store it
cannot read answers a human line naming the file, never a default row.
"""

from __future__ import annotations

from ..store import StoreError, root_of

__all__: list[str] = []


def before_rows(root, config) -> dict | None:
    """The first matching row of 4, 6 to 9, 11 and the stale row, or
    ``None`` for a project the base's walk serves. A store that cannot be
    read answers a human line naming the file (5.1), never a default."""
    root = root_of(root)
    fault = _corrupt_requests(root)
    if fault:
        return _human(f"the request file is corrupt: {fault}")
    try:
        return _walk(root)
    except StoreError as exc:
        return _human(f"the route cannot read the store: {exc}")


def _walk(root) -> dict | None:
    open_cycles = _open_cycles(root)
    if not open_cycles:
        return _no_cycle(root)
    if len(open_cycles) == 1:
        return _one_cycle(root, open_cycles[0])
    return None


def _no_cycle(root) -> dict | None:
    """Rows 4, 6, 7, 8, 9: no cycle is open."""
    queued = _queued_or_none(root)
    if queued and _feature_could_run(root):
        return {"kind": "workflow", "command": "feature",
                "args": {"request": queued}}
    if _ingest_decision_open(root):
        qualified = _ingest_decision_open(root)
        return _human(
            "the ingest finished: its spec decision waits",
            decisions=[qualified.split("@", 1)[0]],
        )
    if not _baseline_of(root) and _source_exists(root) and not _brief_approved(root):
        return _workflow("ingest")
    if _brief_draft(root):
        return _human("continue the brief", command="/vsdd-factory:brief")
    return {"kind": "done", "command": "", "args": {}}


def _one_cycle(root, cycle: dict) -> dict | None:
    """Row 11, then the stale row — the table's order. The walk below serves
    the standard rows when these do not match."""
    request = str(cycle.get("request", "") or "")
    if request and request != "brief":
        # CL-R5, row 11: the change request is in flight while its feature
        # unit is not closed and awaits no decision — the bare `spec` decision
        # included. A closed unit with its decision open is closed still:
        # M1 refuses the survey, and the row cannot send a second survey.
        not_closed = not _feature_closed(root, str(cycle.get("id", "")))
        if not_closed and not _unit_decision_open(root, str(cycle.get("id", "")),
                                                  request):
            return _workflow("feature")
    stale = _stale_spec(root)
    if stale:
        qualified, = stale
        return _human(
            "the approved specification reads stale: the next survey or checkpoint "
            "opens it again with the files changed since the approval",
            decisions=[qualified.split("@", 1)[0]],
        )
    return None


# ----------------------------------------------------------------- helpers ---


def _open_cycles(root) -> list[dict]:
    from ..cycles import cycles_open

    return cycles_open(root)  # typed errors name the file; before_rows speaks


def _human(reason: str, command: str = "", decisions=None) -> dict:
    args = {"reason": reason}
    if decisions:
        args["decisions"] = list(decisions)
    return {"kind": "human", "command": command, "args": args}


def _workflow(command: str) -> dict:
    return {"kind": "workflow", "command": command, "args": {}}


def _queued_or_none(root) -> str:
    from ..requests import requests_queued

    queued = requests_queued(root)
    return str(queued[0].get("id", "")) if queued else ""


def _corrupt_requests(root) -> str:
    """The corrupt request's line, or ``""`` when the store reads."""
    from ..requests import requests_list

    try:
        requests_list(root)
    except StoreError as exc:
        return str(exc)
    return ""


def _feature_could_run(root) -> bool:
    """The route never names a command the survey would refuse: the
    feature frame's own precondition, the baseline (routes.toml header)."""
    from ..preconditions import ROWS

    fn = ROWS.get("baseline_exists")
    if fn is None:
        return False
    met, _detail = fn(root, "", "")
    return bool(met)


def _baseline_of(root) -> str:
    from .feature import baseline_of

    return baseline_of(root)


def _source_exists(root) -> bool:
    """Any tracked file outside the state: ``git ls-files`` answers, so a
    git fault is no "no source" answer and rises to the boundary (5.1)."""
    import subprocess

    done = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=str(root), check=True, capture_output=True, timeout=30,
    )
    names = [name for name in done.stdout.decode("utf-8", "replace").split("\0") if name]
    return any(not name.startswith(".factory/") for name in names)


def _brief_approved(root) -> bool:
    return _brief_status(root) == "approved"


def _brief_draft(root) -> bool:
    """D13: the brief is a draft when no ``decisions/brief.json`` of any
    cycle holds its digest."""
    from .brief import BRIEF_REL

    path = root / BRIEF_REL
    if not path.is_file():
        return False
    digest = _digest_of(root, path)
    if not digest:
        return False
    for _cycle, record in _brief_records(root):
        if str(record.get("digest", "")) == digest:
            return False
    return True


def _digest_of(root, path):
    from ..digests import digest

    rel = path.relative_to(root)
    return digest([str(rel)], root=root)


def _brief_records(root):
    from ..decisions import decisions_list

    return decisions_list(root, kind="brief")


def _brief_status(root) -> str:
    from ..decisions import decision_status

    records = _brief_records(root)
    if not records:
        return ""
    records.sort(key=lambda pair: str(pair[1].get("opened", "")))
    qualified, _record = records[-1]
    return decision_status(root, qualified)


def _ingest_decision_open(root):
    """Row 6: an ingest has finished and its standing ``spec`` decision is
    open; the qualified id when it is."""
    from ..decisions import decision_status, decisions_list

    pairs = decisions_list(root, kind="spec")
    pairs.sort(key=lambda pair: str(pair[1].get("opened", "")))
    for qualified, _record in pairs:
        if not qualified.endswith("@_standing"):
            continue
        if decision_status(root, qualified) == "open":
            return qualified
    return ""


def _stale_spec(root):
    """The stale row: the latest ``spec`` decision approved and stale."""
    from ..decisions import decision_status, decisions_list

    pairs = decisions_list(root, kind="spec")
    if not pairs:
        return None
    pairs.sort(key=lambda pair: str(pair[1].get("opened", "")))
    qualified, record = pairs[-1]
    if record.get("status") != "approved":
        return None
    if decision_status(root, qualified) == "stale":
        return (qualified,)
    return None


def _feature_closed(root, cycle: str) -> bool:
    """Whether the cycle's ``feature`` closure is stored ``closed`` (CL-R5:
    a unit can be closed while its decision is open)."""
    from ..cycles import closure_read

    closure = closure_read(root, cycle, "feature", "") or {}
    return bool(closure) and str(closure.get("state", "")) == "closed"


def _unit_decision_open(root, cycle: str, unit: str) -> bool:
    """A decision awaits the unit when its subject is the unit, or when the
    unit's own bare decision — the ``spec`` close decision, the workflow's
    own — is open (CL-R5 as the row words it: it awaits no decision)."""
    from ..decisions import decision_status, decisions_list

    for qualified, _record in decisions_list(root, cycle=cycle):
        bare = qualified.split("@", 1)[0]
        subject = bare.split(".", 1)[1] if "." in bare else ""
        if subject != unit and bare != "spec":
            continue
        if decision_status(root, qualified) == "open":
            return True
    return False
