"""The hub's site of a unit (config/repo.md; plan widen/wave-4/hub-state.md
3.2, 3.7, decisions D4, D5, D7).

Everything at a hub that needs git or the records stands here: :class:`Site`
— one member's directory, configuration view and integration branch, or the
hub level — and the builders over the member list. Only :class:`HubError`
and the stores' own errors leave these functions.

``route`` (3.7) wraps the single-project walk of :mod:`vsdd.state.route`:
the due stages first, then the walk, then the hub's own answers — the wave
part's ``--repo`` and the ingest row for a member without a baseline.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

from ..hub import HubError  # re-exports: the site's refusal codes
from .store import root_of

__all__: list[str] = []  # the facade lists only state-api names


@dataclass(frozen=True)
class Site:
    """One unit's place: ``name`` the member's (``""`` at the hub level and
    in a single project), ``root`` the hub's root, ``git`` the directory the
    git calls run at, ``config`` the configuration that governs the unit —
    the member's view at a member — and ``branch`` its integration branch."""

    name: str
    root: Path
    git: Path
    config: object
    branch: str


def _config_or_none(root):
    from ..config import ConfigError, load

    try:
        return load(Path(root) / ".factory" / "factory.toml")
    except (ConfigError, OSError) as exc:  # the caller's row speaks (5.1)
        raise _config_error(exc) from exc


def _config_error(exc) -> Exception:
    from ..config import ConfigError

    return exc if isinstance(exc, ConfigError) else ConfigError(str(exc))


def _carried(text: str) -> str:
    """A text the product carries whole in one sentence line, cleaned and
    bounded as every carried line is: :func:`vsdd.state.status_rule_errors
    .one_line` — the product's one flattener, a control character to a
    space — then the carried line's bound,
    :func:`vsdd.state.status_origin._ellipsize`'s cut at
    :data:`vsdd.state.status_origin.FIX_CHARS` (160) at a space with an
    ellipsis (ORCH-990, way (A)). Every text git printed that a sentence
    names goes through this one shape — git's own line of reason
    (:func:`_git_reason`) and the work tree path git printed
    (:func:`member_repository_state`) beside it."""
    from .status_origin import _ellipsize
    from .status_rule_errors import one_line

    return _ellipsize(one_line(text))


def _git_reason(exc) -> str:
    """git's own first line of reason, cleaned and bounded as every carried
    line is, through :func:`_carried`. Empty when git gave no reason of its
    own: the plain ``not a git repository`` has the standing sentences,
    whose words already fit it (ORCH-990, way (A))."""
    stderr = getattr(exc, "stderr", "") or ""
    stripped = stderr.strip()
    first = stripped.splitlines()[0] if stripped else ""
    if not first or "not a git repository" in first:
        return ""
    return _carried(first)


def member_repository_state(
    root, directory
) -> tuple[bool, bool, str, Path | None, str | None]:
    """The reader's answer with the kinds beside it (ORCH-1043, ORCH-990):
    ``(is_checkout, no_work_tree_of_its_own, git_line, git_dir,
    work_tree)`` — the one ask :func:`member_is_repository` reads.
    ``no_work_tree_of_its_own`` answers True exactly where git's answer is
    ``false`` with no work tree printed after it (measured on git 2.43.0:
    ``--show-cdup`` prints nothing at all in a repository with no work
    tree, so ``gitrun.git`` hands ``false``) — the folder's ``.git``
    bare-configured, git's dir ``<folder>/.git``, and the folder itself a
    bare repository that holds a ``.git`` entry, git's dir the folder.
    ``git_dir`` is the git dir git found there, resolved, so the door's
    bare sentence names the repository git means and not the folder's
    ``.git`` entry whatever it holds (co-final-product-141-C1-1). Where
    git's answer names a work tree elsewhere (``core.worktree`` set:
    ``false`` and then the path — a ``startswith`` would take a repository
    that has a work tree for a bare one), the member is no checkout and no
    bare one, and ``work_tree`` carries the path git printed with the
    line feeds at its end taken off — ``gitrun.git`` has taken git's own
    one, the reader takes every further one, and the text decoding has
    folded a carriage return before a line feed away: a blank at the end
    of the folder's own name rides, a tab rides as the flattener's
    blank, a line feed or a carriage return there is lost
    (co-final-product-365-C2-2, measured on git 2.43.0) — flattened and
    bounded through :func:`_carried` as the carried line is, for the
    door's sentence of its own to name it
    (co-final-product-141-C2-1, co-final-product-365-C1-2).
    ``git_line`` carries git's own first line of reason where git gave
    one. Readers that need only the checkout answer read
    :func:`member_is_repository`."""
    from ..gates.repos import _member_ceiling
    from .gitrun import GitError, git

    directory = Path(directory)
    if not (directory / ".git").exists():
        return False, False, "", None, None
    ceiling = _member_ceiling(root)
    try:
        located = git(
            directory, "rev-parse", "--is-inside-work-tree", "--show-cdup",
            check=True, env=ceiling,
        )
    except GitError as exc:
        return False, False, _git_reason(exc), None, None
    if located == "true\n":
        return True, False, "", None, None
    if located != "false":
        # a work tree named elsewhere (`core.worktree`: the answer carries
        # the path after `false`), or any other shape of the answer — no
        # checkout, and git exited 0, so no reason of its own to carry.
        # The path git printed goes with the kinds, for the door's sentence
        # of its own to name it: the line feeds at its end are taken off
        # (git's own one `gitrun.git` has taken already, so a line feed of
        # the folder's own name goes here; a carriage return there the text
        # decoding has folded away before), so a blank of the folder's own
        # name rides and a tab rides as the flattener's blank
        # (co-final-product-141-C2-1, co-final-product-365-C1-2,
        # co-final-product-365-C2-2), and the text is flattened and bounded
        # as every carried line is
        named = (
            located[len("false\n"):].rstrip("\n")
            if located.startswith("false\n") else ""
        )
        return False, False, "", None, _carried(named) if named else None
    try:
        gitdir = Path(
            git(directory, "rev-parse", "--absolute-git-dir", check=True, env=ceiling)
        ).resolve()
    except GitError:
        return False, False, "", None, None
    own = gitdir == (directory / ".git").resolve() or gitdir == directory.resolve()
    return False, own, "", gitdir, None


def member_is_repository(root, directory) -> bool:
    """Whether the folder is a checkout: a folder with a ``.git`` entry that
    git, held to the member's own folder, names as the top of its own work
    tree — with the base's condition beside it, for a folder with no
    ``.git`` entry is no checkout, whatever git held to the folder names
    (ORCH-989: a git directory that is its own work tree is named by git,
    and on the base such a folder was answered ``not_a_repository`` for want
    of the entry). The hold is ``GIT_CEILING_DIRECTORIES`` naming the root,
    through :func:`vsdd.state.gitrun.git`'s ``env`` — the one helper
    gates/repos.py's ORCH-767 round uses, so git's search for a repository
    stops at the root and a ``.git`` directory that is no repository (an
    emptied one, an init another process is still making) is never answered
    by the repository around the folder: at a hub, the hub's own.

    The ask is ``git rev-parse --is-inside-work-tree --show-cdup``, and the
    folder is a checkout only when the answer is exactly ``true`` and an
    empty distance: gitrun.git hands ``'true'`` and a line feed there, for
    the top of the folder's own work tree (measured on git 2.43.0) — a
    clone's, and a linked worktree's alike, so a member whose ``.git`` is a
    file, a ``--separate-git-dir`` clone or a submodule, is held as itself.
    A repository with no work tree is no checkout (ORCH-1043): neither one
    that stands around the folder — git's search finds it between the
    folder and the root and answers ``false`` for it — nor the member's own
    (a bare-configured ``.git``, a bare folder that holds a ``.git`` entry),
    for a member is a place where work is done and a repository without a
    work tree has none. No character of the folder's own name is read: the
    answer at the top is ``'true'`` and a line feed whatever the folder is
    called, so a name that ends in a blank, a tab, a line feed or a
    carriage return, holds one inside it, or begins with a blank, survives
    whole (co-final-product-98-C2-1, co-final-product-98-r2-C1-1: a text
    comparison through ``gitrun.git``'s ``text=True`` had every carriage
    return of git's answer turned into a line feed before the comparison).
    A non-empty distance names the way to the top — ``../`` at a repository
    around the folder, the work tree when ``core.worktree`` names one
    elsewhere — and git held to the folder that answers nothing (exit 128
    under the ceiling) raises :class:`GitError`: every one of them answers
    False. The answer with the kinds beside it is
    :func:`member_repository_state`."""
    is_checkout, _no_work_tree, _git_line, _gitdir, _work_tree = (
        member_repository_state(root, directory)
    )
    return is_checkout


def site(root, repo: str = "", *, config=None) -> Site:
    """The site of ``repo``: the hub level with no name, the member's with.

    In a single project every ``repo`` is ``not_hub`` (M1). At a hub the
    name is validated (``bad_name``, M5), must name an entry
    (``unknown_repo``, M6) and its directory must exist (``member_missing``,
    M4) as a checkout (``not_a_repository``): a folder with a ``.git`` entry
    that git, held to the member's own folder, names as the top of its own
    work tree — a repository with no work tree, the folder's own or one
    around the folder, is no checkout (ORCH-777, ORCH-989, ORCH-1043,
    :func:`member_is_repository`) — and where git gave a reason of its own,
    the refusal carries git's own first line from the message on, so
    ``.message``, ``str()`` and ``args[0]`` all carry it (ORCH-990).
    """
    root = root_of(root)
    if config is None:
        config = _config_or_none(root)
    from .. import hub as vh

    if not repo:
        return Site("", Path(root), Path(root), config, _integration(config))
    if not vh.is_hub(config):
        raise HubError("not_hub", f"--repo {repo}: this project is not a hub")
    vh.check_name(repo)
    entry = vh.member_entry(config, repo)
    if entry is None:
        raise HubError(
            "unknown_repo",
            f"--repo {repo} is no [[repo]] entry: name one of {', '.join(vh.names(config)) or '(no members)'}",
        )
    from .status_hub import remedy

    try:
        directory = vh.member_dir(root, entry)
    except vh.HubError as exc:
        if exc.code != "bad_path":
            raise
        # a bad entry is one of the site's states (WR-hub-state-C1-3): the
        # one remedy function words it, wherever the fault is raised
        raise vh.HubError(
            exc.code,
            f"{exc.message}: {remedy('bad', str(entry.get('path', '') or ''))}",
        ) from exc
    if not directory.is_dir():
        raise HubError(
            "member_missing",
            f"member {repo} is not cloned at {directory}: "
            f"{remedy('missing', str(directory))}",
        )
    # ORCH-990, way (A): git's own first line joins the standing sentence
    # before the error is made, so .message, str() and args[0] all carry
    # it; the line is cleaned and bounded by _git_reason, and the
    # remedy's wording keeps its shape — the status's row
    # hs-site-remedy-wording anchors it
    is_checkout, _no_work_tree, git_line, _gitdir, _work_tree = (
        member_repository_state(root, directory)
    )
    if not is_checkout:
        message = "".join((
            f"member {repo} at {directory} is not a git checkout: "
            f"{remedy('not_a_repository', str(directory))}",
            f" git says: {git_line}" if git_line else "",
        ))
        raise HubError("not_a_repository", message)
    member_view = vh.view(config, repo)
    return Site(repo, Path(root), directory, member_view, _integration(member_view))


def _integration(config) -> str:
    data = getattr(config, "data", config)
    branches = data.get("branches", {}) if isinstance(data, dict) else {}
    return str(branches.get("integration", "develop") or "develop") if isinstance(
        branches, dict
    ) else "develop"


def unit_site(root, workflow: str, subject: str) -> Site:
    """The site of one unit: a story subject reads its ``repo`` frontmatter
    (``story_repo``, M2, when it names no entry); a ``W-NN.<repo>`` subject
    names the member; everything else is the hub level. ``ArtifactError``
    from an unreadable story file; ``HubError`` from the story's member."""
    root = root_of(root)
    del workflow  # the subject's grammar decides; the frames pass it for wording
    name = _subject_repo(root, str(subject or ""))
    if not name:
        return site(root, "")
    return site(root, name)


def _subject_repo(root, subject: str) -> str:
    """The member a subject names: ``""`` for none — the hub level. In a
    single project every subject is the hub level. A story id reads the
    story file; ``W-NN.<repo>`` splits; anything else is the hub level."""
    import re

    from ..hub import split_subject

    if not _is_hub_config(_config_or_none(root)):
        return ""
    if re.fullmatch(r"S-[0-9]+\.[0-9]{2,}", subject or ""):
        return _story_repo(root, subject)
    wave, repo = split_subject(subject)
    return repo if wave else ""


def subject_config(root, subject: str):
    """The configuration of the unit ``subject`` runs in: the member's view
    at a member, the project's own at the hub level."""
    return unit_site(root, "", subject).config


# ------------------------------------------------------------------ scopes ---


def scopes(root, site: Site, *, branch: str = "") -> tuple:
    """D5's scopes of one run: a member's run takes that member's scope; a
    hub-level run takes the hub's own and every member's. ``branch`` names
    the hotfix branch for the frames a hotfix cycle locks (the base's
    ``_lock_scope`` answer, widened to the hub)."""
    from ..hub import entries as _entries, view as _view
    from .locks import lock_scope

    root = root_of(root)
    if site.name:
        return (lock_scope(root, repository=site.name,
                           branch=branch or _integration(site.config)),)
    if not _is_hub_config(site.config):
        return (lock_scope(root, branch=branch),)
    all_scopes = [lock_scope(root, branch=branch)]
    for entry in _entries(site.config):
        name = str(entry.get("name", ""))
        member_branch = branch or _integration(_view(site.config, name))
        all_scopes.append(lock_scope(root, repository=name, branch=member_branch))
    return tuple(all_scopes)


def _is_hub_config(config) -> bool:
    from ..hub import is_hub

    return is_hub(config)


# ------------------------------------------------------------------- heads ---


def head(sites) -> str:
    """D7's head of a set of sites: SHA-1 of the sorted ``<name> <head>``
    lines. A hub-level unit's commit changes when any member's head does."""
    lines = []
    for one in sites:
        from . import worktrees

        lines.append(f"{one.name} {worktrees.head(one.git)}")
    return hashlib.sha1("\n".join(sorted(lines)).encode("utf-8")).hexdigest()


def hub_heads(root, config=None) -> dict:
    """Every ``[[repo]]`` entry's name and the head commit of its
    integration branch (RESOLUTIONS-hub.md P1), read as
    ``git rev-parse <site.branch>`` in the member's directory: the branch's
    head, not the checkout's ``HEAD`` — a member checked out on another
    branch still measures at its integration head, which is the tree
    ``gate integration`` forces and records. Only ``HubError``,
    ``ConfigError`` and ``GitError`` leave it: a member that is not
    ``present`` is ``HubError``, and a git fault leaves the ``GitError``
    whose message names the member. In a single project the hub-level site's
    own ``HEAD`` under ``""``."""
    from ..hub import is_hub, names as _names
    from . import gitrun

    root = root_of(root)
    if config is None:
        config = _config_or_none(root)
    from . import worktrees

    if not is_hub(config):
        return {"": worktrees.head(site(root, "").git)}
    heads: dict[str, str] = {}
    for name in _names(config):
        one = site(root, name)
        try:
            heads[name] = gitrun.git(one.git, "rev-parse", one.branch).strip()
        except gitrun.GitError as exc:
            # the member named at the one reading (ORCH-458): every reader
            # of the map — the survey's row, ``gate integration`` and the
            # gates' hub head — answers the same fault, the member named
            raise gitrun.GitError(f"member {name}: {exc}", exc.returncode,
                                  exc.stderr) from exc
    return heads


def head_of(heads: dict) -> str:
    """The one hub head (RESOLUTIONS-hub.md P1): SHA-1 of the sorted
    ``<name> <head>`` lines of the map :func:`hub_heads` read — the
    members' integration branch heads."""
    return hashlib.sha1(
        "\n".join(sorted(f"{name} {commit}" for name, commit in heads.items()))
        .encode("utf-8")
    ).hexdigest()


# -------------------------------------------------------------- wave parts ---


def wave_parts(root, cycle: str, wave: str) -> list:
    """``[(repo, closure | None)]`` in file order: each member's part of the
    wave — D4's subject ``W-NN.<repo>``. No members, no parts; in a single
    project, none. A configuration that does not load is the caller's row
    (5.1): ``ConfigError`` leaves this function."""
    from .cycles import closure_read
    from ..hub import names as _names

    root = root_of(root)
    config = _config_or_none(root)
    if not _is_hub_config(config):
        return []
    wave = str(wave or "")
    parts = []
    for name in _names(config):
        subject = _unit_subject(wave, name)
        parts.append((name, closure_read(root, cycle, "wave", subject)))
    return parts


def owes_part(root, cycle: str, wave: str, name: str) -> bool:
    """Whether member ``name`` still owes its part of ``wave`` (3.7): the
    wave's plan gives the member a story, and the member's part closure
    (D4's ``W-NN.<repo>``) is not ``closed``. The one predicate
    ``wave_closed`` and the route's ``wave`` answer read (WR-hub-state-5)."""
    from .cycles import closure_read

    plan = closure_read(root, cycle, "plan", "") or {}
    waves = plan.get("waves") or {}
    stories = waves.get(str(wave), []) if isinstance(waves, dict) else []
    if not isinstance(stories, list):
        return False
    owed = False
    for story in stories:
        if _story_repo(root, str(story)) == name:  # unreadable story: loud
            owed = True
            break
    if not owed:
        return False
    part = closure_read(root, cycle, "wave", _unit_subject(wave, name))
    return part is None or part.get("state", "") != "closed"


def wave_closed(root, cycle: str, wave: str) -> bool:
    """Whether the wave is closed: at a hub, every member with a story in
    the wave has its part closed (none: closed); in a single project, the
    wave closure's own ``state``, as at the base."""
    from .cycles import closure_read

    root = root_of(root)
    config = _config_or_none(root)
    if not _is_hub_config(config):
        closure = closure_read(root, cycle, "wave", str(wave))
        return closure is not None and closure.get("state") == "closed"
    from ..hub import names as _names

    return not any(owes_part(root, cycle, wave, name) for name in _names(config))


def baselined(root, name: str) -> bool:
    """Whether the member ``name`` holds its baseline: the standing closure
    of workflow ``ingest``, subject ``<name>`` (D4), closed. Until
    ``hub-gates`` no writer makes one but the survey itself."""
    from .cycles import STANDING, closure_read

    closure = closure_read(root_of(root), STANDING, "ingest", str(name))
    return closure is not None and closure.get("state", "") == "closed"


# ----------------------------------------------------------------- members ---


def members(root, config) -> list:
    """Every entry as ``{name, path, url, state}`` in file order, ``state``
    ``present``, ``missing``, ``not_a_repository`` or ``bad``."""
    from ..hub import entries as _entries, member_dir as _member_dir

    root = root_of(root)
    rows = []
    for entry in _entries(config):
        name = str(entry.get("name", ""))
        raw = str(entry.get("path", ""))
        try:
            directory = _member_dir(root, entry)
            state = "missing"
            if directory.is_dir():
                state = "present" if member_is_repository(root, directory) else "not_a_repository"
            path = str(directory)
        except HubError:
            state, path = "bad", raw
        rows.append(
            {"name": name, "path": path, "url": str(entry.get("url", "")), "state": state}
        )
    return rows


# ------------------------------------------------------------------- route ---


#: The due stages of a hub (3.7's first row), in the route's order. Each
#: names its row of :mod:`vsdd.gates.hubdue`; a stage due answers
#: ``multi`` with ``args.stage`` (r::row3). ``hub-run`` filled the table.
DUE: tuple = ("split", "synthesize", "contracts", "integrate")


def route(root, config, single):
    """The route at a hub: the walk as in a single project first — its
    story-less merge decision passes unchanged (ORCH-43) — then a due stage
    answers ``multi``, and last the walk's answer is widened: a ``wave``
    answer names the first member in file order that holds a unit of the
    open wave that could run and whose part is not closed, passed over
    while an open decision on its part makes its wave survey wait (the
    survey's own search, :func:`_waiting_part`; ORCH-654); the first member
    whose part of the open wave is not closed is named as before
    ORCH-654, passed over the same way (ORCH-883); when every member the
    loops could name waits, the answer is the person's line with the open
    decisions listed (D10). With no cycle open, a member without its
    baseline answers ``ingest`` where the walk answered ``done`` or the
    brief line; wherever the specification is approved and a member holds
    no baseline, the ``ingest`` answer names the first such member,
    whatever the walk's own row answered (ORCH-1567) — except in the
    heal's world, where the hub's own standing ``ingest`` closure reads
    closed and a member without its baseline holds a record the hub-level
    run's gate took with no run of the member's own behind it: there the
    hub-level ingest is the answer, its survey's heal closing the members
    before any refusal (:func:`_heals_first`, C2-1's one predicate)."""
    from ..hub import names as _names

    root = root_of(root)

    def _approved() -> bool:
        """M1's reader: the specification is approved as the ingest gate's
        own refusal reads it (:func:`vsdd.state.decisions.spec_approved`);
        an unreadable answer is no approval, the base's road."""
        from .decisions import spec_approved
        from .store import StoreError

        try:
            yes, _detail = spec_approved(root)
        except StoreError:
            return False
        return yes

    def _waiting() -> list:
        """M3's one reader, shared with the survey's refusals:
        :func:`vsdd.state.surveys.ingest.members_without_baseline`."""
        from .surveys.ingest import members_without_baseline

        return members_without_baseline(root, config)

    def _heals_first(waiting) -> bool:
        """C1-5 (the confirm of ORCH-1600), the heal's rule as C2-1 settles
        it: the hub-level ingest is named only where the hub's own standing
        ``ingest`` closure reads closed — the built-in close wrote it
        before the death — and a member that holds no baseline is one the
        heal would take: a standing record of a hub-level run covers it and
        no standing run record has the member as its subject
        (:func:`vsdd.state.surveys.ingest._heal_takes`, the one predicate
        with the survey's heal). A member whose own run failed, was
        abandoned or stands open is never healed: it keeps the member's own
        run of ORCH-1567's rule (2), as does a member whose record the heal
        would not take (a member added after the approval among them)."""
        from .cycles import STANDING, closure_read
        from .store import StoreError
        from .surveys.ingest import _heal_takes

        try:
            hub = closure_read(root, STANDING, "ingest", "")
        except StoreError:
            return False
        if hub is None or str(hub.get("state", "")) != "closed":
            return False
        for name in waiting:
            try:
                record = closure_read(root, STANDING, "ingest", name)
            except StoreError:
                return False
            if record is not None and str(record.get("state", "")) == "closed":
                continue
            if _heal_takes(root, name):
                return True
        return False

    answer = single()
    if not isinstance(answer, dict):
        return answer
    kind, command = str(answer.get("kind", "")), str(answer.get("command", ""))
    args = answer.get("args") or {}
    if kind == "human" and isinstance(args, dict) and args.get("decisions"):
        return answer  # the walk's story-less merge decision: ORCH-43, WR-26
    for stage in DUE:
        if _due(stage)(root):
            return {"kind": "workflow", "command": "multi", "args": {"stage": stage}}
    if command == "wave" and kind == "workflow":
        _answer_wave_repo(root, answer)
        return answer
    if command == "ingest" and kind == "workflow":
        # ORCH-1567's rule (2): wherever the specification is approved and
        # a member holds no baseline, the route names the member, whatever
        # the walk's own row answered. Where it is not approved the hub
        # answers as today: the hub-level run is the road there. In the
        # heal's world (C1-5) the hub-level run is named instead: its
        # survey's heal closes the members before any refusal, where the
        # member's own run spends a whole analysis and reopens the approved
        # spec decision at its close.
        waiting = _waiting()
        if waiting and _approved():
            if _heals_first(waiting):
                return answer
            answer["args"]["repo"] = waiting[0]
        return answer
    brief_line = kind == "human" and command == "/vsdd-factory:brief"
    if _no_cycle_open(root) and (brief_line or (kind == "done" and not command)):
        unbaselined = _waiting()
        if unbaselined:
            answer = {"kind": "workflow", "command": "ingest", "args": {}}
            # the one reader decides "a member holds its baseline" too (K6):
            # a member baselined by an import counts here as anywhere else
            if _approved() or len(unbaselined) < len(_names(config)):
                answer["args"]["repo"] = unbaselined[0]
            return answer
    return answer


def due_row(stage: str):
    """The row's function (3.4): :mod:`vsdd.gates.hubdue`'s stage, the
    configuration loaded here — the row judges the tree as it stands. A
    configuration that does not load cannot measure: 3.4's rule answers
    ``True`` (the stage's command says why)."""
    from pathlib import Path

    def row(root) -> bool:
        from ..config import load
        from ..gates import hubdue

        try:
            config = load(Path(root) / ".factory" / "factory.toml")
        except Exception:  # ConfigError and the read's OSError: not measurable
            return True
        return getattr(hubdue, stage)(root, config)

    return row


#: The name hub-state's rows read (ORCH-207's round); the home's public
#: name is :func:`due_row`.
_due = due_row


def _answer_wave_repo(root, answer: dict) -> None:
    """The ``wave`` answer's ``args.repo``: the first member in file order
    whose part of the open wave is not closed and that holds a unit of the
    wave that could run — the walk's effective stories, each read to its
    member through :func:`unit_site` (ORCH-654: a wave run is not named for
    a member whose every unit waits — on an open decision or an active
    settlement request — while another member's story could run). Such a
    member is passed over while a decision that makes its wave survey wait
    stands open on its part of the wave, asked of the survey's own search
    (:func:`_waiting_part`), so the route and the survey cannot drift. The
    first member in file order that owes its part of the open wave
    (:func:`owes_part`) is named as before ORCH-654, passed over the same
    way while its part waits (ORCH-883). Whichever loop passes a member
    over so, its decision's id is recorded, and when every member the loops
    could name waits, the answer is the person's line: kind ``human``, the
    reason ``the decisions: <ids>`` with the ids in ``args.decisions``, as
    the walk's own rows answer (D10)."""
    from .admission import open_wave
    from .cycles import closure_read, cycles_open
    from .store import StoreError
    from ..config import ConfigError
    from ..hub import names as _names

    cycle = str((answer.get("args") or {}).get("cycle", "") or "")
    try:
        if not cycle:
            open_cycles = cycles_open(root)
            if len(open_cycles) != 1:
                return
            cycle = str(open_cycles[0].get("id", ""))
        wave = open_wave(root, cycle)
        if wave:
            # The member a loop passes over while its part waits on an open
            # decision is recorded here, whichever loop passes it over: the
            # human line lists every decision that holds the wave
            # (ORCH-883, the confirmation's world Y).
            waited: dict = {}
            names = _names(_config_or_none(root))
            runnable = _runnable_members(root, cycle)
            for name in names:
                if name not in runnable:
                    continue
                part = closure_read(root, cycle, "wave", _unit_subject(wave, name))
                if part is None or part.get("state", "") != "closed":
                    subject = _unit_subject(wave, name)
                    waiting = _waiting_part(root, cycle, subject)
                    if waiting:
                        waited[name] = waiting
                        continue  # its wave survey would refuse the run
                    answer["args"]["repo"] = name
                    return
            for name in names:
                if owes_part(root, cycle, wave, name):
                    subject = _unit_subject(wave, name)
                    waiting = _waiting_part(root, cycle, subject)
                    if waiting:
                        waited[name] = waiting
                        continue  # its wave survey would refuse the run
                    answer["args"]["repo"] = name
                    return
            if waited:
                # ORCH-883: every member the loops could name waits on an
                # open decision — the person's line, as the walk's own rows
                # answer (D10: the ids are listed), in the members' file
                # order.
                ids = [f"{waited[name]}@{cycle}"
                       for name in names if name in waited]
                answer.clear()
                answer["kind"] = "human"
                answer["command"] = ""
                answer["args"] = {"reason": "the decisions: " + ", ".join(ids),
                                  "decisions": ids}
    except (HubError, ConfigError, StoreError, OSError):
        return  # a store the route cannot read: the walk answered already


def _waiting_part(root, cycle: str, subject: str) -> str:
    """The bare id of the open decision that makes the member's wave survey
    wait on its part of the wave, or ``''`` — the survey's own search
    (:func:`vsdd.state.surveys.steps.waiting_decision`, the wave frame's
    decision kind and the part's subject ``W-NN.<repo>``: the one search
    ORCH-165's wrap and the survey's wait step read, so the route and the
    survey cannot drift). Both of the answer's loops ask it and record the
    waiting member's id for the human line to list (ORCH-883, D10). A fault
    rises to :func:`_answer_wave_repo`'s own handler (ORCH-932)."""
    from .surveys import FRAMES
    from .surveys.steps import waiting_decision

    return waiting_decision(root, FRAMES["wave"].decision, cycle, subject)


def _runnable_members(root, cycle: str) -> set:
    """The members that hold a story the walk reads runnable of the open
    wave (ORCH-654): the walk's effective stories
    (:func:`vsdd.state.route._wave_walk_state`, the runnable list minus the
    stories an active settlement request holds — the one list the walk's
    own wave row is decided on), each read to its member through
    :func:`unit_site`. A member with no story in the plan's wave is named
    when a story the wave's run admitted there could run; a story at the
    hub level names no member."""
    from .route import _wave_walk_state

    members: set = set()
    for story in _wave_walk_state(root, cycle)[4]:
        name = unit_site(root, "", story).name
        if name:
            members.add(name)
    return members


def _no_cycle_open(root) -> bool:
    from .cycles import cycles_open
    from ..config import ConfigError

    try:
        return not cycles_open(root)
    except (ConfigError, OSError):
        return False


def _unit_subject(wave: str, name: str) -> str:
    from ..hub import unit_subject

    return unit_subject(wave, name)


def _story_repo(root, story: str) -> str:
    """The story's ``repo`` frontmatter, validated: the one read of D4's
    member key. Unreadable file ``ArtifactError``; no entry ``HubError``."""
    from ..hub import HubError, names as _names
    from .artifacts import ArtifactError, load_artifact

    try:
        meta = load_artifact(root, story).frontmatter
    except ArtifactError:
        raise
    raw = meta.get("repo", "")
    members_text = " | ".join(_names(_config_or_none(root))) or "(no members)"
    if raw is None or raw == "":
        raise HubError(
            "story_repo",
            f"story {story} names no member: set repo = {members_text} in its frontmatter",
        )
    if not isinstance(raw, str):
        raise HubError(
            "story_repo",
            f"story {story}'s repo is {type(raw).__name__}, not a string: "
            f"set repo = {members_text} in its frontmatter",
        )
    return _story_member_checked(root, raw, members_text)


def _story_member_checked(root, raw: str, members_text: str) -> str:
    from ..hub import HubError, member_entry

    config = _config_or_none(root)
    if member_entry(config, raw) is None:
        from ..hub import is_hub

        if not is_hub(config):
            return raw  # a single project judges the story's own member key
        raise HubError(
            "story_repo",
            f"the story's repo {raw} is no [[repo]] entry: "
            f"set repo = {members_text} in its frontmatter",
        )
    return raw
