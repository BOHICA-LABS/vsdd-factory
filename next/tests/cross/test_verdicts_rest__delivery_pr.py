"""P9, verdicts-rest to delivery-pr (wave-2/ORDER.md 6.1, RG section 2 P9):
``evidence(project, "red", story)`` finds the record by its patch id along
``git rev-list --first-parent base..head`` once ``record_base(N)`` is written,
so a kept rebase needs no second review and no second red run. Runs when both
units are on a stack."""

from __future__ import annotations

import inspect
import subprocess

import pytest

from tests.doubles.gh import control
from tests.unit import delivery_fixtures as fx
from tests.unit import delivery_pr_fixtures as fp
from tests.unit import _repo

pytest.importorskip(
    "vsdd.state.remotes",
    reason="P10, team-core: the delivery reads the remote of the target branch "
           "through vsdd.state.remotes (STACK-delivery-pr-1)",
)


def _red_lookup_reads_patch_ids() -> bool:
    """Whether the tree's red lookup matches a record by its patch id —
    promise P9, verdicts-rest's D5. On a tree without verdicts-rest the red
    branch of ``evidence`` matches shas alone. The slice ends where the red
    branch ends (at the next gate's ``if``): the green and demo branches read
    ``patch_id`` on every tree, and an unbounded slice would mistake them
    for the promise (STACK-delivery-pr-1)."""
    from vsdd.state import gate_evidence

    try:
        source = inspect.getsource(gate_evidence.evidence)
        start = source.index('if gate == "red"')
        end = source.find("if gate in (", start)
        red_branch = source[start:end if end > -1 else len(source)]
    except (OSError, TypeError, ValueError):
        return True  # the probe cannot tell; the test speaks for itself
    return "patch_id" in red_branch


if not _red_lookup_reads_patch_ids():
    pytest.skip("runs when the units it crosses are stacked: verdicts-rest (P9), "
                "the red lookup by patch id, is not on this tree",
                allow_module_level=True)

STORY = fp.STORY


def _person_commit_on_target(world, rel: str = "src/module.py") -> str:
    fx.commit_on_target(world.root, rel, "\ntarget change\n", "target side")
    subprocess.run(["git", "push", "-q", "up", "develop"], cwd=world.root, check=True,
                   capture_output=True)
    return subprocess.run(["git", "rev-parse", "refs/remotes/up/develop"],
                          cwd=world.root, capture_output=True,
                          text=True).stdout.strip()


def test_clean_rebase_merged_with_no_second_review(tmp_path, monkeypatch):
    """A clean rebase is merged with no second review and no red run: the red
    lookup is the real one, by patch id (P9). The target's commit touches
    another file, so the replay is clean; the host's ``conflicting`` is
    pinned, as ``tu::clean_rebase`` does."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.stamp_red_patch(world.root, world.story)  # the record carries its patch id (D5)
    _repo.set_keys(world.root, "delivery", mode="pr")
    verdict_before = fx.closure_of(world.root, world.story).get("verdict")
    reds_before = sorted(p.name for p in
                         (world.root / ".factory" / "local" / "evidence"
                          / world.story).glob("red.*"))
    _person_commit_on_target(world, rel="docs/target-note.md")
    # N, the fetched target the rebase replays onto, before the delivery: the
    # merge on the remote moves develop past it
    fetched = subprocess.run(["git", "rev-parse", "refs/remotes/up/develop"],
                             cwd=world.root, capture_output=True,
                             text=True).stdout.strip()
    control.set_checks(world.state_dir, {"1": [fp.one_check("pass")]})
    control.pin_next(world.state_dir, "conflicting")
    # the promise's moment: once record_base(N) stands and the head is the
    # rebased one, the real lookup finds the red record by its patch id —
    # probed at ``based``, inside the run (the merged delivery removes the
    # story worktree, which the lookup reads by)
    from vsdd.state.gate_evidence import evidence

    seen = {"found": None}

    def probe(name):
        if name == "based":
            seen["found"] = evidence(world.root, "red", world.story)

    from vsdd.delivery import local

    monkeypatch.setattr(local, "_point", probe)

    out = fp.work(world.root, run=world.run)
    assert out["state"] == "merged", out["error"]

    from vsdd.state.cycles import closure_find

    delivery = (closure_find(world.root, "story", world.story) or {}).get("delivery") or {}
    assert delivery["base"] == fetched, "record_base(N) is written"
    assert delivery["rebased"]["onto"] == fetched
    assert delivery["rebased"]["from"] == world.head
    # no record is written again: the verdict and the red record stand
    assert fx.closure_of(world.root, world.story).get("verdict") == verdict_before
    reds_after = sorted(p.name for p in
                        (world.root / ".factory" / "local" / "evidence"
                         / world.story).glob("red.*"))
    assert reds_after == reds_before
    # the real lookup found the red record at the rebased head, by patch id
    assert seen["found"] is not None, seen
