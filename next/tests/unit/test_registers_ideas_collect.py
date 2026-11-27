"""The ``discover collect`` tests (plan 7, tests ``c``)."""

from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path
from shlex import quote

import pytest

from vsdd.state import registers

from .test_registers_ideas_support import held_flush_lock, outside_inputs, project


def _config(root, *sources):
    from ._repo import set_keys

    set_keys(root, "discover", source=[{"name": name, "command": command} for name, command in sources])
    from vsdd.config import load

    return load(root / ".factory" / "factory.toml")


def _source_row(root, name):
    for path in (root / ".factory/research/inputs" / name).glob("*"):
        return path
    return None


def test_examples(tmp_path):
    """3.6 on every path. ``printf 'a\\n'`` stores ``a\\n``; an empty output
    is stored; ``exit 3`` after output stores nothing; a second run replaces
    (c::examples)."""
    root = project(tmp_path)
    monkey = pytest.MonkeyPatch()
    outside_inputs(monkey)
    try:
        config = _config(root, ("feed", "printf 'a\\n'"))
        made = registers.collect(root, config=config, environ=dict(os.environ), budget=10)
        assert set(made) == {"ok", "state", "files", "sources", "error"}
        assert made["state"] == "collected" and made["ok"]
        row = made["sources"][0]
        assert set(row) == {"name", "ok", "code", "path", "bytes"}
        stored = _source_row(root, "feed")
        assert stored is not None and stored.read_text(encoding="utf-8") == "a\n"
        assert made["files"] == [stored.relative_to(root).as_posix()]
        assert row["bytes"] == 2

        # An empty output is stored.
        config = _config(root, ("feed", "true"))
        made = registers.collect(root, config=config, environ=dict(os.environ), budget=10)
        assert made["state"] == "collected" and made["sources"][0]["bytes"] == 0
        assert _source_row(root, "feed").read_text(encoding="utf-8") == ""

        # A second run replaces the day's file.
        config = _config(root, ("feed", "printf 'second'"))
        made = registers.collect(root, config=config, environ=dict(os.environ), budget=10)
        assert made["sources"][0]["bytes"] == 6
        files = list((root / ".factory/research/inputs/feed").glob("*"))
        assert len(files) == 1 and files[0].read_text(encoding="utf-8") == "second"

        # A source that outputs and then exits 3 stores nothing.
        config = _config(root, ("feed", "printf 'partial'; exit 3"))
        made = registers.collect(root, config=config, environ=dict(os.environ), budget=10)
        assert not made["ok"] and made["state"] == "failed"
        assert made["sources"][0]["code"] == "exit_3"
        assert made["files"] == []
        assert made["error"] == "1 of 1 sources failed (feed: exit_3)"

        # All good again: exit 0 and the stored rows.
        config = _config(root, ("feed", "printf fine"), ("other", "printf ok"))
        made = registers.collect(root, config=config, environ=dict(os.environ), budget=10)
        assert made["ok"] and made["state"] == "collected" and len(made["sources"]) == 2
    finally:
        monkey.undo()

    # No configured source: nothing_configured, exit 0, both lists empty.
    empty_config = _config(root)
    made = registers.collect(root, config=empty_config, environ=dict(os.environ), budget=10)
    assert made["state"] == "nothing_configured" and made["ok"]
    assert made["sources"] == [] and made["files"] == []


def test_budget(tmp_path):
    """Budget 1: ``/bin/sleep 30`` is ``timeout`` inside a 20 s bound, the
    next source ``not_run``; budget 0: all ``not_run`` (c::budget)."""
    root = project(tmp_path)
    monkey = pytest.MonkeyPatch()
    outside_inputs(monkey)
    try:
        config = _config(
            root,
            ("slow", "/bin/sleep 30"),
            ("later", "printf later"),
        )
        started = time.monotonic()
        made = registers.collect(root, config=config, environ=dict(os.environ), budget=1)
        elapsed = time.monotonic() - started
        assert elapsed < 20
        rows = {row["name"]: row for row in made["sources"]}
        assert rows["slow"]["code"] == "timeout" and not rows["slow"]["ok"]
        assert rows["later"]["code"] == "not_run"
        assert made["state"] == "failed"

        config = _config(root, ("slow", "/bin/sleep 30"), ("later", "printf later"))
        made = registers.collect(root, config=config, environ=dict(os.environ), budget=0)
        assert [row["code"] for row in made["sources"]] == ["not_run", "not_run"]
    finally:
        monkey.undo()


def _gone(pid: int, timeout: float = 10.0) -> bool:
    """True once ``pid`` no longer answers; a killed child whose parent died
    is reaped by init, which lags under load."""
    import time

    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        time.sleep(0.1)
    return False


def test_group_kill(tmp_path, monkeypatch):
    """The timed-out source's grandchild is gone, as after a
    ``KeyboardInterrupt`` in the wait; a process the test started lives
    (c::group_kill)."""
    root = project(tmp_path)
    outside_inputs(monkeypatch)
    pidfile = tmp_path / "grandchild.pid"

    config = _config(
        root,
        (
            "spawning",
            f"/bin/sleep 30 & echo $! > {quote(str(pidfile))}; /bin/sleep 30",
        ),
    )
    made = registers.collect(root, config=config, environ=dict(os.environ), budget=1)
    assert made["sources"][0]["code"] == "timeout"

    grandchild = int(pidfile.read_text().strip())
    assert _gone(grandchild), "the timed-out source's grandchild survives"

    sleeper = subprocess.Popen(["/bin/sleep", "30"])
    try:
        assert sleeper.poll() is None  # collect killed only its own group
    finally:
        sleeper.kill()
        sleeper.wait()

    # A KeyboardInterrupt in the wait takes the same road.
    state = {"shot": False}
    original_wait = subprocess.Popen.wait

    def interrupted(self, *args, **kwargs):
        if state["shot"]:
            return original_wait(self, *args, **kwargs)
        state["shot"] = True
        time.sleep(0.5)  # let the source write its pidfile first
        raise KeyboardInterrupt()

    pidfile2 = tmp_path / "grandchild2.pid"
    config = _config(
        root,
        (
            "spawning",
            f"/bin/sleep 30 & echo $! > {quote(str(pidfile2))}; /bin/sleep 30",
        ),
    )
    monkeypatch.setattr(subprocess.Popen, "wait", interrupted)
    try:
        with pytest.raises(KeyboardInterrupt):
            registers.collect(root, config=config, environ=dict(os.environ), budget=30)
    finally:
        monkeypatch.undo()
    assert state["shot"]
    grandchild2 = int(pidfile2.read_text().strip())
    assert _gone(grandchild2), "the KeyboardInterrupt path leaves the grandchild alive"


def test_bounds(tmp_path, monkeypatch):
    """Cap 100: 100 bytes stored, 101 ``over_cap``; ``printf '\\377'`` is
    ``not_utf8`` (c::bounds)."""
    root = project(tmp_path)
    outside_inputs(monkeypatch)
    monkeypatch.setattr(registers, "INPUT_MAX_BYTES", 100)
    environ = dict(os.environ)

    config = _config(root, ("feed", "printf 'a%99s' x"))
    made = registers.collect(root, config=config, environ=environ, budget=10)
    assert made["ok"] and made["sources"][0]["bytes"] == 100

    config = _config(root, ("feed", "printf 'a%100s' x"))
    made = registers.collect(root, config=config, environ=environ, budget=10)
    assert made["sources"][0]["code"] == "over_cap"
    assert made["files"] == []

    config = _config(root, ("feed", "printf '\\377'"))
    made = registers.collect(root, config=config, environ=environ, budget=10)
    assert made["sources"][0]["code"] == "not_utf8"
    assert made["files"] == []


def test_names(tmp_path):
    """Unsafe names never run their command; a case-folded pair is
    ``duplicate_name``; renamed, it collects (c::names)."""
    root = project(tmp_path)
    monkey = pytest.MonkeyPatch()
    outside_inputs(monkey)
    try:
        marker = root / "marker.txt"
        config = _config(
            root,
            ("my source", f"printf x > {quote(str(marker))}"),
            ("a/b", "printf x"),
            ("..", "printf x"),
        )
        made = registers.collect(root, config=config, environ=dict(os.environ), budget=10)
        rows = {row["name"]: row for row in made["sources"]}
        assert rows["my source"]["code"] == "unsafe_name"
        assert rows["a/b"]["code"] == "unsafe_name"
        assert rows[".."]["code"] == "unsafe_name"
        assert not marker.exists()  # the command of an unsafe source never ran
        # The [K13] message with its remedy, in the error line.
        assert (
            "my source: [[discover.source]] name my source cannot be a directory name; "
            "use letters, digits, '.', '_', '-', starting with a letter or digit"
        ) in made["error"]

        # A command that runs can write the marker: the control case for the
        # quoting above (the project path holds a space and an é).
        config = _config(root, ("safe", f"printf x > {quote(str(marker))}"))
        made = registers.collect(root, config=config, environ=dict(os.environ), budget=10)
        assert made["ok"], made
        assert marker.exists()
        marker.unlink()

        config = _config(root, ("Jira", "printf x"), ("jira", "printf y"))
        made = registers.collect(root, config=config, environ=dict(os.environ), budget=10)
        assert [row["code"] for row in made["sources"]] == ["duplicate_name", "duplicate_name"]

        config = _config(root, ("jira", "printf renamed"))
        made = registers.collect(root, config=config, environ=dict(os.environ), budget=10)
        assert made["ok"] and made["files"]
    finally:
        monkey.undo()


def test_registry_refusal(tmp_path, monkeypatch):
    """With ``outside_inputs`` the input is stored; when the check stands in
    to say ``unknown_artifact_path``, that is the source's code and no file
    is written (c::registry_refusal)."""
    root = project(tmp_path)
    outside_inputs(monkeypatch)
    config = _config(root, ("feed", "printf content"))
    made = registers.collect(root, config=config, environ=dict(os.environ), budget=10)
    assert made["ok"] and made["files"]

    from vsdd.state.artifacts import Problem

    def refusing_check(rel, text, config, **kwargs):
        return [Problem(rel, "unknown_artifact_path", "stood in", "error")]

    monkeypatch.setattr(registers, "check_text", refusing_check)
    made = registers.collect(root, config=config, environ=dict(os.environ), budget=10)
    assert not made["ok"]
    assert made["sources"][0]["code"] == "unknown_artifact_path"
    assert made["files"] == []


def test_not_owned(tmp_path, monkeypatch):
    """``inputs/<name>`` a link to outside: ``not_owned``, nothing written
    there (c::not_owned)."""
    root = project(tmp_path)
    outside_inputs(monkeypatch)
    outside = tmp_path / "outside-dir"
    outside.mkdir(exist_ok=True)
    inputs = root / ".factory/research/inputs"
    inputs.mkdir(parents=True, exist_ok=True)
    os.symlink(outside, inputs / "linked")

    config = _config(root, ("linked", "printf leaked"))
    made = registers.collect(root, config=config, environ=dict(os.environ), budget=10)
    assert made["sources"][0]["code"] == "not_owned" and not made["ok"]
    assert list(outside.iterdir()) == []

    # The same shape inside the class: the day's file is a link, and the
    # write would replace it (break: drop the is_symlink proof).
    feed = inputs / "feed"
    feed.mkdir(exist_ok=True)
    earlier = feed / "earlier.txt"
    earlier.write_text("earlier", encoding="utf-8")
    day = feed / f"{registers.now()[:10]}.txt"
    os.symlink(earlier, day)
    config = _config(root, ("feed", "printf replaced"))
    made = registers.collect(root, config=config, environ=dict(os.environ), budget=10)
    assert made["sources"][0]["code"] == "not_a_file" and not made["ok"]
    assert day.is_symlink()
    assert earlier.read_text(encoding="utf-8") == "earlier"


def test_busy_source(tmp_path, monkeypatch):
    """The write waits on ``flush.lock``; the row says ``busy`` and the state
    is ``failed`` (c::busy)."""
    root = project(tmp_path)
    outside_inputs(monkeypatch)
    config = _config(root, ("feed", "printf blocked"))
    with held_flush_lock(root):
        made = registers.collect(
            root,
            config=config,
            environ=dict(os.environ),
            budget=10,
        )
    assert not made["ok"] and made["state"] == "failed"
    assert made["sources"][0]["code"] == "busy"
    assert made["files"] == []

    made = registers.collect(root, config=config, environ=dict(os.environ), budget=10)
    assert made["ok"] and made["files"], "the same command once the lock is free"


def test_spawn_failed(tmp_path, monkeypatch):
    """A shell that cannot be spawned: ``spawn_failed`` (c::spawn_failed)."""
    root = project(tmp_path)
    outside_inputs(monkeypatch)
    monkeypatch.setattr(registers, "_SH", "/bin/no-such-sh")
    config = _config(root, ("feed", "printf x"))
    made = registers.collect(root, config=config, environ=dict(os.environ), budget=10)
    assert not made["ok"] and made["sources"][0]["code"] == "spawn_failed"
    assert made["files"] == []


def test_signal_death(tmp_path, monkeypatch):
    """A source killed by a signal: ``exit_-15`` (c::signal)."""
    root = project(tmp_path)
    outside_inputs(monkeypatch)
    config = _config(root, ("feed", "kill -TERM $$"))
    made = registers.collect(root, config=config, environ=dict(os.environ), budget=10)
    assert not made["ok"] and made["sources"][0]["code"] == "exit_-15"
    assert made["files"] == []
    assert not (root / ".factory/research/inputs/feed").exists()


def test_day_file_is_a_directory(tmp_path, monkeypatch):
    """The day's file exists as a directory: ``not_a_file``, nothing
    replaced (c::not_a_file)."""
    root = project(tmp_path)
    outside_inputs(monkeypatch)
    day = Path(root) / ".factory/research/inputs/feed" / f"{registers.now()[:10]}.txt"
    day.mkdir(parents=True)
    config = _config(root, ("feed", "printf replaced"))
    made = registers.collect(root, config=config, environ=dict(os.environ), budget=10)
    assert made["sources"][0]["code"] == "not_a_file" and not made["ok"]
    assert day.is_dir()


def test_write_failure_is_not_spawn_failed(tmp_path, monkeypatch):
    """A write that cannot land is not ``spawn_failed`` — that code is the
    spawn's alone, and the section 5.1 table lists no handler for it, so the
    error leaves the collector (WR-registers-ideas-8)."""
    root = project(tmp_path)
    outside_inputs(monkeypatch)
    config = _config(root, ("feed", "printf x"))

    def refusing_write(path, data):
        raise OSError("no space left on device")

    monkeypatch.setattr(registers, "write_via_tmp", refusing_write)
    with pytest.raises(OSError):
        registers.collect(root, config=config, environ=dict(os.environ), budget=10)
