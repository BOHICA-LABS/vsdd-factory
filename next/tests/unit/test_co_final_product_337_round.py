"""ORCH-1709's round: the rows lint judges a row's broken text only where
the running interpreter's grammar can judge it.

Two landed rows put back an f-string replacement field that runs over
more than one line — a construct Python 3.11's grammar refuses and
3.12's parses — so the floor's own leg of the rows lint read them red
(the hosted run of check/12, job 147594649683). The round gives a row a
word of its own, ``broken_text_needs``, naming the first Python whose
grammar its broken text needs: under an older interpreter the lint
passes the row over by name — the walk warns ``passed_over_note``'s
note as a ``UserWarning``, so the leg's warnings summary names every
row it did not judge — under that Python and every newer one the row is
judged as today, and a declaration that would quiet a row whose broken
text parses under the running interpreter is refused.

The floor these declarations answer to is the tree's own, stated once
in ``tests/lint/roster.toml`` ([platform] ``python_floor``, read by
``tools/check.py`` too) — never typed a second time here. Measured on
the base of this round (12740b0c, 2026-12-08): of 369 tables and 7,246
rows the walk compiles, exactly two declared, none does not parse on
3.12.15, 3.14.10 or 3.15.0rc3, so from Python 3.12 on no row is passed
over.
"""

from __future__ import annotations

import json
import pytest
import sys
import tomllib
from pathlib import Path

from tests.lint import test_breaks_rows_stand
from tests.lint.test_breaks_rows_stand import (
    _grammar_floor,
    _tables,
    broken_text_fault,
    passed_over_note,
)

_HERE = Path(__file__).resolve().parent
_ROSTER = _HERE.parent / "lint" / "roster.toml"

#: The two rows the hosted py3.11 leg read red (ORCH-1709), named: in
#: each the break's own subject is the newer construct, the f-string
#: replacement field that runs over a line, and each row's one test is
#: the guard that reads such a field.
_DECLARED_ROWS = (
    ("fix_packet_py311_breaks.json", "fix-packet-py311-1"),
    ("proof_green_breaks.json", "B86"),
)


def _row(table_name: str, row_id: str) -> tuple[Path, dict]:
    for table in _tables():
        if table.name == table_name:
            for row in json.loads(table.read_text(encoding="utf-8")):
                if row.get("id") == row_id:
                    return table, row
    raise AssertionError(f"{table_name}::{row_id} is in no table of the tree")


def _scratch_table(tmp_path: Path, row: dict) -> Path:
    table = tmp_path / "scratch_breaks.json"
    table.write_text(json.dumps([row], indent=2) + "\n", encoding="utf-8")
    return table


def _floor_pair() -> tuple[int, ...]:
    """The tree's Python floor, read from where the tree says it."""
    platform = tomllib.loads(_ROSTER.read_text(encoding="utf-8"))["platform"]
    return _grammar_floor(platform["python_floor"])


def test_a_declared_newer_grammar_is_passed_over_by_name(tmp_path):
    """A row that declares a grammar newer than the running
    interpreter's, and whose broken text does not parse here, answers no
    fault: the lint passes it over, and ``passed_over_note`` names the
    row, the declaration and the interpreter that will judge it. Take
    the passing-over out and the fault comes back."""
    target = tmp_path / "target.py"
    target.write_text("sent = greet('a', 'b')\n", encoding="utf-8")
    row = {
        "id": "declared",
        "file": str(target),
        "old": "greet('a', 'b')",
        "new": "((",
        "tests": [],
        "why": "",
        "broken_text_needs": "99.0",
    }
    table = _scratch_table(tmp_path, row)
    assert broken_text_fault(table, row) is None
    note = passed_over_note(table, row)
    assert note is not None and "passed over" in note, note
    assert "declared" in note and "99.0" in note, note
    running = f"Python {sys.version_info.major}.{sys.version_info.minor}"
    assert running in note, note


def test_the_declaration_of_a_row_that_parses_is_refused(tmp_path):
    """A declaration on a row whose broken text parses under the
    interpreter running is refused — the key cannot quiet a row: the
    row's broken text is judged here, and the fault says so."""
    target = tmp_path / "target.py"
    target.write_text("sent = greet('a', 'b')\n", encoding="utf-8")
    row = {
        "id": "declared-parses",
        "file": str(target),
        "old": "greet('a', 'b')",
        "new": "1",
        "tests": [],
        "why": "",
        "broken_text_needs": "99.0",
    }
    table = _scratch_table(tmp_path, row)
    fault = broken_text_fault(table, row)
    assert fault is not None and "refused" in fault, fault
    assert "broken_text_needs" in fault and "99.0" in fault, fault
    assert passed_over_note(table, row) is None


def test_a_row_is_judged_as_today_where_the_declaration_holds(tmp_path):
    """Under the interpreter the declaration names, and every newer one,
    the row is judged as today: a broken text that does not parse is
    faulted with ORCH-1541's words, one that parses stands unanswered —
    and a row that makes no declaration at all is judged the same way."""
    target = tmp_path / "target.py"
    target.write_text("sent = greet('a', 'b')\n", encoding="utf-8")
    common = {"id": "current", "file": str(target),
              "old": "greet('a', 'b')", "tests": [], "why": ""}
    declared = dict(common, new="((", broken_text_needs="3.0")
    table = _scratch_table(tmp_path, declared)
    fault = broken_text_fault(table, declared)
    assert fault is not None and "does not parse" in fault, fault
    parsed = dict(common, new="1", broken_text_needs="3.0")
    assert broken_text_fault(table, parsed) is None
    undeclared = dict(common, new="((")
    table = _scratch_table(tmp_path, undeclared)
    fault = broken_text_fault(table, undeclared)
    assert fault is not None and "does not parse" in fault, fault


def test_a_declaration_that_names_no_version_is_refused(tmp_path):
    """``broken_text_needs`` names its version by dotted digits: a value
    that names none is refused by name, not silently dropped — a key
    that says nothing must not quiet a row either."""
    target = tmp_path / "target.py"
    target.write_text("sent = greet('a', 'b')\n", encoding="utf-8")
    row = {"id": "soon", "file": str(target), "old": "greet('a', 'b')",
           "new": "1", "tests": [], "why": "", "broken_text_needs": "soon"}
    table = _scratch_table(tmp_path, row)
    fault = broken_text_fault(table, row)
    assert fault is not None, fault
    assert "names no Python version" in fault and "soon" in fault, fault


def test_the_landed_declarations_say_a_python_newer_than_the_floor():
    """Every ``broken_text_needs`` on the tree names a dotted version
    newer than the tree's own floor, and the two rows the hosted py3.11
    leg read red declare Python 3.12 — the first grammar that parses an
    f-string replacement field broken across lines."""
    floor = _floor_pair()
    declared = []
    for table in _tables():
        rows = json.loads(table.read_text(encoding="utf-8"))
        for row in rows:
            value = row.get("broken_text_needs")
            if value is None:
                continue
            named = _grammar_floor(value)
            assert named is not None, f"{table.name}::{row.get('id')}: {value}"
            assert named > floor, f"{table.name}::{row.get('id')}: {value}"
            declared.append((table.name, row["id"], named))
    assert len(declared) >= len(_DECLARED_ROWS), declared
    for table_name, row_id in _DECLARED_ROWS:
        _, row = _row(table_name, row_id)
        assert _grammar_floor(row["broken_text_needs"]) == (3, 12), row


def test_the_two_landed_rows_answer_by_the_interpreter():
    """The two declared rows pass under the floor — passed over, and the
    note says their names — and are judged as today from their declared
    Python on: no fault there, and no pass-over to speak of."""
    for table_name, row_id in _DECLARED_ROWS:
        table, row = _row(table_name, row_id)
        assert broken_text_fault(table, row) is None, row_id
        if sys.version_info[:2] < (3, 12):
            note = passed_over_note(table, row)
            assert note is not None and row_id in note, (row_id, note)
        else:
            assert passed_over_note(table, row) is None, row_id


def test_the_walk_warns_each_row_it_passes_over(tmp_path, monkeypatch):
    """The lint's own walk says what it passed over (ORCH-1709): with
    ``_tables`` pointed at a scratch table whose one row declares
    ``99.0`` and whose broken text does not parse, the walk runs green
    and warns the row as a ``UserWarning``, and the warning names the
    row's id — take the ``warn`` call out of the walk (the round's break
    row ``the-announcement-taken-out``) and no warning is warned."""
    target = tmp_path / "target.py"
    target.write_text("sent = greet('a', 'b')\n", encoding="utf-8")
    row = {
        "id": "announced",
        "file": str(target),
        "old": "greet('a', 'b')",
        "new": "((",
        "tests": [],
        "why": "",
        "broken_text_needs": "99.0",
    }
    table = _scratch_table(tmp_path, row)
    monkeypatch.setattr(test_breaks_rows_stand, "_tables", lambda: [table])
    with pytest.warns(UserWarning, match="passed over") as caught:
        test_breaks_rows_stand.test_every_python_rows_broken_text_compiles()
    warned = [str(item.message) for item in caught]
    assert any("announced" in note for note in warned), warned
    assert any("99.0" in note for note in warned), warned
