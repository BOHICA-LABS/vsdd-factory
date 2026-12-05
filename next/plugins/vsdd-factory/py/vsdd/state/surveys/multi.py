"""The ``multi`` frame (plan widen/wave-4/hub-state.md 3.6; RS P3).

The hub's own survey: its precondition row is ``layout_hub``; its answer's
``config.frame`` reports every member — ``{repos: [{name, state, stories,
delivered, part}], order, due}`` — and its checkpoint closes no unit: the
close is the route's ``multi`` stage's, which ``hub-run`` builds. The
``--stage`` option names a due stage of :data:`vsdd.state.hub.DUE`; until
that table is filled a stage given is refused loudly, never ignored.
"""

from __future__ import annotations

import sys

__all__: list[str] = []

from . import Frame  # noqa: E402
from . import Row  # noqa: E402


def survey_request(ctx) -> None:
    """The ``--stage``, when given, must name a due stage."""
    from ...cli.dispatch import Refuse
    from .. import hub as SH

    stage = str(getattr(ctx.args, "stage", "") or "")
    if not stage:
        return
    if stage not in SH.DUE:
        due = ", ".join(SH.DUE) if SH.DUE else "no stage is due in this build"
        raise Refuse(f"--stage {stage!r} is not a due stage of the hub ({due})")


def frame_config(ctx) -> dict:
    """The members and their standing: the frame the route's ``multi`` stage
    and ``multi.js`` read. ``due`` is the stages whose due row holds, in the
    route's order — a row that raises counts as holding (3.4: a stage that
    cannot measure answers ``True``), never the whole table."""
    from ...cli.dispatch import Refuse
    from .. import hub as SH
    from ... import hub as vh
    from ..store import StoreError
    from .steps import config_of

    config = config_of(ctx.root)
    if config is None or not vh.is_hub(config):
        raise Refuse("survey multi runs in a hub: run vsdd init --hub first")
    repos = []
    for row in SH.members(ctx.root, config):
        repos.append(
            {
                "name": row["name"],
                "path": row["path"],
                "state": row["state"],
                "stories": _stories(ctx, row["name"]),
                "delivered": _delivered(ctx, row["name"]),
                "part": _part(ctx, row["name"]),
            }
        )
    due = []
    for stage in SH.DUE:
        # A row of the due table answers ``True`` itself when it cannot
        # measure (3.4, every row of gates.hubdue): what still rises through
        # it is the store's typed failure, and that counts as holding too.
        try:
            holds = SH.due_row(stage)(ctx.root)
        except StoreError:
            holds = True
        if holds:
            due.append(stage)
    return {"repos": repos, "order": [row["name"] for row in repos], "due": due}


def _stories(ctx, name: str) -> int:
    """The member's open stories of the run's cycle; a fault the units
    cannot read is the answer's named error, and no count (WR-hub-state-16)."""
    from .units import cycle_units
    from ...config import ConfigError
    from ...hub import HubError
    from ..artifacts import ArtifactError
    from ..store import StoreError

    try:
        return len(cycle_units(ctx.root, ctx.cycle, "maintain", "", repo=name))
    except (HubError, ConfigError, ArtifactError, StoreError, OSError) as exc:
        ctx.errors.append(f"member {name}: {exc}")
        return 0


def _delivered(ctx, name: str) -> int:
    """The member's stories of the cycle that hold ``delivery.merged_sha``."""
    from ..cycles import closures_list
    from ..store import StoreError
    from ...config import ConfigError
    from ...hub import HubError
    from ..artifacts import ArtifactError

    try:
        closures = closures_list(ctx.root, ctx.cycle)
    except StoreError as exc:
        ctx.errors.append(f"the story closures cannot be read: {exc}")
        return 0
    count = 0
    for closure in closures:
        if str(closure.get("workflow", "")) != "story":
            continue
        if not (closure.get("delivery") or {}).get("merged_sha"):
            continue
        story = str(closure.get("subject", ""))
        try:
            from .. import hub as SH

            if SH.unit_site(ctx.root, "story", story).name == name:
                count += 1
        except (HubError, ConfigError, ArtifactError, OSError) as exc:
            ctx.errors.append(f"story {story}: {exc}")
            continue
    return count


def _part(ctx, name: str) -> str:
    """The member's part of the open wave: ``closed``, ``open`` or ``""``
    when no wave is open."""
    from ..admission import open_wave
    from ..cycles import closure_read
    from ..store import StoreError

    try:
        wave = open_wave(ctx.root, ctx.cycle)
    except StoreError as exc:
        ctx.errors.append(f"the open wave cannot be read: {exc}")
        return ""
    if not wave:
        return ""
    from ... import hub as vh

    subject = vh.unit_subject(wave, name)
    closure = closure_read(ctx.root, ctx.cycle, "wave", subject)
    if closure is not None and closure.get("state", "") == "closed":
        return "closed"
    return "open"


def close_rule(ctx) -> bool:
    """The close is a measurement (RESOLUTIONS-hub.md P7): the frame closes
    when no row of :data:`vsdd.state.hub.DUE` holds. A row that raises
    counts as holding — the run is not closed with a stage unjudged. The
    rows answer ``True`` themselves when they cannot measure (3.4); the
    store's typed failure rises through and holds the run open."""
    from .. import hub as SH
    from ..store import StoreError

    for stage in SH.DUE:
        try:
            if SH.due_row(stage)(ctx.root):
                return False
        except StoreError:
            return False
    return True


def decision_kind(ctx) -> str:
    """RH P7: ``spec`` when the run record's ``amendment`` is true — the
    run that held the amendment while ``synthesize`` was due — else ``""``:
    a close with no decision. A run the store does not know or cannot read
    (``StoreError``: unknown, ended, busy, corrupt) holds no amendment."""
    from ..runs import run_require
    from ..store import StoreError

    try:
        record = run_require(ctx.root, ctx.run_id)
    except StoreError:
        return ""
    return "spec" if record.get("amendment") else ""


def close_detail(ctx) -> dict:
    """RH P7: :func:`vsdd.state.surveys.ingest.close_detail`, the
    specification's digest and accepted set, with the summary the synthesis
    owes."""
    from . import ingest

    detail = dict(ingest.close_detail(ctx))
    detail["summary"] = (
        "the specification set after the hub's synthesis is ready to approve")
    return detail


def survey_begin(ctx) -> None:
    """The amendment (RH P7), after the built-in begin step when
    ``ctx.run_id`` is set: when the ``synthesize`` row holds and the latest
    ``spec`` decision is stored ``approved``, the run holds the amendment —
    the set is unlocked for this run until it ends
    (:func:`vsdd.state.decisions.amendment_live`). A decision unreadable
    marks nothing (5.1: no amendment mark)."""
    if not str(getattr(ctx, "run_id", "") or ""):
        return
    from .. import hub as SH
    from ..decisions import decision_status, latest_decision
    from ..runs import run_set
    from ..store import StoreError

    try:
        synth = SH.due_row("synthesize")
        if not synth(ctx.root):
            return
        latest = latest_decision(ctx.root, "spec")
        if latest is None:
            return
        if decision_status(ctx.root, latest[0]) != "approved":
            return
        run_set(ctx.root, ctx.run_id, amendment=True)
    except StoreError:
        return  # no amendment mark: the close answers from the measurement


def _multi_idle(ctx) -> None:
    """RH P7: in a ``multi`` run at which no row of :data:`~vsdd.state.hub.DUE`
    holds, a decision of ``ctx.assessed`` whose ``detail.reason`` is
    ``stuck`` is dropped — a run at which nothing is due is not counted
    stuck. A blocked step's decision stays. The row table is read across the
    frames, so the row guards the frame itself."""
    if getattr(getattr(ctx, "frame", None), "workflow", "") != "multi":
        return
    from .. import hub as SH
    from ..store import StoreError

    for stage in SH.DUE:
        # As in close_rule: the row answers ``True`` itself when it cannot
        # measure (3.4); the store's typed failure holds the row open too.
        try:
            if SH.due_row(stage)(ctx.root):
                return
        except StoreError:
            return
    assessed = getattr(ctx, "assessed", None)
    if not isinstance(assessed, dict):
        return
    decision = assessed.get("decision")
    if decision is None:
        return
    detail = decision.get("detail") if isinstance(decision, dict) else {}
    if isinstance(detail, dict) and str(detail.get("reason", "")) == "stuck":
        assessed["decision"] = None


ROWS = (Row("checkpoint", "assess", "multi_idle", _multi_idle),)

FRAME = Frame(
    workflow="multi",
    lock=True,
    options=("stage",),
    preconditions=("layout_hub",),
    gates=(),
    decision="",
    module=sys.modules[__name__],
)
