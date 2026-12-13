"""ORCH-300, parts (2) and (3), the round co-final-product-509.

- the ingest's tasks of the steps ``contracts`` and ``synthesize`` name no
  closing command and say so: each task text ends with the script's one
  sentence, ``This task has no closing command: run no gate; `gates` is
  [].`` (part 2), so the methods recover-contracts.md and domain-spec.md,
  which run ``gate spec --only <part>`` only when the task ends with that
  command, send no product owner to the gate unasked, as the two real
  ingests of 2026-12-04 were;
- the remedy of the step-results rule's ``gate_result_mismatch`` block
  names the step's closing command only for a task that names one, and
  says ``gates`` is returned empty otherwise (part 3). The block's code,
  its exit and its first sentence keep every byte, as does the ORCH-725
  branch (the landed tests of tests/hooks/test_fix_unanchored_severe_
  finding.py hold those, and run beside this file).

The task texts are read from the script's own region the way the landed
test of the ingest's tasks reads them (tests/unit/test_ingest_tasks_
products.py); the remedy is played through the real hook with the landed
hook test's own forms (tests/hooks/test_step_results.py: story_project,
gate_entry, a_result, call, stored). Red at this round's base, measured
by the fifty-third free sweep's own plays on commit b2928800841f (the
play files measure-orch-300-part-2-the-task-texts.json and
measure-orch-300-part-3-the-rules-remedy.json: neither task text said
``no closing command``; a passing gate entry with no record was told
``Instead: Run the step's closing command (vsdd gate ...) and return its
output unchanged.`` with no clause).

Standard library only; nothing above the tree next/ is read."""

from __future__ import annotations

from tests.hooks import rule_projects
from tests.hooks.test_step_results import a_result, call, gate_entry, stored
from tests.unit.test_ingest_tasks_products import (
    CONTRACTS_SENTENCE,
    MODULE_MAP_SENTENCE,
    _constant,
    _own_region,
    _row_block,
    _synthesize_step,
)

SENTENCE = "This task has no closing command: run no gate; `gates` is []."
CONSTANT = "NO_CLOSING_COMMAND"
REMEDY = (
    "Run the step's closing command (vsdd gate ...) and return its output "
    "unchanged when the task names one; otherwise return `gates` empty."
)


def test_the_script_holds_the_sentence_as_one_constant() -> None:
    """The sentence stands once, as one constant of the script's own region."""
    assert _constant(CONSTANT) == SENTENCE
    region = _own_region()
    assert region.count("${" + CONSTANT + "}") == 2, (
        "the sentence is joined at exactly two tasks"
    )


def test_contracts_task_ends_with_the_sentence() -> None:
    """The contracts row's task ends with the no-closing-command sentence."""
    row = _row_block(_own_region(), "['contracts', 'product-owner', 'recover-contracts',")
    assert MODULE_MAP_SENTENCE in row, "the contracts row lost its module map sentence"
    assert row.endswith("${" + CONSTANT + "}`"), (
        f"the contracts task ends: {row[-120:]!r}"
    )
    rendered = row.replace("${" + CONSTANT + "}", SENTENCE)
    assert rendered.endswith("in the map. " + SENTENCE + "`"), (
        f"the contracts task ends: {rendered[-120:]!r}"
    )


def test_synthesize_task_ends_with_the_sentence() -> None:
    """The synthesize step's task ends with the no-closing-command sentence."""
    step = _synthesize_step()
    assert CONTRACTS_SENTENCE in step, "the domain task lost its recovered contracts sentence"
    assert "${" + CONSTANT + "}`," in step, (
        "the domain task does not end with the constant"
    )
    rendered = step.replace("${" + CONSTANT + "}", SENTENCE)
    assert CONTRACTS_SENTENCE + " " + SENTENCE + "`," in rendered, (
        "the domain task's last sentence is not the no-closing-command sentence"
    )


def test_the_remedy_names_the_closing_command_only_when_the_task_names_one(tmp_path) -> None:
    """gate_result_mismatch's remedy carries both clauses of part (3)."""
    p = rule_projects.story_project(tmp_path)
    forged = dict(gate_entry(p), evidence="../../etc/passwd")
    code, err, _rendered = call(p, a_result(p, gates=[forged]))
    assert code == 10, err
    assert "step-results/gate_result_mismatch" in err, err
    assert REMEDY in err, err


def test_a_result_whose_gates_is_empty_is_stored_with_no_word(tmp_path) -> None:
    """A result whose `gates` is the empty list is stored, saying nothing."""
    p = rule_projects.story_project(tmp_path)
    code, err, _rendered = call(p, a_result(p, gates=[]))
    assert code == 0, err
    assert stored(p) is not None, err
