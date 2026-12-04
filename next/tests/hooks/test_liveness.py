"""Lock liveness: the refresh and the session-end release (plan
hook-runner-b 3.2, 7; test_liveness.py). A project from ``_repo.make_project``
holds a lock from ``run_begin``; the runner calls records' ``lock_seen`` and
``lock_release`` through the two core duties."""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env, read_events
from tests.unit._repo import make_project as repo_make_project
from vsdd.state import locks as run_locks
from vsdd.state import runs as runs_store
from vsdd.state import store as run_store

BLOCKING = "tests.hooks.fixture_rules.blocking"

SESSION = "sess_liveness"
AGENT = "wf-1"

OTHER_SESSION = "sess_other_run"
OTHER_AGENT = "wf-2"


@pytest.fixture()
def locked_run(tmp_path):
    """A real project holding one run lock, taken through records."""
    project = repo_make_project(tmp_path)
    begun = _begin(project, SESSION)
    assert begun["ok"], begun
    return project, begun["run"]["id"]


def _begin(project, session, *, scope=None, stories=("S-3.01",)):
    return run_locks.run_begin(
        project,
        scope=scope or run_locks.lock_scope(project),
        workflow="wave",
        subject="W-1",
        session=session,
        cycle="c1",
        stories=stories,
    )


def _bash(project, command, *, session=SESSION, agent=AGENT, cwd=None):
    payload = helpers.payload("PreToolUse/bash-vsdd.json")
    payload["cwd"] = str(cwd or project)
    payload["tool_input"] = {"command": command}
    payload["session_id"] = session
    if agent:
        payload["agent_id"] = agent
        payload["agent_type"] = "workflow-subagent"
    else:
        payload.pop("agent_id", None)
        payload.pop("agent_type", None)
    return payload


def _step(project, run_id, *, session=SESSION, agent=AGENT):
    """A StructuredOutput step result with the identity a real step sends
    (S4R-rules-12): the fields of the step-result schema's step object, and
    the result's required keys. ``_fire`` runs no rule by default
    (``entries=()``); the identity is kept whole so that a case which passes
    the step-results row gets a payload the rule stores."""
    payload = helpers.payload("PreToolUse/output-structured.json")
    payload["cwd"] = str(project)
    payload["tool_input"] = {
        "step": {
            "run": run_id,
            "workflow": "wave",
            "subject": "W-1",
            "name": "implement",
            "attempt": 1,
            "method": "tdd",
        },
        "status": "done",
        "summary": "the step went",
        "head": "",
        "data": {},
    }
    payload["session_id"] = session
    payload["agent_id"] = agent
    return payload


def _end(project, session=SESSION, reason="exit"):
    return {
        "hook_event_name": "SessionEnd",
        "session_id": session,
        "reason": reason,
        "cwd": str(project),
    }


def _age_seen(project, seconds=120):
    """Put the holder's ``seen`` far enough back that one refresh writes."""
    path = Path(project) / ".factory" / "local" / "lock.json"
    record = run_store.read_record(path, "lock")
    stamp = datetime.fromtimestamp(
        run_store.parse_time(run_store.now()) - seconds, tz=timezone.utc
    )
    record["locks"][0]["seen"] = stamp.strftime("%Y-%m-%dT%H:%M:%SZ")
    run_store.write_record(path, record, cap=None, schema="lock")


def _seen(project):
    entries = run_locks.lock_entries(project)
    return run_store.parse_time(entries[0]["seen"])


def _fire(project, payload, *, entries=()):
    """One hook call in process. About no rule, unless the case says
    otherwise: the default runs no rule (`entries=()`), so a newly registered
    gate row cannot turn these duty tests red (wave 1, seam 1, N1) — the
    liveness duties are wired with no rule and run either way."""
    return helpers.run_hook(payload, "gate" if payload["hook_event_name"] == "PreToolUse" else "notify",
                            entries=entries, env=base_env(project))


def _launched_events(project):
    """The events the launcher wrote: it logs beside the project's state."""
    directory = Path(project) / ".factory" / "local" / "events"
    lines: list[dict] = []
    for day in sorted(directory.glob("*.jsonl")):
        for line in day.read_text(encoding="utf-8").splitlines():
            if line.strip():
                lines.append(json.loads(line))
    return lines


def test_lock_refresh(locked_run):
    project, run_id = locked_run

    # An agent's vsdd call carrying --run moves seen. The command names a
    # read-group subcommand (`vsdd status --run <id>`), so a registered gate
    # row judges it granted for the callers the tests send (wave 1, N1):
    _age_seen(project)
    before = _seen(project)
    code, out, err = _fire(project, _bash(project, f"vsdd status --run {run_id}"))
    assert code == 0, err
    assert _seen(project) > before

    # A step result whose step.run is the run moves seen:
    _age_seen(project)
    before = _seen(project)
    code, out, err = _fire(project, _step(project, run_id))
    assert code == 0, err
    assert _seen(project) > before

    # An agent's call in the story's worktree moves seen (the story is in the
    # run's stories), through ctx.story:
    worktree = project / ".worktrees" / "S-3.01"
    worktree.mkdir(parents=True)
    git_dir = project / ".git" / "worktrees" / "S-3.01"
    git_dir.mkdir(parents=True)
    (worktree / ".git").write_text(f"gitdir: {git_dir}\n", encoding="utf-8")
    (git_dir / "HEAD").write_text("ref: story/S-3.01\n", encoding="utf-8")
    _age_seen(project)
    before = _seen(project)
    code, out, err = _fire(
        project, _bash(project, "cat f.txt", cwd=worktree)
    )
    assert code == 0, err
    assert _seen(project) > before

    # The main session's call (no agent_id) never refreshes:
    _age_seen(project)
    before = _seen(project)
    code, out, err = _fire(project, _bash(project, f"vsdd status --run {run_id}", agent=None))
    assert code == 0, err
    assert _seen(project) == before

    # A stranger's call does not:
    _age_seen(project)
    before = _seen(project)
    code, out, err = _fire(
        project, _bash(project, "echo hi", session="sess_other", agent="wf-stranger")
    )
    assert code == 0, err
    assert _seen(project) == before

    # A call a rule blocked still refreshes — liveness is not a rule's to lose:
    _age_seen(project)
    before = _seen(project)
    code, out, err = _fire(
        project,
        _bash(project, f"vsdd status --run {run_id}"),
        entries=(helpers_rule_blocking(),),
    )
    assert code == 10
    assert _seen(project) > before


def helpers_rule_blocking():
    return run_rule("probe", BLOCKING)


def test_lock_refresh_belongs_by_run_and_story(locked_run):
    """Belonging is decided by records from the facts the runner passes, not
    by the holder's session id (P3SEAM-24): another session's call refreshes
    when it names the run — ``--run``, ``--run=<id>``, a call by path, a
    ``step.run`` — or works in the run's story worktree, including one
    reached by a ``cd`` segment; a call naming another run id does not."""
    project, run_id = locked_run

    def fire_age(command):
        _age_seen(project)
        before = _seen(project)
        code, out, err = _fire(project, _bash(project, command, session=OTHER_SESSION, agent=OTHER_AGENT))
        assert code == 0, err
        return before

    # Another session's vsdd call carrying --run moves seen:
    before = fire_age(f"vsdd status --run {run_id}")
    assert _seen(project) > before

    # The --run=<id> spelling too:
    before = fire_age(f"vsdd status --run={run_id}")
    assert _seen(project) > before

    # A vsdd call made by path: the program's basename decides, as the
    # caller-mark duty reads it (S3R-hook-runner-b-9):
    before = fire_age(f"./vsdd status --run {run_id}")
    assert _seen(project) > before

    # Another session's step result whose step.run is the run moves seen:
    _age_seen(project)
    before = _seen(project)
    code, out, err = _fire(project, _step(project, run_id, session=OTHER_SESSION, agent=OTHER_AGENT))
    assert code == 0, err
    assert _seen(project) > before

    # A story worktree reached by a cd segment — the segment's effective
    # directory decides, not the payload cwd (S3R-hook-runner-b-10):
    worktree = project / ".worktrees" / "S-3.01"
    worktree.mkdir(parents=True)
    git_dir = project / ".git" / "worktrees" / "S-3.01"
    git_dir.mkdir(parents=True)
    (worktree / ".git").write_text(f"gitdir: {git_dir}\n", encoding="utf-8")
    (git_dir / "HEAD").write_text("ref: story/S-3.01\n", encoding="utf-8")
    before = fire_age("cd .worktrees/S-3.01 && cat f.txt")
    assert _seen(project) > before

    # A call naming another run id does not:
    before = fire_age("vsdd status --run r-stranger")
    assert _seen(project) == before


def run_rule(identifier: str, module: str) -> object:
    from vsdd.hooks.model import RuleEntry

    return RuleEntry(
        id=identifier,
        on=(("PreToolUse", ("Bash",)),),
        kind="gate",
        fail="closed",
        module=module,
    )


def test_run_argument_keeps_the_last_repeated_run():
    """A repeated ``--run`` is read the tool's parser reads it: the last
    occurrence decides, whatever spelling each carries (finding
    fix-no-abbrev-C1-3 — the reader kept the first, the parser of
    ``gate red`` keeps the last, and the refresh duty passed the wrong run to
    ``locks.lock_seen``)."""
    from vsdd.hooks.liveness import _run_argument

    # Both orders of the two spellings, the last one winning:
    assert _run_argument(("gate", "red", "--run", "r-a", "--run", "r-b")) == "r-b"
    assert _run_argument(("gate", "red", "--run=r-a", "--run=r-b")) == "r-b"
    assert _run_argument(("gate", "red", "--run", "r-a", "--run=r-b")) == "r-b"
    assert _run_argument(("gate", "red", "--run=r-a", "--run", "r-b")) == "r-b"
    # One occurrence, and none, unchanged:
    assert _run_argument(("gate", "red", "--run", "r-a")) == "r-a"
    assert _run_argument(("gate", "red", "--run=r-a")) == "r-a"
    assert _run_argument(("gate", "red")) == ""
    assert _run_argument(("gate", "red", "--run")) == ""


#: The leading ``-C`` forms of fix-no-abbrev-C1-3, as the dispatcher reads
#: them: none, a plain directory, and a value that looks like a flag —
#: ``dispatch.main`` takes the pair by hand and never gives it to a
#: command's parser, so the reader must skip it too.
MINUS_C_FORMS = (
    ("none", ()),
    ("plain", ("-C", "/tmp/proj")),
    ("flagval", ("-C", "--run=r-other-1")),
)

#: The ``--run`` spellings the differential draws: plain, ``=``, repeated
#: and mixed, the last occurrence deciding — and none at all, so the
#: ``-C`` pair whose value looks like a flag is judged on an accepted call
#: that carries no ``--run`` of its own (fix-no-abbrev-C1-3).
RUN_FORMS = (
    ("plain", ("--run", "r-a")),
    ("eq", ("--run=r-a",)),
    ("repeat", ("--run", "r-a", "--run", "r-b")),
    ("mixed", ("--run=r-a", "--run", "r-b")),
    ("none", ()),
)


def _parsers_as_dispatch_builds_them():
    """The real parsers of the two commands the drawn calls name, each built
    the way ``dispatch.main`` builds one: ``_Parser`` (``allow_abbrev`` off),
    then ``--json`` and ``--wait``, then the command's own ``configure``."""
    from vsdd.cli.dispatch import COMMAND_PACKAGES, _Parser, _resolve, _wait_type

    for words in (("gate", "red"), ("status",)):
        command = _resolve(COMMAND_PACKAGES, words)
        parser = _Parser(prog="vsdd " + " ".join(words))
        parser.add_argument("--json", action="store_true", help="print one JSON object")
        parser.add_argument(
            "--wait",
            metavar="SECONDS",
            type=_wait_type,
            default=None,
            help="re-attach to a long command",
        )
        if command.configure is not None:
            command.configure(parser)
        yield words, parser


def test_run_argument_equals_the_parsers_on_accepted_spellings():
    """The reader of ``--run`` equals the commands' real parsers on every
    call the parser accepts (finding fix-no-abbrev-C1-3): ``--run`` in the
    plain, ``=``, repeated and mixed forms and no ``--run`` at all, each
    with and without a leading ``-C`` pair — a plain directory and one that
    looks like a flag, judged on a call with no ``--run`` of its own too.
    Where the parser refuses the call (a usage error), the reader's answer
    is free."""
    from vsdd.cli.dispatch import Refuse
    from vsdd.hooks.liveness import _run_argument

    accepted = refused = 0
    flag_val_accepted = 0
    rows = []
    for words, parser in _parsers_as_dispatch_builds_them():
        for cname, cpair in MINUS_C_FORMS:
            for sname, stokens in RUN_FORMS:
                tail = stokens if words == ("status",) else ("--story", "S-1", *stokens)
                args = (*cpair, *words, *tail)
                try:
                    namespace = parser.parse_args(list(tail))
                except Refuse:
                    refused += 1  # a usage error: the tool runs nothing
                    continue
                accepted += 1
                if cname == "flagval" and sname == "none":
                    # the axis the count holds: a flag-like -C value judged
                    # on an accepted call that carries no --run of its own
                    # (RUN_FORMS' none form) — with any --run of its own the
                    # call cannot measure the -C skip
                    flag_val_accepted += 1
                mine = _run_argument(args)
                theirs = getattr(namespace, "run", "") or ""
                if mine != theirs:
                    rows.append(f"{args!r}: parser {theirs!r} != reader {mine!r}")
    assert accepted > 0, "the matrix drew no call a parser accepts"
    assert refused > 0, "the matrix drew no call a parser refuses"
    assert flag_val_accepted > 0, (
        "no accepted call whose -C value looks like a flag and that "
        "carries no --run of its own"
    )
    assert not rows, (
        f"the reader disagrees with the parsers on {len(rows)} of "
        f"{accepted} accepted spellings:\n" + "\n".join(rows[:10])
    )
    print(f"run-argument differential: {accepted} accepted, {refused} refused, 0 disagreements")


def test_run_argument_skips_a_leading_minus_c_pair():
    """A leading ``-C <dir>`` pair is the dispatcher's own: ``dispatch.main``
    reads it by hand and never gives it to a command's parser, so the reader
    of ``--run`` skips it too (finding fix-no-abbrev-C1-3). The explicit row
    the confirmation measured — the parser of ``status`` has no ``--run`` —
    reads ``""``."""
    from vsdd.hooks.liveness import _run_argument

    assert _run_argument(("-C", "--run=r-other-1", "status")) == ""
    # A -C pair whose value is a plain directory leaves the rest of the
    # command's --run readable as before:
    assert _run_argument(("-C", "/tmp/proj", "status", "--run", "r-1")) == "r-1"


def test_refresh_is_cheap_without_a_lock(tmp_path):
    project = repo_make_project(tmp_path)
    payload = _bash(project, "echo hi")
    code, out, err = _fire(project, payload)
    assert code == 0
    assert out == "" and err == ""
    assert not (project / ".factory" / "local" / "lock.json").exists()

    # The same output on a second call, still no lock file:
    code2, out2, err2 = _fire(project, payload)
    assert (code2, out2, err2) == (code, out, err)
    assert not (project / ".factory" / "local" / "lock.json").exists()


def test_session_end_releases(tmp_path):
    project = repo_make_project(tmp_path)
    run_id = _begin(project, "sess_end")["run"]["id"]
    keep_id = _begin(project, "sess_keep", scope="other:develop")["run"]["id"]

    launch, _plugin = helpers.launch_copy(tmp_path / "copy")
    result = helpers.launch(
        "sh", launch, ["hook", "notify"], cwd=project,
        stdin_text=json.dumps(_end(project, session="sess_end", reason="exit")),
        env={"VSDD_FACTORY_ROOT": str(project)},
    )
    assert result.returncode == 0, result.stderr
    assert "Traceback" not in result.stderr

    sessions = sorted(entry["session"] for entry in run_locks.lock_entries(project))
    assert "sess_end" not in sessions
    assert "sess_keep" in sessions
    assert runs_store.run_read(project, run_id)["ended"] != ""
    assert runs_store.run_read(project, keep_id)["ended"] == ""

    released = [
        event
        for event in _launched_events(project)
        if event.get("type") == "lock.released"
    ]
    assert any(
        event.get("run") == run_id and event.get("reason") == "exit" for event in released
    )


def test_liveness_failure_is_loud(locked_run, monkeypatch):
    project, run_id = locked_run
    import vsdd.state.locks as real_locks

    def boom(*args, **kwargs):
        raise RuntimeError("probe-refresh")

    monkeypatch.setattr(real_locks, "lock_seen", boom)
    code, out, err = _fire(project, _bash(project, "echo hi"))
    assert code == 0  # never blocks
    assert out == "" and err == ""  # never changes the output
    faults = [e for e in read_events(project) if e.get("type") == "runner.liveness_error"]
    assert any("RuntimeError: probe-refresh" in str(e.get("error")) for e in faults)
    assert all(e.get("severity") == "error" for e in faults)

    # The real module still exposes both functions: a rename fails here.
    assert callable(real_locks.lock_seen)
    assert callable(real_locks.lock_release)


def test_release_failure_is_loud(locked_run, monkeypatch):
    project, run_id = locked_run
    import vsdd.state.locks as real_locks

    def boom(*args, **kwargs):
        raise RuntimeError("probe-release")

    monkeypatch.setattr(real_locks, "lock_release", boom)
    code, out, err = _fire(project, _end(project, reason="exit"))
    assert code == 0
    assert out == "" and err == ""
    faults = [e for e in read_events(project) if e.get("type") == "runner.liveness_error"]
    assert any("RuntimeError: probe-release" in str(e.get("error")) for e in faults)


def test_release_logs_a_busy_store(locked_run, monkeypatch):
    """The store signalling a busy flush is logged with the entries it did
    release, and nothing is released by other means. The exception is a
    plain ``StoreBusy`` carrying ``released``, the attribute
    ``locks.lock_release`` sets (S3R-records-C2-2)."""
    project, run_id = locked_run
    import vsdd.state.locks as real_locks
    from vsdd.state.store import StoreBusy

    def busy(*args, **kwargs):
        exc = StoreBusy(
            "busy",
            "a flush is running; the release kept 1 lock entry whose run "
            "could not be ended in time — retry when the flush finishes",
        )
        exc.released = [{"run": run_id, "session": SESSION}]
        raise exc

    monkeypatch.setattr(real_locks, "lock_release", busy)
    code, out, err = _fire(project, _end(project, reason="clear"))
    assert code == 0
    assert out == "" and err == ""
    events = read_events(project)
    assert any(
        e.get("type") == "lock.released" and e.get("run") == run_id and e.get("reason") == "clear"
        for e in events
    )
    assert any(e.get("type") == "runner.liveness_error" for e in events)


def test_flush_lock_held_never_blocks_session_end(tmp_path):
    """With the flush lock held, the session end still returns 0 and says so
    (a StoreBusy is caught; the lock then goes stale by time). The wall-clock
    bound lives in ``test_release_wait_bounded``, which runs in process: a
    launcher start-up is the machine's to give, and timing one failed under
    load (WSR-1)."""
    project = repo_make_project(tmp_path)
    begun = _begin(project, "sess_end")

    launch, _plugin = helpers.launch_copy(tmp_path / "copy")
    with run_store.locked(project, "flush.lock", wait=5.0):
        result = helpers.launch(
            "sh", launch, ["hook", "notify"], cwd=project,
            stdin_text=json.dumps(_end(project, session="sess_end", reason="exit")),
            env={"VSDD_FACTORY_ROOT": str(project)},
        )
    assert result.returncode == 0, result.stderr
    assert "Traceback" not in result.stderr
    # It says so, and the store's busy release kept the entry: the entry
    # stands and its run is not ended.
    sessions = [entry["session"] for entry in run_locks.lock_entries(project)]
    assert sessions == ["sess_end"]
    assert runs_store.run_read(project, begun["run"]["id"])["ended"] == ""
    faults = [
        event
        for event in _launched_events(project)
        if event.get("type") == "runner.liveness_error"
    ]
    assert any("StoreBusy" in str(event.get("error")) for event in faults)


def test_release_wait_bounded(tmp_path, monkeypatch):
    """The release waits no longer than ``RELEASE_WAIT`` for a held flush
    lock, in process, where no launcher start-up perturbs the clock (WSR-1).
    The lock is held by another thread — the store's lock is re-entrant in
    one process, so the test's own thread would never block it: the session
    end comes back between ``RELEASE_WAIT`` and ``RELEASE_WAIT`` + 1.5 s,
    after the store has given up on the lock. The observation is retried once
    (WB-delivery-pr-4): a window measured against the wall clock is a load
    race — one run stretched by the machine's load is not the bound breached,
    and the retry decides."""
    import threading
    from vsdd.hooks.liveness import RELEASE_WAIT

    project = repo_make_project(tmp_path)
    begun = _begin(project, "sess_end")

    def observe():
        held = threading.Event()
        release = threading.Event()

        def hold():
            with run_store.locked(project, "flush.lock", wait=5.0):
                held.set()
                release.wait(10.0)

        thread = threading.Thread(target=hold, daemon=True)
        thread.start()
        assert held.wait(5.0), "the probe thread never took the flush lock"
        started = time.monotonic()
        try:
            code, out, err = helpers.run_hook(
                _end(project, session="sess_end", reason="exit"), "notify",
                env=base_env(project),
            )
            elapsed = time.monotonic() - started
        finally:
            release.set()
            thread.join(5.0)
        return code, out, err, elapsed

    code, out, err, elapsed = observe()
    if elapsed >= RELEASE_WAIT + 1.5:
        code, out, err, elapsed = observe()
    assert code == 0, err
    assert out == "" and err == ""
    assert elapsed >= RELEASE_WAIT, elapsed
    assert elapsed < RELEASE_WAIT + 1.5, elapsed
    # The busy release kept the entry, its run not ended.
    sessions = [entry["session"] for entry in run_locks.lock_entries(project)]
    assert sessions == ["sess_end"]
    assert runs_store.run_read(project, begun["run"]["id"])["ended"] == ""


class _LocalCtx:
    """The least a duty's call needs of the runner's context."""

    def __init__(self, project, session):
        self.project = project
        self.session_id = session
        self.raw = {"reason": "exit"}
        self.mode = "test"
        self.logged: list[tuple[str, str, dict]] = []

    def log(self, event_type, severity, **fields):
        self.logged.append((event_type, severity, fields))


def test_session_end_logs_released_entries_when_a_run_end_is_busy(
    tmp_path, monkeypatch
):
    """Through both units (finding step3-records-fix-3-C1-2): a session holds
    two lock entries, the second ``run_end`` is busy, and the ``StoreBusy``
    the store raises carries its partial success as ``released``. The
    session-end release logs ``lock.released`` for the entry that really was
    released — not nothing — and the kept entry stays in the lock."""
    from vsdd.hooks import liveness
    from vsdd.state.store import StoreBusy

    project = repo_make_project(tmp_path)
    run_a = _begin(project, SESSION, scope="repo-a:develop")["run"]["id"]
    run_b = _begin(project, SESSION, scope="repo-b:develop")["run"]["id"]

    real_run_end = runs_store.run_end
    calls = {"n": 0}

    def run_end_once_then_busy(project_, run_id, *args, **kwargs):
        # The first call succeeds; the second meets a flush holding the lock
        # and ends nothing.
        calls["n"] += 1
        if calls["n"] > 1:
            raise StoreBusy("busy", "flush.lock is held by another process")
        return real_run_end(project_, run_id, *args, **kwargs)

    monkeypatch.setattr(runs_store, "run_end", run_end_once_then_busy)

    ctx = _LocalCtx(project, SESSION)
    released = liveness.release(ctx)

    assert [entry["run"] for entry in released] == [run_a], released
    released_events = [fields for event, _sev, fields in ctx.logged if event == "lock.released"]
    assert [fields.get("run") for fields in released_events] == [run_a], ctx.logged
    assert any(event == "runner.liveness_error" for event, _sev, _f in ctx.logged), ctx.logged

    # The kept entry survives, its run still live; the released run is ended.
    entries = run_locks.lock_entries(project)
    assert [entry["run"] for entry in entries] == [run_b], entries
    assert runs_store.run_read(project, run_a)["ended"] != ""
    assert runs_store.run_read(project, run_b)["ended"] == ""
