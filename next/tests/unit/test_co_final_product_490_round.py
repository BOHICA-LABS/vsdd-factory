"""The round co-final-product-490, second pass: ORCH-2436's cure, red first
on the round's base e7720778894fd7e1c0c44306e19a12803a2adca0 (the measure
alone), through the product's real commands typed as a person.

ORCH-2436 (minor): for a loss of a claim whose cycle is already closed on
this clone's mount, ``vsdd status``'s ``claim_lost`` line named one of the
two standing fixes — the workflow's start where no clone holds the claim,
the take-over where one does — and neither does anything for a closed
cycle: the take answers ``no claim stands``, and no workflow takes a scope
of a closed cycle. What works is the close of that cycle typed again in
the person's own terminal (measured on the base, the kept e3 world,
2026-12-11: it answers ``finished``, forgets the loss and commits the
record the lost-claim selection held back, and the next ``vsdd sync``
publishes it). The cure reads the cycle record's ``closed`` field once a
distinct cycle in one call of
``vsdd/state/status_claims.py::problems``, every fault of the read
answering as not known closed; the line's first sentence and the two
standing texts stand word for word, and with team use off nothing moves.

The cells below are (T1) to (T6) of the round's ruling, each on the landed
builders alone: ``tests.team.harness.make_team`` with the 451 round's
``_corner_project``, the helpers ``_remember_loss`` and ``_entries_of``,
``tests.team.walk``'s ``synced`` and ``tracked``, the product's own close
in this process, and every command typed through the real launcher as a
person types it (``who="person"``). The figures on the mark
e7720778...+cure, read 2026-12-11: the kept cells of the base and of the
mark equal in every levelled field but the fix of a closed cycle's loss.
"""

from __future__ import annotations

import re
from pathlib import Path

from tests.team import walk as W
from tests.team.harness import make_team
from tests.unit.test_co_final_product_451_round import (
    _corner_project,
    _entries_of,
    _remember_loss,
)

__all__: list[str] = []

#: The two standing texts, word for word as the product prints them today
#: (state/status_claims.py), pinned by (T3), (T4) and (T5).
FREE_FIX = "start the workflow that takes the scope; vsdd status"
HELD_FIX = "vsdd status --json lists the holders; vsdd claim take takes one over"

#: The new text for a cycle closed on the mount, word for word, with the
#: cycle's id in the place of ``<id>``: the command as one span a person
#: can paste, ``in your own terminal`` in the same string.
CLOSED_FIX = ("in your own terminal: vsdd cycle close --cycle {cycle} "
              "(the cycle is closed: the close typed again forgets the loss "
              "and commits what it held back; the next vsdd sync publishes it)")

#: The command span a person cuts from the fix as printed.
NAMED = re.compile(r"vsdd cycle close --cycle [A-Za-z0-9][A-Za-z0-9._-]*")


def _status(clone):
    seen = clone.vsdd("status", "--json", who="person", timeout=300)
    data = seen.data if isinstance(seen.data, dict) else {}
    return seen, data


def _lost(data) -> list[dict]:
    return [p for p in data.get("problems", []) if p.get("code") == "claim_lost"]


def _hold_entry(root, scope: str, cycle: str, holder: str) -> None:
    """A lost entry with the holder named, in the landed form of
    ``tests/unit/test_team_claims_report.py::test_lost_entries_become_problems``."""
    from vsdd.state.claims_sync import write_flush_row

    write_flush_row(root, lambda record: record["lost"].append(
        {"scope": scope, "cycle": cycle, "commit": "0" * 40,
         "by": "Bob", "holder": holder, "at": ""}))


def _close_in_process(root) -> None:
    from vsdd.state.cycles import cycle_close

    closed = cycle_close(root, "product-0", version="1.2.0")
    assert closed.get("state") == "closed", closed


def _riders_world(made):
    """(K1), the finding's world: clone b closes product-0 in process —
    typed as a person with ``--version`` the close answers exit 1, ``no
    approved release decision for product-0`` — and syncs; clone a syncs
    it in; a loss with no holder is remembered on a."""
    a, b = made.a, made.b
    typed = b.vsdd("cycle", "close", "--cycle", "product-0", "--version",
                   "1.2.0", "--json", who="person", timeout=300)
    assert typed.code == 1, (typed.code, typed.out, typed.err)
    assert "no approved release decision for product-0" in f"{typed.out}{typed.err}"
    _close_in_process(b.root)
    W.synced(b)
    W.synced(a)
    return _remember_loss(a.root, "story.S-1", "product-0", "S-1")


def _type_the_named_line(a, fix: str, unit: str, made) -> None:
    """The named line, cut from the fix as printed, typed as a person:
    the loss is forgotten and the record published by the next sync."""
    found = NAMED.search(fix)
    assert found, fix
    typed = a.vsdd(*found.group(0).split()[1:], who="person", timeout=300)
    assert typed.code == 0, (typed.code, typed.out, typed.err)
    assert "finished" in typed.out, typed.out
    assert _entries_of(a.root, "product-0") == []
    seen, data = _status(a)
    assert seen.code == 0, (seen.code, seen.err)
    assert _lost(data) == [], data.get("problems")
    synced = W.synced(a)
    assert synced.get("pushed") == 1, synced
    assert W.tracked(made.bare, unit) is not None
    seen, data = _status(a)
    assert data.get("problems", []) == [], data.get("problems")


def test_the_close_typed_again_is_named_for_a_closed_cycle(tmp_path):
    """(T1) The finding's world (the kept e3): the claim_lost line keeps
    its first sentence word for word, and its fix names the close typed
    again — with the cycle's id and ``in your own terminal`` — naming
    neither ``claim take`` nor ``start the workflow``. Red on the base by
    its assertion on the fix: the base names the workflow's start."""
    made = make_team(Path(tmp_path) / "team", project=_corner_project,
                     team=True)
    try:
        a = made.a
        unit = _riders_world(made)
        seen, data = _status(a)
        assert seen.code == 0, (seen.code, seen.err)
        lost = _lost(data)
        assert len(lost) == 1, data.get("problems")
        assert lost[0]["text"] == (
            "the claim for story.S-1 of product-0 is held by another "
            "clone (no clone)")
        fix = lost[0]["fix"]
        assert fix == CLOSED_FIX.format(cycle="product-0"), fix
        assert "in your own terminal" in fix
        assert "claim take" not in fix
        assert "start the workflow" not in fix
        _type_the_named_line(a, fix, unit, made)
    finally:
        made.close()


def test_the_close_is_named_whatever_the_holder(tmp_path):
    """(T2) A closed cycle and a named holder (the ruled world (K7): this
    clone's own close, the landed entry form of
    test_lost_entries_become_problems): the fix names the close with the
    cycle's id, and behind the named line typed as a person no entry is
    left. Red on the base: the base names the take-over."""
    made = make_team(Path(tmp_path) / "team", project=_corner_project,
                     team=True)
    try:
        a = made.a
        _close_in_process(a.root)
        _hold_entry(a.root, "story.S-9.01", "product-0", "ffffffffffffffff")
        seen, data = _status(a)
        assert seen.code == 0, (seen.code, seen.err)
        lost = _lost(data)
        assert len(lost) == 1, data.get("problems")
        assert lost[0]["text"] == (
            "the claim for story.S-9.01 of product-0 is held by another "
            "clone (ffffffffffffffff)")
        fix = lost[0]["fix"]
        assert fix == CLOSED_FIX.format(cycle="product-0"), fix
        found = NAMED.search(fix)
        assert found, fix
        typed = a.vsdd(*found.group(0).split()[1:], who="person", timeout=300)
        assert typed.code == 0, (typed.code, typed.out, typed.err)
        assert "finished" in typed.out, typed.out
        assert _entries_of(a.root, "product-0") == []
    finally:
        made.close()


def test_an_open_cycle_keeps_the_two_standing_fixes(tmp_path):
    """(T3) An open cycle (the kept K3): with no holder the fix is the
    free text word for word, with a named holder the held text word for
    word."""
    made = make_team(Path(tmp_path) / "free", project=_corner_project,
                     team=True)
    try:
        a = made.a
        _remember_loss(a.root, "story.S-1", "product-0", "S-1")
        seen, data = _status(a)
        lost = _lost(data)
        assert len(lost) == 1, data.get("problems")
        assert lost[0]["fix"] == FREE_FIX, lost[0]
    finally:
        made.close()
    made = make_team(Path(tmp_path) / "held", project=_corner_project,
                     team=True)
    try:
        a = made.a
        _hold_entry(a.root, "story.S-9.01", "product-0", "ffffffffffffffff")
        seen, data = _status(a)
        lost = _lost(data)
        assert len(lost) == 1, data.get("problems")
        assert lost[0]["fix"] == HELD_FIX, lost[0]
    finally:
        made.close()


def test_a_cycle_the_mount_does_not_hold_keeps_the_free_fix(tmp_path):
    """(T4) The loss names product-1, of which the mount holds no record
    (the kept K4), once with product-0 open and once with product-0
    closed: today's arm word for word both times."""
    made = make_team(Path(tmp_path) / "open", project=_corner_project,
                     team=True)
    try:
        a = made.a
        _remember_loss(a.root, "story.S-1", "product-1", "S-1")
        seen, data = _status(a)
        lost = _lost(data)
        assert len(lost) == 1, data.get("problems")
        assert lost[0]["fix"] == FREE_FIX, lost[0]
    finally:
        made.close()
    made = make_team(Path(tmp_path) / "closed", project=_corner_project,
                     team=True)
    try:
        a = made.a
        _close_in_process(a.root)
        _remember_loss(a.root, "story.S-1", "product-1", "S-1")
        seen, data = _status(a)
        lost = _lost(data)
        assert len(lost) == 1, data.get("problems")
        assert lost[0]["fix"] == FREE_FIX, lost[0]
    finally:
        made.close()


def test_a_record_that_does_not_read_keeps_todays_arm(tmp_path):
    """(T5) A cycle record that does not read (the kept K5, the landed
    damage form of tests/unit/test_status_checks.py): the status answers
    exit 0, its claim_lost line stands with today's arm word for word, and
    no section_failed names the claims."""
    made = make_team(Path(tmp_path) / "team", project=_corner_project,
                     team=True)
    try:
        a = made.a
        _close_in_process(a.root)
        _remember_loss(a.root, "story.S-1", "product-0", "S-1")
        seen, data = _status(a)
        assert _lost(data), data.get("problems")
        (Path(a.root) / ".factory" / "cycles" / "product-0" / "cycle.json"
         ).write_text("{ nope", encoding="utf-8")
        seen, data = _status(a)
        assert seen.code == 0, (seen.code, seen.err)
        lost = _lost(data)
        assert len(lost) == 1, data.get("problems")
        assert lost[0]["fix"] == FREE_FIX, lost[0]
        failed = [p for p in data.get("problems", [])
                  if p.get("code") == "section_failed"
                  and str(p.get("text", "")).startswith("the claims section")]
        assert failed == [], data.get("problems")
    finally:
        made.close()


def test_nothing_moves_with_team_use_off(tmp_path):
    """(T6) Team use off (the kept K6): the status names no claim_lost;
    ``problems`` answers [] and ``collect`` {}."""
    made = make_team(Path(tmp_path) / "team", project=_corner_project,
                     team=False)
    try:
        from vsdd.state import status_claims

        a = made.a
        _close_in_process(a.root)
        _remember_loss(a.root, "story.S-1", "product-0", "S-1")
        seen, data = _status(a)
        assert seen.code == 0, (seen.code, seen.err)
        assert _lost(data) == [], data.get("problems")
        assert status_claims.problems(a.root, {}) == []
        assert status_claims.collect(a.root, {}) == {}
    finally:
        made.close()


# ---------------------------------------------------------------------------
# The levelling mark behind the pass (co-final-product-490-r2-C1-1): three
# conditions of ``_known_closed`` that a break left green — the once-a-cycle
# memo, the guard of a cycle that is no string, the catch of every fault of
# the read — one cell each, on the landed builders and the landed entry
# form alone; each has its row or rows in the round's table.
# ---------------------------------------------------------------------------


def _claims_failed(data) -> list[dict]:
    return [p for p in data.get("problems", [])
            if p.get("code") == "section_failed"
            and str(p.get("text", "")).startswith("the claims section")]


def test_two_losses_of_a_closed_cycle_read_its_record_once(tmp_path, monkeypatch):
    """(C1-1, the memo) This clone's own close (the kept K2) and its loss
    with no holder, and beside it the entry of the ruled world (K7), a
    named holder of another story of the same cycle: both entries read the
    close typed again word for word — whatever the holder — and the
    cycle's record is read once in the one call of ``problems``. The read
    is counted in this process by a wrapper over ``cycles.cycle_read``,
    laid with the test's own patching fixture and taken away behind the
    call (as test_co_final_product_451_round.py counts a call of
    ``forget_lost``). With the memo's answer inverted the second entry
    reads the held text; with the memo's test turned off the record is
    read once an entry: red here by an assertion either way."""
    from vsdd.state import cycles, status_claims

    made = make_team(Path(tmp_path) / "team", project=_corner_project,
                     team=True)
    try:
        a = made.a
        _close_in_process(a.root)
        _remember_loss(a.root, "story.S-1", "product-0", "S-1")
        _hold_entry(a.root, "story.S-9.01", "product-0", "ffffffffffffffff")
        reads: list[str] = []
        real = cycles.cycle_read
        with monkeypatch.context() as patch:
            patch.setattr(cycles, "cycle_read",
                          lambda *args, **kwargs: (reads.append(str(args[1])),
                                                   real(*args, **kwargs))[1])
            answer = status_claims.problems(a.root, {})
        lost = _lost({"problems": answer})
        assert len(lost) == 2, answer
        assert lost[0]["text"] == (
            "the claim for story.S-1 of product-0 is held by another "
            "clone (no clone)")
        assert lost[0]["fix"] == CLOSED_FIX.format(cycle="product-0"), lost[0]
        assert lost[1]["text"] == (
            "the claim for story.S-9.01 of product-0 is held by another "
            "clone (ffffffffffffffff)")
        assert lost[1]["fix"] == CLOSED_FIX.format(cycle="product-0"), lost[1]
        assert reads == ["product-0"], reads
    finally:
        made.close()


def test_a_cycle_that_is_no_string_keeps_its_line_and_todays_fix(tmp_path):
    """(C1-1, the guard) An open cycle (the kept K3) and one entry in the
    landed form of ``test_lost_entries_become_problems`` whose cycle is a
    list — as the landed 114 cell
    ``test_a_loss_with_a_scope_that_is_no_string_keeps_its_line`` gives its
    scope a value that is no string: the claims section answers, and the
    entry keeps the line and the fix the base gives it. With the guard of
    ``_known_closed`` taken out the list is asked of the call's memo in
    front of the try, the claims section fails and the line is lost: red
    here by the assertions on the answer, the status itself never raising."""
    made = make_team(Path(tmp_path) / "team", project=_corner_project,
                     team=True)
    try:
        a = made.a
        _hold_entry(a.root, "story.S-9.01", ["product-0"], "ffffffffffffffff")
        seen, data = _status(a)
        assert seen.code == 0, (seen.code, seen.err)
        assert _claims_failed(data) == [], data.get("problems")
        lost = _lost(data)
        assert len(lost) == 1, data.get("problems")
        assert lost[0]["text"] == (
            "the claim for story.S-9.01 of ['product-0'] is held by "
            "another clone (ffffffffffffffff)")
        assert lost[0]["fix"] == HELD_FIX, lost[0]
    finally:
        made.close()


def test_a_cycle_that_is_no_safe_segment_is_not_known_closed(tmp_path):
    """(C1-1, the catch) The same landed form with the cycle ``../c1``, a
    name the store's own path check refuses (``StoreRefused``, which is no
    ``StoreCorrupt``): the read's fault is caught, the entry is answered as
    not known closed and keeps the line and the fix the base gives it, and
    no section_failed names the claims. With the catch narrowed to
    ``StoreCorrupt`` the refusal leaves ``problems``, the claims section
    fails and the line is lost: red here by the assertions on the answer."""
    made = make_team(Path(tmp_path) / "team", project=_corner_project,
                     team=True)
    try:
        a = made.a
        _hold_entry(a.root, "story.S-9.01", "../c1", "ffffffffffffffff")
        seen, data = _status(a)
        assert seen.code == 0, (seen.code, seen.err)
        assert _claims_failed(data) == [], data.get("problems")
        lost = _lost(data)
        assert len(lost) == 1, data.get("problems")
        assert lost[0]["text"] == (
            "the claim for story.S-9.01 of ../c1 is held by another "
            "clone (ffffffffffffffff)")
        assert lost[0]["fix"] == HELD_FIX, lost[0]
    finally:
        made.close()
