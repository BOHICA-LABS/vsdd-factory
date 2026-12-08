"""The round co-final-product-217: the close-out's method texts.

Five entries, words of nine methods; this file holds the assertions of the
two entries whose tests have no home in a landed test file of an earlier
round (ORCH-738 and ORCH-1141). Nothing is read from the product at import
(ORCH-69): a module-level failure is a collection error for the whole
session, inside a test it is one test's red. No path here climbs above the
tree ``next/``.

* ORCH-738 (major): a builder's method says that the contract is what a
  builder follows. Step 1 of ``methods/tdd.md``, ``methods/failing-tests.md``
  and ``methods/decompose.md`` each gains the sentence ``Where a domain file
  and a contract disagree, the contract is what you follow.``: the
  implementer and the test-writer are handed the story and its contracts and
  never a domain file, the planner is handed the specification's paths, the
  domain files among them, and no line said which wins. The table of breaks
  beside this file holds one row a method.
* ORCH-1141 (minor): the Inputs of ``methods/spec-delta.md`` gain the
  sentence the other method that names the ``refs`` command holds -- a
  ``vsdd`` call that exits 2, or prints ``ok: false`` with an ``error``,
  could not run: ``blocked``, kind ``environment``, with its output. It is
  never a pass. -- with the plain form of step 1 named: a call that prints
  ``refs: a record of the project's state cannot be read`` is such a call.
  The shared sentence is read out of ``methods/delta-analysis.md``, the
  senior holder, never retyped here.
"""

from __future__ import annotations

from pathlib import Path

#: The tree's own root: ``next/``, the folder that holds plugins/ and
#: tests/. No path here climbs above it.
NEXT = Path(__file__).resolve().parents[2]
METHODS = NEXT / "plugins" / "vsdd-factory" / "methods"

TDD_MD = METHODS / "tdd.md"
FAILING_TESTS_MD = METHODS / "failing-tests.md"
DECOMPOSE_MD = METHODS / "decompose.md"
SPEC_DELTA_MD = METHODS / "spec-delta.md"
DELTA_ANALYSIS_MD = METHODS / "delta-analysis.md"

#: ORCH-738's sentence, as each of the three step-1 lines carries it (the
#: rider's words, capitalised where the sentence stands alone).
CONTRACT_WINS = (
    "Where a domain file and a contract disagree, the contract is what you follow."
)

#: The three step-1 lines, each named by its first words.
STEP1_MARKERS = (
    (TDD_MD, "1. Read the story, the contracts and the conventions;"),
    (FAILING_TESTS_MD, "1. Read the story, each"),
    (DECOMPOSE_MD, "1. Contracts in scope:"),
)

#: ORCH-1141's shared sentence, as the methods that name the ``refs``
#: command carry it in their Inputs, with the inline markup stripped: in
#: spec-delta.md the command word stands unbackticked, because a backticked
#: `vsdd` in a product method's Inputs is a span the grants lint (L5) judges
#: as the owner and a bare ``vsdd`` is granted to no owner, and the planner
#: lint (L3) holds P1a and P1b contiguous, so the sentence stands after the
#: blocked sentence. The words are the senior holder's (delta-analysis.md),
#: read out with the backticks stripped, never retyped.
REFS_CALL_SENTENCE_WORDS = (
    "A vsdd call that exits 2, or prints ok: false with an error, could not "
    "run: blocked, kind environment, with its output. It is never a pass."
)

#: The plain form of step 1 named: what a call of step 1 prints when the
#: statuses cannot read a record, and the clause that names it in the
#: Inputs.
PLAIN_REFS_MESSAGE = "refs: a record of the project's state cannot be read"
PLAIN_REFS_CLAUSE = (
    "The plain `refs` call of step 1 that prints "
    "`refs: a record of the project's state cannot be read` is such a call."
)


def _stripped(path: Path) -> str:
    """The file's text with the inline markup gone: the words alone, so a
    sentence held with different backticking reads the same."""
    return path.read_text(encoding="utf-8").replace("`", "")


def _folded_line(path: Path, marker: str) -> str:
    """The one line of the method file that begins with ``marker``, folded:
    a method's step is one physical line."""
    lines = [
        line
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.startswith(marker)
    ]
    assert len(lines) == 1, (path.name, marker, len(lines))
    return " ".join(lines[0].split())


def test_step_one_says_the_contract_is_what_you_follow():
    """Step 1 of the three builders' methods carries ORCH-738's sentence:
    where a domain file and a contract disagree, the contract is what you
    follow -- once on the step-1 line, once in the file."""
    for path, marker in STEP1_MARKERS:
        folded = _folded_line(path, marker)
        assert folded.count(f"{CONTRACT_WINS}") == 1, (path.name, folded)
        text = path.read_text(encoding="utf-8")
        assert text.count(CONTRACT_WINS) == 1, (path.name, text.count(CONTRACT_WINS))


def test_spec_delta_inputs_name_a_call_that_could_not_run():
    """The Inputs of spec-delta.md hold the sentence the other holder names
    for a ``vsdd`` call that could not run, its words read out of
    delta-analysis.md (markup stripped, never retyped here), with the plain
    form of step 1 named: a call that prints ``refs: a record of the
    project's state cannot be read`` is such a call (ORCH-1141). The
    sentence stands after the blocked sentence, which keeps P1a and P1b of
    the planner's Inputs contiguous as the frame's L3 holds them."""
    senior = _stripped(DELTA_ANALYSIS_MD)
    assert senior.count(REFS_CALL_SENTENCE_WORDS) == 1, "delta-analysis holds the words once"
    inputs = " ".join(_stripped(SPEC_DELTA_MD).split())
    assert REFS_CALL_SENTENCE_WORDS in inputs, inputs[:400]
    assert inputs.count(REFS_CALL_SENTENCE_WORDS) == 1, "the words stand once in the Inputs"
    raw = " ".join(SPEC_DELTA_MD.read_text(encoding="utf-8").split())
    assert PLAIN_REFS_CLAUSE in raw, raw[:600]
    assert PLAIN_REFS_MESSAGE in raw, raw[:600]
    step1 = " ".join(
        line
        for line in SPEC_DELTA_MD.read_text(encoding="utf-8").splitlines()
        if line.startswith("1. First `vsdd -C <project dir> refs <id>`")
    )
    assert "refs <id>" in step1, step1
