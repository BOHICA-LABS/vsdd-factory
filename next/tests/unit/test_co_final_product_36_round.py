"""The close-out round co-final-product-36 (fix-plan-schedule-loop-r2-C2-1).

The write judge (``state/artifacts.py::_check_criteria``) reads a story's
``contracts`` the way ``criteria_unread`` has read it since r2-C1-4 — the
list when it is a list, one stripped id when it is a non-empty string, and
empty otherwise — through the one shared helper ``contracts_listed``. A
feature story with ``contracts: BC-1.01.001`` and the heading
``### AC-1 (BC-1.01.001)`` draws no ``criterion_contract`` refusal that
lists the id's characters (``B, C, -, 1, ., 0, 1, ., 0, 0, 1``); the
truthful ``frontmatter_invalid`` for the string form stands. For a list,
every answer of the write judge is byte for byte the base's.

co-final-product-36-C1-1 extends the reading: a non-empty string is split at
its commas, each piece stripped and the empty ones dropped, as ``criteria``
cuts a heading's parenthesis — a single id stays one id, and a bare comma
string of two ids is never read as one long id.
"""

from __future__ import annotations

from tests.unit import gate_plan_project as gp
from tests.unit._repo import set_keys
from vsdd.config import loads
from vsdd.gates import gate_plan
from vsdd.state import artifacts
from vsdd.state.locks import run_begin

STORY_REL = ".factory/stories/E-9/S-9.01.md"


def _judge_story_text(contracts_line: str) -> str:
    """One well-formed feature story, its `contracts:` line given verbatim."""
    return (
        "---\n"
        "id: S-9.01\n"
        "title: Add the counted values\n"
        "status: draft\n"
        "cycle: C-1\n"
        "kind: feature\n"
        "priority: P1\n"
        "criticality: high\n"
        f"{contracts_line}\n"
        "---\n\n"
        "## Acceptance criteria\n\n"
        "### AC-1 (BC-2.03.007)\n\n"
        "The total grows by the counted values.\n"
    )


def _codes(problems) -> list[str]:
    return [p.code for p in problems]


def _project(tmp_path):
    """The planning-gate project whose lacks no chore meets."""
    root = gp.project(tmp_path)
    set_keys(root, "paths", source=["gone/**"])
    set_keys(root, "commands", test="", test_report="")
    return root


def _measure(root) -> dict:
    """The `--story` measure of S-1.01 on a plan run of its own."""
    record = run_begin(root, scope="plan", workflow="plan", subject="",
                       session=gp.SESSION, cycle="c-1")
    assert record["ok"] is True, record
    begun = record["run"]
    run_id = str(begun["id"] if isinstance(begun, dict) else begun)
    return gate_plan.measure_story(root, "S-1.01", run_id)


def test_a_string_contracts_never_draws_a_character_list_refusal():
    """fix-plan-schedule-loop-r2-C2-1, at the write judge: `contracts:` given
    as one string, with the criterion naming exactly that id, answers only the
    truthful frontmatter_invalid — never a criterion_contract refusal that
    names the id's characters."""
    found = artifacts.check_text(
        STORY_REL, _judge_story_text("contracts: BC-2.03.007"),
        config=loads("schema = 1\n"),
    )
    invalid = [p.message for p in found if p.code == "frontmatter_invalid"]
    assert invalid, found
    assert any("contracts is a list: write contracts: [A, B] on one line, [] for none"
               in one for one in invalid), invalid
    refusals = [p.message for p in found if p.code == "criterion_contract"]
    assert refusals == [], refusals
    characters = [p.message for p in found if "(B, C, -, 1" in p.message]
    assert characters == [], characters


def test_the_write_judges_list_answers_stand_byte_for_byte():
    """For a list of contracts every answer of the write judge is byte for
    byte the base's: a criterion naming a listed contract is silent, a
    criterion that names none of the listed contracts is refused with the
    base's sentence, a repeated id with the base's sentence."""
    good = {"contracts": ["BC-2.03.007"]}
    body = "### AC-1 (BC-2.03.007)\nThe total grows.\n"
    assert artifacts._check_criteria(STORY_REL, good, body) == []

    none_of = {"contracts": ["BC-2.03.007", "BC-2.03.008"]}
    body = "### AC-1 (BC-9.99.999)\nNothing names this.\n"
    found = artifacts._check_criteria(STORY_REL, none_of, body)
    assert [(p.code, p.message) for p in found] == [(
        "criterion_contract",
        "AC-1 names none of the story's contracts (BC-2.03.007, BC-2.03.008)",
    )], found

    twice = {"contracts": ["BC-2.03.007", "BC-2.03.008"]}
    body = "### AC-1 (BC-2.03.007)\n### AC-1 (BC-2.03.007)\nTwice told.\n"
    found = artifacts._check_criteria(STORY_REL, twice, body)
    assert [(p.code, p.message) for p in found] == [(
        "criterion_contract",
        "AC-1 appears 2 times; acceptance criteria are unique",
    )], found


def test_contracts_listed_reads_the_three_shapes():
    """The one shared helper: the list itself (every item str-mapped), one
    stripped id for a non-empty string, empty for everything else."""
    read = artifacts.contracts_listed
    assert read({"contracts": ["BC-1.01.001", 7]}) == ["BC-1.01.001", "7"]
    assert read({"contracts": "  BC-1.01.001  "}) == ["BC-1.01.001"]
    assert read({"contracts": ""}) == []
    assert read({"contracts": "   "}) == []
    assert read({"contracts": None}) == []
    assert read({}) == []


def test_criteria_unreads_sentence_survives_the_shared_reading():
    """r2-C1-4's sentence is carried whole through the shared helper: the id
    named by a string `contracts` reaches the no_criterion sentence, and the
    list form answers the very same sentence."""
    sentence = (
        "the story lists BC-1.01.001 and holds no criterion heading: a criterion "
        "is written `### AC-<N> (BC-1.01.001)` on a line of its own, its outcome "
        "on the lines below"
    )
    for value in (["BC-1.01.001"], "BC-1.01.001"):
        out = artifacts.criteria_unread(
            {"contracts": value}, "Prose, and no criterion heading.\n", tests_stage=True)
        assert out == [("no_criterion", sentence)], (value, out)
    out = artifacts.criteria_unread(
        {"contracts": []}, "Prose, and no criterion heading.\n", tests_stage=True)
    assert out == [("no_criterion", (
        "the story holds no criterion heading: a criterion that traces to no contract "
        "is written `### AC-<N>` alone on a line of its own, its outcome on the lines below"
    ))], out


def test_the_plan_gate_draws_no_character_list_refusal(tmp_path):
    """fix-plan-schedule-loop-r2-C2-1, through gate_plan.measure_story: the
    string `contracts` story whose criterion names the id draws the
    frontmatter_invalid refusal and no criterion_contract refusal."""
    root = _project(tmp_path)
    text = gp.story_md("S-1.01").replace(
        "contracts: [BC-1.01.001]", "contracts: BC-1.01.001")
    assert "contracts: BC-1.01.001\n" in text
    gp.write_story(root, "S-1.01", text)
    result = _measure(root)
    failures = result["failures"]
    assert result["passed"] is False, failures
    assert any("contracts is a list" in one for one in failures), failures
    named = [one for one in failures
             if "names none of the story's contracts" in one or "(B, C, -, 1" in one]
    assert named == [], failures


def test_the_list_form_still_passes_the_plan_gate(tmp_path):
    """The well-formed list form measures as before: the story passes, with no
    criterion_contract refusal anywhere in the answer. The project scaffold
    already holds the default S-1.01, `contracts: [BC-1.01.001]` with its
    `### AC-1 (BC-1.01.001)` heading."""
    root = _project(tmp_path)
    result = _measure(root)
    assert result["passed"] is True, result["failures"]
    named = [one for one in result["failures"]
             if "names none of the story's contracts" in one]
    assert named == [], result["failures"]


def test_a_comma_string_contracts_never_denies_the_named_id():
    """co-final-product-36-C1-1, at the write judge: `contracts:` given as a
    bare comma string of two ids, with a criterion naming one of them, draws
    the truthful frontmatter_invalid and no criterion_contract refusal that
    denies an id the criterion does name."""
    found = artifacts.check_text(
        STORY_REL, _judge_story_text("contracts: BC-2.03.007, BC-2.03.008"),
        config=loads("schema = 1\n"),
    )
    invalid = [p.message for p in found if p.code == "frontmatter_invalid"]
    assert invalid, found
    assert any("contracts is a list: write contracts: [A, B] on one line, [] for none"
               in one for one in invalid), invalid
    refusals = [p.message for p in found if p.code == "criterion_contract"]
    assert refusals == [], refusals


def test_a_comma_string_contracts_still_refuses_the_unnamed_criterion():
    """The bound of co-final-product-36-C1-1: a criterion that names none of
    the bare comma string's ids is still refused, the ids joined as they were
    written."""
    found = artifacts.check_text(
        STORY_REL,
        _judge_story_text("contracts: BC-2.03.007, BC-2.03.008").replace(
            "### AC-1 (BC-2.03.007)", "### AC-1 (BC-9.99.999)"),
        config=loads("schema = 1\n"),
    )
    refusals = [(p.code, p.message) for p in found if p.code == "criterion_contract"]
    assert refusals == [(
        "criterion_contract",
        "AC-1 names none of the story's contracts (BC-2.03.007, BC-2.03.008)",
    )], refusals


def test_contracts_listed_splits_a_bare_comma_string():
    """co-final-product-36-C1-1, at the helper: a bare comma string is read at
    its commas, each piece stripped and the empty ones dropped; a single id
    stays one id; the list branch is untouched."""
    read = artifacts.contracts_listed
    assert read({"contracts": " BC-1.01.001, BC-1.01.002 "}) == ["BC-1.01.001", "BC-1.01.002"]
    assert read({"contracts": "BC-1.01.001,"}) == ["BC-1.01.001"]
    assert read({"contracts": " , "}) == []
    assert read({"contracts": "  BC-1.01.001  "}) == ["BC-1.01.001"]
    assert read({"contracts": ["BC-1.01.001, BC-1.01.002"]}) == ["BC-1.01.001, BC-1.01.002"]


def test_criteria_unreads_sentence_holds_the_comma_strings_first_id():
    """The no_criterion sentence, fed the bare comma string, names the ids
    whole and teaches the form with the first of them, not with one long
    comma-bearing id."""
    out = artifacts.criteria_unread(
        {"contracts": "BC-1.01.001, BC-1.01.002"},
        "Prose, and no criterion heading.\n", tests_stage=True)
    assert out == [("no_criterion", (
        "the story lists BC-1.01.001, BC-1.01.002 and holds no criterion heading: a criterion "
        "is written `### AC-<N> (BC-1.01.001)` on a line of its own, its outcome on the lines below"
    ))], out
