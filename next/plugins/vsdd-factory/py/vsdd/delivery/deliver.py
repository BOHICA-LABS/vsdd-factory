"""The job's work function (plan delivery.md 3.1 to 3.4, D1 to D14).

The whole delivery runs in the worker (D1): the command only attaches, so a
killed call loses nothing. The result carries the private ``run`` key, which
the command removes unless it names the run it asked with. The worker raises
only for a defect, which the job layer turns into the ``""`` row — except a
:class:`~vsdd.state.worktrees.WorktreeError`, which is D7's ``refused``:
nothing has moved, and the next run finishes.

Order (D2, S4R-delivery-3): rows 1 and 2; resumption (a closure with
``merged_sha`` goes straight to the cleanup and answers ``merged``; an intent
is adopted or dropped); then the rows in the plan's order — admission (3),
mode (4), strategy (5), the worktree clean (6), red (7), green (8), the
verdict match (9), the demo gate (10), needs-person (11), the target branch
(12) — the merge, the move and the record under the delivery lock; the event,
the flush and the cleanup. The row-9 verdict is computed before rows 6 to 8
(the conflict answer of D2 needs it) but its refusal is returned after them.
"""

from __future__ import annotations

import json
from pathlib import Path

from . import checks, local

#: The empty output: every field of ``delivery-data``, empty where the
#: delivery has nothing to say. It is the job layer's ``error_shape``.
EMPTY = {
    "ok": False,
    "error": "",
    "state": "",
    "pr": "",
    "merged_sha": "",
    "detail": "",
    "reviewed_sha": "",
    "changed_files": [],
    "diff_patch": "",
    "needs_person": "",
    "hand_items": [],
}

DETAIL_CAP = 400

#: The opening words of the clause a conflict answer's ``detail`` carries
#: behind its list (ORCH-645): the work the merge brought in. The story
#: script holds the same words in one constant of its body and reads the
#: clause out of the detail by them — no schema key is added.
MERGE_BRINGS_IN = "the merge brings in work that is not this story's change"

#: At most this many files, and this many commits, are named in the clause;
#: a longer list names the first of its kind and the count of the rest.
NAMED_FILES = 20
NAMED_COMMITS = 10

#: A commit's subject in the clause is cut here, unprintable characters
#: folded to blanks.
SUBJECT_CAP = 60

#: How often the target branch may prove stale before the attempt is a
#: refusal (row 14, D11).
TARGET_ATTEMPTS = 5

#: The retry sentinel of D4: the story branch moved between the checks and
#: the merge, so the checks run again from row 3 — once.
_AGAIN = object()

#: The public name of :data:`_AGAIN` (UNIT-TEMPLATE [K8]): the sentinel
#: crosses module bounds — ``pr.deliver`` returns it — and a module's
#: underscore names do not.
AGAIN = _AGAIN


def home_of(root, story):
    """The site of the story's member (3.1): ``SH.unit_site``'s answer when
    the story names a member, else ``None`` — the root, as today (D6,
    WR-hub-deliver-2: the hub level is the single project's form). A
    :class:`HubError` is the refusal answer with its text (M2, M4, M6), so
    the caller answers ``refused`` and nothing runs: test the answer with
    :func:`isinstance` of ``dict``."""
    from ..hub import HubError

    try:
        from ..state.hub import unit_site

        site = unit_site(root, "story", story)
    except HubError as exc:
        return checks.refused(str(exc))
    return site if site.name else None


def work(ctx) -> dict:
    """The whole delivery of ``ctx.args["story"]`` in local mode."""
    story = str(ctx.args.get("story", ""))
    home = home_of(ctx.root, story)
    if isinstance(home, dict):  # a HubError's refusal: nothing ran
        return {**EMPTY, **home, "run": str(ctx.args.get("run", ""))}
    # the member's keywords ride only with a member (D6): without one the
    # call is word for word the single project's (WR-hub-deliver-2)
    kw = {"home": home} if home is not None else {}
    result = _guarded(ctx, story, retrying=False, **kw)
    if result is _AGAIN:
        result = _guarded(ctx, story, retrying=True, **kw)
    result = {**EMPTY, **result}
    result["run"] = str(ctx.args.get("run", ""))
    if not result.get("pr") and _ran_in_pr_mode(ctx, home):
        # 3.1 (r3-C1-2), as one rule in one place: a call that ran in ``pr``
        # mode carries the link — the closure's, read at the exit. Local mode
        # takes no link, so a mode switch after a pull request was opened
        # leaves the local answers ``pr``-empty (r3-C2-1); a configuration
        # that cannot be read leaves ``pr`` as it is.
        result["pr"] = str(_closure_delivery(ctx.root, story).get("pr", "") or "")
    _checked(ctx, result)
    return result


def _ran_in_pr_mode(ctx, home=None) -> bool:
    """Whether the call ran in ``pr`` mode (r3-C2-1): the site's
    ``delivery.mode`` — the member's view at a hub. A configuration that
    cannot be read leaves ``pr`` as it is."""
    try:
        config = home.config if home is not None else (
            ctx.config if ctx.config is not None else _config_of(Path(ctx.root)))
        return checks.delivery_mode(config) == "pr"
    except (OSError, ValueError, KeyError, TypeError):
        return False


def _config_of(root):
    from ..config import load

    return load(root / ".factory" / "factory.toml")


def _checked(ctx, result: dict) -> None:
    """3.5: the work function returns an object it has checked against
    ``delivery-data`` (S4R-delivery-12). A defect raises to the job layer,
    which answers the ``""`` row with the log — a real result is never
    traded for a usage error."""
    from ..schema import validate
    from ..state.store import _registry, schema_of

    problems = validate(result, schema_of("delivery-data"), _registry())
    if problems:
        raise ValueError(
            "the delivery result fails delivery-data: "
            + "; ".join(str(one) for one in problems[:5])
        )


def _guarded(ctx, story: str, *, retrying: bool, home=None) -> dict:
    from ..state.worktrees import WorktreeError

    try:
        return _deliver(ctx, story, retrying=retrying, home=home)
    except WorktreeError as exc:
        # D7, ORDER.md rule 7: a git write the sandbox or git refused is
        # answered refused, with the cause, and nothing is undone. Before
        # row 2 passes nothing is recorded (3.3); after it, _deliver records.
        return checks.refused(exc.message)


def _deliver(ctx, story: str, *, retrying: bool = False, home=None) -> dict:
    from ..state.worktrees import WorktreeError

    root = Path(ctx.root)
    run = str(ctx.args.get("run", ""))

    closure, refusal = checks.closure_in_open_cycle(root, story)
    if refusal is not None:
        return refusal
    refusal = checks.story_in_run(root, run, story)
    if refusal is not None:
        return refusal

    # Rows 1 and 2 passed: every outcome from here on is recorded in the
    # closure (3.4, S4R-delivery-8) — a WorktreeError included.
    try:
        return _after_run(ctx, root, story, run, home=home, retrying=retrying)
    except WorktreeError as exc:
        return _remembered(root, story, run, checks.refused(exc.message), log=ctx.log)


def _after_run(ctx, root, story: str, run: str, *, home=None, retrying: bool = False) -> dict:
    delivery = _closure_delivery(root, story)
    if delivery.get("merged_sha"):
        # D2: the story is delivered; only the cleanup, the event and the
        # flush can be missing. The intent may still name the target branch
        # for the missed event (S4R-delivery-15a); without it the branch comes
        # from the story's target, which admission recorded (D5's second
        # route writes no intent at all, S4R-delivery-C1-2).
        intent = local.read_intent(root, story)
        branch = str((intent or {}).get("branch", "")) or str(delivery.get("branch", ""))
        return _cleaned(ctx, root, story, str(delivery.get("merged_sha", "")),
                        str(delivery.get("head", "")), branch=branch,
                        url=str(delivery.get("pr", "")), home=home)

    from ..config import load

    config = home.config if home is not None else (
        ctx.config if ctx.config is not None else load(Path(root) / ".factory" / "factory.toml"))

    # T-DELIVERY, the team row (3.5): the opening sync, the mode and the
    # claim, read after the configuration stands and before any row runs.
    from . import team

    refusal = team.refusal(ctx, root, story, run, config)
    if refusal is not None:
        return _remembered(root, story, run, refusal, log=ctx.log)

    intent = local.read_intent(root, story)
    if intent and intent.get("story") == story:
        adopted = _adopt(ctx, root, story, run, intent, home=home)
        if adopted is not None:
            return adopted
        local.drop_intent(root, story)

    if checks.delivery_mode(config) == "pr":
        # 5.2's resumption runs before anything reads the base: a kill inside
        # a kept rebase is finished before admission's descent test and the
        # rows read it (delivery-pr 5.2).
        from . import pr as _pr

        _pr.resume_kept_rebase(root, story)

    spec, admission_refusal = checks.admission(root, run, story)      # row 3
    if admission_refusal is not None:
        return _remembered(root, story, run, admission_refusal, log=ctx.log)
    if checks.delivery_mode(config) == "pr":                          # row 4's pr side
        from . import pr

        return pr.deliver(ctx, root, story, run, spec, config, retrying=retrying,
                          **({"home": home, "member": home.name}
                             if home is not None else {}))
    refusal = checks.mode(config)                                     # row 4
    if refusal is not None:
        return _remembered(root, story, run, refusal, log=ctx.log)
    strategy_name = checks.strategy(config)                           # row 5
    if not isinstance(strategy_name, str):
        return _remembered(root, story, run, strategy_name, log=ctx.log)

    tree = Path(spec["worktree"])
    head = spec["head"]
    base = spec["base"]
    target_branch = spec["target"]

    # Row 9 is computed here because the conflict answer of D2 needs it, but
    # its refusal is returned after rows 6 to 8 (S4R-delivery-3). The
    # ancestry is read in the member's home (WR-hub-deliver-8), where its
    # commits live.
    review = checks.review_state(
        root, story, spec,
        **({"home": home.git} if home is not None else {}))

    if _merge_head_set(tree):
        # D2, D10: a repair step that died is simply run again — the conflict
        # is answered again before the dirty row would complain about the
        # markers the merge in progress itself wrote. The merged-in commit is
        # MERGE_HEAD's: D10's old, not the branch's head now.
        return _conflict_again(root, story, run, spec, review, tree,
                               _merge_head_commit(tree), home=home)

    dirty = checks.clean_worktree(tree, config)                      # row 6
    if dirty:
        refusal = checks.dirty_refusal(local.relative(root, tree), list(dirty))
        if not checks.holds_commits(root, base, head,
                                    **({"home": home.git} if home is not None else {})):
            # ORCH-684, term (4): the branch holds no commit above its base
            # and the worktree holds uncommitted work — "its work was never
            # committed", the story goes by (b). Row 6's own text stands (the
            # packet's Delivery-said line names the uncommitted files), and
            # the record carries the marker the story's checkpoint opens its
            # one decision from, at once. A branch that holds commits keeps
            # row 6 as it stands, unmarked.
            refusal["nothing_changed"] = head
        return _remembered(root, story, run, refusal, log=ctx.log)

    _red_row, refusal = checks.red_record(root, story, base, head)   # row 7
    if refusal is not None:
        return _remembered(root, story, run, refusal, log=ctx.log)
    _green_row, refusal = checks.green_record(root, story, head)     # row 8
    if refusal is not None:
        return _remembered(root, story, run, refusal, log=ctx.log)
    if review["kind"] == "none":                                     # row 9
        return _remembered(root, story, run, review["refusal"], log=ctx.log)
    if review["kind"] == "stale":
        return _remembered(
            root, story, run,
            _stale_output(root, story, review["sha"], head, base, tree,
                          home=home.git if home is not None else None),
            log=ctx.log,
        )

    _demo_row, refusal = checks.demo_holds(root, story, run, head)   # row 10
    if refusal is not None:
        return _remembered(root, story, run, refusal, log=ctx.log)

    from . import governed

    need = governed.measure(root, config, story=story, cycle=spec["cycle"], tree=tree,
                            base=base, head=head,
                            against=f"refs/heads/{target_branch}", target=target_branch,
                            **({"home": home.git} if home is not None else {}))
    if need.refusal is not None:                                      # rows 11a, 11b, 12
        return _remembered(root, story, run, need.refusal, log=ctx.log)
    if need.waits:                                                    # row 11
        return _remembered(root, story, run, governed.waiting(need, head=head), log=ctx.log,
                           extra=governed.record(need, head=head))
    refusal = checks.target_exists(root, target_branch,                # row 12
                                    **({"home": home.git} if home is not None else {}))
    if refusal is not None:
        return _remembered(root, story, run, refusal, log=ctx.log)

    return _under_lock(ctx, root, story, run, spec, config, strategy_name,
                       review, retrying, home=home)


# ------------------------------------------------------ the merge under the lock ---


def _under_lock(ctx, root, story, run, spec, config, strategy_name, review, retrying: bool,
                home=None) -> dict:
    from ..state import gitrun, worktrees
    from ..state.store import StoreBusy, locked

    git_at = home.git if home is not None else root
    repo = home.name if home is not None else ""
    target_branch, tree, head = spec["target"], Path(spec["worktree"]), spec["head"]
    base, cycle = spec["base"], spec["cycle"]
    title = _title(root, story)
    wait = local.lock_wait(ctx)
    try:
        with locked(root, local.LOCK, wait=wait):
            for _attempt in range(1, TARGET_ATTEMPTS + 1):
                old = _target_head(git_at, target_branch)
                if old is None:
                    return _remembered(
                        root, story, run, checks.target_missing_refusal(target_branch),
                        log=ctx.log,
                    )
                integration = worktrees.integration_path(root, repo=repo)
                if (integration / ".git").exists():
                    # WB-gate-wave-6: the worktree is the tool's own — proved
                    # by the gate-wave predicate before anything resets it;
                    # a person's or a foreign worktree standing there is
                    # refused with the gate's remedy line, never reset.
                    from ..gates.gate_wave import integration_is_ours

                    own, what = integration_is_ours(root, repo=repo)
                    if not own:
                        return _remembered(
                            root, story, run,
                            checks.refused(".worktrees/_integration is not the tool's "
                                           f"worktree ({what})"),
                            log=ctx.log,
                        )
                    # D2: a merge a killed worker left in progress must not
                    # fail the next one.
                    try:
                        gitrun.git(integration, "reset", "--hard")
                    except gitrun.GitError:
                        pass
                integration = worktrees.set_integration(
                    root, old, **({"repo": repo} if repo else {}))
                # The empty merge is judged behind the merge (the round's r3
                # ruling): a branch with no commit above its base and a
                # branch whose squash comes out empty are answered by the
                # count's gate under the no-changes branch below, never
                # before the merge.
                code, line = local.merge_story(ctx, integration, strategy_name, head)
                if code != 0:
                    if local.unmerged(integration):
                        return _remembered(
                            root, story, run,
                            _conflict_from_merge(ctx, root, story, spec, review,
                                                 integration, old, title, home=home),
                        )
                    return _remembered(root, story, run, _merge_refusal(ctx, line, integration),
                                       log=ctx.log)
                code, line = local.commit_staged(ctx, integration, story, title)
                if code != 0:
                    low = line.lower()
                    if any(mark in low for mark in local.NO_CHANGES_MARKS):
                        # D5's second route: the merge left nothing to commit.
                        # A commit whose trailer names the story is adopted as
                        # it sits (S4R-delivery-1): no intent is written and
                        # the branch is not moved — it already holds the
                        # commit, and moving it back would drop what came
                        # after. Nothing to adopt is row 13's second text.
                        found = local.trailer_commit(
                            root, base, target_branch, story,
                            **({"home": git_at} if home is not None else {}))
                        if not found:
                            # C1-2: the marker is written on a measured count
                            # above zero alone — a count that could not be
                            # measured asserts no cause (the base's words,
                            # unmarked), and a measured zero is the
                            # nothing-changed branch below.
                            count = checks.commit_count(root, base, head, home=git_at)
                            if count:
                                # The branch holds commits whose squash the
                                # target already holds: row 13's second text
                                # (the landed words), marked with the head —
                                # ORCH-1798: the record's second marker opens
                                # the story's decision at the first checkpoint.
                                refusal = checks.no_changes_refusal(story,
                                                                    target_branch)
                                refusal["nothing_to_merge"] = head
                                return _remembered(
                                    root, story, run, refusal, log=ctx.log,
                                )
                            if count is None:
                                # C1-2: the count could not be measured —
                                # the base's words, and no cause asserted.
                                return _remembered(
                                    root, story, run,
                                    checks.no_changes_refusal(story, target_branch),
                                    log=ctx.log,
                                )
                            # ORCH-684 (row 68): no commit above the base —
                            # the second readiness chore the plan gate asked
                            # had nothing of its own to change. The true
                            # words, and the record's marker the story's
                            # checkpoint opens its one decision from.
                            return _remembered(
                                root, story, run,
                                checks.nothing_changed_refusal(story, head), log=ctx.log,
                            )
                        target_now = _target_head(git_at, target_branch)
                        if target_now is None or not worktrees.is_ancestor(git_at, found, target_now):
                            continue  # the branch moved as we looked: read it again (D11)
                        return _merged_answer(ctx, root, story, run, cycle, tree, base,
                                              target_branch, found, head, moved_point=True,
                                              home=home)
                    return _remembered(root, story, run, _merge_refusal(ctx, line, integration),
                                       log=ctx.log)
                new = gitrun.git(integration, "rev-parse", "HEAD")
                head_now = head
                local._point("merged")

                local.write_intent(
                    root, story,
                    {
                        "story": story, "run": run, "branch": target_branch,
                        "old": old, "new": new, "head": head_now,
                        "patch_id": _story_patch_id(tree, base, head_now),
                        "at": _now(),
                    },
                )
                local._point("intent")

                # D4: the commit that passed the rows is merged by its id,
                # never by branch name; the story branch is read again before
                # the target moves.
                if _story_tip(tree) != head_now:
                    try:
                        gitrun.git(integration, "reset", "--hard", old)
                    except gitrun.GitError:
                        pass
                    if retrying:
                        return _remembered(
                            root, story, run,
                            checks.story_moved_refusal(
                                _story_branch(root, story, home=home)), log=ctx.log,
                        )
                    return _AGAIN

                status, value = local.move_branch(
                    ctx, target_branch, old, new,
                    **({"home": git_at} if home is not None else {}))
                if status == "stale":
                    continue  # D11: back to reading the target, five times at most
                if status == "dirty":
                    if value.startswith("the sandbox"):
                        # D7: the fast-forward in the person's checkout is a
                        # git write of delivery; refused, nothing undone.
                        return _remembered(root, story, run, checks.refused(value), log=ctx.log)
                    return _remembered(
                        root, story, run,
                        {"ok": False, "state": checks.CHECKOUT_DIRTY, "error": value},
                        log=ctx.log,
                    )
                local._point("moved")
                return _merged_answer(ctx, root, story, run, cycle, tree, base,
                                      target_branch, new, head_now, moved_point=False,
                                      home=home)
            return _remembered(
                root, story, run,
                checks.target_moved_refusal(target_branch, TARGET_ATTEMPTS), log=ctx.log,
            )
    except StoreBusy:
        return _remembered(root, story, run, checks.lock_refusal(local.lock_seconds(wait)),
                           log=ctx.log)


def _merged_answer(ctx, root, story, run, cycle, tree, base, target_branch, new, head_now,
                   *, moved_point: bool, pr: str = "", patch_id: str = "",
                   extra: dict | None = None, home=None) -> dict:
    """The target holds the merge commit: record it, then the event, the
    flush and the cleanup. A record that fails keeps the intent and answers
    refused with its cause (S4R-delivery-2); the next call adopts the intent
    and finishes. No cleanup happens before the record stands. ``pr`` is the
    pull request's link; ``patch_id``, a precomputed one; ``extra``, the
    closure's ``delivery`` keys of the adoption (3.2)."""
    if moved_point:
        local._point("moved")
    mark = patch_id or _story_patch_id(tree, base, head_now)
    cause = _remember_merged(root, story, run, cycle, new, head_now, mark, log=ctx.log,
                             pr=pr, extra=extra)
    if cause:
        return _remembered(
            root, story, run,
            checks.record_failure_refusal(new, target_branch, cause),
            log=ctx.log,
        )
    _events_and_flush(ctx, root, story, target_branch, new, url=pr)
    # The intent outlives the event: a kill before the event leaves it for
    # the resumption's own event, which then carries the branch (S4R-delivery-15a).
    local.drop_intent(root, story)
    local._point("recorded")
    note = _cleanup(ctx, root, story, head_now,
                    **{"home": home} if home is not None else {})
    _refresh_detail(root, story, note, log=ctx.log)
    return {"ok": True, "state": checks.MERGED, "merged_sha": new,
            "reviewed_sha": head_now, "detail": note, "pr": pr}


def _merge_refusal(ctx, line: str, integration) -> dict:
    """Rows 13's first text, classified by cause (D7). The sandbox is sought
    in the whole output, not only the last line (S4R-delivery-10)."""
    if local.sandbox_in(ctx, line):
        return checks.refused(local.sandbox_refusal(ctx, line, integration))
    who = local.who_refused(line, integration)
    return checks.refused(local.merge_refused(ctx, who, integration, line))


# -------------------------------------------------------------- the record ---


def _remembered(root, story, run, result: dict, log=None, extra: dict | None = None) -> dict:
    """Record the outcome in the closure — every outcome after row 2 (3.4).
    A record that fails is logged (S4R-delivery-2) and the answer stands.
    ``extra`` carries the governed delivery's wait keys (3.2), written last.
    A record whose delivery already holds ``merged_sha`` is a delivered
    story's: the outcome is only answered, nothing of it is stored over
    the merge (ORCH-2434)."""
    from ..state.cycles import closure_update
    from ..state.store import now as now_stamp

    cycle = _cycle_of(root, story)
    if cycle is not None:
        detail = local.for_record(root, str(result.get("detail") or result.get("error") or ""))
        detail = detail[:DETAIL_CAP]
        state = str(result.get("state", ""))
        needs = str(result.get("needs_person", ""))

        def mutate(record: dict) -> None:
            delivery = record.setdefault("delivery", {})
            # ORCH-2434: the merge is the delivered story's truth. While the
            # delivery holds ``merged_sha`` a later outcome is answered and
            # stored nowhere — the record stands key for key as the merge
            # wrote it, the caller's answer unchanged.
            if delivery.get("merged_sha"):
                return
            delivery["state"] = state
            delivery["detail"] = detail
            delivery["needs_person"] = needs
            delivery["run"] = run
            delivery["at"] = now_stamp()
            # ORCH-684 and ORCH-1798: a refusal that named its cause is marked
            # by its own key (`nothing_changed`, `nothing_to_merge`), beside
            # ``state`` and ``detail``, with the commit it named — and each is
            # cleared for every other outcome, so the record never carries a
            # run's marker beside another run's answer.
            for key in ("nothing_changed", "nothing_to_merge"):
                marker = str(result.get(key) or "")
                if marker:
                    delivery[key] = marker
                else:
                    delivery.pop(key, None)
            delivery.update(extra or {})

        try:
            closure_update(root, cycle, "story", story, mutate)
        except Exception as exc:  # noqa: BLE001 - the answer outranks the record
            _log_line(log, f"# the closure record of the {state or 'answered'} outcome "
                           f"failed: {_cause(exc)}")
    # The hand items travel with the answer (P2, RT P6): the three states
    # after which the story script reviews its scoped loop name the items
    # the story's head holds; every other path carries the empty list from
    # :data:`EMPTY` — a fault of the read is ``[]`` too, never a raise.
    if str(result.get("state", "")) in (checks.CONFLICT, checks.CI_FAILED,
                                        checks.REVIEW_STALE):
        result["hand_items"] = _hand_items(root, story, cycle)
    else:
        result.setdefault("hand_items", [])
    return result


def _hand_items(root, story: str, cycle) -> list:
    """The story's items at the head of its worktree, each patch written
    beside the story's diff patch (P2). A worktree without a readable
    ``HEAD`` answers no items at its head; a fault of the items' reads
    reaches the run's failure path, not a silent ``[]``."""
    from ..state import gitrun
    from ..state import handcommits as HC
    from ..state.worktrees import story_path

    tree = story_path(root, story)
    head = ""
    if (tree / ".git").exists():
        try:
            head = gitrun.git(tree, "rev-parse", "--verify", "HEAD").strip()
        except gitrun.GitError:
            head = ""
    return HC.unit_items(root, str(cycle or ""), story, head, write=True)


def _remember_merged(root, story, run, cycle, new, head, patch_id, log=None,
                     pr: str = "", extra: dict | None = None) -> str:
    """The merged record (3.4). Returns ``''`` when written, else the cause
    (S4R-delivery-2): the caller keeps the intent, does no cleanup and
    answers refused, so the next call adopts the intent. ``pr`` is the link
    of the pull request the merge went through (plan delivery-pr.md 3.4);
    ``extra``, the adoption's ``{merged_by, landed}`` (3.2)."""
    from ..state.cycles import closure_update
    from ..state.store import now as now_stamp

    def mutate(record: dict) -> None:
        delivery = record.setdefault("delivery", {})
        delivery["state"] = checks.MERGED
        delivery["detail"] = ""
        delivery["needs_person"] = ""
        delivery["run"] = run
        delivery["at"] = now_stamp()
        delivery["merged_sha"] = new
        delivery["pr"] = pr
        delivery["head"] = head
        delivery["patch_id"] = patch_id
        # ORCH-684 and ORCH-1798: both markers are cleared for every other
        # outcome — the merged record keeps no earlier refusal's marker
        # beside ``state`` ``merged``.
        delivery.pop("nothing_changed", None)
        delivery.pop("nothing_to_merge", None)
        delivery.update(extra or {})

    try:
        closure_update(root, cycle, "story", story, mutate)
    except Exception as exc:  # noqa: BLE001 - reported, never fatal
        cause = _cause(exc)
        _log_line(log, f"# the merged record failed: {cause}")
        return cause
    return ""


def _refresh_detail(root, story: str, note: str, log=None) -> None:
    """3.4: the merged closure's ``detail`` is the output's detail — the
    cleanup's note (D12: a removal that fails leaves the reason there)."""
    if not note:
        return
    from ..state.cycles import closure_update

    def mutate(record: dict) -> None:
        delivery = record.setdefault("delivery", {})
        if delivery.get("state") == checks.MERGED:
            delivery["detail"] = local.for_record(root, note)[:DETAIL_CAP]

    try:
        closure_update(root, _cycle_of(root, story), "story", story, mutate)
    except Exception as exc:  # noqa: BLE001 - the merged answer stands
        _log_line(log, f"# the cleanup note could not be recorded: {_cause(exc)}")


def _cause(exc: Exception) -> str:
    return "; ".join(str(one) for one in exc.args) or repr(exc)


def _log_line(log, text: str) -> None:
    if log is None:
        return
    try:
        with open(Path(log), "ab") as handle:
            handle.write(f"{text}\n".encode("utf-8"))
    except OSError:
        pass  # a log write never fails the delivery


# ----------------------------------------------------------- output shapes ---


def _stale_output(root, story, reviewed, head, base, tree, home=None) -> dict:
    from ..gates.diffpatch import write_patch
    from ..state.verdicts import changed_files as changed_between

    # ``home`` is the directory the git calls run at (D6): the site's git
    # dir, which every caller passes as a plain path
    git_at = home if home is not None else root
    return {
        "ok": True,
        "state": checks.REVIEW_STALE,
        "detail": (
            f"the converged review is at {reviewed[:12]}, before the head {head[:12]}: "
            "run the review again over the range"
        ),
        "reviewed_sha": reviewed,
        "changed_files": changed_between(git_at, reviewed, head) or [],
        "diff_patch": write_patch(root, story, base, head, tree=tree, since=reviewed),
    }


def _conflict_again(root, story, run, spec, review, tree, merged_in: str,
                    home=None) -> dict:
    """The conflict answer while a merge is already in progress (D2, D10).
    ``merged_in`` is the commit the waiting merge brought in — D10's old."""
    reviewed = review.get("sha", "") if review["kind"] != "none" else ""
    files = _conflict_files(root, spec, reviewed, merged_in, home=home)
    detail = bring_detail(
        root, spec, merged_in, files,
        f"the merge is in progress in {local.relative(root, tree)}: resolve "
        "these files, then run the story again: ",
        home=home,
    )
    return {
        "ok": True,
        "state": checks.CONFLICT,
        "detail": detail,
        "reviewed_sha": reviewed,
        "changed_files": files,
        "diff_patch": "",
    }


def _conflict_from_merge(ctx, root, story, spec, review, integration, old, title,
                         home=None) -> dict:
    """D10: the integration worktree is reset to ``old``; the integration
    branch's head is brought into the story branch, where the conflicts stay
    as markers with the merge in progress for the repair step."""
    from ..state import gitrun

    try:
        gitrun.git(integration, "reset", "--hard", old)
    except gitrun.GitError:
        pass
    tree = Path(spec["worktree"])
    in_progress, tail, error = local.merge_in(ctx, tree, old, story, title)
    if error:
        return checks.refused(error)
    reviewed = review.get("sha", "") if review["kind"] != "none" else ""
    # The conflict's files are those of the merge the tool made and threw
    # away: the ranges against ``old``, the head the integration was reset
    # to — never the branch's head now (S4R-delivery-15b).
    files = _conflict_files(root, spec, reviewed, old, home=home)
    if in_progress:
        detail = bring_detail(
            root, spec, old, files,
            f"the merge is in progress in {local.relative(root, tree)}: resolve these "
            "files, then run the story again: ",
            home=home,
        )
    else:
        detail = bring_detail(root, spec, old, files,
                              f"{tail}; the story's files in the merge: ", home=home)
    return {
        "ok": True,
        "state": checks.CONFLICT,
        "detail": detail,
        "reviewed_sha": reviewed,
        "changed_files": files,
        "diff_patch": "",
    }


def _conflict_files(root, spec, reviewed: str, old: str, merge_base: str = "",
                    home=None) -> list[str]:
    """The files of the conflict (D10): the story's change joined with what
    the target brings in — G3's ``changed_files`` for both ranges, against
    ``old``, the head the integration worktree was reset to. ``merge_base``
    is the commit the ranges start from; ``pr`` mode passes the one it took
    by commit id, local mode reads the target's branch (S4 D10). ``home`` is
    the directory the git calls run at (D6: ``None`` is the project root)."""
    from ..state.verdicts import changed_files as changed_between

    # one home form across the package (WR-hub-deliver-1): ``home`` is the
    # site, whose ``git`` directory the calls run at; ``None`` is the root
    git_at = home.git if home is not None else root
    files: list[str] = []
    if reviewed:
        files.extend(changed_between(git_at, reviewed, spec["head"]) or [])
    if not merge_base:
        merge_base = checks.merge_base_of(root, spec["target"], spec["head"], home=git_at)
    if merge_base and old:
        # the member's history lives in its own repository (D6): the second
        # range is read in the same home as the first (WR-hub-deliver-8)
        files.extend(changed_between(git_at, merge_base, old) or [])
    seen: set[str] = set()
    out = []
    for name in files:
        if name not in seen:
            seen.add(name)
            out.append(name)
    return out


def _fold_subject(text: str) -> str:
    """A subject for the clause: every unprintable character folded to a
    blank, cut at :data:`SUBJECT_CAP` (ORCH-645)."""
    folded = "".join(c if c.isprintable() else " " for c in text)
    return folded[:SUBJECT_CAP]


def named_list(names: list[str], limit: int) -> str:
    """A clause list rendered: at most ``limit`` names, then `` and <n>
    more``; a list with nothing in it is written ``none`` (ORCH-645)."""
    if not names:
        return "none"
    out = ", ".join(names[:limit])
    if len(names) > limit:
        out += f" and {len(names) - limit} more"
    return out


def brought_names(root, spec, old: str, merge_base: str = "", home=None) -> tuple:
    """The names of what the merge brings in (ORCH-645): the files the range
    from the merge base to ``old`` changes and the range from the merge base
    to the story's head does not, and the commits ``old`` holds and the
    story's head does not, newest first, each by twelve characters of its id
    and its subject in parentheses. ``old`` is the head the delivery read,
    never the branch's head now. The merge base is the one
    :func:`_conflict_files` takes when none is given. Empty lists when git
    cannot say a range or the merge base — a file of the story's own range
    is never named."""
    from ..state import digests
    from ..state import gitrun
    from ..state.verdicts import changed_files as changed_between

    git_at = home.git if home is not None else root
    if not old:
        return [], []
    if not merge_base:
        merge_base = checks.merge_base_of(root, spec["target"], spec["head"],
                                          home=git_at)
    if not merge_base:
        return [], []
    story_side = changed_between(git_at, merge_base, spec["head"])
    target_side = changed_between(git_at, merge_base, old)
    if story_side is None or target_side is None:
        return [], []
    files = [name for name in target_side if name not in set(story_side)]
    try:
        log = gitrun.git(git_at, "log", "--format=%H%x1f%s",
                         f"{spec['head']}..{old}")
    except gitrun.GitError:
        return [], []
    commits = []
    for line in log.split("\n"):
        ident, _, subject = line.strip().partition("\x1f")
        if digests.COMMIT_ID_RE.fullmatch(ident):
            commits.append(f"{ident[:12]} ({_fold_subject(subject)})")
    return files, commits


def bring_detail(root, spec, old: str, files: list[str], prefix: str,
                 merge_base: str = "", home=None) -> str:
    """A conflict answer's ``detail`` (ORCH-645): ``prefix`` — the base
    sentence up to its list — with the files to resolve, the conflict's files
    less the files named as brought in, then, where the merge brought in
    something, one clause naming those files and commits. Where nothing is
    named the detail is the base's: ``prefix`` with the whole list."""
    brought_files, brought_commits = brought_names(root, spec, old,
                                                   merge_base=merge_base, home=home)
    if not brought_files and not brought_commits:
        return prefix + ", ".join(files)
    dropped = set(brought_files)
    resolve = [name for name in files if name not in dropped]
    clause = ("; " + MERGE_BRINGS_IN
              + ": files changed only on the branch merged in, with nothing to "
                "resolve in them: " + named_list(brought_files, NAMED_FILES)
              + "; commits merged in, newest first: "
              + named_list(brought_commits, NAMED_COMMITS))
    return prefix + (", ".join(resolve) if resolve else "none") + clause


# ------------------------------------------------------- resumption and adoption ---


def _adopt(ctx, root, story, run, intent: dict, home=None) -> dict | None:
    """D5: an intent whose commit sits on the target and carries the trailer
    is adopted with no second merge; anything else is dropped."""
    from ..state.worktrees import is_ancestor

    git_at = home.git if home is not None else root
    new = str(intent.get("new", ""))
    branch = str(intent.get("branch", ""))
    if not new or not branch:
        return None
    target_now = _target_head(git_at, branch)
    if target_now is None or not is_ancestor(git_at, new, target_now):
        return None
    if not local.carries_trailer(
            root, new, story,
            **({"home": git_at} if home is not None else {})):
        return None
    head = str(intent.get("head", ""))
    cycle = _cycle_of(root, story) or ""
    cause = _remember_merged(root, story, run, cycle, new, head,
                             str(intent.get("patch_id", "")), log=ctx.log)
    if cause:
        return _remembered(
            root, story, run,
            checks.record_failure_refusal(new, branch, cause),
            log=ctx.log,
        )
    _events_and_flush(ctx, root, story, branch, new)
    # The intent is dropped after the event, as everywhere (S4R-delivery-C1-2):
    # a kill before the event leaves it for the next resumption, whose event
    # then carries the branch.
    local.drop_intent(root, story)
    note = _cleanup(ctx, root, story, head,
                    **{"home": home} if home is not None else {})
    _refresh_detail(root, story, note, log=ctx.log)
    return {"ok": True, "state": checks.MERGED, "merged_sha": new,
            "reviewed_sha": head, "detail": note}


def _cleaned(ctx, root, story, new, head, branch: str = "", url: str = "",
             home=None) -> dict:
    """The resumption answer: the record stands, the cleanup and the event
    finish here. A kill between the merged record and the event lost
    ``pr.merged`` for good; the event log is consulted and the event emitted
    when it is missing (S4R-delivery-15a). The intent, whose branch the
    event may still need, is dropped only after the event (S4R-delivery-C1-2)."""
    note = _cleanup(ctx, root, story, head,
                    **{"home": home} if home is not None else {})
    _refresh_detail(root, story, note, log=ctx.log)
    _events_and_flush(ctx, root, story, branch, new, url=url)
    local.drop_intent(root, story)
    return {"ok": True, "state": checks.MERGED, "merged_sha": new,
            "reviewed_sha": head, "detail": note, "pr": url}


def _cleanup(ctx, root, story, head: str, home=None) -> str:
    """D12: stop the product, remove the worktree, delete the branch only
    while it is still at the delivered commit (a squashed branch is unmerged
    to git, and no merged check is asked). A removal that fails leaves
    ``merged`` standing, with the reason in ``detail``. Returns the note."""
    from ..gates import jobs
    from ..state import gitrun
    from ..state.worktrees import remove_story

    # one home form across the package (WR-hub-deliver-1): ``home`` is the
    # site, whose ``git`` directory the calls run at; ``None`` is the root
    git_at = home.git if home is not None else root
    notes: list[str] = []
    try:
        jobs.stop_products(root, subject=story)
    except Exception as exc:  # noqa: BLE001
        notes.append(f"the product could not be stopped: {exc}")
    try:
        remove_story(root, story)
    except Exception as exc:  # noqa: BLE001
        notes.append(f"the worktree could not be removed: {exc}")
    branch = _story_branch(root, story, home=home)
    if branch and head:
        try:
            gitrun.git(git_at, "update-ref", "-d", f"refs/heads/{branch}", head)
        except gitrun.GitError:
            pass  # the branch moved or is gone: it is kept, ``merged`` stands
    return "; ".join(notes)


def _events_and_flush(ctx, root, story, branch, new, url: str = "") -> None:
    """The event (D14) and one flush after the merge is recorded (D13). The
    event is emitted once for a delivered commit: a kill between the merged
    record and the event is repaired by the resumption, which finds no
    ``pr.merged`` for the commit and emits it (S4R-delivery-15a). A delivery
    writes its event whoever calls it (E2RUN-5): without a session — a
    person at a terminal — the line carries the fixed name of a terminal
    call, as ``vsdd state decide`` writes its own."""
    session = str(ctx.args.get("session", "") or "")
    if not _merged_event_fired(root, story, new):
        try:
            from ..events import TERMINAL_SESSION, EventError, EventLog, events_dir_for

            EventLog(events_dir_for(root), session or TERMINAL_SESSION).log(
                "pr.merged", head=new, branch=branch, story=story, url=url
            )
        except (EventError, OSError):
            pass  # an event failure never fails the delivery
    from ..state.commits import flush

    flushed = flush(root, f"story deliver {story}")
    if not flushed.get("ok"):
        _log_line(ctx.log, f"# the flush after the merge is "
                           f"{flushed.get('state', 'failed')}: {flushed.get('error', '')}")


def _merged_event_fired(root, story: str, new: str) -> bool:
    """Whether the event log already holds a ``pr.merged`` for this story and
    commit — the evented mark of S4R-delivery-15a."""
    from ..events import events_dir_for

    directory = events_dir_for(root)
    try:
        for day in sorted(directory.glob("*.jsonl")):
            for line in day.read_text(encoding="utf-8").splitlines():
                if '"pr.merged"' not in line:
                    continue
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                if (event.get("type") == "pr.merged"
                        and event.get("story") == story
                        and event.get("head") == new):
                    return True
    except OSError:
        pass
    return False


# ----------------------------------------------------------------- little ---


def _closure_delivery(root, story: str) -> dict:
    """The story closure's ``delivery`` keys, empty when there is none."""
    from ..state.cycles import closure_find

    try:
        closure = closure_find(root, "story", story) or {}
    except Exception:  # noqa: BLE001 - a defect is the job layer's to report
        return {}
    return dict(closure.get("delivery") or {})


def _cycle_of(root, story: str) -> str | None:
    from ..state.cycles import closure_find

    try:
        closure = closure_find(root, "story", story)
    except Exception:  # noqa: BLE001 - a defect is the job layer's to report
        return None
    return str((closure or {}).get("cycle", "")) or None


def _title(root, story: str) -> str:
    from ..state.artifacts import ArtifactError, load_artifact

    try:
        return str(load_artifact(root, story).frontmatter.get("title", "")) or story
    except ArtifactError:
        return story


def _story_patch_id(tree, base: str, head: str) -> str:
    from ..state.gate_evidence import patch_id
    from ..state.store import StoreRefused

    try:
        return patch_id(tree, base, head)
    except StoreRefused:
        return ""


def _story_tip(tree) -> str:
    from ..state.worktrees import head

    try:
        return head(tree)
    except Exception:  # noqa: BLE001 - a gone worktree reads as no tip
        return ""


def _merge_head_set(tree) -> bool:
    from ..state import gitrun

    try:
        raw = gitrun.git(tree, "rev-parse", "--git-path", "MERGE_HEAD").strip()
    except gitrun.GitError:
        return False
    path = Path(raw if Path(raw).is_absolute() else Path(tree) / raw)
    return path.is_file()


def _merge_head_commit(tree) -> str:
    """The commit the waiting merge brought in (D10's old), empty when none."""
    from ..state import gitrun

    try:
        return gitrun.git(tree, "rev-parse", "MERGE_HEAD").strip()
    except gitrun.GitError:
        return ""


def _target_head(root, branch: str) -> str | None:
    from ..state import gitrun

    try:
        return gitrun.git(root, "rev-parse", f"refs/heads/{branch}")
    except gitrun.GitError:
        return None


def _story_branch(root, story: str, home=None) -> str:
    from ..config import load
    from ..state.worktrees import branch_name

    try:
        # one home form across the package: the site's own configuration,
        # read from the site (WR-hub-deliver-8); ``None`` is the project's
        config = home.config if home is not None else None
        if config is None:
            config = load(Path(root) / ".factory" / "factory.toml")
        return branch_name(config, story)
    except Exception:  # noqa: BLE001 - the design default
        return f"story/{story}"


def _now() -> str:
    from ..state.store import now as now_stamp

    return now_stamp()


# ------------------------------------------------- the wrappers of pr mode ---
# The public faces the ``pr`` sequence calls (plan delivery-pr.md 2): the
# record, the ``review_stale`` output and the merged answer are this module's
# to make, in both modes.


def record(root, story, run, result: dict, log=None, extra: dict | None = None) -> dict:
    """Record the outcome in the closure, as every outcome after row 2 (3.4)."""
    return _remembered(root, story, run, result, log=log, extra=extra)


def stale_output(root, story, reviewed, head, base, tree, home=None) -> dict:
    """The ``review_stale`` output (3.1)."""
    return _stale_output(root, story, reviewed, head, base, tree, home=home)


def merged_answer(ctx, root, story, run, cycle, tree, base, target_branch, new, head_now,
                  *, moved_point: bool, pr: str = "", patch_id: str = "",
                  home=None, extra: dict | None = None) -> dict:
    """The merged answer: the record, the event, the flush and the cleanup.
    ``extra`` is the adoption's ``delivery`` keys (3.2, A4); ``home`` is the
    site whose ``git`` directory the cleanup's git calls run at (D6) — the
    cleanup deletes the story branch and reads its name where the member's
    history lives."""
    return _merged_answer(ctx, root, story, run, cycle, tree, base, target_branch, new,
                          head_now, moved_point=moved_point, pr=pr, patch_id=patch_id,
                          extra=extra, home=home)


def title(root, story: str) -> str:
    """The story's title, as the merge subject names it."""
    return _title(root, story)


def conflict_files(root, spec, reviewed: str, old: str, merge_base: str = "",
                   home=None) -> list:
    """The files of the conflict (D10), against ``old`` and ``merge_base``."""
    return _conflict_files(root, spec, reviewed, old, merge_base=merge_base, home=home)


def story_patch_id(tree, base: str, head: str) -> str:
    """The patch id of the story's diff at ``head`` against ``base``."""
    return _story_patch_id(tree, base, head)


def merge_head_commit(tree) -> str:
    """The commit a merge in progress brought in; empty when none is waiting."""
    return _merge_head_commit(tree)


def log_line(log, text: str) -> None:
    """One diagnostic line on the job's log, whoever is reporting (5.1)."""
    _log_line(log, text)
