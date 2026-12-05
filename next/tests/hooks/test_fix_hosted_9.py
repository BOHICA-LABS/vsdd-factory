"""The guard of the interpreters' differential (the finding ORCH-524): the
landed test's tables and the grammar they are read from cannot disagree
unseen, and the differential's row count does not depend on what stands
installed for an interpreter it never runs. Nothing here runs a real ruby
and nothing installs one: the ruby of the play is a stand-in script of the
test's own, exit 0, first on the PATH."""

from __future__ import annotations

import os
import re
import shutil

from tests.hooks import test_rules_bash_destructive as landed
from vsdd.rules import bash_destructive


def _grammar_problems(grammar) -> list:
    """The faults of the landed test's tables against ``grammar``, each
    naming its interpreter: every interpreter of the grammar is exactly one
    of RUN (a key of both marker-program tables), STOOD FOR (python, by
    python3, whose grammar row is the same) or NOT RUN (a key of _NOT_RUN
    whose reason is not empty); the two marker-program tables hold the same
    names; _NOT_RUN names only interpreters of the grammar and none that is
    run. A stood-for python that a table of the test's holds besides, and
    a _NOT_RUN key whose reason is empty, are problems of their own. A
    missing _NOT_RUN table is simply an empty one: on a tree before
    the table existed, every interpreter it would have held comes back a
    problem by name."""
    not_run = getattr(landed, "_NOT_RUN", {})
    problems = []
    for interpreter in grammar:
        if interpreter == "python":
            if "python3" not in grammar:
                problems.append(
                    "python: the grammar holds it and its stand-for "
                    "python3 it does not")
            elif grammar["python"] != grammar["python3"]:
                problems.append(
                    "python: its row and its stand-for python3's row differ")
            for table in ("_STDIN_PROGRAM", "_SCRIPT_PROGRAM", "_NOT_RUN"):
                if interpreter in getattr(landed, table, {}):
                    problems.append(
                        "python: stood for by python3 and also a key "
                        f"of {table}")
            continue
        if interpreter in landed._STDIN_PROGRAM \
                and interpreter in landed._SCRIPT_PROGRAM:
            continue
        if not_run.get(interpreter):
            continue
        if interpreter in not_run:
            problems.append(
                f"{interpreter}: _NOT_RUN holds it without a reason")
            continue
        problems.append(
            f"{interpreter}: in no table of the test's — neither marker "
            "program runs it and _NOT_RUN does not hold it")
    for name in sorted(set(landed._STDIN_PROGRAM)
                       ^ set(landed._SCRIPT_PROGRAM)):
        problems.append(
            f"{name}: one table of marker programs holds it, the other "
            "does not")
    for name in not_run:
        if name not in grammar:
            problems.append(
                f"{name}: _NOT_RUN names it and the grammar does not")
        elif name in landed._STDIN_PROGRAM \
                and name in landed._SCRIPT_PROGRAM:
            problems.append(
                f"{name}: _NOT_RUN names it and the marker programs run it")
    return problems


def test_the_tables_hold_the_grammar():
    """The landed tables answer for the real grammar without a problem."""
    assert _grammar_problems(bash_destructive._INTERPRETER_GRAMMAR) == []


def test_a_copy_out_of_step_names_the_interpreter():
    """A grammar that gains an interpreter the tables do not name, or loses
    one that _NOT_RUN holds, is answered with that interpreter's name: the
    day the grammar and the test's tables disagree, the disagreement is
    named, on every machine."""
    grammar = bash_destructive._INTERPRETER_GRAMMAR
    gained = dict(grammar)
    gained["lua"] = ({}, {}, False)
    problems = _grammar_problems(gained)
    assert any(item.startswith("lua") for item in problems), problems
    lost = {name: row for name, row in grammar.items() if name != "ruby"}
    problems = _grammar_problems(lost)
    assert any(item.startswith("ruby") for item in problems), problems


def test_a_stood_for_python_tabled_and_a_reasonless_key_are_named(
        monkeypatch):
    """Python, stood for by python3, is named when a table of the test's
    holds it besides, and a key of _NOT_RUN whose reason is empty gets its
    own message and not the one that says _NOT_RUN does not hold it: every
    interpreter of the grammar is exactly one of RUN, STOOD FOR or NOT RUN,
    the stood-for one included (the finding fix-hosted-9-C1-1)."""
    grammar = bash_destructive._INTERPRETER_GRAMMAR
    original_not_run = dict(getattr(landed, "_NOT_RUN", {}))
    original_stdin = dict(landed._STDIN_PROGRAM)
    original_script = dict(landed._SCRIPT_PROGRAM)

    monkeypatch.setattr(
        landed, "_NOT_RUN", dict(original_not_run, python="stood for"))
    problems = _grammar_problems(grammar)
    assert problems == [
        "python: stood for by python3 and also a key of _NOT_RUN"], problems

    monkeypatch.setattr(
        landed, "_STDIN_PROGRAM",
        dict(original_stdin, python=("py.stdin",)))
    monkeypatch.setattr(
        landed, "_SCRIPT_PROGRAM",
        dict(original_script, python=("py.script",)))
    monkeypatch.setattr(landed, "_NOT_RUN", dict(original_not_run))
    problems = _grammar_problems(grammar)
    assert problems == [
        "python: stood for by python3 and also a key of _STDIN_PROGRAM",
        "python: stood for by python3 and also a key of _SCRIPT_PROGRAM",
    ], problems

    # restored from the copies taken at the top: a copy of the table as the
    # second case left it would keep python a key of the marker programs
    # (fix-hosted-9-C2-1)
    monkeypatch.setattr(landed, "_STDIN_PROGRAM", dict(original_stdin))
    monkeypatch.setattr(landed, "_SCRIPT_PROGRAM", dict(original_script))
    monkeypatch.setattr(landed, "_NOT_RUN", dict(original_not_run, ruby=""))
    problems = _grammar_problems(grammar)
    assert problems == ["ruby: _NOT_RUN holds it without a reason"], problems


def test_the_differential_counts_alike_with_and_without_ruby(
        bash_project, tmp_path, monkeypatch, capsys):
    """The landed differential, played twice, holds the same count of rows
    with a stand-in named ruby first on the PATH and with ruby hidden
    (``shutil.which`` answering None for ruby alone): the count does not
    depend on whether ruby is installed. Before the change, on the base
    b6dd1edb of 2026-12-05, the stand-in play died at ``scripts[binary]``
    with KeyError: 'ruby'. Measured on that base afterwards: 1,900 rows a
    play, the two halves equal."""
    bindir = tmp_path / "bin-ruby"
    bindir.mkdir()
    stand_in = bindir / "ruby"
    stand_in.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    stand_in.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bindir}{os.pathsep}{os.environ['PATH']}")
    with_ruby = tmp_path / "with-stand-in"
    with_ruby.mkdir()
    landed.test_interpreter_grammar_differential(bash_project, with_ruby)
    stand_in_count = _differential_rows(capsys)
    real_which = shutil.which

    def hidden(name, *args, **kwargs):
        if name == "ruby":
            return None
        return real_which(name, *args, **kwargs)

    monkeypatch.setattr(shutil, "which", hidden)
    without_ruby = tmp_path / "without-ruby"
    without_ruby.mkdir()
    landed.test_interpreter_grammar_differential(bash_project, without_ruby)
    hidden_count = _differential_rows(capsys)
    assert stand_in_count == hidden_count, \
        (f"the differential's row count depends on ruby: {stand_in_count} "
         f"with a stand-in on the PATH, {hidden_count} with it hidden")


def _differential_rows(capsys) -> int:
    """The row count the landed differential printed on its one call."""
    out = capsys.readouterr().out
    found = re.findall(r"differential rows: (\d+)", out)
    assert len(found) == 1, out
    return int(found[0])
