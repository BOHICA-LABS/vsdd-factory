"""ORCH-532 (fix-story-kind-words-1) and its second round on the unit as
joined (ORCH-545, ORCH-559, ORCH-535, ORCH-536): the two method lines say
what a story's kind is for, and what a criterion may ask.

In rehearse-u-green-1 the plan's outline wrote the three stories of the
library's three functions with ``kind: facade`` -- a kind whose shipped row
has no tests stage and no red gate -- every gate passed, and the first
story ended in a blocked decision with no road but descope, because no
method tells the story-writer or the reviewer what a kind is for. The
first round made two lines say it:

- ``methods/story.md``, step 3 (the ``3. Check:`` line): the kind is the
  work's, not the shape of the code; the kinds with a tests stage are
  named; ``facade`` is only a fake of an external service, built from a
  recording the story names by its path, and a module that gathers or
  re-exports the product's own functions is no facade; ``docs``, ``chore``
  and ``harness`` are the other kinds with no tests stage; and a readiness
  chore keeps its own kind however its criteria cite contracts.
- ``methods/review-stories.md``, step 2 (the ``2. Per story:`` line): what
  ``fits`` means, the facade's two things, and a kind that does not fit is
  a blocking finding owned by the story-writer; the same readiness-chore
  guard, on the reviewer's line too, so neither agent reads the
  kind-is-the-work's rule as a ban on a readiness chore's contract
  citation (round 2, finding fix-story-kind-words-C1-1).

The second round adds, on the joined tree (b7cb9ab1 on b5447b49): to
``methods/story.md`` step 2 the stages sentence, the commands sentence and
the readiness-chore sentence; to its step 3 the within-kinds check clause
and the one-fix-story clause; to ``methods/review-stories.md`` step 2 the
reading of each criterion against the stages of the story's kind and the
project's configured commands; to its step 3 the across-the-plan clause.
Three real greenfield legs died at their first story, a scaffold chore
whose criteria asked for a README its builder may not write and an
installation no configured command decides; a bug-fix leg's harness chore
was written against the behaviour the fix delivers a wave later.

The byte pins of the first round are gone by the orchestrating session's
ruling (ORCH-557): as standing tests they failed every later change of
either method file by anyone. What this file holds of the two method files
is the four changed lines themselves, the sentences and clauses named
below, and the loader-backed checks; no assertion of the first round is
removed or weakened.

The round's confirmation (fix-story-kind-words-r2-confirm) left three
findings, and this pass answers them: the install clause of the commands
sentence and the review's step-2 clause had no failing test of their own,
three sentences stood held by their first words only, and two readings of
story.md step 2 remained. Here the commands sentence and the review clause
are held whole (the commands sentence from its first word through the
scaffold chore's tail; the review clause from the file-no-stage-writes
words through the blocking finding's owner, read out of the method's step
5, standing before the kind-fits clause), the demo, readiness and across
sentences are held word for word to their tails, and story.md step 2 ties
the chore's list to the chore's method and narrows the commands sentence
to results a configured command measures (C1-1). The cases for those two
new wordings were written red before the words changed.

The sentences' lists are never retyped here: they are read out of the
changed lines and held, both directions, against the shipped
``[[story-kind]]`` rows of ``py/vsdd/policy/artifacts.toml``, the shipped
wall rows of ``py/vsdd/policy/walls.toml`` and the docs class of
``py/vsdd/policy/classes.toml`` through the loader the landed policy tests
use (``vsdd.policy.load``), and the configuration key is held against the
design's table of configuration keys through ``design_path`` -- so a row
that changes turns these tests red until the sentence follows.

Written red on the base (commit 613727d9d6c02352d58cf2dd553b58f55d80be2a,
2026-12-05) before the change: the three sentence tests failed there, the
step-5 control and the frame pins were green. The second round's cases
were written red on the joined tree before its method words changed.

The third round (ORCH-568, ORCH-577 (3), ORCH-586 (a) and (b)) makes the
story's step 3 ask for every clause of every contract the story lists --
except a contract's `Preconditions`, the one skeleton heading no line
names: a precondition bounds the other clauses and no criterion carries it
alone -- and makes the review's step 3 write one `coverage` entry a
contract, beside the stories' the script already counts, so a pass that
says ``checked`` has read every clause and a later pass verifies claims
instead of finding the next gap; both lines then say which kind a
readiness chore is (a `chore` of `E-0` one a lack, its `impl_method` the
lack's method of ``vsdd.gates.planlib.READINESS``) and that `harness` is
the verifier's kind, never the test harness's; and the story's check and
the review's step 2 hold each file a criterion names to a class the
project's ``paths`` hold. The cases below were written red on the tree as
the second round left it (18ad8d6a) before the three method lines changed.

The round's confirmation left the class of ORCH-545 (6) open once more, now
as fix-story-kind-words-r3-C1-1: the rounds' sentences stood held by chosen
pieces, so fourteen word-level breaks inside the sentences each left the
file green. This pass closes the class by approach, not by cases: one
table, ``UNIT_CLAUSES``, holds every clause the unit's three rounds wrote
on the four step lines, each whole from its first word to its separator; one
parametrized test asserts each clause once on its folded line; and a second
test mutates the line in memory, an inner word of a clause at a time, and
asserts the clause no longer stands. The round's sentences are held whole
(from 'each clause of each contract the story lists' through 'stands in
each function's own story'; from 'counted contract by contract:' through
'or the key of the finding where none does'; from 'that kind is `chore`:'
through '`ci` for the CI)'; from '(the kind `chore`' through
'`owner` `story-writer`)'), the readiness-kind test reads the kind off the
lines instead of retyping it, and ORCH-586's paths clause is reworded to
'held by a `paths` class of the configuration (no manifest where
`paths.manifests` is empty)' with r3-C1-2's '(a readiness chore names it)'
beside the carrier clause. These cases were written red before the two
method wordings changed.
"""

from __future__ import annotations

import json
import pytest
import re
import tomllib
from pathlib import Path

from tests.design import design_path
from vsdd import policy
from vsdd.gates import planlib

NEXT = Path(__file__).resolve().parents[2]
METHODS = NEXT / "plugins" / "vsdd-factory" / "methods"

STORY_MD = METHODS / "story.md"
REVIEW_MD = METHODS / "review-stories.md"
REPO_SETUP_MD = METHODS / "repo-setup.md"

#: The lines of the two files the two rounds changed; each is held by the
#: tests below, word for word where the words are the rounds'.
STORY_STEP2 = "2. `### AC-<N>"
STORY_STEP3 = "3. Check:"
REVIEW_STEP2 = "2. Per story:"
REVIEW_STEP3 = "3. Across the plan:"
REVIEW_STEP5 = "5. Shape each finding:"
REPO_WHEN = "The `implement` step of a chore story."

#: The readiness-chore guard, the same words on both lines: a readiness
#: chore keeps its own kind however its criteria cite contracts, so neither
#: the story-writer nor the reviewer reads the kind-is-the-work's rule as a
#: ban on a readiness chore's contract citation (its heading form asks a
#: contract id of every criterion).
READINESS_GUARD = (
    "a readiness chore keeps its own kind however its criteria cite contracts"
)

#: Step 5 of the story method lists the kind words; this round changes no
#: letter of that line.
STEP5_MARKER = "5. A new file starts"
KIND_WORDS_CLAUSE = re.compile(r"The story's `kind` is one word of: ([^;.]+)")


def _kinds() -> dict[str, dict]:
    """The shipped [[story-kind]] rows, by id, through the plugin's loader."""
    rows = policy.load("artifacts")["story-kind"]
    return {row["id"]: row for row in rows}


def _line(path: Path, marker: str) -> str:
    """The one line of the method file that begins with ``marker``."""
    lines = [
        line for line in path.read_text(encoding="utf-8").splitlines()
        if line.startswith(marker)
    ]
    assert len(lines) == 1, (path.name, marker, len(lines))
    return lines[0]


def _kind_words(zone: str, kinds: set[str]) -> set[str]:
    """The kind ids a clause names in backticks."""
    return set(re.findall(r"`([a-z][a-z-]+)`", zone)) & kinds


def _wall_write_classes(agent: str) -> set[str]:
    """The write classes the shipped wall row of ``agent`` grants (the
    class of a grant is the part before a ``:`` suffix, as in
    ``source:create@repo-setup``)."""
    walls = policy.load("walls")
    row = walls["vsdd-factory:" + agent]
    return {grant.split(":", 1)[0] for grant in row.get("write", [])}


def _kinds_whose_implementer_writes(write_class: str) -> set[str]:
    """The story kinds whose shipped implement agent's wall row grants
    ``write_class``: the set goes with the shipped rows in both
    directions, so a second builder granted the class, or the kind's row
    given another agent, changes it."""
    return {
        kind
        for kind, row in _kinds().items()
        if write_class in _wall_write_classes(row["implement_agent"])
    }


def _story_clauses() -> tuple[str, str, str]:
    """The step-3 line's three clauses this round adds, each exactly one:
    the kind-is-the-work's clause (holding the kinds with a tests stage),
    the facade clause, and the other-kinds-without-a-tests-stage clause."""
    line = _line(STORY_MD, STORY_STEP3)
    clauses = line.split(";")
    has = [c for c in clauses if "the kind is the work's" in c]
    assert len(has) == 1, (line, has)
    assert "the kinds with a tests stage" in has[0], has[0]
    facade = [c for c in clauses if "`facade` is only a fake" in c]
    assert len(facade) == 1, (line, facade)
    others = [c for c in clauses if "are the other kinds with no tests stage" in c]
    assert len(others) == 1, (line, others)
    return has[0], facade[0], others[0]


def test_step3_kinds_match_the_shipped_rows():
    """(i) Both directions: the kinds the step-3 sentence gives a tests
    stage are exactly the shipped rows with a non-empty ``tests_agent``,
    and the kinds it gives no tests stage are exactly the rows whose
    ``tests_agent`` is empty -- so a kind added to the table, or a row
    that gains or loses its tests stage, turns this red until the
    sentence follows."""
    rows = _kinds()
    has, facade, others = _story_clauses()
    has_named = _kind_words(has, set(rows))
    none_named = _kind_words(facade, set(rows)) | _kind_words(others, set(rows))
    table_has = {kind for kind, row in rows.items() if row["tests_agent"]}
    table_none = set(rows) - table_has
    assert has_named == table_has, (sorted(has_named), sorted(table_has))
    assert none_named == table_none, (sorted(none_named), sorted(table_none))
    assert not (has_named & none_named), (sorted(has_named), sorted(none_named))


def test_step3_says_what_a_facade_is():
    """(ii) The step-3 sentence carries the facade's meaning, on the one
    line: only a fake of an external service, built from a recording the
    story names by its path, and no facade is a module that gathers or
    re-exports the product's own functions."""
    has, facade, _others = _story_clauses()
    assert has, has
    folded = " ".join(facade.split())
    assert "`facade` is only a fake of an external service the product calls" in folded
    assert "built from a recording the story names by its path" in folded
    assert (
        "a module that gathers or re-exports the product's own functions "
        "is no facade"
    ) in folded


def test_step3_keeps_a_readiness_chore_its_kind():
    """The step-3 line holds the readiness-chore guard, once: a readiness
    chore keeps its own kind however its criteria cite contracts -- the
    words that keep the kind-is-the-work's rule from being read as a ban
    on a readiness chore's contract citation (whose heading form asks a
    contract id of every criterion)."""
    line = _line(STORY_MD, STORY_STEP3)
    folded = " ".join(line.split())
    assert folded.count(READINESS_GUARD) == 1, folded


def test_review_step2_says_what_fits_means():
    """(iii) Step 2 of the review method says what ``fits`` means: the
    kinds with a tests stage are named, a facade story names its external
    service and the path of its recording, the readiness-chore guard keeps
    a chore's own kind however its criteria cite contracts, and a kind
    that does not fit is a blocking finding owned by the story-writer, in
    the method's own finding words and no others."""
    rows = _kinds()
    line = _line(REVIEW_MD, REVIEW_STEP2)
    folded = " ".join(line.split())
    assert "the story's kind fits its work" in folded, folded
    head = folded.split("the story's kind fits its work", 1)[1]
    head = head.split("one story's size", 1)[0]
    assert (
        "a story whose criteria a test of the product's behaviour decides "
        "has a kind with a tests stage"
    ) in head, head
    assert (
        "a `facade` story names the external service it fakes and the path "
        "of its recording"
    ) in head, head
    assert READINESS_GUARD in head, head
    assert "a kind that does not fit is a blocking finding" in head, head
    assert "`owner` `story-writer`" in head, head
    named = _kind_words(head, set(rows))
    table_has = {kind for kind, row in rows.items() if row["tests_agent"]}
    assert named & table_has == table_has, (sorted(named), sorted(table_has))


def test_step5_kind_words_equal_the_shipped_rows():
    """(iv) The control that holds on the base too: every word of step 5's
    kind list is a row of the shipped table, and every row is in the list
    (measured on 613727d9, 2026-12-05: seven words, seven rows)."""
    line = _line(STORY_MD, STEP5_MARKER)
    match = KIND_WORDS_CLAUSE.search(line)
    assert match, line
    listed = {word.strip() for word in match.group(1).split(",")}
    assert listed == set(_kinds()), (sorted(listed), sorted(_kinds()))


# ---- the second round (ORCH-545, ORCH-559, ORCH-535, ORCH-536) -------------

DOC_SENTENCE = (
    "A criterion asks only for what a stage of the story's kind writes:"
)
COMMANDS_SENTENCE = (
    "It asks for no result no configured command measures "
    "(`commands` of `vsdd -C <project dir> config --json`):"
)
#: The commands sentence whole (ORCH-559, as narrowed by C1-1): from its
#: first word through the scaffold chore's tail, standing once.
COMMANDS_SENTENCE_WHOLE = (
    "It asks for no result no configured command measures "
    "(`commands` of `vsdd -C <project dir> config --json`): where `build` "
    "is empty no criterion says the product builds, installs or is "
    "published, and a scaffold chore asks for the layout, the manifest's "
    "keys where `paths.manifests` names a manifest, and an import the test "
    "command runs."
)
READINESS_HEAD = (
    "A readiness chore's criteria say what the tool does on the tree as "
    "it stands"
)
READINESS_TAIL = "never behaviour that a story of the cycle delivers."
#: The readiness sentence's parenthesis, item for item: the three things
#: are the design's own (methods/toolchain.md step 4, methods/repo-setup.md
#: step 3, methods/ci.md step 2), so an item out turns the sentence test
#: red (ORCH-545 (6)).
READINESS_PAREN = (
    "(the test command runs the project's tests and fails when one fails; "
    "its report is written where the configuration names it; the pipeline "
    "runs the configured commands)"
)
READINESS_SENTENCE_WHOLE = (
    READINESS_HEAD + " " + READINESS_PAREN + ", " + READINESS_TAIL
)
DEMO_SENTENCE = (
    "The frontmatter key `demo` is `true` only when a criterion is seen "
    "in the running product"
)
#: The demo sentence whole, through its tail: the first round's words stand
#: as they were (ORCH-545 (6)).
DEMO_SENTENCE_WHOLE = (
    DEMO_SENTENCE + " (a screen, an endpoint, the output of a command of a "
    "product that `[commands] run` starts); for a library or a tool with "
    "nothing to start it is `false`, and the tool shows the criteria by "
    "their tests."
)
STAGES_CHECK_CLAUSE = (
    "each criterion headed and within its kind's stages and the configured "
    "commands, as step 2 says"
)
ONE_FIX_STORY_CLAUSE = (
    "a bug is one `fix` story with a regression-test criterion, never a "
    "story of the code and a story of its tests; no story holds only tests "
    "of what a story it depends on delivers: an invariant found untested "
    "goes into the story that delivers it"
)
REVIEW_STAGES_HEAD = (
    "and read against the stages of the story's kind and the project's "
    "configured commands:"
)
REVIEW_COMMANDS_TAIL = "or that no configured command decides"
#: The review step-2 clause's own parenthesis, whole: the build-or-an-
#: installation fault named with the key it turns on (ORCH-559).
REVIEW_INSTALL_PAREN = (
    "(a build or an installation where `[commands] build` is empty)"
)
ACROSS_CLAUSE = (
    "each story read against the stories it depends on: one whose criteria "
    "they already deliver, or whose criteria are only tests of what they "
    "deliver, and a chore criterion that needs a later story's change, are "
    "blocking findings, `owner` `story-writer`"
)
ACROSS_TAIL = (
    ": the same behaviour in two stories is the question, not a file clash."
)


def _folded(path: Path, marker: str) -> str:
    return " ".join(_line(path, marker).split())


def test_step2_sentences_stand_once():
    """(1) Each sentence the round puts on story.md step 2 stands on that
    line exactly once -- the commands sentence from its first word through
    the scaffold chore's tail, the readiness sentence with its parenthesis
    item for item, the demo sentence through its tail -- and the demo
    sentence of the first round stands as before (ORCH-559; ORCH-545 (6))."""
    folded = _folded(STORY_MD, STORY_STEP2)
    for sentence in (
        DOC_SENTENCE,
        COMMANDS_SENTENCE,
        COMMANDS_SENTENCE_WHOLE,
        READINESS_HEAD,
        READINESS_SENTENCE_WHOLE,
        DEMO_SENTENCE,
        DEMO_SENTENCE_WHOLE,
    ):
        assert folded.count(sentence) == 1, (sentence, folded)


def test_step2_documentation_kind_is_the_writer_of_docs():
    """(2) The kind the stages sentence gives documentation to is the kind
    whose shipped implement agent's wall row grants the write class
    ``docs`` -- both directions: a second builder granted ``docs``, or the
    docs row given another agent, turns this red until the sentence
    follows."""
    folded = _folded(STORY_MD, STORY_STEP2)
    match = re.search(
        r"documentation \(a README, any file of `paths\.docs`\) "
        r"is a `([a-z-]+)` story's",
        folded,
    )
    assert match, folded
    named = {match.group(1)}
    assert named <= set(_kinds()), (named, sorted(_kinds()))
    writers = _kinds_whose_implementer_writes("docs")
    assert writers == named, (sorted(writers), sorted(named))


def test_step2_tests_kinds_are_the_rows_with_a_tests_agent():
    """(3) The kinds the stages sentence gives tests of the product's
    behaviour to are exactly the shipped rows with a tests agent."""
    folded = _folded(STORY_MD, STORY_STEP2)
    match = re.search(
        r"tests of the product's behaviour are a `([a-z-]+)`, "
        r"`([a-z-]+)` or `([a-z-]+)` story's",
        folded,
    )
    assert match, folded
    named = set(match.groups())
    rows = _kinds()
    table_has = {kind for kind, row in rows.items() if row["tests_agent"]}
    assert named == table_has, (sorted(named), sorted(table_has))


def test_step2_chore_criteria_are_the_setup_items_of_repo_setup():
    """(4) The five things the stages sentence calls a chore's criteria
    are the list of methods/repo-setup.md's When line, read out of that
    method, in its order -- never retyped here. The list is read from the
    parentheses that tie it to the chore's method, after the scaffold's
    possessive (C1-1; the fourth round names the scaffold's list): an
    item's `where ...` qualifier is read past, its head noun compared."""
    folded = _folded(STORY_MD, STORY_STEP2)
    match = re.search(
        r"by the chore's method \(the scaffold's, by methods/repo-setup\.md:"
        r" (.*?)\)\.",
        folded,
    )
    assert match, folded
    wrote = [
        re.sub(r"^the ", "", item.strip()).lower().split(" where")[0]
        for item in match.group(1).split(",")
    ]
    when = _line(REPO_SETUP_MD, REPO_WHEN)
    marker = "run and pass: "
    assert marker in when, when
    tail = when.split(marker, 1)[1].rstrip(".")
    setup = [item.strip().lower() for item in tail.split(",")]
    assert wrote == setup, (wrote, setup)


def test_step2_chore_list_ties_to_the_chores_method():
    """(4b) The chore's list stands beside the name of the method whose
    When line the list is read from, after the scaffold's possessive the
    fourth round put before it (C1-1: an observability or toolchain
    chore's criteria are its own method's, not this list)."""
    folded = _folded(STORY_MD, STORY_STEP2)
    match = re.search(
        r"sets up by the chore's method \(the scaffold's, by ([^():]+): ",
        folded,
    )
    assert match, folded
    named = match.group(1)
    assert named == "methods/" + REPO_SETUP_MD.name, (named, REPO_SETUP_MD)


def test_step2_paths_docs_is_the_docs_class_from_config():
    """(5) The configuration key the stages sentence names for
    documentation is the docs class's ``from_config`` of the shipped
    classes table."""
    classes = policy.load("classes")
    docs_from_config = classes["docs"]["from_config"]
    assert docs_from_config, classes["docs"]
    folded = _folded(STORY_MD, STORY_STEP2)
    named = set(re.findall(r"any file of `([a-z.]+)`", folded))
    assert named == {docs_from_config}, (sorted(named), docs_from_config)


def test_step2_commands_sentence_names_a_shipped_command_key():
    """(6) The key the commands sentence names after ``where`` is a key of
    ``commands`` in the shipped table of configuration keys (the design's
    table through ``design_path``; the plugin ships no copy of its own),
    and the review line names the same key under ``[commands]``."""
    table = tomllib.loads(
        design_path("tables/config-keys.toml").read_text(encoding="utf-8")
    )
    command_keys = {
        row["key"].split(".", 1)[1]
        for row in table["config_key"]
        if row["key"].startswith("commands.")
    }
    story = _folded(STORY_MD, STORY_STEP2)
    review = _folded(REVIEW_MD, REVIEW_STEP2)
    match = re.search(r"where `([a-z_]+)` is empty", story)
    assert match, story
    key = match.group(1)
    assert key in command_keys, (key, sorted(command_keys))
    assert f"`[commands] {key}`" in review, review
    assert story.count(COMMANDS_SENTENCE) == 1, story
    assert review.count(REVIEW_COMMANDS_TAIL) == 1, review


def test_step2_readiness_chore_sentence_and_the_two_guards():
    """(7) The readiness-chore sentence stands on story.md step 2 exactly
    once, whole, its parenthesis item for item, and says what the tool
    does on the tree as it stands, never behaviour a story of the cycle
    delivers; the first round's guard still stands once on each of its
    two lines (ORCH-545 (6): a dropped parenthesis item turns this red)."""
    story2 = _folded(STORY_MD, STORY_STEP2)
    assert story2.count(READINESS_SENTENCE_WHOLE) == 1, story2
    assert story2.count(READINESS_TAIL) == 1, story2
    story3 = _folded(STORY_MD, STORY_STEP3)
    review2 = _folded(REVIEW_MD, REVIEW_STEP2)
    assert story3.count(READINESS_GUARD) == 1, story3
    assert review2.count(READINESS_GUARD) == 1, review2


def test_step3_checks_criteria_within_the_kinds_stages():
    """(8) Step 3's check holds each criterion within its kind's stages
    and the configured commands, as step 2 says, exactly once."""
    folded = _folded(STORY_MD, STORY_STEP3)
    assert folded.count(STAGES_CHECK_CLAUSE) == 1, folded


def test_step3_one_fix_story_clause():
    """(9) Step 3 keeps the one-fix-story clause, the regression-test
    criterion beside it, and the shipped fix row's note holds the
    regression test the clause asks the story to carry."""
    folded = _folded(STORY_MD, STORY_STEP3)
    assert folded.count(ONE_FIX_STORY_CLAUSE) == 1, folded
    rows = _kinds()
    assert "regression test" in rows["fix"]["note"], rows["fix"]["note"]
    assert "regression-test criterion" in folded, folded


def test_review_step2_reads_criteria_against_the_stages():
    """(10) The review line reads each criterion against the stages of the
    story's kind and the project's configured commands; its parenthesis
    names the same kind for documentation as the story line does, and says
    'a kind with no tests stage'."""
    folded = _folded(REVIEW_MD, REVIEW_STEP2)
    assert folded.count(REVIEW_STAGES_HEAD) == 1, folded
    match = re.search(r"documentation outside a `([a-z-]+)` story", folded)
    assert match, folded
    writers = _kinds_whose_implementer_writes("docs")
    assert writers == {match.group(1)}, (sorted(writers), match.group(1))
    assert "a kind with no tests stage" in folded, folded
    assert REVIEW_COMMANDS_TAIL in folded, folded
    assert folded.count(REVIEW_INSTALL_PAREN) == 1, folded


def test_review_step2_new_clause_is_one_span():
    """(10b) The review's new step-2 clause stands as one span, from the
    file-no-stage-writes words through the blocking finding it names with
    the owner the method's step 5 lists, before the kind-fits clause
    (ORCH-545 (5): the clause's owner turned to another, its blocking
    finding turned advisory, or its file-no-stage-writes words dropped,
    each turns this red; the owner is read out of step 5, not off the
    line by its presence alone)."""
    step5 = _line(REVIEW_MD, REVIEW_STEP5)
    match = re.search(r"`owner` `([a-z-]+)`", step5)
    assert match, step5
    owner = match.group(1)
    folded = _folded(REVIEW_MD, REVIEW_STEP2)
    start = folded.find("a criterion that asks for a file no stage of the kind writes")
    assert start != -1, folded
    end_marker = f"is a blocking finding, `owner` `{owner}`"
    end = folded.find(end_marker, start)
    assert end != -1, (end_marker, folded)
    span = folded[start : end + len(end_marker)]
    kind_fits = folded.find("; the story's kind fits its work")
    assert kind_fits != -1, folded
    assert kind_fits > end, (span, folded[kind_fits:])
    assert "; the story's kind fits its work" not in span, span
    assert "documentation outside a `docs` story" in span, span
    assert "a kind with no tests stage" in span, span
    assert REVIEW_COMMANDS_TAIL in span, span
    assert REVIEW_INSTALL_PAREN in span, span


def test_review_step3_across_the_plan_clause():
    """(11) The across-the-plan clause stands on review-stories.md step 3
    exactly once, with the blocking finding and its owner, through its
    tail: the same behaviour in two stories is the question, not a file
    clash (ORCH-545 (6))."""
    folded = _folded(REVIEW_MD, REVIEW_STEP3)
    assert folded.count(ACROSS_CLAUSE) == 1, folded
    assert folded.count(ACROSS_CLAUSE + ACROSS_TAIL) == 1, folded
    assert "a chore criterion that needs a later story's change" in folded


def test_review_owner_is_the_step5_owner():
    """(12) The owner the review's new clauses name is the owner the
    method's own step 5 lists for a finding."""
    step5 = _line(REVIEW_MD, REVIEW_STEP5)
    match = re.search(r"`owner` `([a-z-]+)`", step5)
    assert match, step5
    owner = match.group(1)
    for marker in (REVIEW_STEP2, REVIEW_STEP3):
        folded = _folded(REVIEW_MD, marker)
        assert f"`owner` `{owner}`" in folded, (marker, owner, folded)


# ---- the third round (ORCH-568, ORCH-577 (3), ORCH-586 (a),(b)) -------------

CONTRACT_TEMPLATE = METHODS.parent / "templates" / "contract.md"
DECOMPOSE_MD = METHODS / "decompose.md"
DECOMPOSE_STEP2 = "2. An epic a capability:"
REVIEW_STEP6 = "6. Per item to account for"
COVERAGE_SCHEMA = (
    NEXT / "plugins" / "vsdd-factory" / "schemas" / "review-data.schema.json"
)
STORY_LISTS_OPENER = "the story lists ("
REVIEW_CLAUSE_OPENER = "for each clause ("

#: The one skeleton heading no method line names: a precondition bounds the
#: other clauses, and no criterion carries it alone (ORCH-568).
PRECONDITIONS = "Preconditions"

R3_STORY_HEAD = "each clause of each contract the story lists"
R3_COVERAGE_ENTRY = (
    "one `coverage` entry beside the stories', its `item` the contract's id"
)
R3_KIND_SENTENCE = "that kind is `chore`: one story of `E-0` a lack"
R3_HARNESS_SENTENCE = (
    "`harness` is the verifier's kind (proofs, fuzz targets, benchmarks), "
    "never the test harness's"
)
R3_PATHS_CLASS_CLAUSE = (
    "each file a criterion names held by a `paths` class of the "
    "configuration (no manifest where `paths.manifests` is empty)"
)
R3_REVIEW_READINESS_PAREN = "the kind `chore`, one story of `E-0` a lack"
R3_REVIEW_PATHS_SHAPE = "or that asks for a file no `paths` class holds"

#: The round's sentences held whole, from their first word to their
#: separator, each exactly once on its folded line (ORCH-568 (3), ORCH-577
#: (4), fix-story-kind-words-r3-C1-2): a later pass cannot soften one of
#: their clauses and leave the piece the first words name standing.
R3_STORY_SPAN = (
    "each clause of each contract the story lists (its `Behavior`, "
    "`Postconditions`, `Invariants`, `Edge cases` and `Test vectors`) stands "
    "in a criterion of this story, or a criterion of this story names the "
    "story that carries it (a readiness chore names it); a clause that holds "
    "for several functions stands in each function's own story;"
)
R3_COVERAGE_SPAN = (
    "counted contract by contract: for each contract the stories cite, one "
    "`coverage` entry beside the stories', its `item` the contract's id, its "
    "`note` naming for each clause (`Behavior`, `Postconditions`, "
    "`Invariants`, `Edge cases`, `Test vectors`) the criterion that carries "
    "it, or the key of the finding where none does;"
)
R3_KIND_SENTENCE_WHOLE = (
    "that kind is `chore`: one story of `E-0` a lack, its `impl_method` the "
    "lack's method (the kind's own for the scaffold, empty or `repo-setup`, "
    "`toolchain` for the harness, `ci` for the CI);"
)
R3_REVIEW_PAREN_WHOLE = (
    "(the kind `chore`, one story of `E-0` a lack, its `impl_method` the "
    "lack's method: the kind's own for the scaffold (empty, or `repo-setup` "
    "written out), `toolchain` for the harness, `ci` for the CI, and "
    "`harness` is the verifier's kind, never the test harness's: a readiness "
    "story of another kind, one whose method is not its lack's, or one chore "
    "that stands for two lacks, is a blocking finding, `owner` `story-writer`)"
)


def _skeleton_headings() -> list[str]:
    """The ``## `` headings of templates/contract.md, in the skeleton's
    order, read from the file -- never retyped here."""
    heads = [
        line[len("## "):].strip()
        for line in CONTRACT_TEMPLATE.read_text(encoding="utf-8").splitlines()
        if line.startswith("## ")
    ]
    assert heads, CONTRACT_TEMPLATE
    return heads


def _line_parenthetics(line: str, opener: str, closer: str) -> list[str]:
    """The backticked words between ``opener`` and the ``closer`` that
    follows it, on one folded line."""
    start = line.index(opener) + len(opener)
    end = line.index(closer, start)
    return re.findall(r"`([^`]+)`", line[start:end])


def test_r3_clause_words_are_the_skeletons_headings():
    """ORCH-568 (1): the clause words the story line's check and the
    review line's accounting name are the ``## `` headings of
    templates/contract.md but `Preconditions` -- a precondition bounds the
    other clauses, no criterion carries it alone -- the same words in the
    skeleton's order, each once on its line. Both directions: a heading
    added to a copy of the skeleton, or a word dropped from either line,
    turns this red."""
    expected = [h for h in _skeleton_headings() if h != PRECONDITIONS]
    assert expected, _skeleton_headings()
    story = _folded(STORY_MD, STORY_STEP3)
    review = _folded(REVIEW_MD, REVIEW_STEP3)
    story_words = _line_parenthetics(story, STORY_LISTS_OPENER, ") stands")
    review_words = _line_parenthetics(review, REVIEW_CLAUSE_OPENER, ") the criterion")
    assert story_words == expected, (story_words, expected)
    assert review_words == expected, (review_words, expected)
    for word in expected:
        for zone, name in ((story, "story"), (review, "review")):
            assert zone.count(f"`{word}`") == 1, (name, word, zone)


def test_r3_coverage_entry_names_the_schemas_properties():
    """ORCH-568 (2): the review line's accounting names `coverage`, `item`
    and `note`, and `item` and `note` are properties of the coverage entry
    of the shipped review-data schema, read from that schema -- so a
    contract's entry is shaped as the entries the script already counts.
    The fourth round's wave accounting stands beside the contract's, so
    each of the three words stands twice: once in the contract's
    accounting, once in the wave's."""
    line = _folded(REVIEW_MD, REVIEW_STEP3)
    for word in ("coverage", "item", "note"):
        assert line.count(f"`{word}`") == 2, (word, line)
    schema = json.loads(COVERAGE_SCHEMA.read_text(encoding="utf-8"))
    entry = schema["properties"]["coverage"]["items"]["properties"]
    assert "item" in entry, sorted(entry)
    assert "note" in entry, sorted(entry)
    assert entry["item"]["type"] == "string", entry["item"]


def test_r3_new_sentences_stand_once_and_the_old_head_is_gone():
    """ORCH-568 (3), ORCH-577 (4), r3-C1-2: each new sentence of the round
    stands on its line exactly once -- the round's whole sentences held
    from their first word to their separator, not by their heads -- and
    the old first clause of story.md step 3
    (``3. Check: each contract in a criterion;``) stands no more."""
    story3 = _folded(STORY_MD, STORY_STEP3)
    review2 = _folded(REVIEW_MD, REVIEW_STEP2)
    review3 = _folded(REVIEW_MD, REVIEW_STEP3)
    assert "3. Check: each contract in a criterion;" not in story3, story3
    for zone, sentence in (
        (story3, R3_STORY_HEAD),
        (story3, "a clause that holds for several functions stands in each "
                 "function's own story"),
        (story3, R3_PATHS_CLASS_CLAUSE),
        (story3, R3_KIND_SENTENCE),
        (story3, R3_HARNESS_SENTENCE),
        (review2, R3_REVIEW_READINESS_PAREN),
        (review2, R3_REVIEW_PATHS_SHAPE),
        (review3, "counted contract by contract"),
        (review3, R3_COVERAGE_ENTRY),
        (review3, "or the key of the finding where none does"),
    ):
        assert zone.count(sentence) == 1, (sentence, zone)
    for zone, span, name in (
        (story3, R3_STORY_SPAN, "story step 3's clause check"),
        (story3, R3_KIND_SENTENCE_WHOLE, "story step 3's readiness kind"),
        (review2, R3_REVIEW_PAREN_WHOLE, "review step 2's readiness parenthesis"),
        (review3, R3_COVERAGE_SPAN, "review step 3's contract accounting"),
    ):
        assert zone.count(span) == 1, (name, span, zone)


def test_r3_review_step6_still_counts_the_items():
    """ORCH-568 (4): step 6 of the review method, found by its words, still
    reads one `coverage` entry, the item copied -- the contract entries
    this round asks for stand beside the stories', which the plan script
    keeps counting."""
    line = _line(REVIEW_MD, REVIEW_STEP6)
    assert "one `coverage` entry, the item copied" in line, line


def test_r3_the_lacks_methods_are_planlibs_readiness():
    """ORCH-577 (1): the method each line names for a lack is
    vsdd.gates.planlib.READINESS's, read from the module -- the harness and
    the CI by their method's word in backticks -- both directions: a lack
    added to a copy of the table, or a method changed, turns this red until
    the lines follow. The scaffold's method is the chore kind's own, held
    as READINESS['scaffold'] being the implement method of the kind the
    lines name, read from the shipped [[story-kind]] rows; the fourth round
    says so on both lines as ``the kind's own for the scaffold``, the key
    left empty or the method's word written out, the word read from
    ``planlib.READINESS`` (ORCH-652)."""
    story3 = _folded(STORY_MD, STORY_STEP3)
    review2 = _folded(REVIEW_MD, REVIEW_STEP2)
    chore_method = _kinds()["chore"]["implement_method"]
    for lack, method in planlib.READINESS.items():
        if lack == "scaffold":
            assert chore_method == method, (chore_method, method)
            for zone, name in ((story3, "story"), (review2, "review")):
                assert f"the kind's own for the {lack}" in zone, (name, zone)
                assert f"`{method}`" in zone, (name, method, zone)
        else:
            for zone, name in ((story3, "story"), (review2, "review")):
                assert re.search(
                    rf"`{re.escape(method)}` for the {lack}", zone, re.IGNORECASE
                ), (name, lack, method, zone)


def test_r3_the_readiness_kind_is_the_row_whose_agent_lists_the_methods():
    """ORCH-577 (2): the kind the lines give a readiness chore is read off
    the lines ('that kind is `<kind>`' on the story line, 'the kind
    `<kind>`' in the review's parenthesis) and is the shipped row whose
    implement agent lists the lack's methods on step 1 of story.md, the
    methods read from ``vsdd.gates.planlib.READINESS`` -- no kind, agent or
    method list retyped here; the row's own implement method is the
    scaffold's, and `harness` is another row with another agent, the agent
    the line's 'the verifier's kind' names, whose shipped `note` stands in
    the line's parenthesis."""
    story3 = _folded(STORY_MD, STORY_STEP3)
    review2 = _folded(REVIEW_MD, REVIEW_STEP2)
    story_kind = re.search(r"that kind is `([a-z-]+)`", story3)
    assert story_kind, story3
    kind_id = story_kind.group(1)
    rows = _kinds()
    assert kind_id in rows, (kind_id, sorted(rows))
    review_id = re.search(r"\(the kind `([a-z-]+)`,", review2)
    assert review_id, review2
    assert review_id.group(1) == kind_id, (review_id.group(1), kind_id)
    agent = rows[kind_id]["implement_agent"]
    method = rows[kind_id]["implement_method"]
    step1 = _line(STORY_MD, "1. Per story")
    listed = re.search(re.escape(agent) + r" (`[a-z-]+`(?:, `[a-z-]+`)*);", step1)
    assert listed, (agent, step1)
    agent_methods = set(re.findall(r"`([a-z-]+)`", listed.group(1)))
    rest = set(planlib.READINESS.values()) - {method}
    assert rest <= agent_methods, (sorted(rest), sorted(agent_methods))
    harness = re.search(r"`([a-z-]+)` is the ([a-z-']+)'s kind", story3)
    assert harness, story3
    harness_kind, agent_word = harness.group(1), harness.group(2)
    assert harness_kind in rows, (harness_kind, sorted(rows))
    assert harness_kind != kind_id, (harness_kind, kind_id)
    # fix-story-kind-words-r3-C2-1 (2): pass 1's direct assertion, back with
    # no literal -- the harness row's implement agent is another row's, not
    # the readiness kind's (a two-file break that makes the chore row's
    # agent the harness row's and lists the lack's methods on its step-1
    # line must turn this red).
    assert rows[harness_kind]["implement_agent"] != agent, (
        harness_kind, rows[harness_kind]["implement_agent"], kind_id, agent,
    )
    assert agent_word == rows[harness_kind]["implement_agent"], (
        agent_word, rows[harness_kind]["implement_agent"],
    )
    note = re.search(
        r"`harness` is the verifier's kind \(([^)]*)\), never the test harness's",
        story3,
    )
    assert note, story3
    assert note.group(1) == rows["harness"]["note"], (
        note.group(1), rows["harness"]["note"],
    )


def test_r3_e0_is_decomposes_readiness_epic():
    """ORCH-577 (3): `E-0` is the word step 2 of methods/decompose.md gives
    the readiness chores, read from that method, and both lines name it."""
    decompose = _folded(DECOMPOSE_MD, DECOMPOSE_STEP2)
    assert "the readiness chores in `E-0`" in decompose, decompose
    assert "`E-0`" in _folded(STORY_MD, STORY_STEP3)
    assert "`E-0`" in _folded(REVIEW_MD, REVIEW_STEP2)


def test_r3_step3_semicolons_still_find_the_three_clauses():
    """ORCH-577 (5): the first round's reading of story.md step 3 by its
    semicolons still finds its three clauses, each once, with the new
    sentences of this round standing beside them."""
    has, facade, others = _story_clauses()
    assert "the kinds with a tests stage" in has, has
    assert "`facade` is only a fake" in facade, facade
    assert "are the other kinds with no tests stage" in others, others


def test_r3_criteria_name_files_of_a_paths_class():
    """ORCH-586 (a), (b): the story's check holds each file a criterion
    names in a `paths` class, and the review's step 2 holds a criterion
    that asks for a file no `paths` class holds as a blocking finding
    beside the two it already had. The clause's key is read, never retyped
    (fix-story-kind-words-r3-C2-1 (1)): the word the parenthesis names is
    the manifests class's ``from_config`` of the shipped classes table,
    through the loader, so a rename of the key in the table turns this
    red until the clause follows."""
    story3 = _folded(STORY_MD, STORY_STEP3)
    review2 = _folded(REVIEW_MD, REVIEW_STEP2)
    assert story3.count(R3_PATHS_CLASS_CLAUSE) == 1, story3
    assert review2.count(R3_REVIEW_PATHS_SHAPE) == 1, review2
    match = re.search(r"no manifest where `([a-z_.]+)` is empty", story3)
    assert match, story3
    named = match.group(1)
    shipped = policy.load("classes")["manifests"]["from_config"]
    assert named == shipped, (named, shipped)


# ---- the unit's table of clauses (fix-story-kind-words-r3-C1-1) -------------

#: Every clause the unit's three rounds wrote on the four step lines, each
#: whole from its first word to its separator, folded. One table, not the
#: rounds' chosen pieces: a later pass of the unit has to keep the whole of
#: every clause standing, and the guard below mutates every clause in place
#: instead of trusting chosen breaks.
UNIT_CLAUSES = (
    # story.md step 2, the second round's sentences.
    (
        STORY_STEP2,
        "A criterion asks only for what a stage of the story's kind writes: "
        "documentation (a README, any file of `paths.docs`) is a `docs` "
        "story's, tests of the product's behaviour are a `feature`, `fix` or "
        "`port` story's, and a chore's criteria are what its builder sets up "
        "by the chore's method (the scaffold's, by methods/repo-setup.md: "
        "the layout, the manifests where `paths.manifests` names a manifest, "
        "the first source and test file, the CI, the repository "
        "configuration).",
    ),
    (STORY_STEP2, COMMANDS_SENTENCE_WHOLE),
    (STORY_STEP2, READINESS_SENTENCE_WHOLE),
    (STORY_STEP2, DEMO_SENTENCE_WHOLE),
    # story.md step 3, the first, second and third rounds' clauses.
    (STORY_STEP3, R3_STORY_SPAN),
    (STORY_STEP3, STAGES_CHECK_CLAUSE + ";"),
    (STORY_STEP3, R3_PATHS_CLASS_CLAUSE + ";"),
    (STORY_STEP3, ONE_FIX_STORY_CLAUSE + ";"),
    (
        STORY_STEP3,
        "the kind is the work's, not the shape of the code: a criterion of "
        "the product's behaviour that a test decides makes a `feature` story "
        "(`fix` for a bug, `port` for a translation from a reference "
        "implementation), and these are the kinds with a tests stage;",
    ),
    (
        STORY_STEP3,
        "`facade` is only a fake of an external service the product calls, "
        "built from a recording the story names by its path — a module that "
        "gathers or re-exports the product's own functions is no facade;",
    ),
    (STORY_STEP3, "`docs`, `chore` and `harness` are the other kinds with no tests stage;"),
    (STORY_STEP3, READINESS_GUARD + ";"),
    (STORY_STEP3, R3_KIND_SENTENCE_WHOLE),
    (
        STORY_STEP3,
        "`harness` is the verifier's kind (proofs, fuzz targets, benchmarks), "
        "never the test harness's;",
    ),
    (STORY_STEP3, "over the plan gate's size, split, or name it in `summary`."),
    # review-stories.md step 2, the first round's kind clauses and the third
    # round's parenthesis.
    (
        REVIEW_STEP2,
        "a criterion that asks for a file no stage of the kind writes "
        "(documentation outside a `docs` story; tests of the product's "
        "behaviour in a kind with no tests stage), or that no configured "
        "command decides (a build or an installation where "
        "`[commands] build` is empty), or that asks for a file no `paths` "
        "class holds, is a blocking finding, `owner` `story-writer`;",
    ),
    (
        REVIEW_STEP2,
        "a story whose criteria a test of the product's behaviour decides has "
        "a kind with a tests stage (`feature`, `fix`, `port`),",
    ),
    (REVIEW_STEP2, READINESS_GUARD),
    (REVIEW_STEP2, R3_REVIEW_PAREN_WHOLE),
    (
        REVIEW_STEP2,
        "a `facade` story names the external service it fakes and the path of "
        "its recording,",
    ),
    (
        REVIEW_STEP2,
        "a kind that does not fit is a blocking finding, `owner` `story-writer`",
    ),
    # review-stories.md step 3, the second and third rounds' clauses.
    (REVIEW_STEP3, R3_COVERAGE_SPAN),
    (
        REVIEW_STEP3,
        "two stories of one wave that write the same files with no order "
        "declared between them, counted wave by wave: for each wave of two "
        "or more stories one `coverage` entry, its `item` the wave's id, its "
        "`note` the files the stories share or the key of the finding (a "
        "readiness chore stands alone in a wave before every other story and "
        "no story is admitted before it is delivered: no story owes a "
        "declared dependency on one);",
    ),
    (REVIEW_STEP3, ACROSS_CLAUSE + ACROSS_TAIL),
)

MARKER_LINES = {
    STORY_STEP2: STORY_MD,
    STORY_STEP3: STORY_MD,
    REVIEW_STEP2: REVIEW_MD,
    REVIEW_STEP3: REVIEW_MD,
}


@pytest.mark.parametrize(("marker", "clause"), sorted(UNIT_CLAUSES))
def test_every_unit_clause_stands_whole(marker: str, clause: str):
    """Every clause of ``UNIT_CLAUSES`` stands whole, exactly once, on its
    line's folded text: the three rounds' sentences held from their first
    word to their separator, whichever of their words a later pass would
    drop or soften (fix-story-kind-words-r3-C1-1, the class of ORCH-559 and
    ORCH-545 (6) closed by approach, not by cases)."""
    folded = _folded(MARKER_LINES[marker], marker)
    assert folded.count(clause) == 1, (clause, folded)


@pytest.mark.parametrize(("marker", "clause"), sorted(UNIT_CLAUSES))
def test_unit_clauses_are_held_by_every_word(marker: str, clause: str):
    """The table's guard, in place of chosen breaks: for every clause, an
    inner word dropped from an in-memory copy of the line leaves the clause
    standing nowhere -- the clause is held by all of its words, so no
    mutated line can keep a piece of it standing
    (fix-story-kind-words-r3-C1-1)."""
    line = _folded(MARKER_LINES[marker], marker)
    words = clause.split()
    assert len(words) >= 3, clause
    for i in range(1, len(words) - 1):
        dropped = " ".join(words[:i] + words[i + 1:])
        mutated = " ".join(line.replace(clause, dropped, 1).split())
        assert clause not in mutated, (words[i], clause)
