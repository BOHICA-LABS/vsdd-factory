"""``vsdd claim release`` (plan widen/wave-5/team-handoff.md 7, the ``r``
row): every state by its cause, each cause first absent; the proofs of
5.3; the remedies run as the refused caller runs them."""

from __future__ import annotations

import json
import sys

import pytest

# team_pair is the fixture every test of the module is parametrized with,
# read from its one home (the shared conftest of tests/unit is gone,
# WR-team-handoff-C2-1: the re-import reads as a redefinition to ruff)
from tests.unit._team_claims import catch_up
from tests.unit.test_team_handoff_support import (  # noqa: F401
    BRANCH, CYCLE, STORY, bare_head, copy_path, git,
)
from tests.unit.test_team_handoff_support import team_pair  # noqa: F401, F811
from vsdd.state.mount import STATE_BRANCH


def _release(ns, scope=STORY, cycle=CYCLE):
    from vsdd.state import handoff

    return handoff.release(ns.origin, f"story.{scope}", cycle)


def _write_foreign_claim(ns, run="r-other"):
    """A claim of the story naming another clone, in the mount."""
    from tests.unit.test_team_claims_release import _claim
    from vsdd.state import claims

    record = _claim(f"story.{STORY}", CYCLE, run)
    path = claims.claim_path(ns.origin, CYCLE, f"story.{STORY}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")


def test_r_story_releases_and_the_next_clone_takes_it(team_pair):  # noqa: F811
    """Ordinary use row 2: A releases the story; the claim is gone; the
    release's own sync publishes the story's covered paths — the red copy
    and the closure with ``delivery.pushed`` ride the same push (T-RELEASE,
    WR-team-handoff-1: no flush by hand); B's survey view sees it free and
    takes it; the red record answers from the copy at B."""
    from tests.unit.test_team_handoff_support import clone_story_worktree
    from vsdd.state import claims

    ns = team_pair
    answer = _release(ns)
    assert answer["ok"] is True and answer["state"] == "released", answer
    assert answer["handoff"]["state"] == "handed"
    assert answer["sync"]["state"] == "synced"
    # the claim file is gone from the mount and from the remote's head
    assert claims.read(ns.origin, CYCLE, f"story.{STORY}") is None
    remote_claims = git(ns.bare, "ls-tree", "-r", "--name-only",
                        f"refs/heads/{STATE_BRANCH}", "--", "cycles/")
    assert not any("/claims/" in line for line in remote_claims.splitlines())
    # the red copy and delivery.pushed are on the remote, from the release
    remote_red = git(ns.bare, "show", f"refs/heads/{STATE_BRANCH}:"
                     f"cycles/{CYCLE}/red/{STORY}.json")
    assert ns.head in remote_red, remote_red
    remote_closure = git(ns.bare, "show", f"refs/heads/{STATE_BRANCH}:"
                         f"cycles/{CYCLE}/units/story.{STORY}.json")
    assert "pushed" in remote_closure and ns.head in remote_closure, remote_closure
    # B takes the story, with no person-only step
    clone_story_worktree(ns)
    catch_up(ns.clone)
    assert claims.state_of(ns.clone, CYCLE, STORY) == "free"
    taken = claims.take(ns.clone, [(f"story.{STORY}", CYCLE)],
                        run="r-next", workflow="story", subject=STORY)
    assert taken["ok"] is True, taken["error"]
    assert claims.state_of(ns.clone, CYCLE, STORY) == "here"
    # B's red evidence answers from the copy: no local record exists there
    assert not (ns.clone / ".factory" / "local" / "evidence" / STORY).exists()
    from vsdd.state import gate_evidence

    record = gate_evidence.evidence(ns.clone, "red", STORY)
    assert record is not None
    assert record["sha"] == ns.head and record["passed"] is True


def test_r_refused_elsewhere_live_run_and_off(team_pair):  # noqa: F811
    """Another clone's claim (M-HELD); a live run on this clone; team use
    off. The claim survives every refusal."""
    from tests.unit._team_repo import set_keys
    from vsdd.state import claims

    ns = team_pair
    # elsewhere: the holder's clone is not this clone's
    _write_foreign_claim(ns)
    answer = _release(ns)
    assert answer["ok"] is False and answer["state"] == "elsewhere", answer
    assert "claim take" in answer["error"]
    # TC-1's second way is named as the remedy the holder can run
    assert f"vsdd claim release story.{STORY} --cycle {CYCLE}" in answer["error"]
    # M-HELD's third way whole: the take sentence names the scope too
    assert f"vsdd claim take story.{STORY} --cycle {CYCLE}" in answer["error"]
    assert claims.read(ns.origin, CYCLE, f"story.{STORY}") is not None
    # an unreadable claim file is held elsewhere too
    path = claims.claim_path(ns.origin, CYCLE, f"story.{STORY}")
    path.write_text("{oops", encoding="utf-8")
    answer = _release(ns)
    assert answer["state"] == "elsewhere" and "claim take" in answer["error"], answer
    # the claim is taken again (the unreadable file is replaced by hand)
    path.unlink()
    taken = claims.take(ns.origin, [(f"story.{STORY}", CYCLE)], run=ns.run_id,
                        workflow="story", subject=STORY)
    assert taken["ok"] is True, taken["error"]
    answer = _release(ns)
    assert answer["state"] == "live_run" and "lock release" in answer["error"], answer
    assert claims.read(ns.origin, CYCLE, f"story.{STORY}") is not None
    # team use off: the answer carries the error and the remedy, and the
    # cycle it would have been, found by the one reader (WR-team-handoff-12)
    set_keys(ns.origin, "team", enabled=False)
    from vsdd.state import handoff

    answer = handoff.release(ns.origin, f"story.{STORY}", "")
    assert answer["state"] == "off" and answer["ok"] is False, answer
    assert "team use is off" in answer["error"], answer["error"]
    assert "vsdd config set team.enabled true" in answer["remedy"], answer
    assert answer["cycle"] == CYCLE, answer["cycle"]
    # with team use off, a scope that does not parse is still the usage
    # exit 2: the grammar is read before the team use is
    # (WR-team-handoff-12 part 2)
    import io

    from vsdd.cli import dispatch

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(ns.origin), "claim", "release", "*"],
                         stdout=out, stderr=err, stdin_tty=True,
                         environ={"HOME": str(ns.origin.parent)})
    assert code == 2, (code, err.getvalue())
    assert "scopes" in err.getvalue() + out.getvalue()


def test_r_paths_the_command_refuses_the_typing(team_pair):  # noqa: F811
    """A story `S 1`, `é`, `../x` and a scope `*`: exit 2 (the command)."""
    import io

    from vsdd.cli import dispatch

    ns = team_pair
    for scope in ("story.S 1", "story.é", "story../x", "*"):
        out, err = io.StringIO(), io.StringIO()
        code = dispatch.main(["-C", str(ns.origin), "claim", "release", scope],
                             stdout=out, stderr=err, stdin_tty=True,
                             environ={"HOME": str(ns.origin.parent)})
        assert code == 2, (scope, err.getvalue())
        text = err.getvalue() + out.getvalue()
        assert "story.<id>" in text or "scopes" in text, text


def test_r_remediation_runs_the_remedy(team_pair):  # noqa: F811
    """`pending` and its remedy: the removal stays unpushed when the sync
    is refused, `vsdd sync` publishes it (D2). The hook refuses the state
    branch's push alone, so the hand-off's own push goes through."""
    from tests.unit._team_sync import hook
    from vsdd.state import claims
    from vsdd.state.sync import sync as run_sync

    ns = team_pair
    blocker = hook(ns.bare, "pre-receive",
                   f'while read _ _ ref; do case "$ref" in '
                   f'refs/heads/{STATE_BRANCH}) exit 1;; esac; done; exit 0')
    try:
        answer = _release(ns)
        assert answer["ok"] is False and answer["state"] == "pending", answer
        assert answer["remedy"] == "vsdd sync", answer
        # the unlink happened; the removal is not on the remote yet
        assert claims.read(ns.origin, CYCLE, f"story.{STORY}") is None
    finally:
        blocker.unlink()
    # the remedy, run as the person would: the removal reaches the remote
    published = run_sync(ns.origin, "claim")
    assert published["state"] == "synced", published["error"]
    listing = git(ns.bare, "ls-tree", "-r", "--name-only",
                  f"refs/heads/{STATE_BRANCH}", "--", "cycles/")
    assert not any("/claims/" in line for line in listing.splitlines())
    assert _unpublished_problems(ns.origin) == []


def _unpublished_problems(root):
    from vsdd.state import status_claims

    return [row for row in status_claims.problems(root, {})
            if row.get("code") == "claim_release_unpublished"]


def test_r_proofs_of_the_destructive_actions(team_pair):  # noqa: F811
    """5.3: the unlink only after the proofs — the file parses, the holder
    is this clone, no live run, the hand-off `ok`. Strict uncommitted
    files refuse before anything moves."""
    from vsdd.state import claims

    ns = team_pair
    # uncommitted files in the worktree, strict: the claim survives and
    # the paths are named
    (ns.tree / "loose.txt").write_text("not committed\n", encoding="utf-8")
    answer = _release(ns)
    assert answer["ok"] is False and answer["state"] == "uncommitted", answer
    assert any("loose.txt" in one for one in answer["handoff"]["uncommitted"])
    assert claims.read(ns.origin, CYCLE, f"story.{STORY}") is not None
    git(ns.tree, "add", "-A")
    git(ns.tree, "-c", "user.name=A", "-c", "user.email=a@example.invalid",
        "commit", "-qm", "the loose file")
    # a rename staged and changed again in the worktree: the `RM` record's
    # pair is consumed, the new name is listed once and whole (WR-13)
    git(ns.tree, "mv", "work.txt", "moved.txt")
    (ns.tree / "moved.txt").write_text("moved and changed\n", encoding="utf-8")
    answer = _release(ns)
    assert answer["ok"] is False and answer["state"] == "uncommitted", answer
    listed = answer["handoff"]["uncommitted"]
    assert "moved.txt" in listed, listed
    assert not any(one.endswith(".txt") and one != "moved.txt" for one in listed), listed
    git(ns.tree, "add", "-A")
    git(ns.tree, "-c", "user.name=A", "-c", "user.email=a@example.invalid",
        "commit", "-qm", "the moved file")
    # the hand-off pushes; the release completes
    answer = _release(ns)
    assert answer["ok"] is True and answer["state"] == "released", answer
    assert claims.read(ns.origin, CYCLE, f"story.{STORY}") is None
    # free: no claim at all, nothing to release
    again = _release(ns)
    assert again["state"] == "free" and again["ok"] is False, again


def test_r_usage_no_cycle_and_several_cycles(team_pair):  # noqa: F811
    """Usage, exit 2 (WR-team-handoff-10 part 8): a scope no cycle's
    claims/ holds, and one several cycles hold without --cycle."""
    import io

    from vsdd.cli import dispatch

    ns = team_pair
    # no cycle holds the scope
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(ns.origin), "claim", "release",
                          "story.S-9.99"], stdout=out, stderr=err,
                         stdin_tty=True, environ={"HOME": str(ns.origin.parent)})
    assert code == 2, (code, err.getvalue())
    assert "no cycle" in err.getvalue() + out.getvalue()
    # two cycles hold the same scope's file
    from tests.unit.test_team_claims_release import _claim

    second_path = ns.origin / ".factory" / "cycles" / "c-2" / "claims" / f"story.{STORY}.json"
    second_path.parent.mkdir(parents=True, exist_ok=True)
    second_path.write_text(json.dumps(_claim(f"story.{STORY}", "c-2", "r-other"),
                                      indent=2) + "\n", encoding="utf-8")
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(ns.origin), "claim", "release",
                          f"story.{STORY}"], stdout=out, stderr=err,
                         stdin_tty=True, environ={"HOME": str(ns.origin.parent)})
    assert code == 2, (code, err.getvalue())
    text = err.getvalue() + out.getvalue()
    assert "2 cycles" in text, text


def test_r_release_refused_when_the_first_sync_fails(team_pair, monkeypatch):  # noqa: F811
    """D2: nothing is removed when the release's first sync does not end
    `synced` (WR-team-handoff-10 part 7)."""
    from vsdd.state import claims
    from vsdd.state import sync as sync_module

    ns = team_pair
    real_sync = sync_module.sync
    calls = {"n": 0}

    def failing_first(root, reason, paths=(), **keywords):
        calls["n"] += 1
        if calls["n"] == 1:
            return {"ok": False, "state": "failed",
                    "error": "the first sync fails here", "remedy": ""}
        return real_sync(root, reason, paths, **keywords)

    monkeypatch.setattr(sync_module, "sync", failing_first)
    answer = _release(ns)
    assert answer["ok"] is False, answer
    assert answer["state"] != "released", answer
    assert answer["sync"]["state"] == "failed", answer["sync"]
    assert "the first sync fails here" in answer["error"], answer["error"]
    # the claim stands: the release removed nothing
    assert claims.read(ns.origin, CYCLE, f"story.{STORY}") is not None
    monkeypatch.undo()
    # the ground restored, the release runs whole
    answer = _release(ns)
    assert answer["ok"] is True and answer["state"] == "released", answer


def test_r_remedies_run_as_typed(team_pair):  # noqa: F811
    """[E11]: every refusal's remedy names an act a person types, the act
    runs through the command, and the next release's answer names the
    moved state (WR-team-handoff-10 part 14; WR-team-handoff-12 part 3)."""
    import io

    from vsdd.cli import dispatch
    from vsdd.state import claims

    ns = team_pair

    def command(*words):
        out, err = io.StringIO(), io.StringIO()
        code = dispatch.main(["-C", str(ns.origin), *words], stdout=out,
                             stderr=err, stdin_tty=True,
                             environ={"HOME": str(ns.origin.parent)})
        return code, out.getvalue() + err.getvalue()

    # elsewhere: the remedy is the take, run as a person types it — the
    # person first brings the mount up to the remote (the take's own
    # remedy says so), then takes
    _write_foreign_claim(ns)
    answer = _release(ns)
    assert answer["state"] == "elsewhere", answer
    assert answer["remedy"] == f"vsdd claim take story.{STORY} --cycle {CYCLE}", \
        answer["remedy"]
    code, text = command("sync")
    assert code == 0, (code, text)
    code, text = command("claim", "take", f"story.{STORY}", "--cycle", CYCLE)
    assert code == 0, (code, text)
    # the remedy ran; the taken claim is this clone's
    assert claims.state_of(ns.origin, CYCLE, STORY) == "here"
    # live_run: the claim carries a run begun by the survey's own call
    # (locks.run_begin), under a session that is not the caller's — the
    # remedy is `vsdd lock release`, run as typed it names --force, and
    # the --force its answer names frees the lock (WR-team-handoff-10
    # part 14: the remedy's effect on the next release is asserted, the
    # test ends no run itself)
    import shlex

    from vsdd.state.locks import run_begin

    claims.claim_path(ns.origin, CYCLE, f"story.{STORY}").unlink()
    begun = run_begin(ns.origin, scope=f"repo:{CYCLE}", workflow="story",
                      subject=STORY, session="s-person", cycle=CYCLE,
                      stories=[STORY])
    assert begun["ok"] is True, begun
    taken = claims.take(ns.origin, [(f"story.{STORY}", CYCLE)],
                        run=begun["run"]["id"], workflow="story", subject=STORY)
    assert taken["ok"] is True, taken["error"]
    answer = _release(ns)
    assert answer["state"] == "live_run", answer
    assert answer["remedy"] == "vsdd lock release", answer["remedy"]
    code, text = command(*shlex.split(answer["remedy"])[1:])
    assert code == 1, (code, text)
    assert "--force" in text, text
    code, text = command("lock", "release", "--force")
    assert code == 0, (code, text)
    # the remedy freed the lock; the next release is `released`, with no
    # run ended by the test's own hand
    answer = _release(ns)
    assert answer["ok"] is True and answer["state"] == "released", answer
    # not_pushed: the story branch's upstream is refused; the remedy names
    # the push and the release, both typed and run (WR-team-handoff-12)
    taken = claims.take(ns.origin, [(f"story.{STORY}", CYCLE)], run="",
                        workflow="story", subject=STORY)
    assert taken["ok"] is True, taken["error"]
    (ns.tree / "more.txt").write_text("more\n", encoding="utf-8")
    git(ns.tree, "add", "-A")
    git(ns.tree, "-c", "user.name=A", "-c", "user.email=a@example.invalid",
        "commit", "-qm", "more work")
    git(ns.origin, "config", f"branch.{BRANCH}.remote", "ghost")
    answer = _release(ns)
    assert answer["state"] == "not_pushed", answer
    remedy = answer["remedy"]
    assert remedy.startswith("git push <remote> "), remedy
    assert f"vsdd claim release story.{STORY} --cycle {CYCLE}" in remedy, remedy
    # the upstream fix, then the remedy's push, then the release as typed
    git(ns.origin, "config", f"branch.{BRANCH}.remote", "shared")
    git(ns.tree, "push", "shared", BRANCH)
    code, text = command("claim", "release", f"story.{STORY}",
                         "--cycle", CYCLE)
    assert code == 0, (code, text)
    # free: the remedy names where to look, and the act runs
    answer = _release(ns)
    assert answer["state"] == "free" and answer["remedy"] == "vsdd status", answer
    code, text = command("status")
    assert code == 0, (code, text)


def test_r_a_store_fault_of_the_walk_is_not_swallowed(team_pair, monkeypatch):  # noqa: F811
    """A store fault met while the claim files are walked surfaces as the
    command's `failed`, never as the usage exit 2 (WR-team-handoff-6
    part 2)."""
    import io

    from vsdd.cli import dispatch
    from vsdd.state import claims
    from vsdd.state.store import StoreRefused

    ns = team_pair
    real_rel = claims.rel

    def refusing_rel(scope, cycle):
        if cycle == CYCLE:
            raise StoreRefused("unsafe_id", "the claims folder is unreadable")
        return real_rel(scope, cycle)

    monkeypatch.setattr(claims, "rel", refusing_rel)
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(ns.origin), "claim", "release",
                          f"story.{STORY}"], stdout=out, stderr=err,
                         stdin_tty=True,
                         environ={"HOME": str(ns.origin.parent)})
    assert code == 1, (code, err.getvalue())
    text = err.getvalue() + out.getvalue()
    assert "failed" in text, text
    assert "unreadable" in text, text
    assert "scopes" not in text, text


def test_r_the_walks_fault_is_caught_by_kind(team_pair, monkeypatch):  # noqa: F811
    """The best-effort readers catch the walk's OSError and nothing else
    (WR-team-handoff-C2-3): team use off, the `off` answer keeps its
    shape with the walk unreadable and a fault of any other kind rises;
    the busy answer keeps its shape too, its remedy naming no --cycle,
    and its reader lets every other fault rise."""
    import io
    import subprocess
    import sys

    from tests.unit._repo import set_keys
    from vsdd.cli import dispatch
    from vsdd.state import handoff as handoff_module
    from vsdd.state.store import StoreBusy

    ns = team_pair

    def broken_walk(root, scope_text):
        raise OSError("the cycles folder is unreadable")

    def exploding_walk(root, scope_text):
        raise RuntimeError("the walker exploded")

    # team use off, the walk unreadable: the off answer, cycle empty
    set_keys(ns.origin, "team", enabled=False)
    monkeypatch.setattr(handoff_module, "_cycles_holding", broken_walk)
    answer = handoff_module.release(ns.origin, f"story.{STORY}", "")
    assert answer["state"] == "off" and answer["ok"] is False, answer
    assert answer["cycle"] == "", answer["cycle"]
    # a fault of any other kind rises out of the release
    monkeypatch.setattr(handoff_module, "_cycles_holding", exploding_walk)
    with pytest.raises(RuntimeError):
        handoff_module.release(ns.origin, f"story.{STORY}", "")
    monkeypatch.undo()
    set_keys(ns.origin, "team", enabled=True)
    # team use on, a sync.lock another process holds: the walk serves the
    # release's own cycle reading, then breaks — the busy answer keeps its
    # shape with the walk unreadable, its remedy naming no --cycle
    monkeypatch.setattr(handoff_module, "RELEASE_WAIT", 1.0)
    real_walk = handoff_module._cycles_holding
    calls = {"n": 0}

    def walk_then_broken(root, scope_text):
        calls["n"] += 1
        if calls["n"] > 1:
            raise OSError("the cycles folder is unreadable")
        return real_walk(root, scope_text)

    monkeypatch.setattr(handoff_module, "_cycles_holding", walk_then_broken)
    lock_path = ns.origin / ".factory" / "local" / "sync.lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    child = subprocess.Popen(
        [sys.executable, "-B", "-c",
         "import fcntl, sys\n"
         "f = open(sys.argv[1], 'a+')\n"
         "fcntl.flock(f, fcntl.LOCK_EX)\n"
         "print('held', flush=True)\n"
         "sys.stdin.read()\n",
         str(lock_path)],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    try:
        line = child.stdout.readline()
        assert line.strip() == "held", line
        out, err = io.StringIO(), io.StringIO()
        code = dispatch.main(["-C", str(ns.origin), "claim", "release",
                              f"story.{STORY}"], stdout=out, stderr=err,
                             stdin_tty=True,
                             environ={"HOME": str(ns.origin.parent)})
        assert code == 1, (code, err.getvalue())
        text = err.getvalue() + out.getvalue()
        assert "busy" in text, text
        assert "--cycle" not in text, text
    finally:
        if child.stdin:
            child.stdin.close()
        child.wait(timeout=10)
    # and the busy answer's reader lets every other fault rise too
    from vsdd.state import cmd_claim_release

    monkeypatch.setattr(handoff_module, "_cycles_holding", exploding_walk)
    with pytest.raises(RuntimeError):
        cmd_claim_release._busy(ns.origin, f"story.{STORY}", "",
                                StoreBusy("busy", "held"))


def test_r_refused_when_the_mount_cannot_be_read(team_pair, monkeypatch):  # noqa: F811
    """A git fault reading the mount's changed paths refuses the release
    before the unlink (WR-team-handoff-1): state failed, the claim file
    still stands."""
    from vsdd.state import artifacts, claims
    from vsdd.state.gitrun import GitError

    ns = team_pair
    real_changed = artifacts.changed_paths

    def failing_when_covered(project):
        # Told by who asks, not by a count: the release's own read of the
        # changed paths comes from handoff's `_covered`; the sync's
        # pre-judge (`sync._changed_links`) and the flush's own listing ask
        # the same reader besides it, so a second call lands wherever the
        # sync's asking falls. The fault is raised only in the release's
        # own read, and the test holds whatever the sync asks (ORCH-1031).
        caller = sys._getframe(1)
        if (caller.f_code.co_name == "_covered"
                and caller.f_code.co_filename.endswith("handoff.py")):
            raise GitError("git status failed", 1, "the stderr")
        return real_changed(project)

    monkeypatch.setattr(artifacts, "changed_paths", failing_when_covered)
    answer = _release(ns)
    assert answer["ok"] is False and answer["state"] == "failed", answer
    assert "git status failed" in answer["error"], answer["error"]
    assert claims.read(ns.origin, CYCLE, f"story.{STORY}") is not None
    monkeypatch.undo()
    # the ground restored, the release runs whole
    answer = _release(ns)
    assert answer["ok"] is True and answer["state"] == "released", answer


def test_r_busy_and_corrupt_through_the_command(team_pair, monkeypatch):  # noqa: F811
    """A sync.lock another process holds and a corrupt closure, through
    the command: exit 1, the state, the scopes hint absent, the cycle
    named (WR-team-handoff-6 part 1)."""
    import io
    import subprocess
    import sys

    from vsdd.cli import dispatch
    from vsdd.state import handoff as handoff_module

    ns = team_pair
    monkeypatch.setattr(handoff_module, "RELEASE_WAIT", 1.0)
    lock_path = ns.origin / ".factory" / "local" / "sync.lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    child = subprocess.Popen(
        [sys.executable, "-B", "-c",
         "import fcntl, sys\n"
         "f = open(sys.argv[1], 'a+')\n"
         "fcntl.flock(f, fcntl.LOCK_EX)\n"
         "print('held', flush=True)\n"
         "sys.stdin.read()\n",
         str(lock_path)],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    try:
        line = child.stdout.readline()
        assert line.strip() == "held", line
        out, err = io.StringIO(), io.StringIO()
        code = dispatch.main(["-C", str(ns.origin), "claim", "release",
                              f"story.{STORY}"], stdout=out, stderr=err,
                             stdin_tty=True,
                             environ={"HOME": str(ns.origin.parent)})
        assert code == 1, (code, err.getvalue())
        text = err.getvalue() + out.getvalue()
        assert "busy" in text, text
        assert "scopes" not in text, text
        assert f"of {CYCLE}" in text, text
        assert "again when the other sync ends" in text, text
        assert f"vsdd claim release story.{STORY} --cycle {CYCLE}" in text, text
    finally:
        # the child holds the lock until the parent closes its stdin
        # (WR-team-handoff-C2-5: no race against a fixed sleep)
        if child.stdin:
            child.stdin.close()
        child.wait(timeout=10)
    # a corrupt closure record: exit 1 failed, the file named, still no
    # scopes hint (WR-team-handoff-6 part 1)
    closure = (ns.origin / ".factory" / "cycles" / CYCLE / "units"
               / f"story.{STORY}.json")
    held = closure.read_text(encoding="utf-8")
    closure.write_text("{oops", encoding="utf-8")
    try:
        out, err = io.StringIO(), io.StringIO()
        code = dispatch.main(["-C", str(ns.origin), "claim", "release",
                              f"story.{STORY}"], stdout=out, stderr=err,
                             stdin_tty=True,
                             environ={"HOME": str(ns.origin.parent)})
        assert code == 1, (code, err.getvalue())
        text = err.getvalue() + out.getvalue()
        assert "failed" in text, text
        assert f"story.{STORY}.json" in text, text
        # the cycle the claim files name is displayed as _busy displays it
        # (WR-team-handoff-C2-4), not only a typed one
        assert f"of {CYCLE}" in text, text
        assert "scopes" not in text, text
    finally:
        closure.write_text(held, encoding="utf-8")


def test_r_the_opening_claim_commit_is_not_a_hand_edit(team_pair):  # noqa: F811
    """A cycle opened under a standing claim: the opening's claim commit
    carries the flush trailers, so B's next sync answers no hand edit
    (WR-team-handoff-8)."""
    from tests.unit._team_claims import catch_up
    from vsdd.state import cycles, requests
    from vsdd.state.sync import sync as run_sync

    ns = team_pair
    from vsdd.state.mount import STATE_BRANCH

    asked = requests.request_new(ns.origin, title="An opening",
                                 body="The request's body.")
    assert asked["status"] == "queued", asked
    opened = cycles.cycle_open(ns.origin, kind="hotfix",
                               title="The hotfix cycle",
                               request=asked["id"])
    assert opened["id"], opened
    # the remote's claim commits all carry the trailers, the opening's
    # among them
    raw = git(ns.bare, "log", "--format=%H%n%B%x00",
              f"refs/heads/{STATE_BRANCH}")
    commits_ = [one for one in raw.split("\0") if one.strip()]
    claims_ = [one for one in commits_ if "factory: work claims" in one]
    assert claims_, commits_
    for message in claims_:
        assert "Run:" in message and "Clone:" in message, message
    # the receiver's side: B's sync answers no hand edit
    catch_up(ns.clone)
    answer = run_sync(ns.clone, "claim")
    assert answer["state"] == "synced", answer["error"]
    assert answer["hand_edits"] == [], answer["hand_edits"]


def test_r_battery_entries_hold_the_command(tmp_path, monkeypatch):
    """The marker battery's entries for `claim release` (RR T2; the launch
    notes' held test, WR-team-handoff-10 part 15): the ARGUMENTS row and
    the EXIT_ONE row stand, and the command runs in a scratch project with
    team use off at exit 1, the state `off`."""
    import io

    from tests.unit import story_ready
    from tests.unit.test_index_wall_markers import ARGUMENTS, EXIT_ONE
    from vsdd.cli import dispatch

    assert ARGUMENTS[("claim", "release")] == ("cycle",)
    assert EXIT_ONE[("claim", "release")] == (
        "answers 1 with team use off: the state `off` is a state of the claim")
    root = story_ready.make_project(tmp_path)
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(root), "claim", "release", "story.S-9.01"],
                         stdout=out, stderr=err, stdin_tty=True,
                         environ={"HOME": str(tmp_path)})
    assert code == 1, (code, err.getvalue())
    assert "off" in out.getvalue() + err.getvalue()


def test_r_take_commit_is_not_a_hand_edit(team_pair):  # noqa: F811
    """The claim's commit carries the flush trailers, so the sync that
    brings the take's commit in reads it as the store's own
    (WR-team-handoff-8)."""
    from vsdd.state.sync import sync as run_sync

    ns = team_pair
    # B's first sight of the claim commit: the take the fixture made
    answer = run_sync(ns.clone, "claim")
    assert answer["state"] == "synced", answer["error"]
    assert answer["hand_edits"] == [], answer["hand_edits"]
    # and the message itself: every claim-file commit on the remote's
    # branch carries the trailers
    raw = git(ns.bare, "log", "--format=%H%n%B%x00",
              f"refs/heads/{STATE_BRANCH}")
    commits_ = [one for one in raw.split("\0") if one.strip()]
    claims_ = [one for one in commits_
               if one.split("\n", 1)[-1].strip().startswith(
                   "factory: work claims")]
    assert claims_, commits_
    for message in claims_:
        assert "Run:" in message and "Clone:" in message, message
