"""Measuring a gate again through the gate registry (plan survey-2.md 3.4,
decision D2; finding P3REQ-06).

The survey calls :func:`settle` after it admitted the story: every needed
rung whose evidence is missing and whose stage entry says ``done`` at the
worktree's head is measured through ``gate_evidence.registered_gate`` — the
gate's own function, which attaches to the gate command's own job and waits
at most the seconds the survey has left of its ``--wait``. ``state ==
"pending"`` is the gates' own pending object: the run and the lock stand and
the clerk runs the command again. ``review`` is computed, never measured.

Red is the one exception to re-measuring: a gate can be measured only where
the tests fail, and the registered function measures the head. When the
closure says the tests were red at an earlier commit still on the branch and
the record is gone, the survey stops with ``unrestorable`` (decision D3) —
falling back to ``ready`` would send a test-writer into finished code.
"""

from __future__ import annotations

import time

from .store import root_of

__all__: list[str] = []  # the facade lists only state-api names

_STATES = ("ok", "pending", "failed", "unrestorable")


def settle(root, *, cycle: str, story: str, run: str, wait: int, retry: str = "") -> dict:
    """Measure what can be measured again; ``{state, gate, error}`` with
    ``state`` one of :data:`_STATES`. Raises only what the stores raise.
    ``wait`` is the whole seconds the caller has left; every call is given
    what remains of it, 0 at least (plan survey-2.md 3.4, gates.md 3.4)."""
    from . import story_unit
    from .cycles import closure_read

    root = root_of(root)
    closure = closure_read(root, cycle, "story", story) or {}
    delivery = closure.get("delivery") or {}
    if delivery.get("merged_sha"):
        return _answer("ok")
    stages = closure.get("stages") or {}
    if not stages:
        return _answer("ok")

    story_tree = _tree_of(root, story)
    # The ladder owns "needed" and "holds" (the one needed-rule, ORDER.md
    # rule 1); its rungs walk the STAGES order, review included, which this
    # loop skips: review is computed, never measured (D1).
    rungs = story_unit.ladder(root, cycle, story)
    unreachable = _unrestorable_red(root, stages, story_tree, story, rungs,
                                    run=run, wait=wait, retry=retry)
    if unreachable is not None:
        return unreachable

    left = int(wait)
    for rung in rungs:
        gate = rung["gate"]
        if gate is None or gate == "review":
            continue
        if not rung["needed"] or rung["holds"]:  # holds: the evidence covers
            continue
        entry = stages.get(rung["stage"])
        if not isinstance(entry, dict) or entry.get("state", "") != "done":
            return _answer("ok")
        if str(entry.get("sha", "") or "") != _head(story_tree):
            return _answer("ok")
        from .gate_evidence import registered_gate

        fn = registered_gate(gate)  # through the module: a test can replace it
        if fn is None:  # the stage goes back to an agent, not to an error
            return _answer("ok")
        spent = time.monotonic()
        result = fn(root, story, run, wait=max(left, 0), retry=retry)
        left = max(int(left - (time.monotonic() - spent)), 0)
        state = str(result.get("state", "") or "")
        if state == "pending":
            return _answer("pending", gate)
        if not result.get("ok"):
            return _answer("failed", gate, str(result.get("error", "") or "the gate failed"))
        if not result.get("passed"):
            break  # the stage goes back to an agent; the position says what is left
    return _answer("ok")


def _answer(state: str, gate: str = "", error: str = "") -> dict:
    return {"state": state if state in _STATES else "ok", "gate": gate, "error": error}


def _tree_of(root, story: str):
    """The story's worktree, or ``None`` without one."""
    from . import worktrees

    try:
        tree = worktrees.story_path(root, story)
    except worktrees.WorktreeError:
        return None
    return tree if (tree / ".git").exists() else None


def _head(story_tree) -> str:
    from .store import git as run_git

    if story_tree is None:
        return ""
    try:
        return run_git(story_tree, "rev-parse", "HEAD")
    except Exception:
        return ""


def _unrestorable_red(root, stages: dict, story_tree, story: str, rungs: list[dict], *,
                      run: str = "", wait: int = 0, retry: str = ""):
    """D3's rule, with the widening's measure (S4B-survey-2-1 part 2): red is
    needed, its evidence is gone, and the closure says the tests were done at
    an earlier commit still on the branch. That commit is the one red can be
    measured at, so the red gate is called with ``at=`` that commit; a pass
    restores the evidence and the ladder goes on, a pending answer is path D,
    and red that does not pass there is ``unrestorable`` naming the commit —
    falling back to ``ready`` would send a test-writer into finished code.
    No red gate registered (``fn is None``): this rule does not apply, and
    the ladder's ordinary answer stands (the stage is measured again at the
    head, WR-survey-upkeep-15)."""
    red = next((rung for rung in rungs if rung["gate"] == "red"), None)
    if red is None or not red["needed"] or red["holds"]:
        return None
    entry = stages.get(red["stage"])
    if not isinstance(entry, dict) or entry.get("state", "") != "done":
        return None
    sha = str(entry.get("sha", "") or "")
    head = _head(story_tree)
    if not sha or not head or sha == head:
        return None
    from . import worktrees

    if not worktrees.is_ancestor(root, sha, head):
        return None  # rewritten history: the stage simply runs again
    from .gate_evidence import registered_gate

    fn = registered_gate("red")  # through the module: a test can replace it
    if fn is None:
        return None
    result = fn(root, story, run, wait=max(int(wait), 0), retry=retry, at=sha)
    if str(result.get("state", "") or "") == "pending":
        return _answer("pending", "red")
    if not result.get("ok") or result.get("passed") is False:
        why = str(result.get("error", "") or "") or (
            "the tests do not fail there as the closure says they did"
        )
        return _answer(
            "unrestorable",
            "red",
            f"red evidence for {story} at {sha[:12]} is missing, and red does "
            f"not pass there either: {why}",
        )
    return None
