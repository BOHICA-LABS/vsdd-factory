"""The project builder the hand-commits tests start from (plan
widen/wave-6/hand-commits-1.md section 2).

On ``survey_build_project`` and, through it, ``survey_plan_project`` (the
real stores and the real ``vsdd``); beside them the git plumbing the
hand-commit histories need: a bare remote, a teammate's clone — at a path
with a space and an accent, the one the listings are judged on — and
commits by another author. The closures a history records are written
through ``closure_update``, so the shapes the library reads are the shapes
the store writes.
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from . import survey_build_project as sbp
from .survey_plan_project import CYCLE  # noqa: F401  (the tests' cycle id)

SESSION = "sess-hand-commits"


@dataclass
class History:
    """The sample project, its bare remote and the teammate's clone."""

    root: Path
    bare: Path
    partner: Path
    cycle: str = CYCLE
    commits: list = field(default_factory=list)

    @property
    def head(self) -> str:
        return _git(self.root, "rev-parse", "HEAD")


def make(tmp_path, *, cycle: str = CYCLE, team: bool = False,
         name: str = "proj") -> History:
    """The story-ready project with a bare remote and a teammate's clone;
    ``branch.develop.remote`` names the remote, so ``branch_remote``
    answers ``upstream`` whether or not team use is on. The clone lives at
    a path with a space and an accent (5.1)."""
    _ = name
    root = sbp.make(tmp_path, cycle=cycle)
    bare = Path(tmp_path) / "bare.git"
    _git(root, "init", "-q", "--bare", str(bare))
    _git(root, "push", "-q", str(bare), "HEAD:refs/heads/develop")
    # the bare's HEAD names the branch a clone checks out
    _git(root, "--git-dir", str(bare), "symbolic-ref", "HEAD",
         "refs/heads/develop")
    _git(root, "remote", "add", "origin", str(bare))
    _git(root, "config", "branch.develop.remote", "origin")
    _git(root, "fetch", "origin")
    _git(root, "branch", "--set-upstream-to=origin/develop", "develop")
    partner = Path(tmp_path) / "tallé bois" / "partner"
    _git(root, "clone", "-q", str(bare), str(partner))
    _git(partner, "config", "user.name", "Bob Field")
    _git(partner, "config", "user.email", "bob@example.test")
    if team:
        from ._repo import set_keys

        set_keys(root, "team", enabled=True)
    return History(root=root, bare=bare, partner=partner, cycle=cycle)


def commit(history: History, files: dict, message: str,
           author=("Bob Field", "bob@example.test"), *, repo=None,
           force: bool = False) -> str:
    """One commit by another author on the checked-out branch; answers the
    full id. With ``force``, paths the sample's git exclude holds back
    (``.factory/`` itself) are added all the same — the tool's own state
    commits are the one use."""
    where = history.root if repo is None else repo
    for name, text in files.items():
        path = Path(where) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    _git(where, "add", "-A", *(["-f"] if force else []))
    _git(where, "-c", f"user.name={author[0]}",
         "-c", f"user.email={author[1]}", "commit", "-qm", message)
    sha = _git(where, "rev-parse", "HEAD")
    history.commits.append(sha)
    return sha


def merge(history: History, branch: str, message: str,
          author=("Ada Quarry", "ada@example.test")) -> str:
    """The merge of ``branch`` into the checked-out branch, --no-ff, by
    another author; answers the merge commit's id."""
    _git(history.root, "-c", f"user.name={author[0]}",
         "-c", f"user.email={author[1]}",
         "merge", "--no-ff", "-q", "-m", message, branch)
    sha = _git(history.root, "rev-parse", "HEAD")
    history.commits.append(sha)
    return sha


def close_wave(history: History, wave: str = "W-01", *, sha: str = "",
               rounds=(1,)) -> str:
    """The wave closure ``_start`` reads: ``gate-r<k>`` done rounds at
    ``sha`` (newest at the history's base) and ``state: closed``. Answers
    the round's ``sha``."""
    from vsdd.state.cycles import closure_update

    at = sha or _git(history.root, "rev-parse", "HEAD")

    def mutate(record: dict) -> None:
        stages = record.setdefault("stages", {})
        for number in rounds:
            stages[f"gate-r{number}"] = {"state": "done", "sha": at,
                                         "round": number, "at": ""}
        record["state"] = "closed"
        record["closed"] = "2026-12-01T08:00:00Z"

    closure_update(history.root, history.cycle, "wave", wave, mutate)
    return at


def delivery(history: History, story: str, *, merged_sha: str, base: str = "",
             landed=None, hand_commits=None, merged_by=None) -> dict:
    """A delivered story closure with the team keys of the promise
    (O6 6.1, row 2): ``merged_sha``, ``landed``, ``hand_commits``,
    ``merged_by``, ``base``."""
    from vsdd.state.cycles import closure_update

    payload = {"merged_sha": merged_sha, "base": base}
    if landed is not None:
        payload["landed"] = list(landed)
    if hand_commits is not None:
        payload["hand_commits"] = list(hand_commits)
    if merged_by is not None:
        payload["merged_by"] = dict(merged_by)

    def mutate(record: dict) -> None:
        record.setdefault("delivery", {}).update(payload)
        record["position"] = "delivered"

    return closure_update(history.root, history.cycle, "story", story, mutate)


def release(history: History, *, commit: str, landed=None,
            approved: str = "") -> dict:
    """A release closure with the keys of the promise (O6 6.4, row
    ``release``): ``release.commit``, ``release.landed``,
    ``release.approved``."""
    from vsdd.state.cycles import closure_update

    payload = {"commit": commit, "approved": approved or commit}
    if landed is not None:
        payload["landed"] = list(landed)

    def mutate(record: dict) -> None:
        record["release"] = dict(payload)

    return closure_update(history.root, history.cycle, "release", "", mutate)


def item(commit: str) -> str:
    """The item form the tests assert on."""
    from vsdd.state import handcommits as HC

    return HC.item(commit)


def _git(root, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=root, capture_output=True,
                          text=True)
    if done.returncode != 0:
        raise AssertionError(f"git {' '.join(args)}: {done.stderr.strip()}")
    return done.stdout.strip()
