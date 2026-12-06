"""The round co-final-product-61: widen-team-handoff-r4-C1-1 through the
real command on a real pair of clones (the director's answer to USER row
95, terms (1) to (4)). While clone A's live spec run holds the standing
cycle's claim, ``vsdd decide spec approve`` on clone B settles the standing
spec decision and publishes it — "A decision's settlement is covered by no
claim: any person on any clone may settle any open decision" — and a sync
after both clones settled one decision stands by the first push (the
landed store-level pin is test_team_records_publish.py::test_two, whose
shape the two after-sync tests play with the claim held; the decide
command itself syncs before it reads, so a second settler that follows an
already-published settlement is told ``not_open`` by the decision store,
not by the claim guard).
"""

from __future__ import annotations

import pytest

from tests.unit._team_claims import person, take
from tests.unit.test_team_records_publish import _open_spec, _team_pair
from vsdd.state import claims, status_records
from vsdd.state.clone import clone_read
from vsdd.state.decisions import decision_open, decision_read, \
    settle_decision, unpublished_ids
from vsdd.state.digests import spec_digest
from vsdd.state.runs import run_open
from vsdd.state.store import StoreRefused
from vsdd.state.sync import sync as run_sync


def _a_holds_the_cycle_claim(ns) -> None:
    """Clone A opens the spec decision, opens a live spec run, takes the
    standing cycle's claim and syncs; clone B syncs it in. The precondition
    the command test measures under (widen-team-handoff-r4-C2-2): B's mount
    holds A's claim at the moment B decides — with the take removed the
    precondition read answers None and the test fails here."""
    _open_spec(ns.origin)
    # A's live spec run: its run record keeps the cycle claim on A's own
    # full syncs (a claim whose run is not live is released by T-RELEASE).
    run = run_open(ns.origin, workflow="spec", cycle=claims.STANDING,
                   session="s1")
    take(ns.origin, [("cycle", claims.STANDING)], run=run["id"],
         workflow="spec")
    assert run_sync(ns.origin, "sync", budget=None)["ok"]
    assert run_sync(ns.clone, "sync", budget=None)["ok"]
    held = claims.read(ns.clone, claims.STANDING, "cycle")
    assert held is not None and not held.get("unreadable"), held
    assert held["holder"]["clone"] == claims.clone_id(ns.origin)
    assert held["holder"]["clone"] != claims.clone_id(ns.clone)


def test_vsdd_decide_spec_approve_under_a_foreign_cycle_claim(tmp_path):
    """Term (3) of the director's answer, through the real command: while
    A's live spec run holds the standing cycle's claim, ``vsdd decide spec
    approve`` on clone B exits 0 and is published — the standing decision
    record is B's to settle, and A reads it approved after a sync."""
    ns = _team_pair(tmp_path)
    _a_holds_the_cycle_claim(ns)
    code, out = person(ns.clone, "decide", "spec", "approve")
    assert code == 0, out
    assert not unpublished_ids(ns.clone)
    assert run_sync(ns.origin, "sync", budget=None)["ok"]
    assert decision_read(ns.origin, "spec")["status"] == "approved"


def _b_settles_unsynced(ns, choice: str) -> None:
    """Clone B settles the standing decision before any sync brings it
    A's published settlement (test_two's order): the guarded write of the
    standing record on a mount that holds another clone's claim."""
    settle_decision(ns.clone, "spec", choice, {}, "later", "b-session")
    assert sorted(unpublished_ids(ns.clone)) == [f"spec@{claims.STANDING}"]


def test_the_same_choice_on_both_clones_stands_after_a_sync(tmp_path):
    """Term (3), the after-sync reading with one decision settled on both
    clones, the same choice (approve) on each, neither willing to wait: A
    settles and publishes, B settles the same choice unsynced, and the
    sync's combine keeps the record that stands — B's own version is set
    aside as a settlement made first, the id is swept, and both clones
    read approved."""
    ns = _team_pair(tmp_path)
    _a_holds_the_cycle_claim(ns)
    code, out = person(ns.origin, "decide", "spec", "approve")
    assert code == 0, out
    _b_settles_unsynced(ns, "approve")
    answer = run_sync(ns.clone, "sync", budget=None)
    assert answer["ok"], answer
    assert not unpublished_ids(ns.clone)
    assert decision_read(ns.clone, "spec")["status"] == "approved"
    rel = f"cycles/{claims.STANDING}/decisions/spec.json"
    kept = [one for one in clone_read(ns.clone).get("aside", [])
            if one.get("path") == rel]
    assert kept, "B's own settlement is not set aside"
    assert all(one.get("reason") == "decision_settled_first" for one in kept)
    assert run_sync(ns.origin, "sync", budget=None)["ok"]
    assert decision_read(ns.origin, "spec")["status"] == "approved"


def test_two_choices_stand_by_the_first_push_after_a_sync(tmp_path):
    """Term (3), the after-sync reading with two different choices: A
    approves and B revises before any sync between them — the first push
    stands (approved on both clones after the syncs), B's revise is set
    aside with its reason and the records status section tells both
    choices and who settled first, as test_two pins at store level."""
    ns = _team_pair(tmp_path)
    _a_holds_the_cycle_claim(ns)
    code, out = person(ns.origin, "decide", "spec", "approve")
    assert code == 0, out
    _b_settles_unsynced(ns, "revise")
    answer = run_sync(ns.clone, "sync", budget=None)
    assert answer["ok"], answer
    assert not unpublished_ids(ns.clone)
    assert decision_read(ns.clone, "spec")["choice"] == "approve"
    assert decision_read(ns.clone, "spec")["status"] == "approved"
    rel = f"cycles/{claims.STANDING}/decisions/spec.json"
    kept = [one for one in clone_read(ns.clone).get("aside", [])
            if one.get("path") == rel]
    assert kept, "B's revise is not set aside"
    assert all(one.get("reason") == "decision_settled_first" for one in kept)
    problems = status_records.problems(ns.clone, {})
    first = next(one for one in problems
                 if one["code"] == "decision_settled_first")
    assert "approve" in first["text"] and "revise" in first["text"], first
    assert run_sync(ns.origin, "sync", budget=None)["ok"]
    standing = decision_read(ns.origin, "spec")
    assert standing["status"] == "approved"
    assert standing["choice"] == "approve"


def test_a_settled_decision_is_not_opened_again_by_a_clone_without_the_claim(
        tmp_path):
    """ORCH-923, through the store's own door on a real pair of clones: a
    person approves the standing spec decision on the holder's clone and it
    is published; the other clone syncs it in and then calls decision_open
    for it — the packet write is refused ``claim_not_held`` (a settlement
    writes the record; the packet is the holder's), the decision still
    reads approved on both clones after their syncs, and the other clone's
    settle_decision of a standing decision that is still open is written:
    a plan record is a covers_new match of the cycle scope
    ('cycle', '_standing', 'new') — the cell the pass-over moves (a brief
    record would lie outside every claim scope: the cycle scope's not_new
    takes decisions/brief* out)."""
    ns = _team_pair(tmp_path)
    _a_holds_the_cycle_claim(ns)
    code, out = person(ns.origin, "decide", "spec", "approve")
    assert code == 0, out
    # A second standing decision, opened on the holder and left open: its
    # record and packet stand on the other clone after the sync. The kind
    # is plan: the plan record lies under the cycle scope's covers_new, the
    # cell the pass-over moves, where a brief record would lie outside
    # every claim scope (the cycle scope's not_new takes decisions/brief*
    # out).
    decision_open(ns.origin, cycle=claims.STANDING, kind="plan",
                  packet="# Plan\n")
    plan_record = f"cycles/{claims.STANDING}/decisions/plan.json"
    assert ("cycle", claims.STANDING, "new") in claims.covering(plan_record)
    assert run_sync(ns.origin, "sync", budget=None)["ok"]
    assert run_sync(ns.clone, "sync", budget=None)["ok"]
    assert decision_read(ns.clone, "spec")["status"] == "approved"
    # The store's own door: decision_open of the settled decision on the
    # clone that holds no claim is refused at the packet.
    digest, files = spec_digest(ns.clone)
    with pytest.raises(StoreRefused) as exc:
        decision_open(ns.clone, cycle=claims.STANDING, kind="spec",
                      packet="# Spec, opened again by B\n",
                      digest=digest, files=files)
    assert exc.value.code == "claim_not_held"
    assert "belongs to cycle" in str(exc.value)
    # The holder's settlement stands, on both clones, after the syncs.
    assert run_sync(ns.clone, "sync", budget=None)["ok"]
    assert run_sync(ns.origin, "sync", budget=None)["ok"]
    assert decision_read(ns.origin, "spec")["status"] == "approved"
    assert decision_read(ns.clone, "spec")["status"] == "approved"
    # The record alone is the other clone's to settle: a standing decision
    # that is still open is settled here, and the settlement stands after
    # the syncs.
    answer = settle_decision(ns.clone, "plan", "approve", {}, "later",
                             "b-session")
    assert answer["status"] == "approved"
    assert run_sync(ns.clone, "sync", budget=None)["ok"]
    assert run_sync(ns.origin, "sync", budget=None)["ok"]
    assert decision_read(ns.origin, "plan")["status"] == "approved"
