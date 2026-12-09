"""The git layer of the worktree library (topics/worktrees.md; plan survey.md
3.3, decisions D5, D17, D20 and D33-13).

One creator of story worktrees, so paths cannot disagree. This module holds
only git: no record access. The base a story branch is cut from is read by
:func:`target_head` and recorded by ``vsdd.state.admission.record_base``, so
the descent checks everywhere use a recorded commit, never a branch name.

Branch and worktree are made by separate commands (D20): a refused
``worktree add -b`` would leave a branch whose retry fails, while a branch
made alone is found again by the next call, which then adds the worktree. The
branch is created at a commit id and never from a remote-tracking name, so
git gives it no upstream by accident (decision D33-25).

With the Bash sandbox on, a git call cannot write under ``.git/worktrees/``
(probe of 2026-11-24, ``topics/platform-proven-2.md`` item 41). Such a
failure raises :class:`WorktreeError` of code ``not_permitted`` with an error
that holds the word ``sandbox`` and git's own line, and undoes nothing: the
next call finishes from what the refused one left.
"""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path

from .store import root_of, safe_segment

__all__ = ["unit_tree"]  # the facade lists only state-api names

CODES = ("git", "occupied", "branch_mismatch", "not_descendant", "missing", "not_permitted",
         "hub")


class WorktreeError(Exception):
    """A worktree-library failure with a machine-readable code.

    Codes are :data:`CODES`: ``git`` (a git failure, configuration included),
    ``occupied`` (the story's path exists and is no usable worktree),
    ``branch_mismatch`` (the worktree is not on the story's branch),
    ``not_descendant`` (the branch does not descend from the base),
    ``missing`` (the worktree is gone) and ``not_permitted`` (the Bash
    sandbox refused a write under ``.git/worktrees/``; run outside it).
    """

    def __init__(self, code: str, message: str | None = None):
        super().__init__(message or code)
        self.code = code
        self.message = message or code


def _git(cwd, *args: str, check: bool = True, timeout: int = 60) -> str:
    """S1's git, with every failure classified (D20). Called through the
    module so a test can patch ``vsdd.state.gitrun.git``."""
    from . import gitrun

    try:
        return gitrun.git(cwd, *args, check=check, timeout=timeout)
    except gitrun.GitError as exc:
        raise _classified(str(exc), exc.stderr) from exc


def _classified(message: str, stderr: str) -> WorktreeError:
    # Only git's own refusal is the sandbox: the word may also sit in a path
    # argument of an ordinary failure (ORDER.md rule 11).
    tail = (stderr or "").strip()
    if "operation not permitted" in tail.lower():
        # A GitError message already ends with its stderr (gitrun builds it
        # so): appending it again repeated git's sentence, as the plain join
        # below repeated it before (fix-feature-dead-end-C2-5).
        said = "" if message.endswith(tail) else f" git said: {tail}"
        return WorktreeError(
            "not_permitted",
            f"sandbox: {message} (the Bash sandbox refuses writes under .git/worktrees; "
            f"run the command outside the sandbox){said}",
        )
    # A GitError message already ends with its stderr (gitrun builds it so):
    # appending it again made every relayed answer carry git's sentence twice
    # (fix-feature-dead-end-C2-5). Append it only when the message is short
    # of it.
    if tail and message.endswith(tail):
        return WorktreeError("git", message)
    return WorktreeError("git", f"{message} {tail}".strip())


def _worktree_add(root, *args: str) -> str:
    """``git worktree add`` after a prune: a directory removed outside git
    (by hand, or by a kill inside ``worktree remove``) leaves its
    registration behind, and every later add refuses until then."""
    _git(root, "worktree", "prune")
    return _git(root, "worktree", "add", *args)


# -------------------------------------------------------------------- paths ---


def _base(root) -> Path:
    return root_of(root) / ".worktrees"


def _git_root(root, repo: str = "", path=None, *, hub_ok: bool = False) -> Path:
    """The repository the git of one ``repo=""`` call runs at: the main
    checkout of an existing linked worktree at ``path`` — which must be the
    project root or a member's directory (else ``occupied``), whatever
    ``repo`` is (5.3, WR-hub-state-2) — else the member's directory, else
    the root in a single project. At a hub a call that names no member is
    ``WorktreeError("hub")`` (M8) — unless ``hub_ok`` (the quick spike's
    limit, HS-4: its worktree is the hub repository's own, reading the
    members by path)."""
    root = root_of(root)
    if path is not None:
        main = _main_checkout_of(path)
        if main is not None:
            if repo:
                directory = _member_directory(root, repo)
                if main != directory:
                    raise WorktreeError(
                        "occupied",
                        f"{Path(path)} is a worktree of {main}, not of the member "
                        f"{repo}; nothing here moves another checkout's worktree",
                    )
                return main
            if main != root and not _is_member_directory(root, main):
                raise WorktreeError(
                    "occupied",
                    f"{Path(path)} is a worktree of {main}, not of this project; "
                    "nothing here moves another checkout's worktree",
                )
            return main
    if repo:
        return _member_directory(root, repo)
    if _at_hub(root):
        if hub_ok:
            return root
        raise WorktreeError(
            "hub",
            "delivery at a hub is not built in this release",
        )
    return root


def _is_member_directory(root, main) -> bool:
    """Whether ``main`` is a member's directory of the project at ``root``
    (5.3). A configuration that does not load names no member."""
    from ..hub import entries as hub_entries, member_dir as member_directory
    from ..hub import HubError

    config = _config(root)
    if config is None:
        return False
    for entry in hub_entries(config):
        try:
            if member_directory(root, entry) == main:
                return True
        except HubError:
            continue  # a bad entry is no member's directory
    return False


def _at_hub(root) -> bool:
    from .. import hub as vh
    from ..config import ConfigError, load as load_config

    path = root_of(root) / ".factory" / "factory.toml"
    try:
        config = load_config(path)
        return vh.is_hub(config)
    except ConfigError as exc:
        if not path.is_file():
            return False  # no project is no hub (the verify lint's tie)
        # a configuration that is there and does not load is loud (5.1):
        # git never runs at the hub root because the layout could not be
        # read (WR-hub-state-16)
        raise WorktreeError("git", f"the configuration does not load: {exc}") from exc
    except OSError:
        return False


def _main_checkout_of(path) -> Path | None:
    from ..project import main_checkout

    try:
        found = main_checkout(path)
    except OSError:
        return None
    return Path(found) if found else None


def _member_directory(root, repo: str) -> Path:
    from ..config import ConfigError, load as load_config
    from ..hub import HubError, member_entry, member_dir as member_directory

    try:
        config = load_config(root / ".factory" / "factory.toml")
    except (ConfigError, OSError) as exc:
        raise WorktreeError("git", f"the configuration does not load: {exc}") from exc
    entry = member_entry(config, repo)
    if entry is None:
        raise WorktreeError("git", f"--repo {repo} is no [[repo]] entry")
    try:
        return member_directory(root, entry)
    except HubError as exc:
        raise WorktreeError("git", str(exc)) from exc




def story_path(root, story: str) -> Path:
    """``<root>/.worktrees/<story>`` — the path ``classify_worktree`` gives
    for the id, so the layout and this library cannot disagree. No git, so
    safe on the hook path. An id outside the story grammar refuses."""
    name = safe_segment(story)
    from ..project import classify_worktree

    classified = classify_worktree(name)
    if classified is None or classified.kind != "story":
        raise WorktreeError("missing", f"{story!r} is not a story id the worktree layout knows")
    return root_of(root) / classified.path


def integration_path(root, repo: str = "") -> Path:
    """``<root>/.worktrees/_integration`` — the path ``classify_worktree``
    gives the integration entry; with ``repo``, the member's own at
    ``_integration/<repo>/``. At a hub the hub level names no integration
    worktree of its own: ``WorktreeError("hub")`` (wave-4 ORDER.md 9.4)."""
    from ..hub import member_entry

    root = root_of(root)
    if not repo:
        if _at_hub(root):
            raise WorktreeError(
                "hub",
                "the integration worktree of a hub names a member: integration_path"
                " takes the member's repo",
            )
        from ..project import classify_worktree

        classified = classify_worktree("_integration")
        return root / classified.path
    entry = member_entry(_config(root) or {}, repo)
    if entry is None and _at_hub(root):
        raise WorktreeError("git", f"--repo {repo} is no [[repo]] entry")
    from ..project import classify_worktree

    classified = classify_worktree("_integration")
    return root / classified.path / repo


def branch_name(config, story: str) -> str:
    """The story branch of ``story``, from ``[branches].story``
    (``story/{id}``): the pattern's literal prefix and the id."""
    data = getattr(config, "data", config)
    branches = data.get("branches", {}) if isinstance(data, dict) else {}
    pattern = branches.get("story", "story/{id}") if isinstance(branches, dict) else "story/{id}"
    prefix, _, _ = str(pattern).partition("{")
    return prefix + story


def _config(root: Path):
    """The project configuration, or ``None`` when it does not load; the
    branch names then fall back to the design defaults."""
    from ..config import load

    try:
        return load(root / ".factory" / "factory.toml")
    except Exception:
        return None


# ---------------------------------------------------------------- the target ---


def _delivery_mode(config) -> str:
    """The project's delivery mode, read the one way ``target_head`` reads
    it: the key absent means ``pr`` (D33-13). A configuration handed as
    ``None`` reads as a project with no delivery record."""
    data = getattr(config, "data", config)
    if not isinstance(data, dict):
        data = {}
    delivery = data.get("delivery", {}) if isinstance(data.get("delivery", {}), dict) else {}
    return delivery.get("mode", "pr")


def target_head(root, config, *, timeout: int = 60) -> tuple[str, str]:
    """The branch a story is delivered to, and its commit now.

    ``[branches].integration`` in ``local`` mode; in ``pr`` mode the remote
    head after a fetch, the remote taken from the target branch's upstream
    (decision D33-13) — never a remote name in code. ``timeout`` is the
    fetch's limit in seconds (the survey's one remote budget, P4); every
    other caller keeps the default 60.
    """
    root = root_of(root)
    data = getattr(config, "data", config)
    if not isinstance(data, dict):
        data = {}
    branches = data.get("branches", {}) if isinstance(data.get("branches", {}), dict) else {}
    integration = branches.get("integration", "develop")
    mode = _delivery_mode(config)
    if mode != "pr":
        return integration, _git(root, "rev-parse", integration)
    return integration, _remote_head(root, integration, timeout=timeout)


def _remote_head(root: Path, branch: str, *, timeout: int = 60) -> str:
    """Fetch ``refs/heads/<branch>`` from the branch's upstream and return the
    remote-tracking head (decision D33-13).

    The choice of remote is :func:`vsdd.state.remotes.branch_remote`'s — the
    one home of T-REMOTE's answer, read here as the push reads it
    (WB-team-core-2, with the remainder of WR-records-locks-F1-5). Its
    message carries the remedy, and its ``single`` answer is the one
    remote, so the fresh join with no upstream and no tracking ref is
    served where ``git branch --set-upstream-to`` failed outright. A
    ``timeout`` of 0 or less raises before any git call is made (P4): the
    survey's remote budget is spent."""
    from .remotes import branch_remote

    if timeout <= 0:
        raise WorktreeError("git", f"no time left to fetch {branch}")
    choice = branch_remote(root, branch)
    if not choice.ok:
        raise WorktreeError("git", choice.message)
    remote = choice.remote
    want = f"refs/heads/{branch}"
    # The leading plus: a remote branch a person force-pushed must wind the
    # tracking ref back, or the fetch refuses non-fast-forward and the head
    # reads stale (finding D33-33). The person's own branch is not moved.
    _git(root, "fetch", remote, f"+{want}:refs/remotes/{remote}/{branch}", timeout=timeout)
    return _git(root, "rev-parse", f"refs/remotes/{remote}/{branch}")


# ----------------------------------------------------------------- helpers ---


def _checked_branch(path: Path) -> tuple[str, str]:
    """The state of the ``HEAD`` at ``path``, in gitfs.head_name's three
    answers (the ruling on widen-rules-order-r7-C1-4): ``("branch", name)``,
    ``("detached", commit)`` — a detached head reads back as the commit
    itself, never a branch — or ``("unreadable", "")`` for a ``HEAD`` that
    is not in a form git writes (a link, another spacing). The detached
    state and the unreadable one are kept apart: the ``branch_mismatch``
    refusals name them differently."""
    from ..project import read_branch

    name = read_branch(path)
    if name is None:
        return "unreadable", ""
    # A detached head reads back as the commit itself: not a branch.
    if len(name) == 40 and all(ch in "0123456789abcdef" for ch in name):
        return "detached", name
    return "branch", name


def _branch_mismatch(where: str, state: str, checked: str, branch: str) -> WorktreeError:
    """The ``branch_mismatch`` refusal for the checked-out state: an
    unreadable ``HEAD`` carries its own remedy
    (widen-rules-order-r7-C1-4)."""
    if state == "unreadable":
        return WorktreeError(
            "branch_mismatch",
            f"{where} is on a HEAD that is not in a form git writes; "
            f"set it again with git switch {branch}",
        )
    if state == "detached":
        return WorktreeError(
            "branch_mismatch",
            f"{where} is on a detached head, not {branch}",
        )
    return WorktreeError("branch_mismatch", f"{where} is on {checked}, not {branch}")


def _ref_exists(repo: Path, branch: str) -> bool:
    out = _git(repo, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}", check=False)
    return bool(out.strip())


def branch_exists(root, branch: str) -> bool:
    """Whether a local branch ``branch`` exists."""
    return _ref_exists(root_of(root), branch)


def is_ancestor(root, a: str, b: str) -> bool:
    """Whether commit ``a`` is an ancestor of (or equal to) ``b``."""
    from . import gitrun

    try:
        gitrun.git(root_of(root), "merge-base", "--is-ancestor", a, b)
        return True
    except gitrun.GitError:
        return False


def head(path) -> str:
    """The commit checked out at ``path``."""
    return _git(path, "rev-parse", "HEAD")


def is_dirty(path) -> bool:
    """Whether ``path``'s worktree holds uncommitted changes."""
    return bool(_git(path, "status", "--porcelain").strip())


# ----------------------------------------------------------- story branch ---


def _not_descendant(story: str, branch: str, base: str, *, with_worktree: bool) -> WorktreeError:
    """The ``not_descendant`` refusal of ``create_story``, with a remedy that
    works when run (finding S3R-survey-8): git refuses to delete a branch a
    worktree holds, so the worktree-standing case removes the worktree
    before ``git branch -D``."""
    commands = f"git branch -D {branch}"
    discards = "This discards the branch's commits"
    if with_worktree:
        commands = f"git worktree remove --force .worktrees/{story}; {commands}"
        discards += " and the worktree's uncommitted changes"
    return WorktreeError(
        "not_descendant",
        f"the branch {branch} does not descend from the base {base[:12]} it is recorded "
        f"against; correct it with: {commands}; then admit the story again, which cuts it "
        f"from the target head and records that base. {discards}.",
    )


def create_story(root, story: str, branch: str, base: str, repo: str = "") -> Path:
    """Create the story's branch at exactly ``base`` and its worktree, each
    when absent and by its own git command (D20). Idempotent.

    At a hub the git is the member's (``repo``), and the worktree stands
    under the hub's ``.worktrees`` (fact F1 of the plan). Raises
    ``occupied`` (the path exists and is no worktree),
    ``branch_mismatch`` (the worktree is on another branch), ``not_descendant``
    (the branch does not descend from ``base``), ``git``, ``hub``
    (a hub call that names no member) and ``not_permitted``. Undoes nothing:
    what a refused call left, the next one completes. The branch is made with
    ``git branch <name> <commit>``, which gives it no upstream (D33-25).
    """
    root = root_of(root)
    path = story_path(root, story)
    git_at = _git_root(root, repo, path)
    if path.exists():
        if not (path / ".git").exists():
            raise WorktreeError(
                "occupied",
                f".worktrees/{story} exists and is not a worktree; remove it and run again",
            )
        state, checked = _checked_branch(path)
        if state != "branch" or checked != branch:
            raise _branch_mismatch(f".worktrees/{story}", state, checked, branch)
        if not is_ancestor(git_at, base, f"refs/heads/{branch}"):
            raise _not_descendant(story, branch, base, with_worktree=True)
        return path
    if _ref_exists(git_at, branch) and not is_ancestor(git_at, base, f"refs/heads/{branch}"):
        raise _not_descendant(story, branch, base, with_worktree=False)
    if not _ref_exists(git_at, branch):
        _git(git_at, "branch", branch, base)  # a commit id: no upstream is set
    _worktree_add(git_at, str(path), branch)
    return path


def create_spike(root, name: str, branch: str, base: str, repo: str = "") -> Path:
    """Create the named spike's branch at exactly ``base`` and its worktree,
    each when absent and by its own git command (plan
    widen/wave-3/survey-upkeep.md 3.5; wf-spike-discover A8). Idempotent, as
    :func:`create_story`; the same ``WorktreeError`` codes but
    ``not_descendant`` — the spike's base is the ref the ledger stored, and
    no descent is checked. The path is ``spikes.worktree_rel``'s (the one
    ``.worktrees`` spelling), so the name is validated there and by
    :func:`vsdd.state.store.safe_segment`; a name that is no safe segment
    refuses ``unsafe_id`` before any git runs. A quick spike takes no
    ``repo``: a hub's quick spike is the hub repository's own, reading the
    members by path (plan hub-state.md 1.3, HS-4)."""
    from .spikes import worktree_rel
    from .store import safe_segment

    safe_segment(str(name))  # StoreRefused("unsafe_id") for a name with a slash
    root = root_of(root)
    path = root / worktree_rel(str(name))
    git_at = _git_root(root, repo, path, hub_ok=True)
    if path.exists():
        if not (path / ".git").exists():
            raise WorktreeError(
                "occupied",
                f"{path.relative_to(root)} exists and is not a worktree; "
                "remove it and run again",
            )
        state, checked = _checked_branch(path)
        if state != "branch" or checked != branch:
            raise _branch_mismatch(f"{path.relative_to(root)}", state, checked, branch)
        return path
    if not _ref_exists(git_at, branch):
        _git(git_at, "branch", branch, base)  # a commit id: no upstream is set
    _worktree_add(git_at, str(path), branch)
    return path


def verify_story(root, story: str, branch: str, base: str) -> str:
    """The story worktree's head, after the check every gate and delivery
    repeats: the worktree is there, on the story's branch, descending from the
    recorded base. Raises ``missing``, ``branch_mismatch``, ``not_descendant``."""
    path = story_path(root, story)
    if not (path / ".git").exists():
        raise WorktreeError(
            "missing",
            f".worktrees/{story} is gone; admit the story again to recreate it",
        )
    state, checked = _checked_branch(path)
    if state != "branch" or checked != branch:
        raise _branch_mismatch(f".worktrees/{story}", state, checked, branch)
    tip = head(path)
    if not is_ancestor(path, base, tip):
        raise WorktreeError(
            "not_descendant",
            f"the head {tip[:12]} of {branch} does not descend from the recorded "
            f"base {base[:12]}; the history was rewritten after the base was recorded. "
            f"Put the rewritten commits back, or record the rewritten base anew "
            "(the delivery does after it rebases)",
        )
    return tip


def remove_story(root, story: str, *, delete_branch: bool = False,
                 force: bool = True, repo: str = "") -> bool:
    """Remove the story's worktree — and its branch with ``delete_branch`` —
    idempotently; ``True`` when something was removed. Forced, as at the
    base: a merged story's worktree may hold modified or untracked files,
    and the delivery's cleanup removes it (WR-survey-build-15). A descope
    passes ``force=False`` — it takes a clean worktree and leaves what a
    killed call left standing (plan widen/wave-3/survey-build.md 5.3, 5.2).
    The branch is deleted by its configured name, so a call killed
    between the removal and the deletion still deletes it on the retry, when
    no worktree is left to read the branch from. The name is read from the
    configuration at the hub's root first; the git is the member's."""
    root = root_of(root)
    path = story_path(root, story)
    git_at = _git_root(root, repo, path)
    removed = False
    if path.is_dir():
        removal = ["worktree", "remove"]
        if force:
            removal.append("--force")
        _git(git_at, *removal, str(path))
        removed = True
    if delete_branch:
        branch = branch_name(_branch_config(root, repo), story)
        _git(git_at, "worktree", "prune")  # a stale registration still holds the branch
        if _ref_exists(git_at, branch):
            _git(git_at, "branch", "-D", branch)
            removed = True
    return removed


def _branch_config(root, repo: str):
    """The configuration the branch names are read from: the member's view
    when ``repo`` is given (WR-hub-state-25 — the top-level ``[branches]``
    is not the member's), the project's own otherwise."""
    config = _config(root)
    if not repo or config is None:
        return config
    from ..hub import HubError, member_entry, view as member_view

    if member_entry(config, repo) is None:
        return config
    try:
        return member_view(config, repo)
    except HubError:
        return config


# ------------------------------------------------------------ integration ---


def set_integration(root, commit: str, repo: str = "") -> Path:
    """Create the integration worktree at ``commit``, or force it there,
    detached, and clean it (D17). Moves no branch. At a member the worktree
    is the member's ``_integration/<repo>`` and the git is the member's."""
    root = root_of(root)
    path = integration_path(root, repo)
    git_at = _git_root(root, repo, path)
    if not (path / ".git").exists():
        _worktree_add(git_at, "--detach", str(path), commit)
        return path
    _git(path, "checkout", "--force", "--detach", commit)
    _git(path, "clean", "-fd")
    return path


@contextmanager
def detached(root, commit: str, name: str, repo: str = ""):
    """A temporary detached worktree at ``.worktrees/_tmp-<name>/``, removed
    on exit and on error (D17). The git is the member's at a hub."""
    root = root_of(root)
    path = _base(root) / f"_tmp-{safe_segment(name)}"
    git_at = _git_root(root, repo, path)
    if path.is_dir():
        _git(git_at, "worktree", "remove", "--force", str(path))
    _worktree_add(git_at, "--detach", str(path), commit)
    try:
        yield path
    finally:
        try:
            _git(git_at, "worktree", "remove", "--force", str(path))
        except WorktreeError:
            pass
        _git(git_at, "worktree", "prune", check=False)


# -------------------------------------------------------------- unit tree ---


def hotfix_branch(cycle_id: str) -> str:
    """The hotfix cycle's branch: ``<HOTFIX_PREFIX><version>`` for the cycle
    id ``hotfix-<version>``, the version digits and dots (D3); the prefix is
    the merge guard's own constant, spelled here once (WR-survey-build-22,
    fr::prefix_tie). Another id is a ``ValueError``."""
    import re

    from ..rules.merge_guard import HOTFIX_PREFIX

    matched = re.fullmatch(r"hotfix-([0-9][0-9.]*)", str(cycle_id or ""))
    if not matched:
        raise ValueError(
            f"{cycle_id!r} is not a hotfix cycle id (hotfix-<version>)"
        )
    return f"{HOTFIX_PREFIX}{matched.group(1)}"


def target_of(root, config, cycle: dict) -> tuple[str, str]:
    """The branch a story of ``cycle`` is cut from and its head (3.5): a
    hotfix cycle's ``hotfix/<version>`` -- the branch made at the commit of
    the cycle's ``baseline`` tag when absent, its own head when there --
    and ``target_head``'s answer otherwise. Raises ``WorktreeError`` of code
    ``git`` when the tag is gone, and of code ``hotfix_id`` for a hotfix
    cycle whose id spells no version (WR-survey-build-33; WR-survey-build-C1-1:
    no branch fallback, a guessed branch may be another hotfix's).

    The hotfix head is read where the delivery moves the branch (ORCH-672):
    in ``pr`` mode the remote head after a fetch, exactly as ``target_head``
    reads the integration branch's, and where the remote lacks the branch --
    before the hotfix's first delivery, every world -- the local head, which
    stands at the tag's commit. Every other fault of the remote read raises
    as ``target_head``'s does (co-final-product-170-C1-1): a remote that
    cannot be read is never answered by the local head standing in. In
    ``local`` mode the local head. Either way the head is read by the full
    ref name ``refs/heads/<branch>`` (ORCH-673): the branch's short name
    would answer a tag of the same name standing in its place."""
    root = root_of(root)
    cycle = cycle or {}
    if str(cycle.get("kind", "")) != "hotfix":
        return target_head(root, config)
    branch, _tag_commit = hotfix_branch_made(root, cycle)
    if _delivery_mode(config) == "pr":
        try:
            return branch, _remote_head(root, branch)
        except WorktreeError:
            if not _remote_lacks(root, branch):
                raise
            # the remote lacks the branch: the local head, which stands at
            # the tag's commit before the hotfix's first delivery
    return branch, _git(root, "rev-parse", f"refs/heads/{branch}")


def hotfix_target_with_ref(root, config, cycle: dict) -> tuple[str, str, str]:
    """The hotfix target as :func:`target_of` reads it, with the full ref
    name the head was read at — the ref the verify close binds its release
    decision on (records/decision.md;
    co-final-product-170-r2-C1-1): in ``pr`` mode the remote-tracking
    ``refs/remotes/<remote>/<branch>`` when the fetch laid it, the head
    being the remote's, and the branch's own ``refs/heads/<branch>`` where
    the remote honestly lacks the branch — the local head standing at the
    tag's commit before the hotfix's first delivery — or where a
    remote-tracking ref of another commit is all the last fetch left; in
    ``local`` mode ``refs/heads/<branch>``. Raises as ``target_of`` does,
    and ``ValueError`` for a cycle that is no hotfix."""
    root = root_of(root)
    cycle = cycle or {}
    if str(cycle.get("kind", "")) != "hotfix":
        raise ValueError("hotfix_target_with_ref: not a hotfix cycle")
    branch, head = target_of(root, config, cycle)
    if _delivery_mode(config) != "pr":
        return branch, head, f"refs/heads/{branch}"
    from .remotes import branch_remote

    choice = branch_remote(root, branch)
    if not choice.ok:
        raise WorktreeError("git", choice.message)
    ref = f"refs/remotes/{choice.remote}/{branch}"
    named = _git(root, "rev-parse", "--verify", "--quiet", ref,
                 check=False).strip()
    if named != head:
        return branch, head, f"refs/heads/{branch}"
    return branch, head, ref


def hotfix_branch_made(root, cycle: dict) -> tuple[str, str]:
    """The hotfix branch ``hotfix/<version>`` of the cycle record ``cycle``,
    made at the commit of the cycle's ``baseline`` tag when absent, and the
    tag's commit. No remote is read and no push is made: an opening that
    only makes the branch pays no network call (co-final-product-170-C1-2;
    D41 answer 3). Raises ``WorktreeError`` of code ``hotfix_id`` for a
    hotfix cycle whose id spells no version (WR-survey-build-33;
    WR-survey-build-C1-1) and of code ``git`` when the tag is gone."""
    root = root_of(root)
    branch = _hotfix_branch_of(root, cycle)
    tag = str((cycle or {}).get("baseline", "") or "")
    commit = _git(root, "rev-parse", f"refs/tags/{tag}^{{commit}}")
    if not _ref_exists(root, branch):
        _git(root, "branch", branch, commit)  # a commit id: no upstream
    return branch, commit


def _remote_lacks(root: Path, branch: str) -> bool:
    """Whether the remote that fetches and pushes ``branch`` lacks the
    branch, read as ``delivery/governed.py::_remote_has`` reads it:
    ``git ls-remote --exit-code --heads <remote> refs/heads/<branch>``
    exits 2 when it does. Every other answer is ``False`` — the remote has
    the branch, and every fault of the read among them — and the caller
    raises its own fault then (co-final-product-170-C1-1), whose message
    carries ``branch_remote``'s remedy when the choice itself refused: only
    a remote that honestly lacks the branch has the local head stand in.

    The probe is asked from ``target_of``'s handler of the fetch's fault, so
    a fetch that spent its whole budget is answered at once, with no second
    remote call — the probe's ``ls-remote`` would wait on the same hung
    remote for a budget of its own (co-final-product-170-C2-2;
    test_a_timed_out_fetch_raises_without_a_second_probe)."""
    import sys

    from . import gitrun
    from .remotes import branch_remote

    inflight = sys.exc_info()[1]
    if isinstance(inflight, WorktreeError) and "timed out after" in inflight.message:
        return False
    choice = branch_remote(root, branch)
    if not choice.ok:
        return False
    try:
        gitrun.git(root, "ls-remote", "--exit-code", "--heads", choice.remote,
                   f"refs/heads/{branch}")
    except gitrun.GitError as exc:
        return exc.returncode == 2
    return False


def _hotfix_branch_of(root, cycle: dict) -> str:
    """The hotfix cycle's branch: the id's version, spelled
    ``hotfix-<version>`` — nothing else is guessed, for the repository's
    existing ``hotfix/`` branches may be another hotfix's, and a baseline
    tag spells the release it tagged, never the hotfix's own branch
    (WR-survey-build-C1-1). A record whose id spells no version is the
    typed refusal."""
    try:
        return hotfix_branch(str(cycle.get("id", "")))
    except ValueError as exc:
        raise WorktreeError("hotfix_id", str(exc)) from exc


def unit_tree(root, workflow: str, subject: str, repo: str = "") -> Path:
    """The tree a unit's finding paths are relative to (3.5): for ``story``
    the story's worktree; for ``wave``, ``verify`` and ``release`` the
    integration worktree -- the wave's finding paths are grounded there
    (WB-gate-wave-4) -- which is ``missing`` while the worktree itself is
    absent (WR-survey-build-32); any other frame the project root; a
    workflow of no frame is ``missing``. At a hub, or with a ``W-NN.<repo>``
    subject, the integration tree is the member's ``_integration/<repo>/``."""
    from ..hub import split_subject
    from .surveys import FRAMES

    if workflow == "story":
        if not subject:
            raise WorktreeError(
                "missing",
                "the story's tree is the story worktree: no subject names one",
            )
        return story_path(root, subject)
    if workflow == "maintain" and repo:
        # 9.2: a maintain run at a member measures the member's integration
        # worktree; without a member the tree is the project root, as built.
        tree = integration_path(root, repo)
        if not (tree / ".git").exists():
            raise WorktreeError(
                "missing",
                f"the integration worktree is not there: {tree}",
            )
        return tree
    if workflow in ("wave", "verify", "release"):
        member = repo or split_subject(subject)[1]
        if not member and workflow == "verify":
            # RESOLUTIONS-hub.md P6: the hub-level verify unit's reviewed
            # tree is ``.worktrees/_integration`` itself, which holds each
            # member's integration tree at ``<name>/`` — a finding citing
            # ``<name>/<path>`` grounds in the member's tree under it. A
            # single project keeps the integration worktree, as built.
            from ..project import classify_worktree

            tree = root_of(root) / classify_worktree("_integration").path
            if _at_hub(root_of(root)):
                if not tree.is_dir():
                    raise WorktreeError(
                        "missing",
                        f"the integration worktree is not there: {tree}",
                    )
                return tree
        if not member and workflow == "release" and _at_hub(root):
            # plan section 2: a hub-level release unit's tree is the root —
            # release runs once at the hub (WR-hub-state-9). ``wave`` names
            # no member: the hub refusal stands (integration_path's).
            return root_of(root)
        tree = integration_path(root, member)
        if not (tree / ".git").exists():
            raise WorktreeError(
                "missing",
                f"the integration worktree is not there: {tree}",
            )
        return tree
    if workflow in FRAMES:
        return root_of(root)
    raise WorktreeError(
        "missing",
        f"unit_tree is built for the framed workflows only, not {workflow or '(empty)'!r}",
    )
