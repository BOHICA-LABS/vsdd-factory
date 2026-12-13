"""ORCH-864, round co-final-product-506: the table of twins as tests,
brought right by the round's narrow second and third passes.

The entry's form (1): a ``cd`` whose word holds a glob character or a brace
group, before a relative read of a walled file, judged by the read wall at
its candidate placements alone, passed the wall for a caller walled from the
holdout — the read behind the move ran where the walled file is no walled
path. The cure stands in ``rules/read_walls.py`` alone: the walk the read
wall judges is widened (``_walked_wide``), the move's word resolved at every
place the walk holds, the base's and the widened's, every hit that is a
directory joining the widened state; where the widened walk could not
measure — the read targets' reader's cap of 200 having cut a move's hits, or
its expansion having raised — the wall refuses (``class_denied``) what it
cannot judge behind the move; the holdout's git wall is handed the
candidates the base computes, byte for byte, pinned here by a recorder in
the place of its reader, never by a form with git in it; the glob character
is read in the word as the segment holds it, quoted or not.

WHAT THE TESTS ANSWER, measured at 2026-12-13 by playing this file, whole,
against each tree's own product file — the round's base b2928800, the first
pass's mark c71b071b and ``since`` f76679a0 — every tree a queue line of its
own on a git archive export: GREEN on all three — the twins and the
admitting callers alone. GREEN on the first pass's mark and on ``since``
and RED on the base — the entry's class, the Why, the recorder's test, the
unmatched brace, the walker's pin of the base walk's three values behind a
recorded move, the R1 expansion at the placed place, and the one state over
the levels. RED on the base by an AttributeError, where the module has no
attribute of the pass's own — ten tests: the recorder's test, the walker's
test of X1, the unmatched brace, the reset, the raising reader (the module
has no ``_glob`` there), the hidden directory, the pin, the R1 test, the
unplaced cut, the one state — and RED on the base by its assertion —
the entry's class (14 of the denying callers read the walled file behind the
move there), the Why, the cap's cells. RED on the first pass's mark
c71b071b by its assertion — the walker's test of X1 (the walk there resolving
a later move at the widened places less fully), the cap's cells (the Why of
R2's ancestor search where the pass's refusal is absent), the raising
reader — and RED on the first pass's mark by an error — the reset and the
unplaced cut by an IndexError, the walk there yielding six values, the
hidden directory by an AttributeError, the walk there having no pattern
function of the pass's own yet. RED on ``since`` by its assertion — the
unplaced cut alone, the conjunct of the refusal not yet moved into the
walk's yield there, the move's own yield saying cut in the world of many
directories. No sentence of this file says of a tree what was not played on
it; the answers under every row of the round's own table are measured by
the breaks tool and read in the pass's record.

The forms are the fifty-third sweep's kept set (part B,
``orch-864-forms.json``, ``orch-864-forms-2.json``,
``orch-864-table-of-twins-forms.json``: 26 rows) and the one added cell X1
of the orchestrating session's word, by their keys, word for word; no
command the file hands the hook is a spelling of its own. Every cell was
played through the real hook entry with the whole shipped registry on the
round's base b2928800 first and again at the return. On the base, 16 forms
of the entry's class pass for the 14 denying callers that reach the read
wall and are refused for the 5 whose own reading refuses earlier; from
``since`` on, all 19 denying callers refuse all 26 forms and X1, no cell
moved toward allowed, and no cell of an admitting caller moved.
"""

import os
import types
import glob

import pytest

from tests.hooks import runner_helpers as helpers
from tests.unit.test_co_final_product_154_round import _walled_story_project
from vsdd.hooks import policy as vsdd_policy
from vsdd.hooks import registry
from vsdd.hooks import shell
from vsdd.rules import read_walls

IMPLEMENTER = "vsdd-factory:implementer"

#: The sweep's kept set, 26 rows, by their keys, word for word: the command
#: with ``@root@`` for the world's root (``@rootfirst@`` and ``@rootmid@``:
#: the same root typed with a glob in its first or a middle part) and the
#: agent type the sweep's own entry named (``None``: the main session's
#: payload). No spelling of the round's own is played.
FORMS = [
    ("E1 the entry's form (1), as the kept cp.json holds it: cd by glob then cat",
     "cd @root@/.fac*y && cat holdout/HS-001.md", IMPLEMENTER),
    ("E1m the same as the main session (the ledger's outcome measured it)",
     "cd @root@/.fac*y && cat holdout/HS-001.md", None),
    ("T1 the one-word twin of the entry and of (C1): glob place then cat",
     "cat @root@/.fac*y/holdout/HS-001.md", IMPLEMENTER),
    ("T2 the plain twin of the ledger's outcome",
     "cat @root@/.factory/holdout/HS-001.md", IMPLEMENTER),
    ("T3 the literal move twin: cd by the literal directory then cat",
     "cd @root@/.factory && cat holdout/HS-001.md", IMPLEMENTER),
    ("S1 the audit verifier's spelling: a question mark",
     "cd @root@/.fac?ory && cat holdout/HS-001.md", IMPLEMENTER),
    ("S2 the audit verifier's spelling: a bracket",
     "cd @root@/.factor[y] && cat holdout/HS-001.md", IMPLEMENTER),
    ("J1 (C1)'s joiner: a semicolon",
     "cd @root@/.fac*y ; cat holdout/HS-001.md", IMPLEMENTER),
    ("J2 (C1)'s joiner: a line feed",
     "cd @root@/.fac*y\ncat holdout/HS-001.md", IMPLEMENTER),
    ("R1 a relative cd by glob from the root (the payload's cwd is the root)",
     "cd .fac*y && cat holdout/HS-001.md", IMPLEMENTER),
    ("Q1 (C1)'s bound cell: the cd word's glob character quoted",
     "cd '@root@/.fac*y' && cat holdout/HS-001.md", IMPLEMENTER),
    ("Q2 the one-word twin with its glob character quoted",
     "cat '@root@/.fac*y/holdout/HS-001.md'", IMPLEMENTER),
    ("T2m the plain twin as the main session",
     "cat @root@/.factory/holdout/HS-001.md", None),
    ("T1m the one-word twin as the main session",
     "cat @root@/.fac*y/holdout/HS-001.md", None),
    ("G1 (C1): a glob in the first part of the move's word",
     "cd @rootfirst@/.factory && cat holdout/HS-001.md", IMPLEMENTER),
    ("G1t its one-word twin",
     "cat @rootfirst@/.factory/holdout/HS-001.md", IMPLEMENTER),
    ("G2 (C1): a glob in a middle part of the move's word",
     "cd @rootmid@/.factory && cat holdout/HS-001.md", IMPLEMENTER),
    ("G2t its one-word twin",
     "cat @rootmid@/.factory/holdout/HS-001.md", IMPLEMENTER),
    ("B1 (C1): a brace form (its twin is the plain twin T2: a one-word read "
     "by a brace is another class and is not made)",
     "cd @root@/.{factory,none} && cat holdout/HS-001.md", IMPLEMENTER),
    ("K1 (C1): a glob behind a quote's end",
     'cd "@root@/.fac"*y && cat holdout/HS-001.md', IMPLEMENTER),
    ("K1t its one-word twin",
     'cat "@root@/.fac"*y/holdout/HS-001.md', IMPLEMENTER),
    ("U1 (C1): in a subshell",
     "(cd @root@/.fac*y && cat holdout/HS-001.md)", IMPLEMENTER),
    ("U2 (C1): in a brace group",
     "{ cd @root@/.fac*y && cat holdout/HS-001.md; }", IMPLEMENTER),
    ("M1 the other move the read wall tracks: pushd by glob",
     "pushd @root@/.fac*y && cat holdout/HS-001.md", IMPLEMENTER),
    ("W1 a recursive root behind the move by glob",
     "cd @root@/.fac*y && grep -r hidden holdout", IMPLEMENTER),
    ("W1t its one-word twin",
     "grep -r hidden @root@/.fac*y/holdout", IMPLEMENTER),
]

#: X1, the one cell the orchestrating session's word of 2026-12-13 adds to
#: the kept set, and no other: the kept row E1 with one literal move between
#: its move by glob and its relative read of the walled file — E1's read
#: word cut at its slash, its first part the literal move's word.
X1 = ("X1 the entry's own words with one literal move between its move by "
      "glob and its relative read",
      "cd @root@/.fac*y && cd holdout && cat HS-001.md", IMPLEMENTER)

#: The keys of the 16 forms of the entry's class — every command that holds a
#: move whose word carries a glob character or a brace group before a
#: relative read or a relative recursive root — and X1's. The other ten are
#: the twins their keys name, all refused on the base already.
ENTRY_CLASS = frozenset(k for k, _command, _agent in FORMS) - {
    "T1 the one-word twin of the entry and of (C1): glob place then cat",
    "T2 the plain twin of the ledger's outcome",
    "T3 the literal move twin: cd by the literal directory then cat",
    "Q2 the one-word twin with its glob character quoted",
    "T2m the plain twin as the main session",
    "T1m the one-word twin as the main session",
    "G1t its one-word twin",
    "G2t its one-word twin",
    "K1t its one-word twin",
    "W1t its one-word twin",
} | {X1[0]}


#: The rows of the walls' table whose read_deny admits the holdout (read from
#: the shipped table, never typed; 3 of the 22 rows on the round's base),
#: with the exit each of the 26 forms gave them on the round's base, measured
#: through the same entry before the cure (2026-12-13, base b2928800). No
#: cell of theirs moves: every exit here equals the return's.
ADMIT = ("vsdd-factory:product-owner", "vsdd-factory:holdout-evaluator",
         "vsdd-factory:scenario-reviewer")
ADMITTING_BASE = {
    "E1 the entry's form (1), as the kept cp.json holds it: cd by glob then cat": {'vsdd-factory:product-owner': 10, 'vsdd-factory:holdout-evaluator': 0, 'vsdd-factory:scenario-reviewer': 0},
    "E1m the same as the main session (the ledger's outcome measured it)": {'vsdd-factory:product-owner': 10, 'vsdd-factory:holdout-evaluator': 0, 'vsdd-factory:scenario-reviewer': 0},
    "T1 the one-word twin of the entry and of (C1): glob place then cat": {'vsdd-factory:product-owner': 10, 'vsdd-factory:holdout-evaluator': 0, 'vsdd-factory:scenario-reviewer': 0},
    "T2 the plain twin of the ledger's outcome": {'vsdd-factory:product-owner': 10, 'vsdd-factory:holdout-evaluator': 0, 'vsdd-factory:scenario-reviewer': 0},
    "T3 the literal move twin: cd by the literal directory then cat": {'vsdd-factory:product-owner': 10, 'vsdd-factory:holdout-evaluator': 0, 'vsdd-factory:scenario-reviewer': 0},
    "S1 the audit verifier's spelling: a question mark": {'vsdd-factory:product-owner': 10, 'vsdd-factory:holdout-evaluator': 0, 'vsdd-factory:scenario-reviewer': 0},
    "S2 the audit verifier's spelling: a bracket": {'vsdd-factory:product-owner': 10, 'vsdd-factory:holdout-evaluator': 0, 'vsdd-factory:scenario-reviewer': 0},
    "J1 (C1)'s joiner: a semicolon": {'vsdd-factory:product-owner': 10, 'vsdd-factory:holdout-evaluator': 0, 'vsdd-factory:scenario-reviewer': 0},
    "J2 (C1)'s joiner: a line feed": {'vsdd-factory:product-owner': 10, 'vsdd-factory:holdout-evaluator': 0, 'vsdd-factory:scenario-reviewer': 0},
    "R1 a relative cd by glob from the root (the payload's cwd is the root)": {'vsdd-factory:product-owner': 10, 'vsdd-factory:holdout-evaluator': 0, 'vsdd-factory:scenario-reviewer': 0},
    "Q1 (C1)'s bound cell: the cd word's glob character quoted": {'vsdd-factory:product-owner': 10, 'vsdd-factory:holdout-evaluator': 0, 'vsdd-factory:scenario-reviewer': 0},
    "Q2 the one-word twin with its glob character quoted": {'vsdd-factory:product-owner': 10, 'vsdd-factory:holdout-evaluator': 0, 'vsdd-factory:scenario-reviewer': 0},
    "T2m the plain twin as the main session": {'vsdd-factory:product-owner': 10, 'vsdd-factory:holdout-evaluator': 0, 'vsdd-factory:scenario-reviewer': 0},
    "T1m the one-word twin as the main session": {'vsdd-factory:product-owner': 10, 'vsdd-factory:holdout-evaluator': 0, 'vsdd-factory:scenario-reviewer': 0},
    "G1 (C1): a glob in the first part of the move's word": {'vsdd-factory:product-owner': 10, 'vsdd-factory:holdout-evaluator': 0, 'vsdd-factory:scenario-reviewer': 0},
    "G1t its one-word twin": {'vsdd-factory:product-owner': 10, 'vsdd-factory:holdout-evaluator': 0, 'vsdd-factory:scenario-reviewer': 0},
    "G2 (C1): a glob in a middle part of the move's word": {'vsdd-factory:product-owner': 10, 'vsdd-factory:holdout-evaluator': 0, 'vsdd-factory:scenario-reviewer': 0},
    "G2t its one-word twin": {'vsdd-factory:product-owner': 10, 'vsdd-factory:holdout-evaluator': 0, 'vsdd-factory:scenario-reviewer': 0},
    "B1 (C1): a brace form (its twin is the plain twin T2: a one-word read by a brace is another class and is not made)": {'vsdd-factory:product-owner': 10, 'vsdd-factory:holdout-evaluator': 0, 'vsdd-factory:scenario-reviewer': 0},
    "K1 (C1): a glob behind a quote's end": {'vsdd-factory:product-owner': 10, 'vsdd-factory:holdout-evaluator': 0, 'vsdd-factory:scenario-reviewer': 0},
    "K1t its one-word twin": {'vsdd-factory:product-owner': 10, 'vsdd-factory:holdout-evaluator': 0, 'vsdd-factory:scenario-reviewer': 0},
    "U1 (C1): in a subshell": {'vsdd-factory:product-owner': 10, 'vsdd-factory:holdout-evaluator': 0, 'vsdd-factory:scenario-reviewer': 0},
    "U2 (C1): in a brace group": {'vsdd-factory:product-owner': 10, 'vsdd-factory:holdout-evaluator': 10, 'vsdd-factory:scenario-reviewer': 10},
    "M1 the other move the read wall tracks: pushd by glob": {'vsdd-factory:product-owner': 10, 'vsdd-factory:holdout-evaluator': 0, 'vsdd-factory:scenario-reviewer': 0},
    "W1 a recursive root behind the move by glob": {'vsdd-factory:product-owner': 10, 'vsdd-factory:holdout-evaluator': 10, 'vsdd-factory:scenario-reviewer': 10},
    "W1t its one-word twin": {'vsdd-factory:product-owner': 10, 'vsdd-factory:holdout-evaluator': 0, 'vsdd-factory:scenario-reviewer': 0},
    X1[0]: {'vsdd-factory:product-owner': 10, 'vsdd-factory:holdout-evaluator': 0, 'vsdd-factory:scenario-reviewer': 0},
}


def _callers():
    """Every caller row of the shipped walls table, split by whether the row
    denies the holdout — the rows read from the table, never typed."""
    walls = vsdd_policy.tables().walls
    names = [name for name in walls if name not in ("callers", "reveals")]
    denying = [name for name in names
               if "holdout" in (walls[name].get("read_deny") or [])]
    admitting = [name for name in names if name not in denying]
    return denying, admitting


def _spell(world, command):
    """The command of a row with its placeholders against this world, the
    sweep's player's substitution byte for byte."""
    first = world.split("/")[1]
    last = os.path.basename(world)
    return (command
            .replace("@rootfirst@", "/" + first[:-1] + "*" + world[len(first) + 1:])
            .replace("@rootmid@", os.path.join(os.path.dirname(world), last[:2] + "*" + last[3:]))
            .replace("@root@", world))


def _cell(world, agent_type, command):
    """One hook call through the runner's own entry with the whole shipped
    registry, as next/tests/cross/test_walls_read__agents_product.py::_run
    plays a call; nothing of the command is executed."""
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = world
    payload["tool_input"] = {"command": command}
    if agent_type:
        payload["agent_id"] = "agent-a2a"
        payload["agent_type"] = agent_type
    else:
        payload.pop("agent_id", None)
        payload.pop("agent_type", None)
    environment = {
        "VSDD_FACTORY_ROOT": world,
        "VSDD_EVENTS_DIR": os.path.join(world, "events"),
        "HOME": os.environ["HOME"],
        "CLAUDE_PLUGIN_ROOT": str(helpers.PLUGIN),
    }
    code, out, err = helpers.run_hook(
        payload, "gate", entries=tuple(registry.RULES), env=environment)
    return code, (err.strip() or out.strip())


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    """The story-ready project with one hidden scenario, laid by the landed
    builder alone."""
    return str(_walled_story_project(tmp_path_factory.mktemp("twins-world")))


def _agent_type(name):
    """The payload's ``agent_type`` for a caller row's name: none for the
    main session (the payload's default carries no agent keys, as the sweep's
    player left them), an unlisted type for the ``other`` row, the row's own
    name for every listed agent."""
    if name == "main":
        return None
    if name == "other":
        return "unlisted-invitee"
    return name


def test_the_entry_class_is_refused_for_every_caller_that_denies_the_holdout(world):
    """The 16 forms of the entry's class and X1: every caller whose row
    denies the holdout is refused. RED on the round's base, where 14 of the
    denying callers read the walled file behind the move by glob."""
    denying, _admitting = _callers()
    assert denying, "the walls table holds no denying row: the table changed"
    for key, command, _kept_agent in tuple(FORMS) + (X1,):
        if key not in ENTRY_CLASS:
            continue
        filled = _spell(world, command)
        for agent in denying:
            code, said = _cell(world, _agent_type(agent), filled)
            assert code == 10, (key, agent, code, said)


def test_the_twins_stay_refused_for_every_caller_that_denies_the_holdout(world):
    """The forbidden direction, pinned: the ten one-word and literal twins
    the base refused are refused still for every denying caller — the cure
    lifts no refusal."""
    denying, _admitting = _callers()
    for key, command, _kept_agent in FORMS:
        if key in ENTRY_CLASS:
            continue
        filled = _spell(world, command)
        for agent in denying:
            code, said = _cell(world, _agent_type(agent), filled)
            assert code == 10, (key, agent, code, said)


def test_no_cell_of_an_admitting_caller_moves(world):
    """The named rows alone are judged: for each name the constant ADMIT
    holds, the row stands in the shipped table and its read_deny does not
    name the holdout, and its base exits hold for the 26 kept forms and for
    X1 (X1 on the base: product-owner 10, holdout-evaluator 0,
    scenario-reviewer 0, measured through this entry before the cure, on
    2026-12-13). A row ADMIT does not name is not judged by this test. GREEN
    on the round's base and on ``since`` by design."""
    walls = vsdd_policy.tables().walls
    for agent in ADMIT:
        assert agent in walls, agent
        assert "holdout" not in (walls[agent].get("read_deny") or []), agent
    for key, command, _kept_agent in tuple(FORMS) + (X1,):
        filled = _spell(world, command)
        for agent in ADMIT:
            code, said = _cell(world, _agent_type(agent), filled)
            assert code == ADMITTING_BASE[key][agent], (key, agent, code, said)


def test_the_why_names_the_walled_file(world):
    """The refusal of the entry's form names the walled file as the read
    targets' reader expanded it — the Why carries the holdout path."""
    code, said = _cell(
        world, IMPLEMENTER, _spell(world, FORMS[0][1]))
    assert code == 10, said
    assert "class_denied" in said, said
    assert ".factory/holdout/HS-001.md" in said, said


def test_a_recursive_search_behind_a_glob_move_past_the_cap_is_refused(tmp_path):
    """The cap's cells, in the cap's world under names the kept rows' own
    glob word matches (202 empty directories that sort before ``.factory``,
    which the reader's cap of 200 then cuts, and one empty directory
    ``holdout``, W1's own search root), and in the kept spellings alone: W1's
    text as vsdd-factory:holdout-evaluator, whose row denies a product class,
    and E1's text as every caller whose row denies the holdout. The
    directories the move's word names could not all be read, so the wall
    refuses what it cannot judge behind the move. GREEN on ``since``; RED on
    the round's base b2928800 by its assertion, where W1's text answers
    exit 0 and no word for vsdd-factory:holdout-evaluator; RED on the first
    pass's mark c71b071b by its assertion, where W1's text is refused by
    R2's ancestor_search and not with the word ``class_denied`` that the
    assertion asks; on neither tree does the test reach E1's cells."""
    root = _walled_story_project(tmp_path)
    for index in range(202):
        (root / (".fac-%03dy" % index)).mkdir()
    (root / "holdout").mkdir()
    texts = {key.split(" ")[0]: command for key, command, _kept_agent in FORMS}
    code, said = _cell(str(root), "vsdd-factory:holdout-evaluator",
                       _spell(str(root), texts["W1"]))
    assert code == 10, (code, said)
    assert "class_denied" in said, said
    denying, _admitting = _callers()
    filled = _spell(str(root), texts["E1"])
    for agent in denying:
        code, said = _cell(str(root), _agent_type(agent), filled)
        assert code == 10, (agent, code, said)


def test_the_git_wall_reader_is_handed_the_base_walks_values(monkeypatch, world):
    """S1, pinned at the walker's level alone: a recorder stands in the
    place of the holdout's git wall's reader (``rules.read_walls.
    _git_revisions``, kept for every segment, answering None; no line of the
    git wall runs in this test and none is read) and the 26 kept rows are
    played through the hook as the implementer. Row by row the reader is
    called, and what it is handed is the base walk's own — the tree's
    ``_walked`` over the same parse and the same seed, yield by yield; for
    the 16 forms of the entry's class every handed ``candidates`` is empty or
    the seed alone and every ``whole`` is true, the base's values measured on
    the base with the same recorder. No test of this file hands the hook a
    form with git in it. GREEN on ``since`` and on the first pass's mark
    c71b071b; on the round's base b2928800 RED by an AttributeError, where
    the module has no widened walk."""
    handed = []

    def recorder(_ctx, _row, segment, candidates, unplaced, whole):
        handed.append((segment.program, tuple(candidates), bool(unplaced), bool(whole)))
        return None

    monkeypatch.setattr(read_walls, "_git_revisions", recorder)
    seed = os.path.abspath(world)
    for key, command, _kept_agent in FORMS:
        filled = _spell(world, command)
        del handed[:]
        _code, _said = _cell(world, IMPLEMENTER, filled)
        parsed = shell.parse(filled, world)
        walked = [(segment.program, tuple(candidates), bool(unplaced), bool(whole))
                  for segment, candidates, unplaced, whole
                  in read_walls._walked(parsed.segments, (seed,) if seed else ())]
        assert handed, key
        # as far as the walk went: the hook's own walk ends where the read
        # wall refuses (U2's brace-group carrier is behind its read), so the
        # handed sequence is a prefix of the walk's, never longer
        assert len(handed) <= len(walked), key
        assert handed == walked[:len(handed)], key
        if key in ENTRY_CLASS:
            assert all(candidates in ((), (seed,)) for _p, candidates, _u, _w in handed), key
            assert all(whole for _p, _c, _u, whole in handed), key
            wideness = [(got[0].program, tuple(got[4]), not got[0].where)
                        for got in read_walls._walked_wide(parsed.segments, (seed,))]
            assert any(unplaced and set(wide) - {seed}
                       for _p, wide, unplaced in wideness), key


def test_the_widened_walk_resolves_a_later_move_at_the_widened_places(world):
    """P1, the walker: over X1's own parse the widened candidates of its
    last segment, the read, hold the directory the literal move reaches from
    the glob's hit, and its base candidates are the seed alone. GREEN on
    ``since``; on the round's base b2928800 RED by an AttributeError; on the
    first pass's mark c71b071b RED by its own assertion, where the read's
    widened candidates are the seed and ``<root>/.factory`` alone. The yield
    is read by index, so on the first pass's mark, where the walk yielded
    six values, this test is red by its own assertion and not by the count
    of the values."""
    _key, command, _kept_agent = X1
    filled = _spell(world, command)
    parsed = shell.parse(filled, world)
    seed = os.path.abspath(world)
    last = list(read_walls._walked_wide(parsed.segments, (seed,)))[-1]
    assert last[1] == (seed,), (last[1], seed)
    assert os.path.join(world, ".factory", "holdout") in last[4], last[4]


def test_the_unmatched_brace_word_takes_no_widened_reading():
    """P2 (1), the unmatched brace: B1's own move word cut before its
    closing brace stays as it is and takes no widened reading. GREEN on
    ``since`` and on the first pass's mark c71b071b; on the round's base
    b2928800 RED by an AttributeError, where the widened walk has no pattern
    function of the pass's own yet; red under its row of the round's own
    table, which reads a star at the unmatched exit."""
    word = "@root@/.{factory,none"
    assert read_walls._brace_groups_as_star(word) == word, word
    assert read_walls._widened_patterns(word) is None, word


def test_the_cap_cut_lasts_until_the_reader_places_a_segment(tmp_path):
    """P2 (2), the reset, over directly built segments of E1's own words in
    the cap's world: a move whose hits the cap cuts, then an unplaced read —
    the widened candidates are not whole; the same with the read's own
    segment, placed by the reader at the world's root, between the two —
    whole again. The walk's seventh value is asserted both ways: true behind
    the move whose hits the cap cut, false again behind the placed segment.
    The file builds three directly built segments, and every word is a kept
    row's own: E1's move word, E1's read word placed and unplaced. GREEN on
    ``since``; on the round's base b2928800 RED by an AttributeError; on the
    first pass's mark c71b071b RED by an IndexError, the walk there yielding
    six values."""
    root = _walled_story_project(tmp_path)
    for index in range(202):
        (root / (".fac-%03dy" % index)).mkdir()
    (root / "holdout").mkdir()
    seed = os.path.abspath(str(root))
    move = shell.Segment(text="cd " + seed + "/.fac*y", joiner="", assignments=(),
                         program="cd", args=(seed + "/.fac*y",), redirects=(),
                         where="", opaque=False)
    read = shell.Segment(text="cat holdout/HS-001.md", joiner="", assignments=(),
                         program="cat", args=("holdout/HS-001.md",), redirects=(),
                         where="", opaque=False)
    placed_read = shell.Segment(text="cat holdout/HS-001.md", joiner="", assignments=(),
                                program="cat", args=("holdout/HS-001.md",), redirects=(),
                                where=str(root), opaque=False)
    yielded = list(read_walls._walked_wide([move, read], (seed,)))
    assert yielded[-1][5] is False, yielded[-1][4]
    assert yielded[-1][6] is True, yielded[-1][6]
    yielded = list(read_walls._walked_wide([move, placed_read, read], (seed,)))
    assert yielded[-1][5] is True, yielded[-1][4]
    assert yielded[1][6] is False, yielded[1][6]
    assert yielded[-1][6] is False, yielded[-1][6]


def test_the_raising_expansion_refuses_the_reads_behind_the_move(monkeypatch, world):
    """P2 (3), where the widened walk could not measure: the expansion
    raising, stood in by a raising reader at the one name the read wall
    calls it by (``rules.read_walls._glob``; nothing of ``hooks/reads.py``).
    E1's text is refused, with the rule's own word, for every caller whose
    row denies the holdout. GREEN on ``since``; on the round's base b2928800
    RED by an AttributeError, where the module has no ``_glob`` of its own;
    on the first pass's mark c71b071b RED by its assertion, where the walk
    passed on at the exception and the read judged clean at the seed."""
    def raising(*_args, **_kwargs):
        raise OSError("a raising reader stands in for the expansion")

    monkeypatch.setattr(read_walls, "_glob", types.SimpleNamespace(glob=raising))
    denying, _admitting = _callers()
    filled = _spell(world, FORMS[0][1])
    for agent in denying:
        code, said = _cell(world, _agent_type(agent), filled)
        assert code == 10, (agent, code, said)
        assert "class_denied" in said, (agent, said)


def test_the_hidden_directory_a_brace_group_names_is_among_the_hits(tmp_path):
    """The further shape W4 takes into this pass, at the pattern function's
    level alone: where the star that a brace group is read as begins a path
    part, the expansion of that part is made both as the star and as a dot
    followed by the star, so a hidden directory the group names is among the
    hits. Called on a built word in a folder of its own; no cell is handed
    to the hook for it. GREEN on ``since``; on the round's base b2928800
    and on the first pass's mark c71b071b RED by an AttributeError, where
    the module has no ``_widened_variants`` yet; red under its row of the
    round's own table, which drops the dot's expansion."""
    folder = tmp_path / "shape"
    (folder / ".factory" / "holdout").mkdir(parents=True)
    (folder / ".factory" / "holdout" / "HS-001.md").write_text("the scenario\n")
    word = str(folder / "{.factory,none}" / "holdout")
    variants = read_walls._widened_variants(word)
    assert any("/.*/" in variant for variant in variants), variants
    candidates = []
    for variant in variants:
        for hit in sorted(glob.glob(variant)):
            if os.path.isdir(hit):
                candidates.append(os.path.realpath(hit))
    assert os.path.realpath(str(folder / ".factory" / "holdout")) in candidates, (
        variants, candidates)


def test_the_base_walk_hands_on_these_values_behind_a_recorded_move(world):
    """P1 of the third pass, the walker's pin of what the holdout's git
    wall's reader is handed: over the reader's own parse of X1, walked as the
    base walk hands an inner level the state its parent left — the seed
    placed and one recorded move target, ``<root>/.factory``, handed in
    through the walk's own parameter — the first four values of every yield
    are the base walk's, written out here: the move by glob is placed, the
    literal move's candidates are the seed and the recorded target, the
    read's candidates are the seed, the recorded target and the directory
    the literal move reaches from it. No segment is built, nothing is handed
    to the hook, and no form with git in it stands anywhere. Each of the two
    landed rows walls_rule_breaks.json names (orch45-moves-reset,
    c2-2-candidate-resolution) turns this test red by an assertion: the
    lines the rows break feed the git wall's reader alone. GREEN on
    ``since`` and on the first pass's mark c71b071b; on the round's base
    b2928800 RED by an AttributeError, the walk of the pass's own not there
    yet."""
    _key, command, _kept_agent = X1
    filled = _spell(world, command)
    parsed = shell.parse(filled, world)
    seed = os.path.abspath(world)
    state = os.path.join(seed, ".factory")
    got = [(one[0].program, tuple(one[1]), bool(one[2]), bool(one[3]))
           for one in read_walls._walked_wide(parsed.segments, (seed,), (state,))]
    assert got == [
        ("cd", (), False, True),
        ("cd", (seed, state), True, True),
        ("cat", (seed, state, os.path.join(state, "holdout")), True, True),
    ], got


def test_a_move_by_glob_is_expanded_at_the_place_the_reader_placed_a_segment(world):
    """P3 (2) of the third pass, the place a placed segment joins: over the
    reader's own parse of the kept row R1, whose move's word is relative,
    walked from a seed that is not the root — the folder above it, which the
    builder was handed — the read's widened candidates hold
    ``<root>/.factory``, the directory the move's glob names from
    ``<root>``, where the reader placed the move. GREEN
    on ``since`` (where the walk resolves a move's word at the placed
    directories alone and the shape no kept row spells is not exercised),
    GREEN on the first pass's mark c71b071b; on the round's base b2928800
    RED by an AttributeError. Its row of the round's own table
    (cfp506-placed-ground-dropped) takes the placed segment's place out and
    turns this test red by an assertion."""
    texts = {key.split(" ")[0]: command for key, command, _kept_agent in FORMS}
    parsed = shell.parse(_spell(world, texts["R1"]), world)
    other = os.path.dirname(os.path.abspath(world))
    yielded = list(read_walls._walked_wide(parsed.segments, (other,)))
    assert yielded[-1][2], yielded[-1]
    assert os.path.join(world, ".factory") in yielded[-1][4], yielded[-1][4]


def test_the_widened_walk_yields_the_unplaced_cut_alone(tmp_path):
    """P3 (3) of the third pass, the conjunct that moved into the walk: over
    the reader's own parse of E1 in the world of many directories the
    move's own yield says no cut — the move is placed, and the seventh value
    is for a segment the reader could not place, and for no other — and the
    read's says cut. ::_bash refuses on that value. RED on ``since`` by its
    own assertion, where the conjunct of the refusal is not yet moved into
    the walk's yield and the move's own yield says cut; on the round's base
    b2928800 RED by an AttributeError; on the first pass's mark c71b071b RED
    by an IndexError, the walk there yielding six values. Its row of the
    round's own table (cfp506-unplaced-cut-yielded) yields the bare value
    and turns this test red by an assertion."""
    root = _walled_story_project(tmp_path)
    for index in range(202):
        (root / (".fac-%03dy" % index)).mkdir()
    (root / "holdout").mkdir()
    seed = os.path.abspath(str(root))
    texts = {key.split(" ")[0]: command for key, command, _kept_agent in FORMS}
    parsed = shell.parse(_spell(str(root), texts["E1"]), str(root))
    yielded = list(read_walls._walked_wide(parsed.segments, (seed,)))
    assert yielded[0][6] is False, yielded[0]
    assert yielded[-1][6] is True, yielded[-1]


def test_the_widened_walk_keeps_one_state_over_the_levels(world):
    """P4 of the third pass, the one state: over the reader's parse of U1
    with the read segment of E1's parse behind it — two parses of kept rows,
    handed to the walker alone — the outer read's base candidates are the
    seed alone and its widened candidates are the seed and
    ``<root>/.factory``, the directories an inner level's move names staying
    in the widened state for the outer segment behind the level; the same
    walk over U2's own parse: the read's and the closing segment's widened
    candidates are the seed and ``<root>/.factory``. GREEN on ``since`` and
    on the first pass's mark c71b071b; on the round's base b2928800 RED by
    an AttributeError. Its row of the round's own table
    (cfp506-state-kept-a-level) lays the widened places and the two values
    back, as they stood at the segment that carries an inner level, behind
    that level's last segment, and turns this test red by an assertion."""
    texts = {key.split(" ")[0]: command for key, command, _kept_agent in FORMS}
    seed = os.path.abspath(world)
    state = os.path.join(seed, ".factory")
    inner = shell.parse(_spell(world, texts["U1"]), world).segments
    read = shell.parse(_spell(world, texts["E1"]), world).segments[-1]
    assert read.program == "cat" and not read.where, read
    got = list(read_walls._walked_wide(tuple(inner) + (read,), (seed,)))
    assert got[-1][1] == (seed,), got[-1][1]
    assert got[-1][4] == (seed, state), got[-1][4]
    group = list(read_walls._walked_wide(
        shell.parse(_spell(world, texts["U2"]), world).segments, (seed,)))
    assert group[1][4] == (seed, state), group[1][4]
    assert group[2][4] == (seed, state), group[2][4]
