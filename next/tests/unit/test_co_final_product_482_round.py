"""The round's own guard (co-final-product-482, 2026-12-11): the team
leg's window and the tier's base answers. The rider's named tests live in
tests/unit/test_e2e_story_tier.py (the floor, the flag, the timed-out try
before the point, the team window under `--within`); this file holds what
belongs to the round itself: the team window's one home, which keeps the
base's 20 (ORCH-2407 stays open as numbered), the parser's defaults that
keep every leg's answer at the base's byte for byte where neither the
flag nor a tier nor `--within` is set, and the round's own table of
breaks held level with the files its rows anchor on."""

from __future__ import annotations

import json
from pathlib import Path

from tests.e2e import tier


def test_the_team_legs_window_is_the_base_s_twenty():
    """ORCH-2407 stays open as numbered: the leg team keeps the base's 20
    minutes in legs.MINUTES (one measured whole attempt took 20.6 minutes,
    rehearse-i-team-1, one sample, one tree, the cheap tier; the window's
    figure is the owner's, with the team proof's real leg)."""
    from tests.e2e import legs

    assert legs.MINUTES["team"] == 20


def test_the_parser_s_defaults_leave_the_base_s_answers():
    """The new flags parse to `None` and the base's call answers stand: a
    leg that sets neither the flag nor a tier nor `--within` is sized,
    passed and retried exactly as the base sized, passed and retried it."""
    args = tier._parse([])
    assert args.attempt_minutes is None
    assert args.gate_attempt_minutes is None
    assert args.within is None
    args = tier._parse(["--within", "50"])
    assert args.attempt_minutes is None and args.gate_attempt_minutes is None
    assert args.within == 50.0


def test_the_round_s_table_is_level_with_the_files():
    """The round's own table of breaks stands whole: every row once by its
    id, and each row's `old` in its file exactly once -- the anchoring the
    rows' breaks and the landing depend on."""
    table = Path(__file__).with_name("co_final_product_482_breaks.json")
    rows = json.loads(table.read_text(encoding="utf-8"))
    assert rows, "the round's table is empty"
    ids = [one["id"] for one in rows]
    assert len(ids) == len(set(ids)), ids
    # The row files are named from the repository's root; the tree's own
    # `next/` is two steps above this file's folder, in the cutover layout
    # as here, so the `next/` prefix is stripped and the rest joined there.
    root = Path(__file__).resolve().parents[2]
    for row in rows:
        target = root / row["file"].removeprefix("next/")
        assert target.is_file(), row["id"]
        assert target.read_text(encoding="utf-8").count(row["old"]) == 1, row["id"]
