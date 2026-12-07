"""The gh test double (plan delivery-pr.md 3.6, 7 ``td``)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.doubles.gh import control, gh_double
from tests.unit import _repo


def _env(tmp_path: Path) -> dict:
    env = dict(os.environ)
    env["GH_DOUBLE_STATE"] = str(tmp_path / "state")
    return env


def _seed(tmp_path: Path) -> Path:
    bare = tmp_path / "remote.git"
    subprocess.run(["git", "init", "--bare", "-b", "develop", "-q", str(bare)], check=True)
    subprocess.run(["git", "-C", str(bare), "commit-tree", "--help"], capture_output=True)
    subprocess.run(
        ["git", "-C", str(tmp_path), "init", "-q", "-b", "develop", "seed"], check=True
    )
    seed = tmp_path / "seed"
    _git(seed, "commit", "--allow-empty", "-qm", "root")
    _git(seed, "branch", "story/S-1.01")
    _git(seed, "push", "-q", str(bare), "develop", "story/S-1.01")
    control.seed(tmp_path / "state", bare)
    return bare


def _git(where: Path, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=where, capture_output=True, text=True)
    if done.returncode != 0:
        raise AssertionError(f"git {' '.join(args)}: {done.stderr}")
    return done.stdout


def _gh(tmp_path: Path, *args: str, env=None) -> subprocess.CompletedProcess:
    return subprocess.run(
        [str(Path(__file__).resolve().parents[1] / "doubles" / "gh" / "gh"), *args],
        capture_output=True, text=True, env=env or _env(tmp_path), timeout=30,
    )


_FLOOR_GIT = """\
#!/bin/sh
# The floor's git (2.34.1, the leg linux-git-floor): `merge-tree
# --write-tree` is unknown to it, every other call is the real git's.
if [ "$1" = merge-tree ] && [ "$2" = --write-tree ]; then
  echo "fatal: unknown rev --write-tree" >&2
  exit 128
fi
exec "$TEAM_FLOOR_GIT" "$@"
"""


def _floor_env(tmp_path: Path) -> dict:
    """A git first on the PATH of the double's process that answers
    ``merge-tree --write-tree`` as git 2.34.1 does (ORCH-210: ``fatal:
    unknown rev --write-tree``, exit 128) and hands every other call to
    the real git."""
    real = shutil.which("git")
    assert real, "no git on the path"
    shim = tmp_path / "floor-git-bin"
    shim.mkdir()
    program = shim / "git"
    program.write_text(_FLOOR_GIT, encoding="utf-8")
    program.chmod(0o755)
    env = _env(tmp_path)
    env["PATH"] = os.pathsep.join([str(shim), env.get("PATH", "")])
    env["TEAM_FLOOR_GIT"] = real
    return env


def _one_file_commits(bare: Path, seed: Path, story_lines: "list[str] | None",
                      base_lines: "list[str]") -> "tuple[str, str]":
    """A file with one version on the story branch and another on the base
    branch, both grown by real commits from one committed base version on
    develop itself (the file lands there first, so the two sides' changes
    are line edits against a common ancestor and the trial's content merge
    — not an add/add — is what answers); the story branch is moved afresh,
    so its push is forced. A ``story_lines`` of ``None`` deletes the file
    on the story side. Answers the two tips."""
    _git(seed, "fetch", "-q", str(bare), "develop")
    _git(seed, "reset", "--hard", "FETCH_HEAD")
    (seed / "shared.txt").write_text("\n".join(CLEAN_LINES) + "\n", encoding="utf-8")
    _git(seed, "add", "shared.txt")
    _git(seed, "commit", "-qm", "the file lands")
    _git(seed, "push", "-q", str(bare), "develop")
    _git(seed, "checkout", "-B", "story/S-2.01", "develop")
    if story_lines is None:
        _git(seed, "rm", "-q", "shared.txt")
    else:
        (seed / "shared.txt").write_text("\n".join(story_lines) + "\n", encoding="utf-8")
        _git(seed, "add", "shared.txt")
    _git(seed, "commit", "-qm", "the story side")
    _git(seed, "push", "-q", "--force", str(bare), "story/S-2.01")
    _git(seed, "checkout", "develop")
    (seed / "shared.txt").write_text("\n".join(base_lines) + "\n", encoding="utf-8")
    _git(seed, "add", "shared.txt")
    _git(seed, "commit", "-qm", "the base side")
    _git(seed, "push", "-q", str(bare), "develop")
    return (_git(seed, "rev-parse", "story/S-2.01").strip(),
            _git(seed, "rev-parse", "develop").strip())


def _pr(tmp_path: Path, branch: str, story: str, env=None) -> None:
    _gh(tmp_path, "pr", "create", "--head", branch, "--base", "develop",
        "--title", "t", "--body-file", str(_body(tmp_path, story)), env=env)


CLEAN_LINES = ["one", "two", "three", "four", "five", "six", "seven", "eight"]


def test_floor_git_merges_without_write_tree(tmp_path):
    """Under a git that knows no ``merge-tree --write-tree`` (2.34.1, the
    floor the leg linux-git-floor runs) the double still answers MERGEABLE
    for a clean pull request and merges it, and CONFLICTING for a
    conflicting one, whose merge is refused (ORCH-210); the base answered
    UNKNOWN for everything there, so a delivery waited for ever."""
    _seed(tmp_path)
    seed = tmp_path / "seed"
    floor = _floor_env(tmp_path)

    args, head = _pull_args(tmp_path, seed)
    made = _gh(tmp_path, *args, env=floor)
    assert made.returncode == 0, made.stderr
    view = _gh(tmp_path, "pr", "view", "1", "--json", "number,mergeable", env=floor)
    assert view.returncode == 0, view.stderr
    assert json.loads(view.stdout)["mergeable"] == "MERGEABLE", view.stdout
    merged = _gh(tmp_path, "pr", "merge", "1", "--squash", "--subject", "s",
                 "--body", "Factory-Story: S-1.01", env=floor)
    assert merged.returncode == 0, merged.stderr
    state = control.read(tmp_path / "state")
    assert state["pulls"][0]["state"] == "MERGED", state["pulls"][0]

    # the conflicting pull request: both sides change the same line
    _one_file_commits(
        tmp_path / "remote.git", seed,
        ["ONE", "two", "three", "four", "five", "six", "seven", "eight"],
        ["uno", "two", "three", "four", "five", "six", "seven", "eight"],
    )
    _pr(tmp_path, "story/S-2.01", "Factory-Story: S-2.01", env=floor)
    view = _gh(tmp_path, "pr", "view", "2", "--json", "number,mergeable", env=floor)
    assert view.returncode == 0, view.stderr
    assert json.loads(view.stdout)["mergeable"] == "CONFLICTING", view.stdout
    refused = _gh(tmp_path, "pr", "merge", "2", "--squash", "--subject", "s",
                  "--body", "Factory-Story: S-2.01", env=floor)
    assert refused.returncode != 0, refused.stdout
    assert "does not merge cleanly" in refused.stderr, refused.stderr


def test_trial_tree_matches_write_tree(tmp_path):
    """Where git has ``merge-tree --write-tree`` (2.38 and over, measured
    on 2.43.0), the double's trial reads the same verdict and the same
    merged tree as the reference for the fixtures' pull requests — a clean
    content merge and a delete against a modification among them, each
    case held to its own named verdict too; skipped by name on a git below
    2.38 (ORCH-210). The named difference (C1-5): a rename on one side
    with an edit of the old path on the other reads CONFLICTING from the
    double and MERGEABLE from the reference, which detects the rename."""
    bare = _seed(tmp_path)
    seed = tmp_path / "seed"
    cases = []

    # one sided: the story branch is the only one that moved
    args, _head = _pull_args(tmp_path, seed)
    _gh(tmp_path, *args)
    cases.append((_git(seed, "rev-parse", "story/S-1.01").strip(),
                  _git(seed, "rev-parse", "develop").strip(), "MERGEABLE"))

    # both sides changed, far lines apart: a clean content merge — the
    # story side changes line 1, the base side line 8, off the shared
    # base version the helper commits first
    story, base_head = _one_file_commits(
        bare, seed,
        ["ONE", "two", "three", "four", "five", "six", "seven", "eight"],
        ["one", "two", "three", "four", "five", "six", "seven", "EIGHT"])
    _pr(tmp_path, "story/S-2.01", "Factory-Story: S-2.01")
    cases.append((story, base_head, "MERGEABLE"))

    # the same change on both sides: one line, the same way, two commits
    same = ["nine", "TWO", "three", "four", "five", "six", "seven", "eight"]
    story, base_head = _one_file_commits(bare, seed, same, same)
    _pr(tmp_path, "story/S-2.01", "Factory-Story: S-2.01")
    cases.append((story, base_head, "MERGEABLE"))

    # both sides changed the same line
    story, base_head = _one_file_commits(
        bare, seed,
        ["ONE", "two", "three", "four", "five", "six", "seven", "eight"],
        ["uno", "two", "three", "four", "five", "six", "seven", "eight"])
    _pr(tmp_path, "story/S-2.01", "Factory-Story: S-2.01")
    cases.append((story, base_head, "CONFLICTING"))

    # delete against modify: the story side removed the file, the base
    # side changed its line 8
    story, base_head = _one_file_commits(
        bare, seed, None,
        ["one", "two", "three", "four", "five", "six", "seven", "EIGHT"])
    _pr(tmp_path, "story/S-2.01", "Factory-Story: S-2.01")
    cases.append((story, base_head, "CONFLICTING"))

    probe = subprocess.run(
        ["git", "merge-tree", "--write-tree", "HEAD", "HEAD"],
        cwd=str(bare), capture_output=True, text=True,
    )
    if probe.returncode == 128 and "unknown rev" in probe.stderr:
        pytest.skip("this git has no merge-tree --write-tree (below 2.38)")

    for number, (head, base_head, wanted) in enumerate(cases, start=1):
        verdict, tree = gh_double._trial_tree(bare, base_head, head)
        reference = subprocess.run(
            ["git", "merge-tree", "--write-tree", base_head, head],
            cwd=str(bare), capture_output=True, text=True,
        )
        if reference.returncode == 0:
            expected_verdict, expected_tree = "MERGEABLE", \
                reference.stdout.strip().splitlines()[0].strip()
        elif reference.returncode == 1:
            expected_verdict, expected_tree = "CONFLICTING", ""
        else:
            expected_verdict, expected_tree = "UNKNOWN", ""
        assert verdict == wanted, (number, verdict, wanted)
        assert verdict == expected_verdict, (number, verdict, reference.stderr)
        assert tree == expected_tree, number

    # the named difference (C1-5): a rename on one side with an edit of
    # the old path on the other — the double's path-by-path merge reads no
    # names and conflicts, the reference's rename detection merges; a
    # change on either side is seen here
    _git(seed, "fetch", "-q", str(bare), "develop")
    _git(seed, "reset", "--hard", "FETCH_HEAD")
    _git(seed, "checkout", "-B", "story/S-3.01", "develop")
    _git(seed, "mv", "shared.txt", "moved.txt")
    _git(seed, "commit", "-qm", "the rename")
    _git(seed, "push", "-q", str(bare), "story/S-3.01")
    _git(seed, "checkout", "develop")
    (seed / "shared.txt").write_text(
        "uno\n" + "\n".join(CLEAN_LINES[1:]) + "\n", encoding="utf-8")
    _git(seed, "add", "shared.txt")
    _git(seed, "commit", "-qm", "the old path edited")
    _git(seed, "push", "-q", str(bare), "develop")
    rename_head = _git(seed, "rev-parse", "story/S-3.01").strip()
    rename_base = _git(seed, "rev-parse", "develop").strip()

    verdict, _tree = gh_double._trial_tree(bare, rename_base, rename_head)
    assert verdict == "CONFLICTING", verdict
    reference = subprocess.run(
        ["git", "merge-tree", "--write-tree", rename_base, rename_head],
        cwd=str(bare), capture_output=True, text=True,
    )
    assert reference.returncode == 0, reference.stderr  # the reference renames


def _pull_args(tmp_path: Path, seed: Path) -> tuple:
    head = _git(seed, "rev-parse", "story/S-1.01").strip()
    return ["pr", "create", "--head", "story/S-1.01", "--base", "develop",
            "--title", "t", "--body-file", str(_body(tmp_path, "Factory-Story: S-1.01"))], head


def _body(tmp_path: Path, trailer: str) -> Path:
    path = tmp_path / "body.txt"
    path.write_text(f"a body\n\n{trailer}\n", encoding="utf-8")
    return path


def test_unsupported(tmp_path):
    """A call with no row exits 1 with the fixed line and is logged (3.6)."""
    _seed(tmp_path)
    done = _gh(tmp_path, "pr", "rebase", "1")
    assert done.returncode == 1
    assert done.stderr.strip() == "unsupported in the test double"
    names = [one["argv"][:2] for one in control.calls(tmp_path / "state")]
    assert ["pr", "rebase"] in names


def test_match_head(tmp_path):
    """``pr merge`` merges for real in the bare repository and refuses a head
    other than ``--match-head-commit`` (3.6)."""
    bare = _seed(tmp_path)
    seed = tmp_path / "seed"
    args, head = _pull_args(tmp_path, seed)
    done = _gh(tmp_path, *args)
    assert done.returncode == 0, done.stderr
    wrong = _gh(tmp_path, "pr", "merge", "1", "--match-head-commit",
                "0" * 40, "--squash", "--subject", "s", "--body", "Factory-Story: S-1.01")
    assert wrong.returncode == 1
    assert "does not match" in wrong.stderr

    good = _gh(tmp_path, "pr", "merge", "1", "--match-head-commit", head,
               "--squash", "--subject", "S-1.01: t", "--body", "Factory-Story: S-1.01")
    assert good.returncode == 0, good.stderr
    merged = _git(bare, "rev-parse", "refs/heads/develop").strip()
    state = control.read(tmp_path / "state")
    pull = state["pulls"][0]
    assert pull["state"] == "MERGED"
    assert pull["merged"] == merged
    parents = _git(bare, "show", "-s", "--format=%P", merged).split()
    assert len(parents) == 1  # --squash: one parent, the base branch's head
    assert "Factory-Story: S-1.01" in _git(bare, "show", "-s", "--format=%B", merged)


def test_state_lock(tmp_path):
    """Concurrent writers leave one clean state: five creates in flight make
    five pulls and one next number (3.6)."""
    _seed(tmp_path)
    seed = tmp_path / "seed"
    args, _head = _pull_args(tmp_path, seed)
    procs = [
        subprocess.Popen(
            [str(Path(__file__).resolve().parents[1] / "doubles" / "gh" / "gh"), *args],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=_env(tmp_path),
        )
        for _ in range(5)
    ]
    for one in procs:
        assert one.wait(timeout=30) == 0
    state = control.read(tmp_path / "state")
    assert len(state["pulls"]) == 5
    assert state["next_number"] == 6


def test_handlers_cover_d2(tmp_path):
    """One row of HANDLERS for each form of D2 (plan delivery-pr.md D2), the
    test seam's sleeper, and the release page's two calls that team delivery
    gave the double (plan team-delivery.md: the rows ``("release",
    "create")`` and ``("release", "view")``)."""
    assert set(gh_double.HANDLERS) == {
        ("pr", "list"), ("pr", "view"), ("pr", "create"), ("pr", "checks"),
        ("pr", "merge"), ("pr", "close"), ("test", "sleep"),
        ("api",),  # doctor's api -i read-only row (T1, WR-doctor-C1-1)
        # the release page's calls (team-delivery: REL-5, RT T1's calls a and b)
        ("release", "create"), ("release", "view"),
    }
    _ = tmp_path, _repo
