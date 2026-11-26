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

import re

from ..state.store import StoreRefused

REFUSED = "refused"
CHECKOUT_DIRTY = "checkout_dirty"
REVIEW_STALE = "review_stale"
CONFLICT = "conflict"
MERGED = "merged"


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


def needs_person_refusal(story: str, kind: str, what: str) -> dict:
    """Row 11."""
    return refused(
        f"{story} needs a person's merge decision ({kind}: {what}); "
        "governed delivery is not built yet",
        needs_person=kind,
    )


def target_missing_refusal(target_branch: str) -> dict:
    """Row 12 (the one text; both the pre-lock check and the under-lock
    re-read answer it)."""
    return refused(f"target branch {target_branch} does not exist")


def no_changes_refusal(story: str, target_branch: str) -> dict:
    """Row 13's second text: the merge left nothing to commit and no commit
    of ``<base>..<target>`` carries the story's trailer (D5)."""
    return refused(f"{story} has no changes against {target_branch}")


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
    """Row 5: the merge strategy is ``squash`` or ``merge``."""
    data = getattr(config, "data", config)
    delivery = data.get("delivery", {}) if isinstance(data, dict) else {}
    strategy_now = str((delivery or {}).get("merge_strategy", "squash"))
    if strategy_now not in ("squash", "merge"):
        return refused(
            f'delivery.merge_strategy = "{strategy_now}" is not built for local '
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


def review_state(root, story: str, spec: dict) -> dict:
    """The verdict match (D3). Returns one of:

    - ``{"kind": "covered", "sha": <the commit the verdict stands at>,
      "patch_id": ...}`` — the converged verdict covers the head;
    - ``{"kind": "stale", "sha": <the reviewed commit>}`` — a converged
      verdict at an ancestor of the head that is not the head;
    - ``{"kind": "none", "refusal": <the row-9 refusal>}``.
    """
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

        if is_ancestor(root, reviewed, head):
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


# ------------------------------------------------------------------ row 11 ---


def needs_person(config, files) -> tuple[str, str]:
    """What would wait for a person is refused until G4b (D9). Returns
    ``("", "")`` or ``(kind, what)`` for ``configured``, ``protected_path``
    and ``dependency``. A story that touches a manifest or the protected
    paths is over-approximated until governed delivery is built."""
    data = getattr(config, "data", config)
    delivery = data.get("delivery", {}) if isinstance(data, dict) else {}
    if str((delivery or {}).get("merge", "auto")) == "human":
        return "configured", 'delivery.merge = "human"'
    paths = data.get("paths", {}) if isinstance(data, dict) else {}
    protected = list(delivery.get("protected_paths") or [])
    manifests = list(paths.get("manifests") or [])
    touched = list(files or [])
    hit = _first_match(protected, touched)
    if hit:
        return "protected_path", hit
    if str((delivery or {}).get("dependency_changes", "human")) == "human":
        hit = _first_match(manifests, touched)
        if hit:
            return "dependency", hit
    return "", ""


def _first_match(globs, files) -> str:
    from ..globs import glob_regex

    for name in files:
        for pattern in globs:
            try:
                if glob_regex(str(pattern)).match(name):
                    return name
            except re.error:  # pragma: no cover - the loader validates globs
                continue
    return ""


# ------------------------------------------------------------------ row 12 ---


def target_exists(root, target_branch: str):
    """Row 12: the target branch exists."""
    from ..state.worktrees import branch_exists

    if not branch_exists(root, target_branch):
        return target_missing_refusal(target_branch)
    return None


def merge_base_of(root, target_branch: str, head: str) -> str:
    """The merge-base of the target branch and the head, for the story's
    changed-file list; empty when git cannot say."""
    from ..state import gitrun

    try:
        return gitrun.git(root, "merge-base", f"refs/heads/{target_branch}", head).strip()
    except gitrun.GitError:
        return ""
