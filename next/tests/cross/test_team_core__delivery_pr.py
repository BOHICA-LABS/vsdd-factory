"""P10, team-core to delivery-pr (wave-2/ORDER.md 6.1): the delivery's remote
of the target branch is ``vsdd.state.remotes.branch_remote``. Runs when both
units are on a stack."""

from __future__ import annotations

import subprocess

import pytest

from tests.doubles.gh import control
from tests.unit import delivery_pr_fixtures as fp
from tests.unit import _repo

pytest.importorskip("vsdd.state.remotes")

STORY = fp.STORY


def _work(world):
    return fp.work(world.root, run=world.run)


def test_no_remote_answers_p4a(tmp_path, monkeypatch):
    """``branch_remote`` answers ``none`` for a target with no upstream and no
    remote, and the delivery refuses with P4a (3.2)."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    _repo.set_keys(world.root, "delivery", mode="pr")
    # strip the fixture's remote and upstream: the target has neither
    subprocess.run(["git", "remote", "remove", "up"], cwd=world.root, check=True,
                   capture_output=True)
    from vsdd.state.remotes import branch_remote

    choice = branch_remote(world.root, "develop")
    assert choice.status == "none" and not choice.ok
    out = _work(world)
    assert out["state"] == "refused"
    assert out["error"] == (
        'delivery.mode = "pr" needs a remote: add one, '
        'or a person sets delivery.mode = "local"'
    )


def test_foreign_answer_is_p4b(tmp_path, monkeypatch):
    """Any other answer that is not ``.ok`` is P4b with its message: two
    remotes and no upstream on the target is the ambiguous case (the
    fixture's upstream is unset, so ``branch_remote`` cannot answer
    ``upstream`` for it; WR-delivery-pr-16)."""
    world = fp.deliverable_pr(tmp_path / "b", monkeypatch)
    _repo.set_keys(world.root, "delivery", mode="pr")
    subprocess.run(["git", "remote", "add", "two",
                    "https://github.com/acme/other.git"], cwd=world.root,
                   check=True, capture_output=True)
    subprocess.run(["git", "branch", "--unset-upstream", "develop"],
                   cwd=world.root, check=True, capture_output=True)
    from vsdd.state.remotes import branch_remote

    choice = branch_remote(world.root, "develop")
    assert not choice.ok
    out = _work(world)
    assert out["state"] == "refused"
    assert out["error"] == choice.message
    # the refusal came before any push (plan section 7)
    done = subprocess.run(
        ["git", "-C", str(world.bare), "rev-parse",
         f"refs/heads/story/{world.story}"],
        capture_output=True, text=True)
    assert done.returncode != 0, "nothing is pushed before P4b"


def test_upstream_delivery_merges(tmp_path, monkeypatch):
    """The real ``upstream`` answer serves the delivery end to end."""
    world = fp.deliverable_pr(tmp_path / "ok", monkeypatch)
    _repo.set_keys(world.root, "delivery", mode="pr")
    control.set_checks(world.state_dir, {"1": [fp.one_check("pass")]})
    from vsdd.state.remotes import branch_remote

    choice = branch_remote(world.root, "develop")
    assert choice.ok and choice.remote == "up"
    out = _work(world)
    assert out["state"] == "merged", out["error"]
    assert out["pr"] == "https://github.com/acme/tally/pull/1"
