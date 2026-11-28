"""The editor's forms, refusals and differential (plan 7, T12 to T15;
grammar 5.4). Every case is over text only: the module never touches a file.
"""

from __future__ import annotations

import copy
import datetime
import random
import tomllib

import pytest

from vsdd.config_edit import EditRefused, set_key_text, toml_value


def test_forms():
    """T12: twelve before and after texts."""
    cases = [
        # 1: a one-line value keeps its comment
        (
            "schema = 1\n[limits]\ngate_minutes = 60  # the longest a gate job may run\n",
            ("limits",),
            "gate_minutes",
            90,
            "schema = 1\n[limits]\ngate_minutes = 90  # the longest a gate job may run\n",
        ),
        # 2: the statement's indentation is kept
        (
            "schema = 1\n[limits]\n  gate_minutes = 60\n",
            ("limits",),
            "gate_minutes",
            90,
            "schema = 1\n[limits]\n  gate_minutes = 90\n",
        ),
        # 3: CRLF file, CRLF ends
        (
            "schema = 1\r\n[limits]\r\ngate_minutes = 60\r\n",
            ("limits",),
            "gate_minutes",
            90,
            "schema = 1\r\n[limits]\r\ngate_minutes = 90\r\n",
        ),
        # 4: no final newline stays without one
        (
            "schema = 1\n[limits]\ngate_minutes = 60",
            ("limits",),
            "gate_minutes",
            90,
            "schema = 1\n[limits]\ngate_minutes = 90",
        ),
        # 5: a value on three lines becomes one line
        (
            'schema = 1\n[paths]\ntests = [\n  "a/**",\n  "b/**",\n]\n',
            ("paths",),
            "tests",
            ["a/**", "b/**"],
            'schema = 1\n[paths]\ntests = ["a/**", "b/**"]\n',
        ),
        # 6: a key the file lacks goes into the region
        (
            "schema = 1\n[limits]\ngate_minutes = 60\n",
            ("limits",),
            "fuzz_seconds",
            300,
            "schema = 1\n[limits]\ngate_minutes = 60\nfuzz_seconds = 300\n",
        ),
        # 7: a table the file lacks goes to the end, under its header
        (
            "schema = 1\n[limits]\ngate_minutes = 60\n",
            ("coverage",),
            "regression_pct",
            10,
            "schema = 1\n[limits]\ngate_minutes = 60\n\n[coverage]\nregression_pct = 10\n",
        ),
        # 8: a quoted rule header opens a region
        (
            'schema = 1\n[hooks]\n[hooks.rules."tests-first"]\nstrength = "advise"\n',
            ("hooks", "rules", "tests-first"),
            "strength",
            "off",
            'schema = 1\n[hooks]\n[hooks.rules."tests-first"]\nstrength = "off"\n',
        ),
        # 9: a boolean round-trips
        (
            "schema = 1\n[evidence]\nwave_demo = false\n",
            ("evidence",),
            "wave_demo",
            True,
            "schema = 1\n[evidence]\nwave_demo = true\n",
        ),
        # 10: a statement without a comment stays without one
        (
            "schema = 1\n[limits]\ngate_minutes = 60\n",
            ("limits",),
            "gate_minutes",
            90,
            "schema = 1\n[limits]\ngate_minutes = 90\n",
        ),
        # 11: the value is written by the kind, strings quoted
        (
            'schema = 1\n[commands]\nbuild = "cargo build"\n',
            ("commands",),
            "build",
            "make all",
            'schema = 1\n[commands]\nbuild = "make all"\n',
        ),
        # 12: the region ends at the next header; the next region is whole
        (
            "schema = 1\n[limits]\ngate_minutes = 60\n[spikes]\nminutes = 20\n",
            ("limits",),
            "gate_minutes",
            90,
            "schema = 1\n[limits]\ngate_minutes = 90\n[spikes]\nminutes = 20\n",
        ),
        # 13: a non-bare key name is written quoted (plan 5.4, item 1)
        (
            "schema = 1\n[commands]\nbuild = \"\"\n",
            ("commands",),
            "a b",
            "x",
            "schema = 1\n[commands]\nbuild = \"\"\n\"a b\" = \"x\"\n",
        ),
    ]
    for before, table, name, value, after in cases:
        expected_parse = copy.deepcopy(tomllib.loads(before))
        node = expected_parse
        for part in table:
            node = node.setdefault(part, {})
        node[name] = value
        out = set_key_text(before, table, name, value)
        assert out == after, (before, name, out)
        assert tomllib.loads(out) == expected_parse, before


def test_refusals():
    """T13: each code of 3.3; first, the same call on a plain file passes."""
    plain = "schema = 1\n[limits]\ngate_minutes = 60\n"
    assert set_key_text(plain, ("limits",), "gate_minutes", 90)
    # not_toml: the file does not parse
    with pytest.raises(EditRefused) as excinfo:
        set_key_text("schema = 1\nnot toml [", ("limits",), "gate_minutes", 90)
    assert excinfo.value.code == "not_toml"
    # bad_value: a table is not one writable value; U+007F is not writable
    with pytest.raises(EditRefused) as excinfo:
        set_key_text(plain, ("limits",), "gate_minutes", {})
    assert excinfo.value.code == "bad_value"
    with pytest.raises(EditRefused) as excinfo:
        toml_value("del\x7f")
    assert excinfo.value.code == "bad_value"
    # not_placed: a comment a multi-line statement would lose
    multiline_with_comment = 'schema = 1\n[paths]\ntests = [\n  "a/**",  # tests\n]\n'
    with pytest.raises(EditRefused) as excinfo:
        set_key_text(multiline_with_comment, ("paths",), "tests", ["x"])
    assert excinfo.value.code == "not_placed"
    # not_placed: an inline table is not the grammar's statement
    inline = 'schema = 1\n[commands]\nenv = { A = "1" }\n'
    with pytest.raises(EditRefused) as excinfo:
        set_key_text(inline, ("commands", "env"), "B", "2")
    assert excinfo.value.code == "not_placed"
    # not_placed: a line like a header inside a multi-line string; without
    # the measurement, the edit would go through unequally
    tricky = 'schema = 1\n[paths]\ndocs = """\n[not]\nreally = 1\n"""\ntests = ["a/**"]\n'
    with pytest.raises(EditRefused) as excinfo:
        set_key_text(tricky, ("paths",), "tests", ["x"])
    assert excinfo.value.code == "not_placed"
    # not_placed: dotted keys already set the value another way
    dotted = 'schema = 1\n[hooks]\nrules.tests-first.strength = "advise"\n'
    with pytest.raises(EditRefused) as excinfo:
        set_key_text(dotted, ("hooks", "rules", "tests-first"), "strength", "off")
    assert excinfo.value.code == "not_placed"


def test_toml_value():
    """T15: F4's values come back from tomllib; U+007F and a date are
    ``bad_value``."""
    for value in ("plain", 'quote" and \\ backslash', "new\nline", "f……️‍🔥 ну 🙂", ""):
        rendered = toml_value(value)
        assert tomllib.loads(f"v = {rendered}\n")["v"] == value, repr(value)
    assert toml_value(True) == "true"
    assert toml_value(False) == "false"
    assert toml_value(7) == "7"
    assert toml_value(-3) == "-3"
    assert toml_value(0.5) == "0.5"
    assert toml_value(["a", "b"]) == '["a", "b"]'
    assert tomllib.loads(f"v = {toml_value(['a', 'b'])}\n")["v"] == ["a", "b"]
    # TOML's integers are signed 64-bit; the edges render, beyond them no.
    assert toml_value(2**63 - 1) == str(2**63 - 1)
    assert toml_value(-(2**63)) == str(-(2**63))
    with pytest.raises(EditRefused) as excinfo:
        toml_value(2**63)  # review WR-config-set-3: written beyond the range
    assert excinfo.value.code == "bad_value"
    with pytest.raises(EditRefused) as excinfo:
        toml_value("del\x7f")
    assert excinfo.value.code == "bad_value"
    with pytest.raises(EditRefused) as excinfo:
        toml_value("\udcff")  # a lone surrogate does not encode as UTF-8
    assert excinfo.value.code == "bad_value"
    with pytest.raises(EditRefused) as excinfo:
        toml_value(datetime.date(1979, 5, 27))
    assert excinfo.value.code == "bad_value"
    with pytest.raises(EditRefused) as excinfo:
        toml_value({"a": 1})
    assert excinfo.value.code == "bad_value"


# ------------------------------------------------------ the differential ---


def _parses_alone(line: str) -> bool:
    try:
        tomllib.loads(line)
    except tomllib.TOMLDecodeError:
        return False
    return True


def _runs(lines: list[str]) -> list[tuple[int, int]]:
    """(start, after) of every statement of ``lines``, walking the whole
    file by fact F1's rule: skipping blank and ``#`` lines, the shortest run
    of lines that parses. A header parses by itself (fact F2), so it is one
    run; a multi-line value or a multi-line string is one run."""
    out: list[tuple[int, int]] = []
    index = 0
    end = len(lines)
    while index < end:
        if _blank_or_comment(lines[index]):
            index += 1
            continue
        for after in range(index + 1, end + 1):
            if _parses_alone("".join(lines[index:after])):
                out.append((index, after))
                index = after
                break
        else:
            break
    return out


def _blank_or_comment(line: str) -> bool:
    body = line.strip()
    return not body or body.startswith("#")


def _sprinkle(text: str, rng, chance: float = 0.25) -> str:
    """A comment line or a blank at every line boundary outside a statement,
    with the fixed probability ``chance``: above and below statements, and
    right after headers (review WR-config-set-5). A replacement that
    swallows one of them loses a person's note and must fail the test.
    ``text`` is newline-terminated; so is the result."""
    lines = text.splitlines(keepends=True)
    marks: set[int] = set()
    for start, after in _runs(lines):
        marks.add(start)
        marks.add(after)
    for index in sorted(marks, reverse=True):
        if rng.random() >= chance:
            continue
        if rng.random() < 0.5:
            lines.insert(index, "# a note the editor keeps\n")
        else:
            lines.insert(index, "\n")
    return "".join(lines)


def _forms(rng):
    """One generated file: the forms of T12, the placement rows of 5.1, a
    quoted header, ``[[component]]`` blocks and a multi-line string whose
    interior reads like a header, in any order — with a comment line or a
    blank sprinkled at every line boundary outside a statement. Returns
    ``(text, statements, refusal_allowed)``: ``statements`` maps a target
    ``(table, name)`` to the line count of the statement that holds it, or
    to ``None`` when the file holds it only in a form the editor must
    refuse (an inline table, dotted keys, a multi-line value with a
    comment); ``refusal_allowed`` names targets the editor may refuse or
    place, the header-like interior of a multi-line string sitting ahead of
    them (review WR-config-set-5)."""
    parts = ["schema = 1", ""]
    statements: dict = {}
    refusal_allowed: set = set()
    statements: dict = {}

    def limits_builder():
        with_comment = rng.random() < 0.5
        lines = ["[limits]", f"gate_minutes = 60{'' if not with_comment else '  # keep me'}"]
        statements[(("limits",), "gate_minutes")] = 1
        parts.extend(lines)
        parts.append("")

    def paths_builder():
        shape = rng.choice(("one", "clean", "commented"))
        tests_lines = {
            "one": ['tests = ["a/**", "b/**"]'],
            "clean": ["tests = [", '  "a/**",', '  "b/**",', "]"],
            # A multi-line value holding a #: refused, the comment would go.
            "commented": ["tests = [", '  "a/**",  # tests', "]"],
        }[shape]
        span: int | None = {"one": 1, "clean": 4, "commented": None}[shape]
        docs_lines = ['docs = """', "[not]", "really = 1", '"""']
        order = rng.choice(("docs-first", "docs-last", "no-docs"))
        parts.append("[paths]")
        if order == "docs-first":
            parts.extend(docs_lines)
            if span is not None:
                # The header-like interior of the string sits ahead of the
                # target statement (5.1's placement row, plan 5.4 item 4):
                # the editor may refuse it or place it, never corrupt it
                # (review WR-config-set-5).
                refusal_allowed.add((("paths",), "tests"))
        parts.extend(tests_lines)
        if order == "docs-last":
            parts.extend(docs_lines)
        if order != "no-docs":
            statements[(("paths",), "docs")] = len(docs_lines)
        statements[(("paths",), "tests")] = span
        parts.append("")

    def evidence_builder():
        parts.extend(["[evidence]", "wave_demo = false", "final_demo = true"])
        statements[(("evidence",), "wave_demo")] = 1
        parts.append("")

    def commands_builder():
        parts.extend(["[commands]", 'build = "cargo build"'])
        statements[(("commands",), "build")] = 1
        if rng.random() < 0.4:
            # An inline table: refused (5.1's placement row), for the
            # appended [commands.env] would declare the table twice.
            parts.append('env = { A = "1" }')
            statements[(("commands", "env"), "B")] = None
        parts.append("")

    def spikes_builder():
        parts.extend(["[spikes]", "minutes = 20"])
        statements[(("spikes",), "minutes")] = 1
        parts.append("")

    def hooks_builder():
        if rng.random() < 0.5:
            # A quoted header: a placeable target under it.
            parts.extend(['[hooks.rules."tests-first"]', 'strength = "advise"', ""])
            statements[(("hooks", "rules", "tests-first"), "strength")] = 1
        else:
            # Dotted keys already set the value another way: refused.
            parts.extend(["[hooks]", 'rules.tests-first.strength = "advise"', ""])
            statements[(("hooks", "rules", "tests-first"), "strength")] = None

    sections = [
        limits_builder, paths_builder, evidence_builder, commands_builder, spikes_builder,
        hooks_builder,
    ]
    for build in rng.sample(sections, rng.randint(2, len(sections))):
        build()
    if rng.random() < 0.4:
        parts.extend(["[[component]]", 'name = "web"', 'paths = ["web/**"]', ""])
    if rng.random() < 0.2:
        parts.append("# a comment line the editor keeps")
    text = _sprinkle("\n".join(parts) + "\n", rng)
    if rng.random() >= 0.85 and text.endswith("\n"):
        text = text[:-1]  # the no-final-newline form of T12
    return text, statements, refusal_allowed


_TARGETS = (
    (("limits",), "gate_minutes", 90),
    (("limits",), "fuzz_seconds", 300),
    (("paths",), "tests", ["x/**"]),
    (("evidence",), "wave_demo", True),
    (("commands",), "build", "make all"),
    (("commands", "env"), "B", "2"),
    (("spikes",), "minutes", 30),
    (("hooks", "rules", "tests-first"), "strength", "off"),
)


def test_differential():
    """T14 (plan 5.4, item 4): over 300 generated files the result equals the
    expected parse, built from the old parse by dictionary operations, and
    keeps exactly the statement's lines on a replace — a swallowed comment or
    blank line fails — and none on an append. A refusal is a failure for a
    form the editor writes, and only the placement forms of 5.1 refuse."""
    rng = random.Random(20260101)
    for _ in range(300):
        text, statements, refusal_allowed = _forms(rng)
        old_parse = tomllib.loads(text)
        table, name, value = rng.choice(_TARGETS)
        expected = copy.deepcopy(old_parse)
        node = expected
        for part in table:
            node = node.setdefault(part, {})
        span = statements.get((table, name), "absent")
        replacing = name in node
        node[name] = value
        try:
            out = set_key_text(text, table, name, value)
        except EditRefused as exc:
            # A refusal is right for a key the file holds in an unplaceable
            # form, and allowed when the header-like interior of a
            # multi-line string sits ahead of it (review WR-config-set-5).
            assert span is None or (table, name) in refusal_allowed, (text, table, name, exc)
            continue
        assert tomllib.loads(out) == expected, (text, table, name, out)
        # "absent": the key is appended; an int: its statement is replaced.
        _lines_kept(text, out, replacing, span if isinstance(span, int) else -1)


def _commented_around(text: str, name: str) -> str:
    """``text`` with a comment line directly above and directly below the
    one-line statement keyed ``name`` (review WR-config-set-5): the file the
    real ``init`` writes carries no comments, and a person's does."""
    lines = text.splitlines(keepends=True)
    for index, line in enumerate(lines):
        if not _parses_alone(line):
            continue
        if set(tomllib.loads(line)) != {name}:
            continue
        end = "\n" if line.endswith("\n") else "\n"
        lines[index:index] = [f"# {name}: the test's line above{end}"]
        lines[index + 2 : index + 2] = [f"# {name}: the test's line below{end}"]
        return "".join(lines)
    raise AssertionError(f"no one-line statement keyed {name} in {text!r}")


def test_differential_on_the_init_file():
    """T14's last row: every key the real ``init``'s file holds is set with
    nothing refused and every other line kept. Init's own file carries no
    comments, so the test first adds a comment line above and below each
    target key, as a person's file has (review WR-config-set-5) — a
    replacement that also takes the line above it fails here."""
    import tempfile

    from pathlib import Path

    from ._repo import make_project

    with tempfile.TemporaryDirectory() as tmp:
        root = make_project(Path(tmp) / "initfile")
        text = (root / ".factory" / "factory.toml").read_text(encoding="utf-8")
    assert "#" not in text
    for table, name, value in (
        (("limits",), "gate_minutes", 90),
        (("commands",), "test", "pytest -q"),
        (("evidence",), "wave_demo", True),
        (("holdout",), "mean_min", 0.9),
        (("paths",), "tests", ["tests/**", "spec/**"]),
    ):
        carried = _commented_around(text, name)
        expected = copy.deepcopy(tomllib.loads(carried))
        node = expected
        for part in table:
            node = node.setdefault(part, {})
        node[name] = value
        out = set_key_text(carried, table, name, value)
        assert tomllib.loads(out) == expected, (table, name)
        _lines_kept(carried, out, True, 1)
        text = out  # the next key is set on the edited file, as rows run


def _lines_kept(before: str, after: str, replacing: bool, span: int) -> None:
    """The output is the input with exactly the statement's ``span`` old
    lines replaced, or with nothing old consumed on an append."""
    old_lines, new_lines = before.splitlines(), after.splitlines()
    head = 0
    while head < min(len(old_lines), len(new_lines)) and old_lines[head] == new_lines[head]:
        head += 1
    tail = 0
    while (
        tail < min(len(old_lines), len(new_lines)) - head
        and old_lines[-1 - tail] == new_lines[-1 - tail]
    ):
        tail += 1
    middle_old = len(old_lines) - head - tail
    middle_new = len(new_lines) - head - tail
    # A replaced statement collapses to one line, and replaces only its own
    # lines: swallowing a following comment or blank loses a person's note.
    # An appended key consumes nothing and adds a line, or a blank, a header
    # and the key for a table the file lacked.
    if replacing:
        assert middle_new == 1, (before, after)
        assert middle_old == span, (before, after, middle_old, span)
    else:
        assert middle_old == 0, (before, after, middle_old)
        assert 1 <= middle_new <= 3, (before, after)
