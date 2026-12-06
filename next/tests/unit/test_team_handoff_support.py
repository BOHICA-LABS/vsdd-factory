"""Shared builders of the team-handoff unit's tests (plan widen/wave-5/
team-handoff.md 2). On ``_team_sync``'s ``pair``: clone A is the origin,
clone B joins by the real ``vsdd init``; the story S-9.01 is admitted to
A with a worktree, a red record and the story's claim, and the pair's bare
repository carries both clones' pushes. No test here reaches a network
host; ``_mounted`` joins B the way ``_team_claims`` does.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from tests.unit._team_claims import catch_up
from tests.unit._team_sync import hook, pair  # noqa: F401 — re-exported
from tests.unit.test_team_claims_take import _mounted

STORY = "S-9.01"
CYCLE = "c-1"
BRANCH = f"story/{STORY}"


def git(root: Path, *args: str, check: bool = True) -> str:
    done = subprocess.run(["git", "-C", str(root), *args], check=check,
                          capture_output=True, text=True)
    return done.stdout.strip()


@pytest.fixture()
def team_pair(tmp_path, monkeypatch):
    """The switched pair: A holds the story admitted, its worktree one
    commit past the base, a passing red record and the story's claim; B is
    joined and synced. The take budget is fresh for every test (ORCH-159)."""
    from vsdd.state import claims, cycles, gate_evidence, runs
    from vsdd.state.worktrees import create_story

    monkeypatch.setattr(claims, "_budget_until", 0.0)
    ns = pair(tmp_path)
    _mounted(ns.clone)
    root = ns.origin
    from vsdd.state.sync import sync as run_sync

    # A switches on its first contact (the claim reason's sync); the team
    # line is a committed change of the state branch on both sides, so no
    # fast-forward of a later sync stands over an uncommitted file.
    switched = run_sync(root, "claim")
    assert switched["ok"] is True, switched["error"]
    _commit_state_file(root)
    catch_up(ns.clone)
    assert run_sync(root, "claim")["state"] == "synced"
    catch_up(ns.clone)

    base = git(root, "rev-parse", "develop")
    tree = create_story(root, STORY, BRANCH, base)
    ns.tree = tree
    ns.base = base
    # one commit beyond the base: the story is begun
    (tree / "work.txt").write_text("handoff work\n", encoding="utf-8")
    git(tree, "add", "-A")
    git(tree, "-c", "user.name=A", "-c", "user.email=a@example.invalid",
        "commit", "-qm", "work")
    ns.head = git(tree, "rev-parse", "HEAD")

    def closure_mutate(record: dict) -> None:
        delivery = record.setdefault("delivery", {})
        delivery["base"] = base
        delivery["head"] = ns.head

    cycles.closure_update(root, CYCLE, "story", STORY, closure_mutate)
    # the cycle record itself: the readers that walk the open cycles (the
    # evidence lookup's base among them) read it
    from vsdd.state.store import write_record

    cycle_path = root / ".factory" / "cycles" / CYCLE / "cycle.json"
    cycle_path.parent.mkdir(parents=True, exist_ok=True)
    write_record(cycle_path, {
        "schema": 1, "id": CYCLE, "kind": "product", "title": "Pair cycle",
        "route": "standard", "opened": "2026-12-01T00:00:00Z",
        "baseline": base, "request": "fixture",
    }, cap=4000, schema="cycle-record")
    # the cycle record travels the way an opening publishes it (the pair
    # writes it by hand, so its push is the fixture's): the mount's head,
    # pushed — the readers that walk the open cycles on B read it
    from vsdd.state.commits import flush as _flush, push as _push

    flushed = _flush(root, "the cycle record")
    assert flushed["ok"], flushed
    assert _push(root)["ok"] is True
    ns.red = gate_evidence.evidence_write(root, {
        "gate": "red", "subject": STORY, "sha": ns.head, "passed": True,
        "frozen": [{"file": "work.txt", "sha": "a" * 64}],
        "tests": ["tests/test_one.py::test_one"],
        "criteria": {"AC-1": ["tests/test_one.py::test_one"]},
    })
    ns.run_id = runs.run_open(root, workflow="story", cycle=CYCLE, session="sess",
                              subject=STORY, stories=[STORY])["id"]
    # the claim as a person's: an empty run (the tests re-take with a live
    # run where the live-run refusal is the case at hand)
    taken = claims.take(root, [(f"story.{STORY}", CYCLE)], run="",
                        workflow="story", subject=STORY)
    assert taken["ok"] is True, taken["error"]
    return ns


def _commit_state_file(root) -> None:
    """The team line of ``factory.toml`` committed on the state branch."""
    git(root / ".factory", "add", "factory.toml")
    git(root / ".factory", "-c", "user.name=A", "-c", "user.email=a@example.invalid",
        "commit", "-qm", "team on")


def copy_path(root, cycle: str = CYCLE) -> Path:
    from vsdd.state.handoff import red_copy_path

    return red_copy_path(root, cycle, STORY)


def bare_head(ns, branch: str) -> str:
    """The bare repository's head of ``branch``, as the remote holds it."""
    return git(ns.bare, "rev-parse", "--verify", "--quiet",
               f"refs/heads/{branch}", check=False)


def scaffold(ns, workflow: str = "story") -> dict:
    """The checkpoint output scaffold, as run_checkpoint builds it."""
    from vsdd.state.surveys import FRAMES

    frame = FRAMES[workflow]
    from vsdd.state.surveys import Ctx

    ctx = Ctx(root=ns.origin, frame=frame, cycle=CYCLE, subject=STORY,
              run_id=ns.run_id)
    ctx.output = {
        "ok": False, "error": "", "status": "", "progress": False,
        "decisions": [], "next": {"kind": "", "command": "", "args": {}},
        "sync": None, "not_pushed": [], "uncommitted": [],
    }
    return ctx


def clone_story_worktree(ns, *, at: str | None = None):
    """Clone B takes the story's branch as the next holder: the branch at
    the pushed head (T-BRANCH is ``team-delivery``'s; the test sets it).
    B fetches the branch first: the branch point must be an object of its
    own repository."""
    from vsdd.state.worktrees import create_story

    head = at or bare_head(ns, BRANCH)
    assert head, "the remote holds no story branch"
    git(ns.clone, "fetch", "upstream", BRANCH)
    return create_story(ns.clone, STORY, BRANCH, head)
