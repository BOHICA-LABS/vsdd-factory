"""Round co-final-product-335: the start's row 2 asks whose the group is (ORCH-1669).

Where the product lock of a subject is held and the store's record says
``running`` at the head, the start's row 2 used to answer ``ok`` - exit 0 -
on ``_group_alive`` alone: a living process that leads its own living group
but was born after the record's start mark (a process id come round since)
was answered as the product. The page of ``env stop`` says the next start
refuses with the sentence while such a holder lives. The round asks row 2
the judgement the stop's rows already signal by
(``gates/jobs.py::``_products_group``: clause (a) the leader's start mark
against the record's, clause (b) the leader gone and a living member of the
group holding the product's lock file open); where the group lives and is
not shown to be the product's, the start refuses at once with the page's
sentence, exit 1, and launches nothing and signals nothing. Measured on the
base through the real ``vsdd env start`` on Linux (2026-12-08): a record
whose id named a later-born process answered ``{ok: true, ready: false}``,
exit 0, while ``_products_group`` answered False for the same world.

SAFETY OF THIS FILE (the round's first duty, as rounds 208 and 229): the
autouse fixture replaces ``os.killpg`` and ``os.kill`` for every test - the
recorder records and passes NOTHING on to the real ``os``, so no signal ever
reaches an id read from a record, a file or another process's output, and no
id of 1, 0, -1 or the caller's own group is ever signalled. The unit-shape
tests start no child: their worlds stand on records of the test and on the
stood-in system reads (``_leader_start_now``, ``_members_holding``,
``_group_alive``). The real-reads tests (Linux; ``/proc`` walked) keep
only the test's own children alive, held by their ``Popen`` handles and
ended through them - the leader reaped through his, the member ended at
the closing of the test's pipe - and deliver no signal: the start's
refusal path makes no signal call, and the recorder stands behind every
probe besides.
"""

from __future__ import annotations

import fcntl
import json
import os
import signal
import subprocess
import time
from pathlib import Path

import pytest

from vsdd.gates import env as env_module
from vsdd.gates import jobs
from vsdd.gates.jobs import (
    job_key,
    root_of,
    store_of,
)

SOUND_ID = 214_748_000  # taken from nothing real: the recorder never passes it on
#: The mark a record of this round carries - a plain stand-in, answered by
#: the patched ``_leader_start_now``, never read from a real process.
MARK = 42_000_000
#: The real ``os.kill``, taken before the autouse fixture stands in: the
#: teardown of this file's own real child ends it through its handle with it.
_REAL_KILL = os.kill
#: The sentence's body: the lock named, the group untold, the by-hand act -
#: the words the page gives the next start while the holder lives.
SENTENCE_BODY = (
    "a process of the product still holds its lock at {lock} but its process "
    "group could not be told from the record; end it by hand"
)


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


# ---------------------------------------------------------------------------
# Worlds: a store, a running product record at the head, a held lock.


def _make_store(tmp_path: Path) -> Path:
    store = store_of(root_of(tmp_path))
    store.mkdir(parents=True, exist_ok=True)
    return store


def _running_record(store: Path, subject: str, port: int) -> tuple[str, dict, Path]:
    """A schema-valid running record at the head (commit "" of a plain tree).

    The record is the start loop's own read: kind product, this key, a port,
    a nonce, and the recorded id and mark the world under test turns on."""
    key = job_key("env", subject, "")
    record = {
        "v": 1,
        "key": key,
        "kind": "product",
        "command": "true",
        "subject": subject,
        "commit": "",
        "state": "running",
        "created": "2026-12-08T00:00:00Z",
        "started": "2026-12-08T00:00:00Z",
        "finished": None,
        "pid": SOUND_ID,
        "nonce": "nonce335nonce335",
        "session_id": None,
        "agent_id": "recorder-335",
        "port": port,
        "url": f"http://127.0.0.1:{port}",
        "cwd": str(store.parent),
        "leader_start": MARK,
    }
    (store / f"{key}.json").write_text(json.dumps(record), encoding="utf-8")
    return key, record, store / f"{key}.lock"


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


def _world(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    *,
    mark: object,
    members_hold: bool = False,
) -> tuple[Path, str, Path, dict, list, list, object]:
    """One start world: a record at the head, the lock held, the reads stood in.

    ``_group_alive`` is the test's own stand-in (the row's premise: the group
    lives); the whose-group reads are ``_leader_start_now`` (answered with
    ``mark``, or ``None`` for the leader-gone worlds) and
    ``_members_holding``. ``_launch_locked`` and ``stop_products`` are
    wrapped: the tests read from the wrappers whether the start launched or
    stopped anything. Returns the store, the key, the lock path, the record,
    the launch calls, the stop calls, and a callable that runs one
    ``env.start`` of the subject."""
    monkeypatch.setattr(env_module, "_group_alive", lambda pid: True)
    if mark is not None:
        monkeypatch.setattr(jobs, "_leader_start_now", lambda pid: mark)
    else:
        monkeypatch.setattr(jobs, "_leader_start_now", lambda pid: None)
    monkeypatch.setattr(jobs, "_members_holding", lambda pgid, lock: members_hold)
    monkeypatch.setattr(env_module, "probe_tool", lambda: None)
    # the subject's product runs in the integration worktree: it must exist
    Path(env_module._worktree_dir(root_of(tmp_path), "prod335")).mkdir(
        parents=True, exist_ok=True
    )
    store = _make_store(tmp_path)
    key, record, lock_path = _running_record(store, "prod335", 28101)
    launches: list = []
    stops: list = []
    original_launch = env_module._launch_locked
    original_stop = env_module.stop_products

    def launch_spy(*args, **kwargs):
        launches.append(args)
        return original_launch(*args, **kwargs)

    def stop_spy(*args, **kwargs):
        stops.append(kwargs)
        return original_stop(*args, **kwargs)

    monkeypatch.setattr(env_module, "_launch_locked", launch_spy)
    monkeypatch.setattr(env_module, "stop_products", stop_spy)

    def run_start():
        return env_module.start(root_of(tmp_path), "prod335", None)

    return store, key, lock_path, record, launches, stops, run_start


# ---------------------------------------------------------------------------
# World C: the recorded group lives, and is not shown to be the product's.


def test_a_living_impostor_at_the_head_refuses_with_the_sentence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, signal_recorder
):
    """A later-born process at the recorded id: the page's sentence, exit 1.

    The record says running at the head, the group of the recorded id lives,
    the mark says another process: the start refuses at once - nothing is
    launched, nothing is stopped, nothing is signalled, the record stays
    (ORCH-1669). Red on the base: the row answered ok, exit 0."""
    store, key, lock_path, record, launches, stops, run_start = _world(
        tmp_path, monkeypatch, mark=MARK + 1
    )
    with _hold(lock_path):
        answer, code = run_start()
    assert code == 1
    assert answer == {
        "ok": False,
        "error": (
            "the product lock stays held: " + SENTENCE_BODY.format(lock=str(lock_path))
        ),
        "log": str(store / f"{key}.log"),
    }
    assert launches == []  # nothing was launched beside the living holder
    assert stops == []  # the stop rows were never entered, the nonce unused
    assert (store / f"{key}.json").exists()  # the record stays
    assert signal_recorder.nothing_for(SOUND_ID), signal_recorder.calls_for(SOUND_ID)


@pytest.mark.skipif(
    not Path("/proc").is_dir(), reason="the /proc reads are Linux's (ORCH-1310)"
)
def test_the_real_reads_ground_the_start_refusal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, signal_recorder
):
    """World C with the system's own reads, and the true mark beside it.

    One real child of the test, leading its own living group, held by its
    ``Popen`` handle and ended through it: a record carrying a mark other
    than the child's is refused with the sentence; a record carrying the
    child's own mark - the product's world - is answered ok at exit 0. All
    the reads are real (Linux, ``/proc`` walked); no signal is delivered
    anywhere (ORCH-1669, measured on the base through the real command)."""
    store = _make_store(tmp_path)
    worktree = env_module._worktree_dir(root_of(tmp_path), "prod335")
    Path(worktree).mkdir(parents=True, exist_ok=True)
    child = subprocess.Popen(
        ["sleep", "120"], start_new_session=True
    )
    try:
        time.sleep(0.3)  # the child lives, its mark settled
        stat = Path(f"/proc/{child.pid}/stat").read_text(encoding="utf-8")
        born = int(stat.rpartition(")")[2].split()[19])
        assert jobs._leader_start_now(child.pid) == born
        assert env_module._group_alive(child.pid) is True  # signal 0 alone

        # a later-born process at the recorded id: the refusal, at once
        key, record, lock_path = _running_record(store, "prod335", 28102)
        record["pid"] = child.pid
        record["leader_start"] = born - 1  # the child was born after the mark
        (store / f"{key}.json").write_text(json.dumps(record), encoding="utf-8")
        with _hold(lock_path):
            answer, code = env_module.start(root_of(tmp_path), "prod335", None)
        assert code == 1
        assert answer["ok"] is False
        assert answer["error"] == (
            "the product lock stays held: " + SENTENCE_BODY.format(lock=str(lock_path))
        )
        # the signal-0 probes of _group_alive ride the recorder; no TERM, no KILL
        assert all(sig == 0 for _w, _p, sig in signal_recorder.calls_for(child.pid)), (
            signal_recorder.calls_for(child.pid)
        )

        # the product's own world - the mark is the leader's - answers ok
        key2, record2, lock2 = _running_record(store, "prod336", 28103)
        record2["pid"] = child.pid
        record2["leader_start"] = born
        (store / f"{key2}.json").write_text(json.dumps(record2), encoding="utf-8")
        monkeypatch.setattr(env_module, "probe_tool", lambda: None)
        with _hold(lock2):
            answer2, code2 = env_module.start(root_of(tmp_path), "prod336", None)
        assert code2 == 0
        assert answer2["ok"] is True
        assert answer2["pid"] == child.pid
        assert answer2["ready"] is False  # the look is off: no tool on the PATH
        assert all(sig == 0 for _w, _p, sig in signal_recorder.calls_for(child.pid)), (
            signal_recorder.calls_for(child.pid)
        )
    finally:
        _REAL_KILL(child.pid, signal.SIGTERM)
        child.wait(timeout=10)


# ---------------------------------------------------------------------------
# The kept worlds: a true product at the same commit is still answered ok.


def test_the_product_born_at_the_mark_is_answered(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, signal_recorder
):
    """Clause (a): the leader alive at the recorded mark - ok, exit 0."""
    store, key, lock_path, record, launches, stops, run_start = _world(
        tmp_path, monkeypatch, mark=MARK
    )
    with _hold(lock_path):
        answer, code = run_start()
    assert code == 0
    assert answer["ok"] is True
    assert answer["pid"] == SOUND_ID
    assert answer["ready"] is False  # no tool: one look, unanswered
    assert launches == []  # answered from the record, nothing launched


def test_the_leader_gone_a_member_holding_the_lock_is_answered(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, signal_recorder
):
    """Clause (b): the leader gone, a living member holds the lock - ok."""
    store, key, lock_path, record, launches, stops, run_start = _world(
        tmp_path, monkeypatch, mark=None, members_hold=True
    )
    with _hold(lock_path):
        answer, code = run_start()
    assert code == 0
    assert answer["ok"] is True
    assert answer["pid"] == SOUND_ID
    assert launches == []


def test_a_record_without_a_mark_and_a_living_leader_refuses(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, signal_recorder
):
    """No mark, the leader alive: (a) cannot compare, (b) needs him gone.

    The same judgement the stop's rows keep (a record without a mark is
    admitted by (b) alone) - the start refuses with the sentence instead of
    answering for a group nothing ties to the record."""
    store = _make_store(tmp_path)
    key, record, lock_path = _running_record(store, "prod335", 28101)
    del record["leader_start"]
    (store / f"{key}.json").write_text(json.dumps(record), encoding="utf-8")
    monkeypatch.setattr(env_module, "_group_alive", lambda pid: True)
    monkeypatch.setattr(jobs, "_leader_start_now", lambda pid: MARK)
    monkeypatch.setattr(jobs, "_members_holding", lambda pgid, lock: True)
    monkeypatch.setattr(env_module, "probe_tool", lambda: None)
    # the subject's product runs in the integration worktree: it must exist
    Path(env_module._worktree_dir(root_of(tmp_path), "prod335")).mkdir(
        parents=True, exist_ok=True
    )
    with _hold(lock_path):
        answer, code = env_module.start(root_of(tmp_path), "prod335", None)
    assert code == 1
    assert answer["error"] == (
        "the product lock stays held: " + SENTENCE_BODY.format(lock=str(lock_path))
    )
    assert (store / f"{key}.json").exists()
    assert signal_recorder.nothing_for(SOUND_ID), signal_recorder.calls_for(SOUND_ID)


def test_the_start_page_qualifies_the_row_two_answer():
    """The env-start page's row-2 clause names whose the group must be.

    The ORCH-1669 repair asked row 2 the judgement the stop's rows signal
    by, but the start's own page kept saying ``the lock held over a
    `running` record whose process group lives at this commit - answered``
    with no qualification (co-final-product-335-C1-1, found by the round's
    independent check on 2026-12-08). This is the check that would have
    caught it: the page's row-2 clause, its at-once refusal and its
    failure-list shape are pinned as the code now behaves (the code side is
    the impostor test above and its rows of breaks)."""
    from tests.design import design_path

    text = " ".join(
        design_path("commands/env-start.md").read_text(encoding="utf-8").split()
    )  # the prose is hard-wrapped
    # row 2: answered only where the living group is held to be the product's
    assert (
        "the lock held over a `running` record whose process group lives at "
        "this commit and is held to be the product's by the judgement of "
        "[[command:env-stop]] (a process with the recorded id born at the "
        "recorded mark, or, that process gone, a living member of the group "
        "holding the lock)"
    ) in text, "env-start.md does not qualify the row-2 answer"
    # where the group lives and is not held to be the product's: the refusal
    assert (
        "refused at once with `the product lock stays held: ` followed by "
        "the sentence of [[command:env-stop]], nothing launched, nothing "
        "signalled, the record kept"
    ) in text, "env-start.md does not name the row-2 guard's refusal"
    # the failure list carries the second shape of the same refusal
    assert (
        "or, where the record names a process id and its group, living or "
        "gone, could not be told to be the product's, the same words followed "
        "by the sentence of [[command:env-stop]]"
    ) in text, "env-start.md's failure list does not carry the guarded refusal"


# ---------------------------------------------------------------------------
# The head's worlds (ORCH-1773): the guard of row 2 is asked with a head too.

#: The head the starts of this section are asked at: a shape
#: ``baseline._HEAD_RE`` takes - forty lower-case hexadecimal characters.
#: It is a commit of no repository: the world's head reads are stood in
#: beside the whose-group ones.
_HEAD = "b" * 40


def _head_world(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *, mark: object
) -> tuple[Path, str, Path, list, list, list, object]:
    """One start world at a head: a record at the head, the lock held.

    The world of a start with ``--head`` - the gates' own start of a
    subject that is no story, whose product runs in the integration
    worktree. The whose-group reads stand in as they do in ``_world``; the
    head's own reads stand in beside them, for the world is the guard's,
    not git's: ``_head_refused`` admits the head and ``_head`` reads it at
    the tree. ``_launch_locked``, ``_launch_at`` and ``stop_products`` are
    recorded, never called - row 2 answers from the record, the refusal
    path neither launches nor stops. Returns the store, the key, the lock
    path, the launch calls, the launch-at calls, the stop calls, and a
    callable that runs one ``env.start`` of the subject at the head."""
    monkeypatch.setattr(env_module, "_group_alive", lambda pid: True)
    if mark is not None:
        monkeypatch.setattr(jobs, "_leader_start_now", lambda pid: mark)
    else:
        monkeypatch.setattr(jobs, "_leader_start_now", lambda pid: None)
    # clause (a) decides in these worlds: the member read is never asked
    monkeypatch.setattr(jobs, "_members_holding", lambda pgid, lock: False)
    monkeypatch.setattr(env_module, "probe_tool", lambda: None)
    monkeypatch.setattr(env_module, "_head", lambda worktree: _HEAD)
    monkeypatch.setattr(env_module, "_head_refused", lambda *args, **kwargs: "")
    # the subject's product runs in the integration worktree: it must exist
    Path(env_module._worktree_dir(root_of(tmp_path), "prod335")).mkdir(
        parents=True, exist_ok=True
    )
    store = _make_store(tmp_path)
    key, record, lock_path = _running_record(store, "prod335", 28104)
    record["commit"] = _HEAD  # the start is asked at the head; the record says it
    (store / f"{key}.json").write_text(json.dumps(record), encoding="utf-8")
    launches: list = []
    at_launches: list = []
    stops: list = []
    original_launch = env_module._launch_locked
    original_stop = env_module.stop_products

    def launch_spy(*args, **kwargs):
        launches.append(args)
        return original_launch(*args, **kwargs)

    def launch_at_spy(*args, **kwargs):
        at_launches.append(args)
        return None  # unreachable on the mark: a record's world answers or refuses

    def stop_spy(*args, **kwargs):
        stops.append(kwargs)
        return original_stop(*args, **kwargs)

    monkeypatch.setattr(env_module, "_launch_locked", launch_spy)
    monkeypatch.setattr(env_module, "_launch_at", launch_at_spy)
    monkeypatch.setattr(env_module, "stop_products", stop_spy)

    def run_start():
        return env_module.start(root_of(tmp_path), "prod335", None, head=_HEAD)

    return store, key, lock_path, launches, at_launches, stops, run_start


def test_a_start_with_a_head_refuses_a_living_impostor(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, signal_recorder
):
    """A start with a head, a later-born process at the recorded id: exit 1.

    The row-2 guard is asked where a head is given too (ORCH-1773): the
    record says running at the head, the group of the recorded id lives,
    the mark says another process - the start refuses at once with the
    page's sentence; nothing is launched, nothing is stopped, nothing is
    signalled, the record stays. Red on the break that asks the guard only
    where no ``--head`` is given: a start with a head answered ok, exit 0,
    over the living impostor."""
    store, key, lock_path, launches, at_launches, stops, run_start = _head_world(
        tmp_path, monkeypatch, mark=MARK + 1
    )
    with _hold(lock_path):
        answer, code = run_start()
    assert code == 1
    assert answer == {
        "ok": False,
        "error": (
            "the product lock stays held: " + SENTENCE_BODY.format(lock=str(lock_path))
        ),
        "log": str(store / f"{key}.log"),
    }
    assert launches == []  # nothing was launched beside the living holder
    assert at_launches == []  # nothing was forced to the head either
    assert stops == []  # the stop rows were never entered, the nonce unused
    assert (store / f"{key}.json").exists()  # the record stays
    assert signal_recorder.nothing_for(SOUND_ID), signal_recorder.calls_for(SOUND_ID)


def test_a_true_product_at_the_head_is_answered_with_the_head(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, signal_recorder
):
    """A start with a head, the leader born at the mark: ok, the head named.

    The same guard passed: the holder's product is the answer, exit 0, and
    the answer names the head it was asked at (row 2's last clause). Kept
    green on the break that asks the guard only without a head: there the
    answer is right, for the wrong reason - the first head test is the one
    that guard's row holds."""
    store, key, lock_path, launches, at_launches, stops, run_start = _head_world(
        tmp_path, monkeypatch, mark=MARK
    )
    with _hold(lock_path):
        answer, code = run_start()
    assert code == 0
    assert answer["ok"] is True
    assert answer["pid"] == SOUND_ID
    assert answer["head"] == _HEAD
    assert answer["ready"] is False  # no tool: one look, unanswered
    assert launches == []  # answered from the record, nothing launched
    assert at_launches == []
    assert stops == []


@pytest.mark.skipif(
    not Path("/proc").is_dir(), reason="the /proc reads are Linux's (ORCH-1310)"
)
def test_the_real_reads_answer_a_member_holding_after_the_leader_is_gone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, signal_recorder
):
    """Clause (b) with the system's own reads: the member holds - answered.

    A child of the test leads its own group and leaves at once; the test
    reaps him through his ``Popen`` handle. The member - a child of the
    leader, of the test's group's own session - holds the product lock open
    by a descriptor inherited at his fork, and ends when the test closes
    the pipe she gave the leader: no signal is delivered anywhere, by id or
    by handle (ORCH-1773, measured on the base through this world). Red on
    the break that asks the judgement of the log in the place of the lock:
    a true product whose member holds the lock was refused with the
    sentence instead of answered."""
    store = _make_store(tmp_path)
    worktree = env_module._worktree_dir(root_of(tmp_path), "prod337")
    Path(worktree).mkdir(parents=True, exist_ok=True)
    key, record, lock_path = _running_record(store, "prod337", 28106)
    lock_path.touch()  # the lock stands before the leader's fork opens it
    # the member: he waits on the test's pipe, read through the fd it is
    # dup'd to - a shell's background list is given /dev/null as its input
    member_sh = tmp_path / "member.sh"
    member_sh.write_text("read -r _ 0<&3\n", encoding="utf-8")
    # the leader: the lock on fd 8, the member forked with it and with the
    # pipe's read end on fd 3, then this shell leaves at once
    leader_sh = tmp_path / "leader.sh"
    leader_sh.write_text(
        'exec 3<&0\nexec 8< "$1"\n/bin/sh "$2" 3<&3 8<&8 &\n', encoding="utf-8"
    )
    leader = subprocess.Popen(
        ["/bin/sh", str(leader_sh), str(lock_path), str(member_sh)],
        stdin=subprocess.PIPE,
        start_new_session=True,
    )
    try:
        # the member is up: of the leader's group, holding the lock open
        deadline = time.monotonic() + 10.0
        while not jobs._members_holding(leader.pid, lock_path):
            assert time.monotonic() < deadline, "the member never showed with the lock"
            time.sleep(0.05)
        record["pid"] = leader.pid  # the record names the leader the start judges
        (store / f"{key}.json").write_text(json.dumps(record), encoding="utf-8")
        leader.wait(timeout=10)  # the leader leaves; the test reaps him
        assert jobs._leader_start_now(leader.pid) is None  # he is gone: clause (b)
        assert env_module._group_alive(leader.pid) is True  # the member holds the group
        monkeypatch.setattr(env_module, "probe_tool", lambda: None)
        with _hold(lock_path):
            answer, code = env_module.start(root_of(tmp_path), "prod337", None)
        assert code == 0
        assert answer["ok"] is True
        assert answer["pid"] == leader.pid
        assert answer["ready"] is False  # the look is off: no tool on the PATH
        # the signal-0 probes of _group_alive ride the recorder; no TERM, no KILL
        assert all(sig == 0 for _w, _p, sig in signal_recorder.calls_for(leader.pid)), (
            signal_recorder.calls_for(leader.pid)
        )
    finally:
        leader.stdin.close()  # the member ends at EOF on the test's pipe
        end = time.monotonic() + 10.0
        while jobs._members_holding(leader.pid, lock_path) and time.monotonic() < end:
            time.sleep(0.05)  # a bounded drain: the read end is only the member's
