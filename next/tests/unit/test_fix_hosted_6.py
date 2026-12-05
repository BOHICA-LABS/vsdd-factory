"""ORCH-460: the ``survey_build`` section's ``checked`` key carries the time
of the status call it belongs to, not a second reading of the wall clock
(round fix-hosted-6). tr.

The landed test ``test_status_standing_decisions.py::test_no_decision_no_change``
holds three status objects equal whole under one fixed ``now`` and went red
whenever a second turned between its calls: measured in the hosted leg's
shape on 2026-12-04, on the base 43b849ba, 2 of 12 runs red. The section was
the only part of the status object that stamped a key from the clock
directly — every other clock read of the SECTIONS modules (``status_team``,
``status_flags``, ``status_fix``) and of ``status_report``'s own parts is an
age or honours the ``now`` the caller fixed. These cases make the race
certain with a clock that answers a new second at every reading, no waiting.
"""

from __future__ import annotations

import itertools
import os
import time

from tests.unit.test_status_standing_decisions import _mounted

NOW = "2026-12-02T00:00:00Z"


def _moving_gmtime(monkeypatch) -> list:
    """The clock the section reads, made to answer a DIFFERENT second at
    every no-argument reading; a call with an argument answers as before.
    Returns the list of epochs the no-argument readings handed out, in
    order, so a case can compare a stamp with the very reading behind it."""
    import time as time_module

    real = time_module.gmtime
    ticks = itertools.count(1)
    seen: list = []

    def moving(secs=None):
        if secs is not None:
            return real(secs)
        epoch = 1_700_000_000.0 + next(ticks)
        seen.append(epoch)
        return real(epoch)

    monkeypatch.setattr(time_module, "gmtime", moving)
    return seen


def _checked_key(obj: dict) -> str:
    return obj["survey_build"]["checked"]


def test_fixed_now_is_the_checked_key(tmp_path):
    """(1) under a fixed ``now`` the section's key IS that ``now`` — on the
    base it was the clock's own reading (the race of ORCH-460, red there)."""
    from vsdd.state import status_report

    root = _mounted(tmp_path)
    obj = status_report.status(root, now=NOW)
    assert _checked_key(obj) == NOW


def test_two_objects_under_one_now_equal_whole(tmp_path, monkeypatch):
    """(2) the landed test's race made certain: with the clock answering a
    new second at every reading, two status objects taken one after the
    other under one ``now`` are equal whole — red on the base, where
    ``survey_build.checked`` differed at every reading."""
    from vsdd.state import status_report

    _moving_gmtime(monkeypatch)
    root = _mounted(tmp_path)
    obj = status_report.status(root, now=NOW)
    again = status_report.status(root, now=NOW)
    assert again == obj


def test_three_objects_of_the_landed_shape_equal(tmp_path, monkeypatch):
    """(3) the landed test's own three objects — the object, the second
    call, and the base with the decisions part silent — all equal whole
    under one ``now``."""
    from vsdd.state import status_report

    _moving_gmtime(monkeypatch)
    root = _mounted(tmp_path)
    obj = status_report.status(root, now=NOW)
    again = status_report.status(root, now=NOW)

    def silent(_obj, _root, _cycle_id, _problems):
        return None

    monkeypatch.setattr(status_report, "_decisions_part", silent)
    base = status_report.status(root, now=NOW)
    assert again == obj
    assert base == obj


def test_without_now_the_key_is_the_object_time(tmp_path):
    """(4) with no ``now`` given the key equals the object's ``updated``
    and parses as a UTC stamp of whole seconds."""
    from vsdd.state import status_report
    from vsdd.state.store import parse_time

    root = _mounted(tmp_path)
    obj = status_report.status(root)
    checked = _checked_key(obj)
    assert checked == obj["updated"]
    assert time.strptime(checked, "%Y-%m-%dT%H:%M:%SZ")
    assert parse_time(checked) > 0


def test_checked_function_alone_never_raises(monkeypatch):
    """(5) the helper alone: a dict without ``updated``, an empty string
    there, a value that is no str, and an object that is no dict each
    answer a well-formed time from the clock and never raise — ``collect``
    answers a fault of the section's verb with the key's ``corrupt`` state,
    so the helper must not fault where the section answered its key. The
    fallback is held to the UTC form the round's ruling names: under a zone
    that is not UTC (America/Chicago) every stamp is the UTC formatting of
    the moving clock's own reading, so a ``time.localtime()`` in the last
    line — a local-zone stamp wearing Z — is refused
    (fix-hosted-6-C1-2)."""
    from vsdd.state import status_survey_build

    seen = _moving_gmtime(monkeypatch)
    old_tz = os.environ.get("TZ")
    os.environ["TZ"] = "America/Chicago"
    time.tzset()
    try:
        checked = getattr(status_survey_build, "_checked", None)
        assert checked is not None, "the module carries no _checked helper"
        for odd in ({}, {"updated": ""}, {"updated": 7}, "not a dict"):
            readings = len(seen)
            stamp = checked(odd)
            assert len(seen) == readings + 1, (
                odd,
                stamp,
                seen,
            )
            expect = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(seen[-1]))
            assert stamp == expect, (odd, stamp, expect)
            assert time.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ")
    finally:
        if old_tz is None:
            os.environ.pop("TZ", None)
        else:
            os.environ["TZ"] = old_tz
        time.tzset()


def test_collect_with_an_object_that_is_no_dict_answers_the_key(tmp_path):
    """(6) ``collect`` on a mounted project given an object that is no dict
    still answers the section's key — ``dead_runs``, ``descoped_worktrees``,
    ``checked`` and ``dir`` — and not the ``corrupt`` state."""
    from vsdd.state import status_survey_build

    root = _mounted(tmp_path)
    out = status_survey_build.collect(root, "not a dict")
    key = out["survey_build"]
    assert key.get("state") != "corrupt", key
    for name in ("dead_runs", "descoped_worktrees", "checked", "dir"):
        assert name in key, key
