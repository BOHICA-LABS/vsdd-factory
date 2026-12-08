"""Round co-final-product-208: the stop's rule for a recorded id (ORCH-1138).

A product's stop takes the process id from the product's record in the
project's local jobs store - a file. A record that is damaged, written by
hand or forged can hold a process id of 1, and ``os.killpg(1, sig)`` is
``kill(-1, sig)`` on Linux: a signal to every process the person owns. The
round gives the product one rule with one home in ``vsdd.gates.jobs``: a
recorded process or group id is signalled only where it is an integer
greater than 1 and is neither the caller's own process group nor the
caller's own process; anything else is a record that names no product -
nothing is signalled, the record stays and the stop does not report it
stopped (the words the stop already has, ``no product was stopped``)
while its product lock is held; a record whose lock is free is removed
as stale, as any other.

SAFETY OF THIS FILE (the round's first duty): no test here ever lets a real
signal reach an id of 1 or less, a negative number, the test process's own
group or the test process itself - or any other id. The autouse fixture
below replaces ``os.killpg`` and ``os.kill`` for the whole test before the
product is called: the recorder records every call and passes nothing on to
the real ``os``, whatever the product asks - the rule's tests start no
child, so nothing real is ever signalled from this file. The fixture's own
test calls the recorder directly, never the product.

What the base (434b7bcb) would have signalled, said from the recorder and
never from a real call: for a recorded pid of ``1`` (or ``True``, which the
base takes as 1, since ``isinstance(True, int)`` holds), ``stop_products``,
``_terminate`` and ``stop_group`` each ask ``killpg(1, SIGTERM)`` and then
``killpg(1, SIGKILL)`` - on Linux a signal to every process the person
owns; ``stop_products`` with the caller's own group or pid likewise. For
``0``, ``-1``, ``'1'``, ``1.0`` and ``None`` the base's old
``pid > 0`` / ``isinstance`` guards already made no call. The probes
``_pid_alive`` and ``_group_alive`` deliver no signal (signal 0) and keep
their own judgement (a landed test of another unit holds that the caller's
own pid and group read alive); the rule answers the signal places only.
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
from pathlib import Path

import pytest

from tests.design import design_path

from vsdd.export import engine
from vsdd.gates import jobs
from vsdd.gates.jobs import (
    JobSpec,
    _terminate,
    job_key,
    root_of,
    stop_products,
    store_of,
)

SOUND_ID = 214_748_000  # taken from nothing real: the recorder never passes it on
BY_HAND = "no product was stopped"  # the words the stop already have (gates/env.py)
#: The leader start mark a record of this round carries (ORCH-1310): a plain
#: stand-in value, read back by the patched ``_leader_start_now``, never by a
#: real ``/proc`` walk.
MARK_208 = 42_000_000


# ---------------------------------------------------------------------------
# The recorder (the fixture is written first, before every test of the rule).


class SignalRecorder:
    """Every ``os.killpg`` / ``os.kill`` of the test, recorded, none passed on.

    Record only, by construction (co-final-product-208-C1-1; the round's
    ruling S2): the rule's tests start no child, so no call is ever handed to
    the real ``os`` and nothing real is ever signalled from this file.
    """

    def __init__(self) -> None:
        self.calls: list[tuple[str, object, int]] = []

    def killpg(self, pid: object, sig: int, *args: object) -> None:
        self.calls.append(("killpg", pid, sig))

    def kill(self, pid: object, sig: int, *args: object) -> None:
        self.calls.append(("kill", pid, sig))

    # -- readings ----------------------------------------------------------
    def calls_for(self, pid: object) -> list[tuple[str, object, int]]:
        return [call for call in self.calls if call[1] == pid]

    def nothing_for(self, pid: object) -> bool:
        return not self.calls_for(pid)

    def signals(self) -> list[tuple[str, object, int]]:
        """What was SENT, to any id: a probe (signal 0) asks whether an id
        lives and sends nothing, so it is passed over, on every system
        (ORCH-1389)."""
        return [call for call in self.calls if call[2] != 0]

    def signals_for(self, pid: object) -> list[tuple[str, object, int]]:
        return [call for call in self.signals() if call[1] == pid]


@pytest.fixture(autouse=True)
def signal_recorder(monkeypatch: pytest.MonkeyPatch):
    """Stand BEFORE the product in every test of this file.

    ``os.killpg`` and ``os.kill`` are replaced for the whole test: the
    recorder records and passes nothing on to the real ``os`` at all - the
    rule's tests start no child, so nothing real is ever signalled. It also
    shortens the product's waits, which otherwise run out in full on a lock
    the test itself holds.
    """
    recorder = SignalRecorder()
    monkeypatch.setattr(os, "killpg", recorder.killpg)
    monkeypatch.setattr(os, "kill", recorder.kill)
    monkeypatch.setattr(jobs, "AFTER_KILL_WAIT", 0.05)
    monkeypatch.setattr(engine, "STOP_GRACE_SECONDS", 0.05)
    yield recorder


def test_the_recorder_swallows_the_ids_that_name_no_product(signal_recorder):
    """The fixture's own test, on the recorder directly, never the product.

    ``os.killpg(1, sig)`` is ``kill(-1, sig)`` on Linux and would end every
    process the person owns; the patched ``os`` calls of this file must
    swallow 1, 0, -1, the own group and the own pid whatever the product asks.
    The recorder is record only by construction (C1-1): it can pass nothing
    on, and no pass-through machinery remains to keep honest.
    """
    os.killpg(1, signal.SIGTERM)
    os.killpg(0, signal.SIGTERM)
    os.killpg(-1, signal.SIGTERM)
    os.killpg(os.getpgrp(), signal.SIGTERM)
    os.kill(1, signal.SIGTERM)
    os.kill(0, signal.SIGTERM)
    os.kill(-1, signal.SIGTERM)
    os.kill(os.getpid(), signal.SIGTERM)
    os.killpg(SOUND_ID, signal.SIGTERM)  # unregistered: swallowed too
    assert len(signal_recorder.calls) == 9
    assert not hasattr(signal_recorder, "register_child")


# ---------------------------------------------------------------------------
# Stores, records and locks: a record that holds 1 is written only under the
# test's tmp_path, and read only by the in-process call of the test (S4).


def _make_store(tmp_path: Path) -> Path:
    store = store_of(root_of(tmp_path))
    store.mkdir(parents=True, exist_ok=True)
    return store


def _product_record(store: Path, stem: str, pid: object) -> tuple[str, Path]:
    """A product record with the pid under test; returns its key and path."""
    key = job_key(f"stop-{stem}", "subject-208", "commit-208")
    record = {
        "key": key,
        "kind": "product",
        "subject": "subject-208",
        "port": 59999,
        "pid": pid,
        "state": "running",
        "agent_id": "recorder-208",
        # The stop's held-to-be-the-product's rule (ORCH-1310) reads this
        # mark beside the pid; the tests that must signal patch the mark
        # reader to answer it.
        "leader_start": MARK_208,
    }
    path = store / f"{key}.json"
    path.write_text(json.dumps(record), encoding="utf-8")
    return key, path


def _hold(path: Path):
    """A held lock file, by a descriptor of the test's own: no product starts."""

    class Held:
        def __enter__(self):
            import fcntl

            self.fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o644)
            fcntl.flock(self.fd, fcntl.LOCK_EX)
            return self

        def __exit__(self, *exc):
            import fcntl

            fcntl.flock(self.fd, fcntl.LOCK_UN)
            os.close(self.fd)
            return False

    return Held()


BAD_IDS = (1, 0, -1, True, "1", 1.0, None, os.getpgrp(), os.getpid())


def test_may_signal_the_rule_itself():
    """The rule, one home: an int (never a bool) greater than 1, not the
    caller's own group, not the caller's own process."""
    from vsdd.gates.jobs import _may_signal  # the one home must exist (red on the base)

    assert _may_signal(1) is False
    assert _may_signal(0) is False
    assert _may_signal(-1) is False
    assert _may_signal(True) is False  # the base took True as 1
    assert _may_signal("1") is False
    assert _may_signal(1.0) is False
    assert _may_signal(None) is False
    assert _may_signal(os.getpgrp()) is False
    assert _may_signal(os.getpid()) is False
    assert _may_signal(SOUND_ID) is True


# ---------------------------------------------------------------------------
# (i) stop_products: the guard asked in place of ``pid > 0``.


@pytest.mark.parametrize("pid_value", BAD_IDS, ids=repr)
def test_stop_products_signals_nothing_for_a_record_that_names_no_product(
    tmp_path: Path, signal_recorder, pid_value
):
    store = _make_store(tmp_path)
    key, _record_path = _product_record(store, "sp-" + repr(pid_value), pid_value)
    with _hold(store / f"{key}.lock"):
        stopped = stop_products(root_of(tmp_path), grace=0.0)
    assert stopped == []  # the stop does not name it
    assert (store / f"{key}.json").exists()  # the record stays
    assert signal_recorder.nothing_for(pid_value), signal_recorder.calls_for(pid_value)


def test_stop_products_removes_a_free_locked_record_that_names_no_product(
    tmp_path: Path, signal_recorder
):
    """A pid-1 record whose product lock is FREE is removed as stale.

    stop_products deletes every matching record whose lock is free before it
    reads the pid, so such a record is not kept: the page says so since this
    round (co-final-product-208-C1-3). Nothing is signalled, the record is
    gone, and the stop returns [].
    """
    store = _make_store(tmp_path)
    key, record_path = _product_record(store, "sp-free", 1)
    # The free lock a product that ended leaves behind (C2-2): made here, so
    # the last assertion measures the stop's removal of it, not nothing.
    (store / f"{key}.lock").touch()
    assert (store / f"{key}.lock").exists()
    stopped = stop_products(root_of(tmp_path), grace=0.0)
    assert stopped == []  # the stop does not name it
    assert not record_path.exists()  # removed as stale, as any other
    assert not (store / f"{key}.lock").exists()
    assert signal_recorder.nothing_for(1), signal_recorder.calls_for(1)


def test_stop_products_asks_the_sound_pid_as_the_base_does(
    tmp_path: Path, signal_recorder, monkeypatch: pytest.MonkeyPatch
):
    """A sound recorded pid is TERMed and KILLed as a group, exactly as the
    base asked it: one comparison is all the rule costs."""
    monkeypatch.setattr(jobs, "_leader_start_now", lambda pid: MARK_208)
    store = _make_store(tmp_path)
    key, _record_path = _product_record(store, "sp-sound", SOUND_ID)
    with _hold(store / f"{key}.lock"):
        stopped = stop_products(root_of(tmp_path), grace=0.0)
    assert stopped == []  # the lock is still held by the test: not reported
    assert (store / f"{key}.json").exists()
    assert signal_recorder.calls_for(SOUND_ID) == [
        ("killpg", SOUND_ID, signal.SIGTERM),
        ("killpg", SOUND_ID, signal.SIGKILL),
    ]


def test_env_stop_speaks_the_words_the_stop_already_has(
    tmp_path: Path, signal_recorder
):
    """A record that names no product is the negative answer, no new refusal.

    gates/env.py's stop with nothing stopped answers
    ``{"ok": false, "stopped": [], "error": "no product was stopped"}``, exit 1:
    the words a person meets for a record whose pid names no product.
    """
    from vsdd.gates import env as env_module

    store = _make_store(tmp_path)
    key, _record_path = _product_record(store, "sp-words", 1)
    with _hold(store / f"{key}.lock"):
        answer, code = env_module.stop(root_of(tmp_path), None, terminal=True)
    assert answer == {"ok": False, "stopped": [], "error": BY_HAND}
    assert code == 1
    assert signal_recorder.nothing_for(1)


# ---------------------------------------------------------------------------
# (ii) the worker-gone branch of attach: the guard asked in place of
# ``orphan > 0``, the cmd lock and the leader check staying after it.


def _loss_world(tmp_path: Path, stem: str, command_pgid: object):
    """A store whose record says a worker was lost mid-command (in tmp_path)."""
    store = _make_store(tmp_path)
    spec = JobSpec(
        command="true",
        subject="lost-worker-208",
        commit="commit-208",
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
        "command_pgid": command_pgid,
        "command_started": "2026-12-07T00:00:00Z",
        "leader_start": MARK_208,
        "starts": 1,
        "nonce": "nonce-208",
        "pid": SOUND_ID,
    }
    (store / f"{key}.json").write_text(json.dumps(record), encoding="utf-8")
    (store / f"{key}.log").touch()
    (store / f"{key}.result.json").unlink(missing_ok=True)
    # The cmd lock is held by the command's tree of the lost attempt: here a
    # descriptor of the test's own, no product started (the branch's ask).
    return store, spec, key, store / f"{key}.cmd.lock"


@pytest.mark.parametrize("pid_value", BAD_IDS, ids=repr)
def test_attach_kills_nothing_for_a_recorded_group_that_names_no_product(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, signal_recorder, pid_value
):
    monkeypatch.setattr(jobs, "_leader_begun_near", lambda *a, **k: True)
    monkeypatch.setattr(jobs, "_spawn_worker", lambda *a, **k: None)
    store, spec, _key, cmd_lock = _loss_world(tmp_path, repr(pid_value), pid_value)
    with _hold(cmd_lock):
        outcome = jobs.attach(root_of(tmp_path), spec, wait=2, retry="retry-208")
    assert isinstance(outcome, jobs.Outcome)
    assert signal_recorder.nothing_for(pid_value), signal_recorder.calls_for(pid_value)


def test_attach_asks_the_sound_group_as_the_base_does(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, signal_recorder
):
    monkeypatch.setattr(jobs, "_leader_begun_near", lambda *a, **k: True)
    monkeypatch.setattr(jobs, "_leader_start_now", lambda pid: MARK_208)
    monkeypatch.setattr(jobs, "_spawn_worker", lambda *a, **k: None)
    store, spec, _key, cmd_lock = _loss_world(tmp_path, "sound", SOUND_ID)
    with _hold(cmd_lock):
        outcome = jobs.attach(root_of(tmp_path), spec, wait=2, retry="retry-208")
    assert isinstance(outcome, jobs.Outcome)
    # The branch's own ask, on the pass(es) the base makes it: the SIGKILL of
    # the recorded group and nothing else (the base under the recorder makes
    # the same ask the same number of times; the fix changes no pass count).
    seen = signal_recorder.calls_for(SOUND_ID)
    assert seen, seen
    assert all(
        call == ("killpg", SOUND_ID, signal.SIGKILL) for call in seen
    ), seen


# ---------------------------------------------------------------------------
# (iii) _terminate itself asks the rule first: no caller can hand it such an id.


@pytest.mark.parametrize("pid_value", [1, 0, -1, True, "1", 1.0, None], ids=repr)
def test_terminate_refuses_a_record_that_names_no_product(
    tmp_path: Path, signal_recorder, pid_value
):
    store = _make_store(tmp_path)
    key, _record_path = _product_record(store, "term-" + repr(pid_value), SOUND_ID)
    lock_path = store / f"{key}.lock"
    with _hold(lock_path):
        _terminate(pid_value, 0.0, lock_path)
    assert signal_recorder.nothing_for(pid_value), signal_recorder.calls_for(pid_value)


def test_terminate_asks_the_sound_pid_as_the_base_does(
    tmp_path: Path, signal_recorder, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(jobs, "_leader_start_now", lambda pid: MARK_208)
    store = _make_store(tmp_path)
    key, _record_path = _product_record(store, "term-sound", SOUND_ID)
    lock_path = store / f"{key}.lock"
    with _hold(lock_path):
        # the caller carries the record's leader start mark (ORCH-1310)
        _terminate(SOUND_ID, 0.0, lock_path, MARK_208)
    assert signal_recorder.calls_for(SOUND_ID) == [
        ("killpg", SOUND_ID, signal.SIGTERM),
        ("killpg", SOUND_ID, signal.SIGKILL),
    ]


# ---------------------------------------------------------------------------
# (iv) the export engine's stop_group asks the same rule.


@pytest.mark.parametrize("pid_value", BAD_IDS, ids=repr)
def test_stop_group_signals_nothing_for_a_record_that_names_no_product(
    signal_recorder, pid_value
):
    engine.stop_group(pid_value)
    assert signal_recorder.nothing_for(pid_value), signal_recorder.calls_for(pid_value)


#: What the engine's stop sends to a sound id, in order, and nothing else.
THE_TWO = [
    ("killpg", SOUND_ID, signal.SIGTERM),
    ("killpg", SOUND_ID, signal.SIGKILL),
]


def test_stop_group_asks_the_sound_pid_as_the_base_does(signal_recorder):
    """A TERM and then a KILL to the sound id's group, and no signal other
    than the two to any id. Between them the engine may ask whether the
    leader is still its own: where ``os.waitid`` is missing (macOS CPython
    before 3.13) ``_still_ours`` asks ``os.kill(pid, 0)``, a probe that
    sends nothing and is passed over here on every system (ORCH-1389: the
    hosted macOS leg under Python 3.11 saw the probe between the two)."""
    engine.stop_group(SOUND_ID)
    assert signal_recorder.signals_for(SOUND_ID) == THE_TWO
    assert signal_recorder.signals() == THE_TWO


class _FakeClock:
    """The engine's clock, made the test's own: time moves only through sleep.

    The grace is read from this clock, whose ``now`` stands still however
    long the process is descheduled between two lines: a loaded runner
    cannot stall the wait past its deadline before its first check, so the
    probe assertion cannot read falsely red (the reviewer's point on the
    repair of ORCH-1389). No wall time is spent: the loop's sleeps only move
    the fake counter."""

    def __init__(self) -> None:
        self.now = 0.0

    def monotonic(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += seconds


def test_stop_group_sends_the_same_two_where_waitid_is_missing(
    signal_recorder, monkeypatch
):
    """The path macOS takes under Python 3.11, played on every system
    (ORCH-1389): with ``os.waitid`` taken away the wait probes the id with
    signal 0 between the TERM and the KILL; what is SENT is still the two,
    in their order, and nothing else to any id. The grace is the test's own
    (a stand-in for the engine's clock): the deadline is judged against a
    counter that only the loop's own sleeps move, so no stall of the runner
    between the deadline's making and the loop's first check can turn the
    probe assertion falsely red."""
    monkeypatch.delattr(os, "waitid", raising=False)
    clock = _FakeClock()
    monkeypatch.setattr(engine, "time", clock)
    monkeypatch.setattr(engine, "STOP_GRACE_SECONDS", 0.5)
    engine.stop_group(SOUND_ID)
    asked = signal_recorder.calls_for(SOUND_ID)
    assert ("kill", SOUND_ID, 0) in asked, asked  # the probe was really asked
    assert asked[0] == THE_TWO[0] and asked[-1] == THE_TWO[1], asked
    assert set(asked[1:-1]) == {("kill", SOUND_ID, 0)}, asked
    assert signal_recorder.signals() == THE_TWO


def test_stop_group_still_kills_when_the_probe_says_the_leader_gone(
    signal_recorder, monkeypatch
):
    """The probe's answer must not gate the KILL (the repair's second point).

    With ``os.waitid`` taken away the recorder's liveness probe raises for a
    leader that is gone - ``_still_ours`` answers False, as the system would -
    and the KILL is still sent to the group, as the base sends it: what is
    sent is the two and nothing else. A KILL gated on the probe turns this
    red (the break row co-final-product-208-ORCH-1389-probe)."""
    monkeypatch.delattr(os, "waitid", raising=False)

    def raising_probe(pid, sig, *args):
        signal_recorder.calls.append(("kill", pid, sig))
        raise ProcessLookupError

    monkeypatch.setattr(os, "kill", raising_probe)
    engine.stop_group(SOUND_ID)
    asked = signal_recorder.calls_for(SOUND_ID)
    assert ("kill", SOUND_ID, 0) in asked, asked  # the probe raised for the gone leader
    assert asked[0] == THE_TWO[0] and asked[-1] == THE_TWO[1], asked
    assert signal_recorder.signals() == THE_TWO


# ---------------------------------------------------------------------------
# The engine's import stays gates-free: the rule is asked by a local import.


def test_importing_the_engine_loads_no_gates_module():
    """The engine's own import loads what it loaded before the round: no
    ``vsdd.gates`` module. The local import inside ``stop_group`` keeps it so
    (measured on the base: no cycle, six modules of vsdd beside engine's own)."""
    py = Path(jobs.__file__).resolve().parents[2]
    code = (
        "import sys; sys.path.insert(0, {!r}); import vsdd.export.engine; "
        "print('vsdd.gates loaded:', 'vsdd.gates' in sys.modules)".format(str(py))
    )
    done = subprocess.run(
        [sys.executable, "-B", "-c", code],
        capture_output=True,
        text=True,
        timeout=60,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        check=False,
    )
    assert done.returncode == 0, done.stderr
    assert "vsdd.gates loaded: False" in done.stdout, done.stdout


def test_run_engine_loads_the_rule_before_any_handler_can_stop(tmp_path: Path):
    """``run_engine`` preloads the rule before ``_STARTING`` is set (C1-2).

    The handlers are registered before a call reaches :func:`run_engine`.
    Without the preload, the first signal after the engine is registered
    (``_RUNNING`` set) reaches ``stop_group``, whose local import would then
    load ``vsdd.gates.jobs`` and its twelve fellow modules inside the
    handler, and a second signal in that window - or one that lands while
    the main thread is mid-import - would meet a partially initialised
    module and raise ImportError, which escapes the handlers. A signal
    before the preload never reaches ``stop_group``: no engine is
    registered yet (``_RUNNING`` is None, ``_STARTING`` is False) and the
    handler takes the signal itself. With the preload, the first stop on
    the handler's path is a sys.modules lookup (measured on 2026-12-07 at
    3c8f67ff from a fresh interpreter: stop_group's local import loads 13
    modules - vsdd.gates.jobs and twelve fellows - where the preload has
    not run, and 0 after a failed start). Removing the preload line in
    ``run_engine`` turns this red.
    """
    py = Path(jobs.__file__).resolve().parents[2]
    stdout_path = tmp_path / "engine.out"
    stderr_path = tmp_path / "engine.err"
    code = "\n".join(
        [
            "import sys",
            "sys.path.insert(0, {py!r})".format(py=str(py)),
            "from pathlib import Path",
            "import vsdd.export.engine as engine",
            "loaded_before = 'vsdd.gates.jobs' in sys.modules",
            "try:",
            "    engine.run_engine(",
            "        ['/nonexistent-208'],",
            "        outfile=Path({out!r}),".format(out=str(tmp_path / "out.pdf")),
            "        stdout_path=Path({so!r}),".format(so=str(stdout_path)),
            "        stderr_path=Path({se!r}),".format(se=str(stderr_path)),
            "    )",
            "except OSError:",
            "    pass",
            "else:",
            "    raise SystemExit('run_engine did not raise OSError')",
            "print('loaded', loaded_before, 'vsdd.gates.jobs' in sys.modules)",
        ]
    )
    done = subprocess.run(
        [sys.executable, "-B", "-c", code],
        capture_output=True,
        text=True,
        timeout=60,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        check=False,
    )
    assert done.returncode == 0, done.stderr
    # The engine's own import stays gates-free; after the failed start (no
    # engine ran, no signal was sent) the rule is loaded.
    assert "loaded False True" in done.stdout, done.stdout


# ---------------------------------------------------------------------------
# The belt on the module's own children (not read from a record).


def test_signal_group_belt_turns_nothing_for_the_own_group(signal_recorder):
    """``JobContext._signal_group`` is called with the engine's own Popen child;
    the rule is asked there too, and its ask costs a real child nothing."""
    jobs.JobContext._signal_group(1, signal.SIGTERM)
    assert signal_recorder.nothing_for(1)
    jobs.JobContext._signal_group(SOUND_ID, signal.SIGTERM)
    assert signal_recorder.calls_for(SOUND_ID) == [("killpg", SOUND_ID, signal.SIGTERM)]


# ---------------------------------------------------------------------------
# The page: one sentence where it speaks of a product the tool did not record.


def test_the_stop_page_names_the_record_that_names_no_product():
    text = design_path("commands/env-stop.md").read_text(encoding="utf-8")
    normed = " ".join(text.split())
    assert "1 or less" in normed
    assert "names no product" in normed
    assert "signals nothing for it, keeps the record and does not report it stopped" in normed
    # The record is kept only while its product lock is held: stop_products
    # removes every matching record whose lock is free before it reads the
    # pid, so a pid-1 record with a free lock is removed as stale (C1-3),
    # and the page must say what the code does.
    assert "while its product lock is held" in normed
    assert "a record whose lock is free is removed as stale, as any other" in normed
