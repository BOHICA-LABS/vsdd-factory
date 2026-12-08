"""Every row of every table of breaks stands in its file (ORCH-554).

A row's ``old`` that stands 0 times proves nothing: the breaks tool answers
``cannot_apply`` for it, and the line the row claims to guard is left to
rot until a unit's own report notices. This lint reads every
``next/tests/**/*_breaks.json`` of the tree and asserts, for every row,
that its ``file`` exists and its ``old`` stands exactly once in it, naming
the table and the row.

And a row that stands is not yet a row that measures (ORCH-1541): where
the row's ``new`` leaves its Python file with a syntax error (a ``for``,
an ``if`` or a ``try`` whose only body line the row takes out), the
module no longer loads, every test that imports it fails for the break's
own sake, and the breaks tool reads the row ``held`` where it measured
nothing. The compile walk below reads every Python row's broken text —
the file with ``old`` replaced once by ``new`` — with ``compile``, so no
such row can be joined again. A file is read as Python when its suffix
is ``.py`` or ``.pyi``, when the ``recipe.toml`` beside it lays it at a
path that ends in ``.py`` (the e2e fixtures hold Python programs under
``.txt`` names and their recipes lay those names as modules the runs
import), or when its first line is a ``#!`` that names python.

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
import tomllib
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
    # fd-template-out-of-story was re-pointed at the join of flags-duties (ORCH-519): it stands once again
    "flags_duties_breaks.json": set(),
    # held by co-final-product-9 and hub-deliver; the one rider: U/.orch/co-final-product-9-join/rider-orch-647-stale-rows.txt
    "hub_gates_breaks.json": set(),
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


def _recipe_lays_python(path: Path) -> bool:
    """Whether the ``recipe.toml`` beside the file lays it at a path that
    ends in ``.py``: the e2e fixtures hold Python programs under ``.txt``
    names, their recipes lay those names as modules the runs import, and
    a break row on such a file owes the walk a reading like a ``.py``
    row's own (the recipes' ``[files]`` values are file names beside the
    recipe)."""
    recipe = path.parent / "recipe.toml"
    if not recipe.is_file():
        return False
    try:
        with recipe.open("rb") as handle:
            files = tomllib.load(handle).get("files", {})
    except (OSError, tomllib.TOMLDecodeError):
        return False
    if not isinstance(files, dict):
        return False
    return any(
        str(laid).endswith(".py") and path.parent / str(source) == path
        for laid, source in files.items()
    )


def _first_line_names_python(path: Path) -> bool:
    """Whether the file's first line is a ``#!`` line that names python."""
    try:
        with path.open("r", encoding="utf-8") as handle:
            first = handle.readline()
    except (OSError, UnicodeDecodeError):
        return False
    return first.startswith("#!") and "python" in first


def broken_text_fault(table: Path, row: dict) -> str | None:
    """The row's fault when its broken text does not compile, or ``None``.

    The row's ``file`` is read as the breaks tool reads it — ``old``
    replaced once by ``new`` — and the broken text is handed to
    ``compile``. A row whose file is no Python file — not by suffix, not
    by the ``recipe.toml`` beside it laying it as a ``.py`` module, and
    not by a ``#!`` first line that names python — is read by no compiler
    here (a page, a TOML table, a shell script, a workflow): the breaks
    tool's own readers judge it. A row whose ``old`` stands other than
    once, or whose file is missing, is left to ``row_fault``: the
    substituted text would be no text the tool runs.
    """
    rel = str(row.get("file", ""))
    path = _row_file(rel)
    if path is None or not path.is_file():
        return None
    if not (
        path.suffix in (".py", ".pyi")
        or _recipe_lays_python(path)
        or _first_line_names_python(path)
    ):
        return None
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return None
    old, new = str(row.get("old", "")), str(row.get("new", ""))
    if text.count(old) != 1:
        return None
    try:
        compile(text.replace(old, new, 1), str(path), "exec")
    except SyntaxError as exc:
        return (
            f"{table.name}::{row.get('id', '?')}: its broken text does not "
            f"parse ({exc.msg}, line {exc.lineno} of {rel}): the tool reads "
            "the row held where it measured nothing (ORCH-1541: re-make it "
            "in a form whose broken file parses)"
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


def test_every_python_rows_broken_text_compiles():
    """Every Python row's broken text compiles (ORCH-1541): six landed
    rows left their file with a syntax error — a ``for``, an ``if`` or a
    ``try`` whose only body line the row took out — and were read ``held``
    where they measured nothing; this walk names each such row, so none is
    joined again."""
    faults = []
    for table in _tables():
        rows = json.loads(table.read_text(encoding="utf-8"))
        known = KNOWN_STALE.get(table.name, set())
        for row in rows:
            if row.get("id") in known:
                continue
            fault = broken_text_fault(table, row)
            if fault:
                faults.append(fault)
    assert not faults, "\n".join(faults)


def test_the_lint_names_a_broken_text_that_does_not_parse(tmp_path):
    """The stand-in: a row whose ``new`` leaves the ``if`` with no body is
    named with its line — the compile walk is not a walk that cannot fail;
    and the same row re-made in a parsing form stands unanswered. A
    Python program held under another name is walked still: one the
    ``recipe.toml`` beside it lays as a ``.py`` module (no ``#!`` line:
    the recipe arm alone reads it — take the arm out and this stand-in
    fails), and one whose first line is a ``#!`` that names python."""
    target = tmp_path / "target.py"
    target.write_text(
        "def f():\n    if x:\n        return 1\n    return 0\n",
        encoding="utf-8",
    )
    table = tmp_path / "scratch_breaks.json"
    row = {"id": "bodyless", "file": str(target), "old": "        return 1\n",
           "new": "", "tests": [], "why": ""}
    table.write_text(json.dumps([row], indent=2) + "\n")
    fault = broken_text_fault(table, row)
    assert fault is not None and "does not parse" in fault, fault
    assert "line 3" in fault, fault
    parsed = dict(row, new="        pass\n")
    assert broken_text_fault(table, parsed) is None

    laid_folder = tmp_path / "laid"
    laid_folder.mkdir()
    (laid_folder / "recipe.toml").write_text(
        '[files]\n"m.py" = "m.txt"\n', encoding="utf-8"
    )
    laid = laid_folder / "m.txt"
    laid.write_text(
        "def f():\n    if x:\n        return 1\n    return 0\n",
        encoding="utf-8",
    )
    laid_row = {"id": "laid-bodyless", "file": str(laid),
                "old": "        return 1\n", "new": "", "tests": [], "why": ""}
    laid_fault = broken_text_fault(
        laid_folder / "scratch_breaks.json", laid_row
    )
    assert laid_fault is not None and "does not parse" in laid_fault, laid_fault
    assert "line 3" in laid_fault, laid_fault
    laid_parsed = dict(laid_row, new="        pass\n")
    assert broken_text_fault(
        laid_folder / "scratch_breaks.json", laid_parsed
    ) is None

    plain = tmp_path / "plain.txt"
    plain.write_text(
        "#!/usr/bin/env python3\ndef g():\n    if y:\n        return 2\n"
        "    return 0\n",
        encoding="utf-8",
    )
    plain_row = {"id": "shebang-bodyless", "file": str(plain),
                 "old": "        return 2\n", "new": "", "tests": [],
                 "why": ""}
    plain_fault = broken_text_fault(
        tmp_path / "scratch_breaks.json", plain_row
    )
    assert plain_fault is not None and "does not parse" in plain_fault, plain_fault
    plain_parsed = dict(plain_row, new="        pass\n")
    assert broken_text_fault(
        tmp_path / "scratch_breaks.json", plain_parsed
    ) is None
