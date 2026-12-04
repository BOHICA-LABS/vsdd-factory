"""The landing of a release branch (plan widen/wave-4/release.md 3.6; the
rd tests of section 7): local mode, the home of the integration worktree,
and ``pr`` mode over the ``gh`` double."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from . import release_cmd_project as rcp
from .delivery_fixtures import CYCLE  # noqa: F401 - re-exported

from vsdd.gates import release as RL
from vsdd.gates import release_land as RD
from vsdd.state.worktrees import is_ancestor


def _git(root, *args: str, check: bool = True) -> str:
    done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    if check and done.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {done.stderr}")
    return done.stdout.strip()


def _seed_double(tmp_path, monkeypatch, root, bare) -> Path:
    """The ``gh`` double first on PATH, its state seeded with the bare."""
    from tests.doubles.gh import control

    state_dir = Path(tmp_path) / "gh-double"
    control.seed(state_dir, bare)
    double_dir = Path(__file__).resolve().parents[1] / "doubles" / "gh"
    monkeypatch.setenv("PATH", f"{double_dir}{os.pathsep}{os.environ.get('PATH', '')}")
    monkeypatch.setenv("GH_DOUBLE_STATE", str(state_dir))
    return state_dir


def _rel(ns):
    ctx = rcp.job_of(ns.root, ns.run, ns.cycle)
    from vsdd.config import load

    return RL.Rel(ctx=ctx, config=load(ns.root / ".factory" / "factory.toml"),
                  cycle=ns.cycle, run_id=ns.run, session="s")


def _with_release_commit(ns, rel):
    """The commit part run once: ``W`` and ``release.commit`` stand."""
    step = RL.part_commit(rel)
    assert step.done, step
    return RL.rel_R(rel)


def test_local_merge(tmp_path):
    """``rd::local_merge``: absent created, ancestor fast-forwarded, the
    release already in the branch found so, a diverged branch merged, a
    conflicting branch answered ``conflict`` with the tree clean."""
    ns = rcp.make(tmp_path)
    rel = _rel(ns)
    root = ns.root
    R = _with_release_commit(ns, rel)
    rb = rel.branch_release  # the sample's release branch is develop

    # the release already in the branch: found so, nothing moves
    landing = RD.land(rel, rb, title="t")
    assert landing.state == "landed" and landing.commit == _git(root, "rev-parse", rb)

    # a diverged branch is merged in the integration worktree
    rival = _git(root, "rev-parse", "develop")
    divergence = rcp.hs_commit(root, "a diverging commit on the branch")
    landing = RD.land(rel, rb, title="t")
    assert landing.state == "landed", landing
    merged = landing.commit
    assert is_ancestor(root, rival, merged) and is_ancestor(root, R, merged)
    assert _git(root, "rev-parse", rb) == merged
    # the tree of the integration worktree is clean after the landing
    integration = root / ".worktrees" / "_integration"
    assert _git(integration, "status", "--porcelain") == ""

    # a conflicting branch: the landing answers conflict, the merge aborted.
    # The rival diverges at the approved commit (a branch that already holds
    # the release is landed, never merged)
    _git(root, "checkout", "-q", "-b", "rival", rel.A)
    (root / rcp.PACKAGE_DIR / "package.json").write_text('{"version": "x"}\n',
                                                         encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "a rival version line")
    rival = _git(root, "rev-parse", "rival")
    _git(root, "update-ref", f"refs/heads/{rb}", rival)
    landing = RD.land(rel, rb, title="t")
    assert landing.state == "conflict", landing
    assert _git(root, "rev-parse", rb) == rival
    assert _git(integration, "status", "--porcelain") == ""
    _ = divergence


def test_a_refused_merge_is_not_a_conflict(tmp_path, monkeypatch):
    """``rd`` (WR-release-6): the merge's own refusal is a ``refused``
    landing carrying git's line — ``conflict`` is unmerged entries alone,
    and the M-CONFLICT text stays out of the refusal."""
    ns = rcp.make(tmp_path)
    rel = _rel(ns)
    root = ns.root
    _with_release_commit(ns, rel)
    rival = _git(root, "commit-tree", "HEAD^{tree}", "-m", "a rival commit",
                 "-p", _git(root, "rev-parse", "develop"))
    _git(root, "update-ref", "refs/heads/side", rival)
    from vsdd.delivery import local

    def refused_merge(ctx, cwd, *words):
        return 1, "fatal: the merge cannot be taken here"

    monkeypatch.setattr(local, "hook_git", refused_merge)
    landing = RD.land(rel, "side", title="Release 1.3.0 into side")
    assert landing.state == "refused", landing
    assert "the merge cannot be taken here" in landing.error, landing
    assert "does not merge into" not in landing.error, landing
    assert _git(root, "rev-parse", "refs/heads/side") == rival


def test_local_absent_and_ancestor(tmp_path):
    """3.6: a branch absent is created at the release commit with
    ``create``; a branch at an ancestor is fast-forwarded from the head
    that was read; created only from absence — an existing branch is not
    overwritten (5.3, the empty old value)."""
    ns = rcp.make(tmp_path)
    rel = _rel(ns)
    root = ns.root
    R = _with_release_commit(ns, rel)
    landing = RD.land(rel, "absent-branch", title="t", create=True)
    assert landing.state == "landed" and landing.commit == R
    assert _git(root, "rev-parse", "refs/heads/absent-branch") == R

    # a branch at an ancestor of the release commit is fast-forwarded
    parent = _git(root, "rev-parse", f"{R}^")
    _git(root, "update-ref", "refs/heads/anc-branch", parent)
    landing = RD.land(rel, "anc-branch", title="t2")
    assert landing.state == "landed", landing
    assert landing.commit == R
    assert _git(root, "rev-parse", "refs/heads/anc-branch") == R

    # a branch that exists is never created over: the landing refuses and
    # the branch stands (5.3; the create carries the empty old value)
    _git(root, "update-ref", "refs/heads/keeper", _git(root, "rev-parse", R))
    keeper = _git(root, "rev-parse", "refs/heads/keeper")
    landing = RD.land(rel, "keeper", title="t3", create=True)
    assert landing.state == "landed", landing  # it holds R already: found so
    assert _git(root, "rev-parse", "refs/heads/keeper") == keeper


def test_land_moves_again_when_the_branch_moves(tmp_path, monkeypatch):
    """``rd`` (WR-release-8): a branch that moves between the head read and
    the move is decided again from its new head, so the commit that reached
    it in between is kept — the landing starts from the top,
    ``MOVE_ATTEMPTS`` times."""
    ns = rcp.make(tmp_path)
    rel = _rel(ns)
    root = ns.root
    R = _with_release_commit(ns, rel)
    real_head_of = RD._head_of
    state = {"first": True}

    def competitor_joins(branch, at):
        head = real_head_of(branch, at)
        if state["first"] and branch == "side":
            state["first"] = False
            # a person's commit lands on the branch while the call waits
            _git(root, "update-ref", "refs/heads/side",
                 _git(root, "commit-tree", "HEAD^{tree}", "-m",
                      "a person's competing commit",
                      "-p", _git(root, "rev-parse", "refs/heads/side")))
        return head

    # the branch stands at an ancestor first: without the race it would
    # fast-forward; with it, the landing merges the competitor's commit in
    _git(root, "update-ref", "refs/heads/side", _git(root, "rev-parse", f"{R}^"))
    side_head = _git(root, "rev-parse", "refs/heads/side")
    monkeypatch.setattr(RD, "_head_of", competitor_joins)
    landing = RD.land(rel, "side", title="Release 1.3.0 into side")
    monkeypatch.undo()
    assert landing.state == "landed", landing
    # the competitor's commit is kept, and the release commit is in
    assert is_ancestor(root, side_head, landing.commit), landing
    assert is_ancestor(root, R, landing.commit), landing
    # the tree of the integration worktree is clean after the landing
    integration = root / ".worktrees" / "_integration"
    assert _git(integration, "status", "--porcelain") == ""


def _stale_stand_in(root, state):
    """A ``move_branch`` stand-in (WR-release-8): on the first call a
    competitor's commit lands on the branch, then the real ``move_branch``
    runs and answers ``stale`` — the branch moved under the lock. The
    competitor's commit is recorded in ``state['competitor']``."""
    from vsdd.delivery import local

    real = local.move_branch

    def move(ctx, branch, old, new):
        if state["armed"]:
            state["armed"] = False
            head = _git(root, "rev-parse", f"refs/heads/{branch}")
            competitor = _git(root, "commit-tree", "HEAD^{tree}", "-m",
                              "a competitor's commit", "-p", head)
            _git(root, "update-ref", f"refs/heads/{branch}", competitor)
            state["competitor"] = competitor
        return real(ctx, branch, old, new)

    return move


def test_the_fast_forward_move_answers_stale_and_starts_again(tmp_path,
                                                              monkeypatch):
    """``rd`` (WR-release-8), the fast-forward form: the branch stands at an
    ancestor of the release commit; a competitor's commit lands while the
    move is decided, the real move answers ``stale``, and the landing starts
    again from the head that is there now — the competitor's commit is an
    ancestor of the landed head."""
    ns = rcp.make(tmp_path)
    rel = _rel(ns)
    root = ns.root
    R = _with_release_commit(ns, rel)
    from vsdd.delivery import local

    state = {"armed": True}
    monkeypatch.setattr(local, "move_branch", _stale_stand_in(root, state))
    _git(root, "update-ref", "refs/heads/side", _git(root, "rev-parse", f"{R}^"))
    side_head = _git(root, "rev-parse", "refs/heads/side")
    landing = RD.land(rel, "side", title="Release 1.3.0 into side")
    assert landing.state == "landed", landing
    assert is_ancestor(root, side_head, landing.commit), landing
    assert is_ancestor(root, R, landing.commit), landing
    # the competitor's commit is kept: it is an ancestor of the landed head
    assert is_ancestor(root, state["competitor"], landing.commit), landing
    assert landing.commit != R


def test_the_merged_move_answers_stale_and_starts_again(tmp_path, monkeypatch):
    """``rd`` (WR-release-8), the merge form: the branch is diverged already;
    a competitor's commit lands while the merge's move is decided, the real
    move answers ``stale``, and the landing starts again — the competitor's
    commit is an ancestor of the landed head."""
    ns = rcp.make(tmp_path)
    rel = _rel(ns)
    root = ns.root
    R = _with_release_commit(ns, rel)
    from vsdd.delivery import local

    rival = _git(root, "commit-tree", "HEAD^{tree}", "-m", "a rival commit",
                 "-p", _git(root, "rev-parse", "develop"))
    _git(root, "update-ref", "refs/heads/side", rival)
    state = {"armed": True}
    monkeypatch.setattr(local, "move_branch", _stale_stand_in(root, state))
    landing = RD.land(rel, "side", title="Release 1.3.0 into side")
    assert landing.state == "landed", landing
    assert is_ancestor(root, rival, landing.commit), landing
    assert is_ancestor(root, R, landing.commit), landing
    # the competitor's commit is kept: it is an ancestor of the landed head
    assert is_ancestor(root, state["competitor"], landing.commit), landing
    assert landing.commit != R


def test_cannot(tmp_path, monkeypatch):
    """``rd::cannot`` (5.1): ``_integration`` not the tool's is refused with
    the branch head unchanged; ``move_branch`` answering ``dirty`` is
    M-DIRTY; a branch that answers ``stale`` every time is refused with
    ``<b> keeps moving``."""
    ns = rcp.make(tmp_path)
    rel = _rel(ns)
    root = ns.root
    R = _with_release_commit(ns, rel)
    _git(root, "update-ref", "refs/heads/side", _git(root, "rev-parse", f"{R}^"))
    before = _git(root, "rev-parse", "refs/heads/side")
    # .worktrees/_integration is not the tool's: refused, nothing moved
    integration = root / ".worktrees" / "_integration"
    integration.mkdir(parents=True, exist_ok=True)
    (integration / "someone.txt").write_text("someone else's\n", encoding="utf-8")
    landing = RD.land(rel, "side", title="t")
    assert landing.state == "refused", landing
    assert "not the tool's" in landing.error, landing
    assert _git(root, "rev-parse", "refs/heads/side") == before
    shutil.rmtree(integration)
    # move_branch answering dirty: M-DIRTY, the branch stands
    from vsdd.delivery import local

    def dirty(ctx, branch, old, new):
        return "dirty", ("the checkout of .worktrees/_integration is dirty: "
                         "commit or discard the changes")

    monkeypatch.setattr(local, "move_branch", dirty)
    landing = RD.land(rel, "side", title="t")
    assert landing.state == "refused", landing
    assert "dirty" in landing.error, landing
    assert _git(root, "rev-parse", "refs/heads/side") == before

    def stale(ctx, branch, old, new):
        return "stale", before

    monkeypatch.setattr(local, "move_branch", stale)
    landing = RD.land(rel, "side", title="t2")
    assert landing.state == "refused", landing
    assert landing.error.startswith("side keeps moving"), landing
    assert _git(root, "rev-parse", "refs/heads/side") == before


def test_created_only_from_absence(tmp_path, monkeypatch):
    """``rd::proofs`` (5.3): the create carries the empty old value, so a
    branch that exists is never created over — the landing refuses and the
    branch stands (the update-ref-without-the-old-value break)."""
    ns = rcp.make(tmp_path)
    rel = _rel(ns)
    root = ns.root
    _with_release_commit(ns, rel)
    keeper = _git(root, "rev-parse", "develop")
    _git(root, "update-ref", "refs/heads/keeper", keeper)
    real_head_of = RD._head_of

    def lying(branch, at):
        # the branch reads as absent, as in a race with its creation
        return "" if branch == "keeper" else real_head_of(branch, at)

    monkeypatch.setattr(RD, "_head_of", lying)
    landing = RD.land(rel, "keeper", title="t", create=True)
    assert landing.state == "refused", landing
    assert "could not be created" in landing.error, landing
    assert _git(root, "rev-parse", "refs/heads/keeper") == keeper


# --------------------------------------------------------------------- pr ---


def test_pr_lands_through_pull_requests(tmp_path, monkeypatch):
    """Row 5 on the double: the landing opens a pull request of the release
    branch and merges it; no branch of the target's is pushed (the event
    log's reading is asserted, WR-release-11)."""
    from ._repo import set_keys

    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    ns = rcp.make(tmp_path, mode="pr", remote=True)
    root = ns.root
    set_keys(root, "release", github_release=False)
    set_keys(root, "delivery", ci="none")
    rel = _rel(ns)
    R = _with_release_commit(ns, rel)

    bare = root.parent / "remote.git"

    # the release branch pushed, a pull request opened and merged
    from vsdd.delivery import remote as _remote
    from vsdd.delivery.pr import chosen_remote_name

    remote_name = chosen_remote_name(root, rel.branch_release)
    _remote.push(rel.ctx, root, remote_name, rel.branch_work, R)
    state_dir = _seed_double(tmp_path, monkeypatch, root, bare)

    # a push of a branch the landing lands is the local mode's move: here
    # every landing goes through a pull request, so none but the release
    # branch's own push is seen (which the call before the landing made)
    pushes: list[str] = []
    real_push = _remote.push

    def spying_push(ctx, tree, name, branch, head, **kw):
        pushes.append(str(branch))
        return real_push(ctx, tree, name, branch, head, **kw)

    monkeypatch.setattr(_remote, "push", spying_push)

    # the double needs no checks with CI not required; land the target
    landing = RD.land(rel, rel.branch_release, title="Release 1.3.0")
    assert landing.state == "landed", landing
    assert landing.pr, landing
    after = _git(bare, "rev-parse", "develop")
    assert after == landing.commit
    # the release branch is at R on the remote; the target moved by the
    # host's merge, never by a push of this clone: no push happened at all
    assert pushes == [], pushes
    closure = rcp.release_of(root, ns.cycle)
    entries = [entry for entry in closure.get("landed") or []
               if entry["branch"] == rel.branch_release]
    assert entries and entries[0]["pr"], closure
    assert entries[0]["commit"] == landing.commit and landing.commit
    # the merge was asked at the release commit: the double's event log
    # carries the head the merge was matched at, and it is R (WR-release-11)
    from tests.doubles.gh import control

    merges = [one["argv"] for one in control.calls(state_dir)
              if "--match-head-commit" in one.get("argv", [])]
    assert merges, control.calls(state_dir)
    argv = merges[0]
    assert argv[argv.index("--match-head-commit") + 1] == R, argv


def test_pr_resume_pushes_the_work_branch_again(tmp_path, monkeypatch):
    """``rd::pr_resume`` (3.6): the release branch a host deleted after the
    merge is pushed again when the landing needs it, never refused."""
    from ._repo import set_keys
    from vsdd.delivery import remote as _remote
    from vsdd.delivery.pr import chosen_remote_name

    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    ns = rcp.make(tmp_path / "resume", mode="pr", remote=True)
    root = ns.root
    set_keys(root, "release", github_release=False)
    set_keys(root, "delivery", ci="none")
    rel = _rel(ns)
    R = _with_release_commit(ns, rel)
    remote_name = chosen_remote_name(root, rel.branch_release)
    _remote.push(rel.ctx, root, remote_name, rel.branch_work, R)
    _seed_double(tmp_path, monkeypatch, root, root.parent / "remote.git")
    # the host deletes the merged head: W is gone from the remote
    bare = root.parent / "remote.git"
    _git(bare, "update-ref", "-d", f"refs/heads/{rel.branch_work}")
    pushed = []
    real_push = _remote.push

    def spying_push(ctx, tree, name, branch, head, **kw):
        pushed.append(str(branch))
        return real_push(ctx, tree, name, branch, head, **kw)

    monkeypatch.setattr(_remote, "push", spying_push)
    landing = RD.land(rel, rel.branch_release, title="Release 1.3.0")
    assert landing.state == "landed", landing
    assert pushed == [rel.branch_work], pushed  # W, pushed again; no other
    assert _git(bare, "rev-parse", f"refs/heads/{rel.branch_work}") == R


def test_pr_waits_for_ci_and_reports_its_failure(tmp_path, monkeypatch):
    """``rd::pr_faults`` (3.6): the landing waits for the pull request's
    checks when ``delivery.ci`` requires them, and a failed check refuses
    the landing with the failing check's link (the CI-never-waited break)."""
    from ._repo import set_keys
    from tests.doubles.gh import control
    from vsdd.delivery import remote as _remote
    from vsdd.delivery import pr as pr_mod

    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    ns = rcp.make(tmp_path / "ci", mode="pr", remote=True)
    root = ns.root
    set_keys(root, "release", github_release=False)
    set_keys(root, "delivery", ci="required", ci_wait_minutes=1)
    rel = _rel(ns)
    R = _with_release_commit(ns, rel)
    from vsdd.delivery.pr import chosen_remote_name

    remote_name = chosen_remote_name(root, rel.branch_release)
    _remote.push(rel.ctx, root, remote_name, rel.branch_work, R)
    bare = root.parent / "remote.git"
    state_dir = _seed_double(tmp_path, monkeypatch, root, bare)
    monkeypatch.setattr(pr_mod, "CI_POLL", 0.05)
    # the pull request's checks answer pass: the landing waits and lands
    control.set_checks(state_dir, {"1": [{"name": "ci/loop", "bucket": "pass",
                                          "link": "http://x/1"}]})
    landing = RD.land(rel, rel.branch_release, title="Release 1.3.0")
    assert landing.state == "landed", landing
    # a failing check on the next pull request is reported, never merged over
    control.set_checks(state_dir, {"2": [{"name": "ci/loop", "bucket": "fail",
                                          "link": "http://x/2"}]})
    _git(bare, "update-ref", "refs/heads/shared-ci", _git(bare, "rev-parse",
                                                          "develop"))
    landing = RD.land(rel, "shared-ci", title="Release 1.3.0 onward")
    assert landing.state == "refused", landing
    assert "the checks of pull request" in landing.error, landing
    assert "ci/loop" in landing.error, landing


def test_pr_conflict_and_faults(tmp_path, monkeypatch):
    """``rd::pr_conflict``, ``::pr_faults``: a conflicting pull request
    answers ``conflict`` with its link; a remote the host cannot serve is
    refused with the host's line."""
    from ._repo import set_keys
    from vsdd.delivery import remote as _remote
    from vsdd.delivery.pr import chosen_remote_name

    ns = rcp.make(tmp_path / "one", mode="pr", remote=True)
    root = ns.root
    set_keys(root, "release", github_release=False)
    set_keys(root, "delivery", ci="none")
    rel = _rel(ns)
    R = _with_release_commit(ns, rel)
    remote_name = chosen_remote_name(root, rel.branch_release)
    _seed_double(tmp_path, monkeypatch, root, root.parent / "remote.git")
    _remote.push(rel.ctx, root, remote_name, rel.branch_work, R)
    # a rival change on the remote's branch: the pull request conflicts
    rival = root / rcp.PACKAGE_DIR / "package.json"
    rival.write_text('{"version": "rival"}\n', encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "a rival change")
    _remote.push(rel.ctx, root, remote_name, rel.branch_release,
                 _git(root, "rev-parse", "develop"))
    landing = RD.land(rel, rel.branch_release, title="Release 1.3.0")
    assert landing.state == "conflict", landing

    # a remote the host module cannot serve
    ns2 = rcp.make(tmp_path / "two", mode="pr", remote=True)
    set_keys(ns2.root, "release", github_release=False)
    set_keys(ns2.root, "delivery", ci="none")
    rel2 = _rel(ns2)
    RL.part_commit(rel2)
    from vsdd.state.store import git as git_run

    git_run(ns2.root, "remote", "rename", "up", "notahost")
    _git(ns2.root, "config", "remote.notahost.url", "https://gitlab.com/a/b.git")
    landing = RD.land(rel2, rel2.branch_release, title="t")
    assert landing.state == "refused", landing


def test_pr_hotfix_runs_through_the_job(tmp_path, monkeypatch):
    """``rd::pr_hotfix`` (1.4 row 5): the hotfix release through the whole
    job in ``pr`` mode: ``W`` and the tag pushed, pull requests for the
    integration branch and the hotfix branch merged at the release commit,
    and no branch but ``W`` pushed."""
    import os
    from pathlib import Path

    from ._repo import set_keys
    from tests.doubles.gh import control
    from vsdd.delivery import remote as _remote

    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    ns = rcp.hotfix_opened(tmp_path / "prhotfix")
    root = ns.root
    set_keys(root, "delivery", mode="pr")
    set_keys(root, "delivery", ci="none")
    set_keys(root, "release", github_release=False)
    bare = root.parent / "remote.git"
    _git(root, "init", "--bare", "-b", "develop", str(bare))
    _git(root, "config", f"url.{bare}.insteadOf",
         "https://github.com/acme/tally.git")
    _git(root, "remote", "add", "up", "https://github.com/acme/tally.git")
    _git(root, "push", "-u", "up", "develop")
    _git(root, "push", "up", f"refs/heads/{ns.target}:refs/heads/{ns.target}")
    state_dir = tmp_path / "gh-double-prhotfix"
    control.seed(state_dir, bare)
    double_dir = Path(__file__).resolve().parents[1] / "doubles" / "gh"
    monkeypatch.setenv("PATH", f"{double_dir}{os.pathsep}{os.environ.get('PATH', '')}")
    monkeypatch.setenv("GH_DOUBLE_STATE", str(state_dir))

    pushes: list[str] = []
    real_push = _remote.push

    def spying_push(ctx, tree, name, branch, head, **kw):
        pushes.append(str(branch))
        return real_push(ctx, tree, name, branch, head, **kw)

    monkeypatch.setattr(_remote, "push", spying_push)

    answer = rcp.work(root, ns.cycle, ns.run)
    assert answer["ok"] and answer["state"] == "published", answer
    assert answer["version"] == "1.2.1" and answer["tag"] == "v1.2.1", answer
    release_commit = _git(bare, "rev-parse", "refs/tags/v1.2.1^{}")
    for branch in ("develop", ns.target):
        head = _git(bare, "rev-parse", f"refs/heads/{branch}")
        assert head == release_commit or is_ancestor(
            root, release_commit, head), (branch, head, release_commit)
    assert rcp.release_of(root, ns.cycle)["merge_back"] == "landed"
    # only the tool's own branch was pushed, by the job's parts
    assert set(pushes) == {"release-1.2.1"}, pushes
    # the local W is removed once the target holds the release
    gone = subprocess.run(["git", "show-ref", "--verify", "--quiet",
                           "refs/heads/release-1.2.1"], cwd=root).returncode
    assert gone == 1, gone
