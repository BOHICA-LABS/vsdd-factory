"""The round's unit tests (co-final-product-432, ORCH-1865 and its empty-mask close-out).

The ingest chain's extraction review is handed the analyze step's artifacts only as the
review loop's own mask shows them (``shownPath``): no path any reading places behind the
holdout wall is named to the adversary, and every shown one is. Where the mask shows none of
them - every artifact walled - the chain's own items stand, the same rule as for a step that
returns no artifact or one whose analysis a run before the kill already recorded. The
behavioural proof plays the shipped ingest script through the landed harness
(tests/workflows/co_final_product_432_chain_review_items.test.mjs, node); the source pins
here fail when the mask is lifted off the chain's hand-over or the empty-mask fallback is
dropped.
"""
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
INGEST = NEXT / "plugins" / "vsdd-factory" / "workflows" / "ingest.js"
HANDOVER = "const shown = r.artifacts.filter(shownPath)"
FALLBACK = "if (shown.length) reviewItems = shown"
UNMASKED = "reviewItems = r.artifacts"
MASK_USE = ".filter(shownPath)"
MASK_DEF = "const shownPath = (p) => {"


def _source() -> str:
    return INGEST.read_text(encoding="utf-8")


def test_the_chain_hands_the_review_only_shown_artifacts() -> None:
    """The chain's one hand-over of the analyze step's artifacts carries the mask."""
    source = _source()
    lines = [line for line in source.splitlines() if HANDOVER in line]
    assert len(lines) == 1, (
        f"expected the chain's one masked hand-over of the artifacts, got {lines!r}"
    )


def test_the_chains_own_items_stand_where_the_mask_shows_none() -> None:
    """A mask that shows none of the artifacts leaves the chain's own items standing."""
    source = _source()
    lines = [line.strip() for line in source.splitlines() if FALLBACK in line]
    assert lines == ["if (shown.length) reviewItems = shown"], (
        f"expected the one empty-mask fallback in the chain's hand-over, got {lines!r}"
    )


def test_no_unmasked_handover_stands() -> None:
    """The bare assignment - the form the first finding played - stands nowhere in the script."""
    source = _source()
    bare = [line.strip() for line in source.splitlines() if line.rstrip().endswith(UNMASKED)]
    assert bare == [], f"an unmasked hand-over of the analyze step's artifacts stands: {bare!r}"


def test_the_mask_has_one_home_and_is_the_scripts_own() -> None:
    """The chain is masked by the script's own predicate, the review loop's shownPath."""
    source = _source()
    assert source.count(MASK_DEF) == 1, "the script's shownPath is not defined once"
    # The chain's hand-over (the tests above) and the review loop's fix-step readers draw on
    # the same predicate; what a later round adds is its own.
    assert source.count(MASK_USE) >= 2, "the mask's filter is the review loop's alone: the chain does not use it"
