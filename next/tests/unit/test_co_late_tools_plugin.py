"""The close-out's small plugin entries (round co-late-tools): the zombie
declined by the product's liveness readers (ORCH-214), the one docstring
sentence of the job log's cut (WR-jobs-rest-9), and the {root} walk of the
hook cases' tuples and keys (co-support-cmds-r2-C1-1). Each test makes its
own zombie; no real claude session, no person's configuration."""

from __future__ import annotations

import os
import subprocess
import sys
import time

import pytest

NEXT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(NEXT, "plugins", "vsdd-factory", "py"))

from vsdd.cli.cmd_hooks import _with_root  # noqa: E402
from vsdd.doctor.proc import pid_alive  # noqa: E402
from vsdd.gates.jobs import _group_alive, _pid_alive, cut_log  # noqa: E402

#: macOS holds no /proc: there the state is unreadable, the probe's own
#: answer stands (zombie or not), and the zombie tests say so in their skip.
_NO_PROC = not os.path.isdir("/proc")


def _zombie():
    """A zombie of the test's own: a child that has ended and is not waited
    for. Its pid answers the signal-zero probe; its state in /proc is ``Z``.
    Returns (pid, wait) -- wait reaps it, so the test leaves nothing."""
    child = subprocess.Popen(["true"], start_new_session=True)
    deadline = time.monotonic() + 5.0
    while time.monotonic() < deadline:
        try:
            with open(f"/proc/{child.pid}/stat", "rb") as handle:
                state = handle.read().rpartition(b")")[2].split()[0]
        except OSError:
            state = b"?"
        if state == b"Z":
            return child.pid, child.wait
        time.sleep(0.02)
    child.wait()
    raise AssertionError("the child never read as a zombie")


@pytest.mark.skipif(_NO_PROC, reason="no /proc (macOS): the zombie state is unreadable, the probe's answer stands")
def test_a_zombie_is_not_a_live_process_or_group():
    """ORCH-214: the product's own liveness reads decline a zombie -- a pid
    is live when the probe succeeds and its /proc state is not ``Z``; a
    group is live when one member is."""
    pid, wait = _zombie()
    try:
        assert _pid_alive(pid) is False
        assert _group_alive(pid) is False  # the session leader's group: it alone
        assert pid_alive(pid) is False
    finally:
        wait()
    # The controls: a live process -- this test's own -- reads alive, and so
    # does the process group it sits in (its real pgid, not its pid: a group
    # id answers only a group leader's pid).
    assert _pid_alive(os.getpid()) is True
    assert _group_alive(os.getpgid(0)) is True
    assert pid_alive(os.getpid()) is True


@pytest.mark.skipif(_NO_PROC, reason="no /proc (macOS): the zombie state is unreadable, the probe's answer stands")
def test_a_live_group_with_a_zombie_member_is_live():
    """The group rule's other half: this process's own group holds a live
    member (the test itself), so it is live whatever a zombie elsewhere does
    -- a group is live when one member is (ORCH-214)."""
    zombie, wait = _zombie()
    try:
        assert _group_alive(os.getpgid(0)) is True
        assert _group_alive(zombie) is False
    finally:
        wait()


def test_cut_log_docstring_carries_the_reading_window():
    """WR-jobs-rest-9, the sentence that was left: the copy-back is what the
    tail's read saw, not a promise about the truncate."""
    assert "bytes appended while the tail was being read" in (
        cut_log.__doc__ or ""
    ), cut_log.__doc__
    assert "between the read and the truncate" not in (cut_log.__doc__ or "")


def test_with_root_walks_lists_tuples_and_keys():
    """co-support-cmds-r2-C1-1: lists and tuples walked in one branch, dict
    keys substituted with the values, the tuple sent as a list, and a root
    that holds a double quote and a backslash carried whole."""
    answer = _with_root({'a': ['{root}/x', ('{root}/y', {'{root}': '{root}'})]}, 'q"\\b')
    assert answer == {'a': ['q"\\b/x', ['q"\\b/y', {'q"\\b': 'q"\\b'}]]}, answer


def test_the_breaks_table_rows_stand_once():
    """The round's table of breaks is data: every row's ``old`` text stands
    exactly once in the file it breaks, so the tool's patch is exact."""
    import json

    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__)))))
    table_path = os.path.join(root, "next", "tests", "unit", "co_late_tools_breaks.json")
    with open(table_path, encoding="utf-8") as handle:
        rows = json.load(handle)
    assert isinstance(rows, list) and rows, "the table holds rows"
    for row in rows:
        with open(os.path.join(root, row["file"]), encoding="utf-8") as handle:
            text = handle.read()
        assert text.count(row["old"]) == 1, f"{row['id']}: the old text stands once"
