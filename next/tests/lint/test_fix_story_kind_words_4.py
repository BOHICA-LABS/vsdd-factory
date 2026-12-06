"""The fourth round of fix-story-kind-words (ORCH-635, ORCH-615, ORCH-613,
ORCH-586, ORCH-651, ORCH-652, and the confirmation's leftovers
fix-story-kind-words-r3-C2-1): what a criterion that traces to no contract
is headed, that a story's own gate asks for the heading's form, that the
plan's order clause is judged wave by wave against the schedule's answer,
that a criterion names a file only of a class the project's ``paths`` hold,
that a contract holding for several functions goes to each function's own
story, and that the scaffold chore's method is the kind's own in either
spelling. Three method files say it; this lint holds every sentence the
round added whole, exactly once on its line, by every word -- the way
``test_fix_story_kind_words.py``'s ``UNIT_CLAUSES`` guard holds its table,
with this round's rows, not copies of that table's.

Every word that names a product fact is read from the product, never
retyped: the manifests class's key from the shipped classes table, the
scaffold's method from ``vsdd.gates.planlib.READINESS`` and the shipped
``[[story-kind]]`` chore row -- the chore list's path to the method file
among them (fix-story-kind-words-4-C2-1, taken by the fifth round) -- the
order rule from the shipped scheduler's
layering and the plan gate's order check, played in both directions. The
rows are built by one function, ``round_clauses``, called once with the
values read from the product, and a sentinel test calls it with sentinel
values and holds that no row still carries a shipped value. The
bare-form words are held to ``vsdd.state.artifacts.criteria``, the reader
of a heading's parenthesis, by a play of the greenfield leg's two drafts
(rehearse-x-green-2's S-5.01, whose parenthesis carried a remark, and
S-5.02, which wrote no heading at all: the two bodies stand below as
measured); the tie of the method's words to the gate's own refusal sentence
is fix-plan-schedule-loop's, whose round holds that file -- this tree's
``gate_plan.py`` holds no story-scope citation check yet.

The cases were written against the words as cut (the joiner's
``cut_lines.py``, laid over the stack's top c1f311cc) and are held by the
table of breaks beside this file, one break a sentence.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from vsdd import policy
from vsdd.gates import gate_plan
from vsdd.gates import planlib
from vsdd.gates import schedule
from vsdd.state import artifacts

NEXT = Path(__file__).resolve().parents[2]
METHODS = NEXT / "plugins" / "vsdd-factory" / "methods"

STORY_MD = METHODS / "story.md"
REVIEW_MD = METHODS / "review-stories.md"
DECOMP_MD = METHODS / "decompose.md"

STORY_STEP1 = "1. Per story"
STORY_STEP2 = "2. `### AC-<N>"
STORY_STEP3 = "3. Check:"
STORY_FAST = "4. On a fast route"
STORY_FINISH = "Check: `vsdd -C <project dir> validate"
REVIEW_INPUTS = "The story and epic paths"
REVIEW_STEP2 = "2. Per story:"
REVIEW_STEP3 = "3. Across the plan:"
DECOMP_STEP2 = "2. An epic a capability:"
DECOMP_STEP3 = "3. Per epic its stories:"

#: The product facts the round's sentences name, read once, never retyped.
MANIFESTS_KEY = policy.load("classes")["manifests"]["from_config"]
SCAFFOLD_METHOD = planlib.READINESS["scaffold"]
HARNESS_METHOD = planlib.READINESS["harness"]
CI_METHOD = planlib.READINESS["ci"]

def round_clauses(scaffold: str, harness: str, ci: str, manifests: str):
    """The round's sentences, one entry a sentence, each whole from its
    first word to its separator. A sentence that names a product fact
    spells it with the value the caller read from the product: no shipped
    word is retyped here (fix-story-kind-words-4-C2-1)."""
    return (
        # story.md step 1: the scaffold's method and the order rule
        # (ORCH-652, ORCH-613).
        (
            STORY_STEP1,
            f"A scaffold chore's method is the kind's own, `{scaffold}`: "
            "the key is left empty, and "
            f"`{scaffold}` written out says the same.",
        ),
        (
            STORY_STEP1,
            "Stories that write the same module declare an order between "
            "them by `depends_on` unless their dependencies already place "
            "them in different waves; no story owes a declared dependency "
            "on a readiness chore, which stands alone in a wave before "
            "every other story.",
        ),
        # story.md step 2: the heading's one form and the bare form
        # (ORCH-635), the chore's list tied to its method under the
        # scaffold's possessive and to the method file the product ships
        # (fix-story-kind-words-r2-C1-1, fix-story-kind-words-4-C2-1), and
        # the manifest's keys asked only where the classes hold one
        # (ORCH-586).
        (
            STORY_STEP2,
            "one contract a heading and each contract the story lists in a "
            "heading, an outcome a test can decide; a criterion that traces "
            "to no contract (a fast route's story whose change analysis "
            "lists none; a readiness chore) is headed `### AC-<N>` alone: "
            "the parenthesis holds contract ids and nothing else, never a "
            "remark",
        ),
        (
            STORY_STEP2,
            "a chore's criteria are what its builder sets up by the chore's "
            f"method (the scaffold's, by methods/{scaffold}.md: the layout, "
            f"the manifests where `{manifests}` names a manifest, the first "
            "source and test file, the CI, the repository configuration).",
        ),
        (
            STORY_STEP2,
            "and a scaffold chore asks for the layout, the manifest's keys "
            f"where `{manifests}` names a manifest, and an import the test "
            "command runs.",
        ),
        # story.md step 3: the criterion is headed, as step 2 says
        # (ORCH-615); the scaffold's method in the lack's parenthesis
        # (ORCH-652).
        (
            STORY_STEP3,
            "each criterion headed and within its kind's stages and the "
            "configured commands, as step 2 says;",
        ),
        (
            STORY_STEP3,
            f"(the kind's own for the scaffold, empty or `{scaffold}`, "
            f"`{harness}` for the harness, `{ci}` for the CI);",
        ),
        # story.md step 4: a fast route with no contract is no gap
        # (ORCH-635).
        (
            STORY_FAST,
            "Where the change analysis names no contract the story's "
            "`contracts` is `[]` and its criteria are headed `### AC-<N>` "
            "alone: that is no gap; `blocked`, kind `spec_gap`, is for a "
            "change that needs behaviour a contract must state.",
        ),
        # story.md, the Finish line: a failing closing gate is cured before
        # returning, and no word of it changes (ORCH-615).
        (
            STORY_FINISH,
            "On `passed: false` fix what `failures` names, check again, and "
            "run it again, twice at most; return the last output.",
        ),
        # review-stories.md, the Inputs: the waves as scheduled, where the
        # task gives them (ORCH-613).
        (
            REVIEW_INPUTS,
            "the items to account for; the claims to verify; the waves as "
            "scheduled, where the task gives them. Use paths as given.",
        ),
        # review-stories.md step 2: the bare form is no finding where the
        # story lists no contract (ORCH-635); the scaffold's method in
        # either spelling (ORCH-652).
        (
            REVIEW_STEP2,
            "(one headed `### AC-<N>` alone traces to none: no finding where "
            "the story lists no contract)",
        ),
        (
            REVIEW_STEP2,
            "its `impl_method` the lack's method: the kind's own for the "
            f"scaffold (empty, or `{scaffold}` written out), "
            f"`{harness}` for the harness, `{ci}` for the CI,",
        ),
        # review-stories.md step 3: the order clause judged wave by wave,
        # with the schedule's rule in the parenthesis (ORCH-613).
        (
            REVIEW_STEP3,
            "two stories of one wave that write the same files with no order "
            "declared between them, counted wave by wave: for each wave of "
            "two or more stories one `coverage` entry, its `item` the wave's "
            "id, its `note` the files the stories share or the key of the "
            "finding (a readiness chore stands alone in a wave before every "
            "other story and no story is admitted before it is delivered: "
            "no story owes a declared dependency on one);",
        ),
        # decompose.md step 2: the readiness chores stand alone, and no
        # story owes them a declared dependency (ORCH-613).
        (
            DECOMP_STEP2,
            "the readiness chores in `E-0`, each alone in a wave before "
            "every other story: no story owes a declared dependency on one.",
        ),
        # decompose.md step 3: a contract stating one rule over functions,
        # commands or files that other stories create goes to each of those
        # stories for its own surface, in the fifth round's words
        # (ORCH-651, ORCH-723); the order rule in the outline's words
        # (ORCH-613).
        (
            DECOMP_STEP3,
            "a contract is given to more than one story only where each "
            "delivers a part of it the others do not, and each title says "
            "which: a contract that states one rule over functions, "
            "commands or files that other stories create (an error rule, "
            "an input rule, a naming rule; any contract that holds for "
            "several functions) goes to each of those stories for its own "
            "surface and to no story of its own, before them or after them;",
        ),
        (
            DECOMP_STEP3,
            "stories that write the same module declare an order between "
            "them by `depends_on` unless their dependencies already place "
            "them in different waves;",
        ),
    )


#: The round's sentences, built once from the values read from the product.
ROUND_CLAUSES = round_clauses(
    SCAFFOLD_METHOD, HARNESS_METHOD, CI_METHOD, MANIFESTS_KEY
)

MARKER_LINES = {
    STORY_STEP1: STORY_MD,
    STORY_STEP2: STORY_MD,
    STORY_STEP3: STORY_MD,
    STORY_FAST: STORY_MD,
    STORY_FINISH: STORY_MD,
    REVIEW_INPUTS: REVIEW_MD,
    REVIEW_STEP2: REVIEW_MD,
    REVIEW_STEP3: REVIEW_MD,
    DECOMP_STEP2: DECOMP_MD,
    DECOMP_STEP3: DECOMP_MD,
}


def _line(path, marker: str) -> str:
    """The one line of the method file that begins with ``marker``."""
    lines = [
        line for line in path.read_text(encoding="utf-8").splitlines()
        if line.startswith(marker)
    ]
    assert len(lines) == 1, (path.name, marker, len(lines))
    return lines[0]


def _folded(marker: str) -> str:
    return " ".join(_line(MARKER_LINES[marker], marker).split())


@pytest.mark.parametrize(("marker", "clause"), sorted(ROUND_CLAUSES))
def test_every_round4_sentence_stands_whole(marker: str, clause: str):
    """Every sentence the fourth round added stands whole, exactly once, on
    its line's folded text -- held from its first word to its separator,
    whichever of its words a later pass would drop or soften."""
    folded = _folded(marker)
    assert folded.count(clause) == 1, (clause, folded)


@pytest.mark.parametrize(("marker", "clause"), sorted(ROUND_CLAUSES))
def test_round4_sentences_are_held_by_every_word(marker: str, clause: str):
    """The table's guard: for every sentence, an inner word dropped from an
    in-memory copy of the line leaves the sentence standing nowhere -- the
    sentence is held by all of its words."""
    line = _folded(marker)
    words = clause.split()
    assert len(words) >= 3, clause
    for i in range(1, len(words) - 1):
        dropped = " ".join(words[:i] + words[i + 1:])
        mutated = " ".join(line.replace(clause, dropped, 1).split())
        assert clause not in mutated, (words[i], clause)


def test_no_round4_row_retypes_a_product_fact():
    """fix-story-kind-words-4-C2-1: the class of a product fact retyped in
    the lint instead of read. The rows built with sentinel values carry no
    shipped value -- the scaffold's, the harness's and the CI's method
    from ``planlib.READINESS`` and the manifests class's key, matched on
    word boundaries -- so every word that names a product fact came from
    the product, the method file's own path among them."""
    sentinel_rows = round_clauses("SD-1", "HR-1", "CN-1", "MF-1")
    shipped = (
        SCAFFOLD_METHOD,
        HARNESS_METHOD,
        CI_METHOD,
        MANIFESTS_KEY,
    )
    for _, clause in sentinel_rows:
        for value in shipped:
            pattern = r"\b%s\b" % re.escape(value)
            assert re.search(pattern, clause) is None, (value, clause)
    # The method file the chore-list row cites is the product's own.
    assert (METHODS / f"{SCAFFOLD_METHOD}.md").is_file()


def test_the_bare_heading_form_is_said_alike_by_the_two_units():
    """ORCH-635: the bare form is the one form, said by both units in the
    same words -- the story method's step 2 (the form), its step 4 (a fast
    route with no contract), and the stories' review's step 2 (no finding
    where the story lists no contract) each carry it once, and the
    parenthesis's own rule stands with it."""
    story2 = _folded(STORY_STEP2)
    story4 = _folded(STORY_FAST)
    review2 = _folded(REVIEW_STEP2)
    assert story2.count("is headed `### AC-<N>` alone") == 1, story2
    assert story2.count(
        "the parenthesis holds contract ids and nothing else, never a remark"
    ) == 1, story2
    assert story4.count("its criteria are headed `### AC-<N>` alone") == 1, story4
    assert review2.count("one headed `### AC-<N>` alone traces to none") == 1, review2


def test_the_cross_function_rule_is_said_by_three_methods():
    """ORCH-651, rule (A), in the fifth round's words (ORCH-723): a
    contract that states one rule over functions, commands or files that
    other stories create goes to each of those stories for its own surface
    -- the outline's method says it, the story
    method keeps its clause, and the review keeps the reading of a story
    against the stories it depends on; the three methods are held to say
    the same rule, and the outline's parenthesis keeps the fourth round's
    ``several functions`` that tie it to the story method's clause."""
    decomp3 = _folded(DECOMP_STEP3)
    story3 = _folded(STORY_STEP3)
    review3 = _folded(REVIEW_STEP3)
    assert decomp3.count(
        "a contract that states one rule over functions, commands or "
        "files that other stories create (an error rule, an input rule, "
        "a naming rule; any contract that holds for several functions) "
        "goes to each of those stories for its own surface"
    ) == 1, decomp3
    assert story3.count(
        "a clause that holds for several functions stands in each "
        "function's own story"
    ) == 1, story3
    assert review3.count(
        "each story read against the stories it depends on"
    ) == 1, review3


def test_the_manifests_key_is_the_shipped_class():
    """ORCH-586: the key the manifest's sentences name is the manifests
    class's ``from_config`` of the shipped classes table, read through the
    loader -- on the story line (twice: the chore's list and the commands
    sentence) and on the outline's step-2 line -- so a rename of the key in
    the table turns this red until the sentences follow
    (fix-story-kind-words-r3-C2-1)."""
    story2 = _folded(STORY_STEP2)
    decomp2 = _folded(DECOMP_STEP2)
    assert story2.count(f"where `{MANIFESTS_KEY}` names a manifest") == 2, story2
    assert decomp2.count(f"where `{MANIFESTS_KEY}` names a manifest") == 1, decomp2


def test_the_scaffolds_method_is_the_kind_rows_and_the_readiness_table():
    """ORCH-652: the scaffold's method the three lines name is the shipped
    chore row's implement method, and it is ``planlib.READINESS``'s
    scaffold -- read, never retyped -- with the key left empty or the word
    written out on each line: neither form is a finding."""
    rows = policy.load("artifacts")["story-kind"]
    chore_method = {row["id"]: row for row in rows}["chore"]["implement_method"]
    assert chore_method == SCAFFOLD_METHOD, (chore_method, SCAFFOLD_METHOD)
    story1 = _folded(STORY_STEP1)
    story3 = _folded(STORY_STEP3)
    review2 = _folded(REVIEW_STEP2)
    assert story1.count(
        f"A scaffold chore's method is the kind's own, `{SCAFFOLD_METHOD}`"
    ) == 1, story1
    assert story1.count(f"`{SCAFFOLD_METHOD}` written out says the same") == 1, story1
    assert story3.count(f"empty or `{SCAFFOLD_METHOD}`") == 1, story3
    assert review2.count(f"`{SCAFFOLD_METHOD}` written out") == 1, review2


def test_the_order_rule_matches_the_shipped_scheduler(tmp_path, monkeypatch):
    """ORCH-613: the three order sentences are tied to each other and to
    the shipped code in both directions -- the scheduler layers each
    readiness chore alone in a wave before every other story whatever
    ``depends_on`` says, and spreads two same-module stories that do
    declare an order; the plan gate's own order check refuses a story
    while a readiness chore is undelivered and exempts the chore itself."""
    story1 = _folded(STORY_STEP1)
    review3 = _folded(REVIEW_STEP3)
    decomp2 = _folded(DECOMP_STEP2)
    assert story1.count("a wave before every other story") == 1, story1
    assert review3.count("a wave before every other story") == 1, review3
    assert decomp2.count("a wave before every other story") == 1, decomp2
    assert "no story owes a declared dependency on a readiness chore" in story1
    assert "no story owes a declared dependency on one" in review3
    assert "no story owes a declared dependency on one" in decomp2

    def rows_of(**over):
        base = {
            "S-1.01": {"priority": (0, "S-1.01"), "depends_on": [],
                       "kind": "feature", "method": "tdd"},
            "S-2.01": {"priority": (0, "S-2.01"), "depends_on": [],
                       "kind": "feature", "method": "tdd"},
            "S-0.01": {"priority": (0, "S-0.01"), "depends_on": [],
                       "kind": "chore", "method": SCAFFOLD_METHOD},
            "S-0.02": {"priority": (0, "S-0.02"), "depends_on": [],
                       "kind": "chore", "method": planlib.READINESS["harness"]},
        }
        for sid, over_row in over.items():
            base[sid].update(over_row)
        return base

    waves = schedule.layer(rows_of(), fixed={}, done=set(), limit=24)
    assert waves == {
        "W-01": ["S-0.01"], "W-02": ["S-0.02"], "W-03": ["S-1.01", "S-2.01"],
    }, waves
    ordered = rows_of(**{"S-2.01": {"depends_on": ["S-1.01"]}})
    waves = schedule.layer(ordered, fixed={}, done=set(), limit=24)
    assert waves == {
        "W-01": ["S-0.01"], "W-02": ["S-0.02"], "W-03": ["S-1.01"],
        "W-04": ["S-2.01"],
    }, waves

    ctx = {
        "root": tmp_path,
        "story": {"id": "S-1.01", "rel": "stories/S-1.01.md",
                  "meta": {"kind": "feature", "impl_method": "tdd"}},
        "stories": [
            {"id": "S-0.01", "rel": "stories/S-0.01.md",
             "meta": {"kind": "chore", "impl_method": ""}},
            {"id": "S-0.02", "rel": "stories/S-0.02.md",
             "meta": {"kind": "chore",
                      "impl_method": planlib.READINESS["harness"]}},
        ],
    }
    findings = gate_plan._p_order(ctx)
    keys = [one["key"] for one in findings]
    assert sum("P-ORDER:undelivered" in key for key in keys) == 2, keys
    monkeypatch.setattr("vsdd.state.decisions.story_done",
                        lambda *a, **k: True)
    assert gate_plan._p_order(ctx) == []
    chore_ctx = dict(ctx, story={
        "id": "S-0.01", "rel": "stories/S-0.01.md",
        "meta": {"kind": "chore", "impl_method": ""},
    })
    monkeypatch.setattr("vsdd.state.decisions.story_done",
                        lambda *a, **k: False)
    assert gate_plan._p_order(chore_ctx) == []


#: The greenfield leg's two drafts, as measured (the join folder's legs,
#: read only; the bodies stand here as they were written). S-5.01 headed
#: its criterion with a remark in the parenthesis; S-5.02 wrote no heading
#: at all. The bare body the reader is played against is not retyped: the
#: test derives its heading from the method's step-2 line below.
REMARK_BODY = (
    "## Acceptance criteria\n"
    "### AC-1 (traceability: CR-001 pyproject homepage, no contract clause)\n"
    "The packaged project metadata advertises the project homepage.\n"
)
PROSE_ONLY_BODY = (
    "## Acceptance criteria\n"
    "\n"
    "The project metadata declared in pyproject.toml names the homepage.\n"
)
ID_ONLY_BODY = "## Acceptance criteria\n### AC-1 (BC-1.01.006)\nThe outcome.\n"
ID_WITH_REMARK_BODY = (
    "## Acceptance criteria\n"
    "### AC-1 (BC-1.01.006, packaging metadata)\n"
    "The outcome.\n"
)


def test_the_bare_form_against_the_criterion_reader():
    """ORCH-635: the method's words are held to the shipped reader of a
    heading's parenthesis. The reader cuts the parenthesis at the commas
    and every piece stands an identifier, so the leg's remark became two
    false contract ids at its gate; the bare form the round's words teach
    cites none, and a real id beside a remark keeps the remark a piece --
    which is why the parenthesis holds contract ids and nothing else. The
    bare heading is the method's own `### AC-<N>`, taken from the step-2
    line and its <N> replaced by 1: one assertion ties the form the method
    states to what the reader answers for it."""
    story2 = _folded(STORY_STEP2)
    found = re.search(r"is headed `(### AC-<N>)` alone", story2)
    assert found, story2
    bare_heading = found.group(1).replace("<N>", "1")
    bare_body = (
        "## Acceptance criteria\n"
        + bare_heading + "\n"
        "The packaged project metadata advertises the project homepage.\n"
    )
    assert artifacts.criteria(REMARK_BODY) == [
        ("AC-1", ("traceability: CR-001 pyproject homepage",
                  "no contract clause")),
    ], artifacts.criteria(REMARK_BODY)
    assert artifacts.criteria(PROSE_ONLY_BODY) == []
    seen = artifacts.criteria(bare_body)
    assert seen == [(bare_heading[len("### "):], ())], seen
    assert artifacts.criteria(ID_ONLY_BODY) == [("AC-1", ("BC-1.01.006",))]
    assert artifacts.criteria(ID_WITH_REMARK_BODY) == [
        ("AC-1", ("BC-1.01.006", "packaging metadata")),
    ]
