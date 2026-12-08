"""The preview command against the real app (plan preview.md tests 7 to 19).

Every test runs the shipped ``preview.mjs`` with node under a scratch
world built by ``test_preview_support.PreviewEnv``: project, TMPDIR, HOME,
data directory and a stand-in npm. Waits are the plan's bounds; none passes
by a fixed sleep.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

from tests.unit.test_preview_support import (
    APP,
    NODE,
    PLUGIN,
    PREVIEW,
    SERVER,
    IdentityServer,
    PreviewEnv,
    WsClient,
    wait_until,
)

TWELVE_KEYS = {
    "ok",
    "command",
    "status",
    "message",
    "url",
    "pid",
    "project",
    "session_dir",
    "screen_dir",
    "events_file",
    "viewer",
    "viewer_reason",
}


@pytest.fixture(autouse=True)
def every_env():
    """Each test ends its servers: every env built under the test runs a
    best-effort stop at teardown (plan section 7, "Environment")."""
    built = []
    original = PreviewEnv.build.__func__

    def tracking(cls, *args, **kwargs):
        env = original(cls, *args, **kwargs)
        built.append(env)
        return env

    PreviewEnv.build = classmethod(tracking)
    yield
    PreviewEnv.build = classmethod(original)
    for env in reversed(built):
        try:
            env.run("stop", timeout=60)
        except Exception:  # noqa: BLE001 -- teardown is best effort
            pass


def skill_commands() -> list[str]:
    """The fenced block of SKILL.md, one command a line."""
    text = (PLUGIN / "skills" / "preview" / "SKILL.md").read_text(encoding="utf8")
    blocks = re.findall(r"```bash\n(.*?)```", text, flags=re.DOTALL)
    assert len(blocks) == 1, "SKILL.md holds exactly one fenced block"
    return [line for line in blocks[0].strip().split("\n") if line.strip()]


def run_filled(line: str, env: PreviewEnv, timeout: float = 120.0):
    """One SKILL.md line with the skill's variables filled in."""
    filled = (
        line.replace("${CLAUDE_PLUGIN_ROOT}", str(PLUGIN))
        .replace("${CLAUDE_PLUGIN_DATA}", str(env.datadir))
        .replace('"$(pwd)"', f'"{env.project}"')
    )
    return subprocess.run(
        shlex.split(filled),
        cwd=env.project,
        env=env.child_env(),
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def start_from_skill(env: PreviewEnv):
    """Run SKILL.md's own start line, variables filled in."""
    lines = skill_commands()
    start_line = next(line for line in lines if " start " in line)
    return run_filled(start_line, env)


def test_commands(tmp_path: Path):
    """W1, W7 from SKILL.md's own lines; the rows of 3.2; 5.1 rows 2, 4, 6."""
    env = PreviewEnv.build(tmp_path)
    # W1: started, one JSON object, the twelve keys, exit 0.
    started = env.one_json(start_from_skill(env))
    assert started["ok"] is True and started["status"] == "started"
    assert set(started) == TWELVE_KEYS
    assert started["command"] == "start"
    assert started["url"] is not None and started["pid"] is not None
    assert started["viewer"] == "installed" and started["viewer_reason"] is None
    assert started["project"] == str(env.project)
    assert started["screen_dir"] == str(env.session_dir() / "content")

    # W7: status answers running; stop then not_running.
    running = env.one_json(env.run("status"))
    assert running["status"] == "running" and running["pid"] == started["pid"]
    assert running["viewer"] is None and running["viewer_reason"] is None
    stopped = env.one_json(env.run("stop"))
    assert stopped["status"] == "stopped" and stopped["ok"] is True
    assert stopped["url"] is None and stopped["pid"] is None and stopped["viewer"] is None
    again = env.one_json(env.run("stop"))
    assert again["status"] == "not_running" and again["message"].startswith("No preview server")
    assert env.one_json(env.run("status"))["status"] == "not_running"

    # 5.1 row 2: --project not a directory: refused, naming it, exit 2.
    missing = env.run("status", "--project", str(env.root / "nope"))
    refused = env.one_json(missing)
    assert missing.returncode == 2
    assert refused["status"] == "refused" and refused["ok"] is False
    assert "nope" in refused["message"]
    assert all(refused[key] is None for key in ("url", "pid", "project", "viewer"))

    # 5.1 row 4: a directory of SD cannot be made: refused, the code in message.
    ro_env = PreviewEnv.build(tmp_path / "row4", project_name="row4-project")
    (tmp_path / "row4").mkdir(exist_ok=True)
    ro_env.tmpdir.chmod(0o555)
    try:
        proc = ro_env.run("start", timeout=60)
        refused_row4 = env.one_json(proc)
        assert proc.returncode == 2
        assert refused_row4["status"] == "refused"
        assert "the session directory cannot be made" in refused_row4["message"]
        assert "(" in refused_row4["message"]
    finally:
        ro_env.tmpdir.chmod(0o755)

    # 5.1 row 6: the server child dies: failed, the log's last line. The
    # record path is a directory, so the server crashes at startup, after
    # the spawn, before any record exists.
    env6 = PreviewEnv.build(tmp_path / "row6", project_name="row6-project")
    session = env6.session_dir()
    (session / "content").mkdir(parents=True, exist_ok=True)
    (session / "state").mkdir(parents=True, exist_ok=True)
    (session / "state" / "server.json").mkdir(exist_ok=True)
    base6 = env6.tmpdir_resolved() / f"vsdd-preview-{os.getuid()}"
    base6.chmod(0o700)
    proc6 = env6.run("start", timeout=120)
    failed = env6.one_json(proc6)
    assert proc6.returncode == 1
    assert failed["status"] == "failed" and failed["ok"] is False
    assert failed["message"], "the log's last line is the message"
    assert failed["url"] is None and failed["pid"] is None
    # The crash's Error line, and the log's path, are in the message.
    assert "Error" in failed["message"], failed["message"]
    assert f"the log: {env6.session_dir() / 'state' / 'server.log'}" in failed["message"]

    # 5.1 row 6, another error class: a crash by TypeError is the message's
    # detail too, never a Node version banner (WR-preview-16).
    stub6b = tmp_path / "row6" / "typeerror.cjs"
    stub6b.write_text(
        "if (String(process.argv[1]).endsWith('server.mjs')) {\n"
        "  throw new TypeError('the canvas exploded');\n"
        "}\n"
    )
    env6b = PreviewEnv.build(tmp_path / "row6-te", project_name="row6-te")
    proc6b = env6b.run("start", env_extra={"NODE_OPTIONS": f"--require {stub6b}"})
    failed6b = env6b.one_json(proc6b)
    assert proc6b.returncode == 1
    assert failed6b["status"] == "failed" and failed6b["ok"] is False
    assert "TypeError" in failed6b["message"], failed6b["message"]

    # Usage rows: --data without start; a bad verb; a bad option; an
    # empty --project.
    bad_data = env.run("status", "--data", str(env.datadir))
    assert env.one_json(bad_data)["status"] == "usage" and bad_data.returncode == 2
    bad_verb = env.run("restart")
    usage_bad = env.one_json(bad_verb)
    assert bad_verb.returncode == 2 and usage_bad["command"] is None
    bad_opt = env.run("start", "--foreground")
    usage_opt = env.one_json(bad_opt)
    assert bad_opt.returncode == 2 and usage_opt["status"] == "usage"
    assert usage_opt["command"] == "start", "a known verb is named in the usage"
    empty_project = env.run("start", "--project", "")
    usage_empty = env.one_json(empty_project)
    assert empty_project.returncode == 2 and usage_empty["status"] == "usage"


def test_node_floor(tmp_path: Path):
    """nodeOk: 19.9.0 no; 20.0.0 and 24.21.0 yes; x no."""
    script = tmp_path / "floor.mjs"
    script.write_text(
        "import { nodeOk } from "
        + json.dumps(str(Path(APP / "lib" / "rules.mjs")))
        + ";\n"
        + "const answers = ['19.9.0', '20.0.0', '24.21.0', 'x'].map(v => nodeOk(v));\n"
        + "console.log(JSON.stringify(answers));\n"
    )
    proc = subprocess.run([NODE, str(script)], capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0, proc.stderr
    assert json.loads(proc.stdout) == [False, True, True, False]


def test_unexpected_fault_is_a_trace(tmp_path: Path):
    """3.2 "Errors": a fault no try handles ends the process with Node's
    trace and exit 1 — the rethrow of the record's reader, injected here
    with a --require stub that makes it throw EIO (WR-preview-13)."""
    env = PreviewEnv.build(tmp_path)
    stub = tmp_path / "eio.cjs"
    stub.write_text(
        "const fs = require('node:fs');\n"
        "const original = fs.readFileSync;\n"
        "fs.readFileSync = function (path, ...rest) {\n"
        "  if (String(path).endsWith('server.json')) {\n"
        "    const error = new Error('input/output error');\n"
        "    error.code = 'EIO';\n"
        "    throw error;\n"
        "  }\n"
        "  return original.call(fs, path, ...rest);\n"
        "};\n"
    )
    proc = env.run("status", env_extra={"NODE_OPTIONS": f"--require {stub}"})
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert "input/output error" in proc.stderr, proc.stderr
    assert "\n    at " in proc.stderr, "the trace is on stderr"


def _start(env: PreviewEnv):
    proc = env.run("start", "--data", str(env.datadir))
    result = env.one_json(proc)
    assert proc.returncode == 0 and result["ok"] is True, result
    return result


def test_record(tmp_path: Path):
    """W2, W7, W9, 5.2: one server per project, outliving the call."""
    env = PreviewEnv.build(tmp_path)
    first = _start(env)

    # A second start spawns nothing and wipes nothing: the event lines a
    # live server holds survive it (W2; D6's emptying runs at the win).
    events_path = Path(first["session_dir"]) / "state" / "events.jsonl"
    clicker = WsClient(int(first["url"].rsplit(":", 1)[1]), screen="a.html")
    try:
        clicker.handshake_response()
        clicker.send_text(json.dumps({"type": "click", "choice": "w2-click"}))
        assert wait_until(lambda: events_path.exists() and '"w2-click"' in events_path.read_text(encoding='utf8') and events_path.read_text(encoding='utf8').endswith('\n'), 5)
    finally:
        clicker.close()
    second = _start(env)
    assert second["status"] == "already_running"
    assert second["pid"] == first["pid"]
    kept = events_path.read_text(encoding="utf8")
    assert any('"w2-click"' in line for line in kept.strip().split("\n") if line), kept

    # The second start spawned nothing: its log holds one server-started
    # line and no lost-race line (WR-preview-8). The command answers from
    # the record; only the server arbitrates a race.
    log_path = Path(first["session_dir"]) / "state" / "server.log"
    log_text = log_path.read_text(encoding="utf8") if log_path.exists() else ""
    assert "lost-race" not in log_text, log_text
    assert log_text.count("server-started") == 1, log_text

    # A server.mjs started by hand against the live one loses the record's
    # race and leaves at once: the event line survives and the record still
    # names the live server (WR-preview-11; the event file is emptied only
    # once the record is won).
    clicker2 = WsClient(int(first["url"].rsplit(":", 1)[1]), screen="a.html")
    try:
        clicker2.handshake_response()
        clicker2.send_text(json.dumps({"type": "click", "choice": "hand-start"}))
        assert wait_until(lambda: "hand-start" in events_path.read_text(encoding="utf8"), 5)
    finally:
        clicker2.close()
    stranger = subprocess.Popen(
        [NODE, str(SERVER), "--session", str(first["session_dir"]), "--project", str(env.project)],
        cwd=env.project,
        env=env.child_env(),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        assert wait_until(lambda: stranger.poll() is not None, 15), "the losing server exits"
    finally:
        if stranger.poll() is None:
            stranger.terminate()
            stranger.wait(timeout=10)
    kept2 = events_path.read_text(encoding="utf8")
    assert "hand-start" in kept2, "the losing server left the event line in place"
    record_now = json.loads(
        (Path(first["session_dir"]) / "state" / "server.json").read_text(encoding="utf8")
    )
    assert record_now["pid"] == first["pid"], "the record still names the live server"
    events_path.unlink()

    # W9: the command's process group signalled, the server still answers.
    probe_port = int(first["url"].rsplit(":", 1)[1])
    import http.client

    def server_answers() -> bool:
        try:
            connection = http.client.HTTPConnection("127.0.0.1", probe_port, timeout=2)
            connection.request("GET", "/__preview/screens")
            response = connection.getresponse()
            response.read()
            connection.close()
            return response.status == 200
        except OSError:
            return False

    assert server_answers()

    # W9's break, spelled out: a command of its own session, its whole
    # group signalled. The detached server is a group of its own and
    # answers still; a `detached: false` server dies here.
    env_g = PreviewEnv.build(tmp_path / "group", project_name="group-project")
    grouper = subprocess.Popen(
        [NODE, str(PREVIEW), "start", "--project", str(env_g.project), "--data", str(env_g.datadir)],
        cwd=env_g.project,
        env=env_g.child_env(),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    started_out, _ = grouper.communicate(timeout=120)
    started_g = json.loads(started_out.strip())
    assert started_g["status"] == "started", started_g
    port_g = int(started_g["url"].rsplit(":", 1)[1])
    try:
        os.killpg(grouper.pid, signal.SIGTERM)
    except ProcessLookupError:
        pass  # an empty group: nothing of the command's remains
    time.sleep(0.3)
    assert _port_open(port_g), "the detached server outlives its command's group"
    env_g.run("stop")

    # SIGKILL of the server: the record is stale, then a new pid appears.
    os.kill(first["pid"], signal.SIGKILL)
    assert wait_until(lambda: env.one_json(env.run("status"))["status"] == "not_running", 15)
    restarted = _start(env)
    assert restarted["pid"] != first["pid"]

    # Another token in the record: the running server leaves within 5 s.
    record_path = Path(restarted["session_dir"]) / "state" / "server.json"
    record = json.loads(record_path.read_text(encoding="utf8"))
    record["token"] = "0" * 32
    record_path.write_text(json.dumps(record), encoding="utf8")
    assert wait_until(lambda: not _port_open(record["port"]), 5)
    env.run("stop")  # clean the not-running state away

    # Two starts at once, five times: both ok, one address, one process.
    for _ in range(5):
        procs = [
            subprocess.Popen(
                [NODE, str(PREVIEW), "start", "--project", str(env.project)],
                cwd=env.project,
                env=env.child_env(),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            for _ in range(2)
        ]
        answers = [json.loads(proc.communicate(timeout=120)[0]) for proc in procs]
        assert all(answer["ok"] for answer in answers), answers
        assert answers[0]["pid"] == answers[1]["pid"]
        assert answers[0]["url"] == answers[1]["url"]
    env.run("stop")

    # The command killed as the record appears: the server finishes alone,
    # and the next start is already_running (5.2).
    env_k = PreviewEnv.build(tmp_path / "killed", project_name="killed-project")
    (tmp_path / "killed").mkdir(exist_ok=True)
    child = subprocess.Popen(
        [NODE, str(PREVIEW), "start", "--project", str(env_k.project)],
        cwd=env_k.project,
        env=env_k.child_env(),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    assert wait_until(
        lambda: (env_k.session_dir() / "state" / "server.json").exists(), 60
    )
    os.kill(child.pid, signal.SIGKILL)
    child.communicate(timeout=60)
    after = env_k.one_json(env_k.run("start"))
    assert after["status"] == "already_running"
    env_k.run("stop")


def _port_open(port: int) -> bool:
    import socket

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.4)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def test_stop_no_signal(tmp_path: Path):
    """D5: stop posts and waits; it signals no process (test 10)."""
    env = PreviewEnv.build(tmp_path)
    session = env.session_dir()
    state = session / "state"
    state.mkdir(parents=True, exist_ok=True)
    # The base the rig just made by hand is private: stop proves row 3.
    env.tmpdir_resolved().joinpath(f"vsdd-preview-{os.getuid()}").chmod(0o700)

    standin = IdentityServer(os.getpid(), "a" * 32).begin()
    try:
        record = {
            "pid": os.getpid(),  # a live process: this test
            "port": standin.port,
            "token": "a" * 32,
            "url": f"http://localhost:{standin.port}",
            "project": str(env.project),
        }
        (state / "server.json").write_text(json.dumps(record), encoding="utf8")
        started_at = time.monotonic()
        proc = env.run("stop", timeout=60)
        spent = time.monotonic() - started_at
        result = env.one_json(proc)
        assert proc.returncode == 1
        assert result["status"] == "failed"
        assert f"kill {os.getpid()}" in result["message"]
        assert spent >= 9, "stop waits the bound before giving up"
        # The stand-in is alive and its port is open: no signal was sent.
        assert _port_open(standin.port)
        assert standin.stop_posts >= 1
    finally:
        standin.cease()

    # A stand-in refusing identity: not_running, no POST of stop at all.
    refuser = IdentityServer(os.getpid(), "b" * 32, identity_status=403).begin()
    try:
        record = {
            "pid": os.getpid(),
            "port": refuser.port,
            "token": "b" * 32,
            "url": f"http://localhost:{refuser.port}",
            "project": str(env.project),
        }
        (state / "server.json").write_text(json.dumps(record), encoding="utf8")
        proc = env.run("stop", timeout=60)
        result = env.one_json(proc)
        assert result["status"] == "not_running"
        assert refuser.stop_posts == 0, "stop is not sent to a stranger"
    finally:
        refuser.cease()


def test_stop_remedy(tmp_path: Path):
    """W7: a stale record is not_running with M3, and start then works."""
    env = PreviewEnv.build(tmp_path)
    session = env.session_dir()
    state = session / "state"
    state.mkdir(parents=True, exist_ok=True)
    env.tmpdir_resolved().joinpath(f"vsdd-preview-{os.getuid()}").chmod(0o700)
    stale = {
        "pid": 4_000_000,  # beyond pid_max: dead by construction
        "port": 59999,
        "token": "c" * 32,
        "url": "http://localhost:59999",
        "project": str(env.project),
    }
    (state / "server.json").write_text(json.dumps(stale), encoding="utf8")
    result = env.one_json(env.run("stop"))
    assert result["status"] == "not_running"
    assert result["message"] == (
        f"No preview server is running for {env.project}. "
        "Start one with /vsdd-factory:preview start."
    )
    started = _start(env)
    assert started["status"] == "started"


def test_private_base(tmp_path: Path):
    """B4: the base must be this user's private directory — for start, and
    just as much for status and stop (WR-preview-14)."""
    env = PreviewEnv.build(tmp_path)
    base = env.tmpdir_resolved() / f"vsdd-preview-{os.getuid()}"

    base.mkdir(parents=True)
    base.chmod(0o755)
    try:
        proc = env.run("start")
        refused = env.one_json(proc)
        assert proc.returncode == 2 and refused["status"] == "refused"
        assert "not a private directory" in refused["message"]
        assert not any(base.iterdir()), "nothing is written inside a refused base"
        # M5's remedy: chmod 0700, then start works.
        base.chmod(0o700)
        started = env.one_json(env.run("start"))
        assert started["status"] == "started"
    finally:
        base.chmod(0o755)

    # stop and status prove the same base: against the open base both are
    # refused with M5; with the base private again both work, and the
    # running server is stopped cleanly.
    for verb in ("status", "stop"):
        open_answer = env.one_json(env.run(verb))
        assert open_answer["status"] == "refused", (verb, open_answer)
        assert "not a private directory" in open_answer["message"], open_answer
    base.chmod(0o700)
    assert env.one_json(env.run("status"))["status"] == "running"
    assert env.one_json(env.run("stop"))["status"] == "stopped"

    # A symlinked base is refused the same way, start, status and stop.
    env2 = PreviewEnv.build(tmp_path / "sym", project_name="sym-project")
    (tmp_path / "sym").mkdir(exist_ok=True)
    target = tmp_path / "sym" / "elsewhere"
    target.mkdir()
    base2 = env2.tmpdir_resolved() / f"vsdd-preview-{os.getuid()}"
    base2.symlink_to(target)
    for verb in ("start", "status", "stop"):
        proc2 = env2.run(verb)
        answer2 = env2.one_json(proc2)
        assert proc2.returncode == 2, (verb, answer2)
        assert answer2["status"] == "refused", (verb, answer2)
        assert "not a private directory" in answer2["message"], answer2


def test_temp_root(tmp_path: Path):
    """tempRoot matches the hook runner's Python spelling (D3, W8)."""
    work = tmp_path / "roots"
    work.mkdir()
    a_dir = work / "a"
    b_dir = work / "b"
    c_dir = work / "c"
    for directory in (a_dir, b_dir, c_dir):
        directory.mkdir()
    # Five environments by hand: TMPDIR; TEMP only; TMP only; TEMP and TMP
    # differing; none.
    cases = [
        {"TMPDIR": str(a_dir), "TEMP": "", "TMP": ""},
        {"TMPDIR": "", "TEMP": str(b_dir), "TMP": ""},
        {"TMPDIR": "", "TEMP": "", "TMP": str(c_dir)},
        {"TMPDIR": "", "TEMP": str(b_dir), "TMP": str(c_dir)},
        {"TMPDIR": "", "TEMP": "", "TMP": ""},
    ]
    probe = tmp_path / "roots.mjs"
    probe.write_text(
        "import { tempRoot } from " + json.dumps(str(APP / "lib" / "paths.mjs")) + ";\n"
        "console.log(tempRoot());\n"
    )
    # What the test checks is the hook runner's verdict: the root the Node
    # probe answers must land in the runner's class tmp — checked through
    # classes_of, the runner's own public predicate, never through another
    # module's private name (WR-preview-15).
    pyprobe = (
        "import os, sys\n"
        "sys.path.insert(0, " + json.dumps(str(PLUGIN / "py")) + ")\n"
        "from vsdd.hooks.paths import classes_of\n"
        "print('tmp' in classes_of(os.path.join(sys.argv[1], 'x'), None))\n"
    )
    for index, case in enumerate(cases):
        env_python = {**os.environ, **case}
        node_out = subprocess.run(
            [NODE, str(probe)],
            env=env_python,
            capture_output=True,
            text=True,
            timeout=60,
            check=True,
        ).stdout.strip()
        py_out = subprocess.run(
            [sys.executable, "-B", "-c", pyprobe, node_out],
            env=env_python,
            capture_output=True,
            text=True,
            timeout=60,
            check=True,
        ).stdout.strip()
        assert py_out == "True", (
            f"case {index}: tempRoot {node_out} is not in the hook runner's tmp class"
        )

    # W8: a project path, and a TMPDIR, with a space and a non-ASCII letter.
    env = PreviewEnv.build(tmp_path / "wide", project_name="projekt 廊下 esc")
    (tmp_path / "wide").mkdir(exist_ok=True)
    env.tmpdir = env.root / "tmp ma pˇlace"
    env.tmpdir.mkdir()
    assert " " in str(env.project) and "廊下" in str(env.project)
    assert " " in str(env.tmpdir)
    started = env.one_json(env.run("start", "--data", str(env.datadir)))
    assert started["status"] == "started"
    assert Path(started["session_dir"]).is_dir()
    assert env.one_json(env.run("status"))["status"] == "running"
    assert env.one_json(env.run("stop"))["status"] == "stopped"


def test_tmp_class(tmp_path: Path):
    """W11: screen_dir is in the hook runner's class tmp."""
    env = PreviewEnv.build(tmp_path)
    started = _start(env)
    screen_dir = started["screen_dir"]
    script = (
        "import sys\n"
        "sys.path.insert(0, " + json.dumps(str(PLUGIN / "py")) + ")\n"
        "from vsdd.hooks.paths import classes_of\n"
        "print(list(classes_of(sys.argv[1], None)))\n"
    )
    classes = subprocess.run(
        [sys.executable, "-B", "-c", script, f"{screen_dir}/a.html"],
        env={**os.environ, "TMPDIR": str(env.tmpdir)},
        capture_output=True,
        text=True,
        timeout=60,
        check=True,
    ).stdout
    assert "tmp" in classes, classes
    # A path outside the temporary directory, never created, is not tmp.
    classes_outside = subprocess.run(
        [sys.executable, "-B", "-c", script, "/opt/vsdd-preview-probe/a.html"],
        env={**os.environ, "TMPDIR": str(env.tmpdir)},
        capture_output=True,
        text=True,
        timeout=60,
        check=True,
    ).stdout
    assert "tmp" not in classes_outside, classes_outside
    env.run("stop")


def test_install_once(tmp_path: Path):
    """W10: one install; a later start runs no npm."""
    env = PreviewEnv.build(tmp_path)
    started = _start(env)
    calls = env.npm_calls()
    assert len(calls) == 1, calls
    call = calls[0]
    assert call["cwd"].startswith(str(env.datadir / "preview" / "stage-"))
    for flag in ("ci", "--omit=dev", "--ignore-scripts", "--no-audit", "--no-fund", "--fetch-retries=0"):
        assert flag in call["args"], call
    shipped = sorted(call["files"])
    assert shipped == ["package-lock.json", "package.json"], "the two package files as shipped"
    assert call["files"]["package.json"] == (APP / "package.json").read_text(encoding="utf8")
    assert call["files"]["package-lock.json"] == (APP / "package-lock.json").read_text(
        encoding="utf8"
    )

    deps_dirs = env.deps_dirs()
    assert len(deps_dirs) == 1
    deps_line = (Path(started["session_dir"]) / "state" / "deps").read_text().strip()
    assert deps_line == str(deps_dirs[0])

    again = _start(env)
    assert again["status"] == "already_running"
    assert len(env.npm_calls()) == 1, "a later start runs no npm"
    env.run("stop")


def test_viewer_remedy(tmp_path: Path):
    """W6, M2: the missing viewer's remedy on the same running server."""
    env = PreviewEnv.build(tmp_path, fake_npm="fail")
    started = env.one_json(env.run("start", "--data", str(env.datadir)))
    assert started["status"] == "started"
    assert started["viewer"] == "missing"
    assert started["viewer_reason"] == "npm failed: npm ERR! not a valid lock", started
    # M2, exactly: the reason and the remedy, appended to M1 (test 16).
    assert started["message"].endswith(
        " Diagrams (.excalidraw) cannot be shown: npm failed: npm ERR! not a valid lock. "
        "Run /vsdd-factory:preview start again once that is fixed."
    ), started["message"]

    # The remedy: the npm that works now, the same pid shows the canvas.
    env.fake_npm_mode = "ok"
    remedied = env.one_json(env.run("start", "--data", str(env.datadir)))
    assert remedied["status"] == "already_running"
    assert remedied["pid"] == started["pid"]
    assert remedied["viewer"] == "installed"

    # An .excalidraw screen now shows the canvas page: the vendored builds,
    # the asset path set before the scripts, viewer.js inline.
    import urllib.request

    session = Path(remedied["session_dir"])
    (session / "content" / "d.excalidraw").write_text(
        json.dumps({"type": "excalidraw", "version": 2, "elements": [], "appState": {}, "files": {}}),
        encoding="utf8",
    )
    port = int(remedied["url"].rsplit(":", 1)[1])
    for path in ("/", "/screen/d.excalidraw"):
        with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=5) as response:
            body = response.read().decode()
        assert "EXCALIDRAW_ASSET_PATH" in body, path
        assert "react.production.min.js" in body, path
        assert "excalidraw.production.min.js" in body, path

    # A --data reached through a symlink (a symlinked plugin data
    # directory): the viewer counts as installed and each of the three
    # vendor scripts answers 200 (WR-preview-C1-3).
    link_data = env.root / "data-through-link"
    link_data.symlink_to(env.datadir)
    sym = env.one_json(env.run("start", "--data", str(link_data)))
    assert sym["status"] == "already_running", sym
    assert sym["viewer"] == "installed", sym
    sym_port = int(sym["url"].rsplit(":", 1)[1])
    for path in (
        "/vendor/react/umd/react.production.min.js",
        "/vendor/react-dom/umd/react-dom.production.min.js",
        "/vendor/@excalidraw/excalidraw/dist/excalidraw.production.min.js",
    ):
        with urllib.request.urlopen(f"http://127.0.0.1:{sym_port}{path}", timeout=5) as response:
            assert response.status == 200, path
    env.run("stop")


def test_install_fail(tmp_path: Path):
    """5.1 rows 8 and 9: each reason, the stage gone, / answers."""
    # No data directory at all.
    env_none = PreviewEnv.build(tmp_path / "none", project_name="p-none")
    (tmp_path / "none").mkdir(exist_ok=True)
    result = env_none.one_json(env_none.run("start"))
    assert result["viewer"] == "missing"
    assert result["viewer_reason"] == "no data directory was given"
    env_none.run("stop")

    # A relative data directory is only a viewer reason: the server still
    # starts (D2; the spec's "if that fails the server still starts").
    env_rel = PreviewEnv.build(tmp_path / "rel", project_name="p-rel")
    (tmp_path / "rel").mkdir(exist_ok=True)
    result = env_rel.one_json(env_rel.run("start", "--data", "relative-data"))
    assert result["status"] == "started" and result["ok"] is True
    assert result["viewer"] == "missing"
    assert result["viewer_reason"] == "the data directory is not an absolute path"
    assert _answer_plain(result["url"])
    env_rel.run("stop")

    # A data directory that does not exist yet: the command creates it.
    env_new = PreviewEnv.build(tmp_path / "new", project_name="p-new")
    (tmp_path / "new").mkdir(exist_ok=True)
    fresh = env_new.root / "made-now" / "data"
    result = env_new.one_json(env_new.run("start", "--data", str(fresh)))
    assert result["status"] == "started" and result["viewer"] == "installed"
    assert fresh.is_dir()
    env_new.run("stop")

    # npm not on PATH: the closed reason through the command; the server
    # starts and / answers. The PATH holds a link to node and nothing
    # else: node's own directory ships an npm of its own.
    env_npm = PreviewEnv.build(tmp_path / "npm", project_name="p-npm")
    node_only = env_npm.root / "node-only"
    node_only.mkdir()
    (node_only / "node").symlink_to(NODE)
    result = env_npm.one_json(
        env_npm.run("start", "--data", str(env_npm.datadir), env_extra={"PATH": str(node_only)})
    )
    assert result["status"] == "started"
    assert result["viewer_reason"] == "npm is not on PATH"
    assert _answer_plain(result["url"])
    env_npm.run("stop")

    # An unwritable data directory: the same closed reason, server up.
    env_ro = PreviewEnv.build(tmp_path / "ro", project_name="p-ro")
    env_ro.datadir.chmod(0o555)
    try:
        result = env_ro.one_json(env_ro.run("start", "--data", str(env_ro.datadir)))
        assert result["status"] == "started"
        assert result["viewer_reason"] == "the data directory cannot be written (EACCES)"
        assert _answer_plain(result["url"])
    finally:
        env_ro.datadir.chmod(0o755)
    env_ro.run("stop")

    # WR-preview-C1-2: a fault deeper inside the data directory — the
    # preview directory unreadable but traversable (0311), unreadable
    # outright (000) — still ends start with the closed reason and a
    # running server, never a trace and no JSON line.
    for label, mode in (("traverse-only", 0o311), ("shut", 0o000)):
        env_x = PreviewEnv.build(tmp_path / f"c1-{label}", project_name=f"p-{label}")
        (tmp_path / f"c1-{label}").mkdir(exist_ok=True)
        preview_dir = env_x.datadir / "preview"
        preview_dir.mkdir()
        preview_dir.chmod(mode)
        try:
            result = env_x.one_json(env_x.run("start", "--data", str(env_x.datadir)))
            assert result["status"] == "started", (label, result)
            assert result["viewer"] == "missing", (label, result)
            assert result["viewer_reason"] == (
                "the data directory cannot be written (EACCES)"
            ), (label, result)
            assert _answer_plain(result["url"])
        finally:
            preview_dir.chmod(0o755)
        assert env_x.stages() == [], (label, "the call's own stage is gone")
        env_x.run("stop")

    # ... and a dead stage whose marker cannot be lstat'ed: the same
    # reason, the server up (WR-preview-C1-2).
    env_ds = PreviewEnv.build(tmp_path / "c1-dead-stage", project_name="p-dstage")
    (tmp_path / "c1-dead-stage").mkdir(exist_ok=True)
    preview_dir = env_ds.datadir / "preview"
    preview_dir.mkdir()
    sealed = preview_dir / "stage-4000000-cafe0123"
    sealed.mkdir()
    (sealed / ".vsdd-preview-stage").write_text("4000000\n", encoding="utf8")
    sealed.chmod(0o000)
    try:
        result = env_ds.one_json(env_ds.run("start", "--data", str(env_ds.datadir)))
        assert result["status"] == "started", result
        assert result["viewer_reason"] == "the data directory cannot be written (EACCES)", result
        assert _answer_plain(result["url"])
    finally:
        sealed.chmod(0o755)
    env_ds.run("stop")

    # WR-preview-C1-2, continued: the data directory's own faults keep one
    # closed reason wherever under it they arise. (1) A deps directory
    # that turns unreadable between installs: the next start answers
    # started with the closed reason — never Node's trace and no JSON
    # line — and / answers.
    env_dd = PreviewEnv.build(tmp_path / "c1-dd", project_name="p-dd")
    first_dd = env_dd.one_json(env_dd.run("start", "--data", str(env_dd.datadir)))
    assert first_dd["status"] == "started" and first_dd["viewer"] == "installed"
    env_dd.run("stop")
    preview_dd = env_dd.datadir / "preview"
    preview_dd.chmod(0o000)
    try:
        again_dd = env_dd.one_json(env_dd.run("start", "--data", str(env_dd.datadir)))
        assert again_dd["status"] == "started", again_dd
        assert again_dd["viewer"] == "missing", again_dd
        assert again_dd["viewer_reason"] == (
            "the data directory cannot be written (EACCES)"
        ), again_dd
        assert _answer_plain(again_dd["url"])
    finally:
        preview_dd.chmod(0o755)
    env_dd.run("stop")

    # (2) The call's own stage goes when the fault lands after the claim:
    # a --require stub makes statSync of an entry file under the stage
    # raise EIO. The answer carries the closed reason and no stage is left
    # behind.
    env_eio = PreviewEnv.build(tmp_path / "c1-eio", project_name="p-eio")
    stub = tmp_path / "c1-eio" / "stage-eio.cjs"
    stub.write_text(
        "const fs = require('node:fs');\n"
        "const path = require('node:path');\n"
        "const original = fs.statSync;\n"
        "fs.statSync = function (entry, ...rest) {\n"
        "  const text = String(entry);\n"
        "  if (text.includes(path.join('preview', 'stage-')) && "
        "text.endsWith('excalidraw.production.min.js')) {\n"
        "    const error = new Error('input/output error');\n"
        "    error.code = 'EIO';\n"
        "    error.path = text;\n"
        "    throw error;\n"
        "  }\n"
        "  return original.call(fs, entry, ...rest);\n"
        "};\n",
        encoding="utf8",
    )
    staged = env_eio.one_json(
        env_eio.run(
            "start",
            "--data",
            str(env_eio.datadir),
            env_extra={"NODE_OPTIONS": f"--require {stub}"},
        )
    )
    assert staged["status"] == "started", staged
    assert staged["viewer"] == "missing", staged
    assert staged["viewer_reason"] == "the data directory cannot be written (EIO)", staged
    assert env_eio.stages() == [], "the call's own stage went with the fault"
    env_eio.run("stop")

    # (3) A PATH directory this call cannot search sits before the npm
    # directory: findNpm skips it, the install runs, the viewer is
    # installed (WR-preview-C1-2).
    env_locked = PreviewEnv.build(tmp_path / "c1-locked", project_name="p-locked")
    locked = env_locked.root / "locked-bin"
    locked.mkdir()
    locked.chmod(0o000)
    try:
        node_dir = str(Path(NODE).resolve().parent)
        locked_path = f"{locked}{os.pathsep}{env_locked.bin}{os.pathsep}{node_dir}"
        placed = env_locked.one_json(
            env_locked.run(
                "start", "--data", str(env_locked.datadir), env_extra={"PATH": locked_path}
            )
        )
        assert placed["status"] == "started", placed
        assert placed["viewer"] == "installed", placed
    finally:
        locked.chmod(0o755)
    env_locked.run("stop")

    # (4) WR-preview-C1-2, part 3: a fault from outside the data directory
    # is not the data directory's. A --require stub makes statSync of a
    # PATH directory's npm candidate raise EIO with that path, so
    # findNpm rethrows it after the claim: start exits 1 with Node's
    # trace and no JSON line — never the closed reason — and no stage is
    # left behind.
    env_path = PreviewEnv.build(tmp_path / "c1-path", project_name="p-path")
    stub_dir = env_path.root / "path-bin"
    stub_dir.mkdir()
    io_stub = env_path.root / "path-eio.cjs"
    io_stub.write_text(
        "const fs = require('node:fs');\n"
        "const path = require('node:path');\n"
        "const target = path.join(process.env.VSDD_PATH_DIR, 'npm');\n"
        "const original = fs.statSync;\n"
        "fs.statSync = function (entry, ...rest) {\n"
        "  if (entry === target) {\n"
        "    const error = new Error('EIO: input/output error');\n"
        "    error.code = 'EIO';\n"
        "    error.path = target;\n"
        "    throw error;\n"
        "  }\n"
        "  return original.call(fs, entry, ...rest);\n"
        "};\n",
        encoding="utf8",
    )
    traced = env_path.run(
        "start",
        "--data",
        str(env_path.datadir),
        env_extra={
            "NODE_OPTIONS": f"--require {io_stub}",
            "VSDD_PATH_DIR": str(stub_dir),
            "PATH": str(stub_dir),
        },
    )
    assert traced.returncode == 1, (traced.returncode, traced.stdout, traced.stderr)
    assert "EIO: input/output error" in traced.stderr, traced.stderr
    assert "the data directory cannot be written" not in traced.stdout, traced.stdout
    stdout_lines = [line for line in traced.stdout.strip().split("\n") if line.strip()]
    assert stdout_lines == [], f"a rethrown fault prints no JSON line: {traced.stdout!r}"
    assert env_path.stages() == [], "the call's own stage went with the rethrow"

    # (4b) widen-preview-r3-C2-2: the mixed case the '?? removalFault' arm
    # of ensureDeps's handler carries. The first fault is not the data
    # directory's — statSync of a PATH directory's npm candidate raises
    # EIO with that path, findNpm rethrows — but the removal of the call's
    # own stage faults under the data directory: rmSync raises EACCES
    # with the stage's path. The answer is the closed reason carrying the
    # removal's code, and at most the call's own stage is left.
    env_mix = PreviewEnv.build(tmp_path / "c1-mixed", project_name="p-mixed")
    mixed_bin = env_mix.root / "mixed-bin"
    mixed_bin.mkdir()
    mixed_stub = env_mix.root / "mixed.cjs"
    mixed_stub.write_text(
        "const fs = require('node:fs');\n"
        "const nodePath = require('node:path');\n"
        "if (!String(process.argv[1] || '').endsWith('server.mjs')) {\n"
        "  const target = nodePath.join(process.env.VSDD_PATH_DIR, 'npm');\n"
        "  const dd = nodePath.resolve(process.env.VSDD_MIX_DD);\n"
        "  const originalStat = fs.statSync;\n"
        "  fs.statSync = function (entry, ...rest) {\n"
        "    if (entry === target) {\n"
        "      const error = new Error('EIO: input/output error, mixed');\n"
        "      error.code = 'EIO';\n"
        "      error.path = target;\n"
        "      throw error;\n"
        "    }\n"
        "    return originalStat.call(fs, entry, ...rest);\n"
        "  };\n"
        "  const originalRm = fs.rmSync;\n"
        "  fs.rmSync = function (entry, ...rest) {\n"
        "    const text = String(entry);\n"
        "    if (\n"
        "      text.startsWith(dd + nodePath.sep) &&\n"
        "      nodePath.basename(text).startsWith('stage-')\n"
        "    ) {\n"
        "      const error = new Error('EACCES: permission denied, mixed removal');\n"
        "      error.code = 'EACCES';\n"
        "      error.path = text;\n"
        "      throw error;\n"
        "    }\n"
        "    return originalRm.call(fs, entry, ...rest);\n"
        "  };\n"
        "}\n",
        encoding="utf8",
    )
    mixed = env_mix.one_json(
        env_mix.run(
            "start",
            "--data",
            str(env_mix.datadir),
            env_extra={
                "NODE_OPTIONS": f"--require {mixed_stub}",
                "VSDD_PATH_DIR": str(mixed_bin),
                "VSDD_MIX_DD": str(env_mix.datadir),
                "PATH": str(mixed_bin),
            },
        )
    )
    assert mixed["status"] == "started", mixed
    assert mixed["ok"] is True, mixed
    assert mixed["viewer"] == "missing", mixed
    assert mixed["viewer_reason"] == "the data directory cannot be written (EACCES)", mixed
    assert _answer_plain(mixed["url"])
    left_over = env_mix.stages()
    assert len(left_over) == 1, f"the removal faulted: the call's own stage is left {left_over}"
    env_mix.run("stop")

    # (5) WR-preview-C1-2, part 3: the rule itself, direct through node.
    # An error becomes the code only when its path lies under the data
    # directory — the directory itself and anything beneath it; a sibling
    # spelled with the name (the prefix test without the separator), a
    # path elsewhere and an error without a path or a code give null.
    env_rule = PreviewEnv.build(tmp_path / "c1-rule", project_name="p-rule")
    dd = str(env_rule.datadir)
    rule_cases = [
        # [error.path, error.code, the data directory judged against]
        (dd, "EACCES", dd),  # the data directory itself
        (str(env_rule.datadir / "preview" / "deps-x"), "EIO", dd),  # under it
        (dd + "-other/x", "EACCES", dd),  # the sibling, not under it
        ("/etc/hosts", "EACCES", dd),  # elsewhere
        ("", "EACCES", dd),  # no path at all
        ("", None, dd),  # no code at all
    ]
    rule_probe = env_rule.root / "dd-fault.mjs"
    rule_probe.write_text(
        "import { dataDirFault } from " + json.dumps(str(APP / "lib" / "install.mjs")) + ";\n"
        "const cases = JSON.parse(process.argv[2]);\n"
        "const answers = cases.map(([path, code, dir]) => {\n"
        "  const error = new Error('the swept fault');\n"
        "  if (code !== null) error.code = code;\n"
        "  if (path !== '') error.path = path;\n"
        "  return dataDirFault(error, dir);\n"
        "});\n"
        "console.log(JSON.stringify(answers));\n",
        encoding="utf8",
    )
    rule_run = subprocess.run(
        [NODE, str(rule_probe), json.dumps(rule_cases)],
        capture_output=True,
        text=True,
        timeout=60,
        env=env_rule.child_env(),
    )
    assert rule_run.returncode == 0, rule_run.stderr
    answers = json.loads(rule_run.stdout)
    expected = [
        "EACCES",  # the data directory itself
        "EIO",  # under it
        None,  # the sibling <DD>-other/x: the prefix alone is not under
        None,  # elsewhere
        None,  # no path
        None,  # no code
    ]
    assert answers == expected, (answers, expected)

    # (6) widen-preview-r3-C1-1 and widen-preview-r3-C2-3: the differential
    # sweep over a full install — the stand-in npm is on the PATH and
    # succeeds, so every fs call the install makes under the data
    # directory is swept, the rename included. The stub matches path
    # arguments only (args[0], and the second argument of copyFileSync
    # and renameSync), never contents. Two modes, from the Nth call on
    # and only at the Nth; two spellings of --data. Each start answers
    # one JSON line: started, with the viewer installed or missing with
    # the closed reason.
    env_sw = PreviewEnv.build(tmp_path / "c1-sweep", project_name="p-sweep")
    sweep_dir = env_sw.root / "sweep"
    sweep_dir.mkdir()
    sweep_stub = sweep_dir / "sweep.cjs"
    sweep_stub.write_text(
        "const fs = require('node:fs');\n"
        "const nodePath = require('node:path');\n"
        "if (!String(process.argv[1] || '').endsWith('server.mjs')) {\n"
        "  const dd = nodePath.resolve(process.env.SWEEP_DD);\n"
        "  const failAt = Number(process.env.SWEEP_FAIL_AT || '0');\n"
        "  const onlyAt = process.env.SWEEP_ONLY_AT === '1';\n"
        "  const log = process.env.SWEEP_LOG;\n"
        "  const methods = [\n"
        "    'mkdirSync', 'readdirSync', 'lstatSync', 'statSync', 'writeFileSync',\n"
        "    'copyFileSync', 'renameSync', 'readFileSync', 'rmSync',\n"
        "  ];\n"
        "  const under = (value) =>\n"
        "    typeof value === 'string' && (value === dd || value.startsWith(dd + nodePath.sep));\n"
        "  const matchIn = (name, args) => {\n"
        "    if (name === 'copyFileSync' || name === 'renameSync') {\n"
        "      return args.slice(0, 2).find(under);\n"
        "    }\n"
        "    return under(args[0]) ? args[0] : undefined;\n"
        "  };\n"
        "  const original = {};\n"
        "  let counter = 0;\n"
        "  for (const name of methods) original[name] = fs[name];\n"
        "  for (const name of methods) {\n"
        "    fs[name] = function (...args) {\n"
        "      const hit = matchIn(name, args);\n"
        "      if (hit !== undefined) {\n"
        "        counter += 1;\n"
        "        fs.appendFileSync(log, JSON.stringify([name, String(hit)]) + '\\n');\n"
        "        if (failAt > 0 && (onlyAt ? counter === failAt : counter >= failAt)) {\n"
        "          const error = new Error('EACCES: permission denied, swept');\n"
        "          error.code = 'EACCES';\n"
        "          error.path = hit;\n"
        "          throw error;\n"
        "        }\n"
        "      }\n"
        "      return original[name].apply(fs, args);\n"
        "    };\n"
        "  }\n"
        "}\n",
        encoding="utf8",
    )

    def swept(spelling: str, fail_at: int, mode: str, log_path: Path, proj: Path):
        log_path.write_text("", encoding="utf8")
        return env_sw.run(
            "start",
            "--data",
            spelling,
            cwd=proj,
            env_extra={
                "NODE_OPTIONS": f"--require {sweep_stub}",
                "SWEEP_DD": str(env_sw.datadir),
                "SWEEP_FAIL_AT": str(fail_at),
                "SWEEP_ONLY_AT": "1" if mode == "at" else "0",
                "SWEEP_LOG": str(log_path),
            },
        )

    count_log = sweep_dir / "count.tsv"
    count_run = swept(str(env_sw.datadir), 0, "on", count_log, env_sw.project)
    counted = [json.loads(line) for line in count_log.read_text(encoding="utf8").splitlines() if line.strip()]
    total = len(counted)
    assert 8 <= total <= 30, f"the sweep counted {total} fs calls under the data directory"
    # The sweep's reach is pinned (fix-preview-C1-1): the stand-in npm
    # succeeded — the counting run answers started, with the viewer
    # installed — and the rename of the stage to its target is among the
    # swept calls, exactly once, so every fail-at below rides a full
    # install and never a sweep narrowed by an earlier failure.
    count_answer = env_sw.one_json(count_run)
    assert count_answer["status"] == "started", count_answer
    assert count_answer["viewer"] == "installed", count_answer
    renames = [entry for entry in counted if entry[0] == "renameSync"]
    assert len(renames) == 1, counted
    # The claim is the first stage mkdir: from there on, the faulting call
    # has a stage of the call's own to remove, and the removal itself is
    # among the failing calls in the from-N-on mode.
    claim_at = next(
        index for index, (name, where) in enumerate(counted, 1) if name == "mkdirSync" and "stage-" in where
    )
    shutil.rmtree(env_sw.datadir, ignore_errors=True)
    env_sw.datadir.mkdir()
    sessions = env_sw.root / "sessions"
    for spell in (str(env_sw.datadir), str(env_sw.datadir) + "/"):
        marker = "trail" if spell.endswith("/") else "plain"
        for mode in ("on", "at"):
            for fail_at in range(1, total + 1):
                # One project a run: the iteration's session is its own, so no
                # record of a former run is mistaken for a live server.
                proj = sessions / f"{mode}-{marker}-{fail_at}"
                proj.mkdir(parents=True)
                run_log = sweep_dir / f"run-{mode}-{marker}-{fail_at}.tsv"
                proc = swept(spell, fail_at, mode, run_log, proj)
                answer = env_sw.one_json(proc)
                assert answer["status"] == "started", (marker, mode, fail_at, answer)
                assert answer["ok"] is True, (marker, mode, fail_at, answer)
                if answer["viewer"] == "installed":
                    assert answer["viewer_reason"] is None, (marker, mode, fail_at, answer)
                else:
                    assert answer["viewer"] == "missing", (marker, mode, fail_at, answer)
                    assert answer["viewer_reason"] == (
                        "the data directory cannot be written (EACCES)"
                    ), (marker, mode, fail_at, answer)
                # No stage is left unless the removal itself is among the
                # failing calls (5.3); when it is, at most the call's own
                # stage remains, never another call's.
                left = env_sw.stages()
                if fail_at < claim_at:
                    assert left == [], (marker, mode, fail_at, "no stage before the claim")
                else:
                    assert len(left) <= 1, (marker, mode, fail_at, left)
                stopped = env_sw.one_json(env_sw.run("stop", cwd=proj))
                assert stopped["status"] == "stopped", (marker, mode, fail_at, stopped)
                shutil.rmtree(env_sw.datadir, ignore_errors=True)
                env_sw.datadir.mkdir()

    # (7) fix-preview-C1-1: a coded rename fault whose path lies outside
    # the data directory is not the data directory's. A --require stub
    # makes renameSync of the stage raise EACCES carrying a path elsewhere:
    # the start exits 1 with Node's trace — never the closed reason, and
    # never npm's sentence — and prints no JSON line, and no stage is left
    # behind.
    env_rr = PreviewEnv.build(tmp_path / "c1-rename", project_name="p-rename")
    rr_stub = env_rr.root / "rename-fault.cjs"
    rr_outside = env_rr.root / "outside"
    rr_stub.write_text(
        "const fs = require('node:fs');\n"
        "const nodePath = require('node:path');\n"
        "const dd = nodePath.resolve(process.env.VSDD_RENAME_DD);\n"
        "const outside = process.env.VSDD_RENAME_PATH;\n"
        "const originalRename = fs.renameSync;\n"
        "fs.renameSync = function (from, to, ...rest) {\n"
        "  const hit = [from, to].find(\n"
        "    (value) =>\n"
        "      typeof value === 'string' && (value === dd || value.startsWith(dd + nodePath.sep)),\n"
        "  );\n"
        "  if (hit !== undefined) {\n"
        "    const error = new Error('EACCES: permission denied, rename');\n"
        "    error.code = 'EACCES';\n"
        "    error.path = outside;\n"
        "    throw error;\n"
        "  }\n"
        "  return originalRename.call(fs, from, to, ...rest);\n"
        "};\n",
        encoding="utf8",
    )
    rename_fault = env_rr.run(
        "start",
        "--data",
        str(env_rr.datadir),
        env_extra={
            "NODE_OPTIONS": f"--require {rr_stub}",
            "VSDD_RENAME_DD": str(env_rr.datadir),
            "VSDD_RENAME_PATH": str(rr_outside),
        },
    )
    assert rename_fault.returncode == 1, (rename_fault.returncode, rename_fault.stdout)
    assert "EACCES: permission denied, rename" in rename_fault.stderr, rename_fault.stderr
    assert "the data directory cannot be written" not in rename_fault.stdout, rename_fault.stdout
    rename_lines = [line for line in rename_fault.stdout.strip().split("\n") if line.strip()]
    assert rename_lines == [], f"a rethrown fault prints no JSON line: {rename_fault.stdout!r}"
    assert env_rr.stages() == [], "the call's own stage went with the rethrow"

    # npm failing: the reason carries its last line; the stage is gone; / answers.
    env = PreviewEnv.build(tmp_path / "main", project_name="p-main", fake_npm="fail")
    result = env.one_json(env.run("start", "--data", str(env.datadir)))
    assert result["viewer_reason"] == "npm failed: npm ERR! not a valid lock"
    assert env.stages() == []
    assert _answer_plain(result["url"])
    env.run("stop")

    # A partial install: the missing entry file is named.
    env_partial = PreviewEnv.build(tmp_path / "partial", project_name="p-partial", fake_npm="partial")
    result = env_partial.one_json(env_partial.run("start", "--data", str(env_partial.datadir)))
    assert result["viewer_reason"].endswith("is missing after the install")
    assert "@excalidraw" in result["viewer_reason"]
    assert env_partial.stages() == []
    env_partial.run("stop")

    # A hung npm over its time is ended by the call itself: the reason is
    # the overdue sentence and the call's wait is bounded by the limit
    # (5.3). The probe passes limitMs directly.
    env_hung = PreviewEnv.build(tmp_path / "hung", project_name="p-hung", fake_npm="hang")
    probe = tmp_path / "hung-deps.mjs"
    probe.write_text(
        "import { ensureDeps } from " + json.dumps(str(APP / "lib" / "install.mjs")) + ";\n"
        "const answer = ensureDeps({\n"
        "  appDir: process.argv[2],\n"
        "  dataDir: process.argv[3],\n"
        "  limitMs: 500,\n"
        "});\n"
        "console.log(JSON.stringify(answer));\n"
    )
    started_at = time.monotonic()
    proc = subprocess.run(
        [NODE, str(probe), str(APP), str(env_hung.datadir)],
        capture_output=True,
        text=True,
        timeout=60,
        env=env_hung.child_env(),
    )
    spent = time.monotonic() - started_at
    assert proc.returncode == 0, proc.stderr
    answer = json.loads(proc.stdout)
    assert "npm did not finish in" in answer["reason"], answer
    assert spent < 30, "the hung npm was ended by the call"

    # Two installs of one lock at once: one target, both succeed (row 9).
    env_race = PreviewEnv.build(tmp_path / "race", project_name="p-race")
    (tmp_path / "race").mkdir(exist_ok=True)
    procs = [
        subprocess.Popen(
            [NODE, str(PREVIEW), "start", "--project", str(env_race.project), "--data", str(env_race.datadir)],
            cwd=env_race.project,
            env=env_race.child_env(),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        for _ in range(2)
    ]
    answers = [json.loads(proc.communicate(timeout=180)[0]) for proc in procs]
    assert all(answer["ok"] for answer in answers), answers
    assert len(env_race.deps_dirs()) == 1
    assert all(answer["viewer"] == "installed" for answer in answers), answers
    env_race.run("stop")

    # A deps target that exists without its entry files: a closed reason
    # naming the target, and no npm runs to repair it (D2).
    env_inc = PreviewEnv.build(tmp_path / "inc", project_name="p-inc")
    first_inc = env_inc.one_json(env_inc.run("start", "--data", str(env_inc.datadir)))
    assert first_inc["viewer"] == "installed"
    env_inc.run("stop")
    target = env_inc.deps_dirs()[0]
    (target / "node_modules" / "react" / "umd" / "react.production.min.js").unlink()
    calls_before = len(env_inc.npm_calls())
    again_inc = env_inc.one_json(env_inc.run("start", "--data", str(env_inc.datadir)))
    assert again_inc["status"] == "started"
    assert again_inc["viewer"] == "missing"
    assert again_inc["viewer_reason"] == f"{target} is incomplete; remove it"
    assert len(env_inc.npm_calls()) == calls_before, "an incomplete target is not repaired"
    env_inc.run("stop")


def test_install_target_placed_between_the_questions(tmp_path: Path):
    """Row 9 through one start's eyes (ORCH-1642): a whole target another
    start placed between the two questions of the target is taken, not
    named for removal; the incomplete reason stays for a directory that
    still lacks an entry file at that second asking (held by the case of
    test_install_fail above)."""
    env_bet = PreviewEnv.build(tmp_path / "between", project_name="p-between")
    lock_text = (APP / "package-lock.json").read_text(encoding="utf8")
    digest = hashlib.sha256(lock_text.encode("utf8")).hexdigest()[:16]
    target = env_bet.datadir / "preview" / f"deps-{digest}"

    # The stand-in for the other start's rename: at the first stat of an
    # entry file under the target that answers ENOENT, the whole target is
    # placed. The first question keeps its ENOENT; the second question
    # reads the placed target.
    stub = tmp_path / "between" / "placed-stub.cjs"
    stub.write_text(
        "'use strict';\n"
        "const fs = require('node:fs');\n"
        "const path = require('node:path');\n"
        "const original = fs.statSync;\n"
        "const target = process.env.PROBE_TARGET;\n"
        "const entryFiles = [\n"
        "  'node_modules/@excalidraw/excalidraw/dist/excalidraw.production.min.js',\n"
        "  'node_modules/react/umd/react.production.min.js',\n"
        "  'node_modules/react-dom/umd/react-dom.production.min.js',\n"
        "];\n"
        "let placed = false;\n"
        "function placeWholeTarget() {\n"
        "  for (const entry of entryFiles) {\n"
        "    const file = path.join(target, entry);\n"
        "    fs.mkdirSync(path.dirname(file), { recursive: true });\n"
        "    fs.writeFileSync(file, '// the whole target another start placed\\n');\n"
        "  }\n"
        "}\n"
        "fs.statSync = function (entry, ...rest) {\n"
        "  try {\n"
        "    return original.call(fs, entry, ...rest);\n"
        "  } catch (error) {\n"
        "    if (error.code === 'ENOENT' && !placed && target &&\n"
        "        typeof entry === 'string' &&\n"
        "        entry.includes(path.join('preview', 'deps-')) &&\n"
        "        entry.endsWith('.js')) {\n"
        "      placed = true;\n"
        "      placeWholeTarget();\n"
        "    }\n"
        "    throw error;\n"
        "  }\n"
        "};\n",
        encoding="utf8",
    )
    probe = tmp_path / "between" / "placed-deps.mjs"
    probe.write_text(
        "import { ensureDeps } from " + json.dumps(str(APP / "lib" / "install.mjs")) + ";\n"
        "const answer = ensureDeps({\n"
        "  appDir: process.argv[2],\n"
        "  dataDir: process.argv[3],\n"
        "});\n"
        "console.log(JSON.stringify(answer));\n"
    )
    proc = subprocess.run(
        [NODE, str(probe), str(APP), str(env_bet.datadir)],
        capture_output=True,
        text=True,
        timeout=60,
        env=env_bet.child_env(
            PROBE_TARGET=str(target),
            NODE_OPTIONS=f"--require {stub}",
        ),
    )
    assert proc.returncode == 0, proc.stderr
    answer = json.loads(proc.stdout)

    # Row 9: the start takes the target that stands whole — no npm ran to
    # repair or replace it, and no stage of its own was made.
    assert answer.get("depsDir") == str(target), answer
    assert "reason" not in answer, answer
    assert env_bet.stages() == [], "no install ran: the placed target was taken"
    assert env_bet.npm_calls() == [], "no install ran: the placed target was taken"
    placed_text = (
        target / "node_modules" / "@excalidraw" / "excalidraw" / "dist"
        / "excalidraw.production.min.js"
    ).read_text(encoding="utf8")
    assert "// the whole target another start placed" in placed_text, placed_text
    assert env_bet.deps_dirs() == [target]


def _answer_plain(url: str) -> bool:
    import urllib.request

    with urllib.request.urlopen(url, timeout=5) as response:
        return response.status == 200


def test_stage_prune(tmp_path: Path):
    """5.3: the three failing proofs untouched, a marked dead stage removed."""
    env = PreviewEnv.build(tmp_path, project_name="prune-project")
    preview_dir = env.datadir / "preview"
    preview_dir.mkdir(parents=True)

    def dead_stage(name: str, pid: int | None, *, marker: bool = True) -> Path:
        stage = preview_dir / name
        stage.mkdir()
        if marker:
            (stage / ".vsdd-preview-stage").write_text(f"{pid}\n")
        return stage

    no_marker = dead_stage("stage-1-aaaaaaaa", None, marker=False)
    # The live stage is named for this test's own pid, its marker bearing
    # that same pid: the prune's name-and-marker comparison passes it and
    # the live-pid proof of 5.3 runs — kill(pid, 0) finds this test alive
    # and the stage survives (WR-preview-C2-2).
    live = dead_stage(f"stage-{os.getpid()}-bbbbbbbb", os.getpid())
    symlink = preview_dir / "stage-3-cccccccc"
    symlink.symlink_to(env.home)
    # A stage named for a live pid (this test) whose marker bears a dead
    # pid: the marker must match the name's own pid for the prune to judge
    # it at all (5.3; WR-preview-C1-4). The probe rewrites its marker with
    # the dead pid, and builds a matched stage named for that same dead
    # pid, before pruning, so neither id can be recycled in between.
    mismatch = dead_stage(f"stage-{os.getpid()}-eeeeeeee", 0)

    probe = tmp_path / "prune.mjs"
    probe.write_text(
        "import fs from 'node:fs';\n"
        "import { pruneDeadStages } from '"
        + str(APP / "lib" / "install.mjs")
        + "';\n"
        + "const dir = process.argv[2];\n"
        + "let dead = null;\n"
        + "for (let candidate = 2; candidate < 100000; candidate++) {\n"
        + "  try { process.kill(candidate, 0); }\n"
        + "  catch (error) { if (error.code === 'ESRCH') { dead = candidate; break; } }\n"
        + "}\n"
        + "if (dead === null) throw new Error('no dead pid found');\n"
        + "fs.writeFileSync(dir + '/stage-"
        + str(os.getpid())
        + "-eeeeeeee/.vsdd-preview-stage', String(dead) + '\\n');\n"
        + "const doomed = dir + '/stage-' + dead + '-dddddddd';\n"
        + "fs.mkdirSync(doomed);\n"
        + "fs.writeFileSync(doomed + '/.vsdd-preview-stage', String(dead) + '\\n');\n"
        + "pruneDeadStages(dir);\n"
        + "console.log(JSON.stringify({ dead, left: fs.readdirSync(dir).sort() }));\n"
    )
    proc = subprocess.run(
        [NODE, str(probe), str(preview_dir)], capture_output=True, text=True, timeout=60
    )
    assert proc.returncode == 0, proc.stderr
    outcome = json.loads(proc.stdout)
    assert no_marker.is_dir(), "a stage without its marker is untouched"
    assert live.is_dir(), "a live pid's stage is untouched"
    assert symlink.is_symlink(), "a symlink is untouched"
    assert mismatch.is_dir(), "a stage whose marker pid is not the name's own is untouched"
    assert not (preview_dir / f"stage-{outcome['dead']}-dddddddd").exists(), (
        "a stage whose name and marker name the same dead pid is removed"
    )
    assert sorted(outcome["left"]) == sorted(
        [
            "stage-1-aaaaaaaa",
            f"stage-{os.getpid()}-bbbbbbbb",
            "stage-3-cccccccc",
            f"stage-{os.getpid()}-eeeeeeee",
        ]
    )

    # A start killed under a hung npm: the next start prunes and installs.
    env_hang = PreviewEnv.build(tmp_path / "hang", project_name="p-hang", fake_npm="hang")
    child = subprocess.Popen(
        [NODE, str(PREVIEW), "start", "--project", str(env_hang.project), "--data", str(env_hang.datadir)],
        cwd=env_hang.project,
        env=env_hang.child_env(),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    assert wait_until(lambda: len(env_hang.npm_calls()) == 1, 30)
    command_pid = child.pid
    os.kill(command_pid, signal.SIGKILL)  # the command dies under its npm
    child.communicate(timeout=60)
    assert wait_until(lambda: not _pid_alive(command_pid) and len(env_hang.stages()) >= 1, 10)
    env_hang.fake_npm_mode = "ok"
    restarted = env_hang.one_json(env_hang.run("start", "--data", str(env_hang.datadir)))
    assert restarted["viewer"] == "installed"
    assert env_hang.stages() == [], "the killed call's stage was pruned by the next start"
    env_hang.run("stop")


def _pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False


def test_page_scripts(tmp_path: Path):
    """19: helper.js and viewer.js under node:vm with stand-in globals."""
    script = tmp_path / "pages.mjs"
    script.write_text(PAGE_PROBE)
    proc = subprocess.run(
        [NODE, str(script)],
        env={**os.environ, "APP_DIR": str(APP)},
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_no_bytecode_written():
    """Plan section 8: no test writes into the plugin tree. The children
    of the tests above run with ``-B``; nothing left ``__pycache__`` in
    the plugin, which would fail ``check.py``'s static run."""
    leftovers = sorted(
        str(path.relative_to(PLUGIN))
        for path in PLUGIN.rglob("__pycache__")
        if path.is_dir()
    )
    assert leftovers == [], (
        f"__pycache__ under the plugin: a child imported it without -B: {leftovers}"
    )


PAGE_PROBE = r"""
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert';

const web = (path) => readFileSync(process.env.APP_DIR + '/web/' + path, 'utf8');

// ---- helper.js: a click sends the event -------------------------------
let sent = [];
class FakeWS {
  constructor() { this.ready = []; }
  get readyState() { return 1; }
  send(text) { sent.push(JSON.parse(text)); }
}
FakeWS.OPEN = 1; // the static the helper compares readyState against
const listeners = {};
function makeElement(dataset) {
  const element = {
    dataset, id: dataset.choice + '-id',
    textContent: ' Label ',
    closest: (selector) => (selector === '[data-choice]' ? element : null),
  };
  return element;
}
const target = makeElement({ choice: 'a' });
const documentStub = {
  addEventListener: (name, handler) => { listeners[name] = handler; },
  getElementById: () => null,
};
const windowStub = {
  location: { host: '127.0.0.1:1' },
  __PREVIEW_SCREEN__: 'a.html',
};
windowStub.window = windowStub;
const sandbox = {
  window: windowStub,
  document: documentStub,
  WebSocket: FakeWS,
  setTimeout: () => 0,
  clearTimeout: () => {},
};
vm.createContext(sandbox);
vm.runInContext(web('helper.js'), sandbox);
assert.ok(windowStub.preview, 'the page global is window.preview');
assert.equal(typeof windowStub.toggleSelect, 'function');
listeners['click']({ target, stopPropagation() {} });
assert.equal(sent.length, 1, 'a click sends one event');
assert.deepEqual(
  { ...sent[0] },
  { type: 'click', choice: 'a', text: 'Label', id: 'a-id' },
);

// ---- the root page reloads; a named page waits for its own name -------
let rootReloads = 0;
const rootWindow = {
  location: { host: '127.0.0.1:1', reload: () => { rootReloads += 1; } },
  __PREVIEW_SCREEN__: 'second.html',
  __PREVIEW_ROOT__: true,
};
rootWindow.window = rootWindow;
let rootWs = null;
class RootWS {
  constructor() { rootWs = this; this.readyState = 1; }
  send() {}
}
const rootSandbox = {
  window: rootWindow,
  document: { addEventListener: () => {}, getElementById: () => null },
  WebSocket: RootWS,
  setTimeout: () => 0,
  clearTimeout: () => {},
};
vm.createContext(rootSandbox);
vm.runInContext(web('helper.js'), rootSandbox);
rootWs.onmessage({ data: JSON.stringify({ type: 'changed', name: 'third.html' }) });
assert.equal(rootReloads, 1, 'the root page reloads for another name');
rootWindow.__PREVIEW_ROOT__ = false;
rootWs.onmessage({ data: JSON.stringify({ type: 'changed', name: 'third.html' }) });
assert.equal(rootReloads, 1, 'a named page waits for its own name');
rootWs.onmessage({ data: JSON.stringify({ type: 'changed', name: 'second.html' }) });
assert.equal(rootReloads, 2, 'its own name still reloads it');

// ---- viewer.js: fetch, render, one save 500 ms later ------------------
const holder = { rendered: null, drawn: null, timerFn: null, timerMs: 0 };
const drawing = { elements: [{ id: 'e1' }], appState: {}, files: {} };
const ExcalidrawLib = {
  Excalidraw: function Excalidraw(props) { this.props = props; },
  serializeAsJSON: (elements, appState, files) => JSON.stringify({ elements, appState, files }),
};
const React = { createElement: (Ctor, props) => new Ctor(props) };
const ReactDOM = { render: (element) => { holder.rendered = element; } };
const viewerSandbox = {
  window: {
    __SCREEN_NAME__: 'd.excalidraw',
    __DRAWING_URL__: '/drawing/d.excalidraw',
    preview: { send: (m) => { holder.drawn = m; } },
  },
  document: { getElementById: () => 'canvas-node' },
  ExcalidrawLib, React, ReactDOM,
  fetch: () => Promise.resolve({ text: () => Promise.resolve(JSON.stringify(drawing)) }),
  setTimeout: (fn, ms) => { holder.timerFn = fn; holder.timerMs = ms; return 7; },
  clearTimeout: () => {},
};
vm.createContext(viewerSandbox);
vm.runInContext(web('viewer.js'), viewerSandbox);
await new Promise((resolve) => setTimeout(resolve, 20));
assert.ok(holder.rendered, 'the canvas is rendered');
assert.equal(holder.rendered.constructor.name, 'Excalidraw');
assert.equal(holder.rendered.props.initialData.elements.length, 1);
// One settled change: the save is scheduled 500 ms later and sends
// serializeAsJSON's text once, as the json object of the message.
holder.rendered.props.onChange([{ id: 'e1' }], { viewBackgroundColor: '#fff' }, {});
assert.equal(holder.timerMs, 500, 'the save is scheduled 500 ms later');
holder.timerFn([{ id: 'e1' }], { viewBackgroundColor: '#fff' }, {});
await new Promise((resolve) => setTimeout(resolve, 10));
assert.deepEqual(holder.drawn, {
  type: 'drawing', name: 'd.excalidraw',
  json: { elements: [{ id: 'e1' }], appState: { viewBackgroundColor: '#fff' }, files: {} },
});
assert.equal(Object.keys(holder.drawn).length, 3, 'the message carries type, name and json only');
// A second change before the 500 ms resets the timer: one message per
// settled change, never one per change.
const firstMessage = holder.drawn;
holder.rendered.props.onChange([{ id: 'e1' }], {}, {});
assert.notEqual(holder.timerFn, null, 'the debounce schedules again');
assert.ok(holder.drawn === firstMessage, 'no second message before the timer fires');
"""
