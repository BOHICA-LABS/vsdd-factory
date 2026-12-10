"""Bringing the story branch up to date: the push table, the two forms and
the destructive actions (plan delivery-pr.md 3.3, D8, 5.2, 5.3; ``tu``)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from tests.doubles.gh import control
from tests.unit import delivery_fixtures as fx
from tests.unit import delivery_pr_fixtures as fp
from tests.unit import _repo
from vsdd.delivery import checks, host, pr, remote
from vsdd.state import gitrun

STORY = fp.STORY


@pytest.fixture()
def ns(tmp_path, monkeypatch):
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    return world


def _work(world, **kw):
    return fp.work(world.root, run=world.run, **kw)


def _git(world, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=world.root, capture_output=True, text=True)
    if done.returncode != 0:
        raise AssertionError(f"git {' '.join(args)}: {done.stderr}")
    return done.stdout


def _person_commit_on_target(world, text: str, message: str, rel: str = "src/module.py") -> str:
    """A person's commit on the target branch, pushed to the remote."""
    fx.commit_on_target(world.root, rel, text, message)
    _git(world, "push", "-q", "up", "develop")
    return _git(world, "rev-parse", "refs/heads/develop").strip()


def _pushed_of(world) -> str:
    delivery = fx.closure_of(world.root, world.story).get("delivery") or {}
    return str(delivery.get("pushed", ""))


def _rebased_of(world) -> dict:
    delivery = fx.closure_of(world.root, world.story).get("delivery") or {}
    return dict(delivery.get("rebased") or {})


def _base_of(world) -> str:
    delivery = fx.closure_of(world.root, world.story).get("delivery") or {}
    return str(delivery.get("base", ""))


# ------------------------------------------------------------ the push table ---


def test_push_table(ns, monkeypatch):
    """3.3, every row and judgement, one with a lost answer (F3)."""
    head = ns.head

    # P empty: a plain push, -u while the branch has no upstream (F4)
    state, detail = remote.push(_ctx(ns), ns.tree, "up", f"story/{STORY}", head)
    assert (state, detail) == (remote.ACCEPTED, head)
    assert _git(ns, "config", "--get", f"branch.story/{STORY}.remote").strip() == "up"

    # L == P: no push at all
    from vsdd.state.cycles import closure_update

    closure_update(ns.root, ns.cycle, "story", ns.story,
                   lambda record: record.setdefault("delivery", {})
                   .update({"pushed": head}))
    row, lease = pr._push_row(ns.root, ns.story, head, head)
    assert (row, lease) == ("none", "")

    # P an ancestor of L: a plain push, no -u (the story worktree is detached,
    # so the extra commit is tied to the branch by its ref)
    _git(ns, "-C", str(ns.tree), "commit", "--allow-empty", "-qm", "more")
    extra = _git(ns, "-C", str(ns.tree), "rev-parse", "HEAD").strip()
    _git(ns, "update-ref", f"refs/heads/story/{STORY}", extra)
    row, lease = pr._push_row(ns.root, ns.story, head, extra)
    assert (row, lease) == ("plain", "")
    state, detail = remote.push(_ctx(ns), ns.tree, "up", f"story/{STORY}", extra,
                                pushed=head)
    assert state == remote.ACCEPTED

    # the lease row: L lacks P and rebased names the pair (the branch was
    # rewritten, so P is no ancestor of L)
    _git(ns, "-C", str(ns.tree), "commit", "--amend", "--allow-empty",
         "-qm", "the rebase")
    rewritten = _git(ns, "-C", str(ns.tree), "rev-parse", "HEAD").strip()
    _git(ns, "update-ref", f"refs/heads/story/{STORY}", rewritten)
    closure_update(ns.root, ns.cycle, "story", ns.story,
                   lambda record: record.setdefault("delivery", {})
                   .update({"rebased": {"from": extra, "to": rewritten,
                                        "base": "b", "onto": "o"}}))
    row, lease = pr._push_row(ns.root, ns.story, extra, rewritten)
    assert (row, lease) == ("lease", extra)
    closure_update(ns.root, ns.cycle, "story", ns.story,
                   lambda record: record.setdefault("delivery", {}).pop("rebased"))

    # not_taken: the remote moved (a teammate's commit), the push is refused,
    # and the fetch shows the remote exactly where the caller believed
    other = fp.deliverable_pr(ns.root.parent / "nt", monkeypatch)
    fp.remote_choice(monkeypatch)
    subprocess.run(["git", "push", "-q", "up", f"story/{STORY}"], cwd=other.root,
                   check=True, capture_output=True)
    theirs = _git(other, "-C", str(other.bare),
                  "-c", "user.name=t", "-c", "user.email=t@t",
                  "commit-tree", f"{other.head}^{{tree}}", "-p", other.head)
    _git(other, "-C", str(other.bare), "update-ref", f"refs/heads/story/{STORY}",
         theirs.strip())
    subprocess.run(["git", "fetch", "-q", "up"], cwd=other.root, check=True,
                   capture_output=True)
    _git(other, "-C", str(other.tree), "commit", "--allow-empty", "-qm", "ours")
    ours = _git(other, "-C", str(other.tree), "rev-parse", "HEAD").strip()
    _git(other, "update-ref", f"refs/heads/story/{STORY}", ours)
    state, detail = remote.push(_ctx(other), other.tree, "up", f"story/{STORY}",
                                ours, pushed=theirs.strip())
    assert state == remote.NOT_TAKEN, detail

    # arrived: commits on the remote the clone lacks (F13's list, P13b): the
    # remote's branch is moved to a sibling of this clone's head, so the push
    # is not a fast-forward and the fetch shows the sibling
    arrival = fp.deliverable_pr(other.root.parent / "arr", monkeypatch)
    fp.remote_choice(monkeypatch)
    subprocess.run(["git", "push", "-q", "up", f"story/{STORY}"], cwd=arrival.root,
                   check=True, capture_output=True)
    sibling = _git(arrival, "-C", str(arrival.bare),
                   "-c", "user.name=t", "-c", "user.email=t@t",
                   "commit-tree", f"{arrival.head}^{{tree}}", "-p", f"{arrival.head}^"
                   ).strip()
    _git(arrival, "-C", str(arrival.bare), "update-ref",
         f"refs/heads/story/{STORY}", sibling)
    state, detail = remote.push(_ctx(arrival), arrival.tree, "up", f"story/{STORY}",
                                arrival.head, pushed="")
    assert state == remote.ARRIVED, (state, detail)

    # a lost answer (F3): the push is accepted although it reported failure
    lost = fp.deliverable_pr(arrival.root.parent / "lost", monkeypatch)
    fp.remote_choice(monkeypatch)
    state, detail = remote.push(_ctx(lost), lost.tree, "up", f"story/{STORY}",
                                lost.head)
    assert state == remote.ACCEPTED
    real_push = gitrun.git

    def failing_push(cwd, *args, **kw):
        if args and args[0] == "push":
            raise gitrun.GitError("git push lost", 124, "the connection dropped")
        return real_push(cwd, *args, **kw)

    monkeypatch.setattr(gitrun, "git", failing_push)
    # the remote already holds the head: the fetch says accepted, whatever the
    # push reported (F3)
    state, detail = remote.push(_ctx(lost), lost.tree, "up", f"story/{STORY}",
                                lost.head, pushed="")
    assert state == remote.ACCEPTED, (state, detail)


def _ctx(world):
    return fx.job_context(world.root, world.story, world.run)


def test_arrived_refuses(tmp_path, monkeypatch):
    """P13b through a delivery: the commits are brought in under their ids
    (A2, T-BRANCH) and the run answers ``conflict`` (D1). The teammate's
    commit lands on the remote branch only (built in the bare repository, as
    a push from another clone would); this clone adds its own commit on top
    of the pushed head, so the push is not a fast-forward and the fetch shows
    the teammate's commit."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    _git(world, "push", "-q", "up", f"story/{STORY}")
    theirs = _git(world, "-C", str(world.bare),
                  "-c", "user.name=t", "-c", "user.email=t@t",
                  "commit-tree", f"{world.head}^{{tree}}", "-p", world.head).strip()
    _git(world, "-C", str(world.bare), "update-ref", f"refs/heads/story/{STORY}",
         theirs)
    _git(world, "-C", str(world.tree), "commit", "--allow-empty", "-qm", "ours")
    ours = _git(world, "-C", str(world.tree), "rev-parse", "HEAD").strip()
    _git(world, "update-ref", f"refs/heads/story/{STORY}", ours)
    fx.refresh(world.root, world.story)  # the evidence covers the branch tip
    out = _work(world)
    assert out["state"] == "conflict", out
    # the teammate's commit was brought in under its id and never cut (D1)
    assert theirs[:12] in (out["detail"] or "") or _brought(world, theirs)
    delivery = fx.closure_of(world.root, world.story).get("delivery") or {}
    ids = [one["commit"] for one in delivery.get("hand_commits", [])]
    assert theirs in ids, delivery
    # the holder's own commit stays on the branch (T-NEVER)
    listing = _git(world, "rev-list", f"refs/heads/story/{STORY}").splitlines()
    assert ours in listing


def _brought(world, identifier: str) -> bool:
    listing = _git(world, "rev-list", f"refs/heads/story/{STORY}").splitlines()
    return identifier in listing


def test_lease(tmp_path, monkeypatch):
    """5.3, F12: the lease names P; a teammate's commit pushed in between
    stays, and the push is refused. The tracking ref is brought to the
    teammate's commit first, so a bare ``--force-with-lease`` would take it
    (WR-delivery-pr-8)."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    # push P by hand and record it
    _git(world, "push", "-q", "up", f"story/{STORY}")
    from vsdd.state.cycles import closure_update

    closure_update(world.root, world.cycle, "story", world.story,
                   lambda record: record.setdefault("delivery", {})
                   .update({"pushed": world.head}))
    # the tool's own rebase moved the branch to L and the closure names the
    # rebase; a teammate's commit lands on the remote in between
    _git(world, "-C", str(world.tree), "commit", "--allow-empty", "-qm", "the rebase")
    moved = _git(world, "-C", str(world.tree), "rev-parse", "HEAD").strip()
    _git(world, "update-ref", f"refs/heads/story/{STORY}", moved)
    closure_update(world.root, world.cycle, "story", world.story,
                   lambda record: record.setdefault("delivery", {})
                   .update({"rebased": {"from": world.head, "to": moved,
                                        "base": "b", "onto": "o"}}))
    theirs = _git(world, "-C", str(world.bare),
                  "-c", "user.name=t", "-c", "user.email=t@t",
                  "commit-tree", f"{world.head}^{{tree}}", "-p", world.head).strip()
    _git(world, "-C", str(world.bare), "update-ref", f"refs/heads/story/{STORY}",
         theirs)
    # the clone learns the teammate's commit: the tracking ref moves to it,
    # which is what a bare lease would wrongly trust
    _git(world, "fetch", "-q", "up")

    state, detail = remote.push(_ctx(world), world.tree, "up", f"story/{STORY}",
                                moved, pushed=world.head, lease=world.head)
    assert state == remote.ARRIVED, (state, detail)  # refused: the lease named P
    # the teammate's commit stayed (F12: the lease named P)
    still = _git(world, "rev-parse", "refs/remotes/up/story/{}".format(STORY)).strip()
    assert still == theirs


def test_repair_descendant_after_failed_rebase_build(tmp_path, monkeypatch):
    """3.3's third row, the descendant case (WR-delivery-pr-C2-1), and the
    build that row owes (r3-C1-1): after a kept rebase whose build fails, a
    repair commit on the rebased head descends from ``rebased.to`` — the next
    delivery builds at the repair head before anything is pushed, so a still
    failing build is answered ``ci_failed`` with the remote still at the
    pushed head, and a passing build lets the delivery merge with the lease
    naming the pushed head; the fourth row's P13d would send the repair back
    before the tool's own rebase."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    _person_commit_on_target(world, "changed on the target\n", "target side",
                             rel="docs/target-note.md")
    fp.red_by_patch(monkeypatch)
    fp.stamp_red_patch(world.root, world.story)
    counter = tmp_path / "build-runs"

    def build(code: int) -> str:
        return f"printf 'run\\n' >> {counter}; exit {code}"

    def runs() -> int:
        return (len(counter.read_text(encoding="utf-8").splitlines())
                if counter.is_file() else 0)

    _repo.set_keys(world.root, "commands", build=build(3))
    control.set_checks(world.state_dir, {"1": [fp.one_check("pass")]})
    control.pin_next(world.state_dir, "conflicting")

    failed = _work(world)
    assert failed["state"] == "ci_failed", failed
    delivery = fx.closure_of(world.root, world.story)["delivery"]
    pushed = str(delivery["pushed"])
    assert pushed == world.head, delivery
    h_prime = str(delivery["rebased"]["to"])
    assert h_prime != pushed and str(delivery["rebased"]["from"]) == pushed
    onto = fx.base_of(world.root, world.story)  # record_base(N) stands
    assert runs() == 1, "the kept rebase's build ran once, at the rebased head"

    # (a) the repair: an empty commit lands on the rebased head — the patch
    # is the story's own, so the gates hold by patch id and no gate is run
    # again — and the build still fails. The next delivery builds at the
    # repair head and answers ci_failed there: nothing is pushed, and no
    # merge is asked for.
    subprocess.run(["git", "commit", "--allow-empty", "-qm", "the repair"],
                   cwd=world.tree, check=True, capture_output=True)
    repair = _git(world, "-C", str(world.tree), "rev-parse", "HEAD").strip()
    real_push = remote.push

    def broken_push(*a, **kw):  # a push here is the bug: unbuilt heads stay
        raise AssertionError("the failing build was pushed")

    monkeypatch.setattr(remote, "push", broken_push)
    still_failing = _work(world)
    assert still_failing["state"] == "ci_failed", still_failing
    assert still_failing["reviewed_sha"] == repair, still_failing
    assert _pushed_of(world) == pushed, "the remote holds the pushed head"
    bare_head = _git(world, "-C", str(world.bare), "rev-parse",
                     f"refs/heads/story/{STORY}").strip()
    assert bare_head == pushed, bare_head
    assert runs() == 2, "the repair's build ran once, at the repair head"
    assert not [one for one in control.calls(world.state_dir)
                if one["argv"][:2] == ["pr", "merge"]], "no merge was asked"

    # (b) the build passes: it runs once at the repair head, ``built`` is
    # recorded, and the delivery pushes with the lease naming P and merges.
    _repo.set_keys(world.root, "commands", build=build(0))
    control.set_checks(world.state_dir, {"1": [fp.one_check("pass")]})
    control.pin_next(world.state_dir, "conflicting")

    lease_seen = {}

    def pushing(ctx, tree, remote_name, branch, head, *, pushed="", lease="", **kw):
        if head == repair:
            lease_seen["lease"] = lease
        return real_push(ctx, tree, remote_name, branch, head, pushed=pushed,
                         lease=lease)

    monkeypatch.setattr(remote, "push", pushing)
    out = _work(world)
    assert out["state"] == "merged", out["error"]
    # the lease named the pushed head P, one build ran before it, and one
    # merge commit landed
    assert lease_seen, "the repair head was pushed"
    assert lease_seen["lease"] == world.head, lease_seen
    assert runs() == 3, "the passing build ran once, at the repair head"
    assert _rebased_of(world).get("built") is True, _rebased_of(world)
    merges = _git(world, "rev-list",
                  f"{onto}..refs/remotes/up/develop").splitlines()
    assert len(merges) == 1, merges
    assert _pushed_of(world) == repair


# ------------------------------------------------------ the two forms (D8) ---


def test_clean_rebase(tmp_path, monkeypatch):
    """1.4 row 6 through the rebase form: a conflicting pull request whose
    commits replay unchanged is kept: rebased recorded, the base anew, one
    review (D8, VSA-01). The conflict is the host's word, pinned; the replay
    itself is clean (the target's commit touches another file). The local
    target lags the remote: pr mode reads the fetched head by commit id (D1,
    WR-delivery-pr-1)."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    verdict_before = fx.closure_of(world.root, world.story).get("verdict")
    base_before = fx.base_of(world.root, world.story)
    _person_commit_on_target(world, "changed on the target\n", "target side",
                             rel="docs/target-note.md")
    _git(world, "update-ref", "refs/heads/develop", base_before)
    fp.red_by_patch(monkeypatch)  # P9 stood in
    control.set_checks(world.state_dir, {"1": [fp.one_check("pass")]})
    control.pin_next(world.state_dir, "conflicting")
    _git(world, "fetch", "-q", "up")
    fetched = _git(world, "rev-parse", "refs/remotes/up/develop").strip()

    out = _work(world)
    assert out["state"] == "merged", out["error"]
    rebased = _rebased_of(world)
    assert rebased["from"] == world.head
    assert rebased["to"] == out["reviewed_sha"]
    assert rebased["base"] == base_before
    assert rebased["onto"] == fetched
    assert _base_of(world) == fetched, "record_base(N) is written"
    assert fx.closure_of(world.root, world.story).get("verdict") == verdict_before, \
        "the verdict is not written again"
    merges = _git(world, "rev-list",
                  f"{fx.base_of(world.root, world.story)}..refs/remotes/up/develop"
                  ).splitlines()
    assert len(merges) == 1
    reds = list((world.root / ".factory" / "local" / "evidence" / world.story).glob("red.*"))
    assert len(reds) == 1, "no record is written again"


def _base_of_before(world) -> str:
    return fx.base_of(world.root, world.story)


def test_kept_table(tmp_path, monkeypatch):
    """D8 by hand, on the decisions of ``_rebase_kept``: kept when every
    commit keeps its patch; not kept when the lengths differ, a merge commit
    sits in ``B..P``, ``hand_commits`` is set, or a patch changes."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    base = fx.base_of(world.root, world.story)
    head = world.head
    spec = {"worktree": str(world.tree)}
    config = _config(world)

    # fetched == base: the replay replays onto the base and is trivially kept
    fetched = base
    kept = pr._rebase_kept(_ctx(world), world.root, world.story, spec, config,
                           world.tree, base, head, fetched, head)
    assert kept is not None, "the clean replay is kept"
    rebased, h_prime = kept
    assert rebased["from"] == head and rebased["to"] == h_prime
    assert rebased["base"] == base and rebased["onto"] == fetched

    # hand_commits set: never kept
    from vsdd.state.cycles import closure_update

    closure_update(world.root, world.cycle, "story", world.story,
                   lambda record: record.setdefault("delivery", {})
                   .update({"hand_commits": [{"commit": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "author": "Te Ammate <t@example.com>"}]}))
    assert pr._rebase_kept(_ctx(world), world.root, world.story, spec, config,
                           world.tree, base, head, fetched, head) is None
    closure_update(world.root, world.cycle, "story", world.story,
                   lambda record: record.setdefault("delivery", {}).pop("hand_commits"))

    # a merge commit in B..P: never kept (a side branch off the base makes the
    # merge real: merging the base itself is up to date and merges nothing)
    subprocess.run(["git", "checkout", "-q", "--detach", head], cwd=world.tree,
                   check=True)
    _git(world, "branch", f"side-{world.story}", base)
    subprocess.run(["git", "checkout", "-q", f"side-{world.story}"], cwd=world.tree,
                   check=True, capture_output=True)
    _git(world, "-C", str(world.tree), "commit", "--allow-empty", "-qm", "side work")
    subprocess.run(["git", "checkout", "-q", "--detach", head], cwd=world.tree,
                   check=True, capture_output=True)
    _git(world, "-C", str(world.tree), "commit", "--allow-empty", "-qm", "s1")
    _git(world, "-C", str(world.tree), "merge", "--no-ff", "-q", "-m", "a merge",
         f"side-{world.story}")
    merged_head = _git(world, "-C", str(world.tree), "rev-parse", "HEAD").strip()
    _git(world, "update-ref", f"refs/heads/story/{world.story}", merged_head)
    assert pr._rebase_kept(_ctx(world), world.root, world.story, spec, config,
                           world.tree, base, merged_head, fetched, merged_head) is None
    _git(world, "update-ref", f"refs/heads/story/{world.story}", head)
    _git(world, "branch", "-D", f"side-{world.story}")

    # the replay drops a commit already on the target: the target carries the
    # story's own change (applied there by a person), so the replayed commit is
    # empty and dropped, and the lengths differ -- not kept
    other = fp.deliverable_pr(tmp_path / "dropped", monkeypatch)
    base_o = fx.base_of(other.root, other.story)
    module = _git(other, "-C", str(other.tree), "show",
                  "story/{s}:src/module.py".format(s=other.story))
    extra = _git(other, "-C", str(other.tree), "show",
                 "story/{s}:src/extra.py".format(s=other.story))
    _git(other, "checkout", "-q", "develop")
    (other.root / "src" / "module.py").write_text(module, encoding="utf-8")
    (other.root / "src" / "extra.py").write_text(extra, encoding="utf-8")
    _git(other, "add", "-A")
    _git(other, "commit", "-qm", "the story's change, on the target")
    _git(other, "push", "-q", "up", "develop")
    target_now = _git(other, "-C", str(other.bare), "rev-parse", "develop").strip()

    # the branch is rebuilt at the base with a commit whose tree equals the
    # target's: the replay finds nothing to do and drops it
    _git(other, "update-ref", "refs/heads/story/" + other.story, base_o)
    _git(other, "-C", str(other.tree), "checkout", "-q", "--detach", base_o)
    _git(other, "-C", str(other.tree), "commit", "--allow-empty", "-qm", "on the branch")
    dropped_head = _git(other, "-C", str(other.tree), "rev-parse", "HEAD").strip()
    _git(other, "update-ref", "refs/heads/story/" + other.story, dropped_head)
    kept2 = pr._rebase_kept(_ctx(other), other.root, other.story,
                            {"worktree": str(other.tree)}, _config(other),
                            other.tree, base_o, dropped_head, target_now, dropped_head)
    assert kept2 is None, "a dropped commit changes the lengths"


def test_kept_pair_and_frozen(tmp_path, monkeypatch):
    """D8's remaining proofs, by hand: two commits kept pair by pair; one
    commit whose patch the replay changes; a frozen file the target moved
    (WR-delivery-pr-18, tu::kept_table's missing cases)."""
    world = fp.deliverable_pr(tmp_path / "pair", monkeypatch)
    base = fx.base_of(world.root, world.story)
    head = world.head
    spec = {"worktree": str(world.tree)}
    config = _config(world)

    # two kept: two commits replay pair by pair onto the same base
    subprocess.run(["git", "checkout", "-q", "--detach", head], cwd=world.tree,
                   check=True)
    _git(world, "-C", str(world.tree), "commit", "--allow-empty", "-qm", "s2")
    two = _git(world, "-C", str(world.tree), "rev-parse", "HEAD").strip()
    _git(world, "update-ref", f"refs/heads/story/{world.story}", two)
    kept = pr._rebase_kept(_ctx(world), world.root, world.story, spec, config,
                           world.tree, base, two, base, two)
    assert kept is not None, "two commits replay pair by pair"
    _git(world, "update-ref", f"refs/heads/story/{world.story}", head)

    # one changed: the target rewrites the line the story's patch carries as
    # its context, so the clean replay's patches differ pair by pair and the
    # pair check refuses the keep (WR-delivery-pr-18)
    changed = fp.deliverable_pr(tmp_path / "changed", monkeypatch)
    base_c = fx.base_of(changed.root, changed.story)
    module = changed.tree / "src" / "module.py"
    text = module.read_text(encoding="utf-8")
    module.write_text(text + "\nthe story's last line\n", encoding="utf-8")
    _git(changed, "-C", str(changed.tree), "commit", "-aqm", "the story appends")
    one_changed = _git(changed, "-C", str(changed.tree), "rev-parse", "HEAD").strip()
    _git(changed, "update-ref", f"refs/heads/story/{changed.story}", one_changed)
    target_module = changed.root / "src" / "module.py"
    target_module.write_text("# module header\n" + target_module.read_text(
        encoding="utf-8"), encoding="utf-8")
    _git(changed, "add", "-A")
    _git(changed, "commit", "-qm", "the target prepends a header")
    _git(changed, "push", "-q", "up", "develop")
    _git(changed, "fetch", "-q", "up")
    fetched = _git(changed, "rev-parse", "refs/remotes/up/develop").strip()
    kept_changed = pr._rebase_kept(_ctx(changed), changed.root, changed.story,
                                   {"worktree": str(changed.tree)}, _config(changed),
                                   changed.tree, base_c, one_changed, fetched,
                                   one_changed)
    # the replay exits 0 and keeps the lengths, but every pair's patch gained
    # the target's line as context: the pair check is what refuses the keep
    assert kept_changed is None, "a changed patch is proved by the pair check"

    # a frozen file the target moved: the blobs differ at P and H'
    frozen = fp.deliverable_pr(tmp_path / "frozen", monkeypatch)
    base_f = fx.base_of(frozen.root, frozen.story)
    fx.commit_on_target(frozen.root, "docs/target-note.md", "frozen on the target\n",
                        "the target's note")
    _git(frozen, "push", "-q", "up", "develop")
    _git(frozen, "fetch", "-q", "up")
    fetched_f = _git(frozen, "rev-parse", "refs/remotes/up/develop").strip()
    evidence = frozen.root / ".factory" / "local" / "evidence" / frozen.story
    for record_path in sorted(evidence.glob("red.*.json")):
        record = json.loads(record_path.read_text(encoding="utf-8"))
        if record.get("passed") or record.get("refreeze"):
            record["frozen"] = [{"file": "docs/target-note.md", "sha": "0" * 64}]
            record_path.write_text(json.dumps(record, sort_keys=True), encoding="utf-8")
    kept_frozen = pr._rebase_kept(_ctx(frozen), frozen.root, frozen.story,
                                  {"worktree": str(frozen.tree)}, _config(frozen),
                                  frozen.tree, base_f, frozen.head, fetched_f,
                                  frozen.head)
    assert kept_frozen is None, "a frozen file moved by the target is not kept"


_BIG = "".join(f"line {i:02d}\n" for i in range(40))
_REPEATED = "x\n" * 12 + _BIG + "x\n" * 12


def _among_repeated(s: str) -> str:
    """The change among repeated lines: six x's, a y, six x's where the
    last twelve x's stood."""
    return s[:-24] + "x\n" * 6 + "y\n" + "x\n" * 6


def test_the_kept_rebase_reads_the_homes_own_words(tmp_path, monkeypatch):
    """The second seat reads the home's fixed words, place count and all
    (ORCH-2162): a replay the target's equal block above the change moves
    — the count's own world, where the byte hash ``git show`` fed saw the
    same text twice and kept — is not kept; the merge form takes the story
    and the lookups judge it. A replay that moves no count is kept as
    before (the rule is one, whichever way the checks answer: within the
    call that rebased the head is merged with no lookup, ``pr.py::
    _waited_and_merged``; when they still run, the next call's lookups
    judge the rebased head)."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    base_f = fx.base_of(world.root, world.story)
    story_tree = world.tree
    spec = {"worktree": str(story_tree)}

    def commit(message: str) -> str:
        _git(world, "-C", str(story_tree), "add", "-A")
        subprocess.run(["git", "-C", str(story_tree), "-c", "user.name=t",
                        "-c", "user.email=t@t", "commit", "-qm", message],
                       check=True, capture_output=True, text=True)
        return _git(world, "-C", str(story_tree), "rev-parse", "HEAD").strip()

    # the story: the repeated file, then the change among its equal lines
    subprocess.run(["git", "checkout", "-q", "--detach", base_f], cwd=story_tree,
                   check=True)
    (story_tree / "src" / "module.py").write_text(_REPEATED, encoding="utf-8")
    story_base = commit("the repeated file")
    (story_tree / "src" / "module.py").write_text(_among_repeated(_REPEATED),
                                                  encoding="utf-8")
    story_head = commit("the story's change")

    # the target adds an equal block above the change, a distinct line
    # between: the count moves, the byte hash does not
    subprocess.run(["git", "checkout", "-q", "--detach", base_f], cwd=story_tree,
                   check=True)
    (story_tree / "src" / "module.py").write_text(
        "x\n" * 9 + "top\n" + _REPEATED, encoding="utf-8")
    moved_target = commit("the target adds an equal block above")
    kept = pr._rebase_kept(_ctx(world), world.root, world.story, spec,
                           _config(world), story_tree, story_base, story_head,
                           moved_target, story_head)
    assert kept is None, \
        "a replay the count moves is refused by the home's own words"

    # the control: a distinct line above alone makes no place and is kept
    subprocess.run(["git", "checkout", "-q", "--detach", base_f], cwd=story_tree,
                   check=True)
    (story_tree / "src" / "module.py").write_text("top\n" + _REPEATED,
                                                  encoding="utf-8")
    same_target = commit("the target adds a distinct line above")
    kept_control = pr._rebase_kept(_ctx(world), world.root, world.story, spec,
                                   _config(world), story_tree, story_base,
                                   story_head, same_target, story_head)
    assert kept_control is not None, \
        "a replay the home reads equal is kept, the one rule unchanged"


def test_an_unmeasurable_pair_is_not_kept(tmp_path, monkeypatch):
    """The second seat's fail-closed branch (co-final-product-427-C1-1):
    a pair the home cannot measure is not kept. A kept rebase is merged in
    the same call with no lookup, so the branch around
    :func:`vsdd.delivery.pr._home_id_of` is the guard against keeping a
    pair the seat cannot measure — where the home's one refusal rises, or
    where git trouble does. The world is the control of
    ``test_the_kept_rebase_reads_the_homes_own_words`` above, whose seat
    answers and whose rebase is kept."""
    from vsdd.state.store import StoreRefused

    world = fp.deliverable_pr(tmp_path, monkeypatch)
    base_f = fx.base_of(world.root, world.story)
    story_tree = world.tree
    spec = {"worktree": str(story_tree)}

    def commit(message: str) -> str:
        _git(world, "-C", str(story_tree), "add", "-A")
        subprocess.run(["git", "-C", str(story_tree), "-c", "user.name=t",
                        "-c", "user.email=t@t", "commit", "-qm", message],
                       check=True, capture_output=True, text=True)
        return _git(world, "-C", str(story_tree), "rev-parse", "HEAD").strip()

    # the control world: the story's change among repeated lines, the
    # target a distinct line above — a rebase the seat's answer keeps
    subprocess.run(["git", "checkout", "-q", "--detach", base_f], cwd=story_tree,
                   check=True)
    (story_tree / "src" / "module.py").write_text(_REPEATED, encoding="utf-8")
    story_base = commit("the repeated file")
    (story_tree / "src" / "module.py").write_text(_among_repeated(_REPEATED),
                                                  encoding="utf-8")
    story_head = commit("the story's change")
    subprocess.run(["git", "checkout", "-q", "--detach", base_f], cwd=story_tree,
                   check=True)
    (story_tree / "src" / "module.py").write_text("top\n" + _REPEATED,
                                                  encoding="utf-8")
    same_target = commit("the target adds a distinct line above")

    def refusal(tree, base, head):
        raise StoreRefused("git_failed", "the stand-in cannot measure")

    def trouble(tree, base, head):
        raise gitrun.GitError("git diff failed at the seat", 128, "")

    for what, raiser in (("the home's refusal", refusal),
                         ("git trouble", trouble)):
        monkeypatch.setattr("vsdd.state.gate_evidence.patch_id", raiser)
        kept = pr._rebase_kept(_ctx(world), world.root, world.story, spec,
                               _config(world), story_tree, story_base,
                               story_head, same_target, story_head)
        assert kept is None, f"{what} at the seat: the unmeasurable pair is not kept"


def test_conflict(tmp_path, monkeypatch):
    """1.4 row 5: a conflicting pull request the rebase cannot keep answers
    ``conflict`` — with the verdict's head and the link (S4 3.2, with pr),
    the outcome is recorded (3.4), a second call before the repair is
    answered conflict again (S4 D2), and after the repair the next call
    merges. The local target lags the remote (D1, WR-delivery-pr-1)."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    _person_commit_on_target(world, "\nchanged on the target\n", "target side")
    _git(world, "update-ref", "refs/heads/develop",
         fx.base_of(world.root, world.story))
    # the story branch holds a merge commit: the rebase form is not tried
    subprocess.run(["git", "commit", "--allow-empty", "-qm", "another"], cwd=world.tree,
                   check=True)
    first = _git(world, "-C", str(world.tree), "rev-parse", "HEAD").strip()
    subprocess.run(["git", "checkout", "-q", "--detach", first], cwd=world.tree,
                   check=True)
    _git(world, "-C", str(world.tree), "merge", "--no-ff", "-q", "-m", "a merge",
         fx.base_of(world.root, world.story))
    subprocess.run(["git", "checkout", "-q", f"story/{STORY}"], cwd=world.tree,
                   check=True)
    subprocess.run(["git", "reset", "-q", "--hard", first], cwd=world.tree, check=True)
    from vsdd.state.cycles import closure_update

    closure_update(world.root, world.cycle, "story", world.story,
                   lambda record: record.setdefault("delivery", {})
                   .update({"hand_commits": [{"commit": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "author": "Te Ammate <t@example.com>"}]}))
    fp.red_by_patch(monkeypatch)
    control.set_checks(world.state_dir, {"1": [fp.one_check("pass")]})
    fx.refresh(world.root, world.story)  # the evidence moves to the merge commit
    reviewed = str((fx.closure_of(world.root, world.story).get("verdict") or {})
                   .get("head", ""))

    out = _work(world)
    assert out["state"] == "conflict", out["error"]
    assert out["changed_files"], out
    assert "resolve these files" in out["detail"]
    # S4 3.2, with pr: the verdict's head and the link travel with the answer
    assert out["reviewed_sha"] == reviewed, out
    assert out["pr"] == fp.pull_link(1)
    # 3.4: the outcome after row 2 is recorded in the closure (WR-delivery-pr-4)
    delivery = fx.closure_of(world.root, world.story)["delivery"]
    assert delivery["state"] == "conflict"
    assert delivery["detail"]

    # S4 D2: before the repair a second call is answered conflict again
    second = _work(world)
    assert second["state"] == "conflict", second["error"]
    assert second["reviewed_sha"] == reviewed and second["pr"] == fp.pull_link(1)

    # the repair step concludes the merge in the story worktree
    subprocess.run(["git", "add", "-A"], cwd=world.tree, check=True)
    subprocess.run(["git", "commit", "-qm", "the repair"], cwd=world.tree, check=True)
    fx.refresh(world.root, world.story)
    out = _work(world)
    assert out["state"] == "merged", out["error"]


def test_clean_merge_in(tmp_path, monkeypatch):
    """The merge form with a clean merge-in (WR-delivery-pr-6, WR-C1-4): the
    target's commit on another file is merged in and committed, and the
    answer is ``conflict`` — with the verdict's head, the link, and the
    target's file among the changed files, the merge base taken against the
    head before the merge-in — and the outcome is recorded."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    _person_commit_on_target(world, "the target moved\n", "target side",
                             rel="docs/target-note.md")
    _git(world, "update-ref", "refs/heads/develop", fx.base_of(world.root, world.story))
    # hand_commits stands, so the rebase form is not tried
    from vsdd.state.cycles import closure_update

    closure_update(world.root, world.cycle, "story", world.story,
                   lambda record: record.setdefault("delivery", {})
                   .update({"hand_commits": [{"commit": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "author": "Te Ammate <t@example.com>"}]}))
    fp.red_by_patch(monkeypatch)
    control.set_checks(world.state_dir, {"1": [fp.one_check("pass")]})
    control.pin_next(world.state_dir, "conflicting")

    out = _work(world)
    assert out["state"] == "conflict", out["error"]
    reviewed = str((fx.closure_of(world.root, world.story).get("verdict") or {})
                   .get("head", ""))
    assert out["reviewed_sha"] == reviewed, out
    assert out["pr"] == fp.pull_link(1)
    # the target's file is named: the merge base is the head before the
    # merge-in, not the merge commit itself (WR-delivery-pr-C1-4)
    assert "docs/target-note.md" in out["changed_files"], out["changed_files"]
    # pr mode's own wording for a committed merge-in (WR-delivery-pr-C1-4)
    assert "integration branch" not in out["detail"]
    delivery = fx.closure_of(world.root, world.story)["delivery"]
    assert delivery["state"] == "conflict"
    assert delivery["detail"]


def test_stale_after_rebase(tmp_path, monkeypatch):
    """``review_stale`` at ``rebiased.to``: after the merge form brought the
    target in, a converged verdict at ``rebased.from`` covers neither the new
    head nor -- its patch changed -- by patch id, and the head it names is an
    ancestor: ``review_stale``, never a refusal and never a substitute."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    base = fx.base_of(world.root, world.story)
    head = world.head

    # the merge form brought the target in: a merge commit whose parents are
    # the story head and the fetched target
    fx.commit_on_target(world.root, "docs/target-note.md", "changed on the target\n",
                        "target side")
    _git(world, "push", "-q", "up", "develop")
    _git(world, "fetch", "-q", "up")
    subprocess.run(["git", "checkout", "-q", "--detach", head], cwd=world.tree,
                   check=True, capture_output=True)
    _git(world, "-C", str(world.tree), "merge", "--no-ff", "-q", "-m", "brought in",
         "refs/remotes/up/develop")
    merged = _git(world, "-C", str(world.tree), "rev-parse", "HEAD").strip()
    _git(world, "update-ref", f"refs/heads/story/{world.story}", merged)

    from vsdd.state.cycles import closure_update

    closure_update(world.root, world.cycle, "story", world.story,
                   lambda record: record.setdefault("delivery", {})
                   .update({"rebased": {"from": head, "to": merged,
                                        "base": base, "onto": base}}))

    spec = {"head": merged, "worktree": str(world.tree)}
    review = checks.review_state_pr(world.root, world.story, spec)
    assert review["kind"] == "stale", review
    assert review["sha"] == head
    # the plain lookup would have called it history rewritten; the rescue of
    # D8 finds the verdict about rebased.from when the patch is unchanged
    different = fp.deliverable_pr(tmp_path / "changed", monkeypatch)
    fp.red_by_patch(monkeypatch)
    subprocess.run(["git", "checkout", "-q", "--detach", different.head],
                   cwd=different.tree, check=True, capture_output=True)
    _git(different, "-C", str(different.tree), "commit", "--allow-empty", "-qm", "x")
    h1 = _git(different, "-C", str(different.tree), "rev-parse", "HEAD").strip()
    _git(different, "update-ref", f"refs/heads/story/{different.story}", h1)
    closure_update(different.root, different.cycle, "story", different.story,
                   lambda record: record.setdefault("delivery", {})
                   .update({"rebased": {"from": different.head, "to": h1,
                                        "base": fx.base_of(different.root,
                                                           different.story),
                                        "onto": fx.base_of(different.root,
                                                           different.story)}}))
    review2 = checks.review_state_pr(different.root, different.story,
                                     {"head": h1, "worktree": str(different.tree)})
    assert review2["kind"] == "covered", review2
    assert review2["sha"] == different.head
    _ = subprocess, base
def test_reset_proofs(tmp_path, monkeypatch):
    """5.3: ``reset --hard H'`` only with the worktree clean, its head P and
    P taken by the remote; each failing proof answers its reason and nothing
    moves."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    before = _git(world, "-C", str(world.tree), "rev-parse", "HEAD")
    cfg = _config(world)

    # a dirty worktree: nothing moves
    (world.tree / "junk.txt").write_text("dirty\n", encoding="utf-8")
    reason = pr._reset_story_worktree(_ctx(world), world.root, world.story, world.tree,
                                      world.head, "f" * 40, world.head, cfg)
    assert reason, "the dirty worktree is a failed proof"
    assert _git(world, "-C", str(world.tree), "rev-parse", "HEAD") == before
    (world.tree / "junk.txt").unlink()

    # the head is not P: nothing moves
    reason = pr._reset_story_worktree(_ctx(world), world.root, world.story, world.tree,
                                      "e" * 40, "f" * 40, world.head, cfg)
    assert reason
    assert _git(world, "-C", str(world.tree), "rev-parse", "HEAD") == before

    # P is not taken by the remote: nothing moves
    reason = pr._reset_story_worktree(_ctx(world), world.root, world.story, world.tree,
                                      world.head, "f" * 40, "e" * 40, cfg)
    assert reason
    assert _git(world, "-C", str(world.tree), "rev-parse", "HEAD") == before

    # the proofs hold: the reset runs, and no reason comes back
    _git(world, "-C", str(world.tree), "commit", "--allow-empty", "-qm", "rebased")
    h_prime = _git(world, "-C", str(world.tree), "rev-parse", "HEAD").strip()
    _git(world, "update-ref", f"refs/heads/story/{world.story}", world.head)
    reason = pr._reset_story_worktree(_ctx(world), world.root, world.story, world.tree,
                                      world.head, h_prime, world.head, cfg)
    assert reason == ""
    assert _git(world, "-C", str(world.tree), "rev-parse", "HEAD").strip() == h_prime


def test_kill_points(tmp_path, monkeypatch):
    """5.2 for the writes of the two forms, in D8's order: ``rebased``,
    ``reset``, ``based`` and the lease push — each killed once, the next call
    ends ``merged`` with the base recorded anew and one ``pr.merged``
    (WR-delivery-pr-3). The resumption runs before admission, so a kill at
    ``reset`` or ``based`` is finished by it, whatever the rows would read."""
    for point in ("rebased", "reset", "based", "leased"):
        world = fp.deliverable_pr(tmp_path / f"kill-{point}", monkeypatch)
        fp.remote_choice(monkeypatch)
        _person_commit_on_target(world, "changed on the target\n", "target side",
                                 rel="docs/target-note.md")
        fp.red_by_patch(monkeypatch)
        fp.stamp_red_patch(world.root, world.story)
        control.set_checks(world.state_dir, {"1": [fp.one_check("pass")]})
        control.pin_next(world.state_dir, "conflicting")

        def raiser(name, _point=point):
            if name == _point:
                raise RuntimeError(f"killed at {name}")

        monkeypatch.setattr(pr.local, "point", raiser)
        with pytest.raises(RuntimeError):
            _work(world)
        monkeypatch.setattr(pr.local, "point", lambda name: None)
        out = _work(world)
        assert out["state"] == "merged", (point, out["error"])
        rebased = _rebased_of(world)
        assert _base_of(world) == rebased["onto"], "record_base(N) stands"
        merged_events = [one for one in fp.event_log(world.root)
                         if one["type"] == "pr.merged"]
        assert len(merged_events) == 1, point


def test_kill_points_owed_build(tmp_path, monkeypatch):
    """5.2 with D8's build owed (WR-delivery-pr-C1-2): with a build that
    fails, a kill at every point of the kept rebase's path — and a plain run
    with no kill — ends ``ci_failed``: the resumption runs the owed build
    before anything merges. The build runs before the lease push (D8's
    order), so at every kill point the bare repository's story branch and
    ``delivery.pushed`` are still the pushed head."""
    def prepare(world):
        fp.remote_choice(monkeypatch)
        _person_commit_on_target(world, "changed on the target\n", "target side",
                                 rel="docs/target-note.md")
        fp.red_by_patch(monkeypatch)
        fp.stamp_red_patch(world.root, world.story)
        _repo.set_keys(world.root, "commands", build="exit 3")
        control.set_checks(world.state_dir, {"1": [fp.one_check("pass")]})
        control.pin_next(world.state_dir, "conflicting")

    # no kill: the build fails at its place in D8's order
    world = fp.deliverable_pr(tmp_path / "build-no-kill", monkeypatch)
    prepare(world)
    out = _work(world)
    assert out["state"] == "ci_failed", out
    assert out["detail"] == "the build failed"

    for point in ("pushed", "pushed_recorded", "rebased", "reset", "based"):
        world = fp.deliverable_pr(tmp_path / f"build-{point}", monkeypatch)
        prepare(world)

        def raiser(name, _point=point):
            if name == _point:
                raise RuntimeError(f"killed at {name}")

        monkeypatch.setattr(pr.local, "point", raiser)
        with pytest.raises(RuntimeError):
            _work(world)
        monkeypatch.setattr(pr.local, "point", lambda name: None)
        out = _work(world)
        assert out["state"] == "ci_failed", (point, out)
        assert out["detail"] == "the build failed", point
        delivery = fx.closure_of(world.root, world.story)["delivery"]
        assert delivery["state"] == "ci_failed", point
        # the owed build runs before the push: the remote's story branch and
        # delivery.pushed hold the pushed head, never a failing head
        still = _git(world, "-C", str(world.bare), "rev-parse",
                     f"refs/heads/story/{STORY}").strip()
        assert still == world.head, (point, still)
        assert _pushed_of(world) == world.head, point


def test_reset_proof_refuses(tmp_path, monkeypatch):
    """5.3 through the delivery: a failed proof of the reset stops before the
    build and the push — the remote and ``delivery.pushed`` keep the pushed
    head (WR-delivery-pr-14)."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    _person_commit_on_target(world, "changed on the target\n", "target side",
                             rel="docs/target-note.md")
    fp.red_by_patch(monkeypatch)
    control.set_checks(world.state_dir, {"1": [fp.one_check("pass")]})
    control.pin_next(world.state_dir, "conflicting")

    real = checks.clean_worktree
    seen = {"n": 0}

    def flaky(tree, config):
        seen["n"] += 1
        if seen["n"] >= 2:          # row 6 passes; the reset's proof fails
            return ["junk.txt"]
        return real(tree, config)

    monkeypatch.setattr(checks, "clean_worktree", flaky)
    out = _work(world)
    assert out["state"] == "refused", out["error"]
    assert "could not take the rebased head" in out["error"]
    # nothing moved: the remote holds the pushed head and so does the closure
    still = _git(world, "-C", str(world.bare),
                 "rev-parse", f"refs/heads/story/{STORY}").strip()
    assert still == world.head
    assert _pushed_of(world) == world.head
    assert _rebased_of(world), "the kept rebase is recorded"


def test_update_push_states(tmp_path, monkeypatch):
    """5.1 (WR-delivery-pr-12): a failing fetch inside the update forms is
    P13c, never a crash and never 'was not taken'."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    _person_commit_on_target(world, "\nchanged on the target\n", "target side")
    subprocess.run(["git", "commit", "--allow-empty", "-qm", "another"], cwd=world.tree,
                   check=True)
    from vsdd.state.cycles import closure_update

    closure_update(world.root, world.cycle, "story", world.story,
                   lambda record: record.setdefault("delivery", {})
                   .update({"hand_commits": [{"commit": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "author": "Te Ammate <t@example.com>"}]}))
    fp.red_by_patch(monkeypatch)
    control.set_checks(world.state_dir, {"1": [fp.one_check("pass")]})

    def broken_fetch(ctx, remote_name, branch, **kw):
        raise remote.RemoteError("the fetch of the target failed")

    monkeypatch.setattr(remote, "fetch", broken_fetch)
    out = _work(world)
    assert out["state"] == "refused", out["error"]
    assert "unknown" in out["error"]
    # the refusal carries the pull request's link (WR-delivery-pr-17)
    assert out["pr"] == fp.pull_link(1), out


def test_arrived_push_state_answers_p13b(tmp_path, monkeypatch):
    """5.1 (WR-delivery-pr-12): the forms' push whose commits arrived is
    P13b, and the arrived commits are brought in and answered ``conflict``
    (A2, D1) — the one mapping at every push."""
    from vsdd.state.cycles import closure_update

    world2 = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    # the target's commit touches another file: the merge form's merge-in is
    # clean, so its push carries a head of its own
    _person_commit_on_target(world2, "the target moved\n", "target side",
                             rel="docs/target-note.md")
    closure_update(world2.root, world2.cycle, "story", world2.story,
                   lambda record: record.setdefault("delivery", {})
                   .update({"hand_commits": [{"commit": "a" * 40, "author": "Te Ammate <t@example.com>"}]}))
    fp.red_by_patch(monkeypatch)
    control.set_checks(world2.state_dir, {"1": [fp.one_check("pass")]})
    control.pin_next(world2.state_dir, "conflicting")
    real_push = remote.push

    def arriving(ctx, tree, remote_name, branch, head, *, pushed="", lease="", **kw):
        if head != world2.head:     # the forms' push, not the main push
            # a teammate's commit lands on the remote branch meanwhile
            theirs = _git(world2, "-C", str(world2.bare), "-c", "user.name=t",
                          "-c", "user.email=t@t", "commit-tree",
                          f"{world2.head}^{{tree}}", "-p", world2.head).strip()
            _git(world2, "-C", str(world2.bare), "update-ref",
                 f"refs/heads/story/{STORY}", theirs)
            return remote.ARRIVED, "a teammate's commit is on the branch"
        return real_push(ctx, tree, remote_name, branch, head, pushed=pushed,
                         lease=lease)

    monkeypatch.setattr(remote, "push", arriving)
    out = _work(world2)
    assert out["state"] == "conflict", out
    delivery = fx.closure_of(world2.root, world2.story).get("delivery") or {}
    ids = [one["commit"] for one in delivery.get("hand_commits", [])]
    assert len(ids) == 2, delivery  # the stand-in's and the teammate's
    # the answer carries the pull request's link (WR-delivery-pr-17)
    assert out["pr"] == fp.pull_link(1), out


def test_defects_reach_the_empty_row(tmp_path, monkeypatch):
    """5.1 (WR-delivery-pr-13): a refused closure write of ``pushed`` is
    answered and logged, never swallowed, while a defect in the write is no
    refusal and reaches the job layer's ``""`` row; a defective closure read
    is the job layer's ``""`` row; the job's limit raises through the host
    call and the build; the handlers answer no defect of their own."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    # the projects are built before the writes are patched: a fixture build
    # writes closures itself
    world3 = fp.deliverable_pr(tmp_path / "write-defect", monkeypatch)
    fp.remote_choice(monkeypatch)
    world2 = fp.deliverable_pr(tmp_path / "defect", monkeypatch)
    fp.remote_choice(monkeypatch)
    from vsdd.gates.jobs import JobTimeout
    from vsdd.state import cycles
    from vsdd.state.store import StoreRefused

    real_update = cycles.closure_update

    def refusing_pushed_update(root, cycle, workflow, subject, mutate):
        probe = {}
        mutate(probe)
        if "pushed" in (probe.get("delivery") or {}):
            raise StoreRefused("refused", "the store refused the write")
        return real_update(root, cycle, workflow, subject, mutate)

    monkeypatch.setattr(cycles, "closure_update", refusing_pushed_update)
    out = _work(world)
    assert out["state"] == "refused", out["error"]
    assert "could not record the push" in out["error"]

    # a defect in the closure write is no refusal: it reaches the "" row
    # (WR-delivery-pr-13)
    def defective_update(*args, **kw):
        raise TypeError("the closure write is defective")

    monkeypatch.setattr(cycles, "closure_update", defective_update)
    with pytest.raises(TypeError):
        _work(world3)

    # a defective closure read: the "" row, never a silently empty delivery
    def defective(*args, **kw):
        raise RuntimeError("the closure does not parse")

    monkeypatch.setattr(cycles, "closure_find", defective)
    with pytest.raises(RuntimeError):
        _work(world2)

    # the job's limit raises through the host call (no P12) and the build
    _repo.set_keys(world.root, "commands", build="echo built")

    def late(command, **kw):
        raise JobTimeout("the job ran over its limit")

    ctx = fx.job_context(world.root, world.story, world.run)
    host_run = host.job_run(ctx)
    monkeypatch.setattr(ctx, "run", late)
    with pytest.raises(JobTimeout):
        host_run(["gh", "pr", "view", "1"])
    with pytest.raises(JobTimeout):
        pr._run_build(ctx, Path(world.tree))

    # a defect of the runner or the build is no host answer and no false
    # time limit: it reaches the "" row as raised (WR-delivery-pr-13)
    def broken(command, **kw):
        raise TypeError("the runner is defective")

    monkeypatch.setattr(ctx, "run", broken)
    with pytest.raises(TypeError):
        host_run(["gh", "pr", "view", "1"])
    with pytest.raises(TypeError):
        pr._run_build(ctx, Path(world.tree))

def _config(world):
    from pathlib import Path

    from vsdd.config import load

    return load(Path(world.root) / ".factory" / "factory.toml")


def _ctx(world):
    return fx.job_context(world.root, world.story, world.run)
