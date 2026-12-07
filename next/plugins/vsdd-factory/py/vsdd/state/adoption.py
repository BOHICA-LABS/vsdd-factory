"""The adoption of a story branch that another clone pushed (plan
widen/wave-3/survey-upkeep.md 3.4; finding D33-26; RS P4).

One function is given the story's claim state and answers; the survey calls
it with the claim's own state (:func:`vsdd.state.claims.state_of`'s answer
— ``"none"`` while no claim store exists, ``"here"`` when this clone holds
the story, ``"elsewhere"`` a state whose stories the survey's loop keeps out
before this call; D33-26: package M4 supplies the two team branches of its
own). :func:`look` measures the facts without writing anything,
:func:`decide` walks the claim's rules in order and answers the first match,
and :func:`apply` performs the one adoption act: the story worktree merged
forward, never forced (5.3). The verdict travels to the closure as the
top-level key ``adoption``: ``{kind: "conflict", detail, at}`` for a
conflict, ``{}`` for every other answer — never a delivery state (RS P4;
the packet row is :mod:`vsdd.state.surveys.row_conflict`).
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Callable

__all__: list[str] = []  # the facade lists only state-api names


class AdoptionError(Exception):
    """An adoption the unit cannot run. ``code`` is ``claim_not_built``
    (the claim key is none of :data:`RULES`), ``worktree_missing`` or
    ``dirty`` (a failed proof of 5.3)."""

    def __init__(self, code: str, message: str | None = None):
        super().__init__(message or code)
        self.code = code
        self.message = message or code


@dataclass(frozen=True)
class Facts:
    """What :func:`look` measured, read-only (5.4): the branch's remote
    spelling and head, the local head, the ancestries row 3 and row 4 need,
    whether the story is delivered, the open pull request of the branch that
    carries the trailer line, and whether a live local run record names the
    story. ``remote_state`` is ``"none"`` (the remote answered and holds no
    branch, or the delivery is local), ``"head"`` (the branch is there), or
    ``"unreadable"`` — ``ls-remote`` failed, passed 20 s, printed another
    shape, or the host tool refused the pull request's reading (5.1)."""

    story: str
    branch: str
    remote: str = ""
    remote_state: str = "none"
    remote_head: str = ""
    local_head: str = ""
    delivered: bool = False
    base: str = ""
    pull_body: str = ""
    pull_number: int = 0
    run_named: bool = False
    #: row 3: the remote head is the local head or its ancestor.
    remote_behind: bool = False
    #: row 4's ancestry: the recorded base is an ancestor of the remote head.
    base_under_remote: bool = False
    #: ``local`` delivery: no remote head exists, and the caller writes
    # nothing — the branch is this clone's alone, no adoption question
    # stands, and a key already on the closure is not this call's to touch.
    local_mode: bool = False
    notes: list = field(default_factory=list)


@dataclass(frozen=True)
class Verdict:
    """One rule's answer: the ``action`` (``none``, ``adopt``, ``conflict``)
    and the human-readable ``reason`` — M7's text for a conflict."""

    action: str
    reason: str = ""


@dataclass(frozen=True)
class Rule:
    """One row of a claim's table: ``when(facts)`` and the answer."""

    name: str
    when: Callable[[Facts], bool]
    action: str
    reason: str | Callable[[Facts], str] = ""


def _m7(facts: Facts) -> str:
    """M7, the conflict's detail: what the remote holds and the command a
    person reads it with."""
    return (
        f"story {facts.story}: {facts.remote}/{facts.branch} at "
        f"{facts.remote_head[:12]} is not this clone's and has no pull request "
        f"of the tool: git ls-remote --heads {facts.remote} refs/heads/{facts.branch}"
    )


def _conflict_reason(facts: Facts) -> str:
    """Row 6's detail (WR-survey-upkeep-3): an unreadable remote names what
    could not be read — never M7's shape with empty fields; a remote that
    answered keeps M7."""
    if facts.remote_state == "unreadable":
        why = facts.notes[-1] if facts.notes else "the remote could not be read"
        return (
            f"story {facts.story}: the remote of {facts.branch} could not be "
            f"read ({why}): git ls-remote --heads <remote> refs/heads/"
            f"{facts.branch}"
        )
    return _m7(facts)


def _is_ancestor(root, older: str, newer: str) -> bool:
    from . import worktrees

    return worktrees.is_ancestor(root, older, newer)


def _row_3(facts: Facts) -> bool:
    return facts.remote_behind


def _row_4(facts: Facts) -> bool:
    if not facts.pull_number or not facts.base:
        return False
    from ..delivery.pr import trailer_ok  # the one home of the trailer test

    return trailer_ok(facts.pull_body, facts.story) and facts.base_under_remote


#: D33-26's table, one row block per claim state. ``none``: no claims in
#: use; its rows are 3.4's, in order, and the first match answers.
#: ``here`` is one rule, always ``none`` (D33-26 part 3, package M4): what
#: arrived on a held story's branch is brought in by T-BRANCH's survey row
#: ([[table:team-delivery-checks]]), so the adoption table decides nothing
#: for a story this clone holds. ``elsewhere`` is one row, always ``none``:
#: the survey's loop keeps a story held elsewhere out of the units before
#: any adoption call.
_NONE_ROWS = (
    Rule("no_remote_head", lambda f: f.remote_state == "none", "none",
         "the branch is not on the remote"),
    Rule("delivered", lambda f: f.delivered, "none",
         "the story is delivered"),
    Rule("remote_behind", _row_3, "none",
         "the remote head is the local head or its ancestor"),
    Rule("pull_request", _row_4, "adopt",
         "the branch's open pull request carries the trailer and the base"),
    Rule("local_run", lambda f: f.run_named, "none",
         "a local run record names the story"),
    Rule("else", lambda f: True, "conflict", _conflict_reason),
)
_HERE_ROWS = (
    Rule("held_here", lambda f: True, "none",
         "the story is held by this clone; what arrived is brought in (T-BRANCH)"),
)
RULES: dict[str, tuple[Rule, ...]] = {
    "none": _NONE_ROWS,
    "here": _HERE_ROWS,
    "elsewhere": (
        Rule("held_elsewhere", lambda f: True, "none",
             "the story is held by another clone"),
    ),
}

CLAIM_NONE = "none"


def decide(claim: str, facts: Facts) -> Verdict:
    """Walk the claim's rules in order; the first match answers. A claim
    that is no key of :data:`RULES` is :class:`AdoptionError`
    (``claim_not_built``; D33-26 part 2)."""
    rules = RULES.get(str(claim))
    if rules is None:
        raise AdoptionError("claim_not_built", f"adoption claim {claim!r} is not built")
    for rule in rules:
        if rule.when(facts):
            reason = rule.reason
            if callable(reason):
                reason = reason(facts)
            return Verdict(rule.action, str(reason))
    return Verdict("conflict", _conflict_reason(facts))


def look(root, config, cycle: str, story: str) -> Facts:
    """Measure the story's claim facts (3.4): heads, pull, unreadable. Reads
    only: git's own commands, ``ls-remote``, the host's pull-request listing
    through the delivery host module. ``pr`` mode only: ``local`` delivery
    has no remote head (the branch is this clone's alone). A fault of the
    remote or the host is the fact ``unreadable``, never a raise (5.1); a
    store fault rises."""
    from ..config import ConfigError, load
    from .cycles import closure_read
    from .worktrees import branch_name
    from .store import root_of

    root = root_of(root)
    data = getattr(config, "data", config)
    if not isinstance(data, dict):
        data = {}
    delivery = data.get("delivery", {}) if isinstance(data.get("delivery", {}), dict) else {}
    mode = str(delivery.get("mode", "pr"))
    try:
        cfg = load(root / ".factory" / "factory.toml")
    except (ConfigError, OSError):
        cfg = None
    branch = branch_name(cfg, story)
    closure = closure_read(root, cycle, "story", story) or {}
    keys = closure.get("delivery") or {}
    facts = Facts(
        story=str(story),
        branch=branch,
        remote_state="none",
        local_head=_local_head(root, branch),
        delivered=bool((keys or {}).get("merged_sha")),
        base=str((keys or {}).get("base", "") or ""),
        run_named=_run_named(root, story),
    )
    if mode == "local":
        return replace(facts, local_mode=True)
    facts = _remote_facts(root, facts, _target_branch(data))
    if facts.remote_state == "head":
        facts = _behind(root, facts)
        facts = _pull_facts(root, facts)
    return facts


def _target_branch(data: dict) -> str:
    """The branch the delivery delivers to (D33-13): the remote the
    ``look`` reads is the target branch's, never the story branch's own —
    a story branch has no upstream (D33-25, WR-survey-upkeep-3)."""
    branches = data.get("branches", {}) if isinstance(data.get("branches", {}), dict) else {}
    return str(branches.get("integration", "") or "develop")


def _local_head(root, branch: str) -> str:
    from .gitrun import GitError, git

    try:
        return git(root, "rev-parse", f"refs/heads/{branch}").strip()
    except GitError:
        return ""


def _remote_facts(root, facts: Facts, target: str) -> Facts:
    """The remote spelling and head, by ``ls-remote`` — a read that moves no
    ref. The remote is the target branch's (D33-13: the remote the delivery
    uses; a story branch has no upstream, WR-survey-upkeep-3). Anything that
    fails, times out or answers a shape git does not print is
    ``unreadable`` (5.1: 40 or 64 hex digits, a tab, the ref)."""
    from .gitrun import git
    from .remotes import branch_remote

    choice = branch_remote(root, target)
    if not choice.ok:
        return _unreadable(facts, choice.message)
    facts = replace(facts, remote=choice.remote)
    try:
        out = git(root, "ls-remote", "--heads", choice.remote,
                  f"refs/heads/{facts.branch}", timeout=20.0)
    except Exception as exc:
        return _unreadable(facts, str(exc))
    lines = [line for line in out.splitlines() if line.strip()]
    if not lines:
        return facts  # absent branch: nothing, exit 0
    parts = lines[0].split("\t", 1)
    sha = parts[0].strip() if parts else ""
    if len(parts) != 2 or not _is_sha(sha):
        return _unreadable(facts, "ls-remote printed a shape git does not")
    return replace(facts, remote_state="head", remote_head=sha)


def _unreadable(facts: Facts, why: str) -> Facts:
    return replace(facts, remote_state="unreadable",
                   notes=list(facts.notes) + [str(why)])


def _is_sha(text: str) -> bool:
    return len(text) in (40, 64) and all(ch in "0123456789abcdef" for ch in text)


def _behind(root, facts: Facts) -> Facts:
    """Row 3's and row 4's ancestries, computed once (the facts, not the
    rules, read git). The remote head's objects are brought in first — a
    fetch that writes FETCH_HEAD and moves no branch, the first half of
    5.2's "adoption fetches, then makes the branch"."""
    from .gitrun import git

    try:
        git(root, "fetch", facts.remote, facts.branch)
    except Exception:
        pass  # the ancestries answer False; the verdict is row 6
    return replace(
        facts,
        remote_behind=(
            facts.remote_head == facts.local_head
            or bool(facts.local_head) and _is_ancestor(root, facts.remote_head,
                                                       facts.local_head)
        ),
        base_under_remote=(
            bool(facts.base) and _is_ancestor(root, facts.base, facts.remote_head)
        ),
    )


def _pull_facts(root, facts: Facts) -> Facts:
    """The open pull request of the branch that carries the trailer line,
    through the delivery host module's own listing. A fault of the host tool
    — missing, logged out, timed out — is ``unreadable`` (5.1)."""
    from ..delivery import host as pr_host
    from ..delivery.host import plain_run

    repo = pr_host.serves(_remote_address(root, facts.remote))
    if repo is None:
        return _unreadable(facts, "the remote addresses no host the tool reads")
    try:
        run = plain_run(root, timeout=20.0)
        pulls = pr_host.find(run, repo, facts.branch, _pull_base(root, facts))
    except Exception as exc:
        return _unreadable(facts, str(exc))
    for pull in pulls:
        if str(getattr(pull, "state", "")) == "open":
            return replace(facts,
                           pull_body=str(getattr(pull, "body", "") or ""),
                           pull_number=int(getattr(pull, "number", 0) or 0))
    return facts


def _remote_address(root, remote: str) -> str:
    """The remote's configured address — read, not the transport's rewrite
    (the host grammar reads the configured spelling, delivery-pr D3)."""
    from .gitrun import git

    try:
        configured = git(root, "config", "--local", f"remote.{remote}.url").strip()
        if configured:
            return configured
    except Exception:
        pass
    try:
        return git(root, "remote", "get-url", remote).strip()
    except Exception:
        return remote


def _pull_base(root, facts: Facts) -> str:
    """The pull request's base: the branch the delivery delivers to. A
    configuration that cannot serve reads as the key's default, not a
    retyped literal (WR-survey-upkeep-12)."""
    from ..config import SPECS, ConfigError, load
    from .worktrees import target_head

    try:
        return target_head(root, load(root / ".factory" / "factory.toml"))[0]
    except (ConfigError, OSError):
        return str(SPECS["branches"]["integration"][0])


def _run_named(root, story: str) -> bool:
    """Row 5's fact: a live local run record names the story. A store fault
    rises (5.1): the survey's path H names it, never a confident answer
    over a run store that cannot be read (WR-survey-upkeep-12)."""
    from .runs import runs_list

    live = runs_list(root, live=True)
    for record in live:
        stories = record.get("stories") or []
        if story in stories or str(record.get("subject", "")) == story:
            return True
    return False


def apply(root, facts: Facts) -> dict:
    """The one adoption act (5.3): the fetch that brings the remote head in
    first — a kill after it leaves the verdict at row 3 (5.2) — then the
    branch made at the remote head when this clone has none (a story
    another clone pushed, WR-survey-upkeep-4), else the story's worktree
    proved clean and the remote head merged forward with
    ``merge --ff-only`` — never forced. A proof, a fetch or a merge that
    fails raises :class:`AdoptionError` naming the remedy, and the merge
    touches nothing before its proof holds."""
    from . import worktrees
    from .gitrun import GitError, git
    from .store import root_of

    root = root_of(root)
    try:
        git(root, "fetch", facts.remote, facts.branch)
    except GitError as exc:
        raise AdoptionError(
            "fetch_failed",
            f"the fetch from {facts.remote} failed: {exc}; check the remote "
            "and run the survey again",
        ) from exc
    if not _local_head(root, facts.branch):
        git(root, "branch", facts.branch, facts.remote_head)
        return {"ok": True, "made": facts.branch}
    tree = worktrees.story_path(root, facts.story)
    if not (tree / ".git").exists():
        raise AdoptionError(
            "worktree_missing",
            f".worktrees/{facts.story} is gone; nothing to adopt into",
        )
    if worktrees.is_dirty(tree):
        raise AdoptionError(
            "dirty",
            f".worktrees/{facts.story} holds uncommitted changes; commit or "
            "clear them, then run the survey again",
        )
    try:
        git(tree, "merge", "--ff-only", facts.remote_head)
    except GitError as exc:
        raise AdoptionError(
            "merge_failed",
            f"the remote head does not fast-forward into "
            f".worktrees/{facts.story}: {exc.stderr.strip() or exc}; adopt it "
            "by hand, or clear the worktree's branch and run the survey "
            "again",
        ) from exc
    return {"ok": True}
