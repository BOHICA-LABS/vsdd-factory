"""The ``verify`` frame (plan widen/wave-3/survey-build.md 3.2, 3.7, D4;
RS P2, P9).

The close is the verdict's at the commit of ``ref`` — a counted verdict
whose head is the commit — with ``GR.standing`` at that commit giving
``proven`` and the packet's lines. On a route whose ``VERIFY_REQUIRED`` is
empty (``trivial``: no review is launched, so no verdict can ever count,
ORDER.md 9.4) the close reads ``GR.standing`` alone: ``ok`` and ``complete``
true and ``out_of_date`` empty, then decision ``release`` opens. The
decision's ``ref`` is the ref its digest was measured on — the integration
branch in local delivery, the remote-tracking ref in pr delivery
(records/decision.md) — and its digest the commit; a hotfix cycle's is the
ref its target was read at, the branch's own while the remote has no such
branch (co-final-product-170-r2-C1-1).
"""

from __future__ import annotations

import sys
from typing import NamedTuple

__all__: list[str] = ["VERIFY_REQUIRED", "Required", "required_checks"]

from ..store import StoreError, StoreRefused  # noqa: E402
from . import Frame  # noqa: E402
from . import Row  # noqa: E402
from . import Stop  # noqa: E402


class Required(NamedTuple):
    """The named checks of one route: the workflow steps and, when the
    release gate requires them, ``baseline`` and ``measured``."""

    checks: tuple


#: The workflow steps of each route that are no gate check (RS P2), in step
#: with ``GR.reviews``: ``security``, ``ui-review`` and ``scenarios`` stand
#: here exactly when they stand in the gate's reviews; no name is a design
#: check. ``trivial`` launches no review (decision D40, answer 3).
VERIFY_REQUIRED: dict[str, tuple[str, ...]] = {
    "standard": ("adversarial", "security", "scenarios", "ui-review"),
    "bugfix": ("adversarial", "security", "scenarios"),
    "hotfix": ("adversarial",),
    "trivial": (),
}

RELEASE = "release"


def required_checks(route: str, kind: str, first_release: bool) -> Required:
    """The required checks of the route (D4; RS P2): ``baseline`` when
    ``GR.required(route)`` holds it, ``measured`` when it holds any other
    check, then the route's steps — a first release and a ``maintenance``
    kind walk the ``standard`` tuple. A route of no built name raises
    ``ValueError`` (3.7, WR-survey-build-16)."""
    route_steps = VERIFY_REQUIRED[_route_of(route, kind, first_release)]
    checks: list = []
    gate_required = _gate_required(route)
    if "baseline" in gate_required:
        checks.append("baseline")
    if any(name != "baseline" for name in gate_required):
        checks.append("measured")
    checks.extend(name for name in route_steps if name not in checks)
    return Required(tuple(checks))


def _route_of(route: str, kind: str, first_release: bool) -> str:
    if kind == "maintenance" or (route == "standard" and first_release):
        return "standard"
    if route in VERIFY_REQUIRED:
        return route
    if not route:
        return "standard"
    raise ValueError(f"route {route!r} is not one of "
                     + ", ".join(sorted(VERIFY_REQUIRED)))


def fast_route(record: dict) -> bool:
    """True off the standard product or feature cycle: a kind that is no
    ``product`` or ``feature``, or a route that is no ``standard`` — a
    trivial, bugfix or hotfix route, or the maintenance kind. The one
    reading of the cycle's record for the three fast-route readers — the
    way-out helper below, the verify-ready row
    (``preconditions.py::_row_verify_ready``) and the story survey's own
    guard (``story.py::_fast_route``) — that a new kind or route moves all
    three alike (co-final-product-428-r2-C1-2; the five shapes held equal
    by the round's shapes test in
    ``test_co_final_product_428_round.py``)."""
    kind = str(record.get("kind", "") or "")
    route = str(record.get("route", "standard") or "standard")
    return not (kind in ("product", "feature") and route == "standard")


def _gate_required(route: str) -> tuple:
    """``GR.required(route)``; while ``gate-release`` is not on the tree the
    gate's own part is empty and the checks are the steps alone. A corrupt
    record rises to the machine's path H (5.1, WR-survey-build-18)."""
    try:
        from ...gates import gate_release as GR
    except ImportError:
        return ()
    try:
        return tuple(GR.required(route))
    except (ValueError, StoreRefused):
        return ()


# The ref the target's head was read at, kept by ``_target`` for the
# binding of the close it serves (records/decision.md): a hotfix cycle
# binds the ref its digest was measured on, which for the hotfix target is
# the one ``worktrees.hotfix_target_with_ref`` answers beside the head
# (co-final-product-170-r2-C1-1). Cleared at every ``_target`` call: a
# close binds only a ref its own target read.
_READ_AT: dict[str, str] = {}


def _target(root, cycle: str) -> tuple:
    """The target branch and its head — a hotfix cycle's branch at the
    release tag (its remote head in pr delivery, where the delivery moves
    it: ORCH-672), the integration head otherwise (3.5); the ref the head
    was read at is kept for the close's binding (:func:`_bound_ref`,
    co-final-product-170-r2-C1-1). At a hub the commit
    is the hub head over the members' integration branches
    (RESOLUTIONS-hub.md P1), the branch named unchanged: the one string the
    hub-level survey answers and the gates at a hub record, so the verdict
    is counted at the tree that is released (ORCH-207, ORCH-208). A member's
    fault leaves as ``HubError``, ``GitError`` or ``OSError`` — the close's
    rule words it, a hold line that names the member."""
    from .. import worktrees
    from ... import hub as vh
    from ...config import load
    from .row_hub import hub_head

    _READ_AT.clear()
    config = load(root / ".factory" / "factory.toml")
    from ..cycles import cycle_read

    record = cycle_read(root, cycle) or {}
    if record.get("kind", "") == "hotfix":
        branch, head, read_at = worktrees.hotfix_target_with_ref(root, config,
                                                                 record)
        _READ_AT[branch] = read_at
        return branch, head
    if vh.is_hub(config):
        from .. import hub as sh

        return sh.site(root, "", config=config).branch, hub_head(root, config)
    return worktrees.target_head(root, config)


def _bound_ref(root, cycle: str, branch: str) -> str:
    """The ref the release decision binds: the one its digest was measured
    on (records/decision.md). At a hub the branch is named unchanged with
    the hub head as the commit, so a hub keeps ``refs/heads/<branch>``;
    every other cycle binds ``refs/heads/<branch>`` in local delivery and,
    in pr delivery, the remote-tracking ref the fetch made — the remote
    chosen by ``remotes.branch_remote`` exactly as ``worktrees._remote_head``
    reads it (the person's own branch is not moved). A hotfix cycle binds
    the ref its target was read at, which the close's ``_target`` kept
    (co-final-product-170-r2-C1-1): the remote-tracking ref where the fetch
    laid it, the branch's own ``refs/heads/<branch>`` while the remote has
    no such branch. The mode is read as ``target_head`` reads it: the key
    absent means ``pr``."""
    from ... import hub as vh
    from ...config import load
    from .. import worktrees

    config = load(root / ".factory" / "factory.toml")
    if vh.is_hub(config):
        return f"refs/heads/{branch}"
    from ..cycles import cycle_read

    record = cycle_read(root, cycle) or {}
    if record.get("kind", "") == "hotfix":
        read_at = _READ_AT.get(branch, "")
        if read_at:
            return read_at
    data = getattr(config, "data", config)
    if not isinstance(data, dict):
        data = {}
    delivery = data.get("delivery", {}) if isinstance(data.get("delivery", {}),
                                                      dict) else {}
    mode = delivery.get("mode", "pr")
    if mode != "pr":
        return f"refs/heads/{branch}"
    from ..remotes import branch_remote

    choice = branch_remote(root, branch)
    if not choice.ok:
        raise worktrees.WorktreeError("git", choice.message)
    return f"refs/remotes/{choice.remote}/{branch}"


def _binding_slip(root, ref: str, commit: str) -> str:
    """What keeps a release decision that would read stale at its opening
    from being written (records/decision.md): empty while ``ref`` names the
    commit the cycle was verified at, and at a hub — there the decision's
    staleness is measured by the hub head (RESOLUTIONS-hub.md P2), never by
    the branch, so no check holds."""
    from ... import hub as vh
    from ...config import load
    from ..digests import release_digest

    if vh.is_hub(load(root / ".factory" / "factory.toml")):
        return ""
    try:
        named = release_digest(root, ref)
    except StoreRefused as exc:
        named, why = "", f" ({exc.code})"
    else:
        why = ""
    if named == commit:
        return ""
    return (f"the release decision is not opened: {ref} names "
            f"{named[:12] or 'no commit'}{why}, the cycle was verified at "
            f"{commit[:12]}")


def _standing(root, cycle: str, head: str) -> dict:
    """``GR.standing`` at the commit of ``ref``; while ``gate-release`` is
    not on the tree the answer is the empty-ok of the promise, which proves
    nothing — ``proven`` stays unwritten (fr::no_proven names the checks)."""
    try:
        from ...gates import gate_release as GR
    except ImportError:
        return {"ok": False, "error": "the release gate is not built yet",
                "checks": {}, "out_of_date": [], "complete": False,
                "proven": []}
    return GR.standing(root, cycle, head=head)


def survey_request(ctx) -> None:
    """The release frame's facts the survey carries in ``config.frame``:
    the route, whether it is a first release — no earlier release, no
    ingest and no import: the picked cycle's stored baseline when it holds
    one, else the project's standing reading (3.7; WR-survey-build-11: no
    cycle record carries the key; ORCH-198) — and the required checks. The
    read answers the typed line where a record cannot be judged (ORCH-935
    part 1: without it the survey stopped at this step with no way on) and
    is kept in ``ctx.texts``, where :func:`scope` reuses it and does not
    read the standing record again."""
    from ..cycles import cycle_read
    from . import pick_cycle

    ctx.cycle = pick_cycle(ctx.root, ctx.args)
    record = {}
    if ctx.cycle:
        # with no cycle open the preconditions answer (picked_cycle_open
        # unmet, widen-survey-build-r5-C1-6): an empty pick reads no record
        record = cycle_read(ctx.root, ctx.cycle) or {}
    ctx.texts["route"] = str(record.get("route", "standard") or "standard")
    ctx.texts["kind"] = str(record.get("kind", "") or "")
    ctx.texts["first_release"] = not _cycle_baseline(ctx.root, ctx.cycle)


def _cycle_baseline(root, cycle: str) -> str:
    """The cycle's stored baseline when it holds one, else the project's
    standing reading — with no cycle picked, the standing reading too.
    Empty then is a first release: no earlier release, no ingest and no
    import. A standing decision the cycle's own evolve left stale is no
    first release (ORCH-198), and a cycle opened before its opener stored
    the baseline holds none of its own. The standing reading is judged:
    a record that cannot be judged raises the survey's Stop with the typed
    line and its remedy — the request step answers it, and the verify
    checkpoint reaches the same read (co-final-product-101-C2-1: the
    line's fifth reader)."""
    from ..preconditions import baseline_line
    from ...gates.baseline import BaselineError
    from .feature import baseline_of as _baseline_of

    def baseline_of(project) -> str:
        """The feature survey's reading, judged: the store's fault of a
        record it cannot read answers the line's own words, never the bare
        error (ORCH-935 part 1) — the line built by the one helper, so the
        checkpoint, its fifth reader (co-final-product-101-C2-1), hears the
        clause the other four seats hear."""
        try:
            return _baseline_of(project)
        except (BaselineError, StoreError) as exc:
            raise Stop(baseline_line(root, exc)) from exc

    if not cycle:
        return baseline_of(root)
    from ..cycles import cycle_read

    record = cycle_read(root, cycle) or {}
    return str(record.get("baseline", "") or "") or baseline_of(root)


def scope(ctx) -> str:
    """Delta when the project has a baseline, full when it has none — the
    verify survey measures the difference against it (3.1's path A); in
    the picked open cycle the cycle's stored baseline decides, and the
    standing reading when the cycle stored none. The request step's
    reading is reused — ``first_release`` is its negation — so the
    standing record is read once (ORCH-935 part 1). Scope's own read of
    the standing record is gone (co-final-product-101-C2-1 part 2): the
    request step always runs before the answer step that calls here, so
    the fallback was reached by no path of the product, and a second,
    silent read behind the request's back is not kept."""
    return "delta" if not ctx.texts["first_release"] else "full"


def frame_config(ctx) -> dict:
    route = ctx.texts.get("route", "standard")
    kind = ctx.texts.get("kind", "")
    first = ctx.texts.get("first_release", False)
    return {"route": route, "first_release": first,
            "required": list(required_checks(route, kind, first).checks)}


def _facts(ctx) -> None:
    """The cycle's route, kind and first-release in ``ctx.texts`` — set by
    the survey's request step, read back from the cycle record by the
    checkpoint (WR-survey-build-11: a checkpoint that forgot the route
    closed a trivial cycle never)."""
    if "route" in ctx.texts:
        return
    from ..cycles import cycle_read

    record = cycle_read(ctx.root, ctx.cycle) or {}
    ctx.texts["route"] = str(record.get("route", "standard") or "standard")
    ctx.texts["kind"] = str(record.get("kind", "") or "")
    ctx.texts["first_release"] = not _cycle_baseline(ctx.root, ctx.cycle)


def close_rule(ctx) -> bool:
    """The close is the verdict's (P2, RS P2): the counted verdict at the
    commit of ``ref`` closes. On a route whose required steps are empty
    (``trivial`` — no review is launched, so no verdict can ever count)
    ``GR.standing`` alone gates the close: ``ok`` and ``complete`` true and
    ``out_of_date`` empty. On the other routes the standing's faults are
    the packet's review lines, never the close's (WR-survey-build-11:
    holding on standing on every route closed nothing while the gate
    stayed away). Failing facts are lines in ``ctx.hold`` (RS P15).

    The rule is also the packet's one home for the hold lines
    (co-final-product-250-C1-1): :func:`hold_lines` asks it, on a context
    of its own, for the cycle and subject the stuck packet names. The
    asking meets the stories' opener below under a condition it does not
    meet (``opens_decisions``), so no decision stands after the ask that
    did not stand before it — held by the round's equality test
    (test_co_final_product_250_round.py, every branch) and by its breaks
    row."""
    from .. import verdicts
    from ..gitrun import GitError
    from ..worktrees import WorktreeError
    from ...hub import HubError
    from . import held

    if held(ctx):
        return False
    _facts(ctx)
    try:
        branch, commit = _target(ctx.root, ctx.cycle)
    except (HubError, GitError, OSError) as exc:
        # an unreadable hub head is never an empty commit: two empty strings
        # must not close — the hold names the member and the close stands down
        line = f"the target commit cannot be read: {exc}"
        ctx.hold.append(line)
        if line not in ctx.errors:
            ctx.errors.append(line)
        return False
    try:
        ref = _bound_ref(ctx.root, ctx.cycle, branch)
    except (HubError, GitError, OSError, WorktreeError) as exc:
        # the remote's choice is the person's to make: the hold carries the
        # remedy and the close stands down
        line = f"the target commit cannot be read: {exc}"
        ctx.hold.append(line)
        if line not in ctx.errors:
            ctx.errors.append(line)
        return False
    ctx.texts["ref"] = ref
    ctx.texts["commit"] = commit
    if _closed_at_stored_head(ctx.root, ctx.cycle, commit):
        # ORCH-1364: a run on a unit whose judged loop itself closed
        # verified at this very commit (the one reading the three loop
        # readers ask) writes nothing — no close of a close, no decision
        # opened again. The run's own answer (the survey's ``verified_at``
        # in config.frame, the script's one sentence) says the cycle is
        # verified at the commit and what waits.
        return False
    slip = _binding_slip(ctx.root, ref, commit)
    if slip:
        # a decision stale at its opening is never written: the close holds
        # with the line, the closure stays open and the route names verify
        ctx.hold.append(slip)
        if slip not in ctx.errors:
            ctx.errors.append(slip)
        return False
    route = ctx.texts.get("route", "standard")
    steps = VERIFY_REQUIRED[_route_of(route, ctx.texts.get("kind", ""),
                                      ctx.texts.get("first_release", False))]
    standing = _standing(ctx.root, ctx.cycle, commit)
    ctx.measured["standing"] = standing
    lines: list = []
    if not steps:
        if not standing.get("ok"):
            lines.append(f"the release gate does not stand: {standing.get('error', '')}")
        elif not standing.get("complete") or standing.get("out_of_date"):
            for check, state in sorted((standing.get("checks") or {}).items()):
                if state != "passed":
                    lines.append(f"the {check} check is {state}")
            for stale in standing.get("out_of_date") or []:
                lines.append(f"{stale} is out of date")
    else:
        try:
            # ORCH-2311: the close's read names the judged cycle, that its
            # verdict is the judged cycle's own and no other cycle's — where
            # another cycle's later verify run stands in the store, the
            # unscoped read took it, and the close's answer moved with it.
            verdict = verdicts.verdict(ctx.root, ctx.subject, workflow="verify",
                                       cycle=ctx.cycle)
        except (StoreError, ValueError) as exc:  # 5.1: named, never silent
            lines.append(f"the verdict cannot be read: {exc}")
        else:
            ctx.measured["verdict"] = verdict
            from ..unit_outcome import verdict_closes

            if not verdict_closes(verdict, RELEASE):
                lines.append(
                    f"the review verdict is {verdict.get('outcome', '')}"
                    f" ({verdict.get('reason', '')}): the cycle is not verified"
                )
            elif str(verdict.get("head", "") or "") != commit:
                lines.append(
                    f"the verdict is at {str(verdict.get('head', ''))[:12]}, "
                    f"not at the commit of {branch}"
                )
    # (ORCH-1545 R3): the close refuses, with the story's id and the way
    # out, while a story unit the cycle admitted is open and not descoped —
    # the same reader the verification's start asks, asked again here,
    # where the release decision opens. Each story's decision is handed in
    # the close's answer, read from the one predicate the admission reads
    # (:func:`state.story_unit.unit_decisions`): an open decision of any
    # kind is handed as it stands — an open ``merge`` decision of the story
    # in the merge decision's place, and no ``blocked`` decision opened
    # beside an open one of another kind; a settled one is opened again
    # through the store's own opener when the person's answer was no
    # descope (a descope that was kept and one no survey has tried yet read
    # alike, and neither is undone — the next survey's admission takes the
    # story up); a decision stored ``rejected`` is left settled and handed
    # to no answer. The commonest case of all: no blocked record of the
    # story stands, and no merge decision — one is opened, reason
    # ``stuck``.
    open_units = _open_admitted_units(ctx.root, ctx.cycle)
    for story in open_units:
        lines.append(
            f"story {story} is admitted to the cycle and neither delivered"
            f" nor descoped: {_story_way_out(ctx.root, ctx.cycle, story, opens=getattr(ctx, 'opens_decisions', True))}"
            " before the release is decided"
        )
    if open_units and getattr(ctx, "opens_decisions", True):
        _open_stuck_decisions(ctx, open_units)
    ctx.hold.extend(lines)
    ctx.errors.extend(line for line in lines if line not in ctx.errors)
    return not lines


class _AskContext:
    """The packet's asking context (:func:`hold_lines`): the close's own
    rule runs on it and the caller never sees it. ``opens_decisions`` is
    ``False`` — the close's one store-writing statement, the stories' stuck
    decisions, is put aside — so the asking opens no decision, writes
    nothing to the store and changes nothing of a close that is running
    (co-final-product-250-C1-1)."""

    def __init__(self, root, cycle: str, subject: str) -> None:
        self.root = root
        self.cycle = cycle
        self.subject = subject
        self.hold: list = []
        self.errors: list = []
        self.texts: dict = {}
        self.measured: dict = {}
        self.opened: list = []
        self.opens_decisions = False


def hold_lines(root, cycle: str, subject: str) -> list[str]:
    """The hold lines the close would give ``cycle`` and ``subject`` on the
    store's state of this minute, the close's own words: :func:`close_rule`
    run once, from the target's read to the story lines, on a context of
    its own that the caller never sees (co-final-product-250-C1-1) — the
    one home of the hold lines, asked by the verify unit's stuck packet
    while the unit is not closed. It opens no decision, writes nothing to
    the store and changes nothing of a close that is running. Because the
    asking opens nothing, its story line names only what answers as the
    packet prints it: the story's own descope command where its decision
    stands open, and otherwise the step that works there, no command. A
    fault of the close's own reads rises to the caller; the packet takes
    the hold lines out and nothing rises there."""
    ctx = _AskContext(root, cycle, subject)
    close_rule(ctx)
    return ctx.hold


#: The step that works where a refusal opens no decision (ORCH-1694): the
#: gate's and the release frame's close's way out for a story whose
#: blocking decision does not stand, or is settled while the story's
#: closure's pointer names it — the verify close's own, which opens the
#: story's decision and asks.
_WAY_OUT_VERIFY = "run /vsdd-factory:verify: its close asks you about the story"

#: The step that works where a decision of the story is settled (r2-C1-2,
#: 3a): a descope the person typed, or a merge decision settled ``reject``,
#: takes no story out by the command — the verification's first step, the
#: survey's units, does. The close asks nothing there: no decision is
#: handed.
_WAY_OUT_FIRST_STEP = "run /vsdd-factory:verify: its first step takes the story out"

#: The hotfix kind's limit (ORCH-1834, cell 2), naming what works there as
#: the pages hold it since spec call 38 (ORCH-2358): the story survey
#: refuses a hotfix cycle outright and the verify survey is refused at its
#: first row while the story stands, so no story run and no verify step is
#: named — the line says the way out in words: the feature survey builds
#: the story's unit, and, where the frame's decision stands, its descope
#: with the next feature survey takes the stories out and, where none is
#: kept or merged, closes the cycle with no release (the close of the
#: cycle itself refuses there, an open cycle not dropped needing the
#: released version, played through the real command by tests/unit/
#: test_co_final_product_428_round.py::
#: test_the_cycle_close_refuses_in_the_hotfix_cell). Since the round's
#: fourth pass (co-final-product-492-r4) the sentence has two forms by
#: the cycle's record's route: the one form on the routes the feature
#: survey acts on (`trivial`, `bugfix`, `hotfix`, the routes on which it
#: builds the story's unit and reads the frame's descope), the base's
#: sentence everywhere else, and it names no `vsdd decide` command and no
#: other command and no decision id: whatever decisions the store holds, the
#: words stand. The line rides the gate's failure line and its 400-character
#: cap, so the words are the pages' in short. Held by the round's
#: differential test (tests/unit/test_co_final_product_418_round.py::
#: test_every_named_step_answers), whose hotfix legs assert the whole
#: lines, and by tests/unit/test_co_final_product_492_round.py.


def _hotfix_limit(record) -> str:
    """The hotfix kind's one shared sentence, the same on every surface
    that prints it, in two forms by the cycle's route
    (co-final-product-492-r4): on the routes the feature survey acts on
    — ``trivial``, ``bugfix`` and ``hotfix``, the routes on which it
    builds the story's unit and reads the frame's descope — the one form:
    the feature survey builds the story's unit, and where the frame's
    decision stands, its descope with the next feature survey takes the
    stories out and, where none is kept or merged, closes the cycle with
    no release; on every other route, and where no route is written, the
    base's sentence: no step of the cycle takes the story out, and the
    story stands where it is — where the home cannot tell, the base's
    words. The sentence names no ``vsdd decide`` command and no other
    command, and it names no decision id: whatever decisions the store holds,
    the words stand, so no line names a step the product refuses where a
    decision of the frame is answered and not yet published, where one id
    of the frame stands open on two open cycles, or where a record cannot
    be read. The home takes the cycle's record its three callers already
    hold and reads the route as the survey reads it; it reads no store,
    imports nothing, raises nothing and catches nothing, so no read of
    the store on the hotfix kind's paths can move an exit, a verdict or a
    gate's answer against the base. The one stubbed cell of
    tests/unit/test_co_final_product_492_round.py holds the one form with
    the store's reader of decisions made to raise."""
    if str(record.get("route", "") or "") not in (
            "trivial", "bugfix", "hotfix"):
        return ("the hotfix cycle is not built yet, and no step of it"
                " takes the story out; the story stands where it is")
    return ("the hotfix cycle is not built yet, and the feature survey"
            " builds the story's unit; where the frame's decision stands,"
            " its descope with the next feature survey takes the stories"
            " out and, where none is kept or merged, closes the cycle"
            " with no release")


def _story_way_out(root, cycle: str, story: str, *, opens: bool) -> str:
    """The way out a refusal names for the open story ``story`` (ORCH-1694),
    read from the one predicate the admission reads,
    :func:`state.story_unit.unit_decisions`, and ``merge.<story>``: a merge
    decision of the story reads open — the merge decision's own two verbs,
    and no command of a blocked decision, which does not stand beside it;
    the story's blocking decision, of any kind (a spec-gap, a blocked, a
    finding or a merge decision), reads open — that decision is handed as
    it stands, no ``blocked`` decision is opened beside it, and the line
    names its own descope command (r3, co-final-product-299-r3-C2-1); it
    reads ``rejected`` — the person has answered: on a standard cycle the
    line is the verification's first step, which takes the story out
    (r2-C1-2, 3a), and on a fast route the line is the story's own run,
    whose first step takes the story out by the one taking-out rule
    (co-final-product-418-C2-1); the story's closure's pointer names a decision
    settled with another choice while the person's descope of the
    ``blocked`` decision stands — no survey reads that descope, the
    round's limit said on ``rewrite/spec/workflows/verify.md``, and the
    line is the settled decision's, no command; no decision stands, or one
    is settled while the story still stands open — at the verify close,
    which opens the story's ``blocked`` decision (again), the line is its
    descope command; at the gate and at the release frame's close, which
    open nothing, the line names the step that works there and no command
    the same tree answers ``unknown`` or ``not_open``. On a fast route — a
    cycle whose route is bugfix, hotfix or trivial, or whose kind is
    maintenance — the verify survey is refused at its first row
    (ORCH-1695), so every line that would name the verify step names the
    story's own run, whose survey hands the unit (ORCH-1834) — where the
    story waits on a request's hold, the hold's step as the story survey
    words it instead of the run, which would answer the wait
    (co-final-product-418-C2-1's amendment cell; one wording,
    co-final-product-428-C1-3) — none where the kind is ``hotfix``,
    whose stories no survey runs, where every state's line is the hotfix
    cycle's limit, returned before any decision-state branch as the
    verify_ready clause reads it (co-final-product-418-C2-2, T3); on a
    standard product or feature cycle every line stands as before."""
    from ..cycles import cycle_read
    from ..decisions import decision_read
    from ..store import StoreRefused
    from ..story_unit import unit_decisions

    record = cycle_read(root, cycle) or {}
    kind = str(record.get("kind", "") or "")
    fast = fast_route(record)
    if fast and kind == "hotfix":
        # the hotfix kind's limit before any decision-state branch, as the
        # verify_ready clause reads it (co-final-product-418-C2-2, T3): the
        # story survey refuses a hotfix cycle outright, so the limit says
        # the way out in words and names no step; this early return alone
        # holds the hotfix kind (co-final-product-428-C2-4), and which of
        # the two sentences it answers the record's route says
        # (co-final-product-492-r4: the home takes this record, which this
        # path has already read)
        return _hotfix_limit(record)

    def step_line(verify_line: str) -> str:
        if not fast:
            return verify_line
        from ..store import StoreError as _StoreError
        from .settle import held_by
        from .story import hold_words

        try:
            held = held_by(root, cycle, story)
        except _StoreError:
            held = None
        if held:
            # the story waits on the request — an amendment's or a
            # spike's: the line names the hold's step as the story survey
            # words it (co-final-product-418-C2-1, T2; one wording,
            # co-final-product-428-C1-3), no run, which would answer the
            # wait
            return f"the story {hold_words(root, held)}"
        return f"run /vsdd-factory:story {story}"

    try:
        merge = decision_read(root, f"merge.{story}@{cycle}")
    except StoreRefused:
        merge = None
    if merge is not None and merge.get("status") == "open":
        return (f"merge it (vsdd decide merge.{story} approve) or "
                f"descope it (vsdd decide merge.{story} reject)")
    blocking = unit_decisions(root, cycle, story)["blocking"]
    if blocking is not None and blocking["status"] == "open":
        return (f"descope it (vsdd decide {blocking['id']} descope)"
                " or deliver it")
    if blocking is not None and blocking["status"] == "rejected":
        # the person's answer is settled: the story's own run takes the
        # story out by the one taking-out rule the verification's
        # admission uses (surveys/units.py::descope), so on a fast route
        # the line names that run and what its first step does
        # (co-final-product-418-C2-1); on a standard cycle the
        # verification's first step does (r2-C1-2, 3a; the differential's
        # settled legs hold it)
        if not fast:
            return _WAY_OUT_FIRST_STEP
        return (f"run /vsdd-factory:story {story}: its first step takes"
                " the story out")
    try:
        blocked = decision_read(root, f"blocked.{story}@{cycle}")
    except StoreRefused:
        blocked = None
    if blocked is not None and blocked.get("status") == "rejected":
        # the round's limit: the closure's pointer names a decision settled
        # with another choice, so no survey reads the person's descope of
        # the blocked decision (rewrite/spec/workflows/verify.md)
        return step_line(_WAY_OUT_VERIFY)
    if opens:
        return f"descope it (vsdd decide blocked.{story} descope) or deliver it"
    return step_line(_WAY_OUT_VERIFY)


def _open_stuck_decisions(ctx, stories: list) -> None:
    """The ``blocked.<story>`` decision of each open story the close refuses
    on (ORCH-1545 R3), reason ``stuck``, the existing kind and its descope
    choice — the decision the refusal names, without which the person's
    ``vsdd decide`` answers ``unknown``. A record that stands open is
    handed as it stands, whoever opened it (ORCH-1694 v15); a settled one
    is opened again — through the store's own opener, which replaces the
    record and adds no key (N2's measure) — while the story stands open and
    not descoped, so the person who answered once is asked again (v16); an
    open merge decision of the story is handed, and no blocked decision is
    opened beside it (v11). A decision stored ``rejected`` is left settled
    and handed to no answer — read through the one predicate the admission
    reads (:func:`state.story_unit.unit_decisions`), so any kind of the
    four keeps the person's answer: the person's descope of the blocked
    decision, the merge decision's reject and the finding decision's
    descope among them, where the first pass read ``blocked.<story>`` alone
    (co-final-product-299 r3, ORCH-1903). The close decides from the
    predicate's blocking decision alone (co-final-product-299-r3-C2-1): an
    open decision of any kind is handed as it stands and no ``blocked``
    decision is opened beside it. A close cannot tell a descope
    that was kept from one no survey has tried yet, and neither is undone;
    a decision settled with another choice is opened again as today."""
    from ..decisions import decision_read
    from ..store import StoreRefused
    from ..story_unit import unit_decisions
    from .packet import open_unit_decision

    for story in stories:
        try:
            merge = decision_read(ctx.root, f"merge.{story}@{ctx.cycle}")
        except StoreRefused:
            merge = None
        if merge is not None and merge.get("status") == "open":
            ctx.opened.append(merge)
            continue
        # the one predicate the admission reads (P11): the close decides
        # from the story's blocking decision alone (r3's cure). An open
        # decision of any kind is handed as it stands, and no ``blocked``
        # decision is opened beside it
        # (co-final-product-299-r3-C2-1); where it reads rejected, the
        # person has answered — nothing is opened or handed (r3's second
        # pass)
        blocking = unit_decisions(ctx.root, ctx.cycle, story)["blocking"]
        if blocking is not None and blocking["status"] == "open":
            try:
                ctx.opened.append(decision_read(
                    ctx.root, f"{blocking['id']}@{ctx.cycle}"))
            except StoreRefused:
                pass
            continue
        if blocking and blocking["status"] == "rejected":
            continue
        try:
            standing = decision_read(ctx.root, f"blocked.{story}@{ctx.cycle}")
        except StoreRefused:
            standing = None
        if standing is not None and standing.get("status") == "open":
            ctx.opened.append(standing)
            continue
        if standing is not None and standing.get("status") == "rejected":
            continue
        try:
            ctx.opened.append(open_unit_decision(
                ctx.root, cycle=ctx.cycle, kind="blocked", unit=story,
                detail={
                    "id": f"blocked.{story}",
                    "reason": "stuck",
                    "summary": f"story {story} stands undelivered in the"
                               " verification's close",
                    "detail": f"story {story} is admitted to the cycle and"
                              " neither delivered nor descoped: descope it"
                              " or deliver it, then verify again",
                },
                run=str(getattr(ctx, "run_id", "") or ""),
            ))
        except StoreRefused as exc:
            ctx.errors.append(
                f"the decision for story {story} could not be opened: {exc}")


def units(ctx) -> list:
    """3.3's units of the verify frame (ORCH-1395): the story units a run
    admitted to the cycle — not the plan's, the wave survey's own rows —
    that are neither delivered nor descoped. A fix story an ended verify
    run admitted and did not deliver stands out of a new run for ever
    without this: ``new-fix`` re-admits by the finding's source alone
    (gates/fixstories.py), and a new run with a clean verdict runs no fix
    round, so the story is handed to no child and no command meets its
    admission refusal. Each story handed is admitted into the run it hands
    with — the maintain survey's admission (:func:`_admit_into_run`),
    P3OPS-07 and P3REQ-07 — so the script's stories phase delivers it
    first, its branch and worktree taken up where they stand."""
    from ..story_unit import build
    from .units import cycle_units

    repo = str(getattr(getattr(ctx, "site", None), "name", "") or "")
    admitted = [story for story
                in cycle_units(ctx.root, ctx.cycle, "verify", "", repo=repo)
                if _run_admitted(ctx.root, ctx.cycle, story)]
    stories = _admit_into_run(ctx, admitted)
    return [build(ctx.root, ctx.cycle, story, note_unrecorded=ctx.run_id)
            for story in stories]


def _run_admitted(root, cycle: str, story: str) -> bool:
    """Whether a run — not the plan — admitted ``story``: the wave survey's
    rule (3.3, row 3, WR-survey-build-3) lifted to the verify frame, so the
    plan's wave stories stay the wave's and a fix story of an ended run is
    taken up by the next verify run."""
    from ..cycles import closure_read

    by = str((closure_read(root, cycle, "story", story) or {}).get(
        "admitted_by", "") or "")
    return bool(by) and by != "plan"


def _admit_into_run(ctx, stories: list) -> list:
    """The units' admission into the run the survey opened (ORCH-1395), in
    the shape of ``surveys/maintain.py``'s own (P3OPS-07, P3REQ-07): the
    same :func:`state.admission.admit`, with the closure's own
    ``admitted_by`` kept, so the story stands in the new run's stories. A
    story whose blocking decision is stored ``rejected`` (a spec-gap, a
    blocked, a finding or a merge decision; a merge's reject among them) is
    descoped instead of admitted (P11's one predicate, as
    :func:`units.admit_units` reads it) — the way out the verify close's
    own refusal names; a worktree the removal could not take is loud in the
    notes, and the answer's note names the stories that named the descoped
    one as a dependency. Where the taking-out is kept — a claim another
    clone holds, a pull request the host will not close — the survey stops
    with the kept answer's own sentence, as the feature survey's
    :func:`_descope_out` does (co-final-product-299 r3, ORCH-1903): no run
    stands open behind the stop, the person's decision stays as settled,
    and the next survey tries again. Nothing is admitted where the answer
    names no run (ORCH-1392's condition: the verify frame takes its lock
    unconditionally, so a run id absent is the one state that admits
    nothing into nothing). A story the admission refuses is named in the
    notes and handed to no run; the rest keep the cycle-units order."""
    if not stories or not getattr(ctx, "run_id", ""):
        return list(stories)
    from ...config import load
    from ..admission import AdmissionError, admit
    from ..cycles import closure_read
    from ..store import StoreError as _StoreError
    from ..story_unit import unit_decisions
    from ..worktrees import WorktreeError as _WorktreeError
    from .units import descope

    handed: list = []
    for story in stories:
        blocking = unit_decisions(ctx.root, ctx.cycle, story)["blocking"]
        if blocking is not None and blocking["status"] == "rejected":
            answer = descope(ctx.root, ctx.cycle, story, blocking,
                             config=load(ctx.root / ".factory" / "factory.toml"))
            if answer.get("state") == "descoped":
                if answer.get("error"):
                    ctx.errors.append(answer["error"])
                # (D2) of ORCH-1467, handed on as units.admit_units
                # hands it: the sentence naming the stories of the cycle
                # that named the descoped one as a dependency reaches
                # the survey's notes
                if answer.get("note"):
                    ctx.errors.append(answer["note"])
                continue
            # the taking-out is kept (the claim held elsewhere, a pull
            # request the host will not close): the survey stops as the
            # feature survey's _descope_out does — the kept answer's own
            # sentence the error, no run behind the stop (the runner
            # releases the one the survey began), the person's decision
            # settled, and the next survey tries again. A close of the
            # cycle cannot tell a descope that was kept from one no survey
            # has tried yet, so neither is undone (co-final-product-299
            # r3, ORCH-1903). What earlier takings-out of this same survey
            # gathered — the dependents' sentence, a worktree the removal
            # could not take — rides the answer's ``errors`` key, the key
            # the feature survey's close path fills, for the notes step is
            # never reached (r3-C1-1).
            raise Stop(answer.get("error") or f"story {story} was kept",
                       fields={"errors": list(ctx.errors)})
        closure = closure_read(ctx.root, ctx.cycle, "story", story) or {}
        by = str(closure.get("admitted_by", "") or "plan")
        try:
            admit(ctx.root, cycle=ctx.cycle, story=story, run=ctx.run_id,
                  admitted_by=by)
        except (AdmissionError, _WorktreeError, _StoreError) as exc:
            ctx.errors.append(f"story {story} could not be admitted: {exc}")
            continue
        handed.append(story)
    return handed


def _open_admitted_units(root, cycle: str) -> list:
    """The story units a run admitted to the cycle that are neither
    delivered nor descoped (ORCH-1545 R3) — read from the one home the
    verification's start asks (``state/preconditions.py``'s own reader,
    asked unchanged: no second definition of closed or descoped), cut to
    the wave survey's own row-3 rule (3.3: a fix story a run admitted joins
    the frame that runs again): the plan's wave stories stay the wave
    gate's police."""
    from ..preconditions import _admitted_units_of, _done_or_descoped

    return [story for story in _admitted_units_of(root, cycle)
            if not _done_or_descoped(root, cycle, story)
            and _run_admitted(root, cycle, story)]


def _descoped_findings(root, cycle: str) -> list:
    """The cycle's run-admitted, descoped story closures, each with the
    finding it was admitted for — the story frontmatter's ``source``, which
    ``gates/fixstories.py`` writes as the first finding's key (C2-1). The
    release packet's own sentence on a descoped fix story (ORCH-1545 R3)
    reads them here, where the decision's packet is built; the plan's wave
    stories a person descoped are no finding's, and are said by the wave's
    own records, not here."""
    from ...state.artifacts import ArtifactError, load_artifact
    from ..cycles import closures_list

    out: list = []
    for closure in closures_list(root, cycle):
        if (str(closure.get("workflow", "")) != "story"
                or not closure.get("admitted_by")
                or not closure.get("descoped")):
            continue
        story = str(closure.get("subject", ""))
        if not _run_admitted(root, cycle, story):
            continue
        try:
            source = str(load_artifact(root, story).frontmatter.get("source", "") or "")
        except ArtifactError:
            source = ""
        out.append((story, source))
    return sorted(out)


def decision_kind(ctx) -> str:
    return RELEASE


#: The words a walled finding's line carries in place of its own
#: (topics/walled-findings.md: the walled key and the severity only, with
#: this line): ``state/surveys/packet.py``'s ``WALL_LINE`` where that module
#: holds the name, and a test ties the two.
_WALL_LINE = "details are inside the holdout wall"


def _blocking_line(finding: dict, walled, root, cites: bool) -> str:
    """One blocking finding of the verdict as the release packet prints it
    (workflows/verify.md, Ends): ``blocking: <key> (<severity>): <title>
    [owner: <owner>]`` — the title's whitespace joined, machine paths
    scrubbed, no colon for a finding with no title, the whole line cut by
    the packet's length rule — with, for a specification gap (``cites``),
    the pages the finding cites in the note. A finding whose key is in
    ``walled`` is its walled key and its severity with the wall's line, and
    nothing of its own (the rule of ``verdicts.public_verdict``). The line
    is ``state/surveys/packet.py``'s ``_open_line`` for the position
    ``blocking`` with the note after it."""
    from .. import verdicts
    from ..packets import _clip_bytes, _scrub

    key = str(finding.get("key", "") or "")
    severity = str(finding.get("severity", "") or "") or "-"
    if key in walled:
        return f"blocking: {verdicts.walled_key(key)} ({severity}): {_WALL_LINE}"
    title = " ".join(str(finding.get("title", "") or "").split())
    line = f"blocking: {key} ({severity})"
    if title:
        line = f"{line}: {_scrub(title, root)}"
    notes = [f"owner: {str(finding.get('owner', '') or '') or '-'}"]
    pages = " ".join(str(finding.get("spec_ref", "") or "").split())
    if cites and pages:
        notes.append(f"cites: {_scrub(pages, root)}")
    return _clip_bytes(f"{line} [{'; '.join(notes)}]")


def _earlier_pass_lines(ctx, unread: bool = False) -> list[str]:
    """ORCH-770's naming: the advisory findings of the verify loop's earlier
    passes that no later pass raised again and no fix story's commit
    touched at its location, as the release decision's packet lists them
    under ``found in an earlier pass and not raised again:`` — each as
    ``pass <p>: <key> (<severity>): <title>``, the pass that raised it, the
    title's whitespace joined, scrubbed of machine paths and the line cut
    as the packet's other lines are. A walled finding is its walled key and
    its severity with the wall's line, nothing of its own (the rule of
    ``verdicts.public_verdict``). The findings block nothing and count in
    no verdict.

    The earlier passes are read through the verdict store —
    :func:`verdicts.rebuilt` at the judged cycle, so the loop read is the
    one the verdict store judges at the judged cycle (the loop the verify
    closure carries, 1 without one, by the store's own reading) and each
    pass holds the counted winners only: another cycle's run, a superseded
    attempt, a record of another agent, a failed or blocked pass stand in
    no pass (co-final-product-453-C1-1). Each pass's findings are judged
    with the loop's own rule — :func:`convergence.judge` at the pass's
    perimeter and waivers — and the advisory bucket alone is read: a
    finding the verdict blocked or deferred, a spec gap included, is no
    advisory finding lost
    to a later pass's silence. A key a later pass raised again, and a key a
    later pass's claim check resolved or withdrew, print no line; a finding
    whose location a delivered fix story's changed files hold was handed to
    a fixer and is not listed. A fault of the read is said by the packet's
    one line — ``the earlier review passes could not be read``, standing in
    the block's place — and moves no answer: nothing is put into
    ``ctx.errors``, the close answers as it does with no read at all (5.1:
    the fault is named, never silent). ``unread``: :func:`close_detail`'s
    own read of the walled set has already faulted with the store's error
    (ruling T3), so the store is not read a second time — the same one line
    stands behind the blocking lines.

    Where the fallback choice — the judged loop's last entry that holds a
    pass whose review is ok, else the judged loop's last entry — serves: the
    close's verdict names the outcome of no entry of the judged loop, and
    the code reaches it at a judged loop 1 whose last group is another
    loop's, and on a route with no required step (trivial), where the close
    reads no verdict at all and every close behind a measured round
    therefore passes through it. The first of the two places was laid by
    hand alone (the ruling of co-final-product-471-r2 names its cell c8),
    and the second is read in the code and played by no test."""
    from ..store import StoreError, root_of

    root = root_of(ctx.root)
    # The packet's one line for a read that faults, in the block's place:
    # the fault's own text is not printed, for it may name a record's file
    # (ruling T1 of the unit's second pass).
    line = ["the earlier review passes could not be read"]
    if unread:
        return line
    try:
        from .. import convergence, verdicts

        rebuilt_ = verdicts.rebuilt(root, ctx.subject, workflow="verify",
                                    cycle=ctx.cycle)
    except (StoreError, OSError, ValueError):
        # the fault of the read is said by the packet's one line; nothing is
        # put into ctx.errors and no answer moves (ruling T1)
        return line
    loops = [one for one in rebuilt_.get("loops") or []
             if one.get("loop") == verdicts._judged_loop(root, "verify",
                                                         ctx.cycle)]
    if not loops:
        return []
    # The judged loop's entries: the last one whose own verdict ended as
    # the close's did. A measured round of a run the judged cycle's scope
    # unread (another cycle's) stands as a loop of its own with no counted
    # reviewer record; its verdict is no close and its passes hold no
    # counted review.
    closing = ctx.measured.get("verdict")
    outcome = (str(closing.get("outcome", ""))
               if isinstance(closing, dict) else "")
    chosen = next((one for one in reversed(loops)
                   if str((one.get("verdict") or {}).get("outcome", ""))
                   == outcome), None)
    if chosen is None:
        chosen = next((one for one in reversed(loops)
                       if any((one_pass.get("review") or {}).get("ok")
                              for one_pass in (one.get("input") or {}).get(
                                  "passes") or [])), loops[-1])
    loop_input = chosen.get("input") or {}
    passes = loop_input.get("passes") or []
    perimeter = str(loop_input.get("perimeter", "") or "")
    waived = list(loop_input.get("waived") or [])
    # the wall fails closed (ruling T3): a walled set the store does not
    # give reads as unreadable, and every key is its walled key
    walled_raw = rebuilt_.get("walled")
    walled = (set(walled_raw)
              if isinstance(walled_raw, (list, set, tuple)) else None)
    touched = _fix_story_files(root, ctx.cycle)

    def raised_keys(holder: dict) -> set:
        review = holder.get("review") or {}
        return {str(one.get("key", "")) for one in
                (review.get("findings") or []) if isinstance(one, dict)}

    def settled_keys(holder: dict) -> set:
        review = holder.get("review") or {}
        return {str(one.get("key", "")) for one in
                (review.get("claim_checks") or [])
                if isinstance(one, dict)
                and one.get("outcome") in ("resolved", "withdrawn")}

    lines: list[str] = []
    for index, holder in enumerate(passes[:-1], 1):
        review = holder.get("review") or {}
        if not review.get("ok"):
            continue  # a pass the verdict does not count prints no line
        findings = [one for one in review.get("findings") or []
                    if isinstance(one, dict)]
        try:
            advisory = convergence.judge(findings, perimeter,
                                         waived)["advisory"]
        except KeyError as exc:
            ctx.errors.append(
                f"the earlier review passes could not be judged: {exc}")
            continue
        raised_later: set = set()
        settled_later: set = set()
        for later in passes[index:]:
            raised_later |= raised_keys(later)
            settled_later |= settled_keys(later)
        seen: set = set()
        for finding in advisory:
            key = str(finding.get("key", "") or "")
            if not key or key in seen:
                continue
            seen.add(key)
            if key in raised_later or key in settled_later:
                continue  # a later pass raised it again, or settled it
            path = (finding.get("location") or {}).get("path", "")
            if str(path or "") in touched:
                continue  # a fix story's commit touched it at its location
            lines.append(_earlier_pass_line(index, finding, key, walled,
                                            root))
    if not lines:
        return []
    return ["found in an earlier pass and not raised again:", *lines]


def _earlier_pass_line(pass_no: int, finding: dict, key: str, walled,
                       root) -> str:
    """One listed finding of an earlier pass, the packet's line for it: the
    pass, the key (walled where the wall holds it), the severity and, when
    the finding is not walled, its title — scrubbed and cut as the packet's
    other lines are (ORCH-770)."""
    from .. import verdicts
    from ..packets import _clip_bytes, _scrub

    severity = str(finding.get("severity", "") or "") or "-"
    if walled is None or key in walled:
        head = f"pass {pass_no}: {verdicts.walled_key(key)} ({severity})"
        return _clip_bytes(f"{head}: {_WALL_LINE}")
    title = " ".join(str(finding.get("title", "") or "").split())
    line = f"pass {pass_no}: {key} ({severity})"
    return _clip_bytes(f"{line}: {_scrub(title, root)}" if title else line)


def _fix_story_files(root, cycle: str) -> set:
    """The files the cycle's delivered fix stories changed, each story's own
    diff from its delivery's ``base`` to its ``head``
    (:func:`verdicts.changed_files`): the one reading of ``a fix story's
    commit touched at its location`` (ORCH-770). A closure whose story
    file names no ``fix`` kind, that no delivery merged, or whose commits
    git cannot read, contributes nothing."""
    from ..store import StoreError

    out: set = set()
    try:
        from ...state.artifacts import ArtifactError, load_artifact
        from ..cycles import closures_list
        from .. import verdicts

        for closure in closures_list(root, cycle):
            if str(closure.get("workflow", "")) != "story":
                continue
            delivery = closure.get("delivery") or {}
            if str(delivery.get("state", "")) != "merged":
                continue
            try:
                kind = str(load_artifact(
                    root, str(closure.get("subject", ""))).frontmatter.get(
                    "kind", "") or "")
            except ArtifactError:
                continue
            if kind != "fix":
                continue
            changed = verdicts.changed_files(
                root, str(delivery.get("base", "") or ""),
                str(delivery.get("head", "") or ""))
            if changed:
                out.update(changed)
    except (StoreError, OSError, ValueError):
        return out
    return out


def close_detail(ctx) -> dict:
    """The release decision's packet: what stands, what is proven — the
    verification-property registry's ids, with the closures' proven ones;
    each other id named as no entry — and the verdict that did not
    converge (WR-survey-build-11: a property of the registry is proven,
    whether or not an earlier cycle proved it). The decision binds ``ref``
    to the commit.

    The summary follows the verdict (workflows/verify.md, Ends): for a loop
    that did not converge it says NOT verified, with the loop's outcome,
    its reason and the count of what blocks, and after the line of keys
    the review lists each blocking finding (:func:`_blocking_line`), for a
    specification gap with the pages it cites and the line that no builder
    can fix it. A walled finding is its walled key in every line; where
    the store cannot give the walled set every finding is: the wall fails
    closed."""
    from .. import verdicts
    from ..catalogue import entries
    from ..decisions import proven_properties

    standing = ctx.measured.get("standing") or {}
    verdict = ctx.measured.get("verdict")
    unverified = verdict is not None and verdict.get("outcome") != "converged"
    review: list = []
    known = proven_properties(ctx.root) | {
        str(entry.id) for entry in entries(ctx.root, "verification-property")
    }
    proven: list = []
    for ident in standing.get("proven") or []:
        if ident in known:
            proven.append(str(ident))
        else:
            review.append(f"{ident} is no verification property on record")
    if not standing.get("ok"):
        review.append(f"the release gate: {standing.get('error', '')}")
    for check, state in sorted((standing.get("checks") or {}).items()):
        if state != "passed":
            review.append(f"the {check} check is {state}")
    blocking = list(verdict.get("blocking", [])) if unverified else []
    unread = False
    if unverified:
        try:
            walled = set(verdicts.rebuilt(ctx.root, ctx.subject,
                                          workflow="verify",
                                          cycle=ctx.cycle)["walled"])
        except (StoreError, ValueError):
            # a store fault (ruling T3): the unread wall fails closed and
            # every key is walled; any other fault is the checkpoint's path
            # H, which writes no packet (5.1: never a silent default)
            unread = True
            walled = {str(finding.get("key", "")) for finding in blocking}
        review.append(
            "the review loop did not converge: "
            + "; ".join(
                verdicts.walled_key(key) if key in walled else key
                for key in (str(finding.get("key", "")) for finding in blocking)
            )
        )
        gap = verdict.get("reason") == "spec_gap"
        review += [_blocking_line(finding, walled, ctx.root, gap)
                   for finding in blocking]
        if gap:
            review.append("no builder can fix a finding of scope spec")
    # (ORCH-1545 R3): a descoped fix story is said in the release decision's
    # packet, with the finding it was admitted for.
    for story, source in _descoped_findings(ctx.root, ctx.cycle):
        review.append(f"descoped: {story} (admitted for "
                      f"{source or 'an unnamed finding'})")
    # (ORCH-770): the advisory findings an earlier pass raised and no later
    # pass raised again, none of them a fix story's commit has touched at
    # its location — the person who approves the release reads what was
    # found and lost to the verdict's silence. They block nothing and count
    # in no verdict.
    review += _earlier_pass_lines(ctx, unread)
    if standing.get("ok"):
        ctx.measured["proven"] = proven
    # a standing that does not stand proves nothing: proven is unwritten
    # (5.1, WR-survey-build-11) — the packet's review lines say so
    if unverified:
        # the decision's question never says verified over a loop that did
        # not converge: the same digest, ref and choices, other words
        commit = str(ctx.texts.get("commit", ""))
        summary = (f"the cycle is NOT verified at {commit[:12]}: the review "
                   f"loop ended {verdict.get('outcome', '')} "
                   f"({verdict.get('reason', '')}), "
                   f"{len(blocking)} finding(s) block")
        return {"summary": summary, "review": review, "digest": commit,
                "ref": str(ctx.texts.get("ref", ""))}
    return {
        "summary": f"the cycle is verified at {str(ctx.texts.get('commit', ''))[:12]}",
        "review": review,
        "digest": str(ctx.texts.get("commit", "")),
        "ref": str(ctx.texts.get("ref", "")),
    }


def checkpoint_closure(ctx) -> None:
    """``proven`` (the existing property ids of ``standing``) and the
    verdict, where one was read, join the closure (D4). A verification of a
    loop after the first keeps its verdict beside the loops before it, under
    its loop number (ORCH-1364), and its first storing keeps the standing
    top verdict — the first loop's — under ``1`` in the same map, so the
    cycle's rounds can be told (ORCH-2398): the counts of the loop now
    judged read the judged loop's own verdict alone, and the first loop's
    closure — the only closure the base wrote — keeps the shape it always
    had."""
    from .. import verdicts
    from ..cycles import closure_update

    proven = ctx.measured.get("proven")
    verdict = ctx.measured.get("verdict")

    def mutate(record: dict) -> None:
        if proven is not None:
            record["proven"] = list(proven)
        if verdict is not None:
            summary = verdicts.summary(ctx.root, ctx.subject, workflow="verify",
                                       cycle=ctx.cycle)
            if summary is not None:  # no counted pass writes no null verdict
                first = record.get("verdict")
                # a loop past the first stores its summary for the first
                # time: the standing top verdict is the first loop's, kept
                # under its number before it is overwritten
                if (record.get("loop", 1) != 1 and isinstance(first, dict)
                        and not record.get("verdicts")):
                    record["verdicts"] = {"1": first}
                record["verdict"] = summary
                loop = record.get("loop", 1)
                if loop != 1:
                    per_loop = record.setdefault("verdicts", {})
                    if isinstance(per_loop, dict):
                        per_loop[str(loop)] = summary

    closure_update(ctx.root, ctx.cycle, "verify", ctx.subject, mutate)


def _closed_verified_head(root, cycle: str) -> str:
    """The one reading the three loop readers ask — the survey's beginning
    of a loop (:func:`_loop_answer`), the close's stand-down
    (:func:`_closed_at_stored_head`) and the checkpoint's ``done``
    (:func:`answer_done`) — and nothing else asks it (ORCH-1364): the head
    where the judged loop itself closed verified, ``""`` where it did not.
    The closure's state is ``closed``; the stored verdict's outcome is
    ``converged`` — a verdict that is failed, blocked or missing is no such
    close, whatever ``unit_outcome.verdict_closes`` says of it (at the
    release perimeter that rule closes on every blocked verdict: the
    release decision is then the stop and says NOT verified); and the
    close's own fact stands at that verdict's head: the cycle's release
    decision, which every verify close opens bound to the commit it closed
    at (:func:`decision_kind` answers the release kind for every close and
    :func:`close_detail` hands the commit as the decision's digest), carries
    that head as its digest. A verdict a run wrote without closing — a run
    that failed; a verdict that converged while the close held; a run that
    went on where the loop's stamp could not be written or the target could
    not be read — has no release decision bound to its head; a release
    decision that is missing or cannot be read (``StoreError``,
    ``OSError``, ``ValueError``) is no such close. Nothing is written here:
    the closure's ``state``, ``closed`` and ``decision`` stand as the base
    leaves them, the survey does not reopen the closure, the closure takes
    no key beyond those ``since`` knows, and the frame's closure hook
    (:func:`checkpoint_closure`) stands as on ``since``."""
    from ..cycles import closure_read

    closure = closure_read(root, cycle, "verify", "") or {}
    if str(closure.get("state", "")) != "closed":
        return ""
    judged = closure.get("loop", 1)
    if isinstance(judged, int) and not isinstance(judged, bool) and judged > 1:
        # the judged loop's own verdict alone: the closure's top verdict is
        # the close before it, not this loop's fact (ORCH-1364, as the
        # counts read the judged loop's entries alone)
        per_loop = closure.get("verdicts")
        verdict = (per_loop.get(str(judged))
                   if isinstance(per_loop, dict) else None)
        if not isinstance(verdict, dict):
            return ""  # the judged loop has no verdict of its own yet
    else:
        verdict = closure.get("verdict") or {}
    if str(verdict.get("outcome", "")) != "converged":
        return ""
    head = str(verdict.get("head", "") or "")
    if not head:
        return ""
    try:
        from ..decisions import decision_read

        record = decision_read(root, f"release@{cycle}")
    except (StoreError, OSError, ValueError):
        return ""
    if str((record or {}).get("digest", "") or "") != head:
        return ""
    return head


def _closed_at_stored_head(root, cycle: str, commit: str) -> bool:
    """Whether the judged loop itself stands closed verified at this very
    commit (ORCH-1364): the one reading (:func:`_closed_verified_head`) at
    the target's commit — the cycle is verified at it, and the close has
    nothing of its own left to write. The closure's ``state: closed``, the
    first loop's close alone, decides nothing: the close's own fact — the
    release decision bound to the judged loop's stored verdict's head —
    must stand at that head, and the stored verdict a later run wrote
    without closing (a failed run among them) is no such close."""
    return bool(commit) and _closed_verified_head(root, cycle) == commit


def answer_done(ctx) -> bool:
    """ORCH-1364: the frame's own done answer of a run that closed nothing
    (:func:`steps.checkpoint_answer` asks it). The judged loop itself
    closed verified at the target's commit
    (:func:`_closed_at_stored_head`, the one reading) — the run's own
    sentence (the survey's ``verified_at`` in ``config.frame``, the
    script's one sentence) has answered it, and the checkpoint has written
    nothing. Everywhere else the checkpoint answers as the base answers
    (``partial``; ``failed`` under the outcome word; ``blocked`` with the
    decision the stuck rule opens)."""
    from ..gitrun import GitError
    from ...hub import HubError
    from ..worktrees import WorktreeError

    try:
        _branch, commit = _target(ctx.root, ctx.cycle)
    except (GitError, HubError, OSError, WorktreeError, StoreError, ValueError):
        return False
    return _closed_at_stored_head(ctx.root, ctx.cycle, commit)


def _newest_loop(closure: dict) -> int:
    """The highest loop the closure carries (ORCH-1364): its own ``loop``
    stamp, the stamps of the gate rounds, the per-loop verdicts. 1 without
    any — the shape of every closure written before the loop was carried."""
    best = 1
    value = closure.get("loop", 1)
    if isinstance(value, int) and not isinstance(value, bool) and value > best:
        best = value
    for entry in (closure.get("stages") or {}).values():
        if not isinstance(entry, dict):
            continue
        value = entry.get("loop", 1)
        if isinstance(value, int) and not isinstance(value, bool) and value > best:
            best = value
    marks = closure.get("verdicts")
    if isinstance(marks, dict):
        for key in marks:
            try:
                number = int(str(key))
            except ValueError:
                continue
            if number > best:
                best = number
    return best


def _answer_frame(ctx):
    """The ``config.frame`` of the answer the row runs in: the object the
    survey's schema names for the workflow's own values, built by the
    answer step (steps.py) before the answer's rows run. ``None`` where
    the answer carries no frame, so the row writes nothing rather than
    somewhere the script does not read."""
    config = ctx.output.get("config")
    if not isinstance(config, dict):
        return None
    frame = config.get("frame")
    return frame if isinstance(frame, dict) else None


def _open_waits(root, cycle: str) -> list:
    """The cycle's open decisions, by their bare ids, for the run that does
    no work (ORCH-1364): the store's own listing
    (:func:`decisions_list`), each record whose status reads ``open`` — a
    record whose status cannot be read is named, never dropped. The
    survey's ``decisions`` key names the settled ones too; the no-work
    sentence names what waits."""
    from ..decisions import decisions_list

    waits: list = []
    try:
        listed = decisions_list(root, cycle=cycle)
    except (StoreError, OSError, ValueError):
        return waits
    for qualified, record in listed:
        status = record.get("status")
        if isinstance(status, str) and status and status != "open":
            continue
        waits.append(str(qualified).split("@", 1)[0])
    return waits


def _loop_answer(ctx) -> None:
    """ORCH-1364, the survey's beginning of a loop and the verified-at
    answer of a run on a closed unit, in the frame's answer the script
    reads. The row runs in the verify frame alone (the frame's guard, as
    the release facts row's is): every other frame's survey returns at the
    guard and writes nothing — no read of the verify closure, no read of
    the target, no stamp, no key in ``config.frame``, no rounds used set.
    The one reading (:func:`_closed_verified_head`) decides:
    where the judged loop itself closed verified and the target's commit
    differs from that head, this survey begins a loop of its own — the
    closure is stamped with the number one past the newest loop it
    carries, the answer names the loop in ``config.frame`` (``loop``) and
    the count handed at the answer's top is the new loop's own 0 — the cap
    of three rounds is each loop's own. Where the judged loop itself
    closed verified and the target's commit is that head, the run does no
    work and writes nothing: the answer carries the commit
    (``verified_at``) and the open decisions (``waits``) in
    ``config.frame``, and the script answers in one sentence that the
    cycle is verified at that commit and what waits. Where the reading
    does not hold and the closure carries a loop behind the first, that
    loop is continued: the answer names it in ``config.frame`` on every
    run, and the count handed is the survey's own figure for the judged
    loop (the counters row's :func:`verdicts.rounds_used`, which reads the
    judged loop alone), so that the runs of a loop that does not converge
    use up the cap of three: 0, then 1, then 2, then 3 of 3, at which the
    script runs no round. The keys ride ``config.frame`` — the object the
    survey's schema names — because the relay drops an answer's top key
    the schema does not name, and the script must read where the relay
    keeps. A closure whose state is not ``closed`` — no loop is judged —
    and a closed closure that carries no loop behind the first change
    nothing here, and a fault of the reads leaves the run where the base
    leaves it: the close's own rule says what holds."""
    if ctx.frame.workflow != "verify":
        return
    from ..cycles import closure_read, closure_update
    from ..gitrun import GitError
    from ...hub import HubError
    from ..worktrees import WorktreeError

    try:
        closure = closure_read(ctx.root, ctx.cycle, "verify", ctx.subject) or {}
    except (StoreError, OSError, ValueError):
        return
    if str(closure.get("state", "")) != "closed":
        return
    try:
        _branch, commit = _target(ctx.root, ctx.cycle)
    except (GitError, HubError, OSError, WorktreeError, StoreError, ValueError):
        return
    verified = _closed_verified_head(ctx.root, ctx.cycle)
    if verified and commit == verified:
        frame = _answer_frame(ctx)
        if frame is not None:
            frame["verified_at"] = verified
            frame["waits"] = _open_waits(ctx.root, ctx.cycle)
        return
    if verified:
        loop = _newest_loop(closure) + 1

        def stamp(record: dict) -> None:
            record["loop"] = loop

        try:
            closure_update(ctx.root, ctx.cycle, "verify", ctx.subject, stamp)
        except (StoreError, OSError, ValueError):
            return  # no stamp, no new loop: the run proceeds as the base's
        frame = _answer_frame(ctx)
        if frame is not None:
            frame["loop"] = loop
        ctx.output["rounds_used"] = 0  # the new loop's own count: it begins at 0
        return
    judged = closure.get("loop", 1)
    if not isinstance(judged, int) or isinstance(judged, bool) or judged < 2:
        return  # no loop behind the first: the first verification's run
    frame = _answer_frame(ctx)
    if frame is not None:
        frame["loop"] = judged  # the loop is continued, under its own number


ROWS = (
    Row("survey", "answer", "verify_loop", _loop_answer),
)


def _preconditions(ctx) -> None:
    from . import preconditions_step

    preconditions_step(ctx)


FRAME = Frame(
    workflow="verify",
    lock=True,
    options=(),
    preconditions=("picked_cycle_open", "verify_ready"),
    gates=(),
    decision=RELEASE,
    module=sys.modules[__name__],
    steps={("survey", "preconditions"): _preconditions},
)
