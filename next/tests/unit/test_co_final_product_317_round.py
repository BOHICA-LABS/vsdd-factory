"""The round file of co-final-product-317 (close-out, 2026-12-08): the pin
of the page's new words that finding co-final-spec-22-C1-2 — the parts of
co-final-product-191-C2-1 that its spec round could not make — leaves with
this round. The spec round corrected rewrite/spec/commands/list.md to the
code's condition (state/admission.py::admissible lines 51-57 and
_wave_closed lines 61-69, state/hub.py::wave_closed line 342 ->
_config_or_none): the configuration is read for a story no ``admitted_by``
mark admits as soon as the cycle's plan holds a wave that its closure does
not mark closed, whether or not that wave lists the story. This file pins
those words on the page through :func:`tests.design.design_path`; the two
worlds that play the condition and the corrected ORCH-1052 comment block
stand in tests/unit/test_fix_descoped_contract_readers.py, and the two
break rows that measure each world red stand in
tests/unit/co_final_product_317_breaks.json (B01, B02). No product line
moves in this round: both worlds are green on the base 841177c3 as the
condition already stands in the code (measured 2026-12-08).
"""

from __future__ import annotations

from tests.design import design_path

#: The clause of rewrite/spec/commands/list.md the finding pins, folded the
#: way the landed ORCH-1052 tests fold the page (whitespace collapsed): the
#: general condition, the fragment that tells the wave need not list the
#: story, and the consequence the two worlds answer.
_CONDITION = ("the in-progress status of a story that no `admitted_by` mark "
              "admits, in a cycle whose plan holds a wave that its closure "
              "does not mark closed (whether or not that wave lists the "
              "story), reads the configuration to learn whether the project "
              "is a hub")


def _folded_page() -> str:
    return " ".join(
        design_path("commands/list.md").read_text(encoding="utf-8").split())


def test_the_page_conditions_the_config_read_on_an_unclosed_wave_alone():
    """The page of ``vsdd list`` states the code's condition with the
    finding's fragment: the configuration is read for a story that no
    ``admitted_by`` mark admits as soon as the plan holds a wave its
    closure does not mark closed — ``whether or not that wave lists the
    story`` — and the sentence keeps the consequence the landed worlds
    answer (``list story`` answers the configuration's own error, exit 2).
    Without the fragment the narrow condition the finding found stood on
    the page; the landed worlds
    (test_orch1052_an_open_wave_that_lists_another_story_still_reads_the_configuration,
    test_orch1052_a_closed_wave_that_lists_the_story_spares_the_configuration)
    play its two ends."""
    folded = _folded_page()
    assert _CONDITION in folded
    assert "whether or not that wave lists the story" in folded
