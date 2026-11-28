"""OBS-2: observe's log facade reads the event log through the core's public
`days` and `read`. Runs when observe is stacked above hook-core."""

from __future__ import annotations

import pytest

from vsdd.events import EventLog

pytest.importorskip("vsdd.observe")


def test_observe_log_reads_through_the_core(tmp_path):
    """`OV.log.days(directory)` and `OV.log.read(directory)` answer what the
    core's `EventLog` answers for the same directory — the facade's promised
    signatures (wave-1/observe.md 3.2), with no `PROJECT` patching
    (WR-hook-core-6)."""
    from vsdd.observe import log as observe_log

    log = EventLog(tmp_path, "sess_observe")
    log.log("rule.error", "error", rule="r", error="e")

    assert observe_log.days(tmp_path) == EventLog(tmp_path, "s").days()
    observed = observe_log.read(tmp_path).events
    core = EventLog(tmp_path, "s").read()
    assert [item["type"] for item in observed] == [item["type"] for item in core]
    assert [item["type"] for item in observed] == ["rule.error"]
