"""The close-out's last round co-final-product-42: the fault path of the
stream question. The rider of finding widen-agents-reviewers-r6-C2-2 names
next/tests/hooks/test_walls_read_reads.py for this test; that file is on
another round's lines, so the test stands here.

The orchestrating session ruled on 2026-11-30 that the ``try`` of
:func:`vsdd.hooks.reads.stream_redirect_targets` goes, so that a fault
leaves as the rule's error; the read-walls page says any crash blocks
(``rule_error``). The reader held the opposite: ``except Exception: return
()`` — every redirect target the stream rule should judge dropped, the
stream name itself staying exempt in the collection of the command's words,
so the command passed the stream rule on a fault."""

from __future__ import annotations

import itertools

import pytest

from tests.hooks.test_walls_read_rule import (
    HOLDOUT_EVALUATOR,
    allowed,
    blocks,
    fire,
    make,
    tool_payload,
)
from vsdd.hooks.shell import Segment, parse

COMMAND = "cat /dev/stderr 2>>/x/s"


def test_a_fault_of_the_stream_question_propagates(monkeypatch):
    """The stream reader does not answer "no targets" when it faults: a
    fault of the reader's own walk leaves as the exception it is, for the
    rule to answer ``rule_error`` (the recorded departure WR-walls-read-C2-2,
    as ``recursive_roots`` answers). Break: the ``except`` restored, which
    answers ``()`` again and fails this test."""
    import vsdd.hooks.reads as hook_reads

    def boom(call, home):
        raise RuntimeError("the reader faults")

    monkeypatch.setattr(hook_reads, "_whole_call_stream_targets", boom)
    with pytest.raises(RuntimeError):
        hook_reads.stream_redirect_targets(parse(COMMAND, "/proj").segments, "")


def test_a_fault_of_the_stream_question_is_the_rules_error(tmp_path, monkeypatch):
    """Through the real hook, a fault of the stream question blocks as the
    rule's error and never as an unjudged pass: ``cat /dev/stderr 2>>/x/s``
    as the holdout-evaluator is ``rule_error`` when the reader's walk faults
    (the unbroken command is refused ``class_denied`` by the stream rule,
    which the sanity row pins). Break: the ``except`` restored — the faulted
    call answers exit 0, no rule_error, and the test fails."""
    import vsdd.hooks.reads as hook_reads

    project = make(tmp_path)

    def boom(call, home):
        raise RuntimeError("the reader faults")

    monkeypatch.setattr(hook_reads, "_whole_call_stream_targets", boom)
    err = blocks(
        project,
        tool_payload("Bash", {"command": COMMAND}, agent=HOLDOUT_EVALUATOR),
        "rule_error",
    )
    assert "read-walls/rule_error" in err, err
    # and with the full registry, not this unit's row alone
    code_, _out, err = fire(
        project,
        tool_payload("Bash", {"command": COMMAND}, agent=HOLDOUT_EVALUATOR),
        entries=None,
    )
    assert code_ == 10, err
    assert "read-walls/rule_error" in err, err
    monkeypatch.undo()
    # sanity: unbroken, the same command is refused by the stream rule as a
    # class denial, and a command that names no stream passes
    blocks(
        project,
        tool_payload("Bash", {"command": COMMAND}, agent=HOLDOUT_EVALUATOR),
        "class_denied",
    )
    allowed(
        project,
        tool_payload("Bash", {"command": "cat /dev/null"}, agent=HOLDOUT_EVALUATOR),
    )


# The tokens the two readings of grep's arguments know: the flags and values
# of the spellings the base read and of the spellings fix-walls-rule-C1-3
# added (finding co-final-product-42-C1-1).
GREP_TOKENS = (
    "-r",
    "-R",
    "-d",
    "-ed",
    "-fd",
    "-nd",
    "-e",
    "recurse",
    "skip",
    "--directories",
    "--dir",
    "--recursive",
    "--rec",
)


def _base_grep_is_recursive(args) -> bool:
    """The base reading of the tree 49734b15 (the shared grep/ls branch as it
    stood there): ``--recursive`` and ``--dereference-recursive`` whole, an
    r/R cluster, every other ``--`` word skipped."""
    for arg in args:
        if arg in ("--recursive", "--dereference-recursive"):
            return True
        if arg.startswith("--"):
            continue
        if arg.startswith("-") and len(arg) > 1 and any(c in "rR" for c in arg[1:]):
            return True
    return False


def test_the_four_value_position_spellings():
    """The four spellings of finding co-final-product-42-C1-1, read
    recursive before anything else: a -r standing where -d's value would be
    — after a cluster ending in d, after -e and -d apart, after a
    --directories abbreviation — is a flag of the call all the same. Break:
    the ``continue`` of the value branch restored, which swallows the word
    after -d."""
    import vsdd.hooks.reads as hook_reads

    for command in (
        "grep -ed -r .factory",
        "grep -e -d -r .factory",
        "grep -fd -r .factory",
        "grep -e --directories -r .factory",
    ):
        segments = parse(command, "/proj").segments
        assert hook_reads._is_recursive(segments[0]), command


def test_the_base_grep_recursion_reading_holds_in_every_spelling():
    """A differential over generated grep argument lists (finding
    co-final-product-42-C1-1): over every ordered list of up to four tokens
    of :data:`GREP_TOKENS` (30,940 lists — finding co-final-product-42-C2-2:
    combinations keep the tokens' order, and -r and -R stand first in
    :data:`GREP_TOKENS`, so no generated combination ever puts a short -r or
    -R behind a value-taking word), wherever the base reading — the tree
    49734b15's — read the call recursive, ``_is_recursive`` reads it
    recursive: the wall only narrows, and a -r, -R or --recursive standing
    where -d's value would be is read all the same. Break: the ``continue``
    of the value branch restored, which swallows the word after -d, after a
    cluster ending in d and after a --directories abbreviation (the lists
    that begin ``-d, -r`` diverge without the fix)."""
    import vsdd.hooks.reads as hook_reads

    divergent = []
    for size in range(1, 5):
        for combo in itertools.product(GREP_TOKENS, repeat=size):
            segment = Segment(
                text="",
                joiner="",
                assignments=(),
                program="grep",
                args=combo,
                redirects=(),
                where="/proj",
                opaque=False,
            )
            if _base_grep_is_recursive(combo) and not hook_reads._is_recursive(segment):
                divergent.append(combo)
    assert not divergent, divergent[:16]
