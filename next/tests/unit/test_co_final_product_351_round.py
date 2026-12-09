"""ORCH-1762's round world (the close-out's last round; T-BRANCH in
[[table:team-branch-checks]]).

The measure, played three times through the real launcher on the base
(cea7de86, 2026-12-08), answers: in the world T-BRANCH's ``runs`` cell
names — the holder's branch pushed by the product's own checkpoint
hand-off, another clone's commit on top of it on the remote story branch,
then the holder's survey — the product honours the clause. The hand commit
is recorded in ``delivery.hand_commits`` under its own id and author,
brought into the holder's branch by a fast-forward, and
``delivery.pushed`` takes the head the survey checked; the unit is not
blocked; and in a world where nothing arrived the survey answers again
in the same run, and the hand commits, the pushed head and the worktree
head hold. The two facts the report's play did not
show were measured: the remote held the holder's own branch before the
other clone's commit, and the holder stood at ``ready`` with its claim
held (the proof's own order: A at green, its branch pushed).

No product line moved for this finding (ruling (2)): this file pins that
world green on the base, and the round's table of breaks
(``co_final_product_351_breaks.json``) holds the one row that turns it
red.
"""

from __future__ import annotations

import json
import subprocess

from tests.unit import story_ready
from tests.unit._fresh_repo import F
from tests.unit._repo import set_keys
from vsdd.state import claims
from vsdd.state.clone import clone_new, default_label
from vsdd.state.cycles import closure_find

STORY = "S-9.01"
CYCLE = "c-1"
HOLDER = ("A Holder", "holder@example.test")
MATE = ("C Teammate", "teammate@example.test")


def _git(root, *args):
    done = subprocess.run(["git", *args], cwd=str(root), capture_output=True,
                          text=True)
    assert done.returncode == 0, f"git {args} in {root}: {done.stderr}"
    return done.stdout.strip()


def _commit_as(root, who, *words):
    name, mail = who
    return _git(root, "-c", f"user.name={name}", "-c", f"user.email={mail}",
                *words)


def _run(root, *args):
    """One real run of ``vsdd``, through the dispatcher, as a caller the
    wall table grants the survey."""
    # The dispatcher runs in this process where the product's process is one
    # command (D6): every command of a person starts the take's budget anew,
    # so each run here does too, and no budget an earlier command of this
    # same test spent reaches the next command's take (ORCH-1886).
    claims._budget_until = 0.0
    key = story_ready.write_caller(root)
    code, out, err = story_ready.run_vsdd(
        root, *args, environ={"HOME": str(root.parent), "VSDD_CALLER": key})
    return code, (json.loads(out) if out.strip() else {}), err


def _world(tmp_path):
    """The story-ready project, a bare repository as the remote ``up``,
    team use on and the clone record written (the triple the landed
    survey tests build)."""
    root = story_ready.make_project(tmp_path / "origin")
    bare = tmp_path / "remote.git"
    _git(root, "init", "--bare", "-q", str(bare))
    _git(root, "remote", "add", "up", str(bare))
    _git(root, "push", "-q", "up", "develop")
    _git(root, "push", "-q", "up", F)
    _git(root, "fetch", "-q", "up")
    _git(root, "branch", "--set-upstream-to", "up/develop", "develop")
    set_keys(root, "team", enabled=True)
    set_keys(root, "delivery", mode="pr", ci="required")
    clone_new(root, how="switched", label=default_label(),
              remote_head=_git(root, "rev-parse", F))
    return root, bare


def _delivery_of(root):
    closure = closure_find(root, "story", STORY) or {}
    return closure.get("delivery") or {}


def test_orch_1762_the_holder_survey_bring_in(tmp_path):
    """In the ``runs`` cell's world the survey records the hand commit and
    brings it in; where nothing arrives it answers again in the same run,
    and the hand commits, the pushed head and the branch head hold."""
    root, bare = _world(tmp_path)
    tree = root / ".worktrees" / STORY

    # The holder takes the story: the survey admits it and takes the claim.
    code, data, err = _run(root, "survey", "story", "--subject", STORY,
                           "--json")
    assert code == 0, err
    run_id = data["run_id"]

    # The story's own work, on the story branch; the checkpoint's hand-off
    # row pushes the branch and records the pushed head.
    (tree / "src").mkdir(exist_ok=True)
    (tree / "src" / "measure.py").write_text("value = 1\n", encoding="utf-8")
    _git(tree, "add", "-A")
    _commit_as(tree, HOLDER, "commit", "-qm", "the story's own work")
    holder_head = _git(tree, "rev-parse", "HEAD")
    code, data, err = _run(root, "checkpoint", "story", "--run", run_id,
                           "--json")
    assert code == 0, err

    # The two facts the report's play did not show: the remote holds the
    # holder's own branch, and the holder's claim is held here. (The
    # round's plays read the holder at ``ready``; what this test asserts
    # is the pushed head, the remote's head and the claim.)
    pushed = _delivery_of(root).get("pushed", "")
    assert pushed == holder_head
    assert _git(bare, "rev-parse", f"refs/heads/story/{STORY}") == pushed
    assert claims.state_of(root, CYCLE, STORY) == "here"

    # C, another clone: one hand commit on top of the holder's pushed head.
    cpath = tmp_path / "c"
    _git(tmp_path, "clone", "-q", "-o", "origin", str(bare), str(cpath))
    _git(cpath, "checkout", "-q", "-B", f"story/{STORY}",
         f"origin/story/{STORY}")
    _commit_as(cpath, MATE, "commit", "--allow-empty", "-qm",
               "a hand commit from clone C")
    c_commit = _git(cpath, "rev-parse", "HEAD")
    _git(cpath, "push", "-q", "origin", f"story/{STORY}")

    # A syncs (the plays read ``synced``; the answer is not asserted
    # here); the holder surveys again, under a second run.
    _run(root, "sync", "--json")
    code, data, err = _run(root, "survey", "story", "--subject", STORY,
                           "--json")
    assert code == 0, err
    run2 = data["run_id"]

    # The clause: recorded under its own id, brought in, pushed recorded,
    # the unit not blocked.
    delivery = _delivery_of(root)
    hand = list(delivery.get("hand_commits") or [])
    assert [one["commit"] for one in hand] == [c_commit]
    assert hand[0]["author"] == f"{MATE[0]} <{MATE[1]}>"
    assert _git(tree, "rev-parse", "HEAD") == c_commit
    assert delivery.get("pushed", "") == c_commit
    unit = (data.get("units") or [{}])[0]
    assert not (unit.get("blocked") or {}).get("open"), unit

    # Nothing arrived after that: the survey answers again, in the same
    # run, and T-BRANCH's row runs to find nothing new to bring in — the
    # hand commits, the pushed head and the branch head hold.
    code, data, err = _run(root, "survey", "story", "--subject", STORY,
                           "--json")
    assert code == 0, err
    assert data["run_id"] == run2
    unit = (data.get("units") or [{}])[0]
    assert not (unit.get("blocked") or {}).get("open"), unit
    after = _delivery_of(root)
    assert [one["commit"] for one in after.get("hand_commits") or []] \
        == [c_commit]
    assert after.get("pushed", "") == c_commit
    assert _git(tree, "rev-parse", "HEAD") == c_commit


def test_each_command_takes_from_a_budget_not_yet_begun(tmp_path, monkeypatch):
    """Every ``_run`` is one of a person's commands: the take's budget starts
    anew before each command (D6, ORCH-1886), so a budget an earlier command
    of the same test has spent does not reach the next command's take. The
    round's table row ``orch-1886-run-starts-each-command-budget-anew``
    holds the ``_run`` line."""
    import time

    root, _bare = _world(tmp_path)
    code, data, err = _run(root, "survey", "story", "--subject", STORY,
                           "--json")
    assert code == 0, err
    # the deadline spent, as an earlier command's would stand had it run
    # more than the take budget of 30 s before this command
    monkeypatch.setattr(claims, "_budget_until", time.monotonic() - 1.0)
    code, data, err = _run(root, "survey", "story", "--subject", STORY,
                           "--json")
    assert code == 0, err
    unit = (data.get("units") or [{}])[0]
    assert not (unit.get("blocked") or {}).get("open"), unit
