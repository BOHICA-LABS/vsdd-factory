"""The cross test of wf-maintain's row against this unit's removals (plan
widen/wave-5/ORDER.md 6.4; flags-lifecycle.md 4, seams): the checkpoint's
rows after ``decide``, run in their registered order on a maintain project
whose waiting story (an open ``merge.<S>`` decision and an
``awaiting_merge`` closure) opens ``merge.maintain`` and whose due flag
opens ``merge.flag-removeme`` — each listed once, so a row that takes more
than the ``merge.<S>`` rows out of ``ctx.opened`` fails here. Skips until
wf-maintain's row module is on the tree: the promise is
``FR``/``row_maintain.py`` with ``open_batch``, the row it runs after
``decide``."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

pytest.importorskip(
    "vsdd.state.surveys.row_maintain",
    reason="waits for wf-maintain: its row after decide is not on the tree")


def test_removal_listed_once(tmp_path):
    """3 — the real checkpoint rows after decide, in their registered
    order: the waiting story's own decision and the removal question the
    due flag owes, each once in the answer's opened decisions."""
    from tests.unit import flags_jobs_project as F
    from tests.unit.survey_build_project import await_merge
    from tests.unit.test_flags_lifecycle_rm import (
        _due,
        _removal,
        _removal_flag_config,
        _store_sweep,
    )
    from vsdd.state import surveys
    from vsdd.state.decisions import decision_open

    t = F.tree(tmp_path, gate="sweep", records={
        "removeme": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _due(t, "removeme")
    _removal_flag_config(t.root, "human")
    finding = _removal(t)
    _store_sweep(t.root, "run-1", [finding])

    # the waiting story: the enable story the flag's record names, its
    # merge decision open, its closure awaiting the merge
    await_merge(t.root, "c-1", "S-9.02")
    decision_open(t.root, cycle="c-1", kind="merge", subject="S-9.02",
                  packet="# merge.S-9.02\n\nstory S-9.02 waits to merge\n")

    ctx = SimpleNamespace(root=t.root, run_id="run-1", cycle="c-1",
                          errors=[], opened=[], output={},
                          frame=SimpleNamespace(workflow="maintain"))
    # the real checkpoint rows after decide, their registered order: no
    # row is called by hand, so a breach of ORDER 6.4 — a row that takes
    # more than the merge.<S> rows out of ctx.opened — fails here
    for name, fn in surveys.rows_after("checkpoint", "decide"):
        fn(ctx)
    ids = [row.get("id") for row in ctx.opened]
    assert ids.count("merge.maintain") == 1
    assert ids.count("merge.flag-removeme") == 1
    assert ctx.errors == []
