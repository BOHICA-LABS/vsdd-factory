"""Governed delivery in ``pr`` mode and the hotfix push (plan
widen/wave-3/delivery-governed.md 3.3, D7, 5.3; tests ``gp``; D41 answer 3,
wave-3/ORDER.md 9.7). The project is on ``delivery-pr``'s
``deliverable_pr``; the double's ``hooks/update`` appends the ref, the old
and the new value to a log; ``remote.push`` is counted through the real
module's one push function.
"""

from __future__ import annotations

import subprocess

from tests.doubles.gh import control
from tests.unit import delivery_governed_fixtures as gf
from tests.unit import delivery_fixtures as fx
from tests.unit import delivery_pr_fixtures as fp
from tests.unit import story_progress
from tests.unit.delivery_governed_fixtures import HOTFIX_BRANCH
from tests.unit.test_delivery_pr_flow import _open_pull, _pass_checks, _push_story
from vsdd.delivery import pr
from vsdd.schema import validate
from vsdd.state.store import _registry, schema_of

STORY = fx.STORY


def _work(ns, story: str = STORY):
    return fp.work(ns.root, story=story, run=ns.run)


def _schema_problems(out: dict) -> list:
    return validate(out, schema_of("delivery-data"), _registry())


def _push_calls(monkeypatch):
    """Count the hotfix ``remote.push`` calls through the real module: a
    wrapper that calls through and keeps each call's keywords, filtered to
    the hotfix branch — the story branch's own push is no hotfix call."""
    from vsdd.delivery import remote

    calls: list = []
    real = remote.push

    def counted(ctx, tree, remote_name, branch, head, *, pushed: str = "", lease: str = ""):
        if branch == HOTFIX_BRANCH:
            calls.append({"remote": remote_name, "branch": branch, "head": head,
                          "pushed": pushed, "lease": lease})
        return real(ctx, tree, remote_name, branch, head, pushed=pushed, lease=lease)

    monkeypatch.setattr(remote, "push", counted)
    return calls


def _merge_lines(ns) -> list:
    return [one for one in control.calls(ns.state_dir)
            if one.get("argv", ["", ""])[:2] == ["pr", "merge"]]


def _remote_story_head(ns) -> str:
    done = subprocess.run(
        ["git", "ls-remote", "--heads", str(ns.bare), f"refs/heads/story/{STORY}"],
        capture_output=True, text=True, check=False)
    return done.stdout.split()[0] if done.stdout.strip() else ""


# ---------------------------------------------------------------- the waiting ---


def test_waits_in_pr_mode_with_the_link(tmp_path, monkeypatch):
    """1.4 row 4: pushed, CI green, then ``awaiting_merge`` with ``pr``;
    no ``pr merge`` is logged while it waits."""
    ns = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    gf.set_merge(ns.root, "human")  # the story waits for a person (D15)
    _push_story(ns, ns.head)
    _open_pull(ns, with_trailer=True)
    _pass_checks(ns)
    before = _merge_lines(ns)
    out = _work(ns)
    assert out["state"] == "awaiting_merge" and out["ok"], out
    assert out["needs_person"] == "configured"
    assert out["pr"] == fp.pull_link(1)
    assert out["reviewed_sha"] == ns.head
    assert not _schema_problems(out)
    delivery = (fx.closure_of(ns.root, STORY).get("delivery") or {})
    assert delivery["state"] == "awaiting_merge"
    assert delivery["pr"] == fp.pull_link(1)
    assert delivery["dependencies"] == []
    assert delivery["head"] == ns.head
    assert _merge_lines(ns) == before  # h2: no merge while it waits


def test_merges_after_the_approval(tmp_path, monkeypatch):
    """1.4 row 4: approved, the next delivery merges."""
    ns = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    gf.set_merge(ns.root, "human")
    _push_story(ns, ns.head)
    _open_pull(ns, with_trailer=True)
    _pass_checks(ns)
    assert _work(ns)["state"] == "awaiting_merge"
    delivery = fx.closure_of(ns.root, STORY)["delivery"]
    gf.decide_merge(ns.root, STORY, digest=delivery["patch_id"])
    fx.refresh(ns.root, STORY)
    _push_story(ns, ns.head)  # the repaired head is pushed again
    out = _work(ns)
    assert out["state"] == "merged", out
    assert out["pr"] == fp.pull_link(1)


def test_descoped_refuses_before_the_push(tmp_path, monkeypatch):
    """11b before the push: a descoped story is not delivered, nothing is
    pushed."""
    ns = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    before = _remote_story_head(ns)
    gf.decide_merge(ns.root, STORY, choice="reject")
    out = _work(ns)
    assert out["state"] == "refused"
    assert f"{STORY} was descoped by decision merge.{STORY}" in out["error"]
    assert _remote_story_head(ns) == before


# ---------------------------------------------------------------- the hotfix ---


def test_hotfix_push_creates_the_branch_once(tmp_path, monkeypatch):
    """D7 (b): the remote has no ``hotfix/<v>`` — one plain call, with no
    ``pushed`` and no ``lease``; the log holds one line; ``merged`` on the
    hotfix branch. A second story of the cycle: the reading runs once (exit
    0 at ``T``), no push call, no new line (ORDER.md 9.7,
    WR-delivery-governed-C1-2)."""
    ns = gf.hotfix_world(tmp_path, monkeypatch)
    calls = _push_calls(monkeypatch)
    commit = subprocess.run(
        ["git", "-C", str(ns.root), "rev-parse", f"{gf.TAG}^{{commit}}"],
        capture_output=True, text=True, check=True).stdout.strip()
    out = _work(ns)
    assert out["state"] == "merged", out
    assert len(calls) == 1, calls
    assert calls[0]["branch"] == HOTFIX_BRANCH and calls[0]["lease"] == ""
    assert calls[0]["pushed"] == ""
    log = [one for one in gf.push_log(ns.state_dir)
           if one.startswith(f"refs/heads/{HOTFIX_BRANCH} ")]  # the story branch logs too
    assert len(log) == 1
    assert commit in log[0]  # the one push put T on the remote
    calls.clear()

    # a second story of the hotfix cycle: pushed, its pull request open, its
    # checks passed — the delivery reads the branch on the remote and pushes
    # nothing (a branch that exists is never moved)
    import os

    from tests.doubles.gh import control
    from tests.unit import story_ready
    from vsdd.delivery import governed
    from vsdd.state.cycles import closure_update

    second = "S-9.02"
    story_ready._story_file(ns.root, second, cycle=gf.HOTFIX_CYCLE)
    fx.set_kind(ns.root, second, "feature")
    from vsdd.state.admission import admit as admit_story

    # the survey command refuses a hotfix cycle's stories (its own path is
    # survey-build's): the story is admitted through the one admission, in
    # the hotfix cycle its target is read from (WR-survey-build-C1-1)
    admit_story(ns.root, cycle=gf.HOTFIX_CYCLE, story=second, run=ns.run, admitted_by=ns.run)
    tree2 = fx.story_tree(ns.root, second)
    (tree2 / "src").mkdir(parents=True, exist_ok=True)
    (tree2 / "src" / "second.py").write_text("value = 43\n", encoding="utf-8")
    fx._git(tree2, "add", "-A")
    fx._git(tree2, "commit", "-qm", "the second story's change")
    head2 = fx.refresh(ns.root, second)
    # fx.refresh writes the evidence and the verdict through the sample's
    # cycle cell; the hotfix story's closure is the hotfix cycle's, so its
    # converged verdict is written there, as the fixture's own writer does
    # (WR-survey-build-C1-1's arrangement).
    from vsdd.state.gate_evidence import patch_id

    base2 = str(((fx.closure_of(ns.root, second).get("delivery") or {}).get("base", "")))
    closure_update(ns.root, gf.HOTFIX_CYCLE, "story", second,
                   lambda record: record.setdefault("verdict", {}).update(
                       {"perimeter": "story", "head": head2,
                        "patch_id": patch_id(tree2, base2, head2),
                        "passes": 1, "rounds_used": 1, "outcome": "converged"}))
    closure_update(ns.root, gf.HOTFIX_CYCLE, "story", second,
                   lambda record: record.setdefault("delivery", {}).update(
                       {"branch": HOTFIX_BRANCH, "pushed": head2}))
    subprocess.run(["git", "push", "-q", "up", f"story/{second}"],
                   cwd=str(ns.root), check=True, capture_output=True)
    body = ns.root / ".factory" / "local" / "tmp" / "body2.txt"
    body.parent.mkdir(parents=True, exist_ok=True)
    body.write_text(f"a body\nFactory-Story: {second}\n", encoding="utf-8")
    done = subprocess.run(
        ["gh", "pr", "create", "--head", f"story/{second}", "--base", HOTFIX_BRANCH,
         "--title", "t", "--body-file", str(body)],
        capture_output=True, text=True,
        env={**os.environ, "GH_DOUBLE_STATE": str(ns.state_dir)})
    assert done.returncode == 0, done.stderr
    control.set_checks(ns.state_dir, {"2": [fp.one_check("pass")]})

    reached = []
    real_target = governed.remote_target

    def counted_target(ctx, remote_name, target, *, cycle):
        answer = real_target(ctx, remote_name, target, cycle=cycle)
        reached.append((target, answer))
        return answer

    monkeypatch.setattr(governed, "remote_target", counted_target)
    out = fp.work(ns.root, story=second, run=ns.run)
    assert out["state"] == "merged", out
    assert len(reached) == 1 and reached[0] == (HOTFIX_BRANCH, None)  # exit 0 at T
    assert calls == []  # the hotfix push ran once in all
    after = [one for one in gf.push_log(ns.state_dir)
             if one.startswith(f"refs/heads/{HOTFIX_BRANCH} ")]
    assert len(after) == 1  # no new line in the hook's log


def test_hotfix_left_alone_when_present(tmp_path, monkeypatch):
    """D7 (a): the remote's branch one commit ahead of ``T``: no push call
    and no ref update of the branch — the host's merge of the story is the
    delivery's own act, no plain push of D7."""
    ns = gf.hotfix_world(tmp_path, monkeypatch)
    _plant_ahead(tmp_path, ns)
    hotfix_lines = [one for one in gf.push_log(ns.state_dir)
                    if one.startswith(f"refs/heads/{HOTFIX_BRANCH} ")]
    calls = _push_calls(monkeypatch)
    out = _work(ns)
    assert out["state"] == "merged", out
    assert calls == []
    after = [one for one in gf.push_log(ns.state_dir)
             if one.startswith(f"refs/heads/{HOTFIX_BRANCH} ")]
    assert after == hotfix_lines  # the branch is no branch of the tool's pushes


def _plant_ahead(tmp_path, ns) -> None:
    """The remote's ``hotfix/<v>`` one commit ahead of ``T``, planted by a
    scratch clone. The tag goes to the bare remote first — a clone of it
    holds the tag's commit, the branch then grown one commit and pushed."""
    subprocess.run(["git", "-C", str(ns.root), "push", "-q", "up",
                    f"refs/tags/{gf.TAG}"], check=True, capture_output=True)
    clone = tmp_path / "planter"
    # a working clone, checked out at the tag below: a bare clone converted
    # by core.bare = false holds no work tree, and a checkout refuses
    subprocess.run(["git", "clone", "--no-checkout", "-q", str(ns.bare), str(clone)],
                   check=True, capture_output=True)
    done = subprocess.run(["git", "-C", str(clone), "checkout", "-b", HOTFIX_BRANCH,
                           gf.TAG], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    subprocess.run(["git", "-C", str(clone), "commit", "--allow-empty", "-qm", "ahead"],
                   check=True, capture_output=True,
                   env={"HOME": str(tmp_path), "PATH": "/usr/bin:/bin",
                        "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t",
                        "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t"})
    subprocess.run(["git", "-C", str(clone), "push", "-q", "origin", HOTFIX_BRANCH],
                   check=True, capture_output=True)


def test_hotfix_refused_then_person_pushes(tmp_path, monkeypatch):
    """D7: the hook refuses ``refs/heads/hotfix/*``: one call, refused with
    G-T's text; then G-T's command is run as printed and the story merges."""
    ns = gf.hotfix_world(tmp_path, monkeypatch)
    gf.set_refusal(ns.bare, "hotfix")
    calls = _push_calls(monkeypatch)
    out = _work(ns)
    assert out["state"] == "refused", out
    assert len(calls) == 1
    assert (f"{HOTFIX_BRANCH} is not on up: a person pushes it once "
            f"(git push up {HOTFIX_BRANCH}), then run the story again") in out["error"]
    assert _work(ns)["state"] == "refused"  # still refused while the hook refuses
    gf.clear_refusal(ns.bare)
    subprocess.run(["git", "-C", str(ns.root), "push", "up", HOTFIX_BRANCH],
                   check=True, capture_output=True)
    out = _work(ns)
    assert out["state"] == "merged", out


def test_hotfix_unreadable_remote_pushes_not(tmp_path, monkeypatch):
    """D7 (d): another exit of F1 — an unreadable remote among them — is no
    push and no refusal: the fetch that follows answers (WR-delivery-governed-9,
    the unwritten case)."""
    from vsdd.delivery import governed

    ns = gf.hotfix_world(tmp_path, monkeypatch)
    calls = _push_calls(monkeypatch)
    ctx = fx.job_context(ns.root, STORY, ns.run)
    answer = governed.remote_target(ctx, "no-such-remote", HOTFIX_BRANCH,
                                    cycle=gf.HOTFIX_CYCLE)
    assert answer is None
    assert calls == []


def test_hotfix_proofs_of_the_push(tmp_path, monkeypatch):
    """D7 (c): a condition unmet — the cycle kind, the tag, the local branch
    at ``T`` — refuses G-T with no call and no line."""
    ns = gf.hotfix_world(tmp_path, monkeypatch)
    calls = _push_calls(monkeypatch)

    gf.set_cycle_kind(ns.root, "product",
                      cycle=gf.HOTFIX_CYCLE)  # the cycle record of kind feature
    out = _work(ns)
    assert out["state"] == "refused" and "is not on up" in out["error"]
    assert calls == [] and gf.push_log(ns.state_dir) == []
    gf.set_cycle_kind(ns.root, "hotfix", cycle=gf.HOTFIX_CYCLE)

    subprocess.run(["git", "-C", str(ns.root), "tag", "-d", gf.TAG], check=True,
                   capture_output=True)  # the tag deleted
    out = _work(ns)
    assert out["state"] == "refused" and "is not on up" in out["error"]
    assert calls == [] and gf.push_log(ns.state_dir) == []
    subprocess.run(["git", "-C", str(ns.root), "tag", "-a", gf.TAG, "-m", "again",
                    "HEAD"], check=True, capture_output=True)

    _plant_past_t(tmp_path, ns)  # the local branch one commit past T
    out = _work(ns)
    assert out["state"] == "refused" and "is not on up" in out["error"]
    assert calls == [] and gf.push_log(ns.state_dir) == []

    subprocess.run(["git", "-C", str(ns.root), "branch", "-D", HOTFIX_BRANCH],
                   check=True, capture_output=True)  # the local branch deleted
    out = _work(ns)
    assert out["state"] == "refused" and "is not on up" in out["error"]
    assert calls == [] and gf.push_log(ns.state_dir) == []


def _plant_past_t(tmp_path, ns) -> None:
    subprocess.run(["git", "-C", str(ns.root), "commit", "--allow-empty", "-qm",
                    "past the tag"], check=True, capture_output=True,
                   env={"HOME": str(tmp_path), "PATH": "/usr/bin:/bin",
                        "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t",
                        "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t"})
    subprocess.run(["git", "-C", str(ns.root), "branch", "-f", HOTFIX_BRANCH, "HEAD"],
                   check=True, capture_output=True)


# ------------------------------------------------------------------ close_pull ---


def test_close_and_close_proofs(tmp_path, monkeypatch):
    """3.3, 5.3 (gp::close, ::close_proofs): the closer closes only with all
    proofs; each proof failing leaves no ``pr close`` in the double's log."""
    from vsdd.delivery.governed import close_pull

    ns = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    _push_story(ns, ns.head)
    _open_pull(ns, with_trailer=True)

    answer = close_pull(ns.root, fx.CYCLE, STORY)
    assert answer["ok"] is False and answer["state"] == "kept"
    before = control.calls(ns.state_dir)
    assert not [one for one in before if one.get("argv", ["", ""])[:2] == ["pr", "close"]]

    gf.decide_merge(ns.root, STORY, choice="reject")
    answer = close_pull(ns.root, fx.CYCLE, STORY)
    assert answer == {"ok": True, "state": "closed", "pr": fp.pull_link(1), "error": ""}
    after = control.calls(ns.state_dir)
    assert [one for one in after[len(before):]
            if one.get("argv", ["", ""])[:2] == ["pr", "close"]]

    answer = close_pull(ns.root, fx.CYCLE, STORY)
    assert answer["ok"] is True and answer["state"] == "already"
    _ = pr


def test_close_in_local_mode_answers_none(tmp_path, monkeypatch):
    """Promise 3.3 (gp::close): local mode holds no pull request to close;
    the answer is ``none`` with ok true, before anything is read."""
    from vsdd.delivery.governed import close_pull

    ns = fx.deliverable(tmp_path)  # delivery.mode unset: pr is read first
    _repo_set_mode(ns.root)
    answer = close_pull(ns.root, fx.CYCLE, STORY)
    assert answer == {"ok": True, "state": "none", "pr": "", "error": ""}


def _repo_set_mode(root) -> None:
    from tests.unit._repo import set_keys

    set_keys(root, "delivery", mode="local")


def test_close_a_spec_gap_descope_closes(tmp_path, monkeypatch):
    """Q8 as the spec holds it (gp::close): a decision ``<kind>.<story>`` of
    the cycle stored ``rejected`` — a ``spec-gap`` beside ``merge`` and
    ``finding`` — and the pull request is closed."""
    from vsdd.delivery.governed import close_pull
    from vsdd.state.decisions import decision_open, settle_decision

    ns = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    _push_story(ns, ns.head)
    _open_pull(ns, with_trailer=True)
    decision_open(ns.root, cycle=fx.CYCLE, kind="spec-gap", subject=STORY,
                  packet="# gap", reason="the spec is wrong")
    settle_decision(ns.root, f"spec-gap.{STORY}@{fx.CYCLE}", "descope", [], "",
                    story_progress.SESSION)
    answer = close_pull(ns.root, fx.CYCLE, STORY)
    assert answer["ok"] is True and answer["state"] == "closed", answer
    closed = [one for one in control.calls(ns.state_dir)
              if one.get("argv", ["", ""])[:2] == ["pr", "close"]]
    assert closed


def test_close_proofs_the_body_and_the_host(tmp_path, monkeypatch):
    """5.3 (gp::close_proofs): a pull request whose body lacks the trailer
    line is kept, not closed; a host that fails answers failed."""
    from vsdd.delivery import host
    from vsdd.delivery.governed import close_pull

    ns = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    _push_story(ns, ns.head)
    _open_pull(ns, with_trailer=False)  # the body proof fails
    gf.decide_merge(ns.root, STORY, choice="reject")

    answer = close_pull(ns.root, fx.CYCLE, STORY)
    assert answer["ok"] is False and answer["state"] == "kept"
    assert "trailer" in answer["error"]
    assert not [one for one in control.calls(ns.state_dir)
                if one.get("argv", ["", ""])[:2] == ["pr", "close"]]

    # the host failing under the proofs answers failed with its message
    def broken(*args, **kw):
        raise host.HostError("failed", "the double is down")

    monkeypatch.setattr(host, "find", broken)
    answer = close_pull(ns.root, fx.CYCLE, STORY)
    assert answer["ok"] is False and answer["state"] == "failed"
    assert "the double is down" in answer["error"]


def test_close_the_trailer_must_stand_whole(tmp_path, monkeypatch):
    """5.3 (gp::close_proofs, WR-delivery-governed-3 a): a body that holds
    the trailer inside a sentence — not as a whole line — fails the body
    proof: the pull request is kept, no ``pr close``."""
    from tests.doubles.gh import control
    from vsdd.delivery.governed import close_pull

    ns = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    _push_story(ns, ns.head)
    _open_pull(ns, with_trailer=True)
    control.set_body(ns.state_dir, 1, f"a body\nnot Factory-Story: {STORY} but another\n")
    gf.decide_merge(ns.root, STORY, choice="reject")

    answer = close_pull(ns.root, fx.CYCLE, STORY)
    assert answer["ok"] is False and answer["state"] == "kept", answer
    assert "trailer" in answer["error"]
    assert not [one for one in control.calls(ns.state_dir)
                if one.get("argv", ["", ""])[:2] == ["pr", "close"]]


def test_close_the_remote_unreadable_answers_failed(tmp_path, monkeypatch):
    """5.3 (gp::close_proofs, WR-delivery-governed-3 b): P8 not ``.ok`` —
    the choice's message is the answer's, and no ``pr close`` runs."""
    from tests.doubles.gh import control
    from vsdd.delivery.governed import close_pull
    from vsdd.state import remotes

    ns = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    _push_story(ns, ns.head)
    _open_pull(ns, with_trailer=True)
    gf.decide_merge(ns.root, STORY, choice="reject")

    choice = remotes.Choice(branch="develop", status="broken", remote="",
                            message="the remote of develop cannot be read")
    monkeypatch.setattr(remotes, "branch_remote", lambda root, target: choice)
    answer = close_pull(ns.root, fx.CYCLE, STORY)
    assert answer["ok"] is False and answer["state"] == "failed", answer
    assert "the remote of develop cannot be read" in answer["error"]
    assert not [one for one in control.calls(ns.state_dir)
                if one.get("argv", ["", ""])[:2] == ["pr", "close"]]


def test_close_the_read_back_open_answers_failed(tmp_path, monkeypatch):
    """5.3 (gp::close_proofs, WR-delivery-governed-3 c): the host reads the
    pull request back after the close; an open read-back answers ``failed``
    with ``did not close``."""
    from types import SimpleNamespace

    from vsdd.delivery import host
    from vsdd.delivery.governed import close_pull

    ns = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    _push_story(ns, ns.head)
    _open_pull(ns, with_trailer=True)
    gf.decide_merge(ns.root, STORY, choice="reject")

    real_close = host.close

    def read_back_open(run, repo, number):
        real_close(run, repo, number)  # the close itself really happens
        return SimpleNamespace(state="open", url=fp.pull_link(1), number=number)

    monkeypatch.setattr(host, "close", read_back_open)
    answer = close_pull(ns.root, fx.CYCLE, STORY)
    assert answer["ok"] is False and answer["state"] == "failed", answer
    assert "did not close" in answer["error"]
