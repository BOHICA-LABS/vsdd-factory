"""Round co-final-product-229: the stop holds the group to be the product's (ORCH-1310).

A product's stop takes the process id from the product's record and, while
the product's lock is held, signals the recorded id's WHOLE group - TERM,
then KILL. The lock says that something of the product's chain still lives;
before this round nothing said that the recorded group still exists. A run
command that daemonizes leaves its lock held by a process that escaped its
process group; the recorded group then ends, its id comes round after about
18 minutes on this worker (measured 2026-12-07: about 3,900 ids a second
against 4,194,304), and the stop's KILL lands on a stranger's group of the
same user. The round gives the product one rule with one home beside
ORCH-1138's ``_may_signal`` (gates/jobs.py::``_products_group``): a recorded
group id is signalled only where (a) a process with the recorded id lives
and its start mark, as the system gives it (Linux: ``/proc/<pid>/stat``
field 22), equals the mark the record holds, written at the product's start
(``leader_start``), or (b) no process with the recorded id lives and a
living member of the recorded group holds the product's lock file open,
where the system tells it (``/proc/<pid>/fd`` by device and inode). A
record without a mark is admitted by (b) alone. In every other case nothing
is signalled: the record stays, the product is not reported stopped, and
``vsdd env stop`` answers the negative, exit 1, in one sentence that names
the lock and what a person does.

SAFETY OF THIS FILE (the round's first duty, as round 208's): the autouse
fixture replaces ``os.killpg`` and ``os.kill`` for every test - the recorder
records and passes NOTHING on to the real ``os``, so no signal ever reaches
an id read from a record, a file or another process's output, and no id of
1, 0, -1 or the caller's own group is ever signalled. The recorder swallows
every call whatever the product asks (the fixture's own test measures that
directly). The system reads the rule compares are also stood in by the
tests (``_leader_start_now``, ``_members_holding``) except in two tests that
run the real reads only: there the processes are the test's own children,
held by their ``Popen`` handles and ended through them, and the ids
signalled - none - come from no record. The start-loop refusal test runs
the product's own path: it delivers no signal at all (the lock is held by a
descriptor of the test).
"""

from __future__ import annotations

import errno
import fcntl
import json
import os
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from tests.design import design_path

from vsdd.gates import env as env_module
from vsdd.gates import jobs
from vsdd.gates.jobs import (
    _terminate,
    job_key,
    root_of,
    stop_products,
    store_of,
)

SOUND_ID = 214_748_000  # taken from nothing real: the recorder never passes it on
SOUND_ID_2 = 214_748_100  # a second such id, for the two-product cells
SOUND_ID_3 = 214_748_200  # a third such id, for the three-product cells (C2-1)
#: The real ``os.kill``, taken before the autouse fixture stands in: the
#: teardown of this file's own real children ends them through their handles
#: with it, and through nothing else.
_REAL_KILL = os.kill
#: The mark a record of this round carries - a plain stand-in, answered by
#: the patched ``_leader_start_now``, never read from a real process.
MARK = 42_000_000
#: The sentence's body: the lock named, the group untold, the by-hand act.
SENTENCE_BODY = (
    "a process of the product still holds its lock at {lock} but its process "
    "group could not be told from the record; end it by hand"
)
#: The one sentence the stop owes when nothing at all was stopped (built here
#: from words, not from the code).
SENTENCE_FOR = "no product was stopped: " + SENTENCE_BODY
#: The process table's start line, the mark's macOS source, with the instant
#: the stand-in ``ps`` answers with.
_LSTART = "Mon Dec  7 09:00:00 2026"
PS_MARK = int(time.mktime(time.strptime(_LSTART, "%a %b %d %H:%M:%S %Y")))


# ---------------------------------------------------------------------------
# The recorder: stand before the product in every test of this file.


class SignalRecorder:
    """Every ``os.killpg`` / ``os.kill`` of the test, recorded, none passed on."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, object, int]] = []

    def killpg(self, pid: object, sig: int, *args: object) -> None:
        self.calls.append(("killpg", pid, sig))

    def kill(self, pid: object, sig: int, *args: object) -> None:
        self.calls.append(("kill", pid, sig))

    def calls_for(self, pid: object) -> list[tuple[str, object, int]]:
        return [call for call in self.calls if call[1] == pid]

    def nothing_for(self, pid: object) -> bool:
        return not self.calls_for(pid)


@pytest.fixture(autouse=True)
def signal_recorder(monkeypatch: pytest.MonkeyPatch):
    """The recorder records; nothing reaches the real ``os`` (round 208's way)."""
    recorder = SignalRecorder()
    monkeypatch.setattr(os, "killpg", recorder.killpg)
    monkeypatch.setattr(os, "kill", recorder.kill)
    monkeypatch.setattr(jobs, "AFTER_KILL_WAIT", 0.05)
    yield recorder


def test_the_recorder_passes_nothing_on(signal_recorder):
    """The fixture's own test, on the recorder directly."""
    os.killpg(1, signal.SIGTERM)
    os.killpg(0, signal.SIGTERM)
    os.killpg(-1, signal.SIGTERM)
    os.killpg(os.getpgrp(), signal.SIGTERM)
    os.kill(os.getpid(), signal.SIGTERM)
    os.killpg(SOUND_ID, signal.SIGTERM)  # unregistered: swallowed too
    assert len(signal_recorder.calls) == 6


def _no_group_at(monkeypatch: pytest.MonkeyPatch, recorder: SignalRecorder, gone: int) -> None:
    """The signal-zero probe of the group ``gone`` answers as a system does
    for a group that has no member: ``ProcessLookupError`` (ORCH-1626).

    The call is recorded like every call of this file and passed on to
    nothing; every other id and every other signal is swallowed as before.
    A test whose world is `the recorded group has no member' says it here,
    where every system asks: with /proc the product's second look
    (``group_has_live_member``) would say it too, without /proc the probe's
    own answer stands, and a probe the recorder only swallowed read the
    made-up group as alive there."""

    def killpg(pid: object, sig: int, *args: object) -> None:
        recorder.killpg(pid, sig, *args)
        if pid == gone and sig == 0:
            raise ProcessLookupError(errno.ESRCH, "No such process")

    monkeypatch.setattr(os, "killpg", killpg)


@pytest.mark.parametrize(
    "no_group",
    [0, -1, None, str(SOUND_ID), float(SOUND_ID)],
    ids=["zero", "minus-one", "none", "text", "float"],
)
def test_an_id_that_names_no_group_is_not_asked_of_the_system(signal_recorder, no_group):
    """``_group_alive`` answers False for an id that is no positive integer
    and sends no probe for it: such an id names no recorded product's group,
    and a probe of 0 would ask after the caller's own group (ORCH-1626: red
    where the guard is dropped, whole or in either half)."""
    assert jobs._group_alive(no_group) is False
    assert signal_recorder.calls == []


# ---------------------------------------------------------------------------
# Worlds: a store, a product record, a held lock.


def _make_store(tmp_path: Path) -> Path:
    store = store_of(root_of(tmp_path))
    store.mkdir(parents=True, exist_ok=True)
    return store


def _product_record(store: Path, stem: str, pid: object, leader_start: object) -> tuple[str, Path]:
    """A running product record with the pid and start mark under test."""
    key = job_key(f"stop-{stem}", "subject-229", "commit-229")
    record = {
        "key": key,
        "kind": "product",
        "subject": "subject-229",
        "port": 59998,
        "pid": pid,
        "state": "running",
        "agent_id": "recorder-229",
        "leader_start": leader_start,
    }
    path = store / f"{key}.json"
    path.write_text(json.dumps(record), encoding="utf-8")
    return key, path


def _hold(path: Path):
    """A held lock file, by a descriptor of the test's own: no product starts."""

    class Held:
        def __enter__(self):
            self.fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o644)
            fcntl.flock(self.fd, fcntl.LOCK_EX)
            return self

        def __exit__(self, *exc):
            fcntl.flock(self.fd, fcntl.LOCK_UN)
            os.close(self.fd)
            return False

    return Held()


# ---------------------------------------------------------------------------
# (a): the mark compared.


def test_the_leader_born_at_the_mark_is_signalled_as_the_base(
    tmp_path: Path, signal_recorder, monkeypatch: pytest.MonkeyPatch
):
    """A leader alive and born at the recorded mark: TERM and KILL as the base."""
    monkeypatch.setattr(jobs, "_leader_start_now", lambda pid: MARK)
    monkeypatch.setattr(jobs, "_members_holding", lambda pgid, lock: False)
    store = _make_store(tmp_path)
    key, _record_path = _product_record(store, "born", SOUND_ID, MARK)
    with _hold(store / f"{key}.lock"):
        stopped = stop_products(root_of(tmp_path), grace=0.0)
    assert stopped == []  # the lock is still held by the test: not reported
    assert (store / f"{key}.json").exists()
    assert signal_recorder.calls_for(SOUND_ID) == [
        ("killpg", SOUND_ID, signal.SIGTERM),
        ("killpg", SOUND_ID, signal.SIGKILL),
    ]


def test_a_living_impostor_is_not_signalled(
    tmp_path: Path, signal_recorder, monkeypatch: pytest.MonkeyPatch
):
    """A record whose id names a living process with another start time.

    Nothing is signalled and the record stays: a group id come round since
    the record was written is not taken for the product's (ORCH-1310)."""
    monkeypatch.setattr(jobs, "_leader_start_now", lambda pid: MARK + 1)
    store = _make_store(tmp_path)
    key, record_path = _product_record(store, "impostor", SOUND_ID, MARK)
    with _hold(store / f"{key}.lock"):
        stopped = stop_products(root_of(tmp_path), grace=0.0)
    assert stopped == []
    assert record_path.exists()
    assert signal_recorder.nothing_for(SOUND_ID), signal_recorder.calls_for(SOUND_ID)


def test_a_living_impostors_stop_answers_the_sentence(
    tmp_path: Path, signal_recorder, monkeypatch: pytest.MonkeyPatch
):
    """The answer of a stop that could not tell the group: one sentence, exit 1."""
    monkeypatch.setattr(jobs, "_leader_start_now", lambda pid: MARK + 1)
    store = _make_store(tmp_path)
    key, _record_path = _product_record(store, "impostor-answer", SOUND_ID, MARK)
    with _hold(store / f"{key}.lock"):
        answer, code = env_module.stop(root_of(tmp_path), None, terminal=True)
    lock = str(store / f"{key}.lock")
    assert answer == {"ok": False, "stopped": [], "error": SENTENCE_FOR.format(lock=lock)}
    assert code == 1
    assert signal_recorder.nothing_for(SOUND_ID), signal_recorder.calls_for(SOUND_ID)


# ---------------------------------------------------------------------------
# Where /proc itself is absent (macOS): the process table answers.


def test_the_process_table_answers_where_proc_does_not(
    tmp_path: Path, signal_recorder, monkeypatch: pytest.MonkeyPatch
):
    """The mark's second source: ``/bin/ps -o lstart=`` where no /proc lives.

    ``/proc`` is pointed at a folder that is not there and ``subprocess.run``
    stands in for ``ps`` with a fixed ``lstart`` line (``LC_ALL=C``): a record
    whose mark is that line's epoch gets TERM and KILL from the recorder, and
    one with another mark gets nothing (ORCH-1310)."""
    fake = subprocess.CompletedProcess([], 0, stdout=_LSTART + "\n", stderr="")
    runs: list[tuple[tuple, dict]] = []

    def recorded_run(*args, **kwargs):
        runs.append((args, kwargs))
        return fake

    monkeypatch.setattr(subprocess, "run", recorded_run)
    monkeypatch.setattr(jobs, "_PROC_ROOT", tmp_path / "no-proc-here")
    # the table's line reads back as the epoch mark, on the record's source
    assert jobs._ps_start(SOUND_ID) == PS_MARK
    # the argv and the locale pin are the ones the rule names (C2-1)
    assert runs[0][0][0] == ["/bin/ps", "-o", "lstart=", "-p", str(SOUND_ID)]
    assert runs[0][1]["env"]["LC_ALL"] == "C"
    store = _make_store(tmp_path)
    key, _record_path = _product_record(store, "mac-born", SOUND_ID, PS_MARK)
    with _hold(store / f"{key}.lock"):
        stop_products(root_of(tmp_path), grace=0.0)
    assert (store / f"{key}.json").exists()
    assert signal_recorder.calls_for(SOUND_ID) == [
        ("killpg", SOUND_ID, signal.SIGTERM),
        ("killpg", SOUND_ID, signal.SIGKILL),
    ]
    key2, _stranger = _product_record(store, "mac-stranger", SOUND_ID_2, PS_MARK + 7)
    with _hold(store / f"{key2}.lock"):
        stop_products(root_of(tmp_path), grace=0.0)
    assert signal_recorder.nothing_for(SOUND_ID_2), signal_recorder.calls_for(SOUND_ID_2)


# ---------------------------------------------------------------------------
# The mixed stop: one product stopped, another kept - exit 1, sentence kept.


def test_a_stop_that_stops_one_and_leaves_one_carries_the_sentence(
    tmp_path: Path, signal_recorder, monkeypatch: pytest.MonkeyPatch
):
    """The answer lists what was stopped and still says the stop did not end.

    One record's leader is born at the mark (its lock freed inside the TERM
    grace by a timer of the test), the other is a living impostor: the stop
    lists the first, carries the sentence for the second and exits 1
    (ORCH-1310)."""
    marks = {SOUND_ID: MARK, SOUND_ID_2: MARK + 1}
    monkeypatch.setattr(jobs, "_leader_start_now", lambda pid: marks[pid])
    store = _make_store(tmp_path)
    key, _gone = _product_record(store, "mixed-goes", SOUND_ID, MARK)
    key2, _kept = _product_record(store, "mixed-stays", SOUND_ID_2, MARK + 2)
    going = store / f"{key}.lock"
    kept_lock = store / f"{key2}.lock"
    fd = os.open(going, os.O_RDWR | os.O_CREAT, 0o644)
    fcntl.flock(fd, fcntl.LOCK_EX)
    # frees the first product's lock inside the TERM grace, so the stop can
    # report it stopped while the impostor keeps its lock
    timer = threading.Timer(0.3, lambda: (fcntl.flock(fd, fcntl.LOCK_UN), os.close(fd)))
    timer.daemon = True
    try:
        timer.start()
        with _hold(kept_lock):
            answer, code = env_module.stop(root_of(tmp_path), None, terminal=True)
    finally:
        timer.join(2.0)
    assert code == 1
    assert answer["ok"] is False
    assert [one["subject"] for one in answer["stopped"]] == ["subject-229"]
    assert answer["error"] == (
        "1 product was stopped: " + SENTENCE_BODY.format(lock=str(kept_lock))
    )
    assert signal_recorder.calls_for(SOUND_ID) == [
        ("killpg", SOUND_ID, signal.SIGTERM)
    ], signal_recorder.calls_for(SOUND_ID)
    assert signal_recorder.nothing_for(SOUND_ID_2), signal_recorder.calls_for(SOUND_ID_2)
    assert (store / f"{key2}.json").exists()  # the kept product's record stays


def test_a_three_product_stop_reaches_the_plural_head(
    tmp_path, signal_recorder, monkeypatch
):
    """Two products stopped and one kept: the head counts in the plural.

    The answer is '2 products were stopped: ' followed by the sentence,
    exit 1 (C2-1: a branch no test reached before). The going locks are
    freed by the test's timer, each inside its own record's TERM grace: the
    records are read in the store's sorted key order (measured here: key2
    06f1423b, then key1 1dd999e1), so key2's lock frees first and key1's
    only after key2's turn is done - a lock free before its own turn reads
    as a stale record, not a stopped one."""
    marks = {SOUND_ID: MARK, SOUND_ID_2: MARK, SOUND_ID_3: MARK + 1}
    monkeypatch.setattr(jobs, "_leader_start_now", lambda pid: marks[pid])
    store = _make_store(tmp_path)
    key, _one = _product_record(store, "plural-goes-1", SOUND_ID, MARK)
    key2, _two = _product_record(store, "plural-goes-2", SOUND_ID_2, MARK)
    key3, _kept = _product_record(store, "plural-stays", SOUND_ID_3, MARK + 2)
    fd1 = os.open(store / f"{key}.lock", os.O_RDWR | os.O_CREAT, 0o644)
    fcntl.flock(fd1, fcntl.LOCK_EX)
    fd2 = os.open(store / f"{key2}.lock", os.O_RDWR | os.O_CREAT, 0o644)
    fcntl.flock(fd2, fcntl.LOCK_EX)
    kept_lock = store / f"{key3}.lock"
    timers = [
        threading.Timer(
            0.3, lambda: (fcntl.flock(fd2, fcntl.LOCK_UN), os.close(fd2))
        ),
        threading.Timer(
            0.8, lambda: (fcntl.flock(fd1, fcntl.LOCK_UN), os.close(fd1))
        ),
    ]
    for timer in timers:
        timer.daemon = True
    try:
        for timer in timers:
            timer.start()
        with _hold(kept_lock):
            answer, code = env_module.stop(root_of(tmp_path), None, terminal=True)
    finally:
        for timer in timers:
            timer.join(2.0)
    assert code == 1
    assert answer["ok"] is False
    assert sorted(one["subject"] for one in answer["stopped"]) == [
        "subject-229",
        "subject-229",
    ]
    assert answer["error"] == (
        "2 products were stopped: " + SENTENCE_BODY.format(lock=str(kept_lock))
    )


@pytest.mark.parametrize("wrong", [str(MARK), float(MARK)], ids=["text", "float"])
def test_a_mark_of_another_type_is_not_admitted(
    tmp_path, signal_recorder, monkeypatch, wrong
):
    """A mark holding the true value as a text or as a float is not the mark.

    Clause (a)'s comparison is of integers: a record whose mark is the same
    number in another type is not admitted and nothing is signalled (C2-1)."""
    monkeypatch.setattr(jobs, "_leader_start_now", lambda pid: MARK)
    monkeypatch.setattr(jobs, "_members_holding", lambda pgid, lock: False)
    store = _make_store(tmp_path)
    key, record_path = _product_record(store, "typed-mark", SOUND_ID, wrong)
    with _hold(store / f"{key}.lock"):
        answer, code = env_module.stop(root_of(tmp_path), None, terminal=True)
    lock = str(store / f"{key}.lock")
    assert answer == {"ok": False, "stopped": [], "error": SENTENCE_FOR.format(lock=lock)}
    assert code == 1
    assert record_path.exists()
    assert signal_recorder.nothing_for(SOUND_ID), signal_recorder.calls_for(SOUND_ID)


# ---------------------------------------------------------------------------
# (b): the leader gone, a member holding the lock.


def test_the_leader_gone_a_member_holding_the_lock_is_signalled(
    tmp_path: Path, signal_recorder, monkeypatch: pytest.MonkeyPatch
):
    """The leader gone and a living member of the group holding the lock: signalled."""
    monkeypatch.setattr(jobs, "_leader_start_now", lambda pid: None)
    monkeypatch.setattr(jobs, "_members_holding", lambda pgid, lock: True)
    store = _make_store(tmp_path)
    key, _record_path = _product_record(store, "member", SOUND_ID, MARK)
    with _hold(store / f"{key}.lock"):
        stopped = stop_products(root_of(tmp_path), grace=0.0)
    assert stopped == []
    assert (store / f"{key}.json").exists()
    assert signal_recorder.calls_for(SOUND_ID) == [
        ("killpg", SOUND_ID, signal.SIGTERM),
        ("killpg", SOUND_ID, signal.SIGKILL),
    ]


def test_an_escaped_holder_stops_nothing(
    tmp_path: Path, signal_recorder, monkeypatch: pytest.MonkeyPatch
):
    """Leader gone, group gone, the lock held by a process outside the group.

    The killpg could not reach the holder and may name a stranger's group
    since: nothing is signalled, the record stays, and the answer is the
    sentence at exit 1."""
    monkeypatch.setattr(jobs, "_leader_start_now", lambda pid: None)
    monkeypatch.setattr(jobs, "_members_holding", lambda pgid, lock: False)
    store = _make_store(tmp_path)
    key, record_path = _product_record(store, "escapee", SOUND_ID, MARK)
    with _hold(store / f"{key}.lock"):
        answer, code = env_module.stop(root_of(tmp_path), None, terminal=True)
    lock = str(store / f"{key}.lock")
    assert answer == {"ok": False, "stopped": [], "error": SENTENCE_FOR.format(lock=lock)}
    assert code == 1
    assert record_path.exists()
    assert signal_recorder.nothing_for(SOUND_ID), signal_recorder.calls_for(SOUND_ID)


# ---------------------------------------------------------------------------
# ORCH-1401: where /proc itself is absent, clause (b) is told by the system's
# own lsof - started with no shell by its absolute path, under LC_ALL=C, the
# lock's path as the ONE argument behind `--', its answer read within bounds;
# where it does not answer, nothing is admitted.


class _LsofAnswer:
    """A stand-in for the lsof process: canned bytes on a real pipe.

    The answer arrives on a real pipe so the product's bounded reader can
    select on it exactly as it does on the real tool; the stand-in records
    its argv and env and passes nothing on to any system call but the pipe.
    """

    def __init__(
        self,
        text: str | None,
        returncode: int = 0,
        keep_open: bool = False,
        still_running: bool = False,
        delay: float = 0.0,
    ):
        self._returncode = returncode
        self._still_running = still_running
        #: every timeout ``wait`` is given, in order: the record the `closes'
        #: case reads the wait's bound back from (r2-C2-2)
        self.waits: list[float | None] = []
        #: the monotonic time of the answer's start and of every ``wait''
        #: call, beside ``waits'': the `closes' case holds each wait's
        #: timeout to end inside the one deadline they all share
        #: (co-final-product-407-C1-1)
        self.opened_at = time.monotonic()
        self.wait_at: list[float] = []
        self._closing = threading.Lock()  # one closer at a time: the write
        read_side, write_side = os.pipe()  # end is closed by the reader's
        self._write_side = None  # end or by the delayed answer, never twice
        if text is None:
            self._write_side = write_side  # held open: the reader waits out its bound
        elif delay > 0:
            # the answer on its way: a daemon thread says the text at once
            # and closes the write end after the delay, so the reader reads
            # the answer soon and waits for the answer's end against the
            # deadline's last part - the remainder its wait is given must be
            # computed fresh there, not before a select that then blocked
            # (r2-C2-2; co-final-product-407-C1-1)
            self._write_side = write_side

            def _answer_later(answer=self, write=write_side, keep=keep_open, pause=delay):
                # the text first, while the end is still the answer's own:
                # the reader's end of the with-block may have closed it, and
                # the number may be another pipe's by now, so write and close
                # only an end that was never handed over
                # (co-final-product-407-r2-C1-2)
                with answer._closing:
                    if answer._write_side is not None:
                        os.write(write, text.encode("utf-8"))
                time.sleep(pause)
                if not keep:
                    answer._close_write_side()

            threading.Thread(target=_answer_later, daemon=True).start()
        else:
            os.write(write_side, text.encode("utf-8"))
            if keep_open:
                # the answer said and the write end kept: the reader must not
                # wait for the tool's end past its bound (C1-1)
                self._write_side = write_side
            else:
                os.close(write_side)
        self.stdout = os.fdopen(read_side, "rb")

    def _close_write_side(self) -> None:
        """Close the write end once: the delayed answer's thread and the
        reader's end of the with-block race for it, and a double close of
        the descriptor the other closer took is a bad descriptor (the 3.11
        leg of the run read exactly that off the unlocked pair)."""
        with self._closing:
            if self._write_side is not None:
                os.close(self._write_side)
                self._write_side = None

    def kill(self) -> None:
        pass

    def wait(self, timeout: float | None = None) -> int:
        self.wait_at.append(time.monotonic())  # beside the timeout: when it was asked
        self.waits.append(timeout)  # on the record, before anything it decides
        if self._still_running:
            # the tool closed its output and keeps running (r2-C2-2): the
            # bounded wait of the product meets the deadline and is refused;
            # a reader without its bound - the bare wait - waits for ever
            if timeout is None:
                threading.Event().wait()
            raise subprocess.TimeoutExpired("lsof", timeout)
        return self._returncode

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.stdout.close()
        self._close_write_side()
        return False


def _lsof_stand_in(
    monkeypatch: pytest.MonkeyPatch, text, returncode: int = 0, absent=False,
    keep_open: bool = False, still_running: bool = False, delay: float = 0.0,
):
    """subprocess.Popen stood in for the tool: records argv and env, answers
    text, and keeps the stand-in itself on the record under ``answer`` (the
    `closes' case reads the wait's timeouts back from it). With a ``delay``
    the answer is said at once and its end (the close of the write end)
    comes that many seconds past the tool's start."""
    calls: list[dict] = []

    def popen(argv, **kwargs):
        answer = None
        if not absent:
            answer = _LsofAnswer(
                text, returncode=returncode, keep_open=keep_open,
                still_running=still_running, delay=delay,
            )
        calls.append({"argv": list(argv), "env": kwargs.get("env"), "answer": answer})
        if absent:
            raise FileNotFoundError(argv[0])
        return answer

    monkeypatch.setattr(subprocess, "Popen", popen)
    return calls


class _EndlessLsofAnswer(_LsofAnswer):
    """An answer that never ends (r2-C2-2).

    One byte stays unread on its pipe, so the reader's select says ready at
    every turn, and every read gives the answer's text and then one more
    descriptor line: no silence for the select to time out on. Once
    ``ended`` is set a read gives a line the reader refuses, then the end."""

    def __init__(self, text: str):
        super().__init__("x", keep_open=True)
        self._pipe = self.stdout
        self._said = [b"", b"x1\n", text.encode("utf-8")]
        self.ended = False
        self.stdout = self  # selected on by fileno(), read by read1()

    def fileno(self) -> int:
        return self._pipe.fileno()

    def read1(self, size: int = -1) -> bytes:
        if len(self._said) == 3 or (self.ended and self._said):
            return self._said.pop()
        return b"" if self.ended else b"f3\n"

    def close(self) -> None:
        self._pipe.close()


def _lsof_endless(monkeypatch: pytest.MonkeyPatch, text: str) -> list:
    """subprocess.Popen stood in for a tool whose answer never ends."""
    made: list[_EndlessLsofAnswer] = []

    def popen(argv, **kwargs):
        made.append(_EndlessLsofAnswer(text))
        return made[-1]

    monkeypatch.setattr(subprocess, "Popen", popen)
    return made


def test_the_delayed_answer_never_touches_a_closed_write_end():
    """The delayed answer writes and closes only an end still its own.

    The reader's end of the with-block closes the write end before the
    delay runs out; the interpreter then hands the number to the next pipe
    it makes. A thread that keeps the raw number and writes it after its
    sleep writes the answer into that unrelated pipe (measured on the
    helper before the guard: os.pipe() took the old write end's number and
    held the answer's text), so the write and the close ask first whether
    the end is still the answer's own (co-final-product-407-r2-C1-2)."""
    answer = _LsofAnswer("p4242\ng4343\nf3\n", delay=0.3)
    answer.__exit__()  # the reader gives up at once: both its ends closed
    read_end, write_end = os.pipe()  # the freed numbers, the old write end among them
    try:
        time.sleep(0.6)  # past the delay: the thread has woken and decided
        os.set_blocking(read_end, False)
        try:
            leaked = os.read(read_end, 4096)
        except BlockingIOError:
            leaked = b""
        assert leaked == b"", leaked  # nothing of the answer on the new pipe
    finally:
        os.close(read_end)
        os.close(write_end)


def _ps_answers_only_for(monkeypatch: pytest.MonkeyPatch, holder: int):
    """The process table answers the lstart line for `holder' and for nobody."""
    line = subprocess.CompletedProcess([], 0, stdout=_LSTART + "\n", stderr="")

    def fake_run(argv, **kwargs):
        return (
            line
            if len(argv) > 4 and argv[0] == "/bin/ps" and argv[4] == str(holder)
            else subprocess.CompletedProcess([], 1, stdout="", stderr="")
        )

    monkeypatch.setattr(subprocess, "run", fake_run)


#: The answer the ``lsof`` macOS ships (4.91) gives ``-F pgf``: the holder's
#: pid and group, then the file descriptor field, which that ``lsof`` always
#: prints (its manual: ``f`` is "always selected"); the reader takes the
#: ``f`` line as a descriptor of the holder above it and reads not its value.
_MAC_ANSWER = f"p{SOUND_ID + 3}\ng{SOUND_ID}\nf3\n"


def test_the_tool_tells_a_living_holder_of_the_recorded_group(
    tmp_path, signal_recorder, monkeypatch
):
    """The leader gone on a system without /proc: the tool names a living
    holder of the recorded group and the stop sends TERM and KILL as before
    (ORCH-1401; red before the fix, where the member read admitted nothing)."""
    monkeypatch.setattr(jobs, "_PROC_ROOT", tmp_path / "no-proc-here")
    calls = _lsof_stand_in(monkeypatch, _MAC_ANSWER)
    _ps_answers_only_for(monkeypatch, SOUND_ID + 3)  # the holder lives, the leader is gone
    store = _make_store(tmp_path)
    key, _record_path = _product_record(store, "mac-member", SOUND_ID, None)
    with _hold(store / f"{key}.lock"):
        stopped = stop_products(root_of(tmp_path), grace=0.0)
    assert stopped == []  # the lock is still held by the test: not reported
    assert (store / f"{key}.json").exists()
    assert signal_recorder.calls_for(SOUND_ID) == [
        ("killpg", SOUND_ID, signal.SIGTERM),
        ("killpg", SOUND_ID, signal.SIGKILL),
    ]
    # the tool's question, word for word, and its locale pin (N3)
    assert calls[0]["argv"] == [
        "/usr/sbin/lsof",
        "-F",
        "pgf",
        "-f",
        "--",
        str(store / f"{key}.lock"),
    ]
    assert calls[0]["env"]["LC_ALL"] == "C"


def test_the_answer_may_carry_two_holders_and_two_descriptors(
    tmp_path, signal_recorder, monkeypatch
):
    """Two holders, two descriptors apiece: the recorded group is admitted.

    One holder of the recorded group and one of another, two ``f`` lines
    each - the shape the tool answers where a holder keeps the lock open on
    two descriptors: the stop sends TERM and KILL for the recorded group
    (ORCH-1401, as the answer of a real macOS 4.91 looks)."""
    monkeypatch.setattr(jobs, "_PROC_ROOT", tmp_path / "no-proc-here")
    answer = (
        f"p{SOUND_ID + 3}\ng{SOUND_ID}\nf3\nf12\n"
        f"p{SOUND_ID + 5}\ng{SOUND_ID + 1}\nf4\nf5\n"
    )
    _lsof_stand_in(monkeypatch, answer)
    _ps_answers_only_for(monkeypatch, SOUND_ID + 3)  # the holder lives, the leader is gone
    store = _make_store(tmp_path)
    key, _record_path = _product_record(store, "mac-two-holders", SOUND_ID, None)
    with _hold(store / f"{key}.lock"):
        stopped = stop_products(root_of(tmp_path), grace=0.0)
    assert stopped == []  # the lock is still held by the test: not reported
    assert signal_recorder.calls_for(SOUND_ID) == [
        ("killpg", SOUND_ID, signal.SIGTERM),
        ("killpg", SOUND_ID, signal.SIGKILL),
    ]


def test_the_tool_telling_a_holder_of_another_group_admits_nothing(
    tmp_path, signal_recorder, monkeypatch
):
    """A holder whose process group is not the recorded id: nothing signalled."""
    monkeypatch.setattr(jobs, "_PROC_ROOT", tmp_path / "no-proc-here")
    _lsof_stand_in(monkeypatch, f"p{SOUND_ID + 3}\ng{SOUND_ID + 1}\n")
    _ps_answers_only_for(monkeypatch, SOUND_ID + 3)
    store = _make_store(tmp_path)
    key, record_path = _product_record(store, "mac-stranger", SOUND_ID, None)
    with _hold(store / f"{key}.lock"):
        answer, code = env_module.stop(root_of(tmp_path), None, terminal=True)
    lock = str(store / f"{key}.lock")
    assert answer == {"ok": False, "stopped": [], "error": SENTENCE_FOR.format(lock=lock)}
    assert code == 1
    assert record_path.exists()
    assert signal_recorder.nothing_for(SOUND_ID), signal_recorder.calls_for(SOUND_ID)


#: the ASCII characters at which ``str.splitlines`` parts a line, read from
#: the interpreter itself rather than listed by hand (ORCH-2080): the ``f''
#: shapes below hold one inside the ``f'' line - the line kind whose value
#: the reader does not read - with a known and an unknown piece behind it
#: (the ruling's (T5)).
_LINE_PARTING_SEPS = [
    c for c in map(chr, range(128))
    if c != "\n" and len(("a" + c + "b").splitlines()) > 1
]
_SEP_NAMES = {
    "\x0b": "vertical-tab",
    "\x0c": "form-feed",
    "\r": "carriage-return",
    "\x1c": "file-separator",
    "\x1d": "group-separator",
    "\x1e": "record-separator",
}
#: the ``f''-line shapes this round adds, one per parting character the
#: round's first shapes did not hold: the carriage return and the form feed
#: have theirs already (``f-carriage-return'', ``f-form-feed'')
#: (co-final-product-407-r2-C1-1)
_F_SEP_SHAPES = {
    f"f-sep-{_SEP_NAMES[c]}": c
    for c in _LINE_PARTING_SEPS
    if _SEP_NAMES[c] not in ("form-feed", "carriage-return")
}


@pytest.mark.parametrize(
    "shape",
    [
        "absent",
        "fails",
        "hangs",
        "nonsense",
        "oversize",
        "gone",
        "nobody",  # the tool's holder is unknown to the process table (C1-2)
        "fails-alive",  # a living holder's lines behind a non-zero status (C1-2)
        "unknown",  # a living holder's lines and a line the reader does not know
        "letters",  # a `p' line without digits (C1-2)
        "floating-g",  # a `g' line with no `p' line above it (C1-2)
        "partial",  # part of the answer said, then the tool holds its peace (C1-1)
        "floating-f",  # an `f' line with no `p' line above it (r2-C2-1)
        "endless",  # an answer that never ends: the bound between chunks (r2-C2-2)
        "closes",  # the answer said, its end closed, the tool still running (r2-C2-2)
        "long-p",  # a `p' line of five thousand digits (ORCH-1560)
        "long-g",  # a `g' line of five thousand digits (ORCH-1560)
        "eleven-digits",  # a `p' line padded to eleven digits: the cap (ORCH-1560)
        "eleven-digits-g",  # a `g' line padded to eleven digits: the cap on `g' (ORCH-1560)
        "form-feeds",  # the answer parted by form feeds (ORCH-1560)
        "carriage-returns",  # the answer parted by carriage returns (ORCH-1560)
        "f-carriage-return",  # a carriage return inside an `f' line, junk behind it (ORCH-2080)
        "f-form-feed",  # a form feed at the end of an `f' line (ORCH-2080)
        "f-other-group",  # a carriage return inside an `f' line, another group behind it (ORCH-2080)
        *sorted(_F_SEP_SHAPES),  # a vertical tab, a file/group/record separator, read from the interpreter (r2-C1-1)
        "f-as-holder",  # an `f' value that is a living pid, behind a holder gone (r2 reviewer)
        "endless-soon",  # the seconds bound pinned: a refusal a second late reads red (r2 reviewer)
    ],
)
def test_the_tool_not_answering_admits_nothing(
    tmp_path, signal_recorder, monkeypatch, shape
):
    """Absent, failed, timed out, unclear or without a living holder: nothing.

    Clause (b) admits nothing wherever the tool does not answer with a
    holder of the recorded group that the process table still says lives -
    the refusal and the sentence stay as they were (ORCH-1401)."""
    monkeypatch.setattr(jobs, "_PROC_ROOT", tmp_path / "no-proc-here")
    monkeypatch.setattr(jobs, "_LSOF_TIMEOUT", 0.2)  # the bound is the test's own
    if shape == "absent":
        _lsof_stand_in(monkeypatch, _MAC_ANSWER, absent=True)
    elif shape == "fails":
        _lsof_stand_in(monkeypatch, "", returncode=1)
    elif shape == "hangs":
        _lsof_stand_in(monkeypatch, None)  # the write end held open: no answer ever
    elif shape == "nonsense":
        _lsof_stand_in(monkeypatch, "g7\np9\n")  # a `g' line with no `p' line above it
    elif shape == "oversize":
        monkeypatch.setattr(jobs, "_LSOF_MAX_BYTES", 4)
        _lsof_stand_in(monkeypatch, _MAC_ANSWER)
    elif shape == "nobody":
        # the tool names a holder of the recorded group that the process
        # table does not know: no living holder, nothing admitted (C1-2)
        _lsof_stand_in(monkeypatch, _MAC_ANSWER)
    elif shape == "fails-alive":
        # a living holder's lines behind a non-zero status: no answer (C1-2)
        _lsof_stand_in(monkeypatch, _MAC_ANSWER, returncode=1)
    elif shape == "unknown":
        # a living holder's lines spoiled by a line the reader does not know
        _lsof_stand_in(monkeypatch, _MAC_ANSWER + "x1\n")
    elif shape == "letters":
        _lsof_stand_in(monkeypatch, f"pabc\ng{SOUND_ID}\n")  # a p line without digits
    elif shape == "floating-g":
        # a `g' line with no `p' line above it spoils the whole answer
        _lsof_stand_in(monkeypatch, f"g{SOUND_ID}\np{SOUND_ID + 3}\ng{SOUND_ID}\n")
    elif shape == "partial":
        # the answer said and the write end kept: the seconds bound must
        # still end the read (C1-1; the reader's chunks, the bound between)
        _lsof_stand_in(monkeypatch, _MAC_ANSWER, keep_open=True)
    elif shape == "floating-f":
        # a descriptor line before the first holder spoils the whole answer,
        # though a living holder of the recorded group follows it (r2-C2-1)
        _lsof_stand_in(monkeypatch, f"f3\np{SOUND_ID + 3}\ng{SOUND_ID}\n")
    elif shape == "endless":
        # the holder's lines, then one more descriptor line at every read,
        # the reader's select always ready and the bytes bound out of reach:
        # the seconds bound asked between chunks alone ends it (r2-C2-2)
        monkeypatch.setattr(jobs, "_LSOF_MAX_BYTES", 1 << 40)
        endless = _lsof_endless(monkeypatch, _MAC_ANSWER)
    elif shape == "closes":
        # the answer said and its end closed, while the tool itself still
        # counts as running: the wait for the tool's end must meet the same
        # deadline and refuse, or the stop hangs on it (r2-C2-2). The bound
        # is the case's own 1.0 s and the answer's end comes half a second in, so the
        # wait's timeout names what is left of the deadline, not the whole
        # bound (co-final-product-407-C1-1, the second confirmer's measure)
        monkeypatch.setattr(jobs, "_LSOF_TIMEOUT", 1.0)
        closes_calls = _lsof_stand_in(
            monkeypatch, _MAC_ANSWER, still_running=True, delay=0.5,
        )
    elif shape == "long-p":
        # a `p' line of five thousand sound-looking digits: a line the
        # reader does not know, not an integer to build (ORCH-1560)
        _lsof_stand_in(monkeypatch, f"p{'9' * 5000}\ng{SOUND_ID}\n")
    elif shape == "long-g":
        # a `g' line of five thousand sound-looking digits under a living
        # holder: a line the reader does not know, not an integer to build
        # (ORCH-1560)
        _lsof_stand_in(monkeypatch, f"p{SOUND_ID + 3}\ng{'9' * 5000}\nf3\n")
    elif shape == "eleven-digits":
        # the living holder's pid padded with zeros to eleven digits: a cap
        # above ten would build the line as an integer, admit the holder and
        # signal the recorded group (ORCH-1560)
        _lsof_stand_in(monkeypatch, f"p{SOUND_ID + 3:011d}\ng{SOUND_ID}\nf3\n")
    elif shape == "eleven-digits-g":
        # the recorded group padded with zeros to eleven digits under a
        # living holder: a cap above ten on the `g' letter would build the
        # line as an integer, admit the pair and signal the recorded group
        # (ORCH-1560)
        _lsof_stand_in(monkeypatch, f"p{SOUND_ID + 3}\ng{SOUND_ID:011d}\nf3\n")
    elif shape == "form-feeds":
        # the answer parted by form feeds: parted at the line feed alone it
        # is one line, and not a known one (ORCH-1560)
        _lsof_stand_in(monkeypatch, _MAC_ANSWER.replace("\n", "\x0c"))
    elif shape == "carriage-returns":
        # the answer parted by carriage returns: one line, not a known one
        # (ORCH-1560)
        _lsof_stand_in(monkeypatch, _MAC_ANSWER.replace("\n", "\r"))
    elif shape == "f-carriage-return":
        # the holder's lines, then an `f' line that carries a carriage
        # return with an unknown piece behind it: the line is no known line
        # and spoils the whole answer, where a reader that swallows what
        # stands behind the carriage return admits the holder and signals
        # the recorded group (ORCH-2080)
        _lsof_stand_in(monkeypatch, f"p{SOUND_ID + 3}\ng{SOUND_ID}\nf3\rjunk\n")
    elif shape == "f-form-feed":
        # a form feed at the end of the `f' line, before the line feed: one
        # line the reader does not know, where the base parted there and
        # refused the empty piece behind it (ORCH-2080)
        _lsof_stand_in(monkeypatch, f"p{SOUND_ID + 3}\ng{SOUND_ID}\nf3\x0c\n")
    elif shape == "f-other-group":
        # a carriage return inside the `f' line and another group's `g'
        # line behind it, inside the same line: the base parted there and
        # read the other group, a reader that swallows the line reads the
        # first group - a known line refuses the answer whole (ORCH-2080)
        _lsof_stand_in(monkeypatch, f"p{SOUND_ID + 3}\ng{SOUND_ID}\nf3\rg{SOUND_ID_2}\n")
    elif shape in _F_SEP_SHAPES:
        # one of the characters str.splitlines parts at, standing inside the
        # `f' line with junk behind it: the carriage return and the form
        # feed have their own shapes, this holds the rest - a vertical tab
        # and the file, group and record separators, read from the
        # interpreter itself. The line is no known line and spoils the whole
        # answer, where a reader that swallows what stands behind the
        # character admits the holder and signals the recorded group
        # (co-final-product-407-r2-C1-1)
        sep = _F_SEP_SHAPES[shape]
        _lsof_stand_in(monkeypatch, f"p{SOUND_ID + 3}\ng{SOUND_ID}\nf3{sep}junk\n")
    elif shape == "f-as-holder":
        # the tool's holder is unknown to the process table, and an `f' line
        # names a descriptor whose number is a living process's pid: the
        # descriptor's value is no holder of its own (the reviewer's break,
        # r2; red where the reader takes it for one)
        _lsof_stand_in(monkeypatch, f"p{SOUND_ID + 7}\ng{SOUND_ID}\nf{SOUND_ID + 3}\n")
    elif shape == "endless-soon":
        # the endless answer again, under a join that pins the bound: the
        # reader with its bound refuses inside 0.6 s; a bound loosened by a
        # second refuses a second late and reads red here (the reviewer's
        # break, r2)
        monkeypatch.setattr(jobs, "_LSOF_MAX_BYTES", 1 << 40)
        endless = _lsof_endless(monkeypatch, _MAC_ANSWER)
    else:  # "gone": the tool's holder is not a living process any more
        _lsof_stand_in(monkeypatch, _MAC_ANSWER)
    if shape == "gone":
        _ps_answers_only_for(monkeypatch, SOUND_ID)
    elif shape == "nobody":
        _ps_answers_only_for(monkeypatch, SOUND_ID_2)  # the table knows nobody asked
    else:
        _ps_answers_only_for(monkeypatch, SOUND_ID + 3)
    store = _make_store(tmp_path)
    key, record_path = _product_record(store, "mac-silent", SOUND_ID, None)
    outcome: dict = {}

    def _the_stop():
        with _hold(store / f"{key}.lock"):
            outcome["answer"] = env_module.stop(root_of(tmp_path), None, terminal=True)

    if shape in ("partial", "endless", "closes", "endless-soon"):
        # run in a thread, joined with a timeout: a reader that waits for the
        # tool's end past its bound reads red here and does not hang (C1-1)
        worker = threading.Thread(target=_the_stop, daemon=True)
        worker.start()
        worker.join(timeout=0.6 if shape == "endless-soon" else 5.0)
        waited = worker.is_alive()
        if shape in ("endless", "endless-soon"):
            for answer_ in endless:
                answer_.ended = True  # a reader still at it reads a refusing line, then the end
            worker.join(timeout=10.0)  # the stop is over before the recorder leaves
        assert not waited, "the stop waited on the tool past its bound"
    else:
        _the_stop()
    if shape == "closes":
        # the wait for the tool's end was given a timeout, and it is at most
        # the bound this test set: the case's refusal alone does not tell
        # what the wait was given, so the timeouts are read back off the
        # stand-in - a wait pinned to any other number, or a bare wait, reads
        # red here (r2-C2-2, the wait on the read's deadline)
        waits = closes_calls[0]["answer"].waits
        given = [one for one in waits if one is not None]
        assert given, waits  # a timeout was given: no bare wait for the tool's end
        assert max(given) <= jobs._LSOF_TIMEOUT, waits
        # the deadline is one and the answer spent 0.5 s of it on the pipe:
        # the wait was given the remainder, not the whole bound (a wait
        # pinned to _LSOF_TIMEOUT reads 1.0 here and turns the case red,
        # co-final-product-407-C1-1)
        assert max(given) <= jobs._LSOF_TIMEOUT - 0.5 + 0.1, waits
        # and every wait was given a timeout that ends inside the deadline
        # itself, however late the wait was asked: a timeout computed before
        # a select that then blocked - a stale remainder of the deadline -
        # carries the blocked time twice and overshoots here as in its value
        # (the stale-remainder row, co-final-product-407-C1-1)
        record = closes_calls[0]["answer"]
        ends = [
            at + one
            for at, one in zip(record.wait_at, record.waits)
            if one is not None
        ]
        assert max(ends) <= record.opened_at + jobs._LSOF_TIMEOUT + 0.05, ends
    answer, code = outcome["answer"]
    lock = str(store / f"{key}.lock")
    assert answer == {"ok": False, "stopped": [], "error": SENTENCE_FOR.format(lock=lock)}
    assert code == 1
    assert record_path.exists()
    assert signal_recorder.nothing_for(SOUND_ID), signal_recorder.calls_for(SOUND_ID)


def test_a_lock_that_is_no_regular_file_never_starts_the_tool(
    tmp_path, signal_recorder, monkeypatch
):
    """The tool is asked for a regular file alone (C1-2).

    The lock's path is a directory: the member read refuses before the tool
    is asked - the stand-in records no call - and the stop answers the
    sentence at exit 1. With the regular-file test out of _members_holding
    the stand-in is asked, the holder it names is admitted and the recorder
    records the signals, turning this red."""
    monkeypatch.setattr(jobs, "_PROC_ROOT", tmp_path / "no-proc-here")
    calls = _lsof_stand_in(monkeypatch, _MAC_ANSWER)
    _ps_answers_only_for(monkeypatch, SOUND_ID + 3)
    store = _make_store(tmp_path)
    key, record_path = _product_record(store, "dir-lock", SOUND_ID, None)
    (store / f"{key}.lock").mkdir()  # the lock's path is no regular file
    answer, code = env_module.stop(root_of(tmp_path), None, terminal=True)
    lock = str(store / f"{key}.lock")
    assert calls == []  # the tool was never started
    assert answer == {"ok": False, "stopped": [], "error": SENTENCE_FOR.format(lock=lock)}
    assert code == 1
    assert record_path.exists()
    assert signal_recorder.nothing_for(SOUND_ID), signal_recorder.calls_for(SOUND_ID)


@pytest.mark.skipif(
    not Path("/proc").is_dir(),
    reason="the test's world is a system where /proc lives; where it does not, the "
    "product asks the process table and the tool, which the tests above play with "
    "_PROC_ROOT stood in (ORCH-1401, ORCH-1626)",
)
def test_the_tool_is_never_started_where_proc_lives(
    tmp_path, signal_recorder, monkeypatch
):
    """The second source is for a system without /proc alone (ORCH-1401).

    With /proc standing, the member read walks it as before and the stand-in
    for the tool records no call. Without /proc the stand-in, which takes the
    place of every child, would meet the process table's child too (the
    hosted macOS leg read that as an AttributeError of the stand-in before
    any assertion: ORCH-1626): the test is held to its own world."""
    calls = _lsof_stand_in(monkeypatch, "")
    store = _make_store(tmp_path)
    key, _record_path = _product_record(store, "linux-still", SOUND_ID, None)
    with _hold(store / f"{key}.lock"):
        stop_products(root_of(tmp_path), grace=0.0)
    assert calls == []  # the tool was never started
    assert signal_recorder.nothing_for(SOUND_ID), signal_recorder.calls_for(SOUND_ID)


# ---------------------------------------------------------------------------
# ORCH-1403: the lock's path is noted in `held' only where the look that
# follows a refused _terminate still finds the lock held.


def test_a_holder_that_frees_the_lock_inside_the_refusal_answers_exit_0(
    tmp_path, signal_recorder, monkeypatch
):
    """The holder was ending by itself: the product is reported stopped.

    _terminate refuses and the holder lets the lock go inside that refusal:
    exit 0, the record gone, the product listed, no sentence (red before the
    fix, which noted the lock before the look and answered the sentence)."""
    store = _make_store(tmp_path)
    key, record_path = _product_record(store, "freeing", SOUND_ID, MARK)
    lock_path = store / f"{key}.lock"
    held_fd = os.open(lock_path, os.O_RDWR | os.O_CREAT, 0o644)
    fcntl.flock(held_fd, fcntl.LOCK_EX)
    closed = {"done": False}

    def freeing_refusal(*args, **kwargs):
        # the holder lets the lock go inside _terminate's refusal
        if not closed["done"]:
            fcntl.flock(held_fd, fcntl.LOCK_UN)
            os.close(held_fd)
            closed["done"] = True
        return False  # nothing was signalled: the refusal itself

    monkeypatch.setattr(jobs, "_leader_start_now", lambda pid: MARK + 1)
    monkeypatch.setattr(jobs, "_members_holding", lambda pgid, lock: False)
    monkeypatch.setattr(jobs, "_products_group", freeing_refusal)
    try:
        answer, code = env_module.stop(root_of(tmp_path), None, terminal=True)
    finally:
        if not closed["done"]:
            fcntl.flock(held_fd, fcntl.LOCK_UN)
            os.close(held_fd)
    assert code == 0
    assert answer == {
        "ok": True,
        "stopped": [{"subject": "subject-229", "port": 59998, "pid": SOUND_ID}],
    }
    assert "error" not in answer
    assert not record_path.exists()
    assert signal_recorder.nothing_for(SOUND_ID), signal_recorder.calls_for(SOUND_ID)


# ---------------------------------------------------------------------------
# A record with no start mark: admitted by (b) alone (K2).


def test_a_record_without_a_mark_is_admitted_by_the_member_alone(
    tmp_path: Path, signal_recorder, monkeypatch: pytest.MonkeyPatch
):
    """No mark, leader gone, a member holding the lock: signalled."""
    monkeypatch.setattr(jobs, "_leader_start_now", lambda pid: None)
    monkeypatch.setattr(jobs, "_members_holding", lambda pgid, lock: True)
    store = _make_store(tmp_path)
    key, _record_path = _product_record(store, "nomark-member", SOUND_ID, None)
    with _hold(store / f"{key}.lock"):
        stopped = stop_products(root_of(tmp_path), grace=0.0)
    assert stopped == []
    assert signal_recorder.calls_for(SOUND_ID) == [
        ("killpg", SOUND_ID, signal.SIGTERM),
        ("killpg", SOUND_ID, signal.SIGKILL),
    ]


def test_a_record_without_a_mark_and_no_member_stops_nothing(
    tmp_path: Path, signal_recorder, monkeypatch: pytest.MonkeyPatch
):
    """No mark, leader gone, nothing holds the lock as a member: nothing signalled."""
    monkeypatch.setattr(jobs, "_leader_start_now", lambda pid: None)
    monkeypatch.setattr(jobs, "_members_holding", lambda pgid, lock: False)
    store = _make_store(tmp_path)
    key, _record_path = _product_record(store, "nomark-none", SOUND_ID, None)
    with _hold(store / f"{key}.lock"):
        stopped = stop_products(root_of(tmp_path), grace=0.0)
    assert stopped == []
    assert (store / f"{key}.json").exists()
    assert signal_recorder.nothing_for(SOUND_ID), signal_recorder.calls_for(SOUND_ID)


def test_a_record_without_a_mark_and_a_living_leader_stops_nothing(
    tmp_path: Path, signal_recorder, monkeypatch: pytest.MonkeyPatch
):
    """No mark, leader alive: (a) cannot compare and (b) needs the leader gone."""
    monkeypatch.setattr(jobs, "_leader_start_now", lambda pid: MARK)
    monkeypatch.setattr(jobs, "_members_holding", lambda pgid, lock: True)
    store = _make_store(tmp_path)
    key, _record_path = _product_record(store, "nomark-alive", SOUND_ID, None)
    with _hold(store / f"{key}.lock"):
        stopped = stop_products(root_of(tmp_path), grace=0.0)
    assert stopped == []
    assert (store / f"{key}.json").exists()
    assert signal_recorder.nothing_for(SOUND_ID), signal_recorder.calls_for(SOUND_ID)


# ---------------------------------------------------------------------------
# The KILL after a TERM where the id changed hands between them.


def test_no_kill_after_a_term_when_the_id_changed_hands(
    tmp_path: Path, signal_recorder, monkeypatch: pytest.MonkeyPatch
):
    """The mark is compared again directly before the KILL.

    The process the TERM left alive at that id is born later than the
    record's mark: nothing more is sent."""
    marks = iter([MARK, MARK + 1])
    monkeypatch.setattr(jobs, "_leader_start_now", lambda pid: next(marks))
    store = _make_store(tmp_path)
    key, _record_path = _product_record(store, "hands", SOUND_ID, MARK)
    lock_path = store / f"{key}.lock"
    with _hold(lock_path):
        admitted = _terminate(SOUND_ID, 0.0, lock_path, MARK)
    assert admitted is True  # the TERM stood
    assert signal_recorder.calls_for(SOUND_ID) == [
        ("killpg", SOUND_ID, signal.SIGTERM)
    ], signal_recorder.calls_for(SOUND_ID)


# ---------------------------------------------------------------------------
# The worker-gone branch: the base's own check and the one helper.


def _loss_world(tmp_path: Path, leader_start: object):
    """A store whose record says a worker was lost mid-command (in tmp_path)."""
    store = _make_store(tmp_path)
    spec = jobs.JobSpec(
        command="true",
        subject="lost-worker-229",
        commit="commit-229",
        work="vsdd.gates.jobs:run_shell",
        args={"command": "true", "cwd": str(tmp_path)},
        error_shape={},
        session_id=None,
        limit_seconds=None,
    )
    key = job_key(spec.command, spec.subject, spec.commit)
    record = {
        "key": key,
        "kind": "job",
        "subject": spec.subject,
        "state": "running",
        "command_pgid": SOUND_ID,
        "command_started": "2026-12-07T00:00:00Z",
        "leader_start": leader_start,
        "starts": 1,
        "nonce": "nonce-229",
        "pid": SOUND_ID,
    }
    (store / f"{key}.json").write_text(json.dumps(record), encoding="utf-8")
    (store / f"{key}.log").touch()
    (store / f"{key}.result.json").unlink(missing_ok=True)
    return store, spec, key, store / f"{key}.cmd.lock"


def test_the_workers_lost_orphan_kills_nothing_where_the_helper_refuses(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, signal_recorder
):
    """A cell where the base's check and the helper differ (K5).

    The base's ``_leader_begun_near`` is held to admit, and the record's
    mark answers for another process: the base sent its KILL there, the
    helper refuses it, because the recorded group is not held to be the
    record's any more."""
    monkeypatch.setattr(jobs, "_leader_begun_near", lambda *a, **k: True)
    monkeypatch.setattr(jobs, "_leader_start_now", lambda pid: MARK)
    monkeypatch.setattr(jobs, "_spawn_worker", lambda *a, **k: None)
    store, spec, _key, cmd_lock = _loss_world(tmp_path, MARK + 1)
    with _hold(cmd_lock):
        outcome = jobs.attach(root_of(tmp_path), spec, wait=2, retry="retry-229")
    assert isinstance(outcome, jobs.Outcome)
    assert signal_recorder.nothing_for(SOUND_ID), signal_recorder.calls_for(SOUND_ID)


def test_the_workers_lost_orphan_kills_where_both_checks_admit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, signal_recorder
):
    """The base's check admits and the mark answers: the KILL as the base's."""
    monkeypatch.setattr(jobs, "_leader_begun_near", lambda *a, **k: True)
    monkeypatch.setattr(jobs, "_leader_start_now", lambda pid: MARK)
    monkeypatch.setattr(jobs, "_spawn_worker", lambda *a, **k: None)
    store, spec, _key, cmd_lock = _loss_world(tmp_path, MARK)
    with _hold(cmd_lock):
        outcome = jobs.attach(root_of(tmp_path), spec, wait=2, retry="retry-229")
    assert isinstance(outcome, jobs.Outcome)
    assert signal_recorder.calls_for(SOUND_ID) == [
        ("killpg", SOUND_ID, signal.SIGKILL)
    ], signal_recorder.calls_for(SOUND_ID)


# ---------------------------------------------------------------------------
# The start loop's answer: the sentence where the recorded holder's group
# could not be told, the base's words everywhere else.


@pytest.mark.parametrize(
    "second_look",
    [
        "the-systems",
        "none-as-without-proc",
        "no-live-member-as-with-proc",
        pytest.param(
            "the-base-world-with-proc",
            marks=pytest.mark.skipif(
                not Path("/proc").is_dir(),
                reason="the case's second look is the system's own walk of /proc; where "
                "no /proc stands the walk the case exercises is not the one that "
                "runs, and since co-final-product-335 (the cure of ORCH-1669) the "
                "start refuses this world there too",
            ),
        ),
    ],
)
def test_the_next_start_refuses_with_the_sentence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, signal_recorder, second_look
):
    """A start of the recorded subject names the lock and the by-hand act.

    The recorded group could not be told (a living process at that id born
    later than the record's mark): the refusal begins with the base's words
    and carries the sentence, exit 1, and no signal is delivered - the lock
    is held by a descriptor of the test.

    THE WORLD OF EVERY CASE: NO LIVING PROCESS GROUP HAS THE RECORDED ID. The
    product asks that in two steps (``_group_alive``: the signal-zero probe,
    then the second look, ``group_has_live_member``, which walks /proc where
    a system keeps one and answers True where it keeps none); the cases
    differ in which step says it (ORCH-1626). In the first three a stand-in
    of the test says it, while on a system with /proc the system's own walk
    says the same of the made-up id. Since co-final-product-335 each case
    holds the start's refusal whatever the second look says - the start's
    row 2 refuses a record whose living group nothing holds to be the
    product's - and the second look's own guards are held by
    test_co_late_tools_plugin.py's two zombie tests. In the fourth nothing
    is stood in:

    ``the-systems``: the probe answers that no group has the id
    (``_no_group_at``). The second look is the system's own and, with the
    product as written, is never asked.

    ``none-as-without-proc``: the same probe, and the second look stood in
    by what it answers where no /proc stands (True). With the product as
    written that stand-in is never reached: the case holds that the start
    refuses whatever the second look says, and it plays no real macOS. That
    the probe's answer alone decides is held by no case: with the probe
    swallowed the start gives the same refusal through its row 2, the check
    of the product's group, so the probe's row left the table (ORCH-2081).

    ``no-live-member-as-with-proc``: the probe is left to the recorder's
    swallow, as this test first had it (a group answers the probe), and the
    second look is stood in by what /proc tells of a group without a living
    member (False): the case holds the start's refusal whatever the second
    look says, and the second look's dropping is held by
    test_co_late_tools_plugin.py::
    test_a_zombie_is_not_a_live_process_or_group, which turns red under it.

    ``the-base-world-with-proc``: this test as it first stood, kept for a
    system with /proc and skipped where /proc is no folder: the probe is
    left to the recorder's swallow and the second look is the system's own
    walk of /proc, which finds no member of the made-up group. The case
    holds the start's refusal whatever that walk says, and the walk's own
    guard is held by test_co_late_tools_plugin.py::
    test_a_live_group_with_a_zombie_member_is_live, which turns red under
    the walk's break.

    NO CASE REACHES ROW 2 OF THE START'S LOOP (the row that answers ok for a
    product that reads as running), SO THE HOSTED macOS LEG READS GREEN. No
    case says anything of a recorded id whose group lives: a living process
    that leads its own group and was born after the record's mark (a process
    id come round since). Since co-final-product-335, the cure of ORCH-1669,
    the start's row 2 answers ok over a running record only where its living
    group is held to be the product's by the stop's own judgement, and
    refuses with this sentence otherwise. The hosted macOS leg of the run
    48047563029 read from this test as it first stood a start that answered
    ok over a record whose group nothing held to be the product's: the
    swallowed probe, and without /proc a second look that answers True, made
    the made-up group read as alive. A test of that world is not this
    test."""
    if second_look == "the-base-world-with-proc":
        pass  # nothing stood in: the recorder's swallow, the system's own walk
    elif second_look == "no-live-member-as-with-proc":
        monkeypatch.setattr(jobs, "group_has_live_member", lambda pgid: False)
    else:
        _no_group_at(monkeypatch, signal_recorder, SOUND_ID)
        if second_look == "none-as-without-proc":
            monkeypatch.setattr(jobs, "group_has_live_member", lambda pgid: True)
    monkeypatch.setattr(env_module, "_STARTING_WAIT", 0.2)
    root = root_of(tmp_path)
    worktree = env_module._worktree_dir(root, "prod229")
    Path(worktree).mkdir(parents=True, exist_ok=True)
    store = _make_store(tmp_path)
    key = job_key("env", "prod229", "")
    lock_path = store / f"{key}.lock"
    record = {
        "v": 1,
        "key": key,
        "kind": "product",
        "command": "true",
        "subject": "prod229",
        "commit": "",
        "state": "running",
        "created": "2026-12-07T00:00:00Z",
        "started": "2026-12-07T00:00:00Z",
        "finished": None,
        "pid": SOUND_ID,
        "nonce": "nonce229nonce229",
        "session_id": None,
        "agent_id": "recorder-229",
        "port": 28101,
        "url": "http://127.0.0.1:28101",
        "cwd": str(worktree),
        "leader_start": MARK,
    }
    (store / f"{key}.json").write_text(json.dumps(record), encoding="utf-8")
    with _hold(lock_path):
        monkeypatch.setattr(jobs, "_leader_start_now", lambda pid: MARK + 1)
        answer, code = env_module.start(root, "prod229", None)
    assert code == 1, answer  # a red here shows which row of the loop answered
    assert answer["ok"] is False
    assert answer["error"] == (
        "the product lock stays held: " + SENTENCE_BODY.format(lock=str(lock_path))
    )
    assert signal_recorder.nothing_for(SOUND_ID) or all(
        sig == 0 for _where, _pid, sig in signal_recorder.calls_for(SOUND_ID)
    ), signal_recorder.calls_for(SOUND_ID)


def test_the_next_start_refuses_where_the_mark_says_the_products_and_no_group_lives(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, signal_recorder
):
    """The refusing row's other branch refuses too where a record stands.

    The leader's start mark as the system gives it is the record's
    (``_leader_start_now`` stood in), so the recorded group is held to be the
    product's and the sentence is not owed; the signal-zero probe answers
    that no group has the recorded id (``_no_group_at``), so no row that
    needs a living group answers. The lock is held by a descriptor of the
    test: the start waits and refuses, exit 1, its error beginning with the
    base's words (which words follow them is not this test's), and it
    delivers no signal (ORCH-1626: red where that branch answers ok for a
    record)."""
    _no_group_at(monkeypatch, signal_recorder, SOUND_ID)
    monkeypatch.setattr(jobs, "_leader_start_now", lambda pid: MARK)
    monkeypatch.setattr(env_module, "_STARTING_WAIT", 0.2)
    root = root_of(tmp_path)
    worktree = env_module._worktree_dir(root, "prod229")
    Path(worktree).mkdir(parents=True, exist_ok=True)
    store = _make_store(tmp_path)
    key = job_key("env", "prod229", "")
    record = {
        "v": 1, "key": key, "kind": "product", "command": "true",
        "subject": "prod229", "commit": "", "state": "running",
        "created": "2026-12-07T00:00:00Z", "started": "2026-12-07T00:00:00Z",
        "finished": None, "pid": SOUND_ID, "nonce": "nonce229nonce229",
        "session_id": None, "agent_id": "recorder-229", "port": 28101,
        "url": "http://127.0.0.1:28101", "cwd": str(worktree), "leader_start": MARK,
    }  # the record of the test above, key for key
    (store / f"{key}.json").write_text(json.dumps(record), encoding="utf-8")
    with _hold(store / f"{key}.lock"):
        answer, code = env_module.start(root, "prod229", None)
    assert code == 1, answer
    assert answer["ok"] is False
    assert answer["error"].startswith("the product lock stays held: "), answer
    assert all(sig == 0 for _where, _pid, sig in signal_recorder.calls), signal_recorder.calls


def test_the_next_start_keeps_the_base_words_for_an_unrecorded_holder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Without a record the refusal keeps the base's words (ORCH-1310 moves
    only the cell where the record's group could not be told)."""
    monkeypatch.setattr(env_module, "_STARTING_WAIT", 0.2)
    root = root_of(tmp_path)
    worktree = env_module._worktree_dir(root, "prod229")
    Path(worktree).mkdir(parents=True, exist_ok=True)
    store = _make_store(tmp_path)
    key = job_key("env", "prod229", "")
    with _hold(store / f"{key}.lock"):
        answer, code = env_module.start(root, "prod229", None)
    assert code == 1
    assert answer["error"] == (
        "the product lock stays held: "
        f"{store / f'{key}.lock'} is held by a process the tool did not record"
    )


# ---------------------------------------------------------------------------
# The reads the rule rests on are the system's own: real children, real
# /proc, no signal delivered anywhere.


@pytest.mark.skipif(
    not Path("/proc").is_dir(), reason="the /proc reads are Linux's (ORCH-1310)"
)
def test_the_system_reads_ground_the_rule(
    tmp_path: Path, signal_recorder, monkeypatch: pytest.MonkeyPatch
):
    """Real reads: a holder is found by device and inode; a non-holder is not.

    The children here are the test's own, held by their ``Popen`` handles
    and ended through them; the recorder stands behind every call, so no
    signal is ever delivered."""
    lock = tmp_path / "prod.lock"
    lock.touch()
    holder = subprocess.Popen(
        [
            sys.executable, "-B", "-c",
            "import os, sys, time; os.open(sys.argv[1], os.O_RDWR); time.sleep(30)",
            str(lock),
        ],
        start_new_session=True,
    )
    plain = subprocess.Popen(
        [sys.executable, "-B", "-c", "import time; time.sleep(30)"],
        start_new_session=True,
    )
    try:
        time.sleep(0.6)
        # a member of the holder's group holds the lock file open
        assert jobs._members_holding(holder.pid, lock) is True
        # the plain child's group holds nothing
        assert jobs._members_holding(plain.pid, lock) is False
        # an empty group holds nothing
        assert jobs._members_holding(SOUND_ID, lock) is False
        # a gone lock file tells nothing
        assert jobs._members_holding(holder.pid, tmp_path / "missing.lock") is False
        # the mark read at birth is the one the system gives now
        stat = Path(f"/proc/{holder.pid}/stat").read_text()
        born = int(stat.rpartition(")")[2].split()[19])
        assert jobs._leader_start_now(holder.pid) == born
        # clause (a) against the real reads: mark matches -> the product's
        assert jobs._products_group(holder.pid, born, lock) is True
        assert jobs._products_group(holder.pid, born + 1, lock) is False
    finally:
        _REAL_KILL(holder.pid, signal.SIGTERM)
        holder.wait(timeout=10)
        _REAL_KILL(plain.pid, signal.SIGTERM)
        plain.wait(timeout=10)
    # the leader ended through its own handle: the mark is gone, the group
    # holds nothing, and the rule answers (b) against the real reads
    assert jobs._leader_start_now(holder.pid) is None
    assert jobs._members_holding(holder.pid, lock) is False


def test_the_rule_refuses_what_orch_1138_refuses(signal_recorder):
    """Nothing the older rule refuses is admitted by the newer one."""
    assert jobs._products_group(1, MARK, Path("/nonexistent")) is False
    assert jobs._products_group(0, MARK, Path("/nonexistent")) is False
    assert jobs._products_group(-1, MARK, Path("/nonexistent")) is False
    assert jobs._products_group(True, MARK, Path("/nonexistent")) is False
    assert jobs._products_group("1", MARK, Path("/nonexistent")) is False
    assert jobs._products_group(None, MARK, Path("/nonexistent")) is False
    assert jobs._products_group(os.getpgrp(), MARK, Path("/nonexistent")) is False
    assert jobs._products_group(os.getpid(), MARK, Path("/nonexistent")) is False
    assert signal_recorder.nothing_for(os.getpgrp())


# ---------------------------------------------------------------------------
# The page: the sentence the person meets.


def test_the_stop_page_carries_the_sentence():
    text = design_path("commands/env-stop.md").read_text(encoding="utf-8")
    normed = " ".join(text.split())
    assert "holds the recorded process group to be the product's" in normed
    assert "leader's start mark as the system gives it" in normed
    assert "a living member of the recorded group holds the product's lock file open" in normed
    assert "nothing is signalled, the record stays" in normed
    assert "its process group could not be told from the record" in normed
    assert "the person ends it by hand" in normed
    # the mark's macOS source, and clause (b)'s limit there (K6)
    assert "it comes from the process table" in normed
    assert "a product whose run command left its group is ended by hand" in normed
    # clause (b)'s second source on such a system, and the tool's silence (ORCH-1401)
    assert "the member read of the second clause is told by the system's own" in normed
    assert "the holders of the lock file are asked of it" in normed
    assert "where the tool does not answer nothing is admitted" in normed
    # the start's refusal words in full, not the round's jargon (C2-2)
    assert "the product lock stays held: " in normed
    # the mixed stop: the stopped listed, the sentence kept, exit 1
    assert "lists the products it stopped and carries the sentence" in normed
    assert "the exit status says the stop did not finish" in normed
