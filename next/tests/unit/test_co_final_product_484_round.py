"""The round co-final-product-484: a delivered story's record stays
delivered (ORCH-2434, shape A).

Once the story's delivery record holds ``merged_sha``, a later outcome is
told to whoever asked and is not written into the record: one call of the
product's own ``deliver._remembered`` with a refusal under another run
leaves the delivery mapping key for key as the merge wrote it, its file
byte for byte the file before the call, and the readers read the merge
(the release change log, the verify survey's fix-story reading, the stuck
packet, the holder's second deliver). The condition is ``merged_sha``
alone: neither the run that asks (K1h, the holder's own run) nor the
record's state (K1o, a record an older tree overwrote) opens the record
again. A record without ``merged_sha`` is written field for field as
before (K2), and the cleanup's road on a resumption answers merged with
its note (K3). The worlds are the landed builders' alone:
``delivery_fixtures`` with its kinds and ``work``; K1o brings its merged
record to the older form through the store's own mutation of the closure
record, never by a file typed by hand.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from tests.unit import delivery_fixtures as fx
from vsdd.delivery import checks, deliver

STORY = fx.STORY


def _holder() -> dict:
    """Another clone's claim holder, as the team row's refusal names it."""
    return {"name": "Other", "email": "o@example.com", "label": "clone-x"}


def _other_run() -> str:
    from vsdd.state import runs
    from vsdd.state.store import now

    other = runs._new_id(now(), "c10nexxx")
    assert other != ""
    return other


def _reads(root, cycle) -> dict:
    """The record and its four readers, with the closure file's digest."""
    from vsdd.gates import release_files
    from vsdd.state import cycles, packets
    from vsdd.state.surveys import verify

    closure = fx.closure_of(root, STORY)
    path = cycles.closure_path(root, cycle, "story", STORY)
    return {
        "delivery": dict(closure.get("delivery") or {}),
        "file": hashlib.sha256(Path(path).read_bytes()).hexdigest(),
        "change_log": release_files.stories(root, cycle),
        "fix_story_files": sorted(verify._fix_story_files(root, cycle)),
        "stuck": packets._stuck_extra(root, STORY),
    }


def _merged_world(tmp_path, kind: str):
    """A delivered story: a real local merge, its record holding
    ``merged_sha``, ``state`` merged and the holder's run."""
    ns = fx.deliverable(tmp_path, kind=kind)
    first = fx.work(ns.root, run=ns.run)
    assert first["state"] == "merged", first
    before = _reads(ns.root, ns.cycle)
    assert before["delivery"].get("merged_sha") == first["merged_sha"], before
    assert before["delivery"].get("state") == "merged", before
    assert before["delivery"].get("run") == ns.run, before
    return ns, first, before


def test_k1_a_later_outcome_is_not_written_over_a_merged_record(tmp_path):
    """ORCH-2434 (shape A): one ``_remembered`` call with the team row's
    claim refusal, under another run, over a real merge of a fix story
    answers its refusal and stores nothing."""
    ns, first, before = _merged_world(tmp_path, kind="fix")
    other = _other_run()
    refusal = checks.claim_refusal(STORY, _holder())
    # the call returns the mapping it was given: the answer is held against
    # a copy taken before the call
    given = dict(refusal)
    answer = deliver._remembered(ns.root, STORY, other, refusal)
    # the caller is told its own refusal, hand_items among them
    assert answer == dict(given, hand_items=[]), answer
    behind = _reads(ns.root, ns.cycle)
    # the record stands key for key and its file byte for byte
    assert behind["delivery"] == before["delivery"], (before["delivery"],
                                                      behind["delivery"])
    assert behind["file"] == before["file"], (before["file"], behind["file"])
    # the four readers read the merge
    assert behind["change_log"] == ["- Sample story (S-9.01)"], behind["change_log"]
    assert behind["fix_story_files"] == ["src/extra.py", "src/module.py"], \
        behind["fix_story_files"]
    assert "Last delivery state: merged." in behind["stuck"], behind["stuck"]
    assert not any(line.startswith("Delivery said:") for line in behind["stuck"]), \
        behind["stuck"]
    # the holder's second deliver answers merged and leaves the record merged
    second = fx.work(ns.root, run=ns.run)
    assert second["ok"] is True, second
    assert second["state"] == "merged", second
    assert second["merged_sha"] == first["merged_sha"], second
    behind_second = _reads(ns.root, ns.cycle)
    assert behind_second["delivery"].get("state") == "merged", behind_second
    assert behind_second["delivery"].get("run") == ns.run, behind_second
    assert behind_second["delivery"].get("merged_sha") == first["merged_sha"], \
        behind_second


def test_k1m_a_marked_refusal_is_not_written_over_a_merged_record(tmp_path):
    """ORCH-2434 (shape A): row 6's refusal with its ``nothing_changed``
    marker, remembered under another run over a merged feature story,
    moves no key of the record and leaves no marker in it."""
    ns, _first, before = _merged_world(tmp_path, kind="feature")
    other = _other_run()
    # the refusal of row 6 as delivery/deliver.py's row 6 builds it, its
    # marker set to the story's head (the branch holds no commit above
    # its base)
    refusal = checks.dirty_refusal(".worktrees/" + STORY, ["note.txt"])
    refusal["nothing_changed"] = ns.head
    # a copy taken before the call, the marker in it
    given = dict(refusal)
    answer = deliver._remembered(ns.root, STORY, other, refusal)
    assert answer == dict(given, hand_items=[]), answer
    behind = _reads(ns.root, ns.cycle)
    assert behind["delivery"] == before["delivery"], (before["delivery"],
                                                      behind["delivery"])
    assert "nothing_changed" not in behind["delivery"], behind["delivery"]
    assert behind["file"] == before["file"], (before["file"], behind["file"])


def test_k1h_the_holders_own_later_outcome_is_not_written_either(tmp_path):
    """ORCH-2434 (shape A), the condition is ``merged_sha`` alone and not
    the run that asks: K1's world, and the one ``_remembered`` call with
    the claim refusal under the holder's own run leaves the delivery
    mapping key for key and the closure's file byte for byte."""
    ns, _first, before = _merged_world(tmp_path, kind="fix")
    refusal = checks.claim_refusal(STORY, _holder())
    deliver._remembered(ns.root, STORY, ns.run, refusal)
    behind = _reads(ns.root, ns.cycle)
    assert behind["delivery"] == before["delivery"], (before["delivery"],
                                                      behind["delivery"])
    assert behind["file"] == before["file"], (before["file"], behind["file"])


def test_k1o_a_record_an_older_tree_overwrote_is_not_written_again(tmp_path):
    """ORCH-2434 (shape A), the condition is ``merged_sha`` alone and not
    the record's state: a record that an older tree overwrote reads
    ``refused`` beside ``merged_sha``. The product's own writer makes no
    such record any more, so the cell brings a real merge's record to that
    form through the store's own mutation of the closure record
    (``cycles.closure_update``), field for field as that writer left it
    (``state``, ``detail``, ``needs_person``, ``run`` and ``at``; what the
    merge wrote stands). One ``_remembered`` call with a later refusal
    then writes nothing: the delivery mapping stands key for key."""
    from vsdd.state import cycles
    from vsdd.state.store import now

    ns, first, _merged = _merged_world(tmp_path, kind="fix")
    other = _other_run()
    older = checks.claim_refusal(STORY, _holder())

    def older_form(record: dict) -> None:
        delivery = record.setdefault("delivery", {})
        delivery["state"] = older["state"]
        delivery["detail"] = older["error"]
        delivery["needs_person"] = older["needs_person"]
        delivery["run"] = other
        delivery["at"] = now()

    cycles.closure_update(ns.root, ns.cycle, "story", STORY, older_form)
    before = _reads(ns.root, ns.cycle)
    # the cell's own world: refused beside merged_sha, under the other run
    assert before["delivery"].get("merged_sha") == first["merged_sha"], before
    assert before["delivery"].get("state") == "refused", before
    assert before["delivery"].get("detail") == older["error"], before
    assert before["delivery"].get("run") == other, before
    # a later refusal: row 6's sentence, under the holder's own run
    refusal = checks.dirty_refusal(".worktrees/" + STORY, ["note.txt"])
    deliver._remembered(ns.root, STORY, ns.run, refusal)
    behind = _reads(ns.root, ns.cycle)
    assert behind["delivery"] == before["delivery"], (before["delivery"],
                                                      behind["delivery"])


def test_k2_a_refusal_over_a_record_without_merged_sha_is_recorded(tmp_path):
    """The base's road stands: the dirty worktree's refusal over a record
    that holds no ``merged_sha`` is recorded field for field."""
    ns = fx.deliverable(tmp_path)
    before = _reads(ns.root, ns.cycle)
    assert not before["delivery"].get("merged_sha"), before
    (Path(ns.tree) / "note.txt").write_text("a note\n", encoding="utf-8")
    answer = fx.work(ns.root, run=ns.run)
    sentence = ("uncommitted changes in .worktrees/" + STORY
                + ": commit them, then run the gates again: note.txt")
    assert answer["ok"] is False, answer
    assert answer["state"] == "refused", answer
    assert answer["error"] == sentence, answer
    behind = _reads(ns.root, ns.cycle)
    delivery = behind["delivery"]
    # read with ``get``: a record that holds no state fails this assertion
    assert delivery.get("state") == "refused", delivery
    assert delivery["run"] == ns.run, delivery
    assert delivery["detail"] == sentence, delivery
    assert delivery["needs_person"] == "", delivery
    assert delivery["base"] == before["delivery"].get("base"), delivery
    assert delivery["branch"] == before["delivery"].get("branch"), delivery
    assert not delivery.get("merged_sha"), delivery


def test_k3_the_cleanups_road_on_a_resumption(tmp_path, monkeypatch):
    """The base's road stands: a removal that fails on a resumption is
    caught, the answer is merged with the note, and the record stays
    merged with the note in its detail."""
    ns, first, _before = _merged_world(tmp_path, kind="feature")
    from vsdd.state import worktrees

    def refuses_removal(root, story, **kwargs):
        raise worktrees.WorktreeError("git", "remove refused by the test")

    monkeypatch.setattr(worktrees, "remove_story", refuses_removal)
    answer = fx.work(ns.root, run=ns.run)
    assert answer["ok"] is True, answer
    assert answer["state"] == "merged", answer
    assert answer["merged_sha"] == first["merged_sha"], answer
    assert "the worktree could not be removed" in answer["detail"], answer
    behind = _reads(ns.root, ns.cycle)
    delivery = behind["delivery"]
    assert delivery["state"] == "merged", delivery
    assert delivery["merged_sha"] == first["merged_sha"], delivery
    assert "the worktree could not be removed" in (delivery.get("detail") or ""), \
        delivery
