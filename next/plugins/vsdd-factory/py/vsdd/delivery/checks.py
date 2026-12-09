"""The refusal list of ``vsdd story deliver`` (plan delivery.md 3.3, D3, D9).

The list exists here and nowhere else (AU-S2-01): every row's text is built
in this module, in the order the plan fixes, and nothing restates it. The
first failing row is the error, word for word. Nothing is written before
row 2 passes.

The verdict match is :func:`review_state` (D3): the converged verdict that
covers the head, else — from the freshest records, or from the closure alone
when no counted record exists anywhere — the last converged verdict at an
ancestor of the head, which is ``review_stale`` and not a refusal.
"""

from __future__ import annotations

from ..state.store import StoreRefused

REFUSED = "refused"
CHECKOUT_DIRTY = "checkout_dirty"
REVIEW_STALE = "review_stale"
CONFLICT = "conflict"
MERGED = "merged"
CI_FAILED = "ci_failed"
QUEUED = "queued"


def refused(error: str, needs_person: str = "") -> dict:
    """A ``refused`` outcome: ``ok`` false, exit 1, the row's text."""
    return {"ok": False, "state": REFUSED, "error": error, "needs_person": needs_person}


# --------------------------------------------- the rows' texts, built once ---
# Every row's text is built here and nowhere else (S4R-delivery-5): deliver.py
# calls these, it never restates a wording.


def dirty_refusal(where: str, files: list[str]) -> dict:
    """Row 6."""
    return refused(
        f"uncommitted changes in {where}: commit them, then run the gates again: "
        + ", ".join(files)
    )


def unlisted_refusal(story: str, target: str, last: str) -> dict:
    """11a: the files the story changes cannot be listed."""
    return refused(f"the files {story} changes against {target} cannot be listed: {last}")


def descope_refusal(story: str) -> dict:
    """11b: the story's ``merge`` decision was stored ``rejected``."""
    return refused(f"{story} was descoped by decision merge.{story}: it is not delivered")


def hotfix_target_refusal(target: str, remote: str) -> dict:
    """G-T: the hotfix target is not on the remote and the one push of D7
    was not made or was not taken."""
    return refused(
        f"{target} is not on {remote}: a person pushes it once "
        f"(git push {remote} {target}), then run the story again"
    )


def maintain_report_only_line(cycle: str) -> str:
    """``--maintain`` beside an open cycle of another kind."""
    return f"cycle {cycle} is open: maintain is report-only until it closes"


def unowned_finding_line(key: str, owner: str) -> str:
    """A finding whose owner builds no story kind (Q10)."""
    return f"finding {key}: owner {owner} builds no story kind: a person decides"


def target_missing_refusal(target_branch: str) -> dict:
    """Row 12 (the one text; both the pre-lock check and the under-lock
    re-read answer it)."""
    return refused(f"target branch {target_branch} does not exist")


def no_changes_refusal(story: str, target_branch: str) -> dict:
    """Row 13's second text: the merge left nothing to commit and no commit
    of ``<base>..<target>`` carries the story's trailer (D5). It stays the
    answer for a branch that holds commits above its base (ORCH-684)."""
    return refused(f"{story} has no changes against {target_branch}")


def commit_count(root, base: str, head: str, *, home=None) -> int | None:
    """The number of commits in ``<base>..<head>`` (ORCH-684's split of row
    13), or ``None`` where the count cannot be measured: a git fault, or no
    range to read. The third answer of the count (the r2 check C1-2): a
    count that could not be measured asserts no cause, so a caller that
    writes the empty-merge marker writes it only on a measured count above
    zero."""
    if not base or not head:
        return None  # no range to read: the count is unknown
    from ..state import gitrun

    try:
        out = gitrun.git(home if home is not None else root,
                         "rev-list", "--count", f"{base}..{head}").strip()
    except gitrun.GitError:
        return None
    return int(out) if out.isdigit() else None


def holds_commits(root, base: str, head: str, *, home=None) -> bool:
    """Whether the story's branch holds any commit of ``<base>..<head>`` —
    ORCH-684's split of row 13: a branch with no commit above its base is
    the story whose criteria the plan's second readiness chore asked for in
    vain, and a branch that holds commits and still merges to nothing keeps
    row 13's second text. A git fault reads as the branch that holds
    commits, the answer the base gave before the split; the empty-merge
    marker is the caller's, written on a measured count alone (C1-2)."""
    count = commit_count(root, base, head, home=home)
    return count is None or count > 0


def nothing_changed_refusal(story: str, head: str) -> dict:
    """Row 13's first text, for a branch that holds no commit above its base
    (ORCH-684, row 68's words): the criteria may already be met at the commit
    the branch stands at, or the story's work was never committed — the
    delivery cannot tell, and says both. The answer carries the key
    ``nothing_changed`` with the commit's full id: :func:`deliver.work`
    writes it beside ``state`` and ``detail`` in the closure's delivery
    record, where the story's checkpoint reads it (never the sentence)."""
    out = refused(
        f"{story} changed nothing: its criteria are met at {head[:12]}, "
        "or its work was never committed"
    )
    out["nothing_changed"] = head
    return out


def record_failure_refusal(new: str, branch: str, cause: str) -> dict:
    """The refusal when the merge landed on the target but its closure record
    failed (S4R-delivery-2): one wording, used by the direct record and by
    the adoption alike."""
    return refused(
        f"the merge landed as {new[:12]} on {branch} but the closure could "
        f"not record it: {cause}; run the story again to finish the delivery"
    )


def target_moved_refusal(target_branch: str, times: int) -> dict:
    """Row 14's first text."""
    return refused(f"{target_branch} moved {times} times during delivery: run the story again")


def story_moved_refusal(branch: str) -> dict:
    """Row 14's second text."""
    return refused(f"{branch} moved twice during delivery")


def lock_refusal(seconds: int) -> dict:
    """Row 15."""
    return refused(
        f"another delivery held .factory/local/deliver.lock for {seconds} s"
    )


# --------------------------------------------------------------- rows 1 and 2 ---


def closure_in_open_cycle(root, story: str):
    """Row 1: a story closure exists in an open cycle. Returns the closure or
    the refusal."""
    from ..state.cycles import closure_find

    closure = closure_find(root, "story", story)
    if closure is None:
        return None, refused(f"story {story} is not admitted: no closure record in an open cycle")
    return closure, None


def story_in_run(root, run: str, story: str):
    """Row 2: the story is in the live run given."""
    from ..state.runs import run_require

    try:
        run_require(root, run, story=story)
    except StoreRefused as exc:
        return refused(f"run {run}: {exc.code}")
    return None


# ------------------------------------------------------------- rows 3 to 12 ---


def admission(root, run: str, story: str):
    """Row 3: the worktree at the recorded path, the branch descended from
    the recorded base. Returns ``(spec, None)`` or ``(None, refusal)``."""
    from ..state.admission import AdmissionError, require_story
    from ..state.worktrees import WorktreeError

    try:
        return require_story(root, run, story), None
    except AdmissionError as exc:
        return None, refused(f"story {story}: {exc.message}")
    except WorktreeError as exc:
        return None, refused(f"story {story}: {exc.message}")


def mode(config) -> dict | None:
    """Row 4: local mode."""
    data = getattr(config, "data", config)
    delivery = data.get("delivery", {}) if isinstance(data, dict) else {}
    mode_now = str((delivery or {}).get("mode", "pr"))
    if mode_now != "local":
        return refused(f'delivery.mode = "{mode_now}" is not built yet: only local delivery is')
    return None


def strategy(config) -> str | dict:
    """Row 5 in local mode: the merge strategy is ``squash`` or ``merge``."""
    data = getattr(config, "data", config)
    delivery = data.get("delivery", {}) if isinstance(data, dict) else {}
    strategy_now = str((delivery or {}).get("merge_strategy", "squash"))
    if strategy_now not in ("squash", "merge"):
        return refused(
            f'delivery.merge_strategy = "{strategy_now}" is not built for local '
            'delivery: use "squash" or "merge"'
        )
    return strategy_now


def pr_strategy(config) -> str | dict:
    """Row 5 in ``pr`` mode, whose statement is its own (P6, plan
    delivery-pr.md 2): the value named, with pr delivery's remedy."""
    data = getattr(config, "data", config)
    delivery = data.get("delivery", {}) if isinstance(data, dict) else {}
    strategy_now = str((delivery or {}).get("merge_strategy", "squash"))
    if strategy_now not in ("squash", "merge"):
        return refused(
            f'delivery.merge_strategy = "{strategy_now}" is not built for pr '
            'delivery: use "squash" or "merge"'
        )
    return strategy_now


def clean_worktree(tree, config) -> list[str]:
    """Row 6: the story worktree is clean, by the gates' one rule."""
    from ..gates.gatelib import dirty_files

    return dirty_files(tree, config)


def red_record(root, story: str, base: str, head: str):
    """Row 7: a passing red or re-freeze record between the base and the
    head, for a kind with a red gate. Returns ``(record, refusal)``."""
    from ..state.gate_evidence import evidence
    from ..state.story_unit import kind_has_red_gate, story_kind

    if not kind_has_red_gate(story_kind(root, story)):
        return {}, None
    record = evidence(root, "red", story)
    if record is None:
        return None, refused(
            f"no passing red or re-freeze record between {base[:12]} and {head[:12]}"
        )
    return record, None


def green_record(root, story: str, head: str):
    """Row 8: green evidence covers the head."""
    from ..state.gate_evidence import evidence

    record = evidence(root, "green", story)
    if record is None:
        return None, refused(f"green evidence does not cover the head {head[:12]}")
    return record, None


# ---------------------------------------------------------------- the match (D3) ---


def review_state(root, story: str, spec: dict, *, home=None) -> dict:
    """The verdict match (D3). Returns one of:

    - ``{"kind": "covered", "sha": <the commit the verdict stands at>,
      "patch_id": ...}`` — the converged verdict covers the head;
    - ``{"kind": "stale", "sha": <the reviewed commit>}`` — a converged
      verdict at an ancestor of the head that is not the head;
    - ``{"kind": "none", "refusal": <the row-9 refusal>}``.

    ``home`` is the directory the ancestry test runs at (D6: ``None`` is
    the project root) — the member's repository at a hub, where the story's
    commits live (WR-hub-deliver-8)."""
    from ..state import verdicts
    from ..state.cycles import closure_find

    head = spec["head"]
    covered = verdicts.covering(root, story, head=head)
    if covered is not None:
        return {"kind": "covered", "sha": str(covered.get("head", "")),
                "patch_id": str(covered.get("patch_id", ""))}
    if verdicts.summary(root, story) is not None:
        last = verdicts.verdict(root, story)
        skipped = verdicts.rebuilt(root, story).get("skipped") or []
    else:
        closure = closure_find(root, "story", story) or spec.get("closure") or {}
        last = closure.get("verdict") or {}
        skipped = []
    if last.get("outcome") != "converged":
        text = f"no converged review verdict for {story}: {last.get('outcome', '')}, {last.get('reason', '')}"
        whys: list[str] = []
        for entry in skipped:
            why = str(entry.get("why", "")) if isinstance(entry, dict) else str(entry)
            if why and why not in whys:
                whys.append(why)
        if whys:
            text += f"; {len(skipped)} results not counted: {', '.join(whys)}"
        return {"kind": "none", "refusal": refused(text)}
    reviewed = str(last.get("head", ""))
    if reviewed and reviewed != head:
        from ..state.worktrees import is_ancestor

        if is_ancestor(home if home is not None else root, reviewed, head):
            return {"kind": "stale", "sha": reviewed}
        # The reviewed commit is not the head and no ancestor of it: the
        # history was rewritten under the verdict.
        return {
            "kind": "none",
            "refusal": refused(f"the reviewed commit {reviewed[:12]} is not in the story's history"),
        }
    # S4R-delivery-14: the second form would be false here — the reviewed
    # commit is the head (a converged verdict that still does not cover it),
    # or the record names no commit at all. Say which.
    if not reviewed:
        return {
            "kind": "none",
            "refusal": refused(
                f"no converged review verdict for {story}: the record names no reviewed commit"
            ),
        }
    return {
        "kind": "none",
        "refusal": refused(
            f"the converged review is at the head {head[:12]} and does not cover it: "
            "run the review again"
        ),
    }


# ------------------------------------------------------------------ row 10 ---


def demo_holds(root, story: str, run: str, head: str):
    """Row 10: ``passed`` of the registered ``demo`` function, for every
    story. Returns ``(record, refusal)``."""
    from ..state import gate_evidence

    registered = gate_evidence.registered_gate("demo")
    if registered is None:
        return None, refused("the demo gate is not registered")
    outcome = registered(root, story, run)
    if outcome.get("passed"):
        return outcome, None
    failures = [str(one) for one in outcome.get("failures") or () if one]
    first = failures[0] if failures else str(outcome.get("error", "") or "the demo gate did not pass")
    return None, refused(f"the demo gate did not pass at {head[:12]}: {first}")


# ------------------------------------------------------------------ row 12 ---


def target_exists(root, target_branch: str, *, home=None):
    """Row 12: the target branch exists. ``home`` is the directory the git
    call runs at (D6: ``None`` is the project root, as today)."""
    from ..state.worktrees import branch_exists

    if not branch_exists(home if home is not None else root, target_branch):
        return target_missing_refusal(target_branch)
    return None


def merge_base_of(root, target_branch: str, head: str, *, home=None) -> str:
    """The merge-base of the target branch and the head, for the story's
    changed-file list; empty when git cannot say. ``home`` is the directory
    the git call runs at (D6: ``None`` is the project root)."""
    from ..state import gitrun

    try:
        return gitrun.git(home if home is not None else root,
                          "merge-base", f"refs/heads/{target_branch}", head).strip()
    except gitrun.GitError:
        return ""


def merge_base_of_commits(root, one: str, other: str, *, home=None) -> str:
    """The merge-base of two commits, by id — no branch is read (D1: in ``pr``
    mode the local target branch is never read); empty when git cannot say.
    ``home`` is the directory the git call runs at (D6: ``None`` is the
    project root)."""
    from ..state import gitrun

    try:
        return gitrun.git(home if home is not None else root,
                          "merge-base", one, other).strip()
    except gitrun.GitError:
        return ""


# ----------------------------------------------------- pull-request mode (3.2) ---

#: The rows of ``pr`` mode, built here and nowhere else (AU-S2-01), in the
#: order of plan delivery-pr.md 3.2.


def delivery_mode(config) -> str:
    """The configured ``delivery.mode`` (row 4's own read): ``pr`` by default."""
    data = getattr(config, "data", config)
    delivery = data.get("delivery", {}) if isinstance(data, dict) else {}
    return str((delivery or {}).get("mode", "pr"))


def configured_strategy(config) -> str:
    """The configured ``delivery.merge_strategy``, read for P6."""
    data = getattr(config, "data", config)
    delivery = data.get("delivery", {}) if isinstance(data, dict) else {}
    return str((delivery or {}).get("merge_strategy", "squash"))


def pr_mode_no_remote_refusal() -> dict:
    """P4a: ``branch_remote`` answers ``none``."""
    return refused(
        'delivery.mode = "pr" needs a remote: add one, '
        'or a person sets delivery.mode = "local"'
    )


def host_unservable_refusal(remote_name: str, shown_address: str) -> dict:
    """P5: the host module cannot serve the remote's address; the address is
    named without credentials (D3, 5.4)."""
    return refused(
        f"the host module serves github.com only: the remote {remote_name} "
        f"points at {shown_address}"
    )


def rebase_strategy_refusal() -> dict:
    """P6."""
    return refused(
        'delivery.merge_strategy = "rebase" delivers commits without the trailer: '
        'use "squash" or "merge"'
    )


def push_not_taken_refusal(branch: str, line: str) -> dict:
    """P13a."""
    return refused(f"the push of {branch} was not taken: {line}")


def push_unknown_refusal(branch: str, line: str) -> dict:
    """P13c."""
    return refused(f"whether the push of {branch} was taken is unknown: {line}")


def rewritten_branch_refusal(branch: str, head: str, pushed: str) -> dict:
    """P13d."""
    return refused(
        f"{branch} at {head[:12]} lacks the pushed head {pushed[:12]}: "
        "put the pushed commits back"
    )


def trailer_refusal(url: str, story: str) -> dict:
    """P14; the remedy runs as a test (``tf::trailer_remedy``)."""
    return refused(
        f'{url} lacks the line "{trailer_line(story)}": add it to the body, '
        "or close the pull request"
    )


def trailer_line(story: str) -> str:
    """The one trailer line a pull request of ``story`` carries (5.4 (2))."""
    from .local import TRAILER

    return f"{TRAILER}: {story}"


def closed_unmerged_refusal(url: str, head: str) -> dict:
    """P15."""
    return refused(f"{url} was closed unmerged at {head[:12]}: reopen it")


def ci_no_check_refusal(url: str, minutes: int) -> dict:
    """P17a."""
    return refused(f"CI on {url} has no check after {minutes} minutes: "
                   'delivery.ci = "required" waits for one')


def ci_pending_refusal(url: str, minutes: int) -> dict:
    """P17b; its remedy runs as a test (``tf::refusals``)."""
    return refused(f"CI on {url} still runs after {minutes} minutes: run the story again")


def mergeable_unknown_refusal(url: str) -> dict:
    """P18."""
    return refused(f"the host has not said whether {url} can merge: run the story again")


def host_merge_refused(url: str, line: str) -> dict:
    """P19a: the host did not merge; its last line is quoted (5.4 (4))."""
    return refused(f"the host did not merge {url}: {line}")


def queued(url: str, head: str) -> dict:
    """P19b: the host accepted the merge and has not made it (T-DELIVERY).
    Nothing waits for a person, so no decision opens; the next delivery asks
    the host again (D6) and adopts the merge."""
    return {
        "ok": True,
        "state": QUEUED,
        "pr": url,
        "reviewed_sha": head,
        "detail": f"the host accepted {url} and has not merged it: run the story again",
    }


def target_unfetched_refusal(url: str, merged: str, target: str, cause) -> dict:
    """P20."""
    detail = str(getattr(cause, "message", "") or cause)
    return refused(
        f"{url} is merged as {merged[:12]} but {target} could not be fetched: "
        f"run the story again ({detail})"
    )


def review_state_pr(root, story: str, spec: dict, *, home=None) -> dict:
    """Row 9 in ``pr`` mode (D8, VSA-01): where :func:`review_state` finds
    nothing and the closure's ``rebased.to`` is the head or its ancestor, the
    verdict about ``rebased.from`` stands for it. ``home`` is the directory
    the ancestry is read at (D6: ``None`` is the project root)."""
    review = review_state(root, story, spec, home=home)
    if review["kind"] != "none":
        return review
    from ..state.cycles import closure_find
    from ..state.verdicts import covering
    from ..state.worktrees import is_ancestor

    closure = closure_find(root, "story", story) or {}
    rebased = (closure.get("delivery") or {}).get("rebased") or {}
    to = str(rebased.get("to", ""))
    frm = str(rebased.get("from", ""))
    head = str(spec["head"])
    if not to or not frm or not (to == head or is_ancestor(
            home if home is not None else root, to, head)):
        return review
    covered = covering(root, story, head=frm)
    if covered is not None:
        return {"kind": "covered", "sha": str(covered.get("head", "")),
                "patch_id": str(covered.get("patch_id", ""))}
    return review


def ci_required(root, config) -> bool:
    """D9 (P3REQ-03, P11): ``delivery.ci`` is ``required``, or a story closure
    of any cycle holds ``delivery.merged_sha`` and its story is a ``chore``
    with ``impl_method: ci``. A delivered story whose file cannot be read
    counts as one. Every cycle counts — closed cycles and ``_standing`` too
    (D9: a story closure of any cycle)."""
    data = getattr(config, "data", config)
    delivery = data.get("delivery", {}) if isinstance(data, dict) else {}
    if str((delivery or {}).get("ci", "required")) == "required":
        return True
    from ..state.artifacts import ArtifactError, load_artifact
    from ..state.cycles import closures_list, cycles_dir
    from ..state.story_unit import story_kind

    directory = cycles_dir(root)
    if not directory.is_dir():
        return False
    for entry in sorted(directory.iterdir()):
        if not entry.is_dir():
            continue
        for closure in closures_list(root, entry.name):
            if closure.get("workflow") != "story":
                continue
            delivered = closure.get("delivery") or {}
            if not delivered.get("merged_sha"):
                continue
            subject = str(closure.get("subject", ""))
            try:
                meta = load_artifact(root, subject).frontmatter
            except ArtifactError:
                return True  # an unreadable story file counts as one (D9)
            if story_kind(root, subject) != "chore":
                continue
            if str(meta.get("impl_method", "") or "") == "ci":
                return True
    return False


# ------------------------------------------- the team's refusals (T-DELIVERY) ---
# The texts of the delivery on a team (messages M-SYNC, M-MODE, M-CLAIM,
# M-LANDED and M-BLOCKED), built here and nowhere else, as every row's text
# is. dl:remedies and br:remedies run each remedy as the refused caller.


def sync_refused(state: str, error: str, remedy: str) -> dict:
    """M-SYNC: the delivery's opening sync did not end ``synced``."""
    return refused(f"the delivery's opening sync ended {state}: {error}. {remedy}".rstrip())


def team_mode_refused(key: str, value: str) -> dict:
    """M-MODE: team use is on and the delivery's mode forbids it (T-SWITCH)."""
    return refused(
        f"team use is on and delivery.{key} is {value}. In your own terminal: "
        f"vsdd config set delivery.{key} <pr, or required>"
    )


def claim_refusal(story: str, holder: dict) -> dict:
    """M-CLAIM: the story's claim names another clone, or the claim does not
    read. ``holder`` is the claim record's ``holder`` mapping, empty when
    there is none."""
    if not holder:
        return refused(f"story {story} is not held by this clone (no clone): vsdd status")
    return refused(
        f"story {story} is not held by this clone ({holder.get('name', '')} "
        f"<{holder.get('email', '')}>, {holder.get('label', '')}): vsdd status"
    )


def merged_not_landed_refusal(url: str, merged: str, target: str, remote_name: str) -> dict:
    """M-LANDED: the host's merge is not on the fetched target branch (D5)."""
    return refused(
        f"{url} is merged as {merged[:12]}, which {target} on {remote_name} "
        "does not hold: run the story again"
    )


def bringin_blocked_refusal(branch: str, cause: str, commits: list, remedy: str) -> dict:
    """M-BLOCKED: the bring-in of what arrived is refused before any write
    (T-BRANCH). ``commits`` is a list of ``(id, author)`` pairs; ``remedy``
    is the cause's remedy line, which the caller runs as the refused caller
    would."""
    named = ", ".join(f"{one[:12]} by {who}" for one, who in commits)
    body = named or "no commit could be named"
    return refused(
        f"{branch}: {cause}: {body}. Nothing was merged or pushed. "
        f"{remedy}, then run the story again"
    )


def bringin_remedy(cause: str, story: str, remote_name: str, branch: str,
                   pushed: str, fetched: str = "") -> str:
    """The remedy of M-BLOCKED's causes (message M-BLOCKED): the one line a
    person runs, by the cause the bring-in named. The lease names the remote
    head the table read (``fetched``, ``R`` — the value T-NEVER has a lease
    name), never the pushed record."""
    tracking = f"refs/remotes/{remote_name}/{branch}"
    if cause in ("diverged", "drop"):
        return f"git -C .worktrees/{story} merge {tracking}"
    if cause == "replaced":
        return (f"a person's git -C .worktrees/{story} push "
                f"--force-with-lease=refs/heads/{branch}:{fetched or pushed} {remote_name} "
                f"HEAD:refs/heads/{branch}")
    if cause == "unmeasured":
        return "git fetch --unshallow"
    return f"the pushing clone's git push {remote_name} {branch}"
