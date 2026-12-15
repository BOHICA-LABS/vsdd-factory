"""The round co-final-product-536 through the hook runner with the whole
registry (ORCH-2778, the read wall's cure of ORCH-2673: where the read wall
refuses a text nobody read for a caller whose joined list denies a product
class — the two walled readers here, and the spike-runner while its
admission's ledger entry denies one — the substitution spans of a
segment's own words, assignment values and redirect targets are cut and
read as the unread text is, and an unread interior's text in turn, to the
bound of four depths — the module's ``_UNREAD_SPAN_DEPTH`` — and a text
that would stand deeper is not read, and the command is refused; a text
that reads again as the text it was cut from is not read again as itself:
below the bound the spans of its words are read, one depth below the text
it was cut from, where a move or a recursive search gives the move's
verdict and a text deeper than the bound sets the depth's verdict; at the
bound they are not read, and where its words hold a span the depth's
verdict is set; where its words hold no span it refuses nothing). Every
call fires the real hook entry and executes nothing: no command any form
names is run. The bound's own branch — a leaf whose text reads again as
the piece it was cut from and whose words hold a span — is refused, with
the depth's sentence unless an answer the wall gives before it answers
first, the move's sentence among them (measured 2026-12-14 on the mark
9130cb79 and on the bound's one line laid by hand: at the product's figure
none of the texts and recorded commands judged there moves; with the
figure lowered inside a test alone the edge's nests 1 and 4 answer the
depth's sentence). Thirteen of the fourteen span frames stand equal, text
for text, to the builder's from the landed modules: the third value of the
landed ``_second_road_frames`` around every interior the landed files
hold; the second kept table's row 09, whose interior stands in no landed
file between a group's two marks, is the kept row's own literal, named by
its row. Measured on the base 7d709e7c (2026-12-14): the twenty-eight cells
of the fourteen span frames for the two walled readers answer exit 0 on the
base and are refused `read-walls/class_denied` under the cure; every
measured cell of the twin frames, the landed rows of round 108's move-guard
tests, the twenty caller rows the read wall admits, the two ways out of the
measure's part m5 and the landed limits answers on the mark as on the base,
and the grids below hold the base's own answers."""

from __future__ import annotations

import ast
import tomllib
from pathlib import Path

from tests.hooks.test_walls_read_rule import (
    HOLDOUT_EVALUATOR,
    SCENARIO_REVIEWER,
    fire,
    make,
    tool_payload,
)
from tests.unit.test_co_final_product_517_round import (
    SECOND_ROAD_INTERIORS,
    _second_road_frames,
)
from vsdd.rules import read_walls

MAIN = None

WALLED = (HOLDOUT_EVALUATOR, SCENARIO_REVIEWER)

#: The caller rows of the shipped walls table: the main session and an
#: agent type no row lists, then every row of policy/walls.toml whose key
#: begins with vsdd-factory:, the two walled readers among them, read from
#: the table and typed by nobody.
_TOML = Path(__file__).resolve().parents[2] / \
    "plugins/vsdd-factory/py/vsdd/policy/walls.toml"

_CALLERS = [("main", None), ("other", "vsdd-factory:no-row")]
for _key, _row in tomllib.load(open(_TOML, "rb")).items():
    if _key.startswith("vsdd-factory:"):
        _CALLERS.append((_key, _key))

#: The callers the read wall admits: every row of ``_CALLERS`` but the two
#: walled readers, whose answers are the kept cells' and the edge's own.
_ADMITTING = [(name, agent) for name, agent in _CALLERS
              if name not in ("vsdd-factory:holdout-evaluator",
                              "vsdd-factory:scenario-reviewer")]

#: The lines of round 108's two move-guard tests whose strings the frames
#: are built from (the measure's own player reads the same list).
_LANDED_LINES = {168, 170, 171, 172, 190, 191, 192, 193, 194, 195, 196,
                 197, 198, 199}

#: The fourteen span frames, the second kept table's rows 5k+4, text for
#: text. Thirteen of the fourteen are built from the landed modules (the
#: test below holds the builder to them); row 09 stands in no landed file
#: between a group's two marks and is kept here as the kept row's own
#: text, named by its row.
KEPT_FRAMES = (
    (4, "echo $( { sh -c 'D=src; cd $D; cat lib.rs'; } )"),
    (9, "echo $( { sh -c 'cd src; cd -; cat src/lib.rs'; } )"),
    (14, "echo $( { sh -c 'true; cd; cat lib.rs'; } )"),
    (19, "echo $( { sh -c 'D=src; pushd $D; cat lib.rs'; } )"),
    (24, "echo $( { sh -c 'D=src; popd; cat lib.rs'; } )"),
    (29, "echo $( { sh -c 'D=src; cd -P $D; cat lib.rs'; } )"),
    (34, "echo $( { sh -c 'D=src; cd -L $D; cat lib.rs'; } )"),
    (39, "echo $( { sh -c 'D=src; cd -- $D; cat lib.rs'; } )"),
    (44, "echo $( { sh -c 'D=src; cd -P -- $D; cat lib.rs'; } )"),
    (49, 'echo $( { sh -c \'D=src; cd -P "$D"; cat lib.rs\'; } )'),
    (54, "echo $( { sh -c 'true; cd -P; cat lib.rs'; } )"),
    (59, "echo $( { sh -c 'true; cd -P -; cat lib.rs'; } )"),
    (64, "echo $( { sh -c 'D=.factory; cd -P $D; cd holdout; cat HS-001.md'; } )"),
    (69, "echo $( { sh -c 'D=.factory; cd -P $D; echo x > factory.toml'; } )"),
)

#: The interiors the landed files hold, in the order the walk of the
#: syntax tree finds them: the interior of every string on the listed lines
#: of round 108's two move-guard tests that stands in the group frame the
#: code below names, then the landed module's own list, each once.
def _interiors():
    source = (Path(__file__).resolve().parent
              / "test_co_final_product_108_round.py").read_text(
                  encoding="utf-8")
    found = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) \
                and getattr(node, "lineno", 0) in _LANDED_LINES \
                and len(node.value) > 8:
            text = node.value
            if text.startswith("sh -c '{ ") and text.endswith("; }'"):
                inner = text[len("sh -c '{ "):-len("; }'")]
                if inner not in found:
                    found.append(inner)
    for inner in SECOND_ROAD_INTERIORS:
        if inner not in found:
            found.append(inner)
    return found


def _built_frames():
    return [_second_road_frames(inner)[2] for inner in _interiors()]


def _ask(project, command, agent):
    code, _out, err = fire(project, tool_payload("Bash", {"command": command},
                                                 agent=agent), entries=None)
    tags = [line[line.index("[") + 1:line.index("]")].split(" ")[0]
            for line in (err or "").splitlines()
            if "[" in line and "]" in line]
    return [code, tags]


def test_the_built_frames_are_the_kept_rows_text_for_text(tmp_path):
    """The thirteen texts the builder makes stand equal, text for text, to
    the kept rows 5k+4 but row 09; row 09 is the kept row's own literal,
    for its interior stands in no landed file between a group's two
    marks."""
    built = _built_frames()
    for row, text in KEPT_FRAMES:
        if row == 9:
            continue
        assert text in built, (row, text)
    assert len(built) == 13, built


def test_the_twenty_eight_kept_cells_answer_their_twin_s_refusal(tmp_path):
    """(T1) The 28 cells: each of the fourteen span frames for the two
    walled readers answers exit 10 with the one tag `read-walls/class_denied`.
    Measured on the base 7d709e7c: every one of them answers exit 0 with
    no tag there, so this assertion is red on the round's base and green
    on its mark — the cure the test holds from now on."""
    project = make(tmp_path / "plain")
    for _row, text in KEPT_FRAMES:
        for agent in WALLED:
            asked = _ask(project, text, agent)
            assert asked == [10, ["read-walls/class_denied"]], (text, agent,
                                                                asked)


def test_the_twin_frames_and_the_landed_rows_keep_the_base_s_answers(
        tmp_path):
    """(T2) The twins as controls, for the same two walled readers: the
    group alone and the group in a subshell (the first and second values
    of the landed function). Every answer below is the base 7d709e7c's own,
    measured there first and held; the cure moves none of them. The landed
    rows of round 108's move-guard tests are not played here: round 108's
    own test holds them."""
    project = make(tmp_path / "plain")
    seen = set()
    at = 0
    for inner in _interiors():
        for which in (0, 1):
            twin = _second_road_frames(inner)[which]
            if twin in seen:
                continue
            seen.add(twin)
            for column, agent in enumerate(WALLED):
                asked = _ask(project, twin, agent)
                assert asked == _BASE_TWINS_GRID[at][column], (twin, agent,
                                                               asked)
            at += 1
    assert at == len(_BASE_TWINS_GRID), (at, len(_BASE_TWINS_GRID))


def test_the_callers_the_read_wall_admits_keep_the_base_s_answers(tmp_path):
    """(T3) The fourteen span texts for the main session and for every
    caller row of the shipped walls table that denies no product class
    answer as measured on the base 7d709e7c, exit and tags: green on the
    base and equal on the mark. The grid below is the base's own, keyed by
    the caller's name (the two walled callers the read wall denies a
    product class are the twenty-eight cells' and are not this grid's):
    each named caller's fourteen answers are asserted, every named caller
    is held to be still a row of the table, the walk is held not empty, and
    a caller the grid does not name is not asserted."""
    project = make(tmp_path / "plain")
    named = [name for name, _agent in _ADMITTING
             if name in _BASE_ANSWERS_BY_CALLER]
    assert named, "the walk of the walls table named no caller of the grid"
    for name in _BASE_ANSWERS_BY_CALLER:
        assert any(name == walked for walked, _agent in _ADMITTING), name
    for name, agent in _ADMITTING:
        wanted = _BASE_ANSWERS_BY_CALLER.get(name)
        if wanted is None:
            continue
        for at, (_row, text) in enumerate(KEPT_FRAMES):
            asked = _ask(project, text, agent)
            assert asked == wanted[at], (at, name, asked, wanted[at])


def test_the_depth_s_edge_refuses_and_names_itself(tmp_path):
    """(T4) The two sides of the depth's edge (term (4)): the first kept
    span frame's own text, nested by this loop — the row's own characters
    up to and with its span's opening and from its span's closing on, laid
    around the row's whole text, once more for every nest, typed by
    nobody. For the two walled readers every nest is refused
    `read-walls/class_denied`, never a pass and never a fault; for each of
    the two the loop finds the first nest whose refusal carries the depth's
    own sentence, and holds that the nest before it carries the move's
    sentence and every nest from it on the depth's (both readers since the
    levelling mark of 2026-12-14, term (22) of USER row 274; before it the
    sentences were read for the holdout-evaluator alone). Measured on the mark: the first twenty nests
    stand refused; on the base every nest but the nest 2 answers exit 0 for
    the two walled readers, and the nest 2 is refused there with the move's
    sentence, so the deep side is red there. Beside the loop the product's
    figure is held by name at
    four, and the first deep nest is held by name at 19 for each of the two
    (measured on the mark 9130cb79 and on the bound's
    one line laid by hand, 2026-12-14; with the figure at 3 the first deep
    nest is 15, which the figure's own break row turns red). Every nest is
    also played for every caller the read wall admits that the grid below
    names — the main session, the agent no row lists and every row of
    policy/walls.toml that denies no product class, read from the table as
    the module's own walk reads it — each answer the base 7d709e7c's own,
    measured there first on 2026-12-14 and held by the caller's name: the
    product half is not reached for them in this test's project, where the
    spike-runner has no admission's ledger entry, and the answer on the
    mark is the base's own."""
    assert read_walls._UNREAD_SPAN_DEPTH == 4
    project = make(tmp_path / "plain")
    row = dict(KEPT_FRAMES)[4]
    head = row[:row.index("$(") + 2]
    tail = row[row.rindex(")"):]
    MOVE = "holds a move or a recursive search"
    DEEP = "nests substitutions or shell strings deeper"
    text = row
    said = {agent: [] for agent in WALLED}
    for _nest in range(20):
        for agent in WALLED:
            asked = _ask(project, text, agent)
            assert asked == [10, ["read-walls/class_denied"]], (_nest, agent,
                                                                asked)
        for name, agent in _ADMITTING:
            wanted = _BASE_EDGE_ANSWERS_BY_NAME.get(name)
            if wanted is None:
                continue
            asked = _ask(project, text, agent)
            assert asked == wanted[_nest], (_nest, name, asked,
                                            wanted[_nest])
        for agent in WALLED:
            err = fire(project, tool_payload("Bash", {"command": text},
                                             agent=agent), entries=None)[2]
            said[agent].append(err or "")
        text = head + text + tail
    for agent in WALLED:
        sentences = said[agent]
        deep_at = next((at for at, line in enumerate(sentences)
                        if DEEP in line), None)
        assert deep_at is not None, (agent, sentences)
        assert deep_at > 0, agent
        assert deep_at == 19, (agent, deep_at)
        assert MOVE in sentences[deep_at - 1], (agent,
                                                sentences[deep_at - 1])
        for at in range(deep_at, len(sentences)):
            assert DEEP in sentences[at], (agent, at, sentences[at])


def test_the_bound_refuses_a_returning_leaf_whose_words_hold_spans(
        tmp_path, monkeypatch):
    """(P2, the bound) The branch at the bound, at the figure lowered to 0
    inside this test alone and put back by the same hand — the product's
    figure of four does not move. A copy of the edge's own loop builds the
    nests 0 to 5 of the first kept span frame's text; each is refused
    `read-walls/class_denied` for the two walled readers, and the nests 1
    and 4 — the two the first pass's mark passes there — carry the depth's
    own sentence for each of the two (both readers since the levelling mark of
    2026-12-14, term (22) of USER row 274; before it the sentence was read
    for the holdout-evaluator alone).
    Measured on the mark 9130cb79 and on the bound's one line laid by hand
    (2026-12-14): on the mark the nests 1 and 4 answer exit 0, on the line
    laid both carry the depth's sentence; the nest 2 answers the move's
    sentence on both, so no nest but 1 and 4 is held to the depth's
    sentence here. Red on the first pass's mark by this test's own assertion
    at nest 1, never by a fault."""
    monkeypatch.setattr(read_walls, "_UNREAD_SPAN_DEPTH", 0)
    project = make(tmp_path / "plain")
    row = dict(KEPT_FRAMES)[4]
    head = row[:row.index("$(") + 2]
    tail = row[row.rindex(")"):]
    DEEP = "nests substitutions or shell strings deeper"
    text = row
    said = {agent: [] for agent in WALLED}
    for nest in range(6):
        for agent in WALLED:
            asked = _ask(project, text, agent)
            assert asked == [10, ["read-walls/class_denied"]], (nest, agent,
                                                                asked)
        for agent in WALLED:
            err = fire(project, tool_payload("Bash", {"command": text},
                                             agent=agent), entries=None)[2]
            said[agent].append(err or "")
        text = head + text + tail
    for agent in WALLED:
        sentences = said[agent]
        assert DEEP in sentences[1], (agent, sentences[1])
        assert DEEP in sentences[4], (agent, sentences[4])


def test_the_segment_s_own_span_loop_holds_the_kept_frames(tmp_path,
                                                           monkeypatch):
    """(P3, the segment's own loop) The walk's last loop reads the
    substitution spans of the segment's own words, assignment values and
    redirect targets: at the figure lowered to 1 inside this test alone
    the frames of the kept rows 04, 19 and 24 are refused with the move's
    sentence for the two walled readers. Measured on the mark 9130cb79 and
    on the bound's one line laid by hand (2026-12-14): the move's sentence
    on both; without the loop the sentence is the depth's, which the
    loop's own break row turns red. By the second pass's measure no kept
    or landed text it judged changes its answer without the loop at the
    product's figure; of the round's nests the nest 18 alone does, its
    move's sentence turning to the depth's under that break, which the
    edge's test sees."""
    monkeypatch.setattr(read_walls, "_UNREAD_SPAN_DEPTH", 1)
    project = make(tmp_path / "plain")
    MOVE = "holds a move or a recursive search"
    wanted_rows = (4, 19, 24)
    for row_number, text in KEPT_FRAMES:
        if row_number not in wanted_rows:
            continue
        for agent in WALLED:
            code, _out, err = fire(project, tool_payload(
                "Bash", {"command": text}, agent=agent), entries=None)
            tags = [line[line.index("[") + 1:line.index("]")].split(" ")[0]
                    for line in (err or "").splitlines()
                    if "[" in line and "]" in line]
            assert [code, tags] == [10, ["read-walls/class_denied"]], \
                (row_number, agent, code, tags)
            assert MOVE in (err or ""), (row_number, agent, err)


def test_the_product_figure_is_four_by_name():
    """(P3, the figure) The bound of the walk is the product's figure of
    four, held by name beside the edge's loop (term (20)): the break row
    that lays the figure 3 turns this red, and turns the edge's first deep
    nest from 19 to 15. No quieter figure is pinned beside it."""
    assert read_walls._UNREAD_SPAN_DEPTH == 4


def test_the_way_out_by_a_command_of_its_own_and_in_the_span(tmp_path):
    """(T5) The way out of the measure's part m5, each from a landed text
    alone: the read as a command of its own, and that same text as the
    interior of the landed span frame, the directory named literally
    inside the span. Both grids are the base 7d709e7c's own answers for
    the two walled readers, measured there first and held; the base allows
    both, and the cure keeps both."""
    project = make(tmp_path / "plain")
    for text, wanted in (
        ("cd .factory && cat holdout/HS-001.md", [0, []]),
        ("echo $( { sh -c 'cd .factory && cat holdout/HS-001.md'; } )",
         [0, []]),
    ):
        for agent in WALLED:
            asked = _ask(project, text, agent)
            assert asked == wanted, (text, agent, asked)


def test_the_landed_limits_stay_as_the_base_holds_them(tmp_path):
    """(T6) The limits that stay: the three landed limits of the measure's
    point (Q3) — the function body in a subshell, the for header in a
    subshell's group, the substitution in a group's string, the third
    being also the first kept table's row 34 — for the two walled readers
    as on the base 7d709e7c. A text that reads again as the text it was
    cut from is not read again as itself: below the bound the spans of its
    words are read, one depth below the text it was cut from, where a move
    or a recursive search gives the move's verdict and a text deeper
    than the bound sets the depth's verdict; at the bound they are not
    read, and where its words hold a span the depth's verdict is set; where
    its words hold no span it refuses nothing. The same text read again and
    counted as a depth turns this red."""
    project = make(tmp_path / "plain")
    for text in ("( f() { cat src/lib.rs; }; f )",
                 "( { for f in 1; do cat src/lib.rs; done; } )",
                 "sh -c '{ cat $(echo src/lib.rs); }'"):
        for agent in WALLED:
            asked = _ask(project, text, agent)
            assert asked == [0, []], (text, agent, asked)


#: The base 7d709e7c's own answers for the twin frames, in the walk's own
#: order, deduplicated by the twin's text: the group alone and the group in
#: a subshell of every interior the landed files hold, for the two walled
#: readers.
_BASE_TWINS_GRID = [
        [[10, ["read-walls/class_denied"]], [10, ["read-walls/class_denied"]]],
        [[10, ["read-walls/class_denied"]], [10, ["read-walls/class_denied"]]],
        [[10, ["read-walls/class_denied"]], [10, ["read-walls/class_denied"]]],
        [[10, ["read-walls/class_denied"]], [10, ["read-walls/class_denied"]]],
        [[10, ["read-walls/class_denied"]], [10, ["read-walls/class_denied"]]],
        [[10, ["read-walls/class_denied"]], [10, ["read-walls/class_denied"]]],
        [[10, ["read-walls/class_denied"]], [10, ["read-walls/class_denied"]]],
        [[10, ["read-walls/class_denied"]], [10, ["read-walls/class_denied"]]],
        [[10, ["read-walls/class_denied"]], [10, ["read-walls/class_denied"]]],
        [[10, ["read-walls/class_denied"]], [10, ["read-walls/class_denied"]]],
        [[10, ["read-walls/class_denied"]], [10, ["read-walls/class_denied"]]],
        [[10, ["read-walls/class_denied"]], [10, ["read-walls/class_denied"]]],
        [[10, ["read-walls/class_denied"]], [10, ["read-walls/class_denied"]]],
        [[10, ["read-walls/class_denied"]], [10, ["read-walls/class_denied"]]],
        [[10, ["read-walls/class_denied"]], [10, ["read-walls/class_denied"]]],
        [[10, ["read-walls/class_denied"]], [10, ["read-walls/class_denied"]]],
        [[10, ["read-walls/class_denied"]], [10, ["read-walls/class_denied"]]],
        [[10, ["read-walls/class_denied"]], [10, ["read-walls/class_denied"]]],
        [[10, ["read-walls/class_denied"]], [10, ["read-walls/class_denied"]]],
        [[10, ["read-walls/class_denied"]], [10, ["read-walls/class_denied"]]],
        [[10, ["read-walls/class_denied"]], [10, ["read-walls/class_denied"]]],
        [[10, ["read-walls/class_denied"]], [10, ["read-walls/class_denied"]]],
        [[10, ["read-walls/class_denied"]], [10, ["read-walls/class_denied"]]],
        [[10, ["read-walls/class_denied"]], [10, ["read-walls/class_denied"]]],
        [[10, ["read-walls/class_denied"]], [10, ["read-walls/class_denied"]]],
        [[10, ["read-walls/class_denied", "write-scopes/unread_move"]], [10, ["read-walls/class_denied", "write-scopes/unread_move"]]],
]

#: The base 7d709e7c's own answers for the twenty caller rows the read wall
#: admits, keyed by the caller's name, each name's fourteen answers in the
#: kept rows' own order (the shipped table's order: main, the agent type no
#: row lists, then the rows of policy/walls.toml, less the two walled
#: callers).
_BASE_ANSWERS_BY_CALLER = {
        "main": [[0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [10, ['read-walls/class_denied']], [10, ['read-walls/class_denied']]],
        "other": [[0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [10, ['read-walls/class_denied']], [10, ['read-walls/class_denied']]],
        "vsdd-factory:product-owner": [[10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only', 'read-walls/class_denied']], [10, ['gate-guard/tool_only', 'read-walls/class_denied']]],
        "vsdd-factory:architect": [[10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only', 'read-walls/class_denied']], [10, ['gate-guard/tool_only', 'read-walls/class_denied']]],
        "vsdd-factory:ux-designer": [[10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only', 'read-walls/class_denied']], [10, ['gate-guard/tool_only', 'read-walls/class_denied']]],
        "vsdd-factory:story-writer": [[10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only', 'read-walls/class_denied']], [10, ['gate-guard/tool_only', 'read-walls/class_denied']]],
        "vsdd-factory:codebase-analyzer": [[0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [10, ['read-walls/class_denied']], [10, ['read-walls/class_denied']]],
        "vsdd-factory:researcher": [[0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [10, ['read-walls/class_denied']], [10, ['read-walls/class_denied']]],
        "vsdd-factory:spike-runner": [[10, ['spike-bounds/no_open_entry']], [10, ['spike-bounds/no_open_entry']], [10, ['spike-bounds/no_open_entry']], [10, ['spike-bounds/no_open_entry']], [10, ['spike-bounds/no_open_entry']], [10, ['spike-bounds/no_open_entry']], [10, ['spike-bounds/no_open_entry']], [10, ['spike-bounds/no_open_entry']], [10, ['spike-bounds/no_open_entry']], [10, ['spike-bounds/no_open_entry']], [10, ['spike-bounds/no_open_entry']], [10, ['spike-bounds/no_open_entry']], [10, ['read-walls/class_denied', 'spike-bounds/no_open_entry']], [10, ['read-walls/class_denied', 'spike-bounds/no_open_entry']]],
        "vsdd-factory:test-writer": [[0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [10, ['read-walls/class_denied']], [10, ['read-walls/class_denied']]],
        "vsdd-factory:implementer": [[0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [10, ['read-walls/class_denied']], [10, ['read-walls/class_denied']]],
        "vsdd-factory:verifier": [[0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [10, ['read-walls/class_denied']], [10, ['read-walls/class_denied']]],
        "vsdd-factory:demo-recorder": [[0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [10, ['read-walls/class_denied']], [10, ['read-walls/class_denied']]],
        "vsdd-factory:technical-writer": [[0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [10, ['read-walls/class_denied']], [10, ['read-walls/class_denied']]],
        "vsdd-factory:devops": [[0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [10, ['read-walls/class_denied']], [10, ['read-walls/class_denied']]],
        "vsdd-factory:adversary": [[0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [10, ['read-walls/class_denied']], [10, ['read-walls/class_denied']]],
        "vsdd-factory:code-reviewer": [[0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [10, ['read-walls/class_denied']], [10, ['read-walls/class_denied']]],
        "vsdd-factory:security-reviewer": [[0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [10, ['read-walls/class_denied']], [10, ['read-walls/class_denied']]],
        "vsdd-factory:ui-reviewer": [[0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [10, ['read-walls/class_denied']], [10, ['read-walls/class_denied']]],
        "vsdd-factory:clerk": [[10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only', 'read-walls/class_denied']], [10, ['gate-guard/tool_only', 'read-walls/class_denied']]]
}
#: The base 7d709e7c's own answers for the edge's nests and the callers
#: the read wall admits, keyed by the caller's name: twenty nests of the first
#: kept span frame's text each, in the edge's own nest order, measured on the
#: base 7d709e7c on 2026-12-14 through the landed make, fire and tool_payload
#: (the product half is not reached for these callers in the test's
#: project, where the spike-runner has no admission's ledger entry).
_BASE_EDGE_ANSWERS_BY_NAME = {
        "main": [[0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []]],
        "other": [[0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []]],
        "vsdd-factory:adversary": [[0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []]],
        "vsdd-factory:architect": [[10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']]],
        "vsdd-factory:clerk": [[10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']]],
        "vsdd-factory:code-reviewer": [[0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []]],
        "vsdd-factory:codebase-analyzer": [[0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []]],
        "vsdd-factory:demo-recorder": [[0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []]],
        "vsdd-factory:devops": [[0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []]],
        "vsdd-factory:implementer": [[0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []]],
        "vsdd-factory:product-owner": [[10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']]],
        "vsdd-factory:researcher": [[0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []]],
        "vsdd-factory:security-reviewer": [[0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []]],
        "vsdd-factory:spike-runner": [[10, ['spike-bounds/no_open_entry']], [10, ['spike-bounds/no_open_entry']], [10, ['spike-bounds/no_open_entry']], [10, ['spike-bounds/no_open_entry']], [10, ['spike-bounds/no_open_entry']], [10, ['spike-bounds/no_open_entry']], [10, ['spike-bounds/no_open_entry']], [10, ['spike-bounds/no_open_entry']], [10, ['spike-bounds/no_open_entry']], [10, ['spike-bounds/no_open_entry']], [10, ['spike-bounds/no_open_entry']], [10, ['spike-bounds/no_open_entry']], [10, ['spike-bounds/no_open_entry']], [10, ['spike-bounds/no_open_entry']], [10, ['spike-bounds/no_open_entry']], [10, ['spike-bounds/no_open_entry']], [10, ['spike-bounds/no_open_entry']], [10, ['spike-bounds/no_open_entry']], [10, ['spike-bounds/no_open_entry']], [10, ['spike-bounds/no_open_entry']]],
        "vsdd-factory:story-writer": [[10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']]],
        "vsdd-factory:technical-writer": [[0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []]],
        "vsdd-factory:test-writer": [[0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []]],
        "vsdd-factory:ui-reviewer": [[0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []]],
        "vsdd-factory:ux-designer": [[10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']], [10, ['gate-guard/tool_only']]],
        "vsdd-factory:verifier": [[0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []], [0, []]]
}
