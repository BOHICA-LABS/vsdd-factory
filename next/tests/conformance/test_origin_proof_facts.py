"""The facts' tests (plan origin-proof.md 7, ``pf``): each row of ``FT``
on the fixtures of ``U/fixtures/origin_proof/``, passing, failing, and
without its evidence; the judge read from the row; and one fact through
``C facts`` end to end (WR-origin-proof-1)."""

from __future__ import annotations

import json
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pytest

from tests.e2e.origin import facts as facts_mod

NEXT = Path(__file__).resolve().parents[2]
FIXTURES = NEXT / "tests" / "unit" / "fixtures" / "origin_proof"
LOG_PY = facts_mod.plugin_root() / "hooks" / "log.py"

NON_ASCII = "one · two — beyond ASCII"


@pytest.fixture
def plain_dir():
    """A plain ``--dir`` under /tmp (WR-origin-proof-14): the command runs
    on a directory of its own, an ASCII root that ignores TMPDIR, and it
    is removed by its own path."""
    path = Path(tempfile.mkdtemp(prefix="opf-facts-", dir="/tmp"))
    yield path
    shutil.rmtree(path, ignore_errors=True)

#: The launched text the fixture's payload carries (item 64): the named
#: file the plugin holds must be this text, digest for digest.
LAUNCHED = f"export const meta = {{name: 'named'}}\n// {NON_ASCII}\n"


def _payloads(name: str) -> list[dict]:
    lines = (FIXTURES / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(one) for one in lines if one.strip()]


def _substituted(payload: dict, home: Path, project: Path) -> dict:
    from tests.e2e.probe import project_slug

    text = json.dumps(payload)
    slug = project_slug(project)
    text = text.replace("{home}", str(home)).replace("{project}", str(project))
    text = text.replace("{slug}", slug)
    return json.loads(text)


_LOG_SEQ = 0


def _logged(tmp_path: Path, payloads: list[dict], *, plugin: Path | None = None) -> list[dict]:
    """Each payload through the real ``log.py``: the line it writes is the
    log the judges read. ``plugin`` stands as the payload's
    ``CLAUDE_PLUGIN_ROOT``, so a call by name has its named file. Every
    call makes its own log, so two calls in one test never share lines."""
    global _LOG_SEQ
    _LOG_SEQ += 1
    log = tmp_path / f"ofacts-{_LOG_SEQ}.log"
    log.touch()
    env = {"OFACTS_LOG": str(log), "PATH": "/usr/bin:/bin", "HOME": str(tmp_path)}
    if plugin is not None:
        env["CLAUDE_PLUGIN_ROOT"] = str(plugin)
    for payload in payloads:
        done = subprocess.run([sys.executable, "-B", str(LOG_PY)],
                              input=json.dumps(payload), capture_output=True,
                              text=True, env=env)
        assert done.returncode == 0, done.stderr
    return [json.loads(one) for one in log.read_text(encoding="utf-8").splitlines()]


def _world(tmp_path: Path, *, log: list[dict], found: str = "",
           sessions: int = 1) -> dict:
    folder = ""
    for entry in log:
        payload = entry.get("payload") or {}
        if payload.get("transcript_path"):
            folder = str(Path(payload["transcript_path"]).parent)
            break
    return {"fact": "fixture", "log": str(tmp_path / "ofacts.log"),
            "folder": folder, "found": found, "sessions": sessions}


def _judge(name: str, log, folder, world) -> dict:
    return facts_mod.judge_of(name)(log, folder, world)


# ------------------------------------------------------------------ each row


def test_launch_text_on_the_fixture(tmp_path):
    plugin = _named_plugin(tmp_path, LAUNCHED)
    log = _logged(tmp_path, [_substituted(payload, tmp_path, tmp_path / "proj")
                             for payload in _payloads("launch")], plugin=plugin)
    result = _judge("launch_text", log, "", _world(tmp_path, log=log))
    assert result["ok"], result
    computed = [one for one in log if one["computed"]["digest"]][0]["computed"]
    assert computed["above_ascii"] == 2  # the · and the — (item 94)
    assert computed["digest"] and computed["length"] > 0
    assert computed["named_digest"] == computed["digest"]


def test_step_identity_on_the_fixture(tmp_path):
    home, project = tmp_path, tmp_path / "proj"
    (project / "state").mkdir(parents=True)
    payloads = [_substituted(payload, home, project)
                for payload in _payloads("launch")]
    # item 56, the recorded shape: the step's transcript sits in its run
    # directory, under the session folder the payload's transcript names.
    session = Path(payloads[1]["transcript_path"]).with_suffix("")
    run_dir = session / "subagents" / "workflows" / "wf_fix1"
    run_dir.mkdir(parents=True)
    (run_dir / "agent-si1.jsonl").touch()
    log = _logged(tmp_path, payloads)
    result = _judge("step_identity", log, "", _world(tmp_path, log=log))
    assert result["ok"], result


def test_step_identity_on_the_main_transcript_shape(tmp_path):
    """The spec row's shape (WR-origin-proof-7): the step payload's
    transcript_path is the main session's, which sits beside its session
    folder (`<slug>/<sid>.jsonl` beside `<slug>/<sid>/`); the log's
    computed run directories are the session folder's
    subagents/workflows, and the judge holds when exactly one stands."""
    home = tmp_path / "home"
    session = home / "projects" / "proj-slug" / "ofix-main"
    (session / "subagents" / "workflows" / "wf_si").mkdir(parents=True)
    (session / "subagents" / "workflows" / "wf_si" / "agent-si1.jsonl").touch()
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash",
               "transcript_path": str(home / "projects" / "proj-slug"
                                      / "ofix-main.jsonl"),
               "session_id": "ofix-main", "agent_id": "si1",
               "tool_input": {"command": "echo probe"}}
    log = _logged(tmp_path, [payload])
    computed = log[0]["computed"]
    assert len([one for one in computed["transcript_dirs"]
                if one.rsplit("/", 1)[-1].startswith("wf_")]) == 1, computed
    result = _judge("step_identity", log, "", _world(tmp_path, log=log))
    assert result["ok"], result


def test_launch_payload_and_saved_copy_on_the_fixture(tmp_path):
    home, project = tmp_path, tmp_path / "proj"
    plugin = _named_plugin(tmp_path, LAUNCHED)
    payloads = [_substituted(payload, home, project) for payload in _payloads("launch")]
    # item 57: by the first step call the copy is on disk, under the
    # session folder the payload names -- planted before the log runs, at
    # the place the platform writes it: the session's own
    # workflows/scripts (ORCH-2334: the copy is named by its place, and
    # that folder is the place).
    session = Path(payloads[0]["transcript_path"]).with_suffix("")
    (session / "workflows" / "scripts").mkdir(parents=True, exist_ok=True)
    (session / "workflows" / "scripts" / "named-wf_fix1.js").write_text(
        LAUNCHED, encoding="utf-8")
    log = _logged(tmp_path, payloads, plugin=plugin)
    assert _judge("launch_payload", log, "", _world(tmp_path, log=log))["ok"]
    result = _judge("saved_copy", log, str(session), _world(tmp_path, log=log))
    assert result["ok"], result


def test_log_py_names_the_session_folder_under_odd_homes(tmp_path):
    """ORCH-2334, red first: ``log.py`` reads the session's own folder by
    place and name, so a home whose path holds ``wf_`` adds no record
    (child_run passes with only the parent's record on disk) and a home
    whose path holds ``scripts`` adds no copy (saved_copy with no copy on
    disk fails). The stranger on the disk is the scripted world's own
    ``session-process.json``, beside the session in the project's folder,
    exactly where the world writes it: under the substring match it was
    read as a record or a copy by the letters of the home's path alone,
    child_run answered `records of the child's own run on disk` on both
    tries, and saved_copy passed having measured nothing."""
    def payload_for(home: Path) -> dict:
        return {"hook_event_name": "PostToolUse", "tool_name": "Workflow",
                "session_id": "ofix-odd", "agent_id": "ox1",
                "transcript_path": str(home / "projects" / "proj-slug"
                                       / "ofix-main.jsonl"),
                "tool_input": {"name": "ofacts:named"},
                "tool_response": {"runId": "wf_p"}}

    wf_home = tmp_path / "home-wf_xq"
    slug_folder = wf_home / "projects" / "proj-slug"
    slug_folder.mkdir(parents=True)
    (slug_folder / "session-process.json").write_text("{}", encoding="utf-8")
    session = Path(payload_for(wf_home)["transcript_path"]).with_suffix("")
    (session / "workflows").mkdir(parents=True)
    (session / "workflows" / "wf_p.json").write_text("{}", encoding="utf-8")
    log = _logged(tmp_path, [payload_for(wf_home)])
    computed = log[0]["computed"]
    assert computed["records"] == ["workflows/wf_p.json"], computed
    assert _judge("child_run", log, "", _world(tmp_path, log=log))["ok"]

    scripts_home = tmp_path / "scripts" / "home"
    (scripts_home / "projects" / "proj-slug").mkdir(parents=True)
    (scripts_home / "projects" / "proj-slug" / "session-process.json").write_text(
        "{}", encoding="utf-8")
    scripts_log = _logged(tmp_path, [payload_for(scripts_home)])
    assert scripts_log[0]["computed"]["copies"] == []
    result = _judge("saved_copy", scripts_log, "",
                    _world(tmp_path, log=scripts_log))
    assert result["ok"] is False, result
    assert "no saved copy on disk" in result["text"], result


def test_child_run_and_agent_dispatch_on_the_fixture(tmp_path):
    home, project = tmp_path, tmp_path / "proj"
    payloads = [_substituted(payload, home, project) for payload in _payloads("launch")]
    # The dispatch-shaped payload (WR-origin-proof-7): the platform's
    # payload carries the main session's transcript_path, and the
    # dispatch's own transcript sits in the session folder's subagents/,
    # in no run directory.
    session = Path(payloads[1]["transcript_path"]).with_suffix("")
    dispatch = dict(json.loads(json.dumps(payloads[1])))
    dispatch["run"] = ""
    dispatch["agent_id"] = "ad1"
    dispatch["transcript_path"] = payloads[1]["transcript_path"]
    (session / "subagents").mkdir(parents=True, exist_ok=True)
    (session / "subagents" / "agent-ad1.jsonl").touch()
    # The parent's own record is on disk (wf_fix1, the fixture launch's
    # own run); the child names nothing (WR-origin-proof-7).
    (session / "workflows").mkdir(parents=True, exist_ok=True)
    (session / "workflows" / "wf_fix1.json").write_text("{}", encoding="utf-8")
    log = _logged(tmp_path, [*payloads, dispatch])
    assert _judge("agent_dispatch", log, "", _world(tmp_path, log=log))["ok"]
    assert _judge("child_run", log, "", _world(tmp_path, log=log))["ok"]


def test_resume_keeps_and_session_resume_on_the_fixture(tmp_path):
    """Item 65 and item 69: the resume's call carries resumeFromRunId, and
    the resumed session keeps its id -- the two rows are two judges."""
    log = _logged(tmp_path, [_substituted(payload, tmp_path, tmp_path / "proj")
                             for payload in _payloads("resume")])
    assert _judge("resume_keeps", log, "", _world(tmp_path, log=log))["ok"]
    result = _judge("session_resume", log, "", _world(tmp_path, log=log,
                                                      sessions=2))
    assert result["ok"], result
    # one session played: the resume is a second session's, not measurable
    result = _judge("session_resume", log, "", _world(tmp_path, log=log,
                                                      sessions=1))
    assert result["ok"] is False and "not measurable" in result["text"], result


def test_mixed_keys_on_the_fixture(tmp_path):
    project = tmp_path / "proj"
    log = _logged(tmp_path, [_substituted(payload, tmp_path, project)
                             for payload in _payloads("launch")])
    folder = tmp_path / "folder"
    record = {"runId": "wf_fix1", "script": LAUNCHED, "status": "completed"}
    (folder / "workflows").mkdir(parents=True)
    (folder / "workflows" / "wf_fix1.json").write_text(json.dumps(record),
                                                       encoding="utf-8")
    assert _judge("mixed_keys", log, str(folder), _world(tmp_path, log=log))["ok"]


def test_killed_on_the_fixture(tmp_path):
    """Item 68: no run record survives the kill; what the driver's watch
    did is ``found``, which names BOTH stages -- SIGTERM with the first
    attempt's pid, SIGKILL with the second's -- and nothing signalled is
    not measurable, one stage alone fails (WR-origin-proof-7 (4))."""
    shape = json.loads((FIXTURES / "killed-folder.json").read_text(encoding="utf-8"))
    home = tmp_path / "home"
    for template in shape["folders"]:
        path = Path(template.replace("{home}", str(home)).replace(
            "{slug}", "proj"))
        path.mkdir(parents=True, exist_ok=True)
    log = _logged(tmp_path, [])
    world = _world(tmp_path, log=log)
    world["folder"] = str(home / "projects" / "proj" / "ofix-killed")
    world["found"] = ("the session pid 4242 of attempt-1 was ended mid-step by SIGTERM; "
                      "the session pid 4244 of attempt-2 was ended mid-step by SIGKILL")
    result = _judge("killed", log, world["folder"], world)
    assert result["ok"], result
    # one stage alone: the row fails, the second stage was never reached
    world["found"] = ("the session pid 4242 of attempt-1 was ended mid-step by SIGTERM")
    result = _judge("killed", log, world["folder"], world)
    assert result["ok"] is False and "not both" in result["text"], result
    # nothing signalled: not measurable, never a pass
    quiet = _world(tmp_path, log=log)
    quiet["folder"] = world["folder"]
    result = _judge("killed", log, quiet["folder"], quiet)
    assert result["ok"] is False and "not measurable" in result["text"], result


def test_the_killed_watch_fires_on_the_logged_slow_step(tmp_path, plain_dir):
    """WR-origin-proof-7 (4): the kill watch fires on a logged PreToolUse
    of the slow step logged AFTER that stage's attempt began -- at the
    watch's first call for an attempt_dir the log's entry count is that
    attempt's baseline, so the FIRST session's slow step is stale evidence
    the second stage never fires on. Its Bash payload stands in ofacts.log,
    never a file the world wrote beside the log, and the key is the
    command's FIRST WORDS, never an exact text: the act's
    ``sleep 30 && echo done`` fires the watch. The pid in attempt-<n>/pid
    is signalled after the ps proof, SIGTERM in the first attempt and
    SIGKILL in the second, each recorded in ``found``. The run, the
    plugin, the log and the sleeper stand under a plain --dir
    (WR-origin-proof-14): the ps proof reads the command line, and a path
    with a space and characters beyond ASCII never matches under the
    fallback locale."""
    log = plain_dir / "ofacts.log"
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash",
               "tool_input": {"command": "sleep 30 && echo done",
                              "description": ""},
               "session_id": "ofix-killed", "agent_id": "ki1",
               "transcript_path": str(plain_dir / "t.jsonl")}
    log.parent.mkdir(parents=True, exist_ok=True)
    world = {"log": str(log), "plugin": str(plain_dir / "run" / "plugin")}
    run_dir = plain_dir / "run"
    first_dir = run_dir / "attempt-1"
    second_dir = run_dir / "attempt-2"
    first_dir.mkdir(parents=True)
    second_dir.mkdir(parents=True)
    # The pid's command line carries the run's --plugin-dir (the proof of
    # 5.3: this run's plugin directory); the trap bares the second stage,
    # the SIGKILL the group kill never measured.
    sleeper = plain_dir / "sleeper.sh"
    sleeper.write_text('trap "" TERM\nsleep 30\n')
    proc = subprocess.Popen(["sh", str(sleeper), "--plugin-dir", world["plugin"]],
                            start_new_session=True)
    (first_dir / "pid").write_text(str(proc.pid), encoding="utf-8")
    (second_dir / "pid").write_text(str(proc.pid), encoding="utf-8")
    watch = facts_mod._kill_watch(world)
    try:
        # the first stage: nothing logged, no fire -- and the attempt's
        # baseline is taken here
        assert watch(run_dir, first_dir) == ""
        with open(log, "a", encoding="utf-8") as handle:
            handle.write(json.dumps({"payload": dict(payload), "computed": {}}) + "\n")
        assert watch(run_dir, first_dir) == "kill"
        assert "SIGTERM" in world["found"] and str(proc.pid) in world["found"], world
        # the second stage: a fresh attempt, its baseline taken at its own
        # first call -- the FIRST session's slow step is stale evidence,
        # the stage waits for a step of its own session
        assert watch(run_dir, second_dir) == ""
        with open(log, "a", encoding="utf-8") as handle:
            handle.write(json.dumps({"payload": dict(payload, agent_id="ki2"),
                                     "computed": {}}) + "\n")
        assert watch(run_dir, second_dir) == "kill"
        assert "SIGKILL" in world["found"], world
    finally:
        proc.kill()
        proc.wait(timeout=10)
    # an exact text is no key of the watch's: 'sleep 30; echo done' fires too
    other = {"log": str(plain_dir / "other.log"), "plugin": world["plugin"],
             "found": ""}
    payload["tool_input"] = {"command": "sleep 30; echo done", "description": ""}
    with open(other["log"], "a", encoding="utf-8") as handle:
        handle.write(json.dumps({"payload": dict(payload), "computed": {}}) + "\n")
    (second_dir / "pid").write_text("999999", encoding="utf-8")
    assert facts_mod._slow_step_logged(other) is True
    # nothing logged of the slow step: no signal at all
    quiet = {"log": str(plain_dir / "quiet.log"), "plugin": world["plugin"]}
    assert facts_mod._kill_watch(quiet)(run_dir, first_dir) == ""


def test_the_killed_watch_reads_the_whole_ps_line_under_columns(
        tmp_path, plain_dir, monkeypatch):
    """The watch's ps proof is read at ps's own unlimited width (-ww,
    ORCH-1952): with COLUMNS=40 in the environment the proof's read is not
    cut before the ``--plugin-dir`` path that ends the command line, and
    the watch fires its kill on the logged slow step. A plain read cuts at
    COLUMNS even into a pipe (procps), the proof answers '' and the fact
    waits for a kill that never comes; one ``-w`` alone cuts at procps'
    132-column floor, so the flag stands past column 132 here and the line
    ends with exactly this run's plugin path (held by the row
    cfp400-kill-watch-ps-width in origin_proof_breaks.json). The kill is
    taken by a recorder of ``os.kill`` -- no real signal leaves the test --
    and the sleeper's sh execs a sleeper that keeps the arguments on its
    own command line (``sleep`` itself cannot carry them: it refuses
    non-numeric operands and options, measured 2026-12-09), so the
    handle's process is the sleeper itself, ended through its own handle
    in the finally. The test sets COLUMNS itself, so it holds on every
    interpreter -- among them Ubuntu's 3.12.3, whose readline puts
    COLUMNS=80 into the process without a terminal."""
    log = plain_dir / "columns.log"
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash",
               "tool_input": {"command": "sleep 30 && echo done",
                              "description": ""},
               "session_id": "ofix-columns", "agent_id": "col1",
               "transcript_path": str(plain_dir / "t.jsonl")}
    run_dir = plain_dir / "run"
    attempt_dir = run_dir / "attempt-1"
    attempt_dir.mkdir(parents=True)
    world = {"log": str(log), "plugin": str(run_dir / "plugin")}
    # the pid's command line: a 150-character argument carries the flag
    # past procps' 132-column single -w floor, and the line ENDS with this
    # run's own plugin path -- the place a cut line loses its proof
    own_plugin = run_dir / "plugin"
    long_arg = "a" * 150
    sleeper = plain_dir / "sleeper-columns.sh"
    sleeper.write_text(
        'trap "" TERM\n'
        f'exec "{sys.executable}" -B -c \'import time; time.sleep(30)\' "$@"\n',
        encoding="utf-8")
    proc = subprocess.Popen(["sh", str(sleeper), long_arg,
                             "--plugin-dir", str(own_plugin)],
                            start_new_session=True)
    killed = []
    watch = facts_mod._kill_watch(world)
    try:
        (attempt_dir / "pid").write_text(str(proc.pid), encoding="utf-8")
        assert watch(run_dir, attempt_dir) == ""  # the baseline is taken
        with open(log, "a", encoding="utf-8") as handle:
            handle.write(json.dumps({"payload": dict(payload), "computed": {}}) + "\n")
        seen = ""
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            seen = subprocess.run(
                ["ps", "-ww", "-o", "command=", "-p", str(proc.pid)],
                capture_output=True, text=True,
            ).stdout.strip()
            if seen.endswith(str(own_plugin)):
                break
            time.sleep(0.25)
        assert seen.endswith(str(own_plugin)), seen  # this run's own line
        # the flag stands past column 132, where a single -w still cuts
        assert seen.index("--plugin-dir") > 132, seen
        # the child inherits COLUMNS=40 from this process (monkeypatched)
        monkeypatch.setenv("COLUMNS", "40")
        with monkeypatch.context() as quiet:
            # the recorder stands in place of the kill: it records and
            # passes nothing on
            quiet.setattr(facts_mod.os, "kill",
                          lambda pid, sig: killed.append((pid, sig)))
            assert watch(run_dir, attempt_dir) == "kill"
        assert killed == [(proc.pid, signal.SIGTERM)], killed
        assert str(proc.pid) in world["found"], world
    finally:
        proc.kill()
        proc.wait(timeout=10)


def test_killed_judges_every_session_folder(tmp_path):
    """widen-origin-proof-r2-C2-1: the killed judge reads the session
    folder of EVERY session the row played, from each logged payload's
    transcript path -- a run record standing only in the SECOND session's
    folder fails the row, though the first folder is clean."""
    home = tmp_path / "home"
    first = home / "projects" / "proj" / "sid-one"
    second = home / "projects" / "proj" / "sid-two"
    for folder in (first, second):
        folder.mkdir(parents=True)
    log = [{"payload": {"hook_event_name": "PreToolUse", "tool_name": "Bash",
                        "session_id": sid,
                        "transcript_path": str(home / "projects" / "proj" / f"{sid}.jsonl"),
                        "tool_input": {"command": "echo probe"}}}
           for sid in ("sid-one", "sid-two")]
    found = ("the session pid 4242 of attempt-1 was ended mid-step by SIGTERM; "
             "the session pid 4244 of attempt-2 was ended mid-step by SIGKILL")
    assert _judge("killed", log, str(first), _world(tmp_path, log=[], found=found))["ok"]
    # a run record only in the second session's folder: the row fails
    (second / "workflows").mkdir()
    (second / "workflows" / "wf_ki.json").write_text("{}", encoding="utf-8")
    result = _judge("killed", log, str(first), _world(tmp_path, log=[], found=found))
    assert result["ok"] is False and "survived" in result["text"], result


@pytest.mark.origin_refused
def test_records_off_on_the_fixture(tmp_path):
    """Item 97 (WR-origin-proof-7): the records-off session is refused
    ``platform_unrecognised`` and leaves no run -- the refusal read from
    the project's own event log, the runs store empty. The
    ``origin.refused`` events in ``proj`` are planted by this file's
    ``_plant_refusal`` -- ``platform_unrecognised``, then ``not_shipped``
    -- and the test asserts the judge's answer to each: the row passes on
    ``platform_unrecognised`` and fails on ``not_shipped``."""
    project = tmp_path / "proj"
    project.mkdir(parents=True)
    world = _world(tmp_path, log=[])
    world["project"] = str(project)
    # no evidence at all: not measurable, never a pass
    result = _judge("records_off", [], "", world)
    assert result["ok"] is False and "not measurable" in result["text"], result
    _plant_refusal(project, "ofacts-records_off", "platform_unrecognised")
    assert _judge("records_off", [], "", world)["ok"]
    # a different refusal: the row fails
    _plant_refusal(project, "ofacts-records_off", "not_shipped")
    result = _judge("records_off", [], "", world)
    assert result["ok"] is False, result
    # a run stands: the row fails
    (project / ".factory" / "cycles").mkdir(parents=True, exist_ok=True)
    from vsdd.state import runs as runs_mod

    run_dir = runs_mod.runs_dir(project) / "wf_ro"
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "run.json").write_text("{}", encoding="utf-8")
    result = _judge("records_off", [], "", world)
    assert result["ok"] is False and "left a run" in result["text"], result


def _plant_refusal(project: Path, sid: str, code: str) -> None:
    """One ``origin.refused`` event, as the real hook writes it."""
    from vsdd.events import EventLog, events_dir_for

    EventLog(events_dir_for(project), sid).log(
        "origin.refused", "warn", agent_type="", check="open",
        code=code, run="wf_ro", command="vsdd survey spike --json")


_LOG_SEQ_RELOAD = 0


def _launched_log(tmp_path: Path, texts: list[str]) -> list[dict]:
    """The log of launch payloads whose tool_input carries each text, in
    order: the first and the last launch are what reload's judge reads.
    Every call makes its own log, so two calls in one test never share
    lines."""
    global _LOG_SEQ_RELOAD
    _LOG_SEQ_RELOAD += 1
    log = tmp_path / f"reload-{_LOG_SEQ_RELOAD}.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.touch()
    for index, text in enumerate(texts):
        payload = {"hook_event_name": "PostToolUse", "tool_name": "Workflow",
                   "session_id": "ofix-reload", "agent_id": "rl1",
                   "transcript_path": str(tmp_path / "t.jsonl"),
                   "tool_input": {"name": "ofacts:named", "script": text},
                   "tool_response": {"runId": f"wf_r{index}"}}
        with open(log, "a", encoding="utf-8") as handle:
            handle.write(json.dumps({"payload": payload, "computed": {}}) + "\n")
    return [json.loads(one) for one in log.read_text(encoding="utf-8").splitlines()]


def test_reload_on_the_fixture(tmp_path):
    """Reload's judge (WR-origin-proof-7 (5)): the FIRST launch's text is
    not the reloaded file's -- the update measurably landed -- and the
    last launch's text is; the first already reading the reloaded text is
    'not measurable: no plugin update', never a pass."""
    stale = "export const meta = {name: 'named'}\n// the stale text\n"
    world = _world(tmp_path, log=_launched_log(tmp_path, []))
    result = _judge("reload", [], "", world)
    assert result["ok"] is False and "not measurable" in result["text"], result
    # no plugin update: the first launch already ran the reloaded text
    log = _launched_log(tmp_path, [LAUNCHED, LAUNCHED])
    world = _world(tmp_path, log=log)
    world["reload_text"] = LAUNCHED
    result = _judge("reload", log, "", world)
    assert result["ok"] is False and "no plugin update" in result["text"], result
    # the update landed and the reload ran it: the row passes
    log = _launched_log(tmp_path, [stale, LAUNCHED])
    world = _world(tmp_path, log=log)
    world["reload_text"] = LAUNCHED
    assert _judge("reload", log, "", world)["ok"] is True
    # the launch ran the stale text: the row fails
    log = _launched_log(tmp_path, [stale, stale])
    world = _world(tmp_path, log=log)
    world["reload_text"] = LAUNCHED
    result = _judge("reload", log, "", world)
    assert result["ok"] is False and "stale" in result["text"], result


def _answered(tmp_path: Path, given: str, updated: str) -> list[dict]:
    """The W-style log: the PreToolUse payload the platform gave the gate
    and the PostToolUse payload of the call that ran -- the rewrite the
    gate gave, under the same tool_use_id (WR-origin-proof-7)."""
    payload = dict(json.loads(json.dumps(_payloads("launch")[1])))
    payload["tool_input"] = {"command": given, "description": ""}
    payload["tool_use_id"] = "tool-ar1"
    log = tmp_path / "allow.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    post = dict(payload, hook_event_name="PostToolUse",
                tool_input={"command": updated, "description": ""})
    with open(log, "a", encoding="utf-8") as handle:
        handle.write(json.dumps({"payload": payload}) + "\n")
        handle.write(json.dumps({"payload": post}) + "\n")
    return [json.loads(one) for one in
            log.read_text(encoding="utf-8").splitlines()]


def test_allow_rewrite_on_the_fixture(tmp_path):
    """Item 38 (WR-origin-proof-7): the command the step's PostToolUse
    payload names -- what ran -- is the rewrite of the plain command the
    PreToolUse payload carried, under the same tool_use_id; a call that
    ran unchanged, one whose rewrite carries no caller marker, and a
    PreToolUse with no PostToolUse beside it, fail."""
    log = _answered(tmp_path, "vsdd status", "VSDD_SESSION_ID=s-1 vsdd status")
    assert _judge("allow_rewrite", log, "", _world(tmp_path, log=log))["ok"]
    # the answer rewrote nothing: the row fails
    log = _answered(tmp_path, "vsdd status", "vsdd status")
    result = _judge("allow_rewrite", log, "", _world(tmp_path, log=log))
    assert result["ok"] is False, result
    # a different rewrite, no caller marker in it: the row fails
    log = _answered(tmp_path, "vsdd status", "SESSION_ID=s-1 vsdd status")
    result = _judge("allow_rewrite", log, "", _world(tmp_path, log=log))
    assert result["ok"] is False, result
    # a marked command that ran UNCHANGED: the marker was the caller's,
    # the gate rewrote nothing -- the row fails, and the failing text
    # names the plain command (widen-origin-proof-r2-C1-1)
    log = _answered(tmp_path, "VSDD_CALLER=k vsdd status", "VSDD_CALLER=k vsdd status")
    result = _judge("allow_rewrite", log, "", _world(tmp_path, log=log))
    assert result["ok"] is False, result
    assert "'VSDD_CALLER=k vsdd status'" in result["text"], result
    # no PostToolUse beside the step payload: not measurable
    payload = dict(json.loads(json.dumps(_payloads("launch")[1])))
    payload["tool_input"] = {"command": "vsdd status", "description": ""}
    empty = tmp_path / "empty.log"
    with open(empty, "a", encoding="utf-8") as handle:
        handle.write(json.dumps({"payload": payload}) + "\n")
    log = [json.loads(one) for one in empty.read_text(encoding="utf-8").splitlines()]
    result = _judge("allow_rewrite", log, "", _world(tmp_path, log=log))
    assert result["ok"] is False and "not measurable" in result["text"], result


def _named_plugin(tmp_path: Path, text: str = LAUNCHED) -> Path:
    """The plugin root the payload's named file resolves against: its
    ``workflows/named.js`` holds the launched text."""
    plugin = tmp_path / "ofacts-root"
    (plugin / "workflows").mkdir(parents=True, exist_ok=True)
    (plugin / "workflows" / "named.js").write_text(text, encoding="utf-8")
    return plugin


# ------------------------------------------ failing, without evidence, breaks


def test_each_fact_fails_on_a_failing_fixture(tmp_path):
    """Per row, one world that fails it alone: the judge reads the row's
    sentence, not merely the presence of a log line."""
    project = tmp_path / "proj"
    plugin = _named_plugin(tmp_path, LAUNCHED)
    # launch_text: the named file's text is not the payload's text.
    other = _named_plugin(tmp_path, "export const meta = {name: 'named'}\n"
                                    "// other words entirely\n")
    log = _logged(tmp_path, [_substituted(one, tmp_path, project)
                             for one in _payloads("launch")], plugin=other)
    assert _judge("launch_text", log, "", _world(tmp_path, log=log))["ok"] is False
    # launch_payload: no runId in the response.
    payload = dict(json.loads(json.dumps(_payloads("launch")[0])))
    payload["tool_response"] = {}
    log = _logged(tmp_path, [_substituted(payload, tmp_path, project)], plugin=plugin)
    assert _judge("launch_payload", log, "", _world(tmp_path, log=log))["ok"] is False
    # step_identity: two run directories hold the step's transcript --
    # several_ties (WR-origin-proof-7: the directories the log computed,
    # by the rule of ties(), exactly one).
    two_dirs = dict(json.loads(json.dumps(_payloads("launch")[1])))
    home_two = tmp_path / "home-two"
    for run in ("wf_a", "wf_b"):
        tie = home_two / "t" / "subagents" / "workflows" / run
        tie.mkdir(parents=True)
        (tie / "agent-si1.jsonl").touch()
    two_dirs["transcript_path"] = str(home_two / "t.jsonl")
    log = _logged(tmp_path, [_substituted(two_dirs, tmp_path, project)], plugin=plugin)
    computed = [one["computed"] for one in log if one.get("computed")]
    assert len([one for one in computed[0]["transcript_dirs"]
                if one.rsplit("/", 1)[-1].startswith("wf_")]) == 2, computed[0]
    result = _judge("step_identity", log, "", _world(tmp_path, log=log))
    assert result["ok"] is False, result
    # step_identity moved: one run directory stands and none of them holds
    # the step's transcript -- the judge fails, where the old inversion
    # passed it (WR-origin-proof-7).
    moved = dict(json.loads(json.dumps(_payloads("launch")[1])))
    moved_home = tmp_path / "home-moved"
    (moved_home / "t" / "subagents" / "workflows" / "wf_a").mkdir(parents=True)
    moved["transcript_path"] = str(moved_home / "t.jsonl")
    log = _logged(tmp_path, [_substituted(moved, tmp_path, project)], plugin=plugin)
    computed = [one["computed"] for one in log if one.get("computed")]
    assert computed[0]["transcript_dirs"] == [], computed[0]
    result = _judge("step_identity", log, "", _world(tmp_path, log=log))
    assert result["ok"] is False, result
    # saved_copy: nothing on disk by the first step call.
    log = _logged(tmp_path, [_substituted(one, tmp_path, project)
                             for one in _payloads("launch")], plugin=plugin)
    assert _judge("saved_copy", log, str(tmp_path / "empty-folder"),
                  _world(tmp_path, log=log))["ok"] is False
    # mixed_keys: the record's script is not the payload's text.
    folder = tmp_path / "mixed"
    (folder / "workflows").mkdir(parents=True)
    record = {"runId": "wf_fix1", "script": "export const meta = {name: 'named'}\n// other\n",
              "status": "completed"}
    (folder / "workflows" / "wf_fix1.json").write_text(json.dumps(record),
                                                       encoding="utf-8")
    full_log = _logged(tmp_path, [_substituted(one, tmp_path, project)
                                  for one in _payloads("launch")], plugin=plugin)
    result = _judge("mixed_keys", full_log, str(folder), _world(tmp_path, log=full_log))
    assert result["ok"] is False and "record's script" in result["text"], result
    # resume_keeps: a launch with no resume payload — not measurable
    rk_log = _logged(tmp_path, [_substituted(one, tmp_path, project)
                                for one in _payloads("launch")[:1]], plugin=plugin)
    result = _judge("resume_keeps", rk_log, "", _world(tmp_path, log=rk_log))
    assert result["ok"] is False and "not measurable" in result["text"], result
    # session_resume: the resumed session's id moved (WR-origin-proof-7).
    moved = dict(json.loads(json.dumps(_payloads("resume")[-1])))
    moved["session_id"] = "ofix-a-later-session"
    resume_log = _logged(tmp_path, [_substituted(one, tmp_path, project)
                                    for one in _payloads("resume")[:1]] +
                         [_substituted(moved, tmp_path, project)], plugin=plugin)
    result = _judge("session_resume", resume_log, "", _world(tmp_path, log=resume_log))
    assert result["ok"] is False, result
    # records_off: the row's flag unplayed, the session unmeasured.
    assert _judge("records_off", [], "", _world(tmp_path, log=[]))["ok"] is False
    # child_run: a record of the child's own run is on disk (the parent's
    # is wf_fix1; the child's is not), in the session folder the payload
    # names -- the session's own workflows/ is where the platform keeps
    # the records (ORCH-2334).
    payloads = [_substituted(one, tmp_path, project) for one in _payloads("launch")]
    child_folder = Path(payloads[0]["transcript_path"]).with_suffix("")
    (child_folder / "workflows").mkdir(parents=True, exist_ok=True)
    (child_folder / "workflows" / "wf_cr_inner.json").write_text("{}", encoding="utf-8")
    child_log = _logged(tmp_path, payloads)
    result = _judge("child_run", child_log, "", _world(tmp_path, log=child_log))
    assert result["ok"] is False, result
    # killed: a run record survived the kill.
    survivor = tmp_path / "survivor"
    (survivor / "workflows").mkdir(parents=True)
    (survivor / "workflows" / "wf_ki.json").write_text("{}", encoding="utf-8")
    result = _judge("killed", [], str(survivor), _world(tmp_path, log=[]))
    assert result["ok"] is False, result
    # agent_dispatch moved: the dispatch's transcript stands BOTH beside
    # the run directories and under one (WR-origin-proof-7 (2); the break
    # PF-DISPATCH-MOVED drops the moved clause).
    both_home = tmp_path / "home-both"
    both_session = both_home / "t"
    (both_session / "subagents" / "workflows" / "wf_a").mkdir(parents=True)
    (both_session / "subagents" / "agent-ad9.jsonl").touch()
    (both_session / "subagents" / "workflows" / "wf_a" / "agent-ad9.jsonl").touch()
    both_payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash",
                    "transcript_path": str(both_home / "t.jsonl"),
                    "session_id": "t", "agent_id": "ad9",
                    "tool_input": {"command": "echo dispatched"}}
    both_log = _logged(tmp_path, [both_payload])
    result = _judge("agent_dispatch", both_log, "", _world(tmp_path, log=both_log))
    assert result["ok"] is False, result


def test_each_fact_not_measurable_on_no_log_line(tmp_path):
    """The one failure a broken judge papers over: with an empty log, no
    fact passes silently -- each answers not measurable (the tautology of
    WR-origin-proof-7 fixed: the text is named, never merely present)."""
    for name in facts_mod.fact_ids():
        log = _logged(tmp_path, [])
        world = _world(tmp_path, log=log)
        result = _judge(name, log, world["folder"], world)
        assert result["ok"] is False, (name, result)
        assert "not measurable" in result["text"], (name, result)


def test_log_py_on_each_payload_of_the_plugin(tmp_path):
    """The real ``log.py`` answers every payload the acts make, never
    raising, and each line carries the computed block."""
    payloads = _payloads("launch") + _payloads("resume")
    entries = _logged(tmp_path, [_substituted(one, tmp_path, tmp_path / "proj")
                                 for one in payloads])
    assert len(entries) == len(payloads)
    for entry in entries:
        assert set(entry) == {"payload", "computed"}
        computed = entry["computed"]
        for key in ("digest", "length", "above_ascii", "transcript_dirs",
                    "copies", "records"):
            assert key in computed, key


def test_the_fact_table_carries_the_thirteen_ids_and_the_flag():
    import tomllib

    table = tomllib.loads(
        (NEXT / "tests" / "conformance" / "origin-facts.toml").read_text(encoding="utf-8"))
    ids = [row["id"] for row in table["fact"]]
    assert ids == list(facts_mod.fact_ids())
    for row in table["fact"]:
        assert row["plugin"] in ("ofacts", "factory")
        assert row["judge"].startswith("facts:")
        # The judge string names a function this module's factory holds.
        assert hasattr(facts_mod, row["judge"][len("facts:"):])
    # F10's flag's one home is the table (WR-origin-proof-12): no Python
    # file of the package spells it.
    flagged = [row for row in table["fact"] if "flag" in row]
    assert [one["id"] for one in flagged] == ["records_off"]
    assert flagged[0]["flag"] == "--no-session-persistence"
    for path in (NEXT / "tests" / "e2e").rglob("*.py"):
        assert "--no-session-persistence" not in path.read_text(encoding="utf-8"), path


def test_the_judge_is_read_from_the_row_not_a_second_table():
    """``facts.judge_of`` reads the row's judge string; a tampered judge
    string is loud, never a second table consulted."""
    import tomllib

    assert facts_mod.judge_of("launch_text").__name__ == "_judge_launch_text"
    table = tomllib.loads(
        (NEXT / "tests" / "conformance" / "origin-facts.toml").read_text(encoding="utf-8"))
    for row in table["fact"]:
        assert facts_mod.judge_of(row["id"]) is not None


def test_one_fact_through_the_command(tmp_path, plain_dir, monkeypatch):
    """``pf::each`` through ``C facts`` (WR-origin-proof-1): the runner, the
    measure and the judge in one command; the session's variables ride
    ``plan_env``, the ``--within`` cap reaches the session (a spy reads the
    timeout it was stored with, WR-origin-proof-1), and the ``--dir`` is a
    plain one (WR-origin-proof-14)."""
    stub = tmp_path / "bin" / "world"
    stub.parent.mkdir(parents=True, exist_ok=True)
    stub.write_text("#!/bin/sh\nexec "
                    f'"{sys.executable}" -B "{WORLD}" "$@"\n')
    stub.chmod(0o755)
    from tests.e2e.origin import run as cli

    seen: dict = {}
    original = facts_mod.sess_headless

    def spy(probe, run_dir, options):
        seen["timeout"] = options.get("timeout_seconds")
        return original(probe, run_dir, options)

    monkeypatch.setattr(facts_mod, "sess_headless", spy)
    code = cli.main([
        "facts", "launch_text", "--dir", str(plain_dir / "facts"),
        "--claude", str(stub),
        "--claude-home", str(tmp_path / "home"),
        "--within", "10",
    ])
    stored = json.loads((plain_dir / "facts" / "launch_text.1" / "attempt-1"
                         / "command.json").read_text(encoding="utf-8"))
    assert stored["argv"], stored
    assert code == 0, (tmp_path / "facts" / "report.json").read_text(encoding="utf-8")[:400]
    report = json.loads((plain_dir / "facts" / "report.json").read_text(encoding="utf-8"))
    assert report["ok"] is True and report["items"][0]["ok"] is True
    # --within 10: the fact's five-minute own cap bounded by the command's
    # share (RP 2.6: (10 - 2) // 2 = 4), 240 seconds, never the 300 default.
    assert seen["timeout"] == 240.0, seen


def _fact_message(name: str, report: dict) -> str:
    """A failed fact's message as ONE STRING that holds the failed try's
    checks and cause whole (ORCH-2296): the test runner cuts a message
    that is no string -- the tuple this call replaced -- at 240
    characters, and the cut log hid the judge's sentence."""
    parts = [f"the fact {name} failed"]
    for item in report.get("items") or []:
        for try_row in item.get("tries") or []:
            parts.append("try {d} cause {c!r} checks {k}".format(
                d=try_row.get("dir", ""), c=try_row.get("cause", ""),
                k=json.dumps(try_row.get("checks") or [], ensure_ascii=False)))
    return "; ".join(parts)


def test_every_fact_through_the_command(tmp_path, plain_dir):
    """Every FT row through ``C facts`` on the scripted world
    (WR-origin-proof-1): the command plays the row's own prompt and plugin,
    the log is what ofacts wrote, and every row passes. Reload needs tmux;
    where the machine has none it is named and skipped. A failure's
    message is a string holding the failed try's checks and cause whole
    (ORCH-2296), never the 240-character cut of a tuple."""
    from tests.e2e.origin import run as cli

    for name in facts_mod.fact_ids():
        if name == "reload" and shutil.which("tmux") is None:
            pytest.skip("tmux absent: the reload fact is played on the runner")
        directory = plain_dir / name
        code = cli.main([
            "facts", name, "--dir", str(directory),
            "--claude", str(WORLD),
            "--claude-home", str(tmp_path / f"home-{name}"),
            "--within", "10",
        ])
        report_path = directory / "report.json"
        assert report_path.is_file(), (name, "no report")
        report = json.loads(report_path.read_text(encoding="utf-8"))
        assert code == 0 and report["ok"] is True, _fact_message(name, report)


def test_child_run_through_a_dir_named_for_the_mechanism(tmp_path, plain_dir):
    """ORCH-2334, red first through the command: the child_run fact plays
    in a ``--dir`` whose name holds the mechanism's letters
    (``forced-wf_x``, the confirmer's name) and passes -- the run records
    are read from the session's own folder, not by the letters of the
    folder's path. Measured on the round's mark c236e3d9 with the row
    CFP466-SUBSTRING-MATCH laid by hand, before the cure of
    co-final-product-466-C1-1 was built: the fact answered exit 1 on both
    tries here, the judge naming the world's own
    ``session-process.json``, while the same play in a folder whose name
    holds no ``wf_`` passed under that row. Behind the cure the row is
    red through the command in every folder, the plain one too: the
    judge then reads the step's transcript in the parent's run
    directory, a name that holds no run id."""
    from tests.e2e.origin import run as cli

    directory = plain_dir / "forced-wf_x"
    code = cli.main([
        "facts", "child_run", "--dir", str(directory),
        "--claude", str(WORLD),
        "--claude-home", str(tmp_path / "home-forced-wf"),
        "--within", "10",
    ])
    report = json.loads((directory / "report.json").read_text(encoding="utf-8"))
    assert code == 0 and report["ok"] is True, _fact_message("child_run", report)


def test_killed_fact_names_both_stages_through_the_command(tmp_path, plain_dir):
    """WR-origin-proof-7 (4), ``pf`` through ``C facts killed`` on the
    scripted world: the row's two sessions each carry a watch stage --
    ``found`` names SIGTERM with the pid of attempt-1 and SIGKILL with
    the pid of attempt-2, and the row passes. Each stage waited for a
    step of its own session: the log holds a slow-step PreToolUse of
    agent ki1 before the SIGTERM and one of agent ki2 before the SIGKILL,
    and the second session's launch is logged before its kill
    (widen-origin-proof-r2-C2-1). The second session is a fresh one: its
    argv carries no --resume. Keyed on the exact text (PF-KILLED-EXACT-
    TEXT) or run as one session (PF-KILLED-ONE-SESSION), the second stage
    is never reached and the row fails."""
    from tests.e2e.origin import run as cli

    directory = plain_dir / "killed"
    code = cli.main([
        "facts", "killed", "--dir", str(directory),
        "--claude", str(WORLD),
        "--claude-home", str(tmp_path / "home-killed"),
        "--within", "30",
    ])
    report = json.loads((directory / "report.json").read_text(encoding="utf-8"))
    assert code == 0 and report["ok"] is True, report
    found = report["items"][0]["tries"][-1]["checks"][0]["text"]
    assert "SIGTERM" in found and "attempt-1" in found, found
    assert "SIGKILL" in found and "attempt-2" in found, found
    # each stage ended a session that was in a step of its own: both
    # launches and both slow steps stand in the log, ki1's before ki2's,
    # and the second session's launch before its step
    run_dir = Path(report["items"][0]["tries"][-1]["dir"])
    entries = [json.loads(one) for one in
               (run_dir / "ofacts.log").read_text(encoding="utf-8").splitlines()
               if one.strip()]

    def slow_indexes(agent: str) -> list[int]:
        return [index for index, one in enumerate(entries)
                if (one.get("payload") or {}).get("hook_event_name") == "PreToolUse"
                and (one.get("payload") or {}).get("tool_name") == "Bash"
                and (one.get("payload") or {}).get("agent_id") == agent]

    launch_indexes = [index for index, one in enumerate(entries)
                      if (one.get("payload") or {}).get("hook_event_name") == "PostToolUse"
                      and (one.get("payload") or {}).get("tool_name") == "Workflow"]
    slow_ki1, slow_ki2 = slow_indexes("ki1"), slow_indexes("ki2")
    assert slow_ki1 and slow_ki2, entries
    assert slow_ki1[-1] < slow_ki2[0], entries
    assert len(launch_indexes) >= 2 and launch_indexes[1] < slow_ki2[0], entries
    # the second session is a fresh one: no --resume, no empty id
    argv = json.loads((run_dir / "attempt-2" / "command.json").read_text(
        encoding="utf-8"))["argv"]
    assert "--resume" not in argv, argv
    # neither stage waited out its sleep: both sessions were ended mid-step
    walls = report["items"][0]["tries"][-1]["session_walls"]
    assert len(walls) == 2 and all(one < 29.0 for one in walls), walls


def test_records_off_through_the_command(tmp_path, plain_dir):
    """WR-origin-proof-C2-3, through the command: the records_off fact
    plays green -- W's own process reads the product's variable name (the
    break PF-SKIP-NAME reads a wrong name and the session keeps its
    records, the refusal never names the cause, and the command exits 1)."""
    from tests.e2e.origin import run as cli

    directory = plain_dir / "records-off"
    code = cli.main([
        "facts", "records_off", "--dir", str(directory),
        "--claude", str(WORLD),
        "--claude-home", str(tmp_path / "home-records"),
        "--within", "30",
    ])
    report = json.loads((directory / "report.json").read_text(encoding="utf-8"))
    assert code == 0 and report["ok"] is True, report


def test_session_resume_argv_carries_the_first_sessions_id(tmp_path, plain_dir):
    """widen-origin-proof-r3-C1-1: through ``C facts session_resume`` on
    the scripted world, attempt-2's argv carries ``--resume`` followed by
    attempt-1's NON-EMPTY session id as run.json records it, and
    attempt-1's argv carries no --resume: the second session is the
    first's resume because the row asks for it -- ``resume = true``, the
    key the break PF-RESUME-KEY-DROPPED removes; without it no --resume
    rides and this test fails."""
    from tests.e2e.origin import run as cli

    directory = plain_dir / "session-resume-argv"
    code = cli.main([
        "facts", "session_resume", "--dir", str(directory),
        "--claude", str(WORLD),
        "--claude-home", str(tmp_path / "home-sr-argv"),
        "--within", "10",
    ])
    report = json.loads((directory / "report.json").read_text(encoding="utf-8"))
    assert code == 0 and report["ok"] is True, report
    run_dir = Path(report["items"][0]["tries"][-1]["dir"])
    run = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    first_sid = run["attempts"][0]["session_id"]
    assert first_sid, run["attempts"]
    first_argv = json.loads((run_dir / "attempt-1" / "command.json").read_text(
        encoding="utf-8"))["argv"]
    second_argv = json.loads((run_dir / "attempt-2" / "command.json").read_text(
        encoding="utf-8"))["argv"]
    assert "--resume" not in first_argv, first_argv
    assert second_argv[second_argv.index("--resume") + 1] == first_sid, (
        second_argv, first_sid)


def test_session_resume_with_no_id_plays_no_second_session(tmp_path, plain_dir,
                                                           monkeypatch):
    """widen-origin-proof-r2-C2-1: with attempt-1's session id empty, ``C
    facts session_resume`` reads ``not measurable: no session id to
    resume`` -- ok false, and NO second session is played: measure's loop
    stops, and the judge answers measure's own ``found`` (the check's
    text is measure's words, never another branch's). Staged two ways,
    ``pf`` through the command on W: (a) attempt-1 logs nothing, (b)
    attempt-1 plays and only its id is cleared. The judge's read of
    ``found`` dropped (PF-RESUME-FOUND-DROPPED), another text stands; the
    loop's stop dropped (PF-RESUME-STOP-DROPPED), a second session plays."""
    from tests.e2e.origin import run as cli
    from tests.e2e.probe import Attempt

    original = facts_mod.sess_headless

    def bare(probe, run_dir, options):
        del probe, options
        return Attempt(n=1, directory=run_dir, result={"session_id": ""},
                       exit_code=0, killed=False, session_id="")

    def cleared(probe, run_dir, options):
        attempt = original(probe, run_dir, options)
        attempt.session_id = ""  # the result printed no id
        return attempt

    for label, stub in (("bare", bare), ("cleared", cleared)):
        plays: list = []

        def driver(probe, run_dir, options, stub=stub, plays=plays):
            plays.append(run_dir)
            return stub(probe, run_dir, options)

        monkeypatch.setattr(facts_mod, "sess_headless", driver)
        directory = plain_dir / f"sr-no-id-{label}"
        code = cli.main([
            "facts", "session_resume", "--dir", str(directory),
            "--claude", str(WORLD),
            "--claude-home", str(tmp_path / f"home-sr-{label}"),
            "--within", "10",
        ])
        report = json.loads((directory / "report.json").read_text(encoding="utf-8"))
        assert code == 1 and report["ok"] is False, report
        tries = report["items"][0]["tries"]
        assert len(plays) == len(tries) == 2, (plays, tries)  # a try, one session
        for one in tries:
            assert one["sessions"] == 1, one  # no attempt-2
            check = one["checks"][0]
            assert check["ok"] is False, one
            assert check["text"] == "not measurable: no session id to resume", one


def test_the_world_reads_the_product_skip_variable_in_its_own_process():
    """WR-origin-proof-C2-3: W's own process reads the variable's name
    from the product -- a fresh interpreter, no PYTHONPATH, imports the
    world module and gets the product's spelling back (the sys.path fix
    reverted, the import is a loud failure and this subprocess fails)."""
    code = (f"import sys; sys.path.insert(0, {str(NEXT)!r}); "
            "from tests.unit.origin_proof_world import _skip_name; "
            "print(_skip_name())")
    done = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True,
                          text=True, cwd=str(NEXT), env={"PATH": "/usr/bin:/bin"})
    assert done.returncode == 0, done.stderr
    from vsdd.hooks import workflow_manifest as wm

    assert done.stdout.strip() == wm.SKIP_VARIABLE, done.stdout


def test_each_rows_prompt_names_its_act_and_plugin(tmp_path):
    """WR-origin-proof-C1-2: every row's prompt is its own, and names the
    act the fact is -- every word of the id stands in the prompt, and the
    workflow or agent the row's act calls is named by its words; and
    ``prepare`` loads the row's plugin, ``ofacts`` as a copy and
    ``factory`` as the shipped tree, with ofacts' log hook beside it."""
    class Args:
        claude = ""
        claude_home = ""

    for name in facts_mod.fact_ids():
        prompt = facts_mod.row(name).get("prompt") or ""
        assert prompt, name
        for word in name.split("_"):
            assert word in prompt.lower(), (name, word, prompt)
        for called in _act_names(name):
            assert called in prompt, (name, called, prompt)
        if name == "session_resume":
            assert facts_mod.row(name)["sessions"] == 2, name
        # a row whose acts take a step of a run names the workflow its
        # acts launch, and no act takes a step of a run its acts never
        # launched (WR-origin-proof-C1-2): the step's evidence is the run
        # the row itself opened.
        groups = facts_mod.ACTS.get(name) or []
        launched = {str(act["launch"].get("run") or "")
                    for group in groups for act in group if "launch" in act}
        for group in groups:
            for act in group:
                if "step" not in act:
                    continue
                run = str(act["step"].get("run") or "")
                assert not run or run in launched, (name, run, launched)
        # every row whose acts launch the shipped workflow and take a
        # clerk step carries the counting question in its prompt
        # (WR-origin-proof-C1-2: a real session that does what the prompt
        # asks logs the step's payload, the fact is measurable).
        from tests.e2e.origin import legs as legs_mod

        launches_spike = any("launch" in act
                             and act["launch"].get("name") == legs_mod.SPIKE
                             for group in groups for act in group)
        clerk_step = any("step" in act
                         and act["step"].get("agent_type") == "vsdd-factory:clerk"
                         for group in groups for act in group)
        if launches_spike and clerk_step:
            assert legs_mod.QUESTION in prompt, (name, prompt)
    run = tmp_path / "prep"
    world = facts_mod.prepare("launch_text", run, Args())
    assert world["plugin"].endswith("ofacts"), world
    assert not world.get("hooks_plugin"), world
    # The factory rows run a copy of the shipped plugin under the run's
    # world, never the shipped tree itself: the reload fact's update is
    # written under the run (5.3, WR-origin-proof-C1-2). Ofacts' log hook
    # is prepared beside it, so the platform's own hook calls write the
    # log on a real session.
    world = facts_mod.prepare("allow_rewrite", run, Args())
    assert world["plugin"].endswith("/factory"), world
    assert world["plugin"] != str(facts_mod.FACTORY), world
    assert (Path(world["plugin"]) / "workflows" / "spike.js").is_file(), world
    assert world["hooks_plugin"].endswith("/ofacts"), world
    assert (Path(world["hooks_plugin"]) / "hooks" / "log.py").is_file(), world
    world = facts_mod.prepare("records_off", run, Args())
    assert world["plugin"].endswith("/factory"), world
    assert world["plugin"] != str(facts_mod.FACTORY), world
    assert Path(world["hooks_plugin"]).is_dir(), world


def _act_names(name: str) -> set[str]:
    """The workflows and agents the row's acts call by name
    (WR-origin-proof-C1-2): a launch by name, a step's agent type."""
    seen: set[str] = set()
    for group in facts_mod.ACTS.get(name) or []:
        for act in group:
            if "launch" in act and act["launch"].get("name"):
                seen.add(str(act["launch"]["name"]))
            if "step" in act and act["step"].get("agent_type"):
                seen.add(str(act["step"]["agent_type"]))
    return seen


def test_the_plugin_source_rides_the_session(tmp_path):
    """The break ``PF-PLUGIN-SOURCE`` drops ``measure``'s plugin source: the
    shipped plugin loads, nothing lands in the log, and the judge answers
    not measurable -- which is what the dropping costs (WR-origin-proof-1)."""

    class Args:
        claude = str(WORLD)
        claude_home = str(tmp_path / "home")

    world = facts_mod.prepare("launch_text", tmp_path / "run", Args())
    # What a dropped plugin_source resolves to: the driver's default, the
    # shipped plugin, whose hooks log nowhere the fact reads.
    world["plugin"] = str(PLUGIN)
    outcome = facts_mod.measure("launch_text", tmp_path / "run", world, Args())
    log = facts_mod.read_log(world)
    result = facts_mod.judge_of("launch_text")(log, world.get("folder", ""), world)
    assert outcome is not None
    assert result["ok"] is False and "not measurable" in result["text"], result


WORLD = NEXT / "tests" / "unit" / "origin_proof_world.py"
PLUGIN = NEXT / "plugins" / "vsdd-factory"
