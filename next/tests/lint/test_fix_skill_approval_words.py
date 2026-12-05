"""ORCH-507 (fix-skill-approval-words-1): the approval clause of the brief,
review and defer skills says who asks -- the platform, when the scope does
not allow the call -- and says the session runs the line without asking for
the approval the platform asks for (the model the drive and decide skills
already use); the brief's
step 8 makes the person's word that the draft is ready the word for the
product-owner pass and for the checkpoint, both run with no further
question to the person.

Read through the unit's own reader, ``tests.unit.test_skills_authoring_
support``: the shipped files are compared with the constants the unit
pins, and the old unconditional sentence -- a line that says the lines or
the session ask for the person's approval with no condition -- is refused.

Written red on the base (commit 2faaed0e2), before the change.
"""

from __future__ import annotations

import re

from tests.unit import test_skills_authoring_support as S

#: The command spans each approval clause backticks, and nothing else: every
#: backticked span of the clause is read as a command the gate answers ``ask``
#: for, so the clause may not backtick a word that is no command of its block.
COMMAND_SPANS = {
    "brief": ("new brief", "checkpoint brief"),
    "review": ("review prepare",),
    "defer": ("defer add", "defer list", "retire"),
}


def _clauses(body: str) -> list[str]:
    """The approval clauses of one file, by the lint's own rule: the prose
    lines that hold both ``ask`` and ``approval``."""
    return [
        line.strip()
        for line in S.prose_of(body).split("\n")
        if "ask" in line and "approval" in line
    ]


def test_approval_clause_says_who_asks():
    """Each of the three clauses is the pinned sentence, word for word: it
    conditions the asking on the scope, names the platform as the one that
    asks, and tells the session to run the line without asking for that
    approval itself."""
    for name in ("brief", "review", "defer"):
        _front, body = S.skill(name)
        clauses = _clauses(body)
        assert len(clauses) == 1, (name, clauses)
        clause = S.folded(clauses[0])
        assert clause == S.folded(S.ASKS_APPROVAL[name]), (name, clause)
        assert clause.startswith("Unless the scope allows the call"), (name, clause)
        assert "the platform ask" in clause, (name, clause)
        assert "run them without asking for that approval yourself" in clause, (name, clause)
        spans = tuple(re.findall(r"`([^`]+)`", clause))
        assert spans == COMMAND_SPANS[name], (name, spans)


def test_brief_step_eight_the_persons_word_stands_for_both():
    """Step 8 of the brief makes the person's word that the draft is ready
    the word for the product-owner pass and for the checkpoint: both run
    with no further question to the person, the step's other duties stand,
    and the step is no second approval clause."""
    _front, body = S.skill("brief")
    steps = [
        line.strip() for line in S.prose_of(body).split("\n")
        if "8. On `done`:" in line
    ]
    assert len(steps) == 1, steps
    step = S.folded(steps[0])
    assert step == S.folded(S.DONE_STEP), step
    assert "the person's word that the draft is ready" in step, step
    assert "the word for the product-owner pass and for the checkpoint" in step, step
    assert "no further question to the person" in step, step
    # The rest of the step stands: the two command lines, the relay, and the
    # blocked handling are the step's own words.
    assert "run line 3, then line 4" in step, step
    assert "relay `status`, the open decision and `next` as printed" in step, step
    assert "give the person the reason; the draft is saved" in step, step
    # The one-approval-clause rule of the lint's reader is kept: step 8 is
    # no second prose line holding both ``ask`` and ``approval``.
    assert not ("ask" in step and "approval" in step), step


def test_no_unconditional_ask_for_approval():
    """The old form is gone: no prose line of the three skills says that the
    lines or the session ask for the person's approval without the
    condition -- every such line conditions the asking on the scope."""
    offenders: list[str] = []
    for name in ("brief", "review", "defer"):
        _front, body = S.skill(name)
        for line in S.prose_of(body).split("\n"):
            folded = S.folded(line)
            if "ask for the person's approval" in folded.lower():
                if "unless the scope allows" not in folded.lower():
                    offenders.append(f"{name}: {folded}")
    assert offenders == [], offenders


def test_step_questions_stand_and_each_tail_names_the_approval():
    """The two steps that put a question of their own in front of one gated
    line keep it -- the brief's step 1 goes on only on a yes, the defer's
    step 3 retires an entry matched by its words on a yes -- and each
    clause's tail names the approval, so the Rules sentence leaves those
    questions standing (fix-skill-approval-words-C1-1)."""
    _front, body = S.skill("brief")
    step1 = [
        line.strip() for line in S.prose_of(body).split("\n")
        if line.strip().startswith("1. Run line 1.")
    ]
    assert len(step1) == 1, step1
    step1 = S.folded(step1[0])
    assert "Go on?" in step1, step1
    assert "go on only on a yes" in step1, step1
    _front, body = S.skill("defer")
    step3 = [
        line.strip() for line in S.prose_of(body).split("\n")
        if line.strip().startswith("3. `resolve`:")
    ]
    assert len(step3) == 1, step3
    step3 = S.folded(step3[0])
    assert "show it and retire it on a yes" in step3, step3
    assert "show the candidates and ask" in step3, step3
    for name in ("brief", "review", "defer"):
        _front, body = S.skill(name)
        clauses = _clauses(body)
        assert len(clauses) == 1, (name, clauses)
        clause = S.folded(clauses[0])
        assert "run them without asking for that approval yourself" in clause, (name, clause)
        assert "do not ask first" not in clause, (name, clause)
