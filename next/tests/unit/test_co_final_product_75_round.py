"""ORCH-612 part (2), the close-out round co-final-product-75: the
story-writer's method holds the stop for a criterion that would reverse a
clause of a contract the story names on a run that holds no amendment.

The leg rehearse-x-brown-bare-1 (the third end, run r-20261205-1522-wa)
wrote S-1.03 whose AC-1 asked for ``the package's own message ... instead
of the builtin max() empty-sequence message`` while citing BC-1.01.003,
whose Invariants record max's own message as the behaviour -- and the run's
request CR-001 held ``amendment: false``. The plan gate's criterion_contract
holds only that a criterion names a contract of the story, so no gate can
judge the sense, and the contradiction was found by the review after the
draft, the tests, the build and two reviews (3,321 s, 18 agent starts).

The orchestrating session's ruling (a) of 2026-12-05, carried by the rider
rider-orch-612-part-2-the-story-drafts-stop.txt: words in the story-writer's
method, never a new check in code -- the writer does not write such a story;
it returns the gap with the contract and the clause (``blocked``, kind
``spec_gap``), and the run's own rule opens what the design opens. Measured
on the base 5ab7e497 (2026-12-06, the play on a scratch fast-route project
through the real ``vsdd survey feature`` and ``vsdd checkpoint feature``):
the blocked story-draft step opens ``spec-gap.feature`` -- kind ``spec-gap``,
reason ``''`` through ``unit_outcome.blocked_row``'s map of ``spec_gap`` --
whose packet offers ``amend``, ``not-a-gap`` and ``descope``; the person's
``amend`` writes the amendment request of the open cycle (CR-002,
``amendment: true``, ``decision: spec-gap.feature``) and the next survey
starts the feature run on that request. A decision a person can answer
opens, so the method may stop there.

This file holds the clause by its text: it stands once in step 3 of
``methods/story.md`` and names ``blocked`` and ``spec_gap``; the fate it
gives each draft file steps 1 and 2 already put at a story's ``path`` is
the round's second reading as the r2 pass reworded it: before the writer
stops, the draft is brought to where the method's own ``validate`` shows it
no problem but a ``dangling_reference`` (its required keys filled as far as
steps 1 and 2 know them), and it is then left as it is and named in
``summary``, a later attempt continuing it. Why the words are there, played
below through the real survey on the fast-route world of the report: a
leftover that carries its id alone is refused by the next survey under
every choice of the person, a leftover that validates but for a dangling
reference is committed byte for byte and the run goes on. The close-out
round co-final-product-178 (ORCH-1009) set the words in the plural, where
one story-draft step has put more than one story file at its path: a
second story's skeleton left with its id alone still stops the next survey
under every choice of the person, so each draft file steps 1 and 2 already
put at a story's path is brought up before the stop. The method's own
``Do not`` line stands as it stood. The rows of
``co_final_product_75_breaks.json`` take the clause out, and the added
words out.
"""

from __future__ import annotations

from pathlib import Path

#: The tree's root: this file sits at next/tests/unit/, so two levels up
#: from its directory is next/ itself -- no path above the tree is built.
NEXT = Path(__file__).resolve().parents[2]

METHODS = NEXT / "plugins" / "vsdd-factory" / "methods"

STORY_MD = METHODS / "story.md"

#: The line the clause stands on: step 3 of the story-writer's method.
STEP3 = "3. Check:"

#: The clause the round wrote (ORCH-612 part 2), whole: a criterion that
#: reverses a clause of a contract the story names, on a run that holds no
#: amendment, stops the step before any test is written -- and each draft
#: file steps 1 and 2 already put at a story's `path` is first brought to
#: where the method's own ``validate`` shows it no problem but a
#: `dangling_reference` (the r2 wording: its required keys are filled as far
#: as steps 1 and 2 know them, so the stop leaves no draft the next survey
#: refuses under every choice of the person), is then left as it is and
#: named in `summary` (the C1-2 reading, measured on the amend path: the
#: amend settles and writes the amendment request, the next survey runs, and
#: the file is byte for byte what it was, `exists` true, so a later attempt
#: continues it). The singular the round first wrote (`the draft file ... at
#: the story's `path``) is the close-out round co-final-product-178's
#: finding ORCH-1009: one story-draft step puts more than one story file at
#: its path, and a second story's skeleton left with its id alone stopped
#: the next survey under every choice -- so the words say each draft file.
REVERSAL_CLAUSE = (
    "a criterion that reverses a clause of a contract the story names, on a "
    "run that holds no amendment, is a specification gap: the step stops "
    "`blocked`, kind `spec_gap`, naming the contract and the clause, before "
    "any test is written; before it stops, each draft file steps 1 and 2 "
    "already put at a story's `path` is brought to where `vsdd -C <project "
    "dir> validate <path>` shows it no problem but a `dangling_reference` "
    "(its required keys filled as far as steps 1 and 2 know them), is then "
    "left as it is and named in `summary`, a later attempt continuing it"
)

#: The method's own ``Do not`` line, unchanged by this round: changing a
#: contract is the gap the method already names.
DO_NOT_CONTRACT_LINE = "- Change a contract: `blocked`, kind `spec_gap`."


def _folded_step3() -> str:
    """The step-3 line of the story method, one in the file, folded."""
    lines = [
        line for line in STORY_MD.read_text(encoding="utf-8").splitlines()
        if line.startswith(STEP3)
    ]
    assert len(lines) == 1, (STORY_MD, STEP3, len(lines))
    return " ".join(lines[0].split())


def test_the_reversal_clause_stands_once_in_step_3():
    """The clause stands once on step 3's folded line, names ``blocked`` and
    ``spec_gap``, and sits where the contract-clause checks stand: after the
    several-functions clause, before the stages check."""
    folded = _folded_step3()
    assert folded.count(REVERSAL_CLAUSE) == 1, (REVERSAL_CLAUSE, folded)
    head, _sep, tail = folded.partition(REVERSAL_CLAUSE)
    assert head.rstrip().endswith(
        "a clause that holds for several functions stands in each "
        "function's own story;"
    ), head
    assert tail.lstrip().lstrip(";").lstrip().startswith(
        "each criterion headed and within its kind's stages"
    ), tail
    assert "`blocked`" in REVERSAL_CLAUSE and "`spec_gap`" in REVERSAL_CLAUSE


def test_the_reversal_clause_names_the_contract_and_the_clause():
    """The clause says what the stop names: the contract and the clause of
    it, and that the stop comes before any test is written."""
    folded = _folded_step3()
    assert "naming the contract and the clause" in folded, folded
    assert "before any test is written" in folded, folded


def test_the_do_not_line_stands_as_it_stood():
    """The method's own ``Do not`` line -- change a contract -- stands as it
    stood: the clause adds the criterion-reversal stop beside it and moves
    nothing."""
    text = STORY_MD.read_text(encoding="utf-8")
    folded = " ".join(text.split())
    assert folded.count(DO_NOT_CONTRACT_LINE) == 1, folded
    lines = [line for line in text.splitlines() if line.startswith("- ")]
    assert DO_NOT_CONTRACT_LINE in lines, lines


# ------------------------------------------------------- the r2 play -------

#: The note the person types on ``not-a-gap``: the choice takes one.
NOTE = "The contract's clause stands; write the criterion as the clause says."

#: The path the stop leaves the FIRST story's draft at, whichever way the
#: plays bring it up (the skeleton or the landed draft): the asserts in the
#: survey helpers pin both writers to it.
DRAFT_REL = ".factory/stories/E-9/S-9.02.md"


def _skeleton(root: Path, story: str) -> str:
    """The story skeleton with only its id filled: the leftover the stop
    leaves when the words do not say to bring the draft up. The path is the
    story's own, derived the way ``story_ready._story_file`` derives it, and
    the epic directory is made here, so the helper does not lean on an
    earlier call to have made it."""
    text = (
        METHODS.parent / "templates" / "story.md"
    ).read_text(encoding="utf-8").replace("id: \n", f"id: {story}\n", 1)
    rel = f".factory/stories/E-{story[2:].split('.', 1)[0]}/{story}.md"
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return rel


def _survey_after_the_stop(tmp_path: Path, draft: str):
    """The fast-route world at the stop, on the landed builders, in process,
    no session: the story-draft step stored ``blocked``, kind ``spec_gap``,
    the checkpoint (the decision opens), the person's ``not-a-gap`` with its
    note, then the real survey again. ``draft`` is what the stop leaves at
    the story's ``path``: ``skeleton`` (its id alone) or ``valid`` (the
    landed draft that validates but for a dangling reference). Returns the
    root, the draft's rel, its bytes before the settle, and the survey's
    answer."""
    from tests.unit import survey_build_project as sbp
    from tests.unit.story_ready import _story_file
    from tests.unit.test_fix_feature_dead_end import _cli, _person_cli, _survey, _world
    from vsdd.state import steps

    root, cid = _world(tmp_path, "trivial")
    _code, opened, _err = _survey(root)
    run_id = opened["run_id"]
    if draft == "skeleton":
        rel = _skeleton(root, "S-9.02")
    else:
        rel = _story_file(root, "S-9.02", cycle=cid)
    assert rel == DRAFT_REL, rel
    before = (root / rel).read_bytes()
    record = {
        "step": {"run": run_id, "name": "story-draft", "workflow": "feature",
                 "subject": "", "attempt": 1, "method": "story"},
        "status": "blocked",
        "summary": "AC-1 reverses the Invariants clause of BC-1.00.001; "
                   "the draft is left at its path",
        "head": sbp.head_of(root),
        "artifacts": [rel],
        "gates": [],
        "data": {},
        "blocked": {"kind": "spec_gap",
                    "reason": "BC-1.00.001, Invariants: the criterion AC-1 "
                              "reverses the clause"},
    }
    steps.store_step(root, record, "vsdd-factory:story-writer", record["head"],
                     agent_id="ag-cfp75-r2")
    code, closed, _err = _cli(root, "checkpoint", "feature", "--run", run_id,
                              "--json")
    opened_ids = {one.get("id", "") if isinstance(one, dict) else one
                  for one in (closed.get("decisions") or [])}
    assert "spec-gap.feature" in opened_ids, closed
    code, _out, _err = _person_cli(root, "decide",
                                   f"spec-gap.feature@{cid}", "not-a-gap",
                                   "--", NOTE)
    assert code == 0, _err
    code, again, _err = _survey(root)
    return root, rel, before, code, again


def test_a_leftover_with_its_id_alone_is_refused_by_the_next_survey(tmp_path):
    """Why the words say to bring the draft up BEFORE the stop: a leftover
    left as the skeleton with its id alone is refused by the next survey
    under every choice of the person -- ok false, no run, the draft's file
    named -- and the frame stands until the file is repaired."""
    root, rel, _before, _code, again = _survey_after_the_stop(
        tmp_path, "skeleton")
    assert again["ok"] is False, again
    assert again.get("run_id", "") == "", again
    assert rel in again.get("error", ""), again
    assert (root / rel).is_file()


def test_a_leftover_that_validates_but_for_a_dangling_reference_runs_on(
        tmp_path):
    """The state the words leave the draft in is enough: a leftover that
    validates but for a dangling_reference is committed byte for byte and
    the survey opens the next run."""
    root, rel, before, _code, again = _survey_after_the_stop(
        tmp_path, "valid")
    assert again["ok"] is True, again
    assert again.get("run_id", ""), again
    assert (root / rel).read_bytes() == before


# ------------------------------------------- the second leftover (ORCH-1009) -------

#: The path the stop leaves the SECOND story's draft at, whichever way the
#: plays bring it up: the assert in ``_survey_after_two_leftovers`` pins
#: both writers to it.
SECOND_REL = ".factory/stories/E-9/S-9.03.md"


def _survey_after_two_leftovers(tmp_path: Path, second: str):
    """The same fast-route world with the route's SECOND story at its path
    beside the first: one story-draft step put both files at their paths
    (the method's Inputs and step 4: the route's stories and the readiness
    chores in one step), the step stopped `blocked`, kind `spec_gap`, on the
    first story's reversed clause, the decision opened and the person
    settled `not-a-gap`. The first story's file stands as the words say
    (``valid``: it validates but for a dangling_reference); ``second`` is
    what the stop leaves at the second story's path -- ``skeleton`` (its id
    alone, step 1 done for it and step 2 not yet) or ``valid``. Returns both
    rels, each file's bytes before the settle, and the next survey's
    answer."""
    from tests.unit import survey_build_project as sbp
    from tests.unit.story_ready import _story_file
    from tests.unit.test_fix_feature_dead_end import _cli, _person_cli, _survey, _world
    from vsdd.state import steps

    root, cid = _world(tmp_path, "trivial")
    _code, opened, _err = _survey(root)
    run_id = opened["run_id"]
    first = _story_file(root, "S-9.02", cycle=cid)
    second_rel = _skeleton(root, "S-9.03") if second == "skeleton" \
        else _story_file(root, "S-9.03", cycle=cid)
    assert first == DRAFT_REL, first
    assert second_rel == SECOND_REL, second_rel
    before = {rel: (root / rel).read_bytes() for rel in (first, second_rel)}
    record = {
        "step": {"run": run_id, "name": "story-draft", "workflow": "feature",
                 "subject": "", "attempt": 1, "method": "story"},
        "status": "blocked",
        "summary": "AC-1 reverses the Invariants clause of BC-1.00.001; "
                   "the drafts are left at their paths",
        "head": sbp.head_of(root),
        "artifacts": [first, second_rel],
        "gates": [],
        "data": {},
        "blocked": {"kind": "spec_gap",
                    "reason": "BC-1.00.001, Invariants: the criterion AC-1 "
                              "reverses the clause"},
    }
    steps.store_step(root, record, "vsdd-factory:story-writer", record["head"],
                     agent_id="ag-cfp75-r2")
    code, closed, _err = _cli(root, "checkpoint", "feature", "--run", run_id,
                              "--json")
    opened_ids = {one.get("id", "") if isinstance(one, dict) else one
                  for one in (closed.get("decisions") or [])}
    assert "spec-gap.feature" in opened_ids, closed
    code, _out, _err = _person_cli(root, "decide",
                                   f"spec-gap.feature@{cid}", "not-a-gap",
                                   "--", NOTE)
    assert code == 0, _err
    code, again, _err = _survey(root)
    return root, first, second_rel, before, code, again


def test_a_second_leftover_with_its_id_alone_still_refuses_the_next_survey(
        tmp_path):
    """Why the clause says EACH draft file: where one story-draft step put
    more than one story file at its path, a second story's skeleton left
    with its id alone still stops the next survey under every choice of the
    person -- ok false, no run, the second file named -- though the first
    story's file stands as the words say."""
    root, first, second, _before, _code, again = _survey_after_two_leftovers(
        tmp_path, "skeleton")
    assert again["ok"] is False, again
    assert again.get("run_id", "") == "", again
    assert second in again.get("error", ""), again
    assert "nothing committed; every changed file was refused" \
        in again.get("error", ""), again
    assert first not in again.get("error", ""), again
    assert (root / second).is_file()


def test_both_leftovers_brought_up_run_on(tmp_path):
    """The control: both files brought to where validate shows no problem
    but a dangling_reference, the next survey opens the run and each file
    stands byte for byte what the stop left."""
    root, first, second, before, _code, again = _survey_after_two_leftovers(
        tmp_path, "valid")
    assert again["ok"] is True, again
    assert again.get("run_id", ""), again
    assert (root / first).read_bytes() == before[first], first
    assert (root / second).read_bytes() == before[second], second
