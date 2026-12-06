"""The delivery on a team and the hand-commit readers on one tree (O6 6.1
row 2; RT P1, T7): a real ``pr`` delivery records what it put on the
target, and the target's listing — the read the gates run — lists nothing
for it; an adoption the tool marks ``unreviewed`` is listed. Provider:
``team-delivery``'s delivery and its adoption; consumer: the gates'
``HC.listing``. Skips, naming the unit and the promise, while that unit is
not on the tree; on this base both stand.

Skipped here, kept for their legs' owners: T7's third leg (a ``pr`` release
against a repository that declines direct pushes — the recording side is
this file's local ``release`` leg and the fourth leg's budget is
``team-delivery``'s own ``sv`` measurement) and the fourth leg (the survey's
one remote budget, ``team-delivery``'s ``sv::budget`` rows)."""

from __future__ import annotations

from pathlib import Path

from tests.unit import delivery_fixtures as fx
from tests.unit.test_team_delivery_deliver import (  # noqa: F401  (pytest fixture)
    world,
)
from tests.unit.test_team_delivery_deliver import _adopt, _git, _work
from vsdd.state import handcommits as HC

TARGET = "develop"


def _target_head(w) -> str:
    _git(w, "fetch", "-q", "up")
    return _git(w, "rev-parse", f"refs/remotes/up/{TARGET}").strip()


def test_pr_delivery_lists_nothing(tmp_path, world):  # noqa: F811
    """Leg 1: a real ``pr`` delivery records ``merged_sha`` and ``landed``,
    and the gate's listing of the target's first-parent line — the read
    T-NOTICE's gates run — lists nothing."""
    _git(world, "push", "-q", "up", f"story/{world.story}")
    from tests.doubles.gh import control
    from tests.unit import delivery_pr_fixtures as fp

    control.set_checks(world.state_dir, {"1": [fp.one_check("pass")]})
    out = _work(world)
    assert out["state"] == "merged", out
    delivery = fx.closure_of(world.root, world.story)["delivery"]
    assert delivery["merged_by"]["how"] == "gates"
    assert delivery["landed"], "the delivery records what it landed"
    head = _target_head(world)
    listed = HC.listing(world.root, world.cycle, branch=TARGET, head=head)
    assert listed.state == "listed", listed.error
    assert listed.commits == (), listed.commits


def test_unreviewed_adoption_is_listed(tmp_path, world):  # noqa: F811
    """Leg 2: a pull request the host merged at another head, adopted
    ``unreviewed``, is a hand commit of the target: the listing names it."""
    _git(world, "push", "-q", "up", f"story/{world.story}")
    _git(world, "commit", "-qm", "a head commit on the target",
         "--allow-empty")
    # the host merged the story branch at a head no verdict covers: the
    # tool's next delivery adopts it ``unreviewed`` (D5). The pull
    # request's head is the story branch's pushed tip, past the reviewed
    # head — D5's first door does not open (the sealed form's own world).
    merged = _host_merge_at(world)
    from vsdd.delivery import remote as remote_mod

    remote_mod.fetch(_ctx_of(world), "up", TARGET)
    remote_mod.fetch(_ctx_of(world), "up", f"story/{world.story}")
    pr_head = _git(world, "rev-parse",
                   f"refs/remotes/up/story/{world.story}").strip()
    _run_adopt(world, merged, head=pr_head)
    delivery = fx.closure_of(world.root, world.story)["delivery"]
    assert delivery["merged_by"]["how"] == "unreviewed", delivery
    _ = _run_adopt

    head = _target_head(world)
    listed = HC.listing(world.root, world.cycle, branch=TARGET, head=head)
    assert listed.state == "listed", listed.error
    assert [one["commit"] for one in listed.commits] == [merged], listed.commits


def _ctx(w):
    from tests.unit import delivery_fixtures as fx

    return fx.job_context(w.root, w.story)


def _host_merge_at(w) -> str:
    """The host's merge of the story branch into the target, made in a
    second clone and pushed there (the delivery_pr_flow's shape)."""
    import subprocess

    clone = Path(w.root).parent / "mate"
    subprocess.run(["git", "clone", "-q", "--origin", "up",
                    str(w.bare), str(clone)],
                   check=True, capture_output=True)
    subprocess.run(["git", "-C", str(clone), "fetch", "-q", "up"],
                   check=True, capture_output=True)
    marker = clone / "an extra commit.txt"
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text("an extra commit on the story branch\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(clone), "checkout", "-q", "-b",
                    "story/" + w.story, "up/story/" + w.story],
                   check=True, capture_output=True)
    subprocess.run(["git", "-C", str(clone), "add", "-A"],
                   check=True, capture_output=True)
    subprocess.run(["git", "-C", str(clone), "commit", "-qm",
                    "an extra commit on the story branch"],
                   check=True, capture_output=True)
    subprocess.run(["git", "-C", str(clone), "push", "-q", "up",
                    "story/" + w.story], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(clone), "checkout", "-q", "develop"],
                   check=True, capture_output=True)
    done = subprocess.run(["git", "-C", str(clone), "merge", "--no-ff", "-m",
                           f"Merge pull request #9 from acme/story/{w.story}",
                           "up/story/" + w.story],
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stderr + done.stdout
    subprocess.run(["git", "-C", str(clone), "push", "-q", "up", TARGET],
                   check=True, capture_output=True)
    return subprocess.run(
        ["git", "-C", str(clone), "rev-parse", "HEAD"],
        capture_output=True, text=True, check=True).stdout.strip()


def _ctx_of(w):
    from tests.unit import delivery_fixtures as fx

    return fx.job_context(w.root, w.story, w.run)


def _run_adopt(w, merged: str, head: str = "") -> dict:
    """The delivery's adoption of a pull request the host merged: the same
    answer ``vsdd story deliver`` gives, through the real adopter. ``head``
    is the pull request's own head; the reviewed head stands where the
    world's is meant."""
    from tests.unit.test_team_delivery_deliver import _pull

    return _adopt(w, _pull(head=head or w.head, merged=merged))
