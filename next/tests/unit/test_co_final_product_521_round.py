"""ORCH-603's own test (co-final-product-521): both readers of the tables
of breaks judge a row whose file does not stand by the staging-paths lint's
landed rule.

The two landed readers -- ``tests.unit.test_co_final_product_5_round``
(the round tables' own test) and ``tests.lint.test_breaks_rows_stand``
(the rows lint of ORCH-554) -- read every row's file with no pass-over,
and both read red once the cutover's promotion deletes the files the
deletions page lists as existing only while the tree is staged: seven
rows of three tables on the base b2928800 measured
(staging-paths-7, staging-paths-13 and staging-paths-15 of
``tests/lint/staging_paths_breaks.json``; x3sl-allowance-everywhere,
rt-x3-next-link-put-back, rt-x3-layout-entry-removed and
co-final-product-8-class-level-design-path-binding-unseen of
``tests/unit/release_tools_breaks.json`` and
``tests/unit/fix_x3_shell_lint_breaks.json``). The cure imports the rule,
never copies it: the page's list through the staging-paths lint's one
reader, the layout through ``tests.tree``, and a missing file is passed
over only promoted and listed -- every other missing file keeps its fault
by the row's id, and each reader still fails when it met no row whose
file stands.

This test plays both judgments on stand-in rows the way the staging-paths
lint's own ``test_a_missing_path_fails_unless_the_page_lists_it`` plays
them: the layout handed in, no repository promoted.

The narrow second pass (co-final-product-521-r2) adds the plays that hold
the cure's own three working parts, each by calling the reader's own test
function under stand-ins the way ``test_co_final_product_337_round.py``
hands the rows lint its scratch table: the rows lint's stood-guard, its
layout read (``_staged_layout``), and the round-5 reader's layout read in
its test's call -- each play green as the cure stands, and red under the
round's row that lays the part aside. The pass also words the round-5
reader's missing-file fault by the page's list, and asserts both wordings
here.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

from tests.lint import test_breaks_rows_stand
from tests.lint.test_breaks_rows_stand import _passed_over, _staged_layout, row_fault
from tests.lint.test_staging_paths import _page_staging_only
from tests.tree import staged
from tests.unit import test_co_final_product_5_round as round5_reader
from tests.unit.test_co_final_product_5_round import _judged_row, _judged_tables

#: The row a stand-in names: a file absent in either layout, listed on the
#: page by the handed-in listing, as the staging-paths lint's own judgment
#: test hands its ghost's listing in -- and one no page lists.
GHOST = "next/tests/unit/a_ghost_of_the_rounds_table.py"
GHOST_LISTING = frozenset({"tests/unit/a_ghost_of_the_rounds_table.py"})
UNLISTED = "next/tests/unit/no_such_round_case_file.py"

#: The page's real list, read through its one reader, and the bullet of
#: the page's own that stands while the tree is staged: a row naming it is
#: judged as today here, and is the pass-over's own case once promoted.
REAL_PAGE_LISTING = _page_staging_only()
REAL_LISTED = "next/tests/unit/release_tools_layout.py"
REAL_MARKER = "# staging-only: the promotion commit deletes this file"

#: A file that stands in either layout: the reader this round's first
#: hunk judges its rows with. Its old text stands exactly once in it.
STANDING_FILE = "next/tests/unit/test_co_final_product_5_round.py"
STANDING_OLD = "def _judged_row(table, row, staging_only, staged_now) -> bool:"


def _row(**over):
    row = {
        "id": "round-stand-in",
        "file": GHOST,
        "old": "a text the promotion deletes",
        "new": "",
        "tests": [],
        "why": "the round's stand-in row",
    }
    row.update(over)
    return row


def _write_table(path: Path, rows: list[dict]) -> Path:
    path.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    return path


def test_round5_reader_passes_a_listed_file_over_only_once_promoted(tmp_path):
    """The round-5 reader, the layout handed in: a row whose file is absent
    and on the deletions page is passed over once promoted and faults
    staged; a row whose file is absent and off the page faults in either
    layout, by the row's id; a row whose file stands is judged as today;
    and a table whose every row was passed over is a fault still -- the
    reader is no reader that judged nothing."""
    assert "tests/unit/release_tools_layout.py" in REAL_PAGE_LISTING, sorted(
        REAL_PAGE_LISTING
    )
    table = tmp_path / "stand_in_breaks.json"

    # absent and listed, once promoted: passed over
    row = _row()
    assert _judged_row(table, row, GHOST_LISTING, False) is False

    # the same absence staged: a fault, by the row's id
    with pytest.raises(AssertionError) as raised:
        _judged_row(table, row, GHOST_LISTING, True)
    assert "round-stand-in" in str(raised.value), raised.value

    # absent and not on the page's list: a fault by the row's id, either
    # layout
    stray = _row(id="round-stray", file=UNLISTED)
    for staged_now in (True, False):
        with pytest.raises(AssertionError) as raised:
            _judged_row(table, stray, REAL_PAGE_LISTING, staged_now)
        assert "round-stray" in str(raised.value), raised.value

    # the page's real bullet, judged as today where it stands (the tree
    # staged) and passed over where the promotion deleted it
    real = _row(
        id="round-real", file=REAL_LISTED, old=REAL_MARKER,
        tests=["tests/lint/test_staging_paths.py::test_the_breaks_table_holds"],
        why="the page's own bullet, judged",
    )
    assert _judged_row(table, real, REAL_PAGE_LISTING, staged()) is staged()

    # a row whose file stands is judged as today: the old standing exactly
    # once in it, with a tests list and a why, is held; a text standing
    # more than once is the fault it always was
    held = _row(
        id="round-held", file=STANDING_FILE, old=STANDING_OLD,
        tests=["tests/lint/test_staging_paths.py::test_the_breaks_table_holds"],
        why="the judged stand-in",
    )
    assert _judged_row(table, held, GHOST_LISTING, staged()) is True
    doubled = _row(
        id="round-twice", file=STANDING_FILE, old="ORCH-603",
        tests=[], why="",
    )
    with pytest.raises(AssertionError) as raised:
        _judged_row(table, doubled, GHOST_LISTING, staged())
    assert "round-twice" in str(raised.value), raised.value

    # the stood-guard, played on stand-in tables: every row passed over is
    # the table's fault still; with one row whose file stands it is not
    ghosts = _write_table(
        tmp_path / "all_ghost_breaks.json",
        [_row(), _row(id="round-stand-in-too")],
    )
    assert _judged_tables((ghosts,), GHOST_LISTING, False) == [
        f"{ghosts.name}: not one row's file stood"
    ]
    mixed = _write_table(
        tmp_path / "one_stood_breaks.json",
        [_row(id="round-ghost"), held],
    )
    assert _judged_tables((mixed,), GHOST_LISTING, False) == []


def test_rows_lint_passes_a_listed_file_over_only_once_promoted(tmp_path):
    """The rows lint, the layout handed in: the same judgment through
    ``row_fault`` -- a listed missing file passes once promoted and faults
    staged, an unlisted missing file faults in either layout by the row's
    id, a standing row is judged as today -- and the handed-in answers are
    the landed reads' answers on the tree as it stands."""
    table = tmp_path / "stand_in_breaks.json"

    # absent and listed, once promoted: passed over; staged: the fault
    row = _row()
    assert row_fault(table, row, GHOST_LISTING, False) is None
    gone = row_fault(table, row, GHOST_LISTING, True)
    assert gone is not None and "missing" in gone, gone
    assert "round-stand-in" in gone, gone

    # absent and not on the page's list: the fault, either layout
    stray = _row(id="round-stray", file=UNLISTED)
    for staged_now in (True, False):
        fault = row_fault(table, stray, REAL_PAGE_LISTING, staged_now)
        assert fault is not None and "round-stray" in fault, fault

    # a row whose file stands is judged as today: held when the old stands
    # exactly once, named when it stands twice
    target = tmp_path / "target.py"
    target.write_text("once only\nonce only\n", encoding="utf-8")
    held = _row(
        id="round-held", file=str(target), old="once only\nonce only\n",
        new="once only\n",
    )
    assert row_fault(table, held, GHOST_LISTING, False) is None
    twice = _row(
        id="round-twice", file=str(target), old="once only\n",
        new="once only\n",
    )
    doubled = row_fault(table, twice, GHOST_LISTING, False)
    assert doubled is not None and "2 times" in doubled, doubled

    # the pass-over's own pieces, played directly: the landed reads on the
    # tree as it stands answer as the handed-in layout answers, and the
    # page's real bullet is passed over exactly once the tree is promoted
    page, tree_staged = _staged_layout()
    assert "tests/unit/release_tools_layout.py" in page, sorted(page)
    assert _passed_over(REAL_LISTED, page, False) is True
    assert _passed_over(REAL_LISTED, page, True) is False
    assert _passed_over(GHOST, GHOST_LISTING, False) is True
    assert _passed_over(GHOST, GHOST_LISTING, True) is False
    assert _passed_over(UNLISTED, GHOST_LISTING, False) is False
    assert _passed_over(UNLISTED, GHOST_LISTING, True) is False
    assert _passed_over(REAL_LISTED, None, None) is (not tree_staged)
    assert row_fault(table, stray, None, None) == (
        row_fault(table, stray, page, tree_staged)
    )


def _standing_row_for_lint(tmp_path: Path) -> dict:
    """A row the rows lint's walk counts as stood: a scratch file of its
    own whose ``old`` stands once in it."""
    target = tmp_path / "standing_target.py"
    target.write_text("once only\nonce only\n", encoding="utf-8")
    return {
        "id": "round-stood",
        "file": str(target),
        "old": "once only\nonce only\n",
        "new": "once only\n",
        "tests": [],
        "why": "",
    }


def _fault_words(raised) -> str:
    """The wording of the round-5 reader's fault: the last part of the
    tuple the judgment asserts with (its first two parts name the table
    and the row). Under pytest's rewritten assert the tuple reaches the
    test as its printed string, the words last inside it; either way they
    are read back whole."""
    (parts,) = raised.value.args
    if not isinstance(parts, str):
        return parts[2]
    return ast.literal_eval(parts.partition("\n")[0])[2]


def test_the_rows_lints_stood_guard_stands(tmp_path, monkeypatch):
    """The rows lint's stood-guard, played where it stands: with
    ``_tables`` stood in by a table whose every row is a listed ghost and
    ``_staged_layout`` by a promoted layout that lists the ghost, the
    lint's own test function raises the guard's words -- take the guard
    line out (the round's row cofp521-lint-stood-guard-taken-out) and the
    play goes quiet. With one row more whose file stands it raises
    nothing."""
    all_ghosts = _write_table(tmp_path / "all_ghost_breaks.json", [_row()])
    mixed = _write_table(
        tmp_path / "one_stood_breaks.json",
        [_row(), _standing_row_for_lint(tmp_path)],
    )
    monkeypatch.setattr(
        test_breaks_rows_stand, "_tables", lambda: [all_ghosts]
    )
    monkeypatch.setattr(
        test_breaks_rows_stand,
        "_staged_layout",
        lambda: (GHOST_LISTING, False),
    )
    with pytest.raises(AssertionError) as raised:
        test_breaks_rows_stand.test_every_row_of_every_table_stands_once()
    message = str(raised.value)
    assert "not one row's file stood" in message, message

    monkeypatch.setattr(test_breaks_rows_stand, "_tables", lambda: [mixed])
    test_breaks_rows_stand.test_every_row_of_every_table_stands_once()


def test_the_rows_lints_layout_read_equals_the_landed_reads(
    tmp_path, monkeypatch
):
    """The rows lint's layout read: ``_staged_layout`` answers the two
    landed reads called on their own; and the lint's own test function
    played through ``_staged_layout``'s own body -- the two landed reads
    as the lint's module binds them stood in by a staged layout that
    lists the ghost, a table of one listed ghost and one standing row --
    raises by the ghost row's id, and stood in promoted it raises
    nothing. The one cached answer is dropped before the play and again
    after it, in a ``finally``. Under the round's row
    cofp521-lint-layout-read-never-staged the read laid as never staged
    turns both the equality and the play red."""
    table = _write_table(
        tmp_path / "mixed_breaks.json",
        [_row(), _standing_row_for_lint(tmp_path)],
    )
    assert _staged_layout() == (frozenset(_page_staging_only()), staged())
    monkeypatch.setattr(test_breaks_rows_stand, "_tables", lambda: [table])
    monkeypatch.setattr(test_breaks_rows_stand, "staged", lambda: True)
    monkeypatch.setattr(
        test_breaks_rows_stand,
        "_page_staging_only",
        lambda: set(GHOST_LISTING),
    )
    test_breaks_rows_stand._staged_layout.cache_clear()
    try:
        with pytest.raises(AssertionError) as raised:
            test_breaks_rows_stand.test_every_row_of_every_table_stands_once()
        message = str(raised.value)
        assert "round-stand-in" in message, message
        monkeypatch.setattr(test_breaks_rows_stand, "staged", lambda: False)
        test_breaks_rows_stand._staged_layout.cache_clear()
        test_breaks_rows_stand.test_every_row_of_every_table_stands_once()
    finally:
        monkeypatch.undo()
        test_breaks_rows_stand._staged_layout.cache_clear()
    assert _staged_layout() == (frozenset(_page_staging_only()), staged())


def test_the_round5_readers_call_judges_by_the_landed_reads(
    tmp_path, monkeypatch
):
    """The round-5 reader's layout read, played where it stands: with
    ``_ROUND_TABLES`` stood in by a table of one listed ghost and one
    standing row, and the two landed reads as the round-5 module binds
    them stood in by a staged layout that lists the ghost, the reader's
    own test function raises by the ghost row's id, through the wording
    the listed cell of the missing-file fault carries; stood in promoted,
    it raises nothing; an all-ghost table promoted raises the reader's
    guard words. Under the round's row cofp521-round5-call-never-staged
    the call laid as never staged turns the staged play red."""
    held = _row(
        id="round-held", file=STANDING_FILE, old=STANDING_OLD,
        tests=["tests/lint/test_staging_paths.py::test_the_breaks_table_holds"],
        why="the judged stand-in",
    )
    mixed = _write_table(
        tmp_path / "mixed_breaks.json", [_row(), held]
    )
    all_ghosts = _write_table(tmp_path / "all_ghost_breaks.json", [_row()])
    monkeypatch.setattr(round5_reader, "_ROUND_TABLES", (mixed,))
    monkeypatch.setattr(round5_reader, "staged", lambda: True)
    monkeypatch.setattr(
        round5_reader, "_page_staging_only", lambda: set(GHOST_LISTING)
    )
    with pytest.raises(AssertionError) as raised:
        round5_reader.test_every_row_of_the_rounds_tables_stands_exactly_once()
    message = str(raised.value)
    assert "round-stand-in" in message, message
    assert "the file is missing while the tree is staged" in message, message
    assert "passed over only once the tree is promoted" in message, message

    monkeypatch.setattr(round5_reader, "staged", lambda: False)
    round5_reader.test_every_row_of_the_rounds_tables_stands_exactly_once()

    monkeypatch.setattr(round5_reader, "_ROUND_TABLES", (all_ghosts,))
    with pytest.raises(AssertionError) as raised:
        round5_reader.test_every_row_of_the_rounds_tables_stands_exactly_once()
    message = str(raised.value)
    assert "not one row's file stood" in message, message


def test_an_unlisted_ghost_faults_in_both_readers(tmp_path, monkeypatch):
    """The other missing file, in both readers: an unlisted ghost raises
    by its row's id under either stood-in layout -- the pass-over is the
    deletions page's list's, never every missing file's."""
    stray_table = _write_table(
        tmp_path / "stray_breaks.json",
        [_row(id="round-stray", file=UNLISTED)],
    )
    monkeypatch.setattr(
        test_breaks_rows_stand, "_tables", lambda: [stray_table]
    )
    for stood_now in (True, False):
        monkeypatch.setattr(
            test_breaks_rows_stand,
            "_staged_layout",
            lambda stood_now=stood_now: (GHOST_LISTING, stood_now),
        )
        with pytest.raises(AssertionError) as raised:
            test_breaks_rows_stand.test_every_row_of_every_table_stands_once()
        message = str(raised.value)
        assert "round-stray" in message, message
    monkeypatch.undo()

    monkeypatch.setattr(round5_reader, "_ROUND_TABLES", (stray_table,))
    monkeypatch.setattr(
        round5_reader, "_page_staging_only", lambda: set(REAL_PAGE_LISTING)
    )
    for stood_now in (True, False):
        monkeypatch.setattr(
            round5_reader, "staged", lambda stood_now=stood_now: stood_now
        )
        with pytest.raises(AssertionError) as raised:
            round5_reader.test_every_row_of_the_rounds_tables_stands_exactly_once()
        message = str(raised.value)
        assert "round-stray" in message, message


def test_the_missing_file_fault_names_the_listed_case(tmp_path):
    """The round-5 reader's missing-file fault, worded by the page's list:
    on the listed stand-in row under the handed-in staged layout the fault
    says that the file is missing while the tree is staged, that the
    deletions page lists it among the staging-only files, and that such a
    file is passed over only once the tree is promoted -- and ``is not one
    of`` stands nowhere in it; on the unlisted stand-in row, staged and
    promoted alike, the text of `since` stands byte for byte."""
    table = tmp_path / "stand_in_breaks.json"
    with pytest.raises(AssertionError) as raised:
        _judged_row(table, _row(), GHOST_LISTING, True)
    words = _fault_words(raised)
    assert "the file is missing while the tree is staged" in words, words
    assert (
        "the deletions page lists it among the staging-only files" in words
    ), words
    assert "passed over only once the tree is promoted" in words, words
    assert "is not one of" not in words, words

    stray = _row(id="round-stray", file=UNLISTED)
    for stood_now in (True, False):
        with pytest.raises(AssertionError) as raised:
            _judged_row(table, stray, REAL_PAGE_LISTING, stood_now)
        assert _fault_words(raised) == (
            "the file is missing and is not one of the deletions page's "
            "staging-only files"
        ), raised.value
