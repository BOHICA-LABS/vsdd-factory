"""Member repositories made from the approved subsystems (plan widen/wave-5
hub-run.md 3.2; command repos-split.md).

:func:`split` reads every ``active`` subsystem's ``repo`` key, creates a
member repository for each name that no ``[[repo]]`` entry holds yet —
``git init`` on the integration branch, a first empty commit, the member's
exclude line — and appends all entries in one measured write, the way
:func:`vsdd.state.toolchain.toolchain_apply` writes: under ``flush.lock``,
the new text parses to the old data plus these entries, passes the loader
and keeps the old text as its prefix.

A member made here has no remote and the tool makes none: its ``url`` is
its path (decision D4, a question open with the user). Nothing is deleted:
a directory that holds something and no ``.git`` directory is refused,
untouched; a repository already there is adopted, never re-initialised
(5.3). A ``.git`` directory that git does not read as a repository is
refused, untouched, and every git call made for a member is held to the
member's own folder, never answered by — or written into — the hub's own
repository (ORCH-767). A member whose git directory is the hub's own, a
member folder whose real path lies outside the hub, a member whose git
directory's real path lies outside the hub, and a git directory whose
common directory lies outside the hub, are refused, untouched, before
anything is made (ORCH-802, ORCH-804, ORCH-948); so are a member whose
``.git`` is a file (ORCH-949), a member whose common directory is another
repository's inside the hub (ORCH-1027), and — the places of the first
commit asked of git and resolved, the object directory's entries among
them — a member whose first commit would be written outside the hub, in
the hub's own repository, or in another repository of the hub
(ORCH-1026). A member folder that is a link to a folder elsewhere inside
the hub is adopted as it stands, the entry naming the folder the link
answers, and the split writes one more exclude line, the link's own path
anchored at the hub's root, without a slash at its end, so the hub's
``git status`` names no path under ``repos/`` and still names the
person's untracked paths outside it (ORCH-950's ruling, way (b); the
anchor of co-final-product-140-C1-1). A kill between the first
commit and the append leaves a repository and no entry, which the next run
adopts (5.2).
"""

from __future__ import annotations

import errno
import os
import stat
from pathlib import Path

from ..hub import HubError  # re-exports: the site's refusal codes

__all__ = ["split"]


class _Refused(Exception):
    """One refusal of :func:`split`; its text is the answer's ``error``."""

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


def split(project) -> dict:
    """The command's whole path (3.2): one builder, every path.

    ``{ok, error, repos}`` — ``repos`` the ``[[repo]]`` entries as they
    stand (``{name, path, url}`` each, in file order, the new last). Only
    ``error`` names a refusal; nothing else leaves the module."""
    root = Path(project)
    try:
        _split(root)
    except _Refused as exc:
        return {"ok": False, "error": exc.message, "repos": current_entries(root)}
    return {"ok": True, "error": "", "repos": current_entries(root)}


def _split(root: Path) -> None:
    from .. import hub as vh

    config = _configuration(root)
    if not vh.is_hub(config):
        raise _Refused(
            "repos split: this project is not a hub: /vsdd-factory:setup --hub"
            " shows the block to add"
        )
    _decision_stands(root)
    entries = current_entries(root)
    known = {str(row.get("name", "")) for row in entries}
    new = [name for name in _wanted_names(root) if name not in known]
    if not new:
        return
    # every name and path is validated before anything is made (5.1: a
    # refusal of one member leaves the others unmade)
    for name in new:
        _validate_free(root, name)
    made = [_make_member(root, config, name) for name in new]
    _append_entries(root, made)


def _validate_free(root: Path, name: str) -> None:
    """One new member's name and path, before anything is made: the name in
    the grammar (``bad_name``, M5), the path free — the member folder and
    its ``.git`` are read once by :func:`os.stat`, and a read that errs is
    the could-not-be-read refusal, the path named, under every interpreter
    (co-final-product-140-r2-C1-2; the first folder on the way to the
    ``.git`` whose lookup errs, the link's own way included — the member's
    ``.git`` where its link's way errs on it, a link that names itself
    among them, the member folder where the read wanted the folder's
    search — co-final-product-140-r2-C2-3, co-final-product-227-C2-1) — a
    directory that holds
    files and no ``.git`` directory is refused, an empty one is free, a
    repository there is adopted (5.3), a member whose ``.git`` is a file is
    refused with a sentence of its own (ORCH-949), a folder whose real path
    lies outside the hub is refused (ORCH-804), and so is a member whose
    git directory's real path lies outside the hub (ORCH-948), a ``.git``
    directory git does not read as a repository is refused, untouched
    (ORCH-767), and so is a member whose repository (its common directory)
    is the hub's own (ORCH-802) or another repository's
    (ORCH-1027, at the head read's guard).
    At the head read the guard also asks git where the split's first
    commit would be written — the member's object directory, its branch
    refs, its logs, its index and its commit message file, links followed,
    and the object directory's own entries — and refuses a member whose
    places lie outside the hub, in the hub's own repository, or in another
    repository of the hub (ORCH-1026). What the could-not-be-read refusal
    answers is named, before anything is made
    (co-final-product-77-r2-C2-2): a link that leads back to itself or
    cannot be read, an object directory that cannot be listed, a member
    folder or its ``.git`` that cannot be stated
    (co-final-product-140-r2-C2-5). A place the guard cannot state for
    want of a permission is judged by its path as spelled, as on the base
    (co-final-product-140-r2-C2-1). A place of the first commit in a
    folder of the hub that cannot be searched, where the guard asks
    which repository holds it, the refusal answers too, the place named
    (ORCH-1267, co-final-product-227-C1-2).
    The remedy is the subsystem file to
    edit, not ``init``'s ``--member``. (A name twice is unreachable here:
    :func:`_wanted_names` removes repeats and ``new`` leaves out every
    entry's name — the twice-given check lived where it could not hold,
    WR-hub-run-8.)"""
    from .. import hub as vh

    try:
        vh.check_name(name)
    except HubError as exc:
        # the remedy is the subsystem file to edit, not init's --member
        raise _Refused(
            f"repos split: {name} is not a member name (a-z, 0-9, -): "
            "set repo = <name of the grammar> on the subsystem that names it"
        ) from exc
    path = root / "repos" / name
    try:
        member = os.stat(path)
    except (FileNotFoundError, NotADirectoryError):
        member = None  # not there yet: free, the split makes it
    except OSError as exc:
        # before anything is made, under every interpreter: Path.is_file
        # and its kin re-raised EACCES here on Python 3.11 and 3.12 and
        # answered False on 3.13 and later — one refusal instead
        # (co-final-product-140-r2-C1-2); the path named is the nearest
        # folder on the way whose search permission is wanted, so the
        # remedy the sentence names can be carried out on the path it
        # names (co-final-product-140-r2-C2-3)
        raise _unreadable(_nearest_unsearchable(root, path)) from exc
    try:
        member_dot_git = os.stat(path / ".git")
    except (FileNotFoundError, NotADirectoryError):
        member_dot_git = None  # no .git there (yet)
    except OSError as exc:
        # a member folder whose .git cannot be reached is the
        # could-not-be-read refusal under every interpreter
        # (co-final-product-140-r2-C1-2). One rule, every error of the
        # read: the path named is the first folder on the way to the
        # .git, the link's own way included, whose lookup errs — the
        # member folder where the read wanted the folder's search, the
        # .git itself where its link's way errs on it, a link that
        # names itself among them — so the remedy carried out on the
        # path named ends in a split or in another, true refusal, never
        # the same sentence again (held by
        # tests/unit/test_co_final_product_140_round.py::
        # test_the_unreadable_remedy_as_written_ends_in_a_split and
        # tests/unit/test_co_final_product_140_round.py::
        # test_the_remedy_ends_in_a_split_or_in_another_true_refusal)
        # (co-final-product-140-r2-C2-3, co-final-product-227-C2-1)
        raise _unreadable(_nearest_unsearchable(root, path / ".git")) from exc
    if member_dot_git is not None and stat.S_ISREG(member_dot_git.st_mode):
        # ORCH-949, before anything is made: the member's .git is a FILE —
        # a worktree's, a submodule's, or a repository whose git directory
        # is kept elsewhere. Still a refusal, still nothing written; the
        # old sentence below would call it no repository at all and tell
        # the person to move their files, which is untrue of it.
        raise _Refused(
            f"repos split: the member's .git {(path / '.git')} is a file"
            " (a worktree, a submodule, or a repository whose git"
            " directory is kept elsewhere): a member holds a .git"
            " directory of its own — give the member a repository with a"
            " .git directory of its own, or name another member"
        )
    if member is not None and (
            member_dot_git is None
            or not stat.S_ISDIR(member_dot_git.st_mode)):
        try:
            with os.scandir(path) as listing:
                holds = next(listing, None) is not None
        except (FileNotFoundError, NotADirectoryError):
            holds = False  # not there, or gone between the reads
        except OSError as exc:
            raise _unreadable(path) from exc
        if holds:
            raise _Refused(
                f"repos split: {path} holds files and is no git repository:"
                " move them or name another member"
            )
    if not _within_the_hub(root, path):
        # ORCH-804, before anything is made: a member folder that is a
        # link to a repository kept outside the hub — the entry's path and
        # the exclude line would name the folder the link answers, and the
        # making's relative path answered the internal error.
        raise _Refused(
            f"repos split: {path} lies outside the hub: move the repository"
            f" under repos/{name}, or name another member"
        )
    if (path / ".git").exists() and not _git_directory_within_the_hub(root, path):
        # ORCH-948, before anything is made: a .git that links to a git
        # directory kept outside the hub — with no commit yet, the split's
        # first commit would be written where the link leads, outside the
        # hub. A narrowing beyond ORCH-804's words by the round's ruling:
        # the git directory's own real path is asked, not the folder's.
        raise _Refused(
            f"repos split: the git directory {(path / '.git')} lies outside"
            f" the hub: move the repository under repos/{name}, or name"
            " another member"
        )
    if (path / ".git").is_dir():
        # ORCH-767, before anything is made (5.1: a refusal of one member
        # leaves the others unmade): a .git directory git does not read as
        # a repository — another vsdd repos split may be making the member
        # — is refused here, untouched; git init is never run on it. The
        # read raises the refusal where git cannot answer held to the
        # member's folder.
        _head_commit(root, path, name)


# ---------------------------------------------------------- the subsystems ---


#: M4's head, shared by every remedy (RH T4).
_M4 = "repos split: no approved spec decision chose topology=split: "

#: The remedy of a stored approval other than ``split`` while the
#: ``synthesize`` row does not hold (WR-hub-run-11): no command of this
#: base re-opens the decision, and the refusal says so and names the hub
#: route's own answer (:func:`_route_step` reads it) — never a fixed
#: stage, the route's answer moves with the state.
_NO_REOPEN = "no command re-opens the decision: "

#: The remedy where the ``spec`` survey refuses on the cycle's open
#: ``brief`` decision (WR-hub-run-11): the decision is named for the
#: person to settle, the step the ``brief_approved`` refusal leads to —
#: ``/vsdd-factory:brief`` would refuse the state again.
_BRIEF_OPEN = "the brief decision is open: vsdd decide brief approve"


def _decision_stands(root: Path) -> None:
    """3.2's first row: the split runs only under an approved ``spec``
    decision whose ``values.topology`` is ``split``; otherwise M4, whose
    remedy follows the state it is printed in (RH T4, WR-hub-run-11), read
    from :func:`vsdd.state.decisions.decision_status` — the stored status
    alone calls a stale decision ``open``, and its typed approval is
    refused ``stale``:

    - a decision that reads ``open``: the approval is typed where the
      person stands;
    - a stored approval without the split's topology while the
      ``synthesize`` row holds: the ``synthesize`` stage, whose run holds
      the amendment and whose close opens the ``spec`` packet
      ([[workflow:multi]], close);
    - a stored approval without the split's topology while the
      ``synthesize`` row does not hold: no command of this base re-opens
      the decision, and M4 says so and names the hub route's own answer
      (:func:`_route_step`), never a fixed stage;

    everything else — no decision, one stale, revised or rejected — is
    named a step that opens or re-opens the decision, and only where that
    flow's own survey accepts the state (WR-hub-run-11: never a flow whose
    survey refuses). At this point the latest decision is not approved, so
    the ingest survey's gate accepts the state: ``ingest`` while a member
    lacks its baseline (the project ingest's close opens the ``spec``
    decision); ``spec`` where the ``spec`` survey's own preconditions hold
    (a cycle open with its brief approved); else the ``brief_approved``
    refusal's own next: an open ``brief`` decision is named for the person
    to settle (:data:`_BRIEF_OPEN`); every other unmet detail asks the
    brief flow's own home (co-final-product-401-C1-1) at the one home of
    what the flow's checkpoint refuses, :func:`vsdd.state.surveys.brief.
    brief_refusal`, read through the ``brief_settles`` predicate —
    ``brief`` where the checkpoint accepts the cycle's brief state (no
    ``brief`` decision open for the cycle, one settled ``revise``, one
    that reads ``stale``, no product cycle open (none at all, or a hotfix
    cycle alone)), and where it
    refuses, its own sentence and no flow named: one settled ``drop``,
    an ``approved`` decision, a cycle of another kind than product or
    hotfix open, and a record the store cannot read, answered with the
    store's own words and the record's path (co-final-product-401-C2-1)."""
    from ..state.decisions import decision_status, latest_decision
    from ..state.surveys.brief import brief_settles

    latest = latest_decision(root, "spec")
    if latest is not None:
        qualified, record = latest
        # the stored approval is the split's mandate, as the due row reads it
        if record.get("status") == "approved" and \
                (record.get("values") or {}).get("topology") == "split":
            return
        status = decision_status(root, qualified)
        if status == "open":
            raise _Refused(_M4 + "vsdd decide spec approve topology=split")
        if status == "approved":
            if _synthesize_holds(root):
                raise _Refused(_M4 + "run /vsdd-factory:multi stage=synthesize")
            raise _Refused(_M4 + _NO_REOPEN + _route_step(root))
    if _member_without_baseline(root):
        raise _Refused(_M4 + "run /vsdd-factory:ingest")
    accepts, brief_detail, cycle_id = _spec_accepts(root)
    if accepts:
        raise _Refused(_M4 + "run /vsdd-factory:spec")
    if brief_detail == "the brief decision is open":
        raise _Refused(_M4 + _BRIEF_OPEN)
    # every state that reaches the tail is answered at the brief flow's
    # own home (co-final-product-401-r2-C1-1): the flow named where the
    # checkpoint accepts the cycle's brief state, the checkpoint's own
    # sentence where it refuses
    settles, brief_refusal = brief_settles(root, cycle_id)
    if settles:
        raise _Refused(_M4 + "run /vsdd-factory:brief")
    raise _Refused(_M4 + brief_refusal)


def _route_step(root: Path) -> str:
    """The hub route's own answer for this state, read without writing
    (:func:`vsdd.state.route.next_step`): a workflow answer is shown as
    ``run /vsdd-factory:<command>`` followed by every argument of the
    answer as ``<key>=<value>``, each value as the workflow reads it
    typed (ORCH-2052), in the answer's order (widen-hub-run-r2-C2-1); a
    ``done`` answer — the hub is owed nothing — by a fixed line that
    names no flow; a human answer by its reason (WR-hub-run-11)."""
    from ..state.route import next_step

    answer = next_step(root)
    args = answer.get("args") or {}
    if answer.get("kind") == "workflow":
        step = f"run /vsdd-factory:{answer.get('command', '')}"
        for key, value in args.items():
            # a list or a mapping (a human answer's decisions, the
            # spikes) is not rendered: a human answer is printed by its
            # reason
            if isinstance(value, (list, dict)):
                continue
            step += f" {key}={_as_typed(value)}"
        return step
    if answer.get("kind") == "done":
        return "nothing is due at the hub"
    return str(args.get("reason", "") or "")


def _as_typed(value):
    """An argument's value as the workflow's own parser reads it typed
    (ORCH-2052: the feature workflow's ``amend``, whose parser reads
    ``true`` and ``false`` alone): a truth value by its lower-case
    spelling, every other scalar by its text."""
    if value is True:
        return "true"
    if value is False:
        return "false"
    return value


def _spec_accepts(root: Path) -> tuple[bool, str, str]:
    """Whether the ``spec`` survey accepts the state: its frame's own
    precondition rows — ``cycle_open`` and ``brief_approved`` — read met,
    read without beginning a run, the route's ``could run`` form of
    :func:`vsdd.state.preconditions.check` (WR-hub-run-11). The second
    answer is the ``brief_approved`` row's detail when that row is the one
    unmet: the survey's own refusal text, which the remedy must agree
    with. The third is the one open cycle's id, ``''`` where no single
    open cycle stands — the cycle the brief flow's own answer is asked
    about (co-final-product-401-C1-1)."""
    from ..state import preconditions
    from ..state.cycles import cycles_open
    from ..state.store import StoreError

    try:
        open_cycles = [row for row in cycles_open(root)
                       if row.get("kind") != "hotfix"]
    except StoreError as exc:
        # 5.1 (WR-hub-run-r2-C1-1): a cycle record the store cannot read is
        # named, and no flow after it — the same fault refuses every
        # survey's read, so no command is named.
        raise _Refused(_M4 + f"the open cycles cannot be read: {exc}")
    if len(open_cycles) != 1:
        return False, "", ""
    cycle = str(open_cycles[0].get("id", "") or "")
    rows = preconditions.check(root, "spec", cycle=cycle, hooks_alive=None)
    unmet_brief = next((row for row in rows
                        if row["name"] == "brief_approved" and not row["met"]),
                       None)
    met = all(row["met"] for row in rows
              if row["name"] in ("cycle_open", "brief_approved"))
    detail = "" if unmet_brief is None else str(unmet_brief.get("detail", "") or "")
    return met, detail, cycle


def _synthesize_holds(root: Path) -> bool:
    """Whether the ``synthesize`` row holds — the same read
    :func:`vsdd.state.surveys.multi.survey_begin` makes, so the stage is
    named only where the stage's close would hold the amendment. No handler
    stands beside the row: a row that cannot measure answers ``True``
    itself (3.4 — the row of :func:`vsdd.state.hub.due_row` catches the
    configuration load, and :func:`vsdd.gates.hubdue.synthesize` wraps
    everything past the root's resolution)."""
    from ..state import hub as SH

    return bool(SH.due_row("synthesize")(root))


def _member_without_baseline(root: Path) -> bool:
    """Whether a ``[[repo]]`` member lacks its baseline: the state the
    ingest flow's survey accepts (the latest ``spec`` decision is not
    approved here — the approved cases raise before this row) and whose
    close opens the ``spec`` decision (D8).

    The one reader,
    :func:`vsdd.state.surveys.feature.members_without_baseline`, is asked
    once, so the gate makes one read per member and answers what the
    survey's refusal, the route's member clause (K6) and the feature
    precondition answer (co-final-product-429-C1-1). A baseline record
    that fails its shape, or a store fault of the reader, is a typed
    refusal — the same kind of answer the gate's other store faults
    carry — never an internal error."""
    from ..state.store import StoreError
    from ..state.surveys.feature import members_without_baseline
    from .baseline import BaselineError

    try:
        waiting = members_without_baseline(root)
    except (BaselineError, StoreError) as exc:
        raise _Refused(_M4 + f"the members' baselines cannot be read: {exc}")
    return bool(waiting)


def active_subsystems(root: Path, *, on_problem=None) -> list[dict]:
    """Every ``active`` subsystem as ``{id, repo, rel}``, in file order
    (3.2, 3.4's ``split`` row). A subsystem file unreadable names the path:
    with ``on_problem`` the caller's ``_Refused`` is raised there, else the
    subsystem is answered with ``repo: ""`` and the caller decides."""
    from ..state import artifacts

    root = Path(root)
    rows: list[dict] = []
    for rel in artifacts.tree_rels(root):
        if artifacts.kind_of(rel) != "subsystem":
            continue
        try:
            meta = artifacts.load_artifact(root, rel).frontmatter
        except artifacts.ArtifactError as exc:
            if on_problem is not None:
                raise on_problem(
                    f"the subsystem {rel} cannot be read: {exc}"
                ) from exc
            rows.append({"id": Path(rel).stem, "repo": "", "rel": rel})
            continue
        if str(meta.get("status", "")) != "active":
            continue
        rows.append({
            "id": str(meta.get("id", "")) or Path(rel).stem,
            "repo": str(meta.get("repo", "") or ""),
            "depends_on": list(meta.get("depends_on") or []),
            "rel": rel,
        })
    return rows


def _wanted_names(root: Path) -> list[str]:
    """The ``repo`` values of every ``active`` subsystem, in file order. A
    subsystem's ``repo`` that is no entry's business is not judged here —
    the gate contracts refuse it; a subsystem with no ``repo`` makes no
    member (nothing asked)."""
    seen: list[str] = []
    for row in active_subsystems(root, on_problem=_Refused):
        name = row["repo"]
        if name and name not in seen:
            seen.append(name)
    return seen


# --------------------------------------------------------------- entries ---


def current_entries(root: Path) -> list[dict]:
    """The ``[[repo]]`` entries as the configuration holds them now: name,
    path and url each, in file order."""
    from .. import hub as vh

    try:
        config = _configuration(root)
    except _Refused:
        return []
    rows = []
    for entry in vh.entries(config):
        row = entry if isinstance(entry, dict) else {}
        rows.append({
            "name": str(row.get("name", "")),
            "path": str(row.get("path", "")),
            "url": str(row.get("url", "")),
        })
    return rows


def _configuration(root: Path):
    from ..config import ConfigError, load

    try:
        return load(Path(root) / ".factory" / "factory.toml")
    except ConfigError as exc:
        raise _Refused(f"the configuration could not be loaded: {exc}") from exc


# ------------------------------------------------------------ the member ---


def _make_member(root: Path, config, name: str) -> dict:
    """One new member: the repository, its first commit, its exclude line.
    An existing repository at the path is adopted (5.3); a directory that
    holds something and no ``.git`` directory was refused before the making
    (``_validate_free``), an empty one is git init's to fill, and a ``.git``
    directory that is no repository is refused, untouched — at the making
    too: the folder may arrive after the validation, another process's
    ``init``. The identity is asked where a commit is owed, and one read of
    the member's head decides the commit, so ``identity`` is never ``None``
    where the commit's call runs (ORCH-767: the base read the head twice
    with nothing that held git to the member's folder, the two reads
    disagreed under a racing ``git init``, and the commit's call
    subscripted an identity that was never asked)."""
    from ..state import gitrun
    from ..state import hub as SH

    branch = SH.site(root, "").branch  # the hub's integration branch
    path = root / "repos" / name
    fresh = not (path / ".git").is_dir()
    # A repository that stood is read once, held to the member's own
    # folder: a commit, nothing owed; no commit, the identity is asked
    # then. A path with no .git directory owes a commit for certain, so its
    # identity is checked BEFORE anything stands, with init's one line (the
    # landed rule).
    head = None if fresh else _head_commit(root, path, name)
    identity = None
    if head is None:
        identity = _identity(root)
        if identity is None:
            raise _Refused(
                "repos split: git has no identity (user.email, user.name); "
                "configure it in your own terminal"
            )
    if fresh:
        try:
            gitrun.git(root, "init", "-b", branch, str(path))
        except gitrun.GitError as exc:
            raise _Refused(f"repos split: git refused the member {name}: {exc}") from exc
        # After the init the head is read once and that read decides the
        # commit: another process may have committed meanwhile, then none
        # is made.
        head = _head_commit(root, path, name)
    if head is None:
        # F1: a fresh repository answers no HEAD until its first commit; a
        # kill after the commit, before the append, is adopted here (5.2).
        # The commit carries the identity the check found — the member's own
        # repository inherits nothing of the hub's local configuration
        # (WR-hub-run-12), so the pair is passed with ``-c``. The call is
        # held to the member's own folder: git's search never climbs out of
        # the member into the hub's repository.
        try:
            gitrun.git(path, "-c", f"user.name={identity[0]}",
                       "-c", f"user.email={identity[1]}",
                       "commit", "--allow-empty", "--message",
                       "member repository: made by vsdd repos split",
                       env=_member_ceiling(root))
        except gitrun.GitError as exc:
            raise _Refused(f"repos split: git refused the first commit of {name}: {exc}") from exc
    _exclude_line(root, path)
    return {"name": name, "path": _relative(root, path), "url": str(path)}


def _identity(root: Path) -> tuple[str, str] | None:
    """The identity the member's first commit will carry (WR-hub-run-12):
    both keys as the environment holds them — the ``GIT_AUTHOR_*`` or the
    ``GIT_COMMITTER_*`` pair, which git obeys over every configuration —
    else ``user.name`` and ``user.email`` as ``git config`` answers them at
    the hub. A hub-local pair does not reach the member's own repository, so
    the found pair is carried to the commit with ``-c`` (3.2: the first
    empty commit). ``None`` unless both keys resolve: ``init`` asks for
    both, and an email alone is no identity. The check ``cmd_init`` makes
    before it creates a branch, answered with init's line at the command's
    path."""
    import os

    from ..state import gitrun

    name = (os.environ.get("GIT_AUTHOR_NAME")
            or os.environ.get("GIT_COMMITTER_NAME") or "")
    email = (os.environ.get("GIT_AUTHOR_EMAIL")
             or os.environ.get("GIT_COMMITTER_EMAIL") or "")
    if not (name and email):
        try:
            name = name or gitrun.git(root, "config", "--get", "user.name").strip()
            email = email or gitrun.git(root, "config", "--get", "user.email").strip()
        except gitrun.GitError:
            pass  # a key neither the environment nor a configuration holds
        if not (name and email):
            return None
    return name, email


def _member_ceiling(root: Path) -> dict:
    """The environment that holds git to a member's own folder:
    ``GIT_CEILING_DIRECTORIES`` naming the hub's root, resolved, so git's
    search for a repository stops at the hub and a member's half-made
    ``.git`` directory is never answered by — or a commit written into —
    the hub's own repository (ORCH-767). Given through
    :func:`vsdd.state.gitrun.git`'s ``env``, which wins over the stripping
    of the repository-locating variables; git's own search keeps its
    checks, where an explicit ``--git-dir`` would leave it. The ceiling is
    a colon-separated list in which a colon cannot be escaped, so a root
    that holds one leaves the list in pieces — the read is held by
    identity as well (:func:`_head_commit`)."""
    return {"GIT_CEILING_DIRECTORIES": str(Path(root).resolve())}


def _not_a_repository(root: Path, directory: Path) -> _Refused:
    """The one refusal for a ``.git`` directory git does not read as a
    repository, one sentence naming both remedies (run the same command
    again, or complete the member by hand). Raised, never swallowed."""
    from ..state import hub as SH

    branch = SH.site(root, "").branch
    return _Refused(
        f"repos split: {directory / '.git'} is not a git repository: "
        "another vsdd repos split may be making the member — run the "
        "same command again; if the folder stays so, complete it "
        f"yourself: git init -b {branch} {directory}"
    )


def _head_commit(root: Path, directory: Path, name: str) -> str | None:
    """The member's own head, read held to the member's folder
    (:func:`_member_ceiling`) and held by identity too: before the head is
    read, ``git rev-parse --absolute-git-dir`` is asked under the same
    ceiling and the not-a-repository refusal is answered unless the folder
    it names is this member's own ``.git`` — the folders are compared, not
    the spellings, for git answers from its own ``getcwd`` and its own
    realpath while the other side was spelled from the root's spelling
    (fix-hub-split-race-C2-2) — and a member whose repository (its common
    directory) is the hub's own is refused there, before the head is read
    (ORCH-802). The
    ceiling is a colon-separated list in
    which a colon cannot be escaped, so a hub root that holds one leaves
    the list in pieces and git's search climbs (ORCH-767). It answers
    three ways: a commit id; ``None`` where git answers exit 1 with
    nothing on standard error — a repository with no commit yet (F1); and
    a refusal for every other answer, so a failed read is never taken for
    'no commit': a ``.git`` directory git does not read as a repository
    (another ``repos split`` may be making the member, or an interrupted
    ``git init`` left it) and any other failure — a timeout, a git that
    cannot run, a broken repository."""
    from ..state import gitrun

    try:
        located = gitrun.git(
            directory, "rev-parse", "--absolute-git-dir",
            env=_member_ceiling(root)).strip()
    except gitrun.GitError as exc:
        if "not a git repository" in str(exc.stderr or ""):
            raise _not_a_repository(root, directory) from exc
        raise _Refused(
            f"repos split: git could not read the member {name}: {exc} — "
            "run the same command again"
        ) from exc
    try:
        same = os.path.samefile(located, directory / ".git")
    except OSError as exc:
        # the member's .git moved under the read: the same refusal the
        # head's read answers
        raise _not_a_repository(root, directory) from exc
    if not same:
        # the ceiling could not hold git to this folder (a root that holds
        # ':', say): another repository — the hub's own, say — answered in
        # the member's stead. The folders are compared, not the spellings:
        # git answers --absolute-git-dir from its own getcwd and its own
        # realpath, pathlib spells the other side from the root's spelling
        # (fix-hub-split-race-C2-2).
        raise _not_a_repository(root, directory)
    if _is_the_hubs_repository(root, directory, name):
        # ORCH-802, before anything is made: the member's .git is the
        # hub's own repository (a link a person made by hand) — adopting
        # it reads the hub's head for the member and, the head unborn,
        # writes the split's first commit into the hub's repository. The
        # folder is named besides the link: the report's world r06 laid a
        # .git directory moved in by hand, no link, and the remedy carried
        # out is the folder's removal (co-final-product-77-r2-C2-1, K6).
        raise _Refused(
            f"repos split: {directory / '.git'} is the hub's own "
            "repository: a member holds a repository of its own — remove "
            "the link or the folder, give the member a repository of its "
            "own, or name another member"
        )
    _first_commit_places_guard(root, directory, name)
    try:
        head = gitrun.git(directory, "rev-parse", "--verify", "--quiet", "HEAD",
                          env=_member_ceiling(root)).strip()
    except gitrun.GitError as exc:
        stderr = str(exc.stderr or "")
        if exc.returncode == 1 and not stderr.strip():
            return None  # F1: a repository with no commit yet
        if "not a git repository" in stderr:
            raise _not_a_repository(root, directory) from exc
        raise _Refused(
            f"repos split: git could not read the member {name}: {exc} — "
            "run the same command again"
        ) from exc
    return head or None


def _is_the_hubs_repository(root: Path, directory: Path, name: str) -> bool:
    """Whether the member's repository IS the hub's own (ORCH-802): the two
    COMMON directories compared, not the git directories — the member's
    ``git rev-parse --git-common-dir``, asked in the member's folder under
    the member's ceiling (:func:`_member_ceiling`), a relative answer joined
    to that folder, against the hub's own common directory, asked at the
    hub's root; both stated, and compared by stat with
    :func:`os.path.samestat` — the folders are compared, not the spellings.
    The admin folder of a worktree of the hub is not the hub's ``.git``,
    but its common directory is: a member whose ``.git`` links there passes
    the identity check on git directories, and only the common directories
    answer the guard — adopted, the hub's head was read for the member and,
    the head unborn, the split's first commit was written into the hub's
    repository (ORCH-947). It fails closed in every clause
    (co-final-product-77-C1-1): it never answers 'no' where it cannot
    measure — the member's common directory that git cannot answer raises
    the not-a-repository refusal where git names no repository and the
    member read's refusal otherwise, the member's side that cannot be
    stated raises the not-a-repository refusal
    (:func:`_not_a_repository`), and the hub's read whose git cannot answer
    and the hub's side that cannot be stated raise the could-not-be-read
    refusal. A member whose common directory's real path lies outside the
    hub is refused there too, before anything is made — the first commit
    writes into the common directory (ORCH-948's bound, r2-C1-3)."""
    from ..state import gitrun

    try:
        member_answer = gitrun.git(
            directory, "rev-parse", "--git-common-dir",
            env=_member_ceiling(root)).strip()
    except gitrun.GitError as exc:
        if "not a git repository" in str(exc.stderr or ""):
            raise _not_a_repository(root, directory) from exc
        raise _Refused(
            f"repos split: git could not read the member {name}: {exc} — "
            "run the same command again"
        ) from exc
    try:
        hub_answer = gitrun.git(root, "rev-parse", "--git-common-dir").strip()
    except gitrun.GitError as exc:
        raise _Refused(
            "repos split: the hub's own repository could not be read: "
            f"{exc} — run the same command again"
        ) from exc
    member_common = (Path(member_answer) if os.path.isabs(member_answer)
                     else directory / member_answer)
    hub_common = (Path(hub_answer) if os.path.isabs(hub_answer)
                  else root / hub_answer)
    try:
        member_side = os.stat(member_common)
    except OSError as exc:
        # the member's .git moved under the read: the same refusal the
        # identity check before it answers
        raise _not_a_repository(root, directory) from exc
    if not _within_the_hub(root, member_common):
        # ORCH-948 way (A)'s twin, the common directory (r2-C1-3), before
        # anything is made: the first commit's objects and branch ref go
        # into the COMMON directory — a git directory that stands in the
        # hub but keeps its repository outside it (a worktree's admin
        # folder moved in by hand, its commondir absolute elsewhere) would
        # have the split's first commit written outside the hub. Named for
        # the git directory, with ORCH-804's remedies.
        raise _Refused(
            f"repos split: the common directory of the git directory"
            f" {(directory / '.git')} lies outside the hub: move the"
            f" repository under repos/{name}, or name another member"
        )
    try:
        hub_side = os.stat(hub_common)
    except OSError as exc:
        # the hub's git directory cannot be stated: the same refusal the
        # hub read's failure answers — the guard never passes where it
        # cannot measure
        raise _Refused(
            "repos split: the hub's own repository could not be read: "
            f"{exc} — run the same command again"
        ) from exc
    return os.path.samestat(member_side, hub_side)


#: The places a first empty commit of git is written to, asked of git in
#: ONE call (ORCH-1026's ruling; measured on git 2.43.0 by the preparation
#: of the round: the commit's and the empty tree's objects, the branch ref
#: and its log, the index and COMMIT_EDITMSG). Each answer is one line,
#: relative to the folder the question was asked in.
_PLACES_ARGUMENTS = (
    "rev-parse",
    "--git-path", "objects",
    "--git-path", "refs/heads",
    "--git-path", "logs",
    "--git-path", "logs/refs/heads",
    "--git-path", "index",
    "--git-path", "COMMIT_EDITMSG",
)
_PLACES_COUNT = 6


def _under(real_child: Path, real_parent: Path) -> bool:
    """Whether one REAL path lies under another (or is it); both are
    resolved, so the folders are compared, not the spellings."""
    try:
        real_child.relative_to(real_parent)
    except ValueError:
        return False
    return True


def _bare_marker(target: Path, place: Path, *, folder: bool = False) -> bool:
    """One bare-repository marker read of :func:`_the_other_repository`,
    the one rule of the guards at this fourth read (ORCH-1267): an entry
    that is not there, or whose parent is no folder, is not there, as
    today; every other error of the read answers the could-not-be-read
    refusal with the place named, under every interpreter the product
    runs on — pathlib's ``exists()`` and ``is_dir()`` re-raised a
    permission error on Python 3.11 and 3.12 and answered ``False`` from
    3.13 on, and one hub does not answer by its interpreter."""
    try:
        st = os.stat(target)
    except (FileNotFoundError, NotADirectoryError):
        return False  # not there, or its parent is no folder: as today
    except OSError as exc:
        raise _unreadable(place) from exc
    return stat.S_ISDIR(st.st_mode) if folder else True


def _the_other_repository(place: Path) -> Path | None:
    """The repository a place serves: the folder that bears the git
    directory the place lies in — the innermost ``.git`` folder's parent,
    the place itself named where it IS the git directory; a bare
    repository, by the nearest ancestor that holds ``HEAD``, ``objects``
    and ``refs`` (co-final-product-140-C1-3), each entry read by
    :func:`_bare_marker` — not there as today, every other error of the
    read the could-not-be-read refusal with the place named
    (ORCH-1267). ``None`` where no git directory stands on the way — a
    plain folder of the hub is in no repository, and the refusal says so
    in its own words (:func:`_shares_refusal`)."""
    if place.name == ".git":
        return place.parent
    for ancestor in place.parents:
        if ancestor.name == ".git":
            return ancestor.parent
    for ancestor in (place, *place.parents):
        if (_bare_marker(ancestor / "HEAD", place)
                and _bare_marker(ancestor / "objects", place, folder=True)
                and _bare_marker(ancestor / "refs", place, folder=True)):
            return ancestor
    return None


def _shares_refusal(place: Path) -> _Refused:
    """The refusal for a place of the first commit that lies in another
    repository inside the hub (ORCH-1027's wording), or — where the place
    lies in no git directory at all, a plain folder of the hub — a
    sentence of its own that says so, never that a folder is a repository
    (co-final-product-140-C1-3)."""
    other = _the_other_repository(place)
    if other is None:
        return _Refused(
            "repos split: the first commit's place"
            f" {place} lies in the hub outside the member's git"
            " directory: give the member a repository of its own, or"
            " name another member"
        )
    return _Refused(
        "repos split: the first commit's place"
        f" {place} lies in the repository {other} — a member holds a"
        " repository of its own: give the member a repository of its"
        " own, or name another member"
    )


def _first_commit_places_guard(root: Path, directory: Path, name: str) -> None:
    """ORCH-1026, ORCH-1027, asked where the hub's-own check is asked —
    before the head is read and before anything is made, at the
    validation and at the making both. The split writes its first commit
    only into a git directory that lies inside the hub and is the
    member's own: the places a first commit is written to are asked of
    git (:data:`_PLACES_ARGUMENTS`) in the member's folder under the
    member's ceiling, each answer's real path taken, and the object
    directory's own entries are listed once, no walk below it, an entry
    that is a link treated as a place.

    A place outside the hub is refused with ORCH-804's remedies and the
    place named; a place in the hub's own repository with ORCH-802's
    sentence; a place in another repository of the hub — and a member
    whose common directory is not its own git directory, the admin
    folder of a worktree of another repository moved in by hand — with
    the one sentence that names that repository and the remedy
    (ORCH-1027's ruling, way (a)); a place in no git directory at all, a
    plain folder of the hub, with a sentence of its own
    (co-final-product-140-C1-3). The places are judged before the first
    arm is raised, and the order of the refusals for a member that is
    several things at once is the order as the code stands in it: the
    common directory's verdicts of :func:`_is_the_hubs_repository`
    first, outside the hub among them, then the places — the hub's own,
    outside the hub, the first arm of ORCH-1027, another repository —
    or no repository — inside the hub last
    (co-final-product-140-C1-4).

    It fails closed in every clause: git that cannot answer raises the
    member read's refusal, a path that cannot be stated or read raises
    the could-not-be-read refusal
    (:func:`_unreadable`, co-final-product-77-r2-C2-2) — a link that
    leads back to itself among them, under every interpreter the
    product runs on: the stat that asks a place again answers the
    could-not-be-read refusal for ELOOP alone, every other error of
    the stat judged as today (co-final-product-140-r2-C2-1). What the
    guard does not look at is said on
    the command's page: a hard link, a mount, and a link that stands
    deeper inside the object directory, the refs or the logs than the
    places named."""
    from ..state import gitrun

    def real(path: Path) -> Path:
        try:
            resolved = path.resolve()
        except (OSError, RuntimeError) as exc:
            # RuntimeError: the link loop's own raise on 3.11 and 3.12
            raise _unreadable(path) from exc
        try:
            os.stat(path)
        except (FileNotFoundError, NotADirectoryError):
            pass  # a place the first commit makes is not there yet
        except OSError as exc:
            # ELOOP alone ends the measure: a link that names itself,
            # which the non-strict resolve raises nothing for on 3.13
            # and later; every other error of the stat is judged as
            # today, as on the base (co-final-product-140-r2-C2-1, the
            # ruling's letter)
            if exc.errno == errno.ELOOP:
                raise _unreadable(path) from exc
        return resolved

    # the member's common directory, asked as the hub's-own check asks it
    try:
        member_answer = gitrun.git(
            directory, "rev-parse", "--git-common-dir",
            env=_member_ceiling(root)).strip()
    # the places guard's own read, beside the hub's-own check's; the
    # could-not-answer answers are the landed guard's, word for word

    except gitrun.GitError as exc:
        if "not a git repository" in str(exc.stderr or ""):
            raise _not_a_repository(root, directory) from exc
        raise _Refused(
            f"repos split: git could not read the member {name}: {exc} — "
            "run the same command again"
        ) from exc
    member_common = real(
        Path(member_answer) if os.path.isabs(member_answer)
        else directory / member_answer)
    try:
        member_side = os.stat(member_common)
        own_side = os.stat(directory / ".git")
    except OSError as exc:
        # the member's .git moved under the read: the same refusal the
        # identity check before this guard answers
        raise _not_a_repository(root, directory) from exc
    # ORCH-1027, way (a), first arm: the common directory is not this
    # member's own git directory — the first commit would be written into
    # the repository the common directory holds, which is not the
    # member's. Judged here, raised in the order the code stands in, after
    # the places: the hub's own first, outside the hub next, the arm,
    # another repository inside the hub last (co-final-product-140-C1-4;
    # the former comment said ordered behind, but raised before any place
    # was judged).
    arm = None if os.path.samestat(member_side, own_side) else member_common

    try:
        answers = gitrun.git(directory, *_PLACES_ARGUMENTS,
                             env=_member_ceiling(root)).splitlines()
    except gitrun.GitError as exc:
        if "not a git repository" in str(exc.stderr or ""):
            raise _not_a_repository(root, directory) from exc
        raise _Refused(
            f"repos split: git could not read the member {name}: {exc} — "
            "run the same command again"
        ) from exc
    places = [line.strip() for line in answers if line.strip()]
    if len(places) != _PLACES_COUNT:
        # fail closed: a git that cannot answer the places is a member
        # git cannot read
        raise _Refused(
            f"repos split: git could not read the member {name}: the"
            " places of the first commit — run the same command again"
        )

    try:
        hub_answer = gitrun.git(root, "rev-parse", "--git-common-dir").strip()
    # the places guard's own hub read; its could-not-be-read refusal is
    # the landed guard's, word for word
    except gitrun.GitError as exc:
        raise _Refused(
            "repos split: the hub's own repository could not be read: "
            f"{exc} — run the same command again"
        ) from exc
    hub_common = real(
        Path(hub_answer) if os.path.isabs(hub_answer) else root / hub_answer)
    hub_real = real(root)

    in_the_hubs_own: list[Path] = []
    outside: list[Path] = []
    another_inside: list[Path] = []

    def place_verdicts(spelled: Path) -> None:
        place = real(spelled if os.path.isabs(spelled)
                     else directory / spelled)
        if _under(place, hub_common):
            in_the_hubs_own.append(place)
        elif not _under(place, hub_real):
            outside.append(place)
        elif not _under(place, member_common):
            another_inside.append(place)

    for line in places:
        place_verdicts(Path(line))
    # the object directory's own entries, listed once, no walk below it
    # (ORCH-1026 way (ii), measured: a fan-out folder of the empty tree
    # that is a link leads the first commit's object outside)
    try:
        with os.scandir(member_common / "objects") as entries:
            links = [Path(entry.path) for entry in entries if entry.is_symlink()]
    except OSError as exc:
        raise _unreadable(member_common / "objects") from exc
    for entry in links:
        place_verdicts(entry)

    # the raises in the order the code stands in: the hub's own, outside,
    # the first arm, another repository inside the hub
    # (co-final-product-140-C1-4)
    for place in in_the_hubs_own:
        raise _Refused(
            "repos split: the first commit's place"
            f" {place} lies in the hub's own repository: a member holds"
            " a repository of its own — remove the link or the folder,"
            " give the member a repository of its own, or name another"
            " member"
        )
    for place in outside:
        raise _Refused(
            "repos split: the first commit's place"
            f" {place} lies outside the hub: move the repository under"
            f" repos/{name}, or name another member"
        )
    if arm is not None:
        raise _shares_refusal(arm)
    for place in another_inside:
        raise _shares_refusal(place)


def _nearest_unsearchable(root: Path, path: Path) -> Path:
    """The shallowest folder on the way from the hub's root to ``path``
    that cannot be searched, the link's own way included — a ``path``
    that is a link is itself named where its own lookup errs, never a
    folder its way lies through, because the lookup of ``<link>/.``
    follows the link: looking a name up inside a folder wants that
    folder's search permission alone, so each folder on the way is asked
    for the lookup of one name inside it — ``<folder>/.`` spelled as a
    string, where a ``pathlib`` join would drop the dot — and the first
    whose lookup errs is named, the remedy the could-not-be-read sentence
    names carried out on the path it names, then the same command again,
    a split made or another, true refusal, never the same sentence again
    (co-final-product-140-r2-C2-3: ``repos/`` itself without
    search — the member's own path named there answers a chmod the person
    cannot make; co-final-product-227-C2-1: the member's ``.git`` named
    where its link's way errs on it). Held by
    tests/unit/test_co_final_product_140_round.py::
    test_the_unreadable_remedy_as_written_ends_in_a_split and
    tests/unit/test_co_final_product_140_round.py::
    test_the_remedy_ends_in_a_split_or_in_another_true_refusal."""
    folder = root
    candidates = [root]
    for part in path.relative_to(root).parts:
        folder = folder / part
        candidates.append(folder)
    for candidate in candidates:
        try:
            # the dot spelled as a string: pathlib drops a ``.`` component
            # while parsing, and the lookup of the dot is the ask
            os.stat(os.path.join(candidate, "."))
        except OSError:
            return candidate
    return path


def _unreadable(path: Path) -> _Refused:
    """The could-not-be-read refusal, the guards' third answer
    (co-final-product-77-r2-C2-2): the path named, and — once the cause is
    taken, a read and search permission given or a link repaired — the
    same command again, the remedy a cause that lasts admits (ORCH-1169's
    ruling; a link that leads back to itself repaired among them; the
    words ruled by the orchestrating session, 14:36 on 2026-12-07,
    co-final-product-140-r2-C2-3: read and search). What is named is a
    path the remedy can be carried out on: the member's ``.git`` where
    its link's way errs on it, the member folder where the read wanted
    its search, the nearest folder on the way to the ``.git`` whose
    lookup errs otherwise (:func:`_nearest_unsearchable`,
    co-final-product-227-C2-1) — never the
    outside-the-hub sentence, which would be untrue of a link inside the
    hub."""
    return _Refused(
        f"repos split: the path {path} could not be read: give it read"
        " and search permission or repair the link, then run the same"
        " command again"
    )


def _within_the_hub(root: Path, path: Path) -> bool:
    """Whether a member folder's real path lies under the hub's own
    (ORCH-804): a folder that links outside the hub is refused before
    anything is made, untouched — the entry's ``path`` and the exclude
    line would name the folder the link answers, never the link.

    Three answers (co-final-product-77-r2-C2-2): inside, outside, and the
    could-not-be-read refusal where a path cannot be read at all.
    ``Path.resolve`` in its non-strict form raises ``RuntimeError`` for a
    link that leads back to itself on Python 3.11 and 3.12 and raises
    nothing on 3.13 and later (there it answers the link's own path), and
    under 3.11 and 3.12 the ``readlink`` inside posixpath stands outside
    the non-strict try, so a link that cannot be read at that moment ends
    the measure: answered by the typed refusal, fail closed, never taken
    for 'outside' — the resolve takes ``RuntimeError`` beside
    ``OSError``, and where it raises nothing the path is asked once more
    by a stat, whose ``ELOOP`` — a link that names itself — alone ends
    the measure, every other error of the stat judged as today
    (co-final-product-140-r2-C2-1); a folder not there yet is no error
    and is judged as today (co-final-product-140-r2, one rule for every
    path the guards resolve)."""
    try:
        real = path.resolve()
        hub_real = Path(root).resolve()
    except (OSError, RuntimeError) as exc:
        raise _unreadable(path) from exc
    try:
        os.stat(path)
    except (FileNotFoundError, NotADirectoryError):
        pass  # a folder the first commit makes is not there yet
    except OSError as exc:
        # ELOOP alone ends the measure (a link that loops); every other
        # error of the stat is judged as today
        # (co-final-product-140-r2-C2-1)
        if exc.errno == errno.ELOOP:
            raise _unreadable(path) from exc
    try:
        real.relative_to(hub_real)
    except ValueError:
        return False
    return True


def _git_directory_within_the_hub(root: Path, path: Path) -> bool:
    """Whether a member's git directory's real path lies under the hub's own
    (ORCH-948): a ``.git`` that links to a git directory kept outside the
    hub is refused before anything is made — with no commit yet, the split's
    first commit would be written where the link leads, outside the hub.
    Asked of the git directory; :func:`_within_the_hub` asks it of the
    folder. Three answers, like that one
    (co-final-product-77-r2-C2-2): inside, outside, and the
    could-not-be-read refusal where a path cannot be read. Its
    non-strict resolve raises ``RuntimeError`` for a link that leads back
    to itself on Python 3.11 and 3.12 and raises nothing on 3.13 and
    later; under 3.11 and 3.12 the ``readlink`` inside posixpath stands
    outside the non-strict try and re-raises it, so a ``.git`` link that
    cannot be read at that moment is answered by the typed refusal, fail
    closed, never taken for 'outside' and never left to the internal
    error — the resolve takes ``RuntimeError`` beside ``OSError``, and
    where it raises nothing the git directory is asked once more by a
    stat, whose ``ELOOP`` — a link that names itself — alone ends the
    measure, every other error of the stat judged as today
    (co-final-product-140-r2-C2-1, one rule for every path the guards
    resolve)."""
    try:
        real = (path / ".git").resolve()
        hub_real = Path(root).resolve()
    except (OSError, RuntimeError) as exc:
        raise _unreadable(path / ".git") from exc
    try:
        os.stat(path / ".git")
    except (FileNotFoundError, NotADirectoryError):
        pass  # a git directory the first commit makes is not there yet
    except OSError as exc:
        # ELOOP alone ends the measure (a link that loops); every other
        # error of the stat is judged as today
        # (co-final-product-140-r2-C2-1)
        if exc.errno == errno.ELOOP:
            raise _unreadable(path / ".git") from exc
    try:
        real.relative_to(hub_real)
    except ValueError:
        return False
    return True


def _relative(root: Path, path: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()


# ----------------------------------------------------------- the exclude ---


def _exclude_line(root: Path, member: Path) -> None:
    """The member's path in the hub's ``.git/info/exclude`` (5.2, in order:
    init, commit, exclude line, then the append) — a member is excluded from
    the hub, so its checkouts never show in the hub's git status. Bytes, the
    discipline of :func:`vsdd.state.mount.ensure_excludes` (the tree's writer
    of the exclude lines, whose config-driven call after the append writes
    the same line): added, never removed; a not-UTF-8 file keeps every byte;
    the person's last line is closed first, so an appended pattern never
    glues onto it.

    Where a link stands on the way from the hub's root to the member, one
    more line, the link's own path anchored at the hub's root, without a
    slash at its end (ORCH-950's ruling, way (b)): a pattern that ends
    in a slash matches folders alone and covers no link, so the link
    itself would show in the hub's ``git status``; and a pattern with no
    leading slash matches at any depth, so an unanchored ``repos`` would
    hide the person's untracked ``src/repos/`` paths from the hub's
    ``git status`` (co-final-product-140-C1-1). The entry's ``path`` and
    the first line still name the folder the link answers."""
    info = root / ".git" / "info"
    info.mkdir(parents=True, exist_ok=True)
    path = info / "exclude"
    try:
        current = path.read_bytes()
    except FileNotFoundError:
        current = b""
    owed = [_line_bytes(root, member)]
    link = _link_line_bytes(root, member)
    if link is not None:
        owed.append(link)
    lines = current.splitlines()
    missing = [line for line in owed if line not in lines]
    if not missing:
        return
    text = current
    if text and not text.endswith(b"\n"):
        text += b"\n"
    for line in missing:
        text += line + b"\n"
    from ..state.store import write_via_tmp

    write_via_tmp(path, text)


def _line_bytes(root: Path, member: Path) -> bytes:
    return _relative(root, member).rstrip("/").encode("utf-8") + b"/"


def _link_line_bytes(root: Path, member: Path) -> bytes | None:
    """The first link on the way from the hub's root to the member, by its
    own relative path, anchored at the hub's root with a leading slash
    and with no slash at its end (ORCH-950, way (b); the anchor of
    co-final-product-140-C1-1 — unanchored, ``repos`` matches at any
    depth and the hub's ``git status`` loses the person's untracked
    ``src/repos/`` paths); ``None`` where the way holds no link. Spelled
    from the root as the command was given it, as the line beside it
    is."""
    way = root
    for part in member.relative_to(root).parts:
        way = way / part
        if way.is_symlink():
            anchored = "/" + way.relative_to(root).as_posix()
            return anchored.encode("utf-8")
    return None


# ------------------------------------------------------------- the append ---


def _append_entries(root: Path, made: list[dict]) -> None:
    """One append for all the new members, under ``flush.lock`` (3.2): the
    new text parses to the old data plus these entries, passes the loader —
    the loader measures the candidate text, not the file — and keeps the old
    text as its prefix. The names are judged again inside the lock: a split
    that ran beside this one wrote first, and its members are adopted, not
    appended twice. A measurement that fails writes nothing (the answer is
    ``entries as they stand``)."""
    import tomllib

    from ..config import loads
    from ..state.store import StoreBusy, locked, write_via_tmp

    path = Path(root) / ".factory" / "factory.toml"
    try:
        with locked(root, "flush.lock"):
            old_text = path.read_text(encoding="utf-8")
            old_data = tomllib.loads(old_text)
            present = {str(row.get("name", "")) for row in (old_data.get("repo") or [])}
            made_now = [row for row in made if row["name"] not in present]
            if not made_now:
                return  # a concurrent split wrote them: adopted, nothing appended
            block = old_text
            if block and not block.endswith("\n"):
                block += "\n"
            block += "\n"
            for row in made_now:
                block += "[[repo]]\n"
                block += f"name = {_toml_value(row['name'])}\n"
                block += f"path = {_toml_value(row['path'])}\n"
                block += f"url = {_toml_value(row['url'])}\n"
                block += "\n"
            _measured_append(old_text, old_data, block, made_now)
            try:
                loads(block, path)  # the loader takes the candidate text
            except Exception as exc:
                raise _Refused(f"repos split: the configuration edit does not load: {exc}")
            write_via_tmp(path, block.encode("utf-8"))
    except StoreBusy as exc:
        raise _Refused(
            f"repos split: the flush lock is busy: {exc} — run the same command again"
        ) from exc
    except (tomllib.TOMLDecodeError, OSError, ValueError) as exc:
        raise _Refused(f"repos split: the configuration edit was refused: {exc}") from exc


def _measured_append(old_text: str, old_data: dict, new_text: str, made: list[dict]) -> None:
    """The write's measurement (3.2): the new data is the old plus the new
    entries and nothing else; the old text is the new text's prefix."""
    import tomllib

    if not new_text.startswith(old_text):
        raise _Refused("repos split: the edit lost an old line")
    new_data = tomllib.loads(new_text)
    for key, value in old_data.items():
        if key != "repo" and new_data.get(key) != value:
            raise _Refused(f"repos split: the edit changed the {key} table")
    keys = ("name", "path", "url")
    old_rows = [
        {name: str(row.get(name, "")) for name in keys} for row in (old_data.get("repo") or [])
    ]
    new_rows = [
        {name: str(row.get(name, "")) for name in keys} for row in (new_data.get("repo") or [])
    ]
    expected = old_rows + [{name: row[name] for name in keys} for row in made]
    if new_rows != expected:
        raise _Refused("repos split: the edit changed an old [[repo]] row")


def _toml_value(value: str) -> str:
    """A TOML basic string, the form ``cmd_init`` writes ``[[repo]]`` rows
    with (:func:`vsdd.state.detection._toml_value`'s)."""
    from ..state.detection import _toml_value as one

    return one(value)
