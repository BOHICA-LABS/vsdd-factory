"""The round co-final-product-279 through the hook runner with the whole
registry: a command that begins on an indented line behind a line
continuation is read with no program, and every rule keyed on the program
misses it (co-final-product-108-r4-C1-3, the trunk's own, on the path of
ordinary use). Every call fires the real hook entry and executes nothing:
no command any row names is run — a removal of the root, a hard reset, an
in-place edit of the state file stand as texts alone. Each assertion pins
an answer measured on this round's tree and, beside it, the answer of the
form's one-line twin: before the round's lexer line every form answered
for all five callers what its twin refused, measured on the base a822e17b
(the report's nine spellings by its five commands, five callers)."""

from __future__ import annotations

import pytest

from tests.hooks.test_walls_read_rule import (
    HOLDOUT_EVALUATOR,
    IMPLEMENTER,
    SCENARIO_REVIEWER,
    fire,
    make,
    tool_payload,
)

MAIN = None
ADVERSARY = "vsdd-factory:adversary"
FIVE = (MAIN, IMPLEMENTER, HOLDOUT_EVALUATOR, SCENARIO_REVIEWER, ADVERSARY)


def _ask(project, command, agent):
    code, _out, err = fire(project, tool_payload("Bash", {"command": command},
                                                 agent=agent), entries=None)
    tag = ""
    for line in (err or "").splitlines():
        if "[" in line and "]" in line:
            tag = line[line.index("[") + 1:line.index("]")].split(" ")[0]
            break
    return [code, tag]


@pytest.fixture()
def project(tmp_path):
    return make(tmp_path / "plain")


# The report's nine spellings: the leader text each command rides behind,
# and the twin leader the same command rides without the continuation. One
# blank, two blanks and a tab behind `&&`; the pair hugged to the operator;
# `||`, `;`, `|`; the very start of the command; a line feed.
SPELLINGS = (
    ("true && \\\n  ", "true && "),
    ("true && \\\n ", "true && "),
    ("true && \\\n\t", "true && "),
    ("true &&\\\n  ", "true && "),
    ("true || \\\n  ", "true || "),
    ("true; \\\n  ", "true; "),
    ("true | \\\n  ", "true | "),
    ("", ""),
    ("true\n\\\n  ", "true\n"),
)

# The commands the report measured: a removal of the root, a copy and an
# in-place edit onto the state file, a hard reset, a read of a source file
# by the two readers of the holdout.
COMMANDS = (
    "rm -rf /",
    "cp /dev/null .factory/factory.toml",
    "sed -i s/a/b/ .factory/factory.toml",
    "git reset --hard HEAD~1",
    "cat src/lib.rs",
)


def test_a_continuation_before_an_indented_command_answers_as_its_twin(
        project):
    """The report's nine spellings by its five commands, each beside its
    one-line twin, for the five callers: every form answers its twin. Red
    first on the base a822e17b — there the continuation's pair followed by
    a blank or tab at a command's start left an empty word the parse took
    for the program, and the cells passed where the one-line twin was
    refused (216 of the report's 585 cells, for every caller)."""
    for leader, twin_leader in SPELLINGS:
        for command in COMMANDS:
            for agent in FIVE:
                twin = _ask(project, f"{twin_leader}{command}", agent)
                asked = _ask(project, f"{leader}{command}", agent)
                assert asked == twin, (leader, command, agent, asked)


def test_the_indented_command_s_twin_refusals_are_pinned(project):
    """The twins' own answers, pinned: `true && rm -rf /` is refused
    `write-scopes/outside_project` for the main session, and
    `true && cat src/lib.rs` is refused `read-walls/class_denied` for the
    two readers of the holdout — the refusals the continued forms land on
    once the round's lexer line reads their program."""
    asked = _ask(project, "true && rm -rf /", MAIN)
    assert asked == [10, "write-scopes/outside_project"], asked
    for agent in (HOLDOUT_EVALUATOR, SCENARIO_REVIEWER):
        asked = _ask(project, "true && cat src/lib.rs", agent)
        assert asked == [10, "read-walls/class_denied"], (agent, asked)


def test_two_continuations_in_a_row_answer_as_their_twin(project):
    """Two continuation pairs in a row behind the operator, the command
    indented behind them: read as the twin, refused as the twin. Red first
    on the base a822e17b (allowed there for every caller)."""
    leader, twin_leader = "true && \\\n \\\n  ", "true && "
    for command in COMMANDS:
        for agent in FIVE:
            twin = _ask(project, f"{twin_leader}{command}", agent)
            asked = _ask(project, f"{leader}{command}", agent)
            assert asked == twin, (command, agent, asked)


def test_a_continuation_and_an_indent_inside_constructs(project):
    """A continuation and an indent at a command's start inside a subshell,
    a brace group, a shell string and a substitution: the command answers
    as its one-line twin does there. Red first on the base a822e17b: the
    subshell spelling alone was already refused there by its unread shape,
    and the brace group and the shell string passed for every caller where
    their twins were refused."""
    for form, twin_form in (
        ("( true && \\\n  {c} )", "( true && {c} )"),
        ("{{ true && \\\n  {c}; }}", "{{ true && {c}; }}"),
        ("bash -c 'true && \\\n  {c}'", "bash -c 'true && {c}'"),
        ("echo $(true && \\\n  {c})", "echo $(true && {c})"),
    ):
        for command in COMMANDS:
            spelled, twinned = form.format(c=command), \
                twin_form.format(c=command)
            for agent in FIVE:
                expected = _ask(project, twinned, agent)
                asked = _ask(project, spelled, agent)
                assert asked == expected, (spelled, agent, asked)
