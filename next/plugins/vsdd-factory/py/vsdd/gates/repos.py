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
anything is made (ORCH-802, ORCH-804, ORCH-948). A kill between the first
commit and the append leaves a repository and no entry, which the next run
adopts (5.2).
"""

from __future__ import annotations

import os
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
    the grammar (``bad_name``, M5), the path free — a directory that holds
    files and no ``.git`` directory is refused, an empty one is free, a
    repository there is adopted (5.3), a folder whose real path lies
    outside the hub is refused (ORCH-804), and so is a member whose git
    directory's real path lies outside the hub (ORCH-948), a ``.git``
    directory git does not read as a repository is refused, untouched
    (ORCH-767), and so is a member whose repository (its common directory)
    is the hub's own (ORCH-802).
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
    if path.exists() and any(path.iterdir()) and not (path / ".git").is_dir():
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
    to settle (:data:`_BRIEF_OPEN`), else ``brief``."""
    from ..state.decisions import decision_status, latest_decision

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
    accepts, brief_detail = _spec_accepts(root)
    if accepts:
        raise _Refused(_M4 + "run /vsdd-factory:spec")
    if brief_detail == "the brief decision is open":
        raise _Refused(_M4 + _BRIEF_OPEN)
    raise _Refused(_M4 + "run /vsdd-factory:brief")


def _route_step(root: Path) -> str:
    """The hub route's own answer for this state, read without writing
    (:func:`vsdd.state.route.next_step`): a workflow answer is shown as
    ``run /vsdd-factory:<command>``, with ``stage=<s>`` when the answer
    names a stage; a human answer by its reason (WR-hub-run-11)."""
    from ..state.route import next_step

    answer = next_step(root)
    args = answer.get("args") or {}
    if answer.get("kind") == "workflow":
        step = f"run /vsdd-factory:{answer.get('command', '')}"
        stage = str(args.get("stage", "") or "")
        if stage:
            step += f" stage={stage}"
        return step
    return str(args.get("reason", "") or "")


def _spec_accepts(root: Path) -> tuple[bool, str]:
    """Whether the ``spec`` survey accepts the state: its frame's own
    precondition rows — ``cycle_open`` and ``brief_approved`` — read met,
    read without beginning a run, the route's ``could run`` form of
    :func:`vsdd.state.preconditions.check` (WR-hub-run-11). The second
    answer is the ``brief_approved`` row's detail when that row is the one
    unmet: the survey's own refusal text, which the remedy must agree
    with."""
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
        return False, ""
    cycle = str(open_cycles[0].get("id", "") or "")
    rows = preconditions.check(root, "spec", cycle=cycle, hooks_alive=None)
    unmet_brief = next((row for row in rows
                        if row["name"] == "brief_approved" and not row["met"]),
                       None)
    met = all(row["met"] for row in rows
              if row["name"] in ("cycle_open", "brief_approved"))
    detail = "" if unmet_brief is None else str(unmet_brief.get("detail", "") or "")
    return met, detail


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
    close opens the ``spec`` decision (D8)."""
    from ..state import hub as SH

    return any(not SH.baselined(root, row["name"])
               for row in current_entries(root))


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
        # writes the split's first commit into the hub's repository.
        raise _Refused(
            f"repos split: {directory / '.git'} is the hub's own "
            "repository: a member holds a repository of its own — remove "
            "the link, give the member a repository of its own, or name "
            "another member"
        )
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


def _within_the_hub(root: Path, path: Path) -> bool:
    """Whether a member folder's real path lies under the hub's own
    (ORCH-804): a folder that links outside the hub is refused before
    anything is made, untouched — the entry's ``path`` and the exclude
    line would name the folder the link answers, never the link."""
    try:
        path.resolve().relative_to(Path(root).resolve())
    except ValueError:
        return False
    return True


def _git_directory_within_the_hub(root: Path, path: Path) -> bool:
    """Whether a member's git directory's real path lies under the hub's own
    (ORCH-948): a ``.git`` that links to a git directory kept outside the
    hub is refused before anything is made — with no commit yet, the split's
    first commit would be written where the link leads, outside the hub.
    Asked of the git directory; :func:`_within_the_hub` asks it of the
    folder. Only the not-under answer is caught: ``Path.resolve`` in its
    non-strict form raises no ``OSError`` for a git directory it cannot
    walk, and the caller's ``.exists()`` keeps a link loop's
    ``RuntimeError`` away, so an ``OSError`` half here would be a clause no
    run reaches (co-final-product-77-r2-C1-2)."""
    try:
        (path / ".git").resolve().relative_to(Path(root).resolve())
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
    glues onto it."""
    info = root / ".git" / "info"
    info.mkdir(parents=True, exist_ok=True)
    path = info / "exclude"
    try:
        current = path.read_bytes()
    except FileNotFoundError:
        current = b""
    if _line_bytes(root, member) in current.splitlines():
        return
    text = current
    if text and not text.endswith(b"\n"):
        text += b"\n"
    text += _line_bytes(root, member) + b"\n"
    from ..state.store import write_via_tmp

    write_via_tmp(path, text)


def _line_bytes(root: Path, member: Path) -> bytes:
    return _relative(root, member).rstrip("/").encode("utf-8") + b"/"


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
