"""The round's own cells for the narrow cure of ORCH-2400 (the launch
file's (P3), each cell with its world in (N2) and the corner's rows in
``tests/unit/co_final_product_472_breaks.json``): with team use on, a
clone whose own story run on the subject was a real survey's run, ended
by the person's ``vsdd lock release --force`` or by a takeover of its
stale lock, is not treated as resuming the story after ANOTHER clone
delivered it — the survey takes the checked end, exit 1, the sentence,
an empty run id, no claim of the story on the bare, no lock entry and no
run record of the survey — while the clone that delivered the story
resumes as before (the holder's cells, red never) and with team use off
every answer is the base's. The delivery record is laid as the real path
writes it: behind the landed ``_deliver``, the product's own writer of
the merged record (:func:`vsdd.delivery.deliver._remember_merged`),
under the delivering clone's run. The third pass's admitted world
(K12) is played too: another clone's refused delivery is remembered
over the holder's merged record — one call of
:func:`vsdd.delivery.deliver._remembered` — and that record, whose
``state`` is not ``merged``, does not say who merged, so the holder's
survey answers as the base answers it. The worlds are the landed ones only:
the served pair (``tests/unit/test_team_claims_survey.py``'s helpers),
the caller marker (``tests/unit/_team_claims.py``) and the landed
builders of ``tests/unit/test_co_final_product_464_round.py``."""

from __future__ import annotations

import pytest

from tests.unit._team_claims import caller, take
from tests.unit.story_progress import CYCLE, STORY
from tests.unit.test_co_final_product_464_round import (
    _deliver,
    _holder_world,
    _release_by_hand,
    _stand_clock_back,
)
from tests.unit.test_team_claims_survey import (
    _claims_on_bare,
    _real_command,
    _run,
    _served,
)

# the sentence the checked end answers (the guard's own words)
_DELIVERED = f"story {STORY} is delivered: nothing is started for it"
# the refusal the team row answers once the claim names no holder
_NO_CLONE = f"story {STORY} is not held by this clone (no clone): vsdd status"
# the merged commit the landed builder writes (its only delivery field)
_MERGED_SHA = "a" * 40


@pytest.fixture(autouse=True)
def _fresh_take_budget(monkeypatch):
    """T-FRESH's budget is per process; every test is a new one (the
    landed pattern of tests/unit/test_team_claims_survey.py)."""
    from vsdd.state import claims

    monkeypatch.setattr(claims, "_budget_until", 0.0)


def _fresh() -> None:
    from vsdd.state import claims

    claims._budget_until = 0.0


def _survey(root, key):
    """One real story survey of the subject, the clone's own caller
    marker on it: the answer's exit, ok, run id, error and whole."""
    _fresh()
    code, data, err = _real_command(root, "survey", "story", "--subject",
                                    STORY, "--json",
                                    env={"VSDD_CALLER": key})
    return {"exit": code, "ok": data.get("ok"),
            "run_id": data.get("run_id"), "error": data.get("error", ""),
            "whole": data}


def _sync(root) -> None:
    from vsdd.state.sync import sync as run_sync

    _fresh()
    answer = run_sync(root, "sync")
    assert answer["ok"] is True, answer["error"]


def _deliver_naming_run(root, story: str, run: str) -> None:
    """The round's helper for the delivery record (P3 a): the landed
    ``_deliver``, then the product's own writer of the merged record
    under ``run`` — the record a real delivery path writes (``run``,
    ``state`` merged, ``at``, ``merged_sha``, ``pr``, ``head``,
    ``patch_id``, ``detail``, ``needs_person``) — and the writer's empty
    cause asserted. The plain ``_deliver`` is not enough: it leaves the
    admission's stamp standing (the surveying clone's own first run)."""
    from vsdd.delivery.deliver import _remember_merged

    _deliver(root, story)
    cause = _remember_merged(root, story, run, CYCLE, _MERGED_SHA, "", "")
    assert cause == "", cause


def _lay_run(root, run: str) -> None:
    """The same helper's writer alone, under the holder's own run: the
    holder's cells deliver by the landed ``_holder_world``, whose
    ``_deliver`` has already been made."""
    from vsdd.delivery.deliver import _remember_merged

    cause = _remember_merged(root, STORY, run, CYCLE, _MERGED_SHA, "", "")
    assert cause == "", cause


def _an_id_of(root) -> str:
    """A run id of this clone's as the product mints it
    (``state/runs.py::_new_id``: the id carries the first eight
    characters of the clone's id)."""
    from vsdd.state import claims
    from vsdd.state.runs import _new_id
    from vsdd.state.store import now

    return _new_id(now(), claims.clone_id(root))


def _refused(answer, bare: list) -> None:
    """The corner's answer, in one assertion the break reader meets
    first: on the base (and on the reading taken out) it fails showing
    exit 0 with the claim the surveyed clone published on the bare; with
    the cure it holds — the checked end the guard already gives, exit 1,
    ok false, the delivered sentence, an empty run id, and the unit at
    the delivered position."""
    assert (answer["exit"], answer["ok"], not answer["run_id"], bare) == (
        1, False, True, []), {"survey": answer, "claims_on_bare": bare}
    assert _DELIVERED in answer["error"], answer
    units = answer["whole"].get("units") or []
    assert units and units[0]["position"] == "delivered", answer


def _assert_nothing_started(ns, before: int) -> None:
    """Nothing is started for the delivered story: no claim of the story
    on the bare, no lock entry on this clone, and no story run of its own
    on the subject beyond those that stood before the survey, all of them
    ended."""
    from vsdd.state.locks import lock_entries
    from vsdd.state.runs import runs_list

    bare = [path for path in _claims_on_bare(ns) if STORY in path]
    assert bare == [], bare
    assert lock_entries(ns.clone) == [], lock_entries(ns.clone)
    runs = runs_list(ns.clone, workflow="story", subject=STORY)
    assert len(runs) == before, (before, runs)
    assert all(run.get("ended", "") != "" for run in runs), runs


def _b_first_run_ended(ns, key_b, how: str) -> None:
    """(K1)/(K2) B's road: its own first survey — a real survey's run,
    never the landed helper — in the takeover world the lock entry's
    stamps stood back 1,800 s and a second survey takes the first run
    over; then the person's ``vsdd lock release --force`` and B's whole
    sync. B's story run on the subject stands ended."""
    first = _survey(ns.clone, key_b)
    assert first["exit"] == 0 and first["ok"] is True, first
    assert first["run_id"], first
    if how == "takeover":
        _stand_clock_back(ns.clone, 1800)
        again = _survey(ns.clone, key_b)
        assert again["exit"] == 0 and again["ok"] is True, again
    _release_by_hand(ns.clone)
    _sync(ns.clone)


def _a_delivers_under_its_run(ns, rec) -> None:
    """(K1)/(K2) A's road: its own survey with its own marker, the
    delivery laid under A's own survey's run, A's sync, then A's release
    by hand and A's sync — A's claim gone."""
    key_a = caller(ns.origin, session="sess-472-a")
    a_survey = _survey(ns.origin, key_a)
    assert a_survey["exit"] == 0 and a_survey["ok"] is True, a_survey
    rec["a_run"] = a_survey["run_id"]
    _deliver_naming_run(ns.origin, STORY, rec["a_run"])
    _sync(ns.origin)
    _release_by_hand(ns.origin)
    _sync(ns.origin)


def _a_delivers_before_its_claim(ns, rec) -> None:
    """(K3)/(K4) A's road: A syncs, delivers and syncs before it holds a
    run — the record laid under a run id of A's clone as
    ``state/runs.py::_new_id`` mints it (the run record would lie on A's
    disk alone, and B reads the id alone) — then holds the claim by the
    landed helper ``_run`` and the real take (the first moment: A's
    claim standing and the story delivered on B), then releases it and
    syncs (the second moment)."""
    _sync(ns.origin)
    rec["a_run"] = _an_id_of(ns.origin)
    _deliver_naming_run(ns.origin, STORY, rec["a_run"])
    _sync(ns.origin)
    _run(ns.origin, "r-a", workflow="story", subject=STORY)
    _fresh()
    take(ns.origin, [(f"story.{STORY}", CYCLE)], run="r-a",
         workflow="story", subject=STORY)


def _assert_own_world(ns, rec) -> int:
    """The cell's own world, read by the product's readers: the delivery
    record's run is the one the cell laid (A's, its clone part A's), B's
    story run on the subject stands ended, the closure is not closed and
    the position is delivered. Answers the count of story runs B holds,
    that nothing-started is held against."""
    from vsdd.state import claims
    from vsdd.state.cycles import closure_read
    from vsdd.state.runs import runs_list
    from vsdd.state.story_unit import position

    _sync(ns.clone)
    closure = closure_read(ns.clone, CYCLE, "story", STORY) or {}
    delivery = closure.get("delivery") or {}
    assert delivery.get("run") == rec["a_run"], delivery
    assert str(delivery.get("run", "")).count("-") >= 4, delivery
    runs = runs_list(ns.clone, workflow="story", subject=STORY)
    assert runs and all(run.get("ended", "") != "" for run in runs), runs
    assert closure.get("state", "") != "closed", closure.get("state")
    assert position(ns.clone, CYCLE, STORY) == "delivered"
    assert str(claims.clone_id(ns.origin))[:8] in str(delivery["run"])
    return len(runs)


@pytest.mark.parametrize("how", ["release", "takeover"])
def test_cell_R_run_ended_then_another_delivers(tmp_path, how):
    """(K1) the release, (K2) the takeover: B's own story run on the
    subject, ended by the person's release — or by the takeover of its
    stale lock first — and the story delivered by ANOTHER clone whose
    claim is gone. The cure (ORCH-2400): B's survey is refused, the
    checked end, and starts nothing. Red first on the base, where the
    survey answers exit 0 with the claim published by clone-b on the
    bare (the recorded corner)."""
    ns = _served(tmp_path)
    rec = {}
    key_b = caller(ns.clone, session="sess-472-b")
    _b_first_run_ended(ns, key_b, how)
    _a_delivers_under_its_run(ns, rec)
    before = _assert_own_world(ns, rec)
    answer = _survey(ns.clone, key_b)
    bare = [path for path in _claims_on_bare(ns) if STORY in path]
    _refused(answer, bare)
    _assert_nothing_started(ns, before)


@pytest.mark.parametrize("how", ["release", "takeover"])
def test_cell_D_delivered_before_its_claim(tmp_path, how):
    """(K3) the release, (K4) the takeover, A delivering before it holds
    a run. THE FIRST MOMENT, A's claim standing: B's survey answers the
    delivered sentence, publishes no claim and leaves no run record of
    the survey — red first on the base, where the claim row refuses the
    admission behind a run record that the refusal ends. THE SECOND
    MOMENT, A's claim gone: the corner as the R cells hold it."""
    ns = _served(tmp_path)
    rec = {}
    key_b = caller(ns.clone, session="sess-472-b")
    _b_first_run_ended(ns, key_b, how)
    _a_delivers_before_its_claim(ns, rec)
    _sync(ns.clone)
    from vsdd.state.cycles import closure_read
    from vsdd.state.runs import runs_list

    delivery = (closure_read(ns.clone, CYCLE, "story", STORY) or {}).get(
        "delivery") or {}
    assert delivery.get("run") == rec["a_run"], delivery
    before_first = len(runs_list(ns.clone, workflow="story", subject=STORY))
    first = _survey(ns.clone, key_b)
    bare_first = [path for path in _claims_on_bare(ns) if STORY in path]
    assert (first["exit"], first["ok"], not first["run_id"]) == (
        1, False, True), {"survey": first, "claims_on_bare": bare_first}
    assert _DELIVERED in first["error"], first
    # no claim published by B: the story's claim still names A's clone
    from vsdd.state import claims

    claim = claims.read(ns.clone, CYCLE, f"story.{STORY}")
    assert claim is not None, claim
    assert claim["holder"]["clone"] != claims.clone_id(ns.clone), claim
    after_first = runs_list(ns.clone, workflow="story", subject=STORY)
    assert len(after_first) == before_first, (before_first, after_first)
    _release_by_hand(ns.origin)
    _sync(ns.origin)
    before = _assert_own_world(ns, rec)
    answer = _survey(ns.clone, key_b)
    bare = [path for path in _claims_on_bare(ns) if STORY in path]
    _refused(answer, bare)
    _assert_nothing_started(ns, before)


def _assert_holder_resumed(ns) -> None:
    """The holder's side, red never: the claim this clone's and on the
    bare, one lock entry."""
    from vsdd.state import claims
    from vsdd.state.locks import lock_entries

    claim = claims.read(ns.clone, CYCLE, f"story.{STORY}")
    assert claim is not None, claim
    assert claim["holder"]["clone"] == claims.clone_id(ns.clone), claim
    bare = [path for path in _claims_on_bare(ns) if STORY in path]
    assert bare, bare
    entries = lock_entries(ns.clone)
    assert len(entries) == 1, entries


def test_cell_H_live(tmp_path):
    """(K5) the holder's side, the lock live, the record laid under the
    holder's own run: the survey is not the cure's — the first run is
    entered again, exit 0."""
    ns, key, first_run = _holder_world(tmp_path)
    _lay_run(ns.clone, first_run)
    answer = _survey(ns.clone, key)
    assert answer["exit"] == 0 and answer["ok"] is True, answer
    assert answer["run_id"] == first_run, answer
    _assert_holder_resumed(ns)


def test_cell_H_stale(tmp_path):
    """(K6) the holder's side, the lock stale: a new run, the first
    taken over and ended, the claim this clone's and on the bare."""
    from vsdd.state.runs import run_read

    ns, key, first_run = _holder_world(tmp_path)
    _lay_run(ns.clone, first_run)
    _stand_clock_back(ns.clone, 1800)
    answer = _survey(ns.clone, key)
    assert answer["exit"] == 0 and answer["ok"] is True, answer
    assert answer["run_id"] != first_run, answer
    ended = run_read(ns.clone, first_run)
    assert ended is not None and ended["ended"] != "", (ended, first_run)
    _assert_holder_resumed(ns)


def test_cell_H_freed(tmp_path):
    """(K7) the holder's side, the lock freed by hand: a new run behind
    the release, the claim this clone's and on the bare."""
    ns, key, first_run = _holder_world(tmp_path)
    _lay_run(ns.clone, first_run)
    _release_by_hand(ns.clone)
    answer = _survey(ns.clone, key)
    assert answer["exit"] == 0 and answer["ok"] is True, answer
    assert answer["run_id"] != first_run, answer
    _assert_holder_resumed(ns)


def test_cell_H_later_run(tmp_path):
    """(K8) the freed-lock cell with one more release in front: the
    first run freed by hand before the story was delivered, the delivery
    made under the clone's LATER run, that run freed by hand too — the
    delivery's run is the holder's own still, and the survey answers a
    new run."""
    ns = _served(tmp_path)
    key = caller(ns.clone, session="sess-c464-holder")
    first = _survey(ns.clone, key)
    assert first["exit"] == 0 and first["run_id"], first
    _release_by_hand(ns.clone)
    second = _survey(ns.clone, key)
    assert second["exit"] == 0 and second["ok"] is True, second
    _deliver_naming_run(ns.clone, STORY, second["run_id"])
    _release_by_hand(ns.clone)
    answer = _survey(ns.clone, key)
    assert answer["exit"] == 0 and answer["ok"] is True, answer
    assert answer["run_id"] != second["run_id"], answer
    _assert_holder_resumed(ns)


def test_cell_H_freed_no_clone_part(tmp_path):
    """(K9), (P2)'s cell, red never: the freed-lock cell with the merged
    record laid under a run id that carries no clone part — a record
    that names no clone keeps today's road, and the survey answers exit
    0 with a new run."""
    ns, key, first_run = _holder_world(tmp_path)
    _lay_run(ns.clone, "r-W")
    _release_by_hand(ns.clone)
    answer = _survey(ns.clone, key)
    assert answer["exit"] == 0 and answer["ok"] is True, answer
    assert answer["run_id"] != first_run, answer
    _assert_holder_resumed(ns)


def test_cell_K12_record_does_not_say_who_merged(tmp_path):
    """(K12), the third pass's admitted world (ORCH-2400): the holder's
    lock freed by hand, its whole sync having carried the merged record
    to the bare, ANOTHER clone's refused delivery is remembered over that
    record — the team row's refusal as the product builds it, under a run
    id of that clone — and the other clone's sync carries the record
    back. The record's ``state`` is not ``merged``: it does not say who
    merged, and the holder resumes as on the base, a new run. Red first
    on the levelled mark, where the same survey answers the checked end.
    Such a record is what the product wrote before the cure of ORCH-2434:
    :func:`vsdd.delivery.deliver._remembered` wrote a later outcome's
    ``state``, ``detail``, ``needs_person``, ``run`` and ``at`` over a
    merged record and left what the merge wrote. The product's own writer
    no longer makes it once that cure stands, so the cell lays the record
    itself (the second levelling), through the store's own mutation of
    the closure record (:func:`vsdd.state.cycles.closure_update`) on the
    other clone's root, field for field as that writer left it:
    ``merged_sha``, ``pr``, ``head``, ``patch_id``, ``base`` and
    ``branch`` stand as the merge wrote them."""
    from vsdd.delivery.checks import claim_refusal
    from vsdd.state import claims
    from vsdd.state.cycles import closure_read, closure_update
    from vsdd.state.runs import runs_list
    from vsdd.state.store import now
    from vsdd.state.story_unit import position

    ns, key, first_run = _holder_world(tmp_path)
    _lay_run(ns.clone, first_run)
    _release_by_hand(ns.clone)
    _sync(ns.clone)
    _sync(ns.origin)
    x_run = _an_id_of(ns.origin)
    claim = claims.read(ns.origin, CYCLE, f"story.{STORY}") or {}
    refusal = claim_refusal(STORY, dict(claim.get("holder") or {}))
    assert refusal.get("state") == "refused", refusal

    def laid_over_the_merge(record: dict) -> None:
        delivery = record.setdefault("delivery", {})
        delivery["state"] = refusal["state"]
        delivery["detail"] = refusal["error"]
        delivery["needs_person"] = refusal["needs_person"]
        delivery["run"] = x_run
        delivery["at"] = now()

    closure_update(ns.origin, CYCLE, "story", STORY, laid_over_the_merge)
    _sync(ns.origin)
    _sync(ns.clone)
    closure = closure_read(ns.clone, CYCLE, "story", STORY) or {}
    delivery = closure.get("delivery") or {}
    assert delivery.get("run") == x_run, delivery
    laid = str(delivery.get("run", "")).split("-")
    assert laid[3] == str(claims.clone_id(ns.origin))[:8], delivery
    assert laid[3] != str(claims.clone_id(ns.clone))[:8], delivery
    assert delivery.get("state") == "refused", delivery
    assert delivery.get("detail") == _NO_CLONE, delivery
    assert delivery.get("merged_sha") == _MERGED_SHA, delivery
    assert position(ns.clone, CYCLE, STORY) == "delivered"
    assert closure.get("state", "") != "closed", closure.get("state")
    runs = runs_list(ns.clone, workflow="story", subject=STORY)
    assert runs and all(run.get("ended", "") != "" for run in runs), runs
    assert claims.state_of(ns.clone, CYCLE, STORY) != "here"
    answer = _survey(ns.clone, key)
    assert answer["exit"] == 0 and answer["ok"] is True, answer
    assert answer["run_id"] != first_run, answer
    _assert_holder_resumed(ns)


def test_cell_P2_own_clone_id_unreadable(tmp_path):
    """(P2)'s third clause, laid at the levelling (the confirmer's entry
    co-final-product-472-r2-C1-1, part 1): where this clone's own id
    cannot be read, the record does not say whose the delivery is and
    reading (c) holds as on the base. The cells above do not reach the
    clause (the confirmer's reach probe over the round's line logged no
    hit for it), so it is held by one direct call of the product's own
    helper on a folder that holds no clone record, under a delivery
    record whose run id carries a clone part: the helper answers that
    the delivery is not another clone's. The record holds ``merged``
    beside its run, as the merge's own write leaves it (the third pass's
    levelling, the confirmer's entry co-final-product-472-r3-C1-1): the
    pass's reading of a record whose ``state`` is not ``merged`` answers
    the same for a record with no state, and with ``merged`` laid the
    own-id guard is the one statement that answers for this record."""
    from vsdd.state import claims
    from vsdd.state.surveys.story import _another_clones_delivery

    assert claims.clone_id(tmp_path) == "", claims.clone_id(tmp_path)
    closure = {
        "delivery": {"run": "r-20261211-0800-0123abcd-xy", "state": "merged"}
    }
    answer = _another_clones_delivery(closure, tmp_path)
    assert answer is False, answer


def _off_survey(root):
    """A story survey without a caller marker of the pair's maker (the
    landed team-off cells' form): the answer whole."""
    from tests.unit.test_co_final_product_464_round import _caller_survey

    code, data, err = _caller_survey(root, "survey", "story", "--subject",
                                     STORY, "--json")
    return {"exit": code, "ok": data.get("ok"),
            "run_id": data.get("run_id"), "error": data.get("error", "")}


def test_cell_T_team_off_delivered_and_freed(tmp_path):
    """(K10) team use off, the delivered world and then the lock freed
    by hand: every survey answers exit 0 with a run of its own, as the
    base answers (the guard's first condition returns ahead of the
    cure)."""
    from tests.unit._repo import set_keys
    from tests.unit.story_ready import make_project

    root = make_project(tmp_path)
    set_keys(root, "team", enabled=False)
    first = _off_survey(root)
    assert first["exit"] == 0 and first["ok"] is True, first
    _deliver(root, STORY)
    second = _off_survey(root)
    assert second["exit"] == 0 and second["ok"] is True, second
    assert second["run_id"], second
    _release_by_hand(root)
    third = _off_survey(root)
    assert third["exit"] == 0 and third["ok"] is True, third
    assert third["run_id"], third


def test_cell_T_team_off_no_run_of_its_own(tmp_path):
    """(K11) team use off, the delivered story without a run of its own:
    the survey answers exit 0 with a run of its own, as the base
    answers."""
    from tests.unit._repo import set_keys
    from tests.unit.story_ready import make_project

    root = make_project(tmp_path)
    set_keys(root, "team", enabled=False)
    _deliver(root, STORY)
    answer = _off_survey(root)
    assert answer["exit"] == 0 and answer["ok"] is True, answer
    assert answer["run_id"], answer
