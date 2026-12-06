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


def test_the_world_walks_what_the_wall_walks():
    """The invariant the rider asks for, shape by shape: for every command
    the parse reads, the segments the wall's own walk
    (``rules/read_walls.py::_walked`` over ``segment.inner``) judges are,
    set for set, the segments the stream question's world enters — no
    segment is refused a direct read that the stream question cannot see
    (break: the one-level walk back, which drops the tree's deeper segments
    from the world)."""
    commands = (
        "cat /dev/stderr 2>>" + TARGET,
        "cat /dev/null >" + TARGET,
        "sh <<'EOF'\ncat /dev/stderr 2>>" + TARGET + "\nEOF",
        "sh -c \"sh -c 'cat /dev/stderr 2>>" + TARGET + "'\"",
        "sh -c 'sh -c \"cat /dev/stdin 0>>" + TARGET + "\"'",
        "sh -c \"sh -c \\\"sh -c 'cat /dev/stderr 2>>" + TARGET + "'\\\"\"",
        "sh -c \"sh <<'EOF'\ncat /dev/stderr 2>>" + TARGET + "\nEOF\"",
        "(cat /dev/stderr) 2>>" + TARGET,
        "bash <<< 'cat /dev/stderr 2>>" + TARGET + "'",
        "sh <<'EOF'\nexec 2>>" + TARGET + "\ncat /dev/stderr\nEOF",
    )
    for command in commands:
        parsed = parse(command, "/proj")
        wall = {id(segment) for segment in walk(parsed.segments)}
        world = {id(segment) for segment, _depth in reads._call_world(parsed.segments)}
        assert world == wall, command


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
