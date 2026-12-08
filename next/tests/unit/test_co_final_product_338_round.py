"""The round of ORCH-1717 (co-final-product-338): the bounded children of
the hooks tests hold their bound on every platform the matrix runs.

macOS refuses the raising of ``RLIMIT_AS`` — ``ValueError: current limit
exceeds maximum limit`` — and the hosted leg of check/12 (run 48099507172,
job 147594649931, 2026-12-08) answered eight reds in
``tests/hooks/test_fix_shell_variable_targets.py`` before the product's code
was reached. The bound is said once per file now, and it is held everywhere:
the address-space limit where the platform takes the setting, the child's
own answering peak against the same 4 GiB on every platform, and a child
that can be bounded in neither way ends loudly (tests alone; no product
line, and no test skipped on macOS that ran before).

Every measure here stages the refusal the way the hosted leg saw it: a
stand-in replaces the child's ``setrlimit`` call with the same
``ValueError``; the over-bound figure arrives the way a real hold would
report it, through the status file the child reads its peak from.
"""

from __future__ import annotations

import pytest

import tests.hooks.test_fix_session_link_attribution as link_attr
import tests.hooks.test_fix_shell_variable_targets as fsvt

#: the child's bound call, said once per file by the helper
_SETLIMIT = "resource.setrlimit(resource.RLIMIT_AS, (4 << 30, 4 << 30))"

#: the refusal the macOS runner answers at that call, as the hosted log of
#: check/12 (job 147594649931, unit macos py3.11 hooks-2) read it
_REFUSAL = "raise ValueError('current limit exceeds maximum limit')"

#: a VmHWM of 5 GiB, in KiB: the stand-in status file's answer of a child
#: over the bound (4 GiB is ``4 << 20`` KiB)
_OVER_THE_BOUND_KIB = 5 * 1024 * 1024

#: the status line that _READONLY_MAKING_TIMED and _MEMO_RATIO_TIMED each
#: hold once (_READER_TIMED takes its status from its fourth argument)
_STATUS_LINE = "status = '/proc/self/status'"

#: the status read of the timing child of the session-link reader
_LINK_STATUS_READ = 'open("/proc/self/status")'


def _stand_in_status(tmp_path, name, text):
    """A stand-in status file under ``tmp_path``, holding ``text`` the
    child's tail reads its peak from (the figure arrives exactly as a real
    hold reports it, through the file the child is told is its status)."""
    path = tmp_path / name
    path.write_text(text, encoding="ascii")
    return str(path)


def test_the_refused_bound_is_survived_and_still_holds(monkeypatch):
    """The staged refusal: the child's ``setrlimit`` made to raise the same
    ``ValueError`` the macOS runner answers. The reader's child goes on
    under the parent's time bound, answers its own peak and the parent holds
    that peak against the 4 GiB — where the helper's fallback is laid out of
    the way (the break row 338-bound-fallback-untaken) the child dies at its
    first line, rc 1, as the eight hosted reds did."""
    staged = fsvt._READER_TIMED.replace(_SETLIMIT, _REFUSAL)
    assert staged != fsvt._READER_TIMED, "the staging found no call to stand in"
    monkeypatch.setattr(fsvt, "_READER_TIMED", staged)
    read, peak, _counts = fsvt._reader_in_a_child(fsvt.two_name_cross_chain(20))
    assert read > 0.0, (read, peak)
    assert peak > 0, (read, peak)


def test_a_child_over_the_bound_is_held(tmp_path):
    """A child made to answer a peak over the 4 GiB bound — its status file
    stood in with a VmHWM of 5 GiB, the figure arriving exactly as a real
    hold reports it — is refused by the reader: where the parent's holding
    is laid out of the way (the break row 338-peak-hold-untaken) the same
    answer passes unchecked."""
    status = tmp_path / "status-over-the-bound"
    status.write_text("VmHWM:    5242880 kB\n", encoding="ascii")
    with pytest.raises(AssertionError):
        fsvt._reader_in_a_child(
            fsvt.two_name_cross_chain(20), status=str(status))


def test_the_parents_holding_of_the_peak():
    """The parent's holding itself: a peak at the bound stands, a peak of
    nothing and a peak over the bound do not (ORCH-1717)."""
    fsvt._the_childs_bound_holds("probe", fsvt._CHILD_BOUND_BYTES // 1024)
    with pytest.raises(AssertionError):
        fsvt._the_childs_bound_holds("probe", 0)
    with pytest.raises(AssertionError):
        fsvt._the_childs_bound_holds(
            "probe", fsvt._CHILD_BOUND_BYTES // 1024 + 1)


def test_the_three_children_say_the_bound_once():
    """One home: all three program texts of the reader's file take the bound
    from the helper's head and answer their peak by the helper's tail — the
    bare ``setrlimit`` stands in the helper alone, and a fourth child cannot
    be written without it."""
    for text in (fsvt._READER_TIMED, fsvt._READONLY_MAKING_TIMED,
                 fsvt._MEMO_RATIO_TIMED):
        assert text.count(_SETLIMIT) == 1, text[:120]
        assert "bound_taken = True" in text
        assert fsvt._CHILD_PEAK_TAIL in text
        assert text.count("VmHWM") == 1  # the tail alone reads the peak


def test_the_link_attribution_child_holds_its_peak():
    """The timing child of the session-link reader answers its own peak and
    the parent holds it against the same 4 GiB (ORCH-1717): a child over the
    bound is refused — where the holding is laid out of the way (the break
    row 338-link-peak-hold-untaken) the same answer passes unchecked."""
    link_attr._the_childs_peak_holds(100 * 1024, "probe", 20000)
    with pytest.raises(AssertionError):
        link_attr._the_childs_peak_holds(_OVER_THE_BOUND_KIB, "probe", 20000)


# --- the round's own holdings, each read where a child answers over the
# --- bound (co-final-product-338-C1-1: a holding a test does not read when
# --- it is taken out is a holding the round only claims)

_OVER_THE_BOUND_STATUS = "VmHWM:    5242880 kB\n"
_NO_VM_HWM_STATUS = "VmRSS:      1234 kB\nVmSize:     5678 kB\n"


def test_sixteen_callers_over_the_bound_is_refused(monkeypatch, tmp_path):
    """The sixteen-callers child made to answer over the 4 GiB bound — its
    status stood in with a VmHWM of 5 GiB — is refused by the holding in its
    own test: where that holding is taken out (the break row
    338-sixteen-callers-hold-untaken) the same answer passes unchecked."""
    stand_in = _stand_in_status(tmp_path, "status-over-the-bound",
                                _OVER_THE_BOUND_STATUS)
    staged = fsvt._READONLY_MAKING_TIMED.replace(
        _STATUS_LINE, "status = %r" % stand_in)
    assert staged != fsvt._READONLY_MAKING_TIMED, \
        "the staging found no status line to stand in"
    monkeypatch.setattr(fsvt, "_READONLY_MAKING_TIMED", staged)
    with pytest.raises(AssertionError, match="5242880"):
        fsvt.test_sixteen_callers_mark_in_a_bounded_child()


def test_memo_ratio_over_the_bound_is_refused(monkeypatch, tmp_path):
    """The memo-ratio child made to answer over the 4 GiB bound the same way
    is refused by the holding in its own test: where that holding is taken
    out (the break row 338-memo-ratio-hold-untaken) the same answer passes
    unchecked."""
    stand_in = _stand_in_status(tmp_path, "status-over-the-bound",
                                _OVER_THE_BOUND_STATUS)
    staged = fsvt._MEMO_RATIO_TIMED.replace(
        _STATUS_LINE, "status = %r" % stand_in)
    assert staged != fsvt._MEMO_RATIO_TIMED, \
        "the staging found no status line to stand in"
    monkeypatch.setattr(fsvt, "_MEMO_RATIO_TIMED", staged)
    with pytest.raises(AssertionError, match="5242880"):
        fsvt.test_the_body_adds_conditions_hold_their_readings()


def test_link_child_over_the_bound_is_refused(monkeypatch, tmp_path):
    """The session-link reader itself (::_reading_seconds), its timing child
    made to answer a peak over the 4 GiB bound: the holding inside the
    reader refuses the answer — where the reader's own call of the holding
    is taken out (the break row 338-reader-seconds-hold-untaken; the row
    338-link-peak-hold-untaken, which takes out the holding's assertion, is
    red here too) the same answer passes unchecked."""
    stand_in = _stand_in_status(tmp_path, "status-over-the-bound",
                                _OVER_THE_BOUND_STATUS)
    staged = link_attr._TIMING_CHILD.replace(
        _LINK_STATUS_READ, "open(%r)" % stand_in)
    assert staged != link_attr._TIMING_CHILD, \
        "the staging found no status read to stand in"
    monkeypatch.setattr(link_attr, "_TIMING_CHILD", staged)
    name, make_text = link_attr._LONG_LINE_SHAPES[0]
    with pytest.raises(AssertionError, match="5242880"):
        link_attr._reading_seconds(tmp_path, name, make_text, 20000)


def test_a_child_that_cannot_be_held_ends_loudly(monkeypatch, tmp_path):
    """The child-side guard of the helper's tail: with the refusal staged in
    _READER_TIMED and a status file without a VmHWM line, the child answers
    neither a bound nor a peak and ends itself loudly — the parent reader
    carries the child's message. Where the exit is taken out (the break row
    338-child-tail-exit-untaken) the same child goes on unheard and the
    parent's holding answers instead."""
    staged = fsvt._READER_TIMED.replace(_SETLIMIT, _REFUSAL)
    assert staged != fsvt._READER_TIMED, "the staging found no call to stand in"
    monkeypatch.setattr(fsvt, "_READER_TIMED", staged)
    stand_in = _stand_in_status(tmp_path, "status-without-the-line",
                                _NO_VM_HWM_STATUS)
    with pytest.raises(AssertionError, match="the child cannot be held"):
        fsvt._reader_in_a_child(fsvt.two_name_cross_chain(20), status=stand_in)


def test_the_link_child_that_cannot_be_held_ends_loudly(monkeypatch, tmp_path):
    """The same guard in the timing child of the session-link reader: with
    the refusal staged and a status file without a VmHWM line, the child
    answers neither a bound nor a peak and ends itself loudly, and the
    parent reader carries the message."""
    staged = link_attr._TIMING_CHILD.replace(
        _SETLIMIT, _REFUSAL).replace(
        _LINK_STATUS_READ,
        "open(%r)" % _stand_in_status(tmp_path, "status-without-the-line",
                                      _NO_VM_HWM_STATUS))
    assert staged != link_attr._TIMING_CHILD, \
        "the staging found no call to stand in"
    monkeypatch.setattr(link_attr, "_TIMING_CHILD", staged)
    name, make_text = link_attr._LONG_LINE_SHAPES[0]
    with pytest.raises(AssertionError, match="the child cannot be held"):
        link_attr._reading_seconds(tmp_path, name, make_text, 20000)
