"""The ``verify`` frame (plan widen/wave-3/survey-build.md 3.2, 3.7, D4;
RS P2, P9).

The close is the verdict's at the commit of ``ref`` — a counted verdict
whose head is the commit — with ``GR.standing`` at that commit giving
``proven`` and the packet's lines. On a route whose ``VERIFY_REQUIRED`` is
empty (``trivial``: no review is launched, so no verdict can ever count,
ORDER.md 9.4) the close reads ``GR.standing`` alone: ``ok`` and ``complete``
true and ``out_of_date`` empty, then decision ``release`` opens. The
decision's ``ref`` is the integration branch, its digest the commit.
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
    cycle record carries the key; ORCH-198) — and the required checks."""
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
    first release (ORCH-198), and a maintenance cycle or one a brief
    opened stores no baseline of its own."""
    from .feature import baseline_of

    if not cycle:
        return baseline_of(root)
    from ..cycles import cycle_read

    record = cycle_read(root, cycle) or {}
    return str(record.get("baseline", "") or "") or baseline_of(root)


def scope(ctx) -> str:
    """Delta when the project has a baseline, full when it has none — the
    verify survey measures the difference against it (3.1's path A); in
    the picked open cycle the cycle's stored baseline decides, and the
    standing reading when the cycle stored none."""
    try:
        return "delta" if _cycle_baseline(ctx.root, ctx.cycle) else "full"
    except StoreError as exc:
        raise Stop(f"the baseline cannot be judged: {exc}") from exc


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
    ctx.texts["ref"] = f"refs/heads/{branch}"
    ctx.texts["commit"] = commit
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


def close_detail(ctx) -> dict:
    """The release decision's packet: what stands, what is proven — the
    verification-property registry's ids, with the closures' proven ones;
    each other id named as no entry — and the verdict that did not
    converge (WR-survey-build-11: a property of the registry is proven,
    whether or not an earlier cycle proved it). The decision binds ``ref``
    to the commit."""
    from ..catalogue import entries
    from ..decisions import proven_properties

    standing = ctx.measured.get("standing") or {}
    verdict = ctx.measured.get("verdict")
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
    if verdict is not None and verdict.get("outcome") != "converged":
        review.append(
            "the review loop did not converge: "
            + "; ".join(
                str(finding.get("key", "")) for finding in verdict.get("blocking", [])
            )
        )
    if standing.get("ok"):
        ctx.measured["proven"] = proven
    # a standing that does not stand proves nothing: proven is unwritten
    # (5.1, WR-survey-build-11) — the packet's review lines say so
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
