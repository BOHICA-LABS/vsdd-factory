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


def second_cycle(root, cycles: list) -> tuple[dict, str] | None:
    """Row 5 (plan widen/wave-3/survey-build.md 3.6): with a hotfix beside
    another open cycle the rows run for the hotfix first, and every
    workflow answer goes back with its id in ``args.cycle``. One cycle is
    served as it stands, no cycle arg attached; two cycles of one class are
    none of the built rows."""
    if len(cycles) == 1:
        return cycles[0], ""
    hotfix = [record for record in cycles if record.get("kind", "") == "hotfix"]
    if len(cycles) == 2 and len(hotfix) == 1:
        return hotfix[0], str(hotfix[0].get("id", ""))
    return None


def tail_rows(root, cycle: dict, cycle_arg: str = "") -> dict | None:
    """Rows 17 to 19, in the table's order: ``verify_ready`` answers
    ``verify``; an approved release decision answers ``release``; only open
    decisions remain answers ``human`` with their ids — for a cycle the walk
    reached the planning of, a plan closure read, or a cycle of a no-plan
    route or kind. The last row answers before the specification's approval
    too (ORCH-107: the table's "A cycle is open: only open decisions
    remain"): a product or feature cycle on the standard route — the route
    unset reads as standard here, the walk's branch sends it to the tail —
    whose specification is not yet approved answers ``human`` with the ids
    of its own open decisions — the brief, the spec — and with none open
    ends at the walk's guard as before. A cycle of a fast route or of kind
    maintenance or hotfix owes no specification: its rows answer in the
    table's order, whatever decision is open (fix-route-waits-C1-1).
    ``None`` for a state no built row matches — the loud guard answers."""
    cycle_id = str(cycle.get("id", ""))
    # Rows 17 to 19 sit behind row 13's entry condition: a product or
    # feature cycle on the standard route — and the route unset, which the
    # walk's branch sends here — reaches them only with the specification
    # approved. A cycle before it answers at the last row instead — the
    # table's "A cycle is open: only open decisions remain" (ORCH-107), the
    # open decisions of its own listed so the driver pauses at the first —
    # and the guard answers when none is open, as at the base. A fast
    # route's cycle and a maintenance or hotfix one are not held behind the
    # approval: the gate reads the kind and the route together.
    if (str(cycle.get("kind", "")) in ("product", "feature")
            and str(cycle.get("route", "standard")) in ("standard", "")):
        from ..decisions import decision_status, decisions_list, spec_approved

        approved, _detail = spec_approved(root)
        if not approved:
            waiting = [
                qualified.split("@", 1)[0]
                for qualified, _record in decisions_list(root, cycle=cycle_id)
                if decision_status(root, qualified) == "open"
            ]
            if waiting:
                answer = _human("the decisions: " + ", ".join(waiting))
                answer["args"]["decisions"] = waiting  # D10: the ids are listed
                return answer
            return None
    from ..preconditions import ROWS

    verify = ROWS.get("verify_ready")
    if verify is not None:
        met, _detail = verify(root, cycle_id, "")
        if met:
            return _workflow("verify", cycle_arg)
    # A ``merge`` decision that names no story — the release frame's
    # ``merge.back@<c>``, the maintain run's ``merge.maintain`` (ORCH-43,
    # wave-4 ORDER.md 9.3) — is an open decision of this cycle: the row
    # "only open decisions remain" is tried before the row "`release@<c>` is
    # approved", which would name the release workflow while it is open.
    from ..decisions import decision_status, decisions_list
    from ..story_unit import merge_story

    waiting_merge: list[str] = []
    for qualified, _record in decisions_list(root, cycle=cycle_id, kind="merge"):
        bare = qualified.split("@", 1)[0]
        if merge_story(bare):
            continue  # a story's own merge decision: rows 15 and 16's business
        if decision_status(root, qualified) == "open":
            waiting_merge.append(bare)
    if waiting_merge:
        answer = _human("the decisions: " + ", ".join(waiting_merge))
        answer["args"]["decisions"] = waiting_merge  # D10: the ids are listed
        return answer

    if _release_status(root, cycle_id) == "approved":
        return _workflow("release", cycle_arg)
    from ..cycles import closure_read

    plan = closure_read(root, cycle_id, "plan", "") or {}
    planned = str(plan.get("state", "")) == "closed"
    unplanned = (str(cycle.get("kind", "")) in ("maintenance", "hotfix")
                 or str(cycle.get("route", "standard")) in ("trivial", "bugfix",
                                                            "hotfix"))
    if planned or unplanned:
        waiting = []
        for qualified, _record in decisions_list(root, cycle=cycle_id):
            if decision_status(root, qualified) == "open":
                waiting.append(qualified.split("@", 1)[0])
        if waiting:
            answer = _human("the decisions: " + ", ".join(waiting))
            answer["args"]["decisions"] = waiting  # D10: the ids are listed
            return answer
    return None


def _release_status(root, cycle_id: str) -> str:
    from ..decisions import decision_status
    from ..store import StoreRefused

    try:
        return decision_status(root, f"release@{cycle_id}")
    except StoreRefused:
        return ""  # no release decision: row 18 does not hold
    # a corrupt record rises: the route names it in its human line (5.1)


def _walk(root) -> dict | None:
    open_cycles = _open_cycles(root)
    if not open_cycles:
        return _no_cycle(root)
    if len(open_cycles) == 1:
        return _one_cycle(root, open_cycles[0])
    return None


def _no_cycle(root) -> dict | None:
    """Rows 4, 6, 7, 8, 9: no cycle is open — after ORCH-43's standing
    decision: an open story-less merge of the standing cycle (the maintain
    run's ``merge.maintain``) names itself, a route somebody can follow
    while the decision waits (wave-4 ORDER.md 9.3)."""
    from ..cycles import STANDING
    from .steps import open_story_less_merges

    waiting = open_story_less_merges(root, STANDING)
    if waiting:
        ids = [str(row.get("id", "")) for row in waiting]
        answer = _human("the decisions: " + ", ".join(ids))
        answer["args"]["decisions"] = ids  # D10: the ids are listed
        return answer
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
    """Row 11, the two maintenance rows, then the stale row — the table's
    order. The walk below serves the standard rows when these do not
    match."""
    request = str(cycle.get("request", "") or "")
    if request and request != "brief":
        if str(cycle.get("kind", "")) == "maintenance":
            # ORCH-303: a maintenance cycle's request is written by code
            # from the sweep findings — no change request is in flight — so
            # row 11's `feature` is not for it, and the rows after it
            # answer. A story admitted and neither delivered nor descoped
            # gives `maintain` (the next run takes the stopped story up);
            # every admitted story delivered or descoped gives `verify`,
            # with the row's own guards (a release decision approved, or
            # verify already converged, answers behind it).
            stories = _maintenance_admitted(root, str(cycle.get("id", "")))
            if stories:
                if any(state == "" for _name, state in stories):
                    return _workflow("maintain")
                from ..preconditions import ROWS

                verify = ROWS.get("verify_ready")
                if verify is not None:
                    met, _detail = verify(root, str(cycle.get("id", "")), "")
                    if met:
                        return _workflow("verify")
            elif _maintenance_descoped(root, str(cycle.get("id", ""))):
                # ORCH-648, ruled way (B), and ORCH-853: a cycle whose every
                # admitted story is descoped is no row's — the route never
                # closes a cycle by itself with nothing delivered. The close
                # takes such a cycle now (the maintenance clause of
                # cycles.cycle_dropped), so the stop names it where the cycle
                # rule says the close takes the cycle — the branch asks the
                # rule, never a second reading of the closures that could
                # answer otherwise than the close does. Where the rule does
                # not hold — this helper counts the story closures that
                # carry a subject and reads no merged sha, the clause reads
                # every closure and the merged ones — the base's sentence
                # stands: the next maintain run on schedule opens a new
                # batch in it.
                from ..cycles import cycle_dropped

                if cycle_dropped(root, str(cycle.get("id", ""))):
                    return _human(
                        "every fix of the cycle was descoped: nothing is delivered "
                        f"to verify; close the cycle with vsdd cycle close --cycle "
                        f"{cycle.get('id', '')}, or start the next maintain run "
                        "(/vsdd-factory:maintain)",
                    )
                return _human(
                    "every fix of the cycle was descoped: nothing is delivered "
                    "to verify, and no command closes the cycle; the next "
                    "maintain run on schedule opens a new batch in it",
                )
        else:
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


def _maintenance_admitted(root, cycle: str) -> list[tuple[str, str]]:
    """The maintenance cycle's admitted stories as ``(name, state)`` pairs,
    ``state`` ``delivered`` or ``""`` — the story closure's own words, read
    from the one store (ORCH-303). A descoped closure is not admitted, the
    same word :func:`preconditions._admitted_units_of` reads (ORCH-648: the
    two readers of ``admitted`` say the same thing)."""
    from ..cycles import closures_list

    rows: list[tuple[str, str]] = []
    for record in closures_list(root, cycle):
        if str(record.get("workflow", "")) != "story":
            continue
        subject = str(record.get("subject", ""))
        if not subject or record.get("descoped"):
            continue
        if (record.get("delivery") or {}).get("merged_sha"):
            state = "delivered"
        else:
            state = ""
        rows.append((subject, state))
    return rows


def _maintenance_descoped(root, cycle: str) -> bool:
    """Whether the cycle holds story closures and every one of them is
    descoped — a maintenance cycle whose every admitted story is descoped
    (ORCH-648)."""
    from ..cycles import closures_list

    stories = [record for record in closures_list(root, cycle)
               if str(record.get("workflow", "")) == "story"
               and str(record.get("subject", ""))]
    return bool(stories) and all(record.get("descoped") for record in stories)


def _open_cycles(root) -> list[dict]:
    from ..cycles import cycles_open

    return cycles_open(root)  # typed errors name the file; before_rows speaks


def _human(reason: str, command: str = "", decisions=None) -> dict:
    args = {"reason": reason}
    if decisions:
        args["decisions"] = list(decisions)
    return {"kind": "human", "command": command, "args": args}


def _workflow(command: str, cycle_arg: str = "") -> dict:
    args = {"cycle": cycle_arg} if cycle_arg else {}
    return {"kind": "workflow", "command": command, "args": args}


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
    git fault is no "no source" answer and rises to the boundary (5.1).
    The child's environment is :func:`state.gitrun._environment`'s, so the
    caller's ``GIT_DIR`` moves no answer (ORCH-1415, ruling (P4))."""
    import subprocess

    from ..gitrun import _environment

    done = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=str(root), check=True, capture_output=True, timeout=30, env=_environment(),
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
    from ..decisions import decision_status, order_key

    records = _brief_records(root)
    if not records:
        return ""
    records.sort(key=order_key(records))
    qualified, _record = records[-1]
    return decision_status(root, qualified)


def _ingest_decision_open(root):
    """Row 6: an ingest has finished and its standing ``spec`` decision is
    open; the qualified id when it is."""
    from ..decisions import decision_status, decisions_list, order_key

    pairs = decisions_list(root, kind="spec")
    pairs.sort(key=order_key(pairs))
    for qualified, _record in pairs:
        if not qualified.endswith("@_standing"):
            continue
        if decision_status(root, qualified) == "open":
            return qualified
    return ""


def _stale_spec(root):
    """The stale row: the latest ``spec`` decision approved and stale."""
    from ..decisions import decision_status, decisions_list, order_key

    pairs = decisions_list(root, kind="spec")
    if not pairs:
        return None
    pairs.sort(key=order_key(pairs))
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
