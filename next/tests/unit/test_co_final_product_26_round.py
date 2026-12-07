"""ORCH-753: the research-report skeleton marks every place to fill in a form
the writer replaces, and both methods that write from it say so.

The skeleton's one body line was an instruction written as a sentence
(``One line saying what the report found.``): a report written from the
skeleton kept the instruction as its first body words, and a later
retrospective read those stray words as an earlier report's (the scout leg
rehearse-h-brown-bare-1, release run r-20261206-0400-wi). The skeleton now
marks each place to fill as a whole-line HTML comment, and the methods say
every such line is replaced and none is kept.
"""

from __future__ import annotations

import re
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"

SKELETON = PLUGIN / "templates" / "research-report.md"


def _research_report_writers() -> tuple[str, ...]:
    """Every method that writes the report from the skeleton, found by a walk
    over ``methods/*.md`` that holds by name that it is not empty (a widened
    round of 2026-12-06 turned the fixed pair into this walk; ORCH-753)."""
    writers = sorted(
        path.stem
        for path in (PLUGIN / "methods").glob("*.md")
        if "templates/research-report.md" in path.read_text(encoding="utf-8")
    )
    assert writers, "the walk over methods/*.md found no writer of the research report"
    # known members by name, so a mistaken walk cannot pass quietly
    assert "research" in writers and "retrospective" in writers, writers
    return tuple(writers)


WRITER_METHODS = _research_report_writers()

# The clause the round adds to each method's step 4 (ORCH-753).
MARKER_CLAUSE = (
    "every line the skeleton carries as an HTML comment is a place to fill, "
    "and the report replaces each and keeps none"
)


def _body_lines(text: str) -> list[str]:
    lines = text.splitlines()
    assert lines and lines[0].strip() == "---", "the skeleton lost its front matter block"
    end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    return lines[end + 1 :]


def test_skeleton_marks_every_place_to_fill_and_ships_no_plain_sentence():
    """Outside the front matter, every line of the shipped skeleton is a
    heading or a whole-line HTML comment (a place to fill): no plain
    sentence ships, so no instruction travels into a report (ORCH-753)."""
    body = _body_lines(SKELETON.read_text(encoding="utf-8"))
    plain = [
        line
        for line in body
        if line.strip()
        and not line.lstrip().startswith("#")
        and not re.fullmatch(r"<!--.*-->", line.strip())
    ]
    assert plain == [], plain
    # the catalogue rule "the skeleton body says nothing" stays met: at least
    # one place to fill is marked, so the writer has something to replace
    assert any(re.fullmatch(r"<!--.*-->", line.strip()) for line in body), body


def test_writer_methods_say_every_marker_line_is_replaced_and_none_is_kept():
    """Each method that writes the report from the skeleton says in its own
    words that every marker line is replaced and none is kept (ORCH-753)."""
    for name in WRITER_METHODS:
        text = (PLUGIN / "methods" / f"{name}.md").read_text(encoding="utf-8")
        assert MARKER_CLAUSE in text, name
        # the skeleton-naming duty another lint pins stays intact
        assert "templates/research-report.md" in text, name


# Plain body lines a skeleton keeps, by skeleton. brief.md's ``In:`` and
# ``Out:`` are bare labels a person fills after, not instructions (ruled by
# the round's notes). story.md's line stays the plain sentence because the
# plan gate reads it: gates/gate_plan.py::_skeleton_lines takes the
# non-heading body lines of templates/story.md, and a story that still
# carries the line earns P-TEXT:placeholder -- a skeleton line a check reads
# is no comment (co-final-product-59-C1-1).
PERMITTED_PLAIN = {
    "brief": frozenset({"In:", "Out:"}),
    "story": frozenset({"One line saying what belongs under Acceptance criteria."}),
}

# ORCH-753's clause with the noun of the writing method's own choosing
# (the report, the record, the story, ...): every method names its noun,
# spliced after a ";" of its step or written as a sentence of its own.
ANY_WRITER_CLAUSE = re.compile(
    r"[Ee]very line the skeleton carries as an HTML comment is a place to fill, "
    r"and the [a-z]+ replaces each and keeps none"
)


def test_every_skeleton_ships_no_plain_instruction():
    """Every markdown skeleton, not the research report alone, marks every
    place to fill as a whole-line HTML comment: outside the front matter a
    body line is a heading or a comment, and the permitted plain lines are
    the map ``PERMITTED_PLAIN`` by skeleton -- brief.md's bare labels
    (``In:`` and ``Out:``) and the story skeleton's one line, which the plan
    gate reads as its placeholder (ORCH-820, widened from the research
    report; the round of 2026-12-06, the story exception
    co-final-product-59-C1-1)."""
    skeletons = sorted((PLUGIN / "templates").glob("*.md"))
    assert skeletons, "the walk over templates/*.md found no markdown skeleton"
    # known members by name, so a mistaken walk cannot pass quietly
    stems = {path.stem for path in skeletons}
    assert "research-report" in stems and "adr" in stems and "story" in stems, stems
    for path in skeletons:
        body = _body_lines(path.read_text(encoding="utf-8"))
        plain = [
            line.strip()
            for line in body
            if line.strip()
            and not line.lstrip().startswith("#")
            and not re.fullmatch(r"<!--.*-->", line.strip())
        ]
        permitted = PERMITTED_PLAIN.get(path.stem, frozenset())
        stray = [line for line in plain if line not in permitted]
        assert stray == [], (path.stem, stray)


def test_every_writer_method_says_the_markers_are_replaced():
    """Every method that starts a file from any markdown skeleton — found by
    a walk over ``methods/*.md`` — says in its own words that every marker
    line the skeleton carries is replaced and none is kept, with the noun
    that method uses for what it writes (ORCH-820, widened from the research
    report's writers; the round of 2026-12-06)."""
    skeletons = {path.stem for path in (PLUGIN / "templates").glob("*.md")}
    assert skeletons, "the walk over templates/*.md found no markdown skeleton"
    names = sorted(
        path.stem
        for path in (PLUGIN / "methods").glob("*.md")
        if skeletons.intersection(
            re.findall(r"templates/([a-z0-9-]+)\.md", path.read_text(encoding="utf-8"))
        )
    )
    assert names, "the walk over methods/*.md found no method that names a skeleton"
    # known members by name, so a mistaken walk cannot pass quietly
    assert "research" in names and "story" in names and "market-intel" in names, names
    for name in names:
        text = (PLUGIN / "methods" / f"{name}.md").read_text(encoding="utf-8")
        assert ANY_WRITER_CLAUSE.search(text), name
