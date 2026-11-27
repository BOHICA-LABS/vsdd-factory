"""The worked examples of plan 7.1 (test ``queries::test_worked``, T3).

The corpus is fixed: session ``s1`` with ``rule.block``
``tests-first``/``no_red_evidence`` three times and ``merge-guard``/
``bare_merge`` once; ``rule.would_block`` twice; ``rule.advise`` once;
``rule.error``; ``rule.timeout``; a launcher line; one line that is no
object. Pairing and percentile rows are checked against the plan's numbers.
"""

from __future__ import annotations

from datetime import date

import pytest

from vsdd.observe import log as obslog
from vsdd.observe import queries

from .test_observe_support import write_event

DAY = date(2026, 11, 25)


def build_corpus(directory, day=DAY):
    """7.1's log: ten events and one skipped line, written into ``directory``
    on ``day``; the counts do not move with the date."""
    for _ in range(3):
        write_event(directory, day, "rule.block", "block", session_id="s1",
                    rule="tests-first", code="no_red_evidence")
    write_event(directory, day, "rule.block", "block", session_id="s1",
                rule="merge-guard", code="bare_merge")
    for _ in range(2):
        write_event(directory, day, "rule.would_block", "warn", session_id="s1",
                    rule="tests-first", code="no_red_evidence")
    write_event(directory, day, "rule.advise", "info", session_id="s1",
                rule="purity-advice", code="impure")
    write_event(directory, day, "rule.error", "error", session_id="s1", rule="step-results")
    write_event(directory, day, "rule.timeout", "error", session_id="s1", rule="tests-first")
    write_event(directory, day, "runner.disabled", "error", session_id=None, code="exit_0", mode="hook")
    (directory / f"{day}.jsonl").open("a").write('{"v": 2}\n')  # no object of the schema: skipped
    return obslog.read(directory)


def pair_events(*specs):
    """Synthetic agent lines for the pairing rows: ``(kind, stamp, key)``."""
    events = []
    for kind, stamp, agent_id in specs:
        events.append({
            "ts": stamp,
            "type": kind,
            "severity": "info",
            "session_id": "s1",
            "agent_type": "vsdd-factory:implementer" if agent_id == "a1" else "vsdd-factory:devops",
            "agent_id": agent_id,
        })
    return events


def test_worked_stats(tmp_path, sample_log):
    stats = queries.stats(sample_log)
    assert stats["blocks"] == 4
    assert stats["would_blocks"] == 2
    assert stats["advice"] == 1
    assert stats["errors"] == 2  # rule.error + rule.timeout
    assert stats["codes"] == 3
    assert stats["rules"] == 4
    assert stats["first"] == "2026-11-25" and stats["last"] == "2026-11-25"
    # the reader's own counts arrive through the Log, not stats
    assert len(sample_log.events) == 10 and sample_log.skipped == 1


def test_worked_top(sample_log):
    out = queries.top(sample_log, limit=1)
    assert out["codes"] == [{"count": 3, "code": "no_red_evidence", "rule": "tests-first"}]
    assert out["rules"] == [{"count": 3, "rule": "tests-first"}]


def test_worked_pairing(sample_log):
    # Key K: start 0 s, stop 10
    rows, unmatched, open_rows = queries.pair(pair_events(
        ("agent.start", "2026-11-25T00:00:00.000Z", "a1"),
        ("agent.stop", "2026-11-25T00:00:10.000Z", "a1"),
    ))
    assert len(rows) == 1 and rows[0]["seconds"] == 10.0 and rows[0]["start"].endswith("00:00.000Z")
    assert not unmatched and not open_rows

    # start 0, start 5, stop 7, stop 20: 2.0 (from 5) and 20.0 (from 0)
    rows, _, _ = queries.pair(pair_events(
        ("agent.start", "2026-11-25T00:00:00.000Z", "a1"),
        ("agent.start", "2026-11-25T00:00:05.000Z", "a1"),
        ("agent.stop", "2026-11-25T00:00:07.000Z", "a1"),
        ("agent.stop", "2026-11-25T00:00:20.000Z", "a1"),
    ))
    assert [row["seconds"] for row in rows] == [2.0, 20.0]

    # stop 1 with no start; a later start; another agent's start: unmatched 1, two open
    rows, unmatched, open_rows = queries.pair(pair_events(
        ("agent.stop", "2026-11-25T00:00:01.000Z", "a1"),
        ("agent.start", "2026-11-25T00:00:02.000Z", "a1"),
        ("agent.start", "2026-11-25T00:00:00.000Z", "b2"),
    ))
    assert rows == [] and unmatched == 1 and len(open_rows) == 2

    # 09:31:12.512 -> 09:31:14.001 is 1.489
    rows, _, _ = queries.pair(pair_events(
        ("agent.start", "2026-11-25T09:31:12.512Z", "a1"),
        ("agent.stop", "2026-11-25T09:31:14.001Z", "a1"),
    ))
    assert rows[0]["seconds"] == 1.489


def test_worked_percentile(sample_log):
    assert [queries.percentile([5], p) for p in (50, 90, 99)] == [5, 5, 5]
    assert [queries.percentile([10, 20], p) for p in (50, 90, 99)] == [10, 10, 10]
    assert [queries.percentile(list(range(1, 11)), p) for p in (50, 90, 99)] == [5, 9, 9]
    assert [queries.percentile(list(range(0, 101)), p) for p in (50, 90, 99)] == [50, 90, 99]
    out = queries.summary(sample_log_for_two_agents())
    row = out["rows"][0]
    assert row["n"] == 2 and row["mean"] == 15.0


def sample_log_for_two_agents():
    def line(kind, stamp, agent_id):
        return {
            "ts": stamp,
            "type": kind,
            "severity": "info",
            "session_id": "s1",
            "agent_type": "vsdd-factory:implementer",
            "agent_id": agent_id,
        }

    events = [
        line("agent.start", "2026-11-25T00:00:10.000Z", "a1"),
        line("agent.stop", "2026-11-25T00:00:20.000Z", "a1"),
        line("agent.start", "2026-11-25T00:00:00.000Z", "b2"),
        line("agent.stop", "2026-11-25T00:00:20.000Z", "b2"),
    ]
    return obslog.Log(directory=None, present=True, files=1, events=tuple(events), skipped=0)



def test_error_codes_are_no_block_codes(tmp_path):
    """WR-observe-5 (D3): ``codes`` is the distinct count over ``rule.block``,
    ``rule.would_block`` and ``rule.advise``. The runner logs ``rule.error``
    with a code of its own; it joins ``errors``, not ``codes``."""
    directory = tmp_path / "events"
    build_corpus(directory)
    write_event(directory, DAY, "rule.error", "error", session_id="s1",
                rule="runner", code="runner_bad_input")
    stats = queries.stats(obslog.read(directory))
    assert stats["codes"] == 3
    assert stats["errors"] == 3  # the corpus's two, plus this one


@pytest.fixture
def sample_log(tmp_path):
    return build_corpus(tmp_path / "events")
