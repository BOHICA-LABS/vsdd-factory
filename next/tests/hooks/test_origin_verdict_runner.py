"""The judging half of `script-origin` in the runner (O-VERDICT): the verdict
on the hook context and in the marker, the row's place, the quarantine, the
corpus, the clear, the guarded record and the step-identity seam."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys


from tests.hooks import runner_helpers as helpers
from vsdd.hooks import launches as LN
from vsdd.hooks import origin as OR
from vsdd.hooks.registry import RULES

ROW = next(row for row in RULES if row.id == "script-origin")
SESSION = "00000000-0000-4000-8000-000000000001"
RUN = "wf_a2c47ea1-daa"
CLERK = "vsdd-factory:clerk"


def _env(project):
    return {
        "VSDD_FACTORY_ROOT": str(project),
        "VSDD_EVENTS_DIR": str(project / ".factory" / "local" / "events"),
        "PATH": os.environ["PATH"],
        "HOME": os.environ["HOME"],
    }


def _bash(command, session=SESSION, agent="afc0f68ae0c912b1a", agent_type=CLERK):
    return {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "session_id": session,
        "agent_id": agent,
        "agent_type": agent_type,
        "cwd": "{root}",
        "tool_input": {"command": command},
    }


def _markers(project):
    directory = project / ".factory" / "local" / "hooks" / "calls"
    return sorted(directory.glob("*.json")) if directory.is_dir() else []


def _clear_markers(project):
    for path in _markers(project):
        path.unlink()


def _events(project):
    directory = project / ".factory" / "local" / "events"
    lines = []
    if not directory.is_dir():
        return lines
    for path in sorted(directory.glob("*.jsonl")):
        for raw in path.read_text(encoding="utf-8").splitlines():
            if raw:
                lines.append(json.loads(raw))
    return lines


def _shipped(fx):
    """The fixture session's record: one launch of the leg's run, whose text
    the shipped manifest does not hold — the workflow cell is the leg's name."""
    script = fx.script_text("named-wf_a2c47ea1-daa.js")
    OSession_record(fx, [{
        "v": 1, "ts": "t", "run": RUN, "digest": hashlib.sha256(script.encode()).hexdigest(),
        "bytes": len(script.encode()), "manifest": "read", "workflow": "story",
        "keys": ["args", "name"], "name": "vsdd-factory:story", "resume": False,
    }])


def OSession_record(fx, lines):
    from tests.unit import origin_sessions

    origin_sessions.record(fx, lines)


def test_marker_origin(tmp_path):
    """U3 through ``run_hook``: a clerk step's whole command of a shipped run;
    the marker's ``origin.state`` is ``shipped`` and ``callers.caller()``
    returns it."""
    from tests.unit import origin_sessions as OSession
    from vsdd.state import callers as state_callers

    fx = OSession.build(tmp_path, "A")
    _shipped(fx)

    # The acceptance call, as the whole Bash command of a clerk step. The
    # payload carries the session's transcript, as every step's does.
    payload = _bash("vsdd survey story --subject S-1 --json")
    payload["cwd"] = str(fx.project)
    payload["transcript_path"] = str(fx.transcript)
    code, out, err = helpers.run_hook(payload, "gate", env=_env(fx.project))
    assert code == 0, err

    # The runner rewrote the call and wrote the marker.
    markers = _markers(fx.project)
    assert markers, "no marker written for the acceptance call"
    marker = json.loads(markers[0].read_text(encoding="utf-8"))
    assert marker["origin"]["state"] == "shipped"
    assert marker["origin"]["run"] == RUN

    # The reader answers the same verdict, under the key origin.
    answer = state_callers.caller(markers[0].stem, project=fx.project)
    assert answer["origin"]["state"] == "shipped"
    assert answer["origin"]["workflow"] == "story"
    assert set(answer["origin"]) == {"state", "run", "workflow", "digest", "keys", "name"}


def test_late_line_shipped(tmp_path, monkeypatch):
    """D9 on the shipped path through ``run_hook``: the launch line lands
    while the step's call is being judged, and the marker's verdict is
    ``shipped`` — the wait is not only the refusal's.

    Where the wait lives on the shipped path: the rule's ``_judge``
    (vsdd/rules/script_origin.py) calls ``late_line`` first, whose ``_World``
    waits the constant ``WAIT_SECONDS = 1.0`` (vsdd/hooks/origin.py) on the
    record, polling; the judge it calls afterwards takes ``wait=0.0`` (finding
    r3-C2-2), so the one wait of the call is the late read's. The hook runs in
    process here (``run_hook``), so the test wraps
    ``vsdd.hooks.origin.late_line`` — no product change — to raise an event
    the writer thread observes at the late read's own entry and then call the
    real function, and it widens the product constant to twelve product waits
    so the arranged window is deep inside it. The writer lands the line one
    fixed ``WAIT_STEP`` slice after that event: arranged, not hoped for, and
    a fixed slice of the widened window — a fraction keyed to
    ``WAIT_SECONDS`` would vanish with it under the break. Breaks:
    ``WAIT_SECONDS`` at 0 (the break names the line in origin.py), and the
    late read's ``_World`` at wait 0.0 (break row B-or-r4-8, next/tests/unit/
    origin_refusals_breaks.json): the call then reads before the line stands,
    whoever the scheduler runs first, and answers ``no_launch_record``."""
    import threading
    import time

    from tests.unit import origin_sessions as OSession

    fx = OSession.build(tmp_path, "A")
    entered = threading.Event()
    real_late_line = OR.late_line
    monkeypatch.setattr(OR, "WAIT_SECONDS", OR.WAIT_SECONDS * 12)

    def late_reading(payload, root, *, ts):
        entered.set()
        return real_late_line(payload, root, ts=ts)

    monkeypatch.setattr(OR, "late_line", late_reading)

    def late_line():
        # The wait is bounded (co-load-tests-r2-C1-1): when the late read is
        # never entered — a regression on the rule's path — the writer
        # returns instead of blocking the pytest process forever at the
        # interpreter's shutdown join.
        if not entered.wait(timeout=OR.WAIT_SECONDS * 12):
            return
        # A fixed fifth of a second past the judge's entry: the windowed run
        # lands the line deep inside the twelve product waits, and the broken
        # run (wait 0) reads before the line stands, whoever the scheduler
        # runs first.
        time.sleep(max(OR.WAIT_STEP * 4, 0.2))
        script = fx.script_text("named-" + RUN + ".js")
        OSession.record(fx, [{
            "v": 1, "ts": "t", "run": RUN,
            "digest": hashlib.sha256(script.encode()).hexdigest(),
            "bytes": len(script.encode()), "manifest": "read", "workflow": "story",
            "keys": ["args", "name"], "name": "vsdd-factory:story", "resume": False,
        }])

    writer = threading.Thread(target=late_line)
    writer.start()
    payload = _bash("vsdd survey story --subject S-1 --json")
    payload["cwd"] = str(fx.project)
    payload["transcript_path"] = str(fx.transcript)
    code, out, err = helpers.run_hook(payload, "gate", env=_env(fx.project))
    writer.join(timeout=OR.WAIT_SECONDS * 12)
    assert code == 0, err
    markers = _markers(fx.project)
    assert markers, "no marker written"
    marker = json.loads(markers[0].read_text(encoding="utf-8"))
    assert marker["origin"]["state"] == "shipped", marker.get("origin")
    assert marker["origin"]["run"] == RUN


def test_order():
    """U4's placement: the row's index is below ``step-results``' — the
    verdict is set in the same call that reads it. On a step's result call
    both rows are selected, in that order."""
    ids = [row.id for row in RULES]
    assert ids.index("script-origin") < ids.index("step-results")
    from vsdd.hooks.registry import select

    chosen = [row.id for row in select("PreToolUse", "StructuredOutput")]
    assert chosen.index("script-origin") < chosen.index("step-results")


def test_no_verdict(tmp_path, monkeypatch):
    """Quarantined, ``judge`` raising, ``entries=()``: no ``origin`` on the
    marker, exit 0; with the rule the same call has one."""
    from tests.unit import origin_sessions as OSession

    fx = OSession.build(tmp_path, "A")
    payload = _bash("vsdd survey story --subject S-1 --json")
    payload["cwd"] = str(fx.project)
    payload["transcript_path"] = str(fx.transcript)

    # entries=(): no rule at all — the marker duty of the core still writes,
    # with no origin.
    code, out, err = helpers.run_hook(payload, "gate", entries=(), env=_env(fx.project))
    assert code == 0, err
    markers = _markers(fx.project)
    assert markers
    marker = json.loads(markers[0].read_text(encoding="utf-8"))
    assert "origin" not in marker
    _clear_markers(fx.project)

    # Quarantined: the rule is skipped, no origin, exit 0. The switch needs
    # two recent rule faults of the rule in the log, which the fixture seeds.
    from vsdd.events import EventLog

    log = EventLog(fx.project / ".factory" / "local" / "events", fx.session_id)
    for _ in range(2):
        assert log.log("rule.error", "error", rule="script-origin", tool="Bash")
    env = _env(fx.project)
    env["VSDD_FACTORY_HOOKS_QUARANTINE"] = "script-origin"
    code, out, err = helpers.run_hook(payload, "gate", env=env)
    assert code == 0, err
    markers = _markers(fx.project)
    assert markers
    marker = json.loads(markers[0].read_text(encoding="utf-8"))
    assert "origin" not in marker
    _clear_markers(fx.project)

    # With the rule the same call has one: the shipped record of the
    # fixture's run.
    _shipped(fx)
    code, out, err = helpers.run_hook(payload, "gate", env=_env(fx.project))
    assert code == 0, err
    markers = _markers(fx.project)
    marker = json.loads(markers[0].read_text(encoding="utf-8"))
    assert marker["origin"]["state"] == "shipped"
    _clear_markers(fx.project)

    # ``judge`` raising: the rule's fault is only logged, the call passes with
    # exit 0, and no origin is defaulted into the marker — it stays absent.
    def boom(*args, **kwargs):
        raise RuntimeError("the judge went away")

    monkeypatch.setattr(OR, "judge", boom)
    code, out, err = helpers.run_hook(payload, "gate", env=_env(fx.project))
    monkeypatch.undo()
    assert code == 0, err
    markers = _markers(fx.project)
    marker = json.loads(markers[0].read_text(encoding="utf-8"))
    assert "origin" not in marker
    faults = [line for line in _events(fx.project) if line.get("type") == "rule.error"]
    assert faults, "the crash of the rule was not logged"
    _clear_markers(fx.project)


def test_not_judged(tmp_path):
    """U5 and D4: the calls that are no acceptance calls are not judged. A
    `vsdd` call the caller's row grants writes a marker that carries no
    origin; a call that is no plain `vsdd` call writes none; the forms another
    caller's row would refuse are answered by `is_acceptance_call` itself."""
    from tests.unit import origin_sessions as OSession

    fx = OSession.build(tmp_path, "A")
    _shipped(fx)
    # The clerk's granted commands that are no run commands and carry no
    # --run: granted, marked, unjudged.
    unjudged = (
        "vsdd status",
        "vsdd report debt",
        "vsdd status --fix",
        "vsdd gate red S-1",
        "vsdd validate",
    )
    for command in unjudged:
        before = _markers(fx.project)
        payload = _bash(command)
        payload["cwd"] = str(fx.project)
        payload["transcript_path"] = str(fx.transcript)
        code, out, err = helpers.run_hook(payload, "gate", env=_env(fx.project))
        assert code == 0, (command, err)
        fresh = [path for path in _markers(fx.project) if path not in before]
        assert len(fresh) == 1, (command, fresh)
        marker = json.loads(fresh[0].read_text(encoding="utf-8"))
        assert "origin" not in marker, (command, marker)
        _clear_markers(fx.project)

    # Not plain vsdd calls at all: no marker is written for them. The main
    # session runs them; the clerk's shell is vsdd-only.
    for command in ("echo hi", "git status"):
        before = _markers(fx.project)
        payload = _bash(command, agent="", agent_type="")
        payload["cwd"] = str(fx.project)
        code, out, err = helpers.run_hook(payload, "gate", env=_env(fx.project))
        assert code == 0, (command, err)
        assert [path for path in _markers(fx.project) if path not in before] == [], command


def test_acceptance_forms(tmp_path):
    """D4 at the function: the yes and no forms of O-RUN, in doubt no."""
    from tests.unit import origin_sessions as OSession
    from vsdd.hooks.model import Ctx

    fx = OSession.build(tmp_path, "A")

    def ctx_of(command, tool="Bash", tool_input=None):
        payload = {
            "hook_event_name": "PreToolUse",
            "tool_name": tool,
            "session_id": fx.session_id,
            "cwd": str(fx.project),
        }
        if tool_input is None:
            tool_input = {"command": command}
        payload["tool_input"] = tool_input
        return Ctx(payload, _env(fx.project), "gate", str(fx.project))

    for command in (
        "vsdd survey story",
        "vsdd gate spec",
        "vsdd gate plan",
        "vsdd idea register x",
        "vsdd discover collect",
        "vsdd repos split",
        "vsdd gate red S --run r",
        "vsdd -C d checkpoint --run r",
        "vsdd checkpoint --run=r-1",
        "vsdd gate red S-1 --ru r-1",  # the abbreviation of D2
    ):
        assert OR.is_acceptance_call(ctx_of(command)) is True, command
    for command in (
        "vsdd survey story | cat",
        "vsdd survey story &",
        "sh -c 'vsdd survey story'",
        "status",
        "vsdd status",
        "vsdd gate spec --only prd",
        "vsdd gate plan --story S",
        "vsdd status --fix",
        "vsdd report debt",
        "vsdd spike open",
        "vsdd",
        "vsdd --version",
    ):
        assert OR.is_acceptance_call(ctx_of(command)) is False, command

    # A StructuredOutput call with a step identity is one; without, none.
    assert OR.is_acceptance_call(ctx_of("", tool="StructuredOutput", tool_input={
        "step": {"run": "r-1", "workflow": "story", "subject": "S", "name": "n", "attempt": 1},
    })) is True
    assert OR.is_acceptance_call(ctx_of("", tool="StructuredOutput", tool_input={"out": {}})) is False
    # In doubt it does not judge: an opaque command, no command at all.
    assert OR.is_acceptance_call(ctx_of("")) is False
    assert OR.is_acceptance_call(ctx_of("", tool="Read", tool_input={"file_path": "/x"})) is False


def test_lazy(tmp_path):
    """A fresh interpreter's ``SO.check`` on ``echo hi`` imports no
    ``vsdd.hooks.origin`` (and no gate_guard, no launch record): the cheap
    call costs the test of its words and nothing else."""
    project = helpers.make_project(tmp_path)
    program = "\n".join([
        "import sys",
        "sys.path.insert(0, %r)" % str(helpers.PLUGIN / "py"),
        "from vsdd.hooks.model import Ctx",
        "from vsdd.rules import script_origin",
        "payload = {'hook_event_name': 'PreToolUse', 'tool_name': 'Bash',"
        " 'session_id': 's', 'cwd': %r, 'tool_input': {'command': 'echo hi'}}" % str(project),
        "ctx = Ctx(payload, {'VSDD_FACTORY_ROOT': %r, 'CLAUDE_PLUGIN_ROOT': %r}, 'gate', %r)"
        % (str(project), str(helpers.PLUGIN), str(project)),
        "script_origin.check(ctx, None)",
        "mods = sorted(m for m in sys.modules if m.startswith(('vsdd.hooks.origin',"
        " 'vsdd.rules.gate_guard', 'vsdd.hooks.launches')))",
        "assert not mods, mods",
        "print('OK')",
    ])
    result = subprocess.run(
        [sys.executable, "-B", "-c", program], capture_output=True, text=True, timeout=120
    )
    assert result.returncode == 0, result.stderr
    assert "OK" in result.stdout


def test_judged_forms(tmp_path):
    """The judged forms of D4, through ``run_hook`` as the clerk: the command
    given ``--run`` in its spellings, and the run commands. Every marker
    carries a verdict whose state is the no-record refusal (no launch record
    is there) — judged, not skipped."""
    from tests.unit import origin_sessions as OSession

    fx = OSession.build(tmp_path, "A")
    for command in (
        "vsdd checkpoint --run r-1 --json",
        "vsdd -C . checkpoint --run=r-1",
        "vsdd gate red S-1 --ru r-1",
        "vsdd survey story --subject S-1",
        "vsdd gate spec",
        "vsdd idea register x",
    ):
        payload = _bash(command)
        payload["cwd"] = str(fx.project)
        payload["transcript_path"] = str(fx.transcript)
        code, out, err = helpers.run_hook(payload, "gate", env=_env(fx.project))
        assert code == 0, (command, err)
        markers = _markers(fx.project)
        assert markers, command
        marker = json.loads(markers[-1].read_text(encoding="utf-8"))
        assert "origin" in marker, (command, marker)
        assert marker["origin"]["state"] == "no_launch_record"
        _clear_markers(fx.project)


def test_corpus(tmp_path):
    """Every corpus entry with the row: exit 0, no ``rule.error`` — the
    recorder faults on no ordinary command's words. An entry whose words are
    an acceptance call is judged (the marker carries the verdict) and, the
    corpus payloads carrying no transcript, judged at the payload row before
    the record is read: nothing of the corpus waits for a launch line."""
    from tests.hooks.test_ordinary_commands import corpus
    from vsdd.hooks.model import Ctx

    entries = corpus()
    assert entries
    judged_seen = 0
    for entry in entries:
        project = helpers.make_project(tmp_path / entry["name"].replace(" ", "-").replace("/", "-"))
        payload = _bash(entry["command"])
        payload["cwd"] = str(project)
        ctx = Ctx(payload, _env(project), "gate", str(project))
        judged = OR.is_acceptance_call(ctx)
        code, out, err = helpers.run_hook(payload, "gate", entries=(ROW,), env=_env(project))
        assert code == 0, (entry["name"], err)
        faults = [line for line in _events(project) if line.get("type") == "rule.error"]
        assert faults == [], (entry["name"], faults)
        markers = _markers(project)
        marker = json.loads(markers[-1].read_text(encoding="utf-8")) if markers else {}
        if judged:
            judged_seen += 1
            assert marker.get("origin", {}).get("state") == "platform_unrecognised", (
                entry["name"], marker.get("origin"),
            )
        else:
            assert "origin" not in marker, (entry["name"], marker.get("origin"))
    assert judged_seen, "no corpus entry turned out to be an acceptance call"


def test_clear_note(tmp_path):
    """The clear (D5) through ``run_hook`` on SessionStart: the line is
    written for source clear and for no other source; a fault on the write
    leaves the briefing unchanged."""
    project = helpers.make_project(tmp_path)
    payload = {
        "hook_event_name": "SessionStart",
        "session_id": SESSION,
        "cwd": str(project),
        "source": "clear",
    }
    code, out, err = helpers.run_hook(payload, "brief", env=_env(project))
    assert code == 0, err
    lines = LN.read(project, SESSION)
    assert len(lines) == 1 and lines[0]["began"] == "clear"
    briefing = json.loads(out)  # the briefing's own output is intact JSON
    assert briefing["hookSpecificOutput"]["additionalContext"]

    # Another source writes nothing.
    LN.path(project, SESSION).unlink()
    payload["source"] = "resume"
    code, out, err = helpers.run_hook(payload, "brief", env=_env(project))
    assert code == 0, err
    assert LN.read(project, SESSION) == []

    # A fault on the write: the briefing stands, the fault is logged.
    # Root reads and writes anything: chmod to 0o500 does nothing for root,
    # so the part would fail at the launch_unread assertion without measuring
    # anything (widen-origin-verdict-r3-C2-1; the twin guard of
    # test_export_engine.py and test_origin_verdict_recorder.py).
    if os.geteuid() != 0:
        payload["source"] = "clear"
        launches = project / ".factory" / "local" / "hooks" / "launches"
        launches.mkdir(parents=True, exist_ok=True)
        os.chmod(launches, 0o500)
        try:
            code, out, err = helpers.run_hook(payload, "brief", env=_env(project))
            assert code == 0, err
            json.loads(out)
            logged = _events(project)
            assert any(
                line.get("type") == "workflow.launch_unread" and line.get("reason") == "write"
                for line in logged
            ), logged
        finally:
            os.chmod(launches, 0o755)


def test_record_guarded(tmp_path):
    """R4: an implementer's ``echo x >>`` into ``launches/`` is blocked by the
    shipped rows (write-scopes, gate-guard); elsewhere it passes. The target
    is the record's own path, quoted as a shell needs it, and a Write tool
    call at it is blocked the same."""
    import shlex

    project = helpers.make_project(tmp_path)
    launches_dir = project / ".factory" / "local" / "hooks" / "launches"
    launches_dir.mkdir(parents=True)
    target = LN.path(project, SESSION)
    target.touch()

    payload = _bash(f"echo x >> {shlex.quote(str(target))}", agent_type="vsdd-factory:implementer")
    payload["cwd"] = str(project)
    code, out, err = helpers.run_hook(payload, "gate", env=_env(project))
    assert code == 10, (code, err)
    assert "write-scopes" in err or "gate-guard" in err, err

    # The Write tool call at the record: blocked the same (the plan's row).
    payload = _bash("unused", agent_type="vsdd-factory:implementer")
    payload["tool_name"] = "Write"
    payload["tool_input"] = {"file_path": str(target), "content": "forged"}
    payload["cwd"] = str(project)
    code, out, err = helpers.run_hook(payload, "gate", env=_env(project))
    assert code == 10, (code, err)
    assert "write-scopes" in err or "gate-guard" in err, err

    elsewhere = project / "notes.txt"
    payload = _bash(f"echo x >> {shlex.quote(str(elsewhere))}", agent_type="vsdd-factory:implementer")
    payload["cwd"] = str(project)
    code, out, err = helpers.run_hook(payload, "gate", env=_env(project))
    assert code == 0, err


def test_tables_fault_is_not_judged(monkeypatch):
    """D4's doubt (WR-origin-verdict-10): the policy tables unreadable, a run
    command whose longer ``[callers]`` entry cannot be ruled out is judged no —
    in doubt it does not judge, and the fault is not read as an absence."""
    from vsdd.hooks import policy as policy_module
    from vsdd.hooks import shell
    from vsdd.rules import gate_guard as GG

    def boom():
        raise OSError("the policy tables are gone")

    monkeypatch.setattr(policy_module, "tables", boom)

    def call_of(text):
        return GG.tool_call(shell.parse(text, "/tmp").segments[0])

    # ``gate spec`` matches the run-command list; only the longer entry of
    # another group could spare ``--only prd`` — with the tables unreadable,
    # that is the doubt, and the answer is no.
    assert OR.is_run_command(call_of("vsdd gate spec --only prd")) is False
    assert OR.is_run_command(call_of("vsdd gate spec")) is False
    # Carrying --run is answered without the tables at all.
    assert OR.is_run_command(call_of("vsdd gate red S-1 --run r-1")) is True
    # No match in the run-command list: no, tables or not.
    assert OR.is_run_command(call_of("vsdd status")) is False


def test_identity_tie():
    """``step_identity(x) is None`` exactly when ``step_results.check``
    returns before reading ``ctx.project``: for every tool input, both agree.
    The context's project read is loud, so reaching it is audible."""
    from vsdd.rules import step_results

    class _Reached(Exception):
        pass

    class Ctx:
        def __init__(self, tool_input):
            self.tool_input = tool_input
            self.agent_type = "workflow-subagent"
            self.blocked = False

        @property
        def project(self):
            raise _Reached()

        def log(self, *args, **kwargs):
            return True

    cases = [
        None,
        {},
        {"step": {}},
        {"step": {"run": ""}},
        {"step": {"run": 3}},
        {"step": {"run": "r-1", "workflow": "story"}},
        {"step": {"run": "r-1", "workflow": "story", "subject": "S", "name": "n", "attempt": 1}},
    ]
    for tool_input in cases:
        identity = OR.step_identity(tool_input)
        reached = False
        try:
            step_results.check(Ctx(tool_input if isinstance(tool_input, dict) else {}), None)
        except _Reached:
            reached = True
        # Either step_results stops before the project (and the identity is
        # None), or it reads the project (and the identity is a step).
        assert (identity is None) == (not reached), (tool_input, identity, reached)
