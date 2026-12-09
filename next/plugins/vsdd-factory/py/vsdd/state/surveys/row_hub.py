"""The hub's rows of the frame machine (plan widen/wave-4/hub-state.md 3.6;
RS P3). Loaded with the package like every row module: ``ROWS`` registers

- ``hub_usage`` after ``usage``: only the arguments are refused here, exit 2
  (M1, M3, M5, M6, M9), and ``ctx.site`` and ``ctx.scopes`` are set — or the
  site's fault kept as ``ctx.site_fault`` for the next row;
- ``hub_wave_subject`` after ``request``: at a member the ``wave`` run's
  subject is the member's part ``W-NN.<repo>`` (D4, WR-hub-state-1);
- ``hub_site`` after ``marker``, so behind ``shipped_script``: the kept fault
  becomes a ``Stop``, exit 1 (M2, M4), and a hub-level survey with a member
  not cloned stops with M4;
- ``hub_join`` after ``begin``: the rest of a hub-level run's scopes join
  under the run (D5), with the release on a refusal (5.2);
- ``hub_reopen_taken`` after ``begin``: the member whose standing ``ingest``
  closure reads closed with no record behind it has it reopened once the
  run is open, before the take writes its record (the r3 ruling (T2));
- ``hub_answer`` after ``answer``: the member's ``project_dir`` and head;
- ``hub_cross_hold`` after the checkpoint's ``assess``: the ``feature`` close
  is held while a repository of the closure's ``cross_repo`` list has no
  admitted story.

Of the rows after ``usage`` this one runs before ``judge`` (modules by name).
"""

from __future__ import annotations

from . import Row
from ...cli.dispatch import Refuse

__all__: list[str] = []

#: The frames one member runs alone; at a hub each needs ``--repo`` (M3).
_MEMBER_FRAMES = ("wave", "maintain")

#: The frames that run once, at the hub level; at a hub ``--repo`` is M9.
_ONCE_FRAMES = ("verify", "release", "spec", "plan", "feature", "discover")


def hub_usage(ctx) -> None:
    """The hub's arguments, before anything is read. A refusal is the
    dispatcher's ``Refuse``, exit 2: with ``--json`` the failure object,
    ``ok`` false, the M-text in ``error`` (plan P8; the wave seam's
    ``test_survey_wave_refuses_repo_in_a_single_project`` reads it so). The
    take's reopen of a member closure that is closed without its record is
    not made in the usage row but by ``hub_reopen_taken`` after ``begin``,
    once the run is open and before the take writes its record."""
    from ... import hub as vh
    from .. import hub as sh
    from .steps import config_of

    repo = str(getattr(ctx.args, "repo", "") or "")
    config = config_of(ctx.root)
    if config is None:  # a corrupt factory.toml: the base's own rows speak
        ctx.site = None
        ctx.site_fault = None
        ctx.scopes = ()
        return
    if not vh.is_hub(config):
        if repo:
            raise Refuse(f"--repo {repo}: this project is not a hub")
        _built(ctx, sh.site(ctx.root, ""))
        return
    if ctx.frame.workflow == "story":
        # the story's own repo governs; a given --repo must equal it
        story_repo = _story_repo_refuse(ctx, repo)
        if story_repo is None:
            return  # the story's fault waits for hub_site
        _try_site(ctx, sh, lambda: sh.site(ctx.root, story_repo))
        return
    if not repo:
        if ctx.frame.workflow in _MEMBER_FRAMES:
            member_list = ", ".join(vh.names(config))
            raise Refuse(
                f"survey {ctx.frame.workflow} at a hub needs --repo <name> "
                f"(members: {member_list})"
            )
        _try_site(ctx, sh, lambda: sh.site(ctx.root, ""))
        return
    if ctx.frame.workflow in _ONCE_FRAMES:
        raise Refuse(
            f"survey {ctx.frame.workflow} runs once at the hub: run it without --repo"
        )
    if ctx.frame.workflow == "ingest":
        # (K6): the one reader decides "its baseline stands" — a member
        # baselined by an import holds its baseline here too, so no command
        # the route or the survey prints is refused when it is typed. A
        # repo the hub's file does not name keeps the base's own refusal
        # road (the unknown-repo M5 sentence below).
        from .ingest import members_without_baseline

        if repo in vh.names(config):
            if repo not in members_without_baseline(ctx.root, config):
                raise Refuse(_baselined_refusal(ctx, repo))
        _try_site(ctx, sh, lambda: sh.site(ctx.root, repo))
        _member_subject(ctx)
        _set_amendment(ctx)
        return
    _try_site(ctx, sh, lambda: sh.site(ctx.root, repo))


def hub_reopen_taken(ctx) -> None:
    """The pass co-final-product-298-r2-2's reopen, moved behind the run's
    open by the r3 ruling (T2) of co-final-product-298-r2-C2-1: a survey
    whose earlier rows refuse — the site's fault, the amendment's stop,
    the preconditions, the waits — writes nothing, as on the base. Where
    the member's standing ``ingest`` closure reads closed with no record
    behind it (the one reader names the member), the closure is reopened
    here, once the run is open and the lock is held, before the take
    writes its record, so that only the member's own close baselines it.
    An unreadable store keeps today's road (the run opens as it would
    have)."""
    from ... import hub as vh
    from .ingest import members_without_baseline
    from .steps import config_of

    if ctx.frame.workflow != "ingest":
        return
    repo = str(getattr(ctx.args, "repo", "") or "")
    if not repo:
        return
    config = config_of(ctx.root)
    if config is None or not vh.is_hub(config):
        return
    if repo in vh.names(config) and repo in members_without_baseline(
            ctx.root, config):
        _reopen_taken_closure(ctx, repo)


def _reopen_taken_closure(ctx, repo: str) -> None:
    """The pass co-final-product-298-r2-2's reopen: the member's standing
    ``ingest`` closure reads closed while the one reader names the member
    (so no record stands behind it), and the run about to open would
    otherwise write its record under a closed closure — the member counted
    baselined without its review. The closure's ``state`` is read open
    once the run is open and the lock is held, before the take writes its
    record; an unreadable store keeps today's road (the run opens as it
    would have)."""
    from ..cycles import STANDING, closure_read, closure_update
    from ..store import StoreError

    def _reopen(record: dict) -> None:
        record["state"] = "open"
        record.pop("closed", None)
        record.pop("decision", None)

    try:
        standing = closure_read(ctx.root, STANDING, "ingest", repo)
        if standing is None or str(standing.get("state", "")) != "closed":
            return
        closure_update(ctx.root, STANDING, "ingest", repo, _reopen)
    except StoreError:
        return


def _member_subject(ctx) -> None:
    """A member's ingest run and closure are keyed by the member's name
    (D4: a baseline is ``ingest.<repo>``; WR-hub-state-C1-2). The frame's
    ``_is_reference`` keeps the mode: a subject naming an entry is that
    member's project run, never a reference."""
    site = getattr(ctx, "site", None)
    if site is None or not site.name or ctx.subject:
        return
    ctx.subject = site.name
    ctx.output["subject"] = ctx.subject


def _baselined_refusal(ctx, repo: str) -> str:
    """M2's one sentence (the round co-final-product-298's): where the
    specification is not approved it stands byte for byte as the base gave
    it; where it is approved, the remedy names the run the gate would
    refuse no more — the hub-level ingest — and says the step that works,
    the members the one reader (:func:`vsdd.state.surveys.ingest.
    members_without_baseline`) names."""
    from ..decisions import spec_approved
    from ..store import StoreError
    from .ingest import members_without_baseline
    from .steps import config_of

    head = f"--repo {repo}: its baseline stands"
    try:
        approved, _detail = spec_approved(ctx.root)
    except StoreError:
        approved = False
    if not approved:
        return (head + "; ingest runs once at a member: "
                "run survey ingest without --repo")
    waiting = members_without_baseline(ctx.root, config_of(ctx.root))
    if not waiting:
        return (head + "; the specification is approved: a hub-level ingest "
                "cannot be measured now; every member holds its baseline: "
                "the hub's route answers the next stage")
    commands = ", ".join(f"vsdd survey ingest --repo {name}"
                         for name in waiting)
    return (head + "; the specification is approved: a hub-level ingest "
            "cannot be measured now; ingest each member that holds no "
            "baseline by its own run: " + commands)


def _set_amendment(ctx) -> None:
    """3.6: with the specification approved, the ingest run holds the
    amendment — the member's baseline amends the approved specification's
    one (WR-hub-state-4). The run record carries it; the artifact lock's
    relaxation reads it. (N2)'s third world (ORCH-1473, the round
    co-final-product-298's): a member's run that would hold no amendment
    where one is owed cannot end — the gate refuses it after its whole
    analysis — and is refused here, before the run opens, the sentence
    saying which."""
    from ..decisions import spec_approved
    from ..store import StoreError
    from . import Stop

    try:
        approved, _detail = spec_approved(ctx.root)
    except StoreError as exc:
        repo = str(getattr(getattr(ctx, "site", None), "name", "") or "")
        raise Stop(
            f"--repo {repo}: the specification's approved state cannot be "
            f"read ({exc}); the run would hold no amendment where one is "
            "owed and could not end"
        ) from exc
    ctx.amendment = bool(approved)


def _built(ctx, site) -> None:
    """The site built without a fault; the scopes follow it — none for a
    lock-free frame (D11; 3.6: none for ``spike``), the site's for a
    locking one (WR-hub-state-3)."""
    from .. import hub as sh

    ctx.site = site
    ctx.site_fault = None
    if not ctx.frame.lock:
        ctx.scopes = ()
        return
    ctx.scopes = sh.scopes(ctx.root, site, branch=_hotfix_branch(ctx))


def _story_repo_refuse(ctx, given: str) -> str | None:
    """The story's own ``repo``: the one a given ``--repo`` must equal."""
    from ...cli.dispatch import Refuse
    from ...config import ConfigError
    from ...hub import HubError
    from .. import hub as sh
    from ..artifacts import ArtifactError

    try:
        owned = sh.unit_site(ctx.root, "story", ctx.subject)
    except (HubError, ConfigError, ArtifactError, OSError) as exc:
        ctx.site = None
        ctx.site_fault = exc
        ctx.scopes = ()
        return None  # the fault surfaces at hub_site, exit 1
    if given and owned.name != given:
        raise Refuse(
            f"--repo {given}: story {ctx.subject} runs in {owned.name or 'the hub'}: "
            f"run survey story --subject {ctx.subject} without --repo"
        )
    return owned.name


def _try_site(ctx, sh, build) -> None:
    """Build the site, or keep its fault for ``hub_site``. Argument faults
    (M5, M6) are the dispatcher's; the rest wait for the marker (M2, M4)."""
    from ... import hub as vh
    from ...cli.dispatch import Refuse

    try:
        _built(ctx, build())
    except vh.HubError as exc:
        if exc.code in ("bad_name", "unknown_repo", "not_hub"):
            raise Refuse(exc.message) from exc
        ctx.site = None
        ctx.site_fault = exc
        ctx.scopes = ()


def _hotfix_branch(ctx) -> str:
    """The branch of a hotfix cycle's scopes, as the base's ``_lock_scope``
    read it; the frames of the standing cycle only."""
    if ctx.frame.workflow in ("spec", "plan", "feature"):
        return ""
    from ..cycles import STANDING, cycle_read
    from ..worktrees import WorktreeError, hotfix_branch

    record = cycle_read(ctx.root, STANDING) or {}
    if str(record.get("kind", "")) != "hotfix":
        return ""
    try:
        return hotfix_branch(str(record.get("id", "")))
    except ValueError as exc:
        raise WorktreeError("hotfix_id", str(exc)) from exc


def hub_site(ctx) -> None:
    """The site's fault, behind ``shipped_script``: exit 1, nothing written.
    A hub-level survey with a member not cloned stops here too (5.1's M4
    row, WR-hub-state-16): the answer would measure a member that is not
    there."""
    from . import Stop
    from .steps import config_of

    fault = getattr(ctx, "site_fault", None)
    if fault is not None:
        raise Stop(str(getattr(fault, "message", fault)))
    site = getattr(ctx, "site", None)
    if site is None or site.name:
        return
    from ... import hub as vh
    from .. import hub as sh

    config = config_of(ctx.root)
    if config is None or not vh.is_hub(config):
        return
    for row in sh.members(ctx.root, config):
        state = row.get("state", "")
        if state == "present":
            continue
        raise Stop(_member_problem(row, state))


def _member_problem(row: dict, state: str) -> str:
    """One wording per state, the remedy the one home's
    (:func:`vsdd.state.status_hub.remedy`, WR-hub-state-C1-3)."""
    name, path = str(row.get("name", "")), str(row.get("path", ""))
    from ..status_hub import remedy

    if state == "bad":
        return f"member {name}'s entry is not usable at {path}: {remedy(state, path)}"
    if state == "not_a_repository":
        return f"member {name} at {path} is not a git checkout: {remedy(state, path)}"
    return f"member {name} is not cloned at {path}: {remedy(state, path)}"


def hub_join(ctx) -> None:
    """The rest of a hub-level run's scopes join under the run (D5). A holder
    met there refuses the survey, and the run is released (5.2). A lock-free
    frame holds no scopes to join: ``_built`` gave it none (WR-hub-state-3),
    so the empty-scopes return below is the whole guard."""
    from . import Stop
    from .steps import release_quietly

    scopes = tuple(getattr(ctx, "scopes", ()) or ())[1:]
    if not scopes or not ctx.run_id:
        return
    from ..locks import lock_join

    joined = lock_join(ctx.root, ctx.run_id, scopes)
    if not joined.get("ok"):
        holder = joined.get("holder") or {}
        fault = release_quietly(ctx)
        line = _holder_line(holder)
        if fault:
            line += f"; the release left a fault: {fault}"
        raise Stop(line)


def _holder_line(holder: dict) -> str:
    return (
        "the scope is held by a live run: "
        f"workflow {holder.get('workflow', '')!r}, subject {holder.get('subject', '')!r}, "
        f"run {holder.get('run', '')!r}, session {holder.get('session', '')!r}"
    )


#: The frames one member runs alone: their answer's ``project_dir`` and head
#: are the member's; every hub-level frame answers the root and D7's
#: ``SH.head`` (3.6's table; WR-hub-state-10).
_SITE_FRAMES = ("story", "wave", "maintain")


def hub_answer(ctx) -> None:
    """The answer's ``project_dir`` and ``head`` by frame (3.6's table): the
    member's directory and target head for a member frame; the root and
    D7's ``SH.head`` for a hub-level frame, ``--repo`` or not. The answer's
    ``config.frame`` gains ``repo``, and at the hub level ``repos``. A
    single project's answer stands."""
    from ... import hub as vh
    from ..gitrun import GitError
    from .steps import config_of

    site = getattr(ctx, "site", None)
    if site is None:
        return
    config = config_of(ctx.root)
    if config is None or not vh.is_hub(config):
        return
    frame = ctx.output.setdefault("config", {}).setdefault("frame", {})
    frame["repo"] = site.name
    if site.name and ctx.frame.workflow in _SITE_FRAMES:
        ctx.output["project_dir"] = str(site.git)
        ctx.output["head"] = _target_head(site, ctx)
    else:
        ctx.output["project_dir"] = str(ctx.root)
        repos = vh.names(config)
        frame.setdefault("repos", list(repos))
        try:
            ctx.output["head"] = hub_head(ctx.root, config)
        except (vh.HubError, GitError, OSError) as exc:
            # P1's string cannot be read: the answer carries no head at all —
            # never the hub repository's own that survey_answer set before
            # this row ran (whose notes copy was taken from ctx.errors then
            # too, so the member's fault goes into the answer's notes here
            # as well; the 17:07 ruling of fix-hub-head).
            ctx.output["head"] = ""
            ctx.output["config"].setdefault("notes", []).append(str(exc))
            ctx.errors.append(str(exc))  # the close's hold line reads it too


def hub_head(root, config) -> str:
    """The one hub head (RESOLUTIONS-hub.md P1): the members' string —
    :func:`vsdd.state.hub.head_of` over :func:`vsdd.state.hub.hub_heads`,
    the one reading and the one hashing of every ``[[repo]]`` entry's
    integration branch head (ORCH-458: no second hashing and no second
    reading of a member's head stays). The hub's own repository is not in
    the set and a checkout's ``HEAD`` is not read — a member checked out on
    another branch still measures at its integration head — so the string
    moves when a member's head moves and only then; it is the string the
    gates at a hub record, the one :func:`vsdd.state.surveys.verify._target`
    holds the ``verify`` close's verdict to. A hub with no member answers
    the SHA-1 of the empty text. ``HubError`` (a member not cloned, no
    checkout) and ``OSError`` leave it from the member's site; a git fault
    leaves it a :class:`GitError` whose message names the member — the
    survey's note and the close's hold line read it."""
    from .. import hub as sh

    return sh.head_of(sh.hub_heads(root, config))


def hub_wave_subject(ctx) -> None:
    """Row 5 of 1.4 (WR-hub-state-1): at a member, the ``wave`` run's
    subject is the member's part ``W-NN.<repo>`` (D4) — its closure, lock
    scope of one, verdict and review rounds are the part's. The wave is
    picked (``wave.survey_request``); a subject already carrying a part
    stands."""
    from ... import hub as vh

    if ctx.frame.workflow != "wave":
        return
    site = getattr(ctx, "site", None)
    if site is None or not site.name:
        return
    if not ctx.subject or "." in str(ctx.subject):
        return
    ctx.subject = vh.unit_subject(str(ctx.subject), site.name)
    ctx.output["subject"] = ctx.subject


def _target_head(site, ctx) -> str:
    """The member's target head, read inside the survey's one remote budget
    (D33-34, WR-team-delivery-F1-1): with no time left the fetch is refused
    before any git call, and the head is ``''`` as the budget's rows answer."""
    from ...delivery.branch import left
    from .. import worktrees
    from ..gitrun import GitError

    try:
        return worktrees.target_head(site.git, site.config, timeout=left(ctx))[1]
    except (worktrees.WorktreeError, GitError, OSError):
        return ""


def hub_cross_hold(ctx) -> None:
    """The ``feature`` close is held while a repository of the cycle's
    ``feature`` closure ``delta.cross_repo`` list has no admitted story
    (3.6, row 11)."""
    from ..store import StoreError
    from ..cycles import closure_read

    try:
        closure = closure_read(ctx.root, ctx.cycle, "feature", "") or {}
    except StoreError as exc:
        ctx.errors.append(f"the feature closure cannot be read: {exc}")
        return
    delta = closure.get("delta") or {}
    repos = delta.get("cross_repo") if isinstance(delta, dict) else None
    if not isinstance(repos, list):
        return
    waiting = [str(name) for name in repos if not _has_admitted_story(ctx, str(name))]
    for name in waiting:
        ctx.hold.append(
            f"the cross-repo story of {name} is not admitted: admit a story of "
            "that member before the feature closes"
        )


def _has_admitted_story(ctx, name: str) -> bool:
    from .. import hub as sh
    from ..store import StoreError
    from ..cycles import closures_list
    from ...config import ConfigError
    from ...hub import HubError
    from ..artifacts import ArtifactError

    try:
        closures = closures_list(ctx.root, ctx.cycle)
    except StoreError as exc:
        ctx.errors.append(f"the story closures cannot be read: {exc}")
        return False
    for closure in closures:
        if str(closure.get("workflow", "")) != "story":
            continue
        if not closure.get("admitted_by") or closure.get("descoped"):
            continue
        story = str(closure.get("subject", ""))
        try:
            if sh.unit_site(ctx.root, "story", story).name == name:
                return True
        except (HubError, ConfigError, ArtifactError, OSError) as exc:
            ctx.errors.append(f"story {story}: {exc}")
            continue
    return False


ROWS = (
    Row("survey", "usage", "hub_usage", hub_usage),
    Row("survey", "request", "hub_wave_subject", hub_wave_subject),
    Row("survey", "marker", "hub_site", hub_site),
    Row("survey", "begin", "hub_join", hub_join),
    Row("survey", "begin", "hub_reopen_taken", hub_reopen_taken),
    Row("survey", "answer", "hub_answer", hub_answer),
    Row("checkpoint", "assess", "hub_cross_hold", hub_cross_hold),
)
