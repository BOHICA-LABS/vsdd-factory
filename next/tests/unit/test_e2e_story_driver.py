"""The story tier's driver: the leg flags, the three kills over the one
driver, and what the driver records of a session it ended (plan
e2e-story.md 3.1 to 3.3, 5.2; RE 3.2, 4.5).

Everything here runs through the stand-in ``claude`` of
``test_e2e_probe.py`` (its :class:`Run` harness): no test of this module
starts a real session. The kills are proved through ``run.main`` with the
trigger stood in, and on real state in :func:`test_triggers_fire_on_real_state`.
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import threading
import time
from pathlib import Path

import pytest

from tests.e2e import kills as kills_module
from tests.e2e import legs
from tests.unit.test_e2e_probe import BASE_RESULT, Run, _attempt_dirs, _standin

FAKE = Run.__module__  # the harness's module: tests/unit/test_e2e_probe.py


@pytest.fixture(scope="module")
def template(tmp_path_factory):
    """The loaded fixture, once; every driver run takes a copy."""
    from tests.e2e.fixtures.load import load

    summary = load("story-ready", tmp_path_factory.mktemp("sd-template") / "proj", local=True)
    return Path(summary["directory"])


@pytest.fixture(autouse=True)
def _no_caller_home(tmp_path, monkeypatch):
    """No test resolves a claude home to the person's own (as tp's)."""
    home = tmp_path / "caller-home"
    home.mkdir(exist_ok=True)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)


_GOOD = {
    "session_id": "sess-driver-1",
    "result": BASE_RESULT,
    "record_id": "wf_sd_good",
}


# --------------------------------------------------------------------------
# sd::plain -- the default leg is the base's command line (1.4 row 1)


def test_plain_is_the_base_command_line(template, tmp_path):
    """Row 1: no new flag, the base's command line, its 13 checks; and the
    probe of the default leg is the story probe itself, not a copy."""
    from tests.e2e.probes.story import PROBE

    assert legs.probe_for("", tmp_path) is PROBE  # the break: a copy
    run = Run(tmp_path, template)
    run.plan.update(dict(_GOOD, num_records=0))
    code, out = run.run_main()
    assert code == 1, out  # the unloaded template: the story checks speak
    command = json.loads((run.dir / "attempt-1" / "command.json").read_text())
    assert "--no-session-persistence" not in command["argv"]
    assert "--strict-mcp-config" in command["argv"]
    report = json.loads((run.dir / "attempt-1" / "report.json").read_text())
    assert report["leg"] == ""
    names = [check["name"] for check in report["checks"]]
    assert len(names) == 13, names  # the base's 13 checks
    record = json.loads((run.dir / "run.json").read_text())
    assert "leg" not in record  # the default leg stores no leg record (3.2)
    assert record["attempts"][-1]["kill"] == ""


# --------------------------------------------------------------------------
# sd::smoke_needs -- C1, C4 and the public names (RE 3.1)


def test_allowed_tools_pair_follows_the_probe(template, tmp_path, monkeypatch):
    """C1: the pair `--allowedTools <list>` stands in the line when the
    probe names tools and is left out when it names none."""
    import dataclasses

    from tests.e2e import legs as legs_module
    from tests.e2e.probes.story import PROBE

    bare = Run(tmp_path / "bare", template)
    bare.plan.update({"result": BASE_RESULT, "num_records": 0, "exit_code": 0})
    bare_probe = dataclasses.replace(PROBE, allowed_tools="")
    with monkeypatch.context() as m:
        m.setattr(legs_module, "probe_for", lambda leg, run_dir: bare_probe)
        code, _out = bare.run_main()
    assert code == 1
    command = json.loads((bare.dir / "attempt-1" / "command.json").read_text())
    assert "--allowedTools" not in command["argv"]

    tooled = Run(tmp_path / "tooled", template)
    tooled.plan.update({"result": BASE_RESULT, "num_records": 0, "exit_code": 0})
    code, _out = tooled.run_main()
    assert code == 1
    command = json.loads((tooled.dir / "attempt-1" / "command.json").read_text())
    pair = command["argv"][command["argv"].index("--allowedTools") + 1]
    assert pair == PROBE.allowed_tools


def test_workflow_file_reads_the_run_record(template, tmp_path):
    """C4: the plugin file the checks name is the run record's ``workflow``
    key, ``story`` without it."""
    from tests.e2e.probe import _workflow_file, collect
    from tests.e2e.probes.story import PROBE

    run = Run(tmp_path, template)
    run.plan.update({"result": BASE_RESULT, "num_records": 0, "record_id": "wf_c4"})
    evidence = collect(run.dir)
    assert _workflow_file(evidence) == "story"
    record = json.loads((run.dir / "run.json").read_text())
    record["workflow"] = "wave"
    (run.dir / "run.json").write_text(json.dumps(record))
    evidence = collect(run.dir)
    assert _workflow_file(evidence) == "wave"
    assert PROBE.workflow == "story"  # the probe's own name is unchanged


def test_public_names_are_the_underscore_functions():
    """RE 3.1, item 4: each public name is the underscore function of the
    same name, bound at its file's end."""
    import tests.e2e.probe as pb
    import tests.e2e.run as rn

    assert pb.refused_step_calls is pb._refused_step_calls
    assert pb.is_survey_payload is pb._is_survey_payload
    assert rn.claude_version is rn._claude_version
    assert rn.version_tuple is rn._version_tuple
    assert rn.build_drift is rn._build_drift
    assert rn.plugin_source is rn._plugin_source
    assert rn.load_problem_line is rn._load_problem_line


# --------------------------------------------------------------------------
# sd::kill_leg -- row 2 through main, the trigger stood in


@pytest.mark.parametrize("name", ("boundary", "midstep"))
def test_kill_leg_restarts_by_the_same_command(template, tmp_path, monkeypatch, name):
    """Row 2: attempt 1 ended at the trigger, `kill.json` written, attempt 2
    started by the same call; the cause of the killed attempt is
    `killed:<name>` (3.2), and the restart is not itself killed."""
    monkeypatch.setattr(kills_module, "LOCK_WAIT", 5)
    _stand_in_due(monkeypatch, name)
    run = Run(tmp_path, template)
    # Attempt 1 runs long enough for the kill to bite mid-session; attempt
    # 2 answers at once (the per-attempt overlay of fake_claude).
    code, out = run.run_main(
        dict(_GOOD, num_records=0, attempts={"1": {"sleep": "600"}}),
        "--kill", name,
    )
    assert code == 1, out  # the unloaded template: the story checks speak
    assert _attempt_dirs(run.dir) == ["attempt-1", "attempt-2"], out
    record = json.loads((run.dir / "run.json").read_text())
    first, second = record["attempts"]
    assert first["killed"] is True and first["kill"] == name
    assert second["killed"] is False and second["kill"] == ""
    kill_record = json.loads((run.dir / "kill.json").read_text())
    for key in ("kill", "at", "trigger", "session_id", "recorded", "verdict",
                "verdict_error", "lock", "run_record", "in_flight"):
        assert key in kill_record, key
    assert kill_record["kill"] == name
    # A session killed mid-run leaves no result and no captured payload
    # (PR7-1): the record's session id is empty and `run_record` false.
    assert kill_record["session_id"] == ""
    assert kill_record["run_record"] is False
    report = json.loads((run.dir / "attempt-2" / "report.json").read_text())
    causes = {a["n"]: a["cause"] for a in report["attempts"]}
    assert causes[1] == f"killed:{name}", causes
    assert "leg" in report


def test_the_kill_fires_on_real_state(template, tmp_path, monkeypatch):
    """sd::triggers: each `due` on real state, false before, true at the
    fact. The boundary trigger fires when a review step is recorded; the
    midstep trigger needs the tests step AND an uncommitted file."""
    run = Run(tmp_path, template)
    boundary = kills_module.KILLS["boundary"]
    fired, text = boundary.due(run.dir)
    assert fired is False and "not yet" in text
    from vsdd.events import EventLog

    log = EventLog(run.dir / "project" / ".factory" / "local" / "events", "sess-trig")
    log.log("step.recorded", "info", run="r", workflow="story", subject="S-1.01",
            name="tests", attempt=1)
    fired, _text = boundary.due(run.dir)
    assert fired is False  # the tests step is no review
    log.log("step.recorded", "info", run="r", workflow="story", subject="S-1.01",
            name="review-adversary-l1-p1", attempt=1)
    fired, text = boundary.due(run.dir)
    assert fired is True and "review" in text

    # The midstep trigger: the tests step is recorded (above); a clean
    # worktree is "not yet", uncommitted work fires.
    midstep = kills_module.KILLS["midstep"]
    worktree = run.dir / "project" / ".worktrees" / "S-1.01"
    (worktree / "tally").mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "-C", str(worktree), "init", "-q"], check=True)
    (worktree / "tally" / "new.py").write_text("x = 1\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(worktree), "add", "-A"], check=True)
    subprocess.run(
        ["git", "-C", str(worktree), "-c", "user.name=t", "-c", "user.email=t@t",
         "commit", "-qm", "clean"], check=True,
    )
    fired, text = midstep.due(run.dir)
    assert fired is False and "clean" in text  # the break: firing without the file
    (worktree / "tally" / "newer.py").write_text("y = 2\n", encoding="utf-8")
    fired, text = midstep.due(run.dir)
    assert fired is True, text

    # The break of the plan's midstep row: a dirty worktree with NO tests
    # step recorded is "not yet" -- the trigger reads both facts, never the
    # dirt alone (WR-e2e-story-13).
    other = Run(tmp_path / "no-tests-step", template)
    bare_worktree = other.dir / "project" / ".worktrees" / "S-1.01"
    bare_worktree.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "-C", str(bare_worktree), "init", "-q"], check=True)
    (bare_worktree / "dirty.py").write_text("x = 1\n", encoding="utf-8")
    fired, text = midstep.due(other.dir)
    assert fired is False and "no tests step" in text, text


def test_a_torn_double_log_line_is_not_yet(tmp_path):
    """3.3: `due` never raises -- a torn line of the double's call log makes
    the ciwait trigger answer "not yet", not a JSONDecodeError through
    `control.calls` (WR-e2e-story-4)."""
    from tests.doubles.gh import control, gh_double

    state = tmp_path / "gh-double"
    control.seed(state, tmp_path / "origin.git")
    gh_double.update_state(state, lambda s: {
        **s, "pulls": [{"number": 1, "state": "OPEN", "head": "story/S-1.01", "base": "main"}]
    })
    (state / "log.jsonl").write_text('{"argv": ["pr", "chec\n', encoding="utf-8")
    fired, text = kills_module.KILLS["ciwait"].due(tmp_path)
    assert fired is False and "not yet" in text, text


def test_a_fault_of_the_midstep_git_call_is_not_yet(tmp_path, monkeypatch):
    """3.3: `due` never raises -- a git call that cannot run at all answers
    "not yet" (WR-e2e-story-4), the same as an unreadable event log. The
    `tests` step is recorded first (WR-e2e-story-4 part 2): without it the
    trigger stops at "no tests step recorded" and never reaches the git
    call, so a narrowed except slips through."""

    def broken(*args, **kwargs):
        raise OSError("git vanished")

    from vsdd.events import EventLog

    log = EventLog(tmp_path / "project" / ".factory" / "local" / "events", "sess-git")
    log.log("step.recorded", "info", run="r", workflow="story", subject="S-1.01",
            name="tests", attempt=1)
    monkeypatch.setattr(kills_module.subprocess, "run", broken)
    fired, text = kills_module.KILLS["midstep"].due(tmp_path)
    assert fired is False and "not yet" in text, text
    assert "cannot be read" in text, text  # the trigger's input fault, not the log's


def test_a_raising_watch_ends_and_records_the_session(template, tmp_path, monkeypatch):
    """3.3, the wait's other side (WR-e2e-story-4): a watch that raises out
    of itself ends the session's group and records `killed` with the fault
    on the attempt entry (`watch_error`), and the diagnosed cause is the
    watch's own, never `timeout` -- no limit ran out (WR-e2e-story-C1-4)."""
    from tests.e2e.probe import diagnose_attempt, run_attempt, run_checks, collect

    run = Run(tmp_path, template)
    run.plan.update({"result": BASE_RESULT, "sleep": "600", "record_id": "wf_sd_watch"})

    def raiser(run_dir, attempt_dir):
        raise RuntimeError("the watch exploded")

    started = threading.Event()
    holder: dict = {}

    class WatchedPopen(subprocess.Popen):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            holder["pid"] = self.pid
            started.set()

    import tests.e2e.probe as probe_module

    monkeypatch.setattr(probe_module.subprocess, "Popen", WatchedPopen)
    options = run.options()
    options["watch"] = raiser
    options["watch_every"] = 0.2
    run_attempt(PROBE_OF(run), run.dir, options)
    assert started.wait(60.0)
    record = json.loads((run.dir / "run.json").read_text())
    entry = record["attempts"][-1]
    try:
        _assert_group_dead(holder.get("pid"))
        assert entry["killed"] is True, entry
        assert not entry["kill"], entry  # no kill answered: the name stays empty
        assert "exploded" in entry["watch_error"], entry  # the fault is on the record
        evidence = collect(run.dir)
        attempt = evidence.last
        assert attempt.watch_error == entry["watch_error"], attempt
        assert diagnose_attempt(evidence, attempt, run_checks(evidence, PROBE_OF(run).checks)) \
            == "watch_error", attempt
    finally:
        _kill_group_of(holder.get("pid"))  # hygiene, whichever way the assertions go
    assert not entry["timed_out"], entry  # no limit ran out (WR-e2e-story-C1-4)


def test_a_lock_store_that_cannot_be_read_is_a_held_entry(template, tmp_path, monkeypatch):
    """5.1, the wait's row (WR-e2e-story-4): a lock store that raises in the
    snapshot's wait is recorded as a held entry naming the error -- the
    snapshot is written, and no attempt starts on an unreadable lock."""
    from tests.e2e.probe import collect, run_checks
    from vsdd.state import locks as locks_module
    from vsdd.state.store import StoreCorrupt

    run = Run(tmp_path, template)
    run.seed_attempt(1, result=dict(BASE_RESULT, session_id="s-1"), killed=True, cost=6.0)
    record = json.loads((run.dir / "run.json").read_text())
    record["attempts"][0]["kill"] = "boundary"
    (run.dir / "run.json").write_text(json.dumps(record))
    attempt = collect(run.dir).last

    def broken(project):
        raise StoreCorrupt("corrupt", f"{project}: the lock store is gone")

    monkeypatch.setattr(locks_module, "lock_entries", broken)
    snapshot = kills_module.snapshot(run.dir, attempt, kills_module.KILLS["boundary"])
    assert snapshot["lock"], "the fault is not recorded"
    assert "error" in snapshot["lock"][0], snapshot["lock"]
    # The `restarted` check reads the held entry and fails, naming it.
    (run.dir / "kill.json").write_text(json.dumps(snapshot), encoding="utf-8")
    results = run_checks(collect(run.dir), legs.probe_for("boundary", run.dir).checks)
    restarted = next(r for r in results if r.name == "restarted")
    assert not restarted.ok and "stayed held" in restarted.text, restarted.text


def test_the_ciwait_restart_watch_sets_the_checks_pass(tmp_path):
    """Row 4's second half (3.3): the restart watch, over a captured `story
    deliver` payload, sets the open pull request's checks to `pass` and
    answers ""; without such a payload it answers "" and changes nothing.
    It may run twice; the state is absolute."""
    from tests.doubles.gh import control

    state = tmp_path / "gh-double"
    control.seed(state, tmp_path / "origin.git")
    control.set_checks(state, {1: [{"name": "ci", "bucket": "pending", "link": ""}]})
    attempt_dir = tmp_path / "attempt-2"
    hooks = attempt_dir / "hooks" / "PreToolUse"
    hooks.mkdir(parents=True)
    deliver = {
        "hook_event_name": "PreToolUse", "tool_name": "Bash",
        "tool_input": {"command": "vsdd -C proj story deliver --story S-1.01 --json"},
    }
    (hooks / "deliver.json").write_text(json.dumps(deliver), encoding="utf-8")
    answer = kills_module._restart_watch_ciwait(tmp_path, attempt_dir)
    assert answer == ""
    checks = control.read(state).get("checks") or {}
    buckets = [one["bucket"] for one in checks.get("1", [])]
    assert buckets == ["pass"], checks

    # Without a payload: no change.
    control.set_checks(state, {1: [{"name": "ci", "bucket": "pending", "link": ""}]})
    empty = tmp_path / "attempt-3"
    (empty / "hooks" / "PreToolUse").mkdir(parents=True)
    answer = kills_module._restart_watch_ciwait(tmp_path, empty)
    assert answer == ""
    checks = control.read(state).get("checks") or {}
    buckets = [one["bucket"] for one in checks.get("1", [])]
    assert buckets == ["pending"], checks


def test_ciwait_trigger_needs_an_open_pull_request(tmp_path):
    """The ciwait trigger: false with no open pull request, true once the
    double holds one OPEN and the run asked for its checks."""
    from tests.doubles.gh import control, gh_double

    state = tmp_path / "gh-double"
    run_dir = tmp_path
    run_dir.mkdir(exist_ok=True)
    due = kills_module.KILLS["ciwait"].due
    fired, _text = due(run_dir)
    assert fired is False  # no state at all
    control.seed(state, tmp_path / "origin.git")
    fired, _text = due(run_dir)
    assert fired is False  # no pull request
    gh_double.update_state(state, lambda s: {
        **s, "pulls": [{"number": 1, "state": "OPEN", "head": "story/S-1.01", "base": "main"}]
    })
    fired, _text = due(run_dir)
    assert fired is False  # the checks are not asked for yet
    (state / "log.jsonl").touch(exist_ok=True)
    with open(state / "log.jsonl", "a", encoding="utf-8") as handle:
        handle.write(json.dumps({"argv": ["pr", "checks", "1"], "cwd": ""}) + "\n")
    fired, text = due(run_dir)
    assert fired is True, text


# --------------------------------------------------------------------------
# sd::window -- an interrupt at the pid write (C2)


def test_interrupt_at_the_pid_write_is_caught_and_recorded(template, tmp_path, monkeypatch):
    """An interrupt that lands while the driver is still starting the
    session -- at the pid write -- terminates the group and records
    `killed` (C2; S6R-first-run-7). The wait loop itself is made
    observable: a stand-in for Popen signals the watcher from inside its
    constructor, which the try spans."""
    from tests.e2e.probe import run_attempt

    run = Run(tmp_path, template)
    ready = tmp_path / "fake-ready"
    run.plan.update({"result": BASE_RESULT, "sleep": "600", "record_id": "wf_sd_window",
                     "ready_file": str(ready)})
    started = threading.Event()
    holder: dict = {}

    class WatchedPopen(subprocess.Popen):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            holder["pid"] = self.pid
            started.set()

    import tests.e2e.probe as probe_module

    monkeypatch.setattr(probe_module.subprocess, "Popen", WatchedPopen)

    def interrupt() -> None:
        assert started.wait(60.0)
        os.kill(os.getpid(), signal.SIGINT)

    previous = signal.signal(signal.SIGINT, signal.default_int_handler)
    timer = threading.Thread(target=interrupt)
    timer.start()
    raised = False
    try:
        run_attempt(PROBE_OF(run), run.dir, run.options())
    except KeyboardInterrupt:
        raised = True
    finally:
        timer.join()
        signal.signal(signal.SIGINT, previous)
    assert raised, "the interrupt never landed"

    def _context() -> str:
        stderr = run.dir / "attempt-1" / "stderr.txt"
        record_path = run.dir / "run.json"
        return (
            f"stderr: {stderr.read_text(encoding='utf-8')[:400] if stderr.is_file() else '(none)'}"
            f"; run.json: {record_path.read_text(encoding='utf-8')[:400] if record_path.is_file() else '(none)'}"
        )

    record = json.loads((run.dir / "run.json").read_text())
    entry = record["attempts"][-1]
    # The group's death is read before any cleanup touches it: the record's
    # `killed` is the driver's doing, not the test's (WR-e2e-story-24). The
    # death assertion carries the context in its failure, and every
    # assertion stands inside the try whose finally kills the group -- a
    # failing assertion must not leave the stand-in's 600 s group running
    # (WR-e2e-story-C1-5).
    try:
        _assert_group_dead(holder.get("pid"), _context())
        assert entry["killed"] is True, _context()
        assert entry["timed_out"] is False, _context()
        assert entry["cost_usd"] == pytest.approx(6.0), _context()  # a killed attempt pays the cap
    finally:
        _kill_group_of(holder.get("pid"))  # hygiene, whichever way the assertions went


def test_the_constructor_is_signal_critical(template, tmp_path, monkeypatch):
    """WR-e2e-story-13 f: the driver blocks SIGINT and SIGTERM across the
    Popen constructor -- an interrupt arriving while the session is being
    started waits for the driver's own unblock, right after the
    constructor and inside the try, where `process` is assigned, so a
    half-built session is never orphaned -- and restores the caller's mask
    after, whatever the constructor did (the finally). The break is the
    mask removed, or leaked: either assertion fails. The mask is read
    inside the constructor rather than raced against a delivered signal --
    a pytest process carries bystander threads that unblock SIGINT and
    eat a process-directed kill (measured), so the delivery point of a
    real signal is not observable deterministically here; the grouped
    consequences of an interrupt that lands beside the constructor are
    sd::window's (test_interrupt_at_the_pid_write_is_caught_and_recorded)."""
    from tests.e2e.probe import run_attempt

    run = Run(tmp_path, template)
    run.plan.update(dict(_GOOD, record_id="wf_sd_mask"))
    seen: dict = {}

    class WatchedPopen(subprocess.Popen):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            #: pthread_sigmask(SIG_BLOCK, ()) reads the current mask
            #: without changing it.
            seen["during"] = signal.pthread_sigmask(signal.SIG_BLOCK, ())
            seen["holder_pid"] = self.pid

    import tests.e2e.probe as probe_module

    monkeypatch.setattr(probe_module.subprocess, "Popen", WatchedPopen)
    run_attempt(PROBE_OF(run), run.dir, run.options())

    blocking = seen["during"]
    assert signal.SIGINT in blocking and signal.SIGTERM in blocking, blocking
    # The mask is restored after the try: the caller's own signal
    # disposition is untouched.
    restored = signal.pthread_sigmask(signal.SIG_BLOCK, ())
    assert signal.SIGINT not in restored and signal.SIGTERM not in restored, restored
    # The run itself ended whole: one clean attempt on the record.
    record = json.loads((run.dir / "run.json").read_text())
    assert record["attempts"][-1]["killed"] is False, record


def test_the_session_starts_unblocked_and_ends_on_the_drivers_sigterm(
    template, tmp_path, monkeypatch
):
    """WR-e2e-story-C2-1, the ruled test: the child never starts with a
    blocked signal. run_attempt blocks SIGINT and SIGTERM across the
    Popen constructor, and a signal mask crosses fork and exec -- a child
    left with the block ignores the story kill's SIGTERM to its group,
    and _terminate answers with SIGKILL 30 s later (exit -9, measured).
    The stand-in records its own mask at start: it is empty of SIGINT and
    SIGTERM, and the driver's kill answers with its SIGTERM exit (-15)
    well inside the grace. Break: the child's mask left blocked (the
    preexec gone)."""
    from tests.e2e.probe import run_attempt

    run = Run(tmp_path, template)
    mask_file = tmp_path / "child-mask.json"
    run.plan.update({"result": BASE_RESULT, "sleep": "600", "record_id": "wf_sd_mask_child",
                     "child_mask": str(mask_file)})
    started = threading.Event()
    holder: dict = {}

    class WatchedPopen(subprocess.Popen):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            holder["pid"] = self.pid
            started.set()

    import tests.e2e.probe as probe_module

    monkeypatch.setattr(probe_module.subprocess, "Popen", WatchedPopen)

    def watch(run_dir, attempt_dir):
        # The kill waits for the child's own mask record: the file is
        # written by the session at its start, and the read of it must not
        # race a child still booting.
        return "kill" if mask_file.is_file() else ""

    options = run.options()
    options["watch"] = watch
    options["watch_every"] = 0.2
    run_attempt(PROBE_OF(run), run.dir, options)
    assert started.wait(60.0)
    record = json.loads((run.dir / "run.json").read_text())
    entry = record["attempts"][-1]
    try:
        _assert_group_dead(holder.get("pid"))
        assert entry["killed"] is True, entry
        assert mask_file.is_file(), entry
        blocked = json.loads(mask_file.read_text(encoding="utf-8"))
        assert "SIGINT" not in blocked and "SIGTERM" not in blocked, blocked
        # The story kill's SIGTERM did the work: -15, not the SIGKILL the
        # 30 s grace ends with when a masked child cannot hear it.
        assert entry["exit_code"] == -15, entry
        assert entry["seconds"] < 25, entry
    finally:
        _kill_group_of(holder.get("pid"))  # hygiene, whichever way the assertions went


def test_the_wait_loop_polls_unblocked(template, tmp_path, monkeypatch):
    """WR-e2e-story-C2-1, part 2: the driver's own mask is the caller's
    again by the wait loop's first poll -- the restore stands right after
    the constructor, inside the try, so a SIGTERM to the driver lands
    while the session runs, not after it (statement C2). The watch reads
    the main thread's mask from inside the loop, where no bystander can
    answer for it. Break: the restore after the constructor removed."""
    from tests.e2e.probe import run_attempt

    run = Run(tmp_path, template)
    run.plan.update(dict(_GOOD, record_id="wf_sd_mask_loop"))
    seen: dict = {}

    def watch(run_dir, attempt_dir):
        if "loop" not in seen:
            seen["loop"] = signal.pthread_sigmask(signal.SIG_BLOCK, ())
        return "kill"

    options = run.options()
    options["watch"] = watch
    options["watch_every"] = 0.2
    run_attempt(PROBE_OF(run), run.dir, options)
    assert "loop" in seen, seen
    blocking = seen["loop"]
    assert signal.SIGINT not in blocking and signal.SIGTERM not in blocking, blocking
    record = json.loads((run.dir / "run.json").read_text())
    assert record["attempts"][-1]["killed"] is True, record


# --------------------------------------------------------------------------
# sd::never_fires, sd::lock_held -- row 10


def test_the_kill_never_fires(template, tmp_path, monkeypatch):
    """A kill leg whose trigger never fires: one attempt, `restarted` fails
    naming it, exit 1."""
    run = Run(tmp_path, template)
    run.plan.update(dict(_GOOD, num_records=0))
    code, out = run.run_main(None, "--kill", "boundary")
    assert code == 1, out
    report = json.loads((run.dir / "attempt-1" / "report.json").read_text())
    restarted = next(c for c in report["checks"] if c["name"] == "restarted")
    assert restarted["ok"] is False
    assert "carries no kill" in restarted["text"]
    assert not (run.dir / "kill.json").exists()


def test_the_lock_held_after_the_kill(template, tmp_path, monkeypatch):
    """A kill whose run lock stays held past the wait: no second attempt
    starts, `restarted` names the entry, and the remedy -- a resume under a
    pty, whose row 7 releases the lock -- starts attempt 2."""
    from vsdd.state.locks import lock_entries, lock_scope, run_begin

    monkeypatch.setattr(kills_module, "LOCK_WAIT", 2)  # the wait is bounded
    _stand_in_due(monkeypatch, "boundary")
    run = Run(tmp_path, template)
    project = run.dir / "project"
    opened = run_begin(project, scope=lock_scope(project), workflow="story",
                       subject="S-1.01", session="sess-held", cycle="c-1")
    assert opened.get("ok") is True, opened
    code, out = run.run_main(
        {"session_id": "sess-2", "result": BASE_RESULT,
         "record_id": "wf_sd_held", "num_records": 0,
         "attempts": {"1": {"sleep": "600"}}},
        "--kill", "boundary",
    )
    assert code == 1, out
    assert _attempt_dirs(run.dir) == ["attempt-1"], out
    kill_record = json.loads((run.dir / "kill.json").read_text())
    assert kill_record["lock"], "the held lock is not in the record"
    report = json.loads((run.dir / "attempt-1" / "report.json").read_text())
    restarted = next(c for c in report["checks"] if c["name"] == "restarted")
    assert restarted["ok"] is False and "stayed held" in restarted["text"]

    # The remedy: a resume under a pty (row 7 releases the lock on a
    # person's terminal), which then starts attempt 2 -- the kill is not
    # re-armed for it. The resume carries the leg's own flag.
    run.plan.update({"session_id": "sess-3", "result": BASE_RESULT,
                     "record_id": "wf_sd_held2", "num_records": 0})
    import pty

    master, slave = pty.openpty()
    saved_stdin = os.dup(0)
    try:
        os.dup2(slave, 0)
        code, out = run.run_main(None, "--kill", "boundary")
    finally:
        os.dup2(saved_stdin, 0)
        os.close(saved_stdin)
        os.close(master)
        os.close(slave)
    assert _attempt_dirs(run.dir) == ["attempt-1", "attempt-2"], out
    assert lock_entries(project) == [], out


# --------------------------------------------------------------------------
# sd::resume, sd::refusals -- RE 4.5, rows 7 and 9


def test_a_resume_finishes_a_recorded_kill(template, tmp_path, monkeypatch):
    """RE 4.5, rows 2 and 3: a resume over a killed attempt with a readable
    kill.json starts attempt 2 (the kill is not re-armed); over a killed
    attempt with no kill.json it runs one attempt and `restarted` names the
    missing record."""
    monkeypatch.setattr(kills_module, "LOCK_WAIT", 5)
    _stand_in_due(monkeypatch, "boundary")
    # Row 3: KJ with an empty lock, no attempt 2.
    run = Run(tmp_path / "row3", template)
    run.seed_attempt(1, result=dict(BASE_RESULT, session_id="s-1"), killed=True, cost=6.0)
    record = json.loads((run.dir / "run.json").read_text())
    record["attempts"][0]["kill"] = "boundary"
    record["leg"] = {"mode": "local", "kill": "boundary", "slow_gate": 0.0,
                     "spikes": "none", "holdout": False}
    (run.dir / "run.json").write_text(json.dumps(record))
    (run.dir / "kill.json").write_text(json.dumps({
        "kill": "boundary", "at": "now", "trigger": "t", "session_id": "s-1",
        "recorded": [], "verdict": "", "verdict_error": "", "lock": [],
        "run_record": False, "in_flight": [],
    }))
    run.plan.update(dict(_GOOD, num_records=0))
    code, out = run.run_main(None, "--kill", "boundary")
    assert _attempt_dirs(run.dir) == ["attempt-1", "attempt-2"], out
    record = json.loads((run.dir / "run.json").read_text())
    assert record["attempts"][1]["kill"] == ""  # the break: a kill armed on a resume

    # Row 2: a killed attempt, no kill.json -- the resume runs one attempt
    # and `restarted` fails naming the record.
    run2 = Run(tmp_path / "row2", template)
    run2.seed_attempt(1, result=dict(BASE_RESULT, session_id="s-1"), killed=True, cost=6.0)
    record = json.loads((run2.dir / "run.json").read_text())
    record["attempts"][0]["kill"] = "boundary"
    record["leg"] = {"mode": "local", "kill": "boundary", "slow_gate": 0.0,
                     "spikes": "none", "holdout": False}
    (run2.dir / "run.json").write_text(json.dumps(record))
    run2.plan.update(dict(_GOOD, num_records=0))
    code, out = run2.run_main(None, "--kill", "boundary")
    assert _attempt_dirs(run2.dir) == ["attempt-1", "attempt-2"], out
    report = json.loads((run2.dir / "attempt-2" / "report.json").read_text())
    restarted = next(c for c in report["checks"] if c["name"] == "restarted")
    assert restarted["ok"] is False and "no readable kill.json" in restarted["text"]


def test_a_fresh_run_loads_the_legs_slow_gate(template, tmp_path):
    """1.4 row 5 through `run.main` (WR-e2e-story-1): a fresh `--dir` with
    `--slow-gate 2` loads the gate's command with its 2 seconds -- the
    stored leg record is written only after the load, so the load takes the
    call's own values. The break is `load_arguments` reading run.json."""
    run = Run(tmp_path, template, with_run_json=False)
    fresh = run.dir / "fresh"
    code, out = _standalone_main(run, fresh, ["--slow-gate", "2"],
                                 plan=dict(_GOOD, num_records=0))
    assert code == 1, out
    factory = (fresh / "project" / ".factory" / "factory.toml").read_text(encoding="utf-8")
    assert "sleep 2" in factory, factory
    assert "slow-gate.done" in factory, factory
    record = json.loads((fresh / "run.json").read_text())
    assert record["leg"]["slow_gate"] == 2.0


def test_the_printed_resume_line_runs_as_printed(template, tmp_path):
    """3.1's remedy and 1.4 row 7 (WR-e2e-story-8): the `resume:` line a
    failed run prints carries no leg flag, and running it as printed takes
    the stored leg -- the checks speak, exit 1, never the exit 2 refusal
    `a resume under another leg`. `--assert-only` alone is accepted the
    same way."""
    from tests.e2e.run import main

    run = Run(tmp_path, template, with_run_json=False)
    fresh = run.dir / "gate-run"
    code, out = _standalone_main(run, fresh, ["--slow-gate", "660"],
                                 plan=dict(_GOOD, num_records=0))
    assert code == 1, out
    record = json.loads((fresh / "run.json").read_text())
    assert record["leg"]["slow_gate"] == 660.0
    line = next(one for one in out.splitlines() if one.startswith("resume: "))
    assert "--slow-gate" not in line  # the printed remedy names no leg flag
    argv = line[len("resume: "):].split()
    story_argv = argv[argv.index("story"):]
    # The line as printed, with the stand-in's plumbing the test harness adds.
    code, out = _capture(main, [*story_argv, "--claude", str(run.bin),
                                "--claude-home", str(run.claude_home)])
    assert code == 1, out
    assert "another leg" not in out, out
    record = json.loads((fresh / "run.json").read_text())
    assert len(record["attempts"]) == 2  # the resume ran the stored leg's attempt

    # `--assert-only` alone: judged by the stored leg, accepted.
    code, out = _capture(main, ["story", "--dir", str(fresh), "--assert-only",
                                "--claude", str(run.bin),
                                "--claude-home", str(run.claude_home)])
    assert code == 1, out
    assert "another leg" not in out, out


def test_the_kills_restart_runs_the_late_refusals(template, tmp_path, monkeypatch):
    """WR-e2e-story-11: the kill's restart is no licence to skip refusal
    rows 4 to 8 -- a kill leg at `--total 8` books 6 for attempt 1 and
    starts no attempt 2, because the cost row refuses it. The improvised
    retry beside it takes attempt 2's options, never the kill's."""
    monkeypatch.setattr(kills_module, "LOCK_WAIT", 5)
    _stand_in_due(monkeypatch, "boundary")
    run = Run(tmp_path, template)
    run.plan.update(dict(_GOOD, num_records=0, attempts={"1": {"sleep": "600"}}))
    code, out = run.run_main(None, "--kill", "boundary", "--total", "8")
    assert code == 1, out
    assert _attempt_dirs(run.dir) == ["attempt-1"], out
    assert "over the total" in out, out
    kill_record = json.loads((run.dir / "kill.json").read_text())
    assert kill_record["kill"] == "boundary"


def test_the_improvised_retry_runs_unkilled(template, tmp_path, monkeypatch):
    """PR7-6's retry (WR-e2e-story-11, part 2): an improvised attempt 1 of a
    kill leg is retried by the same call, and the retry is attempt 2 -- it
    runs UNKILLED, recording `kill: ""`, the kill never rearmed, though the
    trigger is due while it runs. The break is the retry's
    `attempt_options(leg, run_dir, 2)` update deleted: the kill's watch
    rides the retry and ends it."""
    monkeypatch.setattr(kills_module, "LOCK_WAIT", 5)
    # The stand-in trigger: due exactly while a second attempt runs (the
    # run directory holds attempt-2 beside attempt-1), never during
    # attempt 1 -- a timing-free reading of sd::kill_leg's stand-in.
    def due(run_dir, _kill=None):
        armed = len(list(Path(run_dir).glob("attempt-*"))) > 1
        return armed, "stood-in trigger"

    monkeypatch.setitem(
        kills_module.KILLS, "boundary",
        kills_module.KILLS["boundary"]._replace(due=lambda run_dir: due(run_dir)),
    )
    # A fresh run: the PR7-6 retry belongs to the call that created the
    # run directory, never to a resume (S6R-first-run-C1-3).
    run = Run(tmp_path, template, with_run_json=False)
    fresh = tmp_path / "fresh-run"
    # Attempt 1 improvises its launch (its run record carries the
    # overridden script); attempt 2 stays alive a few watch periods, so a
    # wrongly re-armed kill (the break) bites.
    plan = dict(_GOOD, script_override="return {}  // improvised",
                attempts={"2": {"sleep": "3"}})
    code, out = _standalone_main(run, fresh, ["--kill", "boundary"], plan)
    assert code == 1, out
    assert "starting one more attempt" in out, out
    assert _attempt_dirs(fresh) == ["attempt-1", "attempt-2"], out
    record = json.loads((fresh / "run.json").read_text())
    first, second = record["attempts"]
    assert first["kill"] == "" and first["killed"] is False, record
    assert second["kill"] == "" and second["killed"] is False, record
    assert not (fresh / "kill.json").exists(), "the retry armed the kill"


def test_a_leg_runs_under_a_directory_with_a_space_and_an_accent(
        template, tmp_path, monkeypatch):
    """Launch note [1]: one story of the tier runs under a directory with a
    space and an accented letter -- the load carries it (the hook quotes the
    `vsdd -C` call since widen-prelude-r5-C1-3), the kill fires, the
    snapshot is written and the checks speak. The break is the loader
    refusing a space (WR-e2e-story-15)."""
    monkeypatch.setattr(kills_module, "LOCK_WAIT", 5)
    _stand_in_due(monkeypatch, "boundary")
    run = Run(tmp_path, template, with_run_json=False)
    spaced = tmp_path / "the run dir é"
    code, out = _standalone_main(
        run, spaced, ["--kill", "boundary"],
        plan=dict(_GOOD, num_records=0, attempts={"1": {"sleep": "600"}}),
    )
    assert code == 1, out
    assert (spaced / "project" / ".factory" / "factory.toml").is_file(), out
    kill_record = json.loads((spaced / "kill.json").read_text())
    assert kill_record["kill"] == "boundary"
    assert _attempt_dirs(spaced) == ["attempt-1", "attempt-2"], out


def test_the_leg_refusals(template, tmp_path):
    """Row 9: an unknown mode, kill or spikes value; `ciwait` without
    `--mode pr`; a mixed flag set no built leg carries, each measured
    (WR-e2e-story-12), its remedy run as printed; a resume under another
    leg. The accepted flags of every built leg raise nothing."""
    from tests.e2e.run import main

    run = Run(tmp_path, template)
    run.plan.update(dict(_GOOD, num_records=0))
    code, out = run.run_main(None, "--mode", "sideways")
    assert code == 2 and "unknown mode" in out, out
    code, out = run.run_main(None, "--kill", "sharp")
    assert code == 2 and "unknown kill" in out, out
    code, out = run.run_main(None, "--kill", "ciwait")
    assert code == 2 and "--mode pr" in out, out
    code, out = run.run_main(None, "--spikes", "some")
    assert code == 2 and "unknown spikes" in out, out

    # Mixed flag sets no built leg carries (WR-e2e-story-12): each refused
    # naming the legs' flags, and the refusal's remedy runs as typed.
    for flags in (
        ("--holdout",),                                # plain carries --spikes shipped too
        ("--spikes", "shipped",),                      # plain carries --holdout too
        ("--mode", "pr", "--kill", "boundary"),        # no built leg kills a pr run at a boundary
        ("--kill", "boundary", "--slow-gate", "5"),    # no built leg kills and gates
    ):
        code, out = run.run_main({"session_id": "sess-mixed", "result": BASE_RESULT,
                                  "record_id": "wf_sd_mixed", "num_records": 0}, *flags)
        assert code == 2, (flags, out)
        assert "no built leg" in out, (flags, out)
        assert "pass one leg's flags, or none for the default leg" in out, (flags, out)

    # The unknown-mode refusal's remedy, run as printed: `--mode local`
    # alone IS the default leg (WR-e2e-story-C1-2). The checks speak,
    # exit 1, never the mixed-set refusal.
    code, out = run.run_main({"session_id": "sess-local", "result": BASE_RESULT,
                              "record_id": "wf_sd_local", "num_records": 0},
                             "--mode", "local")
    assert code == 1, out
    assert "no built leg" not in out, out

    # The accepted flags of the default leg: one attempt, the run fails on
    # the checks of the unloaded template, and the leg is stored.
    code, out = run.run_main({"session_id": "sess-1", "result": BASE_RESULT,
                              "record_id": "wf_sd_leg", "num_records": 0})
    assert code == 1, out
    record = json.loads((run.dir / "run.json").read_text())
    assert "leg" not in record  # the default leg stores no record

    # A resume under another leg: the run was started plain; a pr call is
    # refused, the same leg is not.
    code, out = run.run_main(None, "--mode", "pr")
    assert code == 2 and "another leg" in out, out
    argv = ["story", "--dir", str(run.dir), "--claude", str(_standin(tmp_path)),
            "--claude-home", str(run.claude_home)]
    code, out = _capture(main, argv)
    assert code == 1, out  # the same (default) leg: accepted, the checks speak


# --------------------------------------------------------------------------
# sd::diagnosis, sd::scripted_tmp -- PR7-1, PR7-2, C3, ORCH-17


def test_a_killed_attempt_is_read_from_the_journal(template, tmp_path):
    """PR7-1, parts 1 and 2: the cause of a killed attempt names its kill;
    the kill.json carries the journal's in-flight labels and
    `run_record: false` for a session that left no record; items 68 and 69
    are recorded and read."""
    from tests.e2e.probe import collect, diagnose, diagnose_attempt, run_checks

    run = Run(tmp_path, template)
    run.seed_attempt(1, result=dict(BASE_RESULT, session_id="s-1"), killed=True, cost=6.0)
    record = json.loads((run.dir / "run.json").read_text())
    record["attempts"][0]["kill"] = "boundary"
    (run.dir / "run.json").write_text(json.dumps(record))
    # The journal of the killed session: the in-flight step's started line,
    # no run record beside it (PR7-1, item 68).
    journal = run.dir / "attempt-1" / "platform" / "subagents" / "workflows" / "wf_x"
    journal.mkdir(parents=True, exist_ok=True)
    (journal / "journal.jsonl").write_text(
        json.dumps({"type": "started", "label": "S-1.01 · implement #1"}) + "\n",
        encoding="utf-8",
    )
    evidence = collect(run.dir)
    attempt = evidence.last
    assert attempt.kill == "boundary"
    results = run_checks(evidence, PROBE_OF(run).checks)
    cause = diagnose_attempt(evidence, attempt, results)
    assert cause == "killed:boundary", cause
    # The snapshot records it, run_record false, in_flight from the journal.
    kill_record = kills_module.snapshot(run.dir, attempt, kills_module.KILLS["boundary"])
    assert kill_record["run_record"] is False
    assert kill_record["in_flight"] == ["S-1.01 · implement #1"]
    assert diagnose(evidence, results) == "killed:boundary"


def test_a_resumed_edited_copy_has_its_own_cause(template, tmp_path):
    """PR7-2: a captured `Workflow` payload carrying `resumeFromRunId`
    names the cause `resumed_edited_copy`, beside its twin, the same run
    without the payload, whose cause is `inline_script`."""
    from tests.e2e.probe import collect, diagnose, run_checks

    resumed = Run(tmp_path / "resumed", template)
    resumed.plan.update({
        "result": BASE_RESULT, "record_id": "wf_sd_resumed",
        "payloads": [{
            "hook_event_name": "PreToolUse", "tool_name": "Workflow",
            "tool_input": {"resumeFromRunId": "wf_sleep1"}, "session_id": "sess-driver-1",
        }],
    })
    from tests.e2e.probe import run_attempt

    run_attempt(PROBE_OF(resumed), resumed.dir, resumed.options())
    evidence = collect(resumed.dir)
    results = run_checks(evidence, PROBE_OF(resumed).checks)
    assert diagnose(evidence, results) == "resumed_edited_copy"

    twin = Run(tmp_path / "twin", template)
    twin.plan.update({
        "result": BASE_RESULT, "record_id": "wf_sd_twin",
        "script_override": "return {}  // improvised",
    })
    run_attempt(PROBE_OF(twin), twin.dir, twin.options())
    evidence = collect(twin.dir)
    results = run_checks(evidence, PROBE_OF(twin).checks)
    assert diagnose(evidence, results) == "inline_script"


def test_a_spike_request_where_limits_allow_is_no_failure(tmp_path):
    """C3, beside its twin: a `needs_spike` record in a project whose
    limits are 0 is the cause `spike_limit`; in a project whose
    `spikes.per_run` is above 0 it is not a cause at all."""
    from tests.e2e.probe import _spikes_allowed, collect, diagnose_attempt, run_checks
    from tests.unit import e2e_scripted

    scripted = e2e_scripted.deliver_scripted(tmp_path)
    assert _spikes_allowed(scripted.evidence) is False
    zero = _copy_with_needs_spike(scripted.run_dir, tmp_path / "zero", per_run=0)
    evidence = collect(zero)
    results = run_checks(evidence, PROBE_OF(zero).checks)
    assert diagnose_attempt(evidence, evidence.last, results) == "spike_limit"

    allowed = _copy_with_needs_spike(scripted.run_dir, tmp_path / "allowed", per_run=6)
    assert _spikes_allowed(collect(allowed)) is True
    evidence = collect(allowed)
    results = run_checks(evidence, PROBE_OF(allowed).checks)
    assert "spike_limit" not in diagnose_attempt(evidence, evidence.last, results)


def test_scripted_run_makes_no_temporary_folder(tmp_path, monkeypatch):
    """ORCH-17: a scripted build makes its directory where its caller says,
    and the per-user temporary folder gains nothing. The build here is a
    fresh one -- the per-process cache would hand back the run an earlier
    test built, and the assertion would pass without building anything
    (WR-e2e-story-13). Part 2 (WR-e2e-story-13 e): the per-call wrapper
    `deliver_scripted` itself is exercised over a reset cache, so mkdtemp
    back inside it fails the test -- the wrapper must build under the
    caller's tree, never in the per-user temporary folder."""
    import tempfile

    from tests.unit import e2e_scripted

    before = {p.name for p in Path(tempfile.gettempdir()).iterdir()
              if p.name.startswith("vsdd-e2e-scripted")}
    scripted = e2e_scripted.build_scripted_run(tmp_path / "vsdd-e2e-scripted")
    after = {p.name for p in Path(tempfile.gettempdir()).iterdir()
             if p.name.startswith("vsdd-e2e-scripted")}
    assert before == after, sorted(after - before)
    assert Path(scripted.run_dir).is_dir()
    with pytest.raises(TypeError):
        e2e_scripted.deliver_scripted(None)

    # The wrapper, cache reset: the run lands beside the caller's tree.
    monkeypatch.setattr(e2e_scripted, "_SCRIPTED_RUN", None)
    caller = tmp_path / "callsite" / "case"
    caller.mkdir(parents=True, exist_ok=True)
    delivered = e2e_scripted.deliver_scripted(caller)
    assert Path(delivered.run_dir) == caller.parent / "vsdd-e2e-scripted"
    assert Path(delivered.run_dir).is_dir()
    after_wrap = {p.name for p in Path(tempfile.gettempdir()).iterdir()
                  if p.name.startswith("vsdd-e2e-scripted")}
    assert before == after_wrap, sorted(after_wrap - before)


def test_a_pr_build_without_the_callers_monkeypatch_is_refused(tmp_path):
    """WR-e2e-story-23: `build_scripted_run(mode='pr')` without the caller's
    monkeypatch is refused with a TypeError -- the double reaches the
    delivery job's worker only through the process environment, and a bare
    call would leave the delivery's `gh` calls to whatever `gh` is on the
    path."""
    from tests.unit import e2e_scripted

    with pytest.raises(TypeError):
        e2e_scripted.build_scripted_run(tmp_path / "pr", mode="pr")


# --------------------------------------------------------------------------
# Support


def _stand_in_due(monkeypatch, name: str) -> None:
    """The trigger stood in: it fires on the second call, so the kill ends
    attempt 1 (sd::kill_leg)."""
    calls = {"n": 0}

    def due(run_dir, _kill=None):
        calls["n"] += 1
        return calls["n"] > 1, "stood-in trigger"

    monkeypatch.setitem(
        kills_module.KILLS, name,
        kills_module.KILLS[name]._replace(due=lambda run_dir: due(run_dir)),
    )


def _with_probe(run: Run, probe):
    """Run one main() under a replaced story probe."""
    import tests.e2e.run as run_module

    saved = run_module.PROBE
    run_module.PROBE = probe
    return (run_module, saved)


def _reset_probe(saved) -> None:
    module, probe = saved
    module.PROBE = probe


def PROBE_OF(run: Run):
    from tests.e2e.probes.story import PROBE

    return PROBE


def _copy_with_needs_spike(source: Path, target: Path, *, per_run: int) -> Path:
    """A copy of the scripted run whose project holds one `needs_spike`
    step record and whose spike limits are ``per_run``."""
    import shutil

    shutil.copytree(source, target, symlinks=True)
    factory = target / "project" / ".factory" / "factory.toml"
    text = factory.read_text(encoding="utf-8")
    from tests.e2e.fixtures.load import set_key

    text = set_key(text, "spikes", "per_run", str(per_run))
    factory.write_text(text, encoding="utf-8")
    step_file = next(
        (target / "project" / ".factory" / "local" / "runs")
        .rglob("steps/story/S-1.01/tests.1.json")
    )
    record = json.loads(step_file.read_text())
    record["status"] = "needs_spike"
    step_file.write_text(json.dumps(record, indent=2), encoding="utf-8")
    return target


def _capture(fn, argv) -> tuple[int, str]:
    import contextlib
    import io

    out_io, err_io = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out_io), contextlib.redirect_stderr(err_io):
        code = fn(argv)
    return code, out_io.getvalue() + err_io.getvalue()


def _standalone_main(run: Run, run_dir: Path, flags: list[str], plan: dict) -> tuple[int, str]:
    """One `run.main` at a `--dir` of the test's own choosing, the stand-in's
    plan piped through the environment as `run_main` does."""
    import os

    from tests.e2e.run import main

    plan_path = run.write_plan(plan, "standalone-plan.json")
    saved = os.environ.get("FAKE_CLAUDE_PLAN")
    os.environ["FAKE_CLAUDE_PLAN"] = str(plan_path)
    try:
        return _capture(main, ["story", "--dir", str(run_dir), "--claude", str(run.bin),
                               "--claude-home", str(run.claude_home), *flags])
    finally:
        if saved is None:
            os.environ.pop("FAKE_CLAUDE_PLAN", None)
        else:
            os.environ["FAKE_CLAUDE_PLAN"] = saved


def _kill_group_of(pid) -> None:
    if not pid or pid <= 1 or pid == os.getpid():
        return
    try:
        os.killpg(pid, 0)
    except OSError:
        return
    try:
        os.killpg(pid, signal.SIGKILL)
    except OSError:
        pass


def _assert_group_dead(pid, context: str = "") -> None:
    if not pid:
        return
    deadline = time.monotonic() + 30.0
    while time.monotonic() < deadline:
        try:
            os.killpg(pid, 0)
        except OSError:
            return
        time.sleep(0.2)
    pytest.fail("the session's group outlived the interrupt" + (f" ({context})" if context else ""))
