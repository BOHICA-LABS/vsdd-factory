"""The close-out's round co-final-product-30: the stream question walks what
the wall's walk walks (finding widen-agents-reviewers-r5-C1-1, the rider
"the stream rule walks what the wall walks"). The world of
:func:`vsdd.hooks.reads._call_world` is the parse's own tree —
``segment.inner`` at every depth, the body of a here-document fed to a shell
among it — not the shell string alone at one level, so a stream name reads
the redirects of every segment a direct read of it is judged beside.

Measured on 2026-12-06 at d1413e4a (the base, through the real hook): the
here-document, deep-string and subshell spellings of ``cat /dev/stderr
2>>/etc/hosts`` pass for the holdout-evaluator at the read-walls row and the
full registry while their direct twins block ``class_denied``. The
here-string (``<<<``) and every ``exec`` segment stay unread by the parse
itself at every depth — their direct twins pass too — so they are outside
this walk: a gap of the shell reader, not of the stream question."""

from __future__ import annotations

import os
import shutil
import subprocess

from vsdd.hooks import reads
from vsdd.hooks.shell import Segment, parse, walk

TARGET = "/etc/hosts"


def _stream(command):
    """The stream question's answer for one command line parsed the way the
    rule parses it."""
    return reads.stream_redirect_targets(parse(command, "/proj").segments)


def test_a_here_document_body_walks():
    """The body of a here-document fed to a shell is in the stream
    question's world: a stream name read inside it answers the target of the
    redirect its descriptor carries in the same body (break: the one-level
    walk back, which answers ``()``)."""
    assert _stream("sh <<'EOF'\ncat /dev/stderr 2>>" + TARGET + "\nEOF") == (TARGET,)


def test_a_shell_string_deeper_than_one_level_walks():
    """A shell string inside a shell string is walked: the segment the
    second level runs is in the world, at the depth it sits at, and the
    third level with it (break: the one-level walk back, which answers
    ``()`` for every spelling)."""
    assert _stream("sh -c \"sh -c 'cat /dev/stderr 2>>" + TARGET + "'\"") == (TARGET,)
    assert _stream("sh -c 'sh -c \"cat /dev/stdin 0>>" + TARGET + "\"'") == (TARGET,)
    assert _stream(
        "sh -c \"sh -c \\\"sh -c 'cat /dev/stderr 2>>" + TARGET + "'\\\"\""
    ) == (TARGET,)


def test_a_here_document_inside_a_shell_string_walks():
    """A here-document fed to a shell inside a shell string is walked: the
    body's segments are two levels deep and in the world (break: the
    one-level walk back, which answers ``()``)."""
    assert _stream(
        "sh -c \"sh <<'EOF'\ncat /dev/stderr 2>>" + TARGET + "\nEOF\""
    ) == (TARGET,)


def test_a_subshell_interior_walks():
    """A subshell's interior is in the world: the stream name it reads makes
    the redirect on the subshell's closer a read target (break: the
    one-level walk back, which answers ``()``)."""
    assert _stream("(cat /dev/stderr) 2>>" + TARGET) == (TARGET,)


def test_the_world_walks_what_the_wall_walks(tmp_path):
    """The invariant the rider asks for, shape by shape: for every command
    the parse reads, the segments the wall's own walk
    (``rules/read_walls.py::_walked`` over ``segment.inner``) judges are,
    set for set, among the segments the stream question's world enters — no
    segment is refused a direct read that the stream question cannot see.
    Since the close-out's last round (finding co-final-product-30-C2-1) the
    world is a superset and no longer the walk's equal: at the parse's own
    cutoff :data:`vsdd.hooks.shell.INNER_DEPTH` the world adds the one level
    the direct read's R5 re-parses, which the walk's ``segment.inner`` does
    not hold — the four-level spelling below is that level, and its direct
    twin's read is judged there. Measured on 2026-12-06 at 00b9acd3 (finding
    co-final-product-42-C2-2, the report's point 5): the world EQUALS the
    walk for every landed command but the four-level row, and holds exactly
    one segment more for that row — so the test pins the equality for every
    command but that row and ``len(world - wall) == 1`` for it, and a world
    that grew beyond that (the stream question reading deeper than the
    direct read) fails. Break: the ``depth == 0`` guard of the
    fallback put back, which drops the added level and leaves the
    four-level spelling empty."""
    # the fourth-level command, built from the module's FOUR_LEVEL constant
    # (the report's c04-four-levels spelling, finding co-final-product-42-C1-2:
    # a spelling closed in the wrong order is a syntax error under dash and
    # bash, and the parse reads it only leniently)
    four_level = FOUR_LEVEL.replace("2>> " + TARGET, "2>>" + TARGET)
    commands = (
        "cat /dev/stderr 2>>" + TARGET,
        "cat /dev/null >" + TARGET,
        "sh <<'EOF'\ncat /dev/stderr 2>>" + TARGET + "\nEOF",
        "sh -c \"sh -c 'cat /dev/stderr 2>>" + TARGET + "'\"",
        "sh -c 'sh -c \"cat /dev/stdin 0>>" + TARGET + "\"'",
        "sh -c \"sh -c \\\"sh -c 'cat /dev/stderr 2>>" + TARGET + "'\\\"\"",
        four_level,
        "sh -c \"sh <<'EOF'\ncat /dev/stderr 2>>" + TARGET + "\nEOF\"",
        "(cat /dev/stderr) 2>>" + TARGET,
        "bash <<< 'cat /dev/stderr 2>>" + TARGET + "'",
        "sh <<'EOF'\nexec 2>>" + TARGET + "\ncat /dev/stderr\nEOF",
    )
    for command in commands:
        parsed = parse(command, "/proj")
        wall = {id(segment) for segment in walk(parsed.segments)}
        world = {id(segment) for segment, _depth in reads._call_world(parsed.segments)}
        assert world >= wall, command
        if command == four_level:
            # the fourth level is the superset's strictness, measured
            # (finding co-final-product-42-C2-2, the report's point 5): the
            # world holds exactly one segment of the level the parse cut
            # off, and nothing more
            assert len(world - wall) == 1, command
        else:
            # every landed spelling: the world is the walk's equal
            assert world == wall, command
    # the fourth level is the superset's strictness: the world holds the
    # segments of the level the parse cut off, which the walk does not yield
    parsed = parse(four_level, "/proj")
    wall = {id(segment) for segment in walk(parsed.segments)}
    world = {id(segment) for segment, _depth in reads._call_world(parsed.segments)}
    assert world - wall, "the fourth level is missing from the world"
    # and the row itself is a shell that runs (findings
    # co-final-product-42-C1-2 and co-final-product-42-C2-1): under dash, in
    # tmp_path, with the row's target the bare relative name — no character
    # of the temp path enters the shell text — the target is absent before
    # the run and stands after it (only a nest whose every level parses
    # reaches the innermost redirect, which creates the file) and the shell
    # neither exits 2 nor names a syntax error; where /proc/self/fd stands
    # (Linux) a second run with the target holding the marker prints the
    # marker (on macOS the open of a write-only descriptor for reading is
    # refused, so the marker is asked for where /proc stands alone)
    if shutil.which("dash") is not None:
        marker = "WORLD-WALK-REVEALS-TARGET-42"
        row = four_level.replace(TARGET, "revealed.md")
        revealed = tmp_path / "revealed.md"
        assert not revealed.exists()

        def run():
            return subprocess.run(
                ["dash", "-c", row],
                cwd=str(tmp_path),
                capture_output=True,
                text=True,
                timeout=120,
            )

        done = run()
        assert revealed.exists(), (row, done.returncode, done.stdout, done.stderr)
        assert done.returncode != 2, (row, done.stdout, done.stderr)
        assert "yntax error" not in done.stderr, (row, done.stderr)
        if os.path.isdir("/proc/self/fd"):
            revealed.write_text(marker, encoding="utf-8")
            done = run()
            assert marker in done.stdout, (done.stdout, done.stderr)


FOUR_LEVEL = 'sh -c "sh -c \\"sh -c \\\\\\"sh -c \'cat /dev/stderr 2>> ' + TARGET + '\'\\\\\\"\\""'
FOUR_LEVEL_REPORT_BYTES = (
    'sh -c "sh -c \\"sh -c \\\\\\"sh -c \'cat /dev/stderr 2>> /etc/hosts\'\\\\\\"\\""'
)


def test_the_four_level_nests_read_as_deep_as_the_direct_read():
    """The stream question reads exactly as deep as the direct read and no
    deeper (finding co-final-product-30-C2-1, the ruling's invariant): over
    nests of one to five levels, of ``sh -c``, ``bash -c``, a here-document
    and a subshell at each level, whenever the direct read —
    :func:`reads.read_targets` over the walk of the parsed direct twin, the
    rule's own judgment — names the target, the stream twin ``cat
    /dev/stderr 2>>/etc/hosts`` names it from
    :func:`reads.stream_redirect_targets` too. At four levels the direct
    read sees the level the parse's INNER_DEPTH cut off, through R5's
    one-level entry of the walked segment, and the stream question answers
    with it; at five levels neither reads the innermost command and the
    implication holds empty (break: the ``depth == 0`` guard of the
    fallback put back, which empties the fourth level and fails the four-
    deep rows)."""
    def wrap(shape, inner, index):
        if shape in ("sh -c", "bash -c"):
            return shape + " '" + inner.replace("'", "'\\''") + "'"
        if shape == "heredoc":
            return "sh <<'E%d'\n%s\nE%d\n" % (index, inner, index)
        return "(" + inner + ")"

    # the measured spelling of the finding, byte for byte the report's
    # c04-four-levels form
    assert FOUR_LEVEL == FOUR_LEVEL_REPORT_BYTES
    assert reads.stream_redirect_targets(parse(FOUR_LEVEL, "/proj").segments) == (TARGET,)

    shapes = ("sh -c", "bash -c", "heredoc", "subshell")
    for shape in shapes:
        for levels in range(1, 6):
            stream = "cat /dev/stderr 2>>" + TARGET
            direct = "cat " + TARGET
            for index in range(levels):
                stream = wrap(shape, stream, index)
                direct = wrap(shape, direct, index)
            parsed = parse(direct, "/proj")
            direct_names = any(
                TARGET in reads.read_targets(segment)
                for segment in walk(parsed.segments)
            )
            stream_named = reads.stream_redirect_targets(parse(stream, "/proj").segments)
            if direct_names:
                assert stream_named == (TARGET,), (shape, levels)
            else:
                # the other half of "as deep and no deeper" (finding
                # co-final-product-42-C2-2, the report's point 5): where the
                # direct twin names no target — five levels and deeper — the
                # stream twin names none
                assert stream_named == (), (shape, levels, stream_named)
            if levels == 4 and shape in ("sh -c", "bash -c"):
                # the level the parse cut off: read direct, so read by the
                # stream question (a here-document tower stops a level
                # earlier for both twins and the implication holds empty)
                assert direct_names, (shape, levels)


def test_a_hand_built_segments_string_still_enters_one_level():
    """A segment built by hand, the parse's interior absent, keeps its shell
    string entered one level: the walk as it read before the rider, unchanged
    where the parse gave nothing to walk."""
    segment = Segment(
        text="sh -c 'cat /dev/stderr 2>>" + TARGET + "'",
        joiner="",
        assignments=(),
        program="sh",
        args=(
            "-c",
            "cat /dev/stderr 2>>" + TARGET,
        ),
        redirects=(),
        where="/proj",
        opaque=False,
    )
    assert reads.stream_redirect_targets((segment,)) == (TARGET,)


def test_a_stream_beside_a_devnull_redirect_in_the_tree_answers_nothing():
    """The narrowing the walk keeps: a stream name beside a redirect to
    ``/dev/null`` — inside a here-document's body, where the walk now
    reaches — answers no target, and the exemption stands."""
    assert _stream("sh <<'EOF'\ncat /dev/stderr 2>>/dev/null\nEOF") == ()
