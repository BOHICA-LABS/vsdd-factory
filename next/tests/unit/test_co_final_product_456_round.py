"""The close-out round co-final-product-456: the reviewer is asked about a
test the patch takes away (ORCH-2278, ORCH-2291; way (a) of the director's
answers on USER rows 170 and 173 -- words alone, no gate answers otherwise).

Two clauses, each the reviewer's duty and nobody's gate:

- the hand item's duty (``## Commits made by hand``, the line that begins
  ``An item `hand:<12 hex>```), word for word alike in the three reviewer
  methods (the landed reader tests/lint/test_hand_commits_methods.py holds
  the section the same in the three): where the patch deletes, renames,
  moves or skips a test, the reviewer says so as a finding;
- the story's own review (methods/review-story-diff.md, the step that reads
  the story's diff -- its step 1, ``Read the patch ...``: the truer step,
  see below): where the diff deletes, renames, moves or skips a test of the
  story's base, the reviewer says so as a finding.

Why step 1 and not step 3 for the story's clause: the clause is about what
the read of the patch and the changed files turns up, and step 1 already
carries the same shape of detector (``a key the format does not know is a
finding``); step 3's line is held whole outside its owner-less branch by
OUTSIDE_SECOND_PIN (tests/lint/test_fix_finding_outside_scope.py, computed
on the shipped line), and that lint file is not on this round's lines, so a
clause there would turn a landed pin red with no way to re-anchor it.

The verdicts page (rewrite/spec/topics/verdicts.md, read through
``design_path``) says both in plain words -- the reviewer is asked, no gate
is, and a review that misses the removal is stopped by nothing -- each in
its own scope (the orchestrating session's word at the round's report, the
owner's to overturn). The story's clause sentence stands whole with the
scope sentence directly after it: behind the red gate's first freeze, where
the red gate itself does ask (at the freeze it refuses a removal by the
tests step) and behind it no gate asks, which is the named limit H92's
scope; the lead of the two does not call the base tests items to account
for. The hand item's clause sentence stands whole and says, of every commit
made by hand, what the methods' hand line says; the sentence directly after
it carries no scope of a story's: it names a commit made by hand outside a
story, which meets no red gate, and says the plain words. The sentences are
read through the page's wraps; their place on the page is not read.

Red first: each assertion failed on the base b458a613 (2026-12-10) before
the clause was written, and each clause's absence is held by a row of
next/tests/unit/co_final_product_456_breaks.json. Frames measured on
b458a613, 2026-12-10: review-story-diff.md 42 lines, review-wave.md 32,
review-system.md 36.
"""

from __future__ import annotations

from tests.design import design_path
from tests.tree import ROOT

METHODS = ROOT / "plugins" / "vsdd-factory" / "methods"

#: The three reviewer methods and the frames they keep (each clause goes
#: into a line that stands; no file gains or loses a line).
FRAMES = {
    "review-story-diff.md": 42,
    "review-wave.md": 32,
    "review-system.md": 36,
}

#: The hand item's duty clause, appended to the duty line, alike in the
#: three methods.
HAND_CLAUSE = (
    "Where the patch deletes, renames, moves or skips a test, say so as a "
    "finding."
)

#: The story's own review clause, appended to the step that reads the diff.
STORY_CLAUSE = (
    "Where the diff deletes, renames, moves or skips a test of the story's "
    "base, say so as a finding."
)

#: The hand item's clause sentence on the page (Team use): of every commit
#: made by hand, the same clause as the methods' hand line (the director's
#: term (1) on row 170: the method's line and the page say the same).
HAND_SENTENCE = (
    "Where the commit's patch deletes, renames, moves or skips a test, "
    "the reviewer says so as a finding."
)

#: The sentence directly after it begins by naming the commit it speaks
#: of: one made by hand outside a story, which meets no red gate, so the
#: story's scope does not fit it.
HAND_LEAD = "A commit made by hand outside a story meets no red gate:"

#: The director's plain words (term (2) on row 173), word for word: they
#: end that sentence, with no scope before them.
PLAIN_WORDS = (
    "the reviewer is asked, no gate is, and a review that misses the "
    "removal is stopped by nothing."
)

#: The story review's clause sentence on the page; its lead does not call
#: the base tests items to account for (the director's term (6) on row 170).
STORY_SENTENCE = (
    "The story's reviewer also reads the tests of the story's base: where "
    "the diff deletes, renames, moves or skips one, the reviewer says so "
    "as a finding."
)

#: The scope sentence that follows the story's clause sentence and carries
#: the director's plain words, scoped as the named limit H92 is scoped: behind
#: the red gate's first freeze, where the red gate itself does ask -- it
#: refuses a removal by the tests step -- no gate is.
SCOPE_SENTENCE = (
    "Behind the red gate's first freeze ([[command:gate-red]] refuses a "
    "removal by the tests step) the reviewer is asked, no gate is, and a "
    "review that misses the removal is stopped by nothing."
)


def _method_lines(name: str) -> list:
    return (METHODS / name).read_text(encoding="utf-8").splitlines()


def _line_beginning(name: str, head: str) -> str:
    """The one line of the method that begins with ``head``."""
    lines = [line for line in _method_lines(name) if line.startswith(head)]
    assert len(lines) == 1, (name, head, lines)
    return lines[0]


def _duty_line(name: str) -> str:
    """The hand item's duty line: the line of the hand section that names
    the item."""
    return _line_beginning(name, "An item `hand:<12 hex>` names a commit")


def test_the_hand_duty_names_a_taken_away_test_in_three_methods():
    """Each of the three reviewer methods carries the hand clause on the
    hand item's duty line, word for word alike (ORCH-2278)."""
    duties = {}
    for name in FRAMES:
        duty = _duty_line(name)
        assert HAND_CLAUSE in duty, (name, duty)
        duties[name] = duty
    assert len(set(duties.values())) == 1, duties


def test_the_story_review_names_a_base_test_taken_away():
    """The step that reads the story's diff carries the story clause
    (ORCH-2291), on its own line, ending the line as it stands, and the
    clause stands exactly once in the method."""
    line = _line_beginning(
        "review-story-diff.md", "1. Read the patch, the changed files"
    )
    assert STORY_CLAUSE in line, line
    assert line.endswith(STORY_CLAUSE), line
    text = (METHODS / "review-story-diff.md").read_text(encoding="utf-8")
    assert text.count(STORY_CLAUSE.strip()) == 1, (
        text.count(STORY_CLAUSE.strip()),
        STORY_CLAUSE,
    )


def test_the_clauses_speak_as_the_reviewers_duty_and_no_gate():
    """Neither clause reads as if a gate held it (the director's term (7)
    on row 170, term (2) on row 173): the lines that carry the clauses name
    the reviewer's duty and carry no word of a gate."""
    for name in FRAMES:
        duty = _duty_line(name)
        assert HAND_CLAUSE in duty, (name, duty)
        assert "gate" not in duty, (name, duty)
    step1 = _line_beginning(
        "review-story-diff.md", "1. Read the patch, the changed files"
    )
    assert STORY_CLAUSE in step1, step1
    assert "gate" not in step1, step1


def test_the_verdicts_page_says_the_plain_words():
    """The page says both clauses in the director's plain words -- the
    reviewer is asked, no gate is, and a review that misses the removal is
    stopped by nothing. The story's clause sentence stands whole and the
    scope sentence stands directly after it, carrying the plain words
    scoped behind the red gate's first freeze, where the red gate itself
    does ask (it refuses a removal by the tests step). The hand item's
    clause sentence stands whole, and the sentence directly after it names
    a commit made by hand outside a story, which meets no red gate, and
    ends in the plain words with no scope before them. Each clause
    sentence reads as the reviewer's duty and names no gate."""
    page = design_path("topics/verdicts.md")
    #: The page wraps its lines at about a hundred columns; the sentences are
    #: read through the wraps, so a re-wrap of the page cannot go unheard.
    text = " ".join(page.read_text(encoding="utf-8").split())
    pairs = (
        (HAND_SENTENCE, HAND_SENTENCE + " " + HAND_LEAD + " " + PLAIN_WORDS),
        (STORY_SENTENCE, STORY_SENTENCE + " " + SCOPE_SENTENCE),
    )
    for clause, pair in pairs:
        #: The clause and its plain words stand together: the words that
        #: carry them directly follow the clause, and nothing stands between.
        assert text.count(pair) == 1, (pair[:80], text.count(pair))
        #: The clause sentence itself holds no word of a gate: it is the
        #: reviewer's duty. The words beside it that name a gate (the hand
        #: lead, the story's scope sentence, the plain words) are held whole
        #: above.
        assert "gate" not in clause, clause


def test_the_methods_keep_their_frames():
    """Each method keeps the line count it ships with (measured on
    b458a613, 2026-12-10): the clause goes into a line that stands."""
    for name, count in FRAMES.items():
        text = (METHODS / name).read_text(encoding="utf-8")
        assert text.endswith("\n"), name
        assert text.count("\n") == count, (name, text.count("\n"))
