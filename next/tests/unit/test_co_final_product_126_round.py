"""The round co-final-product-126's own test (the rider of the close-out's
last pass, the fifth gap): the release's reader (state/handoff.py::
_covered, T-RELEASE) is the third reader of the covers beside the guard
and the sync, and no landed test named an evaluation file there. The
case, on the shared team-handoff pair: a changed evaluation file of the
letter-suffix spelling, whose base reading was the pair's real story, is
published with the cycle's release and not with the story's."""

from __future__ import annotations

from tests.unit.test_team_handoff_support import (
    CYCLE,
    STORY,
)
from tests.unit.test_team_handoff_support import team_pair  # noqa: F401, F811


def test_release_reader_covers_the_letter_suffix_name_with_the_cycle(team_pair):  # noqa: F811
    # co-final-product-39's fifth gap (ORCH-800): the covers are read at
    # the release too (state/handoff.py::_covered). A changed evaluation
    # file of the letter-suffix spelling (the rider's story.S-1.01-a.json,
    # on the pair's admitted story S-9.01) is the cycle's claim with the
    # folder's other files: the cycle's release publishes it, the story's
    # does not.
    from vsdd.state import handoff

    ns = team_pair
    relative = f"holdout/evaluations/{CYCLE}/story.{STORY}-a.json"
    target = ns.origin / ".factory" / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(b"{}\n")
    assert relative in handoff._covered(ns.origin, "cycle", CYCLE), relative
    assert relative not in handoff._covered(ns.origin, f"story.{STORY}",
                                            CYCLE), relative
