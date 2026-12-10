"""The landing of a release branch (plan widen/wave-4/release.md 3.6): one
answer per branch, ``landed``, ``conflict`` or ``refused``.

Local mode moves the branch the way local delivery moves the integration
branch — a fast-forward from the head that was read, a merge in the
integration worktree otherwise — under one hold of the delivery lock, taken
through the home ``gate-sweep`` adds to ``gatelib`` (ORDER.md 9.4): the
landing enters the home for that hold and writes those lines nowhere.

``pr`` mode works the remote through the delivery's host module (D33-27): the
release branch pushed again when the remote lacks it, the pull request of the
release branch into the landed branch, its CI waited for as the delivery asks,
and the merge at the release commit.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

__all__ = ["Landing"]


@dataclass(frozen=True)
class Landing:
    """One landing's answer (plan 3.6): ``state`` is ``landed``, ``conflict``
    or ``refused``; ``commit`` the head the branch carries on ``landed``;
    ``pr`` the pull request's link in ``pr`` mode; ``error`` the refusal."""

    state: str
    commit: str = ""
    pr: str = ""
    error: str = ""


def land(rel, branch: str, *, title: str, create: bool = False) -> Landing:
    """Land the release into ``branch`` (3.6). With the release commit in the
    branch's history the branch is landed already. Local: under the delivery
    lock, in the integration worktree. ``pr``: through the host module."""
    if rel.runs_pr:
        return _land_pr(rel, branch, title)
    return _land_local(rel, branch, create=create)


# ------------------------------------------------------------------ local ---


class _BranchMoved(Exception):
    """The branch moved while the landing decided or acted: the landing
    starts again from the top, deciding from the head that is there now
    (5.1; WR-release-8)."""


def _land_local(rel, branch: str, *, create: bool) -> Landing:
    """The local landing (3.6), decided afresh from the branch's head each
    attempt: a branch that moves under the landing — between the head read
    and the move under the lock, or while the lock is waited for — is
    decided again from its new head, ``MOVE_ATTEMPTS`` times, so a commit
    that reached the branch in between is kept (WR-release-8)."""
    from . import release as release_mod

    for _attempt in range(release_mod.MOVE_ATTEMPTS):
        try:
            return _land_local_once(rel, branch, _head_of(branch, rel.git),
                                    create=create)
        except _BranchMoved:
            continue
    return Landing("refused", error=_with_again(f"{branch} keeps moving"))


def _land_local_once(rel, branch: str, head: str, *, create: bool) -> Landing:
    from ..delivery import local
    from ..state import gitrun
    from ..state.store import StoreRefused
    from ..state.store import git as git_run
    from . import gatelib

    root = rel.git
    repo = getattr(rel, "repo", "")
    release_commit = _release_commit(rel)
    if not release_commit:
        return Landing("refused", error="the release commit is not known; "
                                        "run the release again")
    if head and _in_branch(rel, release_commit, head):
        _record(rel, branch, head)
        return Landing("landed", commit=head)
    wait = local.lock_wait(rel.ctx)
    # the tree the home sets is the branch's own head when there is one (the
    # merge of R is made in it); the home is the landing's one hold (9.4)
    with gatelib.integration_under_lock(rel.root, head or release_commit,
                                        wait=wait, repo=repo) as (tree, refused):
        if refused:
            return Landing("refused", error=_with_again(refused))
        head_now = _head_of(branch, root)
        if head_now != head:
            # the branch moved while the lock was waited for: decide again
            # from the head that is there now (WR-release-8)
            raise _BranchMoved
        if head:
            if _in_branch(rel, release_commit, head):
                _record(rel, branch, head)
                return Landing("landed", commit=head)
            from ..state.worktrees import is_ancestor

            if is_ancestor(rel.git, head, release_commit):
                # a fast-forward from the head that was read, under the lock;
                # the member's keyword rides only with a member (ORCH-443's
                # rule: the landed stand-ins keep their shape without one)
                state, value = local.move_branch(rel.ctx, branch, head,
                                                 release_commit, **rel.home_kw)
                if state == "moved":
                    _point("moved")
                    _record(rel, branch, release_commit)
                    return Landing("landed", commit=release_commit)
                if state == "stale":
                    raise _BranchMoved
                return Landing("refused", error=_with_again(value))
            return _merge_into(rel, tree, branch, head)
        if not create:
            return Landing("refused", error=_with_again(
                f"the branch {branch} does not exist"))
        try:
            # the empty old value creates only from absence (5.3): a branch
            # that appeared since the head was read is not overwritten
            git_run(root, "update-ref", f"refs/heads/{branch}", release_commit, "")
        except (gitrun.GitError, StoreRefused) as exc:
            return Landing("refused", error=_with_again(
                f"the branch {branch} could not be created: {exc}"))
        _point("moved")
        _record(rel, branch, release_commit)
        return Landing("landed", commit=release_commit)


def _point(name: str) -> None:
    """The kill seam is the release module's own (5.2)."""
    from . import release as _release

    _release.point(name)


def _in_branch(rel, commit: str, head: str) -> bool:
    from ..state.worktrees import is_ancestor

    return commit == head or is_ancestor(rel.git, commit, head)


def _merge_into(rel, tree, branch: str, head: str) -> Landing:
    """The diverged branch (3.6, local): the release merged in the
    integration worktree the home proved and set, committed as
    ``Merge release <V> into <b>``, and the branch moved from the head that
    was read. Unmerged entries: abort, ``conflict`` — every other refusal of
    the merge is the refusal it is, never a conflict (WR-release-6). The
    branch's move under the merge decides the landing again
    (WR-release-8)."""
    from ..delivery import local
    from ..delivery.local import hook_git
    from ..state import gitrun

    root = rel.root
    release_commit = _release_commit(rel)
    code, line = hook_git(rel.ctx, tree, "merge", "--no-ff", "--no-commit",
                          release_commit)
    if local.unmerged(tree):
        hook_git(rel.ctx, tree, "merge", "--abort")
        return Landing("conflict", error=_conflict_text(rel, branch, "", ""))
    if code != 0:
        return Landing("refused", error=_with_again(
            f"the merge of release {rel.version} into {branch} was refused: {line}"))
    message = root / ".factory" / "local" / "tmp" / f"{rel.ctx.key}.merge.message"
    message.parent.mkdir(parents=True, exist_ok=True)
    message.write_text(f"Merge release {rel.version} into {branch}\n", encoding="utf-8")
    code, line = hook_git(rel.ctx, tree, "commit", "-F", str(message))
    if code != 0:
        return Landing("refused", error=_with_again(
            f"the merge commit into {branch} was refused: {line}"))
    merged = gitrun.git(tree, "rev-parse", "HEAD").strip()
    # the branch is the member's: the move reads the member's home (rule (b)
    # of the join — every git call of a release reads rel.git), else the
    # move answers stale at the hub root and the landing keeps moving
    state, value = local.move_branch(rel.ctx, branch, head, merged,
                                     **rel.home_kw)
    if state == "moved":
        _point("moved")
        _record(rel, branch, merged)
        return Landing("landed", commit=merged)
    if state == "stale":
        raise _BranchMoved
    return Landing("refused", error=_with_again(value))


def _conflict_text(rel, branch: str, work_branch: str, url: str) -> str:
    """M-CONFLICT (RG4 section 5), for the landing's branch (WR-release-6)."""
    work_branch = work_branch or rel.branch_work
    through = f"git merge {work_branch}"
    if url:
        through = f"{through}, or the pull request {url}"
    return (f"release {rel.version} does not merge into {branch}: merge it by hand "
            f"({through}); then run /vsdd-factory:release again; the merge runs "
            "in your own terminal")


def _with_again(text: str) -> str:
    text = str(text or "")
    return text if "release again" in text else f"{text}; then run " \
                                                "/vsdd-factory:release again"


def _head_of(branch: str, root) -> str:
    from ..state import gitrun

    try:
        return gitrun.git(root, "rev-parse", f"refs/heads/{branch}").strip()
    except gitrun.GitError:
        return ""


def _record(rel, branch: str, commit: str, pr: str = "") -> None:
    """Append the landing to ``release.landed`` once (5.2)."""
    from . import release as _release

    _release._landed_append(rel, branch, commit, pr)


def page(rel):
    """The host's release page (REL-5, part `page` of ``RL.PARTS``): the
    page carries ``Release <V>`` and the change log's section as its notes.
    Done in ``local`` mode, with ``release.github_release`` false, or with
    ``release.page`` in the closure; else the call (RT T1), whose url the
    closure records. A page that cannot be named is the part's error."""
    from .release import Step

    if not rel.runs_pr:
        return Step.ok()
    if str((rel.release.get("page", "") or "")):
        return Step.ok()
    try:
        wants = bool(rel.config.get("release", "github_release"))
    except (AttributeError, KeyError, TypeError):
        wants = True
    if not wants:
        return Step.ok()
    from ..delivery import host, pr as pr_mod, remote
    from . import release as _release
    from . import release_files as _files

    # the one home form (WR-hub-deliver-8): chosen_remote_name reads the
    # member's Site, so the caller holding a directory converts (the widening's
    # hub-deliver note); the page part crashed on the path in a single project
    # too (the join's seam, note-from-hub-delivers-r1).
    remote_name = pr_mod.chosen_remote_name(
        rel.git, rel.branch_work, home=_site(rel, rel.root))
    if not remote_name:
        return Step(error=_with_again(
            "no remote serves the release branch: set an upstream or a [[repo]] remote"))
    try:
        address = remote.address(rel.git, remote_name, **rel.home_kw)
    except remote.RemoteError as exc:
        return Step(error=_with_again(exc.message))
    repo = host.serves(address)
    if repo is None:
        return Step(error=_with_again(
            "the host module cannot serve the remote " f"({host.shown(address)})"))
    notes = _page_notes(rel, _files)
    runner = host.job_run(rel.ctx)
    try:
        url = host.release(runner, repo, rel.tag, f"Release {rel.version}", notes)
    except host.HostError as exc:
        return Step(error=_with_again(str(getattr(exc, "message", exc))))
    _release._release_field(rel, "page", url)
    return Step.ok()


def _page_notes(rel, _files) -> str:
    """The change log's section for this version, in a file of its own: the
    notes the page is created with (3.6). A section the change log does not
    hold yet is the empty file. The file is written under the job's own
    folder, beside the job's other host artifacts, and is rewritten on
    every call — nothing is left in the system's temporary folder."""
    lines = _files.section_lines(rel.root, rel.cycle, repo=rel.repo)
    body = _files.changelog("", rel.version, rel.day, lines)
    folder = Path(rel.ctx.root) / ".factory" / "local" / "tmp"
    folder.mkdir(parents=True, exist_ok=True)
    notes = folder / f"{rel.ctx.key}.release-notes.md"
    notes.write_text(body, encoding="utf-8")
    return str(notes)


def _release_commit(rel) -> str:
    from . import release as _release

    return _release.rel_R(rel)


# --------------------------------------------------------------------- pr ---


def _site(rel, root):
    """The member's site for the delivery helpers that read one (the one
    home form, WR-hub-deliver-8): the run's member's site at a hub, ``None``
    — the root — in a single project."""
    from ..state.hub import site as _sh_site

    return _sh_site(root, rel.repo) if rel.repo else None


def _land_pr(rel, branch: str, title: str) -> Landing:
    from ..delivery import host, local, pr as pr_mod, remote

    root = rel.git
    release_commit = _release_commit(rel)
    if not release_commit:
        return Landing("refused", error="the release commit is not known; "
                                        "run the release again")
    remote_name = pr_mod.chosen_remote_name(
        root, branch,
        # the site is built from the hub's root (widen-hub-deliver-r1-C1-1):
        # _site reads the hub's configuration and hands the helper the
        # member's directory; the member's own .factory is no hub's
        home=_site(rel, rel.root))
    if not remote_name:
        return Landing("refused", error=_with_again(
            "no remote serves the branch: set an upstream or a [[repo]] remote"))
    try:
        address = remote.address(root, remote_name, **rel.home_kw)
    except remote.RemoteError as exc:
        return Landing("refused", error=_with_again(exc.message))
    repo = host.serves(address)
    if repo is None:
        return Landing("refused", error=_with_again(
            "the host module cannot serve the remote "
            f"({host.shown(address)})"))
    runner = host.job_run(rel.ctx)
    work_branch = rel.branch_work
    # the release branch on the remote, asked by ls-remote: a host that
    # deleted the merged head (3.6) reads as absent, and W is pushed again
    # (WR-release-1), never a fetch that refuses a missing branch
    from . import release as _release

    head = _release._remote_head(root, remote_name, work_branch)
    if head != release_commit:
        try:
            state, detail = remote.push(rel.ctx, root, remote_name, work_branch,
                                        release_commit, **rel.home_kw)
        except remote.RemoteError as exc:
            return Landing("refused", error=_with_again(exc.message))
        if state != remote.ACCEPTED:
            return Landing("refused", error=_with_again(
                f"the release branch could not be pushed ({state}): {detail}"))
        local.point("pr_pushed")
    try:
        pulls = host.find(runner, repo, work_branch, branch)
    except host.HostError as exc:
        return Landing("refused", error=_with_again(exc.message))
    open_ones = [one for one in pulls if one.state == "open"]
    merged_ones = [one for one in pulls if one.state == "merged"]
    try:
        if merged_ones:
            first = merged_ones[0]
            _record(rel, branch, first.merged, first.url)
            return Landing("landed", commit=first.merged, pr=first.url)
        if open_ones:
            pull = open_ones[0]
        else:
            pull = host.open_pull(runner, repo, work_branch, branch, title,
                                  _body_file(rel, title))
            local.point("pr_opened")
        if pull.mergeable == "conflicting":
            return Landing("conflict", pr=pull.url, error=_conflict_line(rel, branch,
                                                                         pull))
        _wait_ci(rel, runner, repo, pull.number)
        merged_pull, line = host.merge(runner, repo, pull.number, release_commit,
                                       "merge", title, "")
        if merged_pull.state != "merged":
            if line:
                return Landing("refused", error=_with_again(
                    f"the merge of {pull.url} was refused: {line}"))
            return Landing("refused", error=_with_again(
                f"the merge of {pull.url} was not taken"))
        local.point("pr_merged")
        _record(rel, branch, str(merged_pull.merged or ""), pull.url)
        return Landing("landed", commit=str(merged_pull.merged or ""), pr=pull.url)
    except host.HostError as exc:
        return Landing("refused", error=_with_again(exc.message))


def _conflict_line(rel, branch: str, pull) -> str:
    """M-CONFLICT for a pull request that conflicts (RG4 section 5;
    WR-release-6)."""
    through = f"git merge {rel.branch_work}, or the pull request {pull.url}"
    return (f"release {rel.version} does not merge into {branch}: merge it by hand "
            f"({through}); then run /vsdd-factory:release again; the merge runs "
            "in your own terminal")


def _wait_ci(rel, runner, repo, number: int) -> None:
    """The CI wait (3.6): as ``delivery.ci`` asks, polled each ``pr.CI_POLL``
    to ``delivery.ci_wait_minutes``; a failure, no checks or a pending state
    at the limit refuses."""
    from ..delivery import checks, host, pr as pr_mod

    if not checks.ci_required(rel.root, rel.config):
        return
    import time

    minutes = rel.ci_minutes
    end = time.monotonic() + minutes * 60
    while True:
        found = host.checks(runner, repo, number)
        if found.state == "fail":
            detail = "; ".join(f"{name}: {link}" for name, link in found.failing)
            raise host.HostError("failed", f"the checks of pull request {number} "
                                           f"failed: {detail}")
        if found.state == "pass":
            return
        if time.monotonic() + pr_mod.CI_POLL >= end:
            raise host.HostError(
                "failed",
                f"the checks of pull request {number} did not pass within "
                f"{minutes} minutes (delivery.ci_wait_minutes)")
        time.sleep(min(pr_mod.CI_POLL, max(end - time.monotonic(), 0.0)))


def _body_file(rel, title: str) -> str:
    path = rel.root / ".factory" / "local" / "tmp" / f"{rel.ctx.key}.release.body"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"{title}\n", encoding="utf-8")
    return str(path)
