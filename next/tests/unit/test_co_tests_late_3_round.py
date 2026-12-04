"""The late close-out round ``co-tests-late-3`` (2026-12-04): the guard of
its own table of breaks.

Each entry of the round that owes a break names a row of
``co_tests_late_3_breaks.json``, the round's own table. A row's ``file`` is
read from the tree's own root — the folder that holds ``tests/``, `plugins/`
and ``tools/`` — with the ``next/`` the row carries cut off, so the guard
stands in the staged layout and the promoted one alike. The rule of the
round's guards (ci-tool-path-r2-C1-1) holds here too: a guard fails only
when the round's regression is back — a row's ``old`` put back, its text
drifting — and it passes when an owner reshapes or removes its own line.

One test walks that table and holds every row's shape, and that each row's
``old`` stands exactly once in its file — whichever unit holds the file, as
the round's ruling (6) gives. So a row whose ``old`` an owner has since
rewritten is no dead break that passes in silence: this guard goes red, and
the row is re-pointed or dropped. (The older table of the ci-tool-path round
keeps the milder at-most rule for other units' files, ORCH-69; this table is
the round's own, ruled to exactly-once.) No count of the table is asserted."""

from __future__ import annotations

import importlib.util
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TREE = HERE.parents[1]  # the tree's own root: next/ while staged, the repository's root once promoted
STAGED = "next/"  # every row names its file the way the staged repository sees it
TABLE = HERE / "co_tests_late_3_breaks.json"


def test_the_tables_rows_stand_in_their_files():
    """Every row of the round's table is shaped for run_breaks.py — ids once
    each, old and new differing, tests and why named — and its ``old`` stands
    exactly once in its file, whichever unit holds the file (the round's
    ruling (6)): a missing file or a count other than 1 is a stranger."""
    table = json.loads(TABLE.read_text(encoding="utf-8"))
    assert isinstance(table, list) and table  # the round's breaks, however many
    seen = set()
    strangers = []
    for row in table:
        if row["id"] in seen:
            strangers.append(f'{row["id"]}: two breaks are named {row["id"]}')
        seen.add(row["id"])
        if row["old"] == row["new"]:
            strangers.append(f'{row["id"]}: old and new are the same text')
        if not row["tests"] or not row["why"]:
            strangers.append(f'{row["id"]}: the row names no test or no why')
        if not row["file"].startswith(STAGED):
            strangers.append(
                f'{row["id"]}: {row["file"]} is a stranger:'
                f" a row names its file under {STAGED}"
            )
            continue
        path = TREE / row["file"][len(STAGED):]
        if not path.exists():
            strangers.append(f'{row["id"]}: {row["file"]} is gone')
            continue
        count = path.read_text(encoding="utf-8").count(row["old"])
        if count != 1:
            strangers.append(
                f'{row["id"]}: the old text stands {count} times '
                f'in {row["file"]}, not once'
            )
    assert not strangers, "the round's table of breaks drifted:\n" + "\n".join(strangers)


def test_co_check_bound_module_collects_promoted(tmp_path):
    """The promotion's hold on the co-check-bound module: copied two folders
    deep into a stand-in tree with no staging folder beside it, the module
    still loads — its module-level root names the tree it stands in, the
    folder that holds tests/, plugins/ and tools/ — and its NEXT is that
    root. With the pre-round staging pair back (WORKTREE = ...parents[3],
    NEXT = WORKTREE / "next") the load raises FileNotFoundError, so the pair
    cannot come back unnoticed."""
    tree = tmp_path / "tree"
    for rel in (
        "tests/unit/test_co_check_bound_1.py",
        "tests/unit/co_check_bound_breaks.json",
        "tools/check.py",
    ):
        target = tree / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(TREE / rel, target)
    assert not list(tmp_path.glob("**/next")), "the stand-in holds a staging folder"
    name = "co_check_bound_promotion_probe"
    module_path = tree / "tests" / "unit" / "test_co_check_bound_1.py"
    spec = importlib.util.spec_from_file_location(name, module_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        sys.modules.pop(name, None)
    assert module.NEXT == tree, module.NEXT
