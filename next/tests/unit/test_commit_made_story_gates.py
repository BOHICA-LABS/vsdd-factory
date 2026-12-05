"""The ``commit.made`` event of the story gates (finding ORCH-106).

Through the real gates of a project built by ``gate_project`` (the e2e tally
sample; a survey opens the run; the gates run their own jobs): a gate that
has measured and written its record writes ``commit.made`` with the four
extras of [[table:event-types]] — the head it measured (never the base), the
story's branch as its specification holds it, the story, and no url — once
for a head of a story, read back with the event log's own reader. A served
stored record writes none; a path that measured nothing writes none; and a
failure of the log changes neither the gate's answer nor its exit — a byte
that is not UTF-8, a day file that cannot be read, a writer that fails,
whatever the class. The event carries the session that ran the gate. The
same holds with the flags of [[table:flag-story-checks]] on, through
flags-story's own gate.
"""

from __future__ import annotations

import os
import shutil
from datetime import datetime, timezone
from pathlib import Path

import pytest

from tests.unit import gate_project
from tests.unit import flags_story_project as world
from tests.unit import story_ready
from tests.unit.gate_project import STORY, run_gate

IMPL = gate_project.IMPLEMENTER


def _branch(root) -> str:
    """The story's branch as the gate's own specification holds it."""
    from vsdd.config import load
    from vsdd.state import worktrees

    return worktrees.branch_name(load(Path(root) / ".factory" / "factory.toml"), STORY)


def _events(root) -> list[dict]:
    """Every ``commit.made`` event of the project, read with the log's reader."""
    from vsdd.events import EventLog, events_dir_for

    directory = events_dir_for(root)
    read = EventLog(directory, "reader").read()
    return [event for event in read if event.get("type") == "commit.made"]


def _day_file(root) -> Path:
    """Today's day file of the project's log."""
    return (
        Path(root) / ".factory" / "local" / "events"
        / f"{datetime.now(timezone.utc).date().isoformat()}.jsonl"
    )


def _red(tmp_path, *, flags: bool = False):
    """A project with the story committed and the red gate measured."""
    if flags:
        root, run = world.make_project(tmp_path)
        head = world.red_world(root)
        env = world.env_with(root, IMPL)
    else:
        root, run = gate_project.make_project(tmp_path)
        head = gate_project.red_commit(root)
        env = gate_project.env_with(root, IMPL)
    code, result, err = run_gate(root, "gate", "red", "--story", STORY, "--run", run, env=env)
    assert code == 0 and result.get("passed") is True, (result, err)
    return root, run, head, env


def test_red_writes_one_event_with_the_four_extras(tmp_path):
    root, _run, head, _env = _red(tmp_path)
    events = _events(root)
    assert len(events) == 1, events
    event = events[0]
    assert event["head"] == head
    assert event["branch"] == _branch(root)
    assert event["story"] == STORY
    assert event["url"] == ""


def test_green_on_the_same_head_writes_no_second(tmp_path):
    root, run, head, env = _red(tmp_path)
    # The green gate measures the same head (the suite fails at the stub);
    # its record stands, but the head was counted at the red gate. A gate
    # that measured and did not pass answers ok true, exit 1 (3.1).
    code, result, err = run_gate(root, "gate", "green", "--story", STORY, "--run", run, env=env)
    assert result.get("ok") is True and result.get("passed") is False, (result, err)
    assert code == 1, (code, err)
    events = _events(root)
    assert len(events) == 1, events
    assert events[0]["head"] == head


def test_a_new_head_writes_one_more(tmp_path):
    root, run, _head, env = _red(tmp_path)
    assert len(_events(root)) == 1
    head = gate_project.commit_story(
        root, {"tally/blade.py": gate_project.BLADE_FIXED}, "the behaviour, written"
    )
    code, result, err = run_gate(root, "gate", "green", "--story", STORY, "--run", run, env=env)
    assert code == 0 and result.get("passed") is True, (result, err)
    events = _events(root)
    assert len(events) == 2, events
    assert events[1]["head"] == head
    assert events[1]["branch"] == _branch(root)


def test_a_served_stored_record_writes_none(tmp_path):
    root, run, _head, env = _red(tmp_path)
    # The events folder is pruned away after the measurement (a record older
    # than its event): the log lacks the head now, the red gate again is
    # served from its stored record, and the served path — which measured
    # nothing — writes no event for the head it never measured.
    shutil.rmtree(Path(root) / ".factory" / "local" / "events")
    code, result, err = run_gate(root, "gate", "red", "--story", STORY, "--run", run, env=env)
    assert code == 0 and result.get("passed") is True, (result, err)
    assert result.get("evidence"), result
    assert _events(root) == [], _events(root)


def test_a_path_that_measured_nothing_writes_none(tmp_path):
    root, run, head, env = _red(tmp_path)
    # The setup's measured head is on the log. A new head the log lacks is
    # committed, and the worktree is made dirty: the green gate refuses
    # before any measurement and writes no event for the new head.
    assert [event["head"] for event in _events(root)] == [head]
    gate_project.commit_story(
        root, {"tally/blade.py": gate_project.BLADE_FIXED}, "the behaviour, written"
    )
    stray = gate_project.worktree_of(root) / "scratch.txt"
    stray.write_text("an uncommitted file\n", encoding="utf-8")
    code, result, err = run_gate(root, "gate", "green", "--story", STORY, "--run", run, env=env)
    assert result.get("passed") is False and "uncommitted" in " ".join(result.get("failures", []))
    assert [event["head"] for event in _events(root)] == [head]
    # A refusal: the story is not in the run, nothing is measured.
    _code, refused, _err = run_gate(
        root, "gate", "red", "--story", "S-nothere", "--run", run, env=env
    )
    assert refused.get("ok") is False
    assert [event["head"] for event in _events(root)] == [head]


def test_an_unwritable_log_changes_no_answer_and_no_exit(tmp_path):
    root, run, _head, env = _red(tmp_path)
    assert len(_events(root)) == 1
    head = gate_project.commit_story(
        root, {"tally/blade.py": gate_project.BLADE_FIXED}, "the behaviour, written"
    )
    directory = Path(root) / ".factory" / "local" / "events"
    day = directory / f"{datetime.now(timezone.utc).date().isoformat()}.jsonl"
    directory.chmod(0o555)
    if day.is_file():
        day.chmod(0o444)
    try:
        code, result, err = run_gate(
            root, "gate", "green", "--story", STORY, "--run", run, env=env
        )
    finally:
        if day.is_file():
            day.chmod(0o644)
        directory.chmod(0o755)
    assert code == 0, err
    assert result.get("ok") is True and result.get("passed") is True, (result, err)
    assert result.get("sha") == head
    assert len(_events(root)) == 1


def test_an_undecodable_byte_is_no_crash(tmp_path):
    """A byte that is not UTF-8 in a retained day file is the log's own
    reader to replace: the green gate answers as it answers on a healthy
    log, and the new head still gets its ``commit.made`` (ORCH-106)."""
    root, run, head, env = _red(tmp_path)
    assert [event["head"] for event in _events(root)] == [head]
    with open(_day_file(root), "ab") as sink:
        sink.write(b'{"type":"x.y","note":"\xff"}\n')
    new_head = gate_project.commit_story(
        root, {"tally/blade.py": gate_project.BLADE_FIXED}, "the behaviour, written"
    )
    code, result, err = run_gate(root, "gate", "green", "--story", STORY, "--run", run, env=env)
    assert code == 0, err
    assert result.get("ok") is True and result.get("passed") is True, (result, err)
    events = _events(root)
    assert [event["head"] for event in events] == [head, new_head], events


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads any file")
def test_an_unreadable_day_file_is_no_crash(tmp_path):
    """A day file the process cannot read reads as empty, and the write
    against a file it cannot open fails swallowed: the gate's answer and its
    exit stand, whichever classes the reader and the writer raise."""
    root, run, head, env = _red(tmp_path)
    assert [event["head"] for event in _events(root)] == [head]
    day = _day_file(root)
    day.chmod(0o000)
    try:
        gate_project.commit_story(
            root, {"tally/blade.py": gate_project.BLADE_FIXED}, "the behaviour, written"
        )
        code, result, err = run_gate(
            root, "gate", "green", "--story", STORY, "--run", run, env=env
        )
    finally:
        day.chmod(0o644)
    assert code == 0, err
    assert result.get("ok") is True and result.get("passed") is True, (result, err)
    # Measured on the sealed commit and after the fix alike: the write is
    # tried and fails swallowed, so the log holds only the head the red
    # gate measured, never one for the new head.
    assert [event["head"] for event in _events(root)] == [head]


def test_a_writer_failure_of_any_class_stays_in_the_helper(tmp_path, monkeypatch):
    """The edge of the helper holds whatever the writer raises: a RuntimeError
    from a monkeypatched ``EventLog.log`` changes no answer — nothing rises."""
    from vsdd.events import EventLog

    root, _run, _head, _env = _red(tmp_path)

    def broken_log(self, type_, severity="info", **fields):
        raise RuntimeError("the writer is broken")

    monkeypatch.setattr(EventLog, "log", broken_log)
    ctx = type("Ctx", (), {"root": Path(root), "args": {}})()
    spec = {"story": STORY, "head": "a" * 40, "branch": "widen/x"}
    from vsdd.gates import gatelib

    gatelib._commit_made_event(ctx, spec)  # must not raise


def _origin_refusals(root) -> list[dict]:
    """Every ``origin.refused`` event of the project, read with the log's reader."""
    from vsdd.events import EventLog, events_dir_for

    directory = events_dir_for(root)
    read = EventLog(directory, "reader").read()
    return [event for event in read if event.get("type") == "origin.refused"]


@pytest.mark.origin_refused
def test_the_event_carries_the_callers_session(tmp_path):
    """The event's session is the one that ran the gate, carried to the job
    in its args; a run command of a caller with no verdict is refused
    (O-RUN), and the terminal's name stands where the job's args carry no
    session (ORCH-279)."""
    from vsdd.events import TERMINAL_SESSION

    root, run, _head, env = _red(tmp_path)
    events = _events(root)
    assert len(events) == 1, events
    assert events[0]["session_id"] == story_ready.SESSION, events

    head = gate_project.commit_story(
        root, {"tally/blade.py": gate_project.BLADE_FIXED}, "the behaviour, written"
    )
    # the bare call is refused: a run command of a caller with no verdict is
    # not the person's own route, so the head is never measured and no
    # second commit.made is written, and the refusal writes its one event —
    # under the terminal's name, for the call carries no marker.
    bare = {"HOME": str(Path(root).parent)}  # no VSDD_CALLER: the person's own route
    code, result, err = run_gate(root, "gate", "green", "--story", STORY, "--run", run, env=bare)
    assert code == 2, (code, err, result)
    assert "[origin/unjudged]" in err, err
    events = _events(root)
    assert len(events) == 1, events
    refused = _origin_refusals(root)
    assert len(refused) == 1, refused
    # the terminal's name: a gate job whose args carry no session writes
    # TERMINAL_SESSION. The gate's own --run is a required argument
    # (cmd_gate_story), so the job's path is asserted at the helper that
    # writes the event, as the test above calls it.
    from vsdd.gates import gatelib

    ctx = type("Ctx", (), {"root": Path(root), "args": {}})()
    gatelib._commit_made_event(ctx, {"story": STORY, "head": head, "branch": "widen/x"})
    events = _events(root)
    assert len(events) == 2, events
    assert events[1]["head"] == head, events
    assert events[1]["session_id"] == TERMINAL_SESSION, events


def test_the_flags_on_gate_writes_the_event(tmp_path):
    root, _run, head, _env = _red(tmp_path, flags=True)
    events = _events(root)
    assert len(events) == 1, events
    assert events[0]["head"] == head
    assert events[0]["branch"] == _branch(root)
    assert events[0]["story"] == world.STORY
    assert events[0]["url"] == ""
