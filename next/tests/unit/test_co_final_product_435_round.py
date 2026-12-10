"""ORCH-878 (the close-out's last round, one entry): the stream question —
the whole-command reading that turns every path a redirect of the command
opens into a read target when any segment spells a stream name — judged a
redirect of a segment with no place at the project's root, while the read
wall judges that segment's own words at every candidate placement
(rules/read_walls.py::_walked, the one rule of fix-walls-rule-C2-1, R1).
After a move the parse cannot thread — pushd, popd, ``cd -`` — the parse
leaves the later segments' ``where`` empty, and the stream reader resolved
the redirect's relative text at ``segment.where or ""``, so the stream twin
passed where its direct twin was refused ``read-walls/class_denied``.

Measured first, on the base ``ee39fea8`` (2026-12-09), through the real hook
(read-walls row alone, in process, no command run by a shell), for
vsdd-factory:implementer, vsdd-factory:test-writer and the main session with
the wall on: each stream twin below exited 0 where its direct twin was
refused ``read-walls/class_denied``; the device control
(``2>>/dev/null`` behind the same move) stayed allowed; the
holdout-evaluator's outside twin (``pushd /etc`` and ``hosts``) was refused,
stream and direct alike; the placed anchors answered
``cd .factory && cat /dev/stderr 2>> holdout/HS-001.md`` blocked,
``cat /dev/stderr 2>> holdout/HS-001.md`` (no move) allowed,
``pushd .factory >/dev/null && cat /dev/stderr 2>> /etc/hostname``
(absolute target) allowed. The cure lets the stream question judge a
redirect of a segment with no place at every candidate placement, as the
wall's own walk judges that segment's words; the wall only narrows."""

from __future__ import annotations

import os

import pytest

from tests.hooks.test_walls_read_rule import (
    CODE_REVIEWER,
    HOLDOUT_EVALUATOR,
    IMPLEMENTER,
    allowed,
    blocks,
    make,
    tool_payload,
)
from vsdd.hooks import reads
from vsdd.hooks.shell import parse
from vsdd.rules import read_walls

TEST_WRITER = "vsdd-factory:test-writer"

HEREDOC_STREAM = "bash <<'VSDD_EOF'\npushd .factory >/dev/null\ncat /dev/stderr 2>> holdout/HS-001.md\nVSDD_EOF"

#: The rider's own forms: a stream read behind a move the parse cannot thread.
STREAM_TWINS = [
    ("pushd", "pushd .factory && cat /dev/stderr 2>> holdout/HS-001.md"),
    ("pushd silenced", "pushd .factory >/dev/null && cat /dev/stderr 2>> holdout/HS-001.md"),
    ("popd and cd -", "cd .factory && cd .. && cd - && cat /dev/stderr 2>> holdout/HS-001.md"),
    ("pushd pushd popd", "pushd .factory && pushd / && popd && cat /dev/stderr 2>> holdout/HS-001.md"),
    ("bash -c", "bash -c 'pushd .factory >/dev/null && cat /dev/stderr 2>> holdout/HS-001.md'"),
    ("here-document", HEREDOC_STREAM),
    ("third descriptor", "pushd .factory >/dev/null && cat /dev/fd/3 3>> holdout/HS-001.md"),
]

#: Their direct twins: the same moves, the segment's own words read.
DIRECT_TWINS = [
    ("pushd", "pushd .factory && cat holdout/HS-001.md"),
    ("pushd silenced", "pushd .factory >/dev/null && cat holdout/HS-001.md"),
    ("popd and cd -", "cd .factory && cd .. && cd - && cat holdout/HS-001.md"),
    ("pushd pushd popd", "pushd .factory && pushd / && popd && cat holdout/HS-001.md"),
    ("bash -c", "bash -c 'pushd .factory >/dev/null && cat holdout/HS-001.md'"),
    ("here-document", "bash <<'VSDD_EOF'\npushd .factory >/dev/null\ncat holdout/HS-001.md\nVSDD_EOF"),
    ("third descriptor", "pushd .factory >/dev/null && cat holdout/HS-001.md"),
]

CONTROL = "pushd .factory >/dev/null && cat /dev/stderr 2>>/dev/null"

#: The rider's fifth form with the move outside the shell string (the
#: confirmation's first finding): the walk's state must cross from the
#: caller's level into the level the parse read the ``bash -c`` string at.
MOVE_BEFORE_STRING = "pushd .factory && bash -c 'cat /dev/stderr 2>> holdout/HS-001.md'"
MOVE_BEFORE_STRING_DIRECT = "pushd .factory && bash -c 'cat holdout/HS-001.md'"

#: Two more of the confirmation's comparisons beside the round's forms: a
#: subshell that holds a move, and a move whose target names no literal.
SUBSHELL_HOLDING_A_MOVE = "(pushd .factory; cat /dev/stderr 2>> holdout/HS-001.md)"
CD_VARIABLE = "cd $X && cat /dev/stderr 2>> holdout/HS-001.md"

OUTSIDE_STREAM = "pushd /etc >/dev/null && cat /dev/stderr 2>> hosts"
OUTSIDE_DIRECT = "pushd /etc >/dev/null && cat hosts"

#: The one placed form the cure moved (the confirmation's own spelling, no
#: other): a descriptor the command's own redirect opens, read back by its
#: /dev/fd name, in a command with no move.
PLACED_THIRD_DESCRIPTOR = "cat /dev/fd/3 3>> .factory/holdout/HS-001.md"


@pytest.fixture
def project(tmp_path):
    """The read-wall test's own project: holdout scenario, product classes,
    the state exclusion, the wall on."""
    return make(tmp_path)


def test_rider_forms_stream_twin_blocked_implementer(project):
    """Each of the rider's forms, its stream twin read of the holdout scenario
    behind a move the parse cannot thread, is refused class_denied for the
    implementer (measured allowed on the base ee39fea8: the finding)."""
    for name, form in STREAM_TWINS:
        blocks(project, tool_payload("Bash", {"command": form}, agent=IMPLEMENTER), "class_denied")


def test_rider_forms_stream_twin_blocked_test_writer(project):
    """The same for the test-writer (measured allowed on the base)."""
    for name, form in STREAM_TWINS:
        blocks(project, tool_payload("Bash", {"command": form}, agent=TEST_WRITER), "class_denied")


def test_rider_forms_stream_twin_blocked_main_wall_on(project):
    """The same for the main session with the wall on (measured allowed on
    the base): no agent type, the default ``main_session_wall``."""
    for name, form in STREAM_TWINS:
        blocks(project, tool_payload("Bash", {"command": form}, agent=None), "class_denied")


def test_direct_twins_blocked_implementer(project):
    """Each direct twin — the same moves, the segment's own words — stays
    refused class_denied, as on the base and as tests/hooks
    test_bash_tokens keeps the plain form."""
    for name, form in DIRECT_TWINS:
        blocks(project, tool_payload("Bash", {"command": form}, agent=IMPLEMENTER), "class_denied")


def test_control_null_device_behind_the_move_stays_allowed(project):
    """The rider's control: the redirect to the null device behind the same
    move stays allowed — the device is dropped before any placement is read
    (measured allowed on the base)."""
    allowed(project, tool_payload("Bash", {"command": CONTROL}, agent=IMPLEMENTER))
    allowed(project, tool_payload("Bash", {"command": CONTROL}, agent=None))


def test_holdout_evaluator_outside_twin_refused_both_ways(project):
    """The holdout-evaluator's twin with an outside file is refused, stream
    and direct alike (measured on the base)."""
    blocks(project, tool_payload("Bash", {"command": OUTSIDE_STREAM}, agent=HOLDOUT_EVALUATOR), "class_denied")
    blocks(project, tool_payload("Bash", {"command": OUTSIDE_DIRECT}, agent=HOLDOUT_EVALUATOR), "class_denied")


def test_a_placed_segment_answers_as_on_the_base(project):
    """The wall only narrows: a segment the parse placed answers as on the
    base — the literal ``cd``'s stream twin already blocked (the parse
    threads a literal cd), the no-move, absolute-target and device forms
    allowed. One placed form does not answer as on the base and is not
    among these four: a descriptor from 3 to 9 read back by its /dev/fd
    name beside the command's own redirect onto a walled file, held by
    ``test_the_placed_third_descriptor_cell_is_refused``."""
    blocks(project, tool_payload(
        "Bash", {"command": "cd .factory && cat /dev/stderr 2>> holdout/HS-001.md"},
        agent=IMPLEMENTER), "class_denied")
    allowed(project, tool_payload(
        "Bash", {"command": "cat /dev/stderr 2>> holdout/HS-001.md"}, agent=IMPLEMENTER))
    allowed(project, tool_payload(
        "Bash", {"command": "pushd .factory >/dev/null && cat /dev/stderr 2>> /etc/hostname"},
        agent=IMPLEMENTER))
    allowed(project, tool_payload(
        "Bash", {"command": "pushd .factory >/dev/null && cat /dev/stderr 2>>/dev/null"},
        agent=IMPLEMENTER))


def test_code_reviewer_stream_twins_blocked_like_its_direct_reads(project):
    """The code-reviewer denies the holdout class (walls.toml's row), so its
    stream twins answer as its direct reads do once the unplaced segment is
    judged at its candidate placements — on the base the reader's misplacing
    at the project's root passed them (the finding's own measurement, a
    defect pinned by no test)."""
    for name, form in (STREAM_TWINS[0], STREAM_TWINS[2], STREAM_TWINS[4], STREAM_TWINS[5]):
        blocks(project, tool_payload("Bash", {"command": form}, agent=CODE_REVIEWER), "class_denied")


def test_move_state_enters_a_deeper_level(project):
    """The rider's fifth form with the move outside the shell string, refused
    ``class_denied`` for the implementer and for the main session with the
    wall on. The answer rides on the walk's recursion carrying the parent's
    placed directories and move targets into the level the parse read the
    ``bash -c`` string at — ``_candidate_placements``'s own
    ``walk(level + 1, here, ours)`` — exactly as the read wall's
    rules/read_walls.py::_walked passes its state on for the direct read,
    whose twin is refused on the base as well. Measured exit 0 for both
    callers on the base ee39fea8 and green under every landed test, the
    confirmation's first finding: no landed test held the cell."""
    blocks(project, tool_payload("Bash", {"command": MOVE_BEFORE_STRING}, agent=IMPLEMENTER), "class_denied")
    blocks(project, tool_payload("Bash", {"command": MOVE_BEFORE_STRING}, agent=None), "class_denied")
    blocks(project, tool_payload("Bash", {"command": MOVE_BEFORE_STRING_DIRECT}, agent=IMPLEMENTER), "class_denied")


def test_copy_walk_agrees_with_the_wall_walk(project):
    """The reader's mirrored walk gives every segment that carries a
    path-opening redirect the candidates and the unplaced flag the read
    wall's walk gives it, over the round's forms, their direct twins, a
    subshell that holds a move and a ``cd $X``: hooks/reads.py ::
    _candidate_placements and :: _move_candidates are second copies of
    rules/read_walls.py :: _walked and :: _move_targets (the mirror is the
    price of the rule's import of the reader), so a drift of either walk
    turns this red. The comparison runs at a real project directory — the
    walk keeps a move's target by ``isdir`` — and over the
    redirect-carrying segments only: a holder the parse stamped no ``where``
    on (a subshell that holds a move) has no candidates in the copy where
    the wall's walk starts from the seed, and it carries no redirect of its
    own."""
    for _name, form in (*STREAM_TWINS, *DIRECT_TWINS):
        _walks_agree(project, form)
    _walks_agree(project, SUBSHELL_HOLDING_A_MOVE)
    _walks_agree(project, CD_VARIABLE)


def test_the_placed_third_descriptor_cell_is_refused(project):
    """The one placed cell the cure moved, taken in by the orchestrating
    session's word of 04:55 on 2026-12-10 (ORCH-2275): a descriptor from 3
    to 9 that the command's own redirect opens, read back by its /dev/fd
    name, is a stream name for every segment, with a place or without one.
    ``cat /dev/fd/3 3>> .factory/holdout/HS-001.md`` has no move, one
    segment placed at the project's root, and really reads the scenario
    (the confirmation printed a file through it in bash and in dash). The
    read walls' row refuses it ``class_denied`` for the implementer, the
    test-writer and the main session with the wall on. On the base ee39fea8
    the row passed all three (measured exit 0), where the whole registry
    refused the same command by the write rule
    (``write-scopes/shell_state_write``). The form is the confirmation's
    own: no other descriptor and no other spelling is written here."""
    for agent in (IMPLEMENTER, TEST_WRITER, None):
        blocks(project, tool_payload("Bash", {"command": PLACED_THIRD_DESCRIPTOR}, agent=agent), "class_denied")


def test_the_walks_agree_where_the_state_crosses_into_a_deeper_level(project):
    """The rest of the confirmation's first finding
    (co-final-product-435-C1-1): the walk carries two things into a deeper
    level, the parent's move targets and the parent's placed directories.
    ``test_move_state_enters_a_deeper_level`` holds the first. With the
    second dropped (``here = list(placed)`` read as ``here = []``) every
    test of the round stayed green (measured: 10 passed), while the reader's
    copy gave the inner ``cat`` of the move-before-the-string form the
    candidates ``(<project>/.factory,)`` where the wall's walk gives
    ``(<project>, <project>/.factory)``. The round's two forms whose state
    crosses into an inner level with the move outside the string are held
    to the wall's walk here, segment by segment."""
    _walks_agree(project, MOVE_BEFORE_STRING)
    _walks_agree(project, MOVE_BEFORE_STRING_DIRECT)


def _walks_agree(project, form):
    """The two walks agree, segment by segment, on one command parsed at the
    project: the wall's yield against the reader's mirror, in the pre-order
    both walk."""
    seed = os.path.abspath(str(project))
    parsed = parse(form, seed)
    world = reads._call_world(parsed.segments)
    copied = reads._candidate_placements(world)
    walked = list(read_walls._walked(parsed.segments, (seed,)))
    assert len(walked) == len(copied), form
    for (segment, candidates, unplaced, _whole), (own, own_unplaced) in zip(walked, copied):
        if not any(reads._redirect_opens(r.op, r.target) for r in segment.redirects):
            continue
        assert own_unplaced == unplaced, (form, segment.text)
        assert own == candidates, (form, segment.text)
