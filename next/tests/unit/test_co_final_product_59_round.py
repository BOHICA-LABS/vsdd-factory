"""The round co-final-product-59's own record (2026-12-06, the close-out's
product-text pass).

ORCH-820 made the markdown skeletons beside the research report mark every
place to fill as a whole-line HTML comment, told each of the 27 writing
methods of the round's lines that every such line is replaced and none is
kept, and said the form on the design's templates page;
co-final-product-26-C1-2 rode it with the three research-family methods.
The story skeleton is the one exception (co-final-product-59-C1-1): its
body line stays the plain sentence, because the plan gate reads it --
``gates/gate_plan.py::_skeleton_lines`` takes the non-heading body lines of
``templates/story.md`` and a story that still carries the line earns
``P-TEXT:placeholder`` -- so the story method carries the marker clause for
the flag record alone. The widened, walk-driven lints live in
``tests/unit/test_co_final_product_26_round.py``; this file is the round's
concrete record: the changed files by name, the methods that held the
clause before the round, and the catalogue agreement the change was
measured against (``vsdd new``/``vsdd validate``/``vsdd list`` answered as
on the base for every kind, played by the round in a scratch project).
"""

from __future__ import annotations

import re
from pathlib import Path

from tests.design import design_path
from vsdd.state.catalogue import skeleton_problems

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"

#: The skeletons the round changed, by name, and the skeleton whose bare
#: labels stayed: ``In:`` and ``Out:`` are places a person fills after, not
#: instructions (ruled by the round's notes). ``story`` is not here: its one
#: body line stays the plain sentence the plan gate reads as its placeholder
#: (co-final-product-59-C1-1).
CHANGED_SKELETONS = (
    "adr", "analysis", "architecture-overview", "assessment", "contract",
    "deferred-item", "domain-spec", "epic", "flag", "flow",
    "holdout-scenario", "prd", "project-conventions", "review-rules",
    "review", "screen", "subsystem", "supplement", "ux-overview",
    "verification-property",
)
LABELS_KEPT = ("brief",)

#: The methods of the round's lines, by name.
ROUND_METHODS = (
    "brief", "clone-assessment", "conventions", "data-model",
    "decision-record", "decompose", "design-variants", "discovery",
    "disposition", "domain-spec", "holdout-scenarios", "ingest-broad",
    "ingest-deepen", "ingest-synthesis", "intake", "market-intel",
    "multi-repo-synthesis", "port-analysis", "port-assessment",
    "recover-contracts", "requirements", "risk-sweep", "spec-delta",
    "story", "ux-spec", "verification-assessment", "verification-properties",
)

#: The writers that carried the clause before the round (research.md and
#: retrospective.md from ORCH-753; architecture.md from the round
#: co-final-product-53).
EARLIER_WRITERS = ("research", "retrospective", "architecture")

CLAUSE = re.compile(
    r"[Ee]very line the skeleton carries as an HTML comment is a place to fill, "
    r"and the [a-z]+ replaces each and keeps none"
)

PAGE_CLAUSE = "every such line a whole-line HTML comment the writer replaces"

#: The page names the one skeleton whose line stays plain: the plan gate
#: reads the story skeleton's line as its placeholder
#: (co-final-product-59-C1-1).
PAGE_STORY_EXCEPTION = "but the story skeleton's, which the plan gate reads as its placeholder"


def _method(stem: str) -> str:
    return (PLUGIN / "methods" / f"{stem}.md").read_text(encoding="utf-8")


def test_the_registrys_skeletons_still_agree_with_their_rows():
    """The catalogue reads every changed skeleton as agreeing with its row:
    the round's measure, played on the base and again after the change,
    stands as a test (ORCH-820)."""
    problems = skeleton_problems()
    assert problems == []


def test_the_rounds_skeletons_mark_every_place_to_fill_as_a_comment():
    """Each skeleton the round changed ships no plain instruction line; a
    body line outside the front matter is a heading or a whole-line HTML
    comment (ORCH-820 part (1))."""
    assert CHANGED_SKELETONS, "the round's skeleton record is empty"
    for stem in CHANGED_SKELETONS:
        text = (PLUGIN / "templates" / f"{stem}.md").read_text(encoding="utf-8")
        lines = text.splitlines()
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
        for line in lines[end + 1:]:
            stripped = line.strip()
            if not stripped:
                continue
            assert stripped.startswith("#") or re.fullmatch(r"<!--.*-->", stripped), (
                stem,
                stripped,
            )


def test_the_briefs_bare_labels_stay():
    """brief.md's ``In:`` and ``Out:`` are labels a person fills after, not
    instructions: they stay plain (ruled by the round's notes, ORCH-820)."""
    for stem in LABELS_KEPT:
        text = (PLUGIN / "templates" / f"{stem}.md").read_text(encoding="utf-8")
        assert "In:" in text and "Out:" in text, stem


def test_the_rounds_methods_say_the_marker_lines_are_replaced():
    """Each of the round's methods carries ORCH-753's clause in its own write
    step, with the noun that method uses for what it writes (ORCH-820 part
    (2); the research-report writers from co-final-product-26-C1-2)."""
    assert ROUND_METHODS, "the round's method record is empty"
    for stem in ROUND_METHODS:
        assert CLAUSE.search(_method(stem)), stem


def test_the_story_method_tells_both_of_its_writers():
    """The story method writes from two skeletons, the story and the flag
    record. The record's writer is told that every line the skeleton
    carries as an HTML comment is replaced and none is kept; the story
    skeleton's own line stays plain -- the plan gate reads it as its
    placeholder -- so the story's write step carries no marker clause
    (ORCH-820 part (2); the story exception is co-final-product-59-C1-1)."""
    text = _method("story")
    story_clause = ("Every line the skeleton carries as an HTML comment is a "
                    "place to fill, and the story replaces each and keeps none.")
    record_clause = ("Every line the skeleton carries as an HTML comment is a "
                     "place to fill, and the record replaces each and keeps none.")
    assert text.count(record_clause) == 1, text
    assert text.count(story_clause) == 0, text


def test_the_earlier_writers_still_carry_the_clause():
    """The methods that held the clause before the round keep it: the two of
    ORCH-753 and architecture.md of the round co-final-product-53."""
    for stem in EARLIER_WRITERS:
        assert CLAUSE.search(_method(stem)), stem


def test_the_templates_page_says_the_line_is_a_comment_the_writer_replaces():
    """The design's templates page says the skeleton's instruction line is
    written as a comment the writer replaces, and names the one exception:
    the story skeleton's line, which the plan gate reads as its placeholder
    (ORCH-820 part (4); the exception is co-final-product-59-C1-1); the page
    is read through ``design_path``."""
    folded = " ".join(design_path("topics/templates.md").read_text(encoding="utf-8").split())
    assert PAGE_CLAUSE in folded, folded[:400]
    assert PAGE_STORY_EXCEPTION in folded, folded[:400]
