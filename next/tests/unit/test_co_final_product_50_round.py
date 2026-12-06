"""ORCH-818's round: the three record readers beside ``store.read_record``
answer bytes that are not UTF-8 as each answers the same file when it does
not parse — ``read_notes`` with a status that names the file, the catalogue
repair with a removed and rebuilt cache, the import's stored report with
``{}`` — where a bare :class:`UnicodeDecodeError` rose.

The bound: no reader's answer for a readable file changes, and none for a
file that does not parse; the boundary forms are asserted beside each
damaged one. The rows of ``tests/unit/co_final_product_50_breaks.json``
break each product line back and are held by these tests.
"""

from __future__ import annotations

import io
import json

from vsdd.cli import dispatch
from vsdd.state.imports import REPORT_REL
from vsdd.state.imports.apply import _stored_report

from ._repo import make_project

#: The bytes the finding plays with: JSON text written in another encoding.
BAD = b'{"run": "\xff\xfe"}'


def _dispatch(root, *argv: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(root), *argv],
        stdout=out,
        stderr=err,
        stdin_tty=True,
        environ={"HOME": str(root)},
    )
    return code, out.getvalue(), err.getvalue()


def test_status_names_undecodable_notes(tmp_path):
    """ORCH-818 (1): ``.factory/notes.json`` whose bytes are not UTF-8
    answers ``vsdd status`` and ``vsdd status --json`` with exit 0 and the
    file named, as a file that does not parse does — never the internal
    error that names no file. A readable notes file reads as it did."""
    root = make_project(tmp_path)
    notes = root / ".factory" / "notes.json"

    notes.write_bytes(BAD)
    code, out, err = _dispatch(root, "status")
    assert code == 0, err
    # the damage line itself names the file: a bare "notes.json" would
    # also hold when only the state directory's uncommitted-change line
    # ('M notes.json') names it (co-final-product-50-C1-1)
    assert any(
        "notes.json" in line and "does not parse" in line for line in out.splitlines()
    ), out
    assert "UnicodeDecodeError" not in err
    code, out, err = _dispatch(root, "status", "--json")
    assert code == 0, err
    assert any(
        "notes.json" in p["text"] and "does not parse" in p["text"]
        for p in json.loads(out)["problems"]
    ), out

    # a file that does not parse is unchanged by the repair
    notes.write_bytes(b"{")
    code, out, err = _dispatch(root, "status")
    assert code == 0, err
    assert any(
        "notes.json" in line and "does not parse" in line for line in out.splitlines()
    ), out

    # and a readable file reads as it did, with no damage line anywhere
    notes.write_text(json.dumps({"notes": ["hello"]}), encoding="utf-8")
    code, out, err = _dispatch(root, "status", "--json")
    assert code == 0, err
    assert not any(
        "does not parse" in p["text"] for p in json.loads(out)["problems"]
    ), out
    assert json.loads(out)["notes"] == [{"at": "", "text": "hello"}]


def test_fix_rebuilds_undecodable_catalogue_cache(tmp_path):
    """ORCH-818 (2): ``vsdd status --fix`` removes and rebuilds a catalogue
    cache whose bytes do not decode, at every call, as it does a cache that
    does not parse — never 'catalogue: failed UnicodeDecodeError' with exit
    1. A cache that parses is left byte for byte."""
    root = make_project(tmp_path)
    cache = root / ".factory" / "local" / "index.json"
    cache.parent.mkdir(parents=True, exist_ok=True)

    cache.write_bytes(BAD)
    code, out, err = _dispatch(root, "status", "--fix", "--json")
    assert code == 0, err
    row = next(one for one in json.loads(out)["repairs"] if one["id"] == "catalogue")
    assert row["state"] == "done", row

    # a call that finds the damage gone answers nothing, never a failure
    code, out, err = _dispatch(root, "status", "--fix", "--json")
    assert code == 0, err
    row = next(one for one in json.loads(out)["repairs"] if one["id"] == "catalogue")
    assert row["state"] == "nothing", row

    # a cache that parses is left alone, byte for byte
    cache.write_bytes(b'{"kept": true}')
    before = cache.read_bytes()
    code, out, err = _dispatch(root, "status", "--fix", "--json")
    assert code == 0, err
    row = next(one for one in json.loads(out)["repairs"] if one["id"] == "catalogue")
    assert row["state"] == "nothing", row
    assert cache.read_bytes() == before


def test_stored_report_undecodable_reads_as_empty(tmp_path):
    """ORCH-818 (3): ``_stored_report`` answers ``{}`` for a report whose
    bytes are not UTF-8, as for one that does not parse or is missing."""
    root = make_project(tmp_path)
    report = root / ".factory" / REPORT_REL
    report.parent.mkdir(parents=True, exist_ok=True)

    report.write_bytes(BAD)
    assert _stored_report(root) == {}

    report.write_bytes(b"{")
    assert _stored_report(root) == {}

    report.unlink()
    assert _stored_report(root) == {}
