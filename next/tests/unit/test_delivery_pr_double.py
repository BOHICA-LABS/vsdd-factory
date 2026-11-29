"""The gh test double (plan delivery-pr.md 3.6, 7 ``td``)."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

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


def _gh(tmp_path: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [str(Path(__file__).resolve().parents[1] / "doubles" / "gh" / "gh"), *args],
        capture_output=True, text=True, env=_env(tmp_path), timeout=30,
    )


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
    """One row of HANDLERS for each form of D2 (plan delivery-pr.md D2), and
    the test seam's sleeper."""
    assert set(gh_double.HANDLERS) == {
        ("pr", "list"), ("pr", "view"), ("pr", "create"), ("pr", "checks"),
        ("pr", "merge"), ("pr", "close"), ("test", "sleep"),
        ("api",),  # doctor's api -i read-only row (T1, WR-doctor-C1-1)
    }
    _ = tmp_path, _repo
