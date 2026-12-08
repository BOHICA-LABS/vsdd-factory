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
(records/decision.md) — and its digest the commit.
"""

from __future__ import annotations

import sys
from typing import NamedTuple

__all__: list[str] = ["VERIFY_REQUIRED", "Required", "required_checks"]

from ..store import StoreError, StoreRefused  # noqa: E402
from . import Frame  # noqa: E402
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


def _target(root, cycle: str) -> tuple:
    """The target branch and its head — a hotfix cycle's branch at the
    release tag, the integration head otherwise (3.5). At a hub the commit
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

    config = load(root / ".factory" / "factory.toml")
    from ..cycles import cycle_read

    record = cycle_read(root, cycle) or {}
    if record.get("kind", "") == "hotfix":
        return worktrees.target_of(root, config, record)
    if vh.is_hub(config):
        from .. import hub as sh

        return sh.site(root, "", config=config).branch, hub_head(root, config)
    return worktrees.target_head(root, config)


def _bound_ref(root, cycle: str, branch: str) -> str:
    """The ref the release decision binds: the one its digest was measured
    on (records/decision.md). For a hotfix cycle the commit is read from the
    local hotfix branch by ``worktrees.target_of`` and at a hub the branch
    is named unchanged with the hub head as the commit, so both keep
    ``refs/heads/<branch>``; a plain cycle binds the integration branch in
    local delivery and, in pr delivery, the remote-tracking ref the fetch
    made — the remote chosen by ``remotes.branch_remote`` exactly as
    ``worktrees._remote_head`` reads it (the person's own branch is not
    moved). The mode is read as ``target_head`` reads it: the key absent
    means ``pr``."""
    from ... import hub as vh
    from ...config import load
    from .. import worktrees
    from ..cycles import cycle_read

    config = load(root / ".factory" / "factory.toml")
    record = cycle_read(root, cycle) or {}
    if record.get("kind", "") == "hotfix" or vh.is_hub(config):
        return f"refs/heads/{branch}"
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
    stayed away). Failing facts are lines in ``ctx.hold`` (RS P15)."""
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
            verdict = verdicts.verdict(ctx.root, ctx.subject, workflow="verify")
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
    ctx.hold.extend(lines)
    ctx.errors.extend(line for line in lines if line not in ctx.errors)
    return not lines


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
    if unverified:
        try:
            walled = set(verdicts.rebuilt(ctx.root, ctx.subject,
                                          workflow="verify")["walled"])
        except (StoreError, ValueError):
            # a store fault (ruling T3): the unread wall fails closed and
            # every key is walled; any other fault is the checkpoint's path
            # H, which writes no packet (5.1: never a silent default)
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
    verdict, where one was read, join the closure (D4)."""
    from .. import verdicts
    from ..cycles import closure_update

    proven = ctx.measured.get("proven")
    verdict = ctx.measured.get("verdict")

    def mutate(record: dict) -> None:
        if proven is not None:
            record["proven"] = list(proven)
        if verdict is not None:
            summary = verdicts.summary(ctx.root, ctx.subject, workflow="verify")
            if summary is not None:  # no counted pass writes no null verdict
                record["verdict"] = summary

    closure_update(ctx.root, ctx.cycle, "verify", ctx.subject, mutate)


def _preconditions(ctx) -> None:
    from . import preconditions_step

    preconditions_step(ctx)


ROWS = ()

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
