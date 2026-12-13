"""Pull-request delivery: the ``pr`` sequence of ``vsdd story deliver``
(plan delivery-pr.md; 3.2's rows, 3.3's push table, D1 to D10).

``deliver`` runs after the built row 3, in the built order: the remote (P4),
the host (P5), the strategy (P6), the built rows 6 to 11, the push (3.3), the
pull request (D4), the two forms of "bring the story branch up to date"
(D8), the CI wait (D5) and, under the delivery lock from the last read of the
pull request to the merged record (D6), the merge at the reviewed head, the
fetch of the target and the record. The local target branch is never moved or
read in ``pr`` mode (D1): the fetched head travels by commit id.

The CI wait's clock sits in :func:`_clock` and :func:`_sleep`, replaced by the
tests; none waits.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from . import branch as branch_table
from . import checks, governed, host, local, remote

#: How often the checks are asked while the CI wait runs (D5).
CI_POLL = 15.0

#: The repair cap of the two forms, as the target attempts of local mode.
FORM_ATTEMPTS = 5

#: The CI wait's answer when the pull request needs the two forms once more.
UPDATE = "update"

#: The answer of a head test failed under the lock (D6, S4 D4): the rows run
#: again on the head as it now stands, once, then the delivery refuses.
_MOVED = object()


def _clock() -> float:
    return time.monotonic()


def _sleep(seconds: float) -> None:
    time.sleep(seconds)


# --------------------------------------------------------------- the answer ---


def deliver(ctx, root, story: str, run: str, spec: dict, config,
            retrying: bool = False, home=None, member: str = "") -> dict:
    """The ``pr`` sequence (3.2): the rows in order, the first failing row
    answered. Every outcome after row 3 is recorded (3.4). ``retrying`` is
    the work function's second pass (S4 D4): a head moved under the lock is
    answered from the rows once more and refused on a second move. ``home``
    is the directory the git calls run at (D6: ``None`` is the project
    root); the records stay at the project root."""
    seen: dict = {}     # the link the call last read from the host (3.1)
    answer = _deliver_rows(ctx, root, story, run, spec, config, retrying, seen,
                           home=home, member=member)
    if isinstance(answer, dict) and not answer.get("pr"):
        # 3.1 as one rule in one place (WR-delivery-pr-17): every answer
        # whose ``pr`` is empty takes the link — the one this call read from
        # the host, which stands even when the closure's write of it failed
        # (r3-C1-2), else the closure's, read at the exit.
        answer["pr"] = str(seen.get("pr", "") or "") or _known_pr(root, story)
    return answer


def _deliver_rows(ctx, root, story: str, run: str, spec: dict, config,
                  retrying: bool, seen: dict, home=None, member: str = "") -> dict:
    branch = _story_branch(root, config, story)

    chosen = _branch_remote(root, story, run, target_of(spec), home=home)  # P4a, P4b
    if chosen is not None:
        return chosen
    remote_name = chosen_remote_name(root, target_of(spec), home=home)

    try:
        addr = remote.address(
            root, remote_name,
            **({"home": _git_at(root, home)} if home is not None else {}))
    except remote.RemoteError as exc:
        return _remembered(root, story, run, checks.refused(exc.message), log=ctx.log)
    repo = host.serves(addr)
    if repo is None:                                                # P5
        return _remembered(root, story, run, checks.host_unservable_refusal(
            remote_name, host.shown(addr)), log=ctx.log)

    configured = checks.configured_strategy(config)
    if configured == "rebase":                                      # P6
        return _remembered(root, story, run, checks.rebase_strategy_refusal(),
                           log=ctx.log)
    strategy_name = checks.pr_strategy(config)                      # row 5
    if not isinstance(strategy_name, str):
        return _remembered(root, story, run, strategy_name, log=ctx.log)

    built = _built_rows(ctx, root, story, run, spec, config, remote_name, home=home)
    if built is not None:
        return built

    runner = host.job_run(ctx)
    try:
        answer = _sequence(ctx, root, story, run, spec, config, branch,
                           remote_name, repo, runner, strategy_name, seen, home=home,
                           member=member)
    except host.HostError as exc:                               # P12, pr unknown yet
        return _remembered(root, story, run, checks.refused(exc.message), log=ctx.log)
    if answer is not _MOVED:
        return answer
    if not retrying:
        # D6's head test (S4 D4): the rows run again from row 1, on the head
        # as it now stands — admission reads the moved head (WR-C1-1)
        from . import deliver as deliver_mod

        return deliver_mod.AGAIN
    answer = checks.story_moved_refusal(branch)
    return _remembered(root, story, run, answer, log=ctx.log)


def target_of(spec: dict) -> str:
    return str(spec["target"])


def _sequence(ctx, root, story, run, spec, config, branch, remote_name, repo, runner,
              strategy_name, seen: dict, home=None, member: str = "") -> dict:
    """The rows after the host is in hand; every host answer outside the
    tables leaves as ``HostError`` and is answered refused above (P12) — with
    the pull request's link once one is known (3.1)."""
    tree = Path(spec["worktree"])
    head = str(spec["head"])
    base = str(spec["base"])
    target = str(spec["target"])
    cycle = str(spec["cycle"])

    # D8's order (5.2, WR-delivery-pr-C1-2): the build a kept rebase owes
    # runs before anything is pushed, so the lease push always follows a
    # passing build.
    owed = _owed_build(ctx, root, story, run, spec, _known_pr(root, story),
                       config=config)
    if owed is not None:
        return owed

    pushed = _pushed(ctx, root, story, run, spec, remote_name, branch, tree,
                     home=home)  # P13a to P13d
    if isinstance(pushed, dict):
        return pushed

    asked = _opened(ctx, root, story, run, cycle, runner, repo, branch, target, tree, head,
                    seen, home=home)
    if isinstance(asked, dict):                                     # a refusal or an adopted merge
        return asked
    number, link = asked

    try:
        for _round in range(FORM_ATTEMPTS):                         # D7, D8, D5
            updated = _updated(ctx, root, story, run, spec, config, runner, repo,
                               branch, target, tree, head, base, number, link,
                               home=home, member=member)
            if updated is not None:
                return updated
            waited = _ci_wait(ctx, root, story, run, config, runner, repo, number, link,
                              remote_name, target, tree, head, home=home)
            if waited is None:
                break
            if waited == UPDATE:
                continue
            return waited

        return _waited_and_merged(ctx, root, story, run, cycle, spec, config, runner, repo,
                                  remote_name, target, tree, head, base, number, link,
                                  branch, strategy_name, seen, home=home, member=member)
    except host.HostError as exc:                                   # P12, pr known
        return _remembered(root, story, run, checks.refused(exc.message), log=ctx.log)


# ----------------------------------------------------- P4a, P4b: the remote ---


def _branch_remote(root, story: str, run: str, target: str, *, home=None):
    """D10: the remote of the target branch, through the team module's
    ``branch_remote`` (promise P10). Not on the stack: P4b."""
    from ..state import gitrun
    from ..state.store import StoreRefused

    try:
        from ..state.remotes import branch_remote
    except ImportError:  # P10 is not on the stack
        return _remembered(
            root, story, run,
            checks.refused(f"the remote of {target} cannot be read"), log=None,
        )
    try:
        choice = branch_remote(home.git if home is not None else root, target)
    except (gitrun.GitError, StoreRefused) as exc:                  # P4b
        return _remembered(
            root, story, run,
            checks.refused(f"the remote of {target} cannot be read: {exc}"), log=None,
        )
    if str(getattr(choice, "status", "")) == "none":                # P4a
        return _remembered(root, story, run, checks.pr_mode_no_remote_refusal(), log=None)
    if not getattr(choice, "ok", False):                            # P4b
        return _remembered(
            root, story, run,
            checks.refused(str(getattr(choice, "message", "") or "the remote cannot be read")),
            log=None,
        )
    return None


def chosen_remote_name(root, target: str, *, home=None) -> str:
    """The remote ``branch_remote`` chose; empty when it cannot be read."""
    from ..state import gitrun
    from ..state.store import StoreRefused

    try:
        from ..state.remotes import branch_remote
    except ImportError:  # P10 is not on the stack
        return ""
    try:
        git_at = home.git if home is not None else root
        return str(getattr(branch_remote(git_at, target), "remote", "") or "")
    except (gitrun.GitError, StoreRefused):  # the refusal above has answered
        return ""


# --------------------------------------------------------- the built rows 6-11 ---


def _built_rows(ctx, root, story, run, spec, config, remote_name: str,
                home=None) -> dict | None:
    """The built rows in the built order (3.2): a merge in progress is
    answered ``conflict`` again (S4 D2), then the worktree clean (6), the red
    record (7), the green record (8), the verdict match (9, through
    ``review_state_pr``), the demo gate (10) and needs-person (11)."""
    from . import deliver as deliver_mod

    tree = Path(spec["worktree"])
    head, base = str(spec["head"]), str(spec["base"])

    if local.merge_in_progress(tree):                    # S4 D2, before row 6
        merge_base = _anchor_merge_base(ctx, root, story, spec, remote_name, home=home)
        return _remembered(
            root, story, run,
            _conflict_state(root, story, spec, deliver_mod.merge_head_commit(tree),
                            _covered_sha(root, story, spec), _known_pr(root, story),
                            merge_base, home=home),
            log=ctx.log,
        )

    dirty = checks.clean_worktree(tree, config)                     # row 6
    if dirty:
        refusal = checks.dirty_refusal(local.relative(root, tree), list(dirty))
        if not checks.holds_commits(root, base, head, home=_git_at(root, home)):
            # ORCH-684 (U1): the branch holds no commit above its base and
            # the worktree holds uncommitted work — row 6's own words, with
            # the marker the story's checkpoint opens its one decision from,
            # as the local delivery's row 6 marks it.
            refusal["nothing_changed"] = head
        return _remembered(root, story, run, refusal, log=ctx.log)
    _red_row, refusal = checks.red_record(root, story, base, head)  # row 7
    if refusal is not None:
        return _remembered(root, story, run, refusal, log=ctx.log)
    _green_row, refusal = checks.green_record(root, story, head)    # row 8
    if refusal is not None:
        return _remembered(root, story, run, refusal, log=ctx.log)
    review = checks.review_state_pr(root, story, spec, home=_git_at(root, home))
    if review["kind"] == "none":
        return _remembered(root, story, run, review["refusal"], log=ctx.log)
    if review["kind"] == "stale":
        stale = deliver_mod.stale_output(
            root, story, review["sha"], head, base, tree,
            **({"home": _git_at(root, home)} if home is not None else {}))
        return _remembered(root, story, run, stale, log=ctx.log)    # pr: the rule (3.1)
    _demo_row, refusal = checks.demo_holds(root, story, run, head)  # row 10
    if refusal is not None:
        return _remembered(root, story, run, refusal, log=ctx.log)

    if not checks.holds_commits(root, base, head, home=_git_at(root, home)):
        # ORCH-684 (U1): the branch holds no commit above its base — nothing
        # is pushed and no pull request is asked for. Behind row 10, before
        # the function's first push, so rows 7 to 10 keep their own words for
        # such a branch, as the local delivery's rows do.
        return _remembered(root, story, run,
                           checks.nothing_changed_refusal(story, head),
                           log=ctx.log)

    # h3 (D7, D41 answer 3): the one plain push that creates a hotfix target
    # on the remote, made before anything fetches the target — the anchor of
    # row 11 reads it first.
    target = target_of(spec)
    refusal = governed.remote_target(ctx, remote_name, target, cycle=str(spec["cycle"]))
    if refusal is not None:                                         # G-T
        return _remembered(root, story, run, refusal, log=ctx.log)

    # h1: row 11 measures (3.2). In ``pr`` mode the files are listed against
    # N, the fetched target by commit id — or the recorded base when the
    # fetch fails — never ``refs/heads/<target>`` (D1). Only a refusal is
    # answered here; a wait is answered at the merge, under D6's lock (h2).
    anchor = _anchor_merge_base(ctx, root, story, spec, remote_name, home=home)
    need = governed.measure(root, config, story=story, cycle=str(spec["cycle"]),
                            tree=tree, base=str(spec["base"]), head=head,
                            against=anchor, target=target,
                            home=_git_at(root, home))
    if need.refusal is not None:                                    # 11a, 11b, row 12
        return _remembered(root, story, run, need.refusal, log=ctx.log)
    return None


def _anchor_merge_base(ctx, root, story: str, spec: dict, remote_name: str,
                       home=None) -> str:
    """The merge base of the head with the fetched target, by commit id (D1):
    the anchor is the fetched head, or the recorded base when the fetch
    fails; empty when there is no anchor to measure from."""
    head = str(spec["head"])
    anchor = ""
    if ctx is not None:
        try:
            anchor = remote.fetch(
                ctx, remote_name, target_of(spec),
                **({"home": _git_at(root, home)} if home is not None else {}))
        except remote.RemoteError:
            anchor = ""
    if not anchor:
        anchor = str(_closure_delivery(root, story).get("base", "") or "")
    if not anchor or not head:
        return ""
    return checks.merge_base_of_commits(root, anchor, head,
                                        home=_git_at(root, home))


def _covered_sha(root, story: str, spec: dict) -> str:
    """The head the row-9 verdict names: the covered sha, or the stale
    review's sha — empty when nothing is covered (S4 3.2's
    ``reviewed_sha``)."""
    review = checks.review_state_pr(root, story, spec)
    return str(review.get("sha", "")) if review["kind"] in ("covered", "stale") else ""


def _known_pr(root, story: str) -> str:
    """The pull request's link once one is known (3.1), from the closure."""
    return str(_closure_delivery(root, story).get("pr", "") or "")


def _conflict_state(root, story: str, spec: dict, merged_in: str, reviewed: str,
                    link: str, merge_base: str, *, home=None) -> dict:
    """The ``conflict`` answer of the merge form (S4 3.2, with ``pr``): the
    files of the merge the tool made, against ``merged_in`` and the merge
    base taken by commit id (D1)."""
    from . import deliver as deliver_mod

    files = deliver_mod.conflict_files(root, spec, reviewed, merged_in,
                                       merge_base=merge_base,
                                       **({"home": home} if home is not None else {}))
    tree = Path(spec["worktree"])
    detail = deliver_mod.bring_detail(
        root, spec, merged_in, files,
        f"the merge is in progress in {local.relative(root, tree)}: resolve "
        "these files, then run the story again: ",
        merge_base=merge_base,
        **({"home": home} if home is not None else {}))
    return {
        "ok": True,
        "state": checks.CONFLICT,
        "detail": detail,
        "reviewed_sha": reviewed,
        "changed_files": files,
        "diff_patch": "",
        "pr": link,
    }


# ------------------------------------------------------------ the push (3.3) ---


def _tool_rebase(root, story: str, pushed: str, head: str, *, home=None) -> bool:
    """Whether ``head`` stands on the tool's own kept rebase (3.3, D8):
    ``rebased.from`` is the pushed head ``P`` and ``rebased.to`` is the head
    or an ancestor of it — the rebase's head itself, or a repair commit made
    upon it. The one predicate of the push table's third row and of the build
    that row owes (WR-delivery-pr-C2-1, r3-C1-1)."""
    from ..state.worktrees import is_ancestor

    if not pushed or not head:
        return False
    rebased = _closure_delivery(root, story).get("rebased") or {}
    if str(rebased.get("from", "")) != pushed:
        return False
    to = str(rebased.get("to", ""))
    return bool(to) and (to == head or is_ancestor(
        home.git if home is not None else root, to, head))


def _push_row(root, story, pushed: str, head: str, *, home=None) -> tuple:
    """The row of the push table (3.3) for ``L`` the head and ``P`` the pushed
    head: ``none``, ``plain``, ``lease`` or ``P13d``."""
    from ..state.worktrees import is_ancestor

    if head == pushed:
        return "none", ""
    if not pushed or is_ancestor(home.git if home is not None else root,
                                 pushed, head):
        return "plain", ""
    if _tool_rebase(root, story, pushed, head, home=home):
        # the rebase's head, or a repair commit upon it (WR-delivery-pr-C2-1):
        # the tool's own rebase is finished, not rewritten by the fourth row
        return "lease", pushed
    return "P13d", ""


def _pushed(ctx, root, story, run, spec, remote_name: str, branch: str, tree,
            home=None):
    """The push, by the table (3.3). Answers a refusal dict, or the push's
    ``(state, detail)``. An accepted push records ``pushed = L``."""
    head = str(spec["head"])
    try:
        pushed = str(_closure_delivery(root, story).get("pushed", "") or "")
        row, lease = _push_row(root, story, pushed, head, home=home)
        if row == "P13d":                                           # P13d
            return _remembered(
                root, story, run,
                checks.rewritten_branch_refusal(branch, head, pushed), log=ctx.log,
            )
        if row == "none":
            # A1: the belief that the remote holds L is measured at its push
            # (T-BRANCH): one fetch, and what arrived is brought in. The
            # wrapper reads the git of the member's checkout: the site's git
            # directory here (one home form, WR-hub-deliver-1), the root
            # without a member.
            return branch_table.unmoved(
                ctx, root, story, run, branch, remote_name, head, pushed,
                log=ctx.log, home=_git_at(root, home) if home is not None else None)
        local.point("pushed")
        state, detail = remote.push(
            ctx, tree, remote_name, branch, head, pushed=pushed, lease=lease,
            **({"home": _git_at(root, home)} if home is not None else {}))
        return _push_answer(
            ctx, root, story, run, branch, remote_name, head, pushed,
            state, detail, log=ctx.log,
            **({"home": home} if home is not None else {}))
    except remote.RemoteError as exc:                               # P13c
        return _remembered(root, story, run,
                           checks.push_unknown_refusal(branch, exc.message), log=ctx.log)


def _push_answer(ctx, root, story, run, branch: str, remote_name: str, head: str,
                 pushed: str, state: str, detail: str, log=None, home=None):
    """The one mapping of the push states to P13a, P13b and P13c (3.3, 5.1),
    shared by every push of the sequence. An accepted push records
    ``pushed = L`` — a failed record refuses (5.1). Answers ``None`` when the
    push was accepted, else the refusal; ``pr`` is the one rule's (3.1)."""
    if state == remote.ACCEPTED:
        cause = _delivery_update(root, story, {"pushed": head}, log=log)
        if cause:
            return _remembered(
                root, story, run,
                checks.refused(f"the closure could not record the push: {cause}"),
                log=log,
            )
        local.point("pushed_recorded")
        return None
    if state == remote.NOT_TAKEN:                                   # P13a
        return _remembered(root, story, run,
                           checks.push_not_taken_refusal(branch, detail), log=log)
    if state == remote.ARRIVED:                                     # P13b
        # A2: what arrived is brought in under its ids (T-BRANCH), and the
        # run answers conflict (D1). The table reads the git of the member's
        # checkout: the site's git directory here (one home form,
        # WR-hub-deliver-1), the root without a member.
        return branch_table.arrived(ctx, root, story, run, branch, remote_name, head,
                                    pushed, log=log,
                                    home=_git_at(root, home)
                                    if home is not None else None,
                                    line=detail)
    return _remembered(root, story, run,                            # P13c
                       checks.push_unknown_refusal(branch, detail), log=log)


# -------------------------------------------- the pull request (D4) and P14-P16 ---


def trailer_ok(body: str, story: str) -> bool:
    """The one trailer test (5.4 (2)): the story's trailer line stands as a
    whole line of the body. Public for the governed closer's proof (3.3,
    plan 4 N1)."""
    return checks.trailer_line(story) in (body or "").splitlines()


_trailer_ok = trailer_ok


def _opened(ctx, root, story, run, cycle, runner, repo, branch: str, target: str, tree, head,
            seen: dict, home=None):
    """The last read of the pull request before the wait (D4). Answers the
    ``(number, url)`` of the pull request the delivery uses, a refusal, or an
    adopted ``merged`` answer. The adoption of an open pull request repairs a
    lost ``pr.created``: the event is written when the log holds none for the
    link (5.2). Every link the host answers is held in ``seen`` (3.1,
    r3-C1-2): it stands even when the closure's write of it fails."""
    from . import deliver as deliver_mod

    pulls = host.find(runner, repo, branch, target)                 # P12 leaves as HostError
    open_ones = [one for one in pulls if one.state == "open"]
    if open_ones:
        first = open_ones[0]
        seen["pr"] = first.url
        _delivery_update(root, story, {"pr": first.url}, log=ctx.log)
        if not _trailer_ok(first.body, story):                      # P14
            return _remembered(root, story, run,
                               checks.trailer_refusal(first.url, story), log=ctx.log)
        _created_event(ctx, root, story, head, branch, first.url)
        return first.number, first.url
    merged_ones = [one for one in pulls if one.state == "merged"]
    if merged_ones:
        first = merged_ones[0]
        seen["pr"] = first.url
        _delivery_update(root, story, {"pr": first.url}, log=ctx.log)
        # A3, D5: every merged pull request of this branch is a candidate for
        # adoption, wherever its head stands; D5's adoption test decides.
        return _adopted(ctx, root, story, run, cycle, target, tree, head, first,
                        home=home)
    closed_ones = [one for one in pulls if one.state == "closed" and one.head == head]
    if closed_ones:                                                 # P15
        first = closed_ones[0]
        seen["pr"] = first.url
        _delivery_update(root, story, {"pr": first.url}, log=ctx.log)
        return _remembered(root, story, run,
                           checks.closed_unmerged_refusal(first.url, head), log=ctx.log)
    body_file = _body_file(ctx, root, story)
    made = host.open_pull(runner, repo, branch, target, f"{story}: {deliver_mod.title(root, story)}",
                          str(body_file))
    local.point("open_pull")
    seen["pr"] = made.url
    _delivery_update(root, story, {"pr": made.url}, log=ctx.log)
    _created_event(ctx, root, story, head, branch, made.url)
    local.point("created")
    return made.number, made.url


def _adopted(ctx, root, story, run, cycle, target: str, tree, head: str, pull,
             home=None) -> dict:
    """A pull request the host merged, wherever its head stands: fetched
    (5.2), then adopted or closed by D5's test (:func:`vsdd.delivery.adopt`)."""
    try:
        remote.fetch(ctx, _remote_of(Path(root), target, home=home), target,
                     **({"home": _git_at(root, home)}
                        if home is not None else {}))
    except remote.RemoteError as exc:                               # P20
        return _remembered(
            root, story, run,
            checks.target_unfetched_refusal(pull.url, pull.merged, target, exc),
            log=ctx.log,
        )
    root_path = Path(root)
    # A4, D5: the adoption is judged by who merged and what landed, and the
    # merged answer carries it.
    from . import adopt

    return adopt.landed(ctx, root_path, story, run, cycle, target, tree, head, pull,
                        home=home)


def _waited_and_merged(ctx, root, story, run, cycle, spec, config, runner, repo, remote_name,
                       target, tree, head, base, number, link, branch, strategy_name,
                       seen: dict, home=None, member: str = "") -> dict:
    """Under the lock from the last read of the pull request to the merged
    record (D6): the merge at the reviewed head, the fetch of the target and
    the record. Under the lock the worktree's tip is the head the rows passed
    — the spec's head, or ``rebased.to`` after a kept rebase; anything else
    moved during the wait and the head test of S4 D4 sends the delivery
    round again (D6)."""
    wait = local.lock_wait(ctx)
    from ..state.store import StoreBusy, locked

    allowed = {head}
    rebased = _closure_delivery(root, story).get("rebased") or {}
    if rebased.get("to"):
        allowed.add(str(rebased["to"]))
    # h2 lists the story's files against the fetched target's merge-base, the
    # recorded base only when the fetch fails (WR-delivery-governed-17); the
    # anchor is read before the lock.
    recorded_base_of_anchor = _recorded_base(root, story)
    anchor = _anchor_merge_base(ctx, root, story, spec, remote_name, home=home) \
        or recorded_base_of_anchor

    try:
        with locked(root, local.LOCK, wait=wait):
            tip = _head_of(tree)
            if tip and tip not in allowed:
                return _MOVED
            merge_head = tip or head            # a gone worktree: the covered head
            pull = host.read(runner, repo, number)                  # the last read (D6)
            seen["pr"] = pull.url
            _delivery_update(root, story, {"pr": pull.url}, log=ctx.log)
            if pull.state == "merged":
                return _adopted(ctx, root, story, run, cycle, target, tree,
                                merge_head, pull, home=home)
            if pull.state != "open":                                # P15 at this head
                return _remembered(root, story, run,
                                   checks.closed_unmerged_refusal(pull.url, merge_head),
                                   log=ctx.log)
            # h2: the rows measured again under the lock, just before the
            # merge — a story a decision descopes, or one whose last state
            # needs a person, is answered here and never merged (3.2). The
            # wait is recorded with its keys and answered.
            recorded = _recorded_base(root, story)
            need = governed.measure(
                root, config, story=story, cycle=cycle, tree=tree,
                base=recorded, head=merge_head, against=anchor, target=target,
                **({"home": _git_at(root, home)} if home is not None else {}))
            if need.refusal is not None:
                return _remembered(root, story, run, need.refusal, log=ctx.log)
            if need.waits:
                return _remembered(
                    root, story, run,
                    governed.waiting(need, head=merge_head, pr=pull.url),
                    log=ctx.log,
                    extra=governed.record(need, head=merge_head, pr=pull.url),
                )
            local.point("host_merge")
            merged_pull, line = host.merge(
                runner, repo, number, merge_head, strategy_name,
                f"{story}: {title_of(root, story)}",
                checks.trailer_line(story),
            )
            local.point("host_merged")
            if merged_pull.state == "merged":
                pass
            elif line:                                              # P19a
                return _remembered(root, story, run,
                                   checks.host_merge_refused(pull.url, line), log=ctx.log)
            else:
                # A5, D6: the host accepted the merge and has not made it.
                # Nothing waits for a person, so no decision opens; the
                # answer is recorded, and the next delivery asks the host
                # again and adopts the merge.
                return _remembered(root, story, run,
                                   checks.queued(pull.url, merge_head), log=ctx.log)
            new = str(merged_pull.merged or "")
            try:
                remote.fetch(ctx, remote_name, target,
                             **({"home": _git_at(root, home)}
                                 if home is not None else {}))
            except remote.RemoteError as exc:                       # P20
                return _remembered(
                    root, story, run,
                    checks.target_unfetched_refusal(pull.url, new, target, exc),
                    log=ctx.log,
                )
            local.point("fetched")
            recorded_base = _recorded_base(Path(root), story)
            patch_id = _story_patch_id_of(tree, recorded_base, merge_head)
            from . import adopt

            return _merged_answer_of(ctx, root, story, run, cycle, tree, recorded_base,
                                     target, new, merge_head, pull.url, patch_id,
                                     home=home,
                                     extra=adopt.by_tool(root, story, cycle, patch_id,
                                                         new))
    except StoreBusy:
        return _remembered(root, story, run,
                           checks.lock_refusal(local.lock_seconds(wait)), log=ctx.log)


# ----------------------------------------------------------- the CI wait (D5) ---


def _ci_wait(ctx, root, story, run, config, runner, repo, number, link, remote_name,
             target, tree, head: str, home=None):
    """Poll the checks every :data:`CI_POLL` until ``ci_wait_minutes`` (D5).
    A failure is ``ci_failed``; ``none`` is answered only at the deadline
    (P17a), a pending one at it too (P17b), mergeability unknown at it P18.
    Checks that pass while the pull request still conflicts ask for the two
    forms once more (:data:`UPDATE`) — unless the story worktree already
    contains the fetched target, which is brought up to date. Every answer
    after row 2 is recorded (3.4) and carries the link once known (3.1)."""
    if not checks.ci_required(root, config):
        return None
    minutes = _ci_minutes(config)
    end = _clock() + minutes * 60
    while True:
        found = host.checks(runner, repo, number)
        if found.state == "fail":                                   # ci_failed
            detail = "; ".join(f"{name}: {link}" for name, link in found.failing)
            return _remembered(
                root, story, run,
                {"ok": True, "state": checks.CI_FAILED, "detail": detail,
                 "reviewed_sha": head, "pr": link},
                log=getattr(ctx, "log", None),
            )
        pull = host.read(runner, repo, number)
        if found.state == "pass" and pull.mergeable == "conflicting":
            try:
                if tree is not None and _brought_up_to_date(
                        ctx, root, story, remote_name, target, tree,
                        home=home):
                    return None
            except remote.RemoteError as exc:                       # P13c
                return _remembered(
                    root, story, run,
                    checks.push_unknown_refusal(str(pull.branch or ""), exc.message),
                    log=getattr(ctx, "log", None),
                )
            return UPDATE
        if _clock() + CI_POLL >= end:
            log = getattr(ctx, "log", None)
            if found.state == "none":                               # P17a
                return _remembered(root, story, run,
                                   checks.ci_no_check_refusal(link, minutes), log=log)
            if pull.mergeable == "unknown":                         # P18
                return _remembered(root, story, run,
                                   checks.mergeable_unknown_refusal(link), log=log)
            if found.state == "pending":                            # P17b
                return _remembered(root, story, run,
                                   checks.ci_pending_refusal(link, minutes), log=log)
            return None                                             # pass, mergeable
        if found.state == "pass" and pull.mergeable == "yes":
            return None                                             # mergeable is yes here
        local.point("ci_poll")
        _sleep(min(CI_POLL, max(end - _clock(), 0.0)))


def _brought_up_to_date(ctx, root, story: str, remote_name: str, target: str, tree,
                        home=None) -> bool:
    """Whether the story worktree already contains the target's fetched head
    (D8: the branch has been brought up to date). A kept rebase whose record
    is still missing finishes it (5.2). A failing fetch raises."""
    from ..state.worktrees import is_ancestor

    fetched = remote.fetch(ctx, remote_name, target,
                           **({"home": home.git} if home is not None else {}))
    head = _head_of(tree)
    if not head or not is_ancestor(home.git if home is not None else root,
                                   fetched, head):
        return False
    _finish_rebase_record(Path(root), story, None)
    return True


def _finish_rebase_record(root, story: str, spec) -> None:
    """The record of a kept rebase that a kill left unwritten (5.2): the
    closure's ``rebased.to`` is the head and the base is not yet the rebase's
    ``onto`` — ``record_base(onto)`` happens now, before admission reads the
    base. The reset itself is never completed here: in D8's order it precedes
    the record, so a head at ``rebased.from`` means the form is chosen again,
    and the build a rebase owes is answered by :func:`_owed_build`."""
    from ..state import gitrun
    from ..state.worktrees import WorktreeError, head as tree_head

    delivery = _closure_delivery(root, story)
    rebased = delivery.get("rebased") or {}
    onto = str(rebased.get("onto", ""))
    to = str(rebased.get("to", ""))
    if not onto or not to:
        return
    tree = Path(root) / ".worktrees" / story
    try:
        head = tree_head(tree)
    except (OSError, gitrun.GitError, WorktreeError):
        # a gone worktree, or a repository git cannot read, has no head
        return
    if to == head and str(delivery.get("base", "")) != onto:
        cycle = str((spec or {}).get("cycle", "")) or _cycle_of(root, story)
        if not cycle:
            return
        branch = str((spec or {}).get("target", "")) or str(delivery.get("branch", ""))
        if not branch:
            return
        from ..state.admission import record_base

        record_base(root, cycle, story, branch, onto)
        local.point("based")


#: The public seam of the resumption (5.2): ``pr`` mode finishes a kept
#: rebase before admission reads the base.


def resume_kept_rebase(root, story: str) -> None:
    """Finish a kept rebase whose writes a kill left behind (5.2), before
    admission and the rows."""
    _finish_rebase_record(Path(root), story, None)


def _ci_minutes(config) -> int:
    try:
        return int(config.get("delivery", "ci_wait_minutes"))
    except (AttributeError, KeyError, TypeError, ValueError):
        return 30


# ------------------------------------------ the two forms of D8, and the build ---


def _updated(ctx, root, story, run, spec, config, runner, repo, branch, target,
             tree, head, base, number, link, home=None, member: str = ""):
    """The branch is brought up to date only when ``mergeable`` is
    ``conflicting`` (D7, D8). Answers the ``conflict`` dict of the merge
    form, a refusal, or ``None`` when no update is needed, the worktree
    already contains the target, or the rebase form kept. The build a kept
    rebase owes is run by ``_sequence`` before the push, not here."""
    from ..state.worktrees import is_ancestor

    pull = host.read(runner, repo, number)
    if pull.mergeable != "conflicting":
        return None
    try:
        fetched = remote.fetch(
            ctx, _remote_of(Path(root), target, home=home), target,
            **({"home": _git_at(root, home)} if home is not None else {}))  # N
    except remote.RemoteError as exc:                               # P13c
        return _remembered(root, story, run,
                           checks.push_unknown_refusal(branch, exc.message), log=ctx.log)
    head = _head_of(tree) or head
    if head and is_ancestor(home.git if home is not None else root, fetched, head):
        # Already up to date. 5.2's resumption: a kill between the reset
        # and the record leaves ``rebased.to`` at the head with the base
        # not yet moved — the record happens now.
        _finish_rebase_record(Path(root), story, spec)
        return None
    closure = _closure_delivery(root, story)
    pushed = str(closure.get("pushed", "") or "")
    kept = _rebase_kept(ctx, root, story, spec, config, tree, base, head, fetched,
                        pushed, home=home, repo=member)
    if kept is not None:                                        # the rebase form
        rebased, h_prime = kept
        rebased = {**rebased, "built": False}   # the build is owed (WR-C1-2)
        cause = _delivery_update(root, story, {"rebased": rebased}, log=ctx.log)
        if cause:
            return _remembered(
                root, story, run,
                checks.refused(f"the closure could not record the rebase: {cause}"),
                log=ctx.log,
            )
        local.point("rebased")
        reason = _reset_story_worktree(ctx, root, story, tree, head, h_prime, pushed,
                                       config)
        if reason:                                              # 5.3: nothing moves
            return _remembered(
                root, story, run,
                checks.refused(f"the story worktree could not take the rebased head: "
                               f"{reason}"),
                log=ctx.log,
            )
        _record_rebase_base(root, story, spec, fetched)
        built = _run_build(ctx, Path(spec["worktree"]), config=config)
        if built:                                               # a failure is ci_failed
            return _remembered(
                root, story, run,
                {"ok": True, "state": checks.CI_FAILED, "detail": built,
                 "reviewed_sha": h_prime, "pr": link},
                log=ctx.log,
            )
        _delivery_update(root, story, {"rebased": {**rebased, "built": True}},
                         log=ctx.log)
        refused_answer = _update_push(ctx, root, story, run, branch, target,
                                      Path(spec["worktree"]), h_prime, pushed, pushed,
                                      home=home)
        return refused_answer                                   # None, or the refusal
    # the merge form: the target's head merged into the story branch
    in_progress, tail, error = local.merge_in(ctx, Path(spec["worktree"]), fetched,
                                              story, f"{story}: {title_of(root, story)}")
    if error:
        return _remembered(root, story, run, checks.refused(error), log=ctx.log)
    moved = _head_of(Path(spec["worktree"]))
    refused_answer = _update_push(ctx, root, story, run, branch, target,
                                  Path(spec["worktree"]), moved, pushed, "",
                                  home=home)
    if refused_answer is not None:
        return refused_answer
    reviewed = _covered_sha(root, story, spec)
    # the merge base is taken against the head before the merge-in (WR-C1-4):
    # against the merge commit itself the target's range would be empty
    answer = _conflict_answer(root, story, spec, fetched, in_progress, tail,
                              reviewed, link,
                              checks.merge_base_of_commits(
                                  root, fetched, head, home=_git_at(root, home)),
                              home=home)
    return _remembered(root, story, run, answer, log=ctx.log)   # S4 D10, recorded


def _owed_build(ctx, root, story, run, spec, link: str, config=None):
    """D8's build, owed while the head stands on the tool's own kept rebase
    and the build has not passed (5.2, WR-C1-2; r3-C1-1): the rebase's head
    itself after a kill at ``reset`` or ``based``, and a repair commit upon
    it — the head the lease push would take is built first, whichever call
    runs the push. Answers the ``ci_failed`` a failing build earns, else
    ``None``; a passing build is marked paid."""
    delivery = _closure_delivery(root, story)
    rebased = delivery.get("rebased") or {}
    if not rebased or rebased.get("built") is True:
        return None
    tree = Path(spec["worktree"])
    head = _head_of(tree)
    pushed = str(delivery.get("pushed", "") or "")
    if not head or not _tool_rebase(root, story, pushed, head):
        return None
    built = _run_build(ctx, tree, config=config)
    if built:
        return _remembered(
            root, story, run,
            {"ok": True, "state": checks.CI_FAILED, "detail": built,
             "reviewed_sha": head, "pr": link},
            log=getattr(ctx, "log", None),
        )
    _delivery_update(root, story, {"rebased": {**rebased, "built": True}},
                     log=getattr(ctx, "log", None))
    return None


def _update_push(ctx, root, story, run, branch: str, target: str, tree,
                 head: str, pushed: str, lease: str, home=None):
    """The push of either update form (3.3), through the one mapping of the
    push states (5.1). Answers ``None`` when accepted, else the refusal."""
    remote_name = _remote_of(Path(root), target, home=home)
    try:
        state, detail = remote.push(
            ctx, tree, remote_name, branch, head, pushed=pushed, lease=lease,
            **({"home": _git_at(ctx.root, home)} if home is not None else {}))
    except remote.RemoteError as exc:                               # P13c
        return _remembered(root, story, run,
                           checks.push_unknown_refusal(branch, exc.message),
                           log=getattr(ctx, "log", None))
    local.point("leased")
    return _push_answer(ctx, root, story, run, branch, remote_name, head, pushed,
                        state, detail, log=getattr(ctx, "log", None), home=home)


def _conflict_answer(root, story: str, spec: dict, old: str, in_progress: bool,
                     tail: str, reviewed: str, link: str, merge_base: str,
                     home=None) -> dict:
    """The ``conflict`` answer of the merge form (D10, S4 D10): the files of
    the merge the tool made, with the verdict's head and the link (3.1).
    ``home`` is the directory the git calls run at (D6: ``None`` is the
    project root) — both ranges are read where the history lives
    (WR-hub-deliver-8)."""
    from . import deliver as deliver_mod

    files = deliver_mod.conflict_files(
        root, spec, reviewed, old, merge_base=merge_base,
        **({"home": home} if home is not None else {}))
    tree = Path(spec["worktree"])
    if in_progress:
        detail = deliver_mod.bring_detail(
            root, spec, old, files,
            f"the merge is in progress in {local.relative(root, tree)}: resolve these "
            f"files, then run the story again: ",
            merge_base=merge_base,
            **({"home": home} if home is not None else {}))
    else:
        # pr mode's own wording for a clean merge-in (WR-C1-4): the target's
        # head, not local mode's integration branch
        detail = deliver_mod.bring_detail(
            root, spec, old, files,
            f"the target's head was merged into the story branch and committed in "
            f"{local.relative(root, tree)}; the story's files in the merge: ",
            merge_base=merge_base,
            **({"home": home} if home is not None else {}))
    return {
        "ok": True,
        "state": checks.CONFLICT,
        "detail": detail,
        "reviewed_sha": reviewed,
        "changed_files": files,
        "diff_patch": "",
        "pr": link,
    }


def _rebase_kept(ctx, root, story, spec, config, tree, base: str, head: str, fetched: str,
                 pushed: str, *, home=None, repo: str = ""):
    """The rebase form of D8, tried when the closure holds no ``hand_commits``,
    ``B..P`` no merge commit and ``L == P``. Answers ``(rebased, H')`` when
    kept, else ``None``. Nothing is written here. The pairs are read in the
    home's own words, place count and all (ORCH-2162): a replay whose commit
    moves a count, or whose bytes the second seat cannot measure, is not
    kept — the merge form takes the story, and the lookups judge it."""
    from ..state import gitrun, worktrees
    from ..state.store import StoreRefused

    closure = _closure_delivery(root, story)
    if closure.get("hand_commits"):
        return None
    if head != pushed:
        return None
    git_at = home.git if home is not None else root
    try:
        merges = gitrun.git(git_at, "rev-list", "--merges", f"{base}..{head}").strip()
        if merges:
            return None
    except gitrun.GitError:
        return None
    frozen = _frozen_files(root, story)
    with worktrees.detached(root, head, f"rebase-{story}", repo=repo) as tmp:
        try:
            gitrun.git(tmp, "rebase", "--onto", fetched, base)
        except gitrun.GitError:
            gitrun.git(tmp, "rebase", "--abort", check=False)
            return None
        h_prime = worktrees.head(tmp)
        before = gitrun.git(git_at, "rev-list", f"{base}..{head}").splitlines()
        after = gitrun.git(git_at, "rev-list", f"{fetched}..{h_prime}").splitlines()
        if len(before) != len(after):
            return None
        for old, new in zip(before, after):
            try:
                moved = _home_id_of(tmp, old) != _home_id_of(tmp, new)
            except (gitrun.GitError, StoreRefused):
                return None  # unmeasurable pairs are not kept
            if moved:
                return None
        for rel in frozen:
            if gitrun.git(git_at, "rev-parse", "-q", "--verify", f"{head}:{rel}",
                          check=False).strip() != gitrun.git(
                git_at, "rev-parse", "-q", "--verify", f"{h_prime}:{rel}", check=False).strip():
                return None
        return {"from": head, "to": h_prime, "base": base, "onto": fetched}, h_prime


def _frozen_files(root, story: str) -> list:
    """The red record's frozen files, which the rebase must not touch (D8):
    the records hold one ``{file, sha}`` entry per file."""
    from ..state.gate_evidence import evidence

    record = evidence(root, "red", story) or {}
    return [str(one["file"]) for one in record.get("frozen") or ()
            if isinstance(one, dict) and one.get("file")]


#: The empty tree's id, the parent a root commit's diff is read against.
_EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"


def _home_id_of(tree, commit: str) -> str:
    """The home's own id of one commit (ORCH-2162): the fixed words' diff
    of the commit against its parent, place count and all — the answer the
    gates' lookups judge, not the byte hash ``git show`` feeds. A root
    commit diffs against the empty tree. Git trouble and the home's one
    refusal rise to the caller: where the seat cannot measure, the rebase
    is not kept."""
    from ..state import gitrun
    from ..state.gate_evidence import patch_id

    listed = gitrun.git(tree, "rev-list", "--parents", "-n", "1", commit).split()
    parent = listed[1] if len(listed) > 1 else _EMPTY_TREE
    return patch_id(tree, parent, commit)


def subprocess_patch_id(diff: str) -> str:
    """The home's bytes hash of one diff text: the answer
    :func:`state.gate_evidence.patch_id_of` gives for the bytes, with no
    rule of its own (ORCH-1868). The text is the runner's:
    :func:`state.gitrun.git` folded every ``\\r\\n`` and lone ``\\r`` to a
    ``\\n`` and cut one final newline before the hash saw it, so the id is
    of the runner's folded text re-encoded, not of the bytes git wrote —
    a carriage return is the only byte the fold moves. The function makes
    no child of its own (co-final-product-369-C1-1). Kept for its landed
    tests, with no product caller: the rebase check's second seat is
    :func:`_home_id_of`, which reads
    :func:`state.gate_evidence.patch_id` of each commit against its
    parent (ORCH-2162)."""
    from ..state.gate_evidence import patch_id_of

    if not diff:
        return ""
    return patch_id_of(diff.encode("utf-8", "surrogateescape"))


def _reset_story_worktree(ctx, root, story, tree, head, h_prime, pushed, config) -> str:
    """``reset --hard H'`` in the story worktree (5.3): only with the worktree
    clean, its head ``P`` and ``P`` taken by the remote. Answers the reason
    when a proof fails and nothing moved, ``""`` when the reset ran."""
    from ..state import gitrun

    if checks.clean_worktree(tree, config):
        return "the worktree holds uncommitted changes"
    if _head_of(tree) != head:
        return f"the worktree's head is not the pushed head {pushed[:12]}"
    if pushed != head:
        return "the remote has not taken the pushed head"
    gitrun.git(tree, "reset", "--hard", h_prime)
    local.point("reset")
    return ""


def _record_rebase_base(root, story: str, spec, fetched: str) -> None:
    """``record_base(N)`` (D8, VSA-01): the base is recorded anew — after the
    reset, D8's order, with the resumption before the rows answering a kill
    (5.2). ``record_base``'s branch is the target, whose name
    ``delivery.branch`` holds."""
    from ..state.admission import record_base

    record_base(root, str(spec["cycle"]), story, str(spec["target"]), fetched)
    local.point("based")


def _run_build(ctx, tree, config=None) -> str:
    """The configured build after a kept rebase (D8); answers its last line
    when it fails, ``""`` otherwise. The job's own limit is not the build's
    failure: it reaches the job layer (5.1). ``config`` is the call's own —
    the member's view at a hub (WR-hub-deliver-8); ``None`` reads the
    call context's, as the base did."""
    from ..gates.jobs import JobTimeout

    config = config if config is not None else (
        ctx.config if ctx.config is not None else _config_of(ctx.root))
    try:
        command = str(config.get("commands", "build") or "")
    except (AttributeError, KeyError, TypeError):
        command = ""
    if not command.strip():
        return ""
    output = Path(ctx.root) / ".factory" / "local" / "tmp" / f"{ctx.key}.build.out"
    try:
        result = ctx.run(command, cwd=Path(tree), env={"LC_ALL": "C"}, output=output)
    except JobTimeout:
        raise
    except OSError as exc:      # the build could not be started (5.1, WR-13)
        _log(getattr(ctx, "log", None),
             f"# the build after the rebase could not be run: {exc}")
        return f"the build could not be run: {exc}"
    text = output.read_text(encoding="utf-8", errors="replace") if output.is_file() else ""
    lines = [one for one in text.splitlines() if one.strip()]
    return "" if result.returncode == 0 else (lines[-1] if lines else "the build failed")


# ------------------------------------------------------------- little helpers ---


def _log(log, text: str) -> None:
    from . import deliver as deliver_mod

    deliver_mod.log_line(log, text)


def title_of(root, story: str) -> str:
    """The story's title, the public name of the delivery's own read."""
    from . import deliver as deliver_mod

    return deliver_mod.title(root, story)


def _story_patch_id_of(tree, base: str, head: str) -> str:
    from . import deliver as deliver_mod

    return deliver_mod.story_patch_id(tree, base, head)


def _merged_answer_of(ctx, root, story, run, cycle, tree, base, target, new, head,
                      link: str, patch_id: str, extra: dict | None = None,
                      home=None) -> dict:
    """The merged answer through the module's own (D6): ``extra`` is the
    adoption's ``{merged_by, landed}`` (A4); ``home`` is the site the
    cleanup's git calls run at — the cleanup deletes the story branch and
    reads its name where the member's history lives (WR-hub-deliver-8)."""
    from . import deliver as deliver_mod

    return deliver_mod.merged_answer(ctx, root, story, run, cycle, tree, base, target,
                                     new, head, moved_point=False, pr=link,
                                     patch_id=patch_id, extra=extra, home=home)


def _config_of(root):
    from ..config import load

    return load(Path(root) / ".factory" / "factory.toml")


def _story_branch(root, config, story: str) -> str:
    from ..state.worktrees import branch_name

    return branch_name(config, story)


def remote_of(root, target: str, *, home=None) -> str:
    """The remote of the target branch, as the delivery's row chose it
    (P4b): public for :mod:`vsdd.delivery.adopt`, which reads the fetched
    target through the same row (5.4: read, not retyped)."""
    return chosen_remote_name(root, target, home=home)


def _git_at(root, home) -> str:
    """The directory the git calls run at (one home form, WR-hub-deliver-8):
    the site's ``git`` directory, or the root when no site is given."""
    return home.git if home is not None else root


#: The private spelling the module's own callers use.


_remote_of = remote_of


def _recorded_base(root, story: str) -> str:
    return str(_closure_delivery(root, story).get("base", "") or "")


def _head_of(tree) -> str:
    from ..state import gitrun
    from ..state.worktrees import WorktreeError, head as tree_head

    try:
        return tree_head(tree)
    except (gitrun.GitError, WorktreeError, OSError):  # a gone worktree reads as no tip
        return ""


def _body_file(ctx, root, story: str) -> str:
    """The rendered body of the pull request, written beside the job's files."""
    path = Path(root) / ".factory" / "local" / "tmp" / f"{ctx.key}.pr.body"
    path.write_text(body(root, story), encoding="utf-8")
    return str(path)


def _delivery_update(root, story: str, fields: dict, log=None) -> str:
    """Keys into the closure's ``delivery`` (3.4), through ``closure_update``.
    A failed write is logged and its cause answered, so the caller refuses
    rather than lose a ``pushed``, ``rebased`` or base record (5.1); a defect
    in the write is no refusal and reaches the job layer's ``""`` row
    (WR-13)."""
    from ..state.cycles import closure_update
    from ..state.store import StoreBusy, StoreRefused

    def mutate(record: dict) -> None:
        delivery = record.setdefault("delivery", {})
        delivery.update(fields)

    cycle = _cycle_of(root, story)
    if cycle is None:
        return "the story holds no closure in an open cycle"
    try:
        closure_update(root, cycle, "story", story, mutate)
    except (StoreRefused, StoreBusy, OSError) as exc:
        cause = "; ".join(str(one) for one in exc.args) or repr(exc)
        _log(log, f"# the delivery record of {sorted(fields)} failed: {cause}")
        return cause
    return ""


def _cycle_of(root, story: str) -> str | None:
    from ..state.cycles import closure_find

    closure = closure_find(root, "story", story)
    return str((closure or {}).get("cycle", "")) or None


def _closure_delivery(root, story: str) -> dict:
    from ..state.cycles import closure_find

    closure = closure_find(root, "story", story) or {}
    return dict(closure.get("delivery") or {})


def _remembered(root, story, run, result: dict, log=None, extra: dict | None = None) -> dict:
    from . import deliver as deliver_mod

    return deliver_mod.record(root, story, run, result, log=log, extra=extra)


def _created_event(ctx, root, story, head: str, branch: str, url: str) -> None:
    """``pr.created`` (3.4), once for a link: a kill after the create is
    repaired by the adoption, which writes the event only when the log holds
    none for the link."""
    if _created_event_fired(root, url):
        return
    session = str((ctx.args or {}).get("session", "") or "") if ctx is not None else ""
    try:
        from ..events import TERMINAL_SESSION, EventError, EventLog, events_dir_for

        EventLog(events_dir_for(root), session or TERMINAL_SESSION).log(
            "pr.created", head=head, branch=branch, story=story, url=url
        )
    except (EventError, OSError):
        pass  # an event failure never fails the delivery


def _created_event_fired(root, url: str) -> bool:
    from ..events import events_dir_for

    try:
        directory = events_dir_for(root)
        for day in sorted(directory.glob("*.jsonl")):
            for line in day.read_text(encoding="utf-8").splitlines():
                if '"pr.created"' not in line or url not in line:
                    continue
                event = json.loads(line)
                if event.get("type") == "pr.created" and event.get("url") == url:
                    return True
    except (OSError, ValueError):
        pass
    return False


# -------------------------------------------------------- the body (3.5) ---


def body(root, story: str) -> str:
    """The pull request's body (3.5): the title, the criteria, the trailer."""
    from ..state.artifacts import ArtifactError, load_artifact
    from ..state.story_unit import acs

    try:
        artifact = load_artifact(root, story)
        title = str(artifact.frontmatter.get("title", "")) or story
        criteria = list(acs(getattr(artifact, "body", "") or ""))
    except ArtifactError:
        title, criteria = story, []
    lines = [title, ""]
    if criteria:
        lines.append("## Criteria")
        lines.append("")
        lines.extend(f"- {one}" for one in criteria)
        lines.append("")
    lines.extend(_more(root, story))  # H2: the flag sections (D9)
    lines.append(checks.trailer_line(story))
    return "\n".join(lines)


def _more(root, story: str) -> list[str]:
    """The pull request's flag sections (H2, D9): the body of
    :func:`vsdd.flags.lifecycle.pull_sections`, the trailer staying the
    caller's. A fault of a source is that function's line."""
    from ..flags import lifecycle

    return lifecycle.pull_sections(root, story)
