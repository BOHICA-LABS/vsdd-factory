"""The Python 3.11 floor holds the whole tree's syntax (ORCH-558).

One module of the product carried an f-string whose replacement field broke
across two lines inside a single-quoted literal — legal from Python 3.12
(PEP 701), ``SyntaxError`` under Python 3.11, the floor
``next/pyproject.toml`` names and one of the two Pythons the hosted legs
run. Nothing of the tiers showed it: the worktree's newer interpreter
compiles the line whole, and a lint whose target version is ``py311`` does
not read an f-string's field (ruff 0.13.3 answered ``All checks passed!`` on
the file). The three holds here are the guard the finding asks for:

``test_every_python_file_compiles_where_this_test_runs``
            every ``.py`` file under ``plugins/``, ``tools/`` and ``tests/``
            of the tree this file stands in compiles with the interpreter
            the test runs under, ``dont_inherit`` so no ``__future__`` of a
            caller leaks in. A hosted 3.11 leg names a syntax error in one
            test, with the file and the line, where a survey otherwise
            answers an internal error per call.

``test_every_python_file_parses_at_the_floors_grammar``
            the same files parse with ``ast.parse`` at the floor's
            ``feature_version``, so a construct the floor refuses is named
            by whoever runs the suite, whatever the interpreter's age.

``test_no_fstring_field_needs_python_312``
            the reader of f-string fields. ``ast.parse``'s
            ``feature_version`` never reaches an f-string's field (the
            tokenizer makes f-strings before the argument is consulted), so
            the fields are read from the tokens themselves: between a
            ``FSTRING_START`` and its ``FSTRING_END`` — Python 3.12 and
            newer give those tokens — an OP ``{`` at depth 0 opens a field,
            brackets inside it are counted, and the OP that brings the depth
            back to 0 closes it. Named, each a construct PEP 701 admits and
            Python 3.11 refuses: a line break in a field of a string that is
            not triple-quoted; the string's own quote inside a field (the
            one quote character of a single-quoted string, the three of a
            triple-quoted one); a backslash in the field's expression, which
            ends at the first ``:`` or ``!`` at the field's own depth (a
            backslash in the format specification is Python 3.11's to
            accept); a comment in a field. The reader reads the tokens, not
            the text: a quote, a backslash or a hash in the literal part of
            a string, in a comment outside it or in a specification is
            another token and is never mistaken for a field's.

Under an interpreter whose tokenizer has no ``FSTRING_START`` — Python 3.11
itself — the construct cannot be tokenized at all: there the compile is the
exact reader, and ``test_no_fstring_field_needs_python_312`` asserts that
verdict instead of skipping itself. No test here is marked skip under any
Python.

The reader's own cases are ``SAMPLES`` below, the 33 of the round's
differential taken over with their labels — 23 shapes Python 3.11 accepts,
10 that need Python 3.12 — each held against the running interpreter's own
compiler wherever the suite runs: under Python 3.12 and newer the reader
must name a field exactly where the table says so; under Python 3.11 the
compiler must refuse exactly the samples the table calls 3.12's.

Measured on the base 50855ab5 (2026-12-05, the fork that cut the round):
the parse measure read 1,254 Python files over the guard's three branches
with ``rewrite/tools`` added, and the guard's own walk reads 1,234 of them;
the reader named one field on the whole tree,
``row_ingest_packet.py:217-218``, "a line break", and nothing once the two
lines were taken out of the f-string. The tokenizers' line split is read
with ``StringIO.readlines``:
``str.splitlines`` also breaks at U+2028 and U+2029, which the tokenizer
does not, and ``plugins/vsdd-factory/py/vsdd/state/registers.py`` holds both
(the trial named 23 false lines of that file before it read the lines so).
No count is asserted: the walk names what fails and is silent about the
rest, so a later unit's files join it without a row.
"""

import ast
import io
import re
import sys
import tokenize
from pathlib import Path

#: The staging tree's root — the folder that holds plugins/, tools/ and
#: tests/ — as the staging lint asks (ORCH-452): no path of this module is
#: built from the file's own place that climbs above the root, and no path
#: joins a part named ``next``.
NEXT = Path(__file__).resolve().parents[2]

#: The floor ``next/pyproject.toml`` names, and the grammar
#: ``test_every_python_file_parses_at_the_floors_grammar`` asks for. When the
#: floor moves, this constant and that line move together (their test holds
#: them to each other).
FLOOR = (3, 11)

#: The branches of the tree the guard reads. A test file of this class
#: reddens a hosted 3.11 leg at collection just as a product file does, so
#: ``tests/`` is walked beside the product and the tools.
BRANCHES = ("plugins", "tools", "tests")

#: Whether this interpreter's tokenizer makes f-string tokens (Python 3.12
#: and newer, PEP 701). Where it does not, the compile is the reader.
HAS_FSTRING_TOKENS = hasattr(tokenize, "FSTRING_START")


def python_files():
    """Every ``.py`` file of the guard's walk, sorted; ``.venv`` and
    ``node_modules`` folders are passed over."""
    for branch in BRANCHES:
        for path in sorted((NEXT / branch).rglob("*.py")):
            if ".venv" in path.parts or "node_modules" in path.parts:
                continue
            yield path


def fields_needing_312(source):
    """The replacement fields of ``source``'s f-strings that Python 3.11
    refuses and Python 3.12 accepts (PEP 701): a list of ``(first line, last
    line, why)``, the why joined from the marks the field carries."""
    if not HAS_FSTRING_TOKENS:
        raise RuntimeError("the tokenizer of Python 3.12 or newer makes the f-string tokens")
    lines = io.StringIO(source).readlines()

    def text(start, end):
        (line1, col1), (line2, col2) = start, end
        if line1 == line2:
            return lines[line1 - 1][col1:col2]
        return lines[line1 - 1][col1:] + "".join(lines[line1:line2 - 1]) + lines[line2 - 1][:col2]

    found, open_strings = [], []
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type == tokenize.FSTRING_START:
            quote = token.string[-3:] if token.string[-3:] in ('"""', "'''") else token.string[-1]
            open_strings.append({"quote": quote, "depth": 0, "start": None,
                                 "expr_end": None, "why": set()})
            continue
        if token.type == tokenize.FSTRING_END:
            open_strings.pop()
            continue
        if not open_strings:
            continue
        top = open_strings[-1]
        if token.type == tokenize.OP and token.string in "([{":
            if top["depth"] == 0 and token.string == "{":
                top["start"], top["expr_end"], top["why"] = token.start, None, set()
            top["depth"] += 1
            continue
        if top["depth"] == 0:
            continue                                # the literal part of the string
        if token.type == tokenize.COMMENT:
            top["why"].add("a comment")
        if (token.type == tokenize.OP and top["depth"] == 1 and top["expr_end"] is None
                and token.string in (":", "!")):
            top["expr_end"] = token.start           # the conversion or the format specification begins
        if token.type == tokenize.OP and token.string in ")]}":
            top["depth"] -= 1
            if top["depth"] == 0:
                body = text(top["start"], token.end)
                expression = text(top["start"], top["expr_end"] or token.start)
                why = set(top["why"])
                if len(top["quote"]) == 1 and "\n" in body:
                    why.add("a line break")
                if top["quote"] in body:
                    why.add("the string's own quote")
                if "\\" in expression:
                    why.add("a backslash")
                if why:
                    found.append((top["start"][0], token.end[0], ", ".join(sorted(why))))
    return found


#: The reader's cases, the 33 of the round's differential taken over with
#: their labels: ``(label, source, needs python 3.12, the whys the reader
#: names)``. The verdicts were measured against Python 3.11.17's own
#: compiler on the base 50855ab5 (2026-12-05): the reader names a field
#: exactly where 3.11 refuses the source and a newer Python compiles it,
#: 33 of 33.
SAMPLES = (
    ("plain field", 'x = 1\ny = f"a {x} b"\n', False, ()),
    ("other quote inside", "d = {'k': 1}\ny = f\"{d['k']}\"\n", False, ()),
    ("nested f-string of the other quote", "k, v = 1, 2\ny = f\"- {str(f'{k} = {v}')}\"\n", False, ()),
    ("triple-quoted, a single quote of its kind inside", 'd = {"k": 1}\ny = f"""{d["k"]}"""\n', False, ()),
    ("triple-quoted, field over two lines", 'x = 1\ny = f"""{\n    x\n}"""\n', False, ()),
    ("triple-quoted, literal part over lines", 'x = 1\ny = f"""a\n{x}\nb"""\n', False, ()),
    ("format specification", 'x = 1.5\ny = f"{x:>10.2f}"\n', False, ()),
    ("nested field in the specification", 'x, w = 1.5, 10\ny = f"{x:>{w}.2f}"\n', False, ()),
    ("conversion", 'x = 1\ny = f"{x!r:>5}"\n', False, ()),
    ("debug form", 'x = 1\ny = f"{x=}"\n', False, ()),
    ("dict literal in the field", 'y = f"{ {1: 2}[1] }"\n', False, ()),
    ("lambda in parentheses", 'y = f"{(lambda a: a)(1)}"\n', False, ()),
    ("escaped braces", 'x = 1\ny = f"{{literal}} {x}"\n', False, ()),
    ("raw f-string, backslash in the literal part", 'x = 1\ny = rf"\\d+ {x}"\n', False, ()),
    ("backslash in the literal part", 'x = 1\ny = f"a\\n{x}\\tb"\n', False, ()),
    ("backslash in the format specification", 'x = 1\ny = f"{x:\\n}"\n', False, ()),
    ("line continuation between strings", 'x = 1\ny = f"a {x}" \\\n    f"b {x}"\n', False, ()),
    ("implicit joining over lines", 'x = 1\ny = (f"a {x}"\n     f"b {x}")\n', False, ()),
    ("a hash in the literal part", 'x = 1\ny = f"# {x} #"\n', False, ()),
    ("a quote of its kind escaped in the literal part", 'x = 1\ny = f"say \\"{x}\\""\n', False, ()),
    ("walrus in parentheses", 'y = f"{(z := 3)}"\n', False, ()),
    ("not-equal operator", 'x = 1\ny = f"{x != 2}"\n', False, ()),
    ("slice with a colon in brackets", 'x = [1, 2, 3]\ny = f"{x[1:2]}"\n', False, ()),
    ("LINE BREAK in a field of a single-quoted string (the finding)",
     "def g(a, b, c): return a\ny = [f\"- {g('recovered toolchain', 1,\n        2)}\"]\n",
     True, ("a line break",)),
    ("line break after the opening brace", 'x = 1\ny = f"{\n    x}"\n', True, ("a line break",)),
    ("THE STRING'S OWN QUOTE in a field", 'd = {"k": 1}\ny = f"{d["k"]}"\n',
     True, ("the string's own quote",)),
    ("nested f-string of the same quote", 'x = 1\ny = f"{f"{x}"}"\n', True, ("the string's own quote",)),
    ("the triple quote's own kind inside a triple-quoted field",
     'x = 1\ny = f"""{"""a""" + str(x)}"""\n', True, ("the string's own quote",)),
    ("BACKSLASH in the expression", 'x = ["a", "b"]\ny = f"{"\\n".join(x)}"\n',
     True, ("a backslash, the string's own quote",)),
    ("backslash in the expression, other quote", "x = ['a', 'b']\ny = f\"{'\\n'.join(x)}\"\n",
     True, ("a backslash",)),
    ("COMMENT in a triple-quoted field", 'x = 1\ny = f"""{\n    x  # the value\n}"""\n',
     True, ("a comment",)),
    ("same quote inside a nested field of the specification", 'x, d = 1, {"w": 5}\ny = f"{x:>{d["w"]}}"\n',
     True, ("the string's own quote",)),
    ("single-quoted string, own quote", "d = {'k': 1}\ny = f'{d['k']}'\n",
     True, ("the string's own quote",)),
)


def _compile_failures():
    """The walk's files that do not compile with the interpreter this test
    runs under, each named ``<path from next/>:<line>: <the message>
    (Python <the running version>)``: the one reader the whole suite shares,
    whatever the interpreter's age."""
    broken = []
    for path in python_files():
        try:
            compile(path.read_text(encoding="utf-8"), str(path), "exec", dont_inherit=True)
        except (SyntaxError, ValueError) as error:
            line = getattr(error, "lineno", None)
            message = error.msg if isinstance(error, SyntaxError) else str(error)
            broken.append(f"{path.relative_to(NEXT)}:{line}: {message} (Python {sys.version.split()[0]})")
    return broken


def test_every_python_file_compiles_where_this_test_runs():
    """Every file of the walk compiles with the interpreter this test runs
    under: on a hosted 3.11 leg one test holds the file and the line."""
    broken = _compile_failures()
    assert not broken, ("files that do not compile with the Python this test runs under "
                        f"({sys.version.split()[0]}):\n" + "\n".join(broken))


def test_every_python_file_parses_at_the_floors_grammar():
    """Every file of the walk parses at the floor's ``feature_version``: a
    construct the floor refuses is named whatever the interpreter's age."""
    broken = []
    for path in python_files():
        try:
            ast.parse(path.read_text(encoding="utf-8"), feature_version=FLOOR)
        except SyntaxError as error:
            broken.append(f"{path.relative_to(NEXT)}:{error.lineno}: {error.msg}")
    assert not broken, (f"files that do not parse at the floor's grammar "
                        f"(feature_version={FLOOR}):\n" + "\n".join(broken))


def test_the_floors_grammar_is_the_one_pyproject_names():
    """The guard's floor and the floor ``next/pyproject.toml`` name are the
    same: when the floor moves, the constant and the line move together."""
    text = (NEXT / "pyproject.toml").read_text(encoding="utf-8")
    line = re.search(r'(?m)^requires-python = "(.*)"$', text)
    assert line is not None, "next/pyproject.toml carries no requires-python line"
    assert line.group(1) == ">=3.11", (
        f"the floor moved: next/pyproject.toml now reads {line.group(1)!r}; FLOOR and this line move together")
    assert FLOOR == (3, 11), "FLOOR drifted off the floor next/pyproject.toml names"


def test_no_fstring_field_needs_python_312():
    """No field of any f-string of the walk holds what Python 3.11 refuses:
    a line break, the string's own quote, a backslash in the expression, a
    comment. Under Python 3.11 the tokenizer makes no f-string tokens and
    the construct cannot be tokenized at all — there the compile of
    ``test_every_python_file_compiles_where_this_test_runs`` is the exact
    reader, and its verdict is asserted here, no skip."""
    if not HAS_FSTRING_TOKENS:
        broken = _compile_failures()
        assert not broken, ("this tokenizer makes no f-string tokens, so the compile is the "
                            "reader here, and its verdict names what a field test would:\n"
                            + "\n".join(broken))
        return
    named = []
    for path in python_files():
        for first, last, why in fields_needing_312(path.read_text(encoding="utf-8")):
            span = f"{first}" if first == last else f"{first}-{last}"
            named.append(f"{path.relative_to(NEXT)}:{span}: {why}")
    assert not named, ("fields of an f-string that Python 3.11 refuses and Python 3.12 accepts "
                       "(PEP 701):\n" + "\n".join(named))


def test_the_readers_samples_against_the_compilers():
    """The table holds at every run: under Python 3.12 and newer the reader
    names a field exactly where the table says, and every sample compiles
    with the running interpreter; under Python 3.11 the compiler refuses
    exactly the samples the table calls 3.12's."""
    if HAS_FSTRING_TOKENS:
        for label, source, needs_312, whys in SAMPLES:
            try:
                compile(source, "<sample>", "exec", dont_inherit=True)
            except SyntaxError as error:
                raise AssertionError(f"{label}: the interpreter this test runs under "
                                     f"({sys.version.split()[0]}) refuses a sample of the table: "
                                     f"{error.lineno}: {error.msg}") from error
            named = fields_needing_312(source)
            assert bool(named) == needs_312 and [w for *_, w in named] == list(whys), (
                f"{label}: the reader answers {named!r}, the table "
                f"({'needing 3.12' if needs_312 else 'accepted by 3.11'}, {list(whys)})")
    else:
        for label, source, needs_312, _whys in SAMPLES:
            try:
                compile(source, "<sample>", "exec", dont_inherit=True)
            except SyntaxError:
                accepted = False
            else:
                accepted = True
            spelling = "accepts" if accepted else "refuses"
            kind = "3.12's" if needs_312 else "3.11's"
            assert accepted == (not needs_312), (
                f"{label}: Python {sys.version.split()[0]} {spelling} a sample the table calls {kind}")
