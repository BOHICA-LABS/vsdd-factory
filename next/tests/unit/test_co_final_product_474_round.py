"""The round co-final-product-474: the close-out's last round behind
co-final-product-468, three entries of it, all in
``vsdd/state/cycles.py::cycle_close``.

ORCH-2418: where an entry of the cycle stands in the flush row's lost list
and team use is on, a close refused at the cycle record's write behind the
clearing — a version text that takes the record over its 2,000-byte cap —
left the entries cleared and the lost run's record committed. The cure
holds the record the close is about to write against its cap and its
schema before the entries leave; behind the clearing and the second flush,
a HEAD that is not 40 hex digits writes the entries back as a failed
second flush already does. A failure of git's own at that reading
(``git_failed``) arises behind the clearing too and stands outside the
put-back: the entries then stay cleared, as on the base (ORCH-2430: read in
the code, played by nobody, left for after 1.0). Red first by the look's
own cell, on the base f19edc82 and no other world (the director's term (3)
on row 209).

ORCH-2424: the comment above the clearing says what the code does; the row
451-lost-list-close-clearing-gone of
``next/tests/unit/co_final_product_451_breaks.json`` is anchored again in
its ``old`` and ``new`` alone.

ORCH-2420: a close called on a cycle already closed is measured first in
``test_the_measure_of_a_close_called_on_a_closed_cycle``, in the world
that cell builds: the cycle is closed on this clone by its own close (the
entry's own world, the closed record another clone's and come in by sync,
was measured by the round's confirmer and stands in no cell), and the
step the status names is played with its scope and its cycle; the cured
close forgets the closed cycle's losses, as the trunk's flush ``cycle <id>
closed`` forgot them, and its final flush commits the record the
lost-claim selection held back.
"""

from __future__ import annotations

import json
from pathlib import Path

from tests.team.harness import make_team
from tests.unit.test_co_final_product_451_round import (
    _corner_project,
    _entries_of,
    _head_tree,
    _log,
    _remember_loss,
)

__all__: list[str] = []



# ---------------------------------------------------------------------------
# ORCH-2418: the look's own cell, and the head check behind the clearing and
# the second flush.
# ---------------------------------------------------------------------------


def _version_past_cap(root: Path) -> str:
    """A version text that takes the cycle record over its 2,000-byte cap:
    the record as the close writes it, encoded with an empty version and
    the stamp the close stamps (20 characters, ``store.now``'s form), then
    padded past ``CYCLE_CAP`` by nines — one encoded character each, with
    64 characters of margin over the measure."""
    from vsdd.state.cycles import CYCLE_CAP, cycle_read
    from vsdd.state.store import _encoded

    record = cycle_read(root, "product-0") or {}
    empty = _encoded(
        dict(record, closed="2026-12-11T00:00:00Z", version="",
             archive_commit="a" * 40),
        compact=False,
    )
    room = CYCLE_CAP - len(empty)
    if room <= 0:
        return "9" * 64
    return "9" * (room + 64)


def test_the_close_refused_over_cap_keeps_every_lost_entry(tmp_path: Path):
    """ORCH-2418's cell (the kept cell world of the 451 round's file: clone
    a, team use on, one loss of the cycle with its never-committed record):
    the close with a version text that takes the cycle record over its cap
    is refused over_cap, every entry of the cycle stands, HEAD's tree does
    not hold the lost run's record and the status goes on naming the loss.
    Red on the base f19edc82: the refusal stood behind the clearing, the
    entries were gone and HEAD's tree held that record."""
    from vsdd.state.cycles import cycle_close
    from vsdd.state.store import StoreRefused

    made = make_team(Path(tmp_path) / "team", project=_corner_project,
                     team=True)
    try:
        root = made.a.root
        unit = _remember_loss(root, "story.S-1", "product-0", "S-1")
        refused = ""
        try:
            cycle_close(root, "product-0", version=_version_past_cap(root))
        except StoreRefused as exc:
            refused = exc.code
        entries = _entries_of(root, "product-0")
        head_holds = unit in _head_tree(made.a)
        seen = made.a.vsdd("status", "--json", who="person", timeout=300)
        problems = (seen.data or {}).get("problems", [])
        named = [item.get("code", "") for item in problems]
        _log("CFPT74_OUT", {"over-cap close": {
            "code": refused,
            "entries left": entries,
            "HEAD holds the record": head_holds,
            "status names": json.dumps(problems)[:600],
        }})
        assert refused == "over_cap", refused
        assert entries, ("the close refused for its record and the cycle's "
                         "loss is forgotten all the same")
        assert not head_holds, (
            "the close refused for its record committed the lost run's record")
        assert "claim_lost" in named, named
    finally:
        made.close()


def test_a_refusal_only_behind_the_clearing_writes_the_entries_back(
        tmp_path: Path):
    """The second head check, behind the clearing and the second flush: a
    HEAD that is not 40 hex digits writes the entries back, as a failed
    second flush already does. The check is past a flush world's reach —
    the flush answered committed or clean just before — so the cell holds
    its question to the git reading the close asks: the first reading
    answers the real HEAD, the second, behind the clearing, a word no HEAD
    is. A failure of git's own at that second reading (``git_failed``) is
    another refusal behind the clearing and stands outside the put-back:
    the entries then stay cleared (ORCH-2430: read in the code, held by no
    cell)."""
    from unittest.mock import patch

    from vsdd.state import cycles as cycles_mod
    from vsdd.state.store import StoreRefused

    made = make_team(Path(tmp_path) / "team", project=_corner_project,
                     team=True)
    try:
        root = made.a.root
        _remember_loss(root, "story.S-1", "product-0", "S-1")
        real = cycles_mod._git_output
        readings = {"n": 0}

        def second_reading_fails(project, *args):
            out = real(project, *args)
            readings["n"] += 1
            if readings["n"] == 2:
                return "not-a-head"
            return out

        with patch.object(cycles_mod, "_git_output", second_reading_fails):
            refused = ""
            try:
                cycles_mod.cycle_close(root, "product-0", version="1.2.0")
            except StoreRefused as exc:
                refused = exc.code
        entries = _entries_of(root, "product-0")
        _log("CFPT74_OUT", {"second head check": {
            "code": refused,
            "readings": readings["n"],
            "entries left": entries,
        }})
        assert refused == "flush_failed", refused
        assert entries, ("the refusal behind the clearing left the cycle's "
                         "entries forgotten")
    finally:
        made.close()


# ---------------------------------------------------------------------------
# ORCH-2420: the measure of a close called on a cycle already closed.
# ---------------------------------------------------------------------------


def test_the_measure_of_a_close_called_on_a_closed_cycle(tmp_path: Path):
    """ORCH-2420's measure, on the landed builders, in the world this cell
    builds: the cycle is closed on this clone by its own close (clone a,
    team use on; no second clone closes it and no sync brings the closed
    record in), a loss of that closed cycle is written for this clone by
    ``claims_sync.write_flush_row``, then ``vsdd status`` — what it names,
    with which fix — and the step the fix names, played with the lost
    scope and the cycle: ``vsdd claim take story.S-1 --cycle product-0
    --json`` answers exit 1 with the state ``free`` and leaves the entry
    standing. The cell's last figure is the close called again on the
    closed cycle: the cure forgets the closed cycle's losses, as the
    trunk's flush ``cycle <id> closed`` forgot them, and its final flush
    commits the record the lost-claim selection held back. Red on the base
    f19edc82: the entry stood and the record stayed uncommitted."""
    from vsdd.state.cycles import cycle_close, cycle_read

    made = make_team(Path(tmp_path) / "team", project=_corner_project,
                     team=True)
    try:
        root = made.a.root
        closed = cycle_close(root, "product-0", version="1.2.0")
        assert closed.get("state") == "closed", closed
        assert (cycle_read(root, "product-0") or {}).get("closed"), closed
        unit = _remember_loss(root, "story.S-1", "product-0", "S-1")
        seen = made.a.vsdd("status", "--json", who="person", timeout=300)
        problems = (seen.data or {}).get("problems", [])
        named = [item.get("code", "") for item in problems]
        _log("CFPT74_OUT", {"closed-cycle status": json.dumps(problems)[:900]})
        assert "claim_lost" in named, named
        # the step the fix names, ``vsdd claim take takes one over``, played
        # with the lost scope and the cycle
        taken = made.a.vsdd("claim", "take", "story.S-1", "--cycle",
                            "product-0", "--json", who="person", timeout=300)
        _log("CFPT74_OUT", {"claim take": {
            "code": taken.code,
            "out": f"{taken.out}\n{taken.err}"[:400],
            "entries after the take": _entries_of(root, "product-0"),
        }})
        assert taken.code == 1, (taken.code, taken.out, taken.err)
        assert (taken.data or {}).get("state") == "free", taken.out
        assert _entries_of(root, "product-0"), "the measure's entry vanished"
        # the close called again on the closed cycle
        again = cycle_close(root, "product-0")
        entries = _entries_of(root, "product-0")
        head_holds = unit in _head_tree(made.a)
        _log("CFPT74_OUT", {"close again": {
            "state": again.get("state"),
            "flush": again.get("flush"),
            "entries left": entries,
            "HEAD holds the record": head_holds,
        }})
        assert not entries, (
            "the close of a cycle already closed left its loss standing")
        assert head_holds, (
            "the close of a cycle already closed committed no held-back record")
    finally:
        made.close()
