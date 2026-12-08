"""ORCH-1764, the round's own test: a claim nobody works under leaves at a
full sync — the one after the sync that pulls it in, never that one.

Measured on the base (co-final-product-353, cea7de868b1c1e516f5440175dd
f6eda6705535b) through the real launcher, twice per kind, before any line
was written (the plays and their answers are kept with the round's
report): a story take whose push the remote's slow hook outlasts ends
``the take budget of 30 s is spent`` with the claim on the remote and
nothing in the mount; the next full sync answers ``synced`` with ``pulled
1`` and ``settled []`` and the claim STILL stands on the remote; the
following full sync removes it and publishes the removal. The same for an
``open`` claim whose opening died at the budget before it wrote the cycle
record. T-RELEASE's cell holds as its table spells it ("T-RELEASE says
which full sync removes it"); the finding's page doubt is settled on the
product's side: no product line moves, and this test pins the measured
shape.
"""

from __future__ import annotations

import subprocess

import pytest

from tests.unit._team_claims import CYCLE, stories
from tests.unit._team_sync import hook, pair
from tests.unit.test_team_claims_hold import _pair
from vsdd.state import claims
from vsdd.state.cycles import cycle_open
from vsdd.state.store import StoreRefused
from vsdd.state.sync import sync as run_sync

#: The remote hook's sleep, longer than the take budget the test grants
#: (break the tie: the push must outlast it, and the budget must die
#: between the accepted push and the take-in).
HOOK_SLEEP = 5
#: The take's whole budget once the test's process has started it.
BUDGET = 3.0


@pytest.fixture(autouse=True)
def _tight_budget(monkeypatch):
    """The take's budget is process-wide and lazy: this test starts it
    inside the take and keeps it short, so the remote hook outlasts it."""
    monkeypatch.setattr(claims, "TAKE_BUDGET", BUDGET)
    monkeypatch.setattr(claims, "_budget_until", 0.0)


def _claims_on_bare(bare) -> list:
    out = subprocess.run(
        ["git", "--git-dir", str(bare), "ls-tree", "-r", "--name-only",
         "factory-artifacts"],
        capture_output=True, text=True, check=True)
    return sorted(line for line in out.stdout.splitlines()
                  if "/claims/" in line)


def _spent_take_over_the_slow_hook(bare, ctl) -> None:
    body = (
        "#!/bin/sh\n"
        'if [ -f "%s" ]; then sleep %d; fi\n'
        "exit 0\n" % (ctl / "slow", HOOK_SLEEP)
    )
    hook(bare, "post-receive", body)


def test_a_claim_nobody_works_under_leaves_at_a_later_full_sync(tmp_path,
                                                                monkeypatch):
    """The spent take leaves the claim on the remote only; the pulling
    full sync takes it in and settles nothing; the following full sync
    removes it and publishes the removal. Both kinds: a story claim of
    this clone with no live run and a story not begun, and an ``open``
    claim whose opening never wrote the cycle record."""
    # -- the story claim, as play (a) makes it ---------------------------
    ns = _pair(tmp_path / "story")
    made = stories(ns, 1)
    story = made[0]
    ctl = ns.origin.parent / "ctl"
    ctl.mkdir(exist_ok=True)
    (ctl / "slow").write_text("on\n", encoding="utf-8")
    _spent_take_over_the_slow_hook(ns.bare, ctl)
    taken = claims.take(ns.origin, [(f"story.{story}", CYCLE)],
                        run="r-spent", workflow="story")
    (ctl / "slow").unlink()
    assert taken["ok"] is False, taken
    assert "the take budget of 30 s is spent" in str(taken["error"]), taken
    assert taken.get("commit"), "the busy answer is the one after the push"
    on_bare = _claims_on_bare(ns.bare)
    assert on_bare == [f"cycles/{CYCLE}/claims/story.{story}.json"], on_bare
    assert not (ns.origin / ".factory" / "cycles" / CYCLE / "claims" /
                f"story.{story}.json").exists(), "the mount took the claim in"

    # the next full sync pulls the claim in and leaves it standing
    pulling = run_sync(ns.origin, "sync")
    assert pulling["ok"] is True, pulling
    assert pulling["state"] == "synced", pulling
    assert (ns.origin / ".factory" / "cycles" / CYCLE / "claims" /
            f"story.{story}.json").exists(), "the claim never arrived"
    assert _claims_on_bare(ns.bare) == on_bare, "the claim left early"
    assert pulling.get("settled", []) == [], pulling

    # the following full sync removes it and publishes the removal
    removing = run_sync(ns.origin, "sync")
    assert removing["ok"] is True, removing
    assert removing["state"] == "synced", removing
    assert not (ns.origin / ".factory" / "cycles" / CYCLE / "claims" /
                f"story.{story}.json").exists(), "the claim stays in the mount"
    assert _claims_on_bare(ns.bare) == [], "the removal never published"

    # -- the open claim, whose opening never wrote the cycle record ------
    other = pair(tmp_path / "open")
    monkeypatch.setattr(claims, "_budget_until", 0.0)  # this world's own take
    other_ctl = other.origin.parent / "ctl"
    other_ctl.mkdir(exist_ok=True)
    (other_ctl / "slow").write_text("on\n", encoding="utf-8")
    _spent_take_over_the_slow_hook(other.bare, other_ctl)
    with pytest.raises(StoreRefused) as raised:
        cycle_open(other.origin, kind="product", title="the spent opening",
                   request="brief", id="mx-1")
    assert "the take budget of 30 s is spent" in str(raised.value), raised
    (other_ctl / "slow").unlink()
    assert _claims_on_bare(other.bare) == ["cycles/_standing/claims/open.json"]
    assert not (other.origin / ".factory" / "cycles" / "mx-1" /
                "cycle.json").exists(), "the opening wrote the record"

    pulling_open = run_sync(other.origin, "sync")
    assert pulling_open["ok"] is True, pulling_open
    assert pulling_open["state"] == "synced", pulling_open
    assert (other.origin / ".factory" / "cycles" / "_standing" / "claims" /
            "open.json").exists(), "the claim never arrived"
    assert _claims_on_bare(other.bare) == ["cycles/_standing/claims/open.json"]
    assert pulling_open.get("settled", []) == [], pulling_open

    removing_open = run_sync(other.origin, "sync")
    assert removing_open["ok"] is True, removing_open
    assert removing_open["state"] == "synced", removing_open
    assert not (other.origin / ".factory" / "cycles" / "_standing" / "claims" /
                "open.json").exists(), "the open claim stays in the mount"
    assert _claims_on_bare(other.bare) == [], "the removal never published"
