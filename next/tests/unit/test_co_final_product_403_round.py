"""ORCH-874's remainder in the close-out: ``read_notes`` answers an integer
past the interpreter's digit limit (4,300 digits) and a nesting the parser's
stack cannot take as a file that does not parse — :class:`StoreCorrupt`,
the path named, the same mapping ``store.read_record`` gives such a file —
where a bare :class:`ValueError` or :class:`RecursionError` rose out of
``json.loads`` and ``vsdd status`` ended with an internal error that named
no file.

The bound: no answer moves for a readable notes file, for one that does not
parse today, for bytes that are not UTF-8 and for a missing file; the
boundary forms are asserted beside the damaged ones. The rows of
``tests/unit/co_final_product_403_breaks.json`` break each new catch back
and are held by these tests.
"""

from __future__ import annotations

import io
import json
import os
import subprocess
from pathlib import Path

import pytest

from vsdd.cli import dispatch
from vsdd.state.cycles import read_notes
from vsdd.state.store import StoreCorrupt

from ._repo import make_project

#: The rider's case: an integer of 5,000 digits, past the interpreter's
#: digit limit of 4,300 (Python 3.11 and newer).
DIGITS = 5000
DIGIT_LIMIT_NOTE = b'{"notes": [' + b"1" * DIGITS + b"]}"

#: A nesting the parser's stack cannot take: 100,000 brackets.
NESTING_NOTE = b"[" * 100000 + b"]" * 100000

#: The finding's bytes: JSON text written in another encoding (ORCH-818).
BAD = b'{"notes": ["\xff\xfe"]}'

BIN_VSDD = Path(__file__).resolve().parents[2] / "plugins/vsdd-factory/bin/vsdd"


def _dispatch(root, *argv: str) -> tuple[int, str, str]:
    """One whole run of ``vsdd`` in process. The home sits beside the
    project: the root walk stops at the home directory and never takes it
    for a root, so a home inside the project hides the project."""
    home = root.parent / "home"
    home.mkdir(exist_ok=True)
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(root), *argv],
        stdout=out,
        stderr=err,
        stdin_tty=True,
        environ={"HOME": str(home)},
    )
    return code, out.getvalue(), err.getvalue()


def _launcher_status(root, marker: str, home: Path) -> tuple[int, str, str]:
    """One call of the shipped launcher as a child of its own: a fresh
    caller marker and a scratch home, as the tree's own launcher tests do."""
    done = subprocess.run(
        [str(BIN_VSDD), "-C", str(root), "status"],
        capture_output=True,
        text=True,
        timeout=60,
        env={
            **os.environ,
            "HOME": str(home),
            "VSDD_CALLER": marker,
        },
        stdin=subprocess.DEVNULL,
    )
    return done.returncode, done.stdout, done.stderr


def test_digit_limit_note_reads_as_does_not_parse_in_process(tmp_path):
    """ORCH-874: ``read_notes`` maps an integer past the digit limit onto
    the StoreCorrupt a file that does not parse gets, the path named —
    not the plain ValueError json.loads raises for it."""
    root = make_project(tmp_path)
    notes = root / ".factory" / "notes.json"
    notes.write_bytes(DIGIT_LIMIT_NOTE)

    with pytest.raises(StoreCorrupt) as raised:
        read_notes(root)
    text = str(raised.value)
    assert "does not parse" in text
    assert str(notes) in text


def test_deep_nesting_note_reads_as_does_not_parse_in_process(tmp_path):
    """The same mapping for a nesting the parser's stack cannot take: the
    RecursionError json.loads raises is a file that does not parse."""
    root = make_project(tmp_path)
    notes = root / ".factory" / "notes.json"
    notes.write_bytes(NESTING_NOTE)

    with pytest.raises(StoreCorrupt) as raised:
        read_notes(root)
    text = str(raised.value)
    assert "does not parse" in text
    assert str(notes) in text


def test_digit_limit_note_refuses_cleanly_in_process(tmp_path):
    """The write path, in process: ``vsdd note 'x'`` over a notes file whose
    JSON holds an integer of 5,000 digits refuses with exit 2 and the
    refusal names notes.json — the answer a file that does not parse gets —
    and the file stays byte for byte unchanged; the parse damage never
    becomes the internal error that names no file (close-out C1-1)."""
    root = make_project(tmp_path)
    notes = root / ".factory" / "notes.json"
    notes.write_bytes(DIGIT_LIMIT_NOTE)
    before = notes.read_bytes()

    code, out, err = _dispatch(root, "note", "x")

    assert code == 2, err
    assert "internal error" not in err, err
    assert "notes.json" in err and "does not parse" in err, err
    assert notes.read_bytes() == before


def test_digit_limit_note_status_names_the_file(tmp_path):
    """Through the shipped launcher: `vsdd status` over a notes file whose
    JSON holds an integer of 5,000 digits answers the damage line a file
    that does not parse gets, the file named, exit 0 — never the internal
    error that names no file."""
    root = make_project(tmp_path)
    notes = root / ".factory" / "notes.json"
    notes.write_bytes(DIGIT_LIMIT_NOTE)
    home = tmp_path / "home"
    home.mkdir()

    from tests.unit.story_ready import write_caller

    code, out, err = _launcher_status(root, write_caller(root), home)
    assert code == 0, err
    assert "internal error" not in err, err
    assert "ValueError" not in err, err
    assert any(
        "notes.json" in line and "does not parse" in line for line in out.splitlines()
    ), out


def test_deep_nesting_note_status_names_the_file(tmp_path):
    """Through the shipped launcher: the same damage line, the file named,
    exit 0, for a notes file of 100,000 nested brackets."""
    root = make_project(tmp_path)
    notes = root / ".factory" / "notes.json"
    notes.write_bytes(NESTING_NOTE)
    home = tmp_path / "home"
    home.mkdir()

    from tests.unit.story_ready import write_caller

    code, out, err = _launcher_status(root, write_caller(root), home)
    assert code == 0, err
    assert "internal error" not in err, err
    assert "RecursionError" not in err, err
    assert any(
        "notes.json" in line and "does not parse" in line for line in out.splitlines()
    ), out


def test_boundary_answers_are_unchanged(tmp_path):
    """The bound in process: a readable file reads as it did; a file that
    does not parse and bytes that are not UTF-8 answer StoreCorrupt as
    before; a missing file is no notes."""
    root = make_project(tmp_path)
    notes = root / ".factory" / "notes.json"

    notes.write_text(json.dumps({"notes": ["hello"]}), encoding="utf-8")
    assert read_notes(root) == ["hello"]

    notes.write_bytes(b"{")
    with pytest.raises(StoreCorrupt):
        read_notes(root)

    notes.write_bytes(BAD)
    with pytest.raises(StoreCorrupt):
        read_notes(root)

    notes.unlink()
    assert read_notes(root) == []
