"""The store-refusal fix lines of the step-results rule, as the real hook
entry emits them (ORCH-1546, the round's (S1)): one fix line for each cause
the store refuses a step result with, its words read from the store's own
sentence — the summary refused for its length named in figures, the cause
that made the first real greenfield leg lose a step (five refusals in a row
ended the agent). The causes the answer-again line is true of keep it, and
the store cuts no summary: the limit of 600 characters stands and a summary
of 600 is stored whole ((S2)).

Every cause that reaches ``rules/step_results.py::_refusal_fix``, measured
on the tree's base (33320a0d) by reading ``state/steps.py::store_step`` and
``state/store.py`` and playing each through the real hook entry: the origin
race (``not_shipped_run``), ``bad_identity``, ``unsafe_id``,
``run_not_live`` (the ended race's remedy is the ended run's, untouched),
``schema_invalid`` (the step-record schema; a done review method's data
against review-data; the store joins up to five problems of one refusal
with '; ', and the one Instead line names the remedy of each), and
``step_exists``, ``over_cap``. ``claim_not_held`` is a code the step store
cannot raise for a step record: the record is written under
``.factory/local/runs/<run>/steps/`` and ``state/claims.py::_relative``
returns ``None`` for every path under ``local/`` — ``local/`` is never
claimed — so the write-path guard passes without a check (measured on the
base: ``claims.py`` lines 574-575 and 724-733). The count is a reading,
asserted by no test here."""

from __future__ import annotations

import json

import pytest

from tests.hooks import rule_projects
from tests.hooks import runner_helpers as helpers
from tests.hooks.origin_steps import SHIPPED_ROW
from tests.hooks.test_runner import base_env
from vsdd.hooks import registry
from vsdd.state.steps import step_read

STEP_RESULTS = next(entry for entry in registry.RULES if entry.id == "step-results")

#: The refusal's remedy for a summary over its limit, word for word the
#: ruling's (ORCH-1546, (S1)); ``<n>`` and the maximum are the figures the
#: store's own sentence gives.
FIGURES = (
    "the summary is {n} characters: give at most {maximum}, two or three "
    "sentences; put the rest into data or the concern"
)

#: The answer-again line: the one remedy of the causes it is true of — a run
#: that is not live, an identity that is not the prompt's (raced, for the
#: store itself refuses after the liveness answer).
ANSWER_AGAIN = (
    "Answer again with a result the store takes: the run must be live "
    "and the identity the prompt gave."
)

#: A schema fault of another shape: the field is named, the sentence says
#: what it is to be.
SCHEMA_FIELD = (
    "Give what the sentence names as the sentence says, and return again."
)

#: The step's key already stored by another agent (decision D4).
STEP_EXISTS = (
    "The record of this step already stands from another agent: leave it "
    "standing and do not answer again; say in your last message that the "
    "step's result is stored."
)

#: Past the record cap: the sentence's bytes; the file step only where the
#: agent can take it.
RECORD_CAP = (
    "the record is {n} bytes: give at most {cap}; cut the largest field "
    "first, and where you can write files, carry its bulk in a file the "
    "artifacts name"
)

#: The tail of a compound refusal: beside the summary's figures, the rest of
#: the store's sentence followed as it says.
COMPOUND_TAIL = (
    "; and give what the rest of the sentence names as it says, then return again"
)


@pytest.fixture
def p(tmp_path_factory):
    """The surveyed story: a live run, a worktree, the plain [paths]."""
    return rule_projects.story_project(tmp_path_factory.mktemp("step-fix-lines"))


def instead_lines(err: str) -> list[str]:
    return [
        line[len("Instead: ") :] for line in err.splitlines() if line.startswith("Instead: ")
    ]


def call(p, result, *, agent_id="wf-step-3"):
    """The real hook entry, as the landed test of the rule calls it."""
    payload = helpers.payload("PreToolUse/structured-step.json")
    payload["cwd"] = str(p.root)
    payload["agent_id"] = agent_id
    payload["tool_input"] = result
    code, out, err = helpers.run_hook(
        payload, "gate", entries=(SHIPPED_ROW, STEP_RESULTS), env=base_env(p.root)
    )
    rendered = json.loads(out) if out.strip() else None
    return code, err, rendered


def a_result(p, **changes):
    result = rule_projects.step_result(p)
    result.update(changes)
    return result


@pytest.mark.parametrize("length", [1340, 747, 682, 629, 615])
def test_the_legs_five_summaries_get_the_figures(p, length):
    """The leg's five refused summaries (1340, 747, 682, 629 and 615
    characters) each get the remedy in figures, the figure the store's own
    sentence gives (ORCH-1546 (S1), red first through the real hook entry)."""
    code, err, _rendered = call(p, a_result(p, summary="x" * length))

    assert code == 10, err
    assert "step-results/schema_invalid" in err, err
    expected = FIGURES.format(n=length, maximum=600)
    assert instead_lines(err) == [expected], instead_lines(err)
    assert step_read(p.root, p.run, "story/S-9.01/implement.1") is None


def test_a_summary_beside_another_fault_carries_both_remedies(p):
    """The store joins up to five problems with '; ' (``state/store.py``
    writes the detail), so a summary refused over its limit beside another
    fault — here a status the schema's enum does not carry — is refused with
    a Why that names both. The one Instead line names the remedy of each:
    the figures for the summary, and the rest of the sentence followed as it
    says. Figures alone refuse the agent again: a shortened summary answers
    the status fault in nothing."""
    code, err, _rendered = call(p, a_result(p, status="fine", summary="x" * 700))

    assert code == 10, err
    assert "step-results/schema_invalid" in err, err
    expected = FIGURES.format(n=700, maximum=600) + COMPOUND_TAIL
    assert instead_lines(err) == [expected], instead_lines(err)


def test_a_summary_at_the_limit_stores_whole(p):
    """The store cuts no summary (ORCH-1546 (S2)): a summary of exactly 600
    characters is stored whole, uncut; one of 601 is refused (the
    parametrized 615 refuses with the figures)."""
    summary = "x" * 600
    code, err, _rendered = call(p, a_result(p, summary=summary))

    assert code == 0, err
    record = step_read(p.root, p.run, "story/S-9.01/implement.1")
    assert record is not None, err
    assert record["summary"] == summary, len(record["summary"])


def test_an_identity_fault_keeps_the_answer_again_line(p):
    """The causes the answer-again line is true of keep it (ORCH-1546 (S1)):
    a step identity that is not the prompt's — here an attempt below 1 —
    answers again."""
    result = a_result(p)
    result["step"] = {**result["step"], "attempt": 0}
    code, err, _rendered = call(p, result)

    assert code == 10, err
    assert "step-results/bad_identity" in err, err
    assert instead_lines(err) == [ANSWER_AGAIN], instead_lines(err)


def test_a_result_already_stored_by_another_agent_names_the_record(p):
    """A second write of the same key from another agent is refused
    ``step_exists``, and the remedy names the standing record, not an answer
    again — answering again is what the refusal refuses."""
    code, err, _rendered = call(p, a_result(p))
    assert code == 0, err

    code, err, _rendered = call(p, a_result(p, summary="the twin's answer"),
                                agent_id="wf-step-9")

    assert code == 10, err
    assert "step-results/step_exists" in err, err
    assert instead_lines(err) == [STEP_EXISTS], instead_lines(err)


def test_another_schema_fault_names_the_field(p):
    """A schema fault of another shape than the summary's length — here a
    status the schema's enum does not carry — gets a line of its own that
    names what to change, read from the store's sentence."""
    code, err, _rendered = call(p, a_result(p, status="fine"))

    assert code == 10, err
    assert "step-results/schema_invalid" in err, err
    assert instead_lines(err) == [SCHEMA_FIELD], instead_lines(err)


def test_a_record_past_the_cap_names_the_bytes(p):
    """Past the record's cap of 64,000 bytes the remedy is in figures read
    from the store's sentence: the record's bytes and the cap."""
    code, err, _rendered = call(p, a_result(p, data={"blob": "x" * 70_000}))

    assert code == 10, err
    assert "step-results/over_cap" in err, err
    lines = instead_lines(err)
    assert len(lines) == 1, lines
    assert lines[0].startswith("the record is "), lines
    assert lines[0].endswith(
        "cut the largest field first, and where you can write files, "
        "carry its bulk in a file the artifacts name"
    ), lines
    assert ": give at most 64000; " in lines[0], lines
