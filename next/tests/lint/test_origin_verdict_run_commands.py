"""O-RUN's lint (decision D36-21): every registered command whose longest
``[callers]`` entry sits in ``pipeline`` or ``measure`` takes ``--run``, or is
in ``origin.RUN_COMMANDS``, or is named in ``ACCEPTS_NOTHING`` — and the
worked examples of the table."""

from __future__ import annotations

import argparse

from vsdd.cli import dispatch
from vsdd.hooks import origin as OR
from vsdd.hooks import shell
from vsdd.hooks.policy import tables
from vsdd.rules import gate_guard as GG

#: The commands that accept nothing for a run and are named here: a derived
#: view and a repair (O-RUN). One home; the finding D36-21 lint reads it.
ACCEPTS_NOTHING = ("report debt", "status --fix")


def _longest_overall(words, groups) -> tuple[str, str] | None:
    """The longest entry over every group that matches ``words``, as (group,
    text); ``None`` when no entry matches."""
    best, best_group, best_len = None, None, -1
    for group, entries in groups.items():
        for text in entries:
            parts = tuple(text.split())
            if parts and words[: len(parts)] == parts and len(parts) > best_len:
                best, best_group, best_len = text, group, len(parts)
    return (best_group, best) if best else None


def _takes_run(command) -> bool:
    """Whether the command's own parser holds the ``--run`` option: its
    ``configure`` is asked for a parser, whose options are read back. A
    command with no ``configure`` of its own takes no option."""
    parser = argparse.ArgumentParser(add_help=False)
    if command.configure is not None:
        command.configure(parser)
    for action in parser._actions:  # the options are the parser's data
        if isinstance(action, (argparse._StoreAction, argparse._StoreTrueAction,
                               argparse._StoreConstAction, argparse._AppendAction)):
            if "--run" in (action.option_strings or []):
                return True
    return False


def _problems(groups) -> list[str]:
    """The violations of O-RUN's rule over the registered commands against the
    ``[callers]`` groups given: one line per command that matches
    ``pipeline`` or ``measure`` longest and takes no ``--run``."""
    problems = []
    for words, command in dispatch.commands().items():
        found = _longest_overall(words, groups)
        if found is None:
            continue
        group, text = found
        if group not in ("pipeline", "measure"):
            continue  # another group holds its longest entry
        if _prefixes(OR.RUN_COMMANDS, words):
            continue
        if _prefixes(ACCEPTS_NOTHING, words):
            continue
        if _takes_run(command):
            continue
        problems.append(f"vsdd {' '.join(words)}: matches {text!r} ({group}) and takes no --run")
    return problems


def test_groups():
    """Every registered command whose longest `[callers]` entry is in
    ``pipeline`` or ``measure`` takes ``--run``, is in ``RUN_COMMANDS``, or is
    named in ``ACCEPTS_NOTHING``."""
    walls = tables().walls
    groups = walls.get("callers", {})
    assert "pipeline" in groups and "measure" in groups
    assert _problems(groups) == []


def test_groups_fixture_table():
    """A fixture table fails the rule (WR-origin-verdict-14): a stand-in that
    classifies ``vsdd status`` — which takes no ``--run`` — into ``pipeline``
    is collected as a problem, named with the command and the entry."""
    fixture = {"pipeline": ["status"], "measure": ["gate sweep"]}
    problems = _problems(fixture)
    assert problems, "the fixture table failed nothing"
    assert any(
        line.startswith("vsdd status:") and "pipeline" in line for line in problems
    ), problems
    # The shipped table, sane again: the same collector stays silent.
    assert _problems(tables().walls.get("callers", {})) == []


def _prefixes(texts, words) -> bool:
    for text in texts:
        parts = tuple(text.split())
        if words[: len(parts)] == parts:
            return True
    return False


def test_examples():
    """The worked examples of O-RUN, by hand, through the function the hook
    and the dispatcher share. Yes: the run commands and ``--run`` in its
    spellings. No: the reads, the repairs, the scoped forms."""
    def call(text):
        command = shell.parse(text, "/tmp")
        segment = command.segments[0]
        picked = GG.tool_call(segment)
        assert picked is not None, text
        return picked

    for yes in (
        "vsdd gate red S --run r",
        "vsdd survey story",
        "vsdd idea register x",
        "vsdd gate plan",
        "vsdd checkpoint --run=r-1",
    ):
        assert OR.is_run_command(call(yes)) is True, yes
    for no in (
        "vsdd status",
        "vsdd gate spec --only prd",
        "vsdd gate plan --story S",
        "vsdd status --fix",
        "vsdd report debt",
        "vsdd spike open",
    ):
        assert OR.is_run_command(call(no)) is False, no
