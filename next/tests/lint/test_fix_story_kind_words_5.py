"""The fifth round of fix-story-kind-words (ORCH-723 part (1), ORCH-724
part (2), ORCH-722 part (2)): no story of a rule alone, said by the
outline's method, the story method and the stories' review in the same
words; a readiness chore's title and criterion name no module, function or
behaviour that a contract states; and a plan-level finding of the stories'
review cites the plan's own evidence. Three method files say it; this lint
holds every sentence the round added whole, exactly once on its line, by
every word -- the way the fourth round's lint holds its table -- and holds
the tie of the shared phrases: the three methods say the same thing in the
same words.

Every word that names a product fact is read from the product, never
retyped: the two finding keys the step-5 sentence names from the shipped
finding schema's properties (the sentence names no number: the bound is
the schema's ``maxLength``, read, not spelled), the owner out of the
method's own step 5 as ``test_fix_story_kind_words.py`` reads it, and the
two story-frontmatter keys from the shipped story skeleton. The rows are
built by one function, ``round_rows``, called once with the values read
from the product; a sentinel test calls it with sentinel values and holds
that no row still carries a shipped value -- the class of
fix-story-kind-words-4-C2-1 closed at birth. The facts are held as the
inline literals they are, between backticks, not as bare words: the
sentences carry English words ("its contracts") the keys must not trip.

Nothing is read from the product at import (ORCH-69's class: a module-
level failure is a collection error that stops the whole pytest session,
not one test's red). One cached function, ``product_facts``, resolves the
five values inside the tests, and the counts of no shipped table are
pinned: a later unit may add an optional property to the finding schema or
a frontmatter key to the story skeleton. The two finding keys are read off
the step-5 line itself -- the backticked names before `, when critical or
high` -- and held by MEMBERSHIP against the schema: each is a string
property whose description ends ``empty if none``, and the second carries
the schema's integer ``maxLength``. The two story keys are read off the
step-5 parenthesis and held by membership against the skeleton's
frontmatter. No assert says how many such properties or keys a shipped
table holds.

The cases were written red on the base the round was cut from (the commit
cd133da3, before ``cut_lines.py`` laid the words) and are held by the table
of breaks beside this file, one break a sentence.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

import pytest

NEXT = Path(__file__).resolve().parents[2]
METHODS = NEXT / "plugins" / "vsdd-factory" / "methods"

STORY_MD = METHODS / "story.md"
REVIEW_MD = METHODS / "review-stories.md"
DECOMP_MD = METHODS / "decompose.md"

STORY_STEP1 = "1. Per story"
REVIEW_STEP3 = "3. Across the plan:"
REVIEW_STEP5 = "5. Shape each finding:"
DECOMP_STEP2 = "2. An epic a capability:"
DECOMP_STEP3 = "3. Per epic its stories:"

#: The five markers the round's sentences stand on, each its own constant:
#: the parametrisation of the holders, read from no shipped table.
ROUND_MARKERS = (
    DECOMP_STEP2,
    DECOMP_STEP3,
    STORY_STEP1,
    REVIEW_STEP3,
    REVIEW_STEP5,
)

#: The shipped finding schema, whose properties the step-5 sentence's two
#: keys are held against by membership.
FINDING_SCHEMA = NEXT / "plugins" / "vsdd-factory" / "schemas" / "finding.schema.json"

#: The shipped story skeleton, whose frontmatter the step-5 parenthesis's
#: two keys are held against by membership.
STORY_TEMPLATE = NEXT / "plugins" / "vsdd-factory" / "templates" / "story.md"

#: The phrases the three methods say in the same words, each with the
#: lines that carry it once: the round's lint holds that tie.
SHARED_RULE = (
    "a contract that states one rule over functions, commands or files "
    "that other stories create"
)
SHARED_OWN = "of its own, before them or after them"
SHARED_NAMES_NO = "module, function or behaviour that a contract states"
SHARED_NEEDS = "a criterion that needs what a story depending on it"
SHARED_RULE_CORE = (
    "one rule over functions, commands or files that other stories create"
)

#: The parenthesis that sets the package's own name outside ``module``
#: (the fix-story-kind-words-5-C1-2 finding): a strict reader took
#: `a package importable as `tally`` for a module a contract states, the
#: writer left the name out of the import step 2 asks for, and the
#: reviewer raised a blocking finding on a correct scaffold criterion.
#: Said once on each of the two lines, in the same words.
SHARED_LAYOUT = (
    "(the package the manifest declares, by the name the test command "
    "imports, is the layout's)"
)


def round_rows(anchor: str, repro: str, owner: str, depends_on: str,
               contracts: str):
    """The round's sentences, one entry a sentence on the line its marker
    names, each whole from its first word to its separator. A word that
    names a product fact is the value the caller read from the product."""
    return (
        # decompose.md step 2: no epic of rules alone -- the exception the
        # leg's CAP-004 rode through (ORCH-723).
        (
            DECOMP_STEP2,
            "no epic holds rules alone: a capability whose every contract "
            "states " + SHARED_RULE_CORE + " gets no epic, and step 3 gives "
            "its contracts to those stories;",
        ),
        # decompose.md step 2, its end: what a readiness chore's title
        # names (ORCH-724).
        (
            DECOMP_STEP2,
            "A readiness chore's title names the layout, the manifest or "
            "the first run of a configured command; it names no "
            + SHARED_NAMES_NO + ".",
        ),
        # decompose.md step 3: the ruled sentence, the fourth round's
        # `several functions` kept in its parenthesis (ORCH-723).
        (
            DECOMP_STEP3,
            SHARED_RULE + " (an error rule, an input rule, a naming rule; "
            "any contract that holds for several functions) goes to each "
            "of those stories for its own surface and to no story "
            + SHARED_OWN + ";",
        ),
        # story.md step 1, its end: the same rule for the writer, then what
        # a readiness chore's criterion names (ORCH-723, ORCH-724); the
        # parenthesis sets the package's own name outside `module`
        # (fix-story-kind-words-5-C1-2).
        (
            STORY_STEP1,
            "No story is a rule alone: " + SHARED_RULE + " goes to each of "
            "those stories for its own surface and to no story " + SHARED_OWN
            + ".",
        ),
        (
            STORY_STEP1,
            "A readiness chore's criterion names the layout, the manifest "
            "or the first run of a configured command; it names no "
            + SHARED_NAMES_NO + " " + SHARED_LAYOUT + ".",
        ),
        # review-stories.md step 3: the three shapes of the blocking
        # finding, the owner from step 5, whatever the stories declare
        # (ORCH-723, ORCH-724); the parenthesis here too (C1-2).
        (
            REVIEW_STEP3,
            "A story of a rule alone (" + SHARED_RULE + ", given a story "
            + SHARED_OWN + "), " + SHARED_NEEDS + ", or a story of a later "
            "wave, is to deliver, and a readiness chore's criterion that "
            "names a " + SHARED_NAMES_NO + " " + SHARED_LAYOUT + " are "
            "blocking findings, `owner` `" + owner + "`, whatever `"
            + depends_on + "` declares.",
        ),
        # review-stories.md step 5: what a plan-level finding cites -- the
        # plan's own evidence, quoted (ORCH-722 part (2)).
        (
            REVIEW_STEP5,
            "`" + anchor + "`, or `" + repro + "`, when critical or high: "
            "for the plan-level clauses of step 3 (the order within a "
            "wave; " + SHARED_NEEDS + " is to deliver; a contract cut "
            "across stories) the `" + repro + "` is the plan's own "
            "evidence, quoted: the two stories' lines that show it (`"
            + depends_on + "`, `" + contracts + "`, the criterion) and, "
            "where the task gives it, the wave as scheduled.",
        ),
    )


#: Sentinel values for the class test: unlike every shipped value, so a
#: row that still carries one proves a fact was retyped.
SENTINELS = ("SF-R5-A", "RP-R5-B", "OW-R5-C", "DP-R5-D", "CT-R5-E")


def _line(path: Path, marker: str) -> str:
    """The one line of the method file that begins with ``marker``."""
    lines = [
        line
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.startswith(marker)
    ]
    assert len(lines) == 1, (path.name, marker, len(lines))
    return lines[0]


def _folded(marker: str) -> str:
    return " ".join(_line(MARKER_LINES[marker], marker).split())


def _finding_keys() -> tuple[str, str]:
    """The two finding keys the round's step-5 sentence names, read off the
    step-5 line itself: the backticked names before `, when critical or
    high`. Nothing is counted here and no table is walked in search of
    them -- the schema holds them by membership, in the test that names
    it (ORCH-69: a later unit may add an optional property)."""
    line = _line(REVIEW_MD, REVIEW_STEP5)
    match = re.search(
        r"`([a-z_]+)`, or `([a-z_]+)`, when critical or high", line
    )
    assert match, line
    return match.group(1), match.group(2)


def _story_keys() -> tuple[str, str]:
    """The two story keys the step-5 sentence names, read off its own
    parenthesis -- ``(`depends_on`, `contracts`, the criterion)`` -- not
    counted out of the skeleton's frontmatter: the skeleton holds them by
    membership, in the test that names it (ORCH-69: a later unit may add
    a frontmatter key)."""
    line = _line(REVIEW_MD, REVIEW_STEP5)
    match = re.search(r"\(`([a-z_]+)`, `([a-z_]+)`, the criterion\)", line)
    assert match, line
    return match.group(1), match.group(2)


def _review_owner() -> str:
    """The owner the method's own step 5 lists, read as the older lint
    reads it: off the step-5 line, never retyped here."""
    lines = [
        line
        for line in REVIEW_MD.read_text(encoding="utf-8").splitlines()
        if line.startswith(REVIEW_STEP5)
    ]
    assert len(lines) == 1, lines
    match = re.search(r"`owner` `([a-z-]+)`", lines[0])
    assert match, lines[0]
    return match.group(1)


@lru_cache(maxsize=1)
def product_facts() -> tuple[str, str, str, str, str]:
    """The five values the rows interpolate -- the two finding keys, the
    owner, the two story keys -- resolved INSIDE the tests, never at
    import: at import a failure is a collection error for the whole
    pytest session, here it is one test's red. Cached: one resolution a
    pytest run."""
    anchor, repro = _finding_keys()
    owner = _review_owner()
    depends_on, contracts = _story_keys()
    return anchor, repro, owner, depends_on, contracts


@lru_cache(maxsize=1)
def resolved_rows() -> dict[str, tuple[str, ...]]:
    """The round's rows, built once from the values read from the product,
    grouped by the marker of the line each stands on."""
    rows: dict[str, list[str]] = {}
    for marker, sentence in round_rows(*product_facts()):
        rows.setdefault(marker, []).append(sentence)
    return {marker: tuple(sentences) for marker, sentences in rows.items()}


MARKER_LINES = {
    STORY_STEP1: STORY_MD,
    REVIEW_STEP3: REVIEW_MD,
    REVIEW_STEP5: REVIEW_MD,
    DECOMP_STEP2: DECOMP_MD,
    DECOMP_STEP3: DECOMP_MD,
}


@pytest.mark.parametrize("marker", ROUND_MARKERS)
def test_every_round5_sentence_stands_whole(marker: str):
    """Every sentence the round added stands whole, exactly once, on its
    line's folded text -- held from its first word to its separator,
    whichever of its words a later pass would drop or soften."""
    sentences = resolved_rows()[marker]
    assert sentences, marker
    folded = _folded(marker)
    for sentence in sentences:
        assert folded.count(sentence) == 1, (sentence, folded)


@pytest.mark.parametrize("marker", ROUND_MARKERS)
def test_round5_sentences_are_held_by_every_word(marker: str):
    """The table's guard: for every sentence, an inner word dropped from an
    in-memory copy of the line leaves the sentence standing nowhere -- the
    sentence is held by all of its words."""
    line = _folded(marker)
    for sentence in resolved_rows()[marker]:
        words = sentence.split()
        assert len(words) >= 3, sentence
        for i in range(1, len(words) - 1):
            dropped = " ".join(words[:i] + words[i + 1:])
            mutated = " ".join(line.replace(sentence, dropped, 1).split())
            assert sentence not in mutated, (words[i], sentence)


def test_the_shared_phrases_are_said_by_the_three_methods():
    """The three methods say the same thing in the same words: each shared
    phrase stands once on each line the round's tie names, so no method
    can soften the rule the other two state -- and the parenthesis of the
    C1-2 finding stands once on each of its two lines, in the same
    words."""
    decomp2 = _folded(DECOMP_STEP2)
    decomp3 = _folded(DECOMP_STEP3)
    story1 = _folded(STORY_STEP1)
    review3 = _folded(REVIEW_STEP3)
    review5 = _folded(REVIEW_STEP5)
    for phrase in (SHARED_RULE, SHARED_OWN):
        assert decomp3.count(phrase) == 1, (phrase, decomp3)
        assert story1.count(phrase) == 1, (phrase, story1)
        assert review3.count(phrase) == 1, (phrase, review3)
    assert decomp2.count(SHARED_NAMES_NO) == 1, decomp2
    assert story1.count(SHARED_NAMES_NO) == 1, story1
    assert review3.count(SHARED_NAMES_NO) == 1, review3
    assert decomp2.count(SHARED_RULE_CORE) == 1, decomp2
    assert review3.count(SHARED_NEEDS) == 1, review3
    assert review5.count(SHARED_NEEDS) == 1, review5
    assert story1.count(SHARED_LAYOUT) == 1, story1
    assert review3.count(SHARED_LAYOUT) == 1, review3


def test_the_step5_sentence_lists_clauses_that_stand_on_step3():
    """ORCH-722 part (2): the three plan-level clauses the step-5 sentence
    lists are the step-3 line's own clauses -- the order within a wave,
    the criterion that needs a dependent story's delivery, and the
    contract the plan cut across stories -- each standing on the line the
    sentence cites, so the sentence's list cannot drift from step 3."""
    review3 = _folded(REVIEW_STEP3)
    review5 = _folded(REVIEW_STEP5)
    assert review5.count("for the plan-level clauses of step 3") == 1, review5
    assert review3.count(
        "two stories of one wave that write the same files with no order "
        "declared between them"
    ) == 1, review3
    assert review3.count(SHARED_NEEDS) == 1, review3
    assert review3.count("a clause in scope that no criterion covers") == 1, (
        review3
    )


def test_the_step5_sentence_names_no_number():
    """The bound of the reproduction key is the schema's ``maxLength``,
    read: no row spells the figure the schema sets, so a change of the
    schema's bound is no edit of the method or of this lint."""
    _, repro, _, _, _ = product_facts()
    properties = json.loads(
        FINDING_SCHEMA.read_text(encoding="utf-8")
    )["properties"]
    bound = properties[repro]["maxLength"]
    assert isinstance(bound, int), properties
    for sentences in resolved_rows().values():
        for sentence in sentences:
            assert str(bound) not in sentence, (bound, sentence)


def test_the_finding_keys_hold_by_membership_in_the_schema():
    """Each finding key the step-5 line names is a string property of the
    shipped schema whose description ends ``empty if none``, and the
    second carries the schema's integer ``maxLength``. Held by membership,
    never by a count: a later unit's optional property ('waiver', say) is
    no red here and no collection error -- ORCH-69's rule."""
    anchor, repro = _finding_keys()
    properties = json.loads(
        FINDING_SCHEMA.read_text(encoding="utf-8")
    )["properties"]
    for key in (anchor, repro):
        assert key in properties, (key, sorted(properties))
        row = properties[key]
        assert row.get("type") == "string", row
        assert str(row.get("description", "")).rstrip(".").endswith(
            "empty if none"
        ), row
    bound = properties[repro].get("maxLength")
    assert isinstance(bound, int), properties[repro]


def test_the_story_keys_hold_by_membership_in_the_story_skeleton():
    """Each story key the step-5 parenthesis names is a frontmatter key of
    the shipped story skeleton. Held by membership, never by a count: a
    later unit's frontmatter key ('blocked_on', say) is no red here and
    no collection error -- ORCH-69's rule."""
    depends_on, contracts = _story_keys()
    text = STORY_TEMPLATE.read_text(encoding="utf-8")
    fence = text.split("---")
    head = fence[1] if len(fence) > 2 else ""
    keys = {
        line.split(":", 1)[0].strip()
        for line in head.splitlines()
        if ":" in line
    }
    assert depends_on in keys, sorted(keys)
    assert contracts in keys, sorted(keys)


def test_no_round5_row_retypes_a_product_fact():
    """The class of fix-story-kind-words-4-C2-1 closed at birth: the rows
    built with sentinel values carry no shipped value between backticks --
    every word that names a product fact came from the product, none was
    retyped into a row."""
    facts = tuple("`" + value + "`" for value in product_facts())
    for _, sentence in round_rows(*SENTINELS):
        for fact in facts:
            assert fact not in sentence, (fact, sentence)
