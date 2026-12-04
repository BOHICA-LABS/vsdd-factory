"""The round co-tests-late-b's own holdings: every row of a table of
breaks that this round added stands in its table, and its ``old`` stands
exactly once in the file the row names; and the green gate's helper
recalls while its answer reads ``pending`` (WR-release-F1-2)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

NEXT = Path(__file__).resolve().parents[2]

#: The rows this round added, by table (the path of the table relative to
#: ``next/``); each row's ``old`` must stand exactly once in the file the
#: row names. The row the round retargeted (proof-count-compared-with-
#: all-shells, whose ``old`` moved to the proof test's one count line) is
#: judged beside them.
ADDED_ROWS = {
    "tests/unit/co_e2e_breaks.json": (
        "proof-count-compared-with-all-shells",
        "holdout-unmeasured-names-every-walled-type",
    ),
    "tests/unit/co_tests_late_b_breaks.json": (
        "lint-membership-assertion-back-on-an-environment",
        "held-close-rewrites-nothing",
        "spike-checkpoint-row-dropped",
        "green-answered-once",
        "double-state-membership-back-on-plain-env",
        "held-checkpoint-writes-into-the-closure",
        "spawn-child-pycache-prefix-line-dropped",
    ),
    "tests/unit/linux_reds_breaks.json": (
        "ORCH-179-span-lock",
    ),
    "tests/unit/spawn_bytecode_breaks.json": (
        "confirm-inner-test-unarmed",
        "confirm-variable-only-under-dash-B",
    ),
}


@pytest.mark.parametrize("row_id", ADDED_ROWS["tests/unit/co_e2e_breaks.json"])
def test_co_e2e_break_rows_stand_once(row_id):
    _row_stands_once("tests/unit/co_e2e_breaks.json", row_id)


@pytest.mark.parametrize(
    "row_id", ADDED_ROWS["tests/unit/co_tests_late_b_breaks.json"])
def test_co_tests_late_b_break_rows_stand_once(row_id):
    _row_stands_once("tests/unit/co_tests_late_b_breaks.json", row_id)


@pytest.mark.parametrize(
    "row_id", ADDED_ROWS["tests/unit/linux_reds_breaks.json"])
def test_linux_reds_break_rows_stand_once(row_id):
    _row_stands_once("tests/unit/linux_reds_breaks.json", row_id)


@pytest.mark.parametrize(
    "row_id", ADDED_ROWS["tests/unit/spawn_bytecode_breaks.json"])
def test_spawn_bytecode_break_rows_stand_once(row_id):
    _row_stands_once("tests/unit/spawn_bytecode_breaks.json", row_id)


def _row_stands_once(table: str, row_id: str) -> None:
    rows = json.loads((NEXT / table).read_text(encoding="utf-8"))
    row = next(row for row in rows if row["id"] == row_id)
    target = NEXT.parent / row["file"]  # the repository root: rows name
    # their file from there ("next/tests/..."), the tables sit under next/
    text = target.read_text(encoding="utf-8")
    assert text.count(row["old"]) == 1, (
        f"{row_id}: the row's `old` stands {text.count(row['old'])} times "
        f"in {row['file']} -- it must stand exactly once for the breaks "
        "tool to apply it"
    )


def test_green_recalls_while_pending(monkeypatch):
    """WR-release-F1-2: the helper ``green`` of test_baseline_green calls
    the gate again while its answer reads ``pending`` (the way release's
    ``_finished`` does), so the six tests that read the answer's fields
    meet the final answer and not a KeyError. Here the gate call is stood
    in for: a first answer that is pending, a second that is final. With
    the recall loop taken out (the row green-answered-once of
    co_tests_late_b_breaks.json) the helper returns the first answer, and
    the final read raises the KeyError the entry names."""
    from tests.unit import test_baseline_green as module

    answers = iter([
        (0, {"ok": True, "state": "pending"}, ""),
        (0, {"ok": True, "state": "done", "passed": True, "metrics": {}}, ""),
    ])
    calls = []

    def stand_in(root, *args, **kwargs):
        calls.append((root, args, kwargs))
        return next(answers)

    monkeypatch.setattr(module, "run_gate", stand_in)
    code, answer, err = module.green("root", "run", {})
    assert len(calls) == 2, calls  # recalled once, past the pending answer
    assert code == 0 and err == ""
    assert answer["passed"] is True, answer  # the KeyError with the loop out
