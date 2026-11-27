"""The log reader across days (plan 7.2, T1 and T2; commands/events.md 3.2).

T1 ``log::test_roundtrip``, ``test_days``: lines of the real ``EventLog.log``
come back; ``days`` is today's. T2 ``log::test_cases``: 5.1 a and c, and
7.1's window rows.
"""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from vsdd.events import EventLog
from vsdd.observe import log as obslog

from .test_observe_support import write_event, write_non_json_line

DAY = date(2026, 11, 25)


def test_roundtrip(tmp_path):
    """T1: lines the real writer built come back whole, in time order."""
    directory = tmp_path / "events"
    log = EventLog(directory, "s1")
    for index in range(3):
        log.log("rule.block", "block", rule="tests-first", code="no_red_evidence", id=f"b-{index}")
    log.log("agent.start", "info", agent_type="vsdd-factory:implementer", agent_id="a1", cwd="/x")
    # the reader the queries use sees all four, keys intact
    read = obslog.read(directory)
    assert read.present and read.files == 1 and read.skipped == 0
    assert len(read.events) == 4
    assert read.events[0]["type"] == "rule.block"
    assert read.events[0]["rule"] == "tests-first"
    assert read.events[3]["agent_id"] == "a1"
    assert [event["id"] for event in read.events[:3]] == ["b-0", "b-1", "b-2"]


def test_days(tmp_path):
    """T1: ``days`` is today's date files, ascending, ISO stems only."""
    directory = tmp_path / "events"
    write_event(directory, DAY, "rule.block", "block", rule="r", code="c")
    write_event(directory, DAY - timedelta(days=2), "rule.advise", "info", rule="r")
    (directory / "not-a-day.jsonl").write_text("{}\n", encoding="utf-8")
    (directory / "notes.txt").write_text("x", encoding="utf-8")
    assert obslog.days(directory) == [DAY - timedelta(days=2), DAY]
    assert obslog.read(directory).files == 2


def test_cases_absent_and_skipped(tmp_path):
    """5.1 a: no directory is ``present: false`` and zeros; 5.1 c: a line
    that fails the schema or the timestamp is counted, one that is no JSON
    is dropped uncounted."""
    absent = tmp_path / "nope"
    read = obslog.read(absent)
    assert read.present is False and read.files == 0 and read.events == () and read.skipped == 0
    assert obslog.days(absent) == []

    directory = tmp_path / "events"
    write_event(directory, DAY, "rule.block", "block", rule="r", code="c")
    # JSON but no object
    (directory / f"{DAY}.jsonl").open("a").write("[1,2,3]\n")
    # an object that fails the schema
    (directory / f"{DAY}.jsonl").open("a").write('{"v": 2}\n')
    # an object with no parseable ts
    (directory / f"{DAY}.jsonl").open("a").write(
        '{"v":1,"ts":"not-a-time","type":"rule.block","severity":"block",'
        '"session_id":"s"}\n'
    )
    # not JSON at all: dropped, uncounted
    write_non_json_line(directory, DAY, "this is not json")
    read = obslog.read(directory)
    assert read.skipped == 3  # no-object, schema, bad ts; the non-JSON line is uncounted
    assert len(read.events) == 1


def test_cases_unreadable_raises(tmp_path):
    """5.1 b at the reader: a file that is not UTF-8 raises
    ``LogUnreadable`` with the path."""
    directory = tmp_path / "events"
    directory.mkdir()
    (directory / f"{DAY}.jsonl").write_bytes(b'\xff\xfe not utf-8\n')
    with pytest.raises(obslog.LogUnreadable) as excinfo:
        obslog.read(directory)
    assert excinfo.value.path.name == f"{DAY}.jsonl"


def test_unicode_line_breaks_are_event_characters(tmp_path):
    """WR-observe-1: the reader splits on ``\\n`` only. U+2028 and U+0085
    are characters of an event's value — the writer emits them raw — not
    line breaks; and JSON the parser cannot take (a 5000-digit number, a
    too-deep nest) is dropped uncounted, never an exception."""
    directory = tmp_path / "events"
    log = EventLog(directory, "s1")
    separated = "a\u2028b\u0085c"  # U+2028 LINE SEPARATOR, U+0085 NEL b\u0085c"
    log.log("rule.block", "block", rule="r", code=separated)
    read = obslog.read(directory)
    assert read.present and read.files == 1 and read.skipped == 0
    assert len(read.events) == 1
    assert read.events[0]["code"] == separated

    # a torn or hand-edited line of JSON the parser refuses is not fatal
    with (directory / f"{obslog.days(directory)[0].isoformat()}.jsonl").open("a") as handle:
        handle.write("9" * 5000 + "\n")  # a valid JSON number over the digit limit
        handle.write("[" * 200000 + "]" * 200000 + "\n")  # deeper than the parser recurses
    second = obslog.read(directory)
    assert second.files == 1 and len(second.events) == 1 and second.skipped == 0
    assert second.events[0]["code"] == separated


def test_day_stems_are_extended_iso_dates(tmp_path):
    """WR-observe-14: a basic-form (20261125) or ISO-week (2026W481) stem is
    no daily file — the day neither doubles nor sends a query into a missing
    file."""
    directory = tmp_path / "events"
    write_event(directory, DAY, "rule.block", "block", rule="r", code="c")
    (directory / "20261125.jsonl").write_text('{"v": 2}\n', encoding="utf-8")
    (directory / "2026W481.jsonl").write_text('{"v": 2}\n', encoding="utf-8")
    assert obslog.days(directory) == [DAY]
    read = obslog.read(directory)
    assert read.files == 1 and len(read.events) == 1 and read.skipped == 0


def test_window_rows(tmp_path):
    """7.1's window rows: ``--days 1`` is the last day, ``--days 7`` the week
    ending today, no window every file; ``weekly --end`` is the seven dates
    ending there; a ``range`` includes both ends."""
    directory = tmp_path / "events"
    for offset in range(7):  # 2026-03-03 back to 2026-02-25
        write_event(
            directory, date(2026, 3, 3) - timedelta(days=offset), "rule.block", "block",
            rule=f"r{offset}", code="c",
        )
    earlier = obslog.read(directory, first=date(2026, 2, 25), last=date(2026, 3, 3))
    assert earlier.files == 7
    assert earlier.events[0]["rule"] == "r6"
    one_day = obslog.read(directory, first=date(2026, 3, 3), last=date(2026, 3, 3))
    assert one_day.files == 1 and one_day.events[0]["rule"] == "r0"
    single = obslog.read(directory, first=date(2026, 3, 3), last=date(2026, 3, 3))
    assert single.events[0]["ts"].startswith("2026-03-03")
    wide = obslog.read(directory)
    assert wide.files == 7 and len(wide.events) == 7
    crossing = obslog.read(directory, first=date(2026, 2, 26), last=date(2026, 3, 2))
    assert crossing.files == 5
    # a date before any file and after every file are empty, not errors
    empty = obslog.read(directory, first=date(2026, 1, 1), last=date(2026, 1, 2))
    assert empty.files == 0 and empty.events == ()
