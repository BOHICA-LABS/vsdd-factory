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
    and ``multi.js`` read."""
    from ...cli.dispatch import Refuse
    from .. import hub as SH
    from ... import hub as vh
    from .steps import config_of

    config = config_of(ctx.root)
    if config is None or not vh.is_hub(config):
        raise Refuse("survey multi runs in a hub: run vsdd init --hub first")
    repos = []
    for row in SH.members(ctx.root, config):
        repos.append(
            {
                "name": row["name"],
                "state": row["state"],
                "stories": _stories(ctx, row["name"]),
                "delivered": _delivered(ctx, row["name"]),
                "part": _part(ctx, row["name"]),
            }
        )
    return {"repos": repos, "order": [row["name"] for row in repos], "due": list(SH.DUE)}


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
    """The checkpoint closes no unit (3.6): the close is the ``multi``
    stage's, built by ``hub-run``. The answer's ``next`` is the built-in
    answer step's, the route's answer at the hub."""
    return False


FRAME = Frame(
    workflow="multi",
    lock=True,
    options=("stage",),
    preconditions=("layout_hub",),
    gates=(),
    decision="",
    module=sys.modules[__name__],
)
