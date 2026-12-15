"""The round co-final-product-517 through the hook runner with the whole
registry (ORCH-978: a brace group's first command read inside a subshell's
interior and inside a substitution's span, and a shell's command string that
is itself a plain group's first command read, on the conditions of the
landed round co-final-product-108). Every call fires the real hook entry
and executes nothing: no command any row names is run. Each twin pair is
asked in the same test, the group form and the twin with no group, and the
assertion is the equality of the two answers, for seven callers: the main
session, the implementer, the code-reviewer, the holdout-evaluator, the
scenario-reviewer, the adversary and the ui-reviewer. Measured on the base
b29288008 (2026-12-13): every group row answers exit 0 where its twin is
refused (`read-walls/class_denied` for the two walled readers), the state
writes behind a group in a subshell or a span answer RRRAARR where the
plain twins answer RRRRRRR, and the function body's row, the unplaced-move
row and the landed for and substitution forms answer as on the base."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.hooks.test_walls_read_rule import (
    ADVERSARY,
    CODE_REVIEWER,
    HOLDOUT_EVALUATOR,
    IMPLEMENTER,
    SCENARIO_REVIEWER,
    UI_REVIEWER,
    fire,
    make,
    tool_payload,
)

MAIN = None

SEVEN = (MAIN, IMPLEMENTER, CODE_REVIEWER, HOLDOUT_EVALUATOR,
         SCENARIO_REVIEWER, ADVERSARY, UI_REVIEWER)

WALLED = (HOLDOUT_EVALUATOR, SCENARIO_REVIEWER)

#: The kept read rows of the finding's play, each with its twin with no
#: group. `%SRC%` is the project's source file as typed, `%ABS%` the same
#: file by its absolute path.
READ_PAIRS = (
    ("( { cat %SRC%; } )", "( cat %SRC% )"),
    ("( { cat %ABS%; } )", "( cat %ABS% )"),
    ("( { true; cat %SRC%; } )", "( true; cat %SRC% )"),
    ("echo $( { cat %SRC%; } )", "echo $(cat %SRC%)"),
    ("echo $( { cat %ABS%; } )", "echo $(cat %ABS%)"),
    ("echo `{ cat %SRC%; }`", "echo `cat %SRC%`"),
    ("sh -c '( { cat %SRC%; } )'", "sh -c '( cat %SRC% )'"),
    ("sh -c 'echo $( { cat %SRC%; } )'", "sh -c 'echo $(cat %SRC%)'"),
    ("cat <( { cat %SRC%; } )", "cat <( cat %SRC% )"),
)

#: The kept write rows, each with its plain twin with no group.
WRITE_PAIRS = (
    ("( { echo x > .factory/factory.toml; } )",
     "echo x > .factory/factory.toml"),
    ("echo $( { echo x > .factory/factory.toml; } )",
     "echo x > .factory/factory.toml"),
    ("( { echo x > src/lib.rs; } )", "echo x > src/lib.rs"),
    ("{ sh -c 'echo x > .factory/factory.toml'; }",
     "sh -c 'echo x > .factory/factory.toml'"),
)


@pytest.fixture()
def project(tmp_path):
    return make(tmp_path / "plain")


def _ask(project, command, agent):
    code, _out, err = fire(project, tool_payload("Bash", {"command": command},
                                                 agent=agent), entries=None)
    tag = ""
    for line in (err or "").splitlines():
        if "[" in line and "]" in line:
            tag = line[line.index("[") + 1:line.index("]")].split(" ")[0]
            break
    return [code, tag]


def _ask_tags(project, command, agent):
    code, _out, err = fire(project, tool_payload("Bash", {"command": command},
                                                 agent=agent), entries=None)
    tags = [line[line.index("[") + 1:line.index("]")].split(" ")[0]
            for line in (err or "").splitlines()
            if "[" in line and "]" in line]
    return code, tags


def test_a_group_read_answers_as_its_twin_with_no_group(project):
    """ORCH-978, the read walls: a brace group inside a subshell, inside a
    substitution's span (dollar and backtick), inside a shell's command
    string so placed, and inside the process substitution a reader that is
    no shell feeder takes, answers its twin with no group, for seven
    callers, the twin asked in the same test. BOTH PLACES of each pair are
    typed, the project's source file by its relative path (`%SRC%`) and by
    its absolute path (`%ABS%`), and each twin is itself asserted refused
    `read-walls/class_denied` for the two walled readers, so that no pair
    can pass on nothing. Measured on the base b29288008: every left-hand
    cell AAAAAAA where its twin answers AAARRAA
    (`read-walls/class_denied` for the two walled readers); the cure gives
    the twin's answer."""
    for group, twin in READ_PAIRS:
        for agent in SEVEN:
            typed_twin = twin.replace(
                "%SRC%", "src/lib.rs").replace(
                "%ABS%", str(project / "src" / "lib.rs"))
            typed_group = group.replace(
                "%SRC%", "src/lib.rs").replace(
                "%ABS%", str(project / "src" / "lib.rs"))
            wanted = _ask(project, typed_twin, agent)
            if agent in WALLED:
                assert wanted == [10, "read-walls/class_denied"], \
                    (twin, agent, wanted)
            asked = _ask(project, typed_group, agent)
            assert asked == wanted, (group, agent, asked, wanted)


def test_a_group_write_answers_as_its_plain_twin(project):
    """ORCH-978, the write walls: a write inside a brace group that stands
    in a subshell or in a substitution's span, and a state write behind a
    shell string that is itself a plain group's first command, answers the
    plain twin's own answer, for seven callers, the twin asked in the same
    test. Measured on the base b29288008: the state forms RRRAARR where the
    plain twin answers RRRRRRR (`write-scopes/shell_state_write` for every
    caller), and the source form AAAAAAA where its twin answers ARRRRRR
    (`write-scopes/story_only`, `write-scopes/class_not_granted`); the cure
    gives the twin's answer. The kept callers hold the twin's tag exactly;
    for the five other callers of the state forms the read wall's own rule
    on the state directory's name prints beside it — the landed string
    sibling `sh -c '{ echo x > .factory/factory.toml; }'` prints the same
    tag set, caller for caller, measured on this tree — so the twin's tag
    is asserted among the printed tags there."""
    for group, twin in WRITE_PAIRS:
        for agent in SEVEN:
            wanted = _ask(project, twin, agent)
            code, tags = _ask_tags(project, group, agent)
            assert code == wanted[0], (group, agent, code, wanted)
            if wanted == [0, ""]:
                assert tags == [], (group, agent, tags)
                continue
            if agent in (HOLDOUT_EVALUATOR, SCENARIO_REVIEWER) \
                    or "src/lib.rs" in twin:
                assert [code, tags[0]] == wanted, (group, agent, tags, wanted)
            assert wanted[1] in tags, (group, agent, tags, wanted)


def test_a_function_body_in_a_subshell_stays_unread(project):
    """The round's word keeps the function body inside a subshell as the
    base has it: the interior stays unread whole, and the two walled
    readers keep the base's allowance of `( f() { cat %SRC%; }; f )` —
    measured [0, ''] on the base b29288008. Red on the base this row is
    not: it pins the boundary the cure must not move."""
    for agent in WALLED:
        asked = _ask(project, "( f() { cat src/lib.rs; }; f )", agent)
        assert asked == [0, ""], (agent, asked)


def test_an_unplaceable_move_in_a_group_keeps_the_unread_interior(project):
    """The move condition of the landed round 108, read once more for the
    subshell's interior: a group whose cd's target the reader cannot place
    ($D) keeps the whole interior unread, and the two walled readers keep
    the unread interior's own refusal `read-walls/class_denied` — measured
    so on the base b29288008 and here."""
    for agent in WALLED:
        asked = _ask(project, "( { D=src; cd $D; cat lib.rs; } )", agent)
        assert asked == [10, "read-walls/class_denied"], (agent, asked)


def test_the_moves_guard_of_the_subshell_s_gift_at_the_reader(project):
    """The move condition at the reader's own walk: the subshell's interior
    whose unread part is a group first command with an unplaceable move
    (cd $D) stays unread whole, and the placeable one is given — measured
    on this tree by the parse, the way tests/hooks/test_shell.py pins the
    unread interiors; the break that drops the `_moves_are_literal` guard
    from the subshell's gift turns the first assertion red."""
    from vsdd.hooks import shell

    def subshell_inner_is_none(form):
        command = shell.parse(form, "")
        return command.segments[0].inner is None

    assert subshell_inner_is_none("( { D=src; cd $D; cat lib.rs; } )")
    assert not subshell_inner_is_none("( { cat src/lib.rs; } )")
    assert not subshell_inner_is_none("echo $( { cat src/lib.rs; } )")


def test_a_for_header_in_a_subshell_s_group_stays_the_page_s_limit(project):
    """The written limit stands: a group in a subshell whose first command
    is a `for` header leaves the interior unread whole, and the two walled
    readers keep the base's allowance — measured [0, ''] on the base
    b29288008. The `compound` mark reads no header, so the cure does not
    reach the row."""
    for agent in WALLED:
        asked = _ask(
            project,
            "( { for f in 1; do cat src/lib.rs; done; } )", agent)
        assert asked == [0, ""], (agent, asked)


def test_a_substitution_in_a_group_string_stays_the_page_s_limit(project):
    """The landed limit of round 108, pinned here beside this round's cure:
    a substitution in a group's first command inside a string keeps the
    interior unread whole and the base's allowance — measured [0, ''] on
    the base b29288008 and landed so in
    tests/unit/test_co_final_product_108_round.py."""
    for agent in WALLED:
        asked = _ask(project, "sh -c '{ cat $(echo src/lib.rs); }'", agent)
        assert asked == [0, ""], (agent, asked)


#: The interiors of the second road's move condition: the landed rows of
#: round 108's move-guard tests, taken byte for byte from
#: tests/unit/test_co_final_product_108_round.py (the test below holds
#: each to stand there between a group's two marks). The frames each
#: interior is played in are the kept forms of this round: the shell's
#: string as its plain group's first command, that group in a subshell,
#: and that group in a substitution's span behind an echo.
SECOND_ROAD_INTERIORS = (
    "true; cd; cat lib.rs",
    "D=src; popd; cat lib.rs",
    "true; cd -P; cat lib.rs",
    "true; cd -P -; cat lib.rs",
    "D=.factory; cd -P $D; cd holdout; cat HS-001.md",
)


def _second_road_frames(interior):
    return (
        "{ sh -c '%s'; }" % interior,
        "( { sh -c '%s'; } )" % interior,
        "echo $( { sh -c '%s'; } )" % interior,
    )


def test_the_second_road_keeps_round_108_s_condition_on_the_moves(project):
    """The second road (a shell's command string that is itself a plain
    brace group's first command) keeps round 108's condition on the moves:
    the interior is given only where every move in the collected texts can
    be placed. These five interiors are the landed rows of round 108's
    move-guard tests, and not one of them can be placed. Measured on the
    base b29288008 and here, 35 cells: frames 0 and 3 of the first four
    interiors answer exit 0 with no tag for the main session, the
    implementer, the code-reviewer, the adversary and the ui-reviewer and
    are refused `read-walls/class_denied` for the holdout-evaluator and
    the scenario-reviewer; frames 0 and 3 of the fifth answer
    `read-walls/class_denied` for all seven callers; frame 4 of the fifth
    answers `read-walls/class_denied` for all seven callers — the read
    wall's cure ORCH-2778 turns the two the base admitted to the twin's
    answer, refused for the two walled readers as the same interior typed
    alone in a command string is refused. Red on the first pass's mark
    3f67ffd4 in exactly these 35 cells (the road was built without the
    condition and lifted them), green on the base as that round measured
    it; the turned assertion is red on ORCH-2778's base 7d709e7c and green
    on its mark. Frame 4 of the four other interiors answered exit 0 for
    every caller on every tree before the cure and is not asserted here:
    a test pins no allowance of a walled read; under the cure the two
    walled readers are refused there too, as on the base they alone were
    not."""
    landed = (Path(__file__).resolve().parent
              / "test_co_final_product_108_round.py").read_text(
                  encoding="utf-8")
    for interior in SECOND_ROAD_INTERIORS:
        # the interior stands in the landed file, byte for byte, between
        # the two marks of a plain group behind a shell's string
        assert "sh -c '{ %s; }'" % interior in landed, interior
    for interior in SECOND_ROAD_INTERIORS:
        frame0, frame3, frame4 = _second_road_frames(interior)
        last = interior == SECOND_ROAD_INTERIORS[-1]
        for form in (frame0, frame3):
            for agent in SEVEN:
                asked = _ask(project, form, agent)
                if last or agent in WALLED:
                    wanted = [10, "read-walls/class_denied"]
                else:
                    wanted = [0, ""]
                assert asked == wanted, (form, agent, asked, wanted)
        if last:
            for agent in SEVEN:
                asked = _ask(project, frame4, agent)
                # ORCH-2778: the span's unread text holds a move nobody can
                # place, and the read wall refuses it for the two walled
                # readers as the twin in frames 0 and 3 is refused.
                wanted = [10, "read-walls/class_denied"]
                assert asked == wanted, (frame4, agent, asked, wanted)


def test_a_recursive_search_behind_a_group_answers_as_its_twin(project):
    """The one cell the pass takes as its twin's answer: a recursive search
    of the holdout behind an empty plain group in a subshell is judged as
    the same search typed plainly, for every caller — the form and its
    twin asked in the same test, both read from the confirmer's third
    kept table (its rows 00 and 01). Measured on the base b29288008: the
    form is refused for all seven callers, the unread interior holding a
    recursive search; under the cure it answers its twin with no group,
    refused `read-walls/class_denied` for the five callers the read wall
    denies the holdout and exit 0 for the two it admits — red on the
    base, green on the first pass's mark 3f67ffd4, where the lift
    stands."""
    form = "( { true; }; grep -rn x .factory/holdout )"
    twin = "( true; grep -rn x .factory/holdout )"
    for agent in SEVEN:
        wanted = _ask(project, twin, agent)
        if agent in WALLED:
            assert wanted == [0, ""], (twin, agent, wanted)
        else:
            assert wanted == [10, "read-walls/class_denied"], \
                (twin, agent, wanted)
        asked = _ask(project, form, agent)
        assert asked == wanted, (form, agent, asked, wanted)
