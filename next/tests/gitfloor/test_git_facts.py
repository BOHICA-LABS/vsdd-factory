"""The git facts team use rests on (topic team-git-facts, D6; ``g`` tests).

One test per fact, run on the git at hand; under ``VSDD_GIT_FLOOR=1`` —
the CI job ``git-floor``, a container whose git is the floor — a skip or
another git version fails. Nothing here reaches a network host: the
remotes are bare repositories under the test's own temporary directory,
named by file paths.
"""

from __future__ import annotations

import os
import pty
import select
import shlex
import signal
import subprocess
import time
from pathlib import Path

import pytest

FLOOR = (2, 34)

requires_floor = pytest.mark.skipif(
    os.environ.get("VSDD_GIT_FLOOR") != "1",
    reason="runs in the git-floor job only (VSDD_GIT_FLOOR=1)",
)


def _git(root, *args, check=True):
    return subprocess.run(
        ["git", *args], cwd=root, capture_output=True, text=True, check=check
    ).stdout


def _repo(tmp_path: Path, name="r") -> Path:
    repo = tmp_path / name
    repo.mkdir(parents=True, exist_ok=True)
    _git(tmp_path, "init", "-q", "-b", "main", str(repo))
    _git(repo, "config", "user.email", "facts@test")
    _git(repo, "config", "user.name", "Facts")
    (repo / "f.txt").write_text("one\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "one")
    return repo


def _commit(repo: Path, message: str, content: str) -> str:
    (repo / "f.txt").write_text(content, encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", message)
    return _git(repo, "rev-parse", "HEAD").strip()


def _bare(tmp_path: Path, name: str) -> Path:
    """A bare repository seeded with one commit on ``main``, so clones are
    never empty and their initial branch is main."""
    seed = _repo(tmp_path, name.rsplit(".", 1)[0] + "-seed")
    bare = tmp_path / name
    subprocess.run(["git", "clone", "-q", "--bare", str(seed), str(bare)], check=True)
    return bare


def _push_bare(repo, bare, branch="main", check=True):
    return _git(repo, "push", "-q", str(bare), f"{branch}:{branch}") if check else \
        subprocess.run(["git", "-C", str(repo), "push", str(bare), f"{branch}:{branch}"],
                       capture_output=True, text=True)


def _clone(tmp_path, bare, name, **kw):
    clone = tmp_path / name
    _git(tmp_path, "clone", "-q", str(bare), str(clone), **kw)
    _git(clone, "config", "user.email", "facts@test")
    _git(clone, "config", "user.name", "Facts")
    # an empty clone's initial branch follows the local default; name it
    # main the way git 2.34's clone of a `-b main` bare would
    subprocess.run(["git", "-C", str(clone), "symbolic-ref", "HEAD", "refs/heads/main"],
                   check=True, capture_output=True)
    return clone


def test_git_version_at_least_measured(tmp_path):
    """Facts ran on the floor; this git is at or above it, or the run is
    the floor job's own and must not skip."""
    import re as _re

    version = _git(tmp_path, "--version").strip()
    match = _re.search(r"(\d+\.\d+(?:\.\d+)?)", version)
    assert match, version
    key = tuple(int(p) for p in match.group(1).split("."))
    assert key >= FLOOR, version


def test_fact_1_refused_push_says_little(tmp_path):
    repo = _repo(tmp_path)
    bare = _bare(tmp_path, "b.git")
    subprocess.run(["git", "-C", str(repo), "push", "-q", "-f", str(bare), "main:main"],
                   check=True, capture_output=True)  # unrelated histories: force the seed aside
    loser = _clone(tmp_path, bare, "loser")
    # the remote moves before the loser connects
    other = _clone(tmp_path, bare, "other")
    _commit(other, "two", "two\n")
    _push_bare(other, bare)
    (loser / "f.txt").write_text("stale\n", encoding="utf-8")
    _git(loser, "add", "-A")
    _git(loser, "commit", "-qm", "stale")
    proc = subprocess.run(
        ["git", "-C", str(loser), "push", "--porcelain", str(bare), "main:main"],
        capture_output=True, text=True,
    )
    assert proc.returncode == 1
    assert any(line.startswith("!") for line in proc.stdout.splitlines())


def test_fact_2_one_winner(tmp_path):
    bare = _bare(tmp_path, "b.git")
    a = _clone(tmp_path, bare, "a")
    b = _clone(tmp_path, bare, "b")
    ca = _commit(a, "a", "a\n")
    cb = _commit(b, "b", "b\n")
    ra = subprocess.run(["git", "-C", str(a), "push", str(bare), "main:main"],
                        capture_output=True, text=True)
    rb = subprocess.run(["git", "-C", str(b), "push", str(bare), "main:main"],
                        capture_output=True, text=True)
    winners = [c for c, r in ((ca, ra), (cb, rb)) if r.returncode == 0]
    assert len(winners) == 1
    assert _git(bare, "rev-parse", "main").strip() in winners


def test_fact_3_lost_answer_still_accepted(tmp_path):
    bare = _bare(tmp_path, "b.git")
    repo = _clone(tmp_path, bare, "a")
    hook = bare / "hooks" / "post-receive"
    hook.write_text("#!/bin/sh\nsleep 5\n", encoding="utf-8")
    hook.chmod(0o755)
    _commit(repo, "slow", "slow\n")
    proc = subprocess.Popen(
        ["git", "push", str(bare), "main:main"], cwd=str(repo),
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    try:
        proc.wait(timeout=3)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
    head = _git(bare, "rev-parse", "main").strip()
    pushed = _git(repo, "rev-parse", "HEAD").strip()
    assert head == pushed  # the push had been accepted


def test_fact_4_upstreams(tmp_path):
    bare = _bare(tmp_path, "b.git")
    repo = _clone(tmp_path, bare, "a")
    _commit(repo, "first on main", "first\n")
    _push_bare(repo, bare)
    line = _git(repo, "for-each-ref",
                "--format=%(upstream:remotename) %(upstream:remoteref)",
                "refs/heads/main").strip()
    assert "main" in line
    # a branch cut with --no-track has no upstream
    _git(repo, "branch", "--no-track", "lonely")
    lonely = _git(repo, "for-each-ref", "--format=%(upstream:remotename)",
                  "refs/heads/lonely").strip()
    assert lonely == ""
    # push -u to a NAMED remote sets the upstream to the branch's own name
    _git(repo, "remote", "add", "shared", str(bare))
    _git(repo, "push", "-q", "-u", "shared", "refs/heads/lonely:refs/heads/lonely")
    line = _git(repo, "for-each-ref",
                "--format=%(upstream:remotename)|%(upstream:remoteref)",
                "refs/heads/lonely").strip()
    assert line.endswith("|refs/heads/lonely")


def test_fact_5_commit_without_worktree(tmp_path):
    bare = _bare(tmp_path, "b.git")
    repo = _clone(tmp_path, bare, "a")
    _push_bare(repo, bare)
    tree = _git(repo, "rev-parse", "HEAD^{tree}").strip()
    blob = subprocess.run(
        ["git", "-C", str(repo), "hash-object", "-w", "--stdin"],
        input="stray\n", capture_output=True, text=True, check=True,
    ).stdout.strip()
    index_file = repo / ".git" / "tmp-index"
    env = dict(os.environ, GIT_INDEX_FILE=str(index_file))
    subprocess.run(["git", "read-tree", tree], cwd=str(repo), env=env, check=True)
    subprocess.run(
        ["git", "update-index", "--add", "--cacheinfo", f"100644,{blob},stray.txt"],
        cwd=str(repo), env=env, check=True,
    )
    new_tree = subprocess.run(
        ["git", "write-tree"], cwd=str(repo), env=env, capture_output=True, text=True,
        check=True,
    ).stdout.strip()
    commit = subprocess.run(
        ["git", "-C", str(repo), "commit-tree", new_tree, "-p", "HEAD", "-m", "stray"],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    subprocess.run(
        ["git", "-C", str(repo), "push", str(bare), f"{commit}:main"],
        check=True, capture_output=True, text=True,
    )
    # the local branch and the worktree never moved
    assert _git(repo, "status", "--porcelain").strip() == ""


def test_fact_6_merge_file_and_listing(tmp_path):
    repo = _repo(tmp_path)
    (repo / "f.txt").write_text("a\nb\nc\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "abc")
    proc = subprocess.run(
        ["git", "-C", str(repo), "diff-tree", "-r", "--no-renames", "--name-status",
         "-z", "HEAD^", "HEAD"],
        capture_output=True, text=True, check=True,
    )
    assert "M" in proc.stdout and "f.txt" in proc.stdout


def test_fact_7_fast_forward_over_uncommitted(tmp_path):
    bare = _bare(tmp_path, "b.git")
    repo = _clone(tmp_path, bare, "a")
    _push_bare(repo, bare)
    other = _clone(tmp_path, bare, "b")
    _commit(other, "two", "two\n")
    _push_bare(other, bare)
    # an uncommitted file the fast-forward does not touch is kept
    keep = repo / "keep.txt"
    keep.write_text("mine\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "merge", "--ff-only", "origin/main"],
                   check=True, capture_output=True)
    assert keep.read_text(encoding="utf-8") == "mine\n"
    # one it would overwrite refuses with nothing changed
    (repo / "f.txt").write_text("local edit\n", encoding="utf-8")
    before = _git(repo, "rev-parse", "HEAD").strip()
    proc = subprocess.run(
        ["git", "-C", str(repo), "merge", "--ff-only", "origin/main"],
        capture_output=True, text=True,
    )
    _commit(other, "three", "three\n")
    _push_bare(other, bare)
    _git(repo, "fetch", "origin")
    proc = subprocess.run(
        ["git", "-C", str(repo), "merge", "--ff-only", "origin/main"],
        capture_output=True, text=True,
    )
    assert proc.returncode != 0
    assert _git(repo, "rev-parse", "HEAD").strip() == before


def test_fact_8_ancestry_exits(tmp_path):
    repo = _repo(tmp_path)
    _commit(repo, "two", "two\n")
    first = _git(repo, "rev-parse", "HEAD^").strip()
    head = _git(repo, "rev-parse", "HEAD").strip()
    subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", first, head],
                   check=True, capture_output=True)
    proc = subprocess.run(
        ["git", "-C", str(repo), "merge-base", "--is-ancestor", head, first],
        capture_output=True, check=False,
    )
    assert proc.returncode == 1


def test_fact_9_rewound_branch_needs_plus(tmp_path):
    bare = _bare(tmp_path, "b.git")
    repo = _clone(tmp_path, bare, "a")
    _push_bare(repo, bare)
    _commit(repo, "two", "two\n")
    _push_bare(repo, bare)
    parent = _git(repo, "rev-parse", "HEAD^").strip()
    # the tracking ref first reads head (the pushes went to a path, which
    # moves no tracking ref); then the remote rewound behind it: a fetch
    # without the plus refuses (non-fast-forward backwards), the plus arrives
    _git(repo, "fetch", str(bare), "+refs/heads/main:refs/remotes/origin/main")
    _git(bare, "update-ref", "refs/heads/main", parent)
    proc = subprocess.run(
        ["git", "-C", str(repo), "fetch", str(bare), "refs/heads/main:refs/remotes/origin/main"],
        capture_output=True, text=True,
    )
    assert proc.returncode != 0
    _git(repo, "fetch", str(bare), "+refs/heads/main:refs/remotes/origin/main")
    # a deleted branch: exit 2 on the listing, recreated by a push
    _git(bare, "update-ref", "-d", "refs/heads/main")
    proc = subprocess.run(
        ["git", "-C", str(repo), "ls-remote", "--exit-code", str(bare), "refs/heads/main"],
        capture_output=True, text=True,
    )
    assert proc.returncode == 2
    _push_bare(repo, bare)
    assert _git(bare, "rev-parse", "main").strip()


@requires_floor
def test_fact_10_prompts(tmp_path):
    """The credentials form through the helper's network form (fact 10): a
    transport that would wait for a person is gone at the limit — the
    whole process group killed, exit 124 — and a call that cannot ask
    fails at once against a closed loopback port. The sshd leg of the fact
    runs in the floor container (test_fact_10_against_sshd)."""
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True,
                   capture_output=True)
    from vsdd.state.gitrun import GitError, git

    waiter = tmp_path / "wait.sh"
    waiter.write_text("#!/bin/sh\nexec sleep 30\n", encoding="utf-8")
    waiter.chmod(0o755)
    # a transport that waits is killed whole at the limit: the call ends
    # near the 3 s limit, never runs to the transport's own 30 (break B2b:
    # without the session the kill misses it and the call waits 30 s)
    start = time.monotonic()
    with pytest.raises(GitError) as excinfo:
        git(
            repo,
            "-c", f"core.sshCommand={shlex.quote(str(waiter))}",
            "ls-remote", "ssh://facts-nonexistent.invalid/x.git",
            timeout=3,
        )
    waited = time.monotonic() - start
    assert waited < 10, waited
    assert excinfo.value.returncode == 124
    # and a call that cannot ask fails at once, git's own line the answer
    start = time.monotonic()
    with pytest.raises(GitError):
        git(repo, "ls-remote", "ssh://127.0.0.1:1/tmp/no.git", timeout=10)
    assert time.monotonic() - start < 10


def test_fact_11_identity(tmp_path):
    repo = _repo(tmp_path)
    proc = subprocess.run(
        ["git", "-C", str(repo), "-c", "user.useConfigOnly=true", "var",
         "GIT_AUTHOR_IDENT"],
        capture_output=True, text=True,
        env={"PATH": os.environ["PATH"], "HOME": str(tmp_path)},
    )
    assert proc.returncode == 0  # the clone's own configuration is set
    proc = subprocess.run(
        ["git", "-C", str(repo), "-c", "user.useConfigOnly=true", "var",
         "GIT_AUTHOR_IDENT"],
        capture_output=True, text=True,
        env={
            "PATH": os.environ["PATH"], "HOME": str(tmp_path / "nowhere"),
            "GIT_AUTHOR_NAME": "Env Person", "GIT_AUTHOR_EMAIL": "env@t",
            "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null",
        },
    )
    assert "Env Person" in proc.stdout


def test_fact_12_force_with_lease_stale_info(tmp_path):
    bare = _bare(tmp_path, "b.git")
    a = _clone(tmp_path, bare, "a")
    b = _clone(tmp_path, bare, "b")
    pushed = _commit(a, "a1", "a1\n")
    _push_bare(a, bare)
    # the teammate's commit lands on top of the holder's push
    _git(b, "fetch", str(bare), "+refs/heads/main:refs/remotes/origin/main")
    subprocess.run(["git", "-C", str(b), "reset", "--hard", "origin/main"],
                   check=True, capture_output=True)
    _commit(b, "b1", "b1\n")
    _push_bare(b, bare)
    # the holder, unaware, pushes a rewrite with the lease of the head it
    # had pushed: [rejected] (stale info), the teammate's commit stays
    rewrite = _commit(a, "rewritten", "rw\n")
    _ = rewrite
    proc = subprocess.run(
        ["git", "-C", str(a), "push", f"--force-with-lease=refs/heads/main:{pushed}",
         str(bare), "main:main"],
        capture_output=True, text=True,
    )
    assert proc.returncode == 1
    assert _git(bare, "rev-parse", "main").strip() == _git(b, "rev-parse", "HEAD").strip()


def test_fact_13_which_commits_arrived(tmp_path):
    bare = _bare(tmp_path, "b.git")
    a = _clone(tmp_path, bare, "a")
    b = _clone(tmp_path, bare, "b")
    _push_bare(a, bare)
    teammate = _commit(b, "teammate", "tm\n")
    _push_bare(b, bare)
    _git(a, "fetch", str(bare))
    remote = _git(bare, "rev-parse", "main").strip()
    local = _git(a, "rev-parse", "HEAD").strip()
    out = _git(a, "rev-list", remote, "--not", teammate, local)
    assert out.strip() == ""


def test_fact_14_two_repositories_accept_one_claim(tmp_path):
    bare1 = _bare(tmp_path, "one.git")
    bare2 = _bare(tmp_path, "two.git")
    a = _clone(tmp_path, bare1, "a")
    _push_bare(a, bare1)
    subprocess.run(["git", "-C", str(a), "push", "-q", "-f", str(bare2), "main:main"],
                   check=True, capture_output=True)
    _commit(a, "same claim", "c\n")
    _push_bare(a, bare1)
    _push_bare(a, bare2)
    assert _git(bare1, "rev-parse", "main") == _git(bare2, "rev-parse", "main")


def test_fact_15_fetch_into_tracking_ref_alone(tmp_path):
    bare = _bare(tmp_path, "b.git")
    a = _clone(tmp_path, bare, "a")
    _push_bare(a, bare)
    b = _clone(tmp_path, bare, "b")
    _commit(a, "two", "two\n")
    _push_bare(a, bare)
    # the state branch is checked out in b? not here; a stranger fetch would
    # move it — the tracking-ref fetch moves nothing local
    status_before = _git(b, "status", "--porcelain")
    _git(b, "fetch", "origin", "+refs/heads/main:refs/remotes/origin/main")
    assert _git(b, "status", "--porcelain") == status_before
    assert _git(b, "rev-parse", "origin/main").strip() == _git(a, "rev-parse", "HEAD").strip()


def test_fact_16_leased_push_matrix(tmp_path):
    bare = _bare(tmp_path, "b.git")
    a = _clone(tmp_path, bare, "a")
    b = _clone(tmp_path, bare, "b")
    _commit(a, "base under H", "base\n")
    h = _git(a, "rev-parse", "HEAD").strip()
    _push_bare(a, bare)
    # b learns the pushed head before building on it
    _git(b, "fetch", "origin", "+refs/heads/main:refs/remotes/origin/main")
    subprocess.run(["git", "-C", str(b), "reset", "--hard", "origin/main"],
                   check=True, capture_output=True)
    commit = _commit(b, "on H", "on H\n")
    # with the remote still at H, the leased push is accepted
    proc = subprocess.run(
        ["git", "-C", str(b), "push", f"--force-with-lease=refs/heads/main:{h}",
         str(bare), f"{commit}:main"],
        capture_output=True, text=True,
    )
    assert proc.returncode == 0
    # the remote moved back behind the lease: stale info, the remote stays;
    # a plain push from H's descendant is a fast-forward and puts the
    # removed commit back unasked
    h_parent = _git(b, "rev-parse", f"{h}^").strip()
    subprocess.run(["git", "-C", str(bare), "update-ref", "refs/heads/main", h_parent],
                   check=True, capture_output=True)
    proc = subprocess.run(
        ["git", "-C", str(b), "push", f"--force-with-lease=refs/heads/main:{h}",
         str(bare), f"{commit}:main"],
        capture_output=True, text=True,
    )
    assert proc.returncode == 1
    proc = subprocess.run(
        ["git", "-C", str(b), "push", str(bare), f"{commit}:main"],
        capture_output=True, text=True,
    )
    assert proc.returncode == 0
    assert _git(bare, "rev-parse", "main").strip() == commit


def test_fact_19_listing_matches_at_end_of_name(tmp_path):
    bare = _bare(tmp_path, "b.git")
    repo = _clone(tmp_path, bare, "a")
    _push_bare(repo, bare)
    _git(repo, "push", "-q", str(bare), "main:refs/heads/keep/refs/heads/story/S-6")
    proc = subprocess.run(
        ["git", "-C", str(repo), "ls-remote", "--exit-code", str(bare),
         "refs/heads/story/S-6"],
        capture_output=True, text=True,
    )
    assert proc.returncode == 0
    assert "keep/refs/heads/story/S-6" in proc.stdout
    proc = subprocess.run(
        ["git", "-C", str(repo), "ls-remote", "--exit-code", str(bare),
         "refs/heads/story/S-9"],
        capture_output=True, text=True,
    )
    assert proc.returncode == 2


def test_fact_20_arrivals_listed_from_the_push_base(tmp_path):
    bare = _bare(tmp_path, "b.git")
    a = _clone(tmp_path, bare, "a")
    b = _clone(tmp_path, bare, "b")
    h = _git(a, "rev-parse", "HEAD").strip()
    _push_bare(a, bare)
    # a hand record, then another clone's commit on top
    _commit(b, "hand", "hand\n")
    _push_bare(b, bare)
    b2 = _commit(b, "claim", "claim\n")
    _push_bare(b, bare)
    # a's leased push of a commit built on H is refused; after the fetch the
    # listing from H names the hand file, the listing from F to F is empty
    commit = _commit(a, "mine", "mine\n")
    proc = subprocess.run(
        ["git", "-C", str(a), "push", f"--force-with-lease=refs/heads/main:{h}",
         str(bare), f"{commit}:main"],
        capture_output=True, text=True,
    )
    assert proc.returncode == 1
    _git(a, "fetch", str(bare), "+refs/heads/main:refs/remotes/origin/main")
    fetched = _git(a, "rev-parse", "origin/main").strip()
    assert _git(a, "rev-parse", b2).strip() == b2
    from_h = _git(a, "diff-tree", "-r", "--no-renames", "--name-only", "-z", h, fetched)
    assert "f.txt" in from_h or "hand" in from_h or len(from_h) > 0
    same = _git(a, "diff-tree", "-r", "--no-renames", "--name-only", "-z", fetched, fetched)
    assert same.strip() == ""


def test_fact_21_story_branch_pushed_without_network(tmp_path):
    bare = _bare(tmp_path, "b.git")
    repo = _clone(tmp_path, bare, "a")
    _git(repo, "branch", "--no-track", "story/S-1")
    line = _git(repo, "for-each-ref",
                "--format=%(upstream:remotename)|%(upstream:remoteref)",
                "refs/heads/story/S-1").strip()
    assert line == "|"
    _git(repo, "remote", "add", "shared", str(bare))
    _git(repo, "push", "-q", "-u", "shared", "refs/heads/story/S-1:refs/heads/story/S-1")
    line = _git(repo, "for-each-ref",
                "--format=%(upstream:remotename)|%(upstream:remoteref)",
                "refs/heads/story/S-1").strip()
    assert line.endswith("|refs/heads/story/S-1")
    # an unpushed commit is not held until the fetch
    _commit(_clone(tmp_path, bare, "b"), "other", "other\n")
    subprocess.run(["git", "-C", str(tmp_path / "b"), "push", "-q", str(bare), "main:main"],
                   check=True, capture_output=True)
    other = _git(tmp_path / "b", "rev-parse", "main").strip()
    proc = subprocess.run(["git", "-C", str(repo), "cat-file", "-e", f"{other}^{{commit}}"],
                          capture_output=True)
    assert proc.returncode == 128
    _git(repo, "fetch", "origin")
    subprocess.run(["git", "-C", str(repo), "cat-file", "-e", f"{other}^{{commit}}"],
                   check=True, capture_output=True)


def test_fact_22_the_combine_reads_a_mode_the_floor_has(tmp_path):
    """The mode of a path only this clone changed is read in a form the
    floor has: ``git ls-tree -z``, whose first field is the mode —
    ls-tree's ``--format`` arrived in git 2.36, while the floor (D6,
    ubuntu:22.04) is 2.34.1 (finding widen-team-sync-r3-C2-4). build runs
    over a plan whose ``ours:`` path is an executable script, and the
    built tree keeps the mode bits."""
    import vsdd.state.sync_combine

    from vsdd.state.sync_combine import Plan, build

    repo = _repo(tmp_path)
    _git(repo, "checkout", "-qb", "ours")
    script = repo / "run.sh"
    script.write_text("#!/bin/sh\necho hi\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "update-index", "--chmod=+x", "run.sh")
    _git(repo, "commit", "-qm", "ours adds an executable")
    ours = _git(repo, "rev-parse", "HEAD").strip()
    theirs = _git(repo, "rev-parse", "main").strip()
    assert _git(repo, "ls-tree", ours, "--", "run.sh").startswith("100755")

    plan = Plan(stage={"ours:run.sh": ours})
    built = build(repo, plan, ours_head=ours, theirs_head=theirs, message="mode fact")
    line = _git(repo, "ls-tree", built, "--", "run.sh").strip()
    assert line.split(" ", 1)[0] == "100755", line

    # the floor job (VSDD_GIT_FLOOR=1, git 2.34.1) is where the --format
    # form would raise; on this machine's git the form itself is the
    # measurable tooth, so the fact reads it off the module's text
    text = Path(vsdd.state.sync_combine.__file__).read_text(encoding="utf-8")
    assert 'git(root, "ls-tree", "-z", source, "--", path)' in text, text
    assert '"--format=%(objectmode)"' not in text, text


def test_fact_10_against_sshd(tmp_path):
    """Fact 10's sshd leg (finder WR-team-sync-14): against the job's own
    throwaway sshd, the network form cannot be hung up by ssh's questions.
    Needs ``VSDD_SSHD_URL``; everywhere else it is skipped."""
    url = os.environ.get("VSDD_SSHD_URL") or os.environ.get("VSSSD_URL")
    if not url:
        pytest.skip("needs the job's throwaway sshd (VSDD_SSHD_URL)")
    home = Path.home()
    relaxed = (
        f"ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null "
        f"-i {home / '.ssh' / 'id_ed25519'}"
    )
    env = dict(os.environ)
    env["GIT_SSH_COMMAND"] = relaxed
    # The listing answers, with the job's key and a relaxed host-key check.
    subprocess.run(["git", "ls-remote", url], env=env, check=True,
                   capture_output=True, text=True, timeout=30)
    # The asking transport, through the helper's network form — the two
    # ``-c`` settings, no askpass, ssh told never to ask, standard input
    # from /dev/null, a session of its own (finding WR-team-sync-14: the
    # old leg ran a bare ``git`` with both ``start_new_session`` and a
    # ``preexec_fn`` that called ``setsid`` again, which fails outright,
    # and accepted a hang). A call that would ask fails at once, never
    # waits, pty or no pty on the caller's side.
    from vsdd.state.gitrun import GitError, git

    # the call runs from a child whose controlling terminal is a pty
    # (finding WR-team-sync-14: without the pty ssh has no terminal to ask
    # on, whatever the form does, and a hang killed at the helper's limit
    # passed the old assertion). Break B2b drops the network form's own
    # session and /dev/null stdin: ssh then asks on the pty and the call
    # runs to its limit, whose exit code 124 the assertion refuses.
    started = time.monotonic()
    pid, descriptor = pty.fork()
    if pid == 0:  # the child: gitrun's network form on a pty of its own
        try:
            git(tmp_path, "ls-remote", url, timeout=4)
            os._exit(0)
        except GitError as exc:
            os._exit(exc.returncode or 1)
        except BaseException:
            os._exit(99)
    output = b""
    # the parent reads the child's terminal with a deadline (finding
    # WR-team-sync-14: the old loop read forever — with break B2b the
    # child's git never answers, gitrun's kill misses a form without a
    # session of its own, and the leg hung past the job's own limit)
    deadline = time.monotonic() + 15.0
    hung = False
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            hung = True
            break
        ready, _, _ = select.select([descriptor], [], [], remaining)
        if not ready:
            hung = True
            break
        try:
            data = os.read(descriptor, 1024)
        except OSError:
            break  # the child's end of the terminal is closed
        if not data:
            break
        output += data
    os.close(descriptor)
    if hung:
        # the child is killed by the pid pty.fork returned, reaped, and
        # the leg fails with its own answer — never the job's limit
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass
        os.waitpid(pid, 0)
        assert False, f"the asking transport hung past the 15 s deadline: {output!r}"
    _, status = os.waitpid(pid, 0)
    elapsed = time.monotonic() - started
    assert os.WIFEXITED(status), output
    assert os.WEXITSTATUS(status) != 124, output
    assert os.WEXITSTATUS(status) != 99, output
    assert elapsed < 20.0, f"the asking transport hung for {elapsed:.1f} s"


@requires_floor
def test_fact_17_holder_rebase_cherry(tmp_path):
    """A holder's rebase, pushed with the lease, and what ``git cherry``
    says afterwards (fact 17)."""
    bare = _bare(tmp_path, "one.git")
    holder = _clone(tmp_path, bare, "holder")
    _push_bare(holder, bare)
    # The holder's branch carries one commit of its own; P is its pushed tip.
    _git(holder, "checkout", "-q", "-b", "story/b")
    _commit(holder, "holder-own", "own\n")
    _git(holder, "push", "-q", str(bare), "story/b:story/b")
    p = _git(holder, "rev-parse", "story/b").strip()

    # Leg one: the rebase pushed with the lease of fact 12 while the remote
    # sat at P. The remote took it; the pushed head is the remote's head;
    # yet P is no ancestor of it — containment alone shows no replacement.
    teammate = _clone(tmp_path, bare, "teammate")
    (teammate / "moved.txt").write_text("target\n", encoding="utf-8")
    _git(teammate, "add", "-A")
    _git(teammate, "commit", "-qm", "target-move")
    _push_bare(teammate, bare)
    _git(holder, "fetch", str(bare), "+refs/heads/main:refs/remotes/origin/main")
    _git(holder, "rebase", "origin/main")  # the pre-P commit is rewritten
    _git(holder, "push", "-q", f"--force-with-lease=refs/heads/story/b:{p}",
         str(bare), "story/b:story/b")
    _git(holder, "fetch", str(bare),
         "+refs/heads/story/b:refs/remotes/origin/story/b")
    remote_head = _git(holder, "rev-parse", "origin/story/b").strip()
    local_head = _git(holder, "rev-parse", "story/b").strip()
    assert remote_head == local_head
    proc = subprocess.run(
        ["git", "-C", str(holder), "merge-base", "--is-ancestor", p, remote_head],
        capture_output=True, text=True,
    )
    assert proc.returncode == 1

    # Leg two, on a remote that never took the rebase: a teammate pushes a
    # commit onto P, the holder's merge of it exits 0 leaving each of the
    # holder's commits twice, and cherry marks the rebased copies `-` and
    # the commit made after the rebase `+`.
    bare = _bare(tmp_path, "two.git")
    holder = _clone(tmp_path, bare, "holder2")
    _push_bare(holder, bare)
    _git(holder, "checkout", "-q", "-b", "story/b")
    _commit(holder, "holder-own", "own\n")
    _git(holder, "push", "-q", str(bare), "story/b:story/b")
    p = _git(holder, "rev-parse", "story/b").strip()
    teammate = _clone(tmp_path, bare, "teammate2")
    (teammate / "moved.txt").write_text("target\n", encoding="utf-8")
    _git(teammate, "add", "-A")
    _git(teammate, "commit", "-qm", "target-move")
    _push_bare(teammate, bare)
    _git(holder, "fetch", str(bare), "+refs/heads/main:refs/remotes/origin/main")
    _git(holder, "rebase", "origin/main")
    # Before any merge, cherry marks the rebased copy `-`: its patch is the
    # pushed P's.
    cherry = _git(holder, "cherry", p, "story/b", "origin/main")
    marks = [line[0] for line in cherry.splitlines() if line.strip()]
    assert "-" in marks and "+" not in marks
    # a commit made after the rebase is `+`
    (holder / "after.txt").write_text("after\n", encoding="utf-8")
    _git(holder, "add", "-A")
    _git(holder, "commit", "-qm", "after-rebase")
    cherry = _git(holder, "cherry", p, "story/b", "origin/main")
    marks = [line[0] for line in cherry.splitlines() if line.strip()]
    assert "+" in marks
    # the teammate's commit lands on P; the holder's naive merge of it
    # exits 0 and leaves each of the holder's commits twice
    _git(teammate, "fetch", str(bare))
    _git(teammate, "checkout", "-q", "-B", "story/b", "origin/story/b")
    (teammate / "latecomer.txt").write_text("late\n", encoding="utf-8")
    _git(teammate, "add", "-A")
    _git(teammate, "commit", "-qm", "on-old-p")
    _push_bare(teammate, bare, branch="story/b")
    _git(holder, "fetch", str(bare),
         "+refs/heads/story/b:refs/remotes/origin/story/b")
    _git(holder, "merge", "-q", "--no-edit", "origin/story/b")
    count = _git(holder, "rev-list", "--count", "origin/main..story/b").strip()
    assert int(count) >= 3  # the rebased copy, the after-rebase commit, the merge


@requires_floor
def test_fact_18_ref_rule_walked(tmp_path):
    """The ref rule, walked command by command with plain git (fact 18):
    the state branch moves by commits and ff-only, the claim's loser has
    nothing to undo, the new holder's branch has no upstream until its
    first push with -u, and the old holder's next push is refused."""
    bare = _bare(tmp_path, "b.git")
    _ = _git(bare, "rev-parse", "main").strip()
    a = _clone(tmp_path, bare, "a")
    b = _clone(tmp_path, bare, "b")
    h = _git(a, "rev-parse", "HEAD").strip()
    # A takes the claim: a commit on the state branch, pushed.
    claim_a = _commit(a, "claim: a", "claim a\n")
    _push_bare(a, bare)
    # B's claim, built on the same H, loses: [rejected] (fetch first), and
    # B's own branch and worktree hold nothing to undo.
    claim_b = _commit(b, "claim: b", "claim b\n")
    proc = subprocess.run(
        ["git", "-C", str(b), "push", str(bare), f"{claim_b}:main"],
        capture_output=True, text=True,
    )
    assert proc.returncode == 1
    assert "(fetch first)" in proc.stderr
    # nothing to undo: the loser's branch still holds its own claim commit,
    # and the push moved nothing anywhere
    assert _git(b, "rev-parse", "HEAD").strip() == claim_b
    # B lists what arrived from H, the head its push was built on, and
    # finds the winner's claim there.
    _git(b, "fetch", str(bare), "+refs/heads/main:refs/remotes/origin/main")
    arrived = _git(b, "diff-tree", "-r", "--no-renames", "--name-only", "-z", h,
                   "origin/main")
    assert "f.txt" in arrived
    # The new holder's story branch is created at the fetched commit id and
    # has no upstream until its first push with -u, and then its own name.
    fetched = _git(b, "rev-parse", "origin/main").strip()
    _git(b, "branch", "story/handoff", fetched)  # at the commit id, not the tracking ref
    line = _git(b, "for-each-ref",
                "--format=%(upstream:remotename)|%(upstream:remoteref)",
                "refs/heads/story/handoff").strip()
    assert line == "|"
    _git(b, "push", "-q", "-u", "origin", "story/handoff:story/handoff")
    line = _git(b, "for-each-ref",
                "--format=%(upstream:remotename)|%(upstream:remoteref)",
                "refs/heads/story/handoff").strip()
    assert line.endswith("|refs/heads/story/handoff")
    # The old holder's later push of its branch is refused: the remote moved.
    _git(a, "branch", "story/loser", claim_a)
    proc = subprocess.run(
        ["git", "-C", str(a), "push", str(bare), "story/loser:story/loser",
         f"--force-with-lease=refs/heads/story/loser:{claim_a}"],
        capture_output=True, text=True,
    )
    assert proc.returncode != 0
    # The mounted branch moved only by the winner's commit here, and B —
    # the loser — never moved a thing of its own: its next step is the
    # fast-forward that takes the winner's work in, which keeps an agent's
    # uncommitted file.
    assert _git(bare, "rev-parse", "main").strip() == claim_a
    _git(b, "checkout", "-q", "story/handoff")
    assert _git(b, "rev-parse", "HEAD").strip() == claim_a
    marker = b / "uncommitted.txt"
    marker.write_text("agent's file\n", encoding="utf-8")
    _git(b, "merge", "--ff-only", "origin/main")
    assert marker.read_text(encoding="utf-8") == "agent's file\n"
    assert _git(b, "rev-parse", "HEAD").strip() == claim_a
