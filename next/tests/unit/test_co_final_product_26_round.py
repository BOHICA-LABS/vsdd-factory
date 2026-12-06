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
WRITER_METHODS = ("retrospective", "research")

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
