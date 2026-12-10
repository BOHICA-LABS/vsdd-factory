"""The flow of ``pr`` delivery (plan delivery-pr.md 3.1, 3.2, D4 to D7;
``tf``). Every refused test first runs the same project to ``merged`` with
the reason absent, or rests on ``test_path_table``'s happy path."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from tests.doubles.gh import control
from tests.tool_path import with_tools
from tests.unit import delivery_fixtures as fx
from tests.unit import delivery_pr_fixtures as fp
from tests.unit import _repo
from vsdd.delivery import pr
from vsdd.schema import validate
from vsdd.state.store import _registry, schema_of

STORY = fp.STORY


def _work(ns, **kwargs):
    return fp.work(ns.root, run=ns.run, **kwargs)


def _pass_checks(ns):
    control.set_checks(ns.state_dir, {"1": [fp.one_check("pass")]})


def _gh(world, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [str(fp.DOUBLE_DIR / "gh"), *args], capture_output=True, text=True,
        env={**os.environ, "GH_DOUBLE_STATE": str(world.state_dir)},
    )


def _push_story(world, head=None):
    """Push the story branch by hand and record it as pushed."""
    subprocess.run(["git", "push", "-q", "up", f"story/{world.story}"],
                   cwd=world.root, check=True, capture_output=True)
    from vsdd.state.cycles import closure_update

    if head is not None:
        def mutate(record):
            record.setdefault("delivery", {})["pushed"] = head

        closure_update(world.root, world.cycle, "story", world.story, mutate)


def _open_pull(world, *, with_trailer: bool) -> dict:
    body = world.root / ".factory" / "local" / "tmp" / "body.txt"
    body.parent.mkdir(parents=True, exist_ok=True)
    lines = ["a body"]
    if with_trailer:
        lines.append(f"Factory-Story: {world.story}")
    body.write_text("\n".join(lines) + "\n", encoding="utf-8")
    done = _gh(world, "pr", "create", "--head", f"story/{world.story}", "--base",
               "develop", "--title", "t", "--body-file", str(body))
    assert done.returncode == 0, done.stderr
    return {"number": 1, "url": "https://github.com/acme/tally/pull/1"}


def _validate(out: dict) -> None:
    """3.1: the result carries the ten keys of ``delivery-data``, typed."""
    problems = validate(dict(out), schema_of("delivery-data"), _registry())
    assert not problems, problems
    for key in ("ok", "error", "state", "pr", "merged_sha", "detail", "reviewed_sha",
                "changed_files", "diff_patch", "needs_person"):
        assert key in out, key
    assert isinstance(out["ok"], bool)
    assert isinstance(out["changed_files"], list)


# --------------------------------------------------------------- the paths ---


def test_path_table(tmp_path, monkeypatch):
    """3.1 on the ``merged`` path and on a ``refused`` one: keys, types, ok;
    the work function has checked both against the schema."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    _pass_checks(world)
    out = _work(world)
    _validate(out)
    assert out["ok"] is True and out["state"] == "merged"
    assert out["pr"] == "https://github.com/acme/tally/pull/1"
    # pr mode moves the remote's develop; the local target branch is never read
    merged_remote = _remote_develop(world)
    assert out["merged_sha"] == merged_remote
    assert fx.target_head(world.root) != merged_remote
    assert out["reviewed_sha"] == world.head
    assert isinstance(out["detail"], str)

    refused = fp.deliverable_pr(tmp_path / "refused", monkeypatch)
    fp.remote_choice(monkeypatch)
    _push_story(refused, refused.head)
    _open_pull(refused, with_trailer=False)
    out = _work(refused)
    _validate(out)
    assert out["ok"] is False and out["state"] == "refused"
    assert out["error"]
    assert out["pr"] == "https://github.com/acme/tally/pull/1"


def test_ci_failed(tmp_path, monkeypatch):
    """1.4 row 3: a check fails, ``ci_failed`` names the check; first the
    same project reaches ``merged`` with the check passing. The outcome is
    recorded in the closure (3.4, WR-delivery-pr-4)."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    _pass_checks(world)
    assert _work(world)["state"] == "merged"

    failed = fp.deliverable_pr(tmp_path / "failed", monkeypatch)
    fp.remote_choice(monkeypatch)
    _push_story(failed, failed.head)
    _open_pull(failed, with_trailer=True)
    control.set_checks(failed.state_dir, {"1": [fp.one_check("fail", "ci", "https://ci/9")]})
    out = _work(failed)
    assert out["ok"] is True
    assert out["state"] == "ci_failed"
    assert out["detail"] == "ci: https://ci/9"
    assert out["pr"].endswith("/pull/1")
    assert out["reviewed_sha"] == failed.head
    delivery = fx.closure_of(failed.root, failed.story)["delivery"]
    assert delivery["state"] == "ci_failed"
    assert delivery["detail"]


def test_ci_none(tmp_path, monkeypatch):
    """1.4 row 4: ``delivery.ci = "none"`` merges with no wait, no checks."""
    world = fp.deliverable_pr(tmp_path, monkeypatch, ci="none")
    fp.remote_choice(monkeypatch)
    slept = []
    monkeypatch.setattr(pr, "_sleep", slept.append)
    out = _work(world)
    assert out["state"] == "merged", out["error"]
    assert slept == []


def _waiter(monkeypatch, buckets, mergeable="yes"):
    """A fake run callable answering ``pr checks`` and ``pr view``."""
    state = {"t": 0.0, "polls": 0}
    payload = json.dumps([{"name": "ci", "bucket": one, "link": "https://c"}
                          for one in buckets])

    def run(argv):
        if "checks" in argv:
            return 0, payload, ""
        return 0, json.dumps({
            "number": 1, "url": "https://github.com/acme/tally/pull/1", "state": "OPEN",
            "headRefOid": "a" * 40, "headRefName": "story/x", "baseRefName": "develop",
            "mergeable": mergeable.upper().replace("YES", "MERGEABLE").replace("CONFLICTING", "CONFLICTING").replace("UNKNOWN", "UNKNOWN"), "mergeCommit": None, "body": "",
        }), ""

    monkeypatch.setattr(pr, "_sleep", lambda seconds: state.update(t=state["t"] + seconds))
    monkeypatch.setattr(pr, "_clock", lambda: state["t"])

    def point(name):
        if name == "ci_poll":
            state["polls"] += 1

    monkeypatch.setattr(pr.local, "_point", point)
    return run, state


def _config(world, minutes: int = 1):
    _repo.set_keys(world.root, "delivery", ci_wait_minutes=minutes)
    from vsdd.config import load

    return load(Path(world.root) / ".factory" / "factory.toml")


def test_ci_table(tmp_path, monkeypatch):
    """D5 by hand: pass; pass and skipping; a failing bucket; cancel; pending;
    none; a poll before the deadline and one at it."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    config = _config(world)

    def wait(buckets, mergeable="yes"):
        run, _state = _waiter(monkeypatch, buckets, mergeable)
        from vsdd.delivery import host as _host

        repo = _host.Repo("github.com", "acme", "tally")
        return pr._ci_wait(None, tmp_path, STORY, "r", config, run, repo, 1,
                           "https://github.com/acme/tally/pull/1", "up", "develop",
                           None, "b" * 40), _state

    answer, _ = wait(["pass"])
    assert answer is None
    answer, _ = wait(["pass", "skipping"])
    assert answer is None
    answer, _ = wait(["fail"])
    assert answer["state"] == "ci_failed" and answer["detail"] == "ci: https://c"
    answer, _ = wait(["fail", "pending"])
    assert answer["state"] == "ci_failed"
    answer, _ = wait(["cancel"])
    assert answer["state"] == "ci_failed", "cancel is not a pass"
    answer, _ = wait(["pending"])
    assert answer["state"] == "refused" and "run the story again" in answer["error"]
    answer, _ = wait([])
    assert answer["state"] == "refused" and 'delivery.ci = "required"' in answer["error"]
    answer, _ = wait(["pass"], mergeable="unknown")
    assert answer["state"] == "refused" and "can merge" in answer["error"]
    answer, _ = wait(["pass"], mergeable="conflicting")
    assert answer == pr.UPDATE
    answer, state = wait([])
    assert state["polls"] == 3, "a poll before the deadline and one at it"


# ------------------------------------------------------------- the refusals ---


def test_refusals(tmp_path, monkeypatch):
    """P4a, P4b, P5, P6, P13d; each project first merges with the reason
    absent where the reason sits in the fixture."""
    world = fp.deliverable_pr(tmp_path / "a", monkeypatch)
    fp.remote_choice(monkeypatch, status="none")
    out = _work(world)
    assert out["state"] == "refused"
    assert out["error"] == (
        'delivery.mode = "pr" needs a remote: add one, '
        'or a person sets delivery.mode = "local"'
    )
    # the reason absent, the same project merges
    fp.remote_choice(monkeypatch, status="upstream")
    _pass_checks(world)
    assert _work(world)["state"] == "merged"

    other = fp.deliverable_pr(tmp_path / "b", monkeypatch)
    # an upstream on another ref: the real ``other_ref`` of branch_remote
    # (STACK-delivery-pr-2), whose message is the row's remedy
    subprocess.run(["git", "config", "branch.develop.merge", "refs/heads/other"],
                   cwd=other.root, check=True, capture_output=True)
    out = _work(other)
    assert out["state"] == "refused" and "refs/heads/other" in out["error"]

    third = fp.deliverable_pr(tmp_path / "c", monkeypatch)
    subprocess.run(["git", "remote", "add", "elsewhere",
                    "https://jane:pw@gitlab.com/acme/tally.git"], cwd=third.root,
                   check=True, capture_output=True)
    subprocess.run(["git", "update-ref", "refs/remotes/elsewhere/develop",
                    fx.target_head(third.root)], cwd=third.root, check=True,
                   capture_output=True)
    # the real branch_remote aims at the remote develop's upstream names
    subprocess.run(["git", "config", "branch.develop.remote", "elsewhere"],
                   cwd=third.root, check=True, capture_output=True)
    # the chosen answer, which the repository now really agrees with
    fp.remote_choice(monkeypatch, remote="elsewhere")
    out = _work(third)
    assert out["state"] == "refused"
    # the address without credentials, and github.com, are named (P5)
    assert "github.com" in out["error"]
    assert "tally.git" in out["error"] and "jane" not in out["error"]
    assert "pw" not in out["error"]

    fourth = fp.deliverable_pr(tmp_path / "d", monkeypatch, strategy="rebase")
    fp.remote_choice(monkeypatch)
    out = _work(fourth)
    assert out["state"] == "refused"
    assert out["error"] == (
        'delivery.merge_strategy = "rebase" delivers commits without the trailer: '
        'use "squash" or "merge"'
    )

    # another foreign strategy is pr mode's own row 5 (WR-delivery-pr-C1-6)
    sixth = fp.deliverable_pr(tmp_path / "f", monkeypatch, strategy="fast-forward")
    fp.remote_choice(monkeypatch)
    out = _work(sixth)
    assert out["state"] == "refused"
    assert out["error"] == (
        'delivery.merge_strategy = "fast-forward" is not built for pr delivery: '
        'use "squash" or "merge"'
    )

    fifth = fp.deliverable_pr(tmp_path / "e", monkeypatch)
    fp.remote_choice(monkeypatch)
    stranger = fx.commit_on_target(fifth.root, "src/stranger.txt", "x\n",
                                   "a stranger's commit")
    from vsdd.state.cycles import closure_update

    def set_pushed(record):
        record.setdefault("delivery", {})["pushed"] = stranger

    closure_update(fifth.root, fifth.cycle, "story", fifth.story, set_pushed)
    out = _work(fifth)
    assert out["state"] == "refused"
    assert out["error"] == (
        f"story/{fifth.story} at {fifth.head[:12]} lacks the pushed head "
        f"{stranger[:12]}: put the pushed commits back"
    )


def test_refusals_p10_not_on_the_stack(tmp_path, monkeypatch):
    """D10's 'not on the stack' row (5.1): ``vsdd.state.remotes`` cannot be
    imported, so pr mode answers P4b with 'the remote of <target> cannot be
    read', ``chosen_remote_name`` answers empty, and nothing reaches the bare
    remote (widen-delivery-pr-r4-C1-1)."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    # the fixture has initialised the project; from here the promise's module
    # is unimportable — None in sys.modules halts its import (ImportError)
    monkeypatch.setitem(sys.modules, "vsdd.state.remotes", None)
    assert pr.chosen_remote_name(world.root, "develop") == ""
    out = _work(world)
    assert out["state"] == "refused", out["error"]
    assert out["error"] == "the remote of develop cannot be read"
    shown = subprocess.run(
        ["git", "-C", str(world.bare), "for-each-ref",
         f"refs/heads/story/{world.story}"],
        capture_output=True, text=True, check=True).stdout.strip()
    assert shown == ""


def test_refusals_at_the_pull(tmp_path, monkeypatch):
    """P15 and P16: closed at this head; merged at another head. Nothing is
    pushed or merged on the target by the refused row, and the same project
    reaches ``merged`` with the reason absent (plan section 7)."""
    world = fp.deliverable_pr(tmp_path / "p15", monkeypatch)
    fp.remote_choice(monkeypatch)
    _push_story(world, world.head)
    _open_pull(world, with_trailer=True)
    before_target = _remote_develop(world)
    control.force(world.state_dir, number=1, state="CLOSED")
    out = _work(world)
    assert out["state"] == "refused"
    assert out["error"] == (
        "https://github.com/acme/tally/pull/1 was closed unmerged at "
        f"{world.head[:12]}: reopen it"
    )
    # the remote's target branch is what pr mode moves: untouched, and the
    # story branch on the remote stays at the pushed head
    assert _remote_develop(world) == before_target
    assert _pushed_head_of(world) == world.head
    # the reason absent, the same shape of project merges
    whole = fp.deliverable_pr(tmp_path / "p15-open", monkeypatch)
    fp.remote_choice(monkeypatch)
    _push_story(whole, whole.head)
    _open_pull(whole, with_trailer=True)
    _pass_checks(whole)
    assert _work(whole)["state"] == "merged"

    world2 = fp.deliverable_pr(tmp_path / "p16", monkeypatch)
    fp.remote_choice(monkeypatch)
    _push_story(world2, world2.head)
    _open_pull(world2, with_trailer=True)
    before = _remote_develop(world2)
    # the pull request's head is another commit: the remote branch moved to a
    # sibling and the host merged there — at a merge commit of its own
    sibling = _sibling_head(world2)
    merged_commit = _commit_of(world2, sibling)
    control.force(world2.state_dir, number=1, state="MERGED", merged=merged_commit,
                  head=sibling)
    # A2 (D1): the sibling is brought in first, and the run answers conflict
    out = _work(world2)
    assert out["state"] == "conflict"
    assert _remote_develop(world2) == before
    # the next delivery adopts the merge by D5, which the fetched target
    # does not hold: refused, and nothing moved on the target
    out = _work(world2)
    assert out["state"] == "refused", out
    # M-LANDED names the merge commit, the target and the remote
    assert merged_commit[:12] in out["error"]
    assert "develop on up does not hold" in out["error"]
    assert _remote_develop(world2) == before


def _pushed_head_of(world) -> str:
    """The story branch as the remote holds it."""
    return subprocess.run(
        ["git", "-C", str(world.bare), "rev-parse", f"refs/heads/story/{world.story}"],
        capture_output=True, text=True, check=True).stdout.strip()


def test_refusals_after_the_pull_request(tmp_path, monkeypatch):
    """3.1 as one rule (WR-delivery-pr-17, r3-C1-2): once the pull request is
    known, every refusal carries its link — the one the call read from the
    host when the closure's write of it fails, else the closure's
    ``delivery.pr``; answers given before ``pr`` mode runs (row 3, a gone
    worktree) take the closure's link in the work function. One table of
    preconditions, each bringing about one refusal after a pull request
    exists, each asserting its own text."""
    markers = {
        "dirty": "uncommitted changes in",
        "red": "no passing red or re-freeze record",
        "green": "green evidence does not cover the head",
        "mode_switched": "uncommitted changes in",
        "closed": "was closed unmerged at",
        "host_merge_refused": "the host did not merge",
        "push_not_taken": "was not taken",
        "push_unknown": "is unknown",
        "worktree_removed": "is gone; admit the story again",
        "pr_write_failed": "lacks the line",
    }
    for row, marker in markers.items():
        world = fp.deliverable_pr(tmp_path / f"pr-{row}", monkeypatch)
        fp.remote_choice(monkeypatch)
        _push_story(world, world.head)
        _open_pull(world, with_trailer=row != "pr_write_failed")
        if row == "pr_write_failed":
            real_update = pr._delivery_update

            def broken_update(root, story, fields, log=None, _real=real_update):
                if "pr" in fields:  # the closure's write of the link fails
                    return "the store refused the write"
                return _real(root, story, fields, log=log)

            monkeypatch.setattr(pr, "_delivery_update", broken_update)
        control.set_checks(world.state_dir, {"1": [fp.one_check("fail")]})
        first = _work(world)
        if row == "pr_write_failed":
            # the body never had the trailer: the first call itself refuses
            # at P14, its link the call's own host read, though the closure
            # never took it
            assert first["state"] == "refused", (row, first)
            assert markers[row] in first["error"], (row, first["error"])
            assert first["pr"] == fp.pull_link(1), (row, first)
            assert not (fx.closure_of(world.root, world.story)["delivery"]
                        .get("pr")), row
            continue
        assert first["state"] == "ci_failed", (row, first)
        link = fx.closure_of(world.root, world.story)["delivery"]["pr"]
        assert link == fp.pull_link(1), row

        out = _refuse_by_row(world, row, monkeypatch)
        assert out["state"] == "refused", (row, out)
        assert marker in out["error"], (row, out["error"])
        if row == "mode_switched":
            # r3-C2-1: a call that ran in local mode takes no link
            assert out["pr"] == "", (row, out)
        else:
            assert out["pr"] == link, (row, out)


def _refuse_by_row(world, row: str, monkeypatch):
    """Apply one precondition and run the delivery it refuses."""
    if row == "dirty":
        (world.tree / "junk.txt").write_text("dirty\n", encoding="utf-8")
    elif row == "mode_switched":
        _repo.set_keys(world.root, "delivery", mode="local")
        (world.tree / "junk.txt").write_text("dirty\n", encoding="utf-8")
    elif row == "red":
        from vsdd.state.gate_evidence import evidence_dir

        for record in Path(evidence_dir(world.root, world.story)).glob("red.*"):
            record.unlink()
    elif row == "green":
        from vsdd.state.gate_evidence import evidence_dir

        for record in Path(evidence_dir(world.root, world.story)).glob("green.*"):
            record.unlink()
    elif row == "needs_person":
        (world.tree / ".github" / "workflows").mkdir(parents=True, exist_ok=True)
        (world.tree / ".github" / "workflows" / "story.yml").write_text("ci: x\n",
                                                                       encoding="utf-8")
        subprocess.run(["git", "add", "-A"], cwd=world.tree, check=True)
        subprocess.run(["git", "commit", "-qm", "a protected path"],
                       cwd=world.tree, check=True, capture_output=True)
        fx.refresh(world.root, world.story)  # the gates cover the new head (r3-C1-2)
    elif row == "worktree_removed":
        import shutil

        shutil.rmtree(world.root / ".worktrees" / world.story)
    elif row == "closed":
        control.force(world.state_dir, number=1, state="CLOSED")
    elif row == "host_merge_refused":
        control.set_checks(world.state_dir, {"1": [fp.one_check("pass")]})
        control.fail(world.state_dir, ["pr", "merge", "--match-head-commit"], 1,
                     "the remote refused: required status checks have not passed")
    elif row in ("push_not_taken", "push_unknown"):
        # the forms' push: the target moved, the merge form runs, and the
        # push of the merged-in head is not taken, or its fate unknown
        control.set_checks(world.state_dir, {"1": [fp.one_check("pass")]})
        control.pin_next(world.state_dir, "conflicting")
        fx.commit_on_target(world.root, "src/module.py", "\ntarget change\n",
                            "target side")
        _git_push(world)
        from vsdd.state.cycles import closure_update

        closure_update(world.root, world.cycle, "story", world.story,
                       lambda record: record.setdefault("delivery", {})
                       .update({"hand_commits": [{"commit": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "author": "Te Ammate <t@example.com>"}]}))
        from vsdd.delivery import remote

        if row == "push_not_taken":
            monkeypatch.setattr(remote, "push", lambda *a, **kw:
                                (remote.NOT_TAKEN, "a teammate's commit is there"))
        else:
            def unknown(*a, **kw):
                raise remote.RemoteError("the connection dropped")
            monkeypatch.setattr(remote, "push", unknown)
    return _work(world)


def _commit_of(world, parent: str) -> str:
    """A commit of the story's tree over ``parent``, as a squash merge makes."""
    made = subprocess.run(
        ["git", "-C", str(world.bare), "-c", "user.name=t", "-c", "user.email=t@t",
         "commit-tree", f"{parent}^{{tree}}", "-p", _remote_develop(world)],
        capture_output=True, text=True, check=True)
    return made.stdout.strip()


def test_trailer_remedy(tmp_path, monkeypatch):
    """P14 and its remedy: the body gains the trailer line, the next call
    merges (3.2's remedies run as tests)."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    _pass_checks(world)
    _push_story(world, world.head)
    _open_pull(world, with_trailer=False)
    out = _work(world)
    assert out["state"] == "refused"
    assert out["error"] == (
        'https://github.com/acme/tally/pull/1 lacks the line '
        f'"Factory-Story: {world.story}": add it to the body, '
        "or close the pull request"
    )
    control.set_body(world.state_dir, 1, f"a body\n\nFactory-Story: {world.story}\n")
    out = _work(world)
    assert out["state"] == "merged", out["error"]


def test_host_refuses(tmp_path, monkeypatch):
    """P19a: the host did not merge; its last line is the error."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    _pass_checks(world)
    control.fail(world.state_dir, ["pr", "merge", "--match-head-commit"], 1,
                 "the remote refused: required status checks have not passed")
    out = _work(world)
    assert out["state"] == "refused"
    assert out["error"] == (
        "the host did not merge https://github.com/acme/tally/pull/1: "
        "the remote refused: required status checks have not passed"
    )


def test_host_queues(tmp_path, monkeypatch):
    """P19b as the state `queued` (A5, D6): the host accepted and has not
    merged; nothing waits for a person, and the remedy is running the story
    again, which adopts the host's merge."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    _pass_checks(world)
    control.fail(world.state_dir, ["pr", "merge", "--match-head-commit"], 0, "")
    out = _work(world)
    assert out["state"] == "queued", out
    assert out["ok"] is True
    assert out["pr"] == "https://github.com/acme/tally/pull/1"
    assert out["reviewed_sha"] == world.head
    assert "run the story again" in out["detail"]
    # the remedy: only the merge failure is cleared — the pull request the
    # host queued stays — and the story runs again, adopts the merge, merges
    control.clear_fails(world.state_dir)
    _pass_checks(world)
    out = _work(world)
    assert out["state"] == "merged", out["error"]
    # the delivery that finishes what the host queued records the host as
    # the merger (3.6, WR-team-delivery-a-7)
    delivery = fx.closure_of(world.root, world.story).get("delivery") or {}
    assert delivery["merged_by"]["how"] == "host", delivery
    created = [one for one in fp.event_log(world.root) if one["type"] == "pr.created"]
    assert len(created) == 1, created
    assert created[0]["url"] == "https://github.com/acme/tally/pull/1"
    # D6: the queued run opened no merge decision; the story's run ends
    # `partial` at the script (tw:queued). Here: the delivery was recorded.
    delivery = fx.closure_of(world.root, world.story).get("delivery") or {}
    assert delivery.get("merged_sha"), delivery


def test_merged_elsewhere(tmp_path, monkeypatch):
    """P16 as a state of the world: the host, or a person, merged the pull
    request at another head (nothing on the target moved)."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    _push_story(world, world.head)
    _open_pull(world, with_trailer=True)
    before = _remote_develop(world)
    sibling = _sibling_head(world)
    control.force(world.state_dir, number=1, state="MERGED", merged=sibling,
                  head=sibling)
    out = _work(world)
    assert out["state"] == "conflict", out
    assert _remote_develop(world) == before
    out = _work(world)
    assert out["state"] == "refused", out
    assert sibling[:12] in out["error"]
    assert _remote_develop(world) == before


# ------------------------------------------------------------------ rows ---


def _row_of(error: str) -> str:
    if "merge_strategy" in error:
        return "strategy"
    if "uncommitted changes" in error:
        return "dirty"
    if "red or re-freeze" in error:
        return "red"
    if "green evidence" in error:
        return "green"
    if "converged review verdict" in error:
        return "verdict"
    return "?"


def _break(world, row: str) -> None:
    """Make exactly one precondition fail, by its row name."""
    if row == "dirty":
        (world.tree / "junk.txt").write_text("dirty\n", encoding="utf-8")
    elif row == "mode_switched":
        _repo.set_keys(world.root, "delivery", mode="local")
        (world.tree / "junk.txt").write_text("dirty\n", encoding="utf-8")
    elif row == "red":
        from vsdd.state.gate_evidence import evidence_dir

        for record in Path(evidence_dir(world.root, world.story)).glob("red.*"):
            record.unlink()
    elif row == "green":
        from vsdd.state.gate_evidence import evidence_dir

        for record in Path(evidence_dir(world.root, world.story)).glob("green.*"):
            record.unlink()
    elif row == "verdict":
        fx.set_verdict_outcome(world.root, world.story, "failed", "no_result")
    elif row == "strategy":
        _repo.set_keys(world.root, "delivery", merge_strategy="rebase")


def test_row_tie(tmp_path, monkeypatch):
    """The row order exists twice (section 4): driven through one table of
    failing preconditions, ``_after_run``'s local path and ``pr.deliver`` name
    the same first row."""
    table = [
        ("strategy", "dirty"),
        ("dirty", "red"),
        ("red", "green"),
        ("green", "verdict"),
    ]
    for first, second in table:
        world = fp.deliverable_pr(tmp_path / f"pr-{first}-{second}", monkeypatch)
        fp.remote_choice(monkeypatch)
        _break(world, second)
        _break(world, first)
        pr_out = _work(world)
        assert pr_out["state"] == "refused", (first, second, pr_out["error"])

        local_world = fp.deliverable_pr(tmp_path / f"lo-{first}-{second}", monkeypatch)
        _repo.set_keys(local_world.root, "delivery", mode="local")
        _break(local_world, second)
        _break(local_world, first)
        local_out = _work(local_world)
        assert local_out["state"] == "refused"
        assert _row_of(pr_out["error"]) == _row_of(local_out["error"]) == first, (
            first, second, pr_out["error"], local_out["error"])


# ------------------------------------------------------------ kills, lock ---


def test_kill_points(tmp_path, monkeypatch):
    """5.2: killed after each write, the next call finishes; one merge commit
    on the target and one ``pr.merged`` event of the delivery."""
    points = ["pushed", "pushed_recorded", "open_pull", "created", "host_merge",
              "host_merged", "fetched", "recorded"]
    for point in points:
        world = fp.deliverable_pr(tmp_path / f"kill-{point}", monkeypatch)
        fp.remote_choice(monkeypatch)
        _pass_checks(world)

        def raiser(name, _point=point):
            if name == _point:
                raise RuntimeError(f"killed at {name}")

        monkeypatch.setattr(pr.local, "_point", raiser)
        with pytest.raises(RuntimeError):
            _work(world)
        monkeypatch.setattr(pr.local, "_point", lambda name: None)
        out = _work(world)
        assert out["state"] == "merged", (point, out["error"])
        merged = [one for one in fp.event_log(world.root) if one["type"] == "pr.merged"]
        assert len(merged) == 1, point
        assert merged[0]["head"] == out["merged_sha"]
        # exactly one pr.created, naming the link (WR-delivery-pr-5): the
        # adoption of the open pull request repairs a lost event and never
        # writes a second one
        created = [one for one in fp.event_log(world.root) if one["type"] == "pr.created"]
        assert len(created) == 1, (point, created)
        assert created[0]["url"] == out["pr"], point
        old_head = subprocess.run(
            ["git", "rev-parse", f"{world.head}~1" if world.head else "HEAD"],
            cwd=world.root, capture_output=True, text=True).stdout.strip()
        _ = old_head
        revs = subprocess.run(["git", "rev-list", f"{ns_base(world)}..refs/remotes/up/develop"],
                              cwd=world.root, capture_output=True,
                              text=True).stdout.splitlines()
        assert len(revs) == 1, (point, revs)


def test_p20_after_a_host_merge_kill(tmp_path, monkeypatch):
    """P20: the host merged, the target could not be fetched; the refusal,
    then the fetched record (5.2's last resort)."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    _pass_checks(world)

    def raiser(name):
        if name == "host_merged":
            raise RuntimeError("killed at the host's merge")

    monkeypatch.setattr(pr.local, "_point", raiser)
    with pytest.raises(RuntimeError):
        _work(world)
    monkeypatch.setattr(pr.local, "_point", lambda name: None)

    # the bare repository is out of reach: the adoption cannot fetch the target
    aside = world.bare.with_suffix(".aside")
    world.bare.rename(aside)
    out = _work(world)
    assert out["state"] == "refused", out["error"]
    assert "is merged as" in out["error"] and "could not be fetched" in out["error"]
    aside.rename(world.bare)
    out = _work(world)
    assert out["state"] == "merged", out["error"]


def test_lock_span(tmp_path, monkeypatch):
    """D6: the lock is not held across the CI wait — a second delivery, in
    another process (the store lock would re-enter within one process,
    WR-delivery-pr-10), merges while the first waits, and the first adopts
    the merged pull request and answers ``merged`` once."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    control.set_checks(world.state_dir, {"1": [fp.one_check("pending")]})
    inner = {"done": False}

    def while_waiting(_seconds):
        if not inner["done"]:
            inner["done"] = True
            control.set_checks(world.state_dir, {"1": [fp.one_check("pass")]})
            from tests.unit.test_delivery_pr_cmd import _env, plugin_copy

            launch = plugin_copy(tmp_path) / "launch.sh"
            from tests.unit import story_ready
            done = subprocess.run(
                ["sh", str(launch), "cli", "-C", str(world.root), "story", "deliver",
                 "--story", world.story, "--run", world.run, "--json"],
                cwd=world.root, capture_output=True, text=True,
                env={**_env(tmp_path), "HOME": str(tmp_path),
                     "VSDD_CALLER": story_ready.write_caller(world.root)},
            )
            assert done.returncode == 0, done.stderr
            payload = json.loads(done.stdout.strip().splitlines()[-1])
            assert payload["state"] == "merged", payload

    monkeypatch.setattr(pr, "_sleep", while_waiting)
    out = _work(world)
    assert out["state"] == "merged", out["error"]
    assert inner["done"]
    merged = [one for one in fp.event_log(world.root) if one["type"] == "pr.merged"]
    assert len(merged) == 1


def test_odd_names(tmp_path, monkeypatch):
    """5.1: a title with quotes, non-ASCII and over 200 characters is one
    argument, cut; a remote of another name serves."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    _pass_checks(world)
    long_title = 'a "quoted" tale — über alles, ' + "x" * 300
    _set_title(world, long_title)
    out = _work(world)
    assert out["state"] == "merged", out["error"]
    creates = [one for one in control.calls(world.state_dir)
               if one["argv"][:2] == ["pr", "create"]]
    assert creates, "the double logged no create call"
    argv = creates[0]["argv"]
    cut = argv[argv.index("--title") + 1]
    assert len(cut) == 200, len(cut)
    assert '"' in cut and "ü" in cut

    # a remote of another name, at the same address: the module serves it
    other = fp.deliverable_pr(tmp_path / "team-remote", monkeypatch)
    subprocess.run(["git", "remote", "add", "team", other.address], cwd=other.root,
                   check=True, capture_output=True)
    subprocess.run(["git", "fetch", "-q", "team"], cwd=other.root, check=True,
                   capture_output=True)
    subprocess.run(["git", "branch", "-u", "team/develop", "develop"], cwd=other.root,
                   check=True, capture_output=True)
    fp.remote_choice(monkeypatch, remote="team")
    _pass_checks(other)
    out = _work(other)
    assert out["state"] == "merged", out["error"]


def _set_title(world, text: str) -> None:
    from tests.unit import delivery_fixtures as _fx

    _fx._set_frontmatter(world.root, world.story, "title", text)
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=world.tree,
                          capture_output=True, text=True).stdout.strip()
    _ = head  # the title lives in the story file, not in a commit

def ns_base(world) -> str:
    """The target's head before the delivery: the base the story grew from."""
    from tests.unit import delivery_fixtures as _fx

    return _fx.base_of(world.root, world.story)

def _sibling_head(world) -> str:
    """A sibling of the story's head, as a push from another clone makes it:
    the remote branch is moved to it, so the pull request's live head follows."""
    made = subprocess.run(
        ["git", "-C", str(world.bare), "-c", "user.name=t", "-c", "user.email=t@t",
         "commit-tree", f"{world.head}^{{tree}}", "-p", world.head],
        capture_output=True, text=True, check=True)
    sibling = made.stdout.strip()
    subprocess.run(["git", "-C", str(world.bare), "update-ref",
                    f"refs/heads/story/{world.story}", sibling],
                   check=True, capture_output=True)
    return sibling


def _remote_develop(world) -> str:
    """The target branch as the remote holds it (pr mode's one target)."""
    return subprocess.run(
        ["git", "-C", str(world.bare), "rev-parse", "develop"],
        capture_output=True, text=True, check=True).stdout.strip()


# --------------------------------------------- the remote target, and the head ---


def test_row11_remote_target(tmp_path, monkeypatch):
    """Row 11 in pr mode reads the fetched target by commit id (D1,
    WR-delivery-pr-1): the teammate's `.github` change on the remote, merged
    into the story branch while the local target lags, must not read as the
    story's own file — the delivery merges; the story's own `.github` change
    still needs a person."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    base = fx.base_of(world.root, world.story)
    # a teammate's .github change lands on the remote; the local target lags
    fx.commit_on_target(world.root, ".github/workflows/ci.yml",
                        "ci: the teammate's chore\n", "the ci chore")
    subprocess.run(["git", "push", "-q", "up", "develop"], cwd=world.root, check=True,
                   capture_output=True)
    subprocess.run(["git", "update-ref", "refs/heads/develop", base],
                   cwd=world.root, check=True, capture_output=True)
    # the story branch takes the teammate's commit in: a real merge, so the
    # story's own file list stays its own
    subprocess.run(["git", "fetch", "-q", "up"], cwd=world.root, check=True,
                   capture_output=True)
    subprocess.run(["git", "merge", "-q", "--no-edit", "refs/remotes/up/develop"],
                   cwd=world.tree, check=True, capture_output=True)
    fx.refresh(world.root, world.story)
    fp.remote_choice(monkeypatch)
    _pass_checks(world)
    out = _work(world)
    assert out["state"] == "merged", out["error"]

    # the story's own .github change is row 11's needs-person
    own = fp.deliverable_pr(tmp_path / "own", monkeypatch)
    fp.remote_choice(monkeypatch)
    subprocess.run(["git", "commit", "--allow-empty", "-qm", "another"], cwd=own.tree,
                   check=True)
    (own.tree / ".github" / "workflows").mkdir(parents=True, exist_ok=True)
    (own.tree / ".github" / "workflows" / "story.yml").write_text("ci: story\n",
                                                                  encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=own.tree, check=True)
    subprocess.run(["git", "commit", "-qm", "the story adds a workflow"], cwd=own.tree,
                   check=True)
    fx.refresh(own.root, own.story)
    _pass_checks(own)
    out = _work(own)
    # a wait, not a refusal (3.7, WR-delivery-governed-17): the need is
    # answered by a person at the merge, under the lock
    assert out["state"] == "awaiting_merge", out.get("error")
    assert out["needs_person"] == "protected_path"


def _empty_commit(world, message: str) -> str:
    """A person's empty commit on the story branch while CI runs: the patch
    the gates covered stands, the head does not (WR-C1-1)."""
    made = subprocess.run(["git", "commit", "--allow-empty", "-qm", message],
                          cwd=world.tree, capture_output=True, text=True)
    assert made.returncode == 0, made.stderr
    return _person_tip(world)


def _mover(world, monkeypatch, plan: dict) -> dict:
    """The sleep hook of the CI wait, acting by the count of its fires:
    ``plan[n]`` runs on the nth poll break — a commit, or the checks pass.
    The commits' heads are kept in ``seen["persons"]``: the delivery removes
    the worktree once it merges."""
    seen = {"n": 0, "persons": []}

    def while_waiting(_seconds):
        seen["n"] += 1
        act = plan.get(seen["n"])
        if act == "commit":
            seen["persons"].append(_empty_commit(
                world, f"a person's commit {seen['n']}"))
        elif act == "pass":
            _pass_checks(world)

    monkeypatch.setattr(pr, "_sleep", while_waiting)
    monkeypatch.setattr(pr, "_clock", lambda: seen["n"] * 15.0)
    return seen


def test_head_moved_during_wait(tmp_path, monkeypatch):
    """D6's head test of S4 D4, under the lock (WR-delivery-pr-6, WR-C1-1):
    a commit made during the CI wait sends the rows once more from row 1 at
    the moved head — the delivery merges there, with the host's
    ``--match-head-commit`` naming the person's commit, in one merge."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    control.set_checks(world.state_dir, {"1": [fp.one_check("pending")]})
    # the first wait's poll break commits and passes the checks; the retry
    # pass polls a passing, mergeable pull request and merges at once
    seen = _mover(world, monkeypatch, {1: "commit", 2: "pass"})

    out = _work(world)
    assert out["state"] == "merged", out["error"]
    person = seen["persons"][0]
    # one merge, at the person's commit: the rows re-ran and pushed it first
    merges = [one for one in control.calls(world.state_dir)
              if one["argv"][:2] == ["pr", "merge"]]
    assert len(merges) == 1, merges
    assert merges[0]["argv"][merges[0]["argv"].index("--match-head-commit") + 1] \
        == person
    assert out["reviewed_sha"] == person


def test_head_moved_twice_refuses_with_the_link(tmp_path, monkeypatch):
    """D6, the second move (WR-C1-1): the rows ran once more after the first
    move; a second commit of the person's before the head test is refused as
    moved — the rows have had their second chance — and the refusal carries
    the pull request's link (3.1)."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    control.set_checks(world.state_dir, {"1": [fp.one_check("pending")]})
    _mover(world, monkeypatch, {1: "commit", 2: "pass"})
    # the second move lands in the retry pass, after its push recorded: the
    # head the rows passed is no longer the tip the head test meets
    pushes = {"n": 0}

    def second_move(name):
        if name == "pushed_recorded":
            pushes["n"] += 1
            if pushes["n"] == 2:
                _empty_commit(world, "a person's second commit")

    monkeypatch.setattr(pr.local, "_point", second_move)
    before = _remote_develop(world)

    out = _work(world)
    assert out["state"] == "refused", out
    assert f"story/{world.story} moved twice during delivery" in out["error"], out
    assert out["pr"] == "https://github.com/acme/tally/pull/1", out
    # nothing merged: the target never moved
    assert _remote_develop(world) == before
    assert not [one for one in control.calls(world.state_dir)
                if one["argv"][:2] == ["pr", "merge"]]


def _person_tip(world) -> str:
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=world.tree,
                          capture_output=True, text=True, check=True).stdout.strip()


# --------------------------------------------------------------- 5.1's odd cases ---


def test_pr_uses_no_underscore_attribute_of_deliver():
    """UNIT-TEMPLATE [K8] (WR-delivery-pr-C2-2): ``pr.py`` crosses into the
    deliver module by its public names alone — the retry sentinel it returns
    is ``deliver.AGAIN``, never an underscore name of that module."""
    import ast
    import inspect

    from vsdd.delivery import deliver as deliver_mod

    source = Path(inspect.getsourcefile(pr)).read_text(encoding="utf-8")
    hidden = {name for name in dir(deliver_mod)
              if name.startswith("_") and not name.startswith("__")}
    used = {node.attr for node in ast.walk(ast.parse(source))
            if isinstance(node, ast.Attribute) and node.attr in hidden}
    assert not used, used


def test_title_and_upstream_shapes(tmp_path, monkeypatch):
    """5.1: a title with a newline is one argument, cut; a remote whose name
    carries a slash still delivers; an upstream on another ref is refused P4b
    (5.1 row 2, team-core's other_ref; WR-delivery-pr-18)."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    _pass_checks(world)
    # 5.1's "a title with a newline": the title reaches the host call as one
    # argument — the shell joining in the host module quotes it, the double's
    # argv keeps it whole, and it is cut at 200 characters
    from vsdd.delivery import deliver as deliver_mod

    monkeypatch.setattr(
        deliver_mod, "title",
        lambda root, story: "a title\nwith a newline and quotes — über, "
                            + "y" * 300,
    )
    out = _work(world)
    assert out["state"] == "merged", out["error"]
    creates = [one for one in control.calls(world.state_dir)
               if one["argv"][:2] == ["pr", "create"]]
    argv = creates[0]["argv"]
    assert argv.count("--title") == 1, argv
    cut = argv[argv.index("--title") + 1]
    assert len(cut) == 200, len(cut)
    assert "\n" in cut and "ü" in cut, cut

    # a remote whose name carries a slash, at the same address: the module
    # serves it and the delivery merges (5.1's odd names)
    slashed = fp.deliverable_pr(tmp_path / "slashed", monkeypatch)
    subprocess.run(["git", "remote", "add", "team/up", slashed.address],
                   cwd=slashed.root, check=True, capture_output=True)
    subprocess.run(["git", "fetch", "-q", "team/up"], cwd=slashed.root, check=True,
                   capture_output=True)
    subprocess.run(["git", "branch", "-u", "team/up/develop", "develop"],
                   cwd=slashed.root, check=True, capture_output=True)
    fp.remote_choice(monkeypatch, remote="team/up")
    _pass_checks(slashed)
    out = _work(slashed)
    assert out["state"] == "merged", out["error"]

    # an upstream on another ref (5.1 row 2): remote ``team``, upstream
    # ``team/up`` — team-core answers other_ref, which is P4b
    other = fp.deliverable_pr(tmp_path / "team-remote", monkeypatch)
    subprocess.run(["git", "remote", "add", "team", other.address], cwd=other.root,
                   check=True, capture_output=True)
    subprocess.run(["git", "push", "-q", "team", "develop:up"], cwd=other.root,
                   check=True, capture_output=True)
    subprocess.run(["git", "fetch", "-q", "team"], cwd=other.root, check=True,
                   capture_output=True)
    subprocess.run(["git", "branch", "-u", "team/up", "develop"], cwd=other.root,
                   check=True, capture_output=True)
    fp.remote_choice(monkeypatch, remote="team")
    from vsdd.state.remotes import branch_remote

    choice = branch_remote(other.root, "develop")
    assert not choice.ok and choice.status == "other_ref"
    out = _work(other)
    assert out["state"] == "refused", out["error"]
    # P4b answers the real module's message, remedy included
    # (STACK-delivery-pr-2)
    assert out["error"] == (
        "branch develop's upstream merge ref is refs/heads/up, not its own "
        "name (the git config runs in your own terminal): "
        "run git config branch.develop.merge refs/heads/develop"
    )


def test_host_absent_or_logged_out(tmp_path, monkeypatch):
    """P12 (5.1): ``gh`` missing or logged out is refused with the fix named
    (WR-delivery-pr-18)."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    # a path with no gh anywhere on it (the double is left off): git, and
    # what git starts (sh), on links of the test's own -- a PATH that cannot
    # hold gh on any machine, where the bare system floor holds ubuntu's gh
    monkeypatch.setenv("PATH", with_tools(["git", "sh"]))
    out = _work(world)
    assert out["state"] == "refused", out["error"]
    assert "gh is not on PATH" in out["error"]

    monkeypatch.setenv("PATH", f"{fp.DOUBLE_DIR}{os.pathsep}/usr/bin:/bin")
    world2 = fp.deliverable_pr(tmp_path / "logout", monkeypatch)
    fp.remote_choice(monkeypatch)
    control.fail(world2.state_dir, ["pr", "list"], 4, "gh is not logged in")
    out = _work(world2)
    assert out["state"] == "refused", out["error"]
    assert "gh is not logged in" in out["error"]
    assert "gh auth login" in out["error"]


def test_pending_remedy(tmp_path, monkeypatch):
    """P17b's remedy runs as a test (3.2, WR-delivery-pr-18): the deadline
    reached with the checks pending refuses; with the checks passing, the
    story runs again and merges."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    _repo.set_keys(world.root, "delivery", ci_wait_minutes=1)
    control.set_checks(world.state_dir, {"1": [fp.one_check("pending")]})
    state = {"t": 0.0}

    def fake_clock():
        return state["t"]

    def fake_sleep(seconds):
        state["t"] = state["t"] + seconds

    monkeypatch.setattr(pr, "_clock", fake_clock)
    monkeypatch.setattr(pr, "_sleep", fake_sleep)
    out = _work(world)
    assert out["state"] == "refused", out["error"]
    assert "run the story again" in out["error"]
    assert out["pr"].endswith("/pull/1")

    control.set_checks(world.state_dir, {"1": [fp.one_check("pass")]})
    out = _work(world)
    assert out["state"] == "merged", out["error"]


def test_path_shapes_on_every_path(tmp_path, monkeypatch):
    """3.1's paths through the work function: ``ci_failed``, ``conflict``,
    ``review_stale`` and the ``""`` row beside ``test_path_table``'s two
    (WR-delivery-pr-2, WR-delivery-pr-18)."""
    # ci_failed
    failed = fp.deliverable_pr(tmp_path / "ci", monkeypatch)
    fp.remote_choice(monkeypatch)
    _push_story(failed, failed.head)
    _open_pull(failed, with_trailer=True)
    control.set_checks(failed.state_dir, {"1": [fp.one_check("fail")]})
    out = _work(failed)
    _validate(out)
    assert out["state"] == "ci_failed" and out["ok"] is True

    # conflict: the merge form of D8, with the host's word pinned
    conflict = fp.deliverable_pr(tmp_path / "conflict", monkeypatch)
    fp.remote_choice(monkeypatch)
    fx.commit_on_target(conflict.root, "src/module.py", "\ntarget change\n", "target")
    _git_push(conflict)
    subprocess.run(["git", "commit", "--allow-empty", "-qm", "another"],
                   cwd=conflict.tree, check=True)
    from vsdd.state.cycles import closure_update

    closure_update(conflict.root, conflict.cycle, "story", conflict.story,
                   lambda record: record.setdefault("delivery", {})
                   .update({"hand_commits": [{"commit": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "author": "Te Ammate <t@example.com>"}]}))
    fp.red_by_patch(monkeypatch)
    control.set_checks(conflict.state_dir, {"1": [fp.one_check("pass")]})
    out = _work(conflict)
    _validate(out)
    assert out["state"] == "conflict", out["error"]
    assert out["reviewed_sha"] and out["pr"], out
    closure = fx.closure_of(conflict.root, conflict.story)
    assert out["reviewed_sha"] == (closure.get("verdict") or {}).get("head", "")

    # review_stale: the rebased head is the worktree's tip, the verdict is at
    # its ancestor; the link the closure holds travels with the answer
    stale = fp.deliverable_pr(tmp_path / "stale", monkeypatch)
    fp.remote_choice(monkeypatch)
    fx.commit_on_target(stale.root, "docs/target-note.md", "the target moved\n", "t")
    _git_push(stale)
    _git(stale, "fetch", "-q", "up")
    subprocess.run(["git", "checkout", "-q", "--detach", stale.head], cwd=stale.tree,
                   check=True)
    subprocess.run(["git", "-C", str(stale.tree), "merge", "--no-ff", "-q",
                    "-m", "brought in", "refs/remotes/up/develop"], check=True,
                   capture_output=True)
    merged = subprocess.run(["git", "rev-parse", "HEAD"], cwd=stale.tree,
                            capture_output=True, text=True, check=True).stdout.strip()
    subprocess.run(["git", "update-ref", f"refs/heads/story/{stale.story}", merged],
                   cwd=stale.root, check=True, capture_output=True)
    # the worktree rides the branch again, at the merged head
    subprocess.run(["git", "checkout", "-q", f"story/{stale.story}"],
                   cwd=stale.tree, check=True, capture_output=True)
    closure_update(stale.root, stale.cycle, "story", stale.story,
                   lambda record: record.setdefault("delivery", {}).update({
                       "rebased": {"from": stale.head, "to": merged,
                                   "base": stale.head, "onto": stale.head},
                       "pr": "https://github.com/acme/tally/pull/9"}))
    # the gates re-run at the merged head; the verdict stays at its ancestor
    fx.refresh(stale.root, stale.story)
    fx.verdict_head(stale.root, stale.story, stale.head)
    out = _work(stale)
    _validate(out)
    assert out["state"] == "review_stale", out["error"]
    assert out["reviewed_sha"] == stale.head
    assert out["pr"] == "https://github.com/acme/tally/pull/9"

    # the "" row: a defect raises to the job layer, which answers it
    broken = fp.deliverable_pr(tmp_path / "broken", monkeypatch)
    fp.remote_choice(monkeypatch)

    def defective(runner, repo, number):
        raise ValueError("the host answered nonsense")

    monkeypatch.setattr(pr.host, "read", defective)
    with pytest.raises(ValueError):
        _work(broken)


def _git_push(world):
    subprocess.run(["git", "push", "-q", "up", "develop"], cwd=world.root, check=True,
                   capture_output=True)


def _git(world, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=world.root, capture_output=True,
                          text=True)
    if done.returncode != 0:
        raise AssertionError(f"git {' '.join(args)}: {done.stderr}")
    return done.stdout
