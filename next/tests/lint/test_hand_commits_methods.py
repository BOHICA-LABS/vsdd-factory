"""The ``## Commits made by hand`` section of the three reviewer methods
(plan widen/wave-6/hand-commits-1.md 3.6, H8; the words are RT T6's, word
for word, the same in the three files).

The section stands directly before ``## Do not``; in ``review-story-diff``
it follows ``## Feature flags`` (O6 1.2: Feature flags, then Commits made
by hand, then Do not). The lints of the agent units are not touched; this
reader is pure text, one fault a line.
"""

from __future__ import annotations

from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
METHODS = NEXT / "plugins" / "vsdd-factory" / "methods"

#: The section, word for word: the heading and the three spans every file
#: carries (RT T6).
HEADING = "## Commits made by hand"
SPANS = (
    "An item `hand:<12 hex>` names a commit that reached the branch outside "
    "the factory.",
    "Its `coverage` entry is `checked` only when you read the patch: "
    "`not_checkable` and `skipped` leave it open for a person.",
    "When the commit changes behaviour a contract fixes, or adds behaviour "
    "no contract covers, stop: `blocked`, kind `spec_gap`, naming the "
    "commit and the contract; no other stop of this method has that kind.",
)
FILES = ("review-story-diff", "review-wave", "review-system")


def _lines(name: str) -> list:
    text = (METHODS / f"{name}.md").read_text(encoding="utf-8")
    return text.splitlines()


def _section_spans(lines: list) -> list:
    """The non-blank lines of the ``## Commits made by hand`` section."""
    body: list = []
    inside = False
    for line in lines:
        if line.strip() == HEADING:
            inside = True
            continue
        if inside and line.startswith("## "):
            break
        if inside and line.strip():
            body.append(line)
    return body


def test_the_section_stands_before_do_not():
    """In each of the three methods the section is the last before
    ``## Do not``, and both headings are there."""
    for name in FILES:
        lines = _lines(name)
        headings = [index for index, line in enumerate(lines)
                    if line.strip() == HEADING]
        assert len(headings) == 1, f"{name}.md: {HEADING} once"
        section_at = headings[0]
        following = next(
            (index for index in range(section_at + 1, len(lines))
             if lines[index].startswith("## ")),
            None,
        )
        assert following is not None, f"{name}.md: no heading after the section"
        assert lines[following].strip() == "## Do not", (
            f"{name}.md: the section is not directly before ## Do not"
        )


def test_the_same_words_in_the_three_files():
    """The section's words are the same in the three files: the heading's
    three spans, each present as a line."""
    sections = {}
    for name in FILES:
        spans = _section_spans(_lines(name))
        assert spans, f"{name}.md: the section is empty"
        sections[name] = spans
    joined = {name: "\n".join(spans) for name, spans in sections.items()}
    assert len(set(joined.values())) == 1, (
        "the three sections differ: the words are T6's, the same everywhere"
    )
    for name, spans in sections.items():
        text = "\n".join(spans)
        for span in SPANS:
            assert span in text, f"{name}.md misses: {span[:60]}"


def test_review_story_diff_order_with_feature_flags():
    """In ``review-story-diff`` the section follows ``## Feature flags``
    and neither heading appears twice (O6 1.2)."""
    lines = _lines("review-story-diff")
    text = "\n".join(lines)
    assert "## Feature flags" in text
    assert text.index("## Feature flags") < text.index(HEADING)
    assert text.count(HEADING) == 1
    assert text.count("## Feature flags") == 1


def test_cutting_the_section_is_seen():
    """The break: a file without the section fails this reader."""
    problems = []
    for name in FILES:
        lines = _lines(name)
        without = [line for line in lines if line.strip() != HEADING]
        if not _section_spans(without):
            problems.append(name)
    assert problems == list(FILES)
