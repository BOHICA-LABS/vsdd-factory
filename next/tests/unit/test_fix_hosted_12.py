"""The round fix-hosted-12's own guard (ORCH-642): three landed tests of
the origin proof play a leg or a fact that needs tmux and do not skip
where the machine has none -- ``test_leg9_and_the_reload_fact_play_
under_the_instant_prompt`` and ``test_the_interactive_play_waits_for_
the_resumes_record`` (tests/unit/test_origin_proof_legs.py, they play
``C probe interactive`` / ``C facts reload``) and
``test_assert_only_judges_killed_and_reload_as_their_play_did``
(tests/unit/test_origin_proof_runner.py, ``C facts killed reload``).
On a machine without tmux the proof's command refuses the interactive
leg (tests/e2e/origin/runner.py: ``the interactive leg needs tmux``) and
the reload fact, played in one tmux session
(tests/e2e/origin/facts.py::_measure_reload), reads ``not measurable``:
two tests then read a report that was never written, one asserts an exit
0 that never came. Their siblings skip there by name; this file holds
the convention for the whole class.

It starts no session, no tmux server and no play of the proof: (a) and
(b) call landed test functions with tmux hidden from ``shutil.which``
and the proof's command barred, (c) reads the tree's test files by the
syntax tree, (d) reads small source texts of its own.

What the rule of (c) passes over, checked by hand against every
``.main(`` call of the proof's test files (2026-12-05, commit
7d45fc84, again for the unreadable shapes): the ``tested`` plays (they
compare artifacts, no leg, no fact), and a play whose one list is empty
or ``--list`` (the command plays nothing). A play whose shape the rule
cannot read -- a list built in a variable, a names argument that is not
a literal, a mode that is not a constant -- needs tmux, and the R1
remedy test (it feeds ``words[2:]`` from the refusal's own text and
stands in for ``_run_once`` itself: it starts no session) is passed
over only by the clause that spares a function which sets the runner's
own tmux reader (``_has_tmux``). Naming too much is safe; passing a
play over is not."""

from __future__ import annotations

import ast
import importlib
import shutil
import textwrap
from pathlib import Path

import pytest

NEXT = Path(__file__).resolve().parents[2]

#: The play of each mode that needs tmux: the leg ``interactive``
#: (runner.py::_wants_interactive) and the fact ``reload``
#: (facts.py::_measure_reload, one tmux session).
NEEDS = {"probe": "interactive", "facts": "reload"}

#: The three landed functions of ORCH-642, with the order of the
#: arguments they take.
THREE = (
    ("tests.unit.test_origin_proof_legs",
     "test_leg9_and_the_reload_fact_play_under_the_instant_prompt",
     ("tmp_path", "plain_dir", "monkeypatch")),
    ("tests.unit.test_origin_proof_legs",
     "test_the_interactive_play_waits_for_the_resumes_record",
     ("tmp_path", "plain_dir", "monkeypatch")),
    ("tests.unit.test_origin_proof_runner",
     "test_assert_only_judges_killed_and_reload_as_their_play_did",
     ("tmp_path", "plain_dir", "monkeypatch")),
)

#: A guarded sibling, for the proof that the instrument of (a) is real.
SIBLING = ("tests.unit.test_origin_proof_legs",
           "test_the_interactive_leg_plays_with_a_fresh_home_and_zsh",
           ("tmp_path", "monkeypatch", "plain_dir"))

WORD_LEG = "tmux absent: the interactive leg is played on the runner"
WORD_FACT = "tmux absent: the reload fact is played on the runner"


def proof_test_files() -> list[Path]:
    """The origin proof's test files, found from this file's own path."""
    found = [*NEXT.glob("tests/unit/test_origin_proof_*.py"),
             *NEXT.glob("tests/conformance/test_origin_proof_*.py"),
             *NEXT.glob("tests/cross/test_origin_proof__*.py")]
    return sorted(found)


def _called_without_tmux(module: str, name: str, order, tmp_path, monkeypatch):
    """Call a landed test function with tmux hidden from ``shutil.which``
    and the proof's command barred. A function that carries the guard
    raises pytest's Skipped before the command is reached and before
    anything is made; a function without it reaches the barred command
    and raises AssertionError."""
    from tests.e2e.origin import run as cli

    real_which = shutil.which
    monkeypatch.setattr(
        shutil, "which",
        lambda cmd, *a, **k: None if cmd == "tmux" else real_which(cmd, *a, **k))

    def reached(argv=None):
        raise AssertionError(f"the proof's command was reached with no tmux: {argv}")

    monkeypatch.setattr(cli, "main", reached)
    plain = tmp_path / "plain"
    plain.mkdir()
    given = {"tmp_path": tmp_path, "plain_dir": plain, "monkeypatch": monkeypatch}
    function = getattr(importlib.import_module(module), name)
    with pytest.raises(pytest.skip.Exception) as caught:
        function(*[given[word] for word in order])
    return str(caught.value), plain


def test_a_guarded_sibling_skips_with_the_word(tmp_path, monkeypatch):
    """(a) the instrument is real: a sibling that carries the guard
    skips with the word when tmux is hidden, before the command."""
    said, plain = _called_without_tmux(*SIBLING, tmp_path, monkeypatch)
    assert said.startswith("tmux absent:"), said
    assert not any(plain.iterdir())


@pytest.mark.parametrize("module, name, order", THREE, ids=[row[1] for row in THREE])
def test_the_three_skip_where_tmux_is_absent(module, name, order, tmp_path,
                                             monkeypatch):
    """(b) each of the three landed functions skips with the word before
    the proof's command is reached and before anything is made."""
    said, plain = _called_without_tmux(module, name, order, tmp_path, monkeypatch)
    assert said.startswith("tmux absent:"), said
    assert not any(plain.iterdir()), "something was made before the guard answered"


# ------- (c) and (d): the rule, read off the syntax tree -------


def _loop_values(function, variable: str):
    """The string constants a ``for <variable> in (<constants>)`` of the
    function gives the variable; None when no such loop is readable (a
    call, a parametrize, a subscript, any other expression): the caller
    then takes the play as needing tmux."""
    values: list[str] = []
    seen = False
    for node in ast.walk(function):
        if (isinstance(node, ast.For) and isinstance(node.target, ast.Name)
                and node.target.id == variable):
            seen = True
            if not isinstance(node.iter, (ast.Tuple, ast.List)):
                return None
            for one in node.iter.elts:
                if not (isinstance(one, ast.Constant)
                        and isinstance(one.value, str)):
                    return None
                values.append(one.value)
    return values if seen else None


def _names_need_tmux(function, mode, names) -> str:
    """Why the names of one play need tmux, or "" when they do not. A
    play whose mode the rule cannot read is unreadable as a whole: its
    mode or its list may hold any name, and it needs tmux."""
    if mode not in NEEDS:
        return "a play whose mode or list this rule cannot read"
    want = NEEDS[mode]
    if not names:
        return f"`{mode}` with no name plays every one, {want} among them"
    why = ""
    for one in names:
        if isinstance(one, ast.Constant):
            if one.value == want:
                why = f"`{mode} {want}`"
        elif isinstance(one, ast.Name):
            values = _loop_values(function, one.id)
            if values is None or want in values:
                why = f"`{mode} <{one.id}>` may be {want}"
        else:
            why = f"`{mode}` with a name this rule cannot read"
    return why


def _plays(function):
    """Every call of the proof's command in the function that plays
    something: (line, mode, the name words). One list that holds
    ``--list`` plays nothing, and so do an empty list and a constant
    mode outside NEEDS. A list of names that is not a literal is not
    readable and plays every name, and so does any other argument the
    two readable literal shapes do not fit: a first argument that is
    not a list literal (a name, a sum, a starred call), a list whose
    first element is not a string constant. With a readable mode the
    unreadable names go out as one node, so that a plain variable is
    still read through by the loop reader; without one the play goes
    out with an unreadable mode and needs tmux by that word."""
    for call in ast.walk(function):
        if not (isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute)
                and call.func.attr == "main"):
            continue
        args = call.args
        argv = next((keyword.value for keyword in call.keywords
                     if keyword.arg == "argv"), None)
        if not args and argv is None:
            continue
        first = rest = None
        if len(args) == 1 and isinstance(args[0], ast.List) and args[0].elts:
            first, rest = args[0].elts[0], args[0].elts[1:]
        elif not args and isinstance(argv, ast.List) and argv.elts:
            first, rest = argv.elts[0], argv.elts[1:]
        elif len(args) >= 2 and isinstance(args[1], ast.List):
            first, rest = args[0], args[1].elts
        mode_value = None       # None: the mode or the list is unreadable
        names_node = None       # a names argument that is not a list literal
        if first is None:
            if (len(args) == 1 and isinstance(args[0], ast.List)
                    and not args[0].elts):
                continue
            if not args and isinstance(argv, ast.List) and not argv.elts:
                continue
            if (len(args) >= 2 and isinstance(args[0], ast.Constant)
                    and args[0].value not in NEEDS):
                continue
            if (len(args) >= 2 and isinstance(args[0], ast.Constant)
                    and args[0].value in NEEDS):
                names_node, mode_value = args[1], args[0].value
        elif not (isinstance(first, ast.Constant) and first.value in NEEDS):
            if isinstance(first, ast.Constant):
                continue
        else:
            if any(isinstance(one, ast.Constant) and one.value == "--list"
                   for one in rest):
                continue
            names = []
            for one in rest:
                if (isinstance(one, ast.Constant) and isinstance(one.value, str)
                        and one.value.startswith("--")):
                    break
                names.append(one)
            yield call.lineno, first.value, names
            continue
        if names_node is not None:
            yield call.lineno, mode_value, [names_node]
        else:
            yield call.lineno, None, []


def _guard_line(function):
    """The line of the first ``if`` that asks ``<x>.which("tmux")`` and
    skips; None when there is none."""
    lines = []
    for node in ast.walk(function):
        if not isinstance(node, ast.If):
            continue
        asks = any(isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute)
                   and c.func.attr == "which" and c.args
                   and isinstance(c.args[0], ast.Constant)
                   and c.args[0].value == "tmux" for c in ast.walk(node.test))
        skips = any(isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute)
                    and c.func.attr == "skip"
                    for body in node.body for c in ast.walk(body))
        if asks and skips:
            lines.append(node.lineno)
    return min(lines) if lines else None


def _fakes_the_reader(function) -> bool:
    """True when the function sets the runner's own tmux reader (an
    attribute ``_has_tmux`` stored, or the string handed to a setattr):
    it plays the refusal itself, with or without tmux."""
    for node in ast.walk(function):
        if (isinstance(node, ast.Attribute) and node.attr == "_has_tmux"
                and isinstance(node.ctx, ast.Store)):
            return True
        if isinstance(node, ast.Constant) and node.value == "_has_tmux":
            return True
    return False


def unguarded(source: str) -> list[tuple[str, int, str]]:
    """(function, line, why) for every play that needs tmux and has no
    guard on a line before it."""
    out = []
    for function in ast.walk(ast.parse(source)):
        if not (isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef))
                and function.name.startswith("test_")):
            continue
        if _fakes_the_reader(function):
            continue
        guard = _guard_line(function)
        for line, mode, names in _plays(function):
            why = _names_need_tmux(function, mode, names)
            if why and (guard is None or guard > line):
                out.append((function.name, line, why))
    return out


def test_every_play_that_needs_tmux_is_guarded():
    """(c) the class: every test of the origin proof's test files that
    hands the proof's command a play which needs tmux carries the guard
    before the play, or sets the runner's own tmux reader."""
    files = proof_test_files()
    assert len(files) >= 4, files
    lacking = []
    for path in files:
        for name, line, why in unguarded(path.read_text(encoding="utf-8")):
            lacking.append(f"{path.relative_to(NEXT)}:{line} {name}: {why}")
    assert not lacking, "\n".join(lacking)


CASES = (
    ("a named play, no guard", """
        def test_x():
            cli.main(["probe", "interactive", "--dir", d])
     """, 1),
    ("the fact, no guard", """
        def test_x():
            cli.main(["facts", "killed", "reload", "--dir", d])
     """, 1),
    ("a bare play", """
        def test_x():
            cli.main(["probe", "--dir", d])
     """, 1),
    ("--list plays nothing", """
        def test_x():
            cli.main(["probe", "--list"])
     """, 0),
    ("another leg", """
        def test_x():
            cli.main(["probe", "shipped", "--dir", d])
     """, 0),
    ("a loop over constants without it", """
        def test_x():
            for name in ("shipped", "own"):
                cli.main(["probe", name, "--dir", d])
     """, 0),
    ("a loop over constants with it", """
        def test_x():
            for name in ("background", "interactive"):
                cli.main(["probe", name, "--dir", d])
     """, 1),
    ("a loop this rule cannot read", """
        def test_x():
            for name in facts_mod.fact_ids():
                cli.main(["facts", name, "--dir", d])
     """, 1),
    ("the runner's own form", """
        def test_x():
            runner.main("facts", ["reload"], Args(dir=d))
     """, 1),
    ("a list built in a variable first", """
        def test_x():
            argv = ["probe", "interactive", "--dir", d]
            cli.main(argv)
     """, 1),
    ("the runner's names in a variable", """
        def test_x():
            names = ["reload"]
            runner.main("facts", names, Args(dir=d))
     """, 1),
    ("the mode in a variable", """
        def test_x():
            for mode in ("probe",):
                cli.main([mode, "interactive", "--dir", d])
     """, 1),
    ("a list concatenated", """
        def test_x():
            cli.main(["facts", "reload"] + ["--dir", d])
     """, 1),
    ("the argv as a keyword", """
        def test_x():
            cli.main(argv=["probe", "interactive", "--dir", d])
     """, 1),
    ("the guard first", """
        def test_x():
            if shutil.which("tmux") is None:
                pytest.skip("tmux absent: the interactive leg is played on the runner")
            cli.main(["probe", "interactive", "--dir", d])
     """, 0),
    ("the guard in the loop", """
        def test_x():
            for name in ("background", "interactive"):
                if name == "interactive" and shutil.which("tmux") is None:
                    pytest.skip("tmux absent: the interactive leg is played on the runner")
                cli.main(["probe", name, "--dir", d])
     """, 0),
    ("the guard after the play", """
        def test_x():
            cli.main(["probe", "interactive", "--dir", d])
            if shutil.which("tmux") is None:
                pytest.skip("too late")
     """, 1),
    ("an if that asks and does not skip", """
        def test_x():
            if shutil.which("tmux") is None:
                pass
            cli.main(["probe", "interactive", "--dir", d])
     """, 1),
    ("the reader set: the refusal is the play", """
        def test_x():
            runner._has_tmux = lambda: False
            runner.main("probe", ["interactive"], Args(dir=d))
     """, 0),
    ("no test function", """
        def helper():
            cli.main(["probe", "interactive", "--dir", d])
     """, 0),
)


@pytest.mark.parametrize(
    "text, count", [(row[1], row[2]) for row in CASES], ids=[row[0] for row in CASES])
def test_the_rule_reads_each_form(text, count):
    """(d) the rule's clauses, one case each, on a text of this file's own."""
    assert len(unguarded(textwrap.dedent(text))) == count, textwrap.dedent(text)
