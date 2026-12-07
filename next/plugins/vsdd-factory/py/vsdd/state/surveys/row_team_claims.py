"""The survey frame's claim rows (T-CLAIM; plan widen/wave-4/team-claims.md 3.3).

``claim`` (survey, after ``begin``) takes the run's own scopes in one
``take`` — a run that cannot have them ends with ``Stop``, the lock
released. ``answer`` (survey, after ``answer``) writes ``elsewhere`` and
the ``limits.stories_per_run`` the script's first ``runStories()`` call
reads. ``bind`` and ``release`` (checkpoint, after ``run`` and
``notify``) mark the run's work in flight and release what the checkpoint
closed (T-RELEASE). Each row returns at once with team use off or when
no lock entry names the run (D3): a report-only ``maintain``, ``spike``
and ``discover`` take none.
"""

from __future__ import annotations

from ..store import root_of
from . import Ctx, Row, Stop

__all__ = ["ROWS", "batch", "starts"]

_MEASURED_ELSEWHERE = "team_claims_elsewhere"
_MEASURED_LIMIT = "team_claims_limit"


def _lock_named(root, run: str) -> bool:
    """Whether a lock entry names ``run`` (D3)."""
    from ..locks import lock_entries
    from ..store import StoreCorrupt

    if not run:
        return False
    try:
        entries = lock_entries(root)
    except (StoreCorrupt, OSError, ValueError):
        return False
    return any(entry.get("run", "") == run for entry in entries)


def batch(limits: dict) -> int:
    """N by D33-32's formula, the reserve read from the one home (D5):
    the smaller of ``stories_per_run`` and what the agent budget fits."""
    from ...config import CLOSE_RESERVE

    agents = int(limits.get("agents", 0))
    attempts = int(limits.get("attempts", 0))
    story_agents = int(limits.get("story_agents", 0))
    per_run = int(limits.get("stories_per_run", 0))
    if story_agents <= 0:
        return 0
    fitting = max(0, (agents - attempts - CLOSE_RESERVE) // story_agents)
    return max(0, min(per_run, fitting))


def starts(unit: dict) -> bool:
    """The one predicate the script's first ``runStories()`` filters by
    (3.3, the promise to the Workflows group)."""
    return unit.get("position") != "delivered" and not (
        unit.get("blocked") and unit["blocked"].get("open")
    )


def the_batch(root, cycle: str, ids: list[str], units: list[dict],
              count: int) -> tuple[list[tuple[str, str]], list[dict]]:
    """The batch (D2, finding WR-team-claims-5), one function for both
    rows: the first ``count`` of the built units, in ``cycle_units``'
    order, that are not held elsewhere and ``starts``. ``ids`` is the
    cycle's whole list of stories, ``units`` the built ones among them.

    Answers the batch as ``(story, state)`` pairs in order — the state is
    this clone's at the reading (``free`` or ``here``) — beside the
    ``elsewhere`` entries of every listed story another clone holds,
    wherever that story stands in the order. The claim row takes the
    batch's free stories; the answer row measures its limit in the batch's
    here-prefix, so the two rows never work the batch out from two
    different lists."""
    from .. import claims

    built = {str(unit.get("id", "")): unit for unit in units if unit.get("id")}
    out: list[tuple[str, str]] = []
    elsewhere: list[dict] = []
    for story in ids:
        state = claims.state_of(root, cycle, story)
        if state == "elsewhere":
            claim = claims.read(root, cycle, f"story.{story}") or {}
            elsewhere.append({
                "story": story,
                "holder": str((claim.get("holder") or {}).get("clone", "")),
                "at": str(claim.get("at", "")),
            })
            continue
        unit = built.get(story)
        if unit is None or not starts(unit):
            continue
        if len(out) < count:
            out.append((story, state))
    return out, elsewhere


def _built_units(root, ctx: Ctx, workflow: str, ids: list[str]) -> list[dict]:
    """The cycle's built units, in ``cycle_units``' order (D2: ``starts``
    is judged on the built unit — its ``position`` and ``blocked``). The
    frame's own ``units(ctx)`` is not called here: it admits, and the
    claim precedes the admission."""
    from ..story_unit import build as story_build
    from ..store import StoreCorrupt

    out: list[dict] = []
    for story in ids:
        try:
            unit = story_build(root, ctx.cycle, story)
        except (StoreCorrupt, OSError, ValueError, TypeError, KeyError):
            continue
        if isinstance(unit, dict) and unit.get("id"):
            out.append(unit)
    return out


def _wants(root, ctx: Ctx) -> tuple[list, list, list]:
    """The run's own scopes (3.3): ``(wants, optional, elsewhere)``
    — the cycle and spec claims, and for a batching workflow the batch of
    :func:`the_batch`: the first N built units, in ``cycle_units``' order,
    that are not held elsewhere and ``starts``; of those the free ones
    are taken, the stories another clone holds are listed."""
    from .. import claims
    from ..runs import run_read

    workflow = ctx.frame.workflow
    wants: list = []
    elsewhere: list[dict] = []
    if workflow == "story":
        wants.append((f"story.{ctx.subject}", ctx.cycle))
        return wants, [], elsewhere
    if workflow in claims.TEMPLATES["cycle"].workflows:
        wants.append(("cycle", ctx.cycle))
    spec_wanted = workflow == "spec"
    if not spec_wanted and workflow == "ingest":
        spec_wanted = _ingest_mode_project(ctx)
    if not spec_wanted and workflow != "story":
        record = run_read(root, ctx.run_id) or {}
        spec_wanted = bool(record.get("amendment", False))
    if spec_wanted:
        wants.append(("spec", claims.STANDING))
    optional: list = []
    if workflow in claims.BATCH_WORKFLOWS:
        from .units import cycle_units

        ids = cycle_units(root, ctx.cycle, workflow, ctx.subject)
        limits = dict(ctx.output.get("limits") or {}) or _limits_of(root)
        count = batch(limits)
        built = _built_units(root, ctx, workflow, ids)
        chosen, elsewhere = the_batch(root, ctx.cycle, ids, built, count)
        optional = [(f"story.{story}", ctx.cycle)
                    for story, state in chosen if state == "free"]
    return wants, optional, elsewhere


def _limits_of(root) -> dict:
    from ...config import ConfigError, load as load_config

    try:
        config = load_config(root_of(root) / ".factory" / "factory.toml")
    except (ConfigError, OSError, ValueError, TypeError):
        return {}
    return config.prelude_limits() if config else {}


def _ingest_mode_project(ctx: Ctx) -> bool:
    """Whether the ingest run's frame mode is ``project`` (3.3): the
    frame's own answer, read without running anything."""
    reader = getattr(ctx.module, "frame_config", None)
    if reader is None:
        return False
    try:
        config = reader(ctx) or {}
    except (AttributeError, TypeError, ValueError, KeyError, OSError):
        return False
    return str(config.get("mode", "")) == "project"


def survey_claim(ctx: Ctx) -> None:
    """The ``claim`` row: the run's own scopes, one take, or ``Stop``
    with the holder named (the frame releases the lock). The scopes the
    take lost in the race join ``elsewhere`` (D2: a story lost in the
    race starts nothing)."""
    from .. import claims

    root = ctx.root
    if not claims.team_on(root):
        return
    if not _lock_named(root, ctx.run_id):
        return
    wants, optional, elsewhere = _wants(root, ctx)
    answer = claims.take(
        root, wants, run=ctx.run_id, workflow=ctx.frame.workflow,
        subject=ctx.subject, optional=tuple(optional),
    )
    for entry in answer.get("lost", ()) or ():
        holder = entry.get("holder")
        if isinstance(holder, dict):
            holder = str(holder.get("clone", ""))
        elsewhere.append({
            "story": claims.story_of(str(entry.get("scope", "")))
            or str(entry.get("scope", "")),
            "holder": holder,
            "at": "",
        })
    ctx.measured[_MEASURED_ELSEWHERE] = elsewhere
    ctx.measured[_MEASURED_LIMIT] = None
    # the done step replaces ``ctx.measured`` wholesale (steps.survey_done),
    # so the answer row reads this row's finds from the ctx itself
    ctx._claims_elsewhere = elsewhere
    if not answer.get("ok"):
        # One rule for the join (co-final-product-201-C2-1): the remedy is
        # joined where it is not empty and does not already stand in the
        # error. A take's own refusals then speak once — the sync's
        # fallback remedy is the error itself (state/sync.py::remedy,
        # every state the table does not list), M-HELD's error already
        # frames the person's take, and M-SWITCH ends in its own command —
        # while a true next step is kept (vsdd sync, the push, the cap's
        # status, SPENT_BUDGET_REMEDY on the busy answers).
        message = str(answer.get("error", "the claims were not taken"))
        remedy = str(answer.get("remedy", ""))
        raise Stop(f"{message}{' — ' + remedy if remedy and remedy not in message else ''}")


def survey_answer(ctx: Ctx) -> None:
    """The ``answer`` row: ``elsewhere``, and the limit the script reads
    — the here-prefix of :func:`the_batch`'s batch (D2, D33-32, finding
    WR-team-claims-5): the script starts nothing unclaimed, and never
    more than N."""
    from .. import claims

    root = ctx.root
    elsewhere = getattr(ctx, "_claims_elsewhere", None)
    if elsewhere is None:
        elsewhere = ctx.measured.get(_MEASURED_ELSEWHERE) or []
    if elsewhere:
        ctx.output["elsewhere"] = elsewhere
    units = ctx.output.get("units") or []
    limits = ctx.output.get("limits")
    if not claims.team_on(root):
        # The relay rule: every field the schema knows is printed, and the
        # shipped schema's own description reads "Empty with team use off"
        # — the row writes nothing, the empty object's default stands (D33-5).
        return
    n = batch(dict(limits) if isinstance(limits, dict) else {})
    chosen, _lost = the_batch(
        root, ctx.cycle, [str(unit.get("id", "")) for unit in units], units, n)
    limit = len(chosen)
    for index, (_story, state) in enumerate(chosen):
        if state != "here":
            limit = index
            break
    if isinstance(limits, dict):
        limits["stories_per_run"] = limit
        ctx.measured[_MEASURED_LIMIT] = limit


def checkpoint_bind(ctx: Ctx) -> None:
    """The checkpoint's ``bind`` row: the run's claims stand, its work in
    flight. ``in_flight`` is settled only by the sync row that found
    nothing owed (D6) — never here: a checkpoint runs mid-work, and the
    switch's owing is the sync's to count. The row keeps its D3 gates:
    team use off or no lock entry naming the run, and it returns."""
    from .. import claims

    if not claims.team_on(ctx.root):
        return
    if not _lock_named(ctx.root, ctx.run_id):
        return
    # The run's held claims are read by the checkpoint's own release row
    # below; the in-flight mark is the sync's now (D6).


def checkpoint_release(ctx: Ctx) -> None:
    """The checkpoint's ``release`` row: T-RELEASE for this run's claims;
    the checkpoint's own flush step commits the unlinks."""
    from .. import claims
    from ..claims_sync import release_run

    root = ctx.root
    if not claims.team_on(root):
        return
    if not _lock_named(root, ctx.run_id):
        return
    release_run(root, ctx.run_id)


ROWS = (
    Row("survey", "begin", "team_claims_claim", survey_claim),
    Row("survey", "answer", "team_claims_answer", survey_answer),
    Row("checkpoint", "run", "team_claims_bind", checkpoint_bind),
    Row("checkpoint", "notify", "team_claims_release", checkpoint_release),
)
