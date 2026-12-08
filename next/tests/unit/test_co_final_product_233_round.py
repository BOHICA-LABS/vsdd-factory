"""The close-out round co-final-product-233: a story's delivery after a kill
at ``moved`` with its intent lost. At a hub member the resumption reads the
trailer where the member's commits were listed (ORCH-1279, world
``h_kill_moved_lost_intent`` of the kept r3 report's ``myworlds.py``); the
base's refusal of a gone worktree names its remedy, and the remedy -- the
story survey admits the story again -- records the merge that stands, or
refuses where the branch moved and keeps the later commit (the report's
worlds ``b_remedy_admit_again`` and ``b_remedy_branch_moved``). The route
built for ORCH-1280 went out again by the pass co-final-product-233-r2.

Measured on the unit's base c64fe477 on 2026-12-07: at a hub member the
resumption answered ``refused`` ("S-5.01 has no changes against main");
with the story worktree gone it answered ``refused`` ("story S-9.01:
.worktrees/S-9.01 is gone; admit the story again to recreate it"), and the
remedy's delivery answered ``merged`` with the standing commit.
"""

from __future__ import annotations

import json
import shlex
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.tool_path import SYSTEM, interpreter_env, with_uv
from tests.unit import delivery_fixtures as fx
from tests.unit import story_ready

STORY = fx.STORY
HUB_STORY = "S-5.01"  # the hub builders' own story (tests/unit/test_hub_deliver_story.py)
LAUNCH = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "py" / "launch.sh"


def _kill(monkeypatch, at: str) -> None:
    """The next ``_point(<at>)`` raises once; the recovery call goes through."""
    from vsdd.delivery import local

    state = {"fired": False}

    def raise_at(name):
        if name == at and not state["fired"]:
            state["fired"] = True
            raise RuntimeError(f"killed at {name}")

    monkeypatch.setattr(local, "_point", raise_at)


def _descope(root, cycle: str, story: str) -> None:
    """The three fields of a descope, as the play's ``mark3`` wrote them."""
    from vsdd.state.cycles import closure_update

    def mutate(record: dict) -> None:
        record["state"] = "closed"
        record["closed"] = "2026-12-07T12:00:00Z"
        record["descoped"] = f"blocked.{story}@{cycle}"

    closure_update(root, cycle, "story", story, mutate)


def _merged_events(root) -> list[dict]:
    """The project's ``pr.merged`` events, oldest first — read as
    tests/unit/test_delivery_local.py's reader reads them."""
    directory = Path(root) / ".factory" / "local" / "events"
    found: list[dict] = []
    if not directory.is_dir():
        return found
    for day in sorted(directory.glob("*.jsonl")):
        for line in day.read_text(encoding="utf-8").splitlines():
            if line.strip():
                event = json.loads(line)
                if event.get("type") == "pr.merged":
                    found.append(event)
    return found


def _porcelain(root) -> str:
    """The state tree's uncommitted paths, tracked and untracked."""
    return subprocess.run(
        ["git", "-C", str(Path(root) / ".factory"), "status", "--porcelain", "-uall"],
        capture_output=True, text=True, check=True).stdout


def _launch(root, home, args: list[str]):
    """One call of the real launcher, its PATH holding the uv link alone and
    refusing stand-ins of claude (no session of any kind is started). The
    child is handed where uv keeps its interpreters (``interpreter_env()``):
    its working folder is the scratch project, with no environment above it,
    and its ``HOME`` is a scratch one, so on a machine whose search path
    holds no Python 3.11 or newer that entry alone gives the launcher's uv
    its interpreter (ORCH-1627: the hosted macOS leg of run 48047563029 read
    'No interpreter found for Python >=3.11' in both launcher tests below).
    On the Linux worker /usr/bin/python3, a 3.12, served the child before
    this entry; with it, uv prefers the session's managed interpreter."""
    bindir = home / "launch-bin"
    bindir.mkdir(exist_ok=True)
    for name in ("claude", "claude-code"):
        standin = bindir / name
        standin.write_text('#!/bin/sh\necho "standin: a play never starts the real claude"\nexit 1\n')
        standin.chmod(0o755)
    return subprocess.run(
        ["sh", str(LAUNCH), "cli", "-C", str(root), *args],
        cwd=str(root), capture_output=True, text=True,
        env={"HOME": str(home), "PATH": f"{bindir}:{with_uv(SYSTEM)}",
             "VSDD_CALLER": story_ready.write_caller(root), **interpreter_env()},
    )


def test_the_launchers_uv_looks_for_interpreters_where_the_session_does(
        tmp_path, tmp_path_factory, monkeypatch, request):
    """ORCH-1627, held on every machine and every Python: in each launcher
    test's own world the uv the real launcher starts in ``_launch``'s child
    keeps its interpreters where the session's own uv does -- not under the
    child's scratch ``HOME``, where none stands. Each launcher test of this
    file is played whole: its own body, in a temp folder of its own named
    as pytest names that test's, under patches of its own and under that
    test's name as the running test, so every state it builds stands at its
    two calls of the launcher (the kill at ``moved``, the intent lost, the
    worktree gone, the later commit, the remedy's second run). One thing is
    added to its world: a stand-in named uv, first on the child's PATH,
    that puts the question ``python dir`` to the real uv under the
    environment the launcher handed it, appends the answer outside the
    world, and then runs the real uv with the launcher's words. Both
    answers of each test are compared.

    What is left, and only this: a form keyed to this test itself (the
    stand-in it wrote, its frame on the stack) is green in both orders of
    the file's tests; a form keyed to their order in the process (the count
    of the helper's calls, the number at a temp folder's end) is green in
    one order and red in the other. There the hosted macOS leg alone is
    the measure."""
    real = shutil.which("uv")
    if real is None:
        pytest.skip("uv is not on the PATH: the launcher's tests do not run here")
    uv = shlex.quote(str(Path(real).resolve()))
    here = subprocess.run(["uv", "python", "dir"], capture_output=True, text=True, timeout=60)
    assert here.returncode == 0, here.stderr
    answers = {}
    for body in (test_the_gone_worktree_refusal_and_its_remedy_records_the_standing_merge,
                 test_after_the_remedy_a_moved_branch_refuses_and_keeps_its_commit):
        world = tmp_path_factory.mktemp(body.__name__[:30], numbered=True)
        answer = tmp_path / f"{body.__name__}.txt"
        answer.write_text("", encoding="utf-8")
        bindir = world / "launch-bin"
        bindir.mkdir()
        standin = bindir / "uv"
        standin.write_text(f'#!/bin/sh\n{uv} python dir >> {shlex.quote(str(answer))}\nexec {uv} "$@"\n')
        standin.chmod(0o755)
        with monkeypatch.context() as patch:
            patch.setenv("PYTEST_CURRENT_TEST",
                         f"{request.node.nodeid.rsplit('::', 1)[0]}::{body.__name__} (call)")
            body(world, patch)
        answers[body.__name__] = answer.read_text(encoding="utf-8").splitlines()
    assert answers == {name: [here.stdout.strip()] * 2 for name in answers}


def test_hub_member_lost_intent_adopts_the_standing_merge_by_its_trailer(tmp_path, monkeypatch):
    """ORCH-1279: at a hub member, D5's second route reads the trailer where
    the commits were listed -- the member's repository, not the hub's root.

    A member's story killed at ``moved`` (the merge commit stands on the
    member's target, the closure holds no ``merged_sha``) with the intent
    dropped: the next delivery answers ``merged`` with the moved commit and
    the member's target gains no second commit. Without the ``home`` argument
    the base answered refused "S-5.01 has no changes against main" and
    recorded that refusal (measured on c64fe477, 2026-12-07)."""
    from tests.unit import test_hub_deliver_story as th
    from tests.unit.hub_run_project import release_hub
    from vsdd.delivery import deliver, local
    from vsdd.state.hub import site

    hub, cycle = release_hub(tmp_path)
    spec, run_id = th._admitted(hub, tmp_path)
    th._evidenced(hub, spec)
    th._work_ns(monkeypatch, hub)
    member = site(hub, "api")
    target_branch = spec["target"]

    old = subprocess.run(
        ["git", "-C", str(member.git), "rev-parse", f"refs/heads/{target_branch}"],
        capture_output=True, text=True, check=True).stdout.strip()
    _kill(monkeypatch, "moved")
    with pytest.raises(RuntimeError):
        deliver.work(fx.job_context(hub, HUB_STORY, run_id))
    moved = subprocess.run(
        ["git", "-C", str(member.git), "rev-parse", f"refs/heads/{target_branch}"],
        capture_output=True, text=True, check=True).stdout.strip()
    assert moved != old  # the branch moved; the record did not happen

    local.drop_intent(hub, HUB_STORY)
    _descope(hub, spec["cycle"], HUB_STORY)

    out = deliver.work(fx.job_context(hub, HUB_STORY, run_id))
    assert out["ok"] is True, out
    assert out["state"] == "merged", out
    assert out["merged_sha"] == moved  # adopted, no second merge
    now = subprocess.run(
        ["git", "-C", str(member.git), "rev-parse", f"refs/heads/{target_branch}"],
        capture_output=True, text=True, check=True).stdout.strip()
    assert now == moved  # the member's target gains no second commit
    assert fx.closure_of(hub, HUB_STORY)["delivery"]["state"] == "merged"


def test_the_gone_worktree_refusal_and_its_remedy_records_the_standing_merge(tmp_path, monkeypatch):
    """The base's remedy for a story whose worktree a kill left gone (the
    report's world b_remedy_admit_again, held by co-final-product-233-r2):
    a delivery killed at ``moved``, the intent lost, the worktree removed --
    the delivery refuses the gone-worktree sentence word for word and
    records nothing merged; the story survey admits the story again and
    recreates the worktree, and the delivery then answers merged with the
    commit that stands: the target gains no commit, exactly one
    ``pr.merged`` event, the state checkout clean, the story branch deleted
    at the delivered head."""
    ns = fx.deliverable(tmp_path)
    _kill(monkeypatch, "moved")
    with pytest.raises(RuntimeError):
        fx.work(ns.root, run=ns.run)
    moved = fx.target_head(ns.root)
    fx.drop_intent(ns.root)
    shutil.rmtree(ns.root / ".worktrees" / ns.story)

    done = _launch(ns.root, tmp_path,
                   ["story", "deliver", "--story", ns.story, "--run", ns.run, "--json"])
    assert done.returncode == 1, done.stdout + done.stderr
    payload = json.loads(done.stdout.strip().splitlines()[-1])
    assert payload["state"] == "refused", payload
    assert payload["error"] == (f"story {ns.story}: .worktrees/{ns.story} is gone; "
                                "admit the story again to recreate it")
    assert not fx.closure_of(ns.root, ns.story)["delivery"].get("merged_sha")

    run2 = fx.run_survey(ns.root, ns.story)
    assert (ns.root / ".worktrees" / ns.story / ".git").exists()

    done = _launch(ns.root, tmp_path,
                   ["story", "deliver", "--story", ns.story, "--run", run2, "--json"])
    assert done.returncode == 0, done.stdout + done.stderr
    payload = json.loads(done.stdout.strip().splitlines()[-1])
    assert payload["state"] == "merged", payload
    assert payload["merged_sha"] == moved  # the commit that stands
    assert fx.target_head(ns.root) == moved  # the target gains no commit
    events = [one for one in _merged_events(ns.root) if one.get("story") == ns.story]
    assert len(events) == 1, events
    assert events[0]["head"] == moved
    assert events[0]["branch"] == "develop"
    clean = _porcelain(ns.root)
    assert not clean, clean
    delivery = fx.closure_of(ns.root, ns.story)["delivery"]
    assert delivery["head"] == ns.head  # the branch is deleted at this head
    gone = subprocess.run(
        ["git", "-C", str(ns.root), "rev-parse", "--verify",
         f"refs/heads/story/{ns.story}"],
        capture_output=True, text=True)
    assert gone.returncode != 0  # the story branch is deleted


def test_after_the_remedy_a_moved_branch_refuses_and_keeps_its_commit(tmp_path, monkeypatch):
    """The twin (the report's world b_remedy_branch_moved, held by
    co-final-product-233-r2): the same world with one more commit put on the
    story branch after the kill, before the worktree is removed -- after the
    remedy the delivery refuses the green evidence's gap at the later head,
    and the story branch still holds the later commit."""
    ns = fx.deliverable(tmp_path)
    _kill(monkeypatch, "moved")
    with pytest.raises(RuntimeError):
        fx.work(ns.root, run=ns.run)
    fx.drop_intent(ns.root)
    tree = ns.root / ".worktrees" / ns.story
    (tree / "src" / "later.py").write_text("value = 7\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(tree), "add", "-A"],
                   capture_output=True, text=True, check=True)
    subprocess.run(["git", "-C", str(tree), "commit", "-qm", "a later change"],
                   capture_output=True, text=True, check=True)
    later = subprocess.run(["git", "-C", str(tree), "rev-parse", "HEAD"],
                           capture_output=True, text=True, check=True).stdout.strip()
    shutil.rmtree(tree)

    done = _launch(ns.root, tmp_path,
                   ["story", "deliver", "--story", ns.story, "--run", ns.run, "--json"])
    assert done.returncode == 1, done.stdout + done.stderr
    payload = json.loads(done.stdout.strip().splitlines()[-1])
    assert payload["state"] == "refused", payload
    assert payload["error"] == (f"story {ns.story}: .worktrees/{ns.story} is gone; "
                                "admit the story again to recreate it")

    run2 = fx.run_survey(ns.root, ns.story)
    done = _launch(ns.root, tmp_path,
                   ["story", "deliver", "--story", ns.story, "--run", run2, "--json"])
    assert done.returncode == 1, done.stdout + done.stderr
    payload = json.loads(done.stdout.strip().splitlines()[-1])
    assert payload["state"] == "refused", payload
    assert payload["error"] == f"green evidence does not cover the head {later[:12]}"
    still = subprocess.run(
        ["git", "-C", str(ns.root), "rev-parse", f"refs/heads/story/{ns.story}"],
        capture_output=True, text=True, check=True)
    assert still.stdout.strip() == later  # the branch keeps the later commit
