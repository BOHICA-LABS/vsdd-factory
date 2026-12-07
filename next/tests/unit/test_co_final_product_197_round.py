"""Round co-final-product-197 (ORCH-993, arm (b)): what the store keeps about
the order of ``runs_list`` — both records of a tie of equal ``start`` are read
back, none dropped, and runs of different ``start`` read by ``start``. Within
one whole-second stamp the order is not defined: the stamp is whole seconds
(state/store.py::now) and the run id's last two characters are random, so no
order is pinned inside a tie, and no test here leans on the cost of an open
against the file system's clock."""

from __future__ import annotations

import pytest

from .state_fixtures import make_project
from vsdd.state import runs
from vsdd.state.store import StoreCorrupt

SAME_SECOND = "2026-12-07T01:00:00Z"
TIE_SECOND = "2026-12-07T01:00:10Z"


def test_runs_of_equal_start_are_all_read(tmp_path):
    """Twenty pairs of runs whose ``start`` is one whole-second stamp: both
    members of every pair come back from ``runs_list`` (ORCH-993). The order
    inside a pair is pinned by no assertion — within one second it is not a
    fact of the store, on a fast disk no less than a slow one; that neither
    record of the tie is lost holds everywhere. Twenty pairs, since the id's
    random suffix is the only thing a tie turns on: a variant that drops one
    record of a tie fails every round."""
    for round_no in range(20):
        root = make_project(tmp_path / f"pair-{round_no:02d}")
        first = runs.run_open(root, workflow="survey", cycle="product-1",
                              session="sess-1", now=SAME_SECOND)
        second = runs.run_open(root, workflow="survey", cycle="product-1",
                               session="sess-2", now=SAME_SECOND)
        assert first["start"] == second["start"] == SAME_SECOND
        read = [record["id"] for record in runs.runs_list(root)]
        assert sorted(read) == sorted([first["id"], second["id"]]), \
            f"round {round_no}: {read}"


def test_runs_of_different_start_read_by_start(tmp_path):
    """Runs of different ``start`` read back by ``start``, oldest first,
    whichever order they were opened in; a tie of equal ``start`` keeps
    both its records, in no order this test pins."""
    root = make_project(tmp_path / "order")
    late = runs.run_open(root, workflow="survey", cycle="product-1",
                         session="sess-late", now="2026-12-07T01:00:05Z")
    early = runs.run_open(root, workflow="survey", cycle="product-1",
                          session="sess-early", now="2026-12-07T01:00:00Z")
    tie_a = runs.run_open(root, workflow="survey", cycle="product-1",
                          session="sess-a", now=TIE_SECOND)
    tie_b = runs.run_open(root, workflow="survey", cycle="product-1",
                          session="sess-b", now=TIE_SECOND)
    read = [record["id"] for record in runs.runs_list(root)]
    assert read[:2] == [early["id"], late["id"]]
    assert sorted(read[2:]) == sorted([tie_a["id"], tie_b["id"]])


def test_a_damaged_run_record_raises(tmp_path):
    """A run directory's own damaged record makes ``runs_list`` raise
    (``StoreCorrupt``), as the read's own fault always has — nothing is
    silently dropped (ORCH-993 round 2, co-final-product-197-C1-3: the
    round-1 write-time arm whose ``except OSError`` hid faults is gone,
    and a fault of the read or the stat rises)."""
    root = make_project(tmp_path / "damaged")
    run = runs.run_open(root, workflow="survey", cycle="product-1",
                        session="sess-1", now=SAME_SECOND)
    path = runs.run_path(root, run["id"])
    path.write_text("{ not json", encoding="utf-8")
    with pytest.raises(StoreCorrupt):
        runs.runs_list(root)
