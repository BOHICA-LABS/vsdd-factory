"""T-BRANCH's survey rows (plan widen/wave-6/team-delivery.md 3.4; RESOLUTIONS-team.md
P4, P5; T-BRANCH in [[table:team-delivery-checks]]).

``branch`` (survey, after ``begin``, so after the claim row of
``row_team_claims`` by module-name order) is the survey's step for a story
branch: the run's subject in a ``story`` run, else every unit of the cycle,
each ``here`` — or, team use off, ``none`` (no claim store). For each whose
``runs`` cell has the remote asked (:func:`vsdd.delivery.branch.asked`, read
without the network) one listing and one fetch of every listed branch on the
one remote, then the bring-in table per story. The listing, the fetch and, in
``pr`` mode, the fetch of the target branch in the ``answer`` step share the
one remote budget (D33-34): every call gets ``timeout=left(ctx)`` and one
that would get 0 is not made. A listing or fetch that fails, is cut, or has
no time left marks the stories not yet measured ``unread`` — never "nothing
arrived". Each outcome is kept in the attribute ``ctx.team_arrivals``.

``held`` (checkpoint, after ``answer``) makes the run's status ``partial``
while a story of the run is held by another clone (T-WAVE), unless the
checkpoint already answers ``failed``.
"""

from __future__ import annotations

from pathlib import Path

from . import Ctx, Row

__all__: list[str] = []

#: The state of a story the budget could not read (P5): its unit is blocked
#: ``environment`` by ``row_team_blocks``, never "nothing arrived".
UNREAD = "unread"


class _EmptyConfig:
    """Stands in for a configuration that does not load: every name falls
    back to its design default, exactly as a failed load answers."""

    data = {}


_EMPTY_CONFIG = _EmptyConfig()


def _subjects(ctx: Ctx) -> list:
    """The stories the row examines: the run's subject in a ``story`` run,
    else the cycle's units for the frame (3.4) — at a hub, the run's
    member's stories only (``repo``, as the wave's ``units`` step reads
    them), so a member never fetches a story its own checkout does not
    hold."""
    if ctx.frame.workflow == "story":
        return [ctx.subject]
    from .units import cycle_units

    repo = str(getattr(getattr(ctx, "site", None), "name", "") or "")
    return [str(one) for one in cycle_units(ctx.root, ctx.cycle, ctx.frame.workflow,
                                            ctx.subject, repo=repo)]


def _integration_branch(config) -> str:
    """The project's target branch, read from the configuration already
    loaded — the reading :func:`vsdd.state.worktrees.target_head` makes,
    without a second load and without the network."""
    data = getattr(config, "data", config)
    if not isinstance(data, dict):
        return "develop"
    branches = data.get("branches", {})
    return str(branches.get("integration", "develop")) if isinstance(branches, dict) \
        else "develop"


def _remote_of(root, story_branch: str, target: str) -> str:
    """The remote a story branch is looked for on (T-BRANCH): the branch's
    own upstream when it has one — it has none until its first push — else
    the remote of the target branch, the remote every push names."""
    from ...delivery import remote as remote_module
    from ...state.remotes import branch_remote

    name = remote_module.upstream_of(root, story_branch)
    if name:
        return name
    choice = branch_remote(root, target)
    return str(getattr(choice, "remote", "") or "")


def survey_branch(ctx: Ctx) -> None:
    """The ``branch`` row: one listing, one fetch, one budget (P4, P5)."""
    from ...config import ConfigError, load as load_config
    from ...delivery import branch as BR
    from ...delivery import remote as remote_module
    from .. import claims
    from ..cycles import closure_read
    from ..worktrees import branch_name

    root = ctx.root
    arrivals: dict = {}
    ctx.team_arrivals = arrivals
    on = claims.team_on(root)
    # The git reads of a member's story branch run in the member's own
    # checkout when the run names one (hub-state's site): the hub level
    # holds neither the worktree nor the branch's configuration.
    site = getattr(ctx, "site", None)
    git_at = getattr(site, "git", "") if site is not None and getattr(site, "name", "") else ""
    home = Path(git_at) if git_at else None
    cycle = ctx.cycle
    try:
        config = load_config(root / ".factory" / "factory.toml")
    except (ConfigError, OSError, ValueError, TypeError):
        config = _EMPTY_CONFIG
    target = _integration_branch(config)
    asked: list = []
    for story in _subjects(ctx):
        if not story:
            continue
        state = claims.state_of(root, cycle, story)
        wanted = state == "here" if on else state == "none"
        if not wanted:
            continue
        config_branch = branch_name(config, story)
        # The run's cycle's record, never a find across the cycles: beside an
        # open product cycle the hotfix's story would read two records and the
        # find refuses the ambiguity (ORCH-901).
        closure = closure_read(root, cycle, "story", story) or {}
        if not BR.asked(root, closure, config_branch, home=home):
            continue
        remote_name = _remote_of(git_at or root, config_branch, target)
        if remote_name:
            asked.append((story, config_branch, remote_name))
    if not asked:
        return
    if BR.left(ctx) <= 0:
        for story, _branch, _remote_name in asked:
            arrivals[story] = BR.Arrival(UNREAD, [], _unread_detail(), "")
        return
    groups: dict = {}
    for story, config_branch, remote_name in asked:
        groups.setdefault(remote_name, []).append((story, config_branch))
    for remote_name, pairs in groups.items():
        names = [one for _story, one in pairs]
        left = BR.left(ctx)
        if left <= 0:
            _mark_unread(arrivals, pairs)
            continue
        try:
            heads = remote_module.heads(root, remote_name, names, timeout=left,
                                        home=home)
        except remote_module.RemoteError:
            _mark_unread(arrivals, pairs)
            continue
        listed = [one for one in names if heads.get(one)]
        try:
            if listed:
                left = BR.left(ctx)
                if left <= 0:
                    _mark_unread(arrivals, pairs)
                    continue
                remote_module.fetch_many(root, remote_name, listed, timeout=left,
                                         home=home)
        except remote_module.RemoteError:
            _mark_unread(arrivals, pairs)
            continue
        for story, config_branch in pairs:
            deliveries = (closure_read(root, cycle, "story", story) or {}).get("delivery") or {}
            target_branch = str(deliveries.get("branch", "") or "") or target
            arrivals[story] = BR.bring_in(
                root, cycle, story, remote=remote_name,
                fetched=str(heads.get(config_branch, "") or ""),
                target=target_branch, home=home,
            )


def _unread_detail() -> str:
    return ("the story branch could not be read inside the survey's remote "
            "budget; the next survey measures again")


def _mark_unread(arrivals: dict, pairs) -> None:
    from ...delivery import branch as BR

    for story, _branch in pairs:
        if story not in arrivals:
            arrivals[story] = BR.Arrival(UNREAD, [], _unread_detail(), "")


def checkpoint_held(ctx: Ctx) -> None:
    """The ``held`` row: the run's status is ``partial`` while a story of
    the run is held by another clone (T-WAVE), unless ``failed``. Only a
    claim the state reads ``elsewhere`` holds: a story this clone delivered
    has had its claim released (T-RELEASE unlinks it), and reads ``free``
    — the run then answers ``done``, not ``partial``."""
    from .. import claims

    if str(ctx.output.get("status", "") or "") == "failed":
        return
    run = getattr(ctx, "run", {}) or {}
    for story in [str(one) for one in run.get("stories", [])]:
        if claims.state_of(ctx.root, ctx.cycle, story) == "elsewhere":
            ctx.output["status"] = "partial"
            return


ROWS = (
    Row("survey", "begin", "team_delivery_branch", survey_branch),
    Row("checkpoint", "answer", "team_delivery_held", checkpoint_held),
)
