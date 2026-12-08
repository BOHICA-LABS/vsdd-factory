"""The round co-final-product-305: the manifest rider of the greenfield proof.

One entry, ORCH-1547 (a major for the proof). A real leg took a feature
request that named a manifest file and delivered the change as a key of a
table the manifest's own packaging standard does not read; the story's one
criterion, its tests, the implementer and the review all followed the
criterion's wording, and the judge's effect check refused the leg, as it
should. The orchestrating session's ruling of 02:26 on 2026-12-08 (T) with
(T1) to (T4) took way (b), the product's own words, and not way (c): one
sentence each in the methods the story writer, the test writer and the
adversary read, and the proof's request stays as a person typed it.

* (T2) the story method: where a story changes a manifest or another file
  whose format a standard or a tool defines, the criterion names the place
  the format's own standard reads - the table, the key and its spelling as
  the standard gives them; the test writer's method: the test of such a
  criterion reads the value at that place; the review of a story's diff: a
  changed manifest or configuration file is read against its format's own
  rules and not against the criterion's wording alone, a key the format
  does not know being a finding.
* (T4) the bound: words alone, one test over the methods' text. This file
  is that test; the table of breaks beside it holds rows a sentence: one
  that weakens the words and, since co-final-product-305-C1-1, one that
  moves the sentence out of the steps under a conditional paragraph, which
  a whole-file count alone cannot see.

No path here climbs above the tree ``next/`` (ORCH-69: nothing is read from
the product at import, a module-level failure is a collection error for the
whole session, inside a test it is one test's red).
"""

from __future__ import annotations

from pathlib import Path

#: The tree's own root: ``next/``, the folder that holds plugins/ and
#: tests/. No path here climbs above it.
NEXT = Path(__file__).resolve().parents[2]
METHODS = NEXT / "plugins" / "vsdd-factory" / "methods"

STORY_MD = METHODS / "story.md"
FAILING_TESTS_MD = METHODS / "failing-tests.md"
REVIEW_STORY_DIFF_MD = METHODS / "review-story-diff.md"

#: (T2)'s sentence as the story method's step 2 carries it, at the step's
#: centre, between the criterion's kind bound and the configured commands.
STORY_SENTENCE = (
    "A story that changes a manifest or another file whose format a standard "
    "or a tool defines names, in its criterion, the place that format's own "
    "standard reads: the table, the key and its spelling as the standard "
    "gives them."
)

#: (T2)'s sentence as the test writer's step 2 carries it, after the
#: criterion-and-file naming rule.
TESTS_SENTENCE = (
    "Where a criterion names the place that a manifest's or another file "
    "format's own standard reads, the test reads the value at that place."
)

#: (T2)'s sentence as the review of a story's diff carries it in its steps,
#: where each finding is shaped.
REVIEW_SENTENCE = (
    "A changed manifest or configuration file is read against its format's "
    "own rules and not against the criterion's wording alone, and a key the "
    "format does not know is a finding."
)


def _steps_section(text: str) -> list[str]:
    """The lines from the line '## Steps' up to the next line starting '## '."""
    lines = text.split("\n")
    start = lines.index("## Steps")
    section: list[str] = []
    for line in lines[start + 1 :]:
        if line.startswith("## "):
            break
        section.append(line)
    return section


def _step_line(text: str, step_prefix: str) -> str:
    """The one line of the '## Steps' section that the numbered step opens."""
    opened = [line for line in _steps_section(text) if line.startswith(step_prefix)]
    assert len(opened) == 1, (
        "expected exactly one '## Steps' line starting %r, found %d"
        % (step_prefix, len(opened))
    )
    return opened[0]


def test_a_manifest_change_names_the_place_the_formats_own_standard_reads() -> None:
    """ORCH-1547 (T2): the three methods carry the one sentence each, in the step.

    Each sentence is held twice: once over the whole file (a second copy
    elsewhere is red) and once inside the numbered step of the '## Steps'
    section where the rider fixed it -- so a sentence carried out of the
    steps into the feature-flag or hand-commit paragraph, which binds the
    agent only on that one kind of story, is red too
    (co-final-product-305-C1-1).
    """
    story = STORY_MD.read_text(encoding="utf-8")
    tests = FAILING_TESTS_MD.read_text(encoding="utf-8")
    review = REVIEW_STORY_DIFF_MD.read_text(encoding="utf-8")
    #: The story writer's criterion names the standard's own place.
    assert story.count(STORY_SENTENCE) == 1
    #: In the method's steps, in step 2 where the criterion is written --
    #: not in a paragraph that binds only when the story names `flag`.
    assert _step_line(story, "2. ").count(STORY_SENTENCE) == 1
    #: The test writer's test reads the value at that place.
    assert tests.count(TESTS_SENTENCE) == 1
    #: In step 2 likewise, not in the feature-flag paragraph.
    assert _step_line(tests, "2. ").count(TESTS_SENTENCE) == 1
    #: The adversary reads the changed file against its format's own rules.
    assert review.count(REVIEW_SENTENCE) == 1
    #: In step 1, where the patch and the changed files are read -- not in
    #: the paragraph on commits made by hand.
    assert _step_line(review, "1. ").count(REVIEW_SENTENCE) == 1
