"""The launch record (plan 3.1): the store's rows, concurrency on the one
append, the prune's proofs, and the record's life over a session end."""

from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import time

import pytest

from vsdd.hooks import launches as LN

SESSION = "00000000-0000-4000-8000-000000000001"


def launch_line(run="wf_r", **changes) -> dict:
    line = {
        "v": 1,
        "ts": "2026-12-02T09:14:03.118Z",
        "session_id": SESSION,
        "run": run,
        "digest": "9f" * 32,
        "bytes": 118213,
        "manifest": "read",
        "workflow": "story",
        "keys": ["args", "name"],
        "name": "vsdd-factory:story",
        "resume": False,
    }
    line.update(changes)
    return line


def began_line(session=SESSION) -> dict:
    return {"v": 1, "ts": "2026-12-02T09:14:03.118Z", "session_id": session, "began": "clear"}


def unread_line(session=SESSION, reason="run") -> dict:
    return {"v": 1, "ts": "2026-12-02T09:14:03.118Z", "session_id": session, "unread": reason}


def test_store_rows(tmp_path):
    """3.1's table: path, append, read, the three refusals, and the lines of
    every shape the shipped schema holds."""
    root = tmp_path / "project"
    root.mkdir()
    assert LN.path(root, SESSION) == (
        root / ".factory" / "local" / "hooks" / "launches" / f"{SESSION}.jsonl"
    )

    # No file yet: [].
    assert LN.read(root, SESSION) == []

    # One of each shape, in file order.
    first = launch_line()
    second = unread_line()
    third = began_line()
    LN.append(root, SESSION, first)
    LN.append(root, SESSION, second)
    LN.append(root, SESSION, third)
    assert LN.read(root, SESSION) == [first, second, third]

    # A session id that is no safe segment: unsafe_id, on every call.
    for call in (
        lambda: LN.path(root, "../elsewhere"),
        lambda: LN.append(root, "../elsewhere", launch_line()),
        lambda: LN.read(root, "../elsewhere"),
    ):
        with pytest.raises(LN.LaunchesUnreadable) as raised:
            call()
        assert raised.value.reason == "unsafe_id"
    with pytest.raises(LN.LaunchesUnreadable) as raised:
        LN.append(root, "with space", launch_line())
    assert raised.value.reason == "unsafe_id"

    # A digest that is not 64 lower-case hex digits: malformed, nothing written.
    for bad in ("9F" * 32, "9f" * 31, "", "gg" * 32):
        with pytest.raises(LN.LaunchesUnreadable) as raised:
            LN.append(root, SESSION, launch_line(digest=bad))
        assert raised.value.reason == "malformed"
    assert LN.read(root, SESSION) == [first, second, third]

    # A line of 4096 bytes or more: malformed, nothing written.
    with pytest.raises(LN.LaunchesUnreadable) as raised:
        LN.append(root, SESSION, launch_line(workflow="x" * 4096))
    assert raised.value.reason == "malformed"
    assert LN.read(root, SESSION) == [first, second, third]

    # A foreign line on disk: malformed on read.
    record = LN.path(root, SESSION)
    record.write_text(
        json.dumps(first) + "\n" + json.dumps({"hello": "world"}) + "\n", encoding="utf-8"
    )
    with pytest.raises(LN.LaunchesUnreadable) as raised:
        LN.read(root, SESSION)
    assert raised.value.reason == "malformed"

    # Not UTF-8: malformed. Over the cap: too_large.
    record.write_bytes(json.dumps(first).encode("utf-8") + b"\xff\xfe\n")
    with pytest.raises(LN.LaunchesUnreadable) as raised:
        LN.read(root, SESSION)
    assert raised.value.reason == "malformed"
    with open(record, "wb") as handle:
        handle.seek(LN.MAX_BYTES + 1)
        handle.write(b"\n")
    with pytest.raises(LN.LaunchesUnreadable) as raised:
        LN.read(root, SESSION)
    assert raised.value.reason == "too_large"


def test_concurrent(tmp_path):
    """Eight processes, 200 appends each: 1,600 whole lines, no line torn
    (fact F1: one os.write with O_APPEND)."""
    root = tmp_path / "project"
    root.mkdir()
    module_root = tmp_path / "py"
    plugin_py = (
        os.environ.get("VSDD_PLUGIN_PY")
        or str(__import__("pathlib").Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "py")
    )
    script = (
        "import os, sys\n"
        "sys.path.insert(0, %r)\n"
        "from vsdd.hooks import launches as LN\n"
        "line = {%s}\n"
        "for index in range(200):\n"
        "    line['ts'] = str(os.getpid()) + '-' + str(index)\n"
        "    LN.append(%r, %r, line)\n"
    ) % (
        plugin_py,
        ", ".join(f"{key!r}: {value!r}" for key, value in launch_line().items()),
        str(root),
        SESSION,
    )
    module_root.mkdir(exist_ok=True)
    (module_root / "appender.py").write_text(script, encoding="utf-8")
    workers = [
        subprocess.Popen(
            [sys.executable, "-B", str(module_root / "appender.py")],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        for _ in range(8)
    ]
    for worker in workers:
        _out, err = worker.communicate(timeout=120)
        assert worker.returncode == 0, err
    lines = LN.read(root, SESSION)
    assert len(lines) == 1600
    stamps = [line["ts"] for line in lines]
    assert len(stamps) == len(set(stamps)), "a stamp repeated: two writes torn into one"
    for line in lines:
        assert line["run"] == "wf_r" and line["workflow"] == "story"


def test_refresh(tmp_path):
    """Two hours old: refreshed; thirty minutes: not; a failing utime changes
    no answer and no state."""
    root = tmp_path / "project"
    root.mkdir()
    LN.append(root, SESSION, launch_line())
    file = LN.path(root, SESSION)
    now = time.time()
    os.utime(file, (now - 7200, now - 7200))
    assert LN.refresh(root, SESSION, now=now) is True
    assert abs(file.stat().st_mtime - now) < 5

    os.utime(file, (now - 1800, now - 1800))
    assert LN.refresh(root, SESSION, now=now) is False
    assert abs(file.stat().st_mtime - (now - 1800)) < 5

    # No file, no id: False, never a raise.
    assert LN.refresh(root, "ghost-session", now=now) is False
    with pytest.raises(LN.LaunchesUnreadable):
        LN.path(root, "../x")
    assert LN.refresh(root, "../x", now=now) is False


def test_read_of_what_is_no_regular_file(tmp_path):
    """A record that is a FIFO (or linked to one) answers malformed instead of
    hanging the read (WR-origin-verdict-12): no follow, no block."""
    root = tmp_path / "project"
    root.mkdir()
    record = LN.path(root, SESSION)
    record.parent.mkdir(parents=True)
    os.mkfifo(record)
    with pytest.raises(LN.LaunchesUnreadable) as raised:
        LN.read(root, SESSION)
    assert raised.value.reason == "malformed"

    # Linked to one: the link is not followed.
    record.unlink()
    fifo = tmp_path / "pipe"
    os.mkfifo(fifo)
    record.symlink_to(fifo)
    with pytest.raises(LN.LaunchesUnreadable) as raised:
        LN.read(root, SESSION)
    assert raised.value.reason == "malformed"

    # A directory where the record sits: malformed, never a raise.
    record.unlink()
    record.mkdir()
    try:
        with pytest.raises(LN.LaunchesUnreadable) as raised:
            LN.read(root, SESSION)
        assert raised.value.reason == "malformed"
    finally:
        record.rmdir()


def test_prune_never_from_the_local_directory_itself(tmp_path):
    """5.3's inside, strictly (WR-origin-verdict-12): a launches/ that
    resolves to ``.factory/local`` itself is no record home — nothing there
    is deleted, equality included."""
    import shutil

    root = tmp_path / "project"
    launches = root / ".factory" / "local" / "hooks" / "launches"
    launches.mkdir(parents=True)
    now = time.time()
    stranger = root / ".factory" / "local" / "00000000-0000-4000-8000-000000000009.jsonl"
    stranger.write_text(json.dumps(launch_line(session=stranger.name[: -len(".jsonl")])))
    os.utime(stranger, (now - 40 * 86400, now - 40 * 86400))

    shutil.rmtree(launches)
    launches.symlink_to(root / ".factory" / "local", target_is_directory=True)
    try:
        assert LN.prune(root, days=30, keep="other", now=now) == []
        assert stranger.exists()
    finally:
        launches.unlink()
        launches.mkdir()


def test_prune_proofs(tmp_path):
    """5.3, each proof made to fail in turn: the folder resolved outside the
    project's local state, a directory, a link, a foreign name, the kept
    session, and the age floor of one day."""
    root = tmp_path / "project"
    (root / ".factory" / "local" / "hooks" / "launches").mkdir(parents=True)
    launches = root / ".factory" / "local" / "hooks" / "launches"
    now = time.time()

    def aged(name, days=40, content=None):
        file = launches / name
        file.write_text(content or json.dumps(launch_line(session=name[: -len(".jsonl")])))
        os.utime(file, (now - days * 86400, now - days * 86400))
        return file

    def verify(days, **kwargs):
        return LN.prune(root, days=days, now=now, **kwargs)

    # Inside the project: an old record of another session goes, its name
    # returned; the kept session's own stays whatever its age.
    old = aged("00000000-0000-4000-8000-000000000002.jsonl")
    own = aged(f"{SESSION}.jsonl")
    assert verify(days=30, keep=SESSION) == [old.name]
    assert own.exists()
    assert not old.exists()

    # The kept session's record is made young again: the passes below run
    # with another session kept, and the own file is not their subject.
    os.utime(own, (now, now))

    # A file younger than the floor of one day stays, whatever the key says:
    # 23 hours with key 0 stays, 25 hours goes.
    young = aged("00000000-0000-4000-8000-000000000003.jsonl", days=0)
    os.utime(young, (now - 23 * 3600, now - 23 * 3600))
    assert verify(days=0, keep="other") == []
    assert young.exists()
    os.utime(young, (now - 25 * 3600, now - 25 * 3600))
    assert verify(days=0, keep="other") == [young.name]
    assert not young.exists()

    # A symlink is followed nowhere: the link is judged by its own time
    # (young), though the old file it points at would qualify the link for
    # deletion were the link's stat followed.
    target = aged("00000000-0000-4000-8000-000000000007.jsonl", days=40)
    link = launches / "00000000-0000-4000-8000-000000000004.jsonl"
    os.symlink(target, link)
    # The link, judged by its own (young) time, stays and its target is never
    # touched through it, though the target itself, old and regular, goes.
    assert verify(days=30, keep="other") == ["00000000-0000-4000-8000-000000000007.jsonl"]
    assert link.is_symlink()
    assert not target.exists()

    # A directory, however named, stays.
    directory = launches / "00000000-0000-4000-8000-000000000006.jsonl"
    directory.mkdir()
    os.utime(directory, (now - 40 * 86400, now - 40 * 86400))
    assert verify(days=30, keep="other") == []
    assert directory.is_dir()

    # A name that is no safe segment stays.
    foreign = aged("unsafe*name.jsonl", days=40)
    assert verify(days=30, keep="other") == []
    assert foreign.exists()

    # The launches directory itself resolving outside the resolved local
    # state: nothing is deleted, whoever lives there.
    import shutil

    local_link = root / ".factory" / "local" / "hooks" / "launches"
    stranger = tmp_path / "stranger" / "hooks" / "launches"
    stranger.mkdir(parents=True)
    victim = stranger / f"{SESSION}.jsonl"
    victim.write_text(json.dumps(launch_line()))
    os.utime(victim, (now - 40 * 86400, now - 40 * 86400))
    shutil.rmtree(local_link)
    local_link.symlink_to(stranger, target_is_directory=True)
    assert LN.prune(root, days=30, keep="other", now=now) == []
    assert victim.exists()

    # Restored, the kept session is spared again after all proofs.
    local_link.unlink()
    local_link.mkdir()
    restored = local_link / f"{SESSION}.jsonl"
    restored.write_text(json.dumps(launch_line()))
    os.utime(restored, (now - 40 * 86400, now - 40 * 86400))
    assert LN.prune(root, days=30, keep=SESSION, now=now) == []
    assert restored.exists()
    assert stat.S_ISREG(restored.stat().st_mode)


def _runner_env(project):
    return {
        "VSDD_FACTORY_ROOT": str(project),
        "VSDD_EVENTS_DIR": str(project / ".factory" / "local" / "events"),
        "PATH": os.environ["PATH"],
        "HOME": os.environ["HOME"],
    }


def test_life(tmp_path):
    """Its life (record workflow-launch), by hand through the real session
    end: the ending session's own file stays; the retention key's days with
    the floor of one; and a record judged moments ago stays while its file is
    old, because the verdict refreshed it."""
    from tests.hooks import runner_helpers as helpers
    from vsdd.hooks import registry
    from vsdd.hooks.model import RuleEntry

    project = helpers.make_project(tmp_path)
    launches = project / ".factory" / "local" / "hooks" / "launches"
    launches.mkdir(parents=True)
    now = time.time()

    def aged(session, days, judged_minutes_ago=None):
        file = launches / f"{session}.jsonl"
        file.write_text(json.dumps({"v": 1, "ts": "t", "session_id": session, "began": "clear"}))
        os.utime(file, (now - days * 86400, now - days * 86400))
        if judged_minutes_ago is not None:
            # The verdict read the record judged_minutes_ago ago and refreshed
            # it: the file's time is that read, not the launch's.
            LN.refresh(project, session, now=now - judged_minutes_ago * 60)
        return file

    own = aged(SESSION, days=40)
    gone = aged("00000000-0000-4000-8000-000000000002", days=31)
    stays = aged("00000000-0000-4000-8000-000000000003", days=29)
    judged = aged("00000000-0000-4000-8000-000000000004", days=40, judged_minutes_ago=10)

    row = next(row for row in registry.RULES if row.id == "lifecycle-log")
    entries = (
        RuleEntry(
            id=row.id, on=row.on, kind=row.kind, fail=row.fail,
            locked=row.locked, tunable=row.tunable, module=row.module,
        ),
    )
    payload = {
        "hook_event_name": "SessionEnd",
        "session_id": SESSION,
        "cwd": str(project),
        "reason": "exit",
    }
    code, out, err = helpers.run_hook(payload, "notify", entries=entries, env=_runner_env(project))
    assert code == 0, err

    assert own.exists()  # never the ending session's own
    assert not gone.exists()  # 31 days with key 30 goes
    assert stays.exists()  # 29 days stays
    assert judged.exists()  # refreshed ten minutes ago: its time is now-ish
    assert now - judged.stat().st_mtime < 86400


def test_prune_proof_configuration_loaded(tmp_path):
    """5.3's first proof (WR-origin-verdict-5): a session end whose project
    configuration does not load prunes no launch record — an old record of
    another session stays, and the session end says the prune was skipped
    instead of reporting a silent zero (WR-origin-verdict-10)."""
    from tests.hooks import runner_helpers as helpers
    from vsdd.hooks import registry
    from vsdd.hooks.model import RuleEntry

    project = helpers.make_project(tmp_path)
    launches = project / ".factory" / "local" / "hooks" / "launches"
    launches.mkdir(parents=True)
    now = time.time()
    other = launches / "00000000-0000-4000-8000-000000000002.jsonl"
    other.write_text(json.dumps({"v": 1, "ts": "t", "session_id": other.stem, "began": "clear"}))
    os.utime(other, (now - 40 * 86400, now - 40 * 86400))
    # The configuration that does not load: a factory.toml no reader parses.
    (project / ".factory" / "factory.toml").write_text("schema = 1\n[[[\n", encoding="utf-8")

    row = next(row for row in registry.RULES if row.id == "lifecycle-log")
    entries = (
        RuleEntry(
            id=row.id, on=row.on, kind=row.kind, fail=row.fail,
            locked=row.locked, tunable=row.tunable, module=row.module,
        ),
    )
    payload = {
        "hook_event_name": "SessionEnd",
        "session_id": SESSION,
        "cwd": str(project),
        "reason": "exit",
    }
    code, out, err = helpers.run_hook(payload, "notify", entries=entries, env=_runner_env(project))
    assert code == 0, err

    events = [
        json.loads(raw)
        for path in sorted((project / ".factory" / "local" / "events").glob("*.jsonl"))
        for raw in path.read_text(encoding="utf-8").splitlines()
        if raw
    ]
    ended = [line for line in events if line.get("type") == "session.end"]
    assert ended, events
    assert ended[-1]["launches_pruned"] == 0, ended[-1]
    assert "launches_prune_skipped" in ended[-1], ended[-1]
    assert other.exists()  # the configuration did not load, so nothing went
