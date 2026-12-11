"""The ``feature`` frame (plan survey-plan.md 3.1; decisions D4, D6, D8;
promises P2, P3; findings P3REQ-01, P3REQ-08, P3OPS-24, CL-R5)."""

from __future__ import annotations

import sys
from pathlib import Path

__all__: list[str] = []

from . import Frame  # noqa: E402

#: The one home of both (promise P3): ``delta-data``'s enums follow.
INTENTS = ("feature", "enhancement", "bug-fix", "deprecation", "port")
SEVERITIES = ("critical", "high", "medium", "low")

FRAME = Frame(
    workflow="feature",
    lock=True,
    options=("subject", "request", "guidance", "question", "amend", "intent", "severity"),
    preconditions=("baseline_exists",),
    gates=(("checks", "spec"),),
    decision="spec",
    module=sys.modules[__name__],
)

#: The sections the close's packet holds (ORCH-112), each with the line it
#: prints when the close fills nothing for it: the run's feasibility issues
#: and recommendations, the cycle's stored change analysis (P3SEAM-01), and
#: the review verdict.
PACKET_SECTIONS = (
    ("issues", "the run raised no feasibility issue"),
    ("recommended", "the run gave no recommendation"),
    ("delta", "no change analysis is stored in the cycle's feature closure: "
              "a trivial or bug-fix route closes with no spec decision"),
    ("review", "no open finding stands against the feature"),
)


def precondition_rows(ctx) -> tuple[str, ...]:
    """With ``amend`` — or an active amendment request in the open cycle,
    the resumed standard-route run — the cycle and its amendment replace
    the baseline ([[table:preconditions]], the feature row's second
    sentence). A survey of the frame's own open feature cycle asks
    ``cycle_open`` in place of ``baseline_exists``: the baseline was judged
    when the cycle opened and the cycle stored it, so ``spec@_standing``
    reading stale because of the cycle's own evolve is no refusal
    (ORCH-198)."""
    if ctx.texts.get("amend") or _active_amendment(ctx):
        return ("cycle_open", "gap_amended")
    if _own_open_cycle(ctx):
        return ("cycle_open",)
    return ("baseline_exists",)


def _own_open_cycle(ctx) -> bool:
    """The one open cycle is a feature cycle, and the survey's own: the
    request step queues every new request beside an open cycle and stops,
    so a survey that reaches the rows with an open feature cycle is that
    cycle's own — ``survey_request`` has set the cycle's id from the
    cycle's active request."""
    from ..cycles import cycles_open
    from ..store import StoreError

    try:
        open_cycles = cycles_open(ctx.root)
    except StoreError:
        return False
    if len(open_cycles) != 1:
        return False
    record = open_cycles[0]
    if str(record.get("kind", "")) != "feature":
        return False
    mine = str(getattr(ctx, "feature_cycle", "") or "")
    return mine == str(record.get("id", ""))


def _active_amendment(ctx) -> bool:
    from ..cycles import cycles_open
    from ..requests import requests_list
    from ..store import StoreError
    from ..surveys import Stop

    try:
        open_cycles = cycles_open(ctx.root)
    except StoreError:
        return False
    if len(open_cycles) != 1:
        return False
    open_id = str(open_cycles[0].get("id", ""))
    try:
        return any(
            r.get("cycle") == open_id
            for r in requests_list(ctx.root, kind="amendment", status="active")
        )
    except StoreError as exc:
        raise Stop(f"the request file is corrupt: {exc}") from exc


def baseline_of(root) -> str:
    """The tag of the newest closed cycle with a ``version``; else
    ``import``, else ``ingest``: the first with its standing closure
    ``closed``, the standing ``spec`` decision approved and ``BL.read``
    a record; else ``""`` (plan 3.5, promise P4)."""
    for record in _closed_newest(root):
        version = str(record.get("version", "") or "")
        if version:
            return version
    return _standing_baseline(root)


def _closed_newest(root) -> list[dict]:
    """Closed cycles, newest closed first (3.5: ``baseline_of`` returns the
    newest release)."""
    from ..cycles import cycle_read, cycles_dir

    records = []
    directory = cycles_dir(root)
    if not directory.is_dir():
        return records
    for entry in sorted(directory.iterdir()):
        if entry.name.startswith("_") or not entry.is_dir():
            continue
        record = cycle_read(root, entry.name) or {}
        if record.get("closed"):
            records.append(record)
    records.sort(key=lambda record: str(record.get("closed", "")), reverse=True)
    return records


def _standing_baseline(root) -> str:
    """The tag of the standing baseline of a single project: ``import`` then
    ``ingest``, the first with its standing closure ``closed``, the standing
    ``spec`` decision approved and ``BL.read`` a record; else ``""``. At a
    hub the question is the members'
    (:func:`_members_standing`, ORCH-1472): the hub-level closure is never
    read there, a hub never holds one."""
    members = _hub_member_names(root)
    if members:
        return _members_standing(root, members)
    from ..cycles import STANDING, closure_read

    for name in ("import", "ingest"):
        closure = closure_read(root, STANDING, name, "") or {}
        if str(closure.get("state", "")) != "closed":
            continue
        if not _standing_spec_approved(root):
            continue
        if _baseline_record(root, name):
            return name
    return ""


def _members_standing(root, members) -> str:
    """The standing baseline of a hub is the members' (ORCH-1472 (M1)): a
    baseline exists where every member of the hub holds one — the member's
    standing ``ingest`` closure closed with its record (``ingest.<name>``,
    the one meaning the hub already has, :func:`state.hub.baselined`'s), or
    the member's ``import`` closure the same way, what a single project's
    rule accepts in the ingest's place — and the standing ``spec`` decision
    is approved. The answer spells the single project's own word for the
    standing ingest: every reader takes it by truth, the cycle's stored
    baseline by its text."""
    if not _standing_spec_approved(root):
        return ""
    for member in members:
        if not _member_holds(root, member):
            return ""
    return "ingest"


def _member_holds(root, member: str) -> bool:
    """Whether member ``member`` holds its baseline: the single project's
    standing rule, read at the member's subject (ORCH-1472 (M1))."""
    from ..cycles import STANDING, closure_read

    for name in ("import", "ingest"):
        closure = closure_read(root, STANDING, name, member) or {}
        if str(closure.get("state", "")) != "closed":
            continue
        if _baseline_record(root, name, repo=member):
            return True
    return False


def members_without_baseline(root) -> tuple[str, ...]:
    """The hub's members that hold no baseline of their own, in the file
    order of the ``[[repo]]`` entries (ORCH-1472 (M2)): each member's
    standing ``ingest`` closure closed with its record, or its ``import``
    closure the same way. Empty in a single project, and where every member
    holds one. The sentence that names the members to a person reads this —
    the feature precondition's own wording is the remainder of the round
    that holds ``state/preconditions.py``."""
    members = _hub_member_names(root)
    return tuple(member for member in members if not _member_holds(root, member))


def _hub_member_names(root) -> tuple[str, ...]:
    """The ``[[repo]]`` entries' names in file order; empty unless the
    project's layout is the hub's — the same read the walk's hub branch and
    :func:`_hub_layout` make."""
    from ...config import ConfigError, load
    from ...hub import is_hub, names as hub_names

    try:
        config = load(Path(root) / ".factory" / "factory.toml")
    except (ConfigError, OSError):
        return ()
    if not is_hub(config):
        return ()
    return tuple(hub_names(config))


def _standing_spec_approved(root) -> bool:
    from ..decisions import decision_status, decisions_list

    for qualified, _record in decisions_list(root, kind="spec"):
        if not qualified.endswith("@_standing"):
            continue
        if decision_status(root, qualified) == "approved":
            return True
    return False


def _baseline_record(root, name: str, *, repo: str = "") -> bool:
    """``BL.read`` when the baseline package is on the stack. Before it
    lands, the closed standing closure and the approved standing ``spec``
    decision stand in (the wave's declared limit: an import or ingest whose
    measurements are not taken yet is still a baseline of record). A store
    fault of the baseline gate reads rises to the caller (5.1). ``repo``
    reads a member's record at a hub (``ingest.<repo>``, ORCH-1472)."""
    try:
        from ...gates.baseline import read as bl_read
    except ImportError:
        return True
    return bl_read(root, name, repo=repo) is not None


# ----------------------------------------------------------- the request ----


def hotfix_version(version: str) -> str:
    """D3: the hotfix's version is the given release version with its last
    dot-separated part — all digits — raised by one. ``1.2.0`` to
    ``1.2.1``, ``1.2.9`` to ``1.2.10``, ``1.2`` to ``1.3``; the stored
    spelling with the tag's ``v`` reads the same (``v1.2.0`` to
    ``1.2.1``, the id and branch spell no ``v``). A version whose last
    part is not all digits (``1.2.0-rc1``, the empty string) is a
    :class:`ValueError`, which the opening answers with M9."""
    text = str(version or "").strip()
    if text[:1] in ("v", "V"):
        text = text[1:]
    head, _sep, last = text.rpartition(".")
    if not last.isdigit():
        raise ValueError(f"{version!r} does not end in a dot-separated number")
    raised = str(int(last) + 1)
    return f"{head}.{raised}" if head else raised


def _last_release(root) -> tuple[str, str]:
    """The stored version and the release tag of the newest closed cycle
    that has a version (D3): ``(version, tag)``, ``("", "")`` when none
    does. Version and tag are stored apart (WR-survey-upkeep-1): the
    release closure holds both, the closed record only the version, so the
    tag comes from the closure when it survives the close — it does; the
    prune keeps the units — else from ``release.tag_format`` (:func:
    `release_tag_of`, the reading ``gates.baseline._tag_format`` gives)."""
    for record in _closed_newest(root):
        version = str(record.get("version", "") or "")
        if version:
            return version, release_tag_of(root, version,
                                           str(record.get("id", "")))
    return "", ""


def release_tag_of(root, version: str, cycle: str) -> str:
    """The release tag of a released cycle: the release closure's ``tag``
    when the closure carries one, else ``release.tag_format`` with the
    version set in — ``v{version}`` when the key is silent, the one home
    of the reading :func:`gates.baseline._tag_format` shares
    (WR-survey-upkeep-1). An empty version spells no tag."""
    from ..cycles import closure_read

    closure = closure_read(root, cycle, "release", "") or {}
    tag = str(closure.get("tag", "") or "")
    if tag:
        return tag
    if not version:
        return ""
    return _tag_format(root).replace("{version}", str(version))


def _tag_format(root) -> str:
    """``release.tag_format`` from the project's configuration, read by
    :func:`gates.baseline.tag_format` — the one home of the reading, which
    ``take_work`` shares (WR-survey-upkeep-C1-2). The configured default
    when the configuration cannot serve (the key's default, not a retyped
    literal, WR-survey-upkeep-12)."""
    from ...config import SPECS, ConfigError, load
    from ...gates.baseline import tag_format

    try:
        return tag_format(load(Path(root) / ".factory" / "factory.toml"))
    except (ConfigError, OSError):
        default, _kind = SPECS["release"]["tag_format"]
        return str(default)


def _hub_layout(root) -> bool:
    """True when the project's layout is the hub's (WB-hub-deliver-5): the
    same read of the layout key the walk's hub branch makes."""
    from ...config import ConfigError, load

    try:
        config = load(Path(root) / ".factory" / "factory.toml")
        layout = config.data["project"]["layout"]
    except (ConfigError, OSError, KeyError, TypeError):
        return False
    return str(layout) == "hub"


def _hotfix_intent(ctx, ident: str) -> None:
    """The hotfix opening's intent (3.1): the cycle id ``hotfix-<v>`` is
    reserved from the newest released version, the baseline is its tag, and
    the run opens in the hotfix's scope. No released version, or one that
    spells no number: M9, nothing opened, the request stays queued.

    A version whose cycle id stands closed with no version — a hotfix
    cycle descoped out of its release, which releases nothing — is passed
    over and the next is reserved, the branch ``hotfix/<that version>``
    with it (ORCH-747, ruled (A)): ``ids are never reused`` stays whole
    and a critical request against the release still gets its cycle. Any
    other record at the reserved id — an open cycle, one closed with a
    version — is not passed over: the opening meets it at the begin step,
    as before."""
    from ..cycles import cycle_read
    from ..surveys import Stop

    version, tag = _last_release(ctx.root)
    cycle_id = ""
    if version:
        try:
            candidate = hotfix_version(version)
            while candidate:
                record = cycle_read(ctx.root, f"hotfix-{candidate}")
                if not record or not record.get("closed") \
                        or record.get("version"):
                    cycle_id = f"hotfix-{candidate}"
                    break
                candidate = hotfix_version(candidate)
        except ValueError:
            cycle_id = ""
    if not cycle_id:
        raise Stop(
            f"no released version to cut a hotfix from; {ident} is queued: "
            f"/vsdd-factory:feature {ident}",
            fields={"config": _queued_config(ctx, ident)},
        )
    ctx.feature_reserve = cycle_id
    ctx.hotfix_baseline = tag


def survey_request(ctx) -> None:
    """D6: the request is resolved and written once ``project_ready`` and
    the marker hold, before any other check (P3OPS-24: before the lock).
    The cycle itself is not written here — that is 5.2's write 4, after
    the run and the lock (:func:`survey_begin`)."""
    from ..mount import detect
    from ..requests import request_new
    from ..surveys import Stop
    from . import steps as shared

    if detect(ctx.root) != "ready":
        return
    text = ctx.texts.get("request", "") or ctx.texts.get("subject_request", "")
    amend = bool(ctx.texts.get("amend"))
    ctx.feature_cycle = ""
    open_cycles = shared.open_cycles(ctx.root)
    if amend:
        if len(open_cycles) != 1:
            return  # cycle_open and gap_amended rows report it
        ctx.feature_cycle = str(open_cycles[0].get("id", ""))
        # The frame's request names the active amendment request, never the
        # cycle's first one (ORCH-1492's (U1-2)); the tasks of the reopened
        # stages are handed it with the amendment's own sentence the script
        # adds beside it.
        named = _newest_amendment(ctx.root, ctx.feature_cycle)
        if named:
            ctx.request_id = named
        _mark_amendment(ctx)
        return
    chosen = _choose(ctx, text, open_cycles)
    if chosen is None:
        from ...cli.dispatch import Refuse

        raise Refuse(
            "no request to take: give --request-uri, or a queued or active "
            "change request must exist"
        )
    ident, record = chosen
    ctx.request_id = ident
    ctx.feature_title = _title_of(text or ident)
    if open_cycles:
        active = str((record or {}).get("status", ""))
        active_cycle = str((record or {}).get("cycle", ""))
        if active == "active" and active_cycle:
            ctx.feature_cycle = active_cycle
            _mark_amendment(ctx)
            return
        if record is None:  # a new text is written and stays queued (P3OPS-24)
            written = request_new(ctx.root, title=_title_of(text or ident),
                                  body=text or ident)
            ident = str(written.get("id", ""))
            ctx.request_id = ident
        if str(ctx.texts.get("severity", "")) == "critical" and any(
            str(one.get("kind", "")) != "hotfix" for one in open_cycles
        ):
            # M5, built (3.1): a critical request beside an open cycle of
            # another kind opens the hotfix cycle; the writes follow the
            # standing order (5.2), the branch is write 4 of survey_begin.
            # At a hub no hotfix cycle is built (WB-hub-deliver-5, HR-8): the
            # request stays queued and the Stop names the limit, the line the
            # walk and the release command answer for the cycle.
            if _hub_layout(ctx.root):
                _queued(ctx, ident)
                # A guidance beside the queued request is named too (ORCH-636): the
                # same clause the queued Stop carries, one helper for both.
                raise Stop(
                    f"a hotfix cycle at a hub is not built in this release: "
                    f"{ident} is queued: /vsdd-factory:feature {ident}{_guidance_told(ctx)}",
                    fields={"config": _queued_config(ctx, ident)},
                )
            _hotfix_intent(ctx, ident)
            return
        _queued(ctx, ident)
        # A request typed beside a guidance never queues silently (ORCH-636): the
        # refusal names both — the request that was queued, and the guidance that
        # reached no run, with the form that gives the open cycle the direction.
        # ORCH-2307, words alone: in the window the dead-end rule reads
        # (:func:`state.cycles.feature_survey_pending` — the frame's descope
        # settled, no story merged) the sentence names the bare command FIRST,
        # which typed as printed closes the cycle with no release and names the
        # request, and the request's command behind it, which then starts it.
        # Outside the window, and with a story of the cycle merged, the prefix
        # is empty and the answer is the base's byte for byte: the exit status,
        # the queued state and every record are the base's; the sentence alone
        # differs in the window. The read only chooses the sentence: where it
        # cannot be made (a record it reads does not parse), the window reads
        # as not holding — the prefix is empty and the sentence, the exit
        # status and the config field are the base's, and no word of the
        # read's error reaches the person.
        from ..cycles import feature_survey_pending

        try:
            window = feature_survey_pending(
                ctx.root, str(open_cycles[0].get("id", "")))
        except Exception:
            window = ""
        bare_first = (
            "/vsdd-factory:feature; then "
            if window
            else ""
        )
        told = _guidance_told(ctx)
        raise Stop(
            f"queued: {ident} starts when cycle {open_cycles[0].get('id', '')} closes: "
            f"{bare_first}/vsdd-factory:feature {ident}{told}",
            fields={"config": _queued_config(ctx, ident)},
        )
    if record is None:
        record = request_new(
            ctx.root,
            title=_title_of(text or ident),
            body=text or ident,
        )
        ident = str(record.get("id", ""))
        ctx.request_id = ident
        ctx.feature_title = _title_of(text or ident)
    # 5.2's write order, first-mover form: the cycle id is reserved before
    # the run begins, so the run record names its cycle on disk and a
    # takeover after a kill repeats only write 4 (WR-survey-plan-C1-1).
    # Reserving is not writing: an unmet precondition still opens nothing.
    if not open_cycles:
        from ..cycles import cycle_next_id

        ctx.feature_reserve = cycle_next_id(ctx.root, "feature")


def survey_begin(ctx) -> None:
    """5.2's write 4: the cycle opens after ``run_begin`` took the run and
    the lock — after the preconditions and the flush, against 5.2 and
    path E. The id itself was reserved at the request step, so the run
    record names its cycle. A concurrent first survey that took the same
    reserved id answers M2 naming the cycle that won (WR-survey-plan-8)."""
    from ..surveys import Stop
    from ..store import StoreRefused
    from ..claims import TAKE_LOST
    from ..cycles import cycle_open

    if ctx.frame.workflow != "feature" or getattr(ctx, "feature_title", "") == "":
        return
    if getattr(ctx, "feature_cycle", ""):
        _mark_amendment(ctx)
        return
    reserved = str(getattr(ctx, "feature_reserve", "") or "")
    hotfix = reserved.startswith("hotfix-")
    try:
        opened = cycle_open(
            ctx.root,
            kind="hotfix" if hotfix else "feature",
            title=getattr(ctx, "feature_title", ""),
            request=str(getattr(ctx, "request_id", "") or ""),
            id=reserved or None,
            baseline=str(getattr(ctx, "hotfix_baseline", "")) if hotfix
            else baseline_of(ctx.root),
        )
    except StoreRefused as exc:
        # ORCH-2044: the opening's lost claim-take race is this survey's
        # own queueing race (T-PUBLISH's lost take): the take collided
        # with the winner's in flight, so the same queued Stop answers —
        # the reserve is cleared and the winner is named by the reserved
        # id. A take the mount's claim answers held reads M-HELD as on
        # the base, and stops here only when the mark of the lost race
        # is on it.
        lost_take = exc.code == "claim_held" and TAKE_LOST in str(exc)
        if not lost_take and exc.code not in ("cycle_already_open",
                                              "cycle_exists"):
            raise
        ident = str(getattr(ctx, "request_id", "") or "")
        # The race is lost and the reserved cycle never opened for this
        # run: the run record stops naming it, or a later cycle that takes
        # the id inherits a dead run in its run set (WR-survey-plan-C2-4).
        # The clear's own store fault is text, appended to the answer like
        # the fault handler's — never silence
        # (widen-survey-plan-r3-C2-1).
        cleared = clear_reserved_cycle(ctx)
        error = (
            f"queued: {ident} starts when cycle {_race_winner(ctx.root, reserved)} "
            f"closes: /vsdd-factory:feature {ident}"
        )
        if cleared:
            error = f"{error}; the reserve could not be cleared: {cleared}"
        raise Stop(
            error,
            fields={"config": _queued_config(ctx, ident)},
        ) from exc
    ctx.feature_cycle = str(opened.get("id", ""))
    ctx.feature_reserve = ""
    ctx.cycle = ctx.feature_cycle
    if hotfix:
        # Write 4 of the hotfix opening (3.1, 5.2): the target branch
        # ``hotfix/<v>`` is made at the tag's commit. No push is made and no
        # line about the remote is written (D41, answer 3): delivery-governed
        # D7 puts the branch on the remote at the hotfix's first delivery.
        from .. import worktrees

        worktrees.hotfix_branch_made(ctx.root, opened)
    _mark_amendment(ctx)


def clear_reserved_cycle(ctx) -> str:
    """The run's cycle is cleared when the cycle never opened for it — the
    M2 race lost at ``survey_begin``, or a fault before ``cycle_open``
    returned (path H, called by the frame machine's fault handler): a dead
    run must not keep naming a cycle that does not exist, or join the run
    set of a later cycle that takes the id (WR-survey-plan-C2-4).

    Never raises for the store's typed failures: they come back as the
    fault text the frame machine's fault handler appends, like the
    release's — path H keeps the one way out
    (widen-survey-plan-r3-C1-1)."""
    from ..runs import RUN_CAP, run_path, run_read
    from ..store import StoreError, write_record

    if getattr(ctx, "feature_cycle", ""):
        return ""  # the cycle opened: the run names a cycle on disk
    reserved = str(getattr(ctx, "feature_reserve", "") or "")
    if not reserved or ctx.cycle != reserved or not ctx.run_id:
        return ""
    try:
        record = run_read(ctx.root, ctx.run_id)
    except StoreError as exc:
        return f"the run record could not be read: {exc}"
    if record is None or str(record.get("cycle", "")) != reserved:
        return ""
    record["cycle"] = ""
    try:
        write_record(run_path(ctx.root, ctx.run_id), record,
                     cap=RUN_CAP, schema="run-record")
    except StoreError as exc:
        return f"the run record could not be written: {exc}"
    return ""


def _race_winner(root, reserved: str) -> str:
    """The id of the cycle that won the reserved id's race: the reserved id
    itself when a cycle now holds it, else the open feature-class cycle,
    else the one open cycle."""
    from ..cycles import cycles_open

    open_cycles = cycles_open(root)
    for record in open_cycles:
        if str(record.get("id", "")) == reserved:
            return reserved
    for record in open_cycles:
        if str(record.get("kind", "")) == "feature":
            return str(record.get("id", ""))
    return str(open_cycles[0].get("id", "")) if open_cycles else reserved


def _choose(ctx, text: str, open_cycles: list):
    """D6's grammar: the text is a ``CR`` id, or the body of a queued or
    active request (that one), or new; with no text, the cycle's active
    request, else the oldest queued. A body matches a request still in
    flight — queued or active — never one already settled."""
    from ..requests import REQUEST_ID_RE, request_read, requests_list

    open_id = open_cycles[0].get("id", "") if open_cycles else ""
    amending = [
        r for r in requests_list(ctx.root, kind="amendment", status="active")
        if r.get("cycle") == open_id and open_id
    ]
    active = [r for r in requests_list(ctx.root, kind="change", status="active")
              if r.get("cycle") == open_id and open_id]
    if not text and amending:
        return str(amending[0]["id"]), amending[0]
    if not text:
        if active:
            return str(active[0]["id"]), active[0]
        queued = requests_list(ctx.root, kind="change", status="queued")
        if queued:
            return str(queued[0]["id"]), queued[0]
        return None
    stripped = text.strip()
    if REQUEST_ID_RE.fullmatch(stripped):
        record = request_read(ctx.root, stripped)
        if record is not None:
            return stripped, record
    in_flight = requests_list(ctx.root, status="queued")
    in_flight += requests_list(ctx.root, status="active")
    for record in in_flight:
        given = text.encode("utf-8").rstrip(b"\n")
        held = record.get("body", "").encode("utf-8").rstrip(b"\n")
        if held == given:
            return str(record["id"]), record
    return "new", None


def _title_of(text: str) -> str:
    from ..requests import TITLE_CAP

    line = text.strip().splitlines()[0] if text.strip() else "a change request"
    return line[:TITLE_CAP]


def _queued(ctx, ident: str) -> None:
    del ident  # the request file stands as written; queueing is its status
    return


def _guidance_told(ctx) -> str:
    """ORCH-636: a guidance typed beside a request that is queued on an open
    cycle reaches no run. One clause for every Stop of a queued request — the
    queued Stop and the hub hotfix Stop alike — naming the guidance and the
    form that gives the open cycle the direction."""
    if not str(ctx.texts.get("guidance", "") or ""):
        return ""
    return (
        "; the guidance beside it reached no run: run the open cycle with "
        "/vsdd-factory:feature guidance=<words>"
    )


def _queued_config(ctx, ident: str) -> dict:
    from ..survey import holdout, review_rules, tier_override
    from . import steps as shared

    return {
        "tier_override": tier_override(ctx.inv),
        "review_rules": review_rules(ctx.root),
        "holdout": holdout(shared.config_of(ctx.root)),
        "notes": [],
        "revise": {},
        "guidance": ctx.texts.get("guidance", ""),
        "frame": {"queued": ident},
    }


def _amendments_active(root, cycle_id: str) -> list:
    """The cycle's active amendment requests, through the one typed query
    (WR-survey-story-C1-4 part 2), empty when no cycle is named."""
    from ..requests import amendments_active

    return amendments_active(root, cycle_id) if cycle_id else []


def _newest_amendment(root, cycle_id: str) -> str:
    """The id of the cycle's newest active amendment request — the one
    whose receipt the amendment's point is read from (ORCH-1492's (U1-2));
    ``""`` when none stands. Equal stamps take the later number: the list
    is number-ordered (WR-survey-story-C1-4)."""
    newest, ident = "", ""
    for record in _amendments_active(root, cycle_id):
        received = str(record.get("received", "") or "")
        if received >= newest:
            newest, ident = received, str(record.get("id", ""))
    return ident


def _amendment_holds(root, cycle_id: str) -> bool:
    """Whether an active amendment request of the cycle still reopens the
    frame: D10's comparison, the one ``plan.checkpoint_closure`` marks the
    request done by (co-final-product-285-C1-2). A request whose receipt is
    before the cycle's own ``spec`` approval's settled stamp waits for the
    plan checkpoint to mark it done, and holds no run — the approval is
    what reopened the specification set, and the set is locked again from
    it. With no approval standing every active request holds."""
    from ..cycles import cycle_dir
    from ..store import StoreRefused
    from .plan import own_spec_settled

    settled = ""
    if cycle_id and (cycle_dir(root, cycle_id) / "decisions" / "spec.json").is_file():
        try:
            settled = own_spec_settled(root, cycle_id)
        except StoreRefused:
            settled = ""  # no readable approval of its own: every one holds
    return any(str(record.get("received", "") or "") >= settled
               for record in _amendments_active(root, cycle_id))


def amendment_leave(project, record: dict) -> bool:
    """The leave a live run whose record holds the amendment's mark holds on
    the approved specification set (ORCH-1492, ruled r3 (R8)). Where the
    run's cycle's own ``spec`` decision does not read approved — the base's
    mark, a run taken over before any approval — the leave stands; where
    the approval stands, it stands while an active amendment request of the
    cycle holds (:func:`_amendment_holds`): a request set ``done`` or
    ``dropped`` while its run lives ends the leave at once, and the set's
    lock answers as on the base. A cycle whose approval stands but whose
    request store holds no amendment request at all — no ``amend``
    settlement ever wrote one — is no cycle of an active amendment: the run
    carries the base's mark beside it and keeps the base's leave ((N7): no
    cell of a cycle with no active amendment request moves)."""
    from ..cycles import own_spec_status
    from ..requests import requests_list

    cycle_id = str(record.get("cycle", "") or "")
    if own_spec_status(project, cycle_id) != "approved":
        return True
    if _amendment_holds(project, cycle_id):
        return True
    return not requests_list(project, cycle=cycle_id, kind="amendment")


def _mark_amendment(ctx) -> None:
    """P3REQ-08: the survey marks the run as holding the amendment when the
    cycle's route is ``standard`` and the cycle has no approved ``spec``
    decision of its own — and also where an active amendment request stands
    in the cycle (ORCH-1492's (U1-3)): a settled ``spec-gap`` ``amend``
    reopens that approval, and the run record's amendment is what the
    specification lock reads while the run holds it. The reopened approval
    is held only while the request is newer than the approval's settled
    stamp (co-final-product-285-C1-2): after the amended specification's
    approval the request waits for the plan checkpoint, and marks no
    run."""
    from ..cycles import cycle_read, own_spec_status

    cycle_id = getattr(ctx, "feature_cycle", "") or ctx.cycle
    cycle = cycle_read(ctx.root, cycle_id) or {}
    if str(cycle.get("route", "standard")) != "standard":
        return
    if own_spec_status(ctx.root, cycle_id) == "approved" \
            and not _amendment_holds(ctx.root, cycle_id):
        return
    ctx.amendment_mark = True


def scope(ctx) -> str:
    from .plan import plan_scope

    return plan_scope(ctx.root, ctx.cycle)


def frame_config(ctx) -> dict:
    """The feature frame's ``config.frame`` keys (3.1). With an active
    amendment request in the cycle the request key names the newest one —
    the cycle's first request is not the amendment's (ORCH-1492's (U1-2)) —
    and the amendment key reads true although the cycle's own ``spec``
    decision reads approved: that approval is what the amendment reopens."""
    from ..cycles import cycle_read, own_spec_status

    cycle = cycle_read(ctx.root, ctx.cycle) or {}
    amend = bool(ctx.texts.get("amend"))
    route = str(cycle.get("route", "") or "")
    waiting = _amendment_holds(ctx.root, str(cycle.get("id", "") or ""))
    return {
        "request": str(getattr(ctx, "request_id", "") or cycle.get("request", "")),
        "queued": False,
        "route": route,
        "amendment": bool(
            amend
            or (
                route == "standard"
                and (
                    own_spec_status(ctx.root, ctx.cycle) != "approved"
                    or waiting
                )
            )
        ),
        "intent": ctx.texts.get("intent", ""),
        "severity": ctx.texts.get("severity", ""),
        "baseline": _frame_baseline(ctx, cycle),
        "brief": _frame_brief(ctx),
    }


def _frame_brief(ctx) -> str:
    """Whether a brief stands (ORCH-236, clause 1): the artifact kind
    ``brief``'s path, project-relative, when the file stands on disk, and
    ``""`` when it does not. Read from the registry and the disk — never
    from the baseline's word: a released brownfield project has a version
    as its baseline and still no brief."""
    from ..artifacts import registry

    rel = registry().kinds["brief"].raw_glob.split(",", 1)[0].strip()
    return rel if (Path(ctx.root) / rel).is_file() else ""


def _frame_baseline(ctx, cycle: dict) -> str:
    """The baseline the survey measures against: the cycle's stored one
    when the survey's cycle is open — what the cycle's delta runs compare
    against — else the standing reading (ORCH-198)."""
    return cycle_baseline(ctx.root, cycle)


def cycle_baseline(root, cycle: dict) -> str:
    """The one reading of a cycle's baseline (ORCH-483): the cycle's stored
    one when the record holds it, else the standing reading
    (:func:`baseline_of`). The feature frame's rows and the toolchain's
    scoping share it — never a second spelling."""
    stored = str(cycle.get("baseline", "") or "")
    return stored if stored else baseline_of(root)


#: The sentence the checkpoint of an amendment run that entered no stage
#: answers with (ORCH-1492's (U1-4)): no ``spec`` decision opens over a
#: specification no stage of the amendment entered, and no request is
#: marked done by one.
NOTHING_OWED = ("the amendment owed nothing: no stage was entered in this "
                "run, so no spec decision is opened")

#: The sentence the checkpoint of an amendment run that played every owed
#: stage but the review answers with (ORCH-1637, ruled r3 (R2); the point
#: brought level, ruled r4 (W1)): the review of an amendment is one that a
#: run since the later of the request's receipt and the newest settled
#: revise, hold or direct of a decision of the cycle's feature frame
#: entered.
AMEND_REVIEW_OWED = ("the amendment's review is owed: no run begun at or "
                     "after the later of the request's receipt and the "
                     "newest settled revise, hold or direct of a decision "
                     "of the cycle's feature frame entered it")


def close_rule(ctx) -> bool:
    """D8: a standard or ``--amend`` feature closes like ``spec``; a fast
    route when every story closure of the cycle is merged, one at least.
    An amendment run — an active amendment request stands in the cycle —
    that entered no stage closes nothing: the answer carries
    :data:`NOTHING_OWED` (ORCH-1492's (U1-4)). The review such a run closes
    by is one a run since the later of the request's receipt and the
    newest settled revise, hold or direct of a decision of the cycle's
    feature frame entered (ORCH-1637, ruled r3 (R2)): where none stands,
    the answer carries :data:`AMEND_REVIEW_OWED` and nothing closes."""
    cycle = _cycle(ctx)
    route = str(cycle.get("route", "standard") or "standard")
    if route in ("trivial", "bugfix", "hotfix"):
        return _fast_close(ctx)
    if _amendments_active(ctx.root, ctx.cycle) and not _entered_stages(ctx):
        ctx.errors.append(NOTHING_OWED)
        return False
    if _amendments_active(ctx.root, ctx.cycle) and not _review_entered(ctx):
        ctx.errors.append(AMEND_REVIEW_OWED)
        return False
    done = set(ctx.measured.get("done", []))
    if "review" not in done:
        return False
    for stage, _gate in ctx.frame.gates:
        if stage not in done:
            return False
    return True


def _entered_stages(ctx) -> bool:
    """Whether the amendment's stages were entered: a final done record of
    a stage in :data:`done.AMENDMENT_STAGES` stands in this run, or in any
    run of the cycle's feature frame begun at or after the amendment's
    receipt — ``runs_list`` filtered by cycle and start, the walk
    ``done.stages`` makes (co-final-product-285-C1-1). A kill of an
    amendment run that entered the stages leaves every later run nothing to
    enter, and the owed stages count as entered all the same."""
    from ..runs import runs_list
    from ..steps import steps_list
    from .done import AMENDMENT_STAGES, amendment_point, final_stages

    if AMENDMENT_STAGES.intersection(final_stages(ctx.root, ctx.run_id, steps_list)):
        return True
    point = amendment_point(ctx.root, ctx.cycle)
    if not point:
        return False
    for record in runs_list(ctx.root, workflow=ctx.frame.workflow,
                            subject=ctx.subject):
        if str(record.get("cycle", "")) != ctx.cycle:
            continue
        if str(record.get("start", "")) < point:
            continue
        entered = final_stages(ctx.root, str(record.get("id", "")), steps_list)
        if AMENDMENT_STAGES.intersection(entered):
            return True
    return False


def _review_entered(ctx) -> bool:
    """Whether the review of the amendment was entered: a final done record
    of the review loop stands in a run of the cycle's feature frame begun
    at or after the later of the newest active request's receipt and the
    newest settled revise, hold or direct of a decision of the cycle's
    feature frame (ORCH-1637, ruled r3 (R2); r4 (W1)) — the walk
    :func:`_entered_stages` makes, asked for the one stage, this run walked
    with the rest, its own start under the same filter. The record is the
    review loop's own (:func:`_review_loop_entered`): the script's review
    loop records ``review-<part>-l<loop>-p<pass>`` and never the bare
    stage, which only the verdict overlay counts."""
    from ..runs import run_read, runs_list
    from ..steps import steps_list
    from .done import amendment_point, revise_point

    point = amendment_point(ctx.root, ctx.cycle)
    if not point:
        return False
    # Ruled r4 (W1): the review counts from the later of the request's
    # receipt and the newest settled revise, hold or direct of a decision
    # of the cycle's feature frame, read through the readers done.stages
    # itself uses — a person's ``spec`` revise of the amended set re-owes
    # the review in the one predicate the close rule, the answer row and
    # the checkpoint row ask.
    stamp = revise_point(ctx.root, ctx.cycle,
                         ctx.subject or ctx.frame.workflow,
                         ctx.frame.workflow, ctx.frame.decision)
    if stamp > point:
        point = stamp
    records: dict[str, dict] = {}
    for record in runs_list(ctx.root, workflow=ctx.frame.workflow,
                            subject=ctx.subject):
        if str(record.get("cycle", "")) != ctx.cycle:
            continue
        records[str(record.get("id", ""))] = record
    mine = run_read(ctx.root, ctx.run_id)
    if mine is not None:
        records[str(mine.get("id", ""))] = mine
    for run_id, record in records.items():
        if str(record.get("start", "")) < point:
            continue
        if _review_loop_entered(ctx.root, run_id, steps_list):
            return True
    return False


def _review_loop_entered(root, run_id: str, steps_list) -> bool:
    """Whether the run holds a final done record of the review loop: a
    record whose step method is among the review methods the verdict counts
    for the feature's perimeter — read from the verdicts' perimeter row,
    never retyped — or whose stage is the stand-in name ``review``
    (co-final-product-285-r3-C1-1; ORCH-1637, ruled r3 (R2))."""
    from ..steps import cut_retry, final_records
    from ..verdicts import PERIMETERS, WORKFLOW_PERIMETER

    methods = frozenset(PERIMETERS[WORKFLOW_PERIMETER["feature"]].methods)
    for name, record in final_records(root, run_id):
        if record.get("status", "") != "done":
            continue
        if cut_retry(name) == "review":
            return True
        if str((record.get("step") or {}).get("method", "") or "") in methods:
            return True
    return False


def _cycle(ctx) -> dict:
    from . import steps as shared

    return shared.cycle_record(ctx)


def _fast_close(ctx) -> bool:
    """D8: every story of the cycle that is not descoped is merged, one at
    least (ORCH-504: a story the frame's rejected ``blocked.feature``
    descoped is settled — the cycle goes on to its release with what was
    merged, and a cycle whose every story is descoped closes without one,
    through :func:`cycles.cycle_dropped`)."""
    from ..cycles import closure_read, closures_list

    total = 0
    merged = 0
    for record in closures_list(ctx.root, ctx.cycle):
        if record.get("workflow") != "story":
            continue
        closure = closure_read(ctx.root, ctx.cycle, "story", str(record.get("subject", ""))) or {}
        if closure.get("descoped"):
            continue  # ORCH-504: a descoped story is settled, not owed
        total += 1
        if (closure.get("delivery") or {}).get("merged_sha"):
            merged += 1
    return total >= 1 and merged == total


def close_detail(ctx) -> dict:
    """The close decision's packet: the shared detail — the digest and
    files of the specification set, the accepted ADR ids, the run's
    feasibility issues and recommendations — with the tool's own verdict of
    the frame's two review loops set from :func:`packet.close_review`, as
    the specification's close sets its own (ORCH-755): a review stopped at
    its cap names the cap and the count in the summary, and each open
    finding in the review section, a walled one as its walled key and
    severity."""
    from . import steps as shared
    from .packet import close_review

    summary, review = close_review(ctx, "the specification")
    detail = shared._close_detail(ctx)
    detail["summary"] = summary
    detail["review"] = review
    return detail


def checkpoint_closure(ctx) -> None:
    """The feature unit's closure stores the tool's verdict of its review,
    after the built-in closure write, as the specification's does
    (ORCH-755): a counted pass stands — a standard route's own loop, read
    at the subject its records carry — or the closure keeps what it has.
    A fast route returns before the store (D8): it runs no review, and the
    verdict's read spans every run with no cycle scope, so a hotfix that
    closed beside an open standard cycle would find that cycle's counted
    pass and two unit closures, and answer ``ambiguous_unit`` instead of
    closing (fix-feature-close-packet-C1-1)."""
    from .packet import store_review_verdict

    if not decision_kind(ctx):
        return
    store_review_verdict(ctx)


def decision_kind(ctx) -> str:
    """A fast route closes with no decision (D8)."""
    cycle = _cycle(ctx)
    if str(cycle.get("route", "standard") or "standard") in ("trivial", "bugfix", "hotfix"):
        return ""
    return "spec"


def units(ctx) -> list:
    """A fast route: the cycle's story units, admitted to the run (3.1).
    The cycle's story closures are the units; each is admitted to this
    run — idempotent — and built. A failed admission stops the survey
    naming the story, as the story survey treats one: exit 1, the lock
    released (WR-survey-plan-C2-3). A corrupt store read rises (5.1:
    path H). A standard route lists none: its stories ride the
    checkpoint, not the survey.

    The frame's ``blocked.feature`` stored ``rejected`` — the person's
    ``descope`` (ORCH-504) — takes the undelivered stories out instead
    (:func:`_descope_out`), and a fast-route cycle with nothing delivered
    closes with no release; a route never written ends the same way, one
    step earlier (no story can exist and nothing is merged)."""
    from ..admission import AdmissionError, admit
    from ..cycles import closures_list, cycle_read
    from ..story_unit import build
    from ..surveys import Stop
    from ..worktrees import WorktreeError

    cycle = cycle_read(ctx.root, ctx.cycle) or {}
    raw_route = str(cycle.get("route", "") or "")
    route = raw_route or "standard"
    if raw_route == "":
        # A route never written — the delta step itself blocked, `vsdd
        # feature route` never ran (ORCH-504's (d2)): the same dead end one
        # step earlier, and the same words end it.
        rejected = _rejected_frame_decision(ctx)
        if rejected is not None:
            return _descope_out(ctx, rejected)
        return []
    if route not in ("trivial", "bugfix", "hotfix"):
        return []
    rejected = _rejected_frame_decision(ctx)
    if rejected is not None:
        return _descope_out(ctx, rejected)
    out = []
    for record in closures_list(ctx.root, ctx.cycle):
        if record.get("workflow") != "story":
            continue
        story = str(record.get("subject", ""))
        try:
            admit(ctx.root, cycle=ctx.cycle, story=story, run=ctx.run_id,
                  admitted_by=ctx.run_id)
        except (AdmissionError, WorktreeError) as exc:
            raise Stop(
                f"story {story} could not be admitted to the run: {exc}"
            ) from exc
        out.append(build(ctx.root, ctx.cycle, story, note_unrecorded=ctx.run_id))
    return out


def _rejected_frame_decision(ctx) -> dict | None:
    """The frame's own decision of this cycle when its
    status is stored ``rejected`` — the person's ``descope`` (ORCH-504;
    since ORCH-944 the frame's ``spec-gap.<workflow>`` beside the
    ``blocked.<workflow>`` one) — else ``None``. The one question's one
    home is :func:`state.cycles.frame_rejected_decision`, the seat here
    asking it with the frame's workflow. The stored status, read as the
    close reads the release's (D6: the record through the reader's door,
    never the computed status): the same refusal of an id that names no
    decision reads as no rejected decision here."""
    from ..cycles import frame_rejected_decision

    return frame_rejected_decision(ctx.root, ctx.cycle, ctx.frame.workflow)


def _descope_out(ctx, decision: dict) -> list:
    """The rejected decision's work (ORCH-504): every story closure of the
    cycle that is neither merged nor descoped is taken out by the story's
    own rule (:func:`surveys.units.descope`), the frame's decision as the
    one that descoped it — the qualified id is passed, so the closure's
    ``descoped`` names the decision that really descoped
    (``blocked.feature@<cycle>``, or at the frame's own gap on a fast route
    ``spec-gap.feature@<cycle>``, ORCH-944) and is not rewritten to a
    story's id. A story the rule keeps stops the survey with the rule's
    own error, and the next survey repeats. With nothing left that is
    neither merged nor descoped and none merged, the survey closes the
    cycle itself with no version — decision D39's close, through
    :func:`cycles.cycle_close`, as the release survey closes one — and
    stops with the sentence the script ends cleanly on; a close the store
    refuses is an answer the survey names (5.1)."""
    from ..cycles import closure_read, closures_list, cycle_close
    from ..store import StoreError
    from ..surveys import Stop
    from ...config import load
    from .units import descope

    config = load(ctx.root / ".factory" / "factory.toml")
    # The closure names the decision that really descoped — the reader's
    # answer, ``blocked.<workflow>@<cycle>`` on the base (ORCH-504) and the
    # frame's own ``spec-gap.<workflow>@<cycle>`` at the frame's own gap
    # (ORCH-944). The record's ``id`` is the bare one: the cycle is added
    # here, the built blocked form behind both for a record without an id.
    bare = str(decision.get("id", "")) or f"blocked.{ctx.frame.workflow}"
    qualified = bare if "@" in bare else f"{bare}@{ctx.cycle}"
    standing: list[str] = []
    for record in closures_list(ctx.root, ctx.cycle):
        if record.get("workflow") != "story":
            continue
        story = str(record.get("subject", ""))
        closure = closure_read(ctx.root, ctx.cycle, "story", story) or {}
        if (closure.get("delivery") or {}).get("merged_sha"):
            continue
        if closure.get("descoped"):
            continue
        mine = dict(decision, id=qualified)
        answer = descope(ctx.root, ctx.cycle, story, mine, config=config)
        if answer.get("state") != "descoped":
            raise Stop(answer.get("error") or f"story {story} was kept")
        if answer.get("error"):
            # WR-survey-build-14: a worktree the removal could not take is
            # loud, as the story and row surveys make it — the whole error
            # reaches config.notes on the merged path and rides the stop's
            # fields on the close path (co-final-product-8-C1-2), while the
            # sentence names the standing worktree shortly, so the next
            # request's naming stays inside the script's first 600
            # characters (fix-feature-dead-end-C2-2). The sentence carries
            # the fixed reason in the product's own words (ORCH-689): the
            # worktree stands with files in it, and /vsdd-factory:status is
            # where the product names it — git's whole message travels in
            # ctx.errors.
            ctx.errors.append(str(answer["error"]))
            standing.append(f"the worktree of {story} stands with files in "
                            "it; /vsdd-factory:status names it")
    if _merged_stories(ctx):
        return []  # what was merged is released; the frame closes as today
    try:
        cycle_close(ctx.root, ctx.cycle)
    except StoreError as exc:
        raise Stop(f"cycle {ctx.cycle} could not be closed: {exc}") from exc
    # the whole errors ride the stop's fields (co-final-product-8-C1-2):
    # the close path's answer carries git's own message, worktree path
    # among it, where the notes step never ran
    raise Stop(_dead_end_sentence(ctx, standing),
               fields={"errors": list(ctx.errors)})


def _merged_stories(ctx) -> list[str]:
    """The cycle's story closures whose delivery is merged."""
    from ..cycles import closure_read, closures_list

    merged = []
    for record in closures_list(ctx.root, ctx.cycle):
        if record.get("workflow") != "story":
            continue
        closure = closure_read(ctx.root, ctx.cycle, "story",
                               str(record.get("subject", ""))) or {}
        if (closure.get("delivery") or {}).get("merged_sha"):
            merged.append(str(record.get("subject", "")))
    return merged


def _dead_end_sentence(ctx, standing: list[str] | None = None) -> str:
    """The answer the survey stops with (ORCH-504): the feature was
    descoped, the cycle is closed with no release, the worktree a removal
    could not take is named shortly (fix-feature-dead-end-C1-2), and the
    next queued request is named with its command when one stands — named
    right after the base sentence, the standing worktrees after it, so the
    script's cut at 600 characters of a stop with no run id keeps the
    request (fix-feature-dead-end-C2-2) — the words the queued stop answers
    in, which the shipped script ends cleanly on."""
    from ..requests import requests_list

    sentence = (f"descoped: the feature was taken out of cycle {ctx.cycle}; "
                f"the cycle is closed with no release")
    queued = requests_list(ctx.root, kind="change", status="queued")
    if queued:
        ident = str(queued[0]["id"])
        sentence = (f"{sentence}; next: {ident} — /vsdd-factory:feature {ident}")
    for reason in standing or []:
        sentence = f"{sentence}; {reason}"
    return sentence
