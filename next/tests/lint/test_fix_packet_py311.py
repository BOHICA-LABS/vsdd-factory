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
            the fields are read from the tokens themselves. The reader's
            one home is ``tools/check.py``
            (``fstring_fields_needing_floor``), which the registered check
            L-PY runs beside its parse and this file loads by path — no
            second copy (ORCH-583): between a ``FSTRING_START`` and its
            ``FSTRING_END`` — Python 3.12 and newer give those tokens — an
            OP ``{`` at depth 0 opens a field, brackets inside it are
            counted, and the OP that brings the depth back to 0 closes it;
            a ``{`` met inside a format specification opens a nested field
            with an expression span of its own
            (fix-packet-py311-C1-1), and a specification nested past
            Python 3.11's two levels is named. Named, each a construct PEP
            701 admits and Python 3.11 refuses: a line break in a field of
            a string that is not triple-quoted; the string's own quote
            inside a field (the one quote character of a single-quoted
            string, the three of a triple-quoted one); a backslash in the
            field's expression — the outer field's or a nested field's own
            (a backslash in the format specification of two levels is
            Python 3.11's to accept); a comment in a field.

Under an interpreter whose tokenizer has no ``FSTRING_START`` — Python 3.11
itself — the construct cannot be tokenized at all: there the compile is the
exact reader, and ``test_no_fstring_field_needs_python_312`` asserts that
verdict instead of skipping itself. No test here is marked skip under any
Python.

The reader's own cases are ``SAMPLES`` below — shapes Python 3.11 accepts
beside shapes that need Python 3.12, the comment above the table naming its
groups — each held against the running
interpreter's own compiler wherever the suite runs: under Python 3.12 and
newer the reader must name a field exactly where the table says so; under
Python 3.11 the compiler must refuse exactly the samples the table calls
3.12's.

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

Each walked file is read once, into a module-level cache the three walks
share, and the parse at the floor and the compile are one pass:
``ast.parse`` at ``FLOOR`` first, the parsed tree compiled with
``dont_inherit=True`` — ``compile`` of the source only where the floor
parse refuses — and the tree dropped after its compile, the cache keeping
only the source and the two verdicts (fix-packet-py311-C1-3). Measured
back to back on the same interpreter of the worktree (CPython 3.14.10,
2026-12-05): the first round's cache, which kept all parsed trees in a
module-level global, read ``7 passed`` in 17.27 s and 19.43 s at a max
RSS of 819 MiB, where the base 309198c1 read ``5 passed`` in 10.09 s and
9.19 s and this cache — each tree dropped after its compile — reads the
same seven tests in 10.85 s and 10.96 s at a max RSS of 95 MiB (the walk
itself: 6.67 s of the first pass); under Python 3.11 the third test reads
the cached compile verdict instead of compiling every file again.
No timing is asserted: the counts were, they are not held.
"""

from __future__ import annotations

import ast
import importlib.util
import re
import sys
from pathlib import Path

import pytest

#: The staging tree's root — the folder that holds plugins/, tools/ and
#: tests/ — as the staging lint asks (ORCH-452): no path of this module is
#: built from the file's own place that climbs above the root, and no path
#: joins a part named ``next``.
NEXT = Path(__file__).resolve().parents[2]

#: tools/check.py loaded by path: the reader's one home, shared with the
#: registered check L-PY (ORCH-583, as tests/lint/test_check.py loads it).
_spec = importlib.util.spec_from_file_location(
    "vsdd_check_fix_packet_py311", NEXT / "tools" / "check.py"
)
_check = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(_check)

#: The one reader of the f-string fields, and the one asking of whether this
#: interpreter's tokenizer makes the f-string tokens at all.
fields_needing_312 = _check.fstring_fields_needing_floor
HAS_FSTRING_TOKENS = _check.HAS_FSTRING_TOKENS

#: The floor ``next/pyproject.toml`` names, and the grammar
#: ``test_every_python_file_parses_at_the_floors_grammar`` asks for. When the
#: floor moves, this constant and that line move together (their test holds
#: them to each other).
FLOOR = (3, 11)

#: The branches of the tree the guard reads. A test file of this class
#: reddens a hosted 3.11 leg at collection just as a product file does, so
#: ``tests/`` is walked beside the product and the tools.
BRANCHES = ("plugins", "tools", "tests")

#: The files the walk must carry by name, that a renamed or moved branch or
#: root cannot silence the guard: the product file the finding named, and
#: this file itself (fix-packet-py311-C1-2).
_WALK_MUST_HOLD = (
    "plugins/vsdd-factory/py/vsdd/state/surveys/row_ingest_packet.py",
    "tests/lint/test_fix_packet_py311.py",
)


def python_files():
    """Every ``.py`` file of the guard's walk, sorted; ``.venv`` and
    ``node_modules`` folders are passed over. The walk is held by name: it
    must carry every branch of ``BRANCHES`` under ``NEXT`` — a missing
    folder is a red, never an empty walk — and the files
    :data:`_WALK_MUST_HOLD` names (fix-packet-py311-C1-2)."""
    files = []
    for branch in BRANCHES:
        base = NEXT / branch
        assert base.is_dir(), (
            f"the walked branch stands not under {NEXT}: {base}; the guard "
            "would read nothing and answer green"
        )
        for path in sorted(base.rglob("*.py")):
            if ".venv" in path.parts or "node_modules" in path.parts:
                continue
            files.append(path)
    carried = {path.relative_to(NEXT).as_posix() for path in files}
    for held in _WALK_MUST_HOLD:
        assert held in carried, f"the walk misses {held}"
    return files


#: The module-level cache the three walks share: each walked file read once
#: (fix-packet-py311-C1-3).
_CACHE = None


def _walk_cache():
    """Every walked file read once, parsed once at the floor and compiled
    once: the cache keeps the source and the two verdicts — the floor
    parse's ``SyntaxError`` and the compile's ``(<line>, <message>)`` — and
    drops the parsed tree, so the walk's trees do not stay in memory for
    the rest of the process (fix-packet-py311-C1-3: with the trees kept,
    the whole file answered in about 17 s at a max RSS of 819 MiB, where
    dropping each tree after its compile reads in single digits of
    seconds at under a tenth of that memory — the measured figures in the
    module docstring)."""
    global _CACHE
    if _CACHE is None:
        cache = {}
        for path in python_files():
            source = path.read_text(encoding="utf-8")
            tree = None
            floor_error = None
            try:
                tree = ast.parse(source, feature_version=FLOOR)
            except SyntaxError as error:
                floor_error = error
            compile_error = None
            try:
                if tree is not None:
                    compile(tree, str(path), "exec", dont_inherit=True)
                else:
                    compile(source, str(path), "exec", dont_inherit=True)
            except (SyntaxError, ValueError) as error:
                line = getattr(error, "lineno", None)
                message = error.msg if isinstance(error, SyntaxError) else str(error)
                compile_error = (line, message)
            cache[path] = {"source": source, "floor_error": floor_error,
                           "compile_error": compile_error}
            del tree
        _CACHE = cache
    return _CACHE


def _compile_failures():
    """The walk's files that do not compile with the interpreter this test
    runs under, each named ``<path from next/>:<line>: <the message>
    (Python <the running version>)``: the one reader the whole suite shares,
    whatever the interpreter's age. The verdict is the cached one — the
    compile ran once in the cache pass, and this reads it
    (fix-packet-py311-C1-3)."""
    broken = []
    for path, entry in _walk_cache().items():
        if entry["compile_error"] is not None:
            line, message = entry["compile_error"]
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
    for path, entry in _walk_cache().items():
        error = entry["floor_error"]
        if error is not None:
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
    comment, a field nested in a specification that carries either, or a
    specification nested past the floor's two levels. Under Python 3.11 the
    tokenizer makes no f-string tokens and the construct cannot be
    tokenized at all — there the compile of
    ``test_every_python_file_compiles_where_this_test_runs`` is the exact
    reader, and its verdict is asserted here, no skip."""
    if not HAS_FSTRING_TOKENS:
        broken = _compile_failures()
        assert not broken, ("this tokenizer makes no f-string tokens, so the compile is the "
                            "reader here, and its verdict names what a field test would:\n"
                            + "\n".join(broken))
        return
    named = []
    for path, entry in _walk_cache().items():
        for first, last, why in fields_needing_312(entry["source"]):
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


def test_the_floor_check_refuses_an_unsound_scratch_package(tmp_path):
    """ORCH-583: with its package root pointed at a scratch tree, the check
    refuses the shipped module that holds the base's two lines of the
    recovered-toolchain row, naming the file and the line. Under a
    tokenizer without f-string tokens (Python 3.11 itself) the parse
    refuses the file at its line and the check answers from there; under
    this tree's Python the reader names the field — both name
    ``pkg/mod.py:3``."""
    base = tmp_path / "plugins" / "vsdd-factory"
    (base / "py" / "pkg").mkdir(parents=True)
    (base / "py" / "pkg" / "__init__.py").write_text("", encoding="utf-8")
    (base / "py" / "pkg" / "mod.py").write_text(
        "def line(project):\n"
        "    return [\n"
        "        f\"- {refused_at_application('recovered toolchain', project,\n"
        "                                    answer['error'])}\"\n"
        "    ]\n",
        encoding="utf-8",
    )
    with pytest.raises(_check.CheckError) as raised:
        _check.shipped_package_compiles_on_the_floor(base, FLOOR)
    message = str(raised.value)
    # The field reader names the lines at the path (`mod.py:3-4`); the
    # 3.11 parse refusal, which runs where the tokens are missing, names
    # the line in its sentence (`(line 3)`). Either way the file and the
    # line are named.
    assert (re.search(r"pkg[/\\]mod\.py:3\b", message)
            or re.search(r"line 3\)", message)) and "mod.py" in message, message


def test_the_floor_check_refuses_a_shape_the_second_mark_lost(tmp_path):
    """co-final-product-8-C2-1: the registered check's body refuses a
    scratch package whose one module holds one of the entry's four shapes —
    the outer string's own quote tripled inside the field — naming the file
    and the line, where the sealed commit's reader (the own-quote reading
    cut back to the innermost open f-string) passed the module. Red first
    on the sealed commit, and the table's row
    fix-packet-py311-3 cut back to the innermost makes it red again."""
    base = tmp_path / "plugins" / "vsdd-factory"
    (base / "py" / "pkg").mkdir(parents=True)
    (base / "py" / "pkg" / "__init__.py").write_text("", encoding="utf-8")
    (base / "py" / "pkg" / "mod.py").write_text(
        "def line(item):\n"
        "    return f\"{\"\"\"item\"\"\"}\"\n",
        encoding="utf-8",
    )
    with pytest.raises(_check.CheckError) as raised:
        _check.shipped_package_compiles_on_the_floor(base, FLOOR)
    message = str(raised.value)
    assert "pkg" in message and "mod.py" in message, message
    # Under this tree's Python the reader names the field (the string's own
    # quote); under Python 3.11 the parse refuses the file outright before
    # any reader is asked. Either way the check refuses the package and
    # names the file and the line.
    assert ("the string's own quote" in message
            or "unterminated triple-quoted string literal" in message), message


def test_the_floor_check_passes_on_the_tree_as_it_stands():
    """ORCH-583: the registered check, on this tree as it stands, holds."""
    _check.python_compiles_on_the_floor()


#: The reader's cases — ``(label, source, needs python 3.12, the whys the
#: reader names)`` — in five groups: the differential of the round that
#: found the packet taken over with their labels (plain fields, the other
#: quote inside, a nested f-string, the triple-quoted forms, the format
#: specification and its nested field, the conversion and the debug form,
#: the dict, the lambda, the escaped braces, the raw and backslash forms,
#: the hash, the walrus, the operators and the slice, and the line-break
#: findings); the three of fix-packet-py311-C1-1, the fields nested in a
#: specification; the sample of fix-packet-py311-C1-3, the string's own
#: quote escaped in the specification, which Python 3.11 compiles and the
#: reader never names; the ten of co-final-product-8-C2-1, the string's
#: own quote asked of every open level of f-string and not the innermost
#: alone — the four of the entry (the own quote tripled in the field, alone
#: or inside a nested f-string), the own quote bare in another-quoted
#: string's text, the own quote in a nested f-string's field and in its
#: literal part, the three-deep forms and the triple outer whose nested
#: field holds the triple, and, accepted by 3.11, the triple-quoted field
#: holding a one-character string of its own kind; and the eight of
#: co-final-product-8-r2, the own quote finished over two tokens — a
#: string, or a nested f-string's closing, that ends in the quote
#: character and is followed at once by an empty string of it, which no
#: one token holds — in a triple-quoted field, a triple-single-quoted one,
#: after a nested f-string's closing, in a nested plain f-string, in a
#: summed string and three deep, with, accepted by 3.11, the two
#: neighbours where an empty string is paired with another or with a
#: one-character string. The verdicts were measured against Python
#: 3.11.17's own compiler on the base 50855ab5 (2026-12-05), every sample
#: of the C2-1 group against real Python 3.11.17 and 3.12.15 on the sealed
#: 6eb24948 (2026-12-05), and the eight of the r2 group against real
#: Python 3.11.17 and 3.12.15 (2026-12-05): the reader names a field
#: exactly where 3.11 refuses the source and a newer Python compiles it.
#: 47 samples on the mark 5c274bff (2026-12-05); the eight of the r2
#: group stand on top of them.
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
    ("BACKSLASH in a field nested in the specification (C1-1)", 'y = f"{1:{\'\\n\'}}"\n',
     True, ("a backslash",)),
    ("backslash in a nested field's own f-string (C1-1)", 'x = 1\ny = f"{x:{f\'\\t\'}}"\n',
     True, ("a backslash",)),
    ("specifications nested three deep (C1-1)", 'y = f"{1:{2:{3}}}"\n',
     True, ("nested too deeply",)),
    ("the string's own quote escaped in the specification (C1-3)",
     'x = 1\nv = f"{x:\\">10}"\n', False, ()),
    ("THE STRING'S OWN QUOTE tripled in a double-quoted field (C2-1)",
     'y = f"{"""x"""}"\n', True, ("the string's own quote",)),
    ("THE STRING'S OWN QUOTE tripled in a single-quoted field (C2-1)",
     "y = f'{'''x'''}'\n", True, ("the string's own quote",)),
    ("the own quote in a nested f-string's field (C2-1)",
     'y = f"{f\'{"x"}\'}"\n', True, ("the string's own quote",)),
    ("the own triple in a nested f-string's field (C2-1)",
     'y = f"{f\'{"""x"""}\'}"\n', True, ("the string's own quote",)),
    ("the own quote bare inside a string of the other quote (C2-1)",
     'y = f"{\'"\'}"\n', True, ("the string's own quote",)),
    ("the own quote in a string inside a field of the nested f-string (C2-1)",
     'y = f"{f\'\'\'a{"x"}b\'\'\'}"\n', True, ("the string's own quote",)),
    ("the own quote in the nested f-string's literal part itself (C2-1)",
     'y = f"{f\'\'\'a"x"b\'\'\'}"\n', True, ("the string's own quote",)),
    ("three deep, the innermost opening the outer quote tripled (C2-1)",
     'x = 1\ny = f"{f\'{f"""{x}"""}\'}"\n', True, ("the string's own quote",)),
    ("a triple-quoted outer whose nested field holds the triple (C2-1)",
     "x = 1\ny = f'''{f\"{f'''{x}'''}\"}'''\n", True, ("the string's own quote",)),
    ("a one-character string of the triple's own kind in a triple-quoted field (C2-1)",
     'y = f"""{"x"}"""\n', False, ()),
    ("the own quote finished over two tokens in a triple-quoted field (C2-1)",
     'v = f"""{"x"""}"""\n', True, ("the string's own quote",)),
    ("the own quote finished over two tokens in a triple-single-quoted field (C2-1)",
     "v = f'''{'x'''}'''\n", True, ("the string's own quote",)),
    ("the own quote finished by a nested f-string's closing over two tokens (C2-1)",
     'x = 1\nv = f"""{f"{x}"""}"""\n', True, ("the string's own quote",)),
    ("the own quote finished by a nested plain f-string over two tokens (C2-1)",
     'v = f"""{f"x"""}"""\n', True, ("the string's own quote",)),
    ("the own quote finished over two tokens in a summed string (C2-1)",
     "v = f'''{\"a\" + 'x'''}'''\n", True, ("the string's own quote",)),
    ("three deep, the innermost finished by the outer triple over two tokens (C2-1)",
     'x = 1\nv = f"""{f\'\'\'{f"{x}"""}\'\'\'}"""\n', True, ("the string's own quote",)),
    ("an empty string paired with another in a triple-quoted field (C2-1)",
     'v = f"""{"" ""}"""\n', False, ()),
    ("a one-character string paired with an empty string in a triple-quoted field (C2-1)",
     'v = f"""{"x" ""}"""\n', False, ()),
)
