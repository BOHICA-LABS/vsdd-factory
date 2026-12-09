"""The close-out's last product round co-final-product-170 (2026-12-07), its
two entries in one file, both measured through the real git of a real
project.

fix-feature-dead-end-C2-5: ``worktrees._classified`` appended git's stderr
to a GitError message that already ends with it, so every relayed answer
carried git's sentence twice; a refused ``git worktree remove`` now says
``contains modified or untracked files`` once.

ORCH-672: under pull-request delivery a hotfix cycle's target is read where
the delivery moved it — the remote head of ``hotfix/<version>`` after a
fetch, as ``target_head`` reads the integration branch's (decision D33-13)
— and where the remote lacks the branch, the local head, as before. The
ride of ORCH-673: the head is read by ``refs/heads/<branch>``, never by the
branch's short name, which a tag of the same name shadows.

The further pass r2 (2026-12-09): the hotfix opening makes the branch and
reads no remote (C2-1, C1-2's call-site half), the verify close binds the
remote-tracking ref its target was read at (ORCH-672's remaining half), and
``_remote_lacks`` is reached where the fetch was refused and ls-remote
exits 0, while a fetch that spent its budget is answered at once (C2-2).

The further pass r2-2 (2026-12-09): under pr delivery the close binds, for
a hotfix cycle, the branch's own ``refs/heads`` while the remote has no
such branch (r2-C1-1), and the opening's grid plays the readable pr cell
beside the moved-away one (r2-C1-2).

Neither test starts a session of any kind; the pull-request double is a
second clone of a bare remote, as test_fix_release_decision_ref.py builds
its pr worlds.
"""

from __future__ import annotations

import json
import subprocess

import pytest

from tests.unit import survey_build_project as sbp
from tests.unit.story_progress import STORY

HOTFIX = "hotfix-1.2.1"
BRANCH = "hotfix/1.2.1"


def _git(where, *args: str) -> str:
    done = subprocess.run(["git", "-C", str(where), *args], check=True,
                          capture_output=True, text=True)
    return done.stdout.strip()


def _hotfix(root) -> tuple:
    """The closed product cycle, the hotfix opened on the tag ``v1.2.0``,
    and the cycle record: the world of the landed survey-build frames."""
    from vsdd.config import load
    from vsdd.state import worktrees
    from vsdd.state.cycles import cycle_read

    sbp.close_cycle(root)
    hotfix = sbp.open_hotfix(root)
    config = load(root / ".factory" / "factory.toml")
    assert worktrees.target_of(root, config, cycle_read(root, hotfix))[0] == BRANCH
    return hotfix, config, cycle_read(root, hotfix)


def test_a_refused_removal_says_gits_sentence_once(tmp_path):
    """fix-feature-dead-end-C2-5: the ``WorktreeError`` of a refused
    ``git worktree remove`` carries git's ``contains modified or untracked
    files`` ONCE — the GitError message already ends with the stderr
    ``_classified`` appends."""
    from vsdd.config import load
    from vsdd.state import worktrees

    root = sbp.make(tmp_path)
    config = load(root / ".factory" / "factory.toml")
    base = _git(root, "rev-parse", "HEAD")
    branch = worktrees.branch_name(config, STORY)
    worktrees.create_story(root, STORY, branch, base)
    worktree = worktrees.story_path(root, STORY)
    (worktree / "untracked.txt").write_text("the partial work a blocked "
                                            "implement step leaves\n",
                                            encoding="utf-8")
    try:
        worktrees.remove_story(root, STORY, force=False)
    except worktrees.WorktreeError as exc:
        message = str(exc)
        assert "contains modified or untracked files" in message, message
        assert message.count("contains modified or untracked files") == 1, message
    else:
        raise AssertionError(f"the gentle removal of {worktree} was not refused")


def test_the_hotfix_target_under_pr_delivery_reads_the_remote_head(tmp_path):
    """ORCH-672: with the remote's ``hotfix/<version>`` one merge ahead of
    the local branch, ``target_of`` answers the REMOTE head in pr delivery
    — the commit a second story is cut from and the gate measures — and
    the local head in local delivery, as on the base."""
    from tests.unit._repo import set_keys
    from vsdd.config import load
    from vsdd.state import worktrees

    root = sbp.make(tmp_path)
    hotfix, config, record = _hotfix(root)
    local = _git(root, "rev-parse", f"refs/heads/{BRANCH}")

    branch, head = worktrees.target_of(root, config, record)
    assert (branch, head) == (BRANCH, local)

    # The pull-request double: the hotfix branch on a bare remote, one
    # merge ahead of the local branch.
    bare = tmp_path / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True)
    _git(root, "remote", "add", "origin", str(bare))
    _git(root, "push", "-q", "origin", f"refs/heads/{BRANCH}:refs/heads/{BRANCH}")
    other = tmp_path / "other"
    subprocess.run(["git", "clone", "-q", "--branch", BRANCH, str(bare),
                    str(other)], check=True)
    _git(other, "config", "user.email", "t@example.invalid")
    _git(other, "config", "user.name", "T")
    (other / "fix.txt").write_text("the hotfix story merged at the remote\n",
                                   encoding="utf-8")
    _git(other, "add", "fix.txt")
    _git(other, "commit", "-q", "-m", "the hotfix story")
    _git(other, "push", "-q", "origin", BRANCH)
    remote = _git(other, "rev-parse", "HEAD")
    assert remote != local

    set_keys(root, "delivery", mode="pr")
    config = load(root / ".factory" / "factory.toml")
    branch, head = worktrees.target_of(root, config, record)
    assert (branch, head) == (BRANCH, remote), (
        branch, head, local, remote)

    set_keys(root, "delivery", mode="local")
    assert worktrees.target_of(root, load(root / ".factory" / "factory.toml"),
                               record) == (BRANCH, local)


def test_the_hotfix_target_when_the_remote_cannot_be_read(tmp_path):
    """co-final-product-170-C1-1: pr delivery, the hotfix branch pushed to
    the bare remote, the bare remote then moved away — ``target_of``
    refuses as ``target_head`` does (code ``git``, the fetch named) and
    never answers the local head at the tag's commit for a remote it could
    not read."""
    from tests.unit._repo import set_keys
    from vsdd.config import load
    from vsdd.state import worktrees
    from vsdd.state.cycles import cycle_read

    root = sbp.make(tmp_path)
    hotfix, _config, record = _hotfix(root)
    bare = tmp_path / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True)
    _git(root, "remote", "add", "origin", str(bare))
    _git(root, "push", "-q", "origin", f"refs/heads/{BRANCH}:refs/heads/{BRANCH}")
    set_keys(root, "delivery", mode="pr")

    moved_away = tmp_path / "origin-moved-away.git"
    bare.rename(moved_away)
    with pytest.raises(worktrees.WorktreeError) as raised:
        worktrees.target_of(root, load(root / ".factory" / "factory.toml"),
                            cycle_read(root, hotfix))
    assert raised.value.code == "git", str(raised.value)
    assert "fetch" in str(raised.value), str(raised.value)
    moved_away.rename(bare)


def test_the_hotfix_target_with_two_remotes_and_no_upstream(tmp_path):
    """co-final-product-170-C1-1: two remotes and no upstream on
    ``hotfix/<version>`` — ``target_of`` raises with
    ``remotes.branch_remote``'s remedy, never the silent local head."""
    from tests.unit._repo import set_keys
    from vsdd.config import load
    from vsdd.state import worktrees
    from vsdd.state.cycles import cycle_read

    root = sbp.make(tmp_path)
    hotfix, _config, record = _hotfix(root)
    set_keys(root, "delivery", mode="pr")
    for n in range(2):
        bare = tmp_path / f"origin{n}.git"
        subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True)
        _git(root, "remote", "add", f"origin{n}", str(bare))

    with pytest.raises(worktrees.WorktreeError) as raised:
        worktrees.target_of(root, load(root / ".factory" / "factory.toml"),
                            cycle_read(root, hotfix))
    assert raised.value.code == "git", str(raised.value)
    assert "has no upstream" in str(raised.value), str(raised.value)
    assert BRANCH in str(raised.value), str(raised.value)


def test_the_hotfix_branch_maker_makes_no_remote_read(tmp_path, monkeypatch):
    """co-final-product-170-C1-2: ``hotfix_branch_made`` makes the branch at
    the tag's commit with no read of the remote — no fetch, no ls-remote,
    no remote or config call — in a local-mode project and in a pr-mode
    project, each with one remote."""
    from tests.unit._repo import set_keys
    from vsdd.state import gitrun, worktrees
    from vsdd.state.cycles import cycle_read

    real = gitrun.git
    seen: list = []

    def spy(cwd, *args, **kwargs):
        seen.append(gitrun.subcommand(args))
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git", spy)
    for mode in ("local", "pr"):
        root = sbp.make(tmp_path / mode)
        sbp.close_cycle(root)
        hotfix = sbp.open_hotfix(root)
        bare = tmp_path / mode / "origin.git"
        subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True)
        _git(root, "remote", "add", "origin", str(bare))
        if mode == "pr":
            set_keys(root, "delivery", mode="pr")
        record = cycle_read(root, hotfix)
        tag_commit = _git(root, "rev-parse", "refs/tags/v1.2.0^{commit}")

        seen.clear()
        branch, commit = worktrees.hotfix_branch_made(root, record)
        assert (branch, commit) == (BRANCH, tag_commit), (branch, commit)
        assert _git(root, "rev-parse", f"refs/heads/{BRANCH}") == tag_commit
        assert not ({"fetch", "ls-remote", "push", "remote", "config"} & set(seen)), \
            (mode, seen)


def test_the_sandbox_error_carries_gits_sentence_once(tmp_path, monkeypatch):
    """fix-feature-dead-end-C2-5, the sandbox branch: a GitError whose
    message already ends with git's stderr (``Operation not permitted``)
    gives a ``not_permitted`` answer in which git's sentence stands once,
    with ``sandbox`` and the remedy kept."""
    from vsdd.config import load
    from vsdd.state import gitrun, worktrees

    root = sbp.make(tmp_path)
    config = load(root / ".factory" / "factory.toml")
    base = _git(root, "rev-parse", "HEAD")
    branch = worktrees.branch_name(config, STORY)
    stderr = ("fatal: could not create leading directories of "
              "'/p/.git/worktrees/S-9.01': Operation not permitted")
    real = gitrun.git

    def refused(cwd, *args, **kwargs):
        if args[:2] == ("worktree", "add"):
            raise gitrun.GitError(
                f"git worktree add {args[2]} exited 128: {stderr}", 128, stderr)
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git", refused)
    with pytest.raises(worktrees.WorktreeError) as raised:
        worktrees.create_story(root, STORY, branch, base)
    message = str(raised.value)
    assert raised.value.code == "not_permitted", message
    assert message.count("Operation not permitted") == 1, message
    assert "run the command outside the sandbox" in message, message


def test_the_hotfix_target_when_the_remote_lacks_the_branch(tmp_path):
    """ORCH-672's boundary: pr delivery, one remote, the hotfix branch not
    pushed to it yet — before the first delivery every world is this one,
    and the answer is the local head at the baseline tag's commit, not a
    refusal."""
    from tests.unit._repo import set_keys
    from vsdd.config import load
    from vsdd.state import worktrees
    from vsdd.state.cycles import cycle_read

    root = sbp.make(tmp_path)
    hotfix, _config, record = _hotfix(root)
    set_keys(root, "delivery", mode="pr")
    bare = tmp_path / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True)
    _git(root, "remote", "add", "origin", str(bare))
    local = _git(root, "rev-parse", f"refs/heads/{BRANCH}")
    tag_commit = _git(root, "rev-parse", "refs/tags/v1.2.0^{commit}")
    assert local == tag_commit

    branch, head = worktrees.target_of(root, load(root / ".factory"
                                                  / "factory.toml"),
                                       cycle_read(root, hotfix))
    assert (branch, head) == (BRANCH, local), (branch, head)


def test_the_hotfix_target_reads_the_branch_not_a_same_named_tag(tmp_path):
    """ORCH-673's ride: a tag named ``hotfix/<version>`` standing in the
    branch's place is not read — the head is read by
    ``refs/heads/<branch>``."""
    from vsdd.state import worktrees
    from vsdd.state.cycles import cycle_read

    root = sbp.make(tmp_path)
    hotfix, config, record = _hotfix(root)
    tag_commit = _git(root, "rev-parse", "refs/tags/v1.2.0^{commit}")
    # The branch moves on; a tag of the branch's own name stands at the
    # branch's older commit.
    _git(root, "commit", "-q", "--allow-empty", "-m", "the hotfix advances")
    advanced = _git(root, "rev-parse", "HEAD")
    _git(root, "branch", "-f", BRANCH, advanced)
    _git(root, "tag", "-f", BRANCH, tag_commit)
    assert advanced != tag_commit

    branch, head = worktrees.target_of(root, config, cycle_read(root, hotfix))
    assert (branch, head) == (BRANCH, advanced), (branch, head, advanced,
                                                  tag_commit)


def _pr_pushed(tmp_path, name: str) -> tuple:
    """The hotfix cycle opened on a released project, its branch pushed to a
    bare remote with no upstream set, delivery pr: the world where every
    pr-mode target read fetches before it answers."""
    from tests.unit._repo import set_keys
    from vsdd.state import worktrees
    from vsdd.state.cycles import cycle_read

    root = sbp.make(tmp_path / name)
    sbp.close_cycle(root)
    hotfix = sbp.open_hotfix(root)
    # the opening's write 4, played by its maker: the branch the push gives
    # the remote (no story is admitted in this world)
    worktrees.hotfix_branch_made(root, cycle_read(root, hotfix))
    bare = tmp_path / name / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True)
    _git(root, "remote", "add", "origin", str(bare))
    _git(root, "push", "-q", "origin", f"refs/heads/{BRANCH}:refs/heads/{BRANCH}")
    set_keys(root, "delivery", mode="pr")
    return root, hotfix, cycle_read(root, hotfix)


def test_the_opening_makes_the_branch_and_reads_no_remote(tmp_path,
                                                          monkeypatch):
    """co-final-product-170-C2-1 (and C1-2's call-site half): the hotfix
    opening's write 4 makes the branch and reads no remote. Through the
    real critical survey, in the nine cells of delivery mode (local, pr, as
    made) by remote count (none, one, two) — the pr project with one remote
    readable — and in a tenth cell, a pr project whose one remote was moved
    away: each survey exits 0, names hotfix-<v>, leaves
    refs/heads/hotfix/<v> at the tag's commit, and makes no network call —
    no fetch, no ls-remote, no push — a spy on gitrun.git."""
    from tests.unit import survey_upkeep_project as sup
    from tests.unit._repo import set_keys
    from vsdd.state import gitrun
    from vsdd.state.cycles import cycle_read

    real = gitrun.git
    seen: list = []

    def spy(cwd, *args, **kwargs):
        seen.append((gitrun.subcommand(args),
                     " ".join(map(str, args))))
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git", spy)
    cells = [(mode, count, False) for mode in ("local", "pr", "as-made")
             for count in (0, 1, 2)]
    # a tenth cell beside the readable (pr, one remote) one: the pr project
    # whose one remote was moved away — the opening is not the caller that
    # finds out
    cells.append(("pr", 1, True))
    for mode, count, moved in cells:
        world = tmp_path / f"{mode}-{count}{'-away' if moved else ''}"
        root = sup.make(world)
        if mode != "as-made":
            set_keys(root, "delivery", mode=mode)
        for n in range(count):
            bare = world / f"remote{n}.git"
            subprocess.run(["git", "init", "-q", "--bare", str(bare)],
                           check=True)
            _git(root, "remote", "add", f"origin{n}", str(bare))
        if moved:
            (world / "remote0.git").rename(world / "remote0-away.git")
        key = sup.spp.caller_key(root)
        seen.clear()
        code, out, err = sup.vsdd(
            root, "survey", "feature", "--severity", "critical",
            "--request-uri", sup.spp.encode("the sign endpoint leaks "
                                            "memory"),
            "--json", key=key)
        assert code == 0, (mode, count, out, err)
        data = json.loads(out)
        assert str(data["cycle"]) == "hotfix-1.2.1", (mode, count, data)
        record = cycle_read(root, "hotfix-1.2.1")
        assert record["kind"] == "hotfix", record
        assert record["baseline"] == "v1.2.0", record
        tag = _git(root, "rev-parse", "refs/tags/v1.2.0^{commit}")
        head = _git(root, "rev-parse", f"refs/heads/{BRANCH}")
        assert head == tag, (mode, count, head, tag)
        # No network touch of the hotfix branch anywhere in the survey
        # (the answer's head read of the integration branch — steps._head
        # — and the lock scope's local config reads are other seats and
        # are watched too). The defect this holds off made the opening
        # fetch and ls-remote hotfix/<v>.
        net = [argv for sub, argv in seen
               if sub in ("fetch", "ls-remote", "push")
               and "hotfix" in argv]
        assert not net, (mode, count, net)


def test_the_pr_hotfix_close_binds_the_ref_its_target_was_read_at(
        tmp_path, monkeypatch):
    """ORCH-672's remaining half, through the real verify survey and
    checkpoint: in a pr hotfix world the release decision binds the
    remote-tracking ref its target was read at — at the remote's head where
    the remote is one merge ahead (pr-ahead), at the same commit where the
    remote stands at the local head (pr-equal, the ref's name alone moved)
    — and where the remote cannot be read the close stands down with its
    hold and opens no decision."""
    from tests.unit import verdicts_rest_fixtures as support
    from tests.unit._repo import set_keys
    from tests.unit.story_progress import STORY
    from tests.unit.test_fix_release_decision_ref import (PROP, _bare_remote,
                                                          _checkpoint,
                                                          _round, _survey)
    from vsdd.config import load
    from vsdd.state import worktrees
    from vsdd.state.cycles import cycle_read
    from vsdd.state.decisions import (decision_read, decision_status)

    def pr_world(name: str) -> tuple:
        root = sbp.make(tmp_path / name)
        sbp.close_cycle(root)
        hotfix = sbp.open_hotfix(root)
        sbp.admit(root, hotfix, STORY)
        sbp.deliver(root, hotfix, STORY)
        branch, head = worktrees.target_of(
            root, load(root / ".factory" / "factory.toml"),
            cycle_read(root, hotfix))
        _bare_remote(root, branch)
        _git(root, "fetch", "-q", "origin")
        _git(root, "branch", f"--set-upstream-to=origin/{branch}", branch)
        set_keys(root, "delivery", mode="pr")
        return root, hotfix, branch, head

    def surveyed(root, hotfix: str, digest: str) -> str:
        sbp.gr_stand_in(monkeypatch, standing={
            "ok": True, "error": "", "cycle": hotfix, "sha": digest,
            "base": "", "route": "standard", "required": (), "checks": {},
            "out_of_date": [], "complete": True, "proven": [PROP], "flaky": [],
        })
        code, survey, err = _survey(root)
        assert code == 0, (err, survey)
        run = survey["run_id"]
        support.store_pass(root, run, digest, "", workflow="verify",
                           method="review-system",
                           agent_type="vsdd-factory:adversary", pass_=1,
                           name="review-adversary-l1-p1", findings=[])
        support.use_rounds(monkeypatch, [_round(run, digest)],
                           workflow="release")
        return run

    # pr-ahead: the remote's hotfix branch one merge ahead, pushed by a
    # second clone — the decision opens at the tracking ref, the remote's
    # head its digest
    root, hotfix, branch, local = pr_world("ahead")
    bare = tmp_path / "ahead" / "origin.git"
    other = tmp_path / "ahead" / "other"
    subprocess.run(["git", "clone", "-q", "--branch", BRANCH, str(bare),
                    str(other)], check=True)
    _git(other, "config", "user.email", "t@example.invalid")
    _git(other, "config", "user.name", "T")
    (other / "fix.txt").write_text("the hotfix story merged at the remote\n",
                                   encoding="utf-8")
    _git(other, "add", "fix.txt")
    _git(other, "commit", "-q", "-m", "the hotfix story")
    _git(other, "push", "-q", "origin", BRANCH)
    remote = _git(other, "rev-parse", "HEAD")
    assert remote != local

    run = surveyed(root, hotfix, remote)
    code, data, err = _checkpoint(root, run)
    assert code == 0, (err, data)
    record = decision_read(root, f"release@{hotfix}")
    assert record["ref"] == f"refs/remotes/origin/{branch}", record
    assert record["digest"] == remote, record
    assert decision_status(root, f"release@{hotfix}") == "open"

    # pr-equal: the remote at the local head — the digest the same commit,
    # the ref's name alone the remote-tracking one
    root2, hotfix2, branch2, head2 = pr_world("equal")
    run2 = surveyed(root2, hotfix2, head2)
    code, data, err = _checkpoint(root2, run2)
    assert code == 0, (err, data)
    record = decision_read(root2, f"release@{hotfix2}")
    assert record["ref"] == f"refs/remotes/origin/{branch2}", record
    assert record["digest"] == head2, record
    assert decision_status(root2, f"release@{hotfix2}") == "open"

    # the remote moved away: the checkpoint refuses naming the fetch it
    # could not make, and no decision is opened
    root3, hotfix3, branch3, head3 = pr_world("away")
    run3 = surveyed(root3, hotfix3, head3)
    (tmp_path / "away" / "origin.git").rename(
        tmp_path / "away" / "origin-moved-away.git")
    code, data, err = _checkpoint(root3, run3)
    assert code == 1, (data, err)
    assert "fetch" in str(data.get("error", "")), data
    from vsdd.state.store import StoreRefused

    with pytest.raises(StoreRefused):
        decision_read(root3, f"release@{hotfix3}")


def test_the_pr_close_binds_the_local_branch_while_the_remote_lacks_it(
        tmp_path, monkeypatch):
    """co-final-product-170-r2-C1-1: under pr delivery, where the remote
    holds no hotfix/<version> at the verify close — before the hotfix's
    first delivery — the target is read at the local head and the release
    decision binds the branch's own ``refs/heads/<branch>`` on the local
    digest, the ref the target was read at: through the real verify survey
    and checkpoint, exit 0 and the decision open."""
    from tests.unit import verdicts_rest_fixtures as support
    from tests.unit._repo import set_keys
    from tests.unit.story_progress import STORY
    from tests.unit.test_fix_release_decision_ref import (PROP, _checkpoint,
                                                          _round, _survey)
    from vsdd.config import load
    from vsdd.state import worktrees
    from vsdd.state.cycles import cycle_read
    from vsdd.state.decisions import decision_read, decision_status

    root = sbp.make(tmp_path / "lacks")
    sbp.close_cycle(root)
    hotfix = sbp.open_hotfix(root)
    sbp.admit(root, hotfix, STORY)
    sbp.deliver(root, hotfix, STORY)
    branch, head = worktrees.target_of(
        root, load(root / ".factory" / "factory.toml"),
        cycle_read(root, hotfix))
    bare = tmp_path / "lacks" / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True)
    _git(root, "remote", "add", "origin", str(bare))
    set_keys(root, "delivery", mode="pr")

    sbp.gr_stand_in(monkeypatch, standing={
        "ok": True, "error": "", "cycle": hotfix, "sha": head,
        "base": "", "route": "standard", "required": (), "checks": {},
        "out_of_date": [], "complete": True, "proven": [PROP], "flaky": [],
    })
    code, survey, err = _survey(root)
    assert code == 0, (err, survey)
    run = survey["run_id"]
    support.store_pass(root, run, head, "", workflow="verify",
                       method="review-system",
                       agent_type="vsdd-factory:adversary", pass_=1,
                       name="review-adversary-l1-p1", findings=[])
    support.use_rounds(monkeypatch, [_round(run, head)], workflow="release")
    code, data, err = _checkpoint(root, run)
    assert code == 0, (err, data)
    record = decision_read(root, f"release@{hotfix}")
    assert record["ref"] == f"refs/heads/{branch}", record
    assert record["digest"] == head, record
    assert decision_status(root, f"release@{hotfix}") == "open"


def test_remote_lacks_where_ls_remote_says_present(tmp_path, monkeypatch):
    """co-final-product-170-C2-2 (1): ``_remote_lacks`` is reached where the
    fetch was refused and ls-remote exits 0 — the remote holds the branch —
    and answers honestly no: ``target_of`` raises the fetch's fault, never
    the local head standing in for a remote it could not read."""
    from vsdd.config import load
    from vsdd.state import gitrun, worktrees

    root, _hotfix, record = _pr_pushed(tmp_path, "present")
    real = gitrun.git
    seen: list = []

    def refused_fetch(cwd, *args, **kwargs):
        seen.append(gitrun.subcommand(args))
        if gitrun.subcommand(args) == "fetch":
            raise gitrun.GitError(
                "git fetch origin +refs/heads/hotfix/1.2.1:"
                "refs/remotes/origin/hotfix/1.2.1 exited 128: "
                "fatal: could not read from remote repository",
                128, "fatal: could not read from remote repository")
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git", refused_fetch)
    with pytest.raises(worktrees.WorktreeError) as raised:
        worktrees.target_of(root, load(root / ".factory" / "factory.toml"),
                            record)
    assert raised.value.code == "git", str(raised.value)
    assert "fetch" in str(raised.value), str(raised.value)
    assert "timed out after" not in str(raised.value), str(raised.value)
    assert "ls-remote" in seen, seen  # the probe ran on the refused fetch


def test_a_timed_out_fetch_raises_without_a_second_probe(tmp_path,
                                                         monkeypatch):
    """co-final-product-170-C2-2 (2): a fetch that spent its whole budget is
    answered at once — the probe's ls-remote makes no second remote call
    (one stand-in, the call counted)."""
    from vsdd.config import load
    from vsdd.state import gitrun, worktrees

    root, _hotfix, record = _pr_pushed(tmp_path, "timeout")
    real = gitrun.git
    seen: list = []

    def timed_out(cwd, *args, **kwargs):
        seen.append(gitrun.subcommand(args))
        if gitrun.subcommand(args) == "fetch":
            raise gitrun.GitError(
                "git fetch origin +refs/heads/hotfix/1.2.1:"
                "refs/remotes/origin/hotfix/1.2.1 timed out after 60 s: ",
                124, "")
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git", timed_out)
    with pytest.raises(worktrees.WorktreeError) as raised:
        worktrees.target_of(root, load(root / ".factory" / "factory.toml"),
                            record)
    assert raised.value.code == "git", str(raised.value)
    assert "timed out after" in str(raised.value), str(raised.value)
    assert seen.count("fetch") == 1, seen  # the one remote call
    assert "ls-remote" not in seen, seen   # no second remote call
