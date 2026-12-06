"""Every row of every table of breaks stands in its file (ORCH-554).

A row's ``old`` that stands 0 times proves nothing: the breaks tool answers
``cannot_apply`` for it, and the line the row claims to guard is left to
rot until a unit's own report notices. This lint reads every
``next/tests/**/*_breaks.json`` of the tree and asserts, for every row,
that its ``file`` exists and its ``old`` stands exactly once in it, naming
the table and the row.

A row's ``file`` of the form ``next/<path>`` is read as ``<the tree's
root>/<path>`` (the tree is promoted to the repository's root at the
cutover); a row on a page or a table of the design is read through
``tests.design.design_path``, the one reader, so the lint holds on today's
layout and on the promoted one.

The rows below are known stale, each with its rider or its record, and a
second test fails when one of them stands once again — the list cannot rot:
a row that stands once more leaves the list, and the first test then holds
it like every other.
"""

from __future__ import annotations

import json
from pathlib import Path

from tests.design import design_path

_LINT = Path(__file__)
_TREE = _LINT.resolve().parents[2]
_TESTS = _TREE / "tests"

#: The rows known stale on the unit as joined (d3021f07 on b827dc8a) of
#: 2026-12-05, each with its rider or its record, the holder and the rider
#: named above each entry: hg-10 (ORCH-647, staled by
#: hub-run c1476a51; the holder takes the row out when it anchors it again);
#: fd-template-out-of-story (ORCH-519, staled by co-final-product-2).
#: hs-join-local-check (widen-hub-state-r2-C2-1) left the list: hub-run
#: anchored it again in state/cmd_init.py (ORCH-647). hs-multi-members left
#: it too: co-final-product-12 anchored it against state/surveys/multi.py
#: as the joined tree stands (ORCH-647).
KNOWN_STALE: dict[str, set[str]] = {
    # held by co-final-product-9: U/.orch/co-final-product-9-join/rider-orch-647-stale-rows.txt
    "hub_state_breaks.json": set(),
    # held by flags-duties: U/.orch/co-final-product-2-join/rider-co-final-product-2-flags-duties-row-template-out-of-story.txt
    "flags_duties_breaks.json": {"fd-template-out-of-story"},
    # held by co-final-product-9 and hub-deliver; the one rider: U/.orch/co-final-product-9-join/rider-orch-647-stale-rows.txt
    "hub_gates_breaks.json": {"hg-10"},
}


def _tables() -> list[Path]:
    return sorted(_TESTS.rglob("*_breaks.json"))


def _row_file(rel: str) -> Path | None:
    """The row's file: a design page through ``design_path``, a ``next/``
    path in the tree's root, and anything else as it lies."""
    if rel.startswith("rewrite/"):
        inner = rel[len("rewrite/spec/"):] if rel.startswith("rewrite/spec/") else None
        if inner is None:
            return _TREE / rel
        try:
            return Path(design_path(f"{inner}"))
        except Exception:
            return None
    if rel.startswith("next/"):
        rel = rel[len("next/"):]
    return _TREE / rel


def row_fault(table: Path, row: dict) -> str | None:
    """The row's fault, or ``None`` when its ``old`` stands exactly once in
    a file that exists."""
    ident = row.get("id", "?")
    rel = str(row.get("file", ""))
    path = _row_file(rel)
    if path is None or not path.is_file():
        return f"{table.name}::{ident}: the file {rel} is missing"
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        return f"{table.name}::{ident}: the file {rel} cannot be read ({exc})"
    count = text.count(str(row.get("old", "")))
    if count != 1:
        return (
            f"{table.name}::{ident}: its old stands {count} times in {rel}, "
            "the row proves nothing (ORCH-554: re-anchor it or own it in the "
            "record)"
        )
    return None


def test_the_walk_reads_every_tests_directory():
    """The walk reaches every ``*_breaks.json`` under ``tests/`` — the
    tables of ``tests/lint`` and ``tests/team`` included, held by name and
    by no count (ORCH-554: a table the lint never read holds a stale row
    unseen)."""
    names = {table.name for table in _tables()}
    assert "lint_close_breaks.json" in names, sorted(names)
    assert "team_harness_breaks.json" in names, sorted(names)


def test_every_row_of_every_table_stands_once():
    """Every row's ``old`` stands exactly once in a file that exists, the
    rows in the known-stale list excepted — each of those stands 0 times
    until its rider makes it."""
    faults = []
    for table in _tables():
        rows = json.loads(table.read_text(encoding="utf-8"))
        known = KNOWN_STALE.get(table.name, set())
        for row in rows:
            if row.get("id") in known:
                continue
            fault = row_fault(table, row)
            if fault:
                faults.append(fault)
    assert not faults, "\n".join(faults)


def test_known_stale_rows_are_stale_still():
    """A known-stale row stands 0 times still: the day it stands once more
    its rider is made, it leaves the list, and the other test holds it."""
    rots = []
    for table in _tables():
        rows = json.loads(table.read_text(encoding="utf-8"))
        known = KNOWN_STALE.get(table.name, set())
        for row in rows:
            if row.get("id") not in known:
                continue
            rel = str(row.get("file", ""))
            path = _row_file(rel)
            if path is None or not path.is_file():
                continue
            if path.read_text(encoding="utf-8").count(str(row.get("old", ""))) > 0:
                rots.append(
                    f"{table.name}::{row.get('id', '?')} stands once again: "
                    "its rider is made, take it out of KNOWN_STALE"
                )
    assert not rots, "\n".join(rots)


def test_the_lint_names_a_stale_row(tmp_path):
    """The stand-in: a row whose ``old`` stands twice, and a row whose file
    is missing, are each named by the checker — the lint is not a walk that
    cannot fail."""
    scratch = tmp_path
    target = scratch / "target.py"
    target.write_text("once only\nonce only\n", encoding="utf-8")
    table = scratch / "scratch_breaks.json"
    rows = [
        {"id": "twice", "file": str(target), "old": "once only\n",
         "new": "once only\n", "tests": [], "why": ""},
        {"id": "gone", "file": str(scratch / "absent.py"), "old": "x",
         "new": "", "tests": [], "why": ""},
    ]
    table.write_text(json.dumps(rows, indent=2) + "\n")
    twice_fault = row_fault(table, rows[0])
    assert twice_fault is not None and "2 times" in twice_fault, twice_fault
    gone_fault = row_fault(table, rows[1])
    assert gone_fault is not None and "missing" in gone_fault, gone_fault
    held = dict(rows[0], old="once only\nonce only\n")
    assert row_fault(table, held) is None
