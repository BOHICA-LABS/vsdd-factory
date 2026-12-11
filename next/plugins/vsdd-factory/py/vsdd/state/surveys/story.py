"""The ``story`` frame (plan widen/wave-3/survey-build.md 3.1, 3.2, D1, D8;
RS P3, P9, P15).

The story was the one hand-built survey (``S/survey.py``); it is a frame now,
so a row any unit registers — ``team_sync``, ``flags_fill`` — runs for it
(P1). Its own steps: the story's admission at ``begin``, the re-measure at
``settle`` and the story unit at ``done``; the settlement hold is the row
placed after ``preconditions`` (SP-F4), and the story checkpoint pushes
through :func:`vsdd.state.surveys.push_rows` in the frame's ``push`` step.
The merge decision, the waiver words handed to the script and the directed
unit's open findings are written here: the checkpoint opens ``merge.<story>``
by the states of 5.2, the survey expands each ``walled:<12 hex>`` waiver to
the walled finding's own key (WB-verdicts-rest-2) and carries the open
findings of a directed unit (WB-prelude-7).
"""

from __future__ import annotations

import sys

__all__: list[str] = []

from . import Frame  # noqa: E402
from . import Row  # noqa: E402
from . import Stop  # noqa: E402


def survey_usage(ctx) -> None:
    """The story always takes ``--subject`` (finding S3R-survey-2: a usage
    refusal, not an unmet precondition); a hotfix cycle refuses before the
    marker is read, as the slice's body did (D3: the hotfix opening is
    ``survey-upkeep``'s)."""
    from ...cli.dispatch import Refuse
    from ..cycles import cycle_read
    from . import pick_cycle

    if not ctx.subject:
        raise Refuse("usage: vsdd survey story --subject <story-id>")
    cycle = pick_cycle(ctx.root, ctx.args)
    if cycle and (cycle_read(ctx.root, cycle) or {}).get("kind", "") == "hotfix":
        raise Refuse(
            "a hotfix cycle is not built yet; its stories are cut from "
            "hotfix/<version>, not from the integration head (topics/worktrees.md)"
        )


def _marker_step(ctx) -> None:
    """The marker, and the no-marker answer the story body gave (RS P14;
    WR-survey-build-10): the preconditions are computed even without a
    caller marker — the hooks_alive row unmet — and the refusal lists them."""
    from ..callers import caller
    from ..preconditions import COMMON, check
    from . import Stop
    from . import pick_cycle
    from .steps import route_next

    inv = ctx.inv
    ctx.marker = caller(inv.caller_key or "", project=ctx.root) if inv.caller_key else None
    ctx.output["next"] = route_next(ctx.root)
    if ctx.marker is not None:
        return
    ctx.cycle = pick_cycle(ctx.root, ctx.args)
    ctx.output["preconditions"] = check(
        ctx.root, ctx.frame.workflow, subject=ctx.subject, cycle=ctx.cycle,
        hooks_alive=False, row_names=COMMON + ctx.frame.preconditions,
    )
    raise Stop("no caller marker: the hooks are not active for this session")


def survey_request(ctx) -> None:
    """A story survey reserves nothing here; the step exists so a row of
    another unit can ride before the cycle is picked."""


def survey_flush(ctx) -> None:
    """The delivered story's guard, read here — behind the built-in opening
    flush and ahead of ``begin``, so the run's admission and its claim row
    are never reached for such a story (ORCH-2348). It fires on three
    conditions, each read before the next: team use is on
    (:func:`vsdd.state.claims.team_on`); the story's position is
    ``delivered`` (:func:`vsdd.state.story_unit.position`); and, third, the
    holder's road — the survey goes the base's road whole (the run entered
    again or taken over, the delivery's re-attach, the checkpoint that
    releases the claim) while any of these holds, and takes the checked
    end only when none does: (a) the story's claim is this clone's
    (:func:`vsdd.state.claims.state_of` answers ``here`` — its ``none``
    answers team use off, which the first condition already removed, and
    its ``free`` and ``elsewhere`` leave the road undecided by the claim);
    (b) a story run of this clone on the subject has not ended
    (:func:`vsdd.state.runs.runs_list` with the workflow ``story`` and the
    subject, the record the run enters again or takes over): the lock live
    or stale; (c) a story run of this clone on the subject has ended and
    the story's closure is not closed — a lock freed by hand ends the run
    as a checkpoint ends it, and only the closure tells the two apart
    (:func:`vsdd.state.checkpoint.apply_assessment` closes the closure of
    a delivered story at the checkpoint, a release does not). Reading (c)
    holds only where the closure's delivery record does not name another
    clone (ORCH-2400): where the record's ``state`` is not ``merged`` the
    record does not say who merged — its last write is a later outcome's —
    and the base's road is kept; where it is ``merged``, the clone part of
    the run id the record carries — the first eight characters of the
    delivering clone's id (D33-10) — is held against this clone's own
    (:func:`vsdd.state.claims.clone_id`), and where the two differ the
    survey takes the checked end below; a record that names no clone —
    no ``run``, a run id whose id carries no clone part, this clone's own
    id unreadable — keeps the road as it is here. The guard
    reads the run records where they lie, under ``.factory/local``; the
    claim and the closure are tracked state, which the opening sync can
    have moved. The survey then ends as the
    frame's other checked ends ahead of the run do — ok false, exit 1, an
    empty run id, nothing written — with the sentence a person meets, and
    with the unit at the delivered position, the closure's done stages and
    the route answered as the base's survey of a delivered story answers
    them. A descoped story is out of the window: its position is not
    ``delivered``, and its answer stays the waits step's on a standard
    cycle and ``survey_begin``'s taking-out, behind this hook, on a fast
    route."""
    from ..claims import state_of, team_on
    from ..cycles import closure_read
    from ..runs import runs_list
    from ..story_unit import position
    from .steps import route_next

    if not team_on(ctx.root):
        return
    if position(ctx.root, ctx.cycle, ctx.subject) != "delivered":
        return
    if state_of(ctx.root, ctx.cycle, ctx.subject) == "here":
        return
    own_runs = runs_list(ctx.root, workflow="story", subject=ctx.subject)
    if any(run.get("ended", "") == "" for run in own_runs):
        return
    closure = closure_read(ctx.root, ctx.cycle, "story", ctx.subject) or {}
    own_runs = [] if _another_clones_delivery(closure, ctx.root) else own_runs
    ended_runs = [run for run in own_runs if run.get("ended", "") != ""]
    if ended_runs and closure.get("state", "") != "closed":
        return
    stages = closure.get("stages") or {}
    done = sorted(
        name for name, entry in stages.items()
        if isinstance(entry, dict) and entry.get("state", "") == "done"
    )
    raise Stop(
        f"story {ctx.subject} is delivered: nothing is started for it",
        fields={"units": units(ctx), "done": done,
                "next": route_next(ctx.root)},
    )


def survey_begin(ctx) -> None:
    """The story's admission, after ``run_begin`` took the lock (D1): a
    story in the open wave is admitted by the plan — the closure's
    ``admitted_by`` — never by the run. A failed admission is a checked end:
    the lock is released first, and the answer names the fault. At the
    hook's head, before the admission, the taking-out of a story whose
    blocking decision is stored ``rejected`` stands — behind ``begin`` and
    its lock, so a story taken out admits nothing: no branch, no worktree,
    no delivery fields written to be undone
    (co-final-product-428-r2-C1-1, held by this round's
    ``test_the_taken_out_story_admits_nothing``) — a checked end whose Stop
    releases the lock as the frame's other checked ends do (ORCH-2196 N2),
    on the fast routes alone, which ``waits`` guards (N3), with the answer
    the taking-out has always given (N4); a story no decision blocks falls
    through to the admission."""
    from ..story_unit import unit_decisions

    blocking = unit_decisions(ctx.root, ctx.cycle, ctx.subject)["blocking"]
    if blocking is not None:
        ident = blocking["id"]
        if blocking["status"] == "rejected":
            # the person's answer is settled: the story leaves the cycle by
            # the one rule (surveys/units.py::descope, as the verification's
            # admission calls it) and the survey answers the descope, in the
            # base's own words, with the closure's ``descoped`` naming the
            # decision (co-final-product-418-C2-1, co-final-product-428-C1-1);
            # a taking-out that is kept stops with the kept answer's own
            # sentence, as the admission does. What the taking-out gathered —
            # a worktree the removal could not take (WR-survey-build-14), the
            # dependents' sentence of ORCH-1467 D2 — rides the stop's
            # ``errors`` key, the key the feature survey's close path fills,
            # for the notes step is never reached (co-final-product-428-C1-4,
            # as verify.py::_admit_into_run's kept branch gathers it)
            from ...config import load
            from .units import descope

            answer = descope(ctx.root, ctx.cycle, ctx.subject, blocking,
                             config=load(ctx.root / ".factory" / "factory.toml"))
            if answer.get("state") != "descoped":
                raise Stop(answer.get("error")
                           or f"story {ctx.subject} was kept",
                           fields={"errors": list(ctx.errors)})
            if answer.get("error"):
                ctx.errors.append(answer["error"])
            if answer.get("note"):
                ctx.errors.append(answer["note"])
            raise Stop(f"story {ctx.subject} was descoped by decision {ident}",
                       fields={"errors": list(ctx.errors)})
    from ..admission import AdmissionError, admit
    from ..store import StoreError
    from ..worktrees import WorktreeError

    try:
        admit(ctx.root, cycle=ctx.cycle, story=ctx.subject, run=ctx.run_id,
              admitted_by="plan")
    except (AdmissionError, WorktreeError, StoreError) as exc:
        raise Stop(f"the story could not be admitted: {exc}") from exc


def survey_settle(ctx) -> None:
    """The re-measure (P3REQ-06, plan survey-2.md 3.1 and 3.4): gates whose
    evidence is missing are measured through the registry, with what is left
    of ``--wait``. A pending gate answers the gates' own pending object and
    keeps the run and the lock; failed or unrestorable is a checked end that
    releases the lock first (the frame machine's path H with the run
    forgotten). The taking-out of a story whose blocking decision is stored
    ``rejected`` stands no longer here but at the head of
    :func:`survey_begin` (co-final-product-428-r2-C1-1)."""
    from ...gates.jobs import clamp_wait
    from .. import remeasure
    from ..admission import AdmissionError
    from ..store import StoreError

    try:
        measured = remeasure.settle(
            ctx.root,
            cycle=ctx.cycle,
            story=ctx.subject,
            run=ctx.run_id,
            wait=clamp_wait(ctx.inv.wait),
            retry=ctx.inv.retry_command(),
        )
    except (AdmissionError, StoreError) as exc:
        raise Stop(f"the story could not be admitted: {exc}") from exc
    if measured["state"] == "pending":
        ctx.output = {"ok": True, "state": "pending",
                      "retry": ctx.inv.retry_command()}
        raise Stop("", code=0)
    if measured["state"] in ("failed", "unrestorable"):
        gate = measured.get("gate", "")
        reason = measured.get("error", "") or "the gate failed"
        raise Stop(
            f"the {gate} gate could not be measured again: {reason}"
            if gate else reason
        )
    ctx.measured = measured


def scope(ctx) -> str:
    """``delta`` when the cycle record carries a baseline, else ``full``
    — read through the body's public helper, the one reader of that record
    field. A fault of the read is the build's fault (S3R-survey-C1-1): the
    checked end names it and releases the lock."""
    from ..gitrun import GitError
    from ..store import StoreError
    from ..survey import cycle_record_baseline
    from ..worktrees import WorktreeError

    try:
        return "delta" if cycle_record_baseline(ctx.root, ctx.cycle) else "full"
    except (GitError, OSError, StoreError, ValueError, WorktreeError) as exc:
        raise Stop(f"the survey could not build the story unit: {exc}") from exc


def units(ctx) -> list:
    """The one story unit, valid against the schema: its waiver words
    expanded to the walled findings' keys before the script reads them
    (WB-verdicts-rest-2), and — a directed unit — the open findings the
    script's ``direct`` runs the fix against without a review pass
    (WB-prelude-7). A fault of the build is a checked end that names it and
    releases the lock (finding S3R-survey-C1-1). An ``adoption`` that is no
    object reads as no conflict and is named in the notes (5.1)."""
    from ..cycles import closure_read
    from ..gitrun import GitError
    from ..store import StoreError
    from ..story_unit import build
    from ..worktrees import WorktreeError

    try:
        unit = build(ctx.root, ctx.cycle, ctx.subject, note_unrecorded=ctx.run_id)
    except Stop:
        raise
    except (GitError, OSError, StoreError, ValueError, WorktreeError) as exc:
        raise Stop(f"the survey could not build the story unit: {exc}") from exc
    adoption = (closure_read(ctx.root, ctx.cycle, "story", ctx.subject) or {}).get(
        "adoption", None)
    if adoption is not None and not isinstance(adoption, dict):
        ctx.errors.append(
            f"story {ctx.subject}'s adoption is no object: no conflict is read from it"
        )
    unit["waived"] = _expand_waived(ctx.root, ctx.subject, unit["waived"])
    unit["open_findings"] = _open_findings(ctx.root, ctx.subject)
    return [unit]


def _story_done(ctx) -> None:
    """The closure's done entries (3.1; WR-survey-build-10): the story's
    stored stage entries — not the run's step-record stage names, which an
    earlier run's records put in. Named apart from the machine's hook
    ``survey_done``, which would run the step a second time
    (WR-survey-build-27)."""
    from ..cycles import closure_read

    closure = closure_read(ctx.root, ctx.cycle, "story", ctx.subject) or {}
    stages = closure.get("stages") or {}
    done = sorted(
        name for name, entry in stages.items()
        if isinstance(entry, dict) and entry.get("state", "") == "done"
    )
    ctx.measured = {"done": done}
    ctx.output["_done"] = done


def spikes_used(ctx) -> int:
    """Path A prints the unit's spike count (3.1; WR-survey-build-16)."""
    from .units import spikes_used as count

    return count(ctx.root, ctx.cycle, "story", ctx.subject)


def _expand_waived(root, story: str, waived: list) -> list:
    """R1 of the waiver rule at the survey: each word
    ``^walled:<12 hex>$`` becomes the walled finding's own key, so the
    script's ``judge`` reads a waived walled finding as advisory. Words that
    hash to no walled finding of the unit stand as they are."""
    import re

    from ..store import StoreRefused
    from ..verdicts import rebuilt, walled_key

    keys: dict = {}
    try:
        for key in rebuilt(root, story)["walled"]:
            keys[walled_key(key)] = key
    except StoreRefused:  # no verdict, no walled findings: the words stand
        return list(waived)
    # a corrupt record rises: path H names it (5.1, WR-survey-build-18)
    out: list = []
    for word in waived:
        matched = re.fullmatch(r"walled:([0-9a-f]{12})", str(word))
        out.append(keys[word] if matched and word in keys else word)
    return out


def _open_findings(root, story: str) -> list:
    """The stored verdict's open findings, masked for a walled finding as
    every packet is; ``[]`` when no verdict is stored. A corrupt record
    rises — the checked end names it (5.1, WR-survey-build-18)."""
    from ..store import StoreRefused
    from ..verdicts import public_verdict

    try:
        return list(public_verdict(root, story)["blocking"])
    except StoreRefused:  # no verdict is no open finding
        return []


def _run_step(ctx) -> None:
    """The story's run step (WR-survey-build-9): the run record is read and
    validated as the machine's built-in does, the ``--subject`` is checked
    first — a mismatch on an ended run too is the usage refusal, exit 2 —
    and an ended run answers the story statuses of ``_status``, not the
    frame's closed-status reading."""
    from ...cli.dispatch import Refuse
    from ..checkpoint import _delivered, _status
    from ..runs import run_read
    from ..store import StoreError
    from .steps import route_next

    try:
        record = run_read(ctx.root, ctx.run_id)
    except StoreError as exc:
        raise Refuse(f"no run {ctx.run_id!r}: {exc}") from exc
    if record is None:
        raise Refuse(f"no run {ctx.run_id!r}")
    if record.get("workflow", "") != ctx.frame.workflow:
        raise Refuse(
            f"run {ctx.run_id!r} is a {record.get('workflow', '')!r} run, "
            f"not {ctx.frame.workflow!r}"
        )
    ctx.cycle = str(record.get("cycle", "") or "")
    ctx.subject = str(record.get("subject", "") or "")
    ctx.run = record
    run_check(ctx)  # the --subject is checked first (WR-survey-build-9)
    if record.get("ended", ""):
        outcome = str(getattr(ctx.args, "outcome", "") or "")
        stories = [str(story) for story in record.get("stories", [])]
        delivered = [_delivered(ctx.root, ctx.cycle, story) for story in stories]
        raise Stop("", code=0, fields={
            "ok": True,
            "error": "",
            "status": _status(outcome, stories, delivered, ctx.root, ctx.cycle),
            "progress": False,
            "decisions": [],
            "next": route_next(ctx.root),
        })


def _assess_none(ctx) -> None:
    """The story's units are assessed per story by the child-stories row;
    the frame has no unit of its own (the built-in assess is suppressed)."""


def _decide_none(ctx) -> None:
    """The child-stories row opens what the records support, one decision
    per story; the frame itself decides nothing."""


def _closure_none(ctx) -> None:
    """The story's closures the child-stories row wrote; the story body
    wrote no frame-level closure and drops no frame evidence."""


def answer(ctx) -> None:
    """The story's answer (3.2): the statuses of ``_status`` — ``done`` when
    every story of the run is delivered, ``needs_human`` while one has an
    open ``merge`` — the run's decisions, the story ``progress``, and the
    route."""
    from ..checkpoint import _delivered, _status
    from ..steps import run_has_steps
    from .steps import route_next

    outcome = str(getattr(ctx.args, "outcome", "") or "")
    record = getattr(ctx, "run", {}) or {}
    stories = [str(story) for story in record.get("stories", [])]
    delivered = [_delivered(ctx.root, ctx.cycle, story) for story in stories]
    ctx.output["status"] = _status(outcome, stories, delivered, ctx.root, ctx.cycle)
    if getattr(ctx, "child_progress", False) or run_has_steps(ctx.root, ctx.run_id):
        ctx.output["progress"] = True
    if ctx.errors:
        ctx.output["error"] = "; ".join(ctx.errors)
        ctx.output["ok"] = False
    else:
        ctx.output["ok"] = True
    ctx.output["decisions"] = [
        {"id": str(one.get("id", "")), "kind": str(one.get("kind", "")),
         "summary": str(one.get("summary", ""))}
        for one in ctx.opened
    ]
    ctx.output["next"] = route_next(ctx.root)


def hold_words(root, held: dict) -> str:
    """The one wording of a story's hold (P3OPS-14 part 2; SP-F4), at its
    one home (co-final-product-428-C1-3): the story survey's settlement
    row (:func:`settle_hold`), the verify_ready clause
    (:func:`state.preconditions._open_story_clause`) and the gate's and the
    release frame's close's way-out line
    (:func:`state.surveys.verify._story_way_out`) all word the same hold
    with these sentences — a spike hold names the spike and the command
    that opens it with its mission, an amendment hold the amendment
    request and the feature survey's amend step. ``held`` is the hold the
    readers report (:func:`settle.hold`, :func:`settle.held_by`) — the
    keys ``request`` and ``spike`` among them; the sentences here are the
    predicates': what a hold ``held_by`` reports is worded as what a hold
    ``hold`` would answer."""
    from ..requests import request_read
    from ..store import StoreError

    if held.get("spike"):
        mission = ""
        try:
            record = request_read(root, held["request"])
        except StoreError:  # the mission is decoration (5.4)
            record = None
        if record is not None:
            mission = _spike_mission(str(record.get("body", "")))
        return (f"waits on spike {held['spike']}: "
                f"/vsdd-factory:spike open {held['spike']} -- {mission}")
    return (f"waits on amendment {held.get('request', '')}: "
            f"/vsdd-factory:feature --amend")


def settle_hold(ctx) -> None:
    """The settlement hold (P3OPS-14 part 2; SP-F4) — the row placed after
    ``preconditions``: a story an active spike or amendment request holds
    waits on it (M3's answer, remedy with the mission), worded by the one
    home of the hold's words (:func:`hold_words`,
    co-final-product-428-C1-3)."""
    from ..store import StoreError, StoreRefused
    from .settle import hold

    if not ctx.cycle or not ctx.subject:
        return
    try:
        held = hold(ctx.root, ctx.cycle, ctx.subject)
    except StoreRefused as exc:
        # A reconcile that cannot complete carries a refusal of the mint, not
        # a read that failed: named as what it is (WR-team-mint-8).
        raise Stop(f"the story's requests are refused: {exc}") from exc  # kept typed
    except StoreError as exc:  # 5.1: exit 1 naming the file, never a raise
        raise Stop(f"the story's requests cannot be read: {exc}") from exc  # kept typed
    if not held:
        return
    raise Stop(f"story {ctx.subject} {hold_words(ctx.root, held)}")


def _spike_mission(body: str) -> str:
    """The mission M3 hands the spike (WR-survey-story-6): the request
    body's first line after the header that carries text, cut to 120
    characters, on one line, never run (5.4)."""
    for line in body.split("\n")[1:]:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        return line[:120]
    return ""




def _preconditions(ctx) -> None:
    """The story's rows; and the hotfix-cycle refusal (D3: the hotfix
    opening is ``survey-upkeep``'s — until it lands the story survey refuses
    a hotfix cycle out loud, exit 2, as the slice's body did)."""
    from ...cli.dispatch import Refuse
    from ..cycles import cycle_read
    from . import pick_cycle, preconditions_step

    cycle = pick_cycle(ctx.root, ctx.args)
    if cycle and (cycle_read(ctx.root, cycle) or {}).get("kind", "") == "hotfix":
        raise Refuse(
            "a hotfix cycle is not built yet; its stories are cut from "
            "hotfix/<version>, not from the integration head (topics/worktrees.md)"
        )
    preconditions_step(ctx, stale_reopen=True)


def _fast_route(ctx) -> bool:
    """True off the standard product or feature cycle (ORCH-2196 N3): the
    one reading :func:`state.surveys.verify.fast_route` makes of the
    cycle's record, the predicate shared with the way-out helper and the
    verify-ready row (co-final-product-428-r2-C1-2, the five shapes held
    equal by this round's shapes test)."""
    from ..cycles import cycle_read
    from .verify import fast_route

    return fast_route(cycle_read(ctx.root, ctx.cycle) or {})


def _story_waits(ctx) -> None:
    """The story's own wait line (D6, M1, M6): a story whose blocking
    decision is stored ``rejected`` is taken out of the cycle by the one
    taking-out rule the verification's admission uses — on a fast route
    behind ``begin`` (:func:`survey_begin`, under the run's lock;
    ORCH-2196 N2/N3), on a standard product or feature cycle answered here
    as the base answers it, nothing written, for the verification's first
    step takes the story out; an open one waits on the person, the remedy
    naming the decide line and the packet. On a fast route a story the
    closure already reads descoped by that decision — the first typing's
    taking-out left nothing undone — is answered here with the first
    typing's sentence and nothing written again (ORCH-2259, ORCH-2294)."""
    from ..cycles import cycle_dir
    from ..story_unit import unit_decisions

    blocking = unit_decisions(ctx.root, ctx.cycle, ctx.subject)["blocking"]
    if blocking is None:
        return
    ident = blocking["id"]
    if blocking["status"] == "rejected":
        if _fast_route(ctx):
            # ORCH-2259: where the first typing of the story's own run took
            # the story out whole, the run typed again answers the first
            # typing's sentence and writes nothing again — no run begun, no
            # lock taken, the closure's bytes the same, the host not asked.
            # The answer stands only where the taking-out left nothing
            # undone (ORCH-2294): while the story's worktree stands
            # (state/worktrees.py::story_path) the taking-out runs again
            # behind ``begin``, under the run's lock, as on the base — it
            # says the removal's refusal again, or removes the worktree
            # where it now can — and the answer's errors carry the
            # dependents sentence the first typing's carried, composed
            # again for the road survey by surveys/units.py::
            # dependents_sentence, a read that writes nothing.
            from ..cycles import closure_read
            from ..worktrees import story_path as story_tree
            from .units import dependents_sentence

            closure = closure_read(ctx.root, ctx.cycle, "story",
                                   ctx.subject) or {}
            qual_id = str(blocking.get("id", "") or "")
            if "@" not in qual_id and blocking.get("kind"):
                qual_id = f"{blocking.get('kind', '')}.{ctx.subject}"
            qual = qual_id if "@" in qual_id else f"{qual_id}@{ctx.cycle}"
            if closure.get("descoped") == qual and not story_tree(
                    ctx.root, ctx.subject).exists():
                sentence = dependents_sentence(ctx.root, str(ctx.cycle),
                                               ctx.subject, road="survey")
                raise Stop(f"story {ctx.subject} was descoped by decision "
                           f"{blocking['id']}",
                           fields={"errors": [sentence] if sentence else []})
            # the fast route's taking-out stands behind ``begin``, under
            # the run's lock (ORCH-2196 N2); this step writes nothing
            return
        # a standard product or feature cycle: the verification's first
        # step takes the story out, so the story stands descoped to this
        # survey — the base's own answer, nothing written (N3)
        raise Stop(f"story {ctx.subject} was descoped by decision {ident}")
    if blocking["status"] == "open":
        packet = cycle_dir(ctx.root, ctx.cycle) / "decisions" / f"{ident}.md"
        raise Stop(
            f"story {ctx.subject} waits on decision {ident}: settle it with "
            f"`vsdd decide {ident} <choice> [key=value ...] [-- note]`; "
            f"the packet is {packet}",
            fields={"decisions": [ident]},
        )


def count_agents(ctx) -> None:
    """D18: the run's agent count is the number of its step records, set
    before the release ends the run. A store refusal is cosmetic; a corrupt
    record rises to the machine's path H (5.1, WR-survey-build-18)."""
    from ..runs import run_set
    from ..steps import steps_list
    from ..store import StoreRefused

    try:
        run_set(ctx.root, ctx.run_id, agents=len(steps_list(ctx.root, ctx.run_id)))
    except StoreRefused:  # the count is cosmetic next to the release
        pass


def run_check(ctx) -> None:
    """The run record carries the run's subject; a ``--subject`` that names
    another is a usage refusal (3.2)."""
    from ...cli.dispatch import Refuse

    subject = str(getattr(ctx.args, "subject", "") or "")
    run = getattr(ctx, "run", {}) or {}
    if subject and str(run.get("subject", "")) != subject:
        raise Refuse(
            f"run {ctx.run_id!r} carries subject {run.get('subject', '')!r}, "
            f"not {subject!r}"
        )


def note_hand_commits(ctx) -> None:
    """The row after ``begin`` (ORCH-626): in the call that begins the
    story's own run, the commits on its branch that no step of the story
    recorded are written into the closure's hand commits — after the claim
    and T-BRANCH's bring-in rows, before ``settle`` measures the story
    again — so a first call that answers pending has written, and the same
    command run again finds the entries (widen-hand-commits-r1-C2-1). A row
    runs after its step in every frame's survey: the story's alone writes
    here; a wave writes at its admission, a fast route and a maintain run
    through ``build``'s keyword. Never raises (``HC.note_at_begin``)."""
    if ctx.frame.workflow != "story":
        return
    from .. import handcommits as HC

    HC.note_at_begin(ctx.root, ctx.cycle, ctx.subject, ctx.run_id)


FRAME = Frame(
    workflow="story",
    lock=True,
    options=("subject",),
    preconditions=("spec_approved", "story_admitted", "dependencies_delivered",
                   "commands_configured"),
    gates=(),
    decision="",
    module=sys.modules[__name__],
    steps={
        ("survey", "marker"): _marker_step,
        ("survey", "preconditions"): _preconditions,
        ("survey", "waits"): _story_waits,
        ("survey", "done"): _story_done,
        ("checkpoint", "run"): _run_step,
        ("checkpoint", "assess"): _assess_none,
        ("checkpoint", "decide"): _decide_none,
        ("checkpoint", "closure"): _closure_none,
        ("checkpoint", "answer"): answer,
    },
)


ROWS = (
    Row("survey", "preconditions", "settlement", settle_hold),
    Row("checkpoint", "flush", "story_agents", count_agents),
    Row("survey", "begin", "unrecorded_hand_commits", note_hand_commits),
)


def _delivery_clone(delivery) -> str:
    """The clone part of the run id a closure's delivery record names
    (D33-10: ``state/runs.py::_new_id`` sets the first eight characters
    of the delivering clone's id between the minute and the suffix),
    ``""`` where the record names no clone — no ``run``, or a run id that
    carries no clone part (a run begun where the clone held no clone
    record)."""
    try:
        parts = str(delivery.get("run", "") or "").split("-")
    except AttributeError:
        return ""
    if len(parts) < 5:
        return ""
    return "-".join(parts[3:-1])


def _another_clones_delivery(closure, root) -> bool:
    """Whether the closure's delivery record names another clone: the
    story survey's reading (c) holds only where it does not (ORCH-2400).
    The record's ``run`` is a run id, and the clone part it carries is
    held against the first eight characters of this clone's own id
    (:func:`vsdd.state.claims.clone_id`); where the two differ the
    delivery is another clone's. A record whose ``state`` is not
    ``merged`` does not say who merged, and keeps the base's road: the
    merge's own write is the one that leaves ``merged`` beside its run,
    and a later outcome remembered over a record writes its own ``run``
    beside its own state — never ``merged`` — in one mutation, so a state
    other than ``merged`` names the last outcome, not the merge, and the
    helper answers False there. The run records are not asked whose the
    delivery is — a delivery can stand under a later run of the clone,
    and the records under ``.factory/local`` are pruned — the id's clone
    part needs none of them."""
    from ..claims import clone_id

    delivered_by = _delivery_clone(closure.get("delivery"))
    if not delivered_by:
        return False  # a record that names no clone keeps today's road
    own = clone_id(root)[:8]
    if not own:
        return False
    if (closure.get("delivery") or {}).get("state", "") != "merged":
        return False  # a later outcome's write does not say who merged
    return delivered_by != own
