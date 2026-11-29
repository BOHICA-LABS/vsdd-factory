"""The admission store through its real module (plan spike-bounds 7, ``st``).
Every writer is exercised under its lock against the shipped schema; ``now``
is passed, so only the concurrency tests wait."""

from __future__ import annotations

import json
import os
import subprocess
import threading
from pathlib import Path

import pytest

from tests.hooks import test_spike_bounds_support as sup
from vsdd.hooks import admissions
from vsdd.state.store import (
    StoreBusy,
    StoreCorrupt,
    StoreRefused,
    locked,
    read_record,
)

NOW = "2026-11-29T10:00:30.000Z"
RECORD_KEYS = {"v", "session_id", "admissions", "runners"}
ADMISSION_KEYS = {"at", "dispatcher_type", "agent_id", "claimed"}
RUNNER_KEYS = {"first_seen", "asker_types", "finish_refused", "timed_out"}


def record_of(root, session_id=sup.SESSION) -> dict:
    path = admissions.session_path(root, session_id)
    return read_record(path, "spike-admission")


def test_shapes(tmp_path):
    """3.2: the file's keys and types on every path, against the shipped
    schema (the fixtures' side is the schema fixture test)."""
    root = sup.make_project(tmp_path)
    assert not admissions.session_path(root, sup.SESSION).is_file()
    admission = admissions.spike_admit(root, sup.SESSION, "vsdd-factory:clerk", now=NOW)
    record = record_of(root)
    assert set(record) == RECORD_KEYS
    assert record["v"] == 1 and record["session_id"] == sup.SESSION
    assert record["admissions"] == [admission]
    assert ADMISSION_KEYS <= set(admission) and set(admission) == ADMISSION_KEYS
    assert admission["claimed"] == "" and admission["dispatcher_type"] == "vsdd-factory:clerk"
    record_record, first = admissions.note_runner(root, session_id=sup.SESSION, agent_id="a-one", now=NOW)
    assert first and set(record_record) == RUNNER_KEYS
    assert record_record["asker_types"] is None
    marked = admissions.mark_runner(
        root, session_id=sup.SESSION, agent_id="a-one", finish_refused=True
    )
    assert marked["finish_refused"] and marked["timed_out"] is False
    paired = admissions.asker_types(root, session_id=sup.SESSION, agent_id="a-two", now=NOW)
    assert paired == ["vsdd-factory:clerk"]
    record = record_of(root)
    assert record["runners"]["a-two"]["asker_types"] == ["vsdd-factory:clerk"]
    assert record["admissions"][0]["claimed"] == NOW
    assert record["admissions"][0]["agent_id"] == "a-two"


def test_pairing(tmp_path):
    """D5 by hand from its sentence. None pending: ``None``. One (``""``):
    ``[""]``. A at 10:00:00 and B at 10:00:05 pending, a claim at 10:00:09:
    ``[A, B]``; the runner's next ask: the stored ``[A, B]``. A claimed
    10:00:04, B at 10:00:05: ``[B]``; A claimed 10:00:05: ``[A, B]``. Two of
    one type: one name. Another session's: never. The pairing sets the
    stored answer alone: the clock stands at the first sight (finding
    WR-spike-bounds-3)."""
    root = sup.make_project(tmp_path)
    assert admissions.asker_types(root, session_id="s1", agent_id="a-x", now=NOW) is None
    admissions.spike_admit(root, "s1", "", now="2026-11-29T10:00:00.000Z")
    assert admissions.asker_types(root, session_id="s1", agent_id="a-x", now=NOW) == [""]
    # one of each of two types, the pairing claims and stores
    admissions.spike_admit(root, "s2", "A", now="2026-11-29T10:00:00.000Z")
    admissions.spike_admit(root, "s2", "B", now="2026-11-29T10:00:05.000Z")
    assert admissions.asker_types(root, session_id="s2", agent_id="a-r", now="2026-11-29T10:00:09.000Z") == ["A", "B"]
    # the runner's next ask reads the stored list, whatever the store holds
    admissions.spike_admit(root, "s2", "C", now="2026-11-29T10:00:10.000Z")
    assert admissions.asker_types(root, session_id="s2", agent_id="a-r", now=NOW) == ["A", "B"]
    # A claimed at 10:00:04 (before B existed): B pairs alone
    admissions.spike_admit(root, "s3", "A", now="2026-11-29T10:00:00.000Z")
    assert admissions.asker_types(root, session_id="s3", agent_id="a-old", now="2026-11-29T10:00:04.000Z") == ["A"]
    admissions.spike_admit(root, "s3", "B", now="2026-11-29T10:00:05.000Z")
    assert admissions.asker_types(root, session_id="s3", agent_id="a-new", now=NOW) == ["B"]
    # A claimed at 10:00:05, at B's creation: the type joins B's
    admissions.spike_admit(root, "s4", "A", now="2026-11-29T10:00:00.000Z")
    assert admissions.asker_types(root, session_id="s4", agent_id="a-old", now="2026-11-29T10:00:05.000Z") == ["A"]
    admissions.spike_admit(root, "s4", "B", now="2026-11-29T10:00:05.000Z")
    assert admissions.asker_types(root, session_id="s4", agent_id="a-new", now=NOW) == ["A", "B"]
    # two of one type: one name; another session's admission: never
    admissions.spike_admit(root, "s5", "A", now="2026-11-29T10:00:00.000Z")
    admissions.spike_admit(root, "s5", "A", now="2026-11-29T10:00:01.000Z")
    admissions.spike_admit(root, "s6", "B", now="2026-11-29T10:00:02.000Z")
    assert admissions.asker_types(root, session_id="s5", agent_id="a-r", now=NOW) == ["A"]
    assert admissions.asker_types(root, session_id="s6", agent_id="a-r", now=NOW) == ["B"]
    # the pairing replaces no record: note_runner at T0, asker_types at T1,
    # and first_seen is T0 still; a set flag stands too (WR-spike-bounds-3)
    admissions.note_runner(root, session_id="s7", agent_id="a-clock", now="2026-11-29T10:00:01.000Z")
    admissions.mark_runner(root, session_id="s7", agent_id="a-clock", timed_out=True)
    admissions.spike_admit(root, "s7", "A", now="2026-11-29T10:05:00.000Z")
    assert admissions.asker_types(root, session_id="s7", agent_id="a-clock", now="2026-11-29T10:05:00.000Z") == ["A"]
    record = record_of(root, "s7")["runners"]["a-clock"]
    assert record["first_seen"] == "2026-11-29T10:00:01.000Z"
    assert record["timed_out"] is True
    assert record["finish_refused"] is False


def test_time():
    """D3. ``minutes`` 20: 0, 1199 and 1200 s in time, 1201 s over;
    ``minutes`` 1: 60 in, 61 over; ``now`` before ``first_seen``: in time;
    garbage: over."""
    first = "2026-11-29T10:00:00.000Z"
    assert admissions.time_over(first, 20, "2026-11-29T10:00:00.000Z") is False
    assert admissions.time_over(first, 20, "2026-11-29T10:19:59.000Z") is False
    assert admissions.time_over(first, 20, "2026-11-29T10:20:00.000Z") is False
    assert admissions.time_over(first, 20, "2026-11-29T10:20:01.000Z") is True
    assert admissions.time_over(first, 1, "2026-11-29T10:01:00.000Z") is False
    assert admissions.time_over(first, 1, "2026-11-29T10:01:01.000Z") is True
    assert admissions.time_over(first, 20, "2026-11-29T09:59:00.000Z") is False
    assert admissions.time_over("garbage", 20, NOW) is True


def test_fresh(tmp_path):
    """5.1: with no session file the record is made at first sight."""
    root = sup.make_project(tmp_path)
    _record, first = admissions.note_runner(root, session_id=sup.SESSION, agent_id="a-new", now=NOW)
    assert first
    assert record_of(root)["session_id"] == sup.SESSION


def test_corrupt(tmp_path):
    """5.1: a file that is no JSON object raises, and the file stays."""
    root = sup.make_project(tmp_path)
    path = admissions.session_path(root, sup.SESSION)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("not json at all\n", encoding="utf-8")
    before = path.read_text(encoding="utf-8")
    with pytest.raises(StoreCorrupt):
        admissions.note_runner(root, session_id=sup.SESSION, agent_id="a-one", now=NOW)
    with pytest.raises(StoreCorrupt):
        admissions.asker_types(root, session_id=sup.SESSION, agent_id="a-one", now=NOW)
    assert path.read_text(encoding="utf-8") == before
    # a JSON object that fails the schema is the same refusal
    path.write_text(json.dumps({"v": 1, "session_id": "x"}), encoding="utf-8")
    with pytest.raises(StoreCorrupt):
        admissions.spike_admit(root, sup.SESSION, "", now=NOW)
    # a directory is unreadable, and stays
    directory = admissions.session_path(root, "is-a-dir")
    directory.parent.mkdir(parents=True, exist_ok=True)
    directory.mkdir()
    with pytest.raises(StoreCorrupt):
        record_of(root, "is-a-dir")


def test_busy(tmp_path):
    """5.2: the lock held past 1 s by another thread is
    ``store_unavailable``'s ``busy`` (the lock is re-entrant in one
    thread, so the holder is not this thread's own)."""
    root = sup.make_project(tmp_path)
    held = threading.Event()
    release = threading.Event()

    def hold() -> None:
        with locked(root, "spikes.lock", wait=30.0):
            held.set()
            release.wait(30.0)

    warden = threading.Thread(target=hold)
    warden.start()
    try:
        assert held.wait(10.0)
        with pytest.raises(StoreBusy):
            admissions.spike_admit(root, sup.SESSION, "", now=NOW)
    finally:
        release.set()
        warden.join(30.0)


def test_two_processes(tmp_path):
    """5.2: two PROCESSES claim two admissions, each once (bound 10 s;
    finding WR-spike-bounds-5: the claim is a lock across processes, so the
    claimants are processes, not threads of one)."""
    root = sup.make_project(tmp_path)
    admissions.spike_admit(root, sup.SESSION, "A", now=NOW)
    admissions.spike_admit(root, sup.SESSION, "B", now=NOW)
    script = (
        "import json, sys\n"
        "sys.path.insert(0, sys.argv[3])\n"
        "from vsdd.hooks import admissions\n"
        "try:\n"
        "    answer = admissions.asker_types(sys.argv[1], session_id=sys.argv[2], agent_id=sys.argv[4])\n"
        "    print(json.dumps(answer))\n"
        "except Exception as exc:\n"
        "    print(json.dumps({'error': type(exc).__name__, 'code': getattr(exc, 'code', '')}))\n"
    )
    py = str(_py_root())
    answers = []
    runners = []
    for index in (1, 2):
        runners.append(subprocess.Popen(
            [_sys_executable(), "-B", "-c", script, str(root), sup.SESSION, py, f"a-{index}"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        ))
    for runner in runners:
        out, err = runner.communicate(timeout=60)
        assert runner.returncode == 0, err
        answers.append(json.loads(out.strip()))
    # each claim is D5's union: the oldest unclaimed and every admission
    # still unclaimed beside it — here both pending at the pairing
    assert answers == [["A", "B"], ["A", "B"]]
    record = record_of(root)
    # each admission claimed once: one runner apiece
    assert sorted(
        [record["admissions"][0]["agent_id"], record["admissions"][1]["agent_id"]]
    ) == ["a-1", "a-2"]


def _py_root() -> Path:
    """The package root holding ``vsdd`` — the plugin's ``py`` directory, as
    the hook runner itself puts it on the path."""
    from tests.hooks import runner_helpers as helpers

    return helpers.PLUGIN / "py"


def _sys_executable() -> str:
    import sys

    return sys.executable


def test_location(tmp_path):
    """Finding WR-spike-bounds-1: the store lives under the state directory,
    ``.factory/local/hooks/spikes``, never beside it in the checkout — and a
    committed project's git status stays clean outside ``.factory`` after a
    dispatch and a runner call."""
    root = sup.make_project(tmp_path)
    path = admissions.session_path(root, sup.SESSION)
    assert path == root / ".factory" / "local" / "hooks" / "spikes" / f"{sup.SESSION}.json"
    admissions.spike_admit(root, sup.SESSION, "vsdd-factory:implementer", now=NOW)
    admissions.note_runner(root, session_id=sup.SESSION, agent_id="a-one", now=NOW)
    admissions.asker_types(root, session_id=sup.SESSION, agent_id="a-two", now=NOW)
    assert path.is_file()
    # the same through the rule's dispatch and runner calls, then git
    import subprocess

    subprocess.run(["git", "-C", str(root), "init", "-q"], check=True)
    subprocess.run(["git", "-C", str(root), "config", "user.email", "t@t"], check=True)
    subprocess.run(["git", "-C", str(root), "config", "user.name", "t"], check=True)
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(root), "commit", "-qm", "x"], check=True)
    admissions.spike_admit(root, sup.SESSION, "", now=NOW)
    admissions.note_runner(root, session_id=sup.SESSION, agent_id="a-three", now=NOW)
    dirty = subprocess.run(
        ["git", "-C", str(root), "status", "--porcelain"],
        capture_output=True, text=True, check=True,
    ).stdout
    stray = [line for line in dirty.splitlines() if line.strip() and ".factory" not in line]
    assert not stray, stray


@pytest.mark.skipif(
    os.geteuid() == 0, reason="root writes a read-only directory: the chmod is no fault"
)
def test_unwritable(tmp_path):
    """5.1: the store's directory unwritable is the writer's ``OSError``, the
    rule's ``store_unavailable`` (finding WR-spike-bounds-5: st::unwritable)."""
    root = sup.make_project(tmp_path)
    directory = admissions.session_path(root, sup.SESSION).parent
    directory.mkdir(parents=True)
    directory.chmod(0o555)
    try:
        with pytest.raises(OSError):
            admissions.spike_admit(root, sup.SESSION, "", now=NOW)
    finally:
        directory.chmod(0o755)
    # recoverable: the same write lands once the directory is writable again
    admissions.spike_admit(root, sup.SESSION, "", now=NOW)
    assert admissions.session_path(root, sup.SESSION).is_file()


@pytest.mark.skipif(
    os.geteuid() == 0, reason="root writes a read-only directory: the chmod is no fault"
)
def test_unwritable_leaves_the_file_through_rule(tmp_path):
    """5.1 through the rule (finding WR-spike-bounds-5, part 5): an existing
    session file and a read-only spikes directory — the runner's first call
    is this rule's ``store_unavailable``, and the file's bytes are exactly
    what they were. Break: ``OSError`` dropped from the rule's except."""
    root = sup.make_project(tmp_path)
    admissions.spike_admit(root, sup.SESSION, "vsdd-factory:implementer", now=NOW)
    path = admissions.session_path(root, sup.SESSION)
    before = path.read_text(encoding="utf-8")
    directory = path.parent
    directory.chmod(0o555)
    try:
        code, _out, err = sup.fire(
            root, sup.payload(root, "Bash", {"command": "ls"}), entries=(sup.ROW,)
        )
        assert code == 10, err
        assert "spike-bounds/store_unavailable" in err, err
        assert path.read_text(encoding="utf-8") == before
    finally:
        directory.chmod(0o755)
    # recovered: the runner's next call is the ordinary no_open_entry
    code, _out, err = sup.fire(
        root, sup.payload(root, "Bash", {"command": "ls"}), entries=(sup.ROW,)
    )
    assert code == 10, err
    assert "spike-bounds/no_open_entry" in err, err


def test_runners_full(tmp_path):
    """5.1 (findings WR-spike-bounds-6 and WR-spike-bounds-C1-4): the runners
    map is bounded at :data:`admissions.MAX_RUNNERS` — the 64th is taken, the
    65th refused ``runners_full``, and nothing is pruned: the first runner
    keeps its ``first_seen`` and its flags, so its clock does not restart.
    Break: the old pruning (the 65th was admitted and the oldest dropped)."""
    root = sup.make_project(tmp_path)
    for index in range(admissions.MAX_RUNNERS):
        admissions.note_runner(root, session_id=sup.SESSION, agent_id=f"a-{index:03d}", now=NOW)
    admissions.mark_runner(root, session_id=sup.SESSION, agent_id="a-000", timed_out=True)
    with pytest.raises(StoreRefused) as raised:
        admissions.note_runner(
            root, session_id=sup.SESSION, agent_id="a-over", now=NOW
        )
    assert raised.value.code == "runners_full", raised.value
    record = record_of(root)
    assert len(record["runners"]) == admissions.MAX_RUNNERS
    first = record["runners"]["a-000"]
    assert first["first_seen"] == NOW  # not restarted by a prune
    assert first["timed_out"] is True  # the flags stand
    # with the map full and no unclaimed admission, asker_types answers None
    # and writes nothing — no record is created (the same finding)
    before = admissions.session_path(root, sup.SESSION).read_text(encoding="utf-8")
    assert admissions.asker_types(root, session_id=sup.SESSION, agent_id="a-unknown", now=NOW) is None
    assert admissions.session_path(root, sup.SESSION).read_text(encoding="utf-8") == before


def test_full(tmp_path):
    """5.1: the 200th taken, the 201st refused ``admissions_full`` — with
    realistic field sizes: the filled store's byte count stays under
    :data:`admissions.CAP` (finding WR-spike-bounds-6; the former claim, an
    ``over_cap`` refusal at 64000 bytes, was dropped — no healthy store
    reaches it. The store this test fills holds one runner record, not the
    schema's 64: the claim is what the test measures, finding
    WR-spike-bounds-C2-1)."""
    root = sup.make_project(tmp_path)
    made = 0
    for index in range(admissions.MAX_ADMISSIONS):
        if made >= admissions.MAX_ADMISSIONS - 1:
            break
        admissions.spike_admit(root, sup.SESSION, "vsdd-factory:implementer", now=NOW)
        made += 1
        if index % 25 == 0 and made < admissions.MAX_ADMISSIONS - 1:
            admissions.step_admit(
                root, sup.SESSION, f"a-runner-{index:02d}", "story/S-9.01/implement.1", now=NOW
            )
            made += 1
    path = admissions.session_path(root, sup.SESSION)
    admissions.note_runner(root, session_id=sup.SESSION, agent_id="a-last", now=NOW)
    admissions._admit(root, sup.SESSION, "", "a-journal", NOW)  # the 200th
    record = record_of(root)
    assert len(record["admissions"]) == admissions.MAX_ADMISSIONS
    assert path.stat().st_size <= admissions.CAP
    with pytest.raises(StoreRefused) as raised:
        admissions.spike_admit(root, sup.SESSION, "", now=NOW)
    assert raised.value.code == "admissions_full", raised.value
    assert path.is_file()


def test_odd_ids(tmp_path):
    """5.1: a session id ``../x y``, with `é` or `*`, of 300 characters: the
    ``h-`` name; an agent id with ``/``: a JSON key."""
    root = sup.make_project(tmp_path)
    for session_id in ("../x y", "with-é", "star*s", "x" * 300):
        path = admissions.session_path(root, session_id)
        assert path.name.startswith("h-"), (session_id, path.name)
        assert len(path.stem) == 42  # h- and 40 hex digits
        admissions.spike_admit(root, session_id, "", now=NOW)
        assert path.is_file()
        assert read_record(path, "spike-admission")["session_id"] == session_id
    record, _first = admissions.note_runner(root, session_id=sup.SESSION, agent_id="a/b", now=NOW)
    assert record["first_seen"] == NOW
    dumped = json.dumps(record_of(root))
    assert "a/b" in dumped


def test_no_session_refused(tmp_path):
    """An empty id is the caller's ``no_session``, never a second name — and
    ``asker_types`` answers ``None`` for an empty session id too, writing
    nothing (finding WR-spike-bounds-4: 3.2's 'an empty id')."""
    root = sup.make_project(tmp_path)
    with pytest.raises(StoreRefused) as raised:
        admissions.spike_admit(root, "", "", now=NOW)
    assert raised.value.code == "no_session"
    assert admissions.asker_types(root, session_id=sup.SESSION, agent_id="", now=NOW) is None
    # an empty session id: None, nothing written, no refusal raised
    assert admissions.asker_types(root, session_id="", agent_id="a-x", now=NOW) is None
    assert not any(admissions.session_path(root, sup.SESSION).parent.glob("*.json"))


def test_step_admission(tmp_path):
    """A step journal admission carries the runner's id and the step key —
    no run beside it, the journal's run directory naming the platform's run,
    never vsdd's (finding WR-spike-bounds-2) — and is never paired."""
    root = sup.make_project(tmp_path)
    admissions.step_admit(root, sup.SESSION, "a-step", "story/S-9.01/review.1", now=NOW)
    record = record_of(root)
    admission = record["admissions"][0]
    assert admission["agent_id"] == "a-step"
    assert admission["claimed"] == NOW
    assert admission["step"] == "story/S-9.01/review.1"
    assert "run" not in admission
    # the reader answers the admission whole, in file order
    rows = admissions.steps_of(root, sup.SESSION, "a-step")
    assert len(rows) == 1 and rows[0]["step"] == "story/S-9.01/review.1"
    # a second step of another runner is its own admission
    admissions.step_admit(root, sup.SESSION, "a-bare", "story/S-9.01/open.1", now=NOW)
    assert record_of(root)["admissions"][1]["step"] == "story/S-9.01/open.1"
    admissions.spike_admit(root, sup.SESSION, "A", now=NOW)
    # the step admission is claimed at its creation, so D5's algebra adds its
    # dispatcher type ("", no dispatcher) to the dispatch admission's
    assert admissions.asker_types(root, session_id=sup.SESSION, agent_id="a-runner", now=NOW) == ["", "A"]


def test_lock_shared_across_writers(tmp_path):
    """5.2: the one lock; a write inside another writer's lock re-enters."""
    root = sup.make_project(tmp_path)
    with locked(root, "spikes.lock", wait=1.0):
        admissions.spike_admit(root, sup.SESSION, "", now=NOW)
    assert len(record_of(root)["admissions"]) == 1
