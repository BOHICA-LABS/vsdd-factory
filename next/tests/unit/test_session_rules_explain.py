"""``vsdd explain`` (plan 3.2): the record's key set and line forms, the exit
codes, reading the newest of two daily files, and the unreadable log. ``te``'s
project path carries a space and a non-ASCII letter (the plan's environment)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

from tests.unit._repo import make_project

PY = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "py"


def spaced(tmp_path, name="main") -> Path:
    """Every ``te`` project is built under one parent directory whose name
    carries a space and a non-ASCII letter (the plan's environment); the leaf
    varies to keep a test's projects apart."""
    where = tmp_path / "expläin pröjekt" / name
    where.mkdir(parents=True, exist_ok=True)
    return where


def vsdd(*args, cwd, env=None):
    environment = {"HOME": str(Path.home()), "PATH": "/usr/bin:/bin:" + str(PY.parent)}
    environment.update(env or {})
    return subprocess.run(
        [sys.executable, "-B", str(PY / "cli.py"), *args],
        cwd=str(cwd), capture_output=True, text=True, env=environment, timeout=120,
    )


def seed(project: Path, events: list[dict], day=None) -> None:
    """Write block events into the project's log, as the runner would."""
    from vsdd.events import EventLog

    directory = project / ".factory" / "local" / "events"
    log = EventLog(directory, "seed")
    path = log._path_for(day if day is not None else date.today())
    for event in events:
        record = {key: value for key, value in event.items() if value is not None}
        log._append(path, _raw(record))


def _raw(record: dict) -> str:
    line = {
        "v": 1, "ts": record.get("ts", "2026-11-25T21:40:03.123Z"),
        "severity": record.get("severity", "block"),
        "session_id": "seed",
    }
    line.update(record)
    return json.dumps({key: value for key, value in line.items() if value is not None})


BLOCK = {
    "type": "rule.block", "id": "b-7f3a2c", "rule": "tests-first",
    "code": "no_red_evidence",
    "reason": "no failing test run is recorded for story S-1.02",
    "fix": "write the failing test, then run the red gate",
    "tool": "Edit", "target": "/some/target.rs",
    "agent_type": "vsdd-factory:implementer",
    "ts": "2026-11-25T21:40:03.123Z",
    "looked": 'evidence store, gate "red"',
}


def test_paths(tmp_path):
    """3.2: one key set, the line forms, the exit codes. The project sits
    under a path with a space and a non-ASCII letter, as the plan's
    environment says."""
    project = make_project(spaced(tmp_path))
    seed(project, [dict(BLOCK)])

    result = vsdd("explain", "b-7f3a2c", "--json", cwd=project)
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    assert data["ok"] is True
    assert set(data) == {
        "ok", "id", "at", "tool", "target", "command", "agent_type", "rule",
        "kind", "relax", "code", "reason", "fix", "looked", "error",
    }, sorted(data)
    assert data["id"] == "b-7f3a2c"
    assert data["rule"] == "tests-first"
    assert data["kind"] == "gate"
    assert data["relax"] == "tunable"
    assert data["at"] == "2026-11-25 21:40:03"
    assert data["looked"] == 'evidence store, gate "red"'
    text = vsdd("explain", "b-7f3a2c", cwd=project).stdout
    # The target is named relative to the project root, or absolute when the
    # record holds a path outside it:
    assert text.startswith("Blocked: Edit of ")
    assert " by vsdd-factory:implementer at 2026-11-25 21:40:03 UTC" in text
    assert "Rule:    tests-first (gate, can be relaxed in [hooks.rules.tests-first])" in text
    assert "Why:     no failing test run is recorded for story S-1.02" in text
    assert "Fix:     write the failing test, then run the red gate" in text
    assert "Looked at: evidence store, gate \"red\"" in text

    # A locked rule's line form; a runner block's; an unknown rule's:
    seed(project, [
        {**BLOCK, "id": "b-000001", "rule": "step-results", "code": "run_not_live",
         "ts": "2026-11-25T22:00:00.000Z"},
        {**BLOCK, "id": "b-000002", "rule": "runner", "code": "runner_bad_input",
         "ts": "2026-11-25T22:10:00.000Z"},
        {**BLOCK, "id": "b-000003", "rule": "no-such-rule", "code": "x",
         "ts": "2026-11-25T22:20:00.000Z"},
    ])
    locked = json.loads(vsdd("explain", "b-000001", "--json", cwd=project).stdout)
    assert locked["relax"] == "locked" and locked["kind"] == "gate"
    runner_text = vsdd("explain", "b-000002", cwd=project).stdout
    assert "Rule:    runner (the hook runner itself)" in runner_text
    unknown_text = vsdd("explain", "b-000003", cwd=project).stdout
    assert "not a rule of this plugin version" in unknown_text

    # A missing field prints (not recorded); Fix and Looked at lines only
    # when present:
    seed(project, [{**BLOCK, "id": "b-000004", "reason": "", "fix": "", "looked": "",
                    "ts": "2026-11-25T23:00:00.000Z"}])
    sparse_text = vsdd("explain", "b-000004", cwd=project).stdout
    assert "Why:     (not recorded)" in sparse_text
    assert "Fix:" not in sparse_text
    assert "Looked at:" not in sparse_text

    # Unknown id (exit 1); both and neither arguments (exit 2):
    result = vsdd("explain", "b-nonesuch", cwd=project)
    assert result.returncode == 1
    assert "no block b-nonesuch is recorded for this project;" in result.stdout
    assert "vsdd explain --last" in result.stdout
    assert vsdd("explain", cwd=project).returncode == 2
    assert vsdd("explain", "b-7f3a2c", "--last", cwd=project).returncode == 2

    # The negative answers carry the record's whole key set under --json too,
    # empty but `error` (WR-review 3): the unknown id, --last with none, and
    # a missing event directory.
    keys = {
        "ok", "id", "at", "tool", "target", "command", "agent_type", "rule",
        "kind", "relax", "code", "reason", "fix", "looked", "error",
    }
    unknown = vsdd("explain", "b-nonesuch", "--json", cwd=project)
    assert unknown.returncode == 1
    no_id = json.loads(unknown.stdout)
    assert set(no_id) == keys, sorted(no_id)
    assert no_id["error"] == (
        "no block b-nonesuch is recorded for this project; vsdd explain --last "
        "shows the most recent block"
    )
    assert no_id["id"] == "" and no_id["reason"] == "" and no_id["rule"] == ""
    last_none = vsdd("explain", "--last", "--json", cwd=make_project(spaced(tmp_path, "empty")))
    assert last_none.returncode == 1
    none_data = json.loads(last_none.stdout)
    assert set(none_data) == keys
    assert none_data["error"] == "no block is recorded for this project"
    no_dir = vsdd("explain", "--last", "--json", cwd=project, env={
        "VSDD_EVENTS_DIR": str(project / "gone" / "events"),
    })
    assert no_dir.returncode == 1
    dir_data = json.loads(no_dir.stdout)
    assert set(dir_data) == keys
    assert dir_data["error"] == "no block is recorded for this project"


def test_last(tmp_path):
    """``--last``: the newest of all — two daily files, two blocks in the
    newer file, and the newest line wins. A ``rule.would_block`` line newer
    than every block is no block, and is not what ``--last`` answers with
    (WR-review 5.3)."""
    project = make_project(spaced(tmp_path))
    today = date.today()
    seed(project, [{**BLOCK, "id": "b-old", "ts": "2026-11-20T10:00:00.000Z"}],
         day=today - timedelta(days=5))
    seed(project, [
        {**BLOCK, "id": "b-newer", "ts": "2026-11-25T08:00:00.000Z"},
        {**BLOCK, "id": "b-newest", "ts": "2026-11-25T09:00:00.000Z"},
    ], day=today)
    # A newer non-block line, of the shape the runner writes at advise strength:
    from vsdd.events import EventLog

    newer = EventLog(project / ".factory" / "local" / "events", "seed")
    newer.log(
        "rule.would_block", "warn", id="b-would", rule="tests-first",
        code="no_red_evidence", reason="would have blocked",
    )

    result = vsdd("explain", "--last", "--json", cwd=project)
    assert result.returncode == 0
    data = json.loads(result.stdout)
    assert data["id"] == "b-newest"

    # Unknown id suggests --last; --last with none is the shorter sentence:
    result = vsdd("explain", "--last", cwd=make_project(spaced(tmp_path, "empty")))
    assert result.returncode == 1
    assert "no block is recorded for this project" in result.stdout


def test_unreadable(tmp_path):
    """A torn line is skipped; a JSON list is not a block; a non-UTF-8 byte
    costs its line, never the command (WR-review 14); the log directory being
    a file is refused (exit 2), a missing one is the negative answer."""
    project = make_project(spaced(tmp_path))
    directory = project / ".factory" / "local" / "events"
    directory.mkdir(parents=True)
    today = date.today()
    good = _raw({**BLOCK, "id": "b-good"})
    (directory / f"{today}.jsonl").write_bytes(
        b'"\xc3 fairness torn\n'  # a torn multi-byte character before the block
        + good.encode("utf-8") + b"\n" + json.dumps([1, 2]).encode() + b"\n"
    )
    result = vsdd("explain", "--last", "--json", cwd=project)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["id"] == "b-good"

    # The event log path is a file: unreadable, exit 2, the log named.
    blocker = project / "the-events"
    blocker.write_text("x", encoding="utf-8")
    result = vsdd("explain", "--last", cwd=project, env={
        "VSDD_EVENTS_DIR": str(blocker),
    })
    assert result.returncode == 2
    assert "cannot read the event log at" in result.stderr

    # A daily file that cannot be opened: exit 2 with the plan's message,
    # never an internal error of the command (WR-session-rules-C1-1). The
    # fault is a chmod-000, which denies nothing to root, so both this and
    # the listing half below are guarded for it (finding
    # co-support-cmds-C1-4): under a user both halves run and assert; as
    # root the command is right and they would not.
    if os.geteuid() != 0:
        sealed = project / ".factory" / "local" / "sealed-events"
        sealed.mkdir(parents=True)
        day_file = sealed / f"{today}.jsonl"
        day_file.write_text(_raw({**BLOCK, "id": "b-sealed"}), encoding="utf-8")
        day_file.chmod(0o000)
        try:
            result = vsdd("explain", "--last", cwd=project, env={"VSDD_EVENTS_DIR": str(sealed)})
            assert result.returncode == 2, result.stdout
            assert "cannot read the event log at" in result.stderr
        finally:
            day_file.chmod(0o644)

    # A directory whose listing fails: answered as "no block" while the scan
    # swallowed the fault (WR-session-rules-C1-1); it is a refusal instead.
    if os.geteuid() != 0:
        hidden = project / ".factory" / "local" / "hidden-events"
        hidden.mkdir(parents=True)
        (hidden / f"{today}.jsonl").write_text(_raw({**BLOCK, "id": "b-hidden"}), encoding="utf-8")
        hidden.chmod(0o000)
        try:
            result = vsdd("explain", "--last", cwd=project, env={"VSDD_EVENTS_DIR": str(hidden)})
            assert result.returncode == 2, result.stdout
            assert "cannot read the event log at" in result.stderr
        finally:
            hidden.chmod(0o755)

    # A missing directory is simply no block (exit 1):
    result = vsdd("explain", "--last", cwd=project, env={
        "VSDD_EVENTS_DIR": str(project / "gone" / "events"),
    })
    assert result.returncode == 1


def test_remedy(tmp_path):
    """1.4 row 1: a real tests-first block through the launcher, then
    ``vsdd -C <worktree> explain <id>`` from another directory answers with
    the reason and ``--last`` agrees — the log read is the governing
    project's, never the start directory's."""
    import re as _re

    from tests.hooks import runner_helpers as helpers

    project = helpers.make_project(spaced(tmp_path, "remedy"))
    (project / ".factory" / "factory.toml").write_text(
        'schema = 1\n[paths]\nsource = ["src/**"]\n', encoding="utf-8"
    )
    worktree = project / ".worktrees" / "S-0.02"
    worktree.mkdir(parents=True)
    git_dir = project / ".git" / "worktrees" / "S-0.02"
    git_dir.mkdir(parents=True)
    (worktree / ".git").write_text(f"gitdir: {git_dir}\n", encoding="utf-8")
    (git_dir / "HEAD").write_text("ref: story/S-0.02\n", encoding="utf-8")
    (worktree / "src").mkdir()
    (worktree / "src" / "lib.rs").write_text("fn main() {}\n", encoding="utf-8")

    payload = {
        "hook_event_name": "PreToolUse", "tool_name": "Edit",
        "session_id": "sess_remedy", "agent_type": "vsdd-factory:implementer",
        "agent_id": "agt_remedy", "cwd": str(worktree),
        "tool_input": {"file_path": str(worktree / "src/lib.rs"),
                       "old_string": "fn main() {}", "new_string": "fn main() { x }\n"},
    }
    launch, _plugin = helpers.launch_copy(tmp_path / "copy")
    result = helpers.launch(
        "sh", launch, ["hook", "gate"], cwd=worktree, project=project,
        stdin_text=json.dumps(payload), env={"VSDD_FACTORY_ROOT": str(project)})
    assert result.returncode == 2, result.stderr
    head = result.stderr.splitlines()[0]
    block_id = _re.search(r"\[(?:[^/\s]+)/(\S+) (b-[0-9a-f]{6})\]", head).group(2)

    somewhere_else = tmp_path / "elsewhere"
    somewhere_else.mkdir()
    answered = vsdd("-C", str(worktree), "explain", block_id, cwd=somewhere_else)
    assert answered.returncode == 0, (answered.stdout, answered.stderr)
    assert "Rule:    tests-first" in answered.stdout
    assert "Why:     " in answered.stdout and "Fix:     " in answered.stdout
    assert "[tests-first/no_red_evidence" in head  # the rule the id belongs to

    last = vsdd("-C", str(worktree), "explain", "--last", "--json", cwd=somewhere_else)
    assert last.returncode == 0
    assert json.loads(last.stdout)["id"] == block_id
